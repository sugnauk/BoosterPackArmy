"""Low-poly drawing for the HD 2D art (card backs, pack-opening effects): flat-shaded facets lit by the same key light as
the pack wrappers (tools/pack_art/wrapper.py), drawn supersampled and cut back with Lanczos, so every edge is crisp and
every facet catches the light the way the 3D cards and troop models do.

Points are (x, y, z) in layout units (y down, z toward the viewer); a Canvas scales them by `unit` px."""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LIGHT = np.array([-0.45, -0.65, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
HALF = LIGHT + np.array([0.0, 0.0, 1.0])
HALF = HALF / np.linalg.norm(HALF)
GOLD = [(74, 42, 6), (154, 106, 28), (224, 176, 74), (255, 240, 176), (255, 255, 255)]
SILVER = [(22, 24, 30), (78, 84, 98), (170, 178, 194), (236, 240, 248), (255, 255, 255)]
STEEL = [(12, 13, 18), (40, 44, 54), (96, 104, 120), (190, 198, 214), (255, 255, 255)]


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def normal(pts):
    """Newell's normal of a 3D polygon, turned toward the viewer."""
    n = np.zeros(3)
    for i in range(len(pts)):
        a = np.array(pts[i], float)
        b = np.array(pts[(i + 1) % len(pts)], float)
        n += [(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])]
    ln = np.linalg.norm(n)
    if ln < 1e-9:
        return np.array([0.0, 0.0, 1.0])
    n /= ln
    return -n if n[2] < 0 else n


def ramp(stops, t):
    t = min(1.0, max(0.0, t)) * (len(stops) - 1)
    i = min(len(stops) - 2, int(t))
    f = t - i
    a, b = stops[i], stops[i + 1]
    return tuple(a[k] + (b[k] - a[k]) * f for k in range(3))


def lit(n, base, kind="matte"):
    """A facet's colour: matte (painted stock), metal (a stop ramp: base is the stops), gem (glassy, hard highlight)."""
    lam = max(0.0, float(np.dot(n, LIGHT)))
    sp = max(0.0, float(np.dot(n, HALF)))
    if kind == "metal":
        return ramp(base, lam * 0.95 + sp ** 24 * 0.5)
    if kind == "gem":
        s = sp ** 30 * 0.9
        c = [base[k] * (0.32 + 0.85 * lam) for k in range(3)]
    elif kind == "flat":  # no light at all (emissive strips)
        return tuple(base)
    else:
        s = sp ** 16 * 0.16
        c = [base[k] * (0.42 + 0.72 * lam) for k in range(3)]
    return tuple(c[k] + (255 - c[k]) * s for k in range(3))


class Canvas:
    def __init__(self, w, h, unit=1.0, ss=3):
        """w x h layout units, unit px each, drawn ss times bigger."""
        self.w, self.h, self.unit, self.ss = w, h, unit, ss
        self.img = Image.new("RGBA", (int(round(w * unit * ss)), int(round(h * unit * ss))), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def xy(self, pts):
        k = self.unit * self.ss
        return [(p[0] * k, p[1] * k) for p in pts]

    def face(self, pts, base, kind="matte", alpha=255):
        """One flat facet (3D points, or 2D for a face toward the viewer)."""
        p3 = [(p[0], p[1], p[2] if len(p) > 2 else 0.0) for p in pts]
        c = lit(normal(p3), base, kind)
        col = tuple(int(round(min(255, max(0, v)))) for v in c) + (int(alpha),)
        xy = self.xy(p3)
        self.d.polygon(xy, fill=col)
        self.d.line(xy + [xy[0]], fill=col, width=1)  # close the hairline seams between neighbouring facets

    def flat(self, pts, col):
        xy = self.xy(pts)
        self.d.polygon(xy, fill=tuple(int(v) for v in col))

    def ink(self, pts, col, width):
        xy = self.xy(pts)
        self.d.line(xy + [xy[0]], fill=col, width=max(1, int(round(width * self.unit * self.ss))), joint="curve")

    def over(self, other, mask=None):
        """Lay another canvas (same size) over this one, optionally clipped by a mask canvas's alpha."""
        src = other.img
        if mask is not None:
            a = np.asarray(src, np.float32).copy()
            a[..., 3] *= np.asarray(mask.img, np.float32)[..., 3] / 255.0
            src = Image.fromarray(a.astype(np.uint8), "RGBA")
        self.img = Image.alpha_composite(self.img, src)
        self.d = ImageDraw.Draw(self.img)

    def glow(self, other, radius, strength=1.0):
        """Lay a blurred copy of another canvas over this one: its light spilling out."""
        b = other.img.convert("RGBa").filter(ImageFilter.GaussianBlur(radius * self.unit * self.ss)).convert("RGBA")
        ba = np.asarray(b, np.float32).copy()
        ba[..., 3] = np.minimum(255, ba[..., 3] * strength)
        self.img = Image.alpha_composite(self.img, Image.fromarray(ba.astype(np.uint8), "RGBA"))
        self.d = ImageDraw.Draw(self.img)

    def result(self, w=None, h=None):
        size = (w or int(round(self.w * self.unit)), h or int(round(self.h * self.unit)))
        im = self.img.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
        return im


# ---------------------------------------------------------------------------------------------------------- shapes
def rrect(x0, y0, x1, y1, r, seg=3, z=0.0):
    """A rounded rectangle as a polygon, seg facets per corner (seg=1 is a chamfer); same vertex count for any r."""
    r = max(0.001, r)
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90.0 * k / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return pts


def inset(x0, y0, x1, y1, r, d, seg=3, z=0.0):
    return rrect(x0 + d, y0 + d, x1 - d, y1 - d, max(0.001, r - d), seg, z)


def bevel_ring(cv, rings, base, kind="metal"):
    """A raised band between nested polygons of equal vertex count: rings = [(pts, z), ...] outer to inner."""
    for (A, za), (B, zb) in zip(rings, rings[1:]):
        n = len(A)
        for i in range(n):
            j = (i + 1) % n
            cv.face([(A[i][0], A[i][1], za), (A[j][0], A[j][1], za), (B[j][0], B[j][1], zb), (B[i][0], B[i][1], zb)], base, kind)


def facet_field(cv, x0, y0, x1, y1, step, cols, seed, amp=1.0, kind="matte", jitter=0.38):
    """A low-poly ground: a jittered grid cut into triangles, each a flat facet tilted by random heights.
    cols: a list of base colours picked at random per facet."""
    rnd = random.Random(seed)
    nx = int(math.ceil((x1 - x0) / step)) + 1
    ny = int(math.ceil((y1 - y0) / step)) + 1
    P = {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            edge = i in (0, nx) or j in (0, ny)
            jx = 0 if edge else rnd.uniform(-jitter, jitter) * step
            jy = 0 if edge else rnd.uniform(-jitter, jitter) * step
            P[i, j] = (x0 + i * step - step * 0.5 + jx, y0 + j * step - step * 0.5 + jy, rnd.uniform(0, amp * step))
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]
            tris = [(a, b, c), (a, c, d)] if (i + j) % 2 == 0 else [(a, b, d), (b, c, d)]
            for t in tris:
                cv.face(t, rnd.choice(cols), kind)


def star(cv, cx, cy, n, r1, r2, h, base, kind="metal", rot=-90.0):
    """A faceted star: every arm split along its ridge, the centre raised h."""
    pts = []
    for k in range(n * 2):
        a = math.radians(rot + 180.0 * k / n)
        r = r1 if k % 2 == 0 else r2
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a), 0.0))
    c = (cx, cy, h)
    for k in range(n * 2):
        cv.face([c, pts[k], pts[(k + 1) % (n * 2)]], base, kind)
    return [(p[0], p[1]) for p in pts]


def leaf(cv, cx, cy, ang, ln, wd, h, base, kind="metal"):
    """A leaf: a lozenge creased along its midrib (two facets)."""
    d = (math.cos(ang), math.sin(ang))
    p = (-d[1], d[0])
    tip = (cx + d[0] * ln / 2, cy + d[1] * ln / 2, h * 0.4)
    root = (cx - d[0] * ln / 2, cy - d[1] * ln / 2, h * 0.4)
    mid = (cx + d[0] * ln * 0.05, cy + d[1] * ln * 0.05, h)
    s1 = (cx + p[0] * wd / 2, cy + p[1] * wd / 2, 0.0)
    s2 = (cx - p[0] * wd / 2, cy - p[1] * wd / 2, 0.0)
    for t in ((tip, s1, mid), (s1, root, mid), (root, s2, mid), (s2, tip, mid)):
        cv.face(t, base, kind)


def wreath(cv, cx, cy, r, base, leaves=7, size=1.0, kind="metal", span=150.0, start=22.0):
    """Two laurel branches rising from the bottom of a circle: a faceted stem and creased lozenge leaves in pairs."""
    for side in (-1, 1):
        steps = leaves * 3
        for k in range(steps):  # the stem, a thin ridged strip
            a0 = math.radians(90 + side * (start * 0.6 + span * k / steps))
            a1 = math.radians(90 + side * (start * 0.6 + span * (k + 1) / steps))
            w = 0.38 * size * (1.0 - 0.5 * k / steps)
            p = [(cx + (r + dw) * math.cos(a), cy + (r + dw) * math.sin(a), z)
                 for a, dw, z in ((a0, -w, 0.0), (a1, -w, 0.0), (a1, 0.0, 0.5), (a0, 0.0, 0.5))]
            q = [(cx + (r + dw) * math.cos(a), cy + (r + dw) * math.sin(a), z)
                 for a, dw, z in ((a0, 0.0, 0.5), (a1, 0.0, 0.5), (a1, w, 0.0), (a0, w, 0.0))]
            cv.face(p, base, kind)
            cv.face(q, base, kind)
        for k in range(leaves):
            t = k / max(1, leaves - 1)
            a = math.radians(90 + side * (start + t * span))
            px, py = cx + r * math.cos(a), cy + r * math.sin(a)
            tx, ty = -math.sin(a) * side, math.cos(a) * side       # along the stem, toward its tip
            rx, ry = math.cos(a), math.sin(a)                      # outward
            s = size * (1.0 - 0.3 * t)
            for out in (1, -1):
                dx, dy = tx * 0.78 + rx * 0.62 * out, ty * 0.78 + ry * 0.62 * out
                ln = 5.2 * s
                leaf(cv, px + dx * ln * 0.5, py + dy * ln * 0.5, math.atan2(dy, dx), ln, 2.3 * s, 1.0 * s, base, kind)
        # the tip leaf, along the stem
        a = math.radians(90 + side * (start + span + 5))
        px, py = cx + r * math.cos(a), cy + r * math.sin(a)
        tx, ty = -math.sin(a) * side, math.cos(a) * side
        s = size * 0.7
        leaf(cv, px + tx * 2.4 * s, py + ty * 2.4 * s, math.atan2(ty, tx), 5.0 * s, 2.2 * s, 1.0 * s, base, kind)


def brilliant(cv, cx, cy, r, base, h=2.2, table=0.55, kind="gem", tint=None, seed=0, table_col=None):
    """A round brilliant seen from above: an octagonal table, star facets and upper-girdle facets."""
    rnd = random.Random(seed)
    T = [(cx + r * table * math.cos(math.radians(22.5 + 45 * i)), cy + r * table * math.sin(math.radians(22.5 + 45 * i)), h)
         for i in range(8)]
    G = [(cx + r * math.cos(math.radians(22.5 + 22.5 * i)), cy + r * math.sin(math.radians(22.5 + 22.5 * i)), 0.0)
         for i in range(16)]

    def col():
        if not tint:
            return base
        t = rnd.choice(tint)
        f = rnd.uniform(0.0, 0.45)
        return tuple(base[k] * (1 - f) + t[k] * f for k in range(3))

    for i in range(8):
        a, b = T[i], T[(i + 1) % 8]
        gm = G[(2 * i + 1) % 16]
        cv.face([a, b, gm], col(), kind)
        cv.face([a, G[(2 * i) % 16], G[(2 * i + 1) % 16]], col(), kind)
        cv.face([a, G[(2 * i - 1) % 16], G[(2 * i) % 16]], col(), kind)
    cv.face(T, table_col or col(), kind)


IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=0
mipmaps/generate=true
process/fix_alpha_border=true
"""


def save(img, path, quant=False):
    """Save a PNG and make sure Godot imports it with mipmaps (the game draws this art smooth at any size).
    quant: to a 256-colour palette (a quarter of the bytes; for flat facets only: it bands soft glows)."""
    if quant:
        img = img.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    img.save(path, optimize=True)
    imp = path + ".import"
    if not os.path.exists(imp):
        open(imp, "w").write(IMPORT)
        return
    s = open(imp).read()
    if "mipmaps/generate=false" in s:
        open(imp, "w").write(s.replace("mipmaps/generate=false", "mipmaps/generate=true"))
