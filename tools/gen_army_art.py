#!/usr/bin/env python3
"""Round 4 art: the general (the King tab's portrait and the sim's commander sheet), the barricade and rival
unit strips, and command icons; elephant_strip and siege_strip also serve tools/gen_deck_art.py.
Placeholders, like everything in assets/gen.

Usage: python3 tools/gen_army_art.py   (writes into assets/gen/army, units, icons)
"""
import os
from PIL import Image, ImageDraw
import gen_art as G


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


def siege_strip(fid, F, cls):
    """24px war machine with a crewman: 8 frames (idle2 move2 fire2 hurt die)."""
    strip = Image.new("RGBA", (24 * 8, 24), (0, 0, 0, 0))
    wood = (130, 92, 52); dark = (80, 56, 34)
    for f in range(8):
        img = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        roll = 1 if f in (2, 3) and f % 2 else 0
        G.rect(d, 3, 15, 20, 17, wood)
        for wx in (5, 17):
            d.ellipse((wx - 3, 16 + roll, wx + 3, 22 + roll), fill=G.rgba(dark))
            G.px(d, wx, 19 + roll, (200, 180, 140))
        if cls == "ballista":
            G.rect(d, 7, 11, 18, 13, wood)
            d.arc((9, 4, 21, 20), 280, 80, fill=G.rgba(dark), width=2)
            if f != 5:
                G.rect(d, 10, 11, 22, 11, (220, 220, 230))
        else:
            arm = [(6, 14, 12, 4), (6, 14, 12, 4), (6, 14, 12, 4), (6, 14, 12, 4), (6, 14, 8, 6), (6, 14, 20, 6), (6, 14, 12, 4), (6, 14, 12, 4)][f]
            d.line(arm, fill=G.rgba(dark), width=2)
            d.ellipse((arm[2] - 2, arm[3] - 2, arm[2] + 2, arm[3] + 2), fill=G.rgba((90, 90, 95)))
            G.rect(d, 12, 9, 13, 15, wood)
        G.rect(d, 3, 13, 5, 15, F["color"])  # faction pennant on the frame
        img = G.outline(img)
        if f == 6:
            img = G.tint(img, (255, 255, 255), 0.45)
        if f == 7:
            img = G.tint(img.rotate(20), (60, 60, 70), 0.4)
        strip.paste(G.rim_shade(img), (f * 24, 0))
    name = f"{fid}_{cls}"
    G.save(strip, "army", name + ".png")
    G.save(G.normal_map(strip), "army", name + "_n.png")
    return 24


def extra_units():
    """Barricade (static) and the rival general (a dark recolour of the general), as 24px unit strips."""
    strip = Image.new("RGBA", (24 * 8, 24), (0, 0, 0, 0))
    for f in range(8):
        img = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for k, x in enumerate(range(1, 23, 4)):
            top = 6 + (k % 2) * 2
            G.rect(d, x, top, x + 2, 21, (120, 85, 50) if f < 7 else (80, 60, 40))
            d.polygon([(x, top), (x + 1, top - 3), (x + 2, top)], fill=G.rgba((150, 110, 70)))
        G.rect(d, 0, 12, 23, 13, (90, 64, 40))
        img = G.outline(img)
        if f == 6:
            img = G.tint(img, (255, 255, 255), 0.45)
        if f == 7:
            img = G.tint(img.transform(img.size, Image.AFFINE, (1, 0.4, -4, 0, 1, 0)), (60, 60, 70), 0.4)
        strip.paste(G.rim_shade(img), (f * 24, 0))
    G.save(strip, "units", "barricade.png")
    G.save(G.normal_map(strip), "units", "barricade_n.png")
    gen = Image.open(os.path.join(G.OUT, "army", "general.png")).convert("RGBA")
    px = gen.load()
    for y in range(gen.size[1]):
        for x in range(gen.size[0]):
            r, g, b, a = px[x, y]
            if a and not (r < 40 and g < 40 and b < 50):
                px[x, y] = (min(255, int(r * 0.55 + 40)), int(g * 0.35), int(b * 0.35), a)
    G.save(gen, "units", "rival.png")
    G.save(G.normal_map(gen), "units", "rival_n.png")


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
    general_strip()
    extra_units()
    icons()


if __name__ == "__main__":
    main()
