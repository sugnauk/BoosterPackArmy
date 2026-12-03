"""Era 11, the Cold War: raw grey concrete panels and brutalist slabs, red stars and banners, radar dishes and
antenna masts, cooling towers, sodium-orange street light, rows of lit windows, olive drab vehicles.
Signatures: homes = a prefab panel block; food = a collective farm with silos and a tractor; workshop = a steel
plant with a cooling tower; market = a modernist shopping centre with a cantilevered roof; barracks = a bunker
with a radar dish and a missile on a launcher; decor = a red-star monument plinth; wonder = the TV tower."""
import math

from town.lib import (V, add_faces, barrel, blk, building, bush, bx, car, cb, cone, crate, cyl, door, dome, flag, on_wall,
                      pad, pole, quad2, sign, smoke, stack, style, tree, wgrid, windows, field, fence)

ERA = "coldwar"
style(ERA, pad="t_concrete", road="concrete")
Z = 0.05
C, C_D, C_L, RED, OLIVE, STEEL = "t_concrete", "t_concrete_dark", "t_concrete_light", "t_paint_red", "t_panel_dark", "t_steel"
SODIUM = "glow_orange"


def star(k, face, plane, a, z, r=0.15, col=RED):
    """A five-pointed red star flat on a wall."""
    pts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((math.cos(ang) * rr, math.sin(ang) * rr))
    vs = []
    for (u, w) in pts + [(0, 0)]:
        if face == "f":
            vs.append(V(a + u, plane - 0.03, z + w))
        else:
            vs.append(V(plane + 0.03, a - u, z + w))
    add_faces(k, vs, [[i, (i + 1) % 10, 10] for i in range(10)], [col] * 10)


def panels(k, face, plane, a0, a1, z0, z1, nx, ny, lit=0.35, rng=None):
    """A panel-block facade: joints and a window per panel, some lit."""
    for j in range(ny):
        for i in range(nx):
            a = a0 + (a1 - a0) * (i + 0.5) / nx
            z = z0 + (z1 - z0) * j / ny
            col = "glow_window" if rng and rng.random() < lit else "t_window"
            on_wall(k, face, a, z + (z1 - z0) / ny * 0.35, (a1 - a0) / nx * 0.45, (z1 - z0) / ny * 0.4, col, plane,
                    depth=0.035)
        on_wall(k, face, (a0 + a1) / 2, z0 + (z1 - z0) * (j + 1) / ny - 0.01, a1 - a0, 0.02, C_D, plane, depth=0.04)


def street_light(k, c, h=0.8):
    c = V(*c)
    pole(k, c, c + V(0, 0, h), 0.025, STEEL)
    pole(k, c + V(0, 0, h), c + V(0.15, 0, h + 0.05), 0.02, STEEL)
    cb(k, c + V(0.18, 0, h + 0.03), (0.1, 0.06, 0.04), SODIUM, bevel=0.3)


def dish(k, c, r=0.4, tilt=35, col="t_white"):
    """A radar dish on a pedestal, tilted toward -Y."""
    c = V(*c)
    cyl(k, c, c + V(0, 0, 0.35), 0.08, STEEL, sides=6)
    n = 10
    t = math.radians(tilt)
    def P(x, y, z):
        return c + V(0, 0, 0.45) + V(x, y * math.cos(t) - z * math.sin(t), y * math.sin(t) + z * math.cos(t))
    rim = [P(math.cos(2 * math.pi * i / n) * r, math.sin(2 * math.pi * i / n) * r, 0.0) for i in range(n)]
    vs = rim + [P(0, 0, -r * 0.35)]
    add_faces(k, vs, [[i, (i + 1) % n, n] for i in range(n)], [col] * n)
    pole(k, P(0, 0, -r * 0.3), P(0, 0, r * 0.5), 0.02, STEEL)


def truck(k, c, rot=0, col=OLIVE, s=1.0):
    car(k, c, col, rot=rot, s=s * 1.25)
    a = math.radians(rot)
    cb(k, V(*c) + V(math.cos(a) * 0.15 * s, math.sin(a) * 0.15 * s, 0.24 * s), (0.3 * s, 0.24 * s, 0.14 * s), "t_cloth_green",
       bevel=0.2, rot=(0, 0, rot))


@building(ERA, "homes")
def homes(k, lvl, rng, L):
    pad(k, L, C_D, col2=C)
    # the panel block: a grey slab with a grid of windows, balconies, a red-star mural on the end wall; it stacks up
    floors = (2, 4, 6)[lvl - 1]
    x0, x1, y0, y1 = -0.75, 0.75, -0.4, 0.55
    h = 0.3 * floors
    blk(k, x0, y0, Z, x1, y1, Z + h, C)
    panels(k, "f", y0, x0, x1, Z, Z + h, 4, floors, rng=rng)
    panels(k, "r", x1, y0, y1, Z, Z + h, 2, floors, rng=rng)
    for f in range(1, floors):
        for i in range(2):
            blk(k, x0 + 0.15 + i * 0.75, y0 - 0.12, Z + f * 0.3, x0 + 0.6 + i * 0.75, y0, Z + f * 0.3 + 0.1, C_L)
    blk(k, x0 - 0.03, y0 - 0.03, Z + h, x1 + 0.03, y1 + 0.03, Z + h + 0.05, C_D)
    door(k, "f", y0, 0.0, 0.2, 0.25, "t_steel", frame=C_D, z=Z)
    bx(k, (0, y0 - 0.12, Z + 0.28), (0.4, 0.24, 0.03), C_D)
    if lvl >= 2:
        star(k, "r", x1, 0.07, Z + h - 0.35, 0.16)
        for i in range(3):
            pole(k, (x0 + 0.2 + i * 0.5, 0.3, Z + h + 0.05), (x0 + 0.2 + i * 0.5, 0.3, Z + h + 0.45), 0.012, STEEL)
            pole(k, (x0 + 0.05 + i * 0.5, 0.3, Z + h + 0.35), (x0 + 0.35 + i * 0.5, 0.3, Z + h + 0.35), 0.01, STEEL)
    if lvl == 3:
        blk(k, -0.2, 0.1, Z + h + 0.05, 0.25, 0.5, Z + h + 0.35, C_D)
        sign(k, "f", y0, 0, Z + h - 0.18, 1.0, 0.14, RED, text_col="t_white")
    street_light(k, (0.85, -0.85, Z))
    tree(k, (-0.85, -0.8, Z), 0.6, rng, kind="dry" if lvl == 1 else "round")


@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, C_D, col2="t_dirt")
    # the kolkhoz: big striped fields, a row of concrete silos, a long cow shed, a tractor
    field(k, -1.85, -0.1, -1.85, 0.3, "t_crop", rows=6, axis="y", z=Z, h=0.1)
    if lvl >= 2:
        field(k, -1.85, -0.1, 0.45, 1.85, "t_crop_green", rows=5, axis="y", z=Z, h=0.1)
    n = (2, 3, 4)[lvl - 1]
    for i in range(n):
        c = (0.3 + i * 0.42, 1.45, Z)
        cyl(k, c, (c[0], c[1], Z + 1.6), 0.2, C_L, sides=10)
        dome(k, (c[0], c[1], Z + 1.6), 0.2, C, sides=10, rings=2)
    blk(k, 0.1, 1.2, Z + 1.3, 0.3 + (n - 1) * 0.42 + 0.2, 1.3, Z + 1.4, STEEL)
    blk(k, 0.2, -1.5, Z, 1.8, 0.6, Z + 0.55, C_L)
    windows(k, "r", 1.8, -1.3, 0.4, Z + 0.3, 5, 0.18, 0.12, "t_window", frame=C_D)
    from town.lib import gable
    gable(k, 0.2, 1.8, -1.5, 0.6, Z + 0.55, 0.3, "t_iron_light", end=C_L, axis="y", over=0.05)
    star(k, "f", -1.5, 1.0, Z + 0.62, 0.12)
    on_wall(k, "f", 0.6, Z, 0.4, 0.4, "t_dark", -1.5)
    # tractor
    p = V(-0.6, -0.3, Z)
    bx(k, p + V(0, 0, 0.2), (0.4, 0.2, 0.18), RED)
    bx(k, p + V(0.1, 0, 0.38), (0.16, 0.18, 0.18), "t_window")
    for s in (-1, 1):
        cyl(k, p + V(0.12, s * 0.12 - 0.03, 0.16), p + V(0.12, s * 0.12 + 0.03, 0.16), 0.16, "t_black", sides=10)
        cyl(k, p + V(-0.15, s * 0.11 - 0.02, 0.09), p + V(-0.15, s * 0.11 + 0.02, 0.09), 0.09, "t_black", sides=8)
    if lvl == 3:
        truck(k, (1.0, 0.9, Z), rot=0)
        flag(k, (-0.1, 0.4, Z), 1.3, RED, w=0.4, fh=0.26, pole_col=STEEL)
    street_light(k, (1.85, -1.85, Z))


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, C_D, col2=C)
    # the steel plant: a huge corrugated shed, a hyperbolic cooling tower with steam, conveyor gantries, slag glow
    x0, x1, y0, y1 = -1.85, 0.4, -0.3, 1.8
    blk(k, x0, y0, Z, x1, y1, Z + 1.0, "t_iron_light")
    for i in range(12):
        on_wall(k, "f", x0 + 0.1 + i * 0.19, Z, 0.04, 1.0, "t_iron", y0, depth=0.04)
    blk(k, x0 + 0.1, y0 + 0.2, Z + 1.0, x1 - 0.1, y1 - 0.2, Z + 1.3, "t_iron")
    ribbon_z = Z + 1.05
    on_wall(k, "f", (x0 + x1) / 2, ribbon_z, 1.8, 0.15, "glow_window", y0 + 0.2, depth=0.04)
    on_wall(k, "f", -1.2, Z, 0.6, 0.6, "t_dark", y0)
    bx(k, (-1.2, y0 - 0.01, Z + 0.15), (0.45, 0.02, 0.25), "glow_orange")
    star(k, "r", x1, 0.75, Z + 0.7, 0.15)
    # cooling tower
    tr = (0.55, 0.65, 0.7)[lvl - 1]
    th = (1.4, 1.8, 2.1)[lvl - 1]
    c = V(1.2, 0.9, Z)
    cyl(k, c, c + V(0, 0, th * 0.6), tr, C_L, r1=tr * 0.72, sides=14)
    cyl(k, c + V(0, 0, th * 0.6), c + V(0, 0, th), tr * 0.72, C_L, r1=tr * 0.8, sides=14)
    smoke(k, c + V(0, 0, th + 0.25), n=4, s=tr * 0.7, col="t_smoke_light", rng=rng, drift=(0.1, 0.05))
    if lvl >= 2:
        stack(k, (0.0, 1.5, Z + 1.0), 0.13, 1.6, col=C_L, band=RED, rng=rng, top=RED)
        pole(k, (0.4, -0.1, Z + 0.9), (1.4, -1.4, Z + 0.2), 0.08, STEEL)
        blk(k, 1.2, -1.7, Z, 1.8, -1.2, Z + 0.25, "t_rock_dark")
    if lvl == 3:
        stack(k, (-0.5, 1.5, Z + 1.0), 0.13, 1.9, col=C_L, band=RED, rng=rng, top=RED)
        truck(k, (-0.8, -1.2, Z), rot=0)
        truck(k, (-0.1, -1.5, Z), rot=0)
    street_light(k, (-1.85, -1.85, Z))


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, C_D, col2=C_L)
    # the shopping centre: a glass box under a thin cantilevered concrete roof on pilotis, a big lettered sign
    x0, x1, y0, y1 = -1.6, 1.2, -0.3, 1.6
    blk(k, x0, y0, Z, x1, y1, Z + 0.6, "t_glass")
    for i in range(10):
        on_wall(k, "f", x0 + 0.1 + i * 0.3, Z, 0.03, 0.6, STEEL, y0, depth=0.04)
    on_wall(k, "f", (x0 + x1) / 2, Z + 0.05, 2.6, 0.45, "glow_window", y0 + 0.02, depth=0.02)
    blk(k, x0 - 0.3, y0 - 0.45, Z + 0.6, x1 + 0.3, y1 + 0.2, Z + 0.72, C_L)
    for x in (x0 - 0.2, (x0 + x1) / 2, x1 + 0.2):
        pole(k, (x, y0 - 0.35, Z), (x, y0 - 0.35, Z + 0.6), 0.04, C)
    sign(k, "f", y0 - 0.45, -0.2, Z + 0.74, 1.8, 0.2, RED, text_col="t_white")
    if lvl >= 2:
        blk(k, x0 + 0.2, y0 + 0.3, Z + 0.72, x1 - 0.3, y1, Z + 1.25, C)
        panels(k, "f", y0 + 0.3, x0 + 0.2, x1 - 0.3, Z + 0.72, Z + 1.25, 6, 1, rng=rng)
        blk(k, x0 + 0.15, y0 + 0.25, Z + 1.25, x1 - 0.25, y1 + 0.05, Z + 1.32, C_D)
    if lvl == 3:
        cyl(k, (1.5, -1.3, Z), (1.5, -1.3, Z + 1.6), 0.1, C, sides=8)
        star(k, "f", -1.32, 1.5, Z + 1.7, 0.2)
        for i in range(3):
            car(k, (-1.3 + i * 0.5, -1.5, Z), ("t_paint_blue", "t_cream", OLIVE)[i], rot=90, s=1.2)
    else:
        for i in range(lvl):
            car(k, (-1.3 + i * 0.5, -1.5, Z), ("t_paint_blue", "t_cream")[i], rot=90, s=1.2)
    street_light(k, (0.6, -1.5, Z))
    street_light(k, (1.8, 0.6, Z))
    tree(k, (1.6, 1.6, Z), 0.8, rng)


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, OLIVE, col2="t_grass_dark")
    # a half-buried concrete bunker, a radar dish, a missile on its launcher, razor-wire fence
    blk(k, -1.5, 0.2, Z, 0.4, 1.6, Z + 0.55, C, taper=(0.9, 0.85))
    blk(k, -1.6, 0.1, Z, 0.5, 1.7, Z + 0.15, "t_grass_dark")
    on_wall(k, "f", -0.6, Z, 0.5, 0.4, "t_dark", 0.3)
    bx(k, (-0.6, 0.27, Z + 0.45), (0.65, 0.04, 0.08), C_D)
    windows(k, "f", 0.3, -1.3, -1.0, Z + 0.3, 1, 0.3, 0.06, "t_dark")
    star(k, "f", 0.29, -0.2, Z + 0.3, 0.11)
    dish(k, (1.1, 1.0, Z), (0.45, 0.55, 0.65)[lvl - 1])
    fence(k, [(-1.9, -1.9), (1.9, -1.9), (1.9, 1.9)], h=0.3, col=STEEL, rails=3)
    truck(k, (-1.2, -1.2, Z), rot=0)
    if lvl >= 2:
        # the missile on a launcher
        p = V(0.6, -0.9, Z)
        bx(k, p + V(0, 0, 0.12), (0.9, 0.3, 0.16), OLIVE)
        for x in (-0.3, 0.0, 0.3):
            for s in (-1, 1):
                cyl(k, p + V(x, s * 0.16 - 0.02, 0.08), p + V(x, s * 0.16 + 0.02, 0.08), 0.08, "t_black", sides=8)
        cyl(k, p + V(-0.4, 0, 0.25), p + V(0.35, 0, 0.75), 0.07, "t_white", sides=8)
        cone(k, p + V(0.35, 0, 0.75), 0.07, 0.01, RED, sides=8)
        cyl(k, p + V(0.35, 0, 0.75), p + V(0.42, 0, 0.8), 0.07, RED, r1=0.0, sides=8)
    if lvl == 3:
        # a lattice watchtower with a searchlight and a red flag
        for (dx, dy) in ((-0.15, -0.15), (0.15, -0.15), (0.15, 0.15), (-0.15, 0.15)):
            pole(k, (-1.5 + dx * 1.6, -0.4 + dy * 1.6, Z), (-1.5 + dx, -0.4 + dy, Z + 1.5), 0.025, STEEL)
        blk(k, -1.75, -0.65, Z + 1.5, -1.25, -0.15, Z + 1.8, OLIVE)
        cone(k, (-1.5, -0.4, Z + 1.8), 0.4, 0.2, OLIVE, sides=4, twist=math.pi / 4)
        cb(k, (-1.5, -0.66, Z + 1.65), (0.1, 0.04, 0.08), "glow_white", bevel=0.3)
        flag(k, (0.3, 1.5, Z + 0.55), 0.9, RED, w=0.38, fh=0.24, pole_col=STEEL)


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, C_D, col2=C)
    # a red-star monument: a stepped plinth and an angular concrete fin carrying the star; flowers and flags grow
    h = (0.8, 1.1, 1.4)[lvl - 1]
    blk(k, -0.45, -0.45, Z, 0.45, 0.45, Z + 0.12, C)
    blk(k, -0.32, -0.32, Z + 0.12, 0.32, 0.32, Z + 0.24, C_L)
    blk(k, -0.1, -0.2, Z + 0.24, 0.1, 0.2, Z + h, C_L, taper=(0.6, 0.7))
    star(k, "f", -0.22, 0, Z + h - 0.05, 0.2)
    star(k, "r", 0.12, 0, Z + h - 0.05, 0.2)
    if lvl >= 2:
        for (x, y) in ((-0.7, -0.6), (0.6, -0.7)):
            bush(k, (x, y, Z), 0.6, "t_leaf_dark", "t_flower_red")
    if lvl == 3:
        for (x, y) in ((-0.7, 0.7), (0.7, 0.7)):
            flag(k, (x, y, Z), 1.2, RED, w=0.3, fh=0.22, pole_col=STEEL)
        cyl(k, (0, -0.6, Z), (0, -0.6, Z + 0.08), 0.12, C_D, sides=8)
        cb(k, (0, -0.6, Z + 0.14), (0.1, 0.1, 0.12), "glow_orange", bevel=0.3)


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    pad(k, L, C_D, col2=C)
    # a massive granite block with a red banner; floodlights at L2+, an eternal flame at L3
    w = (0.34, 0.38, 0.42)[lvl - 1]
    blk(k, -w - 0.18, -w - 0.18, Z, w + 0.18, w + 0.18, Z + 0.12, C)
    blk(k, -w, -w, Z + 0.12, w, w, Z + 0.62, "t_granite")
    on_wall(k, "f", 0, Z + 0.2, w * 1.4, 0.06, RED, -w, depth=0.04)
    star(k, "f", -w, 0, Z + 0.42, 0.11)
    if lvl >= 2:
        for (x, y) in ((-0.8, -0.8), (0.8, -0.8)):
            cb(k, (x, y, Z + 0.1), (0.14, 0.1, 0.12), STEEL, bevel=0.2)
            cb(k, (x, y - 0.06, Z + 0.12), (0.08, 0.02, 0.06), "glow_white", bevel=0.2)
    if lvl == 3:
        cyl(k, (0.75, 0.75, Z), (0.75, 0.75, Z + 0.08), 0.14, C_D, sides=8)
        cb(k, (0.75, 0.75, Z + 0.16), (0.1, 0.1, 0.14), "glow_orange", bevel=0.3)
        flag(k, (-0.75, 0.75, Z), 1.3, RED, w=0.32, fh=0.22, pole_col=STEEL)
    k.meta["statue"] = (0, 0, Z + 0.62)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    """The TV tower: a tapering concrete shaft on splayed legs, a glazed sphere/pod with a revolving restaurant,
    an antenna spire with red lights. L1 the shaft half built with a crane, L2 the pod, L3 the full spire, the
    lit pod, a plaza with flags."""
    pad(k, L, C_D, col2=C)
    cyl(k, (0, 0, Z), (0, 0, Z + 0.03), 2.6, C_L, sides=20)
    for i in range(3):
        a = math.pi / 2 + i * 2 * math.pi / 3
        p0 = V(math.cos(a) * 1.75, math.sin(a) * 1.75, Z)
        # a splayed concrete leg: a thick tapering strut from a footing up to the shaft, with a red band
        cyl(k, p0 + V(0, 0, 0.25), V(math.cos(a) * 0.25, math.sin(a) * 0.25, Z + 2.0), 0.2, C_L, r1=0.13, sides=8)
        mid = p0 * 0.55 + V(math.cos(a) * 0.25, math.sin(a) * 0.25, Z + 2.0) * 0.45
        cyl(k, mid - V(0, 0, 0.05), mid + V(0, 0, 0.05), 0.19, RED, sides=8)
        blk(k, p0.x - 0.32, p0.y - 0.32, Z, p0.x + 0.32, p0.y + 0.32, Z + 0.3, C_D)
    blk(k, -0.6, -0.6, Z, 0.6, 0.6, Z + 0.5, C)
    on_wall(k, "f", 0, Z, 0.6, 0.35, "glow_window", -0.6)
    H = (2.6, 4.2, 4.2)[lvl - 1]
    cyl(k, (0, 0, Z + 0.5), (0, 0, Z + H), 0.38, C_L, r1=0.24, sides=12)
    for z in range(int(H / 0.8)):
        cyl(k, (0, 0, Z + 0.8 + z * 0.8), (0, 0, Z + 0.84 + z * 0.8), 0.37 - z * 0.025, C_D, sides=12)
    if lvl == 1:
        # tower crane on the top
        pole(k, (0.3, 0, Z + H), (0.3, 0, Z + H + 0.8), 0.04, "t_paint_yel")
        pole(k, (-0.6, 0, Z + H + 0.75), (1.1, 0, Z + H + 0.75), 0.04, "t_paint_yel")
        pole(k, (1.0, 0, Z + H + 0.75), (1.0, 0, Z + H + 0.3), 0.01, STEEL)
        cb(k, (-0.5, 0, Z + H + 0.7), (0.15, 0.12, 0.12), C_D, bevel=0.2)
        for i in range(4):
            cb(k, (1.3 + (i % 2) * 0.35, -1.4 - (i // 2) * 0.3, Z + 0.1), (0.3, 0.2, 0.2), C, bevel=0.1)
        truck(k, (-1.4, -1.6, Z))
        return
    # the pod
    pz = Z + H + 0.35
    cyl(k, (0, 0, pz - 0.5), (0, 0, pz - 0.35), 0.25, C_L, r1=0.55, sides=14)
    dome(k, (0, 0, pz - 0.35), 0.75, "t_steel", sides=16, rings=4, squash=0.9, col2="t_iron_light")
    cyl(k, (0, 0, pz - 0.05), (0, 0, pz + 0.12), 0.78, "glow_window" if lvl == 3 else "t_window", sides=16)
    dome(k, (0, 0, pz + 0.12), 0.7, "t_iron_light", sides=16, rings=3, squash=0.7)
    sh = (0.8, 1.8)[lvl - 2]
    cyl(k, (0, 0, pz + 0.55), (0, 0, pz + 0.55 + sh), 0.12, RED, r1=0.04, sides=8)
    for i in range(int(sh / 0.3)):
        cyl(k, (0, 0, pz + 0.65 + i * 0.3), (0, 0, pz + 0.75 + i * 0.3), 0.11 - i * 0.012, "t_white", sides=8)
    cb(k, (0, 0, pz + 0.6 + sh), (0.08, 0.08, 0.08), "glow_red", bevel=0.4)
    for (x, y) in ((-2.2, -2.2), (2.2, -2.2)):
        street_light(k, (x, y, Z), 0.9)
    if lvl == 3:
        for i in range(5):
            flag(k, (-1.6 + i * 0.8, -2.4, Z), 1.1, RED, w=0.3, fh=0.2, pole_col=STEEL)
        for (x, y) in ((-2.3, 1.6), (2.0, 2.0), (2.4, 0.4)):
            tree(k, (x, y, Z), 0.9, rng)
