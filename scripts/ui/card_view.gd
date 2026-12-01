class_name CardView
extends Control
## A card drawn from the 60x84 pixel frame at an integer-ish scale.
## Card art is the soldier sprite itself, so the card and the unit on the map are the same character.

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


func setup(card_: Dictionary, scale_: float = 2.0) -> CardView:
	card = card_
	s = scale_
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
	_frame = UIKit.tex_rect(UIKit.tex("res://assets/gen/cards/frame_%s.png" % rar), s)
	add_child(_frame)
	var usize: int = Data.unit_size(card["t"])
	var k := 2.0 if usize <= 16 else (1.5 if usize <= 24 else 1.25)
	_art = UIKit.tex_rect(UIKit.unit_frame(card["t"], 0, usize), s * k)
	var window := Rect2(Vector2(5, 5) * s, Vector2(50, 43) * s)
	_art.position = window.position + (window.size - _art.size) / 2.0 + Vector2(0, 2 * s)
	add_child(_art)
	var fs := int(round(5.2 * s))
	_name = _text(t.get("name", "?"), fs, Color(0.16, 0.1, 0.08), Vector2(5, 50), 50)
	_nick = _text(card.get("n", ""), int(round(4.4 * s)), Color(0.38, 0.3, 0.26), Vector2(5, 57), 50)
	_stats = _text("", int(round(5.4 * s)), Color(0.16, 0.1, 0.08), Vector2(5, 64.5), 50)
	_ability = _text(String(t.get("ability", "")).to_upper(), int(round(4.2 * s)), Data.rarity_color(rar).darkened(0.45), Vector2(5, 72), 50)
	set_stats(int(BattleRules.card_stats(Data, card)["hp"]), int(BattleRules.card_stats(Data, card)["hp"]), int(BattleRules.card_stats(Data, card)["atk"]))
	if card.get("holo", false):
		_holo = ColorRect.new()
		_holo.material = UIKit.holo_material()
		_holo.position = Vector2(2, 2) * s
		_holo.size = (BASE - Vector2(4, 4)) * s
		_holo.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(_holo)
		_badge = UIKit.tex_rect(UIKit.icon("crown"), s * 1.2)
		_badge.position = Vector2(2, 1) * s
		add_child(_badge)
	_scars = HBoxContainer.new()
	_scars.add_theme_constant_override("separation", 0)
	_scars.position = Vector2(40, 6) * s
	_scars.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_scars)
	for i in int(card.get("sc", 0)):
		_scars.add_child(UIKit.tex_rect(UIKit.icon("star"), s * 0.6))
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


func set_selected(on: bool) -> void:
	_sel.visible = on


func set_dead() -> void:
	modulate = Color(0.45, 0.42, 0.45)
	_dead.visible = true


func set_frame(frame: int) -> void:
	var usize: int = Data.unit_size(card["t"])
	_art.texture = UIKit.unit_frame(card["t"], frame, usize)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		tapped.emit(self)
		accept_event()
