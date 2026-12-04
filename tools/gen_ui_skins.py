#!/usr/bin/env python3
"""The UI kit UIKit draws every region with (scripts/ui/ui_kit.gd, UIKit.region / UIKit.use): Slate & Parchment.

  slate       the whole kit: cool slate glass panels with a faint map grid, thin slate rules with a parchment-cream
              top rule and dispatch-tab notch, parchment folder tabs, a soft gold call to action, red-pencil dividers.
              Planning, the battle HUD, the Town, the title and every overlay.
  slate_gold  the celebration pieces in brighter gold (ribbon, banner, divider, ember, chip_gold): the celebrate
              region's headers and banners; everything else in that region falls back to slate.

Usage: python3 tools/gen_ui_skins.py   (then: godot --headless --import)
Writes assets/gen/ui/<kit>/*.png. Every piece is drawn on the SAME pixel grid as tools/gen_ui_dark.py (same image
sizes and slice margins), so UIKit swaps them with no layout change; a piece a kit does not draw falls back (slate_gold
to slate, then to the dark kit in assets/gen/ui/dark/). The kits of earlier looks (plan, battle, celebrate) are removed.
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



# =========================================================================== SLATE & PARCHMENT
# cool slate glass, thin rules, a faint map grid in the panels, parchment-cream dispatch tabs, a soft gold button
GLASS = (22, 28, 34, 220)
GLASS2 = (15, 19, 24, 230)
EDGE = (84, 98, 112, 255)
PARCH, PARCH_DK, PARCH_HI = H("e6d6b0"), H("7a6c50"), H("f6ecd4")
GOLD, GOLD_HI, GOLD_DK, GOLD_MARK = H("d8b860"), H("f0d890"), H("7a6224"), H("3a2c08")
PENCIL = H("c8463a")
BTN, BTN_HOV = (32, 40, 48, 230), (44, 54, 64, 238)


def slate(gold=False):
    """The whole kit (gold=False), or the celebration pieces in brighter gold (gold=True: ribbon, banner, divider,
    ember, chip_gold)."""
    acc = H("f0c860") if gold else PARCH
    acc_dk = H("8a6a20") if gold else PARCH_DK
    cta, cta_hi, cta_dk = (H("f0cc6a"), H("fff0b0"), H("8a6a20")) if gold else (GOLD, GOLD_HI, GOLD_DK)

    def grid_px(body):
        return mix(body, PARCH[:3] + (255,), 0.07)[:3] + (body[3],)

    def panel(name, body, edge, accent):
        img, px = new(24, 24)
        rect(px, 1, 1, 22, 22, body)
        # the map grid: one faint line through the first centre column and row (the centre tiles, so it repeats)
        for i in range(1, 23):
            px[i, 5] = grid_px(body)
            px[5, i] = grid_px(body)
        border(px, 0, 0, 23, 23, edge, 1)
        if accent:
            hline(px, 1, 22, 0, accent)
            hline(px, 1, 22, 1, accent[:3] + (70,))
            for x in (0, 23):
                vline(px, x, 0, 3, accent)
            rect(px, 2, 0, 4, 1, PARCH)  # a dispatch-tab notch on the top rule
        save(img, "panel_" + name)

    panel("main", GLASS, EDGE, acc)
    panel("dark", GLASS2, shade(EDGE, 0.75), None)
    panel("parch", GLASS, EDGE, PARCH_HI)

    def inset(name, body, edge):
        img, px = new(12, 12)
        rect(px, 1, 1, 10, 10, body)
        border(px, 0, 0, 11, 11, edge)
        save(img, "inset_" + name)

    inset("dark", (0, 0, 0, 100), (255, 255, 255, 26))
    inset("light", (255, 255, 255, 18), acc[:3] + (90,))

    def button(name, body, edge, pressed=False, under=None):
        img, px = new(16, 16)
        top = 1 if pressed else 0
        rect(px, 1, top + 1, 14, 14, body)
        border(px, 0, top, 15, 15, edge, 1)
        if under:
            hline(px, 1, 14, 15, under)
            hline(px, 1, 14, 14, under)
        save(img, "btn_" + name)

    button("normal", BTN, shade(EDGE, 1.25))
    button("hover", BTN_HOV, acc)
    button("pressed", shade(BTN, 0.7), acc, True)
    button("disabled", (22, 24, 26, 180), (54, 58, 62, 255))
    button("primary", cta, cta_hi, under=cta_dk)
    button("primary_hover", cta_hi, shade(cta_hi, 1.15), under=cta_dk)
    button("primary_pressed", shade(cta, 0.9), cta_dk, True)
    button("danger", H("9a2a24"), H("d8604e"), under=H("4a0e0a"))
    button("danger_hover", H("b0342c"), H("ea7a66"), under=H("4a0e0a"))
    button("danger_pressed", H("80201a"), H("d8604e"), True)
    button("good", H("3e6a3a"), H("86c070"), under=H("1c3218"))
    button("good_hover", H("4a7c44"), H("9cd286"), under=H("1c3218"))
    button("good_pressed", H("325a2e"), H("86c070"), True)

    def tab(name, body, line):
        img, px = new(12, 12)
        rect(px, 0, 0, 11, 11, body)
        if line:  # a dispatch tab: a parchment folder edge with a clipped corner
            rect(px, 0, 0, 11, 11, mix(body, PARCH, 0.18))
            for (x, y) in ((11, 0), (10, 0), (11, 1)):
                px[x, y] = CLEAR
            hline(px, 0, 9, 0, PARCH)
            vline(px, 0, 0, 11, PARCH)
            hline(px, 0, 11, 11, line)
            hline(px, 0, 11, 10, line)
        save(img, "tab_" + name)

    tab("off", (GLASS[0], GLASS[1], GLASS[2], 150), None)
    tab("on", BTN_HOV, acc)

    def chip(name, body, edge):
        img, px = new(10, 10)
        rect(px, 1, 1, 8, 8, body)
        border(px, 0, 0, 9, 9, edge, 1)
        vline(px, 0, 2, 7, edge)
        save(img, "chip_" + name)

    chip("dark", (GLASS2[0], GLASS2[1], GLASS2[2], 210), (255, 255, 255, 40))
    chip("gold", shade(cta_dk, 0.45)[:3] + (225,), cta)

    def bar(name, body):
        img, px = new(8, 6)
        rect(px, 0, 0, 7, 5, body)
        hline(px, 0, 7, 0, shade(body, 1.2))
        hline(px, 0, 7, 5, shade(body, 0.75))
        save(img, "bar_" + name)

    for nm, c in (("gold", "d8b860"), ("red", "ec5c4c"), ("green", "98cc78"), ("blue", "80b6ea"), ("violet", "a088d8"),
                  ("white", "e4e6e2")):
        bar(nm, H(c))
    img, px = new(8, 8)
    rect(px, 1, 1, 6, 6, (0, 0, 0, 155))
    border(px, 0, 0, 7, 7, (255, 255, 255, 36))
    save(img, "bar_bg")

    def ribbon(name, body, accent):
        w, h = 40, 14
        img, px = new(w, h)
        rect(px, 4, 1, w - 5, h - 5, body)
        hline(px, 4, w - 5, 1, accent)
        hline(px, 4, w - 5, h - 5, shade(accent, 0.55))
        for x in (4, 5, w - 5, w - 6):
            vline(px, x, 1, h - 5, accent)
        rect(px, 4, 0, 10, 1, PARCH if not gold else accent)
        save(img, name)

    ribbon("ribbon", (GLASS2[0], GLASS2[1], GLASS2[2], 225), acc)
    ribbon("banner", (GLASS2[0], GLASS2[1], GLASS2[2], 225), cta)

    img, px = new(24, 5)
    if gold:
        hline(px, 5, 21, 2, acc[:3] + (190,))
    else:
        for x in range(5, 22, 3):  # a red-pencil dash
            hline(px, x, x + 1, 2, PENCIL[:3] + (200,))
    rect(px, 1, 1, 3, 3, acc)
    save(img, "divider")

    for nm, b in (("normal", (150, 160, 170, 200)), ("hover", acc)):
        img, px = new(6, 10)
        rect(px, 2, 1, 3, 8, b)
        save(img, "grab_" + nm)
    img, px = new(6, 10)
    rect(px, 2, 0, 3, 9, (255, 255, 255, 20))
    save(img, "scroll_bg")

    def pip(name, body):
        img, px = new(7, 7)
        rect(px, 1, 2, 5, 4, body)
        save(img, "pip_" + name, 2)

    pip("on", acc)
    pip("off", (255, 255, 255, 50))
    pip("boss", H("ec5c4c"))
    pip("now", H("ffffff"))

    img, px = new(16, 16, GLASS2[:3] + (255,))
    hline(px, 0, 15, 0, shade(GLASS2, 1.4)[:3] + (255,))
    vline(px, 0, 0, 15, shade(GLASS2, 1.4)[:3] + (255,))
    save(img, "bg_tile")

    def plate(name, hot=0.0, pressed=False):
        img, px = new(24, 24)
        top = 1 if pressed else 0
        rect(px, 0, top, 23, 23, shade(cta, 1 + 0.08 * hot))
        hline(px, 0, 23, top, cta_hi)
        if not pressed:
            hline(px, 0, 23, 22, cta_dk)
            hline(px, 0, 23, 23, cta_dk)
        for (x, y, dx, dy) in ((2, top + 2, 1, 1), (21, top + 2, -1, 1), (2, 20, 1, -1), (21, 20, -1, -1)):
            for i in range(3):
                px[x + dx * i, y] = GOLD_MARK
                px[x, y + dy * i] = GOLD_MARK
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

    seal("seal", H("3a5a7a"), H("80b6ea"))
    seal("seal_hover", H("446a8e"), H("9ccaf4"))
    seal("seal_pressed", H("324e6a"), H("80b6ea"), True)

    def std(name, body, line):
        img, px = new(12, 16)
        rect(px, 0, 0, 11, 15, body)
        if line:
            rect(px, 0, 0, 11, 1, line)
        save(img, name)

    std("std_off", (GLASS[0], GLASS[1], GLASS[2], 160), None)
    std("std_on", BTN_HOV, acc)

    vignette((3, 4, 6), 0.55)
    grain((255, 255, 255), 0.0)
    mote((255, 236, 170) if gold else (230, 220, 190), sparkle=gold)
    smoke()
    img, px = new(14, 14)
    for i in range(6):
        px[i, 0] = acc
        px[0, i] = acc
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
KITS = {
    "slate": (lambda: slate(False), BUTTONS + BARS + SEALS + [
        "panel_main", "panel_dark", "panel_parch", "inset_dark", "inset_light", "tab_on", "tab_off", "chip_dark",
        "chip_gold", "ribbon", "banner", "divider", "grab_normal", "grab_hover", "scroll_bg", "pip_on", "pip_off",
        "pip_boss", "pip_now", "plate_cta", "plate_cta_hover", "plate_cta_pressed", "std_on", "std_off", "bg_tile",
        "vignette", "grain", "ember", "smoke", "frame_corner"]),
    "slate_gold": (lambda: slate(True), ["ribbon", "banner", "divider", "ember", "chip_gold"]),
}
RETIRED = ["plan", "battle", "celebrate"]  # the War Table, Slim Tactical and Royal Heraldry kits


def _clear(d, keep):
    for f in os.listdir(d):
        if f.endswith(".png") and (keep is None or f[:-4] not in keep):
            os.remove(os.path.join(d, f))
            if os.path.exists(os.path.join(d, f + ".import")):
                os.remove(os.path.join(d, f + ".import"))


def main():
    global OUT, KEEP
    for key in RETIRED:
        d = os.path.join(ROOT, "assets", "gen", "ui", key)
        if os.path.isdir(d):
            _clear(d, None)
            if not os.listdir(d):
                os.rmdir(d)
    for key, (fn, keep) in KITS.items():
        OUT = os.path.join(ROOT, "assets", "gen", "ui", key)
        os.makedirs(OUT, exist_ok=True)
        _clear(OUT, set(keep))
        KEEP = set(keep)
        fn()
        print(key, len([f for f in os.listdir(OUT) if f.endswith(".png")]), "pieces")


if __name__ == "__main__":
    main()
