#!/usr/bin/env python3
"""Key art: an army on a ridge at night, banners up, fires and embers below a blood moon. Pixel art, no logo.

Usage: python3 tools/gen_key_art.py   (then: python3 tools/gen_web_shell.py and godot --headless --import)
Writes:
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


def main():
    img = np.zeros((H, W, 3), np.float32)
    sky = [hexc(c) for c in ("06050a", "0a080e", "110b10", "1c0e0e", "2e130c", "54200e", "8a3612", "b04a16")]
    for y in range(H):
        for x in range(W):
            t = min(1.0, max(0.0, (y / (H * 0.66)) ** 1.8))
            img[y, x] = banded(t, sky, x, y)
    # stars, fewer near the glow
    for _ in range(170):
        x, y = rng.randrange(W), rng.randrange(int(H * 0.5))
        b = rng.random()
        img[y, x] = hexc("b8b0a4") * (0.4 + 0.6 * b) if b > 0.25 else img[y, x] + 25
    # the blood moon, upper right, with a banded halo
    mx, my, mr = int(W * 0.79), int(H * 0.21), 15
    halo = [hexc("2a0f0e"), hexc("3c1410"), hexc("561c12")]
    for y in range(H):
        for x in range(W):
            d = math.hypot(x - mx, (y - my) * 1.05)
            if d < mr:
                shade = 0.75 + 0.25 * ((mx - x) + (my - y)) / mr * 0.5
                crater = (x * 7 + y * 13) % 23 == 0 or (x * 3 + y * 5) % 29 == 0
                c = hexc("e8a070") if not crater else hexc("c07850")
                img[y, x] = c * max(0.55, min(1.08, shade))
                if d > mr - 1.5:
                    img[y, x] = hexc("f4c090")
            elif d < mr + 18:
                k = int((d - mr) / 6)
                if (x + y) % 2 == 0 or k == 0:
                    img[y, x] = np.maximum(img[y, x], halo[2 - min(2, k)] * (1.0 if k < 2 else 0.85))
    # two far ranges of mountains
    for seed, base, amp, rough, col, rimc in ((3, H * 0.55, 20, 1.0, "3a1912", "6a2a14"), (5, H * 0.63, 13, 1.6, "24100e", "4a1c10")):
        c = hexc(col)
        for x in range(W):
            top = int(ridge(seed, base, amp, rough, x))
            for y in range(max(0, top), H):
                img[y, x] = c if y > top else hexc(rimc)
    # smoke columns rising from fires behind the ridge (banded, semi-transparent)
    for sx in (int(W * 0.14), int(W * 0.62), int(W * 0.88)):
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
    # the army: spearmen in a long line, banners, the mounted general on the crest
    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            img[y, x] = c
    gx = int(W * 0.47)
    for x in range(4, W - 4, 4):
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
        if rng.random() < 0.8:  # spear
            sl = 10 + rng.randrange(8)
            lean = rng.choice((0, 0, 1))
            for k in range(sl):
                put(x + 3 + (k * lean) // 6, g - h + 4 - k, black)
            put(x + 3 + (sl * lean) // 6, g - h + 4 - sl, hexc("b09078"))  # a glint
        if rng.random() < 0.1:  # banner
            ph = 30 + rng.randrange(10)
            for k in range(ph):
                put(x + 2, g - k, black)
            fc = hexc("6e1612") if rng.random() < 0.6 else hexc("2a3a52")
            for fy in range(6):
                for fx in range(7 - fy // 3):
                    put(x + 3 + fx, g - ph + 1 + fy, fc if (fx + fy) % 5 else fc * 0.7)
    # the general: horse and rider, cloak streaming, sword up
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
    # campfires below the crest and their light
    for fx in (int(W * 0.12), int(W * 0.3), int(W * 0.66), int(W * 0.84)):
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
    os.makedirs(OUT, exist_ok=True)
    out.save(os.path.join(OUT, "key_art.png"))
    big = out.resize((W * 4, H * 4), Image.NEAREST)
    big.save(os.path.join(OUT, "boot_splash.png"))
    print("key art %dx%d" % (W, H))


if __name__ == "__main__":
    main()
