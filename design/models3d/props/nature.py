"""Nature props in the unit kit's language: chamfered blocks and square posts, toy-like thick proportions, the kit's
muted earthy palette. Trees are square trunks under voxel-cluster canopies (pines: stacked square tiers), bushes are
bevelled cube clusters, rocks and cliffs are stacked bevelled blocks, grass is a few thick blocky blades.
Sizes in world units: a soldier stands about 1.2 tall in the game."""
import math

from mathutils import Vector

from props.lib import prop, cb, bx, pole, cluster, rnd  # noqa: F401

TINT3 = ("prop_tint", "prop_tint_mid", "prop_tint_dark")


# ------------------------------------------------------------------ trees
def trunk_sq(k, rng, h, w, col, dark, lean=(0.0, 0.0), root=True):
    """A square, slightly tapered trunk in two blocks (lower one wider), a root block at its foot."""
    lx, ly = lean
    cb(k, (0, 0, h * 0.28), (w, w, h * 0.56), col, bevel=0.18, taper=(0.9, 0.9), rot=(0, 0, rng.uniform(-8, 8)))
    cb(k, (lx * 0.5, ly * 0.5, h * 0.75), (w * 0.82, w * 0.82, h * 0.5), col, bevel=0.18, taper=(0.85, 0.85),
       rot=(ly * 20, -lx * 20, rng.uniform(-8, 8)))
    if root:
        cb(k, (0, 0, 0.08), (w * 1.45, w * 1.45, 0.16), dark, bevel=0.25, rot=(0, 0, 45))


def branch(k, a, b, w, col):
    pole(k, a, b, w, col)


def leafy(k, rng, h, w, canopy, cols, bark=("prop_bark", "prop_bark_dark"), n=3, lean=(0.0, 0.0)):
    trunk_sq(k, rng, h, w, bark[0], bark[1], lean)
    cx, cy = lean
    for s in (-1, 1):
        branch(k, (0, 0, h * 0.7), (s * canopy[0] * 0.3 + cx, rng.uniform(-0.1, 0.1), h * 0.95), w * 0.45, bark[0])
    cluster(k, (cx, cy, h + canopy[2] * 0.35), canopy, cols, rng, n=n)


@prop("oak_a", "tree", sway=0.25)
def oak_a(k, rng):
    leafy(k, rng, 1.6, 0.34, (1.7, 1.6, 1.15), ("prop_leaf", "prop_leaf_dark", "prop_leaf_light", "prop_leaf_dark"), n=4)


@prop("oak_b", "tree", sway=0.25, seed=77)
def oak_b(k, rng):
    leafy(k, rng, 1.9, 0.38, (2.0, 1.85, 1.3), ("prop_leaf_dark", "prop_leaf", "prop_leaf_light"), n=4, lean=(0.12, 0.0))


@prop("oak_autumn", "tree", sway=0.25)
def oak_autumn(k, rng):
    leafy(k, rng, 1.6, 0.34, (1.7, 1.6, 1.1), ("prop_autumn", "prop_autumn_dark", "prop_dry", "prop_autumn"), n=4)


def birch(k, rng, h):
    cb(k, (0, 0, h * 0.5), (0.2, 0.2, h), "prop_birch_bark", bevel=0.2, taper=(0.8, 0.8))
    for i in range(4):
        z = h * (0.15 + 0.2 * i) + rng.uniform(-0.05, 0.05)
        bx(k, (rng.choice((-0.1, 0.1)), 0, z), (0.03, 0.21, 0.06), "prop_birch_mark")
    for i, (z, s) in enumerate(((h * 0.78, 0.95), (h * 1.02, 0.8), (h * 1.22, 0.55))):
        cb(k, (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), z), (s, s * 0.9, 0.62), ("prop_birch_leaf", "prop_birch_leaf_dark")[i % 2],
           bevel=0.3, rot=(0, 0, rng.uniform(0, 45)))


@prop("birch_a", "tree", sway=0.35)
def birch_a(k, rng):
    birch(k, rng, 2.6)


@prop("birch_b", "tree", sway=0.35, seed=901)
def birch_b(k, rng):
    birch(k, rng, 2.9)


@prop("cypress", "tree", sway=0.15)
def cypress(k, rng):
    cb(k, (0, 0, 0.25), (0.22, 0.22, 0.5), "prop_bark", bevel=0.2)
    for i, (z, w, h) in enumerate(((0.95, 0.72, 1.1), (1.85, 0.6, 1.0), (2.65, 0.44, 0.8), (3.2, 0.26, 0.45))):
        cb(k, (0, 0, z), (w, w, h), ("prop_cypress", "prop_pine_dark")[i % 2], bevel=0.3, taper=(0.85, 0.85), rot=(0, 0, i * 20))


@prop("willow", "tree", sway=0.4)
def willow(k, rng):
    trunk_sq(k, rng, 1.4, 0.36, "prop_bark", "prop_bark_dark")
    cb(k, (0, 0, 1.75), (1.9, 1.8, 0.75), "prop_willow", bevel=0.3)
    cb(k, (0.1, -0.1, 2.15), (1.2, 1.2, 0.5), "prop_willow_dark", bevel=0.3, rot=(0, 0, 20))
    for i in range(10):
        a = 2 * math.pi * i / 10 + rng.uniform(-0.2, 0.2)
        r = rng.uniform(0.75, 0.9)
        h = rng.uniform(0.7, 1.1)
        bx(k, (math.cos(a) * r, math.sin(a) * r * 0.95, 1.55 - h / 2), (0.16, 0.16, h), ("prop_willow_dark", "prop_willow")[i % 2],
           rot=(0, 0, math.degrees(a)))


@prop("acacia", "tree", sway=0.2)
def acacia(k, rng):
    cb(k, (0, 0, 0.5), (0.26, 0.26, 1.0), "prop_bark", bevel=0.2)
    for s in (-1, 1):
        pole(k, (0, 0, 0.9), (s * 0.7, rng.uniform(-0.15, 0.15), 1.75), 0.16, "prop_bark")
    cb(k, (0, 0, 1.95), (2.8, 2.1, 0.32), "prop_acacia", bevel=0.35)
    cb(k, (0.35, 0.2, 2.2), (1.6, 1.3, 0.26), "prop_acacia_dark", bevel=0.35, rot=(0, 0, 15))


def pine(k, rng, h, snow=False):
    cb(k, (0, 0, 0.3), (0.28, 0.28, 0.6), "prop_bark", bevel=0.2)
    tiers = 4 if h > 3.6 else 3
    w = 1.9
    z = 0.45
    for i in range(tiers):
        th = (h - 0.45) / tiers * 1.15
        cb(k, (0, 0, z + th / 2), (w, w, th), ("prop_pine", "prop_pine_dark")[i % 2], bevel=0.2, taper=(0.45, 0.45),
           rot=(0, 0, 45 * (i % 2) + rng.uniform(-6, 6)))
        if snow:
            cb(k, (0, 0, z + th * 0.95), (w * 0.5, w * 0.5, th * 0.16), "prop_snow", bevel=0.3, rot=(0, 0, 45 * (i % 2)))
            cb(k, (0, 0, z + th * 0.12), (w * 0.95, w * 0.95, th * 0.12), "prop_snow_shade", bevel=0.3, taper=(0.9, 0.9),
               rot=(0, 0, 45 * (i % 2)))
        z += th * 0.72
        w *= 0.72
    cb(k, (0, 0, z + 0.2), (0.26, 0.26, 0.4), "prop_snow" if snow else "prop_pine", bevel=0.25, taper=(0.4, 0.4))


@prop("pine_a", "tree", sway=0.12)
def pine_a(k, rng):
    pine(k, rng, 3.3)


@prop("pine_b", "tree", sway=0.12, seed=444)
def pine_b(k, rng):
    pine(k, rng, 4.2)


@prop("pine_snow_a", "tree", sway=0.08)
def pine_snow_a(k, rng):
    pine(k, rng, 3.3, snow=True)


@prop("pine_snow_b", "tree", sway=0.08, seed=31)
def pine_snow_b(k, rng):
    pine(k, rng, 4.1, snow=True)


def dead(k, rng, h, col, dark, snow=False):
    trunk_sq(k, rng, h, 0.3, col, dark)
    for i, (z, a, L) in enumerate(((0.55, 30, 0.8), (0.72, 200, 0.7), (0.88, 110, 0.55))):
        a = math.radians(a + rng.uniform(-20, 20))
        p0 = Vector((0, 0, h * z))
        p1 = p0 + Vector((math.cos(a) * L, math.sin(a) * L, L * 0.75))
        pole(k, p0, p1, 0.12, col)
        p2 = p1 + Vector((math.cos(a + 0.8) * L * 0.4, math.sin(a + 0.8) * L * 0.4, L * 0.35))
        pole(k, p1, p2, 0.08, dark)
        if snow:
            cb(k, p1 + Vector((0, 0, 0.06)), (0.2, 0.2, 0.08), "prop_snow", bevel=0.3)
    if snow:
        cb(k, (0, 0, h + 0.03), (0.3, 0.3, 0.1), "prop_snow", bevel=0.3)


@prop("dead_a", "tree")
def dead_a(k, rng):
    dead(k, rng, 2.4, "prop_dead_wood", "prop_dead_wood_dark")


@prop("dead_b", "tree", seed=8080)
def dead_b(k, rng):
    dead(k, rng, 2.0, "prop_dead_wood_dark", "prop_dead_wood")


@prop("dead_snow", "tree")
def dead_snow(k, rng):
    dead(k, rng, 2.3, "prop_dead_wood", "prop_dead_wood_dark", snow=True)


@prop("burnt_tree", "tree")
def burnt_tree(k, rng):
    dead(k, rng, 2.0, "prop_char", "prop_ash")
    cb(k, (0.1, 0.05, 0.05), (0.7, 0.6, 0.1), "prop_ash", bevel=0.3, rot=(0, 0, 20))


@prop("stump", "tree")
def stump(k, rng):
    cb(k, (0, 0, 0.18), (0.55, 0.55, 0.36), "prop_bark", bevel=0.2, taper=(0.9, 0.9))
    cb(k, (0, 0, 0.37), (0.44, 0.44, 0.04), "prop_plank", bevel=0.2)
    cb(k, (0, 0, 0.05), (0.75, 0.7, 0.1), "prop_bark_dark", bevel=0.3, rot=(0, 0, 45))


def palm(k, rng, h, bend):
    n = 6
    pts = []
    for i in range(n + 1):
        u = i / n
        pts.append(Vector((bend * u * u, 0, h * u)))
    for i in range(n):
        c = (pts[i] + pts[i + 1]) / 2
        w = 0.3 - 0.06 * i / n
        cb(k, c, (w, w, h / n * 1.02), ("prop_palm_bark", "prop_palm_bark_dark")[i % 2], bevel=0.25, rot=(0, math.degrees(bend * 0.25 * i / n), i * 12))
    top = pts[-1]
    cb(k, top + Vector((0, 0, 0.08)), (0.4, 0.4, 0.3), "prop_palm_dark", bevel=0.3, rot=(0, 0, 45))
    for i in range(6):
        a = 2 * math.pi * i / 6 + rng.uniform(-0.2, 0.2)
        d = Vector((math.cos(a), math.sin(a), 0))
        p1 = top + d * 0.75 + Vector((0, 0, 0.18))
        p2 = top + d * 1.45 + Vector((0, 0, -0.35))
        k.beam(top + Vector((0, 0, 0.12)), p1, 0.36, 0.06, ("prop_palm", "prop_palm_dark")[i % 2], "root", up=(0, 0, 1))
        k.beam(p1, p2, 0.28, 0.06, ("prop_palm_dark", "prop_palm")[i % 2], "root", up=(0, 0, 1))
    for i in range(3):
        a = 2 * math.pi * i / 3
        cb(k, top + Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, -0.12)), (0.14, 0.14, 0.14), "prop_bark", bevel=0.3)


@prop("palm_a", "tree", sway=0.3)
def palm_a(k, rng):
    palm(k, rng, 3.0, 0.5)


@prop("palm_b", "tree", sway=0.3, seed=1212)
def palm_b(k, rng):
    palm(k, rng, 3.6, -0.7)


@prop("jungle_a", "tree", sway=0.2)
def jungle_a(k, rng):
    trunk_sq(k, rng, 2.6, 0.4, "prop_bark", "prop_bark_dark")
    for s in (-1, 1):
        pole(k, (0, 0, 0.0), (s * 0.4, 0.15, 0.6), 0.14, "prop_bark_dark")  # buttress roots
    cluster(k, (0, 0, 3.0), (2.4, 2.2, 0.9), ("prop_jungle", "prop_jungle_dark", "prop_jungle_light"), rng, n=4, spread=0.5)
    cb(k, (0.2, 0.1, 3.6), (1.2, 1.1, 0.5), "prop_jungle_light", bevel=0.3, rot=(0, 0, 25))


@prop("jungle_b", "tree", sway=0.3, seed=55)
def jungle_b(k, rng):
    for i in range(5):
        a = 2 * math.pi * i / 5 + rng.uniform(-0.3, 0.3)
        p1 = Vector((math.cos(a) * 0.9, math.sin(a) * 0.9, 0.55 + rng.uniform(0, 0.4)))
        pole(k, (0, 0, 0), p1 * 0.5, 0.08, "prop_stem")
        k.beam(p1 * 0.45, p1, 0.5, 0.06, ("prop_jungle", "prop_jungle_dark", "prop_jungle_light")[i % 3], "root")
    cb(k, (0, 0, 0.3), (0.5, 0.5, 0.5), "prop_jungle_dark", bevel=0.3)


def cactus(k, rng, h, arms):
    cb(k, (0, 0, h / 2), (0.36, 0.36, h), "prop_cactus", bevel=0.3)
    for i, (s, z, L) in enumerate(arms):
        cb(k, (s * 0.3, 0, z), (0.3, 0.24, 0.22), "prop_cactus_dark", bevel=0.3)
        cb(k, (s * 0.42, 0, z + L / 2), (0.24, 0.24, L), "prop_cactus", bevel=0.3)
    for i in range(5):
        bx(k, (0, -0.185, h * (0.15 + 0.17 * i)), (0.06, 0.02, 0.06), "prop_dry")


@prop("cactus_a", "tree", sway=0.0)
def cactus_a(k, rng):
    cactus(k, rng, 2.2, ((-1, 0.9, 0.7), (1, 1.3, 0.55)))


@prop("cactus_b", "tree", sway=0.0)
def cactus_b(k, rng):
    cactus(k, rng, 1.2, ((1, 0.55, 0.4),))


@prop("alien_tree", "future", sway=0.25)
def alien_tree(k, rng):
    for i in range(4):
        cb(k, (0.08 * i, 0, 0.4 + 0.75 * i), (0.32 - 0.04 * i, 0.32 - 0.04 * i, 0.8), "prop_alien_stem", bevel=0.25, rot=(0, 6 * i, 20 * i))
    cluster(k, (0.3, 0, 3.0), (1.5, 1.4, 0.6), ("prop_alien_leaf", "prop_alien_leaf_dark"), rng, n=3)
    for i in range(4):
        a = 2 * math.pi * i / 4
        cb(k, (0.3 + math.cos(a) * 0.6, math.sin(a) * 0.6, 2.62), (0.12, 0.12, 0.16), "glow_teal", bevel=0.3)


@prop("crystal", "future", shadow=True)
def crystal(k, rng):
    for i, (x, y, h, t) in enumerate(((0, 0, 1.7, 0), (0.25, 0.1, 1.0, 18), (-0.22, -0.05, 0.8, -20), (0.05, -0.25, 0.6, 12))):
        cb(k, (x, y, h / 2), (0.3, 0.3, h), ("prop_crystal", "glow_violet")[i % 2], bevel=0.2, taper=(0.35, 0.35), rot=(t, t * 0.5, 45))
    cb(k, (0, 0, 0.06), (0.75, 0.6, 0.12), "prop_stone_dark", bevel=0.3)


@prop("crystal_tree", "future", sway=0.1)
def crystal_tree(k, rng):
    cb(k, (0, 0, 0.7), (0.3, 0.3, 1.4), "prop_alien_stem", bevel=0.25, taper=(0.75, 0.75))
    for i in range(5):
        a = 2 * math.pi * i / 5
        p = Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, 1.6 + 0.2 * (i % 2)))
        pole(k, (0, 0, 1.3), p, 0.12, "prop_alien_stem")
        cb(k, p + Vector((0, 0, 0.3)), (0.28, 0.28, 0.7), ("prop_crystal", "glow_violet")[i % 2], bevel=0.2, taper=(0.4, 0.4), rot=(0, 0, 45))
    cb(k, (0, 0, 2.2), (0.36, 0.36, 0.8), "glow_violet", bevel=0.2, taper=(0.35, 0.35), rot=(0, 0, 45))


# ------------------------------------------------------------------ bushes
@prop("bush", "bush", sway=0.3)
def bush(k, rng):
    cluster(k, (0, 0, 0.3), (0.95, 0.75, 0.55), ("prop_leaf", "prop_leaf_dark", "prop_leaf_light"), rng, n=3, spread=0.5)


@prop("bush_flower", "bush", sway=0.3)
def bush_flower(k, rng):
    cluster(k, (0, 0, 0.3), (0.9, 0.75, 0.55), ("prop_leaf_dark", "prop_leaf"), rng, n=3, spread=0.5)
    for i in range(6):
        a = 2 * math.pi * i / 6 + rng.uniform(-0.3, 0.3)
        cb(k, (math.cos(a) * 0.38, math.sin(a) * 0.3, 0.5 + rng.uniform(0, 0.12)), (0.1, 0.1, 0.1),
           ("prop_flower_red", "prop_flower_white", "prop_flower_yellow")[i % 3], bevel=0.3)


@prop("bush_dry", "bush", sway=0.2)
def bush_dry(k, rng):
    cluster(k, (0, 0, 0.22), (0.8, 0.7, 0.4), ("prop_dry", "prop_dry_dark"), rng, n=3, spread=0.55)
    for i in range(4):
        a = 2 * math.pi * i / 4 + 0.4
        pole(k, (0, 0, 0.2), (math.cos(a) * 0.5, math.sin(a) * 0.5, 0.6), 0.05, "prop_dead_wood")


@prop("bush_snow", "bush", sway=0.15)
def bush_snow(k, rng):
    cluster(k, (0, 0, 0.28), (0.85, 0.7, 0.5), ("prop_pine", "prop_pine_dark"), rng, n=2, spread=0.5)
    cb(k, (0, 0, 0.55), (0.7, 0.6, 0.14), "prop_snow", bevel=0.35)
    cb(k, (0.25, 0.1, 0.48), (0.35, 0.3, 0.1), "prop_snow_shade", bevel=0.35)


@prop("fern", "bush", sway=0.4)
def fern(k, rng):
    for i in range(6):
        a = 2 * math.pi * i / 6 + rng.uniform(-0.2, 0.2)
        d = Vector((math.cos(a), math.sin(a), 0))
        k.beam((0, 0, 0.04), d * 0.5 + Vector((0, 0, 0.2)), 0.2, 0.04, ("prop_leaf", "prop_leaf_dark")[i % 2], "root")
        k.beam(d * 0.48 + Vector((0, 0, 0.19)), d * 0.75 + Vector((0, 0, 0.06)), 0.14, 0.04, "prop_leaf_light", "root")


# ------------------------------------------------------------------ grass, reeds and flowers (tinted to the region)
def tuft(k, rng, n, h, spread, cols=TINT3, w=0.07):
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-0.4, 0.4)
        r = rng.uniform(0.2, 1.0) * spread
        hh = h * rng.uniform(0.65, 1.1)
        bx(k, (math.cos(a) * r, math.sin(a) * r, hh / 2), (w, w * 0.8, hh), cols[i % len(cols)],
           rot=(rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 90)), taper=(0.55, 0.55))


@prop("grass_a", "grass", sway=1.0, shadow=False)
def grass_a(k, rng):
    tuft(k, rng, 4, 0.32, 0.12)


@prop("grass_b", "grass", sway=1.0, shadow=False, seed=99)
def grass_b(k, rng):
    tuft(k, rng, 5, 0.42, 0.22)


@prop("grass_c", "grass", sway=0.8, shadow=False, seed=5)
def grass_c(k, rng):
    tuft(k, rng, 3, 0.2, 0.08, cols=("prop_tint_mid", "prop_tint_dark"))


@prop("reeds", "grass", sway=1.0, shadow=False)
def reeds(k, rng):
    tuft(k, rng, 6, 0.95, 0.28, w=0.06)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.5
        x, y = math.cos(a) * 0.14, math.sin(a) * 0.14
        pole(k, (x, y, 0), (x, y, 1.0), 0.04, "prop_tint_dark")
        cb(k, (x, y, 1.04), (0.07, 0.07, 0.18), "prop_bark", bevel=0.3)


def flowers(k, rng, cols):
    for i in range(5):
        a = 2 * math.pi * i / 5 + rng.uniform(-0.3, 0.3)
        r = rng.uniform(0.05, 0.17)
        h = rng.uniform(0.2, 0.34)
        x, y = math.cos(a) * r, math.sin(a) * r
        bx(k, (x, y, h / 2), (0.035, 0.035, h), "prop_stem")
        cb(k, (x, y, h + 0.03), (0.09, 0.09, 0.07), cols[i % len(cols)], bevel=0.3, rot=(0, 0, 45))
    tuft(k, rng, 3, 0.16, 0.1, cols=("prop_tint_mid",))


@prop("flowers_a", "flower", sway=0.8, shadow=False)
def flowers_a(k, rng):
    flowers(k, rng, ("prop_flower_red", "prop_flower_yellow", "prop_flower_white"))


@prop("flowers_b", "flower", sway=0.8, shadow=False, seed=3)
def flowers_b(k, rng):
    flowers(k, rng, ("prop_flower_blue", "prop_flower_purple", "prop_flower_white"))


# ------------------------------------------------------------------ rocks and cliffs: stacked bevelled blocks
def rock(k, rng, size, n, cols=TINT3, snow=False):
    sx, sy, sz = size
    cb(k, (0, 0, sz * 0.42), (sx, sy, sz * 0.84), cols[0], bevel=0.25, taper=(0.82, 0.82), rot=(rng.uniform(-5, 5), rng.uniform(-5, 5), rng.uniform(0, 90)))
    for i in range(n):
        a = 2 * math.pi * i / max(1, n) + rng.uniform(-0.5, 0.5)
        s = rng.uniform(0.4, 0.6)
        cb(k, (math.cos(a) * sx * 0.42, math.sin(a) * sy * 0.42, sz * s * 0.42), (sx * s, sy * s, sz * s * 0.84), cols[(i + 1) % len(cols)],
           bevel=0.25, rot=(rng.uniform(-8, 8), rng.uniform(-8, 8), rng.uniform(0, 90)))
    if snow:
        cb(k, (0, 0, sz * 0.86), (sx * 0.75, sy * 0.75, sz * 0.12), "prop_snow", bevel=0.35, rot=(0, 0, rng.uniform(0, 90)))


@prop("rock_s", "rock")
def rock_s(k, rng):
    rock(k, rng, (0.32, 0.28, 0.18), 0)


@prop("rock_m", "rock")
def rock_m(k, rng):
    rock(k, rng, (0.62, 0.55, 0.38), 1)


@prop("rock_l", "rock")
def rock_l(k, rng):
    rock(k, rng, (1.2, 1.1, 0.7), 2)


@prop("boulder", "rock")
def boulder(k, rng):
    rock(k, rng, (1.7, 1.5, 1.2), 3)


@prop("boulder_snow", "rock")
def boulder_snow(k, rng):
    rock(k, rng, (1.6, 1.5, 1.1), 2, snow=True)


@prop("rock_flat", "rock")
def rock_flat(k, rng):
    cb(k, (0, 0, 0.08), (1.4, 1.0, 0.16), "prop_tint_mid", bevel=0.3, rot=(0, 0, rng.uniform(0, 30)))
    cb(k, (0.2, 0.1, 0.18), (0.7, 0.55, 0.1), "prop_tint", bevel=0.3, rot=(0, 0, rng.uniform(0, 60)))


def cliff(k, rng, h, w, steps):
    z = 0.0
    for i in range(steps):
        th = h / steps
        ww = w * (1.0 - 0.17 * i)
        for j in range(2):
            off = Vector((rng.uniform(-0.15, 0.15) * w + (j - 0.5) * ww * 0.35, rng.uniform(-0.1, 0.1) * w, 0))
            cb(k, off + Vector((0, 0, z + th / 2)), (ww * 0.7, ww * 0.62, th * 1.06), ("prop_tint_mid", "prop_tint_dark", "prop_tint")[(i + j) % 3],
               bevel=0.18, rot=(0, 0, rng.uniform(-15, 15)))
        z += th
    cb(k, (0, 0, z + 0.05), (w * 0.35, w * 0.3, 0.12), "prop_tint", bevel=0.3)
    cb(k, (w * 0.45, -w * 0.25, 0.25), (w * 0.3, w * 0.25, 0.5), "prop_tint_dark", bevel=0.25, rot=(0, 0, 20))


@prop("cliff_a", "rock")
def cliff_a(k, rng):
    cliff(k, rng, 2.7, 2.1, 3)


@prop("cliff_b", "rock", seed=616)
def cliff_b(k, rng):
    cliff(k, rng, 3.6, 2.4, 4)


@prop("spire", "rock")
def spire(k, rng):
    z = 0.0
    for i, (w, h) in enumerate(((0.95, 1.0), (0.75, 0.9), (0.58, 0.8), (0.4, 0.55))):
        cb(k, (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), z + h / 2), (w, w * 0.9, h * 1.04),
           ("prop_tint_mid", "prop_tint_dark", "prop_tint")[i % 3], bevel=0.2, rot=(0, 0, rng.uniform(-20, 20)))
        z += h
