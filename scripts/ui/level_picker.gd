class_name LevelPicker
extends Control
## [level test] The wave picker (LevelTest): every campaign stage by age, plus a few Endless waves, each with its title,
## the army, a boss marker and the kind of map; "Auto army" (default) or "Build it myself"; pick one to start a test run
## there. Full screen over the title; scrolls on a phone.

signal chosen(wave: int, auto: bool)
signal closed

var auto := true
var _auto_btn: Button
var _self_btn: Button


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	UIKit.region(self, "plan")
	var bg := ColorRect.new()
	bg.color = Color(0.05, 0.04, 0.04, 0.97)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var phone := get_viewport_rect().size.x < 1000.0
	var m := MarginContainer.new()
	m.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]:
		m.add_theme_constant_override("margin_" + side, 10 if phone else 24)
	add_child(m)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	m.add_child(v)
	# the head: title, the army choice, back
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", 10)
	v.add_child(head)
	var t := UIKit.title_label("LEVEL TEST", 26 if phone else 32, UIKit.GOLD)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(t)
	_auto_btn = UIKit.button("Auto army", _set_auto.bind(true), 16, Vector2(150, 44))
	_auto_btn.name = "Auto"
	head.add_child(_auto_btn)
	_self_btn = UIKit.button("Build it myself", _set_auto.bind(false), 16, Vector2(170, 44))
	_self_btn.name = "Build"
	head.add_child(_self_btn)
	var back := UIKit.style(UIKit.button("Back", func(): closed.emit(), 16, Vector2(110, 44)), "primary")
	back.name = "Back"
	head.add_child(back)
	var note := UIKit.label("Start a practice run at any wave, as if you had won your way there. Test runs are never saved: no Binder, records or unlocks.", 14, UIKit.DIM)
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(note)
	var sc := ScrollContainer.new()
	sc.name = "Scroll"
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	v.add_child(sc)
	var list := VBoxContainer.new()
	list.name = "List"
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 6)
	sc.add_child(list)
	for G in LevelTest.catalogue(Data):
		list.add_child(UIKit.label(str(G["name"]).to_upper(), 18, UIKit.GOLD))
		var grid := GridContainer.new()
		grid.columns = 2 if phone else 3
		grid.add_theme_constant_override("h_separation", 6)
		grid.add_theme_constant_override("v_separation", 6)
		list.add_child(grid)
		for S in G["stages"]:
			grid.add_child(_stage_btn(S, phone))
	_set_auto(true)


func _stage_btn(S: Dictionary, phone: bool) -> Button:
	var w := int(S["w"])
	var b := UIKit.button("", func(): chosen.emit(w, auto), 13, Vector2(0, 62))
	b.name = "W%d" % w
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.clip_contents = true
	var boss := str(S["boss"]) != ""
	b.tooltip_text = str(S["ref"])
	var vb := VBoxContainer.new()
	vb.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vb.offset_left = 8
	vb.offset_right = -8
	vb.alignment = BoxContainer.ALIGNMENT_CENTER
	vb.add_theme_constant_override("separation", 0)
	vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(vb)
	var l1 := UIKit.label("%d  %s%s" % [w, str(S["title"]), "   [BOSS]" if boss else ""], 14 if phone else 15, UIKit.RED.lightened(0.3) if boss else UIKit.INK)
	l1.clip_text = true
	l1.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(l1)
	var sub := "%s  ·  %s" % [str(S["army"]), str(S["arch_name"])]
	if boss:
		sub += "  ·  " + str(S["boss"])
	var l2 := UIKit.label(sub, 12, UIKit.DIM)
	l2.clip_text = true
	l2.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(l2)
	return b


func _set_auto(on: bool) -> void:
	auto = on
	UIKit.style(_auto_btn, "tab_on" if on else "tab")
	UIKit.style(_self_btn, "tab" if on else "tab_on")
