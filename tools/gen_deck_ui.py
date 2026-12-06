#!/usr/bin/env python3
"""Pixel art for the planning screen's army tray, unit inspector and booster reveal.

Usage: python3 tools/gen_deck_ui.py   (then: godot --headless --import)
Writes assets/gen/ui/deck/*.png, drawn on a small pixel grid and scaled up with nearest-neighbour (SCALE), so edges stay
crisp. scripts/deck/unit_card.gd slices the frames with StyleBoxTexture (margins = MARGIN * SCALE screen px).

- card_<rarity>.png: the unit card's frame (9-slice, MARGIN art px): an outline, a bevelled rim in the rarity's colour
  (light top-left, dark bottom-right), a dark well; corner rivets from Epic, gold corner caps from Legendary.
- card_sel.png / card_hover.png: the selection and hover rings laid over a card (9-slice, transparent middle).
- well.png: the dark backdrop behind a portrait (9-slice).
- plate.png: the dark name plate under a portrait (9-slice).
- badge.png: the gold troop-count badge (9-slice).
- style_<id>.png: each style's emblem: a little heraldic shield in its colours (data/deck/recruits.json).
- slot.png: an empty dashed slot (the tray's drop target while dragging).
- glow.png: a soft square rarity glow (tinted in code) for the booster reveal, smooth (64 x 64, drawn linear).
"""
import json
import os
from PIL import Image

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "assets", "gen", "ui", "deck")
SCALE = 2
MARGIN = 6

OUTLINE = (7, 6, 6, 255)
CLEAR = (0, 0, 0, 0)

RARITY = {
    "common": "c7bda8",
    "uncommon": "6fcf6a",
    "rare": "5fa2ff",
    "epic": "bf72ff",
    "legendary": "ffc640",
    "mythic": "ff5c40",
    "secret": "8cfff2",
}


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (c[3],)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def save(img, name, scale=SCALE):
    os.makedirs(OUT, exist_ok=True)
    img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    img.save(os.path.join(OUT, name + ".png"))


def rect(px, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[x, y] = c


def card(name, col_hex, tier):
    w, h = 24, 24
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rc = hexc(col_hex)
    lt, mid, dk = mix(rc, (255, 255, 255), 0.35), rc, shade(rc, 0.55)
    well = hexc("17131a")
    rect(px, 1, 1, w - 2, h - 2, well)
    # the rim: two pixels, lit from the top left
    for i in (1, 2):
        for x in range(i, w - i):
            px[x, i] = lt if i == 1 else mid
            px[x, h - 1 - i] = dk if i == 1 else shade(rc, 0.75)
        for y in range(i, h - i):
            px[i, y] = lt if i == 1 else mid
            px[w - 1 - i, y] = dk if i == 1 else shade(rc, 0.75)
    # a dark line inside the rim, then the well
    for x in range(3, w - 3):
        px[x, 3] = hexc("0a0809")
        px[x, h - 4] = hexc("2a2427")
    for y in range(3, h - 3):
        px[3, y] = hexc("0a0809")
        px[w - 4, y] = hexc("2a2427")
    # outline with cut corners
    for x in range(1, w - 1):
        px[x, 0] = OUTLINE
        px[x, h - 1] = OUTLINE
    for y in range(1, h - 1):
        px[0, y] = OUTLINE
        px[w - 1, y] = OUTLINE
    px[1, 1] = OUTLINE
    px[w - 2, 1] = OUTLINE
    px[1, h - 2] = OUTLINE
    px[w - 2, h - 2] = OUTLINE
    if tier >= 3:
        # rivets in the corners
        for (cx, cy) in ((4, 4), (w - 5, 4), (4, h - 5), (w - 5, h - 5)):
            px[cx, cy] = lt
    if tier >= 4:
        # gold corner caps
        gold, gdk = hexc("ffe08a"), hexc("b07a1e")
        for (cx, cy, sx, sy) in ((0, 0, 1, 1), (w - 1, 0, -1, 1), (0, h - 1, 1, -1), (w - 1, h - 1, -1, -1)):
            for k in range(4):
                px[cx + sx * k, cy + sy * 1] = gold
                px[cx + sx * 1, cy + sy * k] = gold
            px[cx + sx * 2, cy + sy * 2] = gdk
            px[cx, cy] = OUTLINE
    save(img, "card_" + name)


def ring(name, col, col2):
    w, h = 24, 24
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    c, c2 = hexc(col), hexc(col2)
    for x in range(0, w):
        px[x, 0] = c
        px[x, 1] = c2
        px[x, h - 1] = c
        px[x, h - 2] = c2
    for y in range(0, h):
        px[0, y] = c
        px[1, y] = c2
        px[w - 1, y] = c
        px[w - 2, y] = c2
    # bright corner ticks outside the cut
    for (cx, cy, sx, sy) in ((0, 0, 1, 1), (w - 1, 0, -1, 1), (0, h - 1, 1, -1), (w - 1, h - 1, -1, -1)):
        for k in range(4):
            px[cx + sx * k, cy] = hexc("ffffff")
            px[cx, cy + sy * k] = hexc("ffffff")
    save(img, name)


def well():
    w, h = 12, 12
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 0, 0, w - 1, h - 1, hexc("0e0c0e"))
    for x in range(w):
        px[x, 0] = hexc("060505")
        px[x, h - 1] = hexc("2c2628")
    for y in range(h):
        px[0, y] = hexc("060505")
        px[w - 1, y] = hexc("2c2628")
    save(img, "well")


def plate():
    w, h = 12, 12
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc("1d1a1c", 240))
    for x in range(2, w - 2):
        px[x, 1] = hexc("4a3a2a")
    for x in range(1, w - 1):
        px[x, 0] = OUTLINE
        px[x, h - 1] = OUTLINE
    for y in range(1, h - 1):
        px[0, y] = OUTLINE
        px[w - 1, y] = OUTLINE
    save(img, "plate")


def badge():
    w, h = 10, 10
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc("d8922f"))
    for x in range(2, w - 2):
        px[x, 1] = hexc("ffd27a")
        px[x, h - 2] = hexc("6a3d12")
    for x in range(1, w - 1):
        px[x, 0] = OUTLINE
        px[x, h - 1] = OUTLINE
    for y in range(1, h - 1):
        px[0, y] = OUTLINE
        px[w - 1, y] = OUTLINE
    save(img, "badge")


def emblem(sid, cols):
    """A little heraldic shield (9 x 11 art px) split in the style's two colours, with a light rim."""
    w, h = 9, 11
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    a, b, c = (tuple(x) + (255,) for x in cols)
    rows = [(0, 8)] * 6 + [(1, 7), (1, 7), (2, 6), (3, 5), (4, 4)]
    for y, (x0, x1) in enumerate(rows):
        for x in range(x0, x1 + 1):
            px[x, y] = OUTLINE
    inner = [(1, 7)] * 6 + [(2, 6), (2, 6), (3, 5), (4, 4)]
    for y, (x0, x1) in enumerate(inner, start=1):
        if y >= h - 1:
            break
        for x in range(x0, x1 + 1):
            left = x < 4 or (x == 4 and y % 2 == 0)
            px[x, y] = a if left else mix(b, a, 0.35)
    for x in range(1, 8):
        px[x, 1] = mix(c, a, 0.3)
    px[4, 4] = c
    px[4, 5] = c
    px[3, 5] = c
    px[5, 5] = c
    px[4, 6] = c
    save(img, "style_" + sid)


def slot():
    w, h = 24, 24
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    rect(px, 1, 1, w - 2, h - 2, hexc("ffd27a", 40))
    for x in range(w):
        if (x // 2) % 2 == 0:
            px[x, 0] = hexc("ffd27a")
            px[x, h - 1] = hexc("ffd27a")
    for y in range(h):
        if (y // 2) % 2 == 0:
            px[0, y] = hexc("ffd27a")
            px[w - 1, y] = hexc("ffd27a")
    save(img, "slot")


def glow():
    """Smooth (not banded): it is drawn scaled up behind a turned card, with a linear filter."""
    w = h = 64
    img = Image.new("RGBA", (w, h), CLEAR)
    px = img.load()
    for y in range(h):
        for x in range(w):
            dx = max(0, abs(x - 31.5) - 16) / 16.0
            dy = max(0, abs(y - 31.5) - 16) / 16.0
            d = (dx * dx + dy * dy) ** 0.5
            a = max(0.0, 1.0 - d)
            px[x, y] = (255, 255, 255, int(round(a * a * 200)))
    img.save(os.path.join(OUT, "glow.png"))


def main():
    rec = json.load(open(os.path.join(ROOT, "data/deck/recruits.json")))
    for i, (r, c) in enumerate(RARITY.items()):
        card(r, c, i)
    ring("card_sel", "ffd27a", "b07a1e")
    ring("card_hover", "e8dcc0", "8c6532")
    well()
    plate()
    badge()
    slot()
    glow()
    for sid, S in rec["styles"].items():
        emblem(sid, S["colors"])
    print("wrote", len(os.listdir(OUT)), "files to", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
