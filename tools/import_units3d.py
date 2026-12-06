#!/usr/bin/env python3
"""Bring the low-poly 3D army units (design/models3d/out/<faction>/<unit>.glb) into the game.

Each glb (one rigidly skinned mesh, an armature and the clips Idle, Walk and Attack) is baked into a lean `.u3d` file
the battle renderer draws hundreds of with one MultiMesh per unit type (scripts/deck/units3d.gd, shaders/unit_vat.gdshader):

- the mesh: positions quantised to 16 bits in the model's bounds, normals to 8 bits, the palette colour of each
  vertex (looked up in the glb's own palette image, so later palette growth can't shift it) as an index into a small
  per-model colour table, and the one bone each vertex follows (the kit skins every vertex to exactly one bone);
- the animation: every bone's skinning matrix (3x4, half floats) at every frame of every clip, sampled at 24 fps
  exactly as glTF plays it (Idle 48 + Walk 20 frames, looped; Attack 23 frames, 0..22). The game rebuilds this block
  as an RGBA16F texture (3 texels per bone, one row per frame) and the vertex shader skins with it;
- the levels of detail: the same model with about 60% and a quarter of the triangles (LOD_RATIOS), for soldiers
  further from the camera and for the sun's shadow pass. Each rigid part of one colour (one bone, one palette entry)
  is decimated on its own with Blender's edge collapse (bpy), so silhouettes, colour patches and the one-bone skinning
  survive (the middle level keeps every box-sized piece whole); the result is snapped onto the full model's own
  vertices, so a level is just an index list drawn over the same vertex data and bone texture.

Packed for size, losslessly: positions as per-axis deltas, triangle indices as deltas from the previous index, the
bone texture as per-channel deltas from the previous frame, the 16-bit streams split into byte planes (U3D3).
The whole file is zlib-compressed. No glb, palette image or Godot import ships: the .u3d files and the index are all.

Writes:
  assets/gen/units3d/<faction>/<unit>.u3d
  data/deck/units3d.json   {fps, clips, factions: {fid: {level (campaign stage, 0 for a cut army), skin (art id), age, name,
                            units, player?}}, by_level: {stage: fid}, by_skin: {art id: fid},
                            units: {"fid/uid": {path, name, type, boss, role, tris, verts, lods, bones, height, radius, depth, bytes,
                                                player_channels?}}}
  The player's own troops (design/models3d/player/, factions marked "player") are listed with "player": true and
  never in by_level or by_skin; each of their units lists player_channels {channel: index into its colour table} for
  the house colours (the `player_` palette entries of design/models3d/parts/player.py), so the game can recolour them.

Usage:
  python3 tools/import_units3d.py            import every faction in design/models3d/out (kit_tests excepted)
  python3 tools/import_units3d.py --check    verify a few baked units against the glb (rest pose)
Factions still being built (a glb missing or unreadable) are skipped unit by unit, so rerun it whenever more arrive.
"""
import json
import os
import re
import shutil
import struct
import sys
import zlib
from io import BytesIO

import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import campaign_stages as CS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "design", "models3d", "out")
OUT = os.path.join(ROOT, "assets", "gen", "units3d")
INDEX = os.path.join(ROOT, "data", "deck", "units3d.json")
SKIP = {"kit_tests"}
# the house colour channels of the player's troops: name -> RGB (the `player_` entries of parts/player.py)
PLAYER_CHANNELS = {m.group(1): tuple(int(m.group(2)[i:i + 2], 16) for i in (0, 2, 4)) for m in re.finditer(
    r'"player_(\w+)": "#([0-9a-fA-F]{6})"', open(os.path.join(ROOT, "design", "models3d", "parts", "player.py")).read())}
FPS = 24
# the clips in file order: name, frames stored, loop. A loop's last glTF key repeats its first, so it isn't stored.
CLIPS = [("Idle", 48, True), ("Walk", 20, True), ("Attack", 23, False)]
MAGIC = b"U3D3"  # see write_mesh/encode_anim for the packing (units3d.gd reads it)
# the levels of detail after the full model: the share of its triangles each keeps
# (share, piecewise): the middle level (drawn ~30-70 px tall) decimates piece by piece (bigger pieces to 40%) and keeps
# every box whole, about 60% of the model in all; the
# lightest (under ~30 px, and the sun's shadow) decimates whole parts, boxes included, for a true quarter
LOD_RATIOS = ((0.4, True, 12), (0.25, False, 16), (0.08, False, 0))
LOD_KEEP = 12  # piecewise: pieces (connected, one bone and colour) this small (a box) are kept whole
LOD_KEEP_PART = 16  # whole parts: parts this small are kept whole


# ------------------------------------------------------------------ glTF reading
def load_glb(path):
    data = open(path, "rb").read()
    if data[:4] != b"glTF":
        raise ValueError("not a glb")
    jl = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + jl])
    off = 20 + jl
    binv = b""
    if off < len(data):
        bl = struct.unpack("<I", data[off:off + 4])[0]
        binv = data[off + 8:off + 8 + bl]
    return j, binv


DT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5120: np.int8, 5122: np.int16}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def accessor(j, b, i):
    a = j["accessors"][i]
    bv = j["bufferViews"][a["bufferView"]]
    dt = np.dtype(DT[a["componentType"]])
    n = NC[a["type"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride", 0)
    if stride and stride != dt.itemsize * n:
        rows = [np.frombuffer(b, dt, n, off + k * stride) for k in range(a["count"])]
        arr = np.array(rows)
    else:
        arr = np.frombuffer(b, dt, a["count"] * n, off).reshape(a["count"], n)
    if a.get("normalized"):
        arr = arr.astype(np.float32) / float(np.iinfo(dt).max)
    return arr


def quat_mat(q):
    x, y, z, w = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def trs(t, r, s):
    m = np.eye(4)
    m[:3, :3] = quat_mat(r) * np.asarray(s)[None, :]
    m[:3, 3] = t
    return m


def slerp(a, b, u):
    d = float(np.dot(a, b))
    if d < 0:
        b = -b
        d = -d
    if d > 0.9995:
        q = a + (b - a) * u
    else:
        th = np.arccos(d)
        q = (np.sin((1 - u) * th) * a + np.sin(u * th) * b) / np.sin(th)
    return q / np.linalg.norm(q)


def sample(times, vals, interp, t, path):
    if t <= times[0]:
        return vals[0]
    if t >= times[-1]:
        return vals[-1]
    k = int(np.searchsorted(times, t, side="right")) - 1
    if interp == "STEP" or abs(t - times[k]) < 1e-6:
        return vals[k]
    u = (t - times[k]) / (times[k + 1] - times[k])
    if path == "rotation":
        return slerp(vals[k], vals[k + 1], u)
    return vals[k] + (vals[k + 1] - vals[k]) * u


class Rig:
    def __init__(self, j, b):
        self.j = j
        self.nodes = j["nodes"]
        self.parent = {}
        for i, n in enumerate(self.nodes):
            for c in n.get("children", []):
                self.parent[c] = i
        self.rest = []
        for n in self.nodes:
            if "matrix" in n:
                self.rest.append(("m", np.array(n["matrix"]).reshape(4, 4).T))
            else:
                self.rest.append(("trs", [np.array(n.get("translation", [0, 0, 0]), float),
                                          np.array(n.get("rotation", [0, 0, 0, 1]), float),
                                          np.array(n.get("scale", [1, 1, 1]), float)]))
        self.anims = {}
        for an in j.get("animations", []):
            ch = []
            for c in an["channels"]:
                s = an["samplers"][c["sampler"]]
                tm = accessor(j, b, s["input"]).reshape(-1).astype(float)
                vv = accessor(j, b, s["output"]).astype(float)
                if s.get("interpolation") == "CUBICSPLINE":
                    vv = vv.reshape(len(tm), 3, -1)[:, 1]
                ch.append((c["target"]["node"], c["target"]["path"], tm, vv, s.get("interpolation", "LINEAR")))
            self.anims[an["name"]] = ch

    def world(self, clip, t):
        local = {}
        over = {}
        if clip:
            for node, path, tm, vv, ip in self.anims[clip]:
                over.setdefault(node, {})[path] = sample(tm, vv, ip, t, path)
        for i, (kind, v) in enumerate(self.rest):
            if kind == "m":
                local[i] = v
            else:
                o = over.get(i, {})
                local[i] = trs(o.get("translation", v[0]), o.get("rotation", v[1]), o.get("scale", v[2]))
        out = {}

        def w(i):
            if i in out:
                return out[i]
            m = local[i] if i not in self.parent else w(self.parent[i]) @ local[i]
            out[i] = m
            return m
        for i in range(len(self.nodes)):
            w(i)
        return out


# ------------------------------------------------------------------ levels of detail
_bpy = None


def _blender():
    global _bpy
    if _bpy is None:
        try:
            import bpy
        except ImportError:
            sys.exit("import_units3d: the levels of detail need Blender's Python module (pip install bpy)")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _bpy = bpy
    return _bpy


def _collapse(verts, faces, ratio):
    """Blender's edge-collapse decimation of one welded part: (verts, triangles)."""
    bpy = _blender()
    me = bpy.data.meshes.new("lod")
    me.from_pydata(verts.tolist(), [], faces.tolist())
    me.update()
    ob = bpy.data.objects.new("lod", me)
    bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new("d", "DECIMATE")
    md.ratio = ratio
    md.use_collapse_triangulate = True
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m2 = ev.to_mesh()
    V = np.array([v.co[:] for v in m2.vertices], np.float64).reshape(-1, 3)
    F = []
    for poly in m2.polygons:
        vs = list(poly.vertices)
        for t in range(1, len(vs) - 1):
            F.append([vs[0], vs[t], vs[t + 1]])
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return V, np.array(F, np.int64).reshape(-1, 3)


def make_lod(qp, qn, ci, bone, tri, ratio, piecewise, keep_n=None):
    """The model at about `ratio` of its triangles, as triangles over the full model's own vertices (so a level of
    detail costs only its index list): each (bone, colour) part (piecewise: each of its connected pieces bigger than a
    box) is decimated alone, then every corner of the result
    snaps to the part's nearest vertex whose normal best matches the new face (positions on the grid of the full
    model's quantised ones)."""
    pos = qp.astype(np.float64)
    nrm = qn.astype(np.float64) / 127.0
    fkey = bone[tri[:, 0]].astype(np.int64) * 256 + ci[tri[:, 0]]
    out = []
    for k in np.unique(fkey):
        T = tri[fkey == k]
        if len(T) <= (keep_n if keep_n is not None else (LOD_KEEP if piecewise else LOD_KEEP_PART)):
            out.append(T)
            continue
        if piecewise:
            # the pieces of the part (a wheel, a strap, a box): small ones are kept whole, the rest decimated
            u, inv = np.unique(pos[T.reshape(-1)], axis=0, return_inverse=True)
            F0 = inv.reshape(-1, 3)
            g = coo_matrix((np.ones(F0.size), (F0.reshape(-1), np.roll(F0, 1, 1).reshape(-1))), shape=(len(u), len(u)))
            nc, lab = connected_components(g, directed=False)
            flab = lab[F0[:, 0]]
            small = np.bincount(flab, minlength=nc)[flab] <= LOD_KEEP
            out.append(T[small])
            T = T[~small]
            if len(T) == 0:
                continue
        vid = np.unique(T.reshape(-1))  # the part's vertices (the full model's indices)
        u, inv = np.unique(pos[T.reshape(-1)], axis=0, return_inverse=True)
        V, F = _collapse(u, inv.reshape(-1, 3), ratio)
        if len(F) < 2:
            out.append(T)
            continue
        t = V[F]
        fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
        vp = pos[vid]
        res = np.empty(F.shape, np.int64)
        tree = cKDTree(vp)
        kk = min(8, len(vid))
        for c in range(3):
            d, nb_ = tree.query(t[:, c], k=kk)  # the nearest few (a spot holds one vertex per normal)
            d, nb_ = d.reshape(len(t), kk), nb_.reshape(len(t), kk)
            near = d <= d[:, :1] + 1e-3
            score = np.where(near, (fn[:, None, :] * nrm[vid][nb_]).sum(-1), -9.0)
            res[:, c] = vid[nb_[np.arange(len(t)), np.argmax(score, 1)]]
        out.append(res)
    idx = np.concatenate(out)
    keep = (idx[:, 0] != idx[:, 1]) & (idx[:, 1] != idx[:, 2]) & (idx[:, 0] != idx[:, 2])
    idx = idx[keep]
    # snapping can fold two corners onto one spot: drop those slivers too
    p = pos[idx]
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    return idx[area > 0]


def write_mesh(buf, qp, qn, ci, bone, tri):
    for k in range(3):
        d = qp[:, k].astype(np.int32)
        buf.write(np.diff(d, prepend=0).astype(np.int16).view(np.uint16).astype("<u2").tobytes())  # deltas pack better
    for k in range(3):
        buf.write(qn[:, k].tobytes())
    buf.write(ci.astype(np.uint8).tobytes())
    buf.write(bone.astype(np.uint8).tobytes())
    buf.write(index_planes(tri))


def planes16(a):
    """16-bit values as two byte planes (all low bytes, then all high bytes): deflate finds far more runs that way."""
    a = np.asarray(a, np.uint16).reshape(-1)
    return (a & 0xFF).astype(np.uint8).tobytes() + (a >> 8).astype(np.uint8).tobytes()


def index_planes(tri):
    """Triangle indices as wrapping 16-bit deltas from the previous index, in byte planes (flat-shaded meshes number
    their corners nearly in order: the deltas are tiny)."""
    i = np.asarray(tri, np.int64).reshape(-1)
    return planes16(np.diff(i, prepend=0) & 0xFFFF)


def encode_anim(mats):
    """The bone texture ([frames, bones, 3, 4] half floats): each of its 16-bit channels as a run over the frames,
    stored as wrapping deltas from the frame before, in byte planes. Lossless: the game rebuilds the exact halves."""
    nf = mats.shape[0]
    a = mats.astype("<f2").view(np.uint16).reshape(nf, -1).astype(np.int64)
    d = a.copy()
    d[1:] = a[1:] - a[:-1]
    return planes16(d.T & 0xFFFF)


def decode_anim(blob, o, nf, nb):
    n = nf * nb * 12
    lo = np.frombuffer(blob, np.uint8, n, o).astype(np.int64)
    hi = np.frombuffer(blob, np.uint8, n, o + n).astype(np.int64)
    d = (lo | (hi << 8)).reshape(nb * 12, nf).T
    return (np.cumsum(d, axis=0) & 0xFFFF).astype(np.uint16).view("<f2").reshape(nf, nb, 3, 4)


# ------------------------------------------------------------------ baking
def bake(path):
    j, b = load_glb(path)
    mesh_nodes = [n for n in j["nodes"] if "mesh" in n and "skin" in n]
    if len(mesh_nodes) != 1:
        raise ValueError("expected one skinned mesh, found %d" % len(mesh_nodes))
    skin = j["skins"][mesh_nodes[0]["skin"]]
    joints = skin["joints"]
    ibm = accessor(j, b, skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    # the palette image embedded in this glb (its size can differ between builds; the colour is what counts)
    pal = None
    if j.get("images"):
        im = j["images"][0]
        bv = j["bufferViews"][im["bufferView"]]
        raw = b[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        pal = np.asarray(Image.open(BytesIO(raw)).convert("RGB"))
    P, N, C, B, I = [], [], [], [], []
    base = 0
    for prim in j["meshes"][mesh_nodes[0]["mesh"]]["primitives"]:
        at = prim["attributes"]
        pos = accessor(j, b, at["POSITION"]).astype(np.float64)
        nrm = accessor(j, b, at["NORMAL"]).astype(np.float64)
        jn = accessor(j, b, at["JOINTS_0"]).astype(np.int64)
        wt = accessor(j, b, at["WEIGHTS_0"]).astype(np.float64)
        bone = jn[np.arange(len(jn)), np.argmax(wt, axis=1)]
        if "COLOR_0" in at:
            col = accessor(j, b, at["COLOR_0"])[:, :3].astype(np.float64)
            col = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(np.maximum(col, 0), 1 / 2.4) - 0.055)
            col = np.clip(np.round(col * 255), 0, 255).astype(np.uint8)
        elif pal is not None and "TEXCOORD_0" in at:
            uv = accessor(j, b, at["TEXCOORD_0"]).astype(np.float64)
            h, w = pal.shape[:2]
            px = np.clip(np.floor(uv[:, 0] * w), 0, w - 1).astype(int)
            py = np.clip(np.floor(uv[:, 1] * h), 0, h - 1).astype(int)
            col = pal[py, px]
        else:
            col = np.full((len(pos), 3), 200, np.uint8)
        idx = accessor(j, b, prim["indices"]).reshape(-1).astype(np.int64) if "indices" in prim else np.arange(len(pos))
        P.append(pos)
        N.append(nrm)
        C.append(col)
        B.append(bone)
        I.append(idx + base)
        base += len(pos)
    pos = np.concatenate(P)
    nrm = np.concatenate(N)
    col = np.concatenate(C)
    bone = np.concatenate(B)
    idx = np.concatenate(I)
    rig = Rig(j, b)
    # skinning matrices per frame: world(joint) @ inverse bind
    frames = []
    clips = {}
    row = 0
    for name, nf, loop in CLIPS:
        if name not in rig.anims:
            raise ValueError("missing clip " + name)
        clips[name] = {"start": row, "frames": nf, "loop": loop, "seconds": round((nf if loop else nf - 1) / FPS, 4)}
        for f in range(nf):
            W = rig.world(name, f / FPS)
            frames.append(np.stack([W[jt] @ ibm[k] for k, jt in enumerate(joints)]))
        row += nf
    M = np.stack(frames)  # [frames, bones, 4, 4]
    # rest bounds and footprint from Idle frame 0
    M0 = M[0][bone]
    p0 = np.einsum("nij,nj->ni", M0[:, :3, :3], pos) + M0[:, :3, 3]
    # quantise
    lo = pos.min(0)
    hi = pos.max(0)
    span = np.maximum(hi - lo, 1e-6)
    qp = np.clip(np.round((pos - lo) / span * 65535), 0, 65535).astype(np.uint16)
    nn = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    qn = np.clip(np.round(nn * 127), -127, 127).astype(np.int8)
    cols, ci = np.unique(col.reshape(-1, 3), axis=0, return_inverse=True)
    ci = ci.reshape(-1)
    if len(cols) > 255:
        raise ValueError("more than 255 colours")
    if bone.max() > 255:
        raise ValueError("more than 256 bones")
    bone0 = bone  # per glb vertex (verify compares against it)
    # merge identical vertices
    key = np.concatenate([qp.astype(np.int64), qn.astype(np.int64), ci[:, None].astype(np.int64), bone[:, None]], axis=1)
    uk, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    order = np.argsort(first)  # keep the original vertex order (better for compression and the vertex cache)
    remap = np.empty(len(order), np.int64)
    remap[order] = np.arange(len(order))
    sel = first[order]
    qp, qn, ci, bone = qp[sel], qn[sel], ci[sel], bone[sel]
    idx = remap[inv[idx]]
    nv = len(sel)
    if nv > 65535:
        raise ValueError("too many vertices (%d)" % nv)
    # drop degenerate triangles
    tri = idx.reshape(-1, 3)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    # the levels of detail: index lists over these same vertices
    lods = [make_lod(qp, qn, ci, bone, tri, r, pw, kp) for r, pw, kp in LOD_RATIOS]
    nb = len(joints)
    nfr = M.shape[0]
    mats = M[:, :, :3, :].astype(np.float16)  # rows of the 3x4: [r0 r1 r2] each (m00 m01 m02 t)
    buf = BytesIO()
    buf.write(MAGIC)
    buf.write(struct.pack("<HIBBH", nv, tri.size, nb, len(cols), nfr))
    buf.write(struct.pack("<6f", *lo, *hi))
    buf.write(cols.astype(np.uint8).tobytes())
    write_mesh(buf, qp, qn, ci, bone, tri)
    buf.write(encode_anim(mats))
    # the LOD block: count, then per level its index count (u32) and indices into the vertices above (as above)
    buf.write(struct.pack("<B", len(lods)))
    for L in lods:
        buf.write(struct.pack("<I", L.size))
        buf.write(index_planes(L))
    raw = buf.getvalue()
    tris = len(tri)
    info = {
        "verts": int(nv), "tris": int(tris), "lods": [int(len(L)) for L in lods], "bones": int(nb), "frames": int(nfr), "clips": clips,
        "height": round(float(p0[:, 1].max()), 3),
        "radius": round(float(np.abs(p0[:, 0]).max()), 3),
        "depth": [round(float(p0[:, 2].min()), 3), round(float(p0[:, 2].max()), 3)],
    }
    ch = {n: i for n, rgb in PLAYER_CHANNELS.items() for i, c in enumerate(cols.tolist()) if tuple(c) == rgb}
    if ch:
        info["player_channels"] = dict(sorted(ch.items()))
    return zlib.compress(raw, 9), info, (pos, bone0, M)


def snake(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def main():
    check = "--check" in sys.argv
    if not os.path.isdir(SRC):
        sys.exit("no %s" % SRC)
    index = {"fps": FPS, "clips": [c[0] for c in CLIPS], "factions": {}, "by_level": {}, "by_skin": {}, "units": {}}
    art_stage = CS.art_stage()
    total = 0
    skipped = []
    os.makedirs(OUT, exist_ok=True)
    keep = set()
    for fid in sorted(os.listdir(SRC)):
        fdir = os.path.join(SRC, fid)
        info_p = os.path.join(fdir, "_info.json")
        if fid in SKIP or not os.path.isfile(info_p):
            continue
        try:
            I = json.load(open(info_p))
        except Exception as e:
            skipped.append("%s (info: %s)" % (fid, e))
            continue
        units = []
        for U in I.get("units", []):
            uid = U["id"]
            g = os.path.join(fdir, uid + ".glb")
            if not os.path.isfile(g):
                skipped.append("%s/%s (no glb)" % (fid, uid))
                continue
            try:
                blob, info, _ = bake(g)
            except Exception as e:
                skipped.append("%s/%s (%s)" % (fid, uid, e))
                continue
            od = os.path.join(OUT, fid)
            os.makedirs(od, exist_ok=True)
            op = os.path.join(od, uid + ".u3d")
            if not os.path.isfile(op) or open(op, "rb").read() != blob:
                open(op, "wb").write(blob)
            keep.add(op)
            total += len(blob)
            e = {"path": "res://assets/gen/units3d/%s/%s.u3d" % (fid, uid), "name": U.get("name", uid),
                 "type": U.get("type", "humanoid"), "boss": bool(U.get("boss", False)), "role": U.get("role", ""),
                 "bytes": len(blob)}
            e.update(info)
            index["units"]["%s/%s" % (fid, uid)] = e
            units.append(uid)
        if not units:
            continue
        if I.get("player"):
            index["factions"][fid] = {"level": int(I.get("level", 0)), "age": int(I.get("age", 0)),
                                      "name": I.get("name", fid), "units": units, "player": True}
            continue
        # a faction file's "level" is its army's art id (tools/campaign_stages.py): the first timeline's stage number,
        # 101+ for the armies added since; the campaign stage and age come from the timeline
        art = int(I.get("level", 0))
        lv = art_stage.get(art, 0)
        age = CS.age_of(lv) if lv else (CS.by_art()[art]["age_n"] if art in CS.by_art() else int(I.get("age", 0)))
        index["factions"][fid] = {"level": lv, "skin": art, "age": age, "name": I.get("name", fid), "units": units}
        if art > 0:
            index["by_skin"][str(art)] = fid
        if lv > 0:
            index["by_level"][str(lv)] = fid
    # the clips' layout is the same in every file
    first = next(iter(index["units"].values()), None)
    if first:
        index["clip_rows"] = first["clips"]
    for u in index["units"].values():
        del u["clips"]
    # drop files of units that no longer exist (and the old single test model)
    for dp, dn, fn in os.walk(OUT):
        for f in fn:
            p = os.path.join(dp, f)
            if f.endswith(".u3d") and p not in keep:
                os.remove(p)
    for old in ["spear_band.glb", "spear_band.glb.import", "units3d.json"]:
        p = os.path.join(OUT, old)
        if os.path.exists(p):
            os.remove(p)
    for d in os.listdir(OUT):
        p = os.path.join(OUT, d)
        if os.path.isdir(p) and not os.listdir(p):
            shutil.rmtree(p)
    json.dump(index, open(INDEX, "w"), indent=1, sort_keys=True)
    open(INDEX, "a").write("\n")
    n = len(index["units"])
    print("units3d: %d units in %d factions, %.2f MB baked (%.1f KB each)" % (
        n, len(index["factions"]), total / 1e6, total / 1e3 / max(1, n)))
    for s in skipped:
        print("  skipped", s)
    if check:
        verify(index)


def verify(index):
    """Decode a few baked files the way the game does and compare the skinned rest pose with numpy's."""
    for key in list(index["units"])[:: max(1, len(index["units"]) // 6)]:
        fid, uid = key.split("/")
        blob = open(os.path.join(OUT, fid, uid + ".u3d"), "rb").read()
        raw = zlib.decompress(blob)
        nv, ni, nb, nc, nf = struct.unpack("<HIBBH", raw[4:14])
        lo = np.array(struct.unpack("<3f", raw[14:26]))
        hi = np.array(struct.unpack("<3f", raw[26:38]))
        o = 38 + nc * 3
        q = []
        for k in range(3):
            d = np.frombuffer(raw, "<u2", nv, o).view(np.int16).astype(np.int32)
            q.append(np.cumsum(d) & 0xFFFF)
            o += nv * 2
        pos = lo + np.stack(q, 1) / 65535.0 * (hi - lo)
        o += nv * 3 + nv
        bone = np.frombuffer(raw, np.uint8, nv, o)
        o += nv + ni * 2
        mats = decode_anim(raw, o, nf, nb).astype(np.float64)
        _, _, (p_ref, b_ref, M) = bake(os.path.join(SRC, fid, uid + ".glb"))
        r = index["clip_rows"]["Attack"]["start"] + 10
        got = np.einsum("nij,nj->ni", mats[r][bone][:, :, :3], pos) + mats[r][bone][:, :, 3]
        ref = np.einsum("nij,nj->ni", M[r][b_ref][:, :3, :3], p_ref) + M[r][b_ref][:, :3, 3]
        err = max(float(np.abs(got.min(0) - ref.min(0)).max()), float(np.abs(got.max(0) - ref.max(0)).max()))
        print("  %-48s %5d verts (glb %d), attack impact pose bounds error %.4f" % (key, nv, len(ref), err))


if __name__ == "__main__":
    main()
