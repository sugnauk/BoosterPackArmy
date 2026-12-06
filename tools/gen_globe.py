#!/usr/bin/env python3
"""The conquest globe: a low-poly Earth and where each of the 100 campaign stages stands on it.

The places are keyed by army art id (tools/campaign_stages.py: the first timeline's stage, 101+ for the armies added
since) and written per campaign stage; the Age of Myth's ten armies hold the Mythic Isles, a made-up archipelago drawn
into the North Atlantic between Ireland and Greenland.

  assets/gen/globe/relief.png  the world for the faceted globe (scripts/deck/globe_view.gd builds an icosphere and
                               reads it at each corner and face): an equirectangular map, 2048x1024, RGB the flat colour
                               of the land or sea there (oceans by depth, shelves and shallows, ice, tundra, taiga,
                               grassland, jungle, steppe, deserts, mountain rock and snow), alpha its height: the sea
                               1..120 by depth, the land 128..255 (lowland to the high ranges, the ice sheets raised).
                               Coastlines from Natural Earth 1:50m land (public domain, cached in
                               design/globe/ne_50m_land.geojson; fine enough for the globe's closest level of
                               detail), the ranges drawn in by hand (RANGES).
  assets/gen/globe/stars.png   the starfield behind the globe
  data/deck/globe.json         stage -> {place, lat, lon[, region]}: each army's homeland or battlefield (the far
                               future's armies hold the places they would), the ten ages' names, and under "skins"
                               the places of the cut armies that fight on in Endless and Town raids (by art id)

The landmarks on the territories (temple, castle, city, base) and the army's shield are low-poly props
(design/models3d/props/globe.py), recoloured by each territory's state in the game.

Usage: python3 tools/gen_globe.py
"""
import json
import math
import os
import sys

import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import campaign_stages as CS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "gen", "globe")
W, H = 4096, 2048  # worked at twice the size written (see relief())
K = W // 512  # grid steps of the old 512-wide map, so shelves and coasts keep their look

# art id -> (place, lat, lon)
PLACES = {
    1: ("Neander Valley", 51.2, 6.9), 2: ("Danube Plain", 47.5, 19.0), 3: ("Troy", 39.96, 26.24),
    4: ("Hattusa", 40.02, 34.61), 5: ("Mycenae", 37.73, 22.75), 6: ("Thebes", 25.7, 32.6),
    7: ("Luoyang", 34.6, 112.4), 8: ("Nineveh", 36.36, 43.15), 9: ("Meroe", 16.9, 33.7),
    10: ("Thermopylae", 38.8, 22.5), 11: ("Babylon", 32.5, 44.4), 12: ("Persepolis", 29.9, 52.9),
    13: ("Athens", 37.97, 23.7), 14: ("Pella", 40.75, 22.5), 15: ("Xianyang", 34.3, 108.7),
    16: ("Pataliputra", 25.6, 85.1), 17: ("Antioch", 36.2, 36.2), 18: ("Carthage", 36.85, 10.3),
    19: ("Alesia", 47.5, 4.5), 20: ("Rome", 41.9, 12.5), 21: ("Dunhuang Frontier", 40.1, 94.7),
    22: ("Cirta", 36.36, 6.6), 23: ("Memphis", 29.85, 31.25), 24: ("Alexandria", 31.2, 29.9),
    25: ("Datong", 40.1, 113.3), 26: ("Dara", 37.2, 40.9), 27: ("Camelot", 51.0, -2.6),
    28: ("Ji'an", 41.1, 126.2), 29: ("Brittany", 48.2, -3.0), 30: ("Tintagel", 50.66, -4.75),
    31: ("Constantinople", 41.0, 28.97), 32: ("Roncevaux", 43.0, -1.3), 33: ("Aachen", 50.78, 6.08),
    34: ("York", 53.96, -1.08), 35: ("Kattegat", 59.0, 10.0), 36: ("Caen", 49.18, -0.37),
    37: ("Hastings", 50.9, 0.49), 38: ("Regensburg", 49.0, 12.1), 39: ("Acre", 32.9, 35.1),
    40: ("Jerusalem", 31.78, 35.2), 41: ("Cairo", 30.04, 31.24), 42: ("Sherwood", 53.2, -1.07),
    43: ("Kalka River", 47.5, 37.5), 44: ("Karakorum", 47.2, 102.8), 45: ("Agincourt", 50.46, 2.14),
    46: ("Prague", 50.08, 14.42), 47: ("Cusco", -13.5, -71.97), 48: ("London", 51.5, -0.12),
    49: ("Tenochtitlan", 19.43, -99.13), 50: ("Veracruz", 19.2, -96.13), 51: ("Belgrade", 44.8, 20.46),
    52: ("Plymouth", 50.37, -4.14), 53: ("Nagashino", 34.9, 137.5), 54: ("Hansan Island", 34.77, 128.4),
    55: ("Sekigahara", 35.37, 136.46), 56: ("Port Royal", 17.94, -76.84), 57: ("Ocracoke", 35.1, -75.98),
    58: ("Potsdam", 52.4, 13.06), 59: ("Valley Forge", 40.1, -75.45), 60: ("Austerlitz", 49.13, 16.76),
    61: ("Borodino", 55.5, 35.8), 62: ("Mid-Atlantic", 45.0, -20.0), 63: ("Trafalgar", 36.18, -6.03),
    64: ("Vitoria", 42.85, -2.67), 65: ("Waterloo", 50.68, 4.41), 66: ("Isandlwana", -28.36, 30.65),
    67: ("Gettysburg", 39.81, -77.23), 68: ("Washington", 38.9, -77.04), 69: ("The Somme", 50.0, 2.7),
    70: ("Cambrai", 50.17, 3.23), 71: ("Sedan", 49.7, 4.94), 72: ("Berlin", 52.52, 13.4),
    73: ("Dunkirk", 51.03, 2.37), 74: ("Biggin Hill", 51.31, 0.03), 75: ("Dover", 51.13, 1.31),
    76: ("Stalingrad", 48.7, 44.5), 77: ("Moscow", 55.75, 37.6), 78: ("Normandy", 49.37, -0.88),
    79: ("Reims", 49.26, 4.03), 80: ("Yan'an", 36.6, 109.5), 81: ("Chosin", 40.5, 127.3),
    82: ("Imjin Valley", 37.9, 127.0), 83: ("Pyongyang", 39.0, 125.75), 84: ("Santa Clara", 22.4, -79.97),
    85: ("Sierra Maestra", 20.0, -76.8), 86: ("Dien Bien Phu", 21.38, 103.02), 87: ("Ia Drang", 13.6, 107.7),
    88: ("Hanoi", 21.03, 105.85), 89: ("Kuwait Highway", 29.6, 47.7), 90: ("Baghdad", 33.3, 44.4),
    91: ("Neo-Tokyo", 35.68, 139.7), 92: ("Shenzhen Works", 22.54, 114.06), 93: ("Geneva Labs", 46.2, 6.14),
    94: ("Atacama Colony", -24.5, -69.25), 95: ("Solar Citadel", 25.2, 55.27), 96: ("Silicon Valley", 37.4, -122.0),
    97: ("Cape Canaveral", 28.4, -80.6), 98: ("Antarctic Hive", -77.8, 166.7), 99: ("Easter Island", -27.1, -109.35),
    100: ("Tunguska Foundry", 60.9, 101.9),
    # the Age of Myth: the Mythic Isles, marched across from the south-east to the Sorcerer King's citadel
    101: ("The Wildwood", 53.0, -22.0), 102: ("Wyvern Crags", 54.7, -25.6), 103: ("The Moonlit Isle", 53.3, -29.4),
    104: ("The Burning Rift", 55.9, -31.8), 105: ("The Arcane Spire", 57.1, -27.4), 106: ("Grimtusk Shore", 58.5, -23.2),
    107: ("The Jotun Peaks", 60.1, -27.2), 108: ("The Barrow Downs", 58.9, -32.6), 109: ("Ashfang's Caldera", 61.0, -36.0),
    110: ("The Obsidian Citadel", 62.4, -31.2),
    # the far future's Void Marine Chapter (stage 92): the steppe they drop onto
    111: ("Baikonur Drop Zone", 45.9, 63.3),
}
MYTH = range(101, 111)
REGION = "The Mythic Isles"
AGES = list(CS.AGES)

# deserts (lat0, lat1, lon0, lon1)
DESERTS = [(15, 32, -17, 35), (15, 31, 35, 60), (25, 36, 55, 75), (37, 46, 75, 112), (-31, -20, 117, 142),
           (-28, -19, 15, 25), (-28, -17, -71, -68), (28, 37, -117, -103), (-45, -38, -71, -66)]


def xy(lon, lat):
    return ((lon + 180.0) / 360.0 * W, (90.0 - lat) / 180.0 * H)


def noise(seed, cells_x, cells_y):
    r = np.random.default_rng(seed).random((cells_y, cells_x)).astype(np.float32)
    return np.asarray(Image.fromarray((r * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255.0


def grow(m, n):
    """Cells within n cells (straight-line, wrapping east-west) of a True cell: round bands, so the shelves and the
    shallows follow the coast smoothly when the globe is seen close in (not in steps)."""
    pad = int(n) + 1
    wide = np.concatenate([m[:, -pad:], m, m[:, :pad]], axis=1)
    dist = ndimage.distance_transform_edt(~wide)
    return dist[:, pad:-pad] <= n


def land_mask():
    G = json.load(open(os.path.join(ROOT, "design", "globe", "ne_50m_land.geojson")))
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for f in G["features"]:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            d.polygon([xy(x, y) for x, y in poly[0]], fill=255)
            for hole in poly[1:]:
                d.polygon([xy(x, y) for x, y in hole], fill=0)
    m = np.asarray(im) > 127
    m[-3 * K // 2:] = True  # the south pole's cap (Antarctica's outline stops at the edge of the map)
    return m | isles()


def isles():
    """The Mythic Isles: a ragged island round each Myth army's place, a few of them run together, on open sea."""
    lat = np.repeat((90.0 - (np.arange(H) + 0.5) / H * 180.0)[:, None], W, axis=1)
    lon = np.repeat(((np.arange(W) + 0.5) / W * 360.0 - 180.0)[None, :], H, axis=0)
    lr, lo_r = np.radians(lat), np.radians(lon)
    n = noise(11, 256, 128)
    m = np.zeros((H, W), bool)
    for i, a in enumerate(MYTH):
        _, la, lo = PLACES[a]
        c = [math.cos(math.radians(la)) * math.sin(math.radians(lo)), math.sin(math.radians(la)),
             math.cos(math.radians(la)) * math.cos(math.radians(lo))]
        d = np.degrees(np.arccos(np.clip(np.cos(lr) * np.sin(lo_r) * c[0] + np.sin(lr) * c[1]
                                         + np.cos(lr) * np.cos(lo_r) * c[2], -1.0, 1.0)))
        r = (1.15 + 0.35 * ((i * 7) % 5) / 4.0) * 1.4  # a mix of island sizes (big enough to show as facets)
        m |= d < r + (n - 0.5) * 1.1
    return m


def hexc(s):
    return np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], np.uint8)


def stars():
    r = np.random.default_rng(5)
    S = 512
    img = np.zeros((S // 2, S, 4), np.uint8)
    img[..., :3] = (6, 8, 20)
    img[..., 3] = 255
    for _ in range(700):
        x, y = r.integers(0, S), r.integers(0, S // 2)
        b = int(r.choice([110, 160, 220, 255], p=[0.5, 0.3, 0.15, 0.05]))
        img[y, x, :3] = (b, b, min(255, b + 20))
    return Image.fromarray(img, "RGBA")


# the mountain ranges, drawn in by hand: (lat0, lat1, lon0, lon1, height 0..1) boxes with soft edges
RANGES = [(27, 36, 72, 98, 1.0), (29, 39, 78, 100, 0.75), (-50, 8, -78, -65, 0.9), (33, 60, -124, -106, 0.65),
          (43.5, 47.8, 5.5, 16, 0.6), (41, 44, 39, 48, 0.6), (30, 35.5, -8, 9, 0.45), (50, 68, 56, 61, 0.35),
          (6, 14, 36, 42, 0.5), (59, 70, 5, 17, 0.45), (34, 45, -84, -73, 0.3), (28, 37, 45, 56, 0.5),
          (-38, -16, 144, 153, 0.3), (36, 44, 65, 80, 0.7), (45, 52, 85, 100, 0.45), (55, 70, 100, 140, 0.25),
          (-34, -22, 24, 31, 0.3), (60, 68, -150, -135, 0.6), (-46, -40, 168, 175, 0.5), (14, 20, -104, -96, 0.45),
          (42, 44, -9, 3, 0.45), (36, 40, 136, 140, 0.4)]


def relief():
    """The low-poly globe's map: a flat colour and a height per cell (see the module's notes)."""
    land = land_mask()
    lat = np.repeat((90.0 - (np.arange(H) + 0.5) / H * 180.0)[:, None], W, axis=1)
    lon = np.repeat(((np.arange(W) + 0.5) / W * 360.0 - 180.0)[None, :], H, axis=0)
    n1 = noise(3, 48, 24)
    n2 = noise(7, 128, 64)
    img = np.zeros((H, W, 3), np.uint8)
    elev = np.zeros((H, W), np.float32)
    # the sea by depth: open ocean, the shelf, the shallows along the coast
    near3 = grow(land, 3 * K) & ~land
    near8 = grow(land, 8 * K) & ~land
    sea = ~land
    img[sea] = hexc("#1d3f73")
    img[sea & (n1 > 0.6)] = hexc("#1a3a6a")
    img[near8] = hexc("#24548f")
    img[near3] = hexc("#3577b4")
    elev[sea] = 0.15
    elev[near8] = 0.55
    elev[near3] = 0.85
    # the land by climate (bands with ragged edges)
    a = np.abs(lat) + (n1 - 0.5) * 9.0
    img[land] = np.where((n2[land] > 0.55)[:, None], hexc("#6aa64b"), hexc("#5d9a44"))
    jungle = land & (a < 12) & (n1 > 0.3)
    img[jungle] = hexc("#2f7431")
    dw = np.zeros((H, W), np.float32)
    for la0, la1, lo0, lo1 in DESERTS:
        cy, cx = (la0 + la1) / 2.0, (lo0 + lo1) / 2.0
        ry, rx = (la1 - la0) / 2.0 + 3.0, (lo1 - lo0) / 2.0 + 4.0
        dw = np.maximum(dw, 1.0 - np.maximum(np.abs(lat - cy) / ry, np.abs(lon - cx) / rx))
    desert = land & (dw * 2.2 + (n2 - 0.5) * 0.9 + (n1 - 0.5) * 0.8 > 0.55)
    img[desert] = np.where((n2[desert] > 0.6)[:, None], hexc("#e0bf72"), hexc("#d4b064"))
    dry = land & ~desert & grow(desert, 2 * K) & ~jungle
    img[dry] = hexc("#b5aa5d")
    taiga = land & (a > 52) & (a <= 66)
    img[taiga] = hexc("#3f7449")
    tundra = land & (a > 62) & (a <= 72) & (n1 > 0.45)
    img[tundra] = hexc("#98a585")
    # the heights: a low swell everywhere, the ranges, rock and snow up high
    n3 = noise(17, 320, 160)
    rng_h = np.zeros((H, W), np.float32)
    for la0, la1, lo0, lo1, hh in RANGES:
        cy, cx = (la0 + la1) / 2.0, (lo0 + lo1) / 2.0
        ry, rx = (la1 - la0) / 2.0 + 1.5, (lo1 - lo0) / 2.0 + 1.5
        e = 1.0 - np.sqrt(((lat - cy) / ry) ** 2 + ((lon - cx) / rx) ** 2)  # an oval, highest along its middle
        rng_h = np.maximum(rng_h, np.clip(e * 1.6, 0.0, 1.0) ** 0.8 * hh)
    h = 0.12 + n2 * 0.1 + rng_h * (0.25 + 0.95 * n3)  # broken into peaks and passes
    rock = land & (h > 0.45)
    img[rock] = hexc("#8b7f68")
    snow = land & (h > 0.68)
    img[snow] = hexc("#eef2f4")
    ice = (a > 72 + (n1 - 0.5) * 6) | (land & ~isles() & (lat > 60) & (lon > -60) & (lon < -15))  # the poles, Greenland
    ice |= land & (lat < -60)
    img[ice & land] = np.where((n2[ice & land] > 0.5)[:, None], hexc("#f2f6f9"), hexc("#dde8ef"))
    h = np.where(ice & land, np.maximum(h, 0.45 + n2 * 0.15), h)
    seaice = ice & ~land & (a > 76)
    img[seaice] = hexc("#c4d8e6")
    elev[land] = h[land]
    elev[seaice] = 0.95
    alpha = np.where(land, 128 + np.clip(elev, 0, 1) * 127, 1 + np.clip(elev, 0, 1) * 119).astype(np.uint8)
    full = Image.fromarray(np.dstack([img, alpha]), "RGBA")
    # half size: a cell keeps its first land sub-cell if it has one (islands survive), else its first
    cells = np.asarray(full).reshape(H // 2, 2, W // 2, 2, 4).transpose(0, 2, 1, 3, 4).reshape(H // 2, W // 2, 4, 4)
    pick = np.argmax(land.reshape(H // 2, 2, W // 2, 2).transpose(0, 2, 1, 3).reshape(H // 2, W // 2, 4), axis=2)
    out = np.take_along_axis(cells, pick[:, :, None, None], axis=2)[:, :, 0, :]
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def main():
    os.makedirs(OUT, exist_ok=True)
    relief().save(os.path.join(OUT, "relief.png"))
    stars().save(os.path.join(OUT, "stars.png"))
    def entry(a):
        p, la, lo = PLACES[a]
        e = {"place": p, "lat": la, "lon": lo}
        if a in MYTH:
            e["region"] = REGION
        return e

    stage_art = CS.stage_art()
    assert set(PLACES) == set(stage_art.values()) | {r["art_id"] for r in CS.endless()}, "every army needs a place"
    assert len(AGES) == len(CS.AGE_END)
    out = {"ages": AGES, "stages": {str(k): entry(a) for k, a in sorted(stage_art.items())},
           "skins": {str(r["art_id"]): entry(r["art_id"]) for r in CS.endless()},
           "regions": [{"name": REGION, "stages": [k for k, a in sorted(stage_art.items()) if a in MYTH]}]}
    with open(os.path.join(ROOT, "data", "deck", "globe.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("globe: relief %dx%d, %d stages placed, %d more for Endless" % (W // 2, H // 2, len(out["stages"]), len(out["skins"])))


if __name__ == "__main__":
    main()
