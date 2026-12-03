"""Era 0, Campfire: hides, thatch, logs, bone and ochre. A camp of hide tents, drying racks and palisades around fires.
Signatures: homes = hide tents; food = a food cache on stilts; workshop = a hide-stretching frame and kiln;
market = a trading circle; barracks = a palisaded hunters' lodge; decor = the fire; wonder = the stone circle."""
import math

from town.lib import (V, grow, add_faces, banner, blk, bush, building, bx, cb, cone, cyl, fence, field, fire, flag, logs,
                      palisade, pad, pole, pot, quad2, rock, sack, smoke, style, tree, tri2)

ERA = "campfire"
style(ERA, pad="t_dirt", road="dirt")
Z = 0.05


def hide_tent(k, c, r, h, rng, paint="t_hide_paint", door_side=-1, tusks=False, sides=8):
    """A conical hide tent with poles poking out of the top, a painted band and a door flap on the front."""
    c = V(*c)
    cone(k, c, r, h, "t_hide", sides=sides, twist=math.pi / sides)
    if paint:
        t0, t1 = 0.32, 0.42
        cyl(k, c + V(0, 0, h * t0), c + V(0, 0, h * t1), r * (1 - t0) + 0.012, paint, r1=r * (1 - t1) + 0.012, sides=sides,
            twist=math.pi / sides)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.4
        tip = c + V(math.cos(a) * 0.09, math.sin(a) * 0.09, h + 0.18)
        pole(k, c + V(math.cos(a) * r * 0.25, math.sin(a) * r * 0.25, h * 0.75), tip, 0.03, "t_log_dark")
    # the door flap (front, -Y) and a darker opening
    fy = c.y - r * 0.82
    tri2(k, (c.x - r * 0.32, fy - 0.03, c.z), (c.x + r * 0.32, fy - 0.03, c.z), (c.x, fy + r * 0.25, c.z + h * 0.55),
         "t_dark", t=0.03)
    tri2(k, (c.x + r * 0.05, fy - 0.06, c.z), (c.x + r * 0.42, fy - 0.0, c.z), (c.x + r * 0.05, fy + r * 0.2, c.z + h * 0.5),
         "t_hide_dark", t=0.03)
    if tusks:
        for s in (-1, 1):
            p0 = c + V(s * r * 0.45, -r * 0.95, 0)
            p1 = c + V(s * r * 0.4, -r * 1.25, h * 0.45)
            p2 = c + V(s * r * 0.05, -r * 1.2, h * 0.72)
            pole(k, p0, p1, 0.06, "t_bone")
            pole(k, p1, p2, 0.05, "t_bone")


def bedroll(k, c, rot=0, col="t_hide_paint"):
    c = V(*c)
    cb(k, c + V(0, 0, 0.03), (0.34, 0.14, 0.06), "t_hide_dark", bevel=0.4, rot=(0, 0, rot))
    a = math.radians(rot)
    cyl(k, c + V(math.cos(a) * 0.16, math.sin(a) * 0.16, 0.06) - V(math.sin(a) * 0.07, -math.cos(a) * 0.07, 0),
        c + V(math.cos(a) * 0.16, math.sin(a) * 0.16, 0.06) + V(math.sin(a) * 0.07, -math.cos(a) * 0.07, 0), 0.05, col, sides=6)


def rack(k, x0, x1, y, h, items, col="t_log"):
    """A drying rack: two forked posts, a cross bar and things hanging from it (fish, meat, hides)."""
    for x in (x0, x1):
        pole(k, (x, y, Z), (x, y, Z + h), 0.04, col)
        pole(k, (x, y, Z + h - 0.02), (x - 0.05, y, Z + h + 0.06), 0.025, col)
        pole(k, (x, y, Z + h - 0.02), (x + 0.05, y, Z + h + 0.06), 0.025, col)
    pole(k, (x0 - 0.04, y, Z + h + 0.01), (x1 + 0.04, y, Z + h + 0.01), 0.03, "t_log_dark")
    n = len(items)
    for i, it in enumerate(items):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        if it == "hide":
            bx(k, (x, y, Z + h - 0.15), (0.16, 0.025, 0.28), "t_hide")
        elif it == "fish":
            cb(k, (x, y, Z + h - 0.09), (0.05, 0.04, 0.16), "t_steel", bevel=0.4)
        else:
            cb(k, (x, y, Z + h - 0.09), (0.08, 0.06, 0.14), "t_clay_dark", bevel=0.4)


def basket(k, c, fill="t_flower_red", s=1.5):
    c = V(*c)
    cyl(k, c, c + V(0, 0, 0.1 * s), 0.06 * s, "t_reed", r1=0.08 * s, sides=7)
    cb(k, c + V(0, 0, 0.11 * s), (0.11 * s, 0.11 * s, 0.05 * s), fill, bevel=0.45)


def stilt_cache(k, c, w, h, legs="t_log", roof="t_thatch", ladder=True):
    """A food cache on stilts (out of the animals' reach): a log box under a thatch roof, with a notched-log ladder."""
    c = V(*c)
    hw = w / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            pole(k, c + V(sx * hw * 0.8, sy * hw * 0.8, 0), c + V(sx * hw * 0.8, sy * hw * 0.8, h), 0.06, legs)
    blk(k, c.x - hw, c.y - hw, c.z + h, c.x + hw, c.y + hw, c.z + h + 0.05, "t_plank_dark")
    blk(k, c.x - hw * 0.85, c.y - hw * 0.85, c.z + h + 0.05, c.x + hw * 0.85, c.y + hw * 0.85, c.z + h + w * 0.5, "t_log",
        bevel=0.08)
    for i in range(3):
        z = c.z + h + 0.1 + i * w * 0.13
        bx(k, (c.x, c.y - hw * 0.86, z), (w * 0.86, 0.02, 0.025), "t_log_dark")
    cone(k, c + V(0, 0, h + w * 0.5 - 0.02), w * 0.85, w * 0.7, roof, sides=4, twist=math.pi / 4)
    if ladder:
        pole(k, c + V(hw * 0.2, -hw - 0.35, 0), c + V(hw * 0.2, -hw - 0.02, h + 0.04), 0.06, "t_log_dark")


def kiln(k, c, s=1.0, rng=None):
    c = V(*c)
    cyl(k, c, c + V(0, 0, 0.18 * s), 0.22 * s, "t_clay", r1=0.2 * s, sides=8)
    cone(k, c + V(0, 0, 0.18 * s), 0.2 * s, 0.22 * s, "t_clay", sides=8, r_top=0.06 * s)
    bx(k, c + V(0, -0.2 * s, 0.07 * s), (0.1 * s, 0.05, 0.1 * s), "glow_orange")
    smoke(k, c + V(0, 0, 0.48 * s), n=3, s=0.09 * s, rng=rng)


def frame(k, c, w, h, rot=0, hide="t_hide", paint=None):
    """A hide-stretching frame: two posts, two bars and a hide laced inside."""
    c = V(*c)
    a = math.radians(rot)
    u = V(math.cos(a), math.sin(a), 0)
    for s in (-1, 1):
        pole(k, c + u * s * w / 2, c + u * s * w / 2 + V(0, 0, h), 0.05, "t_log")
    for z in (0.12, h - 0.04):
        pole(k, c - u * (w / 2 + 0.05) + V(0, 0, z), c + u * (w / 2 + 0.05) + V(0, 0, z), 0.04, "t_log_dark")
    p = [c - u * w * 0.38 + V(0, 0, 0.18), c + u * w * 0.38 + V(0, 0, 0.18), c + u * w * 0.42 + V(0, 0, h - 0.1),
         c - u * w * 0.42 + V(0, 0, h - 0.1)]
    quad2(k, *p, hide, t=0.03)
    if paint:
        m = (p[0] + p[2]) / 2
        quad2(k, m - u * 0.07 - V(0, 0, 0.07), m + u * 0.07 - V(0, 0, 0.07), m + u * 0.07 + V(0, 0, 0.07),
              m - u * 0.07 + V(0, 0, 0.07), paint, t=0.04)


def totem(k, c, h, rng, wings=True):
    c = V(*c)
    cols = ["t_log", "t_hide_paint", "t_log", "t_ochre"]
    n = 3 if h < 1.0 else 4
    for i in range(n):
        z0 = c.z + h * i / n
        z1 = c.z + h * (i + 1) / n
        cb(k, (c.x, c.y, (z0 + z1) / 2), (0.2, 0.2, (z1 - z0) * 0.96), cols[i % 4], bevel=0.12)
        bx(k, (c.x - 0.04, c.y - 0.1, (z0 + z1) / 2 + 0.02), (0.04, 0.02, 0.04), "t_dark")
        bx(k, (c.x + 0.04, c.y - 0.1, (z0 + z1) / 2 + 0.02), (0.04, 0.02, 0.04), "t_dark")
        bx(k, (c.x, c.y - 0.11, (z0 + z1) / 2 - 0.05), (0.09, 0.03, 0.03), "t_bone")
    if wings:
        for s in (-1, 1):
            quad2(k, (c.x + s * 0.1, c.y, c.z + h * 0.82), (c.x + s * 0.42, c.y, c.z + h * 0.95),
                  (c.x + s * 0.38, c.y, c.z + h * 0.84), (c.x + s * 0.1, c.y, c.z + h * 0.7), "t_hide_paint", t=0.04)
    cb(k, (c.x, c.y, c.z + h + 0.06), (0.24, 0.16, 0.12), "t_bone", bevel=0.3)
    for s in (-1, 1):
        pole(k, (c.x + s * 0.08, c.y, c.z + h + 0.08), (c.x + s * 0.2, c.y - 0.02, c.z + h + 0.28), 0.03, "t_bone")


def log_seat(k, c, rot=0, L=0.42):
    c = V(*c)
    a = math.radians(rot)
    d = V(math.cos(a), math.sin(a), 0) * L / 2
    cyl(k, c - d + V(0, 0, 0.06), c + d + V(0, 0, 0.06), 0.06, "t_log", sides=6)


def mat_goods(k, c, w, d, goods, rng):
    c = V(*c)
    blk(k, c.x - w / 2, c.y - d / 2, Z, c.x + w / 2, c.y + d / 2, Z + 0.02, "t_hide_dark")
    for i, g in enumerate(goods):
        x = c.x - w / 2 + w * (i + 0.5) / len(goods)
        if g == "pot":
            pot(k, (x, c.y, Z), "t_clay", h=0.16)
        elif g == "pelt":
            cb(k, (x, c.y, Z + 0.04), (0.14, 0.18, 0.05), "t_hide", bevel=0.3, rot=(0, 0, 20))
        elif g == "flint":
            cb(k, (x, c.y, Z + 0.04), (0.12, 0.1, 0.07), "t_flint", bevel=0.4, rot=(0, 0, 30))
        else:
            basket(k, (x, c.y, Z), g)


# ====================================================================== the buildings
def hide_canopy(k, x0, x1, y0, y1, h, col="t_hide", trim="t_hide_paint"):
    """A hide awning on four poles, sloping down to the front (the market's signature)."""
    for x in (x0, x1):
        pole(k, (x, y0, Z), (x, y0, Z + h), 0.06, "t_log")
        pole(k, (x, y1, Z), (x, y1, Z + h + 0.25), 0.06, "t_log")
        pole(k, (x, y1, Z + h + 0.2), (x - 0.06 * (1 if x > x0 else -1), y1 + 0.02, Z + h + 0.42), 0.035, "t_log_dark")
    quad2(k, (x0 - 0.08, y0 - 0.12, Z + h - 0.05), (x1 + 0.08, y0 - 0.12, Z + h - 0.05), (x1 + 0.08, y1 + 0.05, Z + h + 0.27),
          (x0 - 0.08, y1 + 0.05, Z + h + 0.27), col, t=0.045)
    quad2(k, (x0 - 0.08, y0 - 0.12, Z + h - 0.05), (x1 + 0.08, y0 - 0.12, Z + h - 0.05), (x1 + 0.08, y0 - 0.12, Z + h - 0.16),
          (x0 - 0.08, y0 - 0.12, Z + h - 0.16), trim, t=0.04)


@building(ERA, "homes")
def homes(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_dirt")
    if lvl == 1:
        hide_tent(k, (-0.05, 0.1, Z), 0.72, 1.45, rng)
        bedroll(k, (0.62, -0.5, Z), rot=-20)
        logs(k, (0.62, 0.5, Z), n=3, L=0.4, axis="y")
        fire(k, (-0.5, -0.68, Z), 0.3, rng)
    elif lvl == 2:
        hide_tent(k, (0.48, 0.5, Z), 0.42, 0.95, rng, paint="t_ochre")
        hide_tent(k, (-0.15, 0.0, Z), 0.78, 1.7, rng)
        rack(k, 0.35, 0.85, -0.5, 0.55, ["hide", "fish", "hide"])
        bedroll(k, (-0.55, -0.72, Z), rot=10)
        fire(k, (0.05, -0.75, Z), 0.3, rng)
    else:
        hide_tent(k, (0.55, 0.55, Z), 0.42, 1.0, rng, paint="t_ochre")
        hide_tent(k, (-0.62, 0.55, Z), 0.36, 0.85, rng, paint="t_ochre")
        hide_tent(k, (-0.1, -0.02, Z), 0.8, 2.0, rng, tusks=True)
        totem(k, (0.72, -0.2, Z), 1.25, rng, wings=False)
        rack(k, 0.25, 0.75, -0.7, 0.5, ["fish", "hide"])
        fire(k, (-0.55, -0.72, Z), 0.32, rng)
        smoke(k, (-0.5, -0.7, Z + 0.4), n=3, s=0.12, rng=rng)


def food_core(k, lvl, rng):
    if lvl == 1:
        stilt_cache(k, (0.12, 0.2, Z), 0.85, 0.7)
        basket(k, (-0.6, -0.45, Z), "t_flower_red")
        basket(k, (-0.32, -0.68, Z), "t_grape")
        basket(k, (-0.7, -0.08, Z), "t_crop")
    elif lvl == 2:
        stilt_cache(k, (0.22, 0.3, Z), 0.9, 0.8)
        rack(k, -0.75, -0.05, -0.42, 0.6, ["fish", "fish", "meat", "fish"])
        for i, f in enumerate(["t_flower_red", "t_grape", "t_crop"]):
            basket(k, (0.3 + i * 0.24, -0.66 + i * 0.05, Z), f)
        field(k, -0.88, -0.3, 0.3, 0.88, "t_crop_green", rows=3, z=Z, h=0.12)
    else:
        stilt_cache(k, (0.32, 0.38, Z), 0.95, 0.9)
        stilt_cache(k, (-0.52, 0.55, Z), 0.62, 0.6, roof="t_thatch_dark", ladder=False)
        rack(k, -0.85, -0.05, -0.32, 0.65, ["fish", "meat", "fish", "meat"])
        cyl(k, (0.5, -0.55, Z), (0.5, -0.55, Z + 0.08), 0.26, "t_rock_dark", sides=8)
        cb(k, (0.5, -0.55, Z + 0.1), (0.24, 0.24, 0.06), "glow_orange", bevel=0.3)
        smoke(k, (0.5, -0.55, Z + 0.28), n=4, s=0.14, rng=rng)
        for i, f in enumerate(["t_flower_red", "t_grape", "t_crop"]):
            basket(k, (-0.72 + i * 0.24, -0.8, Z), f)


def workshop_core(k, lvl, rng):
    cb(k, (0.42, -0.5, Z + 0.12), (0.4, 0.34, 0.24), "t_rock", bevel=0.3, rot=(0, 0, 15))
    cb(k, (0.42, -0.5, Z + 0.26), (0.14, 0.1, 0.06), "t_flint", bevel=0.4, rot=(0, 0, 40))
    for i in range(4):
        cb(k, (0.1 + rng.uniform(0, 0.5), -0.8 + rng.uniform(0, 0.12), Z + 0.02), (0.09, 0.07, 0.04), "t_flint", bevel=0.4,
           rot=(0, 0, rng.uniform(0, 90)))
    if lvl == 1:
        frame(k, (-0.25, 0.3, Z), 1.0, 1.25, rot=0, paint="t_hide_paint")
        logs(k, (-0.6, -0.55, Z), n=3, L=0.4)
    elif lvl == 2:
        frame(k, (-0.3, 0.38, Z), 1.05, 1.35, rot=0, paint="t_hide_paint")
        frame(k, (0.55, 0.35, Z), 0.7, 1.0, rot=90)
        kiln(k, (-0.5, -0.45, Z), 1.5, rng)
        for i in range(2):
            pot(k, (0.0 + i * 0.18, -0.12, Z), "t_clay")
    else:
        for x in (-0.9, 0.25):
            for y in (-0.1, 0.8):
                pole(k, (x, y, Z), (x, y, Z + 1.45 + (0.3 if y > 0 else 0)), 0.07, "t_log")
        add_faces(k, [(-1.0, -0.25, Z + 1.35), (0.38, -0.25, Z + 1.35), (0.38, 0.95, Z + 1.8), (-1.0, 0.95, Z + 1.8)],
                  [[0, 1, 2, 3]], ["t_thatch"])
        blk(k, -1.0, -0.3, Z + 1.24, 0.38, -0.22, Z + 1.36, "t_thatch_dark")
        frame(k, (-0.35, 0.45, Z), 0.95, 1.15, rot=0, paint="t_hide_paint")
        frame(k, (0.62, 0.45, Z), 0.7, 1.1, rot=90, paint="t_ochre")
        kiln(k, (-0.55, -0.6, Z), 1.6, rng)
        kiln(k, (0.75, -0.05, Z), 1.1, rng)
        totem(k, (0.85, 0.8, Z), 1.0, rng, wings=False)


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_dirt")
    # 2x2: the trading circle round a trade stone, hide canopies with goods, marker poles
    for i in range(7):
        a = 2 * math.pi * i / 7 - 0.6
        log_seat(k, (math.cos(a) * 0.8 - 0.1, math.sin(a) * 0.8 - 0.2, Z), rot=math.degrees(a) + 90, L=0.5)
    cb(k, (-0.1, -0.2, Z + 0.22), (0.5, 0.44, 0.44), "t_rock_light", bevel=0.3, rot=(0, 0, 20))
    cb(k, (-0.1, -0.2, Z + 0.46), (0.3, 0.24, 0.1), "t_ochre", bevel=0.3, rot=(0, 0, 20))
    hide_canopy(k, -1.75, -0.35, 0.95, 1.7, 0.85)
    mat_goods(k, (-1.05, 1.32, 0), 1.25, 0.55, ["pelt", "pot", "t_grape", "pelt"], rng)
    if lvl >= 2:
        hide_canopy(k, 0.85, 1.75, 0.55, 1.7, 0.8, col="t_hide_dark", trim="t_ochre")
        mat_goods(k, (1.3, 1.1, 0), 0.75, 0.9, ["flint", "t_crop", "pot"], rng)
    flag(k, (1.6, -0.4, Z), 1.8, "t_hide_paint", w=0.4, fh=0.5, swallow=True)
    for x, y in ((1.3, -1.35), (1.0, -1.6), (1.5, -1.0)):
        sack(k, (x, y, Z), "t_hide", s=0.24)
    if lvl == 3:
        # the great trade canopy and a mammoth-tusk gate
        hide_canopy(k, -1.75, -0.8, -1.2, 0.3, 1.05, col="t_hide", trim="t_ochre")
        mat_goods(k, (-1.28, -0.45, 0), 0.75, 1.1, ["pelt", "pot", "t_flower_red"], rng)
        for s in (-1, 1):
            p0 = V(0.3 * s + 0.35, -1.8, Z)
            pole(k, p0, p0 + V(0.06 * s, 0.05, 0.75), 0.1, "t_bone")
            pole(k, p0 + V(0.06 * s, 0.05, 0.75), V(0.35 + 0.03 * s, -1.72, Z + 1.15), 0.09, "t_bone")
        totem(k, (1.55, 0.0, Z), 1.6, rng)
        flag(k, (-1.75, 1.75, Z), 2.0, "t_ochre", w=0.4, fh=0.5, swallow=True)


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_dirt")
    h = (0.6, 0.75, 0.95)[lvl - 1]
    a = 1.85
    palisade(k, [(-0.5, -a), (-a, -a), (-a, a), (a, a), (a, -a), (0.5, -a)], h=h, r=0.065)
    for s in (-1, 1):
        pole(k, (s * 0.5, -a, Z), (s * 0.5, -a, Z + h + 0.45), 0.12, "t_log_dark")
        cb(k, (s * 0.5, -a - 0.05, Z + h + 0.5), (0.2, 0.16, 0.18), "t_bone", bevel=0.35)
    pole(k, (-0.6, -a, Z + h + 0.32), (0.6, -a, Z + h + 0.32), 0.08, "t_log_dark")
    if lvl == 1:
        hide_tent(k, (-0.6, 0.6, Z), 0.65, 1.4, rng, paint="t_cloth_red")
        hide_tent(k, (0.6, 1.0, Z), 0.5, 1.1, rng, paint="t_cloth_red")
        flag(k, (1.2, 0.1, Z), 1.5, "t_cloth_red", w=0.32, fh=0.38, swallow=True)
        spear_rack(k, (0.5, -0.9, Z))
        return
    cyl(k, (-0.5, 0.55, Z), (-0.5, 0.55, Z + 0.4), 0.95, "t_mud", r1=0.9, sides=10)
    cone(k, (-0.5, 0.55, Z + 0.38), 0.98, 1.0, "t_thatch", sides=10, twist=0.3)
    blk(k, -0.75, -0.55, Z, -0.25, -0.2, Z + 0.42, "t_log_dark")
    bx(k, (-0.5, -0.56, Z + 0.16), (0.28, 0.02, 0.3), "t_dark")
    watch_platform(k, (1.15, 1.1, Z), 1.4 if lvl == 2 else 1.7)
    spear_rack(k, (0.9, -0.9, Z))
    spear_rack(k, (0.3, -0.9, Z))
    if lvl == 3:
        watch_platform(k, (-1.25, -1.2, Z), 1.55)
        fire(k, (0.55, -0.1, Z), 0.4, rng)
        cyl(k, (1.2, -0.15, Z), (1.2, -0.15, Z + 0.42), 0.26, "t_log", sides=8)
        cyl(k, (1.2, -0.15, Z + 0.42), (1.2, -0.15, Z + 0.46), 0.27, "t_hide", sides=8)
        cyl(k, (1.2, -0.15, Z + 0.15), (1.2, -0.15, Z + 0.22), 0.27, "t_hide_paint", sides=8)
        flag(k, (-0.5, 1.6, Z + 1.3), 0.8, "t_cloth_red", w=0.4, fh=0.45, swallow=True)
        for x in (-1.25, 1.25):
            cb(k, (x, -1.9, Z + h + 0.12), (0.16, 0.16, 0.18), "t_bone", bevel=0.35)
    else:
        flag(k, (1.15, 1.1, Z + 1.7), 0.5, "t_cloth_red", w=0.3, fh=0.3, swallow=True)


def spear_rack(k, c):
    c = V(*c)
    pole(k, c + V(-0.26, 0, 0.36), c + V(0.26, 0, 0.36), 0.05, "t_log_dark")
    for i in range(4):
        x = -0.21 + i * 0.14
        pole(k, c + V(x, 0.05, 0), c + V(x, -0.06, 0.78), 0.035, "t_log")
        cone(k, c + V(x, -0.06, 0.78), 0.04, 0.12, "t_flint", sides=4)


def watch_platform(k, c, h):
    c = V(*c)
    for sx in (-1, 1):
        for sy in (-1, 1):
            pole(k, c + V(sx * 0.32, sy * 0.32, 0), c + V(sx * 0.26, sy * 0.26, h + 0.4), 0.08, "t_log")
    blk(k, c.x - 0.4, c.y - 0.4, c.z + h, c.x + 0.4, c.y + 0.4, c.z + h + 0.08, "t_plank_dark")
    for sy in (-1, 1):
        pole(k, c + V(-0.38, sy * 0.38, h + 0.28), c + V(0.38, sy * 0.38, h + 0.28), 0.05, "t_log_dark")
    for sx in (-1, 1):
        pole(k, c + V(sx * 0.38, -0.38, h + 0.28), c + V(sx * 0.38, 0.38, h + 0.28), 0.05, "t_log_dark")
    cone(k, c + V(0, 0, h + 0.4), 0.55, 0.55, "t_thatch", sides=4, twist=math.pi / 4)
    pole(k, c + V(0.12, -0.5, 0), c + V(0.12, -0.38, h), 0.07, "t_log_dark")


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_dirt")
    s = (0.6, 0.72, 0.82)[lvl - 1]
    fire(k, (0, 0, Z), s, rng)
    for a in (0.3, 2.4, 4.3)[: (2 if lvl == 1 else 3)]:
        log_seat(k, (math.cos(a) * 0.72, math.sin(a) * 0.72, Z), rot=math.degrees(a) + 90, L=0.5)
    bedroll(k, (0.6, -0.62, Z), rot=-30)
    if lvl >= 2:
        for x in (-0.38, 0.38):
            pole(k, (x, -0.05, Z), (x, -0.05, Z + 0.62), 0.05, "t_log_dark")
        pole(k, (-0.45, -0.05, Z + 0.58), (0.45, -0.05, Z + 0.58), 0.035, "t_log_dark")
        cb(k, (0, -0.05, Z + 0.55), (0.34, 0.16, 0.16), "t_clay_dark", bevel=0.4)
    if lvl == 3:
        totem(k, (0.62, 0.6, Z), 1.75, rng)
        rock(k, (-0.75, -0.55, Z), 1.8, col="t_rock_light", rot=20)
        smoke(k, (0.05, 0.05, Z + 0.75), n=3, s=0.14, rng=rng)


def standing_stone(k, c, h, w=0.3, col="t_rock", rot=0, lean=0):
    c = V(*c)
    cb(k, c + V(0, 0, h / 2), (w, w * 0.6, h), col, bevel=0.15, rot=(lean, 0, rot), taper=(0.82, 0.82))


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_dirt")
    if lvl == 1:
        cb(k, (0, 0, Z + 0.12), (0.8, 0.7, 0.24), "t_rock", bevel=0.25, rot=(0, 0, 8))
        top = Z + 0.24
        rock(k, (0.62, -0.58, Z), 1.4)
    elif lvl == 2:
        cb(k, (0, 0, Z + 0.14), (0.95, 0.85, 0.28), "t_rock_dark", bevel=0.25, rot=(0, 0, 8))
        cb(k, (0, 0, Z + 0.38), (0.7, 0.62, 0.22), "t_rock", bevel=0.25, rot=(0, 0, -6))
        top = Z + 0.49
        for s in (-1, 1):
            standing_stone(k, (s * 0.68, 0.6, Z), 0.85, 0.22, rot=20 * s)
    else:
        cb(k, (0, 0, Z + 0.14), (1.15, 1.05, 0.28), "t_rock_dark", bevel=0.25, rot=(0, 0, 8))
        cb(k, (0, 0, Z + 0.4), (0.86, 0.78, 0.24), "t_rock", bevel=0.25, rot=(0, 0, -6))
        cb(k, (0, 0, Z + 0.6), (0.62, 0.56, 0.18), "t_rock_light", bevel=0.25, rot=(0, 0, 4))
        bx(k, (0, -0.395, Z + 0.4), (0.55, 0.02, 0.08), "t_ochre")
        top = Z + 0.69
        for s in (-1, 1):
            pole(k, (s * 0.75, -0.62, Z), (s * 0.75, -0.62, Z + 0.7), 0.06, "t_log_dark")
            cb(k, (s * 0.75, -0.62, Z + 0.78), (0.13, 0.13, 0.17), "glow_orange", bevel=0.3)
            cb(k, (s * 0.75, -0.62, Z + 0.86), (0.07, 0.07, 0.09), "glow_gold", bevel=0.3)
            standing_stone(k, (s * 0.72, 0.68, Z), 1.05, 0.24, rot=20 * s)
    k.meta["statue"] = (0, 0, top)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_dirt")
    cyl(k, (0, 0, Z), (0, 0, Z + 0.02), 2.6, "t_grass_dark", sides=16)
    n_outer = (8, 12, 14)[lvl - 1]
    R = 2.15
    hh = (1.4, 1.7, 1.9)[lvl - 1]
    for i in range(n_outer):
        a = 2 * math.pi * i / n_outer
        if lvl == 1 and i % 2:
            continue
        p = (math.cos(a) * R, math.sin(a) * R, Z)
        standing_stone(k, p, hh * (0.9 + 0.1 * ((i * 5) % 3)), 0.44, col=("t_rock", "t_rock_light")[i % 2],
                       rot=math.degrees(a) + 90)
    if lvl >= 2:
        for i in range(0, n_outer, 1 if lvl == 3 else 2):
            a0, a1 = 2 * math.pi * i / n_outer, 2 * math.pi * (i + 1) / n_outer
            if lvl == 2 and i % 4 == 2:
                continue
            p0 = V(math.cos(a0) * R, math.sin(a0) * R, Z + hh + 0.08)
            p1 = V(math.cos(a1) * R, math.sin(a1) * R, Z + hh + 0.08)
            k.beam(p0 - (p1 - p0) * 0.12, p1 + (p1 - p0) * 0.12, 0.34, 0.2, "t_rock_light", "root", up=(0, 0, 1))
    if lvl == 3:
        for a in (-0.4, 0.5, 1.4, 2.3, 3.2):
            a += math.pi / 2
            c = V(math.cos(a) * 1.25, math.sin(a) * 1.25, Z)
            t = V(-math.sin(a), math.cos(a), 0) * 0.3
            for s in (-1, 1):
                standing_stone(k, c + t * s, 2.4, 0.4, col="t_rock_dark", rot=math.degrees(a) + 90)
            k.beam(c - t * 1.8 + V(0, 0, 2.45), c + t * 1.8 + V(0, 0, 2.45), 0.38, 0.24, "t_rock", "root", up=(0, 0, 1))
        totem(k, (1.6, -1.8, Z), 1.8, rng)
        totem(k, (-1.8, 1.6, Z), 1.8, rng)
        flag(k, (-2.4, -2.2, Z), 2.0, "t_hide_paint", w=0.45, fh=0.55, swallow=True)
    s = (0.8, 1.0, 1.25)[lvl - 1]
    fire(k, (0, 0, Z), s, rng)
    if lvl >= 2:
        for i in range(4):
            a = math.pi / 2 * i + 0.4
            log_seat(k, (math.cos(a) * 1.05, math.sin(a) * 1.05, Z), rot=math.degrees(a) + 90, L=0.6)
    if lvl == 3:
        smoke(k, (0.1, 0.0, Z + 1.2), n=4, s=0.24, rng=rng)


# 2x2 lots: the 1x1 cores grown and set in a yard that fills up with each level
@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_dirt")
    grow(k, lambda: food_core(k, lvl, rng), s=1.25, move=(-0.55, 0.55, 0))
    bush(k, (1.3, 1.3, Z), 1.6, "t_leaf", "t_flower_red")
    bush(k, (1.5, 0.7, Z), 1.3, "t_leaf_dark", "t_grape")
    field(k, 0.45, 1.75, -1.75, -0.6, "t_crop_green", rows=3, z=Z, h=0.12)
    for i in range(lvl + 1):
        basket(k, (-1.3 + i * 0.3, -1.5, Z), ("t_flower_red", "t_grape", "t_crop", "t_flower_red")[i])
    if lvl >= 2:
        field(k, 0.45, 1.75, -0.4, 0.4, "t_crop", rows=2, z=Z, h=0.12)
        bush(k, (-1.5, -0.8, Z), 1.4, "t_leaf", "t_flower_red")
    if lvl == 3:
        rack(k, -0.6, 0.2, -1.1, 0.6, ["fish", "meat", "fish"])
        flag(k, (1.7, 1.7, Z), 1.5, "t_hide_paint", w=0.3, fh=0.36, swallow=True)


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, "t_grass_dark", col2="t_dirt")
    grow(k, lambda: workshop_core(k, lvl, rng), s=1.3, move=(-0.45, 0.45, 0))
    logs(k, (1.2, 1.2, Z), n=lvl + 2, L=0.6, axis="y")
    frame(k, (1.3, -0.4, Z), 0.8, 1.0, rot=90)
    for i in range(2 + lvl):
        cb(k, (0.4 + i * 0.25, -1.5, Z + 0.03), (0.2, 0.16, 0.06), "t_hide", bevel=0.3, rot=(0, 0, i * 20))
    if lvl >= 2:
        rack(k, -1.6, -0.6, -1.4, 0.6, ["hide", "hide", "hide"])
    if lvl == 3:
        kiln(k, (1.4, 0.5, Z), 1.4, rng)
        flag(k, (1.75, -1.75, Z), 1.6, "t_ochre", w=0.32, fh=0.4, swallow=True)
