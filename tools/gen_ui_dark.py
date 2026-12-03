#!/usr/bin/env python3
"""The dark war-epic UI kit: blackened iron, worn bronze, ember gold, blood red, steel blue, bone.

Usage: python3 tools/gen_ui_dark.py   (then: godot --headless --import)
Writes assets/gen/ui/dark/*.png. Every image the old kit (tools/gen_ui_art.py) makes is drawn again here on the SAME
pixel grid (same size, same slice margins), so scripts/ui/ui_kit.gd can swap kits without any layout change:
UIKit.sbt() takes the dark image when it exists. Extra pieces for the new look:

- plate_cta.png / plate_cta_hover.png / plate_cta_pressed.png: a heavy forged plate with big rivets for the main call
  to action (START WAVE, Play); 9-slice, 6 art px.
- seal.png / seal_hover.png / seal_pressed.png: a wax-seal red button for weighty confirmations; 9-slice, 4 art px.
- banner.png: a long hanging war banner (9-slice like ribbon.png) for titles; std_on.png / std_off.png: war-standard
  tabs (a pennant with a notched foot).
- vignette.png: the dark edge of every menu (stretched, smooth by design); grain.png: a tiling film grain.
- ember.png / smoke.png: the motes and wisps that drift behind headers (tinted in code).
- frame_corner.png: a riveted iron corner piece for big screens.
Palette and pixel grid: see PAL below. Everything is nearest-neighbour scaled by SCALE except the vignette.
"""
import math
import os
import random
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "gen", "ui", "dark")
SCALE = 3
CLEAR = (0, 0, 0, 0)


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


PAL = {
    "outline": "070606",
    "obsidian": "121013", "iron": "1d1a1d", "iron_hi": "3b3538", "iron_lo": "0b0a0b", "iron_mid": "2a2528",
    "bronze": "8c6532", "bronze_hi": "d39a4e", "bronze_dk": "3f2a14", "bronze_mid": "a97a3c",
    "ember": "e0782a", "ember_hi": "ffb45a", "gold": "e8a93e", "gold_hi": "ffd27a", "gold_dk": "6a3d12",
    "blood": "8e1f1a", "blood_hi": "c8402f", "blood_dk": "3c0a09",
    "steel": "3d5f80", "steel_hi": "7fa6c8", "steel_dk": "182838",
    "moss": "3c6234", "moss_hi": "73a05a", "moss_dk": "16280f",
    "bone": "d8c9a6", "bone_hi": "f0e4c4", "bone_dk": "8e7a58",
}
P = {k: hexc(v) for k, v in PAL.items()}
OUTLINE = P["outline"]


def save(img, name, scale=SCALE):
    os.makedirs(OUT, exist_ok=True)
    if scale != 1:
        img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    img.save(os.path.join(OUT, name + ".png"))


def rect(px, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[x, y] = c


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (c[3],)


def wear(px, w, h, cells, rng, cols, n):
    """Battle wear: a few darker / lighter pixels scattered on the given cells (only where already opaque)."""
    cells = [p for p in cells if px[p][3] > 0]
    for _ in range(n):
        if cells:
            p = rng.choice(cells)
            px[p] = rng.choice(cols)


def notched_outline(px, w, h, c, notch=2):
    """An outline whose corners are cut on a diagonal (`notch` px): forged, not rounded."""
    for x in range(notch, w - notch):
        px[x, 0] = c
        px[x, h - 1] = c
    for y in range(notch, h - notch):
        px[0, y] = c
        px[w - 1, y] = c
    for k in range(notch):
        for (x, y) in ((notch - k - 1, k + 1 - 1), ):
            pass
    for k in range(1, notch + 1):
        px[notch - k, k] = c
        px[w - 1 - notch + k, k] = c
        px[notch - k, h - 1 - k] = c
        px[w - 1 - notch + k, h - 1 - k] = c


def clear_corners(px, w, h, notch=2):
    for y in range(notch):
        for x in range(notch - y):
            for (a, b) in ((x, y), (w - 1 - x, y), (x, h - 1 - y), (w - 1 - x, h - 1 - y)):
                px[a, b] = CLEAR


def rivet(px, x, y, hi, lo):
    px[x, y] = hi
    px[x + 1, y] = lo
    px[x, y + 1] = lo
    px[x + 1, y + 1] = OUTLINE


# ------------------------------------------------------------------ buttons (16x16, slice 4)
BTN = {
    # body, highlight, shade (lip), edge-light
    "normal": ("2a2528", "4a4246", "0d0b0c", "3a3438"),
    "hover": ("372f31", "6a5a50", "100d0d", "4c4240"),
    "disabled": ("1a1819", "242122", "0c0b0b", "201d1e"),
    "primary": ("c4802a", "ffd27a", "5a300e", "e0a040"),
    "primary_hover": ("d8922f", "ffe39c", "663810", "f0b44c"),
    "danger": ("7e1c18", "c8402f", "330807", "9c2a22"),
    "danger_hover": ("962520", "e0573f", "3c0a09", "b0342a"),
    "good": ("3a5a32", "73a05a", "142410", "4a7040"),
    "good_hover": ("44683a", "86b46a", "182c12", "58803e"),
}


def button(name, body, hi, sh, edge, pressed=False, trim=None):
    w, h = 16, 16
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    top = 2 if pressed else 0
    lip = 0 if pressed else 2
    body_c, hi_c, sh_c, ed_c = hexc(body), hexc(hi), hexc(sh), hexc(edge)
    if pressed:
        body_c = shade(body_c, 0.82)
    rect(px, 1, top + 1, w - 2, h - 2, body_c)
    # a faint vertical gradient: forged metal is darker at the foot
    for y in range(top + 1, h - 1):
        t = (y - top) / (h - top)
        for x in range(1, w - 1):
            if px[x, y] == body_c:
                px[x, y] = shade(body_c, 1.06 - 0.16 * t)
    if lip:
        rect(px, 1, h - 1 - lip, w - 2, h - 2, sh_c)
    rect(px, 2, top + 1, w - 3, top + 1, hi_c)
    rect(px, 1, top + 2, 1, h - 2 - lip, ed_c)
    rect(px, w - 2, top + 2, w - 2, h - 2 - lip, sh_c if not pressed else ed_c)
    # bronze corner studs on the metal buttons
    if trim:
        tc = hexc(trim)
        px[2, top + 2] = tc
        px[w - 3, top + 2] = tc
    for x in range(2, w - 2):
        px[x, top] = OUTLINE
        px[x, h - 1] = OUTLINE
    for y in range(top + 2, h - 2):
        px[0, y] = OUTLINE
        px[w - 1, y] = OUTLINE
    for (x, y) in ((1, top + 1), (w - 2, top + 1), (1, h - 2), (w - 2, h - 2)):
        px[x, y] = OUTLINE
    save(img, "btn_" + name)


# ------------------------------------------------------------------ panels (24x24, slice 5)
def panel(name, body, trim, trim_hi, trim_dk, inner, rivets=True, seed=1, parch=False):
    rng = random.Random(seed)
    w, h = 24, 24
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    b = hexc(body)
    rect(px, 1, 1, w - 2, h - 2, b)
    if parch:
        # aged parchment: mottled, darker towards the edge
        for y in range(4, h - 4):
            for x in range(4, w - 4):
                px[x, y] = shade(b, 0.94 + 0.1 * rng.random())
    # the forged rim: two px of iron/bronze, lit from the top-left
    t, th, td = hexc(trim), hexc(trim_hi), hexc(trim_dk)
    for x in range(1, w - 1):
        px[x, 1] = th
        px[x, 2] = t
        px[x, h - 2] = td
        px[x, h - 3] = t
    for y in range(1, h - 1):
        px[1, y] = th if y < h // 2 else t
        px[2, y] = t
        px[w - 2, y] = td
        px[w - 3, y] = t
    # inner shadow: one dark line inside the rim, heavier at the top (the rim overhangs)
    ic = hexc(inner)
    for x in range(3, w - 3):
        px[x, 3] = ic
        px[x, 4] = shade(ic, 1.25) if not parch else shade(b, 0.85)
    for y in range(3, h - 3):
        px[3, y] = ic
        px[w - 4, y] = shade(ic, 1.2) if not parch else shade(b, 0.9)
    for x in range(3, w - 3):
        px[x, h - 4] = shade(ic, 1.3) if not parch else shade(b, 0.9)
    notched_outline(px, w, h, OUTLINE, 2)
    clear_corners(px, w, h, 2)
    # notch facets in bronze
    px[2, 1] = OUTLINE
    px[1, 2] = OUTLINE
    px[w - 3, 1] = OUTLINE
    px[w - 2, 2] = OUTLINE
    px[2, h - 2] = OUTLINE
    px[1, h - 3] = OUTLINE
    px[w - 3, h - 2] = OUTLINE
    px[w - 2, h - 3] = OUTLINE
    if rivets:
        # inside the 5-px corner cells only: anything on the edge strips would be stretched into a streak
        for (cx, cy) in ((3, 3), (w - 5, 3), (3, h - 5), (w - 5, h - 5)):
            rivet(px, cx, cy, th, td)
    # wear on the rim (nicks): only in the corner cells, for the same reason
    rim = [(x, y) for x in list(range(3, 5)) + list(range(w - 5, w - 3)) for y in (1, 2, h - 2, h - 3)]
    wear(px, w, h, rim, rng, [td, shade(t, 0.8), th], 6)
    save(img, "panel_" + name)


def inset(name, body, edge_dk, edge_lt):
    w, h = 12, 12
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc(body))
    for x in range(1, w - 1):
        px[x, 1] = hexc(edge_dk)
        px[x, 2] = shade(hexc(body), 0.75)
        px[x, h - 2] = hexc(edge_lt)
    for y in range(1, h - 1):
        px[1, y] = hexc(edge_dk)
        px[w - 2, y] = hexc(edge_lt)
    notched_outline(px, w, h, OUTLINE, 1)
    clear_corners(px, w, h, 1)
    save(img, "inset_" + name)


def tab(name, body, hi, top_trim):
    """War-standard tabs: a cloth tongue with a bronze bar on top (12x12, slice 3)."""
    w, h = 12, 12
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 1, hexc(body))
    for x in range(1, w - 1):
        px[x, 1] = hexc(top_trim)
        px[x, 2] = shade(hexc(top_trim), 0.6)
        px[x, 3] = hexc(hi)
    for x in range(0, w):
        px[x, 0] = OUTLINE
    for y in range(1, h):
        px[0, y] = OUTLINE
        px[w - 1, y] = OUTLINE
    save(img, "tab_" + name)


def chip(name, body, edge):
    w, h = 10, 10
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc(body, 240))
    for x in range(2, w - 2):
        px[x, 1] = hexc(edge)
        px[x, h - 2] = shade(hexc(body), 0.6)
    notched_outline(px, w, h, OUTLINE, 1)
    clear_corners(px, w, h, 1)
    save(img, "chip_" + name)


def bar(name, body, hi, sh):
    w, h = 8, 6
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 0, 0, w - 1, h - 1, hexc(body))
    rect(px, 0, 0, w - 1, 0, hexc(hi))
    rect(px, 0, h - 2, w - 1, h - 1, hexc(sh))
    save(img, "bar_" + name)


def bar_bg():
    w, h = 8, 8
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, P["iron_lo"])
    rect(px, 1, 1, w - 2, 1, hexc("040303"))
    rect(px, 1, h - 2, w - 2, h - 2, P["iron_mid"])
    notched_outline(px, w, h, P["bronze_dk"], 1)
    clear_corners(px, w, h, 1)
    save(img, "bar_bg")


def ribbon(name="ribbon", w=40, h=14, body="blood", hi="blood_hi", dk="blood_dk", trim="gold"):
    """A blood-red war banner with notched tails and a gold hem (same grid as the old ribbon)."""
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    red, red_hi, red_dk, gold = P[body], P[hi], P[dk], P[trim]
    for y in range(3, h):
        for x in range(0, 7):
            notch = abs(y - (h + 3) // 2) + x < 3 and x < 3
            if not notch:
                px[x, y] = red_dk
                px[w - 1 - x, y] = red_dk
    rect(px, 4, 0, w - 5, h - 4, red)
    rect(px, 4, 1, w - 5, 1, gold)
    rect(px, 4, 2, w - 5, 2, red_hi)
    rect(px, 4, h - 5, w - 5, h - 5, gold)
    rect(px, 4, h - 6, w - 5, h - 6, red_dk)
    for x in range(4, w - 4):
        px[x, 0] = OUTLINE
        px[x, h - 4] = OUTLINE
    for y in range(0, h - 3):
        px[4, y] = OUTLINE
        px[w - 5, y] = OUTLINE
    for x in range(0, 7):
        for xx in (x, w - 1 - x):
            if px[xx, h - 1][3]:
                px[xx, h - 1] = OUTLINE
    save(img, name)


def banner():
    """A long hanging banner: black cloth, bronze pole cap, blood hem; 9-slice 8 px sides, 3 top, 5 bottom like ribbon."""
    ribbon("banner", 40, 14, "iron_mid", "iron_hi", "iron_lo", "bronze_hi")


def divider():
    w, h = 24, 5
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    g, gl, gd = P["bronze"], P["bronze_hi"], P["bronze_dk"]
    for x in range(5, w - 2):
        px[x, 2] = g
        px[x, 3] = gd
    px[w - 2, 2] = gd
    c = 2
    for dy in range(-2, 3):
        for dx in range(-(2 - abs(dy)), 3 - abs(dy)):
            px[c + dx, 2 + dy] = P["blood"] if dy <= 0 else P["blood_dk"]
    px[c, 1] = P["blood_hi"]
    px[c, 2] = P["ember_hi"]
    save(img, "divider")


def grabber(name, body, hi):
    w, h = 6, 10
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc(body))
    rect(px, 1, 1, 1, h - 2, hexc(hi))
    notched_outline(px, w, h, OUTLINE, 1)
    clear_corners(px, w, h, 1)
    save(img, "grab_" + name)


def scroll_bg():
    w, h = 6, 10
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc("0a0909"))
    save(img, "scroll_bg")


def pip(name, body, hi, dk):
    w = 7
    img = Image.new("RGBA", (w, w), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, w - 2, hexc(body))
    rect(px, 2, 1, w - 3, 1, hexc(hi))
    rect(px, 2, w - 2, w - 3, w - 2, hexc(dk))
    notched_outline(px, w, w, OUTLINE, 1)
    clear_corners(px, w, w, 1)
    save(img, "pip_" + name, 2)


def backdrop():
    """Soot-black with a faint forged diamond lattice."""
    w = 16
    img = Image.new("RGBA", (w, w), hexc("0d0b0c"))
    px = img.load()
    for (cx, cy) in ((4, 4), (12, 12)):
        for dy in range(-2, 3):
            for dx in range(-(2 - abs(dy)), 3 - abs(dy)):
                px[(cx + dx) % w, (cy + dy) % w] = hexc("110f10")
        px[cx, cy] = hexc("171415")
    save(img, "bg_tile", 3)


# ------------------------------------------------------------------ new pieces
def plate(name, hot=0.0, pressed=False):
    """The big call-to-action plate: ember-gold forged into iron, heavy rivets (24x24, slice 6)."""
    rng = random.Random(7)
    w, h = 24, 24
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    top = 2 if pressed else 0
    iron, iron_hi, iron_lo = P["iron_mid"], P["iron_hi"], P["iron_lo"]
    rect(px, 1, top + 1, w - 2, h - 2, iron)
    # the gold face
    g0 = hexc("b8741f")
    for y in range(top + 5, h - 5):
        t = (y - top - 5) / max(1, h - 10 - top)
        for x in range(5, w - 5):
            c = shade(g0, (1.18 - 0.38 * t) * (1.0 + hot * 0.18))
            px[x, y] = c
    rect(px, 5, top + 5, w - 6, top + 5, P["gold_hi"])
    rect(px, 5, h - 6, w - 6, h - 6, P["gold_dk"])
    # the iron frame bevel
    for x in range(1, w - 1):
        px[x, top + 1] = iron_hi
        px[x, h - 2] = iron_lo
    for y in range(top + 1, h - 1):
        px[1, y] = iron_hi
        px[w - 2, y] = iron_lo
    for x in range(4, w - 4):
        px[x, top + 4] = OUTLINE
        px[x, h - 5] = OUTLINE
    for y in range(top + 4, h - 4):
        px[4, y] = OUTLINE
        px[w - 5, y] = OUTLINE
    for (cx, cy) in ((2, top + 2), (w - 4, top + 2), (2, h - 4), (w - 4, h - 4)):
        rivet(px, cx, cy, P["bronze_hi"], P["bronze_dk"])
    for x in range(2, w - 2):
        px[x, top] = OUTLINE
        px[x, h - 1] = OUTLINE
    for y in range(top + 2, h - 2):
        px[0, y] = OUTLINE
        px[w - 1, y] = OUTLINE
    for (x, y) in ((1, top + 1), (w - 2, top + 1), (1, h - 2), (w - 2, h - 2)):
        px[x, y] = OUTLINE
    frame = [(x, y) for x in range(5, w - 5) for y in (top + 1, top + 2, h - 3)]
    wear(px, w, h, [p for p in frame if p[0] < 6 or p[0] >= w - 6], rng, [iron_lo, iron_hi], 3)
    save(img, name)


def seal(name, body, hi, dk, pressed=False):
    """A wax-seal button: a blob of red wax with a pressed rim (16x16, slice 4)."""
    w, h = 16, 16
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    top = 1 if pressed else 0
    b, bh, bd = hexc(body), hexc(hi), hexc(dk)
    rect(px, 1, top + 1, w - 2, h - 2, b)
    # drips of wax on the edge
    for (x, y) in ((3, h - 1), (11, h - 1), (0, 6), (w - 1, 10)):
        px[x, y] = bd
    rect(px, 2, top + 2, w - 3, top + 2, bh)
    rect(px, 2, h - 3, w - 3, h - 3, bd)
    # the impressed ring
    rect(px, 3, top + 3, w - 4, top + 3, bd)
    rect(px, 3, top + 3, 3, h - 4, bd)
    rect(px, 3, h - 4, w - 4, h - 4, bh if not pressed else bd)
    rect(px, w - 4, top + 3, w - 4, h - 4, bh if not pressed else bd)
    notched_outline(px, w, h, OUTLINE, 2)
    clear_corners(px, w, h, 2)
    save(img, name)


def std(name, body, trim, hi):
    """A war-standard tab: a pennant with a bronze bar and a notched foot (12x16, slice 3/3/3/5)."""
    w, h = 12, 16
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc(body))
    rect(px, 0, 0, w - 1, 1, hexc(trim))
    rect(px, 1, 2, w - 2, 2, hexc(hi))
    # the swallowtail foot
    for k in range(3):
        for x in range(w // 2 - (2 - k), w // 2 + (2 - k)):
            px[x, h - 2 - k] = CLEAR
    for y in range(2, h - 1):
        px[0, y] = OUTLINE
        px[w - 1, y] = OUTLINE
    for x in range(1, w - 1):
        if px[x, h - 2][3]:
            px[x, h - 1] = OUTLINE
    save(img, name)


def vignette():
    """Smooth dark edges for full-screen menus (128x72, stretched; the only non-pixel image, on purpose)."""
    w, h = 128, 72
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    for y in range(h):
        for x in range(w):
            dx = (x + 0.5) / w * 2 - 1
            dy = (y + 0.5) / h * 2 - 1
            d = math.sqrt(dx * dx * 0.85 + dy * dy * 1.1)
            a = max(0.0, min(1.0, (d - 0.55) / 0.75))
            px[x, y] = (4, 3, 3, int(255 * a ** 1.6 * 0.92))
    save(img, "vignette", 1)


def grain():
    rng = random.Random(3)
    w = 64
    img = Image.new("RGBA", (w, w), CLEAR)
    px = img.load()
    for y in range(w):
        for x in range(w):
            r = rng.random()
            if r < 0.06:
                px[x, y] = (255, 240, 220, 10 + int(rng.random() * 12))
            elif r < 0.14:
                px[x, y] = (0, 0, 0, 18 + int(rng.random() * 18))
    save(img, "grain", 2)


def ember():
    img = Image.new("RGBA", (3, 3), CLEAR)
    px = img.load()
    for (x, y) in ((1, 0), (0, 1), (2, 1), (1, 2)):
        px[x, y] = (255, 160, 70, 150)
    px[1, 1] = (255, 236, 190, 255)
    save(img, "ember", 2)


def smoke():
    rng = random.Random(11)
    w = 24
    img = Image.new("RGBA", (w, w), CLEAR)
    px = img.load()
    for y in range(w):
        for x in range(w):
            d = math.hypot(x - w / 2 + 0.5, (y - w / 2 + 0.5) * 1.3) / (w / 2)
            a = max(0.0, 1.0 - d) ** 1.5
            a *= 0.75 + 0.5 * rng.random()
            a = round(a * 4) / 4  # four bands: pixel smoke, not a blur
            if a > 0:
                px[x, y] = (200, 190, 180, int(min(1.0, a) * 110))
    save(img, "smoke", 3)


def frame_corner():
    """A riveted iron bracket for the corners of big screens (14x14, flipped in code for the other corners)."""
    w = 14
    img = Image.new("RGBA", (w, w), CLEAR)
    px = img.load()
    for i in range(w):
        for t in range(3):
            px[i, t] = P["iron_hi"] if t == 0 else P["iron_mid"]
            px[t, i] = P["iron_hi"] if t == 0 else P["iron_mid"]
    for i in range(3, 8):
        px[i, 3] = P["bronze"]
        px[3, i] = P["bronze"]
    for i in range(w):
        px[i, 3 if i < 3 else 3] = px[i, 3]
    rivet(px, 4, 4, P["bronze_hi"], P["bronze_dk"])
    rivet(px, 9, 1, P["bronze_hi"], P["bronze_dk"])
    rivet(px, 1, 9, P["bronze_hi"], P["bronze_dk"])
    for i in range(w):
        if px[i, 3][3] == 0:
            px[i, 3] = OUTLINE
        if px[3, i][3] == 0:
            px[3, i] = OUTLINE
    save(img, "frame_corner", 3)


def main():
    os.makedirs(OUT, exist_ok=True)
    backdrop()
    for n, c in BTN.items():
        button(n, *c, trim="8c6532" if n in ("normal", "hover") else None)
    button("pressed", *BTN["normal"], pressed=True)
    button("primary_pressed", *BTN["primary"], pressed=True)
    button("danger_pressed", *BTN["danger"], pressed=True)
    button("good_pressed", *BTN["good"], pressed=True)
    panel("main", "141214", "5e4526", "a97a3c", "24170b", "070606", seed=1)
    panel("dark", "0e0c0e", "2e2a2d", "4a4347", "141113", "050404", rivets=False, seed=2)
    panel("parch", "c2ae84", "5e4526", "a97a3c", "24170b", "8e7a58", seed=3, parch=True)
    inset("dark", "0b0a0b", "040303", "2a2528")
    inset("light", "1c191b", "0a0909", "3b3538")
    tab("off", "151214", "2a2528", "2e2a2d")
    tab("on", "231b1b", "3b2a26", "c8402f")
    chip("dark", "0f0d0e", "3b3538")
    chip("gold", "24170b", "a97a3c")
    bar_bg()
    bar("gold", "d8922f", "ffd27a", "6a3d12")
    bar("red", "a8261e", "e0573f", "3c0a09")
    bar("green", "4a7a3c", "86b46a", "182c12")
    bar("blue", "3d6a94", "8ab4d8", "182838")
    bar("violet", "6a4a8a", "9a7ab8", "2a1a3a")
    bar("white", "cfc4ac", "f0e4c4", "6e604a")
    ribbon()
    banner()
    divider()
    grabber("normal", "3b3538", "5a5054")
    grabber("hover", "c4802a", "ffd27a")
    scroll_bg()
    pip("on", "d8922f", "ffd27a", "6a3d12")
    pip("off", "1d1a1d", "2a2528", "0b0a0b")
    pip("boss", "a8261e", "e0573f", "3c0a09")
    pip("now", "e8dcc0", "fff6e0", "8e7a58")
    plate("plate_cta")
    plate("plate_cta_hover", hot=1.0)
    plate("plate_cta_pressed", pressed=True)
    seal("seal", "8e1f1a", "c8402f", "3c0a09")
    seal("seal_hover", "a8261e", "e0573f", "4a0c0b")
    seal("seal_pressed", "7a1814", "a8342a", "300807", pressed=True)
    std("std_off", "171416", "3f2a14", "2a2528")
    std("std_on", "3a0f0d", "d39a4e", "8e1f1a")
    vignette()
    grain()
    ember()
    smoke()
    frame_corner()
    print("wrote", len([f for f in os.listdir(OUT) if f.endswith(".png")]), "images to", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
