"""
Contact sheets for reviewing the Town art (reads assets/gen/town/town_art.json; writes JPG/PNG sheets).

    python3 town/sheets.py --out DIR [--eras campfire,troy] [--lineage workshop] [--town] [--renovation]

- <era>_sheet.png: every type x level on its ground footprint.
- lineage_<type>.png: one type, levels 1-3, one row per era.
- town_<era>.png: the sample town laid out on a ground grid; renovation.png: the same town in every era.
"""
import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(HERE))
ART = os.path.join(ROOT, "assets", "gen", "town")
BG = (38, 36, 44, 255)
INK = (236, 226, 200)

_cache = {}


def img(rel):
    if rel not in _cache:
        _cache[rel] = Image.open(os.path.join(ART, rel)).convert("RGBA")
    return _cache[rel]


def tile_xy(ox, oy, gx, gy):
    """Top-left of the 64x32 box of tile (gx, gy)."""
    return ox + 32 * (gx - gy), oy + 16 * (gx + gy)


def draw_ground(canvas, ox, oy, cells, kind="grass"):
    M = json.load(open(os.path.join(ART, "town_art.json")))
    gr = M["ground"][kind]
    for gx, gy in cells:
        t = img(gr[(gx * 7 + gy * 13) % len(gr)])
        canvas.alpha_composite(t, tile_xy(ox, oy, gx, gy))


def place(canvas, ox, oy, entry, gx, gy):
    n = entry["footprint"][0]
    cx, cy = gx + (n - 1) / 2, gy + (n - 1) / 2
    sx = ox + 32 * (cx - cy) + 32
    sy = oy + 16 * (cx + cy) + 16
    canvas.alpha_composite(img(entry["file"]), (int(round(sx - entry["anchor"][0])), int(round(sy - entry["anchor"][1]))))


def label(d, x, y, text, center=True):
    tw = d.textlength(text)
    x0 = x - tw / 2 if center else x
    d.rectangle((x0 - 3, y - 1, x0 + tw + 3, y + 11), fill=(20, 18, 24))
    d.text((x0, y), text, fill=INK)


def scaled(im, s):
    return im.resize((im.width * s, im.height * s), Image.NEAREST)


def _cell_grid(M, rows, path, title, row_label, scale=3, lw=90):
    """rows: [(label, [entry or None]*3)]. Each sprite stands on its grass footprint; rows sized to their content."""
    pad = 10
    cw = max(64 * (e["footprint"][0]) + 8 for _, es in rows for e in es if e)
    hs = []
    for _, es in rows:
        hs.append(max([e["size"][1] + 16 * e["footprint"][0] - 16 * e["footprint"][0] + 6 for e in es if e] + [40]) + 14)
    W, H = lw + (cw + pad) * 3, 18 + sum(hs)
    c = Image.new("RGBA", (W, H), BG)
    y = 18
    for (lab, es), h in zip(rows, hs):
        for lv, e in enumerate(es):
            if not e:
                continue
            n = e["footprint"][0]
            cx = lw + lv * (cw + pad) + cw // 2
            ground_y = y + h - 12          # bottom corner of the footprint
            ox, oy = cx - 32, ground_y - 32 * n
            draw_ground(c, ox, oy, [(i, j) for i in range(n) for j in range(n)])
            place(c, ox, oy, e, 0, 0)
        y += h
    c = scaled(c, scale)
    d = ImageDraw.Draw(c)
    label(d, 8, 6, title, center=False)
    y = 18
    for (lab, es), h in zip(rows, hs):
        label(d, lw * scale // 2, (y + h // 2) * scale, lab)
        for lv, e in enumerate(es):
            if e:
                label(d, (lw + lv * (cw + pad) + cw // 2) * scale, (y + h - 9) * scale,
                      f"L{lv + 1} {e['footprint'][0]}x{e['footprint'][0]}")
        y += h
    c.convert("RGB").save(path)
    return path


def era_sheet(M, era, path, scale=3, types=None):
    B = M["buildings"][era]
    types = types or [t for t in M["types"] if any(B.get(t) or [])]
    return _cell_grid(M, [(t, B[t]) for t in types], path, f"{era}: every type, levels 1-3 (pixels x{scale})", True,
                      scale)


def lineage_sheet(M, typ, eras, path, scale=3):
    rows = [(e, M["buildings"].get(e, {}).get(typ, [None] * 3)) for e in eras]
    return _cell_grid(M, rows, path, f"{typ}: levels 1-3 in each era (pixels x{scale})", False, scale)


# ------------------------------------------------------------------ the sample town
N = 12
ROADS = {(x, 5) for x in range(N)} | {(6, y) for y in range(N)} | {(x, 9) for x in range(3, 7)} | {(3, y) for y in range(5, 10)}
WATER = {(10, 0), (11, 0), (10, 1), (11, 1), (11, 2), (9, 0)}
LAYOUT = [  # type, level, gx, gy (footprint min tile)
    ("barracks", 3, 0, 0), ("workshop", 2, 2, 0), ("food", 3, 0, 2), ("homes", 1, 2, 2), ("homes", 3, 3, 2),
    ("homes", 2, 2, 3), ("decor", 1, 3, 3), ("homes", 2, 4, 3), ("homes", 1, 5, 3), ("hero_monument", 1, 4, 4),
    ("homes", 3, 5, 4), ("wonder", 3, 7, 1), ("homes", 2, 7, 4), ("homes", 1, 8, 4), ("decor", 2, 9, 4),
    ("workshop", 3, 10, 3), ("food", 1, 0, 6), ("homes", 1, 2, 6), ("homes", 2, 2, 7), ("homes", 3, 4, 6),
    ("homes", 1, 5, 6), ("market", 2, 4, 7), ("homes", 2, 0, 8), ("homes", 3, 1, 8), ("decor", 3, 2, 8),
    ("homes", 1, 1, 10), ("homes", 2, 2, 10), ("hero_monument", 3, 4, 10), ("homes", 3, 5, 10), ("market", 3, 7, 6),
    ("homes", 2, 9, 6), ("homes", 1, 10, 6), ("hero_monument", 2, 11, 6), ("homes", 3, 7, 8), ("homes", 1, 8, 8),
    ("workshop", 1, 9, 8), ("decor", 1, 11, 8), ("homes", 2, 7, 9), ("homes", 1, 8, 9), ("homes", 3, 7, 10),
    ("homes", 2, 8, 10),
]
TREES = [("trees_round", 0, 4), ("tree_pine", 1, 4), ("trees_pine", 4, 0), ("shrubs", 5, 0), ("tree_round", 4, 1),
         ("trees_round", 11, 10), ("trees_pine", 10, 11), ("tree_pine", 11, 11), ("rocks", 0, 11), ("shrubs", 1, 11),
         ("flowers", 9, 11), ("tree_round", 9, 10), ("shrubs", 7, 0), ("trees_round", 8, 0), ("tree_pine", 5, 1),
         ("rocks", 5, 2), ("tree_round", 0, 10), ("flowers", 4, 2), ("trees_pine", 10, 10), ("shrubs", 11, 9),
         ("tree_round", 2, 11), ("flowers", 6, 0)]


def road_mask(x, y, roads):
    m = 0
    for bit, (dx, dy) in ((1, (0, -1)), (2, (1, 0)), (4, (0, 1)), (8, (-1, 0))):
        if (x + dx, y + dy) in roads:
            m |= bit
    return m


def shore_mask(x, y):
    m = 0
    for bit, (dx, dy) in ((1, (0, -1)), (2, (1, 0)), (4, (0, 1)), (8, (-1, 0))):
        q = (x + dx, y + dy)
        if q not in WATER and 0 <= q[0] < N and 0 <= q[1] < N:
            m |= bit
    return m


def town(M, era, scale=1):
    W, H = 64 * N + 40, 32 * N + 150
    c = Image.new("RGBA", (W, H), (28, 30, 40, 255))
    ox, oy = W // 2 - 32, 120
    used = set()
    items = []
    for t, lv, gx, gy in LAYOUT:
        e = M["buildings"][era][t][lv - 1]
        if not e:
            continue
        n = e["footprint"][0]
        cells = {(gx + i, gy + j) for i in range(n) for j in range(n)}
        if cells & (used | ROADS | WATER) or any(x >= N or y >= N for x, y in cells):
            continue
        used |= cells
        items.append((gx + gy + (n - 1), gx, e, gy))
    for name, gx, gy in TREES:
        if (gx, gy) in used | ROADS | WATER:
            continue
        used.add((gx, gy))
        items.append((gx + gy, gx, {**M["nature"][name], "footprint": [1, 1]}, gy))
    gr = M["ground"]
    for gy in range(N):
        for gx in range(N):
            if (gx, gy) in WATER:
                msk = shore_mask(gx, gy)
                t = gr["shore"][msk] if msk else gr["water"][(gx + gy) % 2]
            else:
                t = gr["grass"][(gx * 7 + gy * 13) % len(gr["grass"])]
            c.alpha_composite(img(t), tile_xy(ox, oy, gx, gy))
            if (gx, gy) in ROADS and era in M["roads"]:
                c.alpha_composite(img(M["roads"][era]["tiles"][road_mask(gx, gy, ROADS)]), tile_xy(ox, oy, gx, gy))
    fixed = [(k, gx, gy, e) for k, gx, e, gy in items]
    for k, gx, gy, e in sorted(fixed, key=lambda t: (t[0], t[1])):
        place(c, ox, oy, e, gx, gy)
    return scaled(c, scale) if scale > 1 else c


def renovation(M, eras, path, cols=4):
    tiles = [town(M, e) for e in eras]
    w, h = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGBA", (w * cols, h * rows), BG)
    d = ImageDraw.Draw(sheet)
    for i, (e, t) in enumerate(zip(eras, tiles)):
        x, y = (i % cols) * w, (i // cols) * h
        sheet.alpha_composite(t, (x, y))
        label(d, x + w // 2, y + 10, f"{i}: {e}")
    sheet.convert("RGB").save(path, quality=90)
    return path


def main():
    a = sys.argv[1:]

    def opt(n, dflt=None):
        return a[a.index(n) + 1] if n in a else dflt
    out = opt("--out", os.path.join(HERE, "out", "_town"))
    os.makedirs(out, exist_ok=True)
    M = json.load(open(os.path.join(ART, "town_art.json")))
    sel = opt("--eras", "all")
    eras = [e for e in (",".join(M["eras"]) if sel == "all" else sel).split(",") if e in M["buildings"]]
    for e in eras:
        small = [t for t in M["types"] if t != "wonder"]
        print(era_sheet(M, e, os.path.join(out, f"{e}_sheet.png"), types=small))
        print(era_sheet(M, e, os.path.join(out, f"{e}_wonder.png"), types=["wonder"], scale=3))
        if "--town" in a:
            p = os.path.join(out, f"town_{e}.png")
            town(M, e, 2).convert("RGB").save(p)
            print(p)
    if opt("--lineage"):
        for t in opt("--lineage").split(","):
            print(lineage_sheet(M, t, eras, os.path.join(out, f"lineage_{t}.png")))
    if "--renovation" in a:
        print(renovation(M, eras, os.path.join(out, "renovation.jpg")))


if __name__ == "__main__":
    main()
