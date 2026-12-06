class_name Binder
extends Control
## The Binder: every reward card in the game, one chapter per page of BinderRules.pages() (the troops of each age, one
## per campaign army with its units and bosses, then the Retired cards). The collection carries over between runs. An
## army's tab shows once you hold one of its cards. An open binder shows a spread of two sheets of pockets; collected
## cards sit in their pockets as trading cards (DeckCardView, in their best rarity's frame), the rest are dark
## silhouettes of their 3D models. Flip through the sheets. Every card also comes in variants (BinderRules.variants: its
## rarities, honour finishes and Valour): a pocket counts the ones held, and a tap opens them all (BinderInspect).
## "Models" shows the pockets' units as their 3D models instead of their cards (smooth stills rendered once per model,
## UnitPortrait; only for the spread on show). Cosmetic: nothing here changes play.

signal closed

const COLS := 3              # pockets across one sheet (two sheets to a spread)
## The pockets show the units' 3D models rather than their cards (the "Models" toggle; kept for the session).
static var show_models := false

var p: Dictionary
var page_id := ""
var sheet := 0               # the spread shown (0-based)
var rows := 3
var k := 1.8                 # card scale
var compact := false
var tabs: HBoxContainer
var left: GridContainer
var right: GridContainer
var title: Label
var prog_lbl: Label
var prog_bar: ProgressBar
var sheet_lbl: Label
var prev_btn: Button
var next_btn: Button
var total_lbl: Label
var model_btn: Button
var _flipping := false
var _insp: BinderInspect = null
var _page_vars := Vector2i.ZERO


func setup(profile: Dictionary, page := "") -> Binder:
	p = profile
	page_id = page
	return self


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var vs := get_viewport_rect().size
	compact = vs.y < 560.0
	add_child(UIKit.backdrop())
	var v := VBoxContainer.new()
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.offset_left = 14
	v.offset_right = -14
	v.offset_top = 8
	v.offset_bottom = -8
	v.add_theme_constant_override("separation", 4 if compact else 6)
	add_child(v)
	# the header: title, total, close
	var hd := HBoxContainer.new()
	hd.add_theme_constant_override("separation", 12)
	v.add_child(hd)
	hd.add_child(UIKit.title_label("THE BINDER", 34 if compact else 44, UIKit.GOLD))
	total_lbl = UIKit.label("", 15, UIKit.DIM)
	total_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	total_lbl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	hd.add_child(total_lbl)
	model_btn = UIKit.style(UIKit.button("Models", toggle_models, 15, Vector2(96 if compact else 110, 44)), "tab_on" if show_models else "tab")
	model_btn.name = "Models"
	model_btn.tooltip_text = "Show the units' 3D models in the pockets"
	hd.add_child(model_btn)
	var cl := UIKit.style(UIKit.button("Back", func(): closed.emit(), 17, Vector2(160, 44)), "primary")
	cl.name = "Close"
	hd.add_child(cl)
	# the chapters
	var tsc := ScrollContainer.new()
	tsc.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	tsc.custom_minimum_size = Vector2(0, 46)
	v.add_child(tsc)
	tabs = HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 4)
	tsc.add_child(tabs)
	# the open binder
	var avail_h := vs.y - (190.0 if compact else 230.0)
	rows = 3 if avail_h >= 3 * 84.0 * 1.45 + 30 else 2
	k = clampf(floorf((avail_h - 16.0 * rows) / rows / 84.0 * 10.0) / 10.0, 1.2, 2.2)
	k = minf(k, floorf((vs.x - 160.0) / 2.0 / COLS / 66.0 * 10.0) / 10.0)
	var mid := HBoxContainer.new()
	mid.alignment = BoxContainer.ALIGNMENT_CENTER
	mid.size_flags_vertical = Control.SIZE_EXPAND_FILL
	mid.add_theme_constant_override("separation", 6)
	v.add_child(mid)
	prev_btn = UIKit.button("<", func(): flip(-1), 26, Vector2(54, 90))
	prev_btn.name = "Prev"
	prev_btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	mid.add_child(prev_btn)
	var book := PanelContainer.new()
	book.add_theme_stylebox_override("panel", UIKit.sbt("panel_main", 5, Vector4(14, 12, 14, 12)))
	book.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	mid.add_child(book)
	var spread := HBoxContainer.new()
	spread.add_theme_constant_override("separation", 0)
	book.add_child(spread)
	left = _sheet()
	spread.add_child(left.get_parent())
	var spine := ColorRect.new()
	spine.color = Color(0.02, 0.015, 0.015, 0.9)
	spine.custom_minimum_size = Vector2(6, 0)
	spread.add_child(spine)
	right = _sheet()
	spread.add_child(right.get_parent())
	next_btn = UIKit.button(">", func(): flip(1), 26, Vector2(54, 90))
	next_btn.name = "Next"
	next_btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	mid.add_child(next_btn)
	# the page's progress
	var foot := HBoxContainer.new()
	foot.add_theme_constant_override("separation", 12)
	v.add_child(foot)
	title = UIKit.title_label("", 26 if compact else 30, UIKit.BONE)
	foot.add_child(title)
	var pv := VBoxContainer.new()
	pv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pv.add_theme_constant_override("separation", 0)
	foot.add_child(pv)
	prog_lbl = UIKit.label("", 14, UIKit.INK)
	prog_lbl.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS  # (the set bonus line on a phone)
	pv.add_child(prog_lbl)
	prog_bar = UIKit.bar("gold", 12)
	pv.add_child(prog_bar)
	sheet_lbl = UIKit.label("", 14, UIKit.DIM)
	sheet_lbl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	foot.add_child(sheet_lbl)
	if page_id == "" or BinderRules.page_def(page_id).is_empty():
		page_id = _first_page()
	_tabs()
	show_page(page_id)
	UIKit.sfx("flip", -6.0)


func _sheet() -> GridContainer:
	var pc := PanelContainer.new()
	pc.add_theme_stylebox_override("panel", UIKit.sbt("inset_dark", 3, Vector4(8, 8, 8, 8)))
	var g := GridContainer.new()
	g.columns = COLS
	g.add_theme_constant_override("h_separation", 8)
	g.add_theme_constant_override("v_separation", 8)
	pc.add_child(g)
	return g


## The first chapter with something in it (else the first).
func _first_page() -> String:
	for P in BinderRules.pages():
		if int(BinderRules.page_progress(p, str(P["id"]))["have"]) > 0:
			return str(P["id"])
	return str(BinderRules.pages()[0]["id"])


func _tabs() -> void:
	UIKit.clear(tabs)
	var have := 0
	var total := 0
	for P in BinderRules.pages():
		var pid := str(P["id"])
		var pr := BinderRules.page_progress(p, pid)
		have += int(pr["have"])
		total += int(pr["total"])
		if str(P.get("kind", "")) == "army" and int(pr["have"]) == 0 and pid != page_id:
			continue  # an army you haven't taken cards from yet: no tab (its cards still count in the total)
		var nm := str(P.get("name", pid))
		if str(P.get("kind", "")) == "troops":
			nm = nm.get_slice(":", 0)
		if compact and nm.length() > 14:
			nm = nm.split(" ")[-1]
		var b := UIKit.style(UIKit.button("%s%s %d/%d" % ["", nm, int(pr["have"]), int(pr["total"])],
			func(): show_page(pid), 14, Vector2(0, 40)), "tab_on" if pid == page_id else "tab")
		b.name = "Tab_" + pid
		tabs.add_child(b)
	var tv := BinderRules.total_variants(Data, p)
	total_lbl.text = "%d / %d cards · %d / %d variants" % [have, total, tv.x, tv.y]


func per_sheet() -> int:
	return COLS * rows


func sheets() -> int:
	var n: int = (BinderRules.page_def(page_id).get("slots", []) as Array).size()
	return maxi(1, int(ceil(n / float(per_sheet() * 2))))


func show_page(pid: String) -> void:
	if pid != page_id:
		sheet = 0
		UIKit.sfx("flip", -8.0)
	page_id = pid
	for b in tabs.get_children():
		UIKit.style(b, "tab_on" if b.name == "Tab_" + pid else "tab")
	var P := BinderRules.page_def(pid)
	var pr := BinderRules.page_progress(p, pid)
	title.text = str(P.get("name", pid)).to_upper()
	prog_lbl.text = "%d / %d%s" % [int(pr["have"]), int(pr["total"]), " · page complete" if pr["complete"] else ""]
	if str(P.get("kind", "")) == "troops" and int(pr["total"]) > 0:
		# an age's set makes its troops stronger in every run (BinderRules.set_bonus_pct)
		var an := BinderRules.age_name(pid)
		prog_lbl.text = "%d / %d · %s set: %d%% — %s troops +%d%%" % [int(pr["have"]), int(pr["total"]), an,
			int(round(100.0 * int(pr["have"]) / int(pr["total"]))), an, BinderRules.set_bonus_pct(pr)]
	prog_bar.max_value = maxi(1, int(pr["total"]))
	prog_bar.value = int(pr["have"])
	_page_vars = BinderRules.page_variants(Data, p, pid)
	_fill()


func _fill() -> void:
	var slots: Array = BinderRules.page_def(page_id).get("slots", [])
	var n := per_sheet()
	var base := sheet * n * 2
	for side in 2:
		var g: GridContainer = left if side == 0 else right
		UIKit.clear(g)
		for i in n:
			var idx := base + side * n + i
			g.add_child(_pocket(str(slots[idx]) if idx < slots.size() else "", idx))
	sheet_lbl.text = "Variants %d / %d · Sheet %d / %d" % [_page_vars.x, _page_vars.y, sheet + 1, sheets()]
	prev_btn.disabled = sheet <= 0
	next_btn.disabled = sheet >= sheets() - 1


## The card a binder slot holds, in rarity r: "recruit:<id>", "monster:<id>", "commander:<army>@<art id>",
## "faction:<army>:<unit>" (drawn in the colours of the army's first stage; an old "@<art id>" is still read). Art ids:
## CampaignAges.
static func slot_card(slot: String, r: String) -> Dictionary:
	var at := slot.find(":")
	if at < 0:
		return {}
	var src := slot.substr(0, at)
	var rest := slot.substr(at + 1)
	var stage := -1
	if rest.contains("@"):
		stage = int(rest.get_slice("@", 1))
		rest = rest.get_slice("@", 0)
	var c := {}
	match src:
		"recruit":
			if not Data.deck_rec["units"].has(rest):
				return {}
			if str(Data.deck_rec["units"][rest].get("src", "")) == "monster":
				# a Warband soldier in the recruit pool: drawn as its monster card
				if not Data.deck_m.has(rest):
					return {}
				c = DeckCards.make(Data, "monster", rest, 0, r)
			else:
				c = DeckCards.make(Data, "recruit", rest, 0, r)
		"monster":
			if not Data.deck_m.has(rest):
				return {}
			c = DeckCards.make(Data, "monster", rest, 0, r)
		"commander":
			if not Data.deck_f.has(rest):
				return {}
			c = DeckCards.make(Data, "commander", rest, 0, r)
		"faction":
			var army := rest.get_slice(":", 0)
			if not Data.deck_f.has(army):
				return {}
			c = DeckCards.make(Data, "faction", army, int(rest.get_slice(":", 1)), r)
			if stage < 0:
				var st: Array = BinderRules.page_def("army_" + army).get("stages", [])
				stage = CampaignAges.skin_of(int(st[0])) if not st.is_empty() else -1
		_:
			return {}
	if stage > 0:
		c["skin"] = stage
		var on := CampaignAges.stage_of_skin(stage)
		c["stage"] = on if on > 0 else stage
		c["age"] = CampaignAges.age_of_skin(stage)
	return c


func _pocket(slot: String, idx: int) -> Control:
	var sz := Vector2(60, 84) * k
	var pocket := Control.new()
	pocket.custom_minimum_size = sz
	if slot == "":
		var blank := Panel.new()
		blank.add_theme_stylebox_override("panel", UIKit.box(Color(0.04, 0.035, 0.04, 0.5), Color(0.14, 0.11, 0.09), 1, 4, 0))
		blank.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		blank.mouse_filter = Control.MOUSE_FILTER_IGNORE
		pocket.add_child(blank)
		pocket.mouse_filter = Control.MOUSE_FILTER_IGNORE
		return pocket
	var e := BinderRules.entry(p, slot)
	pocket.name = "Slot_%d" % idx
	pocket.set_meta("slot", slot)
	# a tap opens the card's variants (BinderInspect)
	pocket.gui_input.connect(func(ev: InputEvent):
		if ev is InputEventMouseButton and ev.pressed and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			inspect(slot))
	pocket.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	var vc := BinderRules.variant_count(Data, p, slot)
	if not e.is_empty():
		var best := str(e.get("best", "common")) if str(e.get("best", "")) != "" else "common"
		var card := slot_card(slot, best)
		if card.is_empty():
			return pocket
		if str(e.get("fin", "")) != "":
			card["fin"] = str(e["fin"])
		if CardFinish.honoured(e):
			card["hon"] = str(e.get("hon", ""))
			card["val"] = bool(e.get("val", false))
		if show_models:
			_model_pocket(pocket, card, true, (Data as DataDB).rarity_color(best))
		else:
			var cv := DeckCardView.new().setup(card, k, true)
			cv.name = "Card"
			cv.hover_lenti = true  # the lenticular print while the pointer is over it
			cv.clicked.connect(inspect.bind(slot))
			pocket.add_child(cv)
		if int(e.get("n", 1)) > 1:
			var nl := UIKit.label("×%d" % int(e["n"]), 13, UIKit.GOLD)
			nl.position = Vector2(sz.x - 30, sz.y - 22)
			nl.mouse_filter = Control.MOUSE_FILTER_IGNORE
			pocket.add_child(nl)
		pocket.add_child(_badge(vc))
		return pocket
	# an empty pocket: the unit's 3D model as a silhouette in the dark
	var card2 := slot_card(slot, "common")
	_model_pocket(pocket, card2, false, Color(0.25, 0.2, 0.16))
	var q := UIKit.label("#%d" % (idx + 1), 13, Color(0.45, 0.4, 0.36), HORIZONTAL_ALIGNMENT_CENTER)
	q.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	q.offset_top = -20
	q.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pocket.add_child(q)
	var V := BinderRules.variants(Data, p, slot)
	if not V.is_empty():
		pocket.tooltip_text = "Not yet found. %s" % str(V[0]["hint"])
	return pocket


## A pocket showing the unit's 3D model (UnitPortrait's smooth still: rendered once per model and kept for the session,
## only for the pockets on the open spread): in colour on a plinth when held, a black silhouette when not.
func _model_pocket(pocket: Control, card: Dictionary, have: bool, edge: Color) -> void:
	var sz := pocket.custom_minimum_size
	var bg := Panel.new()
	bg.add_theme_stylebox_override("panel", UIKit.box(Color(0.07, 0.06, 0.065, 0.95) if have else Color(0.05, 0.045, 0.05, 0.95),
		edge, 2, 4, 0))
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pocket.add_child(bg)
	if card.is_empty():
		return
	if have:
		var glow := ColorRect.new()
		glow.color = Color(edge, 0.16)
		glow.position = Vector2(3, sz.y * 0.62)
		glow.size = Vector2(sz.x - 6, sz.y * 0.38 - 3)
		glow.mouse_filter = Control.MOUSE_FILTER_IGNORE
		pocket.add_child(glow)
	var pr := PortraitRect.new().setup(card, sz.x * 0.98 / UnitPortrait.CELL, "still", -1, true)
	pr.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	pr.offset_top = 14 if have else 4
	pr.offset_bottom = -16 if have else -18
	if not have:
		# a silhouette: a dark fill clipped to the model's own shape
		pr.clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
		var ink := ColorRect.new()
		ink.color = Color(0.015, 0.012, 0.014)
		ink.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		ink.mouse_filter = Control.MOUSE_FILTER_IGNORE
		pr.add_child(ink)
		pr.modulate = Color(1, 1, 1, 0.9)
	pocket.add_child(pr)
	if have:
		var nm := DeckCards.title(Data, card)
		var nl := UIKit.label(nm.get_slice(": ", nm.get_slice_count(": ") - 1), 11 if compact else 13, UIKit.BONE,
			HORIZONTAL_ALIGNMENT_CENTER)
		nl.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
		nl.offset_left = 3
		nl.offset_right = -3
		nl.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		nl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		pocket.add_child(nl)


## The pocket's variant count (held / possible), bottom left: gold once every variant is held.
func _badge(vc: Vector2i) -> Control:
	var full := vc.x >= vc.y and vc.y > 0
	var pc := PanelContainer.new()
	var bx := UIKit.box(Color(0.03, 0.025, 0.03, 0.85), UIKit.GOLD if full else Color(0.35, 0.3, 0.25), 1, 3, 0)
	bx.content_margin_left = 3
	bx.content_margin_right = 3
	pc.add_theme_stylebox_override("panel", bx)
	pc.add_child(UIKit.label("%d/%d" % [vc.x, vc.y], 10 if compact else 12, UIKit.GOLD if full else UIKit.INK))
	# centred on the pocket's lower edge, half in the gap below it (clear of the card's text)
	pc.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	pc.grow_horizontal = Control.GROW_DIRECTION_BOTH
	pc.grow_vertical = Control.GROW_DIRECTION_BOTH
	pc.offset_top = -4
	pc.offset_bottom = 4
	pc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pc.name = "Variants"
	pc.tooltip_text = "Variants held: rarities, honour finishes and Valour"
	return pc


## A card's variants up close (BinderInspect): every rarity, honour finish and Valour it can come in.
func inspect(slot: String) -> void:
	if _insp != null or _flipping:
		return
	UIKit.sfx("flip", -8.0)
	_insp = BinderInspect.new().setup(p, slot)
	_insp.name = "Inspect"
	_insp.closed.connect(close_inspect)
	add_child(_insp)


func close_inspect() -> void:
	if _insp == null:
		return
	_insp.queue_free()
	_insp = null


func pick_variant(i: int) -> void:
	if _insp != null:
		_insp.pick_variant(i)


## Cards or their 3D models in the pockets.
func toggle_models() -> void:
	show_models = not show_models
	UIKit.style(model_btn, "tab_on" if show_models else "tab")
	_fill()


## Turn the page: the sheets fold to the spine and open on the next spread.
func flip(d: int) -> void:
	var to := clampi(sheet + d, 0, sheets() - 1)
	if to == sheet or _flipping:
		return
	_flipping = true
	UIKit.sfx("flip", -4.0)
	var lp: Control = left.get_parent()
	var rp: Control = right.get_parent()
	lp.pivot_offset = Vector2(lp.size.x, lp.size.y / 2.0)
	rp.pivot_offset = Vector2(0, rp.size.y / 2.0)
	var folding: Control = rp if d > 0 else lp
	var tw := create_tween()
	tw.tween_property(folding, "scale:x", 0.0, 0.16).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	tw.parallel().tween_property(folding, "modulate", Color(0.5, 0.45, 0.4), 0.16)
	tw.tween_callback(func():
		sheet = to
		_fill()
		folding.scale.x = 1.0
		folding.modulate = Color.WHITE
		var other: Control = lp if d > 0 else rp
		other.scale.x = 0.0
		other.modulate = Color(0.5, 0.45, 0.4))
	tw.tween_property(lp if d > 0 else rp, "scale:x", 1.0, 0.18).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(lp if d > 0 else rp, "modulate", Color.WHITE, 0.18)
	tw.tween_callback(func(): _flipping = false)


func _unhandled_input(e: InputEvent) -> void:
	if _insp != null:
		return  # the inspector has the keys
	if e is InputEventKey and e.pressed:
		match (e as InputEventKey).keycode:
			KEY_LEFT:
				flip(-1)
			KEY_RIGHT:
				flip(1)
			KEY_ESCAPE:
				closed.emit()
	# swipe to turn
	if e is InputEventScreenDrag and absf((e as InputEventScreenDrag).relative.x) > 18.0:
		flip(-1 if (e as InputEventScreenDrag).relative.x > 0 else 1)
