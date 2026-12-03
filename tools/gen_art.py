#!/usr/bin/env python3
"""Generate original placeholder pixel art for Booster Pack Army.

All sprites are drawn procedurally from simple shapes with a 1px dark outline,
so the lit-pixel-art pipeline (nearest filtering, fixed pixel scale, 2D lights)
can be built and tuned before hand-made art replaces these files.

Writes the unit strips (assets/gen/units), the camp's tent and fire, icons, people and fx; the drawing
helpers are shared by the other tools/gen_*.py scripts.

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


# the unit strips in assets/gen/units: kind (soldier 16px, monster 24px, larger 32px), faction colours, look
UNIT_TYPES = {
    "reed_shield": {"kind": "soldier", "faction": "marsh", "look": {"weapon": "spear", "shield": True, "helm": "cap"}},
    "rain_bow": {"kind": "soldier", "faction": "marsh", "look": {"weapon": "bow", "shield": False, "helm": "hood"}},
    "mill_sling": {"kind": "soldier", "faction": "marsh", "look": {"weapon": "sling", "shield": False, "helm": "none"}},
    "bell_guard": {"kind": "soldier", "faction": "marsh", "look": {"weapon": "bell", "shield": True, "helm": "full"}},
    "bog_lurker": {"kind": "monster", "faction": "marsh", "look": {"body": "beast", "c1": [70, 110, 70], "c2": [40, 70, 50]}},
    "lantern_toad": {"kind": "monster", "faction": "marsh", "look": {"body": "toad", "c1": [90, 140, 80], "c2": [250, 210, 90]}},
    "raven_raider": {"kind": "soldier", "faction": "frost", "look": {"weapon": "sword", "shield": True, "helm": "horn"}},
    "pine_axe": {"kind": "soldier", "faction": "frost", "look": {"weapon": "axe", "shield": False, "helm": "cap"}},
    "hide_guard": {"kind": "soldier", "faction": "frost", "look": {"weapon": "spear", "shield": True, "helm": "fur"}},
    "drummer": {"kind": "soldier", "faction": "frost", "look": {"weapon": "drum", "shield": False, "helm": "fur"}},
    "dire_wolf": {"kind": "monster", "faction": "frost", "look": {"body": "beast", "c1": [150, 160, 175], "c2": [90, 95, 110]}},
    "frost_troll": {"kind": "monster", "faction": "frost", "look": {"body": "brute", "c1": [150, 190, 210], "c2": [80, 110, 140]}},
    "dust_scout": {"kind": "soldier", "faction": "steppe", "look": {"weapon": "banner", "shield": False, "helm": "hood"}},
    "horse_archer": {"kind": "soldier", "faction": "steppe", "look": {"weapon": "bow", "shield": False, "helm": "cap", "mount": True}},
    "camel_guard": {"kind": "soldier", "faction": "steppe", "look": {"weapon": "spear", "shield": True, "helm": "full"}},
    "kite_pennant": {"kind": "soldier", "faction": "steppe", "look": {"weapon": "banner", "shield": False, "helm": "full"}},
    "sky_hawk": {"kind": "monster", "faction": "steppe", "look": {"body": "bird", "c1": [170, 120, 70], "c2": [240, 220, 170]}},
    "thunder_herd": {"kind": "legend", "faction": "steppe", "look": {"body": "bison", "c1": [70, 60, 90], "c2": [130, 220, 255]}},
    "kiln_watch": {"kind": "soldier", "faction": "kiln", "look": {"weapon": "spear", "shield": True, "helm": "full"}},
    "glaze_sling": {"kind": "soldier", "faction": "kiln", "look": {"weapon": "sling", "shield": False, "helm": "cap"}},
    "banner_guard": {"kind": "soldier", "faction": "kiln", "look": {"weapon": "banner", "shield": True, "helm": "full"}},
    "jade_priest": {"kind": "soldier", "faction": "kiln", "look": {"weapon": "bell", "shield": False, "helm": "hood"}},
    "clay_golem": {"kind": "monster", "faction": "kiln", "look": {"body": "brute", "c1": [190, 110, 70], "c2": [120, 200, 160]}},
    "bronze_phoenix": {"kind": "legend", "faction": "kiln", "look": {"body": "phoenix", "c1": [220, 140, 50], "c2": [255, 230, 120]}},
    "net_caster": {"kind": "soldier", "faction": "tide", "look": {"weapon": "sling", "shield": False, "helm": "hood"}},
    "harpooner": {"kind": "soldier", "faction": "tide", "look": {"weapon": "spear", "shield": False, "helm": "cap"}},
    "reef_warden": {"kind": "soldier", "faction": "tide", "look": {"weapon": "spear", "shield": True, "helm": "full"}},
    "tide_singer": {"kind": "soldier", "faction": "tide", "look": {"weapon": "bell", "shield": False, "helm": "hood"}},
    "iron_crab": {"kind": "monster", "faction": "tide", "look": {"body": "crab", "c1": [200, 90, 70], "c2": [240, 200, 170]}},
    "deep_leviathan": {"kind": "legend", "faction": "tide", "look": {"body": "serpent", "c1": [40, 90, 130], "c2": [120, 230, 220]}},
}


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


# ---------------------------------------------------------------- terrain colours (used by tools/gen_ground.py)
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




def prop_b(name, w, h, fn):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fn(d, w, h)
    img = rim_shade(outline(img))
    save(img, "buildings", name + ".png")
    save(normal_map(img, 1.0), "buildings", name + "_n.png")


# ---------------------------------------------------------------- the camp (camp.gd's King tab)
def camp_tent():
    F = WORLD["factions"]["steppe"]
    col = F["color"]

    def tent(d, w, h):
        d.polygon([(w // 2, 1), (1, h - 1), (w - 2, h - 1)], fill=rgba(col))
        d.polygon([(w // 2, 1), (w // 2, h - 1), (w - 2, h - 1)], fill=rgba(shade(col, 0.8)))
        d.polygon([(w // 2, 8), (w // 2 - 3, h - 1), (w // 2 + 3, h - 1)], fill=rgba((40, 28, 24)))
        rect(d, w // 2, 0, w // 2, 2, (100, 70, 45))
    prop_b("tent_steppe", 24, 20, tent)


def campfire(name="campfire", size=16):
    """An animated 2-frame strip."""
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
    for tid, t in UNIT_TYPES.items():
        unit_strip(tid, t)
    camp_tent()
    campfire()
    icons()
    people()
    atmosphere()
    ground_shadow()
    more_icons()
    print("generated", len(UNIT_TYPES), "unit strips")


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
