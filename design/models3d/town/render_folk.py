"""
Render the Town's "folk": small iso pixel walkers of the conquered armies' troops.

    cd design/models3d && python3 town/render_folk.py [--stages 1-20|all] [--jobs 4] [--units fid/uid,...]
                                                      [--manifest-only]

For each campaign stage (one faction per stage, design/models3d/factions/lNN_*.py) up to three units are picked:
the signature line unit, a ranged or support unit, and the commander (the stage boss, rendered smaller than in
battle) or another distinctive unit. Vehicles, drones and huge beasts are skipped.

Each unit is built with its faction's kit builder, posed from the kit's own clips (kit.unit_frame, rigid skinning,
no armature) and rendered with the Town's renderer (town/render_town.py: orthographic 2:1, same sun, banded light,
1px coloured outline), so the walkers match the buildings.

Output, per unit: assets/gen/town/folk/<unit_key>.png, a sheet of equal cells, row 0 facing SE (toward grid +x),
row 1 facing NE (toward grid -y); columns idle, walk1..walk4. The game mirrors them for SW / NW.
assets/gen/town/folk.json: frame size, the feet anchor in a cell, rows, cols, units and the units per stage.
"""
import glob
import importlib.util
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from town.render_town import PPU, ROOT, OUT  # noqa: E402

FOLK = os.path.join(OUT, "folk")
MANIFEST = os.path.join(OUT, "folk.json")
UNITS3D = os.path.join(ROOT, "data", "deck", "units3d.json")
PARTS_META = os.path.join(HERE, "out", "_town", "folk")

SCALE = 1.2          # walkers at 1.2x the battle model: a soldier is ~26 px tall (villagers are 16 px drawn at 2x)
BOSS_SCALE = 1.15    # commanders a head taller than their men (battle bosses are 1.45x); bodies match at 1.0
CELL = (56, 76)      # frame cell (px): room for pikes held upright and lances held level
ANCHOR = (24, 66)    # the feet (ground point under the unit origin) in a cell; SE-facing weapons reach right
SPACING = 112        # px between poses in one render (keeps cast shadows off the neighbours)
MAX_H = 66           # a unit taller than this (px above the feet) is skipped as too big for the town
ROWS = ["se", "ne"]
COLS = ["idle", "walk1", "walk2", "walk3", "walk4"]
POSES = [("Idle", 0.0), ("Walk", 0.0), ("Walk", 0.25), ("Walk", 0.5), ("Walk", 0.75)]
FACING = {"se": 90.0, "ne": 180.0}   # rotation about Z from the kit's rest facing (-Y) to grid +x / grid -y

LINE = {"Melee infantry", "Shield infantry", "Spear infantry", "Elite infantry", "Shock infantry",
        "Firearms infantry", "Naval infantry", "Mechanised infantry", "Anti-armour infantry"}
RANGED = {"Ranged infantry", "Skirmisher", "Ranged support", "Scout", "Trap specialist", "Machine-gun team",
          "Anti-tank team", "Air defence"}
SUPPORT = ["Command support", "Healing support", "Engineer", "Signal support", "Logistics support"]
# Real 20th-century leaders tied to mass atrocities or repression don't stroll through the player's town: their
# stage gets a regular distinctive unit of the army instead (an officer, standard-bearer or specialist).
NOT_WALKERS = {"adolf_hitler", "joseph_stalin", "mao_zedong", "kim_il_sung", "fidel_castro", "ho_chi_minh",
               "saddam_hussein"}


def unit_key(fid, uid):
    return f"{fid}__{uid}".replace("-", "_")


# ====================================================================== selection
def load_factions():
    """The faction modules by stage (as build.py loads them: parts first, palette extras merged)."""
    import kit
    for path in sorted(glob.glob(os.path.join(HERE, "parts", "*.py"))):
        if os.path.basename(path).startswith("_"):
            continue
        m = importlib.import_module("parts." + os.path.basename(path)[:-3])
        kit.PALETTE.update(getattr(m, "PALETTE_EXTRA", {}))
        kit.SHADE.update(getattr(m, "SHADE_EXTRA", {}))
    out = {}
    for path in sorted(glob.glob(os.path.join(HERE, "factions", "l*.py"))):
        spec = importlib.util.spec_from_file_location("faction_" + os.path.basename(path)[:-3], path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        if not hasattr(m, "FACTION"):
            continue
        kit.PALETTE.update(getattr(m, "PALETTE_EXTRA", {}))
        kit.SHADE.update(getattr(m, "SHADE_EXTRA", {}))
        if 1 <= m.FACTION.get("level", 0) <= 100:
            out[m.FACTION["level"]] = m
    return out


def pick(F, meta):
    """Up to three (uid, slot) picks for one faction. meta: units3d.json units (type / role / boss / height)."""
    rows = []
    for uid, spec in F["units"].items():
        if uid in NOT_WALKERS:
            continue
        d = meta.get(F["id"] + "/" + uid, {})
        rows.append((uid, spec.get("type", d.get("type", "humanoid")), d.get("role", spec.get("role", "")),
                     bool(spec.get("boss") or d.get("boss"))))
    men = [r for r in rows if r[1] == "humanoid" and not r[3]]
    used = []

    def take(cands):
        for r in cands:
            if r[0] not in used:
                used.append(r[0])
                return r[0]
        return None
    out = []
    generic = [r for r in men if r[0].endswith("brawlers") or r[0].startswith("levy_") or r[0] == "tribesman"]
    a = (take([r for r in men if r[2] in LINE and r not in generic]) or take([r for r in men if r[2] in LINE])
         or take(men)) or take([r for r in rows if r[1] == "b85_mech" and not r[3]])
    if a:
        out.append((a, "line"))
    b = (take([r for r in men if r[2] in RANGED and r not in generic]) or take([r for r in men if r[2] in RANGED])
         or take(sorted([r for r in men if r[2] in SUPPORT], key=lambda r: SUPPORT.index(r[2]))) or take(men))
    if b:
        out.append((b, "ranged" if dict((r[0], r[2]) for r in rows)[b] in RANGED else "support"))
    c = take([r for r in rows if r[3] and r[1] in ("humanoid", "b85_mech")])
    if c:
        out.append((c, "commander"))
    else:
        c = (take([r for r in men if r[2] == "Command support"])
             or take([r for r in rows if r[1] == "cavalry" and not r[3]])
             or take([r for r in men if r[2] == "Elite infantry"])
             or take([r for r in rows if r[1] == "b85_mech" and not r[3]])
             or take(sorted([r for r in men if r[2] in SUPPORT], key=lambda r: SUPPORT.index(r[2])))
             or take(men))
        if c:
            out.append((c, "distinctive"))
    return out


def plan(stages):
    meta = json.load(open(UNITS3D))["units"]
    facs = load_factions()
    out = []
    for st in stages:
        m = facs.get(st)
        if m is None:
            print("  no faction for stage", st)
            continue
        F = m.FACTION
        for uid, slot in pick(F, meta):
            spec = F["units"][uid]
            name = spec.get("name") or meta.get(F["id"] + "/" + uid, {}).get("name") or uid.replace("_", " ").title()
            out.append({"key": unit_key(F["id"], uid), "fid": F["id"], "uid": uid, "stage": st, "army": F["name"],
                        "name": name, "slot": slot})
    return out


# ====================================================================== posing
def build_unit(F, uid):
    """The unit's kit mesh. Bosses lose the glowing base ring, and are rebuilt at a scale that makes them a head
    taller than their men (in battle they are 1.45x)."""
    import kit
    spec = F["units"][uid]
    u = {**F.get("style", {}), **spec}
    builder = u.get("build") or kit.BUILDERS[u.get("type", "humanoid")]
    if not u.get("boss"):
        return builder(dict(u))
    ring, kit.boss_ring = kit.boss_ring, (lambda k, u: None)
    try:
        return builder({**u, "scale": BOSS_SCALE})
    finally:
        kit.boss_ring = ring


def posed(k, clip, t, rot_deg, offset):
    """A kit-like mesh of k posed at (clip, t), turned rot_deg about Z, scaled by SCALE and moved by offset."""
    import kit
    from mathutils import Matrix, Quaternion, Vector
    d = kit.unit_frame(k, clip, t)
    heads = {b[0]: Vector(b[1]) for b in k.bones}
    parent = {b[0]: b[3] for b in k.bones}
    W, S = {}, {}

    def world(n):
        if n in W:
            return W[n]
        q, tr, s_ = d.get(n, (Quaternion(), Vector(), 1.0))
        h = heads[n]
        L = (Matrix.Translation(Vector(tr) * k.s) @ Matrix.Translation(h) @ q.to_matrix().to_4x4()
             @ Matrix.Scale(s_, 4) @ Matrix.Translation(-h))
        p = parent.get(n)
        if p in heads:
            W[n] = world(p) @ L
            S[n] = S[p] * s_
        else:
            W[n], S[n] = L, s_
        return W[n]
    for b in heads:
        world(b)
    G = Matrix.Translation(offset) @ Matrix.Scale(SCALE, 4) @ Matrix.Rotation(math.radians(rot_deg), 4, "Z")
    out = type("K", (), {})()
    out.v = [G @ (world(b) @ v) if b in heads else G @ v for v, b in zip(k.v, k.vb)]
    hidden = {b for b in heads if S[b] < 0.05 or b.endswith("proj")}   # no loose projectiles
    out.f, out.fc = [], []
    for f, c in zip(k.f, k.fc):
        if k.vb[f[0]] in hidden:
            continue
        out.f.append(f)
        out.fc.append(c)
    return out


def merge(meshes):
    out = type("K", (), {})()
    out.v, out.f, out.fc = [], [], []
    for m in meshes:
        o = len(out.v)
        out.v += m.v
        out.f += [[i + o for i in f] for f in m.f]
        out.fc += m.fc
    return out


# ====================================================================== rendering
class FolkRenderer:
    def __init__(self):
        from town.render_town import Renderer
        self.r = Renderer()

    def strip(self, k):
        """All rows x cols poses of one unit in a single scene (two renders), cut into a sheet of CELL cells."""
        import numpy as np
        from town.render_town import SS, pixelate
        r = self.r
        bpy, sc = r.bpy, r.sc
        n = len(ROWS) * len(COLS)
        meshes = []
        for i, (row, (clip, t)) in enumerate([(rw, p) for rw in ROWS for p in POSES]):
            meshes.append(posed(k, clip, t, FACING[row], r.right * (i * SPACING / PPU)))
        m = merge(meshes)
        W, H = n * SPACING, CELL[1] + 8
        ax, ay = SPACING // 2, ANCHOR[1] + 4     # the first pose's feet in the render
        r.cam.location = r.right * ((W / 2 - ax) / PPU) + r.up * ((ay - H / 2) / PPU) + r.back * 150
        r.cam.data.ortho_scale = W / PPU
        sc.render.resolution_x, sc.render.resolution_y = W * SS, H * SS
        sc.render.resolution_percentage = 100
        ob = r.mesh(m)
        res = []
        from PIL import Image
        for name, override in (("a", None), ("b", r.m_white)):
            sc.view_layers[0].material_override = override
            path = os.path.join(r.tmp, name + ".png")
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            res.append(np.array(Image.open(path).convert("RGBA")))
        sc.view_layers[0].material_override = None
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        img = pixelate(res[0], res[1], r.names, W, H)
        cw, ch = CELL
        sheet = np.zeros((ch * len(ROWS), cw * len(COLS), 4), np.uint8)
        top = 0
        bbox = [0, 0, 0]
        clipped = False
        for i in range(n):
            rr, cc = divmod(i, len(COLS))
            x0 = i * SPACING + ax - ANCHOR[0]
            y0 = ay - ANCHOR[1]
            full = img[:, i * SPACING:(i + 1) * SPACING]
            cell = img[y0:y0 + ch, x0:x0 + cw]
            if (full[..., 3] > 0).sum() != (cell[..., 3] > 0).sum():
                clipped = True
            ys = np.nonzero(full[..., 3].max(1))[0]
            xs = np.nonzero(full[..., 3].max(0))[0]
            if len(ys):
                top = max(top, ay - ys[0])
                bbox[0] = min(bbox[0], xs[0] - ax)
                bbox[1] = max(bbox[1], xs[-1] - ax)
                bbox[2] = max(bbox[2], ys[-1] - ay)
            sheet[rr * ch:(rr + 1) * ch, cc * cw:(cc + 1) * cw] = cell
        return sheet, top, clipped, bbox


def render_units(items):
    from PIL import Image
    facs = load_factions()
    fr = FolkRenderer()
    os.makedirs(FOLK, exist_ok=True)
    os.makedirs(PARTS_META, exist_ok=True)
    for it in items:
        F = facs[it["stage"]].FACTION
        k = build_unit(F, it["uid"])
        sheet, top, clipped, bbox = fr.strip(k)
        rec = dict(it, height=int(top), clipped=bool(clipped), bbox=[int(b) for b in bbox])
        if top > MAX_H:
            rec["skipped"] = "too tall"
        else:
            Image.fromarray(sheet).save(os.path.join(FOLK, it["key"] + ".png"), optimize=True)
        with open(os.path.join(PARTS_META, it["key"] + ".json"), "w") as fh:
            json.dump(rec, fh)
        print(f"  {it['stage']:3d} {it['key']:<48} {it['slot']:<11} h={top} x={bbox[0]}..{bbox[1]} below={bbox[2]}{' CLIPPED' if clipped else ''}"
              f"{' SKIP' if top > MAX_H else ''}", flush=True)


def write_manifest(stages_all=range(1, 101)):
    units, stages = {}, {}
    recs = []
    for path in glob.glob(os.path.join(PARTS_META, "*.json")):
        recs.append(json.load(open(path)))
    order = {"line": 0, "ranged": 1, "support": 1, "commander": 2, "distinctive": 2}
    recs.sort(key=lambda r: (r["stage"], order.get(r["slot"], 3)))
    for r in recs:
        if r.get("skipped") or not os.path.exists(os.path.join(FOLK, r["key"] + ".png")):
            continue
        units[r["key"]] = {"file": f"folk/{r['key']}.png", "stage": r["stage"], "army": r["army"], "name": r["name"],
                           "role": r["slot"]}
        stages.setdefault(str(r["stage"]), []).append(r["key"])
    data = {"frame": list(CELL), "anchor": list(ANCHOR), "rows": ROWS, "cols": COLS, "units": units,
            "stages": {k: stages[k] for k in sorted(stages, key=int)}}
    with open(MANIFEST, "w") as fh:
        json.dump(data, fh, indent=1)
    print(f"folk.json: {len(units)} units over {len(stages)} stages")


# ====================================================================== driver
def parse_stages(spec):
    if spec in (None, "all"):
        return list(range(1, 101))
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += range(int(a), int(b) + 1)
        else:
            out.append(int(part))
    return out


def main():
    args = sys.argv[1:]

    def opt(name, default=None):
        for i, a in enumerate(args):
            if a == name and i + 1 < len(args):
                return args[i + 1]
            if a.startswith(name + "="):
                return a.split("=", 1)[1]
        return default
    if "--worker" in args:
        render_units(json.load(open(opt("--worker"))))
        return
    if "--manifest-only" not in args:
        items = plan(parse_stages(opt("--stages", "all")))
        if opt("--units"):
            want = set(opt("--units").split(","))
            items = [it for it in items if f"{it['fid']}/{it['uid']}" in want or it["key"] in want]
        if opt("--stages", "all") == "all" and not opt("--units"):   # a full rebuild drops stale sheets
            for p in glob.glob(os.path.join(FOLK, "*.png")) + glob.glob(os.path.join(PARTS_META, "*.json")):
                os.remove(p)
            keep = {it["key"] for it in items}
            for p in glob.glob(os.path.join(FOLK, "*.png.import")):   # Godot's import files of dropped units
                if os.path.basename(p)[:-len(".png.import")] not in keep:
                    os.remove(p)
        jobs = int(opt("--jobs", "1"))
        if jobs > 1 and len(items) > 1:
            import tempfile
            procs, tmp = [], tempfile.mkdtemp(prefix="folk_")
            for j in range(jobs):
                ch = items[j::jobs]
                if ch:
                    path = os.path.join(tmp, f"w{j}.json")
                    json.dump(ch, open(path, "w"))
                    procs.append(subprocess.Popen([sys.executable, os.path.abspath(__file__), "--worker", path]))
            for p in procs:
                p.wait()
        else:
            render_units(items)
    write_manifest()


if __name__ == "__main__":
    main()
