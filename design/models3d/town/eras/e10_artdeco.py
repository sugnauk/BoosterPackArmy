"""Era 10, Art Deco / streamline: cream stucco and teal, setback ziggurat towers, chrome fins, rounded corners,
ribbon windows, neon signs (pink, cyan, lime) glowing at night, cars and palm-lined boulevards.
Signatures: homes = a streamline apartment with a rounded corner; food = a chrome diner with a neon sign and a
drive-in lot; workshop = an assembly plant with a water tower; market = an arcade and cinema with a marquee;
barracks = an airfield hangar with a biplane; decor = a neon sign pylon; wonder = the setback skyscraper."""
import math

from town.lib import (V, add_faces, blk, building, bush, bx, car, cb, cone, crate, cyl, door, dome, flag, on_wall, pad,
                      pole, quad2, sign, stack, style, tree, wgrid, windows, sawtooth, barrel)

ERA = "artdeco"
style(ERA, pad="t_concrete_light", road="asphalt")
Z = 0.05
CR, CR_D, TEAL, TEAL_D, CHROME, GOLD = "t_cream", "t_cream_dark", "t_deco_teal", "t_deco_teal_dark", "t_chrome", "t_gold"
PINK, CYAN, LIME = "glow_pink", "glow_neon_cyan", "glow_lime"


def rounded(k, cx, cy, r, z, h, col, sides=12, quarter=None):
    """A rounded corner drum (the streamline signature)."""
    cyl(k, (cx, cy, z), (cx, cy, z + h), r, col, sides=sides)


def ribbon(k, face, plane, a0, a1, z, h=0.1, col="t_window"):
    on_wall(k, face, (a0 + a1) / 2, z, a1 - a0, h, col, plane, depth=0.04)


def fins(k, x, y, z, h, n=3, col=CHROME, axis="x"):
    for i in range(n):
        d = (i - (n - 1) / 2) * 0.1
        bx(k, (x + (d if axis == "x" else 0), y + (d if axis == "y" else 0), z + h / 2), (0.03, 0.03, h), col)


def neon_sign(k, face, plane, a, z, w, h, col=PINK, board="t_black"):
    on_wall(k, face, a, z, w, h, board, plane, depth=0.04, out=0.04)
    on_wall(k, face, a, z + 0.03, w - 0.06, 0.03, col, plane, depth=0.05, out=0.04)
    on_wall(k, face, a, z + h - 0.06, w - 0.06, 0.03, col, plane, depth=0.05, out=0.04)
    for i in range(3):
        on_wall(k, face, a - w * 0.3 + i * w * 0.3, z + h * 0.3, w * 0.16, h * 0.35,
                (CYAN, col, LIME)[i % 3] if col == PINK else col, plane, depth=0.05, out=0.04)


def palm(k, c, s=1.0, rng=None):
    tree(k, c, s, rng, kind="palm")


@building(ERA, "homes")
def homes(k, lvl, rng, L):
    pad(k, L, "t_concrete", col2="t_concrete_light")
    # a streamline apartment: white stucco, a rounded glass corner, ribbon windows, teal speed lines; floors grow
    floors = (1, 2, 3)[lvl - 1]
    x0, x1, y0, y1 = -0.7, 0.55, -0.45, 0.7
    h = 0.4 * floors + 0.1
    blk(k, x0, y0 + 0.25, Z, x1, y1, Z + h, CR)
    blk(k, x0 + 0.25, y0, Z, x1, y1, Z + h, CR)
    rounded(k, x0 + 0.25, y0 + 0.25, 0.25, Z, h, CR)
    for f in range(floors):
        z = Z + 0.15 + f * 0.4
        ribbon(k, "f", y0, x0 + 0.3, x1 - 0.1, z)
        ribbon(k, "r", x1, y0 + 0.1, y1 - 0.1, z, col="t_window_lit" if f % 2 == 0 else "t_window")
        cyl(k, (x0 + 0.25, y0 + 0.25, z), (x0 + 0.25, y0 + 0.25, z + 0.1), 0.255, "t_window", sides=12)
        for s in (0.13, 0.17):
            on_wall(k, "f", (x0 + x1) / 2 + 0.15, z + 0.12 + s - 0.13, x1 - x0 - 0.4, 0.015, TEAL, y0, depth=0.04)
    blk(k, x0 - 0.04, y0 - 0.04, Z + h, x1 + 0.04, y1 + 0.04, Z + h + 0.06, TEAL)
    door(k, "f", y0, 0.3, 0.16, 0.3, TEAL_D, frame=CHROME, z=Z)
    bx(k, (0.3, y0 - 0.1, Z + 0.33), (0.3, 0.2, 0.03), CHROME)
    if lvl >= 2:
        # a stair tower with a flagpole and vertical fins
        blk(k, 0.05, 0.25, Z + h, 0.45, 0.6, Z + h + 0.35, CR)
        fins(k, 0.25, 0.24, Z + h - 0.3, 0.6)
        pole(k, (0.25, 0.42, Z + h + 0.35), (0.25, 0.42, Z + h + 0.75), 0.015, CHROME)
    if lvl == 3:
        neon_sign(k, "r", x1, 0.15, Z + h - 0.35, 0.4, 0.25, PINK)
        car(k, (0.75, -0.8, Z), "t_paint_red", rot=0, s=1.0)
    palm(k, (-0.8, -0.8, Z), 0.7 + 0.1 * lvl, rng)


@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, "t_concrete", col2="t_iron_light")
    # the diner: a chrome railroad-car body with a rounded end, ribbon windows, a big neon sign; a drive-in lot;
    # L3 a supermarket hall behind
    x0, x1, y0, y1 = -1.4, 0.6, -0.4, 0.4
    blk(k, x0, y0, Z, x1, y1, Z + 0.55, CHROME)
    cyl(k, (x0, 0, Z), (x0, 0, Z + 0.55), 0.4, CHROME, sides=12)
    blk(k, x0 - 0.05, y0 - 0.05, Z + 0.55, x1 + 0.05, y1 + 0.05, Z + 0.6, "t_paint_red")
    cyl(k, (x0, 0, Z + 0.55), (x0, 0, Z + 0.6), 0.45, "t_paint_red", sides=12)
    ribbon(k, "f", y0, x0, x1 - 0.2, Z + 0.25, 0.18, "t_window_lit")
    cyl(k, (x0, 0, Z + 0.25), (x0, 0, Z + 0.43), 0.405, "t_window_lit", sides=12)
    on_wall(k, "f", -0.4, Z + 0.1, 2.0, 0.04, "t_paint_red", y0, depth=0.04)
    door(k, "f", y0, 0.4, 0.18, 0.4, "t_glass", frame=CHROME, z=Z)
    # the sign pylon
    pole(k, (0.9, -0.6, Z), (0.9, -0.6, Z + 1.5), 0.05, "t_iron")
    blk(k, 0.75, -0.7, Z + 1.0, 1.05, -0.5, Z + 1.7, "t_black")
    for i in range(4):
        bx(k, (0.9, -0.71, Z + 1.1 + i * 0.15), (0.24, 0.01, 0.08), (PINK, CYAN, PINK, LIME)[i])
    cb(k, (0.9, -0.6, Z + 1.82), (0.12, 0.12, 0.12), PINK, bevel=0.5)
    nc = (1, 2, 3)[lvl - 1]
    for i in range(nc):
        car(k, (-1.3 + i * 0.65, -1.3, Z), ("t_paint_red", "t_deco_teal", "t_paint_yel")[i], rot=90, s=1.2)
    for i in range(3):
        bx(k, (-1.6 + i * 0.65, -1.3, Z + 0.01), (0.03, 0.6, 0.005), "t_white")
    if lvl >= 2:
        # the supermarket hall with a stepped parapet
        blk(k, -1.8, 0.8, Z, 1.8, 1.85, Z + 0.7, CR)
        ribbon(k, "f", 0.8, -1.7, 1.7, Z + 0.1, 0.35, "t_window_lit")
        for i, w in enumerate((1.2, 0.8, 0.4)):
            blk(k, -w, 0.8, Z + 0.7 + i * 0.12, w, 1.1, Z + 0.82 + i * 0.12, TEAL if i % 2 == 0 else CR)
        neon_sign(k, "f", 0.8, 0, Z + 0.45, 1.0, 0.2, CYAN)
    if lvl == 3:
        cyl(k, (1.5, 1.4, Z + 0.7), (1.5, 1.4, Z + 1.0), 0.05, "t_iron", sides=6)
        cyl(k, (1.5, 1.4, Z + 1.0), (1.5, 1.4, Z + 1.35), 0.25, TEAL, sides=10)
        palm(k, (1.6, -1.6, Z), 0.9, rng)
        palm(k, (-1.7, -0.5, Z), 0.8, rng)


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, "t_concrete", col2="t_concrete_dark")
    # the assembly plant: a long modern shed with a stepped deco entrance block, a sawtooth roof, a water tower,
    # and cars rolling off the line
    x0, x1, y0, y1 = -1.8, 0.9, -0.2, 1.8
    blk(k, x0, y0, Z, x1, y1, Z + 0.8, "t_brick_light")
    wgrid(k, "f", y0, x0 + 0.2, x1 - 0.2, Z + 0.15, Z + 0.7, 8, 1, 0.14, 0.4, "t_window_lit", frame=CR)
    sawtooth(k, x0, x1, y0, y1, Z + 0.8, 6, 0.3, "t_concrete_dark", glass="t_glass")
    ex = -0.4
    for i, (w, hh) in enumerate(((0.45, 1.05), (0.32, 1.3), (0.18, 1.5))):
        blk(k, ex - w, y0 - 0.2, Z, ex + w, y0 + 0.2, Z + hh, (CR, CR_D, CR)[i])
    fins(k, ex, y0 - 0.21, Z + 0.3, 1.1, n=3, col=TEAL)
    on_wall(k, "f", ex, Z, 0.35, 0.4, "t_glass", y0 - 0.2)
    sign(k, "f", y0 - 0.2, ex, Z + 0.62, 0.7, 0.12, TEAL, text_col=GOLD)
    nc = (2, 3, 4)[lvl - 1]
    for i in range(nc):
        car(k, (-1.5 + i * 0.6, -1.2, Z), ("t_black", "t_paint_red", "t_deco_teal", "t_paint_yel")[i], rot=90, s=1.2)
    if lvl >= 2:
        # a water tower on legs
        c = (1.4, 0.8)
        for (dx, dy) in ((-0.2, -0.2), (0.2, -0.2), (0.2, 0.2), (-0.2, 0.2)):
            pole(k, (c[0] + dx, c[1] + dy, Z), (c[0] + dx * 0.6, c[1] + dy * 0.6, Z + 1.4), 0.03, "t_iron")
        cyl(k, (c[0], c[1], Z + 1.4), (c[0], c[1], Z + 1.85), 0.3, "t_iron_light", sides=12)
        cone(k, (c[0], c[1], Z + 1.85), 0.32, 0.2, "t_iron", sides=12)
        on_wall(k, "f", c[0], Z + 1.55, 0.3, 0.12, TEAL, c[1] - 0.3, depth=0.04)
    if lvl == 3:
        stack(k, (0.5, 1.4, Z + 0.8), 0.12, 1.4, col="t_concrete", band=TEAL, rng=rng)
        stack(k, (0.0, 1.4, Z + 0.8), 0.12, 1.4, col="t_concrete", band=TEAL, rng=rng)


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, "t_concrete", col2="t_concrete_light")
    # the cinema: a stepped facade with a vertical blade sign, a glowing marquee, a shopping arcade alongside
    x0, x1, y0, y1 = -1.6, 0.6, -0.2, 1.8
    h = (1.0, 1.2, 1.4)[lvl - 1]
    blk(k, x0, y0, Z, x1, y1, Z + h, CR)
    for i, w in enumerate((0.8, 0.55, 0.3)):
        blk(k, -0.5 - w, y0, Z + h + i * 0.15, -0.5 + w, y0 + 0.5, Z + h + (i + 1) * 0.15, TEAL if i % 2 else CR_D)
    for i in range(5):
        on_wall(k, "f", -1.3 + i * 0.4, Z + 0.55, 0.06, h - 0.6, TEAL, y0, depth=0.04)
    # marquee
    blk(k, -1.3, y0 - 0.4, Z + 0.45, 0.3, y0, Z + 0.62, "t_black")
    for z in (Z + 0.47, Z + 0.58):
        bx(k, (-0.5, y0 - 0.41, z), (1.55, 0.02, 0.025), "glow_window")
    bx(k, (-0.5, y0 - 0.41, Z + 0.53), (1.2, 0.02, 0.04), PINK)
    on_wall(k, "f", -0.5, Z, 1.2, 0.4, "t_window_lit", y0, depth=0.04)
    # the vertical blade sign
    blk(k, 0.5, y0 - 0.3, Z + 0.7, 0.6, y0 + 0.1, Z + h + 0.9, "t_black")
    for i in range(5):
        bx(k, (0.49, y0 - 0.1, Z + 0.85 + i * (h + 0.0) / 5), (0.02, 0.25, 0.1), (PINK, CYAN, LIME, PINK, CYAN)[i])
    cb(k, (0.55, y0 - 0.1, Z + h + 1.0), (0.12, 0.12, 0.12), CYAN, bevel=0.5)
    # the ticket booth under the marquee and a queue of cars at the kerb
    blk(k, -0.75, -1.0, Z, -0.25, -0.65, Z + 0.4, CHROME)
    on_wall(k, "f", -0.5, Z + 0.15, 0.36, 0.18, "t_window_lit", -1.0)
    dome(k, (-0.5, -0.82, Z + 0.4), 0.28, "t_paint_red", sides=10, rings=2, squash=0.6)
    if lvl == 1:
        for i, c in enumerate(("t_paint_red", "t_deco_teal", "t_paint_yel")):
            car(k, (0.9 + (i % 2) * 0.55, -1.5 + i * 0.7, Z), c, rot=90, s=1.25)
        palm(k, (1.6, 1.4, Z), 0.9, rng)
        palm(k, (-1.6, -1.6, Z), 0.85, rng)
        for x in (1.0, 1.5):
            pole(k, (x, 0.6, Z), (x, 0.6, Z + 0.8), 0.025, CHROME)
            cb(k, (x, 0.6, Z + 0.85), (0.1, 0.1, 0.1), "glow_window", bevel=0.4)
    if lvl >= 2:
        # the shopping arcade with a barrel glass roof
        blk(k, 0.8, -1.0, Z, 1.85, 1.8, Z + 0.7, CR)
        ribbon(k, "f", -1.0, 0.85, 1.8, Z + 0.1, 0.4, "t_window_lit")
        ribbon(k, "l", 0.8, -0.95, 1.75, Z + 0.1, 0.4, "t_window_lit")
        for i in range(8):
            a0, a1 = math.pi * i / 8, math.pi * (i + 1) / 8
            add_faces(k, [V(1.325 + math.cos(a0) * 0.53, -1.0, Z + 0.7 + math.sin(a0) * 0.3),
                          V(1.325 + math.cos(a1) * 0.53, -1.0, Z + 0.7 + math.sin(a1) * 0.3),
                          V(1.325 + math.cos(a1) * 0.53, 1.8, Z + 0.7 + math.sin(a1) * 0.3),
                          V(1.325 + math.cos(a0) * 0.53, 1.8, Z + 0.7 + math.sin(a0) * 0.3)], [[0, 1, 2, 3]],
                      ["t_glass" if i % 2 else TEAL])
        neon_sign(k, "f", -1.0, 1.32, Z + 0.55, 0.7, 0.15, LIME)
    if lvl == 3:
        car(k, (-1.4, -1.4, Z), "t_paint_red", rot=0, s=1.3)
        car(k, (-0.6, -1.5, Z), "t_deco_teal", rot=0, s=1.3)
        for (x, y) in ((1.7, -1.6), (0.2, -1.7)):
            palm(k, (x, y, Z), 0.9, rng)


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    # the airfield: a curved-roof hangar, a control tower with a glass cab, a biplane on the apron, a windsock
    blk(k, -1.9, -1.9, Z, 1.9, -0.7, Z + 0.02, "t_concrete")
    x0, x1, y0, y1 = -1.7, 0.6, -0.2, 1.8
    n = 10
    r = (x1 - x0) / 2
    cx = (x0 + x1) / 2
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        add_faces(k, [V(cx + math.cos(a0) * r, y0, Z + 0.4 + math.sin(a0) * 0.9),
                      V(cx + math.cos(a1) * r, y0, Z + 0.4 + math.sin(a1) * 0.9),
                      V(cx + math.cos(a1) * r, y1, Z + 0.4 + math.sin(a1) * 0.9),
                      V(cx + math.cos(a0) * r, y1, Z + 0.4 + math.sin(a0) * 0.9)], [[0, 1, 2, 3]], ["t_iron_light"])
        add_faces(k, [V(cx + math.cos(a0) * r, y0, Z + 0.4 + math.sin(a0) * 0.9),
                      V(cx + math.cos(a1) * r, y0, Z + 0.4 + math.sin(a1) * 0.9), V(cx, y0, Z + 0.4)], [[0, 1, 2]],
                  [CR])
    blk(k, x0, y0, Z, x1, y1, Z + 0.4, CR)
    on_wall(k, "f", cx, Z, 1.8, 0.75, "t_dark", y0 - 0.01)
    on_wall(k, "f", cx, Z + 0.95, 1.0, 0.12, TEAL, y0 - 0.02, depth=0.03)
    # the biplane
    p = V(-0.4, -1.3, Z)
    bx(k, p + V(0, 0, 0.18), (0.7, 0.13, 0.13), "t_paint_yel")
    bx(k, p + V(0.05, 0, 0.12), (0.18, 0.9, 0.025), "t_paint_red")
    bx(k, p + V(0.05, 0, 0.34), (0.18, 0.9, 0.025), "t_paint_red")
    for s in (-1, 1):
        pole(k, p + V(0.05, s * 0.35, 0.12), p + V(0.05, s * 0.35, 0.34), 0.012, "t_black")
    bx(k, p + V(0.34, 0, 0.26), (0.08, 0.02, 0.18), "t_paint_red")
    bx(k, p + V(0.34, 0, 0.2), (0.1, 0.3, 0.02), "t_paint_red")
    bx(k, p + V(-0.37, 0, 0.18), (0.02, 0.3, 0.04), "t_black")
    for s in (-1, 1):
        cyl(k, p + V(-0.12, s * 0.12 - 0.02, 0.05), p + V(-0.12, s * 0.12 + 0.02, 0.05), 0.05, "t_black", sides=8)
    # windsock
    pole(k, (1.6, -1.6, Z), (1.6, -1.6, Z + 0.8), 0.02, "t_white")
    cyl(k, (1.6, -1.6, Z + 0.76), (1.3, -1.65, Z + 0.72), 0.06, "t_paint_red", r1=0.03, sides=6)
    if lvl >= 2:
        # control tower
        c = (1.3, 0.9)
        th = 1.4 if lvl == 2 else 1.9
        cyl(k, (c[0], c[1], Z), (c[0], c[1], Z + th), 0.3, CR, sides=10)
        cyl(k, (c[0], c[1], Z + th), (c[0], c[1], Z + th + 0.3), 0.4, "t_window_lit", r1=0.45, sides=10)
        cyl(k, (c[0], c[1], Z + th + 0.3), (c[0], c[1], Z + th + 0.36), 0.48, TEAL, sides=10)
        pole(k, (c[0], c[1], Z + th + 0.36), (c[0], c[1], Z + th + 0.7), 0.015, "t_iron")
        cb(k, (c[0], c[1], Z + th + 0.72), (0.06, 0.06, 0.06), "glow_red", bevel=0.4)
        for i in range(3):
            on_wall(k, "f", c[0], Z + 0.3 + i * 0.35, 0.16, 0.06, TEAL, c[1] - 0.3, depth=0.04)
    if lvl == 3:
        grow(k, lambda: barracks_plane(k, V(1.0, -0.6, Z)), (1.0, -0.6, Z), 1.0, 30)
        for i in range(4):
            cb(k, (-1.8 + i * 0.25, -0.5, Z + 0.1), (0.12, 0.12, 0.2), "t_iron", bevel=0.3)


def barracks_plane(k, p):
    bx(k, p + V(0, 0, 0.18), (0.6, 0.12, 0.12), CHROME)
    bx(k, p + V(0.05, 0, 0.2), (0.16, 0.85, 0.025), CHROME)
    bx(k, p + V(0.3, 0, 0.26), (0.08, 0.02, 0.16), TEAL)
    bx(k, p + V(0.3, 0, 0.2), (0.1, 0.28, 0.02), TEAL)
    bx(k, p + V(-0.32, 0, 0.18), (0.02, 0.28, 0.04), "t_black")


from town.lib import grow  # noqa: E402


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, "t_concrete", col2="t_concrete_light")
    # a stepped deco pylon carrying a neon sign and a spotlight; it gets taller and brighter
    h = (0.9, 1.25, 1.6)[lvl - 1]
    for i, w in enumerate((0.3, 0.22, 0.15)):
        blk(k, -w, -w, Z + i * h / 3, w, w, Z + (i + 1) * h / 3, (CR, TEAL, CR)[i])
    for face, plane in (("f", -0.3), ("r", 0.3)):
        for i in range(3):
            on_wall(k, face, -0.15 + i * 0.15, Z + 0.1, 0.03, h / 3 - 0.15, GOLD, plane, depth=0.04)
    cb(k, (0, 0, Z + h + 0.08), (0.12, 0.12, 0.16), (PINK, CYAN, LIME)[lvl - 1], bevel=0.5)
    blk(k, -0.4, -0.45, Z + h * 0.45, 0.4, -0.38, Z + h * 0.45 + 0.3, "t_black")
    for j in range(2):
        bx(k, (0, -0.46, Z + h * 0.45 + 0.08 + j * 0.14), (0.65, 0.01, 0.05), (PINK, CYAN)[j])
    if lvl >= 2:
        palm(k, (0.7, 0.6, Z), 0.75, rng)
        bush(k, (-0.7, 0.5, Z), 0.6, "t_leaf", "t_flower_red")
    if lvl == 3:
        car(k, (0.6, -0.75, Z), "t_paint_yel", rot=0, s=1.1)


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    pad(k, L, "t_concrete", col2="t_concrete_light")
    # a stepped deco plinth with chrome bands and gold sunburst plaques
    w = (0.3, 0.34, 0.38)[lvl - 1]
    for i, s in enumerate((w + 0.15, w + 0.07, w)):
        blk(k, -s, -s, Z + i * 0.12, s, s, Z + (i + 1) * 0.12, (TEAL_D, CR_D, CR)[i])
    blk(k, -w + 0.05, -w + 0.05, Z + 0.36, w - 0.05, w - 0.05, Z + 0.75, CR)
    on_wall(k, "f", 0, Z + 0.45, 0.25, 0.2, GOLD, -w + 0.05, depth=0.04)
    on_wall(k, "r", 0, Z + 0.45, 0.25, 0.2, GOLD, w - 0.05, depth=0.04)
    if lvl >= 2:
        for (x, y) in ((-0.75, -0.75), (0.75, 0.75)):
            pole(k, (x, y, Z), (x, y, Z + 0.7), 0.03, CHROME)
            cb(k, (x, y, Z + 0.75), (0.1, 0.1, 0.1), "glow_window", bevel=0.4)
    if lvl == 3:
        palm(k, (-0.7, 0.7, Z), 0.8, rng)
        palm(k, (0.75, -0.7, Z), 0.75, rng)
    k.meta["statue"] = (0, 0, Z + 0.75)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    """The skyscraper: a setback ziggurat tower with vertical piers, a crown of chrome arches and a spire; it rises
    from 3 to 5 setbacks; L3 gets glowing crown lights, a searchlight beam and an airship mast."""
    pad(k, L, "t_concrete", col2="t_concrete_light")
    tiers = [(1.65, 1.5), (1.3, 1.9), (1.0, 1.7), (0.75, 1.4), (0.52, 1.0)][: (3, 4, 5)[lvl - 1]]
    z = Z
    for i, (w, h) in enumerate(tiers):
        blk(k, -w, -w, z, w, w, z + h, CR if i % 2 == 0 else CR_D)
        n = max(3, int(w * 4))
        for face, plane in (("f", -w), ("r", w)):
            for j in range(n):
                a = -w + 0.15 + (2 * w - 0.3) * j / (n - 1)
                on_wall(k, face, a, z + 0.1, 0.06, h - 0.15, "t_window_lit" if (i + j) % 3 == 0 else "t_window",
                        plane, depth=0.035)
                if j < n - 1:
                    on_wall(k, face, a + (w * 2 - 0.3) / (n - 1) / 2, z, 0.05, h, CR_D if i % 2 == 0 else CR, plane,
                            depth=0.05)
        blk(k, -w - 0.03, -w - 0.03, z + h - 0.06, w + 0.03, w + 0.03, z + h, TEAL)
        z += h
    w = tiers[-1][0]
    # the crown
    for i in range(3):
        r = w * (0.9 - i * 0.25)
        cyl(k, (0, 0, z + i * 0.25), (0, 0, z + (i + 1) * 0.25), r, CHROME, r1=r * 0.85, sides=12)
        if lvl == 3:
            for a in range(8):
                ang = a * math.pi / 4
                cb(k, (math.cos(ang) * r * 0.85, math.sin(ang) * r * 0.85, z + i * 0.25 + 0.13), (0.07, 0.07, 0.07),
                   "glow_window", bevel=0.3)
    pole(k, (0, 0, z + 0.75), (0, 0, z + 1.6 + 0.3 * lvl), 0.04, CHROME)
    cb(k, (0, 0, z + 1.65 + 0.3 * lvl), (0.08, 0.08, 0.08), "glow_red", bevel=0.4)
    # the lobby entrance and plaza
    blk(k, -0.6, -1.95, Z, 0.6, -1.65, Z + 0.8, TEAL)
    on_wall(k, "f", 0, Z, 0.8, 0.55, "t_window_lit", -1.95, depth=0.04)
    on_wall(k, "f", 0, Z + 0.62, 0.9, 0.08, GOLD, -1.95, depth=0.05)
    for (x, y) in ((-2.4, 0.0), (0.0, 2.4), (2.4, 0.4)):
        tree(k, (x, y, Z), 0.9, rng)
    for (x, y) in ((-2.6, -2.6), (2.6, -2.6)):
        palm(k, (x, y, Z), 1.0, rng)
    if lvl >= 2:
        car(k, (-1.4, -2.7, Z), "t_paint_red", rot=0, s=1.3)
        car(k, (1.2, -2.75, Z), "t_black", rot=0, s=1.3)
    if lvl == 3:
        for (x, y) in ((-2.3, -2.3), (2.3, 2.3), (2.3, -1.2)):
            pole(k, (x, y, Z), (x, y, Z + 0.8), 0.03, CHROME)
            cb(k, (x, y, Z + 0.85), (0.12, 0.12, 0.12), PINK, bevel=0.4)
