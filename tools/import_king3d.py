#!/usr/bin/env python3
"""Bring the general's modular low-poly kit (design/models3d/king -> out/king/king_kit.{npz,json}) into the game.

The game mixes the parts at runtime (scripts/action/king3d.gd): it decodes the chosen parts, recolours the king_
channels with the player's colours, reshapes the figure for the build and draws it with the units' skinning shader
(shaders/unit_vat.gdshader) and the bone animation of the chosen weapon (with or without a shield).

Writes:
  assets/gen/king3d/king.k3d   zlib: "K3D1", then every part (positions u16 in the part's bounds, normals s8, colour
                               u8 = index into colors, bone u8 = index into bones, triangles u16), then every
                               distinct animation (frames x bones x 3x4 half floats: the bone texture, as stored)
  data/deck/king3d.json        categories and options (names, eras, parts, rules), builds, anchors, colours,
                               bones, parts {offset, verts, tris, lo, hi}, anims {offset, bones}, sets -> anim

Usage: python3 tools/import_king3d.py   (after: cd design/models3d && python3 king/build_king.py)
"""
import json
import os
import sys
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "design", "models3d", "out", "king")
OUT = os.path.join(ROOT, "assets", "gen", "king3d", "king.k3d")
INDEX = os.path.join(ROOT, "data", "deck", "king3d.json")
MAGIC = b"K3D1"


def pack_part(P, N, C, B, T):
    """Quantise and merge identical vertices; returns (bytes, verts, tris, lo, hi)."""
    lo, hi = P.min(0), P.max(0)
    span = np.maximum(hi - lo, 1e-6)
    qp = np.clip(np.round((P - lo) / span * 65535), 0, 65535).astype(np.uint16)
    nn = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    qn = np.clip(np.round(nn * 127), -127, 127).astype(np.int8)
    key = np.concatenate([qp.astype(np.int64), qn.astype(np.int64), C[:, None].astype(np.int64),
                          B[:, None].astype(np.int64)], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    order = np.argsort(first)
    remap = np.empty(len(order), np.int64)
    remap[order] = np.arange(len(order))
    sel = first[order]
    qp, qn, C, B = qp[sel], qn[sel], C[sel], B[sel]
    tri = remap[inv[T.reshape(-1)]].reshape(-1, 3)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    nv = len(sel)
    if nv > 65535:
        raise ValueError("too many vertices")
    raw = b"".join([qp[:, k].astype("<u2").tobytes() for k in range(3)] + [qn[:, k].tobytes() for k in range(3)] +
                   [C.astype(np.uint8).tobytes(), B.astype(np.uint8).tobytes(), tri.astype("<u2").tobytes()])
    return raw, nv, len(tri), lo, hi


def main():
    js = os.path.join(SRC, "king_kit.json")
    if not os.path.isfile(js):
        sys.exit("no %s: build it first (cd design/models3d && python3 king/build_king.py)" % js)
    I = json.load(open(js))
    A = np.load(os.path.join(SRC, "king_kit.npz"))
    if len(I["colors"]) > 255 or len(I["bones"]) > 255:
        sys.exit("too many colours / bones")
    blob = bytearray(MAGIC)
    parts = {}
    for pid in sorted(I["parts"]):
        raw, nv, nt, lo, hi = pack_part(A[pid + "|pos"].astype(np.float64), A[pid + "|nrm"].astype(np.float64),
                                        A[pid + "|col"], A[pid + "|bone"], A[pid + "|tri"])
        parts[pid] = {"o": len(blob), "v": nv, "t": nt, "lo": [round(float(x), 6) for x in lo],
                      "hi": [round(float(x), 6) for x in hi]}
        if I["parts"][pid].get("canon"):
            parts[pid]["canon"] = True
        blob += raw
    # animations: one block per distinct bone animation (sets with identical motion share it)
    anims, sets, seen = {}, {}, {}
    for sid in sorted(I["sets"]):
        M = A["anim/%s|mats" % sid].astype(np.float16)
        raw = M.astype("<f2").tobytes()
        h = hash(raw)
        if h not in seen or seen[h][1] != raw:
            aid = "a%d" % len(anims)
            anims[aid] = {"o": len(blob), "bones": I["sets"][sid]["bones"], "frames": int(M.shape[0])}
            seen[h] = (aid, raw)
            blob += raw
        sets[sid] = seen[h][0]
    comp = zlib.compress(bytes(blob), 9)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if not os.path.isfile(OUT) or open(OUT, "rb").read() != comp:
        open(OUT, "wb").write(comp)
    pal = I["palette"]
    colors = []
    for c in I["colors"]:
        h = pal[c].lstrip("#")
        colors.append({"n": c, "rgb": [int(h[i:i + 2], 16) for i in (0, 2, 4)]})
    index = {"version": 1, "file": "res://assets/gen/king3d/king.k3d", "bytes": len(comp), "raw": len(blob),
             "fps": 24, "clips": {"Idle": [0, 48, True], "Walk": [48, 20, True], "Attack": [68, 23, False]},
             "categories": I["categories"], "builds": I["builds"], "anchors": {k: [{"m": a["m"], "bone": a["bone"]}
                                                                                  for a in v]
                                                                              for k, v in I["anchors"].items()},
             "rest": I.get("rest", {}), "divisions": I["divisions"], "charges": I["charges"], "legacy": I["legacy"], "bones": I["bones"],
             "colors": colors, "channels": I["channels"], "parts": parts, "anims": anims, "sets": sets}
    json.dump(index, open(INDEX, "w"), indent=None, separators=(",", ":"), sort_keys=True)
    open(INDEX, "a").write("\n")
    n_opt = sum(len(c["options"]) for c in I["categories"])
    print("king3d: %d categories, %d options, %d parts (%d verts, %d tris), %d animations for %d sets; %.2f MB "
          "(%.2f MB raw), index %.0f KB" % (len(I["categories"]), n_opt, len(parts), sum(p["v"] for p in parts.values()),
                                           sum(p["t"] for p in parts.values()), len(anims), len(sets), len(comp) / 1e6,
                                           len(blob) / 1e6, os.path.getsize(INDEX) / 1e3))


if __name__ == "__main__":
    main()
