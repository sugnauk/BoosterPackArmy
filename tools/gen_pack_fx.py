#!/usr/bin/env python3
"""Effects for opening boosters (scripts/deck/pack_opening.gd, pack_handout.gd, pack_stack.gd), in assets/gen/fx/, in
the low-poly HD look of the 3D cards (tools/lowpoly.py: flat facets lit by the pack wrappers' key light, supersampled):
  pack_rays.png    a fan of god-rays, each beam a cut prism (a lit and a shaded half), white, tinted in game
  pack_ring.png    a shockwave ring: a faceted bevelled hoop with a soft glow
  pack_spark.png   a four-point star, faceted along its arms, with a little halo
  pack_scrap.png   a shard of torn foil, a few facets catching the light
  pack_glow.png    a soft round glow
  pack_banner.png  a rarity ribbon, creased along its length, the tails folded behind (light, so it tints well)
The art is drawn at a few times the size the game lays it out at (PackArt.FX holds those sizes): it stays crisp when
the opening scales it up. Usage: python3 tools/gen_pack_fx.py   (then godot --headless --import)
"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as LP  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "gen", "fx")
# light greys that take a tint: a lit facet near white, a shaded one a mid grey
PALE = [(96, 96, 104), (150, 150, 158), (205, 205, 212), (240, 240, 244), (255, 255, 255)]


def put(img, name, quant=False):
    LP.save(img, os.path.join(OUT, name + ".png"), quant)


def falloff(img, fn):
    """Multiply an image's alpha by fn(r) (r: 0 at the centre, 1 at the edge)."""
    a = np.asarray(img, np.float32).copy()
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot(xx - (w - 1) / 2, yy - (h - 1) / 2) / ((w - 1) / 2)
    a[..., 3] *= fn(np.clip(r, 0, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def rays():
    """16 long beams and 16 short ones, each a thin wedge split along its axis: a lit half and a dim half."""
    S = 384
    cv = LP.Canvas(S, S, 2)
    c = S / 2
    for k in range(32):
        long_ = k % 2 == 0
        a = 2 * math.pi * k / 32 + 0.06
        mod = 0.6 + 0.4 * (math.cos(a * 3 + 1.0) + 1) / 2
        ln = c * (0.98 if long_ else 0.62) * (0.85 + 0.15 * mod)
        hw = (0.075 if long_ else 0.045) * (0.7 + 0.3 * mod)
        tip = (c + math.cos(a) * ln, c + math.sin(a) * ln)
        l = (c + math.cos(a - hw) * ln * 0.96, c + math.sin(a - hw) * ln * 0.96)
        r = (c + math.cos(a + hw) * ln * 0.96, c + math.sin(a + hw) * ln * 0.96)
        o = (c, c)
        hi = 255 * (0.95 if long_ else 0.7) * mod
        cv.flat([o, l, tip], (255, 255, 255, hi))
        cv.flat([o, tip, r], (255, 255, 255, hi * 0.55))
    img = cv.result()
    img = falloff(img, lambda r: np.clip((1 - r) ** 1.3 * 0.86, 0, 1))
    # a soft core under the beams
    core = falloff(Image.new("RGBA", img.size, (255, 255, 255, 255)), lambda r: np.clip(0.5 - r, 0, 1) ** 1.5 * 0.9)
    put(Image.alpha_composite(core, img), "pack_rays")


def ring():
    """A hoop of 36 facets: outer slope, a flat crown, inner slope, a soft glow round it."""
    S = 192
    cv = LP.Canvas(S, S, 512 / S)
    c = S / 2
    n = 36

    def circ(r, z):
        return [(c + r * math.cos(2 * math.pi * i / n), c + r * math.sin(2 * math.pi * i / n), z) for i in range(n)]

    R = c - 4
    LP.bevel_ring(cv, [(circ(R + 2.2, 0.0), 0.0), (circ(R + 0.7, 1.6), 1.6), (circ(R - 0.7, 1.6), 1.6), (circ(R - 2.2, 0.0), 0.0)], PALE)
    g = LP.Canvas(S, S, 512 / S)
    LP.bevel_ring(g, [(circ(R + 2.2, 0.0), 0.0), (circ(R - 2.2, 0.0), 0.0)], (255, 255, 255), "flat")
    out = LP.Canvas(S, S, 512 / S)
    out.glow(g, 2.2, 0.55)
    out.over(cv)
    put(out.result(), "pack_ring")


def spark():
    S = 14
    cv = LP.Canvas(S, S, 64 / S)
    LP.star(cv, 7, 7, 4, 6.6, 1.5, 2.2, PALE, rot=-90.0)
    LP.star(cv, 7, 7, 4, 3.4, 1.0, 1.4, PALE, rot=-45.0)
    LP.star(cv, 7, 7, 4, 6.6, 1.5, 2.2, PALE, rot=-90.0)
    out = LP.Canvas(S, S, 64 / S)
    out.glow(cv, 1.0, 0.5)
    out.over(cv)
    put(out.result(), "pack_spark")


def scrap():
    """A torn shard of foil: a jagged outline round a raised point, each facet its own shade."""
    cv = LP.Canvas(12, 10, 4)
    rim = [(1.0, 2.0), (4.0, 0.6), (7.5, 1.2), (11.2, 0.8), (10.4, 4.6), (11.0, 7.2), (7.0, 8.6), (5.2, 9.4), (1.6, 7.8), (0.6, 5.0)]
    top = (5.6, 4.2, 2.4)
    for i in range(len(rim)):
        a, b = rim[i], rim[(i + 1) % len(rim)]
        cv.face([(a[0], a[1], 0.0), (b[0], b[1], 0.0), top], PALE, "metal")
    cv.ink(rim, (60, 60, 70, 160), 0.12)
    put(cv.result(), "pack_scrap")


def glow():
    S = 128
    put(falloff(Image.new("RGBA", (S, S), (255, 255, 255, 255)), lambda r: np.clip(1 - r, 0, 1) ** 2 * 0.76), "pack_glow")


def banner():
    """The ribbon on the old 64 x 14 grid (drawn 8x): the band creased along its middle into a lit upper and a shaded lower
    face, three gentle twists along it, the swallow tails folded in behind with a fold shadow."""
    W, H = 64, 14
    cv = LP.Canvas(W, H, 8)
    y0, y1, ym = 2.0, 11.0, 6.2
    ink = (24, 18, 28, 255)
    # the tails, behind: darker (they face away), notched
    for x0, x1, xn in ((0.4, 7.5, 5.0), (63.6, 56.5, 59.0)):
        t = [(x0, y0 + 0.7), (x1, y0 + 0.7), (x1, y1 + 0.7), (x0, y1 + 0.7), (xn, (y0 + y1) / 2 + 0.7)]
        cv.ink(t, ink, 0.5)
        cv.face([(t[0][0], t[0][1], 0.0), (t[1][0], t[1][1], 1.2), (t[1][0], ym + 0.7, 2.0), (xn, ym + 0.7, 0.8)], PALE[:3] + [PALE[2]] * 2, "metal")
        cv.face([(xn, ym + 0.7, 0.8), (t[1][0], ym + 0.7, 2.0), (t[2][0], t[2][1], 1.2), (t[3][0], t[3][1], 0.0)], PALE[:3] + [PALE[2]] * 2, "metal")
        f = 6.0 if x0 < 30 else 58.0
        cv.flat([(f, y1), (x1, y1 + 0.7), (x1, y1 + 1.6)], (70, 70, 80, 255))  # the fold
    # the band: four panels, each creased along ym, twisting a little from one to the next
    xs = [6.0, 19.0, 32.0, 45.0, 58.0]
    zs = [0.0, 0.9, 0.0, 0.9, 0.0]
    band = [(6.0, y0), (58.0, y0), (58.0, y1), (6.0, y1)]
    cv.ink(band, ink, 0.5)
    for i in range(4):
        a, b = xs[i], xs[i + 1]
        za, zb = zs[i], zs[i + 1]
        cv.face([(a, y0, za), (b, y0, zb), (b, ym, zb + 2.6), (a, ym, za + 2.6)], PALE, "metal")
        cv.face([(a, ym, za + 2.6), (b, ym, zb + 2.6), (b, y1, zb), (a, y1, za)], PALE, "metal")
    # a fine lit edge along the top and a shadow line under the bottom
    cv.flat([(6.0, y0), (58.0, y0), (58.0, y0 + 0.35), (6.0, y0 + 0.35)], (255, 255, 255, 230))
    cv.flat([(6.0, y1 - 0.4), (58.0, y1 - 0.4), (58.0, y1), (6.0, y1)], (110, 110, 120, 255))
    put(cv.result(), "pack_banner")


def main():
    os.makedirs(OUT, exist_ok=True)
    rays()
    ring()
    spark()
    scrap()
    glow()
    banner()
    print("pack fx: 6 images")


if __name__ == "__main__":
    main()
