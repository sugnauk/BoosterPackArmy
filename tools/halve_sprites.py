#!/usr/bin/env python3
"""Halve pixel-art sprites to the classic campaign size (soldiers about 24 px tall), keeping them clean pixel art:
each 2x2 block becomes one pixel, opaque when at least two of its pixels are; it takes the block's most common colour,
except on the silhouette's edge, where a dark outline pixel in the block wins (so the outline survives).

Usage: python3 tools/halve_sprites.py design/art/w001        (writes design/art/w001/half/*.png and a _check.png)
"""
import os
import sys

import numpy as np
from PIL import Image


def lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def halve(img):
    a = np.array(img.convert("RGBA")).astype(np.int32)
    H, W = a.shape[:2]
    a = np.pad(a, ((0, H % 2), (0, W % 2), (0, 0)))
    h, w = a.shape[0] // 2, a.shape[1] // 2
    op = a[..., 3] > 0
    out = np.zeros((h, w, 4), np.uint8)
    dark = 60  # outline: the darkest shades in these sprites
    for y in range(h):
        for x in range(w):
            blk = a[y * 2:y * 2 + 2, x * 2:x * 2 + 2].reshape(4, 4)
            o = op[y * 2:y * 2 + 2, x * 2:x * 2 + 2].reshape(4)
            if o.sum() < 2:
                continue
            cols = [tuple(c[:3]) for c, k in zip(blk, o) if k]
            # on the silhouette's edge (some of the block, or a neighbour block, is empty) keep a dark outline pixel
            edge = o.sum() < 4
            if not edge:
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    yy, xx = y + dy, x + dx
                    if not (0 <= yy < h and 0 <= xx < w) or op[yy * 2:yy * 2 + 2, xx * 2:xx * 2 + 2].sum() < 2:
                        edge = True
                        break
            darks = [c for c in cols if lum(c) < dark]
            if edge and darks:
                c = min(darks, key=lum)
            else:
                vals, cnt = np.unique(np.array(cols), axis=0, return_counts=True)
                best = cnt.max()
                tied = [tuple(v) for v, n in zip(vals, cnt) if n == best]
                c = min(tied, key=lum) if len(tied) > 1 and any(lum(t) < dark for t in tied) else tied[0]
            out[y, x, :3] = c
            out[y, x, 3] = 255
    return Image.fromarray(out, "RGBA")


def main():
    src = sys.argv[1]
    od = os.path.join(src, "half")
    os.makedirs(od, exist_ok=True)
    pairs = []
    for f in sorted(os.listdir(src)):
        if not f.endswith(".png") or f.startswith("_"):
            continue
        im = Image.open(os.path.join(src, f)).convert("RGBA")
        hf = halve(im)
        hf.save(os.path.join(od, f))
        pairs.append((im, hf))
        print("%-22s %3dx%-3d -> %3dx%-3d" % (f, im.width, im.height, hf.width, hf.height))
    # check: the original, then the half size shown at the same size, then the half size at 1:1 scale x3
    W = sum(max(a.width, b.width * 2) + 10 for a, b in pairs) + 10
    H = max(a.height for a, b in pairs) * 2 + 30
    sheet = Image.new("RGBA", (W, H), (200, 196, 186, 255))
    x = 10
    for a, b in pairs:
        sheet.alpha_composite(a, (x, 10))
        sheet.alpha_composite(b.resize((b.width * 2, b.height * 2), Image.NEAREST), (x, 20 + a.height))
        x += max(a.width, b.width * 2) + 10
    sheet = sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST)
    sheet.save(os.path.join(od, "_check.png"))


if __name__ == "__main__":
    main()
