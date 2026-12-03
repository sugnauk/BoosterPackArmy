#!/usr/bin/env python3
"""The three skins UIKit switches between by screen region (scripts/ui/ui_kit.gd, UIKit.region / UIKit.use):

  plan       War Table: parchment, ink rules, brass corners, wax seals. Planning between waves (placement, the bench,
             the shop / War Camp, the unit inspector, camp overlays) and the Town's building and info panels.
  battle     Slim Tactical: thin dark glass, cyan lines, an amber call to action. The battle HUD and the Town's HUD bar,
             so the battlefield (or the town) stays as visible as possible.
  celebrate  Royal Heraldry: crimson and royal-blue cloth with gold leaf, for banners and headers only (pack opening,
             victory and wave-won banners, era advances); never for whole trays or panels.

Usage: python3 tools/gen_ui_skins.py   (then: godot --headless --import)
Writes assets/gen/ui/<skin>/*.png. Every piece is drawn on the SAME pixel grid as tools/gen_ui_dark.py (same image
sizes and slice margins), so UIKit swaps them with no layout change; a skin only draws the pieces its screens use and
UIKit falls back to the dark kit (assets/gen/ui/dark/) for the rest.
"""
import math
import os
import random
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CLEAR = (0, 0, 0, 0)
OUT = None


def H(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (c[3],)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(4))


KEEP = None  # the piece names the current skin writes (None: all)


def save(img, name, scale=3, sub=""):
    if KEEP is not None and name not in KEEP:
        return
    d = os.path.join(OUT, sub)
    os.makedirs(d, exist_ok=True)
    if scale != 1:
        img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    img.save(os.path.join(d, name + ".png"))


def new(w, h, c=CLEAR):
    img = Image.new("RGBA", (w, h), c)
    return img, img.load()


def rect(px, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            try:
                px[x, y] = c
            except IndexError:
                pass


def hline(px, x0, x1, y, c):
    rect(px, x0, y, x1, y, c)


def vline(px, x, y0, y1, c):
    rect(px, x, y0, x, y1, c)


def border(px, x0, y0, x1, y1, c, cut=0):
    hline(px, x0 + cut, x1 - cut, y0, c)
    hline(px, x0 + cut, x1 - cut, y1, c)
    vline(px, x0, y0 + cut, y1 - cut, c)
    vline(px, x1, y0 + cut, y1 - cut, c)
    for k in range(1, cut):
        for (x, y) in ((x0 + k, y0 + cut - k), (x1 - k, y0 + cut - k), (x0 + k, y1 - cut + k), (x1 - k, y1 - cut + k)):
            rect(px, x, y, x, y, c)


def cut_corners(px, w, h, n):
    for y in range(n):
        for x in range(n - y):
            for (a, b) in ((x, y), (w - 1 - x, y), (x, h - 1 - y), (w - 1 - x, h - 1 - y)):
                px[a, b] = CLEAR


def mottle(px, x0, y0, x1, y1, base, rng, amt=0.08, step=1):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[x, y] = shade(base, 1.0 - amt / 2 + amt * rng.random())


# =========================================================================== B: WAR TABLE
def war_table():
    INK = H("2a1c10")
    INK2 = H("5a4024")
    PARCH = H("dcc697")
    PARCH_HI = H("ecdcb2")
    PARCH_DK = H("b89c68")
    BRASS, BRASS_HI, BRASS_DK = H("b48a34"), H("f0d27a"), H("5c4214")
    WAX, WAX_HI, WAX_DK = H("8e2418"), H("c4483a"), H("4a0e08")
    rng = random.Random(5)

    def brass_corner(px, x, y, fx, fy):
        # an L-shaped brass fitting with a rivet (5x5 inside the corner cell)
        for i in range(5):
            px[x + fx * i, y] = BRASS if i < 4 else BRASS_DK
            px[x, y + fy * i] = BRASS if i < 4 else BRASS_DK
            px[x + fx * i, y + fy] = BRASS_DK if i > 0 else BRASS
            px[x + fx, y + fy * i] = BRASS_DK if i > 0 else BRASS
        px[x, y] = BRASS_HI
        px[x + fx * 2, y + fy * 2] = BRASS_HI
        px[x + fx * 3, y + fy * 2] = BRASS_DK

    def panel(name, body, corners=True, seed=1):
        r = random.Random(seed)
        img, px = new(24, 24)
        rect(px, 0, 0, 23, 23, body)
        mottle(px, 1, 1, 22, 22, body, r, 0.07)
        # aged edge: darker towards the rim
        for i in range(3):
            border(px, 1 + i, 1 + i, 22 - i, 22 - i, shade(body, 0.86 + 0.05 * i))
        border(px, 0, 0, 23, 23, INK)
        border(px, 3, 3, 20, 20, INK2)  # the inked double rule
        if corners:
            brass_corner(px, 0, 0, 1, 1)
            brass_corner(px, 23, 0, -1, 1)
            brass_corner(px, 0, 23, 1, -1)
            brass_corner(px, 23, 23, -1, -1)
        save(img, "panel_" + name)

    panel("main", PARCH)
    panel("dark", H("cdb281"), corners=False, seed=2)
    panel("parch", PARCH_HI, seed=3)

    def inset(name, body):
        img, px = new(12, 12)
        rect(px, 1, 1, 10, 10, body)
        hline(px, 1, 10, 1, shade(body, 0.8))
        vline(px, 1, 1, 10, shade(body, 0.85))
        hline(px, 1, 10, 10, shade(body, 1.08))
        border(px, 0, 0, 11, 11, INK2, 1)
        save(img, "inset_" + name)

    inset("dark", H("cbb07c"))
    inset("light", H("e4d2a6"))

    def button(name, body, edge, pressed=False):
        img, px = new(16, 16)
        top = 2 if pressed else 0
        rect(px, 1, top + 1, 14, 14, body)
        mottle(px, 2, top + 2, 13, 13, body, random.Random(len(name)), 0.06)
        hline(px, 2, 13, top + 1, shade(body, 1.12))
        if not pressed:
            hline(px, 1, 14, 13, shade(body, 0.7))
            hline(px, 1, 14, 14, shade(body, 0.55))
        border(px, 0, top, 15, 15, edge, 1)
        save(img, "btn_" + name)

    button("normal", H("e6d4a6"), INK)
    button("hover", H("f3e5bf"), INK)
    button("pressed", H("d4be8c"), INK, True)
    button("disabled", H("bfae88"), H("8a7652"))
    button("primary", BRASS, INK)
    button("primary_hover", H("caa044"), INK)
    button("primary_pressed", H("9c762a"), INK, True)
    button("danger", H("e2a48c"), H("6a140c"))
    button("danger_hover", H("eab49c"), H("6a140c"))
    button("danger_pressed", H("d0907a"), H("6a140c"), True)
    button("good", H("bcc898"), H("2a4214"))
    button("good_hover", H("cad6a6"), H("2a4214"))
    button("good_pressed", H("a8b484"), H("2a4214"), True)

    def tab(name, body, top):
        img, px = new(12, 12)
        rect(px, 1, 1, 10, 11, body)
        hline(px, 1, 10, 1, top)
        hline(px, 1, 10, 2, top)
        border(px, 0, 0, 11, 13, INK, 1)
        save(img, "tab_" + name)

    tab("off", H("c4a878"), H("a88c5c"))
    tab("on", PARCH_HI, H("8e2418"))

    def chip(name, body, edge):
        img, px = new(10, 10)
        rect(px, 1, 1, 8, 8, body)
        hline(px, 1, 8, 8, shade(body, 0.8))
        border(px, 0, 0, 9, 9, edge, 1)
        save(img, "chip_" + name)

    chip("dark", H("e6d4a6", 245), INK)
    chip("gold", BRASS_HI, INK)

    def bar(name, body):
        img, px = new(8, 6)
        rect(px, 0, 0, 7, 5, body)
        hline(px, 0, 7, 0, shade(body, 1.25))
        hline(px, 0, 7, 5, shade(body, 0.65))
        save(img, "bar_" + name)

    for n, c in (("gold", "b8862c"), ("red", "9e2a1c"), ("green", "4d7a2c"), ("blue", "2f5f92"), ("violet", "6a3e86"), ("white", "f0e4c4")):
        bar(n, H(c))
    img, px = new(8, 8)
    rect(px, 1, 1, 6, 6, H("b49a6a"))
    hline(px, 1, 6, 1, H("8e7650"))
    border(px, 0, 0, 7, 7, INK, 1)
    save(img, "bar_bg")

    def ribbon(name, body, hi, dk, trim):
        w, h = 40, 14
        img, px = new(w, h)
        for y in range(3, h):
            for x in range(0, 7):
                if not (abs(y - (h + 3) // 2) + x < 3 and x < 3):
                    px[x, y] = dk
                    px[w - 1 - x, y] = dk
        rect(px, 4, 0, w - 5, h - 4, body)
        hline(px, 4, w - 5, 1, trim)
        hline(px, 4, w - 5, 2, hi)
        hline(px, 4, w - 5, h - 5, trim)
        hline(px, 4, w - 5, 0, INK)
        hline(px, 4, w - 5, h - 4, INK)
        vline(px, 4, 0, h - 4, INK)
        vline(px, w - 5, 0, h - 4, INK)
        save(img, name)

    ribbon("ribbon", WAX, WAX_HI, WAX_DK, BRASS_HI)
    ribbon("banner", H("4a2e18"), H("6a4426"), H("2a180a"), BRASS)

    # divider: an inked rule with a compass diamond
    img, px = new(24, 5)
    hline(px, 5, 21, 2, INK)
    for dy in range(-2, 3):
        for dx in range(-(2 - abs(dy)), 3 - abs(dy)):
            px[2 + dx, 2 + dy] = WAX if dy <= 0 else WAX_DK
    px[2, 2] = BRASS_HI
    save(img, "divider")

    for n, b in (("normal", H("a88c5c")), ("hover", BRASS)):
        img, px = new(6, 10)
        rect(px, 1, 1, 4, 8, b)
        border(px, 0, 0, 5, 9, INK, 1)
        save(img, "grab_" + n)
    img, px = new(6, 10)
    rect(px, 1, 1, 4, 8, H("c4a878"))
    save(img, "scroll_bg")

    def pip(name, body, edge):
        img, px = new(7, 7)
        rect(px, 1, 1, 5, 5, body)
        px[2, 2] = shade(body, 1.3)
        border(px, 0, 0, 6, 6, edge, 1)
        save(img, "pip_" + name, 2)

    pip("on", BRASS, INK)
    pip("off", H("c4a878"), INK2)
    pip("boss", WAX, INK)
    pip("now", H("2f5f92"), INK)

    # the table: dark walnut grain
    img, px = new(16, 16, H("3a2616"))
    r = random.Random(2)
    for y in range(16):
        for x in range(16):
            v = 0.9 + 0.15 * math.sin((y + 0.3 * math.sin(x * 0.7)) * 1.4) + 0.05 * r.random()
            px[x, y] = shade(H("3a2616"), v)
    save(img, "bg_tile")

    # the CTA: an engraved brass plate with screws
    def plate(name, hot=0.0, pressed=False):
        img, px = new(24, 24)
        top = 2 if pressed else 0
        rect(px, 1, top + 1, 22, 22, BRASS_DK)
        for y in range(top + 2, 22):
            t = (y - top) / 22
            for x in range(2, 22):
                px[x, y] = shade(H("c89a3c"), (1.18 - 0.35 * t) * (1 + 0.12 * hot))
        hline(px, 2, 21, top + 2, BRASS_HI)
        border(px, 4, top + 4, 19, 19, BRASS_DK)  # engraved line
        border(px, 5, top + 5, 18, 18, shade(BRASS_HI, 0.95))
        for (cx, cy) in ((2, top + 2), (20, top + 2), (2, 20), (20, 20)):
            px[cx, cy] = BRASS_DK
            px[cx + 1, cy + 1] = BRASS_DK
            px[cx + 1, cy] = BRASS_HI
        if not pressed:
            hline(px, 1, 22, 22, shade(BRASS_DK, 0.7))
        border(px, 0, top, 23, 23, INK, 1)
        save(img, name)

    plate("plate_cta")
    plate("plate_cta_hover", 1.0)
    plate("plate_cta_pressed", pressed=True)

    def seal(name, body, hi, dk, pressed=False):
        img, px = new(16, 16)
        top = 1 if pressed else 0
        rect(px, 1, top + 1, 14, 14, body)
        for (x, y) in ((3, 15), (11, 15), (0, 6), (15, 10), (7, 15)):
            px[x, y] = dk
        hline(px, 2, 13, top + 2, hi)
        border(px, 3, top + 3, 12, 12, dk, 1)
        border(px, 0, top, 15, 15, H("2a0804"), 2)
        cut_corners(px, 16, 16, 2)
        save(img, name)

    seal("seal", WAX, WAX_HI, WAX_DK)
    seal("seal_hover", H("a42c1e"), H("d85848"), WAX_DK)
    seal("seal_pressed", H("7a1c12"), WAX, WAX_DK, True)

    def std(name, body, trim):
        img, px = new(12, 16)
        rect(px, 1, 1, 10, 14, body)
        rect(px, 0, 0, 11, 1, trim)
        for k in range(3):
            for x in range(6 - (2 - k), 6 + (2 - k)):
                px[x, 14 - k] = CLEAR
        vline(px, 0, 2, 14, INK)
        vline(px, 11, 2, 14, INK)
        for x in range(1, 11):
            if px[x, 14][3]:
                px[x, 15] = INK
        save(img, name)

    std("std_off", H("d4bc8a"), BRASS_DK)
    std("std_on", WAX, BRASS_HI)

    vignette((40, 24, 10), 0.75)
    grain((90, 60, 30), 0.10)
    mote((255, 236, 200))
    smoke()
    img, px = new(14, 14)
    for i in range(14):
        px[i, 0] = BRASS_HI
        px[0, i] = BRASS_HI
        px[i, 1] = BRASS
        px[1, i] = BRASS
        px[i, 2] = BRASS_DK
        px[2, i] = BRASS_DK
    px[4, 4] = BRASS_HI
    px[5, 5] = BRASS_DK
    save(img, "frame_corner")


# =========================================================================== C: ROYAL HERALDRY
def heraldry():
    GOLD, GOLD_HI, GOLD_DK = H("e8b830"), H("fff09a"), H("8a5c10")
    CRIM, CRIM_HI, CRIM_DK = H("7a1426"), H("a82238"), H("3e0812")
    ROY, ROY_HI, ROY_DK = H("1e3a8a"), H("3a5cc0"), H("0c1a48")
    NAVY = H("142456")
    OUT = H("14060c")
    STITCH = H("f4d27a")

    def cloth(px, x0, y0, x1, y1, base):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px[x, y] = shade(base, 1.04 if (x + y) % 2 == 0 else 0.96)

    def panel(name, base, seed):
        img, px = new(24, 24)
        cloth(px, 1, 1, 22, 22, base)
        # gold-leaf rim, two px, lit top-left
        border(px, 1, 1, 22, 22, GOLD_HI, 1)
        border(px, 2, 2, 21, 21, GOLD)
        hline(px, 2, 21, 21, GOLD_DK)
        vline(px, 21, 2, 21, GOLD_DK)
        border(px, 3, 3, 20, 20, shade(base, 0.6))
        # the stitched seam: a dashed gold thread just inside the rim
        for i in range(4, 20):
            if i % 2 == 0:
                px[i, 4] = STITCH
                px[i, 19] = STITCH
                px[4, i] = STITCH
                px[19, i] = STITCH
        border(px, 0, 0, 23, 23, OUT, 2)
        cut_corners(px, 24, 24, 1)
        # gold corner bosses
        for (cx, cy) in ((2, 2), (20, 2), (2, 20), (20, 20)):
            rect(px, cx, cy, cx + 1, cy + 1, GOLD_HI)
            px[cx + 1, cy + 1] = GOLD_DK
        save(img, "panel_" + name)

    panel("main", CRIM, 1)
    panel("dark", NAVY, 2)
    panel("parch", H("f3e6c4"), 3)

    def inset(name, base):
        img, px = new(12, 12)
        cloth(px, 1, 1, 10, 10, base)
        hline(px, 1, 10, 1, shade(base, 0.6))
        border(px, 0, 0, 11, 11, GOLD_DK, 1)
        save(img, "inset_" + name)

    inset("dark", H("0e1a44"))
    inset("light", H("22367a"))

    def button(name, body, hi, dk, rim, pressed=False):
        img, px = new(16, 16)
        top = 2 if pressed else 0
        rect(px, 1, top + 1, 14, 14, body)
        hline(px, 2, 13, top + 2, hi)
        if not pressed:
            hline(px, 1, 14, 13, dk)
            hline(px, 1, 14, 14, shade(dk, 0.7))
        border(px, 1, top + 1, 14, 14 if pressed else 12, rim)
        border(px, 0, top, 15, 15, OUT, 2)
        save(img, "btn_" + name)

    button("normal", ROY, ROY_HI, ROY_DK, GOLD)
    button("hover", H("2a4aa8"), H("5a7ad8"), ROY_DK, GOLD_HI)
    button("pressed", ROY_DK, ROY, ROY_DK, GOLD, True)
    button("disabled", H("3a3a4a"), H("4a4a5a"), H("22222c"), H("5a5a66"))
    button("primary", GOLD, GOLD_HI, GOLD_DK, H("fff6c8"))
    button("primary_hover", H("f4c83c"), H("fffac0"), GOLD_DK, H("ffffff"))
    button("primary_pressed", H("c8981c"), GOLD, GOLD_DK, GOLD_HI, True)
    button("danger", CRIM, CRIM_HI, CRIM_DK, GOLD)
    button("danger_hover", H("901a30"), H("c03048"), CRIM_DK, GOLD_HI)
    button("danger_pressed", CRIM_DK, CRIM, CRIM_DK, GOLD, True)
    button("good", H("1e6a34"), H("3a9a50"), H("0c3a18"), GOLD)
    button("good_hover", H("247a3c"), H("4aaa60"), H("0c3a18"), GOLD_HI)
    button("good_pressed", H("0c3a18"), H("1e6a34"), H("0c3a18"), GOLD, True)

    def tab(name, body, top):
        img, px = new(12, 12)
        cloth(px, 1, 1, 10, 11, body)
        hline(px, 1, 10, 1, top)
        hline(px, 1, 10, 2, shade(top, 0.7))
        border(px, 0, 0, 11, 13, OUT, 1)
        save(img, "tab_" + name)

    tab("off", NAVY, H("3a4a7a"))
    tab("on", CRIM, GOLD)

    def chip(name, body, edge):
        img, px = new(10, 10)
        rect(px, 1, 1, 8, 8, body)
        border(px, 1, 1, 8, 8, edge)
        border(px, 0, 0, 9, 9, OUT, 2)
        save(img, "chip_" + name)

    chip("dark", H("142456", 235), GOLD)
    chip("gold", CRIM, GOLD_HI)

    def bar(name, body):
        img, px = new(8, 6)
        rect(px, 0, 0, 7, 5, body)
        hline(px, 0, 7, 0, shade(body, 1.35))
        hline(px, 0, 7, 1, shade(body, 1.15))
        hline(px, 0, 7, 5, shade(body, 0.6))
        save(img, "bar_" + name)

    for n, c in (("gold", "f0c030"), ("red", "d02a3a"), ("green", "3aae50"), ("blue", "3a74e0"), ("violet", "8a4ad0"), ("white", "fff4d8")):
        bar(n, H(c))
    img, px = new(8, 8)
    rect(px, 1, 1, 6, 6, H("0c1430"))
    border(px, 0, 0, 7, 7, GOLD_DK, 1)
    save(img, "bar_bg")

    def ribbon(name, body, hi, dk, trim):
        w, h = 40, 14
        img, px = new(w, h)
        for y in range(3, h):
            for x in range(0, 7):
                if not (abs(y - (h + 3) // 2) + x < 3 and x < 3):
                    px[x, y] = dk
                    px[w - 1 - x, y] = dk
        cloth(px, 4, 0, w - 5, h - 4, body)
        hline(px, 4, w - 5, 1, trim)
        hline(px, 4, w - 5, 2, shade(trim, 0.7))
        hline(px, 4, w - 5, h - 5, trim)
        for x in range(6, w - 6, 2):
            px[x, 2] = STITCH
        hline(px, 4, w - 5, 0, OUT)
        hline(px, 4, w - 5, h - 4, OUT)
        vline(px, 4, 0, h - 4, OUT)
        vline(px, w - 5, 0, h - 4, OUT)
        save(img, name)

    ribbon("ribbon", CRIM, CRIM_HI, CRIM_DK, GOLD)
    ribbon("banner", ROY, ROY_HI, ROY_DK, GOLD)

    img, px = new(24, 5)
    hline(px, 5, 21, 1, GOLD_HI)
    hline(px, 5, 21, 2, GOLD)
    hline(px, 5, 21, 3, GOLD_DK)
    # a tiny shield
    rect(px, 0, 0, 4, 3, CRIM)
    px[0, 3] = CLEAR
    px[4, 3] = CLEAR
    px[2, 4] = CRIM_DK
    vline(px, 2, 0, 3, GOLD_HI)
    save(img, "divider")

    for n, b in (("normal", ROY_HI), ("hover", GOLD)):
        img, px = new(6, 10)
        rect(px, 1, 1, 4, 8, b)
        border(px, 0, 0, 5, 9, OUT, 1)
        save(img, "grab_" + n)
    img, px = new(6, 10)
    rect(px, 1, 1, 4, 8, H("0c1430"))
    save(img, "scroll_bg")

    def pip(name, body, edge):
        # shield-shaped pips
        img, px = new(7, 7)
        rect(px, 1, 0, 5, 4, body)
        rect(px, 2, 5, 4, 5, body)
        px[3, 6] = body
        px[2, 1] = shade(body, 1.4)
        for (x, y) in ((0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (6, 0), (6, 1), (6, 2), (6, 3), (6, 4), (1, 5), (5, 5), (2, 6), (4, 6)):
            px[x, y] = edge
        save(img, "pip_" + name, 2)

    pip("on", GOLD, OUT)
    pip("off", NAVY, GOLD_DK)
    pip("boss", CRIM_HI, OUT)
    pip("now", H("ffffff"), GOLD_DK)

    # damask: navy with a faint fleur lattice
    img, px = new(16, 16, H("101a3e"))
    for (cx, cy) in ((4, 4), (12, 12)):
        for (dx, dy) in ((0, -2), (0, -1), (0, 0), (-1, 0), (1, 0), (0, 1), (-2, -1), (2, -1)):
            px[(cx + dx) % 16, (cy + dy) % 16] = H("1a2858")
    save(img, "bg_tile")

    def plate(name, hot=0.0, pressed=False):
        img, px = new(24, 24)
        top = 2 if pressed else 0
        rect(px, 1, top + 1, 22, 22, CRIM)
        for y in range(top + 4, 20):
            t = (y - top - 4) / 16
            for x in range(4, 20):
                px[x, y] = shade(H("f0c030"), (1.15 - 0.3 * t) * (1 + 0.1 * hot))
        hline(px, 4, 19, top + 4, GOLD_HI)
        hline(px, 4, 19, 19, GOLD_DK)
        for i in range(2, 22, 2):
            px[i, top + 2] = STITCH
            px[i, 21] = STITCH
        for i in range(top + 3, 21, 2):
            px[2, i] = STITCH
            px[21, i] = STITCH
        border(px, 3, top + 3, 20, 20, OUT)
        border(px, 0, top, 23, 23, OUT, 2)
        save(img, name)

    plate("plate_cta")
    plate("plate_cta_hover", 1.0)
    plate("plate_cta_pressed", pressed=True)

    def seal(name, body, hi, pressed=False):
        img, px = new(16, 16)
        top = 1 if pressed else 0
        rect(px, 1, top + 1, 14, 14, body)
        border(px, 2, top + 2, 13, 13, GOLD)
        hline(px, 3, 12, top + 3, hi)
        border(px, 0, top, 15, 15, OUT, 3)
        cut_corners(px, 16, 16, 2)
        save(img, name)

    seal("seal", CRIM, CRIM_HI)
    seal("seal_hover", H("901a30"), H("c03048"))
    seal("seal_pressed", CRIM_DK, CRIM, True)

    def std(name, body, trim):
        img, px = new(12, 16)
        cloth(px, 1, 1, 10, 14, body)
        rect(px, 0, 0, 11, 1, trim)
        for y in range(3, 13, 2):
            px[2, y] = STITCH
            px[9, y] = STITCH
        for k in range(3):
            for x in range(6 - (2 - k), 6 + (2 - k)):
                px[x, 14 - k] = CLEAR
        vline(px, 0, 2, 14, OUT)
        vline(px, 11, 2, 14, OUT)
        for x in range(1, 11):
            if px[x, 14][3]:
                px[x, 15] = OUT
        save(img, name)

    std("std_off", NAVY, GOLD_DK)
    std("std_on", CRIM, GOLD_HI)

    vignette((8, 6, 30), 0.85)
    grain((255, 240, 200), 0.0)
    mote((255, 240, 170), sparkle=True)
    smoke()
    img, px = new(14, 14)
    for i in range(14):
        px[i, 0] = GOLD_HI
        px[0, i] = GOLD_HI
        px[i, 1] = GOLD
        px[1, i] = GOLD
        px[i, 2] = GOLD_DK
        px[2, i] = GOLD_DK
    rect(px, 3, 3, 6, 6, CRIM)
    px[4, 4] = GOLD_HI
    save(img, "frame_corner")


# =========================================================================== D: SLIM TACTICAL
def tactical():
    GL = (12, 18, 26, 200)
    GL2 = (8, 12, 18, 220)
    EDGE = (70, 92, 112, 255)
    CY = H("3ad1e6")
    CY_DK = H("1c7f8e")
    AMB, AMB_HI, AMB_DK = H("ffc83d"), H("ffe08a"), H("b07c10")

    def panel(name, body, edge, accent):
        img, px = new(24, 24)
        rect(px, 1, 1, 22, 22, body)
        border(px, 0, 0, 23, 23, edge, 1)
        if accent:
            hline(px, 1, 22, 0, accent)
            hline(px, 1, 22, 1, (accent[0], accent[1], accent[2], 80))
            # corner ticks
            for (x, y, dx) in ((0, 0, 1), (23, 0, -1)):
                for i in range(4):
                    px[x + dx * i, 0] = accent
                vline(px, x, 0, 3, accent)
        save(img, "panel_" + name)

    panel("main", GL, EDGE, CY)
    panel("dark", GL2, (50, 64, 80, 255), None)
    panel("parch", (210, 224, 232, 235), (255, 255, 255, 255), None)

    def inset(name, body, edge):
        img, px = new(12, 12)
        rect(px, 1, 1, 10, 10, body)
        border(px, 0, 0, 11, 11, edge)
        save(img, "inset_" + name)

    inset("dark", (0, 0, 0, 90), (255, 255, 255, 28))
    inset("light", (255, 255, 255, 22), (255, 255, 255, 50))

    def button(name, body, edge, pressed=False, under=None):
        img, px = new(16, 16)
        top = 1 if pressed else 0
        rect(px, 1, top + 1, 14, 14, body)
        border(px, 0, top, 15, 15, edge, 1)
        if under:
            hline(px, 1, 14, 15, under)
            hline(px, 1, 14, 14, under)
        save(img, "btn_" + name)

    button("normal", (24, 34, 46, 225), (88, 110, 132, 255))
    button("hover", (34, 50, 66, 235), CY)
    button("pressed", (14, 22, 30, 235), CY, True)
    button("disabled", (20, 24, 30, 180), (50, 56, 64, 255))
    button("primary", AMB, AMB_HI, under=AMB_DK)
    button("primary_hover", AMB_HI, H("fff2c8"), under=AMB_DK)
    button("primary_pressed", H("e8b030"), AMB_DK, True)
    button("danger", H("c83a40"), H("ff7a7a"), under=H("7a1a1e"))
    button("danger_hover", H("dc4a50"), H("ff9a9a"), under=H("7a1a1e"))
    button("danger_pressed", H("a82a30"), H("ff7a7a"), True)
    button("good", H("1f9a5a"), H("6af0a0"), under=H("0c5030"))
    button("good_hover", H("26ae66"), H("8af8b8"), under=H("0c5030"))
    button("good_pressed", H("168048"), H("6af0a0"), True)

    def tab(name, body, line):
        img, px = new(12, 12)
        rect(px, 0, 0, 11, 11, body)
        if line:
            hline(px, 0, 11, 11, line)
            hline(px, 0, 11, 10, line)
        save(img, "tab_" + name)

    tab("off", (16, 22, 30, 150), None)
    tab("on", (30, 44, 58, 220), CY)

    def chip(name, body, edge):
        img, px = new(10, 10)
        rect(px, 1, 1, 8, 8, body)
        border(px, 0, 0, 9, 9, edge, 1)
        vline(px, 0, 2, 7, edge)
        save(img, "chip_" + name)

    chip("dark", (10, 16, 24, 205), (255, 255, 255, 40))
    chip("gold", (40, 32, 10, 220), AMB)

    def bar(name, body):
        img, px = new(8, 6)
        rect(px, 0, 0, 7, 5, body)
        hline(px, 0, 7, 0, shade(body, 1.2))
        save(img, "bar_" + name)

    for n, c in (("gold", "ffc83d"), ("red", "ff5050"), ("green", "4ade80"), ("blue", "4aa8ff"), ("violet", "a87aff"), ("white", "e8f0f4")):
        bar(n, H(c))
    img, px = new(8, 8)
    rect(px, 1, 1, 6, 6, (0, 0, 0, 150))
    border(px, 0, 0, 7, 7, (255, 255, 255, 40))
    save(img, "bar_bg")

    def ribbon(name, body, accent):
        w, h = 40, 14
        img, px = new(w, h)
        rect(px, 4, 1, w - 5, h - 5, body)
        hline(px, 4, w - 5, 1, accent)
        vline(px, 4, 1, h - 5, accent)
        vline(px, 5, 1, h - 5, accent)
        vline(px, w - 5, 1, h - 5, accent)
        vline(px, w - 6, 1, h - 5, accent)
        save(img, name)

    ribbon("ribbon", (10, 16, 24, 215), CY)
    ribbon("banner", (10, 16, 24, 215), AMB)

    img, px = new(24, 5)
    hline(px, 5, 21, 2, (58, 209, 230, 160))
    rect(px, 1, 1, 3, 3, CY)
    save(img, "divider")

    for n, b in (("normal", (120, 140, 160, 200)), ("hover", CY)):
        img, px = new(6, 10)
        rect(px, 2, 1, 3, 8, b)
        save(img, "grab_" + n)
    img, px = new(6, 10)
    rect(px, 2, 0, 3, 9, (255, 255, 255, 20))
    save(img, "scroll_bg")

    def pip(name, body):
        img, px = new(7, 7)
        rect(px, 1, 2, 5, 4, body)
        save(img, "pip_" + name, 2)

    pip("on", CY)
    pip("off", (255, 255, 255, 50))
    pip("boss", H("ff5050"))
    pip("now", H("ffffff"))

    img, px = new(16, 16, H("0b1016"))
    hline(px, 0, 15, 0, H("101820"))
    vline(px, 0, 0, 15, H("101820"))
    save(img, "bg_tile")

    def plate(name, hot=0.0, pressed=False):
        img, px = new(24, 24)
        top = 1 if pressed else 0
        rect(px, 0, top, 23, 23, shade(AMB, 1 + 0.08 * hot))
        hline(px, 0, 23, top, AMB_HI)
        if not pressed:
            hline(px, 0, 23, 22, AMB_DK)
            hline(px, 0, 23, 23, AMB_DK)
        # bracket marks
        for (x, y, dx, dy) in ((2, top + 2, 1, 1), (21, top + 2, -1, 1), (2, 20, 1, -1), (21, 20, -1, -1)):
            for i in range(3):
                px[x + dx * i, y] = H("5a3e08")
                px[x, y + dy * i] = H("5a3e08")
        save(img, name)

    plate("plate_cta")
    plate("plate_cta_hover", 1.0)
    plate("plate_cta_pressed", pressed=True)

    def seal(name, body, edge, pressed=False):
        img, px = new(16, 16)
        top = 1 if pressed else 0
        rect(px, 0, top, 15, 15, body)
        border(px, 0, top, 15, 15, edge)
        save(img, name)

    seal("seal", H("2a6fb0"), H("57b0ff"))
    seal("seal_hover", H("3480c4"), H("8ac8ff"))
    seal("seal_pressed", H("1e5a94"), H("57b0ff"), True)

    def std(name, body, line):
        img, px = new(12, 16)
        rect(px, 0, 0, 11, 15, body)
        if line:
            rect(px, 0, 0, 11, 1, line)
        save(img, name)

    std("std_off", (16, 22, 30, 160), None)
    std("std_on", (30, 44, 58, 230), CY)

    vignette((2, 4, 8), 0.55)
    grain((255, 255, 255), 0.0)
    mote((180, 240, 255))
    smoke()
    img, px = new(14, 14)
    for i in range(6):
        px[i, 0] = CY
        px[0, i] = CY
    save(img, "frame_corner")


# --------------------------------------------------------------------------- shared atmosphere pieces
def vignette(col, strength):
    w, h = 128, 72
    img, px = new(w, h)
    for y in range(h):
        for x in range(w):
            dx = (x + 0.5) / w * 2 - 1
            dy = (y + 0.5) / h * 2 - 1
            d = math.sqrt(dx * dx * 0.85 + dy * dy * 1.1)
            a = max(0.0, min(1.0, (d - 0.55) / 0.75))
            px[x, y] = col + (int(255 * a ** 1.6 * strength),)
    save(img, "vignette", 1)


def grain(col, amt):
    rng = random.Random(3)
    img, px = new(64, 64)
    if amt > 0:
        for y in range(64):
            for x in range(64):
                if rng.random() < amt:
                    px[x, y] = col + (14 + int(rng.random() * 14),)
    save(img, "grain", 2)


def mote(col, sparkle=False):
    img, px = new(3, 3)
    for (x, y) in ((1, 0), (0, 1), (2, 1), (1, 2)):
        px[x, y] = col + ((200 if sparkle else 120),)
    px[1, 1] = (255, 255, 255, 255)
    save(img, "ember", 2)


def smoke():
    rng = random.Random(11)
    w = 24
    img, px = new(w, w)
    for y in range(w):
        for x in range(w):
            d = math.hypot(x - w / 2 + 0.5, (y - w / 2 + 0.5) * 1.3) / (w / 2)
            a = max(0.0, 1.0 - d) ** 1.5 * (0.75 + 0.5 * rng.random())
            a = round(a * 4) / 4
            if a > 0:
                px[x, y] = (230, 220, 200, int(min(1.0, a) * 110))
    save(img, "smoke")


BUTTONS = ["btn_" + n for n in ("normal", "hover", "pressed", "disabled", "primary", "primary_hover", "primary_pressed",
                                  "danger", "danger_hover", "danger_pressed", "good", "good_hover", "good_pressed")]
BARS = ["bar_" + n for n in ("gold", "red", "green", "blue", "violet", "white", "bg")]
SEALS = ["seal", "seal_hover", "seal_pressed"]
SKINS = {
    # planning: the whole kit but the menu atmosphere (overlays there use a parchment wash, not smoke and embers)
    "plan": (war_table, BUTTONS + BARS + SEALS + [
        "panel_main", "panel_dark", "panel_parch", "inset_dark", "inset_light", "tab_on", "tab_off", "chip_dark",
        "chip_gold", "ribbon", "banner", "divider", "grab_normal", "grab_hover", "scroll_bg", "pip_on", "pip_off",
        "pip_boss", "pip_now", "plate_cta", "plate_cta_hover", "plate_cta_pressed", "std_on", "std_off"]),
    # the battle HUD and the Town's HUD bar: glass plates, chips, bars and buttons
    "battle": (tactical, BUTTONS + BARS + SEALS + [
        "panel_main", "panel_dark", "inset_dark", "inset_light", "tab_on", "tab_off", "chip_dark", "chip_gold",
        "banner", "ribbon", "divider", "plate_cta", "plate_cta_hover", "plate_cta_pressed"]),
    # celebrations: cloth banners and headers, gold sparkle
    "celebrate": (heraldry, ["ribbon", "banner", "divider", "ember", "chip_gold"]),
}


def main():
    global OUT, KEEP
    for key, (fn, keep) in SKINS.items():
        OUT = os.path.join(ROOT, "assets", "gen", "ui", key)
        os.makedirs(OUT, exist_ok=True)
        for f in os.listdir(OUT):
            if f.endswith(".png") and f[:-4] not in keep:
                os.remove(os.path.join(OUT, f))
                if os.path.exists(os.path.join(OUT, f + ".import")):
                    os.remove(os.path.join(OUT, f + ".import"))
        KEEP = set(keep)
        fn()
        print(key, len([f for f in os.listdir(OUT) if f.endswith(".png")]), "pieces")


if __name__ == "__main__":
    main()
