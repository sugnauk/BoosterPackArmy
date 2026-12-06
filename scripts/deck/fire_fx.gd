class_name FireFX
extends RefCounted
## The battlefield's one fire, shared by every fire on it: the bonfires and cookfires, braziers and torches, burning
## ruins and houses, a tower's beacon, the title's fires and an ability's burning ground.
##
## A low-poly fire in the props' faceted style: three layered shells of flame tongues (a cool outer shell going dark
## red at the tips, an orange body, a white-hot core), two wisps tearing free off the top and a few ember sparks
## rising, all one small mesh animated wholly in its shader (shaders/fire_lowpoly.gdshader: the tongues pulse, lick
## and twist, every facet shimmers between colour bands). A second surface is a soft camera-facing glow
## (shaders/fire_glow.gdshader) in place of a light; Low has no glow (the ground's fire pools still glow on every tier).
##
## Cheap: the mesh and the materials are built once and shared; the fires of a batch are one MultiMesh (one draw for the
## flames, one for the glow), with no per-fire nodes, lights or CPU work per frame. The props bring their fires with
## them: tools/import_props3d.py turns each prop's flames into fire sites (props3d.json "flames") and Props3D.multimesh
## hangs a batch of these fires on the prop's MultiMesh. Timed fires (an ability's burning ground) come from a Pool
## that plays on the sim's clock, like the ability effects.

const WIDEN := 1.25  # a site's radius is its flame cards' half-width: the shells stand a little wider
const TALLER := 1.15  # and they reach a little higher than the cards did

static var _meshes := {}  # [low, timed] -> ArrayMesh
static var _mats := {}  # "fire"/"glow" (+ "_t" timed) -> ShaderMaterial


## The fire mesh with its materials: surface 0 the flames, wisps and sparks; surface 1 the glow (not on Low).
static func mesh(low := false, timed := false) -> ArrayMesh:
	var key := [low, timed]
	if not _meshes.has(key):
		var m := _build(not low)
		m.surface_set_material(0, material(false, timed))
		if not low:
			m.surface_set_material(1, material(true, timed))
		_meshes[key] = m
	return _meshes[key]


static func low() -> bool:
	return Gfx.level() == Gfx.LOW


## The shared materials (timed ones play on a clock set with set_now).
static func material(glow: bool, timed := false) -> ShaderMaterial:
	var key := ("glow" if glow else "fire") + ("_t" if timed else "")
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/fire_glow.gdshader" if glow else "res://shaders/fire_lowpoly.gdshader")
		m.set_shader_parameter("timed", timed)
		_mats[key] = m
	return _mats[key]


## The glow by the time of day (the fires light the night more than the day): 0..1.
static func set_glow(k: float) -> void:
	material(true).set_shader_parameter("strength", k)
	material(true, true).set_shader_parameter("strength", k)


## The colours of every fire: a stage's mood (battlefields.json "fire") reddens the outer flames and the glow by k;
## k = 0 puts back the usual colours.
static func set_tint(fire: Color, k := 0.5) -> void:
	for timed in [false, true]:
		material(false, timed).set_shader_parameter("cool", Color(0.88, 0.17, 0.02).lerp(fire, k))
		material(true, timed).set_shader_parameter("col", Color(1.0, 0.5, 0.16).lerp(fire, k * 1.2))


## A fire's instance transform: standing at `base` (its foot), `h` tall and `r` across (radius).
static func site_xform(base: Vector3, r: float, h: float) -> Transform3D:
	var w := maxf(r * WIDEN, h * 0.2) * 2.0
	return Transform3D(Basis().scaled(Vector3(w, h * TALLER, w)), base)


## The fires a prop brings (props3d.json "flames"), placed by its instances: [Transform3D, phase] each.
static func prop_sites(kind: String, items: Array) -> Array:
	var sites: Array = Props3D.info(kind).get("flames", [])
	var out: Array = []
	if sites.is_empty():
		return out
	for i in items.size():
		var it: Array = items[i]
		var tr: Transform3D = it[0]
		var ph := float((it[1] as Color).a)
		for j in sites.size():
			var S: Array = sites[j]
			out.append([tr * site_xform(Vector3(float(S[0]), float(S[1]), float(S[2])), float(S[3]), float(S[4])),
				fmod(ph + j * 0.37, 1.0)])
	return out


## A batch of lasting fires: items [Transform3D (from site_xform, maybe moved by a prop's), phase 0..1, heat (1)].
static func batch(items: Array) -> MultiMeshInstance3D:
	if items.is_empty():
		return null
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.use_colors = true  # (white: the Compatibility renderer multiplies the vertex colour, which carries data, by it)
	mm.mesh = mesh(low())
	mm.instance_count = items.size()
	for i in items.size():
		var it: Array = items[i]
		mm.set_instance_transform(i, it[0])
		mm.set_instance_color(i, Color.WHITE)
		mm.set_instance_custom_data(i, Color(float(it[1]), float(it[2]) if it.size() > 2 else 1.0, 0.0, 0.0))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.name = "fires"
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


## Timed fires on a clock (an ability's burning ground): a capped ring of instances, each written once and played back
## by the shader (it grows in at its birth and dies down by its end).
class Pool:
	var mm: MultiMesh
	var mi: MultiMeshInstance3D
	var next := 0
	var used := 0
	var cap := 0

	func _init(parent: Node, cap_: int) -> void:
		cap = cap_
		mm = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.use_colors = true  # (white: see batch)
		mm.mesh = FireFX.mesh(FireFX.low(), true)
		mm.instance_count = cap
		mm.visible_instance_count = 0
		mm.custom_aabb = AABB(Vector3(-200, -20, -200), Vector3(400, 120, 400))
		mi = MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.name = "timed_fires"
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.custom_aabb = mm.custom_aabb
		parent.add_child(mi)

	## A fire standing at p (its foot), r across and h tall, from `birth` to `death` on the clock.
	func add(p: Vector3, r: float, h: float, birth: float, death: float, phase: float) -> void:
		var k := next
		next = (k + 1) % cap
		used = maxi(used, k + 1)
		mm.visible_instance_count = used
		mm.set_instance_transform(k, FireFX.site_xform(p, r / FireFX.WIDEN, h))
		mm.set_instance_custom_data(k, Color(phase, 1.0, birth, death))
		mm.set_instance_color(k, Color.WHITE)

	func set_now(t: float) -> void:
		FireFX.material(false, true).set_shader_parameter("now", t)
		FireFX.material(true, true).set_shader_parameter("now", t)


# ------------------------------------------------------------------ the mesh
# Per vertex (see the shader): UV (part, height in the fire), UV2 (tongue seed, face seed), COLOR (centre x, z of a
# wisp or a spark, mapped to 0..1; its loop speed; the face's height in its tongue).
static var _v := PackedVector3Array()
static var _uv := PackedVector2Array()
static var _uv2 := PackedVector2Array()
static var _col := PackedColorArray()
static var _rng := RandomNumberGenerator.new()


static func _tri(a: Vector3, b: Vector3, c: Vector3, part: float, seed: float, fh: float, ctr := Vector3(0.5, 0.5, 0.0)) -> void:
	var fs := _rng.randf()
	for p in [a, b, c]:
		_v.append(p)
		_uv.append(Vector2(part, clampf((p as Vector3).y, 0.0, 1.0)))
		_uv2.append(Vector2(seed, fs))
		_col.append(Color(ctr.x, ctr.y, ctr.z, fh))


## One flame tongue: a faceted spindle (a ring of `sides` at the foot, a wider one low down, a narrow one high up, a
## leaning tip), each ring turned a little against the last.
static func _tongue(part: float, c: Vector2, r: float, h: float, lean: Vector2, sides := 5) -> void:
	var seed := _rng.randf()
	var rings := [[0.0, 0.8], [0.26, 1.0], [0.6, 0.6]]
	var pts: Array = []
	var rot := _rng.randf() * TAU
	for R in rings:
		var ring: Array = []
		var y := float(R[0]) * h
		for i in sides:
			var a := rot + TAU * i / sides + _rng.randf_range(-0.25, 0.25)
			var rr := r * float(R[1]) * _rng.randf_range(0.85, 1.12)
			var o := c + lean * float(R[0]) * h
			ring.append(Vector3(o.x + cos(a) * rr, y, o.y + sin(a) * rr))
		pts.append(ring)
		rot += PI / sides
	var tipp := Vector3(c.x + lean.x * h, h, c.y + lean.y * h)
	for k in 2:
		var lo: Array = pts[k]
		var hi: Array = pts[k + 1]
		var f0 := float(rings[k][0])
		var f1 := float(rings[k + 1][0])
		for i in sides:
			var j := (i + 1) % sides
			_tri(lo[i], lo[j], hi[i], part, seed, f0 + (f1 - f0) * 0.33)
			_tri(lo[j], hi[j], hi[i], part, seed, f0 + (f1 - f0) * 0.67)
	var top: Array = pts[2]
	for i in sides:
		_tri(top[i], top[(i + 1) % sides], tipp, part, seed, 0.86)


## A small faceted lump (a wisp: a stretched diamond; a spark: an octahedron) round centre c.
static func _lump(part: float, c: Vector3, r: float, tall: float, spd: float) -> void:
	var seed := _rng.randf()
	var ctr := Vector3(c.x * 0.5 + 0.5, c.z * 0.5 + 0.5, spd)
	var a := _rng.randf() * TAU
	var e := [Vector3(cos(a), 0, sin(a)) * r, Vector3(-sin(a), 0, cos(a)) * r]
	var up := Vector3(0, r * tall, 0)
	var ring := [c + e[0], c + e[1], c - e[0], c - e[1]]
	for i in 4:
		var p: Vector3 = ring[i]
		var q: Vector3 = ring[(i + 1) % 4]
		_tri(p, q, c + up, part, seed, 0.5, ctr)
		_tri(q, p, c - up * 0.6, part, seed, 0.5, ctr)


static func _build(glow: bool) -> ArrayMesh:
	_v = PackedVector3Array()
	_uv = PackedVector2Array()
	_uv2 = PackedVector2Array()
	_col = PackedColorArray()
	_rng.seed = 1931
	# the outer shell: a tall tongue in the middle and a ring of shorter ones leaning out
	_tongue(0.0, Vector2.ZERO, 0.3, 1.0, Vector2(0.02, -0.03))
	for i in 6:
		var a := TAU * i / 6.0 + _rng.randf_range(-0.3, 0.3)
		var d := Vector2(cos(a), sin(a))
		_tongue(0.0, d * 0.26, 0.2, _rng.randf_range(0.45, 0.78), d * 0.16)
	# the body: orange tongues between them, a little inside
	for i in 4:
		var a := TAU * (i + 0.5) / 4.0 + _rng.randf_range(-0.3, 0.3)
		var d := Vector2(cos(a), sin(a))
		_tongue(1.0, d * 0.22, 0.2, _rng.randf_range(0.5, 0.72), d * 0.1)
	# the core: white-hot, low and wide, showing through at the foot
	for i in 3:
		var a := TAU * i / 3.0
		_tongue(2.0, Vector2(cos(a), sin(a)) * 0.16, 0.2, _rng.randf_range(0.3, 0.42), Vector2(cos(a), sin(a)) * 0.05, 4)
	# wisps tearing free off the top
	for i in 2:
		var a := _rng.randf() * TAU
		_lump(3.0, Vector3(cos(a) * 0.12, 0.6, sin(a) * 0.12), 0.07, 2.2, _rng.randf_range(0.6, 0.9))
	# ember sparks
	for i in 6:
		var a := TAU * i / 6.0 + _rng.randf_range(-0.4, 0.4)
		_lump(4.0, Vector3(cos(a) * 0.22, 0.4, sin(a) * 0.22), 0.035, 1.0, _rng.randf_range(0.05, 0.3))
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = _v
	arr[Mesh.ARRAY_TEX_UV] = _uv
	arr[Mesh.ARRAY_TEX_UV2] = _uv2
	arr[Mesh.ARRAY_COLOR] = _col
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	if glow:
		var q := []
		q.resize(Mesh.ARRAY_MAX)
		q[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(0, 0.4, 0), Vector3(0, 0.4, 0), Vector3(0, 0.4, 0), Vector3(0, 0.4, 0)])
		q[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)])
		q[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, q)
	# (the shader lifts the sparks and the wisps well above the flames, and the glow is wider than the fire)
	m.custom_aabb = AABB(Vector3(-1.4, -0.2, -1.4), Vector3(2.8, 3.4, 2.8))
	_v = PackedVector3Array()
	_uv = PackedVector2Array()
	_uv2 = PackedVector2Array()
	_col = PackedColorArray()
	return m


## Triangles in one fire (the cost readout).
static func tris() -> int:
	return mesh(false).surface_get_array_len(0) / 3
