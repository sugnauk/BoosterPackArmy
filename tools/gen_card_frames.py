#!/usr/bin/env python3
"""The trading-card frames of the deckbuilder (scripts/deck/deck_card_view.gd): four card designs, each copied from one
of the user's reference sheets (design/cards/ref_46..49.png), each in seven rarities, plus a card back per design.

  vintage  (ref_49, ages 1-3)  worn cream card stock, a coloured border, a pennant badge, a swooping name banner, an OVR
                               medallion in laurels, a five-column stat table and rarity stars
  royal    (ref_47, ages 4-5)  a gold-trimmed metal / crystal frame, a crest, laurels, a long name plate, three stat bars
                               and an emblem box (a star in laurels) holding the troop count, a gem at the bottom
  neon     (ref_46, ages 6-8)  a chamfered tech frame with a glowing edge, a rarity-diamonds tab, the name on the art's
                               lower edge, four long segmented stat bars, a notch in the right side
  crystal  (ref_48, age 9)     a faceted crystal frame, a gem / crown on top, a hex name plate, a 2x3 grid of slanted stat
                               slots, laurels at the panel's corners, a diamond at the bottom tip

Out: assets/gen/cards2/<design>_<rarity>.png and <design>_back.png (120x168: the card's 60x84 layout units at 2 px
each; the art window is transparent), and data/deck/card_layout.json: where the game draws the art, name, bars, numbers
and badges on each design (DeckCardView reads it).
Usage: python3 tools/gen_card_frames.py   (then godot --headless --import)
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "gen", "cards2")
S = 2                      # pixels per layout unit (crisp pixel art: 1-px outlines, hard colour bands)
W, H = 60 * S, 84 * S
RAR = ["common", "uncommon", "rare", "epic", "legendary", "mythic", "secret"]
DESIGNS = ["vintage", "royal", "neon", "crystal"]
GOLD = {"hi": (255, 246, 190), "mid": (226, 172, 56), "lo": (110, 64, 10), "acc": (255, 214, 90)}
SILVER = {"hi": (255, 255, 255), "mid": (185, 192, 206), "lo": (80, 86, 100), "acc": (225, 232, 245)}
INK = (14, 12, 18)


def mat(hi, mid, lo, acc=None):
    return {"hi": hi, "mid": mid, "lo": lo, "acc": acc or hi}


# the material of each rarity, per design (from the reference sheets)
MATS = {
    "neon": [mat((240, 243, 248), (150, 156, 168), (58, 62, 72)), mat((170, 255, 160), (40, 190, 70), (10, 62, 28), (90, 255, 110)),
             mat((190, 240, 255), (50, 160, 240), (12, 42, 105), (80, 230, 255)), mat((230, 180, 255), (150, 70, 235), (45, 14, 92), (200, 120, 255)),
             GOLD, mat((255, 150, 150), (215, 30, 45), (72, 4, 14), (255, 80, 90)), mat((255, 255, 255), (190, 210, 240), (80, 90, 130), (230, 245, 255))],
    "royal": [mat((235, 238, 244), (140, 146, 158), (48, 52, 62)), mat((180, 255, 170), (50, 170, 80), (12, 60, 30)),
              mat((180, 220, 255), (60, 110, 230), (14, 30, 100), (120, 180, 255)), mat((225, 180, 255), (130, 60, 220), (40, 12, 90), (190, 130, 255)),
              GOLD, mat((255, 120, 120), (200, 20, 35), (70, 4, 12), (255, 70, 80)), mat((255, 255, 255), (200, 205, 240), (90, 90, 140), (240, 240, 255))],
    "crystal": [mat((255, 220, 180), (180, 120, 70), (70, 40, 20)), mat((255, 255, 255), (175, 182, 196), (70, 76, 92)),
                mat((180, 220, 255), (60, 120, 220), (14, 30, 90), (130, 190, 255)), mat((225, 180, 255), (140, 70, 230), (40, 12, 90), (200, 140, 255)),
                GOLD, mat((255, 130, 130), (210, 30, 40), (70, 4, 12), (255, 80, 90)), mat((255, 255, 255), (205, 225, 250), (110, 130, 180), (240, 250, 255))],
    # vintage: the border / banner ink colour per rarity
    "vintage": [mat((200, 200, 200), (118, 118, 122), (60, 60, 64)), mat((120, 200, 130), (36, 112, 62), (16, 56, 30)),
                mat((120, 170, 240), (34, 86, 172), (14, 40, 92)), mat((200, 140, 240), (108, 48, 160), (52, 20, 84)),
                mat((255, 230, 140), (205, 150, 40), (110, 70, 10)), mat((240, 110, 100), (160, 30, 36), (80, 10, 14)),
                mat((255, 255, 255), (170, 160, 220), (80, 70, 130))],
}
PRISM = [(255, 140, 200), (140, 210, 255), (170, 255, 180), (255, 240, 150), (205, 160, 255)]


def u(*v):
    return [x * S for x in v]


def cham(x0, y0, x1, y1, c):
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def mask(polys, holes=()):
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        d.polygon([(x * S, y * S) for x, y in p], fill=255)
    for p in holes:
        d.polygon([(x * S, y * S) for x, y in p], fill=0)
    return np.asarray(im) > 127


def ellipse_mask(cx, cy, r):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).ellipse(u(cx - r, cy - r, cx + r, cy + r), fill=255)
    return np.asarray(im) > 127


def shift(m, dx, dy):
    o = np.zeros_like(m)
    ys = slice(max(0, dy), H + min(0, dy))
    yd = slice(max(0, -dy), H + min(0, -dy))
    xs = slice(max(0, dx), W + min(0, dx))
    xd = slice(max(0, -dx), W + min(0, -dx))
    o[ys, xs] = m[yd, xd]
    return o


def lerp(a, b, t):
    return np.array(a, np.float32) * (1 - t) + np.array(b, np.float32) * t


def shade_metal(img, m, M, rng, seed=0):
    """Brushed metal: bright and dark bands across the height, fine horizontal streaks."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = 0.5 + 0.5 * np.sin(yy / H * 7.0 + xx / W * 2.2 + seed)
    streak = np.random.default_rng(seed + 3).random(H).astype(np.float32)[:, None] * 0.18
    t = np.clip(t * 0.85 + streak, 0, 1)
    lo, mid, hi = (np.array(M[k], np.float32) for k in ("lo", "mid", "hi"))
    col = np.where((t < 0.5)[..., None], lo + (mid - lo) * (t[..., None] * 2), mid + (hi - mid) * ((t[..., None] - 0.5) * 2))
    img[m] = col[m].astype(np.uint8)


def shade_crystal(img, m, M, seed, prism=False, step_u=7):
    """Faceted crystal: random triangles, each a flat shade (a prism adds rainbow tints)."""
    r = np.random.default_rng(seed)
    facet = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(facet)
    step = int(step_u * S)
    pts = {}
    for gy in range(-1, H // step + 2):
        for gx in range(-1, W // step + 2):
            pts[(gx, gy)] = (gx * step + r.integers(-step // 3, step // 3), gy * step + r.integers(-step // 3, step // 3))
    shades = [M["lo"], M["mid"], M["mid"], M["hi"], M["acc"]]
    rainbow = [(255, 150, 200), (150, 220, 255), (190, 255, 190), (255, 240, 160), (210, 170, 255)]
    for gy in range(-1, H // step + 1):
        for gx in range(-1, W // step + 1):
            a, b, c, e = pts[(gx, gy)], pts[(gx + 1, gy)], pts[(gx, gy + 1)], pts[(gx + 1, gy + 1)]
            for tri in ((a, b, c), (b, e, c)):
                base = shades[r.integers(0, len(shades))]
                if prism and r.random() < 0.45:
                    base = tuple(int(0.55 * x + 0.45 * y) for x, y in zip(base, rainbow[r.integers(0, len(rainbow))]))
                d.polygon(tri, fill=base)
    fa = np.asarray(facet)
    img[m] = fa[m]


def px(w):
    """A width given for the old 4-px scale, in pixels now (at least one)."""
    return max(1, int(round(w * S / 4.0)))


def bevel(img, m, light=1.35, dark=0.55, w=2):
    w = px(w)
    """Light from the top left: a highlight along the upper-left inner edge, a shadow along the lower-right."""
    top = m & ~shift(m, w, w)
    bot = m & ~shift(m, -w, -w)
    f = img.astype(np.float32)
    f[top] = np.minimum(255, f[top] * light + 25)
    f[bot] = f[bot] * dark
    img[:] = f.astype(np.uint8)


def outline(img, alpha, m, col=INK, w=2):
    w = px(w)
    grown = m.copy()
    for dx in range(-w, w + 1):
        for dy in range(-w, w + 1):
            if abs(dx) + abs(dy) <= w:
                grown |= shift(m, dx, dy)
    ring = grown & ~m
    img[ring] = col
    alpha[ring] = 255


def paint(img, alpha, m, M, kind, seed, rng):
    if kind == "metal":
        shade_metal(img, m, M, rng, seed)
    else:
        shade_crystal(img, m, M, seed, prism=(kind == "prism"))
    alpha[m] = 255
    bevel(img, m)


def diamond(cx, cy, r):
    return [(cx, cy - r), (cx + r * 0.75, cy), (cx, cy + r), (cx - r * 0.75, cy)]


def star(cx, cy, r, n=4, inner=0.38):
    pts = []
    for k in range(n * 2):
        a = -math.pi / 2 + k * math.pi / n
        rr = r if k % 2 == 0 else r * inner
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


def gem(img, alpha, poly, col, seed):
    m = mask([poly])
    G = {"hi": tuple(min(255, int(c * 1.5 + 60)) for c in col), "mid": col, "lo": tuple(int(c * 0.35) for c in col),
         "acc": tuple(min(255, int(c * 1.2 + 30)) for c in col)}
    outline(img, alpha, m)
    shade_crystal(img, m, G, seed)
    alpha[m] = 255
    bevel(img, m, 1.5, 0.6)


def leaf(cx, cy, ang, ln, wd):
    """A pointed leaf (a lens) centred at cx, cy, pointing along ang."""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for k in range(12):
        t = k / 11.0
        a = (t - 0.5) * ln
        w = math.sin(t * math.pi) * wd * 0.5
        pts.append((cx + ca * a - sa * w, cy + sa * a + ca * w))
    for k in range(12):
        t = 1 - k / 11.0
        a = (t - 0.5) * ln
        w = -math.sin(t * math.pi) * wd * 0.5
        pts.append((cx + ca * a - sa * w, cy + sa * a + ca * w))
    return pts


def laurel(img, alpha, side, metal, seed):
    """A laurel branch climbing beside the art window's lower corner (side -1 left, 1 right): a curved stem with
    leaves alternating out and in."""
    leaves = []
    stem = []
    n = 7
    for k in range(n + 1):
        t = k / n
        a = math.radians(100 - t * 55)          # the arc bends in towards the art as it rises
        x = 30 + side * (24.0 + math.cos(a) * 6.0 * -1 + 3.5)
        y = 52 - math.sin(a) * 22.0 * t - t * 2
        stem.append((x, y))
    for k in range(1, n + 1):
        (x0, y0), (x1, y1) = stem[k - 1], stem[k]
        d = math.atan2(y1 - y0, x1 - x0)
        for out in (1, -1):
            off = d + out * side * 0.75
            ln = 3.4 - k * 0.12
            leaves.append(leaf(x1 + math.cos(off) * ln * 0.5, y1 + math.sin(off) * ln * 0.5, off, ln, 1.45))
    top = stem[-1]
    leaves.append(leaf(top[0], top[1] - 1.3, -math.pi / 2 + side * 0.15, 3.0, 1.4))
    sm = []
    for (x0, y0), (x1, y1) in zip(stem, stem[1:]):
        sm.append([(x0 - 0.35, y0), (x0 + 0.35, y0), (x1 + 0.35, y1), (x1 - 0.35, y1)])
    lm = mask(leaves + sm)
    outline(img, alpha, lm, w=1)
    shade_metal(img, lm, metal, None, seed)
    alpha[lm] = 255
    bevel(img, lm, 1.5, 0.6, 1)


def branch(img, alpha, p0, p1, bend, metal, seed, ln=3.0, n=7, wd=1.4):
    """A laurel branch from p0 (the stem's foot) to p1 (its tip), bowed sideways by bend, leaves alternating."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    pts = []
    for k in range(n + 1):
        t = k / n
        b = math.sin(t * math.pi) * bend
        pts.append((x0 + dx * t + nx * b, y0 + dy * t + ny * b))
    leaves, stem = [], []
    for k in range(1, n + 1):
        (ax, ay), (bx, by) = pts[k - 1], pts[k]
        d = math.atan2(by - ay, bx - ax)
        l2 = ln * (1.0 - 0.35 * k / n)
        for out in (1, -1):
            off = d + out * 0.8
            leaves.append(leaf(bx + math.cos(off) * l2 * 0.5, by + math.sin(off) * l2 * 0.5, off, l2, wd))
        stem.append([(ax - 0.3, ay - 0.3), (ax + 0.3, ay + 0.3), (bx + 0.3, by + 0.3), (bx - 0.3, by - 0.3)])
    tx, ty = pts[-1]
    d = math.atan2(ty - pts[-2][1], tx - pts[-2][0])
    leaves.append(leaf(tx + math.cos(d) * ln * 0.45, ty + math.sin(d) * ln * 0.45, d, ln * 0.9, wd))
    lm = mask(leaves + stem)
    outline(img, alpha, lm, w=1)
    shade_metal(img, lm, metal, None, seed)
    alpha[lm] = 255
    bevel(img, lm, 1.5, 0.6, 1)


def wreath(img, alpha, cx, cy, r, metal, seed, n=6):
    """Two laurel branches curving up round a medallion from the bottom, leaves following the circle."""
    leaves, stem = [], []
    for side in (-1, 1):
        prev = None
        for k in range(n + 1):
            a = math.radians(90 + side * (20 + 135 * k / n))
            x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
            if prev is not None:
                stem.append([(prev[0] - 0.25, prev[1] - 0.25), (prev[0] + 0.25, prev[1] + 0.25), (x + 0.25, y + 0.25), (x - 0.25, y - 0.25)])
                tang = math.atan2(y - prev[1], x - prev[0])
                ln = r * 0.5 * (1.0 - 0.3 * k / n)
                for out in (1, -1):
                    off = tang + out * 0.7
                    leaves.append(leaf(x + math.cos(off) * ln * 0.5, y + math.sin(off) * ln * 0.5, off, ln, ln * 0.45))
            prev = (x, y)
    lm = mask(leaves + stem)
    outline(img, alpha, lm, w=1)
    shade_metal(img, lm, metal, None, seed)
    alpha[lm] = 255
    bevel(img, lm, 1.5, 0.6, 1)


def icon(img, alpha, kind, x, y, col, sc=1.0):
    """Stat-row icons in a 4x4-unit box at x, y (times sc): sword, swords, shield, heart, crosshair, chevrons, wing, fist."""
    P = lambda pts: [(x + px * sc, y + py * sc) for px, py in pts]
    polys = []
    if kind in ("sword", "swords"):
        polys += [P([(0.2, 3.2), (3.0, 0.4), (3.6, 1.0), (0.8, 3.8)]), P([(0.3, 2.2), (1.8, 3.7), (1.4, 4.1), (-0.1, 2.6)])]
        if kind == "swords":
            polys += [P([(3.8, 3.2), (1.0, 0.4), (0.4, 1.0), (3.2, 3.8)]), P([(3.7, 2.2), (2.2, 3.7), (2.6, 4.1), (4.1, 2.6)])]
    elif kind == "shield":
        polys.append(P([(0.3, 0.4), (3.7, 0.4), (3.7, 2.0), (2.0, 4.0), (0.3, 2.0)]))
    elif kind == "heart":
        polys.append(P([(1.75, 3.9), (0.1, 2.0), (0.2, 0.8), (1.0, 0.4), (1.75, 1.1), (2.5, 0.4), (3.3, 0.8), (3.4, 2.0)]))
    elif kind == "chevrons":
        polys += [P([(-0.1, 0.4), (0.7, 0.4), (2.0, 2.1), (0.7, 3.8), (-0.1, 3.8), (1.2, 2.1)]),
                  P([(1.6, 0.4), (2.4, 0.4), (3.7, 2.1), (2.4, 3.8), (1.6, 3.8), (2.9, 2.1)])]
    elif kind == "wing":
        polys += [P([(0.0, 1.0), (4.0, 0.2), (3.2, 1.2)]), P([(0.4, 2.1), (3.8, 1.6), (3.0, 2.6)]), P([(0.8, 3.2), (3.4, 3.0), (2.6, 3.9)])]
    elif kind == "fist":
        polys += [P([(0.4, 1.6), (1.2, 0.4), (2.6, 0.4), (3.6, 1.2), (3.6, 3.0), (2.6, 3.9), (1.0, 3.9), (0.4, 3.0)])]
    elif kind == "crosshair":
        m = ellipse_mask(x + 1.75 * sc, y + 2.1 * sc, 1.7 * sc) & ~ellipse_mask(x + 1.75 * sc, y + 2.1 * sc, 1.1 * sc)
        m |= mask([P([(1.55, 0.0), (1.95, 0.0), (1.95, 4.2), (1.55, 4.2)]), P([(-0.2, 1.9), (3.7, 1.9), (3.7, 2.3), (-0.2, 2.3)])])
        img[m] = col
        alpha[m] = 255
        return
    m = mask(polys)
    img[m] = col
    alpha[m] = 255


def glow(img, alpha, m, col, radius=6, k=0.9):
    """A neon edge, pixel style: two hard rings round the mask (bright, then half-bright), on the card only."""
    on = alpha > 0
    r1 = m.copy()
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        r1 |= shift(m, dx, dy)
    r2 = r1.copy()
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        r2 |= shift(r1, dx, dy)
    c = np.array(col, np.float32)
    f = img.astype(np.float32)
    ring1 = r1 & ~m & on
    ring2 = r2 & ~r1 & on
    f[ring1] = f[ring1] * (1 - k * 0.8) + c * k * 0.8
    f[ring2] = f[ring2] * (1 - k * 0.4) + c * k * 0.4
    img[:] = np.clip(f, 0, 255).astype(np.uint8)


def grain(img, m, base, amp, seed):
    """Paper / leather stock, pixel style: blotches in three flat tones with a checker dither between them."""
    r = np.random.default_rng(seed)
    big = np.asarray(Image.fromarray(((r.random((H // 6, W // 6)) * 255)).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255.0
    yy, xx = np.mgrid[0:H, 0:W]
    chk = ((xx + yy) % 2).astype(np.float32)
    lvl = np.floor(np.clip(big * 3.0 + (chk - 0.5) * 0.5, 0, 2.99))
    b = np.array(base, np.float32)
    tones = np.stack([b * 0.9, b * 0.97, np.minimum(255, b * 1.04)])
    out = tones[lvl.astype(int)]
    img[m] = out.astype(np.uint8)[m]


def prism_tint(img, m, seed, k=0.35):
    """Rainbow bands across a mask (secret cards)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (xx * 0.6 + yy) / 40.0 + seed
    pal = np.array(PRISM, np.float32)
    i = (np.floor(t) % len(PRISM)).astype(int)
    f = img.astype(np.float32)
    f[m] = f[m] * (1 - k) + pal[i][m] * k
    img[:] = f.astype(np.uint8)


def dark_panel(img, alpha, m, edge, seed=9, base=(16, 15, 22)):
    tex = (np.random.default_rng(seed).random((H, W)) * 9).astype(np.int32)
    b = np.stack([base[0] + tex, base[1] + tex, base[2] + tex], -1).clip(0, 255).astype(np.uint8)
    img[m] = b[m]
    alpha[m] = 255
    if edge is not None:
        outline(img, alpha, m, edge, 1)


def bar_slots(img, x0, x1, y, h, segs=5, slant=0.6, col=(34, 33, 44)):
    sw = (x1 - x0) / segs
    polys = [[(x0 + i * sw + slant, y), (x0 + (i + 1) * sw - 0.25, y), (x0 + (i + 1) * sw - slant - 0.25, y + h), (x0 + i * sw, y + h)] for i in range(segs)]
    sm = mask(polys)
    img[sm] = col
    top = sm & ~shift(sm, 0, 2)
    img[top] = tuple(min(255, c + 26) for c in col)


def win_hole(img, alpha, poly, edge=INK):
    wm = mask([poly])
    img[wm] = 0
    alpha[wm] = 0
    e = shift(wm, 0, 0) & ~(shift(wm, 2, 0) & shift(wm, -2, 0) & shift(wm, 0, 2) & shift(wm, 0, -2))
    img[e] = edge
    alpha[e] = 255
    return wm


def new():
    return np.zeros((H, W, 3), np.uint8), np.zeros((H, W), np.uint8)


def done(img, alpha, colors=40):
    """Hard alpha and a small palette, so the frame reads as pixel art when scaled up with nearest filtering."""
    rgb = Image.fromarray(img, "RGB").quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    a = np.where(alpha > 127, 255, 0).astype(np.uint8)
    return Image.fromarray(np.dstack([np.asarray(rgb), a]), "RGBA")


def rnd_rect(x0, y0, x1, y1, r, n=5):
    """A rounded rectangle as a polygon (card units)."""
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def hexbar(x0, y0, x1, y1, p):
    ym = (y0 + y1) / 2
    return [(x0, ym), (x0 + p, y0), (x1 - p, y0), (x1, ym), (x1 - p, y1), (x0 + p, y1)]


def rgem(i, M):
    """The gem colour of a rarity."""
    return [(200, 205, 215), (60, 220, 90), (60, 170, 255), (180, 90, 255), (255, 200, 60), (235, 40, 55), (225, 240, 255)][i]


# Every design shows the same stats, in the same order, with the same icons: attack, health, range, speed (bars and
# numbers drawn by the game), plus the troop count.
STATS = ["atk", "hp", "rng", "spd"]
ICON = {"atk": "sword", "hp": "shield", "rng": "crosshair", "spd": "chevrons"}


def stat_rows(ys, icon_x, bar, num, sc=0.95):
    """Stat rows at the given tops: icon [x, y, scale], bar [x0, y, x1, h, segments, slant], number [x, y, w, h]."""
    out = []
    for k, y in zip(STATS, ys):
        out.append({"k": k, "icon": [icon_x, y - 0.6, sc], "bar": [bar[0], y, bar[1], bar[2], bar[3], bar[4]],
                    "num": [num[0], y + num[1], num[2], num[3]]})
    return out


def paint_stats(img, alpha, L, slot_col, icon_col):
    for e in L["stats"]:
        x0, y, x1, h, segs, slant = e["bar"]
        bar_slots(img, x0, x1, y, h, segs, slant, slot_col)
        ix, iy, sc = e["icon"]
        icon(img, alpha, ICON[e["k"]], ix, iy, icon_col, sc)


# The stat block is the same on every design, in the same place: four rows (icon, segmented bar, number) on the left
# and the troop count in a medallion on the right. Only its materials follow the design.
STAT_BLOCK = stat_rows([57.2, 62.8, 68.4, 74.0], 7.0, [12.6, 30.0, 3.0, 5, 0.6], [30.6, -0.8, 8.2, 4.6])
MED = (48.4, 67.0, 5.6)
TROOPS = {"r": [MED[0] - 5.0, MED[1] - 2.8, 10.0, 5.6], "fs": 4.0}


def stat_block(img, alpha, slot_col, icon_col, ring, laurel=None, disc=(20, 18, 26), div=None, seed=0):
    paint_stats(img, alpha, {"stats": STAT_BLOCK}, slot_col, icon_col)
    if div is not None:
        dm = mask([[(39.4, 56.6), (39.9, 56.6), (39.9, 77.8), (39.4, 77.8)]])
        img[dm] = div
        alpha[dm] = 255
    cx, cy, rr = MED
    if laurel is not None:
        wreath(img, alpha, cx, cy + 0.5, rr + 0.8, laurel, seed + 2, 5)
    rm = ellipse_mask(cx, cy, rr) & ~ellipse_mask(cx, cy, rr - 1.1)
    dk = ellipse_mask(cx, cy, rr - 1.1)
    outline(img, alpha, ellipse_mask(cx, cy, rr), w=1)
    img[dk] = disc
    shade_metal(img, rm, ring, None, seed + 4)
    alpha[rm | dk] = 255
    bevel(img, rm, 1.4, 0.6, 1)


# --------------------------------------------------------------------------------------------------------------------
# NEON (ref_46): a chamfered tech frame with a glowing edge
NEON = {
    "win": [4.5, 4.5, 51, 46], "name": {"r": [7, 45.6, 38, 4.4], "fs": 3.4, "col": [1, 1, 1], "align": "left", "rot": 0},
    "troops": TROOPS, "stats": STAT_BLOCK,
    "cat": [49.0, 2.0, 7.0], "tactic": None,
}


def neon(i, r):
    M = MATS["neon"][i]
    img, alpha = new()
    outer = [(0.5, 9.5), (9.5, 0.5), (55.5, 0.5), (59.5, 4.5), (59.5, 49), (57.5, 51), (57.5, 55), (59.5, 57), (59.5, 79.5),
             (55.5, 83.5), (4.5, 83.5), (0.5, 79.5)]
    om = mask([outer])
    outline(img, alpha, om)
    if i >= 4:
        shade_crystal(img, om, M, i * 13, prism=(i != 5), step_u=5)
    else:
        shade_metal(img, om, M, None, i * 5 + 1)
    alpha[om] = 255
    if i >= 6:
        prism_tint(img, om, 2, 0.45)
    bevel(img, om, 1.4, 0.55, 3)
    # the inner tech trim: a thin bright line inset from the edge
    inner = [(2.6, 10.2), (10.2, 2.6), (54.8, 2.6), (57.4, 5.2), (57.4, 80.0), (54.8, 81.4), (5.2, 81.4), (2.6, 78.8)]
    tm = mask([inner]) & ~mask([[(x + (0.5 if x < 30 else -0.5), y + (0.5 if y < 42 else -0.5)) for x, y in inner]])
    img[tm] = M["acc"]
    # the art window, with its lower right corner cut like the reference
    wx, wy, ww, wh = NEON["win"]
    win = [(wx, wy + 5), (wx + 5, wy), (wx + ww, wy), (wx + ww, wy + wh - 4), (wx + ww - 4, wy + wh), (wx, wy + wh)]
    # the panel
    pm = mask([[(4.5, 53.0), (51.5, 53.0), (55.5, 57.0), (55.5, 79.5), (8.5, 79.5), (4.5, 75.5)]])
    dark_panel(img, alpha, pm, M["acc"])
    stat_block(img, alpha, (34, 33, 44), M["hi"], {"hi": M["hi"], "mid": M["acc"], "lo": M["lo"]}, GOLD if i in (4, 5) else (SILVER if i == 6 else None), div=M["mid"], seed=i)
    glow(img, alpha, om & ~shift(om, 3, 3) | om & ~shift(om, -3, -3), M["acc"], 5, 0.8)
    # the rarity tab, top left: diamonds
    tab = mask([[(9.5, 0.5), (24.0, 0.5), (20.0, 6.5), (3.5, 6.5)]])
    img[tab] = (16, 15, 22)
    alpha[tab] = 255
    outline(img, alpha, tab, M["acc"], 1)
    n = min(5, i + 1)
    for k in range(n):
        gem(img, alpha, diamond(8.6 + k * 2.6, 3.5, 2.0), rgem(i, M), i * 7 + k)
    # the name strip on the art's lower edge (drawn after the window so it overlaps the art)
    win_hole(img, alpha, win)
    sm = mask([[(wx, 45.2), (wx + ww - 1.0, 45.2), (wx + ww - 5.0, 50.4), (wx, 50.4)]])
    f = img.astype(np.float32)
    img[sm] = (10, 10, 16)
    alpha[sm] = 200
    line = sm & ~shift(sm, 0, 1)
    img[line] = M["acc"]
    alpha[line] = 255
    # the category socket, top right
    sk = mask([[(48.0, 1.5), (56.5, 1.5), (56.5, 7.5), (52.25, 10.0), (48.0, 7.5)]])
    img[sk] = (16, 15, 22)
    alpha[sk] = 255
    outline(img, alpha, sk, M["acc"], 1)
    if i >= 4:
        for side in (-1, 1):
            p0 = (30 + side * 26.5, 50.0)
            branch(img, alpha, p0, (30 + side * 25.0, 34.0), -side * 2.0, GOLD if i != 6 else SILVER, i + side, 3.0, 6, 1.3)
    if i >= 4:
        gem(img, alpha, diamond(30, 81.5, 2.6), rgem(i, M), 40 + i)
    return done(img, alpha)


def neon_back():
    img, alpha = new()
    outer = mask([cham(0.5, 0.5, 59.5, 83.5, 4.5)])
    outline(img, alpha, outer)
    yy, xx = np.mgrid[0:H, 0:W]
    carbon = (((xx // 6 + yy // 6) % 2) * 6 + 16).astype(np.uint8)
    img[outer] = np.stack([carbon, carbon - 2, carbon + 6], -1)[outer]
    alpha[outer] = 255
    rim = outer & ~mask([cham(2.2, 2.2, 57.8, 81.8, 3.6)])
    shade_metal(img, rim, {"hi": (230, 235, 245), "mid": (120, 126, 140), "lo": (40, 42, 52)}, None, 2)
    bevel(img, rim)
    # hex panelling
    for k, (x0, x1) in enumerate(((8, 26), (34, 52))):
        pm = mask([[(x0, 12), (x1, 12), (x1, 72), (x0, 72)]]) & ~mask([[(x0 + 1, 13), (x1 - 1, 13), (x1 - 1, 71), (x0 + 1, 71)]])
        img[pm] = (36, 34, 46)
    for side in (-1, 1):
        x = 30 + side * 26.0
        c = (255, 60, 200) if side < 0 else (60, 220, 255)
        for y0, y1 in ((14, 30), (54, 70)):
            neon_m = mask([[(x - 0.8, y0), (x + 0.8, y0 + 1.5), (x + 0.8, y1 - 1.5), (x - 0.8, y1)]])
            img[neon_m] = c
            glow(img, alpha, neon_m, c, 6, 0.9)
    for y, c in ((3.6, (60, 220, 255)), (80.4, (60, 220, 255))):
        lm = mask([[(20, y - 0.5), (40, y - 0.5), (40, y + 0.5), (20, y + 0.5)]])
        img[lm] = c
        glow(img, alpha, lm, c, 5, 0.8)
    sm = mask([star(30, 42, 15, 4, 0.3)]) & ~mask([star(30, 42, 10.5, 4, 0.3)])
    outline(img, alpha, sm, w=1)
    shade_metal(img, sm, SILVER, None, 4)
    bevel(img, sm, 1.5, 0.55)
    glow(img, alpha, sm, (120, 220, 255), 7, 0.5)
    return done(img, alpha)


# --------------------------------------------------------------------------------------------------------------------
# ROYAL (ref_47): a gold-trimmed frame, crest, laurels, three bars and an emblem box
ROYAL = {
    "win": [5, 5.5, 50, 41.5], "name": {"r": [9, 47.6, 42, 5.0], "fs": 3.8, "col": [1, 0.95, 0.85], "align": "center", "rot": 0},
    "troops": TROOPS, "stats": STAT_BLOCK,
    "cat": [49.0, 4.6, 0], "tactic": None,
}


def royal(i, r):
    M = MATS["royal"][i]
    img, alpha = new()
    outer = cham(1.0, 3.0, 59.0, 83.0, 4.0)
    om = mask([outer])
    outline(img, alpha, om)
    if i in (2, 3, 5, 6):
        shade_crystal(img, om, M, i * 17, prism=(i == 6), step_u=6)
    else:
        shade_metal(img, om, M, None, i * 3 + 2)
    alpha[om] = 255
    bevel(img, om, 1.4, 0.55, 3)
    trim = GOLD if i >= 2 or i == 0 and False else SILVER
    trim = SILVER if i in (0, 1, 6) else GOLD
    # gold rails: the outer edge, round the window, round the panel
    for poly, w in ((cham(1.0, 3.0, 59.0, 83.0, 4.0), 1.2), (cham(3.6, 4.2, 56.4, 48.4, 3.0), 1.1), (cham(3.6, 54.4, 56.4, 80.6, 3.0), 1.1)):
        rm = mask([poly]) & ~mask([cham(poly[7][0] + w, poly[0][1] + w, poly[3][0] - w, poly[4][1] - w, 3.0)])
        shade_metal(img, rm, trim, None, 7)
        alpha[rm] = 255
        bevel(img, rm, 1.5, 0.6, 1)
    win_hole(img, alpha, cham(*[5, 5.5, 55, 47], 2.4))
    # the name plate
    plm = mask([hexbar(5.0, 46.6, 55.0, 53.4, 3.5)])
    outline(img, alpha, plm, w=1)
    shade_metal(img, plm, trim, None, 11)
    alpha[plm] = 255
    inner = mask([hexbar(7.0, 47.6, 53.0, 52.4, 2.8)])
    dark_panel(img, alpha, inner, None, 4, (20, 17, 16))
    # the stats panel: bars left, emblem box right
    pm = mask([cham(5.0, 55.8, 55.0, 79.2, 2.0)])
    dark_panel(img, alpha, pm, None, 6, (20, 17, 16))
    for e in STAT_BLOCK:
        x0, row, x1, h = e["bar"][:4]
        fm = mask([[(x0 - 0.5, row - 0.5), (x1 + 0.4, row - 0.5), (x1 + 0.4, row + h + 0.5), (x0 - 0.5, row + h + 0.5)]])
        img[fm] = trim["lo"]
    stat_block(img, alpha, (40, 34, 28), trim["hi"], trim, trim, div=trim["mid"], seed=i)
    # the crest on top and the gem at the bottom
    if i >= 4:
        cr = mask([[(20, 6.0), (26, 2.4), (30, -0.0), (34, 2.4), (40, 6.0), (34, 5.0), (30, 7.5), (26, 5.0)]])
        outline(img, alpha, cr, w=1)
        shade_metal(img, cr, GOLD, None, 3)
        alpha[cr] = 255
        bevel(img, cr, 1.5, 0.6, 1)
        gem(img, alpha, diamond(30, 3.6, 2.6), rgem(i, M), 5)
        for side in (-1, 1):
            branch(img, alpha, (30 + side * 26.8, 46.0), (30 + side * 24.0, 14.0), -side * 3.5, trim, 30 + side, 3.6, 8, 1.5)
    else:
        gem(img, alpha, diamond(30, 3.6, 2.2), rgem(i, M), 5)
    ft = mask([[(22, 80.0), (27, 79.2), (30, 77.8), (33, 79.2), (38, 80.0), (33, 82.6), (30, 83.8), (27, 82.6)]])
    outline(img, alpha, ft, w=1)
    shade_metal(img, ft, trim, None, 9)
    alpha[ft] = 255
    bevel(img, ft, 1.4, 0.6, 1)
    gem(img, alpha, diamond(30, 81.0, 2.4), rgem(i, M), 50 + i)
    return done(img, alpha)


def royal_back():
    img, alpha = new()
    om = mask([cham(1.0, 3.0, 59.0, 83.0, 4.0)])
    outline(img, alpha, om)
    grain(img, om, (52, 14, 20), 4, 3)
    alpha[om] = 255
    rm = om & ~mask([cham(3.0, 5.0, 57.0, 81.0, 3.0)])
    shade_metal(img, rm, GOLD, None, 2)
    bevel(img, rm)
    rm2 = mask([cham(6.0, 8.0, 54.0, 78.0, 2.0)]) & ~mask([cham(6.8, 8.8, 53.2, 77.2, 2.0)])
    shade_metal(img, rm2, GOLD, None, 5)
    wreath(img, alpha, 30, 43, 13, GOLD, 4, 8)
    gem(img, alpha, star(30, 42, 10, 4, 0.3), (230, 40, 55), 7)
    cr = mask([[(23, 22), (25, 17), (27.5, 20), (30, 15.5), (32.5, 20), (35, 17), (37, 22), (37, 24), (23, 24)]])
    outline(img, alpha, cr, w=1)
    shade_metal(img, cr, GOLD, None, 7)
    bevel(img, cr, 1.5, 0.6, 1)
    return done(img, alpha)


# --------------------------------------------------------------------------------------------------------------------
# CRYSTAL (ref_48): a faceted crystal frame, a hex name plate and a 2x3 grid of slanted stat slots
CRYSTAL = {
    "win": [5.5, 7.5, 49, 41], "name": {"r": [11, 49.4, 38, 5.0], "fs": 3.7, "col": [1, 1, 1], "align": "center", "rot": 0},
    "troops": TROOPS, "stats": STAT_BLOCK,
    "cat": [48.0, 2.2, 6.0], "tactic": None,
}


def crystal(i, r):
    M = MATS["crystal"][i]
    img, alpha = new()
    outer = [(0.5, 8.0), (5.0, 2.5), (22.0, 2.5), (26.0, 4.5), (34.0, 4.5), (38.0, 2.5), (55.0, 2.5), (59.5, 8.0), (59.5, 74.0),
             (54.0, 79.0), (36.0, 79.0), (30.0, 83.8), (24.0, 79.0), (6.0, 79.0), (0.5, 74.0)]
    om = mask([outer])
    outline(img, alpha, om)
    if i in (0, 1, 4):
        shade_metal(img, om, M, None, i * 3 + 4)
        shade_crystal(img, om & mask([cham(2.0, 4.0, 58.0, 77.5, 4.0)]), M, i * 19, step_u=6)
    else:
        shade_crystal(img, om, M, i * 19, prism=(i == 6), step_u=5)
    alpha[om] = 255
    if i == 6:
        prism_tint(img, om, 1, 0.3)
    bevel(img, om, 1.5, 0.5, 3)
    edge = M["acc"]
    rail = om & ~shift(om, 2, 0) | om & ~shift(om, -2, 0) | om & ~shift(om, 0, 2) | om & ~shift(om, 0, -2)
    img[rail] = M["hi"]
    wx, wy, ww, wh = CRYSTAL["win"]
    win_hole(img, alpha, cham(wx, wy, wx + ww, wy + wh + 3.0, 3.5))
    glow(img, alpha, rail, edge, 4, 0.5)
    # the hex name plate
    plm = mask([hexbar(6.0, 48.4, 54.0, 55.4, 4.5)])
    outline(img, alpha, plm, w=1)
    shade_metal(img, plm, SILVER if i != 4 else GOLD, None, 12)
    alpha[plm] = 255
    inner = mask([hexbar(8.2, 49.4, 51.8, 54.4, 3.8)])
    dark_panel(img, alpha, inner, None, 3, (24, 26, 44))
    prism_tint(img, inner, 3, 0.22)
    # the stats panel
    pm = mask([hexbar(5.0, 55.8, 55.0, 78.8, 3.0)])
    outline(img, alpha, pm, w=1)
    dark_panel(img, alpha, pm, None, 7, (18, 20, 34))
    met = GOLD if i == 4 else SILVER
    stat_block(img, alpha, (36, 40, 66), (235, 242, 255), met, None, disc=(16, 18, 34), div=M["mid"], seed=i)
    gem(img, alpha, diamond(MED[0], MED[1] - MED[2] - 0.6, 1.5), rgem(i, M) if i else (205, 140, 90), 30 + i)
    met = GOLD if i == 4 else SILVER
    if i == 4:
        cr = mask([[(23, 6.5), (24.5, 1.0), (27.5, 4.0), (30, 0.3), (32.5, 4.0), (35.5, 1.0), (37, 6.5), (37, 8.0), (23, 8.0)]])
        outline(img, alpha, cr, w=1)
        shade_metal(img, cr, GOLD, None, 7)
        alpha[cr] = 255
        bevel(img, cr, 1.5, 0.6, 1)
    elif i == 6:
        gem(img, alpha, [(25, 1.0), (35, 1.0), (37.5, 3.6), (30, 10.0), (22.5, 3.6)], (215, 235, 255), 8)
        for side in (-1, 1):
            branch(img, alpha, (30 + side * 5.0, 5.0), (30 + side * 17.0, 3.0), -side * 1.5, SILVER, 70 + side, 2.4, 6, 1.0)
    else:
        gem(img, alpha, [(26, 2.0), (34, 2.0), (35.5, 4.0), (30, 8.5), (24.5, 4.0)], rgem(i, M) if i else (205, 140, 90), 8)
    gem(img, alpha, [(26.0, 78.4), (34.0, 78.4), (35.5, 80.0), (30.0, 84.0), (24.5, 80.0)], rgem(i, M) if i else (205, 140, 90), 9)
    return done(img, alpha)


def crystal_back():
    img, alpha = new()
    om = mask([cham(0.5, 2.5, 59.5, 81.5, 5.0)])
    outline(img, alpha, om)
    shade_crystal(img, om, mat((140, 160, 230), (50, 60, 120), (14, 16, 40), (90, 110, 200)), 33, prism=True, step_u=6)
    alpha[om] = 255
    bevel(img, om, 1.5, 0.5, 3)
    dm = mask([[(18, 30), (42, 30), (48, 37), (30, 60), (12, 37)]])
    gem(img, alpha, [(18, 30), (42, 30), (48, 37), (30, 60), (12, 37)], (210, 230, 255), 4)
    for side in (-1, 1):
        branch(img, alpha, (30 + side * 6.0, 64.0), (30 + side * 22.0, 44.0), side * 3.0, SILVER, 5 + side, 3.2, 8, 1.4)
    return done(img, alpha)


# --------------------------------------------------------------------------------------------------------------------
# VINTAGE (ref_49): worn card stock, a pennant badge, a script banner, an OVR medallion and a stat table
VINTAGE = {
    "win": [4.0, 4.0, 52, 47], "name": {"r": [5, 43.6, 36, 6.4], "fs": 4.6, "col": [1, 0.96, 0.88], "align": "center", "rot": -8},
    "troops": TROOPS, "stats": STAT_BLOCK, "cat": [47.0, 5.0, 6.5], "tactic": None,
}
CREAM = (232, 220, 190)


def vintage(i, r):
    M = MATS["vintage"][i]
    img, alpha = new()
    card = rnd_rect(0.5, 0.5, 59.5, 83.5, 3.0)
    cm = mask([card])
    grain(img, cm, CREAM, 5, 11 + i)
    alpha[cm] = 255
    # wear: darker edges and scuffs
    edge = cm & ~shift(cm, 4, 4) | cm & ~shift(cm, -4, -4)
    img[edge] = (np.array(img[edge], np.float32) * 0.8).astype(np.uint8)
    rr = np.random.default_rng(i + 5)
    for _ in range(140):
        x, y = rr.integers(0, W), rr.integers(0, H)
        if cm[y, x]:
            img[y:y + rr.integers(1, 3), x:x + rr.integers(1, 4)] = (246, 240, 222)
    # the coloured borders round the art and round the stats
    ink = M["mid"]
    for y0, y1 in ((2.6, 52.6), (54.4, 81.4)):
        bm = mask([rnd_rect(2.6, y0, 57.4, y1, 2.0)]) & ~mask([rnd_rect(3.6, y0 + 1.0, 56.4, y1 - 1.0, 1.6)])
        img[bm] = ink
    win_hole(img, alpha, rnd_rect(4.0, 4.0, 56.0, 51.2, 1.6), (60, 40, 30))
    # the pennant badge top right (art side) in the rarity colour
    pen = mask([[(44.5, 4.0), (55.5, 4.0), (55.5, 13.0), (50.0, 16.0), (44.5, 13.0)]])
    outline(img, alpha, pen, CREAM, 1)
    img[pen] = M["mid"]
    alpha[pen] = 255
    inr = pen & ~shift(pen, 0, 2) | pen & ~shift(pen, 2, 0) | pen & ~shift(pen, -2, 0)
    img[inr] = M["hi"]
    # the swooping banner across the lower art: a slanted ribbon, the name is set on it in script
    ang = math.radians(-8)
    def rot(px, py, cx=23.0, cy=46.8):
        dx, dy = px - cx, py - cy
        return (cx + dx * math.cos(ang) - dy * math.sin(ang), cy + dx * math.sin(ang) + dy * math.cos(ang))
    ban = [rot(x, y) for x, y in [(2.0, 42.8), (44.0, 42.8), (40.0, 46.8), (44.0, 50.8), (2.0, 50.8)]]
    bm = mask([ban])
    outline(img, alpha, bm, CREAM, 1)
    img[bm] = M["mid"]
    alpha[bm] = 255
    hi = bm & ~shift(bm, 0, 3)
    img[hi] = M["hi"]
    lo = bm & ~shift(bm, 0, -3)
    img[lo] = M["lo"]
    sw = mask([[rot(x, y) for x, y in [(2.0, 51.6), (40.0, 51.6), (36.0, 53.0), (2.0, 53.0)]]])
    img[sw] = M["mid"]
    alpha[sw] = 255
    # the stats: the same block as every design, printed in ink on the card stock, the troops in a laurelled medallion
    met = GOLD if i != 6 else SILVER
    stat_block(img, alpha, (190, 176, 146), M["lo"], met, met, disc=(26, 22, 20), div=ink, seed=i)
    # rarity stars along the bottom
    n = min(5, i + 1)
    for k in range(n):
        sx = 20.5 + (k - (n - 1) / 2) * 3.4
        smk = mask([star(sx, 79.4, 1.4, 5, 0.45)])
        img[smk] = M["mid"] if i < 6 else PRISM[k % 5]
    # higher rarities get a foil shine over the border
    if i >= 3:
        f = img.astype(np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        band = np.clip(1 - np.abs(((xx + yy * 0.7) % 160) - 80) / 30, 0, 1)
        sh = cm & ~mask([rnd_rect(4.0, 4.0, 56.0, 51.2, 1.6)]) & ~mask([rnd_rect(3.6, 55.4, 56.4, 80.4, 1.6)]) & (band > 0)
        f[sh] = f[sh] + (np.array(M["hi"], np.float32) - f[sh]) * band[sh][:, None] * 0.35
        img[:] = f.astype(np.uint8)
    return done(img, alpha)


def vintage_back():
    img, alpha = new()
    cm = mask([rnd_rect(0.5, 0.5, 59.5, 83.5, 3.0)])
    grain(img, cm, CREAM, 5, 21)
    alpha[cm] = 255
    bm = mask([rnd_rect(3.0, 3.0, 57.0, 81.0, 2.0)]) & ~mask([rnd_rect(4.4, 4.4, 55.6, 79.6, 1.6)])
    img[bm] = (150, 32, 38)
    for k in range(6):
        y = 10 + k * 12.5
        for j in range(4):
            x = 12 + j * 12 + (6 if k % 2 else 0)
            if x < 52:
                img[mask([star(x, y, 2.2, 5, 0.45)])] = (190, 70, 70)
    mm = mask([rnd_rect(14, 30, 46, 54, 3)])
    img[mm] = (150, 32, 38)
    outline(img, alpha, mm, CREAM, 1)
    wreath(img, alpha, 30, 42, 9, GOLD, 9, 6)
    gem(img, alpha, star(30, 42, 6, 5, 0.45), (245, 220, 150), 3)
    return done(img, alpha)


PAINT = {"vintage": (vintage, vintage_back, VINTAGE), "royal": (royal, royal_back, ROYAL), "neon": (neon, neon_back, NEON),
         "crystal": (crystal, crystal_back, CRYSTAL)}
BAR_COL = {d: [list(MATS[d][i]["acc" if d != "vintage" else "mid"]) for i in range(7)] for d in DESIGNS}


def main():
    os.makedirs(OUT, exist_ok=True)
    layout = {}
    for d in DESIGNS:
        fn, bk, L = PAINT[d]
        for i, r in enumerate(RAR):
            fn(i, r).save(os.path.join(OUT, "%s_%s.png" % (d, r)))
        bk().save(os.path.join(OUT, "%s_back.png" % d))
        layout[d] = dict(L, bar_col=BAR_COL[d])
    layout["_ages"] = {"vintage": [1, 2, 3], "royal": [4, 5], "neon": [6, 7, 8], "crystal": [9]}
    with open(os.path.join(ROOT, "data", "deck", "card_layout.json"), "w") as f:
        json.dump(layout, f, indent=1)
    print("card frames: %d designs x %d rarities + backs, %dx%d" % (len(DESIGNS), len(RAR), W, H))


if __name__ == "__main__":
    main()
