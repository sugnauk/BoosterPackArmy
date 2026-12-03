#!/usr/bin/env python3
"""Every booster pack's art, in one family: a sealed foil pouch (crimped, serrated seals with a tear-here notch and a
perforation, metallic foil with pillow shading, bold diagonal holo bands and hard specular streaks, a 1px dark
outline), the game's "BPA" wordmark, a title plate, and an art frame where the pack's hero stands as a big backlit
silhouette against a sunburst in the pack's colour, a corner badge (rarity gem, or a skull for a boss) and a label.

Deck packs are 84 x 128 and come as layers, so the pack opening can tilt them at different depths:
  <id>_back.png   the pouch and everything printed on it, the glow inside the frame
  <id>_pop.png    the hero's silhouette (its top may break out over the frame)
  <id>.png        both together (previews, shop tiles)
  - era packs   age_1 .. age_9: one per campaign age, the age's colour and hero
  - boss packs  boss_<wave>: the boss's silhouette, black-red-gold foil, a red glow, a skull badge, a BOSS label
  - shop packs  shop_<kind>: one per war-camp shop kind (data/deck/recruits.json names them as its "wrap");
                elite and mythic get extra holo and sparkle
The older views (village, expedition, action boosters) load 72 x 100 single images, made here in the same family:
wrapper_<faction|cursed|warlord|legend>.png, booster_<tier>.png, and their overlays cond_<torn|bloodied|dew>.png and
gold_trim.png.

Heroes are vector shapes (sil_figures), drawn at 4x and cut back to size with a hard alpha threshold (crisp pixels).
Usage: python3 tools/gen_packs.py [id ...]      (everything, or just these ids; packs.json is always rewritten)
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "gen", "packs")
STRIP = 11  # the top rows of a deck pack that tear off in the opening (pack_opening.gd)

# a pack's colours: base, light, dark, accent (the frame's metal and neon)
FOILS = {
    "amber": ((176, 116, 40), (250, 206, 120), (70, 40, 12), (255, 226, 150)),
    "bronze": ((150, 92, 52), (232, 170, 112), (58, 30, 16), (255, 214, 150)),
    "jade": ((30, 126, 104), (120, 226, 190), (8, 46, 40), (200, 255, 230)),
    "sapphire": ((40, 70, 160), (130, 170, 250), (12, 20, 64), (210, 226, 255)),
    "ocean": ((24, 96, 140), (110, 200, 236), (8, 34, 58), (190, 240, 255)),
    "scarlet": ((176, 36, 52), (250, 120, 120), (64, 10, 22), (255, 220, 200)),
    "khaki": ((110, 112, 56), (196, 196, 120), (40, 42, 18), (240, 236, 180)),
    "steel": ((70, 96, 116), (150, 220, 240), (20, 30, 42), (120, 250, 255)),
    "neon": ((92, 30, 140), (250, 110, 230), (26, 8, 50), (120, 255, 250)),
    "obsidian": ((44, 30, 36), (200, 60, 50), (12, 8, 12), (255, 200, 90)),
    "crimson": ((168, 30, 34), (240, 112, 92), (58, 8, 14), (255, 214, 140)),
    "emerald": ((28, 118, 70), (120, 214, 140), (8, 42, 24), (220, 255, 200)),
    "coin": ((206, 150, 40), (255, 228, 130), (98, 58, 10), (255, 246, 200)),
    "pearl": ((176, 176, 184), (244, 244, 250), (70, 70, 82), (255, 255, 255)),
    "azure": ((58, 92, 168), (196, 218, 252), (16, 26, 66), (236, 242, 255)),
    "prism": ((104, 40, 160), (214, 150, 255), (32, 10, 60), (255, 222, 140)),
}

GEMS = {  # a badge's stone: light half, dark half
    "amber": ((255, 200, 90), (190, 100, 20)),
    "ruby": ((255, 110, 110), (160, 20, 40)),
    "jade": ((130, 240, 160), (30, 130, 70)),
    "pearl": ((255, 255, 255), (170, 176, 200)),
    "sapphire": ((150, 210, 255), (36, 76, 200)),
    "amethyst": ((250, 170, 255), (130, 40, 200)),
    "topaz": ((255, 240, 140), (210, 140, 20)),
    "aqua": ((170, 255, 250), (20, 150, 170)),
}

PRISM = ((255, 120, 150), (255, 210, 120), (150, 240, 160), (120, 200, 255), (210, 150, 255))
GOLD = ((255, 240, 170), (246, 196, 70), (176, 110, 24))  # the wordmark's metal: light, mid, dark
BOSS_GLOW = (255, 110, 50)

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
# era packs: one per campaign age (packs.json "ages"): title, foil, gem, hero
ERAS = [
    ("ANCIENT", "amber", "amber", "bear"),
    ("CLASSICAL", "bronze", "topaz", "legionary"),
    ("LEGENDS", "jade", "jade", "viking"),
    ("MEDIEVAL", "sapphire", "sapphire", "lancer"),
    ("GUNPOWDER", "ocean", "aqua", "galleon"),
    ("REVOLUTION", "scarlet", "ruby", "cannon"),
    ("WORLD WARS", "khaki", "topaz", "tank"),
    ("MODERN", "steel", "aqua", "helicopter"),
    ("FAR FUTURE", "neon", "amethyst", "mech"),
]
ERA_NAMES = ["Ancient Legends", "Classical Empires", "The Age of Legends", "Medieval Warfare", "Exploration and Gunpowder",
             "Revolution and Empire", "The World Wars", "Cold War and Modern", "The Far Future"]

# deck packs that aren't era packs: id -> name, title, foil, hero, kind, label, gem, shine (1 holo, 2 prism holo)
PACKS = {
    "boss_3": {"name": "Hector's Pack", "title": "HECTOR", "foil": "obsidian", "sil": "hector", "kind": "boss", "wave": 3},
    "boss_5": {"name": "Achilles' Pack", "title": "ACHILLES", "foil": "obsidian", "sil": "achilles", "kind": "boss", "wave": 5},
    "boss_7": {"name": "Sun Tzu's Pack", "title": "SUN TZU", "foil": "obsidian", "sil": "suntzu", "kind": "boss", "wave": 7},
    "boss_10": {"name": "Leonidas' Pack", "title": "LEONIDAS", "foil": "obsidian", "sil": "leonidas", "kind": "boss", "wave": 10},
    "shop_attack": {"name": "Attack Booster", "title": "ATTACK", "foil": "crimson", "sil": "attack", "kind": "shop",
                    "shop": "attack", "label": "BRAWL", "gem": "ruby"},
    "shop_support": {"name": "Support Booster", "title": "SUPPORT", "foil": "emerald", "sil": "support", "kind": "shop",
                     "shop": "support", "label": "BUFFS", "gem": "jade"},
    "shop_economy": {"name": "Economy Booster", "title": "ECONOMY", "foil": "coin", "sil": "economy", "kind": "shop",
                     "shop": "economy", "label": "GOLD", "gem": "topaz"},
    "shop_style": {"name": "Style Booster", "title": "STYLE", "foil": "pearl", "sil": "style", "kind": "shop",
                   "shop": "style", "label": "SET", "gem": "pearl"},
    "shop_elite": {"name": "Elite Booster", "title": "ELITE", "foil": "azure", "sil": "elite", "kind": "shop",
                   "shop": "elite", "label": "RARE+", "gem": "sapphire", "shine": 1},
    "shop_mythic": {"name": "Mythic Booster", "title": "MYTHIC", "foil": "prism", "sil": "mythic", "kind": "shop",
                    "shop": "mythic", "label": "EPIC+", "gem": "amethyst", "shine": 2},
}
for _i, (_t, _f, _g, _s) in enumerate(ERAS):
    PACKS["age_%d" % (_i + 1)] = {"name": ERA_NAMES[_i], "title": _t, "foil": _f, "sil": _s, "kind": "era", "age": _i + 1,
                                  "label": "AGE " + ROMAN[_i], "gem": _g}

# the older 72 x 100 wrappers: factions (data/world.json), the cursed / warlord / legend tiers, and the action boosters
# (data/action.json pack_tiers, "stars" shown as the label)
LEGACY = {
    "wrapper_marsh": {"title": "MARSHLANDS", "foil": "emerald", "sil": "attack", "gem": "jade"},
    "wrapper_frost": {"title": "FROST NORTH", "foil": "azure", "sil": "bear", "gem": "aqua"},
    "wrapper_steppe": {"title": "STEPPE", "foil": "amber", "sil": "lancer", "gem": "topaz"},
    "wrapper_kiln": {"title": "KILN LANDS", "foil": "bronze", "sil": "legionary", "gem": "amber"},
    "wrapper_crown": {"title": "CROWN WASTES", "foil": "prism", "sil": "elite", "gem": "amethyst"},
    "wrapper_tide": {"title": "TIDE COAST", "foil": "ocean", "sil": "galleon", "gem": "aqua"},
    "wrapper_cursed": {"title": "CURSED", "foil": "obsidian", "sil": "necromancer", "gem": "ruby", "glow": (120, 255, 140)},
    "wrapper_warlord": {"title": "WARLORD", "foil": "crimson", "sil": "leonidas", "gem": "ruby", "shine": 1},
    "wrapper_legend": {"title": "LEGEND", "foil": "coin", "sil": "mythic", "gem": "topaz", "shine": 2},
    "booster_recruit": {"title": "RECRUIT", "foil": "bronze", "sil": "attack", "gem": "amber", "stars": 1},
    "booster_veteran": {"title": "VETERAN", "foil": "sapphire", "sil": "legionary", "gem": "sapphire", "stars": 2},
    "booster_elite": {"title": "ELITE", "foil": "prism", "sil": "elite", "gem": "amethyst", "stars": 3, "shine": 1},
    "booster_royal": {"title": "ROYAL", "foil": "coin", "sil": "lancer", "gem": "topaz", "stars": 4, "shine": 1},
    "booster_relic": {"title": "RELIC", "foil": "jade", "sil": "mythic", "gem": "aqua", "stars": 5, "shine": 2},
    "booster_sealed": {"title": "SEALED", "foil": "scarlet", "sil": "style", "gem": "ruby", "stars": 3},
    "booster_sealed_aged": {"title": "AGED SEALED", "foil": "amber", "sil": "style", "gem": "amber", "stars": 4, "aged": True},
}

# where things sit on a pack, per pack size
LAYOUTS = {
    (84, 128): {"seal": 9, "perf": 10, "logo": 12, "title": 24, "frame": (6, 33, 77, 110), "label": 106,
                "badge": (71, 104, 6), "k": 1.1, "ground": 104},
    (72, 100): {"seal": 7, "perf": 8, "logo": 9, "title": 19, "frame": (5, 27, 66, 86), "label": 83,
                "badge": (61, 81, 5), "k": 0.86, "ground": 81},
}


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


# ------------------------------------------------------------------ pixel lettering
FONT = {  # 3 x 5 capitals
    "A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "D": "110101101101110",
    "E": "111100110100111", "F": "111100110100100", "G": "011100101101011", "H": "101101111101101",
    "I": "111010010010111", "J": "001001001101010", "K": "101101110101101", "L": "100100100100111",
    "M": "101111111101101", "N": "110101101101101", "O": "010101101101010", "P": "110101110100100",
    "Q": "010101101110011", "R": "110101110101101", "S": "011100010001110", "T": "111010010010010",
    "U": "101101101101111", "V": "101101101101010", "W": "101101111111101", "X": "101101010101101",
    "Y": "101101010010010", "Z": "111001010100111", "+": "000010111010000", "-": "000000111000000",
    "'": "010010000000000", " ": "000000000000000", "0": "111101101101111", "1": "010110010010111",
}
LOGO = {  # 5 x 7 bold capitals for the wordmark
    "B": ["1111.", "11.11", "11.11", "1111.", "11.11", "11.11", "1111."],
    "P": ["1111.", "11.11", "11.11", "1111.", "11...", "11...", "11..."],
    "A": [".111.", "11.11", "11.11", "11111", "11.11", "11.11", "11.11"],
}


def text_width(s):
    return len(s) * 4 - 1


def draw_text(img, s, x0, y0, col, shadow=None):
    for i, ch in enumerate(s):
        g = FONT.get(ch, FONT[" "])
        for r in range(5):
            for c in range(3):
                if g[r * 3 + c] == "1":
                    X, Y = x0 + i * 4 + c, y0 + r
                    if shadow is not None:
                        img[Y + 1, X, :3] = shadow
                    img[Y, X, :3] = col
                    img[Y, X, 3] = 255


def draw_star(img, cx, cy, col):
    for dx, dy in ((0, -2), (0, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (0, 1), (-1, 1), (1, 1), (-1, 2), (1, 2)):
        img[cy + dy, cx + dx, :3] = col


# ------------------------------------------------------------------ heroes: vector silhouettes
SW, SH = 64, 60   # a figure's design space (feet on the bottom row)
SS = 4            # drawn at 4x the target size, then cut back with a hard alpha threshold: crisp pixel edges


class Pen:
    """Vector shapes on a 4x mask, in design-space coordinates scaled by k. erase=True cuts a shape back out."""

    def __init__(self, k=1.0):
        self.k = k
        self.w, self.h = int(round(SW * k)), int(round(SH * k))
        self.im = Image.new("L", (self.w * SS, self.h * SS), 0)
        self.d = ImageDraw.Draw(self.im)

    def _p(self, pts):
        f = self.k * SS
        return [(x * f, y * f) for x, y in pts]

    def poly(self, pts, erase=False):
        self.d.polygon(self._p(pts), fill=0 if erase else 255)

    def ell(self, cx, cy, rx, ry, erase=False):
        f = self.k * SS
        self.d.ellipse([(cx - rx) * f, (cy - ry) * f, (cx + rx) * f, (cy + ry) * f], fill=0 if erase else 255)

    def line(self, pts, w, erase=False):
        self.d.line(self._p(pts), fill=0 if erase else 255, width=max(1, int(round(w * self.k * SS))), joint="curve")
        for x, y in (pts[0], pts[-1]):  # round caps
            self.ell(x, y, w / 2, w / 2, erase)

    def rect(self, x0, y0, x1, y1, erase=False):
        f = self.k * SS
        self.d.rectangle([x0 * f, y0 * f, x1 * f - 1, y1 * f - 1], fill=0 if erase else 255)

    def ring(self, cx, cy, r, boss=True):
        """A round shield: a disc, its rim cut out, a boss."""
        self.ell(cx, cy, r, r * 1.05)
        self.ell(cx, cy, r - 2, (r - 2) * 1.05, erase=True)
        self.ell(cx, cy, r - 3, (r - 3) * 1.05)
        if boss:
            self.ell(cx, cy, 1.5, 1.5, erase=True)

    def mask(self):
        return np.array(self.im.resize((self.w, self.h), Image.BOX)) >= 128


def sil_figures(name, k=1.0):
    """A hero's silhouette as masks, back to front (a squad has three)."""
    figs = []
    if name == "attack":  # a warrior lunging forward, sword thrust high, round shield on his back arm
        p = Pen(k)
        p.ell(17, 24, 9.5, 10)                                                               # the shield
        p.ell(17, 24, 7.5, 8, erase=True)                                                    # its rim
        p.ell(17, 24, 6.5, 7)
        p.ell(17, 24, 1.6, 1.6, erase=True)                                                  # the boss
        p.poly([(26, 17), (36, 17), (35, 34), (25, 34)])                                     # torso, leaning in
        p.ell(32, 11, 4.4, 4.8)                                                              # helmet
        p.poly([(27, 8), (31, 5), (36, 6), (33, 3), (27, 2), (22, 5)])                       # the crest
        p.poly([(22, 5), (27, 2), (20, 1), (16, 4)])
        p.poly([(34, 10), (38, 12), (37, 16), (33, 15)])                                     # cheek guard
        p.poly([(25, 32), (31, 34), (20, 48), (10, 58), (3, 59), (4, 56), (13, 51)])         # back leg, braced
        p.poly([(28, 31), (35, 31), (46, 41), (47, 56), (53, 58), (53, 59), (42, 59), (41, 45), (30, 38)])  # front leg
        p.line([(34, 19), (41, 15), (45, 12)], 3.6)                                          # sword arm, thrust up
        p.line([(42, 9), (48, 15)], 2.4)                                                     # cross-guard
        p.poly([(44, 11), (47, 14), (62, 1), (63, -1), (60, 0)])                             # the blade
        p.line([(26, 20), (20, 24)], 3.2)                                                    # shield arm
        figs.append(p.mask())
    elif name == "support":  # a standard-bearer drummer: a waving banner, a war drum at the hip
        p = Pen(k)
        p.line([(40, 1), (40, 59)], 2.4)                                                     # the pole
        p.ell(40, 1, 1.8, 1.8)
        p.poly([(41, 3), (48, 1), (55, 4), (63, 2), (59, 9), (63, 16), (55, 14), (48, 18), (41, 17)])  # the banner
        p.poly([(41, 6), (54, 7), (54, 9), (41, 10)], erase=True)                            # a stripe on it
        p.ell(27, 13, 4.3, 4.6)                                                              # head
        p.poly([(22, 11), (32, 11), (33, 8), (27, 6), (21, 8)])                              # cap
        p.poly([(21, 18), (33, 18), (34, 36), (21, 36)])                                     # torso
        p.line([(32, 20), (36, 26), (40, 25)], 3.2)                                          # arm on the pole
        p.line([(23, 20), (17, 13), (13, 6)], 3.2)                                           # arm raised, beating
        p.line([(13, 6), (8, 1)], 1.6)                                                       # drumstick
        p.poly([(21, 34), (27, 34), (21, 58), (14, 59), (14, 57), (18, 56)])                 # legs, striding
        p.poly([(27, 34), (33, 34), (37, 56), (41, 57), (41, 59), (32, 59)])
        p.line([(31, 19), (16, 36)], 1.4)                                                    # the drum's strap
        p.rect(7, 36, 22, 48)                                                                # the drum
        p.ell(14.5, 36, 7.5, 2.6)
        p.ell(14.5, 48, 7.5, 2.6)
        for k in range(4):                                                                   # its rope, cut out
            p.line([(8.5 + k * 3.6, 39), (10.5 + k * 3.6, 45)], 0.9, erase=True)
        figs.append(p.mask())
    elif name == "economy":  # an open treasure chest on a heap of coins, coins flying out of it
        p = Pen(k)
        for cx, cy, rx in ((10, 57, 10), (22, 55, 9), (42, 55, 9), (54, 57, 10), (32, 58, 14), (2, 59, 6), (62, 59, 6)):
            p.ell(cx, cy, rx, 4.5)                                                           # the heap, lumpy
        for cx, base, n in ((6, 55, 4), (59, 55, 3)):                                        # coin stacks
            for k in range(n):
                p.ell(cx, base - k * 2.6, 4.2, 1.6)
                p.line([(cx - 3.5, base - k * 2.6 + 0.9), (cx + 3.5, base - k * 2.6 + 0.9)], 0.5, erase=True)
        p.rect(16, 37, 48, 54)                                                               # the chest
        p.poly([(18, 33), (46, 33), (50, 20), (14, 20)])                                     # its lid, thrown back
        p.ell(32, 20, 18, 3.5)
        p.poly([(20, 31), (44, 31), (47, 22), (17, 22)], erase=True)                         # the lid's lining, lit
        p.ell(32, 39, 13, 3)                                                                 # gold heaped inside
        for x in (21, 43):                                                                   # iron straps
            p.rect(x, 39, x + 1, 53, erase=True)
        for cx in (20, 26, 32, 38, 44):                                                      # coins brimming over
            p.ell(cx, 36, 3.2, 2.2)
        p.rect(29, 41, 36, 48, erase=True)                                                   # the lock plate
        p.rect(30, 42, 35, 47)
        p.rect(32, 43, 33, 46, erase=True)
        for cx, cy, r in ((10, 13, 2.6), (55, 9, 2.6), (24, 6, 2.2), (41, 3, 2.2), (6, 30, 2.2), (59, 26, 2.2)):
            p.ell(cx, cy, r, r)                                                              # coins in the air
        figs.append(p.mask())
    elif name == "style":  # a squad from three eras: a caveman, a hoplite in front, a musketeer
        a = Pen(k)  # caveman, hunched, club raised (back left)
        a.ell(14, 22, 4, 4.4)
        a.poly([(9, 25), (19, 24), (21, 40), (8, 41), (6, 32)])
        a.poly([(9, 40), (14, 40), (12, 59), (7, 59)])
        a.poly([(15, 40), (20, 40), (21, 59), (16, 59)])
        a.line([(18, 27), (8, 18)], 3)
        a.line([(8, 18), (3, 8)], 3.6)
        a.ell(3, 7, 3, 3.4)
        b = Pen(k)  # musketeer, tricorne, musket on the shoulder (back right)
        b.ell(50, 18, 3.8, 4.2)
        b.poly([(44, 15), (56, 15), (53, 11), (50, 10), (47, 11)])
        b.poly([(45, 22), (55, 22), (57, 42), (44, 42)])
        b.poly([(45, 41), (50, 41), (49, 59), (44, 59)])
        b.poly([(51, 41), (56, 41), (57, 59), (52, 59)])
        b.line([(54, 26), (58, 20)], 2.8)
        b.line([(52, 32), (63, 4)], 1.8)
        c = Pen(k)  # hoplite, crested helmet, big round shield, spear (front centre)
        c.line([(37, 2), (37, 59)], 1.8)
        c.poly([(35.5, 3), (37, -1), (38.5, 3)])
        c.ell(31, 13, 4.4, 4.8)
        c.poly([(27, 10), (31, 4), (36, 6), (33, 9), (31, 8)])
        c.poly([(26, 8), (31, 4), (34, 2), (28, 3), (23, 7)])
        c.poly([(25, 19), (37, 19), (38, 40), (24, 40)])
        c.poly([(24, 40), (30, 40), (28, 59), (22, 59)])
        c.poly([(32, 40), (38, 40), (40, 59), (34, 59)])
        c.line([(36, 22), (37, 27)], 3)
        c.ell(27, 31, 9.5, 10)
        c.ell(27, 31, 7.5, 8, erase=True)
        c.ell(27, 31, 6.5, 7)
        figs += [a.mask(), b.mask(), c.mask()]
    elif name == "elite":  # an armoured knight: plumed great helm, kite shield, a sword planted before him
        p = Pen(k)
        p.poly([(31, 5), (35, 1), (28, 0), (19, 2), (12, 9), (17, 8), (14, 13), (22, 7), (27, 7)])  # the plume
        p.rect(26, 5, 38, 20)                                                                # great helm
        p.ell(32, 6, 6, 3)
        p.line([(28, 12), (36, 12)], 1, erase=True)                                          # visor slit
        p.ell(22, 23, 6.5, 4.2)                                                              # pauldrons
        p.ell(42, 23, 6.5, 4.2)
        p.poly([(23, 21), (41, 21), (39, 39), (25, 39)])                                     # breastplate
        p.poly([(23, 37), (41, 37), (44, 46), (20, 46)])                                     # tassets
        p.poly([(22, 45), (30, 45), (29, 58), (19, 59), (19, 57), (23, 56)])                 # legs
        p.poly([(34, 45), (42, 45), (45, 57), (48, 59), (35, 59)])
        p.line([(42, 25), (47, 31), (50, 31)], 4)                                            # arm to the sword
        p.line([(51, 22), (51, 30)], 2.2)                                                    # grip
        p.ell(51, 21, 1.8, 1.8)                                                              # pommel
        p.line([(45, 31), (57, 31)], 2.2)                                                    # cross-guard
        p.poly([(49.5, 32), (52.5, 32), (52.5, 55), (51, 58), (49.5, 55)])                   # blade
        p.poly([(9, 25), (27, 25), (27, 40), (18, 55), (9, 40)])                             # kite shield
        p.line([(18, 29), (18, 47)], 1, erase=True)                                          # its cross, cut out
        p.line([(12, 34), (24, 34)], 1, erase=True)
        figs.append(p.mask())
    elif name == "mythic":  # a dragon rearing, wings spread wide, jaws open
        p = Pen(k)
        p.poly([(26, 28), (20, 14), (8, 2), (1, 0), (6, 9), (1, 12), (8, 18), (2, 24), (11, 27), (6, 34),
                (17, 34), (24, 38)])                                                         # near wing
        p.poly([(32, 26), (36, 10), (46, 0), (50, 1), (48, 8), (56, 6), (54, 13), (62, 14), (52, 20), (44, 30)])  # far wing
        p.line([(26, 28), (20, 14), (8, 2)], 1.6)                                            # wing arms
        p.line([(32, 26), (36, 10), (46, 0)], 1.6)
        p.ell(30, 42, 13, 9.5)                                                               # body
        p.poly([(34, 36), (40, 30), (45, 22), (50, 17), (55, 19), (49, 26), (45, 34), (42, 42)])  # neck
        p.poly([(48, 14), (56, 13), (63, 17), (63, 19), (56, 20), (62, 23), (61, 25), (54, 25), (49, 22)])  # head, jaws open
        p.poly([(50, 15), (45, 7), (53, 13)])                                                # horns
        p.poly([(53, 14), (51, 6), (56, 13)])
        p.poly([(19, 44), (28, 47), (27, 55), (30, 59), (19, 59), (22, 54)])                 # hind leg
        p.poly([(36, 44), (42, 46), (47, 55), (50, 59), (41, 59), (40, 53)])                 # foreleg
        p.line([(18, 47), (10, 51), (4, 56), (6, 59), (13, 59)], 3.6)                        # tail
        p.poly([(3, 55), (0, 51), (5, 53)])
        for x, y in ((24, 33), (30, 32), (36, 33), (41, 28), (45, 22)):                      # back spikes
            p.poly([(x - 2, y + 1), (x, y - 3), (x + 2, y + 1)])
        figs.append(p.mask())
    elif name == "bear":  # a cave bear on the prowl, head low, shoulders humped
        p = Pen(k)
        p.ell(30, 38, 22, 13)                                                                # body
        p.ell(26, 28, 14, 9)                                                                 # the hump
        p.ell(10, 37, 8, 11)                                                                 # haunch
        p.poly([(44, 28), (52, 27), (58, 31), (63, 35), (62, 39), (55, 41), (46, 40)])      # head, snout
        p.ell(48, 26, 2.6, 2.6)                                                              # ear
        p.ell(56, 32, 0.8, 0.8, erase=True)                                                  # eye
        p.line([(56, 39), (62, 38)], 0.8, erase=True)                                       # mouth
        for x0, x1, y0 in ((5, 15, 42), (19, 28, 46), (36, 45, 46), (46, 55, 42)):         # legs, paws
            p.poly([(x0, y0), (x1, y0), (x1 + 1, 57), (x1 + 2, 59), (x0 - 1, 59), (x0, 56)])
        for x in (8, 12, 22, 26, 39, 43, 50, 54):                                            # claws
            p.poly([(x, 59), (x + 1.5, 59), (x + 2.5, 60)], erase=False)
        figs.append(p.mask())
    elif name == "legionary":  # a legionary: crested helmet, tower shield, gladius raised
        p = Pen(k)
        p.poly([(25, 16), (30, 16), (21, 40), (14, 43), (18, 30)])                           # cape
        p.ell(30, 10, 4.5, 5)                                                                # helmet
        p.poly([(24, 7), (26, 2), (31, 0), (36, 2), (38, 7), (35, 6), (31, 3), (27, 6)])      # transverse crest
        p.rect(24, 6, 37, 8)
        p.poly([(32, 9), (36, 12), (35, 16), (31, 15)])                                      # cheek guard
        p.poly([(24, 16), (37, 16), (38, 34), (24, 34)])                                     # cuirass
        p.poly([(23, 33), (39, 33), (41, 41), (21, 41)])                                     # pteruges
        for x in (26, 30, 34, 38):
            p.line([(x, 36), (x + 0.5, 41)], 0.8, erase=True)
        p.poly([(24, 40), (30, 40), (28, 59), (21, 59), (21, 57), (24, 56)])                 # legs
        p.poly([(33, 40), (39, 40), (43, 56), (46, 59), (36, 59)])
        p.line([(26, 18), (20, 12), (17, 8)], 3.2)                                           # sword arm, raised
        p.line([(13, 9), (20, 6)], 2)                                                        # guard
        p.poly([(15, 6), (18, 5), (12, -1), (10, -1)])                                       # the gladius
        p.poly([(36, 15), (50, 16), (52, 30), (50, 46), (36, 47), (38, 31)])                 # the scutum, curved
        p.line([(40, 17), (40, 45)], 0.8, erase=True)                                        # its edge, lit
        p.ell(45, 31, 3.2, 3.6, erase=True)                                                  # the boss
        p.ell(45, 31, 2, 2.4)
        p.line([(43, 21), (49, 21)], 0.8, erase=True)                                        # wings on it
        p.line([(43, 41), (49, 41)], 0.8, erase=True)
        figs.append(p.mask())
    elif name == "viking":  # a raider: horned helm, beard, round shield, a great axe raised
        p = Pen(k)
        p.ell(30, 12, 4.6, 5)                                                                # head
        p.ell(30, 9, 5.5, 4)                                                                 # helm
        p.poly([(25, 8), (19, 1), (18, 4), (23, 10)])                                       # horns
        p.poly([(35, 8), (41, 1), (42, 4), (37, 10)])
        p.poly([(26, 14), (35, 14), (32, 23), (29, 23)])                                     # beard
        p.poly([(21, 18), (39, 18), (41, 37), (20, 37)])                                     # torso
        p.poly([(20, 35), (41, 35), (43, 42), (18, 42)])                                     # belt, tunic
        p.poly([(20, 41), (28, 41), (25, 59), (17, 59), (17, 57), (21, 56)])                 # legs
        p.poly([(32, 41), (40, 41), (44, 56), (48, 59), (37, 59)])
        p.line([(38, 20), (45, 13), (47, 8)], 3.4)                                           # axe arm
        p.line([(40, 26), (52, 0)], 1.8)                                                     # the haft
        p.ell(55, 6, 6, 6.5)                                                                 # the bearded axe head
        p.ell(59, 6, 3.5, 5, erase=True)
        p.poly([(49, 3), (52, 1), (53, 11), (50, 9)])
        p.ring(17, 30, 10.5)                                                                 # the shield
        p.line([(17, 21), (17, 39)], 0.9, erase=True)                                        # painted spokes
        p.line([(8, 30), (26, 30)], 0.9, erase=True)
        figs.append(p.mask())
    elif name == "lancer":  # a knight at the charge: barded horse at the gallop, lance couched, shield up
        p = Pen(k)
        p.poly([(12, 34), (6, 40), (3, 48), (9, 43), (14, 41)])                              # tail
        p.ell(28, 38, 17, 8.5)                                                               # horse
        p.poly([(38, 33), (45, 23), (51, 20), (55, 26), (48, 34), (44, 42)])                 # neck
        p.poly([(49, 19), (57, 22), (61, 27), (59, 30), (53, 28), (50, 26)])                 # head
        p.poly([(49, 20), (50, 15), (53, 19)])                                               # ear
        p.line([(42, 43), (48, 50), (53, 48)], 2.6)                                          # forelegs, mid-stride
        p.line([(38, 44), (40, 52), (45, 58)], 2.6)
        p.line([(16, 41), (10, 49), (5, 51)], 2.8)                                           # hind legs
        p.line([(21, 43), (21, 51), (16, 58)], 2.6)
        p.poly([(12, 31), (44, 31), (46, 47), (40, 45), (34, 48), (28, 45), (22, 48), (16, 45), (10, 47)])  # barding
        p.line([(14, 40), (44, 40)], 0.8, erase=True)
        p.poly([(24, 15), (33, 15), (34, 31), (23, 31)])                                     # rider
        p.rect(24, 5, 33, 16)                                                                # great helm
        p.ell(28.5, 6, 4.5, 2.5)
        p.line([(26, 10), (32, 10)], 0.9, erase=True)
        p.poly([(25, 5), (22, 1), (14, 2), (9, 8), (16, 6), (20, 8)])                        # plume
        p.line([(28, 31), (31, 40)], 3.2)                                                    # leg in the stirrup
        p.poly([(18, 17), (27, 17), (27, 27), (22, 34), (18, 27)])                           # shield
        p.line([(22.5, 19), (22.5, 30)], 0.8, erase=True)
        p.line([(19, 23), (26, 23)], 0.8, erase=True)
        p.line([(12, 26), (64, 12)], 1.8)                                                    # the lance
        p.poly([(33, 17), (38, 15), (39, 24), (34, 23)])                                     # its vamplate
        p.poly([(52, 15), (60, 13), (58, 9), (52, 12)])                                      # pennon
        figs.append(p.mask())
    elif name == "galleon":  # a galleon under full sail, riding the waves
        p = Pen(k)
        p.poly([(2, 33), (16, 33), (16, 41), (3, 41)])                                       # stern castle
        p.poly([(2, 40), (58, 40), (64, 34), (60, 46), (52, 54), (12, 54), (6, 48)])         # hull, upswept bow
        for x in range(14, 52, 7):
            p.rect(x, 44, x + 3, 46, erase=True)                                             # gun ports
        p.line([(56, 38), (64, 28)], 1.4)                                                    # bowsprit
        for x, top in ((18, 6), (35, 0), (51, 9)):
            p.line([(x, top), (x, 40)], 1.4)                                                 # masts
            p.poly([(x - 1, top), (x - 7, top + 1), (x - 1, top + 3)])                       # flags
        for x, w, ys in ((18, 6, ((9, 18), (22, 33))), (35, 7, ((4, 14), (18, 33))), (51, 5, ((12, 21), (25, 34)))):
            for y0, y1 in ys:                                                                # square sails, billowing
                p.poly([(x - w, y0), (x + w, y0), (x + w + 1.5, (y0 + y1) / 2), (x + w, y1), (x - w, y1),
                        (x - w + 1.5, (y0 + y1) / 2)])
                p.line([(x - w, y0 - 0.6), (x + w, y0 - 0.6)], 1.2)                          # its yard
        p.poly([(57, 26), (63, 28), (58, 36)])                                               # jib
        wave = [(0, 60), (0, 53)]
        for i in range(9):                                                                   # the swell
            wave += [(i * 8 + 3, 50 + (i % 2)), (i * 8 + 7, 54)]
        p.poly(wave + [(64, 60)])
        figs.append(p.mask())
    elif name == "cannon":  # a field gun with its wheel and trail, a grenadier beside it, sabre raised
        p = Pen(k)
        p.poly([(2, 40), (36, 28), (38, 28), (38, 34), (36, 34), (4, 47)])                   # barrel
        p.rect(36, 27, 39, 35)                                                               # muzzle
        p.ell(4, 44, 3, 3)                                                                   # cascabel
        p.poly([(10, 47), (0, 58), (5, 59), (18, 50)])                                       # trail
        p.ell(18, 47, 11, 11)                                                                # the wheel
        p.ell(18, 47, 9, 9, erase=True)
        for a in range(0, 180, 30):
            r = math.radians(a)
            p.line([(18 - 9 * math.cos(r), 47 - 9 * math.sin(r)), (18 + 9 * math.cos(r), 47 + 9 * math.sin(r))], 1.2)
        p.ell(18, 47, 2.6, 2.6)
        for cx, cy, r in ((44, 30, 3), (48, 26, 4), (54, 28, 3.4)):                          # smoke at the muzzle
            p.ell(cx, cy, r, r)
        p.rect(47, 2, 54, 11)                                                                # shako
        p.poly([(50, 2), (52, -1), (53, 2)])                                                 # its plume
        p.ell(50.5, 14, 3.5, 4)                                                              # head
        p.poly([(45, 18), (56, 18), (57, 37), (45, 37)])                                     # coat
        p.poly([(44, 34), (57, 34), (59, 41), (43, 41)])                                     # tails
        p.poly([(45, 40), (50, 40), (48, 59), (43, 59)])                                     # legs
        p.poly([(51, 40), (56, 40), (58, 59), (53, 59)])
        p.line([(55, 20), (60, 13)], 3)                                                      # sabre arm
        p.poly([(59, 13), (61, 13), (64, 2), (62, 3)])                                       # sabre
        p.line([(46, 21), (41, 29)], 3)                                                      # arm to the gun
        figs.append(p.mask())
    elif name == "tank":  # a tank: tracks and road wheels, a turret with a long gun, the commander in the hatch
        p = Pen(k)
        p.ell(9, 51, 7, 7)                                                                   # tracks
        p.ell(54, 51, 7, 7)
        p.rect(9, 44, 54, 58)
        for x in range(12, 54, 8):                                                           # road wheels
            p.ell(x, 51, 3.4, 3.4, erase=True)
            p.ell(x, 51, 2.4, 2.4)
        p.poly([(3, 36), (56, 36), (62, 44), (1, 44)])                                       # hull
        p.poly([(16, 26), (40, 26), (45, 36), (12, 36)])                                     # turret
        p.ell(28, 27, 12, 4)
        p.line([(42, 30), (63, 28)], 2.4)                                                    # the gun
        p.rect(59, 26, 64, 31)                                                               # muzzle brake
        p.rect(20, 19, 27, 24)                                                               # hatch and commander
        p.ell(23.5, 18, 3, 3)
        p.line([(15, 26), (9, 4)], 0.9)                                                      # aerial
        p.line([(14, 40), (50, 40)], 0.8, erase=True)                                        # hull seam, lit
        figs.append(p.mask())
    elif name == "helicopter":  # an attack helicopter, nose down, rotor wide
        p = Pen(k)
        p.line([(2, 22), (62, 19)], 1.8)                                                     # rotor
        p.rect(30, 21, 34, 29)                                                               # mast
        p.poly([(16, 30), (44, 28), (55, 33), (60, 40), (50, 45), (20, 43)])                 # body
        p.poly([(16, 31), (0, 28), (0, 32), (18, 39)])                                       # tail boom
        p.poly([(0, 22), (4, 22), (6, 34), (1, 34)])                                         # fin
        p.ell(3, 26, 3.5, 3.5)                                                               # tail rotor
        p.ell(3, 26, 2, 2, erase=True)
        p.poly([(45, 30), (54, 34), (52, 37), (45, 36)], erase=True)                         # canopy, lit
        p.poly([(37, 30), (44, 30), (44, 35), (37, 35)], erase=True)
        p.rect(24, 42, 42, 45)                                                               # stub wings
        p.ell(27, 47, 4, 2.2)                                                                # rocket pods
        p.ell(38, 47, 4, 2.2)
        p.line([(52, 44), (58, 47)], 1.4)                                                    # chin gun
        p.line([(18, 54), (48, 54)], 1.4)                                                    # skids
        p.line([(24, 44), (22, 54)], 1.2)
        p.line([(40, 44), (42, 54)], 1.2)
        figs.append(p.mask())
    elif name == "mech":  # a walking mech: missile pod, gun arm, reverse-jointed legs
        p = Pen(k)
        p.rect(15, 3, 31, 13)                                                                # missile pod
        for x in (18, 22, 26):
            for y in (6, 10):
                p.rect(x, y - 1, x + 2, y + 1, erase=True)
        p.line([(33, 12), (30, 0)], 0.9)                                                     # aerial
        p.poly([(16, 14), (44, 12), (51, 20), (47, 31), (20, 31), (13, 22)])                 # hull
        p.poly([(36, 18), (48, 17), (47, 20), (36, 21)], erase=True)                         # visor, lit
        p.ell(46, 25, 4.5, 4.5)                                                              # shoulder joint
        p.rect(46, 23, 62, 28)                                                               # gun arm
        p.rect(58, 21, 64, 30)
        p.rect(7, 18, 15, 35)                                                                # shield arm
        p.rect(21, 30, 43, 37)                                                               # hips
        p.line([(25, 35), (18, 45)], 5)                                                      # legs
        p.line([(18, 45), (24, 56)], 4)
        p.line([(39, 35), (47, 45)], 5)
        p.line([(47, 45), (43, 56)], 4)
        p.poly([(15, 56), (31, 56), (32, 59), (13, 59)])                                     # feet
        p.poly([(36, 56), (52, 56), (53, 59), (34, 59)])
        figs.append(p.mask())
    elif name == "hector":  # Hector: towering crest, great round shield, spear grounded, cloak
        p = Pen(k)
        p.line([(47, 2), (47, 59)], 1.8)                                                     # spear
        p.poly([(45.5, 5), (47, -1), (48.5, 5)])
        p.poly([(27, 17), (31, 17), (21, 50), (13, 52), (18, 34)])                           # cloak
        p.ell(33, 12, 4.6, 5)                                                                # helmet
        p.poly([(28, 9), (29, 3), (35, 0), (41, 2), (39, 5), (35, 3), (32, 8)])               # the crest
        p.poly([(29, 4), (21, 7), (17, 15), (24, 10), (28, 9)])                              # its horsehair tail
        p.poly([(34, 11), (38, 13), (37, 17), (33, 16)])                                     # cheek guard
        p.poly([(27, 18), (40, 18), (41, 37), (26, 37)])                                     # torso
        p.poly([(25, 36), (42, 36), (44, 43), (23, 43)])                                     # kilt
        p.poly([(26, 42), (32, 42), (30, 59), (23, 59), (23, 57), (26, 56)])                 # legs
        p.poly([(35, 42), (41, 42), (43, 57), (47, 59), (37, 59)])
        p.line([(39, 21), (44, 26), (47, 24)], 3.2)                                          # spear arm
        p.ring(24, 31, 11.5)                                                                 # the shield
        p.ell(24, 31, 4.5, 4.7, erase=True)                                                  # a blazon, lit
        p.ell(24, 31, 3, 3.2)
        figs.append(p.mask())
    elif name == "achilles":  # Achilles: at the charge, spear drawn back overhead, shield before him, plume flying
        p = Pen(k)
        p.ring(42, 26, 9.5)                                                                  # the shield, forward
        p.poly([(25, 16), (35, 16), (34, 33), (24, 33)])                                     # torso
        p.ell(31, 10, 4.4, 4.8)                                                              # helmet
        p.poly([(27, 7), (30, 3), (35, 4), (31, 1), (24, 1), (14, 5), (8, 11), (18, 8), (24, 7)])  # the long plume
        p.poly([(33, 9), (37, 11), (36, 15), (32, 14)])
        p.poly([(24, 31), (30, 33), (19, 47), (9, 58), (2, 59), (3, 56), (12, 51)])          # back leg
        p.poly([(27, 30), (34, 30), (45, 40), (46, 56), (52, 58), (52, 59), (41, 59), (40, 44), (29, 37)])
        p.line([(26, 18), (20, 12), (18, 7)], 3.4)                                           # spear arm, drawn back
        p.line([(2, 16), (60, 0)], 1.8)                                                      # the spear
        p.poly([(58, -1), (64, -2), (60, 3)])
        figs.append(p.mask())
    elif name == "suntzu":  # Sun Tzu: robed strategist with a scroll, a war banner at his back
        p = Pen(k)
        p.line([(52, 0), (52, 59)], 1.6)                                                     # banner pole
        p.poly([(53, 2), (63, 2), (63, 30), (60, 27), (57, 31), (53, 27)])                   # the banner
        p.rect(56, 6, 60, 10, erase=True)                                                    # its glyphs, lit
        p.rect(56, 14, 60, 18, erase=True)
        p.rect(57, 21, 59, 24, erase=True)
        p.ell(30, 12, 4.2, 4.6)                                                              # head
        p.rect(27, 3, 34, 9)                                                                 # the guan hat
        p.line([(24, 3), (37, 3)], 1.6)
        p.poly([(28, 15), (32, 15), (30, 22)])                                               # beard
        p.poly([(23, 18), (37, 18), (46, 59), (14, 59)])                                     # the robe
        p.poly([(23, 20), (11, 36), (16, 41), (26, 30)])                                     # wide sleeves
        p.poly([(37, 20), (49, 34), (44, 39), (35, 30)])
        p.line([(22, 30), (38, 30)], 1, erase=True)                                          # sash
        p.line([(30, 40), (30, 59)], 0.9, erase=True)                                        # hem split
        p.rect(42, 33, 52, 38)                                                               # the scroll
        p.ell(42, 35.5, 1.6, 3)
        p.ell(52, 35.5, 1.6, 3)
        p.poly([(12, 38), (5, 30), (9, 27), (15, 36)])                                       # fan
        figs.append(p.mask())
    elif name == "leonidas":  # Leonidas: crested helm, cloak streaming, lambda shield, spear overhand
        p = Pen(k)
        p.poly([(24, 16), (30, 16), (17, 38), (2, 46), (6, 38), (0, 34), (11, 27)])          # the cloak
        p.poly([(25, 16), (36, 16), (35, 33), (24, 33)])                                     # torso
        p.ell(31, 10, 4.5, 5)                                                                # helmet
        p.poly([(25, 7), (26, 1), (31, -1), (36, 1), (37, 7)])                               # the crest
        p.poly([(33, 9), (37, 11), (36, 16), (32, 15)])
        p.poly([(24, 31), (30, 33), (19, 47), (9, 58), (2, 59), (3, 56), (12, 51)])          # back leg
        p.poly([(27, 30), (34, 30), (45, 40), (46, 56), (52, 58), (52, 59), (41, 59), (40, 44), (29, 37)])
        p.line([(27, 18), (23, 10), (24, 5)], 3.4)                                           # spear arm, overhand
        p.line([(4, 12), (60, 0)], 1.8)                                                      # the spear
        p.poly([(58, -1), (64, -1), (60, 3)])
        p.ring(42, 28, 11)                                                                   # the shield
        p.line([(38, 34), (42, 23), (46, 34)], 1.3, erase=True)                              # its lambda
        figs.append(p.mask())
    elif name == "necromancer":  # a hooded necromancer with a skull staff, one hand raised
        p = Pen(k)
        p.line([(47, 4), (47, 59)], 1.6)                                                     # staff
        p.ell(47, 4, 3.4, 3.6)                                                               # its skull
        p.ell(45.8, 3.6, 0.8, 0.9, erase=True)
        p.ell(48.2, 3.6, 0.8, 0.9, erase=True)
        hem = [(14, 59)]
        for i in range(8):
            hem.append((16 + i * 4, 55 + (i % 2) * 4))
        p.poly([(23, 17), (38, 17), (47, 59)] + hem[::-1])                                   # robe, ragged
        p.poly([(24, 19), (25, 7), (31, 1), (37, 7), (38, 19)])                              # hood
        p.ell(31, 12, 2.6, 3.2, erase=True)                                                  # the face, lit
        p.ell(31, 13, 1.6, 2)
        p.line([(37, 22), (43, 26), (47, 24)], 3)                                            # arm on the staff
        p.line([(24, 22), (16, 14), (12, 6)], 3)                                             # arm raised
        for dx in (-2, 0, 2):                                                                # clawed fingers
            p.line([(12, 6), (12 + dx, 1)], 0.9)
        figs.append(p.mask())
    return figs


FIG_SCALE = {"bear": 0.88, "galleon": 0.94, "tank": 0.92, "helicopter": 0.92, "lancer": 0.96, "mythic": 0.95,
             "economy": 0.95, "cannon": 0.95, "style": 0.96, "mech": 0.96}  # wide heroes, so they fit the frame


def silhouette(name, k, fill, rim):
    """A hero as RGBA: near-black figures with a 1px rim light on top and sides (lit from the glow behind them);
    figures further back are a shade lighter, so overlapping ones still read."""
    figs = sil_figures(name, k * FIG_SCALE.get(name, 1.0))
    h, w = figs[0].shape
    out = np.zeros((h, w, 4), np.float32)
    for i, m in enumerate(figs):
        depth = len(figs) - 1 - i
        f = mix(fill, rim, 0.16 * depth)
        for y in range(h):
            for x in range(w):
                if m[y, x]:
                    edge = (y == 0 or not m[y - 1, x]) or (x == 0 or not m[y, x - 1]) or (x == w - 1 or not m[y, x + 1])
                    out[y, x, :3] = mix(rim, f, 0.2 * depth) if edge and y < h - 1 else f
                    out[y, x, 3] = 255
    return out


# ------------------------------------------------------------------ the pouch
def body_span(y, W, H, seal):
    """The pouch body's left and right edge on row y: a touch pinched next to the seals (it puffs out between them)."""
    near = min(y - seal, H - seal - 1 - y)
    pinch = 1 if near < 2 else 0
    return pinch, W - 1 - pinch


def foil(x, y, W, H, F, shine):
    base, light, dark, acc = F
    u = x / (W - 1)
    v = y / (H - 1)
    s = (0.8 + 0.42 * math.cos((u - 0.36) * math.pi)) * (1.08 - 0.2 * v)
    s *= 0.86 + 0.14 * math.sin(math.pi * min(1.0, max(0.0, v))) ** 0.4
    q = round(s * 5) / 5.0                                    # hard shading steps: pixel art, not a blur
    c = mix(dark, base, min(1.0, max(0.0, (q - 0.3) / 0.7))) if q < 1 else mix(base, light, min(1.0, (q - 1) * 2.2))
    d = x + 0.7 * y
    a = (d - 18) % 92
    b = (d - 60) % 92
    band = 0.0
    if a < 13:
        band = 0.42
        if 3 <= a < 4.2:
            return mix(c, (255, 255, 255), 0.9)               # a hard specular streak
    elif b < 5:
        band = 0.3
        if 1.5 <= b < 2.6:
            return mix(c, (255, 255, 255), 0.75)
    if band:
        tone = PRISM[int((x - y * 0.6) / 6) % len(PRISM)] if shine else light
        c = mix(c, tone, band + (0.12 if shine else 0))
    if shine >= 2:
        c = mix(c, PRISM[int((x + y) / 9) % len(PRISM)], 0.12)
    return c


def pouch(W, H, L, F, shine):
    img = np.zeros((H, W, 4), np.float32)
    seal = L["seal"]
    base, light, dark, acc = F
    for y in range(seal, H - seal):
        l, r = body_span(y, W, H, seal)
        for x in range(l, r + 1):
            c = foil(x, y, W, H, F, shine)
            if x - l < 2 or r - x < 2:                         # the rolled edge
                c = mix(c, dark, 0.35 if (x - l == 0 or r - x == 0) else 0.15)
            img[y, x, :3] = c
            img[y, x, 3] = 255
    # crimped seals: vertical ridges, serrated outer edge, a tear-here notch in the top one
    for top in (True, False):
        for i in range(seal):
            y = i if top else H - 1 - i
            for x in range(W):
                if i == 0 and x % 4 != 0 or i == 1 and x % 4 == 2:
                    continue
                ridge = (x % 2 == 0)
                c = foil(x, y, W, H, F, shine)
                c = mix(c, light if ridge else dark, 0.32)
                if i == seal - 1:
                    c = mix(dark, (0, 0, 0), 0.2)
                img[y, x, :3] = c
                img[y, x, 3] = 255
        y = seal if top else H - seal - 1
        img[y, :, :3] = img[y, :, :3] * 0.7 + np.array(light) * 0.3
    mid = seal // 2
    for dy in range(-2, 3):
        for x in range(0, 3 - abs(dy)):
            img[mid + dy, x, 3] = 0
            img[mid + dy, W - 1 - x, 3] = 0
    # the perforation the pack tears along
    y = L["perf"]
    for x in range(3, W - 3):
        if x % 3 != 2:
            img[y, x, :3] = mix(img[y, x, :3], dark, 0.6)
    img[y + 1, 3:W - 3:3, :3] = np.array(mix(light, (255, 255, 255), 0.4))
    return img


def logo(img, W, L):
    """The game's wordmark: BPA in chunky gold capitals on a dark capsule, with gold wings."""
    y0 = L["logo"]
    big = W >= 80
    hgt = 11 if big else 9
    cw = 27 if big else 25
    x0 = (W - cw) // 2
    navy = (16, 14, 30)
    # wings
    for side in (-1, 1):
        for i in range(3):
            ln = (7 if big else 5) - i * 2
            yy = y0 + 2 + i * 2 + (1 if big else 0)
            for j in range(ln):
                x = (x0 - 1 - j - i) if side < 0 else (x0 + cw + j + i)
                if 0 <= x < W:
                    img[yy, x, :3] = GOLD[0] if j < 2 else GOLD[1]
                    img[yy + 1, x, :3] = GOLD[2]
    for y in range(hgt):
        for x in range(cw):
            if (y in (0, hgt - 1)) and (x < 2 or x > cw - 3) or (y in (1, hgt - 2)) and (x == 0 or x == cw - 1):
                continue
            edge = y == 0 or y == hgt - 1 or x == 0 or x == cw - 1 or ((y in (1, hgt - 2)) and (x in (1, cw - 2)))
            img[y0 + y, x0 + x, :3] = (GOLD[0] if y < hgt / 2 else GOLD[2]) if edge else navy
            img[y0 + y, x0 + x, 3] = 255
    lx = x0 + (cw - 17) // 2
    ly = y0 + (hgt - 7) // 2
    for n, ch in enumerate("BPA"):
        for r, row in enumerate(LOGO[ch]):
            for c, v in enumerate(row):
                if v == "1":
                    X, Y = lx + n * 6 + c, ly + r
                    img[Y + 1, X, :3] = (60, 30, 10)
    for n, ch in enumerate("BPA"):
        for r, row in enumerate(LOGO[ch]):
            for c, v in enumerate(row):
                if v == "1":
                    X, Y = lx + n * 6 + c, ly + r
                    img[Y, X, :3] = GOLD[0] if r < 2 else (GOLD[1] if r < 5 else GOLD[2])
                    if r == 0 and c == 0:
                        img[Y, X, :3] = (255, 255, 255)


def plate(img, cx, y0, w, h, fill, border, hi):
    x0 = cx - w // 2
    for y in range(h):
        for x in range(w):
            cut = min(y, h - 1 - y)
            if x < 2 - cut or x > w - 3 + cut:
                continue
            edge = y == 0 or y == h - 1 or x == 2 - cut or x == w - 3 + cut
            c = (hi if y == 0 else border) if edge else fill
            img[y0 + y, x0 + x, :3] = c
            img[y0 + y, x0 + x, 3] = 255
    for x in range(w - 2):
        img[y0 + h, x0 + 1 + x, :3] = img[y0 + h, x0 + 1 + x, :3] * 0.55   # its shadow on the foil


def title(img, W, L, s, F, boss):
    base, light, dark, acc = F
    h = 8 if W >= 80 else 7
    w = max(text_width(s) + 10, 34)
    fill = mix(dark, (0, 0, 0), 0.45)
    border = (200, 40, 40) if boss else mix(acc, light, 0.3)
    plate(img, W // 2, L["title"], w, h, fill, border, (255, 210, 120) if boss else mix(acc, (255, 255, 255), 0.6))
    col = (255, 214, 110) if boss else mix(acc, (255, 255, 255), 0.65)
    draw_text(img, s, W // 2 - text_width(s) // 2, L["title"] + (h - 5) // 2, col, shadow=mix(fill, (0, 0, 0), 0.5))


def frame(img, L, F, glow, shine):
    """The art frame: chamfered corners, a metal rim and a neon line, a sunburst inside, a dark rise of ground."""
    base, light, dark, acc = F
    fx0, fy0, fx1, fy1 = L["frame"]
    cx, cy = (fx0 + fx1) / 2, fy0 + (fy1 - fy0) * 0.42
    core = mix(glow, (255, 255, 236), 0.6)
    for y in range(fy0, fy1 + 1):
        for x in range(fx0, fx1 + 1):
            cd = min(x - fx0, fx1 - x) + min(y - fy0, fy1 - y)
            if cd < 3 and min(x - fx0, fx1 - x) < 3 and min(y - fy0, fy1 - y) < 3:
                continue  # chamfered corner
            ring = min(x - fx0, fx1 - x, y - fy0, fy1 - y, cd - 3 + 0)
            if ring == 0:
                c = (14, 10, 16)
            elif ring == 1:
                c = mix(acc, (255, 255, 255), 0.35) if (y - fy0 < fy1 - y and x - fx0 < fx1 - x + 30) else mix(acc, dark, 0.45)
            elif ring == 2:
                c = mix(glow, (255, 255, 255), 0.2) if (x + y) % 2 == 0 else glow  # the neon line
            elif ring == 3:
                c = (14, 10, 16)
            else:
                d = math.hypot(x - cx, (y - cy) * 1.1) / 38.0
                c = mix(core, glow, min(1, d * 2.2)) if d < 0.45 else mix(glow, mix(base, dark, 0.6), min(1, (d - 0.45) / 0.6))
                ang = math.atan2(y - cy, x - cx)
                if d > 0.16 and int((ang + math.pi) / (math.pi / 10)) % 2 == 0:
                    c = mix(c, core, 0.3 * max(0.0, 1 - d * 0.8))
                if shine >= 2:
                    c = mix(c, PRISM[int((ang + math.pi) / (math.pi / 5)) % len(PRISM)], 0.14 * min(1, d))
            img[y, x, :3] = c
            img[y, x, 3] = 255
    # the ground the hero stands on: a near-black rise, rim-lit along its crest
    gy = L["ground"]
    gcol = mix(dark, (0, 0, 0), 0.75)
    rim = mix(glow, (255, 255, 255), 0.35)
    for x in range(fx0 + 4, fx1 - 3):
        top = gy + int(round(1.4 * math.cos((x - cx) / 8.0)))
        for y in range(top, fy1 - 3):
            img[y, x, :3] = rim if y == top else gcol


def label(img, W, L, F, text=None, stars=0, boss=False):
    base, light, dark, acc = F
    if stars:
        w = stars * 6 + 7
    else:
        w = text_width(text) + 8
    fill = (150, 16, 28) if boss else mix(dark, (0, 0, 0), 0.4)
    border = (255, 200, 90) if boss else mix(acc, light, 0.3)
    plate(img, W // 2, L["label"], w, 7, fill, border, (255, 240, 200) if boss else mix(acc, (255, 255, 255), 0.6))
    if stars:
        for i in range(stars):
            draw_star(img, W // 2 - (stars * 6 - 6) // 2 + i * 6, L["label"] + 3, (255, 220, 100))
    else:
        draw_text(img, text, W // 2 - text_width(text) // 2, L["label"] + 1, (255, 230, 150) if boss else mix(acc, (255, 255, 255), 0.6))


def badge(img, L, F, gem_name, boss):
    base, light, dark, acc = F
    bx, by, r = L["badge"]
    for y in range(-r, r + 1):
        for x in range(-r, r + 1):
            d = math.hypot(x, y)
            if d > r + 0.3:
                continue
            if d > r - 0.7:
                c = (14, 10, 16)
            elif d > r - 1.7:
                c = mix(acc, (255, 255, 255), 0.4) if (x + y) < 0 else mix(acc, dark, 0.4)
            else:
                c = (90, 10, 20) if boss else mix(dark, (0, 0, 0), 0.5)
            img[by + y, bx + x, :3] = c
            img[by + y, bx + x, 3] = 255
    if boss:  # a skull
        for ry, row in enumerate((".###.", "#####", "#.#.#", "#####", ".#.#.")):
            for rx, v in enumerate(row):
                if v == "#":
                    img[by - 2 + ry, bx - 2 + rx, :3] = (244, 234, 214)
        return
    hi, lo = GEMS[gem_name]
    g = r - 2
    for y in range(-g, g + 1):
        for x in range(-g, g + 1):
            if abs(x) + abs(y) <= g:
                c = hi if (x + y) < 0 else lo
                if abs(x) + abs(y) == g:
                    c = mix(lo, (0, 0, 0), 0.35)
                if (x, y) in ((-1, -1), (-1, -2)):
                    c = (255, 255, 255)
                img[by + y, bx + x, :3] = c


def glints(img, W, H, n_seed, inside=None):
    rng = random.Random(n_seed)
    pts = [(3, int(H * 0.3)), (W - 4, int(H * 0.45)), (3, int(H * 0.72)), (W - 4, int(H * 0.82)), (W // 2 + 16, int(H * 0.1) + 3)]
    if inside:
        fx0, fy0, fx1, fy1 = inside
        pts += [(rng.randint(fx0 + 6, fx1 - 6), rng.randint(fy0 + 5, fy0 + 14)) for _ in range(2)]
    for gx, gy in pts:
        for dx, dy, t in ((0, 0, 1.0), (-1, 0, 0.7), (1, 0, 0.7), (0, -1, 0.7), (0, 1, 0.7), (-2, 0, 0.3), (2, 0, 0.3),
                          (0, -2, 0.3), (0, 2, 0.3)):
            X, Y = gx + dx, gy + dy
            if 0 <= X < W and 0 <= Y < H and img[Y, X, 3] > 0:
                img[Y, X, :3] = mix(img[Y, X, :3], (255, 255, 255), t)


def age_it(img, seed):
    """An old, sealed-for-years pack: faded toward sepia, spotted and scuffed."""
    rng = random.Random(seed)
    H, W = img.shape[:2]
    sep = np.array((150, 120, 80), np.float32)
    lum = img[..., :3].mean(axis=2, keepdims=True)
    img[..., :3] = img[..., :3] * 0.55 + (lum / 255.0 * sep * 1.3) * 0.45
    for _ in range(28):
        x, y = rng.randrange(2, W - 2), rng.randrange(8, H - 8)
        if img[y, x, 3] > 0:
            img[y, x, :3] *= 0.6
    for _ in range(6):
        x, y = rng.randrange(4, W - 10), rng.randrange(10, H - 10)
        for i in range(rng.randrange(4, 9)):
            if img[y + i // 3, x + i, 3] > 0:
                img[y + i // 3, x + i, :3] = mix(img[y + i // 3, x + i, :3], (240, 230, 200), 0.5)


def outline(img):
    a = img[..., 3] > 0
    H, W = a.shape
    for y in range(H):
        for x in range(W):
            if a[y, x] and (y == 0 or y == H - 1 or x == 0 or x == W - 1 or not a[y - 1, x] or not a[y + 1, x]
                            or not a[y, x - 1] or not a[y, x + 1]):
                img[y, x, :3] = (14, 10, 16)


def pop_layer(W, H, L, sil):
    """The hero placed on its ground; kept inside the frame, except what rises above the frame's top, which breaks out
    over the pack (with a small shadow)."""
    fx0, fy0, fx1, fy1 = L["frame"]
    ix0, iy0, ix1, iy1 = fx0 + 4, fy0 + 4, fx1 - 4, fy1 - 4
    h, w = sil.shape[:2]
    hx = (fx0 + fx1 + 1) // 2 - w // 2
    hy = L["ground"] + 2 - h
    lay = np.zeros((H, W, 4), np.float32)
    keep = np.zeros((H, W), bool)
    for y in range(h):
        for x in range(w):
            if sil[y, x, 3] == 0:
                continue
            X, Y = hx + x, hy + y
            if not (0 <= X < W and 0 <= Y < H):
                continue
            inside = ix0 <= X <= ix1 and iy0 <= Y <= iy1
            above = Y < iy0 and fx0 + 1 <= X <= fx1 - 1 and Y > L["seal"] + 1
            if inside or above:
                lay[Y, X] = sil[y, x]
                keep[Y, X] = True
    for Y in range(H - 1):
        for X in range(W - 1):
            if keep[Y, X] and Y < iy0 + 1 and not keep[Y + 1, X + 1]:
                lay[Y + 1, X + 1] = (10, 6, 12, 110)
    return lay


def render(P, W, H):
    L = LAYOUTS[(W, H)]
    F = FOILS[P["foil"]]
    base, light, dark, acc = F
    shine = P.get("shine", 1 if P.get("kind") == "boss" else 0)
    boss = P.get("kind") == "boss"
    glow = P.get("glow", BOSS_GLOW if boss else light)
    back = pouch(W, H, L, F, shine)
    logo(back, W, L)
    title(back, W, L, P["title"], F, boss)
    frame(back, L, F, glow, shine)
    if boss:
        label(back, W, L, F, "BOSS", boss=True)
    elif P.get("stars"):
        label(back, W, L, F, stars=P["stars"])
    elif P.get("label"):
        label(back, W, L, F, P["label"])
    badge(back, L, F, P.get("gem", "amber"), boss)
    if shine:
        glints(back, W, H, P["title"], L["frame"] if shine >= 2 else None)
    if P.get("aged"):
        age_it(back, P["title"])
    outline(back)
    fill = (10, 6, 10) if boss else mix(dark, (0, 0, 0), 0.72)
    sil = silhouette(P["sil"], L["k"], fill, mix(glow, (255, 255, 255), 0.35))
    return back, pop_layer(W, H, L, sil)


def save(name, back, pop=None):
    os.makedirs(OUT, exist_ok=True)
    b = Image.fromarray(back.clip(0, 255).astype(np.uint8), "RGBA")
    if pop is None:
        b.save(os.path.join(OUT, name + ".png"))
        return
    p = Image.fromarray(pop.clip(0, 255).astype(np.uint8), "RGBA")
    b.save(os.path.join(OUT, name + "_back.png"))
    p.save(os.path.join(OUT, name + "_pop.png"))
    full = b.copy()
    full.alpha_composite(p)
    full.save(os.path.join(OUT, name + ".png"))


def overlays():
    """The older wrappers' overlays (72 x 100, drawn over a wrapper): torn, bloodied, dewy, and a complete set's gold
    trim along the art frame and the pouch's edges."""
    W, H = 72, 100
    L = LAYOUTS[(W, H)]

    def new():
        return Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im = new()
    d = ImageDraw.Draw(im)
    d.polygon([(50, 7), (70, 7), (70, 40), (62, 30), (58, 18)], fill=(18, 12, 16, 255))
    d.line((48, 7, 58, 18, 62, 30, 70, 40), fill=(236, 228, 210, 255), width=2)
    im.save(os.path.join(OUT, "cond_torn.png"))
    im = new()
    d = ImageDraw.Draw(im)
    rnd = random.Random(3)
    for _ in range(14):
        x = rnd.randrange(6, 66); y = rnd.randrange(10, 90); r = rnd.randrange(1, 5)
        d.ellipse((x, y, x + r, y + r), fill=(120, 10, 10, 200))
    im.save(os.path.join(OUT, "cond_bloodied.png"))
    im = new()
    d = ImageDraw.Draw(im)
    rnd = random.Random(9)
    for _ in range(22):
        x = rnd.randrange(6, 66); y = rnd.randrange(8, 92)
        d.point((x, y), fill=(210, 230, 255, 230)); d.point((x + 1, y), fill=(160, 190, 255, 160))
    im.save(os.path.join(OUT, "cond_dew.png"))
    im = new()
    d = ImageDraw.Draw(im)
    g, gl = (240, 196, 70, 255), (255, 244, 190, 255)
    fx0, fy0, fx1, fy1 = L["frame"]
    d.rectangle((fx0 + 1, fy0 + 1, fx1 - 1, fy1 - 1), outline=g)
    d.line((fx0 + 3, fy0 + 1, fx1 - 3, fy0 + 1), fill=gl)
    s = L["seal"]
    d.line((1, s + 1, 1, H - s - 2), fill=g); d.line((W - 2, s + 1, W - 2, H - s - 2), fill=g)
    d.line((2, s, W - 3, s), fill=gl); d.line((2, H - s - 1, W - 3, H - s - 1), fill=g)
    im.save(os.path.join(OUT, "gold_trim.png"))


def main():
    ids = sys.argv[1:]
    for pid, P in PACKS.items():
        if not ids or pid in ids:
            save(pid, *render(P, 84, 128))
            print("pack %s" % pid)
    for name, P in LEGACY.items():
        if not ids or name in ids:
            back, pop = render(P, 72, 100)
            img = Image.fromarray(back.clip(0, 255).astype(np.uint8), "RGBA")
            img.alpha_composite(Image.fromarray(pop.clip(0, 255).astype(np.uint8), "RGBA"))
            img.save(os.path.join(OUT, name + ".png"))
            print("wrapper %s" % name)
    if not ids or "overlays" in ids:
        overlays()
    # the campaign's ages (wave ranges), so the game can pick the era pack for a wave
    B = json.load(open(os.path.join(ROOT, "design", "campaign", "blueprint.json")))
    ages = []
    for st in B["stages"]:
        a = str(st["age"])
        if not ages or ages[-1]["name"] != a:
            ages.append({"name": a, "first": int(st["wave"]), "last": int(st["wave"])})
        ages[-1]["last"] = int(st["wave"])
    meta = {pid: {k: v for k, v in P.items() if k not in ("title", "label")} for pid, P in PACKS.items()}
    out = {"size": [84, 128], "strip": STRIP, "packs": meta, "ages": ages}
    with open(os.path.join(OUT, "packs.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
