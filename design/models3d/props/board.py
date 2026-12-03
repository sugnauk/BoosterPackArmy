"""The placement board's plots: built on a 1 x 1 footprint (x, y in -0.5..0.5) that the game stretches to a plot's size
(heights stay as built). Free plots are low stone sockets with bright corner brackets; occupied plots are bevelled
plinths in the company's colour (prop_tint*, recoloured in the game); the retinue's plinth is gold-trimmed; the
king's is a royal plinth with a gold frame and a crown on its near half (he stands on the far half)."""
from mathutils import Vector

from props.lib import prop, add_faces, R


def slab(k, x0, y0, x1, y1, z0, z1, inset, top, front, side, back=None):
    """A bevelled slab: a frustum whose top is `inset` smaller on every side. The faces are coloured by facing:
    the top, the front (-Y, toward the camera), the sides and the back."""
    back = back or side
    v = [Vector(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                             (x0 + inset, y0 + inset, z1), (x1 - inset, y0 + inset, z1), (x1 - inset, y1 - inset, z1),
                             (x0 + inset, y1 - inset, z1))]
    faces = [[4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    add_faces(k, v, faces, [top, front, side, back, side])


def frame(k, half, w, z0, z1, top, front, side, back=None, inset=0.008):
    """Four bars round the edge of a square of half-size `half`, `w` wide."""
    a, b = -half, half
    slab(k, a, a, b, a + w, z0, z1, inset, top, front, side, back)
    slab(k, a, b - w, b, b, z0, z1, inset, top, front, side, back)
    slab(k, a, a + w, a + w, b - w, z0, z1, inset, top, front, side, back)
    slab(k, b - w, a + w, b, b - w, z0, z1, inset, top, front, side, back)


@prop("plot_socket", "board", shadow=False, fit=True)
def plot_socket(k, rng):
    """A free plot: a sunken floor (the ground's colour, darker) inside a low stone kerb, bright L-brackets on the corners, a faint cross."""
    # the floor takes the ground's colour, darkened (the game tints it): the socket reads as a dip in the field
    slab(k, -0.47, -0.47, 0.47, 0.47, 0.0, 0.012, 0.0, "prop_tint", "prop_tint_deep", "prop_tint_deep")
    frame(k, 0.5, 0.07, 0.0, 0.032, "prop_stone", "prop_stone_dark", "prop_stone_dark", "prop_stone_light", inset=0.012)
    arm, w = 0.2, 0.065
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0 = -0.5 if sx < 0 else 0.5 - w
            y0 = -0.5 if sy < 0 else 0.5 - w
            xa = -0.5 if sx < 0 else 0.5 - arm
            ya = -0.5 if sy < 0 else 0.5 - arm
            slab(k, xa, y0, xa + arm, y0 + w, 0.0, 0.06, 0.012, "prop_marker", "prop_marker_shade", "prop_marker_shade")
            slab(k, x0, ya, x0 + w, ya + arm, 0.0, 0.06, 0.012, "prop_marker", "prop_marker_shade", "prop_marker_shade")
    slab(k, -0.09, -0.018, 0.09, 0.018, 0.0, 0.022, 0.005, "prop_marker_shade", "prop_stone_dark", "prop_stone_dark")
    slab(k, -0.018, -0.09, 0.018, 0.09, 0.0, 0.022, 0.005, "prop_marker_shade", "prop_stone_dark", "prop_stone_dark")


def plinth(k, top="prop_tint", mid="prop_tint_mid", dark="prop_tint_dark", deep="prop_tint_deep"):
    """A two-step bevelled plinth (the units stand on its top, ~0.06 up)."""
    slab(k, -0.49, -0.49, 0.49, 0.49, 0.0, 0.04, 0.03, mid, dark, deep, mid)
    slab(k, -0.43, -0.43, 0.43, 0.43, 0.04, 0.058, 0.018, top, mid, dark, top)


@prop("plot_plinth", "board", shadow=False, fit=True)
def plot_plinth(k, rng):
    plinth(k)


@prop("plot_plinth_ret", "board", shadow=False, fit=True)
def plot_plinth_ret(k, rng):
    """The retinue's plinth: a gold band round the step and gold studs on the corners."""
    plinth(k)
    frame(k, 0.47, 0.045, 0.03, 0.066, "prop_gold", "prop_gold_dark", "prop_gold_dark", "prop_gold")
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.ico((sx * 0.445, sy * 0.445, 0.07), 0.035, "prop_gold", R, sub=0)


@prop("plot_royal", "board", shadow=False, fit=True)
def plot_royal(k, rng):
    """The king's plot: a royal-purple plinth, a double gold frame and a gold crown inlaid on its near half."""
    slab(k, -0.49, -0.49, 0.49, 0.49, 0.0, 0.045, 0.03, "prop_royal", "prop_royal_dark", "prop_royal_dark", "prop_royal")
    slab(k, -0.43, -0.43, 0.43, 0.43, 0.045, 0.062, 0.015, "prop_royal", "prop_royal_dark", "prop_royal_dark", "prop_royal")
    frame(k, 0.47, 0.045, 0.03, 0.072, "prop_gold", "prop_gold_dark", "prop_gold_dark", "prop_gold")
    frame(k, 0.36, 0.022, 0.06, 0.07, "prop_gold", "prop_gold_dark", "prop_gold_dark", "prop_gold")
    # the crown, lying flat and facing the camera (its base toward -Y)
    cy, z0, z1 = -0.2, 0.062, 0.085
    slab(k, -0.2, cy - 0.11, 0.2, cy - 0.04, z0, z1, 0.008, "prop_gold", "prop_gold_dark", "prop_gold_dark")
    for x, tall in ((-0.17, 0.17), (0.0, 0.22), (0.17, 0.17)):
        v = [Vector(p) for p in ((x - 0.07, cy - 0.04, z0), (x + 0.07, cy - 0.04, z0), (x, cy - 0.04 + tall, z0),
                                 (x - 0.06, cy - 0.04, z1), (x + 0.06, cy - 0.04, z1), (x, cy - 0.06 + tall, z1))]
        add_faces(k, v, [[3, 4, 5], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]],
                  ["prop_gold", "prop_gold_dark", "prop_gold_dark", "prop_gold_dark"])
        k.ico((x, cy - 0.06 + tall, z1 + 0.01), 0.028, "prop_gold", R, sub=0)
    for x, c in ((-0.11, "red"), (0.0, "blue"), (0.11, "red")):
        k.ico((x, cy - 0.075, z1 + 0.004), 0.022, c, R, sub=0)
