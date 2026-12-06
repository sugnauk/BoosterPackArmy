"""The game's logo, low-poly: the pixel logo's design (tools/gen_logo.py) rebuilt in Blender as faceted 3D, with a
triangulated iron plate, chunky beveled ARMY and ember sparks lifting off the tear.

    python3 tools/gen_logo3d.py   (Blender as a Python module; then python3 tools/gen_web_shell.py and
                                   godot --headless --import)

Same design, fonts, seeds and placement as tools/gen_logo.py, on its 190x76 art grid (1 Blender unit = 1 art pixel):
  - plate: the wrapper body broken into triangular facets (scattered points, denser nowhere, Delaunay; every facet
    tilted a little and shaded a touch lighter or darker), painted with gen_logo's colours: soft diagonal sheen,
    brushed grain, its 25 scratches (seed 11) and the heat glow rising from the tear; the gunmetal crimped top with
    its ribs and zigzag teeth
  - ember tear: gen_logo's own random walk (seed 4) simplified to straight facets, as three ribbons (pale lip,
    molten core, dark burnt edge), and a few ember sparks (small triangles) lifting off it
  - BOOSTER PACK: Silkscreen Bold's real outlines (its square blocks kept crisp) on a black outline
  - ARMY: Jersey 25's real outlines, faceted (Douglas-Peucker), deeply chamfered, in the five ember bands, on a thick
    black outline and drop shadow; raised 2 art px above gen_logo's spot so it sits balanced between BOOSTER PACK and
    the tear. Counters (the holes in A and R) are traced as true holes: matched to the outline they sit in and wound
    against it, so the fill subtracts them and the chamfer cuts into the letter, square in it; the black outline
    layers keep the same counters (not shrunk by their offset), so each hole looks through to the plate, with the drop
    shadow as a band along its top.
Colours are self-lit (emission = the pixel logo's colours) with a cool key light, a fill and a low ember light for the
facets; Standard view transform. Cycles on the CPU. The frame is gen_logo's crop (183x69 art px), rendered with a
margin round it (so nothing meets the canvas edge) at 9 px per art px, then cut to the frame with the plate's dark
backing kept inside the plate's silhouette (no stray rim down the sides).
Writes assets/gen/ui/logo.png (1647x621 RGBA: 3x the 549x207 the title shows it at, crisp on phones and retina
screens; scripts/hub.gd and the web loader draw it at 549x207). gen_logo.py stays: its fonts and helpers are used
here and by tools/gen_app_icon.py. Work files go to build/logo3d/.
"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORK = os.path.join(ROOT, "build", "logo3d")
OUT = os.path.join(ROOT, "assets", "gen", "ui", "logo.png")
os.makedirs(WORK, exist_ok=True)
sys.path.insert(0, HERE)
import gen_logo as G          # its helpers and fonts (importing does not run it)

PX = 9                        # output px per art px (3x the 3x logo)
ARMY_LIFT = 2.0               # art px ARMY sits above gen_logo's spot

# ------------------------------------------------------------------ gen_logo's layout, as continuous shapes
W, Hh = 190, 76
top, bot = 10, 64
X0, X1 = 6, W - 6             # the body covers columns 6..183, i.e. x 6..184
rng = random.Random(4)        # gen_logo's tear walk, step for step
walk = []
y = bot
for x in range(6, W - 6):
    y = max(bot - 5, min(bot + 3, y + rng.choice((-1, 0, 0, 1))))
    walk.append((x, y))
# the frame: the size of gen_logo's crop (183 x 69 art px, its alpha's bounding box), centred on the wrapper
FX0, FY0, FX1, FY1 = (X0 + X1 - 183) / 2, top - 9, (X0 + X1 + 183) / 2, bot + 3 + 3

small = G.text_mask("BOOSTER PACK", G.F("silkscreen-latin-700-normal.woff2", 8), 1)
big = G.text_mask("ARMY", G.F("jersey-25-latin-400-normal.woff2", 50))
# placement as gen_logo.logo(): outlined() pads by r + 1 (+ the shadow offset), centred
SM = ((W - small.width - 4) // 2 + 2, 15 + 2, small.width, small.height)
BI = ((W - big.width - 12) // 2 + 6, 24 + 6 - ARMY_LIFT, big.width, big.height)


def area(l):
    """Signed area (positive = clockwise on the y-down art grid)."""
    return 0.5 * sum(l[i - 1][0] * l[i][1] - l[i][0] * l[i - 1][1] for i in range(len(l)))


def dp(pts, tol, corner_start=False):
    """Douglas-Peucker on a closed loop: pixel stair-steps become straight facets, square corners stay."""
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
    if corner_start:
        # start at the point farthest from the middle: a true corner, never one side of a stair-step (the start point
        # is always kept, so starting on a step leaves a notch where the chamfer should be: the skewed counter)
        mx, my = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
        s = max(range(n), key=lambda i: (pts[i][0] - mx) ** 2 + (pts[i][1] - my) ** 2)
        pts = pts[s:] + pts[:s]
    far = max(range(n), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
    pts = pts + [pts[0]]
    return [pts[i] for i in rec(0, far) + rec(far, n)]


def dp_open(pts, tol):
    """Douglas-Peucker on an open polyline (the tear)."""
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
    return [pts[i] for i in rec(0, len(pts) - 1)] + [pts[-1]]


def inside(poly, x, y):
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


# the tear: the walk's columns (centre of each) simplified to straight facets
tear = dp_open([(float(X0), float(walk[0][1]))] + [(x + 0.5, float(yy)) for x, yy in walk] + [(float(X1), float(walk[-1][1]))], 0.9)
body_poly = [(X0, top), (X1, top)] + list(reversed(tear))      # clockwise on the art grid
TEETH = 4.0
crimp_poly = [(X0, top + 4), (X0, top - 6)]
xx = X0
while xx + TEETH <= X1 + 0.01:
    crimp_poly += [(xx + TEETH / 2, top - 8.2), (xx + TEETH, top - 6)]
    xx += TEETH
crimp_poly += [(X1, top - 6), (X1, top + 4)]


def H(h):
    return tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ the plate's paint, 8x
K = 8
tex = np.zeros((Hh * K, W * K, 3), np.float32)
yy_, xx_ = np.mgrid[0:Hh * K, 0:W * K].astype(np.float32) / K
# gen_logo's diagonal sheen bands, as a soft sheen, plus a fine brushed grain
ph = ((xx_ * 0.55 + yy_) / 22.0) * (2 * math.pi / 8)
tex[:] = np.array(H("1b1817"), np.float32) + (np.sin(ph)[..., None] * 0.5 + 0.5) ** 3 * np.array([22, 19, 17], np.float32)
g = np.random.default_rng(3).normal(0, 1, (Hh * K, W * K)).astype(np.float32)
g = (g + np.roll(g, 1, 1) + np.roll(g, 2, 1) + np.roll(g, 3, 1)) / 4
tex += g[..., None] * 2.2
d = bot - yy_                 # heat rising from the tear
t = np.where(d < 16, np.clip(1 - d / 16, 0, None) ** 2.2 * 0.6, 0)[..., None]
tex = tex + (np.array(H("ff6a1a"), np.float32) - tex) * t
crim = yy_ < top + 4.2
rib = (np.floor(xx_) % 2 == 0)
tex[crim & rib] = H("2c2826")
tex[crim & ~rib] = H("4c4642")
timg = Image.fromarray(np.clip(tex, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
lay = Image.new("RGBA", timg.size, (0, 0, 0, 0))
ld = ImageDraw.Draw(lay)
r3 = random.Random(11)        # gen_logo's scratches
for _ in range(25):
    x, yy = r3.randint(8, W - 10), r3.randint(top + 2, bot - 4)
    ln = r3.randint(3, 9)
    ang = r3.choice((-0.5, -0.35, 0.3, 0.6, 2.6))
    ld.line([((x + 0.5) * K, (yy + 0.5) * K), ((x + 0.5 + ln * math.cos(ang)) * K, (yy + 0.5 + ln * math.sin(ang)) * K)],
            fill=(150, 138, 125, 90), width=3)
timg.alpha_composite(lay)
TEX = os.path.join(WORK, "plate_tex.png")
timg.convert("RGB").save(TEX)

# ------------------------------------------------------------------ the words' real outlines
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen


def glyph_loops(font, txt, box, tol, track=0.0):
    """The text's outlines (laid out by advance + track em) fitted to box (x, y, w, h art px), y down. Outsides are
    faceted at tol art px and wound clockwise (art grid); each counter is matched to the outline it sits in and wound
    the other way, so it is a true hole, and its pixel corners are only cut to 45 degree chamfers (never collapsed
    into a skewed quad)."""
    f = TTFont(os.path.join(G.FONTS, font))
    gs, cmap, upm = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm
    raw, x = [], 0.0
    for ch in txt:
        g = gs[cmap[ord(ch)]]
        pen = RecordingPen()
        g.draw(pen)
        cur, mine = [], []
        for op, args in pen.value:
            if op == "moveTo":
                cur = [args[0]]
            elif op in ("lineTo", "qCurveTo", "curveTo"):
                cur.append(args[-1])
            elif op in ("closePath", "endPath"):
                if len(cur) >= 3:
                    mine.append([(px + x, py) for px, py in cur])
                cur = []
        # a contour inside another of the same glyph is a counter (by containment, not by the font's winding)
        for k, l in enumerate(mine):
            cx, cy = sum(p[0] for p in l) / len(l), sum(p[1] for p in l) / len(l)
            depth = sum(1 for j, o in enumerate(mine) if j != k and inside(o, l[0][0], l[0][1]) and inside(o, cx, cy))
            raw.append((l, depth % 2 == 1))
        x += g.width + track * upm
    xs = [p[0] for l, _ in raw for p in l]
    ys = [p[1] for l, _ in raw for p in l]
    sx = box[2] / (max(xs) - min(xs))
    sy = box[3] / (max(ys) - min(ys))
    step = 30 * min(sx, sy)                  # (both fonts draw on a 30 unit pixel grid)
    out = []
    for l, hole in raw:
        q = [(box[0] + (px - min(xs)) * sx, box[1] + (max(ys) - py) * sy) for px, py in l]
        q = [p for i, p in enumerate(q) if p != q[i - 1]]
        if tol:
            q = dp(q, min(tol, step * 0.75), corner_start=True) if hole else dp(q, tol)
        if (area(q) > 0) == hole:            # outsides clockwise, holes counter-clockwise (art grid, y down)
            q = q[::-1]
        out.append((q, hole))
    return out


def grow(lp, d):
    """A (convex) counter grown outward by d art px with mitred corners: each edge pushed out, neighbours met."""
    cx, cy = sum(p[0] for p in lp) / len(lp), sum(p[1] for p in lp) / len(lp)
    lines = []
    for i in range(len(lp)):
        (ax, ay), (bx, by) = lp[i], lp[(i + 1) % len(lp)]
        L = math.hypot(bx - ax, by - ay) or 1e-9
        nx, ny = (by - ay) / L, -(bx - ax) / L
        if nx * ((ax + bx) / 2 - cx) + ny * ((ay + by) / 2 - cy) < 0:
            nx, ny = -nx, -ny
        lines.append(((ax + nx * d, ay + ny * d), (bx - ax, by - ay)))
    out = []
    for i in range(len(lp)):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        if abs(den) < 1e-9:
            out.append(q)
            continue
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


# ------------------------------------------------------------------ Blender
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 48
sc.cycles.use_denoising = True
sc.render.threads_mode = "FIXED"
sc.render.threads = 3
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"


def lin(c):
    c = [v / 255 for v in (H(c) if isinstance(c, str) else c)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def mat(name, c, emit=0.85, rough=0.6, metal=0.0, spec=0.5):
    """A self-lit colour (emission = the pixel logo's colour) plus a lit base, so chamfers catch the key light."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*lin(c), 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Specular IOR Level"].default_value = spec
    p.inputs["Emission Color"].default_value = (*lin(c), 1)
    p.inputs["Emission Strength"].default_value = emit
    return m


def band_mat(name, stops, emit=0.85):
    """Hard colour bands over the object's generated Y (top = first stop), as gen_logo's fill_grad."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    n = len(stops)
    els[0].position, els[0].color = 0.0, (*lin(stops[0]), 1)
    els[1].position, els[1].color = 1 / n, (*lin(stops[1]), 1)
    for i in range(2, n):
        e = els.new(i / n)
        e.color = (*lin(stops[i]), 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Y"], inv.inputs[1])
    nt.links.new(inv.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], p.inputs["Base Color"])
    nt.links.new(ramp.outputs[0], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = emit
    p.inputs["Roughness"].default_value = 0.35
    p.inputs["Metallic"].default_value = 0.25
    return m


def tex_mat(name, path, emit=0.9, facets=False):
    """The plate paint laid flat over the art grid (object X, -Y in art px); with facets, each face's own shade."""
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
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ti.inputs["Vector"])
    col = ti.outputs["Color"]
    if facets:
        shade = nt.nodes.new("ShaderNodeAttribute")
        shade.attribute_name = "shade"
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        nt.links.new(col, mul.inputs[6])
        nt.links.new(shade.outputs["Color"], mul.inputs[7])
        col = mul.outputs[2]
    nt.links.new(col, p.inputs["Base Color"])
    nt.links.new(col, p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = emit
    p.inputs["Roughness"].default_value = 0.42
    p.inputs["Metallic"].default_value = 0.35
    return m


def slab(lps, z0, z1, m, name, bevel=0.0, offset=0.0):
    """Extruded, chamfered (one segment) 2D curve from art-grid loops (outsides clockwise, holes counter-clockwise);
    offset grows the outline (and shrinks its holes) by that many art px."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    for lp in lps:
        sp = cu.splines.new("POLY")
        sp.points.add(len(lp) - 1)
        for p, (x, y) in zip(sp.points, lp):
            p.co = (x, -y, 0, 1)
        sp.use_cyclic_u = True
    cu.extrude = max(0.0, (z1 - z0) / 2 - bevel)
    cu.bevel_depth = bevel
    cu.bevel_resolution = 0
    cu.offset = offset - bevel
    o = bpy.data.objects.new(name, cu)
    sc.collection.objects.link(o)
    o.location.z = (z0 + z1) / 2
    cu.materials.append(m)
    return o


def text(body, font, box, z0, z1, m, name, bevel=0.0, offset=0.0, tol=0.0, track=0.0, dy=0.0, keep_counters=False):
    """The text as a slab. offset grows the outline (an ink outline under the letters); with keep_counters the holes
    are pre-grown by the same amount, so they come out the letters' own counters (seen through to the plate, never
    an offset-collapsed sliver), and the drop shadow lands inside them as a band along their top."""
    lps = glyph_loops(font, body, (box[0], box[1], box[2], box[3]), tol, track)
    lps = [grow(l, offset) if hole and keep_counters and offset else l for l, hole in lps]
    lps = [[(x, y + dy) for x, y in l] for l in lps]
    return slab(lps, z0, z1, m, name, bevel, offset)


INK = mat("ink", "050304", emit=0.0, rough=0.65, spec=0.15)

# --- the plate: scattered points in the body, Delaunay, each facet tilted and shaded
from scipy.spatial import Delaunay
pr = np.random.default_rng(9)
pts = list(body_poly)
for xq in np.arange(X0, X1, 7.0):
    pts.append((xq, top))
for k in range(260):
    p = (pr.uniform(X0, X1), pr.uniform(top, bot + 3))
    if inside(body_poly, *p):
        pts.append(p)
pts = np.array(pts, float)
tri = Delaunay(pts)
rim = {(float(x), float(y)) for x, y in body_poly}
verts = [(x, -y, 0.45 if (x, y) in rim or abs(x - X0) < 1e-6 or abs(x - X1) < 1e-6 or abs(y - top) < 1e-6
          else pr.uniform(0, 0.9)) for x, y in pts]
faces = [tuple(int(i) for i in s) for s in tri.simplices if inside(body_poly, *pts[s].mean(0))]
me = bpy.data.meshes.new("plate")
me.from_pydata(verts, [], faces)
me.update()
col = me.color_attributes.new("shade", "FLOAT_COLOR", "CORNER")
for f in me.polygons:
    v = float(pr.uniform(0.82, 1.18))
    for li in f.loop_indices:
        col.data[li].color = (v, v, v, 1)
o = bpy.data.objects.new("plate", me)
sc.collection.objects.link(o)
o.location.z = 0.6
me.materials.append(tex_mat("foil", TEX, emit=0.6, facets=True))
# its dark backing: kept a hair inside the plate's silhouette, so no black rim shows down its sides
slab([body_poly], -0.6, 0.6, INK, "plate_back", 0.0, offset=-0.15)
slab([crimp_poly], 0.0, 1.7, tex_mat("crimp", TEX, emit=1.0), "crimp", 0.3)

# --- the ember tear: three ribbons along it (pale lip, molten core, dark burnt edge) and sparks lifting off it


def ribbon(a, b, m, name, z0, z1, bevel=0.15):
    lp = [(x, y + a) for x, y in tear] + [(x, y + b) for x, y in reversed(tear)]
    if area(lp) < 0:
        lp = lp[::-1]
    return slab([lp], z0, z1, m, name, bevel)


ribbon(1.6, 3.0, mat("tear_edge", "8a2a08", emit=1.0), "tear_edge", 0.2, 1.25)
ribbon(-1.1, 1.9, mat("tear_core", "ff7a2a", emit=1.35), "tear_core", 0.2, 1.45, 0.25)
ribbon(-1.9, -0.9, mat("tear_lip", "ffc070", emit=1.2), "tear_lip", 0.2, 1.4)
sr = random.Random(5)
for k in range(16):
    tx, ty = tear[sr.randrange(len(tear))]
    cx, cy, r = tx + sr.uniform(-2, 2), ty - sr.uniform(3, 12), sr.uniform(0.5, 1.1)
    a0 = sr.uniform(0, math.pi)
    tri_ = [(cx + r * math.cos(a0 + i * 2.094), cy + r * math.sin(a0 + i * 2.094)) for i in range(3)]
    if area(tri_) < 0:
        tri_ = tri_[::-1]
    slab([tri_], 2.0, 2.3, mat("spark%d" % k, "ffb050" if k % 3 else "ffe0a0", emit=2.0), "spark%d" % k, 0.0)

# --- the words
FONT_J, FONT_S = "jersey-25-latin-400-normal.woff2", "silkscreen-latin-700-normal.woff2"
text("BOOSTER PACK", FONT_S, SM, 1.9, 2.6, mat("booster", "c8beb4", emit=0.75, rough=0.3), "booster", 0.25, track=0.12)
text("BOOSTER PACK", FONT_S, SM, 1.0, 1.9, INK, "booster_ink", 0.0, offset=1.0, track=0.12, keep_counters=True)
STOPS = ["fff0c8", "ffc070", "ff8a2a", "d0501a", "7a2208"]
text("ARMY", FONT_J, BI, 2.4, 5.6, band_mat("army", STOPS, emit=0.62), "army", 1.25, tol=1.7)
text("ARMY", FONT_J, BI, 1.0, 2.4, INK, "army_ink", 0.6, offset=2.2, tol=1.7, keep_counters=True)
text("ARMY", FONT_J, BI, 0.8, 2.2, INK, "army_shadow", 0.0, offset=2.2, tol=1.7, dy=3.0, keep_counters=True)

# ------------------------------------------------------------------ light, camera
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.03, 0.035, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.5
cx, cy = (X0 + X1) / 2, -(top + bot) / 2
for name, loc, energy, c in (("key", (40, 60, 140), 2.4, (0.9, 0.92, 1.0)), ("fill", (300, -40, 120), 0.7, (0.8, 0.85, 1.0)),
                             ("ember", (cx, -140, 30), 1.6, (1.0, 0.45, 0.15))):
    L = bpy.data.lights.new(name, "SUN")
    L.energy, L.color, L.angle = energy, c, math.radians(4)
    lo = bpy.data.objects.new(name, L)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((cx, cy, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
M = 4                                   # art px of margin round the frame, cut off after the render
bx0, by0, bx1, by1 = FX0 - M, FY0 - M, FX1 + M, FY1 + M
cam_d = bpy.data.cameras.new("cam")
cam_d.type = "ORTHO"
cam_d.ortho_scale = bx1 - bx0
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
cam.location = ((bx0 + bx1) / 2, -(by0 + by1) / 2, 100)
sc.camera = cam
sc.render.resolution_x = int(round((bx1 - bx0) * PX))
sc.render.resolution_y = int(round((by1 - by0) * PX))
raw = os.path.join(WORK, "logo_raw.png")
sc.render.filepath = raw
bpy.ops.render.render(write_still=True)
im = Image.open(raw).convert("RGBA")
im = im.crop((M * PX, M * PX, im.width - M * PX, im.height - M * PX))
im.save(OUT, optimize=True)
print(os.path.relpath(OUT, ROOT), im.size)
