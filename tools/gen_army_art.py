#!/usr/bin/env python3
"""Round 4 art: faction x class soldier strips, the general, elephants, card frames for all 7 rarities,
booster wrappers per pack tier and command icons. Placeholders, like everything in assets/gen.

Usage: python3 tools/gen_army_art.py   (writes into assets/gen/army, cards, packs, icons)
"""
import json, os, random, math
from PIL import Image, ImageDraw
import gen_art as G

ROOT = G.ROOT
FACTIONS = json.load(open(os.path.join(ROOT, "data", "armies", "factions.json")))
ACTION = json.load(open(os.path.join(ROOT, "data", "action.json")))


def soldier_strip(fid, F, unit):
    look = dict(unit["look"])
    G.WORLD["factions"][fid] = {"color": F["color"], "dark": F["dark"], "light": F["light"]}
    if unit["cls"] == "elephant":
        return elephant_strip(fid, F)
    seed = sum(ord(c) for c in fid + unit["cls"])
    strip = Image.new("RGBA", (16 * 8, 16), (0, 0, 0, 0))
    for f in range(8):
        fr = G.draw_soldier(look, fid, f, seed)
        if fid == "terracotta":
            fr = G.tint(fr, (190, 120, 80), 0.35)
        if fid == "forgotten":
            fr = G.tint(fr, (120, 255, 200), 0.18)
        strip.paste(G.rim_shade(fr), (f * 16, 0))
    name = f"{fid}_{unit['cls']}"
    G.save(strip, "army", name + ".png")
    G.save(G.normal_map(strip), "army", name + "_n.png")
    return 16


def elephant_strip(fid, F):
    strip = Image.new("RGBA", (32 * 8, 32), (0, 0, 0, 0))
    for f in range(8):
        img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        g = (140, 135, 140)
        bob = 1 if f in (1, 3) else 0
        lunge = 2 if f == 5 else 0
        d.ellipse((4 + lunge, 10 + bob, 25 + lunge, 25 + bob), fill=G.rgba(g))
        d.ellipse((18 + lunge, 8 + bob, 29 + lunge, 19 + bob), fill=G.rgba(G.shade(g, 1.08)))
        G.rect(d, 26 + lunge, 15 + bob, 28 + lunge, 26 + bob, G.shade(g, 0.9))  # trunk
        G.rect(d, 24 + lunge, 18 + bob, 27 + lunge, 19 + bob, (240, 235, 220))  # tusk
        d.ellipse((15 + lunge, 9 + bob, 21 + lunge, 17 + bob), fill=G.rgba(G.shade(g, 0.8)))  # ear
        G.rect(d, 8 + lunge, 6 + bob, 18 + lunge, 11 + bob, F["color"])  # howdah
        G.rect(d, 8 + lunge, 5 + bob, 18 + lunge, 5 + bob, F["light"])
        G.px(d, 26 + lunge, 12 + bob, G.OUTLINE[:3])
        for i, lx in enumerate((6, 10, 17, 21)):
            off = (1 if (i % 2 == 0) == (f == 2) else 0) if f in (2, 3) else 0
            G.rect(d, lx + lunge, 23 + bob, lx + 2 + lunge, 30 - off, G.shade(g, 0.75))
        img = G.outline(img)
        if f == 6:
            img = G.tint(img, (255, 255, 255), 0.45)
        if f == 7:
            img = img.rotate(90)
            img = G.tint(img, (60, 60, 70), 0.35)
        strip.paste(G.rim_shade(img), (f * 32, 0))
    name = f"{fid}_elephant"
    G.save(strip, "army", name + ".png")
    G.save(G.normal_map(strip), "army", name + "_n.png")
    return 32


def general_strip():
    """24px commander: cape, plumed helm, sword and shield. 10 frames: idle2 walk2 attack2 hurt die block dodge."""
    strip = Image.new("RGBA", (24 * 10, 24), (0, 0, 0, 0))
    G.WORLD["factions"]["_gen"] = {"color": [70, 80, 140], "dark": [30, 30, 60], "light": [240, 210, 120]}
    for f in range(10):
        base = min(f, 7) if f < 8 else (0 if f == 8 else 2)
        fr = G.draw_soldier({"weapon": "sword", "shield": True, "helm": "full"}, "_gen", base, 3)
        big = fr.resize((22, 22), Image.NEAREST)
        img = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
        img.paste(big, (1, 2))
        d = ImageDraw.Draw(img)
        if f != 7:
            d.polygon([(7, 10), (3, 21), (9, 20)], fill=G.rgba((170, 40, 50)))  # cape
            G.rect(d, 8, 0, 10, 2, (230, 60, 60))  # plume
        if f == 8:  # block: shield forward
            G.rect(d, 15, 9, 17, 17, (200, 190, 120))
        if f == 9:  # dodge: smear
            img = img.transform(img.size, Image.AFFINE, (1, 0.25, -3, 0, 1, 0))
        img = G.outline(img)
        strip.paste(G.rim_shade(img), (f * 24, 0))
    G.save(strip, "army", "general.png")
    G.save(G.normal_map(strip), "army", "general_n.png")


def card_frames():
    for rar, R in ACTION["rarities"].items():
        c = R["color"]
        img = Image.new("RGBA", (60, 84), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((0, 0, 59, 83), radius=4, fill=G.rgba(G.shade(c, 0.5)))
        d.rounded_rectangle((2, 2, 57, 81), radius=3, fill=G.rgba(c))
        if rar == "secret":
            for y in range(2, 82):
                hue = (y / 80.0)
                col = [int(127 + 127 * math.sin(6.28 * (hue + k / 3.0))) for k in range(3)]
                d.line((2, y, 4, y), fill=G.rgba(col)); d.line((55, y, 57, y), fill=G.rgba(col))
        if rar == "mythic":
            for x in range(4, 56, 4):
                G.px(d, x, 1, (255, 120, 90)); G.px(d, x, 82, (255, 120, 90))
        G.rect(d, 5, 5, 54, 47, (28, 26, 36))
        G.rect(d, 5, 50, 54, 78, (238, 228, 205) if rar != "secret" else (30, 30, 40))
        G.rect(d, 5, 48, 54, 48, G.shade(c, 0.6))
        if rar in ("epic", "legendary", "mythic", "secret"):
            for x in range(8, 52, 6):
                G.px(d, x, 3, (255, 255, 255))
        G.save(img, "cards", f"aframe_{rar}.png")
        # gem
        g = Image.new("RGBA", (9, 9), (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        shapes = {"common": [(1, 1), (7, 1), (7, 7), (1, 7)], "uncommon": [(4, 0), (8, 4), (4, 8), (0, 4)],
                  "rare": [(4, 0), (8, 3), (7, 8), (1, 8), (0, 3)], "epic": [(2, 0), (6, 0), (8, 4), (6, 8), (2, 8), (0, 4)],
                  "legendary": [(4, 0), (5, 3), (8, 4), (5, 5), (4, 8), (3, 5), (0, 4), (3, 3)],
                  "mythic": [(4, 0), (8, 8), (0, 8)], "secret": [(0, 0), (8, 0), (4, 4), (8, 8), (0, 8), (4, 4)]}
        gd.polygon(shapes[rar], fill=G.rgba(c))
        G.save(G.outline(g), "cards", f"agem_{rar}.png")


def wrappers():
    for tid, T in ACTION["pack_tiers"].items():
        c = T["color"]
        img = Image.new("RGBA", (72, 100), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        foil = T.get("foil", [200, 200, 210])
        G.rect(d, 2, 6, 69, 93, foil)
        rnd = random.Random(len(tid))
        for _ in range(60):
            x = rnd.randrange(4, 66); y = rnd.randrange(8, 90); l = rnd.randrange(3, 9)
            d.line((x, y, x + l, y + rnd.choice((-2, -1, 1, 2))), fill=G.rgba(G.shade(foil, rnd.choice((0.85, 1.12)))))
        for x in range(2, 70, 4):
            d.polygon([(x, 6), (x + 2, 1), (x + 4, 6)], fill=G.rgba(G.shade(foil, 0.8)))
            d.polygon([(x, 93), (x + 2, 98), (x + 4, 93)], fill=G.rgba(G.shade(foil, 0.8)))
        G.rect(d, 2, 16, 69, 30, c)
        G.rect(d, 2, 70, 69, 80, c)
        d.ellipse((18, 34, 53, 67), fill=G.rgba(G.shade(c, 0.6)))
        d.ellipse((22, 38, 49, 63), fill=G.rgba(c))
        d.polygon([(28, 58), (28, 45), (32, 50), (36, 42), (40, 50), (44, 45), (44, 58)], fill=G.rgba((255, 240, 200)))
        for k in range(T.get("stars", 1)):
            G.px(d, 36 - 3 * (T.get("stars", 1) - 1) + 6 * k, 23, (255, 255, 255))
        G.save(G.outline(img), "packs", f"booster_{tid}.png")


def icons():
    def ic(name, fn):
        img = Image.new("RGBA", (12, 12), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        fn(d)
        G.save(G.outline(img), "icons", name + ".png")
    W = (240, 235, 220)
    ic("rally", lambda d: (G.rect(d, 5, 1, 5, 10, (120, 85, 50)), d.polygon([(6, 1), (11, 3), (6, 5)], fill=G.rgba((220, 60, 60)))))
    ic("charge", lambda d: d.polygon([(1, 3), (7, 3), (7, 0), (11, 5), (7, 10), (7, 7), (1, 7)], fill=G.rgba((240, 140, 60))))
    ic("hold", lambda d: d.polygon([(2, 1), (9, 1), (9, 6), (5, 10), (2, 6)], fill=G.rgba((140, 170, 220))))
    ic("retreat", lambda d: d.polygon([(10, 3), (4, 3), (4, 0), (0, 5), (4, 10), (4, 7), (10, 7)], fill=G.rgba((200, 200, 120))))
    ic("ability", lambda d: d.polygon([(5, 0), (7, 4), (11, 5), (7, 6), (5, 11), (4, 6), (0, 5), (4, 4)], fill=G.rgba((180, 120, 255))))
    ic("dodge", lambda d: (d.arc((1, 1, 10, 10), 200, 340, fill=G.rgba(W), width=2), G.px(d, 9, 5, W)))
    ic("attack", lambda d: (d.line((1, 10, 9, 2), fill=G.rgba((220, 225, 235)), width=2), G.rect(d, 1, 8, 3, 10, (120, 85, 50))))
    ic("block", lambda d: d.ellipse((1, 1, 10, 10), fill=G.rgba((200, 180, 110))))
    ic("gold", lambda d: (d.ellipse((1, 2, 10, 10), fill=G.rgba((240, 200, 70))), d.ellipse((3, 4, 8, 8), fill=G.rgba((255, 230, 120)))))
    ic("salvage", lambda d: (G.rect(d, 1, 5, 10, 9, (150, 140, 130)), G.rect(d, 3, 2, 6, 5, (120, 110, 100)), G.px(d, 8, 3, (200, 120, 60))))
    ic("renown", lambda d: d.polygon([(5, 0), (7, 4), (11, 4), (8, 7), (9, 11), (5, 9), (1, 11), (2, 7), (0, 4), (3, 4)], fill=G.rgba((180, 230, 255))))
    ic("interact", lambda d: (d.ellipse((1, 1, 10, 10), fill=G.rgba((90, 170, 110))), G.rect(d, 5, 3, 6, 8, W)))
    ic("bag", lambda d: (d.ellipse((1, 3, 10, 11), fill=G.rgba((150, 110, 70))), G.rect(d, 4, 1, 7, 3, (120, 85, 50))))
    ic("extract", lambda d: (d.polygon([(5, 0), (10, 5), (7, 5), (7, 10), (3, 10), (3, 5), (0, 5)], fill=G.rgba((120, 230, 160)))))


def main():
    os.makedirs(os.path.join(G.OUT, "army"), exist_ok=True)
    sizes = {}
    for fid, F in FACTIONS.items():
        for u in F["units"]:
            sizes[f"{fid}_{u['cls']}"] = soldier_strip(fid, F, u)
    general_strip()
    card_frames()
    wrappers()
    icons()
    json.dump(sizes, open(os.path.join(G.OUT, "army", "sizes.json"), "w"), indent=1)
    print("army strips:", len(sizes))


if __name__ == "__main__":
    main()
