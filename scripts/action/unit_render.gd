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


## The fall: how long a body takes to topple, and the corpses it leaves (drawn from copies, so a recycled enemy slot
## never drags its body along). Your dead stay for the wave; enemy dead fade after a while.
const FALL_T := 0.55
const CORPSE_CAP := 500
var falls := {}  # unit index -> {"dir": Vector2 (sim space, away from the killer), "done": bool}
var corpses: Array = []  # {k: sheet, p: Vector2 (screen), col: Color, face, s, t, life}


## Where the killing blow came from (set by the field from the sim's death and kill events).
func set_fall(i: int, from: Vector2) -> void:
	var d := sim.pos[i] - from
	if d.length_squared() < 0.01:
		d = Vector2(-sim.face[i], 0.0)
	falls[i] = {"dir": d.normalized(), "done": false}


func clear_corpses() -> void:
	corpses.clear()
	falls.clear()


func _update_falls(delta: float) -> void:
	for i in falls.keys():
		if i >= sim.n or sim.alive[i] == 1:
			falls.erase(i)
			continue
		var F: Dictionary = falls[i]
		if not F["done"] and sim.dead_t[i] >= FALL_T:
			F["done"] = true
			if sim.flags[i] & (BattleSim.F_REASM | BattleSim.F_RISE | BattleSim.F_GONE):
				continue
			var mine: bool = sim.team[i] == 0
			var col: Color = sim.tint[i]
			col = Color(col.r * 0.72, col.g * 0.68, col.b * 0.68, col.a) if mine else Color(col.r * 0.85, col.g * 0.82, col.b * 0.82, col.a)
			var p := _fall_offset(i, 1.0) + Vector2(sim.pos[i].x, sim.pos[i].y * FLAT)
			corpses.append({"k": sim.sheet[i], "p": p.round(), "col": col, "face": sim.face[i], "s": sim.scl[i], "t": 0.0,
				"life": 9999.0 if mine else 7.0})
			if corpses.size() > CORPSE_CAP:
				# drop the oldest enemy body first, then the oldest of yours
				var drop := 0
				for q in corpses.size():
					if float(corpses[q]["life"]) < 9000.0:
						drop = q
						break
				corpses.remove_at(drop)
	for c in corpses:
		c["t"] = float(c["t"]) + delta
	corpses = corpses.filter(func(c): return float(c["t"]) < float(c["life"]))


func _fall_offset(i: int, t: float) -> Vector2:
	var F: Dictionary = falls.get(i, {})
	var dir: Vector2 = F.get("dir", Vector2(-sim.face[i], 0.0))
	var knock := (16.0 if sim.team[i] == 1 else 9.0) * clampf(sim.scl[i], 0.6, 2.0)
	var e := 1.0 - pow(1.0 - clampf(t, 0.0, 1.0), 2.0)
	return Vector2(dir.x, dir.y * FLAT) * knock * e


func _process(delta: float) -> void:
	if sim == null:
		return
	_t += delta
	_ensure_sheets()
	var ns := mmis.size()
	var n := sim.n
	# newly dead units without an event still get a fall (away from where they faced)
	for i in n:
		if sim.alive[i] == 0 and not falls.has(i) and sim.dead_t[i] < FALL_T and not (sim.flags[i] & BattleSim.F_GONE):
			falls[i] = {"dir": Vector2(-sim.face[i], 0.0), "done": false}
	_update_falls(delta)
	# counting sort of visible units (and corpses) by sheet
	var counts := PackedInt32Array()
	counts.resize(ns + 1)
	var ccount := PackedInt32Array()
	ccount.resize(ns + 1)
	var vis := PackedByteArray()
	vis.resize(n)
	var total := 0
	for i in n:
		if _visible(i):
			vis[i] = 1
			counts[sim.sheet[i]] += 1
			total += 1
	for c in corpses:
		if int(c["k"]) < ns:
			ccount[int(c["k"])] += 1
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
	var by_sheet: Array = []
	by_sheet.resize(ns)
	for k in ns:
		by_sheet[k] = []
	for c in corpses:
		if int(c["k"]) < ns:
			(by_sheet[int(c["k"])] as Array).append(c)
	if total > shadow_cap:
		shadow_cap = total + 64
		shadow_mmi.multimesh.instance_count = shadow_cap
	var sb := PackedFloat32Array()
	sb.resize(shadow_cap * STRIDE)
	var sc := 0
	for k in ns:
		var need := counts[k] + ccount[k]
		if need > caps[k]:
			caps[k] = maxi(need + 32, caps[k] * 2)
			mmis[k].multimesh.instance_count = caps[k]
		mmis[k].multimesh.visible_instance_count = need
		if need == 0:
			continue
		var b := PackedFloat32Array()
		b.resize(caps[k] * STRIDE)
		var ss: float = sim.sheet_size[k] / 16.0
		# corpses first, so the living stand over them
		var q0 := 0
		for c in by_sheet[k]:
			var o0 := q0 * STRIDE
			q0 += 1
			var cs: float = c["s"]
			var cc: Color = c["col"]
			var left := float(c["life"]) - float(c["t"])
			if left < 1.5:
				cc.a *= left / 1.5
			b[o0] = cs
			b[o0 + 3] = (c["p"] as Vector2).x
			b[o0 + 5] = cs
			b[o0 + 7] = (c["p"] as Vector2).y
			b[o0 + 8] = cc.r
			b[o0 + 9] = cc.g
			b[o0 + 10] = cc.b
			b[o0 + 11] = cc.a
			b[o0 + 12] = 7.0
			b[o0 + 13] = c["face"]
			b[o0 + 14] = 0.0
		for q in counts[k]:
			var i := order[start[k] + q]
			var o := (q0 + q) * STRIDE
			var p := sim.pos[i]
			var s: float = sim.scl[i]
			var rx := roundf(p.x)
			var ry := roundf(p.y * FLAT)
			var col: Color = sim.tint[i]
			var al := sim.alive[i] == 1
			var frame := float(_frame(i))
			var flash := 0.7 if sim.hurt[i] > 0.07 else 0.0
			var rot := 0.0
			var sx := s
			var sy := s
			if not al:
				if sim.flags[i] & BattleSim.F_REASM:
					col = Color(0.8, 0.6, 0.5, 0.8)
				elif sim.flags[i] & BattleSim.F_RISE:
					col.a *= 0.7
				elif falls.has(i):
					# the topple: knocked back from the blow, a small hop, rotating over; then lying (frame 7)
					var dt: float = sim.dead_t[i]
					var t := clampf(dt / FALL_T, 0.0, 1.0)
					var off := _fall_offset(i, t)
					var foe: bool = sim.team[i] == 1
					var side := signf((falls[i]["dir"] as Vector2).x)
					if side == 0.0:
						side = -sim.face[i]
					rx = roundf(p.x + off.x)
					ry = roundf(p.y * FLAT + off.y - sin(PI * minf(t * 1.3, 1.0)) * (9.0 if foe else 5.0) * clampf(s, 0.6, 2.0))
					flash = 1.0 if dt < 0.07 else 0.0
					if t < 0.75:
						frame = 0.0
						rot = side * 1.35 * (t / 0.75) + (side * sin(t * PI * 2.0) * 0.5 if foe else 0.0)
						var sq := pow(1.0 - t, 3.0) if foe else 0.0
						sx = s * (1.0 + 0.4 * sq)
						sy = s * (1.0 - 0.25 * sq)
					else:
						frame = 7.0
						var bounce := sin((t - 0.75) / 0.25 * PI) * 0.15
						sx = s * (1.0 + bounce)
						sy = s * (1.0 - bounce)
					if not foe:
						col = col.lerp(Color(col.r * 0.72, col.g * 0.68, col.b * 0.68, col.a), t)
				else:
					col.a *= clampf(2.5 - sim.dead_t[i], 0.0, 1.0)
			var cr := cos(rot)
			var sr := sin(rot)
			b[o] = cr * sx
			b[o + 1] = -sr * sy
			b[o + 3] = rx
			b[o + 4] = sr * sx
			b[o + 5] = cr * sy
			b[o + 7] = ry
			b[o + 8] = col.r
			b[o + 9] = col.g
			b[o + 10] = col.b
			b[o + 11] = col.a
			b[o + 12] = frame
			b[o + 13] = sim.face[i]
			b[o + 14] = flash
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
	if sim.flags[i] & (BattleSim.F_REASM | BattleSim.F_RISE):
		return true
	if falls.has(i):
		return not falls[i]["done"]
	return sim.dead_t[i] < 2.5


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
