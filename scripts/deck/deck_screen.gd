class_name DeckScreen
extends Node2D
## The deckbuilder run: build your battalion boxes on the battlefield, open boosters (keep two), then take the field as
## the king (DeckField). Every troop comes from the packs and the player places each card by hand.
##
## The planning screen sits on top of the 3D battlefield without hiding it: a slim HUD along the top, the army tray along
## the bottom (the cards still to place first, then the actions: packs, Shop and START WAVE), a rail of info drawers on
## the left (Enemy intel, Army; one open at a time), the box tools (BattlePlanner) and the unit inspector on the right
## whenever a card is selected.
##
## Selecting and moving are separate. Tap a card on the field (or in the tray) to select it: it is inspected, nothing
## moves. To move it, drag it, or press Move and tap a slot; tapping another card while moving swaps the two. A card
## still to place is in moving mode as soon as it is picked: tap a glowing slot. Escape or empty ground cancels.

signal ended
signal test_next(kind: String)  # [level test] after a test wave: "retry", "next" or "picker" (main.gd)

const T := 56.0
const FIELD_ROWS := 5.0
const SPEEDS := [1.0, 2.0, 4.0]
var compact := false            # short screens (phones held sideways)
var tall := false               # screens taller than wide (phones held upright): the inspector is a bottom sheet
var db: DataDB
var run: DeckRun
var speed_i := 0
var acc := 0.0
var field: DeckField
var top_ui: CanvasLayer
var ui: CanvasLayer
var wave_lbl: Label
var pip_rects: Array = []
var hud := {}
var foe_art: TextureRect
var foe_kicker: Label
var foe_name: Label
var foe_sub: Label
var foe_mech: RichTextLabel
var threat_box: VBoxContainer
var threat_key := ""
var boss_box: PanelContainer
var boss_lbl: Label
var btn_pack: Button
var btn_start: Button
var btn_shop: Button
var overlay: Control
var selected := -1        # stack id (inspected; selecting never moves anything)
var move_sid := -1        # the card being moved (Move, or a card still to place): the next slot tapped takes it
## The general is picked up (click his plot, then another plot to move him there).
var king_sel := false
var hover := Vector2i(-99, -99)
var fx_rings: Array = []  # {x, y, r, t, col}
var fx_lines: Array = []  # {a, b, t, team}
var fx_text: Array = []   # {x, y, text, t, col}
var atk_t := {}           # squad id -> anim time
var flash_t := {}
var barrage_t := 0.0
var report_rows: Array = []
var seed_ := 1
var army_lbl: RichTextLabel  # the Styles drawer: next wave's cash
var styles_box: VBoxContainer  # the Styles drawer: each style on the field and its set progress
var pack_seq_no := 0
var pack_seq_total := 0
var shop_after := false   # reopen the shop once the boosters bought there are opened
var pack_stack: PackStack  # the packs waiting to be opened, fanned in the corner of the field
var shop_stack: PackStack  # the same in the shop, where a bought pack flies to
var open_chain := false    # Open all: the next waiting pack opens as soon as one is done
var prompt_wave := -1      # START WAVE asked "open your packs first?" this wave and was told Later
var start_sel: Array = []  # the starting packs picked so far (indices into run.start_hand, in pick order)
var start_tiles: Array = []
var start_from: Array = [] # where each picked starting pack flies in from (its tile's pack art)
var tally: Array = []     # the pre-battle count-up: steps shown one after another
# the end of a wave (the round's end animation, then the report; EndWatch reports and clears an end that sticks)
var battle_done_n := 0     # field.finished handled
var handled_out := {}      # the field's results it was given
var end_args: Array = []   # [rep, before, out] of the last wave's end, once DeckRun.finish_wave has run
var end_due_ms := 0        # wall-clock ms at which the report opens (0: no report pending)
var report_done := false   # the last wave's report has been opened
var round_end: RoundEnd    # the round's end animation playing (presentation only: it never opens the report itself)
var end_anim_on := false   # the last wave's end played the animation (the report then skips its own sting)
## How long the round's end animation shows before the report opens, whatever happens to it (wall-clock ms).
const END_ANIM_MS := 2300
var tally_t := -1.0       # >= 0 while the tally plays
var tally_res := {}
## The tally's pace (issue #49: it is skippable at once and never runs much over 1.5 s): a beat per entry, quicker
## when there are many, then a short hold on the totals.
const TALLY_STEP := 0.16
const TALLY_FAST := 1.2  # (the most all the beats together take)
const TALLY_HOLD := 0.45
var tally_step := TALLY_STEP

# ---- the layout (rebuilt on resize)
var ui_root: Control
var TOP_H := 46.0
var TRAY_H := 182.0
var RAIL_W := 58.0
var DRAWER_W := 300.0
var INS_W := 300.0
var CARD_U := 0.92
var drawer := ""               # the open info drawer: enemy, styles (the Army drawer), or "" (closed)
var drawer_panel: Control
var drawer_sections := {}
var rail_btns := {}
var inspector: PanelContainer
var ins := {}                  # the inspector's parts
var _ins_key := ""             # which company the inspector's portrait shows
var tray_panel: Control
var tray_scroll: ScrollContainer
var tray_box: HBoxContainer
var tray_filter := "bench"     # bench (companies off the board) or all
var filter_btns := {}
var tray_cat := "all"          # the tray's category tab: all, or one of TRAY_CATS (kept while the run screen is open)
var cat_scroll: ScrollContainer  # the category tabs (scroll sideways when the tray is narrow)
var cat_row: HBoxContainer
var cat_btns := {}
var cards := {}                # sid -> UnitCard on the tray
var tip: PanelContainer
var tip_lbl: RichTextLabel
var _tip_card := -1            # the tray card under the pointer (its tooltip)
var toast_lbl: Label
var _resize_t := -1.0
# ---- dragging a company (from the tray or the board) onto a plot
var planner: BattlePlanner  # [battalions hook] battalions, routes and triggers on the top-down map
var drag_sid := -1
var confirm_wave := -1         # the wave the player agreed to fight with cards left unplaced
var drag_from := ""            # tray or board
var drag_ghost: Control
var drag_lbl: Label
var press_tile := Vector2i(-99, -99)
var press_pos := Vector2.ZERO
var _mouse := Vector2.ZERO
const DRAG_START := 10.0


var test_wave := 0  # [level test] the wave a test run practises (LevelTest; 0: a real run)


func _init(seed_value: int = -1) -> void:
	seed_ = seed_value if seed_value >= 0 else randi() % 1000000


func _ready() -> void:
	db = Data
	run = DeckRun.new(db, seed_)
	run.manual = true  # every new card waits on the bench until the player places it (bots switch this off)
	run.acct = Supply.acct(db, Game.p["bpa"])  # the King's leadership (it doesn't limit the army)
	run.dry_packs = int(Game.p["bpa"].get("finish_dry", 0))  # the finish pity timer carries across runs
	run.collection = BinderRules.collection_bonus(Game.p)  # the Binder's age sets make their troops stronger
	DeckCards.collection = run.collection  # (the power badge counts it too)
	if Game.p["bpa"].get("last_field") is Dictionary:
		run.last_field = (Game.p["bpa"]["last_field"] as Dictionary).duplicate()  # the field the last run ended on
	run.apply_origin(str(KingLook.ensure(db, Game.p["bpa"]).get("origin", "")))  # (Merchant Princes: the wildcard goes premium)
	if Slice.encounter() != "":
		Slice.setup_run(run, Slice.encounter(), Slice.deployment())  # [slice] ?enc=: straight onto a slice encounter
	field = DeckField.new().setup(run)
	add_child(field)
	field.draw_hook = _draw_plan
	field.finished.connect(_on_battle_done)
	field.menu_requested.connect(_menu)
	_build_ui()
	planner = BattlePlanner.attach(self)  # [battalions hook] the top-down planner (scripts/deck/battle_planner.gd)
	_fit_camera()
	_refresh()
	Sound.music("music_plan")
	if not run.start_hand.is_empty():
		_open_start_hand()
	elif run.has_auto_pack():
		_open_pack_flow(true)


# ------------------------------------------------------------------ geometry
func mouse_tile() -> Vector2i:
	return field.mouse_tile()


## Frame the field inside the free centre: below the top bar, above the tray, between the open drawer and the inspector.
func _fit_camera(all := false) -> void:
	var vs := get_viewport_rect().size
	var x0 := RAIL_W + 6.0 + (DRAWER_W + 6.0 if drawer != "" else 0.0)
	var x1 := vs.x - 8.0
	var y1 := vs.y - TRAY_H - 8.0
	if _ins_open():
		if tall:
			y1 -= inspector.get_combined_minimum_size().y + 6.0
		else:
			x1 -= INS_W + 6.0
	field.view_rect = Rect2(Vector2(x0, TOP_H + 4.0), Vector2(maxf(200.0, x1 - x0), maxf(120.0, y1 - TOP_H - 4.0)))
	field.fit_plan_camera(all)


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
	_layout()
	get_viewport().size_changed.connect(_on_resize)


func _on_resize() -> void:
	_resize_t = 0.15  # settle, then lay out again


## Lay the planning screen out for the current viewport. Rebuilt on resize.
func _layout() -> void:
	var vs := get_viewport_rect().size
	compact = vs.y < 600.0
	tall = vs.y > vs.x * 1.05
	TOP_H = 40.0 if compact else 46.0
	CARD_U = 0.8 if compact else 0.92
	TRAY_H = UnitCard.size_for(CARD_U).y + (44.0 if compact else 50.0)
	RAIL_W = 50.0 if compact else 58.0
	DRAWER_W = 250.0 if compact else clampf(vs.x * 0.22, 270.0, 340.0)
	INS_W = 280.0 if compact else clampf(vs.x * 0.24, 300.0, 350.0)
	if tall:
		DRAWER_W = minf(vs.x - RAIL_W - 16.0, 420.0)
	if ui_root:
		ui_root.queue_free()
	pip_rects.clear()
	rail_btns.clear()
	drawer_sections.clear()
	filter_btns.clear()
	cat_btns.clear()
	cards.clear()
	_free_kicker()
	ins.clear()
	_ins_key = ""
	ui_root = Control.new()
	ui_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	UIKit.region(ui_root, "plan")  # planning between waves: Slate & Parchment
	ui.add_child(ui_root)
	_build_top()
	_build_rail()
	_build_drawer()
	_build_tray()
	_build_inspector()  # (over the tray: on a wide screen the tray makes room for it, see _refresh)
	pack_stack = PackStack.new().setup(run, clampf(vs.y * 0.17, 64.0, 124.0))
	pack_stack.open_at.connect(_open_pack_at)
	pack_stack.visible = false
	ui_root.add_child(pack_stack)
	# the hover tooltip, the floating toast and the drag ghost sit above everything
	tip = PanelContainer.new()
	tip.add_theme_stylebox_override("panel", UIKit.sbt("panel_dark", 5, Vector4(10, 8, 10, 8)))
	tip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tip.visible = false
	tip_lbl = _rich(13 if compact else 14, 230.0)
	tip.add_child(tip_lbl)
	ui_root.add_child(tip)
	toast_lbl = UIKit.scene(UIKit.label("", 16 if compact else 18, UIKit.base("INK"), HORIZONTAL_ALIGNMENT_CENTER))  # over the field
	toast_lbl.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	toast_lbl.offset_top = -TRAY_H - 40.0
	toast_lbl.offset_bottom = -TRAY_H - 10.0
	toast_lbl.modulate.a = 0.0
	toast_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui_root.add_child(toast_lbl)
	_apply_panels()


func _rich(fs: int, w: float) -> RichTextLabel:
	var r := RichTextLabel.new()
	r.bbcode_enabled = true
	r.fit_content = true
	r.scroll_active = false
	r.custom_minimum_size = Vector2(w, 0)
	r.add_theme_font_override("normal_font", UIKit.font("body"))
	r.add_theme_font_override("bold_font", UIKit.font("bold"))
	r.add_theme_font_size_override("normal_font_size", fs)
	r.add_theme_font_size_override("bold_font_size", fs)
	r.add_theme_color_override("default_color", UIKit.INK)
	r.add_theme_color_override("font_outline_color", UIKit.OUTLINE)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


## The slim HUD: the wave and its pips, the region; cash, army, next wave's pay; the next enemy (opens the intel); Fit, Menu.
func _build_top() -> void:
	var fs := 15 if compact else 17
	var bar := PanelContainer.new()
	bar.add_theme_stylebox_override("panel", UIKit.sbt("panel_dark", 5, Vector4(10, 3, 8, 3)))
	bar.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	bar.offset_bottom = TOP_H
	bar.mouse_filter = Control.MOUSE_FILTER_STOP
	ui_root.add_child(bar)
	var bh := HBoxContainer.new()
	bh.add_theme_constant_override("separation", 8 if compact else 12)
	bar.add_child(bh)
	var wv := VBoxContainer.new()
	wv.add_theme_constant_override("separation", -2)
	wv.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	bh.add_child(wv)
	wave_lbl = UIKit.label("", 17 if compact else 19, UIKit.GOLD)
	wave_lbl.add_theme_font_override("font", UIKit.font("title"))
	wv.add_child(wave_lbl)
	var pips := HBoxContainer.new()
	pips.add_theme_constant_override("separation", 1)
	wv.add_child(pips)
	for k in 10:
		var pr := UIKit.tex_rect(UIKit.tex(UIKit.ui_path("pip_off")), 0.75 if compact else 1.0)
		pips.add_child(pr)
		pip_rects.append(pr)
	hud["leg"] = UIKit.label("", 13, UIKit.DIM)
	hud["leg"].size_flags_vertical = Control.SIZE_SHRINK_CENTER
	hud["leg"].visible = not compact and not tall
	bh.add_child(hud["leg"])
	hud["gold"] = UIKit.chip("gold", "", fs + 1, UIKit.GOLD)
	hud["gold"].size_flags_vertical = Control.SIZE_SHRINK_CENTER
	bh.add_child(hud["gold"])
	hud["army"] = UIKit.chip("crown", "", fs)
	hud["army"].size_flags_vertical = Control.SIZE_SHRINK_CENTER
	bh.add_child(hud["army"])
	hud["income"] = UIKit.label("", 13, UIKit.DIM)
	hud["income"].size_flags_vertical = Control.SIZE_SHRINK_CENTER
	hud["income"].visible = not compact
	bh.add_child(hud["income"])
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bh.add_child(sp)
	# the next enemy, in a word: tap for the intel
	var eb := UIKit.button("", func(): _toggle_panel("enemy"), 14 if compact else 15, Vector2(0, TOP_H - 10.0))
	eb.name = "EnemyChip"
	eb.alignment = HORIZONTAL_ALIGNMENT_LEFT
	eb.icon = UIKit.icon("skull")
	eb.clip_text = true
	eb.custom_minimum_size.x = 190.0 if compact else 250.0
	eb.visible = not tall
	UIKit.style(eb, "tab")
	hud["enemy_chip"] = eb
	bh.add_child(eb)
	var fb := UIKit.button("Fit", _fit_all, 15, Vector2(48 if compact else 54, TOP_H - 10.0))
	fb.name = "Fit"
	fb.tooltip_text = "Frame the whole battlefield"
	bh.add_child(fb)
	var mb := UIKit.button("Menu", _menu, 15, Vector2(62 if compact else 70, TOP_H - 10.0))
	mb.name = "Menu"
	bh.add_child(mb)


## The rail on the left: one button per info drawer.
func _build_rail() -> void:
	var rail := VBoxContainer.new()
	rail.name = "Rail"
	rail.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
	rail.position = Vector2(4, TOP_H + 6.0)
	rail.add_theme_constant_override("separation", 4)
	ui_root.add_child(rail)
	var bh := 46.0 if compact else 54.0
	for it in [["enemy", "Enemy", "skull"], ["styles", "Army", "star"]]:
		var key: String = it[0]
		var tb := UIKit.button("", func(): _toggle_panel(key), 11, Vector2(RAIL_W - 6.0, bh))
		tb.name = "Tab_" + key
		tb.tooltip_text = {"enemy": "Enemy intel: the next wave", "styles": "Your army: set bonuses, cash and spoils"}[key]
		var tv := VBoxContainer.new()
		tv.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		tv.alignment = BoxContainer.ALIGNMENT_CENTER
		tv.add_theme_constant_override("separation", 0)
		tv.mouse_filter = Control.MOUSE_FILTER_IGNORE
		tb.add_child(tv)
		var ic := UIKit.tex_rect(UIKit.icon(str(it[2])), 1.5 if compact else 2.0)
		ic.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		tv.add_child(ic)
		var tl := UIKit.label(str(it[1]), 10 if compact else 11, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
		tl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		tv.add_child(tl)
		rail.add_child(tb)
		rail_btns[key] = tb


## The info drawer: Enemy intel or your Army (styles, cash, spoils), one at a time.
func _build_drawer() -> void:
	var fs := 14 if compact else 16
	var p := UIKit.framed("main", 8)
	p.name = "Drawer"
	p.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
	p.offset_left = RAIL_W + 2.0
	p.offset_right = RAIL_W + 2.0 + DRAWER_W
	p.offset_top = TOP_H + 4.0
	p.offset_bottom = -TRAY_H - 4.0
	p.mouse_filter = Control.MOUSE_FILTER_STOP
	ui_root.add_child(p)
	drawer_panel = p
	hud["left"] = p
	var sc := ScrollContainer.new()
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	p.add_child(sc)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	box.custom_minimum_size = Vector2(DRAWER_W - 30.0, 0)
	sc.add_child(box)
	var inner := DRAWER_W - 34.0
	# ---- Enemy intel
	var nv := VBoxContainer.new()
	nv.name = "EnemyPanel"
	nv.add_theme_constant_override("separation", 6)
	box.add_child(nv)
	drawer_sections["enemy"] = nv
	foe_kicker = UIKit.label("NEXT WAVE", 13, UIKit.DIM)
	nv.add_child(foe_kicker)
	var nh := HBoxContainer.new()
	nh.add_theme_constant_override("separation", 8)
	nv.add_child(nh)
	var pf := PanelContainer.new()
	pf.add_theme_stylebox_override("panel", UIKit.sbt("inset_light", 3, Vector4(4, 4, 4, 4)))
	nh.add_child(pf)
	foe_art = TextureRect.new()
	foe_art.custom_minimum_size = Vector2(52, 52) if compact else Vector2(64, 64)
	foe_art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	foe_art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	foe_art.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	pf.add_child(foe_art)
	foe_name = UIKit.label("", 17 if compact else 19, UIKit.GOLD)
	foe_name.add_theme_font_override("font", UIKit.font("title"))
	foe_name.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	foe_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	foe_name.custom_minimum_size = Vector2(inner - 80, 0)
	nh.add_child(foe_name)
	foe_sub = UIKit.label("", 13, UIKit.DIM)
	foe_sub.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	foe_sub.custom_minimum_size = Vector2(inner, 0)
	nv.add_child(foe_sub)
	var fr := HBoxContainer.new()
	fr.add_theme_constant_override("separation", 4)
	nv.add_child(fr)
	hud["foes"] = UIKit.chip("skull", "", 13)
	fr.add_child(hud["foes"])
	hud["lanes"] = UIKit.chip("danger", "", 13)
	fr.add_child(hud["lanes"])
	# [recon hook] the threat cards (scripts/deck/recon.gd)
	threat_box = VBoxContainer.new()
	threat_box.name = "Threats"
	threat_box.add_theme_constant_override("separation", 4)
	nv.add_child(threat_box)
	foe_mech = _rich(fs - 1, inner)
	nv.add_child(foe_mech)
	boss_box = PanelContainer.new()
	boss_box.add_theme_stylebox_override("panel", UIKit.sbt("inset_dark", 3, Vector4(10, 6, 10, 8), Color(1.0, 0.78, 0.72)))
	nv.add_child(boss_box)
	boss_lbl = UIKit.label("", fs - 1, UIKit.RED)
	boss_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	boss_lbl.custom_minimum_size = Vector2(inner - 24, 0)
	boss_box.add_child(boss_lbl)
	var wmb := UIKit.button("World map", func(): _open_globe(false), 15, Vector2(inner, 40))
	wmb.name = "WorldMap"
	nv.add_child(wmb)
	# ---- Styles: set progress, and next wave's cash
	var ssec := VBoxContainer.new()
	ssec.add_theme_constant_override("separation", 6)
	box.add_child(ssec)
	drawer_sections["styles"] = ssec
	ssec.add_child(UIKit.label("STYLES ON THE FIELD", 13, UIKit.DIM))  # (the Army drawer)
	styles_box = VBoxContainer.new()
	styles_box.add_theme_constant_override("separation", 4)
	ssec.add_child(styles_box)
	ssec.add_child(UIKit.divider())
	army_lbl = _rich(fs - 1, inner)
	ssec.add_child(army_lbl)
	ssec.add_child(_hint("Field 2, 4 or 5+ different units of one style for its set bonus (copies count once). Unspent cash earns interest.", inner))


## The unit inspector: the selected company as a big trading card (art, name, stats, ability and synergy, big enough
## to read on a phone held sideways), with its actions floating underneath. A tap on the art shows the card itself full
## screen, finish and all.
func _build_inspector() -> void:
	var vs := get_viewport_rect().size
	var fs := 13 if compact else 15
	var p := PanelContainer.new()
	p.name = "Inspector"
	p.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	# the room it gets: the right edge from the top bar to the bottom (the tray shifts left of it); a bottom sheet on a
	# tall screen
	var w := INS_W
	var ht := vs.y - TOP_H - 8.0
	if tall:
		w = vs.x - RAIL_W - 6.0
		ht = minf(vs.y * 0.56, vs.y - TOP_H - TRAY_H - 12.0)
		p.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
		p.offset_left = RAIL_W + 2.0
		p.offset_right = -4.0
		p.offset_bottom = -TRAY_H - 4.0
		p.grow_vertical = Control.GROW_DIRECTION_BEGIN
	else:
		p.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
		p.offset_left = -w - 4.0
		p.offset_right = -4.0
		p.offset_top = TOP_H + 4.0
		p.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	ui_root.add_child(p)
	inspector = p
	var outer := VBoxContainer.new()
	outer.add_theme_constant_override("separation", 6)
	p.add_child(outer)
	var row_h := 46.0 if compact else 52.0
	# the card: its rarity frame round everything
	var card := PanelContainer.new()
	card.name = "InspectorCard"
	card.mouse_filter = Control.MOUSE_FILTER_STOP
	card.custom_minimum_size = Vector2(w, ht - row_h - 6.0)
	outer.add_child(card)
	ins["card"] = card
	ins["ht"] = ht
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 3 if compact else 5)
	card.add_child(v)
	var cw := w - 20.0
	# the head: the name and the close button, then where it stands and what kind it is
	var top := HBoxContainer.new()
	v.add_child(top)
	var nm := UIKit.label("", 19 if compact else 23, UIKit.GOLD)
	nm.add_theme_font_override("font", UIKit.font("title"))
	nm.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	nm.custom_minimum_size = Vector2(cw - 36.0, 0)
	nm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(nm)
	ins["name"] = nm
	var xb := UIKit.button("X", _deselect, 13, Vector2(30, 26))
	xb.name = "CloseSel"
	xb.tooltip_text = "Close (Esc)"
	xb.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	top.add_child(xb)
	hud["close_sel"] = xb
	var kind := HFlowContainer.new()
	kind.add_theme_constant_override("h_separation", 5)
	kind.add_theme_constant_override("v_separation", 0)
	kind.custom_minimum_size = Vector2(cw, 0)
	v.add_child(kind)
	ins["kind"] = kind
	var kick := UIKit.label("COMPANY", 11 if compact else 12, UIKit.DIM)
	ins["kicker"] = kick
	# the art (a tap shows the whole card full screen)
	var pw := PanelContainer.new()
	pw.name = "PortraitFrame"
	pw.custom_minimum_size = Vector2(cw, clampf((ht - row_h) * (0.24 if compact else 0.33), 64.0, 230.0))
	pw.mouse_filter = Control.MOUSE_FILTER_STOP
	pw.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	pw.tooltip_text = "Show the card full size"
	pw.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			_open_card_zoom()
			pw.accept_event())
	v.add_child(pw)
	ins["frame"] = pw
	var well := Control.new()
	well.clip_contents = true
	well.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pw.add_child(well)
	ins["well"] = well
	# the numbers on the card: troops and how it fights, then the four stats
	var tr := UIKit.label("", 13 if compact else 17, UIKit.INK)
	tr.add_theme_font_override("font", UIKit.font("bold"))
	v.add_child(tr)
	ins["troops"] = tr
	var sg := GridContainer.new()
	sg.columns = 4
	sg.add_theme_constant_override("h_separation", 3)
	sg.add_theme_constant_override("v_separation", 3)
	v.add_child(sg)
	ins["stats"] = sg
	# the card's words: ability, synergy and what boosts it now; they scroll if they run long
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(scroll)
	ins["scroll"] = scroll
	var bl := _rich(fs - 1 if compact else fs - 1, cw - 8.0)
	scroll.add_child(bl)
	ins["buffs"] = bl
	var where := UIKit.label("", 11, UIKit.DIM)
	where.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	where.custom_minimum_size = Vector2(cw, 0)
	where.visible = not compact and not tall
	v.add_child(where)
	ins["where"] = where
	# the actions, floating under the card: Lead, Move (or Place), Bench (or Slot it), Split, Retrain, Sell
	var row := HBoxContainer.new()
	row.name = "InspectorActions"
	row.add_theme_constant_override("separation", 4)
	outer.add_child(row)
	ins["row"] = row
	for it in [["Lead", "crown", _toggle_retinue, "good"], ["Move", "charge", _toggle_move, "primary"], ["Bench", "retreat", _bench_or_deploy, "normal"], ["Split", "extract", _split_selected, "normal"],
			["Retrain", "star", _retrain_selected, "normal"], ["Sell", "gold", _sell_selected, "seal"]]:
		var b := UIKit.button(str(it[0]), it[2], 12 if compact else 13, Vector2(0, row_h))
		b.name = str(it[0])
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.icon = UIKit.icon(str(it[1]))
		b.expand_icon = false
		b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
		b.clip_text = true
		b.add_theme_constant_override("h_separation", 0)
		if str(it[3]) != "normal":
			UIKit.style(b, str(it[3]))
		_slim(b)
		row.add_child(b)
		ins[str(it[0])] = b
	ins["Lead"].tooltip_text = "The general leads this company into battle (his retinue)"
	ins["Split"].tooltip_text = "Split the company in two, to field in two slots"
	ins["Retrain"].tooltip_text = "Retrain the battalion one step along its upgrade line, for gold (once per wave)"
	var hint := UIKit.label("", 11, UIKit.DIM)
	hint.visible = false
	outer.add_child(hint)
	ins["hint"] = hint


## The army tray: your companies as cards (the bench, or everyone), and the actions always in reach.
func _build_tray() -> void:
	var tray := PanelContainer.new()
	tray.name = "Tray"
	tray.add_theme_stylebox_override("panel", UIKit.sbt("panel_dark", 5, Vector4(10, 6, 8, 6)))
	tray.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	tray.offset_top = -TRAY_H
	tray.grow_vertical = Control.GROW_DIRECTION_BEGIN
	tray.mouse_filter = Control.MOUSE_FILTER_STOP
	ui_root.add_child(tray)
	tray_panel = tray
	var th := HBoxContainer.new()
	th.add_theme_constant_override("separation", 8)
	tray.add_child(th)
	var col := VBoxContainer.new()
	col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	col.add_theme_constant_override("separation", 0)
	th.add_child(col)
	var hd := HBoxContainer.new()
	hd.add_theme_constant_override("separation", 6)
	col.add_child(hd)
	var al := UIKit.label("ARMY", 14 if compact else 16, UIKit.GOLD)
	al.add_theme_font_override("font", UIKit.font("title"))
	al.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	hd.add_child(al)
	for f in [["bench", "To place"], ["all", "Everyone"]]:
		var key: String = f[0]
		var b := UIKit.button(str(f[1]), func(): tray_filter = key; _refresh(), 12 if compact else 13, Vector2(0, 24 if compact else 26))
		b.name = "Filter_" + key
		hd.add_child(b)
		filter_btns[key] = b
	# the category tabs: All, then each category the tray holds (built by _refresh_tray, fitted by _fit_cat_tabs)
	var bar := ColorRect.new()
	bar.name = "CatBar"
	bar.color = Color(UIKit.DIM, 0.35)
	bar.custom_minimum_size = Vector2(1, 18)
	bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hd.add_child(bar)
	cat_scroll = ScrollContainer.new()
	cat_scroll.name = "CatTabs"
	cat_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	cat_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	cat_scroll.custom_minimum_size = Vector2(0, 24 if compact else 26)
	cat_scroll.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	hd.add_child(cat_scroll)
	cat_row = HBoxContainer.new()
	cat_row.add_theme_constant_override("separation", 4)
	cat_scroll.add_child(cat_row)
	var hint := UIKit.label("", 12, UIKit.DIM)
	hint.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hint.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	hint.clip_text = true
	hint.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	hd.add_child(hint)
	hud["tray_hint"] = hint
	tray_scroll = ScrollContainer.new()
	tray_scroll.name = "TrayScroll"
	tray_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	tray_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	tray_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	tray_scroll.custom_minimum_size = Vector2(0, UnitCard.size_for(CARD_U).y + 12.0)
	col.add_child(tray_scroll)
	var mc := MarginContainer.new()
	mc.add_theme_constant_override("margin_top", 10)
	mc.add_theme_constant_override("margin_left", 2)
	tray_scroll.add_child(mc)
	tray_box = HBoxContainer.new()
	tray_box.add_theme_constant_override("separation", 12 if compact else 16)  # (between the category groups)
	mc.add_child(tray_box)
	# the actions: Boosters and the Shop stacked, then START WAVE
	var acts := VBoxContainer.new()
	acts.add_theme_constant_override("separation", 6)
	acts.alignment = BoxContainer.ALIGNMENT_CENTER
	th.add_child(acts)
	var aw := 118.0 if compact else 150.0
	var ah := (TRAY_H - 26.0) / 2.0
	btn_pack = UIKit.button("Open all", _open_all, 14 if compact else 16, Vector2(aw, ah))
	btn_pack.name = "Booster"
	btn_pack.icon = UIKit.icon("pack")
	acts.add_child(btn_pack)
	btn_shop = UIKit.button("Shop", _open_shop, 14 if compact else 16, Vector2(aw, ah))
	btn_shop.name = "Shop"
	btn_shop.icon = UIKit.icon("bag")
	acts.add_child(btn_shop)
	btn_start = UIKit.style(UIKit.button("START\nWAVE", _start_wave, 22 if compact else 28, Vector2(124 if compact else 172, TRAY_H - 14.0)), "cta")
	btn_start.name = "StartWave"
	btn_start.clip_text = true
	btn_start.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	th.add_child(btn_start)


## Select a company: the inspector opens to show it.
func _select(sid: int) -> void:
	if sid == selected and _ins_open():
		return
	var was := _ins_open()
	selected = sid
	# a card still to place is picked up at once: the next slot tapped takes it; a placed card is only inspected
	move_sid = sid if run.state == "plan" and not run.stack(sid).is_empty() and run.board.tile_of(sid) == Vector2i(-1, -1) else -1
	king_sel = false
	Sound.sfx("click", -8.0, 0.03, 1.15)
	_refresh()
	if was != _ins_open():
		_fit_camera()
	if cards.has(sid):
		(cards[sid] as UnitCard).pop()
	_punch_inspector()


func _deselect() -> void:
	_close_card_zoom()
	selected = -1
	move_sid = -1
	king_sel = false
	_refresh()
	_fit_camera()


## The selected company's card full screen, as big as the screen allows (a phone held sideways gets it at about 4x).
## A tap anywhere, or Esc, closes it.
func _open_card_zoom() -> void:
	var s := run.stack(selected)
	if s.is_empty() or ui_root.has_node("CardZoom"):
		return
	var z := Control.new()
	z.name = "CardZoom"
	z.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	z.mouse_filter = Control.MOUSE_FILTER_STOP
	z.gui_input.connect(func(e: InputEvent) -> void:
		if (e is InputEventMouseButton or e is InputEventScreenTouch) and e.pressed:
			_close_card_zoom()
			z.accept_event())
	var dim := ColorRect.new()
	dim.color = Color(0.02, 0.02, 0.03, 0.86)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	z.add_child(dim)
	var vs := get_viewport_rect().size
	var k := maxf(1.0, minf((vs.y - 52.0) / 84.0, (vs.x - 32.0) / 60.0))
	var cv := DeckCardView.new().set_stack(s).setup(s["card"], k, true)
	cv.name = "ZoomCard"
	cv.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cv.position = ((vs - cv.size) * 0.5 - Vector2(0, 12)).round()
	z.add_child(cv)
	if Card3DView.available():
		# the card in 3D (Card3D): it turns toward the pointer, its finish and edge catching the light
		var k3 := minf(k, (vs.y - 52.0) / (84.0 * Card3DView.MARGIN))
		var c3 := Card3DView.new().setup(s["card"], Rect2(cv.position + cv.size / 2.0 - Vector2(30, 42) * k3, Vector2(60, 84) * k3), s)
		c3.name = "ZoomCard3D"
		z.add_child(c3)
		cv.visible = false
	else:
		cv.set_lenticular(true)  # the flat card's lenticular print (web, Card3D off): it follows the pointer or the phone
	var hint := UIKit.label("Tap anywhere to close", 12, UIKit.DIM)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	hint.offset_top = -22.0
	hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	z.add_child(hint)
	ui_root.add_child(z)


func _close_card_zoom() -> bool:
	var z := ui_root.get_node_or_null("CardZoom") if ui_root else null
	if z == null:
		return false
	z.queue_free()
	ui_root.remove_child(z)
	return true


func _ins_open() -> bool:
	return inspector != null and selected >= 0 and not run.stack(selected).is_empty()


func _hint(t: String, w := 0.0) -> Label:
	var l := UIKit.label(t, 12, UIKit.DIM)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(w if w > 0.0 else DRAWER_W - 34.0, 0)
	return l


## Open or close one of the info drawers (one at a time). "company" (the old Unit tab) shows the selection.
func _toggle_panel(key: String) -> void:
	if key == "company":
		if selected < 0 and not run.stacks.is_empty():
			_select(int(run.stacks[0]["sid"]))
		return
	drawer = "" if drawer == key else key
	_apply_panels()
	_fit_camera()


func _apply_panels() -> void:
	if drawer_panel:
		drawer_panel.visible = drawer != ""
	for k in drawer_sections:
		(drawer_sections[k] as Control).visible = k == drawer
	for k in rail_btns:
		UIKit.style(rail_btns[k], "tab_on" if k == drawer else "tab")
	if hud.has("enemy_chip"):
		UIKit.style(hud["enemy_chip"], "tab_on" if drawer == "enemy" else "tab")
	if inspector:
		inspector.visible = _ins_open()
		_fit_tray.call_deferred()
		if tall and inspector.visible and drawer != "":
			# one sheet at a time on a tall screen
			drawer_panel.visible = false


## The inspector stands the full height of the right edge: the tray (and its actions) shift left of it. Deferred, once
## the tray's new cards are laid out, and its height set again (a stale minimum while they were built can stretch it).
func _fit_tray() -> void:
	_fit_cat_tabs()
	if tray_panel == null or not is_instance_valid(tray_panel) or tall:
		return
	tray_panel.offset_right = -(INS_W + 8.0) if (inspector and inspector.visible) else 0.0
	tray_panel.offset_top = -TRAY_H + 1.0
	tray_panel.offset_top = -TRAY_H


func _fit_all() -> void:
	_fit_camera(true)


func _refresh() -> void:
	UIKit.use("plan")
	DeckCardView.run_age = mini(run.current_age(), DeckRun.AGE_END.size())
	if selected >= 0 and run.stack(selected).is_empty():
		selected = -1
	var W := run.next_wave()
	var F: Dictionary = db.deck_f[W["army"]]
	# a campaign stage with its own art shows its own army, boss and portrait
	var SK := run.skin(run.wave) if W.has("skin") else {}
	var army_nm := str(W.get("army_name", F["variants"][DeckCards.rar_i(W["rarity"])]))
	var boss_nm := run.boss_name(run.wave)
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
		(pip_rects[i] as TextureRect).texture = UIKit.tex(UIKit.ui_path("pip_" + kind))
	UIKit.chip_set(hud["gold"], "$%d" % run.gold)
	UIKit.chip_set(hud["army"], "Army %d" % int(Supply.counts(db, run)["soldiers"]))
	(hud["leg"] as Label).text = Supply.leg_name(db, run.wave).capitalize()
	var inc := run.income()
	(hud["income"] as Label).text = "+$%d next wave" % int(inc["total"])
	var eb: Button = hud["enemy_chip"]
	eb.text = ("BOSS: " if W["boss"] != "" else ("" if compact else "Next: ")) + army_nm
	eb.add_theme_color_override("font_color", UIKit.RED if W["boss"] != "" else UIKit.INK)
	eb.tooltip_text = "%s: %s. Tap for the enemy intel." % [F["mech_name"], F["mech_desc"]]
	# ---- the enemy intel
	var cmd_path := "res://assets/gen/deck/%s_cmd.png" % W["army"]
	if not SK.is_empty():
		var U4: Array = SK["units"]
		cmd_path = str((SK["boss"] as Dictionary)["sprite"]) if (W["boss"] != "" and SK.get("boss") != null) else str(U4[mini(4, U4.size() - 1)]["sprite"])
	elif W["boss"] != "" and str(run.skin(run.wave).get("boss_art", "")) != "":
		cmd_path = str(run.skin(run.wave)["boss_art"])  # the stage leader's own strip (tools/gen_leaders.py)
	elif str(run.skin(run.wave).get("leader_art", "")) != "":
		cmd_path = str(run.skin(run.wave)["leader_art"])  # the army's commander (the Void Marines' Chaplain)
	# the low-poly model (its smooth still, as on the cards): the boss on a boss wave, else the same figure the sprite
	# showed (the stage's strongest troop, or the army's commander), else the strongest troop; the sprite only where
	# there is no model (tests)
	var foe_card := {"src": "commander", "id": W["army"], "u": 0, "r": "legendary"}
	if W.has("skin"):
		foe_card["skin"] = int(W["skin"])
	var troop := foe_card.duplicate()
	troop["src"] = "faction"
	troop["u"] = mini(4, maxi(0, (SK.get("units", []) as Array).size() - 1)) if W.has("skin") else 4
	var foe_key := UnitPortrait.key_for(foe_card, run.wave)
	if foe_key == "" or (W["boss"] == "" and W.has("skin")):
		foe_key = UnitPortrait.key_for(troop, run.wave)
	foe_art.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if UnitPortrait.show_still(foe_art, foe_key):
		pass
	elif ResourceLoader.exists(cmd_path):
		var ct: Texture2D = UIKit.tex(cmd_path)
		var at := AtlasTexture.new()
		at.atlas = ct
		at.region = Rect2(0, 0, ct.get_height(), ct.get_height())
		foe_art.texture = at
	foe_kicker.text = "BOSS WAVE" if W["boss"] != "" else "NEXT WAVE"
	foe_kicker.add_theme_color_override("font_color", UIKit.RED if W["boss"] != "" else UIKit.DIM)
	foe_name.text = army_nm
	foe_name.add_theme_color_override("font_color", UIKit.ink(db.rarity_color(W["rarity"])))
	foe_sub.text = "%s · %s · %s" % [str(W.get("army_name", F["name"])), str(W["rarity"]).capitalize(), boss_nm if W["boss"] != "" else str(F["era"]).capitalize()]
	if not (W.get("mix", []) as Array).is_empty():
		var names: Array = []
		for a in W["mix"]:
			names.append(db.deck_f[a]["name"])
		foe_sub.text = "Endless host: " + ", ".join(names)
	foe_mech.text = "[color=#%s][b]%s.[/b][/color] %s" % [UIKit.hex("GOLD"), F["mech_name"], F["mech_desc"]]
	if str(F.get("story", "")) != "":
		foe_mech.text += "\n[color=#%s]%s[/color]" % [UIKit.hex("DIM"), str(F["story"])]
	# no fog of war: their whole army is in plain view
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
	foe_mech.text += "\n[color=#%s]Their army: %s. Supports: +%d%% ATK/HP.[/color]" % [UIKit.hex("DIM"), ", ".join(parts), int(round((float(EF["bonus"]) - 1.0) * 100))]
	_refresh_threats(W)
	boss_box.visible = W["boss"] != ""
	if W["boss"] == "lane":
		boss_lbl.text = "%s charges down the red lane. Wall it off." % F["commander"]
	elif W["boss"] == "area":
		boss_lbl.text = "%s's barrage pounds the red tiles. Spread out, but keep your auras overlapping." % F["commander"]
	# ---- the Army drawer
	army_lbl.text = _army_text() + "\n" + _supply_text()
	_refresh_styles()
	# ---- the actions
	btn_pack.text = ("Open all (%d)" % run.pending.size() if run.pending.size() > 1 else "Open pack") if not run.pending.is_empty() else "No packs"
	btn_pack.disabled = run.pending.is_empty() or run.state != "plan"
	if not run.pending.is_empty():
		UIKit.style(btn_pack, "good")
	else:
		UIKit.style(btn_pack, "normal")
	var on_sale := 0
	for e in run.shop:
		if not bool(e["sold"]):
			on_sale += 1
	btn_shop.text = "Shop (%d)" % on_sale
	btn_shop.disabled = run.state != "plan"
	btn_start.disabled = run.state != "plan" or not run.pack.is_empty()
	_refresh_tray()
	_refresh_inspector()
	_apply_panels()


## Each style on the field: its emblem, its count against the next threshold (2/4/6) and the tiers it has reached.
func _refresh_styles() -> void:
	UIKit.clear(styles_box)
	var S_all := run.sets()
	if S_all.is_empty():
		styles_box.add_child(_hint("No styles on the field yet.", DRAWER_W - 34.0))
	for S in S_all:
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 6)
		styles_box.add_child(h)
		var ep := "res://assets/gen/ui/deck/style_%s.png" % str(S["style"])
		if ResourceLoader.exists(ep):
			var e := UIKit.tex_rect(UIKit.tex(ep), 1.0)
			e.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			h.add_child(e)
		var on := int(S["tier"]) > 0
		var nl := UIKit.label(str(S["name"]), 15, UIKit.GOLD if on else UIKit.INK)
		nl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(nl)
		var pips := HBoxContainer.new()
		pips.add_theme_constant_override("separation", 2)
		pips.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(pips)
		for k in 6:
			var c := ColorRect.new()
			c.custom_minimum_size = Vector2(7, 10) if (k + 1) % 2 != 0 else Vector2(7, 14)
			c.size_flags_vertical = Control.SIZE_SHRINK_END
			c.color = UIKit.GOLD if k < int(S["n"]) else Color(UIKit.INK, 0.2)
			pips.add_child(c)
		var nx := UIKit.label(("%d" % int(S["n"])) + (("/%d" % int(S["next"])) if int(S["next"]) > 0 else " max"), 13, UIKit.DIM)
		h.add_child(nx)


const TRAY_CATS := ["brawler", "reach", "ranged", "support", "economy", "elite"]


## The held cards grouped by type: category (melee, reach, ranged, support, economy), then class, then the
## strongest first; the original order breaks ties, so the tray never shuffles between refreshes.
func _tray_order() -> Array:
	var keyed: Array = []
	var i := 0
	for st in run.stacks:
		var c: Dictionary = st["card"]
		var ci := TRAY_CATS.find(DeckCards.cat(run.db, c))
		var cls := str(run.db.deck_rec["units"].get(c.get("id", ""), {}).get("cls_name", ""))
		keyed.append([ci if ci >= 0 else TRAY_CATS.size(), cls, -DeckCards.stack_power(run.db, st), i, st])
		i += 1
	keyed.sort_custom(func(a, b):
		for k in 4:
			if a[k] != b[k]:
				return a[k] < b[k]
		return false)
	return keyed.map(func(e): return e[4])


## A category's player-facing name (the cards' own word for it: Melee, Reach, Ranged, Support, Economy; Elite).
func _cat_name(cat: String) -> String:
	return str(db.deck_rec["cat_names"].get(cat, cat.capitalize()))


## The tray's cards: the bench (or everyone), grouped by category behind a tab-like spine each (its icon, count and
## name; tapping it shows that group alone), with the selected one ringed. The tabs over the tray pick a group too.
func _refresh_tray() -> void:
	UIKit.clear(tray_box)
	cards.clear()
	var ret := run.retinue_sid()
	var n_bench := 0
	var groups := {}  # category -> the stacks the tray shows (in the tray's order)
	for st in _tray_order():
		var dep := run.board.tile_of(int(st["sid"])) != Vector2i(-1, -1)
		if not dep:
			n_bench += 1
		if dep and tray_filter == "bench":
			continue
		var cat := DeckCards.cat(run.db, st["card"])
		if not cat in TRAY_CATS:
			cat = "elite"  # (an unknown kind goes last, as _tray_order puts it)
		if not groups.has(cat):
			groups[cat] = []
		groups[cat].append(st)
	if tray_cat != "all" and not groups.has(tray_cat):
		tray_cat = "all"  # that group is all placed (or gone): show the rest
	var shown := 0
	for cat in TRAY_CATS:
		if not groups.has(cat) or (tray_cat != "all" and cat != tray_cat):
			continue
		var g := HBoxContainer.new()
		g.name = "Group_" + cat
		g.add_theme_constant_override("separation", 6 if compact else 8)
		tray_box.add_child(g)
		g.add_child(_cat_spine(cat, groups[cat].size()))
		for st in groups[cat]:
			var sid := int(st["sid"])
			var dep := run.board.tile_of(sid) != Vector2i(-1, -1)
			var cv := UnitCard.new().setup(st, CARD_U, run.sell_value(sid), dep, dep and sid == ret)
			cv.name = "Card_%d" % sid
			cv.set_picked(sid == selected)
			cv.tapped.connect(_card_tapped.bind(sid))
			cv.drag_started.connect(_begin_drag.bind(sid, "tray"))
			cv.hovered.connect(func(on: bool): _tip_card = sid if on else (-1 if _tip_card == sid else _tip_card))
			g.add_child(cv)
			cards[sid] = cv
			shown += 1
	if shown == 0:
		var e := PanelContainer.new()
		e.add_theme_stylebox_override("panel", UnitCard.frame_box("slot", 6.0, 10.0))
		e.custom_minimum_size = Vector2(UnitCard.size_for(CARD_U).x * 2.6, UnitCard.size_for(CARD_U).y)
		var l := UIKit.label("Every card is placed.\nDrag one here to bench it.", 13, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		e.add_child(l)
		tray_box.add_child(e)
	_refresh_cat_tabs(groups)
	(filter_btns["bench"] as Button).text = ("%d to place" % n_bench) if n_bench > 0 else "To place"
	(filter_btns["all"] as Button).text = "Everyone %d" % run.stacks.size()
	for k in filter_btns:
		UIKit.style(filter_btns[k], "tab_on" if k == tray_filter else "tab")
	if n_bench > 0:
		(filter_btns["bench"] as Button).add_theme_color_override("font_color", UIKit.GOLD)  # unplaced cards: hard to miss
	else:
		(filter_btns["bench"] as Button).remove_theme_color_override("font_color")
	var hint := ""
	if n_bench > 0 and not _any_free_slot():
		hint = "Every slot is taken: seal the box to open the next, or swap a card in."
	elif move_sid >= 0 and run.board.tile_of(move_sid) == Vector2i(-1, -1):
		hint = "Tap a glowing slot to place it (or drag it there). Empty ground cancels."
	elif move_sid >= 0:
		hint = "Tap a slot to move it, or another card to swap. Empty ground cancels."
	elif selected >= 0:
		hint = "Drag it or press Move to move it; tap another card to inspect it."
	elif n_bench > 0:
		hint = "%d card%s to place: tap one, then a glowing slot (or drag it)." % [n_bench, "" if n_bench == 1 else "s"]
	else:
		hint = "Drag a company on the field to move it; tap one to inspect it."
	(hud["tray_hint"] as Label).text = hint if not compact else ""
	UnitPortrait.warm(run.stacks.map(func(s): return s["card"]))


## The category tabs over the tray: All, then each group the tray holds with its count (icon and count alone on a
## short screen, the name in the tooltip). Hidden while the tray holds one group or none.
func _refresh_cat_tabs(groups: Dictionary) -> void:
	UIKit.clear(cat_row)
	cat_btns.clear()
	var fs := 12 if compact else 13
	var h := 24.0 if compact else 26.0
	var total := 0
	for k in groups:
		total += groups[k].size()
	var keys: Array = ["all"]
	for cat in TRAY_CATS:
		if groups.has(cat):
			keys.append(cat)
	for key in keys:
		var k: String = key
		var n := total if k == "all" else int(groups[k].size())
		var txt := ("All %d" % n) if k == "all" else (("%d" % n) if compact else "%s %d" % [_cat_name(k), n])
		var b := UIKit.button(txt, func(): _pick_cat(k), fs, Vector2(0 if k == "all" or not compact else 40, h))
		b.name = "Cat_" + k
		if k != "all":
			b.icon = UIKit.tex(BattlePlanner.CAT_ICON % k)
			b.add_theme_constant_override("icon_max_width", 18)
			b.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
			b.add_theme_constant_override("h_separation", 4)
			b.tooltip_text = "%s: %d card%s. Show only these." % [_cat_name(k), n, "" if n == 1 else "s"]
		else:
			b.tooltip_text = "Show every category"
		UIKit.style(b, "tab_on" if k == tray_cat else "tab")
		cat_row.add_child(b)
		cat_btns[k] = b
	var many := keys.size() > 2  # (one group: the tabs would only repeat it)
	cat_scroll.visible = many
	(cat_scroll.get_parent().get_node("CatBar") as Control).visible = many
	_fit_cat_tabs()


## A category tab or spine was tapped: show that group alone (tapped again: every group).
func _pick_cat(cat: String) -> void:
	tray_cat = "all" if cat == tray_cat else cat
	tray_scroll.scroll_horizontal = 0
	_refresh_tray()


## The spine at the head of a category's group in the tray: a narrow tab in the category's colour with its icon,
## count and name (reading upwards). Tapping it shows that group alone, or every group again.
func _cat_spine(cat: String, n: int) -> Button:
	var sz := UnitCard.size_for(CARD_U)
	var w := 26.0 if compact else 30.0
	var b := UIKit.button("", func(): _pick_cat(cat), 12, Vector2(w, sz.y))
	b.name = "Spine_" + cat
	UIKit.style(b, "flat")  # (drawn below: a tinted tab, lit while its group is the only one shown)
	b.tooltip_text = "%s: %d card%s. Tap to show %s." % [_cat_name(cat), n, "" if n == 1 else "s", "every category" if cat == tray_cat else "only these"]
	b.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var col: Color = DeckField.CAT_COL.get(cat, UIKit.GOLD)
	var nm := _cat_name(cat).to_upper()
	var f := UIKit.font("bold")
	var compact_ := compact
	var on := cat == tray_cat
	b.mouse_entered.connect(b.queue_redraw)
	b.mouse_exited.connect(b.queue_redraw)
	b.draw.connect(func():
		var bw := b.size.x
		var bh := b.size.y
		var lit := on or b.is_hovered()
		b.draw_rect(Rect2(1, 1, bw - 2, bh - 2), Color(col, 0.26 if on else (0.18 if lit else 0.1)))
		b.draw_rect(Rect2(1, 1, bw - 2, bh - 2), UIKit.GOLD if on else Color(col, 0.55 if lit else 0.35), false, 2.0 if on else 1.0)
		b.draw_rect(Rect2(4, 4, bw - 8, 3), col)  # the colour band along the top
		var isz := floorf((bw - 8.0) / 9.0) * 9.0  # (the 9 px icon at a whole scale)
		var ic := UIKit.tex(BattlePlanner.CAT_ICON % cat)
		if ic:
			b.draw_texture_rect(ic, Rect2(Vector2(roundf((bw - isz) / 2.0), 11), Vector2(isz, isz)), false)
		var fs := 13 if compact_ else 15
		var ns := str(n)
		var ny := 11.0 + isz + fs + 1.0
		var nx := roundf((bw - f.get_string_size(ns, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x) / 2.0)
		b.draw_string_outline(f, Vector2(nx, ny), ns, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 4, UIKit.OUTLINE)
		b.draw_string(f, Vector2(nx, ny), ns, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, UIKit.INK)
		# the name, reading upwards, centred in the room under the count
		var tf := 11 if compact_ else 12
		var room := bh - ny - 12.0
		var tw := minf(f.get_string_size(nm, HORIZONTAL_ALIGNMENT_LEFT, -1, tf).x, room)
		b.draw_set_transform(Vector2(roundf(bw / 2.0 + tf * 0.36), roundf(ny + 6.0 + (room + tw) / 2.0)), -PI / 2.0)
		b.draw_string_outline(f, Vector2.ZERO, nm, HORIZONTAL_ALIGNMENT_LEFT, room, tf, 4, UIKit.OUTLINE)
		b.draw_string(f, Vector2.ZERO, nm, HORIZONTAL_ALIGNMENT_LEFT, room, tf, col.lerp(UIKit.INK, 0.35))
		b.draw_set_transform(Vector2.ZERO))
	return b


## The category tabs take the header's room left after ARMY and the bench/everyone tabs (worked out from the tray's
## width, so a tray about to shrink is never held wide), the hint the rest; past that they scroll sideways.
func _fit_cat_tabs() -> void:
	if cat_scroll == null or not is_instance_valid(cat_scroll) or not is_instance_valid(tray_panel):
		return
	var hd := cat_scroll.get_parent() as HBoxContainer
	var W := get_viewport_rect().size.x
	if not tall and inspector and inspector.visible:
		W -= INS_W + 8.0
	W -= tray_panel.get_theme_stylebox("panel").get_minimum_size().x
	var col := hd.get_parent() as Control
	var th := col.get_parent() as HBoxContainer
	for ch in th.get_children():
		if ch != col:
			W -= (ch as Control).get_combined_minimum_size().x + th.get_theme_constant("separation")
	var sep := hd.get_theme_constant("separation")
	for ch in hd.get_children():
		if ch != cat_scroll and ch != hud.get("tray_hint") and (ch as Control).visible:
			W -= (ch as Control).get_combined_minimum_size().x + sep
	W -= sep + (0.0 if compact else 90.0)  # (the gap before the hint, and a little room left for it)
	cat_scroll.custom_minimum_size.x = clampf(cat_row.get_combined_minimum_size().x, 0.0, maxf(W, 0.0))


## Is any box slot free (a card from the bench can go there without a swap)?
func _any_free_slot() -> bool:
	for b in run.battalions:
		for t in Battalions.cells_of(run, int(b["id"])):
			if run.board.is_free(t):
				return true
	return false


func _card_tapped(sid: int) -> void:
	if sid == selected:
		_deselect()
	else:
		_select(sid)


## The inspector's contents for the selected company.
func _refresh_inspector() -> void:
	if inspector == null:
		return
	var s := run.stack(selected)
	inspector.visible = not s.is_empty()
	if s.is_empty():
		_ins_key = ""
		return
	var c: Dictionary = s["card"]
	var st := DeckCards.stats(db, c)
	var sq := DeckCards.sim_squad(db, c)
	var r := str(c["r"])
	var rc := db.rarity_color(r)
	# the portrait: rebuilt only when another company is shown
	var key := "%d|%s" % [selected, DeckCards.key(c)]
	if key != _ins_key:
		_ins_key = key
		(ins["card"] as PanelContainer).add_theme_stylebox_override("panel", UnitCard.frame_box("card_" + r, 6.0, 8.0 if compact else 10.0))
		(ins["frame"] as PanelContainer).add_theme_stylebox_override("panel", UIKit.sbt("inset_dark", 3, Vector4(2, 2, 2, 2)))
		var well: Control = ins["well"]
		UIKit.clear(well)
		var bg := ColorRect.new()
		bg.color = Color(0.08, 0.07, 0.07)
		bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
		well.add_child(bg)
		var fsz := (ins["frame"] as Control).custom_minimum_size - Vector2(4, 4)
		var bart := CardFace.art_path(c, "") if CardFinish.honoured(c) else ""
		if bart != "":
			# a card with honours shows its battle-shot art (the tap shows the whole finish card)
			var tr := TextureRect.new()
			tr.texture = UIKit.tex(bart)
			tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
			tr.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
			tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
			well.add_child(tr)
			ins["portrait"] = null
		else:
			var fl := ColorRect.new()
			fl.color = Color(rc, 0.16)
			fl.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
			fl.offset_top = -fsz.y * 0.34
			fl.mouse_filter = Control.MOUSE_FILTER_IGNORE
			well.add_child(fl)
			var pr := PortraitRect.new().setup(c, maxf(1.0, floorf(fsz.y / 72.0)), "attack")
			pr.name = "Portrait"
			pr.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
			well.add_child(pr)
			ins["portrait"] = pr
		# the zoom badge: a magnifier corner telling that a tap shows the card big
		var badge := PanelContainer.new()
		var bs := StyleBoxFlat.new()
		bs.bg_color = Color(0.05, 0.04, 0.04, 0.78)
		bs.set_corner_radius_all(4)
		bs.content_margin_left = 3
		bs.content_margin_right = 3
		badge.add_theme_stylebox_override("panel", bs)
		badge.add_child(UIKit.label("+", 12 if compact else 14, UIKit.GOLD))
		badge.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
		badge.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		badge.grow_vertical = Control.GROW_DIRECTION_BEGIN
		badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
		well.add_child(badge)
	var nm := DeckCards.title(db, c)
	(ins["name"] as Label).text = nm.get_slice(": ", nm.get_slice_count(": ") - 1)
	(ins["name"] as Label).add_theme_color_override("font_color", UIKit.ink(rc.lerp(UIKit.INK, 0.25)))
	var cat := DeckCards.cat(db, c)
	var stl := DeckCards.style(db, c)
	var kind: HFlowContainer = ins["kind"]
	for ch in kind.get_children():
		if ch != ins["kicker"]:
			ch.queue_free()
	if (ins["kicker"] as Node).get_parent() == null:
		kind.add_child(ins["kicker"])
	kind.add_child(UIKit.label(r.capitalize(), 13, UIKit.ink(rc.lightened(0.2))))
	if CardFinish.label(c) != "":
		var tc: Array = CardFinish.data()["tiers"][CardFinish.tier(c)]["col"] if CardFinish.honoured(c) else [200, 155, 40]
		kind.add_child(UIKit.label(CardFinish.label(c), 13, UIKit.ink(Color8(int(tc[0]), int(tc[1]), int(tc[2])).lightened(0.15))))
	if stl != "":
		var ep := "res://assets/gen/ui/deck/style_%s.png" % stl
		if ResourceLoader.exists(ep):
			var e := UIKit.tex_rect(UIKit.tex(ep), 0.5)
			e.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			kind.add_child(e)
		kind.add_child(UIKit.label(str(db.deck_rec["styles"][stl]["name"]), 13, UIKit.INK))
	var ip := "res://assets/gen/ui/cat_%s.png" % cat
	if ResourceLoader.exists(ip):
		var ci := UIKit.tex_rect(UIKit.tex(ip), 1.0)
		ci.custom_minimum_size = Vector2(14, 14)
		ci.size = ci.custom_minimum_size
		ci.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		ci.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		ci.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		kind.add_child(ci)
	kind.add_child(UIKit.label(str(db.deck_rec["cat_names"].get(cat, cat)), 13, UIKit.DIM))
	var tile := run.board.tile_of(selected)
	var placed := tile != Vector2i(-1, -1)
	var R: Dictionary = run.resolve()["stacks"].get(selected, {}) if placed else {}
	var n := int(R.get("troops", s["troops"]))
	(ins["troops"] as Label).text = "Power %d  ·  %d troops  ·  %s" % [DeckCards.stack_power(db, s), n, Tactics.label(db, c)]
	(ins["kicker"] as Label).text = "LEADS THE RETINUE" if (placed and run.retinue_sid() == selected) else ("ON THE FIELD" if placed else "ON THE BENCH")
	(ins["kicker"] as Label).add_theme_color_override("font_color", UIKit.GOLD if placed and run.retinue_sid() == selected else (UIKit.GREEN if placed else UIKit.DIM))
	var wb := run.battalion_of(selected)
	(ins["where"] as Label).text = ("%s, %s row. Drag it, or press Move, to move it." % [str(run.battalion(wb)["name"]), Battalions.row_of(run, selected)] if wb >= 0 else "Beside the General. Drag it, or press Move, to move it.") if placed else "Not placed: tap a glowing slot, or drag it there."
	# the stats: what each soldier brings (with the tally's boosts when it stands on the board)
	var sg: GridContainer = ins["stats"]
	UIKit.clear(sg)
	var P := DeckCardView.stat_pips(st, sq)
	var atk0 := float(st["dmg"])
	var hp0 := float(st["hp"])
	sg.add_child(_stat_cell("sword", "ATK", atk0, float(R.get("atk", atk0)), float(P["atk"]), Color(1.0, 0.62, 0.5)))
	sg.add_child(_stat_cell("heart", "HP", hp0, float(R.get("hp", hp0)), float(P["hp"]), Color(0.55, 0.85, 1.0)))
	sg.add_child(_stat_cell("eye", "RNG", float(st["rng"]), float(st["rng"]), float(P["rng"]), Color(0.6, 0.95, 0.6)))
	sg.add_child(_stat_cell("charge", "SPD", round(float(sq.get("speed", 62))), round(float(sq.get("speed", 62))), float(P["spd"]), Color(1.0, 0.85, 0.4)))
	# the boosts and the card's own words
	var parts: Array = []
	for L in R.get("log", []):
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
			"keyword", "supply", "veteran", "manual", "collection":
				who = str(L["name"])
		parts.append("[color=#%s]%s %s[/color] [color=#%s](%s)[/color]" % [UIKit.hex("GREEN"), tag, str(L["stat"]).to_upper(), UIKit.hex("DIM"), who])
	# the card's words: the ability (by name), the synergy, then what boosts it on the field now
	var bt := ""
	var RU: Dictionary = db.deck_rec["units"].get(c["id"], {}) if str(c["src"]) == "recruit" else {}
	if str(RU.get("ability_text", "")) != "":
		bt += "[b][color=#%s]%s.[/color][/b] %s" % [UIKit.hex("GOLD"), str(RU.get("ability_name", "Ability")), str(RU["ability_text"])]
	else:
		var desc := str(st["desc"])
		if str(c["src"]) == "monster":
			desc = str(db.deck_m[c["id"]]["desc"])
		bt += desc
	if CardFinish.is_valour(c):
		var VD: Dictionary = CardFinish.data().get("valour", {})
		bt += "\n[b][color=#%s]%s.[/color][/b] %s" % [UIKit.hex("GOLD"), str(VD.get("order_name", "Valour")), str(VD.get("order_text", ""))]
	if str(RU.get("syn_text", "")) != "":
		bt += "\n[b][color=#%s]%s.[/color][/b] [color=#%s]%s[/color]" % [UIKit.hex("GREEN"), str(RU.get("syn_name", "Synergy")), UIKit.hex("DIM"), str(RU["syn_text"])]
	if not parts.is_empty():
		bt += "\n" + ", ".join(parts)
	bt = bt.strip_edges()
	(ins["buffs"] as RichTextLabel).text = bt
	(ins["buffs"] as RichTextLabel).visible = bt != ""
	# the actions
	var lead: Button = ins["Lead"]
	lead.disabled = not placed and run.retinue_sid() < 0
	if placed and run.retinue_sid() == selected:
		lead.text = "Leading"
		UIKit.style(lead, "primary")
	else:
		lead.text = "Lead"
		UIKit.style(lead, "good")
	_slim(lead)
	var mv: Button = ins["Move"]
	mv.text = "Cancel" if move_sid == selected else ("Move" if placed else "Place")
	mv.tooltip_text = "Stop moving it" if move_sid == selected else "Then tap a slot to move it there (tap another card to swap)"
	mv.disabled = run.state != "plan"
	UIKit.style(mv, "normal" if move_sid == selected else "primary")
	_slim(mv)
	var bb: Button = ins["Bench"]
	bb.text = "Bench" if placed else "Slot it"
	bb.icon = UIKit.icon("retreat" if placed else "charge")
	bb.tooltip_text = "Take it off the field" if placed else "Put it in the best free slot of the box being built"
	(ins["Split"] as Button).disabled = int(s["troops"]) < 2
	var ro := run.retrain_options(selected)
	(ins["Retrain"] as Button).disabled = ro.is_empty() or run.state != "plan" or int(run.retrained.get(selected, -1)) == run.wave
	(ins["Retrain"] as Button).text = "Retrain" if ro.is_empty() or compact else "Retrain $%d" % int(ro[0]["cost"])
	var sb: Button = ins["Sell"]
	sb.text = ("$%d" if compact else "Sell $%d") % run.sell_value(selected)
	sb.tooltip_text = "Sell the company for $%d" % run.sell_value(selected)
	sb.disabled = run.stacks.size() <= 1
	_fit_inspector.call_deferred()


## Narrow side padding on a button (the inspector's five actions share one card's width).
func _slim(b: Button) -> void:
	for st in ["normal", "hover", "pressed", "disabled", "focus", "hover_pressed"]:
		var sb := b.get_theme_stylebox(st)
		if sb:
			sb = sb.duplicate()
			sb.content_margin_left = 2.0
			sb.content_margin_right = 2.0
			sb.content_margin_top = minf(sb.content_margin_top, 5.0)
			sb.content_margin_bottom = minf(sb.content_margin_bottom, 5.0)
			b.add_theme_stylebox_override(st, sb)


## The inspector keeps its card's size; only the words scroll inside it.
func _fit_inspector() -> void:
	if inspector and is_instance_valid(inspector):
		(ins["scroll"] as ScrollContainer).scroll_vertical = 0
		# the card takes the height the floating actions leave
		var row_h := (ins["row"] as Control).get_combined_minimum_size().y
		(ins["card"] as Control).custom_minimum_size.y = float(ins["ht"]) - row_h - 6.0
		inspector.reset_size()


## One of the inspector's stat cells: icon, the number per soldier (boosted: base > final) and a five-step bar.
func _stat_cell(icon: String, label: String, base: float, final: float, pips: float, col: Color) -> Control:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UIKit.sbt("inset_dark", 3, Vector4(5, 2, 5, 3) if compact else Vector4(6, 4, 6, 5)))
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 1)
	p.add_child(v)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 3)
	v.add_child(h)
	var ic := UIKit.tex_rect(UIKit.icon(icon), 1.0)
	ic.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(ic)
	if not compact:
		h.add_child(UIKit.label(label, 11, UIKit.DIM))
	var boosted := absf(final - base) > 0.05
	col = UIKit.ink(col)
	var val := UIKit.label(DeckCardView._num(final), 15 if compact else 20, UIKit.GREEN if final > base + 0.05 else (UIKit.RED if final < base - 0.05 else col))
	val.add_theme_font_override("font", UIKit.font("num"))
	val.tooltip_text = ("%s %s each, %s before boosts" % [DeckCardView._num(final), label, DeckCardView._num(base)]) if boosted else label
	val.mouse_filter = Control.MOUSE_FILTER_PASS
	# (a short screen: the number beside its icon, one line)
	(h if compact else v).add_child(val)
	var bar := Control.new()
	bar.custom_minimum_size = Vector2(0, 4)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var off := Color(UIKit.INK, 0.16)
	bar.draw.connect(func():
		var w := bar.size.x
		var sw := floorf((w - 4.0) / 5.0)
		for k in 5:
			var f := clampf(pips - k, 0.0, 1.0)
			bar.draw_rect(Rect2(k * (sw + 1.0), 0, sw, 4), off)
			if f > 0.0:
				bar.draw_rect(Rect2(k * (sw + 1.0), 0, floorf(sw * f), 4), col))
	v.add_child(bar)
	return p


## Swing the inspector's portrait (feedback).
func _punch_inspector() -> void:
	if ins.has("portrait") and is_instance_valid(ins["portrait"]):
		(ins["portrait"] as PortraitRect).punch()
		var fr: Control = ins["frame"]
		fr.pivot_offset = fr.size / 2.0
		fr.scale = Vector2(1.08, 0.94)
		fr.create_tween().tween_property(fr, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## A word floating up from a point (feedback: "+$4", "Deployed").
func _float_text(t: String, at: Vector2, col: Color = UIKit.base("GOLD")) -> void:
	if ui_root == null or Engine.has_meta("headless_test"):
		return
	var l := UIKit.scene(UIKit.label(t, 18 if compact else 20, UIKit.lit(col), HORIZONTAL_ALIGNMENT_CENTER))
	l.add_theme_font_override("font", UIKit.font("title"))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.size = Vector2(220, 30)
	l.position = at - Vector2(110, 15)
	ui_root.add_child(l)
	var tw := l.create_tween().set_parallel()
	tw.tween_property(l, "position:y", l.position.y - 34.0, 0.8).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "modulate:a", 0.0, 0.35).set_delay(0.45)
	tw.chain().tween_callback(l.queue_free)


func _pop(c: Control) -> void:
	if c == null or Engine.has_meta("headless_test"):
		return
	c.pivot_offset = c.size / 2.0
	c.scale = Vector2(1.15, 1.15)
	c.create_tween().tween_property(c, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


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
			var d := Battalions.reach(run, sid, at, -1, t)  # [battalions hook] synergies stay in the box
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
	var moving := drag_sid if drag_sid >= 0 else move_sid
	# the company the field singles out (its route, name and badge): the one moving, else the one selected
	field.focus_sid = (moving if moving >= 0 else selected) if run.state == "plan" else -1
	field.hover_sid = run.board.at(hover) if run.state == "plan" and run.board.inside(hover) and drag_sid < 0 else -1
	var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() / 260.0)
	# placing (a company picked up, dragged, or the general): free plots glow where it can go, occupied ones show a swap
	var placing := run.state == "plan" and (king_sel or (moving >= 0 and not run.stack(moving).is_empty()))
	var from := run.board.tile_of(moving) if moving >= 0 else Vector2i(-1, -1)
	if placing:
		var strong := drag_sid >= 0
		for t in run.board.tiles():
			if Battalions.at_tile(run, t) < 0 and not run.free_board:
				continue  # [battalions hook] cards stand in boxes only
			if run.board.is_free(t):
				# a slot it can take: a bright green glow (the box being built brightest)
				var fr := field.prect(t, 2.0)
				var act := Battalions.at_tile(run, t) == Battalions.active(run)
				layer.draw_rect(fr, Color(0.45, 1.0, 0.55, (0.3 if act else 0.16) + 0.16 * pulse))
				field.plot_frame(layer, fr, Color(0.75, 1.0, 0.75, 0.5 + 0.45 * pulse), 2.0 if act else 1.0)
			elif t != from and not king_sel:
				field.plot_corners(layer, field.prect(t, 1.0), Color(1.0, 0.72, 0.3, 0.55 + 0.3 * pulse), 4.0, 1.0)
	# the general's plot (the field draws it as a royal plate): bolder while he's picked up
	if run.board.inside(run.board.king) and king_sel:
		var kr := field.prect(run.board.king, 0.0)
		field.plot_frame(layer, kr.grow(1.0), Color(0, 0, 0, 0.8))
		field.plot_frame(layer, kr, Color(1.0, 0.85, 0.3, 0.6 + 0.4 * pulse), 2.0)
	# the target: green on a free plot, amber where a company would swap, white when just pointing
	if run.state == "plan" and run.board.inside(hover):
		var hc := Color(1, 1, 1)
		var fill := Color(0, 0, 0, 0)
		if placing and hover != from and not (king_sel and hover == run.board.king):
			hc = Color(0.55, 1.0, 0.55) if run.board.is_free(hover) else Color(1.0, 0.7, 0.3)
			fill = Color(hc, 0.22 + 0.12 * pulse)
		var hr := field.prect(hover, 0.0)
		if fill.a > 0.0:
			layer.draw_rect(hr, fill)
		field.plot_frame(layer, hr.grow(1.0), Color(0, 0, 0, 0.85))
		field.plot_frame(layer, hr, hc, 2.0)
		if placing and drag_sid >= 0:
			field.plot_corners(layer, hr.grow(3.0), Color(hc, 0.6 + 0.4 * pulse), 5.0, 1.0)
	# selection and highlights (live preview at the hovered tile while moving; where it stands while only selected)
	if moving < 0 and selected >= 0:
		moving = selected
		from = run.board.tile_of(selected)
	if moving >= 0 and run.state == "plan":
		var s := run.stack(moving)
		if not s.is_empty():
			var at := from
			if run.board.inside(hover) and (drag_sid >= 0 or move_sid >= 0):
				at = hover
			if run.board.inside(at):
				var A := affect(s["card"], at, moving)
				for t in A["reach"]:
					layer.draw_rect(field.trect(t, 7.0), Color(1, 0.6, 0.3, 0.2))
				for t in A["tiles"]:
					layer.draw_rect(field.trect(t, 3.0), Color(0.5, 0.8, 1.0, 0.3))
				for o in A["allies"]:
					field.plot_corners(layer, field.prect(run.board.tile_of(int(o)), 0.0), Color(0.6, 1.0, 1.0), 6.0, 2.0)
			# the moving company's own plot: a thick gold frame with a dark rim (dimmer while it's being dragged away)
			if run.board.inside(from):
				var sr := field.prect(from, 0.0)
				var a := 0.45 if drag_sid >= 0 else 1.0
				field.plot_frame(layer, sr.grow(2.0), Color(0, 0, 0, 0.85 * a))
				field.plot_frame(layer, sr.grow(1.0), Color(UIKit.GOLD, a), 2.0)
				field.plot_corners(layer, sr.grow(3.0), Color(1.0, 0.95, 0.7, (0.6 + 0.4 * pulse) * a), 5.0, 1.0)


## The tally: each buff pulses its source and floats "+2 ATK" / "x1.5" over the stack it boosts; then every stack
## shows its final ATK and HP.
func _draw_tally(layer: Node2D) -> void:
	var f := UIKit.font("bold", "base")
	var shown := mini(tally.size(), int(tally_t / tally_step) + 1)
	for i in shown:
		var stp: Dictionary = tally[i]
		var age := tally_t - i * tally_step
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
		if stp["k"] == "collection":
			txt = str(stp["label"])  # one line for the whole army: "Collection +3%"
			col = UIKit.GOLD
		elif stp.has("label"):
			txt = "%s %s" % [stp["label"], txt]
			col = Color(1.0, 0.45, 0.35) if float(stp["v"]) < 1.0 else Color(0.55, 0.85, 1.0)
		var y := r.position.y - 2.0 - age * 14.0
		layer.draw_string_outline(f, Vector2(r.position.x - 6.0, y), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, 4, Color(0, 0, 0, 1.0 - age))
		layer.draw_string(f, Vector2(r.position.x - 6.0, y), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(col, 1.0 - age * 0.8))
	# the totals, once the buffs have played
	if tally_t >= tally_step * tally.size():
		for sid in tally_res["stacks"]:
			var R: Dictionary = tally_res["stacks"][sid]
			var rr := field.trect(R["tile"], 0.0)
			var tt := "%s ATK %s HP" % [DeckCardView._num(float(R["atk"])), DeckCardView._num(float(R["hp"]))]
			var p := Vector2(rr.position.x - 8.0, rr.position.y + rr.size.y + 12.0)
			layer.draw_string_outline(f, p, tt, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, 4, Color(0, 0, 0))
			layer.draw_string(f, p, tt, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, UIKit.GOLD)


## The board: press on a plot and let go to act on it (select, place, move the general); press on a company and drag
## to carry it to another plot (or onto the tray to bench it). Right-click benches the selection. Esc closes it.
func _unhandled_input(e: InputEvent) -> void:
	if tally_t >= 0.0:
		if (e is InputEventMouseButton or e is InputEventScreenTouch or (e is InputEventKey and not e.echo)) and e.pressed:
			_tally_done()
		return
	if overlay != null or run.state != "plan":
		return
	if e is InputEventMouseMotion:
		hover = mouse_tile()
		_mouse = e.position
		if press_tile != Vector2i(-99, -99) and (e.position - press_pos).length() > DRAG_START and drag_sid < 0:
			var sid := run.board.at(press_tile)
			press_tile = Vector2i(-99, -99)
			if sid >= 0 and not king_sel:
				_begin_drag(sid, "board")
	elif e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			var t := mouse_tile()
			press_tile = t if run.board.inside(t) else Vector2i(-99, -99)
			press_pos = e.position
		elif press_tile != Vector2i(-99, -99):
			var t2 := press_tile
			press_tile = Vector2i(-99, -99)
			_click_tile(t2)
	elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_RIGHT:
		if king_sel:
			king_sel = false
			_changed()
			return
		_bench_selected()
	elif e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_ESCAPE and (selected >= 0 or move_sid >= 0 or king_sel or drawer != ""):
		if _close_card_zoom():
			pass
		elif move_sid >= 0:
			_cancel_move()
		elif selected >= 0 or king_sel:
			_deselect()
		else:
			_toggle_panel(drawer)
		get_viewport().set_input_as_handled()


## A plot tapped (pressed and released without dragging).
func _click_tile(t: Vector2i) -> void:
	if not run.board.inside(t):
		return
	# the general stands on the grid too: pick him up from his plot, set him down on another (a company there
	# swaps to his old plot)
	if king_sel:
		king_sel = false
		if Battalions.at_tile(run, t) >= 0 and not run.free_board:
			# not into a box: he would take a card's slot (and the card he swapped with would fall out of the boxes)
			_toast("The General stands outside the boxes.")
			_changed()
			return
		if t != run.board.king and run.board.put_king(t):
			Sound.sfx("stamp", -8.0)
			_float_at_tile(t, "The general moves", UIKit.GOLD)
		_changed()
		return
	# moving a card: a slot takes it (a card standing there swaps); anywhere else cancels the move
	if move_sid >= 0 and not run.stack(move_sid).is_empty():
		if run.board.at(t) == move_sid:
			_cancel_move()
		elif Battalions.at_tile(run, t) >= 0 or run.free_board:
			_place(move_sid, t)
		else:
			_cancel_move()
		return
	if t == run.board.king:
		king_sel = true
		selected = -1
		Sound.sfx("click", -10.0)
		_toast("Tap a plot to move the general there.")
		_changed()
		_fit_camera()
		return
	# not moving: a tap on a card selects it (to inspect it); empty ground lets go of the selection
	if run.board.at(t) >= 0:
		_select(run.board.at(t))
	elif selected >= 0:
		_deselect()


## Put a company on a plot (swapping with whoever stands there), with the feedback.
func _place(sid: int, t: Vector2i) -> bool:
	var was := run.board.tile_of(sid)
	var other := run.board.at(t)
	if not run.place(sid, t):
		Sound.sfx("click", -6.0, 0.0, 0.7)
		var why := Battalions.why_not(run, sid, t)  # [battalions hook]
		_toast(why if why != "" else "It can't go there.")
		return false
	Sound.sfx("stamp", -6.0, 0.05, 1.0 if was != Vector2i(-1, -1) else 1.1)
	UIKit.buzz(25)
	_float_at_tile(t, "Swapped" if other >= 0 else ("Moved" if was != Vector2i(-1, -1) else "Deployed"), UIKit.GREEN if other < 0 else UIKit.GOLD)
	if selected != sid:
		selected = sid
	move_sid = -1  # placed: the move is done
	_changed()
	_punch_inspector()
	return true


## The inspector's Move: pick the selected card up (the next slot tapped takes it), or put it down again.
func _toggle_move() -> void:
	if selected < 0 or run.state != "plan":
		return
	if move_sid == selected:
		_cancel_move()
		return
	move_sid = selected
	king_sel = false
	Sound.sfx("click", -8.0, 0.03, 1.3)
	_toast("Tap a slot to move it there, or another card to swap.")
	_refresh()


## Stop moving (the card stays where it was, still selected).
func _cancel_move() -> void:
	if move_sid < 0:
		return
	move_sid = -1
	Sound.sfx("click", -10.0, 0.0, 0.8)
	_refresh()


func _float_at_tile(t: Vector2i, text: String, col: Color) -> void:
	if field == null or field.cam == null or not run.board.inside(t):
		return
	_float_text(text, field.cam.screen_of(field.map.post(t)) - Vector2(0, 24), col)


# ------------------------------------------------------------------ dragging
func _begin_drag(sid: int, from: String) -> void:
	if run.state != "plan" or overlay != null or run.stack(sid).is_empty():
		return
	drag_sid = sid
	drag_from = from
	king_sel = false
	tip.visible = false
	var was_sel := selected
	selected = sid
	if was_sel != sid:
		_refresh()
		_fit_camera_soon()
	Sound.sfx("whoosh", -12.0, 0.05, 1.3)
	# the ghost: the company's portrait in its frame, following the pointer
	var c: Dictionary = run.stack(sid)["card"]
	var g := Control.new()
	g.mouse_filter = Control.MOUSE_FILTER_IGNORE
	g.z_index = 50
	var sz := Vector2(84, 84) if not compact else Vector2(66, 66)
	var fr := Panel.new()
	fr.add_theme_stylebox_override("panel", UnitCard.frame_box("card_" + str(c["r"])))
	fr.size = sz
	fr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	g.add_child(fr)
	var pr := PortraitRect.new().setup(c, 1.0)
	pr.size = Vector2(72, 72) if not compact else Vector2(58, 58)
	pr.position = (sz - pr.size) / 2.0 + Vector2(0, -6)
	g.add_child(pr)
	drag_lbl = UIKit.label("", 13, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	drag_lbl.add_theme_font_override("font", UIKit.font("bold"))
	drag_lbl.size = Vector2(160, 20)
	drag_lbl.position = Vector2(sz.x / 2.0 - 80.0, sz.y + 2.0)
	g.add_child(drag_lbl)
	g.size = sz
	g.pivot_offset = sz / 2.0
	g.modulate.a = 0.92
	ui_root.add_child(g)
	drag_ghost = g
	g.scale = Vector2(0.6, 0.6)
	g.create_tween().tween_property(g, "scale", Vector2(1, 1), 0.15).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_drag_move(get_viewport().get_mouse_position())


func _fit_camera_soon() -> void:
	if not _ins_open():
		return
	get_tree().process_frame.connect(_fit_camera.bind(false), CONNECT_ONE_SHOT)


## Where a drop at screen point p lands: "tile" (a plot: free or a swap), "bench" (over the tray) or "" (nowhere).
func _drop_kind(p: Vector2) -> String:
	if tray_panel and tray_panel.get_global_rect().has_point(p):
		return "bench"
	for c in [inspector, drawer_panel]:
		if c and c.visible and c.get_global_rect().has_point(p):
			return ""
	return "tile" if run.board.inside(hover) else ""


func _drag_move(p: Vector2) -> void:
	_mouse = p
	hover = mouse_tile()
	if drag_ghost == null:
		return
	drag_ghost.position = p - Vector2(drag_ghost.size.x / 2.0, drag_ghost.size.y + 14.0)
	var k := _drop_kind(p)
	var txt := ""
	var col := UIKit.EMBER
	if k == "bench":
		txt = "Bench" if drag_from == "board" else "Keep on bench"
		col = UIKit.GOLD
	elif k == "tile":
		var o := run.board.at(hover)
		if o == drag_sid:
			txt = "Stay"
			col = UIKit.INK
		elif hover == run.board.king:
			txt = "Swap with the general"
			col = UIKit.GOLD
		elif o >= 0:
			txt = "Swap"
			col = Color(1.0, 0.72, 0.35)
		else:
			txt = "Deploy" if drag_from == "tray" else "Move here"
			col = UIKit.GREEN
	else:
		txt = "Cancel"
	var plt := planner.drop_label(drag_sid, p) if planner and k != "bench" else ""  # [battalions hook]
	if plt != "":
		txt = plt  # the box rules: it can't go there
		col = UIKit.EMBER
		k = ""
	drag_lbl.text = txt
	drag_lbl.add_theme_color_override("font_color", col)
	# a see-through 3D squad standing on the target plot (DeckField rebuilds it only when the plot changes)
	if field:
		if k == "tile" and run.board.at(hover) != drag_sid:
			field.set_ghost(run.stack(drag_sid)["card"], hover)
		else:
			field.clear_ghost()
	# nowhere to drop: the card goes to soot, its label in ember
	drag_ghost.modulate = Color(1, 1, 1, 0.92) if k != "" else Color(0.4, 0.36, 0.34, 0.75)


func _drag_end(p: Vector2) -> void:
	var sid := drag_sid
	var k := _drop_kind(p)
	drag_sid = -1
	for cv in cards.values():
		(cv as UnitCard).end_press()
	var g := drag_ghost
	drag_ghost = null
	if field:
		field.clear_ghost()
	if g:
		var tw := g.create_tween().set_parallel()
		tw.tween_property(g, "scale", Vector2(0.4, 0.4), 0.14)
		tw.tween_property(g, "modulate:a", 0.0, 0.14)
		tw.chain().tween_callback(g.queue_free)
	if run.stack(sid).is_empty():
		return
	if k == "bench":
		if run.board.tile_of(sid) != Vector2i(-1, -1):
			selected = sid
			_bench_selected()
		else:
			_refresh()
		return
	if k == "tile" and run.board.at(hover) != sid:
		_place(sid, hover)
		return
	Sound.sfx("click", -10.0, 0.0, 0.8)
	_refresh()


## While a drag is on, it owns the pointer (wherever it goes: over the field, the tray or a panel).
func _input(e: InputEvent) -> void:
	if drag_sid < 0:
		if e is InputEventMouseMotion:
			_mouse = e.position
		return
	if e is InputEventMouseMotion:
		_drag_move(e.position)
		get_viewport().set_input_as_handled()
	elif e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and not e.pressed:
		_drag_end(e.position)
		get_viewport().set_input_as_handled()
	elif (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_RIGHT) or (e is InputEventKey and e.pressed and e.keycode == KEY_ESCAPE):
		hover = Vector2i(-99, -99)
		_drag_end(Vector2(-9999, -9999))
		get_viewport().set_input_as_handled()


## The hover tooltip: a compact slate card for the company under the pointer (on the field, or its tray card): its
## name, what it is, its key numbers, where it stands and its synergy. Screen-space (the UI layer), so it keeps its
## size and stays crisp at any zoom; one at a time; it sits beside the company, clear of the inspector and the tray.
## Not on touch screens: there a tap selects, and the inspector shows the card.
var _tip_key := ""


func _update_tip() -> void:
	if tip == null:
		return
	var sid := -1
	var on_field := false
	if drag_sid < 0 and overlay == null and run.state == "plan" and tally_t < 0.0 and not DisplayServer.is_touchscreen_available():
		if _tip_card >= 0:
			sid = _tip_card
		elif run.board.inside(hover) and ui_root.get_viewport().gui_get_hovered_control() == null:
			sid = run.board.at(hover)
			on_field = true
			if sid < 0 and hover == run.board.king:
				sid = -2
		if sid == selected and sid >= 0 and _ins_open():
			sid = -1  # (the inspector already shows it)
	if sid == -1:
		tip.visible = false
		_tip_key = ""
		return
	var prev_skin := UIKit.use("plan")  # the tooltip is a slate card
	var key := "%d|%d|%d|%d" % [sid, run.board.place.hash(), move_sid, run.stacks.size()]
	if key != _tip_key:
		_tip_key = key
		tip_lbl.text = _tip_text(sid)
		tip.reset_size()
	tip.visible = true
	var vs := get_viewport_rect().size
	var anchor := _mouse
	if on_field and field and field.cam and run.board.inside(hover):
		anchor = field.cam.screen_of(field.map.post(hover))  # beside the company, not under the pointer
	var gap := 22.0 if not on_field else 34.0 * UIKit.screen_k()  # (clear of the company's badge)
	var pos := anchor + Vector2(gap, -tip.size.y * 0.5)
	var x_max := vs.x - 6.0
	if _ins_open() and not tall:
		x_max = inspector.get_global_rect().position.x - 6.0
	if pos.x + tip.size.x > x_max:
		pos.x = anchor.x - tip.size.x - gap
	var y_max := vs.y - TRAY_H - 6.0 if _tip_card < 0 else vs.y - 6.0
	pos.y = clampf(pos.y, TOP_H + 4.0, maxf(TOP_H + 4.0, y_max - tip.size.y))
	tip.position = pos.round()
	UIKit.use(prev_skin)


func _tip_text(sid: int) -> String:
	if sid == -2:
		return "[b][color=#%s]The General[/color][/b]\n[color=#%s]Tap him, then a free plot, to move him.[/color]" % [UIKit.hex("GOLD"), UIKit.hex("DIM")]
	var s := run.stack(sid)
	if s.is_empty():
		return ""
	var c: Dictionary = s["card"]
	var st := DeckCards.stats(db, c)
	var nm := DeckCards.title(db, c)
	var rc := UIKit.ink(db.rarity_color(str(c["r"])).lerp(UIKit.INK, 0.2))
	var t := "[b][color=#%s]%s[/color][/b]\n" % [rc.to_html(false), nm.get_slice(": ", nm.get_slice_count(": ") - 1)]
	t += "[color=#%s]%s %s · %d troops · Power %d[/color]\n" % [UIKit.hex("DIM"), str(c["r"]).capitalize(), db.deck_rec["cat_names"].get(DeckCards.cat(db, c), ""),
		int(s["troops"]), DeckCards.stack_power(db, s)]
	t += "[color=#%s]ATK %s[/color]   [color=#%s]HP %s[/color]" % [UIKit.hex("RED"), DeckCardView._num(float(st["dmg"])), UIKit.hex("BLUE"), DeckCardView._num(float(st["hp"]))]
	var bid := run.battalion_of(sid)
	if bid >= 0:
		t += "\n[color=#%s]%s · %s row[/color]" % [UIKit.hex("GOLD"), str(run.battalion(bid)["name"]), Battalions.row_of(run, sid)]
	elif run.board.tile_of(sid) == Vector2i(-1, -1):
		t += "\n[color=#%s]Not placed: tap it, then a glowing slot[/color]" % UIKit.hex("GOLD")
	var RU: Dictionary = db.deck_rec["units"].get(c["id"], {}) if str(c["src"]) == "recruit" else {}
	if str(RU.get("syn_text", "")) != "":
		var syn := str(RU["syn_text"])
		if syn.length() > 64:
			syn = syn.substr(0, 62).strip_edges() + "…"
		t += "\n[color=#%s]%s:[/color] [color=#%s]%s[/color]" % [UIKit.hex("GREEN"), str(RU.get("syn_name", "Synergy")), UIKit.hex("DIM"), syn]
	return t


func _toast(t: String) -> void:
	if toast_lbl == null:
		return
	toast_lbl.text = t
	toast_lbl.modulate.a = 1.0
	var tw := toast_lbl.create_tween()
	tw.tween_interval(1.8)
	tw.tween_property(toast_lbl, "modulate:a", 0.0, 0.5)


func _bench_selected() -> void:
	if selected >= 0 and run.board.tile_of(selected) != Vector2i(-1, -1):
		var t := run.board.tile_of(selected)
		if not run.bench(selected):  # [battalions hook] a sealed box keeps its minimum
			_toast("A sealed box keeps at least %d cards: swap instead." % Battalions.min_cards())
			return
		if run.retinue == selected:
			run.retinue = -1
		Sound.sfx("whoosh", -8.0, 0.05, 0.9)
		_float_at_tile(t, "Benched", UIKit.DIM)
		_changed()


## The inspector's Bench / Deploy button: bench a company on the field, or put a benched one on the nearest free front plot.
func _bench_or_deploy() -> void:
	if selected < 0:
		return
	if run.board.tile_of(selected) != Vector2i(-1, -1):
		_bench_selected()
		return
	var a := Battalions.active(run)  # [battalions hook] into the box being built
	var t := Battalions.free_cell(run, a, selected) if a >= 0 else Vector2i(-1, -1)
	if t == Vector2i(-1, -1):
		_toast("The box is full: seal it to open the next one, or bench someone." if a >= 0 else "Every box is sealed and full: swap a card in.")
		return
	_place(selected, t)


func _split_selected() -> void:
	if selected >= 0:
		var n := run.split(selected)
		if n > 0:
			selected = n
			Sound.sfx("deal", -4.0, 0.03, 1.2)
			_toast("Split in two: the new half waits on the bench.")
		_changed()
		if cards.has(n):
			(cards[n] as UnitCard).pop()


func _toggle_retinue() -> void:
	if selected >= 0 and run.board.tile_of(selected) != Vector2i(-1, -1) and run.retinue_sid() != selected:
		if not Battalions.set_retinue(run, selected):  # [battalions hook] the retinue steps out of its box
			_toast("A sealed box keeps at least %d cards." % Battalions.min_cards())
			return
		Sound.sfx("horn", -10.0)
		_float_at_tile(run.board.tile_of(selected), "Leads the retinue", UIKit.GOLD)
	else:
		run.retinue = -1
		Sound.sfx("click", -8.0)
	_changed()
	_punch_inspector()


# ------------------------------------------------------------------ waves
func _start_wave() -> void:
	# packs still waiting: open them first? (Later goes on to the wave, and doesn't ask again this wave)
	if run.state == "plan" and not run.pending.is_empty() and prompt_wave != run.wave and overlay == null and run.pack.is_empty():
		_ask_open_first()
		return
	# [battalions hook] the field takes battalions: tidy them (an army without any is laid out for you)
	if run.state == "plan" and Battalions.prepare(run):
		field.rebuild()
	if run.state != "plan" or run.deployed().is_empty():
		if run.deployed().is_empty():
			_toast("Nothing is on the field: place at least one card first.")
		return
	if run.state != "plan" or not run.pack.is_empty() or tally_t >= 0.0:
		return
	# cards still waiting on the bench: fight without them? (asked once per wave)
	var left := run.unplaced().size()
	if run.manual and left > 0 and confirm_wave != run.wave and overlay == null:
		_ask_unplaced(left)
		return
	selected = -1
	# the tally: every buff, set and keyword resolves into final ATK/HP before anyone moves
	tally_res = run.resolve()
	tally = tally_res["tally"]
	tally_step = minf(TALLY_STEP, TALLY_FAST / maxf(1.0, tally.size()))
	tally_t = 0.0
	ui.visible = false
	field.fit_plan_camera()
	Sound.sfx("drum", -6.0)


## The inspector's kicker label joins the tree only when a card is first selected: until then nothing owns it, so it is
## freed by hand when the inspector is rebuilt or the screen goes (#67: one stray Label a run otherwise).
func _free_kicker() -> void:
	var k: Variant = ins.get("kicker")
	if k is Node and is_instance_valid(k) and (k as Node).get_parent() == null:
		(k as Node).free()


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:
		_free_kicker()


func _process(delta: float) -> void:
	end_tick()  # (first: nothing below can hold the report back)
	_place_stack()
	if _resize_t > 0.0:
		_resize_t -= delta
		if _resize_t <= 0.0:
			_layout()
			_refresh()
			_fit_camera()
	if tally_t < 0.0:
		_update_tip()
		return
	var before := int(tally_t / tally_step)
	tally_t += delta
	var now := int(tally_t / tally_step)
	if now > before and now <= tally.size():
		var stp: Dictionary = tally[now - 1]
		Sound.sfx("coin" if stp["op"] == "add" else "chime", -12.0, 0.0, 1.0 + minf(now, 12) * 0.04)
	if tally_t >= _tally_len():
		_tally_done()


func _tally_len() -> float:
	return tally_step * tally.size() + TALLY_HOLD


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
	if not end_args.is_empty() and is_same(handled_out, out):
		return  # (once per battle: the rewards are issued once)
	battle_done_n += 1
	DeckField.crumb("end: battle done, finishing the wave")
	handled_out = out
	end_args = []
	report_done = false
	end_anim_on = false
	var before := {}
	for si in field.squads:
		before[int(field.squads[si]["sid"])] = int(field.squads[si]["troops"])
	var rep := run.finish_wave(out)
	end_args = [rep, before, out]
	# the report's time is set before anything is shown: whatever the animation does, the report opens on time
	end_due_ms = Time.get_ticks_msec() + (0 if field.quick else END_ANIM_MS)
	DeckField.crumb("end: wave finished, report at +%d ms" % (end_due_ms - Time.get_ticks_msec()))
	if field.quick:
		_open_report()  # (a quick battle goes straight to the report)
		return
	_start_round_end(rep)
	end_tick()


## The round's end animation (presentation only, over the idle field). A failure in it leaves end_due_ms set.
func _start_round_end(rep: Dictionary) -> void:
	end_anim_on = true
	var re := RoundEnd.new()
	round_end = re
	add_child(re)
	re.play(field, run, rep, end_skip)
	DeckField.crumb("end: round end playing (%s)" % re.kind)


## Called every frame (DeckScreen._process, first thing) and by main.gd's watchdog twice a second: the report opens once
## its wall-clock time has come.
func end_tick() -> void:
	if end_due_ms > 0 and Time.get_ticks_msec() >= end_due_ms:
		_open_report()


## A tap, click or key during the round's end: the report at once.
func end_skip() -> void:
	if end_due_ms > 0:
		_open_report()


## The wave's report, once: each step its own call (an error in one can't keep the next from running), the report
## before the animation is cleared away.
func _open_report() -> void:
	if report_done or end_args.size() != 3:
		return
	report_done = true
	end_due_ms = 0
	DeckField.crumb("end: opening the report")
	_hide_round_end()
	_field_restore()
	ui.visible = true
	_after_field()
	DeckField.crumb("end: field rebuilt, opening the report")
	Sound.music("music_plan")
	_end_wave(end_args[0], end_args[1], end_args[2])
	DeckField.crumb("end: report open")
	_clear_round_end()


func _hide_round_end() -> void:
	if is_instance_valid(round_end):
		round_end.visible = false
		round_end.stop()  # (no more frames of it: the camera and the colour are the field's again)


## What the round's end changes on the field, put back (its colour, its plates), whatever became of the animation.
func _field_restore() -> void:
	var th := get_node_or_null("TestHud") as CanvasLayer
	if th:
		th.visible = true
	if is_instance_valid(field):
		field.set_saturation(1.0)
		if field.top_layer:
			field.top_layer.visible = true


func _clear_round_end() -> void:
	if is_instance_valid(round_end):
		round_end.stop()
		round_end.queue_free()
	round_end = null
	if is_instance_valid(field):
		field.set_saturation(1.0)


func _after_field() -> void:
	field.state = "plan"
	if run.state != "over":
		field.rebuild()
		_fit_camera()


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
	elif str(rep.get("outcome", "victory")) == "timeout":
		title = "TIME RAN OUT: NO CONQUEST"
	var v := _overlay_panel(title, 900.0, Color(0.55, 0.55, 0.6) if fell else Color(-1, 0, 0), not fell)
	var chips := HBoxContainer.new()
	chips.alignment = BoxContainer.ALIGNMENT_CENTER
	chips.add_theme_constant_override("separation", 6)
	v.add_child(chips)
	if int(out.get("flank_hits", 0)) > 0 or int(out.get("flanked", 0)) > 0:
		chips.add_child(UIKit.chip("danger", "Flank hits %d / taken %d" % [int(out.get("flank_hits", 0)), int(out.get("flanked", 0))], 16, UIKit.GOLD))
	chips.add_child(UIKit.chip("gold", "+$%d cash" % int(rep.get("gold", 0)), 16, UIKit.GOLD, "gold"))
	chips.add_child(UIKit.chip("skull", "%d troops lost" % int(rep.get("lost", 0)), 16, UIKit.DIM))
	chips.add_child(UIKit.chip("crown", "King: %d kills" % int(out.get("king_kills", 0)), 16, UIKit.GOLD))
	if str(rep.get("outcome", "victory")) == "timeout":
		var tl := UIKit.label("The battle ran out of time with %d of the enemy still standing. A draw: no cash, spoils or pack, and the territory is not taken. March on it again." % int(rep.get("foes_left", 0)), 16, UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER)
		tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(tl)
	if rep.get("victory", false):
		var vl := UIKit.label("All 100 armies are beaten. The run carries on into ENDLESS: every wave a random mix of armies, stronger each time. The spoils are banked whenever you stop.", 16, UIKit.GREEN, HORIZONTAL_ALIGNMENT_CENTER)
		vl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(vl)
	if rep.has("income"):
		var I: Dictionary = rep["income"]
		var it := "Cash: wave $%d" % int(I["base"])
		for pr in [["boss", "boss"], ["interest", "interest"], ["cards", "economy cards"], ["kills", "plunder"]]:
			if int(I[pr[0]]) > 0:
				it += " + %s %d" % [pr[1], int(I[pr[0]])]
		v.add_child(UIKit.label(it, 14, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("%d wounded return to the ranks." % int(rep.get("healed", 0)), 14, UIKit.GREEN, HORIZONTAL_ALIGNMENT_CENTER))
	if not (rep.get("deeds", []) as Array).is_empty():
		v.add_child(UIKit.label("Leadership deeds: " + ", ".join(rep["deeds"]) + ".", 14, UIKit.GREEN, HORIZONTAL_ALIGNMENT_CENTER))
	if rep.has("haul"):
		v.add_child(UIKit.label("Spoils: +%d gold for the King's Armoury (banked when the run ends)." % int(rep["haul"]["gold"]), 14, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	if not (rep.get("growth", []) as Array).is_empty():
		var gl := UIKit.label("Growth: " + ", ".join(rep["growth"].slice(0, 6)), 13, UIKit.GREEN, HORIZONTAL_ALIGNMENT_CENTER)
		gl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(gl)

	if not sids.is_empty():
		var mvp: Dictionary = res[sids[0]]
		v.add_child(UIKit.label("MVP: %s, %d damage, %d kills" % [mvp["name"], int(mvp["stat"]["dmg"]), int(mvp["kills"])], 15, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	# the pack the fight drops, shown as the pack itself beside what it holds
	var drop := {}
	var drop_txt := ""
	if rep.has("premium"):
		var who := str(rep.get("boss_pack", db.deck_f[rep["premium"]]["commander"]))
		drop = {"kind": "boss" if rep.has("boss_pack") else "premium"}
		drop_txt = ("%s's defeat drops their own pack: troops from their army, Rare or better." if rep.has("boss_pack") else "%s's defeat drops a premium booster: Rare or better guaranteed.") % who
	elif rep.has("army_pack"):
		var an := str(run.skin(int(rep.get("wave", run.wave))).get("army", ""))
		drop = {"kind": "army"}
		drop_txt = ("The %s drop their own pack: troops from their army." % an) if an != "" else "The beaten army drops its own pack."
	if not drop.is_empty():
		var dw := int(rep.get("wave", run.wave))
		drop["art_id"] = int(run.skin(dw).get("skin", 0))
		drop["art"] = DeckRun.pack_art(dw)
		var drow := HBoxContainer.new()
		drow.name = "RewardPack"
		drow.alignment = BoxContainer.ALIGNMENT_CENTER
		drow.add_theme_constant_override("separation", 14)
		drow.add_child(PackArt.make(PackArt.info(drop), 96.0, true))
		var pl := UIKit.label(drop_txt, 16, UIKit.GOLD, HORIZONTAL_ALIGNMENT_LEFT)
		pl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		pl.custom_minimum_size = Vector2(minf(420.0, get_viewport_rect().size.x * 0.5), 0)
		pl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		drow.add_child(pl)
		v.add_child(drow)
	_debrief(v, out, res, not fell)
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
	if test_wave > 0:
		_test_footer(v, fell)
		return
	var nb: Button
	if run.state == "over":
		nb = UIKit.button("See the result", _end_run, 22, Vector2(320, 58))
	else:
		nb = UIKit.button("Continue", _after_report, 22, Vector2(320, 58))
	UIKit.style(nb, "primary")
	nb.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	nb.name = "Continue"
	nb.set_meta("foot", true)
	v.add_child(nb)
	if not end_anim_on:
		Sound.sfx("defeat" if fell else "victory")


## [level test] A test wave's way on: fight it again, the next wave, or back to the picker (never the run's end
## screens: nothing is banked or recorded).
func _test_footer(v: VBoxContainer, fell: bool) -> void:
	var row := HBoxContainer.new()
	row.name = "TestNext"
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12)
	row.set_meta("foot", true)
	v.add_child(row)
	var phone := get_viewport_rect().size.x < 1000.0
	var bs := Vector2(200, 54) if phone else Vector2(240, 58)
	for B in [["Retry", "Retry wave %d" % test_wave, "retry"], ["Next", "Next wave (%d)" % (test_wave + 1), "next"], ["Picker", "Level picker", "picker"]]:
		var b := UIKit.button(str(B[1]), func(): test_next.emit(str(B[2])), 20, bs)
		b.name = str(B[0])
		if (B[2] == "retry" and fell) or (B[2] == "next" and not fell):
			UIKit.style(b, "primary")
		row.add_child(b)
	if not end_anim_on:
		Sound.sfx("defeat" if fell else "victory")


## [debrief] Why the battle went the way it did (docs/tactical_design_v2.md section 12; Debrief): the verdict, the
## numbered events beside a small map of where they happened, and one or two tips. From two boxes (the log is theirs).
func _debrief(v: VBoxContainer, out: Dictionary, stacks: Dictionary, won: bool) -> void:
	var D: Dictionary = out.get("debrief", {})
	if D.is_empty() or (D.get("boxes", []) as Array).size() < 2:
		return
	var R := Debrief.build(D, stacks, won)
	var sec := UIKit.section(v, "BATTLE REPORT", "dark")
	sec.name = "Debrief"
	var vl := UIKit.label(str(R["verdict"]), 17, UIKit.GREEN if won else UIKit.RED)
	vl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	sec.add_child(vl)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	sec.add_child(row)
	var phone := get_viewport_rect().size.x < 1000.0
	var msz := Vector2(200, 130) if phone else Vector2(260, 170)
	row.add_child(DebriefMap.make(D, R["lines"], msz))
	var col := VBoxContainer.new()
	col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	col.add_theme_constant_override("separation", 4)
	row.add_child(col)
	var k := 0
	for L in R["lines"]:
		k += 1
		var bad := str(L["kind"]) in ["flanked", "lost_bat", "isolated", "king_hurt", "late", "underperformed", "slowed"]
		var l := UIKit.label("%d. %s" % [k, str(L["text"])], 14, UIKit.RED.lightened(0.25) if bad else UIKit.INK)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		col.add_child(l)
	for tp in R["tips"]:
		var tl := UIKit.label("Tip: " + str(tp), 14, UIKit.GOLD)
		tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		col.add_child(tl)


func _after_report() -> void:
	_close_overlay()
	_fit_camera()
	_refresh()
	# a choice of territories: the globe opens so you pick where to march (then the shop)
	if run.open_stages().size() > 1:
		_open_globe(true)
	else:
		_open_shop()


# ------------------------------------------------------------------ the conquest globe
## The 3D globe of the campaign (GlobeView). after_win: opened after a victory; the shop follows it.
func _open_globe(after_win: bool) -> void:
	if run.state != "plan":
		return
	_close_overlay()
	var gv := GlobeView.new().setup(run, db, after_win)
	gv.name = "Globe"
	top_ui.add_child(gv)
	overlay = gv
	field.paused = true
	gv.chosen.connect(func(w: int):
		var moved := run.wave != w
		run.travel(w)
		_close_overlay()
		if moved:
			field.rebuild()
			_fit_camera()
		_refresh()
		_toast("Marching on %s." % str(gv.place(w)["place"]))
		if after_win:
			_open_shop())
	gv.closed.connect(func():
		_close_overlay()
		if after_win:
			_open_shop())


# ------------------------------------------------------------------ boosters
## Open a waiting booster. auto = only the ones the game hands you (bought boosters wait for the Boosters button).
func _open_pack_flow(auto := false) -> void:
	if run.pending.is_empty() or run.state != "plan" or overlay != null:
		return
	_reveal(run.open_pack({"auto": auto}))


## Open all: every waiting pack, one after another.
func _open_all() -> void:
	if run.pending.is_empty() or overlay != null:
		return
	open_chain = true
	_open_pack_flow()


## Open run.pending[i] (a pack tapped in the stack).
func _open_pack_at(i: int) -> void:
	if run.pending.is_empty() or run.state != "plan" or overlay != null or i < 0 or i >= run.pending.size():
		return
	Sound.sfx("pack_rustle", -4.0)
	_reveal(run.open_pack({"at": i}))


## The waiting packs' stack sits in the bottom-right corner of the field, clear of the battalion panel; it shows only
## while you plan with nothing over the screen.
func _place_stack() -> void:
	if pack_stack == null or not is_instance_valid(pack_stack):
		return
	var on := run.state == "plan" and not run.pending.is_empty() and overlay == null and tally_t < 0.0 and ui.visible \
		and run.start_hand.is_empty()
	pack_stack.visible = on
	if not on:
		return
	pack_stack.refresh()
	var vr: Rect2 = field.view_rect
	var x1 := vr.end.x - 12.0
	if planner and is_instance_valid(planner.builder) and planner.builder.visible and is_instance_valid(planner.bpanel):
		x1 = minf(x1, planner.bpanel.global_position.x - 14.0)
	var y1 := vr.end.y
	if is_instance_valid(tray_panel):
		y1 = minf(y1, tray_panel.global_position.y)  # (a tall screen's view can reach under the tray)
	pack_stack.position = Vector2(x1 - pack_stack.size.x, y1 - pack_stack.size.y - 12.0)


## START WAVE with packs unopened: open them first, or later.
## START WAVE with cards not placed: fight anyway, or go back and place them.
func _ask_unplaced(n: int) -> void:
	var v := _overlay_panel("NOT PLACED", 520.0)
	overlay.name = "Unplaced"
	v.add_child(UIKit.label("%d card%s not placed — fight anyway?" % [n, "" if n == 1 else "s"], 20, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12)
	row.set_meta("foot", true)
	v.add_child(row)
	var back := UIKit.button("Place them", func():
		_close_overlay()
		tray_filter = "bench"
		tray_cat = "all"
		_refresh(), 18, Vector2(160, 54))
	back.name = "PlaceThem"
	row.add_child(back)
	var go := UIKit.style(UIKit.button("Fight anyway", func():
		confirm_wave = run.wave
		_close_overlay()
		_start_wave(), 18, Vector2(160, 54)), "cta")
	go.name = "FightAnyway"
	row.add_child(go)


func _ask_open_first() -> void:
	var n := run.pending.size()
	var v := _overlay_panel("PACKS WAITING", 520.0)
	overlay.name = "OpenFirst"
	var st := PackStack.new().setup(run, 96.0 if not compact else 72.0, false)
	var cc := CenterContainer.new()
	cc.add_child(st)
	v.add_child(cc)
	v.add_child(UIKit.label("Open your %d pack%s first?" % [n, "" if n == 1 else "s"], 20, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12)
	row.set_meta("foot", true)
	v.add_child(row)
	var ob := UIKit.style(UIKit.button("Open", func():
		_close_overlay()
		_open_all(), 20, Vector2(200, 54)), "primary")
	ob.name = "Open"
	row.add_child(ob)
	var lb := UIKit.button("Later", func():
		prompt_wave = run.wave
		_close_overlay()
		_start_wave(), 18, Vector2(160, 54))
	lb.name = "Later"
	row.add_child(lb)


# ------------------------------------------------------------------ the starting hand
## The start of a run: a hand of different packs (recruits.json "start"); pick some of them and they open one after
## another, each flying in from its place in the hand.
func _open_start_hand() -> void:
	var H: Array = run.start_hand
	var need := run.start_pick_n()
	var vs := get_viewport_rect().size
	var pw := minf(1180.0, vs.x - 24.0)
	var v := _overlay_panel("CHOOSE YOUR STARTING PACKS", pw)
	overlay.name = "StartHand"
	v.add_child(UIKit.label("Pick %d of these %d. They open one after another; your army starts with the cards you keep." % [need, H.size()],
		14 if compact else 16, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 8 if compact else 12)
	v.add_child(row)
	var tile_w := minf(220.0, (pw - 48.0 - (8.0 if compact else 12.0) * (H.size() - 1)) / maxf(1.0, H.size()))
	start_sel = []
	start_tiles = []
	for i in H.size():
		var c: Dictionary = (H[i] as Dictionary).duplicate()
		c["desc"] = str(c.get("pitch", ""))
		var idx := i
		var tile := _pack_tile(c, tile_w, func(): _toggle_start(idx), 92.0 if compact else (196.0 if vs.y < 800.0 else 0.0))
		tile.name = "Start%d" % i
		row.add_child(tile)
		start_tiles.append(tile)
	var brow := HBoxContainer.new()
	brow.alignment = BoxContainer.ALIGNMENT_CENTER
	brow.set_meta("foot", true)
	v.add_child(brow)
	var ob := UIKit.style(UIKit.button("", _confirm_start, 18 if compact else 20, Vector2(300, 46 if compact else 54)), "primary")
	ob.name = "StartOpen"
	brow.add_child(ob)
	_paint_start()


func _toggle_start(i: int) -> void:
	if start_sel.has(i):
		start_sel.erase(i)
	else:
		if start_sel.size() >= run.start_pick_n():
			start_sel.pop_front()  # full: the oldest pick makes way
		start_sel.append(i)
	Sound.sfx("click", -6.0, 0.03, 1.1 + 0.08 * start_sel.size())
	_paint_start()


func _paint_start() -> void:
	var need := run.start_pick_n()
	for i in start_tiles.size():
		var tile: Button = start_tiles[i]
		if not is_instance_valid(tile):
			return
		var on := start_sel.has(i)
		UIKit.style(tile, "good" if on else "normal")
		tile.modulate = Color.WHITE if on or start_sel.size() < need else Color(1, 1, 1, 0.6)
		tile.text = ""
		tile.set_meta("picked", on)
	var ob: Button = overlay.find_child("StartOpen", true, false) if overlay else null
	if ob:
		ob.disabled = start_sel.size() != need
		ob.text = ("Open these %d packs" % need) if start_sel.size() == need else "Pick %d more (%d/%d)" % [need - start_sel.size(), start_sel.size(), need]


func _confirm_start() -> void:
	if start_sel.size() != run.start_pick_n():
		return
	start_from = []
	for i in start_sel:
		var art := _tile_art(start_tiles[int(i)])
		start_from.append(art.get_global_rect() if art else Rect2())
	if not run.pick_start(start_sel.duplicate()):
		return
	Sound.sfx("deal", -4.0)
	_close_overlay()
	_refresh()
	_open_pack_flow(true)


## A pack tile's art (the first thing in it).
func _tile_art(tile: Control) -> Control:
	if tile == null or not is_instance_valid(tile) or tile.get_child_count() == 0:
		return null
	var vb := tile.get_child(0)
	return vb.get_child(0) as Control if vb.get_child_count() > 0 else null


# ------------------------------------------------------------------ the shop: boosters only
func _open_shop() -> void:
	if run.state != "plan":
		return
	var v := _overlay_panel("WAR CAMP SHOP", 940.0)
	var inc := run.income()
	var waiting := run.bought_count()
	var up := int(db.deck_rec["shop"].get("rise", 0))
	v.add_child(UIKit.label("Cash $%d. Each buy is one booster: it joins your packs, to open now or later. Each one you buy this round puts the next up $%d.%s Next wave pays about $%d (interest %d of %d)." % [run.gold, up,
		(" %d bought booster%s waiting." % [waiting, "" if waiting == 1 else "s"]) if waiting > 0 else "", int(inc["total"]),
		int(inc["interest"]), int(inc["interest_cap"])], 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Stock and prices are set for this camp at strength Lv %d (%d battle%s won); a booster keeps that strength until you open it." % [run.shop_lvl,
		run.wins, "" if run.wins == 1 else "s"], 14, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12)
	v.add_child(row)
	var tile_w := minf(250.0, (minf(940.0, get_viewport_rect().size.x - 60.0) - 60.0) / maxf(1.0, run.shop.size()))
	for i in run.shop.size():
		var e: Dictionary = run.shop[i]
		var idx := i
		var c := e.duplicate()
		var can := run.gold >= int(e["price"])
		var price_txt := ("Buy 1 ($%d)" % int(e["price"])) if can else "$%d: can't afford" % int(e["price"])
		c["price_txt"] = price_txt
		var tile := _pack_tile(c, tile_w, func(): _buy(idx))
		tile.name = "Buy%d" % i
		tile.tooltip_text = "Buys one booster for $%d. Open it whenever you like." % int(e["price"])
		tile.disabled = not can
		if tile.disabled:
			tile.modulate = Color(1, 1, 1, 0.5)
		row.add_child(tile)
	# Manuals for the classes you field (bought straight, no booster) and the War Council
	if run.wave >= int(db.deck_rec["shop"]["manual"]["from"]):
		var mrow := HBoxContainer.new()
		mrow.alignment = BoxContainer.ALIGNMENT_CENTER
		mrow.add_theme_constant_override("separation", 8)
		v.add_child(mrow)
		var fielded := {}
		for d in run.deployed():
			var cl := run.card_class(d["card"])
			if cl != "" and db.deck_rec["classes"].has(cl):
				fielded[cl] = true
		for cl in fielded.keys().slice(0, 4):
			var M: Dictionary = db.deck_rec["classes"][cl]["manual"]
			var lv := int(run.manuals.get(cl, 0))
			var mx := int(db.deck_rec["shop"]["manual"]["max"])
			var ccl := str(cl)
			var mb := UIKit.button(("%s %d: $%d" % [str(M["name"]), lv + 1, run.manual_price(ccl)]) if lv < mx else "%s (max)" % str(M["name"]), func():
				if run.buy_manual(ccl):
					Sound.sfx("coin")
					_refresh()
					_open_shop(), 14, Vector2(0, 40))
			mb.name = "Manual_" + ccl
			var MR: Array = M.get("rules", ["", "", ""])
			mb.tooltip_text = "%s. Level 1: %s Level 2: %s Level 3: %s" % [str(M["name"]), str(MR[0]), str(MR[1]), str(MR[2])]
			mb.disabled = lv >= mx or run.gold < run.manual_price(ccl)
			mrow.add_child(mb)
	var council: Array = run.legends.map(func(id): return str(db.deck_rec["legends"][id]["name"]))
	v.add_child(UIKit.label("War Council (%d of %d seats): %s" % [run.legends.size(), run.council_slots(), ", ".join(council) if not council.is_empty() else "empty"], 14, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	var brow := HBoxContainer.new()
	brow.alignment = BoxContainer.ALIGNMENT_CENTER
	brow.add_theme_constant_override("separation", 12)
	brow.set_meta("foot", true)
	v.add_child(brow)
	# the packs you're holding, in sight: a bought pack flies into this stack; open it now or later, one tap either way
	shop_stack = null
	if not run.pending.is_empty():
		shop_stack = PackStack.new().setup(run, 58.0 if compact else 66.0, false)
		shop_stack.open_at.connect(func(i: int):
			shop_after = true
			_close_overlay()
			_open_pack_at(i))
		var sc := CenterContainer.new()
		sc.add_child(shop_stack)
		brow.add_child(sc)
		var nb := UIKit.style(UIKit.button("Open now", func():
			shop_after = true
			_close_overlay()
			_open_pack_at(run.pending.size() - 1), 18, Vector2(170, 54)), "good")
		nb.name = "OpenNow"
		nb.tooltip_text = "Open the newest pack now (the shop comes back after)"
		brow.add_child(nb)
	var rc := run.reroll_cost()
	var rb := UIKit.button("Reroll (%s)" % ("free" if rc == 0 else "$%d" % rc), func(): if run.reroll(): Sound.sfx("coin"); _open_shop(), 18, Vector2(220, 54))
	rb.disabled = run.gold < rc
	brow.add_child(rb)
	var cb := UIKit.style(UIKit.button("Continue", _leave_shop, 20, Vector2(260, 54)), "primary")
	cb.name = "Continue"
	brow.add_child(cb)


## Buy one of shop booster i. It waits with your other boosters; the shop stays open so you can buy more.
func _buy(i: int) -> void:
	var art := _tile_art(overlay.find_child("Buy%d" % i, true, false) as Control) if overlay else null
	var from := art.get_global_rect() if art else Rect2()
	if run.buy(i):
		Sound.sfx("coin")
		_refresh()
		_open_shop()
		if shop_stack and from.size != Vector2.ZERO and not Engine.has_meta("headless_test"):
			shop_stack.hidden_last = true
			shop_stack.refresh()
			_fly_pack(from, run.pending.size() - 1, shop_stack)


## The bought pack flies from its tile into the stack.
func _fly_pack(from: Rect2, i: int, to: PackStack) -> void:
	await get_tree().process_frame  # (the shop has just been rebuilt: let it lay out)
	if not is_instance_valid(to) or i >= run.pending.size():
		return
	var fl := PackArt.make(to.info_of(run.pending[i]), from.size.y, true)
	fl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fl.position = from.position
	fl.pivot_offset = Vector2.ZERO
	top_ui.add_child(fl)
	var dst := to.top_rect()
	var k := dst.size.y / maxf(1.0, from.size.y)
	var mid := (from.position + dst.position) / 2.0 + Vector2(0, -80)
	Sound.sfx("whoosh", -8.0, 0.05, 1.2)
	var tw := fl.create_tween()
	tw.set_parallel()
	tw.tween_method(func(u: float):
		fl.position = from.position.lerp(mid, u).lerp(mid.lerp(dst.position, u), u), 0.0, 1.0, 0.45).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	tw.tween_property(fl, "scale", Vector2.ONE * k, 0.45).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_property(fl, "rotation", TAU, 0.45)
	var to_ref: WeakRef = weakref(to)  # (the shop can be rebuilt, the tray with it, while the pack flies: no freed capture)
	tw.chain().tween_callback(func():
		fl.queue_free()
		Sound.sfx("deal", -6.0)
		var st: PackStack = to_ref.get_ref()
		if st != null:
			st.land())


func _leave_shop() -> void:
	shop_after = false
	_close_overlay()
	_refresh()
	_open_pack_flow(true)


## The army's size and the spoils so far (the Army drawer).
func _supply_text() -> String:
	var K := Supply.counts(db, run)
	var t := "Army [b]%d[/b] soldiers (%d riding), %d card%s to place\n" % [int(K["soldiers"]), int(K["mounted"]), run.unplaced().size(), "" if run.unplaced().size() == 1 else "s"]
	t += "Spoils: %d gold for the King's Armoury" % int(run.haul["gold"])
	return t


## What keeping these booster cards would add to the army.
func _impact_text(cards: Array) -> String:
	var n := 0
	var notes: Array = []
	var pv := run.merge_preview(cards)
	for j in cards.size():
		var m: Dictionary = pv[j]
		if int(m["sid"]) < 0:
			n += int(cards[j]["n"])
		else:
			# a copy of a company you have joins it (its troop count goes up; past the cap it seasons them)
			n += int(m["to"]) - int(m["from"])
			notes.append(_merge_note(DeckCards.title(db, run.stack(int(m["sid"]))["card"]), int(m["from"]), int(m["to"])))
	var t := "+%d soldiers: army %d." % [n, int(Supply.counts(db, run)["soldiers"]) + n]
	return t if notes.is_empty() else t + " " + " ".join(notes)


static func _merge_note(nm: String, from: int, to: int) -> String:
	return "Merged into %s (%d → %d)." % [nm, from, to]


## Retrain the selected battalion: a choice of its upgrade line's next steps (or Ascend), each with its price.
func _retrain_selected() -> void:
	if selected < 0 or run.state != "plan":
		return
	var sid := selected
	var opts := run.retrain_options(sid)
	if opts.is_empty():
		return
	var v := _overlay_panel("RETRAIN", 620.0)
	v.add_child(UIKit.label("Cash $%d. The battalion keeps its men and its veterancy; once per wave." % run.gold, 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	for o in opts:
		var U: Dictionary = db.deck_rec["units"][o["id"]]
		var to := str(o["id"])
		var t := "%s %s (Age %d, %s): $%d" % ["Ascend:" if bool(o["ascend"]) else "", str(U["name"]), int(o["age"]), str(U.get("cls_name", "")), int(o["cost"])]
		var b := UIKit.button(t.strip_edges(), func():
			if run.retrain(sid, to):
				Sound.sfx("coin")
				_close_overlay()
				_changed(), 16, Vector2(560, 48))
		b.name = "Retrain_" + to
		b.tooltip_text = str(U.get("desc", ""))
		b.disabled = run.gold < int(o["cost"])
		v.add_child(b)
	var cb := UIKit.button("Cancel", _close_overlay, 16, Vector2(220, 48))
	cb.set_meta("foot", true)
	v.add_child(cb)


func _sell_selected() -> void:
	if selected < 0:
		return
	var t := run.board.tile_of(selected)
	var v := run.sell(selected)
	if v > 0:
		Sound.sfx("coin")
		UIKit.buzz(30)
		if run.board.inside(t):
			_float_at_tile(t, "+$%d" % v, UIKit.GOLD)
		elif hud.has("gold"):
			_float_text("+$%d" % v, (hud["gold"] as Control).get_global_rect().get_center() + Vector2(0, 30))
		selected = -1
		_changed()
		_fit_camera()
		_pop(hud["gold"])


## The Styles & Cash panel: set progress (2/4/6) and the income breakdown for the next wave.
## [recon hook] The threat cards in the enemy intel (scripts/deck/recon.gd): an icon and a line each, red for the
## dangerous ones. Rebuilt only when the wave or the board width changes.
func _refresh_threats(W: Dictionary) -> void:
	if threat_box == null:
		return
	var key := "%d|%s|%d|%d" % [int(W.get("wave", run.wave)), str(W.get("army", "")), run.board.cols, field.feat.get_instance_id() if field.feat else 0]
	if key == threat_key:
		return
	threat_key = key
	for c in threat_box.get_children():
		c.queue_free()
	var cards := Recon.threats(run, W)
	var gc := Recon.ground(field.feat, field.map)  # [terrain] what the ground between the armies does
	if not gc.is_empty():
		cards.append(gc)
	if cards.is_empty():
		return
	threat_box.add_child(UIKit.label("WHAT THEY WILL DO", 14, UIKit.DIM))
	var fs := 14 if compact else 15
	for t in cards:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 6)
		threat_box.add_child(row)
		var ic := TextureRect.new()
		ic.texture = UIKit.icon(str(t["icon"]), 20)
		ic.custom_minimum_size = Vector2(20, 20)
		ic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		ic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		ic.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		ic.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		row.add_child(ic)
		var col: Color = {"bad": UIKit.RED, "warn": UIKit.GOLD}.get(str(t["tone"]), UIKit.DIM)
		var lb := UIKit.label(str(t["text"]), fs, col)
		lb.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		lb.custom_minimum_size = Vector2(DRAWER_W - 34.0 - 26.0, 0)
		row.add_child(lb)


func _army_text() -> String:
	var t := ""
	for S in run.sets():
		var nxt := "" if int(S["next"]) < 0 else " (next at %d)" % int(S["next"])
		var col := "#" + UIKit.hex("GOLD" if int(S["tier"]) > 0 else "DIM")
		t += "[color=%s][b]%s[/b] %d%s[/color]\n" % [col, S["name"], int(S["n"]), nxt]
	if t == "":
		t = "[color=#%s]Field 2, 4 or 5+ different units of one style for its set bonus (copies count once).[/color]\n" % UIKit.hex("DIM")
	var inc := run.income()
	t += "Cash next wave: [b]+$%d[/b] ($%d" % [int(inc["total"]), int(inc["base"])]
	if int(inc["boss"]) > 0:
		t += ", boss %d" % int(inc["boss"])
	t += ", interest %d/%d" % [int(inc["interest"]), int(inc["interest_cap"])]
	if int(inc["cards"]) > 0:
		t += ", cards %d" % int(inc["cards"])
	t += ")"
	return t


## A booster you can pick: its wrapper art, name and what's inside.
func _pack_tile(c: Dictionary, w: float, cb: Callable, art_h := 0.0) -> Button:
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
	# the shop kind's pack (PackArt: its battle scene under the foil; an Age booster wears its age's pack), drawn smooth;
	# taller only where there is room for it (not on a short screen such as a phone held sideways)
	var ph := 256.0 if w >= 84.0 * 2.0 + 24.0 and get_viewport_rect().size.y >= 560.0 else 128.0
	if art_h > 0.0:
		ph = art_h
	var art := PackArt.make(PackArt.info(c), ph, true)
	art.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(art)
	PackHover.attach(art, b)  # the trading-card feel: tilt, lean, wiggle, squash
	var n := UIKit.label(str(c["name"]).to_upper(), 22, PackTier.colour(db, PackTier.tier_of(db, c)).lerp(Color.WHITE, 0.25),
		HORIZONTAL_ALIGNMENT_CENTER)  # the pack ladder's colour
	n.add_theme_font_override("font", UIKit.font("title"))
	n.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(n)
	# the description (at most three lines) and, in the shop, the price on its own line: the tile is sized to hold them
	# at the text floor, so nothing spills out of it
	var dsz := maxi(14, int(ceil(UIKit.FLOOR_TEXT * UIKit.screen_k())))
	var d := UIKit.label(str(c["desc"]), dsz, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	d.max_lines_visible = 3
	d.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(d)
	var lines := 0.0 if str(c["desc"]).strip_edges() == "" else 3.0
	d.visible = lines > 0.0
	if c.has("price_txt"):
		var pr := UIKit.label(str(c["price_txt"]), dsz, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
		pr.add_theme_font_override("font", UIKit.font("bold"))
		pr.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(pr)
		lines += 1.0
	var line_h := UIKit.font("body").get_height(dsz) + 1.0
	d.custom_minimum_size.y = line_h * 3.0 + 6.0 if d.visible else 0.0  # (a trimmed, wrapping label asks for no height of its own)
	var name_h := UIKit.font("title").get_height(22) * (2.0 if w < 200.0 else 1.0)
	b.custom_minimum_size.y = art.custom_minimum_size.y + name_h + line_h * lines + 3.0 * 4.0 + 24.0
	return b


func _reveal(pk: Dictionary) -> void:
	if pk.is_empty():
		return
	Game.p["bpa"]["finish_dry"] = run.dry_packs  # (saved with the profile)
	_close_overlay()
	if pack_seq_total == 0 or pack_seq_no >= pack_seq_total:
		pack_seq_total = 1 + run.pending.size()
		pack_seq_no = 0
	pack_seq_no += 1
	var bench_at := Vector2.ZERO
	if is_instance_valid(tray_scroll) and tray_scroll.is_visible_in_tree():
		bench_at = tray_scroll.get_global_rect().position + Vector2(60, 30)
	var po := PackOpening.new()
	top_ui.add_child(po)
	overlay = po
	var from := Rect2()
	if str(pk.get("handout", "")) == "start" and not start_from.is_empty():
		from = start_from.pop_front()
	po.open(pk, {"keep": int(pk.get("keep_n", db.deck_run["pack"]["keep"])), "impact": _impact_text, "bench": bench_at,
		"no": pack_seq_no, "total": pack_seq_total, "from": from})
	po.finished.connect(_pack_done)


## Tap a booster card (flip it, or pick it once face up). Tests and bots call this.
func _card_tap(_views: Array, i: int) -> void:
	if overlay is PackOpening:
		(overlay as PackOpening).tap(i)


## Keep the picked cards. Tests and bots call this; the Keep button goes through PackOpening.finish().
func _finish_pack(_views: Array) -> void:
	if overlay is PackOpening:
		(overlay as PackOpening).finish(true)


func _pack_done(picks: Array) -> void:
	for i in picks:
		run.keep(int(i))
	var lg := str(run.pack.get("legend", ""))
	var merged: Array = run.pack.get("merged", [])
	run.close_pack()
	if lg != "":
		_toast("%s joins your War Council" % str(db.deck_rec["legends"][lg]["name"]))
	elif not merged.is_empty():
		var notes: Array = []
		for m in merged:
			notes.append(_merge_note(str(m["name"]), int(m["from"]), int(m["to"])))
		_toast(" ".join(notes))  # a kept copy joined a company you have: say so, so it isn't taken for lost
	Sound.sfx("stamp")
	_close_overlay()
	_changed()
	if run.has_auto_pack():
		_open_pack_flow(true)
	elif open_chain and not run.pending.is_empty():
		_open_pack_flow()
	else:
		open_chain = false
		pack_seq_total = 0
		if shop_after:
			_open_shop()


# ------------------------------------------------------------------ overlays, menu, the end
func _overlay_panel(title: String = "", width: float = 1100.0, title_col: Color = Color(-1, 0, 0), cloth := false) -> VBoxContainer:
	_close_overlay()
	overlay = Control.new()
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	UIKit.region(overlay, "plan")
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
		rb = UIKit.cloth(title, 26) if cloth else UIKit.ribbon(title, 26)
		rb.z_index = 1
		outer.add_child(rb)
		if title_col.r >= 0.0:
			rb.self_modulate = title_col
	var p := UIKit.framed("main", 14 if compact else 18)
	outer.add_child(p)
	# a modal: the body scrolls if it must, the footer (the actions) is always visible
	var pv := VBoxContainer.new()
	pv.add_theme_constant_override("separation", 8)
	p.add_child(pv)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	pv.add_child(scroll)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8 if compact else 10)
	v.custom_minimum_size = Vector2(minf(width, get_viewport_rect().size.x - 60.0), 0)
	if title != "":
		var sp := Control.new()
		sp.custom_minimum_size = Vector2(0, 10)
		v.add_child(sp)
	scroll.add_child(v)
	var foot := HBoxContainer.new()
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	foot.add_theme_constant_override("separation", 12)
	pv.add_child(foot)
	overlay.set_meta("v", v)
	overlay.set_meta("foot", foot)
	overlay.set_meta("scroll", scroll)
	# one pending layout pass for whichever modal is open next frame: binding this modal's nodes instead left a
	# modal closed (or replaced) within the frame calling back with freed nodes (#66)
	if not get_tree().process_frame.is_connected(_fit_modal):
		get_tree().process_frame.connect(_fit_modal, CONNECT_ONE_SHOT)
	var tw := p.create_tween()
	p.pivot_offset = Vector2(v.custom_minimum_size.x / 2.0, 120)
	p.scale = Vector2(0.94, 0.94)
	p.modulate.a = 0.0
	tw.set_parallel(true)
	tw.tween_property(p, "scale", Vector2.ONE, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(p, "modulate:a", 1.0, 0.12)
	return v


## Once a modal's content is in: move its action buttons (meta "foot") into the always-visible footer and cap the body
## at the screen's height. Works on the modal open now; nothing when it was closed in the meantime.
func _fit_modal() -> void:
	if overlay == null or not is_instance_valid(overlay) or overlay.is_queued_for_deletion() or not overlay.has_meta("scroll"):
		return
	var scroll: ScrollContainer = overlay.get_meta("scroll")
	var v: VBoxContainer = overlay.get_meta("v")
	var foot: HBoxContainer = overlay.get_meta("foot")
	for c in v.get_children():
		if c.has_meta("foot"):
			v.remove_child(c)
			foot.add_child(c)
	foot.visible = foot.get_child_count() > 0
	var max_h := get_viewport_rect().size.y - (150.0 if foot.visible else 90.0) - (0.0 if compact else 20.0)
	scroll.custom_minimum_size = Vector2(v.custom_minimum_size.x + 12.0, minf(v.get_combined_minimum_size().y, max_h))


func _close_overlay() -> void:
	if overlay:
		overlay.queue_free()
		overlay = null
	if field:
		field.paused = false


func _menu() -> void:
	var v := _overlay_panel("PAUSED", 460.0)
	field.paused = true
	v.add_child(UIKit.label("Run seed %d" % run.seed, 16, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.style(UIKit.button("Resume", _close_overlay, 22), "primary"))
	v.add_child(UIKit.button("Fullscreen", func(): UIKit.toggle_fullscreen(), 18, Vector2(0, 50)))
	v.add_child(UIKit.style(UIKit.button("Abandon the run", func(): run.state = "over"; field.state = "done"; field.hud.visible = false; _end_run(), 18, Vector2(0, 50)), "seal"))
	v.add_child(UIKit.label("You keep the spoils and the cards won so far.", 13, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))


func _end_run() -> void:
	if test_wave > 0:
		test_next.emit("picker")  # [level test] (nothing to bank or record)
		return
	var out := Progress.finish_deck_run(db, Game.p["bpa"], run)
	Game.save()
	var v := _overlay_panel("VICTORY" if run.won_run else "THE RUN IS OVER", 760.0, Color(-1, 0, 0) if run.won_run else Color(0.55, 0.55, 0.6), run.won_run)
	var T: Dictionary = out["tally"]
	var lines := [("Campaign won! Endless waves survived: %d" % int(T["endless"])) if run.won_run else "Waves cleared: %d of %d" % [int(T["campaign"]), int(db.deck_run["waves"])],
		"Troops lost along the way: %d. Enemies slain: %d." % [run.lost_total, run.kills_total],
		"The spoils are banked: %d gold for the King's Armoury." % int(out["gold"])]
	var nb: int = (out["binder_new"] as Array).size()
	if nb > 0:
		lines.append("The Binder: %d new card%s%s." % [nb, "" if nb == 1 else "s",
			(", %d page%s complete" % [(out["pages"] as Array).size(), "" if (out["pages"] as Array).size() == 1 else "s"]) if not (out["pages"] as Array).is_empty() else ""])
	lines.append("Leadership: +%d XP%s." % [int(out["lead_xp"]), (", %d new point%s to spend in the King tab" % [int(out["lead_levels"]), "" if int(out["lead_levels"]) == 1 else "s"]) if int(out["lead_levels"]) > 0 else ""])
	var l := UIKit.label("\n".join(lines), 18, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(l)
	var rb := UIKit.style(UIKit.button("Back to the title", func(): ended.emit(), 22, Vector2(360, 58)), "primary")
	rb.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(rb)
