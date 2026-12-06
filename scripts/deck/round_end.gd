class_name RoundEnd
extends CanvasLayer
## The end of a round: about two seconds over the idle battlefield between the battle's finish and the wave's report.
##   clear    the camera eases down to a low, heroic angle beside the King, "WAVE N CLEARED" slams in (Jersey 10, the
##            wave banner's face) on a slate band with a horn, the survivors raise their weapons (the renderer's cheer)
##            and a little dust and a few embers kick up round him.
##   boss     the same, "BOSS DEFEATED" in gold, with a fanfare.
##   fallen   the colour drains slowly from the field (the world image's own pass: no extra layer), the camera settles
##            over the fallen King, and "THE KING HAS FALLEN" comes in red.
##   timeout  the camera draws back, "TIME RAN OUT" in bone.
## Presentation only. DeckScreen sets the report's time (DeckScreen.END_ANIM_MS, wall clock) before this is made and
## opens the report itself when it comes (or on a tap, click or key, through `skip_cb`); this never opens it and
## nothing waits on it. Everything here is a pure function of the wall clock since it began (Time.get_ticks_msec):
## no frame delta, no sim ticks, no timers, no awaited signals, no static state. If a frame of it fails, the next
## frame draws from the clock again, and the report still opens on time.

const BANNER_FONT := preload("res://assets/fonts/jersey-10-latin-400-normal.woff2")
const BODY_FONT := preload("res://assets/fonts/barlow-semi-condensed-latin-600-normal.woff2")
# Slate & Parchment (UIKit's consts: the palette's static vars are not read here)
const GOLD := Color("f0d890")      # the banner's parchment gold (UIKit SLATE BANNER)
const BOSS_GOLD := Color("ffd86a") # the celebration gold (UIKit CELEBRATE GOLD)
const BONE := Color("f8f2e2")
const RED := Color("ec5c4c")
const DIM := Color("a8b2b8")
const PANEL := Color(0.086, 0.11, 0.133, 0.78)
const EDGE := Color("e6d6b0")
const OUTLINE := Color("05070a")

const SLAM_S := 0.32    # when the victory banner lands (s)
const FALL_IN_S := 0.9  # when the defeat banner begins to come in (s)

var kind := "clear"     # clear, boss, fallen, timeout
var field: DeckField
var skip_cb := Callable()
var ms0 := 0
var title := ""
var sub_text := ""
var root: Control
var band: Control
var banner: Label
var sub: Label
var hint: Label
var vs := Vector2(1280, 720)
var c0: Array = []      # the camera when it began: target, dist, pitch, yaw
var c1: Array = []      # where it goes
var _slammed := false
var _fx: Array = []     # the dust and embers (freed by stop())
var _stopped := false
## Where its time comes from: the wall clock (a capture script may hand it a frame-stepped clock to record it smoothly;
## the report's own deadline in DeckScreen always reads the real wall clock).
var clock := Callable()


func _now() -> int:
	return int(clock.call()) if clock.is_valid() else Time.get_ticks_msec()


## Begin (DeckScreen._start_round_end). `skip_cb` is called on a tap, click or key.
func play(field_: DeckField, run: DeckRun, rep: Dictionary, skip_cb_: Callable) -> void:
	ms0 = _now()
	field = field_
	skip_cb = skip_cb_
	layer = 96  # (over the screen's own layers and the level test's badge; hidden as the report opens)
	process_mode = Node.PROCESS_MODE_ALWAYS
	if field.top_layer:
		field.top_layer.visible = false  # (the companies' plates and marks: a clear view of the men; DeckScreen restores it)
	var w := int(rep.get("wave", run.wave))
	if run.state == "over" or bool(rep.get("king_dead", false)):
		kind = "fallen"
		title = "THE KING HAS FALLEN"
		sub_text = "Wave %d" % w
	elif str(rep.get("outcome", "victory")) == "timeout":
		kind = "timeout"
		title = "TIME RAN OUT"
		sub_text = "%d of the enemy still hold the field" % int(rep.get("foes_left", 0))
	elif str(rep.get("boss", "")) != "":
		kind = "boss"
		title = "BOSS DEFEATED"
		sub_text = "%s is beaten" % run.boss_name(w)
	else:
		kind = "clear"
		title = "WAVE %d CLEARED" % w
		var g := int(rep.get("gold", 0))
		sub_text = ("+$%d cash" % g) if g > 0 else ""
	var th := get_parent().get_node_or_null("TestHud") as CanvasLayer if get_parent() else null
	if th:
		th.visible = false  # (the level test's badge would show through the band; stop() brings it back)
	_build()
	_camera_plan()
	if kind in ["clear", "boss"] and field.render and field.render.core:
		field.render.core.cheer = 3.0  # the survivors raise their weapons (the renderer's own cheer)
	if kind == "fallen":
		Sound.music("", 1.2)
	elif kind == "timeout":
		Sound.sfx("toll", -4.0)
	_frame()


func _build() -> void:
	vs = get_viewport().get_visible_rect().size
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP  # (taps land here, not on the field below)
	add_child(root)
	var bsz := int(clampf(minf(vs.x * 0.085, vs.y * 0.2), 44.0, 112.0))
	band = Control.new()
	band.mouse_filter = Control.MOUSE_FILTER_IGNORE
	band.draw.connect(_draw_band)
	root.add_child(band)
	var col := GOLD
	match kind:
		"boss":
			col = BOSS_GOLD
		"fallen":
			col = RED
		"timeout":
			col = BONE
	banner = _label(title, bsz, col, BANNER_FONT)
	banner.add_theme_constant_override("outline_size", maxi(6, bsz / 8))
	banner.add_theme_constant_override("shadow_offset_x", 0)
	banner.add_theme_constant_override("shadow_offset_y", maxi(3, bsz / 16))
	banner.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.55))
	sub = _label(sub_text, int(clampf(bsz * 0.3, 15.0, 24.0)), BONE if kind != "fallen" else Color(0.85, 0.8, 0.78), BODY_FONT)
	hint = _label("Tap to continue", 14, DIM, BODY_FONT)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	# layout: the band a little above the middle, the banner on it, the line below, the hint in the corner
	var bh := banner.get_combined_minimum_size().y
	var cy := maxf(vs.y * 0.22, bh * 0.75)  # (high: the King stands below it)
	band.size = Vector2(vs.x, bh * 1.25 + sub.get_combined_minimum_size().y)
	band.position = Vector2(0, cy - bh * 0.62)
	band.pivot_offset = Vector2(vs.x * 0.5, band.size.y * 0.5)
	banner.size = Vector2(vs.x, bh)
	banner.position = Vector2(0, cy - bh * 0.5)
	banner.pivot_offset = banner.size * 0.5
	var sh := sub.get_combined_minimum_size().y
	sub.size = Vector2(vs.x, sh)
	sub.position = Vector2(0, band.position.y + band.size.y - sh - bh * 0.08)
	hint.size = Vector2(vs.x - 20.0, 20.0)
	hint.position = Vector2(0, vs.y - 30.0)
	for l in [banner, sub, hint]:
		l.modulate.a = 0.0
	band.modulate.a = 0.0


func _label(s: String, size: int, col: Color, f: Font) -> Label:
	var l := Label.new()
	l.text = s
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_override("font", f)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_outline_color", OUTLINE)
	l.add_theme_constant_override("outline_size", maxi(2, size / 6))
	root.add_child(l)
	return l


## The band: slate glass across the screen behind the words, a parchment rule above and below (red when he fell).
func _draw_band() -> void:
	var r := Rect2(Vector2.ZERO, band.size)
	band.draw_rect(r, PANEL)
	var rule := EDGE if kind != "fallen" else Color(0.66, 0.19, 0.16)
	var inset := r.size.x * 0.18
	band.draw_rect(Rect2(inset, 0, r.size.x - inset * 2.0, 2.0), rule)
	band.draw_rect(Rect2(inset, r.size.y - 2.0, r.size.x - inset * 2.0, 2.0), rule)


## Where the camera goes: low beside the King, looking up at him (a win); over him (a fall); drawn back (time out).
func _camera_plan() -> void:
	var cam := field.cam
	if cam == null:
		return
	cam.end_blend()
	cam.arm = 1.0
	cam.shake = 0.0
	c0 = [cam.target, cam.dist, cam.pitch, cam.yaw]
	var kp := field.king_pos()
	var k3 := field._g3(kp, 1.0)
	match kind:
		"fallen":
			# over him, looking down; aimed a little past him so he lies below the banner
			var fy := clampf(float(c0[3]) - 0.12, -cam.yaw_limit, cam.yaw_limit)
			c1 = [k3 + Vector3(0, 0.3, 0) + Basis.from_euler(Vector3(0, fy, 0)) * Vector3(0, 0, -1.6), 8.0, 0.95, fy]
		"timeout":
			c1 = [c0[0], float(c0[1]) * 1.18, float(c0[2]) + 0.1, float(c0[3])]
		_:
			# a low angle: the eye about a man's height off the ground, close, the King in the lower middle
			# (the target above his head: he stands in the lower half of the screen, under the banner)
			var d := 8.0
			var p := 0.08
			var yaw := clampf(float(c0[3]) + 0.3, -cam.yaw_limit, cam.yaw_limit)
			var tgt := k3 + Vector3(0, 2.1, 0)
			var eye := tgt + Basis.from_euler(Vector3(-p, yaw, 0.0)) * Vector3(0, 0, d)
			var gy := field.hill_h(eye.x, eye.z)
			if eye.y < gy + 0.9:  # (rising ground behind him: lift the eye clear of it)
				p = clampf(asin(clampf((gy + 0.9 - tgt.y) / d, -1.0, 1.0)), 0.1, 0.6)
			c1 = [tgt, d, p, yaw]


static func _smooth(x: float) -> float:
	var u := clampf(x, 0.0, 1.0)
	return u * u * (3.0 - 2.0 * u)


static func _out_back(x: float) -> float:
	var k := clampf(x, 0.0, 1.0) - 1.0
	return 1.0 + 2.7 * k * k * k + 1.7 * k * k


func _process(_d: float) -> void:
	_frame()


## Everything as it stands `u` seconds after it began (the wall clock).
func _frame() -> void:
	if _stopped:
		return
	var u := (_now() - ms0) / 1000.0
	if not is_finite(u) or u < 0.0:
		u = 0.0
	_cam(u)
	if kind == "fallen":
		field.set_saturation(1.0 - 0.88 * _smooth(u / 1.5))
		var k := _smooth((u - FALL_IN_S) / 0.7)
		band.modulate.a = k
		banner.modulate.a = k
		banner.scale = Vector2.ONE * lerpf(1.08, 1.0, k)
		sub.modulate.a = _smooth((u - FALL_IN_S - 0.4) / 0.5)
	else:
		var k := clampf((u - SLAM_S) / 0.16, 0.0, 1.0)
		band.modulate.a = _smooth((u - SLAM_S + 0.08) / 0.18)
		band.scale = Vector2(1.0, _smooth((u - SLAM_S + 0.08) / 0.18))
		banner.modulate.a = k
		banner.scale = Vector2.ONE * lerpf(2.0, 1.0, _out_back(k))
		sub.modulate.a = _smooth((u - SLAM_S - 0.3) / 0.3)
		if u >= SLAM_S and not _slammed:
			_slammed = true
			_slam()
		# the slam's jolt: a few pixels, gone in a quarter second
		var j := maxf(0.0, 1.0 - (u - SLAM_S) / 0.25) if u >= SLAM_S else 0.0
		root.position = Vector2(sin(u * 90.0), cos(u * 77.0)) * 5.0 * j
	hint.modulate.a = 0.7 * _smooth((u - 0.8) / 0.4)


func _cam(u: float) -> void:
	var cam := field.cam
	if cam == null or c1.is_empty():
		return
	var e := _smooth(u / (1.9 if kind == "fallen" else 1.4))
	cam.target = (c0[0] as Vector3).lerp(c1[0], e)
	cam.dist = lerpf(float(c0[1]), float(c1[1]), e)
	cam.pitch = lerpf(float(c0[2]), float(c1[2]), e)
	cam.yaw = lerpf(float(c0[3]), float(c1[3]), e)
	cam.apply()
	field._place_overlay()


## The banner lands: its sound, and a little dust and a few embers round the King.
func _slam() -> void:
	if kind == "boss":
		Sound.sfx("cine_fanfare", -5.0)
	elif kind == "clear":
		Sound.sfx("horn", -3.0)
	Sound.sfx("cine_slam", -9.0)
	if kind == "clear" or kind == "boss":
		Sound.sfx("cheer", -9.0)
		var at := field._g3(field.king_pos(), 1.0)
		var low := not UIKit.lights_on()
		_burst(at, 8 if low else 12, Color(0.55, 0.48, 0.38, 0.35), Color(0.45, 0.4, 0.33, 0.0), 0.22, Vector3(1.8, 0.05, 1.8), 0.6, 1.4, 1.0, -0.3)
		if not low:
			_burst(at + Vector3(0, 0.3, 0), 14, Color(1.0, 0.8, 0.4, 1.0), Color(1.0, 0.45, 0.15, 0.0), 0.06, Vector3(1.4, 0.2, 1.4), 1.6, 3.0, 1.3, 0.5)


func _burst(at: Vector3, n: int, c0_: Color, c1_: Color, size: float, box: Vector3, v0: float, v1: float, life: float, grav: float) -> void:
	var w := field.world3d
	if w == null:
		return
	var p := CPUParticles3D.new()
	var q := DeckField.lp_puff(size)
	q.surface_set_material(0, burst_mat(size < 0.2))
	p.mesh = q
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.one_shot = true
	p.explosiveness = 0.85
	p.amount = n
	p.lifetime = life
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = box
	p.direction = Vector3(0, 1, 0)
	p.spread = 60.0
	p.gravity = Vector3(0, grav, 0)
	p.initial_velocity_min = v0
	p.initial_velocity_max = v1
	p.particle_flag_rotate_y = true
	p.angle_max = 360.0
	var g := Gradient.new()
	g.set_color(0, c0_)
	g.set_color(1, c1_)
	p.color_ramp = g
	p.position = at
	w.add_child(p)
	p.emitting = true
	_fx.append(p)


## The bursts' material (the embers unshaded, the dust lit): one each for the session, so the battle can draw it ahead
## (BattleWarm) and its shader is ready when the round ends.
static func burst_mat(unshaded: bool) -> StandardMaterial3D:
	return BattleWarm.kept("round_end_burst_%s" % unshaded, func() -> Material:
		var m := StandardMaterial3D.new()
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED if unshaded else BaseMaterial3D.SHADING_MODE_PER_VERTEX
		m.vertex_color_use_as_albedo = true
		m.roughness = 1.0
		return m) as StandardMaterial3D


func _input(event: InputEvent) -> void:
	var press: bool = (event is InputEventMouseButton and event.pressed) or (event is InputEventScreenTouch and event.pressed) \
		or (event is InputEventKey and event.pressed and not event.echo)
	if not press or _stopped:
		return
	get_viewport().set_input_as_handled()
	if _now() - ms0 > 200 and skip_cb.is_valid():
		skip_cb.call()


## Done (DeckScreen, as the report opens): nothing of it is left on the field.
func stop() -> void:
	_stopped = true
	visible = false
	set_process(false)
	set_process_input(false)
	if is_instance_valid(field):
		if field.render and field.render.core:
			field.render.core.cheer = 0.0
		field.set_saturation(1.0)
		if field.top_layer:
			field.top_layer.visible = true
	var th := get_parent().get_node_or_null("TestHud") as CanvasLayer if get_parent() else null
	if th:
		th.visible = true
	for p in _fx:
		if is_instance_valid(p):
			p.queue_free()
	_fx.clear()
