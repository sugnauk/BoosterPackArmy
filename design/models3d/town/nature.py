"""Town-edge nature: trees, shrubs and rocks, one 1x1 tile each.
NATURE is the common set (assets/gen/town/common/nature/), the fallback for every era. ERA_NATURE holds each era's
own set (assets/gen/town/<era>/nature/): date palms and papyrus on the Nile, bamboo in Qin, olives and cypresses round
the Aegean and Rome, oaks and hedges in England, plane trees and street lamps in the cities, holo trees in the future.
"""
import math

from town.lib import V, building, bush, cb, cone, cyl, pole, quad2, rock, tree, rnd

NATURE = []
ERA_NATURE = {}


def nature(name):
    NATURE.append(name)
    return building("common", name)


def grove(k, spots, kind, rng, s=1.0):
    for x, y, f in spots:
        tree(k, (x, y, 0), s * f, rnd(int(x * 100 + y * 10) + 7), kind)


@nature("tree_round")
def tree_round(k, lvl, rng, L):
    tree(k, (0, 0, 0), 1.5, rng)


@nature("trees_round")
def trees_round(k, lvl, rng, L):
    grove(k, [(0.35, 0.4, 1.3), (-0.45, 0.1, 1.1), (0.25, -0.45, 1.0)], "round", rng)
    bush(k, (-0.4, -0.6, 0), 1.0)


@nature("tree_pine")
def tree_pine(k, lvl, rng, L):
    tree(k, (0, 0, 0), 1.9, rng, "pine")


@nature("trees_pine")
def trees_pine(k, lvl, rng, L):
    grove(k, [(0.4, 0.45, 1.8), (-0.45, 0.2, 1.5), (0.2, -0.45, 1.3)], "pine", rng)


@nature("tree_palm")
def tree_palm(k, lvl, rng, L):
    tree(k, (0, 0, 0), 1.5, rng, "palm")
    bush(k, (0.3, -0.35, 0), 0.8)


@nature("tree_blossom")
def tree_blossom(k, lvl, rng, L):
    tree(k, (0, 0, 0), 1.5, rng, "blossom")


@nature("tree_cypress")
def tree_cypress(k, lvl, rng, L):
    grove(k, [(0.3, 0.3, 1.6), (-0.35, -0.2, 1.3)], "cypress", rng)


@nature("tree_dry")
def tree_dry(k, lvl, rng, L):
    tree(k, (0, 0, 0), 1.3, rng, "dry")


@nature("pine_snow")
def pine_snow(k, lvl, rng, L):
    tree(k, (0, 0, 0), 1.9, rng, "pine")
    for z, w in ((0.42, 0.5), (0.72, 0.36), (0.98, 0.24)):
        cb(k, (0, 0, z * 1.9), (w * 1.9 * 0.55, w * 1.9 * 0.55, 0.06), "t_snow", bevel=0.3, rot=(0, 0, 45))


@nature("shrubs")
def shrubs(k, lvl, rng, L):
    for x, y, s in ((0.4, 0.3, 1.4), (-0.35, 0.35, 1.1), (0.0, -0.35, 1.2), (-0.55, -0.4, 0.8)):
        bush(k, (x, y, 0), s, rng=rnd(int(x * 50 + y * 9) + 3))


@nature("flowers")
def flowers(k, lvl, rng, L):
    for i in range(9):
        x, y = rng.uniform(-0.7, 0.7), rng.uniform(-0.7, 0.7)
        bush(k, (x, y, 0), 0.5, ("t_flower_red", "t_flower_yel", "t_white")[i % 3], "t_leaf_dark", rng)


@nature("rocks")
def rocks(k, lvl, rng, L):
    rock(k, (0.2, 0.2, 0), 3.0, rot=20)
    rock(k, (-0.4, -0.2, 0), 2.0, col="t_rock_light", rot=-10)
    rock(k, (0.45, -0.45, 0), 1.2, col="t_rock_dark", rot=40)
    bush(k, (-0.4, 0.45, 0), 0.8)


# ====================================================================== era sets
def era_nature(eras, name):
    """Register one builder as `name` in each of these eras' sets."""
    def deco(fn):
        for e in eras:
            ERA_NATURE.setdefault(e, []).append(name)
            building("nature/" + e, name)(fn)
        return fn
    return deco


def date_palm(k, c, s, rng):
    """A tall leaning palm with a fan of fronds and hanging date bunches."""
    c = V(*c)
    lean = V(rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 0)
    top = c + V(0, 0, 1.05 * s) + lean * s
    pole(k, c, top, 0.065 * s, "t_trunk")
    for z in (0.3, 0.55, 0.8):
        cyl(k, c + (top - c) * z, c + (top - c) * z + V(0, 0, 0.03 * s), 0.07 * s, "t_trunk_dark", sides=6)
    for i in range(8):
        a = 2 * math.pi * i / 8 + rng.uniform(0, 0.3)
        d = V(math.cos(a), math.sin(a), 0)
        side = d.cross(V(0, 0, 1)) * 0.06 * s
        tip = top + d * 0.45 * s + V(0, 0, -0.22 * s)
        quad2(k, top - side, top + side, tip + side * 0.3, tip - side * 0.3, ("t_palm", "t_leaf_dark")[i % 2], t=0.03)
    for i in range(3):
        a = i * 2.1
        cb(k, top + V(math.cos(a) * 0.07 * s, math.sin(a) * 0.07 * s, -0.1 * s), (0.08 * s, 0.08 * s, 0.12 * s),
           "t_ochre", bevel=0.4)


def reed_clump(k, c, s, col="t_reed", head="t_crop_dark", n=9, rng=None):
    c = V(*c)
    for i in range(n):
        a = i * 2.4
        r = 0.05 + (i % 3) * 0.06
        b = c + V(math.cos(a) * r * s, math.sin(a) * r * s, 0)
        t = b + V(math.cos(a) * 0.08 * s, math.sin(a) * 0.08 * s, (0.55 + (i % 4) * 0.1) * s)
        pole(k, b, t, 0.025 * s, col)
        cb(k, t, (0.09 * s, 0.09 * s, 0.07 * s), head, bevel=0.45)


def olive(k, c, s, rng):
    """A gnarled olive: a twisted split trunk and low silver-green cushions."""
    c = V(*c)
    pole(k, c, c + V(0.08 * s, 0.05 * s, 0.32 * s), 0.08 * s, "t_trunk_dark")
    pole(k, c, c + V(-0.1 * s, -0.04 * s, 0.3 * s), 0.07 * s, "t_trunk")
    for i in range(4):
        a = i * 1.7 + rng.uniform(0, 0.5)
        cb(k, c + V(math.cos(a) * 0.17 * s, math.sin(a) * 0.17 * s, (0.4 + 0.06 * (i % 2)) * s),
           (0.34 * s, 0.34 * s, 0.2 * s), ("t_jade", "t_leaf_dark", "t_jade", "t_stone_light")[i] if i < 3 else "t_jade",
           bevel=0.4, rot=(0, 0, rng.uniform(0, 45)))


def oak(k, c, s, rng):
    """A broad English oak: a thick trunk and a wide, lumpy crown."""
    c = V(*c)
    cb(k, c + V(0, 0, 0.22 * s), (0.16 * s, 0.16 * s, 0.44 * s), "t_trunk_dark", bevel=0.2)
    for i, (x, y, z, w) in enumerate(((0, 0, 0.62, 0.7), (0.25, 0.1, 0.58, 0.45), (-0.24, 0.12, 0.6, 0.45),
                                       (0.05, -0.25, 0.55, 0.42), (0.02, 0.05, 0.82, 0.48))):
        cb(k, c + V(x * s, y * s, z * s), (w * s, w * s, w * 0.6 * s), ("t_leaf_dark", "t_leaf", "t_leaf_dark",
                                                                          "t_leaf", "t_leaf_light")[i],
           bevel=0.35, rot=(0, 0, rng.uniform(0, 40)))


def plane(k, c, s, rng):
    """A city plane tree: a pale dappled trunk and a tall rounded crown."""
    c = V(*c)
    cb(k, c + V(0, 0, 0.3 * s), (0.1 * s, 0.1 * s, 0.6 * s), "t_stone_light", bevel=0.2)
    for z in (0.15, 0.4):
        cb(k, c + V(0.0, -0.05 * s, z * s), (0.06 * s, 0.02, 0.08 * s), "t_trunk", bevel=0.3)
    cb(k, c + V(0, 0, 0.8 * s), (0.55 * s, 0.55 * s, 0.5 * s), "t_leaf", bevel=0.4, rot=(0, 0, rng.uniform(0, 30)))
    cb(k, c + V(0.12 * s, -0.08 * s, 1.0 * s), (0.36 * s, 0.36 * s, 0.3 * s), "t_leaf_light", bevel=0.4)
    cb(k, c + V(-0.15 * s, 0.1 * s, 0.7 * s), (0.34 * s, 0.34 * s, 0.3 * s), "t_leaf_dark", bevel=0.4)


def street_lamp(k, c, h, kind):
    c = V(*c)
    if kind == "gas":
        pole(k, c, c + V(0, 0, h), 0.035, "t_black")
        cb(k, c + V(0, 0, h + 0.08), (0.12, 0.12, 0.16), "glow_window", bevel=0.2)
        cone(k, c + V(0, 0, h + 0.16), 0.1, 0.1, "t_black", sides=4, twist=math.pi / 4)
    elif kind == "sodium":
        pole(k, c, c + V(0, 0, h), 0.035, "t_steel")
        pole(k, c + V(0, 0, h), c + V(0.22, 0, h + 0.06), 0.03, "t_steel")
        cb(k, c + V(0.26, 0, h + 0.04), (0.14, 0.08, 0.05), "glow_orange", bevel=0.3)
    else:   # chrome deco
        pole(k, c, c + V(0, 0, h), 0.035, "t_chrome")
        cb(k, c + V(0, 0, h + 0.08), (0.14, 0.14, 0.14), "glow_window", bevel=0.45)


def bench(k, c, rot=0):
    c = V(*c)
    a = math.radians(rot)
    cb(k, c + V(0, 0, 0.1), (0.42, 0.12, 0.04), "t_plank", bevel=0.2, rot=(0, 0, rot))
    cb(k, c + V(-math.sin(a) * 0.06, math.cos(a) * 0.06, 0.18), (0.42, 0.03, 0.12), "t_plank", bevel=0.2,
       rot=(0, 0, rot))
    for d in (-0.17, 0.17):
        cb(k, c + V(math.cos(a) * d, math.sin(a) * d, 0.05), (0.03, 0.1, 0.1), "t_black", rot=(0, 0, rot))


# --- Egypt
@era_nature(["egypt"], "date_palm")
def n_date_palm(k, lvl, rng, L):
    date_palm(k, (0, 0, 0), 1.4, rng)
    bush(k, (0.35, -0.35, 0), 0.6, "t_leaf_dark", "t_palm")


@era_nature(["egypt"], "date_palms")
def n_date_palms(k, lvl, rng, L):
    for (x, y, f) in ((0.35, 0.35, 1.5), (-0.4, 0.1, 1.2), (0.15, -0.45, 1.0)):
        date_palm(k, (x, y, 0), f, rnd(int(x * 90 + y * 13) + 5))


@era_nature(["egypt"], "papyrus")
def n_papyrus(k, lvl, rng, L):
    cyl(k, (0, 0, -0.02), (0, 0, 0.01), 0.7, "t_water", sides=12)
    for (x, y, f) in ((0.25, 0.2, 1.3), (-0.3, 0.05, 1.1), (0.05, -0.35, 1.0)):
        reed_clump(k, (x, y, 0), f, "t_reed", "t_leaf_light")


@era_nature(["egypt"], "acacia")
def n_acacia(k, lvl, rng, L):
    cb(k, (0, 0, 0.3), (0.09, 0.09, 0.6), "t_trunk_dark", bevel=0.2)
    cb(k, (-0.12, -0.04, 0.55), (0.3, 0.06, 0.06), "t_trunk_dark", bevel=0.2, rot=(0, 30, 20))
    cb(k, (0.0, 0.0, 0.7), (1.0, 0.85, 0.16), "t_leaf_dark", bevel=0.4, rot=(0, 0, 15))
    cb(k, (0.05, -0.05, 0.8), (0.65, 0.55, 0.1), "t_leaf", bevel=0.4, rot=(0, 0, 30))
    rock(k, (0.45, -0.4, 0), 1.0, col="t_sand_dark")


# --- Qin
def bamboo_clump(k, c, s, rng):
    c = V(*c)
    for i in range(7):
        a = i * 2.4
        r = 0.04 + (i % 3) * 0.07
        b = c + V(math.cos(a) * r * s, math.sin(a) * r * s, 0)
        h = (1.1 + (i % 4) * 0.22) * s
        t = b + V(math.cos(a) * 0.1 * s, math.sin(a) * 0.1 * s, h)
        pole(k, b, t, 0.04 * s, ("t_crop_green", "t_leaf_light")[i % 2])
        for z in (0.35, 0.7):
            p = b + (t - b) * z
            cyl(k, p, p + V(0, 0, 0.02), 0.03 * s, "t_leaf_dark", sides=5)
        cb(k, t + V(0, 0, -0.08 * s), (0.2 * s, 0.2 * s, 0.16 * s), ("t_leaf", "t_leaf_light")[i % 2], bevel=0.4,
           rot=(0, 0, i * 25))
        cb(k, b + (t - b) * 0.75 + V(0.06 * s, 0, 0), (0.14 * s, 0.12 * s, 0.1 * s), "t_leaf", bevel=0.4)


@era_nature(["qin"], "bamboo")
def n_bamboo(k, lvl, rng, L):
    bamboo_clump(k, (0, 0, 0), 1.0, rng)


@era_nature(["qin"], "bamboo_grove")
def n_bamboo_grove(k, lvl, rng, L):
    for (x, y, f) in ((0.35, 0.35, 1.05), (-0.4, 0.1, 0.95), (0.15, -0.4, 0.8)):
        bamboo_clump(k, (x, y, 0), f, rng)


@era_nature(["qin"], "willow")
def n_willow(k, lvl, rng, L):
    cb(k, (0, 0, 0.3), (0.12, 0.12, 0.6), "t_trunk", bevel=0.2)
    cb(k, (0, 0, 0.85), (0.6, 0.6, 0.3), "t_leaf_light", bevel=0.4)
    for i in range(8):
        a = 2 * math.pi * i / 8
        cb(k, (math.cos(a) * 0.3, math.sin(a) * 0.3, 0.6), (0.14, 0.14, 0.45), ("t_leaf", "t_leaf_light")[i % 2],
           bevel=0.4)


@era_nature(["qin"], "scholar_rock")
def n_scholar_rock(k, lvl, rng, L):
    cb(k, (0, 0, 0.05), (0.6, 0.5, 0.1), "t_stone", bevel=0.2)
    for (x, y, z, w, h) in ((0, 0, 0.35, 0.3, 0.5), (0.08, 0.04, 0.75, 0.22, 0.35), (-0.05, 0.0, 1.0, 0.16, 0.2)):
        cb(k, (x, y, z), (w, w * 0.8, h), "t_rock_light", bevel=0.4, rot=(0, 0, z * 60))
    bamboo_clump(k, (0.5, 0.4, 0), 0.6, rng)


# --- Troy and Rome
@era_nature(["troy", "rome"], "olive")
def n_olive(k, lvl, rng, L):
    olive(k, (0, 0, 0), 1.6, rng)


@era_nature(["troy", "rome"], "olive_grove")
def n_olive_grove(k, lvl, rng, L):
    for (x, y, f) in ((0.4, 0.35, 1.3), (-0.4, 0.15, 1.2), (0.1, -0.4, 1.1)):
        olive(k, (x, y, 0), f, rnd(int(x * 70 + y * 11) + 9))


@era_nature(["troy", "rome"], "cypress_row")
def n_cypress_row(k, lvl, rng, L):
    for i in range(3):
        tree(k, (-0.5 + i * 0.5, -0.5 + i * 0.5, 0), 1.7 - 0.15 * (i % 2), rng, "cypress")


@era_nature(["troy", "rome"], "scrub")
def n_scrub(k, lvl, rng, L):
    rock(k, (0.2, 0.25, 0), 2.2, col="t_limestone", rot=20)
    rock(k, (-0.35, -0.2, 0), 1.5, col="t_limestone_dark", rot=-10)
    for (x, y) in ((-0.4, 0.4), (0.4, -0.4), (0.0, -0.1)):
        bush(k, (x, y, 0), 0.8, "t_jade", "t_leaf_dark")


# --- Camelot and Tudor
@era_nature(["camelot", "tudor"], "oak")
def n_oak(k, lvl, rng, L):
    oak(k, (0, 0, 0), 1.7, rng)


@era_nature(["camelot", "tudor"], "oaks")
def n_oaks(k, lvl, rng, L):
    for (x, y, f) in ((0.4, 0.35, 1.4), (-0.4, 0.1, 1.2), (0.15, -0.4, 1.1)):
        oak(k, (x, y, 0), f, rnd(int(x * 60 + y * 17) + 2))


@era_nature(["camelot", "tudor"], "hedge")
def n_hedge(k, lvl, rng, L):
    """A hedgerow along two sides with a gate post and wild flowers."""
    cb(k, (0.0, 0.62, 0.2), (1.3, 0.26, 0.4), "t_leaf_dark", bevel=0.35)
    cb(k, (0.62, 0.0, 0.2), (0.26, 1.0, 0.4), "t_leaf", bevel=0.35)
    for (x, y) in ((-0.3, 0.6), (0.6, -0.3)):
        cb(k, (x, y, 0.42), (0.2, 0.2, 0.12), "t_flower_red" if x < 0 else "t_white", bevel=0.4)
    oak(k, (0.6, 0.6, 0), 1.0, rng)
    for i in range(5):
        bush(k, (rng.uniform(-0.6, 0.2), rng.uniform(-0.6, 0.2), 0), 0.45, ("t_flower_yel", "t_white")[i % 2],
             "t_leaf_dark")


@era_nature(["camelot", "tudor"], "hawthorn")
def n_hawthorn(k, lvl, rng, L):
    cb(k, (0, 0, 0.2), (0.1, 0.1, 0.4), "t_trunk_dark", bevel=0.2)
    cb(k, (0, 0, 0.6), (0.62, 0.62, 0.42), "t_leaf_dark", bevel=0.35)
    for i in range(6):
        a = i * 2.4
        cb(k, (math.cos(a) * 0.22, math.sin(a) * 0.22, 0.62 + (i % 2) * 0.16), (0.16, 0.16, 0.12), "t_white", bevel=0.4)
    bush(k, (0.4, -0.35, 0), 0.8, "t_leaf_dark", "t_leaf")


# --- Japan
@era_nature(["japan"], "cherry")
def n_cherry(k, lvl, rng, L):
    tree(k, (0, 0, 0), 1.7, rng, "blossom")
    for i in range(5):
        cb(k, (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 0.01), (0.08, 0.08, 0.01), "t_blossom", bevel=0.3)


@era_nature(["japan"], "cherries")
def n_cherries(k, lvl, rng, L):
    for (x, y, f) in ((0.4, 0.35, 1.4), (-0.4, 0.1, 1.2), (0.15, -0.4, 1.1)):
        tree(k, (x, y, 0), f, rnd(int(x * 50 + y * 19) + 4), "blossom")


@era_nature(["japan"], "black_pine")
def n_black_pine(k, lvl, rng, L):
    """A windswept garden pine: a leaning trunk and flat cloud-pads of needles."""
    cb(k, (0.08, 0.03, 0.3), (0.13, 0.13, 0.6), "t_trunk_dark", bevel=0.2, rot=(0, 12, 0))
    cb(k, (0.06, 0.03, 0.85), (0.11, 0.11, 0.5), "t_trunk_dark", bevel=0.2, rot=(0, -10, 0))
    for (x, y, z, w) in ((0.35, 0.1, 0.55, 0.55), (-0.2, 0.0, 0.8, 0.6), (0.05, 0.05, 1.12, 0.48)):
        cb(k, (x, y, z), (w, w * 0.85, 0.18), "t_pine", bevel=0.45)
        cb(k, (x, y, z + 0.1), (w * 0.7, w * 0.6, 0.1), "t_pine_dark", bevel=0.45)
    rock(k, (-0.4, -0.35, 0), 1.2, col="t_rock")


@era_nature(["japan"], "garden_stones")
def n_garden_stones(k, lvl, rng, L):
    cyl(k, (0, 0, -0.01), (0, 0, 0.012), 0.72, "t_limestone", sides=12)
    rock(k, (0.2, 0.25, 0), 2.0, col="t_rock", rot=20)
    rock(k, (-0.3, 0.3, 0), 1.2, col="t_rock_dark", rot=-10)
    bush(k, (0.45, -0.1, 0), 0.6, "t_leaf_dark", "t_pine")
    cyl(k, (-0.4, -0.3, 0), (-0.4, -0.3, 0.1), 0.1, "t_stone", sides=6)
    cyl(k, (-0.4, -0.3, 0.1), (-0.4, -0.3, 0.32), 0.035, "t_stone", sides=6)
    cb(k, (-0.4, -0.3, 0.38), (0.13, 0.13, 0.11), "t_stone", bevel=0.1)
    cb(k, (-0.4, -0.366, 0.38), (0.06, 0.01, 0.05), "glow_window")
    cone(k, (-0.4, -0.3, 0.43), 0.15, 0.12, "t_stone", sides=6)


# --- Napoleon, Industrial, Art Deco, Cold War: city trees and lamps
@era_nature(["napoleon", "industrial", "coldwar"], "plane_tree")
def n_plane(k, lvl, rng, L):
    plane(k, (0, 0, 0), 1.4, rng)


@era_nature(["napoleon", "industrial", "coldwar"], "plane_trees")
def n_planes(k, lvl, rng, L):
    for (x, y, f) in ((0.45, 0.35, 1.25), (-0.35, 0.05, 1.1), (0.15, -0.45, 1.0)):
        plane(k, (x, y, 0), f, rnd(int(x * 40 + y * 23) + 6))


def _lamp_bench(kind):
    def fn(k, lvl, rng, L):
        cyl(k, (0, 0, 0), (0, 0, 0.02), 0.6, "t_stone_light" if kind != "sodium" else "t_concrete", sides=10)
        street_lamp(k, (-0.25, 0.25, 0), 1.0 if kind != "sodium" else 1.2, kind)
        bench(k, (0.25, -0.05, 0), 45)
        if kind == "sodium":
            bush(k, (0.35, 0.4, 0), 0.6, "t_leaf_dark", "t_leaf")
        else:
            bush(k, (0.35, 0.4, 0), 0.6, "t_leaf", "t_flower_red")
    return fn


era_nature(["napoleon", "industrial"], "lamp_post")(_lamp_bench("gas"))
era_nature(["coldwar"], "lamp_post")(_lamp_bench("sodium"))
era_nature(["artdeco"], "lamp_post")(_lamp_bench("chrome"))


@era_nature(["artdeco"], "palm")
def n_deco_palm(k, lvl, rng, L):
    tree(k, (0, 0, 0), 1.6, rng, "palm")
    cyl(k, (0, 0, 0), (0, 0, 0.12), 0.25, "t_cream", sides=8)


@era_nature(["artdeco"], "palms")
def n_deco_palms(k, lvl, rng, L):
    for (x, y, f) in ((0.4, 0.35, 1.6), (-0.4, 0.1, 1.35), (0.15, -0.45, 1.2)):
        tree(k, (x, y, 0), f, rng, "palm")


@era_nature(["artdeco", "napoleon"], "topiary")
def n_topiary(k, lvl, rng, L):
    for (x, y) in ((-0.3, 0.3), (0.3, -0.3)):
        cb(k, (x, y, 0.1), (0.3, 0.3, 0.2), "t_cream", bevel=0.1)
        cb(k, (x, y, 0.4), (0.32, 0.32, 0.32), "t_leaf_dark", bevel=0.5)
        cb(k, (x, y, 0.66), (0.2, 0.2, 0.2), "t_leaf", bevel=0.5)


# --- Future
def holo(k, c, s, cols):
    c = V(*c)
    cyl(k, c, c + V(0, 0, 0.16 * s), 0.3 * s, "t_white", sides=10)
    cyl(k, c + V(0, 0, 0.12 * s), c + V(0, 0, 0.15 * s), 0.305 * s, "glow_neon_cyan", sides=10)
    pole(k, c + V(0, 0, 0.16 * s), c + V(0, 0, 0.75 * s), 0.04 * s, "t_jade")
    for i in range(6):
        a = i * 2.4
        r = 0.14 + (i % 3) * 0.07
        cb(k, c + V(math.cos(a) * r * s, math.sin(a) * r * s, (0.75 + (i % 3) * 0.1) * s), (0.17 * s, 0.17 * s, 0.13 * s),
           cols[i % len(cols)], bevel=0.4, rot=(0, 0, i * 20))


@era_nature(["future"], "holo_tree")
def n_holo_tree(k, lvl, rng, L):
    holo(k, (0, 0, 0), 1.3, ("glow_neon_cyan", "glow_lime", "glow_pink"))


@era_nature(["future"], "holo_grove")
def n_holo_grove(k, lvl, rng, L):
    for (x, y, f, cols) in ((0.4, 0.35, 1.1, ("glow_neon_cyan", "glow_pink")), (-0.4, 0.1, 0.95, ("glow_lime", "glow_neon_cyan")),
                            (0.15, -0.4, 0.85, ("glow_pink", "glow_lime"))):
        holo(k, (x, y, 0), f, cols)


@era_nature(["future"], "planter")
def n_planter(k, lvl, rng, L):
    for (x, y) in ((-0.3, -0.3), (0.3, 0.3)):
        cb(k, (x, y, 0.14), (0.64, 0.4, 0.28), "t_white", bevel=0.25)
        cb(k, (x, y, 0.06), (0.66, 0.42, 0.04), "glow_neon_cyan", bevel=0.25)
        for d in (-0.16, 0.16):
            bush(k, (x + d, y, 0.28), 0.65, ("t_leaf_light", "t_leaf")[d > 0], "t_jade")


@era_nature(["future"], "light_pylon")
def n_light_pylon(k, lvl, rng, L):
    cyl(k, (0, 0, 0), (0, 0, 0.05), 0.4, "t_panel", sides=8)
    cyl(k, (0, 0, 0.05), (0, 0, 1.3), 0.07, "t_panel_dark", r1=0.04, sides=6)
    for z in (0.5, 0.9, 1.25):
        cyl(k, (0, 0, z), (0, 0, z + 0.05), 0.09, ("glow_neon_cyan", "glow_pink", "glow_lime")[int(z * 2) % 3], sides=6)
    bush(k, (0.3, -0.25, 0), 0.6, "t_leaf_light", "t_jade")
