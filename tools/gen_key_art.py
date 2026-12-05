#!/usr/bin/env python3
"""Key art: an army on a ridge at night, banners up, fires and embers below a blood moon. Pixel art, no logo.

Usage: python3 tools/gen_key_art.py   (then: python3 tools/gen_web_shell.py and godot --headless --import)
Writes:
  assets/gen/ui/pixel/<id>.png    more scenes in the same style, palette and size (SCENES: other ages and places), for
                                  the title's "Pixel art" backdrop (UIKit.PIXEL_SCENES, shuffled every 15 minutes)
  assets/gen/ui/key_art.png       the scene on its pixel grid (W x H), shown scaled with nearest-neighbour: the web
                                  loader (inlined by tools/gen_web_shell.py), the in-game title card and menus' backdrop
  assets/gen/ui/boot_splash.png   the same scene x4 with a soot margin, for project.godot's boot splash (no filtering)
The title sits in the empty sky in the upper middle, so the art leaves it dark.
"""
import math
import os
import random

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "gen", "ui")
W, H = 320, 180
rng = random.Random(1914)


def hexc(s):
    s = s.lstrip("#")
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16.0


def banded(t, cols, x, y):
    """Pick from a list of colours along t (0..1) with ordered dithering between neighbours: crisp bands, no blur."""
    n = len(cols) - 1
    f = t * n
    i = min(n - 1, int(f))
    frac = f - i
    return cols[i + 1] if frac > BAYER[y % 4, x % 4] else cols[i]


def ridge(seed, base, amp, rough, x):
    r = random.Random(seed)
    ph = [r.random() * 6.28 for _ in range(4)]
    return base + amp * (0.5 * math.sin(x * 0.011 * rough + ph[0]) + 0.3 * math.sin(x * 0.027 * rough + ph[1])
                         + 0.15 * math.sin(x * 0.063 * rough + ph[2]) + 0.08 * math.sin(x * 0.17 * rough + ph[3]))


# The scenes: the original (key art: a spear host and its general on a ridge under a blood moon) and five more, each a
# variation on it: the sky's bands, the moon (or a low sun), a skyline on the far range, who stands in the line, the
# general (or none), where the fires and smoke columns are, flares.
KEY = {"seed": 1914}
SCENES = {
    "pyramids": {"seed": 1274, "sky": ("06050a", "0c080c", "160c0e", "2a120c", "4a1c0c", "7a3010", "a8481a", "c8642a"),
                 "moon": (0.2, 0.3, 17, "f0b070", "d08850"), "stars": 90, "skyline": "pyramids", "troops": "khopesh",
                 "smoke": (0.08, 0.7), "fires": (0.1, 0.34, 0.6, 0.9), "banner": ("8a5a12", "2a3a52")},
    "castle": {"seed": 1346, "moon": (0.82, 0.18, 13, "d8c8b0", "b0a08a"), "skyline": "castle", "troops": "knights",
               "smoke": (0.6, 0.72, 0.86), "fires": (0.14, 0.32, 0.7, 0.88), "banner": ("6e1612", "1c2a5a")},
    "legion": {"seed": 52, "sky": ("06050a", "0a080e", "120a10", "220e0e", "3a140c", "64220e", "963a14", "bc5418"),
               "moon": (0.16, 0.22, 14, "e8a070", "c07850"), "skyline": "temple", "troops": "legion",
               "smoke": (0.4, 0.78), "fires": (0.12, 0.38, 0.62, 0.9), "banner": ("7a1410", "7a1410")},
    "redcoats": {"seed": 1815, "sky": ("07060a", "0c090e", "140c10", "221010", "36160e", "5a220e", "823414", "a04416"),
                 "moon": None, "stars": 60, "skyline": "town", "troops": "muskets", "general": True,
                 "smoke": (0.1, 0.3, 0.55, 0.75, 0.92), "fires": (0.2, 0.72), "banner": ("6e1612", "d8ccb4"), "haze": True},
    "trenches": {"seed": 1916, "sky": ("050506", "08080a", "0e0c0e", "181010", "2a140e", "4a1c0e", "6e2a10", "8e3a14"),
                 "moon": (0.8, 0.14, 11, "c8b8a0", "a09078"), "stars": 40, "skyline": "ruins", "troops": "rifles",
                 "general": False, "smoke": (0.2, 0.45, 0.8), "fires": (0.08, 0.5, 0.94), "flares": ((0.12, 0.16), (0.9, 0.3)),
                 "wire": True, "banner": None},
}


def skyline(img, kind, put, rng, far):
    """A silhouette on the far range (far: its top row per column), in the range's own dark."""
    c, lit = hexc("2a120e"), hexc("6a2a14")
    if kind == "pyramids":
        for (px, ph) in ((0.3, 34), (0.47, 24), (0.7, 40)):
            cx = int(W * px)
            base = far[cx] + 3
            for k in range(ph):
                for x in range(cx - (ph - k), cx + (ph - k) + 1):
                    put(x, base - k, lit if x == cx - (ph - k) else c)
    elif kind == "castle":
        cx = int(W * 0.66)
        base = far[cx] + 2
        for x in range(cx - 34, cx + 35):
            for y in range(base - 14, base + 1):
                put(x, y, c)
            if x % 4 < 2:
                put(x, base - 15, c)
        for tx, th in ((-34, 30), (-12, 38), (12, 34), (34, 26)):
            for x in range(cx + tx - 4, cx + tx + 5):
                for y in range(base - th, base + 1):
                    put(x, y, c)
                if (x - tx) % 3 == 0:
                    put(x, base - th - 1, c)
            for y in range(base - th + 6, base - th + 9):  # a burning window
                put(cx + tx, y, hexc("e0782a"))
    elif kind == "temple":
        cx = int(W * 0.72)
        base = far[cx] + 2
        for x in range(cx - 30, cx + 31):
            for y in range(base - 4, base + 1):
                put(x, y, c)
            for y in range(base - 30, base - 25):
                put(x, y, c)
        for k in range(31):
            for x in range(cx - 30 + k, cx + 31 - k):
                if k < 9:
                    put(x, base - 30 - k, c)
        for k in range(8):
            if k == 5:
                continue  # a fallen column
            x0 = cx - 27 + k * 8
            for x in range(x0, x0 + 3):
                for y in range(base - 25, base - 4):
                    put(x, y, c)
    elif kind == "town":
        for k in range(9):
            cx = int(W * (0.05 + k * 0.11)) + rng.randrange(6)
            base = far[min(W - 1, cx)] + 4
            w, h = 6 + rng.randrange(6), 8 + rng.randrange(8)
            for x in range(cx - w, cx + w + 1):
                for y in range(base - h, base + 1):
                    put(x, y, c)
            for r in range(w + 1):  # a pitched roof
                for x in range(cx - w + r, cx + w - r + 1):
                    put(x, base - h - r // 2, c)
            if rng.random() < 0.5:
                put(cx, base - h + 3, hexc("e0782a"))
        mx = int(W * 0.84)  # a windmill
        base = far[mx] + 3
        for y in range(base - 22, base + 1):
            for x in range(mx - 3 + (base - y) // 10, mx + 4 - (base - y) // 10):
                put(x, y, c)
        for a in (0.5, 2.07, 3.64, 5.21):
            for r in range(18):
                put(int(mx + math.cos(a) * r), int(base - 22 + math.sin(a) * r), c)
    elif kind == "ruins":
        for k in range(12):
            cx = int(W * (0.03 + k * 0.085)) + rng.randrange(8)
            base = far[min(W - 1, cx)] + 4
            w, h = 4 + rng.randrange(7), 6 + rng.randrange(18)
            for x in range(cx - w, cx + w + 1):
                top = base - h + abs(((x - cx) * 7) % 9 - 4) * 2  # a broken top
                for y in range(top, base + 1):
                    put(x, y, c)
        for k in range(5):  # shattered trees
            tx = rng.randrange(W)
            base = far[tx] + 6
            for y in range(base - 12 - rng.randrange(8), base):
                put(tx, y, c)


def main():
    scene(KEY, os.path.join(OUT, "key_art.png"), splash=True)
    os.makedirs(os.path.join(OUT, "pixel"), exist_ok=True)
    for sid, S in SCENES.items():
        scene(S, os.path.join(OUT, "pixel", sid + ".png"))


def scene(S, path, splash=False):
    global rng
    rng = random.Random(S["seed"])
    img = np.zeros((H, W, 3), np.float32)
    sky = [hexc(c) for c in S.get("sky", ("06050a", "0a080e", "110b10", "1c0e0e", "2e130c", "54200e", "8a3612", "b04a16"))]
    for y in range(H):
        for x in range(W):
            t = min(1.0, max(0.0, (y / (H * 0.66)) ** 1.8))
            img[y, x] = banded(t, sky, x, y)
    # stars, fewer near the glow
    for _ in range(S.get("stars", 170)):
        x, y = rng.randrange(W), rng.randrange(int(H * 0.5))
        b = rng.random()
        img[y, x] = hexc("b8b0a4") * (0.4 + 0.6 * b) if b > 0.25 else img[y, x] + 25
    # the blood moon, upper right, with a banded halo
    mx, my, mr = int(W * 0.79), int(H * 0.21), 15
    mc, cc = "e8a070", "c07850"
    if S.get("moon", 1) != 1 and S["moon"] is not None:
        mx, my, mr, mc, cc = int(W * S["moon"][0]), int(H * S["moon"][1]), S["moon"][2], S["moon"][3], S["moon"][4]
    halo = [hexc("2a0f0e"), hexc("3c1410"), hexc("561c12")]
    for y in (range(H) if S.get("moon", 1) is not None else ()):
        for x in range(W):
            d = math.hypot(x - mx, (y - my) * 1.05)
            if d < mr:
                shade = 0.75 + 0.25 * ((mx - x) + (my - y)) / mr * 0.5
                crater = (x * 7 + y * 13) % 23 == 0 or (x * 3 + y * 5) % 29 == 0
                c = hexc(mc) if not crater else hexc(cc)
                img[y, x] = c * max(0.55, min(1.08, shade))
                if d > mr - 1.5:
                    img[y, x] = hexc("f4c090") if mc == "e8a070" else np.minimum(255, hexc(mc) * 1.08)
            elif d < mr + 18:
                k = int((d - mr) / 6)
                if (x + y) % 2 == 0 or k == 0:
                    img[y, x] = np.maximum(img[y, x], halo[2 - min(2, k)] * (1.0 if k < 2 else 0.85))
    # two far ranges of mountains
    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            img[y, x] = c
    for seed, base, amp, rough, col, rimc in ((3, H * 0.55, 20, 1.0, "3a1912", "6a2a14"), (5, H * 0.63, 13, 1.6, "24100e", "4a1c10")):
        c = hexc(col)
        if seed == 5 and S.get("skyline"):  # the set piece stands on the far range, in front of the farther one
            skyline(img, S["skyline"], put, rng, [int(ridge(3, H * 0.55, 20, 1.0, x)) for x in range(W)])
        for x in range(W):
            top = int(ridge(seed, base, amp, rough, x))
            for y in range(max(0, top), H):
                img[y, x] = c if y > top else hexc(rimc)
    # smoke columns rising from fires behind the ridge (banded, semi-transparent)
    for sx in [int(W * f) for f in S.get("smoke", (0.14, 0.62, 0.88))]:
        top = H * 0.12
        for y in range(int(top), int(H * 0.74)):
            u = min(1.0, (H * 0.74 - y) / (H * 0.74 - top))  # 0 at the fire, 1 at the top
            spread = 4 + u * 26
            cx = sx + u * u * 70 + math.sin(u * 7 + sx) * 5
            for x in range(int(cx - spread), int(cx + spread) + 1):
                if 0 <= x < W:
                    d = abs(x - cx) / spread
                    a = (1 - d * d) * (1 - u) ** 0.6 * 0.6
                    a = math.floor(a * 4 + BAYER[y % 4, x % 4]) / 4
                    if a > 0:
                        img[y, x] = img[y, x] * (1 - a) + hexc("4a3634") * a
    # the near ridge: a black hill the army stands on
    ridge_y = [int(ridge(9, H * 0.8, 6, 0.7, x) - 16 * math.exp(-((x - W * 0.47) / 46.0) ** 2)) for x in range(W)]
    black, rim = hexc("060405"), hexc("5a2010")
    for x in range(W):
        for y in range(ridge_y[x], H):
            img[y, x] = black
        img[ridge_y[x], x] = rim if x % 3 else hexc("7a3014")
    # flares hanging in the sky, lighting the smoke
    for fx, fy in S.get("flares", ()):
        cx, cy = int(W * fx), int(H * fy)
        for y in range(cy - 14, cy + 15):
            for x in range(cx - 16, cx + 17):
                d = math.hypot(x - cx, y - cy)
                if 2 < d < 15 and (x + y) % 2 == 0 and 0 <= x < W and 0 <= y < H:
                    img[y, x] = np.maximum(img[y, x], hexc("3a2a1c") * (1.0 if d < 8 else 0.7))
        for (dx, dy, c) in ((0, 0, "fff0c8"), (-1, 0, "e8c890"), (1, 0, "e8c890"), (0, -1, "e8c890"), (0, 1, "e8c890")):
            put(cx + dx, cy + dy, hexc(c))
        for k in range(1, 22):  # its trail
            if k % 2:
                put(cx - k // 4, cy + 2 + k, hexc("5a4a3a"))
    # the army: spearmen in a long line, banners, the mounted general on the crest
    troops = S.get("troops", "spear")
    gx = int(W * 0.47) if S.get("general", True) else -999
    for x in range(4, W - 4, 4 if troops in ("spear", "khopesh") else 5):
        if abs(x - gx) < 16:
            continue
        x += rng.randrange(2)
        g = ridge_y[min(W - 1, x)] + 1
        h = 9 + rng.randrange(4)
        for k in range(2, h):  # body and shield arm
            put(x, g - k, black)
            put(x + 1, g - k, black)
            put(x + 2, g - k, black) if k > h - 6 else None
        put(x, g, black)
        put(x + 2, g, black)
        put(x + 1, g - 1, black)
        for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1), (0, -1), (1, -1)):  # helmeted head
            put(x + dx, g - h - 1 + dy, black)
        if troops != "spear":
            kit(troops, x, g, h, put, black)
        elif rng.random() < 0.8:  # spear
            sl = 10 + rng.randrange(8)
            lean = rng.choice((0, 0, 1))
            for k in range(sl):
                put(x + 3 + (k * lean) // 6, g - h + 4 - k, black)
            put(x + 3 + (sl * lean) // 6, g - h + 4 - sl, hexc("b09078"))  # a glint
        if rng.random() < 0.1 and S.get("banner", 1) is not None:  # banner
            ph = 30 + rng.randrange(10)
            for k in range(ph):
                put(x + 2, g - k, black)
            bc = S.get("banner", ("6e1612", "2a3a52"))
            fc = hexc(bc[0]) if rng.random() < 0.6 else hexc(bc[1])
            for fy in range(6):
                for fx in range(7 - fy // 3):
                    put(x + 3 + fx, g - ph + 1 + fy, fc if (fx + fy) % 5 else fc * 0.7)
    # the general: horse and rider, cloak streaming, sword up
    if gx < 0:
        gx = int(W * 0.47)
        if S.get("wire"):  # no general: barbed wire along the crest
            for x in range(0, W):
                y = ridge_y[x] - 3
                if x % 6 in (0, 3):
                    put(x, y - 1 if x % 6 == 0 else y + 1, black)
                put(x, y, black if x % 3 else hexc("3a2a24"))
                if x % 12 == 0:
                    for k in range(6):
                        put(x, y - 3 + k, black)
        return finish(S, img, ridge_y, put, path, splash)
    g = ridge_y[gx] + 1
    big = {}
    horse = ["......XX....", ".....XXXX...", "XXXXXXXXX...", "XXXXXXXXXX..", ".XXXXXXXX...", ".X.X...X.X..", ".X.X...X.X..", ".X..X..X..X."]
    def blit(rows, ox, oy, c, s=2):
        for r, row in enumerate(rows):
            for cc, ch in enumerate(row):
                if ch == "X":
                    for a in range(s):
                        for b in range(s):
                            put(ox + cc * s + a, oy + r * s + b, c)
    hh = len(horse) * 2
    blit(horse, gx - 12, g - hh, black)
    rider = [".XX.", ".XX.", "XXXX", "XXXX", "XXXX", ".XX."]
    blit(rider, gx - 4, g - hh - 10, black)
    for k in range(13):  # cloak streaming behind
        for t in range(3 + k // 5):
            put(gx - 5 - k, g - hh - 6 + k // 3 + t, hexc("6e1612") if t == 0 else hexc("3c0a09"))
    for k in range(18):  # sword raised, catching the moon
        put(gx + 3 + k // 5, g - hh - 9 - k, hexc("e8d4b0") if k > 6 else black)
        put(gx + 4 + k // 5, g - hh - 9 - k, hexc("8a7a68") if k > 6 else black)
    for k in range(-3, 4):  # crossguard
        put(gx + 4 + k, g - hh - 15, black)
    return finish(S, img, ridge_y, put, path, splash)


def kit(troops, x, g, h, put, black):
    """What a man in the line carries, by age (the spearman's is drawn inline, as the key art always has)."""
    hd = g - h - 1
    glint = hexc("b09078")
    if troops == "khopesh":
        for k in range(6):
            put(x + 3, hd + 4 - k, black)
        put(x + 4, hd - 2, black)
        put(x + 5, hd - 1, glint)
        if x % 3 == 0:  # a tall spear here and there
            for k in range(16):
                put(x - 1, g - 2 - k * 1, black)
            put(x - 1, g - 18, glint)
    elif troops == "knights":
        for k in range(22):  # a lance with a pennant
            put(x + 3 + k // 11, hd + 6 - k, black)
        put(x + 5, hd - 16, hexc("8e1f1a"))
        put(x + 6, hd - 16, hexc("8e1f1a"))
        put(x + 6, hd - 15, hexc("6e1612"))
        put(x - 1, hd - 1, black)  # a great helm's crest
        put(x + 1, hd - 2, black)
    elif troops == "legion":
        for k in range(1, 9):  # the scutum
            for dx in (-1, 0):
                put(x + dx, g - 1 - k, black)
        put(x - 1, g - 6, hexc("5a2010"))
        for k in range(8):  # pilum raised
            put(x + 3, hd + 3 - k, black)
        put(x + 3, hd - 5, glint)
        put(x + 1, hd - 2, black)  # crest
        put(x, hd - 2, black)
    elif troops == "muskets":
        for k in range(3):  # shako
            put(x, hd - 1 - k, black)
            put(x + 1, hd - 1 - k, black)
        for k in range(14):  # musket and bayonet, shouldered
            put(x + 3, hd + 8 - k, black)
        put(x + 3, hd - 6, glint)
        put(x + 3, hd - 7, glint)
    elif troops == "rifles":
        for dx in (-1, 0, 1, 2):  # the brodie helmet's brim
            put(x + dx, hd, black)
        for k in range(12):  # rifle at the port, bayonet up
            put(x + 2 + k // 3, hd + 7 - k, black)
        put(x + 6, hd - 5, glint)


def finish(S, img, ridge_y, put, path, splash):
    # campfires below the crest and their light
    for fx in [int(W * f) for f in S.get("fires", (0.12, 0.3, 0.66, 0.84))]:
        fy = ridge_y[fx] + 9
        for y in range(fy - 14, fy + 6):
            for x in range(fx - 16, fx + 16):
                if 0 <= x < W and 0 <= y < H and y > ridge_y[min(W - 1, max(0, x))]:
                    d = math.hypot(x - fx, (y - fy) * 1.6)
                    if d < 15 and (x + y) % 2 == 0:
                        img[y, x] = np.maximum(img[y, x], hexc("2c0e06") * (1.0 if d < 9 else 0.7))
        for (dx, dy, c) in ((0, 0, "ffd27a"), (-1, 0, "e0782a"), (1, 0, "e0782a"), (0, -1, "ffb45a"), (0, -2, "e0782a"), (-1, 1, "8e1f1a"), (1, 1, "8e1f1a"), (0, 1, "c8402f")):
            put(fx + dx, fy + dy, hexc(c))
    # embers rising
    for _ in range(90):
        x = rng.randrange(W)
        y = rng.randrange(int(H * 0.3), H - 4)
        c = hexc(rng.choice(("ffb45a", "e0782a", "c8402f", "ffd27a")))
        put(x, y, c)
        if rng.random() < 0.3:
            put(x, y + 1, c * 0.5)
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
    if splash:
        big = out.resize((W * 4, H * 4), Image.NEAREST)
        big.save(os.path.join(OUT, "boot_splash.png"))
    print("%s %dx%d" % (os.path.basename(path), W, H))


if __name__ == "__main__":
    main()
