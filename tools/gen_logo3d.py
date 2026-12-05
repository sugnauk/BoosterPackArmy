"""The game's logo, low-poly: the pixel logo's design (tools/gen_logo.py) rebuilt as faceted 3D in Blender.

    python3 tools/gen_logo3d.py   (Blender as a Python module; then python3 tools/gen_web_shell.py and
                                   godot --headless --import)

Every shape comes from tools/gen_logo.py's own masks on its 190x76 art grid (same fonts, same seeds, same placement):
each mask is traced to polygons, its pixel stair-steps simplified to straight facets (Douglas-Peucker), and extruded
with a one-segment chamfer. 1 Blender unit = 1 art pixel; the orthographic camera frames gen_logo's crop exactly, so
the render lines up with the pixel logo at 3x.
  - wrapper: near-black charcoal with the pixel logo's diagonal sheen bands, heat glow and scratches (a texture
    painted with gen_logo's colours), a pure-black 1 px rim, the gunmetal crimped top with its ribs
  - ember tear: the same jagged edge (gen_logo's random walk), molten orange core, pale lip, dark red edge
  - BOOSTER PACK: light grey Silkscreen blocks on a black 1 px outline
  - ARMY: Jersey 25, the five hard colour bands, on the 2 px black outline + 3 px drop shadow
Colours are self-lit (emission = the pixel logo's hex colours) with a cool key light for the facets; Standard view
transform so nothing is bleached. Cycles on the CPU, 2 threads (about 45 s), rendered at 2x and downsampled.
Writes assets/gen/ui/logo.png (549x207 RGBA), replacing gen_logo.py's pixel version (that script stays: its masks
and helpers are used here and by tools/gen_app_icon.py). Work files go to build/logo3d/.
"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORK = os.path.join(ROOT, "build", "logo3d")
OUT = os.path.join(ROOT, "assets", "gen", "ui", "logo.png")
os.makedirs(WORK, exist_ok=True)
sys.path.insert(0, HERE)
import gen_logo as G          # its helpers and fonts (importing does not run it)

# ------------------------------------------------------------------ gen_logo's masks, rebuilt exactly
W, Hh = 190, 76
top, bot = 10, 64
rng = random.Random(4)
body = Image.new("L", (W, Hh), 0)
bd = ImageDraw.Draw(body)
bd.rectangle([6, top, W - 7, bot], fill=255)
tear = []
y = bot
for x in range(6, W - 6):
    y = max(bot - 5, min(bot + 3, y + rng.choice((-1, 0, 0, 1))))
    tear.append((x, y))
for (x, yy) in tear:
    bd.line([(x, yy), (x, Hh)], fill=0)
crimp = Image.new("L", (W, Hh), 0)
cd = ImageDraw.Draw(crimp)
cd.rectangle([6, top - 6, W - 7, top + 3], fill=255)
for x in range(6, W - 6, 4):
    cd.polygon([(x, top - 6), (x + 2, top - 8), (x + 4, top - 6)], fill=255)
small = G.text_mask("BOOSTER PACK", G.F("silkscreen-latin-700-normal.woff2", 8), 1)
big = G.text_mask("ARMY", G.F("jersey-25-latin-400-normal.woff2", 50))


def placed(m, ox, oy):
    o = Image.new("L", (W, Hh), 0)
    o.paste(m, (ox, oy))
    return o


# placement as in gen_logo.logo(): outlined() pads by r+1 (+ the shadow offset)
sm_w = small.width + 2 * 2
SM = (W - sm_w) // 2 + 2, 15 + 2
bi_w = big.width + 2 * (2 + 1 + 3)
BI = (W - bi_w) // 2 + 6, 24 + 6
small_m = placed(small, *SM)
big_m = placed(big, *BI)
wrap_ink = G.dilate(ImageChops.lighter(body, crimp), 1)
small_ink = G.dilate(small_m, 1)
big_ink = G.dilate(big_m, 2)
big_ink = ImageChops.lighter(big_ink, ImageChops.offset(big_ink, 0, 3))      # outline + 3 px drop shadow
paper = Image.new("L", (W, Hh), 0)
pdraw = ImageDraw.Draw(paper)
for (x, yy) in tear:
    pdraw.line([(x, yy - 2), (x, yy + 2)], fill=255)
alpha = ImageChops.lighter(ImageChops.lighter(ImageChops.lighter(wrap_ink, small_ink), big_ink), paper)
BX0, BY0, BX1, BY1 = alpha.point(lambda v: 255 if v > 127 else 0).getbbox()  # gen_logo crops to this


def loops(mask, tol):
    """Pixel-edge outlines of a mask (outer and hole loops), simplified to facets: [[(x, -y), ...], ...]."""
    a = np.asarray(mask) > 127
    Hm, Wm = a.shape
    inside = lambda x, y: 0 <= x < Wm and 0 <= y < Hm and a[y, x]
    nxt = {}
    for yy, xx in zip(*np.nonzero(a)):
        x, y = int(xx), int(yy)
        if not inside(x, y - 1): nxt.setdefault((x, y), []).append((x + 1, y))
        if not inside(x + 1, y): nxt.setdefault((x + 1, y), []).append((x + 1, y + 1))
        if not inside(x, y + 1): nxt.setdefault((x + 1, y + 1), []).append((x, y + 1))
        if not inside(x - 1, y): nxt.setdefault((x, y + 1), []).append((x, y))
    out = []
    while nxt:
        s = next(iter(nxt))
        lp, p = [s], s
        while True:
            q = nxt[p].pop()
            if not nxt[p]:
                del nxt[p]
            if q == s:
                break
            lp.append(q)
            p = q
            if p not in nxt:
                break
        lp = [lp[i] for i in range(len(lp))
              if (lp[i - 1][0] - lp[i][0]) * (lp[(i + 1) % len(lp)][1] - lp[i][1]) != (lp[i - 1][1] - lp[i][1]) * (lp[(i + 1) % len(lp)][0] - lp[i][0])]
        if len(lp) >= 3:
            lp = dp(lp, tol) if tol else lp
            if len(lp) >= 3:
                out.append([(float(x), -float(y)) for x, y in lp])
    return out


def dp(pts, tol):
    """Douglas-Peucker on a closed loop: 1 px stair-steps become straight 45-degree facets, square corners stay."""
    def rec(a, b):
        (x0, y0), (x1, y1) = pts[a], pts[b]
        L = math.hypot(x1 - x0, y1 - y0) or 1e-9
        best, bi = 0.0, None
        for i in range(a + 1, b):
            d = abs((x1 - x0) * (y0 - pts[i][1]) - (x0 - pts[i][0]) * (y1 - y0)) / L
            if d > best:
                best, bi = d, i
        if bi is None or best <= tol:
            return [a]
        return rec(a, bi) + rec(bi, b)
    n = len(pts)
    far = max(range(n), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
    pts = pts + [pts[0]]
    return [pts[i] for i in rec(0, far) + rec(far, n)]


def H(h):
    return tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))


# the wrapper's paint at 4x: gen_logo's diagonal bands and heat glow, scratches as fine anti-aliased lines,
# the crimp's gunmetal with its ribs
K = 4
tex = np.zeros((Hh * K, W * K, 3), np.float32)
yy_, xx_ = np.mgrid[0:Hh * K, 0:W * K].astype(np.float32) / K
bands = np.array([H(c) for c in ("161414", "1c1a19", "242120", "2c2826", "242120", "1c1a19", "161414", "121010")], np.float32)
tex[:] = bands[(((xx_ * 0.55 + yy_) / 22.0) % 8).astype(int)]
d = bot - yy_
t = np.where(d < 14, np.clip(1 - d / 14, 0, None) ** 2 * 0.55, 0)[..., None]
tex = tex + (np.array(H("ff6a1a"), np.float32) - tex) * t
crim = (yy_ < top + 4)
rib = (np.floor(xx_) % 2 == 0)
tex[crim & rib] = H("2a2624")
tex[crim & ~rib] = H("4a4440")
timg = Image.fromarray(np.clip(tex, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
lay = Image.new("RGBA", timg.size, (0, 0, 0, 0))
ld = ImageDraw.Draw(lay)
r3 = random.Random(11)
for _ in range(25):
    x, yy = r3.randint(8, W - 10), r3.randint(top + 2, bot - 4)
    ln = r3.randint(3, 9)
    ang = r3.choice((-0.5, -0.35, 0.3, 0.6, 2.6))
    ld.line([((x + 0.5) * K, (yy + 0.5) * K), ((x + 0.5 + ln * math.cos(ang)) * K, (yy + 0.5 + ln * math.sin(ang)) * K)],
            fill=(130, 120, 110, 120), width=3)
timg.alpha_composite(lay)
TEX = os.path.join(WORK, "wrapper_tex.png")
timg.convert("RGB").save(TEX)

# ------------------------------------------------------------------ Blender
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 48
sc.cycles.use_denoising = True
sc.render.threads_mode = "FIXED"
sc.render.threads = 2
sc.render.resolution_x, sc.render.resolution_y = (BX1 - BX0) * 6, (BY1 - BY0) * 6     # 2x the 3x logo
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"


def lin(c):
    c = [v / 255 for v in (H(c) if isinstance(c, str) else c)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def mat(name, c, emit=0.85, rough=0.6, metal=0.0):
    """A self-lit colour (emission = the pixel logo's colour) plus a lit base, so chamfers catch the key light."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*lin(c), 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = (*lin(c), 1)
        p.inputs["Emission Strength"].default_value = emit
    return m


def band_mat(name, stops, y0, y1, emit=0.85):
    """Hard horizontal colour bands over object Y from y0 (top) to y1 (bottom), as gen_logo's fill_grad."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = y0
    mr.inputs["From Max"].default_value = y1
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    n = len(stops)
    els[0].position, els[0].color = 0.0, (*lin(stops[0]), 1)
    els[1].position, els[1].color = 1 / n, (*lin(stops[1]), 1)
    for i in range(2, n):
        e = els.new(i / n)
        e.color = (*lin(stops[i]), 1)
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs["Y"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], p.inputs["Base Color"])
    nt.links.new(ramp.outputs[0], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = emit
    p.inputs["Roughness"].default_value = 0.5
    return m


def tex_mat(name, path, emit=0.9):
    """The wrapper paint: the texture laid flat over the art grid (object X, -Y in art pixels)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / W, 1 / Hh, 1)
    mp.inputs["Location"].default_value = (0, 1, 0)
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bpy.data.images.load(path)
    ti.interpolation = "Linear"
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ti.inputs["Vector"])
    nt.links.new(ti.outputs["Color"], p.inputs["Base Color"])
    nt.links.new(ti.outputs["Color"], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = emit
    p.inputs["Roughness"].default_value = 0.45
    p.inputs["Metallic"].default_value = 0.3
    return m


def slab(lps, z0, z1, m, name, bevel=0.0):
    """Extruded, chamfered (one segment) 2D curve from outline loops; holes fill even-odd."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    for lp in lps:
        sp = cu.splines.new("POLY")
        sp.points.add(len(lp) - 1)
        for p, (x, y) in zip(sp.points, lp):
            p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    cu.extrude = max(0.0, (z1 - z0) / 2 - bevel)
    cu.bevel_depth = bevel
    cu.bevel_resolution = 0
    cu.offset = -bevel if bevel else 0.0        # keep the silhouette the mask's size
    o = bpy.data.objects.new(name, cu)
    sc.collection.objects.link(o)
    o.location.z = (z0 + z1) / 2
    cu.materials.append(m)
    return o


INK = mat("ink", "050304", emit=0.0, rough=0.7, metal=0.0)
INK.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.12   # a faint sheen on the chamfers only
slab(loops(wrap_ink, 0.45), -1.0, 0.0, INK, "wrapper_ink", 0.3)
slab(loops(body, 0.45), 0.0, 1.0, tex_mat("foil", TEX, emit=0.72), "wrapper", 0.35)
slab(loops(crimp, 0.3), 0.0, 1.7, tex_mat("crimp", TEX, emit=1.0), "crimp", 0.3)

# the tear: gen_logo paints, per column, ffd080 at yy-2, ff7a2a over yy-1..yy+1, 8a2a08 at yy+2: three jagged
# ribbons along its random walk (simplified to facets)
edge = dp([(x + 0.5, yy) for x, yy in tear] + [(tear[-1][0] + 0.5, yy + 50) for _ in [0]], 0.45)[:-1]
edge = [(tear[0][0], tear[0][1])] + [p for p in edge if tear[0][0] < p[0] < tear[-1][0] + 0.5] + [(tear[-1][0] + 1, tear[-1][1])]


def ribbon(a, b, m, name, z1, bevel=0.15):
    pts = [(x, -(y + a)) for x, y in edge] + [(x, -(y + b)) for x, y in reversed(edge)]
    return slab([pts], 0.2, z1, m, name, bevel)


ribbon(2.0, 3.2, mat("tear_edge", "8a2a08", emit=1.0), "tear_edge", 1.25)
ribbon(-1.2, 2.1, mat("tear_core", "ff7a2a", emit=1.25), "tear_core", 1.45, 0.25)
ribbon(-2.0, -1.0, mat("tear_lip", "ffb060", emit=1.1), "tear_lip", 1.4)

# the words
slab(loops(small_ink, 0.0), 1.0, 1.9, INK, "booster_ink", 0.2)
slab(loops(small_m, 0.0), 1.9, 2.5, mat("booster", "c8beb4", emit=0.8, rough=0.4), "booster", 0.22)
slab(loops(big_ink, 0.6), 1.0, 2.4, INK, "army_ink", 0.4)
by0, by1 = G.pad(big, 0).getbbox()[1], big.height
slab(loops(big_m, 0.6), 2.4, 4.4, band_mat("army", ["fff0c8", "ffc070", "ff8a2a", "d0501a", "7a2208"], -BI[1], -(BI[1] + big.height - 1)),
     "army", 0.6)

# ------------------------------------------------------------------ light, camera
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.03, 0.035, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.5
for name, loc, energy, c in (("key", (40, 60, 140), 2.2, (0.9, 0.92, 1.0)), ("fill", (300, -40, 120), 0.7, (0.8, 0.85, 1.0))):
    L = bpy.data.lights.new(name, "SUN")
    L.energy, L.color, L.angle = energy, c, math.radians(4)
    o = bpy.data.objects.new(name, L)
    sc.collection.objects.link(o)
    o.location = loc
    cx, cy = (BX0 + BX1) / 2, -(BY0 + BY1) / 2
    from mathutils import Vector
    o.rotation_euler = (Vector((cx, cy, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("cam")
cd.type = "ORTHO"
cd.ortho_scale = BX1 - BX0
cam = bpy.data.objects.new("cam", cd)
sc.collection.objects.link(cam)
cam.location = ((BX0 + BX1) / 2, -(BY0 + BY1) / 2, 100)
sc.camera = cam

out2 = os.path.join(WORK, "logo_2x.png")
sc.render.filepath = out2
bpy.ops.render.render(write_still=True)
im2 = Image.open(out2)
im2.resize((im2.width // 2, im2.height // 2), Image.LANCZOS).save(OUT, optimize=True)
print(os.path.relpath(OUT, ROOT), (im2.width // 2, im2.height // 2))
