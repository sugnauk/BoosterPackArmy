class_name PackHandout
extends Control
## How a pack the game hands you arrives (PackOpening, before the tear), about 1.2-3 s, skipped by a tap:
##   start    the starting picks: each flies in from its tile on the hand and lands on the table
##   army     a battlefield at dusk: the beaten army's banner, the pack lashed to its pole, sways and falls; the pack is
##            pulled from it, flung up and slammed down in dust and sparks, the foil catches the light and the army's
##            name stamps in
##   boss     a burning skyline, the boss's silhouette rising huge behind it in the embers; the pack drops with a heavy
##            thud (the screen shakes on Gfx High only)
##   premium  the same fire without a silhouette (a boss wave that has no pack of its own)
##   legend   a column of gold light; the pack descends slowly through falling sparkles, a ring of light as it lands
## All of it is drawn with a few nodes and one particle list (Motes), cut down on Gfx Low.

signal arrived

var po: PackOpening
var kind := ""
var tw: Tween
var done := false
var t := 0.0
var vp := Vector2(1280, 720)
var fx := 1.0          # the preset's effects scale (Gfx "fx")
var a := 0.0           # the backdrop's opacity
var horizon := 0.6     # the skyline's base, in screen heights
var towers: Array = []  # [x0, x1, h] in screen fractions
var flames: Array = []  # [x, h, phase]
var beam := 0.0         # the Legend's column of light (0..1)
var sil: TextureRect    # the boss's silhouette
var sil_glow: TextureRect  # its red rim (a larger copy behind it)
var banner: Control     # the army's banner (pole and cloth), pivoting at its foot
var cloth: Polygon2D
var cloth_wh := Vector2.ZERO
var lashed := false     # the pack rides the banner's pole until it is pulled free
var spears: Array = []  # broken spears on the army's field: [x, len, angle]
var hills: PackedVector2Array
var sky: Painter        # the sky (and the fire, the beam) behind everything
var city: Painter       # the skyline, the hills, the ground: in front of the silhouette
var rays_a := 0.0       # the pack's rays, held back while the scene plays
var back_motes: Motes
var front_motes: Motes
var cols: Array = [Color(0.75, 0.2, 0.15), Color(0.25, 0.1, 0.06), Color(1.0, 0.85, 0.6)]


## A Control that draws with a function of the scene's (so the scene can paint in layers).
class Painter extends Control:
	var fn: Callable

	func _draw() -> void:
		fn.call(self)


## A particle list drawn by one node: dust puffs (soft discs that grow), sparks and embers (small squares).
class Motes extends Control:
	var P: Array = []  # {p, v, g, life, age, r, grow, col, sq}

	func add(p: Vector2, v: Vector2, g: float, life: float, r: float, col: Color, sq := false, grow := 0.0) -> void:
		P.append({"p": p, "v": v, "g": g, "life": life, "age": 0.0, "r": r, "col": col, "sq": sq, "grow": grow})

	func _process(delta: float) -> void:
		if P.is_empty():
			return
		for m in P:
			m["age"] = float(m["age"]) + delta
			m["v"] = (m["v"] as Vector2) * (1.0 - minf(0.9, delta * 1.6)) + Vector2(0, float(m["g"]) * delta)
			m["p"] = (m["p"] as Vector2) + (m["v"] as Vector2) * delta
		P = P.filter(func(m): return float(m["age"]) < float(m["life"]))
		queue_redraw()

	func _draw() -> void:
		for m in P:
			var k := float(m["age"]) / float(m["life"])
			var c: Color = m["col"]
			c.a *= 1.0 - k * k
			var r := float(m["r"]) * (1.0 + float(m["grow"]) * k)
			if bool(m["sq"]):
				# a spark: a little faceted diamond, its lit half brighter (the low-poly look of the 3D cards)
				var p: Vector2 = m["p"]
				var w := r * 1.1
				var hi := c.lightened(0.45)
				draw_colored_polygon(PackedVector2Array([p + Vector2(0, -r * 1.8), p + Vector2(w, 0), p + Vector2(0, r * 1.8)]), c)
				draw_colored_polygon(PackedVector2Array([p + Vector2(0, -r * 1.8), p + Vector2(0, r * 1.8), p + Vector2(-w, 0)]), hi)
			else:
				draw_circle(m["p"], r, c)


func setup(po_: PackOpening, kind_: String) -> PackHandout:
	po = po_
	kind = kind_
	name = "Handout"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	fx = float(Gfx.k("fx"))
	vp = po.get_viewport_rect().size
	var F: Dictionary = po.db.deck_f.get(str(po.pk.get("fid", "")), {})
	if F.has("colors"):
		cols = []
		for c in F["colors"]:
			cols.append(Color8(int(c[0]), int(c[1]), int(c[2])))
	sky = _painter(_paint_sky)
	back_motes = Motes.new()
	back_motes.mouse_filter = Control.MOUSE_FILTER_IGNORE
	back_motes.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	city = _painter(_paint_city)
	add_child(back_motes)
	front_motes = Motes.new()
	front_motes.mouse_filter = Control.MOUSE_FILTER_IGNORE
	front_motes.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	po.fx_layer.add_child(front_motes)
	return self


func _painter(f: Callable) -> Painter:
	var p := Painter.new()
	p.fn = f
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(p)
	return p


func _redraw() -> void:
	sky.queue_redraw()
	city.queue_redraw()


## Particle counts on this preset.
func n(k: int) -> int:
	return maxi(1, int(round(k * fx)))


func play() -> void:
	var sp := po.sp
	var pb := po.pack_box
	po.title_bar.modulate.a = 0.0
	po.sub.modulate.a = 0.0
	po.hint.text = "Tap to skip"
	pb.set_meta("in", false)
	rays_a = po.rays.modulate.a
	po.rays.modulate.a = 0.0
	tw = create_tween()
	match kind:
		"army":
			_army(sp, pb)
		"boss", "premium":
			_boss(sp, pb)
		"legend":
			_legend(sp, pb)
		_:
			_start(sp, pb)
	tw.tween_callback(finish)


# ------------------------------------------------------------------ the scenes
## The starting picks: the pack flies in from its tile (ctx "from"), turning, and lands on the table.
func _start(sp: float, pb: Control) -> void:
	var from: Rect2 = po.from_rect
	if from.size == Vector2.ZERO:
		from = Rect2(Vector2(vp.x / 2.0, vp.y + 40.0), Vector2(60, 96))
	var s0 := clampf(from.size.y / pb.size.y, 0.15, 1.0)
	pb.scale = Vector2.ONE * s0
	pb.position = from.get_center() - pb.size / 2.0
	pb.rotation = -0.25
	Sound.sfx("whoosh", -6.0, 0.05, 1.1)
	tw.set_parallel()
	tw.tween_property(pb, "position", po.pack_home + Vector2(0, -vp.y * 0.06), 0.45 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(pb, "scale", Vector2.ONE * 1.08, 0.45 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(pb, "rotation", TAU + 0.06, 0.45 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.set_parallel(false)
	_slam(sp, pb, 0.18, 0.5, false)
	_stamp(sp)
	tw.tween_interval(0.25 * sp)


## The army's pack: a battlefield at dusk, the beaten army's banner with the pack lashed to its pole; it sways and
## falls, the pack is pulled free, flung up and slammed down onto the table.
func _army(sp: float, pb: Control) -> void:
	horizon = 0.6
	var rng := RandomNumberGenerator.new()
	rng.seed = int(po.pk.get("art_id", 3)) * 17 + 1
	hills = PackedVector2Array()
	var x := 0.0
	hills.append(Vector2(0, vp.y * horizon))
	while x <= vp.x:
		hills.append(Vector2(x, vp.y * (horizon - rng.randf_range(0.03, 0.11))))
		x += vp.x * rng.randf_range(0.08, 0.16)
	hills.append(Vector2(vp.x, vp.y * horizon))
	for i in 7:
		spears.append([rng.randf(), rng.randf_range(0.04, 0.09), rng.randf_range(-1.2, -0.3) if rng.randf() < 0.5 else rng.randf_range(-2.8, -1.9)])
	var foot := Vector2(vp.x / 2.0 - pb.size.x * 0.25, vp.y * (horizon + 0.2))
	banner = _make_banner(minf(vp.y * 0.62, pb.size.y * 1.3), foot)
	add_child(banner)
	move_child(banner, back_motes.get_index())
	lashed = true
	pb.scale = Vector2.ONE * 0.34
	pb.modulate = Color(0.8, 0.76, 0.72, 0.0)
	_lash(pb)
	Sound.sfx("abil_creak", -6.0, 0.05)
	tw.set_parallel()
	tw.tween_method(func(v: float): a = v; _redraw(), 0.0, 1.0, 0.35 * sp)
	tw.tween_property(pb, "modulate:a", 1.0, 0.35 * sp)
	tw.set_parallel(false)
	# it sways in the wind, then topples
	tw.tween_property(banner, "rotation", -0.07, 0.3 * sp).set_trans(Tween.TRANS_SINE)
	tw.tween_property(banner, "rotation", 0.05, 0.3 * sp).set_trans(Tween.TRANS_SINE)
	tw.tween_property(banner, "rotation", 1.45, 0.42 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(func():
		lashed = false
		Sound.sfx("abil_thud", -2.0, 0.05)
		Sound.sfx("abil_splinter", -10.0, 0.05)
		_dust(foot + Vector2(banner.size.y * 0.75, 0), 12, pb.size.x * 1.1))
	# pulled free: flung up, turning, then slammed down onto the table
	tw.tween_callback(Sound.sfx.bind("whoosh", -6.0, 0.05, 1.1))
	tw.set_parallel()
	tw.tween_property(pb, "modulate", Color.WHITE, 0.3 * sp)
	tw.tween_property(pb, "position", po.pack_home + Vector2(0, -vp.y * 0.14), 0.36 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(pb, "scale", Vector2.ONE * 1.12, 0.36 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(pb, "rotation", TAU - 0.12, 0.36 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(banner, "modulate:a", 0.35, 0.5 * sp)
	tw.set_parallel(false)
	_slam(sp, pb, 0.15, 1.0, Gfx.level() == Gfx.HIGH)
	_glint(sp)
	_stamp(sp)
	tw.tween_interval(0.35 * sp)


## The pack lashed to the banner's pole, under the cloth (it follows the pole as the banner sways and falls).
func _lash(pb: Control) -> void:
	var at := banner.position + Vector2(0, banner.size.y * 0.55)
	var rel := (at - (banner.position + banner.pivot_offset)).rotated(banner.rotation) + banner.position + banner.pivot_offset
	pb.position = rel + Vector2(pb.size.x * 0.2 * pb.scale.x, 0).rotated(banner.rotation) - pb.size / 2.0
	pb.rotation = banner.rotation + 0.18


## A boss's pack (and a premium one): the burning skyline, the boss's silhouette rising in the embers, a heavy drop.
func _boss(sp: float, pb: Control) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(po.pk.get("art_id", 7)) * 31 + 5
	var x := -0.02
	while x < 1.02:
		var w := rng.randf_range(0.03, 0.08)
		towers.append([x, x + w, rng.randf_range(0.05, 0.2) * (1.4 if rng.randf() < 0.15 else 1.0)])
		x += w + rng.randf_range(0.0, 0.015)
	for i in 9 + n(9):
		flames.append([rng.randf(), rng.randf_range(0.08, 0.22), rng.randf() * TAU])
	var I := PackArt.info(po.pk)
	if kind == "boss" and str(I.get("pop", "")) != "":
		# huge, behind the city: its red rim (a larger copy) under a black figure
		var pr := PackArt._rect(I["pop_rect"])
		var k := vp.y * 0.72 / maxf(1.0, pr.size.y)
		for j in 2:
			var tr := PackArt._tr(PackArt.tex(str(I["pop"])), Rect2(Vector2.ZERO, pr.size), k * (1.05 if j == 0 else 1.0))
			tr.modulate = Color(1.0, 0.28, 0.06, 0.0) if j == 0 else Color(0.03, 0.0, 0.0, 0.0)
			add_child(tr)
			move_child(tr, city.get_index())
			if j == 0:
				sil_glow = tr
			else:
				sil = tr
		_place_sil(vp.y * 0.42)
	pb.position = po.pack_home + Vector2(0, -vp.y * 1.1)
	pb.rotation = 0.08
	Sound.sfx("abil_fire", -4.0)
	tw.tween_method(func(v: float): a = v; _redraw(), 0.0, 1.0, 0.5 * sp)
	if sil:
		tw.tween_callback(Sound.sfx.bind("boss_roar", -4.0))
		tw.set_parallel()
		tw.tween_method(_place_sil, vp.y * 0.42, vp.y * 0.1, 1.0 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.tween_property(sil, "modulate:a", 1.0, 0.5 * sp)
		tw.tween_property(sil_glow, "modulate:a", 0.75, 0.7 * sp)
		tw.set_parallel(false)
	else:
		tw.tween_callback(Sound.sfx.bind("horn", -6.0))
		tw.tween_interval(0.5 * sp)
	# the drop: a fast fall, then the thud
	tw.tween_callback(Sound.sfx.bind("whoosh", -6.0, 0.0, 0.7))
	tw.tween_property(pb, "position", po.pack_home, 0.32 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(func():
		Sound.sfx("cine_boom", -2.0)
		Sound.sfx("abil_thud", 0.0, 0.0, 0.8)
		UIKit.buzz(90)
		if Gfx.level() == Gfx.HIGH:
			po._shake(16.0)
		po._flash(Color(1.0, 0.5, 0.2), 0.16)
		_dust(po.pack_home + Vector2(pb.size.x / 2.0, pb.size.y), 14, pb.size.x * 1.3, Color(0.25, 0.18, 0.16, 0.55))
		_sparks(po.pack_home + Vector2(pb.size.x / 2.0, pb.size.y), 18, [Color(1.0, 0.6, 0.2), Color(1.0, 0.85, 0.4)]))
	tw.tween_property(pb, "rotation", -0.03, 0.12 * sp)
	tw.tween_property(pb, "rotation", 0.0, 0.2 * sp).set_trans(Tween.TRANS_BACK)
	_glint(sp)
	_stamp(sp, Color(1.0, 0.82, 0.6))
	if sil:
		tw.tween_property(sil_glow, "modulate:a", 0.35, 0.4 * sp)
	tw.tween_interval(0.3 * sp)


## The silhouette's feet `below` under the skyline (it rises as this shrinks), centred.
func _place_sil(below: float) -> void:
	for tr in [sil_glow, sil]:
		var r: TextureRect = tr
		r.position = Vector2(vp.x / 2.0 - r.size.x / 2.0, vp.y * horizon + below - r.size.y + (r.size.y - sil.size.y) * 0.5)


## A Legend: a column of gold light, the pack sinking slowly through falling sparkles; a ring of light as it lands.
func _legend(sp: float, pb: Control) -> void:
	pb.position = po.pack_home + Vector2(0, -vp.y * 0.55)
	pb.scale = Vector2.ONE * 0.8
	pb.modulate = Color(1.4, 1.25, 0.9, 0.0)
	po.rays.modulate = Color(1.0, 0.85, 0.4, 0.0)
	Sound.sfx("cine_fanfare", -6.0)
	tw.set_parallel()
	tw.tween_method(func(v: float): beam = v; a = v; _redraw(), 0.0, 1.0, 0.5 * sp)
	tw.tween_property(po.rays, "modulate:a", 0.5, 0.8 * sp)
	tw.tween_property(pb, "modulate:a", 1.0, 0.5 * sp)
	tw.tween_property(pb, "position", po.pack_home, 1.3 * sp).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_property(pb, "scale", Vector2.ONE, 1.3 * sp).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_property(pb, "rotation", 0.0, 1.3 * sp).from(-0.12)
	tw.set_parallel(false)
	tw.tween_callback(func():
		Sound.sfx("cine_shine", -4.0)
		Sound.sfx("abil_chime", -8.0)
		po._flash(Color(1.0, 0.9, 0.6), 0.3)
		_ring(po.pack_home + pb.size / 2.0)
		_sparks(po.pack_home + pb.size / 2.0, 22, [Color(1.0, 0.9, 0.5), Color(1.0, 1.0, 0.85)]))
	tw.tween_property(pb, "modulate", Color.WHITE, 0.4 * sp)
	_stamp(sp, Color(1.0, 0.9, 0.55))
	tw.tween_interval(0.35 * sp)


# ------------------------------------------------------------------ beats
## Down onto the table from wherever it is: a fast fall, a squash, dust (and sparks), and the shake if asked.
func _slam(sp: float, pb: Control, fall: float, power: float, shake: bool) -> void:
	tw.set_parallel()
	tw.tween_property(pb, "position", po.pack_home, fall * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_property(pb, "scale", Vector2.ONE, fall * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_property(pb, "rotation", TAU, fall * sp)
	tw.set_parallel(false)
	tw.tween_callback(func():
		pb.rotation = 0.0
		Sound.sfx("cine_slam" if power >= 1.0 else "abil_thud", -4.0 if power >= 1.0 else -8.0, 0.05)
		UIKit.buzz(int(40 * power))
		if shake:
			po._shake(7.0 * power)
		var at := po.pack_home + Vector2(pb.size.x / 2.0, pb.size.y)
		_dust(at, int(12 * power) + 3, pb.size.x * (0.7 + 0.5 * power))
		if power >= 1.0:
			_sparks(at, 12, [Color(1.0, 0.9, 0.6), cols[0].lightened(0.3)]))
	tw.tween_property(pb, "scale", Vector2(1.0 + 0.07 * power, 1.0 - 0.07 * power), 0.06 * sp)
	tw.tween_property(pb, "scale", Vector2.ONE, 0.22 * sp).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## The foil catches the light: the band sweeps once, bright.
func _glint(sp: float) -> void:
	tw.tween_callback(func():
		po.t = 2.4 * ceil(po.t / 2.4)  # the sheen's next sweep starts now
		po.foil_mat.set_shader_parameter("strength", 1.3)
		var g := create_tween()
		g.tween_method(func(v: float): po.foil_mat.set_shader_parameter("strength", v), 1.3, 0.55, 0.9 * sp))


## The pack's name stamps in (its cloth title, big to its size, with a thud of ink).
func _stamp(sp: float, col := Color.WHITE) -> void:
	tw.tween_callback(func():
		var tb := po.title_bar
		tb.pivot_offset = tb.size / 2.0
		tb.scale = Vector2.ONE * 2.2
		tb.modulate = Color(col.r, col.g, col.b, 0.0))
	tw.set_parallel()
	tw.tween_property(po.title_bar, "scale", Vector2.ONE, 0.16 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_property(po.title_bar, "modulate", Color.WHITE, 0.16 * sp)
	tw.set_parallel(false)
	tw.tween_callback(func():
		Sound.sfx("stamp", -2.0)
		po.sub.modulate.a = 1.0)


func _dust(at: Vector2, k: int, spread: float, col := Color(0.55, 0.47, 0.38, 0.5)) -> void:
	for i in n(k):
		var dx := randf_range(-0.5, 0.5) * spread
		front_motes.add(at + Vector2(dx, randf_range(-6, 4)), Vector2(dx * 1.6, randf_range(-60, -15)), -10.0, randf_range(0.6, 1.0),
			randf_range(6, 14) * maxf(1.0, vp.y / 720.0), col, false, 1.6)


func _sparks(at: Vector2, k: int, cs: Array) -> void:
	for i in n(k):
		var v := Vector2.from_angle(randf_range(-PI * 0.95, -PI * 0.05)) * randf_range(160, 420)
		front_motes.add(at, v, 500.0, randf_range(0.4, 0.8), randf_range(1.5, 3.0), cs[i % cs.size()], true)


func _ring(at: Vector2) -> void:
	var r := PackArt.fx_rect("res://assets/gen/fx/pack_ring.png", 1.0)
	r.modulate = Color(1.0, 0.85, 0.45, 0.9)
	r.pivot_offset = r.size / 2.0
	r.position = at - r.size / 2.0
	r.scale = Vector2.ONE * 0.5
	po.fx_layer.add_child(r)
	var g := r.create_tween().set_parallel()
	g.tween_property(r, "scale", Vector2.ONE * (vp.y / r.size.y) * 1.2, 0.7)
	g.tween_property(r, "modulate:a", 0.0, 0.7)
	g.chain().tween_callback(r.queue_free)


## The beaten army's banner: a pole and a swallow-tailed cloth in its colours (shaded, waving), pivoting at its foot.
func _make_banner(h: float, foot: Vector2) -> Control:
	var b := Control.new()
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.size = Vector2(h * 0.5, h)
	b.position = foot - Vector2(0, h)
	b.pivot_offset = Vector2(0, h)
	var pw := maxf(3.0, h * 0.022)
	var pole := ColorRect.new()
	pole.color = Color(0.3, 0.2, 0.12)
	pole.size = Vector2(pw, h)
	pole.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(pole)
	cloth_wh = Vector2(h * 0.46, h * 0.36)
	cloth = Polygon2D.new()
	cloth.position = Vector2(pw, h * 0.04)
	b.add_child(cloth)
	_wave_cloth()
	var tip := Polygon2D.new()
	tip.polygon = PackedVector2Array([Vector2(-pw * 1.2, 0), Vector2(pw * 0.5, -pw * 4.0), Vector2(pw * 2.2, 0)])
	tip.color = Color(0.86, 0.72, 0.38)
	b.add_child(tip)
	return b


## The cloth: a grid of strips rippling along its length, darker toward the tail, a band of the army's light colour.
func _wave_cloth() -> void:
	if cloth == null:
		return
	var cw := cloth_wh.x
	var ch := cloth_wh.y
	var N := 8
	var pts := PackedVector2Array()
	var cs := PackedColorArray()
	var base: Color = cols[0]
	var top: Array = []
	var bot: Array = []
	for i in N + 1:
		var u := float(i) / N
		var dy := sin(t * 5.0 - u * 5.0) * ch * 0.07 * u
		top.append(Vector2(u * cw, dy))
		bot.append(Vector2(u * cw - (cw * 0.12 if i == N else 0.0), ch + dy))
		var shade := 1.0 - 0.35 * u + 0.12 * sin(t * 5.0 - u * 5.0)
		cs.append(Color(base.r * shade, base.g * shade, base.b * shade))
	# outline as one polygon: along the top, the swallow-tail notch, back along the bottom
	var poly := PackedVector2Array()
	var pc := PackedColorArray()
	for i in N + 1:
		poly.append(top[i])
		pc.append(cs[i])
	poly.append(Vector2(cw * 0.8, ch * 0.5 + (top[N] as Vector2).y))
	pc.append(cs[N])
	for i in range(N, -1, -1):
		poly.append(bot[i])
		pc.append(cs[i].darkened(0.15))
	cloth.polygon = poly
	cloth.vertex_colors = pc


# ------------------------------------------------------------------ the backdrop
func _process(delta: float) -> void:
	t += delta
	if a <= 0.0:
		return
	if kind in ["boss", "premium"]:
		_redraw()
		# embers rising off the fire
		if randf() < delta * 26.0 * fx * a:
			back_motes.add(Vector2(randf() * vp.x, vp.y * horizon + randf_range(-10, 30)), Vector2(randf_range(-20, 20), randf_range(-90, -40)),
				-30.0, randf_range(1.2, 2.4), randf_range(1.0, 2.2), Color(1.0, randf_range(0.4, 0.75), 0.2, 0.9), true)
	elif kind == "legend":
		sky.queue_redraw()
		if randf() < delta * 22.0 * fx * a:
			back_motes.add(Vector2(vp.x / 2.0 + randf_range(-0.22, 0.22) * vp.y, -10), Vector2(randf_range(-10, 10), randf_range(60, 140)),
				0.0, randf_range(1.4, 2.6), randf_range(1.0, 2.4), Color(1.0, 0.92, 0.6, 0.9), true)
	elif kind == "army":
		_wave_cloth()
		if lashed:
			_lash(po.pack_box)
		# smoke drifting over the field
		if randf() < delta * 5.0 * fx * a:
			back_motes.add(Vector2(randf() * vp.x, vp.y * randf_range(horizon - 0.05, horizon + 0.1)), Vector2(randf_range(8, 30), randf_range(-14, -4)),
				0.0, 3.0, randf_range(16, 34) * vp.y / 720.0, Color(0.42, 0.38, 0.36, 0.16), false, 1.2)


func _paint_sky(c: Control) -> void:
	if a <= 0.0:
		return
	var W := vp.x
	var H := vp.y
	var hy := H * horizon
	if kind in ["boss", "premium"]:
		var top := Color(0.06, 0.01, 0.02, 0.96 * a)
		var mid := Color(0.55, 0.12, 0.04, 0.92 * a)
		var low := Color(1.0, 0.5, 0.15, 0.9 * a)
		c.draw_polygon(PackedVector2Array([Vector2(0, 0), Vector2(W, 0), Vector2(W, hy * 0.6), Vector2(0, hy * 0.6)]),
			PackedColorArray([top, top, mid, mid]))
		c.draw_polygon(PackedVector2Array([Vector2(0, hy * 0.6), Vector2(W, hy * 0.6), Vector2(W, hy), Vector2(0, hy)]),
			PackedColorArray([mid, mid, low, low]))
	elif kind == "legend":
		c.draw_rect(Rect2(Vector2.ZERO, vp), Color(0.05, 0.03, 0.12, 0.6 * a))
		var cx := W / 2.0
		var bw := H * 0.24 * beam
		var gold := Color(1.0, 0.86, 0.45, 0.42 * a)
		var clear := Color(1.0, 0.86, 0.45, 0.0)
		c.draw_polygon(PackedVector2Array([Vector2(cx - bw * 0.6, 0), Vector2(cx, 0), Vector2(cx, H), Vector2(cx - bw, H)]),
			PackedColorArray([clear, gold, gold, clear]))
		c.draw_polygon(PackedVector2Array([Vector2(cx, 0), Vector2(cx + bw * 0.6, 0), Vector2(cx + bw, H), Vector2(cx, H)]),
			PackedColorArray([gold, clear, clear, gold]))
	elif kind == "army":
		# dusk over the field the battle was fought on
		var top := Color(0.07, 0.07, 0.13, 0.95 * a)
		var low := Color(0.62, 0.34, 0.2, 0.95 * a)
		c.draw_polygon(PackedVector2Array([Vector2(0, 0), Vector2(W, 0), Vector2(W, hy), Vector2(0, hy)]),
			PackedColorArray([top, top, low, low]))


## In front of the sky (and the silhouette): the burning city, or the army's hills, spears and ground.
func _paint_city(c: Control) -> void:
	if a <= 0.0:
		return
	var W := vp.x
	var H := vp.y
	var hy := H * horizon
	if kind in ["boss", "premium"]:
		# the flames behind the city, flickering
		for f in flames:
			var fx0 := float(f[0]) * W
			var fh := float(f[1]) * H * (0.75 + 0.25 * sin(t * 9.0 + float(f[2])) + 0.1 * sin(t * 23.0 + float(f[2]) * 3.0))
			var fw := fh * 0.42
			c.draw_colored_polygon(PackedVector2Array([Vector2(fx0 - fw, hy + 4), Vector2(fx0 + fw, hy + 4),
				Vector2(fx0 + fw * 0.2 * sin(t * 5.0 + float(f[2])), hy - fh)]), Color(1.0, 0.45, 0.1, 0.75 * a))
			c.draw_colored_polygon(PackedVector2Array([Vector2(fx0 - fw * 0.5, hy + 4), Vector2(fx0 + fw * 0.5, hy + 4),
				Vector2(fx0 + fw * 0.15 * sin(t * 6.0 + float(f[2])), hy - fh * 0.6)]), Color(1.0, 0.85, 0.35, 0.8 * a))
		var ink := Color(0.03, 0.01, 0.01, a)
		for tw0 in towers:
			var x0 := float(tw0[0]) * W
			var x1 := float(tw0[1]) * W
			var th := float(tw0[2]) * H
			c.draw_rect(Rect2(x0, hy - th, x1 - x0, th + 1), ink)
		c.draw_rect(Rect2(0, hy, W, H - hy), Color(0.02, 0.0, 0.0, 0.94 * a))
	elif kind == "army":
		if hills.size() > 2:
			c.draw_colored_polygon(hills, Color(0.1, 0.08, 0.1, a))
		var g0 := Color(0.13, 0.1, 0.08, a)
		var g1 := Color(0.05, 0.04, 0.04, a)
		c.draw_polygon(PackedVector2Array([Vector2(0, hy), Vector2(W, hy), Vector2(W, H), Vector2(0, H)]), PackedColorArray([g0, g0, g1, g1]))
		# broken spears stuck in the ground
		for sp0 in spears:
			var base := Vector2(float(sp0[0]) * W, hy + H * 0.04 + float(sp0[0]) * H * 0.2)
			var L := float(sp0[1]) * H
			c.draw_line(base, base + Vector2.from_angle(float(sp0[2])) * L, Color(0.22, 0.16, 0.1, a), maxf(2.0, H / 360.0))


# ------------------------------------------------------------------ the end (or a tap)
## Done, or skipped: everything to where the pack waits to be torn, the backdrop fading away behind it.
func finish() -> void:
	if done:
		return
	done = true
	lashed = false
	if tw:
		tw.kill()
	var pb := po.pack_box
	pb.position = po.pack_home
	pb.scale = Vector2.ONE
	pb.rotation = 0.0
	pb.modulate = Color.WHITE
	po.title_bar.scale = Vector2.ONE
	po.title_bar.modulate = Color.WHITE
	po.sub.modulate.a = 1.0
	po.foil_mat.set_shader_parameter("strength", 0.55)
	var ra := rays_a
	if kind == "legend":
		po.rays.modulate = Color(1.0, 0.85, 0.4, 0.0)
		ra = 0.35
	if banner:
		banner.visible = false
	var keep_dim := 0.55 if kind in ["boss", "premium", "legend"] else 0.0
	var g := create_tween().set_parallel()
	g.tween_method(func(v: float): a = v; _redraw(), a, keep_dim, 0.5)
	g.tween_property(po.rays, "modulate:a", ra, 0.6)
	if sil:
		g.tween_property(sil, "modulate:a", 0.0, 0.5)
		g.tween_property(sil_glow, "modulate:a", 0.0, 0.5)
	arrived.emit()
