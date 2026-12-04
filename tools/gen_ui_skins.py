#!/usr/bin/env python3
"""The UI kit UIKit draws every region with (scripts/ui/ui_kit.gd, UIKit.region / UIKit.use): Slate & Parchment.

  slate       the whole kit, in Field Iron: cool slate glass kept clean where text sits, with the grit on the rims - a
              dark forged-iron frame, chipped corners, rivets, a little rust and scorch, and an ember line along the
              foot - a parchment-cream top rule and dispatch-tab notch, parchment folder tabs, a forged gold call to
              action, the amber PLAY plate, red-pencil dividers. Planning, the battle HUD, the title and every overlay.
              The wear lives only in the corner pieces (inside the slice margins), and every edge and centre is uniform,
              so a 9-slice stretched or tiled to any width never repeats a scratch.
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
BTN, BTN_HOV = (34, 42, 50, 236), (46, 56, 66, 240)
# Field Iron: the logo's dark iron and ember, on the rims
SOOT_LINE = H("06070a")  # the outline of the iron pieces
IRON, IRON_HI, IRON_LO = H("2b2b30"), H("6a6e74"), H("141418")
RIVET_HI, RIVET_MD, RIVET_LO = H("a49e94"), H("7a756e"), H("3c3836")
RUST, RUST_DK = H("8a4620"), H("4a2410")
EMBER, EMBER_HI, EMBER_DK = H("e0702a"), H("ffb050"), H("8a3410")
SCORCH = H("0c0806")


def rivet(px, x, y):
    """A 2x2 rivet head: lit top-left, dark foot."""
    px[x, y] = RIVET_HI
    px[x + 1, y] = RIVET_MD
    px[x, y + 1] = RIVET_MD
    px[x + 1, y + 1] = RIVET_LO


def chip_wear(px, pts):
    """Chipped corners: bites out of the outline (transparent) with the iron behind them darkened."""
    for (x, y, clear) in pts:
        px[x, y] = CLEAR if clear else IRON_LO


def iron_rim(px, w, h, top, body, rim_hi, foot, cut=2, foot_rows=1):
    """The common Field Iron piece: outline, a 1-px iron rim (lit along the top), a clean body, an ember line along the
    foot. Everything along an edge is uniform; the caller adds corner wear inside the slice margins."""
    rect(px, 0, top, w - 1, h - 1, SOOT_LINE)
    rect(px, 1, top + 1, w - 2, h - 2, IRON)
    hline(px, 1, w - 2, top + 1, rim_hi)
    rect(px, 2, top + 2, w - 3, h - 3, body)
    for k in range(foot_rows):
        hline(px, 2, w - 3, h - 2 - k, foot)
    for y in range(cut):
        for x in range(cut - y):
            for (a, b) in ((x, top + y), (w - 1 - x, top + y), (x, h - 1 - y), (w - 1 - x, h - 1 - y)):
                px[a, b] = CLEAR
    # the cut corners get their own outline pixel, so the iron never shows raw
    for (a, b) in ((cut, top + 1), (1, top + cut), (w - 1 - cut, top + 1), (w - 2, top + cut), (1, h - 1 - cut),
                   (cut, h - 2), (w - 2, h - 1 - cut), (w - 1 - cut, h - 2)):
        px[a, b] = SOOT_LINE


def slate(gold=False):
    """The whole kit (gold=False), or the celebration pieces in brighter gold (gold=True: ribbon, banner, divider,
    ember, chip_gold)."""
    acc = H("f0c860") if gold else PARCH
    acc_dk = H("8a6a20") if gold else PARCH_DK
    cta, cta_hi, cta_dk = (H("f0cc6a"), H("fff0b0"), H("8a6a20")) if gold else (GOLD, GOLD_HI, GOLD_DK)

    def grid_px(body):
        return mix(body, PARCH[:3] + (255,), 0.07)[:3] + (body[3],)

    def panel(name, body, edge, accent):
        # slice margin 5: rows / columns 0-4 and 19-23 are the frame; corners carry the wear
        img, px = new(24, 24)
        iron_rim(px, 24, 24, 0, body, shade(IRON_HI, 0.9), shade(EMBER_DK, 0.9))
        hline(px, 2, 21, 2, IRON)  # a 2-px iron frame (body starts on row / column 3)
        vline(px, 2, 2, 21, IRON)
        vline(px, 21, 2, 21, IRON)
        hline(px, 2, 21, 21, IRON_LO)
        hline(px, 2, 21, 22, shade(EMBER_DK, 0.9))
        # the map grid: one faint line through the first centre column and row (the centre tiles, so it repeats)
        for i in range(3, 21):
            px[i, 5] = grid_px(body)
            px[5, i] = grid_px(body)
        if accent:
            hline(px, 3, 20, 3, accent)  # the parchment-cream top rule, inside the iron
            hline(px, 3, 20, 4, accent[:3] + (60,))
            rect(px, 1, 1, 3, 2, PARCH_HI)  # the dispatch-tab notch, in the corner piece
        for (x, y) in ((2, 2), (20, 2), (2, 19), (20, 19)) if not accent else ((20, 1), (2, 19), (20, 19)):
            rivet(px, x, y)
        # wear in the corner pieces only: chips, a fleck of rust, scorch at the lower corners
        chip_wear(px, [(4, 0, True), (0, 3, True), (23, 4, True), (19, 23, True), (1, 4, False), (22, 18, False)])
        for (x, y) in ((1, 20), (3, 22), (22, 21), (21, 22), (4, 21)):
            px[x, y] = mix(px[x, y], SCORCH, 0.6)
        px[22, 3] = RUST
        px[1, 17] = RUST_DK
        save(img, "panel_" + name)

    panel("main", GLASS, EDGE, acc)
    panel("dark", GLASS2, shade(EDGE, 0.75), None)
    panel("parch", GLASS, EDGE, PARCH_HI)

    def inset(name, body, edge):
        img, px = new(12, 12)
        rect(px, 1, 1, 10, 10, body)
        border(px, 0, 0, 11, 11, edge)
        hline(px, 1, 10, 0, IRON_LO[:3] + (220,))  # the well's shadowed lip
        save(img, "inset_" + name)

    inset("dark", (0, 0, 0, 100), (255, 255, 255, 26))
    inset("light", (255, 255, 255, 18), acc[:3] + (90,))

    def button(name, body, rim, foot, pressed=False, worn=True):
        # slice margin 4: a clean body; rivets, chips and scorch only in the 4x4 corners
        img, px = new(16, 16)
        top = 1 if pressed else 0
        iron_rim(px, 16, 16, top, body, rim, foot)
        if worn:
            px[2, top + 2] = RIVET_HI  # a rivet head in each top corner (1 px: the corners are small)
            px[13, top + 2] = RIVET_MD
            chip_wear(px, [(5 if top == 0 else 6, top, True), (15, 3 + top, True), (1, 12, False)])
            for (x, y) in ((2, 13), (3, 14), (13, 13), (12, 14)):
                px[x, y] = mix(px[x, y], SCORCH, 0.55)
            px[14, 12] = RUST
        save(img, "btn_" + name)

    button("normal", BTN, IRON_HI, EMBER_DK)
    button("hover", BTN_HOV, acc, EMBER)
    button("pressed", shade(BTN, 0.75), PARCH_DK, EMBER_HI, True)
    button("disabled", (24, 26, 28, 190), H("343438"), H("26201c"), worn=False)
    button("primary", cta, cta_hi, EMBER)
    button("primary_hover", cta_hi, H("fff0c0"), EMBER_HI)
    button("primary_pressed", shade(cta, 0.88), cta_hi, EMBER_HI, True)
    button("danger", H("9a2a24"), H("d8604e"), EMBER)
    button("danger_hover", H("b0342c"), H("ea7a66"), EMBER_HI)
    button("danger_pressed", H("80201a"), H("d8604e"), EMBER_HI, True)
    button("good", H("3e6a3a"), H("86c070"), EMBER_DK)
    button("good_hover", H("4a7c44"), H("9cd286"), EMBER)
    button("good_pressed", H("325a2e"), H("86c070"), EMBER_HI, True)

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
        hline(px, 2, 7, 9, EMBER_DK[:3] + (200,))  # the ember line along the foot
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
        # slice margin 6: a gold face in a riveted iron frame; the face stays clean for the word
        img, px = new(24, 24)
        top = 2 if pressed else 0
        face = shade(cta, 1 + 0.08 * hot)
        iron_rim(px, 24, 24, top, face, IRON_HI, EMBER if hot or pressed else EMBER_DK, foot_rows=1)
        hline(px, 2, 21, top + 2, cta_hi)  # the lit bevel of the face
        if not pressed:
            hline(px, 2, 21, 21, cta_dk)  # the face's dark lip
        for (x, y) in ((2, top + 2), (20, top + 2), (2, 19), (20, 19)):
            rivet(px, x, y)
        chip_wear(px, [(6, top, True), (23, 4 + top, True), (0, 19, True), (18, 23, True)])
        for (x, y) in ((1, 21), (3, 22), (22, 21)):
            px[x, y] = mix(px[x, y], SCORCH, 0.6)
        px[22, 2 + top] = RUST
        save(img, name)

    plate("plate_cta")
    plate("plate_cta_hover", 1.0)
    plate("plate_cta_pressed", pressed=True)

    def seal(name, body, edge, pressed=False):
        img, px = new(16, 16)
        top = 1 if pressed else 0
        iron_rim(px, 16, 16, top, body, edge, EMBER_DK if not pressed else EMBER)
        px[2, top + 2] = RIVET_HI
        px[13, top + 2] = RIVET_MD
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

    if not gold:
        for st in ("normal", "hover", "pressed"):
            save(play_plate(st), "plate_play" + ("" if st == "normal" else "_" + st))

    vignette((3, 4, 6), 0.55)
    grain((255, 255, 255), 0.0)
    mote((255, 236, 170) if gold else (230, 220, 190), sparkle=gold)
    smoke()
    img, px = new(14, 14)
    for i in range(6):
        px[i, 0] = acc
        px[0, i] = acc
    save(img, "frame_corner")


def play_plate(state):
    """The title's PLAY: a hot amber-orange face in a heavy, near-black forged frame (the dark frame is what lifts the
    orange off the ember-lit key art), rivets and wear in the corners only. 40x32 art; UIKit slices it 4 / 4 / 4 / 7
    (left, top, right, bottom), so the face and every edge stretch clean."""
    top_c, foot_c, light_c, dark_c, glow_c = H("ffa040"), H("e86a1e"), H("ffd090"), H("5a1e06"), H("ffc060")
    w, h = 40, 32
    img, px = new(w, h)
    pressed = state == "pressed"
    t = 2 if pressed else 0
    frame = H("19181b")
    rect(px, 0, t, w - 1, h - 1, SOOT_LINE)
    rect(px, 1, t + 1, w - 2, h - 2, frame)
    hline(px, 2, w - 3, t + 1, H("4a484c"))  # a cold steel highlight along the top of the frame
    if not pressed:
        rect(px, 1, h - 4, w - 2, h - 2, H("0e0d10"))  # the deep foot: the plate stands proud
    face_b = h - 6 if not pressed else h - 4
    hot = 1.08 if state == "hover" else (0.9 if pressed else 1.0)
    for y in range(t + 3, face_b + 1):
        k = (y - t - 3) / max(1, face_b - t - 3)
        hline(px, 3, w - 4, y, shade(mix(top_c, foot_c, k), hot))
    hline(px, 3, w - 4, t + 3, shade(light_c, hot))  # the lit bevel
    hline(px, 3, w - 4, face_b, dark_c)  # the dark lip
    vline(px, 3, t + 4, face_b - 1, mix(light_c, top_c, 0.5))
    vline(px, w - 4, t + 4, face_b - 1, shade(foot_c, 0.85))
    if state != "normal":  # the rim lights ember
        hline(px, 3, w - 4, t + 2, glow_c)
        vline(px, 2, t + 3, face_b, glow_c)
        vline(px, w - 3, t + 3, face_b, glow_c)
    fb = h - 6 if not pressed else h - 4
    for (x, y) in ((1, t + 1), (w - 3, t + 1), (1, fb), (w - 3, fb)):
        rivet(px, x, y)
    for y in range(2):
        for x in range(2 - y):
            for (a, b) in ((x, t + y), (w - 1 - x, t + y), (x, h - 1 - y), (w - 1 - x, h - 1 - y)):
                px[a, b] = CLEAR
    chip_wear(px, [(3, t, True), (w - 1, t + 3, True), (0, h - 4, True), (w - 4, h - 1, True)])
    px[w - 2, h - 3] = RUST
    px[1, h - 3] = RUST_DK
    return img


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
        "pip_boss", "pip_now", "plate_cta", "plate_cta_hover", "plate_cta_pressed", "plate_play", "plate_play_hover",
        "plate_play_pressed", "std_on", "std_off", "bg_tile",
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
