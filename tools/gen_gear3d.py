#!/usr/bin/env python3
"""The gear the battle's dead drop (scripts/deck/gear_layer.gd): each 3D unit's own helmet, shield, weapon and banner,
cut from the same kit build that makes its model (design/models3d: kit.py, parts/, factions/, player/), so what falls
is that army's own kit: bronze crested helmets in the ancient ages, kettle hats and heater shields in the medieval,
shakos in the Napoleonic, Brodie helmets and rifles in the Great War, whatever the unit wears and holds.

Every helmet and held gear item the kit builds is logged as it is added (its vertices and faces), centred on its own
middle and kept in its rest orientation. A piece shared by several units (the same helmet in one army) is kept once.
Too big (a siege engine, a war wagon) or too small to read pieces are left out, so are worn things (quivers, capes).

Writes:
  assets/gen/units3d/<faction>/_gear.g3d   (zlib) "GEAR1", colour table, then per piece: kind, its rest place on the
                                           body (model units, Godot axes), quantised vertices (int8) and triangles
  data/deck/gear3d.json                    {"units": {"fid/uid": [piece index, ...]}, "factions": {fid: path},
                                            "kinds": [...]}
Usage (Blender as a Python module: `import bpy`):
  python3 tools/gen_gear3d.py [faction-id ...]
"""
import json
import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "design", "models3d")
OUT = os.path.join(ROOT, "assets", "gen", "units3d")
INDEX = os.path.join(ROOT, "data", "deck", "gear3d.json")
sys.path.insert(0, MODELS)
import build  # noqa: E402  (design/models3d/build.py: the factions and parts, loaded the way the models are built)
import kit  # noqa: E402

KINDS = ["helmet", "shield", "weapon", "banner"]
MAX_SIZE = 0.75  # model units (a man is about 0.82 tall): bigger is not something a man drops
MIN_SIZE = 0.035
MAX_PER_UNIT = 3

_log = []
_depth = [0]


def kind_of(name, hands):
    n = name.lower()
    if any(w in n for w in ("banner", "standard", "flag", "vexill", "aquila", "jolly_roger", "pennant")):
        return "banner"
    if any(w in n for w in ("shield", "pelte", "buckler", "scutum", "aspis", "targe", "pavise", "kite", "heater", "chimalli",
                            "isihlangu", "tate", "b32_round")):
        return "shield"
    if any(w in n for w in ("bicycle", "ammo_box", "handset", "rope")):
        return ""  # (carried, not dropped: they'd read as clutter)
    if hands:
        return "weapon"
    return ""


def wrap(table, kindf):
    for name, fn in list(table.items()):
        def w(k, *a, _fn=fn, _name=name, **kw):
            v0, f0 = len(k.v), len(k.f)
            _depth[0] += 1
            try:
                return _fn(k, *a, **kw)
            finally:
                _depth[0] -= 1
                if _depth[0] == 0:
                    kd = kindf(_name)
                    if kd:
                        _log.append((kd, _name, v0, len(k.v), f0, len(k.f)))
        table[name] = w


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def piece(k, v0, v1, f0, f1):
    """The piece's vertices (Godot axes: x, z, -y), centred, its rest middle, its triangles and their colours."""
    P = [(p.x, p.z, -p.y) for p in k.v[v0:v1]]
    if not P:
        return None
    lo = [min(p[a] for p in P) for a in range(3)]
    hi = [max(p[a] for p in P) for a in range(3)]
    size = max(hi[a] - lo[a] for a in range(3))
    if size > MAX_SIZE * k.s or size < MIN_SIZE:
        return None
    c = [(lo[a] + hi[a]) / 2 for a in range(3)]
    P = [tuple(p[a] - c[a] for a in range(3)) for p in P]
    tris, cols = [], []
    for fa, col in zip(k.f[f0:f1], k.fc[f0:f1]):
        idx = [i - v0 for i in fa]
        if min(idx) < 0 or max(idx) >= len(P):
            continue
        for t in range(1, len(idx) - 1):
            tris.append((idx[0], idx[t], idx[t + 1]))
            cols.append(hexc(kit.PALETTE[col]))
    if not tris:
        return None
    return {"v": P, "c": c, "t": tris, "col": cols, "half": max(hi[a] - lo[a] for a in range(3)) / 2}


def encode(pieces):
    """One faction's pieces: "GEAR1", n colours (RGB), n pieces, then per piece: kind, rest middle (3 f32), half size
    (f32), nv, nt, vertices (3 int8 in +-half), triangles (3 uint8, uint16 past 255 vertices), a colour index per
    triangle (uint8)."""
    table = []
    tix = {}
    for p in pieces:
        for col in p["col"]:
            if col not in tix:
                tix[col] = len(table)
                table.append(col)
    if len(table) > 255:
        raise ValueError("too many gear colours")
    b = bytearray(b"GEAR1")
    b += struct.pack("<HH", len(table), len(pieces))
    for col in table:
        b += bytes(col)
    for p in pieces:
        h = max(p["half"], 1e-4)
        b += struct.pack("<B4fHH", KINDS.index(p["kind"]), p["c"][0], p["c"][1], p["c"][2], h, len(p["v"]), len(p["t"]))
        for v in p["v"]:
            b += struct.pack("<3b", *(int(round(max(-1.0, min(1.0, x / h)) * 127)) for x in v))
        for t in p["t"]:
            b += struct.pack("<3B" if len(p["v"]) <= 255 else "<3H", *t)
        b += bytes(tix[col] for col in p["col"])
    return zlib.compress(bytes(b), 9)


def main():
    only = set(sys.argv[1:])
    mods = build.load_factions()
    wrap(kit.HELMETS, lambda n: "helmet" if n != "band" else "")
    wrap(kit.GEAR, lambda n: kind_of(n, kit.gear_hands(n)))
    index = json.load(open(INDEX)) if os.path.exists(INDEX) and only else {"units": {}, "factions": {}}
    index["kinds"] = KINDS
    for m in mods:
        F = m.FACTION
        fid = F["id"]
        if fid == "kit_tests" or (only and fid not in only):
            continue
        pieces, seen = [], {}
        for uid, spec in F["units"].items():
            u = {**F.get("style", {}), **spec}
            builder = u.get("build") or kit.BUILDERS[u.get("type", "humanoid")]
            del _log[:]
            k = builder(u)
            mine = []
            for kd, name, v0, v1, f0, f1 in _log:
                p = piece(k, v0, v1, f0, f1)
                if p is None:
                    continue
                p["kind"] = kd
                key = json.dumps([kd, [[round(x, 4) for x in v] for v in p["v"]], p["t"], p["col"]])
                if key not in seen:
                    seen[key] = len(pieces)
                    pieces.append(p)
                if seen[key] not in mine:
                    mine.append(seen[key])
            # a helmet first, then a shield, then the rest (a man drops a few things at most)
            mine.sort(key=lambda i: KINDS.index(pieces[i]["kind"]))
            if mine:
                index["units"]["%s/%s" % (fid, uid)] = mine[:MAX_PER_UNIT] + [i for i in mine if pieces[i]["kind"] == "banner"][:1]
        if not pieces:
            continue
        os.makedirs(os.path.join(OUT, fid), exist_ok=True)
        path = os.path.join(OUT, fid, "_gear.g3d")
        data = encode(pieces)
        with open(path, "wb") as fh:
            fh.write(data)
        index["factions"][fid] = "res://assets/gen/units3d/%s/_gear.g3d" % fid
        print("%s: %d pieces, %d bytes" % (fid, len(pieces), len(data)))
    index["units"] = dict(sorted(index["units"].items()))
    index["factions"] = dict(sorted(index["factions"].items()))
    with open(INDEX, "w") as fh:
        json.dump(index, fh, indent=0, sort_keys=True)
        fh.write("\n")
    print("wrote", INDEX, len(index["units"]), "units")


if __name__ == "__main__":
    main()
