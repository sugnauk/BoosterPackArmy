class_name StainLayer
extends Node2D
## Blood on the ground: small pixel stains left where splashes land. Drawn above the terrain and below the units, and
## redrawn only when a stain is added. One per battle (built with the sim, so a new wave starts clean).

var flat := 0.75  # 1.0 on the 3D battlefield's top-down ground
const CAP := 1500
var stains: Array = []  # [pos (sim space), size, colour]
var _dirty := false


func add(p: Vector2, sz: float, col: Color) -> void:
	stains.append([p, sz, col])
	if stains.size() > CAP:
		stains.remove_at(0)
	_dirty = true


func _process(_d: float) -> void:
	if _dirty:
		_dirty = false
		queue_redraw()


func _draw() -> void:
	for s in stains:
		var p: Vector2 = s[0]
		var sz: float = s[1]
		draw_rect(Rect2(Vector2(roundf(p.x), roundf(p.y * flat)), Vector2(sz, maxf(1.0, sz * 0.75))), s[2])
