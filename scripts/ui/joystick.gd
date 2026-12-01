class_name Joystick
extends Control
## Thumb stick for touch screens (also works with a mouse). Output: `vector` (length 0..1).

var vector := Vector2.ZERO
var _active := false
var _center := Vector2.ZERO
const RADIUS := 70.0


func _ready() -> void:
	custom_minimum_size = Vector2(RADIUS * 2 + 40, RADIUS * 2 + 40)
	size = custom_minimum_size
	mouse_filter = Control.MOUSE_FILTER_STOP
	_center = size / 2.0


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_active = e.pressed
		if e.pressed:
			_update(e.position)
		else:
			vector = Vector2.ZERO
		queue_redraw()
		accept_event()
	elif e is InputEventMouseMotion and _active:
		_update(e.position)
		accept_event()


func _update(p: Vector2) -> void:
	var d := p - _center
	vector = d.limit_length(RADIUS) / RADIUS
	if vector.length() < 0.15:
		vector = Vector2.ZERO
	queue_redraw()


func _draw() -> void:
	draw_circle(_center, RADIUS, Color(0, 0, 0, 0.28))
	draw_arc(_center, RADIUS, 0, TAU, 40, Color(1, 0.9, 0.7, 0.35), 3.0)
	draw_circle(_center + vector * RADIUS, 30, Color(1, 0.9, 0.7, 0.45 if _active else 0.25))
