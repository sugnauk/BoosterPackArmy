#!/usr/bin/env python3
"""Pixel-art field textures (grass, lane, plots, the camp palisade) and the menu backdrop tile.

Usage: python3 tools/gen_ui_art.py
Writes assets/gen/ui/*.png, drawn on a small pixel grid and scaled up with nearest-neighbour. The UI kits themselves
come from tools/gen_ui_dark.py (the base kit) and tools/gen_ui_skins.py (the War Table, Slim Tactical and Royal
Heraldry skins).
"""
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "gen", "ui")
SCALE = 3


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


CLEAR = (0, 0, 0, 0)


def save(img, name, scale=SCALE):
    img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    img.save(os.path.join(OUT, name + ".png"))


def _rng(seed):
    import random
    return random.Random(seed)


def field_textures():
    """Deckbuilder battlefield: grass ground, dirt lanes, board plots, a palisade. Art pixels x4 = one 56-px tile per 14 art px."""
    r = _rng(7)
    # grass: 28x28 art, tileable speckle and tufts
    w = 28
    img = Image.new("RGBA", (w, w), hexc("223322"))
    px = img.load()
    shades = [hexc("1f2f1f"), hexc("253825"), hexc("2a3f28"), hexc("1c2b1d")]
    for y in range(w):
        for x in range(w):
            if r.random() < 0.35:
                px[x, y] = shades[r.randrange(len(shades))]
    for _ in range(10):
        x, y = r.randrange(w), r.randrange(w)
        px[x, y] = hexc("3a5232")
        px[x, (y - 1) % w] = hexc("44603a")
    for _ in range(3):
        x, y = r.randrange(w), r.randrange(w)
        px[x, y] = hexc("5a5040")
    save(img, "field_grass", 4)
    # dirt lane: 14x14 art, darker worn edges at the sides
    w = 14
    img = Image.new("RGBA", (w, w), hexc("4a3a2a"))
    px = img.load()
    for y in range(w):
        for x in range(w):
            if r.random() < 0.3:
                px[x, y] = [hexc("443526"), hexc("52412f"), hexc("3f3123")][r.randrange(3)]
        px[0, y] = hexc("2e2419")
        px[w - 1, y] = hexc("2e2419")
        if r.random() < 0.5:
            px[1, y] = hexc("372b1e")
        if r.random() < 0.5:
            px[w - 2, y] = hexc("372b1e")
    for _ in range(3):
        x, y = r.randrange(2, w - 2), r.randrange(w)
        px[x, y] = hexc("7a6a55")
        if y + 1 < w:
            px[x, y + 1] = hexc("3a2e22")
    save(img, "field_lane", 4)
    # board plots: 14x14 art, see-through so the ground shows: a faint wash, a dashed chalk line and corner stakes;
    # two washes for a checker
    for name, wash in (("field_plot", 34), ("field_plot2", 20)):
        img = Image.new("RGBA", (w, w), CLEAR)
        px = img.load()
        for y in range(1, w - 1):
            for x in range(1, w - 1):
                px[x, y] = (255, 244, 214, wash)
        chalk = (244, 236, 210, 150)
        for k in range(1, w - 1):
            if k % 3 != 0:
                for (x, y) in ((k, 1), (k, w - 2), (1, k), (w - 2, k)):
                    px[x, y] = chalk
        for (cx, cy) in ((1, 1), (w - 3, 1), (1, w - 3), (w - 3, w - 3)):
            px[cx, cy] = hexc("c79a5e")
            px[cx + 1, cy] = hexc("8a5e36")
            px[cx, cy + 1] = hexc("6e4a2a")
            px[cx + 1, cy + 1] = hexc("4a301b")
        save(img, name, 4)
    # palisade: 14x8 art stakes, tiles horizontally
    img = Image.new("RGBA", (14, 8), CLEAR)
    px = img.load()
    for i, x0 in enumerate((0, 5, 10)):
        top = 0 if i % 2 == 0 else 1
        for y in range(top + 1, 8):
            for x in range(x0, x0 + 4):
                px[x, y] = hexc("6e4a2a") if x == x0 + 1 else (hexc("8a5e36") if x < x0 + 3 else hexc("4a301b"))
        px[x0 + 1, top] = hexc("a07040")
        px[x0 + 2, top] = hexc("a07040")
        for x in range(x0, x0 + 4):
            px[x, 5] = hexc("3a2412")
    save(img, "field_palisade", 4)


def backdrop():
    # a dark tiled pattern of small diamonds, for full-screen menus
    w = 16
    img = Image.new("RGBA", (w, w), hexc("120f19"))
    px = img.load()
    for (cx, cy) in ((4, 4), (12, 12)):
        for dy in range(-2, 3):
            for dx in range(-(2 - abs(dy)), 3 - abs(dy)):
                px[(cx + dx) % w, (cy + dy) % w] = hexc("17131f")
        px[cx, cy] = hexc("1d1827")
    save(img, "bg_tile", 3)


def main():
    os.makedirs(OUT, exist_ok=True)
    field_textures()
    backdrop()


if __name__ == "__main__":
    main()
