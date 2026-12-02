#!/usr/bin/env python3
"""Pixel-art UI kit: 9-slice panels, buttons, tabs, chips, bars, ribbons and dividers.

Usage: python3 tools/gen_ui_art.py
Writes assets/gen/ui/*.png. Every image is drawn on a small pixel grid and scaled up with nearest-neighbour,
so borders stay crisp; scripts/ui/ui_kit.gd slices them with StyleBoxTexture (margins = MARGIN * SCALE).
"""
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "gen", "ui")
SCALE = 3


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


OUTLINE = hexc("120e18")
CLEAR = (0, 0, 0, 0)

# body, highlight, shade (lip), edge-light
BTN = {
    "normal": ("4a3d60", "6e5f8a", "2a2138", "5c4e76"),
    "hover": ("5a4b74", "8473a4", "30263f", "6e5f8a"),
    "disabled": ("2f2a38", "3d3748", "1f1b26", "36303f"),
    "primary": ("e0a33a", "ffd877", "93561c", "f0bd55"),
    "primary_hover": ("eeb54a", "fff0a0", "a2621f", "ffd26a"),
    "danger": ("b0413a", "e2705e", "621d22", "c95547"),
    "danger_hover": ("c44d44", "f08470", "6e2126", "d8604f"),
    "good": ("3f8a4c", "6fc06a", "1f4a2a", "54a55a"),
    "good_hover": ("4a9c57", "86d47c", "245430", "62b866"),
}


def save(img, name, scale=SCALE):
    img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    img.save(os.path.join(OUT, name + ".png"))


def rect(px, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[x, y] = c


def rounded_outline(px, w, h, c, inset=0):
    """1-px outline with cut corners (a pixel-art rounded rectangle)."""
    a, b = inset, inset
    for x in range(a + 1, w - a - 1):
        px[x, b] = c
        px[x, h - b - 1] = c
    for y in range(b + 1, h - b - 1):
        px[a, y] = c
        px[w - a - 1, y] = c


def button(name, body, hi, shade, edge, pressed=False):
    # 16x16 grid: outline, top highlight, body, 2-px lip at the bottom (none when pressed: it sinks instead)
    w, h = 16, 16
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    top = 2 if pressed else 0
    lip = 0 if pressed else 2
    body_c, hi_c, sh_c, ed_c = hexc(body), hexc(hi), hexc(shade), hexc(edge)
    if pressed:
        body_c = tuple(int(v * 0.85) for v in body_c[:3]) + (255,)
    rect(px, 1, top + 1, w - 2, h - 2, body_c)
    # lip
    if lip:
        rect(px, 1, h - 1 - lip, w - 2, h - 2, sh_c)
    # highlights
    rect(px, 2, top + 1, w - 3, top + 1, hi_c)
    rect(px, 1, top + 2, 1, h - 2 - lip, ed_c)
    rect(px, w - 2, top + 2, w - 2, h - 2 - lip, sh_c if not pressed else ed_c)
    # outline with cut corners
    for x in range(1, w - 1):
        px[x, top] = OUTLINE
        px[x, h - 1] = OUTLINE
    for y in range(top + 1, h - 1):
        px[0, y] = OUTLINE
        px[w - 1, y] = OUTLINE
    save(img, "btn_" + name)


def panel(name, body, hi, shade, trim, trim_hi, trim_dk, studs=True):
    w, h = 24, 24
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    body_c = hexc(body)
    rect(px, 1, 1, w - 2, h - 2, body_c)
    # brass trim ring, 1 px inside the outline
    for x in range(2, w - 2):
        px[x, 1] = hexc(trim_hi)
        px[x, h - 2] = hexc(trim_dk)
    for y in range(2, h - 2):
        px[1, y] = hexc(trim)
        px[w - 2, y] = hexc(trim_dk)
    px[1, 1] = hexc(trim_hi)
    px[w - 2, 1] = hexc(trim)
    px[1, h - 2] = hexc(trim)
    px[w - 2, h - 2] = hexc(trim_dk)
    # inner bevel
    for x in range(3, w - 3):
        px[x, 2] = hexc(hi)
        px[x, h - 3] = hexc(shade)
    for y in range(3, h - 3):
        px[2, y] = hexc(hi)
        px[w - 3, y] = hexc(shade)
    rounded_outline(px, w, h, OUTLINE)
    if studs:
        for (cx, cy) in ((3, 3), (w - 4, 3), (3, h - 4), (w - 4, h - 4)):
            px[cx, cy] = hexc(trim_hi)
            px[cx + 1 if cx < w // 2 else cx - 1, cy] = hexc(trim_dk)
    save(img, "panel_" + name)


def inset(name, body, edge_dk, edge_lt):
    w, h = 12, 12
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc(body))
    for x in range(1, w - 1):
        px[x, 1] = hexc(edge_dk)
        px[x, h - 2] = hexc(edge_lt)
    for y in range(1, h - 1):
        px[1, y] = hexc(edge_dk)
        px[w - 2, y] = hexc(edge_lt)
    rounded_outline(px, w, h, OUTLINE)
    save(img, "inset_" + name)


def tab(name, body, hi, top_trim):
    w, h = 12, 12
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 1, hexc(body))
    for x in range(2, w - 2):
        px[x, 1] = hexc(top_trim)
        px[x, 2] = hexc(hi)
    for x in range(1, w - 1):
        px[x, 0] = OUTLINE
    for y in range(1, h):
        px[0, y] = OUTLINE
        px[w - 1, y] = OUTLINE
    save(img, "tab_" + name)


def chip(name, body, edge):
    # a small pill for HUD values; 10x10 grid, scaled 3
    w, h = 10, 10
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc(body, 235))
    for x in range(2, w - 2):
        px[x, 1] = hexc(edge, 255)
    rounded_outline(px, w, h, OUTLINE)
    px[1, 1] = OUTLINE
    px[w - 2, 1] = OUTLINE
    px[1, h - 2] = OUTLINE
    px[w - 2, h - 2] = OUTLINE
    save(img, "chip_" + name)


def bar(name, body, hi, shade):
    w, h = 8, 6
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 0, 0, w - 1, h - 1, hexc(body))
    rect(px, 0, 0, w - 1, 0, hexc(hi))
    rect(px, 0, h - 1, w - 1, h - 1, hexc(shade))
    save(img, "bar_" + name)


def bar_bg():
    w, h = 8, 8
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc("1a1522"))
    rect(px, 1, 1, w - 2, 1, hexc("0d0a12"))
    rounded_outline(px, w, h, OUTLINE)
    save(img, "bar_bg")


def ribbon():
    # a title banner: 40x14 with notched tails, 9-slice in the middle
    w, h = 40, 14
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    red, red_hi, red_dk = hexc("9c3a34"), hexc("cf5d4a"), hexc("5e1f22")
    # tails
    for y in range(3, h):
        for x in range(0, 7):
            notch = abs(y - (h + 3) // 2) + x < 3 and x < 3
            if not notch:
                px[x, y] = red_dk
                px[w - 1 - x, y] = red_dk
    # body
    rect(px, 4, 0, w - 5, h - 4, red)
    rect(px, 4, 1, w - 5, 1, red_hi)
    rect(px, 4, h - 5, w - 5, h - 5, red_dk)
    # outline
    for x in range(4, w - 4):
        px[x, 0] = OUTLINE
        px[x, h - 4] = OUTLINE
    for y in range(0, h - 3):
        px[4, y] = OUTLINE
        px[w - 5, y] = OUTLINE
    for x in range(0, 7):
        px[x, h - 1] = OUTLINE if px[x, h - 1][3] else px[x, h - 1]
        px[w - 1 - x, h - 1] = OUTLINE if px[w - 1 - x, h - 1][3] else px[w - 1 - x, h - 1]
    save(img, "ribbon")


def divider():
    # a gold rule with a diamond on the left end; 9-slice: left 7, right 3 art pixels
    w, h = 24, 5
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    g, gl, gd = hexc("c8913a"), hexc("f2c860"), hexc("5e3a1a")
    for x in range(5, w - 2):
        px[x, 2] = g
        px[x, 3] = gd
    px[w - 2, 2] = gd
    c = 2
    for dy in range(-2, 3):
        for dx in range(-(2 - abs(dy)), 3 - abs(dy)):
            px[c + dx, 2 + dy] = gl if dy <= 0 else g
    px[c, 2] = hexc("fff3c4")
    px[c, 4] = gd
    save(img, "divider")


def grabber(name, body, hi):
    w, h = 6, 10
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc(body))
    rect(px, 1, 1, 1, h - 2, hexc(hi))
    rounded_outline(px, w, h, OUTLINE)
    save(img, "grab_" + name)


def scroll_bg():
    w, h = 6, 10
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc("15111b"))
    save(img, "scroll_bg")


def pip(name, body, hi, dk):
    # an 7x7 pip for wave progress
    w = 7
    img = Image.new("RGBA", (w, w), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, w - 2, hexc(body))
    rect(px, 2, 1, w - 3, 1, hexc(hi))
    rect(px, 2, w - 2, w - 3, w - 2, hexc(dk))
    rounded_outline(px, w, w, OUTLINE)
    save(img, "pip_" + name, 2)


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
    for n, c in BTN.items():
        button(n, *c)
    button("pressed", *BTN["normal"], pressed=True)
    button("primary_pressed", *BTN["primary"], pressed=True)
    button("danger_pressed", *BTN["danger"], pressed=True)
    button("good_pressed", *BTN["good"], pressed=True)
    panel("main", "261f33", "3a3049", "1a1524", "a8742e", "f2c860", "5e3a1a")
    panel("dark", "17131f", "282133", "0f0c15", "6e5a7e", "9c88ad", "3a2f45", studs=False)
    panel("parch", "e9d3a4", "fbe9c2", "c8a874", "8a5a2b", "b58040", "5a3a1a")
    inset("dark", "1b1623", "0d0a12", "3a3048")
    inset("light", "322941", "211a2c", "4c3f60")
    tab("off", "2a2236", "3a3049", "3a3049")
    tab("on", "3d3150", "5a4b74", "f2c860")
    chip("dark", "1a1522", "3a3049")
    chip("gold", "3a2a14", "c8913a")
    bar_bg()
    bar("gold", "e0a33a", "ffd877", "93561c")
    bar("red", "c4473c", "f07a62", "6e2126")
    bar("green", "4a9c57", "86d47c", "245430")
    bar("blue", "3f78c4", "7ab0f0", "1f3e6e")
    bar("violet", "7a5ab8", "a88ae0", "3e2a66")
    bar("white", "d8d8d8", "ffffff", "8a8a8a")
    ribbon()
    divider()
    grabber("normal", "5a4b74", "8473a4")
    grabber("hover", "e0a33a", "ffd877")
    scroll_bg()
    pip("on", "e0a33a", "ffd877", "93561c")
    pip("off", "2a2236", "3a3049", "15111b")
    pip("boss", "c4473c", "f07a62", "6e2126")
    pip("now", "f2f0e6", "ffffff", "a8a49a")


if __name__ == "__main__":
    main()
