class_name QuickBattle
extends CanvasLayer
## The quick battle: the real fight without its 3D presentation, for fast playtests and bots.
##
## One switch, DeckField.quick, set by any of: `?quick` in the web URL, BOT_QUICK=1 in the environment (tests and bots),
## or the dev row in Settings ("Quick battles", from the next run). The planning screen, the shop, the boosters and the
## results flow are untouched; only the fight changes:
##   - every tick is the full battle's own: DeckField._battle_tick (the king's autopilot, BattleSim and its
##     physics, the battalions, the end of the wave) and the same opening move, unseen (DeckField._build_tour sets
##     its length, _intro_end the charge);
##   - nothing of the 3D world is updated or drawn: no unit models or animation, effects, blood, shots, weather, camera
##     beats, opening tour or cinematics, hit-stops or slow motion (they only ever paused the ticks, never changed them);
##   - each frame runs as many fixed ticks as fit in a time budget, so a wave resolves in seconds;
##   - the screen shows coloured dots from above, the battle clock and a "Skip to result" button.
## The king is always on autopilot here (there is no view to aim in). The same seed and plan give the same outcome as
## the full battle: tests/quick_battle.gd plays waves both ways and compares them.

const BUDGET_MS := 12        # a frame's ticks in the browser: leaves room for the 60 Hz frame
const BUDGET_HEADLESS := 40  # headless (bots): the frames cost nothing else
const SKIP_BUDGET_MS := 4000 # "Skip to result": run on to the end (capped per frame so the page stays alive)

const C_BG := Color(0.07, 0.08, 0.1)
const C_FIELD := Color(0.16, 0.2, 0.15)
const C_MINE := Color(0.35, 0.62, 1.0)
const C_FOE := Color(0.95, 0.3, 0.25)
const C_KING := Color(1.0, 0.84, 0.25)

var field: Node  # the DeckField
var skip := false
var ticks := 0
var wall_ms := 0.0
var foes0 := 1
var _was_auto := false
var _view: Control
var _info: Label
var _bar: ProgressBar
var _skip_btn: Button
var _frame := Rect2()  # the part of the field in view (sim px)


## Whether quick battles are switched on (?quick, BOT_QUICK=1 or the Settings row).
static func wanted() -> bool:
	var e := OS.get_environment("BOT_QUICK")
	if e != "" and e != "0":
		return true
	if OS.has_feature("web"):
		var q: Variant = JavaScriptBridge.eval("location.search", true)
		if q != null and RegEx.create_from_string("[?&]quick(=1|=true|&|$)").search(str(q)) != null:
			return true
	var g = (Engine.get_main_loop() as SceneTree).root.get_node_or_null("Game")
	return g != null and bool(g.p.get("settings", {}).get("quick_battle", false))


## The fight begins (DeckField.start_battle, once the lines are deployed and the opening move's length is set): put the
## 3D world to sleep and show the dots.
static func begin(f: Node) -> void:
	var q := QuickBattle.new()
	q.field = f
	q._was_auto = f.autopilot
	f.autopilot = true
	f.set_meta("quick_view", q)
	q._sleep_3d(true)
	if f.preview3d:
		f.preview3d.queue_free()
		f.preview3d = null
	f.hud.visible = false
	var c := 0
	for i in f.sim.n:
		if f.sim.team[i] == 1 and f.sim.alive[i] == 1:
			c += 1
	q.foes0 = maxi(1, c)
	f.add_child(q)


## The fight is over (DeckField._finish, before the results go out): wake the 3D world for planning again.
static func end(f: Node) -> void:
	var q: QuickBattle = f.get_meta("quick_view") if f.has_meta("quick_view") else null
	if q == null or not is_instance_valid(q):
		return
	f.remove_meta("quick_view")
	f.autopilot = q._was_auto
	q._sleep_3d(false)
	if OS.get_environment("BOT_QUICK_LOG") != "":
		printerr("    quick: %d ticks (%.1f s of battle) in %.2f s" % [q.ticks, float(f.t), q.wall_ms / 1000.0])
	q.queue_free()


## One frame of the fight (DeckField._process): the opening move, then the battle, tick after tick until the frame's
## budget is spent. Exactly the ticks the full battle runs, in the same order; only how many a frame differs.
static func frame(f: Node) -> void:
	var q: QuickBattle = f.get_meta("quick_view") if f.has_meta("quick_view") else null
	if q == null:
		return
	var step := 1.0 / DeckField.sim_hz
	var budget := SKIP_BUDGET_MS if q.skip else (BUDGET_HEADLESS if DisplayServer.get_name() == "headless" else BUDGET_MS)
	var t0 := Time.get_ticks_usec()
	while f.state == "intro" or f.state == "battle":
		if f.state == "intro":
			# the opening move (as DeckField._process_field plays it, without its camera)
			f.sim.save_prev()
			f.sim.step(step)
			f.sim.events.clear()
			f.intro_t -= step
			if f.intro_t <= 0.0:
				f._intro_end()
		else:
			f._battle_tick(step)
			f.hitstop = 0.0  # (presentation: the full battle only waits out a hit-stop or a slow motion)
			f.slowmo = 0.0
		q.ticks += 1
		if Time.get_ticks_usec() - t0 > budget * 1000:
			break
	q.wall_ms += (Time.get_ticks_usec() - t0) / 1000.0
	if Prof.on:
		Prof.acc["quick.ticks"] = int(Prof.acc.get("quick.ticks", 0)) + Time.get_ticks_usec() - t0
	if is_instance_valid(q) and q._view:
		q._update()


## A tick's events (DeckField._events in quick mode): only what the outcome reads; the effects, sounds and camera
## beats are the full battle's presentation.
static func events(f: Node) -> void:
	var S = f.sim
	if f.disp != null and f.state == "battle":
		f.disp.feed(S.events, S.t)
	for ev in S.events:
		match str(ev["k"]):
			"hit":
				# the clash (DeckField._clash): the first blow after the charge ends the rush
				if f._charge_watch and not ev.get("gen", false):
					f._charge_watch = false
					S.rush_t = minf(S.rush_t, 0.3)
			"kill":
				if f.first_kill_t < 0.0 and f.state == "battle":
					f.first_kill_t = f.t
	S.events.clear()


func _sleep_3d(on: bool) -> void:
	var F = field
	var mode := Node.PROCESS_MODE_DISABLED if on else Node.PROCESS_MODE_INHERIT
	for n in [F.world_vp, F.ground_vp, F.overlay, F.atmos]:
		if n != null and is_instance_valid(n):
			n.process_mode = mode
	F.world_layer.visible = not on
	F.overlay.visible = not on
	F.world_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED if on else SubViewport.UPDATE_ALWAYS
	F.ground_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED if on else SubViewport.UPDATE_ALWAYS
	if F.atmos != null and is_instance_valid(F.atmos) and "visible" in F.atmos:
		F.atmos.visible = not on
	if on and F.sim != null:
		F.sim.fx_sink = Callable()  # the 3D ability effects hear nothing (the sim is rebuilt for the next wave)


func _ready() -> void:
	layer = 20
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(root)
	_view = Control.new()
	_view.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_view.draw.connect(_draw_view)
	root.add_child(_view)
	var box := VBoxContainer.new()
	box.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	box.offset_left = 16
	box.offset_right = -16
	box.offset_top = 10
	box.add_theme_constant_override("separation", 6)
	root.add_child(box)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	box.add_child(row)
	_info = UIKit.label("", 16, UIKit.INK)
	_info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	row.add_child(_info)
	_skip_btn = UIKit.button("Skip to result", func(): skip = true; _skip_btn.disabled = true, 15, Vector2(150, 40))
	row.add_child(_skip_btn)
	_bar = ProgressBar.new()
	_bar.custom_minimum_size = Vector2(0, 10)
	_bar.show_percentage = false
	_bar.max_value = 1.0
	box.add_child(_bar)
	_update()


func _update() -> void:
	var F = field
	var S = F.sim
	var mine := 0
	var foes := 0
	for i in S.n:
		if S.alive[i] == 1:
			if S.team[i] == 0:
				mine += 1
			else:
				foes += 1
	var bt := float(F.t)
	var phase := "opening move" if F.state == "intro" else "battle"
	_info.text = "QUICK BATTLE  wave %d  |  %s %.1f s  (x%.0f)  |  yours %d, foes %d%s" % [int(F._stage()), phase,
		bt if F.state != "intro" else maxf(0.0, float(F.intro_t)), (ticks / DeckField.sim_hz) / maxf(0.001, wall_ms / 1000.0),
		maxi(0, mine - 1), foes, "  |  THE KING HAS FALLEN" if F.king_dead else ""]
	_bar.value = 1.0 - float(foes) / float(foes0)
	_view.queue_redraw()


## The field from above: a dot a soldier (yours blue, theirs red), the king a gold ring, a boss big.
func _draw_view() -> void:
	var F = field
	var S = F.sim
	var sz: Vector2 = _view.size
	_view.draw_rect(Rect2(Vector2.ZERO, sz), C_BG)
	var mp: Vector2 = F.map.size_px()
	# the view frames the living (eased), never wider than the whole field
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for i in S.n:
		if S.alive[i] == 1:
			lo = Vector2(minf(lo.x, S.pos[i].x), minf(lo.y, S.pos[i].y))
			hi = Vector2(maxf(hi.x, S.pos[i].x), maxf(hi.y, S.pos[i].y))
	var goal := Rect2(Vector2.ZERO, mp)
	if lo.x <= hi.x:
		goal = Rect2(lo, hi - lo).grow(60.0).intersection(Rect2(Vector2.ZERO, mp).grow(40.0))
	_frame = goal if _frame.size == Vector2.ZERO else Rect2(_frame.position.lerp(goal.position, 0.15), _frame.size.lerp(goal.size, 0.15))
	var area := _frame
	var top := 70.0
	var avail := Rect2(Vector2(12.0, top), sz - Vector2(24.0, top + 12.0))
	var k := minf(avail.size.x / maxf(1.0, area.size.x), avail.size.y / maxf(1.0, area.size.y))
	var off := avail.position + (avail.size - area.size * k) * 0.5 - area.position * k
	_view.draw_rect(Rect2(off, mp * k).intersection(avail), C_FIELD)
	var r := clampf(k * 3.0, 2.0, 6.0)
	for i in range(1, S.n):
		if S.alive[i] != 1:
			continue
		var p: Vector2 = off + S.pos[i] * k
		if S.team[i] == 0:
			_view.draw_rect(Rect2(p - Vector2(r, r) * 0.5, Vector2(r, r)), C_MINE)
		elif i == F.boss:
			_view.draw_circle(p, r * 3.0, C_FOE)
		else:
			_view.draw_rect(Rect2(p - Vector2(r, r) * 0.5, Vector2(r, r)), C_FOE)
	if F.bctl != null and not F.bctl.slice.is_empty():
		SliceHud.draw_on(_view, F.bctl, func(p: Vector2) -> Vector2: return off + p * k, k)  # [slice] the live bonds
	if S.n > 0 and S.alive[0] == 1:
		var kp: Vector2 = off + S.pos[0] * k
		_view.draw_circle(kp, r * 2.2, C_KING)
		_view.draw_arc(kp, r * 3.4, 0.0, TAU, 20, Color(C_KING, 0.6), 1.5)
