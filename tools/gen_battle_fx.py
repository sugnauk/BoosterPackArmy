#!/usr/bin/env python3
"""Battle feedback sprites in assets/gen/fx/ (drawn by scripts/action/fx_layer.gd at world scale):
skull.png   a skull over crossed bones (white, tinted in game), popped over every enemy kill;
angel.png   a 2-frame strip (wings up, wings down) of a small angel that rises from each of your fallen soldiers;
coin_px.png a tiny spinning-coin glint for elite kills.
Usage: python3 tools/gen_battle_fx.py
"""
import os

from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "gen", "fx")
O = (20, 16, 24, 255)


def from_rows(rows, pal):
    h = len(rows)
    w = max(len(r) for r in rows)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    p = img.load()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in pal:
                p[x, y] = pal[ch]
    return img


def outline(img):
    w, h = img.size
    src = img.load()
    out = img.copy()
    p = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] == 0 and any(0 <= x + dx < w and 0 <= y + dy < h and src[x + dx, y + dy][3] > 0
                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                p[x, y] = O
    return out


def pad(img, n=1):
    out = Image.new("RGBA", (img.width + 2 * n, img.height + 2 * n), (0, 0, 0, 0))
    out.paste(img, (n, n))
    return out


PAL = {"#": (255, 255, 255, 255), "s": (200, 200, 210, 255), ".": (30, 24, 34, 255), "b": (235, 235, 240, 255)}

SKULL = [
    "b.......b",
    "bb.###.bb",
    ".b#####b.",
    "..#.#.#..",
    "..#####..",
    "...#s#...",
    "..bs#sb..",
    ".bb...bb.",
    "b.......b",
]

ANGEL_UP = [
    "....ooo....",
    "...o...o...",
    "....ooo....",
    "w...fff...w",
    "ww..fff..ww",
    "wwwrrrrrwww",
    ".wwrrrrrww.",
    "..wrrrrrw..",
    "...rrrrr...",
    "...rrrrr...",
    "..rrrrrrr..",
]
ANGEL_DOWN = [
    "....ooo....",
    "...o...o...",
    "....ooo....",
    "....fff....",
    "....fff....",
    "..wrrrrrw..",
    ".wwrrrrrww.",
    "wwwrrrrrwww",
    "ww.rrrrr.ww",
    "w..rrrrr..w",
    "..rrrrrrr..",
]
APAL = {"o": (255, 220, 90, 255), "f": (250, 214, 180, 255), "r": (245, 245, 255, 255), "w": (210, 230, 255, 255)}

COIN = [
    ".##.",
    "#yy#",
    "#yy#",
    ".##.",
]
CPAL = {"#": (200, 140, 30, 255), "y": (255, 225, 90, 255)}


def main():
    os.makedirs(OUT, exist_ok=True)
    skull = outline(pad(from_rows([r.replace(".", " ") for r in SKULL], PAL)))
    skull.save(os.path.join(OUT, "skull.png"))
    a = outline(pad(from_rows(ANGEL_UP, APAL)))
    b = outline(pad(from_rows(ANGEL_DOWN, APAL)))
    strip = Image.new("RGBA", (a.width * 2, a.height), (0, 0, 0, 0))
    strip.paste(a, (0, 0))
    strip.paste(b, (a.width, 0))
    strip.save(os.path.join(OUT, "angel.png"))
    outline(pad(from_rows(COIN, CPAL))).save(os.path.join(OUT, "coin_px.png"))
    print("battle fx: skull, angel, coin")


if __name__ == "__main__":
    main()
