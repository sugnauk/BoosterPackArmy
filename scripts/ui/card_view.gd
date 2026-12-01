class_name CardView
extends Control
## A card drawn from the 60x84 pixel frame at an integer-ish scale.
## Card art is a lit portrait of the soldier itself, so the card and the unit on the map are the
## same character. Rarity has a shape gem as well as a colour, so it never relies on colour alone.

signal tapped(view: CardView)

const BASE := Vector2(60, 84)

var card: Dictionary = {}
var s := 2.0
var face_up := true
var _frame: TextureRect
var _art: TextureRect
var _holo: ColorRect
var _name: Label
var _nick: Label
var _stats: Label
var _ability: Label
var _badge: TextureRect
var _scars: HBoxContainer
var _back: TextureRect
var _dead: TextureRect
var _sel: Panel
var _new: TextureRect
var _gem: TextureRect


## Leaders are printed on a bigger card. Pass oversize = false where a uniform grid matters.
const LEADER_SCALE := 1.3


func setup(card_: Dictionary, scale_: float = 2.0, oversize: bool = true) -> CardView:
	card = card_
	s = scale_ * (LEADER_SCALE if card.get("lead", false) and oversize else 1.0)
	custom_minimum_size = BASE * s
	size = custom_minimum_size
	pivot_offset = size / 2.0
	mouse_filter = Control.MOUSE_FILTER_STOP
	_build()
	return self


func _build() -> void:
	UIKit.clear(self)
	var t: Dictionary = Data.type_def(card["t"])
	var rar: String = t.get("rarity", "common")
	_sel = Panel.new()
	_sel.add_theme_stylebox_override("panel", UIKit.box(Color(0, 0, 0, 0), UIKit.GOLD, int(maxf(2.0, s * 1.5)), int(6 * s / 2), 0))
	_sel.position = Vector2(-3, -3) * s / 2.0 - Vector2(2, 2)
	_sel.size = size + Vector2(6, 6) * s / 2.0 + Vector2(4, 4)
	_sel.visible = false
	_sel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_sel)
	var frame_path := "res://assets/gen/cards/frame_gilded.png" if card.get("gild", false) else "res://assets/gen/cards/frame_%s.png" % rar
	_frame = UIKit.tex_rect(UIKit.tex(frame_path), s)
	add_child(_frame)
	_art = UIKit.tex_rect(UIKit.portrait(card["t"]), s)
	_art.position = Vector2(5, 5) * s
	add_child(_art)
	if int(card.get("sc", 0)) >= 1:
		var scar := UIKit.tex_rect(UIKit.tex("res://assets/gen/cards/scar.png"), s)
		scar.position = Vector2(5, 5) * s
		scar.modulate.a = 0.4 + 0.2 * int(card["sc"])
		add_child(scar)
	_gem = UIKit.tex_rect(UIKit.gem(rar), s * 0.9)
	_gem.position = Vector2(60 - 16, 37) * s
	add_child(_gem)
	var fs := int(round(5.2 * s))
	_name = _text(t.get("name", "?"), fs, Color(0.16, 0.1, 0.08), Vector2(5, 50), 50)
	_nick = _text(card.get("n", "") + (" (prisoner)" if card.get("captured", false) else ""), int(round(4.4 * s)), Color(0.38, 0.3, 0.26), Vector2(5, 57), 50)
	_stats = _text("", int(round(5.4 * s)), Color(0.16, 0.1, 0.08), Vector2(5, 64.5), 50)
	var ab := String(t.get("ability", "")).to_upper()
	if t.get("night", false):
		ab += " · NIGHT"
	if t.get("mounted", false):
		ab += " · MOUNTED"
	if card.get("fin", "") != "":
		ab = String(card["fin"]).to_upper() + " · " + ab
	_ability = _text(ab, int(round(4.2 * s)), Data.rarity_color(rar).darkened(0.45), Vector2(5, 72), 50)
	var st := BattleRules.card_stats(Data, card)
	set_stats(int(st["hp"]), int(st["hp"]), int(st["atk"]))
	var fm := UIKit.finish_material(card.get("fin", ""))
	if fm:
		_holo = ColorRect.new()
		_holo.material = fm
		_holo.position = Vector2(2, 2) * s
		_holo.size = (BASE - Vector2(4, 4)) * s
		_holo.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(_holo)
	if card.get("lead", false):
		var ribbon := ColorRect.new()
		ribbon.color = Color(0.55, 0.12, 0.1, 0.92)
		ribbon.position = Vector2(5, 5) * s
		ribbon.size = Vector2(50, 7) * s
		ribbon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(ribbon)
		var rl := _text("LEADER", int(round(4.6 * s)), UIKit.GOLD, Vector2(5, 8.5), 50)
		rl.add_theme_color_override("font_outline_color", Color(0, 0, 0))
		rl.add_theme_constant_override("outline_size", 3)
		_badge = UIKit.tex_rect(UIKit.icon("crown"), s * 0.9)
		_badge.position = Vector2(6, 5.5) * s
		add_child(_badge)
	_scars = HBoxContainer.new()
	_scars.add_theme_constant_override("separation", 0)
	_scars.position = Vector2(6, 40) * s
	_scars.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_scars)
	for i in int(card.get("sc", 0)):
		_scars.add_child(UIKit.tex_rect(UIKit.icon("star"), s * 0.6))
	_new = UIKit.tex_rect(UIKit.tex("res://assets/gen/cards/new_stamp.png"), s)
	_new.position = Vector2(30, 32) * s
	_new.rotation = -0.25
	_new.visible = false
	var nl := Label.new()
	nl.text = "NEW!"
	nl.add_theme_font_size_override("font_size", int(6 * s))
	nl.add_theme_color_override("font_color", Color(1, 0.95, 0.85))
	nl.position = Vector2(2, -2) * s
	nl.size = Vector2(28, 14) * s
	nl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_new.add_child(nl)
	add_child(_new)
	_back = UIKit.tex_rect(UIKit.tex("res://assets/gen/cards/back.png"), s)
	_back.visible = not face_up
	add_child(_back)
	_dead = UIKit.tex_rect(UIKit.icon("skull"), s * 2.0)
	_dead.position = (size - _dead.size) / 2.0
	_dead.visible = false
	add_child(_dead)


func _text(txt: String, fs: int, col: Color, at: Vector2, w: float) -> Label:
	var l := Label.new()
	l.text = txt
	l.add_theme_font_size_override("font_size", fs)
	l.add_theme_color_override("font_color", col)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.position = at * s + Vector2(0, -fs * 0.35)
	l.size = Vector2(w * s, fs + 4)
	l.clip_text = true
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	return l


func set_stats(hp: int, max_hp: int, atk: int) -> void:
	_stats.text = "ATK %d   HP %d/%d" % [atk, hp, max_hp] if hp != max_hp else "ATK %d   HP %d" % [atk, hp]
	_stats.add_theme_color_override("font_color", Color(0.7, 0.1, 0.1) if hp < max_hp else Color(0.16, 0.1, 0.08))


func set_face_up(up: bool) -> void:
	face_up = up
	if _back:
		_back.visible = not up
	if _holo:
		_holo.visible = up
	if _badge:
		_badge.visible = up


func show_new() -> void:
	_new.visible = true
	_new.scale = Vector2(2.2, 2.2)
	create_tween().tween_property(_new, "scale", Vector2.ONE, 0.18).set_trans(Tween.TRANS_BACK)


func set_selected(on: bool) -> void:
	_sel.visible = on


func set_dead() -> void:
	modulate = Color(0.45, 0.42, 0.45)
	_dead.visible = true


func set_frame(_frame_i: int) -> void:
	pass  # portraits are still images; the map and battle lines animate the sprite


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		tapped.emit(self)
		accept_event()
