class_name StainLayer
extends Node2D
## Blood on the ground: pixel stains where splashes land and pools spreading under the fallen. Drawn above the terrain
## and below the units. One per battle (built with the sim, so a new wave starts clean).
##
## The ground keeps everything: each stain and each step of a pool's spread is painted once into a texture that is
## never cleared (a SubViewport in CLEAR_MODE_NEVER, re-rendered only on frames that add something), so a battle can
## soak the field red at the same cost per frame as a clean one: one textured quad, however much blood. Only the
## pools still spreading (at most SPREADING of them) are repainted, each frame they grow.
## (sized by `area`: call set_area with the sim's map size; without it the layer falls back to drawing directly)

const BLOOD_LEVELS := ["full", "reduced", "off"]

## The player's Blood setting (Camp > Settings, saved in the profile): full (default), reduced or off. A web preview
## can force it (?blood=off|reduced|full, for side-by-side captures and performance checks).
static func blood_level() -> String:
	if OS.has_feature("web"):
		var q: Variant = JavaScriptBridge.eval("location.search", true)
		var m := RegEx.create_from_string("blood=(full|reduced|off)").search(str(q)) if q != null else null
		if m:
			return m.get_string(1)
	var tree := Engine.get_main_loop() as SceneTree
	var g = tree.root.get_node_or_null("Game") if tree and tree.root else null
	var v := str(g.p.get("settings", {}).get("blood", "")) if g else ""
	return v if v in BLOOD_LEVELS else "full"


var flat := 0.75  # 1.0 on the 3D battlefield's top-down ground
const SPREADING := 48  # pools spreading at once (older ones finish at once)
const POOL_MAX := 13.0  # a pool fed by many deaths in one place grows to at most this radius (px)
const MERGE := 0.8  # a new pool this close (in radii) to a spreading or settled one feeds it instead
const SETTLED := 256  # settled pools remembered for merging (oldest forgotten; their paint stays)
var stains: Array = []  # the last few stains added (for tests and debugging): [pos, size, colour]
var count := 0  # stains painted this battle
var pools: Array = []   # spreading: [pos, radius now, radius full, colour, seed]
var settled: Array = [] # [pos, radius, colour, seed]
var _pend: Array = []   # ["s", pos, size, col] | ["p", pos, r, col, seed] waiting to be painted
var _vp: SubViewport
var _painter: Node2D
var _area := Vector2.ZERO
var _fresh := 0  # frames left to keep the painter's last batch empty after a paint
## The 3D battlefield samples the blood straight from texture() in its ground shader: this node then draws nothing.
var external := false
## How many frames the blood texture has been re-rendered on (the live layer it sits in needn't follow it then).
var paints := 0
## Told where blood lands (sim point, reach in sim px): the 3D field's BloodDecals show that patch of ground.
var on_mark := Callable()


func set_area(sz: Vector2) -> void:
	_area = sz
	if _vp == null:
		_vp = SubViewport.new()
		_vp.disable_3d = true
		_vp.transparent_bg = true
		_vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
		_vp.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
		_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
		add_child(_vp)
		_painter = Node2D.new()
		_painter.draw.connect(_paint)
		_vp.add_child(_painter)
	_vp.size = Vector2i(maxi(1, int(ceil(sz.x))), maxi(1, int(ceil(sz.y * flat))))
	queue_redraw()


func add(p: Vector2, sz: float, col: Color) -> void:
	count += 1
	if on_mark.is_valid():
		on_mark.call(p, sz + 3.0)
	stains.append([p, sz, col])
	if stains.size() > 64:
		stains.pop_front()
	_pend.append(["s", p, sz, col])


## A pool of blood under a body: it spreads over a second or two to `r` px. Falling where blood already pools feeds
## that pool (it grows, to POOL_MAX) instead of adding another: a hard-fought spot ends up a wide dark slick.
## Around it, a messy scatter of small specks (small and dense, not one big blob).
func pool(p: Vector2, r: float, col: Color) -> void:
	r *= 0.6
	if on_mark.is_valid():
		on_mark.call(p, POOL_MAX * 1.5)
	for q in 6:
		var a := randf() * TAU
		add(p + Vector2(cos(a), sin(a) * 0.8) * r * randf_range(0.9, 2.2), randf_range(1.0, 2.0), col)
	for pl in pools:
		if (pl[0] as Vector2).distance_to(p) < float(pl[2]) * MERGE:
			pl[2] = minf(POOL_MAX, sqrt(float(pl[2]) * float(pl[2]) + r * r * 0.6))
			return
	for k in range(settled.size() - 1, -1, -1):
		var st: Array = settled[k]
		if (st[0] as Vector2).distance_to(p) < float(st[1]) * MERGE and float(st[1]) < POOL_MAX:
			settled.remove_at(k)
			pools.append([st[0], st[1], minf(POOL_MAX, sqrt(float(st[1]) * float(st[1]) + r * r * 0.6)), st[2], st[3]])
			return
	if pools.size() >= SPREADING:
		_settle(pools.pop_front(), true)
	pools.append([p, 0.5, r, col, randi() % 1000])


func _settle(pl: Array, finish: bool) -> void:
	if finish:
		_pend.append(["p", pl[0], pl[2], pl[3], pl[4]])
	settled.append([pl[0], pl[2], pl[3], pl[4]])
	if settled.size() > SETTLED:
		settled.pop_front()


func _process(d: float) -> void:
	var _p0 := Prof.t()
	_tick(d)
	Prof.add("stain.process", _p0)


func _tick(d: float) -> void:
	var keep: Array = []
	for pl in pools:
		var r0 := float(pl[1])
		pl[1] = minf(float(pl[2]), r0 + d * maxf(6.0, float(pl[2])) * 0.45)
		if int(r0) != int(pl[1]) or float(pl[1]) >= float(pl[2]):
			_pend.append(["p", pl[0], pl[1], pl[3], pl[4]])
		if float(pl[1]) >= float(pl[2]):
			_settle(pl, false)
		else:
			keep.append(pl)
	pools = keep
	if _vp == null:
		if not _pend.is_empty():
			queue_redraw()
		return
	if not _pend.is_empty():
		_painter.queue_redraw()
		_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
		_fresh = 2
		paints += 1
	elif _fresh > 0:
		_fresh -= 1
		if _fresh == 0:
			_painter.queue_redraw()  # an empty batch: a stray re-render can't paint the last one twice


## The painter: this frame's new stains and pool growth, onto the never-cleared texture.
func _paint() -> void:
	for it in _pend:
		_draw_item(_painter, it)
	_pend.clear()


func _draw_item(ci: CanvasItem, it: Array) -> void:
	if str(it[0]) == "s":
		var p: Vector2 = it[1]
		var sz: float = it[2]
		var at := Vector2(roundf(p.x), roundf(p.y * flat))
		ci.draw_rect(Rect2(at, Vector2(sz, maxf(1.0, sz * 0.75))), it[3])
		# an irregular speck: a pixel or two more beside it, set by where it fell (so it's the same every repaint)
		var h := (int(at.x) * 73856093) ^ (int(at.y) * 19349663)
		if (h & 3) != 0:
			var nb := [Vector2(-1, 0), Vector2(1, 0), Vector2(0, -1), Vector2(0, 1), Vector2(1, 1), Vector2(-1, 1)]
			ci.draw_rect(Rect2(at + (nb[(h >> 2) % 6] as Vector2) * maxf(1.0, sz * 0.6), Vector2.ONE), it[3])
		return
	# a pool: an irregular blob (a few overlapping discs), a dark heart and a wet highlight
	var c: Vector2 = it[1]
	var r: float = it[2]
	var col: Color = it[3]
	var sd: int = it[4]
	if r < 2.0:
		return  # too small to read (and a sub-pixel disc can't be triangulated)
	var at := Vector2(roundf(c.x), roundf(c.y * flat))
	for k in 4:
		var a := float((sd * 7 + k * 97) % 360) * PI / 180.0
		var o := Vector2(cos(a), sin(a) * flat) * r * 0.45
		ci.draw_circle(at + o, r * (0.55 + 0.1 * k), Color(col, 1.0))
	ci.draw_circle(at, r * 0.55, Color(col.darkened(0.35), 1.0))
	if r > 3.0:
		ci.draw_rect(Rect2(at + Vector2(-r * 0.3, -r * 0.35).round(), Vector2(2, 1)), Color(col.lightened(0.45), 1.0))


## The blood's texture (premultiplied, the area's size in px; null before set_area).
func texture() -> Texture2D:
	return _vp.get_texture() if _vp != null else null


func _draw() -> void:
	if _vp != null:
		if not external:
			draw_texture(_vp.get_texture(), Vector2.ZERO)
		return
	# no area given: draw what's pending straight away (it lasts only until the next redraw)
	for it in _pend:
		_draw_item(self, it)
	_pend.clear()
