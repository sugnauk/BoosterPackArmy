class_name TitleLive
extends Control
## The live title backdrop: the age's title scene (data/title_scenes.json, written by tools/gen_title_art.py --live from
## the same layout as the still pictures) built in-engine from the battle's own models (Units3D through ModelCrowd,
## lighter levels of detail for the back ranks) and props (Props3D: the era's banners flapping, its fires), with
## low-poly smoke and embers, under the age's dusk sky, filmed by a slow camera loop (a push-in on the front rank, a
## lateral dolly, an orbit round the host, a low hero angle). One builder for every age: everything comes from the data.
##
## UIKit.key_art_backdrop shows the still first and adds this over it once the menu is up: it builds a little each frame,
## renders a few frames unseen, then fades in. The still is this scene's own first frame (tools/gen_title_art.py --stills
## films it here: the first shot, cropped round the same focus as the still on every screen shape), and the clock eases
## from a standstill as it fades in, so the picture simply comes to life. The 3D draws at most 30 times a second (phones
## cap the whole title at 30 fps). Not on the Low preset chosen by hand (or ?lowfx); after the battle's performance guard
## has stepped down it starts at its lowest resolution. If the title itself runs slow at its lowest resolution, it fades
## back to the still for the session, and waits a while before it tries again on a later visit (the "title_slow"
## setting). It lives under the hub, so it is freed (its world, its models) when a run starts.

signal shown

const DATA := "res://data/title_scenes.json"
const FPS := 30.0
const FADE_S := 2.5
## The camera loop: [position, look-at, vertical fov]; one closed Catmull-Rom curve through them, SEG_S seconds a
## stretch, so every shot eases into the next and the loop wraps round without a cut. The loop starts on the first, the
## still's shot (each age's own: first_shot()).
const SEG_S := 9.0
const SHOTS := [
	[Vector3(0, 1.9, 3.5), Vector3(0, 2.05, -2.5), 46.4],  # the still's, close over the front rank (first_shot())
	[Vector3(0, 1.35, 7.0), Vector3(0, 1.9, -4), 38.0],  # back a little and over the front rank
	[Vector3(-5.0, 1.5, 8.5), Vector3(-1.5, 1.9, -4), 40.0],  # the dolly, left to right
	[Vector3(5.0, 1.5, 8.5), Vector3(1.5, 1.9, -4), 40.0],
	[Vector3(8.0, 2.4, 6.2), Vector3(0, 1.9, -3), 40.0],  # the orbit, right round to left
	[Vector3(0, 2.7, 9.5), Vector3(0, 2.0, -3), 40.0],
	[Vector3(-8.0, 2.4, 6.2), Vector3(0, 1.9, -3), 40.0],
	[Vector3(-1.8, 0.6, 7.0), Vector3(0, 1.6, -2), 44.0],  # the low hero angle
	[Vector3(1.6, 0.65, 6.6), Vector3(0, 1.6, -2), 44.0],
]
## The performance guard: render scales tried in turn; frames slower than the budget for GUARD_S step down, and at the
## floor the still comes back.
const SCALES := [1.0, 0.75, 0.6, 0.5]
const GUARD_S := 2.0
## A frame this long (the engine caps one at about 0.15 s) is a hitch, not a slow title: the tab or the app back from
## the background, the phone unlocked, a shader compiling, the hub loading something. A few of them start a short grace
## instead of counting toward the guard; only when they keep coming (HITCH_RUN seconds of them, less the time of the
## frames between) are they slowness.
const HITCH_S := 0.1
const HITCH_RUN := 1.0
## After a give-up (the persisted "title_slow": [give-ups, unix time of the last]): hours before the live title tries
## again, by the number of give-ups in a row: the next visit after the first, a day after the second, a week after more.
## A visit where it runs OK_S seconds clears them.
const BACKOFF_H := [0.0, 24.0, 168.0]
const OK_S := 60.0

static var _data := {}

var era := ""
var host: Node  # the hub (its `overlay`: the 3D pauses while a full-screen page covers it)
var built := false
var vp: SubViewport
var view: TextureRect
var world: Node3D
var cam: Camera3D
var crowd: ModelCrowd
var keys: Array = []
var t := 0.0
var start_t := -1.0
var render_scale := 1.0
var _acc := 0.0
var _ft := 0.0
var _slow := 0.0
var _grace := 0.0
var _old_fps := -1
var _air: Array = []  # [crowd item, its height]
var _smoke: MultiMesh
var _puffs: Array = []  # [base, radius, phase, life]
var _embers: MultiMesh
var _sparks: Array = []  # [base, height, speed, phase]
var _phone := false
var _ease := 1.0  # the clock's speed (0 -> 1 while it fades in over the still)
var _ok := 0.0
var _hitch := 0.0
var shots: Array = SHOTS


func _init(id: String, hub: Node = null) -> void:
	era = id
	host = hub
	name = "Live"
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	modulate.a = 0.0


static func data() -> Dictionary:
	if _data.is_empty() and FileAccess.file_exists(DATA):
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATA))
		if j is Dictionary:
			_data = j
	return _data


## Whether this device gets the live title: a display, the 3D models, an age with data, and not the Low preset chosen
## by hand (Auto on a phone is Low too, but phones get the live title and its guard), nor a tripped guard.
static func wanted(id: String) -> bool:
	if DisplayServer.get_name() == "headless" or Engine.has_meta("headless_test") or not data().has(id):
		return false
	if not Units3D.enabled() or not Props3D.available():
		return false
	if Engine.has_meta("title_still"):  # (gave up this session)
		return false
	var g = (Engine.get_main_loop() as SceneTree).root.get_node_or_null("Game")
	var S: Dictionary = g.p.get("settings", {}) if g else {}
	if waiting(S):
		return false
	if Gfx.level() != Gfx.LOW:
		return true
	# Low: only Auto on a phone keeps the live title (a Low chosen in Settings, the old Low effects switch, ?lowfx or
	# the benchmark's override keep the still)
	if Engine.has_meta("gfx_level") or str(S.get("graphics", "auto")) != "auto" or bool(S.get("low_fx", false)):
		return false
	if OS.has_feature("web"):
		var q: Variant = JavaScriptBridge.eval("location.search", true)
		if q != null and str(q).contains("lowfx"):
			return false
	return Gfx.phone()


## Whether the live title is still waiting out its back-off after giving up (settings "title_slow").
static func waiting(S: Dictionary) -> bool:
	var s: Variant = S.get("title_slow")
	if not (s is Array) or (s as Array).size() < 2 or int(s[0]) <= 0:
		return false
	var wait: float = BACKOFF_H[mini(int(s[0]), BACKOFF_H.size()) - 1] * 3600.0
	return Time.get_unix_time_from_system() - float(s[1]) < wait


func _ready() -> void:
	_phone = Gfx.phone()
	render_scale = clampf(float(Gfx.k("render")), SCALES[SCALES.size() - 1], 1.0)
	if Engine.has_meta("deck_3d_light"):  # the battle had to lighten up on this device: start at the floor
		render_scale = maxf(SCALES[SCALES.size() - 1], float(Gfx.k("render_floor")))
	if _phone:
		_old_fps = Engine.max_fps
		Engine.max_fps = 30
	_build()


func _notification(what: int) -> void:
	# back in front (another tab, another app, the phone unlocked): the first frames are no measure of the title
	if what == NOTIFICATION_APPLICATION_FOCUS_IN or what == NOTIFICATION_WM_WINDOW_FOCUS_IN \
			or what == NOTIFICATION_APPLICATION_RESUMED:
		_grace = maxf(_grace, 1.5)
		_ft = 0.0


func _exit_tree() -> void:
	if _old_fps >= 0:
		Engine.max_fps = _old_fps
	for k in keys:  # the title's models leave with it (the battle loads its own)
		Units3D._cache.erase(k)


func _vp_size() -> Vector2i:
	var s := get_viewport_rect().size * render_scale
	return Vector2i(maxi(64, int(s.x)), maxi(36, int(s.y)))


func _build() -> void:
	var D: Dictionary = data()[era]
	shots = SHOTS.duplicate()
	shots[0] = first_shot(D)
	vp = SubViewport.new()
	vp.own_world_3d = true
	vp.size = _vp_size()
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	if Gfx.level() == Gfx.HIGH:
		vp.msaa_3d = Viewport.MSAA_2X
	add_child(vp)
	view = TextureRect.new()
	view.texture = vp.get_texture()
	view.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	view.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	view.stretch_mode = TextureRect.STRETCH_SCALE
	view.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(view)
	get_viewport().size_changed.connect(func(): if vp: vp.size = _vp_size())
	world = Node3D.new()
	vp.add_child(world)
	_light(D)
	_land(D)
	await get_tree().process_frame
	_set_pieces(D)
	await get_tree().process_frame
	crowd = ModelCrowd.new()
	crowd.shadows = false
	crowd.set_process(false)  # stepped with the camera, at the title's frame rate
	world.add_child(crowd)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(era)
	for u in D["units"]:
		var key: String = u[0]
		if not keys.has(key):
			keys.append(key)
			Units3D.model(key)
			await get_tree().process_frame  # one model a frame: the menu stays smooth
			if not is_inside_tree():
				return
		var M := Units3D.model(key)
		if M.is_empty():
			continue
		var p := Vector3(u[1], u[2], u[3])
		var front := p.z > -0.6
		var lod := (1 if _phone else 0) if front else (1 if p.z > -2.6 and not _phone else 2)
		var clip := Units3D.IDLE
		var t0: float = float(u[7]) / Units3D.FPS + rng.randf() * 2.0
		if int(u[6]) == Units3D.ATTACK and not front and rng.randf() < 0.3:
			clip = Units3D.ATTACK  # a war cry: a swing now and then
			t0 = rng.randf() * 4.0
		crowd.add(key, p, float(u[4]), float(u[5]) / float(M["k"]), clip, Color.WHITE, t0, rng.randf_range(0.85, 1.1), lod)
		var it: Dictionary = crowd.items[crowd.items.size() - 1]
		if clip == Units3D.ATTACK:
			it["rest"] = rng.randf_range(2.0, 5.0)
		if p.y > 2.5:
			_air.append([it, p.y, rng.randf() * TAU])
	cam = Camera3D.new()
	cam.far = 420.0
	cam.near = 0.1
	world.add_child(cam)
	cam.current = true
	# each visit starts on the first shot, the still's own frame; a new age at the 15-minute change carries on from the
	# old one's camera (the two live scenes crossfade, the still is not in sight)
	t = start_t if start_t >= 0.0 else 0.0
	_ease = 1.0 if start_t >= 0.0 else 0.0
	_step(0.0)
	for k in 4:  # a few frames unseen (the shaders compile)
		await get_tree().process_frame
		if not is_inside_tree():
			return
	built = true
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	_grace = FADE_S + 1.5
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 1.0, FADE_S).set_trans(Tween.TRANS_SINE)
	tw.parallel().tween_property(self, "_ease", 1.0, FADE_S * 1.6).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_callback(func(): shown.emit())


## The still's shot for an age: close over the front rank, looking down a little across the host as it rises up the
## slope behind, the front rank's faces at FACE_V of the picture (UIKit.TITLE_FOCUS: in shot on every screen shape,
## between the logo and the menu). D["cam"]["fit"] (tools/gen_title_art.py: the share of the picture the front rank
## fills) sets how close.
const STILL_FOV := 46.4  # (the Blender stills' 28 mm lens)
const FACE_Y := 1.15  # the front rank's faces, above the ground
const FACE_V := 0.68
const CAM_Y := 1.9
const CAM_D := 3.5  # the camera's distance from the front rank (at the default fit, 0.5; closer for a higher fit)


static func first_shot(D: Dictionary) -> Array:
	var c: Dictionary = D.get("cam", {}) if D.get("cam") is Dictionary else {}
	var dist := CAM_D * pow(0.5 / float(c.get("fit", 0.5)), 0.3)
	var pos := Vector3(0, CAM_Y, dist)
	var face := atan2(CAM_Y - FACE_Y, dist)
	var below := atan((FACE_V - 0.5) * 2.0 * tan(deg_to_rad(STILL_FOV) * 0.5))
	var pitch := face - below
	return [pos, pos + Vector3(0, -sin(pitch), -cos(pitch)) * 6.0, STILL_FOV]


## A soft dark ellipse at the top middle, behind the logo, whatever the camera shows there (UIKit puts it over the
## low-poly stills and this scene alike).
static func logo_shade() -> TextureRect:
	var g := Gradient.new()
	g.set_color(0, Color(0.02, 0.015, 0.02, 0.5))
	g.set_color(1, Color(0.02, 0.015, 0.02, 0.0))
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.0)
	gt.fill_to = Vector2(0.5, 0.5)
	gt.width = 128
	gt.height = 128
	var r := TextureRect.new()
	r.texture = gt
	r.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


static func _col(a: Array, alpha := 1.0) -> Color:
	return Color(float(a[0]), float(a[1]), float(a[2]), alpha)


func _light(D: Dictionary) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sm := ShaderMaterial.new()
	sm.shader = load("res://shaders/battle_sky.gdshader")
	var sky: Dictionary = D["sky"]
	sm.set_shader_parameter("top", _col(sky["top"]).lerp(_col(sky["mid"]), 0.25))
	sm.set_shader_parameter("horizon", _col(sky["horizon"]).lerp(_col(sky["mid"]), 0.35))
	sm.set_shader_parameter("sun_col", _col(D["sun"]))
	sm.set_shader_parameter("cloud_col", _col(D["clouds"][1]).lerp(_col(D["clouds"][0]), 0.35))
	sm.set_shader_parameter("clouds", clampf(float(D["clouds"][2]) * 0.8, 0.0, 1.0))
	sm.set_shader_parameter("seed", float(hash(era) % 97))
	sm.set_shader_parameter("steps", 360.0)
	env.sky = Sky.new()
	env.sky.sky_material = sm
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.36, 0.32, 0.4)
	env.ambient_light_energy = 0.38
	env.fog_enabled = true
	env.fog_light_color = _col(D["fog"][0])
	env.fog_density = 0.0045 * float(D["fog"][1]) / 0.55
	env.fog_sky_affect = 0.0
	if bool(Gfx.k("glow")):
		env.glow_enabled = true
		env.glow_intensity = 0.7
		env.glow_bloom = 0.05
		env.glow_hdr_threshold = 0.85
	var we := WorldEnvironment.new()
	we.environment = env
	world.add_child(we)
	# the low sun behind the host (a rim on every helmet), a cold fill from the front, the campfires out of shot
	var sun := DirectionalLight3D.new()
	sun.light_color = _col(D["sun"])
	sun.light_energy = 1.5
	sun.transform.basis = Basis.looking_at(Vector3(0.12, -0.16, 1.0))
	world.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.6, 0.7, 1.0)
	fill.light_energy = 0.3
	fill.transform.basis = Basis.looking_at(Vector3(0.3, -0.5, -1.0))
	world.add_child(fill)
	var fires: Array = [Vector3(-3.5, 0.5, 3.2), Vector3(3.8, 0.5, 3.0)] if UIKit.lights_on() else [Vector3(0.2, 0.6, 3.6)]
	for p in fires:
		var o := OmniLight3D.new()
		o.position = p
		o.light_color = Color(1.0, 0.5, 0.2)
		o.light_energy = 1.3
		o.omni_range = 10.0
		world.add_child(o)
	# a moon or sun disc where the still has it (u, v on the still's wide shot -> a direction from the start of the loop)
	if D.get("disc") != null:
		var dc: Array = D["disc"]
		var az := (float(dc[0]) - 0.5) * deg_to_rad(65.0)
		var el := (0.52 - float(dc[1])) * deg_to_rad(40.0)
		var dir := Vector3(sin(az) * cos(el), sin(el), -cos(az) * cos(el))
		var m := MeshInstance3D.new()
		var q := SphereMesh.new()
		q.radius = 1.0
		q.height = 2.0
		q.radial_segments = 16
		q.rings = 8
		m.mesh = q
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = _col(dc[3]) * 1.15
		mat.disable_fog = true
		m.material_override = mat
		var rad := float(dc[2]) / 1280.0 * deg_to_rad(65.0) * 360.0
		m.position = dir * 360.0
		m.scale = Vector3.ONE * rad
		world.add_child(m)


## The rise the host stands on (the stills' ground: higher toward the back ranks), falling away behind them.
static func ground_y(z: float) -> float:
	var y := maxf(0.0, -z)
	var top := 0.16 * pow(7.5, 1.25)
	if y <= 7.5:
		return 0.16 * pow(y, 1.25)
	return top * (1.0 - smoothstep(7.5, 15.0, y))


func _land(D: Dictionary) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var zs: Array = [60.0, 10.0, 2.0, 0.0]
	for k in 30:
		zs.append(-0.5 * (k + 1))
	zs += [-20.0, -40.0, -80.0, -160.0, -320.0]
	for i in zs.size() - 1:
		var a: float = zs[i]
		var b: float = zs[i + 1]
		var pa := [Vector3(-300, ground_y(a), a), Vector3(300, ground_y(a), a)]
		var pb := [Vector3(-300, ground_y(b), b), Vector3(300, ground_y(b), b)]
		for v in [pa[0], pb[0], pa[1], pa[1], pb[0], pb[1]]:
			st.add_vertex(v)
	st.generate_normals()
	var ground := MeshInstance3D.new()
	ground.mesh = st.commit()
	var gm := StandardMaterial3D.new()
	gm.albedo_color = _col(D["ground"])
	gm.roughness = 1.0
	ground.material_override = gm
	world.add_child(ground)
	var dark := StandardMaterial3D.new()
	dark.albedo_color = Color(0.12, 0.09, 0.09)
	dark.roughness = 1.0
	for h in D["hills"]:
		var m := MeshInstance3D.new()
		var s := SphereMesh.new()
		s.radial_segments = 9
		s.rings = 4
		m.mesh = s
		m.material_override = dark
		m.position = Vector3(h[0], 0, h[2])
		m.scale = Vector3(h[3] * 2, h[4] * 2, h[3] * 2)
		world.add_child(m)


func _set_pieces(D: Dictionary) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(era) + 1
	var e: String = D["era"]
	# the skyline: dark blocks (towers, walls, temples), dead trees
	if not (D["boxes"] as Array).is_empty():
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = BoxMesh.new()
		mm.instance_count = D["boxes"].size()
		for i in mm.instance_count:
			var b: Array = D["boxes"][i]
			mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(b[3], b[4], b[5])), Vector3(b[0], b[1], b[2])))
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		var dm := StandardMaterial3D.new()
		dm.albedo_color = Color(0.13, 0.1, 0.1)
		dm.roughness = 1.0
		mi.material_override = dm
		world.add_child(mi)
	var items := []
	for p in D["props"]:
		items.append([Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * float(p[4])), Vector3(p[1], p[2], p[3])),
			Color(0.3, 0.25, 0.2, rng.randf())])
	_add(Props3D.multimesh("burnt_tree", items, false))
	# fires: the skyline's row and two nearer, each with a plume of smoke
	items = []
	for f in D["fires"]:
		items.append([Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * float(f[3])), Vector3(f[0], f[1], f[2])),
			Color(1, 1, 1, rng.randf())])
	_add(Props3D.multimesh(BattleEra.kind("fire_big", e), items, false))
	FireFX.set_glow(1.0)  # (their flames: the battlefield's fire, glowing as at night; the usual colours)
	FireFX.set_tint(Color.WHITE, 0.0)
	# the banners, in the era's style and the age's colours, flapping
	items = []
	for f in D["flags"]:
		items.append([Transform3D(Basis(Vector3.UP, float(f[3])).scaled(Vector3.ONE * float(f[4])), Vector3(f[0], f[1], f[2])),
			Color(f[5], f[6], f[7], rng.randf())])
	_add(Props3D.multimesh(BattleEra.kind("banner", e), items, false))
	# a forest of upright spears over the back ranks
	var sp := []
	for s in D["spears"]:
		var dir := Vector3(s[7], s[9], -float(s[8])).normalized()
		var bx := Basis(dir.cross(Vector3.BACK).normalized(), dir, dir.cross(Vector3.BACK).normalized().cross(dir))
		for k in int(s[6]):
			var p := Vector3(s[0] + rng.randf_range(-0.5, 0.5) * float(s[3]), s[1] + rng.randf_range(-0.5, 0.5) * float(s[5]),
				s[2] + rng.randf_range(-0.5, 0.5) * float(s[4]))
			var tilt := Basis(Vector3.FORWARD, rng.randf_range(-0.06, 0.06)) * bx
			sp.append(Transform3D(tilt.scaled(Vector3(1, float(s[10]), 1)), p))
	if not sp.is_empty():
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		var bm := BoxMesh.new()
		bm.size = Vector3(0.045, 1.0, 0.045)
		mm.mesh = bm
		mm.instance_count = sp.size()
		for i in sp.size():
			mm.set_instance_transform(i, sp[i])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		var wm := StandardMaterial3D.new()
		wm.albedo_color = Color(0.24, 0.18, 0.12)
		wm.metallic_specular = 0.6
		mi.material_override = wm
		world.add_child(mi)
	# smoke: low-poly puffs rising from every fire, fire-lit low down, greying as they climb
	var per := 5 if _phone else 9
	for s in D["smoke"]:
		for k in per:
			_puffs.append([Vector3(s[0], s[1], s[2]), float(s[3]), float(k) / per + rng.randf() * 0.05, rng.randf_range(14.0, 20.0)])
	_smoke = _fx_mm(_puffs.size(), 1.0, 7, 4, 1.0)
	# embers: sparks rising round the host and from the fires
	var ne := 50 if _phone else 110
	for k in ne:
		var near := k % 3 != 0
		var b := Vector3(rng.randf_range(-11, 11), rng.randf_range(-0.5, 0.5), rng.randf_range(-9, 4)) if near else \
			Vector3(rng.randf_range(-30, 30), 0, rng.randf_range(-30, -20))
		_sparks.append([b, rng.randf_range(5, 10), rng.randf_range(0.4, 1.0), rng.randf() * 100.0])
	_embers = _fx_mm(ne, 1.0, 4, 2, 3.0)


func _add(mi: MultiMeshInstance3D) -> void:
	if mi != null:
		world.add_child(mi)


func _fx_mm(n: int, r: float, seg: int, rings: int, emit: float) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	var q := SphereMesh.new()
	q.radius = r
	q.height = r * 2.0
	q.radial_segments = seg
	q.rings = rings
	mm.mesh = q
	mm.instance_count = n
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-200, -10, -200), Vector3(400, 80, 400))
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/title_fx.gdshader")
	m.set_shader_parameter("emit", emit)
	mi.material_override = m
	world.add_child(mi)
	return mm


func _process(delta: float) -> void:
	if not built:
		return
	if host != null and host.get("overlay") != null:
		_acc = 0.0
		return  # a full-screen page over the title: nothing to draw
	_guard(delta / maxf(Engine.time_scale, 0.01))  # (real time, whatever the clock speed)
	if not built:  # (gave up)
		return
	_cleared(delta)
	_acc += delta
	if _acc < 1.0 / FPS - 0.004:
		return
	_step(minf(_acc, 0.25) * _ease)
	_acc = 0.0
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE


## Moves everything on by dt: the camera along its loop, the troops' clips, fliers, smoke and embers.
func _step(dt: float) -> void:
	t += dt
	var n := shots.size()
	var f := fposmod(t / SEG_S, float(n))
	var i := int(f)
	var u := f - i
	var P := []
	for k in 4:
		P.append(shots[posmod(i - 1 + k, n)])
	var pos := _cr(P[0][0], P[1][0], P[2][0], P[3][0], u)
	var at := _cr(P[0][1], P[1][1], P[2][1], P[3][1], u)
	var fov := lerpf(float(P[1][2]), float(P[2][2]), smoothstep(0.0, 1.0, u))
	# framed as the still is (UIKit's CoverArt): the shot is a 16:9 picture, and the screen shows the part of it its
	# shape covers, round the same focus (a wide phone loses sky, not faces; 16:10 or upright, a little of the flanks),
	# as an off-centre lens, so only what is on screen is drawn
	var win := CoverArt.region(Vector2(16, 9), Vector2(vp.size), UIKit.TITLE_FOCUS)
	var h0 := 2.0 * cam.near * tan(deg_to_rad(fov) * 0.5)
	var mid := (win.get_center() / Vector2(16, 9) - Vector2(0.5, 0.5)) * Vector2(h0 * 16.0 / 9.0, -h0)
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.set_frustum(h0 * win.size.y / 9.0, mid, cam.near, cam.far)
	# a hand-held breath
	pos += Vector3(sin(t * 0.37) * 0.05, sin(t * 0.53) * 0.035, 0)
	cam.look_at_from_position(pos, at)
	for a in _air:
		var it: Dictionary = a[0]
		var p: Vector3 = it["p"]
		p.y = float(a[1]) + sin(t * 0.6 + float(a[2])) * 0.35
		it["p"] = p
	crowd._process(dt)
	for k in _puffs.size():
		var q: Array = _puffs[k]
		var age := fposmod(t / float(q[3]) + float(q[2]), 1.0)
		var r: float = q[1]
		var p: Vector3 = q[0] + Vector3(age * r * 1.6 + sin(age * 6.0 + k) * 0.6, 1.0 + age * r * 2.6, sin(k * 1.7) * r * 0.3)
		var s := r * (0.16 + age * 0.5)
		_smoke.set_instance_transform(k, Transform3D(Basis(Vector3.UP, k * 0.9 + age).scaled(Vector3(s, s * 0.8, s)), p))
		var warm := Color(0.62, 0.36, 0.22).lerp(Color(0.34, 0.3, 0.3), smoothstep(0.0, 0.45, age))
		warm.a = sin(PI * sqrt(age)) * 0.42
		_smoke.set_instance_color(k, warm)
	for k in _sparks.size():
		var e: Array = _sparks[k]
		var h: float = e[1]
		var y := fposmod(float(e[3]) + t * float(e[2]), h)
		var b: Vector3 = e[0]
		var p := b + Vector3(sin(t * 0.9 + k) * 0.5 + y * 0.25, ground_y(b.z) + y, cos(t * 0.7 + k * 1.3) * 0.3)
		var s := 0.035 * (1.0 - y / h * 0.6) * (1.0 if b.z > -12.0 else 5.0)
		_embers.set_instance_transform(k, Transform3D(Basis.from_scale(Vector3.ONE * s), p))
		var c := Color(1.0, 0.62, 0.2).lerp(Color(1.0, 0.3, 0.08), y / h)
		c.a = clampf((1.0 - y / h) * 1.4, 0.0, 1.0) * (0.75 + 0.25 * sin(t * 9.0 + k))
		_embers.set_instance_color(k, c)


static func _cr(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, u: float) -> Vector3:
	var u2 := u * u
	return 0.5 * ((2.0 * p1) + (p2 - p0) * u + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2 + (3.0 * p1 - p0 - 3.0 * p2 + p3) * u2 * u)


## Too slow for GUARD_S (under ~40 fps, ~24 on a phone held at 30): a lower resolution, and at the floor the still.
func _guard(delta: float) -> void:
	if Engine.has_meta("title_no_guard"):  # captures at a fixed frame rate (tests/title_shots.gd)
		return
	if delta > HITCH_S:
		_hitch += delta
		if _hitch < HITCH_RUN:  # a hitch, not a slow title
			_grace = maxf(_grace, 0.5)
			_ft = 0.0
			return
	else:
		_hitch = maxf(0.0, _hitch - delta)
	if _grace > 0.0:
		_grace -= delta
		return
	_ft = delta if _ft <= 0.0 else lerpf(_ft, delta, 0.06)
	if _ft > (1.0 / 24.0 if _phone else 1.0 / 40.0):
		_slow += delta
	else:
		_slow = maxf(0.0, _slow - delta * 0.5)
	if _slow < GUARD_S:
		return
	_slow = 0.0
	_ft = 0.0
	_grace = 1.0
	for s in SCALES:
		if s < render_scale - 0.01 and s >= float(Gfx.k("render_floor")) - 0.01:
			render_scale = s
			vp.size = _vp_size()
			return
	give_up()


## Back to the still for this session, and a back-off before a later visit tries again: fade out, then free the 3D.
func give_up() -> void:
	Engine.set_meta("title_still", true)
	var g = get_tree().root.get_node_or_null("Game")
	if g:
		var S: Dictionary = g.p["settings"]
		var s: Variant = S.get("title_slow")
		var n: int = int(s[0]) if s is Array and (s as Array).size() >= 2 else 0
		S["title_slow"] = [n + 1, Time.get_unix_time_from_system()]
		S.erase("title_still")  # (the old switch, set for good by a single slow spell)
		g.save()
	fade_out()


## A visit where the live title has run OK_S seconds without giving up clears its give-ups.
func _cleared(delta: float) -> void:
	if _ok >= OK_S:
		return
	_ok += delta
	if _ok < OK_S:
		return
	var g = get_tree().root.get_node_or_null("Game")
	if g and (g.p["settings"].has("title_slow") or g.p["settings"].has("title_still")):
		g.p["settings"].erase("title_slow")
		g.p["settings"].erase("title_still")
		g.save()


## Fade back to the still underneath, then free the 3D.
func fade_out() -> void:
	built = false
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 0.0, FADE_S)
	tw.tween_callback(queue_free)
