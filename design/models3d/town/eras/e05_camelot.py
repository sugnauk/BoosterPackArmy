"""Era 5, Camelot: grey ashlar and flint, blue slate, conical turrets, gothic pointed windows, whitewash and thatch
for the cottages, heraldic banners in red, blue and gold.
Signatures: homes = a thatched cottage; food = a watermill (and a windmill at L3); workshop = a blacksmith's forge;
market = a market cross and gothic hall; barracks = a tiltyard with striped pavilions; decor = a well;
wonder = the castle."""
import math

from town.lib import (V, add_faces, banner, blk, brazier, building, bush, bx, cart, cb, cone, crate, cyl, door, fence,
                      field, flag, gable, grow, hip, on_wall, pad, pole, pot, quad2, sack, smoke, stall, style, tree,
                      windows, barrel, crenels, logs)

ERA = "camelot"
style(ERA, pad="t_grass", road="cobble")
Z = 0.05
STONE, STONE_D, SLATE, WHITE, THATCH = "t_stone", "t_stone_dark", "t_slate", "t_plaster", "t_thatch"
RED, BLUE, GOLD = "t_cloth_red", "t_cloth_blue", "t_gold"


def thatch_roof(k, x0, x1, y0, y1, z, h, axis="x"):
    """A thick, rounded thatch: a gable with a fat overhang and a ridge roll."""
    gable(k, x0, x1, y0, y1, z, h, THATCH, end=WHITE, axis=axis, over=0.14, thick=0.12, col_under="t_thatch_dark")
    if axis == "x":
        cyl(k, (x0 - 0.12, (y0 + y1) / 2, z + h + 0.01), (x1 + 0.12, (y0 + y1) / 2, z + h + 0.01), 0.07, "t_thatch_dark", sides=6)
    else:
        cyl(k, ((x0 + x1) / 2, y0 - 0.12, z + h + 0.01), ((x0 + x1) / 2, y1 + 0.12, z + h + 0.01), 0.07, "t_thatch_dark", sides=6)


def gothic_win(k, face, plane, a, z, w, h, col="t_window", frame=STONE_D):
    on_wall(k, face, a, z - 0.02, w + 0.05, h + 0.06, frame, plane, depth=0.02)
    on_wall(k, face, a, z, w, h * 0.75, col, plane, depth=0.035)
    if face == "f":
        tri2_ = (V(a - w / 2, plane - 0.02, z + h * 0.75), V(a + w / 2, plane - 0.02, z + h * 0.75), V(a, plane - 0.02, z + h))
    else:
        tri2_ = (V(plane + 0.02, a - w / 2, z + h * 0.75), V(plane + 0.02, a + w / 2, z + h * 0.75), V(plane + 0.02, a, z + h))
    from town.lib import tri2
    tri2(k, *tri2_, col, t=0.03)


def turret(k, c, r, h, roof_h=None, col=STONE, roof=SLATE, flag_col=None, sides=8):
    """A round tower with a tall conical slate roof."""
    c = V(*c)
    cyl(k, c, c + V(0, 0, h), r, col, sides=sides)
    cyl(k, c + V(0, 0, h - 0.08), c + V(0, 0, h), r + 0.04, STONE_D, sides=sides)
    cone(k, c + V(0, 0, h), r + 0.08, roof_h or r * 2.6, roof, sides=sides)
    for z in (0.45, 0.75):
        on_wall(k, "f", c.x, c.z + h * z, 0.06, 0.13, "t_dark", c.y - r * 0.95)
    if flag_col:
        flag(k, c + V(0, 0, h + (roof_h or r * 2.6) - 0.05), 0.4, flag_col, w=0.28, fh=0.18, pole_col="t_iron", swallow=True)


def keep(k, x0, y0, x1, y1, z, h, col=STONE):
    blk(k, x0, y0, z, x1, y1, z + h, col)
    blk(k, x0 - 0.03, y0 - 0.03, z + h, x1 + 0.03, y1 + 0.03, z + h + 0.06, STONE_D)
    for (a0, b0, a1, b1) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x0, y1, x1, y1), (x0, y0, x0, y1)):
        crenels(k, a0, b0, a1, b1, z + h + 0.06, col, w=0.13, h=0.13, thick=0.13)
    return z + h + 0.06


def heraldic_banner(k, face, plane, a, z, w=0.2, h=0.5, col=RED, charge=GOLD):
    banner(k, face, plane, a, z, w, h, col)
    on_wall(k, face, a, z - h * 0.6, w * 0.4, h * 0.3, charge, plane, depth=0.03, out=0.015)


# ====================================================================== buildings
@building(ERA, "homes")
def homes(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    if lvl == 1:
        blk(k, -0.6, -0.25, Z, 0.5, 0.55, Z + 0.55, WHITE)
        for x in (-0.6, 0.5):
            bx(k, (x, -0.25, Z + 0.27), (0.06, 0.06, 0.55), "t_log_dark")
        thatch_roof(k, -0.6, 0.5, -0.25, 0.55, Z + 0.55, 0.55)
        door(k, "f", -0.25, -0.3, 0.2, 0.36, "t_plank_dark", frame="t_log_dark", z=Z)
        windows(k, "f", -0.25, 0.05, 0.35, Z + 0.25, 1, 0.12, 0.12, "t_window", frame="t_log_dark")
        blk(k, 0.25, 0.2, Z + 0.4, 0.42, 0.4, Z + 1.3, STONE)
        smoke(k, (0.34, 0.3, Z + 1.42), n=2, s=0.1, rng=rng)
        fence(k, [(-0.9, -0.55), (0.9, -0.55)], h=0.2, col="t_log")
        bush(k, (0.65, -0.75, Z), 0.9, "t_leaf", "t_flower_red")
    elif lvl == 2:
        blk(k, -0.8, -0.2, Z, 0.55, 0.6, Z + 0.6, WHITE)
        blk(k, 0.15, -0.75, Z, 0.75, 0.1, Z + 0.5, STONE)
        thatch_roof(k, -0.8, 0.55, -0.2, 0.6, Z + 0.6, 0.6)
        gable(k, 0.15, 0.75, -0.75, 0.1, Z + 0.5, 0.35, SLATE, end=STONE, axis="y", over=0.06)
        door(k, "f", -0.25, -0.4, 0.2, 0.38, "t_plank_dark", frame="t_log_dark", z=Z)
        windows(k, "f", -0.25, -0.75, -0.45, Z + 0.25, 1, 0.12, 0.12, "t_window", frame="t_log_dark")
        gothic_win(k, "r", 0.75, -0.35, Z + 0.15, 0.1, 0.25)
        blk(k, -0.7, 0.3, Z + 0.4, -0.5, 0.5, Z + 1.35, STONE)
        smoke(k, (-0.6, 0.4, Z + 1.47), n=2, s=0.1, rng=rng)
        blk(k, -0.95, -0.95, Z, 0.0, -0.85, Z + 0.25, STONE_D, bevel=0.2)
        bush(k, (-0.6, -0.65, Z), 0.9, "t_leaf", "t_flower_red")
    else:
        blk(k, -0.85, -0.1, Z, 0.6, 0.75, Z + 1.0, STONE)
        blk(k, -0.85, -0.1, Z + 1.0, 0.6, 0.75, Z + 1.05, STONE_D)
        thatch_roof(k, -0.85, 0.6, -0.1, 0.75, Z + 1.05, 0.65)
        blk(k, 0.15, -0.8, Z, 0.8, 0.0, Z + 0.6, WHITE)
        thatch_roof(k, 0.15, 0.8, -0.8, 0.0, Z + 0.6, 0.45, axis="y")
        door(k, "f", -0.1, -0.4, 0.22, 0.42, "t_plank_dark", frame=STONE_D, z=Z)
        for x in (-0.65, -0.25):
            gothic_win(k, "f", -0.1, x, Z + 0.55, 0.12, 0.3)
        gothic_win(k, "r", 0.6, 0.35, Z + 0.55, 0.12, 0.3)
        turret(k, (-0.7, -0.35, Z), 0.18, 1.4, flag_col=RED)
        blk(k, 0.3, 0.3, Z + 0.9, 0.5, 0.5, Z + 1.85, STONE)
        smoke(k, (0.4, 0.4, Z + 1.95), n=2, s=0.1, rng=rng)
        bush(k, (-0.4, -0.75, Z), 0.9, "t_leaf", "t_flower_red")


def waterwheel(k, c, r=0.45, axis="x"):
    c = V(*c)
    d = V(0.07, 0, 0) if axis == "x" else V(0, 0.07, 0)
    cyl(k, c - d, c + d, r, "t_plank", sides=12)
    cyl(k, c - d * 1.3, c + d * 1.3, r * 0.25, "t_plank_dark", sides=8)
    for i in range(10):
        a = 2 * math.pi * i / 10
        off = V(0, math.cos(a) * r, math.sin(a) * r) if axis == "x" else V(math.cos(a) * r, 0, math.sin(a) * r)
        bx(k, c + off, (0.18, 0.06, 0.06) if axis == "x" else (0.06, 0.18, 0.06), "t_plank_dark",
           rot=(math.degrees(a), 0, 0) if axis == "x" else (0, -math.degrees(a), 0))


def windmill(k, c, h=1.6):
    c = V(*c)
    cyl(k, c, c + V(0, 0, h), 0.38, WHITE, r1=0.28, sides=8)
    cone(k, c + V(0, 0, h), 0.34, 0.4, THATCH, sides=8)
    on_wall(k, "f", c.x, c.z, 0.18, 0.32, "t_plank_dark", c.y - 0.36)
    hub = c + V(-0.05, -0.36, h - 0.1)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        tip = hub + V(math.cos(a) * 0.95, 0, math.sin(a) * 0.95)
        pole(k, hub, tip, 0.04, "t_log_dark")
        side = V(-math.sin(a), 0, math.cos(a)) * 0.14
        quad2(k, hub + (tip - hub) * 0.3, tip, tip + side, hub + (tip - hub) * 0.3 + side, "t_cloth_white", t=0.02)


@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    # the mill stream along the right, the mill house straddling it
    blk(k, 0.9, -1.95, Z - 0.01, 1.6, 1.95, Z + 0.02, "t_water")
    for x in (0.85, 1.65):
        blk(k, x - 0.06, -1.95, Z, x + 0.06, 1.95, Z + 0.08, STONE_D)
    blk(k, 0.0, 0.2, Z, 1.0, 1.5, Z + 0.95, STONE)
    gable(k, 0.0, 1.0, 0.2, 1.5, Z + 0.95, 0.5, SLATE, end=STONE, axis="y", over=0.08)
    waterwheel(k, (1.25, 0.8, Z + 0.4), 0.5)
    door(k, "f", 0.2, 0.5, 0.24, 0.42, "t_plank_dark", frame=STONE_D, z=Z)
    windows(k, "f", 0.2, 0.2, 0.8, Z + 0.6, 1, 0.12, 0.14, "t_window", frame=STONE_D)
    field(k, -1.85, -0.2, -1.85, -0.3, "t_crop", rows=4, axis="x", z=Z, h=0.14)
    for i in range(2 + lvl):
        sack(k, (-0.05 + (i % 3) * 0.2, -0.1 - (i // 3) * 0.2, Z), "t_cloth_white")
    if lvl >= 2:
        field(k, -1.85, -0.2, 0.0, 1.85, "t_crop_green", rows=3, axis="x", z=Z, h=0.12)
        cart(k, (0.3, -0.8, Z), rot=20, load=["t_cloth_white", "t_cloth_white"])
    else:
        tree(k, (-1.0, 1.0, Z), 1.4, rng)
    if lvl == 3:
        windmill(k, (-1.1, 1.0, Z), 1.7)
        flag(k, (0.05, 1.45, Z + 1.45), 0.6, RED, w=0.3, fh=0.2, pole_col="t_iron", swallow=True)


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_cobble")
    # the smithy: stone walls, a slate roof, a wide open front glowing with the forge, a great chimney
    x0, x1, y0, y1 = -1.6, 0.6, 0.2, 1.7
    blk(k, x0, y0, Z, x1, y1, Z + 0.9, STONE)
    on_wall(k, "f", -0.5, Z, 1.0, 0.65, "t_dark", y0, depth=0.04)
    bx(k, (-0.7, y0 + 0.05, Z + 0.25), (0.35, 0.06, 0.16), "glow_orange")
    gable(k, x0, x1, y0, y1, Z + 0.9, 0.55, SLATE, end=STONE, axis="x", over=0.1)
    blk(k, -1.45, 1.1, Z + 0.9, -1.0, 1.55, Z + 1.95 + 0.15 * lvl, STONE_D)
    smoke(k, (-1.22, 1.32, Z + 2.1 + 0.15 * lvl), n=3, s=0.15, rng=rng)
    # anvil, quench barrel, horseshoes, a grindstone
    cb(k, (-0.1, -0.45, Z + 0.15), (0.28, 0.18, 0.3), "t_log_dark", bevel=0.1)
    bx(k, (-0.1, -0.45, Z + 0.33), (0.36, 0.14, 0.08), "t_iron")
    barrel(k, (0.35, -0.3, Z), "t_plank", "t_iron")
    cyl(k, (0.4, -1.1, Z + 0.25), (0.5, -1.1, Z + 0.25), 0.22, STONE_D, sides=10)
    for s_ in (-1, 1):
        pole(k, (0.45, -1.1 + s_ * 0.12, Z), (0.45, -1.1 + s_ * 0.12, Z + 0.3), 0.04, "t_log_dark")
    logs(k, (1.3, 1.3, Z), n=5, L=0.6, axis="y")
    # the shoeing frame by the gate, a hay cart and a coal heap
    for x in (0.95, 1.55):
        for y in (-1.0, -0.6):
            pole(k, (x, y, Z), (x, y, Z + 0.55), 0.04, "t_log_dark")
    for y in (-1.0, -0.6):
        pole(k, (0.95, y, Z + 0.5), (1.55, y, Z + 0.5), 0.035, "t_log_dark")
    cart(k, (1.15, -1.5, Z), rot=0, load=["t_hay", "t_hay"])
    cb(k, (-1.2, -1.2, Z + 0.1), (0.5, 0.4, 0.2), "t_black", bevel=0.45)
    cb(k, (-1.15, -1.15, Z + 0.22), (0.3, 0.25, 0.12), "t_iron", bevel=0.45)
    heraldic_banner(k, "f", y0, 0.35, Z + 0.85, 0.18, 0.4, BLUE)
    if lvl >= 2:
        # the armoury rack of shields and swords
        pole(k, (-1.5, -0.4, Z + 0.55), (-0.7, -0.4, Z + 0.55), 0.05, "t_log_dark")
        for i in range(3):
            x = -1.4 + i * 0.3
            cb(k, (x, -0.43, Z + 0.35), (0.2, 0.04, 0.28), (RED, BLUE, RED)[i], bevel=0.2)
            bx(k, (x, -0.455, Z + 0.37), (0.05, 0.01, 0.16), GOLD)
        for x in (-1.5, -0.7):
            pole(k, (x, -0.4, Z), (x, -0.4, Z + 0.6), 0.04, "t_log_dark")
    if lvl == 3:
        # a timber upper floor jettied over the front and a hanging sign
        blk(k, -1.6, 0.05, Z + 0.9, 0.6, 1.0, Z + 1.45, WHITE)
        for x in (-1.5, -1.0, -0.5, 0.0, 0.5):
            bx(k, (x, 0.04, Z + 1.17), (0.06, 0.02, 0.55), "t_log_dark")
        bx(k, (-0.5, 0.04, Z + 1.17), (2.2, 0.02, 0.05), "t_log_dark")
        gable(k, -1.6, 0.6, 0.05, 1.0, Z + 1.45, 0.4, SLATE, end=WHITE, axis="x", over=0.08)
        pole(k, (0.65, 0.1, Z + 0.8), (0.95, 0.1, Z + 0.8), 0.03, "t_iron")
        bx(k, (0.88, 0.1, Z + 0.62), (0.16, 0.03, 0.3), BLUE)
        heraldic_banner(k, "r", 0.6, 0.9, Z + 0.85, 0.2, 0.5)


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_cobble")
    # the market cross on its steps
    for i in range(3):
        s = 0.55 - i * 0.13
        blk(k, -0.2 - s, -0.4 - s, Z + i * 0.1, -0.2 + s, -0.4 + s, Z + (i + 1) * 0.1, STONE_D if i % 2 else STONE)
    blk(k, -0.28, -0.48, Z + 0.3, -0.12, -0.32, Z + 1.4, STONE)
    blk(k, -0.42, -0.48, Z + 1.1, 0.02, -0.32, Z + 1.24, STONE)
    stall(k, (-1.2, 0.6, Z), 0.8, 0.5, [RED, "t_cloth_white"], goods=("t_crop", "t_flower_red", "t_cloth_blue"),
          post="t_log_dark", top=0.7)
    stall(k, (0.9, -1.1, Z), 0.8, 0.5, [BLUE, "t_cloth_white"], goods=("t_crop", "t_clay"), post="t_log_dark", top=0.7)
    barrel(k, (1.5, -0.4, Z))
    barrel(k, (1.65, -0.15, Z))
    if lvl == 1:
        tree(k, (1.2, 1.1, Z), 1.4, rng)
        cart(k, (-1.2, -1.3, Z), rot=0, load=["t_crop", "t_hide"])
    if lvl >= 2:
        # the gothic market hall: arcaded ground floor, timber upper storey, steep slate roof
        x0, x1, y0, y1 = 0.2, 1.85, 0.4, 1.85
        for x in (0.3, 0.85, 1.4, 1.75):
            blk(k, x - 0.07, y0, Z, x + 0.07, y0 + 0.14, Z + 0.65, STONE)
        blk(k, x0, y0 + 0.3, Z, x1, y1, Z + 0.65, STONE_D)
        blk(k, x0 - 0.02, y0 - 0.02, Z + 0.65, x1 + 0.02, y1 + 0.02, Z + 1.15, WHITE)
        for x in (0.3, 0.65, 1.0, 1.35, 1.7):
            bx(k, (x, y0 - 0.03, Z + 0.9), (0.06, 0.02, 0.5), "t_log_dark")
        gable(k, x0, x1, y0, y1, Z + 1.15, 0.65, SLATE, end=WHITE, axis="x", over=0.08)
        heraldic_banner(k, "f", y0 - 0.03, 0.8, Z + 1.1, 0.2, 0.42, BLUE)
    if lvl == 3:
        # the guild hall's spire and a third stall
        turret(k, (-1.4, 1.4, Z), 0.3, 1.8, roof_h=1.0, flag_col=RED)
        stall(k, (-1.3, -0.6, Z), 0.8, 0.5, ["t_cloth_yel", RED], goods=("t_grape", "t_crop"), post="t_log_dark", top=0.7)


def pavilion(k, c, r, h, col=RED):
    """A striped round tournament pavilion with a pennant."""
    c = V(*c)
    n = 10
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        cc = col if i % 2 == 0 else "t_cloth_white"
        add_faces(k, [c + V(math.cos(a0) * r, math.sin(a0) * r, 0), c + V(math.cos(a1) * r, math.sin(a1) * r, 0),
                      c + V(math.cos(a1) * r, math.sin(a1) * r, h), c + V(math.cos(a0) * r, math.sin(a0) * r, h)],
                  [[0, 1, 2, 3]], [cc])
        add_faces(k, [c + V(math.cos(a0) * (r + 0.06), math.sin(a0) * (r + 0.06), h - 0.05),
                      c + V(math.cos(a1) * (r + 0.06), math.sin(a1) * (r + 0.06), h - 0.05), c + V(0, 0, h + r * 0.9)],
                  [[0, 1, 2]], [cc])
    on_wall(k, "f", c.x, c.z, r * 0.6, h * 0.8, "t_dark", c.y - r * 0.97)
    flag(k, c + V(0, 0, h + r * 0.9), 0.35, col, w=0.25, fh=0.12, pole_col="t_log_dark", swallow=True)


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    # the lists: the tilt barrier down the middle, a fence round the yard
    blk(k, -1.6, -0.06, Z, 1.2, 0.06, Z + 0.32, "t_plank")
    for i in range(7):
        bx(k, (-1.5 + i * 0.44, -0.07, Z + 0.2), (0.2, 0.02, 0.1), (RED, "t_cloth_white")[i % 2])
    fence(k, [(-1.85, -1.85), (1.85, -1.85), (1.85, 1.85), (-1.85, 1.85), (-1.85, -1.85)], h=0.22, col="t_plank")
    pavilion(k, (-1.2, 1.15, Z), 0.42, 0.55, RED)
    pavilion(k, (1.2, -1.2, Z), 0.38, 0.5, BLUE)
    # quintain target
    pole(k, (0.6, -0.9, Z), (0.6, -0.9, Z + 0.75), 0.05, "t_log_dark")
    pole(k, (0.35, -0.9, Z + 0.68), (0.85, -0.9, Z + 0.68), 0.04, "t_log_dark")
    cb(k, (0.35, -0.92, Z + 0.62), (0.16, 0.04, 0.2), RED, bevel=0.2)
    if lvl >= 2:
        # the stand for the court, with a canopy
        blk(k, 0.0, 1.1, Z, 1.6, 1.8, Z + 0.45, "t_plank_dark")
        blk(k, 0.0, 1.45, Z + 0.45, 1.6, 1.8, Z + 0.65, "t_plank_dark")
        for x in (0.05, 0.8, 1.55):
            pole(k, (x, 1.15, Z + 0.45), (x, 1.15, Z + 1.15), 0.04, "t_log_dark")
        for i in range(4):
            quad2(k, (i * 0.4, 1.1, Z + 1.15), ((i + 1) * 0.4, 1.1, Z + 1.15), ((i + 1) * 0.4, 1.8, Z + 1.3),
                  (i * 0.4, 1.8, Z + 1.3), (BLUE, GOLD)[i % 2], t=0.03)
        pavilion(k, (-1.3, -1.1, Z), 0.36, 0.5, GOLD)
    if lvl == 3:
        # a gatehouse tower over the lists' entrance
        keep(k, -1.95, -0.45, -1.35, 0.45, Z, 1.6)
        for y in (-0.25, 0.25):
            turret(k, (-1.4, y * 2.2, Z), 0.16, 1.9, flag_col=RED)
        heraldic_banner(k, "r", -1.35, 0.0, Z + 1.5, 0.22, 0.6, RED)


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    # the well: a round stone curb, a winch, a little slate roof
    cyl(k, (0, 0, Z), (0, 0, Z + 0.35), 0.38, STONE, sides=10)
    cyl(k, (0, 0, Z + 0.35), (0, 0, Z + 0.36), 0.3, "t_water_deep", sides=10)
    for s in (-1, 1):
        pole(k, (s * 0.32, 0, Z + 0.3), (s * 0.32, 0, Z + 0.9 + 0.1 * lvl), 0.05, "t_log_dark")
    pole(k, (-0.36, 0, Z + 0.7), (0.36, 0, Z + 0.7), 0.04, "t_log")
    cb(k, (0.05, -0.05, Z + 0.5), (0.1, 0.1, 0.1), "t_plank", bevel=0.2)
    gable(k, -0.45, 0.45, -0.3, 0.3, Z + 0.88 + 0.1 * lvl, 0.3, SLATE if lvl > 1 else THATCH, axis="x", over=0.06)
    if lvl >= 2:
        for (x, y) in ((-0.65, -0.6), (0.65, -0.55), (0.65, 0.6)):
            bush(k, (x, y, Z), 0.8, "t_leaf", ("t_flower_red", "t_flower_yel", "t_white")[int(x > 0) + int(y > 0)])
        pot(k, (-0.55, 0.0, Z), "t_clay")
    if lvl == 3:
        # a stone cross and a bench
        blk(k, -0.7, 0.5, Z, -0.5, 0.7, Z + 0.15, STONE_D)
        blk(k, -0.64, 0.56, Z + 0.15, -0.56, 0.64, Z + 1.05, STONE)
        blk(k, -0.78, 0.56, Z + 0.8, -0.42, 0.64, Z + 0.88, STONE)
        flag(k, (0.7, 0.7, Z), 1.3, BLUE, w=0.28, fh=0.2, swallow=True, pole_col="t_iron")


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_cobble")
    # a tomb chest of grey stone with shields along its side
    w = (0.42, 0.48, 0.52)[lvl - 1]
    if lvl >= 2:
        blk(k, -w - 0.2, -w - 0.2, Z, w + 0.2, w + 0.2, Z + 0.12, STONE_D)
    z0 = Z + (0.12 if lvl >= 2 else 0)
    blk(k, -w, -w, z0, w, w, z0 + 0.45, STONE)
    blk(k, -w - 0.04, -w - 0.04, z0 + 0.45, w + 0.04, w + 0.04, z0 + 0.52, STONE_D)
    for i, c in enumerate((RED, BLUE)):
        cb(k, (-0.15 + i * 0.3, -w - 0.02, z0 + 0.25), (0.14, 0.03, 0.18), c, bevel=0.2)
        cb(k, (w + 0.02, -0.15 + i * 0.3, z0 + 0.25), (0.03, 0.14, 0.18), (BLUE, RED)[i], bevel=0.2)
    top = z0 + 0.52
    if lvl == 3:
        for (x, y) in ((-0.7, -0.7), (0.7, -0.7), (0.7, 0.7)):
            blk(k, x - 0.07, y - 0.07, Z + 0.12, x + 0.07, y + 0.07, Z + 0.95, STONE)
            cone(k, (x, y, Z + 0.95), 0.08, 0.3, STONE_D, sides=4, twist=math.pi / 4)
        brazier(k, (-0.7, 0.65, Z + 0.12), 0.4, col="t_iron")
    k.meta["statue"] = (0, 0, top)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    """Camelot: a square keep (L1), curtain walls with round towers and a gatehouse (L2), the tall conical towers,
    the moat and the banners (L3)."""
    pad(k, L, "t_grass_dark", col2="t_grass")
    if lvl == 3:
        blk(k, -2.95, -2.95, Z - 0.01, 2.95, 2.95, Z + 0.015, "t_water")
        blk(k, -2.5, -2.5, Z, 2.5, 2.5, Z + 0.04, "t_grass")
        blk(k, -0.3, -2.95, Z, 0.3, -2.4, Z + 0.1, "t_plank")
    kh = (2.0, 2.3, 2.7)[lvl - 1]
    top = keep(k, -0.75, -0.2, 0.75, 1.3, Z, kh)
    for x in (-0.4, 0.4):
        gothic_win(k, "f", -0.2, x, Z + kh * 0.55, 0.14, 0.35)
    gothic_win(k, "r", 0.75, 0.55, Z + kh * 0.55, 0.14, 0.35)
    door(k, "f", -0.2, 0.0, 0.3, 0.5, "t_plank_dark", frame=STONE_D, z=Z)
    heraldic_banner(k, "f", -0.2, 0.0, Z + kh - 0.1, 0.3, 0.7, RED)
    turret(k, (0.75, -0.2, Z), 0.22, kh + 0.5, flag_col=GOLD if lvl == 3 else None)
    if lvl >= 2:
        a = 2.3
        wh = 1.1
        for (x0, y0, x1, y1) in ((-a, -a, -a + 0.3, a), (-a, a - 0.3, a, a), (a - 0.3, -a, a, a), (-a, -a, -0.5, -a + 0.3),
                                 (0.5, -a, a, -a + 0.3)):
            keep(k, x0, y0, x1, y1, Z, wh)
        for (x, y) in ((-a, -a), (a, -a), (a, a), (-a, a)):
            turret(k, (x, y, Z), 0.38, wh + 0.6 + (0.5 if lvl == 3 else 0), roof_h=0.9 if lvl == 3 else 0.6,
                   flag_col=(RED if lvl == 3 else None))
        # the gatehouse
        for x in (-0.5, 0.5):
            turret(k, (x, -a, Z), 0.3, wh + 0.75, roof_h=0.7)
        blk(k, -0.45, -a - 0.1, Z + 0.7, 0.45, -a + 0.3, Z + wh + 0.4, STONE)
        on_wall(k, "f", 0, Z, 0.5, 0.75, "t_dark", -a - 0.05)
        on_wall(k, "f", 0, Z + 0.55, 0.5, 0.18, "t_iron", -a - 0.07)
        heraldic_banner(k, "f", -a - 0.1, 0.0, Z + wh + 0.3, 0.26, 0.45, BLUE)
    if lvl == 3:
        turret(k, (-0.75, 1.3, Z), 0.26, kh + 0.9, roof_h=1.1, flag_col=RED)
        turret(k, (0.75, 1.3, Z), 0.2, kh + 0.7, roof_h=0.8, flag_col=BLUE)
        cyl(k, (-1.2, 1.5, Z), (-1.2, 1.5, Z + 1.6), 0.45, STONE, sides=10)
        cone(k, (-1.2, 1.5, Z + 1.6), 0.5, 1.2, SLATE, sides=10)
        pavilion(k, (1.4, -1.4, Z), 0.32, 0.45, RED)
