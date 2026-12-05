"""
Build the battlefield prop library (static low-poly meshes, the unit kit's palette style).

    python3 build.py props [--no-render]                    (from design/models3d)
    python3 props/build_props.py [--no-render] [--only a,b]
    python3 props/build_props.py --era=<era>                  (one era's set on a sheet: out/_props/_era_<era>.jpg)

Writes out/_props/props.glb (one mesh object per prop, named after it, all at the origin), out/_props/_info.json
({name: {group, sway, shadow, flat, fit, tris, size}}) and the contact sheet out/_props/_sheet.jpg (Cycles; skip with
--no-render). tools/import_props3d.py turns the glb into the game's compact assets/gen/props3d/ files.
"""
import json
import math
import os
import sys

import bpy  # noqa: I001  (bpy before bmesh)
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import kit  # noqa: E402
from props import lib  # noqa: E402
from props import nature, camp, board, eras, ruins, village, gear, globe  # noqa: E402,F401  (they register their props)

OUT = os.path.join(kit.OUT, "_props")


def palette_image():
    """The palette (the kit's colours plus the props'), written beside the props: the units' palette.png is untouched."""
    names = kit.pal_names()
    rows = math.ceil(len(names) / kit.PAL_COLS)
    W, H = kit.PAL_COLS * kit.CELL, rows * kit.CELL
    img = bpy.data.images.new("prop_palette", W, H, alpha=False)
    px = [0.0] * (W * H * 4)
    for i, n in enumerate(names):
        c, r = i % kit.PAL_COLS, i // kit.PAL_COLS
        rgb = kit.hex_rgb(kit.PALETTE[n])
        for y in range(kit.CELL):
            for x in range(kit.CELL):
                py = H - 1 - (r * kit.CELL + y)
                k = (py * W + c * kit.CELL + x) * 4
                px[k:k + 4] = [*rgb, 1.0]
    img.pixels = px
    img.filepath_raw = os.path.join(OUT, "palette.png")
    img.file_format = "PNG"
    img.save()
    return img


def make_mesh(name, k, mats, two_sided=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in k.v], [], k.f)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    # faces lying on the ground can only be seen from above: point any that came out facing down back up
    # (not for pieces that tumble through the air: props/gear.py)
    flip = [] if two_sided else [f for f in bm.faces if f.normal.z < -0.5 and all(v.co.z < 0.1 for v in f.verts)]
    if flip:
        bmesh.ops.reverse_faces(bm, faces=flip)
    bm.to_mesh(me)
    bm.free()
    uv = me.uv_layers.new(name="UVMap")
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = False
        col = k.fc[p.index]
        p.material_index = 1 if col.startswith("glow_") else (2 if col.startswith("lamp_") else 0)
        c = kit.pal_uv(col)
        for li in p.loop_indices:
            uv.data[li].uv = c
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def build(only=None, export=True):
    kit.PALETTE.update(lib.PALETTE_EXTRA)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    mats = kit.palette_materials(palette_image())
    mats[0].name, mats[1].name = "PropPalette", "PropGlow"
    lamp = mats[1].copy()  # lamp_* faces: emissive like glow_*, but the game lights them at dusk and night only
    lamp.name = "PropLamp"
    mats.append(lamp)
    objs, info = [], {}
    for name, P in lib.PROPS.items():
        if only and name not in only:
            continue
        k = kit.Kit()
        P["fn"](k, lib.rnd(P["seed"]))
        ob = make_mesh(name, k, mats, P.get("two_sided", False))
        tris = sum(len(f) - 2 for f in k.f)
        lo = Vector((min(v.x for v in k.v), min(v.y for v in k.v), min(v.z for v in k.v)))
        hi = Vector((max(v.x for v in k.v), max(v.y for v in k.v), max(v.z for v in k.v)))
        info[name] = {"group": P["group"], "sway": P["sway"], "shadow": P["shadow"], "flat": P["flat"], "fit": P["fit"],
                      "cloth": P.get("cloth", 0.0), "billow": P.get("billow", 0.0),
                      "tris": tris, "size": [round(hi.x - lo.x, 3), round(hi.y - lo.y, 3), round(hi.z - lo.z, 3)]}
        objs.append((ob, P))
        print(f"  {name}: {tris} tris")
    if not export:
        return objs, info
    bpy.ops.object.select_all(action="DESELECT")
    for ob, _ in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0][0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "props.glb"), export_format="GLB", use_selection=True,
                              export_yup=True, export_apply=True, export_animations=False)
    with open(os.path.join(OUT, "_info.json"), "w") as fh:
        json.dump({"props": info, "groups": lib.GROUPS}, fh, indent=1)
    print(f"{len(objs)} props, {sum(v['tris'] for v in info.values())} tris -> {OUT}")
    return objs, info


def contact_sheet(objs, path, cols=12):
    """Every prop on a grid of tiles, grouped, from the planning camera's angle; labelled with PIL afterwards."""
    sc = bpy.context.scene
    cell = 4.6
    order = sorted(objs, key=lambda o: (lib.GROUPS.index(o[1]["group"]), list(lib.PROPS).index(o[0].name)))
    pos = {}
    for i, (ob, P) in enumerate(order):
        r, c = divmod(i, cols)
        x, y = c * cell, -r * cell * 0.82
        size = max(ob.dimensions.x, ob.dimensions.y, ob.dimensions.z)
        s = 1.0 if size < 3.6 else 3.6 / size
        if P["fit"]:
            ob.scale = (2.2, 1.85, 1.0)
        else:
            ob.scale = (s, s, s)
        ob.location = (x, y, 0)
        ob.rotation_euler.z = math.radians(-20)
        pos[ob.name] = Vector((x, y, 0))
    rows = math.ceil(len(order) / cols)
    W, H = (cols - 1) * cell, (rows - 1) * cell * 0.82
    cx, cy = W / 2, -H / 2
    bpy.ops.mesh.primitive_plane_add(size=max(W, H) * 3, location=(cx, cy, -0.01))
    g = bpy.context.object
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.36, 0.42, 0.3, 1)
    g.data.materials.append(gm)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = W + cell * 1.2
    tilt = math.radians(40)
    cam.location = (cx, cy - 60 * math.cos(tilt), 60 * math.sin(tilt))
    cam.rotation_euler = (Vector((cx, cy, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = 3.2
    sun.data.angle = math.radians(6)
    sun.rotation_euler = (math.radians(48), 0, math.radians(-35))
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.66, 0.75, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    px_w = int(os.environ.get("PROPS_SHEET_W", "2400"))
    sc.render.resolution_x = px_w
    sc.render.resolution_y = int(px_w * (H * math.sin(tilt) + cell * 2.2) / (W + cell * 1.2)) + 40
    kit.set_render_engine(sc)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    try:
        from bpy_extras.object_utils import world_to_camera_view
        from PIL import Image, ImageDraw
        im = Image.open(path).convert("RGB")
        dr = ImageDraw.Draw(im)
        for name, p in pos.items():
            u = world_to_camera_view(sc, cam, p + Vector((0, -cell * 0.38, 0)))
            x, y = u.x * im.width, (1 - u.y) * im.height
            tw = dr.textlength(name)
            dr.rectangle((x - tw / 2 - 3, y - 1, x + tw / 2 + 3, y + 11), fill=(20, 18, 24))
            dr.text((x - tw / 2, y), name, fill=(245, 236, 210))
        im.save(path[:-4] + ".jpg", quality=88)
        os.remove(path)
    except ImportError:
        pass


def main(argv=None):
    argv = argv if argv is not None else (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    only = None
    for a in argv:
        if a.startswith("--only"):
            only = set(a.split("=", 1)[1].split(","))
        if a.startswith("--era="):
            # one era's set on its own sheet (out/_props/_era_<era>.jpg); the library files are left alone
            era = a.split("=", 1)[1]
            # the recoloured faces in a sample army colour (the game tints them per army)
            lib.PALETTE_EXTRA.update({"prop_tint": "#c0463a", "prop_tint_mid": "#a33a30", "prop_tint_dark": "#842e27",
                                      "prop_tint_deep": "#5e221d"})
            objs, _ = build({n for n in lib.PROPS if n.endswith("@" + era)}, export=False)
            contact_sheet(objs, os.path.join(OUT, f"_era_{era}.png"), cols=6)
            return
    objs, info = build(only)
    if "--no-render" not in argv:
        contact_sheet(objs, os.path.join(OUT, "_sheet.png"))


if __name__ == "__main__":
    main()
