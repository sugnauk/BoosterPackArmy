#!/usr/bin/env python3
"""Turn a side-view unit (facing right) toward the other directions from the one drawing.

  E   the drawing                         W, SW, NW: mirrors of E, SE, NE
  SE  three-quarter toward the camera: the far (back) half of the body narrowed, as if turning toward us
  NE  three-quarter away: the near (front) half narrowed, the face covered with the hair colour
  S   toward the camera (front()): humanoids turned almost to face us, beasts and chariots foreshortened; nothing is
      mirrored (mirroring doubled shields, crests and heads). s_view() is the old mirrored attempt, kept for comparison
  N   away from the camera (back()): turned almost to show the back, the face in hair colour; beasts show the rump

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


def _shade(a, k):
    out = a.copy()
    m = out[..., 3] > 0
    out[..., :3][m] = (out[..., :3][m].astype(float) * k).astype(np.uint8)
    return out


def _shift(a, dx, dy, pad):
    """a on a canvas grown by pad on every side, moved by (dx, dy)."""
    H, W = a.shape[:2]
    out = np.zeros((H + pad * 2, W + pad * 2, 4), np.uint8)
    out[pad + dy:pad + dy + H, pad + dx:pad + dx + W] = a
    return out


def _over(*layers):
    out = np.zeros_like(layers[0])
    for l in layers:
        m = l[..., 3] > 0
        out[m] = l[m]
    return out


def beast_view(a, view, kind="beast"):
    """A beast (or a chariot's team) turned in depth, from its side view. Nothing is mirrored:
      - the body is foreshortened: the far end squeezed (the rear coming at us, the head going away)
      - the far-side legs show too, a step behind and above the near ones, in shadow, so the beast stands on four
        legs in depth instead of two in profile
      - going away, the head drops into the body's shadow."""
    a = crop(a)
    H, W = a.shape[:2]
    belly = int(H * 0.68)
    head_x = int(W * (0.45 if kind == "vehicle" else 0.62))
    squeeze = {"se": 0.72, "front": 0.5, "ne": 0.72, "back": 0.6}[view]
    toward = view in ("se", "front")
    if toward:
        b = narrow(a, 0, head_x, squeeze)  # the rear squeezed, the head and forequarters kept
    else:
        b = narrow(a, head_x, W, squeeze)  # the head and forequarters squeezed, the rump kept
    b = _clean(b)
    H, W2 = b.shape[:2]
    hx = int(head_x * squeeze) if toward else head_x
    legs = b.copy()
    legs[:belly] = 0
    pad = 4
    # the far legs: a step back (up the screen) and to the side, in shadow
    fdx = {"se": 2, "front": -4, "ne": -2, "back": 4}[view]
    far = _shift(_shade(legs, 0.62), fdx, -1 if view in ("front", "back") else -2, pad)
    body = _shift(b, 0, 0, pad)
    out = _over(far, body)
    if view == "back":
        # straight away from us: the head is hidden behind the shoulders; only the back of the head (ears) shows,
        # in shadow, past the hump
        H2, W3 = out.shape[:2]
        keep = pad + hx + max(2, int((W2 - hx) * 0.45))
        # a rounded shoulder, not a straight cut: rows far from the middle of the body end sooner
        ys = np.where(out[..., 3].any(axis=1))[0]
        y0, y1 = ys.min(), ys.max()
        mid = (y0 + y1) / 2.0
        half = max(1.0, (y1 - y0) / 2.0)
        for y in range(H2):
            d = (y - mid) / half
            out[y, keep - int(round(5 * d * d)):] = 0
        # and the drawing's own outline along it
        op = out[..., 3] > 0
        dark = out[op][:, :3].astype(int)
        oc = dark[np.argmin(dark.sum(axis=1))]
        edge = op & ~np.pad(op, ((0, 0), (0, 1)))[:, 1:]
        edge[:, :keep - 7] = False
        out[edge, :3] = oc
        return crop(out)
    if not toward:
        # the head turned away: in the body's shadow
        hd = np.zeros_like(out)
        hd[pad:pad + belly, pad + hx:pad + W2] = out[pad:pad + belly, pad + hx:pad + W2]
        m = hd[..., 3] > 0
        out[m] = _shade(hd, 0.8 if view == "ne" else 0.7)[m]
    return crop(out)


def se(a, kind="humanoid"):
    if kind == "beast":
        return beast_view(a, "se", kind)
    sx, hw = spine(a)
    return narrow(a, 0, int(sx), 0.55)


def ne(a, kind="humanoid"):
    if kind == "beast":
        return beast_view(a, "ne", kind)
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


def _join(back, front, overlap):
    """front laid over back, both standing on the same ground line; front starts `overlap` px before back's end."""
    H = max(back.shape[0], front.shape[0])
    W = back.shape[1] + front.shape[1] - overlap
    out = np.zeros((H, W, 4), np.uint8)

    def put(img, x0):
        y0 = H - img.shape[0]
        m = img[..., 3] > 0
        reg = out[y0:, x0:x0 + img.shape[1]]
        reg[m] = img[m]

    put(back, 0)
    put(front, back.shape[1] - overlap)
    return out


def _clean(a):
    return a[:, a[..., 3].any(axis=0)] if a[..., 3].any() else a


def front(a, kind="humanoid"):
    """Coming toward the camera (S), without mirroring anything (mirrors double shields, heads and crests):
    humanoids turn almost to face us (the far half of the body nearly hidden); beasts and chariots are foreshortened,
    the head and forelegs (the horses) in front of a squeezed body."""
    a = crop(a)
    if kind == "humanoid":
        sx, hw = spine(a)
        b = narrow(a, 0, int(sx), 0.32)
        sx2 = int(sx * 0.32)
        return narrow(b, sx2 + hw + 1, b.shape[1], 0.85)
    if kind == "beast":
        return beast_view(a, "front", kind)
    W = a.shape[1]
    if kind == "vehicle":
        # a chariot keeps its car and driver readable: the team of horses is what squeezes
        return narrow(a, int(W * 0.45), W, 0.4)
    return narrow(a, 0, int(W * 0.6), 0.3)


def back(a, kind="humanoid"):
    """Going away from the camera (N): humanoids turn almost to show their back (the face side nearly hidden, the head
    in hair or helmet colour); beasts and chariots show the rump with the head tucked behind the body."""
    a = crop(a)
    if kind == "humanoid":
        sx, hw = spine(a)
        b = narrow(a, int(sx) + 1, a.shape[1], 0.32)
        b = narrow(b, 0, max(0, int(sx) - hw), 0.85)
        return cover_face(b, int(a.shape[0] * 0.3))
    if kind == "beast":
        return beast_view(a, "back", kind)
    # a chariot going away: the team squeezed, the car and driver kept (the driver's face in hair colour)
    W = a.shape[1]
    cut = int(W * (0.45 if kind == "vehicle" else 0.6))
    if kind == "vehicle":
        return cover_face(narrow(a, cut, W, 0.4), int(a.shape[0] * 0.3))
    return narrow(a, cut, W, 0.3)


def all_views(a, kind=None):
    a = crop(a)
    E = a
    if kind is None:
        kind = "beast" if a.shape[1] > a.shape[0] * 1.15 else "humanoid"
    v = {"E": E, "SE": se(a, kind), "S": front(a, kind), "NE": ne(a, kind), "N": back(a, kind)}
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
        V = all_views(np.array(Image.open(p).convert("RGBA")), "vehicle" if any(k in p for k in ("chariot", "wagon", "siege", "cart")) else None)
        rows.append([V[d] for d in order])
    cell = max(max(max(x.shape[:2]) for x in r) for r in rows) * k + 12
    sheet = Image.new("RGBA", (cell * 8 + 10, cell * len(rows) + 10), (200, 196, 186, 255))
    for j, r in enumerate(rows):
        for i, v in enumerate(r):
            im = Image.fromarray(v, "RGBA")
            im = im.resize((im.width * k, im.height * k), Image.NEAREST)
            sheet.alpha_composite(im, (10 + i * cell + (cell - im.width) // 2, 10 + j * cell + cell - 12 - im.height))
    sheet.save(out)
