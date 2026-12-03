"""
Render the Town's buildings as isometric pixel-art sprites.

    cd design/models3d && python3 town/render_town.py [--eras 0-2|campfire,troy|all] [--types homes,food]
                                                      [--levels 1,2] [--jobs 4] [--no-tiles] [--nature] [--manifest-only]

Pipeline (per sprite):
1. The era module's builder makes a kit.Kit mesh (town/eras/eNN_<id>.py, helpers in town/lib.py).
2. Two Cycles renders, orthographic 2:1 dimetric (camera from +X/-Y, 30 deg elevation), 1 sample, no pixel filter,
   at SS x the final resolution, so every pixel is exact:
   A) an id pass: each face emits a code for (palette colour, light band from its normal);
   B) a light pass: white diffuse under a hard sun from the top left, to find cast shadows.
3. Pixelate: decode to banded palette colours (shadowed lit faces drop to the shade band), majority downsample of each
   SS x SS block (a block is opaque when enough of it is covered: no soft edges), then a 1px dark outline coloured
   after the pixel it wraps.

The tile is 64 x 32 px; one tile is 2 Blender units, so 22.63 px per unit horizontally on the ground diagonal.
Output: assets/gen/town/<era>/<type>_<lvl>.png, meta in out/_town/<era>.json; --manifest-only merges those and the
tiles (town/tiles.py) into assets/gen/town/town_art.json.
"""
import atexit
import glob
import importlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "assets", "gen", "town")
META = os.path.join(HERE, "out", "_town")

TILE_W, TILE_H = 64, 32
PPU = TILE_W / (2 * math.sqrt(2))   # px per Blender unit (one tile = 2 units)
SS = 4                              # supersampling
LIGHT = (-0.32, -0.62, 1.0)         # toward the light: up, from the front (-Y, screen left) and a bit from -X
BAND_T = (0.72, 0.3, -0.35)         # n.L thresholds for bands 3, 2, 1 (else 0)
OPAQUE = 6                          # of SS*SS subpixels for a final pixel to be opaque


def srgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def band_colour(rgb, band):
    """The four light bands: hue-shifted (warm lights, cool shades) rather than plain multiplies."""
    if band == 3:
        return mix(rgb, (255, 244, 214), 0.16)
    if band == 2:
        return rgb
    if band == 1:
        return mix(tuple(int(c * 0.74) for c in rgb), (34, 38, 92), 0.12)
    return mix(tuple(int(c * 0.52) for c in rgb), (26, 22, 64), 0.2)


def outline_colour(rgb):
    return mix(tuple(int(c * 0.32) for c in rgb), (24, 16, 34), 0.35)


# ====================================================================== Blender side
def load_eras():
    import kit
    from town import lib
    kit.PALETTE.update(lib.PALETTE_EXTRA)
    for path in sorted(glob.glob(os.path.join(HERE, "town", "eras", "e*.py"))):
        importlib.import_module("town.eras." + os.path.basename(path)[:-3])
    return lib


class Renderer:
    def __init__(self):
        import bpy
        from mathutils import Euler, Vector
        import kit
        self.bpy, self.kit, self.Vector = bpy, kit, Vector
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        self.sc = sc
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = 1
        sc.cycles.use_adaptive_sampling = False
        sc.cycles.use_denoising = False
        sc.cycles.filter_width = 0.01
        sc.cycles.max_bounces = 0
        sc.cycles.seed = 1
        sc.render.film_transparent = True
        sc.render.dither_intensity = 0.0
        sc.view_settings.view_transform = "Raw"
        sc.view_settings.look = "None"
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGBA"
        sc.render.image_settings.color_depth = "8"
        sc.render.use_persistent_data = False
        sc.world = bpy.data.worlds.new("w")
        sc.world.use_nodes = True
        sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.0
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        cam.data.type = "ORTHO"
        cam.data.sensor_fit = "HORIZONTAL"
        cam.data.clip_start = 0.1
        cam.data.clip_end = 400
        cam.rotation_euler = Euler((math.radians(60), 0, math.radians(45)))
        sc.camera = cam
        self.cam = cam
        R = cam.rotation_euler.to_matrix()
        self.right, self.up, self.back = R.col[0].copy(), R.col[1].copy(), R.col[2].copy()
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sc.collection.objects.link(sun)
        sun.data.energy = math.pi
        sun.data.angle = 0.0
        L = Vector(LIGHT).normalized()
        self.L = L
        sun.rotation_euler = L.to_track_quat("Z", "Y").to_euler()
        self.sun = sun
        # materials: the id pass emits the face code; the light pass is plain white diffuse
        m = bpy.data.materials.new("code")
        m.use_nodes = True
        nt = m.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "code"
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.0
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(at.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        self.m_code = m
        w = bpy.data.materials.new("white")
        w.use_nodes = True
        bs = w.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (1, 1, 1, 1)
        bs.inputs["Roughness"].default_value = 1.0
        bs.inputs["Specular IOR Level"].default_value = 0.0
        self.m_white = w
        self.names = kit.pal_names()
        self.tmp = tempfile.mkdtemp(prefix="town_")
        atexit.register(shutil.rmtree, self.tmp, True)

    def mesh(self, k):
        import bmesh
        bpy = self.bpy
        me = bpy.data.meshes.new("b")
        me.from_pydata([tuple(v) for v in k.v], [], k.f)
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.normal_update()
        flip = [f for f in bm.faces if f.normal.z < -0.5 and all(v.co.z < 0.1 for v in f.verts)]
        if flip:
            bmesh.ops.reverse_faces(bm, faces=flip)
        bm.to_mesh(me)
        bm.free()
        attr = me.color_attributes.new("code", "FLOAT_COLOR", "CORNER")
        L = self.L
        data = [0.0] * (len(me.loops) * 4)
        for p in me.polygons:
            col = k.fc[p.index]
            idx = self.names.index(col)
            d = p.normal.dot(L)
            band = 3 if d >= BAND_T[0] else 2 if d >= BAND_T[1] else 1 if d >= BAND_T[2] else 0
            rgb = ((idx % 256) / 255.0, (band * 64 + idx // 256) / 255.0, 1.0, 1.0)
            for li in p.loop_indices:
                data[li * 4:li * 4 + 4] = rgb
        attr.data.foreach_set("color", data)
        me.materials.append(self.m_code)
        ob = bpy.data.objects.new("b", me)
        self.sc.collection.objects.link(ob)
        return ob

    def frame(self, k, n):
        """Canvas size and anchor (the footprint centre on the ground) in final pixels."""
        xs, ys = [], []
        for v in k.v:
            xs.append(v.dot(self.right) * PPU)
            ys.append(v.dot(self.up) * PPU)
        half = max(TILE_W * n // 2, math.ceil(max(max(xs), -min(xs)))) + 2
        W = half * 2
        top = math.ceil(max(max(ys), TILE_H * n / 2)) + 2
        bot = math.ceil(max(-min(ys), TILE_H * n / 2)) + 2
        return W, top + bot, (half, top)

    def render(self, k, n):
        import numpy as np
        from PIL import Image
        bpy, sc = self.bpy, self.sc
        W, H, (ax, ay) = self.frame(k, n)
        sx_c = (W / 2 - ax) / PPU
        sy_c = (ay - H / 2) / PPU
        self.cam.location = self.right * sx_c + self.up * sy_c + self.back * 150
        self.cam.data.ortho_scale = W / PPU
        sc.render.resolution_x, sc.render.resolution_y = W * SS, H * SS
        sc.render.resolution_percentage = 100
        ob = self.mesh(k)
        res = []
        for name, override in (("a", None), ("b", self.m_white)):
            sc.view_layers[0].material_override = override
            path = os.path.join(self.tmp, name + ".png")
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            res.append(np.array(Image.open(path).convert("RGBA")))
        sc.view_layers[0].material_override = None
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        return pixelate(res[0], res[1], self.names, W, H), (ax, ay)


def pixelate(A, B, names, W, H):
    """Id + light passes (SS x size) -> the final RGBA sprite (numpy uint8)."""
    import numpy as np
    import kit
    opaque = (A[..., 3] > 127) & (A[..., 2] > 200)
    idx = A[..., 0].astype(np.int32) + (A[..., 1].astype(np.int32) % 64) * 256
    band = A[..., 1].astype(np.int32) // 64
    light = B[..., 0].astype(np.int32)
    idx = np.clip(idx, 0, len(names) - 1)
    glow = np.array([n.startswith("glow_") for n in names])[idx]
    shadow = (band >= 2) & (light < 26) & ~glow
    band = np.where(shadow, 1, band)
    band = np.where(glow, 2, band)
    code = np.where(opaque, idx * 4 + band, -1)
    # majority downsample
    blocks = code.reshape(H, SS, W, SS).transpose(0, 2, 1, 3).reshape(H, W, SS * SS)
    cover = (blocks >= 0).sum(-1)
    uniq = np.unique(blocks[blocks >= 0])
    best = np.full((H, W), -1, np.int32)
    bestn = np.zeros((H, W), np.int32)
    for u in uniq:
        c = (blocks == u).sum(-1)
        m = c > bestn
        best[m] = u
        bestn[m] = c[m]
    best[cover < OPAQUE] = -1
    out = np.zeros((H, W, 4), np.uint8)
    lut = {}
    for u in np.unique(best[best >= 0]):
        i, b = divmod(int(u), 4)
        rgb = srgb(kit.PALETTE[names[i]])
        lut[u] = rgb if names[i].startswith("glow_") else band_colour(rgb, b)
    for u, rgb in lut.items():
        out[best == u] = (*rgb, 255)
    return outline(out)


def outline(img):
    import numpy as np
    a = img[..., 3] > 0
    H, W = a.shape
    out = img.copy()
    acc = np.zeros((H, W, 3), np.int32)
    cnt = np.zeros((H, W), np.int32)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sh = np.zeros_like(a)
        src = np.zeros((H, W, 3), np.int32)
        ys = slice(max(dy, 0), H + min(dy, 0))
        yd = slice(max(-dy, 0), H + min(-dy, 0))
        xs = slice(max(dx, 0), W + min(dx, 0))
        xd = slice(max(-dx, 0), W + min(-dx, 0))
        sh[yd, xd] = a[ys, xs]
        src[yd, xd] = img[ys, xs, :3]
        m = sh & ~a
        acc[m] += src[m]
        cnt[m] += 1
    m = cnt > 0
    avg = (acc[m] / cnt[m][:, None]).astype(np.int32)
    out[m, :3] = np.array([outline_colour(tuple(c)) for c in avg], np.uint8) if len(avg) else out[m, :3]
    out[m, 3] = 255
    return out


# ====================================================================== driver
def parse_eras(spec, eras):
    if spec in (None, "all"):
        return list(eras)
    out = []
    for part in spec.split(","):
        if "-" in part and part.replace("-", "").isdigit():
            a, b = part.split("-")
            out += eras[int(a):int(b) + 1]
        elif part.isdigit():
            out.append(eras[int(part)])
        else:
            out.append(part)
    return out


def render_eras(eras, types, levels):
    from PIL import Image
    lib = load_eras()
    r = Renderer()
    os.makedirs(META, exist_ok=True)
    for era in eras:
        meta_path = os.path.join(META, era + ".json")
        meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
        os.makedirs(os.path.join(OUT, era), exist_ok=True)
        for typ in types:
            fn = lib.BUILDINGS.get((era, typ))
            if fn is None:
                print("  missing", era, typ)
                continue
            for lvl in levels:
                n = lib.footprint(typ, lvl)
                k = r.kit.Kit()
                k.meta = {}
                fn(k, lvl, lib.rnd(zlib.crc32(f"{era}/{typ}/{lvl}".encode())), float(n))
                img, (ax, ay) = r.render(k, n)
                name = f"{typ}_{lvl}"
                Image.fromarray(img).save(os.path.join(OUT, era, name + ".png"), optimize=True)
                entry = {"file": f"{era}/{name}.png", "footprint": [n, n], "anchor": [ax, ay], "origin": [ax, ay - 16 * (n - 1)],
                         "size": [img.shape[1], img.shape[0]], "tris": sum(len(f) - 2 for f in k.f)}
                if "statue" in k.meta:   # the statue's foot point (plinth top centre), in sprite pixels
                    p = r.Vector(k.meta["statue"])
                    entry["statue"] = [int(round(ax + p.dot(r.right) * PPU)), int(round(ay - p.dot(r.up) * PPU))]
                meta[name] = entry
                print(f"  {era}/{name}  {img.shape[1]}x{img.shape[0]}  {entry['tris']} tris", flush=True)
        with open(meta_path, "w") as fh:
            json.dump(meta, fh, indent=1, sort_keys=True)


def render_nature():
    """The common nature set (common/nature/, meta common.json) and each era's own set (<era>/nature/, meta
    nature_<era>.json)."""
    from PIL import Image
    load_eras()
    from town import lib, nature
    r = Renderer()
    os.makedirs(META, exist_ok=True)
    sets = [("common", "common", nature.NATURE, "common.json")]
    sets += [("nature/" + e, e, names, f"nature_{e}.json") for e, names in nature.ERA_NATURE.items()]
    for key, folder, names, meta_name in sets:
        meta = {}
        os.makedirs(os.path.join(OUT, folder, "nature"), exist_ok=True)
        for name in names:
            k = r.kit.Kit()
            k.meta = {}
            lib.BUILDINGS[(key, name)](k, 1, lib.rnd(zlib.crc32(f"{key}/{name}".encode()) if key != "common"
                                                     else zlib.crc32(name.encode())), 1.0)
            img, (ax, ay) = r.render(k, 1)
            Image.fromarray(img).save(os.path.join(OUT, folder, "nature", name + ".png"), optimize=True)
            meta[name] = {"file": f"{folder}/nature/{name}.png", "footprint": [1, 1], "anchor": [ax, ay],
                          "size": [img.shape[1], img.shape[0]]}
            print(f"  {folder}/nature/{name}", flush=True)
        with open(os.path.join(META, meta_name), "w") as fh:
            json.dump(meta, fh, indent=1, sort_keys=True)


def main():
    args = sys.argv[1:]

    def opt(name, default=None):
        for i, a in enumerate(args):
            if a == name and i + 1 < len(args):
                return args[i + 1]
            if a.startswith(name + "="):
                return a.split("=", 1)[1]
        return default
    sys.path.insert(0, HERE)
    from town import lib  # noqa: F401  (registry names only; eras load in the workers)
    eras = parse_eras(opt("--eras", "all"), lib.ERAS)
    types = (opt("--types") or ",".join(lib.TYPES)).split(",")
    levels = [int(x) for x in (opt("--levels") or "1,2,3").split(",")]
    jobs = int(opt("--jobs", "1"))
    if "--manifest-only" not in args:
        if jobs > 1 and len(eras) > 1:
            procs = []
            chunks = [eras[i::jobs] for i in range(jobs)]
            for ch in chunks:
                if ch:
                    cmd = [sys.executable, __file__, "--eras", ",".join(ch), "--types", ",".join(types),
                           "--levels", ",".join(map(str, levels)), "--no-tiles", "--no-manifest"]
                    procs.append(subprocess.Popen(cmd))
            for p in procs:
                p.wait()
        else:
            render_eras(eras, types, levels)
        if "--no-tiles" not in args:
            from town import tiles
            tiles.build(eras)
            render_nature()
        elif "--nature" in args:
            render_nature()
    if "--no-manifest" not in args:
        from town import tiles
        tiles.manifest()


if __name__ == "__main__":
    main()
