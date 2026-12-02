#!/usr/bin/env python3
"""Turn a supplied art sheet (a row of upscaled pixel-art units, possibly generated: a white or transparent background,
soft or compressed edges, a pixel grid that isn't exactly aligned) into clean, true pixel sprites.

  1. background: transparent pixels, or flood-filled from the border (near-white, tolerant of soft shadows);
  2. units: split left to right on empty columns (tiny specks are dropped);
  3. the pixel grid: the block size and phase are measured from the art's colour edges (they line up with the
     original pixels), separately along x and y;
  4. every grid cell takes the dominant colour of its centre (edge blur ignored) and is opaque only if most of it is
     art, then each sprite's palette is tidied (near-identical shades merged, lone stray pixels removed).

Writes design/art/wNNN/<name>.png (native pixels), a side-by-side check image (supplied vs rebuilt, same scale)
and wNNN/sprites.json (names, sizes, the detected grid).
Usage: python3 tools/cut_sprites.py <sheet.png> <wave> [name1 name2 ...]
"""
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def background_mask(a):
    """True where the image is background."""
    if (a[..., 3] < 250).mean() > 0.2:  # the sheet has transparency: use it
        return a[..., 3] < 128
    rgb = a[..., :3].astype(np.int32)
    # the background colour: the median of the border
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    bg = np.median(border, axis=0)
    diff = np.abs(rgb - bg).sum(axis=2)
    near = diff < 60
    # flood fill from the border through near-background pixels (so light colours inside a sprite are kept)
    H, W = near.shape
    seen = np.zeros_like(near)
    stack = [(y, x) for x in range(W) for y in (0, H - 1)] + [(y, x) for y in range(H) for x in (0, W - 1)]
    while stack:
        y, x = stack.pop()
        if y < 0 or x < 0 or y >= H or x >= W or seen[y, x] or not near[y, x]:
            continue
        seen[y, x] = True
        stack.extend(((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)))
    return seen


def split_units(fg, min_px=40):
    """Column ranges of the units, left to right."""
    cols = fg.sum(axis=0)
    segs = []
    inside = False
    for x, v in enumerate(cols):
        if v > 0 and not inside:
            s = x
            inside = True
        elif v == 0 and inside:
            segs.append([s, x])
            inside = False
    if inside:
        segs.append([s, len(cols)])
    # merge segments separated by a hair (a sling cord, a flag) and drop specks
    out = []
    for s in segs:
        if out and s[0] - out[-1][1] < 4:
            out[-1][1] = s[1]
        else:
            out.append(s)
    return [s for s in out if fg[:, s[0]:s[1]].sum() >= min_px]


def grid_1d(edges, lo=2.5, hi=16.0):
    """Block size and phase along one axis from an edge-strength profile: the period whose comb best catches the
    edges (each candidate scored by how sharply the edges bunch at one phase)."""
    n = len(edges)
    xs = np.arange(n)
    best = None
    for p in np.arange(lo, hi, 0.01):
        ang = 2 * np.pi * xs / p
        c = (edges * np.cos(ang)).sum()
        s = (edges * np.sin(ang)).sum()
        score = np.hypot(c, s) / (edges.sum() + 1e-9)
        # prefer the fundamental: a multiple of the true period scores about as well, so damp larger periods
        score *= 1.0 - 0.012 * p
        if best is None or score > best[0]:
            best = (score, p, np.arctan2(s, c))
    score, p, ph = best
    phase = (ph / (2 * np.pi)) * p % p  # where an edge falls
    return float(p), float(phase), float(score)


def detect_grid(a, fg):
    rgb = a[..., :3].astype(np.float32)
    gx = np.abs(np.diff(rgb, axis=1)).sum(axis=2)
    gy = np.abs(np.diff(rgb, axis=0)).sum(axis=2)
    m = fg[:, 1:] | fg[:, :-1]
    ex = (gx * m).sum(axis=0)
    my = fg[1:, :] | fg[:-1, :]
    ey = (gy * my).sum(axis=1)
    # an edge between columns x and x+1 sits at x + 0.5
    px, phx, sx = grid_1d(np.concatenate([[0], ex]))
    py, phy, sy = grid_1d(np.concatenate([[0], ey]))
    # the two axes share one block size when they agree closely (square pixels)
    if abs(px - py) < 0.15 * max(px, py):
        p = (px * sx + py * sy) / (sx + sy)
        px = py = p
    return {"px": px, "py": py, "ox": phx, "oy": phy}


def dominant(cell):
    """The most common colour in a cell's centre (colours binned so compression noise falls together)."""
    q = (cell // 12).astype(np.int32)
    keys = q[..., 0] * 10000 + q[..., 1] * 100 + q[..., 2]
    vals, counts = np.unique(keys.ravel(), return_counts=True)
    k = vals[counts.argmax()]
    sel = keys == k
    return cell[sel].mean(axis=0)


def rebuild(a, fg, G, x0, x1):
    px, py, ox, oy = G["px"], G["py"], G["ox"], G["oy"]
    H = a.shape[0]
    ys = np.where(fg[:, x0:x1].any(axis=1))[0]
    y0, y1 = ys.min(), ys.max() + 1
    # grid lines covering the unit
    cx0 = int(np.floor((x0 - ox) / px)) - 1
    cx1 = int(np.ceil((x1 - ox) / px)) + 1
    cy0 = int(np.floor((y0 - oy) / py)) - 1
    cy1 = int(np.ceil((y1 - oy) / py)) + 1
    w, h = cx1 - cx0, cy1 - cy0
    out = np.zeros((h, w, 4), np.uint8)
    rgb = a[..., :3].astype(np.float32)
    for j in range(h):
        ya = oy + (cy0 + j) * py
        yb = ya + py
        for i in range(w):
            xa = ox + (cx0 + i) * px
            xb = xa + px
            # the cell's centre (inset a quarter each side) decides opacity and colour
            Y0, Y1 = int(round(max(0, ya))), int(round(min(H, yb)))
            X0, X1 = int(round(max(x0, xa))), int(round(min(x1, xb)))
            if Y1 <= Y0 or X1 <= X0:
                continue
            iy0, iy1 = int(round(ya + py * 0.25)), int(round(yb - py * 0.25))
            ix0, ix1 = int(round(xa + px * 0.25)), int(round(xb - px * 0.25))
            iy0, iy1 = max(0, iy0), min(H, max(iy0 + 1, iy1))
            ix0, ix1 = max(x0, ix0), min(x1, max(ix0 + 1, ix1))
            m = fg[iy0:iy1, ix0:ix1]
            # opaque when the cell's centre is art (blur spills outline colour into the cells around it)
            if m.size == 0 or m.mean() < 0.5:
                continue
            cell = rgb[iy0:iy1, ix0:ix1][m] if m.any() else rgb[Y0:Y1, X0:X1][fg[Y0:Y1, X0:X1]]
            c = dominant(cell.reshape(-1, 1, 3)[:, 0, :].reshape(-1, 1, 3)) if len(cell) else np.zeros(3)
            out[j, i, :3] = np.clip(c, 0, 255)
            out[j, i, 3] = 255
    # trim
    al = out[..., 3] > 0
    rows = np.where(al.any(axis=1))[0]
    cols = np.where(al.any(axis=0))[0]
    return out[rows.min():rows.max() + 1, cols.min():cols.max() + 1]


def tidy(sp, merge=10):
    """Merge near-identical shades and remove lone stray pixels (a single opaque pixel with no opaque neighbour)."""
    al = sp[..., 3] > 0
    cols = sp[al][:, :3].astype(np.int32)
    pal = []
    mapped = np.zeros_like(cols)
    for k, c in enumerate(cols):
        hit = None
        for p in pal:
            if np.abs(p - c).max() <= merge:
                hit = p
                break
        if hit is None:
            pal.append(c)
            hit = c
        mapped[k] = hit
    out = sp.copy()
    out[al, :3] = mapped
    H, W = al.shape
    for y in range(H):
        for x in range(W):
            if not al[y, x]:
                continue
            n = 0
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and al[yy, xx]:
                    n += 1
            if n == 0:
                out[y, x, 3] = 0
    return out, len(pal)


def main():
    src, wave = sys.argv[1], int(sys.argv[2])
    names = sys.argv[3:]
    im = Image.open(src).convert("RGBA")
    a = np.array(im)
    bgm = background_mask(a)
    fg = ~bgm
    G = detect_grid(a, fg)
    units = split_units(fg)
    od = os.path.join(ROOT, "design", "art", "w%03d" % wave)
    os.makedirs(od, exist_ok=True)
    meta = {"wave": wave, "source": os.path.basename(src), "grid": G, "sprites": []}
    checks = []
    for k, (x0, x1) in enumerate(units):
        nm = names[k] if k < len(names) else "unit%d" % k
        sp, ncol = tidy(rebuild(a, fg, G, x0, x1))
        img = Image.fromarray(sp, "RGBA")
        img.save(os.path.join(od, nm + ".png"))
        meta["sprites"].append({"name": nm, "w": img.width, "h": img.height, "colours": ncol})
        # the check: supplied crop beside the rebuilt sprite at the same scale
        ys = np.where(fg[:, x0:x1].any(axis=1))[0]
        crop = im.crop((x0, ys.min(), x1, ys.max() + 1))
        big = img.resize((int(round(img.width * G["px"])), int(round(img.height * G["py"]))), Image.NEAREST)
        checks.append((crop, big))
        print("%-18s %3dx%-3d  %d colours" % (nm, img.width, img.height, ncol))
    W = sum(max(c.width, b.width) + 12 for c, b in checks)
    H = max(c.height + b.height for c, b in checks) + 24
    sheet = Image.new("RGBA", (W, H), (236, 232, 224, 255))
    x = 0
    for c, b in checks:
        sheet.alpha_composite(c.convert("RGBA"), (x, 4))
        sheet.alpha_composite(b, (x, c.height + 16))
        x += max(c.width, b.width) + 12
    sheet.save(os.path.join(od, "_check.png"))
    with open(os.path.join(od, "sprites.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print("grid: %.2f x %.2f px per pixel, phase %.2f, %.2f" % (G["px"], G["py"], G["ox"], G["oy"]))


if __name__ == "__main__":
    main()
