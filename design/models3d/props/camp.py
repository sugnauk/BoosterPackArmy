"""Camp, fire, debris and era props in the unit kit's language: chamfered blocks, square posts and planks as thick as a
unit's spear shaft or more, the kit's palette. Tents are about twice a soldier's height. prop_tint* faces take a colour
in the game (tents, banners and shields in an army's colour; supplies in the camp's)."""
import math

from mathutils import Vector

from props.lib import prop, cb, bx, pole, fire_blocks, add_faces, disc, tri2

TENT = ("prop_tint", "prop_tint_mid", "prop_tint_dark", "prop_tint_deep")


# ------------------------------------------------------------------ tents
def ridge_tent(k, rng, w, d, h, wall=0.0, door=True):
    """An A-frame tent: two thick canvas slopes over a short wall, gable ends, square poles and a door flap."""
    hw, hd = w / 2, d / 2
    if wall > 0:
        cb(k, (0, 0, wall / 2), (w, d, wall), "prop_tint_mid", bevel=0.08)
    z0 = wall
    eave = 0.12
    v = [Vector(p) for p in ((-hw - eave, -hd, z0), (hw + eave, -hd, z0), (0, -hd, z0 + h), (-hw - eave, hd, z0), (hw + eave, hd, z0), (0, hd, z0 + h))]
    add_faces(k, v, [[0, 3, 5, 2], [1, 2, 5, 4], [0, 2, 1], [3, 4, 5]], ["prop_tint", "prop_tint_dark", "prop_tint_mid", "prop_tint_mid"])
    # the slopes are thick: a second, slightly smaller skin underneath reads as the canvas's edge
    t = 0.07
    v2 = [p + Vector((0, 0, -t)) for p in v]
    add_faces(k, v2, [[2, 5, 3, 0], [4, 5, 2, 1]], ["prop_tint_deep", "prop_tint_deep"])
    for y in (-hd - 0.04, hd + 0.04):
        pole(k, (0, y, 0), (0, y, z0 + h + 0.25), 0.09, "prop_plank_dark")
    pole(k, (0, -hd - 0.05, z0 + h + 0.02), (0, hd + 0.05, z0 + h + 0.02), 0.08, "prop_plank_dark")
    if door:
        dv = [Vector(p) for p in ((-0.32, -hd - 0.02, z0), (0.32, -hd - 0.02, z0), (0.0, -hd - 0.02, z0 + h * 0.72))]
        tri2(k, *dv, "prop_tint_deep", t=0.03)
    for sx in (-1, 1):
        for y in (-hd, hd):
            cb(k, (sx * (hw + 0.3), y, 0.08), (0.08, 0.08, 0.16), "prop_plank_dark", bevel=0.2)
            pole(k, (sx * (hw + 0.3), y, 0.12), (sx * (hw + eave), y, z0 + 0.05), 0.03, "prop_rope")


@prop("tent", "camp")
def tent(k, rng):
    ridge_tent(k, rng, 2.2, 2.0, 2.0, wall=0.25)


@prop("tent_camp", "camp")
def tent_camp(k, rng):
    ridge_tent(k, rng, 2.0, 2.2, 1.85, wall=0.2)
    cb(k, (0.9, -0.95, 0.18), (0.45, 0.4, 0.36), "prop_sack", bevel=0.35)
    cb(k, (-1.0, -0.9, 0.2), (0.4, 0.4, 0.4), "prop_plank", bevel=0.15)


@prop("tent_round", "camp")
def tent_round(k, rng):
    cb(k, (0, 0, 0.35), (1.8, 1.8, 0.7), "prop_tint_mid", bevel=0.15, rot=(0, 0, 0))
    cb(k, (0, 0, 1.25), (1.95, 1.95, 1.15), "prop_tint", bevel=0.08, taper=(0.14, 0.14))
    bx(k, (0, -0.91, 0.32), (0.55, 0.04, 0.64), "prop_tint_deep")
    pole(k, (0, 0, 1.6), (0, 0, 2.3), 0.09, "prop_plank_dark")
    cb(k, (0, 0, 2.32), (0.14, 0.14, 0.14), "prop_gold", bevel=0.3, rot=(0, 0, 45))
    tri2(k, (0, 0, 2.25), (0.45, 0, 2.15), (0, 0, 2.05), "prop_tint_dark", t=0.04)


@prop("command_tent", "camp")
def command_tent(k, rng):
    cb(k, (0, 0, 0.55), (2.6, 2.1, 1.1), "prop_tint_mid", bevel=0.08)
    cb(k, (0, 0, 1.55), (2.85, 2.35, 0.95), "prop_tint", bevel=0.06, taper=(0.3, 0.3))
    cb(k, (0, 0, 1.12), (2.9, 2.4, 0.14), "prop_tint_dark", bevel=0.2)  # the valance
    for x in (-0.95, -0.32, 0.32, 0.95):
        bx(k, (x, -1.21, 1.0), (0.14, 0.04, 0.18), "prop_gold_dark")
    bx(k, (0, -1.06, 0.45), (0.75, 0.04, 0.9), "prop_tint_deep")
    for sx in (-1, 1):
        pole(k, (sx * 0.5, -1.25, 0), (sx * 0.5, -1.25, 1.05), 0.08, "prop_plank_dark")
    pole(k, (0, 0, 1.9), (0, 0, 3.2), 0.1, "prop_plank_dark")
    cb(k, (0, 0, 3.24), (0.16, 0.16, 0.16), "prop_gold", bevel=0.3, rot=(0, 0, 45))
    bx(k, (0.38, 0, 2.9), (0.66, 0.05, 0.4), "prop_tint_dark")
    bx(k, (0.38, -0.03, 2.9), (0.2, 0.02, 0.16), "prop_gold")


@prop("tent_ruin", "camp")
def tent_ruin(k, rng):
    cb(k, (0, 0, 0.12), (1.5, 2.0, 0.24), "prop_tint_mid", bevel=0.15, rot=(0, 0, 8))
    cb(k, (0.25, -0.2, 0.32), (1.0, 1.3, 0.2), "prop_tint_dark", bevel=0.15, rot=(12, -10, 20))
    pole(k, (-0.5, 0.8, 0), (0.3, 0.9, 0.7), 0.09, "prop_plank_dark")
    pole(k, (0.6, -1.0, 0.05), (0.75, -1.05, 0.5), 0.09, "prop_char")
    cb(k, (-0.55, -0.7, 0.04), (0.5, 0.4, 0.08), "prop_ash", bevel=0.3)


# ------------------------------------------------------------------ banners
@prop("banner", "camp", sway=0.0)
def banner(k, rng):
    pole(k, (0, 0, 0), (0, 0, 3.0), 0.09, "prop_plank_dark")
    pole(k, (-0.1, 0, 2.7), (0.85, 0, 2.7), 0.07, "prop_plank_dark")
    cb(k, (0.38, 0, 2.05), (0.76, 0.06, 1.25), "prop_tint", bevel=0.1)
    bx(k, (0.38, -0.035, 2.15), (0.3, 0.02, 0.3), "prop_tint_dark")
    for x in (0.12, 0.38, 0.64):
        cb(k, (x, 0, 1.38), (0.14, 0.06, 0.12), "prop_tint_mid", bevel=0.2)
    cb(k, (0, 0, 3.06), (0.16, 0.16, 0.16), "prop_gold", bevel=0.3, rot=(0, 0, 45))
    cb(k, (0, 0, 0.08), (0.3, 0.3, 0.16), "prop_stone", bevel=0.25)


@prop("banner_pennant", "camp")
def banner_pennant(k, rng):
    pole(k, (0, 0, 0), (0, 0, 3.4), 0.08, "prop_plank_dark")
    for i in range(3):
        z = 3.25 - i * 0.28
        L = 1.2 - i * 0.12
        bx(k, (L / 2, 0, z), (L, 0.05, 0.26 - i * 0.04), ("prop_tint", "prop_tint_mid", "prop_tint")[i], taper=(1, 1))
    cb(k, (0, 0, 3.45), (0.14, 0.14, 0.14), "prop_gold", bevel=0.3, rot=(0, 0, 45))


@prop("banner_torn", "camp")
def banner_torn(k, rng):
    pole(k, (0, 0, 0), (0.25, 0, 2.4), 0.09, "prop_plank_dark")
    pole(k, (0.12, 0, 2.15), (0.85, 0, 2.2), 0.07, "prop_plank_dark")
    cb(k, (0.45, 0, 1.8), (0.7, 0.06, 0.7), "prop_tint_mid", bevel=0.1, rot=(0, 4, 0))
    cb(k, (0.3, 0, 1.3), (0.26, 0.06, 0.34), "prop_tint_dark", bevel=0.15)
    cb(k, (0.66, 0, 1.35), (0.18, 0.06, 0.26), "prop_tint_dark", bevel=0.15)
    cb(k, (0, 0, 0.06), (0.4, 0.3, 0.12), "prop_stone_dark", bevel=0.3)


# ------------------------------------------------------------------ supplies
def barrel_at(k, c, h=0.62, r=0.24, col="prop_plank", lie=False):
    c = Vector(c)
    if lie:
        a, b = c + Vector((-h / 2, 0, r)), c + Vector((h / 2, 0, r))
    else:
        a, b = c, c + Vector((0, 0, h))
    d = (b - a)
    k.cyl(a, a + d * 0.5, r * 0.9, r, sides=8, color=col, bone="root")
    k.cyl(a + d * 0.5, b, r, r * 0.9, sides=8, color=col, bone="root")
    for u in (0.16, 0.84):
        k.cyl(a + d * (u - 0.04), a + d * (u + 0.04), r * 1.02, r * 1.02, sides=8, color="prop_hoop", bone="root")
    k.cyl(b - d * 0.01, b + d * 0.005, r * 0.82, r * 0.82, sides=8, color="prop_plank_dark", bone="root")


@prop("barrel", "camp")
def barrel(k, rng):
    barrel_at(k, (0, 0, 0))


@prop("barrel_pile", "camp")
def barrel_pile(k, rng):
    barrel_at(k, (-0.27, 0, 0))
    barrel_at(k, (0.27, 0.05, 0))
    barrel_at(k, (0.05, 0.5, 0), lie=True)


def crate_at(k, c, s=0.55, col="prop_plank", dark="prop_plank_dark", rot=0.0):
    """A plank crate: a bevelled block with darker battens round its top and bottom and a cross brace on two faces."""
    c = Vector(c)
    cb(k, c + Vector((0, 0, s / 2)), (s, s, s), col, bevel=0.1, rot=(0, 0, rot))
    for z in (0.1, 0.9):
        cb(k, c + Vector((0, 0, s * z)), (s * 1.04, s * 1.04, s * 0.12), dark, bevel=0.15, rot=(0, 0, rot))
    a = math.radians(rot)
    fwd = Vector((math.sin(a), -math.cos(a), 0)) * (s * 0.52)
    side = Vector((math.cos(a), math.sin(a), 0)) * (s * 0.38)
    for f in (fwd, -fwd):
        pole(k, c + f - side + Vector((0, 0, s * 0.16)), c + f + side + Vector((0, 0, s * 0.84)), s * 0.1, dark)


@prop("crate", "camp")
def crate(k, rng):
    crate_at(k, (0, 0, 0))


@prop("crate_stack", "camp")
def crate_stack(k, rng):
    crate_at(k, (-0.3, 0, 0), rot=5)
    crate_at(k, (0.32, 0.02, 0), s=0.5, rot=-8)
    crate_at(k, (-0.2, 0.02, 0.55), s=0.45, rot=15)


def sack_at(k, c, rot=0.0, s=1.0):
    c = Vector(c)
    cb(k, c + Vector((0, 0, 0.18 * s)), (0.42 * s, 0.34 * s, 0.36 * s), "prop_sack", bevel=0.4, taper=(0.8, 0.8), rot=(0, 0, rot))
    cb(k, c + Vector((0, 0, 0.4 * s)), (0.12 * s, 0.12 * s, 0.1 * s), "prop_sack_dark", bevel=0.3)


@prop("sack", "camp")
def sack(k, rng):
    sack_at(k, (0, 0, 0))


@prop("sack_pile", "camp")
def sack_pile(k, rng):
    for p, r in (((-0.24, 0, 0), 10), ((0.22, 0.05, 0), -15), ((0.0, 0.3, 0), 30), ((-0.02, 0.1, 0.3), 80)):
        sack_at(k, p, r)


def wheel(k, c, axis, r=0.42, w=0.1):
    c, axis = Vector(c), Vector(axis).normalized()
    k.cyl(c - axis * w / 2, c + axis * w / 2, r, r, sides=8, color="prop_plank_dark", bone="root", twist=math.pi / 8)
    k.cyl(c - axis * (w / 2 + 0.02), c + axis * (w / 2 + 0.02), r * 0.25, r * 0.25, sides=6, color="prop_hoop", bone="root")


@prop("cart", "camp")
def cart(k, rng):
    cb(k, (0, 0.1, 0.72), (1.1, 1.6, 0.16), "prop_plank", bevel=0.15)
    for sx in (-1, 1):
        cb(k, (sx * 0.52, 0.1, 0.92), (0.1, 1.6, 0.3), "prop_plank_dark", bevel=0.15)
        wheel(k, (sx * 0.66, 0.2, 0.44), (1, 0, 0))
        pole(k, (sx * 0.3, -0.7, 0.72), (sx * 0.25, -1.35, 0.45), 0.08, "prop_plank_dark")
    cb(k, (0, 0.62, 0.72), (1.1, 0.1, 0.3), "prop_plank_dark", bevel=0.15)
    sack_at(k, (-0.2, 0.3, 0.8))
    barrel_at(k, (0.25, -0.1, 0.8), h=0.45, r=0.18)


@prop("cart_wreck", "camp")
def cart_wreck(k, rng):
    cb(k, (0, 0, 0.32), (1.1, 1.6, 0.16), "prop_plank", bevel=0.15, rot=(0, 28, 10))
    cb(k, (-0.38, 0.1, 0.55), (0.1, 1.5, 0.3), "prop_plank_dark", bevel=0.15, rot=(0, 28, 10))
    wheel(k, (0.75, -0.4, 0.06), (0, 0, 1))
    wheel(k, (-0.6, 0.35, 0.44), (1, 0.15, 0))
    pole(k, (0.3, 0.8, 0.05), (0.6, 1.3, 0.05), 0.08, "prop_plank_dark")


# ------------------------------------------------------------------ fortifications
def stake(k, base, h, w, lean, col="prop_plank"):
    base = Vector(base)
    top = base + Vector((0, -lean, h))
    k.beam(base, top - (top - base).normalized() * 0.2, w, w, col, "root")
    k.beam(top - (top - base).normalized() * 0.21, top, w, w, "prop_dead_wood", "root", taper=(0.15, 0.15))


@prop("stakes", "camp")
def stakes(k, rng):
    pole(k, (-0.95, 0.2, 0.25), (0.95, 0.2, 0.25), 0.12, "prop_plank_dark")
    for i in range(5):
        x = -0.8 + i * 0.4
        stake(k, (x, 0.25, 0), 1.15, 0.12, 0.55)
        stake(k, (x + 0.2, 0.15, 0), 1.0, 0.11, -0.5)


@prop("palisade", "camp")
def palisade(k, rng):
    for i in range(9):
        x = -1.35 + i * 0.34
        h = 1.5 + rng.uniform(-0.08, 0.12)
        cb(k, (x, 0, (h - 0.2) / 2), (0.3, 0.24, h - 0.2), ("prop_plank", "prop_bark")[i % 2], bevel=0.15)
        bx(k, (x, 0, h - 0.1), (0.3, 0.24, 0.2), "prop_dead_wood", taper=(0.15, 0.15))
    for z in (0.35, 1.05):
        pole(k, (-1.5, -0.15, z), (1.5, -0.15, z), 0.1, "prop_plank_dark")


@prop("fence", "camp")
def fence(k, rng):
    for x in (-1.05, 0.0, 1.05):
        cb(k, (x, 0, 0.38), (0.12, 0.12, 0.76), "prop_plank_dark", bevel=0.15)
    for z in (0.3, 0.6):
        pole(k, (-1.12, 0, z), (1.12, 0, z + rng.uniform(-0.04, 0.04)), 0.08, "prop_plank")


# ------------------------------------------------------------------ fires (emissive blocks)
def stones_ring(k, r, n, s, rng):
    for i in range(n):
        a = 2 * math.pi * i / n
        cb(k, (math.cos(a) * r, math.sin(a) * r, s * 0.4), (s, s * 0.85, s * 0.8), ("prop_stone", "prop_stone_dark")[i % 2], bevel=0.3,
           rot=(0, 0, math.degrees(a) + rng.uniform(-15, 15)))


@prop("campfire", "fire")
def campfire(k, rng):
    stones_ring(k, 0.42, 8, 0.2, rng)
    for a in (20, 110):
        a = math.radians(a)
        d = Vector((math.cos(a), math.sin(a), 0)) * 0.35
        pole(k, -d + Vector((0, 0, 0.08)), d + Vector((0, 0, 0.12)), 0.11, ("prop_bark", "prop_bark_dark")[a > 1])
    cb(k, (0, 0, 0.03), (0.5, 0.5, 0.06), "prop_ash", bevel=0.3)
    fire_blocks(k, (0, 0, 0.1), 0.55, rng)


@prop("fire_big", "fire")
def fire_big(k, rng):
    stones_ring(k, 0.75, 10, 0.26, rng)
    for i in range(5):
        a = math.radians(36 * i + 10)
        d = Vector((math.cos(a), math.sin(a), 0)) * 0.6
        pole(k, -d + Vector((0, 0, 0.1 + 0.08 * (i % 2))), d + Vector((0, 0, 0.18)), 0.14, ("prop_bark", "prop_bark_dark", "prop_char")[i % 3])
    cb(k, (0, 0, 0.04), (0.9, 0.9, 0.08), "prop_ash", bevel=0.3)
    fire_blocks(k, (0, 0, 0.15), 1.1, rng, n=5)


@prop("brazier", "fire")
def brazier(k, rng):
    for a in (45, 165, 285):
        a = math.radians(a)
        pole(k, (math.cos(a) * 0.3, math.sin(a) * 0.3, 0), (math.cos(a) * 0.18, math.sin(a) * 0.18, 0.85), 0.07, "prop_hoop")
    cb(k, (0, 0, 0.95), (0.62, 0.62, 0.3), "prop_rust", bevel=0.2, taper=(1.2, 1.2), rot=(0, 0, 45))
    cb(k, (0, 0, 1.1), (0.5, 0.5, 0.06), "prop_char", bevel=0.2, rot=(0, 0, 45))
    fire_blocks(k, (0, 0, 1.1), 0.42, rng)


@prop("torch_post", "fire")
def torch_post(k, rng):
    cb(k, (0, 0, 0.9), (0.12, 0.12, 1.8), "prop_plank_dark", bevel=0.2)
    cb(k, (0, 0, 1.85), (0.2, 0.2, 0.18), "prop_hoop", bevel=0.25)
    cb(k, (0, 0, 0.06), (0.28, 0.28, 0.12), "prop_stone", bevel=0.3)
    fire_blocks(k, (0, 0, 1.93), 0.26, rng, n=3)


# ------------------------------------------------------------------ battle debris
@prop("sword_stuck", "debris")
def sword_stuck(k, rng):
    t = 10
    bx(k, (0, 0, 0.35), (0.08, 0.03, 0.7), "prop_steel", rot=(0, t, 0))
    bx(k, (0.13, 0, 0.71), (0.3, 0.07, 0.06), "prop_brass", rot=(0, t, 0))
    bx(k, (0.15, 0, 0.82), (0.05, 0.05, 0.18), "prop_bark_dark", rot=(0, t, 0))
    cb(k, (0.17, 0, 0.94), (0.08, 0.08, 0.07), "prop_brass", bevel=0.3)


@prop("spear_stuck", "debris")
def spear_stuck(k, rng):
    pole(k, (0, 0, -0.05), (0.35, 0, 1.6), 0.05, "prop_plank")
    k.beam((0.35, 0, 1.6), (0.41, 0, 1.88), 0.09, 0.03, "prop_steel", "root", taper=(0.1, 1))


@prop("arrows", "debris")
def arrows(k, rng):
    for i in range(5):
        a = rng.uniform(0, 6.28)
        p = Vector((math.cos(a) * rng.uniform(0, 0.22), math.sin(a) * rng.uniform(0, 0.22), -0.03))
        top = p + Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0.5))
        pole(k, p, top, 0.035, "prop_plank")
        k.beam(top - (top - p).normalized() * 0.12, top, 0.09, 0.02, "prop_flower_white", "root")


@prop("helmet", "debris")
def helmet(k, rng):
    cb(k, (0, 0, 0.14), (0.32, 0.34, 0.26), "prop_steel", bevel=0.35, rot=(18, 0, 30))
    cb(k, (0, 0, 0.03), (0.38, 0.4, 0.06), "prop_steel_dark", bevel=0.3, rot=(18, 0, 30))
    cb(k, (0.0, 0.02, 0.3), (0.06, 0.2, 0.08), "prop_tint", bevel=0.3, rot=(18, 0, 30))


@prop("shield_down", "debris", shadow=False)
def shield_down(k, rng):
    k.cyl((0, 0, 0), (0, 0, 0.07), 0.38, 0.38, sides=8, color="prop_tint", bone="root", twist=math.pi / 8)
    k.cyl((0, 0, 0.06), (0, 0, 0.09), 0.38, 0.33, sides=8, color="prop_tint_dark", bone="root", twist=math.pi / 8)
    cb(k, (0, 0, 0.12), (0.16, 0.16, 0.08), "prop_brass", bevel=0.35, rot=(0, 0, 22))


@prop("bones", "debris", shadow=False)
def bones(k, rng):
    for i in range(4):
        a = rng.uniform(0, 3.14)
        c = Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.25, 0.25), 0.04))
        d = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.15, 0.25)
        pole(k, c - d, c + d, 0.05, "prop_bone")
        for e in (c - d, c + d):
            cb(k, e, (0.09, 0.09, 0.08), "prop_bone_dark", bevel=0.35)


def skull_at(k, c, rot=0.0):
    c = Vector(c)
    cb(k, c + Vector((0, 0, 0.1)), (0.2, 0.22, 0.18), "prop_bone", bevel=0.35, rot=(0, 0, rot))
    cb(k, c + Vector((0, -0.04, 0.03)), (0.14, 0.12, 0.07), "prop_bone_dark", bevel=0.3, rot=(0, 0, rot))
    for s in (-1, 1):
        bx(k, c + Vector((s * 0.045, -0.105, 0.11)), (0.05, 0.02, 0.05), "prop_char")


@prop("skull", "debris", shadow=False)
def skull(k, rng):
    skull_at(k, (0, 0, 0), 15)


@prop("skeleton", "debris", shadow=False)
def skeleton(k, rng):
    skull_at(k, (0, 0.8, 0))
    pole(k, (0, 0.65, 0.05), (0, -0.05, 0.05), 0.06, "prop_bone")
    for i in range(3):
        bx(k, (0, 0.45 - i * 0.12, 0.06), (0.3, 0.04, 0.04), "prop_bone_dark")
    for s in (-1, 1):
        pole(k, (s * 0.15, 0.5, 0.04), (s * 0.4, 0.15, 0.04), 0.05, "prop_bone")
        pole(k, (s * 0.1, -0.05, 0.04), (s * 0.2, -0.75, 0.04), 0.06, "prop_bone")
    cb(k, (0, -0.05, 0.05), (0.26, 0.12, 0.08), "prop_bone_dark", bevel=0.3)


@prop("cannonballs", "debris")
def cannonballs(k, rng):
    for p in ((-0.14, 0, 0.13), (0.14, 0, 0.13), (0, 0.24, 0.13), (0, 0.08, 0.34)):
        cb(k, p, (0.26, 0.26, 0.26), "prop_hoop", bevel=0.45, rot=(0, 0, rng.uniform(0, 45)))


@prop("cannon_wreck", "debris")
def cannon_wreck(k, rng):
    k.cyl((-0.6, 0, 0.2), (0.7, 0.1, 0.2), 0.2, 0.15, sides=8, color="prop_hoop", bone="root")
    k.cyl((-0.7, 0, 0.2), (-0.6, 0, 0.2), 0.24, 0.24, sides=8, color="prop_steel_dark", bone="root")
    cb(k, (-0.15, -0.25, 0.1), (0.9, 0.2, 0.2), "prop_plank_dark", bevel=0.15, rot=(0, 0, 10))
    wheel(k, (0.3, 0.55, 0.06), (0, 0, 1))


# ------------------------------------------------------------------ the world wars
@prop("sandbags", "modern")
def sandbags(k, rng):
    for row, (n, z, off) in enumerate(((5, 0.11, 0.0), (4, 0.32, 0.2))):
        for i in range(n):
            x = -0.8 + off + i * 0.4
            cb(k, (x, 0, z), (0.4, 0.32, 0.22), ("prop_sandbag", "prop_sandbag_dark")[(i + row) % 2], bevel=0.4, rot=(0, 0, rng.uniform(-6, 6)))


@prop("barbed_wire", "modern")
def barbed_wire(k, rng):
    for x in (-1.3, 0.0, 1.3):
        cb(k, (x, 0, 0.35), (0.09, 0.09, 0.7), "prop_plank_dark", bevel=0.2)
    for j, z in enumerate((0.2, 0.42, 0.62)):
        pts = [Vector((-1.35 + 0.27 * i, 0.06 * (1 if (i + j) % 2 else -1), z + (0.05 if i % 2 else 0))) for i in range(11)]
        for a, b in zip(pts, pts[1:]):
            pole(k, a, b, 0.025, "prop_steel_dark")


@prop("shell_crate", "modern")
def shell_crate(k, rng):
    cb(k, (0, 0, 0.18), (0.95, 0.55, 0.36), "prop_olive", bevel=0.12)
    bx(k, (0, -0.28, 0.2), (0.5, 0.02, 0.12), "prop_sandbag")
    for i in range(3):
        x = -0.25 + i * 0.25
        k.cyl((x, 0.05, 0.36), (x, 0.05, 0.6), 0.07, 0.07, sides=6, color="prop_brass", bone="root")
        cb(k, (x, 0.05, 0.64), (0.1, 0.1, 0.1), "prop_steel_dark", bevel=0.3, taper=(0.4, 0.4))


@prop("tank_trap", "modern")
def tank_trap(k, rng):
    for rot in ((0, 55, 0), (55, 0, 90), (-55, 0, 45)):
        cb(k, (0, 0, 0.42), (0.14, 0.14, 1.15), "prop_steel_dark", bevel=0.1, rot=rot)


@prop("helmet_modern", "modern", shadow=False)
def helmet_modern(k, rng):
    cb(k, (0, 0, 0.1), (0.4, 0.44, 0.18), "prop_olive", bevel=0.45, rot=(0, 0, 20))
    cb(k, (0, 0, 0.02), (0.48, 0.5, 0.04), "prop_olive_dark", bevel=0.3, rot=(0, 0, 20))


@prop("drum", "modern")
def drum(k, rng):
    barrel_at(k, (0, 0, 0), h=0.75, r=0.25, col="prop_olive")


@prop("bunker", "modern")
def bunker(k, rng):
    cb(k, (0, 0, 0.38), (2.0, 1.7, 0.76), "prop_concrete", bevel=0.1, taper=(0.9, 0.9))
    bx(k, (0, -0.8, 0.5), (1.1, 0.1, 0.12), "prop_char")
    cb(k, (0, 0, 0.8), (1.6, 1.3, 0.1), "prop_stone_dark", bevel=0.2)
    for i in range(4):
        cb(k, (-0.6 + i * 0.4, -0.98, 0.11), (0.38, 0.28, 0.22), "prop_sandbag", bevel=0.4)


# ------------------------------------------------------------------ the future
@prop("pylon", "future")
def pylon(k, rng):
    cb(k, (0, 0, 0.15), (0.9, 0.9, 0.3), "prop_scifi_dark", bevel=0.2)
    cb(k, (0, 0, 1.7), (0.45, 0.45, 2.8), "prop_scifi", bevel=0.15, taper=(0.6, 0.6))
    for z in (1.0, 1.8, 2.6):
        cb(k, (0, 0, z), (0.4 - z * 0.05, 0.4 - z * 0.05, 0.12), "glow_cyan", bevel=0.2)
    cb(k, (0, 0, 3.2), (0.2, 0.2, 0.2), "glow_cyan", bevel=0.3, rot=(45, 0, 45))


@prop("scifi_crate", "future")
def scifi_crate(k, rng):
    cb(k, (0, 0, 0.3), (0.8, 0.55, 0.6), "prop_scifi", bevel=0.18)
    bx(k, (0, -0.28, 0.3), (0.5, 0.02, 0.06), "glow_cyan")
    cb(k, (0, 0, 0.62), (0.6, 0.4, 0.06), "prop_scifi_dark", bevel=0.2)


@prop("barrier", "future")
def barrier(k, rng):
    cb(k, (0, 0, 0.55), (1.7, 0.3, 0.9), "prop_scifi", bevel=0.15)
    bx(k, (0, -0.16, 0.75), (1.3, 0.02, 0.08), "glow_cyan")
    for s in (-1, 1):
        cb(k, (s * 0.7, 0, 0.08), (0.3, 0.6, 0.16), "prop_scifi_dark", bevel=0.2)


@prop("drone_wreck", "future")
def drone_wreck(k, rng):
    cb(k, (0, 0, 0.14), (0.7, 0.55, 0.26), "prop_scifi_dark", bevel=0.25, rot=(8, -6, 20))
    for i, a in enumerate((40, 140, 220, 320)):
        a = math.radians(a)
        p = Vector((math.cos(a) * 0.7, math.sin(a) * 0.7, 0.06))
        pole(k, (0, 0, 0.12), p, 0.07, "prop_scifi")
        if i % 2 == 0:
            cb(k, p, (0.36, 0.36, 0.04), "prop_steel_dark", bevel=0.3, rot=(0, 0, 30))
    cb(k, (0.1, -0.1, 0.27), (0.12, 0.12, 0.06), "glow_red", bevel=0.3)


@prop("scrap", "future", shadow=False)
def scrap(k, rng):
    for i in range(4):
        cb(k, (rng.uniform(-0.3, 0.3), rng.uniform(-0.25, 0.25), 0.03), (rng.uniform(0.15, 0.35), rng.uniform(0.1, 0.25), 0.05),
           ("prop_scifi", "prop_steel_dark", "prop_rust")[i % 3], bevel=0.2, rot=(0, 0, rng.uniform(0, 90)))


# ------------------------------------------------------------------ fortifications (the battlefield scenarios)
# Walls run along x, their faces toward -y (the camera's side in the game). prop_tint* stone takes the era's colour
# (grey stone, mud brick, sandstone, concrete).
STONE = ("prop_tint", "prop_tint_mid", "prop_tint_dark", "prop_tint_deep")


def courses(k, rng, x0, x1, z0, z1, depth, rows, y=0.0):
    """A run of stone courses between x0 and x1 (z0 to z1 high): each row of blocks offset by half a block, the shades
    alternating, every block a touch out of line (hand-laid)."""
    th = (z1 - z0) / rows
    for r in range(rows):
        z = z0 + th * (r + 0.5)
        n = max(1, round((x1 - x0) / 0.62))
        bw = (x1 - x0) / n
        off = 0.5 * bw if r % 2 else 0.0
        x = x0 - off
        i = 0
        while x < x1 - 0.05:
            a = max(x, x0)
            b = min(x + bw, x1)
            if b - a > 0.08:
                cb(k, ((a + b) / 2, y + rng.uniform(-0.03, 0.03), z), (b - a - 0.03, depth, th - 0.03),
                   STONE[(r + i) % 2] if rng.random() > 0.15 else STONE[2], bevel=0.12)
            x += bw
            i += 1


@prop("wall_stone", "camp", seed=7001)
def wall_stone(k, rng):
    # a curtain wall: a battered plinth, coursed stone, a walkway lip and merlons
    cb(k, (0, 0, 0.18), (3.1, 0.95, 0.36), STONE[2], bevel=0.12)
    courses(k, rng, -1.5, 1.5, 0.34, 1.72, 0.74, 4)
    cb(k, (0, 0, 1.79), (3.08, 0.86, 0.14), STONE[1], bevel=0.15)
    for i in range(5):
        x = -1.24 + i * 0.62
        cb(k, (x, -0.24, 2.04), (0.4, 0.34, 0.38), STONE[i % 2], bevel=0.16)
    cb(k, (0, 0.22, 1.96), (3.0, 0.3, 0.2), STONE[2], bevel=0.15)


@prop("wall_tower", "camp", seed=7002)
def wall_tower(k, rng):
    # a square tower: a plinth, coursed walls (tapering a little), an arrow slit, a corbelled crown with merlons
    cb(k, (0, 0, 0.2), (2.2, 2.2, 0.4), STONE[2], bevel=0.12)
    for r in range(6):
        z = 0.4 + 0.42 * (r + 0.5)
        s = 2.0 - r * 0.03
        cb(k, (rng.uniform(-0.02, 0.02), 0, z), (s, s, 0.4), STONE[r % 2], bevel=0.12, rot=(0, 0, rng.uniform(-1.5, 1.5)))
    bx(k, (0, -0.95, 1.9), (0.14, 0.1, 0.6), "prop_char")
    bx(k, (0.5, -0.95, 1.1), (0.12, 0.1, 0.4), "prop_char")
    cb(k, (0, 0, 3.0), (2.3, 2.3, 0.2), STONE[1], bevel=0.15)
    for side in range(4):
        for i in range(3):
            t = -0.78 + i * 0.78
            x, y = ((t, -0.98), (0.98, t), (t, 0.98), (-0.98, t))[side]
            cb(k, (x, y, 3.3), (0.42, 0.42, 0.42), STONE[(side + i) % 2], bevel=0.16)
    cb(k, (0, 0, 3.12), (1.7, 1.7, 0.08), STONE[3], bevel=0.1)


@prop("ruin_wall", "camp", seed=7003)
def ruin_wall(k, rng):
    # a broken house wall: coursed brick or concrete with a stepped, shattered top, a window hole, rebar and rubble
    cb(k, (0, 0, 0.12), (3.0, 0.62, 0.24), STONE[2], bevel=0.12)
    tops = [2.3, 2.6, 2.0, 1.4, 1.75, 0.9]
    for i, top in enumerate(tops):
        x0 = -1.45 + i * 0.48
        rows = max(1, int(top / 0.36))
        for r in range(rows):
            z = 0.24 + 0.36 * (r + 0.5)
            if i in (2, 3) and 0.9 < z < 1.75:
                continue  # the window
            cb(k, (x0 + 0.24 + (0.05 if r % 2 else -0.05), rng.uniform(-0.02, 0.02), z), (0.46, 0.44, 0.33),
               STONE[(r + i) % 2] if rng.random() > 0.2 else STONE[2], bevel=0.12)
    bx(k, (-0.25, 0, 1.8), (1.05, 0.5, 0.1), STONE[3])  # the lintel over the window
    for x, h in ((0.35, 0.5), (1.1, 0.45)):
        pole(k, (x, 0, 1.6), (x + 0.12, -0.05, 1.6 + h), 0.05, "prop_rust")
    for i in range(6):
        a = rng.uniform(-1.4, 1.4)
        cb(k, (a, rng.uniform(-0.55, -0.35), 0.1), (rng.uniform(0.25, 0.45), 0.3, rng.uniform(0.12, 0.22)), STONE[i % 3],
           bevel=0.2, rot=(rng.uniform(-15, 15), 0, rng.uniform(0, 60)))


@prop("ruin_corner", "camp", seed=7004)
def ruin_corner(k, rng):
    # the corner of a gutted building: two broken walls meeting, a floor slab hanging off them, rubble at their feet
    for leg in range(2):
        for i in range(4):
            top = (3.0, 2.4, 1.6, 0.9)[i]
            for r in range(max(1, int(top / 0.38))):
                z = 0.38 * (r + 0.5)
                if i == 1 and 0.9 < z < 1.9:
                    continue  # a window in each wall
                along = -0.9 + i * 0.5
                c = (along, -0.9, z) if leg == 0 else (-0.9, along, z)
                sz = (0.48, 0.36, 0.35) if leg == 0 else (0.36, 0.48, 0.35)
                cb(k, c, sz, STONE[(r + i + leg) % 2] if rng.random() > 0.2 else STONE[2], bevel=0.12)
    cb(k, (-0.45, -0.45, 2.1), (1.1, 1.1, 0.16), STONE[3], bevel=0.15, rot=(8, -6, 0))
    for i in range(7):
        cb(k, (rng.uniform(-0.5, 0.9), rng.uniform(-0.5, 0.9), 0.1), (rng.uniform(0.25, 0.5), rng.uniform(0.25, 0.4),
           rng.uniform(0.12, 0.25)), STONE[i % 3], bevel=0.2, rot=(rng.uniform(-15, 15), 0, rng.uniform(0, 80)))


@prop("gabions", "camp", seed=7005)
def gabions(k, rng):
    # a gunpowder-age battery's earthwork: wicker baskets filled with earth, in a row, planks laid across them
    for i in range(4):
        x = -1.05 + i * 0.7
        k.cyl((x, 0, 0), (x, 0, 0.82), 0.33, 0.31, sides=8, color="prop_plank" if i % 2 else "prop_dead_wood", bone="root")
        for z in (0.22, 0.52):
            k.cyl((x, 0, z), (x, 0, z + 0.07), 0.345, 0.345, sides=8, color="prop_plank_dark", bone="root")
        cb(k, (x, 0, 0.86), (0.5, 0.5, 0.12), "prop_mud", bevel=0.35)
    pole(k, (-1.45, 0.05, 0.95), (1.45, 0.05, 0.95), 0.1, "prop_plank_dark")


@prop("energy_wall", "future", seed=7006)
def energy_wall(k, rng):
    # a force fence: two emitter posts and the glowing bars between them
    for s in (-1, 1):
        cb(k, (s * 1.4, 0, 0.1), (0.5, 0.6, 0.2), "prop_scifi_dark", bevel=0.2)
        cb(k, (s * 1.4, 0, 1.05), (0.28, 0.32, 1.9), "prop_scifi", bevel=0.15, taper=(0.8, 0.8))
        cb(k, (s * 1.4, 0, 2.05), (0.34, 0.34, 0.12), "glow_cyan", bevel=0.25)
    for z in (0.45, 0.95, 1.45, 1.85):
        bx(k, (0, 0, z), (2.6, 0.05, 0.07), "glow_cyan")
    bx(k, (0, 0, 0.1), (2.5, 0.3, 0.1), "prop_scifi_dark")


@prop("boat", "camp", seed=7007)
def boat(k, rng):
    # a beached longboat: a keel, sloped strakes, raised stem and stern posts, benches and shipped oars
    # the hull in three stepped strakes, narrowing to the keel and the two ends
    cb(k, (0, 0, 0.14), (0.55, 2.9, 0.26), "prop_plank_dark", bevel=0.3, taper=(1.5, 1.1))
    cb(k, (0, 0, 0.36), (0.95, 3.3, 0.22), "prop_plank", bevel=0.3, taper=(1.15, 1.05))
    cb(k, (0, 0, 0.55), (1.15, 3.55, 0.18), "prop_plank_dark", bevel=0.3)
    cb(k, (0, 0, 0.62), (0.85, 3.0, 0.04), "prop_char", bevel=0.3)
    for e in (-1, 1):
        k.beam((0, e * 1.6, 0.4), (0, e * 2.0, 1.2), 0.16, 0.16, "prop_plank_dark", "root", taper=(0.6, 0.6))
    for y in (-0.8, 0.0, 0.8):
        bx(k, (0, y, 0.55), (1.0, 0.16, 0.06), "prop_plank")
    for y in (-0.5, 0.4):
        pole(k, (-1.1, y, 0.6), (1.1, y + 0.3, 0.62), 0.05, "prop_plank_dark")
    k.beam((0, 0.2, 0.5), (0, 0.2, 2.2), 0.1, 0.1, "prop_plank_dark", "root")
    cb(k, (0, 0.25, 1.75), (1.1, 0.06, 0.9), "prop_canvas", bevel=0.1)


@prop("landing_craft", "modern", seed=7008)
def landing_craft(k, rng):
    # a landing craft run up the beach: a boxy steel hull, its bow ramp down on the sand, the wheelhouse aft
    cb(k, (0, 0.35, 0.45), (1.9, 2.8, 0.9), "prop_olive", bevel=0.1)
    cb(k, (0, 0.35, 0.92), (1.95, 2.85, 0.1), "prop_olive_dark", bevel=0.15)
    bx(k, (0, 0.35, 0.86), (1.5, 2.4, 0.04), "prop_steel_dark")
    cb(k, (0, -1.6, 0.25), (1.7, 1.2, 0.1), "prop_olive_dark", bevel=0.1, rot=(-22, 0, 0))
    for x in (-0.5, 0.0, 0.5):
        bx(k, (x, -1.6, 0.31), (0.06, 1.0, 0.03), "prop_steel_dark", rot=(-22, 0, 0))
    cb(k, (0.45, 1.45, 1.25), (0.7, 0.6, 0.6), "prop_olive", bevel=0.15)
    bx(k, (0.45, 1.14, 1.35), (0.5, 0.04, 0.14), "prop_char")
    cb(k, (-0.5, 1.5, 1.05), (0.3, 0.3, 0.2), "prop_steel_dark", bevel=0.2)


# ------------------------------------------------------------------ ground marks (flat, faceted octagons)
def mark(k, rng, r, cols, n=3, sq=(1, 1)):
    for i, col in enumerate(cols):
        rr = r * (1.0 - 0.32 * i)
        disc(k, (rng.uniform(-0.1, 0.1) * r, rng.uniform(-0.1, 0.1) * r, 0), rr, col, sides=8, z=0.004 + 0.003 * i, squash=sq)


@prop("crater", "decal", flat=True)
def crater(k, rng):
    mark(k, rng, 1.05, ("prop_mud", "prop_scorch_mid", "prop_scorch"))


@prop("scorch", "decal", flat=True)
def scorch(k, rng):
    mark(k, rng, 0.95, ("prop_scorch_mid", "prop_scorch"))


@prop("mud", "decal", flat=True)
def mud(k, rng):
    mark(k, rng, 0.8, ("prop_mud", "prop_mud_dark"), sq=(1.8, 1.0))


@prop("puddle", "decal", flat=True)
def puddle(k, rng):
    mark(k, rng, 0.8, ("prop_water", "prop_water_light"), sq=(1.8, 1.1))


@prop("snow_patch", "decal", flat=True)
def snow_patch(k, rng):
    mark(k, rng, 1.0, ("prop_snow_shade", "prop_snow"), sq=(1.4, 1.0))
