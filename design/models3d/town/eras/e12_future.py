"""Era 12, the Future: white composite and dark glass, rounded pods, cyan and magenta light strips, hovering
platforms on glowing pylons, domes of greenery, solar fins, drones.
Signatures: homes = a stack of hab pods round a core; food = hydroponic domes; workshop = a fabricator with robot
arms and a glowing forge ring; market = a sky plaza with floating holo signs; barracks = an armour bay with a mech
and a landing pad; decor = a holo tree; wonder = the arcology spire with floating rings."""
import math

from town.lib import (V, add_faces, blk, building, bush, bx, cb, cone, cyl, dome, on_wall, pad, pole, quad2, style,
                      tree)

ERA = "future"
style(ERA, pad="t_panel_dark", road="light")
Z = 0.05
W, W_D, DK, GL = "t_white", "t_white_shade", "t_panel_dark", "t_glass_dark"
CY, PK, LM = "glow_neon_cyan", "glow_pink", "glow_lime"


def strip(k, face, plane, a0, a1, z, col=CY, h=0.03):
    on_wall(k, face, (a0 + a1) / 2, z, a1 - a0, h, col, plane, depth=0.04, out=0.01)


def ring(k, c, r, z, col=CY, w=0.04, sides=16, t=0.06):
    """A hollow light band (an annulus with an outer wall), never a filled disc."""
    vs, fs = [], []
    for i in range(sides):
        a = 2 * math.pi * i / sides
        ca, sa = math.cos(a), math.sin(a)
        vs += [V(c[0] + ca * r, c[1] + sa * r, z), V(c[0] + ca * r, c[1] + sa * r, z + w),
               V(c[0] + ca * (r - t), c[1] + sa * (r - t), z + w)]
    for i in range(sides):
        j = (i + 1) % sides
        fs += [[3 * i, 3 * j, 3 * j + 1, 3 * i + 1], [3 * i + 1, 3 * j + 1, 3 * j + 2, 3 * i + 2]]
    add_faces(k, vs, fs, [col] * len(fs))


def pod(k, c, r, h, col=W, glass=GL, glow=CY):
    """A capsule: a rounded cylinder with a glass band and a light ring."""
    c = V(*c)
    cyl(k, c, c + V(0, 0, h), r, col, sides=12)
    dome(k, c + V(0, 0, h), r, col, sides=12, rings=2, squash=0.5)
    cyl(k, c + V(0, 0, h * 0.35), c + V(0, 0, h * 0.75), r + 0.01, glass, sides=12)
    cyl(k, c + V(0, 0, h * 0.18), c + V(0, 0, h * 0.22), r + 0.015, glow, sides=12)


def pylon(k, c, h, col=DK, glow=CY):
    c = V(*c)
    cyl(k, c, c + V(0, 0, h), 0.06, col, r1=0.04, sides=6)
    cyl(k, c + V(0, 0, h * 0.5), c + V(0, 0, h * 0.5 + 0.05), 0.07, glow, sides=6)


def drone(k, c, col=W):
    c = V(*c)
    cb(k, c, (0.12, 0.12, 0.05), col, bevel=0.4)
    for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        cyl(k, c + V(dx * 0.09, dy * 0.09, 0.02), c + V(dx * 0.09, dy * 0.09, 0.025), 0.05, CY, sides=6)


def solar(k, c, n=3, w=0.4, col="t_glass"):
    c = V(*c)
    for i in range(n):
        p = c + V(i * (w + 0.05), 0, 0)
        pole(k, p, p + V(0, 0, 0.2), 0.02, DK)
        quad2(k, p + V(-w / 2, -0.15, 0.15), p + V(w / 2, -0.15, 0.15), p + V(w / 2, 0.15, 0.3), p + V(-w / 2, 0.15, 0.3),
              "t_glass", t=0.02)


@building(ERA, "homes")
def homes(k, lvl, rng, L):
    pad(k, L, DK, col2="t_panel")
    # hab pods clustered round a white core that grows up; the pods cantilever out with glowing rings
    h = (0.9, 1.5, 2.1)[lvl - 1]
    cyl(k, (0, 0.1, Z), (0, 0.1, Z + h), 0.25, W, sides=10)
    ring(k, (0, 0.1), 0.27, Z + h - 0.06, CY)
    pods = [(-0.4, -0.25, 0.0), (0.4, -0.15, 0.25)]
    if lvl >= 2:
        pods += [(-0.3, 0.5, 0.65), (0.35, 0.45, 0.85)]
    if lvl == 3:
        pods += [(-0.35, -0.3, 1.25), (0.3, -0.2, 1.5)]
    for i, (x, y, z) in enumerate(pods):
        if z > 0.1:
            pole(k, (0, 0.1, Z + z + 0.1), (x, y, Z + z + 0.1), 0.06, W_D)
        pod(k, (x, y, Z + z), 0.25, 0.32, glow=(CY, PK)[i % 2])
    dome(k, (0, 0.1, Z + h), 0.25, "t_glass", sides=10, rings=2)
    on_wall(k, "f", 0, Z, 0.18, 0.28, CY, -0.14, depth=0.03)
    pylon(k, (0.8, -0.8, Z), 0.6)
    if lvl >= 2:
        drone(k, (0.6, -0.5, Z + h + 0.2))
    bush(k, (-0.8, -0.75, Z), 0.6, "t_leaf_light", "t_jade")


@building(ERA, "food")
def food(k, lvl, rng, L):
    pad(k, L, DK, col2="t_panel")
    # hydroponic domes full of green, a vertical farm tower at L3, water tanks
    domes = [(-0.9, -0.8, 0.8), (0.9, 0.9, 0.7)]
    if lvl >= 2:
        domes += [(0.9, -0.9, 0.6), (-0.9, 0.9, 0.6)]
    for (x, y, r) in domes:
        cyl(k, (x, y, Z), (x, y, Z + 0.12), r + 0.05, W, sides=14)
        ring(k, (x, y), r + 0.06, Z + 0.12, LM)
        for i in range(5):
            a = i * 2 * math.pi / 5
            bush(k, (x + math.cos(a) * r * 0.5, y + math.sin(a) * r * 0.5, Z + 0.12), r * 0.7, "t_leaf_light", "t_leaf")
        dome(k, (x, y, Z + 0.12), r, "t_glass", sides=14, rings=4)
        for i in range(4):
            a = i * math.pi / 2 + math.pi / 4
            pole(k, (x + math.cos(a) * r, y + math.sin(a) * r, Z + 0.12), (x, y, Z + 0.12 + r), 0.015, W)
    if lvl == 1:
        for i in range(3):
            pod(k, (0.6 + i * 0.4, -1.0, Z), 0.16, 0.4, glow=LM)
    if lvl == 3:
        # the vertical farm: stacked green trays on a white frame
        for i in range(5):
            z = Z + i * 0.45
            blk(k, -0.4, -0.4, z, 0.4, 0.4, z + 0.06, W)
            bush(k, (0, 0, z + 0.06), 0.8, "t_leaf_light", "t_leaf")
            strip(k, "f", -0.4, -0.4, 0.4, z + 0.06, LM)
        for (x, y) in ((-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)):
            pole(k, (x, y, Z), (x, y, Z + 2.3), 0.03, W_D)
        blk(k, -0.45, -0.45, Z + 2.3, 0.45, 0.45, Z + 2.36, W)
        drone(k, (0.7, -0.2, Z + 1.6))
    else:
        cyl(k, (0, 0, Z), (0, 0, Z + 0.6), 0.22, W, sides=10)
        ring(k, (0, 0), 0.23, Z + 0.45, LM)


@building(ERA, "workshop")
def workshop(k, lvl, rng, L):
    pad(k, L, DK, col2="t_panel")
    # the fabricator: a low white hall with a dark glass front, a glowing forge ring, robot arms over a build cradle
    x0, x1, y0, y1 = -1.8, 0.3, 0.3, 1.8
    blk(k, x0, y0, Z, x1, y1, Z + 0.7, W, bevel=0.0)
    on_wall(k, "f", (x0 + x1) / 2, Z + 0.05, 1.9, 0.45, GL, y0, depth=0.04)
    strip(k, "f", y0, x0, x1, Z + 0.55, CY)
    strip(k, "r", x1, y0, y1, Z + 0.55, CY)
    blk(k, x0 + 0.1, y0 + 0.1, Z + 0.7, x1 - 0.1, y1 - 0.1, Z + 0.78, W_D)
    solar(k, (x0 + 0.35, 1.0, Z + 0.78), n=(2, 3, 4)[lvl - 1], w=0.38)
    # the build cradle and the forge ring
    c = V(0.9, -0.7, Z)
    blk(k, c.x - 0.5, c.y - 0.5, Z, c.x + 0.5, c.y + 0.5, Z + 0.1, "t_steel")
    rr = (0.5, 0.6, 0.7)[lvl - 1]
    n = 16
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        pole(k, c + V(math.cos(a0) * rr, 0, 0.2 + rr + math.sin(a0) * rr),
             c + V(math.cos(a1) * rr, 0, 0.2 + rr + math.sin(a1) * rr), 0.06, PK if i % 2 else "t_steel")
    cb(k, c + V(0, 0, 0.35), (0.3, 0.3, 0.3), "t_iron_light", bevel=0.2)
    # robot arms
    for s in (-1, 1) if lvl >= 2 else (-1,):
        b = c + V(s * 0.75, 0.55, 0)
        cyl(k, b, b + V(0, 0, 0.2), 0.1, "t_paint_yel", sides=8)
        pole(k, b + V(0, 0, 0.2), b + V(-s * 0.2, -0.1, 0.65), 0.06, "t_paint_yel")
        pole(k, b + V(-s * 0.2, -0.1, 0.65), b + V(-s * 0.5, -0.45, 0.45), 0.05, "t_paint_yel")
        cb(k, b + V(-s * 0.52, -0.48, 0.42), (0.07, 0.07, 0.07), CY, bevel=0.3)
    if lvl == 3:
        pylon(k, (-1.6, -1.6, Z), 1.2, glow=PK)
        drone(k, (0.2, -1.4, Z + 1.0))
        drone(k, (1.5, 0.6, Z + 1.3))


@building(ERA, "market")
def market(k, lvl, rng, L):
    pad(k, L, DK, col2="t_panel")
    # the sky plaza: a hovering disc platform on light pylons, kiosks, floating holo signs; it stacks a second deck
    cyl(k, (0, 0, Z), (0, 0, Z + 0.04), 1.6, "t_panel", sides=20)
    ring(k, (0, 0), 1.62, Z + 0.02, CY, 0.03, 20)
    for i in range(3):
        a = i * 2 * math.pi / 3 + 0.5
        cyl(k, (math.cos(a) * 0.9, math.sin(a) * 0.9, Z + 0.04), (math.cos(a) * 0.9, math.sin(a) * 0.9, Z + 0.6), 0.14, W,
            sides=8)
        cyl(k, (math.cos(a) * 0.9, math.sin(a) * 0.9, Z + 0.6), (math.cos(a) * 0.9, math.sin(a) * 0.9, Z + 0.68), 0.25,
            (CY, PK, LM)[i], sides=8)
    deck = Z + (0.9, 0.9, 0.9)[lvl - 1]
    cyl(k, (0, 0, deck), (0, 0, deck + 0.12), 1.3, W, r1=1.35, sides=20)
    ring(k, (0, 0), 1.36, deck + 0.04, PK)
    pylon(k, (0, 0, Z), 0.9, glow=PK)
    # holo signs hovering over the deck
    for i, (x, y) in enumerate(((-0.6, -0.4), (0.5, -0.5), (0.0, 0.6))):
        pod(k, (x, y, deck + 0.12), 0.2, 0.3, glow=(CY, PK, LM)[i])
        quad2(k, (x - 0.2, y - 0.2, deck + 0.75), (x + 0.2, y - 0.2, deck + 0.75), (x + 0.2, y - 0.2, deck + 0.95),
              (x - 0.2, y - 0.2, deck + 0.95), (CY, PK, LM)[i], t=0.01)
    if lvl >= 2:
        d2 = deck + 1.1
        for i in range(3):
            a = i * 2 * math.pi / 3
            pole(k, (math.cos(a) * 0.5, math.sin(a) * 0.5, deck + 0.12), (math.cos(a) * 0.5, math.sin(a) * 0.5, d2), 0.04,
                 W_D)
        cyl(k, (0, 0, d2), (0, 0, d2 + 0.1), 0.85, W, sides=16)
        ring(k, (0, 0), 0.86, d2 + 0.03, CY)
        dome(k, (0, 0, d2 + 0.1), 0.6, "t_glass", sides=16, rings=3, squash=0.6)
    if lvl == 3:
        for (x, y, z) in ((1.5, -1.2, 1.5), (-1.4, 1.2, 1.9), (1.2, 1.3, 2.3)):
            drone(k, (x, y, Z + z))
        quad2(k, (-0.6, -1.4, Z + 2.2), (0.6, -1.4, Z + 2.2), (0.6, -1.4, Z + 2.6), (-0.6, -1.4, Z + 2.6), PK, t=0.01)
        pylon(k, (0, -1.4, Z), 2.2, glow=PK)


@building(ERA, "barracks")
def barracks(k, lvl, rng, L):
    pad(k, L, DK, col2="t_panel")
    # the armour bay: a bunker hangar with a glowing door, a mech standing guard, a landing pad with a dropship
    x0, x1, y0, y1 = -1.8, 0.2, 0.4, 1.8
    blk(k, x0, y0, Z, x1, y1, Z + 0.8, W_D, taper=(0.92, 0.9))
    on_wall(k, "f", -0.8, Z, 1.0, 0.6, DK, y0 + 0.05)
    for i in range(4):
        strip(k, "f", y0 + 0.04, -1.25, -0.35, Z + 0.1 + i * 0.13, PK, 0.02)
    strip(k, "f", y0 + 0.05, x0 + 0.1, x1 - 0.1, Z + 0.7, CY)
    # landing pad
    cyl(k, (1.1, 0.9, Z), (1.1, 0.9, Z + 0.08), 0.75, "t_panel", sides=12)
    ring(k, (1.1, 0.9), 0.76, Z + 0.06, LM, 0.03, 12)
    ring(k, (1.1, 0.9), 0.35, Z + 0.081, LM, 0.005, 12)
    # the mech: two legs, a box body, gun arms, a glowing visor
    m = V(-0.6, -0.9, Z)
    s = (0.9, 1.05, 1.2)[lvl - 1]
    for d in (-0.15, 0.15):
        pole(k, m + V(d, 0, 0), m + V(d * 1.3, 0.05, 0.35 * s), 0.08 * s, DK)
        pole(k, m + V(d * 1.3, 0.05, 0.35 * s), m + V(d, 0, 0.62 * s), 0.08 * s, DK)
        cb(k, m + V(d, -0.04, 0.04), (0.14 * s, 0.2 * s, 0.07 * s), DK, bevel=0.2)
    cb(k, m + V(0, 0, 0.78 * s), (0.42 * s, 0.32 * s, 0.3 * s), W, bevel=0.25)
    bx(k, m + V(0, -0.165 * s, 0.84 * s), (0.22 * s, 0.01, 0.05 * s), PK)
    for d in (-1, 1):
        pole(k, m + V(d * 0.26 * s, 0, 0.8 * s), m + V(d * 0.28 * s, -0.35 * s, 0.7 * s), 0.07 * s, "t_steel")
    if lvl >= 2:
        # the dropship on the pad
        p = V(1.1, 0.9, Z + 0.25)
        cb(k, p, (0.8, 0.32, 0.2), W, bevel=0.35)
        cb(k, p + V(-0.25, 0, 0.12), (0.25, 0.22, 0.1), GL, bevel=0.35)
        for d in (-1, 1):
            bx(k, p + V(0.1, d * 0.35, 0), (0.35, 0.3, 0.04), W_D)
            cyl(k, p + V(0.3, d * 0.45, -0.05), p + V(0.3, d * 0.45, 0.05), 0.1, CY, sides=8)
    if lvl == 3:
        for i in range(3):
            pylon(k, (-1.7 + i * 0.6, -1.7, Z), 0.9, glow=PK)
        cone(k, (-0.8, 1.1, Z + 0.8), 0.25, 0.6, DK, sides=6)
        cyl(k, (-0.8, 1.1, Z + 1.35), (-0.8, 1.1, Z + 1.45), 0.08, PK, sides=6)


@building(ERA, "decor")
def decor(k, lvl, rng, L):
    pad(k, L, DK, col2="t_panel")
    # a holo tree: a white planter, a stylised glowing trunk and a cloud of light leaves
    cyl(k, (0, 0, Z), (0, 0, Z + 0.18), 0.4, W, sides=12)
    ring(k, (0, 0), 0.41, Z + 0.14, CY)
    h = (0.6, 0.8, 1.0)[lvl - 1]
    pole(k, (0, 0, Z + 0.18), (0, 0, Z + 0.18 + h), 0.05, "t_jade")
    cols = (CY, LM, PK)
    for i in range(3 + 2 * lvl):
        a = i * 2.4
        r = 0.18 + (i % 3) * 0.08
        cb(k, (math.cos(a) * r, math.sin(a) * r, Z + 0.25 + h + (i % 3) * 0.1), (0.2, 0.2, 0.16), cols[i % 3], bevel=0.4,
           rot=(0, 0, i * 20))
    if lvl == 3:
        for (x, y) in ((-0.75, -0.75), (0.75, 0.75)):
            pylon(k, (x, y, Z), 0.6, glow=PK)


@building(ERA, "hero_monument")
def hero_monument(k, lvl, rng, L):
    pad(k, L, DK, col2="t_panel")
    # a floating plinth: a dark base, a hovering white slab over a light gap
    w = (0.32, 0.36, 0.4)[lvl - 1]
    blk(k, -w - 0.15, -w - 0.15, Z, w + 0.15, w + 0.15, Z + 0.12, DK)
    ring(k, (0, 0), w * 0.9, Z + 0.12, CY, 0.08, 10)
    blk(k, -w, -w, Z + 0.25, w, w, Z + 0.55, W)
    strip(k, "f", -w, -w, w, Z + 0.4, CY)
    if lvl >= 2:
        for (x, y) in ((-0.8, -0.8), (0.8, -0.8), (0.8, 0.8)):
            pylon(k, (x, y, Z), 0.5, glow=PK)
    if lvl == 3:
        cyl(k, (0, 0, Z + 1.5), (0, 0, Z + 1.54), 0.45, CY, sides=14)
    k.meta["statue"] = (0, 0, Z + 0.55)


@building(ERA, "wonder")
def wonder(k, lvl, rng, L):
    """The arcology: a tapering white spire with dark glass bands and light strips, sky-garden rings floating round
    it, hovering platforms and a beacon. It grows from a squat base (L1) to a spire with one ring (L2) and three
    rings plus traffic (L3)."""
    pad(k, L, DK, col2="t_panel")
    cyl(k, (0, 0, Z), (0, 0, Z + 0.05), 2.7, "t_panel", sides=24)
    ring(k, (0, 0), 2.72, Z + 0.03, CY, 0.03, 24)
    H = (2.0, 4.4, 5.8)[lvl - 1]
    segs = 6
    for i in range(segs):
        z0, z1 = Z + H * i / segs, Z + H * (i + 1) / segs
        r0, r1 = 1.25 * (1 - 0.7 * i / segs), 1.25 * (1 - 0.7 * (i + 1) / segs)
        if lvl == 1:
            r0, r1 = 1.4 * (1 - 0.3 * i / segs), 1.4 * (1 - 0.3 * (i + 1) / segs)
        cyl(k, (0, 0, z0), (0, 0, z1), r0, W if i % 2 == 0 else GL, r1=r1, sides=14)
        cyl(k, (0, 0, z1 - 0.04), (0, 0, z1), r1 + 0.03, (CY, PK)[i % 2], sides=14)
    top = Z + H
    if lvl == 1:
        dome(k, (0, 0, top), 0.95, "t_glass", sides=14, rings=3, squash=0.5)
        for (x, y) in ((-2.0, -1.8), (2.0, -1.8), (-2.0, 1.8)):
            pylon(k, (x, y, Z), 1.2)
        return
    pole(k, (0, 0, top), (0, 0, top + 1.0), 0.06, W)
    cb(k, (0, 0, top + 1.05), (0.14, 0.14, 0.14), PK, bevel=0.4)
    rings = [(0.5, 1.7)] if lvl == 2 else [(0.32, 1.9), (0.56, 1.55), (0.8, 1.15)]
    for (f, r) in rings:
        z = Z + H * f
        cyl(k, (0, 0, z), (0, 0, z + 0.12), r, W, r1=r - 0.05, sides=24)
        ring(k, (0, 0), r + 0.01, z + 0.03, CY, 0.04, 24)
        for i in range(8):
            a = i * math.pi / 4 + 0.2
            bush(k, (math.cos(a) * (r - 0.25), math.sin(a) * (r - 0.25), z + 0.12), 0.5, "t_leaf_light", "t_jade")
        for i in range(3):
            a = i * 2 * math.pi / 3 + 0.4
            pole(k, (math.cos(a) * 0.6, math.sin(a) * 0.6, z + 0.06), (math.cos(a) * (r - 0.1), math.sin(a) * (r - 0.1),
                                                                         z + 0.06), 0.04, W_D)
    for (x, y) in ((-2.2, -2.2), (2.2, -2.2), (2.2, 2.2)):
        pylon(k, (x, y, Z), 1.4, glow=PK)
    if lvl == 3:
        for (x, y, z) in ((-2.1, 0.5, 2.4), (1.8, -1.0, 3.2), (0.6, 2.2, 1.8), (-1.2, -2.0, 3.8)):
            drone(k, (x, y, Z + z))
        cyl(k, (2.0, -1.0, Z + 1.0), (2.0, -1.0, Z + 1.08), 0.45, W, sides=12)
        ring(k, (2.0, -1.0), 0.46, Z + 1.02, LM)
