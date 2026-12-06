class_name UnitRender3D
extends Node3D
## The battle's units in the 3D battlefield: the same choices as UnitRender (who is visible, frames, falls, corpses),
## written into one MultiMeshInstance3D per sprite strip with the billboard shader, plus flat contact shadows.
## Units with a low-poly 3D model (Units3D, sim.model) are drawn as that model instead, one MultiMeshInstance3D per
## model, skinned on the GPU (shaders/unit_vat.gdshader): Walk while they move (played at the speed of their feet),
## Attack timed so its impact frame lands on the sim's hit, Idle when they stand, turned smoothly toward where they go
## or whom they fight; the dying topple over in the direction of the blow, the dead lie still. Sprites and models mix.
## The shader plays each soldier's clip from its start time and speed, so a soldier keeps one slot in a persistent
## buffer per model and level and is rewritten only when something drawn changes (he moves, turns, flashes, changes
## clip); only buffers that changed are uploaded.
## Each model is drawn at one of three levels of detail by its height on screen (Units3D.LODS: the full mesh close up,
## about 1/2 and 1/4 of its triangles further off), one MultiMeshInstance3D per level. Units cast no sun shadow (their
## contact shadows are the blobs under them; props keep theirs). A body that has settled is written once into a static
## MultiMesh per model and level (no shadow, never written per frame; an enemy body fades out in the shader), and
## leaves the per-frame lists.
## 1 world unit = WorldScale.U sim px; sim (x, y) -> world (x / U, lift, y / U). Sprite art keeps WorldScale.ART.

const U := WorldScale.U  # sim px per world unit (one source: WorldScale)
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
var side_cols := [Color(0.3, 0.7, 1.0, 0.95), Color(1.0, 0.18, 0.12, 0.9), Color(1.0, 0.82, 0.3, 0.95), Color(1.0, 0.9, 0.35, 1.0)]
## Men truly ablaze (set alight by fire: SimPhysics.ignite) burn in small flames of the battlefield's fire (FireFX, the
## lite one; at most BURN_CAP of them, BURN_CAP_LOW on Low); a burn keyword's sear only lights his marker.
var burn_fires: FireFX.Live
const BURN_CAP := 48
const BURN_CAP_LOW := 16
static var _shader: Shader
static var _quad_mesh: ArrayMesh
# the 3D models: per sim.models index, the loaded model ({} = none: drawn as its sprite) and its MultiMesh
var use3d := false
var plan_still := false  # while planning: every man faces the enemy and never turns on the spot (DeckField sets it)
var mdl: Array = []
var mdl_mmi: Array = []
var mdl_k := PackedFloat32Array()  # each model's size (Units3D.K by body type); 0 = no model
var mdl_h := PackedFloat32Array()  # each model's standing height in world units (before the unit's own scale)
var mdl_lod: Array = []  # per model: [Units3D.LODS MultiMeshInstance3D] (null = no model)
# the soldiers drawn as models: per model and level (key m * LODS + l) a persistent instance buffer, which soldier
# holds each slot, how many slots are used, whether it changed this frame; per soldier his key (-1 none), slot, the
# frame he was last drawn and what his instance was last written from (SIG floats)
var k_buf: Array = []
var k_ids: Array = []
var k_n := PackedInt32Array()
var k_dirty := PackedByteArray()
var s_key := PackedInt32Array()
var s_slot := PackedInt32Array()
var s_seen := PackedInt32Array()
var s_sig := PackedFloat32Array()
const SIG := 13
var _frame := 0
var _writes := 0
var _sheet_buf: Array = []  # per sprite strip, its instance buffer (kept between frames)
var _sb := PackedFloat32Array()
var _rb := PackedFloat32Array()
## The shader's clock wraps (instance data is half floats): start times stay within a few seconds of it.
const VAT_WRAP := 32.0
# the settled bodies: per model and level (key m * LODS + l) a static MultiMesh, its instance buffer (kept, written
# only when a body settles, is cleared away or changes level), how many are in it and which corpse each slot holds
var st_mmi: Array = []
var st_buf: Array = []
var st_n := PackedInt32Array()
var st_ids: Array = []
var st_dirty := PackedByteArray()
var st_where := {}  # corpse id -> [key, slot, corpse]
var _relod_t := 0.0
## The levels of detail: a model this many rendered pixels tall or more is drawn in full, then at about half its
## triangles, below lod_px[1] at about a quarter, and below lod_px[2] at about a twelfth. lod_bias scales the thresholds
## (> 1: lighter levels sooner, for weak devices; 0 = always full).
static var lod_px := PackedFloat32Array([64.0, 32.0, 16.0])
## Close behind the General the field fades the men between the lens and him (DeckField._battle_cam sets these).
var occ_on := false
var occ_king := Vector3.ZERO
static var lod_bias := 1.0
## Kept for callers: units no longer cast sun shadows (no shadow twins), whatever this says.
var unit_shadows := false
var _item_lod := PackedByteArray()
# per unit: the clip playing and its time, the attack playback rate, the sim's attack timer last frame, alive last
# frame, the fixed pose (held while falling); as the shader plays it: the speed (sixteenths), the clock time the clip
# started from, the time it changed and the row it crossfades from, and whether that changed (to be written)
var a_clip := PackedInt32Array()
var a_t := PackedFloat32Array()
var a_rate := PackedFloat32Array()
var a_atk := PackedFloat32Array()
var a_alive := PackedByteArray()
var a_pose := PackedVector2Array()
var a_q := PackedInt32Array()
var a_t0 := PackedFloat64Array()
var a_tc := PackedFloat64Array()
var a_fr := PackedInt32Array()
var a_mark := PackedByteArray()
const TURN := 9.0  # how fast a model turns to its heading (1/s)
static var _flat_mesh: ArrayMesh
## The general's model key (King3D); "" = his look from the profile (set to show another look).
var general_key := ""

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
	core.track = true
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
	burn_fires = FireFX.Live.new(self, BURN_CAP_LOW if FireFX.low() else BURN_CAP)


func set_fall(i: int, from: Vector2) -> void:
	core.set_fall(i, from)


func clear_corpses() -> void:
	core.clear_corpses()
	_clear_static()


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
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		mmis.append(mi)
		caps.append(0)
		_sheet_buf.append(PackedFloat32Array())


func _ensure_models() -> void:
	use3d = Units3D.enabled()
	if not use3d:
		for L in mdl_lod:
			for mi in L:
				(mi as MultiMeshInstance3D).multimesh.visible_instance_count = 0
		if not st_where.is_empty():
			_clear_static()
		_clear_live()
		core.skip_model.clear()
		return
	_general_model()
	while mdl.size() < sim.models.size():
		var M := Units3D.model(sim.models[mdl.size()])
		mdl.append(M)
		if not M.is_empty():
			var cr: Array = [Units3D.clip_rows(0), Units3D.clip_rows(1), Units3D.clip_rows(2)]
			var mat := M["material"] as ShaderMaterial
			mat.set_shader_parameter("clip_s", Vector3(cr[0][0], cr[1][0], cr[2][0]))
			mat.set_shader_parameter("clip_n", Vector3(cr[0][1], cr[1][1], cr[2][1]))
			mat.set_shader_parameter("clip_loop", Vector3(1.0 if cr[0][2] else 0.0, 1.0 if cr[1][2] else 0.0, 1.0 if cr[2][2] else 0.0))
		mdl_k.append(float(M.get("k", 0.0)))
		mdl_h.append(float(M.get("height", 1.0)) * float(M.get("k", 0.0)))
		var L: Array = []
		var meshes: Array = M.get("lods", [M["mesh"]]) if not M.is_empty() else []
		for l in Units3D.LODS:
			var sm: MultiMeshInstance3D = null
			if not M.is_empty():
				var li := MultiMeshInstance3D.new()
				li.multimesh = _make_mm(meshes[mini(l, meshes.size() - 1)])
				li.material_override = M["material"]
				li.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				li.visible = false
				add_child(li)
				L.append(li)
				sm = MultiMeshInstance3D.new()
				sm.multimesh = _make_mm(meshes[mini(l, meshes.size() - 1)])
				sm.material_override = M["material"]
				sm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				sm.visible = false
				add_child(sm)
			st_mmi.append(sm)
			k_buf.append(PackedFloat32Array())
			k_ids.append(PackedInt32Array())
			k_n.append(0)
			k_dirty.append(0)
			st_buf.append(PackedFloat32Array())
			st_ids.append(PackedInt32Array())
			st_n.append(0)
			st_dirty.append(0)
		mdl_lod.append(L)
		mdl_mmi.append(L[0] if not L.is_empty() else null)
	if core.skip_model.size() != mdl.size():
		core.skip_model.resize(mdl.size())
		for m in mdl.size():
			core.skip_model[m] = 1 if mdl_k[m] > 0.0 else 0
	var n := sim.n
	if a_clip.size() < n:
		# (packed arrays are values: each is resized by name)
		var n0 := a_clip.size()
		a_clip.resize(n)
		a_t.resize(n)
		a_rate.resize(n)
		a_atk.resize(n)
		core.yaw.resize(n)
		a_alive.resize(n)
		a_pose.resize(n)
		a_q.resize(n)
		a_t0.resize(n)
		a_tc.resize(n)
		a_fr.resize(n)
		a_mark.resize(n)
		s_key.resize(n)
		s_slot.resize(n)
		s_seen.resize(n)
		s_sig.resize(n * SIG)
		for i in range(n0, n):
			s_key[i] = -1
			a_q[i] = 16


## The general (unit 0) wears his 3D look (King3D, from the King creator) wherever he has no model yet: every round
## sets him up afresh, so this is checked each frame (cheap). Any other key is left alone (tests, demos).
func _general_model() -> void:
	if sim.n == 0 or not (sim.flags[0] & BattleSim.F_GENERAL) or sim.model[0] >= 0 or not King3D.available():
		return
	if general_key == "":
		var g = get_tree().root.get_node_or_null("Game") if is_inside_tree() else null
		if g == null or not (g.p.get("bpa", {}) is Dictionary):
			return
		general_key = King3D.key(sim.db, KingLook.ensure(sim.db, g.p["bpa"]))
	sim.model[0] = sim.model_index(general_key)


## The ground's height under world point (x, z): the map's hills (Terrain3D.ground_y; 0 before a battlefield is built).
static func ground_y(x: float, z: float) -> float:
	return Terrain3D.ground_y(x, z)


## Whether item a (of the collected list) is drawn as a model.
func _is_model(L: PackedFloat32Array, a: int) -> bool:
	if not use3d:
		return false
	var m := int(L[a + 17])
	return m >= 0 and m < mdl_k.size() and mdl_k[m] > 0.0


func _play(i: int, clip: int, t: float) -> void:
	if a_clip[i] != clip:
		a_fr[i] = int(Units3D.row(a_clip[i], a_t[i]))  # the shader crossfades from this pose
		a_tc[i] = core.now()
	a_clip[i] = clip
	a_t[i] = t
	a_mark[i] = 1


## A playback rate as the shader gets it (sixteenths).
func _set_q(i: int, rate: float) -> void:
	var q := clampi(int(round(rate * 16.0)), 1, 63)
	if q != a_q[i]:
		a_q[i] = q
		a_mark[i] = 1


## Unit i's clip this frame, advancing it: Attack timed to the sim's hits, Walk at the speed of its feet, Idle
## standing; turns it toward its heading. The shader plays the clip from (clip, start time, speed): a_mark says they
## changed (or the start time is rebased, every few seconds, for the wrapped clock). Returns true when the unit is drawn
## in a fixed pose instead (a_pose: falling, or the victory cheer).
func _animate(i: int, dt: float, cheer_frame: float, clock: float) -> bool:
	var al := sim.alive[i] == 1
	if al and a_alive[i] == 0:
		# a new soldier in this slot (spawned, recycled or risen): face the enemy's side of the field, at rest
		core.yaw[i] = PI if sim.team[i] == 0 else 0.0
		a_clip[i] = Units3D.IDLE
		a_t[i] = fposmod(i * 0.37, 2.0)
		a_tc[i] = clock - 1.0
		a_fr[i] = 0
		a_q[i] = 16
		a_atk[i] = sim.atk[i]
		a_rate[i] = 1.0
		a_mark[i] = 1
	if not al:
		if a_alive[i] == 1:
			a_pose[i] = Units3D.rows(a_clip[i], a_t[i])  # falling: hold the pose it was struck in
		a_alive[i] = 0
		return true
	a_alive[i] = 1
	var v: Vector2 = sim.vel[i]
	# while planning the men stand in their slots: a nudge from a neighbour is not a step (no walk, no turn)
	var still := plan_still and i != 0  # (the king walks where you steer him)
	var moving := v.length_squared() > (400.0 if still else 64.0)
	var tg: int = sim.target[i]
	var has_tg := tg >= 0 and tg < sim.n and sim.alive[tg] == 1 and tg != i
	# heading (planning: straight at the enemy's side of the field, whatever moves them into their new slots)
	var d := Vector2.ZERO
	# [mobs] before the charge the enemy's host glares at you: each man turned toward your king, the front ranks
	# square on, the crowd behind looking this way and that (a fixed twist per man: drawing only, the sim is untouched)
	var hsh := fposmod(i * 0.6180339, 1.0)
	var glare := sim.line_freeze and sim.team[i] == 1 and not moving and not still and sim.n > 0
	if still:
		d = Vector2(0.0, -1.0 if sim.team[i] == 0 else 1.0)
	elif glare:
		d = (sim.pos[0] - sim.pos[i]).rotated((hsh - 0.5) * 0.9)
	elif moving:
		d = v
	elif has_tg:
		d = sim.pos[tg] - sim.pos[i]
	if d.length_squared() > 1.0:
		var goal := atan2(d.x, d.y)
		var dy := wrapf(goal - core.yaw[i], -PI, PI)
		if absf(dy) > 0.002:
			core.yaw[i] = wrapf(core.yaw[i] + dy * minf(1.0, dt * TURN), -PI, PI)
	if glare and hsh < 0.3 and not has_tg:
		# about a third of them brandish their weapons, held high (as on the title scenes)
		if a_clip[i] != Units3D.ATTACK or absf(a_t[i] - Units3D.COCK_F / Units3D.FPS) > 0.001:
			_play(i, Units3D.ATTACK, Units3D.COCK_F / Units3D.FPS)
		a_pose[i] = Units3D.rows(a_clip[i], a_t[i])
		return true
	if cheer_frame >= 0.0:
		_play(i, Units3D.ATTACK if cheer_frame > 0.0 else Units3D.IDLE, Units3D.COCK_F / Units3D.FPS if cheer_frame > 0.0 else a_t[i] + dt)
		a_pose[i] = Units3D.rows(a_clip[i], a_t[i])
		return true
	var impact := Units3D.IMPACT_F / Units3D.FPS
	var alen := Units3D.END_F / Units3D.FPS
	var s := maxf(0.4, sim.scl[i])
	var atk_now: float = sim.atk[i]
	var attacking := a_clip[i] == Units3D.ATTACK and a_t[i] < alen
	var rate := roundf(clampf(alen / maxf(0.25, sim.cdmax[i]), 1.0, 2.2) * 16.0) / 16.0
	if atk_now > a_atk[i] + 0.02:
		# the sim struck just now: unless the swing was already timed to land here, snap into the strike
		if not (attacking and absf(a_t[i] - impact) < 0.2):
			_play(i, Units3D.ATTACK, impact - 2.0 / Units3D.FPS)
			_set_q(i, rate)
	elif attacking:
		a_t[i] += dt * a_q[i] / 16.0
	elif not moving and has_tg and sim.stun[i] <= 0.0 and sim.cd[i] > 0.0 and sim.cd[i] * rate <= impact \
			and sim.pos[tg].distance_to(sim.pos[i]) <= sim.reach[i] + sim.rad[tg] + 4.0:
		# the next blow is due within the wind-up: start the swing so its impact frame lands on it
		_play(i, Units3D.ATTACK, impact - sim.cd[i] * rate)
		_set_q(i, rate)
	elif moving:
		var mk := mdl_k[sim.model[i]]
		var r := clampf(v.length() / U / (mk * s * Units3D.WALK_SPEED), 0.55, 2.4)
		if a_clip[i] != Units3D.WALK:
			_play(i, Units3D.WALK, fposmod(i * 0.29, 1.0))
			_set_q(i, r)
		else:
			if absf(r * 16.0 - a_q[i]) > 1.5:  # (a little slack, so a jostled walker isn't rewritten every frame)
				_set_q(i, r)
			a_t[i] += dt * a_q[i] / 16.0
	else:
		if a_clip[i] != Units3D.IDLE:
			_play(i, Units3D.IDLE, fposmod(i * 0.37, 2.0))
		else:
			a_t[i] += dt
		_set_q(i, 1.0)
	a_atk[i] = atk_now
	if a_mark[i] == 1 or clock - a_t0[i] > 12.0:
		var c := a_clip[i]
		if c != Units3D.ATTACK:
			a_t[i] = fposmod(a_t[i], Units3D.clip_len(c))
		a_t0[i] = clock - a_t[i] * 16.0 / float(a_q[i])
		a_mark[i] = 1
	return false


func _process(delta: float) -> void:
	if sim == null:
		return
	_ensure_sheets()
	_ensure_models()
	delta = minf(delta, 0.05)  # like the sim's step: a hitch doesn't fling clips and falls ahead
	var _p0 := Prof.t()
	var C := core.collect(delta)
	Prof.add("units.collect", _p0)
	_p0 = Prof.t()
	_frame += 1
	var clock := core.now()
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
		_sb.resize(shadow_cap * STRIDE)
	if total > ring_cap:
		ring_cap = total + 64
		ring_mmi.multimesh.instance_count = ring_cap
		_rb.resize(ring_cap * STRIDE)
	var sb := _sb
	var rb := _rb
	var sc := 0
	var rc := 0
	burn_fires.begin()
	var NL := Units3D.LODS
	# the level of detail of each model by its height on screen
	var lp := _lod_params()
	var cp: Vector3 = lp[0]
	var pxk: float = lp[1]
	var t0: float = lp[2]
	var t1: float = lp[3]
	var t2: float = lp[4]
	var cheer_on := core.cheer > 0.0
	for k in ns:
		var need := counts[k] if k < counts.size() else 0
		if need > caps[k]:
			caps[k] = maxi(need + 32, caps[k] * 2)
			mmis[k].multimesh.instance_count = caps[k]
			var nb: PackedFloat32Array = _sheet_buf[k]
			nb.resize(caps[k] * STRIDE)
			_sheet_buf[k] = nb
		if need == 0:
			mmis[k].multimesh.visible_instance_count = 0
			continue
		var b: PackedFloat32Array = _sheet_buf[k]
		var wsz: float = float(sim.sheet_world[k] if k < sim.sheet_world.size() else sim.sheet_size[k]) / WorldScale.ART  # frame size in world units
		var wq := 0  # sprites written
		for q in need:
			var a := order[start[k] + q] * IT
			var x := L[a] / U
			var z := L[a + 1] / U
			var gy := ground_y(x, z)  # the land under him (hills)
			if _is_model(L, a):
				var i := int(L[a + 16])
				if i >= 0 and sim.perch.has(i):
					gy = sim.hi(i) - sim.h_at(sim.pos[i]) + gy  # [maps] up on his tower
				if i >= 0:
					var m := int(L[a + 17])
					var lv := 0
					if pxk > 0.0:
						var dd := Vector3(x - cp.x, L[a + 2] / WorldScale.ART - cp.y, z - cp.z).length_squared()
						var hp := mdl_h[m] * L[a + 5] * pxk  # pixels tall at distance 1
						var h2 := hp * hp
						lv = 0 if h2 >= t0 * t0 * dd else (1 if h2 >= t1 * t1 * dd else (2 if h2 >= t2 * t2 * dd else 3))
					if Prof.on:
						Prof.acc["units.lod%d.n" % lv] = int(Prof.acc.get("units.lod%d.n" % lv, 0)) + 1
					_place_model(i, m * NL + lv, L, a, x, z, gy, delta, cheer_on, clock)
				var w1 := _ring_shadow(L, a, x, z, gy, wsz, rb, sb, rc, sc)
				rc += w1 & 1
				sc += w1 >> 1
				continue
			var o := wq * STRIDE
			wq += 1
			# basis = diag(width, height, 1); origin at the feet
			b[o] = L[a + 4] * wsz
			b[o + 3] = x
			b[o + 5] = L[a + 5] * wsz
			b[o + 7] = L[a + 2] / WorldScale.ART + gy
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
			var w2 := _ring_shadow(L, a, x, z, gy, wsz, rb, sb, rc, sc)
			rc += w2 & 1
			sc += w2 >> 1
		mmis[k].multimesh.visible_instance_count = wq
		if wq > 0:
			mmis[k].multimesh.buffer = b
	if use3d:
		_flush_models(clock)
	ring_mmi.multimesh.visible_instance_count = rc
	if ring_cap > 0:
		ring_mmi.multimesh.buffer = rb
	burn_fires.end()
	shadow_mmi.multimesh.visible_instance_count = sc
	if shadow_cap > 0:
		shadow_mmi.multimesh.buffer = sb
	Prof.add("units.write", _p0)
	_p0 = Prof.t()
	_static_corpses(delta)
	Prof.add("units.corpses", _p0)
	Prof.put("units.count", total)
	Prof.put("units.static.count", st_where.size())
	Prof.put("units.model_writes.count", _writes)
	if Prof.on:
		var nm := 0
		for key in k_n.size():
			nm += k_n[key]
		Prof.put("units.models.count", nm)
	_writes = 0


## After the frame's soldiers are placed: the ones no longer drawn as models leave their slots, every buffer that
## changed is uploaded (only those), and the models' materials get the clock.
func _flush_models(clock: float) -> void:
	for key in k_n.size():
		var ids: PackedInt32Array = k_ids[key]
		var q := k_n[key] - 1
		while q >= 0:
			var id := ids[q]
			if id >= s_seen.size() or s_seen[id] != _frame:
				_k_remove(id)
			q -= 1
	var vnow := fposmod(clock, VAT_WRAP)
	var NL := Units3D.LODS
	var c3 := get_viewport().get_camera_3d() if is_inside_tree() else null
	var occ_r := 0.75 if occ_on and c3 != null else 0.0
	var eye := c3.global_position if c3 != null else Vector3.ZERO
	for m in mdl.size():
		var LM: Array = mdl_lod[m]
		if LM.is_empty():
			continue
		var mat := (mdl[m] as Dictionary)["material"] as ShaderMaterial
		mat.set_shader_parameter("vat_now", vnow)
		mat.set_shader_parameter("occ_r", occ_r)
		if occ_r > 0.0:
			mat.set_shader_parameter("occ_eye", eye)
			mat.set_shader_parameter("occ_king", occ_king)
		for l in NL:
			var key := m * NL + l
			var mi: MultiMeshInstance3D = LM[l]
			var n := k_n[key]
			mi.visible = n > 0
			if k_dirty[key] == 0:
				continue
			k_dirty[key] = 0
			var buf: PackedFloat32Array = k_buf[key]
			var cap := buf.size() / STRIDE
			if mi.multimesh.instance_count != cap:
				mi.multimesh.instance_count = cap
			mi.multimesh.visible_instance_count = n
			if cap > 0:
				mi.multimesh.buffer = buf


## Which ring a drawn item stands in: its side's (0 yours, 1 enemy, 2 yours in the aura), 3 for the general in 3D (a
## wide gold ring, so he is easy to find among his men), -1 none.
func _ring_side(L: PackedFloat32Array, a: int) -> int:
	var side := int(L[a + 15])
	if side < 0 and use3d:
		var i := int(L[a + 16])
		if i >= 0 and i < sim.n and (sim.flags[i] & BattleSim.F_GENERAL) and sim.alive[i] == 1 and _is_model(L, a):
			return 3
	return side


## The ring under a soldier (which side) and his contact shadow, sized like his sprite's. Returns what it wrote: 1 a
## ring, 2 a shadow (3 both).
func _ring_shadow(L: PackedFloat32Array, a: int, x: float, z: float, gy: float, wsz: float, rb: PackedFloat32Array, sb: PackedFloat32Array, rc: int, sc: int) -> int:
	var side := _ring_side(L, a)
	var wrote := 1 if side >= 0 else 0
	if side >= 0:
		var ro := rc * STRIDE
		var rs := L[a + 4] * wsz * (1.0 if side == 3 else 0.82)
		var col: Color = side_cols[mini(side, 3)]
		var si := int(L[a + 16])
		if si >= 0 and sim.burning.has(si):
			rs *= 1.35  # (a burning man's marker flares wider)
			if (sim.burning[si] as Array).size() >= 4 and sim.alive[si] == 1:
				# and a man on fire burns: small flames licking up him
				burn_fires.put(Vector3(x, gy + rs * 0.12, z), rs * 0.13, rs * 0.42, fposmod(si * 0.618, 1.0))
		rb[ro] = rs
		rb[ro + 3] = x
		rb[ro + 5] = 1.0
		rb[ro + 7] = 0.03 + gy
		rb[ro + 10] = rs
		rb[ro + 11] = z
		rb[ro + 12] = col.r
		rb[ro + 13] = col.g
		rb[ro + 14] = col.b
		rb[ro + 15] = col.a
		# the marker catches fire while he burns; its shape tells the sides apart (team_ring.gdshader)
		rb[ro + 16] = 1.0 if (si >= 0 and sim.burning.has(si)) else 0.0
		rb[ro + 17] = 2.0 if side == 3 else (1.0 if side == 1 else 0.0)
	if L[a + 13] > 0.0:
		var so := sc * STRIDE
		var sh := L[a + 4] * wsz * 0.8
		sb[so] = sh
		sb[so + 3] = x
		sb[so + 5] = 1.0
		sb[so + 7] = 0.02 + gy
		sb[so + 10] = sh * 0.45
		sb[so + 11] = z
		sb[so + 12] = 1.0
		sb[so + 13] = 1.0
		sb[so + 14] = 1.0
		sb[so + 15] = 1.0
		wrote |= 2
	return wrote


## Soldier i drawn as his model at level key (model * LODS + level): he keeps one slot in that level's buffer while he
## stays in it, and his instance is rewritten only when something drawn changed (place, heading, size, colour, flash,
## clip); a soldier standing still costs nothing more. Turned to his heading, toppled toward the blow while he falls,
## scaled like his sprite (squash and all).
func _place_model(i: int, key: int, L: PackedFloat32Array, a: int, x: float, z: float, gy: float, dt: float, cheer_on: bool, clock: float) -> void:
	var cf := -1.0
	if cheer_on and sim.team[i] == 0 and sim.alive[i] == 1:
		cf = 1.0 if L[a + 10] == 4.0 else 0.0
	var fixed := _animate(i, dt, cf, clock)
	var force := false
	if s_key[i] != key:
		if s_key[i] >= 0:
			_k_remove(i)
		_k_add(i, key)
		force = true
	s_seen[i] = _frame
	var yaw: float = core.yaw[i]
	var fl := L[a + 12]
	var lying := 1.0 if (L[a + 10] == 7.0 and L[a + 13] == 0.0) else 0.0
	var g := i * SIG
	var S := s_sig
	# (a fighter jostled in place by less than a third of a pixel, or turned by less than half a degree, is left as drawn)
	if not force and not fixed and a_mark[i] == 0 and absf(S[g] - L[a]) < 0.3 and absf(S[g + 1] - L[a + 1]) < 0.3 \
			and S[g + 2] == L[a + 2] and S[g + 3] == L[a + 3] and S[g + 4] == L[a + 4] and S[g + 5] == L[a + 5] \
			and absf(S[g + 6] - yaw) < 0.01 \
			and S[g + 7] == fl and S[g + 8] == L[a + 6] and S[g + 9] == L[a + 7] and S[g + 10] == L[a + 8] \
			and S[g + 11] == L[a + 9] and S[g + 12] == lying:
		return
	a_mark[i] = 0
	S[g] = L[a]
	S[g + 1] = L[a + 1]
	S[g + 2] = L[a + 2]
	S[g + 3] = L[a + 3]
	S[g + 4] = L[a + 4]
	S[g + 5] = L[a + 5]
	S[g + 6] = yaw
	S[g + 7] = fl
	S[g + 8] = L[a + 6]
	S[g + 9] = L[a + 7]
	S[g + 10] = L[a + 8]
	S[g + 11] = L[a + 9]
	S[g + 12] = lying
	_writes += 1
	var b: PackedFloat32Array = k_buf[key]
	var o := s_slot[i] * STRIDE
	var mk := mdl_k[int(L[a + 17])]
	var s := mk * L[a + 4]
	var sy := mk * L[a + 5]
	var ang := PI * 0.5 if lying == 1.0 else absf(L[a + 3])
	var lift := L[a + 2] / WorldScale.ART + gy
	if ang > 0.001:
		var bs := Basis(Vector3.UP, yaw).scaled(Vector3(s, sy, s))
		var fd := Vector2.from_angle(L[a + 19])
		bs = Basis(Vector3(fd.y, 0.0, -fd.x).normalized(), ang) * bs
		lift += 0.1 * s * absf(sin(ang))  # a body lies on the ground, not half in it
		b[o] = bs.x.x
		b[o + 1] = bs.y.x
		b[o + 2] = bs.z.x
		b[o + 4] = bs.x.y
		b[o + 5] = bs.y.y
		b[o + 6] = bs.z.y
		b[o + 8] = bs.x.z
		b[o + 9] = bs.y.z
		b[o + 10] = bs.z.z
	else:
		# standing: just turned about the vertical (the common case, written out)
		var c := cos(yaw)
		var sn := sin(yaw)
		b[o] = c * s
		b[o + 1] = 0.0
		b[o + 2] = sn * s
		b[o + 4] = 0.0
		b[o + 5] = sy
		b[o + 6] = 0.0
		b[o + 8] = -sn * s
		b[o + 9] = 0.0
		b[o + 10] = c * s
	b[o + 3] = x
	b[o + 7] = lift
	b[o + 11] = z
	b[o + 12] = L[a + 6]
	b[o + 13] = L[a + 7]
	b[o + 14] = L[a + 8]
	b[o + 15] = L[a + 9]
	if fixed:
		var p := a_pose[i]
		b[o + 16] = p.x
		b[o + 17] = p.y
		b[o + 18] = minf(fl, 0.95)
		b[o + 19] = 0.0
	else:
		b[o + 16] = float(a_clip[i] + 4 * a_fr[i])
		b[o + 17] = fposmod(a_t0[i], VAT_WRAP)
		b[o + 18] = float(a_q[i]) + clampf(fl, 0.0, 1.0) * 0.9
		b[o + 19] = fposmod(a_tc[i], VAT_WRAP)
	k_dirty[key] = 1


## Soldier i takes the next slot of level key's buffer (growing it).
func _k_add(i: int, key: int) -> void:
	var n := k_n[key]
	var ids: PackedInt32Array = k_ids[key]
	if n >= ids.size():
		var cap := maxi(32, ids.size() * 2)
		ids.resize(cap)
		var buf: PackedFloat32Array = k_buf[key]
		buf.resize(cap * STRIDE)
		k_buf[key] = buf
		k_ids[key] = ids
	ids[n] = i
	k_n[key] = n + 1
	s_key[i] = key
	s_slot[i] = n
	k_dirty[key] = 1


## Soldier i leaves his slot (the last slot's soldier moves into it).
func _k_remove(i: int) -> void:
	var key := s_key[i]
	var slot := s_slot[i]
	var last := k_n[key] - 1
	if slot != last:
		var buf: PackedFloat32Array = k_buf[key]
		var ids: PackedInt32Array = k_ids[key]
		var so := slot * STRIDE
		var lo := last * STRIDE
		for k in STRIDE:
			buf[so + k] = buf[lo + k]
		var j := ids[last]
		ids[slot] = j
		s_slot[j] = slot
	k_n[key] = last
	s_key[i] = -1
	k_dirty[key] = 1


## Every soldier out of the model buffers (3D models switched off, or a new battle's soldiers).
func _clear_live() -> void:
	for key in k_n.size():
		if k_n[key] > 0:
			k_n[key] = 0
			k_dirty[key] = 1
	s_key.fill(-1)


## The settled bodies: new ones written into their model's static buffer at their level of detail, cleared ones
## taken out (the last slot moves into the hole), every half second the levels checked against the camera; each
## buffer is uploaded only on a frame it changed. (The fade clock goes to the models' materials in _flush_models.)
func _static_corpses(delta: float) -> void:
	if not use3d:
		core.corpse_new.clear()
		core.corpse_gone.clear()
		return
	for id in core.corpse_gone:
		if st_where.has(id):
			_st_remove(id)
	core.corpse_gone.clear()
	if not core.corpse_new.is_empty():
		var lp := _lod_params()
		for c in core.corpse_new:
			var m: int = c.get("m", -1)
			if m >= 0 and m < mdl_k.size() and mdl_k[m] > 0.0:
				_st_add(c, m * Units3D.LODS + _corpse_lod(c, m, lp))
		core.corpse_new.clear()
	_relod_t -= delta
	if _relod_t <= 0.0 and not st_where.is_empty():
		_relod_t = 0.5
		var lp := _lod_params()
		for id in st_where.keys():
			var W: Array = st_where[id]
			var key: int = W[0]
			var m := key / Units3D.LODS
			var lv := _corpse_lod(W[2], m, lp)
			if lv != key % Units3D.LODS:
				var c: Dictionary = W[2]
				_st_remove(id)
				_st_add(c, m * Units3D.LODS + lv)
	for key in st_mmi.size():
		var mi: MultiMeshInstance3D = st_mmi[key]
		if mi == null:
			continue
		var n := st_n[key]
		if st_dirty[key] == 1:
			st_dirty[key] = 0
			var buf: PackedFloat32Array = st_buf[key]
			var cap := buf.size() / STRIDE
			if mi.multimesh.instance_count != cap:
				mi.multimesh.instance_count = cap
			if cap > 0:
				mi.multimesh.buffer = buf
			mi.multimesh.visible_instance_count = n
			mi.visible = n > 0


## [camera position, rendered pixels per world unit at distance 1 (0 = no levels), threshold 0, threshold 1].
func _lod_params() -> Array:
	var cam := get_viewport().get_camera_3d() if is_inside_tree() else null
	if cam == null or lod_bias <= 0.0:
		return [Vector3.ZERO, 0.0, 0.0, 0.0, 0.0]
	var pxk := float(get_viewport().get_visible_rect().size.y) / (2.0 * tan(deg_to_rad(cam.fov) * 0.5))
	return [cam.global_position, pxk, lod_px[0] * lod_bias, lod_px[1] * lod_bias, lod_px[2] * lod_bias]


func _corpse_lod(c: Dictionary, m: int, lp: Array) -> int:
	var pxk: float = lp[1]
	if pxk <= 0.0:
		return 0
	var cp: Vector3 = lp[0]
	var p: Vector2 = c["p"]
	var dd := Vector3(p.x / U - cp.x, -cp.y, p.y / U - cp.z).length_squared()
	var hp := mdl_h[m] * float(c["s"]) * pxk
	var h2 := hp * hp
	var t0: float = lp[2]
	var t1: float = lp[3]
	var t2: float = lp[4]
	return 0 if h2 >= t0 * t0 * dd else (1 if h2 >= t1 * t1 * dd else (2 if h2 >= t2 * t2 * dd else 3))


func _st_add(c: Dictionary, key: int) -> void:
	var n := st_n[key]
	var buf: PackedFloat32Array = st_buf[key]
	if (n + 1) * STRIDE > buf.size():
		buf.resize(maxi(32, n * 2) * STRIDE)
	_write_corpse(buf, n * STRIDE, c, key / Units3D.LODS)
	st_buf[key] = buf
	var ids: PackedInt32Array = st_ids[key]
	if ids.size() <= n:
		ids.resize(maxi(32, n * 2))
	var id: int = c["id"]
	ids[n] = id
	st_ids[key] = ids
	st_where[id] = [key, n, c]
	st_n[key] = n + 1
	st_dirty[key] = 1


func _st_remove(id: int) -> void:
	var W: Array = st_where[id]
	st_where.erase(id)
	var key: int = W[0]
	var slot: int = W[1]
	var last := st_n[key] - 1
	var buf: PackedFloat32Array = st_buf[key]
	var ids: PackedInt32Array = st_ids[key]
	if slot != last:
		for k in STRIDE:
			buf[slot * STRIDE + k] = buf[last * STRIDE + k]
		var moved := ids[last]
		ids[slot] = moved
		(st_where[moved] as Array)[1] = slot
	st_buf[key] = buf
	st_ids[key] = ids
	st_n[key] = last
	st_dirty[key] = 1


func _clear_static() -> void:
	st_where.clear()
	for key in st_n.size():
		if st_n[key] > 0 or st_buf[key].size() > 0:
			st_n[key] = 0
			st_buf[key] = PackedFloat32Array()
			st_dirty[key] = 1


## A settled body, as _write_model draws a corpse: lying toppled toward the blow at its heading, in the rest pose; an
## enemy's custom w is 1 + the time its fade ends on the wrapped clock (the shader fades it out; yours stay).
func _write_corpse(b: PackedFloat32Array, o: int, c: Dictionary, m: int) -> void:
	var p: Vector2 = c["p"]
	var x := p.x / U
	var z := p.y / U
	var gy := ground_y(x, z)
	var r0 := float(Units3D.clip_rows(Units3D.IDLE)[0])
	var s := mdl_k[m] * float(c["s"])
	var bs := Basis(Vector3.UP, float(c.get("yaw", 0.0))).scaled(Vector3(s, s, s))
	var fd := Vector2.from_angle((c.get("dir", Vector2.LEFT) as Vector2).angle())
	bs = Basis(Vector3(fd.y, 0.0, -fd.x).normalized(), PI * 0.5) * bs
	var col: Color = c["col"]
	var life: float = c["life"]
	b[o] = bs.x.x
	b[o + 1] = bs.y.x
	b[o + 2] = bs.z.x
	b[o + 3] = x
	b[o + 4] = bs.x.y
	b[o + 5] = bs.y.y
	b[o + 6] = bs.z.y
	b[o + 7] = gy + 0.1 * s
	b[o + 8] = bs.x.z
	b[o + 9] = bs.y.z
	b[o + 10] = bs.z.z
	b[o + 11] = z
	b[o + 12] = col.r
	b[o + 13] = col.g
	b[o + 14] = col.b
	b[o + 15] = col.a
	b[o + 16] = r0
	b[o + 17] = r0
	b[o + 18] = 0.0
	b[o + 19] = 1.0 + fposmod(float(c["born"]) + life, VAT_WRAP) if life < 9000.0 else 0.0


func _exit_tree() -> void:
	if is_instance_valid(core):
		core.free()
