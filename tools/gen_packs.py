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


def wrapper(F, rng):
    """The foil body: a vertical gradient with a diagonal sheen, a bevelled rim, crimped ends."""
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


def gem(img, F):
    base, light, dark, acc = F
    cx, cy = W // 2, H - CRIMP - 2
    for y in range(-5, 6):
        for x in range(-5, 6):
            d = abs(x) + abs(y)
            if d <= 5:
                c = acc if d >= 4 else mix(acc, (255, 250, 230), 0.4) if (x < 0 and y < 0) else mix(acc, dark, 0.35)
                if d == 5:
                    c = mix(dark, (0, 0, 0), 0.3)
                if d <= 2:
                    c = (230, 160, 60) if (x + y) < 0 else (170, 90, 30)
                img[cy + y, cx + x, :3] = c
                img[cy + y, cx + x, 3] = 255


def pop_layer(hero, rows, crop):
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
    return lay


def make(pid, P):
    rng = random.Random(pid)
    F = FOILS[P["foil"]]
    global WIN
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
    back = wrapper(F, rng)
    rows = window_shape(rng)
    scene(back, rows, SCENES[P.get("scene", "dusk")], rng)
    torn_edges(back, rows, F)
    emblem_field(back, F)
    silhouette_emblem(back, hero, F)
    gem(back, F)
    pop = pop_layer(big, rows, P.get("crop", "front"))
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
