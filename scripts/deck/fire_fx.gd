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
##
## The short-lived fire is the same fire: a burst Pool's flames (a flamethrower's jet, an explosion's fireball, a fire
## pot's splash) bloom, fly along their heading, rise, cool toward dark red and burn out, all in the shader from their
## birth and death on the sim's clock (written once each, no CPU per frame). They and the burning men (a Live batch,
## rewritten each frame from the men who burn) use the lite fire, about half the triangles. The fire-night embers
## (WeatherFx) are the fire's own faceted sparks (spark_mesh).

const WIDEN := 1.25  # a site's radius is its flame cards' half-width: the shells stand a little wider
const TALLER := 1.15  # and they reach a little higher than the cards did

const LASTING := 0
const TIMED := 1
const BURST := 2

static var _meshes := {}  # [low, kind, lite] -> ArrayMesh
static var _mats := {}  # "fire"/"glow" + kind -> ShaderMaterial
static var _spark: ArrayMesh


## The fire mesh with its materials: surface 0 the flames, wisps and sparks; surface 1 the glow (not on Low). timed:
## true/false (TIMED/LASTING) or a kind (LASTING, TIMED, BURST); lite: about half the triangles.
static func mesh(low := false, timed: Variant = false, lite := false) -> ArrayMesh:
	var kind := _kind(timed)
	var key := [low, kind, lite]
	if not _meshes.has(key):
		var m := _build(not low, lite)
		m.surface_set_material(0, material(false, kind))
		if not low:
			m.surface_set_material(1, material(true, kind))
		_meshes[key] = m
	return _meshes[key]


static func _kind(timed: Variant) -> int:
	if typeof(timed) == TYPE_BOOL:
		return TIMED if timed else LASTING
	return int(timed)


static func low() -> bool:
	return Gfx.level() == Gfx.LOW


## The shared materials (timed and burst ones play on a clock set with set_now).
static func material(glow: bool, timed: Variant = false) -> ShaderMaterial:
	var kind := _kind(timed)
	var key := ("glow" if glow else "fire") + str(kind)
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/fire_glow.gdshader" if glow else "res://shaders/fire_lowpoly.gdshader")
		m.set_shader_parameter("timed", kind != LASTING)
		m.set_shader_parameter("burst", kind == BURST)
		_mats[key] = m
	return _mats[key]


## The glow by the time of day (the fires light the night more than the day): 0..1.
static func set_glow(k: float) -> void:
	for kind in [LASTING, TIMED, BURST]:
		material(true, kind).set_shader_parameter("strength", k)


## The colours of every fire: a stage's mood (battlefields.json "fire") reddens the outer flames and the glow by k;
## k = 0 puts back the usual colours.
static func set_tint(fire: Color, k := 0.5) -> void:
	for kind in [LASTING, TIMED, BURST]:
		material(false, kind).set_shader_parameter("cool", Color(0.88, 0.17, 0.02).lerp(fire, k))
		material(true, kind).set_shader_parameter("col", Color(1.0, 0.5, 0.16).lerp(fire, k * 1.2))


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
## by the shader (it grows in at its birth and dies down by its end). A burst pool (burst = true) holds short-lived
## flames instead (add_burst): lite fires that bloom, fly, rise and burn out.
class Pool:
	var mm: MultiMesh
	var mi: MultiMeshInstance3D
	var next := 0
	var used := 0
	var cap := 0
	var kind := FireFX.TIMED

	func _init(parent: Node, cap_: int, burst := false) -> void:
		cap = cap_
		kind = FireFX.BURST if burst else FireFX.TIMED
		mm = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.use_colors = true  # (white: see batch)
		mm.mesh = FireFX.mesh(FireFX.low(), kind, burst)
		mm.instance_count = cap
		mm.visible_instance_count = 0
		mm.custom_aabb = AABB(Vector3(-200, -20, -200), Vector3(400, 120, 400))
		mi = MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.name = "burst_fires" if burst else "timed_fires"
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

	## A short-lived flame (a burst pool): its foot at p, r across and h tall at its fullest, alive from `birth` to
	## `death`; over its life it flies `travel` world units along the ground heading `dir` (easing out) and rises by
	## `rise` of its height, blooming in, cooling toward dark red and burning out.
	func add_burst(p: Vector3, r: float, h: float, birth: float, death: float, phase: float, dir := Vector2.ZERO, travel := 0.0, rise := 0.5) -> void:
		var k := next
		next = (k + 1) % cap
		used = maxi(used, k + 1)
		mm.visible_instance_count = used
		var w := r * 2.0
		var yaw := atan2(-dir.y, dir.x) if dir != Vector2.ZERO else 0.0
		# (local +x along the heading: the shader moves it by travel along +x and rise along +y, in its own units)
		var b := Basis(Vector3.UP, yaw) * Basis.from_scale(Vector3(w, h, w))
		mm.set_instance_transform(k, Transform3D(b, p))
		# custom: (rise in whole eighths + the phase, travel, birth, death)
		mm.set_instance_custom_data(k, Color(floor(clampf(rise, 0.0, 3.0) * 8.0) + fposmod(phase, 0.99), travel / maxf(w, 0.01), birth, death))
		mm.set_instance_color(k, Color.WHITE)

	func set_now(t: float) -> void:
		FireFX.material(false, kind).set_shader_parameter("now", t)
		FireFX.material(true, kind).set_shader_parameter("now", t)


## Fires that follow something (men on fire): a capped batch of lite fires rewritten each frame between begin() and
## end() (one buffer upload a frame while any burn, nothing otherwise).
class Live:
	var mm: MultiMesh
	var mi: MultiMeshInstance3D
	var cap := 0
	var n := 0
	var _n_prev := 0
	var buf := PackedFloat32Array()

	func _init(parent: Node, cap_: int) -> void:
		cap = cap_
		mm = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.use_colors = true  # (white: see batch)
		mm.mesh = FireFX.mesh(FireFX.low(), FireFX.LASTING, true)
		mm.instance_count = cap
		mm.visible_instance_count = 0
		mm.custom_aabb = AABB(Vector3(-200, -20, -200), Vector3(400, 120, 400))
		buf.resize(cap * 20)
		mi = MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.name = "live_fires"
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.custom_aabb = mm.custom_aabb
		mi.visible = false
		parent.add_child(mi)

	func begin() -> void:
		n = 0

	## A fire standing at base, r across and h tall, at its own flicker phase (0..1).
	func put(base: Vector3, r: float, h: float, phase: float) -> void:
		if n >= cap:
			return
		var o := n * 20
		n += 1
		var w := r * 2.0
		# (rows of the transform: diag(w, h, w), origin base; colour white; custom (phase, heat))
		buf[o] = w
		buf[o + 1] = 0.0
		buf[o + 2] = 0.0
		buf[o + 3] = base.x
		buf[o + 4] = 0.0
		buf[o + 5] = h
		buf[o + 6] = 0.0
		buf[o + 7] = base.y
		buf[o + 8] = 0.0
		buf[o + 9] = 0.0
		buf[o + 10] = w
		buf[o + 11] = base.z
		buf[o + 12] = 1.0
		buf[o + 13] = 1.0
		buf[o + 14] = 1.0
		buf[o + 15] = 1.0
		buf[o + 16] = phase
		buf[o + 17] = 0.8
		buf[o + 18] = 0.0
		buf[o + 19] = 0.0

	func end() -> void:
		if n == 0 and _n_prev == 0:
			return
		_n_prev = n
		mi.visible = n > 0
		mm.visible_instance_count = n
		if n > 0:
			RenderingServer.multimesh_set_buffer(mm.get_rid(), buf)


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


## The fire's mesh. lite: four-sided tongues, four round the middle, two in the body and two in the core, one wisp and
## three sparks (about half the triangles: for the short-lived and the following fires, many at a time and small).
static func _build(glow: bool, lite := false) -> ArrayMesh:
	_v = PackedVector3Array()
	_uv = PackedVector2Array()
	_uv2 = PackedVector2Array()
	_col = PackedColorArray()
	_rng.seed = 1931
	var sides := 4 if lite else 5
	var wide := 1.2 if lite else 1.0  # (fewer tongues, each a little fatter, to fill the same fire)
	# the outer shell: a tall tongue in the middle and a ring of shorter ones leaning out
	_tongue(0.0, Vector2.ZERO, 0.3, 1.0, Vector2(0.02, -0.03), sides)
	var ring := 4 if lite else 6
	for i in ring:
		var a := TAU * i / float(ring) + _rng.randf_range(-0.3, 0.3)
		var d := Vector2(cos(a), sin(a))
		_tongue(0.0, d * 0.26, 0.2 * wide, _rng.randf_range(0.45, 0.78), d * 0.16, sides)
	# the body: orange tongues between them, a little inside
	var body := 2 if lite else 4
	for i in body:
		var a := TAU * (i + 0.5) / float(body) + _rng.randf_range(-0.3, 0.3)
		var d := Vector2(cos(a), sin(a))
		_tongue(1.0, d * 0.22 / wide, 0.2 * wide, _rng.randf_range(0.5, 0.72), d * 0.1, sides)
	# the core: white-hot, low and wide, showing through at the foot
	var core := 2 if lite else 3
	for i in core:
		var a := TAU * i / float(core)
		_tongue(2.0, Vector2(cos(a), sin(a)) * 0.16, 0.2, _rng.randf_range(0.3, 0.42), Vector2(cos(a), sin(a)) * 0.05, 4)
	# wisps tearing free off the top
	for i in (1 if lite else 2):
		var a := _rng.randf() * TAU
		_lump(3.0, Vector3(cos(a) * 0.12, 0.6, sin(a) * 0.12), 0.07, 2.2, _rng.randf_range(0.6, 0.9))
	# ember sparks
	var ns := 3 if lite else 6
	for i in ns:
		var a := TAU * i / float(ns) + _rng.randf_range(-0.4, 0.4)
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


## Triangles in one fire (the cost readout; lite: a burst's or a burning man's).
static func tris(lite := false) -> int:
	return mesh(false, false, lite).surface_get_array_len(0) / 3


## One of the fire's ember sparks on its own (the fire-night embers: shaders/fx_weather.gdshaderinc style 6): a faceted
## diamond 1 across and 1.3 tall, its point up; UV.x carries each face's seed (its shade, flat per facet).
static func spark_mesh() -> ArrayMesh:
	if _spark:
		return _spark
	var r := RandomNumberGenerator.new()
	r.seed = 77
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var ring := [Vector3(0.5, 0, 0), Vector3(0, 0, 0.5), Vector3(-0.5, 0, 0), Vector3(0, 0, -0.5)]
	for i in 4:
		var a: Vector3 = ring[i]
		var b: Vector3 = ring[(i + 1) % 4]
		for tip in [Vector3(0, 0.8, 0), Vector3(0, -0.5, 0)]:
			var fs := r.randf()
			var tri: Array = [a, b, tip] if tip.y > 0.0 else [b, a, tip]
			for p in tri:
				v.append(p)
				uv.append(Vector2(fs, 0.0))
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	_spark = ArrayMesh.new()
	_spark.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return _spark
