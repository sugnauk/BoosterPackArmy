"""Build the general's modular low-poly kit (the king's 3D look) for the game.

    cd design/models3d && python3 king/build_king.py [--sheets] [--only CAT ...]

Builds every part of every category (king/library.py) on the shared skeleton in the bind stance, and one bone-
animation set (Idle 48 + Walk 20 + Attack 23 frames, the units' house style) per weapon, with and without a shield.
Writes out/king/king_kit.npz + out/king/king_kit.json, which tools/import_king3d.py packs for the game.
--sheets also renders contact sheets of the part library into out/king/ (Cycles on the CPU: slow; KIT_SAMPLES).
"""
import json, math, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.dirname(HERE)
sys.path.insert(0, MODELS)
sys.path.insert(0, HERE)
import bpy, bmesh  # noqa: E402
from mathutils import Vector, Matrix, Quaternion  # noqa: E402
import kit  # noqa: E402
import build  # noqa: E402

build.load_parts()
import kit_king as kk  # noqa: E402
import library as lib  # noqa: E402

OUT = os.path.join(kit.OUT, "king")
BASE_BONES = ["root", "hips", "spine", "head", "upperarm.R", "forearm.R", "hand.R", "upperarm.L", "forearm.L",
              "hand.L", "thigh.R", "shin.R", "thigh.L", "shin.L"]
CLIPSEQ = [("Idle", 48, 48), ("Walk", 20, 20), ("Attack", 23, 22)]  # name, frames stored, kit frames per clip
# Blender (z up, -y forward) -> glTF / Godot (y up, +z forward)
CONV = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
CONV_I = CONV.inverted()


# ---------------------------------------------------------------------------------------------- setup / capture
def stance_joints():
    J = {n: Vector(v) for n, v in kit.BASE_JOINTS.items()}
    J.update({n: Vector(v) for n, v in kit.POSES["king_stance"].items() if n in kit.BASE_JOINTS})
    return J


def make_u(extra=None):
    P = kit.POSES["king_stance"]
    u = kit.clean_style({**kit.DEFAULT_STYLE, **{n: v for n, v in P.items() if n not in kit.BASE_JOINTS},
                         **kk.BASE_U, **(extra or {})})
    u["_extra_bones"] = []
    return u


def setup(extra=None):
    k = kit.Kit(1.0)
    return k, stance_joints(), make_u(extra)


def run_builder(b, k, J, u):
    if b is None:
        return
    if callable(b):
        b(k, J, u)
    elif b[0] == "helmet":
        uu = {**u, **b[2], "helmet": b[1]}
        kit.HELMETS[b[1]](k, uu)
        kit.build_crest(k, uu)
    elif b[0] == "gear":
        uu = {**u, **b[2]}
        for g in b[1]:
            kit.GEAR[g](k, J, uu)
    else:
        raise ValueError(b)


def capture(b, extra=None):
    k, J, u = setup(extra)
    run_builder(b, k, J, u)
    return k, u


# ---------------------------------------------------------------------------------------------- geometry
COLS = []   # palette names used, in first-use order
BONES = list(BASE_BONES)
REST = {}  # bone -> [head, tail] in the bind stance (glTF axes), for the game's build reshaping


def cidx(name):
    if name not in COLS:
        COLS.append(name)
    return COLS.index(name)


def bidx(name):
    if name not in BONES:
        BONES.append(name)
    return BONES.index(name)


def geometry(V, F, FC, VB, canon=False):
    """Kit geometry -> flat-shaded triangle arrays (glTF axes unless canon): pos, nrm, colour id, bone id, tris.
    Normals point out of every closed piece (bmesh recalc), as the units' exporter makes them."""
    if not F:
        return None
    me = bpy.data.meshes.new("tmp")
    me.from_pydata([tuple(v) for v in V], [], [list(f) for f in F])
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.faces.ensure_lookup_table()
    P, N, C, B, T = [], [], [], [], []
    for f in bm.faces:
        col = cidx(FC[f.index])
        n = f.normal
        loop = [l.vert.index for l in f.loops]
        base = len(P)
        for vi in loop:
            p = V[vi]
            P.append((p.x, p.y, p.z))
            N.append((n.x, n.y, n.z))
            C.append(col)
            B.append(bidx(VB[vi]))
        for i in range(1, len(loop) - 1):
            T.append((base, base + i, base + i + 1))
    bm.free()
    bpy.data.meshes.remove(me)
    P = np.array(P, np.float32)
    N = np.array(N, np.float32)
    if not canon:  # (x, y, z) -> (x, z, -y)
        P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1)
        N = np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1)
    return {"pos": P, "nrm": N, "col": np.array(C, np.uint16), "bone": np.array(B, np.uint8),
            "tri": np.array(T, np.uint32), "src": (list(V), list(F), list(FC), list(VB))}


def kit_geometry(k, v0=0, v1=None, f0=0, f1=None, canon=False):
    v1 = len(k.v) if v1 is None else v1
    f1 = len(k.f) if f1 is None else f1
    V = k.v[v0:v1]
    F = [[i - v0 for i in f] for f in k.f[f0:f1]]
    return geometry(V, F, k.fc[f0:f1], k.vb[v0:v1], canon)


# ---------------------------------------------------------------------------------------------- animation
def anim_mats(k):
    """Every bone's skinning matrix (glTF axes, 3x4) at every stored frame, exactly as the kit bakes the clips."""
    names = [b[0] for b in k.bones]
    head = {b[0]: Vector(b[1]) for b in k.bones}
    parent = {b[0]: b[3] for b in k.bones}
    order, seen = [], set()

    def visit(n):
        if n in seen:
            return
        if parent[n]:
            visit(parent[n])
        seen.add(n)
        order.append(n)
    for n in names:
        visit(n)

    def locals_of(deltas):
        L = {}
        for n in order:
            q, tr, s_ = deltas.get(n, (Quaternion(), Vector(), 1.0))
            h = head[n]
            L[n] = kit.T(tr * k.s) @ kit.T(h) @ q.to_matrix().to_4x4() @ Matrix.Scale(s_, 4) @ kit.T(-h)
        return L

    def worlds(L):
        W = {}
        for n in order:
            W[n] = (W[parent[n]] @ L[n]) if parent[n] else L[n]
        return W

    frames = []
    for clip, nf, n in CLIPSEQ:
        cache = {}
        for f in range(nf):
            t = f / n
            deltas = kit.unit_frame(k, clip, t)
            L = locals_of(deltas)
            if deltas.fly:
                W = worlds(L)
                for fl in deltas.fly:
                    b = fl["bone"]
                    if b not in head:
                        continue
                    if fl["t0"] not in cache:
                        cache[fl["t0"]] = worlds(locals_of(kit.unit_frame(k, clip, fl["t0"])))
                    W0 = cache[fl["t0"]][b]
                    d0 = (W0.to_3x3() @ Vector(fl["dir"])).normalized()
                    u_ = fl["u"]
                    hz = Vector((d0.x, d0.y, 0))
                    if hz.length < 0.2:
                        hz = Vector((0, -1, 0))
                    dd = (d0 * 0.5 + hz.normalized() * 0.5).normalized()
                    off = dd * fl["dist"] * u_ + Vector((0, 0, fl["arc"] * 4 * u_ * (1 - u_) - 0.3 * u_ * u_))
                    vel = dd * fl["dist"] + Vector((0, 0, fl["arc"] * 4 * (1 - 2 * u_) - 0.6 * u_))
                    turn = d0.rotation_difference(vel.normalized()).to_matrix().to_4x4()
                    p0 = W0 @ head[b]
                    Wt = kit.T(off * k.s) @ kit.T(p0) @ turn @ kit.T(-p0) @ W0
                    L[b] = W[parent[b]].inverted() @ Wt
            W = worlds(L)
            row = []
            for nm in names:
                Mg = CONV @ W[nm] @ CONV_I
                row.append([[Mg[i][j] for j in range(4)] for i in range(3)])
            frames.append(row)
    return names, np.array(frames, np.float32)  # [frames, bones, 3, 4]


@kit.gear("king_shield_ref", hands="L")
def _shield_ref(k, J, u):
    """Animation reference only: marks the left hand busy (a shield on the arm)."""


def weapon_set(entry, with_shield):
    """Build the reference figure for a weapon (+ shield): its geometry (captured from the gear calls) and the
    bone animation the kit gives it."""
    wid, name, eras, b, info = entry
    gear, opts = b[1], b[2]
    u = make_u({**opts, "gear": list(gear) + (["king_shield_ref"] if with_shield else [])})
    if info.get("attack"):
        u["attack"] = info["attack"]
    ranges = []
    orig = {g: kit.GEAR[g] for g in gear}

    def wrap(g, fn):
        def w(k, J, uu):
            v0, f0 = len(k.v), len(k.f)
            fn(k, J, uu)
            ranges.append((v0, len(k.v), f0, len(k.f)))
        return w
    for g in gear:
        kit.GEAR[g] = wrap(g, orig[g])
    try:
        u.pop("_extra_bones", None)
        k = kit.humanoid(u)
    finally:
        kit.GEAR.update(orig)
    names, mats = anim_mats(k)
    g3 = lambda p: [round(float(p[0]), 5), round(float(p[2]), 5), round(-float(p[1]), 5)]
    REST.update({b[0]: [g3(b[1]), g3(b[2])] for b in k.bones if b[0] not in REST})
    geo = None
    if ranges and not with_shield:
        V, F, FC, VB = [], [], [], []
        for v0, v1, f0, f1 in ranges:
            o = len(V)
            V += k.v[v0:v1]
            VB += k.vb[v0:v1]
            F += [[i - v0 + o for i in f] for f in k.f[f0:f1]]
            FC += k.fc[f0:f1]
        geo = geometry(V, F, FC, VB)
    return names, mats, geo


# ---------------------------------------------------------------------------------------------- the library
def anchor_mat(F, U, V, N, s, bone):
    A = kit.basis_mat(Vector(U) * s, Vector(V) * s, Vector(N) * s, Vector(F))
    Ag = CONV @ A
    return {"m": [[Ag[i][j] for j in range(4)] for i in range(3)], "bone": bone, "blender": [list(r) for r in A]}


def anchors():
    out = {}
    for s, _, _ in lib.SHIELD_IDS:
        F, U, V, N, sc = kk.shield_anchor(s)
        out["shield_" + s] = [anchor_mat(F, U, V, N, sc, "forearm.L")]
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    out["surcoat"] = [anchor_mat((0, -0.0875, 0.585), X, Z, -Y, 0.72, "spine"),
                      anchor_mat((0, 0.0875, 0.585), -X, Z, Y, 0.72, "spine")]
    J = stance_joints()
    w = J["wrist_R"]
    c = Vector((w.x, w.y + 0.14, 1.215))
    out["flag"] = [anchor_mat(c + X * 0.0065, Y, Z, X, 0.8, "hand.R"), anchor_mat(c - X * 0.0065, -Y, Z, -X, 0.8, "hand.R")]
    return out


def build_all(only=None):
    parts = {}     # part id -> geometry
    index = {"categories": [], "builds": [], "anchors": anchors(), "divisions": lib.DIVISIONS,
             "charges": list(kk.CHARGES.keys()), "legacy": lib.LEGACY, "sets": {}, "weapon_sets": {}}
    fails = []
    t0 = time.time()
    # the body: head and the bare figure parts every look has
    k, u = capture(kk.head_base)
    parts["base/head"] = kit_geometry(k)
    for bid, bname, spec in lib.BUILDS:
        index["builds"].append({"id": bid, "name": bname, **spec})
    for cat, title, opts in lib.CATEGORIES:
        if only and cat not in only:
            continue
        C = {"id": cat, "name": title, "options": []}
        for entry in opts:
            oid, name, eras, b, info = entry
            o = {"id": oid, "name": name, "eras": eras}
            o.update({kk_: v for kk_, v in info.items()})
            try:
                if cat == "weapon":
                    o["parts"] = []
                    for sh in ([False, True] if not info.get("two") else [False]):
                        names, mats, geo = weapon_set(entry, sh)
                        sid = "%s%s" % (oid, "+shield" if sh else "")
                        index["sets"][sid] = {"bones": names}
                        parts["anim/" + sid] = {"mats": mats}
                        index["weapon_sets"][sid] = sid
                        if geo is not None:
                            parts["weapon/" + oid] = geo
                            o["parts"] = ["weapon/" + oid]
                elif cat == "hair" and b is not None:
                    o["parts"] = []
                    for hp in ("cap", "tail"):
                        k, u = capture(b, {"_hair_part": hp})
                        g = kit_geometry(k)
                        if g is not None:
                            parts["hair/%s/%s" % (oid, hp)] = g
                            o["parts"].append("hair/%s/%s" % (oid, hp))
                    o["cap"] = "hair/%s/cap" % oid in parts
                elif b is not None:
                    k, u = capture(b)
                    g = kit_geometry(k)
                    if g is None:
                        raise ValueError("no geometry")
                    if u.get("_extra_bones"):
                        raise ValueError("extra bones %s" % u["_extra_bones"])
                    pid = "%s/%s" % (cat, oid)
                    parts[pid] = g
                    o["parts"] = [pid]
                else:
                    o["parts"] = []
            except Exception as e:  # report, keep going
                import traceback
                traceback.print_exc()
                fails.append("%s/%s: %s" % (cat, oid, e))
                continue
            C["options"].append(o)
        index["categories"].append(C)
        print("  %-10s %3d options  (%.0fs)" % (cat, len(C["options"]), time.time() - t0))
    # heraldry: divisions per shield shape, charges (canonical emblem space)
    if not only or "shield" in only:
        for s, _, _ in lib.SHIELD_IDS:
            for d in lib.DIVISIONS:
                k, u = capture(kk.division(s, d))
                g = kit_geometry(k, canon=True)
                if g is not None:
                    parts["div/%s/%s" % (s, d)] = g
        for ch in kk.CHARGES:
            try:
                k, u = capture(kk.charge(ch))
                parts["charge/" + ch] = kit_geometry(k, canon=True)
            except Exception as e:
                fails.append("charge/%s: %s" % (ch, e))
    index["bones"] = BONES
    index["rest"] = REST
    index["colors"] = COLS
    index["channels"] = [c for c in COLS if c in kk.CHANNELS]
    index["palette"] = {c: kit.PALETTE[c] for c in COLS}
    return parts, index, fails


def save(parts, index):
    os.makedirs(OUT, exist_ok=True)
    arrays = {}
    meta = {}
    for pid, g in parts.items():
        if "mats" in g:
            arrays[pid + "|mats"] = g["mats"]
            continue
        for key in ("pos", "nrm", "col", "bone", "tri"):
            arrays[pid + "|" + key] = g[key]
        meta[pid] = {"verts": int(len(g["pos"])), "tris": int(len(g["tri"])), "canon": pid.startswith(("div/", "charge/"))}
    index["parts"] = meta
    np.savez_compressed(os.path.join(OUT, "king_kit.npz"), **arrays)
    with open(os.path.join(OUT, "king_kit.json"), "w") as fh:
        json.dump(index, fh, indent=1)
    print("wrote %s (%d parts, %d anim sets)" % (OUT, len(meta), len(index["sets"])))


# ---------------------------------------------------------------------------------------------- preview renders
def blender_mesh(name, geos, mats, xf=None):
    """One Blender mesh object from geometry dicts (their kit-space source), optionally moved by xf."""
    V, F, FC = [], [], []
    for g, A in geos:
        if g is None:
            continue
        v, f, fc, vb = g["src"]
        o = len(V)
        for p in v:
            p = Vector(p)
            if A is not None:
                p = A @ p
            V.append(p)
        F += [[i + o for i in fa] for fa in f]
        FC += fc
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    uv = me.uv_layers.new(name="UVMap")
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = False
        col = FC[p.index]
        p.material_index = 1 if col.startswith("glow_") else 0
        c = kit.pal_uv(col)
        for li in p.loop_indices:
            uv.data[li].uv = c
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if xf is not None:
        ob.matrix_world = xf
    return ob


def label(text, loc, size=0.07):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body = text
    cu.size = size
    cu.align_x = "CENTER"
    ob = bpy.data.objects.new("t", cu)
    ob.location = loc
    ob.rotation_euler = (math.radians(90), 0, 0)
    ob.visible_shadow = False
    m = bpy.data.materials.new("lbl")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.02, 0.03, 1)
    cu.materials.append(m)
    bpy.context.scene.collection.objects.link(ob)


def render_sheet(path, cells, cols, cell_w, cell_h, focus_z, zoom, title, res_w=1800):
    """cells: [(label, [(geo, anchor matrix or None)])]. Laid out on a grid facing the camera (3/4 view)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    keep, kit.OUT = kit.OUT, OUT  # the preview palette goes beside the kit, not over the units' palette.png
    try:
        mats = kit.palette_materials(kit.make_palette_image())
    finally:
        kit.OUT = keep
    rows = math.ceil(len(cells) / cols)
    for i, (txt, geos) in enumerate(cells):
        cx, cz = (i % cols) * cell_w, -(i // cols) * cell_h
        xf = Matrix.Translation((cx, 0, cz)) @ Matrix.Rotation(math.radians(-28), 4, "Z")
        blender_mesh("c%d" % i, geos, mats, xf)
        label(txt, (cx, -0.4, cz + focus_z - cell_h * 0.47), size=min(cell_h * 0.075, cell_w * 1.7 / max(len(txt), 8)))
    sc = bpy.context.scene
    W, Hh = cols * cell_w, rows * cell_h
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(W, Hh)
    cx = (W - cell_w) / 2
    cz = -(Hh - cell_h) / 2 + focus_z
    cam.location = (cx, -12, cz + 0.5)
    cam.rotation_euler = (Vector((cx, 0, cz)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.78, 0.76, 0.72, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    sc.render.resolution_x = res_w
    sc.render.resolution_y = int(res_w * Hh / W)
    kit.set_render_engine(sc)
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    build.to_jpg(path)
    print("rendered", path[:-4] + ".jpg")


def sheets(parts, index):
    P = lambda pid: parts.get(pid)
    cats = {c["id"]: c for c in index["categories"]}
    figure = ["base/head", "armour/tunic", "face/plain", "hair/short/cap"]

    def fig(extra, drop=()):
        ids = [p for p in figure if p not in drop] + extra
        return [(P(p), None) for p in ids if P(p) is not None]

    def opts(cat):
        return cats[cat]["options"]

    head_only = lambda extra, drop=(): [(P(p), None) for p in (["base/head", "face/plain", "hair/short/cap"]
                                                                if True else []) if p not in drop and P(p)] + \
        [(P(p), None) for p in extra if P(p)]
    # heads: hair, beards + moustaches, faces, headgear (close-ups)
    hz, hzoom = 0.85, 0.55
    cells = [(o["name"], [(P("base/head"), None), (P("face/plain"), None)] + [(P(p), None) for p in o["parts"]])
             for o in opts("hair")]
    render_sheet(os.path.join(OUT, "_sheet_hair.png"), cells, 8, 0.42, 0.5, hz, hzoom, "Hair")
    cells = [(o["name"], head_only(o["parts"])) for o in opts("beard")] + \
            [("Moust. " + o["name"], head_only(o["parts"])) for o in opts("moustache")[1:]]
    render_sheet(os.path.join(OUT, "_sheet_beards.png"), cells, 9, 0.42, 0.5, hz, hzoom, "Beards")
    cells = [(o["name"], [(P("base/head"), None), (P("hair/short/cap"), None)] + [(P(p), None) for p in o["parts"]])
             for o in opts("face")]
    render_sheet(os.path.join(OUT, "_sheet_faces.png"), cells, 7, 0.42, 0.5, hz, hzoom, "Faces")
    cells = []
    for o in opts("head"):
        hp = ["hair/short/cap"] if o.get("hair", "show") == "show" else []
        cells.append((o["name"], [(P(p), None) for p in ["base/head", "face/plain"] + hp + o["parts"]]))
    render_sheet(os.path.join(OUT, "_sheet_headgear.png"), cells, 9, 0.48, 0.62, 0.9, 0.62, "Headgear")
    # full figures: outfits, capes, weapons + shields, items
    cells = [(o["name"], [(P(p), None) for p in ["base/head", "face/plain", "hair/short/cap"] + o["parts"]])
             for o in opts("armour")]
    render_sheet(os.path.join(OUT, "_sheet_outfits.png"), cells, 8, 0.6, 1.35, 0.55, 1.2, "Outfits")
    cells = []
    for o in opts("weapon"):
        cells.append((o["name"], fig(o["parts"])))
    render_sheet(os.path.join(OUT, "_sheet_weapons.png"), cells, 9, 0.75, 1.75, 0.6, 1.4, "Weapons")
    A = index["anchors"]
    cells = []
    divs = ["pale", "quarterly", "fess", "chevron", "saltire", "bend", "pale", "quarterly"]
    chs = list(kk.CHARGES.keys())
    for i, o in enumerate(opts("shield")):
        geos = fig(o["parts"])
        an = A.get("shield_" + o["id"])
        if an:
            Ab = Matrix(an[0]["blender"])
            geos += [(P("div/%s/%s" % (o["id"], divs[i % len(divs)])), Ab), (P("charge/" + chs[i % len(chs)]), Ab)]
        cells.append((o["name"], geos))
    for j, o in enumerate(opts("cape")):
        cells.append((o["name"], fig(o["parts"])))
    render_sheet(os.path.join(OUT, "_sheet_shields_capes.png"), cells, 9, 0.62, 1.35, 0.55, 1.2, "Shields and capes")
    cells = []
    for cat in ("shoulders", "neck", "belt", "hands", "feet", "back", "pet", "trinket"):
        for o in opts(cat)[1:]:
            cells.append((o["name"], fig(o["parts"])))
    render_sheet(os.path.join(OUT, "_sheet_items.png"), cells, 11, 0.62, 1.4, 0.55, 1.2, "Items")


def main():
    argv = sys.argv[1:]
    only = None
    if "--only" in argv:
        only = [a for a in argv[argv.index("--only") + 1:] if not a.startswith("--")]
    parts, index, fails = build_all(only)
    for f in fails:
        print("  FAILED", f)
    if not only:
        save(parts, index)
    if "--sheets" in argv:
        sheets(parts, index)


if __name__ == "__main__":
    main()
