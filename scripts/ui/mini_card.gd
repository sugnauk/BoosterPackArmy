class_name MiniCard
extends Control
## Compact battle-line token: the unit sprite, a rarity edge, HP and ATK.

signal tapped(m: MiniCard)

const SIZE := Vector2(74, 92)
var side := 0
var index := 0
var tid := ""
var _sprite: TextureRect
var _hp: Label
var _atk: Label
var _bg: Panel
var _mark: Label
var _usize := 16
var dead := false


func setup(f: Dictionary, side_: int, index_: int) -> MiniCard:
	side = side_
	index = index_
	tid = f["t"]
	custom_minimum_size = SIZE
	size = SIZE
	pivot_offset = SIZE / 2.0
	mouse_filter = Control.MOUSE_FILTER_STOP
	var t: Dictionary = Data.type_def(tid)
	_bg = Panel.new()
	_bg.size = SIZE
	_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bg.add_theme_stylebox_override("panel", UIKit.box(Color(0.12, 0.1, 0.13, 0.95), Data.rarity_color(t["rarity"]), 2, 5, 0))
	add_child(_bg)
	_usize = Data.unit_size(tid)
	var k := 3.0 if _usize <= 16 else (2.0 if _usize <= 24 else 1.5)
	_sprite = UIKit.tex_rect(UIKit.unit_frame(tid, 0, _usize), k)
	_sprite.position = Vector2((SIZE.x - _sprite.size.x) / 2.0, 52 - _sprite.size.y)
	if side == 1:
		_sprite.flip_h = true
	add_child(_sprite)
	var gem := UIKit.tex_rect(UIKit.gem(t["rarity"]), 1.6)
	gem.position = Vector2(SIZE.x - 19, 3)
	add_child(gem)
	var fm := UIKit.finish_material(f.get("src", {}).get("fin", ""))
	if fm:
		var h := ColorRect.new()
		h.material = fm
		h.size = SIZE - Vector2(4, 4)
		h.position = Vector2(2, 2)
		h.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(h)
	if f.get("lead", false):
		var c := UIKit.tex_rect(UIKit.icon("crown"), 1.6)
		c.position = Vector2(3, 3)
		add_child(c)
	_atk = UIKit.label(str(f["atk"]), 18, UIKit.GOLD)
	_atk.position = Vector2(5, 62)
	_atk.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_atk)
	_hp = UIKit.label("", 18, UIKit.INK, HORIZONTAL_ALIGNMENT_RIGHT)
	_hp.position = Vector2(SIZE.x - 50, 62)
	_hp.size = Vector2(45, 24)
	_hp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_hp)
	_mark = UIKit.label("", 15, UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER)
	_mark.position = Vector2(-10, -24)
	_mark.size = Vector2(SIZE.x + 20, 22)
	_mark.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_mark)
	set_hp(int(f["hp"]), int(f["max"]))
	return self


func set_hp(hp: int, mx: int) -> void:
	_hp.text = "%d" % hp
	_hp.add_theme_color_override("font_color", UIKit.RED if hp < mx else UIKit.GREEN)


func set_atk(atk: int) -> void:
	_atk.text = str(atk)


func set_mark(text: String, col: Color = UIKit.RED) -> void:
	_mark.text = text
	_mark.add_theme_color_override("font_color", col)


func set_outline(col: Color, width: int = 2) -> void:
	_bg.add_theme_stylebox_override("panel", UIKit.box(Color(0.12, 0.1, 0.13, 0.95), col, width, 5, 0))


func reset_outline() -> void:
	set_outline(Data.rarity_color(Data.type_def(tid)["rarity"]), 2)


func set_frame(frame: int) -> void:
	_sprite.texture = UIKit.unit_frame(tid, frame, _usize)


func kill() -> void:
	dead = true
	set_frame(7)
	modulate = Color(0.5, 0.45, 0.5, 0.85)
	_hp.text = "X"


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		tapped.emit(self)
		accept_event()
