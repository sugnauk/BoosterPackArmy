class_name DeckScreen
extends Node2D
## The deckbuilder run: plan your formation on the board, open boosters (keep two), then watch the wave fight it out.
## Selecting a stack highlights every tile and ally it affects, and previews that live as you move it.

signal ended

const T := 56.0
const FIELD_ROWS := 5.0
var PANEL_W := 290.0
var BENCH_H := 104.0
## Short screens (phones): narrower panel, the bench lives in the panel, and the camera shows only the near field.
var compact := false
var field_view := FIELD_ROWS
var top_h := 46.0
const SPEEDS := [1.0, 2.0, 4.0]
var db: DataDB
var run: DeckRun
var sim: DeckSim
var speed_i := 0
var acc := 0.0
var world: Node2D
var draw_layer: Node2D
var render: DeckRender
var cam: Camera2D
var ui: CanvasLayer
var top_lbl: Label
var preview_lbl: Label
var info_lbl: Label
var bench_box: HBoxContainer
var side: VBoxContainer
var btn_pack: Button
var btn_start: Button
var exp_btns := {}
var speed_btn: Button
var overlay: Control
var selected := -1        # stack id
var hover := Vector2i(-99, -99)
var exp_preview := ""
var fx_rings: Array = []  # {x, y, r, t, col}
var fx_lines: Array = []  # {a, b, t, team}
var fx_text: Array = []   # {x, y, text, t, col}
var atk_t := {}           # squad id -> anim time
var flash_t := {}
var barrage_t := 0.0
var report_rows: Array = []
var seed_ := 1


func _init(seed_value: int = -1) -> void:
	seed_ = seed_value if seed_value >= 0 else randi() % 1000000


func _ready() -> void:
	db = Data
	run = DeckRun.new(db, seed_)
	var vs0 := get_viewport_rect().size
	compact = vs0.y < 560.0
	if compact:
		PANEL_W = 280.0
		BENCH_H = 0.0
		field_view = 2.2
		top_h = 44.0
	var bg := ColorRect.new()
	bg.color = Color(0.09, 0.1, 0.09)
	bg.size = Vector2(6000, 6000)
	bg.position = Vector2(-3000, -3000)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	world = Node2D.new()
	add_child(world)
	draw_layer = Node2D.new()
	draw_layer.draw.connect(_draw_world)
	world.add_child(draw_layer)
	render = DeckRender.new()
	render.T = T
	world.add_child(render)
	var top := Node2D.new()
	top.z_index = 5
	top.draw.connect(_draw_overlay_world)
	world.add_child(top)
	top.set_meta("is_top", true)
	cam = Camera2D.new()
	world.add_child(cam)
	_build_ui()
	_fit_camera()
	_refresh()
	Sound.music("music_battle")
	if not run.pending.is_empty():
		_open_pack_flow()


# ------------------------------------------------------------------ geometry
func tile_center(x: float, y: float) -> Vector2:
	return Vector2(x * T + T * 0.5, y * T + T * 0.5)


func mouse_tile() -> Vector2i:
	var m := world.get_local_mouse_position()
	return Vector2i(int(floor(m.x / T)), int(floor(m.y / T)))


func _fit_camera() -> void:
	var vs := get_viewport_rect().size
	var lanes := run.lanes_for(run.wave)
	var x0 := mini(0, int(floor((run.board.cols - lanes) / 2.0)))
	var x1 := maxi(run.board.cols, x0 + lanes)
	var top := -field_view * T
	var bottom := (run.board.rows + 0.4) * T
	var w := (x1 - x0 + 0.6) * T
	var h := bottom - top
	# the free area: below the top bar, left of the side panel, above the bench
	var area := Rect2(Vector2(0, top_h), Vector2(vs.x - PANEL_W, vs.y - top_h - BENCH_H))
	var z := clampf(minf(area.size.x / w, area.size.y / h), 0.3, 2.4)
	cam.zoom = Vector2(z, z)
	var world_c := Vector2((x0 + x1) * 0.5 * T, (top + bottom) * 0.5)
	var off := area.get_center() - vs / 2.0
	cam.position = world_c - off / z


# ------------------------------------------------------------------ UI
func _build_ui() -> void:
	ui = CanvasLayer.new()
	ui.layer = 10
	add_child(ui)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(root)
	var topbar := HBoxContainer.new()
	topbar.position = Vector2(12, 6)
	topbar.add_theme_constant_override("separation", 8 if compact else 12)
	root.add_child(topbar)
	top_lbl = UIKit.label("", 20 if compact else 22, UIKit.GOLD)
	topbar.add_child(top_lbl)
	var bh := 36.0 if compact else 40.0
	speed_btn = UIKit.button("1x", _cycle_speed, 14 if compact else 16, Vector2(44 if compact else 60, bh))
	topbar.add_child(speed_btn)
	topbar.add_child(UIKit.button("Menu", _menu, 14 if compact else 16, Vector2(60 if compact else 80, bh)))
	var panel := PanelContainer.new()
	panel.set_anchors_and_offsets_preset(Control.PRESET_RIGHT_WIDE)
	panel.offset_left = -PANEL_W
	panel.offset_bottom = -BENCH_H
	root.add_child(panel)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	panel.add_child(scroll)
	side = VBoxContainer.new()
	side.custom_minimum_size = Vector2(PANEL_W - 24, 0)
	side.add_theme_constant_override("separation", 6)
	scroll.add_child(side)
	var fs := 14 if compact else 15
	preview_lbl = UIKit.label("", fs, UIKit.INK)
	preview_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	preview_lbl.custom_minimum_size = Vector2(PANEL_W - 30, 0)
	side.add_child(preview_lbl)
	var bench_scroll := ScrollContainer.new()
	bench_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	bench_box = HBoxContainer.new()
	bench_box.add_theme_constant_override("separation", 6)
	bench_scroll.add_child(bench_box)
	if compact:
		bench_scroll.custom_minimum_size = Vector2(PANEL_W - 30, 84 * 0.8 + 8)
		side.add_child(bench_scroll)
	btn_pack = UIKit.button("Open booster", _open_pack_flow, 14 if compact else 17, Vector2(PANEL_W - 30, 36 if compact else 46))
	side.add_child(btn_pack)
	btn_start = UIKit.button("START WAVE", _start_wave, 18 if compact else 22, Vector2(PANEL_W - 30, 42 if compact else 56))
	side.add_child(btn_start)
	side.add_child(UIKit.label("Grow the board", 16, UIKit.GOLD))
	var grid := GridContainer.new()
	grid.columns = 2
	side.add_child(grid)
	for sd in ["left", "right", "front", "back"]:
		var b := UIKit.button("", func(): _expand(sd), 13, Vector2((PANEL_W - 36) / 2.0, 34 if compact else 40))
		b.mouse_entered.connect(func(): exp_preview = sd)
		b.mouse_exited.connect(func(): exp_preview = "")
		grid.add_child(b)
		exp_btns[sd] = b
	info_lbl = UIKit.label("", fs - 1, UIKit.INK)
	info_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info_lbl.custom_minimum_size = Vector2(PANEL_W - 30, 0)
	side.add_child(info_lbl)
	var sel_row := HBoxContainer.new()
	side.add_child(sel_row)
	var sw := (PANEL_W - 40) / 3.0
	sel_row.add_child(UIKit.button("Bench", _bench_selected, 13, Vector2(sw, 34)))
	sel_row.add_child(UIKit.button("Split", _split_selected, 13, Vector2(sw, 34)))
	sel_row.add_child(UIKit.button("Deselect", func(): selected = -1; _refresh(), 13, Vector2(sw, 34)))
	if compact:
		return
	# bench along the bottom
	var bpanel := PanelContainer.new()
	bpanel.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	bpanel.offset_top = -BENCH_H
	bpanel.offset_right = -PANEL_W
	root.add_child(bpanel)
	var bv := VBoxContainer.new()
	bpanel.add_child(bv)
	bench_scroll.custom_minimum_size = Vector2(0, BENCH_H - 14)
	bv.add_child(bench_scroll)


func _refresh() -> void:
	var W := run.next_wave()
	var F: Dictionary = db.deck_f[W["army"]]
	var ri := DeckCards.rar_i(W["rarity"])
	top_lbl.text = "Wave %d/%d   Gold %d   Camp %d/%d   Troops %d" % [run.wave, int(db.deck_run["waves"]), run.gold, run.camp, int(db.deck_run["camp_hp"]), run.troops_total()]
	var t := "NEXT: %s (%s, %s)\n%s. %s: %s\nAbout %d troops in %d lanes." % [F["variants"][ri], F["name"], W["rarity"], F["commander"] if W["boss"] != "" else F["era"].capitalize(),
		F["mech_name"], F["mech_desc"], int(W["troops"]), W["lanes"].size()]
	if W["boss"] == "lane":
		t += "\nBOSS: %s charges down the red lane. Wall it off." % F["commander"]
	elif W["boss"] == "area":
		t += "\nBOSS: %s's barrage pounds the red tiles. Spread out, but keep your auras overlapping." % F["commander"]
	if str(F.get("story", "")) != "":
		t += "\n" + str(F["story"])
	preview_lbl.text = t
	var cost := run.expand_cost()
	for sd in exp_btns:
		exp_btns[sd].text = "%s (%d)" % [{"left": "Column left", "right": "Column right", "front": "Row front", "back": "Row back"}[sd], cost]
		exp_btns[sd].disabled = run.gold < cost or run.state != "plan"
	btn_pack.text = "Open booster (%d waiting)" % run.pending.size() if not run.pending.is_empty() else "No boosters waiting"
	btn_pack.disabled = run.pending.is_empty() or run.state != "plan"
	btn_start.disabled = run.state != "plan" or not run.pack.is_empty()
	# selection info
	var s := run.stack(selected)
	if s.is_empty():
		info_lbl.text = "Select a stack to see its stats, and the tiles and allies it affects."
	else:
		var st := DeckCards.stats(db, s["card"])
		var desc: String = st["desc"] if s["card"]["src"] != "monster" else db.deck_m[s["card"]["id"]]["desc"]
		info_lbl.text = "%s (%s)\n%d troops. Each: HP %d, DMG %d every %.2fs, range %d.\n%s" % [DeckCards.title(db, s["card"]), s["card"]["r"], int(s["troops"]),
			int(st["hp"]), int(st["dmg"]), float(st["iv"]), int(st["rng"]), desc]
	# bench cards
	UIKit.clear(bench_box)
	for st2 in run.stacks:
		if run.board.tile_of(int(st2["sid"])) != Vector2i(-1, -1):
			continue
		var cv := DeckCardView.new().setup(st2["card"], 0.8 if compact else 0.92)
		cv.set_picked(int(st2["sid"]) == selected)
		var sid := int(st2["sid"])
		cv.clicked.connect(func(): selected = sid; _refresh())
		var holder := VBoxContainer.new()
		holder.add_child(cv)
		var badge := UIKit.label("x%d" % int(st2["troops"]), 14, UIKit.GOLD)
		badge.position = Vector2(4, 2)
		cv.add_child(badge)
		bench_box.add_child(holder)
	if bench_box.get_child_count() == 0:
		var hint := UIKit.label("Bench empty: everyone is deployed." if compact else "Roster: everyone is deployed. Tap a stack on the board to select it, then tap a tile to move it.", 12 if compact else 14, UIKit.DIM)
		bench_box.add_child(hint)
	speed_btn.text = "%dx" % int(SPEEDS[speed_i])


# ------------------------------------------------------------------ highlights
## What a stack affects if it stood on `at`: support tiles, the allies it buffs, and its attack reach.
func affect(card: Dictionary, at: Vector2i, sid: int) -> Dictionary:
	var st := DeckCards.stats(db, card)
	var fx := {}
	for e in st["fx"]:
		fx[e["k"]] = e
	var tiles: Array = []
	var allies: Array = []
	var r := 0
	var same_row := false
	var behind := false
	if fx.has("horn"):
		r = int(fx["horn"]["r"])
	elif fx.has("last_stand"):
		r = int(fx["last_stand"]["r"])
	elif fx.has("command"):
		r = int(fx["command"]["r"])
	elif fx.has("heal_adjacent") or fx.has("formation") or fx.has("combined"):
		r = 1
	elif fx.has("banner"):
		r = 1
		same_row = true
	elif fx.has("row_shield"):
		r = 99
		same_row = true
	elif fx.has("cover"):
		behind = true
	if r > 0 or behind:
		for t in run.board.tiles():
			var d := DeckBoard.dist(t, at)
			var ok: bool = (d <= r and d > 0) if not behind else (t == at + Vector2i(0, 1))
			if same_row and t.y != at.y:
				ok = false
			if ok:
				tiles.append(t)
				var o := run.board.at(t)
				if o >= 0 and o != sid:
					allies.append(o)
	var reach: Array = []
	var rng := int(st["rng"])
	if rng > 0 and float(st["dmg"]) > 0.0:
		var mob := fx.has("mobility")
		for x in range(at.x - rng, at.x + rng + 1):
			for y in range(-rng, 0):
				var d2 := (0 if mob else absi(x - at.x)) + (at.y - y)
				if d2 <= rng:
					reach.append(Vector2i(x, y))
	return {"tiles": tiles, "allies": allies, "reach": reach}


# ------------------------------------------------------------------ drawing
func _draw_world() -> void:
	var W := run.next_wave() if run.state != "over" else {}
	var lanes: Array = W.get("lanes", []) if sim == null else []
	if sim != null:
		lanes = run.next_wave()["lanes"]
	# the field ahead: lanes the enemy will use
	for x in lanes:
		draw_layer.draw_rect(Rect2(x * T, -FIELD_ROWS * T, T, FIELD_ROWS * T), Color(0.16, 0.15, 0.13))
		draw_layer.draw_rect(Rect2(x * T, -FIELD_ROWS * T, T, FIELD_ROWS * T), Color(0.25, 0.22, 0.18), false, 1.0)
		if x < 0 or x >= run.board.cols:
			draw_layer.draw_rect(Rect2(x * T, 0, T, run.board.rows * T), Color(0.4, 0.15, 0.12, 0.35))  # an open lane: leaks to camp
	if W.get("boss", "") == "lane" and W.has("boss_lane"):
		var bx: int = W["boss_lane"]
		draw_layer.draw_rect(Rect2(bx * T, -FIELD_ROWS * T, T, (FIELD_ROWS + run.board.rows) * T), Color(1, 0.15, 0.1, 0.18))
	# camp line
	draw_layer.draw_rect(Rect2(-20 * T, run.board.rows * T + 4, 60 * T, 6), Color(0.8, 0.6, 0.3, 0.7))
	# board tiles
	for t in run.board.tiles():
		var r := Rect2(t.x * T + 2, t.y * T + 2, T - 4, T - 4)
		draw_layer.draw_rect(r, Color(0.22, 0.3, 0.2) if (t.x + t.y) % 2 == 0 else Color(0.2, 0.27, 0.18))
		draw_layer.draw_rect(r, Color(0.4, 0.5, 0.35), false, 1.0)
	if W.get("boss", "") == "area":
		for a in W.get("area", []):
			draw_layer.draw_rect(Rect2(int(a[0]) * T + 2, int(a[1]) * T + 2, T - 4, T - 4), Color(1, 0.2, 0.15, 0.35 + 0.3 * (1.0 if barrage_t > 0.0 else 0.0)))
	# expansion preview
	if exp_preview != "" and run.state == "plan":
		for t in run.board.preview(exp_preview):
			draw_layer.draw_rect(Rect2(t.x * T + 4, t.y * T + 4, T - 8, T - 8), Color(0.5, 1, 0.6, 0.35))
	# selection and highlights (live preview at the hovered tile)
	if selected >= 0 and run.state == "plan":
		var s := run.stack(selected)
		if not s.is_empty():
			var at := run.board.tile_of(selected)
			if run.board.inside(hover):
				at = hover
			if run.board.inside(at):
				var A := affect(s["card"], at, selected)
				for t in A["reach"]:
					draw_layer.draw_rect(Rect2(t.x * T + 6, t.y * T + 6, T - 12, T - 12), Color(1, 0.6, 0.3, 0.18))
				for t in A["tiles"]:
					draw_layer.draw_rect(Rect2(t.x * T + 3, t.y * T + 3, T - 6, T - 6), Color(0.5, 0.8, 1.0, 0.28))
				for o in A["allies"]:
					var ot := run.board.tile_of(int(o))
					draw_layer.draw_rect(Rect2(ot.x * T + 1, ot.y * T + 1, T - 2, T - 2), Color(0.6, 1.0, 1.0), false, 3.0)
				draw_layer.draw_rect(Rect2(at.x * T, at.y * T, T, T), UIKit.GOLD, false, 3.0)


func _squad_list() -> Array:
	var out: Array = []
	if sim != null:
		for s in sim.squads:
			if int(s["troops"]) > 0 and not s.get("gone", false):
				out.append({"sprite": s["sprite"], "tint": s["tint"], "x": s["x"], "y": s["y"], "troops": s["troops"], "team": s["team"],
					"atk": float(atk_t.get(s["id"], 0.0)), "moving": s["team"] == 1 and float(s["speed"]) > 0.0 and atk_t.get(s["id"], 0.0) <= 0.0,
					"flash": 0.6 if float(flash_t.get(s["id"], 0.0)) > 0.0 else 0.0, "id": s["id"]})
	else:
		for d in run.deployed():
			var st := DeckCards.stats(db, d["card"])
			out.append({"sprite": st["sprite"], "tint": st["tint"], "x": d["tile"].x, "y": d["tile"].y, "troops": d["troops"], "team": 0})
	return out


func _draw_overlay_world() -> void:
	var canvas: CanvasItem = null
	for c in world.get_children():
		if c.has_meta("is_top"):
			canvas = c
	if canvas == null:
		return
	var f := ThemeDB.fallback_font
	# count badges, health bars, buffs and marks
	for q in _squad_list():
		var c := tile_center(float(q["x"]), float(q["y"]))
		var badge := "x%d" % int(q["troops"])
		canvas.draw_string(f, c + Vector2(-T * 0.45, -T * 0.32), badge, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(1, 1, 1) if int(q["team"]) == 0 else Color(1, 0.6, 0.55))
		if sim != null:
			for s in sim.squads:
				if s["id"] == q.get("id", -1):
					var hpfrac := float(s["troops"]) / maxf(1.0, float(s["start"]))
					canvas.draw_rect(Rect2(c.x - T * 0.4, c.y + T * 0.38, T * 0.8, 4), Color(0.2, 0.05, 0.05))
					canvas.draw_rect(Rect2(c.x - T * 0.4, c.y + T * 0.38, T * 0.8 * clampf(hpfrac, 0, 1), 4), Color(0.3, 0.9, 0.35) if int(s["team"]) == 0 else Color(0.95, 0.4, 0.3))
					if float(s["shield"]) > 0.0:
						canvas.draw_rect(Rect2(c.x - T * 0.4, c.y + T * 0.38 - 4, T * 0.8 * clampf(float(s["shield"]) / maxf(1.0, float(s["mhp"]) * int(s["troops"])), 0, 1), 3), Color(0.6, 0.8, 1.0))
					if float(s["haste"]) > 0.0:
						canvas.draw_string(f, c + Vector2(T * 0.22, -T * 0.32), ">>", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(1, 0.85, 0.3))
					if float(s["marked"]) > 0.0:
						canvas.draw_circle(c + Vector2(T * 0.32, -T * 0.08), 6, Color(1, 0.2, 0.25))
						canvas.draw_circle(c + Vector2(T * 0.32, -T * 0.08), 2.5, Color(1, 1, 1))
	for r in fx_rings:
		var k := 1.0 - float(r["t"]) / 0.9
		canvas.draw_arc(tile_center(float(r["x"]), float(r["y"])), float(r["r"]) * T * (0.4 + 0.6 * k), 0, TAU, 48, Color(r["col"], 1.0 - k), 3.0)
	for l in fx_lines:
		var a: Vector2 = l["a"]
		var b: Vector2 = l["b"]
		canvas.draw_line(a, b, Color(1, 0.95, 0.7, float(l["t"]) * 3.0) if int(l["team"]) == 0 else Color(1, 0.5, 0.4, float(l["t"]) * 3.0), 1.5)
	for tx in fx_text:
		canvas.draw_string(f, tile_center(float(tx["x"]), float(tx["y"])) + Vector2(-20, -T * 0.5 - (1.0 - float(tx["t"])) * 16.0), tx["text"], HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(tx["col"], float(tx["t"])))


# ------------------------------------------------------------------ input
func _unhandled_input(e: InputEvent) -> void:
	if overlay != null or run.state != "plan":
		return
	if e is InputEventMouseMotion:
		hover = mouse_tile()
	elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		var t := mouse_tile()
		if not run.board.inside(t):
			return
		if selected >= 0 and run.stack(selected).size() > 0 and run.board.at(t) != selected:
			if run.place(selected, t):
				Sound.sfx("stamp", -8.0)
			_refresh()
		elif run.board.at(t) >= 0:
			selected = run.board.at(t)
			_refresh()
	elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_RIGHT:
		_bench_selected()


func _bench_selected() -> void:
	if selected >= 0:
		run.bench(selected)
		_refresh()


func _split_selected() -> void:
	if selected >= 0:
		var n := run.split(selected)
		if n > 0:
			selected = n
		_refresh()


func _expand(sd: String) -> void:
	if run.expand(sd):
		Sound.sfx("stamp")
		_fit_camera()
	_refresh()


func _cycle_speed() -> void:
	speed_i = (speed_i + 1) % SPEEDS.size()
	_refresh()


# ------------------------------------------------------------------ the frame
func _process(delta: float) -> void:
	for arr in [fx_rings, fx_lines, fx_text]:
		for x in arr:
			x["t"] = float(x["t"]) - delta
	fx_rings = fx_rings.filter(func(x): return float(x["t"]) > 0.0)
	fx_lines = fx_lines.filter(func(x): return float(x["t"]) > 0.0)
	fx_text = fx_text.filter(func(x): return float(x["t"]) > 0.0)
	barrage_t = maxf(0.0, barrage_t - delta)
	for k in atk_t.keys():
		atk_t[k] = float(atk_t[k]) - delta
	for k in flash_t.keys():
		flash_t[k] = float(flash_t[k]) - delta
	if sim != null and run.state == "combat":
		acc += delta * float(SPEEDS[speed_i])
		var steps := 0
		while acc >= DeckSim.DT and steps < 40 and not sim.done:
			acc -= DeckSim.DT
			sim.step()
			steps += 1
		_sim_events()
		if sim.done:
			_end_wave()
	render.draw_squads(_squad_list(), delta)
	draw_layer.queue_redraw()
	for c in world.get_children():
		if c.has_meta("is_top"):
			(c as Node2D).queue_redraw()


func _squad_pos(id: int) -> Vector2:
	for s in sim.squads:
		if int(s["id"]) == id:
			return tile_center(float(s["x"]), float(s["y"]))
	return Vector2.ZERO


func _sim_events() -> void:
	var sounds := 0
	for ev in sim.events:
		match str(ev["k"]):
			"attack":
				atk_t[ev["from"]] = 0.25
				flash_t[ev["to"]] = 0.08
				if fx_lines.size() < 60:
					fx_lines.append({"a": _squad_pos(int(ev["from"])), "b": _squad_pos(int(ev["to"])), "t": 0.18, "team": ev["team"]})
				if sounds < 2 and randf() < 0.2:
					Sound.sfx("hit", -14.0)
					sounds += 1
			"horn":
				fx_rings.append({"x": ev["x"], "y": ev["y"], "r": ev["r"], "t": 0.9, "col": Color(1, 0.85, 0.35)})
				fx_text.append({"x": ev["x"], "y": ev["y"], "text": "HORN +%d" % int(ev["n"]), "t": 1.0, "col": Color(1, 0.85, 0.35)})
				Sound.sfx("horn", -10.0)
			"chain":
				fx_rings.append({"x": ev["x"], "y": ev["y"], "r": 1.0, "t": 0.5, "col": Color(0.6, 0.8, 1.0)})
			"heal":
				fx_text.append({"x": ev["x"], "y": ev["y"], "text": "+heal", "t": 0.8, "col": UIKit.GREEN})
			"last_stand", "hold":
				fx_text.append({"x": ev["x"], "y": ev["y"], "text": "HOLDS!", "t": 1.2, "col": Color(0.7, 0.9, 1.0)})
				Sound.sfx("chime", -6.0)
			"reassemble":
				fx_text.append({"x": ev["x"], "y": ev["y"], "text": "+%d back" % int(ev["n"]), "t": 1.0, "col": Color(0.6, 1, 0.8)})
			"charge":
				fx_rings.append({"x": ev["x"], "y": ev["y"], "r": 0.8, "t": 0.5, "col": Color(1, 0.6, 0.2)})
			"barrage":
				barrage_t = 0.5
				Sound.sfx("hit", -2.0)
			"leak":
				fx_text.append({"x": ev["x"], "y": float(run.board.rows), "text": "-%d camp" % int(ev["n"]), "t": 1.4, "col": UIKit.RED})
				Sound.sfx("death", -6.0)
			"wiped":
				if int(ev["team"]) == 0:
					Sound.sfx("death", -4.0)
	sim.events.clear()


# ------------------------------------------------------------------ waves
func _start_wave() -> void:
	if run.state != "plan" or run.deployed().is_empty():
		if run.deployed().is_empty():
			_toast("Deploy at least one stack first.")
		return
	sim = run.start_wave()
	if sim == null:
		return
	selected = -1
	Sound.sfx("horn", -2.0)
	_refresh()


func _end_wave() -> void:
	var before := {}
	for s in sim.squads:
		if s["team"] == 0:
			before[int(s["sid"])] = int(s["start"])
	var rep := run.finish_wave(sim)
	var lines: Array = []
	var res: Dictionary = rep.get("stacks", {})
	var sids: Array = res.keys()
	sids.sort_custom(func(a, b): return float(res[a]["stat"]["dmg"]) > float(res[b]["stat"]["dmg"]))
	for sid in sids:
		var R: Dictionary = res[sid]
		var horn: int = (R["stat"]["horn"] as Dictionary).size()
		lines.append("%s: %d > %d troops. Damage %d, healed %d, shield absorbed %d%s" % [R["name"], int(before.get(sid, 0)), int(R["troops"]),
			int(R["stat"]["dmg"]), int(R["stat"]["heal"]), int(R["stat"]["absorbed"]), (", horn reached %d allies" % horn) if horn > 0 else ""])
	sim = null
	var v := _overlay_panel()
	var title := "Wave %d cleared" % int(rep.get("wave", run.wave)) if run.state != "over" or run.won_run else "The camp has fallen"
	v.add_child(UIKit.label(title, 28, UIKit.GOLD if run.camp > 0 else UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER))
	var head := "Camp took %d damage (%d HP left).  Gold +%d.  Troops lost for good: %d." % [int(rep.get("camp_dmg", 0)), run.camp, int(rep.get("gold", 0)), int(rep.get("lost", 0))]
	if rep.has("premium"):
		head += "\nThe boss dropped a %s premium booster: a Rare or better is guaranteed." % db.deck_f[rep["premium"]]["name"]
	var hl := UIKit.label(head, 16, UIKit.INK)
	hl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(hl)
	var tl := UIKit.label("\n".join(lines.slice(0, 12)), 13, UIKit.DIM)
	tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(tl)
	if run.state == "over":
		v.add_child(UIKit.button("See the result", _end_run, 22))
	else:
		v.add_child(UIKit.button("Continue", _after_report, 22))
	Sound.sfx("victory" if run.camp > 0 else "defeat")


func _after_report() -> void:
	_close_overlay()
	_fit_camera()
	_refresh()
	if not run.pending.is_empty():
		_open_pack_flow()


# ------------------------------------------------------------------ boosters
func _open_pack_flow() -> void:
	if run.pending.is_empty() or run.state != "plan" or overlay != null:
		return
	var p: Dictionary = run.pending[0]
	if p["kind"] == "premium":
		_reveal(run.open_pack())
		return
	var v := _overlay_panel()
	v.add_child(UIKit.label("Choose a booster (%s tier)" % db.act["pack_tiers"][p["tier"]]["name"], 26, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Open 4 cards, keep up to 2. The rest are discarded.", 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	for ch in run.pack_choices():
		var c: Dictionary = ch
		var b := UIKit.button("%s: %s" % [ch["name"], ch["desc"]], func(): _close_overlay(); _reveal(run.open_pack(c)), 16, Vector2(560, 52))
		v.add_child(b)


func _reveal(pk: Dictionary) -> void:
	if pk.is_empty():
		return
	Sound.sfx("tear")
	var v := _overlay_panel()
	v.add_child(UIKit.label(pk.get("name", "Booster"), 26, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	var hint := UIKit.label("Tap each card to flip it, then pick up to 2 to keep.", 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	v.add_child(hint)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 10)
	v.add_child(row)
	var vs := get_viewport_rect().size
	var scale := clampf((vs.x - 120.0) / 4.0 / 64.0, 1.2, 3.0)
	var views: Array = []
	for i in pk["offers"].size():
		var cv := DeckCardView.new().setup(pk["offers"][i], scale, false)
		row.add_child(cv)
		views.append(cv)
		var idx: int = i
		cv.clicked.connect(func(): _card_tap(views, idx))
	var done := UIKit.button("Keep the selected (0/2)", func(): _finish_pack(views), 20, Vector2(320, 54))
	done.name = "Done"
	v.add_child(done)
	v.set_meta("done", done)
	v.set_meta("picks", [])


func _card_tap(views: Array, i: int) -> void:
	var cv: DeckCardView = views[i]
	var v: VBoxContainer = overlay.get_meta("v")
	var picks: Array = v.get_meta("picks")
	if not cv.face_up:
		cv.set_face(true)
		var ri := DeckCards.rar_i(cv.card["r"])
		Sound.sfx("flip", -4.0, 0.0, 1.0 + ri * 0.09)
		if ri >= 3:
			Sound.sfx("holo" if ri >= 5 else "chime", -2.0)
		return
	if picks.has(i):
		picks.erase(i)
		cv.set_picked(false)
	elif picks.size() < int(db.deck_run["pack"]["keep"]):
		picks.append(i)
		cv.set_picked(true)
	(v.get_meta("done") as Button).text = "Keep the selected (%d/%d)" % [picks.size(), int(db.deck_run["pack"]["keep"])]


func _finish_pack(views: Array) -> void:
	var v: VBoxContainer = overlay.get_meta("v")
	for i in v.get_meta("picks"):
		run.keep(int(i))
	run.close_pack()
	Sound.sfx("stamp")
	_close_overlay()
	_refresh()
	if not run.pending.is_empty():
		_open_pack_flow()


# ------------------------------------------------------------------ overlays, menu, the end
func _overlay_panel() -> VBoxContainer:
	_close_overlay()
	overlay = Control.new()
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.add_child(overlay)
	overlay.add_child(UIKit.dimmer(0.7))
	var cc := CenterContainer.new()
	cc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	overlay.add_child(cc)
	var p := PanelContainer.new()
	cc.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	v.custom_minimum_size = Vector2(minf(1100.0, get_viewport_rect().size.x - 60.0), 0)
	p.add_child(v)
	overlay.set_meta("v", v)
	return v


func _close_overlay() -> void:
	if overlay:
		overlay.queue_free()
		overlay = null


func _toast(t: String) -> void:
	info_lbl.text = t


func _menu() -> void:
	var v := _overlay_panel()
	v.add_child(UIKit.label("Run seed %d" % run.seed, 22, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.button("Resume", _close_overlay, 20))
	v.add_child(UIKit.button("Fullscreen", func(): UIKit.toggle_fullscreen(), 18))
	v.add_child(UIKit.button("Abandon the run (you keep what the village earned so far)", func(): run.state = "over"; run.won_run = false; _end_run(), 16))


func _end_run() -> void:
	var out := Progress.finish_deck_run(db, Game.p["bpa"], run)
	Game.save()
	var v := _overlay_panel()
	v.add_child(UIKit.label("VICTORY" if run.won_run else "THE RUN IS OVER", 34, UIKit.GREEN if run.won_run else UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER))
	var lines := ["Waves cleared: %d of %d" % [run.claimed.size(), int(db.deck_run["waves"])],
		"Troops lost along the way: %d. Enemies slain: %d." % [run.lost_total, run.kills_total],
		"The village earns %d gold." % int(out["gold"])]
	if int(out["residents"]) > 0:
		lines.append("%d survivors (%d heroes) march home and move into the village." % [int(out["residents"]), int(out["heroes"])])
	var l := UIKit.label("\n".join(lines), 18, UIKit.INK)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(l)
	v.add_child(UIKit.button("Return to the village", func(): ended.emit(), 22))
