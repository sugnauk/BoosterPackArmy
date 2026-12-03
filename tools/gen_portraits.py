#!/usr/bin/env python3
"""Card art: one detailed, semi-real pixel "photo-art" bust per card group (assets/gen/cardart/<key>.png, 128x112).

The art inside the trading-card frames (design/cards/ref_*.png): heroic busts in three-quarter view, chin up and
looking up and off to the right, under a warm key light with coloured rim lights, in front of a glowing god-ray backdrop
whose mood follows the unit's age (ages I-III warm and sunlit, IV-V fire red and gold, VI-VIII smoky neon, IX cold
blue-violet sci-fi). Beasts get a snarling head-and-neck bust, machines a low-angle hero shot. Nothing is taken from the
game's sprites: every bust is modelled and lit from scratch.

How it works: a small software renderer (numpy). Every bust is built from signed-distance primitives (ellipsoids,
round cones, round boxes, cylinders, tori, blades; smooth unions, carves and clipping planes) grouped into parts (body,
cuirass, head, hair, beard, helmet, weapon, mount, ...). Each part is sphere-traced inside its own screen box and the
parts are depth-composited. Shading is per pixel from the normals: wrapped Lambert key light with a warm subsurface
terminator on skin, a fill, two coloured rim lights, Blinn specular plus an environment reflection on metal,
screen-space ambient occlusion, crevice darkening and screen-space cast shadows, and procedural textures (hair strands,
fur, mail, lamellar, cloth folds, scales, chitin, brushed metal, stone, camouflage). Faces get painted detail (iris and
catch-lights, blush, stubble, war paint, scars). The picture is rendered at 3x, graded, downsampled and quantised to a
48-colour palette with light ordered dithering.

Live loops (--live): a 12-frame seamless strip (<key>_live.png, 12 x 128x112, left to right) like a moving photo:
breathing, a slow head turn, hair / cape / banner / wing sway, a blink, a slight camera push-in with a slower backdrop
(parallax), a rim-light sweep, turning god rays and drifting embers, sparks, snow or motes. All motion is periodic over
the 12 frames and the palette is shared by the frames. By default commanders, monsters, campaign bosses and recruits of
base rarity epic or higher get one; --live-all makes one for every key. Live frames render at 2x to keep time sane.

Who looks like what comes from the data: recruits (data/deck/recruits.json), enemy faction units and commanders
(data/deck/factions.json; commanders also use the leader specs in tools/gen_leaders.py), era basics
(data/deck/run.json), monsters (data/deck/monsters.json) and the campaign stages' units and bosses
(design/campaign/roster.csv + data/deck/campaign.json roles). Names, roles, culture and age pick the headgear, armour,
weapon, beast or machine; skin, hair, beard, age, scars and war paint vary deterministically per key.

Keys: the card's stats "group", lowercased, every non [a-z0-9] char -> "_": rec_<id>, <fid>_<u>, cmd_<fid>,
basic_<era>_<u>, <monster id>, w<wave>_<unit or boss name>. Also writes assets/gen/cardart/cardart.json
(key -> {"name", "kind": human|beast|machine, "live": bool}).

Usage: python3 tools/gen_portraits.py [--live] [--live-all] [--only SUBSTR,...] [--keys K1,K2] [--sheet out.png]
                                      [--jobs N] [--scale 3] [--list]
       then: godot --headless --import
"""
import csv
import hashlib
import json
import math
import os
import re
import sys
import time
from multiprocessing import Pool

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "gen", "cardart")
AW, AH = 128, 112
SS = 3
LIVE_SS = 2
FRAMES = 12


# =====================================================================================================================
#  math helpers
# =====================================================================================================================
def rot(yaw=0.0, pitch=0.0, roll=0.0):
    """Rotation matrix (degrees). Screen: x right, y down, z toward the viewer. yaw turns +z toward +x, pitch > 0 turns
    +z toward -y (up), roll > 0 turns +x toward +y."""
    a, b, c = math.radians(yaw), math.radians(pitch), math.radians(roll)
    Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Ry @ Rx @ Rz


def align(v):
    """A rotation taking local +y to the direction v."""
    v = np.asarray(v, float)
    v = v / (np.linalg.norm(v) + 1e-9)
    y = np.array([0.0, 1.0, 0.0])
    ax = np.cross(y, v)
    s = np.linalg.norm(ax)
    c = float(np.dot(y, v))
    if s < 1e-6:
        return np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    ax = ax / s
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + s * K + (1 - c) * (K @ K)


def nrm(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def mix(a, b, t):
    return a + (b - a) * t


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def col(c):
    return np.array(c[:3], float) / 255.0


def hx(s):
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)


class Rng:
    def __init__(self, seed):
        self.r = np.random.RandomState(seed % (2 ** 31))

    def f(self, a=0.0, b=1.0):
        return float(self.r.uniform(a, b))

    def i(self, a, b):
        return int(self.r.randint(a, b + 1))

    def pick(self, seq):
        return seq[int(self.r.randint(0, len(seq)))]

    def chance(self, p):
        return self.r.uniform() < p


# ---------------------------------------------------------------- value noise (3-D, vectorised)
_PERM = np.random.RandomState(7).permutation(256)
_PERM = np.concatenate([_PERM, _PERM])
_GR = np.random.RandomState(11).uniform(-1, 1, 256)


def _h(ix, iy, iz):
    return _GR[_PERM[(_PERM[(_PERM[ix & 255] + iy) & 255] + iz) & 255]]


def vnoise(x, y, z):
    ix, iy, iz = np.floor(x).astype(int), np.floor(y).astype(int), np.floor(z).astype(int)
    fx, fy, fz = x - ix, y - iy, z - iz
    ux, uy, uz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    r = 0
    a = mix(mix(_h(ix, iy, iz), _h(ix + 1, iy, iz), ux), mix(_h(ix, iy + 1, iz), _h(ix + 1, iy + 1, iz), ux), uy)
    b = mix(mix(_h(ix, iy, iz + 1), _h(ix + 1, iy, iz + 1), ux), mix(_h(ix, iy + 1, iz + 1), _h(ix + 1, iy + 1, iz + 1), ux), uy)
    r = mix(a, b, uz)
    return r


def fbm(x, y, z, oct=3):
    s, a, t = 1.0, 0.5, 0
    for _ in range(oct):
        t = t + a * vnoise(x * s, y * s, z * s)
        s *= 2.03
        a *= 0.5
    return t


def noise2(shape, scale, seed):
    """Smooth 2-D noise field in [-1, 1] (for backdrops)."""
    r = np.random.RandomState(seed % (2 ** 31))
    h, w = shape
    g = r.uniform(-1, 1, (int(h / scale) + 3, int(w / scale) + 3))
    out = ndimage.zoom(g, scale, order=3)[:h, :w]
    return out / (np.abs(out).max() + 1e-9)


# =====================================================================================================================
#  SDF primitives
# =====================================================================================================================
class Prim:
    __slots__ = ("kind", "a", "c", "Rt", "mat", "k", "op", "bc", "br", "disp", "tex", "fo", "fRt", "fs")

    def __init__(self, kind, a, c, R, mat, k, op, br, disp=None):
        self.kind, self.a, self.c = kind, a, np.asarray(c, float)
        self.Rt = np.asarray(R, float).T
        self.mat, self.k, self.op = mat, k, op
        self.bc, self.br = np.asarray(c, float), br
        self.disp = disp
        self.fo, self.fRt, self.fs = self.c, self.Rt, 1.0

    def tlocal(self, x, y, z):
        """Texture coordinates: the position in the builder frame the primitive was made in (head, body, ...)."""
        dx, dy, dz = x - self.fo[0], y - self.fo[1], z - self.fo[2]
        R = self.fRt
        k = 1.0 / self.fs
        return ((R[0, 0] * dx + R[0, 1] * dy + R[0, 2] * dz) * k, (R[1, 0] * dx + R[1, 1] * dy + R[1, 2] * dz) * k,
                (R[2, 0] * dx + R[2, 1] * dy + R[2, 2] * dz) * k)

    def local(self, x, y, z):
        dx, dy, dz = x - self.c[0], y - self.c[1], z - self.c[2]
        R = self.Rt
        return (R[0, 0] * dx + R[0, 1] * dy + R[0, 2] * dz, R[1, 0] * dx + R[1, 1] * dy + R[1, 2] * dz,
                R[2, 0] * dx + R[2, 1] * dy + R[2, 2] * dz)

    def sdf(self, x, y, z):
        lx, ly, lz = self.local(x, y, z)
        a = self.a
        k = self.kind
        if k == "ell":
            rx, ry, rz = a
            k0 = np.sqrt((lx / rx) ** 2 + (ly / ry) ** 2 + (lz / rz) ** 2)
            k1 = np.sqrt((lx / rx ** 2) ** 2 + (ly / ry ** 2) ** 2 + (lz / rz ** 2) ** 2)
            d = k0 * (k0 - 1.0) / (k1 + 1e-9)
        elif k == "cone":  # round cone along local +y from 0 to h, radii r1 -> r2
            r1, r2, h = a
            qx = np.sqrt(lx * lx + lz * lz)
            b = (r1 - r2) / h
            aa = math.sqrt(max(1e-9, 1 - b * b))
            kk = qx * (-b) + ly * aa
            d = np.where(kk < 0, np.sqrt(qx * qx + ly * ly) - r1,
                         np.where(kk > aa * h, np.sqrt(qx * qx + (ly - h) ** 2) - r2, qx * aa + ly * b - r1))
        elif k == "box":
            bx, by, bz, r = a
            qx, qy, qz = np.abs(lx) - bx, np.abs(ly) - by, np.abs(lz) - bz
            d = (np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
                 + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r)
        elif k == "cyl":  # along local y, radius r, half-height h, rounding e
            r, h, e = a
            dx = np.sqrt(lx * lx + lz * lz) - r + e
            dy = np.abs(ly) - h + e
            d = np.minimum(np.maximum(dx, dy), 0) + np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dy, 0) ** 2) - e
        elif k == "tor":  # in local xz plane
            R, r = a
            q = np.sqrt(lx * lx + lz * lz) - R
            d = np.sqrt(q * q + ly * ly) - r
        elif k == "plane":  # half-space: keep local y < 0 side as "inside"
            d = ly
        elif k == "wedge":  # a blade: flattened diamond in local xy, thickness z
            w, h, t = a
            ly2 = ly - h * 0.5
            d2 = (np.abs(lx) / w + np.abs(ly2) / (h * 0.5) - 1) * min(w, h * 0.5) * 0.7
            d = np.maximum(d2, np.abs(lz) - t)
        else:
            raise ValueError(k)
        if self.disp is not None:
            d = d + self.disp(lx, ly, lz)
        return d


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


class Part:
    """A group of primitives combined into one SDF and traced as a unit."""

    def __init__(self, name, order=0):
        self.name = name
        self.prims = []
        self.order = order

    def add(self, p):
        self.prims.append(p)
        return p

    def sdf(self, x, y, z, want_mat=False):
        d = None
        mid = None
        for i, p in enumerate(self.prims):
            di = p.sdf(x, y, z)
            if p.op == "add":
                if d is None:
                    d = di
                    if want_mat:
                        mid = np.full(di.shape, i, np.int32)
                else:
                    if want_mat:
                        mid = np.where(di < d + (p.k * 0.25 if p.k > 0 else 0), i, mid)
                    d = smin(d, di, p.k)
            elif p.op == "sub":
                if want_mat:
                    mid = np.where(-di > d, i, mid)
                d = smax(d, -di, p.k)
            elif p.op == "int":
                d = smax(d, di, p.k)
            elif p.op == "paint":  # recolour where inside (no geometry)
                if want_mat:
                    mid = np.where(di < 0, i, mid)
        return (d, mid) if want_mat else d

    def bounds(self):
        lo = np.array([1e9, 1e9, 1e9])
        hi = -lo
        for p in self.prims:
            if p.op != "add":
                continue
            lo = np.minimum(lo, p.bc - p.br)
            hi = np.maximum(hi, p.bc + p.br)
        return lo, hi


# =====================================================================================================================
#  the builder: parts with a current frame (for heads, helmets, mounts ...)
# =====================================================================================================================
class Build:
    def __init__(self):
        self.parts = []
        self.mats = []
        self.mat_ix = {}
        self.cur = None
        self.R = np.eye(3)
        self.o = np.zeros(3)
        self.s = 1.0
        self.emis = []

    def mat(self, name, **kw):
        if name in self.mat_ix:
            return self.mat_ix[name]
        m = {"name": name, "col": (0.5, 0.5, 0.5), "kind": "cloth", "spec": 0.1, "shin": 12, "tex": None, "tex_amp": 0.0,
             "tex_scale": 10.0, "emit": 0.0, "rim": 1.0, "metal": 0.0, "sheen": 0.0}
        m.update(kw)
        m["col"] = np.asarray(m["col"], float)
        if m["col"].max() > 1.5:
            m["col"] = m["col"] / 255.0
        self.mats.append(m)
        self.mat_ix[name] = len(self.mats) - 1
        return self.mat_ix[name]

    def part(self, name, order=0):
        self.cur = Part(name, order)
        self.parts.append(self.cur)
        return self.cur

    def frame(self, o=(0, 0, 0), R=None, s=1.0):
        self.o = np.asarray(o, float)
        self.R = np.eye(3) if R is None else np.asarray(R, float)
        self.s = s

    def _w(self, p):
        return self.o + self.R @ (np.asarray(p, float) * self.s)

    def _p(self, kind, a, c, R, mat, k, op, br, disp=None):
        Rw = self.R @ (np.eye(3) if R is None else np.asarray(R, float))
        if disp is not None:
            s0, f0 = self.s, disp
            disp = (lambda f, s1: (lambda x, y, z: f(x / s1, y / s1, z / s1) * s1))(f0, s0)
        p = Prim(kind, a, self._w(c), Rw, mat, k * self.s, op, br * self.s, disp)
        p.fo, p.fRt, p.fs = self.o.copy(), self.R.T.copy(), self.s
        return self.cur.add(p)

    def ell(self, c, r, mat, R=None, k=0.0, op="add", disp=None):
        r = tuple(x * self.s for x in r)
        return self._p("ell", r, c, R, mat, k, op, max(r) / self.s, disp)

    def cone(self, a, b, r1, r2, mat, k=0.0, op="add", disp=None):
        a, b = np.asarray(a, float), np.asarray(b, float)
        h = float(np.linalg.norm(b - a))
        R = align(b - a)
        p = self._p("cone", (r1 * self.s, r2 * self.s, h * self.s), a, R, mat, k, op, (h + max(r1, r2)) , disp)
        p.bc = self._w((a + b) / 2)
        p.br = (h / 2 + max(r1, r2)) * self.s
        return p

    def box(self, c, b, mat, R=None, r=0.0, k=0.0, op="add", disp=None):
        a = (b[0] * self.s, b[1] * self.s, b[2] * self.s, r * self.s)
        return self._p("box", a, c, R, mat, k, op, math.sqrt(b[0] ** 2 + b[1] ** 2 + b[2] ** 2) + r, disp)

    def cyl(self, c, r, h, mat, R=None, e=0.0, k=0.0, op="add", disp=None):
        return self._p("cyl", (r * self.s, h * self.s, e * self.s), c, R, mat, k, op, math.sqrt(r * r + h * h), disp)

    def tor(self, c, R0, r, mat, R=None, k=0.0, op="add", disp=None):
        return self._p("tor", (R0 * self.s, r * self.s), c, R, mat, k, op, R0 + r, disp)

    def plane(self, c, normal, mat=0, k=0.0, op="int"):
        """Keep the side the normal points away from (op int) or carve the side it points to (op sub)."""
        R = align(normal)
        return self._p("plane", (), c, R, mat, k, op, 0.0)

    def wedge(self, c, w, h, t, mat, R=None, k=0.0, op="add"):
        return self._p("wedge", (w * self.s, h * self.s, t * self.s), c, R, mat, k, op, max(w, h) + t)


# =====================================================================================================================
#  renderer
# =====================================================================================================================
class Cam:
    """Pixel grid <-> world. World y spans [-1, 1] over the picture height (before zoom); x spans +-W/H."""

    def __init__(self, W, H, zoom=1.0, ox=0.0, oy=0.0):
        self.W, self.H, self.zoom, self.ox, self.oy = W, H, zoom, ox, oy
        self.px = 2.0 / (H * zoom)

    def to_world(self, ix, iy):
        return ((ix + 0.5) - self.W / 2) * self.px + self.ox, ((iy + 0.5) - self.H / 2) * self.px + self.oy

    def to_pix(self, x, y):
        return (x - self.ox) / self.px + self.W / 2, (y - self.oy) / self.px + self.H / 2


def trace_part(part, cam, steps=64):
    """Sphere-trace a part inside its screen box. Returns per hit pixel: index, position, normal, prim id, local pos."""
    lo, hi = part.bounds()
    W, H = cam.W, cam.H
    a0, b0 = cam.to_pix(lo[0], lo[1])
    a1, b1 = cam.to_pix(hi[0], hi[1])
    x0, x1 = max(0, int(a0) - 1), min(W, int(a1) + 2)
    y0, y1 = max(0, int(b0) - 1), min(H, int(b1) + 2)
    if x1 <= x0 or y1 <= y0:
        return None
    ys, xs = np.mgrid[y0:y1, x0:x1]
    X, Y = cam.to_world(xs.ravel().astype(float), ys.ravel().astype(float))
    pix = ys.ravel() * W + xs.ravel()
    zf, zb = hi[2] + 0.02, lo[2] - 0.02
    t = np.zeros(X.shape)
    act = np.arange(X.size)
    hit = np.zeros(X.size, bool)
    eps = cam.px * 0.2
    for _ in range(steps):
        if act.size == 0:
            break
        d = part.sdf(X[act], Y[act], zf - t[act])
        t[act] += np.maximum(d * 0.9, eps * 0.4)
        h = d < eps
        hit[act[h]] = True
        gone = h | (zf - t[act] < zb)
        act = act[~gone]
    hi_ix = np.nonzero(hit)[0]
    if hi_ix.size == 0:
        return None
    X, Y, Z = X[hi_ix], Y[hi_ix], zf - t[hi_ix]
    e = cam.px * 0.4
    k1 = part.sdf(X + e, Y - e, Z - e)
    k2 = part.sdf(X - e, Y - e, Z + e)
    k3 = part.sdf(X - e, Y + e, Z - e)
    k4 = part.sdf(X + e, Y + e, Z + e)
    nx = k1 - k2 - k3 + k4
    ny = -k1 - k2 + k3 + k4
    nz = -k1 + k2 - k3 + k4
    ln = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    _, mid = part.sdf(X, Y, Z, want_mat=True)
    lx = np.zeros(X.shape)
    ly = np.zeros(X.shape)
    lz = np.zeros(X.shape)
    for i in np.unique(mid):
        m = mid == i
        a, b, c = part.prims[i].tlocal(X[m], Y[m], Z[m])
        lx[m], ly[m], lz[m] = a, b, c
    return pix[hi_ix], X, Y, Z, nx, ny, nz, mid, lx, ly, lz


class Look:
    """Scene-wide light setup and backdrop colours."""

    def __init__(self, rim1, rim2, glow, dark, key=(1.0, 0.95, 0.86), seed=0, mood=0):
        self.rim1, self.rim2, self.glow, self.dark, self.key = col(rim1), col(rim2), col(glow), col(dark), np.array(key)
        self.seed = seed
        self.mood = mood
        self.keyd = nrm([0.8, -0.5, 0.42])
        self.fill = nrm([-0.8, -0.1, 0.5])
        self.rim1d = nrm([-0.9, -0.35, -0.35])
        self.rim2d = nrm([0.95, 0.15, -0.3])
        self.ray_phase = 0.0
        self.t = 0.0


def tex_value(m, lx, ly, lz):
    """Procedural albedo multiplier and normal jitter for a material."""
    t = m["tex"]
    s = m["tex_scale"]
    if t is None:
        return 1.0, 0.0
    if t == "noise":
        v = fbm(lx * s, ly * s, lz * s, 2)
        return 1 + v * m["tex_amp"], v * 0.3
    if t == "hair":  # strands along local y
        v = fbm(lx * s * 4, ly * s * 0.4, lz * s * 4, 2) + 0.5 * vnoise(lx * s * 10, ly * s * 0.8, lz * s * 10)
        return 1 + v * m["tex_amp"], v * 0.6
    if t == "fur":
        v = fbm(lx * s, ly * s * 1.6, lz * s, 3)
        return 1 + v * m["tex_amp"], v * 0.9
    if t == "mail":
        a = np.sin(lx * s * 3) * np.sin(ly * s * 3 + np.sin(lz * s) * 2)
        return 1 + 0.5 * m["tex_amp"] * a, a * 0.5
    if t == "lamellar":
        rowv = np.sin(ly * s * 2.0)
        colv = np.sin(lx * s * 3.0 + np.floor(ly * s * 2 / math.pi) * 1.7)
        v = 0.6 * np.sign(rowv) * np.abs(rowv) ** 0.3 + 0.4 * (colv > 0.85)
        return 1 + m["tex_amp"] * (0.5 * v - 0.3 * (np.abs(rowv) < 0.3)), -v * 0.4
    if t == "folds":
        v = np.sin(lx * s * 1.3 + fbm(lx * 3, ly * 3, lz * 3, 2) * 3) * 0.6 + 0.4 * fbm(lx * s, ly * s, lz * s, 2)
        return 1 + v * m["tex_amp"], v * 0.45
    if t == "scale":
        a = lx * s
        b = ly * s + 0.5 * np.floor(a)
        fa, fb = a - np.floor(a) - 0.5, b - np.floor(b) - 0.5
        r = np.sqrt(fa * fa + fb * fb)
        v = 0.5 - r
        return 1 + m["tex_amp"] * (v - 0.1), v * 0.8
    if t == "brushed":
        v = vnoise(lx * s * 0.3, ly * s * 6, lz * s * 0.3)
        return 1 + v * m["tex_amp"], v * 0.1
    if t == "stone":
        v = fbm(lx * s, ly * s, lz * s, 3)
        cr = np.abs(vnoise(lx * s * 0.7 + 3, ly * s * 0.7, lz * s * 0.7)) < 0.05
        return 1 + v * m["tex_amp"] - 0.4 * cr, v * 0.7
    if t == "camo":
        v = fbm(lx * s, ly * s, lz * s, 2)
        b = np.where(v > 0.12, 0.72, np.where(v < -0.12, 1.25, 1.0))
        return b, 0.0
    if t == "quilt":
        v = (np.abs(np.sin(ly * s * 2)) < 0.25) * 1.0
        return 1 - v * m["tex_amp"], -v * 0.5
    if t == "panel":
        a = np.abs(np.sin(lx * s * 1.5)) < 0.07
        b = np.abs(np.sin(ly * s * 1.1 + 0.3)) < 0.07
        v = (a | b) * 1.0
        return 1 - v * m["tex_amp"], 0.0
    if t == "stripes":  # horizontal bands (turban wraps, tiger, uniform braid)
        v = np.sin(ly * s * 3 + lx * 2)
        return 1 + m["tex_amp"] * np.sign(v) * 0.5, v * 0.3
    return 1.0, 0.0


def render(build, cam):
    n = cam.W * cam.H
    zbuf = np.full(n, -1e9)
    nbuf = np.zeros((n, 3))
    mbuf = np.full(n, -1, np.int32)
    lbuf = np.zeros((n, 3))
    for part in sorted(build.parts, key=lambda p: p.order):
        if not part.prims:
            continue
        r = trace_part(part, cam)
        if r is None:
            continue
        pix, X, Y, Z, nx, ny, nz, mid, lx, ly, lz = r
        gm = np.array([p.mat for p in part.prims], np.int32)[mid]
        bias = part.order * 1e-4
        closer = Z + bias > zbuf[pix]
        p = pix[closer]
        zbuf[p] = Z[closer] + bias
        nbuf[p] = np.stack([nx, ny, nz], 1)[closer]
        mbuf[p] = gm[closer]
        lbuf[p] = np.stack([lx, ly, lz], 1)[closer]
    return zbuf, nbuf, mbuf, lbuf, mbuf >= 0


def shade(build, look, cam, bg):
    W, H = cam.W, cam.H
    zbuf, nbuf, mbuf, lbuf, fig = render(build, cam)
    img = bg.reshape(-1, 3).copy()
    if not fig.any():
        return img.reshape(H, W, 3), fig.reshape(H, W)
    Z2 = zbuf.reshape(H, W)
    figm = fig.reshape(H, W)
    sc = H / 112.0
    zfill = np.where(figm, Z2, -0.8)
    ao = np.zeros((H, W))
    for sig, w in ((1.2 * sc, 0.7), (3.5 * sc, 0.5), (9 * sc, 0.35)):
        b = ndimage.gaussian_filter(zfill, sig)
        ao += w * np.clip((b - Z2) * 5.0, 0, 1)
    ao = np.clip(1 - ao, 0.2, 1).ravel()
    # screen-space cast shadow toward the key light
    K = look.keyd
    sh = np.ones((H, W))
    hl = math.hypot(K[0], K[1])
    rise = K[2] / hl
    reach = int(H * 0.16)
    for k in range(1, reach, max(1, int(sc))):
        dx, dy = int(round(K[0] / hl * k)), int(round(K[1] / hl * k))
        sx = np.roll(np.roll(zfill, -dy, 0), -dx, 1)
        occl = sx > Z2 + k * cam.px * rise + 0.012
        sh = np.where(occl & figm, np.minimum(sh, 0.12 + 0.88 * (k / reach) ** 2), sh)
    sh = ndimage.gaussian_filter(sh, 0.9 * sc).ravel()
    # crevices: where a nearer surface overlaps a farther one, darken the far side (reads as inked part edges)
    crev = np.zeros((H, W))
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1)):
        nb = np.roll(np.roll(zfill, dy, 0), dx, 1)
        crev = np.maximum(crev, np.clip((nb - Z2 - 0.04) * 14, 0, 1))
    crev = ndimage.gaussian_filter(crev, 0.6 * sc)
    ao = (ao * (1 - 0.4 * np.clip(crev, 0, 1).ravel()))

    idx = np.nonzero(fig)[0]
    n = nbuf[idx]
    L = lbuf[idx]
    mids = mbuf[idx]
    out = np.zeros((idx.size, 3))
    V = np.array([0, 0, 1.0])
    hv = nrm(K + V)
    for mi in np.unique(mids):
        m = build.mats[mi]
        s = mids == mi
        nn = n[s].copy()
        tv, tj = tex_value(m, L[s, 0], L[s, 1], L[s, 2])
        if not np.isscalar(tj):
            nn[:, 0] += tj * 0.35
            nn[:, 1] += tj * 0.35
            nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        base = m["col"][None, :] * (np.asarray(tv)[:, None] if not np.isscalar(tv) else tv)
        base = np.clip(np.broadcast_to(base, (nn.shape[0], 3)).copy(), 0, 1.2)
        if m["kind"] not in ("emit", "eye"):
            wv = fbm(L[s, 0] * 2.5 + mi, L[s, 1] * 2.5, L[s, 2] * 2.5, 2)
            base = base * (1 + 0.14 * wv)[:, None]
        if m.get("paint") is not None:
            base = m["paint"](base, L[s, 0], L[s, 1], L[s, 2], look)
        kind = m["kind"]
        ndl = nn @ K
        a = ao[idx[s]][:, None]
        shd = sh[idx[s]]
        if kind == "skin":
            wrap = np.clip((ndl + 0.4) / 1.4, 0, 1)
            diff = wrap ** 1.4 * shd
            term = np.clip(1 - np.abs(ndl + 0.05) * 3.0, 0, 1) * 0.3
            lit = diff[:, None] * look.key[None, :] + term[:, None] * np.array([[0.6, 0.14, 0.06]]) * shd[:, None]
        else:
            wrap = np.clip((ndl + 0.12) / 1.12, 0, 1)
            lit = (wrap * shd)[:, None] * look.key[None, :]
        fill = np.clip(nn @ look.fill, 0, 1)[:, None] * 0.14 * (look.glow * 0.2 + 0.7)[None, :]
        amb = (0.13 + 0.1 * (-nn[:, 1:2])) * (look.dark * 0.25 + look.glow * 0.15 + 0.5)[None, :]
        if kind == "emit":
            c = base * (1.3 + m["emit"]) + 0.15
        else:
            c = base * (lit * (1 - m["metal"] * 0.45) * 1.4 + (fill + amb) * a)
        r1 = np.clip(nn @ look.rim1d + 0.2, 0, 1) ** 2 * (1 - np.clip(nn[:, 2], 0, 1)) ** 0.9
        r2 = np.clip(nn @ look.rim2d + 0.1, 0, 1) ** 2 * (1 - np.clip(nn[:, 2], 0, 1)) ** 1.2
        rimk = m["rim"] * (1.0 + m["metal"] * 0.6)
        c += (r1[:, None] * look.rim1[None, :] * 2.2 + r2[:, None] * look.rim2[None, :] * 0.6) * rimk * (0.35 + 0.65 * a)
        sp = np.clip(nn @ hv, 0, 1) ** m["shin"] * m["spec"] * shd
        if m["metal"] > 0:
            hz = -nn[:, 1] + 0.12 * fbm(L[s, 0] * 3, L[s, 1] * 3, L[s, 2] * 3, 2)
            env_t = smoothstep(-0.05, 0.25, hz)[:, None]
            env = mix(look.dark[None, :] * 0.15 + 0.02, look.glow[None, :] * 0.75 + 0.12, env_t)
            env += np.clip(-nn[:, 0], 0, 1)[:, None] ** 3 * look.rim1[None, :] * 0.6
            c = c * 0.8 + env * base * m["metal"] * 0.85 * a
            c += sp[:, None] * mix(np.ones(3), m["col"], 0.4)[None, :] * 1.6
        elif kind == "eye":
            c += sp[:, None] * 2.0
        else:
            c += sp[:, None] * np.array([[1.0, 0.97, 0.9]])
        if m["sheen"] > 0:
            c += (1 - np.clip(nn[:, 2], 0, 1))[:, None] ** 3 * m["sheen"] * base
        out[s] = c
    img[idx] = out
    return img.reshape(H, W, 3), figm


# =====================================================================================================================
#  backdrop and particles
# =====================================================================================================================
MOODS = {
    # mood: (glow tint mix, haze, streaks, particle kind)
    0: "sun", 1: "fire", 2: "neon", 3: "scifi",
}


def backdrop(look, cam, cx=0.3, cy=-0.45, par=0.35):
    """God-ray backdrop. par: how much of the camera move the backdrop follows (parallax)."""
    W, H = cam.W, cam.H
    ys, xs = np.mgrid[0:H, 0:W]
    # parallax: the backdrop moves less than the figure
    z = 1 + (cam.zoom - 1) * par
    X = ((xs + 0.5) - W / 2) * (2.0 / (H * z)) + cam.ox * par
    Y = ((ys + 0.5) - H / 2) * (2.0 / (H * z)) + cam.oy * par
    dx, dy = X - cx, Y - cy
    r = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    seed = look.seed
    rs = np.random.RandomState(seed % (2 ** 31))
    glow = np.exp(-r * r * 1.3)
    core = np.exp(-r * r * 6.0)
    img = look.dark[None, None, :] * (0.4 + 0.45 * (1 - np.clip(r / 2.2, 0, 1)))[..., None]
    img = img + look.glow[None, None, :] * glow[..., None] * 0.6
    img = img + (look.glow * 0.5 + 0.5)[None, None, :] * core[..., None] * 0.55
    nr = rs.randint(7, 12)
    ph = rs.uniform(0, 6.3) + look.ray_phase
    ray = np.zeros_like(r)
    for k in range(3):
        f = nr * (k + 1)
        ray += np.clip(np.sin(ang * f + ph * (1 if k % 2 == 0 else -1) * (k + 1) + k * 1.3), 0, 1) ** (5 + 3 * k) * (0.6 / (k + 1))
    ray *= np.clip(r * 1.4, 0, 1) * np.exp(-r * 0.7)
    img = img + (look.glow * 0.6 + look.rim1 * 0.4)[None, None, :] * ray[..., None] * 0.6
    n1 = noise2((H, W), H / 5, seed + 3)
    n2 = noise2((H, W), H / 12, seed + 5)
    haze = np.clip(n1 * 0.5 + n2 * 0.5, -1, 1)
    img = img * (1 + 0.22 * haze[..., None])
    mood = look.mood
    if mood == 0:      # warm sunlit / vintage: soft clouds, stadium-like light bloom
        cl = np.clip(noise2((H, W), H / 4, seed + 9) * 0.8 + 0.2, 0, 1) * np.clip(-Y * 0.6 + 0.4, 0, 1)
        img = img + np.array([0.35, 0.3, 0.22])[None, None, :] * cl[..., None] * 0.35
    elif mood == 1:    # fire red / gold: rings and heat
        ring = np.clip(1 - np.abs(np.sin(r * 8.0)) * 7, 0, 1) * np.exp(-r * 1.1) * 0.3
        img = img + look.glow[None, None, :] * ring[..., None]
    elif mood == 2:    # smoky neon: diagonal neon slashes through smoke
        sl = np.sin((X * 0.8 - Y) * 4 + n1 * 1.5)
        streak = np.clip(sl, 0, 1) ** 14 * 0.45
        img = img * (0.85 + 0.3 * np.clip(n2, 0, 1)[..., None])
        img = img + look.rim1[None, None, :] * streak[..., None]
    else:              # cold sci-fi: shards and a grid horizon
        sh = np.abs(np.sin(X * 3.1 + Y * 1.7 + seed)) * np.abs(np.sin(X * -2.3 + Y * 2.9))
        img = img + look.rim2[None, None, :] * (sh > 0.93)[..., None] * 0.18
        grid = (np.abs(np.sin(X * 14)) > 0.97) | (np.abs(np.sin(Y * 14)) > 0.97)
        img = img + look.glow[None, None, :] * grid[..., None] * 0.06 * np.clip(Y + 0.2, 0, 1)[..., None]
    vig = np.clip(1.2 - 0.4 * ((X / 1.15) ** 2 + Y * Y), 0.3, 1)
    return np.clip(img * vig[..., None], 0, 1.5)


def particles(img, look, cam, front, t=0.0):
    """Drifting embers / sparks / snow / motes. Periodic in t (0..1)."""
    H, W = img.shape[:2]
    rs = np.random.RandomState((look.seed + (17 if front else 3)) % (2 ** 31))
    n = 7 if front else 22
    kind = {0: "mote", 1: "ember", 2: "spark", 3: "spark"}[look.mood]
    if look.mood == 2 and look.seed % 3 == 0:
        kind = "snow"
    sc = H / 112.0
    for i in range(n):
        x0, y0 = rs.uniform(0, W), rs.uniform(0, H)
        sp = rs.randint(1, 3)
        rise = -H * sp if kind in ("ember", "spark", "mote") else H * sp
        y = (y0 + rise * t) % H
        x = (x0 + math.sin(t * 2 * math.pi + i) * 3 * sc) % W
        b = rs.uniform(0.4, 1.0) * (0.6 + 0.4 * math.sin(t * 2 * math.pi * 2 + i) ** 2)
        if kind == "ember":
            c = np.array([1.4, 0.7, 0.25])
        elif kind == "snow":
            c = np.array([0.9, 0.95, 1.1])
        elif kind == "spark":
            c = look.rim1 * 0.7 + 0.6
        else:
            c = look.glow * 0.5 + 0.6
        rad = (rs.uniform(0.6, 1.5) if not front else rs.uniform(1.2, 2.2)) * sc
        yy, xx = np.ogrid[0:H, 0:W]
        d2 = (xx - x) ** 2 + (yy - y) ** 2
        g = np.exp(-d2 / (2 * rad * rad)) * b
        img += g[..., None] * c[None, None, :] * (0.9 if front else 0.7)
    return img


# =====================================================================================================================
#  final image: downsample, grade, quantise with ordered dither
# =====================================================================================================================
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47


def grade(img, fig, ss):
    H, W = img.shape[:2]
    h, w = H // ss, W // ss
    small = img[:h * ss, :w * ss].reshape(h, ss, w, ss, 3).mean((1, 3))
    x = np.clip(small, 0, None) * 1.15
    lum = x.mean(2, keepdims=True)
    x = np.clip(lum + (x - lum) * 1.3, 0, None)
    x = x * (1 + x / 5.0) / (1 + x * 0.85)
    x = np.clip(x * 1.1, 0, 1)
    x = smoothstep(-0.04, 1.06, x) * 0.55 + x * 0.45
    figs = fig[:h * ss, :w * ss].reshape(h, ss, w, ss).mean((1, 3))
    edge = np.clip(ndimage.maximum_filter(figs, 3) - figs, 0, 1)
    x = x * (1 - 0.22 * edge[..., None])
    return x


def quantise(x, ncol=48, pal=None):
    h, w = x.shape[:2]
    by = np.tile(BAYER4, (h // 4 + 1, w // 4 + 1))[:h, :w]
    dith = x + by[..., None] * (1.0 / 20)
    if pal is None:
        base = Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8))
        pal = base.quantize(colors=ncol, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    di = Image.fromarray((np.clip(dith, 0, 1) * 255).astype(np.uint8))
    q = di.quantize(palette=pal, dither=Image.Dither.NONE)
    return q.convert("RGB"), pal



SKINS = [(246, 214, 186), (236, 196, 160), (222, 172, 132), (198, 146, 104), (170, 116, 80), (136, 88, 60), (104, 66, 46),
         (80, 52, 38)]
HAIRS = [(30, 24, 22), (52, 36, 26), (84, 56, 34), (120, 80, 46), (168, 112, 58), (200, 160, 96), (140, 60, 30),
         (200, 196, 190), (90, 88, 86)]


def lump(amp, f, ph=0.0):
    """A cheap displacement: bumpy surface (fur, curls, foliage). Works in frame units."""
    def d(x, y, z):
        return amp * (np.sin(x * f + ph) * np.sin(y * f * 1.13 + ph * 2) * np.sin(z * f * 0.91 + 1.7))
    return d


def tufts(amp, f):
    """Fur tufts: noisy soft silhouette."""
    def d(x, y, z):
        return amp * fbm(x * f, y * f * 1.4, z * f, 2)
    return d


def shag(amp, f):
    """Shaggy fur: lumps plus finer tufts."""
    def d(x, y, z):
        return amp * (np.sin(x * f) * np.sin(y * f * 1.3 + 1) * np.sin(z * f * 0.8 + 2)
                      + 0.5 * np.sin(x * f * 2.3 + 1) * np.sin(y * f * 2.7) * np.sin(z * f * 2.1))
    return d


# ---------------------------------------------------------------- paints (albedo functions in frame coordinates)
def eye_paint(iris, glow=False, cyc=False):
    iris = col(iris)

    def f(base, x, y, z, look):
        out = base.copy()
        for sx in ((-1, 1) if not cyc else (0,)):
            dx, dy, dz = x - sx * 0.31, y - (0.05 if not cyc else -0.04), z - 0.72
            ln = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-9
            g = (dx * 0.18 + dy * -0.3 + dz * 1.0) / (ln * 1.06)
            m = ln < (0.2 if not cyc else 0.3)
            ir = m & (g > 0.7)
            pu = m & (g > 0.92)
            out[ir] = iris * (0.5 + 0.8 * (g[ir, None] - 0.7) * 3) if not glow else iris * 2.2
            out[pu] = (0.03, 0.02, 0.02) if not glow else iris * 3
        return out
    return f


def skin_paint(sp):
    stub = sp.get("stubble", 0.0)
    hair = col(sp["hair"])
    paint = sp.get("paint")
    pcol = col(sp.get("paint_col", (30, 30, 40)))
    scar = sp.get("scar", 0)
    age = sp.get("age", 0.3)
    dirt = sp.get("dirt", 0.0)

    def f(base, x, y, z, look):
        out = base.copy()
        # blush on the cheeks and nose, cooler under the jaw
        bl = np.exp(-(((np.abs(x) - 0.42) / 0.22) ** 2 + ((y - 0.25) / 0.2) ** 2)) * (z > 0.2)
        out = out * (1 - 0.12 * bl[:, None]) + bl[:, None] * np.array([0.16, 0.03, 0.02])
        nose = np.exp(-((x / 0.12) ** 2 + ((y - 0.3) / 0.12) ** 2)) * (z > 0.8)
        out = out + nose[:, None] * np.array([0.06, 0.0, -0.01])
        if stub > 0:
            st = smoothstep(0.32, 0.5, y + 0.25 * (1 - np.clip(z, 0, 1))) * (z > -0.2) * stub
            st *= 1 - np.exp(-((x / 0.2) ** 2 + ((y - 0.56) / 0.09) ** 2))  # not on the lips
            out = mix(out, hair[None, :] * 0.6 + out * 0.3, st[:, None] * 0.6)
        if age > 0.6:  # wrinkles at the eyes and brow
            wr = (np.sin(y * 60) > 0.6) & (np.abs(y + 0.32) < 0.08) & (z > 0.5)
            out[wr] *= 0.85
        if paint == "band":
            m = (np.abs(y - 0.03) < 0.13) & (z > 0.2)
            out[m] = mix(out[m], pcol, 0.85)
        elif paint == "stripes":
            m = (np.abs(np.abs(x) - 0.34) < 0.06) & (y > 0.08) & (y < 0.42) & (z > 0.3)
            out[m] = mix(out[m], pcol, 0.9)
        elif paint == "half":
            m = (x < -0.02) & (z > 0.0) & (y < 0.5)
            out[m] = mix(out[m], pcol, 0.75)
        elif paint == "eyeblack":
            m = (np.abs(np.abs(x) - 0.33) < 0.12) & (np.abs(y - 0.2) < 0.045) & (z > 0.4)
            out[m] = pcol
        elif paint == "dots":
            m = (np.sin(x * 40) * np.sin(y * 40) > 0.7) & (y > 0.15) & (y < 0.4) & (z > 0.4)
            out[m] = mix(out[m], pcol, 0.9)
        if scar:
            sx = 1 if scar > 0 else -1
            d = np.abs((x - sx * 0.36) + (y - 0.05) * 0.35 * sx)
            m = (d < 0.025) & (y > -0.35) & (y < 0.45) & (z > 0.3)
            out[m] = out[m] * np.array([1.05, 0.7, 0.68])
        if dirt > 0:
            n = fbm(x * 6, y * 6, z * 6, 2)
            out = out * (1 - dirt * np.clip(n, 0, 1)[:, None])
        return out
    return f


# ---------------------------------------------------------------- head and face
def head_geo(B, sp, M):
    """The face, in head units (cranium radius ~1; +z forward, +y down)."""
    skin_m, lip_m, eye_m, brow_m = M["skin"], M["lip"], M["eye"], M["brow"]
    fem = sp.get("female", False)
    w = 0.92 if fem else 1.0
    jaw = sp.get("jaw", 1.0) * (0.84 if fem else 1.0)
    brow = sp.get("browk", 1.0) * (0.6 if fem else 1.0)
    B.ell((0, -0.14, -0.04), (0.78 * w, 1.0, 0.95), skin_m)                                  # cranium
    B.ell((0, 0.40, 0.16), (0.64 * w * jaw, 0.52, 0.64), skin_m, k=0.35)                      # jaw mass
    B.ell((0, 0.82, 0.52), (0.27 * jaw, 0.2, 0.22), skin_m, k=0.25)                           # chin
    for sx in (-1, 1):
        B.ell((sx * 0.46 * w, 0.12, 0.5), (0.22, 0.15, 0.24), skin_m, k=0.14)                 # cheekbones
        B.ell((sx * 0.4 * w, 0.42, 0.62), (0.13, 0.14, 0.14), skin_m, op="sub", k=0.12)       # hollow cheeks
        B.ell((sx * 0.44 * w * jaw, 0.62, 0.30), (0.2, 0.19, 0.3), skin_m, k=0.25)            # jaw angle
    B.ell((0, -0.2, 0.66), (0.62 * w, 0.14 * brow + 0.04, 0.24), skin_m, k=0.15)              # brow ridge
    for sx in (-1, 1):
        B.ell((sx * 0.31, 0.05, 0.88), (0.17, 0.12, 0.15), skin_m, op="sub", k=0.09)          # sockets
    nl = sp.get("nose", 1.0)
    B.cone((0, -0.1, 0.84), (0, 0.33, 1.02 + 0.1 * nl), 0.075, 0.1 * nl, skin_m, k=0.08)       # nose
    B.ell((0, 0.36, 0.93), (0.17 * nl, 0.08, 0.1), skin_m, k=0.07)                           # nostril wings
    B.ell((0, 0.515, 0.86), (0.21, 0.06, 0.08), lip_m, k=0.04)                                 # upper lip
    B.ell((0, 0.61, 0.84), (0.19, 0.065 if not fem else 0.075, 0.08), lip_m, k=0.04)          # lower lip
    B.ell((0, 0.56, 0.9), (0.19, 0.012, 0.04), brow_m, op="sub", k=0.01)                       # mouth line
    blink = sp.get("blink", 0.0)
    if sp.get("tusks"):
        tm = B.mat("tusk", col=(240, 230, 205), kind="bone", spec=0.6, shin=30)
        for sx in (-1, 1):
            B.cone((sx * 0.22, 0.66, 0.8), (sx * 0.3, 0.3, 0.98), 0.05, 0.01, tm)
    if sp.get("cyclops"):
        B.ell((0, -0.05, 0.86), (0.3, 0.2, 0.2), skin_m, op="sub", k=0.08)
        B.ell((0, -0.04, 0.68), (0.22, 0.17, 0.2), eye_m)
        B.ell((0, -0.13 + 0.1 * blink, 0.74), (0.26, 0.1 + 0.08 * blink, 0.2), skin_m, k=0.02)
        B.ell((0, -0.27, 0.8), (0.34, 0.06, 0.1), brow_m, k=0.03)
        return
    for sx in (-1, 1):
        B.ell((sx * 0.31, 0.05, 0.72), (0.13, 0.11, 0.12), eye_m)                              # eyeballs
        B.ell((sx * 0.31, 0.0 + 0.07 * blink, 0.765), (0.16, 0.08 + 0.06 * blink, 0.13 + 0.01 * blink), skin_m,
              R=rot(0, 0, sx * -8), k=0.02)                                                    # upper lids
        B.ell((sx * 0.31, 0.15, 0.78), (0.14, 0.04, 0.1), skin_m, k=0.02)                      # lower lids
        B.ell((sx * 0.33, -0.19, 0.80), (0.21, 0.05 * brow + 0.012, 0.09), brow_m,
              R=rot(0, 0, sx * (-12 if not fem else -5)), k=0.03)                              # brows
        B.ell((sx * 0.8 * w, 0.12, -0.08), (0.1, 0.22, 0.16), skin_m, k=0.06)                  # ears


def hairdo(B, sp, M, sway=0.0):
    st = sp.get("hairstyle", "short")
    hm = M["hair"]
    if st == "bald" or sp.get("helm") in ("full_cover",):
        return
    B.part("hair", 1)
    B.frame(B.hf_o, B.hf_R, B.hf_s)
    curl = sp.get("curly", False)
    disp = lump(0.06, 9) if curl else lump(0.025, 7)
    if st in ("short", "crop", "curly", "long", "ponytail", "topknot", "bun", "braids", "afro", "wild", "mohawk"):
        if st == "mohawk":
            B.ell((0, -0.55, -0.1), (0.16, 0.65, 0.95), hm, disp=lump(0.05, 10))
            return
        if st == "afro":
            B.ell((0, -0.35, -0.12), (1.1, 1.0, 1.08), hm, disp=lump(0.07, 11))
        else:
            vol = 1.06 if st != "crop" else 1.02
            B.ell((0, -0.2, -0.06), (0.88 * vol, 1.0 * vol, 1.0 * vol), hm, disp=disp)
            if st in ("wild", "curly", "long"):
                B.ell((0.1, -0.55, -0.2), (0.75, 0.6, 0.85), hm, k=0.2, disp=lump(0.07, 8))
        # hairline: keep the forehead and face clear
        B.plane((0, -0.55 + sp.get("hairline", 0.0), 0.55), (0, 0.6, 0.8))
        if st in ("short", "crop", "mohawk", "afro", "topknot", "bun", "curly"):
            B.plane((0, 0.0, 0.0), (0, 1, -0.55))
        else:
            B.plane((0, 0.0, 0.3), (0, 0.7, 0.7))
        if st in ("long", "wild", "braids", "ponytail"):
            B.part("hairlong", 0)
            B.frame(B.hf_o, B.hf_R, B.hf_s)
            sw = sway
            if st == "braids":
                for sx in (-1, 1):
                    for j in range(5):
                        B.ell((sx * 0.72 + sw * 0.05 * j, 0.3 + j * 0.32, -0.15), (0.12, 0.17, 0.12), hm, k=0.04)
            elif st == "ponytail":
                B.cone((0, -0.4, -0.9), (0.1 + sw * 0.3, 1.2, -1.2), 0.25, 0.1, hm, k=0.1, disp=lump(0.03, 9))
            else:
                ln = 1.9 if st == "long" else 1.5
                B.ell((0, 0.4, -0.45), (0.95, ln * 0.6, 0.6), hm, disp=lump(0.06, 7))
                for sx in (-1, 1):
                    B.cone((sx * 0.7, 0.0, -0.35), (sx * 0.85 + sw * 0.25, ln, -0.6), 0.26, 0.16, hm, k=0.15,
                           disp=lump(0.05, 8))
        if st == "topknot":
            B.ell((0, -1.15, -0.35), (0.26, 0.22, 0.26), hm, k=0.08)
        if st == "bun":
            B.ell((0, -0.75, -0.9), (0.3, 0.3, 0.28), hm, k=0.08)


def beard(B, sp, M, sway=0.0):
    st = sp.get("beard", "none")
    if st in ("none", "stubble", None):
        return
    hm = M["beard"]
    B.part("beard", 2)
    B.frame(B.hf_o, B.hf_R, B.hf_s)
    if st in ("full", "long", "short", "goatee", "braided"):
        if st == "goatee":
            B.ell((0, 0.78, 0.62), (0.24, 0.26, 0.2), hm, disp=lump(0.03, 12))
        else:
            ext = {"short": 0.0, "full": 0.18, "long": 0.55, "braided": 0.45}[st]
            B.ell((0, 0.55 + ext * 0.5, 0.25), (0.74, 0.55 + ext * 0.6, 0.74), hm, disp=lump(0.04, 11))
            B.ell((0, 0.85 + ext, 0.5), (0.4, 0.3 + ext * 0.4, 0.35), hm, k=0.2, disp=lump(0.05, 10))
            B.plane((0, 0.42, 0.9), (0, -1.0, 0.55))
            B.plane((0, 0.0, -0.1), (0, -0.2, -1.0))
            B.ell((0, 0.58, 0.95), (0.24, 0.1, 0.25), hm, op="sub", k=0.03)      # the mouth
            if st == "braided":
                for j in range(3):
                    B.ell((sway * 0.05 * j, 1.35 + j * 0.25, 0.55), (0.11, 0.14, 0.11), hm, k=0.03)
    if st in ("full", "long", "short", "moustache", "goatee", "braided"):
        for sx in (-1, 1):
            B.ell((sx * 0.17, 0.47, 0.95), (0.2, 0.065, 0.08), hm, R=rot(0, 0, sx * 18), k=0.03)
    if st == "moustache_long":
        for sx in (-1, 1):
            B.cone((sx * 0.1, 0.46, 0.97), (sx * 0.38, 0.85, 0.75), 0.07, 0.03, hm, k=0.02)


def face_extras(B, sp, M, rng):
    ex = sp.get("extras", [])
    if not ex:
        return
    B.part("extras", 3)
    B.frame(B.hf_o, B.hf_R, B.hf_s)
    if "eyepatch" in ex:
        m = B.mat("patch", col=(25, 22, 22), kind="leather", spec=0.2, shin=10)
        B.ell((-0.31, 0.04, 0.9), (0.17, 0.15, 0.06), m)
        B.tor((0, -0.15, 0.0), 0.88, 0.025, m, R=rot(0, 0, 0) @ rot(0, -12, 0) @ rot(0, 90, 0) @ rot(0, 0, 90))
    if "headset" in ex:
        m = B.mat("headset", col=(40, 40, 44), kind="metal", metal=0.5, spec=0.8, shin=30)
        B.ell((-0.84, 0.1, -0.05), (0.12, 0.24, 0.22), m)
        B.ell((0.84, 0.1, -0.05), (0.12, 0.24, 0.22), m)
        B.cone((-0.82, 0.25, 0.1), (-0.35, 0.62, 0.85), 0.03, 0.03, m)
    if "implant" in ex:
        m = B.mat("implant", col=(150, 160, 175), kind="metal", metal=1.0, spec=1.2, shin=50)
        e = B.mat("implantglow", col=sp.get("glow", (255, 60, 60)), kind="emit", emit=0.9)
        B.ell((0.36, 0.0, 0.74), (0.2, 0.16, 0.16), m)
        B.ell((0.36, 0.02, 0.86), (0.08, 0.07, 0.05), e)
        B.cone((0.5, -0.2, 0.7), (0.78, -0.4, 0.2), 0.04, 0.04, m)
    if "earring" in ex:
        m = B.mat("gold_ring", col=(240, 200, 90), kind="metal", metal=1.0, spec=1.0, shin=40)
        B.tor((0.82, 0.42, -0.05), 0.08, 0.025, m, R=rot(0, 0, 90))
    if "goggles" in ex:
        m = B.mat("gog", col=(60, 50, 40), kind="leather", spec=0.2)
        g = B.mat("goglens", col=(120, 200, 230), kind="metal", metal=1.0, spec=1.2, shin=60)
        for sx in (-1, 1):
            B.cyl((sx * 0.3, -0.62, 0.78), 0.17, 0.08, m, R=rot(0, 0, 0) @ rot(0, 0, 0) @ align((0, -0.55, 1.0)), e=0.03)
            B.ell((sx * 0.3, -0.64, 0.86), (0.13, 0.13, 0.05), g, R=align((0, 0.2, 1)) @ rot(0, 0, 0))
        B.tor((0, -0.6, 0.0), 0.9, 0.04, m, R=rot(0, 18, 0) @ rot(0, 0, 0))


# ---------------------------------------------------------------- materials for armour and cloth
def M_metal(B, name, c, rough=False):
    return B.mat(name, col=c, kind="metal", metal=1.0, spec=1.1 if not rough else 0.6, shin=50 if not rough else 18,
                 tex="brushed", tex_amp=0.12, tex_scale=8)


def armour_mat(B, sp, armour):
    main, trim, metal = sp["main"], sp["trim"], sp["metal"]
    if armour in ("bare", "loin"):
        return B.mat("skin")
    if armour == "plate":
        return M_metal(B, "armour", metal)
    if armour == "mail":
        return B.mat("armour", col=metal, kind="metal", metal=0.8, spec=0.8, shin=20, tex="mail", tex_amp=0.7, tex_scale=60)
    if armour == "lamellar":
        return B.mat("armour", col=main, kind="metal", metal=0.5, spec=0.8, shin=24, tex="lamellar", tex_amp=0.6, tex_scale=12)
    if armour == "scale":
        return B.mat("armour", col=metal, kind="metal", metal=0.8, spec=0.9, shin=24, tex="scale", tex_amp=0.6, tex_scale=22)
    if armour == "leather":
        return B.mat("armour", col=main, kind="leather", spec=0.35, shin=14, tex="noise", tex_amp=0.2, tex_scale=10)
    if armour == "furs":
        return B.mat("armour", col=main, kind="fur", spec=0.05, tex="fur", tex_amp=0.5, tex_scale=14, sheen=0.25)
    if armour == "modern":
        return B.mat("armour", col=main, kind="cloth", spec=0.1, tex="camo", tex_scale=5)
    if armour == "power":
        return B.mat("armour", col=main, kind="metal", metal=0.6, spec=1.0, shin=40, tex="panel", tex_amp=0.5, tex_scale=6)
    if armour == "robot":
        return B.mat("armour", col=main, kind="metal", metal=0.8, spec=1.0, shin=40, tex="panel", tex_amp=0.4, tex_scale=5)
    if armour == "uniform":
        return B.mat("armour", col=main, kind="cloth", spec=0.12, shin=8, tex="folds", tex_amp=0.28, tex_scale=4, sheen=0.15)
    if armour == "robe":
        return B.mat("armour", col=main, kind="cloth", spec=0.15, shin=8, tex="folds", tex_amp=0.25, tex_scale=7, sheen=0.25)
    if armour == "bone":
        return B.mat("armour", col=(220, 210, 180), kind="bone", spec=0.3, tex="stone", tex_amp=0.2, tex_scale=8)
    if armour == "clay":
        return B.mat("armour", col=main, kind="stone", spec=0.1, tex="lamellar", tex_amp=0.4, tex_scale=12)
    return B.mat("armour", col=main, kind="cloth", spec=0.1, shin=8, tex="folds", tex_amp=0.35, tex_scale=4, sheen=0.2)


def neckline(B, sp, armour, am, M):
    trim = sp["trim"]
    if armour in ("bare", "loin"):
        # collarbones and sternum
        for sx in (-1, 1):
            B.cone((sx * 0.08, -0.22, 0.28), (sx * 0.5, -0.27, 0.2), 0.05, 0.05, M["skin"], k=0.08)
        return
    if armour == "uniform":
        tm = B.mat("trim", col=trim, kind="cloth", spec=0.2, tex="folds", tex_amp=0.1, tex_scale=6)
        B.cyl((0, -0.38, 0.1), 0.24, 0.09, tm, e=0.03, k=0.02)                                  # stand collar
        for j in range(4):
            g = B.mat("button", col=(235, 200, 100), kind="metal", metal=1.0, spec=1.2, shin=40)
            B.ell((0.02, -0.1 + j * 0.22, 0.43 - j * 0.01), (0.035, 0.035, 0.03), g)
        for sx in (-1, 1):
            B.box((sx * 0.62, -0.32, 0.05), (0.2, 0.04, 0.17), tm, R=rot(0, 0, sx * 12), r=0.03)  # epaulettes
        return
    if armour == "modern":
        vm = B.mat("vest", col=np.asarray(sp["main"]) * 0.75, kind="cloth", spec=0.15, tex="noise", tex_amp=0.2, tex_scale=9)
        B.box((0, 0.35, 0.22), (0.5, 0.55, 0.12), vm, r=0.1, k=0.05)
        for j in range(3):
            B.box((-0.3 + j * 0.3, 0.55, 0.36), (0.11, 0.13, 0.06), vm, r=0.03)
        B.cyl((0, -0.38, 0.06), 0.25, 0.08, vm, e=0.04, k=0.03)
        return
    if armour in ("robe", "tunic", "leather", "furs"):
        B.cone((0, -0.5, 0.0), (0, -0.25, 0.04), 0.22, 0.3, am, k=0.1, op="add")
        return
    if armour in ("plate", "power", "lamellar", "scale", "mail", "robot"):
        B.cyl((0, -0.36, 0.06), 0.26, 0.1, am, e=0.04, k=0.03)                                 # gorget
        return


def armour_details(B, sp, armour, am, M, rng, sway=0.0):
    trim, metal, main = sp["trim"], sp["metal"], sp["main"]
    bw = sp.get("bw", 0.9)
    pa = sp.get("pauldron")
    tm = M_metal(B, "trimmetal", trim)
    if armour in ("plate", "lamellar", "scale", "mail", "power", "robot") or sp.get("cuirass"):
        cm = M_metal(B, "cuirass", metal) if armour == "plate" else armour_mat(B, sp, armour) if armour != "mail" else \
            B.mat("mailshirt", col=metal, kind="metal", metal=0.8, spec=0.8, shin=20, tex="mail", tex_amp=0.8, tex_scale=40)
        if armour in ("plate", "mail") and sp.get("cuirass_col") is not None:
            cm = M_metal(B, "cuirass2", sp["cuirass_col"])
        B.part("cuirass", 1)
        B.frame(B.bo, B.bR, 1.0)
        B.ell((0, 0.36, 0.05), (0.6 * bw + 0.05, 0.7, 0.47), cm)
        B.ell((0, 0.28, 0.42), (0.36, 0.5, 0.12), cm, k=0.1)
        B.plane((0, -0.16, 0.0), (0, -1, 0.3))
        B.ell((0, -0.2, 0.25), (0.3, 0.2, 0.4), cm, op="sub", k=0.04)
        B.tor((0, -0.12, 0.12), 0.36, 0.035, tm, R=rot(0, 25, 0))
        if armour in ("plate", "power"):
            for j, yy in enumerate((0.62, 0.78)):
                B.box((0, yy, 0.45), (0.55, 0.012, 0.2), cm, op="sub", k=0.0)
        if sp.get("emblem", True):
            B.ell((0, 0.2, 0.55), (0.12, 0.12, 0.04), tm, R=rot(0, 0, 45) @ rot(0, 15, 0))
    if armour in ("tunic", "robe", "leather", "uniform", "mail", "furs", "lamellar", "scale", "modern", "bare", "loin"):
        B.part("belt", 1)
        B.frame(B.bo, B.bR, 1.0)
        blt = B.mat("beltm", col=sp.get("belt_col", (70, 46, 30)), kind="leather", spec=0.4, shin=16, tex="noise",
                    tex_amp=0.2, tex_scale=12)
        B.tor((0, 0.95, 0.0), 0.62 * bw, 0.07, blt, R=rot(0, -4, 0))
        B.box((0, 0.95, 0.62), (0.08, 0.07, 0.03), tm, r=0.02)
    if armour in ("bare", "loin"):
        B.part("abs", 1)
        B.frame(B.bo, B.bR, 1.0)
        sk = M["skin"]
        for sx in (-1, 1):
            B.ell((sx * 0.27 * bw, 0.1, 0.3), (0.3, 0.2, 0.15), sk)
            for j in range(3):
                B.ell((sx * 0.1, 0.38 + j * 0.15, 0.32 - j * 0.01), (0.1, 0.07, 0.07), sk, k=0.02)
        B.ell((0, 0.45, 0.2), (0.34, 0.4, 0.12), sk, k=0.05)
    if armour in ("tunic", "robe", "uniform") and sp.get("sash", False):
        B.part("sash", 1)
        B.frame(B.bo, B.bR, 1.0)
        shm = B.mat("sashm", col=sp.get("sash_col", trim), kind="cloth", spec=0.25, tex="folds", tex_amp=0.2, tex_scale=10, sheen=0.3)
        B.box((0.05, 0.3, 0.42), (0.11, 0.8, 0.04), shm, R=rot(0, 0, -36) @ rot(-15, 0, 0), r=0.02)
    if armour == "power":
        for sx in (-1, 1):
            B.ell((sx * 0.3, 0.1, 0.33), (0.3, 0.26, 0.14), am, k=0.05)
        em = B.mat("emit_line", col=sp.get("glow", (90, 220, 255)), kind="emit", emit=0.6)
        B.box((0, 0.3, 0.45), (0.04, 0.2, 0.02), em, r=0.01)
    if armour == "robot":
        em = B.mat("emit_line", col=sp.get("glow", (90, 220, 255)), kind="emit", emit=0.6)
        B.ell((0, 0.18, 0.4), (0.12, 0.12, 0.06), em)
    if pa:
        pm = M_metal(B, "pauldron", metal) if pa != "fur" else None
        for sx in (-1, 1):
            if pa == "fur":
                break
            big = 1.3 if pa == "big" else 1.0
            B.part("pauldron", 2)
            B.frame(B.bo, B.bR, 1.0)
            for j in range(3):
                B.ell((sx * (0.66 + 0.05 * j) * bw, -0.2 + 0.13 * j, 0.02), ((0.4 - 0.02 * j) * big, 0.24 * big, (0.4 - 0.02 * j) * big),
                      pm, R=rot(0, 0, sx * (20 + 9 * j)))
            B.tor((sx * 0.66 * bw, -0.17, 0.02), 0.36 * big, 0.03, B.mat("trimmetal"), R=rot(0, 0, sx * 20))
            if sp.get("stud", False):
                gm = B.mat("stud", col=trim, kind="metal", metal=1.0, spec=1.2, shin=40)
                B.cyl((sx * 0.62 * bw, -0.38 * big, 0.22), 0.11, 0.035, gm, R=align((sx * -0.2, -0.8, 0.6)), e=0.02)
    if sp.get("collar") == "fur" or pa == "fur":
        fm = B.mat("furcol", col=sp.get("fur", (190, 180, 170)), kind="fur", spec=0.05, tex="fur", tex_amp=0.6,
                   tex_scale=26, sheen=0.5)
        B.part("fur", 1)
        B.frame(B.bo, B.bR, 1.0)
        B.tor((0, -0.3, -0.02), 0.5, 0.2, fm, disp=tufts(0.08, 9))
        for sx in (-1, 1):
            B.ell((sx * 0.6, -0.22, -0.04), (0.44, 0.22, 0.4), fm, k=0.15, disp=tufts(0.08, 9))
    if sp.get("strap"):
        sm = B.mat("strap", col=sp.get("strap_col", (80, 52, 32)), kind="leather", spec=0.4, shin=16, tex="noise",
                   tex_amp=0.2, tex_scale=10)
        B.part("strap", 1)
        B.frame(B.bo, B.bR, 1.0)
        B.box((0.05, 0.25, 0.36), (0.09, 0.75, 0.05), sm, R=rot(0, 0, 38) @ rot(18, 0, 0), r=0.02)
    if sp.get("medal"):
        gm = B.mat("medal", col=(240, 196, 80), kind="metal", metal=1.0, spec=1.3, shin=40, tex="noise", tex_amp=0.2,
                   tex_scale=30)
        B.part("medal", 2)
        B.frame(B.bo, B.bR, 1.0)
        B.cyl((0.52 * bw, -0.2, 0.34), 0.15, 0.04, gm, R=align((0.3, -0.5, 1.0)), e=0.02)
        B.cyl((0.52 * bw, -0.2, 0.37), 0.08, 0.04, gm, R=align((0.3, -0.5, 1.0)), e=0.02)
    if sp.get("cape"):
        cm = B.mat("cape", col=sp.get("cape_col", main), kind="cloth", spec=0.15, shin=8, tex="folds", tex_amp=0.3,
                   tex_scale=5, sheen=0.35)
        B.part("cape", -1)
        B.frame(B.bo, B.bR, 1.0)
        for sx in (-1, 1):
            B.cone((sx * 0.6, -0.3, -0.1), (sx * (1.1 + 0.08 * sway * sx), 1.2, -0.25 - 0.1 * sway), 0.32, 0.55, cm,
                   k=0.2, disp=lump(0.04, 6 + sway))
        B.ell((0, 0.3, -0.35), (0.95, 0.9, 0.25), cm, k=0.2, disp=lump(0.05, 5, sway))


# ---------------------------------------------------------------- helmets and hats (head frame)
def helmet(B, sp, rng, sway=0.0):
    h = sp["helm"]
    hm = M_metal(B, "helm", sp.get("helm_col", sp["metal"]))
    tr = B.mat("helmtrim", col=sp.get("crest_col", sp["trim"]), kind="metal" if sp.get("trim_metal", True) else "cloth",
               metal=1.0 if sp.get("trim_metal", True) else 0.0, spec=1.0, shin=40)
    cloth = B.mat("hatcloth", col=sp.get("hat_col", sp["main"]), kind="cloth", spec=0.12, tex="folds", tex_amp=0.15,
                  tex_scale=8, sheen=0.2)
    crest = B.mat("crest", col=sp.get("crest_col", (190, 30, 30)), kind="fur", spec=0.1, tex="hair", tex_amp=0.4,
                  tex_scale=14, sheen=0.3)
    dome = lambda m, sc=1.0, low=0.0: (B.ell((0, -0.22, -0.04), (0.93 * sc, 1.0 * sc, 1.04 * sc), m),
                                       B.plane((0, -0.05 + low, 0), (0, 1, -0.25)))
    if h in ("cap", "kepi", "field"):
        B.ell((0, -0.4, -0.05), (0.9, 0.75, 1.0), cloth)
        B.plane((0, -0.32, 0), (0, 1, -0.1))
        B.part("helm2", 3)
        B.frame(B.hf_o, B.hf_R, B.hf_s)
        B.ell((0, -0.36, 0.7), (0.55, 0.05, 0.42), B.mat("visor", col=(30, 28, 30), kind="leather", spec=0.6, shin=30),
              R=rot(0, -14, 0))
        if h == "kepi":
            B.cyl((0, -0.75, -0.08), 0.75, 0.32, cloth, R=rot(0, 12, 0), e=0.06)
    elif h == "beret":
        B.ell((0.15, -0.72, -0.05), (1.0, 0.32, 0.95), cloth, R=rot(0, 0, -12), disp=lump(0.02, 6))
        B.tor((0, -0.52, -0.05), 0.82, 0.07, cloth, R=rot(0, 10, 0))
    elif h in ("combat", "ww2", "modern"):
        sc = 1.12
        B.ell((0, -0.28, -0.06), (0.98 * sc, 0.95 * sc, 1.05 * sc), B.mat("helm_c", col=sp.get("helm_col", (90, 100, 70)),
              kind="cloth", spec=0.25, shin=14, tex="noise" if h != "modern" else "camo", tex_amp=0.25, tex_scale=6))
        B.plane((0, 0.02, 0), (0, 1, -0.35))
        B.plane((0, -0.45, 0.7), (0, 0.4, 1))
        if h == "modern" or "goggles_on_helm" in sp.get("extras", []):
            g = B.mat("goglens", col=(110, 210, 240), kind="metal", metal=1.0, spec=1.4, shin=60)
            st = B.mat("gog", col=(40, 40, 40), kind="leather", spec=0.3)
            for sx in (-1, 1):
                B.ell((sx * 0.33, -0.78, 0.62), (0.2, 0.14, 0.12), st, R=align((0, -0.9, 0.5)))
                B.ell((sx * 0.33, -0.8, 0.68), (0.15, 0.11, 0.08), g, R=align((0, -0.9, 0.5)))
    elif h == "brodie":
        B.ell((0, -0.68, -0.08), (0.84, 0.6, 0.92), hm)
        B.plane((0, -0.5, 0), (0, 1, 0))
        B.ell((0, -0.55, -0.1), (1.3, 0.05, 1.3), hm, R=rot(0, -6, 0), k=0.05)
    elif h == "stahlhelm":
        B.ell((0, -0.3, -0.08), (1.0, 0.92, 1.08), hm)
        B.plane((0, 0.15, 0), (0, 1, -0.2))
        B.plane((0, -0.4, 0.8), (0, 0.3, 1))
        B.ell((0, 0.05, -0.15), (1.12, 0.25, 1.05), hm, k=0.1)
        B.plane((0, 0.2, 0), (0, 1, 0))
    elif h in ("bucket", "greathelm"):
        B.cyl((0, -0.12, 0.05), 0.98, 1.05, hm, e=0.2)
        B.ell((0, -1.05, 0.05), (0.98, 0.25, 0.98), hm, k=0.15)
        B.box((0, -0.05, 1.05), (0.75, 0.04, 0.2), hm, op="sub", k=0.0)                       # eye slit
        B.box((0, -0.05, 1.05), (0.03, 0.75, 0.04), tr, k=0.0)                                # cross
        B.box((0, -0.05, 1.03), (0.62, 0.04, 0.04), tr, k=0.0)
        for j in range(3):
            B.cyl((0.35, 0.45 + j * 0.15, 1.0), 0.03, 0.3, hm, R=rot(0, 0, 90) @ rot(90, 0, 0), op="sub")
        if sp.get("crest"):
            B.ell((0, -1.45, -0.1), (0.15, 0.45, 0.7), crest, disp=lump(0.05, 10))
    elif h == "horn":
        dome(hm, 1.03, 0.0)
        B.part("horns", 3)
        B.frame(B.hf_o, B.hf_R, B.hf_s)
        hn = B.mat("horn", col=(225, 215, 190), kind="bone", spec=0.5, shin=20, tex="stripes", tex_amp=0.15, tex_scale=8)
        for sx in (-1, 1):
            pts = [(sx * 0.75, -0.55, 0.0), (sx * 1.15, -0.75, 0.05), (sx * 1.35, -1.15, 0.12), (sx * 1.3, -1.55, 0.2)]
            rr = [0.2, 0.16, 0.11, 0.05]
            for j in range(3):
                B.cone(pts[j], pts[j + 1], rr[j], rr[j + 1], hn, k=0.05)
        B.tor((0, -0.12, -0.02), 0.95, 0.07, tr, R=rot(0, 12, 0))
        B.box((0, -0.3, 0.98), (0.07, 0.42, 0.06), hm, R=rot(0, 14, 0), r=0.02)                # nasal
    elif h in ("nasal", "conical", "spangen"):
        B.cone((0, 0.0, -0.05), (0, -1.55, -0.1), 1.0, 0.05, hm, k=0.0)
        B.plane((0, -0.08, 0), (0, 1, -0.2))
        B.box((0, -0.25, 0.98), (0.07, 0.45, 0.06), hm, R=rot(0, 14, 0), r=0.02)
        B.tor((0, -0.12, -0.02), 0.95, 0.06, tr, R=rot(0, 12, 0))
        if h == "conical":
            fm = B.mat("hatfur", col=sp.get("fur", (120, 90, 60)), kind="fur", tex="fur", tex_amp=0.5, tex_scale=16, sheen=0.3)
            B.tor((0, -0.12, -0.02), 0.98, 0.17, fm, R=rot(0, 12, 0), disp=shag(0.04, 20))
            B.ell((0, -1.6, -0.1), (0.07, 0.35, 0.07), tr)
    elif h in ("corinthian", "galea", "attic", "hoplite"):
        dome(hm, 1.05, 0.0)
        if h == "corinthian":
            B.part("helmface", 3)
            B.frame(B.hf_o, B.hf_R, B.hf_s)
            B.ell((0, 0.2, 0.15), (0.98, 0.95, 1.05), hm)
            B.plane((0, -0.3, 0), (0, -1, 0))
            B.box((0, 0.7, 1.1), (0.16, 0.45, 0.6), hm, op="sub", k=0.05)                     # mouth slot
            for sx in (-1, 1):
                B.ell((sx * 0.3, 0.05, 1.1), (0.3, 0.13, 0.7), hm, op="sub", k=0.04, R=rot(0, 0, sx * -10))  # eye holes
            B.plane((0, 1.05, 0), (0, 1, 0))
        else:
            for sx in (-1, 1):
                B.box((sx * 0.78, 0.35, 0.35), (0.07, 0.38, 0.3), hm, R=rot(sx * 18, 0, 0), r=0.05)  # cheek guards
            B.ell((0, -0.25, 0.95), (0.7, 0.07, 0.15), hm, k=0.04)                              # brow band
            B.ell((0, 0.2, -0.95), (0.9, 0.12, 0.35), hm, R=rot(0, 30, 0), k=0.05)             # neck guard
        if sp.get("crest", True):
            B.part("crest", 3)
            B.frame(B.hf_o, B.hf_R, B.hf_s)
            if h == "galea" and sp.get("transverse"):
                B.ell((0, -1.35, 0.0), (1.15, 0.38, 0.14), crest, disp=lump(0.04, 12))
            else:
                B.ell((0, -1.3, -0.25 - sway * 0.05), (0.13, 0.48, 1.15), crest, R=rot(0, 8, 0), disp=lump(0.04, 12))
                B.box((0, -1.02, -0.15), (0.06, 0.12, 0.8), tr, r=0.03)
    elif h == "kabuto":
        dome(hm, 1.05, 0.0)
        B.part("shikoro", 0)
        B.frame(B.hf_o, B.hf_R, B.hf_s)
        lac = B.mat("shikoro", col=sp.get("hat_col", sp["main"]), kind="metal", metal=0.4, spec=0.9, shin=24,
                    tex="lamellar", tex_amp=0.6, tex_scale=6)
        B.cone((0, -0.4, -0.15), (0, 0.3, -0.3), 0.92, 1.25, lac, k=0.0)
        B.plane((0, 0.0, 0.0), (0, 0.3, 1.0))
        B.part("kuwagata", 3)
        B.frame(B.hf_o, B.hf_R, B.hf_s)
        gm = B.mat("gold", col=(240, 196, 80), kind="metal", metal=1.0, spec=1.3, shin=40)
        for sx in (-1, 1):
            B.cone((sx * 0.15, -0.55, 0.95), (sx * 0.7, -1.7, 0.85), 0.07, 0.03, gm, k=0.02)
        B.ell((0, -0.55, 1.0), (0.18, 0.15, 0.06), gm)
        B.box((0, -0.5, 0.92), (0.7, 0.05, 0.08), hm, r=0.03)
        if sp.get("menpo"):
            B.ell((0, 0.55, 0.55), (0.7, 0.45, 0.6), lac)
            B.plane((0, 0.32, 0), (0, -1, 0))
    elif h == "morion":
        B.ell((0, -0.5, -0.04), (0.85, 0.7, 0.95), hm)
        B.plane((0, -0.3, 0), (0, 1, 0))
        B.ell((0, -0.95, -0.04), (0.08, 0.45, 0.9), hm, k=0.1)                                 # comb
        B.ell((0, -0.35, -0.04), (0.95, 0.12, 1.5), hm, k=0.08, disp=None)
        B.ell((0, -0.15, -0.04), (1.1, 0.3, 1.0), hm, op="sub", k=0.1)
    elif h in ("tricorn", "bicorne"):
        felt = B.mat("felt", col=sp.get("hat_col", (30, 28, 32)), kind="cloth", spec=0.1, tex="noise", tex_amp=0.12, tex_scale=14)
        B.ell((0, -0.65, -0.05), (0.85, 0.55, 0.9), felt)
        B.plane((0, -0.38, 0), (0, 1, -0.1))
        if h == "tricorn":
            for a in (0, 120, 240):
                ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                B.ell((sa * 0.55, -0.62, ca * 0.6), (0.75, 0.32, 0.1), felt, R=rot(a, 0, 0), k=0.1)
            B.ell((0, -0.42, 0), (1.15, 0.06, 1.15), felt, k=0.1)
            B.tor((0, -0.47, 0), 1.1, 0.05, tr)
        else:
            B.ell((0, -0.92, -0.05), (1.45, 0.55, 0.22), felt, R=rot(70, 0, 0), k=0.1)
            B.ell((0.0, -1.0, 0.25), (0.15, 0.15, 0.06), B.mat("cockade", col=(40, 80, 200), kind="cloth"), R=rot(70, 0, 0))
    elif h == "shako":
        felt = B.mat("felt", col=sp.get("hat_col", (30, 28, 32)), kind="cloth", spec=0.2, tex="noise", tex_amp=0.12, tex_scale=14)
        B.cone((0, -0.35, -0.05), (0, -1.6, -0.08), 0.85, 0.95, felt)
        B.ell((0, -0.38, 0.75), (0.5, 0.05, 0.4), B.mat("visor", col=(30, 28, 30), kind="leather", spec=0.6, shin=30),
              R=rot(0, -12, 0))
        B.ell((0, -0.95, 0.9), (0.28, 0.28, 0.06), tr)
        B.ell((0, -1.85, 0.6), (0.12, 0.35, 0.12), crest, disp=lump(0.04, 12))
    elif h == "crown":
        gm = B.mat("gold", col=(240, 196, 80), kind="metal", metal=1.0, spec=1.3, shin=40)
        B.cyl((0, -0.72, -0.04), 0.9, 0.18, gm, R=rot(0, 12, 0), e=0.04)
        B.cyl((0, -0.72, -0.04), 0.8, 0.5, gm, R=rot(0, 12, 0), op="sub")
        for a in range(0, 360, 45):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            B.cone((sa * 0.88, -0.8, ca * 0.88 - 0.04), (sa * 0.92, -1.25, ca * 0.92 - 0.2), 0.1, 0.03, gm)
        gem = B.mat("gem", col=sp.get("gem", (220, 30, 60)), kind="metal", metal=1.0, spec=1.6, shin=80)
        B.ell((0, -0.72, 0.96), (0.13, 0.13, 0.06), gem, R=rot(0, 12, 0))
    elif h == "laurel":
        lm = B.mat("laurel", col=sp.get("laurel_col", (230, 190, 70)), kind="metal", metal=0.9, spec=1.1, shin=30,
                   tex="noise", tex_amp=0.4, tex_scale=20)
        B.tor((0, -0.55, -0.04), 0.88, 0.1, lm, R=rot(0, 14, 0), disp=lump(0.05, 30))
    elif h == "halo":
        em = B.mat("halo", col=sp.get("glow", (255, 230, 150)), kind="emit", emit=0.8)
        B.tor((0, -1.4, -0.4), 0.8, 0.05, em, R=rot(0, 20, 0))
    elif h == "hood":
        hood = B.mat("hood", col=sp.get("hat_col", sp["main"]), kind="cloth", spec=0.1, tex="folds", tex_amp=0.3,
                     tex_scale=6, sheen=0.3)
        B.ell((0, -0.1, -0.15), (1.12, 1.25, 1.2), hood, disp=lump(0.03, 6))
        B.ell((0, 0.15, 0.85), (0.8, 1.05, 0.9), hood, op="sub", k=0.1)
        B.cone((0, -0.1, -1.0), (0, 1.0, -1.1), 0.6, 0.8, hood, k=0.2)
    elif h == "fur":
        fm = B.mat("hatfur", col=sp.get("fur", (120, 90, 60)), kind="fur", tex="fur", tex_amp=0.55, tex_scale=12, sheen=0.4)
        B.ell((0, -0.4, -0.12), (1.08, 0.95, 1.12), fm, disp=shag(0.06, 12))
        B.plane((0, -0.18, 0.4), (0, 0.6, 1.0))
        if sp.get("pelt_ears"):
            for sx in (-1, 1):
                B.cone((sx * 0.5, -1.0, 0.2), (sx * 0.65, -1.5, 0.3), 0.2, 0.04, fm)
        B.cone((0, -0.1, -1.0), (0, 1.0, -1.15), 0.6, 0.75, fm, k=0.2, disp=shag(0.05, 12))
    elif h == "bandana":
        bm = B.mat("bandana", col=sp.get("hat_col", (170, 30, 30)), kind="cloth", spec=0.15, tex="folds", tex_amp=0.2, tex_scale=9)
        B.ell((0, -0.35, -0.06), (0.92, 0.85, 1.02), bm)
        B.plane((0, -0.3, 0.3), (0, 0.8, 0.6))
        B.ell((0, -0.1, -1.0), (0.25, 0.18, 0.16), bm)
        B.cone((0, -0.05, -1.05), (0.15 + sway * 0.2, 0.7, -1.2), 0.12, 0.08, bm)
    elif h == "headband":
        bm = B.mat("bandana", col=sp.get("hat_col", (170, 30, 30)), kind="cloth", spec=0.15, tex="folds", tex_amp=0.2, tex_scale=9)
        B.tor((0, -0.45, -0.04), 0.88, 0.1, bm, R=rot(0, 14, 0))
    elif h == "turban":
        tm = B.mat("turban", col=sp.get("hat_col", (230, 225, 210)), kind="cloth", spec=0.15, tex="stripes", tex_amp=0.25,
                   tex_scale=10, sheen=0.3)
        B.ell((0, -0.55, -0.05), (1.02, 0.85, 1.08), tm)
        B.plane((0, -0.25, 0), (0, 1, -0.3))
        B.ell((0, -0.95, 0.0), (0.85, 0.5, 0.9), tm, k=0.15)
        gem = B.mat("gem", col=sp.get("gem", (40, 160, 90)), kind="metal", metal=1.0, spec=1.6, shin=80)
        B.ell((0, -0.65, 1.02), (0.14, 0.16, 0.06), gem, R=rot(0, 14, 0))
        if sp.get("plume", True):
            B.ell((0.05, -1.4, 0.75), (0.08, 0.45, 0.08), crest, R=rot(0, 0, 15))
    elif h in ("nemes", "khepresh"):
        st = B.mat("nemes", col=(60, 90, 200) if h == "khepresh" else (230, 200, 90), kind="metal" if h == "khepresh" else "cloth",
                   metal=0.5 if h == "khepresh" else 0.0, spec=0.6, shin=20, tex="stripes", tex_amp=0.5, tex_scale=12)
        if h == "khepresh":
            B.ell((0, -0.9, -0.3), (0.9, 1.05, 1.1), st, R=rot(0, -18, 0))
            B.plane((0, -0.3, 0), (0, 1, -0.2))
        else:
            B.ell((0, -0.4, -0.06), (0.95, 0.85, 1.05), st)
            B.plane((0, -0.32, 0.4), (0, 0.6, 1.0))
            for sx in (-1, 1):
                B.box((sx * 0.85, 0.5, 0.25), (0.12, 0.75, 0.25), st, R=rot(0, 0, sx * 6), r=0.05)
        gm = B.mat("gold", col=(240, 196, 80), kind="metal", metal=1.0, spec=1.3, shin=40)
        B.cone((0, -0.42, 0.98), (0, -0.85, 1.12), 0.07, 0.04, gm)
    elif h == "feathers":
        fm = B.mat("feather", col=sp.get("crest_col", (230, 220, 200)), kind="cloth", spec=0.2, tex="hair", tex_amp=0.3,
                   tex_scale=14, sheen=0.4)
        tip = B.mat("feathertip", col=(30, 30, 30), kind="cloth", spec=0.2)
        B.tor((0, -0.45, -0.04), 0.9, 0.12, tr, R=rot(0, 14, 0))
        for a in range(-80, 260, 22):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            base = np.array([ca * 0.85, -0.6, -sa * 0.5 - 0.2])
            tipp = base + np.array([ca * 0.7, -1.2 + sway * 0.05, -sa * 0.6 - 0.3])
            B.cone(base, tipp, 0.08, 0.13, fm)
            B.ell(tuple(tipp), (0.13, 0.15, 0.13), tip)
    elif h in ("jaguar", "eagle", "wolfpelt", "lionpelt", "bearpelt"):
        fur_c = {"jaguar": (210, 150, 60), "eagle": (110, 80, 50), "wolfpelt": (130, 125, 120), "lionpelt": (200, 160, 90),
                 "bearpelt": (90, 64, 44)}[h]
        fm = B.mat("pelt", col=fur_c, kind="fur", tex="fur" if h != "jaguar" else "scale", tex_amp=0.5, tex_scale=12, sheen=0.3)
        B.ell((0, -0.45, -0.12), (1.08, 0.95, 1.12), fm, disp=shag(0.04, 14))
        B.plane((0, -0.2, 0.4), (0, 0.6, 1.0))
        if h == "eagle":
            bk = B.mat("beak", col=(240, 200, 70), kind="bone", spec=0.6, shin=30)
            B.cone((0, -0.95, 0.6), (0, -0.55, 1.35), 0.32, 0.06, bk, k=0.1)
            B.ell((0, -0.95, 0.4), (0.55, 0.4, 0.5), fm, k=0.15)
        else:
            B.ell((0, -1.0, 0.55), (0.45, 0.32, 0.55), fm, k=0.2)
            B.ell((0, -0.95, 1.05), (0.22, 0.15, 0.25), fm, k=0.08)
            for sx in (-1, 1):
                B.cone((sx * 0.5, -1.15, 0.1), (sx * 0.62, -1.55, 0.05), 0.18, 0.04, fm)
            if h == "jaguar":
                tth = B.mat("fang", col=(240, 235, 220), kind="bone", spec=0.6)
                for sx in (-1, 1):
                    B.cone((sx * 0.2, -0.75, 1.15), (sx * 0.2, -0.45, 1.2), 0.05, 0.01, tth)
        B.cone((0, -0.1, -1.0), (0, 1.0, -1.15), 0.6, 0.75, fm, k=0.2, disp=shag(0.04, 12))
    elif h in ("visor", "power", "space", "robot"):
        am = B.mat("helm_p", col=sp.get("helm_col", sp["main"]), kind="metal", metal=0.6, spec=1.0, shin=40, tex="panel",
                   tex_amp=0.35, tex_scale=5)
        em = B.mat("visorglow", col=sp.get("glow", (90, 220, 255)), kind="emit", emit=0.8)
        if h == "power":
            B.ell((0, -0.12, 0.0), (1.0, 1.08, 1.05), am)
            B.box((0, 0.55, 0.8), (0.38, 0.28, 0.3), am, r=0.15, k=0.12)                      # rebreather
            B.box((0, 0.6, 1.08), (0.22, 0.12, 0.04), B.mat("grill", col=(40, 40, 46), kind="metal", metal=0.5, tex="stripes",
                                                             tex_amp=0.6, tex_scale=20), r=0.03)
            for sx in (-1, 1):
                B.ell((sx * 0.33, 0.0, 1.02), (0.2, 0.11, 0.1), em, R=rot(0, 0, sx * 12))
            B.box((0, -1.05, -0.1), (0.12, 0.2, 0.8), am, r=0.06)
        elif h == "robot":
            B.box((0, -0.05, 0.05), (0.8, 0.95, 0.88), am, r=0.4)
            B.box((0, 0.02, 0.92), (0.62, 0.1, 0.08), em, r=0.05)
            B.box((0, 0.55, 0.9), (0.4, 0.2, 0.06), B.mat("grill", col=(40, 40, 46), kind="metal", metal=0.5, tex="stripes",
                                                          tex_amp=0.6, tex_scale=20), r=0.04)
            for sx in (-1, 1):
                B.cyl((sx * 0.9, 0.0, 0.0), 0.22, 0.12, am, R=rot(0, 0, 90), e=0.04)
        else:
            B.ell((0, -0.15, 0.0), (1.05, 1.15, 1.12), am)
            gl = B.mat("visorglass", col=(26, 30, 40), kind="metal", metal=1.0, spec=1.6, shin=70)
            B.ell((0, 0.02, 0.72), (0.86, 0.36, 0.45), gl, k=0.05)
            B.box((0, 0.02, 1.13), (0.5, 0.035, 0.03), em, R=rot(0, 0, 0), r=0.02)               # glowing scan line
            if h == "space":
                B.box((0, -1.1, -0.2), (0.08, 0.15, 0.9), am, r=0.05)
    elif h == "pilot":
        lm = B.mat("leathercap", col=(90, 60, 36), kind="leather", spec=0.5, shin=16, tex="noise", tex_amp=0.2, tex_scale=10)
        B.ell((0, -0.25, -0.05), (0.92, 0.95, 1.03), lm)
        B.plane((0, -0.4, 0.55), (0, 0.55, 1.0))
        for sx in (-1, 1):
            B.ell((sx * 0.8, 0.3, -0.05), (0.15, 0.45, 0.3), lm, k=0.1)
        g = B.mat("goglens", col=(150, 210, 230), kind="metal", metal=1.0, spec=1.4, shin=60)
        st = B.mat("gog", col=(150, 120, 60), kind="metal", metal=0.8, spec=0.8)
        for sx in (-1, 1):
            B.cyl((sx * 0.33, -0.72, 0.68), 0.19, 0.07, st, R=align((0, -0.7, 0.7)), e=0.03)
            B.ell((sx * 0.33, -0.74, 0.73), (0.15, 0.05, 0.15), g, R=align((0, -0.7, 0.7)))
    elif h == "jingasa":
        B.cone((0, -0.45, -0.05), (0, -1.0, -0.05), 1.55, 0.1, hm, k=0.0)
        B.plane((0, -0.42, 0), (0, 1, 0))
    elif h == "ushanka":
        fm = B.mat("hatfur", col=sp.get("fur", (110, 90, 70)), kind="fur", tex="fur", tex_amp=0.5, tex_scale=16, sheen=0.3)
        B.ell((0, -0.55, -0.05), (1.0, 0.75, 1.05), fm, disp=shag(0.04, 16))
        B.plane((0, -0.3, 0), (0, 1, -0.1))
        for sx in (-1, 1):
            B.ell((sx * 0.85, 0.05, -0.05), (0.18, 0.5, 0.45), fm, disp=shag(0.03, 16))
    elif h == "topknot":
        pass
    elif h == "skull":
        pass
    elif h == "pith":
        pm = B.mat("pith", col=(220, 210, 180), kind="cloth", spec=0.2)
        B.ell((0, -0.65, -0.05), (0.95, 0.75, 1.05), pm)
        B.ell((0, -0.32, -0.05), (1.3, 0.12, 1.4), pm, k=0.1)
        B.plane((0, -0.25, 0), (0, 1, 0))
    elif h == "mitre":
        gm = B.mat("mitre", col=(236, 230, 210), kind="cloth", spec=0.2, tex="folds", tex_amp=0.1)
        B.ell((0, -1.1, -0.05), (0.85, 1.1, 0.4), gm)
        B.plane((0, -0.35, 0), (0, 1, 0))
        B.box((0, -1.1, 0.4), (0.06, 0.6, 0.04), tr)


# ---------------------------------------------------------------- weapons (world frame)
def weapon(B, sp, rng, sway=0.0):
    w = sp["weapon"]
    wood = B.mat("wood", col=sp.get("wood", (110, 72, 40)), kind="wood", spec=0.25, shin=12, tex="hair", tex_amp=0.25, tex_scale=6)
    steel = M_metal(B, "blade", sp.get("blade_col", (200, 205, 215)))
    gold = B.mat("gold", col=(240, 196, 80), kind="metal", metal=1.0, spec=1.3, shin=40)
    B.part("weapon", -2 if w in ("bow", "banner", "spear", "staff") else 4)
    B.frame((0, 0, 0), None, 1.0)
    if w in ("spear", "pike", "pilum", "halberd", "trident", "lance"):
        a, b = np.array([-0.62, 1.2, -0.45]), np.array([-0.95, -1.05, -0.5])
        B.cone(a, b, 0.035, 0.03, wood)
        d = nrm(b - a)
        tip = b + d * 0.32
        if w == "trident":
            for o in (-0.12, 0, 0.12):
                B.cone(b + np.array([o, 0, 0]), tip + np.array([o * 1.2, 0, 0]), 0.025, 0.005, steel)
            B.box(tuple(b), (0.15, 0.03, 0.03), steel, r=0.01)
        else:
            B.wedge(tuple(b - d * 0.02), 0.08, 0.36, 0.02, steel, R=align(d))
            if w == "halberd":
                B.box(tuple(b - d * 0.1 + np.array([0.12, 0, 0])), (0.14, 0.08, 0.015), steel, R=align(d), r=0.01)
            B.cyl(tuple(b), 0.045, 0.04, gold, R=align(d), e=0.01)
    elif w == "sword":
        a = np.array([-0.66, 0.5, -0.5])
        d = nrm([-0.3, -1.0, -0.12])
        B.cone(a - d * 0.25, a, 0.04, 0.04, B.mat("grip", col=(60, 36, 24), kind="leather", tex="stripes", tex_amp=0.4, tex_scale=30))
        B.ell(tuple(a - d * 0.28), (0.06, 0.06, 0.06), gold)
        B.box(tuple(a + d * 0.02), (0.22, 0.03, 0.04), gold, R=align(d), r=0.015)
        B.box(tuple(a + d * 0.6), (0.055, 0.56, 0.01), steel, R=align(d), r=0.008)
        B.cone(a + d * 1.12, a + d * 1.3, 0.05, 0.004, steel)
    elif w in ("axe", "club", "mace", "hammer"):
        a, b = np.array([-0.55, 1.0, -0.45]), np.array([-0.9, -0.55, -0.5])
        B.cone(a, b, 0.045, 0.05, wood)
        d = nrm(b - a)
        if w == "axe":
            side = nrm(np.cross(d, [0, 0, 1]))
            B.box(tuple(b - d * 0.08 + side * 0.18), (0.2, 0.17, 0.02), steel, R=align(d) @ rot(0, 0, 0), r=0.02)
            B.ell(tuple(b - d * 0.08 + side * 0.36), (0.06, 0.26, 0.03), steel, R=align(d))
        elif w == "club":
            B.cone(b - d * 0.4, b + d * 0.05, 0.08, 0.15, wood, k=0.05, disp=lump(0.02, 30))
        else:
            B.ell(tuple(b), (0.14, 0.14, 0.14), steel, disp=lump(0.02, 40) if w == "mace" else None)
    elif w == "bow":
        bw = B.mat("bowwood", col=sp.get("wood", (120, 78, 40)), kind="wood", spec=0.4, shin=16, tex="hair", tex_amp=0.3, tex_scale=6)
        c = np.array([-0.55, -0.1, -0.2])
        pts = []
        for j in range(9):
            t = (j / 8 - 0.5) * 2.4
            pts.append(c + np.array([-0.35 * math.cos(t * 0.75) - (0.08 * t * t if sp.get("recurve") else 0) + 0.1, t * 0.6, 0]))
        for j in range(8):
            B.cone(pts[j], pts[j + 1], 0.035, 0.035, bw, k=0.02)
        B.cone(pts[0], pts[-1], 0.006, 0.006, B.mat("string", col=(230, 220, 200), kind="cloth"))
        # quiver with arrows behind the far shoulder
        q = B.mat("quiver", col=(110, 60, 36), kind="leather", spec=0.3, tex="noise", tex_amp=0.2)
        B.cone((0.55, 0.4, -0.45), (0.75, -0.45, -0.5), 0.12, 0.13, q)
        fl = B.mat("fletch", col=sp.get("crest_col", (220, 210, 190)), kind="cloth")
        for j in range(4):
            B.cone((0.73 + j * 0.03, -0.45, -0.5), (0.77 + j * 0.05, -0.68, -0.52), 0.025, 0.04, fl)
    elif w in ("gun", "rifle", "musket", "smg", "plasma", "lmg"):
        modern = sp.get("era_i", 6) >= 7
        stock = wood if not (modern and sp.get("era_i", 6) >= 8) else B.mat("polymer", col=(40, 42, 40), kind="cloth", spec=0.3)
        bl = M_metal(B, "barrel", (70, 72, 80), rough=True)
        a = np.array([-0.62, 1.15, -0.42])
        d = nrm([-0.2, -1.0, -0.05])
        B.box(tuple(a + d * 0.25), (0.06, 0.3, 0.035), stock, R=align(d), r=0.02)
        B.box(tuple(a + d * 0.7), (0.05, 0.22, 0.04), bl, R=align(d), r=0.015)
        ln = 1.35 if w != "smg" else 0.95
        B.cone(a + d * 0.8, a + d * (0.8 + ln), 0.022, 0.02, bl)
        if w == "plasma" or sp.get("era_i", 0) >= 9:
            em = B.mat("plasma", col=sp.get("glow", (90, 220, 255)), kind="emit", emit=0.8)
            B.box(tuple(a + d * 1.2), (0.025, 0.25, 0.05), em, R=align(d), r=0.01)
        if modern:
            B.box(tuple(a + d * 0.65 + np.array([0.06, 0.02, 0.0])), (0.03, 0.08, 0.04), bl, R=align(d), r=0.01)
        else:
            B.cone(a + d * (0.8 + ln - 0.05), a + d * (0.8 + ln + 0.25), 0.012, 0.002, steel)   # bayonet
    elif w in ("staff", "scepter"):
        a, b = np.array([-0.6, 1.2, -0.45]), np.array([-0.85, -1.0, -0.5])
        B.cone(a, b, 0.035, 0.035, wood if w == "staff" else gold, disp=lump(0.008, 40) if w == "staff" else None)
        em = B.mat("orb", col=sp.get("glow", (120, 220, 255)), kind="emit", emit=0.9)
        B.ell(tuple(b + np.array([0, -0.08, 0])), (0.1, 0.1, 0.1), em)
        for j in range(3):
            an = j * 2.1
            B.cone(b + np.array([0, 0.12, 0]), b + np.array([math.cos(an) * 0.12, -0.18, math.sin(an) * 0.12]), 0.02, 0.012,
                   gold if w == "scepter" else wood)
    elif w == "banner":
        a, b = np.array([-0.6, 1.2, 0.0]), np.array([-0.82, -1.15, -0.3])
        B.cone(a, b, 0.03, 0.03, wood)
        B.ell(tuple(b), (0.05, 0.05, 0.05), gold)
        fm = B.mat("flag", col=sp.get("flag", sp["main"]), kind="cloth", spec=0.15, tex="folds", tex_amp=0.3, tex_scale=6,
                   sheen=0.3, paint=flag_paint(sp))
        B.part("flag", -2)
        B.frame((0, 0, 0), None, 1.0)
        B.box((b[0] - 0.45, b[1] + 0.42, b[2] - 0.05), (0.45, 0.36, 0.015), fm, r=0.01,
              disp=lambda x, y, z: 0.06 * np.sin(x * 6 + sway * 6.28 + y * 2))
    elif w == "drum":
        dm = B.mat("drum", col=sp.get("drum_col", sp["main"]), kind="wood", spec=0.4, shin=16, tex="noise", tex_amp=0.1)
        sk = B.mat("drumskin", col=(230, 214, 180), kind="cloth", spec=0.2, tex="noise", tex_amp=0.1)
        B.part("drum", 4)
        B.frame((0, 0, 0), None, 1.0)
        R = rot(-30, 25, 0)
        B.cyl((0.35, 1.05, 0.55), 0.42, 0.22, dm, R=R, e=0.04)
        B.cyl((0.35, 1.05, 0.55), 0.4, 0.235, sk, R=R, e=0.02)
        B.tor((0.35, 1.05, 0.55), 0.42, 0.03, gold, R=R @ rot(0, 0, 0) @ np.eye(3))
        st = B.mat("stick", col=(200, 170, 120), kind="wood", spec=0.3)
        B.cone((0.0, 1.1, 0.95), (0.5 + sway * 0.05, 0.55 + sway * 0.1, 0.95), 0.02, 0.02, st)
        B.ell((0.5 + sway * 0.05, 0.55 + sway * 0.1, 0.95), (0.05, 0.05, 0.05), st)
    elif w == "sling":
        lm = B.mat("sling", col=(130, 90, 56), kind="leather", spec=0.2)
        B.part("sling", 4)
        B.frame((0, 0, 0), None, 1.0)
        B.tor((0.55, 0.9, 0.6), 0.25, 0.012, lm, R=rot(30, 60, 0))
        B.ell((0.75, 0.75, 0.65), (0.07, 0.06, 0.06), B.mat("stone", col=(150, 145, 140), kind="stone", tex="stone", tex_amp=0.3))
    elif w == "torch":
        a, b = np.array([-0.6, 1.2, 0.15]), np.array([-0.75, -0.6, -0.1])
        B.cone(a, b, 0.035, 0.05, wood)
        em = B.mat("flame", col=(255, 170, 60), kind="emit", emit=1.0)
        B.ell(tuple(b + np.array([0, -0.12, 0])), (0.09, 0.18 + 0.03 * sway, 0.09), em, disp=lump(0.02, 30, sway * 6))


def flag_paint(sp):
    c2 = col(sp.get("trim", (230, 200, 90)))

    def f(base, x, y, z, look):
        out = base.copy()
        m = (np.abs(y - (-0.73 + 0.0)) < 0.04) | (np.abs(x + 1.27) < 0.05)
        out[m] = c2
        return out
    return f


def shield(B, sp, rng):
    sm = B.mat("shield", col=sp.get("shield_col", sp["main"]), kind="wood" if not sp.get("shield_metal") else "metal",
               metal=0.8 if sp.get("shield_metal") else 0.0, spec=0.5, shin=20, tex="noise", tex_amp=0.15, tex_scale=6,
               paint=shield_paint(sp))
    rim = M_metal(B, "shieldrim", sp.get("trim", (200, 160, 80)))
    B.part("shield", 5)
    B.frame((0, 0, 0), None, 1.0)
    shape = sp.get("shield_shape", "round")
    R = rot(-38, 8, 0) @ rot(0, 90, 0)
    c = np.array([-0.72, 0.95, 0.45])
    if shape == "kite":
        B.ell(tuple(c), (0.42, 0.62, 0.05), sm, R=rot(-38, 8, 0))
        B.ell(tuple(c), (0.45, 0.66, 0.04), rim, R=rot(-38, 8, 0))
    elif shape == "scutum":
        B.box(tuple(c), (0.38, 0.6, 0.04), sm, R=rot(-38, 8, 0), r=0.04,
              disp=lambda x, y, z: -0.08 * (x / 0.4) ** 2)
    else:
        B.cyl(tuple(c), 0.55, 0.035, sm, R=R, e=0.02)
        B.tor(tuple(c), 0.55, 0.035, rim, R=R)
        B.ell(tuple(c + rot(-38, 8, 0) @ np.array([0, 0, 0.05])), (0.13, 0.13, 0.1), rim, R=rot(-38, 8, 0))


def shield_paint(sp):
    em = col(sp.get("trim", (230, 200, 90)))
    pat = sp.get("shield_pat", 0)

    def f(base, x, y, z, look):
        out = base.copy()
        r = np.sqrt((x + 0.72) ** 2 + (y - 0.95) ** 2)
        if pat == 1:
            m = (np.abs(r - 0.33) < 0.04)
        elif pat == 2:
            m = np.abs((x + 0.72) - (y - 0.95) * 0.3) < 0.07
        else:
            m = (np.abs(np.sin(np.arctan2(y - 0.95, x + 0.72) * 4)) > 0.85) & (r > 0.18) & (r < 0.45)
        out[m] = em * 0.9
        return out
    return f


def fist(B, sp, M):
    wrap = B.mat("wrap", col=sp.get("wrap", (220, 210, 190)), kind="cloth", spec=0.1, tex="stripes", tex_amp=0.3, tex_scale=25)
    B.part("fist", 5)
    B.frame((0, 0, 0), None, 1.0)
    a, b = np.array([0.85, 1.4, 0.35]), np.array([0.62, 0.62, 0.6])
    B.cone(a, b, 0.17, 0.13, M["skin"], k=0.05)
    B.cone(b - nrm(b - a) * 0.25, b, 0.14, 0.14, wrap, k=0.02)
    B.ell(tuple(b + np.array([-0.02, -0.12, 0.04])), (0.17, 0.15, 0.15), wrap, k=0.06)
    for j in range(4):
        B.ell((b[0] - 0.12 + j * 0.08, b[1] - 0.22, b[2] + 0.1), (0.05, 0.05, 0.05), M["skin"], k=0.03)


def human(B, sp, rng, an):
    """A heroic bust. sp: the spec (make_spec); an: animation offsets (breath, hyaw, sway, blink)."""
    M = {}
    skin = np.array(sp["skin"], float)
    if sp.get("undead"):
        skin = np.array((196, 190, 160.0)) if "mumm" not in sp["name"].lower() else np.array((190, 170, 130.0))
    if sp.get("robot"):
        M["skin"] = B.mat("skin", col=np.array(sp["main"]) * 0.8, kind="metal", metal=0.7, spec=1.0, shin=40, tex="panel", tex_amp=0.3)
    else:
        M["skin"] = B.mat("skin", col=skin, kind="skin", spec=0.18, shin=14, tex="noise", tex_amp=0.06, tex_scale=14, sheen=0.12,
                          paint=skin_paint(sp))
    M["lip"] = B.mat("lip", col=skin * np.array([0.98, 0.74, 0.72]) * 0.9, kind="skin", spec=0.4, shin=24)
    M["eye"] = B.mat("eye", col=(170, 160, 150) if not sp.get("glow_eyes") else (30, 30, 30), kind="eye", spec=0.9, shin=70,
                     paint=eye_paint(sp.get("iris", (70, 50, 36)) if not sp.get("glow_eyes") else sp.get("glow", (120, 220, 255)),
                                     glow=bool(sp.get("glow_eyes")), cyc=bool(sp.get("cyclops"))))
    hair = np.array(sp["hair"], float)
    M["brow"] = B.mat("brow", col=hair * 0.75, kind="hair", spec=0.05, tex="noise", tex_amp=0.2, tex_scale=30)
    M["hair"] = B.mat("hair", col=hair, kind="hair", spec=0.45, shin=16, tex="hair", tex_amp=0.5, tex_scale=10, sheen=0.25)
    M["beard"] = B.mat("beardm", col=np.array(sp.get("beard_col", hair)) * 0.95, kind="hair", spec=0.3, shin=12, tex="hair",
                       tex_amp=0.5, tex_scale=12, sheen=0.2)
    br = an.get("breath", 0.0)
    hx0, hy0 = sp.get("hx", -0.08), sp.get("hy", -0.25) + br * 0.6
    hs = sp.get("hs", 0.36)
    Rh = rot(sp.get("yaw", 34) + an.get("hyaw", 0.0), sp.get("pitch", 15) + an.get("hpitch", 0.0), sp.get("roll", -4))
    byaw = sp.get("byaw", -28)
    Rb = rot(byaw, 0, 0)
    sway = an.get("sway", 0.0)
    # ------------------------------------------------ body
    B.part("body", 0)
    bo = (0.0, 0.6 + br, -0.25)
    B.frame(bo, Rb, 1.0)
    B.bo, B.bR = bo, Rb
    bw = sp.get("bw", 0.9)
    armour = sp.get("armour", "tunic")
    am = armour_mat(B, sp, armour)
    if armour in ("plate", "mail", "lamellar", "scale"):
        am = B.mat("under", col=sp["main"], kind="cloth", spec=0.1, shin=8, tex="folds", tex_amp=0.35, tex_scale=4, sheen=0.2)
        if armour in ("plate", "lamellar", "scale"):
            sp.setdefault("pauldron", "std")
    B.cone((hx0 * 0.4, -0.72, 0.2), (0, -0.3, 0.1), 0.19 * sp.get("neck", 1.0), 0.25 * sp.get("neck", 1.0), M["skin"])  # neck
    B.ell((0, -0.25, 0.0), (0.42 * bw, 0.2, 0.22), M["skin"] if armour in ("bare", "loin") else am, k=0.14)   # trapezius
    B.ell((0, 0.38, 0.0), (0.62 * bw, 0.68, 0.42), am, k=0.2)                                   # torso
    for sx in (-1, 1):
        B.ell((sx * 0.64 * bw, -0.1, 0.0), (0.33, 0.28, 0.32), am, k=0.18)                      # deltoids
        B.cone((sx * 0.76 * bw, -0.05, 0.0), (sx * 0.98 * bw, 0.95, 0.05), 0.29, 0.25, am, k=0.12)  # upper arms
        B.ell((sx * 0.27 * bw, 0.08, 0.28), (0.3, 0.22, 0.16), am, k=0.15)                      # pectorals
    if armour in ("bare", "loin"):
        B.ell((0, 0.62, 0.26), (0.34, 0.3, 0.13), am, k=0.2)
    neckline(B, sp, armour, am, M)
    armour_details(B, sp, armour, am, M, rng, sway)
    # ------------------------------------------------ head
    B.part("head", 1)
    ho = (hx0, hy0, 0.18)
    B.hf_o, B.hf_R, B.hf_s = np.array(ho), Rh, hs
    B.frame(ho, Rh, hs)
    head_geo(B, sp, M)
    if sp.get("helm") not in ("hood", "corinthian", "bucket", "greathelm", "power", "robot", "visor", "space"):
        hairdo(B, sp, M, sway)
    elif sp.get("hairstyle") in ("long", "wild", "braids") and sp.get("helm") in ("corinthian", "hood"):
        sp2 = dict(sp)
        hairdo(B, sp2, M, sway)
        B.parts = [p for p in B.parts if p.name != "hair"]
    if sp.get("helm") not in ("bucket", "greathelm", "power", "robot", "visor", "space", "corinthian"):
        beard(B, sp, M, sway)
    if sp.get("helm"):
        B.part("helm", 2)
        B.frame(ho, Rh, hs)
        helmet(B, sp, rng, sway)
    face_extras(B, sp, M, rng)
    # ------------------------------------------------ weapon and gear
    if sp.get("weapon") not in (None, "none", "fist"):
        weapon(B, sp, rng, sway)
    if sp.get("shield"):
        shield(B, sp, rng)
    if sp.get("weapon") == "fist":
        fist(B, sp, M)
    if sp.get("mount"):
        mount(B, sp, rng, an)
    if sp.get("wings"):
        wm = B.mat("feathers", col=(236, 232, 224), kind="fur", spec=0.2, tex="scale", tex_amp=0.4, tex_scale=10, sheen=0.4)
        B.part("wingsh", -3)
        B.frame((0, 0, 0), None, 1.0)
        for sx in (-1, 1):
            for j in range(4):
                B.ell((sx * (0.75 + 0.15 * j), 0.0 - 0.22 * j - 0.05 * sway * j, -0.6), (0.18, 0.55 - 0.05 * j, 0.06), wm,
                      R=rot(0, 0, sx * (-35 - 12 * j)))
    return M


def mount(B, sp, rng, an):
    """A horse (or other mount) head rising at the right edge beside the rider."""
    kind = sp.get("mount_kind", "horse")
    B.part("mount", -1)
    sway = an.get("sway", 0.0)
    if kind == "horse":
        hc = sp.get("horse_col", (110, 70, 40))
        hm = B.mat("horse", col=hc, kind="fur", spec=0.35, shin=14, tex="noise", tex_amp=0.08, tex_scale=8, sheen=0.3)
        mm = B.mat("mane", col=sp.get("mane_col", np.array(hc) * 0.4), kind="hair", spec=0.3, tex="hair", tex_amp=0.5, tex_scale=10)
        B.frame((0.92, 0.02 + an.get("breath", 0) * 0.5, -0.5), rot(58, 22 + sway * 3, 8), 0.36)
        B.cone((0, 3.2, -0.6), (0, 0.4, -0.3), 1.3, 0.75, hm, k=0.3)                             # neck
        B.ell((0, 0.0, 0.0), (0.62, 0.72, 0.75), hm, k=0.3)                                       # skull
        B.cone((0, 0.1, 0.3), (0, 0.85, 1.6), 0.5, 0.36, hm, k=0.3)                               # muzzle
        B.ell((0, 0.95, 1.6), (0.36, 0.3, 0.32), hm, k=0.15)
        for sx in (-1, 1):
            B.ell((sx * 0.48, 0.05, 0.5), (0.12, 0.12, 0.12), B.mat("eye", col=(30, 25, 22), kind="eye", spec=1.0, shin=60))
            B.cone((sx * 0.3, -0.5, -0.2), (sx * 0.42, -1.25, -0.25), 0.18, 0.04, hm, k=0.05)     # ears
            B.ell((sx * 0.2, 1.08, 1.85), (0.08, 0.06, 0.06), hm, op="sub", k=0.03)               # nostrils
        B.ell((0, -0.4, -0.7), (0.18, 0.75, 1.0), mm, R=rot(0, -20, 0), disp=lump(0.08, 6, sway))  # mane
        B.cone((0, -0.6, -0.4), (0, 2.6, -1.6), 0.25, 0.3, mm, k=0.1, disp=lump(0.1, 5, sway))
        if sp.get("barding"):
            bm = M_metal(B, "chanfron", sp["metal"])
            B.ell((0, 0.35, 0.8), (0.45, 0.65, 0.5), bm, R=rot(0, -25, 0), k=0.05)
            B.plane((0, 0.4, 1.0), (0, -0.4, 1.0), op="int") if False else None
        tack = B.mat("tack", col=(60, 36, 24), kind="leather", spec=0.4)
        B.tor((0, 0.55, 0.9), 0.48, 0.04, tack, R=rot(0, 60, 0) @ rot(0, 0, 90) @ rot(0, 90, 0))
    elif kind == "elephant":
        em = B.mat("elephant", col=(130, 120, 115), kind="skin", spec=0.15, tex="stone", tex_amp=0.2, tex_scale=8)
        B.frame((0.85, -0.05, -0.6), rot(40, 10, 0), 0.4)
        B.ell((0, 0, 0), (1.0, 1.0, 1.0), em)
        B.cone((0, 0.6, 0.6), (0.1, 2.5, 1.0), 0.45, 0.2, em, k=0.3)
        for sx in (-1, 1):
            B.ell((sx * 1.1, 0.2, -0.4), (0.9, 1.1, 0.15), em, R=rot(sx * 30, 0, 0), k=0.1)
            B.cone((sx * 0.4, 0.8, 0.8), (sx * 0.55, 1.6, 1.8), 0.13, 0.06, B.mat("tusk", col=(240, 230, 205), kind="bone", spec=0.6))
            B.ell((sx * 0.55, 0.0, 0.8), (0.08, 0.08, 0.08), B.mat("eye", col=(30, 25, 22), kind="eye", spec=1.0, shin=60))


# =====================================================================================================================
#  beasts: a snarling head-and-neck bust, turned to the right and up
# =====================================================================================================================
BEASTS = {
    #        fur colour,        skull r,            muzzle len/width, ears,     coat,   extras
    "bear": dict(col=(104, 70, 44), skull=(0.95, 0.85, 0.95), mlen=0.9, mw=0.48, ears="round", coat="fur"),
    "wolf": dict(col=(130, 126, 120), skull=(0.8, 0.75, 0.85), mlen=1.3, mw=0.36, ears="tall", coat="fur", belly=(210, 205, 195)),
    "hound": dict(col=(90, 70, 56), skull=(0.8, 0.75, 0.85), mlen=1.25, mw=0.38, ears="tall", coat="fur"),
    "jackal": dict(col=(30, 28, 34), skull=(0.75, 0.72, 0.8), mlen=1.35, mw=0.32, ears="huge", coat="smooth", gold=True),
    "genehound": dict(col=(170, 120, 130), skull=(0.8, 0.75, 0.85), mlen=1.2, mw=0.38, ears="tall", coat="smooth", glow=True),
    "cerberus": dict(col=(44, 34, 34), skull=(0.85, 0.8, 0.9), mlen=1.2, mw=0.4, ears="tall", coat="fur", heads=3, glow=True),
    "cat": dict(col=(196, 140, 70), skull=(0.85, 0.8, 0.85), mlen=0.6, mw=0.5, ears="round", coat="fur", fangs=True, belly=(230, 214, 180)),
    "boar": dict(col=(80, 60, 46), skull=(0.8, 0.8, 0.95), mlen=1.0, mw=0.4, ears="tall", coat="fur", tusks="boar"),
    "horse": dict(col=(110, 70, 40), skull=(0.62, 0.72, 0.75), mlen=1.5, mw=0.42, ears="tall", coat="smooth", mane=True),
    "elephant": dict(col=(128, 120, 116), skull=(1.0, 1.0, 1.0), mlen=0.4, mw=0.5, ears="elephant", coat="wrinkle", trunk=True, tusks="ivory"),
    "mammoth": dict(col=(110, 74, 46), skull=(1.0, 1.1, 1.0), mlen=0.4, mw=0.5, ears="small", coat="shag", trunk=True, tusks="curl"),
    "rhino": dict(col=(120, 96, 74), skull=(0.8, 0.75, 1.0), mlen=1.2, mw=0.5, ears="tall", coat="shag", horns="rhino"),
    "raptor": dict(col=(90, 110, 70), skull=(0.6, 0.6, 0.8), mlen=1.6, mw=0.32, ears=None, coat="scale", teeth=True, quills=True, belly=(200, 190, 150)),
    "trex": dict(col=(96, 84, 60), skull=(0.85, 0.8, 1.0), mlen=1.7, mw=0.55, ears=None, coat="scale", teeth=True, belly=(190, 170, 130)),
    "trike": dict(col=(120, 110, 70), skull=(0.8, 0.8, 0.9), mlen=1.2, mw=0.45, ears=None, coat="scale", frill=True, horns="trike", beak=True),
    "ankylo": dict(col=(110, 100, 74), skull=(0.9, 0.7, 0.9), mlen=0.8, mw=0.6, ears=None, coat="scale", plates=True, beak=True),
    "stego": dict(col=(100, 120, 80), skull=(0.55, 0.5, 0.7), mlen=0.9, mw=0.3, ears=None, coat="scale", backplates=True, beak=True),
    "sauropod": dict(col=(110, 116, 96), skull=(0.55, 0.5, 0.7), mlen=0.7, mw=0.35, ears=None, coat="scale", longneck=True),
    "dragon": dict(col=(150, 40, 36), skull=(0.75, 0.7, 0.9), mlen=1.5, mw=0.4, ears=None, coat="scale", teeth=True, horns="dragon", wings=True, glow=True, belly=(220, 180, 100)),
    "bug": dict(col=(60, 50, 40), skull=(0.8, 0.7, 0.9), mlen=0.3, mw=0.5, ears=None, coat="chitin", mandibles=True, antennae=True),
    "alien": dict(col=(36, 34, 46), skull=(0.6, 0.6, 1.4), mlen=0.8, mw=0.35, ears=None, coat="chitin", teeth=True, dome=True),
    "hawk": dict(col=(120, 84, 50), skull=(0.75, 0.75, 0.8), mlen=0.5, mw=0.3, ears=None, coat="feather", beakhook=True, belly=(230, 220, 200)),
    "toad": dict(col=(110, 130, 60), skull=(1.0, 0.7, 0.9), mlen=0.6, mw=0.8, ears=None, coat="wart", wide=True),
    "lizard": dict(col=(70, 110, 80), skull=(0.65, 0.6, 0.8), mlen=1.2, mw=0.36, ears=None, coat="scale", teeth=True, quills=True),
    "seabeast": dict(col=(50, 110, 120), skull=(0.8, 0.7, 1.0), mlen=1.4, mw=0.45, ears=None, coat="scale", teeth=True, fins=True, glow=True),
}


def beast(B, sp, rng, an):
    sp_ = BEASTS[sp["beast"]]
    P = dict(sp_)
    P.update(sp.get("beast_over", {}))
    c = np.array(P["col"], float)
    coat = P["coat"]
    tex = {"fur": ("fur", 0.5, 12), "shag": ("fur", 0.7, 9), "smooth": ("noise", 0.1, 10), "wrinkle": ("stone", 0.25, 9),
           "scale": ("scale", 0.5, 16), "chitin": ("panel", 0.3, 4), "feather": ("scale", 0.4, 12), "wart": ("stone", 0.3, 10)}[coat]
    met = 0.35 if coat == "chitin" else 0.0
    fm = B.mat("coat", col=c, kind="fur" if coat in ("fur", "shag", "feather") else "skin" if coat in ("smooth", "wrinkle", "wart") else "scale",
               spec=0.25 if coat != "chitin" else 1.0, shin=14 if coat != "chitin" else 40, tex=tex[0], tex_amp=tex[1],
               tex_scale=tex[2], sheen=0.35, metal=met, paint=coat_paint(P))
    eyec = (255, 200, 60) if not P.get("glow") else sp.get("glow", (255, 90, 40))
    em = B.mat("beasteye", col=eyec, kind="emit" if P.get("glow") else "eye", emit=0.5, spec=1.2, shin=70)
    tooth = B.mat("tooth", col=(236, 226, 200), kind="bone", spec=0.6, shin=30)
    mouth = B.mat("mouth", col=(90, 24, 30), kind="skin", spec=0.4)
    horn = B.mat("bhorn", col=sp.get("horn_col", (220, 205, 170)), kind="bone", spec=0.5, shin=24, tex="stripes", tex_amp=0.2, tex_scale=10)
    sway = an.get("sway", 0.0)
    br = an.get("breath", 0.0)
    disp = tufts(0.05, 6) if coat in ("fur", "shag") else None
    big = sp.get("bsize", 1.0)
    heads = P.get("heads", 1)
    hlist = [((0.12, -0.2 + br * 0.5, 0.2), 0.44 * big, 1.0)]
    if heads == 3:
        hlist = [((0.15, -0.05 + br * 0.5, 0.2), 0.3, 1.0), ((-0.62, -0.25 + br * 0.4, -0.3), 0.24, 0.8),
                 ((0.85, 0.15 + br * 0.4, -0.35), 0.22, 0.8)]
    # neck and shoulders
    B.part("bneck", 0)
    B.frame((0, 0, 0), None, 1.0)
    if P.get("longneck"):
        for j in range(6):
            t = j / 5
            B.ell((0.1 - 0.5 * t + 0.3 * t * t, -0.2 + 1.3 * t, -0.2 - 0.3 * t), (0.22 + 0.25 * t, 0.3, 0.25 + 0.25 * t), fm, k=0.2)
    else:
        nk = 0.6 if coat in ("scale", "chitin") else 0.8
        B.cone((-0.3, 1.4, -0.5), (hlist[0][0][0] - 0.15, hlist[0][0][1] + 0.15, -0.2), 0.95 * big * nk, 0.5 * big * nk, fm, k=0.3, disp=disp)
        B.ell((-0.45, 1.25, -0.6), (1.1 * nk, 0.55, 0.6), fm, k=0.3, disp=disp)
        if heads == 3:
            for (o, s, _) in hlist[1:]:
                B.cone((o[0] * 0.6, 1.2, -0.5), (o[0], o[1] + 0.2, o[2]), 0.45, 0.3, fm, k=0.25, disp=disp)
    if P.get("backplates"):
        pm = B.mat("plates", col=(170, 90, 50), kind="bone", spec=0.3, tex="stripes", tex_amp=0.2)
        for j in range(4):
            B.ell((-0.6 - 0.15 * j, 0.6 - 0.25 * j + 0.1 * j * j * 0.0, -0.6), (0.06, 0.32, 0.25), pm, R=rot(0, 0, -20 - 10 * j))
    if P.get("wings"):
        B.part("wings", -2)
        B.frame((0, 0, 0), None, 1.0)
        wm = B.mat("wing", col=c * 0.7, kind="skin", spec=0.3, tex="folds", tex_amp=0.3, tex_scale=4, sheen=0.4)
        for sx, sz in ((-1, -1.0), (1, -1.1)):
            base = np.array([-0.4 + sx * 0.35, 0.5, sz])
            tip = base + np.array([sx * 0.45 - 0.2, -1.2 - sway * 0.08, -0.1])
            B.cone(base, tip, 0.05, 0.02, horn)
            B.ell(tuple((base + tip) / 2 + np.array([sx * 0.12, 0.2, 0])), (0.32, 0.62, 0.02), wm, R=rot(0, 0, sx * -20))
    if P.get("fins"):
        fn = B.mat("fin", col=c * 1.2, kind="skin", spec=0.4, tex="stripes", tex_amp=0.3, tex_scale=10)
        B.ell((-0.5, 0.0, -0.6), (0.08, 0.6, 0.35), fn, R=rot(0, 0, -20))
    for hi, (o, s, sc) in enumerate(hlist):
        B.part("bhead%d" % hi, 1)
        R = rot(52 + an.get("hyaw", 0) * 1.5 - (hi * 60 if hi == 1 else 0), 14 + an.get("hpitch", 0), 0)
        B.frame(o, R, s)
        sk = P["skull"]
        B.ell((0, 0, 0), sk, fm, disp=disp)
        ml, mw = P["mlen"], P["mw"]
        if P.get("dome"):
            B.ell((0, -0.4, -0.9), (0.45, 0.45, 1.1), fm, R=rot(0, -25, 0), k=0.2)
        open_ = sp.get("snarl", 0.25) + an.get("jaw", 0.0) + (0.25 if P.get("teeth") else 0.0)
        if ml > 0.35:
            B.cone((0, 0.05, sk[2] * 0.4), (0, 0.18, sk[2] * 0.4 + ml), mw * 1.15, mw * 0.75, fm, k=0.25, disp=disp)
            # lower jaw, open
            ja = rot(0, -12 - 25 * open_, 0)
            B.cone((0, 0.4, sk[2] * 0.3), tuple(np.array([0, 0.4, sk[2] * 0.3]) + ja @ np.array([0, 0, ml * 0.95])), mw * 0.8, mw * 0.5, fm,
                   k=0.12)
            tip = np.array([0, 0.18, sk[2] * 0.4 + ml])
            if P.get("beak") or P.get("beakhook"):
                bk = B.mat("beak", col=(70, 60, 50) if not P.get("beakhook") else (230, 190, 70), kind="bone", spec=0.6, shin=30)
                B.cone(tuple(tip - np.array([0, 0, 0.3])), tuple(tip + np.array([0, 0.35 if P.get("beakhook") else 0.1, 0.25])),
                       mw * 0.8, 0.05, bk, k=0.05)
            elif coat in ("fur", "shag", "smooth", "wrinkle") and not P.get("trunk"):
                B.ell(tuple(tip + np.array([0, -0.05, 0.05])), (mw * 0.55, mw * 0.4, mw * 0.35), B.mat("nose", col=(30, 24, 24), kind="skin",
                      spec=0.8, shin=40))
            if P.get("teeth") or coat in ("fur", "shag"):
                for j in range(5 if P.get("teeth") else 2):
                    zz = sk[2] * 0.4 + ml * (0.95 - j * 0.17)
                    for sx in (-1, 1):
                        B.cone((sx * mw * 0.55, 0.3, zz), (sx * mw * 0.5, 0.56 + (0.12 if j == 0 else 0), zz), 0.06 if P.get('teeth') else 0.05, 0.005, tooth)
            B.ell((0, 0.4, sk[2] * 0.4 + ml * 0.5), (mw * 0.6, 0.12 + 0.15 * open_, ml * 0.45), mouth)
        else:
            B.ell((0, 0.25, sk[2] * 0.85), (mw, 0.4, 0.35), fm, k=0.2)
        # eyes and brows
        ez = sk[2] * 0.55
        for sx in (-1, 1):
            B.ell((sx * sk[0] * 0.62, -0.12, ez), (0.13, 0.11 * (1 - an.get("blink", 0) * 0.8), 0.1), em)
            B.ell((sx * sk[0] * 0.6, -0.26, ez + 0.05), (0.2, 0.07, 0.14), fm, R=rot(0, 0, sx * -15), k=0.06)
        ears = P.get("ears")
        for sx in (-1, 1):
            if ears == "tall":
                B.cone((sx * sk[0] * 0.55, -sk[1] * 0.7, -0.1), (sx * sk[0] * 0.75, -sk[1] * 1.55, -0.25), 0.22, 0.04, fm, k=0.08)
            elif ears == "huge":
                B.cone((sx * sk[0] * 0.5, -sk[1] * 0.7, -0.1), (sx * sk[0] * 0.7, -sk[1] * 2.1, -0.2), 0.26, 0.04, fm, k=0.08)
            elif ears == "round":
                B.ell((sx * sk[0] * 0.7, -sk[1] * 0.75, -0.1), (0.2, 0.2, 0.1), fm, k=0.08)
            elif ears == "small":
                B.ell((sx * sk[0] * 0.9, -0.1, -0.2), (0.15, 0.3, 0.1), fm, k=0.08)
            elif ears == "elephant":
                B.ell((sx * sk[0] * 1.1, 0.2, -0.45), (0.9, 1.1, 0.12), fm, R=rot(sx * 25, 0, 0), k=0.1)
        if P.get("trunk"):
            pts = [(0, 0.3, sk[2] * 0.8), (0, 0.9, sk[2] * 1.0 + 0.1), (0.05, 1.6, sk[2] * 0.95 + 0.25 + sway * 0.05),
                   (0.15, 2.2, sk[2] * 0.9 + 0.45 + sway * 0.1)]
            rr = [0.42, 0.32, 0.24, 0.17]
            for j in range(3):
                B.cone(pts[j], pts[j + 1], rr[j], rr[j + 1], fm, k=0.12)
        tk = P.get("tusks")
        if tk:
            tm = B.mat("tusk", col=(240, 230, 205), kind="bone", spec=0.6, shin=30)
            for sx in (-1, 1):
                if tk == "curl":
                    pts = [(sx * 0.35, 0.6, sk[2] * 0.7), (sx * 0.6, 1.3, sk[2] * 1.0 + 0.3), (sx * 0.9, 1.6, sk[2] * 1.0 + 1.0),
                           (sx * 0.7, 1.2, sk[2] + 1.5)]
                    rr = [0.15, 0.13, 0.1, 0.05]
                elif tk == "boar":
                    pts = [(sx * 0.3, 0.42, sk[2] * 0.4 + ml * 0.8), (sx * 0.45, 0.25, sk[2] * 0.4 + ml * 0.85), (sx * 0.5, -0.05, sk[2] * 0.4 + ml * 0.75)]
                    rr = [0.06, 0.05, 0.01]
                else:
                    pts = [(sx * 0.35, 0.6, sk[2] * 0.7), (sx * 0.45, 1.3, sk[2] * 1.0 + 0.3), (sx * 0.4, 1.6, sk[2] + 1.0)]
                    rr = [0.14, 0.11, 0.03]
                for j in range(len(pts) - 1):
                    B.cone(pts[j], pts[j + 1], rr[j], rr[j + 1], tm, k=0.04)
        hs_ = P.get("horns")
        if hs_ == "rhino":
            B.cone((0, -0.05, sk[2] * 0.4 + ml * 0.75), (0, -0.85, sk[2] * 0.4 + ml * 1.0), 0.25, 0.03, horn, k=0.05)
            B.cone((0, -0.2, sk[2] * 0.4 + ml * 0.35), (0, -0.6, sk[2] * 0.4 + ml * 0.4), 0.16, 0.03, horn, k=0.05)
        elif hs_ == "trike":
            for sx in (-1, 1):
                B.cone((sx * 0.35, -0.45, 0.4), (sx * 0.5, -1.0, 1.6), 0.13, 0.02, horn, k=0.05)
            B.cone((0, 0.0, sk[2] * 0.4 + ml * 0.7), (0, -0.35, sk[2] * 0.4 + ml * 0.95), 0.12, 0.02, horn, k=0.05)
        elif hs_ == "dragon":
            for sx in (-1, 1):
                pts = [(sx * 0.4, -0.55, -0.2), (sx * 0.6, -1.0, -0.8), (sx * 0.55, -1.25, -1.5)]
                for j in range(2):
                    B.cone(pts[j], pts[j + 1], 0.16 - 0.06 * j, 0.1 - 0.08 * j, horn, k=0.04)
                B.cone((sx * 0.7, 0.0, -0.3), (sx * 1.1, 0.2, -0.8), 0.08, 0.02, horn)
        if P.get("frill"):
            B.ell((0, -0.5, -0.5), (1.5, 1.3, 0.15), fm, R=rot(0, 25, 0), k=0.1)
        if P.get("quills"):
            qm = B.mat("quill", col=sp.get("crest_col", (200, 80, 40)), kind="fur", tex="hair", tex_amp=0.4, tex_scale=12)
            for j in range(5):
                B.cone((0, -0.5, 0.3 - j * 0.35), (0, -1.0 - 0.1 * j, -0.2 - j * 0.45), 0.08, 0.02, qm)
        if P.get("plates"):
            for j in range(5):
                B.cone((0.0, -0.5, 0.4 - j * 0.3), (0.0, -0.8, 0.3 - j * 0.3), 0.14, 0.03, horn)
        if P.get("mandibles"):
            for sx in (-1, 1):
                pts = [(sx * 0.35, 0.4, 0.8), (sx * 0.55, 0.6, 1.4), (sx * 0.2, 0.7, 1.8)]
                for j in range(2):
                    B.cone(pts[j], pts[j + 1], 0.12 - 0.04 * j, 0.08 - 0.06 * j, horn, k=0.03)
            for sx in (-1, 1):
                B.ell((sx * 0.55, -0.25, 0.55), (0.3, 0.3, 0.25), B.mat("compound", col=(60, 20, 30), kind="metal", metal=1.0, spec=1.5,
                      shin=50, tex="scale", tex_amp=0.4, tex_scale=40))
        if P.get("antennae"):
            for sx in (-1, 1):
                B.cone((sx * 0.25, -0.6, 0.6), (sx * (0.7 + sway * 0.05), -2.0, 0.9), 0.05, 0.015, horn)
        if P.get("mane"):
            mm = B.mat("mane", col=c * 0.35, kind="hair", spec=0.3, tex="hair", tex_amp=0.5, tex_scale=10)
            B.ell((0, -0.6, -0.8), (0.2, 0.7, 1.0), mm, R=rot(0, -25, 0), disp=lump(0.08, 6, sway))
        if P.get("gold"):
            gm = B.mat("gold", col=(240, 196, 80), kind="metal", metal=1.0, spec=1.3, shin=40)
            B.part("collar", 2)
            B.frame((0, 0, 0), None, 1.0)
            B.tor((-0.05, 0.62, 0.05), 0.55, 0.09, gm, R=rot(0, 20, 0), disp=None)
        if sp.get("armour_beast"):
            bm = M_metal(B, "barding", sp["metal"])
            B.ell((0, -0.15, sk[2] * 0.4 + ml * 0.3), (mw * 1.25, 0.5, ml * 0.5 + 0.3), bm, k=0.02)
            B.plane((0, 0.05, 0), (0, 1, 0))


def coat_paint(P):
    belly = P.get("belly")
    stripes = P.get("stripes")

    def f(base, x, y, z, look):
        out = base.copy()
        if belly is not None:
            m = smoothstep(0.1, 0.45, y)[:, None]
            out = mix(out, col(belly)[None, :] * (out.mean(1, keepdims=True) / (np.mean(col(P["col"])) + 1e-3)) * 0.9, m * 0.6)
        return out
    return f


# =====================================================================================================================
#  machines: a low-angle hero shot
# =====================================================================================================================
def machine(B, sp, rng, an):
    k = sp["machine"]
    main = sp["main"]
    hull = B.mat("hull", col=main, kind="metal", metal=0.55, spec=0.9, shin=30, tex=sp.get("mtex", "panel"), tex_amp=0.35, tex_scale=5)
    dark = M_metal(B, "darkmetal", (62, 64, 70), rough=True)
    tread = B.mat("tread", col=(46, 44, 40), kind="leather", metal=0.0, spec=0.35, tex="stripes", tex_amp=0.6, tex_scale=18)
    wood = B.mat("wood", col=(120, 80, 46), kind="wood", spec=0.25, tex="hair", tex_amp=0.3, tex_scale=6)
    glow = sp.get("glow", (90, 220, 255))
    em = B.mat("mglow", col=glow, kind="emit", emit=0.8)
    br = an.get("breath", 0.0)
    sway = an.get("sway", 0.0)
    B.part("machine", 0)
    if k in ("tank", "hovertank", "halftrack", "truck", "car", "aa", "rocket", "carrier"):
        R = rot(-38 + an.get("hyaw", 0) * 0.5, 12, 0)
        B.frame((0.05, 0.42 + br * 0.3, 0.0), R, 0.55)
        hov = k == "hovertank"
        tr = k in ("tank", "aa", "carrier") or (k == "halftrack")
        B.box((0, 0, 0), (0.95, 0.32, 1.55), hull, r=0.12)
        B.box((0, -0.25, 0.9), (0.85, 0.2, 0.65), hull, R=rot(0, -18, 0), r=0.08, k=0.05)
        if tr:
            for sx in (-1, 1):
                B.box((sx * 1.05, 0.25, 0), (0.25, 0.32, 1.6), tread, r=0.25)
                for j in range(5):
                    B.cyl((sx * 1.12, 0.32, -1.1 + j * 0.55), 0.22, 0.12, dark, R=rot(0, 0, 90), e=0.03)
        elif hov:
            for sx in (-1, 1):
                B.ell((sx * 0.95, 0.35, 0), (0.25, 0.15, 1.3), dark)
                B.ell((sx * 0.95, 0.47, 0), (0.18, 0.05, 1.1), em)
        else:
            for sx in (-1, 1):
                for zz in (-1.0, 0.9):
                    B.cyl((sx * 0.95, 0.4, zz), 0.32, 0.12, tread, R=rot(0, 0, 90), e=0.06)
        if k in ("tank", "hovertank"):
            B.part("turret", 1)
            B.frame((0.05, 0.42 + br * 0.3, 0.0), R @ rot(an.get("hyaw", 0) * 1.0, 0, 0), 0.55)
            B.ell((0, -0.55, -0.15), (0.75, 0.32, 0.85), hull, k=0.0)
            B.box((0, -0.5, -0.15), (0.72, 0.2, 0.8), hull, r=0.15, k=0.1)
            B.cyl((0, -0.6, 1.4), 0.08, 1.35, dark, R=rot(0, 90 - 6, 0), e=0.02)
            B.cyl((0, -0.53, 2.75), 0.12, 0.12, dark, R=rot(0, 84, 0), e=0.03)
            B.cyl((0.3, -0.9, -0.3), 0.18, 0.08, dark, e=0.03)
            if hov or sp.get("era_i", 7) >= 9:
                B.box((0, -0.45, 0.6), (0.5, 0.04, 0.2), em, r=0.02)
        elif k == "aa":
            for sx in (-1, 1):
                B.cyl((sx * 0.2, -0.9, 0.6), 0.06, 0.95, dark, R=rot(0, 55, 0), e=0.02)
            B.ell((0, -0.5, 0.0), (0.55, 0.3, 0.55), hull)
        elif k == "rocket":
            for j in range(4):
                B.box((-0.4 + j * 0.27, -0.6, -0.2), (0.1, 0.05, 1.2), dark, R=rot(0, 22, 0), r=0.02)
        elif k in ("truck", "car", "halftrack", "carrier"):
            B.box((0, -0.55, 0.75), (0.85, 0.32, 0.45), hull, r=0.1, k=0.05)
            B.box((0, -0.62, 1.15), (0.7, 0.18, 0.04), B.mat("glass", col=(120, 170, 200), kind="metal", metal=1.0, spec=1.4, shin=60), r=0.03)
            if k in ("truck",) and sp.get("cargo") == "missile":
                B.cyl((0, -0.85, -0.5), 0.2, 0.9, B.mat("missile", col=(220, 220, 210), kind="metal", metal=0.5, spec=1.0), R=rot(0, 70, 0), e=0.1)
        for sx in (-1, 1):
            B.ell((sx * 0.6, -0.1, 1.55), (0.12, 0.08, 0.05), em if sp.get("era_i", 7) >= 9 else B.mat("lamp", col=(255, 240, 200), kind="emit", emit=0.3))
    elif k in ("drone", "relay"):
        R = rot(-30 + an.get("hyaw", 0), 15, 6 * math.sin(sway * 3.0))
        B.frame((0.05, -0.1 + br * 1.2, 0.0), R, 0.62)
        B.ell((0, 0, 0), (0.75, 0.45, 0.9), hull)
        B.ell((0, 0.15, 0.75), (0.35, 0.35, 0.3), dark, k=0.05)
        B.ell((0, 0.15, 1.0), (0.22, 0.22, 0.1), em)
        for sx in (-1, 1):
            for sz in (-1, 1):
                p = np.array([sx * 1.4, -0.1, sz * 1.1])
                B.cone((sx * 0.5, 0, sz * 0.4), tuple(p), 0.12, 0.08, hull, k=0.05)
                B.cyl(tuple(p), 0.14, 0.12, dark, e=0.03)
                B.cyl(tuple(p - np.array([0, 0.16, 0])), 0.65, 0.008, B.mat("blur", col=(160, 170, 180), kind="metal", metal=0.6, spec=0.5,
                      tex="noise", tex_amp=0.5, tex_scale=6), e=0.004)
        if k == "relay":
            B.cone((0, -0.4, -0.3), (0, -1.5, -0.4), 0.05, 0.03, dark)
            B.ell((0, -1.55, -0.4), (0.1, 0.1, 0.1), em)
            B.ell((0, -0.55, -0.2), (0.5, 0.08, 0.5), dark, R=rot(0, 20, 0))
        else:
            B.cyl((0, 0.55, 0.3), 0.07, 0.4, dark, R=rot(0, 80, 0), e=0.02)
    elif k == "cannon":
        R = rot(-42, 14 + an.get("hpitch", 0), 0)
        B.frame((0.0, 0.35 + br * 0.3, 0.0), R, 0.55)
        brz = M_metal(B, "bronze", sp.get("metal", (190, 130, 70)))
        B.cone((0, -0.1, -1.0), (0, -0.55, 1.9), 0.42, 0.25, brz)
        B.ell((0, -0.08, -1.1), (0.35, 0.35, 0.3), brz, k=0.05)
        B.tor((0, -0.53, 1.85), 0.27, 0.07, brz, R=rot(0, 80, 0))
        B.cyl((0, -0.53, 1.95), 0.17, 0.15, B.mat("bore", col=(10, 8, 8), kind="cloth"), R=rot(0, 80, 0), op="sub")
        B.box((0, 0.45, -0.3), (0.35, 0.18, 1.3), wood, R=rot(0, -12, 0), r=0.05)
        for sx in (-1, 1):
            B.cyl((sx * 0.7, 0.5, 0.0), 0.7, 0.07, wood, R=rot(0, 0, 90), e=0.03)
            B.tor((sx * 0.72, 0.5, 0.0), 0.68, 0.05, dark, R=rot(0, 0, 90))
            B.cyl((sx * 0.72, 0.5, 0.0), 0.14, 0.12, dark, R=rot(0, 0, 90), e=0.03)
        em2 = B.mat("smoke", col=(200, 190, 170), kind="cloth", spec=0.0)
        B.ell((0, -0.65, 2.4), (0.25 + 0.05 * sway, 0.2, 0.25), em2, disp=lump(0.05, 12, sway))
    elif k == "wagon":
        R = rot(-38, 12, 0)
        B.frame((0.0, 0.25, 0.0), R, 0.55)
        B.box((0, 0, 0), (0.9, 0.6, 1.6), wood, r=0.05)
        for j in range(3):
            B.box((0.92, -0.1, -0.8 + j * 0.8), (0.04, 0.12, 0.15), dark, op="sub")
        B.box((0, -0.6, 0), (0.95, 0.06, 1.65), dark, r=0.02)
        for zz in (-1.0, 1.0):
            B.cyl((1.0, 0.65, zz), 0.55, 0.06, wood, R=rot(0, 0, 90), e=0.02)
            B.tor((1.02, 0.65, zz), 0.53, 0.05, dark, R=rot(0, 0, 90))
        B.cyl((0.5, -0.75, 1.0), 0.06, 0.7, dark, R=rot(0, 70, 0))
    elif k == "aircraft":
        R = rot(-30 + an.get("hyaw", 0), 12, -12 + 4 * math.sin(sway * 3))
        B.frame((0.05, -0.05 + br, 0.0), R, 0.5)
        B.ell((0, 0, 0), (0.42, 0.42, 1.9), hull)
        B.ell((0, -0.32, 0.2), (0.25, 0.22, 0.45), B.mat("glass", col=(120, 170, 200), kind="metal", metal=1.0, spec=1.4, shin=60))
        for sx in (-1, 1):
            B.box((sx * 1.3, 0.1, 0.3), (1.2, 0.05, 0.4), hull, R=rot(0, 0, sx * -5), r=0.03)
            if sp.get("biplane"):
                B.box((sx * 1.2, -0.65, 0.4), (1.1, 0.05, 0.38), hull, r=0.03)
                B.cyl((sx * 1.4, -0.28, 0.4), 0.03, 0.35, wood)
        B.box((0, -0.4, -1.65), (0.04, 0.35, 0.3), hull, r=0.03)
        B.box((0, 0.0, -1.7), (0.6, 0.04, 0.25), hull, r=0.03)
        B.cyl((0, 0, 1.95), 0.12, 0.08, dark, R=rot(0, 90, 0), e=0.03)
        B.cyl((0, 0, 2.02), 0.95, 0.01, B.mat("blur", col=(160, 170, 180), kind="metal", metal=0.6, spec=0.5, tex="noise", tex_amp=0.5),
              R=rot(0, 90, 0), e=0.005)
    elif k in ("mech", "titan", "golem", "gearmint", "ballista"):
        # a big robot / construct head-and-shoulders
        stone = k == "golem"
        hm = hull if not stone else B.mat("stone", col=sp.get("main", (130, 124, 116)), kind="stone", spec=0.15, tex="stone", tex_amp=0.4,
                                          tex_scale=5)
        B.frame((0.0, 0.62 + br, -0.3), rot(-25, 0, 0), 1.0)
        B.box((0, 0.35, 0), (0.62, 0.62, 0.42), hm, r=0.2)
        for sx in (-1, 1):
            B.ell((sx * 0.82, -0.12, 0.0), (0.42, 0.38, 0.42), hm, k=0.05 if not stone else 0.15, disp=lump(0.03, 8) if stone else None)
            B.cone((sx * 0.95, 0.0, 0.0), (sx * 1.1, 1.0, 0.1), 0.3, 0.26, hm if stone else dark, k=0.1)
        B.ell((0, 0.2, 0.42), (0.2, 0.2, 0.08), em)
        if k == "gearmint":
            gm = B.mat("gold", col=(240, 196, 80), kind="metal", metal=1.0, spec=1.3, shin=40)
            B.cyl((0.0, 0.3, 0.45), 0.35, 0.05, gm, R=rot(0, 90, 0), e=0.02, disp=lambda x, y, z: -0.03 * (np.sin(np.arctan2(y, x) * 12) > 0))
        if k == "ballista":
            B.box((-0.7, -0.15, 0.5), (0.9, 0.04, 0.05), wood, R=rot(0, 0, 12), r=0.02)
            B.cone((-0.6, 0.0, 0.35), (0.4, -0.8, 0.5), 0.03, 0.03, wood)
        B.part("mhead", 1)
        B.frame((-0.02, -0.22 + br * 0.6, 0.15), rot(30 + an.get("hyaw", 0), 14, -3), 0.3)
        if stone:
            B.ell((0, 0, 0), (0.9, 0.95, 0.9), hm, disp=lump(0.06, 6))
            B.ell((0, -0.25, 0.75), (0.75, 0.2, 0.3), hm, k=0.1)
            for sx in (-1, 1):
                B.ell((sx * 0.32, 0.0, 0.82), (0.12, 0.08, 0.06), em)
        else:
            B.box((0, 0, 0), (0.75, 0.8, 0.85), hull, r=0.3)
            B.box((0, -0.02, 0.88), (0.62, 0.09, 0.06), em, r=0.04)
            B.box((0, 0.55, 0.85), (0.35, 0.2, 0.08), dark, r=0.05)
            for sx in (-1, 1):
                B.cyl((sx * 0.82, 0.0, 0.0), 0.25, 0.12, dark, R=rot(0, 0, 90), e=0.04)
            B.cone((0.4, -0.75, -0.2), (0.55, -1.6, -0.3), 0.04, 0.02, dark)
            if k == "titan":
                B.box((0, -0.95, 0.0), (0.12, 0.25, 0.75), hull, r=0.06)
    elif k == "siege":
        R = rot(-38, 12, 0)
        B.frame((0.0, 0.25, 0.0), R, 0.55)
        B.box((0, 0.3, 0), (0.8, 0.25, 1.4), wood, r=0.05)
        for zz in (-0.9, 0.9):
            for sx in (-1, 1):
                B.cyl((sx * 0.9, 0.6, zz), 0.45, 0.06, wood, R=rot(0, 0, 90), e=0.02)
        B.cone((0, 0.0, -0.8), (0, -1.6, 0.4), 0.09, 0.07, wood)
        B.ell((0, -1.6, 0.45), (0.25, 0.12, 0.25), wood)
        B.box((0, -0.35, -0.3), (0.85, 0.06, 0.06), dark, r=0.02)


# =====================================================================================================================
#  who looks like what: cultures, roles, name keywords
# =====================================================================================================================
BRONZE, IRON, STEEL, GOLD, DARK = (196, 140, 70), (130, 132, 140), (185, 190, 202), (235, 192, 80), (70, 70, 80)
# per culture: skin index range, hair choices, beard odds, helm / armour by role, metal, palette (main, trim), extras
K = dict
CULT = {
    "prehistoric": K(skin=(2, 5), hair=(0, 1, 2, 3), beard=0.8, hairstyle=("wild", "long", "braids"), metal=IRON,
                     helm=K(any=(None, None, "fur", "wolfpelt", "bearpelt", "headband")), armour=K(any=("furs", "bare", "furs")),
                     main=(120, 86, 56), trim=(200, 180, 140), paint=0.6, dirt=0.25),
    "bronze": K(skin=(2, 4), hair=(0, 1, 2), beard=0.7, metal=BRONZE, helm=K(any=(None, "conical", "headband")),
                armour=K(any=("leather", "bare", "tunic")), main=(140, 100, 60), trim=BRONZE, paint=0.3),
    "greek": K(skin=(1, 3), hair=(0, 1, 2, 3), beard=0.6, metal=BRONZE, helm=K(any=("corinthian", "attic"), ranged=(None, "headband", "attic"),
               brawler=(None, "headband")), armour=K(any=("plate",), ranged=("tunic",), brawler=("bare", "tunic")), main=(170, 40, 36), trim=GOLD,
               cape=0.6),
    "roman": K(skin=(1, 3), hair=(0, 1, 2), beard=0.15, metal=STEEL, helm=K(any=("galea",), brawler=(None,), ranged=("galea", None)),
               armour=K(any=("plate",), ranged=("tunic", "mail"), brawler=("bare", "tunic")), main=(170, 36, 36), trim=GOLD, cape=0.5),
    "egypt": K(skin=(3, 5), hair=(0,), beard=0.1, hairstyle=("crop", "bald", "short"), metal=GOLD, helm=K(any=("nemes", "headband", None, "khepresh")),
               armour=K(any=("bare", "leather"), elite=("scale",)), main=(220, 210, 190), trim=(60, 120, 200), collar_gold=True),
    "kush": K(skin=(5, 7), hair=(0,), beard=0.2, hairstyle=("crop", "short", "bald"), metal=GOLD, helm=K(any=("headband", None, "cap")),
              armour=K(any=("bare", "leather")), main=(200, 170, 120), trim=GOLD, collar_gold=True),
    "mesopotamia": K(skin=(2, 4), hair=(0, 1), beard=0.95, beardstyle=("long", "braided", "full"), metal=BRONZE, helm=K(any=("conical", "conical", "turban")),
                     armour=K(any=("scale", "robe"), brawler=("bare", "tunic")), main=(60, 70, 150), trim=GOLD),
    "persian": K(skin=(2, 4), hair=(0, 1), beard=0.9, beardstyle=("long", "full", "braided"), metal=GOLD, helm=K(any=("turban", "conical")),
                 armour=K(any=("scale", "robe")), main=(110, 50, 140), trim=GOLD),
    "celtic": K(skin=(0, 2), hair=(2, 3, 4, 5, 6), beard=0.5, beardstyle=("moustache_long", "full"), hairstyle=("wild", "long", "braids"), metal=IRON,
                helm=K(any=(None, None, "headband", "horn")), armour=K(any=("bare", "tunic", "mail")), main=(50, 110, 60), trim=GOLD, paint=0.5,
                paint_col=(40, 70, 170)),
    "norse": K(skin=(0, 1), hair=(3, 4, 5, 6, 1), beard=0.9, beardstyle=("full", "braided", "long"), hairstyle=("long", "braids", "wild"), metal=IRON,
               helm=K(any=("horn", "nasal", "spangen", None)), armour=K(any=("mail", "furs", "leather")), main=(70, 60, 50), trim=(200, 190, 170),
               collar="fur", paint=0.25, paint_col=(30, 40, 60)),
    "steppe": K(skin=(2, 3), hair=(0, 1), beard=0.7, beardstyle=("moustache_long", "goatee", "short"), metal=IRON, helm=K(any=("conical", "fur", "ushanka")),
                armour=K(any=("lamellar", "leather", "furs")), main=(120, 50, 40), trim=GOLD),
    "chinese": K(skin=(1, 2), hair=(0,), beard=0.4, beardstyle=("moustache_long", "goatee"), hairstyle=("topknot",), metal=IRON,
                 helm=K(any=("conical", "conical", None)), armour=K(any=("lamellar",), brawler=("tunic", "bare")), main=(160, 30, 30), trim=GOLD),
    "japanese": K(skin=(1, 2), hair=(0,), beard=0.3, beardstyle=("moustache", "goatee"), hairstyle=("topknot",), metal=DARK,
                  helm=K(any=("kabuto",), reach=("jingasa", "kabuto"), ranged=("jingasa",), brawler=("headband", None)),
                  armour=K(any=("lamellar",), brawler=("bare",)), main=(150, 30, 30), trim=GOLD),
    "korean": K(skin=(1, 2), hair=(0,), beard=0.5, beardstyle=("moustache_long", "goatee"), hairstyle=("topknot",), metal=IRON,
                helm=K(any=("conical",)), armour=K(any=("lamellar", "robe")), main=(40, 70, 140), trim=GOLD),
    "indian": K(skin=(3, 5), hair=(0,), beard=0.7, beardstyle=("moustache", "full", "moustache_long"), metal=GOLD, helm=K(any=("turban", "turban", "conical")),
                armour=K(any=("scale", "robe", "bare")), main=(220, 140, 40), trim=GOLD),
    "seasian": K(skin=(3, 4), hair=(0,), beard=0.2, metal=GOLD, helm=K(any=("crown", "headband", None, "jingasa")), armour=K(any=("bare", "tunic", "scale")),
                 main=(60, 130, 90), trim=GOLD),
    "african": K(skin=(5, 7), hair=(0,), beard=0.3, hairstyle=("crop", "short", "bald"), metal=GOLD, helm=K(any=("headband", None, "turban")),
                 armour=K(any=("bare", "robe", "leather")), main=(200, 120, 40), trim=GOLD, paint=0.3, paint_col=(230, 220, 200)),
    "zulu": K(skin=(6, 7), hair=(0,), beard=0.2, hairstyle=("crop", "bald"), metal=IRON, helm=K(any=("headband", "feathers", None)),
              armour=K(any=("bare",)), main=(120, 80, 50), trim=(230, 220, 200), shield_shape="oval", collar="fur", fur=(200, 180, 150)),
    "meso": K(skin=(3, 5), hair=(0,), beard=0.05, hairstyle=("long", "short"), metal=GOLD, helm=K(any=("feathers", "jaguar", "eagle", "headband")),
              armour=K(any=("tunic", "bare")), main=(230, 220, 200), trim=(40, 150, 140), paint=0.5, paint_col=(160, 30, 30)),
    "native": K(skin=(3, 4), hair=(0,), beard=0.0, hairstyle=("braids", "long"), metal=IRON, helm=K(any=("feathers", "headband", None)),
                armour=K(any=("leather", "bare")), main=(170, 120, 70), trim=(200, 60, 40), paint=0.7, paint_col=(200, 40, 40)),
    "medieval": K(skin=(0, 2), hair=(1, 2, 3, 4, 6), beard=0.5, beardstyle=("full", "short", "moustache"), metal=STEEL,
                  helm=K(any=("nasal", "brodie", "bucket"), elite=("bucket", "greathelm"), ranged=(None, "hood", "nasal", "brodie"), brawler=(None, "hood")),
                  armour=K(any=("mail", "plate"), elite=("plate",), brawler=("tunic", "leather"), ranged=("tunic", "leather", "mail")),
                  main=(40, 60, 140), trim=GOLD, cape=0.4),
    "islamic": K(skin=(2, 4), hair=(0, 1), beard=0.9, beardstyle=("full", "short"), metal=STEEL, helm=K(any=("turban", "conical")),
                 armour=K(any=("mail", "scale", "robe")), main=(40, 120, 70), trim=GOLD),
    "renaissance": K(skin=(0, 2), hair=(1, 2, 3), beard=0.7, beardstyle=("goatee", "moustache", "full"), metal=STEEL, helm=K(any=("morion", "morion", "beret")),
                     armour=K(any=("plate", "tunic")), main=(150, 30, 40), trim=GOLD),
    "pirate": K(skin=(0, 4), hair=(0, 1, 2, 6), beard=0.8, beardstyle=("full", "long", "braided", "goatee"), hairstyle=("long", "wild"), metal=STEEL,
                helm=K(any=("tricorn", "bandana", "bandana")), armour=K(any=("tunic", "leather", "uniform")), main=(140, 30, 30), trim=GOLD, earring=0.5,
                eyepatch=0.2),
    "lineinfantry": K(skin=(0, 2), hair=(1, 2, 3, 7), beard=0.3, beardstyle=("moustache", "short"), metal=STEEL, helm=K(any=("tricorn", "shako", "bicorne")),
                      armour=K(any=("uniform",)), main=(40, 60, 140), trim=(230, 220, 200)),
    "ww1": K(skin=(0, 2), hair=(1, 2, 3), beard=0.4, beardstyle=("moustache", "short"), metal=(100, 104, 90), helm=K(any=("brodie",)),
             armour=K(any=("uniform",)), main=(120, 110, 70), trim=(90, 80, 50), dirt=0.25),
    "ww2": K(skin=(0, 2), hair=(1, 2, 3), beard=0.15, beardstyle=("stubble",), metal=(90, 100, 80), helm=K(any=("combat",), support=("cap", "combat")),
             armour=K(any=("uniform",)), main=(110, 110, 70), trim=(80, 80, 50), dirt=0.2),
    "cold": K(skin=(1, 4), hair=(0, 1, 2), beard=0.3, beardstyle=("stubble", "full", "moustache"), metal=(90, 100, 80), helm=K(any=("combat", "cap", "beret")),
              armour=K(any=("uniform", "modern")), main=(90, 100, 60), trim=(60, 70, 40), dirt=0.15),
    "future": K(skin=(0, 6), hair=(0, 1, 7), beard=0.1, metal=(200, 210, 230), helm=K(any=("visor", "power", "space")), armour=K(any=("power",)),
                main=(70, 80, 110), trim=(90, 220, 255), glow_eyes=0.0),
    "myth": K(skin=(1, 3), hair=(0, 1, 5, 7), beard=0.6, beardstyle=("full", "long"), metal=GOLD, helm=K(any=("laurel", "corinthian", "halo")),
              armour=K(any=("plate", "robe")), main=(230, 225, 210), trim=GOLD, cape=0.6, glow_eyes=0.3),
    "fantasy": K(skin=(0, 4), hair=(0, 1, 2, 5, 7), beard=0.5, beardstyle=("full", "long", "goatee"), metal=STEEL, helm=K(any=("hood",)),
                 armour=K(any=("robe",)), main=(70, 50, 140), trim=GOLD),
}

FCULT = {
    "macedon": "greek", "sparta": "greek", "seleucid": "greek", "epirus": "greek", "troy": "greek", "achaea": "greek", "olympian": "myth",
    "rome": "roman", "byzantium": "roman", "carthage": "mesopotamia", "egypt": "egypt", "duat": "egypt", "kush": "kush",
    "persia": "persian", "assyria": "mesopotamia", "babylon": "mesopotamia", "sumer": "mesopotamia", "hittite": "mesopotamia",
    "gaul": "celtic", "scotland": "celtic", "viking": "norse", "asgard": "norse", "huns": "steppe", "mongol": "steppe", "timurid": "steppe",
    "tibet": "steppe", "qin": "chinese", "han": "chinese", "tang": "chinese", "ming": "chinese", "shuhan": "chinese", "caowei": "chinese",
    "monkey": "chinese", "oda": "japanese", "takeda": "japanese", "tokugawa": "japanese", "goguryeo": "korean", "joseon": "korean",
    "maurya": "indian", "chola": "indian", "maratha": "indian", "sikh": "indian", "gurkha": "indian", "mughal": "indian", "lanka": "indian",
    "khmer": "seasian", "burma": "seasian", "siam": "seasian", "daiviet": "seasian", "majapahit": "seasian", "mali": "african",
    "songhai": "african", "ethiopia": "african", "zulu": "zulu", "aztec": "meso", "inca": "meso", "comanche": "native", "mapuche": "native",
    "england": "medieval", "france": "medieval", "templar": "medieval", "hre": "medieval", "teutonic": "medieval", "blackarmy": "medieval",
    "wallachia": "medieval", "swiss": "renaissance", "hussite": "medieval", "poland": "renaissance", "camelot": "medieval",
    "ayyubid": "islamic", "mamluk": "islamic", "ottoman": "islamic", "tercios": "renaissance", "sweden": "lineinfantry",
    "prussia": "lineinfantry", "grandearmee": "lineinfantry", "britain": "lineinfantry", "russia": "lineinfantry",
    "atlantis": "myth", "underworld": "myth", "bronzeage": "bronze",
}
for _f in ("neanderthal", "mammoth", "sabretooth", "cretaceous", "jurassic", "raptors", "ceratopsian", "primordial", "iceage"):
    FCULT[_f] = "prehistoric"
for _f in ("cyberlegion", "autonomous", "martian", "solar", "nanite", "genetic", "interstellar", "hive", "chrono", "machine"):
    FCULT[_f] = "future"

# campaign stage -> (culture, faction id for colours or None, extra tweaks)
WCULT = {7: "chinese", 13: "greek", 22: "african", 23: "greek", 24: "egypt", 25: "chinese", 26: "persian", 27: "medieval", 29: "medieval",
         30: "medieval", 32: "medieval", 33: "medieval", 35: "norse", 36: "medieval", 37: "medieval", 40: "medieval", 42: "medieval",
         43: "steppe", 48: "renaissance", 50: "renaissance", 52: "renaissance", 56: "pirate", 57: "pirate", 59: "lineinfantry",
         60: "lineinfantry", 62: "lineinfantry", 63: "lineinfantry", 65: "lineinfantry", 67: "lineinfantry", 68: "lineinfantry"}
for _w in range(69, 72):
    WCULT[_w] = "ww1"
for _w in range(72, 80):
    WCULT[_w] = "ww2"
for _w in range(80, 91):
    WCULT[_w] = "cold"
# per-stage palettes / headgear tweaks for the modern armies
WTWEAK = {
    59: K(main=(40, 60, 130), helm="tricorn"), 60: K(main=(40, 60, 150), helm="bicorne"), 62: K(main=(40, 60, 150), helm="bicorne"),
    63: K(main=(30, 40, 90), helm="bicorne"), 64: K(main=(180, 30, 30), helm="shako"), 65: K(main=(180, 30, 30), helm="shako"),
    67: K(main=(50, 60, 110), helm="kepi"), 68: K(main=(50, 60, 110), helm="kepi"), 70: K(main=(100, 104, 100), helm="stahlhelm"),
    71: K(main=(100, 100, 80), helm="stahlhelm"), 72: K(main=(96, 100, 96), helm="stahlhelm"), 76: K(main=(120, 116, 70)),
    77: K(main=(120, 116, 70)), 78: K(main=(100, 104, 70)), 79: K(main=(100, 104, 70)), 80: K(main=(80, 96, 70), helm="cap"),
    84: K(main=(80, 90, 60), helm="beret"), 85: K(main=(80, 90, 60), helm="cap"), 86: K(main=(70, 90, 60), helm="pith"),
    87: K(main=(70, 90, 60), helm="pith"), 88: K(main=(70, 90, 60), helm="pith"), 89: K(main=(150, 130, 90), helm="beret"),
    90: K(main=(150, 130, 90), helm="beret"), 42: K(main=(50, 100, 50), helm="hood"), 56: K(main=(150, 40, 40)), 57: K(main=(40, 40, 50)),
    52: K(main=(150, 30, 40)), 48: K(main=(150, 30, 40)), 50: K(main=(120, 90, 40)), 69: K(main=(120, 110, 70)), 73: K(main=(120, 110, 70), helm="brodie"),
    74: K(main=(90, 100, 120), helm="brodie"), 75: K(main=(120, 110, 70), helm="brodie"),
}

AGE_MOOD = {1: 0, 2: 0, 3: 0, 4: 1, 5: 1, 6: 2, 7: 2, 8: 2, 9: 3}
CULT_AGE = {"prehistoric": 1, "bronze": 1, "greek": 2, "roman": 2, "egypt": 1, "kush": 1, "mesopotamia": 1, "persian": 2, "celtic": 2, "norse": 3,
            "steppe": 4, "chinese": 2, "japanese": 5, "korean": 5, "indian": 2, "seasian": 4, "african": 5, "zulu": 6, "meso": 5,
            "native": 6, "medieval": 4, "islamic": 4, "renaissance": 5, "pirate": 5, "lineinfantry": 6, "ww1": 7, "ww2": 7, "cold": 8,
            "future": 9, "myth": 3, "fantasy": 4}
FAGE = {"macedon": 2, "sparta": 1, "troy": 1, "achaea": 1, "seleucid": 2, "epirus": 2, "rome": 2, "carthage": 2, "byzantium": 3,
        "viking": 3, "huns": 3, "tang": 3, "goguryeo": 3, "qin": 2, "han": 2, "maurya": 2, "gaul": 2, "camelot": 3, "persia": 1,
        "ming": 5, "oda": 5, "takeda": 5, "tokugawa": 5, "joseon": 5, "mughal": 5, "ottoman": 5, "inca": 5, "aztec": 5, "mali": 4,
        "songhai": 5, "ethiopia": 6, "sikh": 6, "gurkha": 6, "maratha": 6, "comanche": 6, "mapuche": 5, "poland": 5, "tercios": 5,
        "sweden": 5, "swiss": 4, "khmer": 4, "burma": 5, "siam": 5, "daiviet": 4, "majapahit": 4, "chola": 4, "tibet": 3,
        "shuhan": 3, "caowei": 3, "timurid": 4, "mamluk": 4, "blackarmy": 4, "wallachia": 4, "teutonic": 4, "hussite": 4}

STYLE_CULT = {"cadets": ("ww2", 7), "militia": ("medieval", 4), "knights": ("medieval", 4), "samurai": ("japanese", 5), "vikings": ("norse", 3),
              "terracotta": ("chinese", 2), "legion": ("roman", 2), "marines": ("cold", 8), "spacemarines": ("future", 9),
              "pirates": ("pirate", 5), "arcane": ("fantasy", 4), "undead": ("fantasy", 4), "dragons": ("fantasy", 4),
              "constructs": ("fantasy", 6), "beasts": ("prehistoric", 1), "warband": ("fantasy", 4)}

FEMALE_WORDS = ("maiden", "valkyrie", "queen", "mulan", "cleopatra", "joan", "elizabeth", "oracle", "priestess", "enchanter", "mother",
                "witch", "sorceress")
FEMALE_NAMES = {"Mulan", "Cleopatra", "Joan of Arc", "Elizabeth I", "The Brood Queen", "The Hive Mother"}


def has(name, *words):
    n = name.lower()
    return any(w in n for w in words)


def beast_of(name, body):
    """Which beast (or None) a unit is, from its body type and name."""
    n = name.lower()
    bmap = {"bear": "bear", "hound": "wolf", "cat": "cat", "raptor": "raptor", "trex": "trex", "stego": "stego", "sauropod": "sauropod",
            "ankylo": "ankylo", "trike": "trike", "rhino": "rhino", "bug": "bug", "alien": "alien", "jackal": "jackal",
            "mammoth": "mammoth", "elephant": "elephant", "dragon": "dragon"}
    words = [("cerberus", "cerberus"), ("gene hound", "genehound"), ("sea creature", "seabeast"), ("jackal", "jackal"),
             ("wolf", "wolf"), ("hound", "wolf"), ("bear", "bear"), ("sabretooth tiger", "cat"), ("velocirapt", "raptor"),
             ("pack hunter", "raptor"), ("swift stalker", "raptor"), ("tyrannosaur", "trex"), ("stegosaur", "stego"),
             ("brachiosaur", "sauropod"), ("ankylosaur", "ankylo"), ("triceratop", "trike"), ("rhinoceros", "rhino"),
             ("arthropod", "bug"), ("chitin", "bug"), ("alien swarm", "alien"), ("brood warrior", "alien"), ("mammoths", "mammoth"),
             ("elephant", "elephant"), ("dragon whelp", "dragon"), ("fire drake", "dragon"), ("elder dragon", "dragon"),
             ("dragon's hoard", "dragon"), ("hawk", "hawk"), ("harrier", "hawk"), ("toad", "toad")]
    for w, b in words:
        if re.search(r"\b" + re.escape(w), n) and not re.search(r"\b" + re.escape(w) + r"er", n):
            if b == "elephant" and has(name, "cavalry", "corps") and False:
                return None
            return b
    if body in bmap:
        return bmap[body]
    return None


def machine_of(name, body, role):
    n = name.lower()
    r = (role or "").lower()
    if has(name, "drone"):
        return "relay" if has(name, "relay", "paradox", "assembler") else "drone"
    if has(name, "tank", "panzer", "t-34", "sherman") and not has(name, "anti-tank", "panzergren"):
        return "hovertank" if has(name, "hover") else "tank"
    if has(name, "halftrack", "scout car", "universal carrier", "supply truck", "bicycle"):
        return "truck" if not has(name, "halftrack", "carrier") else "halftrack"
    if has(name, "air defence truck", "air defence missile"):
        return "truck_missile"
    if has(name, "katyusha", "rocket artillery"):
        return "rocket"
    if has(name, "anti-aircraft gun"):
        return "aa"
    if has(name, "fighter squadron", "raf fighter"):
        return "aircraft"
    if has(name, "siege artillery", "grand battery", "mobile artillery", "union artillery", "light artillery", "cannon crew",
           "ship gunners") or body == "cannon" or (n == "artillery"):
        return "cannon"
    if has(name, "war wagon") or body == "wagon":
        return "wagon"
    if body == "siege" or has(name, "siege engineer"):
        return "siege"
    if body == "titan" or has(name, "titan robot"):
        return "titan"
    if body == "golem" or has(name, "golem", "shield husk"):
        return "golem"
    if has(name, "gear mint"):
        return "gearmint"
    if has(name, "ballista automaton"):
        return "ballista"
    if body == "mech":
        return "mech"
    if body == "tank":
        return "tank"
    if body == "drone":
        return "drone"
    if "armoured vehicle" in r:
        return "tank"
    return None


def weapon_of(name, look, age, role):
    n = name.lower()
    w = (look or {}).get("weapon")
    r = (role or "").lower()
    if has(name, "drum", "taiko", "skald", "shanty", "drummer"):
        return "drum"
    if has(name, "banner", "standard", "signifer", "herald"):
        return "banner"
    if has(name, "bow", "archer", "crossbow", "yumi"):
        return "bow"
    if has(name, "sling"):
        return "sling" if age <= 5 else "gun"
    if age >= 6 and has(name, "rifle", "musket", "grenadier", "fusilier", "infantry", "sniper", "marksm", "sharpshoot", "gunner",
                        "pistol", "redcoat", "voltigeur", "militia", "guard", "regulars", "landing", "machine", "bren", "section",
                        "squad", "troops", "marine", "soldier", "fighter", "scout", "patrol", "forces", "regiment", "commando",
                        "engineer", "sapper", "runner", "team", "crew", "defender", "home guard", "panzergrenadier"):
        return "gun"
    if has(name, "arquebus", "musket", "janissar", "matchlock", "gunpowder", "rifle", "pistol", "gunner", "haiduk"):
        return "gun"
    if has(name, "halberd", "bill"):
        return "halberd"
    if has(name, "trident", "triton"):
        return "trident"
    if has(name, "spear", "pike", "phalan", "hoplite", "lance", "sarissa", "skutatoi", "immortal", "impi", "myrmidon", "javelin",
           "pilum", "peltast", "naginata", "ashigaru"):
        return "spear"
    if has(name, "axe", "berserk"):
        return "axe"
    if has(name, "mace", "flail", "club"):
        return "club"
    if has(name, "shaman", "priest", "oracle", "sorcer", "mage", "chaplain", "chanter", "monk", "necromancer", "enchanter",
           "alchemist", "kiln", "druid", "bishop", "wizard", "hexer"):
        return "staff"
    if has(name, "medic", "healer", "surgeon", "chirurgeon", "radio", "radar", "signal", "telegraph", "observer", "communication",
           "organiser", "commissar", "officer", "treasurer", "merchant", "potter", "quartermaster", "collector", "tinker"):
        return "none"
    if has(name, "brawler", "bruiser", "wrestler", "sumo", "monk", "young regiment", "ghoul"):
        return "fist"
    if has(name, "sword", "cutlass", "champion", "samurai", "gladiator", "knight", "legionar", "centurion", "guard", "men-at-arms",
           "footm", "kukri", "corsair", "buckler", "warrior", "spellblade", "skeleton"):
        return "sword"
    if w in ("gun",):
        return "gun"
    if w:
        return {"fist": "fist", "club": "club"}.get(w, w)
    if "spear" in r:
        return "spear"
    if "ranged" in r or "skirmisher" in r:
        return "bow" if age <= 5 else "gun"
    if "signal" in r:
        return "drum" if age <= 6 else "none"
    if "healing" in r or "command" in r:
        return "none"
    if "firearms" in r or "machine-gun" in r or "anti-tank" in r or "mechanised" in r or "shock" in r:
        return "gun"
    if "melee" in r or "elite" in r or "shield" in r:
        return "sword" if age <= 5 else "gun"
    return "spear" if age <= 5 else "gun"


def role_of(cat, role, name):
    r = (role or "").lower()
    if cat == "brawler" or "melee" in r:
        return "brawler"
    if cat == "reach" or "spear" in r or "shield" in r:
        return "reach"
    if cat == "ranged" or "ranged" in r or "skirmisher" in r or "firearms" in r:
        return "ranged"
    if cat in ("support", "economy") or "support" in r:
        return "support"
    if cat == "elite" or "elite" in r or "cavalry" in r or "shock" in r:
        return "elite"
    return "reach"


def make_spec(key, name, ctx):
    """Everything the renderer needs for one portrait, decided from the unit's data (deterministic per key)."""
    rng = Rng(hx(key))
    cult = ctx.get("cult", "medieval")
    C0 = CULT[cult]
    age = ctx.get("age", CULT_AGE.get(cult, 4))
    body = ctx.get("body", "soldier")
    look = ctx.get("look") or {}
    role = role_of(ctx.get("cat"), ctx.get("role"), name)
    colors = ctx.get("colors")
    pal_main = np.array(colors[0] if colors else C0["main"], float)
    pal_dark = np.array(colors[1] if colors else np.array(C0["main"]) * 0.4, float)
    pal_hi = np.array(colors[2] if colors else C0["trim"], float)
    sp = {"key": key, "name": name, "age": age, "era_i": age, "cult": cult, "seed": hx(key)}
    # backdrop / lights
    mood = AGE_MOOD.get(age, 1)
    sp["mood"] = mood
    sp["rim1"] = tuple(np.clip(pal_hi * 0.6 + pal_main * 0.6, 0, 255))
    sp["glow_col"] = tuple(np.clip(pal_main * 0.5 + np.array([255, 220, 170]) * 0.5, 0, 255)) if mood == 0 else tuple(np.clip(pal_main * 0.8 + 50, 0, 255))
    sp["dark_col"] = tuple(np.clip(pal_dark * 0.6, 0, 255))
    sp["rim2"] = {0: (255, 190, 110), 1: (255, 120, 50), 2: (255, 70, 200), 3: (120, 200, 255)}[mood]
    if mood == 1:
        sp["glow_col"] = tuple(np.clip(np.array([230, 90, 40]) * 0.6 + pal_main * 0.4, 0, 255))
    if mood == 3:
        sp["glow_col"] = tuple(np.clip(np.array([90, 110, 255]) * 0.6 + pal_main * 0.4, 0, 255))
        sp["rim2"] = (170, 120, 255)
    # what is it
    bst = beast_of(name, body)
    mac = machine_of(name, body, ctx.get("role"))
    if ctx.get("force_beast"):
        bst = ctx["force_beast"]
    if ctx.get("force_machine"):
        mac = ctx["force_machine"]
    if mac and not bst:
        sp["kind"] = "machine"
        sp["machine"] = mac
        if mac == "truck_missile":
            sp["machine"], sp["cargo"] = "truck", "missile"
        base = np.array({7: (96, 100, 80), 8: (110, 110, 80)}.get(age, pal_main))
        if age >= 9:
            base = np.clip(pal_main * 0.7 + 60, 0, 255)
        if mac == "golem":
            base = np.array((140, 130, 118)) if "clay" not in name.lower() and "husk" not in name.lower() else np.array((170, 110, 70))
        sp["main"] = tuple(base)
        sp["glow"] = tuple(np.clip(pal_hi * 0.5 + np.array([90, 200, 255]) * 0.5, 0, 255)) if age >= 9 else (255, 200, 120)
        sp["mtex"] = "camo" if age in (7, 8) and mac in ("tank", "truck", "halftrack", "rocket", "aa") and rng.chance(0.4) else "panel"
        sp["biplane"] = age <= 7
        sp["metal"] = BRONZE if age <= 5 else STEEL
        return sp
    if bst:
        sp["kind"] = "beast"
        sp["beast"] = bst
        over = {}
        if bst in ("wolf", "bear", "cat") and cult == "prehistoric" and "ice" in key:
            over["col"] = (220, 220, 225)
        if "cave bear" in name.lower():
            over["col"] = (92, 64, 44)
        if bst == "dragon":
            over["col"] = tuple(np.clip(pal_main * 0.8 + 20, 0, 255)) if colors else rng.pick([(150, 40, 36), (40, 110, 60), (60, 60, 140), (40, 40, 46)])
        if bst == "bug" and "primordial" in key:
            over["col"] = (70, 90, 60)
        if bst == "wolf" and "atlantis" in key:
            sp["beast"] = "seabeast"
        sp["beast_over"] = over
        sp["glow"] = tuple(np.clip(pal_hi, 0, 255))
        sp["snarl"] = rng.f(0.15, 0.45)
        sp["bsize"] = 1.1 if bst in ("mammoth", "elephant", "trex", "dragon") else 1.0
        sp["metal"] = STEEL
        if has(name, "armoured", "war elephant") or ("elephant" in name.lower() and age >= 2):
            sp["armour_beast"] = True
            sp["metal"] = GOLD if rng.chance(0.5) else STEEL
        sp["crest_col"] = tuple(pal_hi)
        return sp
    # ---------------------------------------------------------------- a person
    sp["kind"] = "human"
    female = has(name, *FEMALE_WORDS) or name in FEMALE_NAMES or ctx.get("female", False)
    if not female and cult in ("fantasy", "future", "myth") and role == "support" and rng.chance(0.4):
        female = True
    sp["female"] = female
    lo, hi = C0["skin"]
    si = rng.i(lo, hi)
    sk = np.array(SKINS[min(si, len(SKINS) - 1)], float) * rng.f(0.95, 1.05)
    sp["skin"] = tuple(np.clip(sk, 0, 255))
    sp["hair"] = HAIRS[rng.pick(C0["hair"])]
    elder = role == "support" and rng.chance(0.35) or ctx.get("old")
    sp["age_look"] = 0.8 if elder else rng.f(0.2, 0.5)
    sp["age"] = sp["age_look"]
    if elder and rng.chance(0.6):
        sp["hair"] = HAIRS[7] if rng.chance(0.6) else HAIRS[8]
    sp["hairstyle"] = rng.pick(C0.get("hairstyle", ("short", "short", "crop", "curly", "long")))
    if female:
        sp["hairstyle"] = rng.pick(("long", "braids", "ponytail", "bun", "long"))
    if si >= 5 and sp["hairstyle"] in ("long", "wild") and cult not in ("meso", "native", "prehistoric"):
        sp["hairstyle"] = rng.pick(("crop", "afro", "short", "bald", "braids"))
    sp["curly"] = rng.chance(0.25)
    sp["beard"] = "none"
    if not female and rng.chance(C0.get("beard", 0.4)):
        sp["beard"] = rng.pick(C0.get("beardstyle", ("full", "short", "goatee", "moustache")))
    sp["stubble"] = 0.0 if female else rng.f(0.1, 0.6) if sp["beard"] in ("none", "stubble", "moustache", "moustache_long") else 0.0
    sp["jaw"] = rng.f(0.95, 1.12)
    sp["nose"] = rng.f(0.85, 1.2)
    sp["browk"] = rng.f(0.8, 1.2)
    sp["iris"] = rng.pick([(60, 40, 28), (40, 30, 24), (70, 100, 130), (80, 110, 70), (90, 70, 40)]) if si <= 2 else (44, 30, 22)
    sp["yaw"] = rng.f(26, 40)
    sp["pitch"] = rng.f(10, 20)
    sp["roll"] = rng.f(-7, 2)
    sp["hx"] = rng.f(-0.14, -0.02)
    sp["bw"] = rng.f(0.86, 0.98) * (0.9 if female else 1.0)
    if role == "brawler":
        sp["bw"] *= 1.06
    sp["metal"] = tuple(np.array(C0["metal"], float))
    sp["main"] = tuple(np.clip(pal_main if colors else np.array(C0["main"]), 0, 255))
    sp["trim"] = tuple(np.clip(pal_hi if colors else np.array(C0["trim"]), 0, 255))
    hk = C0["helm"]
    sp["helm"] = rng.pick(hk.get(role, hk.get("any")))
    ak = C0["armour"]
    sp["armour"] = rng.pick(ak.get(role, ak.get("any")))
    w = weapon_of(name, look, age, ctx.get("role"))
    sp["weapon"] = w
    # recruits' explicit look
    lh = look.get("helm")
    if lh:
        sp["helm"] = {"cap": "cap" if age >= 6 else "headband", "full": {"legion": "galea", "samurai": "kabuto", "terracotta": "topknot"}.get(ctx.get("style"), "nasal"),
                      "bucket": "bucket", "horn": "horn", "fur": "fur", "hood": "hood", "skull": None, "topknot": None, "bandana": "bandana",
                      "tricorn": "tricorn", "combat": "combat", "crown": "crown", "halo": "halo"}.get(lh, None)
        if lh == "topknot":
            sp["hairstyle"] = "topknot"
        if lh == "skull":
            sp["undead"] = True
    if look.get("shield") or (role == "reach" and age <= 5 and rng.chance(0.5)) or has(name, "shield", "hoplite", "skutatoi", "legionar"):
        if w not in ("bow", "drum", "banner", "gun") and age <= 5:
            sp["shield"] = True
    sp["shield_shape"] = C0.get("shield_shape", {"roman": "scutum", "medieval": "kite"}.get(cult, "round"))
    if cult == "medieval" and rng.chance(0.4):
        sp["shield_shape"] = "round" if age <= 3 else "kite"
    sp["shield_pat"] = rng.i(0, 2)
    if look.get("mount") or body in ("mounted", "chariot") or has(name, "cavalry", "rider", "dragoon", "hussar", "cossack", "lancer",
                                                                   "cataphract", "kheshig", "bucellarii", "retainer", "mounted",
                                                                   "chariot", "companion", "horse guard", "demi-lance", "horse archer",
                                                                   "light horse", "royal companion", "cuirassier", "knights"):
        if not has(name, "pilot", "squadron") and not (body == "soldier" and has(name, "knights") and "mount" not in look and age > 3 and role != "elite"):
            sp["mount"] = True
            sp["mount_kind"] = "horse"
            sp["horse_col"] = rng.pick([(110, 70, 40), (60, 40, 28), (150, 110, 70), (200, 196, 190), (40, 34, 30), (140, 100, 60)])
            sp["mane_col"] = tuple(np.array(sp["horse_col"]) * 0.45)
            sp["barding"] = role == "elite" and age >= 3 and rng.chance(0.6)
            sp["hx"] = rng.f(-0.3, -0.2)
    if has(name, "boar rider"):
        sp["mount"] = False
    if role == "elite" or ctx.get("boss") or ctx.get("cmd"):
        sp["pauldron"] = "std" if sp["armour"] in ("plate", "mail", "scale", "lamellar", "power") else None
        sp["cape"] = rng.chance(0.7) or ctx.get("cmd")
        sp["medal"] = rng.chance(0.5)
        sp["strap"] = rng.chance(0.5)
    else:
        sp["cape"] = rng.chance(C0.get("cape", 0.15))
        sp["strap"] = rng.chance(0.35)
    sp["cape_col"] = tuple(np.clip(pal_main * 0.8, 0, 255))
    if C0.get("collar") and rng.chance(0.6):
        sp["collar"] = C0["collar"]
        sp["fur"] = C0.get("fur", rng.pick([(190, 180, 170), (120, 90, 60), (80, 64, 50)]))
    if rng.chance(C0.get("paint", 0.0)):
        sp["paint"] = rng.pick(("band", "stripes", "half", "dots"))
        sp["paint_col"] = C0.get("paint_col", (30, 30, 40))
    if age >= 7 and rng.chance(0.3):
        sp["paint"], sp["paint_col"] = "eyeblack", (20, 20, 20)
    sp["scar"] = rng.pick([0, 0, 0, 1, -1]) if not female else 0
    sp["dirt"] = C0.get("dirt", 0.0)
    ex = []
    if rng.chance(C0.get("earring", 0.0)) or (female and rng.chance(0.5)):
        ex.append("earring")
    if rng.chance(C0.get("eyepatch", 0.0)):
        ex.append("eyepatch")
    sp["extras"] = ex
    sp["glow"] = tuple(np.clip(pal_hi * 0.6 + np.array([120, 220, 255]) * 0.4, 0, 255))
    if rng.chance(C0.get("glow_eyes", 0.0)):
        sp["glow_eyes"] = True
    if C0.get("collar_gold"):
        sp["collar"] = "gold"
    sp["crest_col"] = tuple(np.clip(pal_hi if rng.chance(0.5) else pal_main, 0, 255))
    sp["hat_col"] = tuple(np.clip(pal_main * rng.f(0.7, 1.0), 0, 255))
    # name-driven specifics
    n = name.lower()
    if has(name, "medic", "healer", "surgeon") and age >= 6:
        sp["helm"] = "combat" if age >= 7 else "cap"
        sp["armband"] = True
    if has(name, "pilot", "flying corps", "red baron"):
        sp["helm"], sp["weapon"], sp["collar"], sp["fur"] = "pilot", "none", "fur", (200, 180, 150)
    if has(name, "radio", "radar", "signal", "telegraph", "communication") and age >= 7:
        sp["helm"] = "cap"
        sp["weapon"] = "none"
        sp["extras"] = ex + ["headset"]
    if has(name, "beret", "commando", "guerrilla", "rebel", "revolutionary") and age >= 8:
        sp["helm"] = rng.pick(("beret", "cap"))
        sp["beard"] = rng.pick(("full", "short", "none"))
    if has(name, "highland") and age >= 6:
        sp["helm"], sp["hat_col"] = "beret", (30, 40, 80)
    if has(name, "grenadier") and age >= 6:
        sp["helm"] = "shako"
    if has(name, "cossack"):
        sp["helm"], sp["beard"] = "ushanka", "moustache_long"
    if has(name, "hussar"):
        sp["helm"] = "nasal"
    if has(name, "imperial guard") and age == 6:
        sp["helm"], sp["hat_col"] = "shako", (30, 28, 32)
    if has(name, "janissar"):
        sp["helm"], sp["hat_col"] = "turban", (236, 230, 216)
    if has(name, "samurai", "kheshig") and age >= 4:
        sp["menpo"] = rng.chance(0.4)
    if has(name, "templar", "crusader"):
        sp["main"], sp["trim"] = (230, 226, 214), (190, 30, 30)
    if has(name, "skeleton", "bone", "ghoul", "wight", "undead", "mumm", "grave"):
        sp["undead"] = True
        sp["glow_eyes"] = True
        sp["glow"] = (120, 255, 160) if "mumm" not in n else (255, 200, 90)
        sp["hairstyle"] = "bald" if "skeleton" in n or "bone" in n else sp["hairstyle"]
        sp["beard"] = "none"
    if has(name, "necromancer", "hexer", "sorcer", "mage", "enchanter", "alchemist", "spellblade", "wizard", "chanter"):
        sp["helm"] = "hood" if rng.chance(0.7) else None
        sp["armour"] = "robe"
        sp["glow"] = tuple(np.clip(pal_hi * 0.5 + np.array([140, 120, 255]) * 0.5, 0, 255))
    if has(name, "monk") and cult == "fantasy":
        sp["hairstyle"], sp["helm"], sp["armour"] = "bald", None, "robe"
    if has(name, "shaman", "oracle", "priest", "chaplain", "bishop") and age <= 6:
        sp["armour"] = "robe" if cult not in ("prehistoric",) else "furs"
        if has(name, "chaplain", "bishop") and cult == "medieval":
            sp["helm"] = "mitre" if "bishop" in n else None
        sp["hat_col"] = tuple(np.clip(pal_main, 0, 255))
    if has(name, "sumo"):
        sp["armour"], sp["helm"], sp["hairstyle"], sp["bw"] = "bare", None, "topknot", 1.08
    if has(name, "gladiator"):
        sp["armour"], sp["helm"] = "bare", "galea"
    if has(name, "terracotta", "clay", "kiln", "potter"):
        sp["skin"] = (176, 110, 76)
        sp["hair"] = (120, 74, 50)
        sp["armour"] = "clay"
        sp["main"] = (160, 100, 70)
    if has(name, "giant", "cyclop"):
        sp["bw"] = 1.1
        sp["cyclops"] = "cyclop" in n
        sp["skin"] = rng.pick([(120, 160, 190), (150, 140, 120), (110, 150, 110)]) if "asgard" in key or "lanka" in key else sp["skin"]
        sp["armour"] = "furs" if "asgard" in key else "bare"
        sp["helm"] = None
        sp["beard"] = "full"
    if "rakshasa" in n:
        sp["skin"], sp["tusks"] = (90, 120, 160), True
    if has(name, "triton", "atlantean"):
        sp["skin"] = (110, 170, 170)
    if has(name, "valkyrie"):
        sp["female"], sp["helm"], sp["wings"] = True, "horn", True
    if has(name, "einherjar"):
        sp["glow_eyes"], sp["glow"] = True, (150, 220, 255)
    if has(name, "monkey"):
        sp["monkey"] = True
        sp["helm"] = "headband"
        sp["hat_col"] = GOLD
    if has(name, "drake rider", "dragon priest"):
        sp["helm"] = "horn"
    if has(name, "beast", "beastmen") and cult in ("greek", "myth", "medieval", "norse", "fantasy", "egypt"):
        sp["helm"] = "bearpelt" if rng.chance(0.5) else "wolfpelt"
        sp["armour"] = "furs"
    if has(name, "squire", "page"):
        sp["helm"], sp["armour"] = None, "tunic"
        sp["age_look"] = 0.1
    if has(name, "outlaw", "merry men", "staff fighter", "forest trapper", "sherwood"):
        sp["helm"], sp["armour"], sp["main"] = "hood", "leather", (60, 100, 50)
    if has(name, "staff fighter"):
        sp["weapon"] = "staff"
    if has(name, "conquistador", "sword-and-buckler", "spanish pike"):
        sp["helm"] = "morion"
    if has(name, "tlaxcalan"):
        sp.update(skin=SKINS[4], helm="feathers", armour="tunic", main=(230, 220, 200))
    if has(name, "eagle warrior"):
        sp["helm"] = "eagle"
    if has(name, "jaguar"):
        sp["helm"] = "jaguar"
    if has(name, "immortal"):
        sp["helm"], sp["hat_col"] = "turban", (240, 236, 224)
    if has(name, "officer", "commissar", "major", "general", "command") and age >= 6:
        sp["helm"] = "kepi" if age == 6 else "cap"
        sp["medal"] = True
    if has(name, "pirate", "buccaneer", "privateer", "corsair", "deckhand", "boatswain", "pistoleer"):
        sp["helm"] = rng.pick(("bandana", "tricorn", None))
    if cult in ("future",) and age >= 9:
        sp["helm"] = rng.pick(("visor", "power", "space"))
        if has(name, "augment", "cyber", "engineered", "super-soldier", "genetic"):
            sp["helm"] = rng.pick((None, "visor"))
            sp["glow_eyes"] = True
            sp["extras"] = ex + ["implant"]
        if has(name, "sun priest"):
            sp["helm"], sp["armour"] = "halo", "robe"
        if has(name, "plasma knight", "temporal"):
            sp["helm"] = "power"
        sp["weapon"] = "plasma" if sp["weapon"] in ("gun", "spear", "bow", "sling") else sp["weapon"]
        sp["main"] = tuple(np.clip(pal_main * 0.6 + 60, 0, 255))
        if body == "robot" and not has(name, "augment", "engineered", "super-soldier", "genetic", "plasma knight", "temporal"):
            sp["robot"] = True
            sp["helm"] = "robot"
            sp["armour"] = "robot"
    if ctx.get("style") == "spacemarines":
        sp["helm"], sp["armour"], sp["pauldron"], sp["bw"] = "power", "power", "big", 1.0
    if ctx.get("style") == "constructs" and body == "robot":
        sp["robot"], sp["helm"], sp["armour"], sp["main"] = True, "robot", "robot", (170, 130, 70)
    if body == "robot" and not sp.get("robot") and cult == "future" and sp.get("helm") is None:
        sp["helm"] = "visor"
    if sp.get("helm") in ("bucket", "greathelm") and rng.chance(0.5):
        sp["crest"] = True
    if sp["armour"] in ("bare",) and cult in ("medieval", "lineinfantry", "ww1", "ww2", "cold", "future"):
        sp["armour"] = "tunic"
    if age >= 6 and sp["weapon"] in ("sword", "spear") and cult in ("lineinfantry", "ww1", "ww2", "cold"):
        sp["weapon"] = "gun"
    if age >= 6 and sp["weapon"] == "bow":
        sp["weapon"] = "gun"
    # commanders / bosses: the gen_leaders spec gives their colours and headgear
    L = ctx.get("leader")
    if L:
        apply_leader(sp, L, rng)
    if ctx.get("boss") or ctx.get("cmd"):
        sp["cape"] = True
        sp["collar"] = sp.get("collar") or ("fur" if rng.chance(0.5) else None)
        sp["fur"] = sp.get("fur") or (200, 194, 186)
        sp["medal"] = True
        sp["strap"] = True
        sp["pitch"] = 18
    for k2, v in (ctx.get("tweak") or {}).items():
        if k2 == "helm" and sp.get("helm") in ("cap", "beret", "pilot", "combat", "hood") and v not in ("hood",):
            if sp["helm"] in ("pilot", "beret"):
                continue
        sp[k2] = v
    if sp.get("helm") == "hood" and cult in ("ww1", "ww2", "cold", "lineinfantry"):
        sp["helm"] = "cap"
    return sp


LEADER_HEAD = {"chada": "crown", "corinthian": "corinthian", "none": None, "attic": "attic", "turbanhelm": "turban", "chinesehelm": "conical",
               "turban": "turban", "bigturban": "turban", "dastar": "turban", "laurel": "laurel", "vikinghelm": "horn", "crown": "crown",
               "bigcrown": "crown", "coppercrown": "crown", "antlercrown": "crown", "circlet": "crown", "bascinetcrown": "crown",
               "greathelm": "greathelm", "kabuto": "kabuto", "kalpak": "ushanka", "boneheaddress": "wolfpelt", "hood": "hood",
               "khepresh": "khepresh", "nemes": "nemes", "tiara": "crown", "mianguan": "crown", "assyrian": "conical", "akkad": "crown",
               "hittite": "conical", "babylon": "crown", "wolfpelt": "wolfpelt", "lionmane": "lionpelt", "goathorns": "horn", "winged": "horn",
               "furhat": "ushanka", "coif": "nasal", "nanban": "morion", "guan": "crown", "futou": "cap", "korean": "crown", "goguryeo": "crown",
               "viet": "conical", "javanese": "crown", "tibet": "fur", "quetzal": "feathers", "mascapaicha": "headband", "morion": "morion",
               "plumedhat": "tricorn", "tricorne": "tricorn", "bicorne": "bicorne", "bicorne_tall": "bicorne", "zulu": "headband",
               "kushcap": "cap", "topi": "pith", "warbonnet": "feathers", "headband": "headband", "beret": "beret", "odin": "horn",
               "arthur": "crown", "wukong": "headband", "poseidon": "crown", "hades": "crown", "powerhelm": "power", "mutant": None, "cap": "cap"}
LEADER_ARM = {"lamellar": "lamellar", "bare": "bare", "cuirass": "plate", "regal": "robe", "robe": "robe", "mail": "mail", "plate": "plate",
              "fur": "furs", "coat": "uniform", "power": "power", "hanfu": "robe", "tunic": "tunic", "gothic": "plate", "longcoat": "uniform",
              "buffcoat": "leather", "toga": "robe"}
LEADER_WPN = {"spear": "spear", "longsword": "sword", "bow": "bow", "sword": "sword", "sabre": "sword", "jian": "sword", "scimitar": "sword",
              "mace": "club", "plasma": "plasma", "scepter": "scepter", "lance": "spear", "greataxe": "axe", "armcannon": "plasma", "xiphos": "sword",
              "gladius": "sword", "axe": "axe", "matchlock": "gun", "fan": "none", "katana": "sword", "macuahuitl": "club", "starmace": "club",
              "naginata": "spear", "cane": "none", "telescope": "none", "iklwa": "spear", "club": "club", "iceaxe": "axe", "khopesh": "sword",
              "kukri": "sword", "kris": "sword", "rifle": "gun", "stake": "spear", "halberd": "halberd", "bolt": "staff", "gungnir": "spear",
              "wasstaff": "staff", "excalibur": "sword", "goldstaff": "staff", "trident": "trident", "bident": "trident", "orbstaff": "staff",
              "hourglass": "staff"}


def _lc(c):
    import gen_leaders as GL
    if c is None:
        return None
    return tuple(GL.C(c))


def apply_leader(sp, L, rng):
    import gen_leaders as GL
    h = L.get("head")
    sp["helm"] = LEADER_HEAD.get(h, sp.get("helm")) if h is not None else sp.get("helm")
    if h in ("none", "mutant"):
        sp["helm"] = None
    if L.get("armor"):
        sp["armour"] = LEADER_ARM.get(L["armor"], sp["armour"])
    if L.get("weapon"):
        sp["weapon"] = LEADER_WPN.get(L["weapon"], sp["weapon"])
    for a, b in (("main", "main"), ("trim", "trim"), ("cape_col", "cape_col"), ("hair", "hair"), ("helm_col", "helm_col"), ("crest", "crest_col"),
                 ("metal", "metal")):
        if L.get(a) is not None:
            try:
                sp[b] = _lc(L[a])
            except Exception:
                pass
    if "skin" in L:
        try:
            sp["skin"] = GL.SKIN[min(int(L["skin"]), len(GL.SKIN) - 1)]
        except (TypeError, ValueError):
            sp["skin"] = _lc(L["skin"])
    bd = L.get("beard")
    if bd:
        sp["beard"] = {"full": "full", "curled": "braided", "fu": "moustache_long", "goatee": "goatee", "moustache": "moustache",
                       "long": "long", "stubble": "none"}.get(bd, "full")
        if bd == "stubble":
            sp["stubble"] = 0.6
    else:
        sp["beard"] = "none" if not sp.get("female") else "none"
    hs = L.get("hairstyle")
    if hs:
        sp["hairstyle"] = {"long": "long", "bald": "bald", "topknot": "topknot", "braids": "braids", "mohawk": "mohawk", "bun": "bun"}.get(hs, "short")
    b = L.get("body", "foot")
    if b in ("horse", "barded", "camel", "sleipnir", "chariot"):
        sp["mount"] = True
        sp["mount_kind"] = "horse"
        sp["horse_col"] = _lc(L.get("horse", "brown")) or (110, 70, 40)
        sp["mane_col"] = _lc(L.get("mane", "black")) or (40, 30, 24)
        sp["barding"] = b == "barded"
        sp["hx"] = -0.24
    elif b in ("elephant", "mammoth"):
        sp["mount"] = True
        sp["mount_kind"] = "elephant"
        sp["hx"] = -0.26
    ex = L.get("extras") or []
    if "eyepatch" in ex:
        sp["extras"] = sp.get("extras", []) + ["eyepatch"]
    if "warpaint" in ex:
        sp["paint"], sp["paint_col"] = "band", _lc(L.get("paint", "red")) or (180, 30, 30)
    if L.get("cape"):
        sp["cape"] = True
    if sp["helm"] in ("corinthian", "galea", "attic") and L.get("crest"):
        sp["crest_col"] = _lc(L["crest"])
    if L.get("aura") and L["aura"] != "none":
        sp["glow"] = GL.AURA_COL[L["aura"]][0]
        sp["aura"] = L["aura"]


# =====================================================================================================================
#  jobs: every card group in the data
# =====================================================================================================================
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}
MONSTER_LOOK = {
    "blade_goblin": K(cult="fantasy", over=K(skin=(120, 160, 80), helm=None, hairstyle="mohawk", weapon="sword", armour="leather", tusks=False,
                                              glow_eyes=False, bw=0.85, extras=["earring"])),
    "bone_archer": K(cult="fantasy", over=K(undead=True, glow_eyes=True, hairstyle="bald", beard="none", weapon="bow", helm="hood", armour="leather")),
    "shield_husk": K(force_machine="golem"),
    "ash_hexer": K(cult="fantasy", over=K(helm="hood", armour="robe", weapon="staff", glow_eyes=True, glow=(255, 120, 40), hat_col=(60, 50, 50))),
    "bog_spear": K(force_beast="lizard"),
    "warhorn_caller": K(cult="norse", over=K(skin=(140, 150, 110), tusks=True, helm="horn", weapon="banner", armour="furs", collar="fur", fur=(120, 100, 80))),
    "bone_chirurgeon": K(cult="fantasy", over=K(undead=True, glow_eyes=True, hairstyle="bald", beard="none", weapon="staff", helm="hood", armour="robe")),
    "banner_wight": K(cult="fantasy", over=K(undead=True, glow_eyes=True, weapon="banner", helm="nasal", armour="mail", cape=True, cape_col=(50, 50, 70))),
    "grave_marshal": K(cult="fantasy", over=K(skin=(150, 180, 200), undead=False, glow_eyes=True, glow=(150, 220, 255), helm="horn", weapon="axe",
                                               armour="furs", collar="fur", fur=(220, 225, 230), beard="long", bw=1.05)),
    "storm_harrier": K(force_beast="hawk"),
}
BOSS_FORCE = {"trex": ("beast", "trex"), "sauropod": ("beast", "sauropod"), "raptor": ("beast", "raptor"), "trike": ("beast", "trike"),
              "arthro": ("beast", "bug"), "alienqueen": ("beast", "alien"), "titan": ("machine", "titan"), "sabre": ("beast", "cat")}


def keyof(group):
    return re.sub(r"[^a-z0-9]", "_", group.lower())


def load_jobs():
    import gen_leaders as GL
    R = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
    rec = R("data/deck/recruits.json")
    fac = R("data/deck/factions.json")
    run = R("data/deck/run.json")
    mon = R("data/deck/monsters.json")
    camp = R("data/deck/campaign.json")
    jobs = []
    live_r = ("epic", "legendary", "mythic", "secret")
    for uid, U in rec["units"].items():
        if "name" not in U:
            continue
        st = U.get("style", "")
        cult, age = STYLE_CULT.get(st, ("medieval", 4))
        cols = rec["styles"].get(st, {}).get("colors")
        jobs.append(dict(key=keyof("rec_" + uid), name=U["name"], ctx=dict(cult=cult, age=age, colors=cols, cat=U.get("cat"), body=U.get("body"),
                                                                           look=U.get("look"), style=st), live=U.get("r") in live_r, grp="recruit"))
    for fid, F in fac.items():
        cult = FCULT.get(fid, "medieval")
        age = FAGE.get(fid, CULT_AGE.get(cult, 4))
        if F.get("era") == "future":
            age = 9
        if F.get("era") == "prehistoric":
            age = 1
        for u, U in enumerate(F["units"]):
            jobs.append(dict(key=keyof("%s_%d" % (fid, u)), name=U["name"], ctx=dict(cult=cult, age=age, colors=F["colors"], cat=U.get("cat"),
                                                                                    body=U.get("body"), look=U.get("look"), fid=fid), live=False, grp="faction"))
        L = GL.LEADERS.get(fid, {})
        ctx = dict(cult=cult, age=age, colors=F["colors"], cat="elite", body="soldier", look={}, cmd=True, leader=L, fid=fid)
        bf = BOSS_FORCE.get(L.get("body"))
        if bf:
            ctx["force_" + bf[0]] = bf[1]
        jobs.append(dict(key=keyof("cmd_" + fid), name=F["commander"], ctx=ctx, live=True, grp="commander"))
    eras = {"historical": ("medieval", 4), "prehistoric": ("prehistoric", 1), "myth": ("norse", 3), "future": ("future", 9)}
    for era, L in run["basics"].items():
        cult, age = eras.get(era, ("medieval", 4))
        for u, U in enumerate(L):
            jobs.append(dict(key=keyof("basic_%s_%d" % (era, u)), name=U["name"], ctx=dict(cult=cult, age=age, cat=U.get("cat"), body=U.get("body"),
                                                                                           look=U.get("look")), live=False, grp="basic"))
    for mid, M in mon.items():
        ml = MONSTER_LOOK.get(mid, {})
        tint = M.get("tint", [0.8, 0.8, 0.8])
        cols = [[int(120 + 100 * t) for t in tint], [40, 34, 50], [int(160 + 90 * t) for t in tint]]
        ctx = dict(cult=ml.get("cult", "fantasy"), age=4, colors=cols, cat={"front": "brawler", "back": "ranged"}.get(M.get("role"), "reach"),
                   body="soldier", look={}, tweak=ml.get("over"))
        for k2 in ("force_beast", "force_machine"):
            if k2 in ml:
                ctx[k2] = ml[k2]
        jobs.append(dict(key=keyof(mid), name=M["name"], ctx=ctx, live=True, grp="monster"))
    # campaign stages
    byname = {F["name"]: fid for fid, F in fac.items()}
    cmd_of = {F["commander"]: fid for fid, F in fac.items()}
    cmd_of.update({"Leonidas": "sparta", "Hector": "troy", "Achilles": "achaea"})
    roles = camp.get("roles", {})
    rows = list(csv.reader(open(os.path.join(ROOT, "design/campaign/roster.csv"), encoding="utf-8-sig")))
    art_col = rows[0].index("art_id")
    for r in rows[1:]:
        # every army, the campaign's and the cut ones of Endless, keyed by art id (tools/campaign_stages.py)
        if not r or not (r[0].strip().isdigit() or r[0].strip() == "endless"):
            continue
        w = int(r[art_col])
        age = ROMAN.get(r[1].split("·")[0].strip(), 4)
        age = age if age < 4 else (3 if age == 4 else age - 1)  # the ten ages onto the first timeline's nine looks
        army = r[2]
        fid = byname.get(army)
        cult = WCULT.get(w) or (FCULT.get(fid) if fid else None) or {1: "prehistoric", 9: "future"}.get(age, "medieval")
        cols = fac[fid]["colors"] if fid else None
        if cols is None:
            rs = Rng(hx(army))
            base = np.array(WTWEAK.get(w, {}).get("main", CULT[cult]["main"]), float)
            cols = [list(base), list(base * 0.35), list(np.clip(np.array(CULT[cult]["trim"]) * rs.f(0.9, 1.1), 0, 255))]
        units = [u for u in r[9:15] if u.strip()]
        rl = roles.get(str(w), [])
        fu = {U["name"]: U for U in fac[fid]["units"]} if fid else {}
        tw = {k2: v for k2, v in WTWEAK.get(w, {}).items() if k2 != "main"}
        for i, un in enumerate(units):
            U = fu.get(un, {})
            role = rl[i] if i < len(rl) else None
            jobs.append(dict(key=keyof("w%d_%s" % (w, un)), name=un, ctx=dict(cult=cult, age=age, colors=cols, cat=U.get("cat"), body=U.get("body", "soldier"),
                                                                                look=U.get("look"), role=role, tweak=tw, fid=fid), live=False, grp="campaign"))
        boss = r[5].strip()
        if boss:
            bfid = cmd_of.get(boss)
            L = GL.LEADERS.get(bfid, {}) if bfid else {}
            ctx = dict(cult=cult, age=age, colors=cols, cat="elite", body="soldier", look={}, boss=True, leader=L, female=boss in FEMALE_NAMES)
            bf = BOSS_FORCE.get(L.get("body"))
            if bf:
                ctx["force_" + bf[0]] = bf[1]
            jobs.append(dict(key=keyof("w%d_%s" % (w, boss)), name=boss, ctx=ctx, live=True, grp="boss"))
    seen = set()
    out = []
    for j in jobs:
        if j["key"] in seen:
            continue
        seen.add(j["key"])
        out.append(j)
    return out


# =====================================================================================================================
#  rendering one key (still or live loop)
# =====================================================================================================================
def anim(t, frame):
    ph = 2 * math.pi * t
    return {"breath": 0.012 * math.sin(ph), "hyaw": 2.8 * math.sin(ph), "hpitch": 1.2 * math.sin(ph + 1.1), "sway": math.sin(ph),
            "blink": 1.0 if frame == 7 else (0.4 if frame in (6, 8) else 0.0), "jaw": 0.12 * math.sin(ph)}


def build_scene(sp, an):
    B = Build()
    rng = Rng(sp["seed"])
    if sp["kind"] == "human":
        sp2 = dict(sp)
        sp2["blink"] = an.get("blink", 0.0)
        human(B, sp2, rng, an)
    elif sp["kind"] == "beast":
        beast(B, sp, rng, an)
    else:
        machine(B, sp, rng, an)
    return B


def make_look(sp, t=0.0, live=False):
    lk = Look(sp["rim1"], sp["rim2"], sp["glow_col"], sp["dark_col"], seed=sp["seed"], mood=sp["mood"])
    if sp["mood"] == 1:
        lk.key = np.array([1.05, 0.9, 0.75])
    elif sp["mood"] == 3:
        lk.key = np.array([0.85, 0.92, 1.05])
    elif sp["mood"] == 2:
        lk.key = np.array([0.98, 0.92, 0.9])
    if live:
        ph = 2 * math.pi * t
        a = math.radians(28 * math.sin(ph))
        r = lk.rim1d
        lk.rim1d = nrm([r[0] * math.cos(a) - r[2] * math.sin(a), r[1] + 0.15 * math.sin(ph), r[0] * math.sin(a) + r[2] * math.cos(a)])
        lk.ray_phase = ph
    return lk


def render_frame(sp, t=0.0, frame=0, live=False, ss=SS, pal=None):
    an = anim(t, frame) if live else {}
    B = build_scene(sp, an)
    ph = 2 * math.pi * t
    zoom = 1.0 + (0.03 * (0.5 - 0.5 * math.cos(ph)) if live else 0.0)
    cam = Cam(AW * ss, AH * ss, zoom=zoom, ox=(0.02 * math.sin(ph) if live else 0.0), oy=(-0.01 * (0.5 - 0.5 * math.cos(ph)) if live else 0.0))
    lk = make_look(sp, t, live)
    bg = backdrop(lk, cam)
    bg = particles(bg, lk, cam, False, t)
    img, fig = shade(B, lk, cam, bg)
    img = particles(img, lk, cam, True, t)
    if sp.get("aura"):
        pass
    x = grade(img, fig, ss)
    q, pal = quantise(x, 48, pal)
    return q, pal


def do_job(args):
    job, live, ss = args
    t0 = time.time()
    sp = make_spec(job["key"], job["name"], job["ctx"])
    im, pal = render_frame(sp, 0.0, 0, False, ss)
    im.save(os.path.join(OUT, job["key"] + ".png"), optimize=True)
    made_live = False
    if live:
        strip = Image.new("RGB", (AW * FRAMES, AH))
        lp = None
        lss = min(ss, LIVE_SS)
        for f in range(FRAMES):
            fr, lp = render_frame(sp, f / FRAMES, f, True, lss, lp)
            strip.paste(fr, (f * AW, 0))
        strip.save(os.path.join(OUT, job["key"] + "_live.png"), optimize=True)
        made_live = True
    return job["key"], {"name": job["name"], "kind": sp["kind"], "live": made_live}, time.time() - t0


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--keys", default="", help="exact keys, comma separated")
    ap.add_argument("--sheet", default="")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--scale", type=int, default=SS)
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--live-all", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    jobs = load_jobs()
    if a.only:
        subs = a.only.split(",")
        jobs = [j for j in jobs if any(s in j["key"] for s in subs)]
    if a.keys:
        ks = a.keys.split(",")
        jobs = sorted([j for j in jobs if j["key"] in ks], key=lambda j: ks.index(j["key"]))
    if a.list:
        for j in jobs:
            sp = make_spec(j["key"], j["name"], j["ctx"])
            print(j["key"], "|", j["name"], "|", sp["kind"], sp.get("beast") or sp.get("machine") or (sp.get("helm"), sp.get("armour"), sp.get("weapon")))
        return
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    work = [(j, (a.live and j["live"]) or a.live_all, a.scale) for j in jobs]
    work.sort(key=lambda w: -int(w[1]))   # live loops first (the long ones)
    meta = {}
    mp = os.path.join(OUT, "cardart.json")
    if os.path.exists(mp) and (a.only or a.keys):
        meta = json.load(open(mp))
    with Pool(a.jobs) as pool:
        for i, (k, m, dt) in enumerate(pool.imap_unordered(do_job, work, chunksize=1)):
            if not m["live"] and k in meta and meta[k].get("live") and not a.live:
                m["live"] = True
            meta[k] = m
            if i % 50 == 0:
                print("%d/%d %s %.1fs" % (i + 1, len(work), k, dt), flush=True)
    json.dump(dict(sorted(meta.items())), open(mp, "w"), indent=1)
    print("%d portraits in %.0fs" % (len(work), time.time() - t0))
    if a.sheet:
        keys = [w[0]["key"] for w in work]
        contact_sheet(keys, a.sheet)


def contact_sheet(keys, path, cols=6, z=3):
    rows = (len(keys) + cols - 1) // cols
    sh = Image.new("RGB", (cols * AW * z, rows * AH * z), (10, 10, 12))
    for i, k in enumerate(keys):
        im = Image.open(os.path.join(OUT, k + ".png")).resize((AW * z, AH * z), Image.NEAREST)
        sh.paste(im, ((i % cols) * AW * z, (i // cols) * AH * z))
    sh.save(path)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
