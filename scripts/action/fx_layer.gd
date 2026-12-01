class_name FxLayer
extends Node2D
## Projectiles, boss telegraphs, impact rings, damage numbers and ground markers, all drawn in one canvas item.

const FLAT := 0.75
var sim: BattleSim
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


func _ready() -> void:
	font = ThemeDB.fallback_font
	z_index = 2


func g(p: Vector2) -> Vector2:
	return Vector2(p.x, p.y * FLAT)


func boom(p: Vector2, r: float, kind: int) -> void:
	if booms.size() < 80:
		booms.append({"pos": p, "r": r, "t": 0.0, "kind": kind})


func number(p: Vector2, text: String, col: Color) -> void:
	if numbers.size() < 60:
		numbers.append({"pos": p + Vector2(randf_range(-4, 4), 0), "text": text, "t": 0.0, "col": col})


func marker(p: Vector2, r: float, col: Color) -> void:
	markers.append({"pos": p, "r": r, "col": col, "t": 0.0})


func _process(delta: float) -> void:
	for b in booms:
		b["t"] = float(b["t"]) + delta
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
	queue_redraw()


func _ellipse(c: Vector2, r: float, col: Color, filled: bool, width: float = 1.0) -> void:
	draw_set_transform(g(c), 0, Vector2(1, FLAT))
	if filled:
		draw_circle(Vector2.ZERO, r, col)
	else:
		draw_arc(Vector2.ZERO, r, 0, TAU, 32, col, width)
	draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)


func _draw() -> void:
	if sim == null:
		return
	for rg in rings:
		var col: Color = rg[2]
		_ellipse(rg[0], rg[1], Color(col, col.a * 0.25), true)
		_ellipse(rg[0], rg[1], col, false, 1.5)
		if rg.size() > 3 and float(rg[3]) > 0.0:
			draw_set_transform(g(rg[0]), 0, Vector2(1, FLAT))
			draw_arc(Vector2.ZERO, float(rg[1]) + 4.0, -PI / 2, -PI / 2 + TAU * float(rg[3]), 40, Color(0.6, 1, 0.7), 3.0)
			draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	if not hero_squads.is_empty():
		for i in range(1, sim.n):
			if sim.alive[i] == 1 and sim.team[i] == 0 and hero_squads.has(sim.squad[i]):
				_ellipse(sim.pos[i], 5.5, Color(hero_squads[sim.squad[i]], 0.85), false, 1.0)
	if not arrow.is_empty() and sim.alive[0] == 1:
		var d := Vector2.RIGHT.rotated(float(arrow["dir"]))
		var base := g(sim.pos[0]) + Vector2(d.x, d.y * FLAT) * 40.0
		var tip := base + Vector2(d.x, d.y * FLAT) * 22.0
		var side := Vector2(-d.y, d.x * FLAT) * 7.0
		var a := 0.5 + 0.5 * sin(float(arrow["t"]) * 9.0)
		draw_colored_polygon(PackedVector2Array([tip, base + side, base - side]), Color(1, 0.25, 0.2, 0.5 + 0.5 * a))
	for si in orders:
		_ellipse(orders[si], 14.0, Color(0.5, 0.8, 1.0, 0.8), false, 1.5)
	if selected_squad >= 0:
		for i in range(1, sim.n):
			if sim.alive[i] == 1 and sim.team[i] == 0 and sim.squad[i] == selected_squad:
				_ellipse(sim.pos[i], 6.0, Color(0.6, 0.9, 1.0, 0.9), false, 1.0)
	# general marker and aim
	if sim.alive[0] == 1:
		var gp := sim.pos[0]
		_ellipse(gp, 9.0, Color(1, 0.85, 0.4, 0.8), false, 1.0)
		var a := g(gp) + Vector2(gen_aim.x, gen_aim.y * FLAT) * 16.0
		draw_line(g(gp) + Vector2(gen_aim.x, gen_aim.y * FLAT) * 10.0, a, Color(1, 0.9, 0.6, 0.7), 1.0)
		if charge_ratio > 0.0:
			draw_set_transform(g(gp), 0, Vector2(1, FLAT))
			draw_arc(Vector2.ZERO, 14.0, -PI / 2, -PI / 2 + TAU * charge_ratio, 24, Color(1, 0.6, 0.2) if charge_ratio < 1.0 else Color(1, 1, 0.5), 2.0)
			draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
		if swing_t > 0.0:
			var ang := gen_aim.angle()
			draw_set_transform(g(gp) + Vector2(0, -8), 0, Vector2(1, FLAT))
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
			_:
				_ellipse(tg["pos"], float(tg["r"]), Color(1, 0.2, 0.15, 0.55), false, 1.5)
				_ellipse(tg["pos"], float(tg["r"]) * k, Color(1, 0.25, 0.15, 0.28), true)
	# projectiles
	for k in sim.ppos.size():
		if sim.palive[k] == 0:
			continue
		var p := g(sim.ppos[k]) + Vector2(0, -6)
		var v := sim.pvel[k].normalized()
		var vv := Vector2(v.x, v.y * FLAT)
		match sim.pkind[k]:
			0, 6:
				draw_line(p - vv * (5.0 if sim.pkind[k] == 0 else 8.0), p, Color(0.95, 0.9, 0.75), 1.0)
			1:
				draw_line(p - vv * 3.0, p, Color(1, 0.95, 0.6), 1.0)
			2:
				draw_circle(p, 2.0, Color(0.5, 0.8, 1.0))
			3:
				draw_circle(p, 2.5, Color(0.6, 0.9, 0.3))
			4:
				draw_circle(p, 3.0, Color(1.0, 0.55, 0.15))
				draw_circle(p, 1.5, Color(1.0, 0.95, 0.6))
			5:
				draw_line(p - vv.orthogonal() * 2.0, p + vv.orthogonal() * 2.0, Color(0.85, 0.85, 0.9), 2.0)
			7:
				draw_circle(p, 2.5, Color(0.3, 0.3, 0.3))
				draw_circle(p - vv * 2.0, 1.2, Color(1, 0.6, 0.2))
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
	for nm in numbers:
		var k := float(nm["t"]) / 0.8
		var p := g(nm["pos"]) + Vector2(-10, -22 - k * 14.0)
		draw_string(font, p, nm["text"], HORIZONTAL_ALIGNMENT_CENTER, 20, 8, Color(nm["col"], 1.0 - k * k))
