#!/usr/bin/env python3
"""Placeholder sprites for the deckbuilder's 100 armies: one 8-frame strip per signature unit and a commander per
army (assets/gen/deck/). Bodies: soldiers, riders, chariots, siege, wagons, cavemen, prehistoric beasts and dinosaurs,
myth creatures, robots, drones, tanks, aliens and titans. All original, all drop-in replaceable.
Usage: python3 tools/gen_deck_art.py
"""
import json, os, random, math
from PIL import Image, ImageDraw
import gen_art as G
import gen_army_art as GA

ROOT = G.ROOT
F = json.load(open(os.path.join(ROOT, "data", "deck", "factions.json")))
RUN = json.load(open(os.path.join(ROOT, "data", "deck", "run.json")))
REC = json.load(open(os.path.join(ROOT, "data", "deck", "recruits.json")))
OUTDIR = "deck"
SIZES = {"soldier": 16, "mounted": 16, "caveman": 16, "robot": 16, "flyer": 16, "jackal": 16, "raptor": 16, "cat": 16, "bug": 16,
         "drone": 16, "alien": 16, "elephant": 32, "mammoth": 32, "chariot": 24, "siege": 24, "cannon": 24, "wagon": 24, "trex": 32,
         "sauropod": 32, "stego": 24, "trike": 24, "ankylo": 24, "rhino": 24, "bear": 24, "giant": 24, "hound": 24, "tank": 24, "titan": 32,
         "golem": 24, "mech": 24, "armour": 20, "dragon": 24}


def E(d, box, c):
    d.ellipse(box, fill=G.rgba(c))


def R(d, x0, y0, x1, y1, c):
    G.rect(d, int(x0), int(y0), int(x1), int(y1), c)


def finish(img, f):
    img = G.outline(img)
    if f == 6:
        img = G.tint(img, (255, 255, 255), 0.45)
    if f == 7:
        img = G.tint(img.rotate(90 if img.size[0] <= 16 else 0).transpose(Image.FLIP_TOP_BOTTOM) if img.size[0] > 16 else img.rotate(90), (60, 60, 70), 0.4)
    return G.rim_shade(img)


def legs(d, xs, y0, y1, c, f, s=1):
    for i, x in enumerate(xs):
        off = (1 if (i % 2 == 0) == (f == 2) else 0) if f in (2, 3) else 0
        R(d, x, y0, x + s, y1 - off, c)


def beast(kind, col, dark, light, f, size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = size / 24.0
    bob = 1 if f in (1, 3) else 0
    lg = 2 if f == 5 else 0
    def S(v):
        return v * k
    if kind in ("trex",):
        E(d, (S(4) + lg, S(8) + bob, S(18) + lg, S(18) + bob), col)
        E(d, (S(13) + lg, S(2) + bob, S(23) + lg, S(10) + bob), col)
        R(d, S(16) + lg, S(8) + bob, S(23) + lg, S(9) + bob, light)
        R(d, S(0), S(11) + bob, S(5), S(13) + bob, col)
        legs(d, [S(8), S(13)], S(17) + bob, S(23), dark, f, int(S(2)))
        G.px(d, int(S(20)) + lg, int(S(4)) + bob, (250, 220, 60))
    elif kind == "raptor":
        E(d, (S(5) + lg, S(10) + bob, S(15) + lg, S(16) + bob), col)
        E(d, (S(13) + lg, S(6) + bob, S(20) + lg, S(11) + bob), col)
        R(d, S(0), S(11) + bob, S(6), S(12) + bob, col)
        legs(d, [S(8), S(12)], S(15) + bob, S(22), dark, f, int(S(1.5)))
        R(d, S(6), S(9) + bob, S(12), S(10) + bob, light)
    elif kind == "sauropod":
        E(d, (S(3), S(11) + bob, S(18), S(19) + bob), col)
        R(d, S(15), S(3) + bob, S(17), S(13) + bob, col)
        E(d, (S(15), S(1) + bob, S(21), S(5) + bob), col)
        R(d, S(0), S(14) + bob, S(4), S(15) + bob, col)
        legs(d, [S(5), S(9), S(12), S(15)], S(18) + bob, S(23), dark, f, int(S(2)))
    elif kind == "stego":
        E(d, (S(3), S(10) + bob, S(19), S(18) + bob), col)
        for x in range(5, 18, 3):
            d.polygon([(S(x), S(11) + bob), (S(x + 1.5), S(6) + bob), (S(x + 3), S(11) + bob)], fill=G.rgba(light))
        E(d, (S(17) + lg, S(12) + bob, S(22) + lg, S(16) + bob), col)
        legs(d, [S(6), S(10), S(13), S(16)], S(17) + bob, S(22), dark, f, int(S(2)))
    elif kind == "trike":
        E(d, (S(3), S(10) + bob, S(17), S(19) + bob), col)
        E(d, (S(14) + lg, S(7) + bob, S(22) + lg, S(15) + bob), light)
        R(d, S(19) + lg, S(8) + bob, S(23) + lg, S(9) + bob, (240, 235, 220))
        R(d, S(19) + lg, S(11) + bob, S(23) + lg, S(12) + bob, (240, 235, 220))
        legs(d, [S(5), S(9), S(12), S(15)], S(18) + bob, S(23), dark, f, int(S(2)))
    elif kind == "ankylo":
        E(d, (S(3), S(10) + bob, S(19), S(18) + bob), col)
        for x in range(5, 18, 3):
            G.px(d, int(S(x)), int(S(10)) + bob, light)
        E(d, (S(17), S(12) + bob, S(21), S(15) + bob), col)
        E(d, (S(0), S(12) + bob, S(4), S(16) + bob), dark)
        legs(d, [S(6), S(10), S(13), S(16)], S(17) + bob, S(22), dark, f, int(S(2)))
    elif kind in ("mammoth",):
        E(d, (S(3), S(6) + bob, S(19), S(19) + bob), col)
        E(d, (S(14) + lg, S(5) + bob, S(22) + lg, S(14) + bob), col)
        R(d, S(20) + lg, S(11) + bob, S(22) + lg, S(21) + bob, dark)
        d.arc((S(15) + lg, S(10) + bob, S(23) + lg, S(18) + bob), 0, 120, fill=G.rgba((240, 235, 220)), width=max(1, int(S(1))))
        legs(d, [S(5), S(9), S(13), S(16)], S(18) + bob, S(23), dark, f, int(S(2)))
    elif kind in ("rhino", "bear", "cat", "hound", "jackal"):
        tall = kind in ("bear",)
        E(d, (S(3), S(9 if tall else 11) + bob, S(18), S(18) + bob), col)
        E(d, (S(14) + lg, S(7) + bob, S(21) + lg, S(14) + bob), col)
        if kind == "rhino":
            d.polygon([(S(20) + lg, S(9) + bob), (S(23) + lg, S(5) + bob), (S(21) + lg, S(11) + bob)], fill=G.rgba((240, 235, 220)))
        if kind == "cat":
            R(d, S(19) + lg, S(12) + bob, S(19) + lg, S(15) + bob, (250, 250, 240))
            R(d, S(0), S(12) + bob, S(4), S(13) + bob, col)
        if kind in ("hound", "jackal"):
            R(d, S(15) + lg, S(4) + bob, S(16) + lg, S(8) + bob, col)
            R(d, S(18) + lg, S(4) + bob, S(19) + lg, S(8) + bob, col)
            if kind == "hound":
                E(d, (S(10), S(5) + bob, S(15), S(10) + bob), col)  # a second head (cerberus-ish)
        G.px(d, int(S(18)) + lg, int(S(9)) + bob, (250, 220, 60))
        legs(d, [S(5), S(8), S(13), S(16)], S(17) + bob, S(23), dark, f, max(1, int(S(1.5))))
    elif kind == "bug":
        for i in range(3):
            E(d, (S(4 + i * 5), S(12) + bob, S(10 + i * 5), S(17) + bob), col if i % 2 else dark)
        for x in range(5, 19, 3):
            R(d, S(x), S(16) + bob, S(x), S(21), dark)
        R(d, S(18), S(10) + bob, S(21), S(11) + bob, light)
    elif kind == "alien":
        E(d, (S(5), S(10) + bob, S(17), S(18) + bob), col)
        E(d, (S(14) + lg, S(6) + bob, S(21) + lg, S(12) + bob), dark)
        G.px(d, int(S(19)) + lg, int(S(8)) + bob, (120, 255, 120))
        for x in (6, 9, 12, 15):
            R(d, S(x), S(17) + bob, S(x), S(22), dark)
        R(d, S(1), S(11) + bob, S(5), S(12) + bob, col)
    elif kind == "drone":
        E(d, (S(6), S(8) + bob * 2, S(18), S(14) + bob * 2), (130, 140, 150))
        R(d, S(3), S(7) + bob * 2, S(21), S(7) + bob * 2, dark)
        G.px(d, int(S(12)), int(S(11)) + bob * 2, (255, 80, 60))
    elif kind == "tank":
        R(d, S(2), S(14), S(21), S(20), dark)
        R(d, S(5), S(9), S(17), S(14), col)
        R(d, S(13), S(10), S(23) + lg, S(11), (90, 95, 100))
        E(d, (S(3), S(19), S(21), S(23)), (40, 40, 45))
    elif kind in ("giant", "titan"):
        metal = kind == "titan"
        R(d, S(7), S(6) + bob, S(17), S(17) + bob, col)
        R(d, S(8), S(1) + bob, S(15), S(6) + bob, light if not metal else (150, 160, 170))
        G.px(d, int(S(12)), int(S(3)) + bob, (250, 60, 60) if metal else (20, 16, 24))
        R(d, S(4), S(7) + bob, S(6), S(15) + bob, col)
        R(d, S(18), S(7) + bob, S(20) + lg, S(15) + bob - lg, col)
        legs(d, [S(8), S(14)], S(17) + bob, S(23), dark, f, int(S(2)))
    elif kind == "chariot":
        R(d, S(9), S(12), S(18), S(16), col)
        d.ellipse((S(9), S(14), S(15), S(20)), outline=G.rgba(dark), width=max(1, int(S(1))))
        E(d, (S(16), S(9) + bob, S(23), S(15) + bob), (130, 95, 60))  # horse
        legs(d, [S(17), S(21)], S(14) + bob, S(20), (100, 70, 45), f, 1)
        rider = G.draw_soldier({"weapon": "bow"}, "_d", min(f, 7), 3)
        img.paste(rider, (int(S(6)), int(S(-2))), rider)
    elif kind == "wagon":
        R(d, S(2), S(8), S(21), S(17), (120, 85, 50))
        for x in range(3, 21, 3):
            R(d, S(x), S(8), S(x), S(17), (90, 64, 40))
        E(d, (S(3), S(15), S(8), S(20)), (70, 50, 35))
        E(d, (S(15), S(15), S(20), S(20)), (70, 50, 35))
        R(d, S(2), S(6), S(21), S(7), col)
    elif kind == "dragon":
        flap = f % 2 == 0
        wing = light if size < 32 else col
        # wings behind the body
        d.polygon([(S(9), S(10) + bob), (S(4), S(1 if flap else 7) + bob), (S(14), S(9) + bob)], fill=G.rgba(dark))
        d.polygon([(S(11), S(10) + bob), (S(9), S(2 if flap else 8) + bob), (S(16), S(9) + bob)], fill=G.rgba(wing))
        E(d, (S(4), S(10) + bob, S(17), S(18) + bob), col)
        R(d, S(14), S(6) + bob, S(17), S(12) + bob, col)
        E(d, (S(15) + lg, S(3) + bob, S(22) + lg, S(9) + bob), col)
        R(d, S(20) + lg, S(7) + bob, S(23) + lg, S(8) + bob, dark)
        G.px(d, int(S(19)) + lg, int(S(5)) + bob, (255, 230, 60))
        R(d, S(16) + lg, S(2) + bob, S(17) + lg, S(3) + bob, light)
        d.polygon([(S(5), S(13) + bob), (S(0), S(17) + bob), (S(1), S(19) + bob), (S(6), S(16) + bob)], fill=G.rgba(col))
        for x in range(6, 15, 3):
            G.px(d, int(S(x)), int(S(10)) + bob, light)
        legs(d, [S(7), S(13)], S(17) + bob, S(23), dark, f, max(1, int(S(2))))
        if f == 5:
            E(d, (S(21), S(5), S(24), S(10)), (255, 160, 50))
            G.px(d, size - 1, int(S(7)), (255, 240, 140))
    elif kind == "golem":
        stone = col
        R(d, S(6), S(6) + bob, S(17), S(16) + bob, stone)
        R(d, S(8), S(1) + bob, S(15), S(6) + bob, light)
        G.px(d, int(S(13)), int(S(3)) + bob, (120, 230, 255))
        R(d, S(3), S(6) + bob, S(6), S(15) + bob, dark)
        R(d, S(17), S(6) + bob, S(20) + lg, S(14) + bob, dark)
        R(d, S(17) + lg, S(14) + bob, S(21) + lg, S(17) + bob, stone)
        for (x, y) in ((8, 9), (12, 12), (14, 8)):
            G.px(d, int(S(x)), int(S(y)) + bob, dark)
        legs(d, [S(7), S(13)], S(16) + bob, S(23), dark, f, max(1, int(S(3))))
    elif kind == "mech":
        R(d, S(5), S(6) + bob, S(17), S(14) + bob, col)
        R(d, S(14), S(3) + bob, S(18), S(7) + bob, light)
        G.px(d, int(S(17)), int(S(5)) + bob, (255, 80, 60))
        R(d, S(15), S(9) + bob, S(23) + lg, S(11) + bob, (80, 85, 95))
        R(d, S(4), S(4) + bob, S(7), S(7) + bob, dark)
        legs(d, [S(7), S(14)], S(14) + bob, S(23), dark, f, max(1, int(S(2))))
        R(d, S(5), S(21), S(10), S(23), dark)
        R(d, S(12), S(21), S(17), S(23), dark)
        if f == 5:
            E(d, (S(21), S(8), S(24), S(12)), (255, 220, 120))
    elif kind == "cannon":
        R(d, S(6), S(12), S(20) + lg, S(15), (60, 60, 65))
        E(d, (S(4), S(14), S(11), S(21)), (100, 70, 45))
        R(d, S(2), S(15), S(6), S(16), col)
        if f == 5:
            E(d, (S(20), S(10), S(24), S(16)), (255, 200, 90))
    return finish(img, f)


def soldier_like(body, look, f, seed):
    lk = dict(look)
    if body == "caveman":
        lk.setdefault("helm", "fur")
        lk.setdefault("weapon", "spear")
    if body == "flyer":
        lk.setdefault("helm", "horn")
    if body == "mounted":
        lk["mount"] = True
    img = G.draw_soldier(lk, "_d", f, seed)
    if body == "robot":
        img = G.tint(img, (150, 165, 185), 0.45)
    if body == "flyer":
        d = ImageDraw.Draw(img)
        flap = f % 2 == 0
        d.polygon([(5, 7), (0, 3 if flap else 9), (5, 10)], fill=G.rgba((240, 240, 255)))
    return G.rim_shade(img)


def strip(fid, ui, unit, colors):
    body = unit["body"]
    size = SIZES.get(body, 16)
    col, dark, light = [tuple(c) for c in colors]
    G.WORLD["factions"]["_d"] = {"color": list(col), "dark": list(dark), "light": list(light)}
    st = Image.new("RGBA", (size * 8, size), (0, 0, 0, 0))
    seed = sum(ord(c) for c in fid) + ui * 7
    for f in range(8):
        if body in ("soldier", "mounted", "caveman", "robot", "flyer"):
            fr = soldier_like(body, unit.get("look", {}), f, seed)
        elif body == "elephant":
            GA.G.WORLD["factions"]["_d"] = {"color": list(col), "dark": list(dark), "light": list(light)}
            fr = None
        elif body == "siege":
            fr = None
        else:
            fr = beast(body, col, dark, light, f, size)
        if fr is not None:
            st.paste(fr, (f * size, 0))
    if body == "elephant":
        GA.elephant_strip("_tmp", {"color": list(col), "dark": list(dark), "light": list(light)})
        st = Image.open(os.path.join(G.OUT, "army", "_tmp_elephant.png")).convert("RGBA")
    if body == "siege":
        GA.siege_strip("_tmp", {"color": list(col)}, "catapult")
        st = Image.open(os.path.join(G.OUT, "army", "_tmp_catapult.png")).convert("RGBA")
    if body == "mammoth":
        st = G.tint(st, (130, 90, 60), 0.25)
    name = f"{fid}_{ui}"
    G.save(st, OUTDIR, name + ".png")
    G.save(G.normal_map(st), OUTDIR, name + "_n.png")


def armour_frame(look, f, seed):
    """Power armour: the soldier drawn bulky (20 px) with pauldrons and a visor."""
    base = G.draw_soldier(dict(look, helm="full"), "_d", f, seed)
    big = base.resize((20, 20), Image.NEAREST)
    img = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    img.paste(big, (0, 0), big)
    if f != 7:
        d = ImageDraw.Draw(img)
        c = G.WORLD["factions"]["_d"]
        bob = 1 if f in (1, 3) else 0
        lean = -1 if f == 6 else (1 if f == 5 else 0)
        R(d, 5 + lean, 9 + bob, 8 + lean, 11 + bob, tuple(c["light"]))
        R(d, 11 + lean, 9 + bob, 13 + lean, 11 + bob, tuple(c["color"]))
        G.px(d, 11 + lean, 6 + bob, (120, 230, 255))
    return G.rim_shade(G.outline(img))


def make_strip(name, body, look, colors, seed, size_hint=None):
    size = size_hint or SIZES.get(body, 16)
    col, dark, light = [tuple(c) for c in colors]
    G.WORLD["factions"]["_d"] = {"color": list(col), "dark": list(dark), "light": list(light)}
    st = Image.new("RGBA", (size * 8, size), (0, 0, 0, 0))
    for f in range(8):
        if body in ("soldier", "mounted", "caveman", "robot", "flyer"):
            fr = soldier_like(body, look, f, seed)
        elif body == "armour":
            fr = armour_frame(look, f, seed)
        else:
            fr = beast(body, col, dark, light, f, size)
        st.paste(fr, (f * size, 0))
    G.save(st, OUTDIR, name + ".png")
    G.save(G.normal_map(st), OUTDIR, name + "_n.png")


def basics():
    """Per-era rank and file in neutral colours (tinted toward each army's colours in battle)."""
    pal = {"historical": [[150, 140, 120], [80, 70, 60], [220, 210, 190]], "prehistoric": [[150, 115, 80], [80, 55, 35], [220, 200, 160]],
           "myth": [[130, 140, 160], [60, 65, 80], [220, 225, 240]], "future": [[150, 160, 170], [70, 75, 85], [220, 230, 240]]}
    n = 0
    for era, L in RUN["basics"].items():
        for i, u in enumerate(L):
            make_strip(f"basic_{era}_{i}", u["body"], u.get("look", {}), pal[era], 11 + i * 5)
            n += 1
    return n


def recruits():
    n = 0
    for rid, u in REC["units"].items():
        if u.get("src") != "recruit":
            continue
        colors = REC["styles"][u["style"]]["colors"]
        size = None
        if u["body"] == "dragon":
            size = [24, 32, 32][int(u["look"].get("size", 0))]
        if u["body"] == "hound":
            size = 16 if int(u["look"].get("size", 1)) == 0 else 24
        make_strip("rec_" + rid, u["body"], u.get("look", {}), colors, sum(ord(c) for c in rid), size)
        n += 1
    return n


ICONS = {  # 9x9 category icons for cards and panels ('#' = main colour, 'o' = highlight)
 "brawler": ["...###...", "..#####..", ".#o#o#o#.", ".#######.", ".#######.", "..#####..", "..#####..", "...###...", "........."],
 "reach":   ["........o", ".......o.", "......#..", ".....#...", "....#....", "...#.....", "..#......", ".#.......", "#........"],
 "ranged":  ["..##.....", ".#..#....", "#....#...", "#.....#..", "#oooooo#o", "#.....#..", "#....#...", ".#..#....", "..##....."],
 "support": ["#oooo....", "#ooooo...", "#oooo....", "#........", "#........", "#........", "#........", "#........", "#........"],
 "economy": ["...###...", "..#ooo#..", ".#o###o#.", ".#o#..#..", ".#oo##o#.", ".#..#o#..", ".#o###o#.", "..#ooo#..", "...###..."],
 "elite":   [".........", "#...#...#", "##.###.##", "#########", "#o#o#o#o#", "#########", ".........", ".........", "........."],
}
ICON_COL = {"brawler": ((200, 120, 80), (255, 210, 170)), "reach": ((170, 170, 185), (240, 240, 255)), "ranged": ((150, 110, 70), (230, 230, 210)),
            "support": ((120, 90, 60), (90, 160, 240)), "economy": ((190, 150, 40), (255, 230, 120)), "elite": ((220, 170, 50), (255, 90, 90))}


def cat_icons():
    for k, rows in ICONS.items():
        img = Image.new("RGBA", (9, 9), (0, 0, 0, 0))
        main, hi = ICON_COL[k]
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == "#":
                    img.putpixel((x, y), main + (255,))
                elif ch == "o":
                    img.putpixel((x, y), hi + (255,))
        G.save(G.outline(img) if False else img, "ui", f"cat_{k}.png")


def commander(fid, colors):
    col, dark, light = colors
    G.WORLD["factions"]["_c"] = {"color": col, "dark": dark, "light": light}
    st = Image.new("RGBA", (24 * 8, 24), (0, 0, 0, 0))
    for f in range(8):
        fr = G.draw_soldier({"weapon": "sword", "shield": True, "helm": "crest"}, "_c", f, 5)
        big = fr.resize((22, 22), Image.NEAREST)
        img = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
        img.paste(big, (1, 2))
        d = ImageDraw.Draw(img)
        if f != 7:
            d.polygon([(7, 10), (3, 21), (9, 20)], fill=G.rgba(tuple(col)))
            G.rect(d, 8, 0, 12, 1, (255, 215, 80))  # crown
            G.px(d, 9, -0 + 0, (255, 240, 150))
        st.paste(G.rim_shade(G.outline(img)), (f * 24, 0))
    G.save(st, OUTDIR, f"{fid}_cmd.png")
    G.save(G.normal_map(st), OUTDIR, f"{fid}_cmd_n.png")


def main():
    os.makedirs(os.path.join(G.OUT, OUTDIR), exist_ok=True)
    n = 0
    for fid, Fd in F.items():
        for ui, u in enumerate(Fd["units"]):
            strip(fid, ui, u, Fd["colors"])
            n += 1
    import gen_leaders
    gen_leaders.main()  # the 100 unique leaders (replaces the old generic commander strip)
    cat_icons()
    nb = basics()
    nr = recruits()
    for p in ("_tmp_elephant", "_tmp_catapult"):
        for suf in (".png", "_n.png"):
            fp = os.path.join(G.OUT, "army", p + suf)
            if os.path.exists(fp):
                os.remove(fp)
    print("deck strips:", n, "+ commanders:", len(F), "+ basics:", nb, "+ recruits:", nr)


if __name__ == "__main__":
    main()
