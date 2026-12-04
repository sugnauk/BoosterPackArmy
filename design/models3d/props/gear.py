"""Dropped arms and armour, true to scale: the swords, spears, shields and helmets that litter a battlefield and fly off
the fallen in a death.

Scale: the game's soldiers stand about 1.0 prop unit tall to the crown (a kit humanoid is ~0.82 model units to the
top of the head, x Units3D.K = 1.22), so a man of 1.8 m makes MU = 0.56 units a metre. Every piece is sized in metres
and multiplied by MU: an arming sword of 1.0 m is 0.56 units, a hoplite's aspis of 0.9 m across 0.5, a helmet 0.17
wide. (The kit's own weapons are in the same proportion: its sword is ~0.45 of a model's height.)

Every era (the 13 of props/eras.py) gets its own set, the plain names taking the medieval one:

- sword_down@<era>   its sidearm lying flat: club, bronze leaf sword, jian, gladius, khopesh, arming sword, katana,
                     sabre, bayonet, energy blade;
- spear_down@<era>   its long arm lying flat: spear, ji, pilum, halberd, yari; from the gunpowder eras its musket or rifle
                     with the bayonet fixed;
- shield_down@<era>  its shield lying face up (hide, aspis, lacquered board, scutum, round-top, heater, targe), face in
                     the army's colour (prop_tint); eras without shields drop their firearm instead;
- helmet@<era>       its helmet, fallen on its rim and tipped (fur cap, crested bronze, galea, great helm, morion, kabuto,
                     shako, Brodie, stahlhelm, M1, visored);
- sword_stuck@<era>, spear_stuck@<era>  the same arms driven into the ground (a rifle stands bayonet down).

The lying pieces are built with their length along +X, centred, from z = 0 up (and kept two-sided: they tumble in the
air in a death, scripts/deck/gear_drops.gd), so the game can spin them about their middle and set them down flat.
"""
import math

from mathutils import Matrix, Vector

import kit
from props import lib
from props.lib import prop
from props.eras import ERAS

MU = 0.56  # prop units a metre (a soldier of 1.8 m is ~1.0 unit tall)
R = "root"
TINT, TINT_M, TINT_D, TINT_X = "prop_tint", "prop_tint_mid", "prop_tint_dark", "prop_tint_deep"

# era -> (sword, spear, shield, helmet): (shape, length m, ...) per piece, colours by name
GEAR = {
    "campfire": dict(sword=("club", 0.7), spear=("spear", 2.0, "t_flint"), shield=("hide", 0.8, 0.55), helmet="hood",
                     metal="t_flint", wood="t_log", wood_d="t_log_dark", grip="t_hide_dark"),
    "troy": dict(sword=("leaf", 0.75), spear=("spear", 2.4, "t_bronze"), shield=("round", 0.9), helmet="crest",
                 metal="t_bronze", trim="t_bronze_dark", wood="prop_plank", wood_d="prop_plank_dark", grip="prop_bark_dark"),
    "qin": dict(sword=("jian", 0.85), spear=("ji", 2.6, "t_bronze"), shield=("rect", 0.9, 0.55), helmet="cap",
                metal="t_bronze", trim="t_qin_black", wood="t_lacquer_dark", wood_d="t_qin_black", grip="t_qin_black",
                cap="t_qin_black"),
    "rome": dict(sword=("gladius", 0.68), spear=("pilum", 2.0, "t_iron_light"), shield=("scutum", 1.05, 0.65),
                 helmet="galea", metal="prop_steel", trim="t_bronze", wood="prop_plank", wood_d="prop_plank_dark",
                 grip="prop_bark_dark"),
    "egypt": dict(sword=("khopesh", 0.6), spear=("spear", 2.0, "t_bronze"), shield=("tall", 1.0, 0.5), helmet="cap",
                  metal="t_bronze", trim="t_gold", wood="prop_plank", wood_d="prop_plank_dark", grip="prop_bark_dark",
                  cap="t_paint_blue"),
    "camelot": dict(sword=("arming", 1.0), spear=("spear", 2.4, "prop_steel"), shield=("heater", 0.75, 0.6),
                    helmet="greathelm", metal="prop_steel", trim="prop_brass", wood="prop_plank", wood_d="prop_plank_dark",
                    grip="prop_bark_dark"),
    "tudor": dict(sword=("arming", 1.05), spear=("halberd", 2.1, "prop_steel"), shield=("targe", 0.55), helmet="morion",
                  metal="prop_steel", trim="prop_brass", wood="prop_plank_dark", wood_d="prop_bark_dark", grip="prop_char"),
    "japan": dict(sword=("katana", 1.0), spear=("yari", 2.6, "prop_steel"), shield=("musket", 1.3, False),
                  helmet="kabuto", metal="prop_steel", trim="t_gold", wood="t_lacquer_dark", wood_d="t_qin_black",
                  grip="t_qin_black"),
    "napoleon": dict(sword=("sabre", 0.95), spear=("musket", 1.5, True), shield=("musket", 1.5, False), helmet="shako",
                     metal="prop_steel", trim="prop_brass", wood="prop_plank", wood_d="prop_plank_dark", grip="prop_char"),
    "industrial": dict(sword=("sabre", 0.95), spear=("rifle", 1.25, True), shield=("rifle", 1.25, False),
                       helmet="brodie", metal="prop_steel_dark", trim="prop_brass", wood="prop_plank", wood_d="prop_plank_dark",
                       grip="prop_char", cap="prop_olive"),
    "artdeco": dict(sword=("bayonet", 0.5), spear=("rifle", 1.1, True), shield=("rifle", 1.1, False), helmet="stahl",
                    metal="prop_steel_dark", trim="prop_steel", wood="prop_plank", wood_d="prop_plank_dark", grip="prop_char",
                    cap="prop_olive_dark"),
    "coldwar": dict(sword=("bayonet", 0.45), spear=("assault", 0.9, True), shield=("assault", 0.9, False), helmet="m1",
                    metal="prop_steel_dark", trim="prop_steel", wood="prop_plank_dark", wood_d="prop_char", grip="prop_char",
                    cap="prop_olive"),
    "future": dict(sword=("energy", 0.95), spear=("plasma", 1.0, False), shield=("plasma", 1.0, False), helmet="visor",
                   metal="prop_scifi", trim="prop_scifi_dark", wood="prop_scifi_dark", wood_d="t_dark", grip="t_dark",
                   cap="prop_scifi"),
}
DEFAULT = "camelot"


# ------------------------------------------------------------------ helpers (lying frame: length +X, width Y, up Z)
def V(*a):
    return Vector(a if len(a) != 1 else a[0])


def rod(k, x0, x1, r, col, z=None, y=0.0, r1=None, sides=6):
    """A round shaft along X, resting on the ground (z = r) unless z is given."""
    z = r if z is None else z
    k.cyl(V(x0, y, z), V(x1, y, z), r, r if r1 is None else r1, sides=sides, color=col, bone=R)


def slab(k, x0, x1, w, t, col, z=0.0, y=0.0, taper=1.0):
    """A flat bar along X (w across in Y, t thick in Z) from z up."""
    k.beam(V(x0, y, z + t / 2), V(x1, y, z + t / 2), w, t, col, R, taper=(taper, 1))


def blade(k, x0, length, w, t, col, z, mid=0.6, y=0.0):
    """A double-edged leaf: from x0 along +X, widest at `mid`."""
    k.leaf(V(x0, y, z), V(1, 0, 0), length, w / 2, t / 2, col, R, mid=mid, side=V(0, 1, 0))


def curve(k, x0, length, w, t, col, z, bend, n=3, tip=0.25):
    """A curved single blade in the ground plane (katana, sabre): n bars bending toward +Y by `bend` at the tip,
    then a leaf point."""
    pts = []
    body = length * (1 - tip)
    for i in range(n + 1):
        u = i / n
        pts.append(V(x0 + body * u, bend * (u * u) * (1 - tip) ** 2, z + t / 2))
    for a, b in zip(pts, pts[1:]):
        k.beam(a, b + (b - a).normalized() * 0.004, w, t, col, R)
    d = (pts[-1] - pts[-2]).normalized()
    k.leaf(pts[-1] - d * 0.004, d, length * tip, w / 2, t / 2, col, R, mid=0.05, side=V(-d.y, d.x, 0))
    return pts


def outline(k, pts, t, col, z=0.0):
    """A flat plate from a 2D outline (x, y) in the ground plane, t thick from z."""
    k.prism([tuple(p) for p in pts], V(1, 0, 0), V(0, 1, 0), V(0, 0, 1), V(0, 0, z + t / 2), t, col, R)


def oval(rx, ry, n=12):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        out.append((math.cos(a) * rx, math.sin(a) * ry))
    return out


def dome(k, c, r, h, col, sides=8, flat=0.32, twist=0.0):
    """A helmet bowl: three facet bands up from a rim of radius r at c, h high, a small flat crown."""
    c = V(c)
    zs = (0.0, h * 0.5, h * 0.85, h)
    rs = (r, r * 0.94, r * 0.7, r * flat)
    for i in range(3):
        k.cyl(c + V(0, 0, zs[i]), c + V(0, 0, zs[i + 1]), rs[i], rs[i + 1], sides=sides, color=col, bone=R, twist=twist)


def place(k, M):
    """Everything built from here on goes through M (on the props' root bone)."""
    k.set_xf([R], M)


def Rx(a):
    return Matrix.Rotation(math.radians(a), 4, "X")


def Ry(a):
    return Matrix.Rotation(math.radians(a), 4, "Y")


def Rz(a):
    return Matrix.Rotation(math.radians(a), 4, "Z")


# ------------------------------------------------------------------ swords (lying, tip +X)
def sword(k, G):
    shape, Lm = G["sword"][:2]
    L = Lm * MU
    metal, trim, grip = G["metal"], G.get("trim", G["metal"]), G["grip"]
    x0 = -L / 2
    t = 0.012
    zc = 0.012  # the blade rests on the guard's edge
    if shape == "club":  # a knobbed wooden club, flints set in its head
        rod(k, x0, x0 + L * 0.35, 0.018, G["wood_d"], z=0.026)
        rod(k, x0 + L * 0.35, L / 2, 0.022, G["wood"], z=0.026, r1=0.034)
        k.ico(V(L / 2 - 0.02, 0, 0.03), (0.04, 0.036, 0.03), G["wood"], R, sub=1)
        for i, a in enumerate((0, 120, 240)):
            p = V(L / 2 - 0.08 + i * 0.02, math.cos(math.radians(a)) * 0.03, 0.03 + math.sin(math.radians(a)) * 0.015)
            k.cyl(p, p + V(0, math.cos(math.radians(a)), 0.4).normalized() * 0.035, 0.012, 0.0, sides=4, color=metal, bone=R)
        return
    if shape == "energy":  # a hilt and a glowing blade
        rod(k, x0, x0 + 0.13, 0.016, G["trim"], z=0.02, sides=8)
        rod(k, x0 + 0.13, x0 + 0.15, 0.024, G["metal"], z=0.02, sides=8)
        slab(k, x0 + 0.15, L / 2 - 0.05, 0.018, 0.012, "glow_cyan", z=0.014)
        blade(k, L / 2 - 0.055, 0.055, 0.018, 0.012, "glow_cyan", 0.02, mid=0.05)
        return
    gl = {"gladius": 0.11, "katana": 0.16, "khopesh": 0.1, "bayonet": 0.075, "jian": 0.1}.get(shape, 0.12)
    xg = x0 + 0.03 + gl  # the guard
    k.ico(V(x0 + 0.016, 0, 0.016), (0.018, 0.018, 0.016), trim, R, sub=1)  # pommel
    rod(k, x0 + 0.025, xg, 0.011, grip, z=0.014, sides=6)
    bl = L / 2 - xg
    if shape == "katana":
        k.cyl(V(xg, 0, 0.02), V(xg + 0.01, 0, 0.02), 0.024, 0.024, sides=8, color=trim, bone=R)  # tsuba
        curve(k, xg + 0.01, bl - 0.01, 0.018, t, metal, zc, bend=0.035, n=3, tip=0.12)
        return
    if shape == "sabre":
        slab(k, xg, xg + 0.012, 0.05, 0.016, trim, z=0.004)
        k.beam(V(xg, -0.025, 0.01), V(x0 + 0.03, -0.022, 0.01), 0.008, 0.008, trim, R)  # the knuckle bow
        curve(k, xg + 0.01, bl - 0.01, 0.02, t, metal, zc, bend=0.05, n=3, tip=0.15)
        return
    if shape == "khopesh":
        slab(k, xg, xg + 0.008, 0.03, 0.014, trim, z=0.006)
        slab(k, xg, xg + bl * 0.45, 0.016, t, metal, z=zc - t / 2)
        hook = [V(xg + bl * 0.45, 0, 0), V(xg + bl * 0.72, 0.03, 0), V(xg + bl * 0.95, 0.02, 0), V(xg + bl, -0.035, 0)]
        for a, b in zip(hook, hook[1:]):
            k.beam(a + V(0, 0, zc), b + V(0, 0, zc), 0.04, t, metal, R)
        return
    gw = {"leaf": 0.07, "jian": 0.06, "gladius": 0.065, "bayonet": 0.035, "arming": 0.12}.get(shape, 0.09)
    slab(k, xg, xg + 0.014, gw, 0.022, trim, z=0.002)  # the cross-guard
    w = {"leaf": 0.034, "jian": 0.022, "gladius": 0.032, "bayonet": 0.018, "arming": 0.028}.get(shape, 0.028)
    if shape == "leaf":
        blade(k, xg + 0.012, bl - 0.012, w, t, metal, zc, mid=0.62)
    elif shape == "gladius":
        slab(k, xg + 0.012, xg + bl * 0.78, w, t, metal, z=zc - t / 2)
        blade(k, xg + bl * 0.78 - 0.004, bl * 0.22, w, t, metal, zc, mid=0.05)
    else:  # straight: arming sword, jian, bayonet
        slab(k, xg + 0.012, xg + bl * 0.86, w, t, metal, z=zc - t / 2, taper=0.85)
        blade(k, xg + bl * 0.86 - 0.004, bl * 0.14, w * 0.85, t, metal, zc, mid=0.05)
        if shape == "arming":
            slab(k, xg + 0.03, xg + bl * 0.7, w * 0.25, t + 0.003, "prop_steel_dark", z=zc - t / 2)  # the fuller


# ------------------------------------------------------------------ firearms (lying on their side, muzzle +X)
def firearm(k, G, shape, Lm, bayonet):
    L = Lm * MU
    x0 = -L / 2
    wood, wood_d, metal = G["wood"], G["wood_d"], G["metal"]
    h = 0.024  # how thick it lies
    if shape == "plasma":
        slab(k, x0, x0 + L * 0.25, 0.05, h, G["trim"], taper=0.7)
        k.chamfer(V(x0 + L * 0.48, 0.0, h / 2 + 0.002), (L * 0.42, 0.075, h + 0.006), G["metal"], R, bevel=0.2)
        slab(k, x0 + L * 0.6, L / 2, 0.03, h * 0.8, G["trim"])
        slab(k, x0 + L * 0.35, x0 + L * 0.62, 0.012, h + 0.01, "glow_cyan", y=0.025)
        slab(k, x0 + L * 0.42, x0 + L * 0.5, 0.05, h * 0.8, G["trim"], y=-0.05)  # the grip
        return
    if shape == "assault":
        slab(k, x0, x0 + L * 0.28, 0.055, h, wood, taper=0.8)                        # stock
        slab(k, x0 + L * 0.26, x0 + L * 0.6, 0.05, h + 0.004, metal)                # receiver
        k.beam(V(x0 + L * 0.5, -0.02, h / 2), V(x0 + L * 0.56, -0.12, h / 2), 0.035, h * 0.9, metal, R)  # magazine
        slab(k, x0 + L * 0.36, x0 + L * 0.42, 0.05, h * 0.8, wood_d, y=-0.04)        # the grip
        slab(k, x0 + L * 0.6, x0 + L * 0.8, 0.04, h, wood)                           # handguard
        rod(k, x0 + L * 0.8, L / 2, 0.008, metal, z=h / 2, y=0.006)
        slab(k, x0 + L * 0.74, x0 + L * 0.77, 0.04, 0.014, metal, y=0.025)           # front sight
    else:  # musket, rifle: a long wooden stock, the barrel along its top edge
        slab(k, x0, x0 + L * 0.27, 0.075, h, wood, taper=0.75)                       # the butt
        slab(k, x0 + L * 0.26, x0 + L * 0.84, 0.036, h * 0.85, wood, y=0.006)        # the forestock
        rod(k, x0 + L * 0.3, L / 2, 0.009, metal, z=h * 0.6, y=0.022, sides=6)       # the barrel
        k.chamfer(V(x0 + L * 0.34, 0.02, h * 0.55), (0.06, 0.03, h), metal, R, bevel=0.2)  # lock or bolt
        for u in (0.55, 0.72):
            slab(k, x0 + L * u, x0 + L * u + 0.012, 0.05, h, G.get("trim", metal), y=0.006)  # bands
        if shape == "rifle":
            rod(k, x0 + L * 0.36, x0 + L * 0.36 + 0.01, 0.006, metal, z=h, y=0.05)   # bolt handle
    if bayonet:
        slab(k, L / 2 - 0.015, L / 2 + 0.01, 0.018, 0.016, metal, y=0.022)
        blade(k, L / 2 + 0.008, 0.4 * MU if shape == "musket" else 0.3 * MU, 0.02, 0.01, "prop_steel", 0.012, mid=0.12,
              y=0.022)


# ------------------------------------------------------------------ spears (lying, head +X)
def spear(k, G):
    shape, Lm = G["spear"][:2]
    if shape in ("musket", "rifle", "assault", "plasma"):
        firearm(k, G, shape, Lm, G["spear"][2])
        return
    head = G["spear"][2]
    L = Lm * MU
    x0 = -L / 2
    r = 0.013
    hl = {"pilum": 0.12, "yari": 0.2, "ji": 0.13, "halberd": 0.12}.get(shape, 0.13)
    rod(k, x0, L / 2 - hl - (0.3 * MU if shape == "pilum" else 0.0), r, G["wood"], sides=6)
    k.cyl(V(x0 - 0.01, 0, r), V(x0 + 0.02, 0, r), r * 1.1, r * 1.1, sides=6, color=G.get("trim", head), bone=R)  # butt
    xs = L / 2 - hl
    if shape == "pilum":  # a long iron shank, a small pyramid point
        rod(k, xs - 0.3 * MU, xs, 0.006, head, z=r, sides=4)
        k.cyl(V(xs, 0, r), V(L / 2, 0, r), 0.016, 0.0, sides=4, color=head, bone=R)
        return
    rod(k, xs - 0.03, xs + 0.01, r * 1.25, head, z=r, sides=6)  # the socket
    if shape == "halberd":
        blade(k, xs, hl, 0.03, 0.01, head, r, mid=0.2)
        outline(k, [(xs - 0.01, 0.0), (xs + 0.07, 0.0), (xs + 0.08, 0.1), (xs - 0.03, 0.09)], 0.008, head, z=r - 0.004)
        outline(k, [(xs + 0.01, 0.0), (xs + 0.05, 0.0), (xs + 0.03, -0.06)], 0.008, head, z=r - 0.004)
        return
    if shape == "ji":  # a spearhead and a dagger-axe blade
        blade(k, xs, hl, 0.035, 0.01, head, r, mid=0.3)
        outline(k, [(xs - 0.01, 0.0), (xs + 0.02, 0.0), (xs + 0.0, 0.11), (xs - 0.04, 0.1)], 0.008, head, z=r - 0.004)
        return
    blade(k, xs, hl, 0.04 if shape != "yari" else 0.022, 0.012, head, r, mid=0.3 if shape != "yari" else 0.15)


# ------------------------------------------------------------------ shields (lying face up)
def shield(k, G):
    shape = G["shield"][0]
    metal, trim = G["metal"], G.get("trim", G["metal"])
    if shape in ("musket", "rifle", "assault", "plasma"):
        firearm(k, G, shape, G["shield"][1], G["shield"][2])
        return
    if shape in ("round", "targe"):
        r = G["shield"][1] / 2 * MU
        k.cyl(V(0, 0, 0), V(0, 0, 0.024), r * 0.9, r, sides=12, color=metal if shape == "round" else trim, bone=R)
        k.cyl(V(0, 0, 0.024), V(0, 0, 0.032), r * 0.88, r * 0.84, sides=12, color=TINT, bone=R)
        if shape == "round":
            for i in range(2):  # a painted device: two bars of the darker shade
                a = math.radians(30 + 120 * i)
                k.beam(V(0, 0, 0.034) - V(math.cos(a), math.sin(a), 0) * r * 0.62,
                       V(0, 0, 0.034) + V(math.cos(a), math.sin(a), 0) * r * 0.62, 0.03, 0.004, TINT_D, R)
        k.cyl(V(0, 0, 0.032), V(0, 0, 0.05), r * 0.22, r * 0.12, sides=8, color=metal, bone=R)  # the boss
        if shape == "targe":
            k.cyl(V(0, 0, 0.05), V(0, 0, 0.08), 0.012, 0.0, sides=5, color=metal, bone=R)
        return
    if shape == "scutum":  # curved: convex side up, its long edges resting on the ground
        Lx, W = G["shield"][1] * MU, G["shield"][2] * MU
        for s in (-1, 0, 1):
            w = W * (0.38 if s == 0 else 0.33)
            y = s * W * 0.34
            z = 0.06 if s == 0 else 0.03
            k.box(V(0, y, z), (Lx, w, 0.022), TINT if s == 0 else TINT_M, R, rot=(-s * 24, 0, 0))
        k.box(V(0, 0, 0.074), (Lx * 0.92, 0.025, 0.008), trim, R)  # the spine
        k.chamfer(V(0, 0, 0.078), (0.09, 0.08, 0.03), metal, R, bevel=0.3)  # the boss
        for s in (-1, 1):
            k.box(V(s * Lx * 0.3, 0, 0.073), (0.08, W * 0.5, 0.006), TINT_D, R)  # the painted wings
        return
    if shape == "heater":
        H, W = G["shield"][1] * MU, G["shield"][2] * MU
        pts = [(-H * 0.45, -W / 2), (-H * 0.45, W / 2), (H * 0.05, W * 0.48), (H * 0.35, W * 0.28), (H * 0.55, 0.0),
               (H * 0.35, -W * 0.28), (H * 0.05, -W * 0.48)]
        outline(k, pts, 0.022, TINT_D)
        outline(k, [(x * 0.9, y * 0.88) for x, y in pts], 0.008, TINT, z=0.022)
        k.box(V(-H * 0.28, 0, 0.032), (H * 0.2, W * 0.86, 0.006), TINT_X, R)  # the chief
        return
    if shape == "tall":  # Egypt's round-topped board: cowhide over wood, a bronze boss
        H, W = G["shield"][1] * MU, G["shield"][2] * MU
        pts = [(-H / 2, -W / 2), (-H / 2, W / 2), (H / 2 - W / 2, W / 2)]
        pts += [(H / 2 - W / 2 + math.sin(a) * W / 2, math.cos(a) * W / 2) for a in
                (math.radians(30), math.radians(60), math.radians(90), math.radians(120), math.radians(150))]
        pts += [(H / 2 - W / 2, -W / 2)]
        outline(k, pts, 0.02, "t_hide_dark")
        outline(k, [(x * 0.9, y * 0.86) for x, y in pts], 0.008, TINT, z=0.02)
        for (x, y) in ((-0.1, 0.05), (0.08, -0.06), (0.2, 0.06)):
            k.box(V(x * H, y * W * 2, 0.029), (0.06, 0.05, 0.004), "t_hide", R, rot=(0, 0, 30))
        k.cyl(V(H * 0.22, 0, 0.028), V(H * 0.22, 0, 0.04), 0.04, 0.025, sides=8, color=metal, bone=R)
        return
    if shape == "rect":  # Qin's lacquered board: a black border, a bronze boss
        H, W = G["shield"][1] * MU, G["shield"][2] * MU
        k.chamfer(V(0, 0, 0.011), (H, W, 0.022), trim, R, bevel=0.3)
        k.box(V(0, 0, 0.026), (H * 0.86, W * 0.8, 0.008), TINT, R)
        k.box(V(0, 0, 0.031), (H * 0.86, 0.02, 0.004), TINT_D, R)
        k.cyl(V(0, 0, 0.03), V(0, 0, 0.045), 0.045, 0.02, sides=8, color=metal, bone=R)
        return
    # hide: a stretched oval of painted hide on a wooden frame
    H, W = G["shield"][1] * MU, G["shield"][2] * MU
    pts = oval(H / 2, W / 2, n=10)
    outline(k, pts, 0.02, "t_hide")
    k.box(V(0, 0, 0.024), (H * 0.8, 0.045, 0.006), TINT, R)
    k.box(V(0, 0, 0.026), (0.03, W * 0.7, 0.006), "t_hide_paint", R)


# ------------------------------------------------------------------ helmets (on their rim, open side down)
def helmet(k, G):
    kind = G["helmet"]
    metal, trim = G["metal"], G.get("trim", G["metal"])
    r = 0.13 * MU * 1.08  # a head is ~0.2 m across: the bowl's rim ~0.14 m out from its middle
    h = 0.17 * MU
    cap = G.get("cap", metal)
    if kind == "hood":  # a fur cap with a hide band
        dome(k, (0, 0, 0.012), r * 0.95, h * 0.9, "t_hide", sides=7, flat=0.45)
        k.cyl(V(0, 0, 0), V(0, 0, 0.022), r * 1.02, r * 1.0, sides=7, color="t_hide_dark", bone=R)
        return
    if kind == "crest":  # bronze, cheek guards, a horsehair crest in the army's colour
        dome(k, (0, 0, 0.0), r, h * 1.15, metal)
        for s in (-1, 1):
            k.box(V(s * r * 0.55, -r * 0.82, h * 0.25), (r * 0.45, 0.012, h * 0.55), metal, R, rot=(0, 0, s * 20))
        k.box(V(0, 0, h * 1.15 + 0.012), (0.014, r * 1.6, 0.03), trim, R)
        k.box(V(0, 0.01, h * 1.15 + 0.045), (0.022, r * 2.1, 0.045), TINT, R, taper=(1, 0.8))
        return
    if kind == "galea":  # iron bowl, a flared neck guard, cheek pieces, a crest
        dome(k, (0, 0, 0.0), r, h, metal)
        k.box(V(0, r * 0.95, h * 0.12), (r * 1.6, r * 0.5, 0.01), metal, R, rot=(-25, 0, 0))
        for s in (-1, 1):
            k.box(V(s * r * 0.8, -r * 0.45, -0.005), (0.012, r * 0.7, h * 0.5), trim, R)
        k.box(V(0, 0, h + 0.012), (0.012, 0.02, 0.025), trim, R)
        k.box(V(0, 0, h + 0.038), (r * 1.7, 0.024, 0.035), TINT, R)
        return
    if kind == "cap":  # a cloth or leather cap, a band round it
        dome(k, (0, 0, 0.0), r * 0.92, h * 0.8, cap, sides=7, flat=0.5)
        k.cyl(V(0, 0, 0), V(0, 0, 0.018), r * 0.96, r * 0.95, sides=7, color=trim, bone=R)
        return
    if kind == "greathelm":  # a flat-topped barrel helm, the eye slit and breaths dark
        k.cyl(V(0, 0, 0), V(0, 0, h * 1.35), r * 0.98, r * 0.92, sides=8, color=metal, bone=R, twist=math.pi / 8)
        k.cyl(V(0, 0, h * 1.35), V(0, 0, h * 1.45), r * 0.92, r * 0.6, sides=8, color="prop_steel_dark", bone=R,
              twist=math.pi / 8)
        k.box(V(0, -r * 0.9, h * 0.95), (r * 1.4, 0.012, 0.012), "prop_char", R)
        k.box(V(0, -r * 0.93, h * 0.7), (0.012, 0.01, h * 0.9), trim, R)
        return
    if kind == "morion":  # a combed bowl on a boat-shaped brim
        k.cyl(V(0, 0, 0.0), V(0, 0, 0.01), r * 1.65, r * 1.4, sides=10, color=metal, bone=R)
        dome(k, (0, 0, 0.01), r * 0.95, h, metal, sides=8, flat=0.25)
        k.box(V(0, 0, h + 0.012), (0.012, r * 1.5, 0.05), metal, R, taper=(1, 0.6))
        k.box(V(0, 0, h + 0.03), (0.016, r * 0.2, 0.012), trim, R)
        return
    if kind == "kabuto":  # a lacquered bowl, the flared neck guard, gilded horns
        k.cyl(V(0, 0, 0.0), V(0, 0, h * 0.35), r * 1.45, r * 1.0, sides=8, color=G["wood_d"], bone=R)
        dome(k, (0, 0, h * 0.3), r * 0.95, h * 0.8, metal, sides=8, flat=0.25)
        for s in (-1, 1):
            k.beam(V(s * 0.01, -r * 0.8, h * 0.55), V(s * r * 0.75, -r * 1.1, h * 1.35), 0.012, 0.006, trim, R)
        return
    if kind == "shako":  # a tall black cylinder, peak, brass plate, a pompom in the army's colour
        k.cyl(V(0, 0, 0), V(0, 0, h * 1.6), r * 0.9, r * 1.02, sides=8, color="prop_char", bone=R)
        k.cyl(V(0, 0, h * 1.6), V(0, 0, h * 1.66), r * 1.02, r * 1.02, sides=8, color="prop_hoop", bone=R)
        k.box(V(0, -r * 1.0, 0.012), (r * 1.3, r * 0.6, 0.008), "prop_char", R, rot=(-12, 0, 0))
        k.box(V(0, -r * 0.95, h * 0.85), (r * 0.7, 0.008, h * 0.6), trim, R)
        k.ico(V(0, -r * 0.6, h * 1.66 + 0.02), 0.022, TINT, R, sub=1)
        return
    if kind == "brodie":  # a shallow bowl on a wide brim
        k.cyl(V(0, 0, 0), V(0, 0, 0.008), r * 1.55, r * 1.5, sides=10, color=cap, bone=R)
        dome(k, (0, 0, 0.006), r * 0.98, h * 0.7, cap, sides=8, flat=0.4)
        return
    if kind == "stahl":  # the coal-scuttle: a deep bowl flaring out at the sides and back
        k.cyl(V(0, 0, 0), V(0, 0, h * 0.35), r * 1.22, r * 1.0, sides=8, color=cap, bone=R)
        dome(k, (0, 0, h * 0.33), r * 1.0, h * 0.85, cap, sides=8, flat=0.35)
        k.box(V(0, -r * 0.95, h * 0.36), (r * 1.3, 0.01, 0.014), "prop_olive_dark", R)
        return
    if kind == "m1":  # a round pot with a short rim and a chin strap
        dome(k, (0, 0, 0.006), r * 1.02, h * 1.05, cap, sides=9, flat=0.3)
        k.cyl(V(0, 0, 0), V(0, 0, 0.01), r * 1.12, r * 1.08, sides=9, color="prop_olive_dark", bone=R)
        k.beam(V(-r * 0.9, 0.0, 0.004), V(r * 0.9, -r * 0.5, 0.004), 0.01, 0.006, "prop_sandbag_dark", R)
        return
    # visor: a smooth shell with a glowing visor
    dome(k, (0, 0, 0.0), r * 1.02, h * 1.15, cap, sides=8, flat=0.3)
    k.box(V(0, -r * 0.86, h * 0.55), (r * 1.3, 0.016, h * 0.35), "glow_cyan", R, rot=(-8, 0, 0))
    k.box(V(0, 0, h * 1.12), (0.02, r * 1.4, 0.016), G["trim"], R)


# ------------------------------------------------------------------ registering every era's set
def _len(G, piece):
    v = G[piece]
    return v[1] * MU


def _lying(fn, era):
    def b(k, rng):
        fn(k, GEAR[era])
        place(k, Matrix.Identity(4))
    return b


def _helmet(era):
    def b(k, rng):
        G = GEAR[era]
        r = 0.13 * MU * 1.08
        tip = 16 if G["helmet"] not in ("greathelm", "shako") else 74  # tall helms lie on their side
        place(k, Matrix.Translation(V(0, 0, r * 0.3 if tip < 30 else r * 0.98)) @ Rx(tip) @ Rz(25))
        helmet(k, G)
        place(k, Matrix.Identity(4))
    return b


def _stuck(fn, era, piece):
    def b(k, rng):
        G = GEAR[era]
        L = _len(G, piece)
        gun = G[piece][0] in ("musket", "rifle", "assault", "plasma")
        if piece == "sword":
            lean, sink = 9, 0.2 * L
        elif gun:
            lean, sink = 6, 0.08 * L
        else:
            lean, sink = 28, 0.12 * L
        # the tip (+X) down into the ground: Ry(90) turns +X to -Z; then a lean, then up so the rest stands clear
        top = L / 2 * math.cos(math.radians(lean))
        place(k, Matrix.Translation(V(0, 0, top - sink)) @ Rx(lean) @ Ry(90))
        fn(k, G)
        place(k, Matrix.Identity(4))
    return b


def _shield_lying(era):
    def b(k, rng):
        place(k, Matrix.Identity(4))
        shield(k, GEAR[era])
    return b


def register():
    for i, era in enumerate(ERAS + [None]):
        sfx = f"@{era}" if era else ""
        e = era or DEFAULT
        seed = 7100 + i * 13
        prop("sword_down" + sfx, "debris", shadow=False, seed=seed)(_lying(sword, e))
        prop("spear_down" + sfx, "debris", shadow=False, seed=seed + 1)(_lying(spear, e))
        prop("shield_down" + sfx, "debris", shadow=False, seed=seed + 2)(_shield_lying(e))
        prop("helmet" + sfx, "debris", shadow=False, seed=seed + 3)(_helmet(e))
        prop("sword_stuck" + sfx, "debris", seed=seed + 4)(_stuck(sword, e, "sword"))
        prop("spear_stuck" + sfx, "debris", seed=seed + 5)(_stuck(spear, e, "spear"))
        for n in ("sword_down", "spear_down", "shield_down", "helmet"):
            lib.PROPS[n + sfx]["two_sided"] = True  # (they tumble in the air: keep their undersides)


register()
