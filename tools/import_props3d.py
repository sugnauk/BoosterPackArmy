#!/usr/bin/env python3
"""Bring the low-poly battlefield props (design/models3d/out/_props/props.glb, built by design/models3d/props/) into
the game.

Every prop (one mesh object in the glb, named after it) is baked into one compact file the battlefield draws with one
MultiMesh per prop kind (scripts/deck/props3d.gd, shaders/prop3d.gdshader):

- a shared colour table: each palette colour used (looked up in the glb's own palette image, so palette growth can't
  shift it) with a flag: 0 = a fixed colour, 1 = recoloured per instance in the game (the kit's prop_tint* greys: the
  grey is kept as the shade), 2 = emissive (glow_* faces: flames, sci-fi lights), 3 = a night light (lamp_* faces:
  windows, lanterns, searchlights; lit at dusk and night);
- per prop: positions quantised to 16 bits in its bounds, normals to 8 bits (the faces are flat, so a vertex is shared
  only by faces with the same normal and colour), a colour index per vertex and 16-bit triangle indices.

The file is zlib-compressed; nothing else ships (no glb or palette image).

Writes:
  assets/gen/props3d/props.p3d
  assets/gen/props3d/props3d.json   {file, bytes, props: {name: {group, sway, shadow, flat, fit, tris, verts, size, ...}}}

Usage:
  python3 tools/import_props3d.py            bake the library
  python3 tools/import_props3d.py --sheet P  also draw a contact sheet of the baked props (in their game tints) to P
"""
import json
import os
import struct
import sys
import zlib
from io import BytesIO

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from import_units3d import load_glb, accessor  # noqa: E402  (the glTF readers only)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "design", "models3d", "out", "_props")
OUT = os.path.join(ROOT, "assets", "gen", "props3d")
MAGIC = b"P3D1"
TINT = {(255, 255, 255), (200, 200, 200), (150, 150, 150), (100, 100, 100)}  # props/lib.py: prop_tint*


def read_props(path):
    j, b = load_glb(path)
    pal = None
    if j.get("images"):
        im = j["images"][0]
        bv = j["bufferViews"][im["bufferView"]]
        raw = b[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        pal = np.asarray(Image.open(BytesIO(raw)).convert("RGB"))
    mats = [m.get("name", "") for m in j.get("materials", [])]
    out = {}
    for node in j["nodes"]:
        if "mesh" not in node:
            continue
        P, N, C, F, I = [], [], [], [], []
        base = 0
        for prim in j["meshes"][node["mesh"]]["primitives"]:
            at = prim["attributes"]
            pos = accessor(j, b, at["POSITION"]).astype(np.float64)
            nrm = accessor(j, b, at["NORMAL"]).astype(np.float64)
            uv = accessor(j, b, at["TEXCOORD_0"]).astype(np.float64)
            h, w = pal.shape[:2]
            px = np.clip(np.floor(uv[:, 0] * w), 0, w - 1).astype(int)
            py = np.clip(np.floor(uv[:, 1] * h), 0, h - 1).astype(int)
            col = pal[py, px]
            mname = mats[prim["material"]] if "material" in prim else ""
            glow = 2 if "Glow" in mname else (3 if "Lamp" in mname else 0)
            idx = accessor(j, b, prim["indices"]).reshape(-1).astype(np.int64)
            P.append(pos)
            N.append(nrm)
            C.append(col)
            F.append(np.full(len(pos), glow, np.int64))
            I.append(idx + base)
            base += len(pos)
        out[node["name"]] = (np.concatenate(P), np.concatenate(N), np.concatenate(C), np.concatenate(F), np.concatenate(I))
    return out


def main():
    info = json.load(open(os.path.join(SRC, "_info.json")))
    meshes = read_props(os.path.join(SRC, "props.glb"))
    # the shared colour table: (r, g, b, flag)
    table = {}
    baked = []
    for name, (pos, nrm, col, flag, idx) in meshes.items():
        tint = np.array([tuple(c) in TINT for c in col.tolist()])
        flag = np.where(tint & (flag == 0), 1, flag)
        keys = [(int(c[0]), int(c[1]), int(c[2]), int(f)) for c, f in zip(col, flag)]
        ci = np.array([table.setdefault(k, len(table)) for k in keys], np.int64)
        lo, hi = pos.min(0), pos.max(0)
        span = np.maximum(hi - lo, 1e-6)
        qp = np.clip(np.round((pos - lo) / span * 65535), 0, 65535).astype(np.int64)
        nn = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        qn = np.clip(np.round(nn * 127), -127, 127).astype(np.int64)
        key = np.concatenate([qp, qn, ci[:, None]], axis=1)
        uk, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        order = np.argsort(first)
        remap = np.empty(len(order), np.int64)
        remap[order] = np.arange(len(order))
        sel = first[order]
        tri = remap[inv[idx]].reshape(-1, 3)
        tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
        if len(sel) > 65535:
            raise ValueError(f"{name}: too many vertices")
        baked.append((name, qp[sel], qn[sel], ci[sel], tri, lo, hi))
    if len(table) > 255:
        raise ValueError("more than 255 colours")
    buf = BytesIO()
    buf.write(MAGIC)
    buf.write(struct.pack("<HB", len(baked), len(table)))
    for (r, g, b2, f), _ in sorted(table.items(), key=lambda kv: kv[1]):
        buf.write(struct.pack("<4B", r, g, b2, f))
    index = {}
    for name, qp, qn, ci, tri, lo, hi in baked:
        nb = name.encode()
        start = buf.tell()
        buf.write(struct.pack("<B", len(nb)) + nb)
        buf.write(struct.pack("<HI", len(qp), tri.size))
        buf.write(struct.pack("<6f", *lo, *hi))
        for k in range(3):
            buf.write(np.diff(qp[:, k], prepend=0).astype(np.int16).view(np.uint16).astype("<u2").tobytes())
        for k in range(3):
            buf.write(qn[:, k].astype(np.int8).tobytes())
        buf.write(ci.astype(np.uint8).tobytes())
        buf.write(tri.astype("<u2").tobytes())
        I = info["props"].get(name, {})
        index[name] = {"group": I.get("group", ""), "sway": I.get("sway", 0.0), "shadow": I.get("shadow", True),
                       "flat": I.get("flat", False), "fit": I.get("fit", False), "cloth": I.get("cloth", 0.0),
                       "billow": I.get("billow", 0.0), "tris": int(len(tri)), "verts": int(len(qp)),
                       "size": [round(float(hi[0] - lo[0]), 3), round(float(hi[1] - lo[1]), 3), round(float(hi[2] - lo[2]), 3)],
                       "height": round(float(hi[1]), 3), "raw": buf.tell() - start}
    data = zlib.compress(buf.getvalue(), 9)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "props.p3d"), "wb") as fh:
        fh.write(data)
    groups = {}
    for n, I in index.items():
        groups.setdefault(I["group"], []).append(n)
    with open(os.path.join(OUT, "props3d.json"), "w") as fh:
        json.dump({"file": "res://assets/gen/props3d/props.p3d", "bytes": len(data), "colours": len(table),
                   "groups": groups, "props": index}, fh, indent=1)
    tris = sum(I["tris"] for I in index.values())
    print(f"{len(index)} props, {tris} tris, {len(table)} colours -> props.p3d {len(data) / 1024:.1f} KB")
    if "--sheet" in sys.argv:
        sheet(sys.argv[sys.argv.index("--sheet") + 1], baked, table, index)


# ------------------------------------------------------------------ the contact sheet (a tiny flat-shaded rasteriser)
SHEET_TINT = {"grass": (106, 160, 70), "flower": (106, 160, 70), "rock": (150, 146, 136), "decal": (110, 128, 80),
              "board": (196, 190, 172)}
TEAM = (178, 40, 40)


def sheet(path, baked, table, index):
    from PIL import ImageDraw
    cols = 10
    cw, ch = 200, 190
    order = sorted(baked, key=lambda b: (["tree", "bush", "grass", "flower", "rock", "camp", "fire", "debris", "modern",
                                         "future", "decal", "board", "globe"].index(index[b[0]]["group"]), b[0]))
    rows = (len(order) + cols - 1) // cols
    im = Image.new("RGB", (cols * cw, rows * ch), (40, 44, 52))
    dr = ImageDraw.Draw(im)
    ctab = sorted(table.items(), key=lambda kv: kv[1])
    light = np.array([-0.45, 0.8, 0.4])
    light /= np.linalg.norm(light)
    yaw, pitch = np.radians(-25), np.radians(38)
    Ry = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])
    Rx = np.array([[1, 0, 0], [0, np.cos(pitch), -np.sin(pitch)], [0, np.sin(pitch), np.cos(pitch)]])
    M = Rx @ Ry
    for i, (name, qp, qn, ci, tri, lo, hi) in enumerate(order):
        I = index[name]
        r, c = divmod(i, cols)
        ox, oy = c * cw, r * ch
        dr.rectangle((ox + 3, oy + 3, ox + cw - 4, oy + ch - 4), fill=(58, 64, 74))
        pos = lo + qp / 65535.0 * np.maximum(hi - lo, 1e-6)
        if I["fit"]:
            pos = pos * np.array([1.5, 1.0, 1.25])
        nrm = qn / 127.0
        tint = SHEET_TINT.get(I["group"], TEAM)
        v = pos @ M.T
        size = max(np.ptp(v[:, 0]), np.ptp(v[:, 1]), 0.4)
        k = min(150.0 / size, 120.0)
        cx = (v[:, 0].max() + v[:, 0].min()) / 2
        cy = (v[:, 1].max() + v[:, 1].min()) / 2
        sx = ox + cw / 2 + (v[:, 0] - cx) * k
        sy = oy + ch / 2 - 8 - (v[:, 1] - cy) * k
        depth = v[:, 2]
        t = tri
        fd = depth[t].mean(1)
        for f in np.argsort(fd):
            a, b2, c2 = t[f]
            n = nrm[a]
            if (n @ M.T)[2] < -0.05:
                continue  # back face
            (cr, cg, cb, fl), _ = ctab[ci[a]]
            col = np.array([cr, cg, cb], float)
            if fl == 1:
                col = np.array(tint, float) * (cr / 255.0)
            lit = 1.0 if fl == 2 else 0.55 + 0.6 * max(0.0, float(n @ light))
            col = np.clip(col * lit, 0, 255).astype(int)
            dr.polygon([(sx[a], sy[a]), (sx[b2], sy[b2]), (sx[c2], sy[c2])], fill=tuple(col))
        lbl = f"{name}  {I['tris']}"
        dr.text((ox + 8, oy + ch - 18), lbl, fill=(240, 232, 210))
        dr.text((ox + 8, oy + 6), I["group"], fill=(150, 160, 175))
    im.save(path)
    print("sheet ->", path)


if __name__ == "__main__":
    main()
