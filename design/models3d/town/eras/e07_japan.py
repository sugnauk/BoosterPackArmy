"""Era 7, Edo Japan: dark timber and white plaster, grey kawara tile roofs with curved hips and gables, shoji
screens, noren curtains, red torii, stone lanterns, raked gravel, cherry blossom and pine.
Signatures: homes = a machiya town house; food = rice paddies with a thatched minka; workshop = a sake brewery with
cedar balls and great vats; market = a tea house street with noren and paper lanterns; barracks = a dojo with a
yagura watchtower; decor = a torii and stone lanterns; wonder = the castle keep (tenshu)."""
import math

from town.lib import (V, add_faces, barrel, blk, building, bush, bx, cb, cone, crate, cyl, door, fence, flag, gable,
                      hip, lantern, on_wall, pad, pole, quad2, sack, smoke, stall, style, tree, windows, logs)

ERA = "japan"
style(ERA, pad="t_limestone", road="gravel")
Z = 0.05
WOOD, PL, TILE, TILE_D, RED = "t_plank_dark", "t_plaster", "t_roof_grey", "t_roof_grey_dark", "t_lacquer"
STONE = "t_stone"


def jroof(k, x0, x1, y0, y1, z, h, over=0.16, lift=0.12, col=TILE):
    """A kawara hip roof with upturned eaves and a dark ridge."""
    hip(k, x0, x1, y0, y1, z, h, col, over=over, ridge=0.5, lift=lift, col2=TILE_D, thick=0.06)


def shoji(k, face, plane, a0, a1, z, h, n):
    """A row of white paper screens with dark lattice."""
    w = (a1 - a0) / n
    for i in range(n):
        a = a0 + w * (i + 0.5)
        on_wall(k, face, a, z, w * 0.86, h, "t_cream", plane, depth=0.03)
        on_wall(k, face, a, z + h * 0.5, w * 0.86, 0.02, WOOD, plane, depth=0.04)


def stone_lantern(k, c, s=1.0):
    c = V(*c)
    cyl(k, c, c + V(0, 0, 0.1 * s), 0.12 * s, STONE, sides=6)
    cyl(k, c + V(0, 0, 0.1 * s), c + V(0, 0, 0.35 * s), 0.04 * s, STONE, sides=6)
    cb(k, c + V(0, 0, 0.42 * s), (0.14 * s, 0.14 * s, 0.12 * s), STONE, bevel=0.1)
    bx(k, c + V(0, -0.072 * s, 0.42 * s), (0.07 * s, 0.01, 0.06 * s), "glow_window")
    cone(k, c + V(0, 0, 0.48 * s), 0.17 * s, 0.13 * s, STONE, sides=6)


def torii(k, c, w=0.9, h=1.0, axis="x", col=RED):
    c = V(*c)
    d = V(w / 2, 0, 0) if axis == "x" else V(0, w / 2, 0)
    for s in (-1, 1):
        cyl(k, c + d * s, c + d * s + V(0, 0, h), 0.05, col, sides=8)
        cyl(k, c + d * s, c + d * s + V(0, 0, 0.1), 0.065, "t_black", sides=8)
    e = d * 1.3
    bx(k, c + V(0, 0, h - 0.15), (abs(d.x) * 2 + 0.1 + abs(d.y) * 0, 0.06, 0.05) if axis == "x" else
       (0.06, abs(d.y) * 2 + 0.1, 0.05), col)
    p0, p1 = c - e + V(0, 0, h + 0.04), c + e + V(0, 0, h + 0.04)
    pole(k, p0, p1, 0.08, "t_black")
    pole(k, p0 + V(0, 0, 0.05), p1 + V(0, 0, 0.05), 0.06, "t_black")
    pole(k, p0 - e * 0.05 + V(0, 0, 0.1), p0 + V(0, 0, 0.02), 0.06, "t_black")
    pole(k, p1 + e * 0.05 + V(0, 0, 0.1), p1 + V(0, 0, 0.02), 0.06, "t_black")


def noren(k, face, plane, a, z, w, col="t_cloth_blue", n=3):
    for i in range(n):
        on_wall(k, face, a - w / 2 + w * (i + 0.5) / n, z, w / n * 0.85, 0.2, col, plane, depth=0.03, out=0.02)


def paddy(k, x0, x1, y0, y1, z=Z):
    blk(k, x0, y0, z - 0.01, x1, y1, z + 0.03, "t_mud")
    blk(k, x0 + 0.05, y0 + 0.05, z, x1 - 0.05, y1 - 0.05, z + 0.035, "t_paddy")
    nx, ny = max(2, int((x1 - x0) / 0.2)), max(2, int((y1 - y0) / 0.2))
    for i in range(nx):
        for j in range(ny):
            cb(k, (x0 + 0.12 + i * (x1 - x0 - 0.24) / (nx - 1), y0 + 0.12 + j * (y1 - y0 - 0.24) / (ny - 1), z + 0.07),
               (0.06, 0.06, 0.1), "t_rice", bevel=0.3)


@building(ERA, "homes")
def homes(k, lvl, rng, L):
    pad(k, L, "t_limestone_dark", col2="t_limestone")
    # the machiya: a narrow-fronted, deep town house with a lattice front and a tile roof; storeys and a garden grow
    blk(k, -0.55, -0.6, Z, 0.55, 0.65, Z + 0.55, PL)
    for x in (-0.55, 0.55):
        on_wall(k, "f", x, Z, 0.06, 0.55, WOOD, -0.6)
    shoji(k, "f", -0.6, -0.5, 0.5, Z + 0.05, 0.42, 4)
    for i in range(9):
        on_wall(k, "f", -0.5 + i * 0.125, Z + 0.05, 0.02, 0.42, WOOD, -0.62, depth=0.03, out=0.02)
    noren(k, "f", -0.62, 0.2, Z + 0.3, 0.3)
    shoji(k, "r", 0.55, -0.4, 0.5, Z + 0.1, 0.35, 3)
    if lvl == 1:
        jroof(k, -0.55, 0.55, -0.6, 0.65, Z + 0.55, 0.42)
        stone_lantern(k, (0.75, -0.8, Z), 0.9)
        bush(k, (-0.8, -0.8, Z), 0.7, "t_pine", "t_pine_dark")
    else:
        bx(k, (0, -0.68, Z + 0.58), (1.25, 0.25, 0.04), TILE_D)
        blk(k, -0.5, -0.45, Z + 0.55, 0.5, 0.6, Z + 1.0, PL)
        windows(k, "f", -0.45, -0.3, 0.3, Z + 0.68, 2, 0.24, 0.16, "t_window", frame=WOOD)
        top = Z + 1.0
        if lvl == 3:
            # the kura storehouse tower next door: white walls, black base, a heavy roof
            blk(k, 0.25, 0.15, Z, 0.85, 0.85, Z + 1.35, PL)
            blk(k, 0.25, 0.15, Z, 0.85, 0.85, Z + 0.35, "t_black")
            on_wall(k, "f", 0.55, Z + 0.95, 0.18, 0.18, "t_black", 0.15)
            jroof(k, 0.25, 0.85, 0.15, 0.85, Z + 1.35, 0.35, over=0.12)
        jroof(k, -0.55, 0.55, -0.5, 0.65, top, 0.42)
        stone_lantern(k, (0.75, -0.8, Z), 0.9)
        tree(k, (-0.75, -0.75, Z), 0.8, rng, kind="blossom")
        lantern(k, (0.35, -0.75, Z + 0.45), "glow_window", body="t_lacquer")


@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    # terraced paddies with a farmhouse (minka) under a huge thatch roof
    paddy(k, -1.85, -0.15, -1.85, -0.15)
    paddy(k, 0.05, 1.85, -1.85, -0.15)
    if lvl >= 2:
        paddy(k, -1.85, -0.15, 0.05, 1.85)
    else:
        tree(k, (-1.0, 1.0, Z), 1.1, rng, kind="pine")
    blk(k, 0.25, 0.3, Z, 1.7, 1.55, Z + 0.45, WOOD)
    shoji(k, "f", 0.3, 0.35, 1.6, Z + 0.05, 0.35, 5)
    hip(k, 0.25, 1.7, 0.3, 1.55, Z + 0.45, 1.0, "t_thatch", over=0.18, ridge=0.35, col2="t_thatch_dark", thick=0.15)
    blk(k, 0.75, 0.75, Z + 1.3, 1.2, 1.1, Z + 1.5, TILE)
    smoke(k, (0.95, 0.9, Z + 1.6), n=2, s=0.1, rng=rng)
    for i in range(1 + lvl):
        sack(k, (0.1 + i * 0.2, 0.1, Z), "t_hay")
    if lvl >= 2:
        # a water wheel and drying racks of rice
        for i in range(2):
            pole(k, (-1.7 + i * 0.6, 0.1, Z), (-1.7 + i * 0.6, 0.1, Z + 0.5), 0.03, "t_log_dark")
        pole(k, (-1.7, 0.1, Z + 0.45), (-1.1, 0.1, Z + 0.45), 0.03, "t_log_dark")
        for i in range(4):
            bx(k, (-1.62 + i * 0.15, 0.1, Z + 0.33), (0.1, 0.06, 0.22), "t_hay")
    if lvl == 3:
        torii(k, (1.0, -0.15, Z), 0.6, 0.75)
        blk(k, -1.6, 1.0, Z, -0.9, 1.7, Z + 0.4, WOOD)
        jroof(k, -1.6, -0.9, 1.0, 1.7, Z + 0.4, 0.3, over=0.1)


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, "t_limestone_dark", col2="t_limestone")
    # the sake brewery: a long kura with a black-and-white namako wall, a cedar ball over the door, vats in the yard
    x0, x1, y0, y1 = -1.7, 1.0, 0.3, 1.7
    h = (0.7, 0.8, 1.15)[lvl - 1]
    blk(k, x0, y0, Z, x1, y1, Z + h, PL)
    blk(k, x0, y0, Z, x1, y1, Z + 0.3, "t_black")
    for i in range(12):
        on_wall(k, "f", x0 + 0.1 + i * 0.22, Z + 0.1, 0.1, 0.1, "t_white", y0, depth=0.035)
    door(k, "f", y0, -0.35, 0.35, 0.5, WOOD, z=Z)
    noren(k, "f", y0 - 0.02, -0.35, Z + 0.32, 0.4, "t_cloth_blue")
    cyl(k, (-0.35, y0 - 0.15, Z + 0.7), (-0.35, y0 - 0.15, Z + 0.71), 0.14, "t_leaf_dark", sides=8)
    cb(k, (-0.35, y0 - 0.15, Z + 0.62), (0.26, 0.26, 0.26), "t_leaf_dark", bevel=0.45)
    windows(k, "f", y0, 0.2, 0.85, Z + h - 0.3, 2, 0.14, 0.14, "t_black")
    jroof(k, x0, x1, y0, y1, Z + h, 0.55, over=0.14)
    for i in range(1 + lvl):
        p = (-1.4 + i * 0.5, -0.5, Z)
        cyl(k, p, (p[0], p[1], Z + 0.45), 0.2, "t_plank", r1=0.22, sides=10)
        for z in (0.12, 0.32):
            cyl(k, (p[0], p[1], Z + z), (p[0], p[1], Z + z + 0.04), 0.215, "t_log_dark", sides=10)
    for i in range(3):
        barrel(k, (0.7 + i * 0.22, -0.4, Z), "t_cloth_white", "t_cloth_red", h=0.24, r=0.1)
    if lvl >= 2:
        # a second, taller kura at right angles and a chimney
        blk(k, 1.1, -1.0, Z, 1.8, 1.0, Z + 1.0, PL)
        blk(k, 1.1, -1.0, Z, 1.8, 1.0, Z + 0.3, "t_black")
        gable(k, 1.1, 1.8, -1.0, 1.0, Z + 1.0, 0.4, TILE, end=PL, axis="y", over=0.08)
        on_wall(k, "f", 1.45, Z + 0.65, 0.2, 0.2, "t_black", -1.0)
    if lvl == 3:
        blk(k, -1.5, 1.2, Z + h, -1.2, 1.5, Z + h + 1.2, "t_brick_dark")
        smoke(k, (-1.35, 1.35, Z + h + 1.3), n=3, s=0.13, rng=rng)
        for i in range(3):
            lantern(k, (-1.2 + i * 0.6, y0 - 0.15, Z + h - 0.05), "glow_window", body="t_lacquer")


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, "t_limestone_dark", col2="t_limestone")
    # a street of shopfronts with noren and lanterns; L2 adds the two-storey tea house, L3 a red bridge and pond
    def shop(x0, x1, y0, y1, h, col):
        blk(k, x0, y0, Z, x1, y1, Z + h, WOOD)
        on_wall(k, "f", (x0 + x1) / 2, Z, (x1 - x0) * 0.85, h * 0.65, "t_dark", y0)
        noren(k, "f", y0 - 0.02, (x0 + x1) / 2, Z + h * 0.42, (x1 - x0) * 0.7, col)
        jroof(k, x0, x1, y0, y1, Z + h, 0.35, over=0.14)
        lantern(k, (x1 - 0.1, y0 - 0.12, Z + h - 0.1), "glow_window", body="t_lacquer")
    shop(-1.85, -0.85, 0.75, 1.75, 0.7, "t_cloth_blue")
    shop(-0.75, 0.25, 0.75, 1.75, 0.7, "t_cloth_red")
    if lvl == 1:
        stall(k, (1.0, 1.2, Z), 0.8, 0.5, ["t_cloth_white", "t_cloth_blue"], goods=("t_crop", "t_jade"),
              post="t_plank_dark", top=0.6)
    for i in range(5):
        p = (-1.6 + i * 0.6, 0.45, Z + 1.15)
        lantern(k, p, "glow_amber", body="t_lacquer", s=0.1)
    pole(k, (-1.8, 0.45, Z + 1.25), (1.0, 0.45, Z + 1.25), 0.015, "t_black")
    stone_lantern(k, (-1.5, -1.4, Z))
    tree(k, (1.4, -1.4, Z), 1.0, rng, kind="blossom")
    if lvl >= 2:
        # the tea house: veranda, shoji, a second floor and a bigger roof
        x0, x1, y0, y1 = 0.35, 1.85, 0.4, 1.85
        blk(k, x0 - 0.1, y0 - 0.15, Z, x1, y1, Z + 0.12, WOOD)
        blk(k, x0, y0, Z + 0.12, x1, y1, Z + 0.7, PL)
        shoji(k, "f", y0, x0 + 0.1, x1 - 0.1, Z + 0.15, 0.45, 5)
        bx(k, ((x0 + x1) / 2, y0 - 0.1, Z + 0.73), (x1 - x0 + 0.3, 0.3, 0.04), TILE_D)
        blk(k, x0 + 0.1, y0 + 0.1, Z + 0.7, x1 - 0.1, y1 - 0.1, Z + 1.15, PL)
        shoji(k, "f", y0 + 0.1, x0 + 0.2, x1 - 0.2, Z + 0.75, 0.32, 4)
        jroof(k, x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, Z + 1.15, 0.5)
        noren(k, "f", y0 - 0.02, 1.1, Z + 0.45, 0.45, "t_cloth_purple")
        for i in range(3):
            cb(k, (-0.6 + i * 0.4, -0.3, Z + 0.15), (0.3, 0.3, 0.08), "t_cloth_red", bevel=0.2)
        quad2(k, (-0.3, -0.5, Z + 0.9), (-0.3, -0.1, Z + 0.9), (-0.25, -0.3, Z + 0.95), (-0.25, -0.3, Z + 0.95),
              "t_cloth_red")
        cone(k, (-0.2, -0.3, Z + 0.85), 0.45, 0.25, "t_cloth_red", sides=12)
        pole(k, (-0.2, -0.3, Z), (-0.2, -0.3, Z + 0.85), 0.02, "t_plank_dark")
    if lvl == 3:
        blk(k, -1.9, -1.9, Z - 0.01, -0.3, -0.7, Z + 0.02, "t_water")
        for i in range(6):
            t = i / 5
            z = Z + 0.05 + math.sin(t * math.pi) * 0.2
            bx(k, (-1.0, -1.9 + 1.2 * t, z), (0.35, 0.22, 0.05), RED)
        for s in (-1, 1):
            for i in range(5):
                t = i / 4
                pole(k, (-1.0 + s * 0.18, -1.9 + 1.2 * t, Z), (-1.0 + s * 0.18, -1.9 + 1.2 * t,
                                                                Z + 0.2 + math.sin(t * math.pi) * 0.2), 0.025, RED)


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, "t_limestone_dark", col2="t_limestone")
    # a stone-based wall with a white plaster top, the dojo, and a yagura watchtower at the corner
    wall_h = 0.5
    for (x0, y0, x1, y1) in ((-1.9, -1.9, 0.3, -1.75), (0.9, -1.9, 1.9, -1.75), (1.75, -1.9, 1.9, 1.9),
                             (-1.9, 1.75, 1.9, 1.9), (-1.9, -1.9, -1.75, 1.9)):
        blk(k, x0, y0, Z, x1, y1, Z + 0.2, STONE)
        blk(k, x0, y0, Z + 0.2, x1, y1, Z + wall_h, PL)
        hip(k, x0, x1, y0, y1, Z + wall_h, 0.1, TILE, over=0.07, ridge=0.9, thick=0.04)
    if lvl == 1:
        torii(k, (0.6, -1.82, Z), 0.55, 0.8)
    # the dojo
    x0, x1, y0, y1 = -1.4, 0.6, 0.2, 1.5
    blk(k, x0 - 0.1, y0 - 0.1, Z, x1 + 0.1, y1 + 0.1, Z + 0.12, STONE)
    blk(k, x0, y0, Z + 0.12, x1, y1, Z + 0.75, WOOD)
    shoji(k, "f", y0, x0 + 0.15, x1 - 0.15, Z + 0.18, 0.5, 5)
    jroof(k, x0, x1, y0, y1, Z + 0.75, 0.6)
    on_wall(k, "f", -0.4, Z + 0.75 + 0.15, 0.25, 0.15, "t_white", y0 - 0.17, depth=0.03, out=0.02)
    # practice posts and spear rack
    for i in range(3):
        pole(k, (-1.2 + i * 0.4, -0.7, Z), (-1.2 + i * 0.4, -0.7, Z + 0.5), 0.06, "t_hay")
    for i in range(4):
        pole(k, (0.4 + i * 0.07, -0.9, Z), (0.45 + i * 0.07, -1.0, Z + 1.0), 0.015, "t_black")
    pole(k, (0.35, -0.95, Z + 0.55), (0.7, -0.95, Z + 0.55), 0.03, WOOD)
    if lvl >= 2:
        # the yagura: a two-storey watchtower on a sloping stone base
        blk(k, 0.9, 0.5, Z, 1.75, 1.75, Z + 0.45, STONE, taper=(0.85, 0.85))
        blk(k, 1.0, 0.6, Z + 0.45, 1.65, 1.65, Z + 1.05, PL)
        windows(k, "f", 0.6, 1.1, 1.55, Z + 0.7, 2, 0.12, 0.12, "t_black")
        jroof(k, 1.0, 1.65, 0.6, 1.65, Z + 1.05, 0.22, over=0.14)
        if lvl == 3:
            blk(k, 1.1, 0.7, Z + 1.25, 1.55, 1.55, Z + 1.65, PL)
            windows(k, "f", 0.7, 1.2, 1.45, Z + 1.38, 2, 0.1, 0.12, "t_black")
            jroof(k, 1.1, 1.55, 0.7, 1.55, Z + 1.65, 0.35, over=0.12)
        # gate with a roof
        for x in (0.32, 0.88):
            blk(k, x - 0.06, -1.9, Z, x + 0.06, -1.75, Z + 0.75, WOOD)
        hip(k, 0.2, 1.0, -2.0, -1.65, Z + 0.75, 0.2, TILE, over=0.06, ridge=0.6)
    if lvl == 3:
        for i in range(3):
            flag(k, (-1.5 + i * 0.35, -1.5, Z), 1.1, ("t_white", "t_cloth_red", "t_white")[i], w=0.12, fh=0.4,
                 pole_col="t_black", d=(0, 1))


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, "t_limestone_dark", col2="t_limestone")
    # a torii over a gravel path, stone lanterns, a pine; L3 a little shrine
    torii(k, (0, -0.3, Z), (0.7, 0.8, 0.9)[lvl - 1], (0.85, 1.0, 1.15)[lvl - 1])
    stone_lantern(k, (-0.65, -0.7, Z))
    if lvl >= 2:
        stone_lantern(k, (0.65, -0.7, Z))
        bush(k, (0.7, 0.6, Z), 0.8, "t_pine", "t_pine_dark")
    if lvl == 3:
        blk(k, -0.3, 0.3, Z, 0.3, 0.8, Z + 0.15, STONE)
        blk(k, -0.22, 0.38, Z + 0.15, 0.22, 0.75, Z + 0.5, "t_plank")
        gable(k, -0.28, 0.28, 0.33, 0.8, Z + 0.5, 0.25, "t_copper_dark", end="t_plank", axis="y", over=0.08)
        on_wall(k, "f", 0, Z + 0.2, 0.15, 0.2, "glow_window", 0.38)
    else:
        tree(k, (-0.6, 0.6, Z), 0.8, rng, kind="blossom")


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    """A sacred standing rock bound with a shimenawa rope and paper streamers, in a bed of raked gravel; lanterns,
    then a pine and a white banner."""
    pad(k, L, "t_limestone_dark", col2="t_limestone")
    for i in range(4):
        bx(k, (0, -0.7 + i * 0.12, Z + 0.005), (1.5, 0.03, 0.01), "t_limestone_dark")
    s = (0.9, 1.0, 1.1)[lvl - 1]
    cb(k, (0, 0, Z + 0.22 * s), (0.62 * s, 0.55 * s, 0.44 * s), "t_rock", bevel=0.35, rot=(0, 0, 12))
    cb(k, (0.03, 0.02, Z + 0.48 * s), (0.5 * s, 0.44 * s, 0.14 * s), "t_rock_light", bevel=0.3, rot=(0, 0, 18))
    cyl(k, (0, 0, Z + 0.3 * s), (0, 0, Z + 0.36 * s), 0.36 * s, "t_hay", sides=10)
    for x in (-0.15, 0.05, 0.22):
        bx(k, (x, -0.33 * s, Z + 0.22 * s), (0.05, 0.01, 0.12), "t_white")
    top = Z + 0.55 * s
    if lvl >= 2:
        stone_lantern(k, (-0.72, -0.7, Z), 0.9)
        stone_lantern(k, (0.72, -0.7, Z), 0.9)
    if lvl == 3:
        tree(k, (0.65, 0.65, Z), 0.85, rng, kind="pine")
        flag(k, (-0.7, 0.7, Z), 1.2, "t_white", w=0.12, fh=0.45, pole_col="t_black", d=(0, 1))
    k.meta["statue"] = (0, 0, top)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    """The castle tenshu: a battered stone base, white storeys, black-trimmed windows, layered roofs with gables
    (chidori-hafu) and gold shachihoko on the top ridge. 3, 4 and 5 roofs."""
    pad(k, L, "t_grass_dark", col2="t_grass")
    b = 1.45
    bh = (0.8, 0.95, 1.1)[lvl - 1]
    blk(k, -b - 0.25, -b - 0.25, Z, b + 0.25, b + 0.25, Z + bh, "t_granite", taper=((2 * b) / (2 * b + 0.5),) * 2)
    for i in range(6):
        on_wall(k, "f", -b + 0.2 + i * 0.55, Z + bh * 0.3, 0.3, 0.04, "t_stone_dark", -b - 0.12, depth=0.03)
    z = Z + bh
    n = (3, 4, 5)[lvl - 1]
    w = b * 0.9
    for i in range(n):
        h = 0.55 if i < n - 1 else 0.5
        blk(k, -w, -w, z, w, w, z + h, PL)
        windows(k, "f", -w, -w + 0.2, w - 0.2, z + h * 0.35, max(2, int(w * 2.5)), 0.12, 0.14, "t_black")
        windows(k, "r", w, -w + 0.2, w - 0.2, z + h * 0.35, max(2, int(w * 2.5)), 0.12, 0.14, "t_black")
        if i == n - 1:
            for x in (-w * 0.5, w * 0.5):
                on_wall(k, "f", x, z + h * 0.3, 0.16, 0.18, "glow_window", -w)
        jroof(k, -w, w, -w, w, z + h, 0.35 if i < n - 1 else 0.6, over=0.2, lift=0.14)
        if i % 2 == 0 and i < n - 1:
            gable(k, -0.35, 0.35, -w - 0.25, -w + 0.3, z + h + 0.05, 0.3, TILE, end=PL, axis="y", over=0.06)
        z += h + (0.18 if i < n - 1 else 0)
        w *= 0.78
    for s in (-1, 1):
        cb(k, (s * w * 0.8, 0, z + 0.6 + 0.05), (0.08, 0.06, 0.16), "t_gold", bevel=0.3)
    if lvl >= 2:
        # the wall-walk and a corner yagura
        blk(k, b, -b - 0.6, Z, b + 1.2, -b - 0.2, Z + 0.4, STONE)
        blk(k, 1.6, -2.8, Z, 2.8, -1.6, Z + 0.4, STONE)
        blk(k, 1.75, -2.65, Z + 0.4, 2.65, -1.75, Z + 0.9, PL)
        jroof(k, 1.75, 2.65, -2.65, -1.75, Z + 0.9, 0.35, over=0.12)
        for x in (-2.4, -1.5):
            tree(k, (x, -2.4, Z), 1.0, rng, kind="blossom")
    if lvl == 3:
        torii(k, (-2.4, 1.0, Z), 0.7, 0.9, axis="y")
        for y in (0.0, 2.0):
            stone_lantern(k, (-2.6, y, Z))
        tree(k, (2.4, 2.3, Z), 1.1, rng, kind="pine")
        for x in (-1.7, -0.8):
            flag(k, (x, -2.5, Z), 1.2, "t_white", w=0.14, fh=0.5, pole_col="t_black", d=(0, 1))
