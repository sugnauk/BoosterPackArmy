"""The UI icons, low-poly: each of the 37 icons rebuilt as a small faceted 3D object and rendered in Blender.

    python3 tools/gen_icons3d.py [name ...]   (Blender as a Python module; then godot --headless --import)

Same names, colours and reading as the old 12 px pixel icons (tools/gen_art.py and tools/gen_army_art.py no longer write
them): gems, stars and hearts are fans of facets rising to a raised centre, arrows, flags and crescents are chamfered
slabs, coins, tents, skulls and clouds are low-sided solids, all flat-shaded in the battlefield props' style. A three-
quarter tilt shows the facets, a cool key light and a warm fill light them, and a dark ink rim (the old icons' 1 px
outline) keeps them readable on any panel. Cycles on the CPU, rendered at 192 px and downsampled.

Writes assets/gen/icons/<name>.png, 48x48 RGBA. The game (UIKit.icon) scales them to the size it draws them at (12 px
logical, so layouts keep their old sizes). Work files go to build/icons3d/.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORK = os.path.join(ROOT, "build", "icons3d")
OUT = os.path.join(ROOT, "assets", "gen", "icons")
RES = 192          # render size
SIZE = 48          # shipped size
INK = (22, 18, 26)
os.makedirs(WORK, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

import bpy, bmesh
from mathutils import Vector, Matrix, Euler

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 24
sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = RES
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"


def H(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lin(c):
    c = [v / 255 for v in (H(c) if isinstance(c, str) else c)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


_mats = {}


def M(c, emit=0.32, rough=0.55, metal=0.0):
    key = (c, emit, rough, metal)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new("m%d" % len(_mats))
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*lin(c), 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = (*lin(c), 1)
        p.inputs["Emission Strength"].default_value = emit
    _mats[key] = m
    return m


# ------------------------------------------------------------------ building blocks
# Every icon is modelled in the XY plane (y up, about -1..1), facing +Z (the camera); a parent empty tilts it.
ROOT_OBJ = None


def _obj(bm, col, name="p", emit=0.32, rough=0.55, metal=0.0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = False
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(M(col, emit, rough, metal))
    sc.collection.objects.link(o)
    o.parent = ROOT_OBJ
    return o


def gem(pts, col, depth=0.16, rise=0.22, cx=None, cy=None, **kw):
    """A star-shaped outline as a fan of facets rising to a raised centre, with straight sides and a flat back."""
    bm = bmesh.new()
    n = len(pts)
    if cx is None:
        cx = sum(p[0] for p in pts) / n
        cy = sum(p[1] for p in pts) / n
    top = [bm.verts.new((x, y, 0.0)) for x, y in pts]
    back = [bm.verts.new((x, y, -depth)) for x, y in pts]
    c = bm.verts.new((cx, cy, rise))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((top[i], top[j], c))
        bm.faces.new((back[j], back[i], top[i], top[j]))
    bm.faces.new(list(reversed(back)))
    return _obj(bm, col, **kw)


def slab(pts, col, z0=-0.08, z1=0.08, bevel=0.035, **kw):
    """An outline extruded from z0 to z1 with a one-segment chamfer round the front face."""
    bm = bmesh.new()
    n = len(pts)
    # inset front ring for the chamfer
    P = [Vector((x, y)) for x, y in pts]
    area = sum(P[i].x * P[(i + 1) % n].y - P[(i + 1) % n].x * P[i].y for i in range(n))
    s = 1 if area > 0 else -1
    inset = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        n1 = Vector((-(b - a).y, (b - a).x)).normalized() * s
        n2 = Vector((-(c - b).y, (c - b).x)).normalized() * s
        bis = (n1 + n2)
        bis = bis.normalized() if bis.length > 1e-6 else n1
        inset.append(b + bis * bevel / max(0.4, bis.dot(n1)))
    back = [bm.verts.new((p.x, p.y, z0)) for p in P]
    mid = [bm.verts.new((p.x, p.y, z1 - bevel)) for p in P]
    front = [bm.verts.new((p.x, p.y, z1)) for p in inset]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((back[i], back[j], mid[j], mid[i]))
        bm.faces.new((mid[i], mid[j], front[j], front[i]))
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(bm, col, **kw)


def _place(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    o.location = loc
    o.rotation_euler = Euler([math.radians(a) for a in rot])
    o.scale = scale
    return o


def box(c, size, col, rot=(0, 0, 0), **kw):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    return _place(_obj(bm, col, **kw), c, rot, size)


def cyl(c, r, h, col, sides=8, rot=(0, 0, 0), r2=None, **kw):
    """A cylinder (or cone, r2) along local Z, centred at c."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r, radius2=r if r2 is None else r2, depth=h)
    return _place(_obj(bm, col, **kw), c, rot)


def ico(c, r, col, scale=(1, 1, 1), rot=(0, 0, 0), sub=1, **kw):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    return _place(_obj(bm, col, **kw), c, rot, scale)


def ring(c, r, t, col, sides=12, segs=5, rot=(0, 0, 0), arc=360.0, start=0.0, **kw):
    """A low-poly torus (or arc of one) in the XY plane."""
    bm = bmesh.new()
    full = abs(arc - 360.0) < 1e-3
    nr = sides if full else sides + 1
    rings = []
    for i in range(nr):
        a = math.radians(start + arc * i / sides)
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new(((r + t * math.cos(b)) * ca, (r + t * math.cos(b)) * sa, t * math.sin(b)))
                      for b in (2 * math.pi * k / segs for k in range(segs))])
    for i in range(sides if full else sides):
        A, B = rings[i], rings[(i + 1) % nr]
        for k in range(segs):
            l = (k + 1) % segs
            bm.faces.new((A[k], B[k], B[l], A[l]))
    if not full:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _place(_obj(bm, col, **kw), c, rot)


def poly_star(n, r1, r2, rot=90.0, c=(0, 0)):
    return [(c[0] + math.cos(math.radians(rot + 180.0 * i / n)) * (r1 if i % 2 == 0 else r2),
             c[1] + math.sin(math.radians(rot + 180.0 * i / n)) * (r1 if i % 2 == 0 else r2)) for i in range(2 * n)]


def circle(n, r, c=(0, 0), rot=90.0, sx=1.0, sy=1.0):
    return [(c[0] + math.cos(math.radians(rot + 360.0 * i / n)) * r * sx,
             c[1] + math.sin(math.radians(rot + 360.0 * i / n)) * r * sy) for i in range(n)]


def moved(o, d):
    o.location = Vector(o.location) + Vector(d)
    return o


# ------------------------------------------------------------------ the icons
STEEL, STEEL_D, WOOD, WOOD_D, GOLD = "c9ced8", "8a909c", "8a5a32", "5e3c22", "f2c23c"


def sword(blade="d8dde6", grip=WOOD, pommel="d8a838", ang=-45.0):
    g = []
    g.append(gem([(-0.07, -0.25), (0.0, -0.3), (0.07, -0.25), (0.07, 0.72), (0.0, 0.92), (-0.07, 0.72)], blade,
                 depth=0.05, rise=0.06, cx=0.0, cy=0.3, metal=0.4, rough=0.35))
    g.append(box((0, -0.3, 0), (0.46, 0.08, 0.12), "b08a3a", metal=0.3))
    g.append(cyl((0, -0.5, 0), 0.05, 0.34, grip, sides=6, rot=(90, 0, 0)))
    g.append(ico((0, -0.7, 0), 0.08, pommel))
    for o in g:
        o.location = Matrix.Rotation(math.radians(ang), 4, "Z") @ Vector(o.location) + Vector((0, 0.05, 0))
        o.rotation_euler = (Matrix.Rotation(math.radians(ang), 4, "Z") @ o.rotation_euler.to_matrix().to_4x4()).to_euler()


def heater(col, rim=None, boss=None):
    pts = [(-0.62, 0.72), (0.62, 0.72), (0.6, 0.0), (0.42, -0.42), (0.0, -0.82), (-0.42, -0.42), (-0.6, 0.0)]
    gem(pts, col, depth=0.14, rise=0.2, cx=0.0, cy=0.12)
    if rim:
        slab([(-0.66, 0.8), (0.66, 0.8), (0.66, 0.64), (-0.66, 0.64)], rim, -0.1, 0.12, 0.02, metal=0.4)
    if boss:
        ico((0, 0.12, 0.2), 0.14, boss, scale=(1, 1, 0.7), metal=0.4)


def arrow(col, ang):
    pts = [(-0.75, -0.22), (0.1, -0.22), (0.1, -0.55), (0.8, 0.0), (0.1, 0.55), (0.1, 0.22), (-0.75, 0.22)]
    pts = [(x * math.cos(math.radians(ang)) - y * math.sin(math.radians(ang)),
            x * math.sin(math.radians(ang)) + y * math.cos(math.radians(ang))) for x, y in pts]
    slab(pts, col, -0.12, 0.12, 0.07)


def flag(col, swallow=False):
    cyl((-0.42, -0.02, 0), 0.05, 1.7, WOOD, sides=6, rot=(90, 0, 0))
    ico((-0.42, 0.86, 0), 0.08, GOLD, metal=0.4)
    if swallow:
        pts = [(-0.38, 0.78), (0.7, 0.78), (0.42, 0.42), (0.7, 0.06), (-0.38, 0.06)]
    else:
        pts = [(-0.38, 0.8), (0.72, 0.5), (-0.38, 0.1)]
    gem(pts, col, depth=0.06, rise=0.1, cx=0.05, cy=0.45)


def cloud(col, y=0.15):
    for x, yy, r in ((-0.38, y - 0.05, 0.3), (0.0, y + 0.12, 0.38), (0.38, y - 0.02, 0.3), (0.05, y - 0.12, 0.3)):
        ico((x, yy, 0), r, col, scale=(1, 0.85, 0.7))


def coin(c, col=GOLD, r=0.42):
    cyl(c, r, 0.14, col, sides=10, rot=(80, 0, 0), metal=0.5, rough=0.35)
    cyl((c[0], c[1] + 0.07, c[2]), r * 0.62, 0.02, "ffe08a", sides=10, rot=(80, 0, 0), metal=0.5, rough=0.35)


def build(name):
    if name == "ability":
        gem(poly_star(4, 0.92, 0.26, rot=90), "a878ff", rise=0.32, emit=0.6)
        gem(poly_star(4, 0.42, 0.12, rot=45), "e6d8ff", depth=0.02, rise=0.18, emit=0.8)
    elif name == "armor":
        pts = [(-0.55, 0.75), (-0.2, 0.62), (0.0, 0.48), (0.2, 0.62), (0.55, 0.75), (0.7, 0.4), (0.52, 0.2),
               (0.48, -0.55), (0.0, -0.78), (-0.48, -0.55), (-0.52, 0.2), (-0.7, 0.4)]
        gem(pts, "a7adb8", rise=0.26, cx=0.0, cy=0.05, metal=0.5, rough=0.4)
        box((0, -0.5, 0.06), (0.95, 0.1, 0.2), WOOD_D)
    elif name == "attack":
        sword("e4e8f0", grip="8a3a2a", pommel="c04040", ang=-40.0)
        sword("c9ced8", ang=40.0)
    elif name == "sword":
        sword()
    elif name == "bag":
        ico((0, -0.2, 0), 0.62, "9a6a3e", scale=(1, 0.9, 0.8))
        cyl((0, 0.45, 0), 0.2, 0.34, "8a5a32", sides=6, rot=(90, 0, 0), r2=0.28)
        cyl((0, 0.36, 0), 0.24, 0.08, "4a2e1a", sides=6, rot=(90, 0, 0))
    elif name == "block":
        cyl((0, 0, 0), 0.82, 0.16, "c8a860", sides=10)
        ring((0, 0, 0.06), 0.8, 0.07, "8a909c", sides=10, segs=4, metal=0.4)
        ico((0, 0, 0.12), 0.24, "d8dde6", scale=(1, 1, 0.7), metal=0.5)
    elif name == "camp":
        bm = bmesh.new()
        V = [bm.verts.new(p) for p in ((-0.85, -0.6, 0.35), (0.85, -0.6, 0.35), (0.85, -0.6, -0.5), (-0.85, -0.6, -0.5),
                                       (0, 0.75, -0.08))]
        for f in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)):
            bm.faces.new([V[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        _obj(bm, "c8a878")
        gem([(-0.2, -0.6), (0.2, -0.6), (0.0, 0.05)], "4a3424", depth=0.02, rise=0.02, cx=0, cy=-0.35).location = (0, 0, 0.33)
    elif name == "charge":
        arrow("f08c3c", 0)
    elif name == "retreat":
        arrow("c8c878", 180)
    elif name == "extract":
        arrow("78e6a0", 90)
    elif name == "crown":
        pts = [(-0.8, -0.5), (0.8, -0.5), (0.8, 0.55), (0.42, 0.1), (0.0, 0.72), (-0.42, 0.1), (-0.8, 0.55)]
        slab(pts, "f6c832", -0.14, 0.14, 0.06, metal=0.5, rough=0.35)
        for x, cc in ((-0.45, "d83a3a"), (0.0, "3a8ad8"), (0.45, "d83a3a")):
            ico((x, -0.2, 0.16), 0.11, cc)
        for x, y in ((-0.8, 0.55), (0.0, 0.72), (0.8, 0.55)):
            ico((x, y, 0.0), 0.09, "fff0a0", metal=0.4)
    elif name == "danger":
        slab([(0.0, 0.85), (0.9, -0.7), (-0.9, -0.7)], "dc3a2c", -0.12, 0.12, 0.08)
        box((0, 0.1, 0.14), (0.16, 0.5, 0.06), "fff0dc")
        box((0, -0.42, 0.14), (0.16, 0.14, 0.06), "fff0dc")
    elif name == "disk":
        slab([(-0.75, -0.75), (0.75, -0.75), (0.75, 0.55), (0.55, 0.75), (-0.75, 0.75)], "3a5a9a", -0.1, 0.1, 0.05)
        box((0.05, 0.48, 0.1), (0.8, 0.4, 0.06), "c9ced8", metal=0.4)
        box((0.25, 0.48, 0.13), (0.16, 0.28, 0.04), "3a5a9a")
        box((0, -0.3, 0.1), (1.1, 0.6, 0.05), "f0ece0")
    elif name == "dodge":
        ring((0.0, -0.1, 0), 0.62, 0.11, "f0ebdc", sides=8, segs=4, arc=150.0, start=15.0)
        ico((0.6, 0.12, 0), 0.12, "f0ebdc")
        for k, a in enumerate((60, 100, 140)):
            ring((0.0, -0.1, -0.05), 0.4 - 0.0 * k, 0.04, "b8c8d8", sides=4, segs=3, arc=26.0, start=a)
    elif name == "eye":
        ico((0, 0, 0), 0.82, "f2f0ea", scale=(1, 0.55, 0.45))
        cyl((0, 0, 0.3), 0.34, 0.1, "3a6ac8", sides=10, rot=(0, 0, 0))
        cyl((0, 0, 0.36), 0.16, 0.06, "141018", sides=8)
        ico((0.1, 0.1, 0.4), 0.05, "ffffff", emit=1.0)
    elif name == "fog":
        for y, w in ((0.42, 1.4), (0.0, 1.6), (-0.42, 1.3)):
            cyl((0, y, 0), 0.14, w, "b4b8c4", sides=6, rot=(0, 90, 0))
    elif name == "gold":
        coin((-0.2, -0.45, -0.1))
        coin((0.15, -0.25, 0.0))
        coin((-0.05, 0.05, 0.1))
        coin((0.1, 0.35, 0.2))
    elif name == "heart":
        pts = circle(8, 0.42, (-0.38, 0.28), rot=-20)[1:6] + circle(8, 0.42, (0.38, 0.28), rot=-20)[2:7]
        pts = [p for p in circle(16, 0.42, (0.38, 0.28)) if p[1] > 0.05 or p[0] > 0.6][::1]
        right = [(0.38 + 0.42 * math.cos(math.radians(a)), 0.28 + 0.42 * math.sin(math.radians(a))) for a in range(-30, 181, 30)]
        left = [(-0.38 + 0.42 * math.cos(math.radians(a)), 0.28 + 0.42 * math.sin(math.radians(a))) for a in range(0, 211, 30)]
        pts = [(0.0, -0.82)] + right + left[1:]
        gem(pts, "dc3c46", rise=0.3, cx=0.0, cy=0.05)
    elif name == "heat":
        pts = [(0.0, 0.9), (0.28, 0.45), (0.55, 0.05), (0.5, -0.4), (0.25, -0.7), (-0.25, -0.7), (-0.5, -0.4),
               (-0.55, 0.05), (-0.3, 0.3), (-0.2, 0.55)]
        gem(pts, "ff8a32", rise=0.25, cx=0.0, cy=-0.2, emit=0.7)
        gem([(0.0, 0.25), (0.25, -0.2), (0.15, -0.55), (-0.15, -0.55), (-0.25, -0.2)], "ffe07a", depth=0.02, rise=0.1,
            cx=0.0, cy=-0.3, emit=0.9).location = (0, 0, 0.18)
    elif name == "hold":
        heater("8caadc", rim="8a909c")
        box((0, 0.1, 0.24), (0.9, 0.14, 0.06), "e0e4ea", metal=0.3)
    elif name == "shield":
        heater("5a82d0", boss="e6e8ee")
    elif name == "home":
        box((0, -0.32, 0), (1.1, 0.8, 0.7), "e8d8b8")
        bm = bmesh.new()
        V = [bm.verts.new(p) for p in ((-0.75, 0.08, 0.45), (0.75, 0.08, 0.45), (0.0, 0.85, 0.0), (-0.75, 0.08, -0.45),
                                       (0.75, 0.08, -0.45))]
        for f in ((0, 1, 2), (4, 3, 2), (1, 4, 2), (3, 0, 2), (0, 3, 4, 1)):
            bm.faces.new([V[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        _obj(bm, "c85a3a")
        box((0, -0.48, 0.35), (0.28, 0.48, 0.04), "6a4428")
        box((0.32, -0.2, 0.35), (0.2, 0.2, 0.04), "f8e8a0", emit=0.7)
    elif name == "interact":
        gem(circle(8, 0.85, rot=22.5), "5aaa6e", rise=0.2)
        box((0, 0.0, 0.2), (0.18, 0.7, 0.08), "f0ebdc")
    elif name == "trait":
        gem(circle(8, 0.85, rot=22.5), "8a64d0", rise=0.2)
        box((0, 0.0, 0.2), (0.18, 0.7, 0.08), "f0ebdc")
    elif name == "moon":
        outer = [(math.cos(math.radians(a)) * 0.85, math.sin(math.radians(a)) * 0.85) for a in range(60, 301, 20)]
        inner = [(0.32 + math.cos(math.radians(a)) * 0.62, 0.1 + math.sin(math.radians(a)) * 0.62) for a in range(250, 99, -25)]
        slab(outer + inner, "d2dcff", -0.12, 0.12, 0.07, emit=0.55)
    elif name == "morale":
        flag("f07850")
    elif name == "rally":
        flag("dc3c3c", swallow=True)
    elif name == "pack":
        slab([(-0.55, -0.85), (0.55, -0.85), (0.55, 0.7), (-0.55, 0.7)], "e2d6ba", -0.08, 0.08, 0.04)
        for k in range(5):
            box((-0.44 + k * 0.22, 0.78, 0), (0.18, 0.16, 0.12), "c8b890", rot=(0, 0, 45))
        gem(circle(4, 0.32, (0, -0.08)), "b43232", depth=0.02, rise=0.1).location = (0, 0, 0.08)
    elif name == "rain":
        cloud("aab4c8", y=0.3)
        for x, y in ((-0.45, -0.45), (0.0, -0.62), (0.45, -0.45)):
            ico((x, y, 0.1), 0.12, "6e96e6", scale=(0.8, 1.7, 0.8), emit=0.5)
    elif name == "ration":
        ico((0, -0.05, 0), 0.75, "c8965a", scale=(1.05, 0.62, 0.6))
        for x in (-0.35, 0.0, 0.35):
            box((x, 0.1, 0.34), (0.08, 0.36, 0.05), "eac078", rot=(0, 0, -25))
    elif name == "renown":
        gem(poly_star(5, 0.92, 0.4), "b4e6ff", rise=0.3, emit=0.5)
    elif name == "star":
        gem(poly_star(5, 0.92, 0.4), "ffd84a", rise=0.3, emit=0.45, metal=0.2)
    elif name == "salvage":
        slab([(-0.75, -0.7), (0.75, -0.7), (0.55, -0.4), (0.3, -0.35), (0.3, 0.05), (0.85, 0.15), (0.85, 0.38),
              (-0.55, 0.38), (-0.85, 0.2), (-0.3, 0.05), (-0.3, -0.35), (-0.55, -0.4)], "8a8e98", -0.25, 0.25, 0.07,
             metal=0.5, rough=0.45)
        ico((0.35, 0.62, 0.1), 0.16, "e07832", emit=0.9)
        ico((0.05, 0.6, 0.0), 0.1, "ffb040", emit=0.9)
    elif name == "scroll":
        slab([(-0.5, -0.6), (0.5, -0.6), (0.5, 0.6), (-0.5, 0.6)], "eadcb4", -0.05, 0.05, 0.03)
        for y in (0.66, -0.66):
            cyl((0, y, 0), 0.13, 1.25, "c8a878", sides=6, rot=(0, 90, 0))
            for x in (-0.66, 0.66):
                cyl((x, y, 0), 0.08, 0.14, WOOD_D, sides=6, rot=(0, 90, 0))
        for k in range(4):
            box((0, 0.32 - k * 0.22, 0.06), (0.7 if k < 3 else 0.45, 0.06, 0.02), "8a7454")
    elif name == "skull":
        ico((0, 0.15, 0), 0.7, "e6e1d7", scale=(1, 0.95, 0.85))
        box((0, -0.52, 0), (0.62, 0.36, 0.5), "e6e1d7")
        for x in (-0.25, 0.25):
            ico((x, 0.05, 0.5), 0.17, "1a1418", scale=(1, 1.1, 0.5))
        gem([(0, -0.12), (0.08, -0.28), (-0.08, -0.28)], "1a1418", depth=0.02, rise=0.0, cx=0, cy=-0.2).location = (0, 0, 0.56)
        for x in (-0.18, 0.0, 0.18):
            box((x, -0.6, 0.25), (0.05, 0.18, 0.04), "8a847a")
    elif name == "snow":
        for a in (0, 60, 120):
            box((0, 0, 0), (0.12, 1.75, 0.1), "e6f0ff", rot=(0, 0, a), emit=0.55)
            for s in (-1, 1):
                for side in (-1, 1):
                    rr = Matrix.Rotation(math.radians(a), 3, "Z")
                    p = rr @ Vector((0, s * 0.55, 0))
                    box(tuple(p + rr @ Vector((side * 0.13, s * 0.12, 0))), (0.08, 0.36, 0.08), "e6f0ff",
                        rot=(0, 0, a + side * s * -40), emit=0.55)
        gem(circle(6, 0.2), "ffffff", depth=0.06, rise=0.12, emit=0.8).location = (0, 0, 0.05)
    elif name == "sun":
        gem(circle(10, 0.48), "ffd250", rise=0.25, emit=0.7)
        for k in range(8):
            a = math.radians(45 * k)
            gem([(-0.12, 0.0), (0.12, 0.0), (0.0, 0.32)], "ffb43c", depth=0.08, rise=0.06, cx=0, cy=0.1, emit=0.7
                ).matrix_world = Matrix.Translation((math.cos(a) * 0.6, math.sin(a) * 0.6, 0)) @ Matrix.Rotation(a - math.pi / 2, 4, "Z")
    else:
        raise KeyError(name)


ICONS = ["ability", "armor", "attack", "bag", "block", "camp", "charge", "crown", "danger", "disk", "dodge", "extract",
         "eye", "fog", "gold", "heart", "heat", "hold", "home", "interact", "moon", "morale", "pack", "rain", "rally",
         "ration", "renown", "retreat", "salvage", "scroll", "shield", "skull", "snow", "star", "sun", "sword", "trait"]

# ------------------------------------------------------------------ light, camera
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.08, 0.08, 0.1, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
for nm, loc, energy, c in (("key", (-3, 4, 6), 3.2, (0.95, 0.97, 1.0)), ("fill", (4, -2, 3), 0.9, (1.0, 0.85, 0.7)),
                           ("rim", (1, 3, -4), 1.2, (0.8, 0.85, 1.0))):
    L = bpy.data.lights.new(nm, "SUN")
    L.energy, L.color, L.angle = energy, c, math.radians(6)
    o = bpy.data.objects.new(nm, L)
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("cam")
cd.type = "ORTHO"
cd.ortho_scale = 2.25
cam = bpy.data.objects.new("cam", cd)
sc.collection.objects.link(cam)
cam.location = (0, 0, 20)
sc.camera = cam
TILT = (-18.0, 24.0, 0.0)  # the three-quarter view: top tipped back, turned to the right


def ink_rim(im):
    """The old icons' dark outline: the alpha grown by a few render pixels, filled with ink, under the render."""
    a = im.split()[3]
    grown = a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1.0))
    rim = Image.new("RGBA", im.size, INK + (0,))
    rim.putalpha(grown.point(lambda v: min(255, int(v * 1.6))))
    rim.alpha_composite(im)
    return rim


def render(name):
    global ROOT_OBJ
    for o in list(bpy.data.objects):
        if o.type == "MESH" or o.type == "EMPTY":
            bpy.data.objects.remove(o, do_unlink=True)
    ROOT_OBJ = bpy.data.objects.new("root", None)
    sc.collection.objects.link(ROOT_OBJ)
    build(name)
    ROOT_OBJ.rotation_euler = Euler([math.radians(a) for a in TILT])
    bpy.context.view_layer.update()
    # frame the bounds on screen (camera looks down -Z): centre and fit the larger side
    pts = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box]
    x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
    y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
    cam.location = ((x0 + x1) / 2, (y0 + y1) / 2, 20)
    cd.ortho_scale = max(x1 - x0, y1 - y0) * 1.16
    path = os.path.join(WORK, name + ".png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = ink_rim(Image.open(path).convert("RGBA"))
    im.resize((SIZE, SIZE), Image.LANCZOS).save(os.path.join(OUT, name + ".png"), optimize=True)
    print("icon", name)


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("-")] or ICONS
    for nm in names:
        render(nm)
