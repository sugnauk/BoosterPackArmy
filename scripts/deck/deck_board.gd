class_name DeckBoard
extends RefCounted
## The formation grid. Columns face the enemy lanes; row 0 is the front. Tiles use orthogonal distance.
## The board can grow without limit: one contiguous row or column at a time, keeping every placement.

var cols := 3
var rows := 2
var place := {}  # Vector2i -> stack id


func _init(c: int = 3, r: int = 2) -> void:
	cols = c
	rows = r


static func dist(a: Vector2i, b: Vector2i) -> int:
	return absi(a.x - b.x) + absi(a.y - b.y)


func inside(t: Vector2i) -> bool:
	return t.x >= 0 and t.y >= 0 and t.x < cols and t.y < rows


func tiles() -> Array:
	var out: Array = []
	for y in rows:
		for x in cols:
			out.append(Vector2i(x, y))
	return out


func at(t: Vector2i) -> int:
	return int(place.get(t, -1))


func tile_of(sid: int) -> Vector2i:
	for t in place:
		if int(place[t]) == sid:
			return t
	return Vector2i(-1, -1)


## Put a stack on a tile. If the tile holds another stack, they swap (the other goes to the first one's old tile, or the bench).
func put(sid: int, t: Vector2i) -> bool:
	if not inside(t):
		return false
	var old := tile_of(sid)
	var other := at(t)
	if old != Vector2i(-1, -1):
		place.erase(old)
	if other >= 0 and other != sid:
		place.erase(t)
		if old != Vector2i(-1, -1):
			place[old] = other
	place[t] = sid
	return true


func bench(sid: int) -> void:
	var t := tile_of(sid)
	if t != Vector2i(-1, -1):
		place.erase(t)


## side: "left", "right", "back" or "front". Existing placements move with the grid so nobody loses their spot.
func expand(side: String, n: int = 1) -> void:
	for k in n:
		_expand1(side)


func _expand1(side: String) -> void:
	var moved := {}
	match side:
		"left":
			cols += 1
			for t in place:
				moved[Vector2i(t.x + 1, t.y)] = place[t]
			place = moved
		"right":
			cols += 1
		"front":
			rows += 1
			for t in place:
				moved[Vector2i(t.x, t.y + 1)] = place[t]
			place = moved
		"back":
			rows += 1


## The tiles an expansion of n would add (for the preview).
func preview(side: String, n: int = 1) -> Array:
	var out: Array = []
	for k in n:
		match side:
			"left":
				for y in rows:
					out.append(Vector2i(-1 - k, y))
			"right":
				for y in rows:
					out.append(Vector2i(cols + k, y))
			"front":
				for x in cols:
					out.append(Vector2i(x, -1 - k))
			"back":
				for x in cols:
					out.append(Vector2i(x, rows + k))
	return out


func to_dict() -> Dictionary:
	var p := {}
	for t in place:
		p["%d,%d" % [t.x, t.y]] = place[t]
	return {"cols": cols, "rows": rows, "place": p}
