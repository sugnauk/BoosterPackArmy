class_name DebriefMap
extends Control
## The debrief's small map (docs/tactical_design_v2.md section 12.3): where each of your boxes went (a trail from the
## 2 s snapshots, its number at its last place), the king's path in gold, and a numbered pin where each reported event
## happened (the numbers match the debrief's sentences). Up the map is toward the enemy, as on the field.

const ROMAN := ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]
var snaps: Array = []
var pins: Array = []   # [{pos: Vector2, n: int, bad: bool}]
var order: Array = []  # box ids in their order (for the numbers)
var field := Rect2()   # the area to frame (sim px)


static func make(D: Dictionary, lines: Array, sz: Vector2) -> DebriefMap:
	var m := DebriefMap.new()
	m.custom_minimum_size = sz
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	m.snaps = D.get("snaps", [])
	for b in D.get("boxes", []):
		m.order.append(int(b["bid"]))
	var first := [true]  # (lambdas capture locals by value: keep the flag in an array)
	var grow := func(p: Vector2) -> void:
		if first[0]:
			m.field = Rect2(p, Vector2.ZERO)
			first[0] = false
		else:
			m.field = m.field.expand(p)
	for sn in m.snaps:
		for a in sn[1]:
			grow.call(Vector2(float(a[1]), float(a[2])))
		grow.call(Vector2(float(sn[2]), float(sn[3])))
	for k in lines.size():
		var p: Vector2 = lines[k].get("pos", Vector2(-1, -1))
		if p.x >= 0.0:
			m.pins.append({"pos": p, "n": k + 1, "bad": str(lines[k]["kind"]) in ["flanked", "lost_bat", "isolated", "king_hurt"]})
			grow.call(p)
	m.field = m.field.grow(40.0)
	return m


func _to(p: Vector2) -> Vector2:
	var k := minf(size.x / maxf(1.0, field.size.x), size.y / maxf(1.0, field.size.y))
	var off := (size - field.size * k) * 0.5
	return off + (p - field.position) * k


func _draw() -> void:
	var ink := Color(0.08, 0.07, 0.06, 0.85)
	draw_rect(Rect2(Vector2.ZERO, size), ink)
	draw_rect(Rect2(Vector2.ZERO, size), Color(UIKit.base("GOLD"), 0.5), false, 1.0)
	var font := UIKit.font("body")
	if snaps.is_empty():
		return
	# the king's path
	var kp := PackedVector2Array()
	for sn in snaps:
		kp.append(_to(Vector2(float(sn[2]), float(sn[3]))))
	if kp.size() >= 2:
		draw_polyline(kp, Color(UIKit.base("GOLD"), 0.6), 1.5)
	# each box: its trail, then its number where it ended (grey when it was wiped out)
	for bi in order.size():
		var bid: int = order[bi]
		var tr := PackedVector2Array()
		var alive := true
		for sn in snaps:
			for a in sn[1]:
				if int(a[0]) == bid:
					tr.append(_to(Vector2(float(a[1]), float(a[2]))))
					alive = int(a[3]) > 0
		var col := Color(0.45, 0.68, 1.0) if alive else Color(0.55, 0.55, 0.6)
		if tr.size() >= 2:
			draw_polyline(tr, Color(col, 0.75), 2.0)
		if not tr.is_empty():
			var e: Vector2 = tr[tr.size() - 1]
			draw_circle(e, 9.0, Color(col, 0.95))
			var nm: String = ROMAN[bi % ROMAN.size()]
			var w := font.get_string_size(nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
			draw_string(font, e + Vector2(-w * 0.5, 5.0), nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, ink)
	# the events, numbered as in the sentences
	for P in pins:
		var c := _to(P["pos"])
		var pc: Color = UIKit.base("RED") if bool(P["bad"]) else UIKit.base("GOLD")
		draw_circle(c, 9.0, pc)
		var s := str(int(P["n"]))
		var w2 := font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
		draw_string(font, c + Vector2(-w2 * 0.5, 5.0), s, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(1, 1, 1))
	draw_string(font, Vector2(8, 18), "THE ENEMY", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(UIKit.base("RED"), 0.8))
