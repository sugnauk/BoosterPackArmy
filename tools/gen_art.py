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
from PIL import Image, ImageDraw, ImageFilter
import math
import numpy as np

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
    # torso: two-tone cloth (shadow side at the back), belt with a buckle
    rect(d, bx - 1, by + 4, bx + 3, by + 8, col)
    rect(d, bx - 1, by + 5, bx - 1, by + 7, shade(col, 0.72))
    px(d, bx + 2, by + 4, shade(col, 1.25))
    rect(d, bx - 1, by + 8, bx + 3, by + 8, dark)  # belt
    px(d, bx + 1, by + 8, (230, 190, 70))
    px(d, bx + 3, by + 5, light)
    # boots
    if not mount:
        px(d, bx, 15, (70, 50, 36))
        px(d, bx + (3 if frame != 3 else 2), 15 if frame != 3 else 15, (70, 50, 36))
    # head: shaded jaw and a proper eye
    rect(d, bx, by, bx + 3, by + 3, skin)
    px(d, bx + 1, by + 3, shade(skin, 0.8))
    px(d, bx, by + 1, shade(skin, 0.85))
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
    elif helm == "tricorn":
        rect(d, bx - 2, by - 1, bx + 5, by - 1, (30, 25, 30)); rect(d, bx - 1, by - 3, bx + 3, by - 2, (30, 25, 30))
    elif helm == "bandana":
        rect(d, bx - 1, by - 1, bx + 3, by, (200, 40, 40)); px(d, bx - 2, by + 1, (200, 40, 40))
    elif helm == "morion":
        rect(d, bx - 2, by - 1, bx + 5, by - 1, (190, 190, 200)); rect(d, bx, by - 3, bx + 2, by - 2, (190, 190, 200)); px(d, bx + 1, by - 4, (190, 190, 200))
    elif helm == "feather":
        rect(d, bx - 1, by - 1, bx + 3, by, (240, 240, 230)); px(d, bx + 1, by - 3, (240, 240, 230)); px(d, bx + 2, by - 4, (30, 30, 30))
    elif helm == "crest":
        rect(d, bx - 1, by - 1, bx + 3, by + 1, (200, 170, 80)); rect(d, bx - 1, by - 3, bx + 2, by - 2, (200, 40, 40))
    elif helm == "tall":
        rect(d, bx - 1, by - 4, bx + 3, by, (235, 230, 220)); px(d, bx + 1, by - 5, (200, 160, 60))
    elif helm == "kabuto":
        rect(d, bx - 2, by - 1, bx + 4, by, (40, 30, 40)); px(d, bx + 1, by - 2, (230, 190, 60)); px(d, bx + 2, by - 3, (230, 190, 60))
    elif helm == "jingasa":
        rect(d, bx - 2, by - 1, bx + 5, by - 1, (60, 50, 40)); rect(d, bx, by - 2, bx + 2, by - 2, (60, 50, 40))
    elif helm == "skull":
        rect(d, bx, by, bx + 3, by + 3, (225, 220, 200)); px(d, bx + 2, by + 1, (20, 16, 24)); px(d, bx + 3, by + 1, (120, 255, 160))
    elif helm == "halo":
        rect(d, bx - 1, by - 1, bx + 3, by, (240, 235, 220)); rect(d, bx - 1, by - 3, bx + 4, by - 3, (255, 230, 120))
    elif helm == "topknot":
        rect(d, bx, by - 1, bx + 3, by - 1, (60, 40, 30)); px(d, bx + 1, by - 2, (60, 40, 30))
    elif helm == "bucket":
        rect(d, bx - 1, by - 1, bx + 3, by + 2, (215, 215, 220)); px(d, bx + 3, by + 1, (20, 16, 24)); px(d, bx + 1, by - 2, (20, 20, 20))
    elif helm == "turban":
        rect(d, bx - 1, by - 2, bx + 3, by, (240, 230, 200)); px(d, bx + 1, by - 3, (200, 60, 60))
    elif helm == "hat":
        rect(d, bx - 2, by - 1, bx + 5, by - 1, (90, 110, 70)); rect(d, bx, by - 2, bx + 3, by - 2, (90, 110, 70))
    elif helm == "combat":
        rect(d, bx - 2, by - 1, bx + 4, by, (90, 100, 60)); rect(d, bx - 1, by - 2, bx + 3, by - 2, (90, 100, 60))
    elif helm == "crown":
        rect(d, bx - 1, by - 1, bx + 3, by - 1, (240, 200, 70)); px(d, bx - 1, by - 2, (240, 200, 70)); px(d, bx + 1, by - 2, (240, 200, 70)); px(d, bx + 3, by - 2, (240, 200, 70))
    elif helm == "cloth":
        rect(d, bx - 1, by - 1, bx + 3, by + 1, (230, 210, 160)); rect(d, bx - 1, by + 1, bx - 1, by + 3, (230, 210, 160))
    if helm in ("full", "cap", "horn", "bucket", "morion", "kabuto", "combat"):
        px(d, bx, by - 1, (240, 240, 250))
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
    elif w == "gun":
        if frame == 5:
            rect(d, bx + 1, hy, 15, hy, (60, 55, 60)); px(d, 15, hy - 1, (255, 220, 120))
        else:
            rect(d, hx, hy - 4, hx, hy + 3, (70, 60, 60)); px(d, hx, hy + 4, wood)
    elif w in ("katana", "knife"):
        ln = 5 if w == "katana" else 2
        if frame == 5:
            rect(d, hx, hy, min(15, hx + ln), hy, (230, 235, 240))
        else:
            rect(d, hx, hy - ln, hx, hy, (230, 235, 240))
        px(d, hx, hy + 1, (40, 30, 30))
    elif w == "staff":
        rect(d, hx, by - 2, hx, 15, wood)
        orb = (140, 255, 190) if atk else (120, 200, 255)
        rect(d, hx - 1, by - 4, hx + 1, by - 2, orb)
    elif w == "banner":
        rect(d, hx, by - 4, hx, 15, wood)
        rect(d, hx + 1, by - 4, min(15, hx + 4), by - 1, col); px(d, min(15, hx + 4), by - 1, dark)
    elif w == "fist":
        ext = 2 if frame == 5 else (1 if frame == 4 else 0)
        rect(d, bx + 3, hy, min(15, hx + ext), hy, skin); px(d, min(15, hx + ext), hy - 1, shade(skin, 0.8))
    elif w == "club":
        if frame == 5:
            rect(d, hx, hy, min(15, hx + 3), hy + 1, wood)
        else:
            rect(d, hx, hy - 4, hx + 1, hy, wood); px(d, hx, hy + 1, shade(wood, 0.7))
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
    elif body == "crab":
        E(4, 10, 20, 19, c1)
        E(6, 11, 18, 15, shade(c1, 1.2))
        pinch = 2 if frame == 5 else 0
        E(16 + pinch, 6, 23 + pinch, 11, c1); E(1 - pinch, 6, 8 - pinch, 11, c1)
        R(18 + pinch, 5, 19 + pinch, 7, c2); R(4 - pinch, 5, 5 - pinch, 7, c2)
        px(d, int(11 * s) + lunge, int(9 * s) + bob, OUTLINE[:3]); px(d, int(14 * s) + lunge, int(9 * s) + bob, OUTLINE[:3])
        for i, lx in enumerate((5, 8, 15, 18)):
            off = (1 if (i % 2 == 0) == (frame == 2) else 0) if step else 0
            R(lx, 18, lx + 1, 21 + off, shade(c1, 0.7))
    elif body == "serpent":
        for k in range(5):
            ox = 1 + k * 3
            oy = 12 + int(2 * math.sin(k * 1.1 + frame * 0.8))
            E(ox, oy, ox + 6, oy + 6, c1 if k % 2 else shade(c1, 1.15))
            R(ox + 2, oy - 1, ox + 3, oy, c2)
        E(15, 4, 22, 11, c1)
        R(20, 8, 23, 9, c2)
        px(d, int(19 * s) + lunge, int(6 * s) + bob, c2)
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
        strip.paste(rim_shade(fr), (f * size, 0))
    save(strip, "units", tid + ".png")
    save(normal_map(strip), "units", tid + "_n.png")
    return size


def rim_shade(img):
    """Key light from the upper left: rim-light lit edges, shade the far side (REPLACED-style form)."""
    a = np.array(img).astype(np.float32)
    al = a[..., 3] > 0
    out = a.copy()
    h, w = al.shape
    dark = (a[..., 0] < 30) & (a[..., 1] < 30) & (a[..., 2] < 40)  # keep outlines
    for y in range(h):
        for x in range(w):
            if not al[y, x] or dark[y, x]:
                continue
            up = y == 0 or not al[y - 1, x] or dark[y - 1, x]
            left = x == 0 or not al[y, x - 1] or dark[y, x - 1]
            down = y == h - 1 or not al[y + 1, x] or dark[y + 1, x]
            right = x == w - 1 or not al[y, x + 1] or dark[y, x + 1]
            k = 1.0
            if up or left:
                k = 1.28
            elif down or right:
                k = 0.72
            k *= 1.0 - 0.18 * (y / max(1, h - 1))  # ground bounce is darker
            out[y, x, :3] = np.clip(a[y, x, :3] * k + (12 if (up and left) else 0), 0, 255)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def normal_map(img, strength=1.6):
    """Bevel-style normal map from alpha (OpenGL / Y-up), so Godot 2D lights wrap around sprites."""
    a = np.array(img).astype(np.float32)
    al = (a[..., 3] > 0).astype(np.float32)
    hgt = al.copy()
    cur = al.copy()
    for _ in range(3):
        nb = cur.copy()
        nb[1:, :] *= cur[:-1, :]
        nb[:-1, :] *= cur[1:, :]
        nb[:, 1:] *= cur[:, :-1]
        nb[:, :-1] *= cur[:, 1:]
        cur = nb
        hgt += cur
    pad = np.pad(hgt, 1, mode="edge")
    sm = sum(pad[1 + dy:1 + dy + hgt.shape[0], 1 + dx:1 + dx + hgt.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0
    p2 = np.pad(sm, 1, mode="edge")
    dx = p2[1:-1, 2:] - p2[1:-1, :-2]
    dy = p2[2:, 1:-1] - p2[:-2, 1:-1]
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([(nx / ln) * 0.5 + 0.5, (ny / ln) * 0.5 + 0.5, (nz / ln) * 0.5 + 0.5], -1) * 255
    out = np.concatenate([rgb, a[..., 3:4]], -1)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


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
    ("sand", (196, 178, 128), (176, 160, 112)),
    ("bridge", (120, 86, 52), (96, 68, 40)),
]


def tiles(th=16, out="tiles.png"):
    """Ground tiles. th=12 draws the foreshortened set used by the 3/4 camera (ground squashed to 75%)."""
    img = Image.new("RGBA", (16 * 4, th * len(TERRAINS)), (0, 0, 0, 255))
    p = img.load()
    for row, (name, a, b) in enumerate(TERRAINS):
        for v in range(4):
            rnd = random.Random(row * 31 + v)
            for y in range(th):
                for x in range(16):
                    c = a
                    r = rnd.random()
                    if r < 0.18:
                        c = b
                    elif r < 0.22:
                        c = shade(a, 1.12)
                    if name == "water" and (y + v * 3) % (6 * th // 16) == 0 and rnd.random() < 0.5:
                        c = shade(b, 1.25)
                    if name == "bridge":
                        c = a if (y % (4 * th // 16)) else shade(a, 0.6)
                        if x in (0, 15):
                            c = shade(a, 0.5)
                    # ordered dither toward a darker lower half: depth on flat ground
                    if name not in ("water", "bridge") and y > th * 0.6 and ((x + y) % 2 == 0) and rnd.random() < 0.35:
                        c = shade(c, 0.9)
                    p[v * 16 + x, row * th + y] = rgba(c)
            d = ImageDraw.Draw(img)
            # small details
            for _ in range(3):
                x = rnd.randrange(1, 15); y = rnd.randrange(1, th - 1)
                if name in ("marsh", "home", "steppe"):
                    px(d, v * 16 + x, row * th + y, shade(a, 1.3)); px(d, v * 16 + x, row * th + y - 1, shade(a, 1.2))
                elif name in ("frost", "crown_bone"):
                    px(d, v * 16 + x, row * th + y, shade(a, 0.85))
                elif name in ("kiln", "kiln_dark", "steppe_dirt", "path", "sand"):
                    px(d, v * 16 + x, row * th + y, shade(a, 0.7))
            if name == "marsh" and v == 3:  # a puddle catching the sky (flatter on the 3/4 ground)
                d.ellipse((v * 16 + 3, row * th + th * 6 // 16, v * 16 + 11, row * th + th * 10 // 16), fill=rgba((70, 100, 115)))
                px(d, v * 16 + 5, row * th + th * 7 // 16, (150, 180, 190))
    save(img, out)
    return [t[0] for t in TERRAINS]


# ---------------------------------------------------------------- props
def prop(name, w, h, fn):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fn(d, w, h)
    img = rim_shade(outline(img))
    save(img, "props", name + ".png")
    save(normal_map(img, 1.2), "props", name + "_n.png")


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
    for fac in ("marsh", "frost", "steppe", "kiln", "tide"):
        F = WORLD["factions"][fac]
        col, dark, light = F["color"], F["dark"], F["light"]

        def tent(d, w, h):
            d.polygon([(w // 2, 1), (1, h - 1), (w - 2, h - 1)], fill=rgba(col))
            d.polygon([(w // 2, 1), (w // 2, h - 1), (w - 2, h - 1)], fill=rgba(shade(col, 0.8)))
            d.polygon([(w // 2, 8), (w // 2 - 3, h - 1), (w // 2 + 3, h - 1)], fill=rgba((40, 28, 24)))
            rect(d, w // 2, 0, w // 2, 2, (100, 70, 45))
        prop_b(f"tent_{fac}", 24, 20, tent)

        def hut(d, w, h):
            wall = {"marsh": (130, 100, 70), "frost": (110, 80, 55), "steppe": (220, 200, 160), "kiln": (190, 110, 70), "tide": (170, 160, 140)}[fac]
            if fac == "steppe":  # yurt
                d.ellipse((2, 8, w - 3, h - 1), fill=rgba(wall))
                d.polygon([(w // 2, 2), (3, 14), (w - 4, 14)], fill=rgba(col))
                rect(d, w // 2 - 2, h - 8, w // 2 + 1, h - 1, (60, 40, 30))
                return
            if fac in ("marsh", "tide"):  # stilt house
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

        def landmark_f(d, w, h, col=col, light=light, fac=fac):
            rect(d, 6, 18, w - 7, h - 1, shade(col, 0.55))
            d.polygon([(w // 2, 0), (2, 19), (w - 3, 19)], fill=rgba(shade(col, 0.8)))
            rect(d, w // 2 - 3, h - 11, w // 2 + 2, h - 1, (50, 34, 26))
            for x in (10, w - 13):
                rect(d, x, 23, x + 2, 26, (255, 220, 120))
            emblem(d, fac, w // 2, 11, light)
        prop_b(f"landmark_{fac}", 48, 42, landmark_f)

        def house(d, w, h):
            wall = {"marsh": (150, 120, 85), "frost": (120, 90, 60), "steppe": (230, 210, 170), "kiln": (200, 120, 80), "tide": (190, 180, 160)}[fac]
            roof = {"marsh": (90, 120, 80), "frost": (70, 60, 55), "steppe": col, "kiln": (120, 60, 40), "tide": (60, 110, 140)}[fac]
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
    img = rim_shade(outline(img))
    save(img, "buildings", name + ".png")
    save(normal_map(img, 1.0), "buildings", name + "_n.png")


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
    tiles(12, "tiles_flat.png")
    props()
    buildings()
    cards()
    icons()
    portraits()
    extras()
    more_props()
    more_buildings()
    people()
    atmosphere()
    ground_shadow()
    more_icons()
    with open(os.path.join(OUT, "manifest.json"), "w") as f:
        json.dump({"unit_sizes": sizes, "terrains": names}, f, indent=1)
    print("generated", len(sizes), "unit strips")


# ---------------------------------------------------------------- round 2: portraits, extras, atmosphere
def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def portraits():
    """Lit card art: faction sky and ground, a moon or sun, light rays for epic+, the unit with rim light."""
    for tid, t in CARDS["types"].items():
        F = WORLD["factions"][t["faction"]]
        W, H = 50, 43
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        p = img.load()
        sky_top = shade(F["dark"], 0.6)
        sky_bot = lerp(F["dark"], F["color"], 0.7)
        ground = shade(F["dark"], 0.8)
        rar = t["rarity"]
        for y in range(H):
            for x in range(W):
                if y < 31:
                    c = lerp(sky_top, sky_bot, y / 30.0)
                    if ((x + y) % 2 == 0) and y % 3 == 0:
                        c = shade(c, 1.06)
                else:
                    c = lerp(ground, shade(ground, 0.55), (y - 31) / 12.0)
                    if (x * 7 + y * 3) % 11 == 0:
                        c = shade(c, 1.2)
                p[x, y] = rgba(c)
        d = ImageDraw.Draw(img)
        night = t.get("night", False)
        orb = (230, 235, 255) if night else (255, 225, 150)
        d.ellipse((36, 4, 44, 12), fill=rgba(orb))
        d.ellipse((34, 2, 46, 14), outline=rgba(shade(orb, 0.8)))
        if rar in ("epic", "legendary"):
            for k in range(5):  # god rays from the orb
                x0 = 40 - k * 9
                d.polygon([(40, 8), (x0 - 2, 31), (x0 + 3, 31)], fill=(255, 255, 230, 40))
        # silhouetted hills
        for x in range(W):
            hh = int(27 + 3 * math.sin(x * 0.25 + len(tid)) + 2 * math.sin(x * 0.7))
            for y in range(hh, 31):
                p[x, y] = rgba(shade(F["dark"], 0.5))
        unit = Image.open(os.path.join(OUT, "units", tid + ".png")).convert("RGBA")
        size = unit.size[1]
        fr = unit.crop((0, 0, size, size))
        k = 2 if size <= 16 else (1.5 if size <= 24 else 1.25)
        fr = fr.resize((int(size * k), int(size * k)), Image.NEAREST)
        if rar in ("rare", "epic", "legendary"):
            halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            hd = ImageDraw.Draw(halo)
            hd.ellipse((W // 2 - 16, 8, W // 2 + 16, 40), fill=rgba(WORLD["rarity_colors"][rar], 70))
            img = Image.alpha_composite(img, halo.filter(ImageFilter.GaussianBlur(3)))
        # shadow on the ground
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((W // 2 - fr.size[0] // 3, H - 6, W // 2 + fr.size[0] // 3, H - 2), fill=(0, 0, 0, 110))
        img = Image.alpha_composite(img, sh)
        img.alpha_composite(fr, (W // 2 - fr.size[0] // 2, H - 3 - fr.size[1]))
        # vignette
        v = np.array(img).astype(np.float32)
        yy, xx = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        v[..., :3] *= np.clip(1.15 - dist * 0.45, 0.55, 1.0)[..., None]
        save(Image.fromarray(v.clip(0, 255).astype(np.uint8), "RGBA"), "portraits", tid + ".png")


def extras():
    # rarity gems: a different SHAPE per rarity, so colour is never the only cue
    shapes = {
        "common": lambda d: d.ellipse((1, 1, 8, 8), fill=rgba(WORLD["rarity_colors"]["common"])),
        "uncommon": lambda d: d.polygon([(4.5, 0), (9, 4.5), (4.5, 9), (0, 4.5)], fill=rgba(WORLD["rarity_colors"]["uncommon"])),
        "rare": lambda d: d.polygon([(4.5, 0), (9, 9), (0, 9)], fill=rgba(WORLD["rarity_colors"]["rare"])),
        "epic": lambda d: d.polygon([(4.5, 0), (6, 3), (9, 3.5), (6.5, 6), (7.5, 9), (4.5, 7.5), (1.5, 9), (2.5, 6), (0, 3.5), (3, 3)], fill=rgba(WORLD["rarity_colors"]["epic"])),
        "legendary": lambda d: d.polygon([(0, 8), (0, 2), (2.5, 5), (4.5, 0), (6.5, 5), (9, 2), (9, 8)], fill=rgba(WORLD["rarity_colors"]["legendary"])),
    }
    for r, fn in shapes.items():
        img = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        fn(ImageDraw.Draw(img))
        save(outline(img), "cards", f"gem_{r}.png")
    # gilded frame
    img = Image.new("RGBA", (60, 84), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 59, 83), radius=4, fill=rgba((150, 110, 30)))
    d.rounded_rectangle((2, 2, 57, 81), radius=3, fill=rgba((235, 195, 80)))
    for x in range(4, 58, 3):
        px(d, x, 1, (255, 245, 200)); px(d, x, 82, (255, 245, 200))
    rect(d, 5, 5, 54, 47, (28, 26, 36))
    rect(d, 5, 50, 54, 78, (250, 238, 200))
    save(img, "cards", "frame_gilded.png")
    # scar overlay on card art
    img = Image.new("RGBA", (50, 43), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for k, (x0, y0) in enumerate(((8, 6), (14, 4), (36, 20))):
        d.line((x0, y0, x0 + 9, y0 + 12), fill=(150, 20, 20, 200), width=1)
        for t in range(0, 12, 3):
            px(d, x0 + t * 0.75 + 1, y0 + t - 1, (230, 200, 190))
    save(img, "cards", "scar.png")
    # "NEW!" stamp
    img = Image.new("RGBA", (30, 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 29, 13), radius=3, fill=rgba((210, 40, 40)), outline=rgba((255, 230, 200)))
    for i, col in enumerate([[1, 1, 1, 1, 1], [1, 1, 0, 0, 1], [1, 0, 1, 0, 1], [1, 0, 0, 1, 1], [1, 0, 0, 0, 1]]):
        pass
    save(img, "cards", "new_stamp.png")
    # wrapper overlays: condition and cursed / gold trim
    def wrap_overlay(name, fn):
        img = Image.new("RGBA", (72, 100), (0, 0, 0, 0))
        fn(ImageDraw.Draw(img))
        save(img, "packs", name + ".png")
    wrap_overlay("cond_torn", lambda d: (d.polygon([(50, 6), (70, 6), (70, 40), (62, 30), (58, 18)], fill=(18, 12, 16, 255)),
                                          d.line((48, 6, 58, 18, 62, 30, 70, 40), fill=rgba((180, 165, 130)), width=2)))
    def blood(d):
        rnd = random.Random(3)
        for _ in range(14):
            x = rnd.randrange(6, 66); y = rnd.randrange(10, 90); r = rnd.randrange(1, 5)
            d.ellipse((x, y, x + r, y + r), fill=(120, 10, 10, 200))
    wrap_overlay("cond_bloodied", blood)
    def dew(d):
        rnd = random.Random(9)
        for _ in range(22):
            x = rnd.randrange(6, 66); y = rnd.randrange(8, 92)
            d.point((x, y), fill=(210, 230, 255, 230)); d.point((x + 1, y), fill=(160, 190, 255, 160))
    wrap_overlay("cond_dew", dew)
    def gold(d):
        d.rectangle((2, 20, 69, 21), fill=rgba((240, 200, 80))); d.rectangle((2, 79, 69, 80), fill=rgba((240, 200, 80)))
        d.rectangle((2, 6, 3, 93), fill=rgba((240, 200, 80))); d.rectangle((68, 6, 69, 93), fill=rgba((240, 200, 80)))
    wrap_overlay("gold_trim", gold)
    # cursed wrapper (black wax, bone sigil) and legend / warlord wrappers
    for name, paper, band, seal, glyph in (("cursed", (70, 60, 70), (30, 20, 30), (20, 10, 20), (200, 40, 60)),
                                          ("warlord", (200, 180, 150), (120, 30, 30), (90, 20, 20), (240, 200, 120)),
                                          ("legend", (230, 210, 160), (200, 150, 50), (160, 100, 20), (255, 240, 180))):
        img = Image.new("RGBA", (72, 100), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        rect(d, 2, 6, 69, 93, paper)
        rnd = random.Random(len(name))
        for _ in range(40):
            x = rnd.randrange(4, 66); y = rnd.randrange(8, 90)
            d.line((x, y, x + rnd.randrange(3, 9), y + rnd.choice((-2, 2))), fill=rgba(shade(paper, 0.85)))
        for x in range(2, 70, 4):
            d.polygon([(x, 6), (x + 2, 1), (x + 4, 6)], fill=rgba(shade(paper, 0.8)))
            d.polygon([(x, 93), (x + 2, 98), (x + 4, 93)], fill=rgba(shade(paper, 0.8)))
        rect(d, 2, 22, 69, 26, band); rect(d, 2, 74, 69, 78, band)
        d.ellipse((20, 34, 51, 65), fill=rgba(shade(seal, 0.7))); d.ellipse((23, 37, 48, 62), fill=rgba(seal))
        if name == "cursed":
            d.ellipse((31, 42, 40, 51), fill=rgba(glyph)); rect(d, 33, 51, 38, 55, glyph)
            px(d, 33, 46, seal); px(d, 37, 46, seal)
        else:
            emblem(d, "crown", 36, 50, glyph)
        save(outline(img), "packs", f"wrapper_{name}.png")


def more_props():
    def tree_palm(d, w, h):
        d.line((8, h - 1, 9, 8), fill=rgba((120, 90, 60)), width=2)
        for ang in range(0, 360, 60):
            x = 9 + int(8 * math.cos(math.radians(ang))); y = 7 + int(4 * math.sin(math.radians(ang)))
            d.line((9, 7, x, y + 2), fill=rgba((60, 130, 80)), width=2)
    prop("tree_tide", 18, 24, tree_palm)
    prop("shell", 8, 6, lambda d, w, h: (d.ellipse((0, 1, 7, 5), fill=rgba((230, 200, 190))), px(d, 3, 2, (200, 150, 140))))

    def well(d, w, h):
        d.ellipse((2, h - 10, w - 3, h - 1), fill=rgba((120, 115, 110)))
        d.ellipse((5, h - 8, w - 6, h - 4), fill=rgba((30, 50, 70)))
        rect(d, 3, 4, 4, h - 6, (110, 80, 50)); rect(d, w - 5, 4, w - 4, h - 6, (110, 80, 50))
        d.polygon([(1, 5), (w // 2, 0), (w - 2, 5)], fill=rgba((140, 60, 50)))
    prop("well", 20, 22, well)

    def fort(d, w, h):
        rect(d, 2, 12, w - 3, h - 1, (110, 100, 90))
        for x in range(2, w - 2, 6):
            rect(d, x, 8, x + 3, 12, (120, 110, 100))
        rect(d, w // 2 - 4, h - 10, w // 2 + 3, h - 1, (40, 30, 25))
        rect(d, 6, 16, 8, 18, (255, 210, 120)); rect(d, w - 9, 16, w - 7, 18, (255, 210, 120))
        rect(d, w // 2, 0, w // 2, 8, (90, 70, 50)); d.polygon([(w // 2 + 1, 0), (w // 2 + 8, 2), (w // 2 + 1, 5)], fill=rgba((170, 50, 50)))
    prop("fort", 40, 32, fort)

    def bless_shrine(d, w, h):
        rect(d, 3, h - 4, w - 4, h - 1, (120, 120, 130))
        rect(d, w // 2 - 3, 6, w // 2 + 2, h - 4, (170, 170, 185))
        d.ellipse((w // 2 - 5, 0, w // 2 + 4, 9), fill=rgba((250, 230, 150)))
    prop("bless_shrine", 18, 24, bless_shrine)

    def caravan(d, w, h):
        rect(d, 4, 8, w - 8, h - 6, (150, 110, 70))
        d.polygon([(4, 9), (w // 2 - 2, 1), (w - 8, 9)], fill=rgba((220, 200, 160)))
        for x in (8, w - 12):
            d.ellipse((x - 3, h - 8, x + 3, h - 1), fill=rgba((70, 50, 35))); px(d, x, h - 5, (160, 130, 90))
        rect(d, w - 8, 12, w - 2, 13, (110, 80, 50))
        rect(d, 10, 12, 13, 15, (255, 220, 120))
    prop("caravan", 34, 24, caravan)

    def scrap(d, w, h):
        d.polygon([(1, 2), (w - 2, 0), (w - 1, h - 3), (2, h - 1)], fill=rgba((225, 205, 160)))
        d.line((3, 4, 8, 7, 11, 3), fill=rgba((150, 90, 60)))
        px(d, 9, 8, (200, 40, 40)); px(d, 10, 8, (200, 40, 40))
    prop("map_scrap", 13, 11, scrap)

    def lone(d, w, h):
        rect(d, w // 2, 2, w // 2, h - 1, (110, 80, 50))
        d.polygon([(w // 2 + 1, 2), (w - 1, 5), (w // 2 + 1, 9)], fill=rgba((255, 215, 90)))
        px(d, w // 2 + 3, 5, (255, 255, 230))
        d.ellipse((1, h - 4, w - 2, h - 1), fill=rgba((100, 90, 80)))
    prop("lone_leader", 12, 20, lone)

    def cursed_cache(d, w, h):
        d.ellipse((2, 9, 13, 15), fill=rgba((50, 40, 50)))
        d.ellipse((5, 4, 10, 10), fill=rgba((25, 15, 25)))
        px(d, 7, 6, (220, 40, 70)); px(d, 8, 7, (220, 40, 70))
    prop("cursed_cache", 16, 16, cursed_cache)

    def clue(d, w, h):
        d.ellipse((1, h - 6, w - 2, h - 1), fill=rgba((110, 95, 80)))
        d.line((3, h - 5, w - 4, 3), fill=rgba((240, 200, 90)), width=2)
        px(d, w - 4, 2, (255, 250, 200))
    prop("clue", 14, 14, clue)

    def lair(d, w, h):
        d.ellipse((0, 4, w - 1, h + 8), fill=rgba((80, 70, 75)))
        d.ellipse((8, 12, w - 9, h + 6), fill=rgba((10, 6, 12)))
        for x in (11, 16, 21):
            d.polygon([(x, 12), (x + 2, 16), (x + 4, 12)], fill=rgba((230, 220, 200)))
    prop("lair", 34, 24, lair)

    def warlord_tent(d, w, h):
        d.polygon([(w // 2, 2), (1, h - 1), (w - 2, h - 1)], fill=rgba((110, 30, 30)))
        d.polygon([(w // 2, 8), (w // 2 - 4, h - 1), (w // 2 + 4, h - 1)], fill=rgba((25, 10, 10)))
        rect(d, w // 2, 0, w // 2, 4, (90, 64, 40))
        d.ellipse((w // 2 - 4, 10, w // 2 + 3, 16), fill=rgba((230, 225, 215)))
        px(d, w // 2 - 2, 12, (20, 10, 10)); px(d, w // 2 + 1, 12, (20, 10, 10))
    prop("warlord_tent", 30, 24, warlord_tent)

    def foot(d, w, h):
        d.ellipse((0, 0, 2, 3), fill=(40, 30, 25, 150)); d.ellipse((3, 1, 5, 4), fill=(40, 30, 25, 150))
    img = Image.new("RGBA", (6, 5), (0, 0, 0, 0)); foot(ImageDraw.Draw(img), 6, 5); save(img, "props", "footprints.png")

    def made_camp(d, w, h):
        d.polygon([(6, 2), (0, h - 1), (12, h - 1)], fill=rgba((150, 130, 100)))
        d.polygon([(6, 6), (4, h - 1), (8, h - 1)], fill=rgba((40, 30, 25)))
    prop("made_camp", 13, 12, made_camp)


def more_buildings():
    def tavern(d, w, h):
        rect(d, 3, 14, w - 4, h - 1, (140, 100, 65)); d.polygon([(w // 2, 1), (0, 15), (w - 1, 15)], fill=rgba((110, 55, 40)))
        rect(d, w // 2 - 2, h - 9, w // 2 + 2, h - 1, (60, 40, 30))
        for x in (7, w - 10):
            rect(d, x, 18, x + 2, 20, (255, 210, 120))
        rect(d, w - 6, 10, w - 6, 18, (90, 70, 50)); rect(d, w - 9, 18, w - 3, 21, (200, 160, 60))
    prop_b("b_tavern", 38, 34, tavern)

    def infirmary(d, w, h):
        rect(d, 3, 13, w - 4, h - 1, (215, 205, 190)); d.polygon([(w // 2, 2), (0, 14), (w - 1, 14)], fill=rgba((120, 110, 100)))
        rect(d, w // 2 - 1, 17, w // 2 + 1, 25, (200, 40, 40)); rect(d, w // 2 - 4, 20, w // 2 + 4, 22, (200, 40, 40))
    prop_b("b_infirmary", 34, 32, infirmary)

    def watchtower(d, w, h):
        rect(d, 5, 10, 6, h - 1, (100, 75, 50)); rect(d, w - 7, 10, w - 6, h - 1, (100, 75, 50))
        d.line((5, h - 1, w - 6, 14), fill=rgba((90, 68, 45))); d.line((w - 6, h - 1, 5, 14), fill=rgba((90, 68, 45)))
        rect(d, 2, 6, w - 3, 11, (120, 90, 60)); d.polygon([(1, 6), (w // 2, 0), (w - 2, 6)], fill=rgba((110, 55, 40)))
        rect(d, w // 2 - 1, 7, w // 2 + 1, 9, (255, 220, 120))
    prop_b("b_watchtower", 18, 40, watchtower)

    def training(d, w, h):
        rect(d, 1, h - 3, w - 2, h - 1, (110, 85, 60))
        for x in (5, 16, 27):
            rect(d, x, 6, x + 1, h - 3, (120, 90, 55)); d.ellipse((x - 3, 4, x + 4, 11), fill=rgba((200, 170, 110)))
            d.ellipse((x - 1, 6, x + 2, 9), fill=rgba((180, 40, 40)))
    prop_b("b_training", 34, 24, training)

    def granary(d, w, h):
        d.ellipse((3, 6, w - 4, h - 1), fill=rgba((190, 150, 90))); d.polygon([(w // 2, 0), (1, 12), (w - 2, 12)], fill=rgba((150, 110, 60)))
        rect(d, w // 2 - 2, h - 8, w // 2 + 1, h - 1, (70, 50, 35))
    prop_b("b_granary", 26, 30, granary)

    def lantern_shrine(d, w, h):
        rect(d, 2, h - 4, w - 3, h - 1, (110, 110, 120))
        for x in (4, w - 6):
            rect(d, x, 8, x + 1, h - 4, (120, 90, 60))
        rect(d, 3, 6, w - 4, 8, (130, 50, 40))
        d.ellipse((w // 2 - 4, 10, w // 2 + 3, 18), fill=rgba((255, 200, 100)))
    prop_b("b_lantern_shrine", 22, 28, lantern_shrine)

    def statue(d, w, h):
        rect(d, 2, h - 6, w - 3, h - 1, (110, 110, 120))
        d.ellipse((w // 2 - 3, 2, w // 2 + 2, 8), fill=rgba((170, 170, 180)))
        rect(d, w // 2 - 4, 8, w // 2 + 3, h - 6, (160, 160, 170))
        rect(d, w // 2 + 4, 4, w // 2 + 4, h - 7, (150, 150, 160))
    prop_b("statue", 16, 30, statue)


def people():
    """Small figures for the village: elders, villagers and visitors (2 frames each)."""
    figs = {
        "elder": ((110, 90, 120), (200, 200, 205), True),
        "villager": ((150, 110, 70), (230, 190, 150), False),
        "trader": ((150, 60, 50), (230, 190, 150), False),
        "bard": ((60, 110, 150), (230, 190, 150), False),
        "refugee": ((110, 100, 90), (200, 160, 130), False),
    }
    for name, (robe, skin, staff) in figs.items():
        strip = Image.new("RGBA", (32, 16), (0, 0, 0, 0))
        for f in range(2):
            img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            b = f
            rect(d, 6, 7 + b, 9, 14, robe); rect(d, 5, 13, 10, 15, shade(robe, 0.8))
            rect(d, 6, 3 + b, 9, 6 + b, skin)
            if name == "elder":
                rect(d, 6, 6 + b, 9, 8 + b, (230, 230, 235))
            if staff:
                rect(d, 11, 3, 11, 15, (120, 90, 60))
            if name == "trader":
                rect(d, 2, 8 + b, 5, 12 + b, (200, 170, 100))
            if name == "bard":
                d.ellipse((10, 8 + b, 13, 12 + b), fill=rgba((180, 120, 60)))
            strip.paste(rim_shade(outline(img)), (f * 16, 0))
        save(strip, "people", name + ".png")


def atmosphere():
    # tileable fog noise (sum of wrapped sines), used by the drifting fog shader
    N = 128
    yy, xx = np.mgrid[0:N, 0:N] / N * 2 * math.pi
    rnd = random.Random(5)
    f = np.zeros((N, N))
    for k in range(7):
        a, b, ph = rnd.randint(1, 4), rnd.randint(1, 4), rnd.random() * 6.28
        f += np.sin(a * xx + b * yy + ph) / (k + 1)
    f = (f - f.min()) / (f.max() - f.min())
    img = Image.fromarray((f * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(2))
    save(img.convert("RGBA"), "fx", "fog_noise.png")
    # soft light shaft for fires and moonlight
    W, H = 32, 96
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p = img.load()
    for y in range(H):
        for x in range(W):
            spread = 4 + y * 0.12
            dx = abs(x - W / 2) / spread
            a = max(0.0, 1 - dx) * (1 - y / H) ** 0.6
            p[x, y] = (255, 230, 180, int(140 * a))
    save(img, "fx", "light_shaft.png")
    # foreground foliage silhouettes per territory (parallax depth layer)
    for fac in ("marsh", "frost", "steppe", "kiln", "tide", "crown"):
        img = Image.new("RGBA", (120, 70), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        dark = rgba(shade(WORLD["factions"][fac]["dark"], 0.35))
        rnd = random.Random(len(fac) * 7)
        if fac in ("frost",):
            for k in range(4):
                x = rnd.randrange(0, 110)
                for i in range(4):
                    d.polygon([(x + 10, 10 + i * 12), (x - 4 + i, 30 + i * 12), (x + 24 - i, 30 + i * 12)], fill=dark)
        elif fac in ("kiln", "crown"):
            for k in range(5):
                x = rnd.randrange(0, 110)
                d.rectangle((x, 20 + rnd.randrange(0, 20), x + 6, 70), fill=dark)
                d.line((x + 3, 30, x + 14, 18), fill=dark, width=3)
        else:
            for k in range(26):
                x = rnd.randrange(0, 120)
                top = rnd.randrange(8, 40)
                d.line((x, 70, x + rnd.randrange(-12, 12), top), fill=dark, width=rnd.choice((2, 3)))
                if fac == "tide":
                    d.ellipse((x - 8, top - 3, x + 8, top + 3), fill=dark)
        save(img, "fx", f"fg_{fac}.png")


def ground_shadow():
    """A soft contact shadow that lies on the ground under upright props (drawn flat by the 3/4 camera)."""
    img = Image.new("RGBA", (24, 10), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((0, 0, 23, 9), fill=(0, 0, 0, 120))
    save(img.filter(ImageFilter.GaussianBlur(1.2)), "fx", "shadow.png")


def more_icons():
    def ic(name, fn):
        img = Image.new("RGBA", (12, 12), (0, 0, 0, 0))
        fn(ImageDraw.Draw(img))
        save(outline(img), "icons", name + ".png")
    ic("morale", lambda d: (rect(d, 2, 1, 2, 10, (120, 90, 60)), d.polygon([(3, 1), (10, 3), (3, 6)], fill=rgba((240, 120, 80)))))
    ic("danger", lambda d: (d.polygon([(5, 0), (10, 10), (0, 10)], fill=rgba((220, 50, 40))), rect(d, 5, 3, 5, 6, (255, 240, 220)), px(d, 5, 8, (255, 240, 220))))
    ic("rain", lambda d: (d.ellipse((1, 1, 10, 6), fill=rgba((170, 180, 200))), [rect(d, x, 7, x, 9 + (x % 2), (110, 150, 230)) for x in (2, 5, 8)]))
    ic("snow", lambda d: [d.line(l, fill=rgba((230, 240, 255))) for l in ((5, 0, 5, 10), (0, 5, 10, 5), (1, 1, 9, 9), (1, 9, 9, 1))])
    ic("heat", lambda d: (d.ellipse((2, 2, 9, 9), fill=rgba((255, 150, 50))), d.ellipse((4, 4, 7, 7), fill=rgba((255, 230, 120)))))
    ic("fog", lambda d: [rect(d, 1 + (i % 2), 2 + i * 3, 9 + (i % 2), 3 + i * 3, (190, 190, 200)) for i in range(3)])
    ic("disk", lambda d: (rect(d, 1, 1, 10, 10, (80, 110, 160)), rect(d, 3, 1, 8, 4, (220, 220, 230)), rect(d, 3, 7, 8, 10, (40, 60, 90))))
    ic("home", lambda d: (d.polygon([(5, 0), (10, 5), (0, 5)], fill=rgba((200, 90, 60))), rect(d, 2, 5, 8, 10, (220, 200, 160)), rect(d, 4, 7, 6, 10, (90, 60, 40))))
    ic("eye", lambda d: (d.ellipse((0, 3, 10, 8), fill=rgba((230, 230, 230))), d.ellipse((3, 3, 7, 8), fill=rgba((60, 100, 160)))))
    ic("scroll", lambda d: (rect(d, 2, 1, 9, 10, (230, 210, 160)), [rect(d, 3, y, 8, y, (150, 120, 80)) for y in (3, 5, 7)]))
    ic("camp", lambda d: (d.polygon([(5, 1), (0, 10), (10, 10)], fill=rgba((180, 150, 110))), d.polygon([(5, 4), (4, 10), (6, 10)], fill=rgba((50, 35, 25)))))
    ic("trait", lambda d: (d.ellipse((1, 1, 10, 10), fill=rgba((150, 120, 200))), rect(d, 5, 3, 5, 8, (255, 255, 255))))


if __name__ == "__main__":
    main()
