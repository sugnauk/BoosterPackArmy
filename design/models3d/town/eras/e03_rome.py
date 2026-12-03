"""Era 3, Imperial Rome: white marble and travertine, terracotta tile gables, ochre and red plaster insulae, round
arches, Corinthian colonnades, gilded eagles and red vexilla.
Signatures: homes = an insula with tabernae; food = a villa farm with vines; workshop = a fabrica with a treadwheel
crane; market = a macellum round a tholos; barracks = a castra with gate towers; decor = an aqueduct arch;
wonder = the Colosseum."""
import math

from town.lib import (V, amphora, awning, banner, blk, brazier, building, bush, bx, cart, cb, colonnade, column, cone,
                      crate, cyl, door, dome, field, flag, gable, grow, on_wall, pad, pole, pot, quad2, sack, smoke,
                      stack, stall, style, tree, wgrid, windows)

ERA = "rome"
style(ERA, pad="t_stone_light", road="paved")
Z = 0.05
MARBLE, MARBLE_D, TILE, OCHRE = "t_marble", "t_marble_dark", "t_terracotta", "t_plaster_warm"


def arches(k, face, plane, a0, a1, z, n, w, h, col="t_dark", trim=MARBLE_D):
    """A row of round-headed openings: a dark rectangle with a half-round top and a keystone-coloured surround."""
    for i in range(n):
        a = a0 + (a1 - a0) * (i + 0.5) / n
        on_wall(k, face, a, z, w + 0.06, h + 0.05, trim, plane, depth=0.02)
        on_wall(k, face, a, z, w, h - w / 2, col, plane, depth=0.04)
        if face == "f":
            cyl(k, (a, plane - 0.03, z + h - w / 2), (a, plane + 0.01, z + h - w / 2), w / 2, col, sides=8)
        else:
            cyl(k, (plane + 0.03, a, z + h - w / 2), (plane - 0.01, a, z + h - w / 2), w / 2, col, sides=8)


def insula(k, x0, y0, x1, y1, z, floors, wall=OCHRE, roof=True, shops=True):
    fh = 0.42
    h = fh * floors
    blk(k, x0, y0, z, x1, y1, z + 0.48 if shops else z + 0.02, MARBLE_D)
    blk(k, x0 + 0.02, y0 + 0.02, z, x1 - 0.02, y1 - 0.02, z + h + 0.1, wall)
    for f in range(1, floors + 1):
        blk(k, x0 - 0.01, y0 - 0.01, z + 0.1 + f * fh - 0.04, x1 + 0.01, y1 + 0.01, z + 0.1 + f * fh, MARBLE_D)
    if shops:
        arches(k, "f", y0 + 0.02, x0, x1, z, max(1, int((x1 - x0) / 0.4)), 0.22, 0.38)
        z0 = z + 0.58
        rows = floors - 1
    else:
        z0 = z + 0.2
        rows = floors
    if rows > 0:
        wgrid(k, "f", y0 + 0.02, x0, x1, z0, z + h, max(1, int((x1 - x0) / 0.3)), rows, 0.1, 0.16, "t_window", frame="t_shingle")
        wgrid(k, "r", x1 - 0.02, y0, y1, z0, z + h, max(1, int((y1 - y0) / 0.3)), rows, 0.1, 0.16, "t_window", frame="t_shingle")
    if roof:
        gable(k, x0, x1, y0, y1, z + h + 0.1, 0.32, TILE, end=wall, axis="x" if x1 - x0 >= y1 - y0 else "y", over=0.08)
    return z + h + 0.1


def eagle_standard(k, base, h=1.3, cloth="t_cloth_red"):
    base = V(*base)
    pole(k, base, base + V(0, 0, h), 0.04, "t_log_dark")
    cb(k, base + V(0, 0, h + 0.06), (0.18, 0.06, 0.08), "t_gold", bevel=0.3)
    cb(k, base + V(0, 0, h + 0.12), (0.06, 0.06, 0.1), "t_gold", bevel=0.3)
    pole(k, base + V(-0.15, 0, h - 0.1), base + V(0.15, 0, h - 0.1), 0.025, "t_gold")
    quad2(k, base + V(-0.14, -0.02, h - 0.12), base + V(0.14, -0.02, h - 0.12), base + V(0.14, -0.02, h - 0.42),
          base + V(-0.14, -0.02, h - 0.42), cloth, t=0.025)
    bx(k, base + V(0, -0.04, h - 0.27), (0.12, 0.01, 0.12), "t_gold")


def temple_front(k, x0, x1, y, z, h, n, depth=0.5, col=MARBLE):
    """A pedimented portico: steps, a colonnade and a gable whose triangular end faces -Y."""
    blk(k, x0 - 0.1, y - 0.25, Z, x1 + 0.1, y + depth, z, MARBLE_D, bevel=0.05)
    colonnade(k, x0 + 0.08, x1 - 0.08, y - 0.12, z, h, n, 0.06, col, cap=MARBLE_D)
    blk(k, x0 - 0.04, y - 0.22, z + h, x1 + 0.04, y + depth, z + h + 0.12, col)
    gable(k, x0 - 0.04, x1 + 0.04, y - 0.22, y + depth, z + h + 0.12, 0.3, TILE, end=col, axis="y", over=0.06)


# ====================================================================== buildings
@building(ERA, "homes")
def homes(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_stone_light")
    if lvl == 1:
        top = insula(k, -0.7, -0.35, 0.55, 0.7, Z, 2)
        awning(k, -0.7, 0.55, -0.35, Z + 0.55, 0.22, ["t_cloth_red", "t_cloth_white"], n=4)
        amphora(k, (0.7, -0.6, Z))
        tree(k, (-0.7, -0.75, Z), 0.9, rng, "cypress")
    elif lvl == 2:
        top = insula(k, -0.8, -0.45, 0.6, 0.8, Z, 3)
        awning(k, -0.8, 0.6, -0.45, Z + 0.55, 0.22, ["t_cloth_red", "t_cloth_white"], n=4)
        # a timber balcony along the second floor
        blk(k, -0.8, -0.6, Z + 0.95, 0.6, -0.45, Z + 0.99, "t_plank_dark")
        for x in (-0.75, -0.1, 0.55):
            pole(k, (x, -0.58, Z + 0.99), (x, -0.58, Z + 1.18), 0.025, "t_plank_dark")
        pole(k, (-0.78, -0.58, Z + 1.16), (0.58, -0.58, Z + 1.16), 0.025, "t_plank_dark")
        for x in (-0.5, 0.2):
            pot(k, (x, -0.53, Z + 0.99), "t_clay", h=0.14)
        amphora(k, (0.75, -0.7, Z))
    else:
        top = insula(k, -0.85, -0.2, 0.75, 0.85, Z, 4)
        top2 = insula(k, 0.05, -0.85, 0.75, -0.15, Z, 3, wall="t_terracotta", roof=False)
        awning(k, -0.85, 0.05, -0.2, Z + 0.55, 0.22, ["t_cloth_red", "t_cloth_white"], n=3)
        # a roof garden with a pergola and a stone pine
        blk(k, 0.05, -0.85, top2, 0.75, -0.15, top2 + 0.05, "t_stone_light")
        for x in (0.12, 0.68):
            for y in (-0.78, -0.25):
                pole(k, (x, y, top2), (x, y, top2 + 0.32), 0.03, "t_plank_dark")
        blk(k, 0.08, -0.82, top2 + 0.32, 0.72, -0.2, top2 + 0.36, "t_vine")
        banner(k, "f", -0.2, -0.4, top - 0.15, 0.18, 0.45, "t_cloth_red", trim="t_gold")
        tree(k, (-0.65, -0.65, Z), 0.9, rng, "cypress")


def vines(k, x0, x1, y0, y1, rows):
    for i in range(rows):
        y = y0 + (y1 - y0) * (i + 0.5) / rows
        n = int((x1 - x0) / 0.3) + 1
        for j in range(n):
            x = x0 + (x1 - x0) * j / (n - 1)
            pole(k, (x, y, Z), (x, y, Z + 0.32), 0.03, "t_plank_dark")
        blk(k, x0, y - 0.07, Z + 0.14, x1, y + 0.07, Z + 0.34, "t_vine", bevel=0.3)
        for j in range(n - 1):
            cb(k, (x0 + 0.15 + j * (x1 - x0) / (n - 1), y - 0.08, Z + 0.2), (0.06, 0.04, 0.08), "t_grape", bevel=0.4)


def dolium(k, c):
    c = V(*c)
    cyl(k, c, c + V(0, 0, 0.1), 0.12, "t_clay", r1=0.16, sides=8)
    cyl(k, c + V(0, 0, 0.1), c + V(0, 0, 0.24), 0.16, "t_clay", r1=0.1, sides=8)


@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    vines(k, -1.8, 0.0, -1.8, (-0.3 if lvl == 1 else 0.2), 3 if lvl == 1 else 4)
    # the farmhouse
    top = insula(k, 0.3, 0.4, 1.8, 1.7, Z, 1 if lvl == 1 else 2, wall="t_plaster", shops=False)
    door(k, "f", 0.4, 1.05, 0.26, 0.38, "t_plank_dark", frame=MARBLE_D, z=Z)
    for i in range(2 + lvl):
        dolium(k, (0.5 + i * 0.32, -0.1, Z))
    if lvl >= 2:
        field(k, 0.3, 1.8, -1.8, -0.5, "t_crop", rows=4, axis="y", z=Z, h=0.14)
        cart(k, (-0.9, 0.9, Z), rot=60, load=["t_grape", "t_grape"])
    else:
        tree(k, (1.2, -1.0, Z), 1.3, rng)
        tree(k, (0.6, -1.4, Z), 1.1, rng)
    if lvl == 3:
        # the horreum granary with a portico on the left
        insula(k, -1.8, 0.6, -0.2, 1.8, Z, 2, wall=MARBLE_D, shops=False)
        colonnade(k, -1.7, -0.3, 0.45, Z, 0.75, 5, 0.05, MARBLE)
        blk(k, -1.8, 0.35, Z + 0.75, -0.2, 0.6, Z + 0.82, MARBLE)
        tree(k, (-0.05, 1.75, Z), 1.4, rng, "cypress")
        eagle_standard(k, (1.75, -0.3, Z), 1.0)


def crane(k, base, h, rot=0):
    """A Roman treadwheel crane: an A-frame jib with a big wheel at its foot and a hanging block."""
    def build():
        for s in (-1, 1):
            pole(k, (s * 0.25, 0, 0), (0, 0.35, h), 0.06, "t_plank_dark")
        pole(k, (0, 0.6, 0), (0, 0.35, h), 0.05, "t_plank_dark")
        cyl(k, (-0.08, 0.15, 0.35), (0.08, 0.15, 0.35), 0.33, "t_plank", sides=12)
        cyl(k, (-0.1, 0.15, 0.35), (0.1, 0.15, 0.35), 0.08, "t_plank_dark", sides=8)
        pole(k, (0, 0.35, h), (0, -0.25, h - 0.55), 0.015, "t_hide_dark")
        cb(k, (0, -0.25, h - 0.68), (0.3, 0.24, 0.2), MARBLE, bevel=0.1)
    grow(k, build, rot=rot, move=base)


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_stone_light")
    # the brick fabrica: arched bays, a tiled gable, a kiln chimney
    x0, x1, y0, y1 = -1.8, 0.4, 0.3, 1.8
    blk(k, x0, y0, Z, x1, y1, Z + 0.9, "t_brick")
    arches(k, "f", y0, x0, x1, Z, 4, 0.3, 0.6)
    arches(k, "r", x1, y0, y1, Z + 0.1, 3, 0.2, 0.5)
    blk(k, x0 - 0.02, y0 - 0.02, Z + 0.84, x1 + 0.02, y1 + 0.02, Z + 0.92, MARBLE_D)
    gable(k, x0, x1, y0, y1, Z + 0.92, 0.42, TILE, end="t_brick", axis="x", over=0.08)
    bx(k, (-0.7, y0 - 0.01, Z + 0.25), (0.25, 0.04, 0.1), "glow_orange")
    blk(k, -1.6, 1.2, Z + 0.9, -1.25, 1.55, Z + 1.7 + 0.2 * lvl, "t_brick_dark")
    smoke(k, (-1.42, 1.37, Z + 1.85 + 0.2 * lvl), n=3, s=0.14, rng=rng)
    # stacked marble blocks and amphorae
    for i in range(3 + lvl):
        cb(k, (0.9 + (i % 3) * 0.32, -1.5 + (i // 3) * 0.32, Z + 0.12), (0.28, 0.26, 0.24), MARBLE, bevel=0.08)
    for i in range(3):
        amphora(k, (-1.5 + i * 0.22, -0.2, Z), ("t_clay", "t_clay_dark")[i % 2])
    # the sculptor's bench with a half-carved bust, and an ox cart bringing marble
    blk(k, -1.55, -1.2, Z, -0.85, -0.85, Z + 0.3, "t_plank_dark")
    cb(k, (-1.2, -1.02, Z + 0.45), (0.22, 0.2, 0.3), MARBLE, bevel=0.2)
    cb(k, (-1.2, -1.02, Z + 0.66), (0.14, 0.14, 0.14), MARBLE, bevel=0.4)
    cart(k, (0.0, -1.35, Z), rot=0, load=[MARBLE, MARBLE])
    if lvl >= 2:
        crane(k, (1.0, -0.2, Z), 1.8 if lvl == 2 else 2.3)
    if lvl == 3:
        # scaffolding round a column drum under carving
        cyl(k, (-0.6, -1.2, Z), (-0.6, -1.2, Z + 0.9), 0.2, MARBLE, sides=10)
        for x in (-0.9, -0.3):
            for y in (-1.5, -0.9):
                pole(k, (x, y, Z), (x, y, Z + 1.1), 0.035, "t_plank_dark")
        blk(k, -0.95, -1.55, Z + 0.55, -0.25, -0.85, Z + 0.58, "t_plank")
        eagle_standard(k, (1.7, 0.6, Z), 1.1)


def tholos(k, c, r, h, n=8):
    """A round colonnaded pavilion with a conical tiled roof."""
    c = V(*c)
    cyl(k, c, c + V(0, 0, 0.15), r + 0.12, MARBLE_D, sides=12)
    for i in range(n):
        a = 2 * math.pi * i / n
        column(k, c + V(math.cos(a) * r, math.sin(a) * r, 0.15), h, 0.05, MARBLE, cap=MARBLE_D)
    cyl(k, c + V(0, 0, 0.15 + h), c + V(0, 0, 0.27 + h), r + 0.08, MARBLE, sides=12)
    cone(k, c + V(0, 0, 0.27 + h), r + 0.14, r * 0.7, TILE, sides=12)
    cb(k, c + V(0, 0, 0.3 + h + r * 0.7), (0.08, 0.08, 0.1), "t_gold", bevel=0.3)
    cyl(k, c + V(0, 0, 0.15), c + V(0, 0, 0.35), r * 0.45, MARBLE, sides=10)
    cyl(k, c + V(0, 0, 0.35), c + V(0, 0, 0.36), r * 0.38, "t_water", sides=10)


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_stone_light")
    tholos(k, (-0.2, -0.2, Z), 0.55, 0.9 if lvl == 1 else 1.0)
    # shops along the back: a colonnade before tiled tabernae
    if lvl >= 2:
        x0, x1 = -1.85, 1.85
        blk(k, x0, 1.2, Z, x1, 1.85, Z + 0.9, OCHRE)
        arches(k, "f", 1.2, x0, x1, Z, 5, 0.26, 0.6)
        colonnade(k, x0 + 0.1, x1 - 0.1, 0.92, Z, 0.85, 7, 0.05, MARBLE)
        blk(k, x0, 0.85, Z + 0.85, x1, 1.85, Z + 0.95, MARBLE)
        gable(k, x0, x1, 0.85, 1.85, Z + 0.95, 0.32, TILE, end=OCHRE, axis="x", over=0.06)
        blk(k, 1.2, -1.85, Z, 1.85, 0.8, Z + 0.9, OCHRE)
        arches(k, "r", 1.85, -1.85, 0.8, Z, 4, 0.26, 0.6)
        gable(k, 1.2, 1.85, -1.85, 0.8, Z + 0.9, 0.3, TILE, end=OCHRE, axis="y", over=0.06)
    stall(k, (-1.3, 0.9, Z) if lvl == 1 else (-1.2, -1.2, Z), 0.75, 0.5, ["t_cloth_red", "t_cloth_white"],
          goods=("t_crop", "t_grape", "t_flower_red"), post="t_plank_dark", top=0.7)
    if lvl == 1:
        stall(k, (0.9, 1.1, Z), 0.75, 0.5, ["t_cloth_yel", "t_cloth_white"], goods=("t_clay", "t_crop"), post="t_plank_dark",
              top=0.7)
        tree(k, (1.4, -1.2, Z), 1.4, rng, "cypress")
    for i in range(3):
        amphora(k, (0.5 + i * 0.22, -1.6, Z))
    if lvl == 3:
        # the basilica rising over the back shops
        blk(k, -1.5, 1.3, Z + 0.95, 1.0, 1.8, Z + 1.6, MARBLE)
        windows(k, "f", 1.3, -1.4, 0.9, Z + 1.15, 5, 0.12, 0.25, "t_window")
        gable(k, -1.5, 1.0, 1.3, 1.8, Z + 1.6, 0.22, TILE, end=MARBLE, axis="x", over=0.06)
        for x in (-1.6, 0.4):
            banner(k, "f", 0.84, x, Z + 0.92, 0.22, 0.5, "t_cloth_red", trim="t_gold")
        statue = V(0.6, -0.9, Z)
        blk(k, statue.x - 0.15, statue.y - 0.15, Z, statue.x + 0.15, statue.y + 0.15, Z + 0.4, MARBLE_D)
        cb(k, statue + V(0, 0, 0.6), (0.14, 0.1, 0.42), MARBLE, bevel=0.2)
        cb(k, statue + V(0, 0, 0.86), (0.09, 0.09, 0.1), MARBLE, bevel=0.3)


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_dirt_light")
    a = 1.8
    if lvl == 1:
        # a marching camp: turf rampart with a palisade, leather tents in rows
        for (p, q) in (((-a, -a), (-a, a)), ((-a, a), (a, a)), ((a, a), (a, -a)), ((-a, -a), (-0.4, -a)), ((0.4, -a), (a, -a))):
            x0, x1 = min(p[0], q[0]) - 0.15, max(p[0], q[0]) + 0.15
            y0, y1 = min(p[1], q[1]) - 0.15, max(p[1], q[1]) + 0.15
            blk(k, x0, y0, Z, x1, y1, Z + 0.25, "t_grass_dark", bevel=0.2)
            n = int(max(x1 - x0, y1 - y0) / 0.12)
            for i in range(n):
                u = (i + 0.5) / n
                pole(k, (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u, Z + 0.2),
                     (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u, Z + 0.55), 0.05, "t_log")
        for i in range(6):
            x, y = -1.0 + (i % 3) * 0.75, 0.2 + (i // 3) * 0.8
            gable(k, x - 0.25, x + 0.25, y - 0.25, y + 0.25, Z, 0.42, "t_hide", end="t_hide_dark",
                  axis="y", over=0.0)
        eagle_standard(k, (0.0, -0.8, Z), 1.4)
        return
    # stone walls with gate towers, a barrack block and the principia
    h = 0.75 if lvl == 2 else 0.95
    for (x0, y0, x1, y1) in ((-a, -a, -a + 0.25, a), (-a, a - 0.25, a, a), (a - 0.25, -a, a, a), (-a, -a, -0.45, -a + 0.25),
                             (0.45, -a, a, -a + 0.25)):
        blk(k, x0, y0, Z, x1, y1, Z + h, "t_stone_light")
        blk(k, x0 - 0.02, y0 - 0.02, Z + h, x1 + 0.02, y1 + 0.02, Z + h + 0.06, MARBLE_D)
    for x in (-0.6, 0.6):
        blk(k, x - 0.2, -a - 0.1, Z, x + 0.2, -a + 0.35, Z + h + 0.55, "t_stone_light")
        gable(k, x - 0.22, x + 0.22, -a - 0.12, -a + 0.37, Z + h + 0.55, 0.22, TILE, end="t_stone_light", axis="y", over=0.04)
        on_wall(k, "f", x, Z + h + 0.2, 0.08, 0.16, "t_window", -a - 0.1)
    arches(k, "f", -a + 0.05, -0.4, 0.4, Z, 1, 0.55, 0.75)
    top = insula(k, -1.5, 0.6, 0.2, 1.5, Z, 1, wall=OCHRE, shops=False)
    temple_front(k, 0.5, 1.45, 0.4, Z + 0.2, 0.75, 4, depth=1.05)
    blk(k, 0.5, 0.65, Z + 0.2, 1.45, 1.45, Z + 0.95, MARBLE_D)
    for x in (-1.1, -0.4):
        eagle_standard(k, (x, -0.9, Z), 1.2)
    if lvl == 3:
        for (x, y) in ((-a + 0.1, a - 0.1), (a - 0.1, a - 0.1), (a - 0.1, -a + 0.1), (-a + 0.1, -a + 0.1)):
            blk(k, x - 0.22, y - 0.22, Z, x + 0.22, y + 0.22, Z + h + 0.5, "t_stone_light")
            gable(k, x - 0.24, x + 0.24, y - 0.24, y + 0.24, Z + h + 0.5, 0.2, TILE, end="t_stone_light", axis="x", over=0.04)
        cb(k, (0.97, 0.32, Z + 1.55), (0.3, 0.08, 0.14), "t_gold", bevel=0.3)
        brazier(k, (-0.25, -1.4, Z), 0.45)
        brazier(k, (0.25, -1.4, Z), 0.45)


def arch_ring(k, x, z, r, t, col="t_stone_light", n=7):
    """A round arch in the XZ plane (open beneath): voussoirs from pier to pier, the spandrels filled up to z + r."""
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        p0 = V(x + math.cos(a0) * r, 0, z + math.sin(a0) * r)
        p1 = V(x + math.cos(a1) * r, 0, z + math.sin(a1) * r)
        k.beam(p0, p1, 0.16, t * 2, ("t_stone_light", "t_limestone")[i % 2], "root", up=(0, 1, 0))
    for s_ in (-1, 1):
        blk(k, x + s_ * r * 0.55 - 0.13, -t, z + r * 0.55, x + s_ * r * 0.55 + 0.13, t, z + r + 0.08, col)
        blk(k, x + s_ * (r - 0.05) - 0.1, -t, z, x + s_ * (r - 0.05) + 0.1, t, z + r * 0.55, col)


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    # an aqueduct arch: piers, a round arch, the water channel on top (a second tier at L2)
    h1 = 1.0
    for x in (-0.75, 0.75):
        blk(k, x - 0.18, -0.15, Z, x + 0.18, 0.15, Z + h1, "t_stone_light")
    blk(k, -0.95, -0.15, Z + h1 - 0.25, 0.95, 0.15, Z + h1 + 0.1, "t_stone_light")
    arch_ring(k, 0, Z + h1 - 0.25, 0.57, 0.15)
    top = Z + h1 + 0.1
    if lvl >= 2:
        for x in (-0.6, 0.6):
            blk(k, x - 0.12, -0.13, top, x + 0.12, 0.13, top + 0.55, "t_stone_light")
        arch_ring(k, 0, top + 0.4, 0.48, 0.13)
        blk(k, -0.95, -0.13, top + 0.4, 0.95, 0.13, top + 0.62, "t_stone_light")
        top += 0.62
    blk(k, -0.95, -0.17, top, 0.95, 0.17, top + 0.08, "t_stone")
    blk(k, -0.95, -0.08, top + 0.07, 0.95, 0.08, top + 0.09, "t_water")
    if lvl == 3:
        # the water spills into a fountain basin
        blk(k, 0.85, -0.07, top - 0.5, 0.95, 0.07, top + 0.05, "t_water_light")
        cyl(k, (0.55, -0.55, Z), (0.55, -0.55, Z + 0.22), 0.38, MARBLE, sides=10)
        cyl(k, (0.55, -0.55, Z + 0.22), (0.55, -0.55, Z + 0.23), 0.3, "t_water", sides=10)
        tree(k, (-0.65, -0.65, Z), 1.0, rng, "cypress")
    else:
        bush(k, (0.6, -0.6, Z), 1.2)


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_stone_light")
    if lvl == 1:
        blk(k, -0.4, -0.4, Z, 0.4, 0.4, Z + 0.1, MARBLE_D)
        blk(k, -0.32, -0.32, Z + 0.1, 0.32, 0.32, Z + 0.55, MARBLE)
        bx(k, (0, -0.33, Z + 0.33), (0.4, 0.02, 0.16), MARBLE_D)
        top = Z + 0.6
        blk(k, -0.36, -0.36, Z + 0.55, 0.36, 0.36, top, MARBLE_D)
    else:
        n = 2 if lvl == 2 else 3
        for i in range(n):
            s = 0.75 - i * 0.12
            blk(k, -s, -s, Z + i * 0.1, s, s, Z + (i + 1) * 0.1, MARBLE_D if i % 2 == 0 else MARBLE)
        z = Z + n * 0.1
        blk(k, -0.34, -0.34, z, 0.34, 0.34, z + 0.55, MARBLE)
        bx(k, (0, -0.35, z + 0.3), (0.42, 0.02, 0.18), MARBLE_D)
        bx(k, (0, -0.36, z + 0.3), (0.2, 0.02, 0.06), "t_gold")
        top = z + 0.6
        blk(k, -0.38, -0.38, z + 0.55, 0.38, 0.38, top, MARBLE_D)
        if lvl == 3:
            for (x, y) in ((-0.62, -0.62), (0.62, 0.62), (0.62, -0.62)):
                column(k, (x, y, Z + 0.2), 0.55, 0.05, MARBLE, cap=MARBLE_D, base=MARBLE_D)
                cb(k, (x, y, Z + 0.84), (0.14, 0.06, 0.08), "t_gold", bevel=0.3)
            brazier(k, (-0.62, 0.55, Z + 0.2), 0.38)
    k.meta["statue"] = (0, 0, top)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    """The Colosseum: one arcaded tier (L1), three (L2), the attic storey, the velarium and banners (L3)."""
    pad(k, L, "t_grass_dark", col2="t_stone_light")
    rx, ry = 2.55, 2.15
    n = 28
    tiers = (1, 3, 4)[lvl - 1]
    th = 0.72
    for t in range(tiers):
        z0, z1 = Z + t * th, Z + (t + 1) * th
        attic = t == 3
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            p0 = V(math.cos(a0) * rx, math.sin(a0) * ry, 0)
            p1 = V(math.cos(a1) * rx, math.sin(a1) * ry, 0)
            q0, q1 = p0 * 0.84, p1 * 0.84
            v = [p0 + V(0, 0, z0), p1 + V(0, 0, z0), p1 + V(0, 0, z1), p0 + V(0, 0, z1),
                 q0 + V(0, 0, z0), q1 + V(0, 0, z0), q1 + V(0, 0, z1), q0 + V(0, 0, z1)]
            col = "t_limestone" if t % 2 == 0 else "t_limestone_dark"
            from town.lib import add_faces
            add_faces(k, v, [[0, 1, 2, 3], [5, 4, 7, 6], [3, 2, 6, 7], [4, 5, 1, 0]], [col, "t_stone", "t_limestone", col])
            if not attic:
                m = (p0 + p1) / 2
                nrm = V(m.x / rx ** 2, m.y / ry ** 2, 0).normalized()
                tang = (p1 - p0).normalized()
                c = m + nrm * 0.02 + V(0, 0, z0 + 0.12)
                k.box(None, (0.24, 0.02, 0.36), "t_dark", "root",
                      mat=__import__("kit").basis_mat(tang, nrm, V(0, 0, 1), c + V(0, 0, 0.18)))
                k.box(None, (0.09, 0.03, 0.62), "t_limestone_dark", "root",
                      mat=__import__("kit").basis_mat(tang, nrm, V(0, 0, 1), p0 + nrm * 0.02 + V(0, 0, z0 + 0.34)))
            elif i % 2 == 0:
                m = (p0 + p1) / 2
                nrm = V(m.x / rx ** 2, m.y / ry ** 2, 0).normalized()
                tang = (p1 - p0).normalized()
                k.box(None, (0.12, 0.02, 0.14), "t_window", "root",
                      mat=__import__("kit").basis_mat(tang, nrm, V(0, 0, 1), m + nrm * 0.02 + V(0, 0, z0 + 0.4)))
        cyl(k, (0, 0, z1 - 0.04), (0, 0, z1), 0.01, "t_limestone", sides=4)
    # the arena floor and the seating rakes inside
    from town.lib import add_faces
    steps_n = 2 + 2 * min(tiers, 3)
    top_z = Z + tiers * th * 0.85
    m = 24
    for j in range(steps_n):
        so = 0.84 - j * (0.84 - 0.5) / steps_n
        si = so - (0.84 - 0.5) / steps_n
        z = top_z - (top_z - Z - 0.1) * j / steps_n
        ring_o = [V(math.cos(2 * math.pi * i / m) * rx * so, math.sin(2 * math.pi * i / m) * ry * so, z) for i in range(m)]
        ring_i = [V(p.x * si / so, p.y * si / so, z) for p in ring_o]
        ring_d = [V(p.x, p.y, z - (top_z - Z - 0.1) / steps_n) for p in ring_i]
        v = ring_o + ring_i + ring_d
        faces = [[i, (i + 1) % m, m + (i + 1) % m, m + i] for i in range(m)]
        faces += [[m + i, m + (i + 1) % m, 2 * m + (i + 1) % m, 2 * m + i] for i in range(m)]
        add_faces(k, v, faces, [("t_stone_light", "t_limestone")[j % 2]] * m + ["t_stone"] * m)
    v = [V(math.cos(2 * math.pi * i / m) * rx * 0.5, math.sin(2 * math.pi * i / m) * ry * 0.5, Z + 0.1) for i in range(m)]
    add_faces(k, v, [list(range(m))], ["t_sand"])
    if lvl == 1:
        # scaffolding and a crane on the unfinished rim
        for i in range(5):
            a = 2 * math.pi * (0.55 + i * 0.07)
            p = V(math.cos(a) * rx * 1.02, math.sin(a) * ry * 1.02, 0)
            pole(k, p + V(0, 0, Z), p + V(0, 0, Z + 1.4), 0.04, "t_plank_dark")
        crane(k, (-1.6, 1.7, Z), 2.0, rot=30)
    if lvl == 3:
        for i in range(10):
            a = 2 * math.pi * i / 10 + 0.15
            p = V(math.cos(a) * rx * 0.98, math.sin(a) * ry * 0.98, Z + tiers * th)
            pole(k, p, p + V(0, 0, 0.55), 0.035, "t_plank_dark")
            quad2(k, p + V(0, 0, 0.5), p * 0.7 + V(0, 0, p.z * 0.3 + 0.35), p * 0.7 + V(0, 0, p.z * 0.3 + 0.35) +
                  V(-math.sin(a), math.cos(a), 0) * 0.5, p + V(0, 0, 0.5) + V(-math.sin(a), math.cos(a), 0) * 0.6,
                  ("t_cloth_red", "t_cloth_white")[i % 2], t=0.02)
        for x in (-1.0, 1.2):
            eagle_standard(k, (x, -2.6, Z), 1.4)
        for x in (-2.7, 2.7):
            tree(k, (x, -2.6, Z), 1.2, rng, "cypress")
