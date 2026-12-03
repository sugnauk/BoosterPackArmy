"""Town-edge nature: trees, shrubs and rocks, one 1x1 tile each (rendered into assets/gen/town/common/nature/)."""
from town.lib import V, building, bush, cb, rock, tree, rnd

NATURE = []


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
