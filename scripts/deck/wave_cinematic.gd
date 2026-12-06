class_name WaveCinematic
extends CanvasLayer
## The end of a wave as a short cinematic, played over the 3D battlefield before the wave's report (DeckScreen).
## A cleared wave: a gold flash, the camera pushes in on your army while it cheers, the banner slams in with a shine,
## confetti and sparks, the cash counts up and stars stamp in (more for fewer losses). A boss wave adds a crown and a
## longer burst; the campaign's end adds fireworks. A fall: the colour drains to a dark red, the camera sinks onto the
## fallen king, a low boom, the words crack in, ash and embers drift. Every one is skippable (click, tap or key).
## It drives DeckField's camera itself (the field is "done" and idle meanwhile) and emits `done` at the end.
## Low effects (Settings, or ?lowfx) thin the particles and skip the screen grade; headless tests skip it entirely.

## The wave banner keeps its own blocky title face (Jersey 10, SIL OFL); the rest of the UI uses Handjet.
const BANNER_FONT := preload("res://assets/fonts/jersey-10-latin-400-normal.woff2")

signal done

## Demo hooks (main.gd ?demo=clear and friends): force a kind, freeze the sequence at a time, slow it down.
static var force_kind := ""
static var hold_at := -1.0
static var speed := 1.0
static var verbose := false
static var _last_ms := -100000
static var _clears := 0  # cleared waves shown so far: after the first, a routine clear plays its shorter cut

const GOLD := Color("f0d890")  # parchment gold (the Slate & Parchment banner)
const BONE := Color(0.93, 0.86, 0.78)
const BLOOD := Color(0.62, 0.06, 0.06)
const CONF := [Color(1.0, 0.82, 0.3), Color(0.95, 0.3, 0.25), Color(0.35, 0.7, 1.0), Color(0.45, 0.9, 0.45), Color(1, 1, 1), Color(0.85, 0.45, 1.0)]

var field: DeckField
var run: DeckRun
var rep: Dictionary
var kind := "clear"  # clear, timeout, boss, campaign, king, army
var fell := false
var t := 0.0
var dur := 2.8
var low := false
var _ended := false
var _real := 0.0  # real (wall-clock) seconds since it began
var frames := 0  # frames it ran (the end watch's report)
var _ms0 := 0    # when it began (real ms)
var vs := Vector2(1280, 720)
var root: Control
var fx_add: Control   # sparks, rays, glows (additive)
var fx_under: Control
var fx: Control       # confetti, stars, the crown, cracks, ash (normal blend)
var grade: ColorRect  # the screen grade (death)
var dim: ColorRect
var flash: ColorRect
var banner: Label
var kicker: Label
var sub: Label
var cash_lbl: Label
var hint: Label
var shine: ShaderMaterial
var parts: Array = []
var cracks: Array = []  # polylines (screen space)
var stars := 0
var flawless := false
var gold := 0
var _cash_shown := -1
var _beats := {}
var shake := 0.0
var _rng := RandomNumberGenerator.new()
# the camera: where it was when the battle ended, and where the sequence takes it
var c0: Array = []
var focus := Vector3.ZERO
var d1 := 12.0
var p1 := 0.4
var yaw_d := 0.3


## Whether to play at all (never in headless runs or tests, where the report must come at once).
static var force := false  # (tests: play it headless too)
static var test_fail := ""  # (tests: "setup" makes none, "stall" never ticks or ends by itself)


## The plain wave end: no slow-motion finish and no cinematic; the report opens as soon as the wave is over (the
## cinematic stays available behind this switch, and `force` still plays it for its own tests).
## (a constant, not a static var: nothing at load or run time can leave it unset)
const PLAIN_END := true


static func enabled() -> bool:
	if PLAIN_END and not force:
		return false
	return force or not Engine.has_meta("headless_test") and DisplayServer.get_name() != "headless"


## True for a moment after a cinematic ended (the report then skips its own sting).
static func just_played() -> bool:
	return Time.get_ticks_msec() - _last_ms < 1500


func setup(field_: DeckField, run_: DeckRun, rep_: Dictionary) -> WaveCinematic:
	if test_fail == "setup":
		return null
	field = field_
	run = run_
	rep = rep_
	layer = 24
	fell = run.state == "over"
	if fell:
		kind = "king" if rep.get("king_dead", false) else "army"
	elif rep.get("victory", false):
		kind = "campaign"
	elif str(rep.get("outcome", "victory")) == "timeout":
		kind = "timeout"
	elif str(rep.get("boss", "")) != "":
		kind = "boss"
	if force_kind != "":
		kind = force_kind
		fell = kind in ["king", "army"]
	# (unhurried: the camera's move takes nearly all of it, and the end holds a moment before the report)
	dur = {"clear": 3.8, "timeout": 3.8, "boss": 4.8, "campaign": 5.8, "king": 5.0, "army": 5.0}[kind]
	if kind == "clear":
		_clears += 1
		if _clears > 1:
			dur = 2.9  # (the stars are in by 2.4 s; a repeat clear needn't hold the field longer)
	low = not UIKit.lights_on()
	gold = int(rep.get("gold", 0))
	var after := 0
	var lost := 0
	for sid in rep.get("stacks", {}):
		after += int(rep["stacks"][sid].get("troops", 0))
		lost += int(rep["stacks"][sid].get("lost", 0))
	var surv := float(after) / maxf(1.0, float(after + lost))
	stars = 3 if surv >= 0.85 else (2 if surv >= 0.55 else 1)
	if kind == "timeout":
		stars = 0  # a draw earns no stars
	flawless = lost == 0 and after > 0 and kind != "timeout"
	_rng.seed = int(rep.get("wave", 1)) * 7919 + 17
	return self


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if test_fail == "stall":
		process_mode = Node.PROCESS_MODE_DISABLED
	elif hold_at < 0.0:
		get_tree().create_timer(dur / maxf(0.05, speed) + 3.0, true, false, true).timeout.connect(_failsafe)
	_ms0 = Time.get_ticks_msec()
	vs = get_viewport().get_visible_rect().size
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(root)
	if fell and not low:
		grade = ColorRect.new()
		grade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		grade.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var gm := ShaderMaterial.new()
		gm.shader = load("res://shaders/cine_screen.gdshader")
		grade.material = gm
		root.add_child(grade)
	dim = ColorRect.new()
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dim.color = Color(0, 0, 0, 0)
	root.add_child(dim)
	fx_under = Control.new()
	fx_under.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	fx_under.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fx_under.draw.connect(_draw_under)
	root.add_child(fx_under)
	fx_add = Control.new()
	fx_add.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	fx_add.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var am := CanvasItemMaterial.new()
	am.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	fx_add.material = am
	fx_add.draw.connect(_draw_add)
	root.add_child(fx_add)
	# the words
	var bsz := int(clampf(vs.x * (0.115 if not fell else 0.105), 56.0, 168.0))
	kicker = _text("", int(bsz * 0.42), GOLD if not fell else BONE.darkened(0.2))
	banner = _text(_title(), bsz, GOLD if not fell else BONE)
	banner.add_theme_constant_override("outline_size", maxi(8, bsz / 7))
	banner.add_theme_constant_override("shadow_offset_x", maxi(3, bsz / 18))
	banner.add_theme_constant_override("shadow_offset_y", maxi(4, bsz / 14))
	banner.add_theme_color_override("font_outline_color", Color(0.03, 0.02, 0.02) if not fell else Color(0.08, 0.0, 0.0))
	banner.add_theme_color_override("font_shadow_color", Color(0.3, 0.05, 0.02, 0.9))
	shine = ShaderMaterial.new()
	shine.shader = load("res://shaders/cine_shine.gdshader")
	banner.material = shine
	cash_lbl = _text("", int(bsz * 0.55), GOLD)
	sub = _text("", int(bsz * 0.32), UIKit.INK if not fell else BONE.darkened(0.15))
	fx = Control.new()
	fx.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	fx.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fx.draw.connect(_draw_fx)
	root.add_child(fx)
	flash = ColorRect.new()
	flash.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	flash.color = Color(1, 0.95, 0.8, 0.0)
	root.add_child(flash)
	hint = _text("Tap to skip", 15, UIKit.DIM)
	hint.modulate.a = 0.0
	for l in [kicker, banner, cash_lbl, sub]:
		l.modulate.a = 0.0
	match kind:
		"boss":
			kicker.text = ("%s IS BEATEN" % run.boss_name(int(rep.get("wave", run.wave)))).to_upper()
		"campaign":
			kicker.text = "ALL 100 ARMIES BEATEN"
		"king", "army":
			sub.text = "Wave %d  -  %d enemies slain on this run" % [int(rep.get("wave", run.wave)), run.kills_total]
	_layout_text()
	_camera_plan()
	if verbose:
		print("cinematic start %s" % kind)  # demos: the screenshot script waits for this
		print("cam from %s to %s dist %s pitch %s" % [str(c0), str(focus), d1, p1])
	if fell:
		Sound.music("", 1.4)
	elif kind != "timeout":
		field.render.core.cheer = dur


func _title() -> String:
	match kind:
		"king":
			return "THE KING HAS FALLEN"
		"army":
			return "YOUR ARMY IS DESTROYED"
		"campaign":
			return "THE CAMPAIGN IS WON"
		"timeout":
			return "TIME RAN OUT"
	return "WAVE %d CLEARED" % int(rep.get("wave", run.wave))


func _text(s: String, size: int, col: Color) -> Label:
	var l := UIKit.label(s, size, col, HORIZONTAL_ALIGNMENT_CENTER)
	l.add_theme_font_override("font", BANNER_FONT)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(l)
	return l


## Centre every line across the screen at its height (the banner a little above the middle).
func _layout_text() -> void:
	var cy := vs.y * (0.4 if not fell else 0.42)
	var rows := [[kicker, -0.95], [banner, 0.0], [cash_lbl, 0.95], [sub, 1.0 if fell else 1.75]]
	var bh := banner.get_combined_minimum_size().y
	for r in rows:
		var l: Label = r[0]
		var ms := l.get_combined_minimum_size()
		l.size = Vector2(vs.x, ms.y)
		l.position = Vector2(0, cy + float(r[1]) * bh * 0.72 - ms.y * 0.5)
		l.pivot_offset = l.size * 0.5
	hint.size = Vector2(vs.x - 24.0, 24)
	hint.position = Vector2(0, vs.y - 34.0)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT


func _camera_plan() -> void:
	var cam := field.cam
	cam.arm = 1.0  # (the third-person spring arm is the fight's)
	c0 = [cam.target, cam.dist, cam.pitch, cam.yaw]
	var sim := field.sim
	var kp := BattleCamera.to3d(sim.pos[0])
	if fell:
		focus = kp
		d1 = clampf(cam.dist * 0.35, 5.0, 7.5)
		p1 = 1.0  # look down on him
		yaw_d = -0.15
		return
	# the army: the middle of every soldier still standing, pulled toward the king
	var c := Vector2.ZERO
	var n := 0
	for i in range(1, sim.n):
		if sim.team[i] == 0 and sim.alive[i] == 1:
			c += sim.pos[i]
			n += 1
	focus = kp if n == 0 else kp.lerp(BattleCamera.to3d(c / n), 0.55)
	d1 = clampf(cam.dist * 0.7, 10.0, 16.0)
	p1 = maxf(0.4, cam.pitch + 0.05)
	yaw_d = 0.2


func _input(event: InputEvent) -> void:
	var press: bool = (event is InputEventMouseButton and event.pressed) or (event is InputEventScreenTouch and event.pressed) \
		or (event is InputEventKey and event.pressed and not event.echo)
	if not press:
		return
	get_viewport().set_input_as_handled()
	if t > 0.1 and hold_at < 0.0:
		skip()


## Jump to the closing fade.
func skip() -> void:
	if t < dur - 0.3:
		t = dur - 0.3
		_beats["skipped"] = true


func _process(delta: float) -> void:
	if _ended:
		return
	frames += 1
	if not is_finite(delta) or delta < 0.0:
		delta = 0.0
	var dt := minf(delta, 0.1) * speed
	if hold_at >= 0.0:
		dt = clampf(hold_at - t, 0.0, dt)
	t += dt
	_real = (Time.get_ticks_msec() - _ms0) / 1000.0  # (the wall clock: a frame time stuck at zero still ends it)
	# (the end first: an error in the effects below must never keep the cinematic, and the field under it, for ever;
	# nor may anything hold it past a few seconds of real time)
	if (t >= dur or _real > dur / maxf(0.05, speed) + 2.0) and hold_at < 0.0:
		_finish()
		return
	_flash_tick()  # (first: an error in the effects below can't leave the flash standing)
	if fell:
		_fall(dt)
	else:
		_win(dt)
	_flash_tick()  # (and again: a flash set this frame shows at once)
	_cam(dt)
	_tick_parts(dt)
	hint.modulate.a = clampf((t - 0.6) * 2.0, 0.0, 0.55) * (1.0 - _fade())
	fx.queue_redraw()
	fx_under.queue_redraw()
	fx_add.queue_redraw()


func _finish() -> void:
	if _ended:
		return
	_ended = true
	_last_ms = Time.get_ticks_msec()
	if root:
		root.visible = false  # (nothing of it stays on screen, whatever happens next)
	if is_instance_valid(field) and field.render and field.render.core:
		field.render.core.cheer = 0.0
	if is_instance_valid(field) and field.cam:
		field.cam.shake = 0.0
	queue_free()
	done.emit()


## The full-screen flash: a colour that fades out at `rate` alpha a second from the moment it is set, worked out from
## the sequence's clock each frame (not run down frame by frame), so nothing can leave it standing.
var _flash_c := Color(1, 1, 1, 0)
var _flash_t := 0.0
var _flash_rate := 3.2


func _flash_set(c: Color, rate: float) -> void:
	if Game.p.get("settings", {}).get("reduced_flashes", false):
		c.a *= 0.4
	_flash_c = c
	_flash_t = t
	_flash_rate = rate


func _flash_tick() -> void:
	if flash == null:
		return
	var a := maxf(0.0, _flash_c.a - (t - _flash_t) * _flash_rate) * (1.0 - _fade())
	flash.color = Color(_flash_c.r, _flash_c.g, _flash_c.b, a)


## A last resort in real time, whatever happens to the frames: the sequence ends and hands over to the report.
func _failsafe() -> void:
	if not _ended:
		push_warning("WaveCinematic: ended by its failsafe at t %.2f" % t)
		_finish()


## 0 until the last 0.3 s, then 1 at the end.
func _fade() -> float:
	return clampf((t - (dur - 0.3)) / 0.3, 0.0, 1.0)


func _beat(name: String, at: float) -> bool:
	if t >= at and not _beats.has(name):
		_beats[name] = true
		return not _beats.has("skipped")
	return false


# ------------------------------------------------------------------ a cleared wave
func _win(_dt: float) -> void:
	var big := kind not in ["clear", "timeout"]
	var land := 0.3
	if _beat("hit", 0.0):
		_flash_set(Color(1, 0.95, 0.8, 0.75), 3.2)
		shake = 3.0
		_burst(Vector2(vs.x * 0.5, vs.y * 0.45), 24, "spark", 900.0)
	# the banner slams down
	var k := clampf((t - 0.1) / (land - 0.1), 0.0, 1.0)
	banner.scale = Vector2.ONE * lerpf(2.8, 1.0, _out_back(k))
	banner.modulate.a = clampf(k * 3.0, 0.0, 1.0)
	if _beat("land", land):
		Sound.sfx("cine_slam", -2.0)
		Sound.sfx("cine_fanfare_big" if big else "cine_fanfare", -1.0)
		Sound.sfx("cheer", -8.0)
		UIKit.buzz(60)
		shake = 10.0
		_flash_set(Color(1.0, 0.85, 0.45, 0.6), 3.2)
		var c := banner.position + banner.size * 0.5
		_burst(c, 150 if big else 110, "conf", 1100.0)
		_burst(c, 60, "spark", 1300.0)
		_ring(c)
	shine.set_shader_parameter("glow", clampf(1.0 - (t - land) / 0.35, 0.0, 1.0) if t >= land else 0.0)
	# the shine: a band of light sweeps across the words
	var sw := (t - 0.6) / 0.5
	var bw := banner.get_combined_minimum_size().x
	shine.set_shader_parameter("sweep", lerpf(vs.x * 0.5 - bw * 0.7, vs.x * 0.5 + bw * 0.7, sw) if sw >= 0.0 and sw <= 1.0 else -9999.0)
	if _beat("shine", 0.6):
		Sound.sfx("cine_shine", -4.0)
	# the kicker (boss / campaign) drops in above
	if kicker.text != "":
		var kk := clampf((t - 0.75) / 0.2, 0.0, 1.0)
		kicker.modulate.a = kk
		kicker.scale = Vector2.ONE * lerpf(1.6, 1.0, _out_back(kk))
		if _beat("kicker", 0.85):
			Sound.sfx("stamp", -4.0)
			shake = maxf(shake, 5.0)
			_burst(kicker.position + kicker.size * 0.5, 40, "spark", 700.0)
	# the cash counts up
	if gold > 0:
		var ck := clampf((t - 0.8) / 0.75, 0.0, 1.0)
		cash_lbl.modulate.a = clampf((t - 0.75) * 6.0, 0.0, 1.0)
		var shown := int(round(gold * (1.0 - pow(1.0 - ck, 2.0))))
		if shown != _cash_shown and t >= 0.8:
			_cash_shown = shown
			cash_lbl.text = "+$%d" % shown
			Sound.sfx("coin", -10.0, 0.0, 1.0 + ck * 0.5)
			cash_lbl.scale = Vector2.ONE * 1.12
			if randf() < 0.5:
				_spawn_coin(cash_lbl.position + cash_lbl.size * 0.5)
		cash_lbl.scale = cash_lbl.scale.lerp(Vector2.ONE, 0.25)
	# the stars stamp in
	for i in stars:
		if _beat("star%d" % i, 1.65 + i * 0.2):
			Sound.sfx("stamp", -2.0, 0.0, 1.0 + i * 0.12)
			shake = maxf(shake, 4.0 + i * 1.5)
			_burst(_star_pos(i), 30 if not low else 10, "spark", 600.0)
	if flawless and _beat("flawless", 1.65 + stars * 0.2 + 0.1):
		Sound.sfx("cine_shine", -6.0, 0.0, 1.2)
	# the crown for a beaten boss, fireworks for the end of the campaign
	if big and _beat("crown", 1.0):
		Sound.sfx("cine_slam", -6.0, 0.0, 1.25)
		_burst(_crown_pos(), 50, "spark", 800.0)
	if kind == "campaign":
		var fw_i := int((t - 0.7) / 0.32)
		if t > 0.7 and t < dur - 0.6 and _beat("fw%d" % fw_i, 0.7 + fw_i * 0.32):
			var p := Vector2(_rng.randf_range(0.12, 0.88) * vs.x, _rng.randf_range(0.1, 0.36) * vs.y)
			_firework(p)
	# a steady trickle of confetti while it lasts
	if not low and t > land and t < dur - 0.5 and _rng.randf() < (0.55 if big else 0.3):
		_add("conf", Vector2(_rng.randf() * vs.x, -10.0), Vector2(_rng.randf_range(-40, 40), _rng.randf_range(60, 160)), CONF[_rng.randi() % CONF.size()])
	dim.color = Color(0.03, 0.02, 0.0, 0.28 * clampf(t / 0.3, 0.0, 1.0))
	var f := _fade()
	root.modulate.a = 1.0 - f


# ------------------------------------------------------------------ a fall
func _fall(dt: float) -> void:
	var gk := clampf(t / 0.9, 0.0, 1.0)
	if grade:
		var gm := grade.material as ShaderMaterial
		gm.set_shader_parameter("desat", 0.85 * gk)
		gm.set_shader_parameter("tint", Color(1.0, 1.0 - 0.28 * gk, 1.0 - 0.32 * gk))
		gm.set_shader_parameter("vig", 0.9 * gk)
		gm.set_shader_parameter("dark", 0.55 * _fade())
	dim.color = Color(0.12, 0.0, 0.0, (0.25 if grade == null else 0.08) * gk + 0.6 * _fade())
	if _beat("boom", 0.12):
		Sound.sfx("cine_boom", 0.0)
		Sound.sfx("toll", -6.0)
		UIKit.buzz(120)
		shake = 12.0
		_flash_set(Color(0.0, 0.0, 0.0, 0.7), 1.6)
		_burst(_screen_of_king(), 40, "ash", 380.0)
	# the words: they sink in heavily, then crack
	var k := clampf((t - 0.55) / 0.55, 0.0, 1.0)
	banner.modulate.a = k
	banner.scale = Vector2.ONE * lerpf(1.3, 1.0, 1.0 - pow(1.0 - k, 3.0))
	if _beat("crack", 1.15):
		Sound.sfx("cine_crack", -1.0)
		Sound.sfx("cine_slam", -8.0, 0.0, 0.6)
		shake = maxf(shake, 7.0)
		_make_cracks()
		_flash_set(Color(0.5, 0.05, 0.02, 0.35), 1.6)
		for i in (30 if not low else 10):
			var r := _banner_rect()
			_add("chip", Vector2(_rng.randf_range(r.position.x, r.end.x), _rng.randf_range(r.position.y + r.size.y * 0.3, r.end.y)),
				Vector2(_rng.randf_range(-90, 90), _rng.randf_range(-160, 20)), Color(0.55, 0.47, 0.42))
	if t > 1.15 and t < 1.6:
		banner.position.x = _rng.randf_range(-3.0, 3.0) * (1.6 - t) * 2.0
	elif t >= 1.6:
		banner.position.x = 0.0
	sub.modulate.a = clampf((t - 1.7) / 0.5, 0.0, 1.0)
	# embers rise, ash falls
	var rate := (0.45 if low else 1.0) * clampf(t / 0.5, 0.0, 1.0)
	if _rng.randf() < rate * 0.9:
		_add("ember", Vector2(_rng.randf() * vs.x, vs.y + 8.0), Vector2(_rng.randf_range(-20, 20), _rng.randf_range(-120, -60)), Color(1.0, _rng.randf_range(0.35, 0.6), 0.15))
	if _rng.randf() < rate * 0.8:
		_add("ash", Vector2(_rng.randf() * vs.x, -8.0), Vector2(_rng.randf_range(-15, 25), _rng.randf_range(25, 60)), Color(0.42, 0.4, 0.4))
	for l in [banner, sub]:
		l.modulate.a *= 1.0 - _fade()


var _dt_prev := 0.016
func _dt_last() -> float:
	return _dt_prev


# ------------------------------------------------------------------ camera
func _cam(dt: float) -> void:
	_dt_prev = dt
	var cam := field.cam
	# one slow, calm move over nearly the whole sequence: eased in and out (a sine), no lunge
	var span := dur - 0.4
	var u := clampf(t / span, 0.0, 1.0)
	u = 0.5 - 0.5 * cos(u * PI)
	cam.target = (c0[0] as Vector3).lerp(focus, u)
	var punch := 0.0
	if not fell and t > 0.3:
		punch = 0.04 * exp(-(t - 0.3) * 4.0)  # the slam nudges the lens in
	cam.dist = lerpf(float(c0[1]), d1, u) * (1.0 - punch)
	cam.pitch = lerpf(float(c0[2]), p1, u)
	cam.yaw = float(c0[3]) + yaw_d * u
	shake = maxf(0.0, shake - dt * 16.0)
	cam.shake = shake
	cam.apply()
	field._place_overlay()
	root.position = Vector2(_rng.randf_range(-1, 1), _rng.randf_range(-1, 1)) * shake * 0.6


func _screen_of_king() -> Vector2:
	return field.cam.screen_of(field.sim.pos[0])


# ------------------------------------------------------------------ particles
func _add(k: String, p: Vector2, v: Vector2, col: Color) -> void:
	if parts.size() > (240 if low else 700):
		return
	var life := {"conf": 2.6, "spark": 0.7, "coin": 1.1, "ember": 3.5, "ash": 4.5, "chip": 1.4, "fw": 1.3}[k] as float
	parts.append({"k": k, "p": p, "v": v, "c": col, "t": 0.0, "life": life * _rng.randf_range(0.7, 1.1),
		"r": _rng.randf() * TAU, "w": _rng.randf_range(-9.0, 9.0), "s": _rng.randf_range(0.7, 1.3), "ph": _rng.randf() * TAU})


func _burst(c: Vector2, n: int, k: String, spd: float) -> void:
	if low:
		n = maxi(4, n / 3)
	for i in n:
		var a := _rng.randf() * TAU
		var s := spd * _rng.randf_range(0.25, 1.0)
		var v := Vector2(cos(a), sin(a)) * s
		if k == "conf":
			v.y -= spd * 0.35
		var col: Color = CONF[_rng.randi() % CONF.size()] if k == "conf" else (Color(1.0, 0.85, 0.45) if k == "spark" else Color(0.35, 0.33, 0.33))
		_add(k, c, v, col)


func _spawn_coin(c: Vector2) -> void:
	_add("coin", c + Vector2(_rng.randf_range(-60, 60), 0), Vector2(_rng.randf_range(-160, 160), _rng.randf_range(-420, -240)), GOLD)


func _firework(c: Vector2) -> void:
	var col := Color.from_hsv(_rng.randf(), 0.65, 1.0)
	Sound.sfx("cine_crack", -16.0, 0.1, 1.6)
	Sound.sfx("cine_shine", -12.0, 0.1, 0.8)
	var n := 46 if not low else 16
	for i in n:
		var a := TAU * i / n + _rng.randf() * 0.1
		_add("fw", c, Vector2(cos(a), sin(a)) * _rng.randf_range(180, 300), col)


var _rings: Array = []
func _ring(c: Vector2) -> void:
	_rings.append({"c": c, "t": 0.0})


func _tick_parts(dt: float) -> void:
	var keep: Array = []
	for P in parts:
		P["t"] = float(P["t"]) + dt
		if float(P["t"]) >= float(P["life"]):
			continue
		var v: Vector2 = P["v"]
		match str(P["k"]):
			"conf":
				v.y += 520.0 * dt
				v *= pow(0.12, dt)  # air drag: it floats once it slows
				v.x += sin(float(P["t"]) * 6.0 + float(P["ph"])) * 140.0 * dt
			"spark":
				v *= pow(0.02, dt)
			"coin", "chip":
				v.y += 1100.0 * dt
			"fw":
				v *= pow(0.25, dt)
				v.y += 90.0 * dt
			"ember":
				v.x += sin(float(P["t"]) * 2.0 + float(P["ph"])) * 30.0 * dt
			"ash":
				v.x += sin(float(P["t"]) * 1.3 + float(P["ph"])) * 18.0 * dt
		P["v"] = v
		P["p"] = (P["p"] as Vector2) + v * dt
		P["r"] = float(P["r"]) + float(P["w"]) * dt
		keep.append(P)
	parts = keep
	for R in _rings:
		R["t"] = float(R["t"]) + dt
	_rings = _rings.filter(func(R): return float(R["t"]) < 0.6)


# ------------------------------------------------------------------ drawing
func _draw_add() -> void:
	var c := banner.position + banner.size * 0.5
	if not fell and t > 0.25:
		# slow god-rays behind the banner
		var a := clampf((t - 0.25) * 3.0, 0.0, 1.0) * (1.0 - _fade()) * (0.2 if kind == "clear" else 0.28)
		var R := vs.length() * 0.55
		var nr := 12
		var edge := Color(1.0, 0.6, 0.2, 0.0)
		for i in nr:
			var ang := t * 0.3 + TAU * i / nr
			var w := 0.06 + 0.02 * sin(t * 2.0 + i)
			fx_add.draw_polygon(PackedVector2Array([c, c + Vector2(cos(ang - w), sin(ang - w)) * R, c + Vector2(cos(ang + w), sin(ang + w)) * R]),
				PackedColorArray([Color(1.0, 0.8, 0.4, a), edge, edge]))
	for Rg in _rings:
		var u := float(Rg["t"]) / 0.6
		fx_add.draw_arc(Rg["c"], 40.0 + u * vs.x * 0.45, 0, TAU, 64, Color(1.0, 0.85, 0.5, (1.0 - u) * 0.8), 10.0 * (1.0 - u) + 2.0)
	for P in parts:
		var k := str(P["k"])
		var p: Vector2 = P["p"]
		var life := 1.0 - float(P["t"]) / float(P["life"])
		var col: Color = P["c"]
		match k:
			"spark", "fw":
				var v: Vector2 = P["v"]
				var tail := v * (0.04 if k == "spark" else 0.06)
				col.a = life
				fx_add.draw_line(p - tail, p, col, 3.0 * float(P["s"]))
				fx_add.draw_rect(Rect2(p - Vector2(2, 2), Vector2(4, 4)), Color(1, 1, 0.9, life))
			"ember":
				var fl := 0.6 + 0.4 * sin(float(P["t"]) * 17.0 + float(P["ph"]))
				col.a = minf(1.0, life * 2.0) * fl
				var s := 4.0 * float(P["s"])
				fx_add.draw_rect(Rect2(p - Vector2(s, s) * 0.5, Vector2(s, s)), col)
				fx_add.draw_rect(Rect2(p - Vector2(s, s) * 1.5, Vector2(s, s) * 3.0), Color(col.r, col.g * 0.6, 0.0, col.a * 0.15))


## Under the words: a band of shadow behind a fall's title.
func _draw_under() -> void:
	if not fell:
		return
	var ba := clampf((t - 0.4) / 0.6, 0.0, 1.0) * (1.0 - _fade())
	var br := _banner_rect()
	var cyb := br.get_center().y + br.size.y * 0.3
	for k in 6:
		var hh := br.size.y * (0.6 + k * 0.3)
		fx_under.draw_rect(Rect2(0, cyb - hh, vs.x, hh * 2.0), Color(0.03, 0.0, 0.0, 0.12 * ba))


func _draw_fx() -> void:
	var fa := 1.0 - _fade()
	for P in parts:
		var k := str(P["k"])
		var p: Vector2 = P["p"]
		var life := 1.0 - float(P["t"]) / float(P["life"])
		var col: Color = P["c"]
		match k:
			"conf":
				col.a = minf(1.0, life * 3.0)
				var flip := absf(sin(float(P["t"]) * 7.0 + float(P["ph"])))
				fx.draw_set_transform(p, float(P["r"]), Vector2(1.0, maxf(0.15, flip)))
				var s := 15.0 * float(P["s"])
				fx.draw_rect(Rect2(-s * 0.5, -s * 0.3, s, s * 0.6), col.darkened(0.25 * (1.0 - flip)))
			"coin":
				col.a = minf(1.0, life * 3.0)
				var sx := absf(cos(float(P["t"]) * 9.0 + float(P["ph"])))
				fx.draw_set_transform(p, 0.0, Vector2(maxf(0.2, sx), 1.0))
				fx.draw_circle(Vector2.ZERO, 10.0, Color(0.45, 0.28, 0.05, col.a))
				fx.draw_circle(Vector2.ZERO, 8.0, col)
				fx.draw_rect(Rect2(-2, -5, 3, 10), Color(1, 0.97, 0.75, col.a))
			"ash":
				col.a = minf(1.0, life * 2.0) * 0.8
				var s2 := 3.0 * float(P["s"])
				fx.draw_set_transform(p, float(P["r"]) * 0.3, Vector2.ONE)
				fx.draw_rect(Rect2(-s2 * 0.5, -s2 * 0.5, s2, s2), col)
			"chip":
				col.a = minf(1.0, life * 3.0)
				var s3 := 6.0 * float(P["s"])
				fx.draw_set_transform(p, float(P["r"]), Vector2.ONE)
				fx.draw_rect(Rect2(-s3 * 0.5, -s3 * 0.5, s3, s3), Color(0.1, 0.02, 0.02, col.a))
				fx.draw_rect(Rect2(-s3 * 0.5 + 1, -s3 * 0.5 + 1, s3 - 2, s3 - 2), col)
		fx.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if not fell:
		for i in stars:
			var at := 1.65 + i * 0.2
			if t < at:
				continue
			var k := clampf((t - at) / 0.16, 0.0, 1.0)
			var sc := lerpf(2.6, 1.0, _out_back(k))
			_star(_star_pos(i), 34.0 * sc * _ui_k(), Color(1, 1, 1, k * fa))
		if flawless and t >= 1.65 + stars * 0.2 + 0.1:
			var k2 := clampf((t - 1.75 - stars * 0.2) / 0.2, 0.0, 1.0)
			var f := UIKit.font("title")
			var fs := int(40 * _ui_k())
			var txt := "FLAWLESS"
			var p0 := _star_pos(stars - 1) + Vector2(44.0 * _ui_k(), fs * 0.35)
			fx.draw_string_outline(f, p0, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 6, Color(0.1, 0.05, 0.0, k2 * fa))
			fx.draw_string(f, p0, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0.6, 1.0, 0.6, k2 * fa))
		if kind not in ["clear", "timeout"] and t >= 1.0:
			var kc := clampf((t - 1.0) / 0.18, 0.0, 1.0)
			_crown(_crown_pos(), 70.0 * lerpf(2.4, 1.0, _out_back(kc)) * _ui_k(), kc * fa)
	else:
		# the cracks through the words: dark splits with a hot red edge
		var ck := clampf((t - 1.15) / 0.18, 0.0, 1.0)
		for C in cracks:
			var pts: PackedVector2Array = C
			var m := maxi(2, int(pts.size() * ck))
			var seg := pts.slice(0, m)
			var a := (1.0 - _fade())
			fx.draw_polyline(seg, Color(0.85, 0.15, 0.05, 0.6 * a), 7.0)
			fx.draw_polyline(seg, Color(0.04, 0.0, 0.0, a), 4.0)


func _ui_k() -> float:
	return clampf(vs.x / 1280.0, 0.65, 1.3)


func _star_pos(i: int) -> Vector2:
	var cy := sub.position.y + sub.size.y * 0.5 - (0.0 if gold > 0 else banner.size.y * 0.5)
	var gap := 84.0 * _ui_k()
	return Vector2(vs.x * 0.5 + (i - (stars - 1) * 0.5) * gap - (40.0 * _ui_k() if flawless else 0.0), cy)


func _crown_pos() -> Vector2:
	var y := (kicker.position.y if kicker.text != "" else banner.position.y) - 40.0 * _ui_k()
	return Vector2(vs.x * 0.5, y)


func _banner_rect() -> Rect2:
	var ms := banner.get_combined_minimum_size()
	return Rect2(Vector2((vs.x - ms.x) * 0.5, banner.position.y), ms)


func _star(c: Vector2, r: float, mod: Color) -> void:
	var pts := PackedVector2Array()
	var inner := PackedVector2Array()
	for i in 10:
		var a := -PI / 2.0 + i * PI / 5.0
		var rr := r if i % 2 == 0 else r * 0.45
		pts.append(c + Vector2(cos(a), sin(a)) * rr)
		inner.append(c + Vector2(cos(a), sin(a)) * rr * 0.72 + Vector2(0, -r * 0.04))
	var out := PackedVector2Array()
	for i in 10:
		var a := -PI / 2.0 + i * PI / 5.0
		var rr := (r if i % 2 == 0 else r * 0.45) + 5.0
		out.append(c + Vector2(cos(a), sin(a)) * rr + Vector2(0, 3))
	fx.draw_colored_polygon(out, Color(0.12, 0.05, 0.0, mod.a))
	fx.draw_colored_polygon(pts, Color(0.85, 0.55, 0.1, mod.a))
	fx.draw_colored_polygon(inner, Color(1.0, 0.86, 0.35, mod.a))
	fx.draw_rect(Rect2(c + Vector2(-r * 0.2, -r * 0.45), Vector2(r * 0.14, r * 0.3)), Color(1, 1, 0.85, mod.a))


func _crown(c: Vector2, w: float, a: float) -> void:
	var h := w * 0.62
	var base := c + Vector2(0, h * 0.4)
	var pts := PackedVector2Array([base + Vector2(-w * 0.5, 0), base + Vector2(-w * 0.55, -h), base + Vector2(-w * 0.25, -h * 0.45),
		base + Vector2(0, -h * 1.15), base + Vector2(w * 0.25, -h * 0.45), base + Vector2(w * 0.55, -h), base + Vector2(w * 0.5, 0)])
	var o := PackedVector2Array()
	for p in pts:
		o.append(c + (p - c) * 1.12 + Vector2(0, 3))
	fx.draw_colored_polygon(o, Color(0.12, 0.05, 0.0, a))
	fx.draw_colored_polygon(pts, Color(1.0, 0.78, 0.25, a))
	fx.draw_rect(Rect2(base + Vector2(-w * 0.5, -h * 0.22), Vector2(w, h * 0.22)), Color(0.85, 0.55, 0.1, a))
	for k in 3:
		var gp := base + Vector2((k - 1) * w * 0.3, -h * 0.11)
		fx.draw_rect(Rect2(gp - Vector2(4, 4), Vector2(8, 8)), [Color(0.9, 0.15, 0.2, a), Color(0.25, 0.55, 1.0, a), Color(0.9, 0.15, 0.2, a)][k])
	for x in [-0.55, 0.0, 0.55]:
		var tip := base + Vector2(w * x, -h * (1.15 if x == 0.0 else 1.0))
		fx.draw_circle(tip, 5.0, Color(1, 0.95, 0.7, a))


## Jagged splits across the banner, from a few impact points.
func _make_cracks() -> void:
	var r := _banner_rect()
	for i in 5:
		var p := Vector2(_rng.randf_range(r.position.x + r.size.x * 0.1, r.end.x - r.size.x * 0.1), r.position.y + _rng.randf_range(0.0, 0.2) * r.size.y)
		var pts := PackedVector2Array([p])
		var dir := Vector2(_rng.randf_range(-0.6, 0.6), 1.0).normalized()
		var n := _rng.randi_range(5, 8)
		for s in n:
			dir = dir.rotated(_rng.randf_range(-0.7, 0.7))
			dir.y = absf(dir.y) + 0.3
			p += dir.normalized() * r.size.y / n * 1.3
			pts.append(p)
		cracks.append(pts)


static func _out_back(k: float) -> float:
	var c1 := 1.9
	var c3 := c1 + 1.0
	var x := k - 1.0
	return 1.0 + c3 * x * x * x + c1 * x * x


## The report panel's entrance after a cinematic (or any end-of-wave panel): its ribbon stamps down with a gold flash.
static func entrance(overlay: Control, dark: bool) -> void:
	if overlay == null or Engine.has_meta("headless_test"):
		return
	var found := overlay.find_children("*", "PanelContainer", true, false)
	if found.is_empty():
		return
	var rb: Control = found[0]
	rb.modulate.a = 0.0
	(Engine.get_main_loop() as SceneTree).process_frame.connect(func():
		if not is_instance_valid(rb):
			return
		rb.pivot_offset = rb.size * 0.5
		rb.scale = Vector2(1.7, 1.7)
		var tw := rb.create_tween()
		tw.tween_interval(0.08)
		tw.tween_property(rb, "modulate", Color(1.9, 1.6, 1.1, 1.0) if not dark else Color(1.6, 0.8, 0.7, 1.0), 0.0)
		tw.parallel().tween_property(rb, "scale", Vector2.ONE, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tw.tween_callback(func(): Sound.sfx("stamp", -6.0))
		tw.tween_property(rb, "modulate", Color.WHITE, 0.35), CONNECT_ONE_SHOT)
