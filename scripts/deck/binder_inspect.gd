class_name BinderInspect
extends Control
## One Binder card up close, with every variant it can come in (BinderRules.variants): its rarities, its honour finishes
## and Valour, as a strip of chips. The card shows in the variant picked: held ones in full, the rest dimmed behind a
## "not yet found" plate with where they drop. Beside it the unit's 3D model turns on its own (one small live viewport
## while the inspector is open, KingPixelView; drag to turn it), a black silhouette until you hold the card.
## Cosmetic only. Arrows or the chips pick a variant; Esc or Back closes.

signal closed

var p: Dictionary
var slot := ""
var V: Array = []
var e: Dictionary = {}
var idx := 0
var k := 3.0
var compact := false
var card_box: Control
var chips: Array = []
var sel_lbl: Label
var hint_lbl: Label
var spin: KingPixelView = null
var _drag := false


func setup(profile: Dictionary, slot_: String) -> BinderInspect:
	p = profile
	slot = slot_
	return self


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	e = BinderRules.entry(p, slot)
	V = BinderRules.variants(Data, p, slot)
	var vs := get_viewport_rect().size
	compact = vs.y < 560.0
	var dim := ColorRect.new()
	dim.color = Color(0.02, 0.015, 0.02, 0.97)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var row := HBoxContainer.new()
	row.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var m := 10.0 if compact else 24.0
	row.offset_left = m
	row.offset_right = -m
	row.offset_top = m
	row.offset_bottom = -m
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12 if compact else 22)
	add_child(row)
	# the card, as large as the screen allows
	k = clampf(floorf((vs.y - 2.0 * m) / 84.0 * 10.0) / 10.0, 2.0, 5.0)
	k = minf(k, floorf(vs.x * 0.3 / 60.0 * 10.0) / 10.0)
	card_box = Control.new()
	card_box.custom_minimum_size = Vector2(60, 84) * k
	card_box.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(card_box)
	# the unit's 3D model, turning
	var base := Binder.slot_card(slot, "common")
	var key := UnitPortrait.key_for(base)
	var sw := int(clampf(vs.x - 60 * k - 420.0 - 4.0 * m, 0.0, 240.0))
	if UnitPortrait.available() and key != "" and sw >= 110:
		spin = KingPixelView.new(Vector2i(sw, int(minf(sw * 1.3, 84.0 * k))), 2.0)
		spin.spin = 0.9
		var M := Units3D.model(key)
		var I := Units3D.info(key)
		var h := maxf(0.3, float(I.get("height", 1.0)))
		var rad := maxf(0.2, float(I.get("radius", 0.3)))
		var dp: Array = I.get("depth", [-0.4, 0.4])
		var deep := maxf(rad, maxf(absf(float(dp[0])), absf(float(dp[1]))))
		var wide := 2.0 * float(spin.size.x) / float(spin.size.y)
		var fit := minf(2.0 * 0.82 / h, wide * 0.9 / (2.0 * deep))
		spin.crowd.add(key, Vector3.ZERO, spin.yaw, fit / float(M["k"]), Units3D.IDLE, Color.WHITE, 0.0)
		var sr := KingPixelView.rect(spin, 1.0, true)
		sr.name = "Model"
		sr.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		sr.mouse_filter = Control.MOUSE_FILTER_STOP
		sr.mouse_default_cursor_shape = Control.CURSOR_DRAG
		sr.gui_input.connect(_spin_input)
		if e.is_empty():
			sr.modulate = Color(0, 0, 0, 0.92)  # not collected yet: its silhouette
		# a lit stage behind it (the silhouette needs something to stand against)
		var stage := PanelContainer.new()
		var sbx := UIKit.box(Color(0.13, 0.115, 0.12), Color(0.3, 0.25, 0.2), 1, 6, 0)
		sbx.set_content_margin_all(0)
		stage.add_theme_stylebox_override("panel", sbx)
		stage.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		stage.add_child(sr)
		row.add_child(stage)
	# the variants
	var info := VBoxContainer.new()
	info.custom_minimum_size = Vector2(minf(420.0, vs.x - 60 * k - 3.0 * m), 0)
	info.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	info.add_theme_constant_override("separation", 3 if compact else 6)
	row.add_child(info)
	var nm := DeckCards.title(Data, base) if not base.is_empty() else slot
	info.add_child(UIKit.title_label(nm.get_slice(": ", nm.get_slice_count(": ") - 1).to_upper(), 24 if compact else 32, UIKit.GOLD))
	var pg := BinderRules.page_of(slot)
	var cnt := BinderRules.variant_count(Data, p, slot)
	var sub := UIKit.label("%s · variants %d / %d%s" % [str(BinderRules.page_def(pg).get("name", pg)), cnt.x, cnt.y,
		" · complete" if cnt.x == cnt.y and cnt.y > 0 else ""], 13 if compact else 15, UIKit.DIM)
	sub.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	info.add_child(sub)
	var bar := UIKit.bar("gold", 8 if compact else 10)
	bar.max_value = maxi(1, cnt.y)
	bar.value = cnt.x
	info.add_child(bar)
	for sec in [["r", "RARITY"], ["fv", "HONOURS"]]:
		var any := V.any(func(v): return str(sec[0]).contains(str(v["k"])))
		if not any:
			continue
		info.add_child(UIKit.label(str(sec[1]), 12 if compact else 14, UIKit.BONE))
		var flow := HFlowContainer.new()
		flow.add_theme_constant_override("h_separation", 4)
		flow.add_theme_constant_override("v_separation", 4)
		info.add_child(flow)
		for i in V.size():
			if str(sec[0]).contains(str(V[i]["k"])):
				var b := _chip(i)
				flow.add_child(b)
	sel_lbl = UIKit.label("", 16 if compact else 20, UIKit.INK)
	info.add_child(sel_lbl)
	hint_lbl = UIKit.label("", 12 if compact else 14, UIKit.DIM)
	hint_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.add_child(hint_lbl)
	var btns := HBoxContainer.new()
	btns.add_theme_constant_override("separation", 6)
	info.add_child(btns)
	var bh := Vector2(56, 38) if compact else Vector2(64, 46)
	var pv := UIKit.button("<", func(): pick_variant(idx - 1), 20, bh)
	pv.name = "PrevVariant"
	btns.add_child(pv)
	var nx := UIKit.button(">", func(): pick_variant(idx + 1), 20, bh)
	nx.name = "NextVariant"
	btns.add_child(nx)
	var bk := UIKit.style(UIKit.button("Back", func(): closed.emit(), 17, Vector2(120, bh.y)), "primary")
	bk.name = "Back"
	btns.add_child(bk)
	# open on the best variant held (else the first)
	var start := 0
	for i in V.size():
		if BinderRules.holds(e, V[i]) and str(V[i]["k"]) == "r":
			start = i
	pick_variant(start)


## A variant's colour: its rarity's, or its honour tier's.
func _col(v: Dictionary) -> Color:
	var D := CardFinish.data()
	var t := ""
	match str(v["k"]):
		"r":
			return (Data as DataDB).rarity_color(str(v["id"]))
		"f":
			t = str(v.get("tier", "bronze"))
		"v":
			t = "valour"
	var c: Array = D.get("tiers", {}).get(t, {}).get("col", [200, 200, 200])
	return Color8(int(c[0]), int(c[1]), int(c[2]))


func _chip(i: int) -> Button:
	var v: Dictionary = V[i]
	var b := Button.new()
	b.name = "Variant_%d" % i
	b.text = str(v["name"])
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", 12 if compact else 14)
	b.custom_minimum_size = Vector2(0, 30 if compact else 34)
	b.tooltip_text = str(v["hint"])
	b.pressed.connect(func():
		UIKit.sfx("click", -10.0)
		pick_variant(i))
	chips.append(b)
	return b


func _style_chips() -> void:
	for i in chips.size():
		var b: Button = chips[i]
		var v: Dictionary = V[int(str(b.name).get_slice("_", 1))]
		var c := _col(v)
		var have := BinderRules.holds(e, v)
		var on := str(b.name) == "Variant_%d" % idx
		var bg := c.darkened(0.72) if have else Color(0.06, 0.055, 0.06)
		var edge := Color.WHITE if on else (c if have else Color(c, 0.3))
		var bx := UIKit.box(bg, edge, 3 if on else (2 if have else 1), 4, 0)
		bx.content_margin_left = 7
		bx.content_margin_right = 7
		for st in ["normal", "hover", "pressed", "focus", "disabled"]:
			b.add_theme_stylebox_override(st, bx)
		var fc := c.lightened(0.25) if have else Color(0.5, 0.47, 0.45)
		for st in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
			b.add_theme_color_override(st, fc)


## The card in variant i (a finish or Valour on the rarest copy held that can wear it, else the lowest rarity that can).
func card_for(i: int) -> Dictionary:
	var v: Dictionary = V[i]
	var r := str(v["id"])
	if str(v["k"]) != "r":
		var lo := CardFinish.floor_of("valour" if str(v["k"]) == "v" else str(v.get("tier", "bronze")))
		var held_r := BinderRules.held(e, "r")
		var can: Array = V.filter(func(w): return str(w["k"]) == "r" and DeckCards.rar_i(str(w["id"])) >= lo).map(func(w): return str(w["id"]))
		var mine: Array = can.filter(func(x): return held_r.has(x))
		r = str(mine[-1]) if not mine.is_empty() else (str(can[0]) if not can.is_empty() else DeckCards.RAR[maxi(lo, 2)])
	var c := Binder.slot_card(slot, r)
	if c.is_empty():
		return c
	if str(v["k"]) == "f":
		c["hon"] = str(v["id"])
	elif str(v["k"]) == "v":
		c["val"] = true
	return c


func pick_variant(i: int) -> void:
	if V.is_empty():
		return
	idx = wrapi(i, 0, V.size())
	_style_chips()
	var v: Dictionary = V[idx]
	var have := BinderRules.holds(e, v)
	UIKit.clear(card_box)
	var c := card_for(idx)
	if not c.is_empty():
		var cv := DeckCardView.new().setup(c, k, true)
		cv.name = "Card"
		cv.hover_lenti = have
		card_box.add_child(cv)
		if not have:
			var veil := ColorRect.new()
			veil.color = Color(0.02, 0.018, 0.022, 0.78)
			veil.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
			veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
			card_box.add_child(veil)
			var lk := UIKit.title_label("NOT YET\nFOUND", int(7 * k), Color(0.75, 0.7, 0.62), HORIZONTAL_ALIGNMENT_CENTER)
			lk.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
			lk.grow_horizontal = Control.GROW_DIRECTION_BOTH
			lk.grow_vertical = Control.GROW_DIRECTION_BOTH
			lk.mouse_filter = Control.MOUSE_FILTER_IGNORE
			card_box.add_child(lk)
	var kind: String = {"r": "rarity", "f": "honour finish", "v": "Valour"}[str(v["k"])]
	sel_lbl.text = "%s %s · %s" % [str(v["name"]), "" if str(v["k"]) == "v" else kind, "held" if have else "not yet found"]
	sel_lbl.add_theme_color_override("font_color", _col(v).lightened(0.2) if have else UIKit.DIM)
	hint_lbl.text = ("Where it drops: " if not have else "") + str(v["hint"])


func _spin_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		_drag = (ev as InputEventMouseButton).pressed
		spin.spin = 0.0 if _drag else 0.9
		accept_event()
	elif ev is InputEventMouseMotion and _drag:
		spin.turn((ev as InputEventMouseMotion).relative.x * 0.012)
		accept_event()


func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventKey and ev.pressed:
		match (ev as InputEventKey).keycode:
			KEY_LEFT, KEY_UP:
				pick_variant(idx - 1)
			KEY_RIGHT, KEY_DOWN:
				pick_variant(idx + 1)
			KEY_ESCAPE:
				closed.emit()
			_:
				return
		get_viewport().set_input_as_handled()
