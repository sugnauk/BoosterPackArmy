"""Era 8, Napoleonic France: cream limestone ashlar, blue-grey zinc mansards with dormers, wrought-iron balconies,
tall shuttered windows, tricolour flags, plane trees, gilded eagles.
Signatures: homes = a Haussmann-style townhouse with a mansard; food = a boulangerie with a vineyard; workshop =
a cannon foundry with a furnace; market = a café on a boulevard and an iron-and-glass hall; barracks = the caserne
with a parade ground; decor = a fountain; wonder = the Arc de Triomphe."""
import math

from town.lib import (V, barrel, blk, building, bush, bx, car, cart, cb, cone, crate, cyl, door, dome, fence, field,
                      flag, gable, hip, mansard, on_wall, pad, pole, pot, quad2, sack, smoke, stall, stack, style, tree,
                      wgrid, windows, awning, column)

ERA = "napoleon"
style(ERA, pad="t_stone_light", road="boulevard")
Z = 0.05
LIME, LIME_D, ZINC, ZINC_D, IRON = "t_limestone", "t_limestone_dark", "t_slate", "t_slate_dark", "t_iron"
BLUE, WHITE, RED, GOLD = "t_paint_blue", "t_white", "t_paint_red", "t_gold"


def tricolour(k, base, h, w=0.36):
    base = V(*base)
    pole(k, base, base + V(0, 0, h), 0.025, IRON)
    for i, c in enumerate((BLUE, WHITE, RED)):
        bx(k, base + V(-0.03 - w / 6 - i * w / 3, 0, h - 0.12), (w / 3, 0.015, 0.22), c)
    cb(k, base + V(0, 0, h + 0.03), (0.05, 0.05, 0.06), GOLD, bevel=0.3)


def balcony(k, face, plane, a0, a1, z):
    """A wrought-iron balcony running along a wall."""
    if face == "f":
        blk(k, a0, plane - 0.1, z, a1, plane, z + 0.03, LIME_D)
        pole(k, (a0, plane - 0.1, z + 0.12), (a1, plane - 0.1, z + 0.12), 0.015, IRON)
        for i in range(int((a1 - a0) / 0.07) + 1):
            pole(k, (a0 + i * 0.07, plane - 0.1, z), (a0 + i * 0.07, plane - 0.1, z + 0.12), 0.008, IRON)
    else:
        blk(k, plane, a0, z, plane + 0.1, a1, z + 0.03, LIME_D)
        pole(k, (plane + 0.1, a0, z + 0.12), (plane + 0.1, a1, z + 0.12), 0.015, IRON)
        for i in range(int((a1 - a0) / 0.07) + 1):
            pole(k, (plane + 0.1, a0 + i * 0.07, z), (plane + 0.1, a0 + i * 0.07, z + 0.12), 0.008, IRON)


def tall_windows(k, face, plane, a0, a1, z, n, h=0.24, w=0.11, shutters=True):
    windows(k, face, plane, a0, a1, z, n, w, h, "t_window", frame=LIME_D)
    if shutters:
        for i in range(n):
            a = a0 + (a1 - a0) * (i + 0.5) / n
            for s in (-1, 1):
                on_wall(k, face, a + s * (w / 2 + 0.03), z, 0.04, h, "t_paint_green", plane, depth=0.03)


def plane_tree(k, c, s=1.0, rng=None):
    tree(k, c, s, rng)


@building(ERA, "homes")
def homes(k, lvl, rng, L):
    pad(k, L, "t_stone", col2="t_stone_light")
    # an ashlar town house: a rusticated ground floor with an arched door, iron balconies, a zinc mansard
    floors = (1, 2, 3)[lvl - 1]
    x0, x1, y0, y1 = -0.65, 0.65, -0.55, 0.65
    blk(k, x0, y0, Z, x1, y1, Z + 0.45, LIME_D)
    for z in (0.15, 0.3):
        on_wall(k, "f", 0, Z + z, x1 - x0, 0.02, LIME, y0, depth=0.04)
    door(k, "f", y0, -0.2, 0.22, 0.36, "t_paint_blue", frame=LIME, z=Z)
    tall_windows(k, "f", y0, 0.05, 0.6, Z + 0.1, 2, h=0.22, shutters=False)
    z = Z + 0.45
    for i in range(floors):
        blk(k, x0, y0, z, x1, y1, z + 0.42, LIME)
        tall_windows(k, "f", y0, x0 + 0.1, x1 - 0.1, z + 0.08, 3)
        tall_windows(k, "r", x1, y0 + 0.1, y1 - 0.1, z + 0.08, 3)
        if i == 0 or i == floors - 1:
            balcony(k, "f", y0, x0 + 0.05, x1 - 0.05, z + 0.05)
        z += 0.42
    blk(k, x0 - 0.04, y0 - 0.04, z, x1 + 0.04, y1 + 0.04, z + 0.05, LIME_D)
    mansard(k, x0, x1, y0, y1, z + 0.05, 0.42, ZINC, top=ZINC_D, inset=0.16, dormers=2, dormer_col=LIME)
    for x in (-0.4, 0.3):
        blk(k, x, 0.3, z + 0.3, x + 0.14, 0.5, z + 0.75, "t_terracotta_dark")
    if lvl >= 2:
        plane_tree(k, (0.8, -0.8, Z), 0.75, rng)
    if lvl == 3:
        tricolour(k, (-0.1, y0 - 0.12, Z + 0.45 + 0.42 + 0.1), 0.5)
        blk(k, -0.95, -0.95, Z, -0.4, -0.7, Z + 0.2, "t_stone_dark")
        awning(k, -0.65, 0.65, y0, Z + 0.4, 0.25, ["t_paint_red", "t_white"], n=5)


@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    # the boulangerie fronting the street, vine rows behind, a wine press and barrels
    for i in range((3, 5, 7)[lvl - 1]):
        y = -1.7 + i * 0.5
        if y > 1.8:
            break
        for j in range(6):
            x = -1.75 + j * 0.25
            pole(k, (x, y, Z), (x, y, Z + 0.35), 0.015, "t_log_dark")
            cb(k, (x, y, Z + 0.3), (0.22, 0.1, 0.2), "t_vine", bevel=0.4)
            if j % 2:
                cb(k, (x, y - 0.06, Z + 0.22), (0.05, 0.05, 0.07), "t_grape", bevel=0.4)
    x0, x1, y0, y1 = 0.2, 1.8, -1.6, -0.2
    blk(k, x0, y0, Z, x1, y1, Z + 0.6, LIME)
    on_wall(k, "f", 1.0, Z, 1.3, 0.45, "t_paint_blue", y0, depth=0.04)
    on_wall(k, "f", 0.75, Z + 0.06, 0.55, 0.32, "t_window_lit", y0, depth=0.05)
    door(k, "f", y0 - 0.01, 1.4, 0.2, 0.36, "t_paint_blue", frame=GOLD, z=Z)
    on_wall(k, "f", 1.0, Z + 0.47, 1.0, 0.1, GOLD, y0, depth=0.05)
    awning(k, x0 + 0.1, x1 - 0.1, y0, Z + 0.55, 0.3, ["t_paint_red", "t_white"], n=6)
    mansard(k, x0, x1, y0, y1, Z + 0.6, 0.4, ZINC, top=ZINC_D, dormers=2, dormer_col=LIME)
    blk(k, 1.4, -0.7, Z + 0.8, 1.6, -0.5, Z + 1.35, "t_brick")
    smoke(k, (1.5, -0.6, Z + 1.45), n=2, s=0.1, rng=rng)
    for i in range(lvl + 1):
        barrel(k, (0.4 + i * 0.27, 0.15, Z), "t_plank", IRON)
    if lvl >= 2:
        # a stone wine house with a tile roof
        blk(k, 0.4, 0.6, Z, 1.8, 1.8, Z + 0.55, "t_stone")
        gable(k, 0.4, 1.8, 0.6, 1.8, Z + 0.55, 0.45, "t_terracotta", end="t_stone", axis="x", over=0.08)
        door(k, "f", 0.6, 1.1, 0.4, 0.42, "t_plank_dark", frame=LIME_D, z=Z)
    if lvl == 3:
        cart(k, (-0.1, 0.0, Z), rot=60, load=["t_grape", "t_grape", "t_plank"])
        tricolour(k, (0.25, -0.2, Z), 1.4)


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, "t_stone", col2="t_dirt")
    # the foundry: a long ashlar hall with arched bays and roof vents, a reverberatory furnace stack, guns in the yard
    x0, x1, y0, y1 = -1.75, 0.8, 0.2, 1.75
    blk(k, x0, y0, Z, x1, y1, Z + 0.85, LIME)
    for i in range(4):
        a = x0 + 0.35 + i * 0.6
        on_wall(k, "f", a, Z, 0.32, 0.55, "t_dark", y0)
        cyl(k, (a, y0 - 0.01, Z + 0.55), (a, y0 + 0.02, Z + 0.55), 0.16, "t_dark", sides=10)
    bx(k, (-1.15, y0 - 0.01, Z + 0.15), (0.3, 0.02, 0.2), "glow_orange")
    hip(k, x0, x1, y0, y1, Z + 0.85, 0.45, ZINC, over=0.06, ridge=0.7)
    for i in range(3):
        blk(k, -1.3 + i * 0.7, 0.85, Z + 1.25, -1.1 + i * 0.7, 1.1, Z + 1.4, ZINC_D)
    stack(k, (1.3, 1.2, Z), 0.22, (1.8, 2.2, 2.6)[lvl - 1], col="t_brick", band="t_brick_dark", rng=rng)
    blk(k, 1.0, 0.8, Z, 1.6, 1.6, Z + 0.55, "t_brick")
    bx(k, (1.0, 1.2, Z + 0.2), (0.02, 0.25, 0.18), "glow_orange")
    n = (2, 3, 4)[lvl - 1]
    for i in range(n):
        c = (-1.4 + i * 0.65, -0.6, Z)
        cyl(k, (c[0] - 0.25, c[1], Z + 0.18), (c[0] + 0.3, c[1], Z + 0.22), 0.07, "t_bronze", r1=0.05, sides=8)
        for s in (-1, 1):
            cyl(k, (c[0] - 0.1, c[1] + s * 0.12, Z + 0.14), (c[0] - 0.1, c[1] + s * 0.16, Z + 0.14), 0.14, "t_plank_dark",
                sides=10)
    for i in range(lvl * 3):
        cb(k, (0.5 + (i % 3) * 0.12, -1.4 + (i // 3) * 0.12, Z + 0.05), (0.1, 0.1, 0.1), "t_iron", bevel=0.5)
    if lvl == 3:
        tricolour(k, (-1.7, 0.1, Z + 0.85), 0.8)
        stack(k, (0.3, 1.5, Z + 0.85), 0.14, 1.2, col="t_brick", band="t_brick_dark", rng=rng)


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, "t_stone", col2="t_stone_light")
    # the café: an ashlar corner building, awnings, café tables on the pavement; later the iron-and-glass hall
    x0, x1, y0, y1 = -1.8, -0.3, 0.3, 1.8
    h = (1.0, 1.4, 1.4)[lvl - 1]
    blk(k, x0, y0, Z, x1, y1, Z + h, LIME)
    on_wall(k, "f", (x0 + x1) / 2, Z, 1.3, 0.42, "t_window_lit", y0, depth=0.04)
    on_wall(k, "r", (y0 + y1) / 2, Z, 1.2, 0.42, "t_window_lit", x1, depth=0.04)
    awning(k, x0 + 0.05, x1 - 0.05, y0, Z + 0.5, 0.35, ["t_paint_red", "t_white"], n=6)
    tall_windows(k, "f", y0, x0 + 0.15, x1 - 0.15, Z + 0.62, 3)
    balcony(k, "f", y0, x0 + 0.1, x1 - 0.1, Z + 0.6)
    if h > 1.0:
        tall_windows(k, "f", y0, x0 + 0.15, x1 - 0.15, Z + 1.03, 3)
    mansard(k, x0, x1, y0, y1, Z + h, 0.4, ZINC, top=ZINC_D, dormers=2, dormer_col=LIME)
    for i in range(4):
        p = (-1.6 + (i % 2) * 0.55, -0.1 - (i // 2) * 0.45, Z)
        cyl(k, p, (p[0], p[1], Z + 0.22), 0.025, IRON, sides=4)
        cyl(k, (p[0], p[1], Z + 0.22), (p[0], p[1], Z + 0.24), 0.12, WHITE, sides=8)
        for s in (-1, 1):
            cb(k, (p[0] + s * 0.17, p[1], Z + 0.08), (0.08, 0.08, 0.16), "t_plank_dark", bevel=0.3)
    plane_tree(k, (-1.5, -1.5, Z), 0.9, rng)
    # a green Morris column with its posters, and a flower seller's cart
    cyl(k, (0.0, -1.5, Z), (0.0, -1.5, Z + 0.75), 0.17, "t_paint_green", sides=10)
    for i, c in enumerate(("t_cream", "t_paint_red", "t_paint_yel")):
        a = -2.4 + i * 0.5
        bx(k, (math.cos(a) * 0.175, -1.5 + math.sin(a) * 0.175, Z + 0.4), (0.12, 0.12, 0.25), c,
           rot=(0, 0, math.degrees(a)))
    dome(k, (0.0, -1.5, Z + 0.75), 0.19, "t_paint_green", sides=10, rings=2)
    cart(k, (-0.75, -1.45, Z), rot=0, load=["t_flower_red", "t_flower_yel", "t_white"])
    if lvl == 1:
        stall(k, (0.9, 0.9, Z), 0.8, 0.5, ["t_paint_blue", "t_white"], goods=("t_crop", "t_flower_red", "t_grape"),
              post=IRON, top=0.6)
        stall(k, (1.0, -0.7, Z), 0.8, 0.5, ["t_paint_red", "t_white"], goods=("t_crop", "t_clay"), post=IRON, top=0.6)
    if lvl >= 2:
        # les Halles: an iron frame pavilion with glass clerestory
        a0, a1, b0, b1 = 0.05, 1.85, -1.3, 1.85
        for x in (a0, (a0 + a1) / 2, a1):
            for y in (b0, (b0 + b1) / 2, b1):
                pole(k, (x, y, Z), (x, y, Z + 0.8), 0.04, "t_paint_green")
        blk(k, a0 - 0.05, b0 - 0.05, Z + 0.8, a1 + 0.05, b1 + 0.05, Z + 0.86, "t_paint_green")
        gable(k, a0 - 0.08, a1 + 0.08, b0 - 0.08, b1 + 0.08, Z + 0.86, 0.35, ZINC, end="t_glass", axis="y", over=0.05)
        blk(k, 0.75, b0, Z + 1.21, 1.15, b1, Z + 1.45, "t_glass")
        gable(k, 0.7, 1.2, b0, b1, Z + 1.45, 0.12, ZINC, axis="y", over=0.04)
        for i in range(4):
            stall(k, (0.5 + (i % 2) * 0.85, -0.6 + (i // 2) * 1.3, Z), 0.55, 0.35,
                  [("t_paint_red", "t_paint_blue", "t_paint_yel", "t_white")[i], "t_white"],
                  goods=("t_crop", "t_grape", "t_flower_red"), post=IRON, top=0.4)
    if lvl == 3:
        tricolour(k, (1.9, -1.4, Z), 1.5)
        dome(k, (-1.05, 1.05, Z + h + 0.4), 0.35, "t_copper", sides=10, rings=3)
        cyl(k, (-1.05, 1.05, Z + h + 0.75), (-1.05, 1.05, Z + h + 0.95), 0.06, GOLD, sides=6)


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, "t_stone", col2="t_dirt_light")
    # the caserne: an L of plain limestone wings round a parade ground, a pedimented centre, guardhouse and guns
    wings = [(-1.85, 0.6, 1.0, 1.85)]
    if lvl >= 2:
        wings.append((-1.85, -1.85, -1.0, 0.6))
    for (x0, y0, x1, y1) in wings:
        h = 0.9 if lvl < 3 else 1.25
        blk(k, x0, y0, Z, x1, y1, Z + h, LIME)
        if y1 - y0 < x1 - x0:
            tall_windows(k, "f", y0, x0 + 0.15, x1 - 0.15, Z + 0.15, 7, h=0.2, shutters=False)
            tall_windows(k, "f", y0, x0 + 0.15, x1 - 0.15, Z + 0.55, 7, h=0.2, shutters=False)
            if h > 1:
                tall_windows(k, "f", y0, x0 + 0.15, x1 - 0.15, Z + 0.92, 7, h=0.18, shutters=False)
        else:
            tall_windows(k, "r", x1, y0 + 0.15, y1 - 0.15, Z + 0.15, 4, h=0.2, shutters=False)
            tall_windows(k, "r", x1, y0 + 0.15, y1 - 0.15, Z + 0.55, 4, h=0.2, shutters=False)
        hip(k, x0, x1, y0, y1, Z + h, 0.4, ZINC, over=0.06, ridge=0.6)
    h = 0.9 if lvl < 3 else 1.25
    gable(k, -0.6, 0.2, 0.42, 0.62, Z + h - 0.25, 0.3, LIME, end=LIME, axis="x", over=0.04)
    on_wall(k, "f", -0.2, Z + h - 0.15, 0.2, 0.12, GOLD, 0.42, depth=0.04)
    door(k, "f", 0.6, -0.2, 0.3, 0.45, BLUE, frame=LIME_D, z=Z)
    # sentry box, gun line, flag
    blk(k, 1.4, -1.8, Z, 1.7, -1.5, Z + 0.55, BLUE)
    blk(k, 1.4, -1.8, Z, 1.7, -1.5, Z + 0.1, WHITE)
    gable(k, 1.36, 1.74, -1.84, -1.46, Z + 0.55, 0.15, "t_paint_red", axis="x", over=0.03)
    for i in range(lvl + 1):
        c = (0.2 + i * 0.45, -0.7, Z)
        cyl(k, (c[0], c[1] - 0.2, Z + 0.2), (c[0], c[1] + 0.35, Z + 0.24), 0.07, "t_bronze", r1=0.05, sides=8)
        for s in (-1, 1):
            cyl(k, (c[0] + s * 0.12, c[1], Z + 0.14), (c[0] + s * 0.16, c[1], Z + 0.14), 0.14, "t_plank_dark", sides=10)
    for i in range(6):
        cb(k, (-0.6 + (i % 3) * 0.12, -1.4 + (i // 3) * 0.12, Z + 0.05), (0.1, 0.1, 0.1), IRON, bevel=0.5)
    tricolour(k, (0.5, 0.45, Z + h), 0.8 if lvl < 3 else 1.1)


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, "t_stone", col2="t_stone_light")
    # a fountain: a stone basin with a tiered vase, jets, later gilded figures and a ring of lamps
    r = (0.45, 0.6, 0.72)[lvl - 1]
    cyl(k, (0, 0, Z), (0, 0, Z + 0.18), r, LIME_D, sides=14)
    cyl(k, (0, 0, Z + 0.15), (0, 0, Z + 0.16), r - 0.06, "t_water_light", sides=14)
    cyl(k, (0, 0, Z), (0, 0, Z + 0.55), 0.08, LIME, sides=8)
    cyl(k, (0, 0, Z + 0.55), (0, 0, Z + 0.6), 0.26, LIME, r1=0.3, sides=10)
    cyl(k, (0, 0, Z + 0.6), (0, 0, Z + 0.61), 0.25, "t_water_light", sides=10)
    cone(k, (0, 0, Z + 0.6), 0.06, 0.35, "t_foam", sides=6)
    if lvl >= 2:
        cyl(k, (0, 0, Z + 0.9), (0, 0, Z + 0.95), 0.14, LIME, sides=8)
        cb(k, (0, 0, Z + 1.05), (0.1, 0.1, 0.2), GOLD, bevel=0.4)
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            cb(k, (math.cos(a) * r * 0.75, math.sin(a) * r * 0.75, Z + 0.26), (0.1, 0.1, 0.16), GOLD, bevel=0.4)
    if lvl == 3:
        for (x, y) in ((-0.85, -0.85), (0.85, -0.85), (0.85, 0.85)):
            pole(k, (x, y, Z), (x, y, Z + 0.85), 0.025, IRON)
            cb(k, (x, y, Z + 0.9), (0.08, 0.08, 0.12), "glow_window", bevel=0.3)


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    """A round limestone drum on a square base, a gilded laurel band and bronze plaques; an iron railing with gilt
    finials, then a tricolour and a box hedge."""
    pad(k, L, "t_stone", col2="t_stone_light")
    w = (0.4, 0.44, 0.48)[lvl - 1]
    blk(k, -w, -w, Z, w, w, Z + 0.14, LIME_D)
    blk(k, -w + 0.04, -w + 0.04, Z + 0.14, w - 0.04, w - 0.04, Z + 0.22, LIME)
    r = w - 0.1
    cyl(k, (0, 0, Z + 0.22), (0, 0, Z + 0.72), r, LIME, sides=14)
    cyl(k, (0, 0, Z + 0.56), (0, 0, Z + 0.62), r + 0.015, GOLD, sides=14)
    cyl(k, (0, 0, Z + 0.72), (0, 0, Z + 0.8), r + 0.06, LIME_D, sides=14)
    on_wall(k, "f", 0, Z + 0.3, 0.22, 0.18, "t_bronze", -r * 0.97, depth=0.04)
    on_wall(k, "r", 0, Z + 0.3, 0.22, 0.18, "t_bronze", r * 0.97, depth=0.04)
    if lvl >= 2:
        fence(k, [(-0.8, -0.8), (0.8, -0.8), (0.8, 0.8)], h=0.25, col=IRON, rails=1)
        for (x, y) in ((-0.8, -0.8), (0.8, -0.8), (0.8, 0.8)):
            cb(k, (x, y, Z + 0.3), (0.06, 0.06, 0.08), GOLD, bevel=0.4)
    if lvl == 3:
        tricolour(k, (-0.75, 0.75, Z), 1.4)
        bush(k, (0.6, 0.6, Z), 0.6, "t_leaf_dark", "t_leaf")
    k.meta["statue"] = (0, 0, Z + 0.8)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    """The Arc de Triomphe in its circle of avenues: L1 the arch up to the impost with scaffolding, L2 the full arch
    with the attic, L3 gilded reliefs, a giant tricolour hung under the vault, the eternal flame, plane trees."""
    pad(k, L, "t_grass_dark", col2="t_grass")
    cyl(k, (0, 0, Z), (0, 0, Z + 0.03), 2.6, "t_stone_light", sides=24)
    for i in range(12):
        a = 2 * math.pi * i / 12
        bx(k, (math.cos(a) * 2.2, math.sin(a) * 2.2, Z + 0.035), (0.6, 0.06, 0.01), "t_stone", rot=(0, 0, math.degrees(a) + 90))
    W, D, R, SPR = 1.85, 0.95, 1.1, 0.8
    H = (1.4, 2.55, 2.55)[lvl - 1]
    # the four piers, split by the small side arches
    top = min(H, SPR + R + 0.05)
    for sx in (-1, 1):
        xa, xb = (-W, -R) if sx < 0 else (R, W)
        for (ya, yb) in ((-D, -0.3), (0.3, D)):
            blk(k, xa, ya, Z, xb, yb, Z + top, LIME)
        if lvl > 1:
            blk(k, xa, -0.3, Z + 1.05, xb, 0.3, Z + top, LIME)
    if lvl == 1:
        for x in (-2.1, -1.0, 0.0, 1.0, 2.1):
            for y in (-1.2, 1.2):
                pole(k, (x, y, Z), (x, y, Z + 1.9), 0.03, "t_log")
        for z in (0.7, 1.4, 1.85):
            pole(k, (-2.1, -1.2, Z + z), (2.1, -1.2, Z + z), 0.03, "t_log")
            pole(k, (2.1, -1.2, Z + z), (2.1, 1.2, Z + z), 0.03, "t_log")
        for i in range(5):
            cb(k, (-2.3 + i * 0.25, -2.0, Z + 0.1), (0.22, 0.22, 0.18), LIME, bevel=0.1)
        return
    # the great arch: voussoir slices filling between the semicircle and the attic
    n = 14
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        xs = sorted((math.cos(a0) * R, math.cos(a1) * R))
        zb = SPR + min(math.sin(a0), math.sin(a1)) * R
        blk(k, xs[0], -D, Z + zb, xs[1], D, Z + SPR + R + 0.06, LIME)
    blk(k, -W, -D, Z + SPR + R + 0.05, W, D, Z + H, LIME)
    for z in (Z + SPR + R + 0.05, Z + H - 0.05):
        blk(k, -W - 0.06, -D - 0.06, z, W + 0.06, D + 0.06, z + 0.07, LIME_D)
    for x in (-1.55, -0.6, 0.6, 1.55):
        on_wall(k, "f", x, Z + 2.1, 0.28, 0.25, "t_limestone_dark", -D, depth=0.04)
    for (sx, face, plane) in ((-1, "f", -D), (1, "f", -D)):
        on_wall(k, face, sx * 1.23, Z + 0.5, 0.45, 0.7, LIME_D, plane, depth=0.05)
    on_wall(k, "r", 0, Z + 1.2, 0.6, 0.45, LIME_D, W, depth=0.05)
    if lvl == 3:
        for sx in (-1, 1):
            on_wall(k, "f", sx * 1.48, Z + 0.7, 0.36, 0.7, GOLD, -D, depth=0.06)
        on_wall(k, "f", 0, Z + 2.02, 3.4, 0.06, GOLD, -D - 0.06, depth=0.04)
        for i, c in enumerate((BLUE, WHITE, RED)):
            bx(k, (-0.3 + i * 0.3, 0, Z + 1.35), (0.3, 0.02, 0.5), c)
        brazier(k, (0, 0, Z), 0.15)
        for (x, y) in ((-2.6, 2.6), (2.6, -2.6), (-2.6, -2.6), (2.6, 2.6)):
            tree(k, (x, y, Z), 1.0, rng)
        tricolour(k, (W - 0.1, -D + 0.1, Z + H), 0.8)
        tricolour(k, (-W + 0.1, D - 0.1, Z + H), 0.8)


from town.lib import brazier  # noqa: E402
