class_name UnitRender3D
extends Node3D
## The battle's units in the 3D battlefield: the same choices as UnitRender (who is visible, frames, falls, corpses),
## written into one MultiMeshInstance3D per sprite strip with the billboard shader, plus flat contact shadows.
## 1 world unit = 16 sim px (DeckField.U); sim (x, y) -> world (x / 16, lift, y / 16).

const U := 16.0
const STRIDE := 20  # transform3d (12) + color (4) + custom (4)

var sim: BattleSim
var core := UnitRender.new()  # the shared logic (never added to the tree)
var mmis: Array[MultiMeshInstance3D] = []
var caps: Array[int] = []
var shadow_mmi: MultiMeshInstance3D
var shadow_cap := 0
# which side each soldier is on: a ring on the ground under them (yours, yours inside the king's aura, enemy)
var ring_mmi: MultiMeshInstance3D
var ring_cap := 0
var side_cols := [Color(0.35, 0.65, 1.0, 0.85), Color(0.95, 0.25, 0.2, 0.8), Color(1.0, 0.82, 0.3, 0.95)]
static var _shader: Shader
static var _quad_mesh: ArrayMesh
static var _flat_mesh: ArrayMesh

var corpses: Array:
	get:
		return core.corpses
var landed: Array:
	get:
		return core.landed
var flung: Array:
	get:
		return core.flung
var gen_frame: int:
	get:
		return core.gen_frame
	set(v):
		core.gen_frame = v


func setup(sim_: BattleSim) -> void:
	sim = sim_
	core.sim = sim_
	if _shader == null:
		_shader = load("res://shaders/unit_billboard.gdshader")
	shadow_mmi = MultiMeshInstance3D.new()
	shadow_mmi.multimesh = _make_mm(flat_quad(), true)
	var sm := StandardMaterial3D.new()
	sm.albedo_texture = UIKit.tex("res://assets/gen/fx/shadow.png")
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sm.vertex_color_use_as_albedo = true
	sm.albedo_color = Color(1, 1, 1, 0.55)
	shadow_mmi.material_override = sm
	shadow_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(shadow_mmi)
	ring_mmi = MultiMeshInstance3D.new()
	ring_mmi.multimesh = _make_mm(flat_quad(), true)
	var rm := ShaderMaterial.new()
	rm.shader = load("res://shaders/team_ring.gdshader")
	ring_mmi.material_override = rm
	ring_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ring_mmi)


func set_fall(i: int, from: Vector2) -> void:
	core.set_fall(i, from)


func clear_corpses() -> void:
	core.clear_corpses()


## A 1x1 quad standing on its feet (x -0.5..0.5, y 0..1), for billboards.
static func quad() -> ArrayMesh:
	if _quad_mesh == null:
		_quad_mesh = _mesh(PackedVector3Array([Vector3(-0.5, 1, 0), Vector3(0.5, 1, 0), Vector3(0.5, 0, 0), Vector3(-0.5, 0, 0)]))
	return _quad_mesh


## A 1x1 quad lying on the ground (centred), for contact shadows.
static func flat_quad() -> ArrayMesh:
	if _flat_mesh == null:
		_flat_mesh = _mesh(PackedVector3Array([Vector3(-0.5, 0, -0.5), Vector3(0.5, 0, -0.5), Vector3(0.5, 0, 0.5), Vector3(-0.5, 0, 0.5)]))
	return _flat_mesh


static func _mesh(v: PackedVector3Array) -> ArrayMesh:
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.BACK, Vector3.BACK, Vector3.BACK, Vector3.BACK])
	arr[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	arr[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


static func _make_mm(mesh: Mesh, colors := true) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = colors
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = 0
	mm.custom_aabb = AABB(Vector3(-64, -16, -64), Vector3(512, 64, 512))
	return mm


## A billboard material for a sprite strip of `frames` frames.
static func billboard_material(tex: Texture2D, frames: int) -> ShaderMaterial:
	if _shader == null:
		_shader = load("res://shaders/unit_billboard.gdshader")
	var mat := ShaderMaterial.new()
	mat.shader = _shader
	mat.set_shader_parameter("tex", tex)
	mat.set_shader_parameter("frames", float(frames))
	return mat


func _ensure_sheets() -> void:
	while mmis.size() < sim.sheets.size():
		var k := mmis.size()
		var path: String = sim.sheets[k]
		var size: int = sim.sheet_size[k]
		var tex: Texture2D = UIKit.tex(path)
		var frames := int(round(float(tex.get_width()) / size))
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = _make_mm(quad())
		mi.material_override = billboard_material(tex, frames)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if UIKit.lights_on() else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		mmis.append(mi)
		caps.append(0)


func _process(delta: float) -> void:
	if sim == null:
		return
	_ensure_sheets()
	var C := core.collect(delta)
	var L: PackedFloat32Array = C["items"]
	var order: PackedInt32Array = C["order"]
	var start: PackedInt32Array = C["start"]
	var counts: PackedInt32Array = C["counts"]
	var IT := UnitRender.IT
	var ns := mmis.size()
	var total := L.size() / IT
	if total > shadow_cap:
		shadow_cap = total + 64
		shadow_mmi.multimesh.instance_count = shadow_cap
	var sb := PackedFloat32Array()
	sb.resize(shadow_cap * STRIDE)
	var sc := 0
	if total > ring_cap:
		ring_cap = total + 64
		ring_mmi.multimesh.instance_count = ring_cap
	var rb := PackedFloat32Array()
	rb.resize(ring_cap * STRIDE)
	var rc := 0
	for k in ns:
		var need := counts[k] if k < counts.size() else 0
		if need > caps[k]:
			caps[k] = maxi(need + 32, caps[k] * 2)
			mmis[k].multimesh.instance_count = caps[k]
		mmis[k].multimesh.visible_instance_count = need
		if need == 0:
			continue
		var b := PackedFloat32Array()
		b.resize(caps[k] * STRIDE)
		var wsz: float = float(sim.sheet_world[k] if k < sim.sheet_world.size() else sim.sheet_size[k]) / U  # frame size in world units
		for q in need:
			var a := order[start[k] + q] * IT
			var o := q * STRIDE
			var x := L[a] / U
			var z := L[a + 1] / U
			# basis = diag(width, height, 1); origin at the feet
			b[o] = L[a + 4] * wsz
			b[o + 3] = x
			b[o + 5] = L[a + 5] * wsz
			b[o + 7] = L[a + 2] / U
			b[o + 10] = 1.0
			b[o + 11] = z
			b[o + 12] = L[a + 6]
			b[o + 13] = L[a + 7]
			b[o + 14] = L[a + 8]
			b[o + 15] = L[a + 9]
			b[o + 16] = L[a + 10]
			b[o + 17] = L[a + 11]
			b[o + 18] = L[a + 12]
			# bodies on the ground (corpses, and the last beat of a fall: frame 7, no contact shadow) lie flat
			b[o + 19] = 10.0 if (L[a + 10] == 7.0 and L[a + 13] == 0.0) else L[a + 3]
			var side := int(L[a + 15])
			if side >= 0:
				var ro := rc * STRIDE
				rc += 1
				var rs := L[a + 4] * wsz * 0.7
				var col: Color = side_cols[side if side < 2 else 2]
				rb[ro] = rs
				rb[ro + 3] = x
				rb[ro + 5] = 1.0
				rb[ro + 7] = 0.03
				rb[ro + 10] = rs
				rb[ro + 11] = z
				rb[ro + 12] = col.r
				rb[ro + 13] = col.g
				rb[ro + 14] = col.b
				rb[ro + 15] = col.a
			if L[a + 13] > 0.0:
				var so := sc * STRIDE
				sc += 1
				var sh := L[a + 4] * wsz * 0.8
				sb[so] = sh
				sb[so + 3] = x
				sb[so + 5] = 1.0
				sb[so + 7] = 0.02
				sb[so + 10] = sh * 0.45
				sb[so + 11] = z
				sb[so + 12] = 1.0
				sb[so + 13] = 1.0
				sb[so + 14] = 1.0
				sb[so + 15] = 1.0
		mmis[k].multimesh.buffer = b
	ring_mmi.multimesh.visible_instance_count = rc
	if ring_cap > 0:
		ring_mmi.multimesh.buffer = rb
	shadow_mmi.multimesh.visible_instance_count = sc
	if shadow_cap > 0:
		shadow_mmi.multimesh.buffer = sb


func _exit_tree() -> void:
	if is_instance_valid(core):
		core.free()
