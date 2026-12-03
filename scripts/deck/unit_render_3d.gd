class_name UnitRender3D
extends Node3D
## The battle's units in the 3D battlefield: the same choices as UnitRender (who is visible, frames, falls, corpses),
## written into one MultiMeshInstance3D per sprite strip with the billboard shader, plus flat contact shadows.
## Units with a low-poly 3D model (Units3D, sim.model) are drawn as that model instead, one MultiMeshInstance3D per
## model, skinned on the GPU (shaders/unit_vat.gdshader): Walk while they move (played at the speed of their feet),
## Attack timed so its impact frame lands on the sim's hit, Idle when they stand, turned smoothly toward where they go
## or whom they fight; the dying topple over in the direction of the blow, the dead lie still. Sprites and models mix.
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
# the 3D models: per sim.models index, the loaded model ({} = none: drawn as its sprite) and its MultiMesh
var use3d := false
var mdl: Array = []
var mdl_mmi: Array = []
var mdl_cap := PackedInt32Array()
var mdl_k := PackedFloat32Array()  # each model's size (Units3D.K by body type); 0 = no model
# per unit: the clip playing and its time, the clip faded out of (and its time, how much fade is left), the attack
# playback rate, the sim's attack timer last frame, alive last frame, the pose last drawn (held while falling)
var a_clip := PackedInt32Array()
var a_t := PackedFloat32Array()
var a_from := PackedInt32Array()
var a_from_t := PackedFloat32Array()
var a_fade := PackedFloat32Array()
var a_rate := PackedFloat32Array()
var a_atk := PackedFloat32Array()
var a_alive := PackedByteArray()
var a_pose := PackedVector2Array()
const FADE := 0.14
const TURN := 9.0  # how fast a model turns to its heading (1/s)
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


func _ensure_models() -> void:
	use3d = Units3D.enabled()
	if not use3d:
		for mi in mdl_mmi:
			if mi:
				(mi as MultiMeshInstance3D).multimesh.visible_instance_count = 0
		return
	while mdl.size() < sim.models.size():
		var M := Units3D.model(sim.models[mdl.size()])
		mdl.append(M)
		mdl_k.append(float(M.get("k", 0.0)))
		var mi: MultiMeshInstance3D = null
		if not M.is_empty():
			mi = MultiMeshInstance3D.new()
			mi.multimesh = _make_mm(M["mesh"])
			mi.material_override = M["material"]
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if UIKit.lights_on() else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
		mdl_mmi.append(mi)
		mdl_cap.append(0)
	var n := sim.n
	if a_clip.size() < n:
		# (packed arrays are values: each is resized by name)
		a_clip.resize(n)
		a_from.resize(n)
		a_t.resize(n)
		a_from_t.resize(n)
		a_fade.resize(n)
		a_rate.resize(n)
		a_atk.resize(n)
		core.yaw.resize(n)
		a_alive.resize(n)
		a_pose.resize(n)


## Whether item a (of the collected list) is drawn as a model.
func _is_model(L: PackedFloat32Array, a: int) -> bool:
	if not use3d:
		return false
	var m := int(L[a + 17])
	return m >= 0 and m < mdl_k.size() and mdl_k[m] > 0.0


func _play(i: int, clip: int, t: float) -> void:
	if a_clip[i] != clip:
		a_from[i] = a_clip[i]
		a_from_t[i] = a_t[i]
		a_fade[i] = FADE
	a_clip[i] = clip
	a_t[i] = t


## Unit i's pose this frame (the instance custom x, y), advancing its clips: Attack timed to the sim's hits, Walk at
## the speed of its feet, Idle standing; turns it toward its heading.
func _animate(i: int, dt: float, cheer_frame: float) -> Vector2:
	var al := sim.alive[i] == 1
	if al and a_alive[i] == 0:
		# a new soldier in this slot (spawned, recycled or risen): face the enemy's side of the field, at rest
		core.yaw[i] = PI if sim.team[i] == 0 else 0.0
		a_clip[i] = Units3D.IDLE
		a_t[i] = fposmod(i * 0.37, 2.0)
		a_fade[i] = 0.0
		a_atk[i] = sim.atk[i]
		a_rate[i] = 1.0
	a_alive[i] = 1 if al else 0
	if not al:
		return a_pose[i]  # falling: hold the pose it was struck in
	var v: Vector2 = sim.vel[i]
	var moving := v.length_squared() > 64.0
	var tg: int = sim.target[i]
	var has_tg := tg >= 0 and tg < sim.n and sim.alive[tg] == 1 and tg != i
	# heading
	var d := Vector2.ZERO
	if moving:
		d = v
	elif has_tg:
		d = sim.pos[tg] - sim.pos[i]
	if d.length_squared() > 1.0:
		var goal := atan2(d.x, d.y)
		var dy := wrapf(goal - core.yaw[i], -PI, PI)
		core.yaw[i] = wrapf(core.yaw[i] + dy * minf(1.0, dt * TURN), -PI, PI)
	var impact := Units3D.IMPACT_F / Units3D.FPS
	var alen := Units3D.END_F / Units3D.FPS
	var s := maxf(0.4, sim.scl[i])
	if cheer_frame >= 0.0:
		_play(i, Units3D.ATTACK if cheer_frame > 0.0 else Units3D.IDLE, Units3D.COCK_F / Units3D.FPS if cheer_frame > 0.0 else a_t[i] + dt)
	else:
		var atk_now: float = sim.atk[i]
		var attacking := a_clip[i] == Units3D.ATTACK and a_t[i] < alen
		var rate := clampf(alen / maxf(0.25, sim.cdmax[i]), 1.0, 2.2)
		if atk_now > a_atk[i] + 0.02:
			# the sim struck just now: unless the swing was already timed to land here, snap into the strike
			if not (attacking and absf(a_t[i] - impact) < 0.2):
				_play(i, Units3D.ATTACK, impact - 2.0 / Units3D.FPS)
				a_rate[i] = rate
		elif attacking:
			a_t[i] += dt * a_rate[i]
		elif not moving and has_tg and sim.stun[i] <= 0.0 and sim.cd[i] > 0.0 and sim.cd[i] * rate <= impact \
				and sim.pos[tg].distance_to(sim.pos[i]) <= sim.reach[i] + sim.rad[tg] + 4.0:
			# the next blow is due within the wind-up: start the swing so its impact frame lands on it
			_play(i, Units3D.ATTACK, impact - sim.cd[i] * rate)
			a_rate[i] = rate
		elif moving:
			var mk := mdl_k[sim.model[i]]
			var r := clampf(v.length() / U / (mk * s * Units3D.WALK_SPEED), 0.55, 2.4)
			if a_clip[i] != Units3D.WALK:
				_play(i, Units3D.WALK, fposmod(i * 0.29, 1.0))
			else:
				a_t[i] += dt * r
		else:
			if a_clip[i] != Units3D.IDLE:
				_play(i, Units3D.IDLE, fposmod(i * 0.37, 2.0))
			else:
				a_t[i] += dt
		a_atk[i] = atk_now
	var p := Units3D.rows(a_clip[i], a_t[i])
	if a_fade[i] > 0.0:
		a_fade[i] = maxf(0.0, a_fade[i] - dt)
		var w := 1.0 - a_fade[i] / FADE
		p = Vector2(Units3D.row(a_from[i], a_from_t[i]) + minf(w, 0.999), Units3D.row(a_clip[i], a_t[i]))
	a_pose[i] = p
	return p


func _process(delta: float) -> void:
	if sim == null:
		return
	_ensure_sheets()
	_ensure_models()
	delta = minf(delta, 0.05)  # like the sim's step: a hitch doesn't fling clips and falls ahead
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
	# the models: how many instances each needs this frame
	var nm := mdl.size()
	var mcount := PackedInt32Array()
	mcount.resize(nm)
	if use3d:
		for q in total:
			if _is_model(L, q * IT):
				mcount[int(L[q * IT + 17])] += 1
	var mbuf: Array = []
	var mfill := PackedInt32Array()
	mfill.resize(nm)
	for m in nm:
		var need := mcount[m]
		var mi: MultiMeshInstance3D = mdl_mmi[m]
		if mi == null:
			mbuf.append(PackedFloat32Array())
			continue
		if need > mdl_cap[m]:
			mdl_cap[m] = maxi(need + 16, mdl_cap[m] * 2)
			mi.multimesh.instance_count = mdl_cap[m]
		mi.multimesh.visible_instance_count = need
		var mb := PackedFloat32Array()
		mb.resize(mdl_cap[m] * STRIDE if need > 0 else 0)
		mbuf.append(mb)
	var cheer_on := core.cheer > 0.0
	for k in ns:
		var need := counts[k] if k < counts.size() else 0
		if need > caps[k]:
			caps[k] = maxi(need + 32, caps[k] * 2)
			mmis[k].multimesh.instance_count = caps[k]
		if need == 0:
			mmis[k].multimesh.visible_instance_count = 0
			continue
		var b := PackedFloat32Array()
		b.resize(caps[k] * STRIDE)
		var wsz: float = float(sim.sheet_world[k] if k < sim.sheet_world.size() else sim.sheet_size[k]) / U  # frame size in world units
		var wq := 0  # sprites written
		for q in need:
			var a := order[start[k] + q] * IT
			var x := L[a] / U
			var z := L[a + 1] / U
			if _is_model(L, a):
				var m := int(L[a + 17])
				_write_model(mbuf[m], mfill[m] * STRIDE, L, a, x, z, delta, cheer_on)
				mfill[m] += 1
				_ring_shadow(L, a, x, z, wsz, rb, sb, rc, sc)
				rc += 1 if int(L[a + 15]) >= 0 else 0
				sc += 1 if L[a + 13] > 0.0 else 0
				continue
			var o := wq * STRIDE
			wq += 1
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
			_ring_shadow(L, a, x, z, wsz, rb, sb, rc, sc)
			rc += 1 if int(L[a + 15]) >= 0 else 0
			sc += 1 if L[a + 13] > 0.0 else 0
		mmis[k].multimesh.visible_instance_count = wq
		if wq > 0:
			mmis[k].multimesh.buffer = b
	for m in nm:
		if mdl_mmi[m] != null and mcount[m] > 0:
			(mdl_mmi[m] as MultiMeshInstance3D).multimesh.buffer = mbuf[m]
	ring_mmi.multimesh.visible_instance_count = rc
	if ring_cap > 0:
		ring_mmi.multimesh.buffer = rb
	shadow_mmi.multimesh.visible_instance_count = sc
	if shadow_cap > 0:
		shadow_mmi.multimesh.buffer = sb


## The ring under a soldier (which side) and his contact shadow, sized like his sprite's.
func _ring_shadow(L: PackedFloat32Array, a: int, x: float, z: float, wsz: float, rb: PackedFloat32Array, sb: PackedFloat32Array, rc: int, sc: int) -> void:
	var side := int(L[a + 15])
	if side >= 0:
		var ro := rc * STRIDE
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


## One model instance: turned to its heading, toppled toward the blow while it falls, lying when down; scaled like its
## sprite (squash and all), its pose from _animate (a corpse lies in its rest pose).
func _write_model(b: PackedFloat32Array, o: int, L: PackedFloat32Array, a: int, x: float, z: float, dt: float, cheer_on: bool) -> void:
	var i := int(L[a + 16])
	var yaw: float
	var pose: Vector2
	if i >= 0:
		var cf := -1.0
		if cheer_on and sim.team[i] == 0 and sim.alive[i] == 1:
			cf = 1.0 if L[a + 10] == 4.0 else 0.0
		pose = _animate(i, dt, cf)
		yaw = core.yaw[i]
	else:
		yaw = L[a + 18]
		var r0 := float(Units3D.clip_rows(Units3D.IDLE)[0])
		pose = Vector2(r0, r0)
	var mk := mdl_k[int(L[a + 17])]
	var s := mk * L[a + 4]
	var sy := mk * L[a + 5]
	var lying := L[a + 10] == 7.0 and L[a + 13] == 0.0
	var ang := PI * 0.5 if lying else absf(L[a + 3])
	var lift := L[a + 2] / U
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
	b[o + 16] = pose.x
	b[o + 17] = pose.y
	b[o + 18] = L[a + 12]
	b[o + 19] = 0.0


func _exit_tree() -> void:
	if is_instance_valid(core):
		core.free()
