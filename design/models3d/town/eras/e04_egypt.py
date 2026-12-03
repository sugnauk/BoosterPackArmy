"""Era 4, Pharaoh's Egypt: sandstone and mud brick with massive battered (sloping) walls, cavetto cornices, flat roofs
with wind catchers, lotus columns, blue-and-gold bands, palms, papyrus and the Nile.
Signatures: homes = a mud-brick villa; food = papyrus and wheat on a canal with domed granaries; workshop = a potter's
and mason's yard with an obelisk on a sledge; market = a quayside bazaar; barracks = a pylon fort; decor = obelisks and
sphinxes; wonder = the pyramid."""
import math

from town.lib import (V, add_faces, awning, banner, blk, brazier, building, bush, bx, cart, cb, cone, crate, cyl, door,
                      dome, field, flag, grow, on_wall, pad, pole, pot, quad2, sack, smoke, stall, style, tree, windows)

ERA = "egypt"
style(ERA, pad="t_sand", road="sandstone")
Z = 0.05
SAND, SAND_D, MUD, MUD_D = "t_sandstone", "t_sandstone_dark", "t_mudbrick", "t_mudbrick_dark"
BLUE, GOLD, RED = "t_paint_blue", "t_gold", "t_paint_red"


def battered(k, x0, y0, x1, y1, z, h, col=MUD, slope=0.12, cornice=SAND, band=BLUE, frieze=True):
    """A block whose walls lean in (battered), topped by a cavetto cornice and a painted band."""
    w, d = x1 - x0, y1 - y0
    blk(k, x0, y0, z, x1, y1, z + h, col, taper=((w - 2 * slope) / w, (d - 2 * slope) / d))
    s = slope
    if band:
        blk(k, x0 + s - 0.01, y0 + s - 0.01, z + h - 0.14, x1 - s + 0.01, y1 - s + 0.01, z + h - 0.1, band)
        # a painted frieze under the band: blue, red and gold blocks along the two visible walls
        if frieze:
            zf = z + h - 0.24
            t = (h - 0.24 + 0.05) / h
            yf, xf = y0 + s * t - 0.012, x1 - s * t + 0.012
            cols = (BLUE, RED, GOLD, RED)
            n = max(2, int((x1 - x0 - 2 * s) / 0.13))
            for i in range(n):
                a = x0 + s + 0.03 + (x1 - x0 - 2 * s - 0.06) * (i + 0.5) / n
                bx(k, (a, yf, zf + 0.05), ((x1 - x0 - 2 * s) / n * 0.7, 0.02, 0.08), cols[i % 4])
            n = max(2, int((y1 - y0 - 2 * s) / 0.13))
            for i in range(n):
                a = y0 + s + 0.03 + (y1 - y0 - 2 * s - 0.06) * (i + 0.5) / n
                bx(k, (xf, a, zf + 0.05), (0.02, (y1 - y0 - 2 * s) / n * 0.7, 0.08), cols[(i + 1) % 4])
    blk(k, x0 + s - 0.06, y0 + s - 0.06, z + h, x1 - s + 0.06, y1 - s + 0.06, z + h + 0.08, cornice,
        taper=(1.0, 1.0))
    return z + h + 0.08


def lotus_column(k, c, h, r=0.07, col=SAND, cap="t_jade"):
    c = V(*c)
    cyl(k, c, c + V(0, 0, h * 0.85), r, col, r1=r * 0.85, sides=8)
    for z in (0.15, 0.3):
        cyl(k, c + V(0, 0, h * z), c + V(0, 0, h * z + 0.03), r * 1.05, BLUE, sides=8)
    cyl(k, c + V(0, 0, h * 0.85), c + V(0, 0, h - 0.04), r * 0.85, cap, r1=r * 1.7, sides=8)
    bx(k, c + V(0, 0, h - 0.02), (r * 2.4, r * 2.4, 0.04), col)


def wind_catcher(k, x, y, z, h=0.35):
    blk(k, x - 0.12, y - 0.12, z, x + 0.12, y + 0.12, z + h, MUD)
    add_faces(k, [(x - 0.14, y - 0.14, z + h), (x + 0.14, y - 0.14, z + h), (x + 0.14, y + 0.14, z + h + 0.12),
                  (x - 0.14, y + 0.14, z + h + 0.12)], [[0, 1, 2, 3]], [MUD_D])
    on_wall(k, "f", x, z + h - 0.18, 0.14, 0.14, "t_dark", y - 0.12)


def obelisk(k, c, h, w=0.22, col=SAND, tip=GOLD):
    c = V(*c)
    blk(k, c.x - w * 0.9, c.y - w * 0.9, c.z, c.x + w * 0.9, c.y + w * 0.9, c.z + 0.12, SAND_D)
    blk(k, c.x - w / 2, c.y - w / 2, c.z + 0.12, c.x + w / 2, c.y + w / 2, c.z + h, col, taper=(0.7, 0.7))
    cone(k, c + V(0, 0, h), w * 0.36 * 1.41, w * 0.5, tip, sides=4, twist=math.pi / 4)
    for i in range(4):
        bx(k, (c.x, c.y - w / 2 + 0.01 + 0.02 * i * 0.3, c.z + 0.35 + i * h * 0.15), (w * 0.25, 0.02, 0.05), SAND_D)


def sphinx(k, c, s=1.0, rot=0):
    def build():
        cb(k, (0, 0, 0.1 * s), (0.3 * s, 0.7 * s, 0.2 * s), SAND_D, bevel=0.1)
        cb(k, (0, 0.05 * s, 0.25 * s), (0.24 * s, 0.45 * s, 0.18 * s), SAND, bevel=0.2)
        for sx in (-1, 1):
            cb(k, (sx * 0.08 * s, -0.3 * s, 0.25 * s), (0.08 * s, 0.25 * s, 0.07 * s), SAND, bevel=0.2)
        cb(k, (0, -0.2 * s, 0.45 * s), (0.18 * s, 0.16 * s, 0.22 * s), SAND, bevel=0.2)
        cb(k, (0, -0.18 * s, 0.47 * s), (0.26 * s, 0.1 * s, 0.24 * s), BLUE, bevel=0.2)
        cb(k, (0, -0.29 * s, 0.45 * s), (0.11 * s, 0.03 * s, 0.13 * s), SAND, bevel=0.2)
    grow(k, build, rot=rot, move=c)


def palm(k, c, s=1.0):
    tree(k, c, s * 1.4, None, "palm")


def granary_dome(k, c, r=0.32):
    c = V(*c)
    cyl(k, c, c + V(0, 0, 0.3), r, MUD, sides=10)
    dome(k, c + V(0, 0, 0.3), r, MUD, sides=10, rings=3, squash=1.3)
    bx(k, c + V(0, -r + 0.01, 0.55), (0.1, 0.04, 0.1), "t_dark")
    pole(k, c + V(0.05, -r - 0.25, 0), c + V(0.05, -r + 0.02, 0.55), 0.04, "t_log")


# ====================================================================== buildings
@building(ERA, "homes")
def homes(k, lvl, rng, L):
    pad(k, L, "t_sand_dark", col2="t_sand")
    if lvl == 1:
        top = battered(k, -0.6, -0.3, 0.5, 0.7, Z, 0.95)
        door(k, "f", -0.18, -0.05, 0.24, 0.45, "t_plank_dark", frame=SAND, z=Z)
        windows(k, "r", 0.39, 0.0, 0.5, Z + 0.6, 2, 0.1, 0.08, "t_dark")
        wind_catcher(k, -0.3, 0.45, top)
        palm(k, (0.65, -0.6, Z), 0.9)
        pot(k, (-0.6, -0.65, Z), "t_clay")
    elif lvl == 2:
        top = battered(k, -0.8, 0.0, 0.4, 0.85, Z, 1.0)
        top2 = battered(k, 0.1, -0.7, 0.85, 0.2, Z, 0.75, band="t_paint_red")
        door(k, "f", 0.12, -0.3, 0.24, 0.45, "t_plank_dark", frame=SAND, z=Z)
        wind_catcher(k, -0.55, 0.6, top)
        # a linen shade on the roof terrace
        for x in (-0.65, -0.05):
            for y in (0.15, 0.55):
                pole(k, (x, y, top), (x, y, top + 0.38), 0.03, "t_log")
        quad2(k, (-0.7, 0.1, top + 0.38), (0.0, 0.1, top + 0.38), (0.0, 0.6, top + 0.42), (-0.7, 0.6, top + 0.42),
              "t_cloth_white", t=0.03)
        palm(k, (-0.65, -0.6, Z), 1.0)
    else:
        top = battered(k, -0.85, 0.05, 0.6, 0.9, Z, 1.0)
        top2 = battered(k, -0.75, 0.3, 0.1, 0.85, top, 0.65, band="t_paint_red")
        # a columned loggia on the front and a garden pool
        for x in (-0.75, -0.35, 0.05, 0.45):
            lotus_column(k, (x, -0.15, Z), 0.85)
        blk(k, -0.85, -0.25, Z + 0.85, 0.6, 0.1, Z + 0.93, SAND)
        blk(k, -0.6, -0.9, Z, 0.25, -0.4, Z + 0.06, SAND_D)
        blk(k, -0.55, -0.85, Z + 0.05, 0.2, -0.45, Z + 0.065, "t_water")
        wind_catcher(k, -0.3, 0.6, top2)
        palm(k, (0.7, -0.7, Z), 1.0)
        palm(k, (0.75, -0.1, Z), 0.8)
        banner(k, "f", 0.17, 0.35, top - 0.12, 0.14, 0.4, BLUE, trim=GOLD)


@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, "t_sand_dark", col2="t_sand")
    # the canal across the front corner, with papyrus clumps
    blk(k, -1.9, -1.9, Z - 0.01, 1.9, -1.2, Z + 0.015, "t_water")
    for i in range(6):
        x = -1.7 + i * 0.65
        for j in range(3):
            pole(k, (x + j * 0.06, -1.15, Z), (x + j * 0.06 + 0.04 * (j - 1), -1.2, Z + 0.45 + 0.08 * j), 0.025, "t_leaf_dark")
            cb(k, (x + j * 0.06 + 0.04 * (j - 1), -1.2, Z + 0.48 + 0.08 * j), (0.08, 0.08, 0.04), "t_leaf_light", bevel=0.4)
    # the reed boat
    cb(k, (0.5, -1.55, Z + 0.06), (0.9, 0.22, 0.1), "t_reed", bevel=0.4, taper=(0.8, 1))
    field(k, -1.85, 0.2, -1.0, 0.6, "t_crop", rows=4, axis="y", z=Z, h=0.14)
    granary_dome(k, (1.2, 1.2, Z), 0.38)
    if lvl >= 2:
        granary_dome(k, (0.4, 1.4, Z), 0.34)
        # the shaduf: a counterweighted pole lifting water
        pole(k, (1.2, -0.9, Z), (1.2, -0.9, Z + 0.7), 0.06, "t_log")
        pole(k, (1.5, -0.6, Z + 0.95), (0.9, -1.2, Z + 0.45), 0.04, "t_log_dark")
        cb(k, (1.5, -0.6, Z + 0.95), (0.14, 0.14, 0.14), "t_mud", bevel=0.3)
        pot(k, (0.9, -1.25, Z + 0.25), "t_clay", h=0.14)
    if lvl == 3:
        granary_dome(k, (1.4, 0.35, Z), 0.32)
        granary_dome(k, (-0.4, 1.45, Z), 0.3)
        battered(k, -1.85, 0.8, -0.8, 1.85, Z, 0.75)
        palm(k, (-0.4, 0.4, Z), 1.1)
        for i in range(3):
            sack(k, (0.8 + i * 0.2, 0.4, Z), "t_hide")


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, "t_sand_dark", col2="t_sand")
    # the potter's shed with its kilns
    top = battered(k, -1.85, 0.4, -0.2, 1.85, Z, 0.9)
    for x in (-1.6, -1.05, -0.5):
        lotus_column(k, (x, 0.25, Z), 0.8, r=0.06)
    blk(k, -1.85, 0.15, Z + 0.8, -0.2, 0.45, Z + 0.86, SAND)
    for i, (x, y) in enumerate(((0.3, 1.3), (1.0, 1.4))[:1 + (lvl >= 2)]):
        cyl(k, (x, y, Z), (x, y, Z + 0.65), 0.3, MUD_D, r1=0.24, sides=9)
        bx(k, (x, y - 0.29, Z + 0.15), (0.12, 0.04, 0.12), "glow_orange")
        smoke(k, (x, y, Z + 0.8), n=3, s=0.12, rng=rng)
    for i in range(5):
        pot(k, (-1.6 + (i % 3) * 0.25, -0.15 - (i // 3) * 0.25, Z), ("t_clay", "t_clay_dark")[i % 2])
    # a striped shade over the potters' wheel, cut blocks waiting for the masons, a painted stela
    for (x, y) in ((-1.75, -0.75), (-0.95, -0.75)):
        pole(k, (x, y, Z), (x, y, Z + 0.55), 0.03, "t_log")
    for i in range(4):
        quad2(k, (-1.8 + i * 0.22, -0.8, Z + 0.55), (-1.58 + i * 0.22, -0.8, Z + 0.55),
              (-1.58 + i * 0.22, -0.05, Z + 0.62), (-1.8 + i * 0.22, -0.05, Z + 0.62), (RED, "t_cloth_white")[i % 2],
              t=0.03)
    cyl(k, (-1.35, -0.45, Z), (-1.35, -0.45, Z + 0.14), 0.12, "t_plank_dark", sides=8)
    for i in range(3 + lvl):
        x, y, zz = 1.0 + (i % 3) * 0.28, -0.4 - (i // 3) * 0.0, Z + (i // 3) * 0.2
        cb(k, (x, y if i < 3 else y + 0.0, zz + 0.1), (0.26, 0.4, 0.2), (SAND, SAND_D)[i % 2], bevel=0.05)
    blk(k, -1.5, -1.65, Z, -1.1, -1.45, Z + 0.1, SAND_D)
    blk(k, -1.45, -1.6, Z + 0.1, -1.15, -1.5, Z + 0.75, "t_limestone")
    on_wall(k, "f", -1.3, Z + 0.62, 0.26, 0.08, BLUE, -1.6, depth=0.02)
    on_wall(k, "f", -1.3, Z + 0.4, 0.08, 0.18, RED, -1.6, depth=0.02)
    on_wall(k, "f", -1.3, Z + 0.25, 0.22, 0.04, GOLD, -1.6, depth=0.02)
    if lvl >= 2:
        # an obelisk lying on its sledge
        blk(k, -0.2, -1.55, Z, 1.6, -1.05, Z + 0.1, "t_plank_dark")
        blk(k, -0.1, -1.45, Z + 0.1, 1.5, -1.15, Z + 0.4, SAND, taper=(1, 1))
        add_faces(k, [(1.5, -1.45, Z + 0.1), (1.5, -1.15, Z + 0.1), (1.5, -1.15, Z + 0.4), (1.5, -1.45, Z + 0.4),
                      (1.75, -1.3, Z + 0.25)], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], [GOLD] * 4)
        for i in range(4):
            bx(k, (0.1 + i * 0.32, -1.46, Z + 0.25), (0.1, 0.02, 0.12), SAND_D)
    if lvl == 3:
        # a colossus under scaffolding
        c = V(1.2, 0.0, Z)
        blk(k, c.x - 0.3, c.y - 0.3, Z, c.x + 0.3, c.y + 0.3, Z + 0.25, SAND_D)
        cb(k, c + V(0, 0, 0.6), (0.4, 0.3, 0.7), SAND, bevel=0.1)
        cb(k, c + V(0, 0, 1.1), (0.3, 0.25, 0.32), SAND, bevel=0.15)
        cb(k, c + V(0, 0, 1.15), (0.36, 0.28, 0.32), BLUE, bevel=0.2)
        for x in (-0.38, 0.38):
            for y in (-0.38, 0.38):
                pole(k, c + V(x, y, 0), c + V(x, y, 1.35), 0.035, "t_log")
        blk(k, c.x - 0.42, c.y - 0.42, Z + 0.85, c.x + 0.42, c.y + 0.42, Z + 0.88, "t_plank")
        flag(k, (1.75, -0.6, Z), 1.5, BLUE, w=0.3, fh=0.22)


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, "t_sand_dark", col2="t_sand")
    # the quay and the river along the right
    blk(k, 1.2, -1.9, Z - 0.01, 1.9, 1.9, Z + 0.015, "t_water")
    blk(k, 1.05, -1.9, Z, 1.2, 1.9, Z + 0.12, SAND)
    cb(k, (1.55, -0.6, Z + 0.08), (0.3, 1.1, 0.14), "t_plank", bevel=0.4, taper=(1, 0.85))
    pole(k, (1.55, -0.6, Z + 0.1), (1.55, -0.6, Z + 1.0), 0.04, "t_log")
    quad2(k, (1.55, -1.0, Z + 0.95), (1.55, -0.2, Z + 0.95), (1.55, -0.25, Z + 0.35), (1.55, -0.95, Z + 0.35),
          "t_cloth_white", t=0.02)
    cols = [["t_cloth_white", BLUE], ["t_cloth_white", "t_cloth_red"], ["t_cloth_yel", "t_cloth_white"]]
    spots = [(-1.2, -1.2), (-0.1, -1.3), (-1.3, 0.0)][: (1 if lvl == 1 else 3)]
    for i, (x, y) in enumerate(spots):
        stall(k, (x, y, Z), 0.8, 0.5, cols[i], goods=("t_crop", "t_flower_red", "t_clay"), post="t_log", top=0.7)
    for i in range(4):
        sack(k, (0.6, -1.7 + i * 0.25, Z), "t_hide")
    if lvl == 1:
        palm(k, (-0.2, 0.6, Z), 1.1)
        palm(k, (-1.3, 0.9, Z), 0.9)
        pot(k, (0.5, 0.5, Z), "t_clay")
    if lvl >= 2:
        # a colonnaded hall at the back
        blk(k, -1.9, 0.9, Z, 0.9, 1.9, Z + 1.0, MUD)
        for x in (-1.7, -1.05, -0.4, 0.25, 0.8):
            lotus_column(k, (x, 0.75, Z), 1.0)
        blk(k, -1.9, 0.6, Z + 1.0, 0.95, 1.9, Z + 1.1, SAND)
        blk(k, -1.9, 0.6, Z + 0.86, 0.95, 0.65, Z + 0.92, BLUE)
    if lvl == 3:
        # a pylon gate at the market's land entrance
        for x in (-0.6, 0.4):
            battered(k, x - 0.35, -2.0, x + 0.35, -1.6, Z, 1.6, col=SAND, slope=0.1)
        blk(k, -0.25, -1.95, Z + 1.0, 0.05, -1.65, Z + 1.3, SAND)
        for x in (-0.6, 0.4):
            banner(k, "f", -1.9, x, Z + 1.45, 0.14, 0.8, BLUE, trim=GOLD)


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, "t_sand_dark", col2="t_sand")
    a = 1.8
    h = (0.8, 1.0, 1.15)[lvl - 1]
    # battered mud-brick walls round a parade ground
    battered(k, -a, a - 0.5, a, a, Z, h, slope=0.1, band=None)
    battered(k, -a, -a + 0.4, -a + 0.5, a - 0.4, Z, h, slope=0.1, band=None)
    if lvl >= 2:
        battered(k, a - 0.5, -a + 0.4, a, a - 0.4, Z, h, slope=0.1, band=None)
    # the gate: two pylons
    for x in (-0.65, 0.65):
        battered(k, x - 0.4, -a, x + 0.4, -a + 0.55, Z, h + 0.6, col=SAND, slope=0.1)
        banner(k, "f", -a + 0.1, x, Z + h + 0.4, 0.14, 0.6, BLUE, trim=GOLD)
        # a tall flag mast in the pylon's recess, with a long streamer
        mx = x + (0.28 if x > 0 else -0.28)
        pole(k, (mx, -a - 0.04, Z), (mx, -a - 0.04, Z + h + 1.35), 0.035, "t_log")
        bx(k, (mx - 0.14, -a - 0.04, Z + h + 1.22), (0.26, 0.015, 0.08), (RED, GOLD)[x > 0])
        bx(k, (mx - 0.3, -a - 0.04, Z + h + 1.2), (0.12, 0.015, 0.06), (BLUE, RED)[x > 0])
        # a painted relief of the king smiting, in red, blue and gold
        on_wall(k, "f", x - 0.05, Z + 0.25, 0.3, 0.38, "t_sand_dark", -a + 0.1, depth=0.02)
        on_wall(k, "f", x - 0.08, Z + 0.3, 0.08, 0.26, RED, -a + 0.1, depth=0.03)
        on_wall(k, "f", x - 0.08, Z + 0.52, 0.09, 0.07, BLUE, -a + 0.1, depth=0.03)
        on_wall(k, "f", x + 0.06, Z + 0.45, 0.12, 0.03, GOLD, -a + 0.1, depth=0.03)
    blk(k, -0.25, -a + 0.05, Z + h + 0.05, 0.25, -a + 0.5, Z + h + 0.3, SAND)
    # the chariot and its horses' trough
    chariot(k, (0.4, 0.0, Z))
    for i in range(3):
        x = -1.0 + i * 0.35
        pole(k, (x, 0.6, Z), (x, 0.6, Z + 0.7), 0.035, "t_log")
        cone(k, (x, 0.6, Z + 0.7), 0.04, 0.1, "t_bronze", sides=4)
    flag(k, (-1.2, 0.1, Z), 1.6, BLUE, w=0.32, fh=0.24)
    if lvl == 3:
        for (x, y) in ((-a + 0.3, a - 0.3), (a - 0.3, a - 0.3)):
            battered(k, x - 0.35, y - 0.35, x + 0.35, y + 0.35, Z, h + 0.7, col=SAND, slope=0.08)
        brazier(k, (-1.2, -1.0, Z), 0.45)
        brazier(k, (1.2, -1.0, Z), 0.45)


def chariot(k, c):
    c = V(*c)
    cb(k, c + V(0, 0, 0.32), (0.34, 0.3, 0.22), "t_gold", bevel=0.2)
    for s in (-1, 1):
        cyl(k, c + V(s * 0.19, 0.04, 0.2), c + V(s * 0.23, 0.04, 0.2), 0.2, "t_log_dark", sides=8)
    pole(k, c + V(0, -0.15, 0.25), c + V(0, -0.7, 0.32), 0.04, "t_log_dark")


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, "t_sand_dark", col2="t_sand")
    obelisk(k, (0.2, 0.25, Z), (1.6, 2.1, 2.4)[lvl - 1], 0.26)
    if lvl >= 2:
        sphinx(k, (-0.5, -0.4, Z), 0.9)
        palm(k, (0.6, -0.6, Z), 0.9)
    if lvl == 3:
        obelisk(k, (-0.6, 0.55, Z), 1.6, 0.2)
        sphinx(k, (0.55, -0.15, Z), 0.8, rot=90)
    if lvl == 1:
        palm(k, (-0.55, -0.45, Z), 0.9)


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    pad(k, L, "t_sand_dark", col2="t_sand")
    if lvl == 1:
        top = battered(k, -0.4, -0.4, 0.4, 0.4, Z, 0.45, col=SAND, slope=0.05)
    elif lvl == 2:
        blk(k, -0.65, -0.65, Z, 0.65, 0.65, Z + 0.15, SAND_D)
        top = battered(k, -0.42, -0.42, 0.42, 0.42, Z + 0.15, 0.5, col=SAND, slope=0.05)
    else:
        blk(k, -0.85, -0.85, Z, 0.85, 0.85, Z + 0.12, SAND_D)
        blk(k, -0.65, -0.65, Z + 0.12, 0.65, 0.65, Z + 0.24, SAND)
        top = battered(k, -0.42, -0.42, 0.42, 0.42, Z + 0.24, 0.55, col=SAND, slope=0.05, band="t_paint_red")
        sphinx(k, (-0.62, -0.25, Z + 0.24), 0.55)
        sphinx(k, (0.25, -0.62, Z + 0.24), 0.55, rot=90)
        for x, y in ((-0.7, 0.7), (0.7, -0.7)):
            brazier(k, (x, y, Z + 0.24), 0.4)
    bx(k, (0, -0.37, top - 0.3), (0.3, 0.02, 0.12), GOLD)
    k.meta["statue"] = (0, 0, top)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    """The pyramid: a step pyramid with a building ramp (L1), the smooth white-cased pyramid (L2), the gold capstone,
    the sphinx and obelisks (L3)."""
    pad(k, L, "t_sand_dark", col2="t_sand")
    base, h = 4.6, (2.2, 3.1, 3.1)[lvl - 1]
    cx, cy = 0.25, 0.3
    if lvl == 1:
        n = 5
        for i in range(n):
            s = base * (1 - i / n * 0.92)
            blk(k, cx - s / 2, cy - s / 2, Z + h * i / n, cx + s / 2, cy + s / 2, Z + h * (i + 1) / n,
                (SAND, SAND_D)[i % 2], taper=(0.93, 0.93))
        # the mud-brick ramp and blocks waiting at its foot
        add_faces(k, [(-0.5, -2.9, Z), (0.1, -2.9, Z), (0.1, cy - base / 2 + 0.3, Z + 1.3), (-0.5, cy - base / 2 + 0.3, Z + 1.3),
                      (-0.5, cy - base / 2 + 0.3, Z), (0.1, cy - base / 2 + 0.3, Z)],
                  [[0, 1, 2, 3], [1, 5, 2], [0, 3, 4]], [MUD, MUD_D, MUD_D])
        for i in range(4):
            cb(k, (0.6 + i * 0.35, -2.4, Z + 0.12), (0.28, 0.26, 0.24), SAND, bevel=0.08)
    else:
        top = (cx, cy, Z + h)
        v = [(cx - base / 2, cy - base / 2, Z), (cx + base / 2, cy - base / 2, Z), (cx + base / 2, cy + base / 2, Z),
             (cx - base / 2, cy + base / 2, Z), top]
        add_faces(k, v, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], ["t_limestone"] * 4)
        # courses as faint bands
        for i in range(1, 6):
            f = i / 6
            s = base * (1 - f)
            z = Z + h * f
            blk(k, cx - s / 2 - 0.01, cy - s / 2 - 0.02, z - 0.015, cx + s / 2 + 0.02, cy - s / 2 + 0.01, z + 0.0, "t_limestone_dark")
            blk(k, cx + s / 2 - 0.01, cy - s / 2 - 0.01, z - 0.015, cx + s / 2 + 0.02, cy + s / 2 + 0.01, z + 0.0, "t_limestone_dark")
        if lvl == 3:
            cone(k, (cx, cy, Z + h - 0.55), 0.55 * 0.5 * 1.41 * base / h * 0.33, 0.56, GOLD, sides=4, twist=math.pi / 4)
    if lvl >= 2:
        # the temple pylon at the causeway's foot
        for x in (-1.6, -0.5):
            battered(k, x - 0.45, -2.95, x + 0.45, -2.45, Z, 1.2, col=SAND, slope=0.1)
            banner(k, "f", -2.85, x, Z + 1.1, 0.14, 0.7, BLUE, trim=GOLD)
        blk(k, -1.15, -2.9, Z, -0.95, -2.5, Z + 0.9, SAND_D)
    if lvl == 3:
        sphinx(k, (1.9, -2.2, Z), 2.4, rot=0)
        obelisk(k, (-2.7, -1.2, Z), 2.0, 0.26)
        obelisk(k, (-2.7, 0.2, Z), 2.0, 0.26)
        palm(k, (2.7, -0.6, Z), 1.1)
        palm(k, (2.7, -2.7, Z), 1.0)
