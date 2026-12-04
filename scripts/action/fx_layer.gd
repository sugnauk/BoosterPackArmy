class_name FxLayer
extends Node2D
## Projectiles, boss telegraphs, impact rings, damage numbers and ground markers, all drawn in one canvas item.

var flat := 0.75  # ground foreshortening (1.0 when drawn top-down onto the 3D battlefield's ground)
var sim: BattleSim
# 3D battlefield: upright things (projectiles, numbers, splashes, skulls, angels) draw on another canvas item,
# placed by `proj` (sim position -> that item's local position); flat things stay on this layer (the ground)
var upright: CanvasItem
var proj: Callable
var proj_k: Callable  # sim point -> relative size there (3D: nearer the camera is bigger)
var booms: Array = []
var numbers: Array = []
var markers: Array = []  # {pos, r, col, t}
var rings: Array = []    # persistent ground rings set by the field each frame: [pos, r, col, fill]
var gen_aim := Vector2.RIGHT
var hero_squads := {}
var arrow := {}  # incoming wave direction: {dir, t}
var orders := {}  # squad orders to draw: squad -> pos
var selected_squad := -1  # squad index -> ring colour (cards worth bringing home)
var charge_ratio := 0.0
var swing_t := 0.0
var font: Font
# deaths and kills: pixel splashes (landing as stains), skull-and-crossbones pops, rising angels, coins
var bits: Array = []    # coins and gear: {p: Vector2 (sim), z, v: Vector2, vz, col, sz, t, life, stain, tex}
const MAX_BITS := 1400   # every flying blood bit at once: the oldest give way
# The blood bits fly on the GPU (shaders/fx_blood.gdshader works out each one's arc from its throw): a splash writes its
# bits once into a ring of MAX_BITS slots in packed arrays, and nothing is done per bit per frame. Where and when each
# lands is known when it's thrown: its stain is queued in a bucket by landing time and painted then.
const BIT_STRIDE := 16  # per slot: start x, y, velocity x, y | height, upward speed, thrown at, lands after | ground y, size, -, - | colour
const LAND_HZ := 30.0
const LAND_NB := 96  # landing buckets (3.2 s ahead; a bit lands within about 1.1 s)
var b_buf := PackedFloat32Array()
var b_serial := PackedInt32Array()  # per slot: which throw is in it (a queued landing of an overwritten throw is dropped)
var b_stain := PackedByteArray()
var b_next := 0
var b_dirty := false
var thrown := 0  # blood bits thrown this battle
var landed_n := 0  # and landed
var _lands: Array = []  # per bucket: PackedInt32Array [slot, serial, ...]
var _land_tick := 0
var blood_mm: MultiMesh  # the 3D battlefield's blood MultiMesh (blood_mesh()); without it the bits only land
var blood_mat: ShaderMaterial
var ground_h: Callable  # sim point -> the ground's height there in world units (the 3D battlefield)
var jets: Array = []    # arterial bursts: {p, dir, cols, t, dur, rate, power, acc}
const MAX_JETS := 24
var skulls: Array = []  # {p, col, t, big}
var angels: Array = []  # {p, t, sway}
var aura_r := 0.0  # the commander's aura on the ground around him (0 = not drawn)
var _ft := 0.0
var puffs: Array = []   # dust kicked up where a body lands: {p, t, s, col}
var sparks: Array = []  # a shot's hit: a few short sparks flying out (off armour; an energy bolt's flash): {p, t, col}
const MAX_SPARKS := 48
var stains: StainLayer
var low := false
var _skull_tex: Texture2D
var _angel_tex: Texture2D
var _coin_tex: Texture2D
## The 3D battlefield draws the king's ground marks (his ring, aim, charge and swing arcs, the aura) in its ground
## shader: this layer then leaves them out, and redraws its flat part only while it has something there (has_flat).
var king_external := false
var _flat_prev := true
## The blood bits' size against their default (the 3D battlefield draws them smaller).
var bit_scale := 1.0
## The effects' share of the desktop caps on this graphics preset (Gfx: High 1, Medium 0.5, Low 0.25): blood, sparks,
## dust, flames and shots drawn in full.
var fx_k := 1.0


func _ready() -> void:
	font = ThemeDB.fallback_font
	z_index = 2
	low = not UIKit.lights_on()
	fx_k = float(Gfx.k("fx"))
	_skull_tex = UIKit.tex("res://assets/gen/fx/skull.png")
	_angel_tex = UIKit.tex("res://assets/gen/fx/angel.png")
	_coin_tex = UIKit.tex("res://assets/gen/fx/coin_px.png")


## A splash away from `from`: n small droplets in a short, tight spray cone, and a fine mist of smaller ones around
## the wound, falling close; each lands as a speck (when `stain`). Small, dense and messy, not a few big blobs.
## The lower graphics presets throw fewer (Low half): the same look at a lower count.
func splash(p: Vector2, from: Vector2, cols: Array, n: int, power: float, stain := true) -> void:
	if fx_k < 1.0:
		n = int(ceil(n * (fx_k + 0.25)))
	var d := (p - from).normalized() if (p - from).length_squared() > 0.01 else Vector2.UP
	for k in n:
		var dir := d.rotated(randf_range(-0.45, 0.45))
		_bit(p + Vector2(randf_range(-1.5, 1.5), randf_range(-1.5, 1.5)), randf_range(5.0, 10.0),
			dir * power * randf_range(0.3, 1.0), randf_range(30.0, 90.0), cols[k % cols.size()], randf_range(1.4, 2.4), stain)
	# the mist: finer still, slower, a wider cone; about half of it specks the ground
	for k in int(ceil(n * 0.8)):
		var dir := d.rotated(randf_range(-1.3, 1.3))
		_bit(p + Vector2(randf_range(-2, 2), randf_range(-2, 2)), randf_range(6.0, 11.0), dir * power * randf_range(0.08, 0.45),
			randf_range(10.0, 45.0), cols[k % cols.size()], randf_range(0.8, 1.2), stain and randf() < 0.5)


## The 3D battlefield's flying blood: one MultiMesh of MAX_BITS small squares under `parent` (at the origin), drawn by
## fx_blood.gdshader from the packed throws.
func blood_mesh(parent: Node3D, sim_u: float) -> void:
	_init_bits()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	mm.mesh = q
	mm.instance_count = MAX_BITS
	mm.custom_aabb = AABB(Vector3(-512, -64, -512), Vector3(2048, 256, 2048))  # never culled: the bits fly everywhere
	mm.buffer = b_buf
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	blood_mat = ShaderMaterial.new()
	blood_mat.shader = load("res://shaders/fx_blood.gdshader")
	blood_mat.set_shader_parameter("sim_u", sim_u)
	mi.material_override = blood_mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	blood_mm = mm
	_blood_mi = mi


var _blood_mi: MultiMeshInstance3D


func _exit_tree() -> void:
	if is_instance_valid(_blood_mi):
		_blood_mi.queue_free()


func _init_bits() -> void:
	if not b_buf.is_empty():
		return
	b_buf.resize(MAX_BITS * BIT_STRIDE)
	b_serial.resize(MAX_BITS)
	b_stain.resize(MAX_BITS)
	_lands.resize(LAND_NB)
	for k in LAND_NB:
		_lands[k] = PackedInt32Array()
	_land_tick = int(floor(_ft * LAND_HZ))


## One blood bit thrown now: written once into the next slot of the ring (the oldest gives way), its landing queued.
func _bit(p: Vector2, z: float, v: Vector2, vz: float, col: Color, sz: float, stain: bool) -> void:
	_init_bits()
	sz *= bit_scale
	var sl := b_next
	b_next = (b_next + 1) % MAX_BITS
	b_serial[sl] += 1
	thrown += 1
	var t1 := (vz + sqrt(vz * vz + 600.0 * maxf(0.0, z))) / 300.0  # z + vz t - 150 t^2 = 0
	var o := sl * BIT_STRIDE
	b_buf[o] = p.x
	b_buf[o + 1] = p.y
	b_buf[o + 2] = v.x
	b_buf[o + 3] = v.y
	b_buf[o + 4] = z
	b_buf[o + 5] = vz
	b_buf[o + 6] = _ft
	b_buf[o + 7] = t1
	b_buf[o + 8] = float(ground_h.call(p)) if ground_h.is_valid() else 0.0
	b_buf[o + 9] = sz
	b_buf[o + 12] = col.r
	b_buf[o + 13] = col.g
	b_buf[o + 14] = col.b
	b_buf[o + 15] = col.a
	b_stain[sl] = 1 if stain else 0
	var tk := int(ceil((_ft + t1) * LAND_HZ))
	var bk: PackedInt32Array = _lands[tk % LAND_NB]
	bk.append(sl)
	bk.append(b_serial[sl])
	_lands[tk % LAND_NB] = bk
	b_dirty = true


## Where the bit in slot sl is `t` seconds after its throw (sim px; the shader flies it the same way).
func bit_pos(sl: int, t: float) -> Vector2:
	var o := sl * BIT_STRIDE
	var e := (1.0 - exp(-2.0 * t)) * 0.5
	return Vector2(b_buf[o] + b_buf[o + 2] * e, b_buf[o + 1] + b_buf[o + 3] * e)


## Blood bits in the air now.
func alive_bits() -> int:
	var c := 0
	for sl in b_serial.size():
		var o := sl * BIT_STRIDE
		var t := _ft - b_buf[o + 6]
		if b_serial[sl] > 0 and t >= -0.001 and t < b_buf[o + 7]:
			c += 1
	return c


## The bits landing by now: each leaves its stain (unless a later throw took its slot).
func _land_bits() -> void:
	if _lands.is_empty():
		return
	var now_tick := int(floor(_ft * LAND_HZ))
	_land_tick = maxi(_land_tick, now_tick - LAND_NB + 1)
	while _land_tick <= now_tick:
		var bk: PackedInt32Array = _lands[_land_tick % LAND_NB]
		if not bk.is_empty():
			for q in range(0, bk.size(), 2):
				var sl := bk[q]
				if b_serial[sl] != bk[q + 1]:
					continue
				landed_n += 1
				if b_stain[sl] == 1 and stains != null:
					var o := sl * BIT_STRIDE
					# (the speck from the bit's own size, before bit_scale, a little smaller)
					var at := bit_pos(sl, b_buf[o + 7])
					var sz := maxf(1.0, b_buf[o + 9] / bit_scale * 0.7 * randf_range(0.8, 1.3))
					var col := Color(Color(b_buf[o + 12], b_buf[o + 13], b_buf[o + 14]), 0.92).darkened(0.3)
					stains.add(at, sz, col)
					# the bigger droplets that land fast skid on: a short drip trail, thinning, along their way
					var v := Vector2(b_buf[o + 2], b_buf[o + 3])
					if sz >= 1.5 and v.length_squared() > 900.0 and randf() < 0.4:
						var u := v.normalized()
						for st in randi_range(2, 4):
							stains.add(at + u * (1.6 + st * 1.4) + u.orthogonal() * randf_range(-0.5, 0.5), 1.0, col)
			_lands[_land_tick % LAND_NB] = PackedInt32Array()
		_land_tick += 1


## An arterial burst: a pulsing jet of blood thrown out along `dir` for `dur` seconds (heavy blows, crits, charges,
## a boss struck), arcing high and raining down as stains.
func jet(p: Vector2, dir: Vector2, cols: Array, dur := 0.45, rate := 60.0, power := 110.0) -> void:
	if fx_k < 1.0:
		rate *= fx_k + 0.25
	if jets.size() >= MAX_JETS:
		jets.pop_front()
	jets.append({"p": p, "dir": dir.normalized() if dir.length_squared() > 0.001 else Vector2.UP, "cols": cols, "t": 0.0,
		"dur": dur, "rate": rate, "power": power, "acc": 0.0})


## Gear knocked off in a death (a helmet, a sword): spins away through the air, bounces, lies a moment, fades.
func debris(p: Vector2, dir: Vector2, tex: Texture2D, power := 1.0) -> void:
	if tex == null or (low and randf() < 0.5):
		return
	if bits.size() >= 200:
		bits.pop_front()
	var d := dir.rotated(randf_range(-0.7, 0.7))
	bits.append({"p": p, "z": 12.0, "v": d * randf_range(30.0, 55.0) * power, "vz": randf_range(85.0, 125.0) * power,
		"col": Color.WHITE, "sz": 1.0, "t": 0.0, "life": 2.6, "stain": false, "tex": tex, "rot": randf() * TAU,
		"spin": randf_range(9.0, 15.0) * (1.0 if randf() < 0.5 else -1.0), "rest": false})


## A shot's hit: a few short sparks flying out from p (in `col`).
func spark(p: Vector2, col := Color(1.0, 0.85, 0.45)) -> void:
	if sparks.size() >= maxi(8, int(MAX_SPARKS * fx_k)):
		sparks.pop_front()
	sparks.append({"p": p, "t": 0.0, "col": col, "a": randf() * TAU})


## A ring of dust where a body hits the ground.
func puff(p: Vector2, s := 1.0, col := Color(0.66, 0.6, 0.5)) -> void:
	if puffs.size() >= maxi(8, int(32 * fx_k)):
		puffs.pop_front()
	puffs.append({"p": p, "t": 0.0, "s": s, "col": col})


func coins(p: Vector2, n: int) -> void:
	for k in n:
		bits.append({"p": p, "z": 8.0, "v": Vector2.from_angle(randf() * TAU) * randf_range(20, 60), "vz": randf_range(90, 150),
			"col": Color.WHITE, "sz": 1.0, "t": 0.0, "life": 1.4, "stain": false, "tex": _coin_tex})


func skull(p: Vector2, col: Color, big := 1.0) -> void:
	if skulls.size() >= 40:
		skulls.pop_front()
	skulls.append({"p": p + Vector2(randf_range(-3, 3), 0), "col": col, "t": 0.0, "big": big})


func angel(p: Vector2) -> void:
	if angels.size() >= 40:
		angels.pop_front()
	angels.append({"p": p, "t": 0.0, "sway": randf() * TAU})


func g(p: Vector2) -> Vector2:
	return Vector2(p.x, p.y * flat)


func gu(p: Vector2) -> Vector2:
	return proj.call(p) if proj.is_valid() else g(p)


func boom(p: Vector2, r: float, kind: int) -> void:
	if booms.size() < 80:
		booms.append({"pos": p, "r": r, "t": 0.0, "kind": kind})


func number(p: Vector2, text: String, col: Color) -> void:
	if numbers.size() < 60:
		numbers.append({"pos": p + Vector2(randf_range(-4, 4), 0), "text": text, "t": 0.0, "col": col})


func marker(p: Vector2, r: float, col: Color) -> void:
	markers.append({"pos": p, "r": r, "col": col, "t": 0.0})


func _process(delta: float) -> void:
	var _p0 := Prof.t()
	_process_fx(delta)
	Prof.add("fx.process", _p0)
	if Prof.on:
		Prof.put("fx.bits.n", alive_bits() + bits.size())


func _process_fx(delta: float) -> void:
	_ft += delta
	for b in booms:
		b["t"] = float(b["t"]) + delta
	if not sparks.is_empty():
		for sp in sparks:
			sp["t"] = float(sp["t"]) + delta
		sparks = sparks.filter(func(sp): return float(sp["t"]) < 0.18)
	booms = booms.filter(func(b): return float(b["t"]) < 0.45)
	for nm in numbers:
		nm["t"] = float(nm["t"]) + delta
	numbers = numbers.filter(func(nm): return float(nm["t"]) < 0.8)
	if not arrow.is_empty():
		arrow["t"] = float(arrow["t"]) - delta
		if float(arrow["t"]) <= 0.0:
			arrow = {}
	for m in markers:
		m["t"] = float(m["t"]) + delta
	markers = markers.filter(func(m): return float(m["t"]) < 0.9)
	for j in jets:
		j["t"] = float(j["t"]) + delta
		var pulse := 0.55 + 0.45 * absf(sin(float(j["t"]) * 22.0))  # the heartbeat in the spurt
		j["acc"] = float(j["acc"]) + float(j["rate"]) * delta * pulse
		var jc: Array = j["cols"]
		while float(j["acc"]) >= 1.0:
			j["acc"] = float(j["acc"]) - 1.0
			var dv := (j["dir"] as Vector2).rotated(randf_range(-0.28, 0.28))
			_bit((j["p"] as Vector2) + Vector2(randf_range(-1, 1), randf_range(-1, 1)), randf_range(8.0, 13.0),
				dv * float(j["power"]) * pulse * randf_range(0.6, 1.0), randf_range(80.0, 150.0), jc[randi() % jc.size()],
				randf_range(1.0, 1.8), true)
	jets = jets.filter(func(j): return float(j["t"]) < float(j["dur"]))
	_land_bits()
	if blood_mm != null:
		if b_dirty:
			blood_mm.buffer = b_buf
		blood_mat.set_shader_parameter("now", _ft)
	b_dirty = false
	# coins and gear (few): stepped here
	var keep: Array = []
	for bt in bits:
		bt["t"] = float(bt["t"]) + delta
		if bt.get("rest", false):
			if float(bt["t"]) < float(bt["life"]):
				keep.append(bt)
			continue
		if bt.has("spin"):
			bt["rot"] = float(bt["rot"]) + float(bt["spin"]) * delta
		bt["vz"] = float(bt["vz"]) - 300.0 * delta
		bt["z"] = float(bt["z"]) + float(bt["vz"]) * delta
		bt["p"] = (bt["p"] as Vector2) + (bt["v"] as Vector2) * delta
		bt["v"] = (bt["v"] as Vector2) * (1.0 - minf(1.0, delta * 2.0))
		if float(bt["z"]) <= 0.0:
			if bt["stain"] and stains != null:
				stains.add(bt["p"], float(bt["sz"]) * randf_range(1.0, 1.6), Color(bt["col"], 0.92).darkened(0.3))
			if bt["tex"] != null and float(bt["vz"]) < -40.0:
				bt["z"] = 0.0
				bt["vz"] = -float(bt["vz"]) * 0.4  # coins and gear bounce once
				if bt.has("spin"):
					bt["spin"] = float(bt["spin"]) * 0.4
					bt["v"] = (bt["v"] as Vector2) * 0.5
				keep.append(bt)
			elif bt.has("spin"):
				# gear comes to rest, flat on its side, then fades
				bt["z"] = 0.0
				bt["rest"] = true
				bt["rot"] = PI * 0.5 * roundf(float(bt["rot"]) / (PI * 0.5))
				keep.append(bt)
			continue
		if float(bt["t"]) < float(bt["life"]):
			keep.append(bt)
	bits = keep
	for sk in skulls:
		sk["t"] = float(sk["t"]) + delta
	skulls = skulls.filter(func(sk): return float(sk["t"]) < 1.1)
	for pf in puffs:
		pf["t"] = float(pf["t"]) + delta
	puffs = puffs.filter(func(pf): return float(pf["t"]) < 0.55)
	for an in angels:
		an["t"] = float(an["t"]) + delta
	angels = angels.filter(func(an): return float(an["t"]) < 1.8)
	if not king_external:
		queue_redraw()
	else:
		# the flat marks are on the 3D ground's live layer: redraw it only while they're there (and once more to clear)
		var f := has_flat()
		if f or _flat_prev:
			queue_redraw()
		_flat_prev = f
	if upright:
		upright.queue_redraw()


## Whether the flat layer has anything to draw besides the king's marks (rings, orders, telegraphs, impacts...).
func has_flat() -> bool:
	return not (rings.is_empty() and booms.is_empty() and markers.is_empty() and orders.is_empty() and arrow.is_empty()
		and sim.telegraphs.is_empty() and hero_squads.is_empty() and selected_squad < 0) if sim != null else false


func _ellipse(c: Vector2, r: float, col: Color, filled: bool, width: float = 1.0) -> void:
	draw_set_transform(g(c), 0, Vector2(1, flat))
	if filled:
		draw_circle(Vector2.ZERO, r, col)
	else:
		draw_arc(Vector2.ZERO, r, 0, TAU, 32, col, width)
	draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)


func _draw() -> void:
	if sim == null:
		return
	var _p0 := Prof.t()
	_draw_flat()
	if upright == null:
		_draw_upright(self)
	Prof.add("fx.draw", _p0)


func _draw_flat() -> void:
	for rg in rings:
		var col: Color = rg[2]
		_ellipse(rg[0], rg[1], Color(col, col.a * 0.25), true)
		_ellipse(rg[0], rg[1], col, false, 1.5)
		if rg.size() > 3 and float(rg[3]) > 0.0:
			draw_set_transform(g(rg[0]), 0, Vector2(1, flat))
			draw_arc(Vector2.ZERO, float(rg[1]) + 4.0, -PI / 2, -PI / 2 + TAU * float(rg[3]), 40, Color(0.6, 1, 0.7), 3.0)
			draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	if not hero_squads.is_empty():
		for i in range(1, sim.n):
			if sim.alive[i] == 1 and sim.team[i] == 0 and hero_squads.has(sim.squad[i]):
				_ellipse(sim.pos[i], 5.5, Color(hero_squads[sim.squad[i]], 0.85), false, 1.0)
	if not arrow.is_empty() and sim.alive[0] == 1:
		var d := Vector2.RIGHT.rotated(float(arrow["dir"]))
		var base := g(sim.pos[0]) + Vector2(d.x, d.y * flat) * 40.0
		var tip := base + Vector2(d.x, d.y * flat) * 22.0
		var side := Vector2(-d.y, d.x * flat) * 7.0
		var a := 0.5 + 0.5 * sin(float(arrow["t"]) * 9.0)
		draw_colored_polygon(PackedVector2Array([tip, base + side, base - side]), Color(1, 0.25, 0.2, 0.5 + 0.5 * a))
	for si in orders:
		_ellipse(orders[si], 14.0, Color(0.5, 0.8, 1.0, 0.8), false, 1.5)
	if selected_squad >= 0:
		for i in range(1, sim.n):
			if sim.alive[i] == 1 and sim.team[i] == 0 and sim.squad[i] == selected_squad:
				_ellipse(sim.pos[i], 6.0, Color(0.6, 0.9, 1.0, 0.9), false, 1.0)
	# the commander's aura: a soft golden circle with a slowly turning dashed rim and a pulse rolling outward, so it
	# is plain which soldiers are fighting under his eye
	if aura_r > 0.0 and sim.alive[0] == 1 and not king_external:
		var ap := g(sim.pos[0])
		draw_set_transform(ap, 0, Vector2(1, flat))
		draw_circle(Vector2.ZERO, aura_r, Color(1.0, 0.82, 0.35, 0.07))
		var nd := 28
		for q in nd:
			var a0 := float(q) / nd * TAU + _ft * 0.35
			draw_arc(Vector2.ZERO, aura_r, a0, a0 + TAU / nd * 0.55, 4, Color(1.0, 0.85, 0.4, 0.75), 1.5)
		var pu := fmod(_ft * 0.6, 1.0)
		draw_arc(Vector2.ZERO, aura_r * pu, 0, TAU, 40, Color(1.0, 0.9, 0.55, 0.35 * (1.0 - pu)), 1.0)
		draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	# general marker and aim
	if sim.alive[0] == 1 and not king_external:
		var gp := sim.pos[0]
		_ellipse(gp, 9.0, Color(1, 0.85, 0.4, 0.8), false, 1.0)
		var a := g(gp) + Vector2(gen_aim.x, gen_aim.y * flat) * 16.0
		draw_line(g(gp) + Vector2(gen_aim.x, gen_aim.y * flat) * 10.0, a, Color(1, 0.9, 0.6, 0.7), 1.0)
		if charge_ratio > 0.0:
			draw_set_transform(g(gp), 0, Vector2(1, flat))
			draw_arc(Vector2.ZERO, 14.0, -PI / 2, -PI / 2 + TAU * charge_ratio, 24, Color(1, 0.6, 0.2) if charge_ratio < 1.0 else Color(1, 1, 0.5), 2.0)
			draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
		if swing_t > 0.0:
			var ang := gen_aim.angle()
			draw_set_transform(g(gp) + Vector2(0, -8), 0, Vector2(1, flat))
			draw_arc(Vector2.ZERO, 28.0, ang - 0.9, ang + 0.9, 12, Color(1, 1, 0.9, minf(1.0, swing_t * 5.0)), 2.0)
			draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	# telegraphs
	for tg in sim.telegraphs:
		var k := clampf(float(tg["t"]) / float(tg["tmax"]), 0.0, 1.0)
		if float(tg["t"]) < 0.0:
			continue
		match str(tg["kind"]):
			"line":
				var p0 := g(tg["pos"])
				var p1 := g(tg["to"])
				draw_line(p0, p1, Color(1, 0.2, 0.15, 0.25 + 0.35 * k), float(tg["r"]) * 1.2)
			"ring":
				_ellipse(tg["pos"], float(tg["r"]), Color(1, 0.25, 0.15, 0.5 + 0.4 * k), false, 3.0)
				_ellipse(tg["pos"], float(tg["r"]) * k, Color(1, 0.25, 0.15, 0.15), true)
			"a_circle", "a_line", "a_cone":
				_ability_tele(tg, k)
			_:
				_ellipse(tg["pos"], float(tg["r"]), Color(1, 0.2, 0.15, 0.55), false, 1.5)
				_ellipse(tg["pos"], float(tg["r"]) * k, Color(1, 0.25, 0.15, 0.28), true)
	# impacts
	for b in booms:
		var k := float(b["t"]) / 0.45
		var col := Color(1, 0.7, 0.3, 1.0 - k)
		match int(b["kind"]):
			3:
				col = Color(0.6, 1.0, 0.4, 1.0 - k)
			8:
				col = Color(1, 0.3, 0.2, 1.0 - k)
			9:
				col = Color(1, 1, 0.8, 1.0 - k)
		_ellipse(b["pos"], float(b["r"]) * (0.6 + 0.4 * k), col, false, 2.0)
	for m in markers:
		var k := float(m["t"]) / 0.9
		_ellipse(m["pos"], float(m["r"]) * (1.0 + k * 0.3), Color(m["col"], 1.0 - k), false, 2.0)


## An ability's ground warning (BattleSim.abil_cast): a pulsing amber outline that fills toward the moment of impact,
## with marching dashes so it reads as "incoming" rather than a hit; a boss ultimate's is red, wider and throbs.
func _ability_tele(tg: Dictionary, k: float) -> void:
	var ult: bool = tg.get("ult", false)
	var pulse := 0.5 + 0.5 * sin(_ft * (14.0 if ult else 9.0))
	var col := Color(1.0, 0.22, 0.12) if ult else Color(1.0, 0.62, 0.18)
	var rim := Color(col, 0.45 + 0.4 * pulse)
	var fill := Color(col, 0.1 + 0.22 * k)
	match str(tg["kind"]):
		"a_circle":
			var r := float(tg["r"])
			_ellipse(tg["pos"], r, fill, true)
			draw_set_transform(g(tg["pos"]), 0, Vector2(1, flat))
			var nd := 24 if r < 80.0 else 48
			for q in nd:
				var a0 := float(q) / nd * TAU + _ft * 0.8
				draw_arc(Vector2.ZERO, r, a0, a0 + TAU / nd * 0.6, 4, rim, 2.0 if ult else 1.5)
			draw_arc(Vector2.ZERO, r * k, 0, TAU, 40, Color(col, 0.55), 1.0)
			if ult:
				draw_arc(Vector2.ZERO, r * (1.0 - fmod(_ft * 0.8, 1.0)), 0, TAU, 48, Color(col, 0.35), 2.0)
			draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
		"a_line":
			var p0 := g(tg["pos"])
			var p1 := g(tg["to"])
			var w := float(tg["r"]) * 1.2
			draw_line(p0, p1, fill, w)
			var dv := (p1 - p0)
			var ln := dv.length()
			if ln > 1.0:
				var u := dv / ln
				var nrm := u.orthogonal() * w * 0.5
				draw_line(p0 + nrm, p1 + nrm, rim, 1.0)
				draw_line(p0 - nrm, p1 - nrm, rim, 1.0)
				# chevrons marching toward the far end
				var sp := 14.0
				var off := fmod(_ft * 40.0, sp)
				var d := off
				while d < ln:
					var c := p0 + u * d
					draw_line(c - u * 4.0 + nrm * 0.6, c, rim, 1.0)
					draw_line(c - u * 4.0 - nrm * 0.6, c, rim, 1.0)
					d += sp
		"a_cone":
			var o := g(tg["pos"])
			var to := g(tg["to"])
			var ang := float(tg.get("ang", 0.5))
			var dv := to - o
			if dv.length() < 3.0:
				return
			var pts := PackedVector2Array([o])
			for q in 9:
				pts.append(o + dv.rotated(-ang * 0.5 + ang * q / 8.0))
			draw_colored_polygon(pts, fill)
			pts.append(o)
			draw_polyline(pts, rim, 1.5)


## Upright things, on `ci` (this layer in 2D scenes; the 3D battlefield's overlay). Each is drawn around its own
## point and scaled by `proj_k` (how big the world is there compared with the overlay's base scale), so things far
## away on a tilted 3D view are smaller and things near the camera bigger.
func _draw_upright(ci: CanvasItem) -> void:
	if sim == null:
		return
	var _p0 := Prof.t()
	_draw_upright_i(ci)
	Prof.add("fx.draw", _p0)


func _draw_upright_i(ci: CanvasItem) -> void:
	var PH := sim.phys
	# burning ground, poison and smoke (sim_physics.gd patches): a glow on the ground, flames or haze over it
	if PH != null and PH.qn > 0:
		_draw_patches(ci, PH)
	# projectiles, each drawn as its weapon (SimPhysics.shots: an arrow with its fletching, a javelin, a stone, a tracer, a
	# beam in its army's colour...), tilted along its arc, with a shadow on the ground under a high one; far ones and any
	# past the cap are a plain streak. Stuck arrows and javelins too. Each look is a mesh baked once; a frame only writes
	# each shot's place, heading and size into one MultiMesh per look (a draw call per look in the air, not per shot).
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var _q0 := Prof.t()
	if PH != null and PH.on:
		_draw_shots(ci, PH)
	Prof.add("fx.draw.shots", _q0)
	_q0 = Prof.t()
	# men on fire: flickering flames on the nearest (far ones, or past the cap, only glow)
	if PH != null and not sim.burning.is_empty():
		ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		_draw_burning(ci)
	Prof.add("fx.draw.fire", _q0)
	_q0 = Prof.t()
	# splashes and coins
	# dust where bodies land: puffs rolling outward and up, thinning as they go
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for pf in puffs:
		var t := float(pf["t"]) / 0.55
		var ps := float(pf["s"])
		var pc: Color = pf["col"]
		var o := gu(pf["p"])
		var K := float(proj_k.call(pf["p"])) if proj_k.is_valid() else 1.0
		var R := (4.0 + 10.0 * (1.0 - pow(1.0 - t, 2.0))) * ps
		for q in 5:
			var an := float(q) / 5.0 * TAU + 0.4
			var c := Vector2(cos(an) * R, sin(an) * R * 0.32 - 2.0 - t * 5.0 * ps)
			_dot(ci, o + c.round() * K, maxf(1.0, (2.5 + 2.5 * t) * ps * (0.8 + 0.2 * sin(an * 3.0))) * K, Color(pc, 0.55 * (1.0 - t)))
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for sp in sparks:
		var o := gu(sp["p"])
		var K := minf(1.2, float(proj_k.call(sp["p"]))) if proj_k.is_valid() else 1.0
		var t := float(sp["t"]) / 0.18
		var c: Color = sp["col"]
		c.a = 1.0 - t
		for q in 4:
			var d := Vector2.from_angle(float(sp["a"]) + q * 1.7)
			d.y *= flat
			var a0 := o + Vector2(0, -5) * K + d * (1.0 + 5.0 * t) * K
			var nn := d.orthogonal() * 0.4 * K
			_quad(ci, a0 + nn, a0 - nn, a0 + d * 2.5 * K - nn, a0 + d * 2.5 * K + nn, c)
	for bt in bits:
		_at(ci, bt["p"])
		var bp := Vector2(0, -float(bt["z"]))
		if bt.has("spin"):
			# flung gear: spinning about its centre, fading at the end
			var tx: Texture2D = bt["tex"]
			var k := float(proj_k.call(bt["p"])) if proj_k.is_valid() else 1.0
			ci.draw_set_transform(gu(bt["p"]) + bp * k, float(bt["rot"]), Vector2(k, k))
			var fa := clampf((float(bt["life"]) - float(bt["t"])) / 0.5, 0.0, 1.0)
			ci.draw_texture(tx, (-tx.get_size() / 2.0).round(), Color(1, 1, 1, fa))
		elif bt["tex"] != null:
			var tx: Texture2D = bt["tex"]
			ci.draw_texture(tx, (bp - tx.get_size() / 2.0).round())
		else:
			ci.draw_rect(Rect2(bp.round(), Vector2(bt["sz"], bt["sz"])), bt["col"])
	Prof.add("fx.draw.puffs_bits", _q0)
	_q0 = Prof.t()
	# angels: rise, sway, flap; fade in then out
	if _angel_tex:
		var aw := _angel_tex.get_width() / 2.0
		var ah := float(_angel_tex.get_height())
		for an in angels:
			var t := float(an["t"])
			_at(ci, an["p"])
			var ap := Vector2(sin(t * 3.0 + float(an["sway"])) * 3.0, -14.0 - t * 26.0)
			var a := minf(1.0, t / 0.15) * clampf((1.8 - t) / 0.6, 0.0, 1.0)
			var fr := 0 if fmod(t * 7.0, 2.0) < 1.0 else 1
			ci.draw_texture_rect_region(_angel_tex, Rect2((ap - Vector2(aw, ah) / 2.0).round(), Vector2(aw, ah)), Rect2(fr * aw, 0, aw, ah), Color(1, 1, 1, a * 0.95))
	# skull and crossbones: pops up with a bounce, floats, fades
	if _skull_tex:
		var sz := _skull_tex.get_size()
		for sk in skulls:
			var t := float(sk["t"])
			var pop := 1.0 + 0.6 * maxf(0.0, 1.0 - t / 0.12) if t > 0.06 else t / 0.06
			var sc := float(sk["big"]) * 1.25 * (pop if t < 0.2 else 1.0)
			_at(ci, sk["p"])
			var spos := Vector2(0, -20.0 - t * 16.0)
			var a := clampf((1.1 - t) / 0.4, 0.0, 1.0)
			var dsz := (sz * sc).round()
			ci.draw_texture_rect(_skull_tex, Rect2((spos - dsz / 2.0).round(), dsz), false, Color(sk["col"], a))
	for nm in numbers:
		var k := float(nm["t"]) / 0.8
		_at(ci, nm["pos"])
		var p := Vector2(-10, -22 - k * 14.0)
		ci.draw_string(font, p, nm["text"], HORIZONTAL_ALIGNMENT_CENTER, 20, 8, Color(nm["col"], 1.0 - k * k))
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Draw around sim point p: at its place on `ci`, scaled for its depth.
func _at(ci: CanvasItem, p: Vector2) -> void:
	var k := float(proj_k.call(p)) if proj_k.is_valid() else 1.0
	ci.draw_set_transform(gu(p), 0.0, Vector2(k, k))



## Small round dots and flame triangles as canvas primitives (at most 4 points each), which the renderer batches;
## draw_circle and draw_colored_polygon cost a draw call apiece, too many for phones when hundreds are about.
const _OCT := [Vector2(1, 0), Vector2(0.7071, 0.7071), Vector2(0, 1), Vector2(-0.7071, 0.7071), Vector2(-1, 0),
	Vector2(-0.7071, -0.7071), Vector2(0, -1), Vector2(0.7071, -0.7071)]
static var _c4 := PackedColorArray([Color.WHITE, Color.WHITE, Color.WHITE, Color.WHITE])
static var _nouv := PackedVector2Array()


func _dot(ci: CanvasItem, c: Vector2, r: float, col: Color) -> void:
	_c4.fill(col)
	if r < 0.6:
		ci.draw_primitive(PackedVector2Array([c + Vector2(-r, -r), c + Vector2(r, -r), c + Vector2(r, r), c + Vector2(-r, r)]), _c4, _nouv)
		return
	# an octagon in three quads that do not overlap (so see-through dots stay even)
	var P: Array[Vector2] = []
	for v in _OCT:
		P.append(c + v * r)
	ci.draw_primitive(PackedVector2Array([P[0], P[1], P[2], P[3]]), _c4, _nouv)
	ci.draw_primitive(PackedVector2Array([P[3], P[4], P[5], P[6]]), _c4, _nouv)
	ci.draw_primitive(PackedVector2Array([P[6], P[7], P[0], P[3]]), _c4, _nouv)


## A triangle sent as a quad with its last corner doubled: the renderer starts a new batch whenever a primitive's point
## count changes, so mixing 3- and 4-point primitives (an arrow's head, shaft and fletching) cost a draw call each.
func _tri(ci: CanvasItem, pts: PackedVector2Array, col: Color) -> void:
	_c4.fill(col)
	ci.draw_primitive(PackedVector2Array([pts[0], pts[1], pts[2], pts[2]]), _c4, _nouv)


func _quad(ci: CanvasItem, a: Vector2, b: Vector2, c: Vector2, d: Vector2, col: Color) -> void:
	_c4.fill(col)
	ci.draw_primitive(PackedVector2Array([a, b, c, d]), _c4, _nouv)


static func _col(c: Variant) -> Color:
	var a: Array = c
	return Color(float(a[0]), float(a[1]), float(a[2]), float(a[3]) if a.size() > 3 else 1.0)


## Shots as MultiMeshes: bucket 0 round dots (shadows, shots with no look), 1 far streaks, 2 + n look n.
const MM_CAP := 768
var _mm: Array = []
var _mm_cnt := PackedInt32Array()
var _mm_buf := PackedFloat32Array()
var _mm_n := -1
var _lk_main := PackedColorArray()
var _lk_spin := PackedByteArray()
var _lk_wob := PackedFloat32Array()
var _jc := {}  # this frame's projection near each 32-px cell: [origin, d/dx, d/dy] on the overlay


func _mm_setup(PH: SimPhysics) -> void:
	_mm_n = PH.shots.size()
	_mm.clear()
	var nb := _mm_n + 2
	_mm_cnt.resize(nb)
	_mm_buf.resize(nb * MM_CAP * 12)
	_lk_main.resize(_mm_n)
	_lk_spin.resize(_mm_n)
	_lk_wob.resize(_mm_n)
	_mm.append(_new_mm(_bake([["d", 0.0, 1.0, [1, 1, 1, 1]]], [])))
	_mm.append(_new_mm(_bake([["q", -5.0, 0.0, 1.0, [1, 1, 1, 1]]], [])))
	for lk in _mm_n:
		var L: Dictionary = PH.shots[lk]
		_mm.append(null)  # (baked when first seen)
		var P0: Array = (L["parts"] as Array)[0]
		_lk_main[lk] = _col(P0[4] if str(P0[0]) != "d" else P0[3])
		_lk_spin[lk] = 1 if L.has("spin") else 0
		_lk_wob[lk] = float(L.get("wobble", 0.0))


func _new_mm(mesh: Mesh) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_2D
	mm.use_colors = true
	mm.mesh = mesh
	return mm


## A look's parts (physics.json "shots") as one mesh: x along its flight, y across, 1 unit = 1 overlay px at size 1.
static func _bake(parts: Array, trail: Array) -> ArrayMesh:
	var V := PackedVector2Array()
	var C := PackedColorArray()
	var tri := func(a: Vector2, b: Vector2, c: Vector2, col: Color) -> void:
		V.append_array([a, b, c])
		C.append_array([col, col, col])
	if not trail.is_empty():
		tri.call(Vector2(0, 1), Vector2(0, -1), Vector2(-float(trail[0]), 0), _col(trail[1]))
	for P in parts:
		var a: Array = P
		match str(a[0]):
			"q":
				var w := float(a[3]) * 0.5
				var c := _col(a[4])
				tri.call(Vector2(float(a[1]), w), Vector2(float(a[2]), w), Vector2(float(a[2]), -w), c)
				tri.call(Vector2(float(a[1]), w), Vector2(float(a[2]), -w), Vector2(float(a[1]), -w), c)
			"t":
				var w := float(a[3]) * 0.5
				tri.call(Vector2(float(a[1]), w), Vector2(float(a[1]), -w), Vector2(float(a[2]), 0), _col(a[4]))
			"f":
				var w := float(a[3]) * 0.5
				var c := _col(a[4])
				tri.call(Vector2(float(a[1]), 0), Vector2(float(a[2]), 0), Vector2(float(a[1]), w), c)
				tri.call(Vector2(float(a[1]), 0), Vector2(float(a[2]), 0), Vector2(float(a[1]), -w), c)
			"d":
				var c := _col(a[3])
				var o := Vector2(float(a[1]), 0)
				var r := maxf(0.5, float(a[2]))
				for q in 8:
					tri.call(o, o + _OCT[q] * r, o + _OCT[(q + 1) % 8] * r, c)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = V
	arr[Mesh.ARRAY_COLOR] = C
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


## One shot into bucket b: at p, its x axis X and y axis Y (heading and size on the overlay), tinted col.
func _put(b: int, p: Vector2, X: Vector2, Y: Vector2, col: Color) -> void:
	var n := _mm_cnt[b]
	if n >= MM_CAP:
		return
	_mm_cnt[b] = n + 1
	var i := (b * MM_CAP + n) * 12
	_mm_buf[i] = X.x
	_mm_buf[i + 1] = Y.x
	_mm_buf[i + 3] = p.x
	_mm_buf[i + 4] = X.y
	_mm_buf[i + 5] = Y.y
	_mm_buf[i + 7] = p.y
	_mm_buf[i + 8] = col.r
	_mm_buf[i + 9] = col.g
	_mm_buf[i + 10] = col.b
	_mm_buf[i + 11] = col.a


## Where sim point p is on the overlay, and how the overlay stretches there (d/dx, d/dy per sim px): projected once per
## 32-px cell a frame and carried across it, where each shot asked the camera four times.
func _proj3(p: Vector2) -> Array:
	if not proj.is_valid():
		return [g(p), Vector2(1, 0), Vector2(0, flat)]
	var cx := floori(p.x / 32.0)
	var cy := floori(p.y / 32.0)
	var key := cx * 65536 + cy
	var J: Array = _jc.get(key, [])
	if J.is_empty():
		var c := Vector2(cx * 32.0 + 16.0, cy * 32.0 + 16.0)
		var o: Vector2 = proj.call(c)
		J = [o, (proj.call(c + Vector2(16, 0)) - o) / 16.0, (proj.call(c + Vector2(0, 16)) - o) / 16.0, c]
		_jc[key] = J
	var d: Vector2 = p - J[3]
	return [J[0] + J[1] * d.x + J[2] * d.y, J[1], J[2]]


func _draw_shots(ci: CanvasItem, PH: SimPhysics) -> void:
	if _mm_n != PH.shots.size():
		_mm_setup(PH)
	_mm_cnt.fill(0)
	_jc.clear()
	var three := proj.is_valid()
	var cap := int(int(PH.D["shots_fx"]["drawn"]) * fx_k)
	var far_k := float(PH.D["shots_fx"]["far_k"])
	var whz := float(PH.D["shots_fx"]["wobble_hz"]) * TAU
	var shadow := Color(0, 0, 0, 0.25)
	# stuck arrows and javelins: pointing down into the ground along their flight, fading out at the end
	for q in PH.stk_pos.size():
		var left := PH.stk_end[q] - PH.clock
		var lk := PH.stk_look[q]
		if left <= 0.0 or lk < 0:
			continue
		var J := _proj3(PH.stk_pos[q])
		var K := minf(1.2, clampf((J[1] as Vector2).length(), 0.35, 1.6)) if three else 1.0
		if K < 0.45:
			continue
		var a := PH.stk_ang[q]
		var sd := (Vector2(cos(a), sin(a) * flat) * 0.55 + Vector2(0, 0.8)).normalized()
		_put(2 + lk, J[0] + Vector2(0, 1.0) * K, sd * K, sd.orthogonal() * K, Color(1, 1, 1, clampf(left / 0.5, 0.0, 1.0)))
	var drawn_n := 0
	var _t1 := Prof.t()
	var live := 0
	for k in sim.ppos.size():
		if sim.palive[k] == 0:
			continue
		live += 1
		var J := _proj3(sim.ppos[k])
		var o: Vector2 = J[0]
		# (near the camera a shot would swell to a blob: kept about its size)
		var K := minf(1.2, clampf((J[1] as Vector2).length(), 0.35, 1.6)) if three else 1.0
		var h := PH.height(k)
		var md := int(PH.pmode[k]) if k < PH.pmode.size() else 0
		var lk := int(PH.plook[k]) if k < PH.plook.size() else -1
		var p := o + Vector2(0, -6.0 - h) * K
		if md >= SimPhysics.M_ROLL:
			p = o + Vector2(0, -3) * K  # rolling, ploughing, skipping: on the ground
		elif h > 3.0:
			_put(0, o + Vector2(0, -1) * K, Vector2(2.2 * K, 0), Vector2(0, 2.2 * K), shadow)  # its shadow
		# its heading on screen: 4 sim px along its flight as the view shows them, tipped up or down by its arc
		var v := sim.pvel[k]
		var spd := v.length()
		var sd := Vector2.RIGHT
		if spd > 0.1:
			sd = ((J[1] as Vector2) * v.x + (J[2] as Vector2) * v.y) / spd * 4.0
			if h > 0.0 and PH.pt[k] > 0.0:
				var u := clampf(1.0 - sim.plife[k] / PH.pt[k], 0.0, 1.0)
				sd.y -= 4.0 * PH.ph[k] * (1.0 - 2.0 * u) / PH.pt[k] / spd * 4.0 * K
			sd = sd.normalized() if sd.length_squared() > 0.0001 else Vector2.RIGHT
		if lk < 0:
			_put(0, p, Vector2(1.5 * K, 0), Vector2(0, 1.5 * K), Color(0.9, 0.85, 0.7))
			continue
		if K < far_k or drawn_n >= cap:
			_put(1, p, sd * K, sd.orthogonal() * K, _lk_main[lk])  # far, or past the cap: a plain streak in its colour
			continue
		drawn_n += 1
		if _lk_spin[lk] == 1:
			sd = sd.rotated(fmod(sim.plife[k] * 14.0 + float(k), TAU))
		if _lk_wob[lk] > 0.0:
			p += sd.orthogonal() * sin(sim.plife[k] * whz + float(k)) * _lk_wob[lk] * 1.6 * K
		_put(2 + lk, p, sd * K, sd.orthogonal() * K, Color.WHITE)
	Prof.add("fx.shots.loop", _t1)
	Prof.put("fx.shots.n", live)
	Prof.put("fx.shots.cells", _jc.size())
	_t1 = Prof.t()
	# shadows and dots under, then the looks, then the streaks
	for b in [0] + range(2, _mm_n + 2) + [1]:
		var n := _mm_cnt[b]
		if n == 0:
			continue
		var mm: MultiMesh = _mm[b]
		if mm == null:
			var L: Dictionary = PH.shots[b - 2]
			mm = _new_mm(_bake(L["parts"], L.get("trail", [])))
			_mm[b] = mm
		# (its size grows in steps and stays: resizing a MultiMesh every frame reallocates it on the GPU)
		var cap_n := mm.instance_count
		if n > cap_n:
			cap_n = mini(MM_CAP, maxi(32, nearest_po2(n)))
			mm.instance_count = cap_n
		mm.visible_instance_count = n
		mm.buffer = _mm_buf.slice(b * MM_CAP * 12, (b * MM_CAP + cap_n) * 12)
		ci.draw_multimesh(mm, null)
	Prof.add("fx.shots.flush", _t1)


const FLAME_CAP := 24
const PATCH_FLAMES := 5


func _flame(ci: CanvasItem, at: Vector2, h: float, t: float, seed_: float, a: float = 1.0) -> void:
	var fl := 0.75 + 0.25 * sin(t * 17.0 + seed_ * 5.1)
	var hh := h * fl
	var w := h * 0.38  # (at, h: already in the overlay's scale for that spot)
	_tri(ci, PackedVector2Array([at + Vector2(-w, 0), at + Vector2(w, 0), at + Vector2(sin(t * 9.0 + seed_) * w * 0.5, -hh)]), Color(1.0, 0.45, 0.1, 0.85 * a))
	_tri(ci, PackedVector2Array([at + Vector2(-w * 0.5, 0), at + Vector2(w * 0.5, 0), at + Vector2(sin(t * 11.0 + seed_ * 2.0) * w * 0.3, -hh * 0.62)]), Color(1.0, 0.9, 0.4, 0.9 * a))


func _draw_burning(ci: CanvasItem) -> void:
	var t := Time.get_ticks_msec() / 1000.0
	var drawn := 0
	var glows := 0
	for j in sim.burning.keys():
		if j >= sim.n or sim.alive[j] == 0:
			continue
		var p: Vector2 = sim.pos[j]
		var k := float(proj_k.call(p)) if proj_k.is_valid() else 1.0
		var o := gu(p)
		if drawn >= maxi(6, int(FLAME_CAP * fx_k)) or k < 0.45:
			glows += 1
			if glows > maxi(6, int(FLAME_CAP * fx_k)) * 2:
				continue  # (beyond that, none: lag first)
			_dot(ci, o + Vector2(0, -8) * k, 2.5 * k, Color(1.0, 0.4, 0.1, 0.7))  # (far, or past the cap: a glow)
			continue
		drawn += 1
		if (sim.burning[j] as Array).size() < 4:
			# a burn keyword's sear (a set's or a card's damage over time): a small lick of flame, not a man ablaze
			_flame(ci, o + Vector2(1, -6) * k, 4.0 * k, t, float(j), 0.7)
			continue
		_flame(ci, o + Vector2(-2, -4) * k, 9.0 * k, t, float(j))
		_flame(ci, o + Vector2(3, -9) * k, 7.0 * k, t, float(j) + 1.7)


func _draw_patches(ci: CanvasItem, PH: SimPhysics) -> void:
	var t := Time.get_ticks_msec() / 1000.0
	for q in PH.qn:
		var p: Vector2 = PH.qpos[q]
		var r: float = PH.qr[q]
		var life := clampf(PH.qt[q] / maxf(0.1, PH.qt0[q]), 0.0, 1.0)
		var a := minf(1.0, life * 3.0)
		var k := float(proj_k.call(p)) if proj_k.is_valid() else 1.0
		ci.draw_set_transform(gu(p), 0.0, Vector2(k, k * 0.42))
		match int(PH.qkind[q]):
			SimPhysics.Q_FIRE:
				ci.draw_circle(Vector2.ZERO, r, Color(1.0, 0.35, 0.05, 0.28 * a))
				ci.draw_circle(Vector2.ZERO, r * 0.6, Color(1.0, 0.6, 0.15, 0.3 * a))
				if k >= 0.45:
					ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
					var o := gu(p)
					for f in (PATCH_FLAMES if fx_k >= 0.5 else 3):
						var an := float(f) * 2.4 + float(q)
						var off := Vector2(cos(an), sin(an) * 0.42) * r * (0.25 + 0.65 * fmod(float(f) * 0.37, 1.0))
						_flame(ci, o + off * k, (8.0 + 5.0 * fmod(float(f) * 0.61, 1.0)) * a * k, t, an)
			SimPhysics.Q_POISON:
				ci.draw_circle(Vector2(0, -r * 0.5), r, Color(0.45, 0.8, 0.2, 0.22 * a))
			SimPhysics.Q_SMOKE:
				ci.draw_circle(Vector2(0, -r * 0.8), r, Color(0.6, 0.6, 0.62, 0.45 * a))
			SimPhysics.Q_FROST:
				ci.draw_circle(Vector2.ZERO, r, Color(0.6, 0.85, 1.0, 0.3 * a))
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
