class_name TacticalMap
extends Control
## The in-battle tactical map (docs/tactical_design_v2.md section 17.5): the whole field from above, drawn flat (the
## painted ground the battle stands on, your battalions as blue blocks with their strength, the enemy's companies as
## red, the king in gold), for the Re-order and Call Reserves commands. The battle pauses while it is open.
##   Re-order:   tap one of your battalions, then drag from it (or tap up to 3 points) to draw its new route; Go.
##   Reserves:   drag from the reserve strip (or tap points) to draw the route they march in on; Go.
## Mouse and touch alike; every target is at least 44 screen px.

signal closed

var F: DeckField
var ctl: BattalionCtl
var mode := "reorder"
var sel := -1
var pts: Array = []        # the route being drawn (sim px)
var _drag := false
var _from := Vector2.ZERO
var _moved := false
var _path: Array = []
var map_rect := Rect2()
var _k := 1.0
var _fs := 14
var bar: HBoxContainer
var hint: Label
var go_btn: Button
var end_pick := "engage"


func _ready() -> void:
	_k = UIKit.screen_k()
	_fs = int(ceil(14.0 * _k))
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	F.paused = true
	UIKit.use("battle")
	bar = HBoxContainer.new()
	bar.add_theme_constant_override("separation", int(6 * _k))
	add_child(bar)
	hint = UIKit.label("", 16, UIKit.INK)
	hint.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hint.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	bar.add_child(hint)
	if mode == "reorder":
		for e in ["hold", "engage", "pursue"]:
			var eb := UIKit.button(e.capitalize(), _set_end.bind(e), 15, Vector2(64, 44) * _k)
			eb.name = "end_" + e
			eb.focus_mode = Control.FOCUS_NONE
			bar.add_child(eb)
	var clr := UIKit.button("Clear", func():
		pts.clear()
		_refresh(), 15, Vector2(64, 44) * _k)
	clr.focus_mode = Control.FOCUS_NONE
	bar.add_child(clr)
	var cancel := UIKit.button("Cancel", close, 15, Vector2(72, 44) * _k)
	cancel.focus_mode = Control.FOCUS_NONE
	bar.add_child(cancel)
	go_btn = UIKit.button("Go", commit, 18, Vector2(80, 44) * _k)
	UIKit.style(go_btn, "primary")
	go_btn.focus_mode = Control.FOCUS_NONE
	bar.add_child(go_btn)
	_refresh()


func close() -> void:
	F.paused = false
	closed.emit()
	queue_free()


func _set_end(e: String) -> void:
	end_pick = e
	_refresh()


func _refresh() -> void:
	if mode == "reorder":
		hint.text = "Tap a battalion." if sel < 0 else ("Drag from %s, or tap up to 3 points: its new route." % _name(sel) if pts.is_empty() else "%d waypoint%s. Go when ready." % [pts.size(), "" if pts.size() == 1 else "s"])
		for e in ["hold", "engage", "pursue"]:
			var b := bar.get_node_or_null("end_" + e) as Button
			if b:
				UIKit.style(b, "tab_on" if e == end_pick else "tab")
		go_btn.disabled = sel < 0 or pts.is_empty()
	else:
		hint.text = "Drag from the reserve line, or tap up to 3 points: the route your reserves march in on." if pts.is_empty() else "%d waypoint%s. Go when ready." % [pts.size(), "" if pts.size() == 1 else "s"]
		go_btn.disabled = false
	queue_redraw()


func _name(bid: int) -> String:
	var st: Dictionary = ctl.by_bid.get(bid, {})
	return str(st.get("name", "?"))


func commit() -> void:
	var ok := false
	if mode == "reorder":
		ok = ctl.reorder(sel, pts.duplicate(), end_pick)
	else:
		ok = ctl.call_reserves(pts.duplicate())
	if ok:
		Sound.sfx("horn", -6.0)
		close()


# ------------------------------------------------------------------ geometry
func _layout() -> void:
	var vs := get_viewport_rect().size
	var top := 60.0 * _k
	bar.position = Vector2(10.0 * _k, 8.0 * _k)
	bar.size = Vector2(vs.x - 20.0 * _k, 44.0 * _k)
	var W := F.map.size_px()
	var avail := Rect2(Vector2(10.0 * _k, top), vs - Vector2(20.0 * _k, top + 10.0 * _k))
	var k := minf(avail.size.x / W.x, avail.size.y / W.y)
	map_rect = Rect2(avail.position + (avail.size - W * k) * 0.5, W * k)


func M(p: Vector2) -> Vector2:
	return map_rect.position + p * (map_rect.size.x / F.map.size_px().x)


func Wp(s: Vector2) -> Vector2:
	return (s - map_rect.position) / (map_rect.size.x / F.map.size_px().x)


# ------------------------------------------------------------------ drawing
func _draw() -> void:
	_layout()
	var vs := get_viewport_rect().size
	draw_rect(Rect2(Vector2.ZERO, vs), Color(0.02, 0.025, 0.03, 0.82))
	var tex: Texture2D = F.terrain_vp.get_texture() if F.terrain_vp else null
	if tex:
		draw_texture_rect(tex, map_rect, false)
	else:
		draw_rect(map_rect, Color(0.25, 0.3, 0.2))
	draw_rect(map_rect, Color(UIKit.base("EDGE"), 0.7), false, 2.0)
	var font := UIKit.font("bold")
	var S := F.sim
	# the enemy: each company as a red patch over its men
	for C in S.comps:
		if int(C["team"]) != 1:
			continue
		var n := 0
		for i in C["ids"]:
			if S.alive[i] == 1:
				n += 1
				draw_rect(Rect2(M(S.pos[i]) - Vector2(1.5, 1.5), Vector2(3, 3)), Color(BattlePlanner.RED, 0.9))
	# the reserve line
	var ry := F.map.march_y + float(ctl.T["commander"]["reserve"]["behind"])
	draw_line(M(Vector2(0, ry)), M(Vector2(F.map.size_px().x, ry)), Color(UIKit.base("DIM"), 0.6), 2.0)
	# your battalions
	for v in ctl.view():
		if str(v["state"]) == "lost":
			continue
		var p: Vector2 = M(v["pos"])
		var bid := int(v["bid"])
		var lit := bid == sel
		var r := Rect2(p - Vector2(16, 11) * _k, Vector2(32, 22) * _k)
		var col := Color(0.55, 0.6, 0.66) if str(v["state"]) == "reserve" else BattlePlanner.BLUE
		draw_rect(r.grow(2.0), Color(0, 0, 0, 0.7))
		draw_rect(r, Color(col, 0.85))
		if lit:
			draw_rect(r.grow(3.0), UIKit.base("GOLD"), false, 3.0)
		var hp := float(v["n"]) / maxf(1.0, float(v["n0"]))
		draw_rect(Rect2(r.position + Vector2(0, r.size.y + 2), Vector2(r.size.x * hp, 4)), UIKit.base("GREEN"))
		var nm := "%s  %d" % [str(v["name"]), int(v["n"])]
		var w := font.get_string_size(nm, HORIZONTAL_ALIGNMENT_LEFT, -1, _fs).x
		draw_string(font, p + Vector2(-w * 0.5, -r.size.y * 0.5 - 6.0), nm, HORIZONTAL_ALIGNMENT_LEFT, -1, _fs, UIKit.base("INK"))
		var rt: Array = v["route"]
		if not rt.is_empty() and not lit:
			var L: Array = [p]
			for q in rt:
				L.append(M(q))
			_line(L, Color(UIKit.base("GOLD"), 0.45), 2.0)
	# the king
	draw_circle(M(S.pos[0]), 7.0 * _k, Color(0, 0, 0, 0.8))
	draw_circle(M(S.pos[0]), 5.0 * _k, UIKit.base("GOLD"))
	# the route being drawn
	var start := _start()
	if start != Vector2.INF and (not pts.is_empty() or not _path.is_empty()):
		var L2: Array = [M(start)]
		for q in (pts if _path.is_empty() else _path):
			L2.append(M(q))
		_line(L2, UIKit.base("GREEN"), 3.5)
		for q in pts:
			draw_circle(M(q), 7.0 * _k, Color(0, 0, 0, 0.7))
			draw_circle(M(q), 5.0 * _k, UIKit.base("GREEN"))


func _line(L: Array, col: Color, w: float) -> void:
	for k in L.size() - 1:
		draw_line(L[k], L[k + 1], Color(0, 0, 0, 0.6), w + 3.0)
		draw_line(L[k], L[k + 1], col, w)
	if L.size() >= 2:
		var e: Vector2 = L[-1]
		var d: Vector2 = (e - (L[-2] as Vector2)).normalized()
		var o := d.orthogonal()
		var s := 8.0 * _k
		draw_colored_polygon(PackedVector2Array([e + d * s * 0.6, e - d * s * 0.6 + o * s * 0.7, e - d * s * 0.6 - o * s * 0.7]), col)


## Where the route starts: the selected battalion, or the middle of the reserve line.
func _start() -> Vector2:
	if mode == "reorder":
		if sel < 0:
			return Vector2.INF
		return ctl.anchor(ctl.by_bid[sel])
	var ry := F.map.march_y + float(ctl.T["commander"]["reserve"]["behind"])
	var c := Vector2.ZERO
	var n := 0
	for st in ctl.bats:
		if str(st["state"]) == "reserve":
			c += ctl.anchor(st)
			n += 1
	return c / n if n > 0 else Vector2(F.map.size_px().x * 0.5, ry)


# ------------------------------------------------------------------ input
func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			_drag = true
			_moved = false
			_from = e.position
			_path = []
		elif _drag:
			_drag = false
			if _moved and not _path.is_empty():
				var st := _start()
				if st != Vector2.INF:
					pts = BattlePlanner.simplify(st, _path, int(ctl.run.bat_cfg()["max_waypoints"]))
				_path = []
			else:
				_tap(e.position)
			_refresh()
		accept_event()
	elif e is InputEventMouseMotion and _drag:
		if not _moved and e.position.distance_to(_from) > 10.0 * _k:
			# a drag draws the route: from the selected battalion (re-order picks the one under the finger first)
			if mode == "reorder" and sel < 0:
				var b := ctl.bat_at(Wp(_from), 40.0)
				if b >= 0:
					sel = b
			_moved = true
			_path = []
		if _moved and map_rect.has_point(e.position):
			var w := Wp(e.position)
			if _path.is_empty() or (_path[-1] as Vector2).distance_to(w) > 6.0:
				_path.append(w)
			queue_redraw()
		accept_event()
	elif e is InputEventKey and e.pressed and e.keycode == KEY_ESCAPE:
		close()
		accept_event()


func _tap(sp: Vector2) -> void:
	if not map_rect.has_point(sp):
		return
	var w := Wp(sp)
	if mode == "reorder":
		var b := ctl.bat_at(w, 22.0 / (map_rect.size.x / F.map.size_px().x) * _k)
		if b >= 0 and b != sel and str(ctl.by_bid[b]["state"]) not in ["reserve", "lost"]:
			sel = b
			pts.clear()
			Sound.sfx("click", -10.0)
			return
		if sel < 0:
			return
	if pts.size() < int(ctl.run.bat_cfg()["max_waypoints"]):
		pts.append(w)
		Sound.sfx("click", -12.0)
