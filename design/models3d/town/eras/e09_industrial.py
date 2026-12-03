"""Era 9, the Industrial age: soot-dark red brick, blue slate, cast iron and glass, chimney stacks everywhere,
gas lamps glowing, smoke over everything, rails and riveted steel.
Signatures: homes = a brick terrace with chimney pots; food = a cannery with grain silos and a rail siding;
workshop = a sawtooth-roofed mill with tall stacks; market = a department store with a clock and plate glass;
barracks = a castellated brick armoury (drill hall); decor = a bandstand and gas lamps; wonder = the railway
terminus with a steam locomotive."""
import math

from town.lib import (V, add_faces, barrel, blk, building, bush, bx, car, cart, cb, cone, crate, cyl, door, dome, flag,
                      gable, hip, on_wall, pad, pole, quad2, sack, sawtooth, smoke, stack, style, tree, wgrid, windows,
                      crenels, sign, awning)

ERA = "industrial"
style(ERA, pad="t_stone_dark", road="macadam")
Z = 0.05
BR, BR_D, BR_L, SLATE, IRON, GLASS = "t_brick", "t_brick_dark", "t_brick_light", "t_slate", "t_iron", "t_glass"
STONE = "t_stone_light"


def gas_lamp(k, c, h=0.75):
    c = V(*c)
    pole(k, c, c + V(0, 0, h), 0.025, "t_black")
    cb(k, c + V(0, 0, h + 0.06), (0.09, 0.09, 0.12), "glow_window", bevel=0.2)
    cone(k, c + V(0, 0, h + 0.12), 0.08, 0.07, "t_black", sides=4, twist=math.pi / 4)


def rails(k, x0, x1, y, z=Z):
    blk(k, x0, y - 0.2, z, x1, y + 0.2, z + 0.03, "t_stone_dark")
    for i in range(int((x1 - x0) / 0.15)):
        bx(k, (x0 + 0.07 + i * 0.15, y, z + 0.04), (0.05, 0.36, 0.02), "t_plank_dark")
    for s in (-1, 1):
        bx(k, ((x0 + x1) / 2, y + s * 0.11, z + 0.06), (x1 - x0, 0.025, 0.025), "t_iron_light")


def loco(k, c, s=1.0, col="t_paint_green", axis="x"):
    """A little steam locomotive with a tender, facing -X."""
    c = V(*c)
    def p(x, y, z):
        return c + (V(x, y, z) if axis == "x" else V(-y, x, z)) * s
    sz = (lambda a, b, z: (a, b, z)) if axis == "x" else (lambda a, b, z: (b, a, z))
    cyl(k, p(-0.55, 0, 0.3), p(0.15, 0, 0.3), 0.17 * s, col, sides=10)
    cyl(k, p(-0.58, 0, 0.3), p(-0.55, 0, 0.3), 0.15 * s, "t_black", sides=10)
    cyl(k, p(-0.42, 0, 0.42), p(-0.42, 0, 0.68), 0.06 * s, "t_black", r1=0.08 * s, sides=8)
    dome(k, p(-0.15, 0, 0.45), 0.07 * s, "t_gold", sides=8, rings=2)
    bx(k, p(0.3, 0, 0.42), sz(0.32 * s, 0.38 * s, 0.42 * s), col)
    bx(k, p(0.3, 0, 0.66), sz(0.38 * s, 0.44 * s, 0.05 * s), "t_black")
    on_wall(k, "f" if axis == "x" else "l", p(0.3, 0, 0).x if axis == "x" else p(0.3, 0, 0).y, c.z + 0.4 * s,
            0.14 * s, 0.12 * s, "glow_window", p(0, -0.19, 0).y if axis == "x" else p(0, -0.19, 0).x, depth=0.02)
    bx(k, p(-0.2, 0, 0.12), sz(0.95 * s, 0.32 * s, 0.1 * s), "t_black")
    for x in (-0.4, -0.1, 0.2):
        for y in (-0.17, 0.17):
            cyl(k, p(x, y - 0.02, 0.12), p(x, y + 0.02, 0.12), 0.11 * s, "t_paint_red", sides=10)
    bx(k, p(0.75, 0, 0.25), sz(0.45 * s, 0.36 * s, 0.3 * s), col)
    bx(k, p(0.75, 0, 0.42), sz(0.4 * s, 0.3 * s, 0.06 * s), "t_black")
    smoke(k, p(-0.42, 0, 0.85), n=4, s=0.13 * s, drift=(0.15, 0.03))


def clock(k, face, plane, a, z, r=0.14):
    if face == "f":
        cyl(k, (a, plane, z), (a, plane - 0.03, z), r, "t_cream", sides=12)
        cyl(k, (a, plane - 0.03, z), (a, plane - 0.035, z), r * 0.15, "t_black", sides=6)
        bx(k, (a, plane - 0.035, z + r * 0.35), (0.015, 0.01, r * 0.7), "t_black")
    else:
        cyl(k, (plane, a, z), (plane + 0.03, a, z), r, "t_cream", sides=12)
        bx(k, (plane + 0.035, a, z + r * 0.35), (0.01, 0.015, r * 0.7), "t_black")


@building(ERA, "homes")
def homes(k, lvl, rng, L):
    pad(k, L, "t_stone_dark", col2="t_stone")
    # a row of brick terrace houses, front doors to the street; more storeys and bay windows as it grows
    n = (2, 2, 3)[lvl - 1]
    floors = (1, 2, 3)[lvl - 1]
    x0, x1, y0, y1 = -0.8, 0.75, -0.5, 0.6
    h = 0.4 * floors + 0.15
    blk(k, x0, y0, Z, x1, y1, Z + h, BR)
    w = (x1 - x0) / n
    for i in range(n):
        a = x0 + w * (i + 0.5)
        door(k, "f", y0, a - w * 0.25, 0.14, 0.3, ("t_paint_green", "t_paint_red", "t_paint_blue")[i], frame=STONE, z=Z)
        for f in range(floors):
            windows(k, "f", y0, a, a + w * 0.4, Z + 0.12 + f * 0.4, 1, 0.12, 0.2, "t_window_lit" if (i + f) % 2 else "t_window",
                    frame=STONE, sill=STONE)
            if f > 0:
                windows(k, "f", y0, a - w * 0.4, a, Z + 0.12 + f * 0.4, 1, 0.1, 0.2, "t_window", frame=STONE, sill=STONE)
        if i < n:
            on_wall(k, "f", x0 + w * i, Z, 0.04, h, BR_D, y0, depth=0.04)
    windows(k, "r", x1, y0 + 0.15, y1 - 0.15, Z + 0.15, 2, 0.12, 0.2, "t_window", frame=STONE)
    on_wall(k, "f", 0, Z + h - 0.06, x1 - x0, 0.06, STONE, y0, depth=0.04)
    gable(k, x0, x1, y0, y1, Z + h, 0.38, SLATE, end=BR, axis="x", over=0.05)
    for i in range(n + 1):
        x = x0 + w * i
        x = min(max(x, x0 + 0.1), x1 - 0.1)
        blk(k, x - 0.1, 0.0, Z + h + 0.1, x + 0.1, 0.18, Z + h + 0.5, BR_D)
        for d in (-0.04, 0.04):
            cyl(k, (x + d, 0.09, Z + h + 0.5), (x + d, 0.09, Z + h + 0.62), 0.03, "t_terracotta", sides=6)
    smoke(k, (x0 + 0.1, 0.09, Z + h + 0.75), n=2, s=0.1, rng=rng)
    gas_lamp(k, (0.85, -0.8, Z))
    if lvl == 3:
        blk(k, x0 + 0.05, y0 - 0.15, Z, x0 + 0.45, y0, Z + 0.45, BR)
        on_wall(k, "f", x0 + 0.25, Z + 0.15, 0.3, 0.22, "t_window_lit", y0 - 0.15)
        bx(k, (x0 + 0.25, y0 - 0.08, Z + 0.47), (0.44, 0.2, 0.04), SLATE)


@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, "t_stone_dark", col2="t_stone")
    # a brick cannery with a loading bay, corrugated grain silos, a rail siding with wagons
    rails(k, -1.9, 1.9, -1.55)
    x0, x1, y0, y1 = -1.75, 0.4, -0.95, 0.6
    blk(k, x0, y0, Z, x1, y1, Z + 0.85, BR)
    wgrid(k, "f", y0, x0 + 0.15, x1 - 0.15, Z + 0.1, Z + 0.8, 5, 2, 0.12, 0.2, "t_window_lit", frame=STONE)
    on_wall(k, "f", -0.4, Z + 0.55, 1.4, 0.15, "t_cream", y0, depth=0.05)
    for i in range(5):
        on_wall(k, "f", -0.95 + i * 0.32, Z + 0.58, 0.18, 0.09, "t_paint_red", y0, depth=0.06)
    gable(k, x0, x1, y0, y1, Z + 0.85, 0.35, SLATE, end=BR, axis="x", over=0.05)
    stack(k, (-1.4, 0.3, Z + 0.85), 0.12, 1.1, rng=rng)
    n = (2, 3, 4)[lvl - 1]
    for i in range(n):
        c = (0.85 + (i % 2) * 0.65, 0.0 + (i // 2) * 0.75, Z)
        cyl(k, c, (c[0], c[1], Z + 1.35), 0.3, "t_iron_light", sides=12)
        for z in (0.3, 0.65, 1.0):
            cyl(k, (c[0], c[1], Z + z), (c[0], c[1], Z + z + 0.03), 0.31, "t_iron", sides=12)
        cone(k, (c[0], c[1], Z + 1.35), 0.32, 0.22, IRON, sides=12)
    pole(k, (0.85, 0.0, Z + 1.6), (0.45, 0.0, Z + 0.85), 0.04, IRON)
    for i in range(lvl):
        x = -1.2 + i * 0.85
        bx(k, (x, -1.55, Z + 0.25), (0.7, 0.3, 0.3), ("t_paint_red", "t_plank_dark", "t_paint_green")[i])
        for d in (-0.22, 0.22):
            for s in (-0.12, 0.12):
                cyl(k, (x + d, -1.55 + s - 0.02, Z + 0.1), (x + d, -1.55 + s + 0.02, Z + 0.1), 0.06, "t_black", sides=8)
    for i in range(2 + lvl):
        crate(k, (0.0 + i * 0.25, -1.15, Z), 0.2)
    if lvl == 3:
        loco(k, (1.3, -1.55, Z), 0.8)


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, "t_stone_dark", col2="t_stone")
    # the mill: a long brick shed under a glazed sawtooth roof, an engine house, and the stacks that grow with it
    x0, x1, y0, y1 = -1.8, 0.9, -0.6, 1.6
    blk(k, x0, y0, Z, x1, y1, Z + 0.75, BR)
    wgrid(k, "f", y0, x0 + 0.15, x1 - 0.15, Z + 0.1, Z + 0.7, 7, 1, 0.16, 0.36, "t_window_lit", frame=STONE)
    wgrid(k, "r", x1, y0 + 0.15, y1 - 0.15, Z + 0.1, Z + 0.7, 5, 1, 0.16, 0.36, "t_window_lit", frame=STONE)
    sawtooth(k, x0, x1, y0, y1, Z + 0.75, (5, 6, 6)[lvl - 1], 0.4, SLATE, glass=GLASS)
    on_wall(k, "f", -0.4, Z + 0.62, 1.6, 0.12, "t_cream", y0, depth=0.05)
    # engine house with a tall arched window
    blk(k, 1.05, 0.5, Z, 1.8, 1.6, Z + 1.15, BR_L)
    on_wall(k, "f", 1.42, Z + 0.2, 0.25, 0.65, "t_window_lit", 0.5)
    gable(k, 1.05, 1.8, 0.5, 1.6, Z + 1.15, 0.3, SLATE, end=BR_L, axis="y", over=0.05)
    hs = (2.2, 2.7, 3.0)[lvl - 1]
    stack(k, (1.45, -0.6, Z), 0.24, hs, rng=rng)
    if lvl >= 2:
        stack(k, (-1.5, 1.35, Z + 0.75), 0.16, 1.5, rng=rng)
    if lvl == 3:
        stack(k, (-0.3, 1.35, Z + 0.75), 0.16, 1.8, rng=rng)
        blk(k, -1.4, -1.85, Z, -0.2, -1.1, Z + 0.4, "t_iron")
        cyl(k, (-1.2, -1.45, Z + 0.4), (-0.4, -1.45, Z + 0.4), 0.22, IRON, sides=10)
    for i in range(2 + lvl):
        barrel(k, (0.3 + (i % 3) * 0.25, -1.1 - (i // 3) * 0.3, Z), "t_iron_light", "t_iron")
    cart(k, (1.2, -1.5, Z), rot=0, load=["t_rock_dark", "t_rock_dark"])


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, "t_stone_dark", col2="t_stone_light")
    # the department store: plate-glass ground floor, stone-dressed brick above, a corner clock turret
    x0, x1, y0, y1 = -1.75, 1.0, -0.6, 1.75
    floors = (2, 3, 4)[lvl - 1]
    h = 0.5 + floors * 0.38
    blk(k, x0, y0, Z, x1, y1, Z + h, BR)
    blk(k, x0, y0, Z, x1, y1, Z + 0.5, STONE)
    on_wall(k, "f", (x0 + x1) / 2, Z + 0.05, x1 - x0 - 0.3, 0.38, "t_window_lit", y0, depth=0.04)
    on_wall(k, "r", (y0 + y1) / 2, Z + 0.05, y1 - y0 - 0.3, 0.38, "t_window_lit", x1, depth=0.04)
    awning(k, x0 + 0.1, x1 - 0.1, y0, Z + 0.48, 0.3, ["t_paint_green", "t_cream"], n=8)
    wgrid(k, "f", y0, x0 + 0.15, x1 - 0.15, Z + 0.55, Z + h - 0.05, 7, floors, 0.14, 0.22, "t_window", frame=STONE)
    wgrid(k, "r", x1, y0 + 0.15, y1 - 0.15, Z + 0.55, Z + h - 0.05, 6, floors, 0.14, 0.22, "t_window", frame=STONE)
    blk(k, x0 - 0.05, y0 - 0.05, Z + h, x1 + 0.05, y1 + 0.05, Z + h + 0.08, STONE)
    sign(k, "f", y0, -0.4, Z + h - 0.3, 1.4, 0.18, "t_black", text_col="t_gold")
    hip(k, x0, x1, y0, y1, Z + h + 0.08, 0.3, SLATE, over=0.02, ridge=0.6)
    # the corner clock turret
    cx, cy = x1 - 0.25, y0 + 0.25
    blk(k, cx - 0.3, cy - 0.3, Z + h, cx + 0.3, cy + 0.3, Z + h + 0.55, STONE)
    clock(k, "f", cy - 0.31, cx, Z + h + 0.3)
    clock(k, "r", cx + 0.31, cy, Z + h + 0.3)
    dome(k, (cx, cy, Z + h + 0.55), 0.32, "t_copper", sides=10, rings=3)
    pole(k, (cx, cy, Z + h + 0.85), (cx, cy, Z + h + 1.15), 0.02, "t_gold")
    gas_lamp(k, (-1.6, -1.6, Z))
    gas_lamp(k, (1.6, -1.6, Z))
    if lvl == 1:
        cart(k, (1.4, 0.2, Z), rot=90, load=["t_crop", "t_cloth_red"])
    if lvl >= 2:
        car(k, (0.6, -1.3, Z), "t_black", rot=0, s=1.2)
    if lvl == 3:
        flag(k, (x0 + 0.2, y0 + 0.2, Z + h + 0.08), 0.7, "t_cloth_red", w=0.35, fh=0.22, pole_col="t_black")


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, "t_stone_dark", col2="t_dirt_light")
    # the armoury drill hall: castellated brick, a big arched door, a barrel-vaulted iron roof, corner towers
    x0, x1, y0, y1 = -1.6, 1.0, -0.4, 1.7
    blk(k, x0, y0, Z, x1, y1, Z + 0.95, BR)
    n = 10
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        r = (x1 - x0) / 2
        cxm = (x0 + x1) / 2
        add_faces(k, [V(cxm + math.cos(a0) * r, y0, Z + 0.95 + math.sin(a0) * 0.6),
                      V(cxm + math.cos(a1) * r, y0, Z + 0.95 + math.sin(a1) * 0.6),
                      V(cxm + math.cos(a1) * r, y1, Z + 0.95 + math.sin(a1) * 0.6),
                      V(cxm + math.cos(a0) * r, y1, Z + 0.95 + math.sin(a0) * 0.6)], [[0, 1, 2, 3]],
                  [GLASS if i in (4, 5) else "t_iron"])
    on_wall(k, "f", -0.3, Z, 0.6, 0.65, "t_dark", y0)
    cyl(k, (-0.3, y0 - 0.01, Z + 0.65), (-0.3, y0 + 0.02, Z + 0.65), 0.3, "t_dark", sides=12)
    wgrid(k, "r", x1, y0 + 0.2, y1 - 0.2, Z + 0.25, Z + 0.85, 5, 1, 0.1, 0.3, "t_window_lit", frame=STONE)
    th = (1.4, 1.7, 2.0)[lvl - 1]
    for (cx, cy) in ((x0, y0), (x1, y0)) if lvl >= 2 else ((x1, y0),):
        blk(k, cx - 0.28, cy - 0.28, Z, cx + 0.28, cy + 0.28, Z + th, BR_D)
        crenels(k, cx - 0.28, cy - 0.28, cx + 0.28, cy - 0.28, Z + th, BR_D, w=0.1, h=0.12)
        crenels(k, cx + 0.28, cy - 0.28, cx + 0.28, cy + 0.28, Z + th, BR_D, w=0.1, h=0.12)
        windows(k, "f", cy - 0.28, cx - 0.1, cx + 0.1, Z + th - 0.5, 1, 0.08, 0.25, "t_black")
    flag(k, (x1, y0, Z + th + 0.1), 0.7, "t_cloth_red", w=0.36, fh=0.22, pole_col="t_black")
    # drill yard: a field gun, a rifle rack
    cyl(k, (0.3, -1.3, Z + 0.2), (0.9, -1.4, Z + 0.22), 0.06, "t_iron", sides=8)
    for s in (-1, 1):
        cyl(k, (0.45, -1.3 + s * 0.15, Z + 0.15), (0.45, -1.3 + s * 0.19, Z + 0.15), 0.15, "t_plank_dark", sides=10)
    for i in range(6):
        pole(k, (-1.4 + i * 0.07, -1.2, Z), (-1.4 + i * 0.07, -1.25, Z + 0.45), 0.012, "t_black")
    if lvl == 3:
        for i in range(4):
            cb(k, (-1.0 + i * 0.25, -1.7, Z + 0.18), (0.1, 0.1, 0.3), "t_paint_red", bevel=0.3)
            cb(k, (-1.0 + i * 0.25, -1.7, Z + 0.38), (0.08, 0.08, 0.1), "t_black", bevel=0.3)


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, "t_stone_dark", col2="t_grass")
    # a cast-iron bandstand with gas lamps around it; it gains a roof crest and flower beds
    r = (0.45, 0.55, 0.6)[lvl - 1]
    cyl(k, (0, 0, Z), (0, 0, Z + 0.15), r + 0.05, STONE, sides=8)
    for i in range(8):
        a = 2 * math.pi * i / 8
        pole(k, (math.cos(a) * r, math.sin(a) * r, Z + 0.15), (math.cos(a) * r, math.sin(a) * r, Z + 0.75), 0.02,
             "t_paint_green")
    cone(k, (0, 0, Z + 0.75), r + 0.12, 0.35, "t_paint_red" if lvl > 1 else "t_paint_green", sides=8)
    cyl(k, (0, 0, Z + 0.72), (0, 0, Z + 0.77), r + 0.1, "t_cream", sides=8)
    gas_lamp(k, (-0.8, -0.8, Z))
    if lvl >= 2:
        gas_lamp(k, (0.8, -0.8, Z))
        pole(k, (0, 0, Z + 1.1), (0, 0, Z + 1.3), 0.02, "t_gold")
    if lvl == 3:
        for (x, y) in ((-0.75, 0.6), (0.75, 0.6), (0.6, -0.4)):
            bush(k, (x, y, Z), 0.6, "t_leaf", "t_flower_red")
        gas_lamp(k, (0.8, 0.8, Z))


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    pad(k, L, "t_stone_dark", col2="t_stone")
    # a granite pedestal with bronze plaques; railings and gas lamps as it grows
    w = (0.3, 0.33, 0.36)[lvl - 1]
    blk(k, -w - 0.15, -w - 0.15, Z, w + 0.15, w + 0.15, Z + 0.15, "t_granite")
    blk(k, -w, -w, Z + 0.15, w, w, Z + 0.75, "t_granite")
    blk(k, -w - 0.05, -w - 0.05, Z + 0.75, w + 0.05, w + 0.05, Z + 0.82, "t_stone_dark")
    on_wall(k, "f", 0, Z + 0.35, 0.3, 0.22, "t_bronze", -w, depth=0.04)
    if lvl >= 2:
        for (x, y) in ((-0.8, -0.8), (0.8, 0.8)):
            gas_lamp(k, (x, y, Z), 0.85)
    if lvl == 3:
        from town.lib import fence
        fence(k, [(-0.65, -0.65), (0.65, -0.65), (0.65, 0.65)], h=0.25, col="t_black", rails=1)
        gas_lamp(k, (0.8, -0.8, Z), 0.85)
    k.meta["statue"] = (0, 0, Z + 0.82)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    """The railway terminus: a brick head house with a clock tower, an iron-and-glass train shed behind, platforms
    and a locomotive steaming out. L1 a single shed and a short platform, L2 the head house and second track, L3 the
    clock tower, a second train, more smoke."""
    pad(k, L, "t_stone_dark", col2="t_stone")
    # train shed: an arched iron roof over tracks running along Y
    x0, x1, y0, y1 = -1.6, 1.6 if lvl > 1 else 0.4, -0.6, 2.85
    for x in ((-0.8, 0.8) if lvl > 1 else (-0.6,)):
        rails(k, x0, x1, 0, Z) if False else None
    for xt in ((-0.75, 0.75) if lvl > 1 else (-0.6,)):
        blk(k, xt - 0.2, -2.9, Z, xt + 0.2, 2.9, Z + 0.03, "t_stone_dark")
        for i in range(38):
            bx(k, (xt, -2.85 + i * 0.15, Z + 0.04), (0.36, 0.05, 0.02), "t_plank_dark")
        for s in (-1, 1):
            bx(k, (xt + s * 0.11, 0, Z + 0.06), (0.025, 5.8, 0.025), "t_iron_light")
    blk(k, x0 + 0.05, y0, Z, x0 + 0.5, y1, Z + 0.15, STONE)
    n = 12
    r = (x1 - x0) / 2
    cxm = (x0 + x1) / 2
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        add_faces(k, [V(cxm + math.cos(a0) * r, y0, Z + 1.0 + math.sin(a0) * r * 0.7),
                      V(cxm + math.cos(a1) * r, y0, Z + 1.0 + math.sin(a1) * r * 0.7),
                      V(cxm + math.cos(a1) * r, y1, Z + 1.0 + math.sin(a1) * r * 0.7),
                      V(cxm + math.cos(a0) * r, y1, Z + 1.0 + math.sin(a0) * r * 0.7)], [[0, 1, 2, 3]],
                  [GLASS if i % 3 else "t_iron"])
    for y in (y0, (y0 + y1) / 2, y1):
        for x in (x0, x1):
            pole(k, (x, y, Z), (x, y, Z + 1.0), 0.05, "t_paint_green")
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        pole(k, (cxm + math.cos(a0) * r, y0 - 0.02, Z + 1.0 + math.sin(a0) * r * 0.7),
             (cxm + math.cos(a1) * r, y0 - 0.02, Z + 1.0 + math.sin(a1) * r * 0.7), 0.05, "t_paint_green")
    loco(k, (-0.75 if lvl > 1 else -0.6, -1.6, Z), 1.1, "t_paint_green", axis="y")
    if lvl >= 2:
        # the head house across the back... placed at +X side as a brick block with arched windows
        blk(k, 1.75, -2.6, Z, 2.85, 2.6, Z + 1.3, BR)
        wgrid(k, "r", 2.85, -2.4, 2.4, Z + 0.2, Z + 1.2, 8, 2, 0.14, 0.3, "t_window_lit", frame=STONE)
        wgrid(k, "f", -2.6, 1.9, 2.7, Z + 0.2, Z + 1.2, 2, 2, 0.14, 0.3, "t_window_lit", frame=STONE)
        hip(k, 1.75, 2.85, -2.6, 2.6, Z + 1.3, 0.4, SLATE, over=0.05, ridge=0.8)
        sign(k, "r", 2.85, 0, Z + 1.0, 1.6, 0.18, "t_black", text_col="t_gold")
        for i in range(3):
            barrel(k, (1.3, -2.0 + i * 0.3, Z), "t_iron_light", "t_iron")
    if lvl == 3:
        cx, cy = 2.3, -2.2
        blk(k, cx - 0.4, cy - 0.4, Z, cx + 0.4, cy + 0.4, Z + 2.5, BR_D)
        for (face, plane, a) in (("f", cy - 0.4, cx), ("r", cx + 0.4, cy)):
            clock(k, face, plane, a, Z + 2.15, 0.2)
        hip(k, cx - 0.45, cx + 0.45, cy - 0.45, cy + 0.45, Z + 2.5, 0.6, SLATE, over=0.05, ridge=0.0)
        flag(k, (cx, cy, Z + 3.1), 0.5, "t_cloth_red", w=0.3, fh=0.2, pole_col="t_black")
        loco(k, (0.75, 1.0, Z), 1.1, "t_paint_red", axis="y")
        for (x, y) in ((-2.4, -2.4), (-2.4, 2.4)):
            gas_lamp(k, (x, y, Z), 0.9)
