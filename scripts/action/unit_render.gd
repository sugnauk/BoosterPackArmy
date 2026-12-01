class_name UnitRender
extends Node2D
## Draws every unit of a BattleSim with one MultiMeshInstance2D per sprite strip (plus one for contact
## shadows), so hundreds of soldiers cost a handful of draw calls. Ground is foreshortened: y * FLAT.

const FLAT := 0.75
const STRIDE := 16  # floats per instance: transform2d (8) + color (4) + custom (4)

var sim: BattleSim
var mmis: Array[MultiMeshInstance2D] = []
var caps: Array[int] = []
var shadow_mmi: MultiMeshInstance2D
var shadow_cap := 0
var gen_frame := -1  # controller override for the general (block/dodge frames)
var _t := 0.0
static var _shader: Shader


func setup(sim_: BattleSim) -> void:
	sim = sim_
	if _shader == null:
		_shader = load("res://shaders/unit_mm.gdshader")
	shadow_mmi = MultiMeshInstance2D.new()
	shadow_mmi.texture = UIKit.tex("res://assets/gen/fx/shadow.png")
	shadow_mmi.multimesh = _make_mm(_quad(Vector2(12, 6), true))
	shadow_mmi.self_modulate = Color(1, 1, 1, 0.55)
	add_child(shadow_mmi)


static func _quad(sz: Vector2, centered: bool) -> ArrayMesh:
	var v := PackedVector2Array()
	if centered:
		v = PackedVector2Array([Vector2(-sz.x / 2, -sz.y / 2), Vector2(sz.x / 2, -sz.y / 2), Vector2(sz.x / 2, sz.y / 2), Vector2(-sz.x / 2, sz.y / 2)])
	else:
		v = PackedVector2Array([Vector2(-sz.x / 2, -sz.y), Vector2(sz.x / 2, -sz.y), Vector2(sz.x / 2, 0), Vector2(-sz.x / 2, 0)])
	var uv := PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	var idx := PackedInt32Array([0, 1, 2, 0, 2, 3])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, Mesh.ARRAY_FLAG_USE_2D_VERTICES)
	return m


static func _make_mm(mesh: Mesh) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_2D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = 0
	# units move across the whole map: never let the renderer cull the batch by a stale bounding box
	mm.custom_aabb = AABB(Vector3(-512, -512, -1), Vector3(8192, 8192, 2))
	return mm


func _ensure_sheets() -> void:
	while mmis.size() < sim.sheets.size():
		var k := mmis.size()
		var path: String = sim.sheets[k]
		var size: int = sim.sheet_size[k]
		var tex: Texture2D = UIKit.lit_tex(path)
		var frames := int(round(float(tex.get_width()) / size))
		var mi := MultiMeshInstance2D.new()
		mi.texture = tex
		mi.multimesh = _make_mm(_quad(Vector2(size, size), false))
		var mat := ShaderMaterial.new()
		mat.shader = _shader
		mat.set_shader_parameter("frames", float(frames))
		mi.material = mat
		mi.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		# big creatures and the general draw above the rank and file
		mi.z_index = 1 if size >= 24 else 0
		add_child(mi)
		mmis.append(mi)
		caps.append(0)


func _process(delta: float) -> void:
	if sim == null:
		return
	_t += delta
	_ensure_sheets()
	var ns := mmis.size()
	var n := sim.n
	# counting sort of visible units by sheet
	var counts := PackedInt32Array()
	counts.resize(ns + 1)
	var vis := PackedByteArray()
	vis.resize(n)
	var total := 0
	for i in n:
		if _visible(i):
			vis[i] = 1
			counts[sim.sheet[i]] += 1
			total += 1
	var start := PackedInt32Array()
	start.resize(ns + 1)
	for k in ns:
		start[k + 1] = start[k] + counts[k]
	var order := PackedInt32Array()
	order.resize(total)
	var cur := start.duplicate()
	for i in n:
		if vis[i] == 1:
			var k: int = sim.sheet[i]
			order[cur[k]] = i
			cur[k] += 1
	if total > shadow_cap:
		shadow_cap = total + 64
		shadow_mmi.multimesh.instance_count = shadow_cap
	var sb := PackedFloat32Array()
	sb.resize(shadow_cap * STRIDE)
	var sc := 0
	for k in ns:
		var need := counts[k]
		if need > caps[k]:
			caps[k] = maxi(need + 32, caps[k] * 2)
			mmis[k].multimesh.instance_count = caps[k]
		mmis[k].multimesh.visible_instance_count = need
		if need == 0:
			continue
		var b := PackedFloat32Array()
		b.resize(caps[k] * STRIDE)
		var ss: float = sim.sheet_size[k] / 16.0
		for q in need:
			var i := order[start[k] + q]
			var o := q * STRIDE
			var p := sim.pos[i]
			var s: float = sim.scl[i]
			var rx := roundf(p.x)
			var ry := roundf(p.y * FLAT)
			var col: Color = sim.tint[i]
			var al := sim.alive[i] == 1
			if not al:
				if sim.flags[i] & BattleSim.F_REASM:
					col = Color(0.8, 0.6, 0.5, 0.8)
				elif sim.flags[i] & BattleSim.F_RISE:
					col.a *= 0.7
				else:
					col.a *= clampf(2.5 - sim.dead_t[i], 0.0, 1.0)
			b[o] = s
			b[o + 3] = rx
			b[o + 5] = s
			b[o + 7] = ry
			b[o + 8] = col.r
			b[o + 9] = col.g
			b[o + 10] = col.b
			b[o + 11] = col.a
			b[o + 12] = float(_frame(i))
			b[o + 13] = sim.face[i]
			b[o + 14] = 0.7 if sim.hurt[i] > 0.07 else 0.0
			var so := sc * STRIDE
			sc += 1
			var sh := s * ss
			sb[so] = sh
			sb[so + 3] = rx
			sb[so + 5] = sh
			sb[so + 7] = ry
			sb[so + 8] = 1.0
			sb[so + 9] = 1.0
			sb[so + 10] = 1.0
			sb[so + 11] = 1.0 if al else 0.0
		mmis[k].multimesh.buffer = b
	shadow_mmi.multimesh.visible_instance_count = total
	if shadow_cap > 0:
		shadow_mmi.multimesh.buffer = sb


func _visible(i: int) -> bool:
	if sim.alive[i] == 1:
		return true
	if sim.flags[i] & BattleSim.F_GONE:
		return false
	return sim.dead_t[i] < 2.5 or (sim.flags[i] & (BattleSim.F_REASM | BattleSim.F_RISE)) != 0


func _frame(i: int) -> int:
	if sim.alive[i] == 0:
		return 7
	if i == 0 and gen_frame >= 0:
		return gen_frame
	if sim.hurt[i] > 0.0:
		return 6
	if sim.atk[i] > 0.0:
		return 4 if sim.atk[i] > 0.15 else 5
	var ph := int((_t + i * 0.37) * (7.0 if sim.vel[i].length_squared() > 64.0 else 2.2)) % 2
	if sim.vel[i].length_squared() > 64.0:
		return 2 + ph
	return ph
