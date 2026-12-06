class_name CamProbe
extends RefCounted
## What the close camera must not pass through: the ground (its hills) and the tall props (trees, walls, towers,
## ruins, tents), each kept as a footprint and a top in a coarse grid. The third-person camera asks it how far along the
## line from the General's head to where it wants to be it can go before something is in the way (a spring arm, as in
## a classic third-person game), and pulls in to there.

const CELL := 2.0  # world units
const STEP := 0.3  # the probe's step along the line (world units)
const PAD := 0.35  # how close the lens may come to a trunk or a wall (world units)
var _grid := {}  # Vector2i -> Array of [x, z, r, top]
## [tour sightlines] every tall thing once, as a box: [x, z, its long axis (unit, on the ground plan), half length,
## half width, top, kind, base] (thin ones too, a slab or a standing stone the lens could pass beside but that would fill a frame)
var _boxes: Array = []


func clear() -> void:
	_grid.clear()
	_boxes.clear()


## A tall thing standing at (x, z) with footprint radius r, up to height top (world units).
func add(x: float, z: float, r: float, top: float) -> void:
	var a := Vector2i(int(floor((x - r - PAD) / CELL)), int(floor((z - r - PAD) / CELL)))
	var b := Vector2i(int(floor((x + r + PAD) / CELL)), int(floor((z + r + PAD) / CELL)))
	for cz in range(a.y, b.y + 1):
		for cx in range(a.x, b.x + 1):
			var k := Vector2i(cx, cz)
			if not _grid.has(k):
				_grid[k] = []
			(_grid[k] as Array).append([x, z, r + PAD, top])


func size() -> int:
	return _grid.size()


## [tour sightlines] A tall thing as a box (what a lens would see of it): centre (x, z), long axis `ax`, half length
## `hl`, half width `hw`, up to height `top`.
func add_box(x: float, z: float, ax: Vector2, hl: float, hw: float, top: float, kind := "", base := 0.0) -> void:
	_boxes.append([x, z, ax, hl, hw, top, kind, base])


## [tour sightlines] The boxes within `rad` of (x, z) on the ground plan.
func near(x: float, z: float, rad: float) -> Array:
	var out: Array = []
	for o in _boxes:
		var dx := float(o[0]) - x
		var dz := float(o[1]) - z
		var rr := rad + float(o[3]) + float(o[4])
		if dx * dx + dz * dz < rr * rr:
			out.append(o)
	return out


## Whether a point is inside something (a prop's footprint below its top, or under the ground plus `clear_h`). A prop
## whose footprint holds `home` (the General stands in it: under a tree, by a wall) doesn't count.
func blocked(p: Vector3, ground: Callable, clear_h: float, home := Vector2(INF, INF)) -> bool:
	if p.y < float(ground.call(p.x, p.z)) + clear_h:
		return true
	var L: Array = _grid.get(Vector2i(int(floor(p.x / CELL)), int(floor(p.z / CELL))), [])
	for o in L:
		var r2 := float(o[2]) * float(o[2])
		if p.y < float(o[3]) and Vector2(p.x - float(o[0]), p.z - float(o[1])).length_squared() < r2 \
				and Vector2(home.x - float(o[0]), home.y - float(o[1])).length_squared() >= r2:
			return true
	return false


## How far (0..1) along from `pivot` to `eye` the lens can go before the first thing in the way (looking from `skip`
## world units out from the pivot: what stands right at the subject is the subject's, not in the lens's way).
func reach(pivot: Vector3, eye: Vector3, ground: Callable, clear_h := 0.3, skip := 0.0, step := STEP) -> float:
	var d := eye - pivot
	var L := d.length()
	if L < 0.001:
		return 1.0
	var n := maxi(2, int(ceil(L / step)))
	for i in range(maxi(1, int(floor(skip / L * n))), n + 1):
		var f := float(i) / n
		if blocked(pivot + d * f, ground, clear_h, Vector2(pivot.x, pivot.z)):
			return maxf(0.0, float(i - 1) / n)
	return 1.0
