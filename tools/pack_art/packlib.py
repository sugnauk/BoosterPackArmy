"""Drawing primitives for the booster pack wrappers: smooth (supersampled, no pixel filter) foil pouches.
Everything works on float RGBA numpy arrays in 0..1. Layout is in design units on a 240 x 384 pack, drawn at SS per
unit and cut back with Lanczos to the shipped OW x OH."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "assets", "fonts")
W, H = 240, 384      # design units
SS = 2.5             # canvas px per design unit
CW, CH = int(W * SS), int(H * SS)
OW, OH = 300, 480    # the shipped pack (the game draws it smooth, never nearest)
SEAL = 30 * SS       # crimped seal height, top and bottom
TEAR = 40 * SS       # the tear line (top strip comes off above it)

_fc = {}


def font(kind, px):
    name = {"title": "handjet-latin-700-normal.woff2", "body": "barlow-semi-condensed-latin-600-normal.woff2",
            "body5": "barlow-semi-condensed-latin-500-normal.woff2"}[kind]
    k = (name, px)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(os.path.join(FONTS, name), px)
    return _fc[k]


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def mix(a, b, t):
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def grid():
    y, x = np.mgrid[0:CH, 0:CW].astype(np.float32)
    return x / CW, y / CH


def blank():
    return np.zeros((CH, CW, 4), np.float32)


def over(dst, src):
    """src over dst (both premultiplied-free RGBA float)."""
    sa = src[..., 3:4]
    da = dst[..., 3:4]
    oa = sa + da * (1 - sa)
    rgb = (src[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    return np.concatenate([rgb, oa], -1)


def layer(rgb, alpha):
    rgb = np.broadcast_to(np.asarray(rgb, np.float32), (CH, CW, 3)) if np.ndim(rgb) == 1 else rgb
    return np.concatenate([rgb, alpha[..., None]], -1).astype(np.float32)


def to_img(a):
    a = np.clip(a, 0, 1)
    return Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA")


def from_img(im):
    return np.asarray(im.convert("RGBA"), np.float32) / 255.0


def mask_img(draw_fn):
    m = Image.new("L", (CW, CH), 0)
    draw_fn(ImageDraw.Draw(m))
    return np.asarray(m, np.float32) / 255.0


def blur(a, r):
    if a.ndim == 2:
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(r))
        return np.asarray(im, np.float32) / 255.0
    return np.stack([blur(a[..., i], r) for i in range(a.shape[-1])], -1)


# ----------------------------------------------------------------------------------------------------- the pouch
def pouch_mask(teeth=11 * SS, depth=5 * SS, side=3 * SS):
    """The pouch outline: a pillow body with straight sides and serrated (zig-zag) top and bottom edges, the top and
    bottom mirror images, every point and corner rounded."""
    pts = []
    n = max(2, int(round((CW - 2 * side) / teeth / 2)) * 2)  # (an even count: both ends a tooth's point)
    step = (CW - 2 * side) / n
    for i in range(n + 1):
        x = side + i * step
        pts.append((x, 0 if i % 2 == 0 else depth))
    # right side, gently waisted where the seal ends
    pts += [(CW - side, SEAL), (CW - side - 1.5 * SS, SEAL + 8 * SS), (CW - side - 1.5 * SS, CH - SEAL - 8 * SS),
            (CW - side, CH - SEAL)]
    for i in range(n, -1, -1):
        x = side + i * step
        pts.append((x, CH if i % 2 == 0 else CH - depth))
    pts += [(side, CH - SEAL), (side + 1.5 * SS, CH - SEAL - 8 * SS), (side + 1.5 * SS, SEAL + 8 * SS), (side, SEAL)]
    m = mask_img(lambda d: d.polygon(pts, fill=255))
    # softened: the teeth's points and the seal strips' corners rounded off (about 2 units), the edge antialiased
    m = blur(m, 2.0 * SS)
    m = np.clip((m - 0.5) / 0.16 + 0.5, 0, 1)
    # one seal, used twice: the bottom one, left-right symmetric, and its exact mirror at the top
    m = (m + m[:, ::-1]) * 0.5
    return mirror_seal(m)


def mirror_seal(a, rows=None):
    """The top `rows` (default: the top half) made the exact vertical mirror of the bottom ones."""
    a = a.copy()
    h = a.shape[0] // 2 if rows is None else rows
    a[:h] = a[::-1][:h]
    return a


def seal_zones(x, y):
    top = (y * CH < SEAL).astype(np.float32)
    bot = (y * CH > CH - 1 - SEAL).astype(np.float32)  # (the same rows as the top's, counted from the bottom)
    return top, bot


def crimp_ribs(x, period=4 * SS):
    """Vertical crimp ribs in the seals: a soft ridge every period px."""
    return 0.5 + 0.5 * np.cos((x * CW - (CW - 1) / 2) / period * 2 * math.pi)  # (symmetric about the centre)


def pillow(x, y):
    """The pouch's puffed body: darker toward the sides and the seals, a soft hot line down the left third."""
    sx = 1 - 0.55 * np.abs(x - 0.5) ** 2 * 4 * 0.5
    sy = 1 - 0.25 * (np.abs(y - 0.5) * 2) ** 4
    hot = np.exp(-((x - 0.3) / 0.06) ** 2) * 0.18
    return sx * sy, hot


def streaks(x, y, angle=0.55, seed=0, n=4, width=0.035):
    """Hard specular foil streaks: a few thin diagonal bands."""
    rng = np.random.default_rng(seed)
    u = x * math.cos(angle) + y * math.sin(angle) * (CH / CW)
    out = np.zeros_like(x)
    for i in range(n):
        c = rng.uniform(-0.1, 1.6)
        w = width * rng.uniform(0.4, 1.6)
        out += np.exp(-((u - c) / w) ** 2) * rng.uniform(0.35, 1.0)
    return np.clip(out, 0, 1)


def brushed(seed=1, amt=0.05):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (CH // 2, 1)).astype(np.float32)
    n = np.repeat(n, CW, 1)
    n = np.asarray(Image.fromarray(((n * 0.25 + 0.5).clip(0, 1) * 255).astype(np.uint8)).resize((CW, CH)), np.float32) / 255
    return (n - 0.5) * 2 * amt


def holo(x, y, freq=2.2, shift=0.0):
    """A rainbow holo field (hue runs diagonally), rgb."""
    t = (x * 0.8 + y * 1.0) * freq + shift + 0.15 * np.sin(x * 9 + y * 5)
    r = 0.5 + 0.5 * np.cos(2 * math.pi * (t + 0.0))
    g = 0.5 + 0.5 * np.cos(2 * math.pi * (t + 0.33))
    b = 0.5 + 0.5 * np.cos(2 * math.pi * (t + 0.66))
    return np.stack([r, g, b], -1)


def sunburst(x, y, cx, cy, rays=18, sharp=6, spin=0.0):
    a = np.arctan2((y - cy) * CH, (x - cx) * CW) + spin
    return (0.5 + 0.5 * np.cos(a * rays)) ** sharp


def radial(x, y, cx, cy, r, aspect=1.0):
    d = np.sqrt(((x - cx) * CW) ** 2 + ((y - cy) * CH * aspect) ** 2) / (r * CW)
    return np.exp(-d ** 2 * 2.2)


def noise(seed, scale=8, octaves=3):
    rng = np.random.default_rng(seed)
    acc = np.zeros((CH, CW), np.float32)
    amp = 1.0
    for o in range(octaves):
        s = scale * 2 ** o
        n = rng.random((max(2, CH * s // CW), s)).astype(np.float32)
        acc += amp * np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((CW, CH), Image.BICUBIC), np.float32) / 255
        amp *= 0.5
    return acc / (2 - 2 ** (1 - octaves))


# ----------------------------------------------------------------------------------------------------- text
def text_mask(s, f, track=0):
    """An L mask of the string, cropped to its ink (tracking in px between letters)."""
    w = sum(f.getbbox(c)[2] for c in s) + track * len(s) + 20
    h = f.size * 2
    m = Image.new("L", (int(w), int(h)), 0)
    d = ImageDraw.Draw(m)
    xx = 4
    for c in s:
        d.text((xx, 4), c, font=f, fill=255)
        xx += f.getlength(c) + track
    bb = m.getbbox() or (0, 0, 1, 1)
    return m.crop(bb)


def fit_text(s, kind, px, max_w, track=0):
    while px > 8:
        m = text_mask(s, font(kind, px), track)
        if m.width <= max_w:
            return m
        px -= 1
    return text_mask(s, font(kind, px), track)


def stamp_text(canvas, m, cx, cy, fill, stroke=None, sw=0, shadow=None, anchor="c"):
    """Put a text mask on the canvas, centred on cx (or left at cx if anchor 'l'); fill is rgb or a callable(h, w)
    -> rgb array (a gradient). stroke is an outline colour, sw its width in px."""
    x0 = int(cx - m.width / 2) if anchor == "c" else int(cx)
    y0 = int(cy - m.height / 2)
    sw = int(round(sw))
    pad = sw + 6
    big = Image.new("L", (m.width + 2 * pad, m.height + 2 * pad), 0)
    big.paste(m, (pad, pad))
    if shadow is not None:
        sh = np.asarray(big.filter(ImageFilter.GaussianBlur(sw + 3)), np.float32) / 255
        _blit_mask(canvas, sh * shadow[3], x0 - pad + shadow[4], y0 - pad + shadow[5], np.array(shadow[:3]))
    if stroke is not None and sw > 0:
        st = np.asarray(big.filter(ImageFilter.MaxFilter(2 * sw + 1)), np.float32) / 255
        _blit_mask(canvas, st, x0 - pad, y0 - pad, np.asarray(stroke))
    a = np.asarray(big, np.float32) / 255
    col = fill(a.shape[0], a.shape[1]) if callable(fill) else np.asarray(fill)
    _blit_mask(canvas, a, x0 - pad, y0 - pad, col)


def _blit_mask(canvas, a, x0, y0, col):
    h, w = a.shape
    X0, Y0 = max(0, x0), max(0, y0)
    X1, Y1 = min(canvas.shape[1], x0 + w), min(canvas.shape[0], y0 + h)
    if X1 <= X0 or Y1 <= Y0:
        return
    sub = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0][..., None]
    c = col[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] if np.ndim(col) == 3 else col
    region = canvas[Y0:Y1, X0:X1]
    da = region[..., 3:4]
    oa = sub + da * (1 - sub)
    region[..., :3] = (c * sub + region[..., :3] * da * (1 - sub)) / np.maximum(oa, 1e-6)
    region[..., 3:4] = oa


def vgrad(stops):
    """A callable fill: a vertical gradient through the given rgb stops."""
    def f(h, w):
        t = np.linspace(0, 1, h)[:, None, None]
        n = len(stops) - 1
        out = np.zeros((h, 1, 3))
        for i in range(n):
            lo, hi = i / n, (i + 1) / n
            k = np.clip((t - lo) / (hi - lo), 0, 1)
            sel = (t >= lo) & (t <= hi)
            out = np.where(sel, mix(stops[i], stops[i + 1], k), out)
        return np.repeat(out, w, 1)
    return f


GOLD_FILL = vgrad([hexc("fff4c8"), hexc("f0d27a"), hexc("c8962e"), hexc("f6dc8c")])
SILVER_FILL = vgrad([hexc("ffffff"), hexc("d8e0e8"), hexc("8a98a8"), hexc("e8eef4")])


def ramp(t, stops):
    """t (array 0..1) through rgb stops, evenly spaced."""
    t = np.clip(t, 0, 1)[..., None]
    n = len(stops) - 1
    out = np.zeros(t.shape[:-1] + (3,), np.float32) + np.asarray(stops[0])
    for i in range(n):
        k = np.clip((t - i / n) * n, 0, 1)
        out = np.where(t >= i / n, mix(stops[i], stops[i + 1], k), out)
    return out
