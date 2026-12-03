"""Era battlefield sets: the Town's workflow (design/models3d/town) brought to the battlefield props.

Every one of the 13 town eras gets its own camp, fortification and battlefield dressing, built by shared builders that a
per-era STYLE table drives (materials, roof shapes, signature details), so each era reads at a glance and the pieces
of one era belong together:

- the camp, in a lineage of three sizes (tent < tent_round < command_tent: a soldier's tent, a bigger mess or
  officers' tent, the commander's pavilion or HQ), a standard (banner), a weapon rack, stores, a wagon (cart) and a
  wreck of one (cart_wreck), a cookfire (campfire, fire_big), a brazier and a torch or lamp post;
- the fortification set: a wall segment (fortwall, 3 units wide like wall_stone) and a tower (gate and corner);
- obstacles and dressing: stakes (stakes, caltrops, chevaux-de-frise, wire, hedgehogs, energy spikes) and a broken
  siege engine or war machine (siege).

Props are named "<kind>@<era>" (era ids as data/town/town.json); the game swaps them in for the plain kinds by stage
(scripts/deck/battle_era.gd). Faces in prop_tint* take the army's colour in the game (cloth, banners, paint), lamp_*
faces glow at dusk and night (windows, lanterns, searchlights), glow_* faces are flames and neon.

Scale: prop units (1 unit = 16 sim px; a soldier is ~1.2 tall). The town kit's roof and dome helpers are borrowed
(read-only) from town.lib; they take explicit sizes, so they work at this scale too.
"""
import math

from mathutils import Vector

import kit
from props.lib import prop, cb, bx, pole, tri2, add_faces
from town import lib as T

kit.PALETTE.update(T.PALETTE_EXTRA)  # the town's t_* colours (the props' palette image includes them)

ERAS = ["campfire", "troy", "qin", "rome", "egypt", "camelot", "tudor", "japan", "napoleon", "industrial", "artdeco",
        "coldwar", "future"]
TINT, TINT_M, TINT_D, TINT_X = "prop_tint", "prop_tint_mid", "prop_tint_dark", "prop_tint_deep"

# The per-era style table: the materials every builder draws in, and the shapes it picks.
#   wood/wood_d   posts, poles and planks      stone/stone_d/stone_l   masonry (walls, towers)
#   cloth/cloth_d undyed cloth (tents' inner skins, flaps)   metal   fittings   trim   accents (finials, studs)
#   roof/roof_d   tower roofs                  light   the night light (lamp_* glows at dusk and night)
STYLE = {
    "campfire": dict(wood="t_log", wood_d="t_log_dark", stone="t_rock", stone_d="t_rock_dark", stone_l="t_rock_light",
                     cloth="t_hide", cloth_d="t_hide_dark", metal="t_flint", trim="t_bone", roof="t_thatch",
                     roof_d="t_thatch_dark", light="glow_orange"),
    "troy": dict(wood="t_plank", wood_d="t_plank_dark", stone="t_limestone", stone_d="t_limestone_dark",
                 stone_l="t_stone_light", cloth="t_cloth_white", cloth_d="t_cream_dark", metal="t_bronze",
                 trim="t_bronze_dark", roof="t_terracotta", roof_d="t_terracotta_dark", light="glow_orange"),
    "qin": dict(wood="t_lacquer", wood_d="t_qin_black", stone="t_rammed", stone_d="t_rammed_dark", stone_l="t_stone_light",
                cloth="t_cloth_white", cloth_d="t_cream_dark", metal="t_bronze", trim="t_qin_black", roof="t_roof_grey",
                roof_d="t_roof_grey_dark", light="lamp_red"),
    "rome": dict(wood="t_plank", wood_d="t_plank_dark", stone="t_stone", stone_d="t_stone_dark", stone_l="t_stone_light",
                 cloth="t_hide", cloth_d="t_hide_dark", metal="t_iron", trim="t_gold", roof="t_terracotta",
                 roof_d="t_terracotta_dark", light="glow_orange"),
    "egypt": dict(wood="t_plank", wood_d="t_plank_dark", stone="t_sandstone", stone_d="t_sandstone_dark",
                  stone_l="t_limestone", cloth="t_cloth_white", cloth_d="t_cream_dark", metal="t_bronze", trim="t_gold",
                  roof="t_sandstone", roof_d="t_sandstone_dark", light="glow_orange"),
    "camelot": dict(wood="t_plank", wood_d="t_plank_dark", stone="t_stone", stone_d="t_stone_dark", stone_l="t_stone_light",
                    cloth="t_cloth_white", cloth_d="t_cream_dark", metal="t_iron", trim="t_gold", roof="t_slate",
                    roof_d="t_slate_dark", light="glow_orange"),
    "tudor": dict(wood="t_plank_dark", wood_d="t_tar", stone="t_brick", stone_d="t_brick_dark", stone_l="t_limestone",
                  cloth="t_cloth_white", cloth_d="t_cream_dark", metal="t_iron", trim="t_gold", roof="t_slate",
                  roof_d="t_slate_dark", light="lamp_warm"),
    "japan": dict(wood="t_plank_dark", wood_d="t_qin_black", stone="t_granite", stone_d="t_stone_dark",
                  stone_l="t_plaster", cloth="t_cloth_white", cloth_d="t_cream_dark", metal="t_iron", trim="t_black",
                  roof="t_roof_grey", roof_d="t_roof_grey_dark", light="lamp_warm"),
    "napoleon": dict(wood="t_plank", wood_d="t_plank_dark", stone="t_dirt", stone_d="t_dirt_dark", stone_l="t_sand",
                     cloth="t_cloth_white", cloth_d="t_cream_dark", metal="t_iron", trim="t_gold_dark", roof="t_slate",
                     roof_d="t_slate_dark", light="lamp_warm"),
    "industrial": dict(wood="t_plank", wood_d="t_plank_dark", stone="t_sand", stone_d="t_sand_dark", stone_l="t_concrete",
                       cloth="prop_olive", cloth_d="prop_olive_dark", metal="t_iron", trim="t_rust", roof="t_tar",
                       roof_d="t_iron", light="lamp_warm"),
    "artdeco": dict(wood="t_plank", wood_d="t_plank_dark", stone="t_concrete", stone_d="t_concrete_dark",
                    stone_l="t_concrete_light", cloth="prop_olive", cloth_d="prop_olive_dark", metal="t_iron", trim="t_steel",
                    roof="t_iron", roof_d="t_tar", light="lamp_white"),
    "coldwar": dict(wood="t_plank_dark", wood_d="t_tar", stone="t_concrete", stone_d="t_concrete_dark",
                    stone_l="t_concrete_light", cloth="prop_olive", cloth_d="prop_olive_dark", metal="t_steel",
                    trim="t_iron_light", roof="t_concrete_dark", roof_d="t_tar", light="lamp_white"),
    "future": dict(wood="prop_scifi_dark", wood_d="t_dark", stone="t_panel", stone_d="t_panel_dark", stone_l="t_white",
                   cloth="t_white", cloth_d="t_white_shade", metal="t_chrome", trim="lamp_cyan", roof="t_panel_dark",
                   roof_d="t_dark", light="lamp_cyan"),
}
for _e, _s in STYLE.items():
    _s["era"] = _e


def V(*a):
    return Vector(a if len(a) != 1 else a[0])


def era_props(kind, group="camp", sway=0.0, shadow=True, cloth=0.0, billow=0.0):
    """Register fn(k, rng, S) once per era as "<kind>@<era>" (S = that era's style)."""
    def deco(fn):
        for i, e in enumerate(ERAS):
            def b(k, rng, _e=e):
                fn(k, rng, STYLE[_e])
            prop(f"{kind}@{e}", group, sway=sway, shadow=shadow, cloth=cloth, billow=billow,
                 seed=9000 + i * 37 + sum(map(ord, kind)))(b)
        return fn
    return deco


# ------------------------------------------------------------------ shared builders
def cyl(k, p0, p1, r0, col, r1=None, sides=8):
    k.cyl(V(p0), V(p1), r0, r0 if r1 is None else r1, sides=sides, color=col, bone="root")


def drape(k, cx, cy, w, d, z0, h, cols, n=4, sag=0.0):
    """A pyramid of cloth: a ring of panels from an n-gon rim (w x d) to the peak; cols alternate (stripes)."""
    rim = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        rim.append(V(cx + math.cos(a) * w / 2, cy + math.sin(a) * d / 2, z0))
    top = V(cx, cy, z0 + h)
    verts = rim + [top]
    faces, colors = [], []
    for i in range(n):
        faces.append([i, (i + 1) % n, n])
        colors.append(cols[i % len(cols)])
    add_faces(k, verts, faces, colors)
    add_faces(k, rim, [list(range(n))[::-1]], [cols[-1]])


def scallops(k, cx, cy, r, z, n, col, depth=0.22, square=None):
    """A valance of hanging tabs round a round (or square: square=(w, d)) tent's eave."""
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        if square:
            w, d = square
            p = V(max(-w / 2, min(w / 2, math.cos(a) * w * 0.75)), max(-d / 2, min(d / 2, math.sin(a) * d * 0.75)), z)
        else:
            p = V(cx + math.cos(a) * r, cy + math.sin(a) * r, z)
        t = V(-math.sin(a), math.cos(a), 0) * (2 * math.pi * r / n * 0.42)
        tri2(k, p - t, p + t, p - V(0, 0, depth), col, t=0.03)


def ridge(k, w, d, h, wall, cl, S, door=True, flap=True):
    """An A-frame tent along X: two cloth slopes over a short wall, gable ends, poles, guy ropes."""
    hw, hd = w / 2, d / 2
    if wall > 0:
        cb(k, (0, 0, wall / 2), (w, d, wall), cl[1], bevel=0.06)
    z0, e = wall, 0.12
    v = [V(-hw - e, -hd, z0), V(hw + e, -hd, z0), V(0, -hd, z0 + h), V(-hw - e, hd, z0), V(hw + e, hd, z0), V(0, hd, z0 + h)]
    add_faces(k, v, [[0, 3, 5, 2], [1, 2, 5, 4], [0, 2, 1], [3, 4, 5]], [cl[0], cl[2], cl[1], cl[1]])
    v2 = [p + V(0, 0, -0.07) for p in v]
    add_faces(k, v2, [[2, 5, 3, 0], [4, 5, 2, 1]], [cl[3], cl[3]])
    for y in (-hd - 0.04, hd + 0.04):
        pole(k, (0, y, 0), (0, y, z0 + h + 0.22), 0.08, S["wood_d"])
    pole(k, (0, -hd - 0.05, z0 + h + 0.02), (0, hd + 0.05, z0 + h + 0.02), 0.07, S["wood_d"])
    if door:
        tri2(k, (-0.32, -hd - 0.02, z0), (0.32, -hd - 0.02, z0), (0.0, -hd - 0.02, z0 + h * 0.72), cl[3], t=0.03)
        if flap:
            tri2(k, (-0.34, -hd - 0.03, z0), (-0.62, -hd - 0.25, z0), (0.0, -hd - 0.03, z0 + h * 0.7), cl[1], t=0.03)
    for sx in (-1, 1):
        for y in (-hd + 0.2, hd - 0.2):
            cb(k, (sx * (hw + 0.35), y, 0.07), (0.08, 0.08, 0.14), S["wood_d"], bevel=0.2)
            pole(k, (sx * (hw + 0.35), y, 0.1), (sx * (hw + e), y, z0 + 0.04), 0.03, "prop_rope")


def round_tent(k, r, wall, h, n, cl, S, stripes=True, valance=True, finial=None, pennant=True):
    """A round pavilion: a striped drum wall under a cone of panels, a valance, a centre pole, a finial and a pennant."""
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p = [V(math.cos(a0) * r, math.sin(a0) * r, 0), V(math.cos(a1) * r, math.sin(a1) * r, 0)]
        q = [x + V(0, 0, wall) for x in p]
        add_faces(k, [p[0], p[1], q[1], q[0]], [[0, 1, 2, 3]], [cl[i % 2] if stripes else cl[1]])
    drape(k, 0, 0, r * 2.24, r * 2.24, wall - 0.02, h, [cl[0], cl[2]] if stripes else [cl[0]], n=n)
    if valance:
        scallops(k, 0, 0, r * 1.1, wall + 0.02, n, cl[2])
    bx(k, (0, -r - 0.01, wall * 0.42), (0.55, 0.04, wall * 0.84), cl[3])
    pole(k, (0, 0, wall + h - 0.1), (0, 0, wall + h + 0.55), 0.08, S["wood_d"])
    cb(k, (0, 0, wall + h + 0.58), (0.16, 0.16, 0.16), finial or S["trim"], bevel=0.3, rot=(0, 0, 45))
    if pennant:
        tri2(k, (0.04, 0, wall + h + 0.5), (0.62, 0, wall + h + 0.38), (0.04, 0, wall + h + 0.24), TINT_D, t=0.04)


def stake_row(k, xs, h, col, tip, lean=25, base=None):
    for x in xs:
        a = math.radians(lean)
        p0 = V(x, 0.15, 0)
        p1 = p0 + V(0, -math.sin(a) * h, math.cos(a) * h)
        pole(k, p0, p1, 0.11, col)
        cb(k, p1 + V(0, -0.05, 0.06), (0.1, 0.1, 0.16), tip, bevel=0.2, taper=(0.2, 0.2), rot=(-lean, 0, 0))
    if base:
        pole(k, (xs[0] - 0.2, 0.2, 0.18), (xs[-1] + 0.2, 0.2, 0.18), 0.1, base)


def wheel(k, c, r, col, hub, axis="x", spokes=6, w=0.09):
    c = V(c)
    ax = V(1, 0, 0) if axis == "x" else V(0, 1, 0)
    cyl(k, c - ax * w / 2, c + ax * w / 2, r, col, sides=10)
    cyl(k, c - ax * (w / 2 + 0.03), c + ax * (w / 2 + 0.03), r * 0.28, hub, sides=6)


def lantern(k, c, S, s=1.0, col=None):
    c = V(c)
    cb(k, c, (0.2 * s, 0.2 * s, 0.26 * s), col or S["light"], bevel=0.25)
    bx(k, c + V(0, 0, 0.16 * s), (0.24 * s, 0.24 * s, 0.05 * s), S["metal"])
    bx(k, c - V(0, 0, 0.15 * s), (0.22 * s, 0.22 * s, 0.04 * s), S["metal"])


def masonry(k, rng, x0, x1, z0, z1, depth, rows, cols, y=0.0, bw=0.62):
    """Coursed blocks between x0..x1 and z0..z1 (stagger, a little jitter), in the style's stone shades."""
    th = (z1 - z0) / rows
    for r in range(rows):
        z = z0 + th * (r + 0.5)
        n = max(1, round((x1 - x0) / bw))
        w = (x1 - x0) / n
        off = 0.5 * w if r % 2 else 0.0
        x = x0 - off
        i = 0
        while x < x1 - 0.05:
            a, b = max(x, x0), min(x + w, x1)
            if b - a > 0.08:
                c = cols[(r + i) % 2] if rng.random() > 0.15 else cols[2]
                cb(k, ((a + b) / 2, y + rng.uniform(-0.03, 0.03), z), (b - a - 0.03, depth, th - 0.03), c, bevel=0.12)
            x += w
            i += 1


def sandbags(k, x0, x1, y, z0, rows, S, w=0.55):
    for r in range(rows):
        n = max(1, int((x1 - x0) / w))
        off = w * 0.5 if r % 2 else 0.0
        for i in range(n):
            x = x0 + off + (i + 0.5) * w
            if x > x1 - 0.1:
                continue
            cb(k, (x, y, z0 + 0.13 + r * 0.24), (w - 0.04, 0.42, 0.26), ("prop_sandbag", "prop_sandbag_dark")[(r + i) % 2],
               bevel=0.4)


def wire_coil(k, x0, x1, y, z, r, col="t_iron_light", n=9):
    """Concertina wire: a run of tilted hoops (thin, square-section) along X."""
    for i in range(n):
        x = x0 + (x1 - x0) * i / max(1, n - 1)
        pts = []
        for j in range(7):
            a = 2 * math.pi * j / 6
            pts.append(V(x + math.sin(a) * 0.12, y + math.cos(a) * r, z + math.sin(a) * r))
        for j in range(6):
            pole(k, pts[j], pts[j + 1], 0.025, col)


def flag_on(k, top, w, h, S, cols=(TINT, TINT_D), swallow=False):
    """A flag flying +X from a pole top (two-tone: a field and a stripe)."""
    top = V(top)
    cb(k, top + V(w / 2, 0, -h / 2), (w, 0.05, h), cols[0], bevel=0.08)
    bx(k, top + V(w / 2, -0.03, -h * 0.5), (w, 0.02, h * 0.28), cols[1])
    if swallow:
        tri2(k, top + V(w, 0, 0), top + V(w + 0.3, 0, -h * 0.25), top + V(w, 0, -h * 0.5), cols[0], t=0.05)
        tri2(k, top + V(w, 0, -h * 0.5), top + V(w + 0.3, 0, -h * 0.75), top + V(w, 0, -h), cols[0], t=0.05)


def smoke_puffs(k, c, n, s, rng, col="t_smoke"):
    c = V(c)
    for i in range(n):
        cb(k, c + V(0.12 * i + rng.uniform(-0.05, 0.05), 0.05 * i, 0.36 * i), (s * (1 + 0.3 * i),) * 3,
           (col, "t_smoke_light")[i % 2], bevel=0.35, rot=(0, 0, rng.uniform(0, 45)))


def card(k, c, ang, w, h, col, t=0.03, lean=0.0):
    """A flame card: a thin, two-sided tongue of fire (wide low, pointed tip, the tip leaning), turned ang radians."""
    c = V(c)
    ax = V(math.cos(ang), math.sin(ang), 0)
    nv = V(-math.sin(ang), math.cos(ang), 0) * (t / 2)
    tip = ax * lean * w
    pts = [-ax * w * 0.5, ax * w * 0.5, ax * w * 0.42 + V(0, 0, h * 0.45), tip * 0.6 + ax * w * 0.12 + V(0, 0, h * 0.78),
           tip + V(0, 0, h), tip * 0.5 - ax * w * 0.2 + V(0, 0, h * 0.62), -ax * w * 0.42 + V(0, 0, h * 0.38)]
    n = len(pts)
    v = [c + p - nv for p in pts] + [c + p + nv for p in pts]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)]
    k.add(v, faces, col, "root")


def blaze(k, c, s, rng, n=4):
    """A fire in layers: a bed of glowing coals and char, then crossed flame cards (orange outside, amber, a gold core),
    every card its own emissive tongue so the game's flicker shader licks each one separately."""
    c = V(c)
    for i in range(max(4, n + 2)):
        a = 2 * math.pi * i / max(4, n + 2) + rng.uniform(-0.3, 0.3)
        r = s * rng.uniform(0.12, 0.32)
        cb(k, c + V(math.cos(a) * r, math.sin(a) * r, s * 0.04), (s * 0.2, s * 0.16, s * 0.08), ("glow_orange", "prop_char")[i % 2],
           bevel=0.3, rot=(0, 0, rng.uniform(0, 90)))
    for i in range(n):
        a = math.pi * i / n + rng.uniform(-0.2, 0.2)
        card(k, c + V(rng.uniform(-0.08, 0.08) * s, rng.uniform(-0.08, 0.08) * s, 0), a, s * 0.62, s * rng.uniform(0.95, 1.25),
             "glow_orange", t=0.04 * s + 0.01, lean=rng.uniform(-0.25, 0.25))
    for i in range(max(2, n - 1)):
        a = math.pi * (i + 0.5) / max(2, n - 1)
        card(k, c + V(0, 0, s * 0.03), a, s * 0.42, s * rng.uniform(0.75, 0.95), "glow_amber", t=0.05 * s + 0.01, lean=rng.uniform(-0.2, 0.2))
    for a in (0.3, 1.9):
        card(k, c + V(0, 0, s * 0.05), a, s * 0.24, s * 0.55, "glow_gold", t=0.06 * s + 0.01)
    cb(k, c + V(rng.uniform(-0.1, 0.1) * s, 0, s * 1.35), (s * 0.08, s * 0.08, s * 0.1), "glow_amber", bevel=0.3)


def crate(k, c, s, S, rot=0, col=None):
    """A crate with a lid, corner battens and a band (stores, wagon loads)."""
    c = V(c)
    col = col or S["wood"]
    cb(k, c + V(0, 0, s * 0.45), (s, s * 0.85, s * 0.9), col, bevel=0.08, rot=(0, 0, rot))
    cb(k, c + V(0, 0, s * 0.93), (s * 1.06, s * 0.92, s * 0.1), S["wood_d"], bevel=0.12, rot=(0, 0, rot))
    bx(k, c + V(0, 0, s * 0.45), (s * 1.02, s * 0.87, s * 0.1), S["wood_d"], rot=(0, 0, rot))


def amphora(k, c, s=1.0, col="t_clay", col2="t_clay_dark", lie=False):
    c = V(c)
    if lie:
        cyl(k, c + V(-0.3 * s, 0, 0.17 * s), c + V(0.15 * s, 0, 0.17 * s), 0.17 * s, col, r1=0.08 * s, sides=6)
        cyl(k, c + V(-0.3 * s, 0, 0.17 * s), c + V(-0.5 * s, 0, 0.17 * s), 0.17 * s, col2, r1=0.05 * s, sides=6)
        return
    cyl(k, c, c + V(0, 0, 0.12 * s), 0.05 * s, col2, r1=0.14 * s, sides=6)
    cyl(k, c + V(0, 0, 0.12 * s), c + V(0, 0, 0.5 * s), 0.14 * s, col, r1=0.2 * s, sides=6)
    cyl(k, c + V(0, 0, 0.5 * s), c + V(0, 0, 0.68 * s), 0.2 * s, col2, r1=0.06 * s, sides=6)
    cyl(k, c + V(0, 0, 0.68 * s), c + V(0, 0, 0.8 * s), 0.06 * s, col, sides=6)
    for sx in (-1, 1):
        pole(k, c + V(sx * 0.07 * s, 0, 0.76 * s), c + V(sx * 0.17 * s, 0, 0.6 * s), 0.03 * s, col2)


def sack(k, c, s=1.0, col="prop_sack"):
    c = V(c)
    cb(k, c + V(0, 0, 0.18 * s), (0.42 * s, 0.34 * s, 0.36 * s), col, bevel=0.42)
    cb(k, c + V(0, 0, 0.4 * s), (0.14 * s, 0.12 * s, 0.1 * s), "prop_rope", bevel=0.3)


SHIELD = {"campfire": "hide", "troy": "round", "qin": "tall", "rome": "scutum", "egypt": "tall", "camelot": "heater",
          "tudor": "round", "japan": "none", "napoleon": "none", "industrial": "none", "artdeco": "none", "coldwar": "none",
          "future": "none"}


def shield(k, x, y, z, S, i=0, lean=-14):
    """The era's shield, leaning (scutum, round bronze aspis, heater, tall hide...)."""
    shape = SHIELD[S["era"]]
    if shape == "round":
        cyl(k, (x, y, z), (x, y - 0.07, z), 0.34, S["metal"] if S["era"] == "troy" else TINT, sides=10)
        cyl(k, (x, y - 0.08, z), (x, y - 0.1, z), 0.09, S["trim"], sides=6)
    elif shape == "scutum":
        cb(k, (x, y, z + 0.06), (0.44, 0.1, 0.92), TINT, bevel=0.14, rot=(lean, 0, 0))
        bx(k, (x, y - 0.07, z + 0.06), (0.13, 0.04, 0.13), S["trim"], rot=(lean, 0, 0))
        bx(k, (x, y - 0.06, z + 0.06), (0.04, 0.03, 0.8), TINT_D, rot=(lean, 0, 0))
    elif shape == "heater":
        add_faces(k, [V(x - 0.25, y, z + 0.38), V(x + 0.25, y, z + 0.38), V(x + 0.22, y, z + 0.03), V(x, y, z - 0.3),
                      V(x - 0.22, y, z + 0.03)], [[0, 1, 2, 3, 4], [4, 3, 2, 1, 0]], [TINT, TINT_D])
    elif shape == "tall":
        cb(k, (x, y, z + 0.13), (0.36, 0.08, 1.0), TINT if i % 2 else S["cloth_d"], bevel=0.25, rot=(lean, 0, 0))
    elif shape == "hide":
        cb(k, (x, y, z + 0.03), (0.45, 0.08, 0.6), (S["cloth"], "t_hide_paint")[i % 2], bevel=0.3, rot=(lean, 0, 0))


def camp_clutter(k, rng, S, w, d, big=False):
    """The tent's story: a pegged ground cloth before the door, a bedroll, a cooking pot, the era's shields leaning by
    the door, a water jar or a crate (w, d: the tent's footprint; the door faces -Y)."""
    e = S["era"]
    hd = d / 2
    bx(k, (0, -hd - 0.45, 0.015), (w * 0.7, 0.8, 0.03), S["cloth_d"] if e not in ("future",) else S["stone_d"])
    for sx in (-1, 1):
        for y in (-hd - 0.08, -hd - 0.82):
            cb(k, (sx * w * 0.35, y, 0.04), (0.06, 0.06, 0.08), S["wood_d"], bevel=0.2)
    if e in ("future",):
        return
    k.cyl(V(-w * 0.18, -hd - 0.4, 0.09), V(w * 0.12, -hd - 0.4, 0.09), 0.09, 0.09, sides=6, color="t_cloth_red" if e != "campfire" else S["cloth"], bone="root")
    if SHIELD[e] != "none":
        shield(k, w / 2 + 0.05, -hd - 0.15, 0.45, S, 0)
        if big:
            shield(k, w / 2 - 0.45, -hd - 0.2, 0.45, S, 1)
    if e in ("industrial", "artdeco", "coldwar"):
        cb(k, (-w / 2 - 0.15, -hd - 0.3, 0.2), (0.3, 0.14, 0.4), "prop_olive_dark", bevel=0.15)
        bx(k, (-w / 2 + 0.25, -hd - 0.6, 0.06), (0.4, 0.3, 0.12), "t_iron")
        return
    cyl(k, (-w / 2 - 0.2, -hd - 0.3, 0.0), (-w / 2 - 0.2, -hd - 0.3, 0.24), 0.16, "t_iron", r1=0.19, sides=7)
    cyl(k, (-w / 2 - 0.2, -hd - 0.3, 0.24), (-w / 2 - 0.2, -hd - 0.3, 0.26), 0.17, "t_smoke_light", sides=7)
    if e in ("troy", "rome", "egypt"):
        amphora(k, (-w / 2 - 0.1, hd * 0.3, 0), 0.9)
    elif big:
        crate(k, (-w / 2 - 0.2, hd * 0.2, 0), 0.45, S)


# ------------------------------------------------------------------ the camp: three tents of one lineage
def era_tent(k, rng, S):
    """The soldier's tent (the lineage's smallest)."""
    e = S["era"]
    cl = (TINT, TINT_M, TINT_D, TINT_X)
    if e == "campfire":
        # a hide tipi: poles crossing above a cone of stitched hides, a painted band, a smoke flap
        for i in range(6):
            a = 2 * math.pi * i / 6 + 0.3
            pole(k, (math.cos(a) * 1.05, math.sin(a) * 1.05, 0), (math.cos(a) * -0.18, math.sin(a) * -0.18, 2.75), 0.07, S["wood_d"])
        drape(k, 0, 0, 2.1, 2.1, 0.0, 2.35, [S["cloth"], S["cloth_d"]], n=7)
        for i in range(7):
            a = 2 * math.pi * (i + 0.5) / 7
            cb(k, (math.cos(a) * 0.86, math.sin(a) * 0.86, 0.55), (0.18, 0.18, 0.18), TINT, bevel=0.3)
        tri2(k, (-0.3, -0.95, 0.02), (0.3, -0.95, 0.02), (0, -0.62, 1.1), "t_hide_dark", t=0.04)
        cb(k, (0.8, -0.8, 0.1), (0.34, 0.3, 0.2), "t_bone", bevel=0.4)
        return
    if e == "qin":
        ridge(k, 2.2, 2.0, 1.55, 0.45, (S["cloth"], S["cloth_d"], S["cloth_d"], TINT_X), S)
        bx(k, (0, -1.03, 1.05), (2.25, 0.04, 0.16), TINT)
        return
    if e in ("rome",):
        # the contubernium's leather tent: low walls, a steep ridge, the eight men's shields leaning at the door
        ridge(k, 2.1, 2.2, 1.6, 0.35, (S["cloth"], S["cloth_d"], S["cloth_d"], "t_hide_dark"), S)
        for i, x in enumerate((-0.75, 0.75)):
            cb(k, (x, -1.25, 0.42), (0.5, 0.1, 0.8), TINT, bevel=0.12, rot=(-12, 0, 0))
            bx(k, (x, -1.31, 0.42), (0.12, 0.02, 0.12), S["trim"], rot=(-12, 0, 0))
        return
    if e == "japan":
        # a small jinmaku: a curtain stretched between posts, the clan's mon on it, a stool behind
        for x in (-1.2, 0, 1.2):
            pole(k, (x, 0, 0), (x, 0, 1.55), 0.07, S["wood_d"])
        cb(k, (0, 0, 1.0), (2.4, 0.05, 0.9), S["cloth"], bevel=0.04)
        bx(k, (0, 0, 1.38), (2.4, 0.06, 0.08), TINT_D)
        bx(k, (0, 0, 0.62), (2.4, 0.06, 0.08), TINT_D)
        cyl(k, (0, -0.04, 1.0), (0, -0.06, 1.0), 0.26, TINT, sides=8)
        cb(k, (0.5, 0.5, 0.25), (0.4, 0.3, 0.5), S["wood_d"], bevel=0.2)
        return
    if e in ("napoleon",):
        # the white wedge tent of the line
        ridge(k, 1.9, 2.1, 1.75, 0.0, (S["cloth"], S["cloth_d"], S["cloth"], "t_cream_dark"), S)
        bx(k, (0, -1.07, 0.95), (0.35, 0.03, 0.2), TINT)
        return
    if e in ("industrial", "artdeco", "coldwar"):
        # the pup or squad tent in drab, a stencil, a jerrycan
        ridge(k, 2.2, 2.0, 1.5, 0.3 if e != "industrial" else 0.0, (S["cloth"], S["cloth_d"], S["cloth_d"], "t_dark"), S, flap=False)
        bx(k, (0.55, -1.03, 0.55 if e != "industrial" else 0.35), (0.3, 0.02, 0.2), TINT)
        cb(k, (-1.15, -0.8, 0.22), (0.3, 0.14, 0.44), ("t_paint_green", "prop_olive_dark", "t_paint_green")[ERAS.index(e) - 9], bevel=0.15)
        return
    if e == "future":
        # a hex shelter pod: a faceted dome on a ring, a lit doorway, a status light
        T.dome(k, (0, 0, 0.2), 1.15, S["cloth"], sides=6, rings=3, squash=1.05, col2=S["cloth_d"])
        cyl(k, (0, 0, 0), (0, 0, 0.22), 1.2, S["stone_d"], sides=6)
        bx(k, (0, -1.0, 0.55), (0.6, 0.12, 0.8), "lamp_cyan")
        bx(k, (0, -1.08, 1.0), (0.75, 0.08, 0.08), TINT)
        cb(k, (0, 0, 1.45), (0.14, 0.14, 0.14), "glow_cyan", bevel=0.3)
        return
    # the rest: an A-frame in the army's colour, the era's own touch
    ridge(k, 2.2, 2.0, 1.8, 0.25, cl, S)
    if e == "troy":
        cyl(k, (-0.95, -1.1, 0.5), (-0.95, -1.18, 0.5), 0.42, S["metal"], sides=10)   # a round bronze shield leaning
        cyl(k, (-0.95, -1.19, 0.5), (-0.95, -1.21, 0.5), 0.12, S["trim"], sides=6)
    elif e == "egypt":
        for x in (-0.6, 0.0, 0.6):
            bx(k, (x, -1.0, 1.0), (0.18, 0.02, 0.5), S["trim"])
    elif e == "camelot":
        for y in (-1.0, 1.0):  # pennants on both poles, a heraldic stripe down the door
            tri2(k, (0.03, y, 2.42), (0.55, y, 2.32), (0.03, y, 2.2), TINT_D, t=0.04)
        bx(k, (0, -1.03, 0.9), (0.16, 0.02, 1.0), "t_gold")
    elif e == "tudor":
        bx(k, (0, -1.02, 1.25), (0.4, 0.02, 0.4), "t_cloth_white")
        cyl(k, (0, -1.04, 1.25), (0, -1.05, 1.25), 0.12, "t_cloth_red", sides=5)


def era_tent_mid(k, rng, S):
    """The bigger tent (the lineage's middle size): a mess tent, an officers' tent, a guard house."""
    e = S["era"]
    cl = (TINT, TINT_M, TINT_D, TINT_X)
    if e == "campfire":
        # a mammoth-bone hut: a ring of tusks and jaw bones under a hide dome, a skull over the door
        T.dome(k, (0, 0, 0), 1.35, S["cloth"], sides=8, rings=3, squash=1.25, col2=S["cloth_d"])
        for i in range(8):
            a = 2 * math.pi * i / 8
            p = V(math.cos(a) * 1.32, math.sin(a) * 1.32, 0)
            pole(k, p, p * 0.55 + V(0, 0, 1.6), 0.13, "t_bone")
            cb(k, p + V(0, 0, 0.2), (0.34, 0.34, 0.4), "t_bone", bevel=0.35, rot=(0, 0, math.degrees(a)))
        for s in (-1, 1):
            pole(k, (s * 0.45, -1.35, 0), (s * 0.15, -1.6, 1.3), 0.12, "t_bone")
        cb(k, (0, -1.45, 1.35), (0.42, 0.32, 0.3), "t_bone", bevel=0.35)
        bx(k, (0, -1.32, 0.5), (0.6, 0.05, 0.95), "t_dark")
        return
    if e == "qin":
        # a square command tent with a hipped canopy and black trim
        cb(k, (0, 0, 0.6), (2.4, 2.2, 1.2), S["cloth"], bevel=0.05)
        bx(k, (0, -1.11, 0.5), (0.7, 0.04, 1.0), TINT_X)
        T.hip(k, -1.3, 1.3, -1.2, 1.2, 1.2, 1.0, TINT, over=0.18, lift=0.18, col2=TINT_D)
        bx(k, (0, -1.38, 1.18), (2.8, 0.05, 0.14), S["trim"])
        for x in (-1.3, 1.3):
            pole(k, (x, -1.3, 0), (x, -1.3, 1.25), 0.08, S["wood"])
        lantern(k, (1.1, -1.42, 1.0), S, 1.0, "lamp_red")
        return
    if e == "japan":
        # the maku curtain enclosure: a three-sided curtain on posts, the mon big on the front
        for x in (-1.4, -0.47, 0.47, 1.4):
            pole(k, (x, -1.3, 0), (x, -1.3, 1.9), 0.08, S["wood_d"])
        for y in (-0.4, 0.5, 1.3):
            for s in (-1, 1):
                pole(k, (s * 1.4, y, 0), (s * 1.4, y, 1.9), 0.08, S["wood_d"])
        bx(k, (0, -1.3, 1.25), (2.9, 0.05, 1.15), S["cloth"])
        for s in (-1, 1):
            bx(k, (s * 1.4, 0, 1.25), (0.05, 2.6, 1.15), S["cloth"])
        for z in (0.78, 1.74):
            bx(k, (0, -1.32, z), (2.9, 0.06, 0.12), TINT_D)
        cyl(k, (0, -1.32, 1.25), (0, -1.36, 1.25), 0.36, TINT, sides=10)
        cyl(k, (0, -1.37, 1.25), (0, -1.38, 1.25), 0.15, TINT_X, sides=6)
        lantern(k, (1.4, -1.45, 1.65), S, 1.0)
        return
    if e in ("industrial", "artdeco", "coldwar"):
        # a ward or mess tent: long ridge, walls, windows, a stovepipe; a Quonset hut for the 40s, a box shelter later
        if e == "artdeco":
            for i in range(6):
                a0, a1 = math.pi * i / 6, math.pi * (i + 1) / 6
                v = [V(-1.4, math.cos(a0) * 1.3, math.sin(a0) * 1.6), V(1.4, math.cos(a0) * 1.3, math.sin(a0) * 1.6),
                     V(1.4, math.cos(a1) * 1.3, math.sin(a1) * 1.6), V(-1.4, math.cos(a1) * 1.3, math.sin(a1) * 1.6)]
                add_faces(k, v, [[0, 1, 2, 3]], [S["roof"] if i % 2 else "t_iron_light"])
            for s in (-1, 1):
                ends = [V(s * 1.4, math.cos(math.pi * i / 6) * 1.3, math.sin(math.pi * i / 6) * 1.6) for i in range(7)]
                add_faces(k, ends, [list(range(7)) if s > 0 else list(range(7))[::-1]], [S["stone"]])
            bx(k, (-1.42, 0, 0.55), (0.04, 0.6, 1.05), "t_dark")
            bx(k, (-1.43, -0.65, 1.0), (0.04, 0.3, 0.25), "lamp_warm")
            bx(k, (-1.43, 0.65, 1.0), (0.04, 0.3, 0.25), "lamp_warm")
            bx(k, (0, -1.0, 1.25), (0.7, 0.04, 0.3), TINT)
            return
        if e == "coldwar":
            cb(k, (0, 0, 0.75), (2.9, 2.2, 1.5), S["cloth"], bevel=0.05)
            bx(k, (0, 0, 1.55), (3.0, 2.3, 0.12), S["cloth_d"])
            for x in (-0.8, 0.8):
                bx(k, (x, -1.11, 0.95), (0.5, 0.04, 0.35), "lamp_white")
            bx(k, (0, -1.11, 0.5), (0.55, 0.04, 1.0), "t_dark")
            cyl(k, (1.0, 0.4, 1.6), (1.0, 0.4, 2.1), 0.22, S["metal"], sides=8)    # the AC unit and a whip antenna
            pole(k, (-1.2, 0.8, 1.6), (-1.2, 0.8, 3.0), 0.03, "t_iron")
            bx(k, (0, -1.13, 1.3), (0.6, 0.02, 0.18), TINT)
            return
        ridge(k, 2.9, 2.2, 1.35, 0.7, (S["cloth"], S["cloth_d"], S["cloth_d"], "t_dark"), S, flap=False)
        for x in (-0.9, 0.9):
            bx(k, (x, -1.11, 0.45), (0.4, 0.04, 0.25), "lamp_warm")
        pole(k, (0.9, 0.6, 1.2), (0.9, 0.6, 2.6), 0.09, "t_iron")
        smoke_puffs(k, (0.95, 0.65, 2.8), 2, 0.22, rng)
        bx(k, (0, -1.12, 1.0), (0.5, 0.02, 0.5), "t_cloth_white")
        bx(k, (0, -1.13, 1.0), (0.12, 0.02, 0.38), "t_cloth_red")
        bx(k, (0, -1.13, 1.0), (0.38, 0.02, 0.12), "t_cloth_red")
        return
    if e == "future":
        T.dome(k, (0, 0, 0.3), 1.5, S["cloth"], sides=8, rings=3, squash=0.95, col2=S["cloth_d"])
        cyl(k, (0, 0, 0), (0, 0, 0.32), 1.55, S["stone_d"], sides=8)
        for i in range(8):
            a = 2 * math.pi * (i + 0.5) / 8
            bx(k, (math.cos(a) * 1.5, math.sin(a) * 1.5, 0.45), (0.12, 0.12, 0.12), "glow_cyan")
        bx(k, (0, -1.35, 0.65), (0.75, 0.2, 0.95), "lamp_cyan")
        bx(k, (0, -1.25, 1.35), (1.2, 0.3, 0.1), TINT)
        pole(k, (0.6, 0.6, 1.2), (0.6, 0.6, 2.4), 0.04, S["metal"])
        cb(k, (0.6, 0.6, 2.45), (0.12, 0.12, 0.12), "glow_red", bevel=0.3)
        return
    if e == "rome":
        # the centurion's tent: a bigger ridge tent with a porch on two posts
        ridge(k, 2.6, 2.5, 1.9, 0.5, (S["cloth"], S["cloth_d"], S["cloth_d"], "t_hide_dark"), S, flap=False)
        for x in (-0.9, 0.9):
            pole(k, (x, -1.85, 0), (x, -1.85, 1.6), 0.08, S["wood_d"])
        add_faces(k, [V(-1.0, -1.25, 1.95), V(1.0, -1.25, 1.95), V(1.0, -1.9, 1.6), V(-1.0, -1.9, 1.6)], [[0, 1, 2, 3]], [TINT])
        bx(k, (0, -1.92, 1.52), (2.05, 0.04, 0.16), TINT_D)
        return
    if e in ("napoleon", "tudor"):
        # the officers' marquee: walls, a ridge roof with scalloped edge, a fly over the door
        cb(k, (0, 0, 0.55), (2.8, 2.2, 1.1), S["cloth"], bevel=0.04)
        T.gable(k, -1.4, 1.4, -1.1, 1.1, 1.1, 0.9, TINT, end=S["cloth"], axis="x", over=0.16, thick=0.05)
        scallops(k, 0, 0, 1.0, 1.06, 8, TINT_D, square=(3.0, 2.45))
        bx(k, (0, -1.11, 0.5), (0.6, 0.04, 1.0), "t_dark")
        lantern(k, (0.55, -1.2, 1.0), S, 0.9)
        return
    if e == "egypt":
        # a canopy on lotus columns over a cloth room
        cb(k, (0, 0.2, 0.7), (2.2, 1.8, 1.4), S["cloth"], bevel=0.04)
        for x in (-1.25, 1.25):
            for y in (-1.15, 1.1):
                cyl(k, (x, y, 0), (x, y, 1.75), 0.1, S["stone_l"], sides=6)
                cyl(k, (x, y, 1.62), (x, y, 1.82), 0.1, "t_jade", r1=0.18, sides=6)
        cb(k, (0, 0, 1.92), (2.8, 2.6, 0.18), TINT, bevel=0.06)
        for x in (-1.0, -0.5, 0, 0.5, 1.0):
            bx(k, (x, -1.31, 1.84), (0.24, 0.03, 0.12), S["trim"] if x % 1 == 0 else "t_cloth_blue")
        return
    round_tent(k, 1.3, 1.05, 1.45, 10, cl, S)


@era_props("tent", billow=1.0)
def era_tent_l1(k, rng, S):
    """L1 of the camp's lineage: the soldier's tent and its clutter."""
    era_tent(k, rng, S)
    camp_clutter(k, rng, S, 2.2, 2.0)


@era_props("tent_round", billow=1.0)
def era_tent_l2(k, rng, S):
    """L2: the bigger tent (a mess, an officers' tent, a guard house) and more clutter."""
    era_tent_mid(k, rng, S)
    camp_clutter(k, rng, S, 2.6, 2.5, big=True)


def weapon_stand(k, x, y, S, n=3):
    """A guard's stand: a cross-braced post with spears (or the era's arms) leaning in it."""
    pole(k, (x, y, 0), (x, y, 1.1), 0.07, S["wood_d"])
    pole(k, (x - 0.3, y, 0.85), (x + 0.3, y, 0.85), 0.05, S["wood_d"])
    for i in range(n):
        dx = (i - (n - 1) / 2) * 0.18
        pole(k, (x + dx * 1.6, y + 0.12, 0), (x + dx, y - 0.04, 2.1), 0.035, S["wood"])
        cb(k, (x + dx, y - 0.05, 2.18), (0.06, 0.05, 0.18), S["metal"], bevel=0.2, taper=(0.15, 0.15))


@era_props("command_tent", billow=0.7)
def era_command_l3(k, rng, S):
    """L3, the grandest: the commander's tent, and guards' weapon stands and the era's shields at its corners."""
    era_command(k, rng, S)
    e = S["era"]
    if e in ("campfire", "troy", "qin", "egypt", "camelot", "tudor", "japan"):
        for sx in (-1, 1):
            weapon_stand(k, sx * 2.05, -1.75, S)
            shield(k, sx * 2.05, -1.95, 0.45, S, 1)
    elif e in ("napoleon", "industrial"):
        for sx in (-1, 1):
            for i in range(3):
                a = 2 * math.pi * i / 3
                pole(k, (sx * 2.0 + math.cos(a) * 0.3, -1.8 + math.sin(a) * 0.3, 0), (sx * 2.0, -1.8, 1.3), 0.05, S["wood"])
    elif e in ("artdeco", "coldwar"):
        sandbags(k, -2.2, -1.3, -1.9, 0, 2, S)
        sandbags(k, 1.3, 2.2, -1.9, 0, 2, S)


def era_command(k, rng, S):
    """The commander's tent (the lineage's grandest): a pavilion, a hall, an HQ."""
    e = S["era"]
    cl = (TINT, TINT_M, TINT_D, TINT_X)
    if e == "campfire":
        # the chief's long hut: a hide-and-thatch long house on bone posts, horns over the door, a totem
        cb(k, (0, 0, 0.45), (3.2, 2.3, 0.9), S["cloth_d"], bevel=0.05)
        T.gable(k, -1.6, 1.6, -1.15, 1.15, 0.9, 1.5, S["roof"], end=S["cloth"], axis="x", over=0.2, thick=0.1,
                col_under=S["roof_d"])
        for x in (-1.6, 1.6):
            pole(k, (x, -1.25, 0), (x * 0.7, -1.25, 2.75), 0.12, S["wood_d"])
        for s in (-1, 1):
            pole(k, (s * 0.15, -1.36, 1.9), (s * 0.75, -1.5, 2.55), 0.09, "t_bone")
            pole(k, (s * 0.75, -1.5, 2.55), (s * 0.68, -1.55, 2.95), 0.07, "t_bone")
        cb(k, (0, -1.38, 1.9), (0.48, 0.3, 0.36), "t_bone", bevel=0.35)
        bx(k, (0, -1.16, 0.5), (0.65, 0.05, 1.0), "t_dark")
        for i, z in enumerate((0.5, 1.1, 1.7, 2.3)):
            cb(k, (1.9, -1.0, z), (0.42 - i * 0.04, 0.42 - i * 0.04, 0.55), (TINT, S["wood"], TINT_D, S["wood"])[i], bevel=0.2)
        cb(k, (1.9, -1.0, 2.75), (0.6, 0.18, 0.2), "t_bone", bevel=0.3)
        return
    if e == "troy":
        # the king's pavilion: a big ridge tent behind a bronze-shield fence and two horned posts
        ridge(k, 3.0, 2.6, 2.3, 0.6, cl, S, flap=False)
        for x in (-1.6, -0.8, 0.8, 1.6):
            cyl(k, (x, -1.65, 0.55), (x, -1.72, 0.55), 0.38, S["metal"], sides=10)
            cyl(k, (x, -1.73, 0.55), (x, -1.75, 0.55), 0.1, S["trim"], sides=6)
        for s in (-1, 1):
            pole(k, (s * 0.55, -1.6, 0), (s * 0.55, -1.6, 1.7), 0.1, S["wood_d"])
            pole(k, (s * 0.55, -1.6, 1.7), (s * 0.85, -1.6, 2.1), 0.07, S["trim"])
            pole(k, (s * 0.55, -1.6, 1.7), (s * 0.25, -1.6, 2.1), 0.07, S["trim"])
        return
    if e == "qin":
        # the general's hall-tent: a raised platform, red columns, a two-tier hipped canopy, lanterns
        cb(k, (0, 0, 0.12), (3.4, 2.8, 0.24), S["stone_l"], bevel=0.08)
        for x in (-1.45, -0.5, 0.5, 1.45):
            pole(k, (x, -1.25, 0.24), (x, -1.25, 1.6), 0.11, S["wood"])
        cb(k, (0, 0.2, 0.9), (2.9, 2.0, 1.32), S["cloth"], bevel=0.04)
        bx(k, (0, -0.81, 0.75), (0.9, 0.04, 1.0), S["trim"])
        T.hip(k, -1.6, 1.6, -1.35, 1.35, 1.6, 0.75, TINT, over=0.2, lift=0.2, col2=TINT_D)
        T.hip(k, -0.9, 0.9, -0.7, 0.7, 2.25, 0.7, TINT, over=0.14, lift=0.16, col2=TINT_D)
        for x in (-1.45, 1.45):
            lantern(k, (x, -1.45, 1.3), S, 1.0, "lamp_red")
        return
    if e == "rome":
        # the praetorium: a big square leather tent, a porch with a pediment, standards before it
        cb(k, (0, 0.2, 0.9), (3.0, 2.4, 1.8), S["cloth"], bevel=0.04)
        T.gable(k, -1.55, 1.55, -1.0, 1.4, 1.8, 0.85, TINT, end=TINT_M, axis="x", over=0.12, thick=0.06)
        for x in (-1.2, -0.4, 0.4, 1.2):
            cyl(k, (x, -1.5, 0), (x, -1.5, 1.8), 0.09, "t_marble", sides=6)
        T.gable(k, -1.4, 1.4, -1.75, -1.05, 1.8, 0.45, TINT_D, end="t_marble", axis="x", over=0.08)
        bx(k, (0, -1.0, 0.75), (0.8, 0.04, 1.5), TINT_X)
        cb(k, (0, -1.25, 0.06), (3.2, 1.2, 0.12), S["stone_l"], bevel=0.08)          # the paved forecourt
        # an awning over the door on two spears, a red-and-cream valance
        for sx in (-1, 1):
            pole(k, (sx * 0.75, -2.45, 0), (sx * 0.75, -2.45, 1.55), 0.06, S["wood_d"])
        add_faces(k, [V(-0.85, -1.75, 1.75), V(0.85, -1.75, 1.75), V(0.85, -2.5, 1.5), V(-0.85, -2.5, 1.5)], [[0, 1, 2, 3]], [TINT])
        for i in range(6):
            bx(k, (-0.71 + i * 0.284, -2.52, 1.42), (0.14, 0.03, 0.16), (TINT_D, S["cloth"])[i % 2])
        # the legion's eagle on its pole, wreathed, and a signum either side
        pole(k, (0, -2.7, 0), (0, -2.7, 3.1), 0.08, S["wood_d"])
        cb(k, (0, -2.7, 0.1), (0.42, 0.42, 0.2), S["stone"], bevel=0.25)
        cyl(k, (0, -2.74, 2.75), (0, -2.66, 2.75), 0.2, "t_leaf_dark", sides=10)
        cb(k, (0, -2.7, 3.2), (0.22, 0.2, 0.24), S["trim"], bevel=0.3)
        for sx in (-1, 1):
            tri2(k, (0, -2.7, 3.22), (sx * 0.5, -2.7, 3.55), (sx * 0.14, -2.7, 3.1), S["trim"], t=0.07)
            pole(k, (sx * 1.75, -1.9, 0), (sx * 1.75, -1.9, 2.7), 0.07, S["wood_d"])
            for z in (1.7, 2.0, 2.3):
                cyl(k, (sx * 1.75, -1.95, z), (sx * 1.75, -1.98, z), 0.13, S["trim"], sides=8)
            cb(k, (sx * 1.75, -1.9, 2.8), (0.34, 0.1, 0.22), S["trim"], bevel=0.2)
            weapon_stand(k, sx * 1.25, -2.35, S)
            shield(k, sx * 1.25, -2.55, 0.45, S, 0)
        amphora(k, (1.5, 0.9, 0), 1.0)
        amphora(k, (1.75, 0.6, 0), 0.9)
        crate(k, (-1.75, 0.8, 0), 0.5, S)
        return
    if e == "egypt":
        # the pharaoh's pavilion: a gilded canopy on papyrus columns over a dais, fans either side
        cb(k, (0, 0, 0.14), (3.4, 3.0, 0.28), S["stone_l"], bevel=0.06)
        for x in (-1.45, -0.5, 0.5, 1.45):
            for y in (-1.25, 1.2):
                cyl(k, (x, y, 0.28), (x, y, 2.3), 0.12, S["stone_l"], sides=6)
                cyl(k, (x, y, 2.1), (x, y, 2.38), 0.12, "t_jade", r1=0.22, sides=6)
        cb(k, (0, 0, 2.5), (3.6, 3.2, 0.24), TINT, bevel=0.06)
        for i in range(12):
            bx(k, (-1.65 + i * 0.3, -1.61, 2.42), (0.14, 0.03, 0.2), (S["trim"], "t_cloth_blue")[i % 2])
        cb(k, (0, 0.6, 0.6), (2.6, 1.4, 0.65), S["cloth"], bevel=0.05)
        for s in (-1, 1):
            pole(k, (s * 1.85, -1.5, 0), (s * 1.85, -1.5, 2.4), 0.06, S["wood_d"])
            add_faces(k, [V(s * 1.85, -1.5, 2.35), V(s * 2.25, -1.5, 2.85), V(s * 1.45, -1.5, 2.85)], [[0, 1, 2]], [S["cloth"]])
        return
    if e == "japan":
        # the honjin: a big maku enclosure, a raised folding-stool dais, a war fan and tall nobori
        era_tent_mid(k, rng, S)
        for x in (-1.8, 1.8):
            pole(k, (x, -1.45, 0), (x, -1.45, 3.4), 0.06, S["wood_d"])
            pole(k, (x, -1.45, 3.3), (x + 0.0, -1.45, 3.3), 0.05, S["wood_d"])
            bx(k, (x, -1.45, 2.55), (0.4, 0.04, 1.5), TINT)
            bx(k, (x, -1.47, 3.05), (0.42, 0.04, 0.16), TINT_X)
        cb(k, (0, 0.3, 0.3), (0.5, 0.4, 0.6), S["wood_d"], bevel=0.2)
        return
    if e in ("industrial",):
        # the HQ dugout: a sandbagged hut, a corrugated roof, a lit door, a field telephone mast
        sandbags(k, -1.6, 1.6, -1.2, 0, 4, S)
        cb(k, (0, 0.2, 0.7), (3.1, 2.4, 1.4), S["wood"], bevel=0.04)
        add_faces(k, [V(-1.7, -1.4, 1.5), V(1.7, -1.4, 1.5), V(1.7, 1.5, 1.75), V(-1.7, 1.5, 1.75)], [[0, 1, 2, 3]], ["t_iron_light"])
        bx(k, (0, -1.0, 0.75), (0.6, 0.06, 1.1), "lamp_warm")
        pole(k, (1.3, 0.8, 1.6), (1.3, 0.8, 3.6), 0.07, S["wood_d"])
        pole(k, (1.0, 0.8, 3.4), (1.6, 0.8, 3.4), 0.05, S["wood_d"])
        bx(k, (-0.9, -1.45, 1.15), (0.6, 0.04, 0.32), TINT)
        lantern(k, (0.6, -1.5, 1.2), S, 0.9)
        return
    if e == "artdeco":
        # the concrete command bunker: a long casemate, rounded corners, a slit, a radio mast, a lamp
        cb(k, (0, 0, 0.75), (3.4, 2.6, 1.5), S["stone"], bevel=0.12)
        cb(k, (0, 0, 1.6), (3.6, 2.8, 0.25), S["stone_d"], bevel=0.1)
        bx(k, (0, -1.31, 1.0), (2.2, 0.06, 0.16), "lamp_white")
        bx(k, (-1.1, -1.31, 0.45), (0.6, 0.06, 0.9), "t_dark")
        pole(k, (1.2, 0.7, 1.7), (1.2, 0.7, 3.8), 0.05, S["metal"])
        for z in (2.6, 3.2):
            pole(k, (0.9, 0.7, z), (1.5, 0.7, z), 0.03, S["metal"])
        bx(k, (0.4, -1.32, 0.55), (0.8, 0.03, 0.4), TINT)
        cb(k, (-1.2, 0.4, 1.92), (0.55, 0.55, 0.4), S["stone_d"], bevel=0.2)
        return
    if e == "coldwar":
        # the command post: a container on blocks, a radar dish, antennas, a floodlight
        cb(k, (0, 0, 0.95), (3.4, 2.2, 1.6), S["cloth"], bevel=0.04)
        for x in (-1.2, 1.2):
            cb(k, (x, 0, 0.08), (0.5, 2.0, 0.16), S["stone_d"], bevel=0.1)
        for i in range(7):
            bx(k, (-1.5 + i * 0.5, -1.11, 0.95), (0.06, 0.04, 1.5), S["cloth_d"])
        bx(k, (0.9, -1.12, 0.85), (0.6, 0.04, 1.2), "t_dark")
        bx(k, (-0.6, -1.12, 1.25), (1.0, 0.04, 0.35), "lamp_white")
        cyl(k, (-0.9, 0.3, 1.75), (-0.9, 0.3, 2.3), 0.07, S["metal"], sides=6)
        T.dome(k, (-0.9, 0.3, 2.3), 0.6, "t_white", sides=8, rings=2, squash=0.45)
        for x in (0.6, 1.3):
            pole(k, (x, 0.6, 1.75), (x, 0.6, 3.6), 0.03, "t_iron")
        bx(k, (0, -1.13, 1.6), (0.9, 0.02, 0.2), TINT)
        return
    if e == "future":
        # the command dome: a big hex dome on a lit ring, a holo antenna, a landing light
        T.dome(k, (0, 0, 0.35), 1.85, S["cloth"], sides=8, rings=4, squash=0.85, col2=S["cloth_d"])
        cyl(k, (0, 0, 0), (0, 0, 0.36), 1.9, S["stone_d"], sides=8)
        cyl(k, (0, 0, 0.36), (0, 0, 0.46), 1.88, "glow_cyan", sides=8)
        bx(k, (0, -1.65, 0.75), (0.9, 0.3, 1.1), "lamp_cyan")
        pole(k, (0, 0, 1.8), (0, 0, 3.6), 0.06, S["metal"])
        for z in (2.6, 3.0, 3.4):
            cyl(k, (0, 0, z), (0, 0, z + 0.04), 0.3 - (z - 2.6) * 0.25, "glow_cyan", sides=6)
        bx(k, (0, -1.6, 1.55), (1.4, 0.2, 0.18), TINT)
        return
    # camelot, tudor, napoleon: the grand pavilion (round, striped, scalloped, a pennant) with a guarded door
    round_tent(k, 1.65, 1.35, 1.9, 12, cl, S)
    for s in (-1, 1):
        pole(k, (s * 0.55, -1.95, 0), (s * 0.55, -1.95, 1.5), 0.07, S["wood_d"])
    add_faces(k, [V(-0.62, -1.6, 1.45), V(0.62, -1.6, 1.45), V(0.62, -2.0, 1.45), V(-0.62, -2.0, 1.45)], [[0, 1, 2, 3]], [TINT_D])
    if e == "tudor":
        cb(k, (0, -1.98, 1.6), (0.5, 0.06, 0.34), "t_gold", bevel=0.2)
    if e == "napoleon":
        lantern(k, (0.75, -2.0, 1.25), S, 0.9)


# ------------------------------------------------------------------ the standard
@era_props("banner", cloth=1.0)
def era_banner(k, rng, S):
    e = S["era"]
    base = S["stone"] if e not in ("future",) else S["stone_d"]
    if e == "campfire":
        # a totem standard: a pole crowned with horns, a skull and hanging hide strips
        pole(k, (0, 0, 0), (0, 0, 2.8), 0.1, S["wood_d"])
        cb(k, (0, 0, 2.75), (0.36, 0.3, 0.32), "t_bone", bevel=0.35)
        for s in (-1, 1):
            pole(k, (s * 0.12, 0, 2.85), (s * 0.55, 0, 3.15), 0.07, "t_bone")
            pole(k, (s * 0.55, 0, 3.15), (s * 0.5, 0, 3.4), 0.05, "t_bone")
        for i, x in enumerate((0.1, 0.32, 0.54)):
            bx(k, (x, 0, 2.15 - i * 0.05), (0.14, 0.04, 0.8 - i * 0.12), (TINT, TINT_D, TINT)[i])
        pole(k, (0, 0, 2.55), (0.65, 0, 2.55), 0.05, S["wood_d"])
        cb(k, (0, 0, 0.1), (0.4, 0.4, 0.2), base, bevel=0.3)
        return
    if e in ("rome",):
        # the signum: discs, a crossbar with a cloth vexillum, the eagle on top
        pole(k, (0, 0, 0), (0, 0, 3.0), 0.08, S["wood_d"])
        for z in (1.2, 1.5, 1.8):
            cyl(k, (0, -0.04, z), (0, 0.04, z), 0.16, S["trim"], sides=8)
        pole(k, (-0.5, 0, 2.55), (0.5, 0, 2.55), 0.06, S["wood_d"])
        cb(k, (0, 0, 2.15), (0.95, 0.05, 0.75), TINT, bevel=0.06)
        for x in (-0.35, 0, 0.35):
            cb(k, (x, 0, 1.72), (0.12, 0.05, 0.12), S["trim"], bevel=0.3)
        cb(k, (0, 0, 3.08), (0.22, 0.2, 0.22), S["trim"], bevel=0.3)
        for s in (-1, 1):
            tri2(k, (0, 0, 3.1), (s * 0.42, 0, 3.35), (s * 0.12, 0, 3.0), S["trim"], t=0.06)
        cb(k, (0, 0, 0.1), (0.35, 0.35, 0.2), base, bevel=0.3)
        return
    if e == "egypt":
        # the fan standard: a pole with a gilded fan of feathers and a cloth below
        pole(k, (0, 0, 0), (0, 0, 2.7), 0.07, S["wood_d"])
        for i in range(7):
            a = math.radians(-60 + i * 20)
            tri2(k, (0, 0, 2.7), (math.sin(a) * 0.65 - 0.08, 0, 2.7 + math.cos(a) * 0.65),
                 (math.sin(a) * 0.65 + 0.08, 0, 2.7 + math.cos(a) * 0.65), (S["cloth"], TINT)[i % 2], t=0.05)
        cb(k, (0, 0, 2.7), (0.2, 0.1, 0.2), S["trim"], bevel=0.3)
        cb(k, (0.3, 0, 2.15), (0.55, 0.05, 0.7), TINT, bevel=0.06)
        cb(k, (0, 0, 0.1), (0.35, 0.35, 0.2), base, bevel=0.3)
        return
    if e == "japan":
        # the nobori: a tall narrow banner on an L-frame
        pole(k, (0, 0, 0), (0, 0, 3.6), 0.07, S["wood_d"])
        pole(k, (0, 0, 3.5), (0.5, 0, 3.5), 0.05, S["wood_d"])
        cb(k, (0.27, 0, 2.3), (0.48, 0.04, 2.35), TINT, bevel=0.03)
        cyl(k, (0.27, -0.03, 3.0), (0.27, -0.05, 3.0), 0.16, "t_white", sides=8)
        bx(k, (0.27, -0.03, 1.2), (0.5, 0.02, 0.12), TINT_X)
        cb(k, (0, 0, 0.1), (0.35, 0.35, 0.2), base, bevel=0.3)
        return
    if e == "future":
        # a holo banner: an emitter post and a glowing panel in the army's colour
        cb(k, (0, 0, 0.15), (0.5, 0.5, 0.3), S["stone_d"], bevel=0.2)
        cb(k, (0, 0, 1.4), (0.16, 0.16, 2.5), S["stone"], bevel=0.2)
        cb(k, (0, 0, 2.7), (0.26, 0.26, 0.12), "glow_cyan", bevel=0.3)
        cb(k, (0.45, 0, 2.1), (0.75, 0.04, 1.0), TINT, bevel=0.05)
        bx(k, (0.45, -0.03, 2.1), (0.78, 0.02, 0.06), "glow_cyan")
        return
    if e in ("industrial", "artdeco", "coldwar"):
        # a regimental flag on a steel pole, a guy line, a sandbag foot
        pole(k, (0, 0, 0), (0, 0, 3.4), 0.06, S["metal"] if e != "industrial" else S["wood_d"])
        cb(k, (0, 0, 3.42), (0.1, 0.1, 0.1), "t_gold", bevel=0.3)
        flag_on(k, (0.03, 0, 3.3), 1.05, 0.7, S)
        for i in range(3):
            a = 2 * math.pi * i / 3
            cb(k, (math.cos(a) * 0.3, math.sin(a) * 0.3, 0.12), (0.45, 0.28, 0.24), "prop_sandbag", bevel=0.4,
               rot=(0, 0, math.degrees(a) + 90))
        return
    # the rest: a hanging banner on a crossbar (heraldic), the era's finial
    pole(k, (0, 0, 0), (0, 0, 3.1), 0.08, S["wood_d"])
    pole(k, (-0.1, 0, 2.75), (0.9, 0, 2.75), 0.06, S["wood_d"])
    cb(k, (0.4, 0, 2.05), (0.8, 0.05, 1.3), TINT, bevel=0.06)
    bx(k, (0.4, -0.035, 2.15), (0.32, 0.02, 0.32), TINT_D if e != "tudor" else "t_cloth_white")
    if e in ("camelot", "tudor", "napoleon"):
        for x in (0.12, 0.4, 0.68):
            tri2(k, (x - 0.13, 0, 1.4), (x + 0.13, 0, 1.4), (x, 0, 1.18), TINT_M, t=0.05)
    fin = {"troy": "t_bronze", "qin": "t_gold", "napoleon": "t_gold"}.get(e, S["trim"])
    if e == "napoleon":
        cb(k, (0, 0, 3.2), (0.22, 0.14, 0.18), fin, bevel=0.3)            # the eagle
        for s in (-1, 1):
            tri2(k, (0, 0, 3.22), (s * 0.3, 0, 3.4), (s * 0.08, 0, 3.12), fin, t=0.05)
    elif e == "troy":
        cyl(k, (0, -0.04, 3.2), (0, 0.04, 3.2), 0.22, fin, sides=10)       # a bronze sun disc
    elif e == "qin":
        cb(k, (0, 0, 3.15), (0.12, 0.12, 0.3), fin, bevel=0.2, taper=(0.3, 0.3))
        for z in (2.95, 3.05):
            bx(k, (0, 0, z), (0.3, 0.04, 0.04), "t_cloth_red")
    else:
        cb(k, (0, 0, 3.16), (0.16, 0.16, 0.16), fin, bevel=0.3, rot=(0, 0, 45))
    cb(k, (0, 0, 0.1), (0.35, 0.35, 0.2), base, bevel=0.3)


# ------------------------------------------------------------------ the fortification set: wall segment and tower
@era_props("fortwall")
def era_wall(k, rng, S):
    """A 3-unit wall segment (the gate stays open between them): the era's own fortification."""
    e = S["era"]
    st = (S["stone"], S["stone_d"], S["stone_l"])
    if e == "campfire":
        # a thorn-and-stake hedge: sharpened logs leaning out over a bank of brush, bones tied on
        cb(k, (0, 0.1, 0.25), (3.1, 0.9, 0.5), "t_dirt_dark", bevel=0.3)
        for i in range(10):
            x = -1.4 + i * 0.31 + rng.uniform(-0.05, 0.05)
            h = rng.uniform(1.6, 2.1)
            pole(k, (x, 0.2, 0), (x, -0.35, h), 0.15, (S["wood"], S["wood_d"])[i % 2])
            cb(k, (x, -0.38, h + 0.05), (0.13, 0.13, 0.22), S["cloth"], bevel=0.2, taper=(0.15, 0.15))
        for i in range(5):
            cb(k, (rng.uniform(-1.3, 1.3), 0.15, 0.55), (0.5, 0.45, 0.35), ("t_leaf_dark", "prop_dry_dark")[i % 2], bevel=0.35)
        cb(k, (0.3, -0.2, 1.3), (0.25, 0.2, 0.22), "t_bone", bevel=0.35)
        return
    if e == "troy":
        # Cyclopean walls: huge irregular blocks, battered, a bronze-studded parapet
        cb(k, (0, 0, 0.2), (3.1, 1.05, 0.4), st[1], bevel=0.12)
        x = -1.5
        r = 0
        while x < 1.5:
            w = rng.uniform(0.55, 0.95)
            w = min(w, 1.5 - x)
            h = rng.uniform(0.5, 0.75)
            for z0 in (0.4, 0.4 + h + 0.02):
                hh = h if z0 == 0.4 else rng.uniform(0.45, 0.65)
                cb(k, (x + w / 2, 0, z0 + hh / 2), (w - 0.04, 0.95 - z0 * 0.12, hh - 0.03), st[(r + int(z0 * 10)) % 3], bevel=0.18,
                   rot=(0, 0, rng.uniform(-2, 2)))
            x += w
            r += 1
        cb(k, (0, 0, 1.85), (3.05, 0.8, 0.12), st[1], bevel=0.12)
        for i in range(5):
            cb(k, (-1.2 + i * 0.6, -0.2, 2.1), (0.38, 0.32, 0.36), st[i % 2], bevel=0.16)
            cyl(k, (-1.2 + i * 0.6, -0.37, 2.1), (-1.2 + i * 0.6, -0.4, 2.1), 0.1, S["metal"], sides=6)
        return
    if e == "qin":
        # rammed earth: layered tamped bands, a grey-tiled coping, red lacquer posts
        for i in range(6):
            z = 0.18 + i * 0.34
            cb(k, (0, 0, z), (3.05 - i * 0.03, 1.0 - i * 0.04, 0.33), (S["stone"], S["stone_d"])[i % 2], bevel=0.06)
        T.gable(k, -1.55, 1.55, -0.45, 0.45, 2.15, 0.35, S["roof"], axis="x", over=0.12, thick=0.06, col_under=S["roof_d"])
        for x in (-1.2, 0, 1.2):
            bx(k, (x, -0.47, 1.0), (0.12, 0.04, 2.0), S["wood"])
        return
    if e == "rome":
        # the castra's rampart: the fossa (a V ditch, its spoil heaped into the agger), the agger faced with cut turf in
        # courses, a pointed-stake palisade along its crest, a plank walkway behind on posts
        bx(k, (0, -1.05, 0.01), (3.1, 0.5, 0.02), "t_mud")                                # the ditch's dark floor
        for sy, z in ((-1.35, 0.12), (-0.75, 0.1)):
            cb(k, (0, sy, z / 2), (3.1, 0.18, z), "t_dirt_dark", bevel=0.3)                  # its lips
        add_faces(k, [V(-1.55, -0.6, 0), V(1.55, -0.6, 0), V(1.55, -0.2, 1.15), V(-1.55, -0.2, 1.15)], [[0, 1, 2, 3]], ["t_dirt"])
        for r in range(4):                                                                   # turf courses on the face
            z = 0.12 + r * 0.27
            y = -0.56 + r * 0.095
            for i in range(6 if r % 2 else 5):
                x = -1.25 + i * 0.5 + (0.0 if r % 2 else 0.25) - (0.25 if r % 2 else 0)
                if abs(x) > 1.4:
                    continue
                cb(k, (x, y, z), (0.46, 0.14, 0.24), ("t_grass_dark", "t_dirt_dark", "t_mud")[(r * 2 + i) % 3], bevel=0.2,
                   rot=(-20, 0, 0))
        cb(k, (0, 0.35, 0.6), (3.1, 1.2, 1.2), "t_dirt", bevel=0.08)                       # the agger's core
        bx(k, (0, 0.35, 1.215), (3.1, 1.2, 0.03), "t_grass_dark")
        for i in range(12):                                                                  # the palisade
            x = -1.45 + i * 0.264
            top = 2.15 + (0.1 if i % 2 else 0)
            pole(k, (x, -0.12, 1.1), (x, -0.12, top), 0.14, (S["wood"], S["wood_d"])[i % 2])
            cb(k, (x, -0.12, top + 0.08), (0.12, 0.12, 0.18), S["wood"], bevel=0.2, taper=(0.15, 0.15))
        for z in (1.45, 1.9):
            pole(k, (-1.55, -0.2, z), (1.55, -0.2, z), 0.07, S["wood_d"])
        for i in range(7):                                                                   # the walkway
            bx(k, (-1.35 + i * 0.45, 0.45, 1.4), (0.42, 0.7, 0.06), (S["wood"], S["wood_d"])[i % 2])
        for x in (-1.3, 0, 1.3):
            pole(k, (x, 0.75, 1.2), (x, 0.75, 1.4), 0.08, S["wood_d"])
        shield(k, 0.7, 0.2, 1.85, S, 0, lean=8)
        return
    if e == "egypt":
        # a battered sandstone wall, a painted band, a cavetto cornice
        cb(k, (0, 0, 1.0), (3.1, 1.0, 2.0), S["stone"], bevel=0.04, taper=(1, 0.78))
        masonry(k, rng, -1.4, 1.4, 0.05, 1.5, 0.06, 4, (S["stone"], S["stone_d"], S["stone_l"]), y=-0.43, bw=0.75)
        bx(k, (0, -0.42, 1.75), (3.05, 0.06, 0.14), "t_cloth_blue")
        bx(k, (0, -0.43, 1.6), (3.05, 0.06, 0.07), S["trim"])
        cb(k, (0, 0, 2.08), (3.15, 0.95, 0.2), S["stone_l"], bevel=0.1, taper=(1.1, 1.1))
        return
    if e == "camelot":
        # a gothic curtain: coursed grey stone, arrow loops, a corbelled walk and merlons
        cb(k, (0, 0, 0.18), (3.1, 0.95, 0.36), st[1], bevel=0.12)
        masonry(k, rng, -1.5, 1.5, 0.34, 1.75, 0.74, 4, st, bw=0.62)
        for x in (-0.75, 0.75):
            bx(k, (x, -0.38, 1.05), (0.1, 0.06, 0.55), "t_dark")
        cb(k, (0, -0.06, 1.82), (3.1, 0.9, 0.14), st[1], bevel=0.15)
        for i in range(10):
            cb(k, (-1.4 + i * 0.31, -0.36, 1.72), (0.12, 0.14, 0.14), st[1], bevel=0.2)
        for i in range(5):
            cb(k, (-1.24 + i * 0.62, -0.26, 2.08), (0.4, 0.34, 0.4), st[i % 2], bevel=0.16)
        return
    if e == "tudor":
        # a brick curtain with stone quoins and a sloped stone coping, a gunloop
        cb(k, (0, 0, 0.2), (3.1, 0.95, 0.4), S["stone_l"], bevel=0.1)
        for r in range(9):
            z = 0.45 + r * 0.17
            for i in range(9 if r % 2 else 10):
                x = -1.5 + (i + (0.5 if r % 2 else 0)) * 0.3 + 0.15
                if x > 1.5:
                    continue
                bx(k, (x, 0, z), (0.28, 0.82, 0.15), ("t_brick", "t_brick_dark", "t_brick_light")[(r * 3 + i) % 5 % 3])
        for x in (-1.45, 1.45):
            for r in range(4):
                cb(k, (x, -0.02, 0.55 + r * 0.38), (0.24, 0.86, 0.34), S["stone_l"], bevel=0.1)
        cyl(k, (0, -0.44, 1.0), (0, -0.4, 1.0), 0.09, "t_dark", sides=8)
        cb(k, (0, 0, 2.03), (3.1, 0.95, 0.22), S["stone_l"], bevel=0.1, taper=(1, 0.5))
        return
    if e == "japan":
        # a plastered wall on a stone base under a tiled roof, triangle and square loopholes
        cb(k, (0, 0, 0.35), (3.1, 1.1, 0.7), S["stone"], bevel=0.12, taper=(1, 0.9))
        for i in range(5):
            cb(k, (-1.2 + i * 0.6, -0.5, 0.35), (0.55, 0.12, 0.6), (S["stone"], S["stone_d"])[i % 2], bevel=0.18)
        cb(k, (0, 0, 1.3), (3.05, 0.7, 1.2), S["stone_l"], bevel=0.03)
        bx(k, (0, -0.36, 0.83), (3.05, 0.04, 0.24), S["wood_d"])
        for i, x in enumerate((-1.0, -0.33, 0.33, 1.0)):
            if i % 2:
                bx(k, (x, -0.36, 1.35), (0.18, 0.04, 0.18), "t_dark")
            else:
                tri2(k, (x - 0.12, -0.37, 1.25), (x + 0.12, -0.37, 1.25), (x, -0.37, 1.45), "t_dark", t=0.03)
        T.gable(k, -1.55, 1.55, -0.38, 0.38, 1.9, 0.38, S["roof"], axis="x", over=0.16, thick=0.08, col_under=S["roof_d"])
        return
    if e == "napoleon":
        # a redoubt: an earth parapet revetted with gabions and fascines, a cannon embrasure
        cb(k, (0, 0.25, 0.55), (3.1, 1.3, 1.1), "t_grass_dark", bevel=0.25, taper=(1, 0.6))
        for i in range(4):
            x = -1.15 + i * 0.77
            if i == 1:
                continue
            k.cyl(V(x, -0.35, 0), V(x, -0.35, 1.0), 0.36, 0.34, sides=8, color="prop_dead_wood", bone="root")
            for z in (0.3, 0.65):
                k.cyl(V(x, -0.35, z), V(x, -0.35, z + 0.06), 0.37, 0.37, sides=8, color=S["wood_d"], bone="root")
            cb(k, (x, -0.35, 1.03), (0.55, 0.55, 0.12), "t_dirt", bevel=0.35)
        for z in (0.2, 0.45):
            pole(k, (-0.55, -0.45, z), (-0.05, -0.45, z), 0.2, "t_reed")
        cyl(k, (-0.32, -0.1, 0.75), (-0.32, -0.75, 0.82), 0.1, "t_iron", r1=0.09, sides=8)  # a barrel in the embrasure
        return
    if e == "industrial":
        # the trench parapet: sandbags on a timber revetment, a firestep, wire on pickets ahead
        for i in range(6):
            bx(k, (-1.25 + i * 0.5, 0.15, 0.45), (0.1, 0.1, 0.9), S["wood_d"])
        bx(k, (0, 0.2, 0.45), (3.0, 0.06, 0.85), S["wood"])
        sandbags(k, -1.5, 1.5, -0.05, 0.0, 4, S)
        for x in (-1.2, 0.0, 1.2):
            pole(k, (x, -0.85, 0), (x, -0.85, 0.8), 0.05, "t_iron")
        wire_coil(k, -1.4, 1.4, -0.85, 0.42, 0.32, n=8)
        return
    if e == "artdeco":
        # a concrete wall with a firing slit, a sandbag top and Czech hedgehogs at its foot
        cb(k, (0, 0, 0.75), (3.1, 0.9, 1.5), S["stone"], bevel=0.08)
        bx(k, (0, -0.45, 1.05), (1.6, 0.06, 0.14), "t_dark")
        sandbags(k, -1.5, 1.5, 0.0, 1.5, 1, S)
        for x in (-1.0, 1.0):
            for a in (0, 60, 120):
                bx(k, (x, -0.95, 0.35), (0.9, 0.09, 0.09), "t_iron", rot=(35, 0, a))
        return
    if e == "coldwar":
        # jersey barriers under a coil of razor wire on posts, a warning sign
        for i in range(3):
            x = -1.0 + i * 1.0
            cb(k, (x, 0, 0.45), (0.96, 0.7, 0.9), S["stone"] if i != 1 else S["stone_l"], bevel=0.1, taper=(1, 0.35))
            bx(k, (x, -0.33, 0.12), (0.96, 0.04, 0.12), "t_paint_yel")
        for x in (-1.35, 0.0, 1.35):
            pole(k, (x, 0.0, 0.8), (x, 0.0, 1.9), 0.05, S["metal"])
            pole(k, (x, 0.0, 1.9), (x, -0.25, 2.1), 0.04, S["metal"])
        wire_coil(k, -1.45, 1.45, -0.05, 1.55, 0.26, n=11, col="t_chrome")
        bx(k, (0.5, -0.36, 0.55), (0.4, 0.03, 0.3), "t_paint_red")
        return
    # future: an energy barrier between two emitter pylons, a lit base rail
    for s in (-1, 1):
        cb(k, (s * 1.35, 0, 0.12), (0.55, 0.65, 0.24), S["stone_d"], bevel=0.2)
        cb(k, (s * 1.35, 0, 1.1), (0.3, 0.36, 1.95), S["stone"], bevel=0.15, taper=(0.8, 0.8))
        cb(k, (s * 1.35, 0, 2.12), (0.36, 0.36, 0.14), "glow_cyan", bevel=0.25)
    for z in (0.5, 0.95, 1.4, 1.85):
        bx(k, (0, 0, z), (2.4, 0.04, 0.06), "glow_cyan")
    bx(k, (0, 0, 1.15), (2.4, 0.015, 1.5), "lamp_cyan")
    bx(k, (0, 0, 0.1), (2.6, 0.32, 0.12), S["stone_d"])
    bx(k, (0, -0.17, 0.12), (2.5, 0.03, 0.04), "glow_cyan")


@era_props("tower")
def era_tower(k, rng, S):
    """The gate and corner tower: the era's tallest piece (2.3 square, 3.5 tall)."""
    e = S["era"]
    st = (S["stone"], S["stone_d"], S["stone_l"])
    if e == "campfire":
        # a lookout: a log platform on four leaning posts, a ladder, a hide shelter and a fire basket
        for x in (-0.8, 0.8):
            for y in (-0.8, 0.8):
                pole(k, (x * 1.15, y * 1.15, 0), (x, y, 2.6), 0.14, S["wood"])
        for i in range(6):
            pole(k, (-1.0, -0.85 + i * 0.34, 2.45), (1.0, -0.85 + i * 0.34, 2.45), 0.16, (S["wood"], S["wood_d"])[i % 2])
        pole(k, (-1.0, -0.95, 0.9), (1.0, 0.95, 0.9), 0.1, S["wood_d"])
        pole(k, (1.0, -0.95, 0.9), (-1.0, 0.95, 0.9), 0.1, S["wood_d"])
        drape(k, 0, 0.2, 1.8, 1.4, 2.55, 0.9, [S["cloth"], S["cloth_d"]], n=4)
        for i in range(6):
            pole(k, (-0.3, -1.3 + 0.0, i * 0.45), (0.3, -1.3, i * 0.45), 0.06, S["wood_d"])
        for s in (-1, 1):
            pole(k, (s * 0.3, -1.4, 0), (s * 0.3, -1.0, 2.5), 0.07, S["wood_d"])
        cyl(k, (0.8, -0.8, 2.55), (0.8, -0.8, 2.8), 0.2, "t_iron", r1=0.26, sides=6)
        blaze(k, (0.8, -0.8, 2.75), 0.32, rng, n=3)
        return
    if e == "troy":
        # a square tower of Cyclopean blocks, a bronze-plated gallery, horns of consecration on the parapet
        for r in range(5):
            cb(k, (0, 0, 0.35 + r * 0.6), (2.2 - r * 0.05, 2.2 - r * 0.05, 0.58), st[r % 3], bevel=0.14, rot=(0, 0, rng.uniform(-2, 2)))
        cb(k, (0, 0, 3.1), (2.4, 2.4, 0.18), st[1], bevel=0.1)
        bx(k, (0, -1.12, 2.4), (1.4, 0.06, 0.3), S["metal"])
        for i, x in enumerate((-0.7, 0.0, 0.7)):
            cb(k, (x, -1.0, 3.35), (0.5, 0.25, 0.14), st[2], bevel=0.2)
            for s in (-1, 1):
                pole(k, (x + s * 0.08, -1.0, 3.4), (x + s * 0.22, -1.0, 3.72), 0.08, st[2])
        bx(k, (0, -1.11, 1.2), (0.12, 0.06, 0.5), "t_dark")
        return
    if e == "qin":
        # a rammed-earth gate tower: a tamped base, a timber gallery with red posts and a double-eaved roof
        for i in range(5):
            cb(k, (0, 0, 0.2 + i * 0.38), (2.3 - i * 0.06, 2.3 - i * 0.06, 0.37), (S["stone"], S["stone_d"])[i % 2], bevel=0.06)
        cb(k, (0, 0, 2.0), (1.8, 1.8, 0.9), "t_plaster", bevel=0.03)
        for x in (-0.85, 0, 0.85):
            bx(k, (x, -0.91, 2.0), (0.1, 0.04, 0.9), S["wood"])
        bx(k, (0, -0.92, 2.0), (0.5, 0.03, 0.3), "lamp_red")
        T.hip(k, -1.15, 1.15, -1.15, 1.15, 2.42, 0.42, S["roof"], over=0.22, lift=0.18, col2=S["roof_d"])
        T.hip(k, -0.7, 0.7, -0.7, 0.7, 2.9, 0.55, S["roof"], over=0.18, lift=0.16, col2=S["roof_d"])
        return
    if e == "rome":
        # a timber watchtower on a stone footing: four posts, X-braces, a planked gallery with a boarded parapet and
        # the guards' shields hung along it, a ladder up the front, a tiled roof, a signal brazier
        for x in (-0.8, 0.8):
            for y in (-0.8, 0.8):
                cb(k, (x, y, 0.2), (0.45, 0.45, 0.4), S["stone"], bevel=0.2)
                pole(k, (x, y, 0.35), (x, y, 3.0), 0.16, S["wood"])
        for s in (-1, 1):
            pole(k, (-0.8, s * 0.8, 0.5), (0.8, s * 0.8, 2.0), 0.07, S["wood_d"])
            pole(k, (0.8, s * 0.8, 0.5), (-0.8, s * 0.8, 2.0), 0.07, S["wood_d"])
            pole(k, (s * 0.8, -0.8, 0.5), (s * 0.8, 0.8, 2.0), 0.07, S["wood_d"])
        cb(k, (0, 0, 2.1), (2.1, 2.1, 0.12), S["wood_d"], bevel=0.1)
        for s in (-1, 1):
            for i in range(5):
                bx(k, (-0.84 + i * 0.42, s * 1.02, 2.42), (0.4, 0.06, 0.52), (S["wood"], S["wood_d"])[i % 2])
                bx(k, (s * 1.02, -0.84 + i * 0.42, 2.42), (0.06, 0.4, 0.52), (S["wood"], S["wood_d"])[i % 2])
        for x in (-0.6, 0.0, 0.6):
            shield(k, x, -1.1, 2.25, S, 0, lean=-6)
        for s in (-1, 1):
            pole(k, (s * 0.25, -1.55, 0), (s * 0.25, -1.05, 2.1), 0.06, S["wood_d"])
        for i in range(7):
            u = (i + 0.5) / 7
            pole(k, (-0.25, -1.55 + 0.5 * u, 2.1 * u), (0.25, -1.55 + 0.5 * u, 2.1 * u), 0.04, S["wood_d"])
        T.pyramid_roof(k, 0, 0, 2.0, 2.0, 3.0, 0.75, S["roof"], over=0.16, col2=S["roof_d"])
        cyl(k, (0.7, 0.7, 2.16), (0.7, 0.7, 2.4), 0.16, "t_bronze", r1=0.22, sides=6)
        blaze(k, (0.7, 0.7, 2.38), 0.3, rng, n=3)
        return
    if e == "egypt":
        # a pylon gate tower: battered sandstone, a cavetto cornice, a flagstaff and a painted relief band
        cb(k, (0, 0, 1.5), (2.3, 2.0, 3.0), S["stone"], bevel=0.03, taper=(0.78, 0.82))
        for z in (0.5, 1.2, 1.9):
            bx(k, (0, -0.92 + z * 0.06, z), (1.9 - z * 0.15, 0.04, 0.05), S["stone_d"])
        bx(k, (0, -0.82, 2.35), (1.6, 0.04, 0.28), "t_cloth_blue")
        bx(k, (0, -0.83, 2.35), (0.3, 0.04, 0.28), S["trim"])
        cb(k, (0, 0, 3.1), (2.0, 1.8, 0.24), S["stone_l"], bevel=0.1, taper=(1.12, 1.12))
        pole(k, (0.7, -0.95, 0), (0.7, -0.95, 3.9), 0.07, S["wood_d"])
        bx(k, (0.95, -0.95, 3.6), (0.45, 0.04, 0.3), TINT)
        return
    if e == "camelot":
        # a round tower with a conical slate cap, arrow loops and a pennant
        for r in range(5):
            cyl(k, (0, 0, r * 0.55), (0, 0, r * 0.55 + 0.56), 1.05 - r * 0.02, st[r % 2], sides=10)
        cyl(k, (0, 0, 2.75), (0, 0, 2.95), 1.18, st[1], sides=10)
        for i in range(10):
            a = 2 * math.pi * i / 10
            if i % 2 == 0:
                cb(k, (math.cos(a) * 1.08, math.sin(a) * 1.08, 3.08), (0.32, 0.3, 0.28), st[0], bevel=0.15, rot=(0, 0, math.degrees(a)))
        T.cone(k, (0, 0, 3.0), 1.0, 1.4, S["roof"], sides=10)
        for z in (0.9, 1.9):
            bx(k, (0, -1.03, z), (0.1, 0.06, 0.45), "t_dark")
        pole(k, (0, 0, 4.35), (0, 0, 4.9), 0.05, S["wood_d"])
        tri2(k, (0.03, 0, 4.85), (0.6, 0, 4.72), (0.03, 0, 4.58), TINT, t=0.04)
        bx(k, (0.5, -1.0, 1.6), (0.12, 0.04, 0.22), "lamp_warm")
        return
    if e == "tudor":
        # an angled bastion: a brick arrowhead with stone quoins, gunports and a sentry box
        verts = [V(-1.15, 0.9, 0), V(1.15, 0.9, 0), V(1.15, -0.2, 0), V(0, -1.2, 0), V(-1.15, -0.2, 0)]
        top = [v + V(0, 0, 2.1) for v in verts]
        n = len(verts)
        faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n, 2 * n))]
        add_faces(k, verts + top, faces, ["t_brick", "t_brick_dark", "t_brick", "t_brick_dark", "t_brick", S["stone_l"]])
        for v in verts:
            cb(k, (v.x * 0.97, v.y * 0.97, 1.05), (0.22, 0.22, 2.1), S["stone_l"], bevel=0.1)
        for x, y in ((-0.6, -0.72), (0.6, -0.72)):
            cyl(k, (x, y, 1.2), (x * 1.06, y - 0.06, 1.2), 0.1, "t_dark", sides=8)
        cb(k, (0, 0.3, 2.25), (2.2, 1.2, 0.3), S["stone_l"], bevel=0.1)
        cb(k, (0, -1.1, 2.6), (0.5, 0.5, 0.7), S["stone_l"], bevel=0.1)
        T.cone(k, (0, -1.1, 2.95), 0.36, 0.45, S["roof"], sides=6)
        bx(k, (0, -1.36, 2.6), (0.12, 0.03, 0.22), "lamp_warm")
        return
    if e == "japan":
        # a yagura: a stone-base, white-walled watch tower with a dark board skirt and two tiled roofs
        cb(k, (0, 0, 0.45), (2.4, 2.4, 0.9), S["stone"], bevel=0.12, taper=(0.82, 0.82))
        cb(k, (0, 0, 1.6), (1.9, 1.9, 1.4), S["stone_l"], bevel=0.03)
        bx(k, (0, -0.96, 1.15), (1.9, 0.04, 0.5), S["wood_d"])
        bx(k, (0, -0.96, 1.7), (0.5, 0.04, 0.25), "lamp_warm")
        T.hip(k, -1.0, 1.0, -1.0, 1.0, 2.3, 0.4, S["roof"], over=0.26, lift=0.12, col2=S["roof_d"])
        cb(k, (0, 0, 2.85), (1.2, 1.2, 0.6), S["stone_l"], bevel=0.03)
        T.hip(k, -0.65, 0.65, -0.65, 0.65, 3.15, 0.6, S["roof"], over=0.22, lift=0.12, col2=S["roof_d"])
        for s in (-1, 1):
            cb(k, (s * 0.35, 0, 3.78), (0.1, 0.2, 0.22), "t_gold", bevel=0.3)
        return
    if e == "napoleon":
        # a battery: an earthen bastion with gabions, a cannon on its carriage, a powder keg and a flagstaff
        cb(k, (0, 0.2, 0.55), (2.5, 2.2, 1.1), "t_grass_dark", bevel=0.25, taper=(0.75, 0.75))
        for x in (-0.75, 0.75):
            k.cyl(V(x, -0.75, 1.0), V(x, -0.75, 1.65), 0.3, 0.3, sides=8, color="prop_dead_wood", bone="root")
            k.cyl(V(x, -0.75, 1.3), V(x, -0.75, 1.36), 0.31, 0.31, sides=8, color=S["wood_d"], bone="root")
        cb(k, (0, 0.1, 1.25), (0.5, 0.9, 0.28), S["wood"], bevel=0.12)
        for s in (-1, 1):
            wheel(k, (s * 0.35, 0.0, 1.35), 0.32, S["wood_d"], S["metal"], axis="x")
        cyl(k, (0, 0.3, 1.45), (0, -0.95, 1.55), 0.12, "t_bronze", r1=0.09, sides=8)
        k.cyl(V(0.7, 0.7, 1.1), V(0.7, 0.7, 1.45), 0.18, 0.18, sides=8, color=S["wood"], bone="root")
        pole(k, (-0.9, 0.8, 1.1), (-0.9, 0.8, 3.8), 0.06, S["wood_d"])
        flag_on(k, (-0.88, 0.8, 3.75), 0.8, 0.55, S)
        return
    if e == "industrial":
        # a concrete pillbox: a squat hexagon with a slit, a sandbag collar, a periscope mast
        cyl(k, (0, 0, 0), (0, 0, 1.4), 1.15, S["stone_l"], r1=1.05, sides=6)
        cyl(k, (0, 0, 1.4), (0, 0, 1.62), 1.12, "t_concrete_dark", sides=6)
        bx(k, (0, -0.98, 0.95), (1.1, 0.12, 0.14), "t_dark")
        sandbags(k, -1.2, 1.2, -1.2, 0, 2, S)
        pole(k, (0.4, 0.3, 1.6), (0.4, 0.3, 2.4), 0.06, S["metal"])
        bx(k, (0.4, 0.22, 2.42), (0.1, 0.12, 0.08), S["metal"])
        lantern(k, (-0.6, -1.05, 1.3), S, 0.8)
        return
    if e in ("artdeco", "coldwar"):
        # a guard tower: a steel or concrete frame, a glazed cabin, a searchlight
        if e == "artdeco":
            cb(k, (0, 0, 0.7), (2.3, 2.3, 1.4), S["stone"], bevel=0.12)
            bx(k, (0, -1.16, 1.0), (1.4, 0.05, 0.14), "t_dark")
            cyl(k, (0, 0, 1.4), (0, 0, 1.75), 0.75, S["stone_d"], sides=8)
            cyl(k, (0, -0.2, 1.95), (0, -1.0, 2.05), 0.07, "t_iron", sides=6)  # a flak gun
            cyl(k, (0, 0, 1.75), (0, 0, 2.1), 0.3, "t_iron", sides=6)
            cyl(k, (0.75, 0.5, 1.4), (0.75, 0.5, 1.8), 0.22, S["metal"], sides=8)
            cyl(k, (0.75, 0.4, 1.95), (0.75, 0.0, 2.05), 0.26, S["metal"], sides=8)
            cyl(k, (0.75, -0.01, 2.05), (0.75, -0.03, 2.05), 0.22, "lamp_white", sides=8)
            return
        for x in (-0.8, 0.8):
            for y in (-0.8, 0.8):
                pole(k, (x * 1.2, y * 1.2, 0), (x, y, 2.6), 0.12, S["metal"])
        for z in (0.8, 1.7):
            for s in (-1, 1):
                pole(k, (-0.9, s * 0.9, z), (0.9, s * 0.9, z + 0.4), 0.05, S["metal"])
        cb(k, (0, 0, 2.7), (2.0, 2.0, 0.15), S["stone_d"], bevel=0.1)
        cb(k, (0, 0, 3.1), (1.7, 1.7, 0.75), S["cloth"], bevel=0.04)
        for s in (-1, 1):
            bx(k, (0, s * 0.86, 3.15), (1.4, 0.04, 0.4), "lamp_white")
        cb(k, (0, 0, 3.55), (2.0, 2.0, 0.14), S["roof"], bevel=0.1)
        cyl(k, (0.7, -0.7, 3.62), (0.7, -0.7, 3.8), 0.08, S["metal"], sides=6)
        cyl(k, (0.7, -0.6, 3.92), (0.7, -1.0, 3.9), 0.2, S["metal"], sides=8)
        cyl(k, (0.7, -1.01, 3.9), (0.7, -1.03, 3.9), 0.17, "lamp_white", sides=8)
        bx(k, (0, -1.0, 2.9), (0.8, 0.03, 0.2), TINT)
        return
    # future: an energy pylon tower: a tapering spire of panels, glowing rings and a beacon
    cb(k, (0, 0, 0.2), (2.0, 2.0, 0.4), S["stone_d"], bevel=0.15)
    cyl(k, (0, 0, 0.4), (0, 0, 3.4), 0.7, S["stone"], r1=0.32, sides=6)
    for z in (1.0, 1.8, 2.6):
        cyl(k, (0, 0, z), (0, 0, z + 0.1), 0.78 - z * 0.13, "glow_cyan", sides=6)
    for i in range(3):
        a = 2 * math.pi * i / 3
        pole(k, (math.cos(a) * 0.95, math.sin(a) * 0.95, 0.35), (math.cos(a) * 0.4, math.sin(a) * 0.4, 2.6), 0.1, S["stone_d"])
    cb(k, (0, 0, 3.55), (0.36, 0.36, 0.36), "glow_cyan", bevel=0.35, rot=(45, 0, 45))
    bx(k, (0, -0.62, 1.4), (0.5, 0.04, 0.6), TINT)


# ------------------------------------------------------------------ fire: the cookfire, the bonfire, braziers, posts
def cook_ring(k, rng, r, n, s, S):
    for i in range(n):
        a = 2 * math.pi * i / n
        cb(k, (math.cos(a) * r, math.sin(a) * r, s * 0.4), (s, s * 0.85, s * 0.8), (S["stone"] if S["era"] not in
           ("future", "coldwar", "artdeco", "industrial") else "t_rock", "t_rock_dark")[i % 2], bevel=0.3,
           rot=(0, 0, math.degrees(a) + rng.uniform(-15, 15)))


@era_props("campfire", group="fire")
def era_campfire(k, rng, S):
    """The cookfire: a stone ring, a pot or a spit over the flames, the era's cooking gear."""
    e = S["era"]
    if e in ("industrial", "artdeco", "coldwar"):
        # an oil-drum fire, a grate and a mess tin, crates to sit on
        k.cyl(V(0, 0, 0), V(0, 0, 0.8), 0.32, 0.32, sides=10, color=("t_rust", "prop_olive_dark", "t_iron")[ERAS.index(e) - 9], bone="root")
        for z in (0.25, 0.55):
            k.cyl(V(0, 0, z), V(0, 0, z + 0.05), 0.335, 0.335, sides=10, color="t_iron", bone="root")
        for i in range(4):
            a = 2 * math.pi * i / 4 + 0.4
            bx(k, (math.cos(a) * 0.22, math.sin(a) * 0.22, 0.45), (0.1, 0.04, 0.1), "glow_orange", rot=(0, 0, math.degrees(a)))
        bx(k, (0, 0, 0.82), (0.7, 0.06, 0.04), "t_iron")
        blaze(k, (0, 0, 0.8), 0.45, rng, n=3)
        cb(k, (0.7, 0.3, 0.2), (0.4, 0.35, 0.4), S["wood"], bevel=0.15)
        cb(k, (-0.65, 0.35, 0.18), (0.35, 0.35, 0.36), S["wood_d"], bevel=0.15)
        return
    if e == "future":
        # a heat lamp: a ring stove glowing orange under a hovering emitter
        cyl(k, (0, 0, 0), (0, 0, 0.25), 0.5, S["stone_d"], sides=8)
        cyl(k, (0, 0, 0.25), (0, 0, 0.3), 0.42, "glow_orange", sides=8)
        blaze(k, (0, 0, 0.28), 0.45, rng, n=3)
        for i in range(3):
            a = 2 * math.pi * i / 3
            pole(k, (math.cos(a) * 0.45, math.sin(a) * 0.45, 0.25), (math.cos(a) * 0.2, math.sin(a) * 0.2, 1.3), 0.05, S["stone"])
        cyl(k, (0, 0, 1.3), (0, 0, 1.4), 0.32, "glow_cyan", sides=6)
        return
    cook_ring(k, rng, 0.45, 8, 0.2, S)
    cb(k, (0, 0, 0.03), (0.55, 0.55, 0.06), "prop_ash", bevel=0.3)
    for a in (20, 110):
        a = math.radians(a)
        d = V(math.cos(a), math.sin(a), 0) * 0.35
        pole(k, -d + V(0, 0, 0.08), d + V(0, 0, 0.12), 0.1, ("prop_bark", "prop_bark_dark")[a > 1])
    blaze(k, (0, 0, 0.1), 0.55, rng)
    if e in ("campfire", "troy", "japan", "egypt"):
        # a spit on forked sticks: a haunch or fish turning on it
        for s in (-1, 1):
            pole(k, (s * 0.6, 0, 0), (s * 0.6, 0, 0.8), 0.06, S["wood_d"])
            pole(k, (s * 0.6, 0, 0.75), (s * 0.7, 0, 0.92), 0.04, S["wood_d"])
        pole(k, (-0.75, 0, 0.8), (0.75, 0, 0.8), 0.04, S["wood_d"])
        cb(k, (0, 0, 0.8), (0.45, 0.24, 0.24), ("t_hide_paint" if e != "japan" else "t_water_light"), bevel=0.4)
    else:
        # a cauldron on a tripod
        for i in range(3):
            a = 2 * math.pi * i / 3
            pole(k, (math.cos(a) * 0.55, math.sin(a) * 0.55, 0), (0, 0, 1.15), 0.05, S["wood_d"] if e != "napoleon" else "t_iron")
        pole(k, (0, 0, 1.15), (0, 0, 0.75), 0.02, "t_iron")
        cyl(k, (0, 0, 0.42), (0, 0, 0.75), 0.24, "t_iron", r1=0.27, sides=8)
        cyl(k, (0, 0, 0.75), (0, 0, 0.78), 0.22, "t_smoke_light", sides=8)
    cb(k, (0.75, 0.45, 0.14), (0.42, 0.3, 0.28), S["wood"], bevel=0.25)


@era_props("fire_big", group="fire")
def era_bonfire(k, rng, S):
    """The camp's bonfire: big flames over stacked logs (or the era's own: a pyre, a beacon, a fuel drum stack)."""
    e = S["era"]
    if e == "future":
        cyl(k, (0, 0, 0), (0, 0, 0.35), 0.9, S["stone_d"], sides=8)
        cyl(k, (0, 0, 0.35), (0, 0, 0.42), 0.8, "glow_cyan", sides=8)
        blaze(k, (0, 0, 0.4), 1.0, rng, n=4)
        for i in range(4):
            a = 2 * math.pi * i / 4
            cb(k, (math.cos(a) * 0.95, math.sin(a) * 0.95, 0.7), (0.2, 0.2, 1.3), S["stone"], bevel=0.2)
            cb(k, (math.cos(a) * 0.95, math.sin(a) * 0.95, 1.4), (0.22, 0.22, 0.1), "glow_cyan", bevel=0.3)
        return
    if e in ("industrial", "artdeco", "coldwar"):
        # a burning wreck pile: drums, a crate, a tyre, flames and oily smoke
        for i, (x, y) in enumerate(((-0.4, 0.1), (0.3, -0.2), (0.1, 0.45))):
            k.cyl(V(x, y, 0), V(x, y, 0.8), 0.3, 0.3, sides=10, color=("t_rust", "prop_olive_dark", "t_iron")[i], bone="root")
        cyl(k, (-0.7, -0.5, 0.0), (-0.7, -0.5, 0.25), 0.4, "t_black", sides=10)
        cb(k, (0.7, 0.4, 0.25), (0.6, 0.5, 0.5), S["wood"], bevel=0.12, rot=(10, 0, 20))
        blaze(k, (0, 0.1, 0.5), 1.0, rng, n=4)
        smoke_puffs(k, (0.2, 0.2, 2.0), 2, 0.4, rng, col="t_smoke_dark")
        return
    cook_ring(k, rng, 0.8, 10, 0.26, S)
    cb(k, (0, 0, 0.04), (0.95, 0.95, 0.08), "prop_ash", bevel=0.3)
    if e in ("campfire", "troy", "rome", "egypt", "qin"):
        # a log pyre: crossed layers of logs
        for layer in range(3):
            for i in range(3):
                o = (i - 1) * 0.36
                z = 0.12 + layer * 0.17
                if layer % 2:
                    pole(k, (o, -0.65, z), (o, 0.65, z), 0.15, ("prop_bark", "prop_bark_dark", "prop_char")[(i + layer) % 3])
                else:
                    pole(k, (-0.65, o, z), (0.65, o, z), 0.15, ("prop_bark", "prop_bark_dark", "prop_char")[(i + layer) % 3])
        blaze(k, (0, 0, 0.45), 1.15, rng, n=5)
    else:
        # a tepee of logs, flames through it
        for i in range(6):
            a = 2 * math.pi * i / 6
            pole(k, (math.cos(a) * 0.65, math.sin(a) * 0.65, 0.05), (math.cos(a) * 0.1, math.sin(a) * 0.1, 1.2), 0.13,
                 ("prop_bark", "prop_bark_dark", "prop_char")[i % 3])
        blaze(k, (0, 0, 0.15), 1.15, rng, n=5)
    if e == "campfire":
        for i in range(4):
            a = 2 * math.pi * i / 4 + 0.6
            cb(k, (math.cos(a) * 1.25, math.sin(a) * 1.25, 0.12), (0.4, 0.22, 0.22), "t_bone", bevel=0.4, rot=(0, 0, math.degrees(a)))


@era_props("brazier", group="fire")
def era_brazier(k, rng, S):
    e = S["era"]
    if e == "future":
        cyl(k, (0, 0, 0), (0, 0, 0.2), 0.35, S["stone_d"], sides=6)
        cyl(k, (0, 0, 0.2), (0, 0, 1.2), 0.12, S["stone"], sides=6)
        cyl(k, (0, 0, 1.2), (0, 0, 1.45), 0.32, S["stone"], r1=0.38, sides=6)
        cyl(k, (0, 0, 1.45), (0, 0, 1.5), 0.34, "glow_cyan", sides=6)
        cb(k, (0, 0, 1.75), (0.3, 0.3, 0.3), "glow_cyan", bevel=0.35, rot=(45, 0, 45))
        return
    if e in ("industrial", "artdeco", "coldwar"):
        # a floodlight on a tripod (or a hurricane lamp on a post in the trenches)
        for i in range(3):
            a = 2 * math.pi * i / 3
            pole(k, (math.cos(a) * 0.45, math.sin(a) * 0.45, 0), (0, 0, 1.4), 0.05, "t_iron")
        if e == "industrial":
            lantern(k, (0, 0, 1.25), S, 1.2)
            return
        cyl(k, (0, 0.1, 1.45), (0, -0.25, 1.6), 0.26, S["metal"], r1=0.3, sides=8)
        cyl(k, (0, -0.26, 1.6), (0, -0.28, 1.61), 0.26, "lamp_white", sides=8)
        return
    if e == "qin" or e == "japan":
        # a stone lantern (toro) with a lit window
        cb(k, (0, 0, 0.12), (0.6, 0.6, 0.24), S["stone"] if e == "japan" else "t_stone", bevel=0.2)
        cyl(k, (0, 0, 0.24), (0, 0, 0.9), 0.12, "t_stone", sides=6)
        cb(k, (0, 0, 1.1), (0.46, 0.46, 0.4), "t_stone_light", bevel=0.1)
        bx(k, (0, -0.2, 1.1), (0.22, 0.1, 0.24), "lamp_warm" if e == "japan" else "lamp_red")
        bx(k, (0.2, 0, 1.1), (0.1, 0.22, 0.24), "lamp_warm" if e == "japan" else "lamp_red")
        T.hip(k, -0.32, 0.32, -0.32, 0.32, 1.3, 0.3, "t_stone", over=0.1, lift=0.08)
        return
    for a in (45, 165, 285):
        a = math.radians(a)
        pole(k, (math.cos(a) * 0.3, math.sin(a) * 0.3, 0), (math.cos(a) * 0.18, math.sin(a) * 0.18, 0.85), 0.07,
             "t_bronze" if e in ("troy", "egypt", "rome") else "prop_hoop")
    bowl = {"troy": "t_bronze", "egypt": "t_bronze", "rome": "t_bronze", "campfire": "t_rock_dark"}.get(e, "prop_rust")
    cb(k, (0, 0, 0.95), (0.62, 0.62, 0.3), bowl, bevel=0.2, taper=(1.2, 1.2), rot=(0, 0, 45))
    blaze(k, (0, 0, 1.08), 0.42, rng)


@era_props("torch_post", group="fire")
def era_torch(k, rng, S):
    e = S["era"]
    if e in ("tudor", "napoleon", "industrial"):
        pole(k, (0, 0, 0), (0, 0, 1.9), 0.1, S["wood_d"])
        pole(k, (0, 0, 1.85), (0.35, 0, 1.85), 0.05, S["wood_d"])
        lantern(k, (0.35, 0, 1.6), S, 1.0)
        cb(k, (0, 0, 0.06), (0.28, 0.28, 0.12), "t_stone", bevel=0.3)
        return
    if e in ("artdeco", "coldwar"):
        pole(k, (0, 0, 0), (0, 0, 2.6), 0.08, S["metal"])
        cyl(k, (0, 0.1, 2.5), (0, -0.25, 2.4), 0.2, S["metal"], sides=8)
        cyl(k, (0, -0.26, 2.4), (0, -0.28, 2.39), 0.18, "lamp_white", sides=8)
        cb(k, (0, 0, 0.1), (0.4, 0.4, 0.2), S["stone"], bevel=0.2)
        return
    if e == "future":
        cb(k, (0, 0, 1.0), (0.14, 0.14, 2.0), S["stone"], bevel=0.2)
        cb(k, (0, 0, 2.05), (0.24, 0.24, 0.24), "glow_cyan", bevel=0.35, rot=(45, 0, 45))
        cb(k, (0, 0, 0.08), (0.36, 0.36, 0.16), S["stone_d"], bevel=0.25)
        return
    if e == "japan":
        pole(k, (0, 0, 0), (0, 0, 1.8), 0.08, S["wood_d"])
        pole(k, (0, 0, 1.7), (0.3, 0, 1.7), 0.05, S["wood_d"])
        cyl(k, (0.3, 0, 1.1), (0.3, 0, 1.55), 0.16, "lamp_warm", sides=8)
        cyl(k, (0.3, 0, 1.55), (0.3, 0, 1.6), 0.12, S["trim"], sides=8)
        cyl(k, (0.3, 0, 1.05), (0.3, 0, 1.1), 0.12, S["trim"], sides=8)
        return
    cb(k, (0, 0, 0.9), (0.12, 0.12, 1.8), S["wood_d"], bevel=0.2)
    cb(k, (0, 0, 1.85), (0.2, 0.2, 0.18), "t_bronze" if e in ("troy", "egypt", "rome", "qin") else "prop_hoop", bevel=0.25)
    cb(k, (0, 0, 0.06), (0.28, 0.28, 0.12), S["stone"], bevel=0.3)
    blaze(k, (0, 0, 1.93), 0.26, rng, n=3)


# ------------------------------------------------------------------ wagons and wrecks
def wagon(k, S, L=2.3, w=1.1, load="sacks", cover=False, wheels=4, chariot=False):
    """A wagon (or a two-wheeled chariot) along Y: a bed, wheels, a shaft, a load or a canvas cover."""
    if chariot:
        cb(k, (0, 0, 0.62), (1.1, 0.8, 0.12), S["wood"], bevel=0.15)
        for s in (-1, 1):
            add_faces(k, [V(s * 0.55, -0.4, 0.68), V(s * 0.55, 0.3, 0.68), V(s * 0.5, -0.2, 1.15)], [[0, 1, 2]], [TINT])
        add_faces(k, [V(-0.55, -0.4, 0.68), V(0.55, -0.4, 0.68), V(0.5, -0.2, 1.15), V(-0.5, -0.2, 1.15)], [[0, 1, 2, 3]], [S["metal"]])
        for s in (-1, 1):
            wheel(k, (s * 0.65, 0.05, 0.5), 0.5, S["wood_d"], S["metal"], spokes=6)
        pole(k, (0, -0.4, 0.6), (0, -2.0, 0.8), 0.07, S["wood_d"])
        pole(k, (-0.6, -1.9, 0.82), (0.6, -1.9, 0.82), 0.06, S["wood_d"])
        return
    cb(k, (0, 0, 0.62), (w, L, 0.14), S["wood"], bevel=0.12)
    for s in (-1, 1):
        bx(k, (s * w / 2, 0, 0.82), (0.06, L, 0.3), S["wood_d"])
    for y in (-L / 2, L / 2):
        bx(k, (0, y, 0.82), (w, 0.06, 0.3), S["wood_d"])
    for y in ((-L * 0.32, L * 0.32) if wheels == 4 else (0.0,)):
        for s in (-1, 1):
            wheel(k, (s * (w / 2 + 0.08), y, 0.4), 0.4, S["wood_d"], S["metal"])
    pole(k, (0, -L / 2, 0.55), (0, -L / 2 - 1.1, 0.45), 0.07, S["wood_d"])
    if cover:
        for i in range(5):
            a0, a1 = math.pi * i / 5, math.pi * (i + 1) / 5
            v = [V(math.cos(a0) * w * 0.55, -L * 0.45, 0.95 + math.sin(a0) * 0.75), V(math.cos(a0) * w * 0.55, L * 0.45, 0.95 + math.sin(a0) * 0.75),
                 V(math.cos(a1) * w * 0.55, L * 0.45, 0.95 + math.sin(a1) * 0.75), V(math.cos(a1) * w * 0.55, -L * 0.45, 0.95 + math.sin(a1) * 0.75)]
            add_faces(k, v, [[0, 1, 2, 3]], [(TINT, TINT_M)[i % 2]])
        return
    if load == "sacks":
        for i, (x, y) in enumerate(((-0.25, -0.6), (0.25, -0.55), (-0.25, 0.55), (0.25, 0.6))):
            sack(k, (x, y, 0.69), 1.1, ("prop_sack", "prop_sack_dark")[i % 2])
        crate(k, (0, 0, 0.69), 0.5, S)
    elif load == "barrels":
        for y in (-0.6, 0.0, 0.6):
            k.cyl(V(-0.45, y, 0.92), V(0.45, y, 0.92), 0.25, 0.25, sides=8, color=S["wood"], bone="root")
    elif load == "amphorae":
        for i, (x, y) in enumerate(((-0.25, -0.7), (0.22, -0.65), (-0.22, -0.2), (0.25, -0.2))):
            amphora(k, (x, y, 0.69), 1.0)
        crate(k, (-0.15, 0.55, 0.69), 0.5, S)
        sack(k, (0.28, 0.6, 0.69), 1.0)
        sack(k, (0.2, 0.95, 0.69), 0.9, "prop_sack_dark")
        pole(k, (-0.55, 0.0, 1.05), (0.55, 0.0, 1.05), 0.03, "prop_rope")


def truck(k, S, body, cab_col, mil=True, half=False):
    """A lorry (or an APC when half=False and mil): a cab, a bonnet, a canvas-covered bed, chunky wheels."""
    cb(k, (0, 0, 0.55), (1.25, 3.2, 0.3), S["wood_d"] if not mil else "t_iron", bevel=0.08)
    cb(k, (0, -1.25, 1.0), (1.2, 0.7, 0.7), cab_col, bevel=0.1)
    bx(k, (0, -1.6, 1.15), (1.0, 0.03, 0.3), "lamp_white" if mil else "t_window")
    cb(k, (0, -1.75, 0.8), (1.0, 0.55, 0.4), cab_col, bevel=0.15)
    for s in (-1, 1):
        cb(k, (s * 0.38, -2.03, 0.8), (0.16, 0.04, 0.14), "lamp_warm", bevel=0.2)
    for i in range(4):
        a0, a1 = math.pi * i / 4, math.pi * (i + 1) / 4
        v = [V(math.cos(a0) * 0.62, -0.75, 1.0 + math.sin(a0) * 0.7), V(math.cos(a0) * 0.62, 1.55, 1.0 + math.sin(a0) * 0.7),
             V(math.cos(a1) * 0.62, 1.55, 1.0 + math.sin(a1) * 0.7), V(math.cos(a1) * 0.62, -0.75, 1.0 + math.sin(a1) * 0.7)]
        add_faces(k, v, [[0, 1, 2, 3]], [(body, TINT_M if not mil else "prop_olive_dark")[i % 2]])
    for s in (-1, 1):
        bx(k, (s * 0.62, 0.4, 0.85), (0.04, 2.3, 0.3), body)
    for y in (-1.4, 0.5, 1.2):
        for s in (-1, 1):
            cyl(k, (s * 0.55, y, 0.38), (s * 0.75, y, 0.38), 0.36, "t_black", sides=8)
            cyl(k, (s * 0.76, y, 0.38), (s * 0.78, y, 0.38), 0.15, S["metal"], sides=6)
    bx(k, (0.0, 1.0, 1.6), (0.5, 0.03, 0.3), TINT)


@era_props("cart")
def era_cart(k, rng, S):
    """The camp's wagon: a travois, a chariot, a supply wagon, a caisson, a lorry, a jeep, an APC, a hover sled."""
    e = S["era"]
    if e == "campfire":
        # a travois: two long poles crossing, a hide bed lashed between, bundles on it
        for s in (-1, 1):
            pole(k, (s * 0.15, -1.4, 1.0), (s * 0.7, 1.3, 0.02), 0.09, S["wood"])
        for y in (-0.2, 0.5):
            pole(k, (-0.6, y, 0.45 - y * 0.25), (0.6, y, 0.45 - y * 0.25), 0.06, S["wood_d"])
        add_faces(k, [V(-0.45, -0.35, 0.55), V(0.45, -0.35, 0.55), V(0.62, 0.95, 0.18), V(-0.62, 0.95, 0.18)], [[0, 1, 2, 3]], [S["cloth"]])
        for i in range(3):
            cb(k, (rng.uniform(-0.2, 0.2), -0.1 + i * 0.35, 0.6 - i * 0.1), (0.36, 0.32, 0.28), (S["cloth_d"], "t_hide_paint", "t_bone")[i], bevel=0.35)
        return
    if e in ("troy", "egypt", "qin"):
        wagon(k, S, chariot=True)
        if e == "qin":
            cyl(k, (0, 0.1, 0.7), (0, 0.1, 1.9), 0.04, S["wood_d"], sides=4)
            cyl(k, (0, 0.1, 1.9), (0, 0.1, 2.05), 0.45, TINT, r1=0.1, sides=8)   # the chariot's parasol
        return
    if e == "rome":
        wagon(k, S, L=2.2, load="amphorae")
        return
    if e in ("camelot", "tudor"):
        wagon(k, S, L=2.3, cover=True)
        return
    if e == "japan":
        wagon(k, S, L=1.8, w=0.9, wheels=2, load="sacks")
        return
    if e == "napoleon":
        # an ammunition caisson: a long box with a sloped lid on two big wheels, the limber pole
        cb(k, (0, 0, 0.95), (0.95, 1.9, 0.6), "t_paint_green", bevel=0.1)
        bx(k, (0, 0, 1.28), (1.0, 1.95, 0.06), "t_paint_green")
        for s in (-1, 1):
            wheel(k, (s * 0.62, 0.2, 0.65), 0.62, S["wood_d"], S["metal"])
        pole(k, (0, -0.95, 0.6), (0, -2.3, 0.65), 0.08, S["wood_d"])
        bx(k, (0, -0.96, 0.95), (0.5, 0.03, 0.3), TINT)
        return
    if e == "industrial":
        truck(k, S, "prop_canvas", "t_paint_green", mil=False)
        return
    if e == "artdeco":
        # a jeep: a low tub, a fold-down windscreen, a spare wheel, a star on the bonnet
        cb(k, (0, 0, 0.62), (1.25, 2.4, 0.5), "prop_olive", bevel=0.1)
        cb(k, (0, -0.85, 0.75), (1.15, 0.7, 0.35), "prop_olive_dark", bevel=0.12)
        bx(k, (0, -0.4, 1.15), (1.1, 0.05, 0.45), "t_window")
        bx(k, (0, -0.85, 0.94), (0.3, 0.3, 0.02), "t_white")
        for y in (-0.8, 0.8):
            for s in (-1, 1):
                cyl(k, (s * 0.55, y, 0.36), (s * 0.72, y, 0.36), 0.34, "t_black", sides=8)
        cyl(k, (0, 1.22, 0.8), (0, 1.35, 0.8), 0.32, "t_black", sides=8)
        for s in (-1, 1):
            cb(k, (s * 0.4, -1.22, 0.8), (0.14, 0.04, 0.14), "lamp_warm", bevel=0.2)
        pole(k, (0.45, 0.9, 0.9), (0.45, 0.9, 2.4), 0.02, "t_iron")
        return
    if e == "coldwar":
        # an APC: a sloped steel hull on eight wheels, a small turret, a searchlight
        cb(k, (0, 0, 0.95), (1.5, 3.4, 0.8), "prop_olive", bevel=0.1, taper=(0.85, 0.9))
        add_faces(k, [V(-0.7, -1.7, 1.3), V(0.7, -1.7, 1.3), V(0.7, -2.0, 0.75), V(-0.7, -2.0, 0.75)], [[0, 1, 2, 3]], ["prop_olive_dark"])
        for y in (-1.2, -0.4, 0.4, 1.2):
            for s in (-1, 1):
                cyl(k, (s * 0.65, y, 0.4), (s * 0.85, y, 0.4), 0.36, "t_black", sides=8)
        cyl(k, (0, 0.2, 1.35), (0, 0.2, 1.65), 0.42, "prop_olive_dark", sides=8)
        pole(k, (0, -0.1, 1.5), (0, -1.1, 1.52), 0.08, "t_iron")
        cyl(k, (0.5, -1.4, 1.4), (0.5, -1.6, 1.45), 0.13, "lamp_white", sides=8)
        bx(k, (0.76, 0.6, 1.0), (0.02, 0.6, 0.35), TINT)
        return
    # future: a hover sled: a sleek body over glowing pads, cargo pods
    cb(k, (0, 0, 0.75), (1.4, 3.0, 0.45), S["stone"], bevel=0.25, taper=(0.9, 0.8))
    cb(k, (0, -0.9, 1.05), (1.0, 0.9, 0.4), S["stone_d"], bevel=0.3)
    bx(k, (0, -1.32, 1.08), (0.8, 0.03, 0.22), "lamp_cyan")
    for y in (-1.0, 1.0):
        for s in (-1, 1):
            cyl(k, (s * 0.5, y, 0.4), (s * 0.5, y, 0.5), 0.28, "glow_cyan", sides=6)
    for y in (0.3, 0.9):
        cb(k, (0, y, 1.15), (0.9, 0.5, 0.4), TINT, bevel=0.2)


@era_props("cart_wreck", group="debris")
def era_wreck(k, rng, S):
    """A wrecked wagon or vehicle: tipped over, a wheel off, the load spilled, charred."""
    e = S["era"]
    if e in ("industrial", "artdeco", "coldwar", "future"):
        # a burnt-out vehicle: a blackened tilted hull, a wheel off, scattered plates
        hull = {"industrial": "t_rust", "artdeco": "prop_char", "coldwar": "prop_olive_dark", "future": S["stone_d"]}[e]
        cb(k, (0, 0, 0.6), (1.4, 3.0, 0.75), hull, bevel=0.1, rot=(0, 12, 6))
        cb(k, (0.1, -1.0, 1.05), (1.1, 0.8, 0.5), "prop_char", bevel=0.12, rot=(0, 12, 6))
        for y in (-1.0, 1.0):
            cyl(k, (-0.6, y, 0.35), (-0.8, y, 0.35), 0.34, "t_black", sides=8)
        cyl(k, (1.2, 0.8, 0.12), (1.2, 0.8, 0.3), 0.34, "t_black", sides=8)
        for i in range(4):
            bx(k, (rng.uniform(-1.4, 1.4), rng.uniform(-1.6, 1.6), 0.03), (rng.uniform(0.3, 0.6), 0.3, 0.05), hull, rot=(0, 0, rng.uniform(0, 90)))
        if e == "future":
            bx(k, (0.3, 0.3, 1.0), (0.1, 0.8, 0.06), "glow_cyan", rot=(0, 12, 6))
        return
    # a broken wagon or chariot, tipped on its side, its load spilled
    # the bed lies tipped on one side: its floor tilted up, a side board under it, the other side broken off
    cb(k, (0, 0, 0.35), (1.0, 2.1, 0.12), S["wood_d"], bevel=0.12, rot=(0, -28, 4))
    bx(k, (-0.45, 0.0, 0.12), (0.3, 2.0, 0.06), "prop_char", rot=(0, 0, 4))
    bx(k, (0.85, 0.3, 0.04), (0.3, 1.4, 0.06), S["wood"], rot=(0, 0, 30))
    wheel(k, (0.3, -0.6, 0.45), 0.42, S["wood_d"], S["metal"])
    cyl(k, (0.9, 0.7, 0.0), (0.9, 0.7, 0.1), 0.42, S["wood_d"], sides=10)
    for i in range(3):
        cb(k, (rng.uniform(-1.0, -0.4), rng.uniform(-0.6, 0.9), 0.14), (0.4, 0.35, 0.28), ("prop_sack", "prop_sack_dark", "t_clay")[i], bevel=0.35)
    pole(k, (0.2, -1.1, 0.05), (0.6, -2.2, 0.0), 0.07, "prop_char")


@era_props("siege", group="debris")
def era_siege(k, rng, S):
    """A broken war machine (the battlefield's big wreck): a ram, an onager, a trebuchet, a cannon, a tank, a mech."""
    e = S["era"]
    if e == "campfire":
        # a mammoth's skeleton: ribs arching out of the ground, a skull with tusks
        for i in range(6):
            y = -1.0 + i * 0.4
            for s in (-1, 1):
                pole(k, (0, y, 1.0), (s * 0.8, y, 0.6), 0.09, "t_bone")
                pole(k, (s * 0.8, y, 0.6), (s * 0.9, y + 0.05, 0.0), 0.08, "t_bone")
        pole(k, (0, -1.3, 1.0), (0, 1.3, 0.85), 0.14, "t_bone")
        cb(k, (0, -1.7, 0.55), (0.8, 0.9, 0.7), "t_bone", bevel=0.3)
        for s in (-1, 1):
            pole(k, (s * 0.25, -2.0, 0.4), (s * 0.7, -2.7, 0.7), 0.12, "t_bone")
            pole(k, (s * 0.7, -2.7, 0.7), (s * 0.5, -3.0, 1.1), 0.1, "t_bone")
        return
    if e in ("troy", "egypt", "qin"):
        # a battering ram's shed, collapsed: a roofed frame tipped askew, the iron-headed ram on the ground
        for x in (-0.6, 0.6):
            for y in (-1.1, 1.1):
                pole(k, (x, y, 0), (x * 0.9, y, 1.3 - (0.5 if x > 0 and y > 0 else 0)), 0.12, S["wood"])
        add_faces(k, [V(-0.9, -1.3, 1.35), V(0.9, -1.3, 1.1), V(0.9, 1.3, 0.65), V(-0.9, 1.3, 1.25)], [[0, 1, 2, 3]], [S["cloth_d"]])
        pole(k, (0.2, -1.8, 0.2), (0.0, 1.6, 0.25), 0.28, S["wood_d"])
        cb(k, (0.22, -1.95, 0.22), (0.4, 0.4, 0.4), S["metal"], bevel=0.25)
        for i in range(5):  # a scaling ladder dropped beside it
            pole(k, (-1.3, -1.0 + i * 0.45, 0.06), (-0.8, -1.0 + i * 0.45, 0.06), 0.05, S["wood_d"])
        for x in (-1.3, -0.8):
            pole(k, (x, -1.2, 0.06), (x, 1.0, 0.06), 0.07, S["wood"])
        return
    if e == "rome":
        # a broken onager: a heavy frame, a snapped arm, the sling, scattered stones
        for s in (-1, 1):
            pole(k, (s * 0.6, -1.2, 0.2), (s * 0.6, 1.2, 0.2), 0.2, S["wood"])
        for y in (-1.0, 0.0, 1.0):
            pole(k, (-0.7, y, 0.3), (0.7, y, 0.3), 0.15, S["wood_d"])
        for s in (-1, 1):
            pole(k, (s * 0.6, 0.0, 0.3), (s * 0.4, 0.4, 1.4), 0.15, S["wood"])
        pole(k, (-0.4, 0.4, 1.4), (0.4, 0.4, 1.4), 0.18, S["wood_d"])
        pole(k, (0.0, -0.4, 0.35), (0.1, -0.3, 1.2), 0.15, S["wood"])
        pole(k, (0.4, 1.4, 0.05), (1.4, 1.8, 0.15), 0.13, "prop_char")
        for i in range(4):
            cb(k, (rng.uniform(-1.4, 1.4), rng.uniform(1.4, 2.0), 0.15), (0.3, 0.3, 0.28), "t_rock", bevel=0.4)
        return
    if e in ("camelot", "japan"):
        # a toppled trebuchet: an A-frame on its side, the long arm snapped, the counterweight box burst
        for s in (-1, 1):
            pole(k, (s * 1.2, -0.5, 0.1), (s * 0.2, -0.5, 2.0), 0.16, S["wood"])
            pole(k, (s * 1.2, 0.5, 0.1), (s * 0.2, 0.5, 2.0), 0.16, S["wood"])
        pole(k, (-1.4, -0.6, 0.15), (1.4, -0.6, 0.15), 0.16, S["wood_d"])
        pole(k, (-1.4, 0.6, 0.15), (1.4, 0.6, 0.15), 0.16, S["wood_d"])
        pole(k, (0.0, -0.6, 2.0), (0.0, 0.6, 2.0), 0.14, S["metal"])
        pole(k, (0, 0, 2.0), (-2.2, 0.4, 0.35), 0.17, S["wood"])
        pole(k, (0, 0, 2.0), (0.9, -0.1, 1.45), 0.17, "prop_char")
        cb(k, (1.4, 0.2, 0.35), (0.9, 0.8, 0.7), S["wood_d"], bevel=0.12, rot=(0, 18, 10))
        for i in range(3):
            cb(k, (rng.uniform(1.0, 2.0), rng.uniform(-0.6, 1.0), 0.12), (0.3, 0.3, 0.24), "t_rock", bevel=0.4)
        return
    if e in ("tudor", "napoleon"):
        # a dismounted cannon: the barrel off its carriage, a broken wheel, a pyramid of balls
        cb(k, (0, 0.3, 0.35), (0.6, 1.6, 0.3), S["wood_d"], bevel=0.12, rot=(0, 12, 0))
        wheel(k, (0.55, 0.0, 0.55), 0.55, S["wood_d"], S["metal"])
        cyl(k, (-0.75, 0.3, 0.05), (-0.75, 0.3, 0.17), 0.55, "prop_char", sides=10)
        cyl(k, (0.2, -1.6, 0.25), (-0.4, 0.6, 0.28), 0.2, "t_bronze" if e == "tudor" else "t_iron", r1=0.16, sides=8)
        for i, (x, y, z) in enumerate(((-1.0, -1.0, 0.12), (-0.78, -1.0, 0.12), (-0.89, -0.8, 0.12), (-0.89, -0.93, 0.3))):
            cb(k, (x, y, z), (0.2, 0.2, 0.2), "t_iron", bevel=0.4)
        return
    if e == "industrial":
        # a knocked-out rhomboid tank: the lozenge hull with tracks round it, a side sponson
        verts = [V(-0.8, -2.0, 0.5), V(-0.8, -1.2, 1.5), V(-0.8, 1.4, 1.5), V(-0.8, 1.8, 0.2), V(-0.8, -1.4, 0.0)]
        verts += [V(0.8, v.y, v.z) for v in verts]
        add_faces(k, verts, [[0, 1, 6, 5], [1, 2, 7, 6], [2, 3, 8, 7], [3, 4, 9, 8], [4, 0, 5, 9], [4, 3, 2, 1, 0], [5, 6, 7, 8, 9]],
                  ["t_rust", "t_iron", "t_rust", "t_iron", "t_rust", "t_iron", "t_iron"])
        cb(k, (1.0, 0.1, 0.8), (0.5, 0.9, 0.55), "t_rust", bevel=0.12)
        cyl(k, (1.25, 0.1, 0.85), (1.6, 0.1, 0.85), 0.06, "t_iron", sides=6)
        cb(k, (-0.4, 0.4, 1.6), (0.5, 0.4, 0.2), "prop_char", bevel=0.2)
        return
    if e in ("artdeco", "coldwar"):
        # a knocked-out tank: hull, tracks, the turret blown askew, the gun drooping
        hull = "prop_olive_dark" if e == "artdeco" else "prop_olive"
        cb(k, (0, 0, 0.6), (1.9, 3.3, 0.7), hull, bevel=0.1, taper=(0.9, 0.85))
        for s in (-1, 1):
            cb(k, (s * 1.0, 0, 0.38), (0.4, 3.4, 0.7), "t_iron", bevel=0.25)
        cb(k, (0.2, 0.2, 1.2), (1.2, 1.4, 0.5), hull, bevel=0.2, rot=(8, 0, 25))
        cyl(k, (0.1, -0.4, 1.25), (-0.5, -2.2, 0.75), 0.09, "t_iron", sides=6)
        cb(k, (0.2, 0.2, 1.5), (0.6, 0.6, 0.1), "prop_char", bevel=0.2, rot=(8, 0, 25))
        bx(k, (1.21, 0.4, 0.7), (0.02, 0.5, 0.4), TINT if e == "coldwar" else "t_white")
        return
    # future: a downed mech walker: a torso pod on its side, a leg bent under, sparking joints
    cb(k, (0, 0, 0.8), (1.6, 1.4, 1.2), S["stone"], bevel=0.3, rot=(70, 0, 20))
    bx(k, (0.0, -0.75, 1.0), (0.8, 0.05, 0.25), "glow_red", rot=(70, 0, 20))
    pole(k, (0.6, 0.4, 0.5), (1.6, 1.2, 1.4), 0.25, S["stone_d"])
    pole(k, (1.6, 1.2, 1.4), (2.0, 2.0, 0.1), 0.22, S["stone"])
    pole(k, (-0.5, 0.6, 0.4), (-1.6, 1.4, 0.15), 0.22, S["stone_d"])
    for p in ((1.6, 1.2, 1.4), (-0.5, 0.6, 0.4)):
        cb(k, p, (0.3, 0.3, 0.3), "glow_cyan", bevel=0.35)
    cyl(k, (-0.6, -0.8, 0.8), (-1.6, -1.6, 0.5), 0.12, S["stone_d"], sides=6)


# ------------------------------------------------------------------ obstacles, racks and stores
@era_props("stakes", group="debris")
def era_stakes(k, rng, S):
    """The era's field obstacle: sharpened stakes, caltrops, chevaux-de-frise, wire, hedgehogs, energy spikes."""
    e = S["era"]
    if e in ("camelot", "tudor", "napoleon"):
        # a cheval-de-frise: a log with crossed spikes through it
        pole(k, (-1.3, 0, 0.45), (1.3, 0, 0.45), 0.24, S["wood"])
        for i in range(6):
            x = -1.1 + i * 0.44
            a = math.radians(45 if i % 2 else -45)
            d = V(0, math.cos(a), math.sin(a)) * 0.85
            pole(k, V(x, 0, 0.45) - d, V(x, 0, 0.45) + d, 0.08, S["wood_d"])
            for p in (V(x, 0, 0.45) - d, V(x, 0, 0.45) + d):
                cb(k, p, (0.09, 0.09, 0.12), S["metal"], bevel=0.3)
        return
    if e in ("qin", "japan"):
        # bamboo or iron caltrops and a sakamogi: a row of sharpened bamboo staves in a frame
        stake_row(k, [-1.0, -0.6, -0.2, 0.2, 0.6, 1.0], 1.2, "t_crop_green" if e == "japan" else S["wood_d"], S["metal"], lean=35,
                  base=S["wood_d"])
        for i in range(6):
            p = V(rng.uniform(-1.2, 1.2), rng.uniform(-1.0, -0.5), 0.05)
            for a in (0, 120, 240):
                bx(k, p, (0.24, 0.035, 0.035), "t_iron", rot=(30, 0, a + rng.uniform(0, 40)))
        return
    if e == "industrial":
        for x in (-1.2, 0.0, 1.2):
            pole(k, (x, 0, 0), (x, 0, 1.0), 0.06, "t_iron")
            pole(k, (x, 0, 0.98), (x - 0.15, 0, 1.06), 0.04, "t_iron")
        for z in (0.3, 0.6, 0.9):
            pole(k, (-1.25, 0, z), (1.25, 0, z + 0.05), 0.02, "t_iron_light")
        wire_coil(k, -1.3, 1.3, -0.25, 0.32, 0.3, n=9)
        return
    if e == "artdeco":
        # a Czech hedgehog: three crossed steel beams
        for a in (0, 60, 120):
            bx(k, (0, 0, 0.55), (1.5, 0.12, 0.12), "t_iron", rot=(35, 0, a))
            bx(k, (0, 0, 0.55), (1.5, 0.06, 0.16), "t_rust", rot=(35, 0, a + 0.5))
        return
    if e == "coldwar":
        # concertina razor wire on angle-iron pickets, a warning plate
        for x in (-1.3, 0.0, 1.3):
            pole(k, (x, 0, 0), (x, 0, 0.9), 0.05, S["metal"])
        wire_coil(k, -1.4, 1.4, 0.0, 0.42, 0.4, n=12, col="t_chrome")
        bx(k, (0.0, -0.05, 0.75), (0.3, 0.02, 0.22), "t_paint_red")
        return
    if e == "future":
        # energy spikes: a row of emitter cones linked by a glowing tripwire
        for x in (-1.1, -0.37, 0.37, 1.1):
            cb(k, (x, 0, 0.1), (0.3, 0.3, 0.2), S["stone_d"], bevel=0.25)
            T.cone(k, (x, 0, 0.2), 0.12, 0.8, S["stone"], sides=4)
            cb(k, (x, 0, 1.02), (0.1, 0.1, 0.1), "glow_red", bevel=0.35)
        bx(k, (0, 0, 0.45), (2.2, 0.02, 0.03), "glow_red")
        return
    # sharpened stakes leaning toward the enemy in a cross-bound row
    stake_row(k, [-1.1, -0.55, 0.0, 0.55, 1.1], 1.5, S["wood"] if e != "campfire" else "t_log", S["wood_d"] if e != "troy" else "t_bronze",
              lean=30, base=S["wood_d"])


@era_props("weapon_rack")
def era_rack(k, rng, S):
    """A rack of the era's arms: spears and hide shields, spears and round bronze shields, halberds, pila and scuta,
    lances, pikes, yari, musket stacks, rifles, jerrycans and ammo, missile tubes, drone docks."""
    e = S["era"]
    if e == "napoleon" or e == "industrial":
        # stacked muskets (or rifles): a tripod of three, a drum beside
        for c in (-0.6, 0.6):
            for i in range(3):
                a = 2 * math.pi * i / 3
                pole(k, (c + math.cos(a) * 0.4, math.sin(a) * 0.4, 0), (c, 0, 1.4), 0.05, S["wood"])
                pole(k, (c + math.cos(a) * 0.12, math.sin(a) * 0.12, 1.05), (c, 0, 1.55), 0.025, "t_steel")
        if e == "napoleon":
            cyl(k, (0, -0.6, 0), (0, -0.6, 0.45), 0.25, TINT, sides=8)
            cyl(k, (0, -0.6, 0.45), (0, -0.6, 0.47), 0.25, "t_cloth_white", sides=8)
        else:
            for x in (-0.25, 0.25):
                cb(k, (x, -0.6, 0.18), (0.4, 0.3, 0.36), "prop_olive", bevel=0.12)
        return
    if e in ("artdeco", "coldwar"):
        # jerrycans and ammo crates on a pallet, a stencilled tarp
        bx(k, (0, 0, 0.06), (1.6, 1.1, 0.12), S["wood"])
        for i in range(4):
            cb(k, (-0.55 + i * 0.36, -0.25, 0.42), (0.3, 0.16, 0.56), ("t_paint_green", "prop_olive_dark")[i % 2], bevel=0.15)
        for i in range(2):
            cb(k, (-0.35 + i * 0.7, 0.3, 0.32), (0.6, 0.45, 0.38), "prop_olive", bevel=0.1)
            bx(k, (-0.35 + i * 0.7, 0.07, 0.32), (0.25, 0.02, 0.1), "t_paint_yel")
        if e == "coldwar":
            for i in range(2):
                cyl(k, (-0.6, 0.35 + i * 0.0, 0.6 + i * 0.32), (0.6, 0.35, 0.6 + i * 0.32), 0.15, "prop_olive_dark", sides=8)
        return
    if e == "future":
        # a drone dock: a frame with two parked quad-drones and charging lights
        cb(k, (0, 0, 0.5), (1.5, 0.6, 1.0), S["stone_d"], bevel=0.12)
        for z in (0.45, 1.0):
            cb(k, (0, -0.1, z + 0.12), (0.5, 0.4, 0.12), S["stone"], bevel=0.3)
            for sx in (-1, 1):
                cyl(k, (sx * 0.38, -0.1, z + 0.14), (sx * 0.38, -0.1, z + 0.17), 0.16, "t_dark", sides=6)
            bx(k, (0.6, -0.31, z), (0.1, 0.02, 0.1), "glow_cyan")
        return
    # a timber rack of polearms and a row of shields
    pole_c = S["wood"] if e not in ("qin",) else S["wood_d"]
    for x in (-0.75, 0.75):
        pole(k, (x, 0, 0), (x, 0, 1.3), 0.08, S["wood_d"])
    pole(k, (-0.8, 0, 1.2), (0.8, 0, 1.2), 0.07, S["wood_d"])
    pole(k, (-0.8, 0, 0.4), (0.8, 0, 0.4), 0.07, S["wood_d"])
    n = 5
    for i in range(n):
        x = -0.6 + i * 0.3
        L = {"campfire": 1.9, "japan": 2.5, "tudor": 2.6, "camelot": 2.4}.get(e, 2.1)
        pole(k, (x, 0.08, 0.02), (x + 0.05, -0.06, L), 0.04, pole_c)
        tip = S["metal"] if e != "campfire" else "t_flint"
        if e == "qin" or e == "tudor":
            bx(k, (x + 0.05, -0.06, L - 0.15), (0.24, 0.03, 0.12), tip)      # a ji or halberd's blade
        cb(k, (x + 0.05, -0.06, L + 0.08), (0.07, 0.05, 0.22), tip, bevel=0.2, taper=(0.15, 0.15))
    # shields in front
    shape = {"troy": "round", "camelot": "heater", "rome": "scutum", "egypt": "tall", "campfire": "hide", "qin": "tall",
             "tudor": "round", "japan": "none"}[e]
    for i, x in enumerate((-0.5, 0.0, 0.5)):
        if shape == "round":
            cyl(k, (x, -0.35, 0.42), (x, -0.42, 0.42), 0.34, S["metal"] if e == "troy" else TINT, sides=10)
            cyl(k, (x, -0.43, 0.42), (x, -0.45, 0.42), 0.09, S["trim"], sides=6)
        elif shape == "scutum":
            cb(k, (x, -0.38, 0.5), (0.42, 0.1, 0.9), TINT, bevel=0.12, rot=(-10, 0, 0))
            bx(k, (x, -0.45, 0.5), (0.12, 0.03, 0.12), S["trim"], rot=(-10, 0, 0))
        elif shape == "heater":
            add_faces(k, [V(x - 0.25, -0.38, 0.8), V(x + 0.25, -0.38, 0.8), V(x + 0.22, -0.38, 0.45), V(x, -0.38, 0.12),
                          V(x - 0.22, -0.38, 0.45)], [[0, 1, 2, 3, 4], [4, 3, 2, 1, 0]], [TINT, TINT_D])
        elif shape == "tall":
            cb(k, (x, -0.38, 0.55), (0.36, 0.08, 1.0), TINT if i % 2 else S["cloth_d"], bevel=0.25, rot=(-10, 0, 0))
        elif shape == "hide":
            cb(k, (x, -0.38, 0.45), (0.45, 0.08, 0.6), (S["cloth"], "t_hide_paint")[i % 2], bevel=0.3, rot=(-10, 0, 0))


@era_props("stores")
def era_stores(k, rng, S):
    """The camp's stores: baskets and hides, amphorae, sacks and casks, crates and barrels, ammunition, fuel, pods."""
    e = S["era"]
    if e == "campfire":
        for i, (x, y) in enumerate(((-0.4, 0), (0.3, -0.2), (0.0, 0.45), (0.6, 0.35))):
            cyl(k, (x, y, 0), (x, y, 0.5), 0.26, ("t_reed", "t_thatch_dark")[i % 2], r1=0.3, sides=7)
        cb(k, (-0.6, -0.5, 0.15), (0.7, 0.5, 0.3), S["cloth"], bevel=0.35)
        for i in range(3):
            pole(k, (-0.9, 0.6 - i * 0.12, 0.08), (0.3, 0.75 - i * 0.12, 0.08), 0.12, S["wood"])
        return
    if e in ("troy", "rome", "egypt"):
        # an amphora rack (a plank frame, a row of jars standing in it), crates with lids, sacks, a jar lying broken
        for x in (-0.85, 0.15):
            for y in (-0.05, 0.45):
                pole(k, (x, y, 0), (x, y, 0.55), 0.05, S["wood_d"])
        for y in (-0.05, 0.45):
            pole(k, (-0.9, y, 0.42), (0.2, y, 0.42), 0.05, S["wood_d"])
        for i in range(4):
            amphora(k, (-0.72 + i * 0.25, 0.2, 0), 1.0, *(("t_clay", "t_clay_dark"), ("t_ochre", "t_clay_dark"))[i % 2])
        crate(k, (0.65, 0.15, 0), 0.55, S)
        crate(k, (0.6, 0.15, 0.55), 0.42, S, rot=15)
        sack(k, (0.55, -0.5, 0), 1.0)
        sack(k, (0.15, -0.55, 0), 0.9, "prop_sack_dark")
        amphora(k, (-0.5, -0.55, 0), 0.9, lie=True)
        return
    if e in ("qin", "japan"):
        # rice bales (tawara) stacked, a sake or water cask
        for i, (x, z) in enumerate(((-0.4, 0.2), (0.4, 0.2), (0.0, 0.55))):
            k.cyl(V(x, -0.45, z), V(x, 0.45, z), 0.22, 0.22, sides=8, color=("t_hay", "t_crop_dark")[i % 2], bone="root")
            for y in (-0.3, 0.3):
                k.cyl(V(x, y, z), V(x, y + 0.04, z), 0.23, 0.23, sides=8, color="prop_rope", bone="root")
        cyl(k, (0.85, -0.3, 0), (0.85, -0.3, 0.5), 0.24, S["wood"] if e == "japan" else "t_clay", sides=8)
        bx(k, (0.85, -0.55, 0.3), (0.2, 0.02, 0.2), TINT)
        return
    if e in ("industrial", "artdeco", "coldwar"):
        for i, (x, y, z) in enumerate(((-0.4, 0, 0.2), (0.25, 0, 0.2), (-0.1, 0.05, 0.6), (0.7, -0.4, 0.2))):
            cb(k, (x, y, z), (0.6, 0.45, 0.4), ("prop_olive", "prop_olive_dark")[i % 2] if e != "industrial" else S["wood"], bevel=0.1)
            bx(k, (x, y - 0.23, z), (0.3, 0.02, 0.08), "t_paint_yel" if e != "industrial" else "t_black")
        for x in (-0.75, -0.95):
            k.cyl(V(x, 0.55, 0), V(x, 0.55, 0.8), 0.27, 0.27, sides=10, color="t_rust" if e == "industrial" else "prop_olive_dark", bone="root")
        return
    if e == "future":
        for i, (x, y, z) in enumerate(((-0.4, 0, 0.25), (0.35, 0, 0.25), (0, 0.1, 0.72))):
            cb(k, (x, y, z), (0.65, 0.5, 0.48), S["stone"], bevel=0.3)
            bx(k, (x, y - 0.26, z), (0.4, 0.02, 0.06), ("glow_cyan", "glow_orange", "glow_cyan")[i])
        cyl(k, (0.8, -0.3, 0), (0.8, -0.3, 0.7), 0.2, S["stone_d"], sides=6)
        cyl(k, (0.8, -0.3, 0.7), (0.8, -0.3, 0.76), 0.16, "glow_cyan", sides=6)
        return
    # camelot, tudor, napoleon: barrels and crates and sacks
    for i, (x, y) in enumerate(((-0.45, 0.1), (0.1, 0.2))):
        k.cyl(V(x, y, 0), V(x, y, 0.75), 0.27, 0.27, sides=10, color=S["wood"], bone="root")
        for z in (0.15, 0.6):
            k.cyl(V(x, y, z), V(x, y, z + 0.05), 0.285, 0.285, sides=10, color="prop_hoop", bone="root")
    crate(k, (0.65, -0.1, 0), 0.55, S)
    crate(k, (0.62, -0.1, 0.55), 0.42, S, rot=20)
    sack(k, (-0.2, -0.5, 0), 1.0)
    sack(k, (0.15, -0.6, 0), 0.85, "prop_sack_dark")
    if e == "napoleon":
        for i, (x, y, z) in enumerate(((0.0, 0.7, 0.1), (0.2, 0.7, 0.1), (0.1, 0.88, 0.1), (0.1, 0.76, 0.27))):
            cb(k, (x, y, z), (0.18, 0.18, 0.18), "t_iron", bevel=0.4)
