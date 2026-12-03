#!/usr/bin/env python3
"""Low-poly 3D battle units, built in Blender from code (build/units3d_test/<unit>.glb + units3d.json).

The first 3D unit test (the Neanderthal Spear Band), kept as the style reference for the kit in design/models3d. The
game's 3D units now come from that kit through tools/import_units3d.py; this script writes outside the game's assets.

Every unit shares one chunky low-poly human body (flat-shaded, slightly big head, hands and feet so it reads from the
high battlefield camera), skinned to a 14-bone rig. A unit is that body plus kit parts from a small library (hair,
beards, helmets, cloaks, skirts, shields, weapons), painted with flat vertex colours from one palette (no textures).
Animations are Blender actions on the shared rig, written as poses per frame (rotations given in the rig's rest axes),
so every unit with the same weapon stance shares them: idle (breathing loop), march (walk loop), attack, hit, death.

Layout (Blender axes; the exporter turns them into glTF's Y-up): metres, feet on z = 0, the unit faces -Y, its right
hand side is -X.

Usage: python3 tools/gen_units_3d.py [unit ...] [--review DIR]
  --review DIR: also render the review material into DIR (turnaround.png / turnaround_hd.png and anim_<clip>.gif)
Needs Blender as a Python module (`import bpy`); renders use Cycles on the CPU.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build", "units3d_test")
FPS = 24

# ------------------------------------------------------------------ palette (sRGB hex; written as linear vertex colours)
PAL = {
    "skin": "cf8c5e", "skin_dk": "b06e4c", "lip": "9a5040",
    "hair": "3b2a2e", "fur": "4f3a3c", "fur_lt": "6e5048", "fur_brown": "7a4a36",
    "leather": "6a4135", "leather_dk": "4a2e28", "teal": "2f7f78", "teal_lt": "4fa79a",
    "wood": "8e5a40", "wood_dk": "6c4232", "stone": "8c8a90", "stone_lt": "c4c0b8", "bone": "e6dcc4",
    "eye": "1c1216", "brow": "a8643f",
}


def lin(hexs):
    c = [int(hexs[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)


# ------------------------------------------------------------------ the rig: 14 bones (head, tail) in metres
BONES = [
    # name, parent, head, tail
    ("hips", None, (0, 0, 0.84), (0, 0, 0.95)),
    ("spine", "hips", (0, 0, 0.95), (0, 0, 1.12)),
    ("chest", "spine", (0, 0, 1.12), (0, 0, 1.38)),
    ("head", "chest", (0, 0, 1.38), (0, 0, 1.76)),
]
for s, side in ((1, "L"), (-1, "R")):
    BONES += [
        ("upperarm." + side, "chest", (s * 0.27, 0, 1.31), (s * 0.31, 0, 1.04)),
        ("forearm." + side, "upperarm." + side, (s * 0.31, 0, 1.04), (s * 0.33, 0, 0.79)),
        ("hand." + side, "forearm." + side, (s * 0.33, 0, 0.79), (s * 0.335, 0, 0.67)),
        ("thigh." + side, "hips", (s * 0.11, 0, 0.84), (s * 0.12, 0, 0.47)),
        ("shin." + side, "thigh." + side, (s * 0.12, 0, 0.47), (s * 0.12, 0, 0.09)),
    ]
WEAPON_AXIS = (0.0, -1.0, 0.0)  # a held weapon points this way from the fist in the rest pose
GRIP = {"L": Vector((0.335, -0.005, 0.735)), "R": Vector((-0.335, -0.005, 0.735))}  # fist centres in the rest pose


# ------------------------------------------------------------------ mesh builder
class MeshBuilder:
    """Collects flat-coloured faces with per-vertex bone weights; becomes one skinned Blender mesh."""

    def __init__(self):
        self.verts = []    # Vector
        self.weights = []  # {bone: w}
        self.faces = []    # [indices]
        self.cols = []     # palette name per face

    def v(self, p, w):
        self.verts.append(Vector(p))
        self.weights.append(dict(w) if isinstance(w, dict) else {w: 1.0})
        return len(self.verts) - 1

    def f(self, idx, col):
        self.faces.append(list(idx))
        self.cols.append(col)

    # a ring of `n` points around `c` in the plane spanned by unit vectors a, b (radii ra, rb)
    @staticmethod
    def ring_pts(c, a, b, ra, rb, n, phase, jag=0.0, axis=None):
        pts = []
        for i in range(n):
            t = 2 * math.pi * i / n + phase
            p = Vector(c) + a * (math.cos(t) * ra) + b * (math.sin(t) * rb)
            if jag and axis is not None:
                p += axis * (jag if i % 2 else -jag)
            pts.append(p)
        return pts

    def loft(self, rings, n=8, phase=None, col="skin", cap0=True, cap1=True, skip=None):
        """Join rings into a tube. A ring: dict(c, rx, ry, w, [axis], [jag], [dy]); horizontal unless `axis` is given
        (then it is perpendicular to it). col: a name, or f(segment, side, face centre, outward normal) -> name.
        skip(segment, side) -> True leaves that face out (open cloaks)."""
        phase = math.pi / n if phase is None else phase
        idx = []
        for r in rings:
            ax = Vector(r.get("axis", (0, 0, 1))).normalized()
            a = Vector((1, 0, 0)) if abs(ax.x) < 0.9 else Vector((0, 1, 0))
            a = (a - ax * a.dot(ax)).normalized()
            b = ax.cross(a).normalized()
            if b.y > 0:  # keep the winding consistent (b points to the front, -Y)
                b = -b
            pts = self.ring_pts(r["c"], a, b, r["rx"], r["ry"], n, phase, r.get("jag", 0.0), ax)
            w = r["w"]
            idx.append([self.v(p, w(p) if callable(w) else w) for p in pts])
        for k in range(len(rings) - 1):
            r0, r1 = idx[k], idx[k + 1]
            for i in range(n):
                j = (i + 1) % n
                if skip and skip(k, i):
                    continue
                quad = [r0[i], r0[j], r1[j], r1[i]]
                cen = sum((self.verts[q] for q in quad), Vector()) / 4
                nor = (self.verts[r0[j]] - self.verts[r0[i]]).cross(self.verts[r1[i]] - self.verts[r0[i]])
                self.f(quad, col(k, i, cen, nor.normalized()) if callable(col) else col)
        c0 = col(-1, 0, None, None) if callable(col) else col
        c1 = col(len(rings), 0, None, None) if callable(col) else col
        if cap0:
            self.f(list(reversed(idx[0])), c0)
        if cap1:
            self.f(idx[-1], c1)
        return idx

    def box(self, c, size, w, col, taper=(1.0, 1.0), top_shift=(0, 0), rot=None):
        """An axis-aligned box (optionally tapered at the top: top face scaled by taper, shifted by top_shift), rotated
        by the 3x3 `rot` about its centre. col: a name or {face: name} with faces 'top','bot','front','back','left','right'."""
        c = Vector(c)
        sx, sy, sz = (s / 2 for s in size)
        pts = []
        for z in (-sz, sz):
            for (x, y) in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
                if z > 0:
                    x, y = x * taper[0] + top_shift[0], y * taper[1] + top_shift[1]
                p = Vector((x, y, z))
                if rot is not None:
                    p = rot @ p
                pts.append(c + p)
        i = [self.v(p, w) for p in pts]
        faces = {"bot": [i[3], i[2], i[1], i[0]], "top": [i[4], i[5], i[6], i[7]], "front": [i[0], i[1], i[5], i[4]],
                 "right": [i[1], i[2], i[6], i[5]], "back": [i[2], i[3], i[7], i[6]], "left": [i[3], i[0], i[4], i[7]]}
        for k, fc in faces.items():
            self.f(fc, col.get(k, col.get("*", "skin")) if isinstance(col, dict) else col)

    def spike(self, base, tip, r, n, w, col, base_col=None):
        """A cone/pyramid from a ring at `base` to the point `tip` (teeth, spear heads, horns)."""
        base, tip = Vector(base), Vector(tip)
        ax = (tip - base).normalized()
        a = Vector((1, 0, 0)) if abs(ax.x) < 0.9 else Vector((0, 1, 0))
        a = (a - ax * a.dot(ax)).normalized()
        b = ax.cross(a)
        ring = [self.v(base + a * (math.cos(2 * math.pi * k / n) * r) + b * (math.sin(2 * math.pi * k / n) * r), w)
                for k in range(n)]
        t = self.v(tip, w)
        for k in range(n):
            self.f([ring[k], ring[(k + 1) % n], t], col)
        self.f(list(reversed(ring)), base_col or col)

    def tris(self):
        return sum(len(f) - 2 for f in self.faces)


# ------------------------------------------------------------------ the shared body
def blend(*pairs):
    return {b: w for b, w in pairs}


def build_body(mb, look):
    """The shared low-poly human: torso, head, arms, legs, hands and feet. look: colours for body regions."""
    skin = look.get("skin", "skin")
    torso_col = look.get("torso", skin)
    # torso: a barrel from the crotch to the neck (8 sides), bending with hips / spine / chest
    mb.loft([
        dict(c=(0, 0.0, 0.78), rx=0.16, ry=0.11, w="hips"),
        dict(c=(0, 0.0, 0.92), rx=0.195, ry=0.135, w=blend(("hips", 0.5), ("spine", 0.5))),
        dict(c=(0, -0.012, 1.06), rx=0.215, ry=0.155, w="spine"),
        dict(c=(0, -0.01, 1.22), rx=0.255, ry=0.165, w="chest"),
        dict(c=(0, 0.0, 1.335), rx=0.245, ry=0.14, w="chest"),
        dict(c=(0, 0.01, 1.40), rx=0.10, ry=0.085, w=blend(("chest", 0.5), ("head", 0.5))),
    ], n=8, col=torso_col if not callable(torso_col) else torso_col, cap1=False)
    # head: jaw, cheeks, brow, crown (8 sides; a bit big for the body so faces read from far up)
    hw = "head"
    mb.loft([
        dict(c=(0, 0.01, 1.37), rx=0.085, ry=0.08, w=hw),
        dict(c=(0, -0.02, 1.43), rx=0.125, ry=0.12, w=hw),
        dict(c=(0, -0.022, 1.53), rx=0.152, ry=0.15, w=hw),
        dict(c=(0, -0.012, 1.625), rx=0.155, ry=0.148, w=hw),
        dict(c=(0, 0.008, 1.715), rx=0.125, ry=0.125, w=hw),
        dict(c=(0, 0.012, 1.755), rx=0.06, ry=0.06, w=hw),
    ], n=8, col=skin, cap0=False)
    # face: heavy brow, nose, eyes
    mb.box((0, -0.158, 1.618), (0.25, 0.05, 0.045), hw, look.get("brow", "skin_dk"), taper=(1.0, 0.7))
    mb.box((0, -0.17, 1.555), (0.06, 0.06, 0.075), hw, skin, taper=(0.6, 0.6), top_shift=(0, 0.012))
    for s in (1, -1):
        mb.box((s * 0.06, -0.152, 1.582), (0.04, 0.02, 0.034), hw, "eye")
    # arms (6 sides) with a blended elbow; fists
    for s, side in ((1, "L"), (-1, "R")):
        ua, fa, hd = "upperarm." + side, "forearm." + side, "hand." + side
        arm_col = look.get("arm", skin)
        mb.loft([
            dict(c=(s * 0.25, 0, 1.36), rx=0.085, ry=0.085, w=ua),
            dict(c=(s * 0.295, 0, 1.24), rx=0.095, ry=0.092, w=ua),
            dict(c=(s * 0.312, 0, 1.04), rx=0.07, ry=0.07, w=blend((ua, 0.5), (fa, 0.5))),
            dict(c=(s * 0.322, -0.005, 0.93), rx=0.078, ry=0.076, w=fa),
            dict(c=(s * 0.33, 0, 0.80), rx=0.058, ry=0.058, w=fa),
        ], n=6, col=arm_col)
        mb.box((s * 0.335, -0.005, 0.735), (0.095, 0.115, 0.125), hd, look.get("hand", skin), taper=(1.0, 0.9))
        # legs (6 sides) with a blended knee; big feet
        th, sh = "thigh." + side, "shin." + side
        mb.loft([
            dict(c=(s * 0.105, 0, 0.90), rx=0.125, ry=0.125, w=th),
            dict(c=(s * 0.118, 0, 0.70), rx=0.12, ry=0.12, w=th),
            dict(c=(s * 0.122, 0, 0.47), rx=0.092, ry=0.092, w=blend((th, 0.5), (sh, 0.5))),
            dict(c=(s * 0.122, 0.014, 0.32), rx=0.098, ry=0.098, w=sh),
            dict(c=(s * 0.122, 0, 0.12), rx=0.07, ry=0.07, w=sh),
        ], n=6, col=look.get("leg", skin))
        mb.box((s * 0.124, -0.045, 0.06), (0.13, 0.25, 0.12), sh, look.get("foot", skin), taper=(0.9, 0.7),
               top_shift=(0, 0.035))


# ------------------------------------------------------------------ kit library
def kit_long_hair(mb, col="hair"):
    """A thick mane: a cap over the crown with a ragged fringe, and hair falling down the back to the shoulders."""
    mb.loft([
        dict(c=(0, 0.012, 1.60), rx=0.175, ry=0.17, w="head", jag=0.03),
        dict(c=(0, 0.004, 1.685), rx=0.172, ry=0.166, w="head"),
        dict(c=(0, 0.012, 1.755), rx=0.135, ry=0.135, w="head"),
        dict(c=(0, 0.03, 1.80), rx=0.055, ry=0.055, w="head"),
    ], n=10, col=col, cap0=False)
    # the mane down the back and over the ears: an open shell that flares into a ragged hem on the shoulders
    def back_only(k, i):  # 10 sides: leave the face open (faces 3..6 look forward)
        return i in (3, 4, 5)
    mb.loft([
        dict(c=(0, 0.03, 1.66), rx=0.178, ry=0.172, w="head"),
        dict(c=(0, 0.05, 1.50), rx=0.185, ry=0.16, w="head"),
        dict(c=(0, 0.085, 1.35), rx=0.185, ry=0.12, w=blend(("head", 0.6), ("chest", 0.4)), jag=0.04),
    ], n=10, phase=0.0, col=col, cap0=False, cap1=False, skip=back_only)
    # shaggy tufts break the outline (so it reads as hair, not a hood)
    for (x, y, z), (dx, dy, dz) in (((0.0, 0.10, 1.76), (0.0, 0.10, -0.02)), ((0.09, 0.10, 1.72), (0.06, 0.08, -0.04)),
                                    ((-0.09, 0.10, 1.72), (-0.06, 0.08, -0.04)), ((0.0, 0.16, 1.60), (0.0, 0.08, -0.08)),
                                    ((0.15, 0.06, 1.62), (0.07, 0.03, -0.07)), ((-0.15, 0.06, 1.62), (-0.07, 0.03, -0.07)),
                                    ((0.05, -0.12, 1.75), (0.03, -0.07, -0.02)), ((-0.06, -0.11, 1.755), (-0.04, -0.07, -0.01))):
        mb.spike((x, y, z), (x + dx, y + dy, z + dz), 0.045, 4, "head", col)


def kit_beard(mb, col="hair"):
    """A full jaw beard ending in a blunt point."""
    mb.box((0, -0.09, 1.455), (0.25, 0.13, 0.12), "head", col, taper=(1.12, 1.15), top_shift=(0, 0.0))
    mb.box((0, -0.11, 1.375), (0.15, 0.09, 0.05), "head", col, taper=(1.6, 1.3))
    mb.box((0, -0.165, 1.50), (0.12, 0.03, 0.03), "head", col)  # moustache


def kit_headband(mb, col="teal"):
    mb.loft([dict(c=(0, -0.006, 1.64), rx=0.177, ry=0.172, w="head"),
             dict(c=(0, -0.006, 1.675), rx=0.177, ry=0.17, w="head")], n=8, col=col, cap0=False, cap1=False)


def kit_fur_mantle(mb, col="fur", open_front=True):
    """A shaggy fur cape over the shoulders and back, open at the chest, with a ragged hem."""
    def skip(k, i):  # 12 sides: faces 2 and 3 face the front (-Y)
        return open_front and i in (2, 3)
    mb.loft([
        dict(c=(0, 0.02, 1.43), rx=0.15, ry=0.12, w=blend(("chest", 0.6), ("head", 0.4))),
        dict(c=(0, 0.0, 1.36), rx=0.29, ry=0.185, w="chest"),
        dict(c=(0, 0.01, 1.24), rx=0.31, ry=0.20, w="chest"),
        dict(c=(0, 0.02, 1.08), rx=0.27, ry=0.20, w=blend(("chest", 0.5), ("spine", 0.5)), jag=0.035),
    ], n=12, phase=0.0, col=lambda k, i, c, nr: col if k != 2 else ("fur_lt" if col == "fur" else col),
        cap0=False, cap1=False, skip=skip)


def kit_fur_shoulders(mb, col="fur"):
    """Shaggy pelts over each shoulder and the top of the arm (ragged hems)."""
    for s, side in ((1, "L"), (-1, "R")):
        ua = "upperarm." + side
        mb.loft([
            dict(c=(s * 0.22, 0.0, 1.43), rx=0.07, ry=0.08, w=blend(("chest", 0.5), (ua, 0.5))),
            dict(c=(s * 0.28, 0.0, 1.37), rx=0.13, ry=0.135, w=ua),
            dict(c=(s * 0.31, 0.0, 1.19), rx=0.125, ry=0.125, w=ua, jag=0.035, axis=(s * 0.25, 0, 1)),
        ], n=8, col=col, cap0=True, cap1=False)


def kit_fur_skirt(mb, col="fur_brown", belt="teal"):
    """A ragged fur loincloth from the waist to mid-thigh (its hem follows the legs), and a coloured belt."""
    def hem(p):
        side = "thigh.L" if p.x > 0 else "thigh.R"
        return blend(("hips", 0.45), (side, 0.55))
    mb.loft([
        dict(c=(0, 0.0, 0.965), rx=0.215, ry=0.155, w="hips"),
        dict(c=(0, 0.0, 0.82), rx=0.245, ry=0.185, w="hips"),
        dict(c=(0, 0.005, 0.67), rx=0.265, ry=0.205, w=hem, jag=0.04),
    ], n=10, col=col, cap0=False, cap1=False)
    mb.loft([dict(c=(0, -0.002, 0.915), rx=0.228, ry=0.168, w="hips"),
             dict(c=(0, -0.002, 0.985), rx=0.226, ry=0.166, w=blend(("hips", 0.5), ("spine", 0.5)))],
            n=10, col=belt, cap0=False, cap1=False)
    mb.box((0, -0.168, 0.95), (0.07, 0.02, 0.06), "hips", "bone")  # a bone buckle


def kit_tooth_necklace(mb, col="bone"):
    for k, x in enumerate((-0.07, 0.0, 0.07)):
        z = 1.29 if x else 1.27
        mb.spike((x, -0.175, z + 0.03), (x, -0.185, z - 0.035), 0.018, 3, "chest", col)


def kit_wraps(mb, col="leather"):
    """Leather wraps on the forearms and shins."""
    for s, side in ((1, "L"), (-1, "R")):
        mb.loft([dict(c=(s * 0.326, -0.003, 0.86), rx=0.075, ry=0.073, w="forearm." + side),
                 dict(c=(s * 0.332, -0.002, 0.795), rx=0.064, ry=0.064, w="forearm." + side)],
                n=6, col=col, cap0=False, cap1=False)
        mb.loft([dict(c=(s * 0.122, 0.008, 0.31), rx=0.105, ry=0.105, w="shin." + side),
                 dict(c=(s * 0.122, 0.0, 0.13), rx=0.078, ry=0.078, w="shin." + side)],
                n=6, col=col, cap0=False, cap1=False)


def kit_spear(mb, side="R", length=2.05, grip=0.78, shaft="wood", head="stone", binding="leather"):
    """A spear through the fist. In the rest pose (arms hanging) it lies level, pointing forward (-Y): the stance
    poses raise the forearm, which stands it up. grip: metres from the butt to the fist."""
    g = GRIP[side]
    hb = "hand." + side
    y0, y1 = g.y + grip, g.y + grip - length  # butt, the head's base
    mb.loft([dict(c=(g.x, y0, g.z), rx=0.026, ry=0.026, w=hb, axis=(0, -1, 0)),
             dict(c=(g.x, y1, g.z), rx=0.024, ry=0.024, w=hb, axis=(0, -1, 0))],
            n=5, col=lambda k, i, c, nr: shaft if i % 2 else "wood_dk")
    mb.loft([dict(c=(g.x, y1 + 0.12, g.z), rx=0.036, ry=0.036, w=hb, axis=(0, -1, 0)),
             dict(c=(g.x, y1 + 0.03, g.z), rx=0.036, ry=0.036, w=hb, axis=(0, -1, 0))], n=5, col=binding)
    # a knapped stone head: a flat leaf (4-sided bipyramid)
    L, W, T = 0.30, 0.075, 0.03
    b = Vector((g.x, y1 + 0.02, g.z))
    mid = b + Vector((0, -L * 0.38, 0))
    tip = b + Vector((0, -L, 0))
    ring = [mb.v(mid + Vector(o), hb) for o in ((W, 0, 0), (0, 0, T), (-W, 0, 0), (0, 0, -T))]
    t, bb = mb.v(tip, hb), mb.v(b, hb)
    for k in range(4):
        a, c = ring[k], ring[(k + 1) % 4]
        mb.f([a, c, t], head if k % 2 == 0 else "stone_lt")
        mb.f([c, a, bb], head)


# ------------------------------------------------------------------ units
# Each unit: kit parts (functions with arguments), body colours, the weapon stance (picks the animation set).
UNIT_KIT = {
    # stage 1 (Neanderthal Tribe): the Neanderthal Spear Band (design/art/w001/spear_band.png): long dark hair and
    # beard, bare chest under a dark fur mantle, a ragged fur loincloth on a teal belt, leather wraps, a stone spear
    "spear_band": {
        "name": "Neanderthal Spear Band",
        "look": {"skin": "skin", "foot": "leather_dk", "brow": "skin_dk"},
        "kit": [(kit_long_hair, {}), (kit_beard, {}), (kit_fur_mantle, {}), (kit_fur_shoulders, {}), (kit_fur_skirt, {}),
                (kit_tooth_necklace, {}), (kit_wraps, {}), (kit_spear, {})],
        "stance": "spear",
    },
}


# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_rig(name="rig"):
    ad = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, ad)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for nm, par, h, t in BONES:
        eb = ad.edit_bones.new(nm)
        eb.head, eb.tail = h, t
        eb.roll = 0.0
        if par:
            eb.parent = ad.edit_bones[par]
            eb.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob


def make_material():
    m = bpy.data.materials.new("unit_flat")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ca = nt.nodes.new("ShaderNodeVertexColor")
    ca.layer_name = "Col"
    nt.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Metallic"].default_value = 0.0
    return m


def make_mesh(mb, rig, name):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in mb.verts], [], mb.faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = False
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    for p, cn in zip(me.polygons, mb.cols):
        c = lin(PAL[cn])
        for li in p.loop_indices:
            ca.data[li].color = c
    me.materials.append(make_material())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    groups = {}
    for i, w in enumerate(mb.weights):
        tot = sum(w.values())
        for b, x in w.items():
            if b not in groups:
                groups[b] = ob.vertex_groups.new(name=b)
            groups[b].add([i], x / tot, "REPLACE")
    ob.parent = rig
    mod = ob.modifiers.new("rig", "ARMATURE")
    mod.object = rig
    return ob


# ------------------------------------------------------------------ animation library
# A pose: {bone: (x, y, z) degrees} rotations about the rig's rest axes, relative to the parent (applied X, then Y,
# then Z), plus "loc": the hips' offset in metres. Helpers: fwd(d) swings a hanging limb forward (rotation about X by
# -d); lean(d) tips an upright bone (hips, spine, chest, head) forward. out(side, d) raises an arm / leg sideways.
def fwd(d):
    return (-d, 0.0, 0.0)


def lean(d):
    """Tips an upright bone (hips, spine, chest, head) forward by d degrees (negative: backward)."""
    return (d, 0.0, 0.0)


def add(*rots):
    return tuple(sum(r[i] for r in rots) for i in range(3))


def out(side, d):
    return (0.0, (-d if side == "L" else d), 0.0)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(p, q, t):
    """Blend two poses."""
    keys = set(p) | set(q)
    r = {}
    for k in keys:
        a = p.get(k, (0, 0, 0))
        b = q.get(k, (0, 0, 0))
        r[k] = tuple(lerp(a[i], b[i], t) for i in range(3))
    return r


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = max(0.0, min(1.0, t))
    return t * t


def key_track(t, keys):
    """Piecewise smooth interpolation between (time, pose[, easing]) keys."""
    if t <= keys[0][0]:
        return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0])
            fn = b[2] if len(b) > 2 else ease
            return mix(a[1], b[1], fn(u))
    return keys[-1][1]


def stance_spear():
    """Standing ready: knees soft, a little hunched, the spear upright in the right fist, the left arm hanging."""
    return {
        "loc": (0.0, 0.0, -0.025),
        "hips": (0, 0, 0),
        "spine": lean(7),
        "chest": lean(3),
        "head": lean(-9),
        "upperarm.R": add(fwd(12), out("R", 10)),
        "forearm.R": fwd(74),
        "aim.R": (0.03, 0.06, 1.0),  # the spear stands upright
        "upperarm.L": add(fwd(6), out("L", 10)),
        "forearm.L": fwd(18),
        "hand.L": (0, 0, 0),
        "thigh.L": add(fwd(9), out("L", 6)),
        "shin.L": fwd(-14),
        "thigh.R": add(fwd(5), out("R", 6)),
        "shin.R": fwd(-10),
    }


def anim_idle(st):
    """Breathing loop: the chest swells, shoulders and spear rise and fall, a slow sway of the weight."""
    N = 48

    def pose(f):
        a = 2 * math.pi * f / N
        b = math.sin(a)
        p = dict(st)
        p["loc"] = add(st["loc"], (0.006 * math.sin(a * 0.5) * 0 + 0.004 * math.cos(a), 0, -0.008 * (0.5 - 0.5 * math.cos(a))))
        p["spine"] = add(st["spine"], lean(-1.5 * b))
        p["chest"] = add(st["chest"], lean(-2.5 * b))
        p["head"] = add(st["head"], lean(2.5 * b), (0, 0, 3 * math.sin(a - 0.6)))
        p["upperarm.R"] = add(st["upperarm.R"], fwd(1.5 * b))
        p["upperarm.L"] = add(st["upperarm.L"], out("L", 2.0 * (0.5 + 0.5 * b)))
        p["forearm.L"] = add(st["forearm.L"], fwd(3 * b))
        return p
    return N, True, pose


def anim_march(st):
    """Walk loop, two steps: legs swing with a knee lift, the hips bob and twist, the free arm swings."""
    N = 20
    A = 26.0
    leg_len = 0.84

    def pose(f):
        a = 2 * math.pi * f / N
        p = dict(st)
        sw = {"L": math.sin(a), "R": math.sin(a + math.pi)}
        drop = 0.0
        for side in ("L", "R"):
            s = sw[side]
            v = math.cos(a if side == "L" else a + math.pi)  # > 0: swinging forward (the foot in the air)
            th = A * s
            knee = 6 + 52 * max(0.0, v) ** 1.6 + 8 * max(0.0, -s)
            p["thigh." + side] = add(fwd(th + 10 * max(0.0, v)), out(side, 4))
            p["shin." + side] = fwd(-knee)
            drop = max(drop, leg_len * (1 - math.cos(math.radians(th))))
        bob = abs(math.sin(a))
        p["loc"] = (0.0, 0.0, st["loc"][2] - drop * 0.85 - 0.02 + 0.02 * (1 - bob))
        p["hips"] = (0, 0, 7 * math.sin(a))
        p["spine"] = add(st["spine"], lean(5), (0, 0, -5 * math.sin(a)))
        p["chest"] = add(st["chest"], lean(1.5 * bob), (0, 0, -2 * math.sin(a)))
        p["head"] = add(st["head"], lean(-4), (0, 0, -1 * math.sin(a)))
        p["upperarm.L"] = add(st["upperarm.L"], fwd(-24 * math.sin(a)))
        p["forearm.L"] = add(st["forearm.L"], fwd(10 + 12 * max(0.0, -math.sin(a))))
        p["upperarm.R"] = add(st["upperarm.R"], fwd(6 * math.sin(a)))
        p["forearm.R"] = add(st["forearm.R"], fwd(-3 * math.sin(a)))
        return p
    return N, True, pose


def anim_attack(st):
    """Spear thrust: draw the spear back level at the shoulder, lunge and stab forward, hold, recover."""
    N = 22
    cock = dict(st)
    cock.update({
        "loc": (0.0, 0.05, -0.06),
        "hips": (0, 0, -14),
        "spine": add(lean(2), (0, 0, -16)),
        "chest": add(lean(0), (0, 0, -12)),
        "head": add(lean(-6), (0, 0, 24)),
        "upperarm.R": add(fwd(-38), out("R", 28)),
        "forearm.R": fwd(105),
        "aim.R": (0.08, -1.0, 0.16),  # drawn back level at the shoulder, the head forward
        "upperarm.L": add(fwd(60), out("L", -6)),
        "forearm.L": fwd(30),
        "thigh.L": add(fwd(24), out("L", 6)),
        "shin.L": fwd(-30),
        "thigh.R": add(fwd(-10), out("R", 8)),
        "shin.R": fwd(-22),
    })
    stab = dict(st)
    stab.update({
        "loc": (0.0, -0.16, -0.13),
        "hips": (0, 0, 10),
        "spine": add(lean(16), (0, 0, 10)),
        "chest": add(lean(8), (0, 0, 10)),
        "head": add(lean(-22), (0, 0, -16)),
        "upperarm.R": add(fwd(78), out("R", 2)),
        "forearm.R": fwd(6),
        "aim.R": (0.06, -1.0, -0.1),  # stabbing forward, a little down
        "upperarm.L": add(fwd(-20), out("L", 30)),
        "forearm.L": fwd(30),
        "thigh.L": add(fwd(42), out("L", 6)),
        "shin.L": fwd(-38),
        "thigh.R": add(fwd(-26), out("R", 6)),
        "shin.R": fwd(-6),
    })
    keys = [(0, st), (7, cock), (10, stab, ease_out), (14, stab), (N, st)]
    return N, False, lambda f: key_track(f, keys)


def anim_hit(st):
    """Flinch: knocked back, head snaps back, arms jolt; back to the stance."""
    N = 12
    hit = dict(st)
    hit.update({
        "loc": (0.0, 0.09, -0.05),
        "spine": add(lean(-12), (0, 0, 6)),
        "chest": lean(-9),
        "head": add(lean(-22), (0, 0, -8)),
        "upperarm.R": add(st["upperarm.R"], out("R", 14)),
        "upperarm.L": add(fwd(-10), out("L", 30)),
        "forearm.L": fwd(40),
        "thigh.L": add(fwd(-4), out("L", 6)),
        "thigh.R": add(fwd(12), out("R", 8)),
        "shin.R": fwd(-20),
    })
    keys = [(0, st), (2, hit, ease_out), (5, hit), (N, st)]
    return N, False, lambda f: key_track(f, keys)


def anim_death(st):
    """Struck, staggers, topples backwards, bounces once and lies still (the last frames hold)."""
    N = 36
    hurt = dict(st)
    hurt.update({
        "loc": (0.0, 0.06, -0.07),
        "spine": add(lean(18), (0, 0, 8)),
        "chest": lean(10),
        "head": lean(20),
        "upperarm.L": add(fwd(30), out("L", 10)),
        "forearm.L": fwd(60),
        "upperarm.R": add(fwd(30), out("R", 10)),
        "thigh.L": add(fwd(20), out("L", 6)),
        "shin.L": fwd(-40),
        "thigh.R": add(fwd(10), out("R", 8)),
        "shin.R": fwd(-30),
    })
    tip = dict(st)
    tip.update({
        "loc": (0.0, 0.32, -0.26),
        "hips": lean(-45),
        "spine": lean(-8),
        "chest": lean(-6),
        "head": add(lean(-14), (0, 0, 10)),
        "upperarm.L": add(fwd(20), out("L", 50)),
        "forearm.L": fwd(30),
        "upperarm.R": add(fwd(10), out("R", 45)),
        "forearm.R": fwd(50),
        "aim.R": (-0.4, -0.6, 0.7),
        "thigh.L": add(fwd(30), out("L", 8)),
        "shin.L": fwd(-50),
        "thigh.R": add(fwd(18), out("R", 10)),
        "shin.R": fwd(-30),
    })
    down = dict(st)
    down.update({
        "loc": (0.0, 0.62, -0.68),
        "hips": lean(-88),
        "spine": lean(4),
        "chest": lean(3),
        "head": add(lean(-10), (0, 0, 22)),
        "upperarm.L": add(fwd(-10), out("L", 80)),
        "forearm.L": fwd(28),
        "hand.L": fwd(0),
        "upperarm.R": add(fwd(-6), out("R", 64)),
        "forearm.R": fwd(18),
        "aim.R": (-0.35, -0.94, 0.03),  # the spear drops beside him
        "thigh.L": add(fwd(-6), out("L", 12)),
        "shin.L": fwd(-22),
        "thigh.R": add(fwd(4), out("R", 16)),
        "shin.R": fwd(-6),
    })
    bounce = dict(down)
    bounce["loc"] = (0.0, 0.6, -0.63)
    bounce["hips"] = fwd(-82)
    bounce["head"] = add(fwd(-4), (0, 0, 18))
    keys = [(0, st), (3, hurt, ease_out), (8, hurt), (15, tip, ease_in), (20, down, ease_in), (23, bounce, ease_out),
            (26, down, ease_in), (N, down)]
    return N, False, lambda f: key_track(f, keys)


STANCES = {"spear": stance_spear}
CLIPS = [("idle", anim_idle), ("march", anim_march), ("attack", anim_attack), ("hit", anim_hit), ("death", anim_death)]


def apply_pose(rig, pose):
    for pb in rig.pose.bones:
        B = pb.bone.matrix_local.to_3x3()
        r = pose.get(pb.name, (0.0, 0.0, 0.0))
        R = Euler(tuple(math.radians(x) for x in r), "XYZ").to_matrix()
        pb.rotation_quaternion = (B.inverted() @ R @ B).to_quaternion()
        pb.location = (0, 0, 0)
        if pb.name == "hips":
            pb.location = B.inverted() @ Vector(pose.get("loc", (0, 0, 0)))
    # "aim.R" / "aim.L": point the weapon held in that fist along a direction (rig axes); the wrist turns to suit
    aims = [side for side in ("R", "L") if Vector(pose.get("aim." + side, (0, 0, 0))).length > 1e-4]
    if aims:
        bpy.context.view_layer.update()
    for side in aims:
        fa = rig.pose.bones["forearm." + side]
        P = (fa.matrix @ fa.bone.matrix_local.inverted()).to_3x3()
        want = (P.inverted() @ Vector(pose["aim." + side])).normalized()
        R = Vector(WEAPON_AXIS).rotation_difference(want).to_matrix()
        hb = rig.pose.bones["hand." + side]
        B = hb.bone.matrix_local.to_3x3()
        hb.rotation_quaternion = (B.inverted() @ R @ B).to_quaternion()


def bake_clips(rig, stance):
    """Writes one action per clip (a key every frame). Returns {clip: (frames, loops)}."""
    st = STANCES[stance]()
    info = {}
    rig.animation_data_create()
    for name, fn in CLIPS:
        N, loops, pose = fn(st)
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        rig.animation_data.action = act
        for f in range(N + 1):
            apply_pose(rig, pose(f if not loops or f < N else 0))
            for pb in rig.pose.bones:
                pb.keyframe_insert("rotation_quaternion", frame=f)
                if pb.name == "hips":
                    pb.keyframe_insert("location", frame=f)
        info[name] = (N, loops)
    # leave the idle clip active (its first frame is the stance)
    rig.animation_data.action = bpy.data.actions["idle"]
    return info


def set_clip(rig, name):
    act = bpy.data.actions[name]
    rig.animation_data.action = act
    if act.slots:
        rig.animation_data.action_slot = act.slots[0]


# ------------------------------------------------------------------ build + export
def build_unit(uid):
    reset()
    spec = UNIT_KIT[uid]
    mb = MeshBuilder()
    build_body(mb, spec["look"])
    body_tris = mb.tris()
    for fn, kw in spec["kit"]:
        fn(mb, **kw)
    rig = make_rig(uid + "_rig")
    mesh = make_mesh(mb, rig, uid)
    clips = bake_clips(rig, spec["stance"])
    return rig, mesh, mb, body_tris, clips


def export_unit(uid, rig, mesh):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, uid + ".glb")
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = rig
    set_clip(rig, "idle")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        export_frame_range=False, export_anim_slide_to_zero=True, export_skins=True, export_def_bones=False,
        export_vertex_color="MATERIAL", export_materials="EXPORT", export_cameras=False, export_lights=False)
    return path


def stance_height(rig, mesh):
    """Height in metres of the unit standing in its stance (the spear left out: weighted to the hand bone)."""
    set_clip(rig, "idle")
    bpy.context.scene.frame_set(0)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(dg)
    me = ev.to_mesh()
    hand = mesh.vertex_groups.get("hand.R").index
    zs = [v.co.z for v in me.vertices if not any(g.group == hand and g.weight > 0.5 for g in v.groups)]
    ev.to_mesh_clear()
    return round(max(zs) - min(zs), 3)


# ------------------------------------------------------------------ review renders (Cycles, CPU)
def review(uid, rig, mesh, outdir):
    from PIL import Image
    os.makedirs(outdir, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = False
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    sc.render.fps = FPS
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.20, 0.22, 0.28, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    # ground: a muted grass disc that takes the shadows
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=6, fill_type="NGON")
    gnd = bpy.context.object
    gm = bpy.data.materials.new("g")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.21, 0.10, 1)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    gnd.data.materials.append(gm)
    # warm key from the front left, cool rim from behind
    key = bpy.data.objects.new("key", bpy.data.lights.new("key", "SUN"))
    key.data.energy = 3.6
    key.data.color = (1.0, 0.84, 0.64)
    key.data.angle = math.radians(3)
    key.rotation_euler = Euler((math.radians(48), 0, math.radians(-35)), "XYZ")
    rim = bpy.data.objects.new("rim", bpy.data.lights.new("rim", "SUN"))
    rim.data.energy = 3.0
    rim.data.color = (0.55, 0.72, 1.0)
    rim.data.angle = math.radians(3)
    rim.rotation_euler = Euler((math.radians(-60), 0, math.radians(-20)), "XYZ")
    for o in (key, rim):
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"

    def aim(pitch, yaw, target, dist=12.0):
        d = Vector((0, -math.cos(math.radians(pitch)), math.sin(math.radians(pitch))))
        d = Matrix.Rotation(math.radians(yaw), 3, "Z") @ d
        cam.location = Vector(target) + d * dist
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()

    def render(path, w, h):
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        return Image.open(path).convert("RGB")

    def pixelate(im, k):
        small = im.resize((im.width // k, im.height // k), Image.NEAREST)
        return small, small.resize((small.width * k, small.height * k), Image.NEAREST)

    tmp = os.path.join(outdir, "_tmp.png")
    # turnaround: front, three-quarter, side, back (the camera a little above, the unit turning)
    set_clip(rig, "idle")
    sc.frame_set(0)
    cam.data.ortho_scale = 2.9
    views = [("front", 0), ("three-quarter", 35), ("side", 90), ("back", 180)] if TURN else []
    hd, px = [], []
    for nm, yaw in views:
        aim(12, yaw, (0, 0, 1.12))
        sc.cycles.samples = 48
        im = render(tmp, 640, 720)
        hd.append(im)
        sc.cycles.samples = 24
        im2 = render(tmp, 320, 360)
        small, big = pixelate(im2, 4)
        px.append(big.resize((640, 720), Image.NEAREST))
    for ims, fn in ((hd, "turnaround_hd.png"), (px, "turnaround.png")) if TURN else ():
        sheet = Image.new("RGB", (640 * len(ims), 720))
        for i, im in enumerate(ims):
            sheet.paste(im, (640 * i, 0))
        sheet.save(os.path.join(outdir, fn))
    # clips from the battle camera: high (52 degrees), three-quarter
    for name, (N, loops) in CLIPS_INFO.items():
        set_clip(rig, name)
        frames = []
        cam.data.ortho_scale = 2.9 if name not in ("death", "attack") else 3.3
        aim(52, 35, (0, {"death": 0.35, "attack": -0.25}.get(name, -0.05), 0.55))
        sc.cycles.samples = 16
        last = N if not loops else N - 1
        for f in range(0, last + 1):
            sc.frame_set(f)
            im = render(tmp, 288, 288)
            small, big = pixelate(im, 3)
            frames.append(big.resize((576, 576), Image.NEAREST))
        if not loops:
            frames += [frames[-1]] * 12  # hold the end so the clip reads before the gif restarts
        frames[0].save(os.path.join(outdir, "anim_%s.gif" % name), save_all=True, append_images=frames[1:],
                       duration=int(1000 / FPS), loop=0, disposal=1)
    if os.path.exists(tmp):
        os.remove(tmp)


CLIPS_INFO = {}
TURN = True  # render the turnaround too


def main(argv):
    units = [a for a in argv if not a.startswith("--") and a in UNIT_KIT]
    rev = None
    if "--review" in argv:
        rev = argv[argv.index("--review") + 1]
    units = units or list(UNIT_KIT)
    manifest_path = os.path.join(OUT, "units3d.json")
    manifest = {}
    if os.path.exists(manifest_path):
        manifest = json.load(open(manifest_path)).get("units", {})
    for uid in units:
        rig, mesh, mb, body_tris, clips = build_unit(uid)
        CLIPS_INFO.clear()
        CLIPS_INFO.update(clips)
        h = stance_height(rig, mesh)
        path = export_unit(uid, rig, mesh)
        manifest[uid] = {
            "name": UNIT_KIT[uid]["name"],
            "glb": "build/units3d_test/%s.glb" % uid,
            "clips": {c: {"frames": n, "seconds": round(n / FPS, 3), "loop": lp} for c, (n, lp) in clips.items()},
            "tris": mb.tris(),
            "body_tris": body_tris,
            "bones": len(BONES),
            "height_m": h,
        }
        print("%s: %d tris (body %d), height %.2f m, clips %s -> %s" % (uid, mb.tris(), body_tris, h, list(clips), path))
        if rev:
            review(uid, rig, mesh, rev)
    with open(manifest_path, "w") as fh:
        json.dump({"fps": FPS, "units": manifest}, fh, indent=1)
        fh.write("\n")


if __name__ == "__main__":
    main(sys.argv[1:])
