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
var cheer := 0.0  # > 0: the victors (team 0) hop and raise their weapons for this many seconds (the wave-end cinematic)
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


## The fall: how long a body takes to go down, and the corpses it leaves (drawn from copies, so a recycled enemy slot
## never drags its body along). Your dead stay for the wave; enemy dead fade after a while.
## An enemy kill is a hit that lands: a white flash and squash, launched into the air spinning, slammed into the dirt.
## One of yours dies slowly enough to feel it: a flash and recoil, the knees go, a heavy topple, a thud.
const FALL_T := 0.7       # an enemy
const FALL_T_MINE := 1.0  # one of yours
const E_LAND := 0.46      # an enemy hits the ground
const M_LAND := 0.72      # one of yours hits the ground
const CORPSE_CAP := 500
var falls := {}  # unit index -> {"dir": Vector2 (sim space, away from the killer), "done", "landed", "flung", "spin"}
var corpses: Array = []  # {k: sheet, p: Vector2 (sim space), col: Color, face, s, t, life, m: model, dir, yaw}
## Each unit's heading (radians about the vertical, 0 = down the field), kept by the 3D renderer for its models;
## a body keeps the heading it fell with.
var yaw := PackedFloat32Array()
# what happened this frame, for the field's effects (it clears them): bodies hitting the ground, gear flung off
var landed: Array = []  # {p, mine, s, dir}
var flung: Array = []   # {p, mine, s, dir, i}
## Static corpses (the 3D renderer): with `track` on, each corpse gets an "id" and is reported once in corpse_new when
## it settles and its id in corpse_gone when it is dropped (the consumer clears both); collect() leaves out the corpses
## of every model whose skip_model byte is 1 (that renderer draws them from its own static buffers).
var track := false
## Render interpolation: how far this frame is from the last sim step toward the next (0..1, 1 = at the step) and the
## step's length. Positions are drawn between the state before the last step and after it; falls by their time.
var alpha := 1.0
var step_dt := 0.05
var corpse_new: Array = []
var corpse_gone := PackedInt32Array()
var skip_model := PackedByteArray()
var _cid := 0
var _expired := 0  # corpses past their life still in the list (dropped in batches)
var _sweep_t := 0.0


## Where the killing blow came from (set by the field from the sim's death and kill events).
func set_fall(i: int, from: Vector2) -> void:
	var d := sim.pos[i] - from
	if d.length_squared() < 0.01:
		d = Vector2(-sim.face[i], 0.0)
	falls[i] = _new_fall(i, d.normalized())


func _new_fall(i: int, dir: Vector2) -> Dictionary:
	# about a third of the enemies go over in a full spin (by index: the same unit always falls the same way)
	return {"dir": dir, "done": false, "landed": false, "flung": false, "spin": (i * 7 + 3) % 10 < 3}


func clear_corpses() -> void:
	corpses.clear()
	falls.clear()
	landed.clear()
	flung.clear()
	corpse_new.clear()
	corpse_gone.clear()
	_expired = 0


func fall_time(i: int) -> float:
	return FALL_T_MINE if sim.team[i] == 0 else FALL_T


## The colour a body settles to: yours drain of colour, enemies darken a little.
static func dead_col(col: Color, mine: bool, t := 1.0) -> Color:
	var to: Color
	if mine:
		var l := col.r * 0.3 + col.g * 0.59 + col.b * 0.11
		to = Color(lerpf(col.r, l, 0.55) * 0.7, lerpf(col.g, l, 0.55) * 0.68, lerpf(col.b, l, 0.55) * 0.72, col.a)
	else:
		to = Color(col.r * 0.85, col.g * 0.82, col.b * 0.82, col.a)
	return col.lerp(to, clampf(t, 0.0, 1.0))


func _update_falls(delta: float) -> void:
	for i in falls.keys():
		if i >= sim.n or sim.alive[i] == 1:
			falls.erase(i)
			continue
		var F: Dictionary = falls[i]
		var mine: bool = sim.team[i] == 0
		var dt: float = sim.dead_t[i]
		var skip: bool = sim.flags[i] & (BattleSim.F_REASM | BattleSim.F_RISE | BattleSim.F_GONE)
		if not F["flung"]:
			F["flung"] = true
			if not skip:
				flung.append({"p": sim.pos[i], "mine": mine, "s": sim.scl[i], "dir": F["dir"], "i": i})
		if not F["landed"] and dt >= (M_LAND if mine else E_LAND):
			F["landed"] = true
			if not skip:
				landed.append({"p": sim.pos[i] + _fall_offset(i, dt), "mine": mine, "s": sim.scl[i], "dir": F["dir"], "i": i})
		if not F["done"] and dt >= fall_time(i):
			F["done"] = true
			if skip:
				continue
			var col: Color = dead_col(sim.tint[i], mine)
			var p := _fall_offset(i, 9.0) + sim.pos[i]
			_cid += 1
			var cd := {"k": sim.sheet[i], "p": p, "col": col, "face": sim.face[i], "s": sim.scl[i], "t": 0.0, "born": _t,
				"life": 9999.0 if mine else 7.0, "m": _model(i), "dir": F["dir"], "yaw": yaw[i] if i < yaw.size() else 0.0,
				"id": _cid}
			corpses.append(cd)
			if track:
				corpse_new.append(cd)
			if corpses.size() > CORPSE_CAP:
				# drop the oldest enemy body first, then the oldest of yours
				var drop := 0
				for q in corpses.size():
					if float(corpses[q]["life"]) < 9000.0:
						drop = q
						break
				_gone(corpses[drop])
				corpses.remove_at(drop)
	if landed.size() > 64:
		landed = landed.slice(landed.size() - 64)
	if flung.size() > 64:
		flung = flung.slice(flung.size() - 64)
	# a body's age is worked out from when it settled (no per-frame write to every corpse); the expired are dropped in
	# a batch a few times a second (until then the 3D renderer's static buffers have already faded them out)
	_sweep_t -= delta
	if _sweep_t <= 0.0 and not corpses.is_empty():
		_sweep_t = 0.25
		var keep: Array = []
		var any := false
		for c in corpses:
			if _t - float(c["born"]) < float(c["life"]):
				keep.append(c)
			else:
				any = true
				_gone(c)
		if any:
			corpses = keep


func _gone(c: Dictionary) -> void:
	if track:
		corpse_gone.append(int(c["id"]))


## The corpse clock (seconds): a corpse settled at c["born"] on it.
func now() -> float:
	return _t


## Unit i's position this frame: between where it stood before the last step and after it (not across a respawn or a
## jump of more than 40 px).
func ipos(i: int) -> Vector2:
	var p := sim.pos[i]
	if alpha >= 1.0 or i >= sim.pos_prev.size() or i >= sim.alive_prev.size() or sim.alive_prev[i] != sim.alive[i]:
		return p
	var q := sim.pos_prev[i]
	if q.distance_squared_to(p) > 1600.0:
		return p
	return q.lerp(p, alpha)


## How long unit i has been dead this frame (its fall's clock, drawn smoothly between steps).
func idead_t(i: int) -> float:
	return maxf(0.0, sim.dead_t[i] - (1.0 - alpha) * step_dt) if alpha < 1.0 else sim.dead_t[i]


## How far the body has been carried from where it died, `dt` seconds in (sim space).
func _fall_offset(i: int, dt: float) -> Vector2:
	var F: Dictionary = falls.get(i, {})
	var dir: Vector2 = F.get("dir", Vector2(-sim.face[i], 0.0))
	var s := clampf(sim.scl[i], 0.6, 2.0)
	if sim.team[i] == 1:
		# launched: most of the distance in the air, then a short skid
		var a := clampf(dt / E_LAND, 0.0, 1.0)
		var e := 1.0 - pow(1.0 - a, 1.6)
		var skid := clampf((dt - E_LAND) / (FALL_T - E_LAND), 0.0, 1.0)
		return dir * s * (17.0 * e + 3.0 * (1.0 - pow(1.0 - skid, 2.0)))
	# a stagger back from the blow, then the body goes over
	var r := clampf(dt / 0.1, 0.0, 1.0)
	var o := clampf((dt - 0.42) / (M_LAND - 0.42), 0.0, 1.0)
	return dir * s * (3.0 * r + 6.0 * o * o)


## One drawable per unit or corpse, worked out once per frame and written by the 2D renderer here or by UnitRender3D:
## [x, y (sim space), lift (px up), rot, sx, sy, r, g, b, a, frame, face, flash, shadow (1 = draw a contact shadow),
## sheet, side (-1 none: bodies and the king; 0 yours, 2 yours inside the king's aura, 1 enemy), unit (-1 for a corpse),
## model (sim.models index, -1 none), yaw (a corpse's heading), fall direction (radians in sim space)].
const IT := 20


## An enemy's death, dt seconds in: [frame, rot, sx, sy, lift, flash]. Frame 7 with no contact shadow lies flat.
static func _enemy_fall(dt: float, side: float, s: float, spin: bool) -> Array:
	var k := clampf(s, 0.6, 2.0)
	if dt < 0.07:
		# the hit lands: a white flash, squashed by the blow
		var q := dt / 0.07
		return [6.0, side * 0.12 * q, s * (1.32 - 0.1 * q), s * (0.74 + 0.08 * q), 0.0, 1.0]
	if dt < E_LAND:
		# launched: an arc through the air, turning over (a full spin for some), stretched by the speed
		var a := (dt - 0.07) / (E_LAND - 0.07)
		var turn := PI * 0.5 + (TAU if spin else 0.0)
		var e := 1.0 - pow(1.0 - a, 1.4)
		return [6.0, side * turn * e, s * (0.9 + 0.1 * a), s * (1.14 - 0.14 * a), 4.0 * a * (1.0 - a) * 15.0 * k,
			maxf(0.0, 0.8 - a * 3.0)]
	# slammed into the dirt: lying flat, a squash and a little bounce
	var b := clampf((dt - E_LAND) / (FALL_T - E_LAND), 0.0, 1.0)
	var sq := (1.0 - b) * cos(b * PI * 1.5)
	return [7.0, 0.0, s * (1.0 + 0.32 * sq), s * (1.0 - 0.3 * sq), sin(b * PI) * (1.0 - b) * 3.0 * k, 0.0]


## One of yours, dt seconds in: [frame, rot, sx, sy, lift, flash].
static func _mine_fall(dt: float, side: float, s: float) -> Array:
	var k := clampf(s, 0.6, 2.0)
	if dt < 0.1:
		# struck: a flash, the body snaps back from the blow
		var r := dt / 0.1
		return [6.0, side * 0.22 * sin(r * PI * 0.5), s * 1.06, s * 0.96, 0.0, 1.0 if dt < 0.06 else 0.0]
	if dt < 0.42:
		# the knees go: sinking, swaying
		var b := (dt - 0.1) / 0.32
		var e := 1.0 - pow(1.0 - b, 2.0)
		return [6.0, side * (0.22 - 0.1 * e) + sin(b * PI * 3.0) * 0.05 * (1.0 - b), s * (1.06 + 0.06 * e), s * (0.96 - 0.17 * e), 0.0, 0.0]
	if dt < M_LAND:
		# the topple: slow to start, then the whole weight goes over
		var c := (dt - 0.42) / (M_LAND - 0.42)
		return [6.0, side * (0.12 + (PI * 0.5 - 0.12) * c * c), s * 1.1, s * (0.79 + 0.11 * c), 0.0, 0.0]
	# down: lying flat, a heavy bump
	var b := clampf((dt - M_LAND) / (FALL_T_MINE - M_LAND), 0.0, 1.0)
	var sq := (1.0 - b) * cos(b * PI * 1.5)
	return [7.0, 0.0, s * (1.0 + 0.22 * sq), s * (1.0 - 0.2 * sq), sin(b * PI) * (1.0 - b) * 1.5 * k, 0.0]


## Everything to draw this frame: {items (IT floats each, corpses first so the living stand over them), order (item
## indices sorted by sheet, stable), start and counts per sheet}. Advances the falls and corpses by `delta`.
func collect(delta: float) -> Dictionary:
	_t += delta
	cheer = maxf(0.0, cheer - delta)
	var ns: int = sim.sheets.size()
	var n := sim.n
	# newly dead units without an event still get a fall (away from where they faced)
	for i in n:
		if sim.alive[i] == 0 and not falls.has(i) and sim.dead_t[i] < fall_time(i) and not (sim.flags[i] & BattleSim.F_GONE):
			falls[i] = _new_fall(i, Vector2(-sim.face[i], 0.0))
	_update_falls(delta)
	var items := PackedFloat32Array()
	items.resize((corpses.size() + n) * IT)  # written in place (much cheaper than appending), trimmed at the end
	var w := 0
	var counts := PackedInt32Array()
	counts.resize(ns + 1)
	var nsk := skip_model.size()
	for c in corpses:
		var k: int = c["k"]
		if k >= ns:
			continue
		var cm: int = c.get("m", -1)
		if cm >= 0 and cm < nsk and skip_model[cm] == 1:
			continue
		var cc: Color = c["col"]
		var age := _t - float(c["born"])
		c["t"] = age
		var left := float(c["life"]) - age
		if left <= 0.0:
			continue
		if left < 1.5:
			cc.a *= left / 1.5
		var cp: Vector2 = c["p"]
		var cs: float = c["s"]
		var cd: Vector2 = c.get("dir", Vector2.LEFT)
		_put(items, w, cp.x, cp.y, 0.0, 0.0, cs, cs, cc, 7.0, c["face"], 0.0, 0.0, k, -1.0, -1.0, float(c.get("m", -1)),
			float(c.get("yaw", 0.0)), cd.angle())
		w += IT
		counts[k] += 1
	for i in n:
		if not _visible(i):
			continue
		var k: int = _view_sheet(i)
		var p := ipos(i)
		var s: float = sim.scl[i]
		var col: Color = sim.tint[i]
		var al := sim.alive[i] == 1
		var frame := float(_frame(i))
		var flash := 0.32 if sim.hurt[i] > 0.07 else 0.0
		var rot := 0.0
		var sx := s
		var sy := s
		var lift := 0.0
		if not al:
			if sim.flags[i] & BattleSim.F_REASM:
				col = Color(0.8, 0.6, 0.5, 0.8)
			elif sim.flags[i] & BattleSim.F_RISE:
				col.a *= 0.7
			elif falls.has(i):
				var dt: float = idead_t(i)
				var side := signf((falls[i]["dir"] as Vector2).x)
				if side == 0.0:
					side = -sim.face[i]
				p += _fall_offset(i, dt)
				var A: Array = _enemy_fall(dt, side, s, falls[i]["spin"]) if sim.team[i] == 1 else _mine_fall(dt, side, s)
				frame = A[0]
				rot = A[1]
				sx = A[2]
				sy = A[3]
				lift = A[4]
				flash = A[5]
				col = dead_col(col, sim.team[i] == 0, dt / FALL_T_MINE) if sim.team[i] == 0 else col
			else:
				col.a *= clampf(2.5 - idead_t(i), 0.0, 1.0)
		if cheer > 0.0 and al and sim.team[i] == 0:
			var hop := sin(_t * 8.0 + i * 1.7)
			lift = maxf(0.0, hop) * 7.0 * minf(1.0, cheer)
			frame = 4.0 if hop > 0.2 else 0.0
		var fa := 0.0 if al else ((falls[i]["dir"] as Vector2).angle() if falls.has(i) else (0.0 if sim.face[i] < 0.0 else PI))
		if al and sim.phys != null and sim.phys.is_down(i):
			# knocked down (sim_physics.gd): flung, lying, getting up
			var KP: Vector3 = sim.phys.pose(i)
			rot = KP.x
			lift = KP.y * 0.6
			fa = KP.z
			frame = 0.0
		_put(items, w, p.x, p.y, lift, rot, sx, sy, col, frame, sim.face[i], flash, 1.0 if (al or (falls.has(i) and frame != 7.0)) else 0.0, k,
			_side(i) if al else -1.0, float(i), float(_model(i)), 0.0, fa)
		w += IT
		counts[k] += 1
	items.resize(w)
	var total := items.size() / IT
	var start := PackedInt32Array()
	start.resize(ns + 1)
	for k in ns:
		start[k + 1] = start[k] + counts[k]
	var cur := start.duplicate()
	var order := PackedInt32Array()
	order.resize(total)
	for q in total:
		var k := int(items[q * IT + 14])
		order[cur[k]] = q
		cur[k] += 1
	return {"items": items, "order": order, "start": start, "counts": counts}


func _process(delta: float) -> void:
	if sim == null:
		return
	_ensure_sheets()
	var C := collect(delta)
	var L: PackedFloat32Array = C["items"]
	var order: PackedInt32Array = C["order"]
	var start: PackedInt32Array = C["start"]
	var counts: PackedInt32Array = C["counts"]
	var ns := mmis.size()
	var total := L.size() / IT
	if total > shadow_cap:
		shadow_cap = total + 64
		shadow_mmi.multimesh.instance_count = shadow_cap
	var sb := PackedFloat32Array()
	sb.resize(shadow_cap * STRIDE)
	var sc := 0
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
		var ss: float = (sim.sheet_world[k] if k < sim.sheet_world.size() else float(sim.sheet_size[k])) / 16.0
		for q in need:
			var a := order[start[k] + q] * IT
			var o := q * STRIDE
			var rx := roundf(L[a])
			var ry := roundf(L[a + 1] * FLAT - L[a + 2])
			var rot := L[a + 3]
			var cr := cos(rot)
			var sr := sin(rot)
			b[o] = cr * L[a + 4]
			b[o + 1] = -sr * L[a + 5]
			b[o + 3] = rx
			b[o + 4] = sr * L[a + 4]
			b[o + 5] = cr * L[a + 5]
			b[o + 7] = ry
			b[o + 8] = L[a + 6]
			b[o + 9] = L[a + 7]
			b[o + 10] = L[a + 8]
			b[o + 11] = L[a + 9]
			b[o + 12] = L[a + 10]
			b[o + 13] = L[a + 11]
			b[o + 14] = L[a + 12]
			if L[a + 13] > 0.0:
				var so := sc * STRIDE
				sc += 1
				var sh := L[a + 4] * ss
				sb[so] = sh
				sb[so + 3] = rx
				sb[so + 5] = sh
				sb[so + 7] = roundf(L[a + 1] * FLAT)
				sb[so + 8] = 1.0
				sb[so + 9] = 1.0
				sb[so + 10] = 1.0
				sb[so + 11] = 1.0
		mmis[k].multimesh.buffer = b
	shadow_mmi.multimesh.visible_instance_count = sc
	if shadow_cap > 0:
		shadow_mmi.multimesh.buffer = sb


## The sheet to draw unit i with: its side view, or a three-quarter view when it moves (or strikes) toward the camera
## (down the field) or away from it. A little hysteresis keeps a unit from flickering between views.
var _view := {}


func _view_sheet(i: int) -> int:
	var k: int = sim.sheet[i]
	if sim.alive[i] == 0 or not sim.sheet_views.has(k):
		return k
	var d: Vector2 = sim.vel[i]
	if d.length_squared() < 64.0 and sim.target[i] >= 0 and sim.target[i] < sim.n and sim.alive[sim.target[i]] == 1:
		d = sim.pos[sim.target[i]] - sim.pos[i]
	var prev: int = _view.get(i, 0)
	var cur := prev
	if d.length_squared() > 1.0:
		# 0 side, 1 three-quarter toward the camera, 2 three-quarter away, 3 toward (front), 4 away (back); gaps
		# between the bands keep a unit from flickering between two views
		var r := d.y / d.length()
		if r > 0.9:
			cur = 3
		elif r > 0.45 and r < 0.85:
			cur = 1
		elif r < -0.9:
			cur = 4
		elif r < -0.45 and r > -0.85:
			cur = 2
		elif absf(r) < 0.3:
			cur = 0
	_view[i] = cur
	if cur == 0:
		return k
	var V: Array = sim.sheet_views[k]
	var alt: int = V[cur - 1] if cur - 1 < V.size() else -1
	if alt < 0 and cur >= 3:
		alt = V[cur - 3]  # no straight view: the three-quarter one
	return alt if alt >= 0 else k


static func _put(L: PackedFloat32Array, o: int, x: float, y: float, lift: float, rot: float, sx: float, sy: float, col: Color,
		frame: float, face: float, flash: float, shadow: float, k: float, side: float, unit: float, m: float, yaw: float, fall: float) -> void:
	L[o] = x
	L[o + 1] = y
	L[o + 2] = lift
	L[o + 3] = rot
	L[o + 4] = sx
	L[o + 5] = sy
	L[o + 6] = col.r
	L[o + 7] = col.g
	L[o + 8] = col.b
	L[o + 9] = col.a
	L[o + 10] = frame
	L[o + 11] = face
	L[o + 12] = flash
	L[o + 13] = shadow
	L[o + 14] = k
	L[o + 15] = side
	L[o + 16] = unit
	L[o + 17] = m
	L[o + 18] = yaw
	L[o + 19] = fall


func _model(i: int) -> int:
	return sim.model[i] if i < sim.model.size() else -1


func _side(i: int) -> float:
	if i == 0 or (sim.flags[i] & BattleSim.F_GENERAL):
		return -1.0
	if sim.team[i] == 1:
		return 1.0
	return 2.0 if sim.aura_in[i] == 1 else 0.0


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
