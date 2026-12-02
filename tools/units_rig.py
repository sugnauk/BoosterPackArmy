"""Part rigging for the campaign's single-pose pixel art (used by tools/animate_sprites.py).

A sprite is split into parts that turn about joints:
  humanoids: each leg (found from the feet on the ground) swings from the hip; the upper body (with its weapon) turns
             about the waist; a pelvis band stays put so the joints never open a gap.
  beasts:    each leg swings from the belly line; the body rocks about its middle.
Parts are rotated with RotSprite (scale up 8x with Scale2x, rotate with nearest-neighbour, sample back down), so turned
parts stay clean pixel art: no blur, no new colours, no broken outlines.
"""
import math

import numpy as np
from PIL import Image


# ------------------------------------------------------------------ RotSprite
def scale2x(a):
    """EPX/Scale2x: double the image, keeping diagonal edges smooth (no new colours)."""
    H, W = a.shape[:2]
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")
    P = p[1:-1, 1:-1]
    A = p[:-2, 1:-1]  # up
    B = p[1:-1, 2:]   # right
    C = p[1:-1, :-2]  # left
    D = p[2:, 1:-1]   # down

    def eq(x, y):
        return (x == y).all(axis=-1)

    e0 = np.where((eq(C, A) & ~eq(C, D) & ~eq(A, B))[..., None], A, P)
    e1 = np.where((eq(A, B) & ~eq(A, C) & ~eq(B, D))[..., None], B, P)
    e2 = np.where((eq(D, C) & ~eq(D, B) & ~eq(C, A))[..., None], C, P)
    e3 = np.where((eq(B, D) & ~eq(B, A) & ~eq(D, C))[..., None], D, P)
    out = np.zeros((H * 2, W * 2, a.shape[2]), a.dtype)
    out[0::2, 0::2] = e0
    out[0::2, 1::2] = e1
    out[1::2, 0::2] = e2
    out[1::2, 1::2] = e3
    return out


def rotsprite(layer, pivot, deg):
    """Rotate a full-frame RGBA layer by deg (positive: counter-clockwise on screen) about pivot (x, y)."""
    if abs(deg) < 0.5:
        return layer
    big = scale2x(scale2x(scale2x(layer)))  # 8x
    im = Image.fromarray(big, "RGBA")
    px, py = pivot
    im = im.rotate(deg, resample=Image.NEAREST, center=(px * 8 + 4, py * 8 + 4))
    b = np.array(im)
    # sample each 8x8 cell near its centre
    return b[4::8, 4::8].copy()


def shift(layer, dx, dy):
    out = np.zeros_like(layer)
    H, W = layer.shape[:2]
    ys0, ys1 = max(0, dy), min(H, H + dy)
    xs0, xs1 = max(0, dx), min(W, W + dx)
    out[ys0:ys1, xs0:xs1] = layer[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out


def over(*layers):
    out = np.zeros_like(layers[0])
    for l in layers:
        m = l[..., 3] > 0
        out[m] = l[m]
    return out


# ------------------------------------------------------------------ splitting
def feet_runs(a, row):
    """Opaque column runs on a row: the legs where they meet the ground."""
    r = a[row, :, 3] > 0
    runs = []
    x = 0
    W = len(r)
    while x < W:
        if r[x]:
            s = x
            while x < W and r[x]:
                x += 1
            runs.append((s, x - 1))
        x += 1
    return runs


def split_humanoid(a, top, bot, hip):
    """-> (upper, pelvis, legs[list of (layer, hip_x)]) as full-frame layers."""
    H, W = a.shape[:2]
    upper = a.copy()
    upper[hip:] = 0
    pelvis = np.zeros_like(a)
    pelvis[hip:hip + 2] = a[hip:hip + 2]
    lower = a.copy()
    lower[:hip + 2] = 0
    runs = feet_runs(a, bot - 1)
    if len(runs) < 2:
        runs = feet_runs(a, bot - 3)
    legs = []
    if len(runs) >= 2:
        # the two outermost foot runs are the two legs; each pixel of the lower body goes to the nearer foot's column
        r0, r1 = runs[0], runs[-1]
        c0, c1 = (r0[0] + r0[1]) / 2.0, (r1[0] + r1[1]) / 2.0
        mid = (c0 + c1) / 2.0
        L0 = np.zeros_like(a)
        L1 = np.zeros_like(a)
        L0[:, :int(math.floor(mid)) + 1] = lower[:, :int(math.floor(mid)) + 1]
        L1[:, int(math.floor(mid)) + 1:] = lower[:, int(math.floor(mid)) + 1:]
        legs = [(L0, c0), (L1, c1)]  # back leg (left), front leg (right)
    else:
        legs = [(lower, W / 2.0)]
    return upper, pelvis, legs


def split_beast(a, top, bot, belly, vehicle=False):
    """-> (body, legs[list of (layer, hip_x)]). On a vehicle, wide runs (wheels, a wagon bed) stay put; on an
    animal every run on the ground is a leg, however thick."""
    body = a.copy()
    body[belly + 1:] = 0
    lower = a.copy()
    lower[:belly + 1] = 0
    runs = feet_runs(a, bot - 1)
    if len(runs) < 2:
        runs = feet_runs(a, bot - 3)
    legs = []
    static = np.zeros_like(a)
    if len(runs) >= 2:
        bounds = [(runs[i][1] + runs[i + 1][0]) // 2 for i in range(len(runs) - 1)]
        edges = [0] + [b + 1 for b in bounds] + [a.shape[1]]
        for i, r in enumerate(runs):
            L = np.zeros_like(a)
            L[:, edges[i]:edges[i + 1]] = lower[:, edges[i]:edges[i + 1]]
            if not vehicle or r[1] - r[0] + 1 <= 5:
                legs.append((L, (r[0] + r[1]) / 2.0))  # a hoof or paw: it swings
            else:
                static = over(static, L)  # a wheel or a wide base: it stays
    else:
        static = lower
    body = over(body, static)
    return body, legs


def drop_specks(a, min_px=4):
    """Remove tiny islands of pixels (left by a turned part): connected groups smaller than min_px."""
    op = a[..., 3] > 0
    H, W = op.shape
    seen = np.zeros_like(op)
    out = a.copy()
    for y in range(H):
        for x in range(W):
            if not op[y, x] or seen[y, x]:
                continue
            stack = [(y, x)]
            comp = []
            seen[y, x] = True
            while stack:
                cy, cx = stack.pop()
                comp.append((cy, cx))
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < H and 0 <= nx < W and op[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            stack.append((ny, nx))
            if len(comp) < min_px:
                for cy, cx in comp:
                    out[cy, cx] = 0
    return out


def fill_joint(out, base, y0, y1, passes=3):
    """Close holes a turned part opened at a joint: in rows y0..y1, a pixel that was solid in the original drawing
    and now sits between solid pixels takes the colour of its neighbour above (else beside)."""
    o = out.copy()
    H, W = o.shape[:2]
    for _ in range(passes):
        changed = False
        for y in range(max(1, y0), min(H - 1, y1 + 1)):
            for x in range(1, W - 1):
                if o[y, x, 3] or not base[y, x, 3]:
                    continue
                n = [o[y - 1, x], o[y, x - 1], o[y, x + 1], o[y + 1, x]]
                solid = [c for c in n if c[3]]
                if len(solid) >= 2:
                    o[y, x] = n[0] if n[0][3] else solid[0]
                    changed = True
        if not changed:
            break
    return o
