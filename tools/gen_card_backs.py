#!/usr/bin/env python3
"""The card backs, one per card design (DeckCards.design: vintage ages 1-3, royal 4-6, neon 7-9, crystal 10), in the
low-poly HD look of the 3D cards and the Full Art: a faceted ground, a bevelled frame and a cut emblem, every facet flat
shaded by the pack wrappers' key light (tools/lowpoly.py).

  vintage  ivory card stock in facets, a crimson bevelled border, a field of small crimson stars, a crimson plaque with
           a gold laurel and a gold star
  royal    wine-red facets, a double gold bevel, a gold laurel round a ruby four-point star, a gold crown above
  neon     carbon facets, a chamfered steel frame with magenta and cyan light strips, a silver four-point star lit cyan
  crystal  prism-blue facets, a silver bevel, a round brilliant over a silver laurel

Out: assets/gen/cards2/<design>_back.png, 480 x 672 (the card's 60 x 84 layout units at 8 px, like the honours art),
with .import files that make mipmaps (the game draws them smooth at any size: DeckCardView, Card3D's back).
Usage: python3 tools/gen_card_backs.py   (then godot --headless --import)
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as LP  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "gen", "cards2")
U = 8            # px per layout unit
W, H = 60, 84    # layout units
CRIMSON = [(196, 36, 46), (210, 50, 56), (176, 30, 40), (226, 64, 62)]
INK = (14, 12, 18, 255)


def card():
    return LP.Canvas(W, H, U)


def clip_to(cv, layer, poly):
    m = card()
    m.flat(poly, (255, 255, 255, 255))
    cv.over(layer, m)


def frame(cv, x0, y0, x1, y1, r, w, stops, seg=3, h=1.2, top=0.45):
    """A raised bevelled frame w wide: outer slope, a flat crown, inner slope."""
    o = LP.inset(x0, y0, x1, y1, r, 0, seg)
    a = LP.inset(x0, y0, x1, y1, r, w * (0.5 - top / 2), seg)
    b = LP.inset(x0, y0, x1, y1, r, w * (0.5 + top / 2), seg)
    i = LP.inset(x0, y0, x1, y1, r, w, seg)
    LP.bevel_ring(cv, [(o, 0.0), (a, h), (b, h), (i, 0.0)], stops)
    return i


def plate(cv, x0, y0, x1, y1, r, base, h=1.4, seg=3, kind="matte"):
    """A raised plaque: bevelled sides up to a flat top."""
    o = LP.rrect(x0, y0, x1, y1, r, seg)
    t = LP.inset(x0, y0, x1, y1, r, 1.0, seg)
    LP.bevel_ring(cv, [(o, 0.0), (t, h)], base, kind)
    cv.face([(p[0], p[1], h) for p in t], base, kind)


def outline(cv, poly):
    cv.ink(poly, INK, 0.35)


def vintage():
    cv = card()
    sil = LP.rrect(0, 0, W, H, 3.2, 4)
    f = card()
    LP.facet_field(f, 0, 0, W, H, 7.0, [(236, 224, 196), (230, 216, 186), (242, 232, 208), (226, 212, 182)], 21, 0.22)
    rnd = random.Random(5)
    for k in range(7):
        for j in range(4):
            x = 12 + j * 12 + (6 if k % 2 else 0)
            y = 9.5 + k * 11
            if x < 52 and not (9 < x < 51 and 23 < y < 61):
                LP.star(f, x, y, 5, 2.4, 1.0, 0.9, rnd.choice(CRIMSON), "matte")
    clip_to(cv, f, sil)
    frame(cv, 0, 0, W, H, 3.2, 3.4, [(60, 6, 10), (120, 18, 26), (196, 40, 50), (244, 120, 110), (255, 220, 200)], 4, 1.0)
    frame(cv, 4.4, 4.4, W - 4.4, H - 4.4, 1.8, 1.2, LP.GOLD, 3, 0.5)
    plate(cv, 13, 27, 47, 57, 3.0, (168, 28, 38))
    LP.wreath(cv, 30, 42, 10.0, LP.GOLD, 7, 1.0, span=140.0)
    LP.star(cv, 30, 41.5, 5, 7.0, 2.9, 2.4, LP.GOLD)
    outline(cv, sil)
    return cv


def royal():
    cv = card()
    sil = LP.rrect(0, 0, W, H, 3.6, 4)
    f = card()
    LP.facet_field(f, 0, 0, W, H, 6.5, [(92, 18, 30), (80, 14, 26), (104, 22, 36), (70, 12, 22)], 33, 0.35)
    clip_to(cv, f, sil)
    frame(cv, 0, 0, W, H, 3.6, 3.4, LP.GOLD, 4, 1.3)
    frame(cv, 6.0, 7.0, W - 6.0, H - 7.0, 2.2, 1.3, LP.GOLD, 2, 0.6)
    # the crown: a band and three faceted points, a ruby in the middle one
    bx0, bx1, by0, by1 = 22.5, 37.5, 21.0, 24.0
    LP.bevel_ring(cv, [(LP.rrect(bx0, by0, bx1, by1, 0.6, 1), 0.0), (LP.rrect(bx0 + 0.7, by0 + 0.6, bx1 - 0.7, by1 - 0.6, 0.3, 1), 0.8)], LP.GOLD)
    cv.face([(p[0], p[1], 0.8) for p in LP.rrect(bx0 + 0.7, by0 + 0.6, bx1 - 0.7, by1 - 0.6, 0.3, 1)], LP.GOLD, "metal")
    for px, top, hw in ((24.6, 16.6, 2.1), (30.0, 14.6, 2.6), (35.4, 16.6, 2.1)):
        a, b, t, m = (px - hw, by0, 0.0), (px + hw, by0, 0.0), (px, top, 0.0), (px, by0 - 1.4, 1.2)
        cv.face([a, t, m], LP.GOLD, "metal")
        cv.face([t, b, m], LP.GOLD, "metal")
        cv.face([a, m, b], LP.GOLD, "metal")
        LP.brilliant(cv, px, top, 0.9, (230, 210, 150), 0.5, 0.5)
    LP.brilliant(cv, 30, 22.5, 1.1, (220, 30, 46), 0.6)
    LP.wreath(cv, 30, 44, 12.5, LP.GOLD, 8, 1.1, span=135.0)
    LP.star(cv, 30, 43.5, 4, 10.0, 3.2, 3.0, (226, 34, 52), "gem")
    outline(cv, sil)
    return cv


def neon():
    cv = card()
    sil = LP.rrect(0, 0, W, H, 4.5, 1)
    f = card()
    LP.facet_field(f, 0, 0, W, H, 6.0, [(26, 26, 38), (22, 22, 32), (30, 30, 44), (20, 22, 30)], 47, 0.45)
    # two inset hex panels
    for x0, x1 in ((8.0, 26.0), (34.0, 52.0)):
        frame(f, x0, 12.0, x1, 72.0, 1.6, 0.9, LP.STEEL, 1, 0.4)
    clip_to(cv, f, sil)
    frame(cv, 0, 0, W, H, 4.5, 2.6, LP.STEEL, 1, 1.0)
    # light strips (emissive) and their glow
    g = card()
    for side, c in ((-1, (255, 70, 206)), (1, (70, 226, 255))):
        x = 30 + side * 26.0
        for y0, y1 in ((14, 30), (54, 70)):
            g.flat([(x - 0.7, y0), (x + 0.7, y0 + 1.4), (x + 0.7, y1 - 1.4), (x - 0.7, y1)], c + (255,))
    for y in (1.3, 82.7):
        g.flat([(20, y - 0.45), (40, y - 0.45), (40, y + 0.45), (20, y + 0.45)], (70, 226, 255, 255))
    cv.glow(g, 1.6, 0.9)
    cv.over(g)
    # the star: silver, lit cyan from behind
    s = card()
    LP.star(s, 30, 42, 4, 15.5, 4.2, 4.2, LP.SILVER)
    halo = card()
    halo.flat([(p[0], p[1]) for p in LP.rrect(17, 29, 43, 55, 13, 6)], (110, 220, 255, 150))
    cv.glow(halo, 4.0, 0.8)
    cv.over(s)
    LP.brilliant(cv, 30, 42, 2.6, (90, 220, 255), 1.0, 0.5)
    outline(cv, sil)
    return cv


def crystal():
    cv = card()
    sil = LP.rrect(0, 0, W, H, 5.0, 1)
    f = card()
    prism = [(118, 132, 226), (92, 104, 200), (140, 120, 230), (100, 150, 230), (80, 88, 180), (150, 140, 240)]
    LP.facet_field(f, 0, 0, W, H, 8.5, prism, 61, 0.55, "gem", 0.42)
    clip_to(cv, f, sil)
    frame(cv, 0, 0, W, H, 5.0, 2.8, LP.SILVER, 1, 1.2)
    frame(cv, 5.0, 6.0, W - 5.0, H - 6.0, 2.4, 1.0, LP.SILVER, 1, 0.5)
    LP.wreath(cv, 30, 41, 15.0, LP.SILVER, 7, 1.15, span=95.0, start=18.0)
    LP.brilliant(cv, 30, 39, 12.0, (190, 214, 255), 7.5, 0.5, tint=[(255, 160, 220), (150, 220, 255), (190, 255, 200),
                                                                     (255, 240, 160), (210, 170, 255), (60, 80, 170)], seed=4,
                 table_col=(120, 150, 230))
    cv.ink([(30 + 12.0 * math.cos(math.radians(22.5 * i)), 39 + 12.0 * math.sin(math.radians(22.5 * i))) for i in range(16)],
           (20, 22, 60, 255), 0.3)
    outline(cv, sil)
    return cv


DESIGNS = {"vintage": vintage, "royal": royal, "neon": neon, "crystal": crystal}


def main():
    os.makedirs(OUT, exist_ok=True)
    for d, fn in DESIGNS.items():
        LP.save(fn().result(W * U, H * U), os.path.join(OUT, "%s_back.png" % d), quant=d != "neon")  # (neon's glow bands)
    print("card backs: %d designs, %dx%d" % (len(DESIGNS), W * U, H * U))


if __name__ == "__main__":
    main()
