#!/usr/bin/env python3
"""The 100 army leaders: one unique, detailed 8-frame strip each (assets/gen/deck/<army>_cmd.png + _n.png).

Leaders are drawn from parts: a layered heroic humanoid (cape, back items, legs, armour, head, hair and beard, one of ~60
headgears, weapon arm, shield), mounts (horse, barded horse, Sleipnir, camel, chariot, elephant, mammoth, cloud) and
unique non-human leaders (tyrannosaur, raptor, triceratops, sauropod, hive mother, sabretooth, alien queen, titan robot).
Each leader has an animated aura (lightning, fire, frost, holy, void, gold, plasma, time, water, data, blood, smoke).
Frames: 0-1 idle, 2-3 walk, 4 wind-up, 5 strike (with a slash smear), 6 hurt, 7 fallen. Frame size: 40 px on foot, 48
mounted, 56 for elephants, mammoths and giant beasts.
Usage: python3 tools/gen_leaders.py [--sheet out.png]
"""
import math
import os
import random
import re
import sys
import unicodedata

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_art as G  # noqa: E402

OUTDIR = "deck"

# ------------------------------------------------------------------ palette
NC = {
    "gold": (232, 190, 64), "bronze": (196, 132, 64), "copper": (184, 104, 60), "iron": (138, 142, 152), "steel": (186, 192, 204),
    "silver": (214, 218, 228), "black": (40, 36, 46), "white": (236, 232, 222), "ivory": (238, 226, 196), "red": (184, 40, 40),
    "crimson": (146, 22, 40), "scarlet": (214, 52, 40), "purple": (112, 48, 146), "royal": (52, 72, 168), "blue": (56, 100, 190),
    "navy": (34, 44, 92), "teal": (36, 132, 132), "green": (52, 128, 64), "jade": (60, 168, 120), "olive": (104, 112, 56),
    "brown": (112, 72, 44), "leather": (132, 90, 52), "tan": (196, 164, 116), "fur": (150, 116, 80), "grey": (120, 120, 128),
    "dark": (60, 54, 66), "orange": (220, 120, 40), "yellow": (240, 210, 70), "pink": (220, 120, 150), "cyan": (80, 220, 240),
    "lime": (140, 230, 90), "magenta": (210, 60, 200), "maroon": (110, 30, 40), "sand": (214, 190, 140), "bone": (226, 214, 186),
    "ice": (180, 226, 250), "obsidian": (34, 30, 44), "lacquer": (60, 30, 36), "cream": (240, 228, 200), "saffron": (236, 150, 40),
    "emerald": (40, 160, 90), "turq": (60, 190, 180), "rust": (150, 70, 40), "plum": (90, 40, 90), "khaki": (176, 160, 110),
}
SKIN = [(242, 206, 172), (226, 180, 140), (200, 150, 108), (168, 116, 80), (132, 88, 60), (96, 64, 46), (70, 48, 38)]
AURA_COL = {
    "lightning": [(255, 250, 170), (140, 210, 255), (255, 255, 255)], "fire": [(255, 200, 60), (255, 120, 30), (230, 60, 20)],
    "frost": [(200, 240, 255), (140, 200, 250), (255, 255, 255)], "holy": [(255, 236, 150), (255, 255, 220), (250, 210, 90)],
    "void": [(150, 60, 220), (80, 20, 140), (220, 140, 255)], "gold": [(255, 220, 90), (255, 250, 200), (220, 160, 40)],
    "plasma": [(90, 240, 255), (240, 90, 255), (255, 255, 255)], "time": [(120, 240, 230), (200, 255, 250), (60, 180, 200)],
    "water": [(90, 170, 240), (180, 230, 255), (50, 120, 200)], "data": [(90, 255, 140), (60, 200, 255), (200, 255, 220)],
    "blood": [(200, 20, 30), (140, 10, 20), (240, 60, 60)], "smoke": [(170, 170, 170), (120, 120, 126), (220, 220, 220)],
    "nature": [(120, 220, 90), (60, 160, 60), (220, 250, 140)], "none": [(255, 255, 255), (220, 220, 220), (255, 255, 255)],
}


def C(c):
    if c is None:
        return None
    if isinstance(c, str):
        return NC[c]
    return tuple(c)


def sh(c, k):
    return G.shade(C(c), k)


class P:
    """A frame canvas with integer pixel helpers."""

    def __init__(self, w):
        self.w = w
        self.img = Image.new("RGBA", (w, w), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def px(self, x, y, c, a=255):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.w:
            self.img.putpixel((x, y), G.rgba(C(c), a))

    def rect(self, x0, y0, x1, y1, c, a=255):
        x0, x1 = sorted((int(round(x0)), int(round(x1))))
        y0, y1 = sorted((int(round(y0)), int(round(y1))))
        self.d.rectangle((x0, y0, x1, y1), fill=G.rgba(C(c), a))

    def line(self, x0, y0, x1, y1, c, w=1, a=255):
        self.d.line((round(x0), round(y0), round(x1), round(y1)), fill=G.rgba(C(c), a), width=w)

    def poly(self, pts, c, a=255):
        self.d.polygon([(round(x), round(y)) for x, y in pts], fill=G.rgba(C(c), a))

    def ell(self, x0, y0, x1, y1, c, a=255):
        self.d.ellipse((round(x0), round(y0), round(x1), round(y1)), fill=G.rgba(C(c), a))

    def arc(self, box, a0, a1, c, w=1, a=255):
        self.d.arc(tuple(round(v) for v in box), a0, a1, fill=G.rgba(C(c), a), width=w)


# ------------------------------------------------------------------ poses
def pose(f):
    return {
        "bob": 1 if f in (1, 3) else 0,
        "lean": {4: -1, 5: 2, 6: -1}.get(f, 0),
        "walk": {2: 1, 3: -1}.get(f, 0),
        "arm": {4: "wind", 5: "strike", 6: "hurt"}.get(f, "idle"),
        "f": f,
    }


ANG = {"idle": 68, "wind": 150, "strike": -12, "hurt": 40}
POLE_ANG = {"idle": 84, "wind": 130, "strike": 4, "hurt": 70}


def vec(a):
    r = math.radians(a)
    return math.cos(r), -math.sin(r)


# ------------------------------------------------------------------ weapons
def draw_weapon(p, fx, hx, hy, kind, ang, S, f):
    """Draw a weapon held at (hx, hy) pointing along angle `ang` (degrees, 90 = up)."""
    ux, uy = vec(ang)
    vx, vy = -uy, ux
    wc = C(S.get("wcol")) or NC["steel"]
    hc = C(S.get("whandle")) or NC["brown"]
    gc = C(S.get("wguard")) or NC["gold"]
    glow = S.get("wglow")

    def P2(t, s=0.0):
        return hx + ux * t + vx * s, hy + uy * t + vy * s

    def seg(t0, t1, c, w=1, s=0.0):
        a, b = P2(t0, s), P2(t1, s)
        p.line(a[0], a[1], b[0], b[1], c, w)

    def blade(t0, t1, c, w=1, curve=0.0):
        n = int(abs(t1 - t0)) + 1
        pts = []
        for i in range(n + 1):
            t = t0 + (t1 - t0) * i / n
            k = (i / n)
            pts.append(P2(t, curve * k * k))
        for i in range(len(pts) - 1):
            p.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c, w)
        return pts

    tip = None
    if kind in ("sword", "gladius", "xiphos", "longsword", "excalibur", "jian", "plasma", "broadsword"):
        L = {"gladius": 8, "xiphos": 8, "sword": 10, "longsword": 13, "excalibur": 13, "jian": 12, "plasma": 13, "broadsword": 12}[kind]
        w = 2 if kind in ("gladius", "broadsword", "excalibur", "plasma") else 1
        seg(-2, 1, hc, 1)
        a, b = P2(1, -2), P2(1, 2)
        p.line(a[0], a[1], b[0], b[1], gc, 1)
        pts = blade(2, L, wc, w)
        hi = P2(3, 0)
        tip = pts[-1]
        if glow:
            for q in pts[::2]:
                fx.px(q[0] + vx, q[1] + vy, glow, 170)
                fx.px(q[0] - vx, q[1] - vy, glow, 120)
        p.px(hi[0], hi[1], "white")
    elif kind in ("scimitar", "sabre", "katana", "khopesh", "kukri", "macuahuitl", "kris"):
        seg(-2, 1, hc, 1)
        if kind == "khopesh":
            pts = blade(1, 6, wc, 2)
            e = pts[-1]
            for i in range(6):
                a2 = math.radians(ang - 90 + i * 30)
                p.px(e[0] + math.cos(a2) * 3 + ux * 2, e[1] - math.sin(a2) * 3 + uy * 2, wc)
            tip = P2(9, 2)
        elif kind == "macuahuitl":
            pts = blade(1, 10, "brown", 3)
            for i in range(2, 10, 2):
                q = P2(i, 2)
                p.px(q[0], q[1], "obsidian")
                q = P2(i, -2)
                p.px(q[0], q[1], "obsidian")
            tip = pts[-1]
        elif kind == "kris":
            pts = []
            for i in range(8):
                pts.append(P2(1 + i, math.sin(i * 1.4) * 1.0))
            for i in range(len(pts) - 1):
                p.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], wc, 1)
            tip = pts[-1]
        else:
            L = {"scimitar": 10, "sabre": 11, "katana": 12, "kukri": 6}[kind]
            cv = {"scimitar": 3.0, "sabre": 2.0, "katana": 1.2, "kukri": -2.5}[kind]
            if kind != "kukri":
                a, b = P2(1, -1.5), P2(1, 1.5)
                p.line(a[0], a[1], b[0], b[1], gc, 1)
            pts = blade(2, L, wc, 2 if kind in ("scimitar", "kukri") else 1, cv)
            tip = pts[-1]
            if glow:
                for q in pts[::2]:
                    fx.px(q[0] + vx, q[1] + vy, glow, 170)
    elif kind in ("axe", "greataxe", "iceaxe"):
        L = 12 if kind != "axe" else 9
        seg(-3, L, hc, 1)
        hd = wc if kind != "iceaxe" else NC["ice"]
        a, b, c2, d2 = P2(L - 4, 0), P2(L, 0), P2(L + 1, -4 if kind == "greataxe" else -3), P2(L - 5, -4 if kind == "greataxe" else -3)
        p.poly([a, b, c2, d2], hd)
        if kind == "greataxe":
            p.poly([P2(L - 3, 0), P2(L, 0), P2(L, 3), P2(L - 3, 2)], hd)
        tip = P2(L, -3)
    elif kind in ("mace", "club", "starmace", "bonemace", "scepter", "cane", "telescope"):
        L = {"mace": 9, "club": 10, "starmace": 10, "bonemace": 9, "scepter": 9, "cane": 10, "telescope": 7}[kind]
        if kind == "club":
            pts = blade(-1, L, "leather", 2)
            e = P2(L, 0)
            p.ell(e[0] - 2, e[1] - 2, e[0] + 2, e[1] + 2, "leather")
        elif kind == "telescope":
            seg(0, L, "brass" if False else NC["bronze"], 2)
            seg(L - 2, L, NC["gold"], 3)
            e = P2(L, 0)
        else:
            seg(-2, L, hc if kind not in ("scepter", "cane") else (gc if kind == "scepter" else NC["black"]), 1)
            e = P2(L, 0)
            if kind == "mace":
                p.ell(e[0] - 2, e[1] - 2, e[0] + 2, e[1] + 2, wc)
                for k in range(4):
                    a2 = math.radians(ang + k * 90 + 45)
                    p.px(e[0] + math.cos(a2) * 3, e[1] - math.sin(a2) * 3, wc)
            elif kind == "starmace":
                for k in range(6):
                    a2 = math.radians(k * 60)
                    p.line(e[0], e[1], e[0] + math.cos(a2) * 3, e[1] - math.sin(a2) * 3, wc, 1)
                p.ell(e[0] - 1, e[1] - 1, e[0] + 1, e[1] + 1, wc)
            elif kind == "bonemace":
                p.ell(e[0] - 2, e[1] - 2, e[0] + 2, e[1] + 2, "bone")
                p.px(e[0] + ux, e[1] + uy, "black")
            elif kind == "scepter":
                p.ell(e[0] - 2, e[1] - 2, e[0] + 2, e[1] + 2, gc)
                p.px(e[0], e[1], C(S.get("gem")) or NC["red"])
            elif kind == "cane":
                p.px(e[0], e[1], "gold")
        tip = e
    elif kind in ("spear", "lance", "iklwa", "halberd", "trident", "bident", "gungnir", "pike", "stake", "naginata"):
        L = {"spear": 15, "lance": 18, "iklwa": 9, "halberd": 15, "trident": 15, "bident": 15, "gungnir": 16, "pike": 19, "stake": 13, "naginata": 13}[kind]
        back = -7 if kind not in ("iklwa",) else -3
        seg(back, L, hc if kind != "gungnir" else NC["dark"], 1)
        e = P2(L, 0)
        if kind in ("spear", "pike", "gungnir"):
            p.poly([P2(L - 1, -1.5), P2(L + 4, 0), P2(L - 1, 1.5)], wc)
            tip = P2(L + 4, 0)
            if kind == "gungnir":
                for k in range(3):
                    q = P2(L - 3 + k, 0)
                    p.px(q[0], q[1], "gold")
        elif kind == "lance":
            p.poly([P2(L - 6, -2), P2(L + 3, 0), P2(L - 6, 2)], wc)
            q = P2(L - 7, 0)
            p.ell(q[0] - 2, q[1] - 2, q[0] + 2, q[1] + 2, gc)
            pen = C(S.get("pennant")) or NC["red"]
            p.poly([P2(L - 9, 0), P2(L - 12, 4), P2(L - 5, 3)], pen)
            tip = P2(L + 3, 0)
        elif kind == "iklwa":
            p.poly([P2(L - 1, -2), P2(L + 6, 0), P2(L - 1, 2)], wc)
            tip = P2(L + 6, 0)
        elif kind == "naginata":
            blade(L, L + 6, wc, 2, 2.0)
            tip = P2(L + 6, 2)
        elif kind == "halberd":
            p.poly([P2(L - 4, 0), P2(L, 0), P2(L, 4), P2(L - 4, 3)], wc)
            p.poly([P2(L, -1), P2(L + 4, 0), P2(L, 1)], wc)
            p.poly([P2(L - 3, 0), P2(L - 1, 0), P2(L - 2, -3)], wc)
            tip = P2(L + 4, 0)
        elif kind == "stake":
            p.poly([P2(L - 1, -1.5), P2(L + 3, 0), P2(L - 1, 1.5)], "bone")
            fx.px(*P2(L + 1, 0), (170, 10, 20), 220)
            tip = P2(L + 3, 0)
        else:  # trident / bident
            prongs = (-2.5, 0, 2.5) if kind == "trident" else (-2, 2)
            a, b = P2(L, -2.5), P2(L, 2.5)
            p.line(a[0], a[1], b[0], b[1], wc, 1)
            for s_ in prongs:
                seg(L, L + 5, wc, 1, s_)
                q = P2(L + 5, s_)
                p.px(q[0], q[1], "white")
            tip = P2(L + 5, 0)
    elif kind in ("staff", "goldstaff", "wasstaff", "hourglass", "orbstaff"):
        L = 14
        col = NC["gold"] if kind == "goldstaff" else (wc if kind != "staff" else hc)
        seg(-9, L, col, 2 if kind == "goldstaff" else 1)
        e = P2(L, 0)
        if kind == "goldstaff":
            for t_ in (-9, L):
                q = P2(t_, 0)
                p.rect(q[0] - 1, q[1] - 1, q[0] + 1, q[1] + 1, "red")
        elif kind == "wasstaff":
            p.poly([P2(L, 0), P2(L + 3, -2), P2(L + 1, 1)], col)
        elif kind == "hourglass":
            p.rect(e[0] - 2, e[1] - 3, e[0] + 2, e[1] + 3, "gold")
            p.rect(e[0] - 1, e[1] - 2, e[0] + 1, e[1] - 1, "sand")
            p.px(e[0], e[1] + 1, "sand")
            fx.px(e[0], e[1], AURA_COL["time"][1], 220)
        elif kind == "orbstaff":
            orb = C(S.get("orb")) or NC["cyan"]
            p.ell(e[0] - 2, e[1] - 2, e[0] + 2, e[1] + 2, orb)
            fx.ell(e[0] - 4, e[1] - 4, e[0] + 4, e[1] + 4, orb, 70)
        tip = e
    elif kind == "bolt":  # Zeus's thunderbolt
        pts = [P2(-3, 0), P2(2, 2), P2(4, -2), P2(8, 1), P2(10, -2), P2(14, 0)]
        for i in range(len(pts) - 1):
            p.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], (255, 236, 110), 2)
        for q in pts:
            fx.px(q[0], q[1], (255, 255, 255), 255)
            fx.px(q[0] + 1, q[1], (180, 230, 255), 180)
        tip = pts[-1]
    elif kind in ("musket", "rifle", "matchlock"):
        L = 13
        a_ = ang if (f != 5 or S.get("rifle_up")) else -2
        ux2, uy2 = vec(a_)
        q0 = (hx - ux2 * 4, hy - uy2 * 4)
        q1 = (hx + ux2 * L, hy + uy2 * L)
        p.line(q0[0], q0[1], hx + ux2 * 2, hy + uy2 * 2, "brown", 2)
        p.line(hx, hy, q1[0], q1[1], NC["iron"], 1)
        tip = q1
        if f == 5:
            fx.ell(q1[0], q1[1] - 2, q1[0] + 4, q1[1] + 2, (255, 220, 120), 230)
            fx.ell(q1[0] + 2, q1[1] - 4, q1[0] + 8, q1[1] + 1, (200, 200, 200), 150)
    elif kind == "armcannon":
        L = 7
        a, b = P2(-1, 0), P2(L, 0)
        p.line(a[0], a[1], b[0], b[1], wc, 4)
        p.line(a[0], a[1], b[0], b[1], sh(wc, 0.7), 2)
        e = P2(L + 1, 0)
        gl = C(S.get("wglow")) or NC["cyan"]
        fx.px(e[0], e[1], gl, 255)
        tip = e
        if f == 5:
            fx.ell(e[0] - 2, e[1] - 3, e[0] + 8, e[1] + 3, gl, 200)
    elif kind == "fan":  # Shingen's war fan
        seg(-2, 6, "lacquer", 1)
        e = P2(8, 0)
        p.ell(e[0] - 3, e[1] - 3, e[0] + 3, e[1] + 3, "black")
        p.ell(e[0] - 2, e[1] - 2, e[0] + 2, e[1] + 2, "gold")
        p.px(e[0], e[1], "red")
        tip = e
    elif kind == "bow":
        # held upright beside the hand; the strike looses an arrow
        bx = hx + 1
        col = wc if S.get("wcol") else NC["brown"]
        for i in range(-6, 7):
            off = 2 - (i * i) / 18.0
            p.px(bx + off, hy + i, col)
        p.line(bx, hy - 6, bx - (2 if f == 4 else 0), hy, (230, 230, 210))
        p.line(bx - (2 if f == 4 else 0), hy, bx, hy + 6, (230, 230, 210))
        if f in (4, 5):
            x0 = bx - 3 if f == 4 else bx + 3
            p.line(x0, hy, x0 + 9, hy, "tan")
            p.px(x0 + 9, hy, "steel")
        tip = (bx + 9, hy)
    elif kind == "pennant":  # a plain swallow-tail banner on a pole, flying clear of the face (no emblem)
        L = 17
        seg(-7, L, hc, 1)
        fc = C(S.get("flag_col")) or NC["red"]
        cloth = [P2(L - 1, 0), P2(L - 1, 10), P2(L - 4, 7), P2(L - 7, 10), P2(L - 7, 0)]
        p.poly(cloth, fc)
        a, b = P2(L - 7, 0), P2(L - 7, 10)
        p.line(a[0], a[1], b[0], b[1], sh(fc, 0.7), 1)
        a, b = P2(L - 1, 1), P2(L - 1, 9)
        p.line(a[0], a[1], b[0], b[1], sh(fc, 1.2), 1)
        k = P2(L + 1, 0)
        p.px(k[0], k[1], gc)  # the finial
        tip = P2(L + 1, 0)
    elif kind == "pistol":  # a flintlock or service pistol: grip, short barrel, a flash on the strike
        dk = NC["obsidian"]
        seg(-1, 2, dk, 2)
        seg(2, 6, dk, 1)
        a, b = P2(-1, 1), P2(-2, 3)
        p.line(a[0], a[1], b[0], b[1], hc, 2)
        tip = P2(6, 0)
        if f == 5:
            fx.ell(tip[0] - 1, tip[1] - 2, tip[0] + 3, tip[1] + 2, (255, 220, 120), 230)
    elif kind == "brush":  # a calligraphy brush: bamboo handle, black tip
        seg(-3, 7, "tan", 1)
        p.poly([P2(7, -1), P2(11, 0), P2(7, 1)], "black")
        tip = P2(11, 0)
    elif kind == "drumstick":  # a roast leg of meat
        seg(-2, 4, "bone", 1)
        e = P2(7, 0)
        p.ell(e[0] - 3, e[1] - 2, e[0] + 2, e[1] + 3, (150, 88, 46))
        p.px(e[0] - 1, e[1], (196, 128, 70))
        tip = e
    elif kind == "ankh":  # the gold key of life
        seg(-2, 6, gc, 1)
        a, b = P2(6, -2), P2(6, 2)
        p.line(a[0], a[1], b[0], b[1], gc, 1)
        e = P2(8.5, 0)
        p.ell(e[0] - 2, e[1] - 2, e[0] + 2, e[1] + 2, gc)
        p.px(e[0], e[1], (0, 0, 0), 0)
        tip = P2(11, 0)
    elif kind == "map":  # a rolled campaign map, held crosswise
        a, b = P2(1, -4), P2(1, 4)
        p.line(a[0], a[1], b[0], b[1], "cream", 2)
        p.px(a[0], a[1], "tan")
        p.px(b[0], b[1], "tan")
        tip = P2(1, 0)
    elif kind == "binoculars":  # field glasses
        seg(0, 3, "obsidian", 1, -1)
        seg(0, 3, "obsidian", 1, 1)
        for s_ in (-1, 1):
            q = P2(3, s_)
            p.px(q[0], q[1], (150, 200, 220))
        tip = P2(3, 0)
    elif kind == "vsign":  # two fingers raised from the hand
        sk = skin_of(S)
        p.line(hx - 1, hy - 1, hx - 2, hy - 4, sk, 1)
        p.line(hx + 1, hy - 1, hx + 2, hy - 4, sk, 1)
        tip = (hx, hy - 4)
    elif kind == "none":
        tip = (hx, hy)
    return tip


# ------------------------------------------------------------------ the humanoid
def head_geo(X, Y):
    return X - 3, X + 4, Y - 20, Y - 13  # L, R, T, B


def draw_cape(p, fx, X, Y, S, ps, seated=False):
    kind = S.get("cape", "none")
    if kind == "none":
        return
    col = C(S.get("cape_col")) or NC["red"]
    sway = {0: 0, 1: 1, 2: 2, 3: 1, 4: -1, 5: 3, 6: 0}.get(ps["f"], 0)
    top = Y - 12
    bot = Y + (9 if not seated else 3)
    if kind == "short":
        bot = Y - 1
    back = 5 + sway + (2 if kind in ("royal", "long", "energy", "stars") else 0)
    pts = [(X - 3, top), (X + 1, top), (X - 1, bot), (X - back - 2, bot + 1), (X - back, (top + bot) / 2)]
    p.poly(pts, col)
    p.poly([(X - 3, top + 1), (X - back + 1, (top + bot) / 2), (X - back - 1, bot)], sh(col, 0.72))
    if kind == "fur":
        for i in range(-4, 2):
            p.px(X + i, top, "white" if (i % 2) else "fur")
        p.rect(X - 4, top - 1, X + 2, top + 1, "fur")
    if kind == "royal":
        p.rect(X - 4, top - 1, X + 2, top + 1, "white")
        for i in range(-4, 3, 2):
            p.px(X + i, top, "black")
        for x in range(int(X - back - 2), int(X - 1)):
            p.px(x, bot, "gold")
    if kind == "tattered":
        for k in range(4):
            p.px(X - back - 1 + k * 2, bot + 1, (0, 0, 0), 0)
            p.px(X - back + k * 2, bot, (0, 0, 0), 0)
    if kind in ("energy", "stars"):
        rnd = random.Random(ps["f"] * 7 + 3)
        for k in range(8 if kind == "stars" else 5):
            t = rnd.random()
            y = top + 2 + (bot - top - 2) * rnd.random()
            x = X - 1 - (back) * t
            fx.px(x, y, (255, 255, 255) if kind == "stars" else AURA_COL[S.get("aura", "plasma")][0], 230)
    if kind == "feather":
        for k in range(5):
            y = top + 2 + k * 3
            p.line(X - 2, y, X - back - 1, y + 2, sh(col, 1.15), 1)


def draw_back(p, fx, X, Y, S, ps):
    ex = S.get("extras", [])
    f = ps["f"]
    if "hussar_wings" in ex:
        for k in range(2):
            x = X - 4 - k * 2
            p.line(x, Y - 4, x - 3, Y - 26, "brown", 1)
            for i in range(0, 20, 2):
                p.px(x - 1 - i * 0.15, Y - 6 - i, "white")
                p.px(x - 2 - i * 0.15, Y - 6 - i, "white")
    if "angel_wings" in ex or "valk_wings" in ex:
        flap = -2 if f in (1, 3, 5) else 0
        col = C(S.get("wing_col")) or NC["white"]
        p.poly([(X - 2, Y - 11), (X - 14, Y - 22 + flap), (X - 12, Y - 8 + flap), (X - 6, Y - 3)], col)
        for i in range(3):
            p.line(X - 4 - i * 3, Y - 8 + i, X - 12 - i, Y - 18 + flap + i * 3, sh(col, 0.8), 1)
    if "bat_wings" in ex:
        flap = -2 if f in (1, 3, 5) else 0
        p.poly([(X - 2, Y - 11), (X - 15, Y - 20 + flap), (X - 13, Y - 13), (X - 15, Y - 6 + flap), (X - 5, Y - 4)], "obsidian")
    if "sashimono" in ex:
        col = C(S.get("banner_col")) or NC["white"]
        p.line(X - 2, Y - 6, X - 2, Y - 30, "lacquer", 1)
        p.rect(X - 7, Y - 30, X - 3, Y - 20, col)
        mon = C(S.get("banner_mark")) or NC["black"]
        p.ell(X - 6, Y - 27, X - 4, Y - 24, mon)
    if "banner" in ex:
        col = C(S.get("banner_col")) or NC["white"]
        mark = C(S.get("banner_mark")) or NC["gold"]
        sway = 1 if f in (1, 3) else 0
        p.line(X - 4, Y + 4, X - 4, Y - 32, "brown", 1)
        p.px(X - 4, Y - 33, "gold")
        p.poly([(X - 5, Y - 31), (X - 16, Y - 30 + sway), (X - 15, Y - 22 + sway), (X - 5, Y - 23)], col)
        p.rect(X - 12, Y - 28 + sway, X - 9, Y - 25 + sway, mark)
    if "scarf" in ex:  # a long white scarf streaming behind (the Red Baron)
        sw = (0, 1, 2, 1, -1, 2, 0, 0)[f]
        p.poly([(X - 1, Y - 13), (X - 1, Y - 11), (X - 7, Y - 9 + sw), (X - 11, Y - 10 + sw), (X - 8, Y - 12 + sw)], "white")
        p.line(X - 2, Y - 12, X - 10, Y - 10 + sw, (206, 206, 214), 1)
    if "quiver" in ex:
        p.line(X - 4, Y - 12, X - 2, Y - 2, "leather", 2)
        for k in range(3):
            p.px(X - 5 + k, Y - 13 - k % 2, "white")
    if "multihead" in ex:  # Ravana's ten heads: a fan of crowned heads behind the main one
        L, R, T, B = head_geo(X, Y)
        sk = skin_of(S)
        for k, (dx, dy) in enumerate([(-5, -2), (-9, 0), (-12, 3), (-14, 7), (4, -4), (6, -1), (8, 2), (9, 6), (-3, -6)]):
            hx, hy = L + dx, T + dy
            p.rect(hx, hy, hx + 5, hy + 5, sk)
            p.rect(hx, hy - 1, hx + 5, hy, "gold")
            p.px(hx + 1, hy - 2, "gold")
            p.px(hx + 4, hy - 2, "gold")
            p.px(hx + 4, hy + 2, "black")
            fx.px(hx + 4, hy + 2, (255, 80, 40), 200)
    if "halo" in ex:
        L, R, T, B = head_geo(X, Y)
        fx.arc((L - 2, T - 5, R + 2, T - 1), 0, 360, (255, 230, 120), 1, 230)
    if "sun_halo" in ex:
        L, R, T, B = head_geo(X, Y)
        cx, cy = (L + R) / 2 - 1, T + 3
        rot = f * 9
        for k in range(12):
            a = math.radians(k * 30 + rot)
            r0, r1 = 7, 11 + (k % 2) * 2
            p.line(cx + math.cos(a) * r0, cy + math.sin(a) * r0, cx + math.cos(a) * r1, cy + math.sin(a) * r1, "gold", 1)
        p.arc((cx - 7, cy - 7, cx + 7, cy + 7), 0, 360, "yellow", 1)
        fx.ell(cx - 11, cy - 11, cx + 11, cy + 11, (255, 210, 80), 40)
    if "clock_halo" in ex:
        L, R, T, B = head_geo(X, Y)
        cx, cy = (L + R) / 2 - 2, T + 3
        p.arc((cx - 9, cy - 9, cx + 9, cy + 9), 0, 360, "gold", 2)
        for k in range(12):
            a = math.radians(k * 30)
            p.px(cx + math.cos(a) * 7, cy + math.sin(a) * 7, "cream")
        a = math.radians(f * 45 - 90)
        p.line(cx, cy, cx + math.cos(a) * 6, cy + math.sin(a) * 6, "cyan", 1)
        a = math.radians(f * 4 - 90)
        p.line(cx, cy, cx + math.cos(a) * 4, cy + math.sin(a) * 4, "cyan", 1)
    if "ravens" in ex:
        for k, (dx, dy) in enumerate([(-12, -26), (8, -28)]):
            fl = (f + k) % 2
            x, y = X + dx, Y + dy + fl
            p.rect(x, y, x + 3, y + 1, "obsidian")
            p.px(x + 4, y, "obsidian")
            p.px(x + 1, y - 1 - fl, "obsidian")
            p.px(x + 2, y + 2 - fl * 2, "obsidian")
            fx.px(x + 3, y, (255, 230, 90), 220)
    if "cubes" in ex:  # nanite swarm
        rnd = random.Random(f * 13 + 5)
        for k in range(12):
            a = rnd.random() * math.tau + f * 0.4
            r = 9 + rnd.random() * 7
            x, y = X + math.cos(a) * r, Y - 10 + math.sin(a) * r * 0.9
            p.rect(x, y, x + 1, y + 1, "steel" if k % 3 else "cyan")
    if "four_arms" in ex:  # the extra pair, behind the body
        sk = skin_of(S)
        up = 2 if f in (4, 5) else 0
        p.line(X - 2, Y - 9, X - 7, Y - 15 - up, sk, 2)
        p.line(X + 2, Y - 9, X + 7, Y - 16 - up, sk, 2)
        fx.px(X - 7, Y - 16 - up, (120, 255, 140), 230)
        fx.px(X + 7, Y - 17 - up, (120, 255, 140), 230)


def skin_of(S):
    s = S.get("skin", 2)
    return SKIN[s] if isinstance(s, int) else C(s)


def draw_legs(p, X, Y, S, ps, seated=False):
    legs = C(S.get("legs")) or sh(C(S.get("main", "red")), 0.6)
    boots = C(S.get("boots")) or NC["leather"]
    armor = S.get("armor", "plate")
    if seated:
        p.rect(X - 1, Y, X + 4, Y + 2, legs)
        p.rect(X + 3, Y + 2, X + 5, Y + 8, legs)
        p.rect(X + 3, Y + 7, X + 6, Y + 9, boots)
        return
    w = ps["walk"]
    g = Y + 10
    for side, (x0, dx) in enumerate([(X - 3, -w), (X + 1, w)]):
        col = legs if side else sh(legs, 0.8)
        bc = boots if side else sh(boots, 0.8)
        p.rect(x0, Y + 1, x0 + 2, Y + 5, col)
        p.line(x0 + 1, Y + 5, x0 + 1 + dx * 2, g - 2, col, 3)
        fxp = x0 + dx * 2
        p.rect(fxp, g - 2, fxp + 3, g, bc)
        if armor in ("plate", "mail", "power", "gothic"):
            p.px(x0 + 1, Y + 5, "white")
    if armor in ("robe", "regal", "toga", "longcoat", "hanfu", "dress"):
        mc = C(S.get("main"))
        tc = C(S.get("trim")) or NC["gold"]
        hem = Y + (9 if armor != "longcoat" else 6)
        p.poly([(X - 5, Y - 1), (X + 5, Y - 1), (X + 6 + w, hem), (X - 6 - w, hem)], mc if armor != "longcoat" else sh(mc, 0.95))
        p.line(X - 6 - w, hem, X + 6 + w, hem, tc, 1)
        if armor in ("regal", "hanfu"):
            p.line(X + 1, Y, X + 2, hem, tc, 1)


def _emblem(p, x0, x1, y0, y1, em, ec):
    """Heraldry in a box (a surcoat or a shield): "bends", three diagonal stripes (Lancelot), or "lions3", three gold
    beasts one above another (Richard)."""
    if em == "bends":
        for x in range(x0, x1 + 1):
            for d in (-4, 0, 4):
                y = y0 + (x - x0) + d
                if y0 <= y <= y1:
                    p.px(x, y, ec)
    elif em == "lions3":
        step = max(2, (y1 - y0) // 3)
        for k in range(3):
            yy = y0 + 1 + k * step
            p.rect(x0 + 1, yy, x1 - 2, yy, ec)
            p.px(x1 - 1, yy - 1, ec)
            p.px(x0 + 1, yy + 1, ec)


def draw_torso(p, fx, X, Y, S, ps):
    a = S.get("armor", "plate")
    mc = C(S.get("main")) or NC["red"]
    tc = C(S.get("trim")) or NC["gold"]
    mt = C(S.get("metal")) or NC["steel"]
    sk = skin_of(S)
    top, bot = Y - 12, Y
    wide = 1 if (a in ("power", "plate", "gothic", "fur") or S.get("stout")) else 0
    p.rect(X - 4 - wide, top + 1, X + 4 + wide, bot, mc)
    p.rect(X - 3 - wide, top, X + 3 + wide, top + 1, mc)
    p.rect(X, top - 1, X + 1, top, sk)  # neck
    if a in ("cuirass", "muscle"):
        p.rect(X - 4, top + 1, X + 4, bot - 2, mt)
        p.px(X + 2, top + 4, sh(mt, 1.25))
        p.px(X + 3, top + 4, sh(mt, 1.25))
        p.line(X + 1, top + 6, X + 3, top + 6, sh(mt, 0.75))
        p.px(X + 2, top + 8, sh(mt, 0.8))
        for k in range(5):  # pteruges
            p.rect(X - 4 + k * 2, bot - 2, X - 4 + k * 2, bot + 2, tc if k % 2 else mc)
    elif a == "plate" or a == "gothic":
        p.rect(X - 4 - wide, top + 1, X + 4 + wide, bot, mt)
        for yy in (top + 5, top + 8, bot - 1):
            p.line(X - 4, yy, X + 4, yy, sh(mt, 0.7))
        p.ell(X + 1, top - 1, X + 6, top + 4, mt)  # pauldron
        p.px(X + 4, top, "white")
        p.px(X + 2, top + 3, "white")
        if S.get("surcoat"):
            sc = C(S["surcoat"])
            p.rect(X - 3, top + 2, X + 3, bot + 3, sc)
            em = S.get("emblem")
            if em == "cross":
                p.rect(X, top + 3, X + 1, top + 9, C(S.get("emblem_col")) or NC["red"])
                p.rect(X - 2, top + 5, X + 3, top + 6, C(S.get("emblem_col")) or NC["red"])
            elif em == "lions":
                p.rect(X - 3, top + 2, X, top + 5, "red")
                p.rect(X + 1, top + 6, X + 3, bot, "red")
                p.rect(X + 1, top + 2, X + 3, top + 5, "royal")
                p.rect(X - 3, top + 6, X, bot, "royal")
                p.px(X - 2, top + 3, "gold")
                p.px(X + 2, top + 3, "yellow")
                p.px(X + 2, top + 8, "gold")
            elif em in ("bends", "lions3"):
                _emblem(p, X - 3, X + 3, top + 2, bot + 2, em, C(S.get("emblem_col")) or NC["red"])
            elif em == "fleur":
                p.px(X + 1, top + 4, "gold")
                p.rect(X, top + 5, X + 2, top + 5, "gold")
                p.px(X + 1, top + 6, "gold")
            p.rect(X - 4, bot - 1, X + 4, bot, C(S.get("belt")) or NC["leather"])
    elif a == "mail":
        p.rect(X - 4, top + 1, X + 4, bot + 2, mt)
        for yy in range(top + 2, bot + 2, 2):
            for xx in range(X - 4 + (yy % 4) // 2, X + 5, 2):
                p.px(xx, yy, sh(mt, 0.7))
        if S.get("surcoat"):
            sc = C(S["surcoat"])
            p.rect(X - 3, top + 3, X + 3, bot + 3, sc)
            if S.get("emblem") in ("bends", "lions3"):
                _emblem(p, X - 3, X + 3, top + 3, bot + 2, S["emblem"], C(S.get("emblem_col")) or NC["red"])
            if S.get("emblem") == "cross":
                ec = C(S.get("emblem_col")) or NC["red"]
                p.rect(X, top + 4, X + 1, top + 10, ec)
                p.rect(X - 2, top + 6, X + 3, top + 7, ec)
    elif a == "lamellar":
        for yy in range(top + 2, bot + 3, 2):
            for xx in range(X - 4, X + 5, 2):
                p.px(xx, yy, sh(mc, 0.65))
        p.line(X - 4, top + 1, X + 4, top + 1, tc)
        p.rect(X - 5, bot - 1, X + 5, bot + 3, mc)
        for xx in range(X - 5, X + 6, 2):
            p.px(xx, bot + 2, tc)
        p.ell(X + 1, top - 1, X + 6, top + 4, mc)
        p.px(X + 3, top + 1, tc)
    elif a in ("robe", "regal", "toga", "hanfu", "dress"):
        p.line(X + 1, top + 1, X + 3, bot, tc)
        if a == "regal":
            p.rect(X - 4, top, X + 4, top + 2, "white")
            for k in range(-4, 5, 2):
                p.px(X + k, top + 1, "black")
        if a == "toga":
            p.line(X - 4, top + 2, X + 4, bot - 2, "white", 2)
        if a == "hanfu":
            p.line(X + 3, top + 1, X - 1, top + 6, tc, 1)
        p.rect(X - 4, bot - 2, X + 4, bot - 1, tc)
    elif a in ("coat", "longcoat", "buffcoat", "uniform"):
        p.line(X + 3, top + 1, X + 3, bot, tc)
        for yy in range(top + 2, bot, 2):
            p.px(X + 2, yy, "gold")
        p.rect(X + 1, top, X + 4, top + 2, tc)  # collar / lapel
        if S.get("epaulets", True):
            p.rect(X + 2, top - 1, X + 6, top, "gold")
            p.px(X + 6, top + 1, "gold")
        if S.get("sash"):
            p.line(X - 4, top + 2, X + 4, bot - 2, C(S["sash"]), 2)
        if S.get("strap"):  # a cross-strap over the shoulder to the belt
            p.line(X + 3, top + 1, X - 3, bot - 1, C(S["strap"]), 1)
        if S.get("collar_tabs"):  # coloured collar tabs edged in gold
            p.rect(X + 2, top, X + 4, top + 1, C(S["collar_tabs"]))
            p.px(X + 4, top, "gold")
            p.px(X + 2, top + 1, "gold")
        p.rect(X - 4, bot - 1, X + 4, bot, C(S.get("belt")) or NC["white"])
        if a == "longcoat":
            p.poly([(X - 4, bot), (X - 8, bot + 8), (X - 3, bot + 6)], mc)
    elif a == "fur":
        for k in range(-5, 6, 2):
            p.px(X + k, top, "white")
            p.px(X + k, bot + 1, sh(mc, 0.7))
        p.rect(X - 5, top, X + 5, top + 2, "white" if S.get("white_fur") else sh(mc, 1.2))
        p.rect(X - 4, bot - 1, X + 4, bot, "leather")
    elif a == "bare":
        p.rect(X - 4, top + 1, X + 4, bot, sk)
        p.px(X + 2, top + 4, sh(sk, 1.15))
        p.line(X - 3, top + 7, X + 3, top + 7, sh(sk, 0.85))
        p.rect(X - 4, bot - 2, X + 4, bot + 2, mc)  # loincloth / kilt
        p.line(X - 4, bot - 2, X + 4, bot - 2, tc)
        if S.get("necklace"):
            p.line(X - 2, top + 1, X + 3, top + 3, C(S["necklace"]), 1)
    elif a == "power":
        p.rect(X - 5, top + 1, X + 5, bot, mt)
        p.rect(X - 5, top + 1, X + 5, top + 3, mc)
        p.ell(X, top - 3, X + 8, top + 4, mc)  # big pauldron
        p.px(X + 4, top - 2, "white")
        p.line(X - 4, top + 7, X + 4, top + 7, sh(mt, 0.65))
        gl = AURA_COL[S.get("aura", "plasma")][0]
        p.px(X + 2, top + 5, gl)
        fx.px(X + 2, top + 5, gl, 255)
        fx.px(X + 3, top + 5, gl, 140)
    elif a == "chitin":
        for yy in range(top + 1, bot + 1, 3):
            p.line(X - 4, yy, X + 4, yy, sh(mc, 1.3))
    elif a == "tunic":
        p.rect(X - 4, bot - 1, X + 4, bot, C(S.get("belt")) or NC["leather"])
        p.px(X + 1, bot - 1, "gold")
        p.rect(X - 5, bot, X + 5, bot + 3, mc)
    if S.get("necklace") and a != "bare":
        p.line(X - 2, top + 1, X + 3, top + 3, C(S["necklace"]), 1)
    if S.get("gold_chest"):
        p.rect(X - 2, top + 2, X + 3, top + 5, "gold")
        p.px(X + 1, top + 3, C(S.get("gem")) or NC["red"])


def draw_head(p, fx, X, Y, S, ps):
    L, R, T, B = head_geo(X, Y)
    sk = skin_of(S)
    hair = C(S.get("hair")) or NC["brown"]
    hs = S.get("hairstyle", "short")
    special = S.get("headtype", "human")
    if special == "jackal":  # Anubis
        p.rect(L, T + 1, R, B, "obsidian")
        p.poly([(R - 1, T + 3), (R + 5, T + 5), (R + 5, T + 7), (R - 1, T + 7)], "obsidian")
        p.poly([(L + 1, T + 1), (L + 2, T - 6), (L + 4, T + 1)], "obsidian")
        p.poly([(L + 3, T + 1), (L + 5, T - 5), (L + 6, T + 1)], "obsidian")
        p.px(L + 4, T - 2, "gold")
        p.px(R, T + 3, "gold")
        fx.px(R, T + 3, (255, 220, 90), 255)
        return
    if special == "monkey":  # Sun Wukong
        p.rect(L, T, R, B, "brown")
        p.rect(L + 3, T + 2, R + 1, B, "tan")
        p.px(R - 1, T + 3, "black")
        p.px(R + 1, T + 5, sh(NC["tan"], 0.8))
        p.px(L + 1, T + 3, "tan")
        return
    if special == "robot":
        mt = C(S.get("metal")) or NC["steel"]
        p.rect(L, T, R, B, mt)
        p.rect(L + 3, T + 3, R + 1, T + 4, "obsidian")
        gl = C(S.get("eye")) or NC["cyan"]
        p.line(L + 4, T + 3, R + 1, T + 3, gl)
        fx.line(L + 4, T + 3, R + 1, T + 3, gl, 1, 255)
        p.rect(L, B - 1, R, B, sh(mt, 0.7))
        p.px(L + 1, T - 1, mt)
        p.px(L + 1, T - 2, "red")
        return
    p.rect(L, T, R, B, sk)
    p.px(R + 1, T + 4, sk)  # nose
    p.px(L + 3, T + 3, sh(sk, 0.82))  # ear
    p.px(L + 3, T + 4, sh(sk, 0.82))
    p.px(R - 1, B - 1, sh(sk, 0.72))  # mouth
    p.line(L + 1, B, R - 1, B, sh(sk, 0.85))  # jaw shade
    ey = T + 3
    eye = C(S.get("eye"))
    p.px(R - 1, ey, "white" if not eye else eye)
    p.px(R, ey, "black" if not eye else eye)
    if eye:
        fx.px(R, ey, eye, 255)
        fx.px(R + 1, ey, eye, 120)
    p.px(R - 1, ey - 1, sh(hair, 0.7))
    p.px(R, ey - 1, sh(hair, 0.7))
    # hair
    if hs == "shavedbraid":  # shaved sides, a strip on top and a braid down the back (Ragnar)
        p.rect(L + 1, T - 1, R - 1, T, hair)
        p.line(L, T, L - 2, T + 7, sh(hair, 0.85), 1)
        p.px(L - 2, T + 8, "leather")
        for yy in range(T + 2, T + 6):
            p.px(L + 1, yy, sh(sk, 0.85))
    if hs == "receding":  # a high forehead, the hair swept back from it (Mao, Eisenhower)
        p.rect(L, T - 1, L + 3, T, hair)
        p.rect(L, T, L + 1, T + 5, hair)
    if hs == "swept":  # thick hair brushed straight back (Stalin)
        p.rect(L - 1, T - 2, R - 1, T, hair)
        p.rect(L - 1, T, L + 1, T + 5, hair)
        p.px(R, T - 1, hair)
    if hs not in ("bald", "shavedbraid", "receding", "swept"):
        p.rect(L, T - 1, R, T, hair)
        p.rect(L, T, L + 2, T + 4, hair)
        if hs in ("long", "braids", "wild", "mane"):
            p.rect(L - 1, T, L + 1, T + 9, hair)
            if hs == "wild":
                for k in range(5):
                    p.px(L - 2, T + k * 2, hair)
                    p.px(L + k, T - 2, hair)
            if hs == "braids":
                p.line(L, T + 8, L, T + 13, sh(hair, 0.8), 1)
                p.line(R - 2, B, R - 2, B + 4, sh(hair, 0.8), 1)
                p.px(R - 2, B + 5, "gold")
        if hs == "forelock":  # side-parted, a lock falling across the brow
            p.line(L + 2, T + 1, R - 1, T + 2, hair)
            p.px(R - 2, T + 3, hair)
        if hs == "topknot":
            p.rect(L + 1, T - 3, L + 3, T - 1, hair)
        if hs == "ponytail":
            p.line(L, T + 1, L - 3, T + 7, hair, 2)
        if hs == "bob":
            p.rect(L - 1, T - 1, R - 1, T + 5, hair)
            p.rect(L + 4, T + 1, R, T + 2, hair)
        if hs == "tuft":
            p.px(R - 2, T - 2, hair)
            p.px(R - 1, T - 3, hair)
        if hs == "flame":  # Hades: blue fire for hair
            for k in range(6):
                fx.px(L + k, T - 2 - (k + ps["f"]) % 3, (110, 170, 255), 230)
                fx.px(L + k + 1, T - 1, (160, 220, 255), 200)
    # beard
    bd = S.get("beard", "none")
    bc = C(S.get("beard_col")) or hair
    if bd == "stubble":
        for xx in range(L + 3, R + 1, 2):
            p.px(xx, B, sh(sk, 0.7))
    elif bd == "short":
        p.rect(L + 3, B - 1, R, B + 1, bc)
    elif bd == "full":
        p.rect(L + 2, B - 2, R + 1, B + 2, bc)
        p.px(R, B - 2, sk)
    elif bd == "long":
        p.rect(L + 2, B - 2, R + 1, B + 5, bc)
        p.px(R, B - 2, sk)
    elif bd == "curled":  # Assyrian / Persian square curled beard
        p.rect(L + 2, B - 2, R + 1, B + 6, bc)
        for yy in range(B - 1, B + 7, 2):
            for xx in range(L + 2 + (yy % 2), R + 2, 2):
                p.px(xx, yy, sh(bc, 0.65))
    elif bd == "braided":
        p.rect(L + 3, B - 1, R + 1, B + 2, bc)
        p.line(R, B + 2, R, B + 6, bc, 1)
        p.px(R, B + 7, "gold")
    elif bd == "goatee":
        p.rect(R - 1, B - 1, R, B + 2, bc)
        p.rect(R - 1, B - 2, R + 1, B - 2, bc)
    elif bd == "moustache":
        p.rect(R - 2, B - 2, R + 1, B - 2, bc)
    elif bd == "toothbrush":  # a short, square clip under the nose
        p.rect(R, B - 2, R + 1, B - 2, bc)
        p.px(R, B - 1, bc)
    elif bd == "big_moustache":
        p.rect(R - 3, B - 2, R + 2, B - 2, bc)
        p.px(R + 2, B - 1, bc)
        p.px(R - 3, B - 1, bc)
        p.px(R + 2, B, bc)
    elif bd == "fu":
        p.rect(R - 2, B - 2, R + 1, B - 2, bc)
        p.line(R + 1, B - 2, R + 1, B + 3, bc)
        p.line(R - 2, B, R - 2, B + 2, bc)
    elif bd == "sideburns":
        p.rect(L + 3, T + 4, L + 4, B, bc)
    elif bd == "chincurtain":  # a fringe of beard along the jaw, no moustache (Lincoln)
        p.rect(L + 3, T + 5, L + 4, B, bc)
        p.rect(L + 4, B, R + 1, B + 2, bc)
        p.px(R + 1, B - 1, bc)
    elif bd == "wispy":  # a thin moustache and a long, sparse goatee (Ho Chi Minh)
        p.px(R, B - 2, bc)
        p.px(R - 2, B - 2, bc)
        p.line(R - 1, B, R - 1, B + 4, bc, 1)
        p.px(R, B + 2, bc)
    # face extras
    ex = S.get("extras", [])
    if "eyepatch" in ex:
        p.line(L, T + 2, R, T + 2, "black")
        p.rect(R - 1, ey, R, ey + 1, "black")
    if "warpaint" in ex:
        wp = C(S.get("paint")) or NC["red"]
        p.line(L + 3, ey + 1, R + 1, ey + 1, wp)
        p.px(R, ey + 2, wp)
    if "scar" in ex:
        p.line(R - 2, T + 1, R, T + 5, sh(sk, 0.6))
    if "veins" in ex:
        fx.px(L + 2, T + 5, (120, 255, 140), 200)
        fx.px(L + 4, T + 1, (120, 255, 140), 200)
    f = ps["f"]
    if "kohl" in ex:  # lined eyes and a stroke of eye shadow (Cleopatra)
        p.px(R - 2, ey, "black")
        p.px(R + 1, ey - 1, "black")
        p.px(R - 1, ey - 1, "turq")
        p.px(R, ey - 1, "turq")
    if "mole" in ex:
        p.px(R - 2, B, (92, 60, 46))
    if "grin" in ex:  # a broad smile
        p.line(R - 3, B - 1, R, B - 1, "white")
        p.px(R - 4, B - 2, sh(sk, 0.72))
    if "ruff" in ex:  # a starched lace ruff under the chin (Elizabeth I)
        p.rect(L, B, R + 2, B + 2, "white")
        p.px(L - 1, B + 1, "white")
        p.px(R + 3, B + 1, "white")
        for xx in range(L, R + 3, 2):
            p.px(xx, B + 1, (196, 196, 206))
    if "neckscarf" in ex:  # a white silk scarf at the throat (the Red Baron)
        p.rect(X - 1, B, X + 3, B + 1, "white")
    if "bowtie" in ex:
        tc = C(S.get("tie_col")) or NC["black"]
        p.rect(X + 2, Y - 12, X + 4, Y - 11, tc)
        p.px(X + 3, Y - 12, sh(tc, 0.7))
    if "medals" in ex:  # the stars of his orders on the breast (Nelson)
        for (mx, my, mc_) in ((X - 1, Y - 8, "silver"), (X + 1, Y - 9, "gold"), (X - 1, Y - 5, "gold"), (X + 1, Y - 6, "silver")):
            p.px(mx, my, mc_)
            p.px(mx + 1, my, sh(C(mc_), 0.75))
    if "cigar" in ex:  # a fat cigar with a glowing tip and a curl of smoke
        p.line(R + 1, B - 1, R + 3, B - 1, (120, 76, 44))
        fx.px(R + 4, B - 1, (255, 140, 50), 255)
        for k in range(3):
            fx.px(R + 4 + (k + f) % 2, B - 3 - k * 2 - f % 2, (210, 210, 210), 150 - k * 35)
    if "pipe" in ex:  # a curved pipe (Stalin)
        p.px(R + 1, B - 1, (60, 40, 30))
        p.px(R + 2, B - 1, (60, 40, 30))
        p.rect(R + 3, B - 3, R + 4, B - 1, (110, 70, 40))
        fx.px(R + 3, B - 3, (255, 140, 50), 200)
        for k in range(3):
            fx.px(R + 3 + (k + f) % 2, B - 5 - k * 2 - f % 2, (210, 210, 210), 140 - k * 35)
    if "fuses" in ex:  # lit slow-match tucked under the hat (Blackbeard)
        for (x0, y0) in ((L - 1, T + 1), (R + 1, T)):
            p.line(x0, y0, x0 - 1, y0 + 4, (150, 140, 120), 1)
            fx.px(x0 - 1, y0 + 5, (255, 150, 50), 255)
            fx.px(x0 - 1 + f % 2, y0 + 2 - f % 3, (190, 190, 190), 150)
    if "cyber_eye" in ex:
        p.rect(R - 2, ey - 1, R, ey + 1, "steel")
        p.px(R, ey, "red")
        fx.px(R, ey, (255, 60, 40), 255)
        fx.px(R + 1, ey, (255, 60, 40), 150)


# --- headgear: (p, fx, L, R, T, B, S, ps)
def hg_laurel(p, fx, L, R, T, B, S, ps):
    for x in range(L, R + 2):
        p.px(x, T, "green" if x % 2 else "jade")
        if x % 2 == 0:
            p.px(x, T - 1, "jade")
    p.px(R + 1, T + 1, "green")
    if S.get("laurel_gold"):
        for x in range(L, R + 2, 2):
            p.px(x, T, "gold")


def hg_crown(p, fx, L, R, T, B, S, ps, big=False):
    gc = C(S.get("crown_col")) or NC["gold"]
    p.rect(L - 1, T - 2, R + 1, T, gc)
    for x in (L - 1, L + 2, L + 5, R + 1):
        p.rect(x, T - 4 - (1 if big else 0), x, T - 3, gc)
        p.px(x, T - 5 - (1 if big else 0), "white" if big else gc)
    p.px(L + 2, T - 1, "red")
    p.px(L + 5, T - 1, "blue")
    p.px(R, T - 1, "jade")
    if big:
        p.rect(L - 1, T - 3, R + 1, T - 3, gc)


def hg_bigcrown(p, fx, L, R, T, B, S, ps):
    hg_crown(p, fx, L, R, T, B, S, ps, True)
    fx.px(L + 2, T - 6, (255, 250, 200), 220)


def hg_circlet(p, fx, L, R, T, B, S, ps):
    gc = C(S.get("crown_col")) or NC["gold"]
    p.line(L, T + 1, R + 1, T + 1, gc)
    p.px(R + 1, T + 1, C(S.get("gem")) or NC["red"])


def _helm(p, L, R, T, B, col, face_open=True, cheeks=True):
    p.rect(L - 1, T - 2, R + 1, T + 2, col)
    p.rect(L - 1, T, L + 2, B - 1, col)
    if cheeks:
        p.rect(R - 2, T + 4, R, B - 2, col)
    p.px(R, T - 1, sh(col, 1.3))


def hg_corinthian(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or NC["bronze"]
    crest = C(S.get("crest")) or NC["red"]
    p.rect(L - 1, T - 2, R + 1, B - 1, col)
    p.line(R - 2, T + 3, R + 1, T + 3, "black")  # eye slit
    p.rect(R, T + 4, R + 1, T + 6, col)  # nose guard
    p.rect(R - 2, T + 5, R - 1, B - 1, "black")
    p.px(R - 1, T + 3, sh(col, 1.4))
    # horsehair crest sweeping back
    p.rect(L, T - 4, R, T - 3, crest)
    p.rect(L - 3, T - 3, L, T + 4, crest)
    p.px(L - 4, T + 5, crest)
    for x in range(L, R + 1, 2):
        p.px(x, T - 5, sh(crest, 1.2))


def hg_attic(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or NC["bronze"]
    _helm(p, L, R, T, B, col)
    pl = C(S.get("crest")) or NC["white"]
    p.line(L + 1, T - 3, L - 3, T - 9, pl, 2)
    p.line(R - 1, T - 3, R + 1, T - 9, pl, 2)
    p.rect(L + 2, T - 5, R - 2, T - 3, C(S.get("crest2")) or NC["purple"])
    p.px(R, T + 1, "gold")


def hg_goathorns(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or NC["bronze"]
    _helm(p, L, R, T, B, col)
    hc = NC["bone"]
    for pts in ([(L, T - 1), (L - 3, T - 4), (L - 4, T - 8), (L - 2, T - 10)], [(R, T - 1), (R + 2, T - 4), (R + 2, T - 8), (R + 4, T - 9)]):
        for i in range(len(pts) - 1):
            p.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], hc, 2)


def hg_nemes(p, fx, L, R, T, B, S, ps):
    a, b = C(S.get("nemes1")) or NC["gold"], C(S.get("nemes2")) or NC["royal"]
    p.rect(L - 1, T - 2, R + 1, T + 1, a)
    p.rect(L - 2, T, L + 2, B + 4, a)
    for yy in range(T - 1, B + 5, 2):
        p.line(L - 2, yy, L + 2, yy, b)
        if yy <= T + 1:
            p.line(L, yy, R + 1, yy, b)
    p.px(R + 1, T - 2, "gold")
    p.px(R + 1, T - 3, "red")
    p.px(R + 2, T - 3, "gold")


def hg_khepresh(p, fx, L, R, T, B, S, ps):
    col = NC["royal"]
    p.poly([(L - 1, T + 2), (L - 2, T - 4), (L + 2, T - 7), (R + 1, T - 5), (R + 1, T + 1)], col)
    for (x, y) in [(L, T - 3), (L + 3, T - 5), (R - 1, T - 3), (L + 2, T - 1), (R - 2, T)]:
        p.px(x, y, "gold")
    p.px(R + 2, T, "gold")
    p.px(R + 2, T - 1, "red")


def hg_kushcap(p, fx, L, R, T, B, S, ps):
    p.rect(L - 1, T - 2, R + 1, T + 2, "obsidian")
    p.line(L - 1, T + 2, R + 1, T + 2, "gold")
    for dx in (0, 2):
        p.px(R + 1 - dx, T - 3, "gold")
        p.px(R + 1 - dx, T - 4, "red")


def hg_tiara(p, fx, L, R, T, B, S, ps):
    col = C(S.get("crown_col")) or NC["gold"]
    p.rect(L, T - 7, R, T, col)
    for x in range(L, R + 1, 2):
        p.px(x, T - 8, col)
    p.line(L, T - 4, R, T - 4, C(S.get("gem")) or NC["royal"])
    p.px(L + 3, T - 2, "red")


def hg_assyrian(p, fx, L, R, T, B, S, ps):
    p.poly([(L - 1, T + 1), (L, T - 6), (R, T - 6), (R + 1, T + 1)], "white")
    p.line(L, T - 3, R, T - 3, "gold")
    p.line(L - 1, T, R + 1, T, "gold")
    p.rect(L + 3, T - 9, L + 4, T - 7, "gold")
    p.line(L - 1, T + 1, L - 3, T + 8, "red", 1)


def hg_babylon(p, fx, L, R, T, B, S, ps):
    p.rect(L - 1, T - 6, R + 1, T, "royal")
    for x in range(L - 1, R + 2, 2):
        p.px(x, T - 6, "gold")
        p.px(x, T - 2, "gold")
    p.line(L + 2, T - 7, L - 2, T - 11, "white", 1)
    p.px(R, T - 4, "gold")


def hg_furhat(p, fx, L, R, T, B, S, ps):
    top = C(S.get("hat_col")) or NC["red"]
    p.poly([(L, T - 1), (L + 2, T - 6), (R - 1, T - 6), (R + 1, T - 1)], top)
    p.rect(L - 2, T - 1, R + 2, T + 1, "fur")
    for x in range(L - 2, R + 3, 2):
        p.px(x, T - 1, sh(NC["fur"], 1.3))
    p.line(L + 3, T - 7, L + 3, T - 9, "gold")
    p.px(L + 3, T - 10, "red")
    if S.get("tassel"):
        p.line(L - 1, T - 4, L - 5, T + 2, "white", 1)


def hg_wolfpelt(p, fx, L, R, T, B, S, ps):
    col = NC["grey"]
    p.rect(L - 2, T - 3, R + 2, T + 1, col)
    p.rect(L - 3, T, L, B + 3, col)
    p.poly([(R - 1, T - 3), (R + 4, T - 1), (R + 4, T + 1), (R, T + 1)], col)
    p.px(R + 2, T - 2, "black")
    p.px(R + 4, T + 1, "white")
    p.poly([(L, T - 3), (L + 1, T - 6), (L + 3, T - 3)], col)


def hg_greathelm(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or NC["steel"]
    p.rect(L - 1, T - 2, R + 1, B, col)
    p.line(L + 3, T + 3, R + 1, T + 3, "black")
    for yy in (T + 5, T + 7):
        p.px(R, yy, "black")
    p.px(L, T - 1, sh(col, 1.3))
    p.line(R + 1, T - 1, R + 1, B, sh(col, 0.75))
    cr = S.get("helm_crest")
    if cr == "crown":
        hg_crown(p, fx, L, R, T - 1, B, S, ps)
    elif cr == "wings":
        wc = C(S.get("crest")) or NC["black"]
        p.poly([(L, T - 2), (L - 5, T - 10), (L + 2, T - 4)], wc)
        p.poly([(R - 1, T - 2), (R + 3, T - 10), (R - 3, T - 4)], wc)
    elif cr == "plume":
        pl = C(S.get("crest")) or NC["white"]
        p.line(L + 2, T - 3, L - 3, T - 8, pl, 2)


def hg_bascinetcrown(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or NC["steel"]
    p.poly([(L - 1, B - 2), (L - 1, T), (L + 2, T - 4), (R + 1, T - 1), (R + 1, T + 1)], col)
    p.poly([(R - 1, T + 1), (R + 4, T + 4), (R + 1, B - 1)], col)
    p.px(R + 1, T + 3, "black")
    p.px(R + 2, T + 4, "black")
    p.rect(L - 1, B - 2, L + 2, B, NC["iron"])
    hg_crown(p, fx, L, R, T - 1, B, S, ps)


def hg_winged(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or NC["steel"]
    p.rect(L - 1, T - 2, R + 1, T + 1, col)
    p.rect(R, T + 1, R, T + 4, col)
    wc = C(S.get("wing_col")) or NC["white"]
    fl = 1 if ps["f"] in (1, 3) else 0
    p.poly([(L, T - 1), (L - 5, T - 7 - fl), (L - 4, T - 2), (L - 6, T - 4 - fl)], wc)
    p.poly([(L + 2, T - 2), (L - 1, T - 9 - fl), (L + 3, T - 4)], wc)
    if S.get("helm_gold"):
        p.line(L - 1, T + 1, R + 1, T + 1, "gold")


def hg_vikinghelm(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or NC["iron"]
    p.rect(L - 1, T - 2, R + 1, T + 1, col)
    p.ell(L - 1, T - 4, R + 1, T + 1, col)
    p.rect(R, T + 1, R, T + 5, col)
    p.line(L - 1, T + 1, R + 1, T + 1, sh(col, 0.7))
    if S.get("horns"):
        p.line(L, T - 1, L - 3, T - 6, "bone", 2)
        p.line(R, T - 1, R + 3, T - 6, "bone", 2)


def hg_turban(p, fx, L, R, T, B, S, ps, big=False):
    col = C(S.get("turban_col")) or NC["white"]
    h = 6 if big else 4
    p.ell(L - 2, T - h - 1, R + 2, T + 2, col)
    for k in range(3):
        p.line(L - 1, T - h + 1 + k * 2, R + 1, T - h + 2 + k * 2, sh(col, 0.8))
    if big:
        p.rect(L + 2, T - h - 3, R - 2, T - h, C(S.get("cap_col")) or NC["red"])
    p.px(R + 1, T - 2, C(S.get("gem")) or NC["red"])
    p.px(R + 1, T - 1, "gold")
    if S.get("plume"):
        pl = C(S["plume"])
        p.line(R, T - 3, R - 2, T - h - 6, pl, 1)
        p.px(R - 3, T - h - 7, pl)
    if S.get("pearls"):
        for x in range(L, R + 2, 2):
            p.px(x, T, "white")


def hg_bigturban(p, fx, L, R, T, B, S, ps):
    hg_turban(p, fx, L, R, T, B, S, ps, True)


def hg_turbanhelm(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or NC["steel"]
    p.poly([(L - 1, T + 1), (L + 1, T - 4), (L + 4, T - 6), (R, T - 3), (R + 1, T + 1)], col)
    p.line(L + 4, T - 6, L + 4, T - 9, col)
    p.px(L + 4, T - 10, "gold")
    p.line(L - 1, T + 1, R + 1, T + 1, C(S.get("turban_col")) or NC["white"], 2)
    for yy in range(T + 2, B + 2):  # mail aventail
        for xx in range(L - 1, L + 3):
            if (xx + yy) % 2:
                p.px(xx, yy, NC["iron"])
    p.px(R, T + 2, col)
    p.px(R, T + 3, col)
    if S.get("helm_gold"):
        p.line(L + 1, T - 2, R, T - 1, "gold")


def hg_kabuto(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or NC["lacquer"]
    p.ell(L - 2, T - 3, R + 1, T + 2, col)
    for k in range(3):
        p.line(L - 2 - k, T + 1 + k * 2, L + 1, T + 1 + k * 2, sh(col, 1.2 if k % 2 else 0.9), 2)
    p.px(R + 1, T + 1, col)
    md = S.get("maedate", "crescent")
    if md == "crescent":
        p.arc((L - 1, T - 9, R + 4, T - 1), 200, 340, "gold", 1)
    elif md == "fern":
        for k in range(3):
            p.line(R - 1, T - 2, R - 3 + k * 3, T - 8 + abs(k - 1), "gold", 1)
    elif md == "antlers":
        p.line(R - 2, T - 2, R - 4, T - 8, "gold", 1)
        p.line(R - 3, T - 5, R - 6, T - 7, "gold", 1)
        p.line(R, T - 2, R + 3, T - 8, "gold", 1)
        p.line(R + 1, T - 5, R + 4, T - 6, "gold", 1)
    if S.get("yak"):  # Shingen's white yak-hair mane
        for k in range(8):
            p.line(L - 1, T - 2 + k, L - 6 - k // 2, T + 2 + k * 1.4, "white", 1)
    if S.get("menpo"):
        p.rect(R - 2, T + 5, R + 1, B, "lacquer")
        p.px(R, T + 6, "white")


def hg_nanban(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or NC["black"]
    p.poly([(L - 3, T + 1), (L + 2, T - 4), (R - 1, T - 4), (R + 3, T + 1)], col)
    p.line(L + 2, T - 4, R - 1, T - 6, col, 2)
    p.px(R + 2, T + 1, "gold")
    p.line(L + 2, T - 5, L - 2, T - 9, "red", 1)


def hg_mianguan(p, fx, L, R, T, B, S, ps):
    p.rect(L, T - 3, R, T + 1, "black")
    p.rect(L - 3, T - 4, R + 3, T - 3, "black")
    p.line(L - 3, T - 4, R + 3, T - 4, "gold")
    for x in (L - 3, R + 3):
        for y in range(T - 2, T + 5, 2):
            p.px(x, y, "jade")
            p.px(x, y + 1, "gold")
    p.px(L + 3, T - 2, "gold")


def hg_futou(p, fx, L, R, T, B, S, ps):
    p.rect(L - 1, T - 4, R, T + 1, "black")
    p.ell(L + 1, T - 6, R - 1, T - 2, "black")
    p.line(L - 1, T - 1, L - 7, T - 2, "black", 1)
    p.line(L - 1, T, L - 7, T + 1, "black", 1)
    p.px(L + 3, T - 1, "gold")


def hg_guan(p, fx, L, R, T, B, S, ps):
    p.rect(L + 1, T - 4, R - 1, T, "gold")
    p.line(L - 2, T - 2, R + 2, T - 2, "gold", 1)
    p.px(R + 2, T - 2, "jade")


def hg_chinesehelm(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or NC["iron"]
    p.ell(L - 1, T - 4, R + 1, T + 2, col)
    p.rect(L - 2, T + 1, L + 1, B, col)
    p.line(L - 1, T + 1, R + 1, T + 1, "gold")
    p.line(L + 3, T - 4, L + 3, T - 7, "gold")
    tas = C(S.get("crest")) or NC["red"]
    p.rect(L + 1, T - 10, L + 5, T - 8, tas)
    p.line(L + 2, T - 8, L - 1, T - 4, tas, 1)
    if S.get("pheasant"):
        p.line(L + 3, T - 9, L - 5, T - 18, "orange", 1)
        p.line(L + 4, T - 9, R + 3, T - 18, "orange", 1)


def hg_korean(p, fx, L, R, T, B, S, ps):
    S2 = dict(S)
    S2.setdefault("helm_col", NC["black"])
    hg_chinesehelm(p, fx, L, R, T, B, S2, ps)
    p.rect(L - 3, T + 1, L - 1, B + 2, "red")


def hg_goguryeo(p, fx, L, R, T, B, S, ps):
    col = NC["gold"]
    p.ell(L - 1, T - 4, R + 1, T + 2, col)
    p.rect(L - 2, T + 1, L + 1, B, NC["bronze"])
    for k, dx in enumerate((-3, 0, 3)):
        p.line(L + 3, T - 3, L + 3 + dx, T - 11 + abs(dx), "red" if k != 1 else "white", 1)


def hg_quetzal(p, fx, L, R, T, B, S, ps):
    for k in range(9):
        a = math.radians(100 + k * 14)
        x0, y0 = L + 2, T + 1
        col = ("emerald", "jade", "turq", "emerald", "royal")[k % 5]
        p.line(x0, y0, x0 + math.cos(a) * 13, y0 - math.sin(a) * 13, col, 2)
        p.px(x0 + math.cos(a) * 13, y0 - math.sin(a) * 13, "red" if k % 2 else "gold")
    p.line(L - 1, T, R + 1, T, "gold", 2)
    p.px(R + 1, T, "turq")


def hg_warbonnet(p, fx, L, R, T, B, S, ps):
    p.line(L - 1, T, R + 1, T, "red", 1)
    for k in range(8):
        x = R - k * 1.6
        y = T - 1 + k * 1.8
        p.line(x, y, x - 2, y - 6 + k * 0.4, "white", 1)
        p.px(x - 2, y - 6 + k * 0.4, "black")
    for k in range(6):
        p.px(L - 2 - k * 0.3, T + 4 + k * 3, "white")
        p.px(L - 3 - k * 0.3, T + 4 + k * 3, "black")
    p.px(R + 1, T + 1, "turq")


def hg_mascapaicha(p, fx, L, R, T, B, S, ps):
    for x in range(L - 1, R + 2):
        p.px(x, T, ("red", "gold", "royal", "green")[x % 4])
    p.rect(R - 2, T + 1, R + 1, T + 3, "red")
    for x in range(R - 2, R + 2):
        p.px(x, T + 4, "red")
    p.line(L + 3, T - 1, L + 4, T - 7, "white", 1)
    p.px(L + 4, T - 7, "black")
    p.rect(L - 1, T - 2, R + 1, T - 1, "gold")


def hg_zulu(p, fx, L, R, T, B, S, ps):
    p.line(L - 1, T + 1, R + 1, T + 1, "tan", 2)
    for x in range(L - 1, R + 2, 2):
        p.px(x, T + 1, "black")
    p.line(L + 2, T, L - 1, T - 8, "black", 2)
    p.line(L + 4, T, L + 3, T - 7, "black", 1)
    p.px(R + 1, T, "red")


def hg_bicorne(p, fx, L, R, T, B, S, ps):
    col = NC["black"]
    p.poly([(L - 4, T + 1), (L, T - 3), (L + 3, T - 5), (R, T - 3), (R + 4, T + 1)], col)
    p.line(L - 4, T + 1, R + 4, T + 1, "gold")
    p.rect(R - 1, T - 3, R, T - 2, "royal")
    p.px(R, T - 3, "white")
    p.px(R + 1, T - 2, "red")


def hg_bicorne_tall(p, fx, L, R, T, B, S, ps):
    p.poly([(L - 1, T + 1), (L + 1, T - 7), (R - 1, T - 7), (R + 1, T + 1)], "black")
    p.line(L - 1, T + 1, R + 1, T + 1, "gold")
    p.px(L + 3, T - 5, "white")
    p.px(L + 3, T - 4, "red")


def hg_tricorne(p, fx, L, R, T, B, S, ps):
    p.poly([(L - 3, T), (L + 3, T - 5), (R + 3, T)], "black")
    tc = C(S.get("hat_trim")) or NC["gold"]
    p.line(L - 3, T, R + 3, T, tc)
    p.line(L - 3, T, L + 3, T - 5, tc)
    p.px(R + 1, T - 2, "white")


def hg_plumedhat(p, fx, L, R, T, B, S, ps):
    col = C(S.get("hat_col")) or NC["black"]
    p.rect(L - 4, T - 1, R + 3, T, col)
    p.ell(L - 1, T - 5, R, T, col)
    pl = C(S.get("plume")) or NC["white"]
    p.line(R - 1, T - 3, L - 3, T - 7, pl, 2)
    p.line(L - 3, T - 7, L - 6, T - 3, pl, 1)
    p.line(L - 1, T - 1, R, T - 1, "gold")


def hg_beret(p, fx, L, R, T, B, S, ps):
    col = C(S.get("hat_col")) or NC["red"]
    p.ell(L - 2, T - 4, R + 2, T + 1, col)
    for x in range(L - 1, R + 2, 2):
        p.px(x, T - 1, "gold")
    pl = C(S.get("plume")) or NC["white"]
    for k in range(3):
        p.line(R - k, T - 3, L - 4 + k, T - 9 - k, pl, 1)


def hg_morion(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or NC["steel"]
    p.ell(L - 1, T - 4, R + 1, T + 1, col)
    p.poly([(L + 1, T - 4), (L + 3, T - 8), (R - 1, T - 4)], col)
    p.line(L - 4, T + 1, L - 1, T, col, 1)
    p.line(R + 1, T, R + 4, T - 2, col, 1)
    p.px(L + 2, T - 3, "white")
    p.line(L + 3, T - 8, L - 1, T - 10, "red", 1)


def hg_kalpak(p, fx, L, R, T, B, S, ps):
    col = C(S.get("hat_col")) or NC["fur"]
    p.rect(L - 1, T - 5, R + 1, T + 1, col)
    p.rect(L - 1, T - 1, R + 1, T + 1, sh(col, 0.75))
    p.px(R, T - 3, "gold")
    p.px(R + 1, T - 3, C(S.get("gem")) or NC["red"])
    pl = C(S.get("plume")) or NC["white"]
    p.line(R, T - 5, R - 4, T - 13, pl, 1)
    p.line(R + 1, T - 5, R - 2, T - 13, pl, 1)
    if S.get("pearls"):
        for x in range(L - 1, R + 2, 2):
            p.px(x, T - 2, "white")
        p.rect(L, T - 6, L + 1, T - 5, "gold")


def hg_lionmane(p, fx, L, R, T, B, S, ps):
    mane = NC["gold"]
    for k in range(14):
        a = math.radians(70 + k * 18)
        cx, cy = L + 3, T + 4
        p.line(cx + math.cos(a) * 4, cy - math.sin(a) * 4, cx + math.cos(a) * 8, cy - math.sin(a) * 8, mane if k % 2 else "saffron", 2)
    p.line(L - 1, T, R + 1, T, "red")
    p.px(R + 1, T, "gold")


def hg_dastar(p, fx, L, R, T, B, S, ps):
    col = C(S.get("turban_col")) or NC["saffron"]
    p.poly([(L - 1, T + 1), (L - 1, T - 5), (L + 3, T - 8), (R + 1, T - 4), (R + 1, T + 1)], col)
    for k in range(3):
        p.line(L - 1, T - 3 + k * 2, R + 1, T - 5 + k * 2, sh(col, 0.8))
    p.arc((R - 2, T - 6, R + 3, T - 1), 0, 360, "steel", 1)
    p.line(L + 3, T - 8, L + 1, T - 13, "white", 1)
    p.px(L + 3, T - 9, "gold")


def hg_chada(p, fx, L, R, T, B, S, ps):
    gc = C(S.get("crown_col")) or NC["gold"]
    p.rect(L - 1, T - 2, R + 1, T + 1, gc)
    for k in range(4):
        w = 4 - k
        p.rect(L + 3 - w, T - 3 - k * 2, L + 3 + w, T - 2 - k * 2, gc if k % 2 == 0 else sh(gc, 0.85))
    p.line(L + 3, T - 10, L + 3, T - 13, gc)
    p.px(L + 3, T - 14, "white")
    p.rect(L - 2, T + 1, L, T + 6, gc)  # ear flap
    p.px(R, T, "red")
    p.px(L + 1, T - 1, "jade")


def hg_boneheaddress(p, fx, L, R, T, B, S, ps):
    p.rect(L - 2, T - 3, R + 1, T + 1, "bone")
    p.px(R, T - 2, "black")
    p.px(R - 2, T - 2, "black")
    for x in range(L, R + 2, 2):
        p.px(x, T + 1, "white")
    p.line(L - 1, T - 3, L - 4, T - 9, "bone", 2)
    p.line(R, T - 3, R + 3, T - 9, "bone", 2)
    p.rect(L - 3, T, L, B + 3, "fur")


def hg_antlercrown(p, fx, L, R, T, B, S, ps):
    p.rect(L - 2, T - 2, R + 2, T + 1, "white")
    p.rect(L - 3, T, L, B + 4, "white")
    ic = NC["ice"]
    for sx, d in ((L, -1), (R, 1)):
        p.line(sx, T - 2, sx + d * 4, T - 11, ic, 1)
        p.line(sx + d * 2, T - 6, sx + d * 6, T - 8, ic, 1)
        p.line(sx + d * 3, T - 9, sx + d * 1, T - 13, ic, 1)
    fx.px(L - 4, T - 11, (255, 255, 255), 230)
    fx.px(R + 4, T - 11, (255, 255, 255), 230)


def hg_coppercrown(p, fx, L, R, T, B, S, ps):
    S2 = dict(S)
    S2["crown_col"] = NC["copper"]
    hg_crown(p, fx, L, R, T, B, S2, ps)
    p.px(L + 1, T - 2, (90, 170, 140))
    p.px(R - 1, T - 1, (90, 170, 140))


def hg_odin(p, fx, L, R, T, B, S, ps):
    S2 = dict(S)
    S2["helm_col"] = NC["gold"]
    S2["wing_col"] = NC["silver"]
    hg_winged(p, fx, L, R, T, B, S2, ps)


def hg_hades(p, fx, L, R, T, B, S, ps):
    for x in range(L - 1, R + 2, 2):
        p.line(x, T, x, T - 4 - (x % 3), "obsidian", 1)
    p.line(L - 1, T, R + 1, T, "obsidian", 2)
    p.px(R, T, "cyan")
    fx.px(R, T, (120, 220, 255), 230)


def hg_poseidon(p, fx, L, R, T, B, S, ps):
    p.line(L - 1, T, R + 1, T, "gold", 2)
    for x, h in ((L, 4), (L + 3, 6), (R, 4)):
        p.line(x, T, x, T - h, "turq", 1)
        p.px(x, T - h - 1, "gold")


def hg_wukong(p, fx, L, R, T, B, S, ps):
    p.line(L - 1, T, R + 1, T, "gold", 2)
    p.px(R + 1, T, "red")
    p.line(L + 4, T - 1, L - 2, T - 14, "red", 1)
    p.line(L + 5, T - 1, L + 3, T - 15, "red", 1)
    p.px(L - 2, T - 15, "gold")
    p.px(L + 3, T - 16, "gold")


def hg_arthur(p, fx, L, R, T, B, S, ps):
    p.rect(L - 1, T - 1, R, B, NC["steel"])  # mail coif around the face
    p.rect(L + 3, T + 1, R, B - 1, skin_of(S))
    p.px(R - 1, T + 3, "white")
    p.px(R, T + 3, "black")
    for yy in range(T, B + 1, 2):
        p.px(L, yy, NC["iron"])
    hg_crown(p, fx, L, R, T - 1, B, S, ps)


def hg_coif(p, fx, L, R, T, B, S, ps):
    p.rect(L - 1, T - 2, R, T, NC["steel"])
    p.rect(L - 1, T, L + 2, B + 1, NC["steel"])
    for yy in range(T - 1, B + 1, 2):
        p.px(L, yy, NC["iron"])


def hg_cap(p, fx, L, R, T, B, S, ps):  # admiral's peaked cap
    col = C(S.get("hat_col")) or NC["navy"]
    if S.get("cap_band"):  # an army officer's peaked cap: raised crown, coloured band, gold cord, black visor, no badge
        p.rect(L - 1, T - 5, R + 2, T - 3, col)
        p.rect(L, T - 6, R + 1, T - 6, col)
        p.px(R + 2, T - 6, col)  # the crown rises at the front
        p.px(R + 3, T - 6, col)
        p.rect(L - 1, T - 2, R + 2, T - 1, C(S["cap_band"]))
        p.line(L, T - 2, R + 2, T - 2, "gold")
        p.line(R - 1, T, R + 3, T, "black", 1)
        p.px(R + 3, T - 1, "black")
        return
    p.rect(L - 1, T - 4, R + 1, T, col)
    p.rect(L, T - 5, R, T - 5, col)
    p.line(R - 1, T + 1, R + 3, T + 1, "black", 1)
    p.line(L - 1, T, R + 1, T, "gold")
    p.px(R - 1, T - 3, "gold")
    p.px(R, T - 2, "gold")


def hg_powerhelm(p, fx, L, R, T, B, S, ps):
    col = C(S.get("helm_col")) or C(S.get("main")) or NC["red"]
    p.rect(L - 1, T - 2, R + 1, B, col)
    vc = C(S.get("visor")) or NC["red"]
    p.rect(L + 3, T + 2, R + 1, T + 4, vc)
    fx.line(L + 3, T + 3, R + 1, T + 3, vc, 1, 255)
    p.line(L, T - 2, L, T - 7, "steel", 1)
    p.px(L, T - 8, "red")
    p.rect(R - 1, B - 2, R + 1, B, sh(col, 0.7))


def hg_hood(p, fx, L, R, T, B, S, ps):
    col = C(S.get("hood_col")) or NC["dark"]
    p.poly([(L - 2, B + 2), (L - 2, T), (L + 2, T - 3), (R + 1, T - 1), (R + 2, T + 3), (R - 2, T + 2), (L + 1, B + 2)], col)
    p.rect(L + 3, T + 2, R, B, "obsidian")
    eye = C(S.get("eye")) or NC["cyan"]
    p.px(R - 1, T + 4, eye)
    fx.px(R - 1, T + 4, eye, 255)
    fx.px(R, T + 4, eye, 140)


def hg_mutant(p, fx, L, R, T, B, S, ps):
    p.ell(L - 1, T - 4, R + 1, T + 3, skin_of(S))
    for x in (L + 1, L + 4):
        fx.px(x, T - 2, (120, 255, 140), 220)


def hg_akkad(p, fx, L, R, T, B, S, ps):
    col = NC["gold"]
    p.ell(L - 1, T - 3, R + 1, T + 2, col)
    p.ell(L - 3, T + 1, L + 1, T + 5, NC["gold"])
    p.line(L - 1, T + 1, R + 1, T + 1, sh(col, 0.7))
    for x in range(L, R + 1, 2):
        p.px(x, T - 1, sh(col, 0.8))


def hg_hittite(p, fx, L, R, T, B, S, ps):
    p.poly([(L - 1, T + 1), (L + 3, T - 9), (R + 1, T + 1)], "royal")
    p.line(L - 1, T + 1, R + 1, T + 1, "gold")
    p.px(L + 3, T - 9, "gold")
    p.line(L + 1, T - 3, R - 1, T - 3, "gold")


def hg_tibet(p, fx, L, R, T, B, S, ps):
    p.rect(L - 1, T - 8, R + 1, T + 1, "red")
    for k in range(3):
        p.line(L - 1, T - 6 + k * 3, R + 1, T - 7 + k * 3, sh(NC["red"], 0.8))
    p.ell(L + 1, T - 12, L + 5, T - 8, "gold")
    p.px(L + 3, T - 13, "white")


def hg_viet(p, fx, L, R, T, B, S, ps):
    p.rect(L - 1, T - 4, R + 1, T + 1, "black")
    p.line(L - 3, T - 4, R + 3, T - 4, "gold")
    p.line(L - 1, T + 1, L - 5, T + 5, "red", 1)
    p.px(R, T - 2, "red")


def hg_javanese(p, fx, L, R, T, B, S, ps):
    p.rect(L - 1, T - 3, R + 1, T + 1, "brown")
    for x in range(L - 1, R + 2, 2):
        p.px(x, T - 1, "gold")
    p.poly([(L - 1, T - 3), (L + 3, T - 7), (R + 1, T - 3)], "gold")
    p.px(L + 3, T - 5, "red")


def hg_headband(p, fx, L, R, T, B, S, ps):  # Mapuche trarilonco
    p.line(L - 1, T + 1, R + 1, T + 1, C(S.get("band_col")) or NC["silver"])
    for x in range(L, R + 1, 3):
        p.px(x, T + 1, "royal")
    p.line(L, T, L - 3, T - 7, C(S.get("plume")) or NC["black"], 1)


def hg_topi(p, fx, L, R, T, B, S, ps):
    p.rect(L, T - 3, R, T + 1, "dark")
    for x in range(L, R + 1):
        p.px(x, T - 2, ("red", "gold", "green")[x % 3])
    p.px(R, T - 3, "gold")
    p.line(R - 1, T - 3, R - 3, T - 9, "white", 1)


def hg_viking(p, fx, L, R, T, B, S, ps):
    hg_vikinghelm(p, fx, L, R, T, B, S, ps)


def hg_uraeus(p, fx, L, R, T, B, S, ps):  # Cleopatra's gold diadem with the rearing cobra
    gc = C(S.get("crown_col")) or NC["gold"]
    p.line(L - 1, T, R + 1, T, gc)
    for x in range(L, R + 1, 2):
        p.px(x, T, "turq")
    p.line(L, T + 1, L, T + 6, gc)  # the side lappet
    p.px(R + 1, T - 1, gc)
    p.px(R + 2, T - 2, gc)
    p.px(R + 2, T - 3, gc)
    p.px(R + 1, T - 3, gc)  # the hood
    p.px(R + 2, T - 2, "red")
    fx.px(R + 2, T - 3, (255, 236, 150), 160)


def hg_nasal(p, fx, L, R, T, B, S, ps):  # a Norman conical helm with a nasal bar, over a mail coif
    col = C(S.get("helm_col")) or NC["steel"]
    p.rect(L - 1, T + 1, L + 2, B + 1, "iron")
    for yy in range(T + 1, B + 2, 2):
        p.px(L, yy, sh(NC["iron"], 0.7))
    p.poly([(L - 1, T + 1), (L + 2, T - 6), (R + 1, T + 1)], col)
    p.line(L - 1, T + 1, R + 1, T + 1, sh(col, 0.75))
    p.line(R + 1, T + 1, R + 1, T + 5, col)
    p.px(L + 1, T - 2, sh(col, 1.3))


def hg_coifcrown(p, fx, L, R, T, B, S, ps):  # a crown worn over the mail coif (Richard)
    hg_coif(p, fx, L, R, T, B, S, ps)
    hg_crown(p, fx, L, R, T - 2, B, S, ps)


def hg_robincap(p, fx, L, R, T, B, S, ps):  # Lincoln green, peaked forward, a red feather
    col = C(S.get("hat_col")) or NC["green"]
    p.poly([(L - 2, T + 1), (L + 1, T - 3), (R - 1, T - 3), (R + 4, T + 1)], col)
    p.line(L - 2, T + 1, R + 4, T + 1, sh(col, 0.7))
    pl = C(S.get("plume")) or NC["red"]
    p.line(L + 1, T - 2, L - 4, T - 9, pl, 1)
    p.line(L + 2, T - 2, L - 3, T - 9, sh(pl, 1.2), 1)


def hg_stovepipe(p, fx, L, R, T, B, S, ps):  # Lincoln's tall black hat
    col = NC["black"]
    p.rect(L, T - 10, R, T - 1, col)
    p.rect(L - 2, T - 1, R + 2, T, col)
    p.rect(L, T - 3, R, T - 2, (70, 64, 76))
    p.line(R - 1, T - 9, R - 1, T - 4, sh(col, 1.7))


def hg_homburg(p, fx, L, R, T, B, S, ps):  # a dented felt hat with a curled brim
    col = C(S.get("hat_col")) or NC["black"]
    p.rect(L, T - 4, R, T - 1, col)
    p.line(L + 2, T - 4, R - 2, T - 4, sh(col, 0.6))
    p.line(L, T - 1, R, T - 1, sh(col, 1.8))
    p.line(L - 2, T, R + 2, T, col)
    p.px(L - 2, T - 1, col)
    p.px(R + 2, T - 1, col)


def hg_fedora(p, fx, L, R, T, B, S, ps):  # a pinched felt hat, the brim snapped down at the front
    col = C(S.get("hat_col")) or NC["grey"]
    p.rect(L, T - 4, R, T - 1, col)
    p.px(L, T - 4, (0, 0, 0), 0)
    p.px(R, T - 4, (0, 0, 0), 0)
    p.line(L + 2, T - 4, R - 2, T - 4, sh(col, 0.7))
    p.line(L, T - 1, R, T - 1, sh(col, 0.55))
    p.line(L - 2, T, R + 3, T, col)
    p.px(R + 3, T + 1, col)


def hg_aviator(p, fx, L, R, T, B, S, ps):  # a leather flying helmet with goggles pushed up
    lc = C(S.get("hat_col")) or NC["leather"]
    p.rect(L - 1, T - 2, R + 1, T + 1, lc)
    p.rect(L - 1, T + 1, L + 2, B, lc)
    p.line(L + 2, T + 5, R - 1, B + 1, sh(lc, 0.75))  # chin strap
    p.line(L - 1, T, R - 2, T, "black")
    p.rect(R - 2, T - 1, R, T, (160, 206, 220))
    p.px(R + 1, T, "black")
    p.px(R - 2, T - 1, "white")


def hg_garrison(p, fx, L, R, T, B, S, ps):  # a plain folding side cap
    col = C(S.get("hat_col")) or NC["olive"]
    p.poly([(L - 1, T + 1), (L, T - 3), (R + 1, T - 2), (R + 2, T + 1)], col)
    p.line(L - 1, T + 1, R + 2, T + 1, sh(col, 0.75))
    p.line(L, T - 1, R + 1, T - 1, sh(col, 0.85))


def hg_patrolcap(p, fx, L, R, T, B, S, ps):  # a flat-topped field cap with a short visor
    col = C(S.get("hat_col")) or NC["olive"]
    p.rect(L - 1, T - 4, R + 1, T, col)
    p.rect(L - 1, T - 5, R + 2, T - 5, col)
    p.line(L - 1, T - 1, R + 1, T - 1, sh(col, 0.8))
    p.line(R - 1, T + 1, R + 3, T + 1, sh(col, 0.6))


def hg_pith(p, fx, L, R, T, B, S, ps):  # a domed sun helmet
    col = C(S.get("hat_col")) or NC["khaki"]
    p.ell(L - 1, T - 5, R + 1, T + 1, col)
    p.line(L - 3, T + 1, R + 3, T + 1, sh(col, 0.8))
    p.px(L + 2, T - 4, sh(col, 1.2))
    p.px(L + 3, T - 5, sh(col, 0.85))


def hg_milberet(p, fx, L, R, T, B, S, ps):  # a plain military beret pulled to one side, no badge
    col = C(S.get("hat_col")) or NC["black"]
    p.poly([(L - 1, T + 1), (L - 1, T - 2), (L + 2, T - 4), (R + 1, T - 3), (R + 3, T), (R + 1, T + 1)], col)
    p.line(L - 1, T + 1, R + 1, T + 1, sh(col, 1.6))


def hg_none(p, fx, L, R, T, B, S, ps):
    pass


HEADGEAR = {k[3:]: v for k, v in globals().items() if k.startswith("hg_")}


def draw_shield(p, fx, X, Y, S, ps):
    kind = S.get("shield", "none")
    if kind == "none":
        return
    col = C(S.get("shield_col")) or NC["bronze"]
    tc = C(S.get("shield_trim")) or NC["gold"]
    cx = X - 4 + (1 if ps["arm"] == "wind" else 0)
    cy = Y - 6
    if kind in ("hoplon", "round", "buckler", "aspis"):
        r = 6 if kind != "buckler" else 3
        p.ell(cx - r, cy - r, cx + r, cy + r, tc)
        p.ell(cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1, col)
        em = S.get("shield_emblem")
        if em == "lambda":
            p.line(cx, cy - 3, cx - 2, cy + 3, "red", 1)
            p.line(cx, cy - 3, cx + 2, cy + 3, "red", 1)
        elif em == "boss":
            p.ell(cx - 1, cy - 1, cx + 1, cy + 1, "steel")
        elif em == "sun":
            p.ell(cx - 2, cy - 2, cx + 2, cy + 2, "gold")
        elif em == "star":
            for k in range(5):
                a = math.radians(90 + k * 72)
                p.line(cx, cy, cx + math.cos(a) * 3, cy - math.sin(a) * 3, "gold", 1)
        elif em == "raven":
            p.rect(cx - 2, cy - 1, cx + 2, cy + 1, "black")
            p.px(cx + 3, cy - 1, "black")
            p.px(cx + 1, cy - 2, "gold")
        p.px(cx - r + 2, cy - r + 2, "white")
    elif kind in ("kite", "heater"):
        h = 9 if kind == "kite" else 7
        p.poly([(cx - 4, cy - 5), (cx + 4, cy - 5), (cx + 4, cy + 1), (cx, cy + h), (cx - 4, cy + 1)], tc)
        p.poly([(cx - 3, cy - 4), (cx + 3, cy - 4), (cx + 3, cy + 1), (cx, cy + h - 1), (cx - 3, cy + 1)], col)
        em = S.get("shield_emblem")
        ec = C(S.get("shield_emblem_col")) or NC["gold"]
        if em == "cross":
            p.rect(cx - 1, cy - 4, cx, cy + 5, ec)
            p.rect(cx - 3, cy - 2, cx + 3, cy - 1, ec)
        elif em == "lion":
            p.rect(cx - 2, cy - 2, cx + 1, cy + 1, ec)
            p.px(cx + 2, cy - 3, ec)
        elif em == "raven":
            p.rect(cx - 2, cy - 1, cx + 1, cy + 1, "black")
            p.px(cx + 2, cy - 2, "black")
            p.px(cx, cy - 2, "gold")
        elif em in ("bends", "lions3"):
            _emblem(p, cx - 3, cx + 3, cy - 4, cy + 1, em, ec)
        elif em == "eagle":
            p.line(cx - 3, cy - 2, cx + 3, cy - 2, "black", 1)
            p.rect(cx - 1, cy - 3, cx, cy + 2, "black")
    elif kind == "scutum":
        p.rect(cx - 4, cy - 7, cx + 3, cy + 7, tc)
        p.rect(cx - 3, cy - 6, cx + 2, cy + 6, col)
        p.ell(cx - 2, cy - 1, cx + 1, cy + 2, "gold")
        p.line(cx - 3, cy - 4, cx + 2, cy - 4, "gold")
        p.line(cx - 3, cy + 4, cx + 2, cy + 4, "gold")
    elif kind == "cowhide":
        p.ell(cx - 4, cy - 9, cx + 3, cy + 9, "white")
        for (x, y) in ((cx - 2, cy - 4), (cx + 1, cy + 2), (cx - 1, cy + 5), (cx, cy - 7)):
            p.rect(x, y, x + 1, y + 1, "black")
        p.line(cx, cy - 10, cx, cy + 10, "brown", 1)
    elif kind == "tower":
        p.rect(cx - 5, cy - 9, cx + 3, cy + 9, tc)
        p.rect(cx - 4, cy - 8, cx + 2, cy + 8, col)


def draw_arm_weapon(p, fx, X, Y, S, ps, seated=False):
    sk = skin_of(S)
    mc = C(S.get("main")) or NC["red"]
    sleeve = C(S.get("sleeve")) or (C(S.get("metal")) if S.get("armor") in ("plate", "power", "gothic", "cuirass") else mc)
    if S.get("armor") == "bare":
        sleeve = sk
    arm = ps["arm"]
    sx, sy = X + 2, Y - 11
    hand = {"idle": (X + 5, Y - 4), "wind": (X - 1, Y - 18), "strike": (X + 10, Y - 8), "hurt": (X + 3, Y - 3)}[arm]
    wk = S.get("weapon", "sword")
    poles = ("spear", "lance", "halberd", "trident", "bident", "gungnir", "pike", "stake", "staff", "goldstaff", "wasstaff", "hourglass", "orbstaff", "naginata",
             "pennant")
    if wk in poles:
        hand = {"idle": (X + 6, Y - 6), "wind": (X + 2, Y - 14), "strike": (X + 10, Y - 9), "hurt": (X + 4, Y - 5)}[arm]
        ang = POLE_ANG[arm]
    elif wk == "bow":
        hand = {"idle": (X + 6, Y - 7), "wind": (X + 7, Y - 9), "strike": (X + 8, Y - 9), "hurt": (X + 5, Y - 5)}[arm]
        ang = 0
    elif wk in ("musket", "rifle", "matchlock", "armcannon", "telescope", "pistol", "binoculars", "map"):
        hand = {"idle": (X + 6, Y - 7), "wind": (X + 6, Y - 9), "strike": (X + 8, Y - 9), "hurt": (X + 4, Y - 5)}[arm]
        ang = {"idle": 50, "wind": 15, "strike": 0, "hurt": 30}[arm] if wk != "telescope" else {"idle": -40, "wind": 10, "strike": 10, "hurt": -30}[arm]
        if S.get("rifle_up"):  # the rifle held high and fired into the air
            hand = {"idle": (X + 6, Y - 11), "wind": (X + 5, Y - 14), "strike": (X + 6, Y - 15), "hurt": (X + 4, Y - 6)}[arm]
            ang = {"idle": 62, "wind": 72, "strike": 76, "hurt": 35}[arm]
    elif wk == "vsign":  # the hand raised beside the head
        hand = {"idle": (X + 7, Y - 12), "wind": (X + 5, Y - 15), "strike": (X + 9, Y - 14), "hurt": (X + 4, Y - 5)}[arm]
        ang = 90
    else:
        ang = ANG[arm]
    if S.get("off_weapon") and arm != "hurt":  # Liu Bei's twin swords, Ivar's second axe
        oh = (X - 4, Y - 5) if arm != "wind" else (X - 5, Y - 15)
        draw_weapon(p, fx, oh[0], oh[1], S["off_weapon"], ANG[arm] + (25 if arm == "strike" else 15), S, ps["f"])
    # slash smear on the strike
    if arm == "strike" and wk not in ("bow", "musket", "rifle", "matchlock", "armcannon", "telescope", "none", "pistol", "binoculars", "map", "vsign"):
        col = AURA_COL[S.get("aura", "none")][0] if S.get("aura", "none") != "none" else (255, 255, 255)
        R_ = 13 if wk in poles else 11
        for k in range(10):
            a = math.radians(150 - k * 16)
            r = R_ - abs(k - 5) * 0.4
            fx.px(hand[0] + math.cos(a) * r, hand[1] - math.sin(a) * r, col, 200 - k * 12)
            fx.px(hand[0] + math.cos(a) * (r - 1), hand[1] - math.sin(a) * (r - 1), col, 120 - k * 8)
    tip = draw_weapon(p, fx, hand[0], hand[1], wk, ang, S, ps["f"])
    ex = (sx + hand[0]) / 2 + (1 if arm != "wind" else -1), (sy + hand[1]) / 2 + 1
    p.line(sx, sy, ex[0], ex[1], sleeve, 3)
    p.line(ex[0], ex[1], hand[0], hand[1], sleeve if S.get("long_sleeve") else sk, 2)
    glove = C(S.get("glove")) or (C(S.get("metal")) if S.get("armor") in ("plate", "power", "gothic") else sk)
    p.rect(hand[0] - 1, hand[1] - 1, hand[0], hand[1], glove)
    return tip


def draw_humanoid(p, fx, back, X, Y, S, ps, seated=False):
    draw_cape(p, fx, X, Y, S, ps, seated)
    draw_back(p, fx, X, Y, S, ps)
    # back arm
    sk = skin_of(S)
    mc = C(S.get("main")) or NC["red"]
    p.line(X - 2, Y - 11, X - 4, Y - 5, sh(mc, 0.8) if S.get("armor") != "bare" else sh(sk, 0.85), 3)
    draw_legs(p, X, Y, S, ps, seated)
    draw_torso(p, fx, X, Y, S, ps)
    draw_head(p, fx, X, Y, S, ps)
    L, R, T, B = head_geo(X, Y)
    HEADGEAR[S.get("head", "none")](p, fx, L, R, T, B, S, ps)
    draw_shield(p, fx, X, Y, S, ps)
    return draw_arm_weapon(p, fx, X, Y, S, ps, seated)


# ------------------------------------------------------------------ mounts
def draw_horse(p, fx, S, ps, ox, gy, kind="horse"):
    """A horse facing right; back at y=gy-22, hooves at gy. Returns the rider's hip (x, y)."""
    f = ps["f"]
    col = C(S.get("horse")) or NC["brown"]
    dk = sh(col, 0.7)
    mane = C(S.get("mane")) or sh(col, 0.45)
    bob = 1 if f in (1, 3) else 0
    rear = 3 if f == 5 else (1 if f == 4 else 0)
    by = gy - 15 + bob
    eight = kind == "sleipnir"
    # tail
    p.line(ox + 3, by - 3, ox - 2, by + 6 + (f % 2), mane, 2)
    # legs
    xs = [ox + 6, ox + 9, ox + 19, ox + 22] if not eight else [ox + 5, ox + 7, ox + 9, ox + 11, ox + 16, ox + 18, ox + 20, ox + 22]
    for i, x in enumerate(xs):
        front = x > ox + 14
        if f in (2, 3):
            ph = 1 if ((i + f) % 2) else -1
        else:
            ph = 0
        lift = rear if front else 0
        top = by + 3
        bot = gy - lift
        p.line(x, top, x + ph * 2 + (2 if (front and rear) else 0), bot - 2, dk if i % 2 else col, 2)
        p.rect(x + ph * 2 + (2 if (front and rear) else 0) - 1, bot - 2, x + ph * 2 + (2 if (front and rear) else 0) + 1, bot, "black")
    # body
    p.ell(ox + 2, by - 6 - rear, ox + 25, by + 5, col)
    p.ell(ox + 4, by - 1, ox + 22, by + 5, dk)
    p.ell(ox + 4, by - 6 - rear, ox + 23, by + 3, col)
    # neck + head
    hx = ox + 26
    p.poly([(ox + 19, by - 4 - rear), (hx, by - 14 - rear * 2), (hx + 4, by - 11 - rear * 2), (ox + 25, by + 1)], col)
    p.poly([(hx - 1, by - 16 - rear * 2), (hx + 4, by - 15 - rear * 2), (hx + 9, by - 9 - rear * 2), (hx + 8, by - 7 - rear * 2), (hx + 1, by - 10 - rear * 2)], col)
    p.px(hx + 8, by - 8 - rear * 2, "black")
    p.px(hx + 3, by - 13 - rear * 2, "black")
    p.poly([(hx, by - 16 - rear * 2), (hx + 1, by - 19 - rear * 2), (hx + 2, by - 16 - rear * 2)], col)
    for k in range(6):
        p.line(ox + 20 + k, by - 5 - k * 1.6 - rear, ox + 18 + k, by - 3 - k * 1.6 - rear, mane, 1)
    p.line(hx + 2, by - 12 - rear * 2, hx + 7, by - 8 - rear * 2, "leather", 1)  # bridle
    if S.get("barding"):
        bc = C(S["barding"])
        tc = C(S.get("barding_trim")) or NC["gold"]
        p.poly([(ox + 4, by - 5 - rear), (ox + 24, by - 5 - rear), (ox + 25, by + 6), (ox + 3, by + 6)], bc)
        p.line(ox + 3, by + 6, ox + 25, by + 6, tc, 1)
        for x in range(ox + 5, ox + 25, 3):
            p.px(x, by + 5, tc)
        em = S.get("barding_emblem")
        if em == "cross":
            ec = C(S.get("barding_emblem_col") or S.get("emblem_col")) or NC["red"]
            p.rect(ox + 9, by - 3, ox + 10, by + 4, ec)
            p.rect(ox + 7, by - 1, ox + 12, by, ec)
        elif em == "fleur":
            p.rect(ox + 9, by - 1, ox + 11, by + 1, "gold")
            p.px(ox + 10, by - 2, "gold")
        p.rect(hx - 1, by - 16 - rear * 2, hx + 4, by - 13 - rear * 2, C(S.get("chanfron")) or NC["steel"])
    if S.get("saddle", True):
        p.rect(ox + 10, by - 8 - rear, ox + 16, by - 5 - rear, C(S.get("saddle_col")) or NC["red"])
        p.line(ox + 10, by - 5 - rear, ox + 16, by - 5 - rear, "gold")
    return ox + 13, by - 8 - rear


def draw_camel(p, fx, S, ps, ox, gy):
    f = ps["f"]
    col = C(S.get("horse")) or NC["sand"]
    dk = sh(col, 0.72)
    bob = 1 if f in (1, 3) else 0
    by = gy - 18 + bob
    for i, x in enumerate([ox + 6, ox + 9, ox + 19, ox + 22]):
        ph = (1 if ((i + f) % 2) else -1) if f in (2, 3) else 0
        p.line(x, by + 3, x + ph * 2, gy - 1, dk if i % 2 else col, 2)
        p.rect(x + ph * 2 - 1, gy - 1, x + ph * 2 + 1, gy, "brown")
    p.ell(ox + 3, by - 6, ox + 25, by + 5, col)
    p.ell(ox + 9, by - 13, ox + 19, by - 2, col)  # hump
    p.line(ox + 23, by - 1, ox + 30, by - 16, col, 4)
    p.ell(ox + 28, by - 20, ox + 36, by - 14, col)
    p.px(ox + 33, by - 18, "black")
    p.line(ox + 2, by - 3, ox, by + 6, dk, 1)
    cloth = C(S.get("barding")) or NC["red"]
    p.poly([(ox + 8, by - 10), (ox + 20, by - 10), (ox + 21, by + 3), (ox + 7, by + 3)], cloth)
    for x in range(ox + 8, ox + 21, 2):
        p.px(x, by + 3, "gold")
    p.rect(ox + 10, by - 13, ox + 18, by - 10, "gold")
    return ox + 14, by - 12


def draw_chariot(p, fx, S, ps, ox, gy):
    f = ps["f"]
    S2 = dict(S)
    S2["saddle"] = False
    hx, hy = draw_horse(p, fx, S2, {"f": f if f != 5 else 2, "arm": "idle"}, ox + 16, gy)
    # car behind the horse, with a big spoked wheel
    cc = C(S.get("car")) or NC["gold"]
    p.line(ox + 14, gy - 12, ox + 22, gy - 12, "brown", 1)
    p.poly([(ox + 2, gy - 18), (ox + 15, gy - 16), (ox + 15, gy - 8), (ox + 2, gy - 9)], cc)
    p.line(ox + 2, gy - 18, ox + 15, gy - 16, sh(cc, 1.3), 1)
    for k in range(2, 14, 3):
        p.px(ox + k, gy - 13, sh(cc, 0.6))
    cx, cy = ox + 8, gy - 6
    p.arc((cx - 6, cy - 6, cx + 6, cy + 6), 0, 360, "brown", 2)
    rot = f * 15
    for k in range(6):
        a = math.radians(k * 60 + rot)
        p.line(cx, cy, cx + math.cos(a) * 5, cy + math.sin(a) * 5, "leather", 1)
    p.ell(cx - 1, cy - 1, cx + 1, cy + 1, "gold")
    return ox + 8, gy - 18


def draw_elephant(p, fx, S, ps, ox, gy, mammoth=False):
    f = ps["f"]
    col = C(S.get("horse")) or (NC["grey"] if not mammoth else NC["brown"])
    dk = sh(col, 0.72)
    bob = 1 if f in (1, 3) else 0
    raise_ = 3 if f == 5 else (1 if f == 4 else 0)
    by = gy - 20 + bob
    for i, x in enumerate([ox + 6, ox + 13, ox + 26, ox + 33]):
        ph = (1 if ((i + f) % 2) else -1) if f in (2, 3) else 0
        p.rect(x + ph, by + 6, x + ph + 4, gy - 1, dk if i % 2 else col)
        p.rect(x + ph, gy - 1, x + ph + 4, gy, "ivory")
    p.ell(ox + 1, by - 13, ox + 40, by + 10, col)
    p.ell(ox + 4, by + 1, ox + 38, by + 10, dk)
    if mammoth:
        for x in range(ox + 3, ox + 40, 2):
            p.line(x, by + 2, x - 1, by + 11 + (x % 3), sh(col, 0.6), 1)
        p.ell(ox + 30, by - 22, ox + 44, by - 4, col)  # domed head
    # head, ear, trunk
    p.ell(ox + 31, by - 16, ox + 48, by + 2, col)
    p.ell(ox + 28, by - 13, ox + 37, by + 2, sh(col, 0.85) if not mammoth else sh(col, 0.7))
    p.px(ox + 42, by - 9, "black")
    tr = [(ox + 45, by - 4), (ox + 48, by + 3 - raise_ * 3), (ox + 49, by + 10 - raise_ * 6), (ox + 47, by + 15 - raise_ * 6)]
    for i in range(len(tr) - 1):
        p.line(tr[i][0], tr[i][1], tr[i + 1][0], tr[i + 1][1], col, 3)
    tc = NC["ivory"]
    if mammoth:
        p.arc((ox + 38, by - 6, ox + 54, by + 12), 300, 90 + 40, tc, 2)
    else:
        p.line(ox + 42, by + 1, ox + 50, by + 4, tc, 2)
        if S.get("tusk_gold"):
            p.px(ox + 50, by + 4, "gold")
            p.px(ox + 49, by + 4, "gold")
    # caparison and headpiece
    cap = C(S.get("barding")) or NC["red"]
    tc2 = C(S.get("barding_trim")) or NC["gold"]
    if not mammoth or S.get("barding"):
        p.poly([(ox + 8, by - 12), (ox + 30, by - 12), (ox + 32, by + 4), (ox + 6, by + 4)], cap)
        p.line(ox + 6, by + 4, ox + 32, by + 4, tc2, 1)
        for x in range(ox + 8, ox + 32, 3):
            p.px(x, by + 3, tc2)
            p.px(x + 1, by + 5, tc2)
        p.poly([(ox + 36, by - 16), (ox + 44, by - 15), (ox + 43, by - 8), (ox + 37, by - 9)], tc2)
        p.px(ox + 40, by - 12, "red")
    # howdah / saddle-cloth on top
    if S.get("howdah", not mammoth):
        p.rect(ox + 12, by - 18, ox + 26, by - 12, tc2)
        p.rect(ox + 13, by - 17, ox + 25, by - 13, cap)
        p.line(ox + 12, by - 18, ox + 12, by - 24, tc2, 1)
        p.line(ox + 26, by - 18, ox + 26, by - 24, tc2, 1)
        p.poly([(ox + 10, by - 24), (ox + 19, by - 29), (ox + 28, by - 24)], sh(cap, 1.2))
        return ox + 19, by - 14
    return ox + 20, by - 12


def draw_cloud(p, fx, S, ps, ox, gy):
    f = ps["f"]
    bob = [0, 1, 0, -1, 0, -1, 0, 0][f]
    cy = gy - 4 + bob
    for k, (dx, r) in enumerate([(0, 4), (6, 5), (12, 4), (17, 3), (-5, 3)]):
        p.ell(ox + dx - r, cy - r, ox + dx + r, cy + r, "white" if k % 2 == 0 else "cream")
    p.line(ox - 8, cy + 1, ox + 20, cy + 1, "gold", 1)
    for k in range(3):
        fx.px(ox - 10 - k * 2, cy - 1 + k, (255, 250, 220), 180 - k * 50)
    return ox + 6, cy - 14


# ------------------------------------------------------------------ unique beasts (the leader IS the creature)
def beast_trex(p, fx, S, ps, W):
    f = ps["f"]
    col = C(S.get("main")) or NC["green"]
    dk, lt = sh(col, 0.66), sh(col, 1.25)
    bob = 1 if f in (1, 3) else 0
    lunge = 4 if f == 5 else (-2 if f == 4 else 0)
    jaw = 4 if f in (4, 5) else 1
    gy = W - 2
    by = gy - 22 + bob
    # tail
    p.poly([(14 + lunge, by - 4), (0, by - 10), (1, by - 7), (14 + lunge, by + 4)], col)
    # legs
    for i, (x, sgn) in enumerate([(17, -1), (26, 1)]):
        ph = (sgn if f == 2 else (-sgn if f == 3 else 0))
        c2 = dk if i == 0 else col
        p.poly([(x - 3 + lunge, by), (x + 4 + lunge, by), (x + 3 + ph * 2, gy - 4), (x - 1 + ph * 2, gy - 4)], c2)
        p.rect(x - 2 + ph * 2, gy - 4, x + 5 + ph * 2, gy, sh(c2, 0.8))
        p.px(x + 5 + ph * 2, gy, "bone")
    # body
    p.ell(10 + lunge, by - 10, 36 + lunge, by + 8, col)
    p.ell(14 + lunge, by - 2, 34 + lunge, by + 8, lt)
    for x in range(14, 34, 4):
        p.px(x + lunge, by - 9, dk)
        p.px(x + 1 + lunge, by - 8, dk)
    # neck + head
    hx, hy = 34 + lunge, by - 20
    p.poly([(28 + lunge, by - 8), (hx, hy + 4), (hx + 4, hy + 10), (34 + lunge, by + 2)], col)
    p.rect(hx - 2, hy, hx + 16, hy + 7, col)
    p.rect(hx + 2, hy + 7, hx + 15, hy + 7 + jaw, dk)
    p.rect(hx + 3, hy + 8 + jaw, hx + 15, hy + 9 + jaw, col)
    for x in range(hx + 4, hx + 16, 2):
        p.px(x, hy + 7, "white")
        p.px(x + 1, hy + 8 + jaw - 1, "white")
    p.px(hx + 6, hy + 2, "yellow")
    fx.px(hx + 6, hy + 2, (255, 230, 80), 220)
    p.line(hx + 4, hy - 1, hx + 9, hy + 4, sh(col, 0.5))  # scar
    # small arms
    p.line(32 + lunge, by - 2, 36 + lunge, by + 3, dk, 2)
    # crown of bone spikes
    for k, x in enumerate(range(hx, hx + 9, 3)):
        p.poly([(x, hy), (x + 1, hy - 4 - (k % 2) * 2), (x + 2, hy)], "gold")
    if f == 5:
        for k in range(6):
            fx.px(hx + 17 + k, hy + 5 + (k % 3) - 1, (255, 255, 255), 160 - k * 20)


def beast_raptor(p, fx, S, ps, W):
    f = ps["f"]
    col = C(S.get("main")) or NC["teal"]
    dk = sh(col, 0.66)
    bob = 1 if f in (1, 3) else 0
    lunge = 4 if f == 5 else (-2 if f == 4 else 0)
    gy = W - 2
    by = gy - 15 + bob
    p.poly([(12 + lunge, by - 3), (0, by - 7), (1, by - 4), (12 + lunge, by + 3)], col)
    for i, x in enumerate((17, 23)):
        ph = (1 if (i + f) % 2 else -1) if f in (2, 3) else 0
        p.line(x + lunge, by + 2, x + ph * 3, gy - 2, dk if i == 0 else col, 2)
        p.line(x + ph * 3, gy - 2, x + ph * 3 + 4, gy, dk if i == 0 else col, 1)
        p.px(x + ph * 3 + 2, gy - 3, "bone")  # sickle claw
    p.ell(10 + lunge, by - 6, 30 + lunge, by + 5, col)
    for x in range(13, 29, 3):
        p.line(x + lunge, by - 5, x + lunge - 1, by - 9, "red" if x % 2 else "orange", 1)  # feather crest
    hx, hy = 29 + lunge, by - 13
    p.line(26 + lunge, by - 3, hx, hy + 4, col, 3)
    p.rect(hx - 1, hy, hx + 10, hy + 4, col)
    p.rect(hx + 2, hy + 4 + (2 if f in (4, 5) else 0), hx + 10, hy + 5 + (2 if f in (4, 5) else 0), dk)
    for x in range(hx + 3, hx + 10, 2):
        p.px(x, hy + 4, "white")
    p.px(hx + 4, hy + 1, "yellow")
    fx.px(hx + 4, hy + 1, (255, 230, 60), 230)
    p.line(hx, hy + 2, hx + 6, hy + 2, "red")  # war paint
    for k in range(4):
        p.line(hx - 1 - k, hy, hx - 3 - k * 2, hy - 5 - k, ("red", "gold", "red", "white")[k], 1)
    p.line(26 + lunge, by - 1, 30 + lunge, by + 3, dk, 1)


def beast_trike(p, fx, S, ps, W):
    f = ps["f"]
    col = C(S.get("main")) or NC["olive"]
    dk, lt = sh(col, 0.66), sh(col, 1.25)
    bob = 1 if f in (1, 3) else 0
    lunge = 5 if f == 5 else (-2 if f == 4 else 0)
    gy = W - 2
    by = gy - 16 + bob
    p.poly([(8, by - 4), (0, by), (8, by + 3)], col)
    for i, x in enumerate((9, 16, 28, 35)):
        ph = (1 if (i + f) % 2 else -1) if f in (2, 3) else 0
        p.rect(x + ph, by + 4, x + ph + 4, gy - 1, dk if i % 2 else col)
        p.rect(x + ph, gy - 1, x + ph + 4, gy, "bone")
    p.ell(5, by - 12, 41, by + 8, col)
    p.ell(8, by - 1, 40, by + 8, dk)
    for x in range(10, 38, 5):  # iron plates on the back
        p.rect(x, by - 13, x + 3, by - 10, "iron")
        p.px(x + 1, by - 13, "steel")
    hx = 37 + lunge
    p.poly([(hx - 3, by - 20), (hx + 4, by - 24), (hx + 6, by - 6), (hx - 2, by + 2)], lt)  # frill
    for k in range(5):
        p.px(hx + 4 - k, by - 23 + k * 4, "gold")
    p.ell(hx, by - 10, hx + 15, by + 2, col)
    p.poly([(hx + 13, by - 3), (hx + 18, by + 1), (hx + 13, by + 2)], dk)  # beak
    p.px(hx + 6, by - 6, "red")
    fx.px(hx + 6, by - 6, (255, 80, 40), 230)
    for (x0, y0, x1, y1) in [(hx + 6, by - 9, hx + 17, by - 18), (hx + 9, by - 8, hx + 19, by - 15), (hx + 13, by - 4, hx + 17, by - 9)]:
        p.line(x0, y0, x1, y1, "iron", 2)  # iron-capped horns
        p.px(x1, y1, "white")


def beast_sauropod(p, fx, S, ps, W):
    f = ps["f"]
    col = C(S.get("main")) or NC["olive"]
    dk = sh(col, 0.66)
    bob = 1 if f in (1, 3) else 0
    sw = [0, 1, 0, -1, -2, 3, 0, 0][f]
    gy = W - 2
    by = gy - 14 + bob
    p.poly([(8, by - 4), (0, by + 4), (1, by + 6), (10, by + 3)], col)
    for i, x in enumerate((9, 15, 26, 32)):
        ph = (1 if (i + f) % 2 else -1) if f in (2, 3) else 0
        p.rect(x + ph, by + 2, x + ph + 4, gy, dk if i % 2 else col)
    p.ell(5, by - 12, 38, by + 7, col)
    p.ell(8, by - 2, 36, by + 7, dk)
    pts = [(32, by - 8), (38 + sw, by - 20), (42 + sw, by - 30), (46 + sw, by - 37)]
    for i in range(len(pts) - 1):
        p.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], col, 5 - i)
    hx, hy = pts[-1]
    p.ell(hx - 2, hy - 3, hx + 7, hy + 3, col)
    p.px(hx + 4, hy - 1, "black")
    for (x, y) in [(10, by - 11), (16, by - 12), (22, by - 12), (28, by - 11), (34, by - 9)]:  # moss and vines
        p.rect(x, y, x + 3, y + 1, "green")
        p.px(x + 1, y + 2, "jade")
    p.rect(hx - 1, hy - 5, hx + 4, hy - 3, "jade")
    for k in range(3):
        fx.px(12 + k * 9, by - 15 - (f + k) % 3, (160, 240, 120), 200)


def beast_arthro(p, fx, S, ps, W):
    f = ps["f"]
    col = C(S.get("main")) or NC["plum"]
    dk, lt = sh(col, 0.65), sh(col, 1.35)
    bob = 1 if f in (1, 3) else 0
    lunge = 4 if f == 5 else (-2 if f == 4 else 0)
    gy = W - 2
    by = gy - 14 + bob
    for k in range(6):
        x = 10 + k * 5
        ph = (1 if (k + f) % 2 else -1) if f in (2, 3) else 0
        p.line(x, by, x - 3 + ph * 2, by + 6, dk, 1)
        p.line(x - 3 + ph * 2, by + 6, x - 2 + ph * 2, gy, dk, 1)
    for k in range(5):  # segmented abdomen
        x = 4 + k * 6
        p.ell(x, by - 7 - k, x + 9, by + 4 - k // 2, col if k % 2 else dk)
        p.line(x + 2, by - 6 - k, x + 7, by - 6 - k, lt)
    hx = 34 + lunge
    p.ell(hx - 4, by - 18, hx + 8, by - 4, col)
    for (dx, dy) in [(4, -14), (6, -12), (5, -10)]:
        p.px(hx + dx, by + dy, "lime")
        fx.px(hx + dx, by + dy, (150, 255, 120), 230)
    open_ = 2 if f in (4, 5) else 0
    p.line(hx + 6, by - 8, hx + 13, by - 10 - open_, "bone", 2)  # mandibles
    p.line(hx + 6, by - 5, hx + 13, by - 3 + open_, "bone", 2)
    p.line(hx, by - 18, hx - 4, by - 28, dk, 1)  # antennae
    p.line(hx + 3, by - 18, hx + 6, by - 29, dk, 1)
    for x in range(8, 30, 6):  # spines
        p.poly([(x, by - 9), (x + 1, by - 15), (x + 2, by - 9)], lt)
    p.rect(hx - 3, by - 21, hx + 5, by - 19, "gold")  # a crown grown of chitin
    for x in (hx - 3, hx + 1, hx + 5):
        p.px(x, by - 22, "gold")


def beast_sabre(p, fx, S, ps, W):
    f = ps["f"]
    col = C(S.get("main")) or NC["orange"]
    dk = sh(col, 0.66)
    bob = 1 if f in (1, 3) else 0
    lunge = 4 if f == 5 else (-2 if f == 4 else 0)
    gy = W - 2
    by = gy - 14 + bob
    p.line(6, by - 3, 0, by - 10 + (f % 2), col, 2)
    for i, x in enumerate((9, 13, 26, 30)):
        ph = (1 if (i + f) % 2 else -1) if f in (2, 3) else 0
        lx = x + (lunge if x > 20 else 0)
        p.line(lx, by + 2, lx + ph * 2, gy - 1, dk if i % 2 else col, 3)
        p.rect(lx + ph * 2 - 1, gy - 1, lx + ph * 2 + 2, gy, sh(col, 0.5))
    p.ell(4, by - 7, 34 + lunge, by + 6, col)
    for x in range(8, 32, 4):
        p.line(x, by - 6, x + 1, by - 1, dk, 1)  # stripes
    hx = 31 + lunge
    p.ell(hx - 2, by - 13, hx + 10, by - 1, col)
    p.ell(hx + 5, by - 8, hx + 12, by - 2, sh(col, 1.25))
    p.px(hx + 6, by - 10, "yellow")
    fx.px(hx + 6, by - 10, (255, 230, 60), 230)
    open_ = 2 if f in (4, 5) else 0
    p.line(hx + 7, by - 3, hx + 8, by + 4 + open_, "white", 1)
    p.line(hx + 9, by - 3, hx + 10, by + 4 + open_, "white", 1)
    p.poly([(hx, by - 13), (hx + 1, by - 16), (hx + 3, by - 13)], col)
    # bone armour and a war-paint crest
    p.rect(12, by - 9, 24, by - 6, "bone")
    for x in range(12, 25, 3):
        p.px(x, by - 9, "white")
        p.px(x + 1, by - 8, "black")
    p.line(hx + 1, by - 11, hx + 7, by - 11, "red")


def beast_alienqueen(p, fx, S, ps, W):
    f = ps["f"]
    col = C(S.get("main")) or NC["obsidian"]
    lt = sh(col, 1.8)
    bob = 1 if f in (1, 3) else 0
    lunge = 3 if f == 5 else (-2 if f == 4 else 0)
    gy = W - 2
    by = gy - 16 + bob
    p.ell(0, by - 6, 22, by + 10, sh(col, 1.3))  # egg sac
    for k in range(4):
        p.ell(3 + k * 4, by + 1 + (k % 2), 6 + k * 4, by + 4 + (k % 2), (120, 220, 90))
    for i, x in enumerate((20, 26, 32)):
        ph = (1 if (i + f) % 2 else -1) if f in (2, 3) else 0
        p.line(x, by, x + 3 + ph * 2, gy - 6, col, 2)
        p.line(x + 3 + ph * 2, gy - 6, x + ph * 2, gy, col, 1)
    p.ell(18, by - 14, 34 + lunge, by + 3, col)
    for yy in range(by - 12, by + 2, 3):
        p.line(20, yy, 32 + lunge, yy, lt)
    hx, hy = 30 + lunge, by - 26
    p.line(26 + lunge, by - 10, hx + 2, hy + 8, col, 4)
    p.poly([(hx - 10, hy - 6), (hx + 2, hy - 2), (hx + 12, hy + 4), (hx + 10, hy + 8), (hx - 2, hy + 6)], col)  # crest
    p.ell(hx + 2, hy + 2, hx + 13, hy + 9, col)
    for x in range(hx + 6, hx + 13, 2):
        p.px(x, hy + 9, "white")
    p.px(hx + 8, hy + 4, "lime")
    fx.px(hx + 8, hy + 4, (150, 255, 120), 255)
    reach = 6 if f == 5 else 0
    for k, a in enumerate((20, -10)):  # scything forelimbs
        x0, y0 = 30 + lunge, by - 10 + k * 4
        r = math.radians(a + (40 if f == 4 else 0))
        x1, y1 = x0 + math.cos(r) * (9 + reach), y0 - math.sin(r) * (9 + reach)
        p.line(x0, y0, x1, y1, col, 2)
        p.line(x1, y1, x1 + 3, y1 + 4, "bone", 1)
    for k in range(3):
        fx.px(4 + k * 7, by - 7 - (f + k) % 3, (150, 255, 120), 180)


def beast_titan(p, fx, S, ps, W):
    f = ps["f"]
    col = C(S.get("main")) or NC["iron"]
    dk, lt = sh(col, 0.62), sh(col, 1.3)
    gl = C(S.get("glow")) or NC["red"]
    bob = 1 if f in (1, 3) else 0
    lunge = 3 if f == 5 else (-2 if f == 4 else 0)
    gy = W - 2
    X = 24
    by = gy - 20 + bob
    for i, (x, sgn) in enumerate([(X - 7, -1), (X + 3, 1)]):
        ph = (sgn if f == 2 else (-sgn if f == 3 else 0))
        p.rect(x + ph * 2, by + 2, x + ph * 2 + 5, gy - 3, dk if i == 0 else col)
        p.rect(x + ph * 2 - 1, gy - 3, x + ph * 2 + 7, gy, dk)
        p.px(x + ph * 2 + 2, by + 8, gl)
    p.rect(X - 11, by - 20, X + 10 + lunge, by + 3, col)  # chest
    p.rect(X - 9, by - 18, X + 8 + lunge, by - 15, lt)
    p.ell(X - 3, by - 12, X + 4, by - 5, dk)
    p.ell(X - 2, by - 11, X + 3, by - 6, gl)  # core
    fx.ell(X - 6, by - 15, X + 7, by - 2, gl, 80)
    fx.px(X, by - 9, (255, 255, 255), 255)
    p.ell(X - 17, by - 24, X - 6, by - 13, col)  # shoulders
    p.ell(X + 5 + lunge, by - 24, X + 16 + lunge, by - 13, col)
    p.rect(X - 4, by - 29, X + 5, by - 20, col)  # head
    p.rect(X - 2, by - 26, X + 6, by - 24, "obsidian")
    p.line(X - 1, by - 25, X + 6, by - 25, gl)
    fx.line(X - 1, by - 25, X + 6, by - 25, gl, 1, 255)
    p.line(X - 3, by - 29, X - 5, by - 34, lt, 1)
    p.px(X - 5, by - 35, gl)
    # arms: a cannon arm and a crushing fist
    p.rect(X - 17, by - 14, X - 12, by - 2, dk)
    p.rect(X - 18, by - 3, X - 11, by + 2, col)
    if f in (4, 5):
        p.rect(X + 10 + lunge, by - 22, X + 24 + lunge, by - 17, dk)
        p.rect(X + 22 + lunge, by - 23, X + 26 + lunge, by - 16, col)
        if f == 5:
            fx.ell(X + 25 + lunge, by - 24, X + 32 + lunge, by - 15, gl, 220)
    else:
        p.rect(X + 11, by - 15, X + 16, by - 3, dk)
        p.rect(X + 10, by - 4, X + 17, by + 1, col)
    for (x, y) in [(X - 8, by - 2), (X + 6, by - 2), (X - 14, by - 20), (X + 12, by - 20)]:
        p.px(x, y, lt)


BEASTS = {"trex": beast_trex, "raptor": beast_raptor, "trike": beast_trike, "sauropod": beast_sauropod, "arthro": beast_arthro,
          "sabre": beast_sabre, "alienqueen": beast_alienqueen, "titan": beast_titan}


# ------------------------------------------------------------------ auras
def draw_aura(fx, glow, kind, W, cx, cy, f, seed, tip):
    if kind == "none":
        return
    cols = AURA_COL[kind]
    rnd = random.Random(seed * 31 + f * 7)
    if kind in ("holy", "void", "plasma", "fire", "gold", "time", "data", "water", "frost", "lightning"):
        a = {"holy": 70, "void": 80, "plasma": 60, "fire": 55, "gold": 45, "time": 50, "data": 40, "water": 45, "frost": 50, "lightning": 45}[kind]
        r = W * 0.3
        glow.ell(cx - r * 0.8, cy - r * 1.1, cx + r * 0.8, cy + r * 0.7, cols[0], a // 4)
        glow.ell(cx - r * 0.5, cy - r * 0.8, cx + r * 0.5, cy + r * 0.4, cols[1], a // 3)
    n = 10
    for k in range(n):
        x = cx + (rnd.random() - 0.5) * W * 0.7
        y = cy + (rnd.random() - 0.5) * W * 0.75
        c = cols[rnd.randrange(3)]
        if kind == "lightning":
            if k < 2:
                x0, y0 = x, y
                for s in range(4):
                    x1, y1 = x0 + rnd.randint(-3, 3), y0 + 3
                    fx.line(x0, y0, x1, y1, cols[0], 1, 255)
                    x0, y0 = x1, y1
            else:
                fx.px(x, y, c, 220)
        elif kind == "fire":
            y = cy + W * 0.2 - ((rnd.random() * W * 0.5 + f * 3) % (W * 0.5))
            fx.px(x, y, c, 230)
            fx.px(x, y - 1, cols[0], 150)
        elif kind == "frost":
            fx.px(x, y, c, 220)
            if k % 3 == 0:
                fx.px(x - 1, y, c, 140)
                fx.px(x + 1, y, c, 140)
                fx.px(x, y - 1, c, 140)
                fx.px(x, y + 1, c, 140)
        elif kind == "time":
            if k < 2:
                rr = 6 + ((f * 3 + k * 7) % 12)
                fx.arc((cx - rr, cy - rr, cx + rr, cy + rr), 20 + k * 90 + f * 15, 120 + k * 90 + f * 15, cols[0], 1, 200)
            else:
                fx.px(x, y, c, 200)
        elif kind == "data":
            y = (y + f * 2) % W
            fx.rect(x, y, x + 1, y + 1, c, 200)
        elif kind == "blood":
            fx.px(x, cy + W * 0.25 + rnd.random() * 4, cols[k % 3], 220)
        elif kind == "smoke":
            if f in (4, 5) or k < 4:
                fx.ell(x - 2, y - 2, x + 2, y + 2, c, 110)
        elif kind == "water":
            fx.px(x, y, c, 200)
            if k < 3:
                fx.arc((x - 3, cy + W * 0.3 - 2, x + 3, cy + W * 0.3 + 2), 180, 360, cols[1], 1, 200)
        else:
            fx.px(x, y, c, 220 if k % 2 else 150)
    if tip is not None and kind in ("lightning", "fire", "holy", "plasma", "void", "frost") and f in (4, 5):
        for k in range(4):
            fx.px(tip[0] + rnd.randint(-2, 2), tip[1] + rnd.randint(-2, 2), cols[k % 3], 230)


# ------------------------------------------------------------------ one frame, one strip
SIZE = {"foot": 40, "cloud": 40, "horse": 48, "barded": 48, "sleipnir": 48, "camel": 48, "chariot": 48, "raptor": 48, "sabre": 48,
        "elephant": 56, "mammoth": 56, "trex": 56, "trike": 56, "sauropod": 56, "arthro": 56, "alienqueen": 56, "titan": 56}


def frame(fid, S, f):
    body = S.get("body", "foot")
    W = SIZE[body]
    ps = pose(f if f != 7 else 0)
    if f == 6:
        ps = pose(6)
    p = P(W)
    fx = P(W)
    glow = P(W)
    tip = None
    if body in BEASTS:
        BEASTS[body](p, fx, S, ps, W)
        cx, cy = W / 2, W * 0.55
    else:
        gy = W - 2
        if body == "foot":
            X, Y = 18 + ps["lean"], gy - 10 + ps["bob"]
            if "four_arms" in S.get("extras", []):
                X = 19 + ps["lean"]
            tip = draw_humanoid(p, fx, glow, X, Y, S, ps)
        else:
            if body in ("horse", "barded", "sleipnir"):
                hx, hy = draw_horse(p, fx, S, ps, 4, gy, "sleipnir" if body == "sleipnir" else "horse")
            elif body == "camel":
                hx, hy = draw_camel(p, fx, S, ps, 4, gy)
            elif body == "chariot":
                hx, hy = draw_chariot(p, fx, S, ps, 2, gy)
            elif body in ("elephant", "mammoth"):
                hx, hy = draw_elephant(p, fx, S, ps, 1, gy, body == "mammoth")
            elif body == "cloud":
                hx, hy = draw_cloud(p, fx, S, ps, 14, gy)
            ps2 = dict(ps)
            ps2["walk"] = 0
            seated = body not in ("chariot", "cloud")
            if body == "chariot":
                # the driver stands in the car: draw only from the waist up over it
                tip = draw_humanoid(p, fx, glow, hx + 1, hy + 3 + ps["bob"], S, ps2, True)
            else:
                tip = draw_humanoid(p, fx, glow, hx + ps["lean"], hy + (ps["bob"] if body == "cloud" else 0), S, ps2, seated)
        cx, cy = W * 0.45, W * 0.55
    seed = sum(ord(c) for c in fid)
    draw_aura(fx, glow, S.get("aura", "none"), W, cx, cy, f, seed, tip)
    body_img = G.rim_shade(G.outline(p.img))
    out = Image.alpha_composite(glow.img, body_img)
    out = Image.alpha_composite(out, fx.img)
    if f == 6:
        out = G.tint(out, (255, 255, 255), 0.5)
    if f == 7:
        out = out.rotate(80, resample=Image.NEAREST, center=(W * 0.5, W - 2), translate=(-2, -1))
        out = G.tint(out, (50, 46, 58), 0.42)
    return out


def strip(fid, S):
    W = SIZE[S.get("body", "foot")]
    st = Image.new("RGBA", (W * 8, W), (0, 0, 0, 0))
    for f in range(8):
        st.paste(frame(fid, S, f), (f * W, 0))
    return st


# ------------------------------------------------------------------ the hundred
def D(**k):
    return k


LEADERS = {
 # --- the ancient world
 "macedon": D(body="barded", horse="black", mane="black", barding="purple", saddle_col="purple", head="attic", helm_col="bronze", crest="white", crest2="purple",
              armor="cuirass", metal="gold", main="purple", trim="white", skin=1, hair=(200, 150, 70), hairstyle="long", cape="long", cape_col="purple",
              weapon="xiphos", aura="gold", legs="tan"),
 "rome": D(head="laurel", laurel_gold=True, armor="cuirass", metal="bronze", main="crimson", trim="gold", skin=1, hair="brown", cape="royal",
           cape_col="crimson", weapon="gladius", shield="scutum", shield_col="crimson", aura="gold", legs="tan", boots="leather"),
 "sparta": D(head="corinthian", helm_col="bronze", crest="red", armor="cuirass", metal="bronze", main="red", trim="bronze", skin=2, hair="black",
             beard="full", cape="long", cape_col="red", weapon="spear", shield="hoplon", shield_col="bronze", shield_trim="gold", shield_emblem="lambda",
             aura="blood", legs="bronze", boots="bronze"),
 "carthage": D(body="elephant", barding="purple", barding_trim="gold", tusk_gold=True, head="corinthian", helm_col="steel", crest="purple",
               armor="cuirass", metal="steel", main="purple", trim="gold", skin=3, hair="black", beard="full", extras=["eyepatch"], cape="long",
               cape_col="purple", weapon="spear", aura="gold"),
 "egypt": D(body="chariot", car="gold", horse="white", mane="white", barding="royal", head="khepresh", armor="bare", main="white", trim="gold",
            skin=4, hairstyle="bald", necklace="turq", gold_chest=True, gem="turq", weapon="bow", wcol="gold", aura="gold"),
 "persia": D(head="tiara", crown_col="gold", gem="royal", armor="regal", main="purple", trim="gold", skin=2, hair="black", beard="curled",
             hairstyle="long", cape="royal", cape_col="purple", weapon="scepter", gem2="red", aura="gold", long_sleeve=True),
 "qin": D(head="mianguan", armor="hanfu", main="black", trim="gold", skin=1, hair="black", beard="fu", cape="long", cape_col="black",
          weapon="jian", wcol="silver", aura="void", long_sleeve=True),
 "assyria": D(body="chariot", car="bronze", horse="black", barding="red", head="assyrian", armor="robe", main="red", trim="gold", skin=3,
              hair="black", beard="curled", hairstyle="long", weapon="bow", aura="fire"),
 "babylon": D(head="babylon", armor="regal", main="royal", trim="gold", skin=3, hair="black", beard="curled", hairstyle="long", cape="long",
              cape_col="gold", weapon="spear", wcol="gold", aura="gold", long_sleeve=True),
 "huns": D(body="horse", horse="tan", mane="brown", saddle_col="fur", head="wolfpelt", armor="lamellar", main="leather", trim="red", skin=2,
           hair="black", beard="fu", cape="fur", cape_col="fur", weapon="sabre", extras=["warpaint"], paint="red", aura="blood"),
 "maurya": D(body="elephant", barding="saffron", barding_trim="gold", head="chada", crown_col="gold", armor="bare", main="saffron", trim="gold",
             skin=4, hair="black", beard="moustache", necklace="gold", gold_chest=True, weapon="sword", wcol="gold", aura="gold"),
 "epirus": D(head="goathorns", helm_col="gold", armor="cuirass", metal="gold", main="red", trim="white", skin=1, hair="brown", beard="short",
             cape="long", cape_col="red", weapon="spear", shield="hoplon", shield_col="red", shield_emblem="star", aura="fire", legs="tan"),
 "seleucid": D(body="barded", horse="grey", barding="steel", barding_trim="gold", chanfron="gold", head="attic", helm_col="steel", crest="royal",
               crest2="gold", armor="mail", metal="steel", main="royal", trim="gold", skin=1, hair="brown", beard="full", cape="short",
               cape_col="royal", weapon="lance", pennant="royal", aura="none"),
 "gaul": D(head="winged", helm_col="bronze", wing_col="white", armor="mail", metal="iron", main="green", trim="gold", skin=0, hair="orange",
           hairstyle="long", beard="big_moustache", necklace="gold", cape="short", cape_col="green", weapon="longsword", shield="round",
           shield_col="green", shield_emblem="boss", aura="nature", legs=(120, 90, 50)),
 "byzantium": D(body="barded", horse="white", barding="purple", barding_trim="gold", chanfron="gold", head="attic", helm_col="gold",
                crest="white", crest2="crimson", armor="lamellar", main="gold", trim="purple", skin=1, hair="black", beard="short", cape="long",
                cape_col="purple", weapon="spear", aura="holy"),
 "mongol": D(body="horse", horse="brown", mane="black", saddle_col="red", head="furhat", hat_col="royal", tassel=True, armor="lamellar",
             main="royal", trim="gold", skin=2, hair="black", beard="fu", cape="fur", cape_col="fur", weapon="bow", extras=["quiver"],
             aura="none"),
 "viking": D(head="vikinghelm", helm_col="iron", armor="fur", main="dark", trim="leather", skin=0, hair="gold", hairstyle="braids",
             beard="braided", extras=["warpaint"], paint="royal", cape="fur", cape_col="fur", weapon="greataxe", off_weapon="axe", aura="frost",
             legs="brown"),
 "england": D(head="bascinetcrown", armor="plate", surcoat="red", emblem="lions", metal="steel", main="red", trim="gold", skin=0, hair="brown",
              weapon="longsword", aura="holy", legs="steel", boots="iron"),
 "france": D(body="barded", horse="white", mane="white", barding="royal", barding_emblem="fleur", head="none", armor="plate", metal="silver",
             main="royal", trim="gold", skin=0, hair="brown", hairstyle="bob", extras=["banner", "halo"], banner_col="white", banner_mark="gold",
             weapon="longsword", aura="holy"),
 "ayyubid": D(body="horse", horse="white", mane="grey", saddle_col="emerald", head="turbanhelm", turban_col="white", helm_gold=True,
              armor="mail", metal="steel", main="emerald", trim="gold", skin=2, hair="black", beard="full", cape="long", cape_col="emerald",
              weapon="scimitar", aura="gold"),
 "templar": D(head="coif", armor="mail", surcoat="white", emblem="cross", emblem_col="red", metal="steel", main="white", trim="red", skin=0,
              hair="white", beard="long", beard_col="white", cape="long", cape_col="white", weapon="longsword", shield="heater", shield_col="white",
              shield_emblem="cross", shield_emblem_col="red", aura="holy"),
 "hre": D(body="barded", horse="black", barding="gold", barding_trim="black", head="crown", armor="plate", metal="steel", main="gold", trim="black",
          skin=0, hair="red", beard="full", beard_col="red", cape="royal", cape_col="crimson", weapon="longsword", shield="heater", shield_col="gold",
          shield_emblem="eagle", aura="gold"),
 "teutonic": D(body="barded", horse="grey", barding="white", barding_emblem="cross", barding_emblem_col="black", head="greathelm", helm_crest="wings",
               crest="black", armor="plate", surcoat="white", emblem="cross", emblem_col="black", metal="steel", main="white", trim="black", skin=0,
               cape="long", cape_col="white", weapon="longsword", aura="frost"),
 "scotland": D(head="greathelm", helm_crest="crown", armor="mail", surcoat="royal", metal="steel", main="royal", trim="white", skin=0, hair="red",
               beard="full", cape="short", cape_col="royal", weapon="axe", wcol="steel", shield="heater", shield_col="gold", shield_emblem="lion",
               shield_emblem_col="red", aura="none"),
 "timurid": D(body="barded", horse="black", barding="turq", barding_trim="gold", head="turbanhelm", turban_col="turq", helm_gold=True,
              armor="lamellar", main="turq", trim="gold", skin=2, hair="black", beard="goatee", cape="long", cape_col="maroon", weapon="mace",
              wcol="gold", aura="blood"),
 "mamluk": D(body="horse", horse="tan", mane="black", saddle_col="yellow", head="turbanhelm", turban_col="yellow", armor="lamellar", main="yellow",
             trim="red", skin=3, hair="black", beard="short", cape="short", cape_col="red", weapon="bow", extras=["quiver"], aura="fire"),
 "blackarmy": D(head="crown", armor="gothic", metal=(70, 70, 82), main="black", trim="gold", skin=0, hair="brown", hairstyle="long", cape="long",
                cape_col="black", weapon="longsword", shield="kite", shield_col="royal", shield_emblem="raven", extras=["ravens"], aura="void"),
 "khmer": D(body="elephant", barding="emerald", barding_trim="gold", head="chada", armor="bare", main="emerald", trim="gold", skin=4,
            hairstyle="bald", necklace="gold", gold_chest=True, weapon="spear", wcol="gold", aura="nature"),
 "mali": D(body="camel", horse="sand", barding="gold", head="bigcrown", armor="regal", main="gold", trim="white", skin=5, hair="black",
           beard="short", gold_chest=True, cape="royal", cape_col="gold", weapon="scepter", wguard="gold", gem="red", aura="gold"),
 "ottoman": D(head="bigturban", turban_col="white", cap_col="red", plume="white", armor="robe", main="red", trim="gold", skin=1, hair="brown",
              beard="full", cape="long", cape_col="emerald", weapon="scimitar", aura="smoke"),
 "oda": D(head="nanban", helm_col="black", armor="lamellar", main="black", trim="gold", skin=1, hair="black", beard="moustache", cape="long",
          cape_col="crimson", weapon="matchlock", extras=["sashimono"], banner_col="gold", banner_mark="black", aura="smoke"),
 "takeda": D(head="kabuto", helm_col="red", maedate="antlers", yak=True, menpo=True, armor="lamellar", main="red", trim="gold", skin=1,
             hair="black", weapon="fan", extras=["sashimono"], banner_col="red", banner_mark="gold", aura="fire"),
 "tokugawa": D(head="kabuto", helm_col="black", maedate="fern", menpo=True, armor="lamellar", main="black", trim="gold", skin=1, hair="black",
               weapon="katana", extras=["sashimono"], banner_col="white", banner_mark="black", aura="void"),
 "ming": D(head="chinesehelm", helm_col="gold", crest="red", armor="lamellar", main="red", trim="gold", skin=1, hair="black", beard="fu",
           cape="long", cape_col="red", weapon="spear", aura="fire"),
 "shuhan": D(head="guan", armor="hanfu", main="green", trim="gold", skin=1, hair="black", beard="long", cape="long", cape_col="jade",
             weapon="jian", off_weapon="jian", aura="nature", long_sleeve=True),
 "caowei": D(body="barded", horse="black", barding="royal", head="chinesehelm", helm_col="obsidian", crest="royal", armor="lamellar", main="black",
             trim="royal", skin=1, hair="black", beard="goatee", cape="long", cape_col="royal", weapon="jian", aura="void"),
 "joseon": D(head="korean", crest="red", armor="lamellar", main="royal", trim="red", skin=1, hair="black", beard="goatee", cape="long",
             cape_col="red", weapon="longsword", wcol="silver", aura="water"),
 "mughal": D(body="barded", horse="white", mane="white", barding="emerald", barding_trim="gold", head="turban", turban_col="saffron", plume="white",
             pearls=True, armor="regal", main="emerald", trim="gold", skin=2, hair="black", beard="moustache", cape="royal", cape_col="emerald",
             weapon="scimitar", aura="gold"),
 "aztec": D(head="quetzal", armor="bare", main="turq", trim="gold", skin=4, hair="black", necklace="jade", gold_chest=True, gem="turq",
            cape="feather", cape_col="emerald", weapon="macuahuitl", shield="round", shield_col="turq", shield_trim="gold", shield_emblem="sun",
            aura="blood"),
 "inca": D(head="mascapaicha", armor="tunic", main="red", trim="gold", skin=4, hair="black", gold_chest=True, cape="long", cape_col="gold",
           weapon="starmace", wcol="gold", aura="gold", belt="gold"),
 "burma": D(body="barded", horse="white", barding="crimson", barding_trim="gold", head="chada", armor="regal", main="crimson", trim="gold", skin=3,
            hair="black", beard="moustache", weapon="sword", wcol="gold", aura="gold"),
 "siam": D(body="elephant", barding="crimson", barding_trim="gold", head="chada", crown_col="gold", armor="lamellar", main="crimson", trim="gold",
           skin=3, hair="black", weapon="naginata", aura="fire"),
 # --- the gunpowder age
 "poland": D(body="horse", horse="grey", mane="white", saddle_col="crimson", head="kalpak", hat_col="crimson", plume="white", armor="cuirass",
             metal="steel", main="crimson", trim="gold", skin=0, hair="brown", hairstyle="bald", beard="big_moustache", extras=["hussar_wings"],
             cape="fur", cape_col="fur", weapon="sabre", aura="lightning"),
 "tercios": D(head="morion", armor="gothic", metal=(56, 56, 66), main="black", trim="gold", skin=1, hair="black", beard="goatee", cape="short",
              cape_col="crimson", sash="crimson", weapon="sword", wcol="steel", aura="smoke"),
 "sweden": D(body="horse", horse="white", mane="white", head="plumedhat", hat_col="black", plume="gold", armor="buffcoat", main="tan",
             trim="royal", skin=0, hair="gold", beard="goatee", sash="royal", epaulets=False, weapon="sabre", aura="lightning", legs="royal",
             boots="black"),
 "prussia": D(head="tricorne", armor="coat", main="navy", trim="red", skin=0, hair="white", hairstyle="ponytail", sash="black", weapon="cane",
              aura="none", legs="cream", boots="black"),
 "grandearmee": D(body="horse", horse="white", mane="white", saddle_col="red", head="bicorne", armor="longcoat", main="grey", trim="royal", skin=0,
                  hair="brown", weapon="sabre", wcol="gold", aura="fire", legs="white", boots="black", epaulets=True),
 "britain": D(head="bicorne_tall", armor="coat", main="navy", trim="gold", skin=0, hair="grey", sash="crimson", weapon="telescope", aura="smoke",
              legs="white", boots="black"),
 "zulu": D(head="zulu", armor="bare", main="tan", trim="black", skin=5, hairstyle="bald", necklace="white", weapon="iklwa", shield="cowhide",
           aura="none", legs=(70, 48, 38), boots=(70, 48, 38)),
 "hussite": D(head="vikinghelm", helm_col="iron", armor="mail", surcoat="black", emblem="cross", emblem_col="red", metal="iron", main="black",
              trim="red", skin=0, hair="grey", beard="big_moustache", beard_col="grey", hairstyle="bald", extras=["eyepatch"], weapon="mace",
              wcol="iron", aura="fire"),
 # --- the primeval world
 "neanderthal": D(head="boneheaddress", armor="fur", main="fur", trim="brown", skin=3, hair="brown", hairstyle="wild", beard="full",
                  extras=["warpaint"], paint="red", weapon="club", aura="fire", legs="fur", boots="fur"),
 "mammoth": D(body="mammoth", horse=(110, 74, 50), barding="red", barding_trim="bone", howdah=False, head="boneheaddress", armor="fur",
              main="fur", trim="bone", skin=3, hair="brown", hairstyle="wild", beard="full", weapon="spear", wcol="bone", aura="frost"),
 "sabretooth": D(body="sabre", main="orange", aura="blood"),
 "cretaceous": D(body="trex", main=(70, 100, 60), aura="fire"),
 "jurassic": D(body="sauropod", main=(100, 116, 76), aura="nature"),
 "raptors": D(body="raptor", main=(70, 120, 120), aura="none"),
 "ceratopsian": D(body="trike", main=(150, 110, 70), aura="none"),
 "primordial": D(body="arthro", main=(110, 60, 110), aura="void"),
 "iceage": D(head="antlercrown", armor="fur", main="white", white_fur=True, trim="ice", skin=0, hair="white", hairstyle="long", beard="long",
             beard_col="white", cape="fur", cape_col="white", weapon="iceaxe", aura="frost", legs="white", boots="fur"),
 "bronzeage": D(head="coppercrown", armor="cuirass", metal="copper", main="tan", trim="copper", skin=2, hair="black", beard="full",
                necklace="copper", cape="short", cape_col="brown", weapon="khopesh", wcol="copper", shield="round", shield_col="copper",
                shield_emblem="sun", aura="gold"),
 "kush": D(head="kushcap", armor="bare", main="white", trim="gold", skin=6, hairstyle="bald", necklace="gold", gold_chest=True, cape="short",
           cape_col="crimson", weapon="bow", wcol="gold", extras=["quiver"], aura="gold"),
 "sumer": D(head="akkad", armor="robe", main="tan", trim="gold", skin=3, hair="black", beard="curled", hairstyle="long", weapon="mace",
            wcol="bronze", aura="gold"),
 "hittite": D(body="chariot", car="bronze", horse="brown", head="hittite", armor="robe", main="royal", trim="gold", skin=2, hair="black",
              hairstyle="long", beard="none", weapon="spear", aura="lightning"),
 "tibet": D(body="horse", horse="black", mane="black", saddle_col="saffron", head="tibet", armor="lamellar", main="red", trim="saffron", skin=3,
            hair="black", beard="moustache", cape="long", cape_col="saffron", weapon="spear", aura="holy"),
 "han": D(body="barded", horse="brown", barding="red", head="chinesehelm", helm_col="iron", crest="red", pheasant=True, armor="lamellar",
          main="red", trim="black", skin=1, hair="black", weapon="jian", aura="fire"),
 "tang": D(body="horse", horse="tan", mane="black", saddle_col="gold", head="futou", armor="hanfu", main="gold", trim="red", skin=1, hair="black",
           beard="fu", cape="long", cape_col="red", weapon="bow", extras=["quiver"], aura="gold", long_sleeve=True),
 "goguryeo": D(body="barded", horse="brown", barding="iron", barding_trim="gold", chanfron="gold", head="goguryeo", armor="lamellar", main="iron",
               trim="gold", skin=1, hair="black", weapon="spear", aura="none"),
 "chola": D(body="elephant", barding="maroon", barding_trim="gold", head="chada", armor="bare", main="maroon", trim="gold", skin=5,
            hair="black", beard="moustache", necklace="gold", gold_chest=True, weapon="sword", wcol="gold", aura="water"),
 "maratha": D(head="turban", turban_col="saffron", pearls=True, armor="regal", main="saffron", trim="gold", skin=3, hair="black", beard="goatee",
              cape="long", cape_col="saffron", weapon="sword", wcol="steel", off_weapon="kukri", aura="fire", extras=["sashimono"],
              banner_col="saffron", banner_mark="saffron"),
 "sikh": D(body="horse", horse="white", mane="white", saddle_col="royal", head="dastar", turban_col="royal", armor="regal", main="royal",
           trim="gold", skin=3, hair="black", beard="long", beard_col="white", extras=["scar"], weapon="sword", wcol="steel", aura="holy"),
 "gurkha": D(head="topi", armor="coat", main="green", trim="red", skin=3, hair="black", beard="moustache", epaulets=False, weapon="kukri",
             off_weapon="kukri", aura="none", legs="dark", boots="black"),
 "daiviet": D(head="viet", armor="lamellar", main="crimson", trim="gold", skin=2, hair="black", beard="fu", cape="long", cape_col="crimson",
              weapon="longsword", aura="water"),
 "majapahit": D(head="javanese", armor="bare", main="maroon", trim="gold", skin=4, hair="black", beard="moustache", necklace="gold",
                gold_chest=True, weapon="kris", wcol="gold", aura="water"),
 "ethiopia": D(head="lionmane", armor="regal", main="crimson", trim="gold", skin=5, hair="black", beard="short", cape="royal", cape_col="crimson",
               weapon="rifle", shield="round", shield_col="gold", shield_emblem="star", aura="gold"),
 "songhai": D(body="horse", horse="black", mane="black", saddle_col="royal", head="turban", turban_col="royal", armor="robe", main="white",
              trim="royal", skin=6, hair="black", beard="short", cape="long", cape_col="royal", weapon="spear", aura="water"),
 "comanche": D(body="horse", horse=(200, 180, 150), mane="white", saddle_col="red", head="warbonnet", armor="tunic", main="tan", trim="turq",
               skin=3, hair="black", hairstyle="braids", extras=["warpaint"], paint="red", weapon="lance", pennant="red", aura="none",
               belt="turq"),
 "mapuche": D(body="horse", horse="brown", mane="black", saddle_col="royal", head="headband", band_col="silver", armor="tunic", main="royal",
              trim="silver", skin=3, hair="black", hairstyle="long", weapon="spear", aura="nature"),
 "russia": D(head="none", armor="coat", main="green", trim="red", skin=0, hair="white", hairstyle="tuft", sash="royal", weapon="sabre",
             aura="frost", legs="white", boots="black"),
 "wallachia": D(head="kalpak", hat_col="crimson", plume="white", pearls=True, gem="gold", armor="regal", main="crimson", trim="gold", skin=0,
                hair="black", hairstyle="long", beard="big_moustache", cape="long", cape_col="black", weapon="stake", extras=["bat_wings"],
                aura="blood"),
 "swiss": D(head="beret", hat_col="red", plume="white", armor="cuirass", metal="steel", main="red", trim="white", skin=0, hair="gold",
            beard="full", weapon="halberd", aura="none", legs="red", boots="black"),
 # --- myth
 "olympian": D(head="laurel", laurel_gold=True, armor="toga", main="white", trim="gold", skin=0, hair="white", hairstyle="wild", beard="long",
               beard_col="white", cape="long", cape_col="royal", weapon="bolt", eye=(180, 230, 255), aura="lightning"),
 "asgard": D(body="sleipnir", horse="grey", mane="white", saddle_col="navy", head="odin", armor="mail", metal="silver", main="navy", trim="gold",
             skin=0, hair="white", hairstyle="long", beard="long", beard_col="white", extras=["eyepatch", "ravens"], cape="long",
             cape_col="navy", weapon="gungnir", aura="lightning"),
 "duat": D(headtype="jackal", head="nemes", nemes1="gold", nemes2="obsidian", armor="bare", main="gold", trim="obsidian", skin="obsidian",
           necklace="turq", gold_chest=True, gem="turq", weapon="wasstaff", wcol="gold", aura="void"),
 "troy": D(body="chariot", car="bronze", horse="white", barding="crimson", head="corinthian", helm_col="gold", crest="black", armor="cuirass",
           metal="gold", main="crimson", trim="gold", skin=2, hair="black", beard="short", cape="long", cape_col="crimson", weapon="spear",
           aura="none"),
 "achaea": D(head="corinthian", helm_col="gold", crest="white", armor="cuirass", metal="gold", main="royal", trim="gold", skin=0, hair="gold",
             hairstyle="long", cape="long", cape_col="royal", weapon="spear", wcol="gold", shield="hoplon", shield_col="gold", shield_emblem="sun",
             aura="holy", legs="gold", boots="gold"),
 "camelot": D(head="arthur", armor="plate", surcoat="royal", emblem="cross", emblem_col="gold", metal="silver", main="royal", trim="gold", skin=0,
              hair="gold", beard="short", cape="royal", cape_col="crimson", weapon="excalibur", wcol="silver", wglow=(170, 230, 255),
              shield="kite", shield_col="royal", shield_emblem="cross", aura="holy"),
 "monkey": D(body="cloud", headtype="monkey", head="wukong", armor="lamellar", main="gold", trim="red", skin="brown", cape="long", cape_col="red",
             weapon="goldstaff", aura="gold", legs="red", boots="black"),
 "lanka": D(head="bigcrown", armor="regal", main="maroon", trim="gold", skin=5, hair="black", beard="moustache", extras=["multihead"],
            cape="long", cape_col="black", weapon="scimitar", wcol="gold", aura="fire", gold_chest=True),
 "atlantis": D(head="poseidon", armor="bare", main="turq", trim="gold", skin=(130, 200, 190), hair="teal", hairstyle="wild", beard="long",
               beard_col="teal", weapon="trident", wcol="gold", aura="water", legs="turq", boots="turq"),
 "underworld": D(head="hades", armor="robe", main="obsidian", trim="cyan", skin=(170, 170, 190), hair="cyan", hairstyle="flame", beard="short",
                 beard_col="obsidian", cape="tattered", cape_col="obsidian", weapon="bident", wcol="obsidian", eye=(120, 220, 255), aura="void"),
 # --- the far future
 "cyberlegion": D(head="none", armor="power", metal=(70, 76, 90), main="black", trim="red", skin=1, hair="grey", hairstyle="bald",
                  extras=["cyber_eye", "scar"], weapon="armcannon", wcol=(90, 96, 110), wglow=(255, 70, 50), aura="data"),
 "autonomous": D(headtype="robot", head="none", armor="power", metal="silver", main="white", trim="cyan", eye="cyan", extras=["halo"],
                 weapon="plasma", wcol="cyan", wglow=(120, 240, 255), aura="data"),
 "martian": D(head="powerhelm", helm_col="red", visor="gold", armor="power", metal=(150, 60, 40), main="red", trim="gold", skin=0,
              weapon="armcannon", wcol=(120, 50, 40), wglow=(255, 160, 60), cape="short", cape_col="maroon", aura="fire"),
 "solar": D(head="circlet", crown_col="gold", armor="power", metal="gold", main="white", trim="gold", skin=1, hair="gold", hairstyle="long",
            extras=["sun_halo"], cape="energy", cape_col=(255, 180, 60), weapon="plasma", wcol=(255, 230, 120), wglow=(255, 200, 80),
            eye=(255, 230, 120), aura="fire"),
 "nanite": D(head="hood", hood_col=(60, 70, 80), eye="cyan", armor="robe", main=(60, 70, 80), trim="cyan", skin=1, extras=["cubes"],
             weapon="orbstaff", orb="cyan", wcol="steel", aura="data"),
 "genetic": D(head="mutant", armor="bare", main="obsidian", trim="lime", skin=(170, 200, 160), hairstyle="bald", eye=(140, 255, 120),
              extras=["four_arms", "veins"], weapon="greataxe", wcol=(120, 255, 140), aura="nature"),
 "interstellar": D(head="cap", hat_col="navy", armor="longcoat", main="navy", trim="gold", skin=1, hair="white", beard="short", beard_col="white",
                   cape="stars", cape_col=(20, 24, 50), weapon="plasma", wcol=(140, 220, 255), wglow=(120, 200, 255), aura="plasma",
                   legs="black", boots="black"),
 "hive": D(body="alienqueen", main=(40, 34, 50), aura="void"),
 "chrono": D(head="hood", hood_col="navy", eye=(120, 240, 230), armor="robe", main="navy", trim="gold", skin=1, extras=["clock_halo"],
             cape="long", cape_col="navy", weapon="hourglass", wcol="gold", aura="time"),
 "machine": D(body="titan", main=(110, 116, 130), glow="red", aura="none"),
}


def army_id(name):
    """A campaign army's id from its blueprint name ("Blackbeard's Fleet" -> "blackbeards_fleet"). Stage leaders are
    keyed by it, not by stage number, so renumbering the campaign keeps each leader with their army."""
    a = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower().replace("'", "")
    return re.sub(r"[^a-z0-9]+", "_", a).strip("_")


def stage_leader_file(aid):
    return "boss_%s_cmd.png" % aid


# Campaign stages whose featured leader is not their source army's commander get their own strip, keyed by the stage's
# army id (army_id() of its blueprint name): assets/gen/deck/boss_<army id>_cmd.png + _n.png. tools/build_campaign.py
# adds it to the stage as "boss_art". Each is a caricature of the historical figure (or the legend's classic look).
# Rules for 20th-century leaders: plain uniforms and caps, no badges or insignia of any kind (no party emblems, eagles,
# stars, runes, armbands or hammer-and-sickle), no flags; a banner is a plain colour at most.
STAGE_LEADERS = {
 # 24 Cleopatra: black bob under a gold diadem with the rearing cobra, kohl-lined eyes, white linen gown, broad gold
 # collar, a turquoise cloak, the gold ankh
 "ptolemaic_egypt": D(head="uraeus", armor="dress", main="white", trim="gold", skin=2, hair="black", hairstyle="bob",
                      extras=["kohl"], necklace="turq", gold_chest=True, gem="turq", cape="short", cape_col="turq",
                      weapon="ankh", wguard="gold", aura="gold", legs="white", boots="gold"),
 # 25 Mulan: ponytail and red headband, grey lamellar over red, a red cloak, the straight jian
 "northern_wei_army": D(head="headband", band_col="red", plume="red", armor="lamellar", main=(120, 124, 136), trim="red", skin=1,
                        hair="black", hairstyle="ponytail", cape="long", cape_col="red", weapon="jian", wcol="silver",
                        aura="fire", legs=(70, 72, 84), boots="black"),
 # 30 Lancelot: the plumed great helm, white surcoat with his three red bends, the matching shield, a lance
 "round_table_champions": D(head="greathelm", helm_crest="plume", crest="red", helm_col="silver", armor="plate",
                            surcoat="white", emblem="bends", emblem_col="red", metal="silver", main="white", trim="red",
                            skin=0, cape="long", cape_col="red", weapon="lance", pennant="white", shield="heater",
                            shield_col="white", shield_emblem="bends", shield_emblem_col="red", aura="holy"),
 # 33 Charlemagne: the emperor with the flowing white beard, a tall crown, blue robes and ermine, Joyeuse and an orb
 "carolingian_empire": D(head="bigcrown", armor="regal", main="royal", trim="gold", skin=0, hair="white", hairstyle="long",
                         beard="long", beard_col="white", cape="royal", cape_col="crimson", weapon="longsword", wguard="gold",
                         off_weapon="scepter", aura="holy", long_sleeve=True),
 # 35 Ragnar Lothbrok: shaved sides and a braid, a fair beard, leather and fur, the "hairy breeches", axe and round shield
 "viking_kingsguard": D(head="none", armor="fur", main="leather", trim="brown", skin=0, hair=(196, 160, 96), hairstyle="shavedbraid",
                        beard="full", extras=["warpaint"], paint="dark", weapon="axe", shield="round", shield_col=(150, 40, 36),
                        shield_trim="iron", shield_emblem="boss", aura="frost", legs="fur", boots="leather"),
 # 37 William the Conqueror: the Bayeux look, a conical nasal helm and long mail, a kite shield, the baton-mace
 "norman_conquest": D(head="nasal", armor="mail", metal="iron", main=(150, 110, 60), trim="gold", skin=0, hair="brown",
                      weapon="mace", wcol="iron", shield="kite", shield_col="gold", shield_emblem="cross", shield_emblem_col="red",
                      aura="none", legs="iron", boots="leather"),
 # 40 Richard the Lionheart: a gold crown over the mail coif, a red beard, red surcoat with three gold lions, longsword
 "crusader_army": D(head="coifcrown", armor="mail", surcoat="red", emblem="lions3", emblem_col="gold", metal="steel", main="red",
                    trim="gold", skin=0, hair=(184, 84, 40), beard="full", cape="long", cape_col="crimson", weapon="longsword",
                    shield="heater", shield_col="red", shield_emblem="lions3", shield_emblem_col="gold", aura="gold"),
 # 42 Robin Hood: Lincoln green, the peaked cap with a red feather, a neat beard, longbow and quiver
 "sherwood_outlaws": D(head="robincap", hat_col="green", plume="red", armor="tunic", main="green", trim="brown", skin=0,
                       hair="brown", beard="goatee", belt="leather", weapon="bow", extras=["quiver"], aura="nature",
                       legs=(70, 96, 50), boots="leather"),
 # 48 Henry VIII: broad and stout, black feathered cap, ginger beard, jewelled crimson doublet, fur gown, a leg of meat
 "tudor_england": D(head="beret", hat_col="black", plume="white", armor="regal", stout=True, main="crimson", trim="gold", skin=0,
                    hair=(196, 110, 50), beard="full", gold_chest=True, gem="red", cape="fur", cape_col="brown",
                    weapon="drumstick", aura="gold", legs="cream", boots="black", long_sleeve=True),
 # 50 Hernán Cortés: steel morion, steel breastplate over an ochre doublet, a black beard, red sash, sword and buckler
 "spanish_conquistadors": D(head="morion", helm_col="steel", armor="cuirass", metal="steel", main=(196, 150, 60), trim="crimson",
                            skin=1, hair="black", beard="full", sash="crimson", weapon="sword", shield="buckler",
                            shield_col="steel", shield_trim="iron", aura="none", legs=(150, 110, 50), boots="black"),
 # 52 Elizabeth I: red hair, a small crown, the lace ruff, a pearled white gown, sceptre
 "elizabethan_fleet": D(head="crown", armor="dress", main="white", trim="gold", skin=0, hair=(200, 80, 40), hairstyle="bob",
                        extras=["ruff"], necklace="white", gold_chest=True, gem="royal", cape="royal", cape_col="royal",
                        weapon="scepter", aura="gold", legs="white", boots="gold", long_sleeve=True),
 # 57 Blackbeard: tricorne, the huge black beard with lit fuses under the hat, a long dark coat, cutlass and pistol
 "blackbeards_fleet": D(head="tricorne", hat_trim=(70, 64, 76), armor="longcoat", main=(70, 30, 34), trim="black", skin=1,
                        hair="black", hairstyle="long", beard="long", beard_col="black", extras=["fuses"], epaulets=False,
                        strap="leather", belt="leather", weapon="sabre", off_weapon="pistol", aura="none",
                        legs="dark", boots="black"),
 # 59 George Washington: powdered hair in a queue, tricorne, the buff-and-blue coat, gold epaulets, a boat cloak, sword
 "continental_army": D(head="tricorne", armor="coat", main="navy", trim="tan", skin=0, hair="white", hairstyle="ponytail",
                       cape="long", cape_col=(40, 46, 70), belt="tan", weapon="sabre", wcol="silver", aura="none",
                       legs="tan", boots="black"),
 # 63 Horatio Nelson: the bicorne worn athwartships, navy coat with gold, the stars of his orders, white breeches, sword
 "royal_navy": D(head="bicorne", armor="coat", main="navy", trim="gold", skin=0, hair="grey", extras=["medals"], weapon="sabre",
                 wcol="silver", aura="water", legs="white", boots="black"),
 # 68 Abraham Lincoln: the stovepipe hat, a chin-curtain beard, black frock coat and bow tie, the rail-splitter's axe
 "union_high_command": D(head="stovepipe", armor="longcoat", main="black", trim=(70, 64, 76), skin=1, hair="black",
                         beard="chincurtain", extras=["bowtie"], epaulets=False, belt="black", weapon="axe", aura="none",
                         legs="black", boots="black"),
 # 70 The Red Baron: leather flying helmet and goggles, a white scarf streaming behind, a red flying coat, pistol
 "imperial_flying_corps": D(head="aviator", armor="longcoat", main=(176, 36, 36), trim=(120, 24, 24), skin=0, hair="brown",
                            extras=["scarf", "neckscarf"], epaulets=False, belt="leather", weapon="pistol", aura="none",
                            legs=(80, 62, 46), boots="black"),
 # 72 Adolf Hitler: field-grey tunic, peaked cap with a red band and gold cord, red collar tabs with gold, a brown
 # cross-strap, the toothbrush moustache and forelock, a plain red swallow-tail banner. No insignia of any kind: no party
 # eagle, no armband, no runes or skulls, nothing on the banner.
 "german_wehrmacht": D(head="cap", hat_col=(112, 118, 104), cap_band=(178, 34, 34), armor="uniform", main=(112, 118, 104),
                       trim=(92, 98, 86), skin=0, hair=(48, 38, 32), hairstyle="forelock", beard="toothbrush",
                       beard_col=(40, 30, 26), epaulets=False, collar_tabs=(178, 34, 34), strap=(112, 72, 40),
                       belt=(112, 72, 40), weapon="pennant", flag_col=(186, 30, 30), whandle=(70, 60, 50), wguard="gold",
                       aura="none", legs=(70, 72, 66), boots="black", long_sleeve=True),
 # 75 Winston Churchill: bald under a black homburg, cigar, spotted bow tie, a stout dark suit, the V sign
 "british_wartime_command": D(head="homburg", armor="coat", stout=True, main=(44, 46, 60), trim=(60, 62, 78), skin=0,
                              hairstyle="bald", extras=["cigar", "bowtie"], tie_col="royal", epaulets=False, belt=(44, 46, 60),
                              weapon="vsign", aura="none", legs=(44, 46, 60), boots="black", long_sleeve=True),
 # 77 Joseph Stalin: hair brushed back, the heavy moustache, a pipe, a plain khaki tunic (no badges, no stars)
 "soviet_red_army": D(head="none", armor="uniform", main=(160, 150, 112), trim=(130, 122, 90), skin=0, hair=(50, 42, 38),
                      hairstyle="swept", beard="big_moustache", extras=["pipe"], epaulets=False, belt=(160, 150, 112),
                      weapon="none", aura="none", legs=(80, 70, 60), boots="black", long_sleeve=True),
 # 79 Dwight D. Eisenhower: a big grin, receding fair hair, plain olive side cap and short jacket, a rolled map
 "allied_supreme_headquarters": D(head="garrison", hat_col=(104, 100, 66), armor="uniform", main=(104, 100, 66), trim=(84, 80, 52),
                                  skin=0, hair=(200, 180, 140), hairstyle="receding", extras=["grin"], epaulets=False,
                                  belt=(104, 100, 66), weapon="map", aura="none", legs=(150, 130, 100), boots="leather",
                                  long_sleeve=True),
 # 80 Mao Zedong: a high receding hairline, the chin mole, a plain grey buttoned suit, a calligraphy brush
 "chinese_revolutionary_army": D(head="none", armor="uniform", main=(120, 126, 114), trim=(100, 106, 96), skin=1, hair="black",
                                 hairstyle="receding", extras=["mole"], epaulets=False, belt=(120, 126, 114), weapon="brush",
                                 aura="none", legs=(120, 126, 114), boots="black", long_sleeve=True),
 # 83 Kim Il-sung: grey fedora, a long dark overcoat, field glasses
 "korean_peoples_army": D(head="fedora", hat_col=(110, 112, 120), armor="longcoat", main=(46, 50, 62), trim=(36, 40, 50), skin=1,
                          hair="black", epaulets=False, belt=(46, 50, 62), weapon="binoculars", aura="none",
                          legs=(46, 50, 62), boots="black", long_sleeve=True),
 # 85 Fidel Castro: olive patrol cap, the bushy black beard, cigar, plain olive fatigues, a rifle
 "cuban_revolutionary_army": D(head="patrolcap", hat_col=(92, 100, 60), armor="uniform", main=(92, 100, 60), trim=(76, 84, 50),
                               skin=1, hair="black", beard="full", beard_col="black", extras=["cigar"], epaulets=False,
                               belt="leather", weapon="rifle", aura="none", legs=(92, 100, 60), boots="black", long_sleeve=True),
 # 88 Ho Chi Minh: a plain sun helmet, the wispy white goatee, a simple khaki tunic, a bamboo walking stick
 "north_vietnamese_command": D(head="pith", hat_col=(150, 150, 100), armor="tunic", main=(176, 160, 110), trim=(150, 136, 92),
                               skin=2, hair="white", beard="wispy", beard_col="white", belt=(150, 136, 92), weapon="staff",
                               whandle="tan", aura="none", legs=(176, 160, 110), boots="brown", long_sleeve=True),
 # 90 Saddam Hussein: a black beret (no badge), the thick black moustache, plain olive uniform, the rifle fired skyward
 "iraqi_high_command": D(head="milberet", hat_col="black", armor="uniform", main=(96, 98, 70), trim=(80, 82, 58), skin=2,
                         hair="black", beard="big_moustache", epaulets=False, belt="black", weapon="rifle", rifle_up=True,
                         aura="none", legs=(96, 98, 70), boots="black", long_sleeve=True),
 # --- the Age of Myth (stages 32-41; their armies' art ids 101-110)
 # 34 The Thorn Queen: pale green skin, an antler crown, long briar-green hair, a leaf gown, a ragged moss cloak,
 # a thorned staff, wild-wood light
 "the_fae_court": D(head="antlercrown", armor="dress", main=(64, 120, 70), trim=(200, 170, 80), skin=(196, 226, 190),
                    hair=(40, 84, 52), hairstyle="long", eye=(180, 255, 160), necklace="jade", cape="tattered",
                    cape_col=(44, 86, 50), weapon="staff", whandle=(90, 60, 40), aura="nature", legs=(64, 120, 70),
                    boots=(70, 50, 36)),
 # 36 Archmage Morvane: a deep blue hood, the long white beard, star-blue robes trimmed gold, an orb staff alight
 "wizard_conclave": D(head="hood", hood_col=(40, 52, 130), armor="robe", main=(40, 52, 130), trim="gold", skin=0, hair="white",
                      beard="long", beard_col="white", eye=(170, 220, 255), cape="stars", cape_col=(30, 34, 80), weapon="orbstaff",
                      orb="cyan", wcol="silver", aura="lightning", long_sleeve=True),
 # 38 Hrungnir, the Jotun King: frost-grey skin, a heavy iron crown, a great white beard, furs, a stone-headed club
 "giants_of_the_peaks": D(head="bigcrown", crown_col="iron", armor="fur", stout=True, main="fur", trim="iron", skin=(170, 188, 206),
                          hair="white", hairstyle="wild", beard="long", beard_col="white", eye=(170, 230, 255), cape="fur",
                          cape_col=(200, 200, 210), weapon="club", wcol="grey", aura="frost", legs="fur", boots="fur"),
 # 40 Ashfang the Elder Dragon: a great red-black drake, burning
 "dragon_brood": D(body="trex", main=(150, 38, 30), aura="fire"),
 # 41 The Sorcerer King Malakar: a black crown, grey-violet skin, violet eyes, obsidian robes and a tattered black cloak,
 # a sceptre, a void aura
 "the_sorcerer_king": D(head="crown", crown_col="obsidian", gem="purple", armor="regal", main="obsidian", trim="purple",
                        skin=(176, 166, 190), hair="black", hairstyle="long", eye=(220, 120, 255), cape="tattered", cape_col="black",
                        weapon="scepter", wcol="obsidian", aura="void", long_sleeve=True),
 # --- the far future
 # 92 the Void Marine Chapter's Chaplain (its commander; not a featured boss): a black power-armoured helm with a red
 # visor, black power armour trimmed gold, a crimson half-cloak, a mace
 "void_marine_chapter": D(head="powerhelm", helm_col="black", visor="red", armor="power", metal=(48, 44, 56), main="black",
                          trim="gold", skin=0, weapon="mace", wcol="gold", cape="short", cape_col="crimson", aura="holy"),
}
# stage leaders that are an army's commander rather than a featured boss (campaign.json skins: "leader_art")
COMMANDERS = {"void_marine_chapter": "Chaplain"}


def main(sheet=None):
    import json
    F = json.load(open(os.path.join(G.ROOT, "data", "deck", "factions.json")))
    missing = [k for k in F if k not in LEADERS]
    assert not missing, "leaders without a spec: %s" % missing
    os.makedirs(os.path.join(G.OUT, OUTDIR), exist_ok=True)
    strips = {}
    for fid in F:
        st = strip(fid, LEADERS[fid])
        G.save(st, OUTDIR, f"{fid}_cmd.png")
        G.save(G.normal_map(st), OUTDIR, f"{fid}_cmd_n.png")
        strips[fid] = st
    import campaign_stages as CS
    # every army with a featured boss (the campaign's timeline and the cut armies; tools/campaign_stages.py), and the
    # commanders with their own strip
    armies = {army_id(r["army"]) for r in CS.rows() if r["boss"]} | set(COMMANDERS)
    stray = [a for a in STAGE_LEADERS if a not in armies]
    assert not stray, "stage leaders for no boss stage's army: %s" % stray
    for aid, S in STAGE_LEADERS.items():
        st = strip(aid, S)
        G.save(st, OUTDIR, stage_leader_file(aid))
        G.save(G.normal_map(st), OUTDIR, stage_leader_file(aid).replace(".png", "_n.png"))
    print("leaders:", len(strips), "+ stage leaders:", len(STAGE_LEADERS))
    if sheet:
        contact(strips, F, sheet)
    return strips


def contact(strips, F, path, frames=(0, 5)):
    cols = 10
    cell = 60
    rows = (len(strips) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell * len(frames), rows * (cell + 8)), (58, 74, 56, 255))
    for k, (fid, st) in enumerate(strips.items()):
        W = st.size[1]
        for j, fr in enumerate(frames):
            im = st.crop((fr * W, 0, (fr + 1) * W, W))
            x = (k % cols) * cell * len(frames) + j * cell + (cell - W) // 2
            y = (k // cols) * (cell + 8) + (cell - W)
            sheet.paste(im, (x, y), im)
    sheet = sheet.resize((sheet.size[0] * 2, sheet.size[1] * 2), Image.NEAREST)
    sheet.save(path)


if __name__ == "__main__":
    out = None
    if "--sheet" in sys.argv:
        out = sys.argv[sys.argv.index("--sheet") + 1]
    main(out)
