class_name FxMeshes
extends RefCounted
## The low-poly meshes of the ability effects' real 3D pieces (AbilityFx pools them; fx_abil_mesh.gdshader flies them):
## faceted, flat-shaded and vertex-coloured, like the battlefield's props. Projectiles lie along +X, one unit long
## (-0.5..0.5); round things are one unit across; tubes run along X from -0.5 to 0.5 with radius 0.5; the ring is a
## torus of diameter 1 on the ground. Built once per name and cached.

static var _cache := {}

const WOOD := Color(0.5, 0.33, 0.18)
const IRON := Color(0.62, 0.63, 0.66)
const FEATHER := Color(0.92, 0.9, 0.84)


static func make(name: String) -> ArrayMesh:
	if _cache.has(name):
		return _cache[name]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	match name:
		"arrow":
			_tube(st, Vector3(-0.42, 0, 0), Vector3(0.36, 0, 0), 0.018, 0.018, 4, WOOD)
			_tube(st, Vector3(0.36, 0, 0), Vector3(0.5, 0, 0), 0.045, 0.0, 4, IRON)
			for a in [0.0, PI / 1.5, PI * 2.0 / 1.5]:
				var off := Vector3(0, cos(a), sin(a)) * 0.05
				_quad(st, Vector3(-0.48, 0, 0), Vector3(-0.3, 0, 0), Vector3(-0.32, 0, 0) + off, Vector3(-0.46, 0, 0) + off, FEATHER)
		"spear":
			_tube(st, Vector3(-0.5, 0, 0), Vector3(0.3, 0, 0), 0.022, 0.022, 4, WOOD)
			_tube(st, Vector3(0.3, 0, 0), Vector3(0.5, 0, 0), 0.06, 0.0, 4, IRON)
		"shell":
			_tube(st, Vector3(-0.5, 0, 0), Vector3(0.2, 0, 0), 0.16, 0.16, 8, Color(0.42, 0.42, 0.36))
			_tube(st, Vector3(-0.42, 0, 0), Vector3(-0.32, 0, 0), 0.175, 0.175, 8, Color(0.72, 0.55, 0.3))  # the copper band
			_tube(st, Vector3(0.2, 0, 0), Vector3(0.5, 0, 0), 0.16, 0.02, 8, Color(0.5, 0.5, 0.44))
		"rocket":
			_tube(st, Vector3(-0.5, 0, 0), Vector3(0.25, 0, 0), 0.07, 0.07, 6, Color(0.55, 0.56, 0.52))
			_tube(st, Vector3(0.25, 0, 0), Vector3(0.5, 0, 0), 0.07, 0.0, 6, Color(0.75, 0.2, 0.15))
			for a in [0.0, PI / 2.0, PI, PI * 1.5]:
				var off := Vector3(0, cos(a), sin(a))
				_quad(st, Vector3(-0.5, 0, 0) + off * 0.06, Vector3(-0.3, 0, 0) + off * 0.06, Vector3(-0.42, 0, 0) + off * 0.17, Vector3(-0.5, 0, 0) + off * 0.17, Color(0.4, 0.41, 0.38))
		"ball":
			_rock(st, 0.5, 0.0, Color(0.2, 0.2, 0.22), 1)
		"rock":
			_rock(st, 0.5, 0.22, Color(0.62, 0.6, 0.56), 7)
		"blob":
			_rock(st, 0.5, 0.12, Color(1, 1, 1), 3)
		"rope", "beam":
			_tube(st, Vector3(-0.5, 0, 0), Vector3(0.5, 0, 0), 0.5, 0.5, 6, Color(1, 1, 1))
		"ring":
			_torus(st, 0.5, 0.05, 24, 4, Color(1, 1, 1))
		_:
			_rock(st, 0.5, 0.0, Color(1, 1, 1), 1)
	st.generate_normals()
	var m := st.commit()
	_cache[name] = m
	return m


static func _tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, col: Color) -> void:
	st.set_color(col)
	st.add_vertex(a)
	st.add_vertex(b)
	st.add_vertex(c)


## A two-sided quad (fins, fletching).
static func _quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, col: Color) -> void:
	_tri(st, a, b, c, col)
	_tri(st, a, c, d, col)
	_tri(st, a, c, b, col)
	_tri(st, a, d, c, col)


## A faceted tube (or cone, when one radius is 0) from a to b along X, capped.
static func _tube(st: SurfaceTool, a: Vector3, b: Vector3, r0: float, r1: float, sides: int, col: Color) -> void:
	for k in sides:
		var t0 := TAU * k / sides
		var t1 := TAU * (k + 1) / sides
		var o0 := Vector3(0, cos(t0), sin(t0))
		var o1 := Vector3(0, cos(t1), sin(t1))
		var shade := col.darkened(0.06 * (k % 2))
		if r0 > 0.0:
			_tri(st, a + o0 * r0, a + o1 * r0, b + o1 * r1, shade)
			_tri(st, a + o0 * r0, b + o1 * r1, b + o0 * r1, shade)
			_tri(st, a, a + o1 * r0, a + o0 * r0, shade)
		else:
			_tri(st, a, b + o1 * r1, b + o0 * r1, shade)
		if r1 > 0.0:
			_tri(st, b, b + o0 * r1, b + o1 * r1, shade)


## A lumpy low-poly ball (an icosahedron, its corners pushed in and out by `rough`).
static func _rock(st: SurfaceTool, r: float, rough: float, col: Color, seed: int) -> void:
	var t := (1.0 + sqrt(5.0)) / 2.0
	var v := [Vector3(-1, t, 0), Vector3(1, t, 0), Vector3(-1, -t, 0), Vector3(1, -t, 0), Vector3(0, -1, t), Vector3(0, 1, t),
		Vector3(0, -1, -t), Vector3(0, 1, -t), Vector3(t, 0, -1), Vector3(t, 0, 1), Vector3(-t, 0, -1), Vector3(-t, 0, 1)]
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	for k in v.size():
		v[k] = (v[k] as Vector3).normalized() * r * (1.0 + rng.randf_range(-rough, rough))
	var f := [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
		[3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
	for k in f.size():
		var F: Array = f[k]
		_tri(st, v[F[0]], v[F[2]], v[F[1]], col.darkened(0.05 * (k % 3)))


static func _torus(st: SurfaceTool, R: float, r: float, seg: int, sides: int, col: Color) -> void:
	for i in seg:
		var a0 := TAU * i / seg
		var a1 := TAU * (i + 1) / seg
		for j in sides:
			var b0 := TAU * j / sides
			var b1 := TAU * (j + 1) / sides
			var p := func(a: float, b: float) -> Vector3:
				return Vector3(cos(a) * (R + r * cos(b)), r * sin(b), sin(a) * (R + r * cos(b)))
			_tri(st, p.call(a0, b0), p.call(a1, b0), p.call(a1, b1), col)
			_tri(st, p.call(a0, b0), p.call(a1, b1), p.call(a0, b1), col)
