class_name BattleCommands
extends Control
## The commander's commands in the fight (docs/tactical_design_v2.md sections 11.3 and 17.3): four buttons with charge
## pips (Re-order, Call Reserves, Hold the Line, Rally; keys 5-8) and the horn (H) that releases every battalion set
## to move On signal. Re-order and Call Reserves open the tactical map (TacticalMap): the battle pauses while you pick a
## battalion and draw its new route. Built on the field when the battle starts; it frees itself when the field moves on
## to a new battle (DeckField.bctl changes).

var F: DeckField
var ctl: BattalionCtl
var layer: CanvasLayer
var row: HBoxContainer
var btns := {}  # id -> {btn, pips: Label}
var _t := 0.0
var _k := 1.0
var tmap: TacticalMap


static func attach(field: DeckField, c: BattalionCtl) -> BattleCommands:
	var bc := BattleCommands.new()
	bc.F = field
	bc.ctl = c
	bc.layer = CanvasLayer.new()
	bc.layer.layer = 12
	field.add_child(bc.layer)
	bc.layer.add_child(bc)
	return bc


func _ready() -> void:
	_k = UIKit.screen_k()
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	UIKit.use("battle")
	row = HBoxContainer.new()
	row.add_theme_constant_override("separation", int(4 * _k))
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(row)
	var defs: Array = ctl.T["commander"]["commands"].duplicate()
	defs.append({"id": "horn", "name": "Horn", "key": "H", "charges": 1, "icon": "morale"})
	for d in defs:
		var id := str(d["id"])
		var b := Button.new()
		b.custom_minimum_size = Vector2(56.0, 50.0) * _k
		b.focus_mode = Control.FOCUS_NONE
		UIKit.style(b, "normal")
		b.tooltip_text = "%s (%s): %s" % [d["name"], d["key"], str(d.get("desc", ctl.T["commander"]["horn"]["desc"]))]
		var v := VBoxContainer.new()
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		v.add_theme_constant_override("separation", -4)
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		b.add_child(v)
		var l := UIKit.label(str(d["name"]).split(" ")[0] if id != "reserves" else "Reserves", 14, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(l)
		var pips := UIKit.label("", 14, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
		pips.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(pips)
		b.pressed.connect(use.bind(id))
		row.add_child(b)
		btns[id] = {"btn": b, "pips": pips, "key": str(d["key"])}
	_refresh()
	ShadowTwin.watch(self)  # (the labels' drop shadows in a few draw calls, not two a letter)


func _process(dt: float) -> void:
	if not is_instance_valid(F) or F.bctl != ctl:
		layer.queue_free()
		return
	visible = F.state == "battle" and F.hud.visible and not ctl.bats.is_empty() and not F.has_meta("commander")  # from two boxes; [slice C] its orders instead
	if not visible:
		return
	var vs := get_viewport_rect().size
	row.position = Vector2(vs.x - row.size.x - 10.0 * _k, 64.0 * _k)
	_t -= dt
	if _t <= 0.0:
		_t = 0.2
		_refresh()


func _refresh() -> void:
	for id in btns:
		var B: Dictionary = btns[id]
		var b: Button = B["btn"]
		var ok := ctl.can(id) if id != "horn" else (not ctl.horn and ctl.bats.any(func(s): return str(s["state"]) == "wait" and str(s["trigger"]["kind"]) == "signal"))
		b.disabled = not ok
		var n := int(ctl.charges.get(id, 0)) if id != "horn" else (0 if ctl.horn else 1)
		var txt := "%s  ×%d" % [B["key"], n] if id != "horn" else str(B["key"])
		if id != "horn" and ctl.gap > 0.0 and n > 0:
			txt = "%s %ds" % [B["key"], int(ceil(ctl.gap))]
		(B["pips"] as Label).text = txt


func use(id: String) -> void:
	if F.state != "battle":
		return
	match id:
		"reorder", "reserves":
			if ctl.can(id):
				open_map(id)
		"hold":
			if ctl.hold_line():
				Sound.sfx("drum", -4.0)
		"rally":
			if ctl.rally():
				Sound.sfx("horn", -6.0)
		"horn":
			if ctl.sound_horn():
				Sound.sfx(Sound.of_era("signal"), -5.0, 0.0)  # the era's signal: horns, drum and fife, whistles
	_refresh()


func open_map(mode: String) -> TacticalMap:
	if tmap and is_instance_valid(tmap):
		return tmap
	tmap = TacticalMap.new()
	tmap.F = F
	tmap.ctl = ctl
	tmap.mode = mode
	tmap.closed.connect(func():
		tmap = null
		_refresh())
	add_child(tmap)
	return tmap


func _unhandled_input(e: InputEvent) -> void:
	if F.state != "battle" or not (e is InputEventKey) or not e.pressed or e.echo or F.has_meta("commander"):
		return
	var key := OS.get_keycode_string((e as InputEventKey).physical_keycode)
	for id in btns:
		if str(btns[id]["key"]) == key:
			use(id)
			get_viewport().set_input_as_handled()
			return
