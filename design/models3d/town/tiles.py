"""
The Town's flat tiles, painted straight in pixels (seamless 64 x 32 diamonds) in the buildings' banded palette:
ground (grass, dirt, sand, snow), water and its 16 shore pieces, and each era's 16 road autotiles.

Grid convention (the same as the buildings): grid +x goes screen down-right (+32, +16 px), grid +y down-left
(-32, +16 px). Autotile masks as in data/town/town.json: N1 = a neighbour at (x, y-1), E2 = (x+1, y), S4 = (x, y+1),
W8 = (x-1, y). A road tile is transparent off the
road (draw it over the ground tile); mask 0 is a lone patch, one bit an end, two opposite bits a straight, two adjacent a
corner, three a T, 15 a crossing. A shore tile's mask says which sides touch land.

    python3 town/render_town.py ...      (calls build() and manifest())
"""
import glob
import json
import math
import os
import zlib

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "assets", "gen", "town")
META = os.path.join(HERE, "out", "_town")
W, H = 64, 32
BITS = {1: (0, -1), 2: (1, 0), 4: (0, 1), 8: (-1, 0)}   # N, E, S, W as in data/town/town.json


def pal():
    import kit
    from town import lib
    p = dict(kit.PALETTE)
    p.update(lib.PALETTE_EXTRA)
    return p


def rgb(name, band=3):
    from town.render_town import band_colour, srgb
    return band_colour(srgb(PAL[name]), band)


PAL = {}


def grid():
    """Per-pixel grid coords (gx, gy) in [-0.5, 0.5) and the diamond mask."""
    py, px = np.mgrid[0:H, 0:W]
    dx = px + 0.5 - W / 2
    dy = py + 0.5 - H / 2
    gx = (dx / 32 + dy / 16) / 2
    gy = (dy / 16 - dx / 32) / 2
    m = (gx >= -0.5) & (gx < 0.5) & (gy >= -0.5) & (gy < 0.5)
    return gx, gy, m


def hsh(*a):
    return zlib.crc32(repr(a).encode()) / 0xffffffff


def save(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(img).save(path, optimize=True)


def canvas():
    return np.zeros((H, W, 4), np.uint8)


def paint(img, mask, col):
    img[mask] = (*col, 255)


def speckle(img, m, cols, n, seed, size=(2, 1), margin=2):
    """Scatter n small marks (size px) inside the diamond, kept away from the edges."""
    gx, gy, _ = grid()
    inner = m & (np.abs(gx) < 0.5 - margin / 32) & (np.abs(gy) < 0.5 - margin / 32)
    ys, xs = np.nonzero(inner)
    for i in range(n):
        j = int(hsh(seed, i) * len(xs)) % len(xs)
        y, x = ys[j], xs[j]
        c = cols[i % len(cols)]
        for oy in range(size[1]):
            for ox in range(size[0]):
                if 0 <= y + oy < H and 0 <= x + ox < W and inner[y + oy, x + ox]:
                    img[y + oy, x + ox] = (*c, 255)


def tuft(img, m, x, y, light, dark):
    gx, gy, _ = grid()
    for (ox, oy, c) in ((0, 0, dark), (1, 0, dark), (0, -1, light), (2, -1, light), (1, -2, light)):
        X, Y = x + ox, y + oy
        if 0 <= Y < H and 0 <= X < W and m[Y, X] and abs(gx[Y, X]) < 0.44 and abs(gy[Y, X]) < 0.44:
            img[Y, X] = (*c, 255)


# ------------------------------------------------------------------ ground
GROUND = {
    "grass": ("t_grass", ["t_grass_light", "t_grass_dark"], 4),
    "dirt": ("t_dirt", ["t_dirt_light", "t_dirt_dark"], 2),
    "sand": ("t_sand", ["t_sand_dark", "t_crop"], 2),
    "snow": ("t_snow", ["t_snow_shade", "t_white"], 2),
}


def ground_tile(kind, v):
    base, marks, _ = GROUND[kind]
    img = canvas()
    gx, gy, m = grid()
    paint(img, m, rgb(base))
    cols = [rgb(c) for c in marks]
    speckle(img, m, cols, 10 + 4 * v, (kind, v), size=(2, 1))
    if kind == "grass":
        ys, xs = np.nonzero(m & (np.abs(gx) < 0.38) & (np.abs(gy) < 0.38))
        for i in range(3 + v):
            j = int(hsh(kind, v, "t", i) * len(xs)) % len(xs)
            tuft(img, m, xs[j], ys[j], rgb("t_grass_light"), rgb("t_grass_dark"))
        if v == 3:
            speckle(img, m, [rgb("t_flower_yel"), rgb("t_flower_red"), rgb("t_white")], 6, ("fl", v), size=(1, 1), margin=4)
    if kind == "snow":
        speckle(img, m, [rgb("t_snow_shade", 2)], 4, ("sn", v), size=(3, 1))
    return img


def water_tile(mask=0, v=0):
    img = canvas()
    gx, gy, m = grid()
    paint(img, m, rgb("t_water", 2))
    # wave glints: short light dashes on a world-aligned lattice
    for i in range(5 + v):
        y = 5 + int(hsh("w", v, i) * 22)
        x = 10 + int(hsh("wx", v, i) * 44)
        for ox in range(3):
            if m[y, x + ox]:
                img[y, x + ox] = (*rgb("t_water_light", 2), 255)
    deep = m & (np.abs(gx) < 0.2) & (np.abs(gy) < 0.2)
    if mask == 0 and v == 1:
        speckle(img, deep, [rgb("t_water_deep", 2)], 6, ("deep",), size=(3, 1), margin=0)
    if mask:
        sand = np.zeros_like(m)
        foam = np.zeros_like(m)
        for bit, (dx, dy) in BITS.items():
            if not mask & bit:
                continue
            d = (gx * dx + gy * dy)  # distance toward that side: 0.5 at the edge
            sand |= m & (d > 0.5 - 0.2)
            foam |= m & (d > 0.5 - 0.27) & (d <= 0.5 - 0.2)
        paint(img, foam & ~sand, rgb("t_foam", 2))
        paint(img, sand, rgb("t_sand"))
        speckle(img, sand, [rgb("t_sand_dark")], 4, ("sh", mask), size=(2, 1), margin=0)
    return img


# ------------------------------------------------------------------ roads
ROADS = {
    # surface: base, pattern colours, kerb, pattern kind, half width
    "dirt": ("t_dirt_light", ["t_dirt", "t_dirt_dark"], None, "ruts", 0.3),
    "packed": ("t_dirt_light", ["t_limestone_dark", "t_dirt"], "t_limestone", "pebbles", 0.3),
    "rammed": ("t_rammed", ["t_rammed_dark", "t_stone"], "t_stone_dark", "slabs", 0.32),
    "paved": ("t_stone", ["t_stone_light", "t_stone_dark"], "t_marble_dark", "polygon", 0.32),
    "sandstone": ("t_sandstone", ["t_sandstone_dark", "t_limestone"], "t_sandstone_dark", "slabs", 0.32),
    "cobble": ("t_cobble", ["t_stone_light", "t_stone_dark"], "t_stone_dark", "cobble", 0.32),
    "gravel": ("t_limestone", ["t_limestone_dark", "t_stone_light"], "t_stone_dark", "gravel", 0.3),
    "boulevard": ("t_stone_light", ["t_stone", "t_limestone_dark"], "t_limestone", "cobble", 0.36),
    "macadam": ("t_granite", ["t_stone_dark", "t_stone"], "t_stone_light", "tram", 0.36),
    "asphalt": ("t_iron_light", ["t_iron", "t_cream"], "t_concrete_light", "dash", 0.36),
    "concrete": ("t_concrete_dark", ["t_concrete", "t_white"], "t_concrete_light", "panels", 0.36),
    "light": ("t_dark", ["t_iron", "glow_neon_cyan"], "glow_neon_cyan", "light", 0.36),
}


def road_tile(surface, mask):
    base, cols, kerb, kind, hw = ROADS[surface]
    gx, gy, m = grid()

    def inside(x, y):
        c = (np.abs(x) <= hw) & (np.abs(y) <= hw)
        if mask == 0:
            c = (np.abs(x) <= hw + 0.05) & (np.abs(y) <= hw + 0.05)
        for bit, (dx, dy) in BITS.items():
            if mask & bit:
                along = x * dx + y * dy
                across = x * dy - y * dx
                c |= (along >= 0) & (np.abs(across) <= hw)
        return c
    r = inside(gx, gy) & m
    img = canvas()
    paint(img, r, rgb(base))
    c1, c2 = rgb(cols[0]), rgb(cols[1]) if not cols[1].startswith("glow_") else None
    if kind == "ruts":
        across_lines = []
        for bit, (dx, dy) in BITS.items():
            if mask & bit:
                across = gx * dy - gy * dx
                along = gx * dx + gy * dy
                for off in (-0.13, 0.13):
                    across_lines.append(r & (np.abs(across - off) < 0.03) & (along > -0.05))
        for a in across_lines:
            paint(img, a, rgb(cols[0]))
        speckle(img, r, [rgb(cols[1]), rgb(cols[0])], 6, ("rut", mask), size=(1, 1), margin=0)
    elif kind in ("pebbles", "gravel"):
        speckle(img, r, [c1, c2], 22 if kind == "gravel" else 12, (surface, mask), size=(1, 1) if kind == "gravel" else (2, 1),
                margin=0)
    elif kind in ("slabs", "panels", "polygon", "cobble"):
        n = {"slabs": 4, "panels": 3, "polygon": 5, "cobble": 8}[kind]
        u, v = (gx + 0.5) * n, (gy + 0.5) * n
        if kind in ("cobble", "polygon"):
            u = u + 0.5 * (np.floor(v) % 2)
        fu, fv = u - np.floor(u), v - np.floor(v)
        e = 0.11 if kind == "cobble" else 0.06
        joint = (fu < e) | (fv < e * 2)
        cell = np.floor(u) * 13 + np.floor(v) * 7
        alt = (cell % 3) == 0
        paint(img, r & alt & ~joint, c1)
        paint(img, r & joint, c2 if c2 else c1)
    elif kind in ("dash", "tram", "light"):
        for bit, (dx, dy) in BITS.items():
            if mask & bit:
                across = gx * dy - gy * dx
                along = gx * dx + gy * dy
                if kind == "dash" and mask in (5, 10):
                    paint(img, r & (np.abs(across) < 0.025) & (np.floor((along + 0.5) * 4) % 2 == 0), rgb(cols[1]))
                if kind == "tram":
                    for off in (-0.1, 0.1):
                        paint(img, r & (np.abs(across - off) < 0.022) & (along > -0.12), c1)
                if kind == "light" and mask in (5, 10):
                    paint(img, r & (np.abs(across) < 0.025) & (np.floor((along + 0.5) * 6) % 2 == 0), rgb("t_iron_light"))
        speckle(img, r, [c1], 5, (surface, mask), size=(2, 1), margin=0)
    # kerbs: road pixels whose neighbour (a kerb width away) is off the road
    if kerb:
        e = 0.06 if kind != "light" else 0.04
        edge = np.zeros_like(r)
        for ox, oy in ((e, 0), (-e, 0), (0, e), (0, -e)):
            edge |= ~inside(gx + ox, gy + oy)
        kcol = (*(rgb(kerb) if not kerb.startswith("glow_") else _glow(kerb)),)
        paint(img, r & edge, kcol)
    return img


def _glow(name):
    from town.render_town import srgb
    return srgb(PAL[name])


# ------------------------------------------------------------------ build + manifest
def build(eras):
    global PAL
    PAL = pal()
    from town import lib
    from town.render_town import load_eras
    load_eras()
    common = os.path.join(OUT, "common", "tiles")
    for kind, (_, _, nv) in GROUND.items():
        for v in range(nv):
            save(ground_tile(kind, v), os.path.join(common, f"{kind}_{v}.png"))
    for v in range(2):
        save(water_tile(0, v), os.path.join(common, f"water_{v}.png"))
    for mask in range(1, 16):
        save(water_tile(mask), os.path.join(common, f"shore_{mask}.png"))
    for era in eras:
        surface = lib.ERA_STYLE.get(era, {}).get("road", "dirt")
        for mask in range(16):
            save(road_tile(surface, mask), os.path.join(OUT, era, f"road_{mask}.png"))
    print("tiles ->", OUT)


def manifest():
    from town import lib
    from town.render_town import load_eras
    load_eras()
    m = {
        "tile": [W, H],
        "grid": {"x": [32, 16], "y": [-32, 16],
                 "note": "grid +x is screen down-right, +y down-left. A sprite's anchor is the pixel of its footprint's "
                         "centre on the ground: draw it at (footprint centre on screen) - anchor. 'origin' is the pixel of the "
                         "centre of the footprint's min (x, y) tile (town.json's anchor tile): draw the sprite at "
                         "(that tile's centre on screen) - origin. A w x h footprint covers tiles min .. min + (w-1, h-1)."},
        "road_bits": {"1": "N (x, y-1)", "2": "E (x+1, y)", "4": "S (x, y+1)", "8": "W (x-1, y)",
                      "note": "<era>/road_<mask>.png, mask = the sum of the bits of the road neighbours (shore_<mask>: "
                              "the land neighbours). Road and shore tiles are "
                              "64x32 diamonds drawn at the tile's top-left (tile centre - (32, 16)); road tiles are "
                              "transparent off the road, draw them over the ground."},
        "eras": lib.ERAS, "types": lib.TYPES, "levels": 3,
        "footprints": {t: [lib.footprint(t, lv) for lv in (1, 2, 3)] for t in lib.TYPES},
        "buildings": {}, "roads": {}, "ground": {}, "nature": {},
    }
    for era in lib.ERAS:
        p = os.path.join(META, era + ".json")
        if not os.path.exists(p):
            continue
        meta = json.load(open(p))
        m["buildings"][era] = {t: [meta.get(f"{t}_{lv}") for lv in (1, 2, 3)] for t in lib.TYPES}
        if os.path.exists(os.path.join(OUT, era, "road_0.png")):
            m["roads"][era] = {"surface": lib.ERA_STYLE.get(era, {}).get("road", "dirt"),
                               "tiles": [f"{era}/road_{i}.png" for i in range(16)]}
    for kind, (_, _, nv) in GROUND.items():
        m["ground"][kind] = [f"common/tiles/{kind}_{v}.png" for v in range(nv)]
    m["ground"]["water"] = [f"common/tiles/water_{v}.png" for v in range(2)]
    m["ground"]["shore"] = [None] + [f"common/tiles/shore_{i}.png" for i in range(1, 16)]
    p = os.path.join(META, "common.json")
    if os.path.exists(p):
        m["nature"] = json.load(open(p))
    # each era's own wild trees and street furniture; an era without a set (or a name missing from it) falls back to
    # the common "nature" sprites
    m["era_nature"] = {}
    for era in lib.ERAS:
        p = os.path.join(META, f"nature_{era}.json")
        if os.path.exists(p):
            m["era_nature"][era] = json.load(open(p))
    with open(os.path.join(OUT, "town_art.json"), "w") as fh:
        json.dump(m, fh, indent=1)
    print("manifest ->", os.path.join(OUT, "town_art.json"))
