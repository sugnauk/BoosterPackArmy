class_name StainLayer
extends Node2D
## Blood on the ground: small pixel stains left where splashes land. Drawn above the terrain and below the units, and
## redrawn only when a stain is added. One per battle (built with the sim, so a new wave starts clean).

var flat := 0.75  # 1.0 on the 3D battlefield's top-down ground
const CAP := 3000
const POOLS := 400
var stains: Array = []  # [pos (sim space), size, colour]
var pools: Array = []   # [pos, radius now, radius full, colour, seed]: blood spreading under the fallen
var _dirty := false


func add(p: Vector2, sz: float, col: Color) -> void:
	stains.append([p, sz, col])
	if stains.size() > CAP:
		stains.remove_at(0)
	_dirty = true


## A pool of blood under a body: it spreads over a second or two to `r` px.
func pool(p: Vector2, r: float, col: Color) -> void:
	pools.append([p, 0.5, r, col, randi() % 1000])
	if pools.size() > POOLS:
		pools.remove_at(0)
	_dirty = true


func _process(d: float) -> void:
	for pl in pools:
		if float(pl[1]) < float(pl[2]):
			pl[1] = minf(float(pl[2]), float(pl[1]) + d * float(pl[2]) * 0.6)
			_dirty = true
	if _dirty:
		_dirty = false
		queue_redraw()


func _draw() -> void:
	# pools first: an irregular blob (a few overlapping discs), a dark heart and a wet highlight
	for pl in pools:
		var c: Vector2 = pl[0]
		var r: float = pl[1]
		var col: Color = pl[3]
		var sd: int = pl[4]
		var at := Vector2(roundf(c.x), roundf(c.y * flat))
		for k in 4:
			var a := float((sd * 7 + k * 97) % 360) * PI / 180.0
			var o := Vector2(cos(a), sin(a) * flat) * r * 0.45
			draw_circle(at + o, r * (0.55 + 0.1 * k), Color(col, 0.85))
		draw_circle(at, r * 0.55, Color(col.darkened(0.35), 0.95))
		if r > 3.0:
			draw_rect(Rect2(at + Vector2(-r * 0.3, -r * 0.35).round(), Vector2(2, 1)), Color(col.lightened(0.45), 0.8))
	for s in stains:
		var p: Vector2 = s[0]
		var sz: float = s[1]
		draw_rect(Rect2(Vector2(roundf(p.x), roundf(p.y * flat)), Vector2(sz, maxf(1.0, sz * 0.75))), s[2])
