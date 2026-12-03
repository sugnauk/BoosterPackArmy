"""
Animation review: render units' Walk and Attack clips from the battle camera (high,
three-quarter, orthographic) and save animated GIFs.

    python3 review.py <faction-id | L10> [unit ...] [--out DIR] [--size 240] [--samples 10]
                      [--cols 4] [--name sheet] [--walks 2]

Writes (default DIR = review/, git-ignored) DIR/<name>.gif: a grid of the chosen units (all of the faction's units if none are
named), each playing Walk (looped --walks times) then Attack (+ a short hold), every unit
framed to its own height. Also DIR/<name>_<unit>.gif per unit with --single.
Unit specs may be given as <faction>:<unit> to mix factions in one sheet.
"""
import bpy, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402
import build  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

PITCH, YAW = 52.0, 35.0


def scene_setup(samples, reset=True):
    if reset:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    kit.set_render_engine(sc)
    if sc.render.engine == "CYCLES":
        sc.cycles.samples = samples
    sc.view_settings.view_transform = "Standard"
    sc.render.fps = 24
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.20, 0.22, 0.28, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=12, fill_type="NGON")
    g = bpy.context.object
    gm = bpy.data.materials.new("g")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.21, 0.10, 1)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    g.data.materials.append(gm)
    for nm, e, col, rot in (("key", 3.6, (1.0, 0.84, 0.64), (48, 0, -35)), ("rim", 3.0, (0.55, 0.72, 1.0), (-60, 0, -20))):
        L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "SUN"))
        L.data.energy, L.data.color, L.data.angle = e, col, math.radians(3)
        L.rotation_euler = Euler([math.radians(a) for a in rot])
        sc.collection.objects.link(L)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    sc.camera = cam
    return sc, cam


def aim_cam(cam, height, length=0.0, cy=0.0):
    """Frame a unit of this height (and body length, for beasts / cars) at the origin."""
    size = max(height, length * 1.05)
    cam.data.ortho_scale = 1.3 * size + 0.25
    target = Vector((0, cy - 0.12 * size, 0.36 * height))
    d = Vector((0, -math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))))
    d = Matrix.Rotation(math.radians(YAW), 3, "Z") @ d
    cam.location = target + d * 20
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def set_nla(arm, clip):
    for tr in arm.animation_data.nla_tracks:
        tr.mute = tr.name != clip


def render_frames(sc, path, size, set_clip, clips, walks=2, hold=8):
    """Render Walk (looped) + Attack (+hold) and return PIL frames."""
    from PIL import Image
    frames = []
    for clip, n, loops in clips:
        set_clip(clip)
        seq = []
        for f in range(n if loops else n + 1):
            sc.frame_set(f)
            sc.render.resolution_x = sc.render.resolution_y = size
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            seq.append(Image.open(path).convert("RGB"))
        if loops:
            seq = seq * walks
        else:
            seq += [seq[-1]] * hold
        frames += [(clip, im) for im in seq]
    return frames


_MODS = []


def factions():
    if not _MODS:
        _MODS.extend(build.load_factions())
    return _MODS


def kit_unit(fid, uid, mats):
    m = next(m for m in factions() if m.FACTION["id"] == fid or f"l{m.FACTION['level']}" == fid.lower())
    F = m.FACTION
    if uid not in F["units"]:
        raise SystemExit(f"{uid} not in {F['id']}: {list(F['units'])}")
    u = {**F.get("style", {}), **F["units"][uid]}
    builder = u.get("build") or kit.BUILDERS[u.get("type", "humanoid")]
    k = builder(u)
    arm, ob = kit.make_unit(uid, k, mats)
    return arm, ob, u.get("name", uid.replace("_", " ").title())


def unit_extent(ob):
    """(height, footprint length, centre y) of the unit's rest mesh."""
    zs = [(ob.matrix_world @ Vector(c)) for c in ob.bound_box]
    h = max(v.z for v in zs) - min(0, min(v.z for v in zs))
    ln = max(v.y for v in zs) - min(v.y for v in zs)
    return h, ln, (max(v.y for v in zs) + min(v.y for v in zs)) / 2


def label(im, text, sub=""):
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, 18), fill=(20, 22, 28))
    d.text((5, 3), text, fill=(240, 230, 210))
    if sub:
        d.text((im.width - 6 * len(sub) - 6, 3), sub, fill=(250, 200, 120))
    return im


def grid_gif(cells, path, cols, size):
    """cells: [(title, [(clip, PIL)])] -> one GIF (frame-synchronised, shorter ones hold)."""
    from PIL import Image
    n = max(len(fr) for _, fr in cells)
    rows = (len(cells) + cols - 1) // cols
    cols = min(cols, len(cells))
    out = []
    for i in range(n):
        sheet = Image.new("RGB", (cols * size, rows * size), (20, 22, 28))
        for j, (title, fr) in enumerate(cells):
            clip, im = fr[min(i, len(fr) - 1)]
            sheet.paste(label(im.copy(), title, clip), ((j % cols) * size, (j // cols) * size))
        out.append(sheet)
    out[0].save(path, save_all=True, append_images=out[1:], duration=int(1000 / 24), loop=0)
    return out


def main(argv):
    opts = {"--out": os.path.join(HERE, "review"), "--size": "240", "--samples": "10", "--cols": "4",
            "--name": "sheet", "--walks": "2"}
    args, i = [], 0
    while i < len(argv):
        if argv[i] in opts:
            opts[argv[i]] = argv[i + 1]
            i += 2
        elif argv[i].startswith("--"):
            opts[argv[i]] = True
            i += 1
        else:
            args.append(argv[i])
            i += 1
    size, out = int(opts["--size"]), opts["--out"]
    factions()  # faction palette extras must be in before the palette texture is made
    os.makedirs(out, exist_ok=True)
    fid, specs = args[0], args[1:]
    if not specs:
        m = next(m for m in factions() if m.FACTION["id"] == fid or f"l{m.FACTION['level']}" == fid.lower())
        specs = list(m.FACTION["units"])
    cells = []
    tmp = os.path.join(out, "_tmp.png")
    for spec in specs:
        f2, uid = spec.split(":") if ":" in spec else (fid, spec)
        sc, cam = scene_setup(int(opts["--samples"]))
        mats = kit.palette_materials(kit.make_palette_image())
        arm, ob, name = kit_unit(f2, uid, mats)
        bpy.context.view_layer.update()
        h, ln, cy = unit_extent(ob)
        aim_cam(cam, h, ln, cy)
        clips = [("Walk", kit.CLIPS["Walk"], True), ("Attack", kit.CLIPS["Attack"], False)]
        fr = render_frames(sc, tmp, size, lambda c: set_nla(arm, c), clips, walks=int(opts["--walks"]))
        cells.append((name, fr))
        if opts.get("--single"):
            grid_gif([(name, fr)], os.path.join(out, f"{opts['--name']}_{uid}.gif"), 1, size)
        print("rendered", uid)
    grid_gif(cells, os.path.join(out, opts["--name"] + ".gif"), int(opts["--cols"]), size)
    if os.path.exists(tmp):
        os.remove(tmp)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
