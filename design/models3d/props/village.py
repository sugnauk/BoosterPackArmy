"""The battlefield's hamlets and farm country: the Town's era buildings standing whole (or lightly damaged), and the
small things round a farmstead and across the fields.

Buildings (13 town eras each, from the same Town buildings as props/ruins.py, so a hamlet matches that era's ruins,
camp and walls):

- bld_house@<era>      a home, whole;
- bld_farm@<era>       a farmstead (food) with its crop rows, whole;
- bld_hall@<era>       the workshop, market or barracks, whole;
- bld_house_dmg@<era>  a home lightly damaged: a hole in the roof, a breach, soot round it (ruins.ruin(light=True));
- bld_farm_dmg@<era>   the farmstead likewise.

The town's trees are left out (the battlefield plants its own) and small details go first until each fits TRI_BUDGET.

Farm country (era-neutral): haystack, well, woodpile, a fallen log, a dry-stone field wall, crop rows (ripe and green).
The battlefield layouts: a stone and a timber bridge (bridge_hold), a siege ladder (castle_siege).
The game (scripts/deck/deck_field.gd _dress_hamlet, _dress_field, _dress_layout) places them; all are drawn one
MultiMesh per kind.
"""
import math

from mathutils import Vector

from props import ruins
from props.lib import prop, cb, bx, pole, R, PALETTE_EXTRA

PALETTE_EXTRA.update({
    "prop_hay": "#d6b55c", "prop_hay_dark": "#a9893d", "prop_wheat": "#d9bb5f", "prop_wheat_dark": "#b39443",
    "prop_crop_green": "#6f9a45", "prop_crop_green_dark": "#537733", "prop_soil": "#6b5036",
})

TRI_BUDGET = 1150


def _intact(k, rng, era, kind):
    pieces = [P for P in ruins.pick(era, kind) if P["c"] not in ruins.FOLIAGE]
    total = sum(ruins._tris(P) for P in pieces)
    if total > TRI_BUDGET:
        # small details first (pots, crates, window frames), then the next smallest
        order = sorted(pieces, key=lambda P: (ruins._bounds(P["v"])[1] - ruins._bounds(P["v"])[0]).length)
        drop = set()
        for P in order:
            if total <= TRI_BUDGET:
                break
            drop.add(id(P))
            total -= ruins._tris(P)
        pieces = [P for P in pieces if id(P) not in drop]
    for P in pieces:
        k.add(P["v"], P["f"], P["c"], R)


def _register(era, kind):
    @prop(f"bld_{kind}@{era}", "camp", seed=sum(map(ord, kind + era)) * 23)
    def whole(k, rng):
        _intact(k, rng, era, "ruin_" + kind)

    if kind in ("house", "farm"):
        @prop(f"bld_{kind}_dmg@{era}", "camp", seed=sum(map(ord, kind + era)) * 29)
        def damaged(k, rng):
            ruins.ruin(k, rng, era, "ruin_" + kind, light=True)


for _era in ruins.ERAS:
    for _kind in ("house", "farm", "hall"):
        _register(_era, _kind)


# ------------------------------------------------------------------ farm country
@prop("haystack", "camp")
def haystack(k, rng):
    cb(k, (0, 0, 0.32), (1.1, 1.0, 0.64), "prop_hay", bevel=0.35, rot=(0, 0, rng.uniform(0, 30)))
    cb(k, (0.04, 0, 0.78), (0.8, 0.74, 0.4), "prop_hay_dark", bevel=0.4, rot=(0, 0, rng.uniform(20, 60)))
    cb(k, (0.02, 0.02, 1.04), (0.42, 0.4, 0.22), "prop_hay", bevel=0.45)
    pole(k, (0.1, 0.05, 0.9), (0.18, 0.1, 1.35), 0.05, "prop_plank_dark")


@prop("well", "camp")
def well(k, rng):
    n = 8
    for i in range(n):
        a = 2 * math.pi * i / n
        cb(k, (math.cos(a) * 0.48, math.sin(a) * 0.48, 0.28), (0.36, 0.26, 0.56), ("prop_stone", "prop_stone_dark")[i % 2],
           bevel=0.25, rot=(0, 0, math.degrees(a) + 90))
    k.cyl(Vector((0, 0, 0.02)), Vector((0, 0, 0.5)), 0.36, 0.36, sides=8, color="prop_water", bone=R)
    for sx in (-1, 1):
        pole(k, (sx * 0.5, 0, 0.5), (sx * 0.5, 0, 1.45), 0.09, "prop_plank_dark")
    pole(k, (-0.58, 0, 1.25), (0.58, 0, 1.25), 0.07, "prop_plank")
    bx(k, (0, -0.24, 1.58), (1.3, 0.55, 0.06), "prop_plank_dark", rot=(28, 0, 0))
    bx(k, (0, 0.24, 1.58), (1.3, 0.55, 0.06), "prop_plank", rot=(-28, 0, 0))
    cb(k, (0.12, 0, 0.98), (0.18, 0.18, 0.2), "prop_plank", bevel=0.2)


@prop("woodpile", "camp")
def woodpile(k, rng):
    for row, (n, z) in enumerate(((4, 0.1), (3, 0.28), (2, 0.46))):
        for i in range(n):
            x = (i - (n - 1) / 2) * 0.22
            pole(k, (x, -0.45, z), (x + rng.uniform(-0.03, 0.03), 0.45, z), 0.18,
                 ("prop_bark", "prop_bark_dark", "prop_dead_wood")[(i + row) % 3])


@prop("log_fallen", "tree")
def log_fallen(k, rng):
    pole(k, (-1.2, 0, 0.2), (1.2, 0.08, 0.17), 0.36, "prop_bark")
    cb(k, (-1.22, 0, 0.2), (0.06, 0.32, 0.32), "prop_plank", bevel=0.25)
    cb(k, (1.22, 0.08, 0.17), (0.06, 0.3, 0.3), "prop_plank", bevel=0.25)
    pole(k, (0.3, 0.05, 0.3), (0.55, -0.4, 0.55), 0.09, "prop_bark_dark")
    pole(k, (-0.5, 0.0, 0.3), (-0.75, 0.35, 0.5), 0.08, "prop_bark_dark")
    cb(k, (0.9, -0.2, 0.06), (0.4, 0.3, 0.12), "prop_leaf_dark", bevel=0.35)


@prop("wall_field", "camp")
def wall_field(k, rng):
    """A dry-stone field wall, 3 units long (laid end to end along a field's edge)."""
    x = -1.5
    while x < 1.45:
        w = rng.uniform(0.32, 0.5)
        bx(k, (x + w / 2, rng.uniform(-0.03, 0.03), 0.17), (w, 0.42, 0.34), ("prop_stone", "prop_stone_dark")[int(x * 7) % 2],
           rot=(0, 0, rng.uniform(-6, 6)), taper=(0.9, 0.85))
        x += w
    x = -1.4
    while x < 1.35:
        w = rng.uniform(0.3, 0.46)
        bx(k, (x + w / 2, 0, 0.46), (w, 0.34, 0.24), ("prop_stone_light", "prop_stone")[int(x * 5) % 2],
           rot=(rng.uniform(-5, 5), 0, rng.uniform(-8, 8)), taper=(0.85, 0.8))
        x += w


def _rows(k, rng, cols):
    """Crop rows: a 3 x 2.4 patch of low ridges, plants along each."""
    for r in range(5):
        y = -1.0 + r * 0.5
        bx(k, (0, y, 0.03), (3.0, 0.3, 0.06), "prop_soil")
        x = -1.35
        while x < 1.4:
            h = rng.uniform(0.28, 0.42)
            bx(k, (x, y, h / 2), (0.24, 0.2, h), cols[int(x * 3 + r) % 2], rot=(0, 0, rng.uniform(-15, 15)), taper=(0.6, 0.6))
            x += rng.uniform(0.34, 0.46)


@prop("crop_rows", "bush", sway=0.3, shadow=False)
def crop_rows(k, rng):
    _rows(k, rng, ("prop_wheat", "prop_wheat_dark"))


@prop("crop_green", "bush", sway=0.3, shadow=False)
def crop_green(k, rng):
    _rows(k, rng, ("prop_crop_green", "prop_crop_green_dark"))


# ------------------------------------------------------------------ the battlefield layouts (deck_field.gd _dress_layout)
@prop("bridge_stone", "camp")
def bridge_stone(k, rng):
    """A stone bridge 7 units long (along y, over a river running along x), 2.2 wide: a hump-backed deck on three
    piers, low parapets. Its ends sit at ground level."""
    for i in range(14):
        y = -3.25 + i * 0.5
        z = 0.36 + 0.1 * math.cos(y / 3.5 * math.pi / 2) ** 2  # a low hump (the troops walk its deck)
        bx(k, (0, y, z), (2.2, 0.52, 0.22), ("prop_stone", "prop_stone_dark")[i % 2])
        for sx in (-1, 1):
            bx(k, (sx * 1.02, y, z + 0.28), (0.2, 0.5, 0.36), ("prop_stone_dark", "prop_stone")[i % 2])
    for y in (-1.4, 0.0, 1.4):
        cb(k, (0, y, -0.25), (1.7, 0.7, 1.3), "prop_stone_dark", bevel=0.15)
    for y in (-3.4, 3.4):
        cb(k, (0, y, 0.1), (2.6, 0.5, 0.4), "prop_stone", bevel=0.2)


@prop("bridge_timber", "camp")
def bridge_timber(k, rng):
    """A timber bridge 7 units long (along y), 2 wide: a plank deck on trestles, a rail each side."""
    y = -3.4
    i = 0
    while y < 3.45:
        bx(k, (rng.uniform(-0.04, 0.04), y, 0.42), (2.0, 0.3, 0.1), ("prop_plank", "prop_plank_dark")[i % 2],
           rot=(0, 0, rng.uniform(-2, 2)))
        y += 0.32
        i += 1
    for yb in (-2.2, 0.0, 2.2):
        for sx in (-1, 1):
            pole(k, (sx * 0.8, yb, -0.9), (sx * 0.8, yb, 0.38), 0.18, "prop_bark_dark")
        pole(k, (-0.95, yb, 0.3), (0.95, yb, 0.3), 0.14, "prop_bark")
    for sx in (-1, 1):
        pole(k, (sx * 0.95, -3.4, 0.85), (sx * 0.95, 3.4, 0.85), 0.09, "prop_plank_dark")
        for yb in (-3.3, -1.1, 1.1, 3.3):
            pole(k, (sx * 0.95, yb, 0.45), (sx * 0.95, yb, 0.9), 0.1, "prop_plank_dark")


@prop("ladder", "camp")
def ladder(k, rng):
    """A siege ladder lying on the ground, 4 units long."""
    for sx in (-1, 1):
        pole(k, (sx * 0.3, -2.0, 0.06), (sx * 0.3 + rng.uniform(-0.03, 0.03), 2.0, 0.06), 0.1, "prop_plank_dark")
    y = -1.8
    while y < 1.9:
        pole(k, (-0.3, y, 0.07), (0.3, y, 0.07), 0.06, "prop_plank")
        y += 0.45
