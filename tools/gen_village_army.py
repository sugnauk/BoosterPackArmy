#!/usr/bin/env python3
"""Village sprites for the army's infrastructure (assets/gen/home/): farm fields, stables, a workshop, a waystation,
a horse, a muster yard and a supply wagon. Used by scripts/action/home.gd to show the village growing with each upgrade.
Usage: python3 tools/gen_village_army.py
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_art as G  # noqa: E402


def canvas(w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def R(d, x0, y0, x1, y1, c):
    d.rectangle((x0, y0, x1, y1), fill=G.rgba(c))


def finish(img, name):
    img = G.rim_shade(G.outline(img))
    G.save(img, "home", name + ".png")
    G.save(G.normal_map(img), "home", name + "_n.png")


def farm():
    img, d = canvas(36, 22)
    R(d, 1, 3, 34, 20, (120, 84, 50))
    for y in range(4, 20, 3):
        R(d, 2, y, 33, y, (96, 66, 40))
        for x in range(3, 33, 3):
            G.px(d, x, y - 1, (110, 170, 60) if (x + y) % 2 else (200, 180, 70))
            G.px(d, x, y - 2, (130, 190, 70))
    R(d, 0, 2, 35, 2, (150, 120, 80))
    for x in range(0, 36, 5):
        R(d, x, 0, x, 3, (150, 120, 80))
    finish(img, "farm")


def stables():
    img, d = canvas(44, 30)
    R(d, 3, 12, 40, 28, (140, 96, 58))
    d.polygon([(1, 13), (21, 2), (42, 13)], fill=G.rgba((150, 60, 40)))
    for x in range(4, 40, 3):
        G.px(d, x, 10 if x < 21 else 10, (120, 50, 34))
    for k, x in enumerate((7, 18, 29)):
        R(d, x, 17, x + 7, 28, (70, 46, 30))
        R(d, x + 1, 17, x + 6, 20, (100, 70, 44))
        G.px(d, x + 3, 22, (200, 150, 90))
    R(d, 3, 27, 40, 28, (90, 60, 38))
    R(d, 19, 6, 23, 9, (230, 210, 150))  # hay loft
    finish(img, "stables")


def workshop():
    img, d = canvas(36, 34)
    R(d, 4, 14, 32, 32, (120, 110, 100))
    d.polygon([(2, 15), (18, 5), (34, 15)], fill=G.rgba((80, 70, 70)))
    R(d, 24, 2, 28, 12, (90, 80, 76))
    R(d, 23, 1, 29, 2, (60, 54, 52))
    R(d, 8, 20, 14, 32, (70, 50, 34))
    R(d, 18, 19, 28, 25, (230, 170, 80))
    R(d, 19, 20, 27, 24, (255, 210, 110))
    for x in range(4, 33, 4):
        G.px(d, x, 16, (100, 92, 84))
    R(d, 30, 26, 34, 32, (150, 110, 70))  # crates
    G.px(d, 32, 28, (200, 160, 90))
    finish(img, "workshop")


def waystation():
    img, d = canvas(20, 30)
    R(d, 8, 6, 11, 28, (150, 146, 140))
    R(d, 6, 26, 13, 29, (120, 116, 110))
    R(d, 3, 8, 16, 12, (130, 96, 60))
    d.polygon([(15, 8), (19, 10), (15, 12)], fill=G.rgba((130, 96, 60)))
    R(d, 8, 1, 11, 5, (60, 54, 52))
    G.px(d, 9, 3, (255, 210, 110))
    G.px(d, 10, 3, (255, 230, 150))
    finish(img, "waystation")


def horse():
    img, d = canvas(20, 16)
    col = (140, 96, 60)
    d.ellipse((3, 5, 15, 11), fill=G.rgba(col))
    d.polygon([(13, 6), (16, 1), (19, 3), (16, 8)], fill=G.rgba(col))
    for x in (5, 7, 12, 14):
        R(d, x, 10, x, 15, G.shade(col, 0.7))
    G.px(d, 17, 2, (20, 16, 24))
    d.line((3, 6, 1, 12), fill=G.rgba((70, 46, 30)), width=1)
    R(d, 13, 1, 14, 5, (70, 46, 30))
    finish(img, "horse")


def muster():
    img, d = canvas(48, 30)
    R(d, 1, 4, 46, 28, (170, 150, 110))
    for x in range(1, 47, 4):
        G.px(d, x, 4, (120, 100, 70))
        G.px(d, x, 28, (120, 100, 70))
    # straw dummies and a weapon rack
    for x in (8, 20, 32):
        R(d, x, 8, x + 1, 22, (110, 80, 50))
        d.ellipse((x - 2, 6, x + 3, 11), fill=G.rgba((220, 200, 120)))
        R(d, x - 3, 13, x + 4, 14, (220, 200, 120))
    R(d, 40, 8, 41, 22, (90, 60, 40))
    for k in range(3):
        d.line((38 + k * 2, 8, 38 + k * 2, 22), fill=G.rgba((180, 184, 196)), width=1)
    finish(img, "muster")


def wagon():
    img, d = canvas(30, 20)
    R(d, 3, 6, 24, 13, (140, 100, 60))
    d.ellipse((2, 0, 25, 10), fill=G.rgba((230, 220, 190)))
    R(d, 3, 6, 24, 7, (120, 84, 50))
    for x in (6, 19):
        d.ellipse((x - 3, 11, x + 3, 17), fill=G.rgba((70, 50, 34)))
        G.px(d, x, 14, (200, 170, 100))
    R(d, 25, 10, 29, 10, (90, 60, 40))
    for k in range(3):
        R(d, 7 + k * 5, 8, 9 + k * 5, 11, (160, 120, 70))
    finish(img, "wagon")


def main():
    for fn in (farm, stables, workshop, waystation, horse, muster, wagon):
        fn()
    print("village army sprites: 7")


if __name__ == "__main__":
    main()
