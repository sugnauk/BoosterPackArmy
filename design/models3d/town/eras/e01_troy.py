"""Era 1, Bronze Age Troy: limewashed mudbrick on limestone footings, timber-laced walls with round beam ends, flat
roofs with parapets, red downward-tapering Minoan columns, Trojan blue cloth and bronze.
Signatures: homes = stacked flat-roof cubes; food = beehive silos; workshop = a bronze foundry with a shaft furnace;
market = a stoa of red columns; barracks = battered stone towers; decor = horned altar; wonder = the Scaean gate, the
megaron and the Horse."""
import math

from town.lib import (V, grow, amphora, awning, banner, blk, brazier, building, bx, cart, cb, cone, crate, cyl, door, dome,
                      field, flag, flat_roof, gable, on_wall, pad, pole, pot, quad2, sack, smoke, stall, style, tree,
                      windows)

ERA = "troy"
style(ERA, pad="t_rammed", road="packed")
Z = 0.05
WALL, FOOT, BEAM, ROOF = "t_plaster_warm", "t_limestone", "t_log_dark", "t_rammed"


def house(k, x0, y0, x1, y1, z0, h, wall=WALL, foot=True, ends=True, parapet=True, band="t_paint_red"):
    """A Bronze Age cube: limestone footing, limewashed walls, a timber beam course with round beam ends, a flat roof."""
    if foot:
        blk(k, x0 - 0.04, y0 - 0.04, z0, x1 + 0.04, y1 + 0.04, z0 + 0.18, FOOT, bevel=0.15)
        zb = z0 + 0.18
    else:
        zb = z0
    blk(k, x0, y0, zb, x1, y1, z0 + h, wall, bevel=0.04)
    if band:
        blk(k, x0 - 0.01, y0 - 0.01, z0 + h - 0.2, x1 + 0.01, y1 + 0.01, z0 + h - 0.15, band)
    blk(k, x0 - 0.03, y0 - 0.03, z0 + h - 0.1, x1 + 0.03, y1 + 0.03, z0 + h, BEAM)
    if ends:
        n = max(2, int((x1 - x0) / 0.2))
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            cyl(k, (x, y0 - 0.02, z0 + h - 0.05), (x, y0 - 0.09, z0 + h - 0.05), 0.035, "t_log_end", sides=6)
        n = max(2, int((y1 - y0) / 0.2))
        for i in range(n):
            y = y0 + (y1 - y0) * (i + 0.5) / n
            cyl(k, (x1 + 0.02, y, z0 + h - 0.05), (x1 + 0.09, y, z0 + h - 0.05), 0.035, "t_log_end", sides=6)
    blk(k, x0 - 0.05, y0 - 0.05, z0 + h, x1 + 0.05, y1 + 0.05, z0 + h + 0.06, ROOF)
    if parapet:
        for a in ((x0 - 0.05, y0 - 0.05, x1 + 0.05, y0 + 0.03), (x0 - 0.05, y1 - 0.03, x1 + 0.05, y1 + 0.05),
                  (x0 - 0.05, y0 - 0.05, x0 + 0.03, y1 + 0.05), (x1 - 0.03, y0 - 0.05, x1 + 0.05, y1 + 0.05)):
            blk(k, a[0], a[1], z0 + h + 0.06, a[2], a[3], z0 + h + 0.14, wall)
    return z0 + h + 0.06


def minoan_column(k, c, h, r=0.07, col="t_paint_red", cap="t_qin_black"):
    """The Aegean column: red, wider at the top than the foot, a black cushion capital."""
    c = V(*c)
    cyl(k, c, c + V(0, 0, h - 0.1), r * 0.75, col, r1=r, sides=8)
    cyl(k, c + V(0, 0, h - 0.1), c + V(0, 0, h - 0.04), r * 1.5, cap, r1=r * 1.6, sides=8)
    bx(k, c + V(0, 0, h - 0.02), (r * 3.2, r * 3.2, 0.04), cap)


def horns(k, c, s=1.0, col="t_white"):
    """Horns of consecration."""
    c = V(*c)
    bx(k, c + V(0, 0, 0.03 * s), (0.3 * s, 0.1 * s, 0.06 * s), col)
    for sx in (-1, 1):
        k.beam(c + V(sx * 0.1 * s, 0, 0.05 * s), c + V(sx * 0.15 * s, 0, 0.22 * s), 0.06 * s, 0.08 * s, col, "root")


def shield(k, face, plane, a, z, r=0.13, col="t_bronze"):
    if face == "f":
        cyl(k, (a, plane - 0.01, z), (a, plane - 0.05, z), r, col, sides=10)
        cyl(k, (a, plane - 0.05, z), (a, plane - 0.07, z), r * 0.3, "t_bronze_dark", sides=8)
    else:
        cyl(k, (plane + 0.01, a, z), (plane + 0.05, a, z), r, col, sides=10)
        cyl(k, (plane + 0.05, a, z), (plane + 0.07, a, z), r * 0.3, "t_bronze_dark", sides=8)


def ladder(k, p0, p1, w=0.14, col="t_log"):
    p0, p1 = V(*p0), V(*p1)
    for s in (-1, 1):
        pole(k, p0 + V(s * w / 2, 0, 0), p1 + V(s * w / 2, 0, 0), 0.03, col)
    n = int((p1 - p0).length / 0.12)
    for i in range(1, n):
        q = p0 + (p1 - p0) * i / n
        pole(k, q - V(w / 2, 0, 0), q + V(w / 2, 0, 0), 0.02, col)


def roof_awning(k, x0, x1, y0, y1, z, col="t_cloth_blue"):
    for x in (x0, x1):
        for y in (y0, y1):
            pole(k, (x, y, z), (x, y, z + 0.38), 0.035, "t_log")
    quad2(k, (x0 - 0.05, y0 - 0.05, z + 0.36), (x1 + 0.05, y0 - 0.05, z + 0.36), (x1 + 0.05, y1 + 0.05, z + 0.4),
          (x0 - 0.05, y1 + 0.05, z + 0.4), col, t=0.03)


def silo(k, c, r, h, col="t_mudbrick"):
    c = V(*c)
    cyl(k, c, c + V(0, 0, 0.12), r + 0.05, FOOT, sides=10)
    cyl(k, c + V(0, 0, 0.12), c + V(0, 0, h), r, col, r1=r * 1.04, sides=10)
    dome(k, c + V(0, 0, h), r * 1.04, col, sides=10, rings=3, squash=1.1)
    cyl(k, c + V(0, 0, h + r * 1.05), c + V(0, 0, h + r * 1.2), r * 0.25, "t_mudbrick_dark", sides=8)
    bx(k, c + V(0, -r * 0.98, h * 0.55), (r * 0.6, 0.04, r * 0.7), "t_plank_dark")
    cyl(k, c + V(0, 0, h * 0.35), c + V(0, 0, h * 0.4), r * 1.05, "t_paint_red", sides=10)


# ====================================================================== buildings
@building(ERA, "homes")
def homes(k, lvl, rng, L):
    """Low flat-roofed cubes that cluster round a yard as the household grows."""
    pad(k, L, "t_grass_dark", col2="t_rammed")
    if lvl == 1:
        top = house(k, -0.55, -0.2, 0.45, 0.7, Z, 0.9)
        door(k, "f", -0.2, -0.1, 0.24, 0.45, "t_plank_dark", frame=BEAM, z=Z + 0.18)
        windows(k, "r", 0.45, 0.1, 0.5, Z + 0.6, 1, 0.12, 0.1, "t_window")
        ladder(k, (0.62, 0.0, Z), (0.5, 0.0, top + 0.1))
        roof_awning(k, -0.45, -0.05, 0.25, 0.6, top)
        amphora(k, (-0.6, -0.6, Z))
        amphora(k, (-0.4, -0.72, Z), "t_clay_dark")
        tree(k, (0.6, -0.6, Z), 0.8, rng, "cypress")
    elif lvl == 2:
        top = house(k, -0.75, 0.0, 0.25, 0.85, Z, 0.95)
        top2 = house(k, 0.2, -0.35, 0.85, 0.35, Z, 0.7, band="t_paint_blue")
        door(k, "f", 0.0, -0.4, 0.24, 0.45, "t_plank_dark", frame=BEAM, z=Z + 0.18)
        door(k, "f", -0.35, 0.5, 0.2, 0.36, "t_plank_dark", frame=BEAM, z=Z + 0.18)
        windows(k, "r", 0.85, -0.2, 0.2, Z + 0.45, 1, 0.12, 0.1, "t_window")
        windows(k, "f", 0.0, -0.7, -0.1, Z + 0.6, 1, 0.12, 0.1, "t_window")
        roof_awning(k, -0.65, -0.2, 0.15, 0.7, top, "t_cloth_blue")
        ladder(k, (0.95, 0.0, Z), (0.82, 0.0, top2 + 0.1))
        blk(k, -0.9, -0.9, Z, -0.8, -0.05, Z + 0.35, WALL)
        blk(k, -0.9, -0.9, Z, 0.1, -0.82, Z + 0.35, WALL)
        pot(k, (-0.55, -0.55, Z), "t_clay")
        amphora(k, (-0.3, -0.6, Z))
        tree(k, (0.7, -0.72, Z), 0.85, rng, "cypress")
    else:
        top = house(k, -0.85, 0.05, 0.3, 0.9, Z, 1.0)
        top2 = house(k, -0.85, 0.4, -0.1, 0.9, top - 0.06, 0.65, foot=False, band="t_paint_blue")
        top3 = house(k, 0.2, -0.45, 0.9, 0.35, Z, 0.8)
        house(k, -0.9, -0.92, -0.35, -0.35, Z, 0.6, band="t_paint_blue")
        door(k, "f", 0.05, -0.35, 0.26, 0.48, "t_plank_dark", frame=BEAM, z=Z + 0.18)
        door(k, "f", -0.45, 0.6, 0.22, 0.4, "t_plank_dark", frame=BEAM, z=Z + 0.18)
        windows(k, "r", 0.9, -0.3, 0.2, Z + 0.55, 2, 0.12, 0.1, "t_window")
        windows(k, "f", 0.4, -0.75, -0.2, top + 0.22, 2, 0.12, 0.12, "t_window")
        windows(k, "r", -0.35, -0.8, -0.45, Z + 0.35, 1, 0.1, 0.1, "t_window")
        roof_awning(k, -0.75, -0.2, 0.1, 0.35, top, "t_cloth_blue")
        roof_awning(k, 0.3, 0.8, -0.35, 0.25, top3, "t_cloth_red")
        banner(k, "f", 0.05, -0.15, top - 0.05, 0.18, 0.45, "t_cloth_blue", trim="t_gold")
        flag(k, (-0.4, 0.75, top2), 0.55, "t_cloth_blue", w=0.28, fh=0.2)
        for x in (0.45, 0.65):
            pot(k, (x, 0.1, top3), "t_clay")
        amphora(k, (-0.2, -0.75, Z))
        tree(k, (0.7, -0.75, Z), 0.9, rng, "cypress")


def food_core(k, lvl, rng):
    if lvl == 1:
        blk(k, -0.85, -0.35, Z, 0.55, 0.85, Z + 0.12, FOOT, bevel=0.1)
        silo(k, (-0.4, 0.4, Z + 0.12), 0.36, 0.75)
        silo(k, (0.2, 0.45, Z + 0.12), 0.3, 0.6)
        for i in range(3):
            sack(k, (0.4 + i * 0.15, -0.55 + i * 0.08, Z), "t_hide")
        ladder(k, (-0.4, -0.1, Z + 0.12), (-0.4, 0.02, Z + 1.0))
    elif lvl == 2:
        blk(k, -0.9, -0.2, Z, 0.85, 0.9, Z + 0.12, FOOT, bevel=0.1)
        silo(k, (-0.5, 0.5, Z + 0.12), 0.36, 0.85)
        silo(k, (0.1, 0.5, Z + 0.12), 0.32, 0.72)
        silo(k, (0.58, 0.25, Z + 0.12), 0.26, 0.6)
        field(k, -0.9, 0.2, -0.9, -0.35, "t_crop", rows=3, axis="x", z=Z, h=0.14)
        cart(k, (0.55, -0.6, Z), rot=20, load=["t_crop", "t_crop"])
    else:
        blk(k, -0.92, -0.1, Z, 0.92, 0.92, Z + 0.14, FOOT, bevel=0.1)
        for (x, y, r, h) in ((-0.55, 0.55, 0.36, 1.05), (0.05, 0.6, 0.34, 0.95), (0.6, 0.55, 0.3, 0.85), (0.6, 0.05, 0.25, 0.7)):
            silo(k, (x, y, Z + 0.14), r, h)
        house(k, -0.9, -0.2, -0.25, 0.25, Z + 0.14, 0.55, ends=False)
        field(k, -0.9, 0.3, -0.92, -0.4, "t_crop", rows=3, axis="x", z=Z, h=0.14)
        cart(k, (0.6, -0.62, Z), rot=20, load=["t_crop", "t_crop", "t_crop"])
        flag(k, (-0.55, 0.55, Z + 1.55), 0.45, "t_cloth_blue", w=0.24, fh=0.16)


def workshop_core(k, lvl, rng):
    h = 0.85 if lvl < 3 else 1.0
    top = house(k, -0.85, 0.0, 0.35, 0.85, Z, h)
    # the open front: a dark mouth with the glowing forge inside
    on_wall(k, "f", -0.3, Z + 0.18, 0.55, 0.42, "t_dark", 0.0, depth=0.04)
    bx(k, (-0.3, -0.01, Z + 0.3), (0.32, 0.05, 0.12), "glow_orange")
    # the chimney stack
    blk(k, -0.75, 0.45, top, -0.45, 0.75, top + 0.45 + 0.2 * lvl, "t_mudbrick", bevel=0.1)
    smoke(k, (-0.6, 0.6, top + 0.55 + 0.2 * lvl), n=2 + lvl, s=0.13, rng=rng)
    # anvil and ingots
    cb(k, (0.0, -0.45, Z + 0.12), (0.26, 0.16, 0.24), "t_rock_dark", bevel=0.2)
    bx(k, (0.0, -0.45, Z + 0.27), (0.3, 0.12, 0.06), "t_bronze_dark")
    for i in range(3 if lvl == 1 else 5):
        bx(k, (0.55 + (i % 3) * 0.1, -0.6 + (i // 3) * 0.05, Z + 0.03 + (i // 3) * 0.05), (0.08, 0.16, 0.05), "t_bronze")
    if lvl >= 2:
        # the shaft furnace: a clay cone with a glowing mouth and bellows
        cyl(k, (0.62, 0.35, Z), (0.62, 0.35, Z + 0.25), 0.3, "t_clay", r1=0.28, sides=9)
        cone(k, (0.62, 0.35, Z + 0.25), 0.28, 0.75, "t_clay", sides=9, r_top=0.1)
        bx(k, (0.62, 0.06, Z + 0.15), (0.14, 0.04, 0.14), "glow_orange")
        cb(k, (0.62, 0.35, Z + 1.02), (0.14, 0.14, 0.06), "glow_amber", bevel=0.3)
        smoke(k, (0.66, 0.38, Z + 1.15), n=3, s=0.12, rng=rng)
        for s_ in (-1, 1):
            cb(k, (0.62 + s_ * 0.38, 0.1, Z + 0.08), (0.16, 0.22, 0.12), "t_hide_dark", bevel=0.3)
    if lvl == 3:
        # a second furnace in an open timber shed, shields drying on a rack, the guild banner
        for x in (-0.95, -0.45):
            for y in (-0.95, -0.35):
                pole(k, (x, y, Z), (x, y, Z + 0.85 + (0.1 if y > -0.5 else 0)), 0.05, "t_log")
        quad2(k, (-1.0, -1.0, Z + 0.82), (-0.4, -1.0, Z + 0.82), (-0.4, -0.3, Z + 0.97), (-1.0, -0.3, Z + 0.97), "t_cloth_blue",
              t=0.04)
        cyl(k, (-0.7, -0.65, Z), (-0.7, -0.65, Z + 0.2), 0.2, "t_clay", r1=0.18, sides=8)
        cone(k, (-0.7, -0.65, Z + 0.2), 0.18, 0.4, "t_clay", sides=8, r_top=0.07)
        bx(k, (-0.7, -0.84, Z + 0.12), (0.1, 0.03, 0.1), "glow_orange")
        smoke(k, (-0.7, -0.65, Z + 1.05), n=3, s=0.1, rng=rng)
        for i, a in enumerate((-0.65, -0.05)):
            shield(k, "f", 0.0, a, top - 0.3, r=0.12)
        flag(k, (0.35, 0.85, top), 0.7, "t_cloth_blue", w=0.3, fh=0.22)


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_limestone_dark")
    # a stoa of red columns along the back (it lengthens at L2), stalls in front, a well
    x0, x1, y0, y1 = -1.85, (0.2 if lvl == 1 else 1.85), 0.9, 1.85
    hs = 1.15
    blk(k, x0 - 0.05, y0 - 0.25, Z, x1 + 0.05, y1 + 0.05, Z + 0.12, FOOT, bevel=0.1)
    blk(k, x0, y0 + 0.4, Z + 0.12, x1, y1, Z + hs, WALL)
    nc = 4 if lvl == 1 else 7
    for i in range(nc):
        x = x0 + 0.15 + (x1 - x0 - 0.3) * i / (nc - 1)
        minoan_column(k, (x, y0 - 0.1, Z + 0.12), hs - 0.12)
    blk(k, x0 - 0.05, y0 - 0.25, Z + hs, x1 + 0.05, y1 + 0.05, Z + hs + 0.1, BEAM)
    blk(k, x0 - 0.1, y0 - 0.3, Z + hs + 0.1, x1 + 0.1, y1 + 0.1, Z + hs + 0.18, ROOF)
    blk(k, x0 - 0.05, y0 - 0.3, Z + hs - 0.02, x1 + 0.05, y0 - 0.26, Z + hs + 0.1, "t_paint_blue")
    for i in range(2 if lvl == 1 else 4):
        on_wall(k, "f", x0 + 0.5 + i * 0.95, Z + 0.12, 0.35, 0.5, "t_dark", y0 + 0.4, depth=0.03)
    stall(k, (-1.1, -0.2, Z), 0.85, 0.55, ["t_cloth_blue", "t_cloth_white"], goods=("t_crop", "t_grape"), top=0.7)
    if lvl >= 2:
        stall(k, (1.15, -0.4, Z), 0.85, 0.55, ["t_cloth_red", "t_cloth_white"], goods=("t_bronze", "t_clay"), top=0.7)
    else:
        tree(k, (1.2, 1.2, Z), 1.2, rng, "cypress")
        tree(k, (1.5, 0.5, Z), 1.0, rng, "cypress")
    cyl(k, (0, -1.1, Z), (0, -1.1, Z + 0.22), 0.24, FOOT, sides=10)
    cyl(k, (0, -1.1, Z + 0.22), (0, -1.1, Z + 0.23), 0.17, "t_water", sides=10)
    for x in (-1.6, -1.45, 1.5, 1.65):
        amphora(k, (x, -1.35 + (0.1 if x > 0 else 0), Z))
    cart(k, (0.7, -1.55, Z), rot=0, load=["t_crop", "t_grape"])
    if lvl == 3:
        # an upper storey on the stoa and banners
        house(k, -1.85, 1.3, 0.2, 1.85, Z + hs + 0.12, 0.65, foot=False, band="t_paint_blue")
        windows(k, "f", 1.3, -1.6, 0.0, Z + hs + 0.4, 3, 0.14, 0.14, "t_window")
        for x in (-1.6, -0.6, 0.6, 1.6):
            banner(k, "f", y0 - 0.32, x, Z + hs + 0.05, 0.2, 0.42, "t_cloth_blue", trim="t_gold")
        roof_awning(k, 0.5, 1.6, 1.0, 1.7, Z + hs + 0.18, "t_cloth_red")
        stall(k, (-0.1, 0.1, Z), 0.75, 0.5, ["t_cloth_yel", "t_cloth_white"], goods=("t_bronze", "t_crop"), top=0.65)
        tree(k, (-1.6, -1.6, Z), 1.0, rng, "cypress")


def tower(k, cx, cy, w, h, top_col=FOOT, shields=True, flag_col="t_cloth_blue"):
    """A battered (sloping) limestone tower with a mudbrick upper course and a parapet."""
    blk(k, cx - w / 2, cy - w / 2, Z, cx + w / 2, cy + w / 2, Z + h * 0.55, FOOT, taper=(0.86, 0.86))
    a = w / 2 * 0.86
    blk(k, cx - a, cy - a, Z + h * 0.55, cx + a, cy + a, Z + h, WALL)
    blk(k, cx - a - 0.03, cy - a - 0.03, Z + h - 0.1, cx + a + 0.03, cy + a + 0.03, Z + h, BEAM)
    for (x0, y0, x1, y1) in ((cx - a, cy - a, cx + a, cy - a), (cx + a, cy - a, cx + a, cy + a), (cx - a, cy + a, cx + a, cy + a),
                             (cx - a, cy - a, cx - a, cy + a)):
        n = 3
        for i in range(n):
            u = (i + 0.5) / n
            bx(k, (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, Z + h + 0.08), (0.12, 0.12, 0.16), WALL)
    on_wall(k, "f", cx, Z + h * 0.65, 0.07, 0.16, "t_dark", cy - a)
    on_wall(k, "r", cy, Z + h * 0.65, 0.07, 0.16, "t_dark", cx + a)
    if shields:
        shield(k, "f", cy - a, cx, Z + h * 0.85, r=0.12)
    if flag_col:
        flag(k, (cx, cy, Z + h), 0.65, flag_col, w=0.3, fh=0.22)
    return Z + h


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_rammed")
    a = 1.8
    wh = 0.85 if lvl == 2 else 1.05
    # battered curtain walls (back and left only, open front yard), the gate on the right
    blk(k, -a, a - 0.35, Z, a, a, Z + wh, FOOT, taper=(1, 0.8))
    blk(k, -a, -a, Z, -a + 0.35, a, Z + wh, FOOT, taper=(0.8, 1))
    for x in [(-a + 0.2 + i * 0.35) for i in range(11)]:
        bx(k, (x, a - 0.15, Z + wh + 0.07), (0.16, 0.18, 0.14), WALL)
    for y in [(-a + 0.2 + i * 0.35) for i in range(10)]:
        bx(k, (-a + 0.15, y, Z + wh + 0.07), (0.18, 0.16, 0.14), WALL)
    tower(k, -1.3, 1.3, 1.0, 1.9 if lvl == 2 else 2.3)
    if lvl == 1:
        rack_spears(k, (0.3, -0.6, Z))
        rack_spears(k, (1.0, 0.2, Z))
        for x, y in ((-0.6, -0.4), (0.0, -1.1)):
            pole(k, (x, y, Z), (x, y, Z + 0.6), 0.07, "t_log")
            pole(k, (x - 0.18, y, Z + 0.45), (x + 0.18, y, Z + 0.45), 0.05, "t_log")
        for i in range(3):
            shield(k, "f", a - 0.35, -1.0 + i * 0.5, Z + 0.5, r=0.12, col=("t_bronze", "t_cloth_blue")[i % 2])
        return
    # the barrack house
    top = house(k, 0.3, 0.3, 1.7, 1.4, Z, 0.9)
    door(k, "f", 0.3, 0.75, 0.24, 0.45, "t_plank_dark", frame=BEAM, z=Z + 0.18)
    for x in (1.1, 1.45):
        shield(k, "f", 0.27, x, Z + 0.55, r=0.12)
    # low front wall with shields, training posts
    blk(k, -a, -a, Z, 0.6, -a + 0.25, Z + 0.4, FOOT, bevel=0.1)
    for i in range(5):
        shield(k, "f", -a, -1.5 + i * 0.45, Z + 0.25, r=0.11, col=("t_bronze", "t_cloth_blue")[i % 2])
    for x, y in ((-0.6, -0.4), (0.0, -0.9)):
        pole(k, (x, y, Z), (x, y, Z + 0.6), 0.07, "t_log")
        pole(k, (x - 0.18, y, Z + 0.45), (x + 0.18, y, Z + 0.45), 0.05, "t_log")
    rack_spears(k, (1.1, -0.6, Z))
    if lvl == 3:
        tower(k, 1.3, -1.35, 0.85, 1.6)
        house(k, 0.3, 0.75, 1.1, 1.4, top - 0.06, 0.65, foot=False, band="t_paint_blue")
        banner(k, "f", 0.75, 0.7, top + 0.5, 0.2, 0.45, "t_cloth_blue", trim="t_gold")
        brazier(k, (-0.25, -1.4, Z), 0.45)
        brazier(k, (0.55, -1.4, Z), 0.45)


def rack_spears(k, c):
    c = V(*c)
    pole(k, c + V(-0.26, 0, 0.36), c + V(0.26, 0, 0.36), 0.05, "t_log_dark")
    for i in range(4):
        x = -0.21 + i * 0.14
        pole(k, c + V(x, 0.05, 0), c + V(x, -0.06, 0.8), 0.03, "t_log")
        cone(k, c + V(x, -0.06, 0.8), 0.04, 0.12, "t_bronze", sides=4)


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_limestone_dark")
    # the horned altar on its stepped base
    blk(k, -0.45, -0.4, Z, 0.45, 0.4, Z + 0.15, FOOT, bevel=0.1)
    blk(k, -0.3, -0.25, Z + 0.15, 0.3, 0.25, Z + 0.5, "t_limestone", bevel=0.08)
    bx(k, (0, -0.26, Z + 0.38), (0.6, 0.03, 0.06), "t_paint_red")
    horns(k, (0, 0.05, Z + 0.5), 1.5)
    cb(k, (0, -0.08, Z + 0.58), (0.16, 0.16, 0.14), "glow_orange", bevel=0.3)
    cb(k, (0, -0.08, Z + 0.66), (0.08, 0.08, 0.08), "glow_gold", bevel=0.3)
    if lvl >= 2:
        for x in (-0.65, 0.65):
            minoan_column(k, (x, 0.35, Z), 1.1)
        bx(k, (0, 0.35, Z + 1.14), (1.6, 0.2, 0.08), BEAM)
        for x in (-0.6, 0.6):
            amphora(k, (x, -0.65, Z), "t_clay")
    if lvl == 3:
        for x in (-0.65, 0.65):
            minoan_column(k, (x, -0.55, Z), 1.1)
        blk(k, -0.85, -0.75, Z + 1.1, 0.85, 0.55, Z + 1.2, BEAM)
        blk(k, -0.9, -0.8, Z + 1.2, 0.9, 0.6, Z + 1.26, ROOF)
        bx(k, (0, -0.8, Z + 1.16), (1.75, 0.03, 0.06), "t_paint_blue")
        for x in (-0.5, 0.5):
            horns(k, (x, -0.1, Z + 1.26), 1.2)
        brazier(k, (0.65, -0.85, Z), 0.35)


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    """A round limestone altar-drum with painted bands on a stepped base; horns of consecration and braziers at L3."""
    pad(k, L, "t_grass_dark", col2="t_limestone_dark")
    z = Z
    for i in range(lvl - 1):
        s = 0.78 - i * 0.14
        blk(k, -s, -s, z, s, s, z + 0.13, (FOOT, "t_limestone_dark")[i % 2], bevel=0.1)
        z += 0.13
    r = (0.36, 0.4, 0.44)[lvl - 1]
    cyl(k, (0, 0, z), (0, 0, z + 0.08), r + 0.06, "t_limestone_dark", sides=14)
    cyl(k, (0, 0, z + 0.08), (0, 0, z + 0.5), r, FOOT, sides=14)
    for zz, c in ((0.22, "t_paint_red"), (0.34, "t_paint_blue")):
        cyl(k, (0, 0, z + zz), (0, 0, z + zz + 0.05), r + 0.012, c, sides=14)
    cyl(k, (0, 0, z + 0.5), (0, 0, z + 0.58), r + 0.06, "t_limestone_dark", sides=14)
    top = z + 0.58
    if lvl >= 2:
        shield(k, "f", -r - 0.01, 0, z + 0.12, r=0.1)
    if lvl == 3:
        for x, y in ((-0.62, -0.62), (0.62, 0.62)):
            horns(k, (x, y, Z + 0.26), 1.1)
        brazier(k, (-0.66, 0.6, Z + 0.26), 0.4)
        brazier(k, (0.62, -0.66, Z + 0.26), 0.4)
    k.meta["statue"] = (0, 0, top)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    """The walls of Troy with the Scaean gate (L1), the megaron rising on the citadel behind (L2), the Horse (L3)."""
    pad(k, L, "t_grass_dark", col2="t_rammed")
    wy = 0.55
    wh = 1.7 if lvl == 1 else 1.9
    # the ramp up to the gate
    blk(k, -0.45, -2.9, Z, 0.45, wy, Z + 0.04, "t_limestone_dark")
    for (x0, x1) in ((-2.9, -0.6), (0.6, 2.9)):
        blk(k, x0, wy - 0.4, Z, x1, wy + 0.4, Z + wh * 0.6, FOOT, taper=(1, 0.72))
        blk(k, x0, wy - 0.24, Z + wh * 0.6, x1, wy + 0.24, Z + wh, WALL)
        blk(k, x0, wy - 0.26, Z + wh - 0.25, x1, wy + 0.26, Z + wh - 0.2, "t_paint_red")
        n = int((x1 - x0) / 0.32)
        for i in range(n):
            bx(k, (x0 + 0.16 + i * 0.32, wy - 0.18, Z + wh + 0.09), (0.16, 0.1, 0.18), WALL)
    blk(k, -2.9, wy, Z, -2.3, 2.9, Z + wh * 0.6, FOOT, taper=(0.72, 1))
    blk(k, -2.84, wy, Z + wh * 0.6, -2.36, 2.9, Z + wh, WALL)
    for x in (-1.0, 1.0):
        tower_g(k, x, wy, 1.0, wh + 1.0)
    tower_g(k, -2.6, wy, 0.9, wh + 0.7)
    bx(k, (0, wy, Z + wh + 0.12), (1.3, 0.6, 0.24), BEAM)
    on_wall(k, "f", 0, Z, 0.85, 1.2, "t_dark", wy - 0.3, depth=0.04)
    for x in (-0.33, 0.33):
        on_wall(k, "f", x, Z, 0.38, 1.12, "t_plank_dark", wy - 0.33, depth=0.04)
    for x in (-2.0, -1.5, 1.5, 2.0, 2.5):
        banner(k, "f", wy - 0.25, x, Z + wh - 0.1, 0.24, 0.6, "t_cloth_blue", trim="t_gold")
    if lvl >= 2:
        # the megaron on its citadel terrace: porch of red columns, a low gabled roof
        blk(k, -1.9, 1.05, Z, 2.1, 2.95, Z + 1.0, FOOT, bevel=0.04)
        blk(k, -1.92, 1.03, Z + 0.85, 2.12, 2.97, Z + 0.92, "t_paint_red")
        top = house(k, -0.9, 1.65, 1.2, 2.85, Z + 1.0, 1.5, ends=False, parapet=False, band="t_paint_red")
        gable(k, -0.95, 1.25, 1.25, 2.9, Z + 2.5, 0.6, "t_terracotta", end=WALL, axis="y", over=0.1)
        for x in (-0.55, 0.15, 0.85):
            minoan_column(k, (x, 1.35, Z + 1.0), 1.5)
        on_wall(k, "f", 0.15, Z + 1.0, 0.5, 0.85, "t_dark", 1.65)
        bx(k, (0.15, 1.18, Z + 3.0), (0.3, 0.3, 0.08), "t_gold")
        for x in (-1.6, 1.8):
            tree(k, (x, 2.0, Z + 1.0), 1.4, rng, "cypress")
    if lvl == 3:
        grow(k, lambda: horse(k, (0, 0, 0)), s=1.45, move=(1.4, -1.6, Z))
        flag(k, (-1.0, wy, Z + wh + 1.0), 1.0, "t_cloth_blue", w=0.5, fh=0.34)
        flag(k, (1.0, wy, Z + wh + 1.0), 1.0, "t_cloth_blue", w=0.5, fh=0.34)
        brazier(k, (-0.75, -0.25, Z), 0.55)
        brazier(k, (0.75, -0.25, Z), 0.55)
        for x in (-2.2, -1.6):
            tree(k, (x, -1.9, Z), 1.1, rng, "cypress")


def tower_g(k, cx, cy, w, h):
    blk(k, cx - w / 2, cy - w / 2 - 0.1, Z, cx + w / 2, cy + w / 2, Z + h * 0.5, FOOT, taper=(0.88, 0.88))
    a = w / 2 * 0.88
    blk(k, cx - a, cy - a - 0.05, Z + h * 0.5, cx + a, cy + a, Z + h, WALL)
    blk(k, cx - a - 0.03, cy - a - 0.08, Z + h - 0.1, cx + a + 0.03, cy + a + 0.03, Z + h, BEAM)
    blk(k, cx - a - 0.01, cy - a - 0.06, Z + h - 0.24, cx + a + 0.01, cy + a + 0.01, Z + h - 0.19, "t_paint_red")
    for dx in (-a + 0.08, 0, a - 0.08):
        bx(k, (cx + dx, cy - a - 0.02, Z + h + 0.09), (0.14, 0.12, 0.18), WALL)
        bx(k, (cx + a - 0.04, cy + dx, Z + h + 0.09), (0.12, 0.14, 0.18), WALL)
    on_wall(k, "f", cx, Z + h * 0.62, 0.08, 0.2, "t_dark", cy - a - 0.05)
    shield(k, "f", cy - a - 0.05, cx, Z + h * 0.82, r=0.15)


def horse(k, c):
    """The wooden horse on its wheeled platform."""
    c = V(*c)
    W_ = "t_plank"
    D_ = "t_plank_dark"
    blk(k, c.x - 0.75, c.y - 0.35, c.z + 0.12, c.x + 0.75, c.y + 0.35, c.z + 0.22, D_)
    for x in (-0.55, 0.55):
        for y in (-0.37, 0.37):
            cyl(k, (c.x + x, c.y + y, c.z + 0.13), (c.x + x, c.y + y * 1.12, c.z + 0.13), 0.13, "t_log_dark", sides=8)
    for x in (-0.45, 0.4):
        for y in (-0.16, 0.16):
            blk(k, c.x + x - 0.08, c.y + y - 0.07, c.z + 0.22, c.x + x + 0.08, c.y + y + 0.07, c.z + 0.85, W_)
    cb(k, (c.x, c.y, c.z + 1.05), (1.25, 0.5, 0.5), W_, bevel=0.15)
    for i in range(5):
        bx(k, (c.x - 0.5 + i * 0.25, c.y - 0.255, c.z + 1.05), (0.03, 0.02, 0.46), D_)
    k.beam(c + V(0.5, 0, 1.15), c + V(0.78, 0, 1.75), 0.3, 0.26, W_, "root")
    cb(k, (c.x + 0.92, c.y, c.z + 1.82), (0.48, 0.24, 0.24), W_, bevel=0.2, rot=(0, 18, 0))
    bx(k, (c.x + 0.72, c.y, c.z + 1.6), (0.12, 0.1, 0.5), "t_log_dark", rot=(0, -30, 0))
    for y in (-0.08, 0.08):
        bx(k, (c.x + 0.8, c.y + y, c.z + 2.0), (0.06, 0.04, 0.14), D_)
    bx(k, (c.x + 0.98, c.y - 0.125, c.z + 1.86), (0.05, 0.02, 0.05), "t_dark")
    k.beam(c + V(-0.6, 0, 1.2), c + V(-0.82, 0, 0.75), 0.08, 0.08, "t_log_dark", "root")


# 2x2 lots: the 1x1 cores grown and set in a yard that fills up with each level
@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_rammed")
    grow(k, lambda: food_core(k, lvl, rng), s=1.3, move=(-0.5, 0.5, 0))
    field(k, 0.35, 1.8, -1.8, -0.5, "t_crop", rows=4, axis="y", z=Z, h=0.14)
    # the threshing floor with its hay, sacks and storage jars
    tr = (0.45, 0.6, 0.6)[lvl - 1]
    cyl(k, (1.1, 0.9, Z), (1.1, 0.9, Z + 0.06), tr, "t_limestone", sides=12)
    cyl(k, (1.1, 0.9, Z + 0.06), (1.1, 0.9, Z + 0.08), tr - 0.1, "t_hay", sides=12)
    cb(k, (1.0, 0.8, Z + 0.18), (0.3, 0.3, 0.22), "t_hay", bevel=0.4)
    for i in range(2 + lvl):
        sack(k, (-1.5 + i * 0.25, -1.5, Z), "t_hide")
    for i in range(3):
        amphora(k, (0.3 + i * 0.24, 1.6, Z), ("t_clay", "t_clay_dark")[i % 2])
    if lvl == 1:
        tree(k, (1.55, -0.15, Z), 0.9, rng, "cypress")
        cart(k, (-0.4, -1.4, Z), rot=0, load=["t_crop"])
    if lvl == 3:
        tree(k, (1.6, 1.65, Z), 1.1, rng, "cypress")
        cart(k, (-0.5, -1.4, Z), rot=0, load=["t_crop", "t_crop"])


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_rammed")
    grow(k, lambda: workshop_core(k, lvl, rng), s=1.35, move=(-0.4, 0.45, 0))
    # the ore heap and charcoal
    cb(k, (1.3, 1.25, Z + 0.15), (0.6, 0.55, 0.3), "t_rock_dark", bevel=0.45, taper=(0.5, 0.5))
    cb(k, (1.3, 0.6, Z + 0.1), (0.45, 0.4, 0.2), "t_tar", bevel=0.45, taper=(0.5, 0.5))
    for i in range(lvl + 1):
        amphora(k, (-1.5 + i * 0.25, -1.55, Z), ("t_clay", "t_clay_dark")[i % 2])
    if lvl >= 2:
        cart(k, (1.1, -0.9, Z), rot=30, load=["t_rock_dark", "t_bronze"])
    if lvl == 3:
        flag(k, (1.75, -1.75, Z), 1.6, "t_cloth_blue", w=0.34, fh=0.24)
