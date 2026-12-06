"""Wrapper finishes: cosmetic foils for the rarer boosters (tools/gen_packs.py --finishes writes them).

Every pack shares one pouch, seal, border and badge layout, so a finish fits any wrapper: it is drawn once on the
600 x 960 canvas and shipped at 300 x 480 as two textures the foil shader (shaders/pack_foil.gdshader) lays over a
pack's back:
  fin_<id>.png      the finish's own paint, in its true colour (it goes on after the tier recolour)
  fin_<id>_fx.png   R  cut: where the wrapper is gone (a bite out of its edge, a knocked-out shard)
                    G  foil: where the sweep and the glints show on the finish
                    B  anim: what the shader animates (star glints for "glitter", the bolt's length for "charge")
                    A  stain: how strongly the back under the finish takes the finish's stain colour (soot, dye)
The boss packs' burnt wrapper (War-Scorched) stays baked into their back (wrapper.scorch), so it is not here.

Which pack wears which finish (packs.json "finish_kinds" / "finish_pools", read by scripts/deck/pack_art.gd): a fixed
finish per pack kind, otherwise one from its tier's pool, picked by the pack's own seed (its kind, style and art)."""
import math

import numpy as np
from PIL import Image, ImageDraw

import emblems as E
import wrapper as WR
from packlib import CH, CW, OH, OW, SS, blur, hexc, mask_img, mix, noise, ramp

X, Y = WR.X, WR.Y
XU, YU = X * 240, Y * 384
EDGE = np.minimum(np.minimum(XU, 240 - XU), np.minimum(YU, 384 - YU))  # design units in from the pouch's edge
SEALZ = np.maximum(WR.TOP, WR.BOT)
SEAL_H = WR.seal_height()[0]
BORDER_H, RING = WR.border_height()
BADGE = np.sqrt((XU - 32) ** 2 + (YU - 58) ** 2)  # distance from the coin badge's centre (wrapper.coin)
GLINT_CELLS = (15, 24)  # the glitter grid: one glint at most per cell (the shader hashes the cell for its timing)

# id: name, pack tier (scripts/deck/pack_tier.gd), anim (0 none, 1 glitter, 2 charge), the sweep's tint (None: the tier's)
META = {
    "frostbitten": ("Frostbitten", 2, 1, None),
    "verdigris": ("Verdigris Bronze", 2, 0, "ffd8a0"),
    "shrapnel": ("Shrapnel-Torn", 3, 0, None),
    "blood_oath": ("Blood Oath", 3, 0, "ffb0b0"),
    "gilded": ("Gilded Relic", 4, 0, "fff0b0"),
    "stormglass": ("Stormglass", 4, 2, None),
    "obsidian": ("Shattered Obsidian", 5, 0, "d8c8ff"),
    "meteor": ("Meteor Iron", 5, 1, "c8d8ff"),
}
# a fixed finish where a pack kind has an obvious one ("" = none: the boss packs keep their baked War-Scorched wrapper)
KINDS = {"boss": "", "elite": "verdigris", "premium": "frostbitten", "legend": "gilded", "general": "stormglass"}
# every other pack of tier 2 or better: one of its tier's, by the pack's seed
POOLS = {"2": ["frostbitten", "verdigris"], "3": ["shrapnel", "blood_oath"], "4": ["gilded", "stormglass"],
         "5": ["obsidian", "meteor"]}


def lit(h, k, p=24):
    return WR.lit(WR.normals(h * k), p)


def P(u, v):
    return (u * SS, v * SS)


def blank(stain_col="000000"):
    return {"rgba": np.zeros((CH, CW, 4), np.float32), "stain": np.zeros((CH, CW), np.float32), "stain_col": stain_col,
            "cut": np.zeros((CH, CW), np.float32), "foil": np.zeros((CH, CW), np.float32),
            "anim": np.zeros((CH, CW), np.float32)}


def paint(F, rgb, a):
    """rgb (a colour or an array) over the finish's paint through a."""
    a = np.clip(a, 0, 1)
    src = np.concatenate([np.broadcast_to(np.asarray(rgb, np.float32), (CH, CW, 3)), a[..., None]], -1)
    F["rgba"] = WR.over(F["rgba"], src)


def stain(F, a):
    """More of the finish's stain on the back (screened, so stains add up without going past full)."""
    a = np.clip(a, 0, 1)
    F["stain"] = 1 - (1 - F["stain"]) * (1 - a)


def lines_mask(segs, val=None):
    """Polylines drawn into an L mask (segs: [(x0, y0, x1, y1, w)] in canvas px); val: a grey value per segment."""
    im = Image.new("L", (CW, CH), 0)
    d = ImageDraw.Draw(im)
    for i, s in enumerate(segs):
        x0, y0, x1, y1, w = s
        v = 255 if val is None else int(np.clip(val[i], 0, 1) * 254) + 1
        d.line([(x0, y0), (x1, y1)], fill=v, width=max(1, int(round(w))))
        r = w / 2
        d.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=v)
    return np.asarray(im, np.float32) / 255


def voronoi(seeds):
    """(index of the nearest seed, distance to the cell's edge) per canvas pixel; seeds in canvas px."""
    pts = np.asarray(seeds, np.float32)
    gx, gy = X * CW, Y * CH
    d = np.stack([(gx - p[0]) ** 2 + (gy - p[1]) ** 2 for p in pts], 0)
    o = np.argsort(d, 0)[:2]
    d1 = np.sqrt(np.take_along_axis(d, o[:1], 0)[0])
    d2 = np.sqrt(np.take_along_axis(d, o[1:2], 0)[0])
    return o[0], (d2 - d1) / 2


def glints(F, where, chance, seed):
    """Four-point star glints for the shader's glitter, one at most per GLINT_CELLS cell and inside it (so the cell's
    hash times each glint on its own); where: 0..1 canvas mask of where they may sit."""
    rng = np.random.default_rng(seed)
    gw, gh = GLINT_CELLS
    cw, chh = CW / gw, CH / gh
    im = Image.new("L", (CW, CH), 0)
    d = ImageDraw.Draw(im)
    arm, core = 0.26 * cw, 0.05 * cw
    for j in range(gh):
        for i in range(gw):
            x = (i + 0.5) * cw + rng.uniform(-0.14, 0.14) * cw
            y = (j + 0.5) * chh + rng.uniform(-0.14, 0.14) * chh
            if rng.random() > chance or where[int(y), int(x)] < 0.4:
                continue
            for k in range(6, 0, -1):  # tapered arms (long and faint first, short and bright over them)
                t = k / 7
                v = int(255 * (1 - t) ** 1.6)
                r = arm * t
                d.line([(x - r, y), (x + r, y)], fill=v, width=2)
                d.line([(x, y - r), (x, y + r)], fill=v, width=2)
            d.ellipse([x - core * 2, y - core * 2, x + core * 2, y + core * 2], fill=255)
    a = np.maximum(np.asarray(im, np.float32) / 255, blur(np.asarray(im, np.float32) / 255, 1.2 * SS) * 0.8)
    F["anim"] = np.maximum(F["anim"], np.clip(a, 0, 1))


# ------------------------------------------------------------------------------------------------- Frostbitten
def frostbitten(seed=3):
    """Hoarfrost creeping in from the edges: rime crust, fern-like ice dendrites, a cold glaze over the whole pack;
    glints of frost glitter as it tilts."""
    F = blank("6a9ad0")
    rng = np.random.default_rng(seed)
    n = noise(seed, scale=10, octaves=5)
    cover = np.clip((26 - EDGE) / 20 + (n - 0.5) * 2.2, 0, 1)
    cover = np.maximum(cover, SEALZ * 0.55)
    segs = []

    def grow(x, y, a, ln, w, depth):
        if depth > 4 or ln < 1.2 * SS:
            return
        k = int(ln / (3 * SS)) + 1
        for _ in range(k):
            x1, y1 = x + math.cos(a) * ln / k, y + math.sin(a) * ln / k
            segs.append((x, y, x1, y1, w))
            for s in (-1, 1):
                if rng.random() < 0.85:
                    grow(x1, y1, a + s * math.radians(60), ln * 0.36 * rng.uniform(0.7, 1.1), max(1, w * 0.6), depth + 1)
            x, y = x1, y1
            a += rng.normal(0, 0.06)
    for _ in range(26):  # ferns grown in from the four edges
        side = rng.integers(4)
        if side == 0:
            x, y, a = rng.uniform(5, 235), 30, math.pi / 2
        elif side == 1:
            x, y, a = rng.uniform(5, 235), 354, -math.pi / 2
        elif side == 2:
            x, y, a = 6, rng.uniform(30, 354), 0.0
        else:
            x, y, a = 234, rng.uniform(30, 354), math.pi
        grow(x * SS, y * SS, a + rng.normal(0, 0.5), rng.uniform(18, 46) * SS, 2.4, 0)
    den = lines_mask(segs)
    den = np.clip(den * 0.9 + blur(den, 1.5 * SS) * 0.9, 0, 1)
    rime = np.clip((blur(rng.random((CH, CW)).astype(np.float32), 0.7) - 0.5) * 7 + 0.5, 0, 1)
    h = cover * 0.6 + den * 0.7 + rime * cover * 0.25
    d, sp = lit(blur(h, 1.0), 6, 30)
    ice = ramp(np.clip(0.45 + 0.35 * d + 0.6 * sp, 0, 1), [hexc("0e2a4a"), hexc("4f86b8"), hexc("bfe2ff"), hexc("f4fbff"), np.ones(3)])
    paint(F, hexc("b8dcff"), np.full((CH, CW), 0.1))  # the cold glaze
    paint(F, ice, cover ** 1.3 * 0.78)
    paint(F, mix(hexc("e8f6ff"), np.ones(3), 0.5), den * (0.35 + 0.65 * np.clip(cover * 1.4, 0, 1)))
    stain(F, np.clip(cover * 1.6, 0, 1) * 0.5)
    F["foil"] = np.clip(den * 0.9 + cover * 0.45, 0, 1)
    glints(F, cover, 0.55, seed + 1)
    return F


# ------------------------------------------------------------------------------------------------- Verdigris Bronze
def verdigris(seed=7):
    """Ancient bronze: cast-bronze seals and border, three riveted corner guards and a bezel round the badge, eaten by
    green patina that has run in streaks down the body."""
    F = blank("3aa88a")
    plates = np.zeros((CH, CW), np.float32)
    rivets = []
    for cx, cy, sx, sy in ((6, 350, 1, -1), (234, 350, -1, -1), (234, 34, -1, 1)):  # (the badge has the top left)
        def draw(dr, cx=cx, cy=cy, sx=sx, sy=sy):
            pts = [P(cx, cy), P(cx + sx * 46, cy), P(cx + sx * 40, cy + sy * 6)]
            for k in range(1, 8):  # a scalloped diagonal
                t = k / 8
                u, v = cx + sx * (40 - 40 * t), cy + sy * (6 + 40 * t)
                bump = 3.0 * math.sin(t * math.pi * 4) ** 2
                pts.append(P(u + sx * bump * 0.7, v + sy * bump * 0.7))
            pts += [P(cx + sx * 6, cy + sy * 46), P(cx, cy + sy * 52)]
            dr.polygon(pts, fill=255)
        plates = np.maximum(plates, mask_img(draw))
        rivets += [(cx + sx * 9, cy + sy * 9), (cx + sx * 30, cy + sy * 5), (cx + sx * 5, cy + sy * 30)]
    plates = np.clip((blur(plates, 1.2 * SS) - 0.5) * 4 + 0.5, 0, 1)
    rv = np.zeros((CH, CW), np.float32)
    for u, v in rivets:
        rv = np.maximum(rv, np.sqrt(np.clip(1 - ((XU - u) ** 2 + (YU - v) ** 2) / 2.6 ** 2, 0, 1)))
    hammer = noise(seed + 1, scale=30, octaves=2)
    bezel = np.clip(1.6 - np.abs(BADGE - 17.5) / 1.4, 0, 1)
    for k in range(8):
        a = k * math.pi / 4 + 0.39
        r2 = ((XU - 32 - 17.5 * math.cos(a)) ** 2 + (YU - 58 - 17.5 * math.sin(a)) ** 2) / 1.6 ** 2
        rv = np.maximum(rv, np.sqrt(np.clip(1 - r2, 0, 1)))
    plates = np.maximum(plates, bezel)
    area = np.clip(np.maximum(np.maximum(SEALZ, RING), plates), 0, 1)
    h = SEAL_H * 1.1 + BORDER_H * 1.2 + blur(plates, 2.5 * SS) * 1.4 + rv * 1.2 + hammer * 0.25 * plates
    d, sp = lit(blur(h, 0.8), 3.2, 20)
    bronze = ramp(np.clip(0.15 + 0.55 * d + 0.7 * sp, 0, 1), [hexc("140803"), hexc("4a220c"), hexc("8e4c1c"), hexc("d89048"), hexc("ffe2b8")])
    pn = noise(seed, scale=9, octaves=5)
    pat = np.clip((pn - 0.45) * 4 + (1 - np.clip(d * 1.4, 0, 1)) * 0.8, 0, 1) * area  # in the low spots
    rng = np.random.default_rng(seed)
    st = np.zeros((CH, CW), np.float32)
    for _ in range(14):  # streaks run down from the top seal
        x0 = rng.uniform(8, 232)
        ln = rng.uniform(25, 110)
        w = rng.uniform(1.2, 3.5)
        st += (np.exp(-((XU - x0 - np.sin(YU / 9 + x0) * 0.6) / w) ** 2) * np.clip(1 - (YU - 28) / ln, 0, 1) * (YU > 28)
               * rng.uniform(0.3, 0.8))
    st = np.clip(st, 0, 1) * (1 - area)
    crust = np.clip((noise(seed + 5, scale=40, octaves=2) - 0.4) * 3, 0, 1)
    patc = mix(hexc("2e8a76"), hexc("8fe0c4"), crust[..., None] * 0.7)
    paint(F, mix(bronze, patc * (0.6 + 0.5 * d[..., None]), pat[..., None] * 0.9), area)
    stain(F, st * 0.75)
    paint(F, hexc("6fcfb0"), st * 0.25)
    F["foil"] = area * (1 - pat) * 0.85
    return F


# ------------------------------------------------------------------------------------------------- Shrapnel-Torn
def shrapnel(seed=11):
    """Bullet-riddled: a burst and two strays punched through, foil petals curled back round each hole and powder
    burns about them, the cards inside showing through; two shrapnel gashes; a bite torn out of one edge."""
    F = blank("1a0e06")
    rng = np.random.default_rng(seed)
    holes = [(168, 72, 8.0), (190, 102, 7.5), (210, 132, 8.5), (38, 146, 10.0), (202, 276, 9.5)]
    inner = np.zeros((CH, CW), np.float32)
    pet = np.zeros((CH, CW), np.float32)
    pet_h = np.zeros((CH, CW), np.float32)
    soot = np.zeros((CH, CW), np.float32)
    for (u, v, r) in holes:
        dx, dy = XU - u, YU - v
        rr = np.sqrt(dx * dx + dy * dy)
        ang = np.arctan2(dy, dx)
        ph = rng.uniform(0, 6.3)
        jag = 1 + 0.12 * np.sin(ang * 7 + ph) + 0.08 * np.sin(ang * 13 + ph * 2)
        inner = np.maximum(inner, np.clip((r * jag - rr) * 2, 0, 1))
        for _ in range(rng.integers(3, 6)):  # 3-5 jagged flaps bent back, each its own length
            a0 = rng.uniform(-math.pi, math.pi)
            half = rng.uniform(0.35, 0.7)
            da = np.abs((ang - a0 + math.pi) % (2 * math.pi) - math.pi) / half
            reach = r * (1.0 + rng.uniform(0.5, 1.0) * np.clip(1 - da, 0, 1))
            f = np.clip((reach - rr) * 2, 0, 1) * (rr > r * jag * 0.97) * (da < 1)
            pet = np.maximum(pet, f)
            pet_h = np.maximum(pet_h, f * (1 - da) * np.clip((rr - r) / r, 0, 1))
        ray = 0.6 + 0.4 * np.sin(ang * 9 + ph) * np.sin(ang * 4 + 1)
        soot = np.maximum(soot, np.exp(-((rr - r) / (r * 1.8 * ray)) ** 2) * (rr > r) * 0.9)
    for (x0, y0, x1, y1) in ((140, 160, 176, 214), (14, 296, 74, 334)):  # gashes with curled lips
        n = 22
        xs = np.linspace(x0, x1, n) + rng.normal(0, 1.0, n)
        ys = np.linspace(y0, y1, n) + rng.normal(0, 1.0, n)
        w = np.sin(np.linspace(0, math.pi, n)) ** 0.7 * 6.0 + 0.5
        g = lines_mask([(xs[i] * SS, ys[i] * SS, xs[i + 1] * SS, ys[i + 1] * SS, w[i] * SS) for i in range(n - 1)])
        lip = lines_mask([(xs[i] * SS, ys[i] * SS, xs[i + 1] * SS, ys[i + 1] * SS, (w[i] + 3.2) * SS) for i in range(n - 1)])
        inner = np.maximum(inner, g)
        pet = np.maximum(pet, lip * (1 - g))
        pet_h = np.maximum(pet_h, (lip - g) * 0.8)
        soot = np.maximum(soot, blur(lip, 5 * SS) * 1.4)
    # the bite: a real cut, at the pack's silhouette
    bite = np.clip((10 - np.sqrt((XU - 243) ** 2 + ((YU - 176) / 1.7) ** 2) + (noise(seed, 40, 2) - 0.5) * 6) * 0.8, 0, 1)
    blip = np.clip(blur(bite, 2.2 * SS) * 2.2 - bite * 2, 0, 1)
    pet = np.maximum(pet, blip * 0.9)
    pet_h = np.maximum(pet_h, blip * 0.5)
    d, sp = lit(blur(pet_h, 0.8), 8, 16)
    silver = ramp(np.clip(0.18 + 0.45 * d + 0.9 * sp + pet_h * 0.3, 0, 1),
                  [hexc("101216"), hexc("383c44"), hexc("8a929e"), hexc("e6eef8"), np.ones(3)])
    # through the holes: the card backs inside, navy with a gold lattice, in the shadow of the upper-left lip
    lattice = np.maximum(np.abs(((XU + YU) / 7) % 1 - 0.5), np.abs(((XU - YU) / 7) % 1 - 0.5))
    card = mix(hexc("1a2a5a"), hexc("d8a840"), np.clip((lattice - 0.44) * 14, 0, 1)[..., None])
    shade = np.roll(np.roll(inner, int(2.5 * SS), 0), int(2.5 * SS), 1)
    card = card * (0.25 + 0.75 * shade)[..., None]
    stain(F, soot * 0.9)
    paint(F, card, inner)
    paint(F, silver, pet * (1 - inner))
    F["cut"] = bite
    F["foil"] = np.clip(pet * (1 - inner) + inner * 0.3, 0, 1)
    return F


# ------------------------------------------------------------------------------------------------- Blood Oath
def blood_oath(seed=13):
    """Sworn in blood: a crimson wax seal stamped with a skull over the badge, with drips and two silk ribbons, the
    crimps dyed oxblood, and a bloody thumbprint pressed on the foil."""
    F = blank("c0303a")
    cx, cy, R = 34, 62, 21.0
    dx, dy = XU - cx, YU - cy
    rr = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    edge = R * (1 + 0.07 * np.sin(ang * 5 + 1) + 0.05 * np.sin(ang * 11 + 2) + 0.03 * np.sin(ang * 17))
    blob = np.clip((edge - rr) * 1.2, 0, 1)
    drips = np.zeros((CH, CW), np.float32)
    for (u, ln, w) in ((22, 26, 2.6), (41, 15, 2.0), (50, 34, 3.0)):
        body = np.exp(-((XU - u) / w) ** 2) * (YU > cy) * (YU < cy + R * 0.6 + ln)
        tip = np.exp(-(((XU - u) / (w * 1.25)) ** 2 + ((YU - cy - R * 0.6 - ln) / (w * 1.3)) ** 2))
        drips = np.maximum(drips, np.clip((np.maximum(body, tip) - 0.35) * 4, 0, 1))
    wax = np.maximum(blob, drips)
    # the ribbons, under the wax: two silk tails with swallowtail ends
    rib_a = np.zeros((CH, CW), np.float32)
    rib_s = np.zeros((CH, CW), np.float32)
    for (ex, ey, wd) in ((14, 168, 10), (62, 150, 9)):
        vx, vy = ex - cx, ey - cy
        Ln = math.hypot(vx, vy)
        ux, uy = vx / Ln, vy / Ln
        along = dx * ux + dy * uy
        off = -dx * uy + dy * ux
        fold = np.sin(along / 7.0)
        half = wd / 2 * (0.85 + 0.15 * fold)
        swallow = np.abs(off) / half
        end = Ln - (1 - swallow) * 7
        m = np.clip((half - np.abs(off)) * 1.5, 0, 1) * np.clip((end - along) * 1.5, 0, 1) * (along > 0)
        rib_a = np.maximum(rib_a, m)
        rib_s = np.where(m > 0, 0.5 + 0.5 * fold * (1 - 0.3 * swallow), rib_s)
    silk = ramp(np.clip(0.15 + 0.55 * rib_s + 0.35 * np.exp(-((rib_s - 0.95) / 0.08) ** 2), 0, 1),
                [hexc("1a0004"), hexc("5a0610"), hexc("a8121e"), hexc("ff6a6a"), hexc("ffd8d8")])
    paint(F, (0, 0, 0), blur(rib_a, 2.5 * SS) * 0.45)
    paint(F, silk, rib_a)
    # the wax: a dome with a flat pressed face; the skull stands proud of it, lit hard on its upper-left edge and
    # shadowed on its lower right, on a darker pressed ground, so it reads even small
    face = R * 0.7
    pressed = np.clip((face - rr) * 1.5, 0, 1)
    rim = np.exp(-((rr - face) / 1.1) ** 2)
    sk = E.skull(cx * SS, (cy - 2.5) * SS, R * 0.46 * SS, np.ones(3), np.zeros(3))
    skm = blur(sk[..., 3] * (sk[..., :3].mean(-1) > 0.5), 0.5 * SS)
    dome = blur(wax, 2.2 * SS) * 1.4
    h = dome * (1 - pressed) + pressed * 1.1 + rim * 0.35 + skm * 0.5
    d, sp = lit(blur(h, 0.5), 10, 40)
    waxc = ramp(np.clip(0.18 + 0.5 * d + 1.1 * sp, 0, 1), [hexc("200004"), hexc("5e0812"), hexc("a8141e"), hexc("ff7070"), hexc("fff0f0")])
    ground = pressed * (1 - skm)
    waxc = mix(waxc, waxc * 0.55, ground[..., None])
    s = int(round(1.2 * SS))
    lit_edge = np.clip(skm - np.roll(np.roll(skm, s, 0), s, 1), 0, 1)
    shade_edge = np.clip(skm - np.roll(np.roll(skm, -s, 0), -s, 1), 0, 1)
    waxc = mix(waxc, hexc("ff9a90"), lit_edge[..., None] * 0.9)
    waxc = mix(waxc, hexc("1a0004"), shade_edge[..., None] * 0.8)
    paint(F, (0, 0, 0), blur(np.roll(wax, int(2 * SS), 0), 2 * SS) * 0.6)
    paint(F, waxc, wax)
    stain(F, SEALZ * 0.75)  # the crimps dyed oxblood
    # a bloody thumbprint, low on the right: a loop print, rings round a core opening into near-straight ridges below
    tx, ty, rot = 196, 226, 0.35
    u0, v0 = XU - tx, YU - ty
    u_ = u0 * math.cos(rot) + v0 * math.sin(rot)
    v_ = -u0 * math.sin(rot) + v0 * math.cos(rot)
    ex_, ey_ = u_ / 15, v_ / 20
    rp = np.sqrt(ex_ ** 2 + ey_ ** 2)
    core = np.sqrt((ex_ * 1.1) ** 2 + ((ey_ + 0.25) * 1.3) ** 2)
    ridge_f = np.where(ey_ > 0.35, ey_ * 1.6 + np.abs(ex_) * 0.3, core)
    ridges = 0.5 + 0.5 * np.sin(ridge_f * 52 + (noise(seed, 30, 2) - 0.5) * 4)
    fade = np.clip((1 - rp) * 5, 0, 1) * (0.5 + 0.5 * noise(seed + 2, 14, 3))
    pr = np.clip((ridges - 0.35) * 3, 0, 1) * fade
    smear = np.exp(-(((u_ + 2) / 5) ** 2 + ((v_ - 26) / 12) ** 2)) * 0.55 * (noise(seed + 4, 20, 2) * 0.6 + 0.4)
    paint(F, hexc("4a0006"), np.clip(pr * 0.8 + smear * 0.8, 0, 1))
    F["foil"] = np.clip(wax * sp * 2 + rib_a * 0.4, 0, 1)
    return F


# ------------------------------------------------------------------------------------------------- Gilded Relic
def gilded(seed=17):
    """A reliquary's gold leaf: laid over the seals, border and edges in flakes, cracked and flaked away to the red bole
    beneath, burnished dark where it ends so it stands off a gold pack; tooled scrollwork in the corners, gold dust."""
    F = blank("1e0a02")
    rng = np.random.default_rng(seed)
    n = noise(seed, scale=8, octaves=4)
    blk = rng.random((CH // 22 + 1, CW // 22 + 1)).astype(np.float32)
    blocky = np.asarray(Image.fromarray((blk * 255).astype(np.uint8)).resize((CW, CH), Image.NEAREST)
                        .rotate(8, resample=Image.NEAREST), np.float32) / 255
    cover = np.clip((25 - EDGE) / 10 + (n - 0.5) * 1.6 + (blocky - 0.5) * 0.9, 0, 1)
    cover = np.clip(np.maximum(cover, np.maximum(SEALZ, RING)), 0, 1)
    cover = (cover > 0.5).astype(np.float32)
    cover = np.clip((blur(cover, 0.8) - 0.5) * 3 + 0.5, 0, 1)
    _, ed = voronoi(np.c_[rng.uniform(0, CW, 260), rng.uniform(0, CH, 260)])
    crack = np.exp(-(ed / (0.32 * SS)) ** 2) * (noise(seed + 3, 12, 2) > 0.52)
    lost = np.clip((noise(seed + 4, scale=16, octaves=2) - 0.66) * 8, 0, 1) * (1 - SEALZ * 0.7)

    def scroll(dr):
        for (cx, cy, sx, sy) in ((12, 40, 1, 1), (228, 40, -1, 1), (12, 344, 1, -1), (228, 344, -1, -1)):
            for (a0, rad) in ((0, 14), (1, 9)):
                pts = []
                for k in range(60):
                    t = k / 59 * 1.7 * math.pi
                    r = rad * (1 - t / (2.4 * math.pi))
                    pts.append(P(cx + sx * (rad + 2 + r * math.cos(t + a0)), cy + sy * (rad + 2 + r * math.sin(t + a0))))
                dr.line(pts, fill=255, width=int(1.2 * SS))
            dr.line([P(cx + sx * 2, cy + sy * 2), P(cx + sx * 54, cy + sy * 2)], fill=255, width=int(1.0 * SS))
            dr.line([P(cx + sx * 2, cy + sy * 2), P(cx + sx * 2, cy + sy * 70)], fill=255, width=int(1.0 * SS))
    tool = mask_img(scroll)
    cover = np.maximum(cover, blur(tool, 2.4 * SS) * 2.2).clip(0, 1)
    leaf = cover * (1 - lost) * (1 - crack * 0.85)
    h = BORDER_H * 0.8 + SEAL_H * 0.9 + cover * 0.4 - tool * 0.5 + noise(seed + 6, 50, 2) * 0.12
    d, sp = lit(blur(h, 0.8), 3, 26)
    # a deep red-gold with hard highlights (more contrast than the tier's own gold)
    gold = ramp(np.clip(0.08 + 0.62 * d + 1.0 * sp, 0, 1), [hexc("1e0c02"), hexc("7a3c08"), hexc("d88e20"), hexc("ffe07a"), hexc("fffdf0")])
    gold = gold * (0.88 + 0.16 * blocky[..., None])
    bole = hexc("6a1e12") * (0.7 + 0.4 * n[..., None])
    # where the leaf ends: a dark burnished line on it and a soft shadow cast in onto the scene
    outline = cover * np.clip(1 - blur(cover, 1.2 * SS), 0, 1) * 3
    shadow = np.clip(blur(cover, 6 * SS) * 1.8 - cover, 0, 1)
    stain(F, shadow * 0.85)
    paint(F, bole, cover * np.clip(lost + crack, 0, 1))
    paint(F, gold, leaf)
    paint(F, hexc("2a1004"), np.clip(outline, 0, 1) * 0.9)
    paint(F, hexc("3a1c04"), tool * cover * 0.6)
    dust = (rng.random((CH, CW)) < 0.0035) * rng.random((CH, CW)) * np.clip(1 - EDGE / 60, 0.25, 1) * (1 - cover)
    dust = np.clip(blur(dust.astype(np.float32), 0.6) * 3, 0, 1)
    paint(F, hexc("ffe8a0"), dust)
    F["foil"] = np.clip(leaf + dust, 0, 1)
    return F


# ------------------------------------------------------------------------------------------------- Stormglass
def stormglass(seed=23):
    """Lightning-etched stormglass: branching bolts burnt into the foil from the corners, glowing electric blue under a
    dark storm glaze; the shader runs a charge out along them and flickers the glow."""
    F = blank("7a9ae0")
    rng = np.random.default_rng(seed)
    segs, val = [], []

    def bolt(x, y, a, ln, w, depth, dist):
        for _ in range(int(ln / (4 * SS)) + 1):
            a += rng.normal(0, 0.45)
            st = rng.uniform(2.5, 5) * SS
            x1, y1 = x + math.cos(a) * st, y + math.sin(a) * st
            segs.append((x, y, x1, y1, w))
            val.append(dist)
            dist += st
            if depth < 5 and rng.random() < 0.22:
                bolt(x1, y1, a + rng.choice([-1, 1]) * rng.uniform(0.4, 1.0), ln * rng.uniform(0.3, 0.6), max(1.0, w * 0.6),
                     depth + 1, dist)
            x, y = x1, y1
    for (x, y, a, ln) in ((4, 34, 0.9, 150), (236, 350, -2.3, 160), (236, 60, 2.5, 90), (6, 300, -0.5, 80)):
        bolt(x * SS, y * SS, a, ln * SS, 3.2, 0, 0.0)
    val = np.asarray(val)
    core = lines_mask(segs)
    glow = blur(core, 3 * SS)
    halo = blur(core, 9 * SS)
    paint(F, hexc("061428"), np.clip(1 - EDGE / 50, 0, 1) * 0.45 + 0.08)
    stain(F, np.full((CH, CW), 0.35))
    paint(F, hexc("3a6aff"), np.clip(halo * 2.2, 0, 1) * 0.45)
    paint(F, hexc("7ad8ff"), np.clip(glow * 2.6, 0, 1) * 0.8)
    paint(F, hexc("f4fcff"), core)
    F["foil"] = np.clip(glow * 2 + core, 0, 1)
    F["anim"] = lines_mask(segs, val=val / val.max())  # how far out along its bolt each pixel is
    return F


# ------------------------------------------------------------------------------------------------- Shattered Obsidian
def obsidian(seed=29):
    """Volcanic glass: the rim gone to black obsidian shards, each a flat mirror with its own reflection and a glowing
    seam; a strike in the top right has cracked the glass across the scene and knocked a shard clean out."""
    F = blank("6a6890")
    rng = np.random.default_rng(seed)
    pts = []
    while len(pts) < 110:
        u, v = rng.uniform(-10, 250), rng.uniform(-10, 394)
        e = min(u, 240 - u, v, 384 - v)
        if e < 30 and rng.random() < (1 - e / 34):
            pts.append((u * SS, v * SS))
    pts = np.asarray(pts)
    idx, ed = voronoi(pts)
    n = noise(seed, scale=7, octaves=3)
    band = np.clip((21 - EDGE) / 6 + (n - 0.5) * 3, 0, 1)
    # a cell is glass when most of it lies in the band
    cnt = np.bincount(idx.ravel(), minlength=len(pts))
    cellv = np.bincount(idx.ravel(), weights=band.ravel(), minlength=len(pts)) / np.maximum(cnt, 1)
    glass = (cellv[idx] > 0.42).astype(np.float32)
    glass = np.maximum(glass, SEALZ) * (BADGE > 19)  # the badge stays clear
    ang = rng.uniform(0, 6.3, len(pts))[idx]
    off = rng.uniform(-0.5, 0.5, len(pts))[idx]
    refl = np.clip(0.5 + ((X * np.cos(ang) + Y * np.sin(ang) * 1.6) * 2.2 + off) % 1.0 - 0.5, 0, 1) ** 3
    bev = np.exp(-(ed / (1.0 * SS)) ** 2)
    edge_l = np.clip(((X * CW - pts[idx][..., 0]) * -0.45 + (Y * CH - pts[idx][..., 1]) * -0.65) / 40, 0, 1)
    col = ramp(np.clip(0.06 + refl * 0.75 + bev * edge_l * 0.9, 0, 1),
               [hexc("030206"), hexc("140c22"), hexc("3a2a5a"), hexc("b8a8e8"), np.ones(3)])
    seam = np.exp(-(ed / (0.45 * SS)) ** 2) * glass
    segs = []
    sx, sy = 214 * SS, 50 * SS
    for k in range(9):  # the strike's cracks
        a = math.radians(95 + k * 16 + rng.normal(0, 5))
        x, y = sx, sy
        ln = rng.uniform(60, 150) * SS
        dist = 0
        while dist < ln:
            st = rng.uniform(5, 11) * SS
            a += rng.normal(0, 0.12)
            x1, y1 = x + math.cos(a) * st, y + math.sin(a) * st
            segs.append((x, y, x1, y1, 1.4 * (1 - dist / ln) + 0.6))
            x, y, dist = x1, y1, dist + st
    for r in (10, 20, 34):  # and its rings
        segs += [(sx + math.cos(t) * r * SS, sy + math.sin(t) * r * SS, sx + math.cos(t + 0.3) * r * SS,
                  sy + math.sin(t + 0.3) * r * SS, 1.0) for t in np.arange(1.6, 4.5, 0.3) if rng.random() < 0.7]
    cr = lines_mask(segs)
    hole = np.clip((7 + (noise(seed + 1, 30, 2) - 0.5) * 6 - np.sqrt((XU - 214) ** 2 + (YU - 50) ** 2)) * 0.8, 0, 1)
    paint(F, col, glass)
    paint(F, hexc("c8a0ff"), seam * 0.9)
    paint(F, hexc("ffffff"), cr * 0.75)
    paint(F, hexc("8a6aff"), blur(cr, 2 * SS) * 0.45)
    stain(F, np.clip(blur(cr, 6 * SS) * 2, 0, 1) * 0.5)
    F["cut"] = hole
    F["foil"] = np.clip(glass * refl * 0.8 + seam + cr * 0.6, 0, 1)
    return F


# ------------------------------------------------------------------------------------------------- Meteor Iron
def meteor(seed=31):
    """Star-forged meteor iron: the rim, seals and border etched with a fallen meteorite's crystal lattice (three
    families of lamellae at 60 degrees, grain by grain), heat-tinted (straw to blue) where it meets the foil, star
    specks glinting in the black."""
    F = blank()
    rng = np.random.default_rng(seed)
    n = noise(seed, scale=8, octaves=4)
    band = np.clip((22 - EDGE) / 6 + (n - 0.5) * 2.4, 0, 1) * np.clip((BADGE - 18) / 2, 0, 1)
    area = np.clip(np.maximum(band, np.maximum(SEALZ, RING)), 0, 1)
    ng = 9
    idx, ged = voronoi(np.c_[rng.uniform(0, CW, ng), rng.uniform(0, CH, ng)])
    rot = rng.uniform(0, math.pi, ng)[idx]
    tone = np.full((CH, CW), -1.0, np.float32)  # each family etches to its own sheen; -1: the plessite between
    lines = np.zeros((CH, CW), np.float32)
    order = np.argsort(rng.random((3, ng)), 0)[:, idx]  # which family lies on top, per grain
    sheen = np.array([0.5, 0.3, 0.66])
    fam = []
    for k in range(3):
        a = rot + k * math.pi / 3
        u = (X * CW * np.cos(a) + Y * CH * np.sin(a)) / SS
        v = (-X * CW * np.sin(a) + Y * CH * np.cos(a)) / SS
        t = (u + noise(seed + 10 + k, 10, 2) * 4) / 12.0
        lid = np.floor(t)
        fr = t - lid
        hsh = (np.sin(lid * 12.9898 + k * 78.233 + idx * 37.719) * 43758.5453) % 1.0
        w = 0.45 + 0.4 * hsh
        seg = (np.sin(v / (9 + 8 * hsh) + hsh * 20) + noise(seed + 20 + k, 10, 2) * 1.2) > 0.1
        edge = np.minimum(fr, np.abs(w - fr)) * 12.0
        fam.append(((fr < w) & seg & (hsh < 0.8), np.exp(-(edge / 0.35) ** 2) * seg))
    for rank in (2, 1, 0):  # the bottom family first
        for k in range(3):
            sel = (order[k] == rank) & fam[k][0]
            tone = np.where(sel, sheen[k] + 0.06 * np.sin(XU * 0.4 + k), tone)
            lines = np.where(sel, 0, lines)
            lines = np.maximum(lines, fam[k][1] * (order[k] == rank))
    tone = np.where(tone < 0, 0.12 + 0.15 * noise(seed + 40, 60, 2), tone)
    tone = blur(tone, 0.5)
    lat = np.clip(lines, 0, 1)
    graine = np.exp(-(ged / (0.5 * SS)) ** 2)
    h = tone * 0.4 + SEAL_H * 0.8 + BORDER_H * 0.8 - graine * 0.3
    d, sp = lit(blur(h, 0.7), 2.5, 22)
    iron = ramp(np.clip(0.04 + 0.5 * tone + 0.12 * d + 0.22 * lat + 0.45 * sp - graine * 0.2, 0, 1),
                [hexc("07080a"), hexc("2a2e36"), hexc("6a7280"), hexc("c8d0dc"), np.ones(3)])
    sdist = (22 + (n - 0.5) * 14.4) - EDGE  # units past the iron's ragged inner edge
    tb = np.clip(1 - np.abs(sdist + 4) / 5, 0, 1) ** 0.7 * (1 - SEALZ) * (1 - area * 0.6) * np.clip((BADGE - 18) / 2, 0, 1)
    temper = ramp(np.clip(-sdist / 9, 0, 1), [hexc("2a4ab0"), hexc("7a2a9a"), hexc("c0602a"), hexc("f0c860"), hexc("f0c860")])
    paint(F, iron, area)
    paint(F, temper, np.clip(tb, 0, 1) * 0.7)
    F["foil"] = np.clip(area * lat * 0.9 + tb * 0.5, 0, 1)
    glints(F, area * (1 - SEALZ * 0.5), 0.35, seed + 1)
    paint(F, hexc("e8f0ff"), F["anim"] * 0.35)  # the specks, faint when not glinting
    return F


FINISHES = {"frostbitten": frostbitten, "verdigris": verdigris, "shrapnel": shrapnel, "blood_oath": blood_oath,
            "gilded": gilded, "stormglass": stormglass, "obsidian": obsidian, "meteor": meteor}


def _rs(a):
    return np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((OW, OH), Image.LANCZOS), np.float32)


def _img(chans, mode="RGBA"):
    return Image.fromarray((np.clip(np.stack(chans, -1), 0, 1) * 255 + 0.5).astype(np.uint8), mode)


def build(fid):
    """A finish's two shipped images (paint, fx) and its packs.json entry."""
    F = FINISHES[fid]()
    rgba = F["rgba"]
    rgba[..., 3] *= WR.MASK
    paint_img = _img([_rs(rgba[..., i]) for i in range(4)])
    fx = _img([_rs(F["cut"]), _rs(F["foil"] * WR.MASK), _rs(F["anim"] * WR.MASK), _rs(F["stain"] * WR.MASK)])
    name, tier, anim, sweep = META[fid]
    e = {"name": name, "tier": tier, "anim": anim, "stain": F["stain_col"]}
    if sweep:
        e["sweep"] = sweep
    return paint_img, fx, e


def table():
    """The packs.json block: every finish, the fixed finish per kind, the tier pools, the glitter grid."""
    return {"kinds": KINDS, "pools": POOLS, "glint_cells": list(GLINT_CELLS)}
