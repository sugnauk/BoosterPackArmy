"""Smooth (non-pixel) card art: a troop in its own backdrop, built from a recipe.
python3 render_scene.py job.json   -> <out>.png (beauty) and <out>_z.png (camera distance / maxd, for fog in post)
Job = recipe (see recipes.py) flattened by recipes.job(): units, props, pieces, sky, sun, lights, ground, cam, w, h."""
import bpy, sys, json, math, random
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

J = json.load(open(sys.argv[-1]))
import os
PROPS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "design", "models3d", "out", "_props", "props.glb")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = int(J.get("samples", 20))
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3
if J.get("threads"):
    sc.render.threads_mode = "FIXED"  # (a busy machine: leave cores for the rest)
    sc.render.threads = int(J["threads"])
sc.render.resolution_x, sc.render.resolution_y = J["w"], J["h"]
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.view_settings.view_transform = J.get("view", "AgX")
sc.view_settings.exposure = J.get("exposure", 0.0)
for lk in ("AgX - Punchy", "Punchy", "AgX - Medium High Contrast"):
    try:
        sc.view_settings.look = lk
        break
    except Exception:
        pass
rnd = random.Random(J.get("seed", 1))


def col(c, a=1.0):
    return (c[0], c[1], c[2], a)


_mats = {}


def mat(c, rough=0.85, emit=0.0, metal=0.0):
    k = (tuple(c), rough, emit, metal)
    if k in _mats:
        return _mats[k]
    m = bpy.data.materials.new("m%d" % len(_mats))
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = col(c)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = col(c)
        p.inputs["Emission Strength"].default_value = emit
    _mats[k] = m
    return m


def link(o):
    sc.collection.objects.link(o)
    return o


def obj_from(verts, faces, c, name="piece", smooth=False, **kw):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = link(bpy.data.objects.new(name, me))
    o.data.materials.append(mat(c, **kw))
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return o


def box(x, y, z, sx, sy, sz, c, rot=0, **kw):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + sz / 2))
    o = bpy.context.object
    o.scale = (sx, sy, sz)
    o.rotation_euler = (0, 0, math.radians(rot))
    o.data.materials.append(mat(c, **kw))
    return o


def cyl(x, y, z, r, h, c, n=12, r2=None, **kw):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if r2 is None else r2, depth=h, location=(x, y, z + h / 2))
    o = bpy.context.object
    o.data.materials.append(mat(c, **kw))
    return o


def blob(x, y, z, sx, sy, sz, c, sub=2, smooth=True, **kw):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=(x, y, z))
    o = bpy.context.object
    o.scale = (sx, sy, sz)
    if smooth:
        bpy.ops.object.shade_smooth()
    o.data.materials.append(mat(c, **kw))
    return o


# ------------------------------------------------------------------ set pieces (landmarks from primitives)
def P_pyramid(p):
    s, h = p["size"], p.get("h", p["size"] * 0.64)
    x, y = p["x"], p["y"]
    obj_from([(x - s, y - s, 0), (x + s, y - s, 0), (x + s, y + s, 0), (x - s, y + s, 0), (x, y, h)],
             [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 3, 2, 1)], p.get("c", (0.86, 0.72, 0.5)), "pyramid")


def P_temple(p):
    x, y, s, c = p["x"], p["y"], p.get("s", 1.0), p.get("c", (0.92, 0.88, 0.8))
    nx, ny = p.get("nx", 6), p.get("ny", 3)
    W, D = 2.2 * nx * s, 2.2 * ny * s + 2 * s
    box(x, y, p.get("z", 0), W + 1.6 * s, D + 1.6 * s, 1.0 * s, c)
    box(x, y, p.get("z", 0) + 1.0 * s, W + 0.8 * s, D + 0.8 * s, 0.5 * s, c)
    base = p.get("z", 0) + 1.5 * s
    H = 6.0 * s
    for i in range(nx):
        for j in (0, 1):
            cyl(x - W / 2 + (i + 0.5) * W / nx, y - D / 2 + j * D, base, 0.42 * s, H, c, n=10, r2=0.36 * s)
    for j in range(1, ny + 1):
        for i in (0, nx - 1):
            cyl(x - W / 2 + (i + 0.5) * W / nx, y - D / 2 + j * D / (ny + 1), base, 0.42 * s, H, c, n=10, r2=0.36 * s)
    if not p.get("ruined"):
        box(x, y, base + H, W + 0.6 * s, D + 0.6 * s, 1.2 * s, c)
        t = base + H + 1.2 * s
        hw, hd = (W + 0.6 * s) / 2, (D + 0.6 * s) / 2
        obj_from([(x - hw, y - hd, t), (x + hw, y - hd, t), (x, y - hd, t + 2.2 * s), (x - hw, y + hd, t), (x + hw, y + hd, t), (x, y + hd, t + 2.2 * s)],
                 [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2)], p.get("roof", c), "roof")
    box(x, y, base, W * 0.6, D * 0.55, H, p.get("cella", tuple(v * 0.8 for v in c)))


def P_columns(p):
    """A row of columns (forum, Persepolis): n, spacing, height, optional capitals and architrave."""
    x, y, n, sp, h, c = p["x"], p["y"], p["n"], p.get("sp", 2.4), p.get("h", 6), p.get("c", (0.9, 0.86, 0.78))
    rot = math.radians(p.get("rot", 0))
    for i in range(n):
        d = (i - (n - 1) / 2) * sp
        cx, cy = x + math.cos(rot) * d, y + math.sin(rot) * d
        if p.get("broken") and rnd.random() < p["broken"]:
            hh = h * rnd.uniform(0.25, 0.7)
        else:
            hh = h
        cyl(cx, cy, p.get("z", 0), p.get("r", 0.45), hh, c, n=10, r2=p.get("r", 0.45) * 0.85)
        if p.get("cap") and hh == h:
            box(cx, cy, p.get("z", 0) + hh, 1.4, 1.4, 0.5, p.get("capc", c))
    if p.get("lintel"):
        L = sp * (n - 1) + 2
        o = box(x, y, p.get("z", 0) + h + (0.5 if p.get("cap") else 0), L, 1.3, 1.0, c)
        o.rotation_euler = (0, 0, rot)


def P_great_wall(p):
    pts, h, c = p["pts"], p.get("h", 3.0), p.get("c", (0.62, 0.56, 0.5))
    for a, b in zip(pts, pts[1:]):
        (x0, y0, z0), (x1, y1, z1) = a, b
        L = math.hypot(x1 - x0, y1 - y0)
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        n = max(1, int(L / 2.0))
        for i in range(n):
            t = (i + 0.5) / n
            cx, cy, cz = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t
            box(cx, cy, min(cz - 2, p.get("floor", cz - 2)), L / n + 0.05, 2.4, h + 2 + max(0, cz - 2 - p.get("floor", cz - 2)), c, rot=ang)
            if i % 2 == 0:
                box(cx, cy, cz + h, L / n * 0.45, 2.4, 0.7, c, rot=ang)
        box(x1, y1, min(z1 - 2, p.get("floor", z1 - 2)), 3.4, 3.4, h + 4.5 + max(0, z1 - 2 - p.get("floor", z1 - 2)), c)
        box(x1, y1, z1 + h + 2.5, 3.9, 3.9, 1.3, p.get("roofc", (0.35, 0.22, 0.18)))


def P_terraces(p):
    x, y, c = p["x"], p["y"], p.get("c", (0.5, 0.6, 0.35))
    for i in range(p.get("n", 5)):
        box(x, y + i * p.get("step", 4), 0, p.get("w", 40), 4, (i + 1) * p.get("rise", 1.4), tuple(v * (0.9 + 0.04 * i) for v in c))


def P_clouds(p):
    for k in range(p.get("n", 8)):
        cx = p["x"] + rnd.uniform(-p["spread"], p["spread"])
        cy = p["y"] + rnd.uniform(-p.get("depth", 10), p.get("depth", 10))
        cz = p["z"] + rnd.uniform(-p.get("zj", 4), p.get("zj", 4))
        for j in range(rnd.randint(3, 6)):
            r = rnd.uniform(p.get("r", 8) * 0.5, p.get("r", 8))
            blob(cx + rnd.uniform(-r, r), cy + rnd.uniform(-2, 2), cz + rnd.uniform(-r * 0.2, r * 0.35), r, r * 0.6, r * 0.45,
                 p.get("c", (0.9, 0.9, 0.95)), sub=2, rough=1.0)


def P_bamboo(p):
    for k in range(p.get("n", 20)):
        x = p["x"] + rnd.uniform(-p["w"], p["w"])
        y = p["y"] + rnd.uniform(-p.get("d", 3), p.get("d", 3))
        h = rnd.uniform(5, 9)
        o = cyl(x, y, 0, 0.12, h, p.get("c", (0.35, 0.55, 0.25)), n=6)
        o.rotation_euler = (rnd.uniform(-0.08, 0.08), rnd.uniform(-0.08, 0.08), 0)
        for _ in range(3):
            blob(x + rnd.uniform(-0.6, 0.6), y, h * rnd.uniform(0.6, 1.0), 0.9, 0.5, 0.25, p.get("leaf", (0.3, 0.5, 0.2)), sub=1)


def P_obelisk(p):
    x, y, h = p["x"], p["y"], p.get("h", 8)
    o = cyl(x, y, 0, 0.9, h, p.get("c", (0.85, 0.75, 0.55)), n=4, r2=0.55)
    o.rotation_euler = (0, 0, math.radians(45))
    cyl(x, y, h, 0.55, 1.0, p.get("tip", (1.0, 0.85, 0.4)), n=4, r2=0.0, metal=0.8, rough=0.3).rotation_euler = (0, 0, math.radians(45))


def P_water(p):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(p["x"], p["y"], p.get("z", 0.03)))
    o = bpy.context.object
    o.scale = (p["sx"], p["sy"], 1)
    o.data.materials.append(mat(p.get("c", (0.2, 0.4, 0.5)), rough=0.08))


def P_building(p):
    x, y, c = p["x"], p["y"], p.get("c", (0.8, 0.74, 0.66))
    box(x, y, 0, p["sx"], p["sy"], p["h"], c, rot=p.get("rot", 0))
    if p.get("roof"):
        hw, hd, t = p["sx"] / 2, p["sy"] / 2, p["h"]
        o = obj_from([(-hw - 0.4, -hd - 0.4, t), (hw + 0.4, -hd - 0.4, t), (0, -hd - 0.4, t + p.get("rh", 2)), (-hw - 0.4, hd + 0.4, t),
                      (hw + 0.4, hd + 0.4, t), (0, hd + 0.4, t + p.get("rh", 2))],
                     [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2)], p["roof"], "roof")
        o.location = (x, y, 0)
        o.rotation_euler = (0, 0, math.radians(p.get("rot", 0)))


def P_pagoda(p):
    x, y, s, c = p["x"], p["y"], p.get("s", 1), p.get("c", (0.55, 0.2, 0.15))
    z = 0
    for i in range(p.get("tiers", 3)):
        w = (6 - i * 1.4) * s
        box(x, y, z, w * 0.7, w * 0.7, 2.2 * s, (0.75, 0.7, 0.62))
        z += 2.2 * s
        cyl(x, y, z, w * 0.75, 1.1 * s, p.get("roof", (0.22, 0.2, 0.22)), n=4, r2=w * 0.25).rotation_euler = (0, 0, math.radians(45))
        z += 1.1 * s


def P_ziggurat(p):
    x, y, s, c = p["x"], p["y"], p.get("s", 1), p.get("c", (0.7, 0.55, 0.4))
    for i in range(4):
        box(x, y, i * 2.5 * s, (16 - i * 3.5) * s, (16 - i * 3.5) * s, 2.5 * s, c)


def P_ship(p):
    x, y, s = p["x"], p["y"], p.get("s", 1)
    rot = p.get("rot", 0)
    o = box(x, y, 0, 2.2 * s, 9 * s, 1.4 * s, p.get("c", (0.3, 0.2, 0.14)), rot=rot)
    m = cyl(x, y, 1.4 * s, 0.12 * s, 4.5 * s, (0.3, 0.22, 0.15), n=6)
    sail = box(x, y, 3.2 * s, 3.4 * s, 0.1, 2.4 * s, p.get("sail", (0.7, 0.62, 0.5)), rot=rot + 90)
    box(x, y + 4.8 * s, 0, 1.2 * s, 1.2 * s, 2.6 * s, p.get("c", (0.3, 0.2, 0.14)), rot=rot)


def P_trees(p):
    """A scatter of props (trees, rocks): kind list, count, area."""
    for k in range(p["n"]):
        name = rnd.choice(p.get("names") or [p["kind"]])
        x = p["x"] + rnd.uniform(-p["w"], p["w"])
        y = p["y"] + rnd.uniform(-p.get("d", 4), p.get("d", 4))
        prop({"name": name, "x": x, "y": y, "z": p.get("z", 0), "rot": rnd.uniform(0, 360), "s": p.get("s", 1.0) * rnd.uniform(0.8, 1.25)})


def P_volley(p):
    """Projectiles in flight (arrows, bolts, pila, javelins): n thin shafts in a box, all along one direction."""
    d = Vector(p.get("dir", (1, 0, -0.3))).normalized()
    q = d.to_track_quat("Z", "Y")
    L = p.get("len", 0.9)
    for k in range(p.get("n", 30)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(p["x"] + rnd.uniform(-p["w"], p["w"]), p["y"] + rnd.uniform(-p.get("d", 3), p.get("d", 3)),
                                                          p["z"] + rnd.uniform(-p.get("h", 2), p.get("h", 2))))
        o = bpy.context.object
        o.scale = (p.get("t", 0.035), p.get("t", 0.035), L)
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = q
        o.data.materials.append(mat(p.get("c", (0.25, 0.2, 0.15))))
        if p.get("glow"):
            blob(o.location.x + d.x * L / 2, o.location.y + d.y * L / 2, o.location.z + d.z * L / 2, 0.08, 0.08, 0.08, p["glow"], sub=1, emit=30.0)


def P_fire(p):
    """A burning patch: emissive flame blobs plus a warm point light (props 'fire'/'fire_big' add the logs)."""
    x, y, z, s = p["x"], p["y"], p.get("z", 0), p.get("s", 1.0)
    for k in range(p.get("n", 7)):
        r = s * rnd.uniform(0.25, 0.6)
        blob(x + rnd.uniform(-s, s) * 0.8, y + rnd.uniform(-s, s) * 0.5, z + r * rnd.uniform(0.6, 2.2), r * 0.7, r * 0.7, r * 1.4,
             rnd.choice([(1.0, 0.45, 0.1), (1.0, 0.6, 0.2), (0.95, 0.3, 0.06)]), sub=1, emit=p.get("emit", 6.0))
    L = bpy.data.lights.new("fire", "POINT")
    L.energy = p.get("energy", 600) * s
    L.color = (1.0, 0.55, 0.25)
    L.shadow_soft_size = s
    link(bpy.data.objects.new("fire", L)).location = (x, y, z + s * 1.5)


def P_city(p):
    """A walled city / fortress on a rise: wall ring segment, towers, houses and a citadel."""
    x, y, z, s = p["x"], p["y"], p.get("z", 0), p.get("s", 1.0)
    c, roof = p.get("c", (0.78, 0.7, 0.58)), p.get("roof", None)
    W = p.get("w", 40) * s
    n = p.get("towers", 6)
    for i in range(n + 1):
        tx = x - W / 2 + W * i / n
        box(tx, y, z, 3.2 * s, 3.2 * s, 9 * s, c)
        if i < n:
            box(tx + W / n / 2, y, z, W / n, 1.6 * s, 6 * s, c)
            for m in range(4):
                box(tx + W / n * (m + 0.5) / 4, y - 0.4 * s, z + 6 * s, 0.9 * s, 0.9 * s, 0.9 * s, c)
    for k in range(p.get("houses", 26)):
        hx, hy = x + rnd.uniform(-W / 2.2, W / 2.2), y + rnd.uniform(3, 16) * s
        hh = rnd.uniform(3, 8) * s
        box(hx, hy, z, rnd.uniform(2.5, 4.5) * s, rnd.uniform(2.5, 4.5) * s, hh, tuple(v * rnd.uniform(0.85, 1.05) for v in c))
    if p.get("citadel", True):
        box(x + p.get("cx", 4) * s, y + 12 * s, z, 12 * s, 9 * s, 14 * s, c)
        if roof:
            cyl(x + p.get("cx", 4) * s, y + 12 * s, z + 14 * s, 7 * s, 3.5 * s, roof, n=4, r2=0.5).rotation_euler = (0, 0, math.radians(45))


def P_flag(p):
    """A war flag flying: a pole and a waving cloth (a subdivided plane rippled along its length), the cloth printed
    with an image (the army's banner)."""
    x, y, z, s = p["x"], p["y"], p.get("z", 0), p.get("s", 1.0)
    H, W, Hc = p.get("pole", 5.0) * s, p.get("w", 2.4) * s, p.get("h", 1.6) * s
    cyl(x, y, z, 0.05 * s, H, (0.3, 0.2, 0.12), n=8)
    blob(x, y, z + H + 0.08 * s, 0.1 * s, 0.1 * s, 0.14 * s, (0.95, 0.78, 0.3), sub=1, metal=1.0, rough=0.3)
    nu, nv = 24, 12
    ph, amp, wl = p.get("phase", 0.0), p.get("amp", 0.22) * s, p.get("wave", 1.6)
    ang = math.radians(p.get("rot", 0))
    verts, faces, uvs = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            along = u * W
            off = math.sin(u * math.pi * wl + ph + v * 0.6) * amp * u
            droop = -u * u * 0.18 * W
            lx, ly = along * math.cos(ang) - off * math.sin(ang), along * math.sin(ang) + off * math.cos(ang)
            verts.append((x + lx, y + ly, z + H - v * Hc + droop * 0.3))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    me = bpy.data.meshes.new("flag")
    me.from_pydata(verts, [], faces)
    me.update()
    uvl = me.uv_layers.new()
    for poly in me.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            uvl.data[li].uv = ((vi % (nu + 1)) / nu, (vi // (nu + 1)) / nv)
    o = link(bpy.data.objects.new("flag", me))
    m = bpy.data.materials.new("flagm")
    m.use_nodes = True
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(p["image"])
    bs = nt.nodes["Principled BSDF"]
    nt.links.new(tex.outputs["Color"], bs.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bs.inputs["Alpha"])
    bs.inputs["Roughness"].default_value = 0.8
    try:
        bs.inputs["Subsurface Weight"].default_value = 0.0
        m.surface_render_method = "DITHERED"
    except Exception:
        pass
    me.materials.append(m)
    return o


def P_flames(p):
    """A burning skyline: a row of flame tongues (tall emissive cones in deep orange to gold) behind a wall line, with a
    warm light, so towers and roofs stand black against the fire. x0..x1 along the row at depth y."""
    x0, x1, y, z = p["x0"], p["x1"], p["y"], p.get("z", 0)
    n = p.get("n", 40)
    e = p.get("emit", 1.6)
    for k in range(n):
        x = x0 + (x1 - x0) * (k + rnd.uniform(-0.4, 0.4)) / n
        h = p.get("h", 10) * rnd.uniform(0.5, 1.4)
        r = p.get("r", 1.6) * rnd.uniform(0.6, 1.3)
        yy = y + rnd.uniform(-2, 2)
        lean = rnd.uniform(-0.25, 0.25) * r
        # a tongue of fire: a broad deep-red body, an orange core, a thin gold tip licking up (kept saturated: a
        # moderate emission so the view transform does not wash it to white)
        blob(x, yy, z + h * 0.28, r, r * 0.8, h * 0.36, (0.9, 0.12, 0.02), sub=2, emit=e * 0.8)
        blob(x + lean * 0.5, yy - 0.3, z + h * 0.46, r * 0.62, r * 0.5, h * 0.4, (1.0, 0.34, 0.04), sub=2, emit=e)
        blob(x + lean, yy - 0.5, z + h * 0.72, r * 0.3, r * 0.26, h * 0.3, (1.0, 0.62, 0.14), sub=2, emit=e * 1.15)
    for k in range(4 if p.get("energy", 6000) > 0 else 0):
        L = bpy.data.lights.new("blaze", "POINT")
        L.energy = p.get("energy", 6000)
        L.color = (1.0, 0.4, 0.12)
        L.shadow_soft_size = 6
        link(bpy.data.objects.new("blaze", L)).location = (x0 + (x1 - x0) * (k + 0.5) / 4, y - 4, z + 6)


def P_rubble(p):
    for k in range(p.get("n", 12)):
        r = rnd.uniform(0.15, 0.5) * p.get("s", 1)
        blob(p["x"] + rnd.uniform(-p["w"], p["w"]), p["y"] + rnd.uniform(-p.get("d", 2), p.get("d", 2)), r * 0.3, r, r * 0.8, r * 0.6,
             p.get("c", (0.4, 0.35, 0.3)), sub=1, smooth=False)


def P_field(p):
    """A whole army in the distance: many low boxes with spear-tips, cheap stand-ins for far ranks."""
    for k in range(p.get("n", 120)):
        fx = p["x"] + rnd.uniform(-p["w"], p["w"])
        fy = p["y"] + rnd.uniform(-p.get("d", 4), p.get("d", 4))
        box(fx, fy, 0, 0.5, 0.4, 1.5, tuple(v * rnd.uniform(0.8, 1.1) for v in p.get("c", (0.4, 0.3, 0.25))))
        if p.get("spears", True) and rnd.random() < 0.6:
            o = cyl(fx, fy, 0.8, 0.03, 2.6, (0.35, 0.28, 0.2), n=4)
            o.rotation_euler = (rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), 0)
        if p.get("banners") and rnd.random() < 0.05:
            cyl(fx, fy, 0, 0.04, 3.6, (0.3, 0.25, 0.2), n=4)
            box(fx + 0.5, fy, 2.6, 1.0, 0.05, 0.8, p["banners"])


# ------------------------------------------------------------------ props from the battlefield kit
bpy.ops.import_scene.gltf(filepath=PROPS)
PROP = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
for o in PROP.values():
    for c_ in list(o.users_collection):
        c_.objects.unlink(o)


def prop(p):
    src = PROP.get(p["name"])
    if src is None:
        print("no prop", p["name"])
        return None
    o = bpy.data.objects.new(p["name"], src.data)
    link(o)
    s = p.get("s", 1.0)
    o.scale = (s, s, s)
    o.location = (p["x"], p["y"], p.get("z", 0))
    o.rotation_euler = (0, 0, math.radians(p.get("rot", 0)))
    return o


def strip_ring(meshes):
    """A boss's selection ring (flat islands near the ground, welded across the flat-shading splits) stays in the game."""
    import bmesh
    for o in meshes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        # the ring's glowing studs and spikes: glow-material faces down at the feet
        glow = {i for i, m in enumerate(o.data.materials) if m and m.name.startswith("ArmyGlow")}
        low = [f for f in bm.faces if f.material_index in glow and max(v.co.z for v in f.verts) < 0.5]
        if low:
            bmesh.ops.delete(bm, geom=low, context="FACES")
            bm.faces.ensure_lookup_table()
        b2 = bm.copy()
        bmesh.ops.remove_doubles(b2, verts=b2.verts, dist=1e-4)
        b2.faces.ensure_lookup_table()
        seen, kill = set(), []
        for f0 in b2.faces:
            if f0.index in seen:
                continue
            isl, stack = [], [f0]
            seen.add(f0.index)
            while stack:
                f = stack.pop()
                isl.append(f.index)
                for e in f.edges:
                    for g in e.link_faces:
                        if g.index not in seen:
                            seen.add(g.index)
                            stack.append(g)
            zs = [v.co.z for i in isl for v in b2.faces[i].verts]
            if max(zs) - min(zs) < 0.14 and max(zs) < 0.3:
                kill += isl
        b2.free()
        if kill and len(kill) < len(bm.faces) * 0.5:
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context="FACES")
            bm.to_mesh(o.data)
        bm.free()


# ------------------------------------------------------------------ units
fg = []
for u in J["units"]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=u["glb"])
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.name.startswith("Ico")]:
        bpy.data.objects.remove(o)
    new = [o for o in bpy.data.objects if o not in before]
    if u.get("no_ring", True):
        strip_ring([o for o in new if o.type == "MESH"])
    if u.get("ghost"):
        for o in new:
            o.hide_render = True
    root = link(bpy.data.objects.new("root", None))
    for o in new:
        if o.parent is None:
            o.parent = root
        if o.type == "ARMATURE" and o.animation_data:
            ad = o.animation_data
            want = u.get("action", "Idle")
            act = None
            for t in ad.nla_tracks:
                for st in t.strips:
                    if st.action and st.action.name.split(".")[0] == want:
                        act = st.action
            while ad.nla_tracks:
                ad.nla_tracks.remove(ad.nla_tracks[0])
            ad.action = None
            if act:
                tr = ad.nla_tracks.new()
                st = tr.strips.new(want, int(100 - math.floor(float(u.get("frame", 0)))), act)
                st.extrapolation = "HOLD"
    root.location = (u.get("x", 0), u.get("y", 0), u.get("z", 0))
    root.rotation_euler = (math.radians(u.get("tx", 0)), math.radians(u.get("ty", 0)), math.radians(u.get("rot", 0)))
    s = u.get("scale", 1.0)
    root.scale = (s, s, s)
    if u.get("hero", True):
        fg += [o for o in new if o.type == "MESH"]
sc.frame_set(100)

# ------------------------------------------------------------------ the set
for p in J.get("props", []):
    prop(p)
for p in J.get("pieces", []):
    globals()["P_" + p["kind"]](p)
for h in J.get("hills", []):
    blob(h["x"], h["y"], h.get("z", 0), h["r"], h.get("ry", h["r"]), h["h"], h["c"], sub=h.get("sub", 3), rough=1.0)

gr = J.get("ground")
if gr:
    bpy.ops.mesh.primitive_plane_add(size=800, location=(0, 0, 0))
    g = bpy.context.object
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    nt = m.node_tree
    nz = nt.nodes.new("ShaderNodeTexNoise")
    tco = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tco.outputs["Object"], nz.inputs["Vector"])
    nz.inputs["Scale"].default_value = gr.get("scale", 0.25)
    nz.inputs["Detail"].default_value = 4.0
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = col(gr["c2"])
    rp.color_ramp.elements[1].color = col(gr["c"])
    rp.color_ramp.elements[0].position = 0.4
    rp.color_ramp.elements[1].position = 0.62
    nt.links.new(nz.outputs["Fac"], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = gr.get("rough", 0.95)
    g.data.materials.append(m)
    if gr.get("catcher"):
        g.is_shadow_catcher = True  # a cut-out keeps its contact shadow on the clear background

# ------------------------------------------------------------------ sky, sun, lights
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
nt = world.node_tree
bgn = nt.nodes["Background"]
sky = J["sky"]
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Generated"], sep.inputs[0])
nt.links.new(sep.outputs["Z"], ramp.inputs[0])
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = col(sky["horizon"])
ramp.color_ramp.elements[1].position = sky.get("hi", 0.35)
ramp.color_ramp.elements[1].color = col(sky["top"])
if "mid" in sky:
    e = ramp.color_ramp.elements.new(sky.get("mid_at", 0.1))
    e.color = col(sky["mid"])
lp = nt.nodes.new("ShaderNodeLightPath")
mix = nt.nodes.new("ShaderNodeMixShader")
b2 = nt.nodes.new("ShaderNodeBackground")
amb = J.get("ambient", [0.6, 0.6, 0.7, 0.8])
b2.inputs[0].default_value = col(amb[:3])
b2.inputs[1].default_value = amb[3]
nt.links.new(ramp.outputs[0], bgn.inputs[0])
nt.links.new(b2.outputs[0], mix.inputs[1])
nt.links.new(bgn.outputs[0], mix.inputs[2])
nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
nt.links.new(mix.outputs[0], nt.nodes["World Output"].inputs[0])


def sun_light(spec, name):
    L = bpy.data.lights.new(name, "SUN")
    L.energy = spec.get("energy", 3.0)
    L.color = spec.get("color", (1, 1, 1))
    L.angle = math.radians(spec.get("soft", 3.0))
    o = link(bpy.data.objects.new(name, L))
    az, el = math.radians(spec["az"]), math.radians(spec["el"])
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    return d


for i, s in enumerate(J.get("suns", [])):
    d = sun_light(s, "sun%d" % i)
    if s.get("disc"):
        dist = 300
        blob(d.x * dist, d.y * dist, d.z * dist, s["disc"], s["disc"], s["disc"], s.get("disc_c", s.get("color", (1, 1, 1))),
             sub=2, emit=s.get("disc_e", 8.0))
for i, l in enumerate(J.get("points", [])):
    L = bpy.data.lights.new("pt%d" % i, "POINT")
    L.energy = l.get("energy", 300)
    L.color = l.get("color", (1.0, 0.6, 0.3))
    L.shadow_soft_size = l.get("size", 0.3)
    o = link(bpy.data.objects.new("pt%d" % i, L))
    o.location = (l["x"], l["y"], l["z"])
    if l.get("flame"):
        blob(l["x"], l["y"], l["z"] - 0.1, 0.18, 0.18, 0.32, (1.0, 0.65, 0.2), sub=1, emit=25.0)

# ------------------------------------------------------------------ camera fitted to the hero units
cs = J["cam"]
camd = bpy.data.cameras.new("cam")
cam = link(bpy.data.objects.new("cam", camd))
sc.camera = cam
camd.lens = cs.get("lens", 32)
camd.sensor_fit = "VERTICAL" if J["h"] >= J["w"] * 0.0 else "AUTO"
camd.sensor_height = 24
camd.clip_end = 2000
dg = bpy.context.evaluated_depsgraph_get()
pts = []
for o in fg:
    oe = o.evaluated_get(dg)
    me = oe.to_mesh()
    pts += [oe.matrix_world @ v.co for v in me.vertices]
    oe.to_mesh_clear()
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
az, el = math.radians(cs.get("az", 0)), math.radians(cs.get("el", 5))
tgt = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + (hi.z - lo.z) * cs.get("target_z", 0.5)))
d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
fit = cs.get("fit", 0.7)
dist = 1.5
for _ in range(80):
    cam.location = tgt + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    vs = [world_to_camera_view(sc, cam, p) for p in pts]
    if max(v.y for v in vs) - min(v.y for v in vs) <= fit and max(v.x for v in vs) - min(v.x for v in vs) <= cs.get("fitx", 0.9) \
            and min(v.z for v in vs) > 0.1:
        break
    dist *= 1.06
camd.shift_x = cs.get("shift_x", 0.0)
camd.shift_y = cs.get("shift_y", 0.0)
if cs.get("fstop"):
    camd.dof.use_dof = True
    camd.dof.focus_distance = (cam.location - tgt).length
    camd.dof.aperture_fstop = cs["fstop"]
if cs.get("roll"):
    cam.rotation_euler.rotate_axis("Z", math.radians(cs["roll"]))

# screen positions of smoke sources / glows (for post.py)
if J.get("smoke"):
    up = cam.matrix_world.to_3x3() @ Vector((0, 1, 0))
    ms = []
    for sm in J["smoke"]:
        p0 = Vector((sm["x"], sm["y"], sm.get("z", 0)))
        a, b = world_to_camera_view(sc, cam, p0), world_to_camera_view(sc, cam, p0 + up * sm.get("r", 3))
        ms.append(dict(sm, u=a.x, v=1 - a.y, ru=abs(b.y - a.y), front=a.z > 0, dist=(cam.location - p0).length / J.get("maxd", 250.0)))
    json.dump(ms, open(J["out"] + "_meta.json", "w"))

out = J["out"]
if J.get("transparent"):
    # a cut-out on its own (a pack's army or boss): units and their flag on a clear background, no depth pass
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = out + ".png"
    bpy.ops.render.render(write_still=True)
    print("DONE", out)
    sys.exit(0)
sc.render.filepath = out + ".png"
bpy.ops.render.render(write_still=True)

# hero cut-out (RGBA): for break-out-of-frame premium cards and the era Alt Art masks
if J.get("cut", True):
    hero = set(fg)
    hidden = []
    for o in bpy.data.objects:
        if o.type in ("MESH",) and o not in hero and not o.hide_render:
            o.hide_render = True
            hidden.append(o)
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    sc.cycles.samples = max(8, sc.cycles.samples // 2)
    sc.render.filepath = out + "_cut.png"
    bpy.ops.render.render(write_still=True)
    for o in hidden:
        o.hide_render = False
    sc.render.film_transparent = False
    sc.render.image_settings.color_mode = "RGB"

# distance pass for fog: emission = ray length / maxd; sky = 1
maxd = J.get("maxd", 250.0)
zm = bpy.data.materials.new("zpass")
zm.use_nodes = True
zt = zm.node_tree
for n in list(zt.nodes):
    zt.nodes.remove(n)
o_ = zt.nodes.new("ShaderNodeOutputMaterial")
em = zt.nodes.new("ShaderNodeEmission")
lp2 = zt.nodes.new("ShaderNodeLightPath")
dv = zt.nodes.new("ShaderNodeMath")
dv.operation = "DIVIDE"
dv.inputs[1].default_value = maxd
dv.use_clamp = True
zt.links.new(lp2.outputs["Ray Length"], dv.inputs[0])
zt.links.new(dv.outputs[0], em.inputs["Strength"])
zt.links.new(em.outputs[0], o_.inputs["Surface"])
bpy.context.view_layer.material_override = zm
for n in list(nt.nodes):
    if n.type == "BACKGROUND":
        pass
nt.links.clear()
bw = nt.nodes.new("ShaderNodeBackground")
bw.inputs[0].default_value = (1, 1, 1, 1)
nt.links.new(bw.outputs[0], nt.nodes["World Output"].inputs[0])
for o in bpy.data.objects:
    if o.type == "LIGHT":
        o.hide_render = True
sc.cycles.samples = 4
sc.cycles.use_denoising = False
sc.render.filter_size = 0.01
sc.render.filepath = out + "_z.png"
sc.view_settings.exposure = 0.0
bpy.ops.render.render(write_still=True)
print("DONE", out)
