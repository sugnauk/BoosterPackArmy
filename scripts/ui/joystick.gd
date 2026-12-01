class_name Joystick
extends Control
## Thumb stick. On touch screens it tracks its own finger, so the other thumb stays free for
## the action button and the map. With a mouse it works by click-and-drag. Output: `vector` (0..1).

var vector := Vector2.ZERO
var finger := -1          # touch index holding the stick, -1 if none
var _mouse := false
var _center := Vector2.ZERO
const RADIUS := 70.0


func _ready() -> void:
	custom_minimum_size = Vector2(RADIUS * 2 + 40, RADIUS * 2 + 40)
	size = custom_minimum_size
	mouse_filter = Control.MOUSE_FILTER_STOP
	_center = size / 2.0


func is_touch_active() -> bool:
	return finger >= 0


func _input(e: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	if e is InputEventScreenTouch:
		if e.pressed and finger < 0 and get_global_rect().has_point(e.position):
			finger = e.index
			_update(e.position - global_position)
		elif not e.pressed and e.index == finger:
			finger = -1
			vector = Vector2.ZERO
			queue_redraw()
	elif e is InputEventScreenDrag and e.index == finger:
		_update(e.position - global_position)


func _gui_input(e: InputEvent) -> void:
	# The emulated mouse of the stick's own finger lands here too: touch already handled it.
	if finger >= 0:
		accept_event()
		return
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_mouse = e.pressed
		if e.pressed:
			_update(e.position)
		else:
			vector = Vector2.ZERO
		queue_redraw()
		accept_event()
	elif e is InputEventMouseMotion and _mouse:
		_update(e.position)
		accept_event()


func _update(p: Vector2) -> void:
	var d := p - _center
	vector = d.limit_length(RADIUS) / RADIUS
	if vector.length() < 0.15:
		vector = Vector2.ZERO
	queue_redraw()


func _draw() -> void:
	var active := finger >= 0 or _mouse
	draw_circle(_center, RADIUS, Color(0, 0, 0, 0.28))
	draw_arc(_center, RADIUS, 0, TAU, 40, Color(1, 0.9, 0.7, 0.35), 3.0)
	draw_circle(_center + vector * RADIUS, 30, Color(1, 0.9, 0.7, 0.45 if active else 0.25))
