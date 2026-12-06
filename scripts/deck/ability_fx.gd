class_name AbilityFx
extends Node3D
## The enemy abilities' effects on the 3D battlefield (and the projectile impacts' smoke and fire), HD-2D style:
## chunky pixel sprites in the lit scene, additive glow for flashes and beams, dithered smoke and dust, light flashes,
## screen shake, a white-out for the nuke. Their flames are the battlefield's own low-poly fire (FireFX): burning ground
## in a timed pool, and the short-lived ones (a flamethrower's jet, an explosion's fireball, a fire pot's splash) in a
## burst pool, each flame written once and played back by the fire's shader.
##
## Lag friendly: every particle is one instance in one of two MultiMeshes (additive and dithered-opaque); its whole life
## (path, size, colour) is written once when it is emitted and played back by the shader (shaders/fx_abil.gdshaderinc)
## from the sim's clock, so a busy frame costs only the emitting. Each pool is a ring buffer with a hard cap (the oldest
## particle makes way), counts drop on Low effects (?lowfx) and when the performance guard steps in, and lights, planes
## and timed calls have small pools of their own.
##
## Fed by BattleSim (its "abil" casts and "boom" impacts, through `sim.fx_sink`); the sim's clock drives everything, so
## hit-stop and slow motion freeze and slow the effects with the fight, and every impact lands with its hit.

# atlas cells (tools/gen_ability_fx.py)
const F_PUFF := 0
const F_PUFF2 := 1
const F_FLAME := 2
const F_SPARK := 3
const F_GLOW := 4
const F_RING := 5
const F_CRATER := 6
const F_SCORCH := 7
const F_ROCK := 8
const F_CLOD := 9
const F_ARROW := 10
const F_SPEAR := 11
const F_BOLT := 12
const F_AXE := 13
const F_TRACER := 14
const F_ROCKET := 15
const F_BALL := 16
const F_GRENADE := 17
const F_LEAF := 18
const F_SPLINTER := 19
const F_HEX := 20
const F_SHARD := 21
const F_CROSS := 22
const F_WISP := 23
const F_DRONE := 24
const F_PARA := 25
const F_DISC := 26
const F_BEAM := 27
const F_BRUSH := 28
const F_PENNANT := 29
const F_SHAFT := 30
const F_GLINT := 31
const F_POOL := 32
const F_GAS := 33
const F_DUSTRING := 34
const F_ARC := 35
const F_RETICLE := 36
const F_FIREBALL := 37
const F_SHELL := 38
const F_STAKE := 39
const F_CASING := 40
const F_BUBBLE := 41
const F_BURST := 42
const F_PUFF3 := 43
# behaviours and modes (see the shader)
const B_SOLID := 0
const B_SMOKE := 1
const B_FIRE := 2
const B_SPARK := 3
const B_FLASH := 4
const B_MARK := 5
const B_PULSE := 6
const B_HOLD := 7
const M_BILL := 0
const M_STRETCH := 1
const M_FLAT := 2
const M_BEAM := 3
const M_COLUMN := 4

const U := WorldScale.U  # sim px per world unit (one source: WorldScale)
const G := -14.0            # gravity on debris (world units / s^2)
const STRIDE := 20          # floats per instance: 12 transform, 4 colour, 4 custom
const CAP_HI := [3600, 3600]  # particles: additive, dithered
const CAP_LO := [1100, 1100]
# the real 3D pieces: mesh -> [cap, emissive, casts a shadow]
const MESHES := {"arrow": [700, false, true], "spear": [200, false, true], "shell": [160, false, true], "rocket": [160, false, true],
	"ball": [64, false, true], "rock": [600, false, true], "blob": [160, false, true], "rope": [48, false, false],
	"ring": [64, true, false], "beam": [96, true, false]}
# sprite cells drawn as meshes instead (on the solid layer, when meshes are on)
const MESH_OF := {F_ARROW: "arrow", F_BOLT: "arrow", F_SPEAR: "spear", F_SHELL: "shell", F_ROCKET: "rocket", F_BALL: "ball",
	F_ROCK: "rock", F_CLOD: "rock"}
const LIGHTS := 4
const BURSTS_HI := 96  # short-lived flames alive at once (a ring: the oldest makes way)
const BURSTS_LO := 32
const PLANES := 4

var field: Node              # DeckField (shake, hit-stop, camera beats, banner); may be null in tests
var sim: BattleSim
var low := false
var quality := 1.0           # particle counts (Low effects and the performance guard lower it)
var now := 0.0
var _rng := RandomNumberGenerator.new()
var meshes_on := true        # real 3D pieces (off on Low effects: sprites stand in)
var _pools: Array[Pool] = [] # 0 additive sprites, 1 dithered sprites
var _mp := {}                # mesh name -> Pool
var _lights: Array[OmniLight3D] = []
var _light_q: Array = []     # [start, end, pos, colour, energy, range]
var _planes: Array = []      # {node, from, vel, t0, t1, h, dive}
var _later: Array = []       # [time, Callable]
var _screen: ColorRect
var fires: FireFX.Pool       # burning ground: the battlefield's own low-poly fire (FireFX), on the sim's clock
var bursts: FireFX.Pool      # the short-lived flames (jets, fireballs, splashes): the same fire, lite, on the same clock
var _scr_q: Array = []       # [start, rise, hold, fall, colour, peak]
var _sfx_last := {}
var _boom_t := 0.0
var _boom_n := 0
var emitted := 0             # particles emitted so far (tests and the benchmark)
var casts := 0


## A capped ring buffer of instances in one MultiMesh, written once per emit and uploaded once per frame.
class Pool:
	var mm: MultiMesh
	var mat: ShaderMaterial
	var buf := PackedFloat32Array()
	var next := 0
	var used := 0
	var dirty := false
	var cap := 0

	func _init(mesh: Mesh, cap_: int, mat_: ShaderMaterial, parent: Node, shadow: bool) -> void:
		cap = cap_
		mat = mat_
		mm = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = true
		mm.mesh = mesh
		mm.instance_count = cap
		mm.visible_instance_count = 0
		mm.custom_aabb = AABB(Vector3(-200, -20, -200), Vector3(400, 120, 400))
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.custom_aabb = mm.custom_aabb
		parent.add_child(mi)
		buf.resize(cap * STRIDE)

	func write(birth: float, life: float, p: Vector3, v: Vector3, s0: float, s1: float, cell: int, beh: int, col: Color,
			mode: int, g: float, drag: float, spin: float, ln: float, seed: float) -> void:
		var k := next
		next = (k + 1) % cap
		used = maxi(used, k + 1)
		dirty = true
		var o := k * STRIDE
		# the transform's rows (basis columns are v, (birth, drag, s0), (s1, spin, ln); origin p); custom (g, life, cell, mode)
		buf[o] = v.x
		buf[o + 1] = birth
		buf[o + 2] = s1
		buf[o + 3] = p.x
		buf[o + 4] = v.y
		buf[o + 5] = drag
		buf[o + 6] = spin
		buf[o + 7] = p.y
		buf[o + 8] = v.z
		buf[o + 9] = s0
		buf[o + 10] = ln
		buf[o + 11] = p.z
		buf[o + 12] = col.r
		buf[o + 13] = col.g
		buf[o + 14] = col.b
		buf[o + 15] = col.a
		buf[o + 16] = g
		buf[o + 17] = life
		buf[o + 18] = float(cell + 64 * beh)
		buf[o + 19] = float(mode) + seed

	func flush(now_: float) -> void:
		if dirty:
			dirty = false
			mm.visible_instance_count = used
			RenderingServer.multimesh_set_buffer(mm.get_rid(), buf)
		mat.set_shader_parameter("now", now_)

	func live(now_: float) -> int:
		var c := 0
		for k in used:
			var o := k * STRIDE
			if buf[o + 1] + buf[o + 17] > now_ and buf[o + 17] > 0.0:
				c += 1
		return c


func setup(field_: Node, sim_: BattleSim) -> AbilityFx:
	field = field_
	sim = sim_
	sim.fx_sink = _on_sim_event
	return self


func _ready() -> void:
	_rng.seed = 4242
	low = (not UIKit.lights_on()) if is_inside_tree() else false  # headless tests build it outside a tree: full quality
	quality = float(Gfx.k("ability")) if is_inside_tree() else 1.0  # (by the graphics preset: Low is the light pools,
	# sprites only)
	meshes_on = not low
	var caps: Array = CAP_LO if low else CAP_HI
	var atlas: Texture2D = load("res://assets/gen/fx/abil_atlas.png") if ResourceLoader.exists("res://assets/gen/fx/abil_atlas.png") else null
	for layer in 2:
		var q := QuadMesh.new()
		q.size = Vector2.ONE
		var mat := ShaderMaterial.new()
		mat.shader = load("res://shaders/fx_abil_add.gdshader" if layer == 0 else "res://shaders/fx_abil_mix.gdshader")
		if atlas:
			mat.set_shader_parameter("atlas", atlas)
		_pools.append(Pool.new(q, caps[layer], mat, self, false))
	if meshes_on:
		var msh: Shader = load("res://shaders/fx_abil_mesh.gdshader")
		for nm in MESHES:
			var M: Array = MESHES[nm]
			var mat2 := ShaderMaterial.new()
			mat2.shader = msh
			mat2.set_shader_parameter("emissive", 1.0 if M[1] else 0.0)
			_mp[nm] = Pool.new(FxMeshes.make(nm), int(M[0]), mat2, self, bool(M[2]))
	fires = FireFX.Pool.new(self, 16 if low else 32)
	bursts = FireFX.Pool.new(self, BURSTS_LO if low else BURSTS_HI, true)
	if not low:
		for k in LIGHTS:
			var L := OmniLight3D.new()
			L.light_energy = 0.0
			L.omni_range = 8.0
			L.shadow_enabled = false
			L.visible = false
			add_child(L)
			_lights.append(L)
	var cl := CanvasLayer.new()
	cl.layer = 4
	add_child(cl)
	_screen = ColorRect.new()
	_screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_screen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_screen.color = Color(1, 1, 1, 0)
	_screen.visible = false
	cl.add_child(_screen)


func _process(_dt: float) -> void:
	if sim == null:
		return
	now = sim.t
	if field and "render_scale" in field:
		quality = float(Gfx.k("ability")) * (1.0 if float(field.get("render_scale")) >= float(Gfx.k("render")) else 0.65)
	# timed calls (sounds, shakes, flashes on impact)
	if not _later.is_empty():
		var keep: Array = []
		for e in _later:
			if float(e[0]) <= now:
				(e[1] as Callable).call()
			else:
				keep.append(e)
		_later = keep
	for P in _pools:
		P.flush(now)
	for nm in _mp:
		(_mp[nm] as Pool).flush(now)
	if fires:
		fires.set_now(now)
	if bursts:
		bursts.set_now(now)
	_tick_lights()
	_tick_planes()
	_tick_screen()


# ------------------------------------------------------------------ the particle pool
## One particle. d: delay from now (s); p, v: world position and velocity; s0 -> s1: size over life; g: gravity on y;
## drag; spin (rad/s, or the fixed angle of a flat mark when there's no spin); ln: stretch length / flat aspect / beam
## width / column height. layer 0 = additive glow, 1 = dithered solid.
func part(layer: int, d: float, life: float, p: Vector3, v: Vector3, s0: float, s1: float, cell: int, beh: int, col: Color,
		mode := M_BILL, g := 0.0, drag := 0.0, spin := 0.0, ln := 0.0, seed := -1.0) -> void:
	if layer == 1 and meshes_on and MESH_OF.has(cell) and mode <= M_STRETCH:
		# a real 3D piece: along its flight (stretched sprites) or tumbling (spinning ones)
		var sz := 0.8 if cell == F_ROCK or cell == F_CLOD else 1.0
		var tint := Color(1, 1, 1, col.a) if cell != F_CLOD and cell != F_ROCK else col
		var sp := spin
		if sp == 0.0 and mode == M_BILL and cell != F_BALL:
			sp = 3.0 if _rng.randf() < 0.5 else -3.0
		_write(_mp[MESH_OF[cell]], d, life, p, v, s0 * sz, s1 * sz, 0, beh, tint, 0 if mode == M_STRETCH else 1, g, drag, sp, ln, seed)
		return
	_write(_pools[layer], d, life, p, v, s0, s1, cell, beh, col, mode, g, drag, spin, ln, seed)


## A real 3D piece (see fx_abil_mesh.gdshader for its modes).
func mesh(nm: String, d: float, life: float, p: Vector3, v: Vector3, s0: float, s1: float, beh: int, col: Color, mode: int,
		g := 0.0, drag := 0.0, spin := 0.0, ln := 0.0) -> bool:
	if not meshes_on or not _mp.has(nm):
		return false
	_write(_mp[nm], d, life, p, v, s0, s1, 0, beh, col, mode, g, drag, spin, ln, -1.0)
	return true


func _write(P: Pool, d: float, life: float, p: Vector3, v: Vector3, s0: float, s1: float, cell: int, beh: int, col: Color,
		mode: int, g: float, drag: float, spin: float, ln: float, seed: float) -> void:
	emitted += 1
	P.write(now + d, life, p, v, s0, s1, cell, beh, col, mode, g, drag, spin, ln, seed if seed >= 0.0 else _rng.randf() * 0.98)


## Particles alive right now in a pool (tests: the pools stay capped).
func live(layer: int) -> int:
	return _pools[layer].live(now)


func capacity(layer: int) -> int:
	return _pools[layer].cap


## Every pool's [live, cap] by name (sprites "add", "mix"; then the meshes).
func pool_stats() -> Dictionary:
	var out := {"add": [live(0), capacity(0)], "mix": [live(1), capacity(1)]}
	for nm in _mp:
		var P: Pool = _mp[nm]
		out[nm] = [P.live(now), P.cap]
	return out


## How many of n to emit at the current quality (at least `least`).
func qn(n: int, least := 1) -> int:
	return maxi(least, int(round(n * quality)))


## Sim px -> world, standing on the terrain (h is the height above the ground there).
static func W(p: Vector2, h := 0.0) -> Vector3:
	var x := p.x / U
	var z := p.y / U
	return Vector3(x, h + gy(x, z), z)


static var _gy_fn := Callable()
static var _gy_looked := false


## The terrain height at world (x, z): Terrain3D.ground_y when the map provides it, else 0. Looked up by name once, so
## this compiles and runs whether or not the terrain class (or its ground_y) exists yet.
static func gy(x: float, z: float) -> float:
	if not _gy_looked:
		_gy_looked = true
		for c in ProjectSettings.get_global_class_list():
			if String(c.get("class", "")) == "Terrain3D":
				var s: Script = load(String(c.get("path", "")))
				if s:
					for m in s.get_script_method_list():
						if String(m.get("name", "")) == "ground_y":
							_gy_fn = Callable(s, "ground_y")
				break
	if _gy_fn.is_valid():
		return float(_gy_fn.call(x, z))
	return 0.0


func _rv(r: float) -> Vector3:
	var a := _rng.randf() * TAU
	return Vector3(cos(a), 0.0, sin(a)) * r * sqrt(_rng.randf())


func _later_call(d: float, c: Callable) -> void:
	if d <= 0.0:
		c.call()
	else:
		_later.append([now + d, c])


# ------------------------------------------------------------------ feel: lights, screen, shake, sound, camera
func light(d: float, p: Vector3, col: Color, energy: float, rng_: float, life: float) -> void:
	if _lights.is_empty():
		return
	if _light_q.size() > 12:
		_light_q.pop_front()
	_light_q.append([now + d, now + d + life, p, col, energy, rng_])


func _tick_lights() -> void:
	if _lights.is_empty():
		return
	var act: Array = []
	var k := 0
	while k < _light_q.size():
		var L: Array = _light_q[k]
		if float(L[1]) < now:
			_light_q.remove_at(k)
			continue
		if float(L[0]) <= now:
			act.append(L)
		k += 1
	act.sort_custom(func(a, b): return float(a[4]) > float(b[4]))
	for i in _lights.size():
		var o := _lights[i]
		if i < act.size():
			var L: Array = act[i]
			var u := clampf((now - float(L[0])) / maxf(0.01, float(L[1]) - float(L[0])), 0.0, 1.0)
			o.visible = true
			o.position = L[2]
			o.light_color = L[3]
			o.light_energy = float(L[4]) * (1.0 - u) * (1.0 - u)
			o.omni_range = float(L[5])
		elif o.visible:
			o.visible = false


## A full-screen wash: rise to `peak` over `rise` s, hold, fall (a white-out, a darkened sky).
func screen(d: float, col: Color, peak: float, rise: float, hold: float, fall: float) -> void:
	_scr_q.append([now + d, rise, hold, fall, col, peak])


func _tick_screen() -> void:
	if _screen == null:
		return
	var best := 0.0
	var col := Color.WHITE
	var k := 0
	while k < _scr_q.size():
		var S: Array = _scr_q[k]
		var e := now - float(S[0])
		var tot := float(S[1]) + float(S[2]) + float(S[3])
		if e > tot:
			_scr_q.remove_at(k)
			continue
		k += 1
		if e < 0.0:
			continue
		var a := 0.0
		if e < float(S[1]):
			a = e / maxf(0.001, float(S[1]))
		elif e < float(S[1]) + float(S[2]):
			a = 1.0
		else:
			a = 1.0 - (e - float(S[1]) - float(S[2])) / maxf(0.001, float(S[3]))
		a *= float(S[5])
		if a > best:
			best = a
			col = S[4]
	best = floor(best * 16.0 + 0.5) / 16.0  # stepped, like a 16-bit console's palette fade
	_screen.visible = best > 0.003
	_screen.color = Color(col, best)


func shake(d: float, amount: float) -> void:
	if field == null or amount <= 0.0:
		return
	_later_call(d, func(): field.set("shake", maxf(float(field.get("shake")), amount)))


func hitstop(d: float, s: float) -> void:
	if field == null:
		return
	_later_call(d, func(): field.set("hitstop", maxf(float(field.get("hitstop")), s)))


## The Sound autoload (absent when headless tests run a bare SceneTree).
static func audio() -> Node:
	var ml := Engine.get_main_loop()
	return (ml as SceneTree).root.get_node_or_null("Sound") if ml is SceneTree else null


func sfx(d: float, name: String, db := 0.0, pitch := 1.0) -> void:
	_later_call(d, func():
		var t := Time.get_ticks_msec() / 1000.0
		if t - float(_sfx_last.get(name, -9.0)) < 0.12:
			return
		_sfx_last[name] = t
		var snd := audio()
		if snd:
			snd.call("sfx", name, db, 0.06, pitch))


# ------------------------------------------------------------------ sim events
func _on_sim_event(ev: Dictionary) -> void:
	match str(ev["k"]):
		"abil":
			play(ev)
		"boom":
			boom(ev["pos"], float(ev["r"]), int(ev["kind"]))


## An ordinary projectile's impact (bombs, shells, fireballs, spit): a small 3D burst under the 2D ring. Rate-limited:
## a cannonade of hundreds draws a few dozen.
func boom(p: Vector2, r: float, kind: int) -> void:
	if now - _boom_t > 0.25:
		_boom_t = now
		_boom_n = 0
	_boom_n += 1
	if _boom_n > (3 if low else 6):
		return
	var w := W(p)
	var s := clampf(r / 24.0, 0.5, 1.6)
	match kind:
		7, 8:  # bombs and boss blasts
			explosion(0.0, w, s * 0.8, false)
		4:  # fire: a splash of the field's fire, licking up and burning out
			for k in qn(2):
				flame(0.0, w + _rv(0.3 * s), 0.3 * s, 0.85 * s * _rng.randf_range(0.85, 1.15), 0.5 + _rng.randf() * 0.3, _rng.randf() * TAU, 0.25 * s, 0.5)
			light(0.0, w + Vector3(0, 0.6, 0), Color(1, 0.6, 0.25), 2.0, 5.0, 0.35)
		3:  # spit
			for k in qn(5):
				part(1, 0.0, 0.6, w + Vector3(0, 0.2, 0), _rv(2.0) + Vector3(0, 2.5, 0), 0.18, 0.08, F_BUBBLE, B_SOLID, Color(0.55, 0.95, 0.35), M_BILL, G * 0.7)
		_:
			dust(0.0, w, qn(4), 0.5 * s, Color(0.7, 0.64, 0.54))


# ------------------------------------------------------------------ primitives
## Smoke rising: n puffs around p, size s, rising `rise` units/s, for `life` s.
func smoke(d: float, p: Vector3, n: int, s: float, col: Color, rise := 0.8, spread := 0.4, life := 2.6) -> void:
	for k in n:
		var dd := d + _rng.randf() * 0.25
		part(1, dd, life * _rng.randf_range(0.7, 1.2), p + _rv(spread) + Vector3(0, s * 0.3, 0), Vector3(_rng.randf_range(-0.2, 0.3), rise * _rng.randf_range(0.6, 1.2), _rng.randf_range(-0.2, 0.2)),
			s * 0.6, s * _rng.randf_range(1.5, 2.3), F_PUFF if k % 2 == 0 else F_PUFF3, B_SMOKE, col.lightened(_rng.randf() * 0.12), M_BILL, 0.0, 0.6, _rng.randf_range(-0.6, 0.6))


## Dust kicked out along the ground from p.
func dust(d: float, p: Vector3, n: int, s: float, col: Color, speed := 2.5) -> void:
	for k in n:
		var a := _rng.randf() * TAU
		var v := Vector3(cos(a), 0.0, sin(a)) * speed * _rng.randf_range(0.5, 1.0) + Vector3(0, _rng.randf_range(0.3, 0.9), 0)
		part(1, d, _rng.randf_range(0.7, 1.2), p + Vector3(0, 0.15, 0), v, s * 0.5, s * _rng.randf_range(1.2, 1.8), F_PUFF2, B_SMOKE, col, M_BILL, 0.0, 2.8)


func sparks(d: float, p: Vector3, n: int, col: Color, speed := 4.0, up := 2.0, size := 0.12) -> void:
	for k in n:
		var v := _rv(speed) + Vector3(0, up * _rng.randf_range(0.5, 1.3), 0)
		part(0, d, _rng.randf_range(0.3, 0.6), p, v, size, size * 0.3, F_SPARK, B_SPARK, col, M_STRETCH, G * 0.6, 0.5, 0.0, size * 2.5)


func debris(d: float, p: Vector3, n: int, cell: int, col: Color, speed := 3.0, up := 4.0, size := 0.16, life := 1.1) -> void:
	for k in n:
		var v := _rv(speed) + Vector3(0, up * _rng.randf_range(0.6, 1.2), 0)
		part(1, d, life * _rng.randf_range(0.8, 1.2), p + Vector3(0, 0.2, 0), v, size, size, cell, B_SOLID, col, M_BILL, G, 0.3, _rng.randf_range(-12, 12))


## A flat mark on the ground (crater, scorch, pool, ring).
func mark(d: float, p: Vector3, cell: int, size: float, life: float, col: Color, layer := 1, beh := B_MARK, s1 := -1.0, aspect := 1.0, ang := -1.0) -> void:
	part(layer, d, life, Vector3(p.x, gy(p.x, p.z), p.z), Vector3.ZERO, size, s1 if s1 > 0.0 else size, cell, beh, col, M_FLAT, 0.0, 0.0, 0.0, aspect,
		(ang / TAU) if ang >= 0.0 else -1.0)


## A shock ring racing out across the ground.
func ring(d: float, p: Vector3, r0: float, r1: float, life: float, col: Color, cell := F_RING, layer := 0) -> void:
	# a glowing ring is real geometry (a torus racing out over the ground); dust rings stay sprites
	var g := gy(p.x, p.z)
	if layer == 0 and cell == F_RING and mesh("ring", d, life, Vector3(p.x, g + 0.08, p.z), Vector3.ZERO, r0 * 2.0, r1 * 2.0, B_FLASH, col, 2, 0.0, 0.0, 0.0, 0.5):
		return
	part(layer, d, life, Vector3(p.x, g, p.z), Vector3.ZERO, r0 * 2.0, r1 * 2.0, cell, B_FLASH, col, M_FLAT)


func flash(d: float, p: Vector3, size: float, col: Color, life := 0.25) -> void:
	part(0, d, life, p, Vector3.ZERO, size * 0.4, size, F_DISC, B_FLASH, col, M_BILL)


## An explosion: white flash, a fireball, sparks, flung clods, a crater, smoke; a light and a little shake.
func explosion(d: float, p: Vector3, s: float, big := true, crater := true) -> void:
	var c := p + Vector3(0, 0.35 * s, 0)
	flash(d, c, 2.2 * s, Color(2.0, 1.8, 1.4), 0.18)
	# the fireball: a knot of the field's fire bursting up and out, rising as it cools to dark red
	for k in qn(5 if big else 4, 3):
		flame(d + k * 0.025, p + _rv(0.2 * s), 0.5 * s * _rng.randf_range(0.85, 1.1), 1.2 * s * _rng.randf_range(0.85, 1.15),
			_rng.randf_range(0.5, 0.75), _rng.randf() * TAU, 0.6 * s * _rng.randf_range(0.3, 1.0), 0.8)
	sparks(d, c, qn(10 if big else 5), Color(2.0, 1.4, 0.6), 4.5 * s, 3.0 * s)
	debris(d, p, qn(7 if big else 4), F_CLOD, Color(0.75, 0.62, 0.48), 2.6 * s, 4.5 * s, 0.13 * s)
	smoke(d + 0.15, p, qn(6 if big else 3), 0.9 * s, Color(0.32, 0.3, 0.3), 0.9, 0.4 * s, 3.2 if big else 2.2)
	dust(d, p, qn(5 if big else 3), 0.7 * s, Color(0.66, 0.6, 0.5), 3.0 * s)
	if crater:
		mark(d, p, F_CRATER, 1.3 * s, 14.0 if not low else 6.0, Color(1, 1, 1))
		mark(d, p, F_SCORCH, 2.0 * s, 12.0 if not low else 5.0, Color(1, 1, 1, 0.8))
	light(d, c + Vector3(0, 0.6, 0), Color(1.0, 0.62, 0.3), 4.0 * s, 7.0 * s, 0.4)


## A ballistic shot from a to b, flying T s, peaking `apex` units above the straight line; returns the landing velocity.
func lob(d: float, a: Vector3, b: Vector3, T: float, apex: float, cell: int, size: float, col: Color, stretch := 0.0, layer := 1, spin := 0.0) -> Vector3:
	var g := -8.0 * apex / maxf(0.01, T * T) if apex > 0.0 else 0.0
	var v0 := (b - a) / T - Vector3(0, 0.5 * g * T, 0)
	var mode := M_STRETCH if stretch > 0.0 else M_BILL
	part(layer, d, T, a, v0, size, size, cell, B_SOLID, col, mode, g, 0.0, spin, stretch)
	return v0 + Vector3(0, g * T, 0)


## Puffs left along a lob's path (a smoke trail, embers): n puffs between launch and landing.
func lob_trail(d: float, a: Vector3, b: Vector3, T: float, apex: float, n: int, cell: int, beh: int, layer: int, col: Color, s0: float, s1: float, life: float) -> void:
	var g := -8.0 * apex / maxf(0.01, T * T) if apex > 0.0 else 0.0
	var v0 := (b - a) / T - Vector3(0, 0.5 * g * T, 0)
	for k in n:
		var u := (k + 0.5) / n * T
		var p := a + v0 * u + Vector3(0, 0.5 * g * u * u, 0)
		part(layer, d + u, life, p, Vector3(0, 0.25, 0) + _rv(0.15), s0, s1, cell, beh, col, M_BILL, 0.0, 1.0)


## A projectile along any path (points pts at times ts, relative to d): one particle per leg, each gliding to the next.
func path(d: float, pts: Array, ts: Array, cell: int, size: float, col: Color, stretch := 0.0, layer := 1, trail_cell := -1, trail_col := Color.WHITE, trail_s := 0.3, trail_life := 1.4) -> void:
	for k in pts.size() - 1:
		var a: Vector3 = pts[k]
		var b: Vector3 = pts[k + 1]
		var dt := maxf(0.005, float(ts[k + 1]) - float(ts[k]))
		part(layer, d + float(ts[k]), dt, a, (b - a) / dt, size, size, cell, B_SOLID, col, M_STRETCH if stretch > 0.0 else M_BILL, 0.0, 0.0, 0.0, stretch)
		if trail_cell >= 0 and (k % 2 == 0 or quality > 0.8):
			part(1 if trail_cell != F_SPARK else 0, d + float(ts[k]), trail_life * _rng.randf_range(0.8, 1.2), a, Vector3(0, 0.3, 0) + _rv(0.2), trail_s * 0.5, trail_s * 1.8,
				trail_cell, B_SMOKE if trail_cell != F_SPARK else B_SPARK, trail_col, M_BILL, 0.0, 1.0)


## A beam from a to b (additive): width w, life s.
func beam(d: float, a: Vector3, b: Vector3, life: float, w: float, col: Color, cell := F_BEAM, beh := B_FLASH) -> void:
	if beh == B_HOLD:
		# a rope or chain: a lit 3D line
		if mesh("rope", d, life, a, b - a, 1.0, 1.0, B_HOLD, col, 3, 0.0, 0.0, 0.0, w):
			return
	elif cell == F_BEAM:
		# the beam's hot core is a real tube; the sprite around it is its glow
		mesh("beam", d, life, a, b - a, 1.0, 1.0 if beh != B_FLASH else 0.2, beh, col, 3, 0.0, 0.0, 0.0, w * 0.3)
	part(0, d, life, a, b - a, 1.0, 1.0 if beh != B_FLASH else 0.2, cell, beh, col, M_BEAM, 0.0, 0.0, 0.0, w)


## A column of light standing on p (upright, turning to face the camera).
func column(d: float, p: Vector3, height: float, w0: float, w1: float, life: float, col: Color, beh := B_FLASH, cell := F_SHAFT) -> void:
	if height >= 6.0 and beh == B_FLASH:
		# a great shaft of light from the sky: a real column, haloed by the sprite
		mesh("beam", d, life, Vector3(p.x, 0.0, p.z), Vector3.ZERO, w0 * 0.45, w1 * 0.45, beh, col, 4, 0.0, 0.0, 0.0, height)
	part(0, d, life, Vector3(p.x, 0.0, p.z), Vector3.ZERO, w0, w1, cell, beh, col, M_COLUMN, 0.0, 0.0, 0.0, height)


## A lit 3D cloud blob (the mushroom cloud's billows, a great smoke column): grows from s0 to s1 and turns slowly.
func blob(d: float, life: float, p: Vector3, v: Vector3, s0: float, s1: float, col: Color, drag := 0.5) -> bool:
	return mesh("blob", d, life, p, v, s0, s1, B_SMOKE, col, 5, 0.0, drag)


func fire_patch(d: float, p: Vector3, r: float, dur: float) -> void:
	mark(d, p, F_POOL, r * 2.2, dur + 0.6, Color(1.6, 0.7, 0.2, 0.7), 0, B_PULSE)
	mark(d, p, F_SCORCH, r * 2.4, dur + 8.0, Color(1, 1, 1, 0.85))
	# the flames: the field's low-poly fire (FireFX), a few standing in the patch for as long as it burns
	if fires:
		for k in clampi(int(round(r * 2.5)), 1, 4):
			var fp := p + (_rv(r * 0.55) if k > 0 else Vector3.ZERO)
			fires.add(Vector3(fp.x, gy(fp.x, fp.z), fp.z), clampf(r * 0.4, 0.18, 0.7), clampf(r * 1.5, 0.5, 2.0) * _rng.randf_range(0.8, 1.1),
				now + d + k * 0.12, now + d + dur, _rng.randf())
	var n := qn(int(dur * 5.0), 3)
	for k in n:
		var dd := d + dur * float(k) / n
		if k % 3 == 0:
			part(1, dd + 0.3, 2.2, p + _rv(r * 0.6) + Vector3(0, 0.6, 0), Vector3(0.15, 0.8, 0), r * 0.4, r * 1.0, F_PUFF, B_SMOKE, Color(0.2, 0.18, 0.18), M_BILL, 0.0, 0.5)
	light(d, p + Vector3(0, 0.6, 0), Color(1, 0.55, 0.2), 1.6, 4.0, dur)


## A short-lived flame (FireFX's burst pool): its foot at p (on the ground: its height is the terrain's), r across and h
## tall at its fullest, for `life` s from d; it flies `travel` units along the ground heading `ang` and rises by `rise`
## of its height as it burns out.
func flame(d: float, p: Vector3, r: float, h: float, life: float, ang: float, travel := 0.0, rise := 0.5, y := -INF) -> void:
	if bursts == null:
		return
	emitted += 1
	var at := Vector3(p.x, gy(p.x, p.z) if y == -INF else y, p.z)
	bursts.add_burst(at, r, h, now + d, now + d + life, _rng.randf(), Vector2.from_angle(ang), travel, rise)


## A muzzle flash with its smoke (guns of every age).
func muzzle(d: float, p: Vector3, dir: Vector3, s := 1.0, smoke_col := Color(0.86, 0.85, 0.82)) -> void:
	part(0, d, 0.09, p + dir * 0.2 * s, Vector3.ZERO, 0.25 * s, 0.6 * s, F_BURST, B_FLASH, Color(2.2, 1.8, 0.9), M_BILL)
	for k in qn(3, 1):
		part(1, d + 0.03, _rng.randf_range(1.6, 2.6), p + dir * (0.3 + 0.2 * k) * s, dir * 1.2 * s + Vector3(0, 0.35, 0) + _rv(0.2), 0.3 * s, 0.9 * s, F_PUFF, B_SMOKE, smoke_col, M_BILL, 0.0, 1.2)


# ------------------------------------------------------------------ casts
## Draw one cast (a BattleSim "abil" event): its recipe by the ability's `fx`, plus sound, shake and the boss banner.
func play(ev: Dictionary) -> void:
	var S := AbilityBook.spec(str(ev["id"]))
	if S.is_empty():
		return
	casts += 1
	var fxn := str(S.get("fx", ""))
	var from: Vector2 = ev["from"]
	if (ev.get("srcs", PackedVector2Array()) as PackedVector2Array).is_empty():
		ev["srcs"] = PackedVector2Array([from])  # a lone caster (a boss) fires it all himself
	var to: Vector2 = ev["to"]
	var pts: Array = ev["pts"]
	for s in S.get("sfx", []):
		sfx(float(s[2]) if (s as Array).size() > 2 else 0.0, str(s[0]), float(s[1]))
	var dark := float(S.get("dark", 0.0))
	if dark > 0.0:
		var last := 0.0
		for p in pts:
			last = maxf(last, float(p[0]))
		screen(0.0, Color(0.05, 0.04, 0.1), dark, 0.8, maxf(0.5, last - 0.6), 1.6)
	if bool(ev.get("ult", false)):
		_ult_intro(ev, S)
	elif sim and bool(sim.abil_demo.get("follow", false)) and field and field.has_method("cam_beat"):
		# the showcase (?demo=fight&abil=...): the camera leans in on each cast
		var last := 0.0
		for p in pts:
			last = maxf(last, float(p[0]))
		var big := bool(S.get("big", false))
		field.call("cam_beat", (from + to) * 0.5, last + 1.6, 0.9, 0.85 if big else 0.55, 0.5)
	var sh := float(S.get("shake", 0.0))
	if sh > 0.0 and not pts.is_empty():
		var first := 99.0
		for p in pts:
			first = minf(first, float(p[0]))
		shake(first, sh)
	match fxn:
		"rocks", "spears", "arrows", "fire_arrows", "pilum", "javelins", "sling", "bolts", "axes", "longbow", "feint", "musket", "hooks", "horns", "arcane", "grenades":
			_volley(ev, S, fxn)
		"boulder", "tank", "missile", "rpg", "satchel":
			_shells(ev, S, fxn)
		"leap", "jump":
			_leap(ev, S, fxn)
		"cannonball":
			_skip(ev, S)
		"barrage", "mortar", "rockets", "micro", "drones", "flak", "lightning", "holy_column", "para", "traps":
			_strikes(ev, S, fxn)
		"tracers", "laser", "laser_big", "solar_lance":
			_sweep(ev, S, fxn)
		"ballista", "rail", "sniper", "solar":
			_line(ev, S, fxn)
		"greek_fire", "flame", "fireship", "grapeshot", "handgonne", "pike", "acid", "plasma":
			_cone(ev, S, fxn)
		"beast", "chariot", "elephant", "lance", "bayonet", "ink", "teleport":
			_charge(ev, S, fxn)
		"drums", "war_cry", "rage", "shield_glint", "square", "hex", "holy", "holy_banner", "totem", "nanite", "resupply", "medic", "rally":
			_aura(ev, S, fxn)
		"gas", "curse", "fire_patch", "smoke_screen", "nanite_cloud":
			_cloud(ev, S, fxn)
		"roar", "emp", "kick":
			_pulse(ev, S, fxn)
		"strafe", "strafe_red", "bomber", "napalm":
			_flyover(ev, S, fxn)
		"nuke":
			_nuke(ev, S)
		"orbital":
			_orbital(ev, S)
		_:
			for p in pts:
				explosion(float(p[0]), W(p[1]), 0.6, false, false)


## A boss ultimate: the banner, a horn, the music ducks, the camera leans in.
func _ult_intro(ev: Dictionary, S: Dictionary) -> void:
	if field == null:
		return
	if field.has_method("_banner"):
		field.call("_banner", str(ev.get("title", S.get("name", ""))), "Boss ultimate: %s" % str(S.get("name", "")))
	var snd := audio()
	if snd:
		snd.call("sfx", "horn", -2.0)
		snd.set("_duck_t", 2.5)
	if field.has_method("cam_beat"):
		var last := 0.0
		for p in ev["pts"]:
			last = maxf(last, float(p[0]))
		field.call("cam_beat", ev["to"], last + 2.0, 0.7, 1.35, 0.42)


const VOLLEY := {
	# cell, size, stretch, apex (per 100 px), layer, colour, spin, what's left where it lands
	"arrows": [F_ARROW, 0.12, 0.5, 1.6, 1, Color(1, 1, 1), 0.0, "stick"],
	"longbow": [F_ARROW, 0.12, 0.55, 2.6, 1, Color(1, 1, 1), 0.0, "stick"],
	"fire_arrows": [F_ARROW, 0.12, 0.5, 1.6, 1, Color(1, 0.9, 0.7), 0.0, "fire"],
	"feint": [F_ARROW, 0.12, 0.45, 0.8, 1, Color(1, 1, 1), 0.0, "stick"],
	"spears": [F_SPEAR, 0.12, 0.8, 1.1, 1, Color(1, 1, 1), 0.0, "stick"],
	"pilum": [F_SPEAR, 0.12, 0.75, 0.9, 1, Color(1, 1, 1), 0.0, "stick"],
	"javelins": [F_SPEAR, 0.11, 0.65, 1.0, 1, Color(1, 1, 1), 0.0, "stick"],
	"horns": [F_SPEAR, 0.11, 0.65, 1.0, 1, Color(1, 1, 1), 0.0, "stick"],
	"bolts": [F_BOLT, 0.12, 0.35, 0.35, 1, Color(1, 1, 1), 0.0, "stick"],
	"rocks": [F_ROCK, 0.24, 0.0, 1.3, 1, Color(1, 1, 1), 9.0, "dust"],
	"sling": [F_ROCK, 0.13, 0.0, 0.8, 1, Color(1, 1, 1), 12.0, "dust"],
	"axes": [F_AXE, 0.3, 0.0, 1.0, 1, Color(1, 1, 1), 16.0, "spark"],
	"hooks": [F_AXE, 0.26, 0.0, 0.7, 1, Color(0.8, 0.8, 0.85), 10.0, "rope"],
	"grenades": [F_GRENADE, 0.26, 0.0, 1.1, 1, Color(1, 1, 1), 10.0, "boom"],
	"arcane": [F_GLOW, 0.35, 0.0, 0.7, 0, Color(1.2, 0.5, 2.0), 0.0, "arcane"],
	"musket": [F_TRACER, 0.08, 0.5, 0.0, 0, Color(2.0, 1.7, 0.9), 0.0, "puff"],
}


func _volley(ev: Dictionary, S: Dictionary, fxn: String) -> void:
	var V: Array = VOLLEY[fxn]
	var srcs: PackedVector2Array = ev["srcs"]
	var T := float(S.get("t", 1.0))
	var dir: Vector2 = ev["dir"]
	var d3 := Vector3(dir.x, 0.0, dir.y)
	var pts: Array = ev["pts"]
	var stride := 1 if quality > 0.8 else 2
	if fxn == "musket":
		# a rolling bank of powder smoke along the firing line, a flash at every musket
		for k in srcs.size():
			var sp := W(srcs[k], 0.55)
			muzzle(_rng.randf() * float(S.get("stagger", 0.2)), sp, d3, 1.0)
		for k in qn(srcs.size() * 3, 3):
			var sp := W(srcs[k % srcs.size()], 0.4) + _rv(0.4) + d3 * 0.4
			part(1, 0.05 + _rng.randf() * 0.3, _rng.randf_range(3.5, 5.0), sp, d3 * 0.5 + Vector3(0.1, 0.15, 0), 0.5, 1.6, F_PUFF3, B_SMOKE, Color(0.88, 0.87, 0.84), M_BILL, 0.0, 0.5)
	elif fxn == "feint":
		for k in mini(srcs.size(), qn(6)):
			dust(0.0, W(srcs[k]), 2, 0.6, Color(0.7, 0.64, 0.52), 1.8)
	elif fxn == "horns":
		# the horns: dust sweeping round both flanks of the target
		var c := W(ev["to"])
		for side in [-1.0, 1.0]:
			for k in qn(8, 3):
				var a := (float(k) / 8.0) * PI * 0.8
				var off: Vector3 = Vector3(d3.z, 0, -d3.x) * side * 2.6
				var p: Vector3 = c + off.rotated(Vector3.UP, side * a) - d3 * 0.5
				dust(k * 0.06, p, 1, 0.7, Color(0.72, 0.6, 0.45), 1.2)
	for k in range(0, pts.size(), stride):
		var P: Array = pts[k]
		var land := W(P[1])
		var dl := float(P[0])
		var t0 := maxf(0.0, dl - T)
		var fl := dl - t0
		var sp2 := W(srcs[k % srcs.size()], 0.7) + _rv(0.15)
		var dist := sp2.distance_to(land) * U / 100.0
		var apex := float(V[3]) * maxf(0.5, dist)
		var vl := lob(t0, sp2, land + Vector3(0, 0.08, 0), fl, apex, V[0], V[1], V[5], V[2], V[4], float(V[6]) * (1.0 if k % 2 == 0 else -1.0))
		match str(V[7]):
			"stick":
				var vd := vl.normalized()
				part(1, dl, _rng.randf_range(5.0, 8.0) if not low else 3.0, land - vd * float(V[2]) * 0.3 + Vector3(0, 0.05, 0), vd * 0.001, V[1], V[1], V[0], B_HOLD, V[5], M_STRETCH, 0.0, 0.0, 0.0, V[2])
				if k % 3 == 0:
					dust(dl, land, 1, 0.3, Color(0.7, 0.64, 0.52), 1.0)
			"fire":
				lob_trail(t0, sp2, land, fl, apex, 3, F_FLAME, B_FIRE, 0, Color(1, 1, 1), 0.12, 0.2, 0.3)
				var vd2 := vl.normalized()
				part(1, dl, 4.0, land - vd2 * 0.15, vd2 * 0.001, V[1], V[1], V[0], B_HOLD, Color(0.4, 0.3, 0.25), M_STRETCH, 0.0, 0.0, 0.0, V[2])
				if k % 3 == 0:
					fire_patch(dl, land, 0.35, 2.5)
			"dust":
				dust(dl, land, 2, 0.35, Color(0.7, 0.64, 0.52), 1.4)
				debris(dl, land, 1, F_ROCK, Color(0.9, 0.9, 0.9), 1.2, 2.0, 0.1, 0.6)
			"spark":
				sparks(dl, land + Vector3(0, 0.2, 0), 3, Color(2, 1.8, 1.2), 2.0, 1.5)
				part(1, dl, 4.0, land + Vector3(0, 0.12, 0), Vector3(0.001, 0, 0), V[1], V[1], V[0], B_HOLD, V[5], M_BILL, 0.0, 0.0, 0.0, 0.0, 0.1)
			"rope":
				beam(t0, sp2, land, fl + 0.5, 0.05, Color(0.45, 0.35, 0.25), F_BEAM, B_HOLD)
				sparks(dl, land + Vector3(0, 0.2, 0), 2, Color(2, 1.8, 1.2), 1.5, 1.0)
			"boom":
				lob_trail(t0, sp2, land, fl, apex, 4, F_SPARK, B_SPARK, 0, Color(2.0, 1.4, 0.5), 0.08, 0.02, 0.25)
				explosion(dl, land, 0.55, false, true)
			"arcane":
				lob_trail(t0, sp2, land, fl, apex, 5, F_SPARK, B_SPARK, 0, Color(1.4, 0.7, 2.2), 0.1, 0.02, 0.4)
				flash(dl, land + Vector3(0, 0.3, 0), 1.0, Color(1.4, 0.6, 2.2), 0.3)
				ring(dl, land, 0.1, 0.8, 0.4, Color(1.2, 0.5, 2.0))
				light(dl, land + Vector3(0, 0.5, 0), Color(0.8, 0.4, 1.0), 2.0, 4.0, 0.3)
			"puff":
				dust(dl, land, 1, 0.3, Color(0.7, 0.64, 0.52), 1.2)
				if k % 2 == 0:
					sparks(dl, land + Vector3(0, 0.25, 0), 2, Color(2, 1.6, 0.8), 1.2, 1.0, 0.08)
	if fxn in ["arrows", "longbow", "fire_arrows"] and not pts.is_empty():
		# the volley leaves the bows as one: a flicker of bowstrings along the line
		for k in mini(srcs.size(), 6):
			part(0, 0.0, 0.15, W(srcs[k], 0.8), Vector3.ZERO, 0.15, 0.3, F_GLINT, B_FLASH, Color(1.5, 1.5, 1.3))


func _shells(ev: Dictionary, S: Dictionary, fxn: String) -> void:
	var from := W(ev["from"], 0.7)
	var dir: Vector2 = ev["dir"]
	var d3 := Vector3(dir.x, 0.0, dir.y)
	var T := float(S.get("t", 1.0))
	for P in ev["pts"]:
		var dl := float(P[0])
		var land := W(P[1])
		var t0 := maxf(0.0, dl - T)
		var fl := dl - t0
		var r := float(P[2]) / U
		match fxn:
			"boulder":
				# a creaking throw, a big stone tumbling high over the field, its shadow growing below, a crater
				var apex := 5.0 + from.distance_to(land) * 0.15
				lob(t0, from + Vector3(0, 0.6, 0), land, fl, apex, F_ROCK, 0.75, Color(1, 1, 1), 0.0, 1, 5.0)
				part(1, t0, fl, land, Vector3.ZERO, 0.2, 1.4, F_DISC, B_SOLID, Color(0, 0, 0, 0.55), M_FLAT)
				explosion(dl, land, 0.9, true, true)
				debris(dl, land, qn(10), F_ROCK, Color(0.85, 0.85, 0.85), 3.5, 5.0, 0.22, 1.4)
				ring(dl, land, 0.2, r * 2.2, 0.6, Color(0.75, 0.68, 0.55, 0.9), F_DUSTRING, 1)
				hitstop(dl, 0.05)
			"tank":
				muzzle(0.0, from + d3 * 0.6, d3, 1.8, Color(0.55, 0.53, 0.5))
				flash(0.0, from + d3 * 0.9, 1.2, Color(2.4, 1.9, 1.0), 0.12)
				light(0.0, from + d3, Color(1, 0.7, 0.35), 3.0, 6.0, 0.2)
				part(0, t0, fl, from + d3 * 0.8, (land + Vector3(0, 0.3, 0) - from - d3 * 0.8) / fl, 0.1, 0.1, F_TRACER, B_SOLID, Color(2.5, 2.0, 1.0), M_STRETCH, 0.0, 0.0, 0.0, 0.9)
				explosion(dl, land, 1.0, true, true)
				ring(dl, land, 0.2, r * 2.0, 0.45, Color(0.8, 0.7, 0.55, 0.8), F_DUSTRING, 1)
			"missile", "rpg":
				var pa: Array = []
				var ta: Array = []
				var nseg := 14 if fxn == "missile" else 6
				var start := from + d3 * 0.3 + Vector3(0, 0.4, 0)
				for k in nseg + 1:
					var u := float(k) / nseg
					var p := start.lerp(land + Vector3(0, 0.2, 0), u)
					if fxn == "missile":
						# climbs, corkscrews, dives
						p.y += sin(u * PI) * (3.0 + start.distance_to(land) * 0.15)
						var sw := Vector3(d3.z, 0, -d3.x) * cos(u * TAU * 2.0) * 0.5 * sin(u * PI) + Vector3(0, sin(u * TAU * 2.0) * 0.4 * sin(u * PI), 0)
						p += sw
					pa.append(p)
					ta.append(fl * (u * u * 0.3 + u * 0.7) if fxn == "missile" else fl * u)
				path(t0, pa, ta, F_ROCKET, 0.16, Color(1, 1, 1), 0.5, 1, F_PUFF, Color(0.85, 0.84, 0.82), 0.35, 2.2 if fxn == "missile" else 1.2)
				path(t0, pa, ta, F_GLOW, 0.22, Color(2.4, 1.4, 0.5), 0.0, 0)
				if fxn == "rpg":
					# the back-blast: a cone of smoke and grit behind the launcher
					for k in qn(8, 3):
						part(1, t0, _rng.randf_range(1.0, 1.8), from, -d3 * _rng.randf_range(3.0, 5.0) + _rv(1.2) + Vector3(0, 0.5, 0), 0.3, 1.0, F_PUFF, B_SMOKE, Color(0.8, 0.78, 0.74), M_BILL, 0.0, 2.5)
					flash(t0, from - d3 * 0.3, 0.8, Color(2.2, 1.6, 0.8), 0.12)
				explosion(dl, land, 1.0 if fxn == "missile" else 0.8, true, true)
				if float(S.get("burn", 0.0)) > 0.0:
					fire_patch(dl + 0.2, land, r * 0.6, float(S["burn"]))
			"satchel":
				lob(t0, from, land, fl, 1.2, F_GRENADE, 0.3, Color(0.8, 0.7, 0.55), 0.0, 1, 8.0)
				lob_trail(t0, from, land, fl, 1.2, 4, F_SPARK, B_SPARK, 0, Color(2.0, 1.3, 0.4), 0.08, 0.02, 0.25)
				part(0, dl - 0.6, 0.6, land + Vector3(0, 0.15, 0), Vector3.ZERO, 0.12, 0.2, F_SPARK, B_PULSE, Color(2.0, 1.2, 0.4))
				explosion(dl, land, 1.1, true, true)
				debris(dl, land, qn(10), F_CLOD, Color(0.7, 0.58, 0.44), 3.0, 7.0, 0.18, 1.5)
				smoke(dl + 0.2, land, qn(6), 1.3, Color(0.45, 0.4, 0.34), 1.2, 0.6, 3.6)


func _leap(ev: Dictionary, S: Dictionary, fxn: String) -> void:
	var from := W(ev["from"])
	var P: Array = ev["pts"][0]
	var land := W(P[1])
	var dl := float(P[0])
	var T := float(S.get("t", 0.7))
	var t0 := maxf(0.0, dl - T)
	dust(t0, from, qn(6), 0.6, Color(0.72, 0.65, 0.52), 2.0)
	if fxn == "jump":
		lob_trail(t0, from + Vector3(0, 0.4, 0), land + Vector3(0, 0.4, 0), dl - t0, 2.5, 8, F_FLAME, B_FIRE, 0, Color(0.8, 0.9, 1.4), 0.25, 0.4, 0.4)
	else:
		lob_trail(t0, from + Vector3(0, 0.5, 0), land + Vector3(0, 0.5, 0), dl - t0, 2.0, 6, F_PUFF2, B_SMOKE, 1, Color(0.8, 0.75, 0.66), 0.2, 0.5, 0.6)
	ring(dl, land, 0.2, float(P[2]) / U * 1.8, 0.5, Color(0.75, 0.68, 0.55, 0.9), F_DUSTRING, 1)
	ring(dl, land, 0.1, float(P[2]) / U * 1.3, 0.3, Color(1.6, 1.4, 1.0))
	dust(dl, land, qn(10), 0.8, Color(0.72, 0.65, 0.52), 3.5)
	debris(dl, land, qn(6), F_CLOD, Color(0.75, 0.62, 0.48), 2.5, 4.0, 0.14)
	mark(dl, land, F_CRATER, 1.2, 10.0, Color(1, 1, 1))
	hitstop(dl, 0.05)


func _skip(ev: Dictionary, S: Dictionary) -> void:
	var from := W(ev["from"], 0.6)
	var dir: Vector2 = ev["dir"]
	var d3 := Vector3(dir.x, 0.0, dir.y)
	var pts: Array = ev["pts"]
	var lanes := int(ev.get("lanes", 1))
	var per := maxi(1, pts.size() / maxi(1, lanes))
	for l in lanes:
		var seg: Array = pts.slice(l * per, (l + 1) * per)
		if seg.is_empty():
			continue
		var first: Array = seg[0]
		var t_first := float(first[0])
		var T := float(S.get("t", 0.5))
		var t0 := maxf(0.0, t_first - T)
		var gun := from + Vector3(d3.z, 0, -d3.x) * (l - (lanes - 1) / 2.0) * 1.7
		muzzle(t0, gun + d3 * 0.5, d3, 2.0, Color(0.9, 0.88, 0.84))
		flash(t0, gun + d3 * 0.7, 1.0, Color(2.4, 1.8, 0.9), 0.12)
		light(t0, gun + d3, Color(1, 0.7, 0.35), 3.0, 6.0, 0.25)
		var prev := gun + d3 * 0.6
		var tp := t0
		for P in seg:
			var land := W(P[1])
			var dl := float(P[0])
			lob(tp, prev, land + Vector3(0, 0.12, 0), maxf(0.05, dl - tp), 0.15 + prev.distance_to(land) * 0.06, F_BALL, 0.22, Color(1, 1, 1), 0.0, 1, 0.0)
			# each bounce throws up a spray of dirt
			debris(dl, land, qn(6, 2), F_CLOD, Color(0.75, 0.62, 0.48), 1.5, 4.5, 0.12, 0.9)
			for k in qn(3, 1):
				part(1, dl, _rng.randf_range(0.8, 1.3), land + Vector3(0, 0.2, 0), d3 * 2.0 + Vector3(0, 1.5, 0) + _rv(0.8), 0.3, 0.9, F_PUFF2, B_SMOKE, Color(0.72, 0.64, 0.52), M_BILL, 0.0, 2.5)
			mark(dl, land, F_SCORCH, 0.7, 8.0, Color(0.6, 0.5, 0.4, 0.8), 1, B_MARK, -1.0, 1.8, atan2(d3.z, d3.x))
			prev = land + Vector3(0, 0.12, 0)
			tp = dl
		lob(tp, prev, prev + d3 * 1.5 - Vector3(0, 0.1, 0), 0.25, 0.1, F_BALL, 0.22, Color(1, 1, 1), 0.0, 1, 0.0)


func _strikes(ev: Dictionary, S: Dictionary, fxn: String) -> void:
	var from := W(ev["from"], 0.6)
	var srcs: PackedVector2Array = ev["srcs"]
	var pts: Array = ev["pts"]
	var T := float(S.get("t", 1.4))
	if bool(S.get("flare", false)):
		# the spotter's red smoke marks the target
		var tp := W(ev["to"])
		for k in qn(10, 4):
			part(1, k * 0.15, 2.8, tp + Vector3(0, 0.2, 0), Vector3(0.2, 1.1, 0) + _rv(0.2), 0.2, 0.9, F_PUFF, B_SMOKE, Color(0.95, 0.3, 0.25), M_BILL, 0.0, 0.4)
		part(0, 0.0, T + 1.0, tp + Vector3(0, 0.15, 0), Vector3.ZERO, 0.2, 0.2, F_GLOW, B_PULSE, Color(2.0, 0.4, 0.3))
	if fxn == "para":
		_plane(0.0, ev["to"], ev["dir"], 1.6, 3.5, "transport")
	for k in pts.size():
		var P: Array = pts[k]
		var dl := float(P[0])
		var land := W(P[1])
		var r := float(P[2]) / U
		match fxn:
			"barrage":
				# a shell screams in, a fireball, a crater and a tall column of smoke that lingers
				part(1, dl - 0.35, 0.35, land + Vector3(-1.0, 9.0, -1.5), Vector3(1.0, -9.0, 1.5) / 0.35, 0.14, 0.14, F_SHELL, B_SOLID, Color(1, 1, 1), M_STRETCH, 0.0, 0.0, 0.0, 0.5)
				explosion(dl, land, 1.1, true, true)
				for q in qn(6, 2):
					part(1, dl + 0.2 + q * 0.25, _rng.randf_range(4.5, 6.5), land + _rv(0.3) + Vector3(0, 0.5, 0), Vector3(0.25, 1.4, 0.05), 0.6, 2.4, F_PUFF3, B_SMOKE, Color(0.3, 0.28, 0.27), M_BILL, 0.0, 0.25)
				shake(dl, 3.0)
			"mortar":
				var sp := W(srcs[k % srcs.size()], 0.5)
				muzzle(maxf(0.0, dl - T), sp, Vector3(0, 1, 0), 0.9)
				lob(maxf(0.0, dl - T), sp, land, minf(T, dl), 6.0, F_SHELL, 0.12, Color(1, 1, 1), 0.0, 1)
				explosion(dl, land, 0.75, false, true)
			"rockets", "micro":
				var sp := W(srcs[k % srcs.size()], 0.7)
				var t0 := maxf(0.0, dl - T)
				var pa: Array = []
				var ta: Array = []
				var ns := 8
				var apex := 3.5 if fxn == "rockets" else 1.6
				for q in ns + 1:
					var u := float(q) / ns
					var p := sp.lerp(land, u) + Vector3(0, sin(u * PI) * apex, 0)
					if fxn == "micro":
						p += Vector3(cos(u * TAU * 1.5 + k), sin(u * TAU * 1.5 + k), 0) * 0.3 * sin(u * PI)
					pa.append(p)
					ta.append((dl - t0) * u)
				path(t0, pa, ta, F_ROCKET, 0.13 if fxn == "rockets" else 0.09, Color(1, 1, 1), 0.4, 1, F_PUFF, Color(0.88, 0.87, 0.84), 0.3 if fxn == "rockets" else 0.18, 2.4 if fxn == "rockets" else 1.2)
				path(t0, pa, ta, F_GLOW, 0.18, Color(2.4, 1.4, 0.5), 0.0, 0)
				if k % 3 == 0:
					flash(t0, sp, 0.6, Color(2.2, 1.6, 0.8), 0.1)
				explosion(dl, land, 0.75 if fxn == "rockets" else 0.5, false, k % 2 == 0)
			"drones":
				var sp := W(srcs[k % srcs.size()], 1.2)
				var t0 := maxf(0.0, dl - T)
				var hov := land + Vector3(_rng.randf_range(-1, 1), 3.0, _rng.randf_range(-1, 1))
				path(t0, [sp, hov, land + Vector3(0, 0.2, 0)], [0.0, (dl - t0) * 0.7, dl - t0], F_DRONE, 0.32, Color(1, 1, 1), 0.0, 1, F_SPARK, Color(1.2, 1.6, 2.2), 0.08, 0.3)
				explosion(dl, land, 0.55, false, k % 2 == 0)
			"flak":
				var air := land + Vector3(0, 2.4 + _rng.randf() * 1.0, 0)
				flash(dl, air, 1.0, Color(2.2, 1.6, 0.8), 0.12)
				part(1, dl, 2.5, air, Vector3(0.2, 0.15, 0), 0.6, 1.4, F_PUFF3, B_SMOKE, Color(0.16, 0.15, 0.15), M_BILL, 0.0, 0.5)
				sparks(dl, air, qn(6, 2), Color(2.0, 1.5, 0.7), 2.5, -1.0)
				dust(dl + 0.3, land, 2, 0.35, Color(0.7, 0.64, 0.52), 1.0)
			"lightning", "holy_column":
				var holy := fxn == "holy_column"
				var col := Color(2.6, 2.2, 1.2) if holy else Color(1.6, 1.9, 2.8)
				if holy:
					column(dl - 0.5, land, 26.0, 0.3, 0.6, 0.55, Color(1.2, 1.0, 0.5, 0.6), B_PULSE)
					column(dl, land, 30.0, r * 1.6, r * 0.4, 0.9, col)
					for q in qn(12, 4):
						part(0, dl + _rng.randf() * 0.4, 1.2, land + _rv(r), Vector3(0, 2.2, 0), 0.12, 0.04, F_GLINT, B_SPARK, col)
				else:
					var top := land + Vector3(_rng.randf_range(-1, 1), 14.0, _rng.randf_range(-1, 1))
					for q in 3:
						var mid := top.lerp(land, 0.5) + _rv(1.0)
						beam(dl + q * 0.05, top, mid, 0.08, 0.6, col, F_ARC)
						beam(dl + q * 0.05, mid, land, 0.08, 0.6, col, F_ARC)
				flash(dl, land + Vector3(0, 0.4, 0), r * 2.0, col, 0.2)
				ring(dl, land, 0.1, r * 1.4, 0.4, col)
				mark(dl, land, F_SCORCH, r * 1.6, 9.0, Color(1, 1, 1, 0.8))
				sparks(dl, land + Vector3(0, 0.2, 0), qn(6, 2), col, 3.0, 2.0)
				light(dl, land + Vector3(0, 1.0, 0), Color(col.r, col.g, col.b).clamp() if false else Color(0.7, 0.8, 1.0) if not holy else Color(1.0, 0.9, 0.6), 6.0, 8.0, 0.35)
				if k == 0:
					screen(dl, Color(0.9, 0.95, 1.0), 0.35 if not holy else 0.25, 0.03, 0.03, 0.25)
			"para":
				var start := land + Vector3(_rng.randf_range(-0.6, 0.6), 9.0, _rng.randf_range(-0.6, 0.6))
				var fall := minf(T, dl)
				part(1, dl - fall, fall, start, (land + Vector3(0, 0.55, 0) - start) / fall, 0.7, 0.7, F_PARA, B_SOLID, Color(1, 1, 1), M_BILL, 0.0, 0.0, 0.0)
				dust(dl, land, 3, 0.5, Color(0.72, 0.65, 0.52), 1.5)
				part(1, dl, 1.0, land + Vector3(0, 0.3, 0), Vector3(0.3, -0.2, 0), 0.7, 0.7, F_PARA, B_SOLID, Color(1, 1, 1, 0.9), M_BILL, -0.6, 0.0, 1.2)
			"traps":
				for q in 3:
					part(1, dl + q * 0.03, 1.4, land + _rv(0.4) - Vector3(0, 0.3, 0), Vector3(0, 2.2, 0), 0.35, 0.35, F_STAKE, B_HOLD, Color(1, 1, 1), M_BILL, -9.0, 4.0)
				dust(dl, land, 3, 0.4, Color(0.55, 0.45, 0.32), 1.2)
				debris(dl, land, 3, F_LEAF, Color(1, 1, 1), 1.5, 3.0, 0.12)


func _sweep(ev: Dictionary, S: Dictionary, fxn: String) -> void:
	var from := W(ev["from"], 0.6)
	var dir: Vector2 = ev["dir"]
	var d3 := Vector3(dir.x, 0.0, dir.y)
	var pts: Array = ev["pts"]
	var big := fxn in ["laser_big", "solar_lance"]
	var col := Color(2.6, 0.5, 0.4)
	if fxn == "solar_lance":
		col = Color(2.8, 2.0, 0.6)
	elif fxn == "laser" and int(ev.get("src", 0)) % 2 == 1:
		col = Color(0.5, 1.8, 2.8)
	var src := from + d3 * 0.4 + Vector3(0, 0.3 if not big else 1.2, 0)
	if fxn != "tracers":
		part(0, 0.0, float(S.get("tele_t", 0.4)) + 0.1, src, Vector3.ZERO, 0.2, 0.9 if big else 0.5, F_GLOW, B_SPARK, col)
	for k in pts.size():
		var P: Array = pts[k]
		var dl := float(P[0])
		var hit := W(P[1], 0.15)
		if fxn == "tracers":
			for q in 2:
				var tdl := maxf(0.0, dl - 0.12 + q * 0.06)
				part(0, tdl, 0.12, src, (hit + _rv(0.3) - src) / 0.12, 0.07, 0.07, F_TRACER, B_SOLID, Color(2.6, 1.8, 0.6), M_STRETCH, 0.0, 0.0, 0.0, 0.8)
			if k % 2 == 0:
				part(0, maxf(0.0, dl - 0.12), 0.06, src + d3 * 0.2, Vector3.ZERO, 0.2, 0.35, F_BURST, B_FLASH, Color(2.4, 1.9, 0.9))
				part(1, maxf(0.0, dl - 0.12), 0.6, src, Vector3(d3.z, 1.5, -d3.x) * 1.5, 0.06, 0.06, F_CASING, B_SOLID, Color(1, 1, 1), M_BILL, G, 0.0, 14.0)
			dust(dl, W(P[1]), 1, 0.35, Color(0.72, 0.65, 0.52), 1.2)
			sparks(dl, hit, 1, Color(2.0, 1.6, 0.8), 1.5, 1.2, 0.08)
		else:
			# the beam holds on each point a moment, scorching a line across the ground
			var step := float(S.get("dur", 1.0)) / maxf(1.0, pts.size() - 1.0)
			beam(dl, src, hit, step * 1.6, 0.35 if big else 0.18, col, F_BEAM, B_SOLID)
			beam(dl, src, hit, step * 1.6, 0.9 if big else 0.45, Color(col, 0.35), F_BEAM, B_SOLID)
			mark(dl, W(P[1]), F_SCORCH, 0.8 if big else 0.5, 9.0, Color(1, 1, 1, 0.9))
			mark(dl, W(P[1]), F_GLOW, 0.7 if big else 0.45, 1.6, Color(col, 0.8), 0, B_MARK)
			sparks(dl, hit, qn(3, 1), col, 2.0, 1.5, 0.09)
			if k % 3 == 0:
				smoke(dl + 0.1, W(P[1]), 1, 0.4, Color(0.3, 0.28, 0.28), 0.6, 0.1, 1.6)
				light(dl, hit + Vector3(0, 0.4, 0), Color(col.r / 3.0, col.g / 3.0, col.b / 3.0), 2.0, 4.0, step * 3.0)


func _line(ev: Dictionary, S: Dictionary, fxn: String) -> void:
	var from := W(ev["from"], 0.6)
	var dir: Vector2 = ev["dir"]
	var d3 := Vector3(dir.x, 0.0, dir.y)
	var pts: Array = ev["pts"]
	if pts.is_empty():
		return
	var dl := float(pts[0][0])
	var far := W(pts[-1][1], 0.4)
	var aim := float(S.get("tele_t", 0.0)) + float(S.get("t", 0.0))
	match fxn:
		"ballista":
			part(1, maxf(0.0, dl - 0.25), 0.25 + 0.4, from, (far - from) / 0.25, 0.16, 0.16, F_SPEAR, B_SOLID, Color(1, 1, 1), M_STRETCH, 0.0, 0.0, 0.0, 1.1)
			for P in pts:
				dust(dl, W(P[1]), 1, 0.4, Color(0.72, 0.65, 0.52), 1.5)
			part(1, dl + 0.25, 6.0, far - d3 * 0.3, d3 * 0.001 + Vector3(0, -0.0004, 0), 0.16, 0.16, F_SPEAR, B_HOLD, Color(1, 1, 1), M_STRETCH, 0.0, 0.0, 0.0, 1.1)
		"sniper":
			# a glint from the scope while it aims, then a crack and a tracer
			part(0, 0.0, aim, from + Vector3(0, 0.25, 0), Vector3.ZERO, 0.25, 0.45, F_GLINT, B_PULSE, Color(2.4, 2.4, 2.0))
			muzzle(dl, from + d3 * 0.3, d3, 0.8)
			part(0, dl - 0.05, 0.06, from, (far - from) / 0.06, 0.06, 0.06, F_TRACER, B_SOLID, Color(2.6, 2.4, 1.6), M_STRETCH, 0.0, 0.0, 0.0, 1.5)
			sparks(dl, far, 3, Color(2.0, 1.6, 1.0), 2.0, 1.5)
			dust(dl, W(pts[-1][1]), 2, 0.3, Color(0.72, 0.65, 0.52), 1.2)
		"rail", "solar":
			var col := Color(1.2, 1.8, 2.8) if fxn == "rail" else Color(2.8, 2.1, 0.8)
			# charge: light gathering at the muzzle; a thin aiming line; then the shot, all at once, end to end
			for k in qn(10, 4):
				var o := _rv(1.2) + Vector3(0, _rng.randf_range(-0.5, 0.8), 0)
				part(0, k * aim / 10.0, 0.35, from + o, -o / 0.35, 0.1, 0.04, F_SPARK, B_SPARK, col)
			part(0, 0.0, aim, from + d3 * 0.3, Vector3.ZERO, 0.1, 0.8, F_GLOW, B_SPARK, col)
			beam(0.0, from, far, aim, 0.05, Color(col, 0.6), F_BEAM, B_PULSE)
			beam(dl, from, far, 0.35, 0.6, col, F_BEAM, B_FLASH)
			beam(dl, from, far, 0.6, 1.6, Color(col, 0.4), F_BEAM, B_FLASH)
			flash(dl, from + d3 * 0.3, 1.4, col, 0.2)
			light(dl, from.lerp(far, 0.5), Color(col.r / 3.0, col.g / 3.0, col.b / 3.0), 5.0, 10.0, 0.4)
			for P in pts:
				var p := W(P[1])
				ring(dl, p + Vector3(0, 0.05, 0), 0.1, 0.9, 0.35, col)
				dust(dl, p, 1, 0.5, Color(0.75, 0.7, 0.6), 2.0)
				mark(dl, p, F_SCORCH, 0.6, 8.0, Color(1, 1, 1, 0.8))


func _cone(ev: Dictionary, S: Dictionary, fxn: String) -> void:
	var from := W(ev["from"], 0.55)
	var dir: Vector2 = ev["dir"]
	var d3 := Vector3(dir.x, 0.0, dir.y)
	var ln := float(S.get("len", 60.0)) / U
	var ang := float(S.get("ang", 0.5))
	var dur := float(S.get("dur", 0.5))
	var t0 := float(S.get("tele_t", 0.0))
	var pts: Array = ev["pts"]
	var burn := float(S.get("burn", 0.0))
	match fxn:
		"greek_fire", "flame", "fireship", "acid":
			var acid := fxn == "acid"
			# the jet: acid in blobs; fire in the field's own low-poly flames (fewer, each a whole fire), each born at
			# the nozzle and flying out along the cone, growing, rising a little and burning out where it lands
			var n := qn(int(36 * dur) + 10, 8) if acid else qn(int(18 * dur) + 6, 5)
			var a0 := atan2(dir.y, dir.x)
			for k in n:
				var a := _rng.randf_range(-ang, ang) * 0.5
				if acid:
					var v := d3.rotated(Vector3.UP, a) * ln / 0.55 * _rng.randf_range(0.7, 1.05)
					part(1, t0 + dur * k / n, 0.55, from, v + Vector3(0, 2.0, 0), 0.16, 0.12, F_BUBBLE, B_SOLID, Color(0.6, 1.0, 0.35), M_BILL, -7.0, 0.5)
				else:
					flame(t0 + dur * k / n, from, 0.32, 0.8 * _rng.randf_range(0.85, 1.15), 0.55, a0 - a, ln * _rng.randf_range(0.7, 1.0), 0.3, from.y - 0.4)
			light(t0, from + d3, Color(1, 0.55, 0.2) if not acid else Color(0.5, 1.0, 0.4), 3.0, 6.0, dur + 0.3)
			if burn > 0.0:
				for k in range(0, pts.size(), 2):
					var P: Array = pts[k]
					if acid:
						mark(float(P[0]), W(P[1]), F_POOL, float(P[2]) / U * 1.8, burn, Color(0.5, 1.2, 0.3, 0.8), 0, B_PULSE)
					else:
						fire_patch(float(P[0]), W(P[1]), float(P[2]) / U * 0.8, burn)
			smoke(t0 + dur, from + d3 * ln * 0.6, qn(5), 0.8, Color(0.22, 0.2, 0.2), 1.0, ln * 0.3, 3.0)
		"grapeshot", "handgonne":
			var srcs: PackedVector2Array = ev["srcs"]
			var guns := [from] if fxn == "grapeshot" else []
			if fxn == "handgonne":
				for s in srcs:
					guns.append(W(s, 0.55))
			for g in guns:
				muzzle(t0, (g as Vector3) + d3 * 0.4, d3, 1.6 if fxn == "grapeshot" else 1.0, Color(0.9, 0.88, 0.84))
				flash(t0, (g as Vector3) + d3 * 0.6, 1.0, Color(2.4, 1.8, 0.9), 0.1)
			for k in qn(22, 8):
				var a := _rng.randf_range(-ang, ang) * 0.5
				var g2: Vector3 = guns[k % guns.size()]
				var v := d3.rotated(Vector3.UP, a) * ln / 0.18 * _rng.randf_range(0.8, 1.05)
				part(0, t0, 0.18, g2 + d3 * 0.3, v, 0.05, 0.05, F_TRACER, B_SOLID, Color(2.4, 1.8, 0.8), M_STRETCH, 0.0, 0.0, 0.0, 0.35)
			for P in pts:
				dust(float(P[0]), W(P[1]), 1, 0.4, Color(0.72, 0.65, 0.52), 1.5)
			light(t0, from + d3, Color(1, 0.7, 0.35), 3.0, 7.0, 0.2)
		"pike":
			for P in pts:
				dust(float(P[0]), W(P[1]), 2, 0.45, Color(0.72, 0.65, 0.52), 2.0)
				part(0, float(P[0]), 0.25, W(P[1], 0.6), Vector3.ZERO, 0.15, 0.35, F_GLINT, B_FLASH, Color(2.2, 2.2, 2.0))
		"plasma":
			var col := Color(0.8, 1.2, 2.8)
			for q in 5:
				var a := -ang * 0.5 + ang * q / 4.0
				beam(t0 + dur * q / 5.0, from, from + d3.rotated(Vector3.UP, a) * ln, 0.15, 0.35, col, F_BEAM, B_FLASH)
			for P in pts:
				sparks(float(P[0]), W(P[1], 0.4), 2, col, 2.0, 1.0)
			light(t0, from + d3, Color(0.4, 0.6, 1.0), 3.0, 5.0, 0.3)


func _charge(ev: Dictionary, S: Dictionary, fxn: String) -> void:
	var from := W(ev["from"])
	var dir: Vector2 = ev["dir"]
	var d3 := Vector3(dir.x, 0.0, dir.y)
	var pts: Array = ev["pts"]
	var side := Vector3(d3.z, 0, -d3.x)
	for k in pts.size():
		var P: Array = pts[k]
		var dl := float(P[0])
		var p := W(P[1])
		match fxn:
			"beast", "elephant", "chariot", "lance", "bayonet":
				var big := fxn == "elephant"
				dust(dl, p, qn(3 if not big else 5, 2), 0.7 if not big else 1.1, Color(0.74, 0.66, 0.52), 1.6)
				if fxn in ["beast", "elephant"]:
					mark(dl, p, F_ARC, 0.9 if not big else 1.4, 7.0, Color(0.15, 0.12, 0.1, 0.85), 1, B_MARK, -1.0, 0.5, _rng.randf() * TAU)
				if big:
					shake(dl, 3.0)
					debris(dl, p, 2, F_CLOD, Color(0.75, 0.62, 0.48), 1.5, 3.0, 0.14)
				if fxn == "chariot":
					sparks(dl, p + side * 0.4 + Vector3(0, 0.3, 0), 3, Color(2.2, 1.8, 1.0), 2.0, 1.2)
					sparks(dl, p - side * 0.4 + Vector3(0, 0.3, 0), 3, Color(2.2, 1.8, 1.0), 2.0, 1.2)
				if fxn == "lance" and k % 2 == 1:
					debris(dl, p + Vector3(0, 0.5, 0), 3, F_SPLINTER, Color(1, 1, 1), 2.0, 2.5, 0.12)
					part(1, dl, 0.8, p + Vector3(0, 1.1, 0), d3 * 2.0 + Vector3(0, 0.6, 0), 0.25, 0.25, F_PENNANT, B_SOLID, Color(1, 1, 1), M_BILL, -2.0, 1.0, 3.0)
				if fxn == "bayonet":
					part(0, dl, 0.2, p + Vector3(0, 0.6, 0), Vector3.ZERO, 0.12, 0.3, F_GLINT, B_FLASH, Color(2.2, 2.2, 2.0))
			"ink":
				pass
			"teleport":
				pass
	if fxn == "ink" and not pts.is_empty():
		# one brush stroke across the ground, a white flash at either end, a smear of ink in the air
		var a := from
		var b := W(pts[-1][1])
		var mid := a.lerp(b, 0.5)
		var ln := a.distance_to(b)
		var t1 := float(pts[-1][0])
		mark(t1, mid, F_BRUSH, ln * 1.1, 3.0, Color(1, 1, 1), 1, B_MARK, -1.0, 0.22, atan2(d3.z, d3.x))
		beam(t1 - 0.1, a + Vector3(0, 0.6, 0), b + Vector3(0, 0.6, 0), 0.4, 0.5, Color(0.05, 0.05, 0.08), F_BRUSH, B_SOLID)
		flash(0.0, a + Vector3(0, 0.5, 0), 0.8, Color(2.0, 2.0, 2.0), 0.15)
		flash(t1, b + Vector3(0, 0.5, 0), 1.2, Color(2.0, 2.0, 2.0), 0.2)
		for k in qn(6, 2):
			part(1, t1, 1.2, a.lerp(b, _rng.randf()) + Vector3(0, 0.5, 0), _rv(0.6) + Vector3(0, 0.4, 0), 0.12, 0.05, F_LEAF, B_SOLID, Color(1.0, 0.6, 0.7), M_BILL, -0.8, 0.5, 4.0)
	elif fxn == "teleport" and not pts.is_empty():
		var b := W(pts[-1][1])
		var t1 := float(pts[-1][0])
		var col := Color(0.6, 1.4, 2.8)
		for q in 4:
			part(0, q * 0.03, 0.5, from + Vector3(0, 0.45, 0), Vector3(0, 0.3, 0), 0.5, 0.2, F_WISP, B_SPARK, Color(col, 0.6))
		flash(0.0, from + Vector3(0, 0.5, 0), 1.0, col, 0.2)
		beam(0.0, from + Vector3(0, 0.5, 0), b + Vector3(0, 0.5, 0), t1 + 0.15, 0.1, col, F_BEAM, B_FLASH)
		flash(t1, b + Vector3(0, 0.5, 0), 1.4, col, 0.25)
		ring(t1, b, 0.1, 1.2, 0.35, col)
		sparks(t1, b + Vector3(0, 0.4, 0), qn(8, 3), col, 2.5, 1.5)


func _aura(ev: Dictionary, S: Dictionary, fxn: String) -> void:
	var from := W(ev["from"])
	var rs := float(ev.get("r", S.get("r", 50.0)))  # (the king's army-wide auras pass their own reach)
	var r := rs / U
	var dur := float(ev.get("dur", S.get("dur", 4.0)))
	var who: Array = []
	if sim:
		for j in sim.units_in(ev["from"], rs, int(ev.get("team", 1))):
			if who.size() >= int(ev.get("who", 12)):
				break
			who.append(W(sim.pos[j]))
	if who.is_empty():
		who.append(from)
	match fxn:
		"drums", "rally":
			for q in 3:
				ring(q * 0.35, from, 0.2, r, 0.7, Color(0.8, 0.7, 0.5, 0.85) if fxn == "drums" else Color(1.6, 1.3, 0.5), F_DUSTRING if fxn == "drums" else F_RING, 1 if fxn == "drums" else 0)
			if fxn == "rally":
				part(1, 0.0, dur, from + Vector3(0, 1.3, 0), Vector3.ZERO, 0.45, 0.45, F_PENNANT, B_SOLID, Color(1, 1, 1))
			for p in who:
				part(0, _rng.randf() * 0.4, 0.5, (p as Vector3) + Vector3(0, 1.1, 0), Vector3(0, 0.8, 0), 0.12, 0.2, F_GLINT, B_FLASH, Color(2.0, 1.7, 0.8))
		"war_cry", "rage":
			var col := Color(2.2, 0.45, 0.25)
			ring(0.0, from, 0.2, r, 0.45, col)
			for p in who:
				column(_rng.randf() * 0.2, p as Vector3, 1.4, 0.5, 0.7, dur * (0.8 if fxn == "rage" else 0.4), Color(col, 0.35), B_PULSE, F_SHAFT)
				for q in (3 if fxn == "rage" else 1):
					part(0, _rng.randf() * dur * 0.6, 0.8, (p as Vector3) + _rv(0.2) + Vector3(0, 0.3, 0), Vector3(0, 1.2, 0), 0.08, 0.02, F_SPARK, B_SPARK, Color(2.2, 0.8, 0.3))
		"shield_glint", "square", "hex":
			var hex := fxn == "hex"
			var col := Color(0.6, 1.6, 2.6) if hex else Color(2.2, 2.1, 1.8)
			for p in who:
				var c := (p as Vector3) + Vector3(0, 0.5, 0)
				if hex:
					part(0, _rng.randf() * 0.2, dur, c, Vector3.ZERO, 0.9, 0.9, F_HEX, B_PULSE, Color(col, 0.7))
					for q in qn(4, 2):
						part(1, dur, 0.6, c + _rv(0.3), _rv(2.0) + Vector3(0, 1.5, 0), 0.12, 0.12, F_SHARD, B_SOLID, Color(0.6, 0.9, 1.0), M_BILL, G * 0.6, 0.0, 10.0)
				else:
					for q in 3:
						part(0, _rng.randf() * dur * 0.8, 0.25, c + _rv(0.25) + Vector3(0, 0.2, 0), Vector3.ZERO, 0.08, 0.35, F_GLINT, B_FLASH, col)
			if fxn == "square":
				ring(0.0, from, r * 0.3, r, 0.5, Color(2.0, 1.8, 1.2))
		"holy", "holy_banner", "totem":
			var col := Color(2.4, 2.0, 1.0) if fxn != "totem" else Color(0.8, 2.2, 1.0)
			if fxn == "totem":
				part(1, 0.0, dur, from + Vector3(0, 0.6, 0) - Vector3(Vector2(ev["dir"]).x, 0, Vector2(ev["dir"]).y) * 0.5, Vector3.ZERO, 0.7, 0.7, F_STAKE, B_HOLD, Color(1, 1, 1))
				part(0, 0.0, dur, from + Vector3(0, 1.0, 0), Vector3.ZERO, 0.9, 1.0, F_GLOW, B_PULSE, Color(col, 0.6))
			for p in who:
				if fxn == "holy_banner" or fxn == "holy":
					column(_rng.randf() * 0.3, p as Vector3, 6.0, 0.5, 0.7, dur * 0.6, Color(col, 0.45), B_PULSE)
				for q in 2:
					part(0, _rng.randf() * dur * 0.6, 1.4, (p as Vector3) + _rv(0.3) + Vector3(0, 0.2, 0), Vector3(0, 0.9, 0), 0.25, 0.1, F_WISP, B_SPARK, col)
			light(0.0, from + Vector3(0, 1.5, 0), Color(1.0, 0.9, 0.6) if fxn != "totem" else Color(0.5, 1.0, 0.6), 2.5, r * 2.0, dur * 0.6)
		"nanite":
			for p in who:
				var tgt := (p as Vector3) + Vector3(0, 0.5, 0)
				for q in qn(4, 2):
					var a := from + Vector3(0, 0.8, 0) + _rv(0.4)
					var mid := a.lerp(tgt, 0.5) + Vector3(0, 0.8, 0) + _rv(0.5)
					path(q * 0.08, [a, mid, tgt], [0.0, 0.35, 0.7], F_SPARK, 0.1, Color(1.8, 1.9, 2.1), 0.0, 0)
				part(0, 0.7, 0.8, tgt, Vector3(0, 0.6, 0), 0.5, 0.3, F_GLOW, B_FLASH, Color(1.2, 1.3, 1.5))
		"resupply", "medic":
			var col := Color(0.9, 2.2, 0.9) if fxn == "medic" else Color(2.2, 2.0, 1.2)
			if fxn == "medic":
				for q in qn(6, 3):
					part(1, q * 0.2, 2.4, from + Vector3(0, 0.3, 0), Vector3(0.2, 1.0, 0) + _rv(0.2), 0.2, 0.8, F_PUFF, B_SMOKE, Color(0.95, 0.95, 0.95), M_BILL, 0.0, 0.4)
			else:
				part(1, 0.0, dur, from + Vector3(0.6, 0.25, 0), Vector3.ZERO, 0.45, 0.45, F_GRENADE, B_HOLD, Color(0.8, 0.65, 0.4))
			for p in who:
				part(0, _rng.randf() * 0.8, 1.2, (p as Vector3) + Vector3(0, 0.9, 0), Vector3(0, 0.6, 0), 0.2, 0.2, F_CROSS, B_SPARK, col)


func _cloud(ev: Dictionary, S: Dictionary, fxn: String) -> void:
	var from := W(ev["from"], 0.6)
	var P: Array = ev["pts"][0]
	var c := W(P[1])
	var dl := float(P[0])
	var r := float(P[2]) / U
	var dur := float(S.get("dur", 4.0))
	var col := Color(0.62, 0.72, 0.3)
	match fxn:
		"curse":
			col = Color(0.5, 0.3, 0.6)
		"smoke_screen":
			col = Color(0.9, 0.9, 0.88)
		"nanite_cloud":
			col = Color(0.75, 0.78, 0.82)
	if fxn == "fire_patch":
		lob(0.0, from, c, dl, 1.6, F_STAKE, 0.3, Color(1, 1, 1), 0.0, 1, 9.0)
		lob_trail(0.0, from, c, dl, 1.6, 5, F_FLAME, B_FIRE, 0, Color(1, 1, 1), 0.15, 0.25, 0.3)
		fire_patch(dl, c, r * 0.9, dur)
		return
	# a canister or burst lands, then the cloud rolls over the ground and drifts
	if fxn != "nanite_cloud":
		lob(0.0, from, c, dl, 1.4, F_GRENADE, 0.24, Color(0.7, 0.75, 0.6), 0.0, 1, 9.0)
		flash(dl, c + Vector3(0, 0.3, 0), 0.6, Color(1.6, 1.6, 1.2), 0.12)
	var n := qn(int(dur * 4.0) + 6, 5)
	var drift := Vector3(0.25, 0.0, 0.08)
	for k in n:
		var dd := dl + dur * 0.8 * float(k) / n
		part(1, dd, _rng.randf_range(2.5, 3.5), c + _rv(r * 0.9) + Vector3(0, 0.3, 0), drift + Vector3(0, 0.12, 0) + _rv(0.2), r * 0.4, r * _rng.randf_range(0.9, 1.3), F_GAS, B_SMOKE, col.lightened(_rng.randf() * 0.15), M_BILL, 0.0, 0.3, _rng.randf_range(-0.4, 0.4))
	if fxn == "nanite_cloud":
		for k in qn(30, 10):
			part(0, dl + _rng.randf() * dur, 0.8, c + _rv(r) + Vector3(0, _rng.randf_range(0.1, 1.0), 0), _rv(1.5), 0.08, 0.03, F_SPARK, B_SPARK, Color(1.6, 1.7, 2.0))


func _pulse(ev: Dictionary, S: Dictionary, fxn: String) -> void:
	var P: Array = ev["pts"][0]
	var c := W(P[1])
	var dl := float(P[0])
	var r := float(P[2]) / U
	match fxn:
		"roar", "kick":
			ring(dl, c, 0.2, r, 0.55, Color(1.6, 1.4, 1.0, 0.9))
			ring(dl + 0.08, c, 0.2, r * 1.15, 0.7, Color(0.78, 0.7, 0.55, 0.9), F_DUSTRING, 1)
			dust(dl, c, qn(12, 4), 0.7, Color(0.74, 0.66, 0.52), r * 2.5)
			debris(dl, c, qn(10, 3), F_LEAF, Color(1, 1, 1), r * 2.0, 2.5, 0.13, 1.6)
			if fxn == "kick":
				flash(dl, c + Vector3(0, 0.5, 0), 2.0, Color(2.0, 1.8, 1.3), 0.2)
				hitstop(dl, 0.08)
		"emp":
			var col := Color(0.5, 1.4, 2.8)
			part(0, 0.0, dl + 0.05, c + Vector3(0, 0.6, 0), Vector3.ZERO, 0.2, 1.2, F_GLOW, B_SPARK, col)
			ring(dl, c, 0.2, r, 0.5, col)
			ring(dl + 0.1, c, 0.2, r * 0.8, 0.5, Color(col, 0.6))
			flash(dl, c + Vector3(0, 0.5, 0), r, Color(col, 0.6), 0.2)
			light(dl, c + Vector3(0, 1.0, 0), Color(0.4, 0.7, 1.0), 5.0, r * 3.0, 0.4)
			if sim:
				var hit := 0
				for j in sim.units_in(P[1], float(P[2]), 1 - int(ev.get("team", 1))):
					if hit >= 14:
						break
					hit += 1
					var u := W(sim.pos[j], 0.6)
					for q in 3:
						part(0, dl + q * 0.25 + _rng.randf() * 0.1, 0.12, u + _rv(0.2), Vector3.ZERO, 0.5, 0.6, F_ARC, B_FLASH, col, M_BILL, 0.0, 0.0, 0.0, 0.0)


## Aircraft cross the field: they come in low from behind the enemy, along the line of the target, and their guns or
## bombs land on the points as they pass.
func _flyover(ev: Dictionary, S: Dictionary, fxn: String) -> void:
	var dir: Vector2 = ev["dir"]
	var pts: Array = ev["pts"]
	if pts.is_empty():
		return
	var lanes := int(ev.get("lanes", 1))
	var per := maxi(1, pts.size() / maxi(1, lanes))
	var ln := float(S.get("len", 200.0))
	var dur := float(S.get("dur", 1.0))
	var spd := ln / maxf(0.1, dur)  # sim px / s
	var kind: String = {"strafe": "fighter", "strafe_red": "red", "bomber": "bomber", "napalm": "jet"}[fxn]
	var d3 := Vector3(dir.x, 0.0, dir.y)
	for l in lanes:
		var seg: Array = pts.slice(l * per, (l + 1) * per)
		if seg.is_empty():
			continue
		var p0: Vector2 = seg[0][1]
		var t_first := float(seg[0][0])
		var h := 3.2 if kind != "bomber" else 5.0
		var lead := 0.18 if kind in ["fighter", "red"] else 0.55
		# the plane is over point 0 at (t_first - lead)
		_plane(t_first - lead, p0, dir, spd / U, h, kind)
		for P in seg:
			var dl := float(P[0])
			var land := W(P[1])
			var over := land + Vector3(0, h, 0) - d3 * 0.2
			match kind:
				"fighter", "red":
					var src := land - d3 * (spd / U) * lead + Vector3(0, h - 0.4, 0)
					part(0, dl - lead, lead, src, (land + _rv(0.25) - src) / lead, 0.07, 0.07, F_TRACER, B_SOLID, Color(2.6, 1.8, 0.6), M_STRETCH, 0.0, 0.0, 0.0, 0.9)
					part(0, dl - lead, 0.05, src, Vector3.ZERO, 0.3, 0.4, F_BURST, B_FLASH, Color(2.4, 1.9, 0.9))
					dust(dl, land, 2, 0.4, Color(0.72, 0.65, 0.52), 1.6)
					sparks(dl, land + Vector3(0, 0.1, 0), 2, Color(2.0, 1.6, 0.8), 1.5, 2.0, 0.08)
				"bomber", "jet":
					var src2 := land - d3 * (spd / U) * lead + Vector3(0, h - 0.4, 0)
					var vb := (land - src2) / lead
					vb.y = (land.y - src2.y - 0.5 * G * lead * lead) / lead
					part(1, dl - lead, lead, src2, vb, 0.2, 0.2, F_SHELL, B_SOLID, Color(1, 1, 1), M_STRETCH, G, 0.0, 0.0, 0.45)
					if kind == "bomber":
						explosion(dl, land, 1.2, true, true)
					else:
						flash(dl, land + Vector3(0, 0.4, 0), 2.0, Color(2.4, 1.4, 0.5), 0.2)
						fire_patch(dl, land, float(P[2]) / U * 0.9, float(S.get("burn", 5.0)))
						for q in qn(4, 2):
							flame(dl + q * 0.05, land + _rv(0.5), 0.6, 1.6 * _rng.randf_range(0.85, 1.15), 0.8, atan2(d3.z, d3.x), 1.2, 0.9)
						smoke(dl + 0.5, land, qn(3, 1), 1.2, Color(0.12, 0.11, 0.11), 1.4, 0.5, 4.5)


## A boss ultimate: a nuclear strike. The siren and the red zone, the warhead falling, a white-out, the fireball and the
## mushroom cloud, a shock ring racing across the whole field, a dust wall, and the glow that lingers.
func _nuke(ev: Dictionary, S: Dictionary) -> void:
	var P: Array = ev["pts"][0]
	var c := W(P[1])
	var D := float(P[0])
	var R := float(P[2]) / U
	part(0, 0.0, D, c + Vector3(0, 0.05, 0), Vector3.ZERO, R * 0.6, R * 0.5, F_RETICLE, B_PULSE, Color(2.4, 0.3, 0.2), M_FLAT, 0.0, 0.0, 0.8)
	part(1, D - 0.6, 0.6, c + Vector3(0.6, 14.0, 0.8), Vector3(-0.6, -14.0, -0.8) / 0.6, 0.3, 0.3, F_SHELL, B_SOLID, Color(1, 1, 1), M_STRETCH, 0.0, 0.0, 0.0, 0.9)
	screen(D, Color(1, 1, 1), 1.0, 0.04, 0.25, 1.6)
	screen(D + 0.4, Color(1.0, 0.55, 0.25), 0.35, 0.3, 1.5, 3.0)
	hitstop(D, 0.15)
	light(D, c + Vector3(0, 6, 0), Color(1.0, 0.8, 0.55), 18.0, 60.0, 4.0)
	flash(D, c + Vector3(0, 2.0, 0), 26.0, Color(2.6, 2.5, 2.2), 0.7)
	if field and field.has_method("cam_beat"):
		_later_call(D, func(): field.call("cam_beat", P[1], 4.0, 0.9, 1.7, 0.3))
	# the fireball rising
	for k in qn(8, 4):
		part(0, D + k * 0.04, 2.6, c + _rv(0.8) + Vector3(0, 1.2, 0), Vector3(0, 2.2, 0) + _rv(0.4), 2.5, 6.0, F_FIREBALL, B_FIRE, Color(1.2, 1.1, 1.0), M_BILL, 0.0, 0.4, _rng.randf_range(-1, 1))
	# the stem
	for k in qn(26, 10):
		var u := float(k) / 26.0
		part(1, D + 0.2 + u * 1.4, 7.0 - u * 2.0, c + _rv(0.7) + Vector3(0, 0.4, 0), Vector3(0, 6.5 * (0.4 + u), 0) + _rv(0.2), 1.4, 2.6, F_PUFF3, B_SMOKE, Color(0.55, 0.42, 0.36), M_BILL, 0.0, 0.55)
		if k % 2 == 0:
			part(0, D + 0.1 + u * 0.8, 1.6, c + _rv(0.5) + Vector3(0, 0.6, 0), Vector3(0, 7.0 * (0.4 + u), 0), 1.2, 2.0, F_FIREBALL, B_FIRE, Color(1, 1, 1), M_BILL, 0.0, 0.55)
	# real 3D billows in the stem and the cap, lit by the sun, under the sprite smoke
	for k in (10 if meshes_on else 0):
		var u := float(k) / 10.0
		blob(D + 0.3 + u * 1.2, 7.5 - u * 2.0, c + _rv(0.5) + Vector3(0, 0.5, 0), Vector3(0, 6.0 * (0.4 + u), 0), 1.0, 2.2, Color(0.62, 0.5, 0.42), 0.55)
	for k in (12 if meshes_on else 0):
		var a2 := float(k) / 12.0 * TAU
		var o2 := Vector3(cos(a2), 0, sin(a2))
		blob(D + 1.0, 9.0, c + o2 * 1.4 + Vector3(0, 5.8, 0), o2 * 1.5 + Vector3(0, 1.7, 0), 2.0, 4.2, Color(0.66, 0.54, 0.46).lerp(Color(0.45, 0.4, 0.4), _rng.randf()), 0.45)
	# the cap: a rolling ring of cloud up top, lit from beneath at first
	var top := 7.5
	for k in qn(40, 14):
		var a := float(k) / 40.0 * TAU
		var o := Vector3(cos(a), 0, sin(a))
		var start := c + o * 1.2 + Vector3(0, top - 2.0, 0)
		part(1, D + 0.9 + _rng.randf() * 0.3, 8.0 + _rng.randf() * 2.0, start, o * 1.4 + Vector3(0, 1.6, 0), 2.0, 4.6, F_PUFF3 if k % 2 == 0 else F_PUFF, B_SMOKE, Color(0.6, 0.47, 0.4).lerp(Color(0.4, 0.36, 0.36), _rng.randf()), M_BILL, 0.0, 0.45, _rng.randf_range(-0.3, 0.3))
		if k % 3 == 0:
			part(0, D + 0.8, 2.4, start, o * 1.4 + Vector3(0, 1.4, 0), 2.0, 3.0, F_FIREBALL, B_FIRE, Color(1.1, 0.9, 0.7), M_BILL, 0.0, 0.5)
	# the shock: a ring of light, then the dust wall rolling out over the whole field
	ring(D, c, 0.5, R * 2.4, 1.2, Color(2.4, 2.2, 1.8))
	ring(D + 0.1, c, 0.5, R * 1.8, 1.8, Color(0.85, 0.75, 0.6, 0.9), F_DUSTRING, 1)
	for k in qn(56, 18):
		var a := float(k) / 56.0 * TAU
		var o := Vector3(cos(a), 0, sin(a))
		part(1, D + 0.1, _rng.randf_range(2.4, 3.4), c + o * 1.0 + Vector3(0, 0.4, 0), o * R * 1.6 + Vector3(0, 0.6, 0), 1.0, 3.0, F_PUFF2, B_SMOKE, Color(0.78, 0.68, 0.55), M_BILL, 0.0, 1.1)
	debris(D, c, qn(24, 8), F_ROCK, Color(0.8, 0.75, 0.7), 7.0, 9.0, 0.3, 2.2)
	sparks(D, c + Vector3(0, 1, 0), qn(30, 10), Color(2.4, 1.6, 0.6), 9.0, 6.0, 0.2)
	# what's left: a crater, scorched earth, a glow that fades
	mark(D, c, F_SCORCH, R * 2.4, 30.0, Color(1, 1, 1))
	mark(D, c, F_CRATER, R * 0.9, 30.0, Color(1, 1, 1))
	mark(D, c, F_GLOW, R * 1.6, 9.0, Color(2.0, 0.8, 0.3, 0.8), 0, B_MARK)
	for k in qn(14, 5):
		fire_patch(D + 0.3, c + _rv(R * 0.8), 0.6, 6.0)


## Omega's ultimate: the sky darkens, a reticle tightens on the target, a thin aiming beam flickers from orbit, then a
## column of light slams down; a shock ring, a fountain of sparks, a glassed crater.
func _orbital(ev: Dictionary, S: Dictionary) -> void:
	var P: Array = ev["pts"][0]
	var c := W(P[1])
	var D := float(P[0])
	var R := float(P[2]) / U
	var col := Color(1.2, 2.0, 2.8)
	part(0, 0.0, D, c + Vector3(0, 0.05, 0), Vector3.ZERO, R * 3.0, R * 1.2, F_RETICLE, B_PULSE, Color(0.6, 1.6, 2.6), M_FLAT, 0.0, 0.0, 1.5)
	column(maxf(0.0, D - 1.2), c, 60.0, 0.15, 0.25, 1.2, Color(col, 0.7), B_PULSE)
	for k in qn(16, 6):
		var o := _rv(R * 1.6) + Vector3(0, 0.2, 0)
		part(0, D - 1.0 + k * 0.05, 0.9, c + o, -o / 0.9 + Vector3(0, 1.2, 0), 0.12, 0.04, F_SPARK, B_SPARK, col)
	column(D, c, 60.0, R * 2.4, R * 0.3, 1.4, col)
	column(D, c, 60.0, R * 4.0, R * 1.0, 0.8, Color(col, 0.4))
	flash(D, c + Vector3(0, 1.5, 0), R * 6.0, col, 0.4)
	screen(D, Color(0.85, 0.95, 1.0), 0.85, 0.04, 0.15, 1.0)
	hitstop(D, 0.12)
	light(D, c + Vector3(0, 3, 0), Color(0.6, 0.85, 1.0), 14.0, 40.0, 1.6)
	ring(D, c, 0.5, R * 3.0, 0.9, col)
	ring(D + 0.15, c, 0.5, R * 2.2, 1.4, Color(0.8, 0.75, 0.7, 0.9), F_DUSTRING, 1)
	sparks(D, c + Vector3(0, 0.5, 0), qn(50, 16), col, 6.0, 9.0, 0.18)
	debris(D, c, qn(16, 6), F_ROCK, Color(0.7, 0.7, 0.75), 5.0, 8.0, 0.25, 1.8)
	for k in qn(30, 10):
		var a := float(k) / 30.0 * TAU
		var o := Vector3(cos(a), 0, sin(a))
		part(1, D + 0.1, 2.6, c + o + Vector3(0, 0.4, 0), o * R * 2.4 + Vector3(0, 0.4, 0), 0.9, 2.4, F_PUFF2, B_SMOKE, Color(0.75, 0.72, 0.7), M_BILL, 0.0, 1.2)
	mark(D, c, F_CRATER, R * 1.2, 30.0, Color(0.8, 0.9, 1.0))
	mark(D, c, F_SCORCH, R * 2.6, 30.0, Color(1, 1, 1))
	mark(D, c, F_GLOW, R * 1.8, 6.0, Color(0.6, 1.4, 2.4, 0.8), 0, B_MARK)
	smoke(D + 0.5, c, qn(10, 4), 1.6, Color(0.3, 0.3, 0.34), 1.6, R * 0.6, 5.0)


# ------------------------------------------------------------------ aircraft (a small pool of low-poly planes)
## Fly a plane over sim point p at time d (from now), along dir, at `spd` units/s and height h.
func _plane(d: float, p: Vector2, dir: Vector2, spd: float, h: float, kind: String) -> void:
	var slot: Dictionary = {}
	for P in _planes:
		if float(P["t1"]) < now:
			slot = P
			break
	if slot.is_empty():
		if _planes.size() >= PLANES:
			return
		var node := MeshInstance3D.new()
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		add_child(node)
		slot = {"node": node, "kind": ""}
		_planes.append(slot)
	if str(slot["kind"]) != kind:
		(slot["node"] as MeshInstance3D).mesh = _plane_mesh(kind)
		slot["kind"] = kind
	var d3 := Vector3(dir.x, 0.0, dir.y).normalized()
	var span := 2.4 if kind != "transport" else 3.2
	slot["at"] = W(p, h)
	slot["vel"] = d3 * spd
	slot["tc"] = now + d
	slot["t0"] = now + d - 30.0 / maxf(1.0, spd)
	slot["t1"] = now + d + 30.0 / maxf(1.0, spd)
	slot["h"] = h
	var node2: MeshInstance3D = slot["node"]
	node2.visible = false
	node2.scale = Vector3.ONE * span
	# its shadow sweeping over the ground
	part(1, d - 3.0, 6.0, W(p) - d3 * spd * 3.0, d3 * spd, span * 0.9, span * 0.9, F_DISC, B_SOLID, Color(0, 0, 0, 0.35), M_FLAT, 0.0, 0.0, 0.0, 0.45, fposmod(atan2(d3.z, d3.x), TAU) / TAU)
	# engine trails
	for k in qn(10, 4):
		var u := -1.0 + k * 0.25
		part(1, d + u, 1.6, W(p, h) + d3 * spd * u - d3 * 0.8, Vector3(0, 0.1, 0), 0.25, 0.7, F_PUFF, B_SMOKE, Color(0.9, 0.9, 0.9, 0.8), M_BILL, 0.0, 0.5)


func _tick_planes() -> void:
	for P in _planes:
		var node: MeshInstance3D = P["node"]
		if now < float(P.get("t0", 0.0)) or now > float(P.get("t1", 0.0)):
			node.visible = false
			continue
		node.visible = true
		var u := now - float(P["tc"])
		var v: Vector3 = P["vel"]
		var pos: Vector3 = P["at"] + v * u
		# a gentle dip over the target and climb away, banking a little
		pos.y = (P["at"] as Vector3).y + clampf(u * u * 0.6, 0.0, 6.0) * signf(u) * 0.5 + (0.0 if u < 0.0 else u * 1.5)
		node.position = pos
		var fwd := v.normalized()
		node.basis = Basis.looking_at(fwd, Vector3.UP).rotated(fwd, sin(u * 1.5) * 0.15) * Basis().scaled(node.scale)


## A low-poly aircraft from boxes, coloured by kind; nose along -Z (Basis.looking_at's forward).
func _plane_mesh(kind: String) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var body: Color = {"fighter": Color(0.42, 0.45, 0.3), "red": Color(0.75, 0.12, 0.1), "bomber": Color(0.32, 0.34, 0.3), "jet": Color(0.55, 0.57, 0.6), "transport": Color(0.4, 0.42, 0.34)}.get(kind, Color(0.5, 0.5, 0.5))
	var dark := body.darkened(0.35)
	var fus := 0.5 if kind != "bomber" else 0.65
	_box(st, Vector3(0, 0, 0), Vector3(0.09, 0.09, fus), body)                 # fuselage
	_box(st, Vector3(0, 0, -fus - 0.04), Vector3(0.06, 0.06, 0.05), dark)        # nose / spinner
	var wing := 0.55 if kind != "bomber" else 0.8
	_box(st, Vector3(0, 0.0, -0.08), Vector3(wing, 0.02, 0.12), body)           # wings
	if kind == "red":
		_box(st, Vector3(0, 0.12, -0.08), Vector3(wing * 0.9, 0.02, 0.1), body)  # the triplane's upper wing
	_box(st, Vector3(0, 0.02, fus - 0.06), Vector3(0.22, 0.015, 0.07), dark)    # tailplane
	_box(st, Vector3(0, 0.1, fus - 0.06), Vector3(0.015, 0.1, 0.07), dark)      # fin
	if kind == "bomber" or kind == "transport":
		for s in [-1.0, 1.0]:
			_box(st, Vector3(s * wing * 0.45, -0.02, -0.16), Vector3(0.05, 0.05, 0.1), dark)  # engines
	st.generate_normals()
	var m := st.commit()
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 0.9
	m.surface_set_material(0, mat)
	return m


func _box(st: SurfaceTool, c: Vector3, e: Vector3, col: Color) -> void:
	var v := [Vector3(-1, -1, -1), Vector3(1, -1, -1), Vector3(1, 1, -1), Vector3(-1, 1, -1),
		Vector3(-1, -1, 1), Vector3(1, -1, 1), Vector3(1, 1, 1), Vector3(-1, 1, 1)]
	var faces := [[0, 1, 2, 3], [5, 4, 7, 6], [4, 0, 3, 7], [1, 5, 6, 2], [3, 2, 6, 7], [4, 5, 1, 0]]
	for f in faces:
		var q: Array = []
		for idx in f:
			q.append(c + (v[idx] as Vector3) * e)
		st.set_color(col)
		for tri in [[0, 2, 1], [0, 3, 2]]:
			for t in tri:
				st.add_vertex(q[t])
