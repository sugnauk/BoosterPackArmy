class_name BattlePlanner
extends Control
## The box editor and the top-down planning view (docs/tactical_design_v2.md sections 17 and 17.5), over the
## deployment field. The field is shown mostly overhead (DeckField.top_down: tilted to PLAN_PITCH, so the soldiers read
## as 3D; "3D" switches back to the angled look), the grid, outlines and routes as a hologram through them (HoloGrid).
## Each battalion is a box: a 5 x 3 grid of plots (front, middle and rear rows) drawn over the field with its cards'
## role icons, its name, how full it is and whether it is sealed.
##
## Building boxes (always on):
##   the box bar            a tab per box (tap: open its panel), and Seal for the box being built (10 cards or more)
##   cards                  go into the box being built as you win them; drag a card between plots to rearrange or swap
##                          (DeckScreen's own board input: this planner lets taps on plots through)
##   the box panel          its cards, troops and speed, the row roles and combos that are live, Seal, and (from two
##                          boxes) its trigger, the end of its route, Reserve
## Planning the attack (from two boxes on, Battalions.multi):
##   drag a box's name plate     move the box (snaps to the plots; red where it can't go)
##   drag from the gold knob     draw its route (up to 3 waypoints are kept)
##   drag a waypoint             move it; tap a waypoint to drop it
## Everything it changes goes through DeckRun and Battalions, then `changed` asks the screen to rebuild.

signal changed

const BLUE := Color(0.32, 0.56, 0.86)
const RED := Color(0.86, 0.24, 0.2)
const INK := Color(0.03, 0.04, 0.05)
const CAT_ICON := "res://assets/gen/ui/cat_%s.png"
const ROMAN := ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]

var screen: Node          # the DeckScreen
var field: DeckField
var run: DeckRun
var sel := -1             # the box whose panel is open
var _p := {}              # the pointer's gesture: {kind: plate|knob|wp, bid, idx, from, moved}
var _epolys: Array = []   # the enemy companies' outlines on screen (this frame)
var _ehulls := {}         # enemy company index -> [key, its outline in sim px]
var _ehover := -1         # the enemy company under the pointer, or last tapped (its name shows)
var ghost_at := Vector2i(-1, -1)  # a box being dragged: where it would land
var draft: Array = []     # the route being drawn (sim px)
var builder: Control      # the box panel (on its own layer, over the screen's UI)
var bpanel: PanelContainer
var tools: VBoxContainer  # the tool row and the box bar
var tabs: HFlowContainer
var seal_btn: Button
var _bkey := ""           # what the panel shows (rebuilt when it changes)
var _tkey := ""           # what the box bar shows
var _fs := 14             # text size for drawn labels (floored for phones)
var _k := 1.0             # canvas px per screen px
var map_layer: CanvasLayer    # the map and its tools: under the planning screen's panels
var panel_layer: CanvasLayer  # the box panel: over them


## Put a planner on the planning screen (DeckScreen): its own layers under and over the screen's UI layer (10).
static func attach(screen_: Node) -> BattlePlanner:
	var pl := BattlePlanner.new()
	pl.screen = screen_
	pl.field = screen_.field
	pl.run = screen_.run
	# taps and drags it doesn't use (on the plots, on open ground) fall through to the screen and the field
	pl.mouse_filter = Control.MOUSE_FILTER_PASS
	pl.focus_mode = Control.FOCUS_NONE
	pl.map_layer = CanvasLayer.new()
	pl.map_layer.layer = 9
	pl.panel_layer = CanvasLayer.new()
	pl.panel_layer.layer = 15
	screen_.add_child(pl.map_layer)
	screen_.add_child(pl.panel_layer)
	pl.map_layer.add_child(pl)
	pl.changed.connect(func(): screen_._changed())
	return pl


func _ready() -> void:
	_k = UIKit.screen_k()
	_fs = int(ceil(14.0 * _k))
	_build_tools()


func k_px(v: float) -> float:
	return v * _k


func multi() -> bool:
	return Battalions.multi(run)


# ------------------------------------------------------------------ the field view
func _process(_dt: float) -> void:
	var on: bool = run.state == "plan" and screen.overlay == null and float(screen.tally_t) < 0.0 and screen.ui.visible
	visible = on
	if tools:
		tools.visible = on
	if builder:
		builder.visible = on and sel >= 0 and not run.battalion(sel).is_empty()
	if not on:
		return
	var vr: Rect2 = field.view_rect
	if position != vr.position or size != vr.size:
		position = vr.position
		size = vr.size
	if tools:
		tools.position = vr.position + Vector2(8, 8)
		tools.size.x = vr.size.x - 16.0
	if sel >= 0 and run.battalion(sel).is_empty():
		select(-1)
	_refresh_tools()
	_refresh_builder()
	queue_redraw()


func S(p: Vector2) -> Vector2:
	return field.cam.screen_of(p) - position


func W(local: Vector2) -> Vector2:
	return field.cam.ground_at(local + position)


func _block_rect(at: Vector2i, bid := -1) -> Rect2:
	var m := field.map
	var B := Battalions.size_of(run.battalion(bid)) if bid >= 0 else Battalions.block_size()
	var a := m.post(at) - Vector2(m.colw, m.rowh) * 0.5
	var b := m.post(at + B - Vector2i.ONE) + Vector2(m.colw, m.rowh) * 0.5
	return Rect2(a, b - a)


func _poly(r: Rect2) -> PackedVector2Array:
	return PackedVector2Array([S(r.position), S(Vector2(r.end.x, r.position.y)), S(r.end), S(Vector2(r.position.x, r.end.y))])


## The knob a route is drawn from: just in front of the selected box's front edge.
func _knob(bid: int) -> Vector2:
	var r := _block_rect(Battalions.at_of(run, bid), bid)
	return S(Vector2(r.get_center().x, r.position.y)) + Vector2(0, -k_px(26.0))


## The name plate under a box (screen rect, local): drag it to move the box, tap it to open its panel.
func _plate_rect(bid: int) -> Rect2:
	var P := _poly(_block_rect(Battalions.at_of(run, bid), bid))
	var bot := (P[2] + P[3]) * 0.5 + Vector2(0, k_px(14.0))
	var w := maxf(k_px(120.0), absf(P[1].x - P[0].x) * 0.8)
	return Rect2(bot - Vector2(w * 0.5, k_px(16.0)), Vector2(w, k_px(32.0)))


func _route_pts(bid: int) -> Array:
	var out: Array = []
	for pt in run.battalion(bid).get("route", []):
		out.append(Battalions.route_px(field.map, pt))
	return out


func _start_px(bid: int) -> Vector2:
	var r := _block_rect(Battalions.at_of(run, bid), bid)
	return Vector2(r.get_center().x, r.position.y)


# ------------------------------------------------------------------ drawing
## The holographic grid in the 3D field (HoloGrid: through the soldiers and the enemy), or null (then it's drawn here).
func _holo() -> HoloGrid:
	return field.holo if field.holo and is_instance_valid(field.holo) else null


func _draw() -> void:
	var font := UIKit.font("bold")
	var M := multi()
	var H := _holo()
	if H:
		H.begin()
	_draw_enemy(font)  # no fog of war: their whole army, always
	if M:
		# the reserve strip behind your camp line
		var m := field.map
		var ry := m.march_y + float(Battalions.cfg()["commander"]["reserve"]["behind"])
		var rr := Rect2(Vector2(m.col_x(-0.5), ry - m.rowh * 0.6), Vector2(m.colw * m.cols, m.rowh * 1.2))
		var RP := _poly(rr)
		draw_polyline(RP + PackedVector2Array([RP[0]]), Color(UIKit.base("DIM"), 0.5), 1.5)
		# routes first (under the boxes)
		for b in run.battalions:
			var bid := int(b["id"])
			if Battalions.at_of(run, bid).x < 0 or bool(b.get("reserve", false)) or run.battalion_sids(bid).is_empty():
				continue
			var lit := bid == sel
			var pts: Array = [S(_start_px(bid))]
			for p in _route_pts(bid):
				pts.append(S(p))
			var col := Color(UIKit.base("GOLD"), 1.0 if lit else 0.55)
			if pts.size() >= 2 and H:
				# the route and its waypoints in the hologram, through whoever stands on it
				var wp: Array = [_start_px(bid)] + _route_pts(bid)
				H.line(wp, col, 3.0 if lit else 2.0)
				for k in range(1, wp.size()):
					H.ring(wp[k], field.map.colw * (0.22 if lit else 0.14), col, 2.0 if lit else 1.5)
				var dd: Vector2 = ((wp[-1] as Vector2) - (wp[-2] as Vector2)).normalized()
				var tip: Vector2 = wp[-1]
				var s3 := field.map.colw * 0.32
				H.line([tip - dd * s3 + dd.orthogonal() * s3 * 0.7, tip, tip - dd * s3 - dd.orthogonal() * s3 * 0.7], col, 3.0 if lit else 2.0)
				_chip(pts[-1] + Vector2(0, k_px(18.0)), _end_text(b), col, font)
			elif pts.size() >= 2:
				_route_line(pts, col, false, 4.0 if lit else 2.5)
				for k in range(1, pts.size()):
					draw_circle(pts[k], k_px(9.0 if lit else 5.0), Color(INK, 0.7))
					draw_circle(pts[k], k_px(7.0 if lit else 4.0), col)
				_chip(pts[-1] + Vector2(0, k_px(18.0)), _end_text(b), col, font)
	for b in run.battalions:
		_draw_box(b, font, M)
	if not M:
		return
	# the route being drawn
	if draft.size() >= 1 and sel >= 0:
		var dp: Array = [S(_start_px(sel))]
		for p in draft:
			dp.append(S(p))
		_route_line(dp, Color(UIKit.base("GREEN"), 0.9), true, 3.0)
	# a box being dragged: where it would land
	if ghost_at.x >= 0 and sel >= 0:
		var ok := Battalions.can_place(run, sel, ghost_at)
		var GP := _poly(_block_rect(ghost_at, sel))
		draw_colored_polygon(GP, Color(UIKit.base("GREEN") if ok else RED, 0.3))
		draw_polyline(GP + PackedVector2Array([GP[0]]), UIKit.base("GREEN") if ok else RED, 2.0)
	# the knob of the selected box
	if sel >= 0 and Battalions.at_of(run, sel).x >= 0 and not bool(run.battalion(sel).get("reserve", false)) and not run.battalion_sids(sel).is_empty():
		var kp := _knob(sel)
		draw_circle(kp, k_px(16.0), Color(INK, 0.75))
		draw_circle(kp, k_px(13.0), UIKit.base("GOLD"))
		_arrow_head(kp + Vector2(0, -k_px(4.0)), Vector2.UP, k_px(7.0), INK)
		draw_string(font, kp + Vector2(k_px(19.0), _fs * 0.35), "Drag: route", HORIZONTAL_ALIGNMENT_LEFT, -1, _fs, UIKit.base("GOLD"))


## The enemy's companies (all of them: no fog of war). Their real soldiers stand on the field; the planner adds only a
## soft outline round each company, its flank route, and the name of the one under the pointer (or last tapped).
func _draw_enemy(font: Font) -> void:
	_epolys.clear()
	var fs := maxi(14, _fs - 2)
	var k := 0
	for ci in field.enemy_comp_info:
		var post: Vector2 = ci["post"]
		var sl: Array = ci.get("slots", [])
		# the company's own shape: a loose hull round its soldiers (cached: the enemy stands still while you plan)
		var H := _ehull(k, post, sl)
		var P := PackedVector2Array()
		for q in H:
			P.append(S(q))
		_epolys.append(P)
		var lit := k == _ehover
		if lit and not Geometry2D.triangulate_polygon(P).is_empty():
			draw_colored_polygon(P, Color(RED, 0.14))
		draw_polyline(P + PackedVector2Array([P[0]]), Color(RED, 0.85 if lit else 0.3), 2.0 if lit else 1.0, true)
		if str(ci["plan"]).begins_with("flank"):
			var pts: Array = [post]
			pts.append_array(field.route(1, str(ci["plan"]), post))
			_route_line(pts.map(func(p): return S(p)), Color(RED, 0.75 if lit else 0.45), true, 2.0)
		if lit:
			var n := "%s  %d" % [DeckCards.title(run.db, ci["card"]), int(ci["n"])]
			_plate((P[0] + P[1]) * 0.5 + Vector2(0, -fs), n, Color(RED, 0.95).lightened(0.25), font, fs)
		k += 1


func _draw_box(b: Dictionary, font: Font, M: bool) -> void:
	var bid := int(b["id"])
	var at := Battalions.at_of(run, bid)
	if at.x < 0:
		return
	var lit := bid == sel
	var building := bid == Battalions.active(run)
	var sealed := bool(b.get("sealed", false))
	var r := _block_rect(at, bid)
	var P := _poly(r)
	var res := bool(b.get("reserve", false)) and M
	var base := Color(0.55, 0.6, 0.66) if res else (UIKit.base("GOLD") if building else BLUE)
	var m := field.map
	var Fp := func(q: Vector2) -> Vector2: return S(field.form_pt(bid, q))  # a grid point where it stands in the formation
	var cell := absf(Fp.call(m.post(at) + Vector2(m.colw, 0)).x - Fp.call(m.post(at)).x)
	# the formation's outline (line, column, wedge: Battalions.form_off), on screen
	var FP := PackedVector2Array()
	for q in field.form_corners(bid):
		FP.append(S(q))
	var ring := FP + PackedVector2Array([FP[0]])
	var H := _holo()
	var Fs := func(q: Vector2) -> Vector2: return field.form_pt(bid, q)  # the same point in sim px (the hologram's)
	if not lit and int(screen.drag_sid) < 0:
		# not being edited: a soft footprint round the formation, its plate, and from two boxes its trigger
		if H:
			H.line(Array(field.form_corners(bid)), Color(base.lightened(0.25), 0.5), 1.5, true)
		else:
			draw_polyline(ring, Color(base.lightened(0.25), 0.45), 1.5)
		_box_plate(b, bid, P, cell, font, M, lit, building, sealed, res, base)
		return
	if not Geometry2D.triangulate_polygon(FP).is_empty():
		draw_colored_polygon(FP, Color(base, (0.16 if lit else 0.1) * (0.5 if H else 1.0)))
	# the grid: a cell per slot, the rows split by a stronger line (bent with the formation); in the hologram, it shows
	# through the soldiers standing in it and the enemy in front of it
	# (the formation's 10 slots, each its own cell: a wedge's point, the horns, a square's hollow)
	var SH := Battalions.shape(Battalions.form_of(b))
	var B: Vector2i = SH["size"]
	for t in Battalions.cells_of(run, bid):
		var q0: Vector2 = m.post(t) - Vector2(m.colw, m.rowh) * 0.5 + Vector2(2, 2)
		var q1: Vector2 = q0 + Vector2(m.colw, m.rowh) - Vector2(4, 4)
		var qs := [q0, Vector2(q1.x, q0.y), q1, Vector2(q0.x, q1.y), q0]
		var front := (t as Vector2i).y == at.y
		if H:
			H.line(qs.map(func(q): return Fs.call(q)), Color(base.lightened(0.15), 0.9 if front else 0.6), 1.6 if front else 1.1)
		else:
			draw_polyline(PackedVector2Array(qs.map(func(q): return Fp.call(q))), Color(base, 0.75 if front else 0.4), 1.5 if front else 1.0)
	if H:
		H.line(Array(field.form_corners(bid)), Color(1.0, 0.95, 0.75) if lit else base.lightened(0.3), 2.4 if lit or building else 1.8, true)
	else:
		draw_polyline(ring, Color(INK, 0.8), 5.0 if lit else 4.0)
		draw_polyline(ring, Color(1.0, 0.95, 0.75) if lit else base.lightened(0.2), 2.5 if lit or building else 1.5)
	# the row names down the left edge (when there is room)
	if cell >= k_px(34.0):
		for y in B.y:
			if y > 0 and y < B.y - 1 and y != B.y / 2:
				continue  # (one MIDDLE label for a deep formation)
			var nm := str(SH["rows"][y]).to_upper()
			var lp: Vector2 = Fp.call(Vector2(r.position.x, r.position.y + (y + 0.5) * m.rowh))
			var tw := font.get_string_size(nm, HORIZONTAL_ALIGNMENT_LEFT, -1, _fs).x
			draw_string(font, lp + Vector2(-tw - k_px(8.0), _fs * 0.35), nm, HORIZONTAL_ALIGNMENT_LEFT, -1, _fs, Color(base.lightened(0.3), 0.9))
	# a role icon on each filled cell (the soldiers stand there too; the icon reads at a glance from above)
	var isz := clampf(cell * 0.42, 10.0, k_px(24.0))
	for t in Battalions.cells_of(run, bid):
		var c: Vector2 = Fp.call(m.post(t))
		var sid := run.board.at(t)
		if sid >= 0 and not run.stack(sid).is_empty():
			var cat := DeckCards.cat(run.db, run.stack(sid)["card"])
			var ic: Texture2D = UIKit.tex(CAT_ICON % cat) if ResourceLoader.exists(CAT_ICON % cat) else null
			var ip := c + Vector2(-cell * 0.5 + isz * 0.15, -absf(Fp.call(m.post(t) + Vector2(0, m.rowh)).y - c.y) * 0.5 + isz * 0.15)
			draw_rect(Rect2(ip - Vector2(2, 2), Vector2(isz + 4, isz + 4)), Color(INK, 0.6))
			if ic:
				draw_texture_rect(ic, Rect2(ip, Vector2(isz, isz)), false)
		elif building:
			if H:
				H.ring(Fs.call(m.post(t)), m.colw * 0.13, Color(base.lightened(0.2), 0.7), 1.3, 10)
			else:
				draw_arc(c, isz * 0.3, 0.0, TAU, 12, Color(base, 0.55), 1.5)
	# the facing arrow on the front edge (from two boxes on: they move)
	if M:
		var front: Vector2 = Fp.call(Vector2(r.get_center().x, r.position.y))
		_arrow_head(front + Vector2(0, -k_px(2.0)), (Fp.call(Vector2(r.get_center().x, r.position.y - 10)) - front).normalized(), k_px(8.0), Color(base.lightened(0.3), 0.95))
	_box_plate(b, bid, P, cell, font, M, lit, building, sealed, res, base)


## The box's name plate (its number and name, how full it is, sealed or being built) and, from two boxes, its trigger.
func _box_plate(b: Dictionary, bid: int, P: PackedVector2Array, cell: float, font: Font, M: bool, lit: bool, building: bool,
		sealed: bool, res: bool, base: Color) -> void:
	var n := run.battalion_sids(bid).size()
	var k := run.battalions.find(b)
	var state := "SEALED" if sealed else ("BUILDING" if building else "")
	var nm := "%s  %s  %d/%d%s%s" % [ROMAN[k % ROMAN.size()], str(b["name"]), n, Battalions.max_cards(), ("  " + state) if state != "" else "", "  (reserve)" if res else ""]
	var pr := _plate_rect(bid)
	# a box seen small (the whole field framed): just its number and count, so neighbouring plates never overlap
	var bw := absf(P[1].x - P[0].x) + cell
	var small := font.get_string_size(nm, HORIZONTAL_ALIGNMENT_LEFT, -1, _fs).x + 12.0 > bw
	if small:
		nm = "%s %d/%d" % [ROMAN[k % ROMAN.size()], n, Battalions.max_cards()]
	_plate(pr.get_center(), nm, Color(1.0, 0.95, 0.75) if lit else base.lightened(0.3), font, _fs)
	if M and not res and n > 0:
		var tt := trigger_text(b)
		if small and font.get_string_size(tt, HORIZONTAL_ALIGNMENT_LEFT, -1, _fs).x + 16.0 > bw:
			tt = {"now": "Now", "after": "%ds" % int(b["trigger"]["v"]), "attacked": "Hit", "engages": "With", "signal": "Horn"}.get(str(b["trigger"]["kind"]), "")
		_chip(pr.get_center() + Vector2(0, _fs + k_px(10.0)), tt, Color(UIKit.base("BLUE"), 0.95), font)


func _plate(c: Vector2, text: String, col: Color, font: Font, fs: int) -> void:
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var r := Rect2(c - Vector2(w * 0.5 + 6, fs * 0.5 + 3), Vector2(w + 12, fs + 6))
	draw_rect(r, Color(INK, 0.72))
	draw_string(font, Vector2(r.position.x + 6, r.position.y + fs * 0.82 + 3), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)


func _chip(c: Vector2, text: String, col: Color, font: Font) -> void:
	var fs := _fs
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var r := Rect2(c - Vector2(w * 0.5 + 8, fs * 0.5 + 2), Vector2(w + 16, fs + 4))
	draw_rect(r, Color(INK, 0.8))
	draw_rect(r, col, false, 1.5)
	draw_string(font, Vector2(r.position.x + 8, r.position.y + fs * 0.82 + 2), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)


func _route_line(pts: Array, col: Color, dashed := false, w := 3.0) -> void:
	if pts.size() < 2:
		return
	for k in pts.size() - 1:
		var a: Vector2 = pts[k]
		var b: Vector2 = pts[k + 1]
		if dashed:
			var n := maxi(1, int(a.distance_to(b) / k_px(10.0)))
			for j in n:
				if j % 2 == 0:
					draw_line(a.lerp(b, j / float(n)), a.lerp(b, (j + 1) / float(n)), col, w)
		else:
			draw_line(a, b, Color(INK, 0.55), w + 3.0)
			draw_line(a, b, col, w)
	var e: Vector2 = pts[-1]
	var d: Vector2 = (e - (pts[-2] as Vector2)).normalized()
	_arrow_head(e, d, k_px(9.0), col)


func _arrow_head(tip: Vector2, d: Vector2, s: float, col: Color) -> void:
	if d == Vector2.ZERO:
		return
	var o := d.orthogonal()
	var P := PackedVector2Array([tip + d * s * 0.6, tip - d * s * 0.6 + o * s * 0.7, tip - d * s * 0.6 - o * s * 0.7])
	if Geometry2D.triangulate_polygon(P).size() > 0:
		draw_colored_polygon(P, col)


## "At once", "After 5 s", "When attacked", "When Vanguard engages", "On signal".
func trigger_text(b: Dictionary) -> String:
	var tr: Dictionary = b.get("trigger", {"kind": "now", "v": 0})
	match str(tr["kind"]):
		"after":
			return "After %d s" % int(tr["v"])
		"attacked":
			return "When attacked"
		"engages":
			var o := run.battalion(int(tr["v"]))
			return "When %s engages" % (str(o["name"]) if not o.is_empty() else "?")
		"signal":
			return "On signal"
	return "At once"


func _end_text(b: Dictionary) -> String:
	return {"hold": "Hold", "engage": "Engage", "pursue": "Pursue", "return": "Return"}.get(str(b.get("end", "hold")), "Hold")


# ------------------------------------------------------------------ input
## Only the planner's own handles are taken (name plates, and from two boxes the knob and waypoints); everything else
## falls through to the screen (cards on plots) and the field (pan, zoom).
func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and _p.is_empty():
		_ehover = _enemy_at(e.position)  # the name of the enemy company under the pointer
	if e is InputEventMouseButton and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		var mb := e as InputEventMouseButton
		if mb.pressed:
			_ehover = _enemy_at(mb.position)  # a tap names it (touch has no hover)
			var h := hit(mb.position)
			if h.is_empty():
				return
			_p = {"kind": h["kind"], "bid": int(h.get("bid", -1)), "idx": int(h.get("idx", -1)), "from": mb.position, "moved": false}
			accept_event()
		elif not _p.is_empty():
			_release(mb.position)
			accept_event()
	elif e is InputEventMouseMotion and not _p.is_empty():
		_motion(e.position)
		accept_event()


## The enemy company whose outline holds local point lp, or -1.
## Enemy company k's outline (sim px): the convex hull of its soldiers' slots, grown a little and rounded.
func _ehull(k: int, post: Vector2, sl: Array) -> PackedVector2Array:
	var key := "%d|%s|%d" % [k, post, sl.size()]
	if _ehulls.get(k, [""])[0] == key:
		return _ehulls[k][1]
	var pts := PackedVector2Array(sl) if sl.size() >= 3 else PackedVector2Array([post + Vector2(-12, -6), post + Vector2(12, -6), post + Vector2(12, 6), post + Vector2(-12, 6)])
	var H := Geometry2D.convex_hull(pts)
	var G := Geometry2D.offset_polygon(H, 5.0, Geometry2D.JOIN_ROUND)
	var out: PackedVector2Array = G[0] if not G.is_empty() else H
	# a round join makes many points: keep about one in three (the outline stays smooth at this size)
	if out.size() > 24:
		var thin := PackedVector2Array()
		for i in range(0, out.size(), 3):
			thin.append(out[i])
		out = thin
	_ehulls[k] = [key, out]
	return out


func _enemy_at(lp: Vector2) -> int:
	for k in _epolys.size():
		if Geometry2D.is_point_in_polygon(lp, _epolys[k]):
			return k
	return -1


func _cancel() -> void:
	_p = {}
	ghost_at = Vector2i(-1, -1)
	draft = []


## What planner handle is under a local point: {kind: knob|wp|plate, bid, idx}, or {} for none.
func hit(lp: Vector2) -> Dictionary:
	var tr := k_px(24.0)
	if multi() and sel >= 0 and Battalions.at_of(run, sel).x >= 0:
		if not run.battalion_sids(sel).is_empty() and lp.distance_to(_knob(sel)) <= tr:
			return {"kind": "knob", "bid": sel}
		var R := _route_pts(sel)
		for k in R.size():
			if lp.distance_to(S(R[k])) <= tr:
				return {"kind": "wp", "bid": sel, "idx": k}
	for b in run.battalions:
		var bid := int(b["id"])
		if Battalions.at_of(run, bid).x >= 0 and _plate_rect(bid).grow(k_px(6.0)).has_point(lp):
			return {"kind": "plate", "bid": bid}
	return {}


func _motion(lp: Vector2) -> void:
	if not bool(_p["moved"]) and lp.distance_to(_p["from"]) < k_px(10.0):
		return
	_p["moved"] = true
	match str(_p["kind"]):
		"plate":
			if not multi():
				return  # one box stays where it is
			if sel != int(_p["bid"]):
				select(int(_p["bid"]))
			if not _p.has("off"):
				_p["off"] = _block_rect(Battalions.at_of(run, sel), sel).get_center() - W(_p["from"])
			var t := field.map.tile_at(W(lp) + (_p["off"] as Vector2))
			var B := Battalions.size_of(run.battalion(sel))
			ghost_at = Vector2i(t.x - B.x / 2, t.y - B.y / 2)
		"knob":
			var w := W(lp)
			if draft.is_empty() or (draft[-1] as Vector2).distance_to(w) > 6.0:
				draft.append(w)
		"wp":
			var R: Array = run.battalion(sel)["route"]
			var pt := Battalions.plot_of(field.map, W(lp))
			R[int(_p["idx"])] = [snappedf(pt.x, 0.1), snappedf(pt.y, 0.1)]
			run.battalion(sel)["route_set"] = true


func _release(lp: Vector2) -> void:
	var g := _p
	_p = {}
	if not bool(g["moved"]):
		_tap(g)
		return
	match str(g["kind"]):
		"plate":
			var to := ghost_at
			ghost_at = Vector2i(-1, -1)
			if to.x > -99 and sel >= 0 and to != Battalions.at_of(run, sel):
				if Battalions.place(run, sel, to):
					Sound.sfx("stamp", -6.0)
					_changed()
				else:
					Sound.sfx("click", -6.0, 0.0, 0.7)
					screen._toast("The box doesn't fit there.")
		"knob":
			var pts := simplify(_start_px(sel), draft, int(run.bat_cfg()["max_waypoints"]))
			draft = []
			if not pts.is_empty():
				set_route_px(sel, pts)
		"wp":
			Sound.sfx("click", -10.0)
			_changed(false)


func _tap(g: Dictionary) -> void:
	match str(g["kind"]):
		"plate", "knob":
			var bid := int(g["bid"])
			select(-1 if bid == sel and str(g["kind"]) == "plate" else bid)
			Sound.sfx("click", -10.0)
		"wp":
			var R: Array = run.battalion(sel)["route"]
			R.remove_at(int(g["idx"]))
			run.battalion(sel)["route_set"] = true
			Sound.sfx("click", -8.0, 0.0, 0.8)
			_changed(false)


## Keep the drawn path's shape in at most n waypoints (the end point, then the points furthest off the line so far).
static func simplify(start: Vector2, path: Array, n: int) -> Array:
	if path.is_empty():
		return []
	var out: Array = [path[-1]]
	var idx: Array = [path.size() - 1]
	while out.size() < n:
		var best := -1
		var bd := 14.0  # sim px: smaller bends are noise
		for k in path.size():
			if idx.has(k):
				continue
			# the segment of the current route this point falls between
			var prev := start
			var nxt: Vector2 = out[0]
			for j in idx.size():
				if int(idx[j]) > k:
					nxt = out[j]
					prev = start if j == 0 else out[j - 1]
					break
			var d := Geometry2D.get_closest_point_to_segment(path[k], prev, nxt).distance_to(path[k])
			if d > bd:
				bd = d
				best = k
		if best < 0:
			break
		var at := 0
		while at < idx.size() and int(idx[at]) < best:
			at += 1
		idx.insert(at, best)
		out.insert(at, path[best])
	return out


func set_route_px(bid: int, pts: Array) -> void:
	var P: Array = []
	for p in pts:
		var q := Battalions.plot_of(field.map, p)
		P.append([snappedf(q.x, 0.1), snappedf(q.y, 0.1)])
	if run.set_route(bid, P):
		Sound.sfx("whoosh", -10.0, 0.05, 1.2)
		_changed(false)


func select(bid: int) -> void:
	sel = bid
	_bkey = ""
	_tkey = ""
	if bid >= 0:
		screen.selected = -1
	queue_redraw()


func _changed(rebuild := true) -> void:
	_bkey = ""
	_tkey = ""
	if rebuild:
		changed.emit()
	queue_redraw()


# ------------------------------------------------------------------ cards in and out
## While a card is dragged: what dropping it at p would do, when that is the box rules talking ("" otherwise).
func drop_label(sid: int, p: Vector2) -> String:
	if not visible or not get_global_rect().has_point(p):
		return ""
	var t := field.ground_tile(field.cam.ground_at(p))
	if not run.board.inside(t):
		return ""
	if Battalions.at_tile(run, t) < 0 and sid != run.retinue:
		return "Cards go in a box"
	if not Battalions.can_put(run, sid, t):
		return "A sealed box keeps %d" % Battalions.min_cards()
	return ""


## Seal box bid: the next box opens (and its panel with it).
func seal(bid: int) -> void:
	var nm := str(run.battalion(bid).get("name", ""))
	var nb := run.seal(bid)
	if nb < 0:
		screen._toast("A box needs %d cards to seal (it has %d)." % [Battalions.min_cards(), run.battalion_sids(bid).size()])
		Sound.sfx("click", -6.0, 0.0, 0.7)
		return
	Sound.sfx("stamp", -2.0)
	Sound.sfx("horn", -12.0)
	UIKit.buzz(40)
	if nb > 0:
		screen._toast("%s is sealed. Box %s, %s, opens: new cards go there." % [nm, ROMAN[mini(run.battalions.size() - 1, ROMAN.size() - 1)], str(run.battalion(nb)["name"])])
		select(nb)
	else:
		var na := Battalions.next_slot_age(run)
		var more := (" Box %s opens when your troops reach Age %s." % [ROMAN[mini(run.battalions.size(), ROMAN.size() - 1)], ROMAN[na - 1]]) if na > 0 else ""
		screen._toast("%s is sealed. %s" % [nm, ("Every box is raised (%d of %d).%s" % [run.battalions.size(), Battalions.slots(run), more]) if run.battalions.size() >= Battalions.slots(run) else ""])
	_changed()
	field.fit_plan_camera()


# ------------------------------------------------------------------ the tool row, the box bar and the box panel
func _build_tools() -> void:
	UIKit.use("plan")
	tools = VBoxContainer.new()
	tools.add_theme_constant_override("separation", 4)
	tools.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tools.z_index = 2
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tools.add_child(row)
	var h := k_px(44.0)
	# (no Auto: the player places every card by hand; Fit is in the top bar)
	for it in [["view", "3D", _toggle_view]]:
		var b := UIKit.button(str(it[1]), it[2], 16, Vector2(k_px(52.0), h))
		b.name = str(it[0])
		b.focus_mode = Control.FOCUS_NONE
		row.add_child(b)
	(row.get_node("view") as Button).tooltip_text = "Switch between the top-down map and the angled 3D view"
	seal_btn = UIKit.button("Seal", func():
		var a := Battalions.active(run)
		if a >= 0:
			seal(a), 16, Vector2(k_px(96.0), h))
	seal_btn.name = "seal"
	seal_btn.focus_mode = Control.FOCUS_NONE
	seal_btn.tooltip_text = "Seal the box being built (10 cards or more): the next box opens"
	row.add_child(seal_btn)
	tabs = HFlowContainer.new()
	tabs.add_theme_constant_override("h_separation", 4)
	tabs.add_theme_constant_override("v_separation", 4)
	tabs.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tools.add_child(tabs)
	map_layer.add_child.call_deferred(tools)
	builder = Control.new()
	builder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	builder.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	builder.visible = false
	panel_layer.add_child.call_deferred(builder)


## The box bar: a tab per box (its number, name and how full it is) and Seal for the box being built.
func _refresh_tools() -> void:
	if tools == null:
		return
	(tools.get_child(0).get_node("view") as Button).text = "3D" if field.top_down else "Map"
	var a := Battalions.active(run)
	var n := run.battalion_sids(a).size() if a >= 0 else 0
	seal_btn.visible = a >= 0
	seal_btn.disabled = n < Battalions.min_cards()
	seal_btn.text = "Seal box (%d/%d)" % [n, Battalions.min_cards()] if n < Battalions.min_cards() else "Seal box"
	# restyled only when its look changes (a restyle makes new style boxes and overrides: every frame, it re-laid the bar)
	var sk := ("primary" if n >= Battalions.min_cards() else "normal") + "|" + UIKit.skin
	if seal_btn.get_meta("sk", "") != sk:
		seal_btn.set_meta("sk", sk)
		UIKit.style(seal_btn, sk.get_slice("|", 0))
	var key := str(sel) + "|" + str(a)
	for b in run.battalions:
		key += "|%s:%d:%s" % [b["name"], run.battalion_sids(int(b["id"])).size(), b.get("sealed", false)]
	if key == _tkey:
		return
	_tkey = key
	UIKit.clear(tabs)
	for k in run.battalions.size():
		var b: Dictionary = run.battalions[k]
		var bid := int(b["id"])
		var cnt := run.battalion_sids(bid).size()
		var tag := "sealed" if bool(b.get("sealed", false)) else ("building" if bid == a else "")
		var tb := UIKit.button("%s %s  %d/%d%s" % [ROMAN[k % ROMAN.size()], str(b["name"]), cnt, Battalions.max_cards(), ("  · " + tag) if tag != "" else ""],
			func(): select(-1 if sel == bid else bid), 15, Vector2(0, k_px(40.0)))
		tb.focus_mode = Control.FOCUS_NONE
		UIKit.style(tb, "tab_on" if bid == sel else "tab")
		tb.tooltip_text = "Open %s's panel" % str(b["name"])
		tabs.add_child(tb)


func _toggle_view() -> void:
	field.top_down = not field.top_down
	field.fit_plan_camera()
	_bkey = ""


func _refresh_builder() -> void:
	if builder == null or not builder.is_inside_tree():
		return
	var key := ""
	if sel >= 0 and not run.battalion(sel).is_empty():
		key = JSON.stringify(run.battalion(sel)) + str(run.battalion_sids(sel)) + str(multi()) + str(Battalions.active(run)) + str(screen.compact) + str(get_viewport_rect().size)
	if key == _bkey:
		return
	_bkey = key
	UIKit.clear(builder)
	if key == "":
		return
	UIKit.use("plan")
	var b := run.battalion(sel)
	var M := multi()
	var vs := get_viewport_rect().size
	var w := clampf(vs.x * 0.26, k_px(240.0), 330.0)
	bpanel = PanelContainer.new()
	bpanel.add_theme_stylebox_override("panel", UIKit.sbt("panel_dark", 5, Vector4(12, 10, 12, 10)))
	bpanel.position = Vector2(vs.x - w - 8.0, float(screen.TOP_H) + 6.0)
	bpanel.size = Vector2(w, vs.y - float(screen.TOP_H) - 12.0)
	bpanel.mouse_filter = Control.MOUSE_FILTER_STOP
	builder.add_child(bpanel)
	var sc := ScrollContainer.new()
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	bpanel.add_child(sc)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(v)
	var head := HBoxContainer.new()
	v.add_child(head)
	var k := run.battalions.find(b)
	var tl := UIKit.title_label(("%s  %s" % [ROMAN[k % ROMAN.size()], str(b["name"])]).to_upper(), 26, UIKit.GOLD)
	tl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(tl)
	var x := UIKit.button("X", func(): select(-1), 16, Vector2(k_px(44.0), k_px(40.0)))
	x.tooltip_text = "Close"
	head.add_child(x)
	var sids := run.battalion_sids(sel)
	var troops := 0
	for sid in sids:
		troops += int(run.stack(int(sid))["troops"])
	var stats := HBoxContainer.new()
	stats.add_theme_constant_override("separation", 14)
	v.add_child(stats)
	for it in [["Cards", "%d/%d" % [sids.size(), Battalions.max_cards()]], ["Troops", "%d" % troops], ["Speed", "%d" % int(run.battalion_speed(sel))]]:
		var c := VBoxContainer.new()
		c.add_theme_constant_override("separation", -2)
		c.add_child(UIKit.label(str(it[0]), 14, UIKit.DIM))
		var nl := UIKit.label(str(it[1]), 22, UIKit.INK)
		nl.add_theme_font_override("font", UIKit.font("num"))
		c.add_child(nl)
		stats.add_child(c)
	# sealing
	var sealed := bool(b.get("sealed", false))
	if sealed:
		v.add_child(_wrap(UIKit.label("Full and sealed. You can still rearrange, swap and upgrade its cards, or change its formation." , 14, UIKit.DIM), w))
	elif sel == Battalions.active(run):
		var need := Battalions.min_cards() - sids.size()
		v.add_child(_wrap(UIKit.label("Being built: new cards join this box. %s" % ("Seal it to open the next box." if need <= 0 else "%d more card%s and it can be sealed." % [need, "" if need == 1 else "s"]), 14, UIKit.INK), w))
		var sb := UIKit.button("Seal %s" % str(b["name"]), seal.bind(sel), 18, Vector2(0, k_px(44.0)))
		sb.disabled = need > 0
		UIKit.style(sb, "primary" if need <= 0 else "normal")
		sb.focus_mode = Control.FOCUS_NONE
		v.add_child(sb)
	# [formations] the line-up it takes (section 17.9): a tab per formation, drawn as it stands; then what it does
	v.add_child(UIKit.label("FORMATION", 14, UIKit.DIM))
	var ff := HFlowContainer.new()
	ff.add_theme_constant_override("h_separation", 6)
	ff.add_theme_constant_override("v_separation", 6)
	ff.name = "Formations"
	v.add_child(ff)
	var fm := Battalions.form_of(b)
	for f in Battalions.forms():
		ff.add_child(FormationCard.make(str(f), str(f) == fm, func():
			if not run.set_form(sel, str(f)):
				screen._toast("No room for a %s there." % str(Battalions.cfg()["forms"][str(f)]["name"]))
			_changed()))
	var FD: Dictionary = Battalions.cfg()["forms"][fm]
	v.add_child(_wrap(UIKit.label("%s %s: %s" % [str(FD["name"]), str(FD["notation"]), str(FD.get("about", ""))], 14, UIKit.INK), w))
	v.add_child(_wrap(UIKit.label("+ " + str(FD.get("good", "")), 14, UIKit.GREEN), w))
	v.add_child(_wrap(UIKit.label("- " + str(FD.get("bad", "")), 14, UIKit.RED.lightened(0.25)), w))
	# the rows and what they give
	var RW: Dictionary = Battalions.cfg().get("rows", {})
	var BT := Battalions.block_tiles(Battalions.at_of(run, sel), fm) if Battalions.at_of(run, sel).x >= 0 else {}
	for rk in Battalions.row_names():
		var R: Dictionary = RW.get(rk, {})
		var n := Battalions.row_sids(run, sel, str(rk)).size()
		var cap := (BT.get(rk, []) as Array).size()
		if cap == 0:
			continue
		v.add_child(_wrap(UIKit.label("%s ROW (%d/%d): %s" % [str(rk).to_upper(), n, cap, str(R.get("desc", ""))], 14, UIKit.DIM), w))
	# combos live in this box
	var combos := Battalions.combos(run).filter(func(X): return int(X["bid"]) == sel and not str(X["id"]).begins_with("row_"))
	if not combos.is_empty():
		v.add_child(UIKit.label("COMBOS", 14, UIKit.DIM))
	for X in combos:
		v.add_child(_wrap(UIKit.label("%s: %s" % [X["name"], X["desc"]], 14, UIKit.GREEN), w))
	if not M:
		v.add_child(_wrap(UIKit.label("With two boxes or more you plan the attack: each box gets a route, a trigger and an order for the end of its route.", 14, UIKit.DIM), w))
		return
	# the trigger
	v.add_child(UIKit.label("MOVES", 14, UIKit.DIM))
	var tf := HFlowContainer.new()
	tf.add_theme_constant_override("h_separation", 4)
	tf.add_theme_constant_override("v_separation", 4)
	v.add_child(tf)
	var tk := str(b["trigger"]["kind"])
	for it in [["now", "At once"], ["after", "After %d s" % maxi(1, int(b["trigger"]["v"]) if tk == "after" else 5)], ["attacked", "When attacked"], ["engages", "With..."], ["signal", "On signal"]]:
		var kind := str(it[0])
		var btn := _pick_btn(str(it[1]) if kind != "engages" or tk != "engages" else trigger_text(b), kind == tk, _set_trigger.bind(kind))
		tf.add_child(btn)
	if tk == "after":
		var hb := HBoxContainer.new()
		hb.add_child(UIKit.button("-", func(): _bump_after(-1), 18, Vector2(k_px(44.0), k_px(40.0))))
		hb.add_child(UIKit.button("+", func(): _bump_after(1), 18, Vector2(k_px(44.0), k_px(40.0))))
		tf.add_child(hb)
	# the end of the route
	v.add_child(UIKit.label("AT THE END OF ITS ROUTE", 14, UIKit.DIM))
	var ef := HFlowContainer.new()
	ef.add_theme_constant_override("h_separation", 4)
	ef.add_theme_constant_override("v_separation", 4)
	v.add_child(ef)
	for e in run.bat_cfg()["ends"]:
		ef.add_child(_pick_btn(_end_text({"end": e}), str(b["end"]) == str(e), func():
			run.set_end(sel, str(e))
			_changed(false)))
	# route and reserve
	var af := HFlowContainer.new()
	af.add_theme_constant_override("h_separation", 4)
	af.add_theme_constant_override("v_separation", 4)
	v.add_child(af)
	var res := bool(b.get("reserve", false))
	af.add_child(_pick_btn("Reserve", res, func():
		run.battalion(sel)["reserve"] = not bool(run.battalion(sel).get("reserve", false))
		_changed()))
	af.add_child(UIKit.button("Clear route", func():
		run.set_route(sel, [])
		_changed(false), 15, Vector2(0, k_px(40.0))))
	af.add_child(UIKit.button("Default route", func():
		run.set_route(sel, Battalions.default_route(run, sel))
		_changed(false), 15, Vector2(0, k_px(40.0))))
	v.add_child(_wrap(UIKit.label("Drag from the gold knob to draw its route; drag the name plate to move the box.", 14, UIKit.DIM), w))


func _wrap(l: Label, w: float) -> Label:
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(w - 30.0, 0)
	return l


func _pick_btn(text: String, on: bool, cb: Callable) -> Button:
	var b := UIKit.button(text, cb, 15, Vector2(0, k_px(40.0)))
	UIKit.style(b, "tab_on" if on else "tab")
	b.focus_mode = Control.FOCUS_NONE
	return b


func _set_trigger(kind: String) -> void:
	var b := run.battalion(sel)
	var v := 0
	match kind:
		"after":
			v = 5
		"engages":
			# cycle through the other boxes
			var others: Array = run.battalions.filter(func(o): return int(o["id"]) != sel and not run.battalion_sids(int(o["id"])).is_empty()).map(func(o): return int(o["id"]))
			if others.is_empty():
				screen._toast("Fill another box first.")
				return
			var cur := int(b["trigger"]["v"]) if str(b["trigger"]["kind"]) == "engages" else -1
			var k := others.find(cur)
			v = others[(k + 1) % others.size()]
	run.set_trigger(sel, kind, v)
	Sound.sfx("click", -10.0)
	_changed(false)


func _bump_after(d: int) -> void:
	var b := run.battalion(sel)
	run.set_trigger(sel, "after", int(b["trigger"]["v"]) + d)
	_changed(false)
