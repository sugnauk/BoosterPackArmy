"""Era 6, Tudor England: black-and-white half-timbering with jettied upper floors, red brick with diaper patterns,
clustered chimneys, steep tile and thatch roofs, leaded windows, orchards and hop gardens.
Signatures: homes = a jettied half-timbered house; food = an orchard with an oast house; workshop = a printing shop
with a press yard; market = a timber market hall on posts; barracks = a brick gatehouse with a musket yard;
decor = a maypole; wonder = the Globe theatre."""
import math

from town.lib import (V, add_faces, barrel, blk, building, bush, bx, cart, cb, cone, crate, cyl, door, fence, field,
                      flag, gable, grow, on_wall, pad, pole, quad2, sack, smoke, stall, style, tree, windows, crenels)

ERA = "tudor"
style(ERA, pad="t_grass", road="cobble")
Z = 0.05
PL, BEAM, BRICK, BRICK_D, TILE = "t_plaster", "t_tar", "t_brick", "t_brick_dark", "t_terracotta_dark"
THATCH = "t_thatch"


def timber(k, x0, y0, x1, y1, z, h, n=None, cross=True):
    """A plastered storey with black studs, rails and braces on the front (-Y) and right (+X) walls."""
    blk(k, x0, y0, z, x1, y1, z + h, PL)
    for face, a0, a1, plane in (("f", x0, x1, y0), ("r", y0, y1, x1)):
        m = n or max(2, int(round((a1 - a0) / 0.28)))
        for i in range(m + 1):
            on_wall(k, face, a0 + 0.03 + (a1 - a0 - 0.06) * i / m, z, 0.05, h, BEAM, plane, depth=0.03)
        on_wall(k, face, (a0 + a1) / 2, z + h - 0.05, a1 - a0, 0.05, BEAM, plane, depth=0.03)
        on_wall(k, face, (a0 + a1) / 2, z, a1 - a0, 0.05, BEAM, plane, depth=0.03)
        if cross and m >= 3:
            on_wall(k, face, (a0 + a1) / 2, z + h * 0.45, a1 - a0, 0.04, BEAM, plane, depth=0.03)


def chimneys(k, c, n=2, h=0.8, rng=None):
    c = V(*c)
    blk(k, c.x - 0.08 * n - 0.03, c.y - 0.11, c.z, c.x + 0.08 * n + 0.03, c.y + 0.11, c.z + h * 0.55, BRICK)
    for i in range(n):
        x = c.x - 0.08 * (n - 1) + i * 0.16
        cyl(k, (x, c.y, c.z + h * 0.55), (x, c.y, c.z + h), 0.065, BRICK_D, sides=6, twist=0.4)
    smoke(k, (c.x, c.y, c.z + h + 0.1), n=2, s=0.1, rng=rng)


def leaded(k, face, plane, a0, a1, z, n, w=0.14, h=0.16):
    windows(k, face, plane, a0, a1, z, n, w, h, "t_window", frame=BEAM)


def oast(k, c, r=0.4, h=0.9):
    """A round brick kiln with a white conical cowl."""
    c = V(*c)
    cyl(k, c, c + V(0, 0, h), r, BRICK, sides=10)
    cone(k, c + V(0, 0, h), r + 0.05, r * 1.6, TILE, sides=10)
    cone(k, c + V(0, 0, h + r * 1.45), 0.12, 0.3, "t_white", sides=6)
    bx(k, c + V(-0.06, -0.07, h + r * 1.6 + 0.2), (0.04, 0.2, 0.12), "t_white")


@building(ERA, "homes")
def homes(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    if lvl == 1:
        timber(k, -0.6, -0.3, 0.55, 0.5, Z, 0.55)
        gable(k, -0.6, 0.55, -0.3, 0.5, Z + 0.55, 0.6, THATCH, end=PL, axis="x", over=0.12, thick=0.1)
        door(k, "f", -0.3, -0.2, 0.2, 0.36, "t_plank_dark", frame=BEAM, z=Z)
        leaded(k, "f", -0.3, 0.05, 0.45, Z + 0.22, 1)
        chimneys(k, (0.35, 0.15, Z + 0.4), 1, 1.05, rng)
        bush(k, (-0.75, -0.7, Z), 0.8, "t_leaf", "t_flower_red")
        fence(k, [(-0.9, -0.6), (0.9, -0.6)], h=0.18, col="t_plank")
    else:
        # brick ground floor, jettied timber upper floor(s), a steep tile gable to the street
        n = lvl - 1
        blk(k, -0.65, -0.35, Z, 0.6, 0.65, Z + 0.5, BRICK)
        leaded(k, "f", -0.35, -0.55, -0.05, Z + 0.18, 2)
        door(k, "f", -0.35, 0.3, 0.2, 0.38, "t_plank_dark", frame=BRICK_D, z=Z)
        z = Z + 0.5
        for i in range(n):
            j = 0.08 * (i + 1)
            timber(k, -0.65, -0.35 - j, 0.6 + j, 0.65, z, 0.48)
            bx(k, (0.0, -0.35 - j + 0.02, z + 0.02), (1.3 + j, 0.05, 0.05), BEAM)
            leaded(k, "f", -0.35 - j, -0.5, 0.5, z + 0.16, 3, 0.16, 0.18)
            leaded(k, "r", 0.6 + j, 0.0, 0.4, z + 0.16, 1, 0.14, 0.18)
            z += 0.48
        j = 0.08 * n
        gable(k, -0.65, 0.6 + j, -0.35 - j, 0.65, z, 0.7, TILE, end=PL, axis="y", over=0.08)
        on_wall(k, "f", -0.02 + j / 2, z + 0.1, 0.05, 0.5, BEAM, -0.35 - j - 0.08, depth=0.03)
        chimneys(k, (-0.4, 0.4, z - 0.2), 2 + (lvl == 3), 1.1, rng)
        if lvl == 3:
            # a side wing with a second gable and an oriel window
            timber(k, 0.15, 0.1, 0.9, 0.85, Z, 0.95)
            gable(k, 0.15, 0.9, 0.1, 0.85, Z + 0.95, 0.5, TILE, end=PL, axis="x", over=0.06)
            blk(k, 0.4, 0.02, Z + 0.55, 0.7, 0.12, Z + 0.85, "t_window")
            flag(k, (-0.8, -0.8, Z), 0.9, "t_cloth_red", w=0.24, fh=0.16)
        bush(k, (-0.8, -0.8, Z), 0.7, "t_leaf", "t_flower_red")


@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    # orchard rows on the left, the hop garden poles, the oast house and its barn on the right
    n = (4, 6, 8)[lvl - 1]
    for i in range(n):
        x, y = -1.55 + (i % 2) * 0.75, -1.5 + (i // 2) * 0.75
        tree(k, (x, y, Z), 0.75, rng, kind="blossom" if i % 3 == 0 else "round")
    barn_y1 = 1.85
    timber(k, 0.1, 0.6, 1.55, barn_y1, Z, 0.6)
    gable(k, 0.1, 1.55, 0.6, barn_y1, Z + 0.6, 0.55, THATCH, end=PL, axis="x", over=0.1, thick=0.1)
    door(k, "f", 0.6, 0.8, 0.4, 0.5, "t_plank_dark", frame=BEAM, z=Z)
    oast(k, (1.3, 0.25, Z), 0.42, 0.85)
    for i in range(lvl + 1):
        sack(k, (0.3 + i * 0.2, 0.25, Z), "t_hay")
    barrel(k, (0.5, -0.3, Z))
    if lvl >= 2:
        # cider barrels and a press, hop poles
        for i in range(3):
            barrel(k, (0.2 + i * 0.25, -0.7, Z), "t_plank", "t_iron")
        for i in range(4):
            for j in range(2):
                p = (0.4 + i * 0.35, -1.55 + j * 0.4, Z)
                pole(k, p, (p[0], p[1], Z + 0.75), 0.025, "t_log_dark")
                cyl(k, (p[0], p[1], Z + 0.25), (p[0], p[1], Z + 0.7), 0.07, "t_vine", sides=5)
    if lvl == 3:
        oast(k, (1.65, -0.5, Z), 0.36, 0.75)
        cart(k, (-0.2, 0.4, Z), rot=30, load=["t_hay", "t_crop"])


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_cobble")
    # the printing house: a long jettied timber range with a big shop window, paper drying on lines in the yard
    x0, x1, y0, y1 = -1.7, 0.9, 0.4, 1.7
    blk(k, x0, y0, Z, x1, y1, Z + 0.55, BRICK)
    blk(k, -1.3, y0 - 0.02, Z + 0.15, -0.3, y0 + 0.02, Z + 0.45, "t_window")
    door(k, "f", y0, 0.3, 0.24, 0.42, "t_plank_dark", frame=BRICK_D, z=Z)
    z = Z + 0.55
    floors = (1, 1, 2)[lvl - 1]
    for i in range(floors):
        timber(k, x0, y0 - 0.1, x1, y1, z, 0.5)
        leaded(k, "f", y0 - 0.1, x0 + 0.3, x1 - 0.3, z + 0.17, 4, 0.18, 0.18)
        z += 0.5
    gable(k, x0, x1, y0 - 0.1, y1, z, 0.6, TILE, end=PL, axis="x", over=0.08)
    chimneys(k, (0.5, 1.3, z - 0.2), 2, 1.0, rng)
    # the press in the yard and drying sheets
    blk(k, -0.6, -0.8, Z, 0.0, -0.4, Z + 0.3, "t_plank_dark")
    for x in (-0.55, -0.05):
        pole(k, (x, -0.6, Z + 0.3), (x, -0.6, Z + 0.95), 0.05, "t_log_dark")
    pole(k, (-0.6, -0.6, Z + 0.9), (0.0, -0.6, Z + 0.9), 0.05, "t_log_dark")
    pole(k, (-0.3, -0.6, Z + 0.4), (-0.3, -0.6, Z + 0.9), 0.04, "t_iron")
    pole(k, (-0.45, -0.6, Z + 0.75), (-0.15, -0.6, Z + 0.75), 0.03, "t_iron")
    for i in range(2 + lvl):
        crate(k, (1.2 + (i % 2) * 0.3, -0.3 - (i // 2) * 0.3, Z), 0.22, "t_plank")
    if lvl >= 2:
        for x in (-1.6, -0.9):
            pole(k, (x, -1.5, Z), (x, -1.5, Z + 0.7), 0.03, "t_log_dark")
        pole(k, (-1.6, -1.5, Z + 0.65), (-0.9, -1.5, Z + 0.65), 0.015, "t_log_dark")
        for i in range(4):
            bx(k, (-1.5 + i * 0.16, -1.5, Z + 0.55), (0.12, 0.01, 0.16), "t_cloth_white")
    if lvl == 3:
        # a hanging bookseller's sign and a cart of books
        pole(k, (x1, y0 - 0.1, Z + 1.3), (x1 + 0.3, y0 - 0.1, Z + 1.3), 0.03, "t_iron")
        bx(k, (x1 + 0.22, y0 - 0.1, Z + 1.1), (0.2, 0.03, 0.3), "t_cloth_red")
        cart(k, (0.6, -1.3, Z), rot=-20, load=["t_cloth_red", "t_cloth_blue", "t_plank"])


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_cobble")
    # the market hall: an upper timber room on open oak posts, a steep roof with a bell cupola
    x0, x1, y0, y1 = -1.2, 1.2, -0.6, (0.6, 0.9, 1.2)[lvl - 1]
    for x in [x0 + 0.1 + (x1 - x0 - 0.2) * i / 4 for i in range(5)]:
        for y in (y0 + 0.1, y1 - 0.1):
            blk(k, x - 0.06, y - 0.06, Z, x + 0.06, y + 0.06, Z + 0.55, "t_log_dark")
    for i in range(4):
        stall(k, (-0.75 + i * 0.5, (y0 + y1) / 2, Z), 0.35, 0.3, ["t_cloth_white", "t_cloth_red"],
              goods=("t_crop", "t_clay", "t_grape"), post="t_log_dark", top=0.3) if i % 2 == 0 else \
            sack(k, (-0.75 + i * 0.5, (y0 + y1) / 2, Z), "t_hay")
    timber(k, x0 - 0.05, y0 - 0.05, x1 + 0.05, y1 + 0.05, Z + 0.55, 0.55)
    leaded(k, "f", y0 - 0.05, x0 + 0.2, x1 - 0.2, Z + 0.72, 5)
    gable(k, x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, Z + 1.1, 0.65, TILE, end=PL, axis="x", over=0.1)
    cx = 0.0
    zc = Z + 1.1 + 0.6
    blk(k, cx - 0.15, -0.15 + (y0 + y1) / 2 - 0.0, zc - 0.1, cx + 0.15, 0.15 + (y0 + y1) / 2, zc + 0.3, "t_plank")
    cone(k, (cx, (y0 + y1) / 2, zc + 0.3), 0.2, 0.35, "t_copper", sides=6)
    flag(k, (cx, (y0 + y1) / 2, zc + 0.6), 0.25, "t_cloth_red", w=0.18, fh=0.12, pole_col="t_iron")
    for (x, y) in ((-1.6, -1.5), (1.6, -1.5)):
        barrel(k, (x, y, Z))
    if lvl == 1:
        cart(k, (1.4, 1.3, Z), rot=-40, load=["t_crop", "t_hay"])
    if lvl >= 2:
        stall(k, (-1.3, -1.4, Z), 0.7, 0.45, ["t_cloth_yel", "t_cloth_white"], goods=("t_crop", "t_flower_red"),
              post="t_log_dark", top=0.6)
        stall(k, (1.2, -1.45, Z), 0.7, 0.45, ["t_cloth_blue", "t_cloth_white"], goods=("t_clay", "t_grape"),
              post="t_log_dark", top=0.6)
    if lvl == 3:
        # the jettied inn at the back of the square with its sign
        timber(k, -1.85, 1.35, 0.4, 1.9, Z, 1.2)
        gable(k, -1.85, 0.4, 1.35, 1.9, Z + 1.2, 0.5, TILE, end=PL, axis="x", over=0.06)
        chimneys(k, (-1.5, 1.65, Z + 1.0), 3, 1.0, rng)
        tree(k, (1.5, 1.5, Z), 1.1, rng)


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_dirt")
    # a red-brick gatehouse with octagonal corner turrets and a musket drill yard behind a brick wall
    def gatehouse(z0, h):
        blk(k, -0.6, -1.85, z0, 0.6, -0.95, z0 + h, BRICK)
        for x in (-0.6, 0.6):
            cyl(k, (x, -1.85, z0), (x, -1.85, z0 + h + 0.35), 0.24, BRICK_D, sides=8)
            cone(k, (x, -1.85, z0 + h + 0.35), 0.26, 0.4, "t_copper_dark", sides=8)
        crenels(k, -0.6, -1.85, 0.6, -1.85, z0 + h, BRICK, w=0.12, h=0.12)
        on_wall(k, "f", 0, z0, 0.42, 0.62, "t_dark", -1.85)
        on_wall(k, "f", 0, z0 + h - 0.45, 0.35, 0.3, "t_window", -1.85)
        on_wall(k, "f", 0, z0 + 0.7, 0.3, 0.18, "t_stone_light", -1.85)
    h = (0.95, 1.2, 1.45)[lvl - 1]
    gatehouse(Z, h)
    for (x0, y0, x1, y1) in ((-1.85, -1.85, -0.6, -1.7), (0.6, -1.85, 1.85, -1.7), (1.7, -1.85, 1.85, 1.85),
                             (-1.85, 1.7, 1.85, 1.85), (-1.85, -1.85, -1.7, 1.85)):
        blk(k, x0, y0, Z, x1, y1, Z + 0.45, BRICK)
        blk(k, x0 - 0.02, y0 - 0.02, Z + 0.45, x1 + 0.02, y1 + 0.02, Z + 0.5, "t_stone_light")
    # pikes and musketeers' targets
    for i in range(3):
        cyl(k, (-1.0 + i * 0.5, 1.2, Z), (-1.0 + i * 0.5, 1.2, Z + 0.45), 0.16, "t_hay", sides=8)
        cyl(k, (-1.0 + i * 0.5, 1.17, Z + 0.3), (-1.0 + i * 0.5, 1.13, Z + 0.3), 0.07, "t_cloth_red", sides=8)
    for i in range(5):
        pole(k, (1.2 + i * 0.08, 0.6, Z), (1.25 + i * 0.08, 0.5, Z + 1.0), 0.02, "t_log_dark")
    if lvl >= 2:
        timber(k, 0.5, -0.4, 1.7, 1.0, Z, 0.55)
        gable(k, 0.5, 1.7, -0.4, 1.0, Z + 0.55, 0.45, TILE, end=PL, axis="y", over=0.06)
        for i in range(3):
            barrel(k, (-1.4, -0.9 + i * 0.28, Z), "t_tar", "t_iron")
    if lvl == 3:
        # a cannon on the drill ground and the royal standard
        cyl(k, (-0.7, -0.2, Z + 0.2), (0.0, -0.45, Z + 0.25), 0.08, "t_bronze", sides=8)
        for s in (-1, 1):
            cyl(k, (-0.45, -0.3 + s * 0.12, Z + 0.15), (-0.45, -0.3 + s * 0.16, Z + 0.15), 0.15, "t_plank_dark", sides=8)
        flag(k, (0, -1.4, Z + h), 0.8, "t_cloth_red", w=0.4, fh=0.26, pole_col="t_iron")


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    # the maypole: a tall striped pole, a flower crown, ribbons fanning out to the ground
    h = (1.3, 1.6, 1.9)[lvl - 1]
    pole(k, (0, 0, Z), (0, 0, Z + h), 0.05, "t_white")
    for i in range(int(h / 0.2)):
        cyl(k, (0, 0, Z + 0.1 + i * 0.2), (0, 0, Z + 0.16 + i * 0.2), 0.055, "t_cloth_red", sides=6)
    cyl(k, (0, 0, Z + h - 0.1), (0, 0, Z + h - 0.02), 0.16, "t_leaf", sides=8)
    cols = ("t_cloth_red", "t_cloth_blue", "t_cloth_yel", "t_cloth_white", "t_cloth_green", "t_cloth_purple")
    nr = (4, 6, 6)[lvl - 1]
    for i in range(nr):
        a = 2 * math.pi * i / nr + 0.3
        pole(k, (0, 0, Z + h - 0.08), (math.cos(a) * 0.75, math.sin(a) * 0.75, Z + 0.1), 0.015, cols[i % 6])
    flag(k, (0, 0, Z + h), 0.2, "t_cloth_red", w=0.18, fh=0.1, pole_col="t_white")
    if lvl >= 2:
        for (x, y) in ((-0.75, -0.7), (0.75, 0.7)):
            bush(k, (x, y, Z), 0.7, "t_leaf", "t_flower_yel")
    if lvl == 3:
        for i in range(3):
            barrel(k, (0.6 + i * 0.12, -0.75, Z), "t_plank", "t_iron")
        blk(k, -0.85, 0.2, Z, -0.45, 0.8, Z + 0.15, "t_plank")


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    """An octagonal red-brick plinth with a stone cap in a knot garden: clipped box hedges in a square, then a
    second ring, then gilded rails and banners."""
    pad(k, L, "t_grass_dark", col2="t_grass")
    r = (0.32, 0.36, 0.4)[lvl - 1]
    cyl(k, (0, 0, Z), (0, 0, Z + 0.1), r + 0.14, "t_stone", sides=8, twist=math.pi / 8)
    cyl(k, (0, 0, Z + 0.1), (0, 0, Z + 0.55), r, BRICK, sides=8, twist=math.pi / 8)
    for zz in (0.22, 0.38):
        cyl(k, (0, 0, Z + zz), (0, 0, Z + zz + 0.03), r + 0.005, BRICK_D, sides=8, twist=math.pi / 8)
    cyl(k, (0, 0, Z + 0.55), (0, 0, Z + 0.62), r + 0.05, "t_stone_light", sides=8, twist=math.pi / 8)
    on_wall(k, "f", 0, Z + 0.26, 0.18, 0.14, "t_gold", -r * 0.93)
    hw = 0.82
    for (x0, y0, x1, y1) in ((-hw, -hw, hw, -hw + 0.12), (hw - 0.12, -hw, hw, hw), (-hw, hw - 0.12, hw, hw),
                             (-hw, -hw, -hw + 0.12, hw)):
        if lvl == 1 and y0 > 0:
            continue
        blk(k, x0, y0, Z, x1, y1, Z + 0.14, "t_leaf_dark", bevel=0.3)
    if lvl >= 2:
        for (x, y) in ((-0.55, -0.55), (0.55, -0.55), (0.55, 0.55), (-0.55, 0.55)):
            cb(k, (x, y, Z + 0.12), (0.16, 0.16, 0.22), "t_leaf", bevel=0.45)
    if lvl == 3:
        flag(k, (-0.7, 0.7, Z), 1.3, "t_cloth_red", w=0.3, fh=0.2, pole_col="t_tar")
        flag(k, (0.7, -0.7, Z), 1.1, "t_cloth_blue", w=0.26, fh=0.18, pole_col="t_tar")
    k.meta["statue"] = (0, 0, Z + 0.62)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    """The Globe: a polygonal timber playhouse open to the sky, thatched, with the stage canopy ('the heavens') and a
    flag on its hut. L1 is the frame going up, L2 the finished house, L3 adds the tiring house, crowds' booths and
    a second flag tower."""
    pad(k, L, "t_grass_dark", col2="t_dirt")
    n, R, r, h = 16, 2.5, 1.65, 1.35 if lvl > 1 else 0.95
    pts = [(math.cos(2 * math.pi * i / n + math.pi / n), math.sin(2 * math.pi * i / n + math.pi / n)) for i in range(n)]
    v, f, c = [], [], []
    for i in range(n):
        (ax, ay), (bx_, by) = pts[i], pts[(i + 1) % n]
        b = len(v)
        for (x, y, z) in ((ax * R, ay * R, Z), (bx_ * R, by * R, Z), (bx_ * R, by * R, Z + h), (ax * R, ay * R, Z + h),
                          (ax * r, ay * r, Z), (bx_ * r, by * r, Z), (bx_ * r, by * r, Z + h), (ax * r, ay * r, Z + h)):
            v.append(V(x, y, z))
        f += [[b, b + 1, b + 2, b + 3], [b + 5, b + 4, b + 7, b + 6]]
        c += [PL, PL]
        if lvl > 1:
            # thatch ring roof
            v += [V(ax * (R + 0.12), ay * (R + 0.12), Z + h), V(bx_ * (R + 0.12), by * (R + 0.12), Z + h),
                  V(bx_ * (r - 0.05), by * (r - 0.05), Z + h + 0.45), V(ax * (r - 0.05), ay * (r - 0.05), Z + h + 0.45)]
            f.append([b + 8, b + 9, b + 10, b + 11])
            c.append(THATCH)
    add_faces(k, v, f, c)
    # timber framing on the outside: studs and two rails
    for i in range(n):
        ax, ay = pts[i]
        pole(k, (ax * (R + 0.02), ay * (R + 0.02), Z), (ax * (R + 0.02), ay * (R + 0.02), Z + h), 0.05, BEAM)
    for zz in (Z + h * 0.35, Z + h * 0.7):
        for i in range(n):
            (ax, ay), (bx_, by) = pts[i], pts[(i + 1) % n]
            pole(k, (ax * (R + 0.03), ay * (R + 0.03), zz), (bx_ * (R + 0.03), by * (R + 0.03), zz), 0.04, BEAM)
    blk(k, -r, -r, Z, r, r, Z + 0.02, "t_dirt")
    if lvl == 1:
        # scaffolding, a crane-ish sheerlegs, timber stacks
        for i in range(0, n, 2):
            ax, ay = pts[i]
            pole(k, (ax * (R + 0.2), ay * (R + 0.2), Z), (ax * (R + 0.2), ay * (R + 0.2), Z + h + 0.5), 0.03, "t_log")
        from town.lib import logs
        logs(k, (0.0, -0.4, Z), n=6, L=0.9)
        crate(k, (0.6, 0.3, Z), 0.25)
        return
    # the stage and its painted heavens on two columns, the tiring house behind
    blk(k, -0.8, 0.5, Z, 0.8, 1.6, Z + 0.35, "t_plank")
    for x in (-0.5, 0.5):
        cyl(k, (x, 0.65, Z + 0.35), (x, 0.65, Z + 1.3), 0.06, "t_marble", sides=8)
    blk(k, -0.8, 0.55, Z + 1.3, 0.8, 1.7, Z + 1.38, "t_paint_blue")
    gable(k, -0.85, 0.85, 0.55, 1.75, Z + 1.38, 0.35, THATCH, end=PL, axis="y", over=0.05)
    blk(k, -0.4, 1.95, Z + h, 0.4, 2.45, Z + h + 0.7, PL)
    gable(k, -0.45, 0.45, 1.95, 2.45, Z + h + 0.7, 0.3, TILE, end=PL, axis="y", over=0.05)
    flag(k, (0.0, 2.2, Z + h + 1.0), 0.8, "t_white", w=0.45, fh=0.28, pole_col="t_tar")
    for i in range(10):
        a = rng.uniform(-1.2, 1.2)
        cb(k, (a, rng.uniform(-0.9, 0.2), Z + 0.12), (0.12, 0.12, 0.2),
           rng.choice(["t_cloth_red", "t_cloth_blue", "t_cloth_green", "t_hide", "t_cloth_purple"]), bevel=0.4)
    on_wall(k, "f", 0, Z, 0.45, 0.65, "t_dark", -R * math.cos(math.pi / n) + 0.02)
    if lvl == 3:
        # a stair turret and the second flag, booths outside
        cyl(k, (2.0, -1.6, Z), (2.0, -1.6, Z + h + 0.6), 0.3, PL, sides=8)
        cone(k, (2.0, -1.6, Z + h + 0.6), 0.35, 0.5, TILE, sides=8)
        flag(k, (2.0, -1.6, Z + h + 1.05), 0.5, "t_cloth_red", w=0.3, fh=0.2, pole_col="t_tar")
        stall(k, (-2.2, -2.2, Z), 0.6, 0.4, ["t_cloth_yel", "t_cloth_red"], goods=("t_crop", "t_grape"),
              post="t_log_dark", top=0.55)
        stall(k, (2.3, 1.9, Z), 0.6, 0.4, ["t_cloth_blue", "t_cloth_white"], goods=("t_clay", "t_crop"),
              post="t_log_dark", top=0.55)
        for (x, y) in ((-2.6, 2.4), (2.6, -2.6)):
            tree(k, (x, y, Z), 1.0, rng)
