"""
The battlefield prop kit: registry, palette and low-poly helpers shared by the prop modules.

Props are static meshes in world units (1 unit = 11.5 sim px, WorldScale.U; a 1.0-scale soldier stands ~1.0 unit tall to
the crown in the game, ~1.2 with his helmet: props/gear.py sizes things in metres by that).
Blender axes as in the unit kit: Z up, the prop's front faces -Y, origin on the ground at its foot.

Every face takes one palette colour (kit.PALETTE + PALETTE_EXTRA below, all named prop_*). Three special families:
- prop_tint* (pure greys): recoloured in the game per instance (banners and tents in the enemy army's colour, a
  plinth in its company's colour, grass and rocks in the region's colour). The grey is kept as the shade.
- glow_* (the kit's): emissive; flames flicker in the game (shaders/prop3d.gdshader).
- lamp_*: lit at dusk and night only (windows, lanterns, searchlights, neon panels); dark glass by day.
Register a prop with @prop(name, group, ...) and a builder fn(k, rng) that adds geometry to a kit.Kit.
"""
import math
import random

import bpy  # noqa: F401  (bmesh needs bpy loaded first)
import bmesh
from mathutils import Vector

import kit

PALETTE_EXTRA = {
    # recoloured in the game (keep these pure greys: the importer recognises them by value)
    "prop_tint": "#ffffff", "prop_tint_mid": "#c8c8c8", "prop_tint_dark": "#969696", "prop_tint_deep": "#646464",
    # foliage: the kit's muted, earthy greens (tunic_green, green) and their darker shades
    "prop_leaf": "#5f7d3b", "prop_leaf_dark": "#47612e", "prop_leaf_light": "#7c9449",
    "prop_pine": "#3f5d3b", "prop_pine_dark": "#2f472d", "prop_birch_leaf": "#8a9a4e", "prop_birch_leaf_dark": "#6b7c3a",
    "prop_palm": "#6a8a3e", "prop_palm_dark": "#4e6b2e", "prop_jungle": "#46703c", "prop_jungle_dark": "#33552d",
    "prop_jungle_light": "#62874a", "prop_dry": "#9c8a55", "prop_dry_dark": "#76683f", "prop_acacia": "#7d8a45",
    "prop_acacia_dark": "#5f6b34", "prop_cactus": "#6a8a50", "prop_cactus_dark": "#4f6b3c", "prop_cypress": "#3a5434",
    "prop_willow": "#7f9452", "prop_willow_dark": "#617541", "prop_autumn": "#b07a35", "prop_autumn_dark": "#86572a",
    "prop_snow": "#ece8e0", "prop_snow_shade": "#c9cdd2", "prop_ice": "#a9c8d6",
    # bark and wood (the kit's wood / leather family)
    "prop_bark": "#6a4a30", "prop_bark_dark": "#473220", "prop_birch_bark": "#e2dccb", "prop_birch_mark": "#3a332c",
    "prop_palm_bark": "#8a6b45", "prop_palm_bark_dark": "#6a4f31", "prop_dead_wood": "#7d6e60",
    "prop_dead_wood_dark": "#564b41", "prop_char": "#2e2824", "prop_plank": "#8f6a42", "prop_plank_dark": "#64482c",
    # flowers
    "prop_flower_red": "#c8413a", "prop_flower_yellow": "#e8c54a", "prop_flower_white": "#efe9dc",
    "prop_flower_blue": "#5b74c9", "prop_flower_purple": "#9a5ab8", "prop_stem": "#4a7a32",
    # camp
    "prop_canvas": "#d9cba5", "prop_canvas_dark": "#a8986f", "prop_rope": "#b59c6a", "prop_sack": "#c2ab7c",
    "prop_sack_dark": "#977f55", "prop_hoop": "#4a4440", "prop_stone": "#8f8b83", "prop_stone_dark": "#625e58",
    "prop_stone_light": "#bdb8ac", "prop_ash": "#4a4540",
    # metal and bone
    "prop_steel": "#c3c9cf", "prop_steel_dark": "#7c848c", "prop_rust": "#8a4a2a", "prop_rust_dark": "#5e3220",
    "prop_brass": "#c9a03a", "prop_bone": "#e3d8bd", "prop_bone_dark": "#b3a585",
    # modern and future
    "prop_sandbag": "#b8a274", "prop_sandbag_dark": "#8f7a52", "prop_olive": "#55603a", "prop_olive_dark": "#3c4428",
    "prop_concrete": "#9a978e", "prop_scifi": "#b8c2cc", "prop_scifi_dark": "#4a5560", "prop_crystal": "#7b5bd6",
    "prop_alien_leaf": "#3fae9a", "prop_alien_leaf_dark": "#2a7f70", "prop_alien_stem": "#5a3d7a",
    # ground marks
    "prop_scorch": "#2a2420", "prop_scorch_mid": "#3d332a", "prop_mud": "#5a4530", "prop_mud_dark": "#463420",
    "prop_water": "#3f6f86", "prop_water_light": "#6a98aa",
    # the placement board
    "prop_socket": "#2e2822", "prop_marker": "#ece0bc", "prop_marker_shade": "#b9ab88",
    "prop_gold": "#f0c64a", "prop_gold_dark": "#a87a22", "prop_royal": "#3d2670", "prop_royal_dark": "#25174a",
    # night lights (a third material: glowing at dusk and night only)
    "lamp_warm": "#ffc768", "lamp_white": "#eef2ff", "lamp_red": "#ff5a3a", "lamp_cyan": "#5cefff",
}
TINT = ("prop_tint", "prop_tint_mid", "prop_tint_dark", "prop_tint_deep")

PROPS = {}  # name -> {"fn", "group", "sway", "shadow", "flat", "fit", "seed"}
GROUPS = ["tree", "bush", "grass", "flower", "rock", "camp", "fire", "debris", "modern", "future", "decal", "board",
          "globe"]


def prop(name, group, sway=0.0, shadow=True, flat=False, fit=False, seed=None, cloth=0.0, billow=0.0):
    """Register a prop builder. sway: wind sway (0 = none, 1 = grass); shadow: casts shadows in the game;
    flat: lies on the ground (decals: no shadow, drawn first); fit: a 1x1 footprint the game stretches to a plot;
    cloth: its prop_tint* faces flap like a flag (flying +X from a pole at x = 0); billow: they breathe like canvas."""
    assert group in GROUPS, group

    def deco(fn):
        PROPS[name] = {"fn": fn, "group": group, "sway": sway, "shadow": shadow and not flat, "flat": flat, "fit": fit,
                       "cloth": cloth, "billow": billow,
                       "seed": seed if seed is not None else sum(map(ord, name)) * 131}
        return fn
    return deco


# ------------------------------------------------------------------ geometry helpers
R = "root"


def V(*a):
    return Vector(a if len(a) != 1 else a[0])


def add_faces(k, verts, faces, colors):
    """Add a mesh whose faces have their own colours (one k.add per colour, only the vertices each uses)."""
    groups = {}
    for f, c in zip(faces, colors):
        groups.setdefault(c, []).append(f)
    for c, fs in groups.items():
        used = sorted({i for f in fs for i in f})
        m = {i: n for n, i in enumerate(used)}
        k.add([verts[i] for i in used], [[m[i] for i in f] for f in fs], c, R)


def face_normal(verts, f):
    a, b, c = (Vector(verts[i]) for i in f[:3])
    n = (b - a).cross(c - a)
    return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))


def shade_by_normal(verts, faces, top, mid, low, t_hi=0.45, t_lo=-0.2):
    """Two/three-tone colouring: faces facing up take `top`, sideways `mid`, down `low`."""
    out = []
    for f in faces:
        nz = face_normal(verts, f).z
        out.append(top if nz > t_hi else (mid if nz > t_lo else low))
    return out


def ico_verts(sub=1):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    bm.verts.index_update()
    v = [x.co.copy() for x in bm.verts]
    f = [[x.index for x in fa.verts] for fa in bm.faces]
    bm.free()
    return v, f


def blob(k, c, r, rng, colors, sub=1, jit=0.18, squash=(1, 1, 1), floor=None, t_hi=0.35, t_lo=-0.35):
    """A faceted, jittered sphere (foliage clump, rock, sack). colors = (top, side, bottom) or one name."""
    v, f = ico_verts(sub)
    sx, sy, sz = squash
    out = []
    for p in v:
        p = p * (1.0 + rng.uniform(-jit, jit))
        q = Vector((p.x * r * sx, p.y * r * sy, p.z * r * sz)) + Vector(c)
        if floor is not None and q.z < floor:
            q.z = floor
        out.append(q)
    if isinstance(colors, str):
        k.add(out, f, colors, R)
    else:
        add_faces(k, out, f, shade_by_normal(out, f, *colors, t_hi=t_hi, t_lo=t_lo))
    return out


def cone(k, base, h, r, color, sides=7, twist=0.0, tip=(0, 0)):
    base = Vector(base)
    k.cyl(base, base + Vector((tip[0], tip[1], h)), r, 0.0, sides=sides, color=color, bone=R, twist=twist)


def tier(k, base, h, r, top, side, sides=7, twist=0.0, r_top=0.0):
    """A cone or frustum with its slope coloured by facing (sunlit upper faces lighter)."""
    base = Vector(base)
    verts = [base + Vector((r * math.cos(2 * math.pi * i / sides + twist), r * math.sin(2 * math.pi * i / sides + twist), 0))
             for i in range(sides)]
    faces = [list(range(sides))[::-1]]
    cols = [side]
    if r_top <= 0:
        verts.append(base + Vector((0, 0, h)))
        for i in range(sides):
            faces.append([i, (i + 1) % sides, sides])
            cols.append(top if i % 2 == 0 else side)
    else:
        verts += [base + Vector((r_top * math.cos(2 * math.pi * i / sides + twist), r_top * math.sin(2 * math.pi * i / sides + twist), h))
                  for i in range(sides)]
        for i in range(sides):
            faces.append([i, (i + 1) % sides, sides + (i + 1) % sides, sides + i])
            cols.append(top if i % 2 == 0 else side)
        faces.append([sides + i for i in range(sides)])
        cols.append(top)
    add_faces(k, verts, faces, cols)


def trunk(k, base, top, r0, r1, color, sides=6, bend=None, segs=1, rng=None):
    """A tapered trunk, optionally bent through `bend` (a mid point) in `segs` pieces."""
    base, top = Vector(base), Vector(top)
    pts = [base]
    if bend is not None and segs > 1:
        bend = Vector(bend)
        for i in range(1, segs):
            u = i / segs
            pts.append((1 - u) ** 2 * base + 2 * (1 - u) * u * bend + u * u * top)
    pts.append(top)
    for i in range(len(pts) - 1):
        ra = r0 + (r1 - r0) * i / (len(pts) - 1)
        rb = r0 + (r1 - r0) * (i + 1) / (len(pts) - 1)
        k.cyl(pts[i], pts[i + 1] + (pts[i + 1] - pts[i]).normalized() * 0.02, ra, rb, sides=sides, color=color, bone=R,
              twist=(rng.uniform(0, 1) if rng else 0.0))
    return pts


def blade(k, base, d, length, w, color):
    """A grass blade: a thin three-sided spike leaning along d."""
    base, d = Vector(base), Vector(d).normalized()
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 1e-3:
        side = Vector((1, 0, 0))
    side.normalize()
    fwd = side.cross(d).normalized()
    a = base + side * w
    b = base - side * w
    c = base + fwd * w * 0.9
    t = base + d * length
    k.add([a, b, c, t], [[0, 1, 3], [1, 2, 3], [2, 0, 3]], color, R)


def leaf_fan(k, base, d, length, width, color, droop=0.4, segs=2):
    """A palm/fern frond: a flat, drooping, segmented leaf (two-sided wedge)."""
    base, d = Vector(base), Vector(d).normalized()
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 1e-3:
        side = Vector((1, 0, 0))
    side.normalize()
    pts = []
    for i in range(segs + 1):
        u = i / segs
        p = base + d * length * u + Vector((0, 0, -droop * length * u * u))
        wid = width * math.sin(math.pi * min(1.0, u * 1.15 + 0.05)) if i < segs else 0.0
        pts.append((p, wid))
    verts = []
    for p, wid in pts:
        verts += [p + side * wid, p - side * wid, p + Vector((0, 0, 0.02))]
    faces = []
    for i in range(segs):
        a = i * 3
        b = a + 3
        faces += [[a, b, b + 2, a + 2], [a + 2, b + 2, b + 1, a + 1], [a + 1, b + 1, b, a]]
    k.add(verts, faces, color, R)


def disc(k, c, r, color, sides=10, rng=None, jit=0.0, z=0.0, squash=(1, 1)):
    """A flat irregular polygon lying on the ground (decals)."""
    c = Vector(c)
    verts = [c + Vector((0, 0, z))]
    for i in range(sides):
        a = 2 * math.pi * i / sides
        rr = r * (1.0 + (rng.uniform(-jit, jit) if rng else 0.0))
        verts.append(c + Vector((math.cos(a) * rr * squash[0], math.sin(a) * rr * squash[1], z)))
    faces = [[0, 1 + i, 1 + (i + 1) % sides] for i in range(sides)]
    k.add(verts, faces, color, R)
    return verts


def flame(k, c, h, r, rng, n=3):
    """A low-poly flame: nested twisted cones, orange outside, amber and gold inside (emissive)."""
    c = Vector(c)
    for i, (col, s) in enumerate((("glow_orange", 1.0), ("glow_amber", 0.7), ("glow_gold", 0.42))):
        for j in range(n if i == 0 else max(1, n - 1)):
            off = Vector((rng.uniform(-0.3, 0.3) * r * s, rng.uniform(-0.3, 0.3) * r * s, 0)) if j else Vector()
            hh = h * s * rng.uniform(0.75, 1.0) if j else h * s
            cone(k, c + off + Vector((0, 0, 0.01 * i)), hh, r * s * (0.8 if j else 1.0), col, sides=5,
                 twist=rng.uniform(0, 6.28), tip=(rng.uniform(-0.12, 0.12) * r, rng.uniform(-0.12, 0.12) * r))


# ------------------------------------------------------------------ the unit kit's language: bevelled blocks
BEV = 0.22  # the kit's usual chamfer (k.chamfer bevel 0.2-0.3)


def cb(k, c, size, col, bevel=BEV, rot=(0, 0, 0), taper=(1, 1)):
    """A chamfered block (the kit's basic shape): centre c, full size (x, y, z), rot in degrees."""
    k.chamfer(c, size, col, R, bevel=bevel, taper=taper, rot=rot)


def bx(k, c, size, col, rot=(0, 0, 0), taper=(1, 1)):
    """A plain box (thin parts: planks, poles, blades)."""
    k.box(c, size, col, R, taper=taper, rot=rot)


def pole(k, p0, p1, w, col):
    """A square post or beam from p0 to p1, w thick (at least a unit's spear shaft)."""
    k.beam(p0, p1, w, w, col, R)


def cluster(k, c, size, cols, rng, n=3, spread=0.45, bevel=0.3):
    """A voxel cluster (canopy, bush, snow cap): one big bevelled cube and n smaller ones offset round and above it,
    each a little turned. cols cycles through the given colours."""
    c = Vector(c)
    sx, sy, sz = size
    cb(k, c, size, cols[0], bevel=bevel, rot=(0, 0, rng.uniform(-12, 12)))
    for i in range(n):
        a = 2 * math.pi * (i / n) + rng.uniform(-0.4, 0.4)
        s = rng.uniform(0.5, 0.68)
        off = Vector((math.cos(a) * sx * spread, math.sin(a) * sy * spread, rng.uniform(-0.15, 0.3) * sz))
        cb(k, c + off, (sx * s, sy * s, sz * s * rng.uniform(0.85, 1.1)), cols[(i + 1) % len(cols)], bevel=bevel,
           rot=(0, 0, rng.uniform(-30, 30)))


def fire_blocks(k, c, s, rng, n=4):
    """A fire in blocks: an orange base of stacked cubes, an amber middle and a gold core on top (all emissive)."""
    c = Vector(c)
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-0.3, 0.3)
        r = s * 0.22
        h = s * rng.uniform(0.35, 0.55)
        cb(k, c + Vector((math.cos(a) * r, math.sin(a) * r, h / 2)), (s * 0.3, s * 0.3, h), "glow_orange", bevel=0.2,
           rot=(0, 0, rng.uniform(0, 45)))
    cb(k, c + Vector((0, 0, s * 0.4)), (s * 0.42, s * 0.42, s * 0.6), "glow_amber", bevel=0.2, rot=(0, 0, 45))
    cb(k, c + Vector((rng.uniform(-0.05, 0.05) * s, 0, s * 0.82)), (s * 0.22, s * 0.22, s * 0.36), "glow_gold", bevel=0.2,
       rot=(0, 0, rng.uniform(0, 45)))
    cb(k, c + Vector((s * 0.12, s * 0.05, s * 1.08)), (s * 0.1, s * 0.1, s * 0.14), "glow_amber", bevel=0.2)


def ring_of(k, c, r, n, fn):
    for i in range(n):
        a = 2 * math.pi * i / n
        fn(Vector(c) + Vector((math.cos(a) * r, math.sin(a) * r, 0)), a)


def rnd(seed):
    return random.Random(seed)


def tri2(k, a, b, c, color, t=0.012):
    """A thin two-sided triangle (a flag, a scallop): a prism `t` thick."""
    a, b, c = Vector(a), Vector(b), Vector(c)
    n = (b - a).cross(c - a).normalized() * (t / 2)
    v = [a - n, b - n, c - n, a + n, b + n, c + n]
    k.add(v, [[2, 1, 0], [3, 4, 5], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]], color, R)
