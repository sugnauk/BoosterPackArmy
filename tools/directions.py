#!/usr/bin/env python3
"""Experimental: turn a side-view unit (facing right) toward the other directions from the one drawing.

  E   the drawing                         W, SW, NW: mirrors of E, SE, NE
  SE  three-quarter toward the camera: the far (back) half of the body narrowed, as if turning toward us
  NE  three-quarter away: the near (front) half narrowed, the face covered with the hair colour
  S   facing the camera: only the body's core (head, torso, legs around the spine) is mirrored into a front view;
      weapons, shields, arms and capes outside the core keep their drawn shapes, laid back over it
  N   back to the camera: S with the face covered

Usage: python3 tools/directions.py <sprite.png> [...]   (writes a comparison sheet to stdout path given by -o)
"""
import sys

import numpy as np
from PIL import Image


def crop(a):
    ys, xs = np.where(a[..., 3] > 0)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def runs(row):
    out = []
    x = 0
    W = len(row)
    while x < W:
        if row[x]:
            s = x
            while x < W and row[x]:
                x += 1
            out.append((s, x - 1))
        x += 1
    return out


def spine(a):
    """(spine x, core half-width) from the head (never hidden behind a shield): the middle of the head's rows,
    below any crest or plume, and half the head's width."""
    h = a.shape[0]
    cs, ws = [], []
    for y in range(int(h * 0.12), int(h * 0.3) + 1):
        r = runs(a[y, :, 3] > 0)
        if not r:
            continue
        # the head is the run nearest the middle of the art's top part (not a raised spear or a crest tip)
        mid = a.shape[1] / 2.0
        s0, e0 = min(r, key=lambda t: abs((t[0] + t[1]) / 2.0 - mid) - 0.3 * (t[1] - t[0]))
        cs.append((s0 + e0) / 2.0)
        ws.append(e0 - s0 + 1)
    if not cs:
        return a.shape[1] / 2.0, 3
    return float(np.median(cs)), max(2, int(round(np.median(ws) / 2.0)))


def narrow(a, x0, x1, keep):
    """Drop columns evenly from [x0, x1) so only `keep` of them remain (a turn)."""
    cols = list(range(a.shape[1]))
    band = list(range(max(0, x0), min(a.shape[1], x1)))
    n = len(band)
    k = max(1, int(round(n * keep)))
    if n == 0 or k >= n:
        return a
    keepcols = set(band[int(i * n / k)] for i in range(k))
    cols = [c for c in cols if c not in band or c in keepcols]
    return a[:, cols]


def hair_colour(a):
    top = a[:max(2, a.shape[0] // 6)]
    m = top[..., 3] > 0
    if not m.any():
        return np.array([60, 40, 30], np.uint8)
    cols = top[m][:, :3].astype(int)
    lum = cols.sum(axis=1)
    return cols[np.argsort(lum)[len(lum) // 4]].astype(np.uint8)


def cover_face(a, head_rows):
    """The back of the head: skin-toned pixels in the head take the hair colour."""
    out = a.copy()
    hc = hair_colour(a)
    for y in range(min(head_rows, a.shape[0])):
        for x in range(a.shape[1]):
            r, g, b, al = (int(v) for v in out[y, x])
            if al and r > g > b and r - b > 30 and r + g + b > 260:
                out[y, x, :3] = hc
    return out


def se(a):
    sx, hw = spine(a)
    return narrow(a, 0, int(sx), 0.55)


def ne(a):
    sx, hw = spine(a)
    return cover_face(narrow(a, int(sx) + 1, a.shape[1], 0.55), int(a.shape[0] * 0.3))


def s_view(a):
    sx, hw = spine(a)
    H, W = a.shape[:2]
    c = int(round(sx))
    core = np.zeros_like(a)
    extra = a.copy()
    x0, x1 = max(0, c - hw - 1), min(W, c + hw + 2)
    core[:, x0:x1] = a[:, x0:x1]
    extra[:, x0:x1] = 0
    # the front half of the core mirrored over the back half: a symmetric body
    out = np.zeros((H, W + 8, 4), np.uint8)
    oc = (W + 8) // 2
    for y in range(H):
        for d in range(0, hw + 2):
            src = c + d
            if src < W and core[y, src, 3]:
                out[y, oc + d] = core[y, src]
                out[y, oc - d] = core[y, src]
    # weapons, shields, arms and capes laid back over it, centred on the new spine, unmirrored
    m = extra[..., 3] > 0
    ys, xs = np.where(m)
    for y, x in zip(ys, xs):
        nx = x - c + oc
        if 0 <= nx < W + 8:
            out[y, nx] = extra[y, x]
    return out


def n_view(a):
    return cover_face(s_view(a), int(a.shape[0] * 0.3))


def all_views(a):
    a = crop(a)
    E = a
    v = {"E": E, "SE": se(a), "S": s_view(a), "NE": ne(a), "N": n_view(a)}
    v["W"] = E[:, ::-1]
    v["SW"] = v["SE"][:, ::-1]
    v["NW"] = v["NE"][:, ::-1]
    return v


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("-o") + 1]
    paths = [p for p in sys.argv[1:] if p != "-o" and p != out]
    order = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]
    k = 5
    rows = []
    for p in paths:
        V = all_views(np.array(Image.open(p).convert("RGBA")))
        rows.append([V[d] for d in order])
    cell = max(max(max(x.shape[:2]) for x in r) for r in rows) * k + 12
    sheet = Image.new("RGBA", (cell * 8 + 10, cell * len(rows) + 10), (200, 196, 186, 255))
    for j, r in enumerate(rows):
        for i, v in enumerate(r):
            im = Image.fromarray(v, "RGBA")
            im = im.resize((im.width * k, im.height * k), Image.NEAREST)
            sheet.alpha_composite(im, (10 + i * cell + (cell - im.width) // 2, 10 + j * cell + cell - 12 - im.height))
    sheet.save(out)
