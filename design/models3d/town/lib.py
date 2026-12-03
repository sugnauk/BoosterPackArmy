"""
The Town building kit: palette, registry and low-poly helpers shared by the era modules (eras/eNN_<id>.py).

Units and axes
- Blender Z is up. One town tile is 2.0 x 2.0 units (a 1.0-scale soldier is about half a tile edge tall).
- A building's footprint is centred on the origin: a 1x1 lot spans x, y in [-1, 1], 2x2 in [-2, 2], 3x3 in [-3, 3].
- The camera looks from +X / -Y (screen: grid +x = Blender +X goes down-right, grid +y = Blender -Y goes down-left), so
  the visible walls are the -Y face (lower left, lit: the "front") and the +X face (lower right, in shade). Put doors and
  the most interesting details on the front and right.

Every face takes one palette colour (kit.PALETTE plus PALETTE_EXTRA below, the town's t_* colours). The renderer bands
the light per face (3-4 bands) and quantises to these colours, so name colours, never mix RGB in builders.
glow_* colours are emissive (fires, lit windows, neon) and are never shaded.

Builders register with @building(era, type) as fn(k, lvl, rng, L) where lvl is 1..3 and L the lot's half size.
"""
import math
import random

import bpy  # noqa: F401  (bmesh needs bpy first)
from mathutils import Vector

import kit

PALETTE_EXTRA = {
    # ground and nature
    "t_grass": "#6f9a3e", "t_grass_dark": "#557d33", "t_grass_light": "#8db450", "t_dirt": "#9a7348",
    "t_dirt_dark": "#7a5733", "t_dirt_light": "#b38d5c", "t_mud": "#6a4c32", "t_sand": "#d8bf7e", "t_sand_dark": "#b89c5e",
    "t_snow": "#eef0f2", "t_snow_shade": "#c5d0dc", "t_water": "#3f7fa8", "t_water_deep": "#2f6390",
    "t_water_light": "#6aa7c9", "t_foam": "#d9eef2", "t_paddy": "#5f9aa0",
    "t_leaf": "#5f8f3a", "t_leaf_dark": "#46702e", "t_leaf_light": "#7fae48", "t_pine": "#3d6b42", "t_pine_dark": "#2c5133",
    "t_blossom": "#f0a9c0", "t_blossom_dark": "#d27e9c", "t_palm": "#5e9a3c", "t_trunk": "#6e4a2e", "t_trunk_dark": "#4b311e",
    "t_crop": "#e2b84a", "t_crop_dark": "#bf8f2e", "t_crop_green": "#7fbf4a", "t_rice": "#9fd06a", "t_hay": "#d9b85e",
    "t_vine": "#4f7a32", "t_grape": "#6a3a7a", "t_flower_red": "#d4483c", "t_flower_yel": "#f0d050",
    # natural building stuff
    "t_hide": "#c9a06a", "t_hide_dark": "#9c7446", "t_hide_paint": "#a8452c", "t_thatch": "#c9a24f", "t_thatch_dark": "#9d7a35",
    "t_log": "#8a5f38", "t_log_dark": "#5e3f24", "t_log_end": "#d0a76d", "t_plank": "#a07444", "t_plank_dark": "#74512e",
    "t_reed": "#b8a35a", "t_bone": "#ece2c6", "t_flint": "#6d6a72", "t_clay": "#b86a43", "t_clay_dark": "#8a4a2e",
    "t_ochre": "#c98a3a", "t_rock": "#8a8680", "t_rock_dark": "#625f5b", "t_rock_light": "#aeaaa2",
    # masonry
    "t_mudbrick": "#c69a68", "t_mudbrick_dark": "#a07648", "t_plaster": "#efe4cc", "t_plaster_warm": "#e6cfa2",
    "t_limestone": "#d9cfb4", "t_limestone_dark": "#b4a888", "t_stone": "#9d988e", "t_stone_dark": "#6f6b64",
    "t_stone_light": "#c4beb2", "t_marble": "#f2eee6", "t_marble_dark": "#cdc6b8", "t_sandstone": "#e0b878",
    "t_sandstone_dark": "#bf8f52", "t_rammed": "#c7a77a", "t_rammed_dark": "#a3845a", "t_brick": "#a8452f",
    "t_brick_dark": "#7c3021", "t_brick_light": "#c4644a", "t_concrete": "#a8a7a0", "t_concrete_dark": "#7d7c77",
    "t_concrete_light": "#c8c7c0", "t_granite": "#7f7f86", "t_cobble": "#8f8a80",
    # roofs
    "t_terracotta": "#c4582f", "t_terracotta_dark": "#943d22", "t_roof_grey": "#4f565e", "t_roof_grey_dark": "#363b42",
    "t_slate": "#55657a", "t_slate_dark": "#3c4859", "t_copper": "#5aa58e", "t_copper_dark": "#3f7a69",
    "t_shingle": "#7a5640", "t_tar": "#2e2c2e",
    # paint, lacquer, metal
    "t_lacquer": "#b8262a", "t_lacquer_dark": "#7f1a1f", "t_qin_black": "#2a2628", "t_jade": "#4fa37f", "t_gold": "#f0c34a",
    "t_gold_dark": "#b88a28", "t_bronze": "#c98a3a", "t_bronze_dark": "#8c5a22", "t_iron": "#4a4d55", "t_iron_light": "#757a84",
    "t_steel": "#a6b0ba", "t_chrome": "#d8e2ea", "t_rust": "#8a4a2a", "t_paint_blue": "#2f5f9e", "t_paint_red": "#b23a2e",
    "t_paint_green": "#3f7a4a", "t_paint_yel": "#e0b23a", "t_cream": "#efe2c2", "t_cream_dark": "#cdb98f",
    "t_deco_teal": "#2f8f8a", "t_deco_teal_dark": "#1f625f", "t_white": "#f4f2ec", "t_white_shade": "#d4d6da",
    "t_panel": "#c9d1d8", "t_panel_dark": "#8e99a4", "t_dark": "#2b2a33", "t_window": "#2f3e52", "t_window_lit": "#7fb0d0",
    "t_glass": "#5f9fc0", "t_glass_dark": "#3a6f94", "t_tinted": "#3d5a72", "t_black": "#1f1d22",
    # cloth
    "t_cloth_red": "#c23b30", "t_cloth_red_dark": "#8e2820", "t_cloth_blue": "#2f62b0", "t_cloth_yel": "#e8c048",
    "t_cloth_green": "#3f8a4a", "t_cloth_purple": "#6a3a96", "t_cloth_white": "#efe8d8", "t_cloth_orange": "#e07a30",
    "t_cloth_teal": "#2a9a96",
    # smoke and steam
    "t_smoke": "#b8b4b0", "t_smoke_light": "#dcd8d2", "t_smoke_dark": "#7a7672",
    # emissive extras
    "glow_window": "#ffd27a", "glow_pink": "#ff4fc8", "glow_neon_cyan": "#5ff4ff", "glow_lime": "#b6ff4f",
}
SHADE_EXTRA = {}

BUILDINGS = {}  # (era, type) -> fn(k, lvl, rng, L)
TYPES = ["homes", "food", "workshop", "market", "barracks", "decor", "wonder", "hero_monument"]
# era and type ids follow data/town/town.json (the rules)
ERAS = ["campfire", "troy", "qin", "rome", "egypt", "camelot", "tudor", "japan", "napoleon", "industrial", "artdeco",
        "coldwar", "future"]
ERA_STYLE = {}  # era -> {"pad", "road", ...} (road and pad surfaces for render_town)


FOOT = {"homes": 1, "decor": 1, "hero_monument": 1, "food": 2, "workshop": 2, "market": 2, "barracks": 2, "wonder": 3}


def footprint(typ, lvl=1):
    return FOOT[typ]


def building(era, typ):
    def deco(fn):
        BUILDINGS[(era, typ)] = fn
        return fn
    return deco


def style(era, **kw):
    ERA_STYLE[era] = kw


R = "root"


def V(*a):
    return Vector(a if len(a) != 1 else a[0])


def rnd(seed):
    return random.Random(seed)


# ------------------------------------------------------------------ primitives (the kit's language)
def cb(k, c, size, col, bevel=0.18, rot=(0, 0, 0), taper=(1, 1)):
    """A chamfered block: centre c, full size, rot in degrees."""
    k.chamfer(c, size, col, R, bevel=bevel, taper=taper, rot=rot)


def bx(k, c, size, col, rot=(0, 0, 0), taper=(1, 1)):
    k.box(c, size, col, R, taper=taper, rot=rot)


def blk(k, x0, y0, z0, x1, y1, z1, col, bevel=0.0, taper=(1, 1)):
    """A block given by its corners (bevel>0 chamfers it)."""
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    s = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    if bevel > 0:
        cb(k, c, s, col, bevel=bevel, taper=taper)
    else:
        bx(k, c, s, col, taper=taper)


def pole(k, p0, p1, w, col):
    k.beam(p0, p1, w, w, col, R)


def cyl(k, p0, p1, r0, col, r1=None, sides=8, twist=0.0):
    k.cyl(p0, p1, r0, r1, sides=sides, color=col, bone=R, twist=twist)


def add_faces(k, verts, faces, colors):
    groups = {}
    for f, c in zip(faces, colors):
        groups.setdefault(c, []).append(f)
    for c, fs in groups.items():
        used = sorted({i for f in fs for i in f})
        m = {i: n for n, i in enumerate(used)}
        k.add([Vector(verts[i]) for i in used], [[m[i] for i in f] for f in fs], c, R)


def tri2(k, a, b, c, color, t=0.02):
    a, b, c = Vector(a), Vector(b), Vector(c)
    n = (b - a).cross(c - a).normalized() * (t / 2)
    v = [a - n, b - n, c - n, a + n, b + n, c + n]
    k.add(v, [[2, 1, 0], [3, 4, 5], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]], color, R)


def quad2(k, a, b, c, d, color, t=0.02):
    """A thin two-sided quad (flag, awning, sign) `t` thick."""
    a, b, c, d = Vector(a), Vector(b), Vector(c), Vector(d)
    n = (b - a).cross(d - a).normalized() * (t / 2)
    v = [a - n, b - n, c - n, d - n, a + n, b + n, c + n, d + n]
    k.add(v, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], color, R)


def cone(k, base, r, h, col, sides=8, twist=0.0, r_top=0.0):
    base = Vector(base)
    k.cyl(base, base + Vector((0, 0, h)), r, r_top, sides=sides, color=col, bone=R, twist=twist)


def dome(k, c, r, col, sides=10, rings=3, squash=1.0, col2=None):
    """A stepped low-poly dome on centre c (its base)."""
    c = Vector(c)
    for i in range(rings):
        a0 = math.pi / 2 * i / rings
        a1 = math.pi / 2 * (i + 1) / rings
        z0, z1 = r * math.sin(a0) * squash, r * math.sin(a1) * squash
        r0, r1 = r * math.cos(a0), r * math.cos(a1)
        cyl(k, c + V(0, 0, z0), c + V(0, 0, z1), r0, (col2 if (col2 and i % 2) else col), r1=max(r1, 0.0), sides=sides,
            twist=math.pi / sides)


# ------------------------------------------------------------------ roofs
def gable(k, x0, x1, y0, y1, z, h, col, end=None, axis="x", over=0.1, thick=0.07, col_under=None):
    """A pitched roof over the rectangle; the ridge runs along `axis`. `end` colours the gable triangles (None: no
    gable ends, the roof is an open lid)."""
    if axis == "x":
        ym = (y0 + y1) / 2
        xa, xb = x0 - over, x1 + over
        ya, yb = y0 - over, y1 + over
        slope = h / ((y1 - y0) / 2)
        za = z - over * slope
        v = [(xa, ya, za), (xb, ya, za), (xb, ym, z + h), (xa, ym, z + h), (xa, yb, za), (xb, yb, za)]
        add_faces(k, v, [[0, 1, 2, 3], [5, 4, 3, 2]], [col, col])
        lo = [(p[0], p[1], p[2] - thick) for p in v]
        add_faces(k, lo, [[3, 2, 1, 0], [2, 3, 4, 5]], [col_under or col] * 2)
        rim = [[0, 3, 3 + 6, 0 + 6], [3, 4, 4 + 6, 3 + 6], [1, 0, 6, 7], [4, 5, 11, 10], [2, 1, 7, 8], [5, 2, 8, 11]]
        add_faces(k, v + lo, rim, [col] * len(rim))
        if end:
            for x in (x0, x1):
                tri2(k, (x, y0, z), (x, y1, z), (x, ym, z + h - 0.02), end, t=0.03)
    else:
        xm = (x0 + x1) / 2
        xa, xb = x0 - over, x1 + over
        ya, yb = y0 - over, y1 + over
        slope = h / ((x1 - x0) / 2)
        za = z - over * slope
        v = [(xa, ya, za), (xa, yb, za), (xm, yb, z + h), (xm, ya, z + h), (xb, ya, za), (xb, yb, za)]
        add_faces(k, v, [[0, 1, 2, 3], [5, 4, 3, 2]], [col, col])
        lo = [(p[0], p[1], p[2] - thick) for p in v]
        add_faces(k, lo, [[3, 2, 1, 0], [2, 3, 4, 5]], [col_under or col] * 2)
        rim = [[0, 3, 9, 6], [3, 4, 10, 9], [1, 0, 6, 7], [4, 5, 11, 10], [2, 1, 7, 8], [5, 2, 8, 11]]
        add_faces(k, v + lo, rim, [col] * len(rim))
        if end:
            for y in (y0, y1):
                tri2(k, (x0, y, z), (x1, y, z), (xm, y, z + h - 0.02), end, t=0.03)


def hip(k, x0, x1, y0, y1, z, h, col, over=0.1, ridge=0.45, lift=0.0, col2=None, thick=0.06):
    """A hipped roof; ridge is the ridge length as a fraction of the long side. lift > 0 turns the eave corners up
    (pagoda / Edo roofs); col2 colours the hip triangles (the short ends)."""
    xa, xb, ya, yb = x0 - over, x1 + over, y0 - over, y1 + over
    cx, cy = (xa + xb) / 2, (ya + yb) / 2
    w, d = xb - xa, yb - ya
    if w >= d:
        r = w * ridge / 2
        top = [(cx - r, cy, z + h), (cx + r, cy, z + h)]
    else:
        r = d * ridge / 2
        top = [(cx, cy - r, z + h), (cx, cy + r, z + h)]
    zl = z + lift
    # eave ring: corners lifted, edge middles sagging to z
    e = [(xa, ya, zl), (cx, ya, z), (xb, ya, zl), (xb, cy, z), (xb, yb, zl), (cx, yb, z), (xa, yb, zl), (xa, cy, z)]
    v = e + top
    t0, t1 = 8, 9
    c2 = col2 or col
    if w >= d:
        faces = [[0, 1, t0], [1, 2, t1, t0], [2, 3, t1], [3, 4, t1], [4, 5, t0, t1], [5, 6, t0], [6, 7, t0], [7, 0, t0]]
        cols = [col, col, c2, c2, col, col, c2, c2]
    else:
        faces = [[0, 1, t0], [1, 2, t0], [2, 3, t0, t1], [3, 4, t1], [4, 5, t1], [5, 6, t1], [6, 7, t1, t0], [7, 0, t0]]
        cols = [c2, c2, col, col, c2, c2, col, col]
    add_faces(k, v, faces, cols)
    lo = [(p[0], p[1], p[2] - thick) for p in e]
    add_faces(k, e + lo, [[(i + 1) % 8, i, 8 + i, 8 + (i + 1) % 8] for i in range(8)], [col] * 8)
    add_faces(k, lo, [list(range(8))], [col])


def pyramid_roof(k, cx, cy, w, d, z, h, col, over=0.08, col2=None):
    hip(k, cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, z, h, col, over=over, ridge=0.0001, col2=col2)


def flat_roof(k, x0, x1, y0, y1, z, col, rim=None, rim_h=0.08, rim_w=0.06):
    blk(k, x0, y0, z, x1, y1, z + 0.04, col)
    if rim:
        for a in ((x0, y0, x1, y0 + rim_w), (x0, y1 - rim_w, x1, y1), (x0, y0, x0 + rim_w, y1), (x1 - rim_w, y0, x1, y1)):
            blk(k, a[0], a[1], z, a[2], a[3], z + rim_h, rim)


def crenels(k, x0, y0, x1, y1, z, col, n=None, h=0.12, w=0.1, thick=None):
    """Merlons along the segment (x0,y0)-(x1,y1) on top of a wall at height z."""
    L = math.hypot(x1 - x0, y1 - y0)
    n = n or max(2, int(L / (w * 2.2)))
    t = thick or w
    for i in range(n):
        u = (i + 0.5) / n
        x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        bx(k, (x, y, z + h / 2), (w if x1 != x0 else t, w if y1 != y0 else t, h), col)


# ------------------------------------------------------------------ wall details
def on_wall(k, face, a, z, w, h, col, plane, depth=0.03, out=0.0):
    """A flush panel (window, door, sign) on a wall. face 'f' = the -Y wall at y=plane, a = x; 'r' = the +X wall at
    x=plane, a = y; 'b' = +Y wall, 'l' = -X wall. z is the panel's bottom."""
    if face == "f":
        bx(k, (a, plane - depth / 2 + depth * 0.3 - out, z + h / 2), (w, depth, h), col)
    elif face == "r":
        bx(k, (plane + depth / 2 - depth * 0.3 + out, a, z + h / 2), (depth, w, h), col)
    elif face == "b":
        bx(k, (a, plane + depth / 2 - depth * 0.3 + out, z + h / 2), (w, depth, h), col)
    else:
        bx(k, (plane - depth / 2 + depth * 0.3 - out, a, z + h / 2), (depth, w, h), col)


def windows(k, face, plane, a0, a1, z, n, w, h, col, frame=None, sill=None):
    for i in range(n):
        a = a0 + (a1 - a0) * (i + 0.5) / n
        if frame:
            on_wall(k, face, a, z - 0.025, w + 0.05, h + 0.05, frame, plane, depth=0.02)
        on_wall(k, face, a, z, w, h, col, plane, depth=0.035)
        if sill:
            on_wall(k, face, a, z - 0.04, w + 0.08, 0.035, sill, plane, depth=0.06)


def door(k, face, plane, a, w, h, col, frame=None, z=0.0):
    if frame:
        on_wall(k, face, a, z, w + 0.06, h + 0.04, frame, plane, depth=0.025)
    on_wall(k, face, a, z, w, h, col, plane, depth=0.04)


# ------------------------------------------------------------------ props (storytelling)
def barrel(k, c, col="t_plank", band="t_iron", h=0.28, r=0.11):
    c = Vector(c)
    cyl(k, c, c + V(0, 0, h), r, col, sides=8)
    for z in (0.25, 0.75):
        cyl(k, c + V(0, 0, h * z - 0.012), c + V(0, 0, h * z + 0.012), r * 1.08, band, sides=8)


def crate(k, c, s=0.22, col="t_plank", rot=0):
    c = Vector(c)
    cb(k, c + V(0, 0, s / 2), (s, s, s), col, bevel=0.12, rot=(0, 0, rot))


def sack(k, c, col="t_hide", s=0.2):
    c = Vector(c)
    cb(k, c + V(0, 0, s * 0.45), (s, s * 0.85, s * 0.9), col, bevel=0.4)


def pot(k, c, col="t_clay", h=0.26, r=0.1):
    c = Vector(c)
    cyl(k, c, c + V(0, 0, h * 0.55), r * 0.6, col, r1=r, sides=7)
    cyl(k, c + V(0, 0, h * 0.55), c + V(0, 0, h * 0.85), r, col, r1=r * 0.45, sides=7)
    cyl(k, c + V(0, 0, h * 0.85), c + V(0, 0, h), r * 0.35, col, r1=r * 0.45, sides=7)


def amphora(k, c, col="t_clay", h=0.32):
    c = Vector(c)
    cyl(k, c, c + V(0, 0, h * 0.25), 0.02, col, r1=0.075, sides=6)
    cyl(k, c + V(0, 0, h * 0.25), c + V(0, 0, h * 0.7), 0.075, col, r1=0.06, sides=6)
    cyl(k, c + V(0, 0, h * 0.7), c + V(0, 0, h), 0.03, col, sides=6)


def logs(k, c, n=3, L=0.45, r=0.07, col="t_log", end="t_log_end", axis="x"):
    c = Vector(c)
    pos = [(0, 0), (1, 0), (-1, 0), (0.5, 1), (-0.5, 1), (0, 2)][:n]
    for a, b in pos:
        off = V(0, a * r * 2, r + b * r * 1.7) if axis == "x" else V(a * r * 2, 0, r + b * r * 1.7)
        d = V(L / 2, 0, 0) if axis == "x" else V(0, L / 2, 0)
        cyl(k, c + off - d, c + off + d, r, col, sides=6)
        cyl(k, c + off + d, c + off + d * 1.03, r * 0.8, end, sides=6)


def lantern(k, c, col="glow_amber", body="t_lacquer", s=0.11):
    c = Vector(c)
    cb(k, c, (s, s, s * 1.3), col, bevel=0.3)
    bx(k, c + V(0, 0, s * 0.72), (s * 0.7, s * 0.7, s * 0.15), body)
    bx(k, c - V(0, 0, s * 0.72), (s * 0.7, s * 0.7, s * 0.15), body)


def flag(k, base, h, col, w=0.32, fh=0.2, pole_col="t_log_dark", tip="t_gold", d=(-1, 0), swallow=False):
    """A pole with a flag; d is the direction the flag flies in (x, y)."""
    base = Vector(base)
    pole(k, base, base + V(0, 0, h), 0.035, pole_col)
    cb(k, base + V(0, 0, h + 0.03), (0.06, 0.06, 0.06), tip, bevel=0.3)
    dx, dy = d
    p0 = base + V(0, 0, h - 0.02)
    p1 = p0 + V(dx * w, dy * w, -0.02)
    p2 = p1 + V(0, 0, -fh)
    p3 = p0 + V(0, 0, -fh)
    if swallow:
        mid = (p1 + p2) / 2 - V(dx * w * 0.3, dy * w * 0.3, 0)
        quad2(k, p0, p1, mid, p3, col)
        tri2(k, p1, p2, mid, col)
        quad2(k, p0, mid, p2, p3, col)
    else:
        quad2(k, p0, p1, p2, p3, col)


def banner(k, face, plane, a, z, w, h, col, trim=None):
    """A cloth banner hanging down a wall (top at z)."""
    on_wall(k, face, a, z - h, w, h, col, plane, depth=0.025, out=0.01)
    if trim:
        on_wall(k, face, a, z - 0.04, w + 0.04, 0.04, trim, plane, depth=0.035, out=0.01)
        on_wall(k, face, a, z - h - 0.03, w * 0.5, 0.04, trim, plane, depth=0.03, out=0.01)


def smoke(k, c, n=3, s=0.12, col="t_smoke", rng=None, drift=(0.08, 0.04)):
    """Chunky puff clusters rising and drifting: each step is a big blob with two smaller lobes beside it, so the
    plume reads as cloud even at 1x (a single cube per step read as a stick)."""
    c = Vector(c)
    s = max(s, 0.13)
    cols = [col, "t_smoke_light", col, "t_smoke_light"]
    for i in range(n):
        f = 1 + i * 0.4
        r = s * f
        p = c + V(drift[0] * i * 1.6, drift[1] * i * 1.6, i * s * 1.5)
        rot = rng.uniform(0, 40) if rng else i * 17
        cb(k, p, (r * 1.3, r * 1.3, r * 1.1), cols[i % 4], bevel=0.45, rot=(0, 0, rot))
        a = math.radians(rot + 35)
        for sgn, cc in ((1, cols[(i + 1) % 4]), (-1, col)):
            q = p + V(math.cos(a) * r * 0.75 * sgn, math.sin(a) * r * 0.75 * sgn, -r * 0.25)
            cb(k, q, (r * 0.85, r * 0.85, r * 0.75), cc, bevel=0.45, rot=(0, 0, rot + 20))


def awning(k, x0, x1, y, z, depth, cols, n=5, drop=0.12, face="f"):
    """A striped sloping cloth awning along a wall (face f: wall at y, sloping toward -Y; r: wall at x=y, toward +X)."""
    for i in range(n):
        a0 = x0 + (x1 - x0) * i / n
        a1 = x0 + (x1 - x0) * (i + 1) / n
        c = cols[i % len(cols)]
        if face == "f":
            quad2(k, (a0, y, z), (a1, y, z), (a1, y - depth, z - drop), (a0, y - depth, z - drop), c, t=0.025)
            quad2(k, (a0, y - depth, z - drop), (a1, y - depth, z - drop), (a1, y - depth, z - drop - 0.06),
                  (a0, y - depth, z - drop - 0.06), c, t=0.02)
        else:
            quad2(k, (y, a0, z), (y, a1, z), (y + depth, a1, z - drop), (y + depth, a0, z - drop), c, t=0.025)
            quad2(k, (y + depth, a0, z - drop), (y + depth, a1, z - drop), (y + depth, a1, z - drop - 0.06),
                  (y + depth, a0, z - drop - 0.06), c, t=0.02)


def stall(k, c, w, d, cols, goods=("t_crop", "t_clay", "t_cloth_red"), post="t_log", top=0.5, rng=None, table="t_plank"):
    """A market stall: a table of goods under a striped canopy on four posts. c is its centre on the ground."""
    c = Vector(c)
    x0, x1, y0, y1 = c.x - w / 2, c.x + w / 2, c.y - d / 2, c.y + d / 2
    blk(k, x0 + 0.03, y0 + 0.03, 0.0, x1 - 0.03, y1 - 0.03, 0.2, table)
    for i, g in enumerate(goods):
        u = x0 + w * (i + 0.5) / len(goods)
        cb(k, (u, c.y - d * 0.15, 0.24), (w / len(goods) * 0.7, d * 0.4, 0.08), g, bevel=0.4)
    for x in (x0, x1):
        for y in (y0, y1):
            pole(k, (x, y, 0), (x, y, top + (0.08 if y > c.y else 0)), 0.035, post)
    n = 4
    for i in range(n):
        a0 = x0 - 0.04 + (w + 0.08) * i / n
        a1 = x0 - 0.04 + (w + 0.08) * (i + 1) / n
        quad2(k, (a0, y1 + 0.04, top + 0.12), (a1, y1 + 0.04, top + 0.12), (a1, y0 - 0.1, top - 0.02), (a0, y0 - 0.1, top - 0.02),
              cols[i % len(cols)], t=0.025)
        quad2(k, (a0, y0 - 0.1, top - 0.02), (a1, y0 - 0.1, top - 0.02), (a1, y0 - 0.1, top - 0.09), (a0, y0 - 0.1, top - 0.09),
              cols[i % len(cols)], t=0.02)


def cart(k, c, rot=0, col="t_plank", wheel="t_log_dark", load=None):
    c = Vector(c)
    a = math.radians(rot)
    u, v = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
    cb(k, c + V(0, 0, 0.17), (0.0, 0, 0), col) if False else None
    k.box(None, (0.4, 0.24, 0.07), col, R, mat=kit.basis_mat(u, v, V(0, 0, 1), c + V(0, 0, 0.16)))
    for s in (-1, 1):
        k.box(None, (0.4, 0.02, 0.08), col, R, mat=kit.basis_mat(u, v, V(0, 0, 1), c + v * s * 0.12 + V(0, 0, 0.22)))
        cyl(k, c + v * s * 0.13 + u * 0.03, c + v * s * 0.16 + u * 0.03, 0.09, wheel, sides=8)
    pole(k, c - u * 0.2 + V(0, 0, 0.15), c - u * 0.45 + V(0, 0, 0.05), 0.025, wheel)
    if load:
        for i, l in enumerate(load):
            cb(k, c + u * (-0.1 + 0.1 * i) + V(0, 0, 0.25), (0.11, 0.16, 0.1), l, bevel=0.4)


def fire(k, c, s, rng, stones="t_rock", wood="t_log_dark"):
    """A campfire: a ring of stones, crossed logs and blocky flames (emissive)."""
    c = Vector(c)
    for i in range(7):
        a = 2 * math.pi * i / 7
        cb(k, c + V(math.cos(a) * s * 0.55, math.sin(a) * s * 0.55, s * 0.06), (s * 0.2, s * 0.2, s * 0.13), stones,
           bevel=0.35, rot=(0, 0, i * 23))
    for i in range(3):
        a = math.pi * i / 3
        d = V(math.cos(a), math.sin(a), 0) * s * 0.4
        pole(k, c - d + V(0, 0, 0.03), c + d + V(0, 0, 0.06), s * 0.08, wood)
    for i in range(4):
        a = 2 * math.pi * i / 4 + rng.uniform(-0.3, 0.3)
        r = s * 0.13
        h = s * rng.uniform(0.3, 0.45)
        cb(k, c + V(math.cos(a) * r, math.sin(a) * r, h / 2 + 0.03), (s * 0.2, s * 0.2, h), "glow_orange", bevel=0.2,
           rot=(0, 0, rng.uniform(0, 45)))
    cb(k, c + V(0, 0, s * 0.32), (s * 0.26, s * 0.26, s * 0.42), "glow_amber", bevel=0.2, rot=(0, 0, 45))
    cb(k, c + V(0, 0, s * 0.58), (s * 0.13, s * 0.13, s * 0.22), "glow_gold", bevel=0.2, rot=(0, 0, 20))


def brazier(k, c, h=0.3, col="t_bronze", stand="t_iron"):
    c = Vector(c)
    for i in range(3):
        a = 2 * math.pi * i / 3
        pole(k, c + V(math.cos(a) * 0.07, math.sin(a) * 0.07, 0), c + V(0, 0, h * 0.8), 0.025, stand)
    cyl(k, c + V(0, 0, h * 0.75), c + V(0, 0, h), 0.05, col, r1=0.09, sides=8)
    cb(k, c + V(0, 0, h + 0.05), (0.1, 0.1, 0.12), "glow_orange", bevel=0.3, rot=(0, 0, 45))
    cb(k, c + V(0, 0, h + 0.1), (0.05, 0.05, 0.08), "glow_gold", bevel=0.3)


def tree(k, c, s=1.0, rng=None, kind="round"):
    c = Vector(c)
    rng = rng or rnd(int(abs(c.x * 100 + c.y * 37)))
    if kind == "pine":
        cb(k, c + V(0, 0, 0.12 * s), (0.1 * s, 0.1 * s, 0.24 * s), "t_trunk", bevel=0.2)
        w, z = 0.62 * s, 0.18 * s
        for i in range(3):
            th = 0.34 * s
            cb(k, c + V(0, 0, z + th / 2), (w, w, th), ("t_pine", "t_pine_dark")[i % 2], bevel=0.15, taper=(0.4, 0.4),
               rot=(0, 0, 45 * (i % 2)))
            z += th * 0.68
            w *= 0.74
        return
    if kind == "palm":
        top = c + V(0.08 * s, 0, 0.75 * s)
        pole(k, c, top, 0.06 * s, "t_trunk")
        for i in range(6):
            a = 2 * math.pi * i / 6 + 0.3
            d = V(math.cos(a), math.sin(a), 0)
            quad2(k, top + d * 0.03 - d.cross(V(0, 0, 1)) * 0.05 * s, top + d * 0.03 + d.cross(V(0, 0, 1)) * 0.05 * s,
                  top + d * 0.34 * s + V(0, 0, -0.14 * s), top + d * 0.34 * s + V(0, 0, -0.14 * s) - d * 0.01,
                  ("t_palm", "t_leaf_dark")[i % 2], t=0.03)
        return
    if kind == "cypress":
        cb(k, c + V(0, 0, 0.1 * s), (0.08 * s, 0.08 * s, 0.2 * s), "t_trunk", bevel=0.2)
        cb(k, c + V(0, 0, 0.5 * s), (0.22 * s, 0.22 * s, 0.75 * s), "t_pine", bevel=0.35, taper=(0.45, 0.45))
        return
    leaf = {"round": ("t_leaf", "t_leaf_dark", "t_leaf_light"), "blossom": ("t_blossom", "t_blossom_dark", "t_blossom"),
            "dry": ("t_crop_dark", "t_leaf_dark", "t_crop")}[kind]
    cb(k, c + V(0, 0, 0.2 * s), (0.1 * s, 0.1 * s, 0.4 * s), "t_trunk", bevel=0.2)
    cb(k, c + V(0, 0, 0.52 * s), (0.52 * s, 0.52 * s, 0.38 * s), leaf[0], bevel=0.3, rot=(0, 0, rng.uniform(0, 30)))
    for i in range(3):
        a = 2 * math.pi * i / 3 + rng.uniform(-0.4, 0.4)
        cb(k, c + V(math.cos(a) * 0.17 * s, math.sin(a) * 0.17 * s, (0.5 + rng.uniform(0, 0.2)) * s),
           (0.3 * s, 0.3 * s, 0.26 * s), leaf[1 + i % 2], bevel=0.3, rot=(0, 0, rng.uniform(0, 45)))


def bush(k, c, s=1.0, col="t_leaf", col2="t_leaf_dark", rng=None):
    c = Vector(c)
    rng = rng or rnd(int(abs(c.x * 71 + c.y * 13)))
    cb(k, c + V(0, 0, 0.09 * s), (0.26 * s, 0.24 * s, 0.18 * s), col, bevel=0.35, rot=(0, 0, rng.uniform(0, 40)))
    cb(k, c + V(0.06 * s, -0.04 * s, 0.17 * s), (0.15 * s, 0.15 * s, 0.12 * s), col2, bevel=0.35)


def rock(k, c, s=1.0, col="t_rock", rot=0):
    c = Vector(c)
    cb(k, c + V(0, 0, 0.07 * s), (0.22 * s, 0.18 * s, 0.14 * s), col, bevel=0.35, rot=(0, 0, rot), taper=(0.8, 0.8))


def field(k, x0, x1, y0, y1, crop, soil="t_dirt_dark", rows=4, axis="x", h=0.08, z=0.0):
    """Crop rows on a soil bed."""
    blk(k, x0, y0, z, x1, y1, z + 0.03, soil)
    for i in range(rows):
        if axis == "x":
            a0 = y0 + (y1 - y0) * (i + 0.18) / rows
            a1 = y0 + (y1 - y0) * (i + 0.82) / rows
            blk(k, x0 + 0.04, a0, z + 0.03, x1 - 0.04, a1, z + 0.03 + h, crop, bevel=0.3)
        else:
            a0 = x0 + (x1 - x0) * (i + 0.18) / rows
            a1 = x0 + (x1 - x0) * (i + 0.82) / rows
            blk(k, a0, y0 + 0.04, z + 0.03, a1, y1 - 0.04, z + 0.03 + h, crop, bevel=0.3)


def fence(k, pts, h=0.18, col="t_log", post=None, rails=2, w=0.03):
    post = post or col
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya)
        n = max(1, int(L / 0.28))
        for i in range(n + 1):
            u = i / n
            x, y = xa + (xb - xa) * u, ya + (yb - ya) * u
            pole(k, (x, y, 0), (x, y, h), w * 1.4, post)
        for r in range(rails):
            z = h * (0.4 + 0.45 * r / max(1, rails - 1)) if rails > 1 else h * 0.7
            pole(k, (xa, ya, z), (xb, yb, z), w, col)


def palisade(k, pts, h=0.45, col="t_log", tip="t_log_dark", r=0.05):
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya)
        n = max(1, int(L / (r * 1.9)))
        for i in range(n):
            u = (i + 0.5) / n
            x, y = xa + (xb - xa) * u, ya + (yb - ya) * u
            hh = h * (0.92 + 0.08 * ((i * 7) % 3) / 2)
            cyl(k, (x, y, 0), (x, y, hh), r, col, sides=6)
            cone(k, (x, y, hh), r, 0.08, tip, sides=6)


def wall_run(k, pts, h, t, col, cap=None, crenel=None, bevel=0.0):
    """A thick wall along a polyline, optional cap course and merlons."""
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        x0, x1 = min(xa, xb) - t / 2, max(xa, xb) + t / 2
        y0, y1 = min(ya, yb) - t / 2, max(ya, yb) + t / 2
        blk(k, x0, y0, 0, x1, y1, h, col, bevel=bevel)
        if cap:
            blk(k, x0 - 0.02, y0 - 0.02, h, x1 + 0.02, y1 + 0.02, h + 0.05, cap)
        if crenel:
            crenels(k, xa, ya, xb, yb, h + (0.05 if cap else 0), crenel, w=t * 0.8, thick=t * 0.9)


def column(k, c, h, r, col, cap=None, base=None, sides=8):
    c = Vector(c)
    cyl(k, c, c + V(0, 0, h), r, col, sides=sides)
    if base:
        cb(k, c + V(0, 0, 0.03), (r * 2.6, r * 2.6, 0.06), base, bevel=0.2)
    if cap:
        cb(k, c + V(0, 0, h - 0.02), (r * 2.6, r * 2.6, 0.06), cap, bevel=0.2)


def steps(k, cx, cy, w, d, n, h, col, col2=None, shrink=0.12):
    """A stepped plinth: n steps, each h tall, shrinking by `shrink` on each side."""
    for i in range(n):
        s = shrink * i
        blk(k, cx - w / 2 + s, cy - d / 2 + s, h * i, cx + w / 2 - s, cy + d / 2 - s, h * (i + 1),
            col2 if (col2 and i % 2) else col, bevel=0.1)
    return h * n


def pad(k, L, col, inset=0.06, h=0.05, col2=None, bevel=0.25, inner=0.16):
    """The building's lot: a low slab filling the footprint; col2 paints an inner patch (a yard on a grass lot)."""
    a = L - inset
    blk(k, -a, -a, 0, a, a, h, col, bevel=bevel)
    if col2:
        b = a - inner
        blk(k, -b, -b, h - 0.01, b, b, h + 0.005, col2)
    return h


def grow(k, fn, origin=(0, 0, 0), s=1.0, rot=0.0, move=(0, 0, 0)):
    """Run fn() (which adds geometry) and scale what it added by s about origin, turn it by rot degrees about Z and
    move it: reuse one builder at several sizes, angles and places."""
    n0 = len(k.v)
    fn()
    o = Vector(origin)
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    for i in range(n0, len(k.v)):
        p = (k.v[i] - o) * s
        k.v[i] = o + Vector((p.x * ca - p.y * sa, p.x * sa + p.y * ca, p.z)) + Vector(move)


def wgrid(k, face, plane, a0, a1, z0, z1, nx, ny, w, h, col, frame=None, sill=None):
    """A grid of nx x ny windows on a wall between a0..a1 and z0..z1 (z = window bottoms spread evenly)."""
    for j in range(ny):
        z = z0 + (z1 - z0) * (j + 0.5) / ny - h / 2
        windows(k, face, plane, a0, a1, z, nx, w, h, col, frame=frame, sill=sill)


def mansard(k, x0, x1, y0, y1, z, h, col, top=None, inset=0.18, dormers=0, dormer_col=None, win="t_window"):
    """A mansard: steep sides rising to a flat top, with dormer windows on the front and right."""
    blk(k, x0, y0, z, x1, y1, z + h, col, taper=((x1 - x0 - 2 * inset) / (x1 - x0), (y1 - y0 - 2 * inset) / (y1 - y0)))
    blk(k, x0 + inset, y0 + inset, z + h, x1 - inset, y1 - inset, z + h + 0.04, top or col)
    dc = dormer_col or col
    for i in range(dormers):
        a = x0 + (x1 - x0) * (i + 0.5) / dormers
        blk(k, a - 0.08, y0 + inset * 0.3 - 0.06, z + 0.04, a + 0.08, y0 + inset * 0.3 + 0.1, z + h * 0.75, dc)
        on_wall(k, "f", a, z + 0.08, 0.08, h * 0.4, win, y0 + inset * 0.3 - 0.06)
        b = y0 + (y1 - y0) * (i + 0.5) / dormers
        blk(k, x1 - inset * 0.3 - 0.1, b - 0.08, z + 0.04, x1 - inset * 0.3 + 0.06, b + 0.08, z + h * 0.75, dc)
        on_wall(k, "r", b, z + 0.08, 0.08, h * 0.4, win, x1 - inset * 0.3 + 0.06)


def sawtooth(k, x0, x1, y0, y1, z, n, h, col, glass="t_glass"):
    """A factory's sawtooth roof: n teeth along x, each a steep glazed face toward -X... (lit side) and a sloped back."""
    w = (x1 - x0) / n
    for i in range(n):
        a = x0 + i * w
        v = [(a, y0, z), (a + w, y0, z), (a + w, y1, z), (a, y1, z), (a, y0, z + h), (a, y1, z + h)]
        add_faces(k, v, [[0, 3, 5, 4], [1, 4, 5, 2], [0, 4, 1], [3, 2, 5]], [glass, col, col, col])


def stack(k, c, r, h, col="t_brick", band="t_brick_dark", smoke_n=3, rng=None, top=None):
    """A tall round smokestack with bands and smoke."""
    c = Vector(c)
    cyl(k, c, c + V(0, 0, h), r, col, r1=r * 0.78, sides=8)
    for z in (0.3, 0.6):
        cyl(k, c + V(0, 0, h * z), c + V(0, 0, h * z + 0.05), r * (1 - 0.22 * z) + 0.015, band, sides=8)
    cyl(k, c + V(0, 0, h - 0.08), c + V(0, 0, h + 0.02), r * 0.9, top or band, sides=8)
    if smoke_n:
        smoke(k, c + V(0.02, 0, h + 0.15), n=smoke_n, s=r * 1.2, rng=rng)


def colonnade(k, x0, x1, y, z, h, n, r, col, cap=None, axis="x"):
    for i in range(n):
        a = x0 + (x1 - x0) * i / max(1, n - 1)
        p = (a, y, z) if axis == "x" else (y, a, z)
        column(k, p, h, r, col, cap=cap or col, base=cap or col)


def car(k, c, col="t_paint_red", rot=0, s=1.0):
    c = Vector(c)
    cb(k, c + V(0, 0, 0.09 * s), (0.42 * s, 0.2 * s, 0.1 * s), col, bevel=0.3, rot=(0, 0, rot))
    cb(k, c + V(-0.03 * s, 0, 0.17 * s), (0.22 * s, 0.17 * s, 0.09 * s), "t_window", bevel=0.25, rot=(0, 0, rot))
    a = math.radians(rot)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = V(sx * 0.13 * s, sy * 0.1 * s, 0.05 * s)
            p = V(p.x * math.cos(a) - p.y * math.sin(a), p.x * math.sin(a) + p.y * math.cos(a), p.z)
            cb(k, c + p, (0.08 * s, 0.03 * s, 0.08 * s), "t_black", bevel=0.3, rot=(0, 0, rot))


def sign(k, face, plane, a, z, w, h, col, text_col=None):
    on_wall(k, face, a, z, w, h, col, plane, depth=0.04, out=0.02)
    if text_col:
        for i in range(3):
            on_wall(k, face, a - w * 0.3 + i * w * 0.3, z + h * 0.3, w * 0.18, h * 0.4, text_col, plane, depth=0.05, out=0.02)
