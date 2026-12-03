#!/usr/bin/env python3
"""Booster pack art in one family (after the supplied reference packs, design/art/packs/source/): a foil wrapper
with crimped ends, a stamped emblem at the top, a torn window in the middle with the pack's hero breaking out of it
(the supplied unit art, casting a shadow onto the wrapper: the 3D pop-out), and a gem at the bottom.

Every pack is drawn at native pixel size (W x H) as two layers, so the game can tilt them at different depths:
  <id>_back.png   the wrapper, the scene inside the window, the torn paper
  <id>_pop.png    the hero bursting out, with its shadow
  <id>.png        both together (previews, cards)

Packs come from PACKS below: an era pack per campaign age and a boss pack per featured boss, each naming its foil
colour and its hero sprite (from design/art/wNNN/). A pack's hero is always a boss or a big troop (a war beast,
chariot, cavalry or elite), never a regular soldier.
Shop packs (shop_attack, shop_support, ...: one per war-camp shop kind; the kinds in data/deck/recruits.json name them
as their "wrap") show no sprite: a backlit silhouette drawn here as vector shapes (sil_figures: a lunging warrior, a
standard-bearer drummer, a treasure chest, a squad from three eras, a knight, a dragon) against a sunburst in the
foil's colour, with an icon for the kind stamped above. Elite and mythic get extra foil shine and a jewel-coloured gem;
the style pack is a neutral silver foil that the game tints per style.
Usage: python3 tools/gen_packs.py [id ...]       (all packs whose hero art exists, or just these)
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "gen", "packs")
ART = os.path.join(ROOT, "design", "art")
W, H = 84, 128          # the pack, native pixels
CRIMP = 8               # crimped band at top and bottom
WIN = (11, 52, 73, 110)  # the torn window: x0, y0, x1, y1
EMB = (14, 14, 70, 46)  # the emblem field

FOILS = {  # base, light, dark, accent (emblem / gem metal)
    "blue": ((44, 72, 138), (120, 160, 230), (16, 24, 56), (236, 196, 110)),
    "green": ((30, 102, 64), (110, 190, 130), (10, 40, 24), (236, 196, 110)),
    "red": ((150, 34, 38), (230, 110, 96), (60, 10, 16), (240, 200, 120)),
    "gold": ((188, 130, 36), (250, 214, 120), (86, 50, 12), (255, 236, 170)),
    "purple": ((96, 46, 150), (190, 130, 240), (36, 14, 64), (240, 200, 255)),
    "silver": ((140, 140, 150), (226, 226, 234), (50, 50, 60), (236, 196, 110)),
    "teal": ((24, 110, 120), (110, 210, 210), (8, 44, 50), (236, 214, 150)),
    "bronze": ((140, 84, 44), (220, 160, 100), (56, 30, 14), (250, 214, 140)),
    "ochre": ((156, 98, 40), (226, 176, 100), (64, 36, 14), (250, 226, 170)),
    "crimson": ((168, 30, 34), (240, 112, 92), (58, 8, 14), (246, 214, 140)),
    "emerald": ((28, 118, 70), (120, 214, 140), (8, 42, 24), (240, 210, 130)),
    "coin": ((206, 150, 40), (255, 228, 130), (98, 58, 10), (255, 246, 200)),
    "pearl": ((176, 176, 184), (244, 244, 250), (70, 70, 82), (255, 255, 255)),
    "azure": ((58, 92, 168), (196, 218, 252), (16, 26, 66), (236, 242, 255)),
    "prism": ((104, 40, 160), (214, 150, 255), (32, 10, 60), (255, 222, 140)),
}

GEMS = {  # the gem's stone: light half, dark half
    "amber": ((230, 160, 60), (170, 90, 30)),
    "ruby": ((250, 90, 90), (150, 20, 40)),
    "jade": ((120, 230, 150), (30, 120, 70)),
    "pearl": ((250, 250, 255), (170, 176, 196)),
    "sapphire": ((140, 200, 255), (36, 76, 190)),
    "amethyst": ((250, 170, 255), (130, 40, 200)),
}

SCENES = {  # inside the window: sky top, sky bottom, ground
    "dusk": ((60, 40, 70), (214, 120, 70), (70, 44, 32)),
    "day": ((90, 140, 210), (200, 220, 236), (90, 110, 60)),
    "night": ((14, 18, 40), (60, 70, 120), (24, 26, 40)),
    "cave": ((30, 22, 20), (110, 70, 44), (52, 38, 30)),
    "fire": ((50, 16, 14), (230, 120, 40), (60, 26, 18)),
    "snow": ((110, 140, 190), (230, 236, 246), (200, 210, 226)),
}

# id: name, foil, scene, hero (wave, sprite name), crop ("front": keep the front part of a wide hero), kind
PACKS = {
    # era packs: an age's big troop
    "age_1": {"name": "Ancient Legends", "foil": "ochre", "scene": "cave", "hero": (1, "cave_bear"), "kind": "era", "age": 1},
    # boss packs: the boss breaking out; inside, troops from the boss's army
    "boss_3": {"name": "Hector's Pack", "foil": "red", "scene": "fire", "hero": (3, "boss_hector"), "kind": "boss", "wave": 3},
    "boss_5": {"name": "Achilles' Pack", "foil": "blue", "scene": "day", "hero": (5, "boss_achilles"), "kind": "boss", "wave": 5},
    "boss_7": {"name": "Sun Tzu's Pack", "foil": "teal", "scene": "dusk", "hero": (7, "boss_sun_tzu"), "kind": "boss", "wave": 7},
    "boss_10": {"name": "Leonidas' Pack", "foil": "bronze", "scene": "fire", "hero": (10, "boss_leonidas"), "kind": "boss", "wave": 10},
    # shop packs, one per war-camp shop kind: its own foil, an icon for the kind, and a backlit silhouette (drawn in
    # sil_figures) in place of a unit sprite; elite and mythic shine more
    "shop_attack": {"name": "Attack Booster", "foil": "crimson", "sil": "attack", "kind": "shop", "shop": "attack",
                    "icon": "swords", "gem": "ruby"},
    "shop_support": {"name": "Support Booster", "foil": "emerald", "sil": "support", "kind": "shop", "shop": "support",
                     "icon": "drum", "gem": "jade"},
    "shop_economy": {"name": "Economy Booster", "foil": "coin", "sil": "economy", "kind": "shop", "shop": "economy",
                     "icon": "coin", "gem": "amber", "sparkles": [(18, 62), (64, 66), (15, 82), (68, 86), (42, 85)]},
    "shop_style": {"name": "Style Booster", "foil": "pearl", "sil": "style", "kind": "shop", "shop": "style",
                   "icon": "banner", "gem": "pearl"},
    "shop_elite": {"name": "Elite Booster", "foil": "azure", "sil": "elite", "kind": "shop", "shop": "elite",
                   "icon": "star", "gem": "sapphire", "shine": 1},
    "shop_mythic": {"name": "Mythic Booster", "foil": "prism", "sil": "mythic", "kind": "shop", "shop": "mythic",
                    "icon": "crystal", "gem": "amethyst", "shine": 2},
}


def rgba(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), a)


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def load_hero(wave, name):
    p = os.path.join(ART, "w%03d" % wave, name + ".png")
    if not os.path.exists(p):
        return None
    im = Image.open(p).convert("RGBA")
    return im.crop(im.getbbox())  # the art itself, without the frame's empty margin


PRISM = ((255, 120, 150), (255, 210, 120), (150, 240, 160), (120, 200, 255), (210, 150, 255))


def wrapper(F, rng, shine=0):
    """The foil body: a vertical gradient with a diagonal sheen, a bevelled rim, crimped ends. shine 1 adds a second,
    brighter sheen band and glints (a premium foil); shine 2 makes the bands prismatic (a holo foil)."""
    base, light, dark, acc = F
    img = np.zeros((H, W, 4), np.float32)
    for y in range(H):
        for x in range(W):
            t = y / H
            c = mix(mix(light, base, 0.35), mix(base, dark, 0.35), t)
            # a pillow: lit on the left, rolling into shadow on the right
            u = x / (W - 1)
            k = 0.82 + 0.38 * math.cos((u - 0.3) * math.pi * 0.9)
            c = tuple(min(255, v * k) for v in c)
            # a diagonal sheen band and a fine foil grain
            d = (x + y * 0.55) % 70
            if 18 < d < 26:
                c = mix(c, light, 0.35 if 20 < d < 24 else 0.18)
            if shine and 44 < d < 54:
                c = mix(c, (255, 255, 255), 0.42 if 47 < d < 51 else 0.2)
            if shine >= 2 and (18 < d < 26 or 44 < d < 54):
                c = mix(c, PRISM[int((x - y * 0.4) / 9) % len(PRISM)], 0.4)
            c = mix(c, (0, 0, 0), 0.06 * ((x * 7 + y * 3) % 3 == 0))
            img[y, x, :3] = c
            img[y, x, 3] = 255
    # bevelled rim: light top/left, dark bottom/right, two pixels
    for i in range(2):
        img[CRIMP + i, :, :3] = mix(img[CRIMP + i, 0, :3], light, 0.6 - i * 0.25)
        img[H - CRIMP - 1 - i, :, :3] = mix(dark, base, i * 0.4)
        img[CRIMP:H - CRIMP, i, :3] = np.array(mix(light, base, i * 0.4))
        img[CRIMP:H - CRIMP, W - 1 - i, :3] = np.array(mix(dark, base, i * 0.4))
    # an inset panel line
    for y in range(CRIMP + 4, H - CRIMP - 4):
        img[y, 4, :3] = mix(img[y, 4, :3], dark, 0.5)
        img[y, W - 5, :3] = mix(img[y, W - 5, :3], light, 0.25)
    for x in range(4, W - 4):
        img[CRIMP + 4, x, :3] = mix(img[CRIMP + 4, x, :3], dark, 0.5)
        img[H - CRIMP - 5, x, :3] = mix(img[H - CRIMP - 5, x, :3], light, 0.25)
    # crimped ends: vertical ridges, a zigzag edge
    for band in (range(0, CRIMP), range(H - CRIMP, H)):
        top = band.start == 0
        for y in band:
            for x in range(W):
                ridge = x % 3
                c = mix(base, light, 0.45) if ridge == 0 else (base if ridge == 1 else mix(base, dark, 0.45))
                edge = y if top else H - 1 - y
                if edge == 0 and x % 2:
                    img[y, x, 3] = 0
                    continue
                c = mix(c, light if top else dark, 0.2 * (1 - abs(y - band.start - CRIMP / 2) / CRIMP))
                img[y, x, :3] = c
                img[y, x, 3] = 255
        y = CRIMP - 1 if top else H - CRIMP
        img[y, :, :3] = np.array(dark) * 0.9
    if shine:  # glints: little four-point stars on the foil
        for gx, gy in ((8, 20), (75, 50), (7, 104), (76, 98), (40, 13) if shine >= 2 else (77, 16)):
            for dx, dy, t in ((0, 0, 1.0), (-1, 0, 0.6), (1, 0, 0.6), (0, -1, 0.6), (0, 1, 0.6), (-2, 0, 0.25),
                              (2, 0, 0.25), (0, -2, 0.25), (0, 2, 0.25)):
                X, Y = gx + dx, gy + dy
                if 0 <= X < W and 0 <= Y < H and img[Y, X, 3] > 0:
                    img[Y, X, :3] = mix(img[Y, X, :3], (255, 255, 255), t)
    return img


def window_shape(rng):
    """A torn hole: for each row, the left and right edge, jagged (a wider tear at the top where the hero breaks out)."""
    x0, y0, x1, y1 = WIN
    rows = {}
    for y in range(y0, y1 + 1):
        t = (y - y0) / (y1 - y0)
        # rounded ends, jag of 0..2 px
        bulge = math.sin(t * math.pi) ** 0.35
        half = (x1 - x0) / 2 * (0.55 + 0.45 * bulge)
        cx = (x0 + x1) / 2
        l = int(round(cx - half + rng.choice((0, 0, 1, 1, 2))))
        r = int(round(cx + half - rng.choice((0, 0, 1, 1, 2))))
        rows[y] = (l, r)
    return rows


def scene(img, rows, S, rng):
    sky0, sky1, ground = S
    x0, y0, x1, y1 = WIN
    gy = y0 + int((y1 - y0) * 0.72)
    for y, (l, r) in rows.items():
        for x in range(l, r + 1):
            t = (y - y0) / max(1, gy - y0)
            c = mix(sky0, sky1, min(1.0, t)) if y < gy else mix(ground, (0, 0, 0), 0.25 * (y - gy) / max(1, y1 - gy))
            # light rays fanning from behind the hero
            ang = math.atan2(y - gy, x - (x0 + x1) / 2)
            if y < gy and int((ang * 7.0) % 2) == 0:
                c = mix(c, sky1, 0.25)
            img[y, x, :3] = c
            img[y, x, 3] = 255


def torn_edges(img, rows, F):
    """The paper of the wrapper torn back: a pale curled lip around the hole, shadow just inside it."""
    base, light, dark, acc = F
    paper = (244, 244, 246)
    ys = sorted(rows)
    for y in ys:
        l, r = rows[y]
        for x, side in ((l - 1, -1), (r + 1, 1)):
            if 0 <= x < W:
                img[y, x, :3] = paper
                img[y, x, 3] = 255
                for k, t in ((1, 0.3), (2, 0.6)):
                    xx = x + side * k
                    if 0 <= xx < W and (k == 1 or (y * 7 + x) % 3):
                        img[y, xx, :3] = mix(mix(paper, (170, 186, 210), 0.4), base, t)
        # shadow inside the lip
        for x in (l, l + 1):
            img[y, x, :3] = img[y, x, :3] * 0.6
    for y, cap in ((ys[0] - 1, True), (ys[-1] + 1, False)):
        l, r = rows[ys[0] if cap else ys[-1]]
        for x in range(l, r + 1):
            if 0 <= y < H:
                img[y, x, :3] = paper if (x % 3) else mix(paper, dark, 0.3)
                img[y, x, 3] = 255
        y2 = y + (1 if cap else -1)
        for x in range(l, r + 1):
            img[y2, x, :3] = img[y2, x, :3] * 0.55
    # torn flaps curling outward at the top corners (the hero's way out)
    l, r = rows[ys[0]]
    for i in range(4):
        for (x, y) in ((l - 2 - i, ys[0] - 1 - i), (r + 2 + i, ys[0] - 1 - i)):
            if 0 <= x < W and 0 <= y < H:
                img[y, x, :3] = paper if i < 3 else mix(paper, dark, 0.4)
                img[y, x, 3] = 255


def emblem_field(img, F):
    base, light, dark, acc = F
    x0, y0, x1, y1 = EMB
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            corner = (x - x0 < 2 or x1 - x < 2) and (y - y0 < 2 or y1 - y < 2)
            if corner and (x - x0 + y - y0 < 2 or x1 - x + y - y0 < 2 or x - x0 + y1 - y < 2 or x1 - x + y1 - y < 2):
                continue
            c = img[y, x, :3] * 0.45 + np.array(dark) * 0.35
            if y == y0 or x == x0:
                c = np.array(dark) * 0.7
            if y == y1 or x == x1:
                c = img[y, x, :3] * 0.9 + np.array(light) * 0.15
            img[y, x, :3] = c


def silhouette_emblem(img, hero, F, cy=30, h=24):
    """The hero's silhouette stamped in the accent metal at the top of the pack, with a dark inset shadow."""
    base, light, dark, acc = F
    if hero is None:
        return
    s = h / hero.height
    w = max(1, int(round(hero.width * s)))
    sil = hero.resize((w, h), Image.NEAREST)
    a = np.array(sil)[..., 3] > 0
    maxw = EMB[2] - EMB[0] - 6
    if w > maxw:
        a = a[:, (w - maxw):]
        w = a.shape[1]
    x0 = (W - w) // 2
    y0 = cy - h // 2
    for y in range(h):
        for x in range(w):
            if a[y, x]:
                X, Y = x0 + x, y0 + y
                img[Y + 1, X + 1, :3] = np.array(dark) * 0.8  # the stamp's shadow
    for y in range(h):
        for x in range(w):
            if a[y, x]:
                X, Y = x0 + x, y0 + y
                lit = (y < h * 0.4) or (x < w * 0.3)
                img[Y, X, :3] = mix(acc, (255, 255, 240), 0.25) if lit else acc


def icon_mask(name):
    """A shop pack's emblem icon, drawn at native size: 0 empty, 1 metal, 2 an engraved (dark) line."""
    from PIL import ImageDraw
    im = Image.new("L", (40, 28), 0)
    d = ImageDraw.Draw(im)
    if name == "swords":  # two crossed swords, points up
        for flip in (False, True):
            def P(x, y):
                return (39 - x, y) if flip else (x, y)
            d.polygon([P(8, 25), P(10, 27), P(32, 4), P(33, 1), P(30, 2)], fill=1)  # the blade
            d.line([P(11, 26), P(29, 4)], fill=2)                                   # its fuller
            d.line([P(5, 18), P(14, 27)], fill=1, width=2)                           # the cross-guard
            d.line([P(8, 25), P(4, 28)], fill=1, width=2)                            # the grip
    elif name == "drum":  # a war drum with crossed sticks above it
        d.line([(7, 1), (19, 12)], fill=1, width=2)
        d.line([(32, 1), (20, 12)], fill=1, width=2)
        d.ellipse([5, 0, 9, 4], fill=1)
        d.ellipse([30, 0, 34, 4], fill=1)
        d.rectangle([8, 13, 31, 25], fill=1)
        d.ellipse([8, 9, 31, 17], fill=1)
        d.ellipse([8, 21, 31, 27], fill=1)
        d.ellipse([10, 10, 29, 16], outline=2)
        for k in range(5):  # the zigzag rope
            x = 10 + k * 5
            d.line([(x, 18), (x + 2, 24)], fill=2)
            d.line([(x + 2, 24), (x + 5, 18)], fill=2)
    elif name == "coin":  # a big coin with a crown, and a stack beside it
        for k in range(4):
            d.ellipse([27, 22 - k * 4, 39, 27 - k * 4], fill=1, outline=2)
        d.ellipse([2, 1, 28, 27], fill=1)
        d.ellipse([5, 4, 25, 24], outline=2)
        d.polygon([(10, 18), (10, 10), (13, 13), (15, 8), (17, 13), (20, 10), (20, 18)], fill=2)
    elif name == "star":  # a five-point star in a ring
        cx, cy = 20, 14
        pts = []
        for k in range(10):
            r = 13 if k % 2 == 0 else 5.5
            a = -math.pi / 2 + k * math.pi / 5
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(pts, fill=1)
        d.line([(cx, cy - 9), (cx, cy + 2)], fill=2)
    elif name == "crystal":  # a cut jewel, facets engraved, with a sparkle
        d.polygon([(10, 2), (30, 2), (37, 9), (20, 27), (3, 9)], fill=1)
        d.line([(3, 9), (37, 9)], fill=2)
        d.line([(15, 2), (12, 9), (20, 27)], fill=2)
        d.line([(25, 2), (28, 9), (20, 27)], fill=2)
        d.line([(20, 2), (16, 9)], fill=2)
        d.line([(20, 2), (24, 9)], fill=2)
    elif name == "banner":  # a swallow-tailed banner on a pole
        d.line([(9, 0), (9, 27)], fill=1, width=2)
        d.ellipse([7, 0, 11, 3], fill=1)
        d.polygon([(11, 3), (33, 3), (33, 20), (27, 16), (22, 20), (22, 20), (11, 20)], fill=1)
        d.polygon([(22, 20), (33, 20), (33, 23), (28, 19)], fill=0)
        d.line([(13, 6), (30, 6)], fill=2)
        d.polygon([(17, 9), (21, 15), (25, 9)], outline=2)
    a = np.array(im)
    ys, xs = np.nonzero(a)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def icon_emblem(img, mask, F, cy=30):
    """Stamp an icon in the accent metal, lit at the top left, with a dark inset shadow and engraved lines."""
    base, light, dark, acc = F
    h, w = mask.shape
    x0 = (W - w) // 2
    y0 = cy - h // 2
    for y in range(h):
        for x in range(w):
            if mask[y, x]:
                img[y0 + y + 1, x0 + x + 1, :3] = np.array(dark) * 0.8
    for y in range(h):
        for x in range(w):
            if mask[y, x] == 1:
                lit = (y < h * 0.4) or (x < w * 0.3)
                img[y0 + y, x0 + x, :3] = mix(acc, (255, 255, 240), 0.3) if lit else acc
            elif mask[y, x] == 2:
                img[y0 + y, x0 + x, :3] = mix(acc, dark, 0.55)


def gem(img, F, stone="amber"):
    base, light, dark, acc = F
    hi, lo = GEMS[stone]
    cx, cy = W // 2, H - CRIMP - 2
    for y in range(-5, 6):
        for x in range(-5, 6):
            d = abs(x) + abs(y)
            if d <= 5:
                c = acc if d >= 4 else mix(acc, (255, 250, 230), 0.4) if (x < 0 and y < 0) else mix(acc, dark, 0.35)
                if d == 5:
                    c = mix(dark, (0, 0, 0), 0.3)
                if d <= 2:
                    c = hi if (x + y) < 0 else lo
                    if (x, y) == (-1, -1) and stone != "amber":
                        c = mix(hi, (255, 255, 255), 0.6)
                img[cy + y, cx + x, :3] = c
                img[cy + y, cx + x, 3] = 255


def pop_layer(hero, rows, crop, inner_shadow=True):
    """The hero breaking out of the window: feet inside near the bottom of the hole, the top over the wrapper,
    and a soft dark shadow cast down-right onto the wrapper."""
    lay = np.zeros((H, W, 4), np.float32)
    if hero is None:
        return lay
    x0, y0, x1, y1 = WIN
    hw, hh = hero.width, hero.height
    maxw = (x1 - x0) + 4
    maxh = (y1 - y0) + 14
    img = hero
    if hw > maxw or hh > maxh:
        # a bust: the front (they face right) and the top of a big hero comes out at us
        img = hero.crop((max(0, hw - maxw), 0, hw, min(hh, maxh)))
    a = np.array(img).astype(np.float32)
    hx = (x0 + x1) // 2 - img.width // 2 + (2 if img.width >= maxw - 2 else 0)
    hy = y1 - 4 - img.height  # feet near the bottom of the tear; the top breaks out over its upper edge
    # shadow first
    for y in range(img.height):
        for x in range(img.width):
            if a[y, x, 3] > 0:
                X, Y = hx + x + 2, hy + y + 2
                if 0 <= X < W and 0 <= Y < H:
                    lay[Y, X] = (10, 6, 10, 120)
    for y in range(img.height):
        for x in range(img.width):
            if a[y, x, 3] > 0:
                X, Y = hx + x, hy + y
                if 0 <= X < W and 0 <= Y < H:
                    lay[Y, X] = a[y, x]
    # inside the pack except where it breaks out over the top of the tear
    for Y in range(H):
        for X in range(W):
            if lay[Y, X, 3] == 0:
                continue
            if Y < y0 + 3:
                continue  # breaking out over the top edge
            l, r = rows.get(Y, (W, -1))
            if not (l <= X <= r):
                lay[Y, X, 3] = 0
            elif not inner_shadow and lay[Y, X, 3] == 120:
                lay[Y, X, 3] = 0  # a backlit silhouette casts no shadow onto its own glow
    return lay


# ------------------------------------------------------------------ shop packs: backlit silhouettes
SW, SH = 64, 60   # the silhouette canvas, native pixels (feet on the bottom row)
SS = 4            # drawn at 4x, then cut back to native size with a hard alpha threshold: crisp pixel edges


class Pen:
    """Vector shapes on a 4x mask, in native-pixel coordinates. erase=True cuts a shape back out (a visor slit...)."""

    def __init__(self):
        from PIL import ImageDraw
        self.im = Image.new("L", (SW * SS, SH * SS), 0)
        self.d = ImageDraw.Draw(self.im)

    def _p(self, pts):
        return [(x * SS, y * SS) for x, y in pts]

    def poly(self, pts, erase=False):
        self.d.polygon(self._p(pts), fill=0 if erase else 255)

    def ell(self, cx, cy, rx, ry, erase=False):
        self.d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=0 if erase else 255)

    def line(self, pts, w, erase=False):
        self.d.line(self._p(pts), fill=0 if erase else 255, width=int(round(w * SS)), joint="curve")
        for x, y in (pts[0], pts[-1]):  # round caps
            self.ell(x, y, w / 2, w / 2, erase)

    def rect(self, x0, y0, x1, y1, erase=False):
        self.d.rectangle([x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1], fill=0 if erase else 255)

    def mask(self):
        small = self.im.resize((SW, SH), Image.BOX)
        return np.array(small) >= 128


def sil_figures(name):
    """The pieces of a shop pack's silhouette, back to front: a list of masks (SW x SH)."""
    figs = []
    if name == "attack":  # a warrior lunging forward, sword thrust high, round shield on his back arm
        p = Pen()
        p.ell(17, 24, 9.5, 10)                                                               # the shield
        p.ell(17, 24, 7.5, 8, erase=True)                                                    # its rim
        p.ell(17, 24, 6.5, 7)
        p.ell(17, 24, 1.6, 1.6, erase=True)                                                  # the boss
        p.poly([(26, 17), (36, 17), (35, 34), (25, 34)])                                     # torso, leaning in
        p.ell(32, 11, 4.4, 4.8)                                                              # helmet
        p.poly([(27, 8), (31, 5), (36, 6), (33, 3), (27, 2), (22, 5)])                       # the crest
        p.poly([(22, 5), (27, 2), (20, 1), (16, 4)])
        p.poly([(34, 10), (38, 12), (37, 16), (33, 15)])                                     # cheek guard
        p.poly([(25, 32), (31, 34), (20, 48), (10, 58), (3, 59), (4, 56), (13, 51)])         # back leg, braced
        p.poly([(28, 31), (35, 31), (46, 41), (47, 56), (53, 58), (53, 59), (42, 59), (41, 45), (30, 38)])  # front leg
        p.line([(34, 19), (41, 15), (45, 12)], 3.6)                                          # sword arm, thrust up
        p.line([(42, 9), (48, 15)], 2.4)                                                     # cross-guard
        p.poly([(44, 11), (47, 14), (62, 1), (63, -1), (60, 0)])                             # the blade
        p.line([(26, 20), (20, 24)], 3.2)                                                    # shield arm
        figs.append(p.mask())
    elif name == "support":  # a standard-bearer drummer: a waving banner, a war drum at the hip
        p = Pen()
        p.line([(40, 1), (40, 59)], 2.4)                                                     # the pole
        p.ell(40, 1, 1.8, 1.8)
        p.poly([(41, 3), (48, 1), (55, 4), (63, 2), (59, 9), (63, 16), (55, 14), (48, 18), (41, 17)])  # the banner
        p.poly([(41, 6), (54, 7), (54, 9), (41, 10)], erase=True)                            # a stripe on it
        p.ell(27, 13, 4.3, 4.6)                                                              # head
        p.poly([(22, 11), (32, 11), (33, 8), (27, 6), (21, 8)])                              # cap
        p.poly([(21, 18), (33, 18), (34, 36), (21, 36)])                                     # torso
        p.line([(32, 20), (36, 26), (40, 25)], 3.2)                                          # arm on the pole
        p.line([(23, 20), (17, 13), (13, 6)], 3.2)                                           # arm raised, beating
        p.line([(13, 6), (8, 1)], 1.6)                                                       # drumstick
        p.poly([(21, 34), (27, 34), (21, 58), (14, 59), (14, 57), (18, 56)])                 # legs, striding
        p.poly([(27, 34), (33, 34), (37, 56), (41, 57), (41, 59), (32, 59)])
        p.line([(31, 19), (16, 36)], 1.4)                                                    # the drum's strap
        p.rect(7, 36, 22, 48)                                                                # the drum
        p.ell(14.5, 36, 7.5, 2.6)
        p.ell(14.5, 48, 7.5, 2.6)
        for k in range(4):                                                                   # its rope, cut out
            p.line([(8.5 + k * 3.6, 39), (10.5 + k * 3.6, 45)], 0.9, erase=True)
        figs.append(p.mask())
    elif name == "economy":  # an open treasure chest on a heap of coins, coins flying out of it
        p = Pen()
        for cx, cy, rx in ((10, 57, 10), (22, 55, 9), (42, 55, 9), (54, 57, 10), (32, 58, 14), (2, 59, 6), (62, 59, 6)):
            p.ell(cx, cy, rx, 4.5)                                                           # the heap, lumpy
        for cx, base, n in ((6, 55, 4), (59, 55, 3)):                                        # coin stacks
            for k in range(n):
                p.ell(cx, base - k * 2.6, 4.2, 1.6)
                p.line([(cx - 3.5, base - k * 2.6 + 0.9), (cx + 3.5, base - k * 2.6 + 0.9)], 0.5, erase=True)
        p.rect(16, 37, 48, 54)                                                               # the chest
        p.poly([(18, 33), (46, 33), (50, 20), (14, 20)])                                     # its lid, thrown back
        p.ell(32, 20, 18, 3.5)
        p.poly([(20, 31), (44, 31), (47, 22), (17, 22)], erase=True)                         # the lid's lining, lit
        p.ell(32, 39, 13, 3)                                                                 # gold heaped inside
        for x in (21, 43):                                                                   # iron straps
            p.rect(x, 39, x + 1, 53, erase=True)
        for cx in (20, 26, 32, 38, 44):                                                      # coins brimming over
            p.ell(cx, 36, 3.2, 2.2)
        p.rect(29, 41, 36, 48, erase=True)                                                   # the lock plate
        p.rect(30, 42, 35, 47)
        p.rect(32, 43, 33, 46, erase=True)
        for cx, cy, r in ((10, 13, 2.6), (55, 9, 2.6), (24, 6, 2.2), (41, 3, 2.2), (6, 30, 2.2), (59, 26, 2.2)):
            p.ell(cx, cy, r, r)                                                              # coins in the air
        figs.append(p.mask())
    elif name == "style":  # a squad from three eras: a caveman, a hoplite in front, a musketeer
        a = Pen()  # caveman, hunched, club raised (back left)
        a.ell(14, 22, 4, 4.4)
        a.poly([(9, 25), (19, 24), (21, 40), (8, 41), (6, 32)])
        a.poly([(9, 40), (14, 40), (12, 59), (7, 59)])
        a.poly([(15, 40), (20, 40), (21, 59), (16, 59)])
        a.line([(18, 27), (8, 18)], 3)
        a.line([(8, 18), (3, 8)], 3.6)
        a.ell(3, 7, 3, 3.4)
        b = Pen()  # musketeer, tricorne, musket on the shoulder (back right)
        b.ell(50, 18, 3.8, 4.2)
        b.poly([(44, 15), (56, 15), (53, 11), (50, 10), (47, 11)])
        b.poly([(45, 22), (55, 22), (57, 42), (44, 42)])
        b.poly([(45, 41), (50, 41), (49, 59), (44, 59)])
        b.poly([(51, 41), (56, 41), (57, 59), (52, 59)])
        b.line([(54, 26), (58, 20)], 2.8)
        b.line([(52, 32), (63, 4)], 1.8)
        c = Pen()  # hoplite, crested helmet, big round shield, spear (front centre)
        c.line([(37, 2), (37, 59)], 1.8)
        c.poly([(35.5, 3), (37, -1), (38.5, 3)])
        c.ell(31, 13, 4.4, 4.8)
        c.poly([(27, 10), (31, 4), (36, 6), (33, 9), (31, 8)])
        c.poly([(26, 8), (31, 4), (34, 2), (28, 3), (23, 7)])
        c.poly([(25, 19), (37, 19), (38, 40), (24, 40)])
        c.poly([(24, 40), (30, 40), (28, 59), (22, 59)])
        c.poly([(32, 40), (38, 40), (40, 59), (34, 59)])
        c.line([(36, 22), (37, 27)], 3)
        c.ell(27, 31, 9.5, 10)
        c.ell(27, 31, 7.5, 8, erase=True)
        c.ell(27, 31, 6.5, 7)
        figs += [a.mask(), b.mask(), c.mask()]
    elif name == "elite":  # an armoured knight: plumed great helm, kite shield, a sword planted before him
        p = Pen()
        p.poly([(31, 5), (35, 1), (28, 0), (19, 2), (12, 9), (17, 8), (14, 13), (22, 7), (27, 7)])  # the plume
        p.rect(26, 5, 38, 20)                                                                # great helm
        p.ell(32, 6, 6, 3)
        p.line([(28, 12), (36, 12)], 1, erase=True)                                          # visor slit
        p.ell(22, 23, 6.5, 4.2)                                                              # pauldrons
        p.ell(42, 23, 6.5, 4.2)
        p.poly([(23, 21), (41, 21), (39, 39), (25, 39)])                                     # breastplate
        p.poly([(23, 37), (41, 37), (44, 46), (20, 46)])                                     # tassets
        p.poly([(22, 45), (30, 45), (29, 58), (19, 59), (19, 57), (23, 56)])                 # legs
        p.poly([(34, 45), (42, 45), (45, 57), (48, 59), (35, 59)])
        p.line([(42, 25), (47, 31), (50, 31)], 4)                                            # arm to the sword
        p.line([(51, 22), (51, 30)], 2.2)                                                    # grip
        p.ell(51, 21, 1.8, 1.8)                                                              # pommel
        p.line([(45, 31), (57, 31)], 2.2)                                                    # cross-guard
        p.poly([(49.5, 32), (52.5, 32), (52.5, 55), (51, 58), (49.5, 55)])                   # blade
        p.poly([(9, 25), (27, 25), (27, 40), (18, 55), (9, 40)])                             # kite shield
        p.line([(18, 29), (18, 47)], 1, erase=True)                                          # its cross, cut out
        p.line([(12, 34), (24, 34)], 1, erase=True)
        figs.append(p.mask())
    elif name == "mythic":  # a dragon rearing, wings spread wide, jaws open
        p = Pen()
        p.poly([(26, 28), (20, 14), (8, 2), (1, 0), (6, 9), (1, 12), (8, 18), (2, 24), (11, 27), (6, 34),
                (17, 34), (24, 38)])                                                         # near wing
        p.poly([(32, 26), (36, 10), (46, 0), (50, 1), (48, 8), (56, 6), (54, 13), (62, 14), (52, 20), (44, 30)])  # far wing
        p.line([(26, 28), (20, 14), (8, 2)], 1.6)                                            # wing arms
        p.line([(32, 26), (36, 10), (46, 0)], 1.6)
        p.ell(30, 42, 13, 9.5)                                                               # body
        p.poly([(34, 36), (40, 30), (45, 22), (50, 17), (55, 19), (49, 26), (45, 34), (42, 42)])  # neck
        p.poly([(48, 14), (56, 13), (63, 17), (63, 19), (56, 20), (62, 23), (61, 25), (54, 25), (49, 22)])  # head, jaws open
        p.poly([(50, 15), (45, 7), (53, 13)])                                                # horns
        p.poly([(53, 14), (51, 6), (56, 13)])
        p.poly([(19, 44), (28, 47), (27, 55), (30, 59), (19, 59), (22, 54)])                 # hind leg
        p.poly([(36, 44), (42, 46), (47, 55), (50, 59), (41, 59), (40, 53)])                 # foreleg
        p.line([(18, 47), (10, 51), (4, 56), (6, 59), (13, 59)], 3.6)                        # tail
        p.poly([(3, 55), (0, 51), (5, 53)])
        for x, y in ((24, 33), (30, 32), (36, 33), (41, 28), (45, 22)):                      # back spikes
            p.poly([(x - 2, y + 1), (x, y - 3), (x + 2, y + 1)])
        figs.append(p.mask())
    return figs


def silhouette_art(name, F):
    """A shop pack's hero as RGBA: near-black figures with a 1px rim light in the foil's light colour on their top and
    sides (lit from the glow behind). Figures further back are a shade lighter, so overlapping ones still read."""
    base, light, dark, acc = F
    rim = mix(light, (255, 255, 255), 0.35)
    figs = sil_figures(name)
    out = np.zeros((SH, SW, 4), np.float32)
    for i, m in enumerate(figs):
        depth = len(figs) - 1 - i
        fill = mix(mix(dark, (0, 0, 0), 0.72), base, 0.18 * depth)
        for y in range(SH):
            for x in range(SW):
                if not m[y, x]:
                    continue
                edge = (y == 0 or not m[y - 1, x]) or (x == 0 or not m[y, x - 1]) or (x == SW - 1 or not m[y, x + 1])
                out[y, x, :3] = mix(rim, fill, 0.15 * depth) if edge and y < SH - 1 else fill
                out[y, x, 3] = 255
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def glow_scene(img, rows, F, shine=0):
    """Inside the window: a sunburst in the foil's colour, brightest just behind the hero, and a dark ground."""
    base, light, dark, acc = F
    x0, y0, x1, y1 = WIN
    cx, cy = (x0 + x1) / 2, y0 + (y1 - y0) * 0.42
    core = mix(light, (255, 255, 236), 0.65)
    for y, (l, r) in rows.items():
        for x in range(l, r + 1):
            d = math.hypot(x - cx, (y - cy) * 1.15) / 36.0
            c = mix(core, light, min(1, d * 2.2)) if d < 0.45 else mix(light, mix(base, dark, 0.55), min(1, (d - 0.45) / 0.6))
            ang = math.atan2(y - cy, x - cx)
            if d > 0.18 and int((ang + math.pi) / (math.pi / 9)) % 2 == 0:
                c = mix(c, core, 0.28 * max(0.0, 1 - d * 0.8))
            if shine >= 2:
                c = mix(c, PRISM[int((ang + math.pi) / (math.pi / 5)) % len(PRISM)], 0.12 * min(1, d))
            img[y, x, :3] = c
            img[y, x, 3] = 255
    # the ground: a near-black rise across the bottom of the hole, rim-lit along its crest
    gcol = mix(dark, (0, 0, 0), 0.72)
    rim = mix(light, (255, 255, 255), 0.35)
    for y, (l, r) in rows.items():
        for x in range(l, r + 1):
            top = y1 - 5 + int(round(1.6 * math.cos((x - cx) / 9.0)))
            if y >= top:
                img[y, x, :3] = rim if y == top else gcol


def sparkles(img, pts, F):
    base, light, dark, acc = F
    for x, y in pts:
        for dx, dy, t in ((0, 0, 1.0), (-1, 0, 0.7), (1, 0, 0.7), (0, -1, 0.7), (0, 1, 0.7), (-2, 0, 0.3), (2, 0, 0.3),
                          (0, -2, 0.3), (0, 2, 0.3)):
            img[y + dy, x + dx, :3] = mix(img[y + dy, x + dx, :3], (255, 255, 245), t)


def make(pid, P):
    rng = random.Random(pid)
    F = FOILS[P["foil"]]
    global WIN
    if P.get("sil"):  # a shop pack: a backlit silhouette, drawn here, the top few rows breaking out of the tear
        WIN = (11, 54, 73, 110)
        back = wrapper(F, rng, P.get("shine", 0))
        rows = window_shape(rng)
        glow_scene(back, rows, F, P.get("shine", 0))
        sparkles(back, P.get("sparkles", []), F)
        torn_edges(back, rows, F)
        emblem_field(back, F)
        icon_emblem(back, icon_mask(P["icon"]), F)
        gem(back, F, P.get("gem", "amber"))
        return save(pid, back, pop_layer(silhouette_art(P["sil"], F), rows, "front", inner_shadow=False))
    hero = load_hero(*P["hero"])
    big = hero
    if hero is not None:
        # small (classic) heroes are drawn at a whole-number scale, as big as the window allows
        k = 1
        for s_ in (2, 3):
            if hero.height * s_ <= 72 and hero.width * s_ <= 66:
                k = s_
        big = hero.resize((hero.width * k, hero.height * k), Image.NEAREST) if k > 1 else hero
        # the tear fits the hero: feet near its bottom, the top 10 rows breaking out over its edge
        y1 = 110
        y0 = max(50, min(84, y1 - 4 - min(big.height, 72) + 10))
        WIN = (11, y0, 73, y1)
    back = wrapper(F, rng, P.get("shine", 0))
    rows = window_shape(rng)
    scene(back, rows, SCENES[P.get("scene", "dusk")], rng)
    torn_edges(back, rows, F)
    emblem_field(back, F)
    silhouette_emblem(back, hero, F)
    gem(back, F, P.get("gem", "amber"))
    return save(pid, back, pop_layer(big, rows, P.get("crop", "front")))


def save(pid, back, pop):
    os.makedirs(OUT, exist_ok=True)
    b = Image.fromarray(back.clip(0, 255).astype(np.uint8), "RGBA")
    p = Image.fromarray(pop.clip(0, 255).astype(np.uint8), "RGBA")
    b.save(os.path.join(OUT, pid + "_back.png"))
    p.save(os.path.join(OUT, pid + "_pop.png"))
    full = b.copy()
    full.alpha_composite(p)
    full.save(os.path.join(OUT, pid + ".png"))
    return full


def main():
    ids = sys.argv[1:] or list(PACKS)
    meta = {}
    for pid in ids:
        P = PACKS[pid]
        if P.get("sil"):
            make(pid, P)
            meta[pid] = dict(P)
            print("pack %s" % pid)
            continue
        h = load_hero(*P["hero"])
        if h is None:
            print("skip %s: no hero art yet" % pid)
            continue
        if not (str(P["hero"][1]).startswith("boss_") or h.height >= 28 or h.width >= 40):
            raise SystemExit("%s: a pack's hero must be a boss or a big troop, not %s" % (pid, P["hero"][1]))
        make(pid, P)
        meta[pid] = {k: v for k, v in P.items() if k != "hero"}
        meta[pid]["hero"] = list(P["hero"])
        print("pack %s" % pid)
    # the campaign's ages (wave ranges), so the game can pick the era pack for a wave
    B = json.load(open(os.path.join(ROOT, "design", "campaign", "blueprint.json")))
    ages = []
    for st in B["stages"]:
        a = str(st["age"])
        if not ages or ages[-1]["name"] != a:
            ages.append({"name": a, "first": int(st["wave"]), "last": int(st["wave"])})
        ages[-1]["last"] = int(st["wave"])
    out = {"size": [W, H], "strip": CRIMP + 3, "packs": {k: v for k, v in meta.items() if v.get("kind") != "test"},
           "ages": ages}
    with open(os.path.join(OUT, "packs.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
