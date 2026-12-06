class_name EndWatch
extends CanvasLayer
## The end of a wave must always reach its report. main.gd's watchdog calls check() twice a second (real time). When the
## last foe has fallen (or the king) and the battle still hasn't finished 4 s later, or no report is up 6 s later (the
## round's end animation takes DeckScreen.END_ANIM_MS of that), it writes what holds it up in a small corner text (above
## everything) and to the console, then forces the way on: the battle finishes, the report is opened.
## (Its settings are instance variables: nothing here leans on a static initialiser having run.)

var battle_ms := 4000
var report_ms := 6000
const SHOW_MS := 180000

var reports := 0  # (tests: how many times it stepped in)
var last_text := ""
var real_d := 0.0  # the main loop's last frame in wall-clock seconds (main.gd)

var label: Label
var _end_ms := 0
var _stage := 0
var _hide_ms := 0
var _busy := false   # (a recovery step never runs inside another)
var _ff := -1        # the field's frames and the engine's at the last check: is the field still being run?
var _mf := -1
var _ff_d := -1
var _mf_d := -1


func _ready() -> void:
	layer = 128
	process_mode = Node.PROCESS_MODE_ALWAYS
	label = Label.new()
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.position = Vector2(6, 6)
	label.add_theme_font_size_override("font_size", 11)
	label.add_theme_color_override("font_color", Color(1, 1, 0.6))
	label.add_theme_color_override("font_outline_color", Color(0, 0, 0))
	label.add_theme_constant_override("outline_size", 4)
	label.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY
	label.visible = false
	add_child(label)


## Called by main.gd's watchdog (every 0.5 s of real time) with the DeckScreen and the main loop's last frame time.
func check(ds: DeckScreen, last_d: float, bad_d: int) -> void:
	if _busy:
		return
	var now := Time.get_ticks_msec()
	if label.visible and now > _hide_ms:
		label.visible = false
	elif label.visible:
		_trail()
	var f := ds.field
	if not is_instance_valid(f) or f.sim == null:
		_end_ms = 0
		return
	var mf := Engine.get_process_frames()
	_ff_d = f.frames_run - _ff if _ff >= 0 else -1
	_mf_d = mf - _mf if _mf >= 0 else -1
	_ff = f.frames_run
	_mf = mf
	var over := f.king_dead or f.sim.monsters_alive() == 0
	var ending := ds.overlay == null and ((f.state == "battle" and over) or f.state == "done")
	if not ending:
		_end_ms = 0
		_stage = 0
		return
	if _end_ms == 0:
		_end_ms = now
		return
	var el := now - _end_ms
	if f.state == "battle":
		if el > battle_ms and _stage < 1:
			_stage = 1
			_report(ds, "the battle never finished", last_d, bad_d)
			_busy = true
			_step("wake the field", func():
				f.paused = false
				f.process_mode = Node.PROCESS_MODE_INHERIT
				f.set_process(true))
			_step("finish the battle", func():
				f.hitstop = 0.0
				f.slowmo = 0.0
				f._finish())
			_busy = false
			_end_ms = now  # (the round's end gets its own time from here)
		return
	if el > report_ms and _stage < 2:
		_stage = 2
		_report(ds, "no report", last_d, bad_d)
		_busy = true
		_recover(ds)
		_busy = false
		_end_ms = now
	elif el > report_ms and _stage == 2:
		# a recovery that brought no report either: the report straight away, whatever is left of the end
		_stage = 3
		_report(ds, "still no report after the recovery", last_d, bad_d)
		_busy = true
		_recover(ds)
		_step("open the report", func():
			if ds.overlay == null:
				ds.ui.visible = true
				if ds.end_args.size() != 3:
					ds._on_battle_done(ds.field.last_out if not ds.field.last_out.is_empty() else ds.field.results())
				if ds.overlay == null and ds.end_args.size() == 3:
					ds._end_wave(ds.end_args[0], ds.end_args[1], ds.end_args[2]))
		_busy = false


## Below the report, kept current while it shows: the last crumbs (every step from the last kill to the report leaves
## one) and the page's last errors (web), so a screenshot says how far the end got and what broke it.
var _base := ""


func _trail() -> void:
	if _base == "":
		_base = label.text
	var s := PackedStringArray()
	s.append(_base)
	s.append("-- trail (now %d):" % Time.get_ticks_msec())
	for c in DeckField.crumbs:
		s.append("  " + str(c))
	if OS.has_feature("web"):
		var e = JavaScriptBridge.eval("(window.bpaErrs || []).filter(function(m){return /error|script|fail|invalid|null/i.test(m) && !/END WATCH|DeckField:/.test(m)}).join('\\n')", true)
		if e is String and e != "":
			s.append("-- errors:")
			s.append(e)
	label.text = "\n".join(s)


## One recovery step, said in the corner text and left as the page's crumb (a step that takes the game down is named on
## the next visit's loading screen).
func _step(what: String, fn: Callable) -> void:
	DeckField.crumb("end watch: " + what)
	label.text += "\n> " + what
	print("EndWatch: " + what)
	fn.call()
	DeckField.crumb("end watch: " + what + ": ok")
	label.text += " ok"


func _recover(ds: DeckScreen) -> void:
	if ds.overlay != null:
		return
	if ds.field.state == "done" and not is_same(ds.handled_out, ds.field.last_out):
		_step("handle the battle's end", func(): ds._on_battle_done(ds.field.last_out))
	if ds.overlay == null and ds.end_args.size() == 3:
		_step("open the report", func():
			ds.end_due_ms = 1
			ds.end_tick())
		_step("clear the round's end", func(): ds._clear_round_end())


func _report(ds: DeckScreen, why: String, last_d: float, bad_d: int) -> void:
	reports += 1
	var f := ds.field
	var s := PackedStringArray()
	s.append("END WATCH %s: %s" % [UIKit.version(), why])
	s.append("field %s end_t %s hitstop %s slowmo %s acc %s slow %s alive %d king_dead %s frames %d paused %s" % [
		f.state, _n(f.end_t), _n(f.hitstop), _n(f.slowmo), _n(f._acc), _n(f._last_slow), f.sim.monsters_alive(),
		str(f.king_dead), f.frames_run, str(f.paused)])
	s.append("clock %s t %s ticks_last %d" % [f.clock_diag(), _n(f.t), f._ticks_last])
	s.append("field runs %s (+%d frames to the engine's +%d) proc %s can %s tree %s pm %d / screen can %s pm %d / mark %s" % [
		str(_ff_d > 0), _ff_d, _mf_d, str(f.is_processing()), str(f.can_process()), str(f.is_inside_tree()), f.process_mode,
		str(ds.can_process()), ds.process_mode, f.mark])
	var re := ds.round_end if is_instance_valid(ds.round_end) else null
	s.append("done_n %d args %d report_done %s due in %s ms round_end %s" % [ds.battle_done_n, ds.end_args.size(),
		str(ds.report_done), str(ds.end_due_ms - Time.get_ticks_msec()) if ds.end_due_ms > 0 else "-",
		("%s %d ms" % [re.kind, Time.get_ticks_msec() - re.ms0]) if re else "-"])
	if f.cam:
		var cam3: Camera3D = f.world_vp.get_camera_3d() if f.world_vp else null
		var kp := BattleCamera.to3d(f.king_pos())
		s.append("cam %s dist %s arm %s zoom %s shake %s to_king %s" % [f.cam_state, _n(f.cam.dist), _n(f.cam.arm),
			_n(DeckField.zoom_goal), _n(f.cam.shake), _n(cam3.global_position.distance_to(kp)) if cam3 else "-"])
	s.append("time_scale %s tree_paused %s last_delta %s real_delta %s bad_deltas %d fps %d frames %d overlay %s report_ui %s" % [
		_n(Engine.time_scale), str(get_tree().paused), _n(last_d), _n(real_d), bad_d, Engine.get_frames_per_second(),
		Engine.get_process_frames(),
		str(ds.overlay != null), str(ds.ui.visible)])
	var vr := get_viewport().get_visible_rect()
	var n := 0
	for it in _covers(get_tree().root, vr):
		s.append(it)
		n += 1
		if n >= 10:
			break
	last_text = "\n".join(s)
	print(last_text)
	push_warning(last_text)
	label.text = last_text
	_base = ""
	DeckField.crumb("end watch: " + why)
	label.size = Vector2(minf(vr.size.x * 0.6, 760.0), 0)
	label.visible = true
	_hide_ms = Time.get_ticks_msec() + SHOW_MS


## Every visible full-screen CanvasItem that tints the screen (its alpha and layer).
func _covers(n: Node, vr: Rect2) -> Array:
	var out: Array = []
	if n == self:
		return out
	if n is CanvasLayer and not n.visible:
		return out
	if n is CanvasItem and not n.visible:
		return out
	if n is ColorRect or n is TextureRect or n is Panel or n is CanvasModulate:
		var ci := n as CanvasItem
		var big := true
		var a := ci.modulate.a * ci.self_modulate.a
		if n is Control:
			var r: Rect2 = (n as Control).get_global_rect()
			big = r.size.x >= vr.size.x * 0.9 and r.size.y >= vr.size.y * 0.9
		if n is ColorRect:
			a *= (n as ColorRect).color.a
		if n is CanvasModulate:
			a = 1.0
		if big and a > 0.01:
			var lay := ci.get_canvas_layer_node()
			out.append("  %s %s a %.2f layer %d %s" % [n.get_class(), n.name, a, lay.layer if lay else 0,
				(n as ColorRect).color.to_html() if n is ColorRect else ((n as CanvasModulate).color.to_html() if n is CanvasModulate else "")])
	for c in n.get_children():
		out.append_array(_covers(c, vr))
	return out


static func _n(v: float) -> String:
	return "%.3f" % v if is_finite(v) else str(v)
