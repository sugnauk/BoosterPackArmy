class_name DeckScreen
extends Node2D
## The deckbuilder run: plan your formation on the battlefield in front of your camp, open boosters (keep two), then take
## the field as the king (DeckField). Selecting a stack highlights every tile and ally it affects, live as you move it.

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
var speed_i := 0
var acc := 0.0
var field: DeckField
var top_ui: CanvasLayer
var ui: CanvasLayer
var top_lbl: Label
var preview_lbl: Label
var info_lbl: Label
var bench_box: HBoxContainer
var wave_lbl: Label
var pip_rects: Array = []
var hud := {}
var camp_bar: ProgressBar
var foe_art: TextureRect
var foe_kicker: Label
var foe_name: Label
var foe_sub: Label
var foe_mech: RichTextLabel
var boss_box: PanelContainer
var boss_lbl: Label
var sel_kicker: Label
var sel_btns: HBoxContainer
var bench_sec: Control
var ret_btn: Button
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
var army_lbl: RichTextLabel  # styles (set progress) and next wave's income
var supply_lbl: RichTextLabel  # the supply forecast: food (consumed) and the capacities
var btn_shop: Button
var shop_after := false   # reopen the shop once the boosters bought there are opened
var tally: Array = []     # the pre-battle count-up: steps shown one after another
var tally_t := -1.0       # >= 0 while the tally plays
var tally_res := {}
const TALLY_STEP := 0.3


func _init(seed_value: int = -1) -> void:
	seed_ = seed_value if seed_value >= 0 else randi() % 1000000


func _ready() -> void:
	db = Data
	run = DeckRun.new(db, seed_)
	run.acct = Supply.acct(db, Game.p["bpa"])  # the real village feeds this expedition
	run.apply_origin(str(KingLook.ensure(db, Game.p["bpa"]).get("origin", "")))
	var vs0 := get_viewport_rect().size
	compact = vs0.y < 560.0
	if compact:
		PANEL_W = 280.0
		BENCH_H = 0.0
		field_view = 2.2
		top_h = 44.0
	field = DeckField.new().setup(run)
	add_child(field)
	field.draw_hook = _draw_plan
	field.finished.connect(_on_battle_done)
	field.menu_requested.connect(_menu)
	_build_ui()
	_fit_camera()
	_refresh()
	Sound.music("music_plan")
	if not run.pending.is_empty():
		_open_pack_flow()


# ------------------------------------------------------------------ geometry
func mouse_tile() -> Vector2i:
	return field.mouse_tile()


## The planning camera frames the field inside the free screen area (below the top bar, left of the panel, above the bench).
func _fit_camera() -> void:
	var vs := get_viewport_rect().size
	field.view_rect = Rect2(Vector2(0, top_h), Vector2(vs.x - PANEL_W, vs.y - top_h - BENCH_H))
	field.fit_plan_camera()


## The board, roster or retinue changed: rebuild the army on the field, then the panel.
func _changed() -> void:
	field.rebuild()
	_refresh()


# ------------------------------------------------------------------ UI
func _build_ui() -> void:
	ui = CanvasLayer.new()
	ui.layer = 10
	add_child(ui)
	top_ui = CanvasLayer.new()
	top_ui.layer = 20
	add_child(top_ui)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(root)
	# top HUD: wave pips, gold, camp HP and troops on a dark plate, then speed and menu
	var topbar := HBoxContainer.new()
	topbar.position = Vector2(8, 6)
	topbar.add_theme_constant_override("separation", 6)
	root.add_child(topbar)
	var plate := UIKit.framed("dark", 8)
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	topbar.add_child(plate)
	var ph := HBoxContainer.new()
	ph.add_theme_constant_override("separation", 8)
	ph.mouse_filter = Control.MOUSE_FILTER_IGNORE
	plate.add_child(ph)
	var wv := VBoxContainer.new()
	wv.add_theme_constant_override("separation", 0)
	wv.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ph.add_child(wv)
	wave_lbl = UIKit.label("", 22, UIKit.GOLD)
	wave_lbl.add_theme_font_override("font", UIKit.font("title"))
	wv.add_child(wave_lbl)
	var pips := HBoxContainer.new()
	pips.add_theme_constant_override("separation", 2)
	pips.mouse_filter = Control.MOUSE_FILTER_IGNORE
	wv.add_child(pips)
	for i in 10:  # one block of ten waves at a time
		var pr := UIKit.tex_rect(UIKit.tex("res://assets/gen/ui/pip_off.png"), 1.0)
		pips.add_child(pr)
		pip_rects.append(pr)
	hud["gold"] = UIKit.chip("gold", "", 17)
	ph.add_child(hud["gold"])
	var camp_box := VBoxContainer.new()
	camp_box.add_theme_constant_override("separation", 2)
	camp_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ph.add_child(camp_box)
	hud["camp"] = UIKit.chip("crown", "", 17)
	camp_box.add_child(hud["camp"])
	camp_bar = UIKit.bar("red", 9)
	camp_bar.visible = false
	camp_box.add_child(camp_bar)
	hud["troops"] = UIKit.chip("sword", "", 17)
	ph.add_child(hud["troops"])
	top_lbl = UIKit.label("", 1, UIKit.GOLD)
	top_lbl.visible = false
	ph.add_child(top_lbl)
	var bh := 40.0
	speed_btn = UIKit.button("1x", _cycle_speed, 16, Vector2(54, bh))
	speed_btn.visible = false
	speed_btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	topbar.add_child(speed_btn)
	var fb := UIKit.button("Fit", _fit_camera, 16, Vector2(56, bh))
	fb.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	topbar.add_child(fb)
	var mb := UIKit.button("Menu", _menu, 16, Vector2(76, bh))
	mb.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	topbar.add_child(mb)
	var panel := UIKit.framed("main", 10)
	panel.set_anchors_and_offsets_preset(Control.PRESET_RIGHT_WIDE)
	panel.offset_left = -PANEL_W
	panel.offset_bottom = -BENCH_H
	root.add_child(panel)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	panel.add_child(scroll)
	side = VBoxContainer.new()
	side.custom_minimum_size = Vector2(PANEL_W - 30, 0)
	side.add_theme_constant_override("separation", 8)
	scroll.add_child(side)
	var fs := 14 if compact else 15
	var inner := PANEL_W - 56
	# next wave: who is coming
	var nv := UIKit.section(side, "", "dark")
	var nh := HBoxContainer.new()
	nh.add_theme_constant_override("separation", 8)
	nv.add_child(nh)
	var pf := PanelContainer.new()
	pf.add_theme_stylebox_override("panel", UIKit.sbt("inset_light", 3, Vector4(4, 4, 4, 4)))
	nh.add_child(pf)
	foe_art = TextureRect.new()
	foe_art.custom_minimum_size = Vector2(56, 56)
	foe_art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	foe_art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	foe_art.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	pf.add_child(foe_art)
	var nt := VBoxContainer.new()
	nt.add_theme_constant_override("separation", 0)
	nt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	nh.add_child(nt)
	foe_kicker = UIKit.label("NEXT WAVE", 12, UIKit.DIM)
	nt.add_child(foe_kicker)
	foe_name = UIKit.label("", 22, UIKit.GOLD)
	foe_name.add_theme_font_override("font", UIKit.font("title"))
	foe_name.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	foe_name.custom_minimum_size = Vector2(inner - 76, 0)
	nt.add_child(foe_name)
	foe_sub = UIKit.label("", 13, UIKit.INK)
	foe_sub.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	foe_sub.custom_minimum_size = Vector2(inner - 76, 0)
	nt.add_child(foe_sub)
	foe_mech = RichTextLabel.new()
	foe_mech.bbcode_enabled = true
	foe_mech.fit_content = true
	foe_mech.scroll_active = false
	foe_mech.custom_minimum_size = Vector2(inner, 0)
	foe_mech.add_theme_font_size_override("normal_font_size", fs)
	foe_mech.add_theme_font_size_override("bold_font_size", fs)
	foe_mech.add_theme_font_override("bold_font", UIKit.font("bold"))
	foe_mech.add_theme_color_override("default_color", UIKit.INK)
	foe_mech.mouse_filter = Control.MOUSE_FILTER_IGNORE
	nv.add_child(foe_mech)
	var fr := HBoxContainer.new()
	fr.add_theme_constant_override("separation", 4)
	nv.add_child(fr)
	hud["foes"] = UIKit.chip("skull", "", 14)
	fr.add_child(hud["foes"])
	hud["lanes"] = UIKit.chip("danger", "", 14)
	fr.add_child(hud["lanes"])
	var scb := UIKit.style(UIKit.button("Scout", _scout, 14, Vector2(inner, 40)), "good")
	scb.name = "Scout"
	hud["scout"] = scb
	nv.add_child(scb)
	boss_box = PanelContainer.new()
	boss_box.add_theme_stylebox_override("panel", UIKit.sbt("inset_dark", 3, Vector4(10, 6, 10, 8), Color(1.0, 0.55, 0.5)))
	nv.add_child(boss_box)
	boss_lbl = UIKit.label("", fs, Color(1, 0.7, 0.6))
	boss_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	boss_lbl.custom_minimum_size = Vector2(inner - 24, 0)
	boss_box.add_child(boss_lbl)
	preview_lbl = UIKit.label("", 1, UIKit.INK)
	preview_lbl.visible = false
	side.add_child(preview_lbl)
	var bench_scroll := ScrollContainer.new()
	bench_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	bench_box = HBoxContainer.new()
	bench_box.add_theme_constant_override("separation", 6)
	bench_scroll.add_child(bench_box)
	if compact:
		var bsec := UIKit.section(side, "", "dark")
		bench_sec = bsec.get_parent()
		bsec.add_child(UIKit.label("BENCH", 12, UIKit.DIM))
		bench_scroll.custom_minimum_size = Vector2(inner, 84 * 0.8 + 8)
		bsec.add_child(bench_scroll)
	var prow := HBoxContainer.new()
	prow.add_theme_constant_override("separation", 4)
	side.add_child(prow)
	btn_pack = UIKit.button("Open booster", _open_pack_flow, 14, Vector2((PANEL_W - 40) * 0.58, 44))
	prow.add_child(btn_pack)
	btn_shop = UIKit.button("Shop", _open_shop, 14, Vector2((PANEL_W - 40) * 0.42, 44))
	prow.add_child(btn_shop)
	btn_start = UIKit.style(UIKit.button("START WAVE", _start_wave, 24, Vector2(PANEL_W - 36, 58)), "primary")
	side.add_child(btn_start)
	var asec := UIKit.section(side, "", "dark")
	asec.add_child(UIKit.label("STYLES & CASH", 12, UIKit.DIM))
	army_lbl = RichTextLabel.new()
	army_lbl.bbcode_enabled = true
	army_lbl.fit_content = true
	army_lbl.scroll_active = false
	army_lbl.custom_minimum_size = Vector2(inner, 0)
	army_lbl.add_theme_font_override("normal_font", UIKit.font("body"))
	army_lbl.add_theme_font_override("bold_font", UIKit.font("bold"))
	army_lbl.add_theme_font_size_override("normal_font_size", fs - 2)
	army_lbl.add_theme_font_size_override("bold_font_size", fs - 2)
	army_lbl.add_theme_color_override("default_color", UIKit.INK)
	army_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	asec.add_child(army_lbl)
	var ssec2 := UIKit.section(side, "", "dark")
	ssec2.add_child(UIKit.label("SUPPLY & CAMP", 12, UIKit.DIM))
	supply_lbl = army_lbl.duplicate()
	ssec2.add_child(supply_lbl)
	var gsec := UIKit.section(side, "", "dark")
	var gh := HBoxContainer.new()
	gsec.add_child(gh)
	var gl := UIKit.label("GROW THE BOARD", 12, UIKit.DIM)
	gl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	gh.add_child(gl)
	hud["cost"] = UIKit.chip("gold", "", 13, UIKit.GOLD, "gold")
	gh.add_child(hud["cost"])
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 4)
	grid.add_theme_constant_override("v_separation", 4)
	gsec.add_child(grid)
	for sd in ["left", "right", "front", "back"]:
		var b := UIKit.button("", func(): _expand(sd), 13, Vector2((inner - 4) / 2.0, 38))
		b.mouse_entered.connect(func(): exp_preview = sd)
		b.mouse_exited.connect(func(): exp_preview = "")
		grid.add_child(b)
		exp_btns[sd] = b
	var ssec := UIKit.section(side, "", "dark")
	sel_kicker = UIKit.label("SELECTED", 12, UIKit.DIM)
	ssec.add_child(sel_kicker)
	info_lbl = UIKit.label("", fs - 1, UIKit.INK)
	info_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info_lbl.custom_minimum_size = Vector2(inner, 0)
	ssec.add_child(info_lbl)
	var sel_row := HBoxContainer.new()
	sel_row.add_theme_constant_override("separation", 4)
	ssec.add_child(sel_row)
	var sw := (inner - 16) / 5.0
	sel_row.add_child(UIKit.button("Bench", _bench_selected, 11, Vector2(sw, 36)))
	sel_row.add_child(UIKit.button("Split", _split_selected, 11, Vector2(sw, 36)))
	var shb := UIKit.button("Tent", _toggle_shelter, 11, Vector2(sw, 36))
	shb.name = "Shelter"
	sel_row.add_child(shb)
	var sell_b := UIKit.style(UIKit.button("Sell", _sell_selected, 11, Vector2(sw, 36)), "danger")
	sell_b.name = "Sell"
	sel_row.add_child(sell_b)
	sel_row.add_child(UIKit.button("Close", func(): selected = -1; _refresh(), 11, Vector2(sw, 36)))
	sel_btns = sel_row
	ret_btn = UIKit.style(UIKit.button("Lead this squad (retinue)", _toggle_retinue, 13, Vector2(inner, 36)), "good")
	ssec.add_child(ret_btn)
	ssec.move_child(ret_btn, 1)
	if compact:
		return
	# bench along the bottom
	var bpanel := UIKit.framed("dark", 8)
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
	top_lbl.text = "Wave %d/%d   Cash $%d   Army %d" % [run.wave, int(db.deck_run["waves"]), run.gold, run.troops_total()]
	var t := "NEXT: %s (%s, %s)\n%s. %s: %s\nAbout %d troops in %d lanes." % [F["variants"][ri], F["name"], W["rarity"], F["commander"] if W["boss"] != "" else F["era"].capitalize(),
		F["mech_name"], F["mech_desc"], int(W["troops"]), W["lanes"].size()]
	if W["boss"] == "lane":
		t += "\nBOSS: %s charges down the red lane. Wall it off." % F["commander"]
	elif W["boss"] == "area":
		t += "\nBOSS: %s's barrage pounds the red tiles. Spread out, but keep your auras overlapping." % F["commander"]
	if str(F.get("story", "")) != "":
		t += "\n" + str(F["story"])
	preview_lbl.text = t
	var waves := int(db.deck_run["waves"])
	wave_lbl.text = ("WAVE %d / %d" % [run.wave, waves]) if not run.is_endless() else "ENDLESS %d" % run.wave
	var block := (run.wave - 1) / pip_rects.size() * pip_rects.size()
	for i in pip_rects.size():
		var w := block + i + 1
		var kind := "off"
		if w < run.wave:
			kind = "on"
		elif w == run.wave:
			kind = "now"
		elif run.is_boss_wave(w):
			kind = "boss"
		(pip_rects[i] as TextureRect).texture = UIKit.tex("res://assets/gen/ui/pip_%s.png" % kind)
	UIKit.chip_set(hud["gold"], "$%d" % run.gold)
	UIKit.chip_set(hud["camp"], "Army %d" % run.troops_total())
	UIKit.chip_set(hud["troops"], str(run.troops_total()))
	var cmd_path := "res://assets/gen/deck/%s_cmd.png" % W["army"]
	if ResourceLoader.exists(cmd_path):
		var ct: Texture2D = UIKit.tex(cmd_path)
		var at := AtlasTexture.new()
		at.atlas = ct
		at.region = Rect2(0, 0, ct.get_height(), ct.get_height())
		foe_art.texture = at
	foe_kicker.text = "BOSS WAVE" if W["boss"] != "" else "NEXT WAVE"
	foe_kicker.add_theme_color_override("font_color", UIKit.RED if W["boss"] != "" else UIKit.DIM)
	foe_name.text = str(F["variants"][ri])
	foe_name.add_theme_color_override("font_color", db.rarity_color(W["rarity"]).lightened(0.2))
	foe_sub.text = "%s · %s · %s" % [F["name"], str(W["rarity"]).capitalize(), F["commander"] if W["boss"] != "" else str(F["era"]).capitalize()]
	if not (W.get("mix", []) as Array).is_empty():
		var names: Array = []
		for a in W["mix"]:
			names.append(db.deck_f[a]["name"])
		foe_sub.text = "Endless host: " + ", ".join(names)
	foe_mech.text = "[color=#f2c860][b]%s.[/b][/color] %s" % [F["mech_name"], F["mech_desc"]]
	if run.scouted:
		var EF := run.enemy_formation(W)
		var cats := {}
		var flanks := 0
		for c in EF["companies"]:
			var ct := DeckCards.cat(db, c["card"])
			cats[ct] = int(cats.get(ct, 0)) + int(c["n"])
			if str(c["plan"]).begins_with("flank"):
				flanks += 1
		var parts: Array = []
		for ct in cats:
			parts.append("%d %s" % [int(cats[ct]), ct])
		UIKit.chip_set(hud["foes"], "%d troops" % int(W["troops"]))
		UIKit.chip_set(hud["lanes"], "%d flanking" % flanks)
		foe_mech.text += "\n[color=#9a9488]Scouted: %s. Supports: +%d%% ATK/HP.[/color]" % [", ".join(parts), int(round((float(EF["bonus"]) - 1.0) * 100))]
		(hud["scout"] as Button).visible = false
	else:
		UIKit.chip_set(hud["foes"], "? troops")
		UIKit.chip_set(hud["lanes"], "fog of war")
		var sb: Button = hud["scout"]
		sb.visible = true
		sb.text = "Send a scout ($%d)" % run.scout_cost()
		sb.disabled = run.gold < run.scout_cost() or run.state != "plan"
	boss_box.visible = W["boss"] != ""
	if W["boss"] == "lane":
		boss_lbl.text = "%s charges down the red lane. Wall it off." % F["commander"]
	elif W["boss"] == "area":
		boss_lbl.text = "%s's barrage pounds the red tiles. Spread out, but keep your auras overlapping." % F["commander"]
	var cost := run.expand_cost()
	for sd in exp_btns:
		exp_btns[sd].text = {"left": "< +%d cols", "right": "+%d cols >", "front": "+%d rows front", "back": "+%d rows back"}[sd] % run.expand_n(sd)
		exp_btns[sd].disabled = run.gold < cost or run.state != "plan"
	btn_pack.text = "Open booster (%d)" % run.pending.size() if not run.pending.is_empty() else "No boosters"
	btn_pack.disabled = run.pending.is_empty() or run.state != "plan"
	var on_sale := 0
	for e in run.shop:
		if not bool(e["sold"]):
			on_sale += 1
	btn_shop.text = "Shop (%d)" % on_sale
	btn_shop.disabled = run.state != "plan"
	army_lbl.text = _army_text()
	supply_lbl.text = _supply_text()
	btn_start.disabled = run.state != "plan" or not run.pack.is_empty()
	UIKit.chip_set(hud["cost"], str(cost))
	# selection info
	var s := run.stack(selected)
	sel_btns.visible = not s.is_empty()
	var placed := not s.is_empty() and run.board.tile_of(selected) != Vector2i(-1, -1)
	ret_btn.visible = placed or run.retinue_sid() >= 0
	if placed and run.retinue_sid() == selected:
		ret_btn.text = "Leading: tap to lead alone"
	elif placed:
		ret_btn.text = "Lead this squad (retinue)"
	else:
		ret_btn.text = "Lead alone (no retinue)"
	if s.is_empty():
		info_lbl.text = "Select a stack to see its stats, and the tiles and allies it affects."
	else:
		info_lbl.text = _stack_text(s)
		(sel_btns.get_node("Sell") as Button).text = "Sell $%d" % run.sell_value(selected)
		(sel_btns.get_node("Shelter") as Button).text = "Tent: yes" if bool(s.get("shelter", true)) else "Tent: no"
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
		var badge := UIKit.chip("", "x%d" % int(st2["troops"]), 13, UIKit.GOLD)
		badge.position = Vector2(-2, -2)
		cv.add_child(badge)
		bench_box.add_child(holder)
	if bench_sec:
		bench_sec.visible = bench_box.get_child_count() > 0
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
	if r > 0 and r < 99:
		r *= int(db.deck_run.get("plot_scale", 1))
	# buffer cards (the pre-battle tally): their radius in plots and who they boost
	var buffs: Array = (st["fx"] as Array).filter(func(e): return str(e["k"]) in ["buff", "feed"])
	if not buffs.is_empty():
		r = 0
		for e in buffs:
			r = maxi(r, int(e.get("r", 1)))
		var my_style := DeckCards.style(db, card)
		for t in run.board.tiles():
			var d := DeckRun._cheb(t, at)
			if d > r or d == 0:
				continue
			tiles.append(t)
			var o := run.board.at(t)
			if o < 0 or o == sid:
				continue
			var oc: Dictionary = run.stack(o)["card"]
			for e in buffs:
				var to := str(e.get("to", "all"))
				var ok2 := to == "all" or (to == "style" and DeckCards.style(db, oc) == my_style) \
					or (to.begins_with("style:") and DeckCards.style(db, oc) == to.substr(6)) or (to.begins_with("cat:") and DeckCards.cat(db, oc) == to.substr(4))
				if ok2 and int(e.get("r", 1)) >= d:
					allies.append(o)
					break
		r = 0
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
	# attack reach in plots, from the real battle reach in pixels
	var reach: Array = []
	var B: Dictionary = db.deck_run["battle"]
	var rt: Array = B["reach"]
	var rpx := float(rt[clampi(int(st["rng"]), 0, rt.size() - 1)])
	var rng := clampi(int(ceil(rpx / float(B["row_h"]))), 1, 10)
	if float(st["dmg"]) > 0.0:
		for x in range(at.x - rng, at.x + rng + 1):
			for y in range(at.y - rng, at.y):
				var dx := absi(x - at.x) * float(B["lane_w"])
				var dy := (at.y - y) * float(B["row_h"])
				if dx * dx + dy * dy <= rpx * rpx + 100.0:
					reach.append(Vector2i(x, y))
	return {"tiles": tiles, "allies": allies, "reach": reach}


# ------------------------------------------------------------------ drawing (on the battlefield's planning layer)
func _draw_plan(layer: Node2D) -> void:
	if tally_t >= 0.0:
		_draw_tally(layer)
		return
	# expansion preview
	if exp_preview != "" and run.state == "plan":
		for t in run.board.preview(exp_preview, run.expand_n(exp_preview)):
			layer.draw_rect(field.trect(t, 4.0), Color(0.5, 1, 0.6, 0.35))
	# the retinue's plot carries a star
	var rs := run.retinue_sid()
	if rs >= 0:
		var rt := field.trect(run.board.tile_of(rs), 1.0)
		layer.draw_rect(rt, UIKit.GOLD, false, 2.0)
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
					layer.draw_rect(field.trect(t, 7.0), Color(1, 0.6, 0.3, 0.2))
				for t in A["tiles"]:
					layer.draw_rect(field.trect(t, 3.0), Color(0.5, 0.8, 1.0, 0.3))
				for o in A["allies"]:
					layer.draw_rect(field.trect(run.board.tile_of(int(o)), 1.0), Color(0.6, 1.0, 1.0), false, 2.0)
				layer.draw_rect(field.trect(at, 0.0), UIKit.GOLD, false, 2.5)


## The tally: each buff pulses its source and floats "+2 ATK" / "x1.5" over the stack it boosts; then every stack
## shows its final ATK and HP.
func _draw_tally(layer: Node2D) -> void:
	var f := UIKit.font("bold")
	var shown := mini(tally.size(), int(tally_t / TALLY_STEP) + 1)
	for i in shown:
		var stp: Dictionary = tally[i]
		var age := tally_t - i * TALLY_STEP
		if age > 0.9:
			continue
		var to := run.board.tile_of(int(stp["to"]))
		var r := field.trect(to, 0.0)
		var col := UIKit.GOLD if stp["op"] == "mult" else Color(0.5, 1.0, 0.6)
		if str(stp["stat"]) == "hp":
			col = Color(0.55, 0.85, 1.0)
		if stp["k"] == "buff":
			var src := field.trect(run.board.tile_of(int(stp["from"])), -2.0 * (1.0 - age))
			layer.draw_rect(src, Color(col, 0.9 - age), false, 2.0)
		var txt := ("x%s" % DeckCardView._num(float(stp["v"]))) if stp["op"] == "mult" else ("+%s" % DeckCardView._num(float(stp["v"])))
		txt += " " + str(stp["stat"]).to_upper()
		if stp.has("label"):
			txt = "%s %s" % [stp["label"], txt]
			col = Color(1.0, 0.45, 0.35) if float(stp["v"]) < 1.0 else Color(0.55, 0.85, 1.0)
		var y := r.position.y - 2.0 - age * 14.0
		layer.draw_string_outline(f, Vector2(r.position.x - 6.0, y), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, 4, Color(0, 0, 0, 1.0 - age))
		layer.draw_string(f, Vector2(r.position.x - 6.0, y), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(col, 1.0 - age * 0.8))
	# the totals, once the buffs have played
	if tally_t >= TALLY_STEP * tally.size():
		for sid in tally_res["stacks"]:
			var R: Dictionary = tally_res["stacks"][sid]
			var rr := field.trect(R["tile"], 0.0)
			var tt := "%s ATK %s HP" % [DeckCardView._num(float(R["atk"])), DeckCardView._num(float(R["hp"]))]
			var p := Vector2(rr.position.x - 8.0, rr.position.y + rr.size.y + 12.0)
			layer.draw_string_outline(f, p, tt, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, 4, Color(0, 0, 0))
			layer.draw_string(f, p, tt, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, UIKit.GOLD)


func _unhandled_input(e: InputEvent) -> void:
	if tally_t >= 0.0:
		if (e is InputEventMouseButton or e is InputEventScreenTouch) and e.pressed:
			_tally_done()
		return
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
			_changed()
		elif run.board.at(t) >= 0:
			selected = run.board.at(t)
			_refresh()
	elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_RIGHT:
		_bench_selected()


func _bench_selected() -> void:
	if selected >= 0:
		run.bench(selected)
		if run.retinue == selected:
			run.retinue = -1
		_changed()


func _split_selected() -> void:
	if selected >= 0:
		var n := run.split(selected)
		if n > 0:
			selected = n
		_changed()


func _expand(sd: String) -> void:
	if run.expand(sd):
		Sound.sfx("stamp")
		field.rebuild()
		_fit_camera()
	_refresh()


func _toggle_retinue() -> void:
	if selected >= 0 and run.board.tile_of(selected) != Vector2i(-1, -1) and run.retinue_sid() != selected:
		run.retinue = selected
		Sound.sfx("horn", -10.0)
	else:
		run.retinue = -1
	_changed()


func _cycle_speed() -> void:
	speed_i = (speed_i + 1) % SPEEDS.size()
	_refresh()


# ------------------------------------------------------------------ waves
func _start_wave() -> void:
	if run.state != "plan" or run.deployed().is_empty():
		if run.deployed().is_empty():
			_toast("Deploy at least one stack first.")
		return
	if run.state != "plan" or not run.pack.is_empty() or tally_t >= 0.0:
		return
	selected = -1
	# the tally: every buff, set and keyword resolves into final ATK/HP before anyone moves
	tally_res = run.resolve()
	tally = tally_res["tally"]
	tally_t = 0.0
	ui.visible = false
	field.fit_plan_camera()
	Sound.sfx("drum", -6.0)


func _process(delta: float) -> void:
	if tally_t < 0.0:
		return
	var before := int(tally_t / TALLY_STEP)
	tally_t += delta
	var now := int(tally_t / TALLY_STEP)
	if now > before and now <= tally.size():
		var stp: Dictionary = tally[now - 1]
		Sound.sfx("coin" if stp["op"] == "add" else "chime", -12.0, 0.0, 1.0 + minf(now, 12) * 0.04)
	if tally_t >= _tally_len():
		_tally_done()


func _tally_len() -> float:
	return TALLY_STEP * tally.size() + 1.1


## Skip or finish the tally and take the field.
func _tally_done() -> void:
	if tally_t < 0.0:
		return
	tally_t = -1.0
	if not run.begin_battle():
		ui.visible = true
		return
	field.start_battle()


func _on_battle_done(out: Dictionary) -> void:
	var before := {}
	for si in field.squads:
		before[int(field.squads[si]["sid"])] = int(field.squads[si]["troops"])
	var rep := run.finish_wave(out)
	ui.visible = true
	field.state = "plan"
	if run.state != "over":
		field.rebuild()
		_fit_camera()
	Sound.music("music_plan")
	_end_wave(rep, before, out)


func _end_wave(rep: Dictionary, before: Dictionary, out: Dictionary) -> void:
	var res: Dictionary = rep.get("stacks", {})
	var sids: Array = res.keys()
	sids.sort_custom(func(a, b): return float(res[a]["stat"]["dmg"]) > float(res[b]["stat"]["dmg"]))
	var lines: Array = []
	var fell := run.state == "over"
	var title := "WAVE %d CLEARED" % int(rep.get("wave", run.wave))
	if fell:
		title = "THE KING HAS FALLEN" if rep.get("king_dead", false) else "YOUR ARMY IS DESTROYED"
	elif rep.get("victory", false):
		title = "THE CAMPAIGN IS WON"
	var v := _overlay_panel(title, 900.0, Color(0.55, 0.55, 0.6) if fell else Color(-1, 0, 0))
	var chips := HBoxContainer.new()
	chips.alignment = BoxContainer.ALIGNMENT_CENTER
	chips.add_theme_constant_override("separation", 6)
	v.add_child(chips)
	var cd := int(rep.get("camp_dmg", 0))
	if int(out.get("flank_hits", 0)) > 0 or int(out.get("flanked", 0)) > 0:
		chips.add_child(UIKit.chip("danger", "Flank hits %d / taken %d" % [int(out.get("flank_hits", 0)), int(out.get("flanked", 0))], 16, UIKit.GOLD))
	chips.add_child(UIKit.chip("gold", "+$%d cash" % int(rep.get("gold", 0)), 16, UIKit.GOLD, "gold"))
	chips.add_child(UIKit.chip("skull", "%d troops lost" % int(rep.get("lost", 0)), 16, UIKit.DIM))
	chips.add_child(UIKit.chip("crown", "King: %d kills" % int(out.get("king_kills", 0)), 16, UIKit.GOLD))
	if rep.get("victory", false):
		var vl := UIKit.label("All 100 armies are beaten. The run carries on into ENDLESS: every wave a random mix of armies, stronger each time. The village pays out whenever you stop.", 16, UIKit.GREEN, HORIZONTAL_ALIGNMENT_CENTER)
		vl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(vl)
	if rep.has("income"):
		var I: Dictionary = rep["income"]
		var it := "Cash: wave $%d" % int(I["base"])
		for pr in [["boss", "boss"], ["interest", "interest"], ["cards", "economy cards"], ["kills", "plunder"]]:
			if int(I[pr[0]]) > 0:
				it += " + %s %d" % [pr[1], int(I[pr[0]])]
		v.add_child(UIKit.label(it, 14, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	if rep.has("food") and not (rep["food"] as Dictionary).is_empty():
		var F2: Dictionary = rep["food"]
		var ft := "Food: farms +%d, the route delivered %d, the army ate %d of %d." % [int(F2["produced"]), int(F2["delivered"]), int(F2["eaten"]), int(F2["need"])]
		if float(F2["short"]) > 0.0:
			ft += " HUNGRY: the army fought weakened and the wounded could not heal."
		v.add_child(UIKit.label(ft, 14, UIKit.RED if float(F2["short"]) > 0.0 else UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))
	var heal_t := "%d wounded recovered in the tents." % int(rep.get("healed", 0))
	if int(rep.get("unsheltered", 0)) > 0:
		heal_t += " %d companies had no tent: they grow fatigued and don't heal." % int(rep["unsheltered"])
	v.add_child(UIKit.label(heal_t, 14, UIKit.GREEN if int(rep.get("unsheltered", 0)) == 0 else UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	if not (rep.get("deeds", []) as Array).is_empty():
		v.add_child(UIKit.label("Leadership deeds: " + ", ".join(rep["deeds"]) + ".", 14, UIKit.GREEN, HORIZONTAL_ALIGNMENT_CENTER))
	if rep.has("haul"):
		v.add_child(UIKit.label("Haul for the village: +%d gold, +%d materials (banked when you return home)." % [int(rep["haul"]["gold"]), int(rep["haul"]["materials"])], 14, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	if not (rep.get("growth", []) as Array).is_empty():
		var gl := UIKit.label("Growth: " + ", ".join(rep["growth"].slice(0, 6)), 13, UIKit.GREEN, HORIZONTAL_ALIGNMENT_CENTER)
		gl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(gl)

	if not sids.is_empty():
		var mvp: Dictionary = res[sids[0]]
		v.add_child(UIKit.label("MVP: %s, %d damage, %d kills" % [mvp["name"], int(mvp["stat"]["dmg"]), int(mvp["kills"])], 15, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	if rep.has("premium"):
		var pl := UIKit.label("%s's defeat drops a premium booster: Rare or better guaranteed." % db.deck_f[rep["premium"]]["commander"], 16, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
		pl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(pl)
	var tsec := UIKit.section(v, "", "dark")
	var grid := GridContainer.new()
	grid.columns = 5
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 3)
	tsec.add_child(grid)
	for h in ["STACK", "TROOPS", "DAMAGE", "HEALED", "KILLS"]:
		grid.add_child(UIKit.label(h, 12, UIKit.DIM))
	var n := 0
	for sid in sids:
		if n >= 10:
			break
		n += 1
		var R: Dictionary = res[sid]
		var b0 := int(before.get(sid, 0))
		var b1 := int(R["troops"])
		var nm := UIKit.label(str(R["name"]), 14, UIKit.INK)
		nm.custom_minimum_size = Vector2(260, 0)
		nm.clip_text = true
		grid.add_child(nm)
		grid.add_child(UIKit.label("%d > %d" % [b0, b1], 14, UIKit.RED if b1 < b0 else UIKit.GREEN))
		grid.add_child(UIKit.label(str(int(R["stat"]["dmg"])), 14, UIKit.GOLD))
		grid.add_child(UIKit.label(str(int(R["stat"]["heal"])), 14, UIKit.GREEN if int(R["stat"]["heal"]) > 0 else UIKit.DIM))
		grid.add_child(UIKit.label(str(int(R["kills"])), 14, UIKit.INK))
	var nb: Button
	if run.state == "over":
		nb = UIKit.button("See the result", _end_run, 22, Vector2(320, 58))
	else:
		nb = UIKit.button("Continue", _after_report, 22, Vector2(320, 58))
	UIKit.style(nb, "primary")
	nb.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(nb)
	Sound.sfx("defeat" if fell else "victory")


func _after_report() -> void:
	_close_overlay()
	_fit_camera()
	_refresh()
	_open_shop()


# ------------------------------------------------------------------ boosters
func _open_pack_flow() -> void:
	if run.pending.is_empty() or run.state != "plan" or overlay != null:
		return
	_reveal(run.open_pack())


# ------------------------------------------------------------------ the shop: boosters only
func _open_shop() -> void:
	if run.state != "plan":
		return
	var v := _overlay_panel("WAR CAMP SHOP", 940.0)
	var inc := run.income()
	v.add_child(UIKit.label("Cash $%d. Boosters only: pick the kind you need. Next wave pays about $%d (interest %d of %d)." % [run.gold, int(inc["total"]),
		int(inc["interest"]), int(inc["interest_cap"])], 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12)
	v.add_child(row)
	var tile_w := minf(250.0, (minf(940.0, get_viewport_rect().size.x - 60.0) - 60.0) / maxf(1.0, run.shop.size()))
	for i in run.shop.size():
		var e: Dictionary = run.shop[i]
		var idx := i
		var c := e.duplicate()
		c["desc"] = "%s\n%s" % [e["desc"], "SOLD" if bool(e["sold"]) else "$%d" % int(e["price"])]
		var tile := _pack_tile(c, tile_w, func(): _buy(idx))
		tile.disabled = bool(e["sold"]) or run.gold < int(e["price"])
		if tile.disabled:
			tile.modulate = Color(1, 1, 1, 0.5)
		row.add_child(tile)
	var brow := HBoxContainer.new()
	brow.alignment = BoxContainer.ALIGNMENT_CENTER
	brow.add_theme_constant_override("separation", 12)
	v.add_child(brow)
	var rc := run.reroll_cost()
	var rb := UIKit.button("Reroll (%s)" % ("free" if rc == 0 else "$%d" % rc), func(): if run.reroll(): Sound.sfx("coin"); _open_shop(), 18, Vector2(220, 54))
	rb.disabled = run.gold < rc
	brow.add_child(rb)
	var cb := UIKit.style(UIKit.button("Continue", _leave_shop, 20, Vector2(260, 54)), "primary")
	cb.name = "Continue"
	brow.add_child(cb)


func _buy(i: int) -> void:
	if run.buy(i):
		Sound.sfx("coin")
		shop_after = true
		_close_overlay()
		_refresh()
		# open the new booster straight away (after any older ones still waiting)
		_open_pack_flow()


func _leave_shop() -> void:
	shop_after = false
	_close_overlay()
	_refresh()
	if run.pending_camp:
		_open_camp()
	else:
		_open_pack_flow()


func _scout() -> void:
	if run.scout():
		Sound.sfx("horn", -8.0)
		_toast("Your scouts return: the enemy line is mapped.")
		_changed()


func _toggle_shelter() -> void:
	var s := run.stack(selected)
	if s.is_empty():
		return
	s["shelter"] = not bool(s.get("shelter", true))
	_refresh()


# ------------------------------------------------------------------ the settlement camp between waves
func _open_camp() -> void:
	if run.state != "plan":
		return
	var v := _overlay_panel("BREAK CAMP", 900.0)
	var f := Supply.forecast(db, run.acct, run)
	var info := UIKit.label("Settlement in %s. Army %d soldiers, %d without tents. Field reserve %d crates (lasts %d waves). Choose one action." % [f["leg"],
		int(f["soldiers"]), int(f["unsheltered"]), int(f["reserve"]), int(f["lasts"])], 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.custom_minimum_size = Vector2(820, 0)
	v.add_child(info)
	var A: Dictionary = db.econ["camp_actions"]
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 8)
	v.add_child(grid)
	for k in ["press", "rest", "forage", "home"]:
		var kk: String = k
		var b := UIKit.button("%s\n%s" % [A[k]["name"], A[k]["desc"]], func(): _camp(kk), 13, Vector2(420, 74))
		b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		if k == "home":
			UIKit.style(b, "danger")
		elif k == "press":
			UIKit.style(b, "primary")
		grid.add_child(b)
	var I: Dictionary = db.econ["improve"]
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 8)
	v.add_child(UIKit.label(str(A["improve"]["name"]).to_upper() + ": " + str(A["improve"]["desc"]), 13, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(row)
	for o in ["waystation", "palisade", "shelters"]:
		var oo: String = o
		var lbl: String = {"waystation": "Waystation (+1 reach)", "palisade": "Palisade (fortify)", "shelters": "Shelters (+100 tents)"}[o]
		var b2 := UIKit.button("%s  $%d" % [lbl, int(I[o]["cash"])], func(): _camp("improve", oo), 13, Vector2(276, 46))
		b2.disabled = run.gold < int(I[o]["cash"])
		row.add_child(b2)


func _camp(kind: String, opt: String = "") -> void:
	var r := run.camp_action(kind, opt)
	if r.is_empty():
		return
	_close_overlay()
	if kind == "home":
		_end_run()
		return
	var msg: String = {"press": "You press on: +10% cash and haul next wave.", "rest": "The army rests: %d wounded return to the ranks." % int(r.get("healed", 0)),
		"forage": "Foragers bring back %d crates.%s" % [int(r.get("crates", 0)), " An ambush is gathering!" if r.get("ambush", false) else ""],
		"improve": "The settlement is improved: %s." % str(r.get("opt", ""))}[kind]
	Sound.sfx("stamp")
	_changed()
	_toast(msg)
	_open_pack_flow()


## The supply forecast: food is consumed; support, tents, the route and the herd are capacities.
func _supply_text() -> String:
	var f := Supply.forecast(db, run.acct, run)
	var red := "#e86a5a"
	var ok := "#8fd27a"
	var t := "[b]Army %d[/b] · settlement in %s\n" % [int(f["soldiers"]), f["leg"]]
	var lc := red if int(f["lasts"]) < 2 else ok
	t += "[color=#f2c860]FOOD[/color] needs %d/wave · farms +%d · route %d [color=#9a9488](%d stages, reach %d: %d%%)[/color] · reserve %d · granary %d/%d · [color=%s]lasts %d waves[/color]\n" % [
		int(f["need"]), int(f["produce"]), int(f["moves"]), int(f["dist"]), int(f["reach"]), int(round(float(f["eff"]) * 100)), int(f["reserve"]),
		int(f["granary"]), int(f["storage"]), lc, int(f["lasts"])]
	t += "[color=#f2c860]CAPACITY[/color] support [color=%s]%d/%d[/color] · tents [color=%s]%d/%d[/color] · horses [color=%s]%d/%d[/color]" % [
		red if int(f["over_support"]) > 0 else ok, int(f["soldiers"]), int(f["support"]), red if int(f["unsheltered"]) > 0 else ok,
		mini(int(f["soldiers"]), int(f["camp"])), int(f["camp"]), red if int(f["horses"]) < int(f["horse_need"]) else ok, int(f["horse_need"]), int(f["horses"])]
	var hint: String = {"route": "the route is too long: build Roads or a waystation", "convoy": "too few horses pull the convoy: build Stables",
		"depot": "the depot can't deliver enough: build a Granary & Depot", "farms": "the farms can't keep up: build Farms"}.get(str(f["bottleneck"]), "")
	if hint != "":
		t += "\n[color=%s]Bottleneck: %s.[/color]" % [red, hint]
	if run.morale > 0.0:
		t += "\n[color=%s]Morale is low: -%d%% ATK.[/color]" % [red, int(round(run.morale * 100))]
	return t


## What keeping these booster cards would do to the supply line.
func _impact_text(cards: Array) -> String:
	var n := 0
	var m := 0
	for c in cards:
		n += int(c["n"])
		if Supply.is_mounted(db, c):
			m += int(c["n"])
	var f := Supply.forecast(db, run.acct, run, n, m)
	var parts: Array = ["+%d soldiers: army %d" % [n, int(f["soldiers"])]]
	parts.append("food lasts %d waves" % int(f["lasts"]))
	if int(f["over_support"]) > 0:
		parts.append("%d over village support" % int(f["over_support"]))
	if int(f["unsheltered"]) > 0:
		parts.append("%d without tents" % int(f["unsheltered"]))
	if int(f["horses"]) < int(f["horse_need"]):
		parts.append("needs %d horses (%d in the herd)" % [int(f["horse_need"]), int(f["horses"])])
	return ", ".join(parts) + "."


func _sell_selected() -> void:
	if selected < 0:
		return
	var v := run.sell(selected)
	if v > 0:
		Sound.sfx("coin")
		selected = -1
		_changed()


## The Styles & Cash panel: set progress (2/4/6) and the income breakdown for the next wave.
func _army_text() -> String:
	var t := ""
	for S in run.sets():
		var nxt := "" if int(S["next"]) < 0 else " (next at %d)" % int(S["next"])
		var col := "#f2c860" if int(S["tier"]) > 0 else "#9a9488"
		t += "[color=%s][b]%s[/b] %d%s[/color]\n" % [col, S["name"], int(S["n"]), nxt]
	if t == "":
		t = "[color=#9a9488]Field 2, 4 or 6 stacks of one style for its set bonus.[/color]\n"
	var inc := run.income()
	t += "Cash next wave: [b]+$%d[/b] ($%d" % [int(inc["total"]), int(inc["base"])]
	if int(inc["boss"]) > 0:
		t += ", boss %d" % int(inc["boss"])
	t += ", interest %d/%d" % [int(inc["interest"]), int(inc["interest_cap"])]
	if int(inc["cards"]) > 0:
		t += ", cards %d" % int(inc["cards"])
	t += ")"
	return t


## A stack's resolved numbers and how they were reached (the tally's breakdown).
func _stack_text(s: Dictionary) -> String:
	var c: Dictionary = s["card"]
	var st := DeckCards.stats(db, c)
	var cat := DeckCards.cat(db, c)
	var stl := DeckCards.style(db, c)
	var head := "%s (%s %s%s)" % [DeckCards.title(db, c), str(c["r"]).capitalize(), "" if stl == "" else db.deck_rec["styles"][stl]["name"] + " ",
		db.deck_rec["cat_names"].get(cat, cat)]
	var R: Dictionary = run.resolve()["stacks"].get(int(s["sid"]), {})
	var t := head + "\n"
	if R.is_empty():
		t += "%d troops (benched). Each: ATK %s, HP %s." % [int(s["troops"]), DeckCardView._num(float(st["dmg"])), DeckCardView._num(float(st["hp"]))]
	else:
		t += "%d troops. Each: ATK %s, HP %s" % [int(R["troops"]), DeckCardView._num(float(R["atk"])), DeckCardView._num(float(R["hp"]))]
		var parts: Array = []
		for L in R["log"]:
			var v := float(L["v"])
			var tag := ("x%s" % DeckCardView._num(v)) if L["op"] == "mult" else ("+%s" % DeckCardView._num(v))
			var who := ""
			match str(L["k"]):
				"buff":
					who = DeckCards.title(db, run.stack(int(L["from"]))["card"])
				"set":
					who = str(db.deck_rec["styles"][L["style"]]["name"]) + " set"
				"grow":
					who = "veteran"
				"keyword":
					who = str(L["name"])
				"supply":
					who = str(L["name"])
			parts.append("%s %s (%s)" % [tag, str(L["stat"]).to_upper(), who])
		if not parts.is_empty():
			t += "\n" + ", ".join(parts)
	if str(st["desc"]) != "":
		t += "\n" + str(st["desc"])
	return t


## A booster you can pick: its wrapper art, name and what's inside.
func _pack_tile(c: Dictionary, w: float, cb: Callable) -> Button:
	var b := UIKit.button("", cb, 16, Vector2(w, 0))
	var v := VBoxContainer.new()
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.offset_left = 10
	v.offset_right = -10
	v.offset_top = 10
	v.offset_bottom = -14
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 4)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(v)
	var wrap: String = str(c.get("wrap", "wrapper_crown"))
	var art := UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/%s.png" % wrap), clampf(w / 72.0 * 0.55, 1.0, 2.0))
	art.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	if str(c.get("style", "")) != "":
		var col: Array = db.deck_rec["styles"][c["style"]]["colors"][0]
		art.modulate = Color8(int(col[0]), int(col[1]), int(col[2])).lightened(0.35)
	v.add_child(art)
	var n := UIKit.label(str(c["name"]).to_upper(), 20, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	n.add_theme_font_override("font", UIKit.font("title"))
	n.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(n)
	var d := UIKit.label(str(c["desc"]), 13, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(d)
	b.custom_minimum_size.y = art.custom_minimum_size.y + 130
	return b


func _reveal(pk: Dictionary) -> void:
	if pk.is_empty():
		return
	Sound.sfx("tear")
	var v := _overlay_panel(str(pk.get("name", "Booster")).to_upper())
	var hint := UIKit.label("Tap each card to flip it, then pick up to 2 to keep.", 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	hint.custom_minimum_size = Vector2(minf(1000.0, get_viewport_rect().size.x - 80.0), 0)
	v.add_child(hint)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 10)
	v.add_child(row)
	var vs := get_viewport_rect().size
	var scale := clampf((vs.x - 120.0) / float(maxi(4, pk["offers"].size())) / 64.0, 1.0, 3.0)
	var views: Array = []
	for i in pk["offers"].size():
		var cv := DeckCardView.new().setup(pk["offers"][i], scale, false)
		row.add_child(cv)
		views.append(cv)
		var idx: int = i
		cv.clicked.connect(func(): _card_tap(views, idx))
	var done := UIKit.style(UIKit.button("Keep the selected (0/2)", func(): _finish_pack(views), 20, Vector2(340, 56)), "primary")
	done.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	done.name = "Done"
	v.add_child(done)
	v.set_meta("done", done)
	v.set_meta("picks", [])
	v.set_meta("hint", hint)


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
	var chosen: Array = []
	for pi in picks:
		chosen.append((views[int(pi)] as DeckCardView).card)
	if not chosen.is_empty() and v.has_meta("hint"):
		(v.get_meta("hint") as Label).text = _impact_text(chosen)


func _finish_pack(views: Array) -> void:
	var v: VBoxContainer = overlay.get_meta("v")
	for i in v.get_meta("picks"):
		run.keep(int(i))
	run.close_pack()
	Sound.sfx("stamp")
	_close_overlay()
	_changed()
	if not run.pending.is_empty():
		_open_pack_flow()
	elif shop_after:
		_open_shop()


# ------------------------------------------------------------------ overlays, menu, the end
func _overlay_panel(title: String = "", width: float = 1100.0, title_col: Color = Color(-1, 0, 0)) -> VBoxContainer:
	_close_overlay()
	overlay = Control.new()
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	top_ui.add_child(overlay)
	overlay.add_child(UIKit.dimmer(0.72))
	var cc := CenterContainer.new()
	cc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	overlay.add_child(cc)
	var outer := VBoxContainer.new()
	outer.add_theme_constant_override("separation", -14)
	cc.add_child(outer)
	var rb: PanelContainer = null
	if title != "":
		rb = UIKit.ribbon(title, 26)
		rb.z_index = 1
		outer.add_child(rb)
		if title_col.r >= 0.0:
			rb.self_modulate = title_col
	var p := UIKit.framed("main", 18)
	outer.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	v.custom_minimum_size = Vector2(minf(width, get_viewport_rect().size.x - 60.0), 0)
	if title != "":
		var sp := Control.new()
		sp.custom_minimum_size = Vector2(0, 10)
		v.add_child(sp)
	p.add_child(v)
	overlay.set_meta("v", v)
	var tw := p.create_tween()
	p.pivot_offset = Vector2(v.custom_minimum_size.x / 2.0, 120)
	p.scale = Vector2(0.94, 0.94)
	p.modulate.a = 0.0
	tw.set_parallel(true)
	tw.tween_property(p, "scale", Vector2.ONE, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(p, "modulate:a", 1.0, 0.12)
	return v


func _close_overlay() -> void:
	if overlay:
		overlay.queue_free()
		overlay = null
	if field:
		field.paused = false


func _toast(t: String) -> void:
	info_lbl.text = t


func _menu() -> void:
	var v := _overlay_panel("PAUSED", 460.0)
	field.paused = true
	v.add_child(UIKit.label("Run seed %d" % run.seed, 16, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.style(UIKit.button("Resume", _close_overlay, 22), "primary"))
	v.add_child(UIKit.button("Fullscreen", func(): UIKit.toggle_fullscreen(), 18, Vector2(0, 50)))
	v.add_child(UIKit.style(UIKit.button("Abandon the run", func(): run.state = "over"; field.state = "done"; field.hud.visible = false; _end_run(), 18, Vector2(0, 50)), "danger"))
	v.add_child(UIKit.label("You keep what the village earned so far.", 13, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))


func _end_run() -> void:
	var out := Progress.finish_deck_run(db, Game.p["bpa"], run)
	Game.save()
	var v := _overlay_panel("VICTORY" if run.won_run else "THE RUN IS OVER", 760.0, Color(0.6, 1.2, 0.6) if run.won_run else Color(0.55, 0.55, 0.6))
	var lines := [("Campaign won! Endless waves survived: %d" % maxi(0, run.claimed.size() - int(db.deck_run["waves"]))) if run.won_run else "Waves cleared: %d of %d" % [run.claimed.size(), int(db.deck_run["waves"])],
		"Troops lost along the way: %d. Enemies slain: %d." % [run.lost_total, run.kills_total],
		"The haul banked at home (%d%%): %d gold, %d materials." % [int(round(float(out["banked"]) * 100)), int(out["gold"]), int(out["materials"])]]
	lines.append("Leadership: +%d XP%s." % [int(out["lead_xp"]), (", %d new point%s to spend in the King tab" % [int(out["lead_levels"]), "" if int(out["lead_levels"]) == 1 else "s"]) if int(out["lead_levels"]) > 0 else ""])
	if int(out["residents"]) > 0:
		lines.append("%d survivors (%d heroes) march home and move into the village." % [int(out["residents"]), int(out["heroes"])])
	var l := UIKit.label("\n".join(lines), 18, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(l)
	var rb := UIKit.style(UIKit.button("Return to the village", func(): ended.emit(), 22, Vector2(360, 58)), "primary")
	rb.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(rb)
