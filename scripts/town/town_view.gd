class_name TownView
extends Node2D
## The Town: the hub screen. An isometric pixel town (TownMap) you pan and zoom, a dark top bar (the Treasury coin
## ticking up, the era and its advance, the king's power from the town), a build drawer with a placement ghost, an info
## card per building, the era-advance renovation, walkers, raids, the hero offer and the Binder. Rules: TownRules.
## Play starts a deck run (start_run); King and Settings open the Camp's tabs over the town.

signal start_run(seed: int)
signal raid_start(raid: Dictionary)
signal advance_done

const MAX_LEVEL := 6
const TICK_S := 3.0

var p: Dictionary
var map: TownMap
var cam: Camera2D
var ui: CanvasLayer
var pop_layer: CanvasLayer
var root: Control
var compact := false
var fx_speed := 1.0          # tests speed the animations up
var busy := false            # the era advance is playing

# camera
var level := 2.0             # screen pixels per art pixel (whole numbers at rest)
var _level_goal := 2.0
var _drag := false
var _dragged := false
var _press_at := Vector2.ZERO
var _vel := Vector2.ZERO
var _touch := {}
var _pinch_d := 0.0
var _pinch_level := 0.0

# top bar
var coin_chip: PanelContainer
var rate_chip: PanelContainer
var pop_chip: PanelContainer
var era_title: Label
var era_btn: Button
var power_lbl: Label
var raid_btn: Button
var toast_box: VBoxContainer
var _tick_t := 0.0
var _save_t := 0.0

# build drawer, placement, info
var drawer: PanelContainer
var drawer_row: HBoxContainer
var build_btn: Button
var play_btn: Button
var place_bar: PanelContainer
var place_msg: Label
var place_ok_btn: Button
var info: PanelContainer
var info_id := -1
var mode := ""               # "", "place", "move", "road"
var place_type := ""
var place_opts := {}
var move_id := -1
var ghost_cell := Vector2i.ZERO
var road_erase := false
var _ghost_drag := false
var _painting := false
var _last_paint := Vector2i(999999, 0)

# popups
var popup: Node
var offer_popup: Control
var binder: TownBinder
var raid_marker: Label


func _ready() -> void:
	p = Game.p
	TownRules.ensure(p, _now())
	compact = get_viewport_rect().size.y < 560.0
	map = TownMap.new().setup(p)
	add_child(map)
	cam = Camera2D.new()
	add_child(cam)
	cam.make_current()
	_build_ui()
	var got := TownRules.accrue(p, _now())
	if int(got["coin"]) >= 1 and float(got["hours"]) > 0.05:
		toast("While you were away the town earned %s coin (%s)." % [_n(int(got["coin"])), _hours(float(got["hours"]))], UIKit.GREEN)
	if Game.bpa_note != "":
		toast(Game.bpa_note, UIKit.GOLD)  # a one-time note from loading the save (the Camp's refund, an interrupted run)
		Game.bpa_note = ""
	_check_last_raid()
	check_arrivals()
	refresh()
	_fit_camera()
	Sound.music("music_village")
	if not Engine.has_meta("headless_test"):
		if not bool(KingLook.ensure(Data, p["bpa"]).get("created", false)):
			open_king_creator.call_deferred()
		elif not (TownRules.town(p).get("hero_offer", {}) as Dictionary).is_empty():
			show_hero_offer.call_deferred()
	get_viewport().size_changed.connect(_on_resize)


func _now() -> float:
	return Time.get_unix_time_from_system()


func T() -> Dictionary:
	return TownRules.town(p)


static func _n(v: int) -> String:
	var s := str(absi(v))
	var out := ""
	while s.length() > 3:
		out = "," + s.substr(s.length() - 3) + out
		s = s.substr(0, s.length() - 3)
	return ("-" if v < 0 else "") + s + out


static func _hours(h: float) -> String:
	if h < 1.0:
		return "%d min" % maxi(1, int(h * 60.0))
	return "%.1f h" % h


static func roman(n: int) -> String:
	if n <= 0:
		return "0"
	var vals := [[10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]]
	var out := ""
	for v in vals:
		while n >= int(v[0]):
			out += str(v[1])
			n -= int(v[0])
	return out


## The era's own name for a building type (the Troy granary, the Qin rice terrace), else the type's name.
func type_name(type: String, era := -1) -> String:
	var E := TownRules.era_def(TownRules.era_of(p) if era < 0 else era)
	var nm: Dictionary = E.get("names", {})
	return str(nm.get(type, TownRules.type_def(type).get("name", type.capitalize())))


# ------------------------------------------------------------------ the top bar, the drawer and the buttons
func _build_ui() -> void:
	# the open sea behind the town, the colour of the water tiles
	var sea := CanvasLayer.new()
	sea.layer = -10
	add_child(sea)
	var sc := ColorRect.new()
	sc.color = Color8(63, 127, 168)
	sc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	sc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sea.add_child(sc)
	ui = CanvasLayer.new()
	ui.layer = 5
	add_child(ui)
	pop_layer = CanvasLayer.new()
	pop_layer.layer = 20
	add_child(pop_layer)
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(root)
	# the Town's skins: the HUD bar is Slim Tactical glass (thin, so the map shows); building cards, the info card
	# and the popups are War Table parchment, where the reading happens; the era banner and a hero are cloth
	UIKit.region(root, "battle")
	var vig := UIKit.vignette(0.55)
	root.add_child(vig)
	var fs := 15 if compact else 17
	# the bar along the top
	var bar := PanelContainer.new()
	bar.add_theme_stylebox_override("panel", UIKit.sbt("panel_main", 5, Vector4(10, 4, 10, 4)))
	bar.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	bar.mouse_filter = Control.MOUSE_FILTER_STOP
	root.add_child(bar)
	var rows := VBoxContainer.new()
	rows.add_theme_constant_override("separation", 2)
	bar.add_child(rows)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	rows.add_child(row)
	coin_chip = UIKit.chip("gold", "0", fs + 3, UIKit.GOLD, "gold")
	coin_chip.tooltip_text = "Treasury coin"
	row.add_child(coin_chip)
	rate_chip = UIKit.chip("", "+0/h", fs - 1, UIKit.GREEN)
	row.add_child(rate_chip)
	pop_chip = UIKit.chip("home", "0", fs - 1, UIKit.INK)
	row.add_child(pop_chip)
	var mid := HBoxContainer.new()
	mid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mid.alignment = BoxContainer.ALIGNMENT_CENTER
	mid.add_theme_constant_override("separation", 8)
	row.add_child(mid)
	era_title = UIKit.title_label("", 26 if compact else 32, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	era_title.mouse_filter = Control.MOUSE_FILTER_STOP
	era_title.gui_input.connect(func(e: InputEvent): if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT: open_era_panel())
	mid.add_child(era_title)
	era_btn = UIKit.style(UIKit.button("Next era", open_era_panel, fs - 1, Vector2(0, 56 if compact else 44)), "seal")
	era_btn.name = "EraButton"
	mid.add_child(era_btn)
	# King, Heroes, Binder, Settings: in the bar on desktop; on phones a rail down the right edge of big tap targets
	# (56 layout px is about 44 screen px at the phone UI scale), each an icon over a short label
	var rail: Container = row
	if compact:
		rail = VBoxContainer.new()
		rail.add_theme_constant_override("separation", 4)
		rail.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
		rail.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		rail.offset_top = 80
		rail.offset_right = -10
		root.add_child(rail)
	for it in [["King", "crown", _open_camp.bind("general")], ["Heroes", "star", open_heroes], ["Binder", "pack", open_binder],
			["Settings", "disk", _open_camp.bind("settings")]]:
		var label := str(it[0])
		var b: Button
		if compact:
			b = UIKit.button("", it[2], 12, Vector2(64, 56))
			var bv := VBoxContainer.new()
			bv.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
			bv.alignment = BoxContainer.ALIGNMENT_CENTER
			bv.add_theme_constant_override("separation", 0)
			bv.mouse_filter = Control.MOUSE_FILTER_IGNORE
			b.add_child(bv)
			var ic := UIKit.tex_rect(UIKit.icon(str(it[1])), 2.0)
			ic.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
			bv.add_child(ic)
			var bl := UIKit.label(label, 12, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
			bl.mouse_filter = Control.MOUSE_FILTER_IGNORE
			bv.add_child(bl)
		else:
			b = UIKit.button(label if label != "Settings" else "", it[2], fs - 2, Vector2(44 if label == "Settings" else 0, 44))
			b.icon = UIKit.icon(str(it[1]))
			b.expand_icon = false
		b.name = "Btn" + label
		b.tooltip_text = label
		b.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		rail.add_child(b)
	var row2 := HBoxContainer.new()
	row2.add_theme_constant_override("separation", 10)
	rows.add_child(row2)
	power_lbl = UIKit.label("", fs - 3, UIKit.DIM)
	power_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	power_lbl.mouse_filter = Control.MOUSE_FILTER_STOP
	power_lbl.clip_text = true
	power_lbl.gui_input.connect(func(e: InputEvent): if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT: open_power())
	row2.add_child(power_lbl)
	raid_btn = UIKit.style(UIKit.button("Raid!", _raid_stub, fs - 3, Vector2(0, 30)), "danger")
	raid_btn.name = "RaidButton"
	raid_btn.visible = false
	row2.add_child(raid_btn)
	# toasts under the bar
	toast_box = VBoxContainer.new()
	toast_box.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	toast_box.offset_top = 96 if not compact else 84
	toast_box.grow_horizontal = Control.GROW_DIRECTION_BOTH
	toast_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	toast_box.add_theme_constant_override("separation", 4)
	root.add_child(toast_box)
	# the bottom: Build on the left, Play on the right
	build_btn = UIKit.style(UIKit.button("BUILD", toggle_drawer, 22 if compact else 26, Vector2(150 if compact else 180, 62 if compact else 72)), "primary")
	build_btn.name = "BuildButton"
	build_btn.icon = UIKit.icon("home")
	build_btn.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	build_btn.position = Vector2(14, -14 - build_btn.custom_minimum_size.y)
	build_btn.grow_vertical = Control.GROW_DIRECTION_BEGIN
	root.add_child(build_btn)
	play_btn = UIKit.style(UIKit.button("PLAY", _play, 34 if compact else 42, Vector2(190 if compact else 240, 66 if compact else 80)), "cta")
	play_btn.name = "Play"
	play_btn.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	play_btn.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	play_btn.grow_vertical = Control.GROW_DIRECTION_BEGIN
	play_btn.offset_right = -14
	play_btn.offset_bottom = -14
	root.add_child(play_btn)
	_build_drawer()
	_build_place_bar()


func _on_resize() -> void:
	compact = get_viewport_rect().size.y < 560.0
	_set_level(level, cam.position)


func toast(text: String, col: Color = UIKit.INK) -> void:
	UIKit.use("battle")
	var l := PanelContainer.new()
	l.add_theme_stylebox_override("panel", UIKit.sbt("chip_dark", 3, Vector4(12, 5, 12, 7)))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var tl := UIKit.label(text, 15 if compact else 17, col, HORIZONTAL_ALIGNMENT_CENTER)
	tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tl.custom_minimum_size = Vector2(minf(560.0, get_viewport_rect().size.x - 80.0), 0)
	l.add_child(tl)
	toast_box.add_child(l)
	while toast_box.get_child_count() > 3:
		var c := toast_box.get_child(0)
		toast_box.remove_child(c)
		c.queue_free()
	var tw := l.create_tween()
	tw.tween_interval(5.0)
	tw.tween_property(l, "modulate:a", 0.0, 0.8)
	tw.tween_callback(l.queue_free)


## Armies conquered since the town last looked come to live here: a "New arrivals" toast and their folk marching in
## from the town's edge (TownRules.folk_new; seen once). Returns the new armies' stages.
func check_arrivals() -> Array:
	var fresh := TownRules.folk_new(p)
	if fresh.is_empty():
		return fresh
	TownRules.folk_mark_seen(p)
	var names: Array = []
	for s in fresh:
		for k in TownRules.folk_pool(p):
			var U := TownRules.folk_unit(k)
			if int(U.get("stage", 0)) == int(s):
				if not names.has(str(U.get("army", ""))):
					names.append(str(U.get("army", "")))
				break
	var shown := ", ".join(names.slice(0, 3)) + (" and %d more" % (names.size() - 3) if names.size() > 3 else "")
	toast("New arrivals: %s %s come to live in your town." % [shown, "has" if names.size() == 1 else "have"], UIKit.GOLD)
	map.start_parade(fresh.slice(maxi(0, fresh.size() - 3)))
	return fresh


## Everything in the bars from the profile.
func refresh() -> void:
	UIKit.use("battle")
	var r := TownRules.rates(p)
	var era := TownRules.era_of(p)
	_show_coin()
	UIKit.chip_set(rate_chip, "+%s/h" % _rate_txt(float(r["coin_h"])))
	UIKit.chip_set(pop_chip, "%d / %d jobs" % [int(r["pop"]), int(r["jobs"])] if not compact else "%d" % int(r["pop"]))
	era_title.text = ("ERA %s · " % roman(era) if era > 0 else "") + str(TownRules.era_def(era)["name"]).to_upper()
	var chk := TownRules.advance_check(p)
	era_btn.visible = chk != "max"
	if chk != "max":
		var nxt := TownRules.era_def(era + 1)
		era_btn.text = ("Advance!" if chk == "" else ("Next: %s" % (str(nxt["name"]) if not compact else "era")))
		UIKit.style(era_btn, "primary" if chk == "" else "seal")
	var P := TownRules.power(p)
	var bits: Array = []
	bits.append("Guard: " + (str(P["guard"]["name"]) if not (P["guard"] as Dictionary).is_empty() else ("build a barracks" if era > 0 else "none yet")))
	var ab: Array = (P["equipped"] as Array).map(func(a): return str(a["name"]))
	bits.append("Ability: " + (", ".join(ab) if not ab.is_empty() else "none yet"))
	bits.append("King +%d%% HP, +%d%% damage" % [roundi(float(P["king"]["hp"]) * 100.0), roundi(float(P["king"]["dmg"]) * 100.0)])
	power_lbl.text = "   ·   ".join(bits)
	_refresh_raid()
	_fill_drawer()
	if info_id >= 0:
		open_info(info_id)


func _rate_txt(v: float) -> String:
	return ("%.1f" % v) if v < 10.0 else _n(roundi(v))


## The coin with the idle income still in the bank and the time since the last tick: it ticks up live.
func _show_coin() -> void:
	var t := T()
	var live := float(t["bank"]) + float(TownRules.rates(p)["coin_h"]) * clampf((_now() - float(t["last_tick"])) / 3600.0, 0.0, 1.0)
	UIKit.chip_set(coin_chip, _n(int(t["coin"]) + int(floor(live))))


func _process(delta: float) -> void:
	_tick_t += delta
	_save_t += delta
	if _tick_t >= TICK_S:
		_tick_t = 0.0
		var got := TownRules.accrue(p, _now())
		if int(got["coin"]) > 0:
			_coin_pop(int(got["coin"]))
		_refresh_raid()
		_refresh_era_btn()
	if _save_t > 30.0:
		_save_t = 0.0
		Game.save()
	_show_coin()
	# camera: glide toward the zoom goal, coast after a flick
	if absf(level - _level_goal) > 0.001:
		var nl := move_toward(level, _level_goal, delta * 8.0 * maxf(1.0, absf(_level_goal - level)))
		_set_level(nl, cam.position)
	if not _drag and _vel.length() > 2.0:
		cam.position += _vel * delta
		_vel = _vel.lerp(Vector2.ZERO, clampf(delta * 5.0, 0.0, 1.0))
		_clamp_cam()


func _refresh_era_btn() -> void:
	var chk := TownRules.advance_check(p)
	if chk == "" and era_btn.text != "Advance!":
		refresh()


func _coin_pop(n: int) -> void:
	var l := UIKit.label("+%s" % _n(n), 15, UIKit.GREEN)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(l)
	l.global_position = coin_chip.global_position + Vector2(coin_chip.size.x - 10, 30)
	var tw := l.create_tween()
	tw.tween_property(l, "position:y", l.position.y + 18, 0.9).set_trans(Tween.TRANS_SINE)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.9).set_delay(0.4)
	tw.tween_callback(l.queue_free)


func _play() -> void:
	if busy:
		return
	Game.save()
	start_run.emit(randi() % 1000000)


func open_king_creator() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 30
	add_child(layer)
	var kc := KingCreator.new()
	layer.add_child(kc)
	kc.done.connect(func(): layer.queue_free(); refresh())


## The Camp's tabs (the King, Settings) full screen over the town, with a way back.
func _open_camp(tab: String) -> void:
	if busy:
		return
	var layer := CanvasLayer.new()
	layer.layer = 25
	add_child(layer)
	var camp := Camp.new()
	UIKit.region(camp, "plan")  # the King, Records and Settings are War Table parchment
	layer.add_child(camp)
	camp.offset_top = 58
	camp.edit_king.connect(open_king_creator)
	camp.changed.connect(func(): refresh())
	camp._set_tab.call_deferred(tab)
	var head := PanelContainer.new()
	UIKit.region(head, "plan")
	head.add_theme_stylebox_override("panel", UIKit.sbt("panel_main", 5, Vector4(14, 6, 14, 6)))
	head.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	head.custom_minimum_size = Vector2(0, 58)
	layer.add_child(head)
	var h := HBoxContainer.new()
	head.add_child(h)
	var t := UIKit.title_label({"general": "THE KING", "settings": "SETTINGS"}.get(tab, tab.to_upper()), 34, UIKit.GOLD)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(t)
	var back := UIKit.style(UIKit.button("Back to town", func(): layer.queue_free(); refresh(), 18, Vector2(170, 44)), "primary")
	back.name = "BackToTown"
	h.add_child(back)
	popup = layer


# ------------------------------------------------------------------ the build drawer
func _build_drawer() -> void:
	drawer = PanelContainer.new()
	drawer.name = "BuildDrawer"
	drawer.add_theme_stylebox_override("panel", UIKit.sbt("panel_dark", 5, Vector4(12, 10, 12, 10)))
	drawer.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	drawer.grow_vertical = Control.GROW_DIRECTION_BEGIN
	drawer.offset_bottom = 0
	drawer.visible = false
	drawer.mouse_filter = Control.MOUSE_FILTER_STOP
	root.add_child(drawer)
	UIKit.region(drawer, "plan")
	drawer.add_theme_stylebox_override("panel", UIKit.sbt("panel_main", 5, Vector4(12, 10, 12, 10)))
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 4)
	drawer.add_child(v)
	var hd := HBoxContainer.new()
	v.add_child(hd)
	var tl := UIKit.title_label("BUILD", 28, UIKit.GOLD)
	tl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hd.add_child(tl)
	hd.add_child(UIKit.button("Close", toggle_drawer, 16, Vector2(100, 40)))
	var sc := ScrollContainer.new()
	sc.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	sc.custom_minimum_size = Vector2(0, 150 if compact else 178)
	v.add_child(sc)
	drawer_row = HBoxContainer.new()
	drawer_row.add_theme_constant_override("separation", 8)
	sc.add_child(drawer_row)


func toggle_drawer() -> void:
	if busy:
		return
	if mode != "":
		cancel_mode()
	drawer.visible = not drawer.visible
	build_btn.visible = not drawer.visible
	play_btn.visible = not drawer.visible
	map.build_grid = drawer.visible
	map.ground.queue_redraw()
	if drawer.visible:
		_close_info()
		_fill_drawer()


func _fill_drawer() -> void:
	if drawer_row == null or not drawer.visible:
		return
	UIKit.clear(drawer_row)
	UIKit.use("plan")
	var era := TownRules.era_of(p)
	var order: Array = TownRules.data()["type_order"]
	for type in order:
		if type == "hero_monument":
			continue
		var D := TownRules.type_def(type)
		var unlock := int(D["unlock"])
		if unlock > era + 1:
			continue
		drawer_row.add_child(_type_card(type, unlock > era))
	# hero monuments waiting in the stores
	for it in T()["items"]:
		if str(it["type"]) == "hero_monument":
			drawer_row.add_child(_monument_card(int(it.get("hero", -1))))


func _type_card(type: String, locked: bool) -> Control:
	var era := TownRules.era_of(p)
	var D := TownRules.type_def(type)
	var b := Button.new()
	b.name = "Type_" + type
	b.custom_minimum_size = Vector2(132 if compact else 150, 140 if compact else 166)
	b.add_theme_stylebox_override("normal", UIKit.sbt("inset_dark", 3, Vector4(6, 6, 6, 6)))
	b.add_theme_stylebox_override("hover", UIKit.sbt("inset_light", 3, Vector4(6, 6, 6, 6)))
	b.add_theme_stylebox_override("pressed", UIKit.sbt("inset_light", 3, Vector4(6, 6, 6, 6)))
	b.add_theme_stylebox_override("disabled", UIKit.sbt("inset_dark", 3, Vector4(6, 6, 6, 6)))
	b.disabled = locked
	b.pressed.connect(func(): UIKit.sfx("click", -8.0); enter_place(type))
	var v := VBoxContainer.new()
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.offset_left = 6
	v.offset_right = -6
	v.offset_top = 4
	v.offset_bottom = -4
	v.add_theme_constant_override("separation", 0)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(v)
	var a := TownArt.building(era, type, 1) if type != "road" else {"tex": TownArt.road(era, 10)}
	var pic := TextureRect.new()
	pic.texture = a.get("tex")
	pic.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	pic.custom_minimum_size = Vector2(0, 66 if compact else 80)
	pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if locked:
		pic.modulate = Color(0, 0, 0, 0.75)
	v.add_child(pic)
	var nm := UIKit.label(type_name(type), 14 if compact else 15, UIKit.INK if not locked else UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	nm.clip_text = true
	v.add_child(nm)
	if locked:
		v.add_child(UIKit.label("Era %s" % roman(int(D["unlock"])), 13, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
		return b
	var chk := TownRules.place_check(p, type, 99999, 99999)
	var cost := TownRules.new_cost(p, type)
	var cost_l := UIKit.label(("%s coin" % _n(cost)) if chk != "max" else "built", 14, UIKit.GOLD if int(T()["coin"]) >= cost else UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER)
	v.add_child(cost_l)
	var parts: Array = []
	var inc := float(D["coin_h"][0]) * TownRules.income_mult(era)
	if inc > 0.0:
		parts.append("+%s/h" % _rate_txt(inc))
	if int(D["pop"][0]) > 0:
		parts.append("%d pop" % int(D["pop"][0]))
	if int(D["jobs"][0]) > 0:
		parts.append("%d jobs" % int(D["jobs"][0]))
	if float(D.get("appeal", [0])[0]) > 0.0:
		parts.append("+%d%% appeal" % roundi(float(D["appeal"][0]) * 100.0))
	if float(D.get("run_bonus", [0])[0]) > 0.0:
		parts.append("+%d%% run coin" % roundi(float(D["run_bonus"][0]) * 100.0))
	if type == "barracks":
		parts.append("guard")
	v.add_child(UIKit.label(" ".join(parts), 12, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	b.tooltip_text = "%s\n%s" % [type_name(type), str(D.get("desc", ""))]
	if chk == "max":
		b.disabled = true
	return b


func _monument_card(hero_id: int) -> Control:
	var h := map.hero_of(hero_id)
	var b := Button.new()
	b.name = "Monument_%d" % hero_id
	b.custom_minimum_size = Vector2(132 if compact else 150, 140 if compact else 166)
	b.add_theme_stylebox_override("normal", UIKit.sbt("inset_light", 3, Vector4(6, 6, 6, 6)))
	b.add_theme_stylebox_override("hover", UIKit.sbt("inset_light", 3, Vector4(6, 6, 6, 6), Color(1.2, 1.1, 0.9)))
	b.pressed.connect(func(): enter_place("hero_monument", {"hero": hero_id}))
	var v := VBoxContainer.new()
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.offset_top = 6
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(v)
	if not h.is_empty():
		var pr := PortraitRect.new().setup(h["card"], 1.0)
		pr.custom_minimum_size = Vector2(0, 80 if not compact else 66)
		v.add_child(pr)
	v.add_child(UIKit.label(TownMap.hero_name(h), 14, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Monument · free", 12, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	return b


# ------------------------------------------------------------------ placing, moving and roads
func _build_place_bar() -> void:
	place_bar = PanelContainer.new()
	place_bar.name = "PlaceBar"
	place_bar.add_theme_stylebox_override("panel", UIKit.sbt("panel_dark", 5, Vector4(14, 8, 14, 8)))
	place_bar.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	place_bar.grow_horizontal = Control.GROW_DIRECTION_BOTH
	place_bar.grow_vertical = Control.GROW_DIRECTION_BEGIN
	place_bar.offset_bottom = -12
	place_bar.visible = false
	place_bar.mouse_filter = Control.MOUSE_FILTER_STOP
	root.add_child(place_bar)
	UIKit.region(place_bar, "plan")
	place_bar.add_theme_stylebox_override("panel", UIKit.sbt("panel_main", 5, Vector4(14, 8, 14, 8)))
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 10)
	place_bar.add_child(h)
	place_msg = UIKit.label("", 16, UIKit.INK)
	place_msg.custom_minimum_size = Vector2(280 if compact else 380, 0)
	place_msg.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	place_msg.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(place_msg)
	var cancel := UIKit.button("Done", cancel_mode, 17, Vector2(100, 52))
	cancel.name = "Cancel"
	h.add_child(cancel)
	place_ok_btn = UIKit.style(UIKit.button("Build", confirm_place, 20, Vector2(130, 52)), "primary")
	place_ok_btn.name = "Confirm"
	h.add_child(place_ok_btn)


func _world(screen: Vector2) -> Vector2:
	return get_canvas_transform().affine_inverse() * screen


## The free spot nearest the middle of the view where `type` fits (for the ghost's first place).
func _spot_for(type: String) -> Vector2i:
	var c := TownArt.cell_at(cam.position)
	var bd := TownRules.bounds(p)
	var best := c
	var bdist := 1e9
	for y in range(bd.position.y, bd.end.y):
		for x in range(bd.position.x, bd.end.x):
			if TownRules.fits(p, type, x, y, move_id if mode == "move" else -1):
				var d := Vector2(x - c.x, y - c.y).length()
				if d < bdist:
					bdist = d
					best = Vector2i(x, y)
	return best


func enter_place(type: String, opts := {}) -> void:
	_close_info()
	if drawer.visible:
		drawer.visible = false
	build_btn.visible = false
	play_btn.visible = false
	place_type = type
	place_opts = opts
	mode = "road" if type == "road" else "place"
	road_erase = false
	map.build_grid = true
	map.ground.queue_redraw()
	place_bar.visible = true
	place_ok_btn.text = "Build" if mode == "place" else "Erase"
	ghost_cell = _spot_for(type)
	if mode == "place":
		set_ghost_cell(ghost_cell)
	else:
		place_msg.text = "Drag to paint roads (%d coin a tile). Roads join up by themselves." % TownRules.new_cost(p, "road")
		map.clear_ghost()


func enter_move(id: int) -> void:
	var bld := TownRules.find(p, id)
	if bld.is_empty():
		return
	_close_info()
	build_btn.visible = false
	play_btn.visible = false
	mode = "move"
	move_id = id
	place_type = str(bld["type"])
	map.build_grid = true
	map.ground.queue_redraw()
	place_bar.visible = true
	place_ok_btn.text = "Move here"
	set_ghost_cell(Vector2i(int(bld["x"]), int(bld["y"])))


func cancel_mode() -> void:
	mode = ""
	move_id = -1
	place_bar.visible = false
	map.clear_ghost()
	map.build_grid = drawer.visible
	map.ground.queue_redraw()
	build_btn.visible = not drawer.visible
	play_btn.visible = not drawer.visible
	_painting = false


const REASONS := {"space": "No room here: it needs clear land.", "coin": "Not enough coin.", "locked": "Not unlocked in this era.",
	"max": "You already have the most of these.", "item": "No monument of this hero in the stores.", "unknown": "?"}


## Moves the ghost to a cell and says whether it can go there (green) or why not (red).
func set_ghost_cell(cell: Vector2i) -> void:
	ghost_cell = cell
	var reason := ""
	var look := {}
	if mode == "move":
		var bld := TownRules.find(p, move_id)
		reason = "" if TownRules.fits(p, place_type, cell.x, cell.y, move_id) else "space"
		look = {"era": int(bld["era"]), "level": int(bld["level"])}
		place_msg.text = "Move the %s here." % type_name(place_type).to_lower() if reason == "" else REASONS[reason]
	else:
		reason = TownRules.place_check(p, place_type, cell.x, cell.y, place_opts)
		var cost := 0 if TownRules.type_def(place_type).get("item", false) else TownRules.new_cost(p, place_type)
		place_msg.text = ("%s: %s coin. Tap the ghost again or press Build." % [type_name(place_type), _n(cost)] if cost > 0
			else "%s: free. Tap again or press Build." % type_name(place_type)) if reason == "" else REASONS.get(reason, reason)
	place_msg.add_theme_color_override("font_color", UIKit.GREEN if reason == "" else UIKit.RED)
	place_ok_btn.disabled = reason != ""
	map.set_ghost(place_type, cell, reason == "", reason, look)


## Builds (or moves) at the ghost. Returns whether it happened.
func confirm_place() -> bool:
	if mode == "road":
		road_erase = not road_erase
		_last_paint = Vector2i(999999, 0)
		place_ok_btn.text = "Paint" if road_erase else "Erase"
		place_msg.text = "Drag over roads to remove them." if road_erase else "Drag to paint roads (%d coin a tile)." % TownRules.new_cost(p, "road")
		return false
	if mode == "move":
		if not TownRules.move(p, move_id, ghost_cell.x, ghost_cell.y):
			UIKit.sfx("click", -4.0)
			return false
		UIKit.sfx("stamp", -6.0)
		_changed()
		_dust_at(ghost_cell, TownRules.foot(place_type))
		cancel_mode()
		return true
	var bld := TownRules.place(p, place_type, ghost_cell.x, ghost_cell.y, place_opts)
	if bld.is_empty():
		UIKit.sfx("click", -4.0)
		set_ghost_cell(ghost_cell)
		return false
	UIKit.sfx("stamp", -6.0)
	UIKit.buzz(25)
	_changed()
	_dust_at(ghost_cell, TownRules.foot(place_type))
	var again := TownRules.place_check(p, place_type, 99999, 99999, place_opts)
	if again in ["max", "item"]:
		cancel_mode()
	else:
		set_ghost_cell(_spot_for(place_type))
	return true


## Road painting: place (or erase) a road on the cell under the finger.
func _paint(cell: Vector2i) -> void:
	if cell == _last_paint:
		return
	_last_paint = cell
	if road_erase:
		var b := TownRules.building_at(p, cell)
		if not b.is_empty() and str(b["type"]) == "road":
			TownRules.sell(p, int(b["id"]))
			_changed(false)
		return
	var chk := TownRules.place_check(p, "road", cell.x, cell.y)
	if chk == "":
		TownRules.place(p, "road", cell.x, cell.y)
		UIKit.sfx("step_stone", -14.0)
		_changed(false)
	elif chk == "coin":
		place_msg.text = REASONS["coin"]


## After any change to the town: redraw, save, refresh the bars.
func _changed(full := true) -> void:
	if full:
		map.rebuild()
	else:
		map._scan_roads()
		map.ground.queue_redraw()
	Game.save()
	refresh()


func _dust_at(cell: Vector2i, f: Vector2i) -> void:
	var at := TownArt.iso(cell.x + (f.x - 1) / 2.0, cell.y + (f.y - 1) / 2.0)
	var e := CPUParticles2D.new()
	e.one_shot = true
	e.emitting = true
	e.amount = 14 + 6 * f.x
	e.lifetime = 0.9
	e.explosiveness = 0.9
	e.texture = UIKit.tex(UIKit.ui_path("smoke"))
	e.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	e.emission_rect_extents = Vector2(20 * f.x, 6 * f.x)
	e.direction = Vector2(0, -1)
	e.spread = 80.0
	e.initial_velocity_min = 10.0
	e.initial_velocity_max = 34.0
	e.gravity = Vector2(0, 20)
	e.scale_amount_min = 0.1
	e.scale_amount_max = 0.28
	e.color = Color(0.85, 0.78, 0.62, 0.75)
	e.position = at
	e.z_index = 2
	map.add_child(e)
	get_tree().create_timer(1.6).timeout.connect(e.queue_free)


# ------------------------------------------------------------------ the info card
func open_info(id: int) -> void:
	var bld := TownRules.find(p, id)
	if bld.is_empty():
		_close_info()
		return
	if info == null:
		info = PanelContainer.new()
		info.name = "InfoCard"
		info.add_theme_stylebox_override("panel", UIKit.sbt("panel_main", 5, Vector4(16, 14, 16, 14)))
		info.mouse_filter = Control.MOUSE_FILTER_STOP
		root.add_child(info)
		UIKit.region(info, "plan")
	info_id = id
	map.select(id)
	UIKit.clear(info)
	UIKit.use("plan")
	var w := 330.0 if not compact else 300.0
	info.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
	info.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	info.grow_vertical = Control.GROW_DIRECTION_BOTH
	info.custom_minimum_size = Vector2(w, 0)
	info.offset_right = -12
	info.offset_top = 0
	info.offset_bottom = 0
	info.visible = true
	var type := str(bld["type"])
	var D := TownRules.type_def(type)
	var lv := int(bld["level"])
	var li := lv - 1
	var era := TownRules.era_of(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 5)
	info.add_child(v)
	var hd := HBoxContainer.new()
	v.add_child(hd)
	var tl := UIKit.title_label(type_name(type).to_upper(), 28 if not compact else 24, UIKit.GOLD)
	tl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	hd.add_child(tl)
	var x := UIKit.style(UIKit.button("X", _close_info, 16, Vector2(40, 38)), "flat")
	x.name = "Close"
	hd.add_child(x)
	var maxl := TownRules.levels_of(type)
	v.add_child(UIKit.label("%s   %s" % [str(D.get("name", type)), ("Level %d of %d" % [lv, maxl]) if maxl > 1 else ""], 15, UIKit.BONE))
	if type == "hero_monument":
		var h := map.hero_of(int(bld.get("hero", -1)))
		if not h.is_empty():
			var hr := HBoxContainer.new()
			hr.add_theme_constant_override("separation", 8)
			v.add_child(hr)
			var pr := PortraitRect.new().setup(h["card"], 1.0)
			hr.add_child(pr)
			var hv := VBoxContainer.new()
			hr.add_child(hv)
			hv.add_child(UIKit.label(TownMap.hero_name(h), 18, Data.rarity_color(str(h["card"].get("r", "common"))).lightened(0.2)))
			hv.add_child(UIKit.label("%d kills · honoured %d×" % [int(h.get("kills", 0)), int(h.get("honours", 1))], 14, UIKit.DIM))
	var desc := UIKit.label(str(D.get("desc", "")), 14, UIKit.DIM)
	desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	desc.custom_minimum_size = Vector2(w - 40, 0)
	v.add_child(desc)
	var r := TownRules.rates(p)
	var stats: Array = []
	var inc := float(D["coin_h"][li]) * TownRules.income_mult(era) * (1.0 + float(r["appeal"]))
	if int(D["jobs"][li]) > 0:
		var un := float(TownRules.econ()["unstaffed"])
		inc *= un + (1.0 - un) * float(r["staff"])
	if inc > 0.0:
		stats.append("Income: +%s coin/h" % _rate_txt(inc))
	if int(D["pop"][li]) > 0:
		stats.append("Houses %d people" % int(D["pop"][li]))
	if int(D["jobs"][li]) > 0:
		stats.append("%d jobs (%d%% staffed)" % [int(D["jobs"][li]), roundi(float(r["staff"]) * 100.0)])
	if float(D.get("run_bonus", [0, 0, 0])[li]) > 0.0:
		stats.append("+%d%% coin from runs" % roundi(float(D["run_bonus"][li]) * 100.0))
	if float(D.get("appeal", [0, 0, 0])[li]) > 0.0:
		stats.append("+%.1f%% town appeal" % (float(D["appeal"][li]) * 100.0))
	if float(D.get("king_hp", [0, 0, 0])[li]) > 0.0:
		stats.append("King +%.1f%% HP" % (float(D["king_hp"][li]) * 100.0))
	if not stats.is_empty():
		var st := UIKit.label("\n".join(stats), 15, UIKit.INK)
		v.add_child(st)
	var dmg := bool(bld.get("damaged", false))
	if dmg:
		var dl := UIKit.label("Damaged in a raid: it earns nothing until repaired.", 14, UIKit.RED)
		dl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		dl.custom_minimum_size = Vector2(w - 40, 0)
		v.add_child(dl)
		var rc := TownRules.repair_cost(p, bld)
		var rb := UIKit.style(UIKit.button("Repair · %s coin" % _n(rc), func(): info_repair(), 17, Vector2(0, 50)), "primary")
		rb.name = "Repair"
		rb.disabled = int(T()["coin"]) < rc
		v.add_child(rb)
	var uc := TownRules.upgrade_cost(p, bld)
	if uc >= 0:
		var ub := UIKit.style(UIKit.button("Upgrade to level %d · %s coin" % [lv + 1, _n(uc)], func(): info_upgrade(), 17, Vector2(0, 50)), "primary")
		ub.name = "Upgrade"
		ub.disabled = dmg or int(T()["coin"]) < uc
		v.add_child(ub)
		var nx: Array = []
		if float(D["coin_h"][li + 1]) > float(D["coin_h"][li]):
			nx.append("+%s coin/h" % _rate_txt((float(D["coin_h"][li + 1]) - float(D["coin_h"][li])) * TownRules.income_mult(era)))
		if int(D["pop"][li + 1]) > int(D["pop"][li]):
			nx.append("+%d people" % (int(D["pop"][li + 1]) - int(D["pop"][li])))
		if not nx.is_empty():
			v.add_child(UIKit.label("Next level: " + ", ".join(nx), 13, UIKit.DIM))
	elif maxl > 1:
		v.add_child(UIKit.label("Fully upgraded.", 14, UIKit.GREEN))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	v.add_child(row)
	var mv := UIKit.button("Move", func(): enter_move(id), 16, Vector2(0, 44))
	mv.name = "Move"
	mv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(mv)
	if not D.get("fixed", false):
		var is_item := bool(D.get("item", false))
		var refund := int(floor(int(bld.get("spent", 0)) * float(TownRules.econ()["sell_refund"])))
		var sb := UIKit.style(UIKit.button("Pick up" if is_item else "Sell +%s" % _n(refund), func(): info_sell(), 16, Vector2(0, 44)), "danger")
		sb.name = "Sell"
		sb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(sb)


func _close_info() -> void:
	info_id = -1
	if info:
		info.visible = false
	if map:
		map.select(-1)


func info_upgrade() -> bool:
	if not TownRules.upgrade(p, info_id):
		return false
	UIKit.sfx("chime", -6.0)
	var bld := TownRules.find(p, info_id)
	_dust_at(Vector2i(int(bld["x"]), int(bld["y"])), TownRules.foot(str(bld["type"])))
	toast("%s upgraded to level %d." % [type_name(str(bld["type"])), int(bld["level"])], UIKit.GREEN)
	_changed()
	return true


func info_repair() -> bool:
	if not TownRules.repair(p, info_id):
		return false
	UIKit.sfx("chime", -6.0)
	_changed()
	return true


func info_sell() -> void:
	var bld := TownRules.find(p, info_id)
	if bld.is_empty():
		return
	var got := TownRules.sell(p, info_id)
	if got < 0:
		return
	UIKit.sfx("coin", -6.0)
	toast(("Sold for %s coin." % _n(got)) if got > 0 else "Packed up: it's back in the build menu.", UIKit.GOLD)
	_close_info()
	_changed()


# ------------------------------------------------------------------ input: pan, zoom, tap, place, paint
func _px() -> float:
	var s := get_viewport().get_final_transform().x.x
	return s if s > 0.0 else 1.0


func _set_level(l: float, at: Vector2) -> void:
	level = l
	cam.zoom = Vector2.ONE * (level / _px())
	cam.position = at
	_clamp_cam()


func zoom_to(l: float) -> void:
	_level_goal = clampf(roundf(l), 1.0, MAX_LEVEL)


func _fit_camera() -> void:
	var r := map.world_rect()
	var vs := get_viewport_rect().size * _px()
	var fit := minf(vs.x / r.size.x, (vs.y - 160.0 * _px()) / r.size.y)
	var l := clampf(floorf(fit * 1.6), 1.0, 3.0 * maxf(1.0, roundf(_px())))
	_level_goal = l
	_set_level(l, TownArt.iso(0, 0) + Vector2(0, -10))


func _clamp_cam() -> void:
	var r := map.world_rect().grow(40)
	cam.position = cam.position.clamp(r.position, r.end)


func _unhandled_input(e: InputEvent) -> void:
	if busy:
		return
	if e is InputEventMouseButton:
		var mb := e as InputEventMouseButton
		if mb.pressed and (mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN):
			var before := _world(mb.position)
			zoom_to(_level_goal + (1.0 if mb.button_index == MOUSE_BUTTON_WHEEL_UP else -1.0))
			_set_level(_level_goal, cam.position)
			cam.position += before - _world(mb.position)
			_clamp_cam()
			return
		if mb.button_index == MOUSE_BUTTON_LEFT or mb.button_index == MOUSE_BUTTON_RIGHT or mb.button_index == MOUSE_BUTTON_MIDDLE:
			if mb.pressed:
				_drag = true
				_dragged = false
				_press_at = mb.position
				_vel = Vector2.ZERO
				var cell := TownArt.cell_at(_world(mb.position))
				_ghost_drag = mb.button_index == MOUSE_BUTTON_LEFT and (mode == "place" or mode == "move") and cell in map.ghost_cells
				_painting = mb.button_index == MOUSE_BUTTON_LEFT and mode == "road" and _touch.size() < 2
				if _painting:
					_last_paint = Vector2i(999999, 0)
					_paint(cell)
			else:
				_drag = false
				if _painting:
					_painting = false
					return
				if not _dragged and mb.button_index == MOUSE_BUTTON_LEFT and _touch.size() < 2:
					_tap(mb.position)
				_ghost_drag = false
	elif e is InputEventMouseMotion:
		var mm := e as InputEventMouseMotion
		if _drag:
			if mm.position.distance_to(_press_at) > 8.0:
				_dragged = true
			if _touch.size() >= 2:
				return
			if _painting:
				_paint(TownArt.cell_at(_world(mm.position)))
				return
			if _ghost_drag:
				var c := TownArt.cell_at(_world(mm.position))
				if c != ghost_cell:
					set_ghost_cell(c)
				return
			if _dragged:
				var d := mm.relative / cam.zoom
				cam.position -= d
				_vel = -d / maxf(0.001, get_process_delta_time())
				_clamp_cam()
		elif mm.button_mask == 0 and (mode == "place" or mode == "move"):
			var c2 := TownArt.cell_at(_world(mm.position))
			var f := TownRules.foot(place_type)
			c2 -= Vector2i((f.x - 1) / 2, (f.y - 1) / 2)
			if c2 != ghost_cell:
				set_ghost_cell(c2)
	elif e is InputEventScreenTouch:
		var st := e as InputEventScreenTouch
		if st.pressed:
			_touch[st.index] = st.position
		else:
			_touch.erase(st.index)
		_pinch_d = 0.0
		if _touch.size() < 2 and _pinch_level > 0.0:
			zoom_to(level)
			_pinch_level = 0.0
	elif e is InputEventScreenDrag:
		var sd := e as InputEventScreenDrag
		if not _touch.has(sd.index):
			return
		var old_mid := _mid()
		_touch[sd.index] = sd.position
		if _touch.size() == 2:
			_painting = false
			_ghost_drag = false
			var ps: Array = _touch.values()
			var dd: float = (ps[0] as Vector2).distance_to(ps[1])
			var mid := _mid()
			if _pinch_d > 0.0:
				var before := _world(mid)
				_pinch_level = clampf(level * dd / _pinch_d, 1.0, MAX_LEVEL)
				_level_goal = _pinch_level
				_set_level(_pinch_level, cam.position)
				cam.position += before - _world(mid)
				cam.position -= (mid - old_mid) / cam.zoom
				_clamp_cam()
			_pinch_d = dd
	elif e is InputEventMagnifyGesture:
		zoom_to(_level_goal * (e as InputEventMagnifyGesture).factor + (0.5 if (e as InputEventMagnifyGesture).factor > 1.0 else -0.5))
	elif e is InputEventKey and e.pressed and not e.echo:
		var k := (e as InputEventKey).keycode
		if k == KEY_ESCAPE:
			if mode != "":
				cancel_mode()
			else:
				_close_info()
		elif k == KEY_ENTER and mode in ["place", "move"]:
			confirm_place()
		elif k == KEY_EQUAL or k == KEY_PLUS or k == KEY_KP_ADD:
			zoom_to(_level_goal + 1)
		elif k == KEY_MINUS or k == KEY_KP_SUBTRACT:
			zoom_to(_level_goal - 1)


func _mid() -> Vector2:
	var s := Vector2.ZERO
	for v in _touch.values():
		s += v
	return s / maxf(1.0, _touch.size())


func _tap(screen: Vector2) -> void:
	var wp := _world(screen)
	var cell := TownArt.cell_at(wp)
	if mode == "place" or mode == "move":
		var f := TownRules.foot(place_type)
		var c := cell - Vector2i((f.x - 1) / 2, (f.y - 1) / 2)
		if cell in map.ghost_cells and map.ghost_ok:
			confirm_place()
		else:
			set_ghost_cell(c)
		return
	if mode == "road":
		return
	var w := map.walker_at(wp)
	if not w.is_empty() and int(w["hero"]) >= 0:
		map.show_tag(w)
		toast("%s, a hero of your town, out for a stroll." % str(w["name"]), UIKit.GOLD)
		return
	if not w.is_empty() and w.has("folk"):
		map.show_tag(w)
		UIKit.sfx("click", -14.0)
		return
	var bld := map.building_at_point(wp)
	if not bld.is_empty():
		UIKit.sfx("click", -10.0)
		open_info(int(bld["id"]))
		return
	if not w.is_empty():
		return
	_close_info()


# ------------------------------------------------------------------ eras
func open_era_panel() -> void:
	if busy:
		return
	var era := TownRules.era_of(p)
	var chk := TownRules.advance_check(p)
	var v := _popup("THE ERAS")
	var cur := TownRules.era_def(era)
	v.add_child(UIKit.label("Now: %s (%d × %d land)" % [str(cur["name"]), int(cur["grid"]), int(cur["grid"])], 17, UIKit.BONE))
	if chk == "max":
		v.add_child(UIKit.label("Your town has reached the last era. Long may it stand.", 16, UIKit.GOLD))
		return
	var nx := TownRules.era_def(era + 1)
	v.add_child(UIKit.heading("NEXT: " + str(nx["name"]).to_upper(), 20))
	var gate: Array = nx["gate"]
	var boss_ok := TownRules.boss_beaten(p, era + 1)
	var stages := " or ".join(gate.map(func(s): return "stage %d" % int(s)))
	v.add_child(UIKit.label(("Done: " if boss_ok else "Needed: ") + "Beat %s in a run (%s)" % [str(nx["boss"]), stages], 16, UIKit.GREEN if boss_ok else UIKit.RED))
	var need := int(nx["milestone"])
	var have := int(T()["coin"])
	v.add_child(UIKit.label(("Done: " if have >= need else "Needed: ") + "Pay the town milestone: %s / %s coin" % [_n(have), _n(need)], 16, UIKit.GREEN if have >= need else UIKit.RED))
	var pb := UIKit.bar("gold", 14)
	pb.max_value = need
	pb.value = mini(have, need)
	v.add_child(pb)
	var gets: Array = ["the land grows to %d × %d" % [int(nx["grid"]), int(nx["grid"])], "every building is renovated in the new style"]
	for t in nx.get("unlocks", []):
		gets.append("new: " + type_name(str(t), era + 1))
	if nx.get("guard") is Dictionary:
		gets.append("elite guard: " + str(nx["guard"]["name"]))
	if nx.get("ability") is Dictionary:
		gets.append("king ability: " + str(nx["ability"]["name"]))
	var gl := UIKit.label("Brings: " + "; ".join(gets) + ".", 15, UIKit.INK)
	gl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	gl.custom_minimum_size = Vector2(440 if not compact else 380, 0)
	v.add_child(gl)
	var go := UIKit.style(UIKit.button("ADVANCE TO %s" % str(nx["name"]).to_upper(), func(): _close_popup(); do_advance(), 22, Vector2(0, 64)), "cta")
	go.name = "Advance"
	go.disabled = chk != ""
	v.add_child(go)


## The renovation: the town is swept by dust left to right and every building comes out of it in the new era's style;
## a flash, the era's banner, and the new land rises from the sea around the old.
func do_advance() -> bool:
	if busy or not TownRules.advance(p):
		return false
	busy = true
	Game.save()
	cancel_mode()
	_close_info()
	if drawer.visible:
		toggle_drawer()
	var era := TownRules.era_of(p)
	var sp := 1.0 / fx_speed
	UIKit.sfx("horn", -4.0)
	# frame the whole town
	var r := map.world_rect()
	var vs := get_viewport_rect().size * _px()
	_level_goal = clampf(floorf(minf(vs.x / r.size.x, vs.y / r.size.y) * 1.2), 1.0, level)
	var tw0 := create_tween()
	tw0.tween_property(cam, "position", r.get_center() + Vector2(0, 30), 0.5 * sp).set_trans(Tween.TRANS_SINE)
	await tw0.finished
	map.begin_advance()
	# the dust front
	var fxl := CanvasLayer.new()
	fxl.layer = 15
	add_child(fxl)
	var band := TextureRect.new()
	band.texture = _band_tex()
	band.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	band.stretch_mode = TextureRect.STRETCH_SCALE
	band.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var vsz := get_viewport_rect().size
	band.size = Vector2(vsz.x * 0.45, vsz.y)
	band.position = Vector2(-band.size.x, 0)
	fxl.add_child(band)
	var dust := CPUParticles2D.new()
	dust.amount = 70
	dust.lifetime = 1.2
	dust.texture = UIKit.tex(UIKit.ui_path("smoke"))
	dust.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	dust.emission_rect_extents = Vector2(30, vsz.y / 2.0)
	dust.direction = Vector2(1, -0.3)
	dust.spread = 50.0
	dust.initial_velocity_min = 40.0
	dust.initial_velocity_max = 140.0
	dust.scale_amount_min = 0.3
	dust.scale_amount_max = 0.9
	dust.color = Color(0.92, 0.84, 0.66, 0.55)
	dust.position = Vector2(0, vsz.y / 2.0)
	fxl.add_child(dust)
	UIKit.sfx("whoosh", -2.0)
	var dur := 1.8 * sp
	var step := func(t: float) -> void:
		band.position.x = lerpf(-band.size.x, vsz.x, t)
		dust.position.x = band.position.x + band.size.x * 0.6
		# buildings the dust front has passed come out renovated
		for id in map.sweep(_world(Vector2(dust.position.x, 0)).x):
			var bld := TownRules.find(p, int(id))
			if bld.is_empty():
				continue
			_dust_at(Vector2i(int(bld["x"]), int(bld["y"])), TownRules.foot(str(bld["type"])))
			var spr: Sprite2D = map.vis[id]["spr"]
			var t2 := spr.create_tween()
			t2.tween_property(spr, "modulate", Color(1.8, 1.7, 1.4), 0.08)
			t2.tween_property(spr, "modulate", Color.WHITE, 0.3)
	var tw := create_tween()
	tw.tween_method(step, 0.0, 1.0, dur)
	await tw.finished
	map.sweep(INF)
	dust.emitting = false
	# the flash and the banner
	var flash := ColorRect.new()
	flash.color = Color(1, 0.95, 0.85, 0.0)
	flash.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fxl.add_child(flash)
	var tf := create_tween()
	tf.tween_property(flash, "color:a", 0.85, 0.08 * sp)
	tf.tween_property(flash, "color:a", 0.0, 0.6 * sp)
	UIKit.sfx("cine_fanfare", -4.0)
	refresh()
	var box := VBoxContainer.new()
	box.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	box.grow_horizontal = Control.GROW_DIRECTION_BOTH
	box.grow_vertical = Control.GROW_DIRECTION_BOTH
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fxl.add_child(box)
	UIKit.use("celebrate")
	box.add_child(UIKit.title_label("ERA %s" % roman(era), 40, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	var ban := UIKit.cloth(str(TownRules.era_def(era)["name"]).to_upper(), 40 if not compact else 32, true)
	ban.name = "EraBanner"
	box.add_child(ban)
	var subs: Array = ["The town is renovated"]
	for t in TownRules.era_def(era).get("unlocks", []):
		subs.append("new: " + type_name(str(t)))
	box.add_child(UIKit.label(", ".join(subs) + ".", 18, UIKit.BONE, HORIZONTAL_ALIGNMENT_CENTER))
	UIKit.slam_in(ban, 0.05, "stamp")
	# the new land rises
	var tl := create_tween()
	tl.tween_method(func(k: float): map.set_reveal(k), 0.0, 1.0, 1.1 * sp)
	await tl.finished
	await get_tree().create_timer(1.4 * sp).timeout
	var tb := create_tween()
	tb.tween_property(box, "modulate:a", 0.0, 0.5 * sp)
	await tb.finished
	fxl.queue_free()
	busy = false
	map.rebuild()
	refresh()
	_fit_camera()
	advance_done.emit()
	return true


func _band_tex() -> GradientTexture2D:
	var g := Gradient.new()
	g.set_color(0, Color(0.85, 0.75, 0.55, 0.0))
	g.add_point(0.55, Color(0.92, 0.84, 0.66, 0.55))
	g.add_point(0.8, Color(1.0, 0.95, 0.85, 0.75))
	g.set_color(g.get_point_count() - 1, Color(1, 1, 1, 0.0))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.width = 64
	t.height = 4
	return t


# ------------------------------------------------------------------ the king's power from the town
func open_power() -> void:
	var P := TownRules.power(p)
	var v := _popup("THE TOWN'S STRENGTH")
	var kt := "The king fights with +%d%% HP and +%d%% damage from the town (small by design)." % [roundi(float(P["king"]["hp"]) * 100.0), roundi(float(P["king"]["dmg"]) * 100.0)]
	if float(P["king"].get("hp_flat", 0.0)) > 0.0:
		kt += " General's Vitality: +%d health." % roundi(float(P["king"]["hp_flat"]))
	var kl := UIKit.label(kt, 15, UIKit.INK)
	kl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	kl.custom_minimum_size = Vector2(460 if not compact else 380, 0)
	v.add_child(kl)
	v.add_child(UIKit.heading("ELITE GUARD", 18))
	if (P["guards"] as Array).is_empty():
		v.add_child(UIKit.label("Each era you reach adds a guard of its army.", 14, UIKit.DIM))
	elif not P["barracks"]:
		v.add_child(UIKit.label("Build a barracks to muster your guard.", 14, UIKit.RED))
	var gflow := HFlowContainer.new()
	v.add_child(gflow)
	for g in P["guards"]:
		var on := not (P["guard"] as Dictionary).is_empty() and str(P["guard"]["id"]) == str(g["id"])
		var gid := str(g["id"])
		var b := UIKit.style(UIKit.button("%s (%d)" % [str(g["name"]), int(g["n"])], func(): TownRules.set_guard(p, gid); Game.save(); _close_popup(); refresh(); open_power(), 14, Vector2(0, 40)), "tab_on" if on else "tab")
		gflow.add_child(b)
	v.add_child(UIKit.heading("KING ABILITIES (%d slot%s)" % [int(P["slots"]), "" if int(P["slots"]) == 1 else "s"], 18))
	if (P["abilities"] as Array).is_empty():
		v.add_child(UIKit.label("Each era's wonder teaches the king an ability.", 14, UIKit.DIM))
	var aflow := HFlowContainer.new()
	v.add_child(aflow)
	var eq: Array = (P["equipped"] as Array).map(func(a): return str(a["id"]))
	for a in P["abilities"]:
		var aid := str(a["id"])
		var on2 := eq.has(aid)
		var toggle := func():
			var ids: Array = eq.duplicate()
			if ids.has(aid):
				ids.erase(aid)
			else:
				ids.append(aid)
				while ids.size() > int(P["slots"]):
					ids.pop_front()
			TownRules.equip(p, ids)
			Game.save()
			_close_popup()
			refresh()
			open_power()
		var ab := UIKit.style(UIKit.button(str(a["name"]), toggle, 14, Vector2(0, 40)), "tab_on" if on2 else "tab")
		ab.tooltip_text = str(a.get("desc", ""))
		aflow.add_child(ab)


# ------------------------------------------------------------------ raids (the battle: TownRaid, started from main.gd)
func _refresh_raid() -> void:
	var raid := TownRules.next_raid(p, _now())
	_check_last_raid()
	raid_btn.visible = not raid.is_empty()
	if not raid.is_empty():
		var left := maxf(0.0, float(raid["deadline"]) - _now()) / 3600.0
		raid_btn.text = "RAID! %d raiders at the gates · defend (%s left)" % [int(raid["troops"]), _hours(left)] if not compact else "RAID! Defend (%s)" % _hours(left)
		UIKit.pulse(raid_btn, 0.3, 0.9)
	_raid_marker(not raid.is_empty())


## A red war banner at the top corner of the land while a raid waits.
func _raid_marker(on: bool) -> void:
	if not on:
		if raid_marker:
			raid_marker.queue_free()
			raid_marker = null
		return
	if raid_marker:
		return
	raid_marker = UIKit.label("RAIDERS!", 13, UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER)
	raid_marker.add_theme_constant_override("outline_size", 4)
	var bd := TownRules.bounds(p)
	raid_marker.position = TownArt.iso(bd.position.x - 1, bd.position.y - 1) + Vector2(-40, -30)
	raid_marker.size = Vector2(80, 16)
	raid_marker.z_index = 5
	map.add_child(raid_marker)
	var tw := raid_marker.create_tween().set_loops()
	tw.tween_property(raid_marker, "modulate:a", 0.35, 0.5)
	tw.tween_property(raid_marker, "modulate:a", 1.0, 0.5)


## The raid warning: "Send the garrison" starts the defence battle (main.gd hears raid_start and runs a TownRaid on the
## deck battle engine). With nobody listening (tests, demos) the garrison settles it: a win with a barracks.
func _raid_stub() -> void:
	var raid := TownRules.next_raid(p, _now())
	if raid.is_empty():
		_refresh_raid()
		return
	var v := _popup("RAID!")
	var tl := UIKit.label("%d raiders of the %s era are at the gates. Lead the defence: your king, %s and the town militia." % [
		int(raid["troops"]), str(TownRules.era_def(int(raid["era"]))["name"]),
		"your " + str(TownRules.power(p)["guard"].get("name", "guard")) if TownRules.power(p)["barracks"] else "no guard (build a barracks)"], 16, UIKit.INK)
	tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tl.custom_minimum_size = Vector2(440 if not compact else 380, 0)
	v.add_child(tl)
	var go := UIKit.style(UIKit.button("Send the garrison", _defend.bind(raid), 20, Vector2(0, 58)), "danger")
	go.name = "Defend"
	v.add_child(go)


func _defend(raid: Dictionary) -> void:
	_close_popup()
	if raid_start.get_connections().is_empty():
		_settle_raid(bool(TownRules.power(p)["barracks"]))
	else:
		raid_start.emit(raid)


func _settle_raid(won: bool) -> void:
	var res := TownRules.raid_result(p, won, _now())
	_show_raid_result(res)
	_changed()


func _show_raid_result(res: Dictionary) -> void:
	if res.get("won", false):
		UIKit.sfx("cheer", -6.0)
		toast("The raid is beaten off! +%s coin." % _n(int(res.get("coin", 0))), UIKit.GREEN)
	else:
		UIKit.sfx("alarm", -8.0)
		var b := TownRules.find(p, int(res.get("damaged", -1)))
		toast(("The raiders broke in and damaged the %s. Repair: %s coin." % [type_name(str(b["type"])).to_lower(), _n(int(res.get("fee", 0)))]) if not b.is_empty() else "The raiders were driven off at a cost.", UIKit.RED)


func _check_last_raid() -> void:
	var lr: Dictionary = T().get("last_raid", {})
	if not lr.is_empty() and not lr.get("seen", false):
		lr["seen"] = true
		toast("While you were away, raiders came and the garrison fought alone.", UIKit.DIM)
		_show_raid_result(lr)
		map.rebuild()


# ------------------------------------------------------------------ popups: heroes, the hero offer, the binder
## A centred dark popup with a title; returns the box to fill.
func _popup(title: String, wide := false) -> VBoxContainer:
	_close_popup()
	var c := Control.new()
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	pop_layer.add_child(c)
	popup = c
	UIKit.region(c, "plan")
	var dim := UIKit.dimmer(0.6)
	dim.gui_input.connect(func(e: InputEvent): if e is InputEventMouseButton and e.pressed: _close_popup())
	c.add_child(dim)
	var pan := UIKit.framed("main", 18)
	pan.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	pan.grow_horizontal = Control.GROW_DIRECTION_BOTH
	pan.grow_vertical = Control.GROW_DIRECTION_BOTH
	if wide:
		pan.custom_minimum_size = Vector2(minf(760.0, get_viewport_rect().size.x - 40.0), 0)
	c.add_child(pan)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	pan.add_child(v)
	var hd := HBoxContainer.new()
	v.add_child(hd)
	var tl := UIKit.title_label(title, 34 if not compact else 28, UIKit.GOLD)
	tl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hd.add_child(tl)
	hd.add_child(UIKit.style(UIKit.button("X", _close_popup, 18, Vector2(44, 40)), "flat"))
	return v


func _close_popup() -> void:
	if popup and is_instance_valid(popup):
		popup.queue_free()
	popup = null


func open_heroes() -> void:
	if busy:
		return
	var v := _popup("HEROES", true)
	var H: Array = p["bpa"].get("heroes_v2", [])
	if H.is_empty():
		var l := UIKit.label("No heroes yet. After a good run (five waves cleared, or a boss beaten) the card that slew the most is offered as a hero: a monument in your town and a name in its streets.", 16, UIKit.DIM)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size = Vector2(500 if not compact else 400, 0)
		v.add_child(l)
		return
	var sc := ScrollContainer.new()
	sc.custom_minimum_size = Vector2(0, minf(420.0, get_viewport_rect().size.y - 180.0))
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	v.add_child(sc)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 6)
	sc.add_child(list)
	var placed := {}
	for bld in T()["buildings"]:
		if str(bld["type"]) == "hero_monument":
			placed[int(bld.get("hero", -1))] = true
	var stored := {}
	for it in T()["items"]:
		stored[int(it.get("hero", -1))] = true
	for h in H:
		var row := PanelContainer.new()
		row.add_theme_stylebox_override("panel", UIKit.sbt("inset_dark", 3, Vector4(8, 6, 10, 6)))
		list.add_child(row)
		var hr := HBoxContainer.new()
		hr.add_theme_constant_override("separation", 10)
		row.add_child(hr)
		hr.add_child(PortraitRect.new().setup(h["card"], 1.0))
		var hv := VBoxContainer.new()
		hv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		hr.add_child(hv)
		var r := str(h["card"].get("r", "common"))
		hv.add_child(UIKit.label(TownMap.hero_name(h), 19, Data.rarity_color(r).lightened(0.25)))
		hv.add_child(UIKit.label("%s · %d kills%s" % [r.capitalize(), int(h.get("kills", 0)), (" · honoured %d×" % int(h["honours"])) if int(h.get("honours", 1)) > 1 else ""], 14, UIKit.DIM))
		var hid := int(h["id"])
		if stored.has(hid):
			hr.add_child(UIKit.style(UIKit.button("Place monument", func(): _close_popup(); enter_place("hero_monument", {"hero": hid}), 15, Vector2(170, 44)), "primary"))
		elif placed.has(hid):
			hr.add_child(UIKit.label("Monument stands", 14, UIKit.GREEN))


## The hero offer after a run: the top-killing card, its kills, accept or decline.
func show_hero_offer() -> void:
	var offer: Dictionary = T().get("hero_offer", {})
	if offer.is_empty():
		return
	_close_popup()
	var c := Control.new()
	c.name = "HeroOffer"
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	pop_layer.add_child(c)
	offer_popup = c
	popup = c
	c.add_child(UIKit.dimmer(0.78))
	var glow := TextureRect.new()
	glow.texture = UIKit.light_texture()
	glow.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	glow.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	glow.modulate = Color(1.0, 0.6, 0.2, 0.22)
	glow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.add_child(glow)
	UIKit.embers(c, 30)
	var v := VBoxContainer.new()
	v.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	v.grow_horizontal = Control.GROW_DIRECTION_BOTH
	v.grow_vertical = Control.GROW_DIRECTION_BOTH
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 8 if not compact else 4)
	c.add_child(v)
	var ban := UIKit.cloth("A HERO RISES", 34 if not compact else 26, true)
	v.add_child(ban)
	var card: Dictionary = (offer["card"] as Dictionary).duplicate(true)
	card["live"] = true
	var k := 3.0 if not compact else 2.2
	var cv := DeckCardView.new().setup(card, k, true)
	var holder := CenterContainer.new()
	holder.custom_minimum_size = cv.custom_minimum_size
	holder.add_child(cv)
	v.add_child(holder)
	var nm := str(DeckCards.stats(Data, card).get("name", "Hero"))
	v.add_child(UIKit.label("%s slew %d in your last run." % [nm, int(offer.get("kills", 0))], 20 if not compact else 16, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Accept: a monument for your town, a hero in its streets and a slot in your Binder.", 15 if not compact else 13, UIKit.BONE, HORIZONTAL_ALIGNMENT_CENTER))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	v.add_child(row)
	var dec := UIKit.style(UIKit.button("Decline", offer_decline, 18, Vector2(150, 56)), "seal")
	dec.name = "Decline"
	row.add_child(dec)
	var acc := UIKit.style(UIKit.button("ACCEPT", offer_accept, 28, Vector2(220, 64)), "cta")
	acc.name = "Accept"
	row.add_child(acc)
	UIKit.slam_in(ban, 0.1, "")
	UIKit.sfx("reveal_epic", -6.0)
	cv.scale = Vector2(0.6, 0.6)
	cv.modulate.a = 0.0
	var tw := cv.create_tween()
	tw.tween_interval(0.25)
	tw.tween_callback(func(): cv.pivot_offset = cv.size / 2.0)
	tw.tween_property(cv, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(cv, "modulate:a", 1.0, 0.2)


func offer_accept() -> Dictionary:
	var h := TownRules.accept_hero(p)
	_close_popup()
	offer_popup = null
	if h.is_empty():
		return h
	Game.save()
	UIKit.sfx("cheer", -6.0)
	toast("%s joins your heroes. Their monument waits in the build menu." % TownMap.hero_name(h), UIKit.GOLD)
	map.rebuild()
	refresh()
	return h


func offer_decline() -> void:
	TownRules.decline_hero(p)
	Game.save()
	_close_popup()
	offer_popup = null


func open_binder(page := "") -> TownBinder:
	if busy:
		return null
	_close_popup()
	var layer := CanvasLayer.new()
	layer.layer = 22
	add_child(layer)
	binder = TownBinder.new().setup(p, page)
	layer.add_child(binder)
	binder.closed.connect(func(): layer.queue_free(); binder = null; refresh())
	binder.claimed.connect(func(c: int): toast("Page complete! +%s coin." % _n(c), UIKit.GOLD); refresh())
	return binder
