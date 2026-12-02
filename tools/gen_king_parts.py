#!/usr/bin/env python3
"""Paper-doll parts for the King creator.

Usage: python3 tools/gen_king_parts.py   (writes assets/gen/king/*.png and assets/gen/king/parts.json)

Every part is a 240x24 strip: 10 frames of 24 px in the general's pose layout (idle x2, walk x2, attack x2, hurt, die,
block, dodge), facing right. Parts are drawn in greyscale (white = full colour) so the game tints them at runtime
(scripts/action/king_look.gd): skin, hair, primary, secondary or metal. Sub-layers marked "none" keep their own colours.
"""
import json
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "gen", "king")
F = 24
HI, MID, LO, DK = 255, 205, 160, 120


def g(v, a=255):
    return (v, v, v, a)


def poses():
    # bob, lean, legs (a/b/stand), hand target, dead, dodge
    out = []
    for f in range(10):
        p = {"bob": 1 if f in (1, 3) else 0, "lean": 1 if f == 5 else (-1 if f == 6 else 0), "legs": "stand", "hand": "rest", "f": f}
        if f == 2:
            p["legs"] = "a"
        if f == 3:
            p["legs"] = "b"
        if f == 4:
            p["hand"] = "up"
        if f == 5:
            p["hand"] = "fwd"
        if f == 8:
            p["hand"] = "guard"
        out.append(p)
    return out


def geo(p, build=1):
    b, l = p["bob"], p["lean"]
    hx, hy = 10 + l, 4 + b
    tw = {0: 4, 1: 5, 2: 6}[build]
    tx0 = 9 + l - (1 if build == 2 else 0)
    hands = {"rest": (15 + l, hy + 11), "up": (12 + l, hy + 1), "fwd": (19 + l, hy + 8), "guard": (16 + l, hy + 8)}
    return {"hx": hx, "hy": hy, "tx0": tx0, "tx1": tx0 + tw, "ty0": hy + 6, "ty1": hy + 12, "hand": hands[p["hand"]],
            "shoulder": (tx0 + tw - 1, hy + 7), "back": (tx0, hy + 7)}


def rect(d, x0, y0, x1, y1, c):
    d.rectangle((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)), fill=c)


def line(d, a, b, c, w=1):
    d.line((a[0], a[1], b[0], b[1]), fill=c, width=w)


# ------------------------------------------------------------------ part painters: (draw, pose, geo) -> None
def body(build):
    def paint(d, p, G):
        hx, hy = G["hx"], G["hy"]
        rect(d, hx, hy, hx + 4, hy + 4, g(MID))           # head
        rect(d, hx, hy, hx + 4, hy, g(HI))
        rect(d, hx + 4, hy + 1, hx + 4, hy + 3, g(LO))     # face edge
        rect(d, G["tx0"], G["ty0"], G["tx1"], G["ty1"], g(MID))  # torso (under the armour)
        # legs
        y0 = G["ty1"] + 1
        legs = {"stand": [(G["tx0"] + 1, 0), (G["tx1"] - 1, 0)], "a": [(G["tx0"], -1), (G["tx1"], 0)], "b": [(G["tx0"] + 2, 0), (G["tx1"] - 2, -1)]}[p["legs"]]
        for lx, dy in legs:
            rect(d, lx, y0, lx, 21 + dy, g(LO))
            rect(d, lx, 22 + dy, lx + 1, 22 + dy, g(DK))   # boots
        # front arm to the hand
        line(d, G["shoulder"], G["hand"], g(MID), 2)
        rect(d, G["hand"][0], G["hand"][1], G["hand"][0] + 1, G["hand"][1] + 1, g(HI))
        line(d, G["back"], (G["back"][0] - 1, G["ty1"] - 1), g(LO), 2)
    return paint


def armour(kind, layer):
    def paint(d, p, G):
        x0, x1, y0, y1 = G["tx0"], G["tx1"], G["ty0"], G["ty1"]
        if layer == "base":
            if kind == "robe":
                rect(d, x0 - 1, y0, x1, 21, g(MID))
                rect(d, x0 - 1, 19, x1, 21, g(LO))
                rect(d, x1, y0 + 1, x1, 21, g(HI))
            else:
                rect(d, x0, y0, x1, y1, g(MID))
                rect(d, x1, y0, x1, y1, g(HI))
                rect(d, x0, y1 - 1, x1, y1, g(LO))
                if kind in ("mail", "plate"):
                    rect(d, x0, y1 + 1, x1, y1 + 3, g(LO))  # skirt
            line(d, G["shoulder"], ((G["shoulder"][0] + G["hand"][0]) // 2, (G["shoulder"][1] + G["hand"][1]) // 2), g(MID), 2)
        else:  # trim, tinted with metal
            if kind == "robe":
                rect(d, x0 - 1, y0 + 5, x1, y0 + 5, g(HI))
            elif kind == "leather":
                rect(d, x0, y1 - 1, x1, y1 - 1, g(MID))
                d.point((x0 + 2, y0 + 2), g(HI))
            elif kind == "mail":
                for yy in range(y0, y1 + 1, 2):
                    for xx in range(x0 + (yy % 2), x1 + 1, 2):
                        d.point((xx, yy), g(HI))
                rect(d, x0, y1 - 1, x1, y1 - 1, g(MID))
            elif kind == "plate":
                rect(d, x0, y0, x1, y0 + 2, g(HI))
                rect(d, x1 - 1, y0 - 1, x1 + 1, y0 + 1, g(HI))  # pauldron
                rect(d, x0, y1 - 1, x1, y1 - 1, g(MID))
    return paint


def cape(kind):
    def paint(d, p, G):
        if kind == "none":
            return
        x, y = G["tx0"], G["ty0"]
        length = {"short": 6, "royal": 13, "fur": 11}[kind]
        sway = 1 if p["legs"] == "a" else (-1 if p["legs"] == "b" else 0)
        d.polygon([(x + 1, y), (x - 3 + sway, y + length), (x + 2, y + length - 1), (x + 3, y)], fill=g(MID))
        line(d, (x + 1, y), (x - 3 + sway, y + length), g(LO))
        if kind == "fur":
            rect(d, x - 1, y - 1, x + 4, y + 1, g(HI))
    return paint


def cape_trim(kind):
    def paint(d, p, G):
        if kind == "royal":
            x, y = G["tx0"], G["ty0"]
            rect(d, x - 1, y - 1, x + 3, y, (236, 226, 210, 255))  # ermine collar
            d.point((x, y - 1), (30, 30, 30, 255))
    return paint


def face(kind):
    def paint(d, p, G):
        hx, hy = G["hx"], G["hy"]
        d.point((hx + 3, hy + 2), (25, 20, 28, 255))  # eye
        if kind == "scarred":
            line(d, (hx + 2, hy + 1), (hx + 4, hy + 3), (150, 60, 60, 255))
        elif kind == "stern":
            rect(d, hx + 2, hy + 1, hx + 4, hy + 1, (40, 30, 30, 255))
        elif kind == "painted":
            rect(d, hx + 1, hy + 3, hx + 4, hy + 3, (60, 110, 200, 255))
    return paint


def hair(kind):
    def paint(d, p, G):
        hx, hy = G["hx"], G["hy"]
        if kind == "bald":
            return
        rect(d, hx - 1, hy - 1, hx + 3, hy, g(MID))
        rect(d, hx - 1, hy, hx, hy + 2, g(MID))
        if kind == "long":
            rect(d, hx - 1, hy, hx, hy + 6, g(MID)); rect(d, hx - 1, hy + 5, hx - 1, hy + 7, g(LO))
        elif kind == "ponytail":
            rect(d, hx - 3, hy + 1, hx - 1, hy + 2, g(LO)); d.point((hx - 3, hy + 3), g(LO))
        elif kind == "braids":
            for yy in range(hy + 2, hy + 8, 2):
                d.point((hx - 1, yy), g(HI)); d.point((hx - 1, yy + 1), g(LO))
        elif kind == "wild":
            for xx in range(hx - 2, hx + 4, 2):
                d.point((xx, hy - 2), g(MID))
            d.point((hx - 2, hy + 1), g(MID))
        elif kind == "topknot":
            rect(d, hx + 1, hy - 3, hx + 2, hy - 2, g(HI))
        elif kind == "mohawk":
            rect(d, hx, hy - 3, hx + 2, hy - 1, g(HI))
        rect(d, hx, hy - 1, hx + 2, hy - 1, g(HI))
    return paint


def beard(kind):
    def paint(d, p, G):
        hx, hy = G["hx"], G["hy"]
        if kind == "none":
            return
        if kind == "stubble":
            for xx in (hx + 2, hx + 4):
                d.point((xx, hy + 4), g(LO))
        elif kind == "short":
            rect(d, hx + 2, hy + 3, hx + 4, hy + 5, g(MID))
        elif kind == "long":
            rect(d, hx + 2, hy + 3, hx + 4, hy + 7, g(MID)); rect(d, hx + 3, hy + 8, hx + 3, hy + 8, g(LO))
        elif kind == "braided":
            rect(d, hx + 2, hy + 3, hx + 4, hy + 5, g(MID)); rect(d, hx + 3, hy + 6, hx + 3, hy + 9, g(HI))
        elif kind == "moustache":
            rect(d, hx + 2, hy + 3, hx + 5, hy + 3, g(MID))
    return paint


def head(kind, layer):
    def paint(d, p, G):
        hx, hy = G["hx"], G["hy"]
        if kind == "none":
            return
        if layer == "base":
            if kind == "crown":
                rect(d, hx - 1, hy - 2, hx + 4, hy - 1, g(MID))
                for xx in (hx - 1, hx + 1, hx + 3):
                    d.point((xx, hy - 3), g(HI))
                d.point((hx + 1, hy - 2), (210, 40, 60, 255))
            elif kind == "circlet":
                rect(d, hx - 1, hy, hx + 4, hy, g(HI))
                d.point((hx + 3, hy), (80, 160, 230, 255))
            elif kind in ("plume", "horned"):
                rect(d, hx - 1, hy - 2, hx + 4, hy + 1, g(MID))
                rect(d, hx - 1, hy - 2, hx + 4, hy - 2, g(HI))
                rect(d, hx + 2, hy + 1, hx + 4, hy + 1, g(DK))  # visor slit
            elif kind == "hood":
                rect(d, hx - 2, hy - 2, hx + 3, hy + 1, g(MID))
                rect(d, hx - 2, hy - 1, hx - 2, hy + 6, g(LO))
            elif kind == "laurel":
                for xx in range(hx - 1, hx + 4):
                    d.point((xx, hy - 1), (90, 160, 70, 255))
                d.point((hx - 1, hy), (90, 160, 70, 255))
        else:  # detail, tinted primary
            if kind == "plume":
                rect(d, hx, hy - 5, hx + 1, hy - 3, g(MID)); d.point((hx - 1, hy - 4), g(HI))
            elif kind == "horned":
                d.point((hx - 2, hy - 3), (230, 220, 190, 255)); d.point((hx - 2, hy - 4), (230, 220, 190, 255))
                d.point((hx + 5, hy - 3), (230, 220, 190, 255)); d.point((hx + 5, hy - 4), (230, 220, 190, 255))
    return paint


def weapon(kind, layer):
    def paint(d, p, G):
        hx, hy = G["hand"]
        up = p["hand"] == "up"
        fwd = p["hand"] == "fwd"
        if kind == "bow":
            if layer == "wood":
                d.arc((hx - 1, hy - 6, hx + 4, hy + 6), -80, 80, fill=(130, 90, 50, 255))
                line(d, (hx + 1, hy - 5), (hx + 1, hy + 5), (220, 220, 220, 255))
            return
        if kind == "staff":
            if layer == "wood":
                line(d, (hx, hy + 5), (hx + (2 if fwd else 0), hy - 9), (120, 85, 50, 255))
            else:
                rect(d, hx - 1 + (2 if fwd else 0), hy - 11, hx + 1 + (2 if fwd else 0), hy - 9, g(HI))
            return
        if up:
            tip = (hx - 4, hy - 7)
        elif fwd:
            tip = (hx + 6, hy - 1)
        else:
            tip = (hx + 2, hy - 7)
        if kind == "spear":
            if layer == "wood":
                line(d, (hx - (tip[0] - hx) // 3, hy - (tip[1] - hy) // 3), tip, (130, 95, 55, 255))
            else:
                d.point(tip, g(HI)); d.point((tip[0] + (1 if fwd else 0), tip[1] - (0 if fwd else 1)), g(HI))
            return
        if layer == "wood":
            rect(d, hx, hy, hx + 1, hy + 1, (110, 75, 45, 255))  # grip
            return
        if kind == "sword":
            line(d, (hx, hy), tip, g(HI))
            line(d, (hx - 1, hy + (0 if fwd else 1)), (hx + 1, hy - (0 if fwd else 1)), g(LO))
        elif kind == "axe":
            line(d, (hx, hy), tip, (130, 95, 55, 255))
            rect(d, tip[0] - 1, tip[1], tip[0] + 1, tip[1] + 2, g(HI))
        elif kind == "mace":
            line(d, (hx, hy), tip, (130, 95, 55, 255))
            rect(d, tip[0] - 1, tip[1] - 1, tip[0] + 1, tip[1] + 1, g(MID))
            d.point((tip[0], tip[1] - 2), g(HI))
    return paint


def shield(kind, layer):
    def paint(d, p, G):
        if kind == "none":
            return
        guard = p["hand"] == "guard"
        cx = (G["tx1"] + 3) if guard else (G["tx0"] - 1)
        cy = G["ty0"] + 3
        w, h = {"round": (5, 5), "kite": (5, 7), "tower": (5, 9)}[kind]
        x0, y0 = cx - w // 2, cy - h // 2
        if layer == "base":
            if kind == "round":
                d.ellipse((x0, y0, x0 + w - 1, y0 + h - 1), fill=g(MID))
            elif kind == "kite":
                d.polygon([(x0, y0), (x0 + w - 1, y0), (x0 + w - 1, y0 + h - 3), (x0 + w // 2, y0 + h - 1), (x0, y0 + h - 3)], fill=g(MID))
            else:
                rect(d, x0, y0, x0 + w - 1, y0 + h - 1, g(MID))
            d.point((x0 + w // 2, y0 + h // 2), g(HI))
        else:  # rim, tinted metal
            if kind == "round":
                d.ellipse((x0, y0, x0 + w - 1, y0 + h - 1), outline=g(HI))
            else:
                rect(d, x0, y0, x0 + w - 1, y0, g(HI))
    return paint


def strip(painter, build=1):
    st = Image.new("RGBA", (F * 10, F), (0, 0, 0, 0))
    for p in poses():
        f = p["f"]
        src = p if f not in (7, 9) else dict(p, hand="rest", legs="stand", bob=0, lean=0)
        img = Image.new("RGBA", (F, F), (0, 0, 0, 0))
        painter(ImageDraw.Draw(img), src, geo(src, build))
        if f == 7:  # dead: lying on the ground
            img = img.rotate(90, expand=False).transform((F, F), Image.AFFINE, (1, 0, 0, 0, 1, -6))
        elif f == 9:  # dodge: a smeared lean
            img = img.transform(img.size, Image.AFFINE, (1, 0.3, -4, 0, 1, 0))
        st.paste(img, (f * F, 0), img)
    return st


def main():
    os.makedirs(OUT, exist_ok=True)
    man = {"frames": 10, "size": F, "parts": {}}

    def add(cat, opt, layers):
        man["parts"].setdefault(cat, {})[opt] = layers

    def save(name, painter, build=1):
        strip(painter, build).save(os.path.join(OUT, name + ".png"))
        return name

    for i, b in enumerate(["slim", "normal", "broad"]):
        add("build", b, [{"file": save("body_" + b, body(i), i), "tint": "skin", "z": 20}])
    for c in ["none", "short", "royal", "fur"]:
        add("cape", c, [{"file": save("cape_" + c, cape(c)), "tint": "secondary", "z": 10},
                        {"file": save("cape_%s_trim" % c, cape_trim(c)), "tint": "none", "z": 31}])
    for a in ["robe", "leather", "mail", "plate"]:
        add("armour", a, [{"file": save("armour_%s" % a, armour(a, "base")), "tint": "primary", "z": 30},
                          {"file": save("armour_%s_trim" % a, armour(a, "trim")), "tint": "metal", "z": 32}])
    for fc in ["plain", "scarred", "stern", "painted"]:
        add("face", fc, [{"file": save("face_" + fc, face(fc)), "tint": "none", "z": 40}])
    for h in ["bald", "short", "long", "ponytail", "braids", "wild", "topknot", "mohawk"]:
        add("hair", h, [{"file": save("hair_" + h, hair(h)), "tint": "hair", "z": 44}])
    for bd in ["none", "stubble", "short", "long", "braided", "moustache"]:
        add("beard", bd, [{"file": save("beard_" + bd, beard(bd)), "tint": "hair", "z": 42}])
    for hd in ["crown", "circlet", "plume", "horned", "hood", "laurel", "none"]:
        tint = "secondary" if hd == "hood" else ("none" if hd == "laurel" else "metal")
        add("head", hd, [{"file": save("head_" + hd, head(hd, "base")), "tint": tint, "z": 50},
                         {"file": save("head_%s_detail" % hd, head(hd, "detail")), "tint": "primary" if hd == "plume" else "none", "z": 51}])
    for w in ["sword", "axe", "spear", "mace", "bow", "staff"]:
        add("weapon", w, [{"file": save("weapon_%s_wood" % w, weapon(w, "wood")), "tint": "none", "z": 60},
                          {"file": save("weapon_" + w, weapon(w, "metal")), "tint": "metal", "z": 61}])
    for s in ["none", "round", "kite", "tower"]:
        add("shield", s, [{"file": save("shield_" + s, shield(s, "base")), "tint": "secondary", "z": 34},
                          {"file": save("shield_%s_rim" % s, shield(s, "rim")), "tint": "metal", "z": 35}])
    json.dump(man, open(os.path.join(OUT, "parts.json"), "w"), indent=1)
    print("king parts:", sum(len(v) for v in man["parts"].values()), "options")


if __name__ == "__main__":
    main()
