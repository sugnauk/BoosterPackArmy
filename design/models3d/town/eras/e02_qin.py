"""Era 2, Qin China: grey-tiled roofs with sweeping upturned eaves, red lacquered columns, white plaster, black trim,
rammed-earth walls, stone podiums, red lanterns and black Qin banners.
Signatures: homes = a courtyard house; food = water-filled rice terraces; workshop = a dragon kiln and terracotta
warriors; market = a paifang street with lantern strings; barracks = rammed-earth walls with a gate tower;
decor = a garden pavilion; wonder = the great pagoda."""
import math

from town.lib import (V, banner, blk, bush, building, bx, cart, cb, cone, crate, cyl, door, field, flag, grow, hip,
                      lantern, on_wall, pad, pole, pot, quad2, rock, sack, smoke, stall, style, tree, windows)

ERA = "qin"
style(ERA, pad="t_rammed", road="rammed")
Z = 0.05
ROOF, ROOF_D = "t_roof_grey", "t_roof_grey_dark"
WALL, COL, TRIM, POD = "t_plaster", "t_lacquer", "t_qin_black", "t_stone_light"


def podium(k, x0, y0, x1, y1, h=0.18, col=POD):
    blk(k, x0, y0, Z, x1, y1, Z + h, col, bevel=0.08)
    return Z + h


def hall(k, x0, y0, x1, y1, z, h, roof_h=0.5, over=0.22, lift=0.16, cols=True, wall=WALL, ridge=0.5, door_f=True):
    """A Qin timber hall: red columns at the corners and along the front, plaster infill, a black beam, and a hipped
    roof whose eave corners sweep up. Returns the eave height."""
    inset = 0.08
    blk(k, x0 + inset, y0 + inset, z, x1 - inset, y1 - inset, z + h, wall)
    if cols:
        n = max(2, int(round((x1 - x0) / 0.38)) + 1)
        for i in range(n):
            x = x0 + 0.05 + (x1 - x0 - 0.1) * i / (n - 1)
            cyl(k, (x, y0 + 0.05, z), (x, y0 + 0.05, z + h), 0.045, COL, sides=6)
        m = max(2, int(round((y1 - y0) / 0.38)) + 1)
        for i in range(m):
            y = y0 + 0.05 + (y1 - y0 - 0.1) * i / (m - 1)
            cyl(k, (x1 - 0.05, y, z), (x1 - 0.05, y, z + h), 0.045, COL, sides=6)
    blk(k, x0, y0, z + h - 0.09, x1, y1, z + h, TRIM)
    blk(k, x0 + 0.02, y0 - 0.01, z + h - 0.16, x1 - 0.02, y1 + 0.01, z + h - 0.12, "t_gold")
    if door_f:
        door(k, "f", y0 + inset, (x0 + x1) / 2, 0.26, min(0.5, h * 0.7), "t_lacquer_dark", frame=TRIM, z=z)
    hip(k, x0, x1, y0, y1, z + h, roof_h, ROOF, over=over, lift=lift, ridge=ridge, col2=ROOF_D, thick=0.07)
    # the ridge and its upturned end ornaments
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, d = x1 - x0 + 2 * over, y1 - y0 + 2 * over
    if w >= d:
        r = w * ridge / 2
        blk(k, cx - r - 0.02, cy - 0.04, z + h + roof_h - 0.03, cx + r + 0.02, cy + 0.04, z + h + roof_h + 0.05, TRIM)
        for s in (-1, 1):
            k.beam(V(cx + s * r, cy, z + h + roof_h), V(cx + s * (r + 0.08), cy, z + h + roof_h + 0.16), 0.06, 0.06, TRIM, "root")
    else:
        r = d * ridge / 2
        blk(k, cx - 0.04, cy - r - 0.02, z + h + roof_h - 0.03, cx + 0.04, cy + r + 0.02, z + h + roof_h + 0.05, TRIM)
        for s in (-1, 1):
            k.beam(V(cx, cy + s * r, z + h + roof_h), V(cx, cy + s * (r + 0.08), z + h + roof_h + 0.16), 0.06, 0.06, TRIM, "root")
    return z + h


def red_lantern(k, c, s=1.0):
    c = V(*c)
    cb(k, c, (0.13 * s, 0.13 * s, 0.15 * s), "glow_red", bevel=0.35)
    bx(k, c + V(0, 0, 0.09 * s), (0.08 * s, 0.08 * s, 0.03), "t_gold")
    bx(k, c - V(0, 0, 0.1 * s), (0.03, 0.03, 0.06 * s), "t_gold")


def lantern_string(k, p0, p1, n, sag=0.12):
    p0, p1 = V(*p0), V(*p1)
    pts = []
    for i in range(n + 2):
        u = i / (n + 1)
        pts.append(p0 + (p1 - p0) * u - V(0, 0, sag * 4 * u * (1 - u)))
    for a, b in zip(pts, pts[1:]):
        pole(k, a, b, 0.012, TRIM)
    for p in pts[1:-1]:
        red_lantern(k, p - V(0, 0, 0.09), 0.8)


def black_banner(k, base, h, w=0.22, fh=0.55):
    """The tall vertical Qin standard: black cloth with a red border on a crossbar."""
    base = V(*base)
    pole(k, base, base + V(0, 0, h), 0.04, "t_log_dark")
    cb(k, base + V(0, 0, h + 0.04), (0.07, 0.07, 0.1), "t_gold", bevel=0.3)
    pole(k, base + V(-0.02, -w - 0.02, h - 0.05), base + V(-0.02, 0.02, h - 0.05), 0.025, "t_log_dark")
    quad2(k, base + V(-0.02, -w, h - 0.07), base + V(-0.02, 0, h - 0.07), base + V(-0.02, 0, h - 0.07 - fh),
          base + V(-0.02, -w, h - 0.07 - fh), TRIM, t=0.03)
    quad2(k, base + V(-0.04, -w + 0.04, h - 0.11), base + V(-0.04, -0.04, h - 0.11), base + V(-0.04, -0.04, h - 0.03 - fh),
          base + V(-0.04, -w + 0.04, h - 0.03 - fh), "t_lacquer", t=0.01)


def rammed_wall(k, pts, h, t=0.3, crenel=True):
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        x0, x1 = min(xa, xb) - t / 2, max(xa, xb) + t / 2
        y0, y1 = min(ya, yb) - t / 2, max(ya, yb) + t / 2
        blk(k, x0, y0, Z, x1, y1, Z + h, "t_rammed", taper=((0.9 if x1 - x0 < y1 - y0 else 1), (0.9 if y1 - y0 < x1 - x0 else 1)))
        for zz in (0.3, 0.6):
            blk(k, x0 - 0.005, y0 - 0.005, Z + h * zz, x1 + 0.005, y1 + 0.005, Z + h * zz + 0.025, "t_rammed_dark")
        blk(k, x0, y0, Z + h, x1, y1, Z + h + 0.05, ROOF_D)
        if crenel:
            L = math.hypot(xb - xa, yb - ya)
            n = max(2, int(L / 0.26))
            for i in range(n):
                u = (i + 0.5) / n
                bx(k, (xa + (xb - xa) * u, ya + (yb - ya) * u, Z + h + 0.12), (0.13, 0.13, 0.14), "t_rammed_dark")


def warrior(k, c, rot=0):
    """A little terracotta warrior (a standing figure in clay)."""
    c = V(*c)
    cb(k, c + V(0, 0, 0.1), (0.1, 0.08, 0.2), "t_clay", bevel=0.2)
    cb(k, c + V(0, 0, 0.25), (0.13, 0.09, 0.12), "t_clay_dark", bevel=0.2)
    cb(k, c + V(0, 0, 0.36), (0.07, 0.07, 0.08), "t_clay", bevel=0.3)


def paddy(k, x0, y0, x1, y1, z, h, rows=3):
    """A rice terrace: a rammed bank holding a water surface with rows of rice shoots."""
    blk(k, x0, y0, Z, x1, y1, z + h, "t_rammed", bevel=0.05)
    blk(k, x0 + 0.05, y0 + 0.05, z + h - 0.01, x1 - 0.05, y1 - 0.05, z + h + 0.005, "t_paddy")
    for i in range(rows):
        for j in range(int((x1 - x0) / 0.16)):
            x = x0 + 0.12 + j * 0.16
            y = y0 + (y1 - y0) * (i + 0.5) / rows
            bx(k, (x, y, z + h + 0.035), (0.05, 0.05, 0.07), "t_rice")


# ====================================================================== buildings
@building(ERA, "homes")
def homes(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_rammed")
    if lvl == 1:
        top = podium(k, -0.75, -0.3, 0.6, 0.75)
        hall(k, -0.65, -0.15, 0.5, 0.65, top, 0.6, roof_h=0.42)
        windows(k, "r", 0.42, 0.05, 0.45, top + 0.25, 1, 0.14, 0.14, "t_lacquer_dark", frame=TRIM)
        red_lantern(k, (-0.45, -0.32, top + 0.48))
        pot(k, (0.6, -0.6, Z), "t_clay_dark")
        bush(k, (-0.65, -0.65, Z), 1.0)
    elif lvl == 2:
        top = podium(k, -0.85, 0.0, 0.85, 0.85)
        hall(k, -0.75, 0.15, 0.75, 0.75, top, 0.65, roof_h=0.45)
        top2 = podium(k, 0.25, -0.85, 0.85, 0.05)
        hall(k, 0.3, -0.75, 0.75, -0.05, top2, 0.5, roof_h=0.35, door_f=False)
        on_wall(k, "f", 0.53, top2, 0.2, 0.32, "t_lacquer_dark", -0.67)
        # the courtyard wall with a round moon gate
        blk(k, -0.9, -0.9, Z, -0.78, 0.0, Z + 0.45, WALL)
        blk(k, -0.9, -0.9, Z, 0.25, -0.8, Z + 0.45, WALL)
        blk(k, -0.92, -0.92, Z + 0.45, 0.25, -0.78, Z + 0.5, ROOF)
        blk(k, -0.92, -0.92, Z + 0.45, -0.76, 0.0, Z + 0.5, ROOF)
        cyl(k, (-0.35, -0.95, Z + 0.22), (-0.35, -0.75, Z + 0.22), 0.16, "t_dark", sides=10)
        red_lantern(k, (-0.15, -0.95, Z + 0.4))
        tree(k, (-0.45, -0.35, Z), 0.9, rng, "blossom")
    else:
        top = podium(k, -0.9, -0.1, 0.9, 0.9, h=0.24)
        e = hall(k, -0.8, 0.05, 0.8, 0.8, top, 0.7, roof_h=0.3, lift=0.12, ridge=0.6)
        hall(k, -0.6, 0.2, 0.6, 0.65, e + 0.3, 0.45, roof_h=0.45, over=0.18, door_f=False)
        windows(k, "f", 0.2, -0.4, 0.4, e + 0.4, 3, 0.1, 0.14, "t_lacquer_dark", frame=TRIM)
        top2 = podium(k, 0.25, -0.9, 0.9, -0.05)
        hall(k, 0.3, -0.8, 0.82, -0.1, top2, 0.55, roof_h=0.38, door_f=False)
        on_wall(k, "f", 0.56, top2, 0.2, 0.34, "t_lacquer_dark", -0.72)
        blk(k, -0.92, -0.92, Z, -0.8, -0.1, Z + 0.45, WALL)
        blk(k, -0.92, -0.92, Z, 0.25, -0.82, Z + 0.45, WALL)
        blk(k, -0.94, -0.94, Z + 0.45, 0.25, -0.8, Z + 0.5, ROOF)
        blk(k, -0.94, -0.94, Z + 0.45, -0.78, -0.1, Z + 0.5, ROOF)
        cyl(k, (-0.35, -0.97, Z + 0.22), (-0.35, -0.77, Z + 0.22), 0.16, "t_dark", sides=10)
        lantern_string(k, (-0.75, 0.0, e - 0.05), (0.25, -0.25, top2 + 0.5), 3)
        red_lantern(k, (-0.12, -0.97, Z + 0.4))
        tree(k, (-0.5, -0.45, Z), 0.85, rng, "blossom")


def food_core(k, lvl, rng):
    n = (2, 3, 3)[lvl - 1]
    hs = 0.22
    # stepped terraces climbing toward the back corner
    for i in range(n):
        y0 = -0.9 + i * (1.8 / n) * 0.75
        paddy(k, -0.9, y0, 0.25 - i * 0.05, 0.9, Z, hs * (i + 1), rows=2)
    if lvl >= 2:
        # the stilt granary with its sweeping roof
        for x in (0.4, 0.8):
            for y in (0.15, 0.75):
                pole(k, (x, y, Z), (x, y, Z + 0.4), 0.06, "t_log_dark")
        blk(k, 0.32, 0.08, Z + 0.4, 0.88, 0.82, Z + 0.46, "t_plank_dark")
        hall(k, 0.36, 0.12, 0.84, 0.78, Z + 0.46, 0.45, roof_h=0.35, over=0.12, lift=0.1, door_f=False)
        on_wall(k, "r", 0.45, Z + 0.5, 0.18, 0.3, "t_lacquer_dark", 0.76)
    else:
        cyl(k, (0.6, 0.5, Z), (0.6, 0.5, Z + 0.45), 0.25, "t_reed", sides=8)
        cone(k, (0.6, 0.5, Z + 0.45), 0.32, 0.35, "t_thatch", sides=8)
    for i in range(2 if lvl == 1 else 3):
        sack(k, (0.45 + i * 0.16, -0.55 + i * 0.06, Z), "t_linen" if False else "t_hide")
    if lvl == 3:
        # a water wheel lifting water to the top terrace
        c = V(0.62, -0.35, Z + 0.4)
        cyl(k, c + V(-0.06, 0, 0), c + V(0.06, 0, 0), 0.38, "t_plank", sides=10)
        cyl(k, c + V(-0.08, 0, 0), c + V(0.08, 0, 0), 0.3, "t_plank_dark", sides=10)
        for i in range(8):
            a = 2 * math.pi * i / 8
            bx(k, c + V(0, math.cos(a) * 0.38, math.sin(a) * 0.38), (0.14, 0.05, 0.05), "t_plank_dark", rot=(math.degrees(a), 0, 0))
        for s in (-1, 1):
            pole(k, c + V(s * 0.12, 0, -0.4), c + V(s * 0.12, 0, 0.05), 0.05, "t_log_dark")
        blk(k, 0.55, -0.85, Z, 0.7, -0.35, Z + 0.06, "t_water")
        black_banner(k, (0.85, 0.85, Z + 0.46), 0.9)


def workshop_core(k, lvl, rng):
    # the dragon kiln: a long brick tunnel climbing the slope, fire mouth at the foot, chimney at the top
    k_len = (1.1, 1.4, 1.6)[lvl - 1]
    x0 = -0.85
    for i in range(5):
        u0, u1 = i / 5, (i + 1) / 5
        y0 = -0.75 + k_len * u0
        y1 = -0.75 + k_len * u1
        zb = Z + 0.4 * u0
        cyl(k, (x0 + 0.3, y0, zb + 0.15), (x0 + 0.3, y1 + 0.02, zb + 0.15 + 0.08), 0.24, "t_brick", sides=8)
    cb(k, (x0 + 0.3, -0.8, Z + 0.12), (0.22, 0.06, 0.18), "glow_orange", bevel=0.2)
    cy = -0.75 + k_len
    blk(k, x0 + 0.18, cy - 0.12, Z, x0 + 0.42, cy + 0.12, Z + 0.95 + 0.25 * lvl, "t_brick_dark")
    smoke(k, (x0 + 0.3, cy, Z + 1.05 + 0.25 * lvl), n=3, s=0.12, rng=rng)
    # the shed where the figures are made
    top = podium(k, -0.1, 0.1, 0.85, 0.85)
    hall(k, 0.0, 0.2, 0.78, 0.78, top, 0.6, roof_h=0.4)
    # finished warriors standing in rows
    nw = (3, 6, 9)[lvl - 1]
    for i in range(nw):
        r_, c_ = divmod(i, 3)
        warrior(k, (0.05 + c_ * 0.24, -0.25 - r_ * 0.22, Z))
    if lvl >= 2:
        for i in range(3):
            pot(k, (-0.25, -0.1 + i * 0.16, Z), "t_clay")
        red_lantern(k, (0.05, 0.1, top + 0.45))
    if lvl == 3:
        hall(k, 0.1, 0.3, 0.7, 0.72, top + 0.6 + 0.3, 0.4, roof_h=0.35, over=0.15, door_f=False)
        black_banner(k, (0.85, -0.85, Z), 1.4)


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_stone_light")
    # 2x2: a market street through a paifang gate, shops on both sides
    paifang(k, 0.0, -1.55, 1.6 if lvl == 2 else 1.9)
    top = podium(k, -1.9, 0.4, -0.35, 1.9)
    hall(k, -1.8, 0.55, -0.45, 1.8, top, 0.75, roof_h=0.5)
    awning_q(k, -1.8, -0.45, 0.4)
    if lvl == 1:
        stall(k, (1.1, 0.9, Z), 0.95, 0.55, ["t_cloth_red", "t_cloth_yel"], goods=("t_jade", "t_cloth_red", "t_crop"),
              post=COL, top=0.75)
        banner_post(k, (1.6, 1.6, Z), 1.4)
        top = Z
    else:
        top = podium(k, 0.35, 0.6, 1.9, 1.9)
        hall(k, 0.45, 0.75, 1.8, 1.8, top, 0.75, roof_h=0.5)
        awning_q(k, 0.45, 1.8, 0.6)
    stall(k, (-1.15, -0.4, Z), 0.75, 0.5, ["t_cloth_red", "t_cloth_yel"], goods=("t_jade", "t_crop"), post=COL, top=0.7)
    if lvl >= 2:
        stall(k, (1.15, -0.2, Z), 0.75, 0.5, ["t_cloth_yel", "t_cloth_red"], goods=("t_cloth_red", "t_clay"), post=COL,
              top=0.7)
    lantern_string(k, (-0.45, 0.5, Z + 1.0), (0.45, 0.7, Z + 1.0), 3)
    cart(k, (0.1, -0.5, Z), rot=90, load=["t_crop", "t_hide", "t_crop"])
    for x, y in ((-1.7, -1.3), (1.6, -1.2), (1.75, -0.9)):
        crate(k, (x, y, Z))
    if lvl == 3:
        # a two-storey teahouse rising over the right-hand shops
        hall(k, 0.6, 0.95, 1.65, 1.7, top + 0.75 + 0.5, 0.55, roof_h=0.5, over=0.2, door_f=False)
        windows(k, "f", 0.95, 0.75, 1.55, top + 1.35, 3, 0.12, 0.18, "glow_window", frame=TRIM)
        lantern_string(k, (-1.8, 0.45, Z + 1.05), (-0.45, 0.45, Z + 1.05), 4)
        for x in (-1.85, 1.85):
            black_banner(k, (x, -1.85, Z), 1.6)


def banner_post(k, base, h):
    base = V(*base)
    pole(k, base, base + V(0, 0, h), 0.05, COL)
    quad2(k, base + V(0.03, -0.0, h - 0.08), base + V(0.03, -0.22, h - 0.08), base + V(0.03, -0.22, h - 0.75),
          base + V(0.03, 0.0, h - 0.75), "t_cloth_yel", t=0.03)
    bx(k, base + V(0.05, -0.11, h - 0.4), (0.02, 0.1, 0.36), "t_lacquer")
    cb(k, base + V(0, 0, h + 0.03), (0.08, 0.08, 0.08), "t_gold", bevel=0.3)


def awning_q(k, x0, x1, y):
    for i in range(int((x1 - x0) / 0.35)):
        a0 = x0 + i * 0.35
        quad2(k, (a0, y + 0.1, Z + 0.68), (a0 + 0.35, y + 0.1, Z + 0.68), (a0 + 0.35, y - 0.25, Z + 0.55),
              (a0, y - 0.25, Z + 0.55), ("t_cloth_red", "t_cloth_yel")[i % 2], t=0.03)


def paifang(k, cx, cy, h):
    """A memorial archway: two red posts on stone feet, a black lintel and a little tiled roof."""
    for s in (-1, 1):
        blk(k, cx + s * 0.6 - 0.1, cy - 0.1, Z, cx + s * 0.6 + 0.1, cy + 0.1, Z + 0.2, POD)
        cyl(k, (cx + s * 0.6, cy, Z + 0.2), (cx + s * 0.6, cy, Z + h), 0.07, COL, sides=6)
    blk(k, cx - 0.75, cy - 0.06, Z + h - 0.25, cx + 0.75, cy + 0.06, Z + h - 0.05, TRIM)
    bx(k, (cx, cy - 0.07, Z + h - 0.15), (0.45, 0.02, 0.12), "t_gold")
    hip(k, cx - 0.82, cx + 0.82, cy - 0.12, cy + 0.12, Z + h - 0.03, 0.25, ROOF, over=0.12, lift=0.12, ridge=0.8,
        col2=ROOF_D)
    for s in (-1, 1):
        red_lantern(k, (cx + s * 0.6, cy - 0.12, Z + h - 0.4))


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_rammed")
    if False:
        blk(k, -0.45, -0.35, Z, 0.45, 0.55, Z + 1.0, "t_rammed", taper=(0.82, 0.82))
        for zz in (0.3, 0.6):
            blk(k, -0.45 + 0.08 * zz / 0.5, -0.35 + 0.08 * zz / 0.5, Z + zz, 0.45 - 0.08 * zz / 0.5, 0.55 - 0.08 * zz / 0.5,
                Z + zz + 0.03, "t_rammed_dark")
        hall(k, -0.35, -0.22, 0.35, 0.45, Z + 1.0, 0.4, roof_h=0.35, over=0.15)
        door(k, "f", -0.35, 0.0, 0.24, 0.45, "t_lacquer_dark", frame=TRIM, z=Z)
        black_banner(k, (0.65, -0.55, Z), 1.35)
        crossbow_rack(k, (-0.55, -0.7, Z))
        return
    a = 1.8
    h = (0.7, 0.85, 1.05)[lvl - 1]
    rammed_wall(k, [(-a, -a + 0.4), (-a, a), (a, a)] + ([(a, -a + 0.4)] if lvl > 1 else []), h)
    if lvl > 1:
        rammed_wall(k, [(-a, -a), (-0.6, -a)], h * 0.7)
        rammed_wall(k, [(0.6, -a), (a, -a)], h * 0.7)
    # the corner tower with a pavilion
    blk(k, -1.95, 1.05, Z, -1.05, 1.95, Z + h + 0.6, "t_rammed", taper=(0.9, 0.9))
    hall(k, -1.85, 1.15, -1.15, 1.85, Z + h + 0.6, 0.45, roof_h=0.4, over=0.16)
    if lvl == 1:
        for i in range(2):
            crossbow_rack(k, (-0.6 + i * 0.7, -0.4, Z))
        black_banner(k, (1.2, -0.6, Z), 1.4)
        cb(k, (0.9, 0.8, Z + 0.15), (0.5, 0.4, 0.3), "t_plank", bevel=0.15)
        return
    # the barrack hall
    top = podium(k, -0.2, 0.2, 1.6, 1.4)
    hall(k, -0.1, 0.3, 1.5, 1.3, top, 0.65, roof_h=0.5)
    for i in range(3):
        crossbow_rack(k, (-1.0 + i * 0.6, -0.6, Z))
    for x in (-1.3, 1.3):
        black_banner(k, (x, -1.2, Z), 1.4)
    if lvl == 3:
        # the gate tower: a two-roofed pavilion over the gap
        blk(k, -0.75, -2.0, Z, 0.75, -1.6, Z + h + 0.1, "t_rammed")
        on_wall(k, "f", 0, Z, 0.55, 0.65, "t_dark", -2.0)
        e = hall(k, -0.75, -2.05, 0.75, -1.55, Z + h + 0.1, 0.5, roof_h=0.25, over=0.18, lift=0.1, ridge=0.7, door_f=False)
        hall(k, -0.55, -1.95, 0.55, -1.65, e + 0.25, 0.35, roof_h=0.35, over=0.18, door_f=False)
        for x in (-0.55, 0.55):
            red_lantern(k, (x, -2.12, Z + h + 0.35))
        for x in (-1.7, 1.7):
            black_banner(k, (x, -1.8, Z + h * 0.7), 1.0)


def crossbow_rack(k, c):
    c = V(*c)
    pole(k, c + V(-0.25, 0, 0.35), c + V(0.25, 0, 0.35), 0.05, TRIM)
    for s in (-1, 1):
        pole(k, c + V(s * 0.22, 0, 0), c + V(s * 0.22, 0, 0.4), 0.04, TRIM)
    for i in range(3):
        x = -0.14 + i * 0.14
        pole(k, c + V(x, 0.02, 0.05), c + V(x, -0.04, 0.5), 0.03, "t_log")
        bx(k, c + V(x, -0.04, 0.42), (0.16, 0.03, 0.03), "t_bronze")


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_grass")
    if lvl == 1:
        # a stone lantern, a pine and a scholar's rock
        blk(k, -0.15, -0.15, Z, 0.15, 0.15, Z + 0.08, POD)
        cyl(k, (0, 0, Z + 0.08), (0, 0, Z + 0.45), 0.06, POD, sides=6)
        blk(k, -0.16, -0.16, Z + 0.45, 0.16, 0.16, Z + 0.62, POD)
        bx(k, (0, -0.165, Z + 0.53), (0.12, 0.02, 0.1), "glow_amber")
        hip(k, -0.2, 0.2, -0.2, 0.2, Z + 0.62, 0.18, "t_stone", over=0.06, lift=0.05, ridge=0.001)
        tree(k, (0.5, 0.45, Z), 1.1, rng, "pine")
        rock(k, (-0.5, 0.4, Z), 2.4, col="t_rock_light", rot=30)
        cb(k, (-0.5, 0.4, Z + 0.4), (0.2, 0.16, 0.3), "t_rock_light", bevel=0.4, rot=(10, 0, 40))
        bush(k, (0.5, -0.5, Z), 0.9)
        return
    # a pond with a hexagonal pavilion (and a zig-zag bridge at L3)
    cyl(k, (0.2, 0.2, Z), (0.2, 0.2, Z + 0.03), 0.75, "t_stone", sides=10)
    cyl(k, (0.2, 0.2, Z + 0.03), (0.2, 0.2, Z + 0.035), 0.68, "t_water", sides=10)
    for i in range(3):
        cb(k, (0.2 + math.cos(i * 2) * 0.4, 0.2 + math.sin(i * 2) * 0.4, Z + 0.045), (0.1, 0.1, 0.02), "t_leaf", bevel=0.4)
    c = V(0.2, 0.2, Z)
    ph = 0.75 if lvl == 2 else 0.95
    cyl(k, c, c + V(0, 0, 0.15), 0.42, POD, sides=6)
    for i in range(6):
        a = 2 * math.pi * i / 6
        cyl(k, c + V(math.cos(a) * 0.34, math.sin(a) * 0.34, 0.15), c + V(math.cos(a) * 0.34, math.sin(a) * 0.34, ph),
            0.035, COL, sides=6)
    cyl(k, c + V(0, 0, ph), c + V(0, 0, ph + 0.06), 0.4, TRIM, sides=6)
    cyl(k, c + V(0, 0, ph + 0.06), c + V(0, 0, ph + 0.12), 0.56, ROOF, r1=0.46, sides=6)
    cone(k, c + V(0, 0, ph + 0.12), 0.46, 0.38, ROOF, sides=6)
    cb(k, c + V(0, 0, ph + 0.52), (0.07, 0.07, 0.1), "t_gold", bevel=0.3)
    for i in range(6):
        a = 2 * math.pi * i / 6
        k.beam(c + V(math.cos(a) * 0.5, math.sin(a) * 0.5, ph + 0.1), c + V(math.cos(a) * 0.64, math.sin(a) * 0.64, ph + 0.22),
               0.05, 0.05, ROOF_D, "root")
    tree(k, (-0.6, 0.6, Z), 1.0, rng, "pine")
    if lvl == 3:
        for (a, b) in (((-0.85, -0.55), (-0.45, -0.55)), ((-0.45, -0.55), (-0.45, -0.25)), ((-0.45, -0.25), (-0.05, -0.15))):
            blk(k, min(a[0], b[0]) - 0.07, min(a[1], b[1]) - 0.07, Z + 0.1, max(a[0], b[0]) + 0.07, max(a[1], b[1]) + 0.07,
                Z + 0.14, "t_plank")
            for p in (a, b):
                pole(k, (p[0], p[1], Z), (p[0], p[1], Z + 0.1), 0.04, COL)
        red_lantern(k, (0.2 - 0.36, 0.2 - 0.2, ph - 0.12))
        red_lantern(k, (0.2 + 0.36, 0.2 - 0.2, ph - 0.12))
        tree(k, (0.65, -0.6, Z), 0.9, rng, "blossom")


def lion(k, c, s=1.0, flip=False):
    c = V(*c)
    cb(k, c + V(0, 0, 0.08 * s), (0.22 * s, 0.26 * s, 0.16 * s), POD, bevel=0.2)
    cb(k, c + V(0, 0.04 * s, 0.22 * s), (0.16 * s, 0.14 * s, 0.2 * s), "t_stone", bevel=0.25)
    cb(k, c + V(0, -0.05 * s, 0.36 * s), (0.15 * s, 0.14 * s, 0.14 * s), "t_stone", bevel=0.35)
    cb(k, c + V(0, -0.12 * s, 0.34 * s), (0.08 * s, 0.04 * s, 0.06 * s), "t_stone_dark", bevel=0.3)


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_stone_light")
    if lvl == 1:
        top = podium(k, -0.45, -0.45, 0.45, 0.45, h=0.45, col="t_stone")
        bx(k, (0, -0.455, Z + 0.3), (0.6, 0.02, 0.06), "t_lacquer")
    elif lvl == 2:
        podium(k, -0.7, -0.7, 0.7, 0.7, h=0.15)
        blk(k, -0.45, -0.45, Z + 0.15, 0.45, 0.45, Z + 0.62, "t_stone", bevel=0.05)
        bx(k, (0, -0.455, Z + 0.48), (0.6, 0.02, 0.06), "t_lacquer")
        top = Z + 0.62
        for x, y in ((-0.6, -0.72), (0.72, 0.6)):
            lion(k, (x, y, Z + 0.15), 0.9)
    else:
        podium(k, -0.85, -0.85, 0.85, 0.85, h=0.15)
        blk(k, -0.65, -0.65, Z + 0.15, 0.65, 0.65, Z + 0.3, POD, bevel=0.08)
        blk(k, -0.42, -0.42, Z + 0.3, 0.42, 0.42, Z + 0.8, "t_stone", bevel=0.05)
        bx(k, (0, -0.425, Z + 0.68), (0.6, 0.02, 0.06), "t_gold")
        bx(k, (0, -0.425, Z + 0.55), (0.3, 0.02, 0.08), "t_lacquer")
        top = Z + 0.8
        for x, y in ((-0.7, -0.78), (0.78, 0.7)):
            lion(k, (x, y, Z + 0.15), 1.0)
        for x, y in ((-0.75, 0.7), (0.7, -0.75)):
            cyl(k, (x, y, Z + 0.15), (x, y, Z + 0.7), 0.05, COL, sides=6)
            red_lantern(k, (x, y, Z + 0.78))
    k.meta["statue"] = (0, 0, top)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    """The great pagoda (3, 5 then 7 storeys) on a stone terrace, a rammed-earth wall growing round it."""
    pad(k, L, "t_grass_dark", col2="t_stone_light")
    blk(k, -1.6, -1.6, Z, 1.6, 1.6, Z + 0.3, POD, bevel=0.05)
    blk(k, -1.3, -1.3, Z + 0.3, 1.3, 1.3, Z + 0.5, "t_stone", bevel=0.05)
    blk(k, -0.3, -1.95, Z, 0.3, -1.6, Z + 0.15, POD)
    n = (3, 5, 7)[lvl - 1]
    z = Z + 0.5
    w = 2.0
    for i in range(n):
        h = 0.62 if i == 0 else 0.42
        e = hall(k, -w / 2, -w / 2, w / 2, w / 2, z, h, roof_h=0.22, over=0.28, lift=0.2, ridge=0.001,
                 door_f=(i == 0))
        if i > 0:
            windows(k, "f", -w / 2 + 0.08, -0.15, 0.15, z + 0.12, 1, 0.12, 0.18, "glow_window" if lvl == 3 else "t_lacquer_dark",
                    frame=TRIM)
            windows(k, "r", w / 2 - 0.08, -0.15, 0.15, z + 0.12, 1, 0.12, 0.18, "glow_window" if lvl == 3 else "t_lacquer_dark",
                    frame=TRIM)
        for sx, sy in ((-1, -1), (1, -1), (1, 1)):
            red_lantern(k, (sx * (w / 2 + 0.2), sy * (w / 2 + 0.2), e - 0.12), 0.8)
        z = e + 0.18
        w *= 0.84
    # the spire
    cyl(k, (0, 0, z - 0.05), (0, 0, z + 0.9), 0.05, "t_gold", sides=6)
    for i in range(5):
        cyl(k, (0, 0, z + 0.15 + i * 0.13), (0, 0, z + 0.2 + i * 0.13), 0.12 - i * 0.015, "t_gold", sides=8)
    cb(k, (0, 0, z + 0.95), (0.12, 0.12, 0.12), "t_gold", bevel=0.4)
    if lvl >= 2:
        rammed_wall(k, [(-2.75, -2.0), (-2.75, 2.75), (2.75, 2.75), (2.75, -2.0)], 0.75)
        for x in (-2.2, 2.2):
            black_banner(k, (x, -2.3, Z), 1.6)
    if lvl == 3:
        for (x, y) in ((-2.75, 2.75), (2.75, 2.75), (2.75, -2.0), (-2.75, -2.0)):
            blk(k, x - 0.3, y - 0.3, Z, x + 0.3, y + 0.3, Z + 1.2, "t_rammed", taper=(0.9, 0.9))
            hall(k, x - 0.25, y - 0.25, x + 0.25, y + 0.25, Z + 1.2, 0.3, roof_h=0.3, over=0.12, door_f=False)
        paifang(k, 0.0, -2.45, 1.7)
        tree(k, (-1.95, -1.9, Z), 1.0, rng, "pine")
        tree(k, (1.95, -1.9, Z), 1.0, rng, "pine")


# 2x2 lots: the 1x1 cores grown and set in a yard that fills up with each level
@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_rammed")
    grow(k, lambda: food_core(k, lvl, rng), s=1.55, move=(-0.4, 0.4, 0))
    paddy(k, 0.75, -1.85, 1.85, -0.25, Z, 0.08, rows=3)
    if lvl >= 2:
        paddy(k, -1.85, -1.85, 0.6, -1.2, Z, 0.08, rows=2)
    if lvl == 3:
        for i in range(3):
            sack(k, (1.3 + i * 0.18, 0.2 + i * 0.1, Z), "t_hide")
        red_lantern(k, (1.6, 1.6, Z + 0.5))
        pole(k, (1.6, 1.6, Z), (1.6, 1.6, Z + 0.42), 0.04, COL)


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_rammed")
    grow(k, lambda: workshop_core(k, lvl, rng), s=1.45, move=(-0.3, 0.35, 0))
    for i in range(2 + lvl):
        pot(k, (1.5, -1.6 + i * 0.25, Z), ("t_clay", "t_clay_dark")[i % 2])
    if lvl >= 2:
        cart(k, (-1.2, -1.4, Z), rot=0, load=["t_clay", "t_clay", "t_clay"])
    if lvl == 3:
        for i in range(3):
            warrior(k, (0.9 + i * 0.25, -1.65, Z))
        black_banner(k, (-1.75, -0.7, Z), 1.5)
