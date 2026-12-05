class_name BattleTug
extends Control
## The battle's tug of war (top centre of the fight HUD): your army's strength against theirs as one bar that the two
## sides push across. Strength is troops weighted by health, so a battered army reads weaker than its head count.
## - the clash line slides smoothly and flares with sparks where the two colours meet;
## - ground just lost shows as a pale strip that drains away (like a fighting game's damage);
## - chevrons scroll across the side that is gaining, faster the harder it pushes;
## - a notch marks the even point; the verdict (WINNING, HOLDING, LOSING, ...) sits under it, and each side's troop
##   count is on its own end.
## Set `ours`/`theirs` (strength) and `ours_n`/`theirs_n` (troops) every HUD tick.
## Drawn in the Slate & Parchment skin: a thin bar on slate glass with a parchment rule, a gold seam, the troop counts
## as big condensed numbers on its ends.

const H := 16.0
const CAP := 44.0         # room for each end's number
const GLASS := Color(0.086, 0.11, 0.133, 0.78)
const LINE := Color("e6d6b0")
const SEAM := Color("e6c870")
const CAPTION := 15.0    # the verdict caption's size on screen (scaled up on a phone's shrunken canvas)
var ours := 1.0
var theirs := 1.0
var ours_n := 0
var theirs_n := 0
var col_ours := Color("3f8fe0")    # your side
var col_theirs := Color("e04848")  # the enemy
var shown := 0.5      # the clash line on screen (0..1, your share), eased
var _ghost_o := 0.5   # damage ghosts: where each side's edge was a moment ago
var _ghost_t := 0.5
var _hold_o := 0.0
var _hold_t := 0.0
var _hist: Array = []  # [time, share] over the last two seconds, for the momentum
var _time := 0.0
var momentum := 0.0    # share gained per second (+ you are pushing)
var _font: Font
var _bold: Font
var _flare := 0.0


func _ready() -> void:
	custom_minimum_size = Vector2(480, H + 30)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = UIKit.font("num")
	_bold = UIKit.font("bold", "battle")


func share() -> float:
	var tot := ours + theirs
	return 0.5 if tot <= 0.0 else clampf(ours / tot, 0.0, 1.0)


func _process(delta: float) -> void:
	_time += delta
	var s := share()
	var prev := shown
	shown = lerpf(shown, s, 1.0 - exp(-delta * 5.0))
	# the ghosts hold a moment where the edge was, then drain toward it
	if shown < prev - 0.0005:
		_hold_o = 0.45
	if shown > prev + 0.0005:
		_hold_t = 0.45
	_hold_o -= delta
	_hold_t -= delta
	_ghost_o = maxf(shown, _ghost_o if _hold_o > 0.0 else lerpf(_ghost_o, shown, 1.0 - exp(-delta * 2.5)))
	_ghost_t = minf(shown, _ghost_t if _hold_t > 0.0 else lerpf(_ghost_t, shown, 1.0 - exp(-delta * 2.5)))
	_hist.append([_time, s])
	while _hist.size() > 2 and float(_hist[0][0]) < _time - 2.0:
		_hist.pop_front()
	var dtm := _time - float(_hist[0][0])
	var m := (s - float(_hist[0][1])) / dtm if dtm > 0.2 else 0.0
	momentum = lerpf(momentum, m, 1.0 - exp(-delta * 3.0))
	_flare = maxf(0.0, _flare - delta * 2.0)
	if absf(s - prev) > 0.01:
		_flare = 1.0
	queue_redraw()


func verdict() -> Array:
	var s := shown
	if theirs_n <= 0 and ours_n > 0:
		return ["VICTORY", SEAM]
	if s > 0.8:
		return ["ROUTING THEM", SEAM]
	if s > 0.6:
		return ["WINNING", Color("7fd8ff")]
	if s > 0.53 or (s > 0.47 and momentum > 0.01):
		return ["GAINING" if momentum > 0.005 else "AHEAD", Color("a9e4ff")]
	if s >= 0.47:
		return ["EVEN", Color("eef5fa")]
	if s >= 0.3:
		return ["LOSING", Color("ff8a80")]
	return ["ON THE BRINK", Color("ff5f5f")]


func _draw() -> void:
	var w := size.x
	var x0 := CAP
	var x1 := w - CAP
	var bw := x1 - x0
	var y0 := 4.0
	var cut := x0 + bw * shown
	# a slim glass well with a parchment rule along the top
	draw_rect(Rect2(x0 - 2, y0 - 2, bw + 4, H + 4), GLASS)
	draw_rect(Rect2(x0 - 2, y0 - 3, bw + 4, 1), LINE)
	draw_rect(Rect2(x0 - 2, y0 + H + 2, bw + 4, 1), Color(LINE, 0.35))
	# the two sides, each lit along the top and shaded along the bottom
	_fill(Rect2(x0, y0, cut - x0, H), col_ours)
	_fill(Rect2(cut, y0, x1 - cut, H), col_theirs)
	# damage ghosts: ground lost a moment ago, draining
	if _ghost_o > shown + 0.002:
		draw_rect(Rect2(cut, y0 + 2, bw * (_ghost_o - shown), H - 4), Color(1.0, 0.95, 0.85, 0.55))
	if _ghost_t < shown - 0.002:
		var gx := x0 + bw * _ghost_t
		draw_rect(Rect2(gx, y0 + 2, cut - gx, H - 4), Color(1.0, 0.95, 0.85, 0.55))
	# momentum: chevrons scrolling across the side that is gaining
	var mo := clampf(momentum * 12.0, -1.0, 1.0)
	if absf(mo) > 0.08:
		var dir := signf(mo)
		var spd := 30.0 + 90.0 * absf(mo)
		var span0 := x0 if dir > 0.0 else cut
		var span1 := cut if dir > 0.0 else x1
		var step := 14.0
		var ph := fmod(_time * spd, step)
		var cx := span0 + (ph if dir > 0.0 else step - ph)
		var cn := 0
		while cx < span1 - 4.0 and cn < 200:
			cn += 1
			var a := 0.18 + 0.3 * absf(mo)
			var tip := Vector2(cx + 4.0 * dir, y0 + H * 0.5)
			draw_polyline(PackedVector2Array([Vector2(cx - 2.0 * dir, y0 + 4), tip, Vector2(cx - 2.0 * dir, y0 + H - 4)]), Color(1, 1, 1, a), 2.0)
			cx += step
	# the even point
	var mid := x0 + bw * 0.5
	draw_rect(Rect2(mid - 1, y0 - 4, 2, 4), LINE)
	draw_rect(Rect2(mid - 1, y0 + H, 2, 4), LINE)
	# the clash line: an amber seam with sparks
	var fl := 0.6 + 0.4 * sin(_time * 18.0) + _flare * 0.6
	draw_rect(Rect2(cut - 2, y0 - 2, 4, H + 4), Color(SEAM, clampf(0.75 + 0.25 * fl, 0.0, 1.0)))
	draw_rect(Rect2(cut - 1, y0 - 4, 2, H + 8), Color(1, 1, 1))
	for k in 5:
		var sd := float(k) * 1.7 + floorf(_time * 14.0)
		var hx := fmod(sin(sd * 12.9898) * 43758.5453, 1.0)
		var hy := fmod(sin(sd * 78.233) * 12345.678, 1.0)
		var r := absf(hx) * (4.0 + 6.0 * _flare)
		var sp := Vector2(cut + (r if k % 2 == 0 else -r), y0 + absf(hy) * H)
		draw_rect(Rect2(sp.round(), Vector2(2, 2)), Color(1.0, 0.9, 0.5, 0.8))
	# the ends: each side's troops
	_end_cap(Vector2(0, y0), str(ours_n), col_ours, false)
	_end_cap(Vector2(w - CAP, y0), str(theirs_n), col_theirs, true)
	# the verdict, under the even point
	var V := verdict()
	var txt: String = V[0]
	var fs := int(ceil(CAPTION * UIKit.screen_k()))
	var tw := _bold.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var tp := Vector2(mid - tw / 2.0, y0 + H + 4 + fs)
	draw_string_outline(_bold, tp, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 4, Color(0.02, 0.03, 0.05, 0.9))
	draw_string(_bold, tp, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, V[1])


func _fill(r: Rect2, c: Color) -> void:
	if r.size.x <= 0.0:
		return
	# flat glass-lit fill: a bright top line, a darker foot
	draw_rect(r, c)
	draw_rect(Rect2(r.position, Vector2(r.size.x, 2)), c.lightened(0.4))
	draw_rect(Rect2(r.position + Vector2(0, r.size.y - 3), Vector2(r.size.x, 3)), c.darkened(0.3))


## A side's troop count, big and condensed, beside its end of the bar (right-aligned on the left, left on the right).
func _end_cap(p: Vector2, txt: String, c: Color, right: bool) -> void:
	var fs := 28 if txt.length() < 4 else 22
	var tw := _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var tp := Vector2(p.x + (6.0 if right else CAP - 6.0 - tw), p.y + H * 0.5 + fs * 0.36)
	draw_string_outline(_font, tp, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 4, Color(0.02, 0.03, 0.05, 0.9))
	draw_string(_font, tp, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, c.lightened(0.35))
