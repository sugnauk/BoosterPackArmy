class_name UnitPortrait
extends Node
## Pixel-art portraits of the low-poly 3D units for the UI (the army tray, the unit inspector, the trading cards and the
## booster reveal), in the same look as the general's (KingPixelView): each model is rendered small by an orthographic
## camera in a world of its own and shown through shaders/king_pixel.gdshader (crisp pixels, banded light, a one-pixel
## outline).
##
## Cheap on the web: a portrait is baked once and cached as plain textures. One render pass of a hidden "studio"
## viewport bakes up to ROWS units at once, each as a strip of cells: a still (Idle, at rest) and ATK_FRAMES frames of its
## Attack clip (for the reveal and the inspector, played back as a flip-book). Nothing renders again after that while it
## stays cached: each cache keeps its most recently used CAP / HD_CAP portraits (the Binder can show hundreds), and an
## evicted one is baked again if it is asked for later. A portrait on screen keeps its own textures either way.
##
## Which model: the card's own (Units3D.key_for_card: the campaign armies, their commanders), or for your recruits the
## campaign unit standing in for them (data/deck/recruit_models.json, tools/build_recruit_models.py). Cards with neither,
## and headless runs (tests), get no portrait: PortraitRect shows the unit's sprite instead.
##
## Smooth stills (shot(key, true)): the trading cards' windows show the same low-poly model rendered at HD_CELL with
## multisampling and mipmaps, drawn smooth (no pixel shader), so a card has no pixel art at any size. Their own studio,
## stills only. The boss and enemy portraits (the enemy intel, the boss's entrance card) use the same stills
## (show_still).

const CELL := 72           # render px per portrait (square)
const ATK_FRAMES := 12
const COLS := 1 + ATK_FRAMES
const ROWS := 4            # units baked per pass
const WORLD := 2.0         # world units per cell
const PITCH := 14.0        # degrees the camera looks down
const YAW := 0.5           # the model turned three-quarters toward the camera
const STAND_INS := "res://data/deck/recruit_models.json"
const HD_CELL := 256       # render px per smooth still
## The most portraits each cache keeps (least recently used go first; one still baking is never dropped): a pixel
## portrait (still and Attack flip-book) is about 270 KB, a smooth still about 350 KB, so about 45 MB each at most.
const CAP := 160
const HD_CAP := 120

## A unit's baked portrait: `still` and the Attack flip-book `attack`; `done` once baked (or `failed`).
class Shot extends RefCounted:
	signal baked
	var key := ""
	var still: Texture2D = null
	var attack: Array = []
	var used := Rect2i()    # the figure's bounds in the still (smooth stills: show_still's close framing)
	var done := false
	var failed := false

static var _inst: UnitPortrait = null
static var _shots := {}         # model key -> Shot
static var _hd_inst: UnitPortrait = null
static var _hd_shots := {}      # model key -> Shot (smooth stills)
static var _stand_in := {}      # recruit id -> model key
static var _stand_in_loaded := false
## Off for tests and anything without a real renderer.
static var force_off := false

var vp: SubViewport
var cam: Camera3D
var crowd: ModelCrowd
var queue: Array = []           # Shots waiting to be baked
var hd := false                 # the smooth-stills studio
var cell := CELL
var cols := COLS
var _busy := false


# ------------------------------------------------------------------ which model
## The model a card's portrait shows ("" for none: show the sprite).
static func key_for(card: Dictionary, stage := -1) -> String:
	if card.is_empty():
		return ""
	var db: DataDB = Data
	var k := Units3D.key_for_card(db, card, stage)
	if k == "" and str(card.get("src", "")) in ["recruit", "monster"]:
		k = str(stand_ins().get(str(card.get("id", "")), ""))
	return k if Units3D.has(k) else ""


static func stand_ins() -> Dictionary:
	if not _stand_in_loaded:
		_stand_in_loaded = true
		if FileAccess.file_exists(STAND_INS):
			var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(STAND_INS))
			if j is Dictionary:
				_stand_in = (j as Dictionary).get("units", {})
	return _stand_in


## Whether portraits can be baked here (a real renderer, not a headless test run).
static func available() -> bool:
	if force_off or Engine.has_meta("headless_test"):
		return false
	return DisplayServer.get_name() != "headless" and not Units3D.index().is_empty()


## The portrait of a model, baked on demand (watch `baked` unless `done`). Always returns a Shot.
static func shot(key: String, smooth := false) -> Shot:
	var cache := _hd_shots if smooth else _shots
	if cache.has(key):
		var hit: Shot = cache[key]
		cache.erase(key)  # (most recently used last)
		cache[key] = hit
		return hit
	var s := Shot.new()
	s.key = key
	cache[key] = s
	_evict(cache, HD_CAP if smooth else CAP)
	if key == "" or not available() or Units3D.model(key).is_empty():
		s.failed = true
		s.done = true
		return s
	_studio(smooth).queue.append(s)
	return s


## Drop the least recently used baked portraits until the cache holds at most cap (ones still baking stay).
static func _evict(cache: Dictionary, cap: int) -> void:
	if cache.size() <= cap:
		return
	var over := cache.size() - cap
	for k in cache.keys():
		if over <= 0:
			break
		if (cache[k] as Shot).done:
			cache.erase(k)
			over -= 1


## Show a model's smooth still in a TextureRect (the boss and enemy portraits: the enemy intel, the boss's entrance):
## it is cleared at once and gets the still when it is baked, framed close (a square around the figure, banner and
## all), so even a small portrait is all figure. False when there is no model to show here (no key, or no
## renderer: tests), so the caller keeps its sprite. A later call on the same rect wins over a still still baking.
static func show_still(rect: TextureRect, key: String) -> bool:
	rect.set_meta("still_key", key)
	if key == "" or not available() or not Units3D.has(key):
		return false
	var s := shot(key, true)
	if s.failed:
		return false
	rect.texture = null
	rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var put := func() -> void:
		if is_instance_valid(rect) and str(rect.get_meta("still_key", "")) == key and s.still != null:
			rect.texture = _framed(s)
	if s.done:
		put.call()
	else:
		s.baked.connect(put, CONNECT_ONE_SHOT)
	return true


## A smooth still cropped to a square around its figure (with a little air), or the whole still.
static func _framed(s: Shot) -> Texture2D:
	if s.used.size.x <= 0 or s.used.size.y <= 0:
		return s.still
	var n := float(s.still.get_width())
	var side := minf(n, maxf(s.used.size.x, s.used.size.y) * 1.08 + 4.0)
	var c := Vector2(s.used.get_center())
	var o := (c - Vector2(side, side) / 2.0).clamp(Vector2.ZERO, Vector2(n - side, n - side))
	var a := AtlasTexture.new()
	a.atlas = s.still
	a.region = Rect2(o.round(), Vector2(side, side).round())
	return a


## Bake these cards' portraits ahead of time (the bench, a booster's offers), so they're ready when shown.
static func warm(cards: Array, stage := -1) -> void:
	for c in cards:
		var k := key_for(c, stage)
		if k != "":
			shot(k)


static func _studio(smooth := false) -> UnitPortrait:
	if smooth:
		if _hd_inst == null or not is_instance_valid(_hd_inst):
			_hd_inst = UnitPortrait.new()
			_hd_inst.name = "UnitPortraitStudioHD"
			_hd_inst.hd = true
			_hd_inst.cell = HD_CELL
			_hd_inst.cols = 1
			(Engine.get_main_loop() as SceneTree).root.add_child.call_deferred(_hd_inst)
		return _hd_inst
	if _inst == null or not is_instance_valid(_inst):
		_inst = UnitPortrait.new()
		_inst.name = "UnitPortraitStudio"
		var tree := Engine.get_main_loop() as SceneTree
		tree.root.add_child.call_deferred(_inst)
	return _inst


# ------------------------------------------------------------------ the studio
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	vp = SubViewport.new()
	vp.size = Vector2i(cell * cols, cell * ROWS)
	vp.transparent_bg = true
	vp.own_world_3d = true
	vp.msaa_3d = Viewport.MSAA_4X if hd else Viewport.MSAA_DISABLED
	vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(vp)
	var env := Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.background_color = Color(0, 0, 0, 0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.6, 0.68)
	env.ambient_light_energy = 0.9
	var we := WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(deg_to_rad(-48), deg_to_rad(35), 0)
	sun.light_energy = 1.05
	vp.add_child(sun)
	cam = Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.size = WORLD * ROWS
	if hd:
		cam.keep_aspect = Camera3D.KEEP_WIDTH
		cam.size = WORLD * cols
	cam.rotation = Vector3(-deg_to_rad(PITCH), 0, 0)
	cam.position = -_fwd() * 30.0
	cam.far = 80.0
	vp.add_child(cam)
	crowd = ModelCrowd.new()
	crowd.shadows = false
	vp.add_child(crowd)


func _fwd() -> Vector3:
	var p := deg_to_rad(PITCH)
	return Vector3(0, -sin(p), -cos(p))


func _up() -> Vector3:
	var p := deg_to_rad(PITCH)
	return Vector3(0, cos(p), -sin(p))


## The world point at the centre of cell (c, r).
func _cell(c: int, r: int) -> Vector3:
	return Vector3((c - (cols - 1) / 2.0) * WORLD, 0, 0) + _up() * ((ROWS - 1) / 2.0 - r) * WORLD


func _process(_d: float) -> void:
	if _busy or queue.is_empty():
		return
	_bake(queue.slice(0, ROWS))
	queue = queue.slice(ROWS)


func _bake(batch: Array) -> void:
	_busy = true
	crowd.clear()
	var p := deg_to_rad(PITCH)
	var alen := Units3D.clip_len(Units3D.ATTACK)
	for r in batch.size():
		var s: Shot = batch[r]
		var M := Units3D.model(s.key)
		var I := Units3D.info(s.key)
		# (model units: the crowd scales by the model's own size k on top of s0)
		var h := maxf(0.3, float(I.get("height", 1.0)))
		var rad := maxf(0.2, float(I.get("radius", 0.3)))
		var dp: Array = I.get("depth", [-0.4, 0.4])
		var deep := maxf(absf(float(dp[0])), absf(float(dp[1])))
		# fit the whole figure (weapon swings mostly included) inside its cell, standing near the cell's lower edge
		var fit := minf(WORLD * 0.8 / (h * cos(p) + deep * sin(p) * 0.5), WORLD * 0.9 / (2.0 * maxf(rad, deep * 0.7)))
		var s0 := fit / float(M["k"])
		for c in cols:
			var foot := _cell(c, r) - _up() * WORLD * 0.42
			if c == 0:
				crowd.add(s.key, foot, YAW, s0, Units3D.IDLE, Color.WHITE, 0.0, 0.0)
			else:
				var tt := float(c - 1) / float(ATK_FRAMES) * alen
				crowd.add(s.key, foot, YAW, s0, Units3D.ATTACK, Color.WHITE, tt, 0.0)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img: Image = vp.get_texture().get_image() if is_instance_valid(vp) else null
	vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	crowd.clear()
	for r in batch.size():
		var s: Shot = batch[r]
		if img == null or img.is_empty():
			s.failed = true
		else:
			var still := img.get_region(Rect2i(0, r * cell, cell, cell))
			if hd:
				s.used = still.get_used_rect()
				still.generate_mipmaps()
			s.still = ImageTexture.create_from_image(still)
			for c in range(1, cols):
				s.attack.append(ImageTexture.create_from_image(img.get_region(Rect2i(c * cell, r * cell, cell, cell))))
		s.done = true
		s.baked.emit()
	_busy = false
