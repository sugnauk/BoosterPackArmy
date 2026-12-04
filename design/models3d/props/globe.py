"""The conquest globe's landmarks (scripts/deck/globe_view.gd): one low-poly model per era of territory, standing on the
world where each army stood, and the army's marching shield.

- globe_temple  the ancient ages: a columned temple on a stepped base;
- globe_castle  the medieval: a keep between two round towers;
- globe_city    gunpowder to the world wars: a huddle of houses round a domed hall and a spire;
- globe_base    the modern and the future: a hangar, a radar dish and a mast on a pad;
- globe_army    your army: a round shield on a standard.

Each stands about 1 unit tall on a small plinth (the game scales them to a fixed size on screen). Their walls and roofs
are prop_tint greys: the game recolours them by the territory's state (gold open, blood a boss, steel yours, ash
passed, iron ahead), so they read at a glance on a phone; the stone, glass and trim stay fixed.
"""
import math

from props.lib import prop, cb, bx, tri2, add_faces, V

TINT, TINT_M, TINT_D, TINT_X = "prop_tint", "prop_tint_mid", "prop_tint_dark", "prop_tint_deep"
R = "root"


def plinth(k, r=0.5, h=0.08):
    k.cyl(V(0, 0, 0), V(0, 0, h), r, r * 0.94, sides=8, color="prop_stone_dark", bone=R, twist=math.pi / 8)
    k.cyl(V(0, 0, h), V(0, 0, h + 0.03), r * 0.9, r * 0.86, sides=8, color=TINT_X, bone=R, twist=math.pi / 8)
    return h + 0.03


def gable(k, x0, x1, y0, y1, z, h, col, end):
    """A pitched roof along X over y0..y1 from height z, its ridge h higher; the gable ends in `end`."""
    ym = (y0 + y1) / 2
    v = [V(x0, y0, z), V(x1, y0, z), V(x1, ym, z + h), V(x0, ym, z + h), V(x0, y1, z), V(x1, y1, z)]
    add_faces(k, v, [[0, 1, 2, 3], [3, 2, 5, 4], [0, 3, 4], [1, 5, 2], [0, 4, 5, 1]], [col, col, end, end, col])


@prop("globe_temple", "globe")
def globe_temple(k, rng):
    z = plinth(k)
    cb(k, (0, 0, z + 0.05), (0.8, 0.56, 0.1), "prop_stone_light", bevel=0.15)
    cb(k, (0, 0, z + 0.13), (0.7, 0.46, 0.07), "prop_stone_light", bevel=0.15)
    z += 0.165
    for x in (-0.27, -0.09, 0.09, 0.27):
        for y in (-0.17, 0.17):
            k.cyl(V(x, y, z), V(x, y, z + 0.42), 0.04, 0.035, sides=6, color=TINT, bone=R)
    k.box(V(0, 0, z + 0.32), (0.5, 0.26, 0.3), TINT_M, R)  # the cella
    cb(k, (0, 0, z + 0.46), (0.68, 0.44, 0.08), TINT, bevel=0.2)
    gable(k, -0.36, 0.36, -0.24, 0.24, z + 0.5, 0.17, TINT_D, TINT)
    bx(k, (0.37, 0, z + 0.58), (0.02, 0.18, 0.06), "prop_gold")  # a gilded acroterion


@prop("globe_castle", "globe")
def globe_castle(k, rng):
    z = plinth(k)
    cb(k, (0, 0.02, z + 0.24), (0.42, 0.36, 0.48), TINT, bevel=0.08)  # the keep
    for x in (-0.15, -0.05, 0.05, 0.15):
        for y in (-0.15, 0.19):
            bx(k, (x, y, z + 0.52), (0.07, 0.06, 0.08), TINT)
    bx(k, (0, -0.17, z + 0.1), (0.12, 0.02, 0.2), "prop_char")  # the gate
    bx(k, (0, -0.17, z + 0.34), (0.06, 0.02, 0.08), "prop_char")
    for s in (-1, 1):
        k.cyl(V(s * 0.3, -0.06, z), V(s * 0.3, -0.06, z + 0.62), 0.12, 0.11, sides=8, color=TINT_M, bone=R)
        k.cyl(V(s * 0.3, -0.06, z + 0.62), V(s * 0.3, -0.06, z + 0.66), 0.14, 0.14, sides=8, color=TINT, bone=R)
        k.cyl(V(s * 0.3, -0.06, z + 0.66), V(s * 0.3, -0.06, z + 0.92), 0.14, 0.0, sides=8, color=TINT_D, bone=R)
        bx(k, (s * 0.3, -0.18, z + 0.42), (0.03, 0.01, 0.07), "prop_char")
    k.cyl(V(0.3, -0.06, z + 0.92), V(0.3, -0.06, z + 1.04), 0.008, 0.008, sides=4, color="prop_bark_dark", bone=R)
    tri2(k, (0.3, -0.06, z + 1.04), (0.3, -0.06, z + 0.97), (0.42, -0.06, z + 1.0), "prop_gold", t=0.01)


@prop("globe_city", "globe")
def globe_city(k, rng):
    z = plinth(k, r=0.52)
    houses = [(-0.26, -0.18, 0.18, 0.16, 0.22), (-0.24, 0.14, 0.2, 0.18, 0.28), (0.25, -0.2, 0.18, 0.16, 0.2),
              (0.27, 0.15, 0.16, 0.2, 0.34), (0.02, -0.28, 0.22, 0.12, 0.16)]
    for x, y, w, d, h in houses:
        k.box(V(x, y, z + h / 2), (w, d, h), TINT_M, R)
        gable(k, x - w / 2 - 0.01, x + w / 2 + 0.01, y - d / 2 - 0.01, y + d / 2 + 0.01, z + h, 0.08, TINT_D, TINT_M)
        bx(k, (x, y - d / 2 - 0.006, z + h * 0.55), (w * 0.3, 0.01, 0.05), "prop_char")
    cb(k, (0, 0.04, z + 0.2), (0.3, 0.3, 0.4), TINT, bevel=0.1)  # the hall
    for i, (r0, r1, zz) in enumerate(((0.15, 0.14, 0.4), (0.14, 0.1, 0.48), (0.1, 0.04, 0.54))):
        k.cyl(V(0, 0.04, z + zz), V(0, 0.04, z + zz + 0.08), r0, r1, sides=8, color=TINT_D, bone=R)
    k.cyl(V(0, 0.04, z + 0.62), V(0, 0.04, z + 0.7), 0.012, 0.0, sides=4, color="prop_gold", bone=R)
    k.box(V(0.12, 0.25, z + 0.3), (0.08, 0.08, 0.6), TINT, R)  # the spire
    k.cyl(V(0.12, 0.25, z + 0.6), V(0.12, 0.25, z + 0.85), 0.065, 0.0, sides=4, color=TINT_D, bone=R,
          twist=math.pi / 4)


@prop("globe_base", "globe")
def globe_base(k, rng):
    z = plinth(k, r=0.52)
    k.cyl(V(-0.05, -0.05, z), V(-0.05, -0.05, z + 0.012), 0.2, 0.2, sides=10, color="prop_concrete", bone=R)
    bx(k, (-0.05, -0.05, z + 0.016), (0.16, 0.03, 0.004), "prop_marker")  # the helipad's H
    for s in (-1, 1):
        bx(k, (-0.05 + s * 0.065, -0.05, z + 0.016), (0.03, 0.14, 0.004), "prop_marker")
    # the hangar: a half drum along X
    n = 6
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        p0 = V(0, 0.2 + math.cos(a0) * 0.16, z + math.sin(a0) * 0.2)
        p1 = V(0, 0.2 + math.cos(a1) * 0.16, z + math.sin(a1) * 0.2)
        add_faces(k, [p0 + V(-0.3, 0, 0), p0 + V(0.3, 0, 0), p1 + V(0.3, 0, 0), p1 + V(-0.3, 0, 0)], [[0, 1, 2, 3]],
                  [TINT if i % 2 else TINT_M])
    ends = [V(0, 0.2 + math.cos(math.pi * i / n) * 0.16, z + math.sin(math.pi * i / n) * 0.2) for i in range(n + 1)]
    for sx in (-0.3, 0.3):
        add_faces(k, [e + V(sx, 0, 0) for e in ends], [list(range(n + 1))], [TINT_D])
    bx(k, (-0.301, 0.2, z + 0.07), (0.01, 0.16, 0.14), "prop_char")
    # the radar: a dish on a post
    k.cyl(V(0.28, -0.22, z), V(0.28, -0.22, z + 0.32), 0.025, 0.02, sides=6, color="prop_steel_dark", bone=R)
    k.cyl(V(0.28, -0.25, z + 0.38), V(0.28, -0.14, z + 0.3), 0.15, 0.04, sides=8, color=TINT, bone=R)
    # the mast with a light
    k.cyl(V(-0.32, -0.28, z), V(-0.32, -0.28, z + 0.75), 0.018, 0.01, sides=4, color="prop_steel", bone=R)
    cb(k, (-0.32, -0.28, z + 0.77), (0.05, 0.05, 0.05), "glow_red", bevel=0.3)


@prop("globe_army", "globe")
def globe_army(k, rng):
    k.cyl(V(0, 0.04, 0), V(0, 0.04, 1.0), 0.025, 0.02, sides=6, color="prop_bark_dark", bone=R)
    k.cyl(V(0, 0.04, 1.0), V(0, 0.04, 1.1), 0.04, 0.0, sides=4, color="prop_gold", bone=R)
    c = V(0, -0.02, 0.62)
    k.cyl(c + V(0, 0.03, 0), c + V(0, -0.01, 0), 0.36, 0.36, sides=12, color="prop_gold", bone=R)
    k.cyl(c + V(0, -0.01, 0), c + V(0, -0.03, 0), 0.3, 0.3, sides=12, color=TINT, bone=R)
    k.cyl(c + V(0, -0.03, 0), c + V(0, -0.08, 0), 0.09, 0.04, sides=8, color="prop_gold", bone=R)
    for a in (0.0, math.pi / 2):  # a cross on the face
        d = V(math.cos(a), 0, math.sin(a)) * 0.27
        k.beam(c - d + V(0, -0.035, 0), c + d + V(0, -0.035, 0), 0.06, 0.01, "prop_gold", R, up=(0, -1, 0))
    k.cyl(V(0, 0.04, 0), V(0, 0.04, 0.05), 0.12, 0.1, sides=6, color="prop_stone_dark", bone=R)
