#!/usr/bin/env python3
"""The ground: one seamless, detailed swatch per terrain plus a sheet of scatter decals (tufts, stones, flowers, bones,
ice, shells...), drawn by shaders/ground.gdshader through scripts/world/ground_layer.gd. The shader blends terrains along
wobbly organic edges, breaks up repetition and adds dithered light, so the map no longer reads as square tiles.

Swatches are foreshortened like the rest of the ground (the 3/4 camera squashes it to 75%): 64x48 each.
Writes assets/gen/ground/swatches.png (64 x 48*N), decals.png (12*D x 10*N) and ground.json (decal density per terrain).
Terrain rows follow gen_art.TERRAINS (= RegionGen.TERRAINS).
Usage: python3 tools/gen_ground.py
"""
import json
import os
import random
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_art as G  # noqa: E402

SW, SH = 64, 48  # swatch size (seamless)
DW, DH = 12, 10  # decal cell
K = 1  # detail scale: 2 for the HD set (twice the texels per sim px, top-down; the 3D battlefield)
PERIODS = ((4, 3), (8, 6), (16, 12))
WEIGHTS = (0.55, 0.3, 0.15)
ND = 6  # decals per terrain
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ramp(a, b):
    """Five shades, dark to light, from the terrain's two base colours (cool shadows, warm lights)."""
    dark = mix(G.shade(b, 0.72), (40, 44, 70), 0.12)
    return [dark, G.shade(b, 0.9), mix(a, b, 0.35), a, mix(G.shade(a, 1.16), (255, 240, 200), 0.08)]


def tnoise(seed, periods=None, weights=None):
    """Tileable value noise on the swatch (lattice periods divide the swatch size)."""
    periods = periods or PERIODS
    weights = weights or WEIGHTS
    rng = np.random.default_rng(seed)
    out = np.zeros((SH, SW))
    ys, xs = np.mgrid[0:SH, 0:SW]
    for (px_, py_), w in zip(periods, weights):
        lat = rng.random((py_, px_))
        fx = xs / SW * px_
        fy = ys / SH * py_
        x0 = np.floor(fx).astype(int)
        y0 = np.floor(fy).astype(int)
        tx = fx - x0
        ty = fy - y0
        tx = tx * tx * (3 - 2 * tx)
        ty = ty * ty * (3 - 2 * ty)
        x1 = (x0 + 1) % px_
        y1 = (y0 + 1) % py_
        x0 %= px_
        y0 %= py_
        v = (lat[y0, x0] * (1 - tx) + lat[y0, x1] * tx) * (1 - ty) + (lat[y1, x0] * (1 - tx) + lat[y1, x1] * tx) * ty
        out += v * w
    return out


class Swatch:
    def __init__(self, name, a, b, seed):
        self.name = name
        self.R = ramp(a, b)
        self.rng = random.Random(seed)
        n = tnoise(seed)
        # quantise the noise into the middle three shades with an ordered dither: pixel-art clumps, no gradients
        d = BAYER[np.arange(SH)[:, None] % 4, np.arange(SW)[None, :] % 4]
        lv = np.clip(np.floor((n - 0.5) * 5.2 + 2.0 + (d - 0.5) * 0.9), 1, 3).astype(int)
        self.px = [[self.R[lv[y, x]] for x in range(SW)] for y in range(SH)]

    def set(self, x, y, c):
        self.px[y % SH][x % SW] = c

    def get(self, x, y):
        return self.px[y % SH][x % SW]

    def scatter(self, n, fn):
        for _ in range(n):
            fn(self.rng.randrange(SW), self.rng.randrange(SH))

    def image(self):
        img = Image.new("RGBA", (SW, SH))
        p = img.load()
        for y in range(SH):
            for x in range(SW):
                p[x, y] = G.rgba(self.px[y][x])
        return img


# ---------------------------------------------------------------- terrain features (all wrap around the swatch)
def blades(s, n, tall=3):
    R = s.R
    n *= K * K - (1 if K > 1 else 0)  # HD: three times as many, finer blades
    tall *= K

    def one(x, y):
        h = s.rng.randint(1, tall)
        s.set(x, y + 1, R[0])
        for k in range(h):
            s.set(x + (1 if k == h - 1 and s.rng.random() < 0.4 else 0), y - k, R[3] if k < h - 1 else R[4])
    s.scatter(n, one)


def pebbles(s, n, light=(214, 204, 184)):
    R = s.R

    def one(x, y):
        w = s.rng.randint(1, 3) * K
        base = mix(R[2], light, 0.35)
        for j in range(K):
            for k in range(w - (1 if j == 0 and K > 1 else 0)):
                s.set(x + k + (1 if j == 0 and K > 1 else 0), y + j, base if j < K - 1 or K == 1 else mix(base, R[1], 0.3))
        for k in range(w):
            s.set(x + k, y + K, R[0])
        s.set(x + (1 if K > 1 else 0), y, mix(base, (255, 255, 255), 0.35))
    s.scatter(n * K * K, one)


def cracks(s, n, length=(4, 9)):
    R = s.R
    length = (length[0] * K, length[1] * K)
    n *= K * K

    def one(x, y):
        for _ in range(s.rng.randint(*length)):
            s.set(x, y, R[0])
            s.set(x, y + 1, R[1])
            x += s.rng.choice((1, 1, 0, -1))
            y += s.rng.choice((0, 0, 1, -1))
    s.scatter(n, one)


def ripples(s, n, col, length=(4, 10)):
    length = (length[0] * K, length[1] * K)
    n *= K * K

    def one(x, y):
        L = s.rng.randint(*length)
        for k in range(L):
            s.set(x + k, y + (1 if k < K or k >= L - K else 0), col)
    s.scatter(n, one)


def sparkle(s, n, col=(255, 255, 255)):
    s.scatter(n * (3 if K > 1 else 1), lambda x, y: s.set(x, y, col))


def clumps(s, n, col, r=(2, 4)):
    """Soft blotches (mud, snow drifts, ash): a dithered disc."""
    r = (r[0] * K, r[1] * K)
    n *= K * K

    def one(x, y):
        rr = s.rng.randint(*r)
        for dy in range(-rr, rr + 1):
            for dx in range(-rr - 1, rr + 2):
                d = (dx / (rr + 1.0)) ** 2 + (dy / (rr * 0.75 + 0.5)) ** 2
                if d < 0.7 or (d < 1.0 and (x + dx + y + dy) % 2 == 0):
                    s.set(x + dx, y + dy, col)
    s.scatter(n, one)


def planks(s):
    R = s.R
    for y in range(SH):
        for x in range(SW):
            row = y // (6 * K)
            yy = y % (6 * K)
            c = R[2] if row % 2 == 0 else R[3]
            if yy < K:
                c = R[0]
            elif yy < 2 * K:
                c = R[4]
            seam = (row * 23 * K) % (32 * K)
            if (x - seam) % (32 * K) < K:
                c = R[0]
            if 2 * K <= (x - seam) % (32 * K) < 3 * K and yy == 3 * K:
                c = (180, 180, 170)
            if c not in (R[0], R[4]) and s.rng.random() < 0.15:
                c = R[1]
            s.set(x, y, c)


def build(name, a, b, seed):
    s = Swatch(name, a, b, seed)
    R = s.R
    if name == "marsh":
        clumps(s, 7, R[0], (2, 4))
        clumps(s, 3, (58, 84, 92), (1, 3))
        blades(s, 70, 3)
        sparkle(s, 6, (150, 186, 190))
    elif name == "water":
        ripples(s, 26, R[4], (3, 9))
        ripples(s, 14, R[0], (4, 10))
        sparkle(s, 10, (210, 232, 240))
    elif name == "frost":
        clumps(s, 6, mix(R[1], (150, 170, 210), 0.3), (2, 5))
        ripples(s, 10, R[4], (5, 12))
        sparkle(s, 26, (255, 255, 255))
        pebbles(s, 3, (120, 128, 140))
    elif name == "frost_rock":
        cracks(s, 9, (5, 12))
        clumps(s, 4, (226, 234, 242), (1, 3))
        pebbles(s, 10, (170, 176, 186))
        sparkle(s, 6, (235, 242, 250))
    elif name == "steppe":
        blades(s, 110, 3)
        pebbles(s, 4)
        sparkle(s, 5, (230, 200, 110))
    elif name == "steppe_dirt":
        pebbles(s, 16)
        cracks(s, 3, (3, 6))
        blades(s, 14, 2)
    elif name == "kiln":
        cracks(s, 10, (5, 11))
        pebbles(s, 12, (200, 150, 110))
        sparkle(s, 4, (250, 180, 90))
    elif name == "kiln_dark":
        cracks(s, 8, (4, 10))
        clumps(s, 4, R[0], (1, 3))
        sparkle(s, 8, (255, 140, 60))  # embers
    elif name == "crown":
        clumps(s, 5, R[0], (2, 4))
        pebbles(s, 8, (150, 140, 160))
        sparkle(s, 8, (170, 130, 200))
    elif name == "crown_bone":
        cracks(s, 5, (4, 8))
        pebbles(s, 14, (220, 214, 196))
    elif name == "home":
        blades(s, 120, 3)
        sparkle(s, 5, (240, 230, 120))
        sparkle(s, 4, (240, 240, 250))
    elif name == "path":
        pebbles(s, 18)
        ripples(s, 8, R[1], (4, 10))  # wheel ruts
        blades(s, 6, 2)
    elif name == "sand":
        ripples(s, 22, R[4], (5, 12))
        ripples(s, 14, R[1], (5, 12))
        pebbles(s, 4, (230, 220, 200))
    elif name == "bridge":
        planks(s)
    return s.image()


# ---------------------------------------------------------------- decals (12x10 each, outlined, bottom-anchored)
def decal_img():
    return Image.new("RGBA", (DW, DH), (0, 0, 0, 0))


def finish(img):
    """Mark the decal for a dark outline (added at the sheet's own resolution, so the HD set gets a fine one)."""
    img.info["outline"] = True
    return img


def outline(img):
    """A dark outline around the decal."""
    a = np.array(img)
    al = a[..., 3] > 0
    out = a.copy()
    DH, DW = al.shape
    for y in range(DH):
        for x in range(DW):
            if al[y, x]:
                continue
            near = any(0 <= y + dy < DH and 0 <= x + dx < DW and al[y + dy, x + dx]
                       for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)))
            if near:
                out[y, x] = (24, 20, 28, 200)
    return Image.fromarray(out, "RGBA")


def tuft(col, tall=6, seed=0):
    r = random.Random(seed)
    img = decal_img()
    p = img.load()
    for k in range(r.randint(4, 6)):
        x = 3 + k + r.randint(-1, 1)
        h = r.randint(tall - 2, tall)
        lean = r.choice((-1, 0, 1))
        for j in range(h):
            xx = x + (lean if j > h // 2 else 0)
            c = G.shade(col, 0.75 + 0.45 * j / h)
            p[min(DW - 2, max(1, xx)), DH - 2 - j] = G.rgba(c)
    return finish(img)


def flowers(col, petal, seed=0):
    r = random.Random(seed)
    img = decal_img()
    p = img.load()
    for k in range(3):
        x = 2 + k * 3 + r.randint(0, 1)
        h = r.randint(3, 5)
        for j in range(h):
            p[x, DH - 2 - j] = G.rgba(G.shade(col, 0.9))
        top = DH - 2 - h
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, -1)):
            p[x + dx, top + dy] = G.rgba(petal)
        p[x, top] = G.rgba((250, 230, 120))
    return finish(img)


def stone(col, seed=0, big=False):
    r = random.Random(seed)
    img = decal_img()
    p = img.load()
    w = 7 if big else 5
    h = 5 if big else 3
    x0 = (DW - w) // 2
    for y in range(h):
        for x in range(w):
            if (y == 0 and x in (0, w - 1)):
                continue
            c = G.shade(col, 1.25 if y == 0 else (1.0 if y < h - 1 else 0.7))
            if r.random() < 0.15:
                c = G.shade(c, 0.85)
            p[x0 + x, DH - 1 - h + y] = G.rgba(c)
    return finish(img)


def bones():
    img = decal_img()
    p = img.load()
    c = (222, 214, 192)
    for x in range(2, 10):
        p[x, 7] = G.rgba(c)
    for (x, y) in ((1, 6), (1, 8), (10, 6), (10, 8)):
        p[x, y] = G.rgba(c)
    for (x, y) in ((4, 4), (5, 4), (6, 4), (4, 5), (6, 5)):  # a little skull
        p[x, y] = G.rgba(G.shade(c, 1.05))
    p[5, 5] = G.rgba((40, 30, 30))
    return finish(img)


def puddle(col):
    img = decal_img()
    p = img.load()
    for y in range(5, 9):
        for x in range(1, 11):
            if ((x - 5.5) / 5.0) ** 2 + ((y - 6.8) / 2.0) ** 2 < 1.0:
                p[x, y] = G.rgba(col)
    p[4, 6] = G.rgba(G.shade(col, 1.6))
    p[5, 6] = G.rgba(G.shade(col, 1.4))
    return img


def shrub(col, seed=0):
    r = random.Random(seed)
    img = decal_img()
    p = img.load()
    for y in range(3, 9):
        for x in range(2, 10):
            if ((x - 5.5) / 4.2) ** 2 + ((y - 6.0) / 3.0) ** 2 < 1.0:
                c = G.shade(col, 1.2 if y < 5 else (1.0 if y < 7 else 0.75))
                if r.random() < 0.2:
                    c = G.shade(c, 0.8)
                p[x, y] = G.rgba(c)
    return finish(img)


def crystal(col):
    img = decal_img()
    p = img.load()
    for (x, h) in ((4, 5), (6, 7), (8, 4)):
        for j in range(h):
            p[x, DH - 2 - j] = G.rgba(G.shade(col, 1.3 if j > h - 3 else 0.9))
            p[x + 1, DH - 2 - j] = G.rgba(G.shade(col, 0.7))
    return finish(img)


def ember():
    img = decal_img()
    p = img.load()
    for (x, y, c) in ((5, 7, (255, 170, 70)), (6, 7, (255, 220, 120)), (5, 8, (200, 80, 40)), (6, 8, (150, 60, 40)),
                      (3, 8, (120, 50, 40)), (8, 8, (160, 70, 40))):
        p[x, y] = G.rgba(c)
    return img


def shell():
    img = decal_img()
    p = img.load()
    for (x, y) in ((5, 6), (6, 6), (4, 7), (5, 7), (6, 7), (7, 7)):
        p[x, y] = G.rgba((240, 214, 200))
    p[5, 7] = G.rgba((210, 160, 150))
    return finish(img)


def plank_nail():
    img = decal_img()
    img.load()[6, 7] = G.rgba((190, 190, 180))
    return img


DECALS = {
    "marsh": ([tuft((70, 120, 60), 7, 1), tuft((84, 130, 66), 5, 2), puddle((62, 96, 110)), shrub((60, 100, 56), 3),
               stone((110, 116, 100), 4), flowers((60, 110, 56), (230, 230, 240), 5)], 0.55),
    "water": ([ripple for ripple in []], 0.0),
    "frost": ([stone((130, 140, 156), 1, True), stone((150, 158, 172), 2), crystal((170, 210, 240)),
               tuft((150, 160, 130), 4, 3), shrub((120, 140, 150), 4), stone((200, 210, 226), 5)], 0.4),
    "frost_rock": ([stone((150, 156, 168), 1, True), stone((120, 126, 138), 2, True), crystal((160, 200, 235)),
                    stone((180, 186, 196), 3), tuft((120, 130, 110), 4, 4), stone((100, 106, 116), 5)], 0.45),
    "steppe": ([tuft((170, 160, 80), 7, 1), tuft((150, 150, 70), 5, 2), tuft((190, 170, 90), 6, 3),
                stone((160, 150, 130), 4), flowers((140, 140, 60), (230, 120, 60), 5), shrub((130, 130, 60), 6)], 0.6),
    "steppe_dirt": ([stone((170, 150, 120), 1), stone((140, 120, 96), 2, True), tuft((150, 140, 70), 5, 3),
                     bones(), tuft((130, 120, 60), 4, 4), stone((190, 170, 140), 5)], 0.35),
    "kiln": ([stone((150, 96, 70), 1, True), stone((180, 120, 86), 2), tuft((140, 110, 60), 5, 6), ember(),
              tuft((150, 120, 60), 4, 5), stone((120, 76, 60), 3)], 0.35),
    "kiln_dark": ([ember(), stone((90, 60, 54), 1, True), bones(), ember(), stone((120, 80, 66), 2),
                   crystal((220, 110, 60))], 0.35),
    "crown": ([crystal((170, 120, 210)), stone((96, 86, 106), 1, True), bones(), shrub((80, 66, 96), 2),
               stone((120, 110, 130), 3), crystal((120, 200, 220))], 0.4),
    "crown_bone": ([bones(), stone((150, 140, 150), 4), stone((140, 128, 140), 1, True), crystal((190, 150, 220)),
                    stone((170, 160, 166), 2), shrub((96, 86, 100), 3)], 0.45),
    "home": ([tuft((90, 140, 66), 7, 1), flowers((80, 130, 60), (240, 230, 120), 2), flowers((80, 130, 60), (230, 120, 140), 3),
              tuft((100, 150, 70), 5, 4), shrub((76, 124, 58), 5), stone((150, 150, 140), 6)], 0.5),
    "path": ([stone((160, 140, 110), 1), stone((140, 122, 96), 2, True), tuft((110, 130, 70), 4, 3),
              stone((180, 166, 140), 4), tuft((120, 136, 70), 5, 5), stone((130, 110, 86), 6)], 0.25),
    "sand": ([shell(), stone((200, 186, 150), 1), tuft((160, 160, 90), 6, 2), shell(), stone((170, 156, 120), 3, True),
              shrub((130, 140, 80), 4)], 0.35),
    "bridge": ([plank_nail()], 0.0),
}


def hd_decal(img):
    """The HD decal: the art at twice the texels, with a one-texel bevel (lit top edge, shaded bottom edge) and a fine
    outline, so it sits crisply in the HD ground."""
    big = img.resize((img.width * 2, img.height * 2), Image.NEAREST)
    a = np.array(big).astype(int)
    al = a[..., 3] > 0
    out = a.copy()
    H, W = al.shape
    for y in range(H):
        for x in range(W):
            if not al[y, x]:
                continue
            up = y > 0 and al[y - 1, x]
            dn = y < H - 1 and al[y + 1, x]
            lf = x > 0 and al[y, x - 1]
            if not up or not lf:
                out[y, x, :3] = np.minimum(255, a[y, x, :3] * 1.18 + 10)
            elif not dn:
                out[y, x, :3] = a[y, x, :3] * 0.72
    big = Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA")
    return outline(big) if img.info.get("outline") else big


def write_set(hd):
    global SW, SH, K, PERIODS, WEIGHTS
    if hd:
        SW, SH, K = 128, 128, 2
        PERIODS = ((4, 4), (8, 8), (16, 16), (32, 32))
        WEIGHTS = (0.5, 0.27, 0.15, 0.08)
    dw, dh = (DW * 2, DH * 2) if hd else (DW, DH)
    names = [t[0] for t in G.TERRAINS]
    sw = Image.new("RGBA", (SW, SH * len(names)))
    dc = Image.new("RGBA", (dw * ND, dh * len(names)), (0, 0, 0, 0))
    dens = []
    for row, (name, a, b) in enumerate(G.TERRAINS):
        sw.paste(build(name, a, b, 1000 + row * 17), (0, row * SH))
        imgs, d = DECALS[name]
        for k, im in enumerate(imgs[:ND]):
            im = hd_decal(im) if hd else (outline(im) if im.info.get("outline") else im)
            dc.paste(im, (k * dw, row * dh))
        dens.append(round(d * 0.5, 3) if imgs else 0.0)
    sfx = "_hd" if hd else ""
    G.save(sw, "ground", "swatches%s.png" % sfx)
    G.save(dc, "ground", "decals%s.png" % sfx)
    return {"swatch": [SW, SH], "decal": [dw, dh], "density": dens}


def main():
    names = [t[0] for t in G.TERRAINS]
    lo = write_set(False)
    hi = write_set(True)
    meta = {"terrains": names, "swatch": lo["swatch"], "decal": lo["decal"], "decals": ND, "density": lo["density"],
            "count": [max(1, len(DECALS[n][0])) for n in names],
            "hd": {"swatch": hi["swatch"], "decal": hi["decal"], "res": 2}}
    with open(os.path.join(G.OUT, "ground", "ground.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print("ground:", len(names), "terrains")


if __name__ == "__main__":
    main()
