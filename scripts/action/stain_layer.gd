class_name StainLayer
extends Node2D
## Blood on the ground: small soft specks where splashes land and irregular pools spreading under the fallen, each a
## smooth polygon with a feathered rim (antialiased at any zoom, no pixel steps). Drawn above the terrain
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
## Texels per sim px of the blood texture (set before set_area): the 3D field paints it finer, so the decals stay smooth
## up close.
var res := 1.0
var _tv := PackedVector2Array()  # this paint's triangles (one draw for the whole batch)
var _tc := PackedColorArray()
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
		_vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_LINEAR
		_vp.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
		_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
		add_child(_vp)
		_painter = Node2D.new()
		_painter.draw.connect(_paint)
		_vp.add_child(_painter)
	res = clampf(res, 0.5, 4096.0 / maxf(1.0, maxf(sz.x, sz.y * flat)))
	_painter.scale = Vector2(res, res)
	_vp.size = Vector2i(maxi(1, int(ceil(sz.x * res))), maxi(1, int(ceil(sz.y * flat * res))))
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
	_flush(_painter)
	_pend.clear()


## A soft irregular blob into this batch: centre c, radii rx, ry (px), its outline wandering by `jag`, a feathered rim
## `fe` px wide fading to nothing (so its edge is smooth at any zoom), its shape from `sd`.
func _blob(c: Vector2, rx: float, ry: float, col: Color, sd: int, jag: float, fe: float, n := 8) -> void:
	var s1 := float(sd % 97) * 0.37
	var s2 := float(sd % 89) * 0.61
	var s3 := float(sd % 83) * 0.83
	var c0 := Color(col, 0.0)
	var pin := PackedVector2Array()
	var pout := PackedVector2Array()
	pin.resize(n)
	pout.resize(n)
	for q in n:
		var a := (float(q) + 0.35 * sin(s3 + q * 2.1)) * TAU / n
		var k := 1.0 + jag * (0.55 * sin(3.0 * a + s1) + 0.3 * sin(5.0 * a + s2) + 0.15 * sin(9.0 * a + s3))
		var u := Vector2(cos(a), sin(a))
		pin[q] = c + Vector2(u.x * rx, u.y * ry) * k
		pout[q] = pin[q] + Vector2(u.x, u.y * flat) * fe
	for q in n:
		var q1 := (q + 1) % n
		_tv.append_array([c, pin[q], pin[q1], pin[q], pout[q], pout[q1], pin[q], pout[q1], pin[q1]])
		_tc.append_array([col, col, col, col, c0, c0, col, c0, col])


func _flush(ci: CanvasItem) -> void:
	if _tv.is_empty():
		return
	var ix := PackedInt32Array()
	ix.resize(_tv.size())
	for k in _tv.size():
		ix[k] = k
	RenderingServer.canvas_item_add_triangle_array(ci.get_canvas_item(), ix, _tv, _tc)
	_tv = PackedVector2Array()
	_tc = PackedColorArray()


func _draw_item(ci: CanvasItem, it: Array) -> void:
	var fe := 0.6 / maxf(res, 1.0) + 0.25  # (about a texel of feather, whatever the texture's scale)
	if str(it[0]) == "s":
		# a speck: a small soft droplet, and beside it a satellite or two flung off it (set by where it fell)
		var p: Vector2 = it[1]
		var sz: float = it[2]
		var col: Color = it[3]
		var at := Vector2(p.x, p.y * flat)
		var h := absi((int(p.x * 8.0) * 73856093) ^ (int(p.y * 8.0) * 19349663))
		var r := maxf(0.35, sz * 0.42)
		_blob(at, r, r * flat, col, h, 0.35, fe, 7)
		for k in (h >> 3) % 3:
			var a := float((h >> (5 + k * 4)) % 16) * TAU / 16.0
			var d := Vector2(cos(a), sin(a) * flat) * r * (1.4 + 0.5 * k)
			_blob(at + d, r * (0.45 - 0.1 * k), r * (0.45 - 0.1 * k) * flat, col, h + k * 31, 0.2, fe, 5)
		return
	# a pool: an irregular slick (a wandering outline and a lobe or two where it ran), a darker heart soaking in
	var c: Vector2 = it[1]
	var R: float = it[2]
	var pc: Color = it[3]
	var sd: int = it[4]
	if R < 1.0:
		return
	var at2 := Vector2(c.x, c.y * flat)
	var cl := Color(pc, 1.0)
	_blob(at2, R, R * flat, cl, sd, 0.32, fe + R * 0.06, 16)
	for k in 2:
		var a := float((sd * 7 + k * 151) % 360) * PI / 180.0
		var o := Vector2(cos(a), sin(a) * flat) * R * 0.8
		_blob(at2 + o, R * (0.38 - 0.1 * k), R * (0.38 - 0.1 * k) * flat, cl, sd + 11 * k, 0.3, fe, 9)
	_blob(at2, R * 0.55, R * 0.55 * flat, Color(pc.darkened(0.35), 0.8), sd + 5, 0.25, R * 0.25, 12)


## The blood's texture (premultiplied, the area's size in px; null before set_area).
func texture() -> Texture2D:
	return _vp.get_texture() if _vp != null else null


func _draw() -> void:
	if _vp != null:
		if not external:
			draw_texture_rect(_vp.get_texture(), Rect2(Vector2.ZERO, Vector2(_area.x, _area.y * flat)), false)
		return
	# no area given: draw what's pending straight away (it lasts only until the next redraw)
	for it in _pend:
		_draw_item(self, it)
	_flush(self)
	_pend.clear()
