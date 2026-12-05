class_name CardDiorama
extends Node
## The live scene behind a 3D card's window (Card3D): the card's battle (data/deck/dioramas.json, tools/build_dioramas.py:
## the same recipe as its rendered art) built from the game's own low-poly models: the troop itself (its own model,
## posed, animating), its squadmates and the enemy line behind it, the era's props, hills, water and fires, the sky,
## the sun and a rim light, with real shadows.
## A portal, not a picture: the scene is rendered through the card's window with an off-axis frustum from where the
## viewer's eye really is relative to the card, every frame, so tilting the card looks around the troop and deeper into
## the scene. The render is the card face's size (the face's uv); the card shader shows it at the floor of the window's
## deep box.
## Staging: the troop faces the viewer (three-quarters front), framed whole (head to feet, or the whole chariot, mount or
## engine) inside the opening from its model's bounds, seen from a little above; its squad and the enemy stand behind
## and to the sides, never in front of it.
## Only for the few 3D cards on screen (Card3DView: the inspector, the pack spotlight); freed with its card.

const DATA := "res://data/deck/dioramas.json"
## The opening the troop is framed in (the face's uv: inside the walls, under the name, above the rules glass).
const OPEN := Rect2(0.08, 0.16, 0.84, 0.56)
## How much of the opening the troop fills (its wider way), and how far it turns from facing the viewer (degrees: a
## three-quarters front view, toward the enemy).
const FILL := 0.9
## Each card's own shot, picked by its troop id (always the same for a troop): how far the troop turns from facing the
## viewer (degrees: front-left three-quarters, straight on, front-right), the view's angle (degrees down: a low heroic
## view, eye level, a little above) and the framing (tight on head and torso, medium head to feet, wide with all its
## gear). Mounts and vehicles are never tight, so the whole chariot or beast reads.
const TURNS := [-34.0, 0.0, 34.0]
const LOOKS := [-5.0, 4.0, 11.0]
const SHOTS := ["tight", "medium", "wide"]
## How far the view looks down on the scene (degrees).
## Fewest/most squadmates and enemies kept from the recipe (nearest the hero first).
const SQUAD := 6
const FOES := 8

static var _data := {}

var vp: SubViewport
var cam: Camera3D
var crowd: ModelCrowd
var S := 1.0              # diorama units per card unit
var scene_env: Environment
var rim: DirectionalLight3D = null  # the rim light, aimed from behind the troop once the camera is placed
var scene_sun := Vector3.ZERO
## The card it lives in (its body): the eye is worked out from the camera against it every frame.
var body: Node3D = null
## How far behind the face its window sits (world units): the card's recess.
var depth := 0.0
var win := Transform3D()  # the window: origin its centre, x right, y up, z toward the viewer


static func data() -> Dictionary:
	if _data.is_empty() and FileAccess.file_exists(DATA):
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATA))
		if j is Dictionary:
			_data = j
	return _data


static func recipe(card: Dictionary) -> Dictionary:
	return data().get(str(card.get("id", "")), {})


## Whether a card gets a diorama here: a real renderer, Medium or High graphics, a recipe and its models.
static func ok(card: Dictionary) -> bool:
	if Engine.has_meta("headless_test") or DisplayServer.get_name() == "headless" or Gfx.level() <= Gfx.LOW:
		return false
	return not recipe(card).is_empty()


## Build the scene for card c, rendered px_h pixels tall (the card's own height on screen, a little over).
func build(c: Dictionary, px_h: int) -> void:
	var R := recipe(c)
	var px := Vector2i(roundi(px_h * Card3D.W / Card3D.H), px_h)
	var world := World3D.new()
	vp = _viewport(px, world, false)
	var root := Node3D.new()
	vp.add_child(root)
	_environment(R, root)
	_land(R, root)
	# the troop: the card's own model where it has one (your recruits wear their age's player model), else the recipe's
	var U: Array = R["units"]
	var h0: Array = U[0]
	var hk := UnitPortrait.key_for(c)
	if hk == "" or not Units3D.has(hk):
		hk = str(h0[0])
	var hp := _pos(float(h0[1]), float(h0[2]))
	# it faces the viewer, three-quarters on, toward the enemy (a model turned 0 faces +z, the recipe camera's way)
	var az := deg_to_rad(float(R["cam"].get("az", 0)))
	var n := Vector3(sin(az), 0, cos(az))
	var r := Vector3(cos(az), 0, -sin(az))
	var rng := RandomNumberGenerator.new()
	rng.seed = hash("diorama:" + str(c.get("id", "")))
	var yaw := az + deg_to_rad(float(TURNS[rng.randi() % TURNS.size()]))
	var look := float(LOOKS[rng.randi() % LOOKS.size()])
	var shot := str(SHOTS[rng.randi() % SHOTS.size()])
	# its bounds (model units, as drawn): x across, y up from the feet, z along its facing
	var I := Units3D.info(hk)
	var rr := float(I.get("radius", 0.3))
	var dz: Array = I.get("depth", [-0.3, 0.3])
	var bb := AABB(Vector3(-rr, 0, float(dz[0])), Vector3(2.0 * rr, float(I.get("height", 0.8)), float(dz[1]) - float(dz[0])))
	var rot := Basis(Vector3.UP, yaw)
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for i in 8:
		var q := rot * bb.get_endpoint(i)
		lo = lo.min(Vector2(q.dot(r), q.dot(n)))
		hi = hi.max(Vector2(q.dot(r), q.dot(n)))
	var wide := hi.x - lo.x
	var tall := bb.size.y
	crowd = ModelCrowd.new()
	root.add_child(crowd)
	h0 = h0.duplicate()
	h0[3] = rad_to_deg(yaw)
	_add(crowd, hk, h0)
	# its squad and the enemy, nearest first, a few of each: none in front of it or across it
	var mine: Array = []
	var foes: Array = []
	for i in range(1, U.size()):
		var u: Array = U[i]
		var d := _pos(float(u[1]), float(u[2])) - hp
		if d.dot(n) > lo.y - 0.4 and d.dot(r) > lo.x - 0.6 and d.dot(r) < hi.x + 0.6:
			continue
		(mine if float(u[1]) < 0.4 else foes).append(u)
	var near := func(a: Array, b: Array) -> bool:
		return _pos(float(a[1]), float(a[2])).distance_to(hp) < _pos(float(b[1]), float(b[2])).distance_to(hp)
	mine.sort_custom(near)
	foes.sort_custom(near)
	for u in mine.slice(0, SQUAD) + foes.slice(0, FOES):
		_add(crowd, str(u[0]), u)
	# the window: just in front of the troop, sized so the whole of it fits the opening, its feet at the opening's foot,
	# tipped so the view looks a little down
	var big := str(Units3D.info(hk).get("type", "humanoid")) != "humanoid"
	if big and shot == "tight":
		shot = "medium"
	var OW := OPEN.size.x * Card3D.W
	var OH := OPEN.size.y * Card3D.H
	var body := 2.0 * rr  # (the troop itself, across, without the reach of its weapons)
	match shot:
		"tight":
			S = maxf(tall * 0.62 / OH, body / OW) / 0.95
		"medium":
			S = maxf(tall / OH, (wide * 0.8 if big else body) / OW) / 0.95
		_:
			S = maxf(wide / OW, tall / OH) / FILL
	var t := deg_to_rad(look)
	var n2 := (n * cos(t) + Vector3.UP * sin(t)).normalized()
	var up2 := (Vector3.UP * cos(t) - n * sin(t)).normalized()
	var across := (lo.x + hi.x) * 0.5 if shot == "wide" or big else 0.0
	var mid := hp + r * across + n * (hi.y + 0.05)
	var o: Vector3
	if shot == "tight":
		# the head near the top of the opening; the legs run on below the rules glass
		var head_v := OPEN.position.y + 0.04
		o = mid + Vector3.UP * (bb.position.y + tall) + up2 * (head_v - 0.5) * Card3D.H * S
	else:
		var feet_v := OPEN.end.y - (1.0 - FILL) * 0.5 * OPEN.size.y
		o = mid + Vector3.UP * bb.position.y + up2 * (feet_v - 0.5) * Card3D.H * S
	win = Transform3D(Basis(r, up2, n2), o)
	if rim:
		# the rim light: from behind and above the troop, a little to the side away from the sun, toward the viewer
		var side := -signf(scene_sun.dot(r)) if scene_sun != Vector3.ZERO else 1.0
		rim.look_at_from_position(Vector3.ZERO, (n * 0.9 - Vector3.UP * 0.55 - r * side * 0.45).normalized(), Vector3.UP)
	cam = _camera(vp, 1, null)
	set_eye(Vector3(0, 0, 4.0))


func _viewport(px: Vector2i, world: World3D, clear: bool) -> SubViewport:
	var v := SubViewport.new()
	v.size = px
	v.world_3d = world
	v.transparent_bg = clear
	v.msaa_3d = Viewport.MSAA_4X
	v.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if not clear else Viewport.SCREEN_SPACE_AA_DISABLED
	v.positional_shadow_atlas_size = 1024
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(v)
	return v


func _camera(v: SubViewport, mask: int, env: Environment) -> Camera3D:
	var c := Camera3D.new()
	c.projection = Camera3D.PROJECTION_FRUSTUM
	c.keep_aspect = Camera3D.KEEP_HEIGHT
	c.cull_mask = mask
	c.far = 900.0
	c.near = 0.02
	if env:
		c.environment = env
	v.add_child(c)
	c.current = true
	return c


## Blender's ground plane (x right, y away) to ours (x right, z toward the viewer).
static func _pos(x: float, y: float) -> Vector3:
	return Vector3(x, 0, -y)


func _add(cr: ModelCrowd, key: String, u: Array) -> void:
	var M := Units3D.model(key)
	if M.is_empty():
		return
	var clip := {"Attack": Units3D.ATTACK, "Walk": Units3D.WALK}.get(str(u[4]), Units3D.IDLE) as int
	var p := _pos(float(u[1]), float(u[2]))
	var lod := 0 if p.length() < 6.0 else 1
	cr.add(key, p, deg_to_rad(float(u[3])) + YAW0, 1.0 / float(M["k"]), clip, Color.WHITE, float(u[5]) / Units3D.FPS, 1.0, lod)

## The models' own facing against Blender's (a unit turned rot degrees there faces the same way here).
const YAW0 := 0.0


## The viewer's eye, in card units from the centre of the face (x right, y up, z out of the face).
func set_eye(e: Vector3) -> void:
	if cam == null:
		return
	var ez := maxf(e.z, 0.2)
	var t := Transform3D(win.basis, win * (Vector3(e.x, e.y, ez) * S))
	cam.transform = t
	cam.set_frustum(Card3D.H * S * cam.near / (ez * S), Vector2(-e.x, -e.y) * cam.near / ez, cam.near, 900.0)


func _process(_d: float) -> void:
	if body == null or not body.is_inside_tree():
		return
	var c := body.get_viewport().get_camera_3d()
	if c == null:
		return
	var e := body.global_transform.affine_inverse() * c.global_position
	set_eye(e - Vector3(0, 0, Card3D.THICK * 0.5 - depth))


func scene_tex() -> Texture2D:
	return vp.get_texture()




# ------------------------------------------------------------------ the world
func _environment(R: Dictionary, root: Node3D) -> void:
	var sky := R.get("sky", {}) as Dictionary
	var sm := ShaderMaterial.new()
	sm.shader = load("res://shaders/card3d/diorama_sky.gdshader")
	var col := func(a: Variant, d: Color) -> Color:
		return Color(float(a[0]), float(a[1]), float(a[2])) if a is Array else d
	var top: Color = col.call(sky.get("top"), Color(0.3, 0.45, 0.75))
	var hor: Color = col.call(sky.get("horizon"), Color(0.85, 0.85, 0.85))
	sm.set_shader_parameter("top", top)
	sm.set_shader_parameter("horizon", hor)
	sm.set_shader_parameter("mid", col.call(sky.get("mid"), top.lerp(hor, 0.5)))
	sm.set_shader_parameter("mid_at", float(sky.get("mid_at", 0.2)))
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = sm
	var amb: Array = R.get("ambient", [0.6, 0.6, 0.65, 0.6])
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(float(amb[0]), float(amb[1]), float(amb[2]))
	env.ambient_light_energy = float(amb[3]) * 1.1
	env.ambient_light_energy *= 0.5  # (the key light does the work: shadows that read)
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_white = 5.0
	env.tonemap_exposure = 0.9
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.25
	env.adjustment_saturation = 1.12
	var fog: Array = R.get("fog", [0.8, 0.8, 0.85, 1.5])
	env.fog_enabled = true
	env.fog_light_color = Color(float(fog[0]), float(fog[1]), float(fog[2]))
	env.fog_density = 0.0009 * float(fog[3])
	env.fog_sky_affect = 0.0
	scene_env = env
	var we := WorldEnvironment.new()
	we.environment = env
	root.add_child(we)
	# the sun (the key light, with soft shadows) and a cool rim light from behind
	var suns: Array = R.get("suns", [])
	var s0: Dictionary = suns[0] if not suns.is_empty() else {"az": 40, "el": 40, "energy": 3.0, "color": [1, 0.95, 0.9]}
	var sd := _dir(float(s0["az"]), float(s0["el"]))
	sm.set_shader_parameter("sun_dir", sd)
	scene_sun = sd
	sm.set_shader_parameter("sun_col", col.call(s0.get("color"), Color.WHITE))
	var sun := DirectionalLight3D.new()
	sun.light_color = col.call(s0.get("color"), Color.WHITE)
	sun.light_energy = clampf(float(s0.get("energy", 3.0)) * 0.3, 0.75, 1.35)
	sun.shadow_enabled = true
	sun.shadow_blur = 1.2
	sun.shadow_opacity = 1.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 16.0
	root.add_child(sun)
	sun.look_at_from_position(Vector3.ZERO, -sd, Vector3.UP if absf(sd.y) < 0.99 else Vector3.FORWARD)
	# (aimed once the camera is placed: from behind the troop, toward the viewer)
	rim = DirectionalLight3D.new()
	rim.light_color = hor.lerp(Color(0.85, 0.92, 1.0), 0.4)
	rim.light_energy = 2.2
	root.add_child(rim)
	for p in R.get("points", []):
		var l := OmniLight3D.new()
		l.position = Vector3(float(p["x"]), float(p.get("z", 2.0)), -float(p["y"]))
		var lc: Variant = p.get("color", [1.0, 0.6, 0.3])
		l.light_color = Color(float(lc[0]), float(lc[1]), float(lc[2]))
		l.light_energy = float(p.get("energy", 200)) / 120.0
		l.omni_range = 7.0
		root.add_child(l)


## Blender's sun direction (toward the light) in ours.
static func _dir(az_d: float, el_d: float) -> Vector3:
	var az := deg_to_rad(az_d)
	var el := deg_to_rad(el_d)
	return Vector3(sin(az) * cos(el), sin(el), cos(az) * cos(el)).normalized()


func _land(R: Dictionary, root: Node3D) -> void:
	var G := R.get("ground", {}) as Dictionary
	var gm := ShaderMaterial.new()
	gm.shader = load("res://shaders/card3d/diorama_ground.gdshader")
	var c1: Array = G.get("c", [0.5, 0.45, 0.35])
	var c2: Array = G.get("c2", c1)
	gm.set_shader_parameter("c1", Color(float(c1[0]), float(c1[1]), float(c1[2])))
	gm.set_shader_parameter("c2", Color(float(c2[0]), float(c2[1]), float(c2[2])))
	var g := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(800, 800)
	g.mesh = pm
	g.material_override = gm
	root.add_child(g)
	for h in R.get("hills", []):
		var hm := MeshInstance3D.new()
		var sp := SphereMesh.new()
		sp.radial_segments = 14
		sp.rings = 7
		hm.mesh = sp
		var m := StandardMaterial3D.new()
		var hc: Array = h[4]
		m.albedo_color = Color(float(hc[0]), float(hc[1]), float(hc[2]))
		m.roughness = 1.0
		hm.material_override = m
		hm.scale = Vector3(float(h[2]) * 2.0, float(h[3]) * 2.0, float(h[2]) * 2.0)
		hm.position = _pos(float(h[0]), float(h[1]))
		root.add_child(hm)
	for w in R.get("water", []):
		var wm := MeshInstance3D.new()
		var wp := PlaneMesh.new()
		wp.size = Vector2(float(w[2]), float(w[3]))
		wm.mesh = wp
		var m := StandardMaterial3D.new()
		var wc: Array = w[4]
		m.albedo_color = Color(float(wc[0]), float(wc[1]), float(wc[2]))
		m.roughness = 0.15
		m.metallic_specular = 0.9
		wm.material_override = m
		wm.position = _pos(float(w[0]), float(w[1])) + Vector3(0, 0.02, 0)
		root.add_child(wm)
	# the props (one MultiMesh per kind), and a big fire and its light at each fire
	var per := {}
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for p in R.get("props", []):
		var nm := str(p[0])
		var s := float(p[3])
		var t := Transform3D(Basis(Vector3.UP, deg_to_rad(float(p[4]))).scaled(Vector3(s, s, s)), _pos(float(p[1]), float(p[2])))
		if not per.has(nm):
			per[nm] = []
		per[nm].append([t, Color(0.62, 0.55, 0.48, rng.randf())])
	for f in R.get("fires", []):
		var nm := "fire_big" if Props3D.has("fire_big") else "campfire"
		var s := float(f[2])
		if not per.has(nm):
			per[nm] = []
		per[nm].append([Transform3D(Basis().scaled(Vector3(s, s, s)), _pos(float(f[0]), float(f[1]))), Color(1, 1, 1, rng.randf())])
		var l := OmniLight3D.new()
		l.position = _pos(float(f[0]), float(f[1])) + Vector3(0, 1.5 * s, 0)
		l.light_color = Color(1.0, 0.6, 0.25)
		l.light_energy = 1.5
		l.omni_range = 6.0 * s
		root.add_child(l)
	for nm in per:
		var mi := Props3D.multimesh(str(nm), per[nm])
		if mi:
			root.add_child(mi)
