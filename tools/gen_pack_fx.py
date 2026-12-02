#!/usr/bin/env python3
"""Effects for opening boosters (scripts/deck/pack_opening.gd), in assets/gen/fx/:
pack_rays.png (a god-ray fan, white, tinted in game), pack_ring.png (a shockwave ring), pack_spark.png (a four-point
star), pack_scrap.png (a torn paper scrap), pack_glow.png (a soft round glow), pack_banner.png (a rarity banner, tinted).
Pixel art drawn small and scaled up with nearest neighbour, like the rest of the UI.
Usage: python3 tools/gen_pack_fx.py
"""
import math
import os

from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "gen", "fx")
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def save(img, name, scale):
    img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    img.save(os.path.join(OUT, name + ".png"))


def rays():
    """16 tapered rays from the centre, alpha fading outward, dithered (no smooth gradients)."""
    S = 96
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    p = img.load()
    c = (S - 1) / 2.0
    for y in range(S):
        for x in range(S):
            dx, dy = x - c, y - c
            r = math.hypot(dx, dy) / c
            if r > 1.0:
                continue
            a = math.atan2(dy, dx)
            beam = (math.cos(a * 8) + 1) / 2  # 16 rays
            beam = beam ** 3 * (0.6 + 0.4 * ((math.cos(a * 3 + 1.0) + 1) / 2))
            v = beam * (1 - r) ** 1.4 + max(0.0, 0.5 - r) * 0.6
            v = v * 1.15 + (BAYER[y % 4][x % 4] / 16.0 - 0.5) * 0.18
            q = min(4, int(v * 5))
            if q > 0:
                p[x, y] = (255, 255, 255, [0, 50, 95, 150, 210][q])
    save(img, "pack_rays", 4)


def ring():
    S = 48
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    p = img.load()
    c = (S - 1) / 2.0
    for y in range(S):
        for x in range(S):
            r = math.hypot(x - c, y - c)
            d = abs(r - (c - 3))
            if d < 1.0:
                p[x, y] = (255, 255, 255, 255)
            elif d < 2.2 and (x + y) % 2 == 0:
                p[x, y] = (255, 255, 255, 140)
    save(img, "pack_ring", 4)


def spark():
    img = Image.new("RGBA", (7, 7), (0, 0, 0, 0))
    p = img.load()
    for k in range(7):
        a = 255 if 2 <= k <= 4 else 150
        p[3, k] = (255, 255, 255, a)
        p[k, 3] = (255, 255, 255, a)
    save(img, "pack_spark", 2)


def scrap():
    img = Image.new("RGBA", (6, 5), (0, 0, 0, 0))
    p = img.load()
    shape = [".####.", "######", "#####.", ".####.", "..##.."]
    for y, row in enumerate(shape):
        for x, ch in enumerate(row):
            if ch == "#":
                p[x, y] = (255, 255, 255, 255) if y < 3 else (200, 200, 200, 255)
    save(img, "pack_scrap", 2)


def glow():
    S = 32
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    p = img.load()
    c = (S - 1) / 2.0
    for y in range(S):
        for x in range(S):
            r = math.hypot(x - c, y - c) / c
            if r < 1.0:
                v = (1 - r) ** 2 + (BAYER[y % 4][x % 4] / 16.0 - 0.5) * 0.12
                q = min(4, int(v * 5))
                if q > 0:
                    p[x, y] = (255, 255, 255, [0, 40, 80, 130, 190][q])
    save(img, "pack_glow", 4)


def banner():
    """A swallow-tailed ribbon, light so it tints well: highlights on top, a fold shadow under."""
    W, H = 64, 14
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p = img.load()
    for y in range(H):
        for x in range(W):
            inside = 2 <= y <= H - 3
            notch = (x < 5 and abs(y - H / 2) < (5 - x) * 0.9) or (x > W - 6 and abs(y - H / 2) < (x - (W - 6)) * 0.9)
            if not inside or notch:
                continue
            col = (236, 236, 236)
            if y == 2:
                col = (255, 255, 255)
            elif y == 3:
                col = (250, 250, 250)
            elif y >= H - 4:
                col = (170, 170, 170)
            if x in (6, W - 7):
                col = (150, 150, 150)
            p[x, y] = col + (255,)
    # outline
    a = img.copy().load()
    for y in range(H):
        for x in range(W):
            if a[x, y][3] == 0 and any(0 <= x + dx < W and 0 <= y + dy < H and a[x + dx, y + dy][3] > 0
                                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                p[x, y] = (24, 18, 28, 255)
    save(img, "pack_banner", 4)


def main():
    os.makedirs(OUT, exist_ok=True)
    rays()
    ring()
    spark()
    scrap()
    glow()
    banner()
    print("pack fx: 6 images")


if __name__ == "__main__":
    main()
