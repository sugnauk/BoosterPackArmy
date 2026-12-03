#!/usr/bin/env python3
"""Pixel-art sprites for the enemy abilities' effects: one 8 x 8 atlas of 32 px cells, assets/gen/fx/abil_atlas.png,
drawn by shaders/fx_abil_*.gdshader through scripts/deck/ability_fx.gd (the cell indices are AbilityFx.F_*).

Most cells are white or grey (the effect tints them: smoke grey, fire through a hot ramp, sparks gold); things with
their own colours (an arrow, a rocket, a parachute) keep them. Hard pixel edges, fine pixels, eight shading tones each, dithered fades.
Usage: python3 tools/gen_ability_fx.py
"""
import math
import os

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "gen", "fx", "abil_atlas.png")
C = 32
GRID = 8
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
rng = np.random.default_rng(77)
PX = 1      # the sprites' pixel size in the cell: 1 = fine 16-bit-style detail (2 would be chunky 8-bit)
TONES = 8   # grey levels in a shaded sprite (the effect's colour ramp adds the rest)


def blank():
    return np.zeros((C, C, 4), dtype=np.float64)


def grid(px=1):
    """Cell coordinates (x, y) at a pixel size of px (2 = chunky 16 px art), centred, -1..1."""
    n = C // px
    y, x = np.mgrid[0:n, 0:n]
    return (x + 0.5) / n * 2 - 1, (y + 0.5) / n * 2 - 1


def up(a, px):
    return np.kron(a, np.ones((px, px, 1))) if a.ndim == 3 else np.kron(a, np.ones((px, px)))


def dither(alpha, px=1):
    n = alpha.shape[0]
    b = np.tile(BAYER, (n // 4 + 1, n // 4 + 1))[:n, :n]
    return (alpha > b).astype(np.float64)


def quant(v, steps):
    return np.floor(np.clip(v, 0, 0.999) * steps) / (steps - 1)



def mono(alpha, tone=None, px=None, steps=TONES, dith=True):
    px = PX if px is None else px
    """A grey sprite from an alpha field (and an optional tone field), at pixel size px."""
    a = dither(alpha) if dith else (alpha > 0.5).astype(np.float64)
    tone = np.ones_like(alpha) if tone is None else quant(tone, steps) * 0.62 + 0.38
    img = np.dstack([tone, tone, tone, a])
    return up(img, px)


def noise(n, scale, seed):
    r = np.random.default_rng(seed)
    g = r.random((scale + 2, scale + 2))
    ys = np.linspace(0, scale, n)
    xs = np.linspace(0, scale, n)
    x0 = np.floor(xs).astype(int)
    y0 = np.floor(ys).astype(int)
    fx = xs - x0
    fy = ys - y0
    a = g[np.ix_(y0, x0)]
    b = g[np.ix_(y0, x0 + 1)]
    c = g[np.ix_(y0 + 1, x0)]
    d = g[np.ix_(y0 + 1, x0 + 1)]
    fx = fx[None, :]
    fy = fy[:, None]
    return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy


def puff(seed, lumps=1):
    x, y = grid(PX)
    n = x.shape[0]
    a = np.zeros_like(x)
    r = np.random.default_rng(seed)
    centres = [(0, 0, 0.8)] if lumps == 1 else [(r.uniform(-0.35, 0.35), r.uniform(-0.3, 0.35), r.uniform(0.45, 0.6)) for _ in range(lumps)]
    for cx, cy, cr in centres:
        d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / cr
        a = np.maximum(a, np.clip(1.15 - d, 0, 1))
    a *= 0.75 + 0.5 * noise(n, 4, seed)
    tone = np.clip(1.0 - (y + 1) * 0.25 + (-x - y) * 0.15, 0, 1)  # lit from the upper left
    return mono(np.clip(a * 1.6, 0, 1), tone)


def soft_disc(px=None, edge=1.0, power=1.0):
    x, y = grid(PX if px is None else px)
    d = np.sqrt(x * x + y * y)
    return np.clip((1 - d) / edge, 0, 1) ** power


def flame():
    x, y = grid(PX)
    n = x.shape[0]
    yy = (y + 1) / 2  # 0 top .. 1 bottom
    w = 0.12 + 0.55 * np.sin(np.clip(yy, 0, 1) * math.pi * 0.9) ** 0.8
    a = np.clip(1 - np.abs(x) / np.maximum(w, 0.05), 0, 1) * np.clip(yy * 1.4, 0, 1)
    a *= 0.8 + 0.4 * noise(n, 5, 9)
    tone = np.clip(a * 1.3, 0, 1)
    return mono(np.clip(a * 1.5, 0, 1), tone)


def star(arms=4, px=None, length=1.0, width=0.18):
    px = PX if px is None else px
    x, y = grid(px)
    a = np.zeros_like(x)
    for k in range(arms):
        ang = k * math.pi / arms
        u = x * math.cos(ang) + y * math.sin(ang)
        v = -x * math.sin(ang) + y * math.cos(ang)
        arm = np.clip(1 - np.abs(v) / (width * (1 - np.abs(u) / length).clip(0.05, 1)), 0, 1) * (np.abs(u) < length)
        a = np.maximum(a, arm)
    a = np.maximum(a, np.clip((0.3 - np.sqrt(x * x + y * y)) / 0.3, 0, 1))
    return mono(np.clip(a * 1.4, 0, 1), np.clip(a, 0, 1), px=px)


def ring(px=1, r=0.8, w=0.12, soft=False):
    x, y = grid(px)
    d = np.sqrt(x * x + y * y)
    a = np.clip(1 - np.abs(d - r) / w, 0, 1)
    if soft:
        a = a ** 0.7
        return mono(a, None, px=px, dith=True)
    return mono(a, None, px=px, dith=False)


def crater():
    x, y = grid(PX)
    n = x.shape[0]
    d = np.sqrt(x * x + y * y) * (0.9 + 0.2 * noise(n, 5, 3))
    img = np.zeros((n, n, 4))
    pit = d < 0.55
    rim = (d >= 0.55) & (d < 0.8)
    spray = (d >= 0.8) & (d < 1.0) & (noise(n, 9, 4) > 0.55)
    img[pit] = [0.16, 0.12, 0.1, 1]
    img[(d < 0.3)] = [0.1, 0.08, 0.07, 1]
    img[rim] = [0.36, 0.28, 0.2, 1]
    img[rim & (y < -0.1)] = [0.5, 0.4, 0.3, 1]  # the lit lip
    img[spray] = [0.3, 0.24, 0.18, 1]
    return up(img, PX)


def scorch():
    x, y = grid(PX)
    n = x.shape[0]
    d = np.sqrt(x * x + y * y) * (0.75 + 0.5 * noise(n, 6, 5))
    a = np.clip(1.1 - d, 0, 1)
    img = np.zeros((n, n, 4))
    img[..., :3] = 0.08
    img[..., 3] = dither(np.clip(a * 1.5, 0, 1))
    return up(img, PX)


def pool():
    x, y = grid(PX)
    n = x.shape[0]
    d = np.sqrt(x * x + y * y) * (0.7 + 0.6 * noise(n, 5, 21))
    a = np.clip(1.0 - d, 0, 1)
    return mono(np.clip(a * 2.2, 0, 1), np.clip(a * 1.5, 0, 1))


def from_rows(rows, pal, px=2):
    """Pixel rows (one character per pixel, see PAL) at px screen pixels each, centred in a cell."""
    h = len(rows)
    w = max(len(r) for r in rows)
    img = np.zeros((h, w, 4))
    for yy, r in enumerate(rows):
        for xx, ch in enumerate(r):
            if ch in pal:
                img[yy, xx] = list(np.array(pal[ch]) / 255.0)
    big = up(img, px)
    cell = np.zeros((C, C, 4))
    oy = (C - big.shape[0]) // 2
    ox = (C - big.shape[1]) // 2
    cell[oy:oy + big.shape[0], ox:ox + big.shape[1]] = big
    return cell


PAL = {
    "b": (120, 82, 46, 255), "B": (82, 54, 30, 255), "s": (205, 210, 220, 255), "S": (140, 146, 160, 255), "w": (240, 236, 226, 255),
    "r": (196, 52, 40, 255), "R": (130, 30, 26, 255), "k": (40, 38, 42, 255), "K": (24, 22, 26, 255), "g": (120, 126, 112, 255),
    "G": (80, 86, 74, 255), "y": (236, 196, 80, 255), "o": (220, 120, 40, 255), "l": (110, 168, 70, 255), "L": (70, 120, 50, 255),
    "c": (200, 160, 90, 255), "C": (150, 110, 60, 255), "x": (60, 64, 70, 255), "f": (255, 180, 60, 255), "e": (170, 170, 176, 255),
}
ARROW = ["w.          ",
         "ww.bbbbbbbbsS",
         "w.          "]
ARROW = ["w            ",
         "wwbbbbbbbbbsS",
         "w            "]
SPEAR = ["             ",
         "BbbbbbbbbbbsSs",
         "              "]
BOLT = ["w      ",
        "wbbbbsS",
        "w      "]
AXE = ["   SS ",
       "  sssS",
       "bbbbsS",
       "   sS ",
       "    S "]
ROCKET = [" x       ",
          "xxggggggre",
          " x       "]
BALL = [" kk ",
        "kxxk",
        "kxkK",
        " KK "]
GRENADE = ["   GG",
           "bbbGGG",
           "   GG"]
LEAF = ["  lL",
        " llL",
        "lll ",
        "Ll  "]
SPLINTER = ["cc   ",
            " cCc ",
            "   cC"]
ROCK = [" gg ",
        "ggGG",
        "gGGG",
        " GG "]
CLOD = [" bb",
        "bBB",
        " B "]
DRONE = ["e  e  e",
         "xxxxxxx",
         "  kxk  ",
         "   y   "]
PARA = ["   wwwwww   ",
        "  wwwwwwww  ",
        " wwwwwwwwww ",
        " w  w  w  w ",
        "  w  ww  w  ",
        "   w ww w   ",
        "    wGGw    ",
        "     GG     ",
        "     GG     ",
        "     GG     ",
        "     g g    "]
PENNANT = ["brrr ",
           "brrrr",
           "brr  ",
           "b    ",
           "b    ",
           "b    "]
STAKE = ["  c ",
         "  c ",
         " cC ",
         " cC ",
         " cC ",
         " CB "]
CASING = ["yy",
          "yo"]
SHELL = [" ss ",
         " ss ",
         "ssss",
         "SSSS",
         "SSSS",
         " SS ",
         " xx "]


def tracer():
    x, y = grid(1)
    a = np.clip(1 - np.abs(y) / 0.25, 0, 1) * np.clip(1 - (np.abs(x) - 0.4) / 0.6, 0, 1)
    core = np.clip(1 - np.abs(y) / 0.1, 0, 1)
    return mono(np.clip(a * 1.6, 0, 1), np.clip(core + 0.4, 0, 1), px=1)


def beam():
    x, y = grid(1)
    a = np.clip(1 - np.abs(y) / 0.9, 0, 1) ** 0.8
    tone = np.clip(1 - np.abs(y) / 0.35, 0, 1)
    return mono(np.clip(a * 1.3, 0, 1), np.clip(tone + 0.3, 0, 1), px=1)


def brush():
    x, y = grid(PX)
    n = x.shape[0]
    taper = np.clip(1 - np.abs(x) ** 3, 0, 1) * 0.55
    nz = noise(n, 8, 31)
    a = (np.abs(y + 0.1 * np.sin(x * 3)) < taper * (0.7 + 0.5 * nz)).astype(float)
    img = np.zeros((n, n, 4))
    img[..., :3] = 0.06
    img[..., 3] = a
    return up(img, PX)


def shaft():
    x, y = grid(1)
    a = np.clip(1 - np.abs(x) / 0.55, 0, 1) * np.clip((y + 1) / 2 * 1.2, 0, 1)
    return mono(np.clip(a * 1.2, 0, 1), None, px=1)


def hexcell():
    x, y = grid(1)
    ang = np.arctan2(y, x)
    r = np.sqrt(x * x + y * y)
    hexr = np.cos(math.pi / 6) / np.cos((ang % (math.pi / 3)) - math.pi / 6)
    d = r / (0.85 * hexr)
    a = np.clip(1 - np.abs(d - 0.9) / 0.12, 0, 1) + np.clip(0.9 - d, 0, 1) * 0.25
    return mono(np.clip(a, 0, 1), np.clip(a, 0, 1), px=1)


def shard():
    x, y = grid(PX)
    a = ((y > -0.8) & (y < 0.8) & (np.abs(x) < (0.8 - y) * 0.35)).astype(float)
    return mono(a, np.clip(0.6 - x, 0, 1), dith=False)


def cross():
    x, y = grid(PX)
    a = (((np.abs(x) < 0.25) & (np.abs(y) < 0.8)) | ((np.abs(y) < 0.25) & (np.abs(x) < 0.8))).astype(float)
    return mono(a, None, dith=False)


def wisp():
    x, y = grid(PX)
    d = np.sqrt(x * x * 2.5 + (y * 0.8) ** 2)
    return mono(np.clip((1 - d) * 1.4, 0, 1), np.clip(1 - d, 0, 1))


def disc():
    x, y = grid(PX)
    return mono((np.sqrt(x * x + y * y) < 0.85).astype(float), None, dith=False)


def gas(seed):
    x, y = grid(PX)
    n = x.shape[0]
    d = np.sqrt(x * x + y * y)
    a = np.clip(1.1 - d, 0, 1) * (0.5 + 0.9 * noise(n, 6, seed))
    return mono(np.clip(a * 1.3, 0, 1), np.clip(1 - (y + 1) * 0.3, 0, 1))


def arc_bolt():
    n = C // 1
    img = np.zeros((n, n))
    r = np.random.default_rng(5)
    yv = n // 2
    for xx in range(n):
        yv = int(np.clip(yv + r.integers(-2, 3), 6, n - 7))
        img[yv - 1:yv + 2, xx] = 1.0
        if r.random() < 0.08:
            for k in range(6):
                yy = int(np.clip(yv + (k + 1) * (1 if r.random() < 0.5 else -1), 0, n - 1))
                img[yy, min(n - 1, xx + k)] = 1.0
    return mono(img, None, px=1, dith=False)


def reticle():
    x, y = grid(1)
    d = np.sqrt(x * x + y * y)
    a = (np.abs(d - 0.75) < 0.07) | ((np.abs(x) < 0.05) & (np.abs(y) > 0.35)) | ((np.abs(y) < 0.05) & (np.abs(x) > 0.35))
    a = a & ~((np.abs(x) < 0.25) & (np.abs(y) < 0.25) & (d > 0.2))
    return mono(a.astype(float), None, px=1, dith=False)


def fireball():
    x, y = grid(PX)
    n = x.shape[0]
    d = np.sqrt(x * x + y * y) * (0.8 + 0.4 * noise(n, 6, 13))
    a = np.clip(1.05 - d, 0, 1)
    return mono(np.clip(a * 2.0, 0, 1), np.clip(1.2 - d * 1.2, 0, 1))


def burst():
    return star(arms=8, px=None, length=0.95, width=0.13)


def bubble():
    x, y = grid(PX)
    d = np.sqrt(x * x + y * y)
    a = (d < 0.7).astype(float)
    tone = np.where((x + 0.25) ** 2 + (y + 0.25) ** 2 < 0.06, 1.0, 0.55)
    return mono(a, tone, dith=False)


CELLS = [
    lambda: puff(1), lambda: puff(2, 3), flame, lambda: star(4), lambda: mono(soft_disc(None, 1.0, 1.5), None),
    lambda: ring(1, 0.8, 0.1), crater, scorch,
    lambda: from_rows(ROCK, PAL, 6), lambda: from_rows(CLOD, PAL, 6), lambda: from_rows(ARROW, PAL, 2), lambda: from_rows(SPEAR, PAL, 2),
    lambda: from_rows(BOLT, PAL, 2), lambda: from_rows(AXE, PAL, 4), tracer, lambda: from_rows(ROCKET, PAL, 2),
    lambda: from_rows(BALL, PAL, 6), lambda: from_rows(GRENADE, PAL, 4), lambda: from_rows(LEAF, PAL, 6), lambda: from_rows(SPLINTER, PAL, 5),
    hexcell, shard, cross, wisp,
    lambda: from_rows(DRONE, PAL, 4), lambda: from_rows(PARA, PAL, 2), disc, beam,
    brush, lambda: from_rows(PENNANT, PAL, 4), shaft, lambda: star(4, 1, 1.0, 0.08),
    pool, lambda: gas(41), lambda: ring(2, 0.7, 0.3, soft=True), arc_bolt,
    reticle, fireball, lambda: from_rows(SHELL, PAL, 4), lambda: from_rows(STAKE, PAL, 4),
    lambda: from_rows(CASING, PAL, 8), bubble, burst, lambda: puff(3, 4),
]


def main():
    atlas = np.zeros((C * GRID, C * GRID, 4))
    for k, f in enumerate(CELLS):
        cell = f()
        assert cell.shape == (C, C, 4), (k, cell.shape)
        gx, gy = k % GRID, k // GRID
        atlas[gy * C:(gy + 1) * C, gx * C:(gx + 1) * C] = cell
    img = Image.fromarray((np.clip(atlas, 0, 1) * 255).astype(np.uint8), "RGBA")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT)
    print("wrote", os.path.normpath(OUT), "with", len(CELLS), "cells")


if __name__ == "__main__":
    main()
