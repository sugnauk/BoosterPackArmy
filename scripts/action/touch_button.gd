class_name TouchButton
extends Control
## A round action button that tracks its own finger, so it works while the other thumb holds the stick.
## Mouse clicks work too. Shows an icon, a key hint and a cooldown sweep. Drawn in the Slate & Parchment skin:
## slate glass, a thin parchment ring, gold when held.

signal pressed
signal released

var held := false
var finger := -1
var icon_tex: Texture2D
var key_hint := ""
var label := ""
var cooldown := 0.0  # 0..1 remaining
var active := false  # toggled look (e.g. Hold)
var tint := Color("e6d6b0")
var radius := 40.0
var pulse_t := 0.0  # flashes to suggest this command (e.g. "HOLD to brace")


func pulse(secs: float) -> void:
	pulse_t = secs
	set_process(true)


func _process(delta: float) -> void:
	if pulse_t > 0.0:
		pulse_t -= delta
		queue_redraw()


func setup(icon_name: String, lbl: String, key: String, r: float = 40.0) -> TouchButton:
	icon_tex = UIKit.icon(icon_name, maxi(12, roundi(r * 0.9)))  # made at the size it is drawn
	label = lbl
	key_hint = key
	radius = r
	custom_minimum_size = Vector2(r * 2, r * 2)
	size = custom_minimum_size
	mouse_filter = Control.MOUSE_FILTER_STOP
	return self


func _input(e: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	if e is InputEventScreenTouch:
		if e.pressed and finger < 0 and _inside(e.position):
			finger = e.index
			_press()
			get_viewport().set_input_as_handled()
		elif not e.pressed and e.index == finger:
			finger = -1
			_release()


func _inside(p: Vector2) -> bool:
	return (p - (global_position + size / 2.0)).length() <= radius * get_global_transform().get_scale().x + 6.0


func _gui_input(e: InputEvent) -> void:
	if finger >= 0:
		accept_event()
		return
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			_press()
		else:
			_release()
		accept_event()


func _press() -> void:
	if held:
		return
	held = true
	queue_redraw()
	pressed.emit()


func _release() -> void:
	if not held:
		return
	held = false
	queue_redraw()
	released.emit()


func _draw() -> void:
	var c := size / 2.0
	var bg := Color(0.086, 0.11, 0.133, 0.6) if not held else Color(0.35, 0.28, 0.1, 0.75)
	if active:
		bg = Color(0.23, 0.35, 0.48, 0.75)
	draw_circle(c, radius, bg)
	draw_arc(c, radius, 0, TAU, 48, Color(Color("e6c870") if held else tint, 0.8 if cooldown == 0.0 else 0.3), 2.0)
	if pulse_t > 0.0:
		var k := 0.5 + 0.5 * sin(pulse_t * 10.0)
		draw_arc(c, radius + 4.0 + k * 4.0, 0, TAU, 40, Color(1, 0.3, 0.2, 0.9), 4.0)
	if cooldown > 0.0:
		draw_arc(c, radius - 4, -PI / 2, -PI / 2 + TAU * cooldown, 40, Color(0, 0, 0, 0.6), 7.0)
	if icon_tex:
		var s := radius * 0.9
		draw_texture_rect(icon_tex, Rect2(c - Vector2(s, s) / 2.0 - Vector2(0, 6 if label != "" else 0), Vector2(s, s)), false,
			Color(1, 1, 1, 1.0 if cooldown == 0.0 else 0.45))
	var f := UIKit.font("body", "battle")
	if label != "":
		draw_string_outline(f, Vector2(0, c.y + radius * 0.62), label, HORIZONTAL_ALIGNMENT_CENTER, size.x, 14, 3, Color(0.02, 0.03, 0.05, 0.85))
		draw_string(f, Vector2(0, c.y + radius * 0.62), label, HORIZONTAL_ALIGNMENT_CENTER, size.x, 14, Color("eef0ec"))
	if key_hint != "":
		draw_string_outline(f, Vector2(c.x + radius * 0.45, c.y - radius * 0.55), key_hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, 3, Color(0.02, 0.03, 0.05, 0.85))
		draw_string(f, Vector2(c.x + radius * 0.45, c.y - radius * 0.55), key_hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("e6c870"))
