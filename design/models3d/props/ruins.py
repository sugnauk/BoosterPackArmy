"""Ruined buildings: the Town's era buildings (design/models3d/town) rebuilt for the battlefield, battle-damaged.

Every one of the 13 town eras gives three ruins, made from its own Town buildings so they match that era's camp and
walls (props/eras.py):

- ruin_house@<era>  a home (the town's homes): hamlets and villages;
- ruin_farm@<era>   a farmstead (food) with its burnt crop rows: plains and river crossings;
- ruin_hall@<era>   a bigger building (the workshop, market or barracks): a fortress's outskirts, a ruined city.

Each takes the level of its town type with the most building in it (walls and roofs, not yards) that fits a triangle
cap, so a ruin is a building, not an empty yard.

The damage pass works on the building's pieces (one kit primitive each). A jagged break line, low in breaches and high
on one surviving corner, decides what stands: pieces above it are gone, pieces it crosses are sheared off at it, and big
slabs it crosses are first split into blocks, so walls end in broken courses. Roofs fall in (a few charred rafters stay),
timber and thatch are burnt black, soot creeps up the plaster, lit windows go dark, trees burn to stumps, crops to
stubble, and the fallen masonry lies in heaps round the walls. From the Napoleonic era on, shells have blown holes
through the walls and left a crater beside the house. The town's lot slab is left out (the ruin stands on the field).

The game places them out of the fighting lanes (scripts/deck/deck_field.gd); burning ones get the era's fire beside
them. They aren't destructible. Scale: prop units (1 unit = 16 sim px; a soldier is ~1.2 tall): a town unit is RS.
"""
import glob
import importlib
import math
import os

from mathutils import Vector

import kit
from props.lib import prop, cb, bx, pole
from town import lib as T

kit.PALETTE.update(T.PALETTE_EXTRA)

ERAS = T.ERAS
SHELLED = ERAS[ERAS.index("napoleon"):]  # gunpowder and later: shell holes and craters
RS = 1.35  # town units -> prop units (the town's soldier is ~1.0 tall, the battlefield's ~1.2; houses a little roomier)
KINDS = {  # kind -> ([(town type, level) candidates], the most triangles a candidate may have)
    "ruin_house": ([("homes", 2), ("homes", 3)], 1800),
    "ruin_farm": ([("food", 1), ("food", 2), ("food", 3), ("homes", 1)], 3500),
    "ruin_hall": ([(t, l) for t in ("workshop", "market", "barracks") for l in (2, 3)], 3000),
}
TRI_BUDGET = 1100  # small details are dropped until the ruin fits

ROOF = {"t_thatch", "t_thatch_dark", "t_terracotta", "t_terracotta_dark", "t_roof_grey", "t_roof_grey_dark", "t_slate",
        "t_slate_dark", "t_copper", "t_copper_dark", "t_shingle", "t_reed", "t_hide", "t_hide_dark", "t_hide_paint"}
WOOD = {"t_log", "t_log_dark", "t_log_end", "t_plank", "t_plank_dark", "t_thatch", "t_thatch_dark", "t_reed", "t_shingle",
        "t_trunk", "t_trunk_dark", "t_hay", "t_lacquer", "t_lacquer_dark"}
FOLIAGE = {"t_leaf", "t_leaf_dark", "t_leaf_light", "t_pine", "t_pine_dark", "t_blossom", "t_blossom_dark", "t_palm",
           "t_vine", "t_grape", "t_flower_red", "t_flower_yel", "t_grass", "t_grass_dark", "t_grass_light", "t_smoke",
           "t_smoke_light", "t_smoke_dark", "t_water", "t_water_deep", "t_water_light", "t_foam", "t_paddy"}
CROP = {"t_crop", "t_crop_dark", "t_crop_green", "t_rice"}
CLOTH = {c for c in T.PALETTE_EXTRA if c.startswith("t_cloth_")}
DARK_WINDOW = "t_window"
CHAR, CHAR2, SOOT = "prop_char", "prop_ash", "prop_scorch_mid"
RUBBLE_EARTH = ("prop_mud", "prop_mud_dark")

_loaded = []


def _eras():
    """Import the town's era modules once (they register their builders in town.lib.BUILDINGS)."""
    if not _loaded:
        here = os.path.dirname(T.__file__)
        for path in sorted(glob.glob(os.path.join(here, "eras", "e*.py"))):
            _loaded.append(importlib.import_module("town.eras." + os.path.basename(path)[:-3]))
    return _loaded


class Rec(kit.Kit):
    """A kit that remembers its primitives: each add() call is one piece (a block, a beam, a roof plane...)."""

    def __init__(self):
        super().__init__()
        self.pieces = []

    def add(self, verts, faces, color, bone):
        v0, f0 = len(self.v), len(self.f)
        super().add(verts, faces, color, bone)
        self.pieces.append({"v": [p.copy() for p in self.v[v0:]], "f": [[i - v0 for i in fa] for fa in self.f[f0:]],
                            "c": color})


def _mass(pieces):
    """How much building there is: the volume of the pieces standing above knee height (not trees or crops)."""
    m = 0.0
    for P in pieces:
        if P["c"] in FOLIAGE or P["c"] in CROP:
            continue
        lo, hi = _bounds(P["v"])
        if hi.z > 0.65:
            m += (hi.x - lo.x) * (hi.y - lo.y) * (hi.z - lo.z)
    return m


def pick(era, kind):
    """The candidate with the most building in it, under the kind's triangle cap."""
    cands, cap = KINDS[kind]
    best, score = [], -1.0
    for typ, lvl in cands:
        P = town_pieces(era, typ, lvl)
        tris = sum(_tris(Q) for Q in P)
        if not P or tris > cap:
            continue
        m = _mass(P)
        if m > score:
            best, score = P, m
    return best


def town_pieces(era, typ, lvl):
    """The town building's pieces in prop units, its lot slab left out, standing on z = 0."""
    mods = _eras()
    fn = T.BUILDINGS.get((era, typ))
    if not fn:
        return []
    saved = [(m, m.__dict__.get("pad")) for m in mods]
    lot = [0.05]

    def no_pad(k, L, col, inset=0.06, h=0.05, **kw):
        lot[0] = h
        return h
    for m, _ in saved:
        if "pad" in m.__dict__:
            m.pad = no_pad
    try:
        r = Rec()
        fn(r, lvl, T.rnd(sum(map(ord, era + typ)) * 7 + lvl), T.footprint(typ, lvl))
    finally:
        for m, p in saved:
            if p is not None:
                m.pad = p
    out = []
    for P in r.pieces:
        vs = [Vector((p.x * RS, p.y * RS, (p.z - lot[0]) * RS)) for p in P["v"]]
        if max(p.z for p in vs) < 0.06:
            continue  # flat ground work (paths, yards, field soil): the battlefield's own ground shows instead
        out.append({"v": vs, "f": P["f"], "c": P["c"]})
    return out


def _bounds(vs):
    return (Vector((min(p.x for p in vs), min(p.y for p in vs), min(p.z for p in vs))),
            Vector((max(p.x for p in vs), max(p.y for p in vs), max(p.z for p in vs))))


def _normal(vs, fa):
    a, b, c = vs[fa[0]], vs[fa[1]], vs[fa[2]]
    n = (b - a).cross(c - a)
    return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))


def _boxy(P):
    """Mostly axis-aligned faces: a slab the break can split into blocks."""
    tot = ax = 0.0
    for fa in P["f"]:
        n = _normal(P["v"], fa)
        a = 0.0
        for i in range(1, len(fa) - 1):
            a += (P["v"][fa[i]] - P["v"][fa[0]]).cross(P["v"][fa[i + 1]] - P["v"][fa[0]]).length * 0.5
        tot += a
        if max(abs(n.x), abs(n.y), abs(n.z)) > 0.97:
            ax += a
    return tot > 0 and ax / tot > 0.8


def _roofish(P, plo, phi, H):
    """A roof: in a roof colour, or high timber, or mostly sloping faces up high, or a thin slab across the top."""
    col = P["c"]
    if col in ROOF or (col in WOOD and plo.z > H * 0.5):
        return True
    if plo.z < H * 0.35:
        return False
    tot = slope = 0.0
    for fa in P["f"]:
        a = 0.0
        for i in range(1, len(fa) - 1):
            a += (P["v"][fa[i]] - P["v"][fa[0]]).cross(P["v"][fa[i + 1]] - P["v"][fa[0]]).length * 0.5
        tot += a
        if 0.25 < abs(_normal(P["v"], fa).z) < 0.95:
            slope += a
    if tot > 0 and slope / tot > 0.4:
        return True
    return phi.z - plo.z < 0.2 and (phi.x - plo.x) * (phi.y - plo.y) > 0.6 and plo.z > H * 0.5


def _tris(P):
    return sum(len(fa) - 2 for fa in P["f"])


class Break:
    """The break line: the height (prop units) each part of the building still stands to."""

    def __init__(self, rng, lo, hi, shelled, H, light=False):
        self.lo, self.hi = lo, hi
        # light damage (props/village.py): the walls stand nearly whole, a part of the roof is gone
        self.base = H * (rng.uniform(0.9, 1.02) if light else rng.uniform(0.55, 0.75))
        self.waves = [(rng.uniform(1.5, 3.5), rng.uniform(1.5, 3.5), rng.uniform(0, 6.3), rng.uniform(0, 6.3),
                       H * rng.uniform(0.08, 0.16)) for _ in range(3)]
        cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
        # one corner still stands tall (a gable end, a chimney stack), one side is breached nearly to the ground
        sx, sy = rng.choice((-1, 1)), rng.choice((-1, 1))
        self.keep = (Vector((cx + sx * (hi.x - lo.x) * 0.4, cy + sy * (hi.y - lo.y) * 0.4)), max(0.9, (hi.x - lo.x) * 0.35), H * 0.55)
        self.dips = [(Vector((cx - sx * (hi.x - lo.x) * rng.uniform(0.2, 0.5), cy - sy * (hi.y - lo.y) * rng.uniform(0.1, 0.5))),
                      rng.uniform(0.7, 1.1), self.base * (rng.uniform(0.15, 0.3) if light else rng.uniform(0.4, 0.7)))]
        self.holes = []
        if shelled:
            # shell holes punched through the walls (front -Y and right +X faces, which the camera mostly sees)
            for i in range(rng.choice((1, 2))):
                if i == 0:
                    p = Vector((rng.uniform(lo.x * 0.6, hi.x * 0.6), lo.y, rng.uniform(0.35, 0.6) * max(1.0, self.base)))
                else:
                    p = Vector((hi.x, rng.uniform(lo.y * 0.6, hi.y * 0.6), rng.uniform(0.35, 0.6) * max(1.0, self.base)))
                self.holes.append((p, rng.uniform(0.45, 0.7)))

    def h(self, x, y):
        z = self.base
        for fx, fy, px, py, a in self.waves:
            z += a * math.sin(fx * x + px) * math.cos(fy * y + py)
        q = Vector((x, y))
        c, r, up = self.keep
        d = (q - c).length
        if d < r:
            z += up * (1 - d / r)
        for c, r, down in self.dips:
            d = (q - c).length
            if d < r:
                z -= down * (1 - d / r)
        return max(0.12, z)

    def in_hole(self, p, pad=0.0):
        return any((p - c).length < r + pad for c, r in self.holes)


def _split(P, step=0.4):
    """A slab as a grid of blocks (along its two longest sides; the thin side stays whole)."""
    lo, hi = _bounds(P["v"])
    size = hi - lo
    dims = sorted(range(3), key=lambda i: -size[i])
    n = [1, 1, 1]
    for i in dims[:2]:
        n[i] = max(1, min(8, round(size[i] / step)))
    out = []
    for i in range(n[0]):
        for j in range(n[1]):
            for kk in range(n[2]):
                a = Vector((lo.x + size.x * i / n[0], lo.y + size.y * j / n[1], lo.z + size.z * kk / n[2]))
                b = Vector((lo.x + size.x * (i + 1) / n[0], lo.y + size.y * (j + 1) / n[1], lo.z + size.z * (kk + 1) / n[2]))
                out.append((a, b))
    return out


def _box_piece(a, b, col):
    v = [Vector((x, y, z)) for z in (a.z, b.z) for y in (a.y, b.y) for x in (a.x, b.x)]
    # 0..3 bottom (x fastest), 4..7 top
    f = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [1, 3, 7, 5], [3, 2, 6, 7], [2, 0, 4, 6]]
    return {"v": v, "f": f, "c": col}


def _char(col, rng, near_break):
    """Fire's colours: timber and thatch burnt black, soot on the walls near the break, lit windows dark."""
    if col.startswith("glow_") or col.startswith("lamp_") or col == "t_window_lit":
        return DARK_WINDOW
    if col in WOOD or col in ROOF:
        return CHAR if rng.random() < 0.7 else CHAR2
    if col in CROP:
        return (SOOT, "t_crop_dark", "prop_dry_dark")[rng.randrange(3)]
    if near_break and rng.random() < 0.2:
        return SOOT
    return col


def ruin(k, rng, era, kind, light=False):
    """The ruined building; light: only lightly damaged (a hole in the roof, a breach, soot; no shell holes)."""
    pieces = pick(era, kind)
    if not pieces:
        return
    lo, hi = _bounds([p for P in pieces for p in P["v"]])
    # the eaves' height, roughly: a tall chimney, tower or mast doesn't lift the break line
    tops = sorted(_bounds(P["v"])[1].z for P in pieces if P["c"] not in FOLIAGE and P["c"] not in CROP)
    H = max(0.8, tops[int(len(tops) * 0.8)] if tops else hi.z)
    br = Break(rng, lo, hi, era in SHELLED and not light, H, light)
    kept, fallen = [], []
    for P in pieces:
        col = P["c"]
        if col in FOLIAGE:
            continue
        plo, phi = _bounds(P["v"])
        c = (plo + phi) / 2
        if col in CLOTH and rng.random() < 0.6:
            continue  # awnings and banners burnt away
        if _roofish(P, plo, phi, H):
            if phi.z > br.h(c.x, c.y) and not (c.z < br.h(c.x, c.y) + 0.3 and rng.random() < 0.2):
                fallen.append(P)
                continue  # the roof has fallen in (a few charred stubs of it may hang on)
        if br.in_hole(c, 0.1) and phi.z - plo.z < 1.2 and (phi - plo).length < 1.6:
            fallen.append(P)
            continue
        cut = br.h(c.x, c.y)
        if plo.z > cut:
            fallen.append(P)
            continue
        if (phi.z > cut or br.in_hole(c, max(phi.x - plo.x, phi.y - plo.y))) and _boxy(P) and (phi - plo).length > 0.7:
            # a slab the break crosses: split into blocks, keep those under the break line and outside the holes
            for a, b in _split(P):
                m = (a + b) / 2
                top = br.h(m.x, m.y) + rng.uniform(-0.08, 0.08)
                if a.z > top or br.in_hole(m):
                    if rng.random() < 0.3:
                        fallen.append(_box_piece(a, b, col))
                    continue
                if b.z > top:
                    b = Vector((b.x, b.y, max(a.z + 0.06, top)))
                B = _box_piece(a, b, col)
                B["solid"] = True  # the walls' own blocks: the last thing the triangle budget drops
                kept.append(B)
            continue
        if phi.z > cut:
            # sheared off at the break (each vertex at its own height: a ragged edge)
            vs = [Vector((p.x, p.y, min(p.z, max(plo.z + 0.04, br.h(p.x, p.y) + rng.uniform(-0.06, 0.06))))) for p in P["v"]]
            P = {"v": vs, "f": P["f"], "c": col}
        kept.append(P)
    # fire: charring, soot near the break
    for P in kept:
        plo, phi = _bounds(P["v"])
        c = (plo + phi) / 2
        near = phi.z > br.h(c.x, c.y) - 0.3
        if light and not (near and rng.random() < 0.45):
            continue  # lightly damaged: only round the break is burnt
        P["c"] = _char(P["c"], rng, near)
    # keep to the triangle budget: small details go first (pots, crates, window frames)
    extra = []
    _rubble(extra, rng, lo, hi, fallen, br, kept, 0.4 if light else 1.0)
    if era in SHELLED and not light:
        _crater(extra, rng, lo, hi)
    budget = TRI_BUDGET - sum(_tris(P) for P in extra)
    total = sum(_tris(P) for P in kept)
    if total > budget:
        order = sorted(kept, key=lambda P: (P.get("solid", False), (_bounds(P["v"])[1] - _bounds(P["v"])[0]).length))
        drop = set()
        for P in order:
            if total <= budget:
                break
            drop.add(id(P))
            total -= _tris(P)
        kept = [P for P in kept if id(P) not in drop]
    for P in kept + extra:
        k.add(P["v"], P["f"], P["c"], "root")


class _Sink:
    """Collects kit primitives (cb, bx, pole) as pieces."""

    def __init__(self, out):
        self.r = Rec()
        self.out = out

    def flush(self):
        self.out.extend({"v": P["v"], "f": P["f"], "c": P["c"]} for P in self.r.pieces)


def _rubble(out, rng, lo, hi, fallen, br, kept, amount=1.0):
    """Heaps of the fallen masonry at the walls' feet, broken roof tiles, charred rafters still leaning on the walls."""
    s = _Sink(out)
    k = s.r
    wall = {}
    roof = {}
    for P in fallen:
        plo, phi = _bounds(P["v"])
        vol = max(0.01, (phi.x - plo.x) * (phi.y - plo.y) * (phi.z - plo.z))
        if P["c"] in ROOF:
            roof[P["c"]] = roof.get(P["c"], 0) + vol
        elif P["c"] not in WOOD and P["c"] not in FOLIAGE and P["c"] not in CLOTH and not P["c"].startswith(("glow_", "lamp_")):
            wall[P["c"]] = wall.get(P["c"], 0) + vol
    walls = sorted(wall, key=lambda c: -wall[c])[:3] or ["t_stone"]
    roofs = sorted(roof, key=lambda c: -roof[c])[:2]
    w, d = hi.x - lo.x, hi.y - lo.y
    n = int((8 + 3 * min(3.0, w * d / 4.0)) * amount)
    for i in range(n):
        # mostly along the front and right walls and spilling out of the breach
        side = rng.random()
        if side < 0.4:
            x, y = rng.uniform(lo.x, hi.x), lo.y + rng.uniform(-0.6, 0.25)
        elif side < 0.7:
            x, y = hi.x + rng.uniform(-0.25, 0.6), rng.uniform(lo.y, hi.y)
        else:
            c, r, _ = br.dips[0]
            a = rng.uniform(0, 2 * math.pi)
            x, y = c.x + math.cos(a) * r * rng.uniform(0.2, 1.1), c.y + math.sin(a) * r * rng.uniform(0.2, 1.1)
        sz = rng.uniform(0.16, 0.42)
        col = walls[i % len(walls)] if (i % 5 or not roofs) else roofs[i % len(roofs)]
        if i % 7 == 3:
            col = SOOT
        bx(k, (x, y, sz * 0.25), (sz, sz * rng.uniform(0.7, 1.1), sz * rng.uniform(0.45, 0.7)), col,
           rot=(rng.uniform(-18, 18), rng.uniform(-18, 18), rng.uniform(0, 90)), taper=(0.8, 0.8))
    # the heap under the breach: a low mound of broken stuff
    c, r, _ = br.dips[0]
    cb(k, (c.x, c.y, 0.08), (r * 1.1, r * 0.9, 0.2), walls[0], bevel=0.45, rot=(0, 0, rng.uniform(0, 90)))
    # charred rafters: fallen in, one end on the floor, the other still resting on a wall top
    tops = []
    for P in kept:
        plo, phi = _bounds(P["v"])
        if phi.z > 0.9 and P["c"] not in CLOTH and (phi.x - plo.x > 0.5 or phi.y - plo.y > 0.5):
            tops.append(Vector(((plo.x + phi.x) / 2, (plo.y + phi.y) / 2, phi.z)))
    rng.shuffle(tops)
    cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    for i, t in enumerate(tops[:rng.randint(2, 4)]):
        f = Vector((cx + (t.x - cx) * 0.1 + rng.uniform(-0.3, 0.3), cy + (t.y - cy) * 0.1 + rng.uniform(-0.3, 0.3), 0.05))
        pole(k, f, t - Vector((0, 0, 0.04)), 0.09, CHAR if i % 2 else CHAR2)
    s.flush()


def _crater(out, rng, lo, hi):
    """A shell crater beside the house: a scorched pit in a lip of thrown-up earth."""
    s = _Sink(out)
    k = s.r
    side = rng.choice((-1, 1))
    c = Vector((hi.x + 1.0 if side > 0 else lo.x - 1.0, rng.uniform(lo.y - 0.6, hi.y * 0.3), 0))
    r = rng.uniform(0.55, 0.75)
    n = 10
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-0.15, 0.15)
        rr = r * rng.uniform(0.95, 1.15)
        p = c + Vector((math.cos(a) * rr, math.sin(a) * rr, 0.05))
        bx(k, p, (r * 0.62, r * 0.34, 0.12 + rng.uniform(0, 0.06)), RUBBLE_EARTH[i % 2],
           rot=(rng.uniform(-8, 8), 0, math.degrees(a) + 90), taper=(0.7, 0.4))
    k.cyl(c + Vector((0, 0, 0.02)), c + Vector((0, 0, 0.05)), r * 0.85, r * 0.85, sides=8, color="prop_scorch", bone="root")
    for i in range(3):
        a = rng.uniform(0, 2 * math.pi)
        bx(k, c + Vector((math.cos(a) * r * 1.5, math.sin(a) * r * 1.5, 0.05)), (0.22, 0.18, 0.1), RUBBLE_EARTH[i % 2],
           rot=(0, 0, rng.uniform(0, 90)), taper=(0.7, 0.7))
    s.flush()


def _register(era, kind):
    @prop(f"{kind}@{era}", "camp", seed=sum(map(ord, kind + era)) * 17)
    def build(k, rng):
        ruin(k, rng, era, kind)
    return build


for _era in ERAS:
    for _kind in KINDS:
        _register(_era, _kind)
