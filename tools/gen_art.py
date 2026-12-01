#!/usr/bin/env python3
"""Generate original placeholder pixel art for Booster Pack Army.

All sprites are drawn procedurally from simple shapes with a 1px dark outline,
so the lit-pixel-art pipeline (nearest filtering, fixed pixel scale, 2D lights)
can be built and tuned before hand-made art replaces these files.

Usage: python3 tools/gen_art.py   (writes into assets/gen/)
"""
import json
import os
import random
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "gen")
OUTLINE = (20, 16, 24, 255)

with open(os.path.join(ROOT, "data", "cards.json")) as f:
    CARDS = json.load(f)
with open(os.path.join(ROOT, "data", "world.json")) as f:
    WORLD = json.load(f)


def rgba(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), a)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def save(img, *parts):
    path = os.path.join(OUT, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)


def outline(img):
    """Add a 1px dark outline around opaque pixels."""
    w, h = img.size
    src = img.load()
    out = img.copy()
    dst = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] != 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 0 and src[nx, ny] != OUTLINE:
                    dst[x, y] = OUTLINE
                    break
    return out


def px(d, x, y, c):
    d.point((x, y), fill=rgba(c))


def rect(d, x0, y0, x1, y1, c):
    d.rectangle((x0, y0, x1, y1), fill=rgba(c))


# ---------------------------------------------------------------- soldiers
SKINS = [(230, 190, 150), (200, 150, 110), (160, 110, 80), (110, 75, 55)]


def draw_soldier(look, fac, frame, seed):
    """16x16 humanoid facing right. frame: 0-1 idle, 2-3 walk, 4-5 attack, 6 hurt, 7 die."""
    rnd = random.Random(seed)
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = WORLD["factions"][fac]["color"]
    dark = WORLD["factions"][fac]["dark"]
    light = WORLD["factions"][fac]["light"]
    skin = SKINS[seed % len(SKINS)]
    metal = (170, 175, 185)
    wood = (120, 85, 50)
    bob = 1 if frame in (1, 3) else 0
    lean = -1 if frame == 6 else (1 if frame == 5 else 0)
    by = 4 + bob  # head top
    bx = 6 + lean
    mount = look.get("mount", False)
    if mount:
        # small horse under the rider
        hc = (130, 90, 60)
        legs = [(3, 15), (5, 15), (10, 15), (12, 15)] if frame not in (2, 3) else [(2, 15), (6, 15), (9, 15), (13, 15)]
        rect(d, 3, 11, 12, 13, hc)
        rect(d, 12, 8, 14, 11, hc)
        px(d, 14, 9, shade(hc, 0.6))
        for lx, ly in legs:
            rect(d, lx, 14, lx, ly, shade(hc, 0.7))
        by -= 3
    # legs
    if not mount:
        if frame in (2,):
            rect(d, bx, 12 + bob, bx, 15, dark); rect(d, bx + 3, 12 + bob, bx + 3, 14, dark)
        elif frame in (3,):
            rect(d, bx + 1, 12 + bob, bx + 1, 14, dark); rect(d, bx + 2, 12 + bob, bx + 2, 15, dark)
        else:
            rect(d, bx, 12 + bob, bx, 15, dark); rect(d, bx + 2, 12 + bob, bx + 2, 15, dark)
    # torso
    rect(d, bx - 1, by + 4, bx + 3, by + 8, col)
    rect(d, bx - 1, by + 8, bx + 3, by + 8, dark)  # belt
    px(d, bx + 3, by + 5, light)
    # head
    rect(d, bx, by, bx + 3, by + 3, skin)
    px(d, bx + 3, by + 1, OUTLINE[:3])  # eye
    helm = look.get("helm", "none")
    if helm == "cap":
        rect(d, bx - 1, by - 1, bx + 3, by, metal)
    elif helm == "full":
        rect(d, bx - 1, by - 1, bx + 3, by + 1, metal); px(d, bx + 3, by + 1, shade(metal, 0.6))
        px(d, bx + 1, by - 2, col)
    elif helm == "horn":
        rect(d, bx - 1, by - 1, bx + 3, by, metal); px(d, bx - 1, by - 2, light); px(d, bx + 3, by - 2, light)
    elif helm == "hood":
        rect(d, bx - 1, by - 1, bx + 3, by + 1, dark); rect(d, bx - 1, by, bx - 1, by + 4, dark)
    elif helm == "fur":
        rect(d, bx - 1, by - 1, bx + 4, by, (200, 190, 170)); px(d, bx, by - 2, (220, 210, 190))
    # weapon
    w = look.get("weapon", "spear")
    atk = frame in (4, 5)
    hx = bx + 4 + (2 if frame == 5 else 0)
    hy = by + 5
    if w == "spear":
        if frame == 5:
            rect(d, bx + 2, hy, 15, hy, wood); px(d, 15, hy - 1, metal); px(d, 15, hy, metal)
        else:
            top = by - 3 if frame != 4 else by - 1
            rect(d, hx, top, hx, 15, wood); px(d, hx, top - 1, metal)
    elif w == "sword":
        if frame == 5:
            rect(d, hx, hy, hx + 4 if hx + 4 < 16 else 15, hy, metal)
        else:
            rect(d, hx, hy - 4 if frame != 4 else hy - 5, hx, hy, metal)
        px(d, hx, hy + 1, wood)
    elif w == "axe":
        if frame == 5:
            rect(d, hx, hy, min(15, hx + 3), hy, wood); rect(d, min(15, hx + 3), hy - 2, min(15, hx + 3), hy + 1, metal)
        else:
            rect(d, hx, hy - 4, hx, hy + 1, wood); rect(d, hx + 1, hy - 4, hx + 2, hy - 2, metal)
    elif w == "bow":
        bxx = min(15, hx + (1 if atk else 0))
        for i in range(-3, 4):
            px(d, bxx + (1 if abs(i) < 2 else 0), hy + i, wood)
        rect(d, bxx - (1 if frame == 4 else 0), hy - 3, bxx - (1 if frame == 4 else 0), hy + 3, (230, 230, 210))
        if frame == 5:
            rect(d, bxx + 1, hy, 15, hy, (230, 230, 210))
    elif w == "sling":
        if frame == 4:
            px(d, hx - 1, hy - 4, wood); px(d, hx - 2, hy - 5, (150, 150, 150))
        elif frame == 5:
            rect(d, hx, hy - 1, min(15, hx + 2), hy - 1, wood); px(d, 15, hy - 2, (150, 150, 150))
        else:
            rect(d, hx, hy, hx, hy + 3, wood); px(d, hx, hy + 4, (150, 150, 150))
    elif w == "bell":
        rect(d, hx, hy - 2, hx, hy + 1, wood); rect(d, hx - 1 + (1 if atk else 0), hy + 2, hx + 1 + (1 if atk else 0), hy + 3, (230, 200, 90))
    elif w == "drum":
        rect(d, bx + 3, hy + 1, bx + 6, hy + 3, (170, 60, 50)); rect(d, bx + 3, hy + 1, bx + 6, hy + 1, (230, 220, 190))
        px(d, bx + 4 + (1 if atk else 0), hy - (1 if atk else 0), wood)
    elif w == "banner":
        rect(d, hx, by - 4, hx, 15, wood)
        rect(d, hx + 1, by - 4, min(15, hx + 4), by - 1, col); px(d, min(15, hx + 4), by - 1, dark)
    if look.get("shield", False):
        sx = bx - 2
        rect(d, sx, by + 4, sx + 1, by + 8, shade(col, 0.8)); px(d, sx, by + 6, light)
    img = outline(img)
    if frame == 6:
        img = tint(img, (255, 255, 255), 0.45)
    if frame == 7:
        img = img.rotate(90, expand=False)
        img = img.transform(img.size, Image.AFFINE, (1, 0, 0, 0, 1, -4))
        img = tint(img, (60, 60, 70), 0.35)
    return img


def tint(img, c, k):
    img = img.copy()
    p = img.load()
    for y in range(img.size[1]):
        for x in range(img.size[0]):
            r, g, b, a = p[x, y]
            if a:
                p[x, y] = (int(r + (c[0] - r) * k), int(g + (c[1] - g) * k), int(b + (c[2] - b) * k), a)
    return img


# ---------------------------------------------------------------- monsters
def draw_monster(look, size, frame, seed):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c1 = tuple(look["c1"]); c2 = tuple(look["c2"])
    body = look["body"]
    s = size / 24.0
    bob = 1 if frame in (1, 3) else 0
    lunge = 2 if frame == 5 else (-1 if frame in (4, 6) else 0)
    step = frame in (2, 3)

    def R(x0, y0, x1, y1, c):
        rect(d, int(x0 * s) + lunge, int(y0 * s) + bob, int(x1 * s) + lunge, int(y1 * s) + bob, c)

    def E(x0, y0, x1, y1, c):
        d.ellipse((int(x0 * s) + lunge, int(y0 * s) + bob, int(x1 * s) + lunge, int(y1 * s) + bob), fill=rgba(c))

    if body in ("beast", "bison"):
        E(3, 9, 18, 18, c1)
        R(5, 9, 16, 11, shade(c1, 1.15))
        E(15, 6, 22, 13, c1)  # head
        R(20, 10, 23, 12, c2 if body == "beast" else shade(c1, 0.7))  # snout
        px(d, int(19 * s) + lunge, int(8 * s) + bob, (255, 230, 120) if frame != 6 else (255, 255, 255))
        if body == "bison":
            R(14, 4, 15, 7, c2); R(20, 4, 21, 7, c2)  # horns glowing
            R(4, 8, 14, 9, c2)  # lightning mane
        else:
            R(15, 5, 16, 7, c1); R(18, 5, 19, 7, c1)  # ears
            R(0, 10, 3, 11, c1)  # tail
        for i, lx in enumerate((5, 8, 13, 16)):
            off = (1 if (i % 2 == 0) == (frame == 2) else 0) if step else 0
            R(lx, 17, lx + 1, 21 + off, shade(c1, 0.7))
    elif body == "toad":
        E(3, 9, 21, 21, c1)
        E(5, 14, 19, 21, shade(c1, 1.2))
        E(12, 6, 16, 10, c1); E(16, 6, 20, 10, c1)
        px(d, int(14 * s) + lunge, int(8 * s) + bob, OUTLINE[:3]); px(d, int(18 * s) + lunge, int(8 * s) + bob, OUTLINE[:3])
        R(10, 3, 10, 8, (110, 80, 50))
        E(8, 0, 12, 4, c2)  # lantern lure
    elif body == "brute":
        R(7, 7, 17, 17, c1)
        R(8, 2, 15, 7, shade(c1, 1.1))
        px(d, int(14 * s) + lunge, int(4 * s) + bob, c2)
        R(5, 8, 7, 16, shade(c1, 0.85)); R(17, 8, 19 + (3 if frame == 5 else 0), 16 - (4 if frame == 5 else 0), shade(c1, 0.85))
        R(8, 17, 10, 23 - (1 if frame == 2 else 0), shade(c1, 0.7)); R(14, 17, 16, 23 - (1 if frame == 3 else 0), shade(c1, 0.7))
        R(9, 10, 15, 12, c2)  # glowing seam / frost
    elif body in ("bird", "phoenix"):
        flap = frame % 2 == 0
        E(6, 9, 17, 16, c1)
        E(14, 6, 20, 11, c1)
        R(20, 8, 22, 9, c2)  # beak
        px(d, int(17 * s) + lunge, int(8 * s) + bob, OUTLINE[:3])
        if flap:
            d.polygon([(int(8 * s) + lunge, int(10 * s) + bob), (int(2 * s) + lunge, int(2 * s) + bob), (int(14 * s) + lunge, int(9 * s) + bob)], fill=rgba(shade(c1, 0.85)))
        else:
            d.polygon([(int(8 * s) + lunge, int(12 * s) + bob), (int(1 * s) + lunge, int(17 * s) + bob), (int(14 * s) + lunge, int(12 * s) + bob)], fill=rgba(shade(c1, 0.85)))
        R(1, 11, 6, 13, c2 if body == "phoenix" else shade(c1, 0.7))  # tail
        R(10, 16, 10, 19, (90, 70, 40)); R(13, 16, 13, 19, (90, 70, 40))
        if body == "phoenix":
            R(14, 3, 15, 6, c2); R(17, 2, 18, 5, c2)
    img = outline(img)
    if frame == 6:
        img = tint(img, (255, 255, 255), 0.45)
    if frame == 7:
        img = img.transpose(Image.FLIP_TOP_BOTTOM)
        img = tint(img, (60, 60, 70), 0.4)
    return img


def unit_strip(tid, t):
    kind = t["kind"]
    size = 16 if kind == "soldier" else (24 if kind == "monster" else 32)
    strip = Image.new("RGBA", (size * 8, size), (0, 0, 0, 0))
    seed = sum(ord(ch) for ch in tid)
    for f in range(8):
        if kind == "soldier":
            fr = draw_soldier(t["look"], t["faction"], f, seed)
        else:
            fr = draw_monster(t["look"], size, f, seed)
        strip.paste(fr, (f * size, 0))
    save(strip, "units", tid + ".png")
    return size


# ---------------------------------------------------------------- tiles
TERRAINS = [
    ("marsh", (62, 98, 64), (48, 80, 52)),
    ("water", (40, 70, 92), (52, 92, 118)),
    ("frost", (206, 218, 228), (180, 196, 212)),
    ("frost_rock", (120, 128, 140), (96, 104, 116)),
    ("steppe", (150, 140, 74), (128, 120, 60)),
    ("steppe_dirt", (150, 116, 76), (128, 96, 62)),
    ("kiln", (160, 92, 62), (136, 76, 52)),
    ("kiln_dark", (104, 66, 54), (86, 54, 46)),
    ("crown", (78, 66, 86), (62, 52, 70)),
    ("crown_bone", (110, 98, 110), (90, 80, 92)),
    ("home", (84, 108, 60), (70, 92, 50)),
    ("path", (122, 100, 70), (104, 86, 60)),
]


def tiles():
    img = Image.new("RGBA", (16 * 4, 16 * len(TERRAINS)), (0, 0, 0, 255))
    p = img.load()
    for row, (name, a, b) in enumerate(TERRAINS):
        for v in range(4):
            rnd = random.Random(row * 31 + v)
            for y in range(16):
                for x in range(16):
                    c = a
                    r = rnd.random()
                    if r < 0.18:
                        c = b
                    elif r < 0.22:
                        c = shade(a, 1.12)
                    if name == "water" and (y + v * 3) % 6 == 0 and rnd.random() < 0.5:
                        c = shade(b, 1.25)
                    p[v * 16 + x, row * 16 + y] = rgba(c)
            d = ImageDraw.Draw(img)
            # small details
            for _ in range(3):
                x = rnd.randrange(1, 15); y = rnd.randrange(1, 15)
                if name in ("marsh", "home", "steppe"):
                    px(d, v * 16 + x, row * 16 + y, shade(a, 1.3)); px(d, v * 16 + x, row * 16 + y - 1, shade(a, 1.2))
                elif name in ("frost", "crown_bone"):
                    px(d, v * 16 + x, row * 16 + y, shade(a, 0.85))
                elif name in ("kiln", "kiln_dark", "steppe_dirt", "path"):
                    px(d, v * 16 + x, row * 16 + y, shade(a, 0.7))
    save(img, "tiles.png")
    return [t[0] for t in TERRAINS]


# ---------------------------------------------------------------- props
def prop(name, w, h, fn):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fn(d, w, h)
    save(outline(img), "props", name + ".png")


def tree_round(c, trunk=(90, 64, 40)):
    def f(d, w, h):
        rect(d, w // 2 - 1, h - 8, w // 2, h - 1, trunk)
        d.ellipse((1, 1, w - 2, h - 6), fill=rgba(c))
        d.ellipse((3, 2, w - 6, h - 12), fill=rgba(shade(c, 1.2)))
    return f


def pine(c, snow=False):
    def f(d, w, h):
        rect(d, w // 2 - 1, h - 5, w // 2, h - 1, (80, 58, 40))
        for i in range(3):
            y0 = 1 + i * 6
            d.polygon([(w // 2, y0), (2 + i, y0 + 10), (w - 3 - i, y0 + 10)], fill=rgba(c))
            if snow:
                d.line((w // 2 - 2, y0 + 4, w // 2 + 2, y0 + 4), fill=rgba((240, 245, 250)))
    return f


def props():
    prop("tree_marsh", 16, 24, tree_round((60, 110, 70)))
    prop("tree_frost", 16, 24, pine((50, 90, 80), snow=True))
    prop("tree_steppe", 14, 16, tree_round((150, 150, 70), (110, 80, 50)))
    prop("tree_kiln", 14, 22, lambda d, w, h: (rect(d, 6, 4, 8, h - 1, (110, 70, 55)), rect(d, 3, 6, 6, 7, (110, 70, 55)), rect(d, 8, 9, 11, 10, (110, 70, 55)), px(d, 3, 5, (120, 200, 160))))
    prop("tree_crown", 12, 20, lambda d, w, h: (rect(d, 4, 2, 7, h - 1, (60, 50, 70)), rect(d, 3, 1, 8, 2, (200, 150, 255))))
    prop("rock", 14, 10, lambda d, w, h: (d.ellipse((0, 1, 13, 9), fill=rgba((120, 120, 128))), d.ellipse((2, 1, 9, 5), fill=rgba((150, 150, 158)))))
    prop("reeds", 10, 12, lambda d, w, h: [rect(d, x, 2 + (x % 3), x, h - 1, (90, 130, 70)) for x in (1, 3, 5, 7)])
    prop("bones", 12, 8, lambda d, w, h: (rect(d, 1, 4, 10, 5, (220, 210, 200)), px(d, 1, 3, (220, 210, 200)), px(d, 10, 6, (220, 210, 200))))

    def bush(full):
        def f(d, w, h):
            d.ellipse((0, 2, w - 1, h - 1), fill=rgba((60, 110, 60)))
            d.ellipse((2, 2, w - 4, h - 5), fill=rgba((80, 140, 70)))
            if full:
                for (x, y) in ((3, 5), (8, 4), (6, 8), (10, 8)):
                    px(d, x, y, (220, 50, 70))
        return f
    prop("bush", 14, 12, bush(True))
    prop("bush_empty", 14, 12, bush(False))

    def ruin(d, w, h):
        rect(d, 2, 6, 7, h - 1, (150, 145, 135)); rect(d, 2, 4, 8, 6, (170, 165, 155))
        rect(d, w - 9, 12, w - 4, h - 1, (150, 145, 135)); rect(d, w - 10, 10, w - 3, 12, (170, 165, 155))
        rect(d, 0, h - 4, w - 1, h - 1, (120, 115, 108))
        rect(d, 11, h - 7, 18, h - 4, (130, 125, 118))
    prop("ruin", 32, 28, ruin)

    def shrine(d, w, h):
        rect(d, 4, h - 5, w - 5, h - 1, (110, 105, 115))
        rect(d, 10, 6, w - 11, h - 5, (140, 135, 150))
        d.polygon([(w // 2, 0), (8, 8), (w - 9, 8)], fill=rgba((120, 90, 160)))
        px(d, w // 2, 12, (230, 200, 255))
    prop("shrine", 28, 28, shrine)

    def enemy_tent(d, w, h):
        d.polygon([(w // 2, 2), (1, h - 1), (w - 2, h - 1)], fill=rgba((150, 50, 50)))
        d.polygon([(w // 2, 6), (w // 2 - 3, h - 1), (w // 2 + 3, h - 1)], fill=rgba((40, 20, 20)))
        rect(d, w // 2, 0, w // 2, 3, (90, 64, 40))
    prop("enemy_tent", 22, 18, enemy_tent)

    def signpost(d, w, h):
        rect(d, 6, 4, 7, h - 1, (110, 80, 50))
        rect(d, 1, 4, 13, 8, (150, 115, 70)); px(d, 13, 6, (150, 115, 70))
        rect(d, 2, 10, 11, 13, (150, 115, 70))
    prop("signpost", 15, 22, signpost)

    # animated 2-frame strips
    def fire_strip(name, size):
        strip = Image.new("RGBA", (size * 2, size), (0, 0, 0, 0))
        for f in range(2):
            img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            s = size / 16
            for i, x in enumerate((3, 6, 9, 12)):
                rect(d, int(x * s) - 1, int(13 * s), int(x * s) + int(s), int(14 * s), (100, 70, 45))
            h1 = 6 if f == 0 else 8
            d.polygon([(int(8 * s), int((13 - h1) * s)), (int(4 * s), int(13 * s)), (int(12 * s), int(13 * s))], fill=rgba((240, 120, 40)))
            d.polygon([(int((8 - f) * s), int((13 - h1 + 3) * s)), (int(6 * s), int(13 * s)), (int(10 * s), int(13 * s))], fill=rgba((255, 220, 90)))
            strip.paste(outline(img), (f * size, 0))
        save(strip, "props", name + ".png")
    fire_strip("campfire", 16)
    fire_strip("bigfire", 24)

    def cache_strip(name, glow):
        strip = Image.new("RGBA", (32, 16), (0, 0, 0, 0))
        for f in range(2):
            img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.ellipse((2, 9, 13, 15), fill=rgba((110, 85, 60)))
            d.ellipse((4, 9, 11, 12), fill=rgba((135, 105, 75)))
            img = outline(img)
            d = ImageDraw.Draw(img)
            pts = [(7, 3), (11, 6), (4, 7)] if f == 0 else [(9, 2), (5, 5), (12, 8)]
            for (x, y) in pts:
                px(d, x, y, glow); px(d, x - 1, y, shade(glow, 0.7)); px(d, x + 1, y, shade(glow, 0.7)); px(d, x, y - 1, shade(glow, 0.7)); px(d, x, y + 1, shade(glow, 0.7))
            strip.paste(img, (f * 16, 0))
        save(strip, "props", name + ".png")
    cache_strip("cache", (255, 240, 170))
    cache_strip("cache_night", (150, 200, 255))

    # pack lying on the ground (ruin / reward)
    def ground_pack(d, w, h):
        rect(d, 2, 1, w - 3, h - 2, (225, 215, 190)); rect(d, 2, 1, w - 3, 2, (200, 190, 165))
        d.ellipse((4, 4, w - 5, h - 5), fill=rgba((180, 50, 50)))
    prop("ground_pack", 12, 15, ground_pack)


# ---------------------------------------------------------------- village buildings
def buildings():
    for fac in ("marsh", "frost", "steppe", "kiln"):
        F = WORLD["factions"][fac]
        col, dark, light = F["color"], F["dark"], F["light"]

        def tent(d, w, h):
            d.polygon([(w // 2, 1), (1, h - 1), (w - 2, h - 1)], fill=rgba(col))
            d.polygon([(w // 2, 1), (w // 2, h - 1), (w - 2, h - 1)], fill=rgba(shade(col, 0.8)))
            d.polygon([(w // 2, 8), (w // 2 - 3, h - 1), (w // 2 + 3, h - 1)], fill=rgba((40, 28, 24)))
            rect(d, w // 2, 0, w // 2, 2, (100, 70, 45))
        prop_b(f"tent_{fac}", 24, 20, tent)

        def hut(d, w, h):
            wall = {"marsh": (130, 100, 70), "frost": (110, 80, 55), "steppe": (220, 200, 160), "kiln": (190, 110, 70)}[fac]
            if fac == "steppe":  # yurt
                d.ellipse((2, 8, w - 3, h - 1), fill=rgba(wall))
                d.polygon([(w // 2, 2), (3, 14), (w - 4, 14)], fill=rgba(col))
                rect(d, w // 2 - 2, h - 8, w // 2 + 1, h - 1, (60, 40, 30))
                return
            if fac == "marsh":  # stilt house
                for x in (5, w - 6):
                    rect(d, x, h - 7, x + 1, h - 1, (90, 64, 40))
                rect(d, 3, 10, w - 4, h - 7, wall)
                d.polygon([(w // 2, 1), (0, 11), (w - 1, 11)], fill=rgba((150, 140, 80)))
            else:
                rect(d, 3, 11, w - 4, h - 1, wall)
                d.polygon([(w // 2, 1), (0, 12), (w - 1, 12)], fill=rgba(dark if fac == "kiln" else (120, 100, 70)))
            rect(d, w // 2 - 2, h - 8, w // 2 + 1, h - 1 if fac != "marsh" else h - 7, (60, 40, 30))
            rect(d, 6, 14, 8, 16, (255, 210, 120))
        prop_b(f"hut_{fac}", 30, 28, hut)

        def house(d, w, h):
            wall = {"marsh": (150, 120, 85), "frost": (120, 90, 60), "steppe": (230, 210, 170), "kiln": (200, 120, 80)}[fac]
            roof = {"marsh": (90, 120, 80), "frost": (70, 60, 55), "steppe": col, "kiln": (120, 60, 40)}[fac]
            if fac == "frost":  # longhouse
                rect(d, 2, 14, w - 3, h - 1, wall)
                d.polygon([(4, 3), (w - 5, 3), (w - 1, 15), (0, 15)], fill=rgba(roof))
                px(d, 3, 1, light); px(d, w - 4, 1, light)
            else:
                rect(d, 4, 14, w - 5, h - 1, wall)
                d.polygon([(w // 2, 1), (0, 15), (w - 1, 15)], fill=rgba(roof))
            rect(d, w // 2 - 2, h - 9, w // 2 + 2, h - 1, (60, 40, 30))
            for x in (7, w - 10):
                rect(d, x, 18, x + 2, 20, (255, 210, 120))
            rect(d, w - 9, 4, w - 7, 9, (90, 80, 75))
        prop_b(f"house_{fac}", 40, 36, house)

    def landmark(d, w, h):
        rect(d, 4, 16, w - 5, h - 1, (170, 150, 120))
        d.polygon([(w // 2, 0), (1, 17), (w - 2, 17)], fill=rgba((150, 60, 60)))
        rect(d, w // 2 - 3, h - 11, w // 2 + 2, h - 1, (60, 40, 30))
        for x in (8, w - 11):
            rect(d, x, 21, x + 2, 24, (255, 220, 120))
        rect(d, w // 2, 0, w // 2, 0, (255, 220, 90))
        px(d, w // 2, 6, (255, 220, 90)); rect(d, w // 2 - 1, 7, w // 2 + 1, 9, (255, 220, 90))
    prop_b("landmark", 48, 40, landmark)

    def abandoned(d, w, h):
        rect(d, 3, h - 8, 9, h - 1, (90, 80, 70)); rect(d, w - 10, h - 6, w - 4, h - 1, (90, 80, 70))
        d.line((4, h - 9, w - 6, h - 13), fill=rgba((80, 60, 45)), width=2)
    prop_b("abandoned", 28, 18, abandoned)

    def palisade(d, w, h):
        for x in range(0, w, 4):
            rect(d, x, 3 + (x % 8 == 0), x + 2, h - 1, (120, 85, 50))
            px(d, x + 1, 2 + (x % 8 == 0), (120, 85, 50))
        rect(d, 0, h - 8, w - 1, h - 7, (90, 64, 40))
    prop_b("palisade", 16, 22, palisade)

    def memorial(d, w, h):
        d.ellipse((1, h - 6, w - 2, h - 1), fill=rgba((80, 90, 60)))
        rect(d, 5, 4, w - 6, h - 3, (140, 140, 150)); d.ellipse((5, 0, w - 6, 8), fill=rgba((140, 140, 150)))
        for y in (8, 11, 14):
            rect(d, 8, y, w - 9, y, (90, 90, 100))
    prop_b("memorial", 20, 24, memorial)

    def storehouse(d, w, h):
        rect(d, 3, 12, w - 4, h - 1, (130, 95, 60))
        d.polygon([(w // 2, 1), (0, 13), (w - 1, 13)], fill=rgba((100, 70, 45)))
        rect(d, w // 2 - 4, h - 10, w // 2 + 3, h - 1, (80, 55, 35))
        d.line((w // 2 - 4, h - 10, w // 2 + 3, h - 1), fill=rgba((60, 40, 25)))
        rect(d, 5, h - 5, 9, h - 1, (225, 215, 190)); px(d, 7, h - 3, (180, 50, 50))
    prop_b("storehouse", 34, 30, storehouse)

    def bedroll(d, w, h):
        rect(d, 1, 2, w - 2, h - 2, (140, 100, 70)); rect(d, 1, 2, 4, h - 2, (200, 190, 160))
    prop_b("bedroll", 14, 7, bedroll)


def prop_b(name, w, h, fn):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fn(d, w, h)
    save(outline(img), "buildings", name + ".png")


# ---------------------------------------------------------------- cards & packs
def cards():
    for rar, c in WORLD["rarity_colors"].items():
        img = Image.new("RGBA", (60, 84), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((0, 0, 59, 83), radius=4, fill=rgba(shade(c, 0.55)))
        d.rounded_rectangle((2, 2, 57, 81), radius=3, fill=rgba(c))
        rect(d, 5, 5, 54, 47, (28, 26, 36))  # art window
        rect(d, 5, 50, 54, 78, (238, 228, 205))  # text box
        rect(d, 5, 48, 54, 48, shade(c, 0.6))
        if rar in ("epic", "legendary"):
            for x in range(8, 52, 6):
                px(d, x, 3, (255, 255, 255))
        save(img, "cards", f"frame_{rar}.png")
    img = Image.new("RGBA", (60, 84), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 59, 83), radius=4, fill=rgba((60, 40, 40)))
    d.rounded_rectangle((3, 3, 56, 80), radius=3, fill=rgba((110, 50, 45)))
    for y in range(6, 80, 6):
        for x in range(6 + (y % 12) // 2, 56, 6):
            px(d, x, y, (140, 70, 60))
    d.ellipse((18, 30, 41, 53), fill=rgba((200, 160, 80)))
    d.ellipse((22, 34, 37, 49), fill=rgba((150, 50, 40)))
    rect(d, 28, 38, 31, 45, (230, 200, 120))
    save(img, "cards", "back.png")

    for fac, F in WORLD["factions"].items():
        img = Image.new("RGBA", (72, 100), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        paper = (226, 214, 186)
        rect(d, 2, 6, 69, 93, paper)
        rnd = random.Random(len(fac))
        for _ in range(40):  # wax-paper crinkles
            x = rnd.randrange(4, 66); y = rnd.randrange(8, 90); l = rnd.randrange(3, 9)
            d.line((x, y, x + l, y + rnd.choice((-2, -1, 1, 2))), fill=rgba(shade(paper, 0.9)))
        for x in range(2, 70, 4):  # crimped ends
            d.polygon([(x, 6), (x + 2, 1), (x + 4, 6)], fill=rgba(shade(paper, 0.85)))
            d.polygon([(x, 93), (x + 2, 98), (x + 4, 93)], fill=rgba(shade(paper, 0.85)))
        rect(d, 2, 22, 69, 26, F["color"]); rect(d, 2, 74, 69, 78, F["color"])
        d.ellipse((20, 34, 51, 65), fill=rgba(shade(F["color"], 0.7)))
        d.ellipse((23, 37, 48, 62), fill=rgba(F["color"]))
        emblem(d, fac, 36, 50, F["light"])
        save(outline(img), "packs", f"wrapper_{fac}.png")


def emblem(d, fac, cx, cy, c):
    if fac == "marsh":
        for i in range(-6, 7, 3):
            d.line((cx + i, cy + 7, cx + i // 2, cy - 7), fill=rgba(c))
    elif fac == "frost":
        d.line((cx - 7, cy, cx + 7, cy), fill=rgba(c)); d.line((cx, cy - 7, cx, cy + 7), fill=rgba(c))
        d.line((cx - 5, cy - 5, cx + 5, cy + 5), fill=rgba(c)); d.line((cx - 5, cy + 5, cx + 5, cy - 5), fill=rgba(c))
    elif fac == "steppe":
        d.polygon([(cx - 8, cy + 2), (cx, cy - 6), (cx + 8, cy + 2), (cx, cy - 1)], fill=rgba(c))
    elif fac == "kiln":
        d.rectangle((cx - 5, cy - 6, cx + 5, cy + 6), outline=rgba(c)); d.rectangle((cx - 2, cy - 3, cx + 2, cy + 3), fill=rgba(c))
    else:
        d.polygon([(cx - 8, cy + 5), (cx - 8, cy - 4), (cx - 4, cy), (cx, cy - 7), (cx + 4, cy), (cx + 8, cy - 4), (cx + 8, cy + 5)], fill=rgba(c))


# ---------------------------------------------------------------- icons
def icons():
    def ic(name, fn):
        img = Image.new("RGBA", (12, 12), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        fn(d)
        save(outline(img), "icons", name + ".png")
    ic("ration", lambda d: (d.ellipse((1, 3, 10, 10), fill=rgba((200, 150, 80))), rect(d, 3, 5, 8, 5, (230, 190, 120))))
    ic("pack", lambda d: (rect(d, 2, 1, 9, 10, (226, 214, 186)), d.ellipse((3, 3, 8, 8), fill=rgba((180, 50, 50)))))
    ic("crown", lambda d: d.polygon([(1, 9), (1, 3), (4, 6), (6, 2), (8, 6), (10, 3), (10, 9)], fill=rgba((255, 210, 60))))
    ic("sword", lambda d: (d.line((2, 9, 9, 2), fill=rgba((210, 215, 225)), width=2), rect(d, 2, 7, 4, 9, (120, 85, 50))))
    ic("heart", lambda d: (d.ellipse((1, 2, 6, 7), fill=rgba((220, 60, 70))), d.ellipse((5, 2, 10, 7), fill=rgba((220, 60, 70))), d.polygon([(1, 5), (10, 5), (5, 10)], fill=rgba((220, 60, 70)))))
    ic("shield", lambda d: d.polygon([(2, 2), (9, 2), (9, 6), (5, 10), (2, 6)], fill=rgba((120, 160, 220))))
    ic("star", lambda d: d.polygon([(5, 1), (7, 4), (10, 4), (8, 7), (9, 10), (5, 8), (2, 10), (3, 7), (1, 4), (4, 4)], fill=rgba((255, 220, 90))))
    ic("skull", lambda d: (d.ellipse((2, 1, 9, 8), fill=rgba((230, 225, 215))), rect(d, 4, 8, 7, 10, (230, 225, 215)), px(d, 4, 5, (20, 16, 24)), px(d, 7, 5, (20, 16, 24))))
    ic("moon", lambda d: (d.ellipse((1, 1, 10, 10), fill=rgba((210, 220, 255))), d.ellipse((4, 0, 12, 8), fill=(0, 0, 0, 0))))
    ic("sun", lambda d: (d.ellipse((3, 3, 8, 8), fill=rgba((255, 210, 80))), [px(d, x, y, (255, 210, 80)) for x, y in ((5, 0), (5, 11), (0, 5), (11, 5), (1, 1), (10, 10), (1, 10), (10, 1))]))
    ic("armor", lambda d: (rect(d, 2, 2, 9, 9, (150, 155, 165)), rect(d, 4, 4, 7, 7, (190, 195, 205))))


def main():
    os.makedirs(OUT, exist_ok=True)
    sizes = {}
    for tid, t in CARDS["types"].items():
        sizes[tid] = unit_strip(tid, t)
    names = tiles()
    props()
    buildings()
    cards()
    icons()
    with open(os.path.join(OUT, "manifest.json"), "w") as f:
        json.dump({"unit_sizes": sizes, "terrains": names}, f, indent=1)
    print("generated", len(sizes), "unit strips")


if __name__ == "__main__":
    main()
