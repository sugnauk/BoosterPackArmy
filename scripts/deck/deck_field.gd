class_name DeckField
extends Node2D
## The deckbuilder's battlefield on the survival engine: a stand-off. Between waves your formation stands on its plots
## facing the enemy line across no-man's-land (hidden in fog unless you paid a scout). When the wave starts the grid
## fades away and both armies go all out: companies advance, archers skirmish, fast units on the ends of a line ride
## round the flank and hit from the side or rear (sim.gd line mode). You play the KING and command your retinue. The
## wave is won when the enemy army is destroyed; the run is lost if the king falls or your whole army is wiped out.

signal finished(out: Dictionary)
signal menu_requested

const FLAT := 1.0  # the ground is drawn top-down, into a texture laid on the 3D ground (see _ready)
const U := 16.0    # sim px per 3D world unit
var db: DataDB
var run: DeckRun
var B: Dictionary
var map: DeckMap
var map_key := ""
var map_key_fit := ""
var _army_key := ""  # which plots hold companies, for refitting the planning camera when the army changes
var sim: BattleSim
var gen: GeneralCtl
var render: UnitRender3D
var fx: FxLayer
var terrain: Node2D
var plan_layer: Node2D
var plots_layer: Node2D
var _drag := false
var _touches := {}
var _pinch0 := 0.0
var top_layer: Node2D
var cam: BattleCamera
var canvas_mod: CanvasModulate
var atmos: Atmosphere
var light: OmniLight3D
var draw_hook: Callable  # the planning overlay (DeckScreen): func(layer: Node2D) -> void
var state := "plan"  # plan, intro, battle, done
var squads := {}  # sim squad index -> {sid, count, troops, per, name}
var groups: Array = []  # enemy spawn plan, sorted by time: {t, lane, card, n}
var enemy_per := 1.0
var enemy_bonus := 1.0  # the enemy supports' tally: x ATK and HP for the whole wave
var resolved := {}      # DeckRun.resolve() for this battle
var enemy_soldiers := 0
var spawned := 0
var t := 0.0
var leaked := 0.0
var boss := -1
var boss_due := -1.0
var boss_spawned := false
var siege_t := 0.0
var boss_name := ""
var wave_info: Dictionary = {}
var intro_t := 0.0
const INTRO_T := 3.2
var _intro_from: Array = []  # the planning camera when the wave starts: [target, dist, pitch, yaw]
var hitstop := 0.0
var shake := 0.0
var slowmo := 0.0
var end_t := -1.0
var autopilot := false
var fixed_dt := 0.0  # tests: step by a fixed time each frame
var paused := false
var touch_mode := false
var view_rect := Rect2(0, 0, 800, 600)  # screen area the planning camera fits the field into
var king_dead := false
var army_lost := false
var last_out := {}  # the last battle's results (kept after the field rebuilds)
var enemy_comp_info: Array = []  # for the planning preview: {card, n, post, plan}
var torches: Array = []
var ridges: Array = []  # [ShaderMaterial, base colour, the quad's +x axis] per backdrop layer, lit by _light_3d
# the 3D battlefield (v0.0.15): flat things draw top-down into ground_vp (its texture is the 3D ground); units, trees
# and tents stand in world3d; upright 2D drawings (banners, numbers, skulls, angels, projectiles) go on the overlay
var world_vp: SubViewport     # the 3D world, rendered small (see _fit_world_vp)
var world_layer: CanvasLayer
var world_rect: TextureRect
var pixel := 2.0              # screen pixels per rendered 3D pixel
var terrain_vp: SubViewport   # the painted terrain, rendered once per map
var ground_vp: SubViewport    # terrain + stains + plots + planning marks + rings, every frame
var gres := 1                 # ground texels per sim px: 2 = the HD ground (full effects), 1 on Low effects
var ground: Node2D
var world3d: Node3D
var ground_mesh: MeshInstance3D
var props3d: Node3D
var sun: DirectionalLight3D
var env: WorldEnvironment
var overlay: CanvasLayer
var over: Node2D
var ov_k := 1.0
var play_rect := Rect2()      # the flat valley floor, in world units
var _orbit_drag := false
var plan_dist := 30.0
var _plan_goal: Array = []   # [target, dist, pitch] the planning camera glides to
var _plan_snap := true       # the first framing of a map is immediate
var preview3d: Node3D
var fire_lights: Array = []
var comp_meta := {}  # sim company index -> {card, per} (the enemy's battalions, for their plates)
var _slow_t := 0.0  # seconds spent under 35 FPS: past 4, sun shadows and glow switch off for the session
var battle_dist := 24.0
var zoom_mul := 1.0
var _act_pt := Vector3.ZERO
var _act_t := 0.0
var _vel_t := Vector3.ZERO
var _vel_d := 0.0
var free_off := Vector3.ZERO   # the player's pan away from the fight (drifts back after a while)
var free_t := 0.0
var _beat := {}
var recentre_btn: Button   # the player's wheel/pinch zoom in battle, on top of the automatic framing
const BATTLE_DIST := 24.0
const BATTLE_PITCH := 0.5  # radians (about 29 degrees): low and close in the fight, still readable
# HUD
var hud: CanvasLayer
var hud_root: Control
var king_bar: ProgressBar
var king_lbl: Label
var ret_lbl: Label
var wave_lbl: Label
var foes_chip: PanelContainer
var tug: BattleTug  # the tug of war: your strength against theirs
var flank_chip: PanelContainer
var camp_chip: PanelContainer
var boss_box: VBoxContainer
var boss_lbl: Label
var boss_bar: ProgressBar
var toast_box: VBoxContainer
var banner: PanelContainer
var vignette: TextureRect
# deaths and kills (v0.0.14): blood colours, stains, grief pulse, company tracking, the king's kill streak
var blood_mine := Color(0.92, 0.75, 0.16)
var blood_foe := Color(0.72, 0.08, 0.1)
var dust_col := Color(0.66, 0.6, 0.5)  # the dust a falling body kicks up (by region)
var _gear_tex: Array = []  # helmet, sword, spear, shield: knocked off in a death
var stains: StainLayer
var grief := 0.0
var sq_alive := {}
var streak := 0
var streak_t := 0.0
var king_plate: Control
var btn := {}
var stick: Joystick
var _key_prev := {}
var _flow_t := 0.0
var _hud_t := 0.0
var _rng := RandomNumberGenerator.new()


func setup(run_: DeckRun) -> DeckField:
	run = run_
	db = Data
	B = db.deck_run["battle"]
	return self


func _ready() -> void:
	touch_mode = DisplayServer.is_touchscreen_available()
	# the ground canvas: painted terrain (static) under stains, plots, planning marks and rings (live), top-down
	terrain_vp = SubViewport.new()
	terrain_vp.disable_3d = true
	terrain_vp.transparent_bg = false
	terrain_vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	terrain_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	add_child(terrain_vp)
	terrain = Node2D.new()
	terrain_vp.add_child(terrain)
	ground_vp = SubViewport.new()
	ground_vp.disable_3d = true
	ground_vp.transparent_bg = true  # the live layer over the painted terrain (the ground shader lays one over the other)
	ground_vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	ground_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(ground_vp)
	ground = Node2D.new()
	ground_vp.add_child(ground)
	canvas_mod = CanvasModulate.new()
	ground.add_child(canvas_mod)
	plots_layer = Node2D.new()
	plots_layer.z_index = 1
	plots_layer.draw.connect(_draw_plots)
	ground.add_child(plots_layer)
	plan_layer = Node2D.new()
	plan_layer.z_index = 3
	plan_layer.draw.connect(_draw_plan)
	ground.add_child(plan_layer)
	# the 3D world
	# the 3D world renders into its own low-resolution viewport, shown full screen with hard pixel edges: the whole
	# scene keeps a chunky, pixel-perfect HD-2D look whatever the screen size (and costs a quarter of the pixels)
	world_vp = SubViewport.new()
	world_vp.own_world_3d = true
	world_vp.transparent_bg = false
	world_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(world_vp)
	world_layer = CanvasLayer.new()
	world_layer.layer = -1
	add_child(world_layer)
	world_rect = TextureRect.new()
	world_rect.texture = world_vp.get_texture()
	world_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	world_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	world_rect.stretch_mode = TextureRect.STRETCH_SCALE
	world_rect.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	world_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	world_layer.add_child(world_rect)
	world3d = Node3D.new()
	world_vp.add_child(world3d)
	ground_mesh = MeshInstance3D.new()
	var gm := ShaderMaterial.new()
	gm.shader = load("res://shaders/ground3d.gdshader")
	gm.set_shader_parameter("ground_tex", ground_vp.get_texture())
	gm.set_shader_parameter("terrain_tex", terrain_vp.get_texture())
	ground_mesh.material_override = gm
	world3d.add_child(ground_mesh)
	props3d = Node3D.new()
	world3d.add_child(props3d)
	sun = DirectionalLight3D.new()
	sun.shadow_enabled = UIKit.lights_on() and not Engine.has_meta("deck_3d_light")
	sun.directional_shadow_max_distance = 90.0
	if Units3D.enabled():
		sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS  # the 3D units: half the shadow passes
	sun.shadow_blur = 1.5
	world3d.add_child(sun)
	env = WorldEnvironment.new()
	env.environment = Environment.new()
	world3d.add_child(env)
	cam = BattleCamera.new()
	world3d.add_child(cam)
	cam.current = true
	_fit_world_vp()
	get_viewport().size_changed.connect(_fit_world_vp)
	# upright drawings over the 3D scene, scaled to the world's size on screen
	overlay = CanvasLayer.new()
	overlay.layer = 5
	add_child(overlay)
	over = Node2D.new()
	overlay.add_child(over)
	top_layer = Node2D.new()
	top_layer.draw.connect(_draw_top)
	over.add_child(top_layer)
	if not Engine.has_meta("headless_test"):
		atmos = Atmosphere.new()
		add_child(atmos)
		atmos.build(self)
		if atmos.post_mat:
			atmos.post_mat.set_shader_parameter("horizon_haze", 0.0)
			atmos.post_mat.set_shader_parameter("tilt_shift", 1.0)
	_build_hud()
	rebuild()


func _army_key_now() -> String:
	var k: Array = run.board.place.keys()
	k.sort()
	return str(k)


## A board tile's rectangle on screen-world (foreshortened) coordinates, shrunk by `inset` pixels.
func trect(tile: Vector2i, inset: float = 2.0) -> Rect2:
	var c := map.post(tile)
	var hw := map.colw * 0.5 - inset
	var hh := map.rowh * 0.5 - inset
	return Rect2(Vector2(c.x - hw, (c.y - hh) * FLAT), Vector2(hw * 2.0, hh * 2.0 * FLAT))


func ground_mouse() -> Vector2:
	return cam.ground_at(get_global_mouse_position())


func mouse_tile() -> Vector2i:
	return map.tile_at(ground_mouse())


## A sim point on the top-down ground canvas (sim px = canvas px).
func g(p: Vector2) -> Vector2:
	return Vector2(p.x, p.y * FLAT)


## A sim point on the overlay (screen, divided by the overlay's scale so world-sized drawings keep their size).
func gs(p: Vector2) -> Vector2:
	return cam.screen_of(p) / ov_k


## How big the world is at sim point p, relative to the overlay's base scale (the camera's target): the per-depth
## size of anything drawn on the overlay there.
func depth_k(p: Vector2) -> float:
	return clampf(cam.px_per_sim(p) / maxf(0.01, ov_k), 0.35, 1.6)


## The hills around the valley floor, in world units (the same function as shaders/ground3d.gdshader).
func hill_h(x: float, z: float) -> float:
	var dx := maxf(play_rect.position.x - x, x - play_rect.end.x)
	var dz := maxf(play_rect.position.y - z, z - play_rect.end.y)
	var out_d := Vector2(maxf(dx, 0.0), maxf(dz, 0.0)).length()
	var k := smoothstep(0.0, 7.0, out_d)
	var wave := 0.65 + 0.35 * sin(x * 0.37 + 1.3) * cos(z * 0.29 - 0.7) + 0.15 * sin(x * 1.1 + z * 0.8)
	return k * 3.0 * wave


## A sprite standing in the 3D world (a cylindrical billboard), feet at sim point p.
func _billboard(parent: Node3D, tex: Texture2D, p: Vector2, sc := 1.0, tint := Color.WHITE, frames := 1) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = UnitRender3D.quad()
	var mat := UnitRender3D.billboard_material(tex, frames)
	mi.material_override = mat
	var w := float(tex.get_width()) / frames / U * sc
	var h := float(tex.get_height()) / U * sc
	var x := p.x / U
	var z := p.y / U
	mi.transform = Transform3D(Basis(Vector3(w, 0, 0), Vector3(0, h, 0), Vector3(0, 0, 1)), Vector3(x, hill_h(x, z), z))
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if UIKit.lights_on() else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if tint != Color.WHITE:
		mat.set_shader_parameter("tint", tint)
	parent.add_child(mi)
	return mi


# ------------------------------------------------------------------ building
## Rebuild the map (if the board or lanes changed) and the army standing on its plots. Call after any planning change.
func rebuild() -> void:
	if world_vp and state == "plan" and pixel > 1.0:
		_fit_world_vp()
	map = DeckMap.build(db, run, run.seed * 31 + run.wave)
	wave_info = run.next_wave()
	if map.key() != map_key:
		map_key = map.key()
		_build_terrain()
	_build_sim()
	_env()
	if state == "plan" and map_key_fit != map_key:
		map_key_fit = map_key
		_plan_snap = true
		fit_plan_camera()
	elif state == "plan" and _army_key != _army_key_now():
		fit_plan_camera()  # the army changed shape: glide to frame it
	_army_key = _army_key_now()
	if state == "plan":
		plots_layer.modulate.a = 1.0
		plan_layer.modulate.a = 1.0
	plots_layer.queue_redraw()
	plan_layer.queue_redraw()


func _build_terrain() -> void:
	for c in terrain.get_children():
		c.queue_free()
	for c in props3d.get_children():
		c.queue_free()
	torches.clear()
	var R: Dictionary = db.act["regions"][map.region]
	var mp := map.size_px()
	dust_col = {"frost": Color(0.86, 0.9, 0.95), "steppe": Color(0.72, 0.66, 0.48), "kiln": Color(0.62, 0.46, 0.38),
		"sand": Color(0.82, 0.76, 0.6)}.get(R["ground"][0], Color(0.6, 0.56, 0.46))
	_gear_tex = []
	for nm in ["helmet", "sword_stuck", "spear_stuck", "shield_down"]:
		_gear_tex.append(UIKit.tex("res://assets/gen/field/%s.png" % nm))
	# the valley floor: from behind the enemy's banners to behind your camp, flank to flank
	var x0 := (map.flank_x(true) - map.colw * 0.5) / U
	var x1 := (map.flank_x(false) + map.colw * 0.5) / U
	play_rect = Rect2(Vector2(x0, 0.0), Vector2(x1 - x0, (map.march_y + 50.0) / U))
	# the painted terrain, top-down (16x16 cells), rendered once into its viewport; the HD ground has two texels per
	# sim px (finer swatches and decals). The live layer (stains, plots, rings) is separate and drawn over it in 3D.
	gres = 2 if UIKit.lights_on() else 1
	terrain_vp.size = Vector2i(int(mp.x) * gres, int(mp.y) * gres)
	ground_vp.size = Vector2i(int(mp.x), int(mp.y))  # the live layer stays at 1x: it redraws every frame
	terrain.scale = Vector2.ONE * gres
	var gl := GroundLayer.new(0, 0, map.w, map.h, 0, Vector2(16, 16))
	gl.res = gres
	var tree_pos := PackedVector2Array()
	for y in map.h:
		for x in map.w:
			var i := y * map.w + x
			gl.set_cell(x, y, map.ground[i])
			if map.tree[i] == 1:
				tree_pos.append(Vector2(x * 16 + 8 + ((x * 5 + y) % 5) - 2, y * 16 + 12))
	terrain.add_child(gl.build(map.w * 7 + map.h))  # the terrain node's scale gives the shader gres texels per px
	terrain_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	# the 3D ground: a subdivided plane the size of the map, hills outside the valley floor
	var pm := PlaneMesh.new()
	var EXT := 70.0  # the land runs this far past the map, into the hills
	pm.size = Vector2(mp.x / U + EXT * 2.0, mp.y / U + EXT * 2.0)
	pm.subdivide_width = int(pm.size.x * 0.5)
	pm.subdivide_depth = int(pm.size.y * 0.5)
	ground_mesh.mesh = pm
	ground_mesh.position = Vector3(mp.x / U / 2.0, 0.0, mp.y / U / 2.0)
	var gmat: ShaderMaterial = ground_mesh.material_override
	gmat.set_shader_parameter("play", Vector4(play_rect.position.x, play_rect.position.y, play_rect.end.x, play_rect.end.y))
	gmat.set_shader_parameter("map_size", mp / U)
	var GM := GroundLayer.meta()
	var hd_sw: bool = gres > 1 and GM.has("hd")
	gmat.set_shader_parameter("swatches", UIKit.tex("res://assets/gen/ground/swatches%s.png" % ("_hd" if hd_sw else "")))
	var swp: Array = GM["hd"]["swatch"] if hd_sw else GM.get("swatch", [64, 48])
	gmat.set_shader_parameter("swatch_px", Vector2(swp[0], swp[1]))
	gmat.set_shader_parameter("swatch_res", 32.0 if hd_sw else 16.0)
	gmat.set_shader_parameter("swatch_row", float(RegionGen.TERRAINS.find(R["ground"][1])))
	_build_backdrop(mp / U)
	# trees on the hills (one multimesh of billboards)
	var ttex: Texture2D = UIKit.tex("res://assets/gen/props/%s.png" % R["tree"])
	var mm := UnitRender3D._make_mm(UnitRender3D.quad())
	mm.instance_count = tree_pos.size() + 160
	var n := 0
	var tw := float(ttex.get_width()) / U
	var th := float(ttex.get_height()) / U
	var rng := RandomNumberGenerator.new()
	rng.seed = map.w * 131 + map.h
	var all_pos: Array = []
	for p in tree_pos:
		all_pos.append(p)
	# extra woods on the far hills behind the enemy and past the flanks
	for k in 160:
		var side := k % 3
		var p2 := Vector2.ZERO
		if side == 0:
			p2 = Vector2(rng.randf() * mp.x, rng.randf_range(4.0, maxf(8.0, map.top_pad - 40.0)))
		elif side == 1:
			p2 = Vector2(rng.randf_range(4.0, maxf(8.0, x0 * U - 30.0)), rng.randf() * mp.y)
		else:
			p2 = Vector2(rng.randf_range(minf(mp.x - 8.0, x1 * U + 30.0), mp.x - 4.0), rng.randf() * mp.y)
		all_pos.append(p2)
	var b := PackedFloat32Array()
	b.resize(all_pos.size() * UnitRender3D.STRIDE)
	for p in all_pos:
		var x := (p as Vector2).x / U
		var z := (p as Vector2).y / U
		var s := 0.9 + rng.randf() * 0.45
		var o := n * UnitRender3D.STRIDE
		b[o] = tw * s
		b[o + 3] = x
		b[o + 5] = th * s
		b[o + 7] = hill_h(x, z)
		b[o + 10] = 1.0
		b[o + 11] = z
		var shade := 0.85 + rng.randf() * 0.2
		b[o + 12] = shade
		b[o + 13] = shade
		b[o + 14] = shade
		b[o + 15] = 1.0
		b[o + 17] = 1.0 if rng.randf() < 0.5 else -1.0
		n += 1
	mm.instance_count = n
	mm.buffer = b
	var trees := MultiMeshInstance3D.new()
	trees.multimesh = mm
	trees.material_override = UnitRender3D.billboard_material(ttex, 1)
	trees.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if UIKit.lights_on() else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	props3d.add_child(trees)
	# the king's command post and tents behind your line; the enemy's banners along their rear
	var gate := map.gate()
	var tent_path := "res://assets/gen/buildings/tent_steppe.png" if ResourceLoader.exists("res://assets/gen/buildings/tent_steppe.png") else "res://assets/gen/props/warlord_tent.png"
	for k in 3:
		_billboard(props3d, UIKit.tex(tent_path), gate + Vector2((k - 1) * 70.0, 34.0 + (k % 2) * 10.0))
	var Fe: Dictionary = db.deck_f[wave_info["army"]]
	var fc: Array = Fe["colors"][0]
	var nb := maxi(2, map.cols / 5)
	for k in nb:
		var bp := Vector2(map.col_x(map.c_min + (map.cols - 1) * (k + 0.5) / nb), maxf(16.0, map.top_pad - 14.0))
		var bm := _billboard(props3d, UIKit.tex("res://assets/gen/props/warlord_tent.png"), bp)
		(bm.material_override as ShaderMaterial).set_shader_parameter("tint", Color8(int(fc[0]), int(fc[1]), int(fc[2])).lightened(0.3))
	# torches along your camp
	for k in 4:
		var tp := Vector2(map.col_x(map.c_min) + (map.col_x(map.c_max) - map.col_x(map.c_min)) * k / 3.0, map.march_y + 6)
		var lt := OmniLight3D.new()
		lt.light_color = Color(1.0, 0.7, 0.4)
		lt.light_energy = 0.0
		lt.omni_range = 7.0
		lt.position = BattleCamera.to3d(tp, 1.2)
		props3d.add_child(lt)
		torches.append(lt)
	_dress_field()


func _gen_stats() -> Dictionary:
	var b: Dictionary = Game.p["bpa"]
	var loadout := Progress.loadout(b)
	var gs := GeneralCtl.gear_stats(db, loadout, db.act["general"])
	gs["hp"] = (float(gs["hp"]) + 20.0 * Progress.upg(b, "vitality")) * float(B.get("king_hp", 1.0))
	if str(KingLook.ensure(db, b).get("origin", "")) == "oldblood":
		gs["hp"] = float(gs["hp"]) * 1.1
	gs["speed"] = float(gs["speed"]) * float(B.get("king", {}).get("speed", 1.0))
	return gs


func _build_sim() -> void:
	if render:
		render.queue_free()
	if fx:
		fx.queue_free()
	var b: Dictionary = Game.p["bpa"]
	sim = BattleSim.new(db, map.to_sim_map(), run.seed * 1000 + run.wave)
	sim.march_y = map.march_y
	var dep := run.deployed()
	var total := 0
	for d in dep:
		total += int(d["troops"])
	var per := maxf(1.0, ceil(float(total) / float(B["cap_ally"])))
	var ret := run.retinue_sid()
	var build := {"squads": [], "doctrine": {}, "mods": {}, "faction": "militia", "ability": "levy"}
	squads.clear()
	# every effect is tallied before the battle: the soldiers spawn with exactly these Attack and Health numbers
	resolved = run.resolve()
	var RS: Dictionary = resolved["stacks"]
	for d in dep:
		var troops := int(d["troops"])
		var R: Dictionary = RS.get(int(d["sid"]), {})
		var fielded := int(R.get("troops", troops))
		var count := maxi(1, int(ceil(fielded / per)))
		var s := DeckCards.sim_squad(db, d["card"], float(fielded) / count, 1.0, R)
		Units3D.tag_squad(db, d["card"], s)
		s["n"] = count
		var si: int = build["squads"].size()
		build["squads"].append(s)
		squads[si] = {"sid": int(d["sid"]), "count": count, "troops": troops, "per": float(fielded) / count, "name": DeckCards.title(db, d["card"]),
			"tile": d["tile"], "card": d["card"]}
	# the general starts the round on his own plot of the grid (behind the gate when he has none)
	run.board.place_king()
	var kpos := map.post(run.board.king) if run.board.inside(run.board.king) else map.gate() + Vector2(0, -6)
	sim.setup_army(build, kpos, _gen_stats())
	sim.gen_block_dr = float(db.act["general"]["block_dr"])
	sim.gen_parry = float(db.act["general"]["parry_window"])
	sim.sheet[0] = sim.sheet_index(_king_sprite(), 24)
	# posted squads: a tidy block on their plot; the retinue forms up around the king
	var by_squad := {}
	for i in range(1, sim.n):
		var si := sim.squad[i]
		if not by_squad.has(si):
			by_squad[si] = []
		by_squad[si].append(i)
	var ret_ids: Array = []
	for si in by_squad:
		var S: Dictionary = squads[si]
		var ids: Array = by_squad[si]
		if int(S["sid"]) == ret and ret >= 0:
			ret_ids.append_array(ids)
			continue
		sim.posted[si] = true
		var c := map.post(S["tile"])
		var cols := clampi(int(ceil(sqrt(ids.size() * 1.6))), 1, 7)
		var rws := int(ceil(ids.size() / float(cols)))
		var sx := 6.0
		var sy := 5.0
		for k in ids.size():
			var i: int = ids[k]
			var off := Vector2((k % cols - (cols - 1) / 2.0) * sx, (k / cols - (rws - 1) / 2.0) * sy)
			sim.anchor[i] = c + off
			sim.pos[i] = c + off
	# the retinue's formation is laid out around the king only
	var grp := {"front": [], "back": [], "flank": [], "mid": []}
	for key in sim.groups:
		for i in sim.groups[key]:
			if ret_ids.has(i):
				grp[key].append(i)
	sim.groups = grp
	sim._layout(grp)
	sim.fdir = Vector2.UP
	var steppe := str(KingLook.ensure(db, b).get("origin", "")) == "steppe"
	for i in ret_ids:
		sim.pos[i] = sim._unstick(sim.pos[0] + sim.slot[i].rotated(sim.fdir.angle()))
		sim.anchor[i] = sim.pos[i]
		if steppe:
			sim.speed[i] *= 1.1
	gen = GeneralCtl.new()
	gen.setup(sim, db, Progress.loadout(b), str(b.get("gen_class", "warlord")))
	gen.tune(B.get("king", {}))
	gen.auto_attack = bool(Game.p["settings"].get("auto_attack", touch_mode))
	render = UnitRender3D.new()
	world3d.add_child(render)
	render.setup(sim)
	fx = FxLayer.new()
	fx.sim = sim
	fx.flat = FLAT
	fx.upright = over
	fx.proj = gs
	fx.proj_k = depth_k
	ground.add_child(fx)
	fx.z_index = 4
	if stains:
		stains.queue_free()
	stains = StainLayer.new()
	stains.flat = FLAT
	stains.z_index = 2
	ground.add_child(stains)
	fx.stains = stains
	var BC := KingLook.blood_colors(db, b)
	blood_mine = BC["mine"]
	blood_foe = BC["foe"]
	sq_alive.clear()
	for i in range(1, sim.n):
		if sim.team[i] == 0 and sim.squad[i] >= 0:
			sq_alive[sim.squad[i]] = int(sq_alive.get(sim.squad[i], 0)) + 1
	streak = 0
	grief = 0.0
	if UIKit.lights_on() and light == null:
		light = OmniLight3D.new()
		light.light_color = Color(1.0, 0.85, 0.6)
		light.light_energy = 0.0
		light.omni_range = 9.0
		world3d.add_child(light)
	enemy_soldiers = 0
	spawned = 0
	leaked = 0.0
	boss = -1
	boss_spawned = false
	king_dead = false
	army_lost = false
	_preview_enemy()


func _king_sprite() -> String:
	return KingLook.sprite_key(db, KingLook.ensure(db, Game.p["bpa"]))


func _env() -> void:
	var R: Dictionary = db.act["regions"][map.region]
	var tn: Array = R["tint"]
	var tod := "day"
	if run.wave >= 9:
		tod = "night"
	elif run.wave >= 6:
		tod = "dusk"
	var dark := {"day": 1.0, "dusk": 0.82, "night": 0.62}[tod] as float
	if not UIKit.lights_on():
		dark = lerpf(1.0, dark, 0.5)
	var base := Color(float(tn[0]), float(tn[1]), float(tn[2]))
	canvas_mod.color = base.lerp(Color.WHITE, 0.35)  # the region's tint on the painted ground; light does the rest
	(ground_mesh.material_override as ShaderMaterial).set_shader_parameter("terrain_tint", canvas_mod.color)
	set_meta("tod", tod)
	_light_3d(tod, dark, base)
	if atmos:
		var wx := "clear"
		if map.region == "frostreach":
			wx = "snow"
		elif run.wave % 4 == 3:
			wx = "rain"
		atmos.set_weather(wx)
		atmos.set_region(str(db.act["run"]["styles"].get(map.region, "marsh")))
	if light:
		light.light_energy = 0.4 if tod == "day" else 1.6


## Sun, sky, fog and firelight for the time of day (day, dusk, night) and the region's tint.
func _light_3d(tod: String, dark: float, tint: Color) -> void:
	var E: Environment = env.environment
	var sky_c := {"day": Color(0.62, 0.72, 0.86), "dusk": Color(0.78, 0.52, 0.42), "night": Color(0.12, 0.14, 0.26)}[tod] as Color
	sky_c = sky_c.lerp(tint, 0.15)
	# a painted sky: dithered gradient, the sun's glow, pixel clouds (the horizon shows in the establishing shot)
	var top_c := {"day": Color(0.3, 0.45, 0.74), "dusk": Color(0.3, 0.26, 0.45), "night": Color(0.04, 0.05, 0.12)}[tod] as Color
	var sky_mat := ShaderMaterial.new()
	sky_mat.shader = load("res://shaders/battle_sky.gdshader")
	sky_mat.set_shader_parameter("top", top_c.lerp(tint, 0.1))
	sky_mat.set_shader_parameter("horizon", sky_c.lightened(0.08))
	sky_mat.set_shader_parameter("sun_col", {"day": Color(1.0, 0.95, 0.8), "dusk": Color(1.0, 0.62, 0.38), "night": Color(0.7, 0.75, 0.95)}[tod])
	sky_mat.set_shader_parameter("cloud_col", {"day": Color(0.97, 0.97, 1.0), "dusk": Color(1.0, 0.78, 0.66), "night": Color(0.3, 0.32, 0.45)}[tod])
	sky_mat.set_shader_parameter("clouds", 0.75 if dark < 0.9 else 0.5)
	sky_mat.set_shader_parameter("seed", float(map.w * 3 + map.h))
	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_32
	E.sky = sky
	E.background_mode = Environment.BG_SKY
	E.background_color = sky_c
	E.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	E.ambient_light_color = sky_c.lerp(Color(0.5, 0.5, 0.55), 0.4)
	E.ambient_light_energy = {"day": 0.45, "dusk": 0.4, "night": 0.35}[tod]
	E.fog_enabled = true
	E.fog_mode = Environment.FOG_MODE_DEPTH
	E.fog_light_color = sky_c
	E.fog_density = 1.0
	E.fog_depth_begin = 45.0
	E.fog_depth_end = 300.0
	E.fog_depth_curve = 1.3
	E.fog_sky_affect = 0.0
	E.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	E.tonemap_exposure = 0.9
	if UIKit.lights_on() and not Engine.has_meta("deck_3d_light"):
		E.glow_enabled = true
		E.glow_intensity = 0.6
		E.glow_bloom = 0.05
	sun.rotation = Vector3(deg_to_rad({"day": -55.0, "dusk": -22.0, "night": -40.0}[tod]), deg_to_rad(-35.0), 0.0)
	sun.light_color = {"day": Color(1.0, 0.95, 0.85), "dusk": Color(1.0, 0.68, 0.45), "night": Color(0.55, 0.62, 0.95)}[tod]
	sun.light_energy = {"day": 0.72, "dusk": 0.6, "night": 0.3}[tod] * lerpf(1.0, dark, 0.3)
	# the backdrop: lit from the sun's side, hazed toward the horizon, darker at dusk and night
	var to_sun := sun.transform.basis.z
	var shade: float = {"day": 1.0, "dusk": 0.78, "night": 0.42}[tod]
	for rg in ridges:
		var m: ShaderMaterial = rg[0]
		m.set_shader_parameter("haze", sky_c.lightened(0.05))
		m.set_shader_parameter("col", (rg[1] as Color).lerp(tint, 0.1) * Color(shade, shade, shade))
		m.set_shader_parameter("snow_col", Color(0.93, 0.95, 1.0) * (sun.light_color * 0.5 + Color(0.5, 0.5, 0.5)) * Color(shade, shade, shade))
		m.set_shader_parameter("sun_x", 1.0 if to_sun.dot(rg[2]) >= 0.0 else -1.0)
	for lt in torches:
		(lt as OmniLight3D).light_energy = {"day": 0.0, "dusk": 0.8, "night": 1.6}[tod]
		(lt as OmniLight3D).visible = tod != "day" and UIKit.lights_on()  # unlit torches cost as much as lit ones



## Frame the whole field, from the enemy's banners to the camp, inside `view_rect` (screen space).
## all = true frames the whole field; otherwise your grid plus the enemy's front ranks, so the board gets the space.
func fit_plan_camera(all := false) -> void:
	var top := maxf(0.0, map.top_pad - 30.0)
	var bottom := map.march_y + 70.0
	var x0 := map.flank_x(true) - map.colw
	var x1 := map.flank_x(false) + map.colw
	if not all:
		# close on your placing area: every plot you can place on fills the view, however few companies you have; as
		# the board grows the frame grows with it
		var R := Rect2()
		var first := true
		var tiles: Array = run.board.tiles()
		for tl in tiles:
			var tr := trect(tl, 0.0)
			R = tr if first else R.merge(tr)
			first = false
		# and where the soldiers actually stand (companies form up ahead of their plots)
		if sim:
			for i in range(1, sim.n):
				if sim.team[i] == 0 and sim.alive[i] == 1:
					R = R.expand(g(sim.pos[i]))
		# room above for the standing sprites and their plates, a little at the sides and below
		R = R.grow_individual(map.colw * 0.5, map.rowh * 1.1, map.colw * 0.5, map.rowh * 0.3)
		# never closer than about three plots by two
		var mn := Vector2(map.colw * 3.0, map.rowh * 2.0)
		if R.size.x < mn.x:
			R = R.grow_individual((mn.x - R.size.x) * 0.5, 0.0, (mn.x - R.size.x) * 0.5, 0.0)
		if R.size.y < mn.y:
			R = R.grow_individual(0.0, (mn.y - R.size.y) * 0.5, 0.0, (mn.y - R.size.y) * 0.5)
		x0 = R.position.x
		x1 = R.end.x
		top = R.position.y
		bottom = R.end.y
	# solve the framing, then glide there (opening a panel or selecting shouldn't jolt the view)
	var was := [cam.target, cam.dist, cam.pitch, cam.yaw]
	cam.yaw = 0.0
	cam.pitch = deg_to_rad(52.0)
	cam.fit(Rect2(Vector2(x0, top), Vector2(x1 - x0, bottom - top)), view_rect)
	plan_dist = cam.dist
	_plan_goal = [cam.target, cam.dist, cam.pitch]
	if not _plan_snap and not Engine.has_meta("headless_test"):
		cam.target = was[0]
		cam.dist = was[1]
		cam.pitch = was[2]
		cam.yaw = was[3]
		cam.apply()
	_plan_snap = false


# ------------------------------------------------------------------ the wave
func start_battle() -> void:
	state = "intro"
	intro_t = INTRO_T
	_intro_from = [cam.target, cam.dist, cam.pitch, cam.yaw]
	t = 0.0
	sim.march = false
	squads_start_snapshot()
	_deploy_lines()
	_fit_world_vp()
	if preview3d:
		preview3d.queue_free()
		preview3d = null
	# the grid fades away: just the field and the two armies
	var tw := create_tween().set_parallel(true)
	tw.tween_property(plots_layer, "modulate:a", 0.0, 0.4)
	tw.tween_property(plan_layer, "modulate:a", 0.0, 0.4)
	var Fe: Dictionary = db.deck_f[wave_info["army"]]
	var ri := DeckCards.rar_i(wave_info["rarity"])
	var army_nm := str(wave_info.get("army_name", ""))
	if army_nm != "":
		_banner("WAVE %d: %s" % [run.wave, army_nm.to_upper()], "%s: %s" % [Fe["mech_name"], Fe["mech_desc"]])
	else:
		_banner("WAVE %d: %s" % [run.wave, str(Fe["variants"][ri]).to_upper()], "%s. %s: %s" % [Fe["name"], Fe["mech_name"], Fe["mech_desc"]])
	hud.visible = true
	_refresh_hud()
	Sound.sfx("horn", -2.0)
	var era: String = db.deck_f[wave_info["army"]]["era"]
	Sound.music({"historical": "music_battle_hist", "prehistoric": "music_battle_pre", "myth": "music_battle_myth", "future": "music_battle_future"}.get(era, "music_battle_hist"))
	var K := KingLook.ensure(db, Game.p["bpa"])
	get_tree().create_timer(0.7).timeout.connect(func(): Sound.sfx("cry_%d" % int(K.get("voice", 0)), 0.0, 0.0, float(K.get("pitch", 1.0))))


var _start_alive := {}


func squads_start_snapshot() -> void:
	_start_alive.clear()
	for si in squads:
		_start_alive[si] = int(squads[si]["count"])


## The enemy army split into groups by unit, arriving lane by lane over the spawn window. Mirrors the tile resolver's mix.
func _plan_spawns() -> void:
	groups.clear()
	var RUN: Dictionary = db.deck_run
	var W := wave_info
	var lanes: Array = W["lanes"]
	var EG := run.enemy_groups(W)
	enemy_bonus = float(EG["bonus"])
	var raw: Array = EG["groups"]
	var troop_sum := 0
	for r in raw:
		troop_sum += int(r["n"])
	enemy_per = maxf(1.0, ceil(float(troop_sum) / float(B["cap_enemy"])))
	var span := float(B["spawn_time"])
	var ng := maxi(1, raw.size())
	for r in raw:
		var card: Dictionary = r["card"]
		var cnt := maxi(1, int(ceil(int(r["n"]) / enemy_per)))
		groups.append({"t": 1.0 + span * float(int(r["k"]) / maxi(1, lanes.size())) / maxf(1.0, ceil(ng / float(lanes.size()))), "lane": int(r["lane"]), "card": card,
			"count": cnt, "per": float(int(r["n"])) / cnt})
		enemy_soldiers += cnt
	groups.sort_custom(func(a, b2): return float(a["t"]) < float(b2["t"]))
	boss_due = span * 0.45 if str(W.get("boss", "")) != "" else -1.0


func _spawn_tick() -> void:
	var stat := float(db.deck_run.get("enemy_stat", 1.0)) * float(B.get("enemy_k", 1.0)) * float(wave_info.get("stat", 1.0)) * enemy_bonus
	while not groups.is_empty() and float(groups[0]["t"]) <= t:
		var gp: Dictionary = groups.pop_front()
		var s := DeckCards.sim_squad(db, gp["card"], float(gp["per"]), stat)
		Units3D.tag_squad(db, gp["card"], s, _stage())
		s["speed"] = float(s["speed"]) * float(db.deck_run["enemy_speed"]) * 1.25
		for k in int(gp["count"]):
			var i := sim.spawn_deck_enemy(s, map.spawn_pos(int(gp["lane"]), k) + Vector2(0, -float(k / 5) * 9.0))
			sim.face[i] = 1.0
			sim.set_meta("per_%d" % i, float(gp["per"]))
			spawned += 1
		if gp == null:
			break
		fx.marker(Vector2(map.col_x(int(gp["lane"])), 34.0), 18.0, Color(1, 0.4, 0.3))
		if (spawned % 3) == 0:
			Sound.sfx("drum", -10.0)
	if boss_due >= 0.0 and t >= boss_due and not boss_spawned:
		_spawn_boss()


func _spawn_boss() -> void:
	var W := wave_info
	var F: Dictionary = db.deck_f[W["army"]]
	var BS: Dictionary = db.deck_run["boss_stats"]
	var card := {"src": "commander", "id": W["army"], "u": 0, "r": "legendary", "fin": ""}
	if W.has("skin"):
		card["skin"] = int(W["skin"])
	var s := DeckCards.sim_squad(db, card, 1.0)
	Units3D.tag_squad(db, card, s, _stage())
	s["hp"] = float(B["boss_hp"]) * float(W.get("boss_mult", 1.0))
	s["dmg"] = float(B["boss_dmg"])
	s["speed"] = float(B["boss_speed"])
	# leaders are drawn at 40-56 px: scale them to stand about 64-80 px tall on the field
	s["scale"] = clampf(64.0 / maxf(16.0, float(s.get("size", 24))), 1.1, 2.2)
	s["role"] = "melee"
	s["tint"] = Color(1.2, 1.05, 0.9)
	var lane: int = int(W.get("boss_lane", W["lanes"][W["lanes"].size() / 2]))
	var pats: Array = ["lane_charge"] if W["boss"] == "lane" else ["barrage"]
	var SB := DeckCards.skin_of(db, card)
	boss_name = str(SB["name"]) if not SB.is_empty() else run.boss_name(int(W.get("wave", run.wave)))
	boss_spawned = true
	boss = sim.spawn_deck_boss(s, Vector2(map.col_x(lane), 30.0), pats, boss_name)
	cam_beat(sim.pos[boss], 3.0, 0.8, 0.62, 0.38)  # the boss entrance: lean in, low
	if W["boss"] == "area":
		var areas: Array = []
		for a in W.get("area", []):
			areas.append(map.post(Vector2i(int(a[0]), int(a[1]))))
		sim.boss_info[boss]["areas"] = areas
		sim.boss_info[boss]["pt"] = 4.0
	enemy_soldiers += 1
	spawned += 1
	_toast("%s takes the field!" % boss_name, Color(1, 0.5, 0.4))
	_boss_card(F, str(W["army"]), str(s["sprite"]), boss_name)
	Sound.sfx("boss_roar", 0.0)
	Sound.music("music_boss", 0.8)
	shake = maxf(shake, 6.0)


## The campaign stage being fought (its enemies wear that stage's 3D models).
func _stage() -> int:
	return int(wave_info.get("wave", run.wave)) if not wave_info.is_empty() else run.wave


func _all_spawned() -> bool:
	return groups.is_empty() and (boss_due < 0.0 or boss_spawned)


func _process(delta: float) -> void:
	if paused:
		return
	if fixed_dt > 0.0:
		delta = fixed_dt
	var dt := minf(delta, 1.0 / 20.0)
	if state == "plan":
		sim.step(dt)
		sim.events.clear()
		plan_pan(delta)
		_follow_cam(dt, false)
		plan_layer.queue_redraw()
		top_layer.queue_redraw()
		_atmos(dt)
		return
	if state == "intro":
		intro_t -= dt
		var k := clampf(1.0 - intro_t / INTRO_T, 0.0, 1.0)
		# one unbroken move from the planning view: up and over the field to an establishing shot low over the enemy's
		# line (the far ridges and the sky beyond), then down behind the king. A curve through the three poses, eased
		# at both ends, so the camera never jumps
		var top := BattleCamera.to3d(Vector2(map.col_x((map.c_min + map.c_max) / 2.0), map.enemy_front - map.rowh * 2.0))
		var kp := BattleCamera.to3d(sim.pos[0])
		var u := k * k * (3.0 - 2.0 * k)
		var A: Array = _intro_from if not _intro_from.is_empty() else [top, 30.0, 0.13, 0.12]
		cam.target = _thru(A[0], top, kp, u)
		cam.dist = _thru(float(A[1]), 30.0, BATTLE_DIST, u)
		cam.pitch = _thru(float(A[2]), 0.13, BATTLE_PITCH, u)
		cam.yaw = _thru(float(A[3]), 0.12, 0.0, u)
		cam.apply()
		_place_overlay()
		sim.step(dt)
		sim.events.clear()
		_atmos(dt)
		top_layer.queue_redraw()
		if intro_t <= 0.0:
			state = "battle"
			_vel_t = Vector3.ZERO
			_vel_d = 0.0
			sim.line_freeze = false
			_toast("CHARGE! Your companies attack; fast ones on the flanks ride round the enemy line. Lead your retinue (1-4). If the king falls, all is lost." if run.retinue_sid() >= 0 else "CHARGE! Your companies attack; fast ones on the flanks ride round the enemy line. If the king falls, all is lost.", UIKit.GOLD)
		return
	if state != "battle":
		return
	# the slow-motion finish
	if end_t >= 0.0:
		end_t -= delta
		dt *= 0.3
		if end_t < 0.0:
			_finish()
			return
	if hitstop > 0.0:
		hitstop -= delta
		_follow_cam(delta, true)
		return
	t += dt
	streak_t -= dt
	grief = maxf(0.0, grief - dt * 1.1)
	_death_fx()
	fx.aura_r = sim.aura_r if not king_dead else 0.0
	var inp := _auto_input() if autopilot else _gather_input()
	gen.update(dt, inp)
	for ev in gen.events:
		match ev:
			"swing", "charged":
				Sound.sfx("whoosh", -10.0)
			"swing_hit":
				Sound.sfx("hit", -4.0)
				hitstop = 0.035
			"charged_hit":
				Sound.sfx("hit", -2.0)
				hitstop = 0.07
				shake = maxf(shake, 4.0)
			"dodge":
				Sound.sfx("whoosh", -8.0, 0.2)
	sim.step(dt)
	_flow_t -= dt
	if _flow_t <= 0.0:
		_flow_t = 0.5
		sim.update_flow(sim.pos[0], 24)
	sim.leaks.clear()
	_events()
	render.gen_frame = gen.frame
	fx.gen_aim = gen.aim
	fx.charge_ratio = gen.charge_ratio()
	fx.swing_t = gen.swing_t
	_follow_cam(dt, true)
	_atmos(dt)
	top_layer.queue_redraw()
	_perf_guard(delta)
	_hud_t -= dt
	if _hud_t <= 0.0:
		_hud_t = 0.1
		_refresh_hud()
	# the end of the wave: last army standing
	if sim.general_dead and not king_dead:
		king_dead = true
		_toast("THE KING HAS FALLEN", UIKit.RED)
		cam_beat(sim.pos[0], 2.5, 1.0, 0.6, 0.35)
		Sound.sfx("defeat", 0.0)
		end_t = 1.2
	elif not army_lost and t > 1.0 and allies_alive() == 0:
		# the army is gone, but the run is lost only when the king falls: he fights on alone
		army_lost = true
		_toast("YOUR ARMY IS DESTROYED. The king fights on alone!", UIKit.RED)
		Sound.sfx("toll", -2.0)
		shake = maxf(shake, 4.0)
	elif end_t < 0.0 and sim.monsters_alive() == 0:
		end_t = 0.9
		Sound.sfx("victory", -2.0)
	elif not sim.line_hunt and t > float(B.get("hunt_t", 45.0)):
		sim.line_hunt = true
		_toast("ALL-OUT ATTACK! Every company hunts the enemy.", UIKit.GOLD)
		Sound.sfx("horn", -2.0)
	elif end_t < 0.0 and t > float(B.get("line_timeout", 240.0)):
		for i in sim.n:
			if sim.team[i] == 1 and sim.alive[i] == 1:
				sim.alive[i] = 0
				sim.flags[i] |= BattleSim.F_GONE
		_toast("The last of the enemy flee the field.", UIKit.INK)
		end_t = 0.5


func allies_alive() -> int:
	var c := 0
	for i in range(1, sim.n):
		if sim.team[i] == 0 and (sim.alive[i] == 1 or (sim.flags[i] & (BattleSim.F_REASM | BattleSim.F_RISE)) and not (sim.flags[i] & BattleSim.F_GONE)):
			c += 1
	return c


func camp_damage() -> int:
	return 0  # stand-off battles don't touch the camp


func _finish() -> void:
	state = "done"
	hud.visible = false
	last_out = results()
	finished.emit(last_out)


## Per-stack outcome in the shape DeckRun.finish_wave expects (the same as the tile resolver's).
func results() -> Dictionary:
	var alive_n := {}
	for i in range(1, sim.n):
		if sim.team[i] != 0:
			continue
		var si := sim.squad[i]
		if si < 0:
			continue
		if sim.alive[i] == 1 or (sim.flags[i] & (BattleSim.F_REASM | BattleSim.F_RISE)):
			alive_n[si] = int(alive_n.get(si, 0)) + 1
	var out := {}
	for si in squads:
		var S: Dictionary = squads[si]
		var per := float(S["per"])
		var start := int(S["troops"])
		var n := mini(start, int(round(int(alive_n.get(si, 0)) * per)))
		var lost := start - n
		var kills := int(round(int(sim.squad_kills.get(si, 0)) * enemy_per))
		var fxd := {}
		for e in DeckCards.stats(db, S["card"])["fx"]:
			fxd[str(e["k"])] = e
		if fxd.has("reserve"):
			n += int(round(lost * float(fxd["reserve"].get("v", 0.2))))
		if fxd.has("capture"):
			n += int(round(kills * float(fxd["capture"].get("v", 0.1))))
		if fxd.has("replicate") and n > 0:
			n = int(ceil(n * (1.0 + float(fxd["replicate"].get("v", 0.1)))))
		out[int(S["sid"])] = {"troops": maxi(0, n), "lost": lost, "kills": kills,
			"stat": {"dmg": float(sim.squad_dealt.get(si, 0.0)), "heal": float(sim.squad_heal.get(si, 0.0)), "absorbed": 0.0, "horn": {}},
			"name": S["name"]}
	return {"stacks": out, "camp_dmg": camp_damage(), "king_dead": king_dead, "army_lost": army_lost, "king_kills": sim.gen_kills, "time": t,
		"flank_hits": sim.flank_hits[0], "flanked": sim.flank_hits[1]}


# ------------------------------------------------------------------ events and feel
func _events() -> void:
	var sounds := 0
	var falls := 0
	var kills := 0
	for ev in sim.events:
		match str(ev["k"]):
			"hit":
				if ev.get("gen", false):
					fx.number(ev["pos"], str(ev["n"]), UIKit.RED)
					shake = maxf(shake, clampf(float(ev["n"]) / 6.0, 1.5, 6.0))
					UIKit.buzz(25)
					var KP := KingLook.ensure(db, Game.p["bpa"])
					Sound.sfx("king_hurt", -4.0, 0.03, float(KP.get("pitch", 1.0)))
				elif sounds < 3 and randf() < 0.35:
					Sound.sfx("hit", -10.0)
					sounds += 1
				elif int(ev["n"]) >= 12:
					fx.number(ev["pos"], str(ev["n"]), Color(1, 0.95, 0.7))
			"bleed":
				var bc: Color = blood_mine if int(ev["team"]) == 0 else blood_foe
				fx.splash(ev["pos"], ev["from"], [bc, bc.darkened(0.3)], 3, 45.0)
			"boom":
				fx.boom(ev["pos"], float(ev["r"]), int(ev["kind"]))
				shake = maxf(shake, 2.0)
			"flanked":
				cam_beat(ev["pos"], 1.4, 0.35, 1.18)  # a flank lands: lean toward it and pull back to show it
				fx.number(ev["pos"], "FLANKED!", UIKit.GOLD if int(ev["team"]) == 1 else UIKit.RED)
				Sound.sfx("horn", -12.0, 0.1, 1.3)
			"death":
				_on_death(ev, falls < 4)
				falls += 1
			"kill":
				_on_kill(ev, kills < 4)
				kills += 1
			"parry":
				fx.number(ev["pos"], "PARRY", Color(0.7, 0.9, 1.0))
				Sound.sfx("chime", -6.0)
				hitstop = 0.08
			"block":
				Sound.sfx("shield", -6.0)
			"sfx":
				Sound.sfx("arrow" if str(ev.get("name", "")) == "arrow" else "stamp", -12.0 if str(ev.get("name", "")) == "arrow" else -14.0)
			"reassemble", "rise":
				fx.marker(ev["pos"], 10.0, Color(0.5, 1.0, 0.8))
			"stagger":
				_toast("%s is staggered! Strike now." % ev["name"], Color(1, 0.9, 0.4))
				Sound.sfx("drum", 0.0)
			"boss_cast":
				if str(ev["name"]) == "lane_charge":
					_toast("%s lowers the charge: get out of the red lane!" % boss_name, Color(1, 0.5, 0.4))
					Sound.sfx("horn", -2.0)
				elif str(ev["name"]) == "barrage":
					_toast("Barrage incoming on the red marks!", Color(1, 0.5, 0.4))
			"braced":
				fx.number(ev["pos"], "BRACED", Color(0.7, 0.9, 1.0))
	sim.events.clear()


## One of yours falls: knocked back and toppling, a splash of your army's blood, a small angel rising, a thud; the
## troop count blinks and the edge of the screen reddens with how many fall at once. A company wiped out tolls.
func _on_death(ev: Dictionary, loud: bool) -> void:
	var p: Vector2 = ev["pos"]
	var from: Vector2 = ev.get("from", p)
	var i := int(ev.get("i", -1))
	if i >= 0 and render:
		render.set_fall(i, from)
	fx.splash(p, from, [blood_mine, blood_mine.darkened(0.25), blood_mine.lightened(0.1)], 16, 70.0)
	_pool_under(p, from, blood_mine, 6.0)
	fx.angel(p)
	if loud:
		Sound.sfx("hit", -10.0, 0.06, 0.85)
	grief = minf(1.0, grief + 0.1)
	_pop(camp_chip, Color(1.0, 0.4, 0.35))
	var sq := int(ev.get("sq", -1))
	if sq_alive.has(sq):
		sq_alive[sq] = int(sq_alive[sq]) - 1
		if int(sq_alive[sq]) == 0 and squads.has(sq):
			_toast("Your %s company has fallen." % squads[sq]["name"], Color(0.9, 0.75, 0.75))
			Sound.sfx("toll", -3.0)
			fx.marker(p, 18.0, Color(0.9, 0.8, 0.8))
		if squads.has(sq) and int(squads[sq]["sid"]) == run.retinue_sid() and king_plate:
			king_plate.modulate = Color(1.0, 0.55, 0.5)
			create_tween().tween_property(king_plate, "modulate", Color.WHITE, 0.4)


## The death animations' beats (UnitRender): gear flies off at the blow; when a body hits the ground, a puff of dust,
## a little spatter and a thud (heavier for yours).
func _death_fx() -> void:
	if render == null:
		return
	for L in render.landed:
		var p: Vector2 = L["p"]
		var s := clampf(float(L["s"]), 0.6, 2.5)
		var mine: bool = L["mine"]
		fx.puff(p, s, dust_col)
		var bc := blood_mine if mine else blood_foe
		fx.splash(p, p - (L["dir"] as Vector2) * 4.0, [bc, bc.darkened(0.3)], 5, 35.0)
		if mine:
			Sound.sfx("fall", -8.0, 0.08, 0.82)
			shake = maxf(shake, 0.8)
		else:
			Sound.sfx("fall", -13.0, 0.1, 1.08)
	render.landed.clear()
	for F in render.flung:
		var r := (int(F["i"]) * 13 + 5) % 10
		var tex: Texture2D = null
		if F["mine"]:
			tex = _gear_tex[0] if r < 6 else _gear_tex[1]
		elif r < 4:
			tex = _gear_tex[1 + r % 3]
		fx.debris(F["p"], F["dir"], tex, clampf(float(F["s"]), 0.8, 1.6))
	render.flung.clear()


## Blood spreading under a body, where it came to rest (knocked back from the blow).
func _pool_under(p: Vector2, from: Vector2, col: Color, r: float) -> void:
	if stains == null:
		return
	var d := (p - from).normalized() if (p - from).length_squared() > 0.01 else Vector2.ZERO
	stains.pool(p + d * 9.0, r * randf_range(0.9, 1.4), Color(col.r * 0.75, col.g * 0.55, col.b * 0.6).darkened(0.25))


## An enemy drops: flung away from the blow with a white flash, a splash of their blood, a skull and crossbones pops
## up (gold when the king or the retinue made the kill), a crunchy ting; the foes counter pops. The king's kills chain
## into a streak; elites and bosses burst bigger.
func _on_kill(ev: Dictionary, loud: bool) -> void:
	var p: Vector2 = ev["pos"]
	var from: Vector2 = ev.get("from", p)
	var i := int(ev.get("i", -1))
	if i >= 0 and render:
		render.set_fall(i, from)
	var tint: Color = ev.get("tint", Color.WHITE)
	var elite: bool = ev.get("elite", false)
	var is_boss: bool = ev.get("boss", false)
	fx.splash(p, from, [blood_foe, blood_foe.darkened(0.25), tint.darkened(0.15)], 34 if elite or is_boss else 18, 95.0)
	_pool_under(p, from, blood_foe, 12.0 if is_boss else (8.0 if elite else 6.0))
	var src := int(ev.get("src", -1))
	var ours := src == 0
	if src > 0 and src < sim.n and sim.squad[src] >= 0 and squads.has(sim.squad[src]):
		ours = int(squads[sim.squad[src]]["sid"]) == run.retinue_sid()
	fx.skull(p, UIKit.GOLD if ours else Color(1, 1, 1), 1.0 + (0.4 if elite else 0.0) + (0.8 if is_boss else 0.0))
	var pitch := 1.0
	if src == 0:
		streak = streak + 1 if streak_t > 0.0 else 1
		streak_t = 2.0
		pitch = 1.0 + 0.04 * mini(streak, 12)
		fx.number(p, "+1", UIKit.GOLD)
		hitstop = maxf(hitstop, 0.03)
		shake = maxf(shake, 1.5)
		if streak >= 3:
			fx.number(sim.pos[0] + Vector2(0, -10), "x%d" % streak, Color(1.0, 0.85, 0.3))
			Sound.sfx("streak", -6.0, 0.0, 1.0 + 0.06 * mini(streak, 12))
	if loud or src == 0:
		Sound.sfx("kill", -4.0 if src == 0 else -9.0, 0.05, pitch)
	_pop(foes_chip, UIKit.GOLD)
	if elite and not is_boss:
		fx.coins(p, 5)
		fx.number(p, "ELITE DOWN", UIKit.GOLD)
		hitstop = maxf(hitstop, 0.12)
		shake = maxf(shake, 5.0)
	if is_boss:
		_toast("%s is slain!" % boss_name, UIKit.GOLD)
		Sound.sfx("victory", -4.0)
		shake = maxf(shake, 8.0)
		fx.coins(p, 14)
		for k in 6:
			fx.skull(p + Vector2.from_angle(k * TAU / 6.0) * 22.0, UIKit.GOLD, 1.3)


## A quick scale pop and colour flash on a HUD chip (at most every 0.08 s, so a massacre doesn't jitter).
func _pop(chip: Control, col: Color) -> void:
	if chip == null or not chip.is_visible_in_tree():
		return
	var now := Time.get_ticks_msec()
	if now - int(chip.get_meta("pop_t", 0)) < 80:
		return
	chip.set_meta("pop_t", now)
	chip.pivot_offset = chip.size / 2.0
	chip.scale = Vector2(1.18, 1.18)
	chip.modulate = col.lightened(0.3)
	var tw := create_tween().set_parallel()
	tw.tween_property(chip, "scale", Vector2.ONE, 0.18).set_trans(Tween.TRANS_QUAD)
	tw.tween_property(chip, "modulate", Color.WHITE, 0.25)


func _follow_cam(dt: float, battle: bool) -> void:
	if battle:
		_battle_cam(dt)
	if battle:
		# Z / C (or a middle-drag) turn the view around the fight; it stays where you leave it
		var turn := 0.0
		if Input.is_physical_key_pressed(KEY_Z):
			turn += 1.0
		if Input.is_physical_key_pressed(KEY_C):
			turn -= 1.0
		cam.yaw += turn * 1.1 * dt
	elif not _orbit_drag:
		cam.yaw = lerpf(cam.yaw, 0.0, minf(1.0, dt * 0.6))
	if not battle and state == "plan" and not _plan_goal.is_empty() and not _drag and not _orbit_drag:
		var gk := 1.0 - exp(-dt * 7.0)
		cam.target = cam.target.lerp(_plan_goal[0], gk)
		cam.dist = lerpf(cam.dist, float(_plan_goal[1]), gk)
		cam.pitch = lerpf(cam.pitch, float(_plan_goal[2]), gk)
		if cam.target.distance_to(_plan_goal[0]) < 0.01 and absf(cam.dist - float(_plan_goal[1])) < 0.01:
			_plan_goal = []
	if shake > 0.0:
		shake = maxf(0.0, shake - dt * 24.0)
	cam.shake = shake
	cam.apply()
	_place_overlay()
	if light and sim.alive[0] == 1:
		light.position = BattleCamera.to3d(sim.pos[0], 14.0)




## Battalions to label: in battle the sim's companies (both sides) plus the retinue; while planning, your squads.
## Each {key, team, ids, per, mhp (the battalion's full HP), cat, sid}.
func _battalions() -> Array:
	var out: Array = []
	var by_sq := {}
	for i in range(1, sim.n):
		if sim.team[i] == 0 and sim.squad[i] >= 0:
			if not by_sq.has(sim.squad[i]):
				by_sq[sim.squad[i]] = []
			by_sq[sim.squad[i]].append(i)
	for si in by_sq:
		var S: Dictionary = squads.get(si, {})
		if S.is_empty():
			continue
		var ids: Array = by_sq[si]
		var mhp := 0.0
		for i in ids:
			mhp += sim.mhp[i]
		out.append({"key": "s%d" % si, "team": 0, "ids": ids, "per": float(S["per"]), "mhp": mhp,
			"cat": DeckCards.cat(db, S["card"]), "sid": int(S["sid"])})
	if state != "plan":
		for k in sim.comps.size():
			var C: Dictionary = sim.comps[k]
			if int(C["team"]) != 1:
				continue
			var ids2: Array = C["ids"]
			if ids2.is_empty():
				continue
			var mhp2 := 0.0
			for i in ids2:
				mhp2 += sim.mhp[i]
			var info: Dictionary = comp_meta.get(k, {})
			out.append({"key": "e%d" % k, "team": 1, "ids": ids2, "per": float(info.get("per", 1.0)), "mhp": mhp2,
				"cat": DeckCards.cat(db, info["card"]) if info.has("card") else ""})
	return out


## A company badge, centred on (0, 0) (its bottom edge on y = 0): [category icon | troops] on the company's colour; a
## gold rim for the retinue, red for the enemy. `name` (the hovered or selected company) adds a name tab above it.
## Returns the badge's width (before scaling).
func _badge_w(f: Font, txt: String) -> float:
	return f.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x + 14.0


func _badge(f: Font, txt: String, cat: String, mine: bool, is_ret: bool, name := "", sel := false) -> void:
	var col := cat_col(cat)
	var w := _badge_w(f, txt)
	var r := Rect2(Vector2(-w / 2.0, -11.0), Vector2(w, 11.0))
	var rim := UIKit.GOLD if is_ret or sel else (col.lightened(0.25) if mine else Color(1.0, 0.35, 0.3))
	if sel:
		# the selected company: a pointer down to its men
		top_layer.draw_colored_polygon(PackedVector2Array([Vector2(-4, 0), Vector2(4, 0), Vector2(0, 5)]), PLOT_INK)
		top_layer.draw_colored_polygon(PackedVector2Array([Vector2(-2.5, 0), Vector2(2.5, 0), Vector2(0, 3.5)]), rim)
	top_layer.draw_rect(r.grow(1.0), Color(PLOT_INK, 0.85))
	top_layer.draw_rect(r, Color(col.darkened(0.62), 0.95) if mine else Color(0.22, 0.04, 0.05, 0.95))
	top_layer.draw_rect(Rect2(r.position, Vector2(r.size.x, 1.0)), Color(rim, 0.9))
	top_layer.draw_rect(r, rim, false, 1.0)
	if cat != "":
		var ip := "res://assets/gen/ui/cat_%s.png" % cat
		if ResourceLoader.exists(ip):
			top_layer.draw_texture_rect(UIKit.tex(ip), Rect2(r.position + Vector2(2, 1.5), Vector2(8, 8)), false)
	top_layer.draw_string(f, Vector2(r.position.x + 11.0, r.position.y + 8.5), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 8,
		UIKit.GOLD if is_ret else Color(1, 1, 1))
	if name != "":
		var nw := f.get_string_size(name, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x + 8.0
		var nr := Rect2(Vector2(-nw / 2.0, r.position.y - 12.0), Vector2(nw, 10.0))
		top_layer.draw_rect(nr.grow(1.0), Color(PLOT_INK, 0.85))
		top_layer.draw_rect(nr, Color(0.07, 0.05, 0.1, 0.95))
		top_layer.draw_rect(Rect2(nr.position + Vector2(0, nr.size.y - 1.0), Vector2(nr.size.x, 1.0)), rim)
		top_layer.draw_string(f, nr.position + Vector2(4.0, 7.5), name, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(1, 0.96, 0.88))


const FP := "res://assets/gen/field/%s.png"
# per region: grass/reed tint, rock tint
const REGION_LOOK := {
	"greenmarch": [Color(0.55, 0.85, 0.45), Color(0.8, 0.85, 0.78)],
	"frostreach": [Color(0.8, 0.9, 0.95), Color(0.75, 0.82, 0.95)],
	"stormsteppe": [Color(1.0, 0.88, 0.5), Color(0.92, 0.85, 0.72)],
	"kiln": [Color(0.78, 0.6, 0.35), Color(0.95, 0.68, 0.55)],
	"drowned": [Color(0.55, 0.82, 0.72), Color(0.75, 0.82, 0.85)],
}


## Dress the battlefield (REPLACED-style: a war-torn stage under moody light). Zones:
## - hills and flanks: grass, reeds, rocks and boulders;
## - no-man's land: the mess of old battles (weapons in the ground, arrows, shields, helmets, skeletons, bones,
##   stakes, craters and scorch on the ground) and a few burning wrecks with smoke;
## - the enemy's rear: torn banners, campfires, barrels; your camp: crates, barrels, a cart, braziers;
## - your plots stay clear (short grass only), so the board reads.
## Fire lights flicker; embers rise and ash drifts over the field (not on Low effects).
func _dress_field() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = map.w * 7919 + map.h * 31 + run.wave
	var look: Array = REGION_LOOK.get(map.region, REGION_LOOK["greenmarch"])
	var gt: Color = look[0]
	var rt: Color = look[1]
	var mp := map.size_px()
	var bx0 := map.col_x(map.c_min) - map.colw * 0.6
	var bx1 := map.col_x(map.c_max) + map.colw * 0.6
	var by0 := map.field_px - 6.0
	var by1 := map.row_y(map.rows) + 10.0
	var px0 := play_rect.position.x * U
	var px1 := play_rect.end.x * U
	var nml := Rect2(Vector2(px0 + 10.0, map.enemy_front + 24.0), Vector2(px1 - px0 - 20.0, map.field_px - map.enemy_front - 40.0))
	var on_board := func(p: Vector2) -> bool: return p.x > bx0 and p.x < bx1 and p.y > by0 and p.y < by1
	var rnd_in := func(r: Rect2) -> Vector2: return r.position + Vector2(rng.randf() * r.size.x, rng.randf() * r.size.y)
	var whole := Rect2(Vector2(-400, -500), mp + Vector2(800, 900))
	# -- grass everywhere off the board (thicker on the flanks and hills), short tufts on the board
	var grass: Dictionary = {"grass_a": [], "grass_b": [], "grass_c": [], "grass_d": []}
	for k in 900:
		var p: Vector2 = rnd_in.call(whole)
		var kind: String = ["grass_a", "grass_b", "grass_d", "grass_c"][rng.randi() % 4]
		if on_board.call(p):
			if rng.randf() < 0.75:
				continue
			kind = "grass_c"
		grass[kind].append([p, rng.randf_range(0.55, 0.95), gt.lightened(0.1).darkened(rng.randf() * 0.15)])
	for kind in grass:
		_scatter(kind, grass[kind])
	if map.region in ["greenmarch", "drowned"]:
		var rd: Array = []
		for k in 60:
			var p2: Vector2 = rnd_in.call(whole)
			if not on_board.call(p2) and not nml.has_point(p2):
				rd.append([p2, rng.randf_range(0.9, 1.3), gt])
		_scatter("reeds", rd)
	# -- rocks: small ones scattered, big ones and boulders on the flanks and hills
	var rocks: Dictionary = {"rock_s": [], "rock_m": [], "rock_l": [], "boulder": []}
	for k in 260:
		var p3: Vector2 = rnd_in.call(whole)
		if on_board.call(p3):
			continue
		var inside := p3.x > px0 and p3.x < px1 and p3.y > 0 and p3.y < play_rect.end.y * U
		var kind3: String = ["rock_s", "rock_s", "rock_m"][rng.randi() % 3] if inside else ["rock_m", "rock_l", "boulder", "rock_l"][rng.randi() % 4]
		rocks[kind3].append([p3, rng.randf_range(0.8, 1.3), rt.darkened(rng.randf() * 0.3)])
	for kind3 in rocks:
		_scatter(kind3, rocks[kind3])
	# -- no-man's land: the mess of old battles
	var mess: Dictionary = {"sword_stuck": [], "spear_stuck": [], "arrows": [], "helmet": [], "bones": [], "stakes": []}
	var lying: Dictionary = {"skeleton": [], "shield_down": []}
	var nm_area := nml.size.x * nml.size.y / 10000.0
	for k in int(nm_area * 2.2):
		var p4: Vector2 = rnd_in.call(nml)
		var r4 := rng.randf()
		if r4 < 0.62:
			var kind4: String = ["sword_stuck", "spear_stuck", "arrows", "arrows", "helmet", "bones"][rng.randi() % 6]
			mess[kind4].append([p4, rng.randf_range(0.9, 1.2), Color(0.95, 0.95, 0.95)])
		elif r4 < 0.92:
			lying[["skeleton", "shield_down"][rng.randi() % 2]].append([p4, 1.0, Color.WHITE])
		else:
			mess["stakes"].append([p4, 1.0, Color.WHITE])
	for kind4 in mess:
		_scatter(kind4, mess[kind4])
	for kind5 in lying:
		_scatter(kind5, lying[kind5], {"lie": true})
	# -- the enemy's rear: torn banners in their colours, barrels; your camp: crates, barrels, a cart
	var Fe: Dictionary = db.deck_f[wave_info["army"]]
	var fc: Array = Fe["colors"][0]
	var ban_c := Color8(int(fc[0]), int(fc[1]), int(fc[2])).lightened(0.2)
	var rear := Rect2(Vector2(px0, maxf(4.0, map.top_pad - 70.0)), Vector2(px1 - px0, 60.0))
	var banners: Array = []
	var supplies: Dictionary = {"barrel": [], "crate": [], "cart_wreck": [], "tent_ruin": []}
	for k in 14:
		banners.append([rnd_in.call(rear), rng.randf_range(0.9, 1.3), ban_c.darkened(rng.randf() * 0.3)])
	for k in 10:
		supplies[["barrel", "crate", "tent_ruin"][rng.randi() % 3]].append([rnd_in.call(rear), 1.0, Color.WHITE])
	var camp := Rect2(Vector2(map.col_x(map.c_min), map.march_y + 20.0), Vector2(map.col_x(map.c_max) - map.col_x(map.c_min), 50.0))
	for k in 12:
		supplies[["barrel", "crate", "crate", "barrel"][rng.randi() % 4]].append([rnd_in.call(camp), 1.0, Color.WHITE])
	supplies["cart_wreck"].append([camp.position + Vector2(-30, 20), 1.0, Color.WHITE])
	supplies["cart_wreck"].append([rnd_in.call(nml), 1.0, Color(0.8, 0.75, 0.7)])
	_scatter("banner_torn", banners)
	for kind6 in supplies:
		_scatter(kind6, supplies[kind6])
	# -- fire: campfires at the enemy's rear and yours, braziers along your line, a few wrecks burning in no-man's land
	var fires_big: Array = []
	var fires: Array = []
	for k in 3:
		fires_big.append([rnd_in.call(rear), 1.0, Color.WHITE])
	for k in 3:
		fires.append([rnd_in.call(nml), rng.randf_range(0.9, 1.2), Color.WHITE])
	fires_big.append([camp.get_center() + Vector2(rng.randf_range(-60, 60), 10), 1.0, Color.WHITE])
	var braziers: Array = []
	for lt in torches:
		var tp := Vector2((lt as OmniLight3D).position.x, (lt as OmniLight3D).position.z) * U
		braziers.append([tp, 1.0, Color.WHITE])
	_scatter("fire_big", fires_big, {"frames": 4, "fps": 8.0, "glow": 1.3, "shadow": false})
	_scatter("fire", fires, {"frames": 4, "fps": 9.0, "glow": 1.3, "shadow": false})
	_scatter("brazier", braziers, {"frames": 4, "fps": 8.0, "glow": 1.0})
	fire_lights.clear()
	if UIKit.lights_on():
		for f in fires_big + fires:
			if fire_lights.size() >= 4:
				break
			var fl := OmniLight3D.new()
			fl.light_color = Color(1.0, 0.6, 0.3)
			fl.omni_range = 8.0
			fl.position = BattleCamera.to3d(f[0], 18.0)
			fl.position.y += hill_h(fl.position.x, fl.position.z)
			props3d.add_child(fl)
			fire_lights.append(fl)
		_particles(fires_big + fires, nml)
	# -- the ground remembers: craters, scorch under the fires, mud tracks (painted into the terrain)
	var decals: Array = []
	for k in int(nm_area * 0.5) + 2:
		decals.append(["decal_crater", rnd_in.call(nml), rng.randf_range(0.8, 1.4)])
	for f in fires_big + fires:
		decals.append(["decal_scorch", f[0], rng.randf_range(0.9, 1.3)])
	for k in 4:
		decals.append(["decal_mud", rnd_in.call(Rect2(Vector2(px0, map.field_px - 40.0), Vector2(px1 - px0, map.march_y - map.field_px + 80.0))), 1.0])
	for dc in decals:
		var spr := Sprite2D.new()
		spr.texture = UIKit.tex(FP % dc[0])
		spr.position = dc[1]
		spr.rotation = rng.randf() * TAU if dc[0] != "decal_mud" else rng.randf_range(-0.3, 0.3)
		spr.scale = Vector2.ONE * float(dc[2])
		spr.modulate.a = 0.85
		terrain.add_child(spr)


## One MultiMesh of billboards for a prop: items are [sim pos, scale, tint]; opts: frames, fps (animated), glow,
## lie (laid flat on the ground), shadow (default on, with lights).
func _scatter(name: String, items: Array, opts := {}) -> void:
	if items.is_empty():
		return
	var tex: Texture2D = UIKit.tex(FP % name)
	var frames := int(opts.get("frames", 1))
	var mm := UnitRender3D._make_mm(UnitRender3D.quad())
	mm.instance_count = items.size()
	var b := PackedFloat32Array()
	b.resize(items.size() * UnitRender3D.STRIDE)
	var w := float(tex.get_width()) / frames / U
	var h := float(tex.get_height()) / U
	var n := 0
	for it in items:
		var p: Vector2 = it[0]
		var sc: float = it[1]
		var col: Color = it[2]
		var x := p.x / U
		var z := p.y / U
		var o := n * UnitRender3D.STRIDE
		b[o] = w * sc
		b[o + 3] = x
		b[o + 5] = h * sc
		b[o + 7] = hill_h(x, z)
		b[o + 10] = 1.0
		b[o + 11] = z
		b[o + 12] = col.r
		b[o + 13] = col.g
		b[o + 14] = col.b
		b[o + 15] = 1.0
		b[o + 17] = 1.0 if (n * 7919 + int(p.x)) % 2 == 0 else -1.0
		b[o + 19] = 10.0 if opts.get("lie", false) else 0.0
		n += 1
	mm.buffer = b
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	var mat := UnitRender3D.billboard_material(tex, frames)
	mat.set_shader_parameter("anim_fps", float(opts.get("fps", 0.0)))
	mat.set_shader_parameter("glow", float(opts.get("glow", 0.0)))
	mi.material_override = mat
	var shadow: bool = opts.get("shadow", true) and not opts.get("lie", false) and UIKit.lights_on()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	props3d.add_child(mi)


## Smoke rising from the fires, embers spiralling up, and ash drifting across the field.
func _particles(fires: Array, nml: Rect2) -> void:
	var smoke_mat := StandardMaterial3D.new()
	smoke_mat.albedo_texture = UIKit.tex(FP % "smoke")
	smoke_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	smoke_mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	smoke_mat.vertex_color_use_as_albedo = true
	smoke_mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	smoke_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var ember_mat := StandardMaterial3D.new()
	ember_mat.albedo_texture = UIKit.tex(FP % "ember")
	ember_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ember_mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	ember_mat.vertex_color_use_as_albedo = true
	ember_mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	ember_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var fade := Gradient.new()
	fade.set_color(0, Color(0.35, 0.33, 0.32, 0.0))
	fade.add_point(0.15, Color(0.4, 0.38, 0.36, 0.55))
	fade.set_color(fade.get_point_count() - 1, Color(0.6, 0.6, 0.62, 0.0))
	var hot := Gradient.new()
	hot.set_color(0, Color(1, 0.9, 0.5, 1))
	hot.set_color(1, Color(1, 0.3, 0.1, 0))
	for f in fires:
		var pos := BattleCamera.to3d(f[0])
		pos.y = hill_h(pos.x, pos.z) + 0.8
		var sm := CPUParticles3D.new()
		var q := QuadMesh.new()
		q.size = Vector2(1.6, 1.6)
		q.material = smoke_mat
		sm.mesh = q
		sm.amount = 10
		sm.lifetime = 5.0
		sm.preprocess = 5.0
		sm.direction = Vector3(0.25, 1, 0)
		sm.spread = 12.0
		sm.gravity = Vector3(0.15, 0.35, 0)
		sm.initial_velocity_min = 0.5
		sm.initial_velocity_max = 0.9
		sm.scale_amount_min = 0.6
		sm.scale_amount_max = 1.0
		var grow := Curve.new()
		grow.add_point(Vector2(0, 0.5))
		grow.add_point(Vector2(1, 2.6))
		sm.scale_amount_curve = grow
		sm.color_ramp = fade
		sm.position = pos
		props3d.add_child(sm)
		var em := CPUParticles3D.new()
		var q2 := QuadMesh.new()
		q2.size = Vector2(0.2, 0.2)
		q2.material = ember_mat
		em.mesh = q2
		em.amount = 14
		em.lifetime = 2.4
		em.preprocess = 2.4
		em.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
		em.emission_sphere_radius = 0.4
		em.direction = Vector3(0, 1, 0)
		em.spread = 30.0
		em.gravity = Vector3(0.2, 0.7, 0)
		em.initial_velocity_min = 0.6
		em.initial_velocity_max = 1.6
		em.color_ramp = hot
		em.position = pos
		props3d.add_child(em)
	# ash and dust drifting over the field
	var ash := CPUParticles3D.new()
	var q3 := QuadMesh.new()
	q3.size = Vector2(0.12, 0.12)
	var ash_mat := StandardMaterial3D.new()
	ash_mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	ash_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ash_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ash_mat.vertex_color_use_as_albedo = true
	q3.material = ash_mat
	ash.mesh = q3
	ash.amount = 90
	ash.lifetime = 10.0
	ash.preprocess = 10.0
	ash.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	var ext := Vector3(play_rect.size.x / 2.0, 3.0, play_rect.size.y / 2.0)
	ash.emission_box_extents = ext
	ash.position = Vector3(play_rect.get_center().x, 3.5, play_rect.get_center().y)
	ash.direction = Vector3(1, -0.1, 0.2)
	ash.spread = 25.0
	ash.gravity = Vector3(0.12, -0.05, 0)
	ash.initial_velocity_min = 0.1
	ash.initial_velocity_max = 0.35
	var ag := Gradient.new()
	ag.set_color(0, Color(0.85, 0.82, 0.78, 0.0))
	ag.add_point(0.2, Color(0.85, 0.82, 0.78, 0.6))
	ag.set_color(ag.get_point_count() - 1, Color(0.85, 0.82, 0.78, 0.0))
	ash.color_ramp = ag
	props3d.add_child(ash)


## The far distance: layers of ridges behind the enemy's hills and along both flanks (fewer on Low effects).
func _build_backdrop(sz: Vector2) -> void:
	var sh: Shader = load("res://shaders/ridge.gdshader")
	ridges.clear()
	var layers := [
		# [distance past the map edge, height, base, roughness, wooded, colour, snow, aerial, mist, peak width]
		[30.0, 12.0, 0.5, 0.25, 1.0, Color(0.13, 0.17, 0.13), 0.0, 0.0, 0.3, 60.0],
		[70.0, 40.0, 0.5, 0.4, 0.0, Color(0.25, 0.26, 0.32), 0.35, 0.08, 0.35, 90.0],
		[125.0, 84.0, 0.52, 0.46, 0.0, Color(0.34, 0.36, 0.48), 0.8, 0.22, 0.35, 150.0],
	]
	if not UIKit.lights_on():
		layers = layers.slice(0, 2)
	var cx := sz.x / 2.0
	for k in layers.size():
		var L: Array = layers[k]
		var d: float = L[0]
		var h: float = L[1]
		var w: float = sz.x + d * 3.0
		# behind the enemy (north) and along both flanks (west, east)
		for side in 3:
			var mi := MeshInstance3D.new()
			var qm := QuadMesh.new()
			var span: float = w if side == 0 else sz.y + d * 2.0
			qm.size = Vector2(span, h)
			mi.mesh = qm
			var mat := ShaderMaterial.new()
			mat.shader = sh
			mat.set_shader_parameter("col", L[5])
			mat.set_shader_parameter("seed", float(k * 3 + side) * 1.7 + float(map.w))
			mat.set_shader_parameter("base", L[2])
			mat.set_shader_parameter("rough", L[3])
			mat.set_shader_parameter("trees", L[4])
			mat.set_shader_parameter("snow", L[6])
			mat.set_shader_parameter("aerial", L[7])
			mat.set_shader_parameter("mist", L[8])
			mat.set_shader_parameter("peak_w", L[9])
			var dens: float = 6.0 if k == 0 else 3.0  # pixels per world unit: crisp up close, coarser far off
			mat.set_shader_parameter("px", Vector2(span * dens, h * dens))
			mi.material_override = mat
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var y := h / 2.0 + 1.0 - (h * 0.12 if k > 0 else 0.0)
			match side:
				0:
					mi.position = Vector3(cx, y, -d)
				1:
					mi.position = Vector3(-d, y, sz.y / 2.0)
					mi.rotation.y = PI / 2.0
				2:
					mi.position = Vector3(sz.x + d, y, sz.y / 2.0)
					mi.rotation.y = -PI / 2.0
			props3d.add_child(mi)
			ridges.append([mat, L[5], mi.transform.basis.x])


## A weak device keeps the 3D look but drops the costly parts: first sun shadows and glow, then (still slow) it renders
## the 3D at a lower resolution, a step at a time.
var _res_drop := 1.0  # extra render scale from the performance guard (1 = full resolution)


func _perf_guard(delta: float) -> void:
	if fixed_dt > 0.0 or _res_drop >= 2.0:
		return
	_slow_t = _slow_t + delta if Engine.get_frames_per_second() < 35 else maxf(0.0, _slow_t - delta)
	if _slow_t <= 4.0:
		return
	_slow_t = 0.0
	if sun.shadow_enabled:
		sun.shadow_enabled = false
		env.environment.glow_enabled = false
		Engine.set_meta("deck_3d_light", true)
	else:
		_res_drop = minf(2.0, _res_drop + 0.5)
		_fit_world_vp()


## Size the 3D viewport: full resolution (the pixel textures are sampled with pixel-art anti-aliasing, so they stay
## crisp and steady as the camera moves); coarser on Low effects or a struggling device. The camera maps between those
## pixels and the UI's (logical) coordinates.
func _fit_world_vp() -> void:
	var L := get_viewport().get_visible_rect().size
	var phys := Vector2(get_viewport().size)
	if phys.x <= 0.0 or L.x <= 0.0:
		return
	# planning looks at the whole board from afar: full resolution keeps the plots and arrows clean; the fight is close
	# up, where chunky pixels read as the HD-2D look
	var chunky := state != "plan"
	# full resolution (the textures sample with pixel-art anti-aliasing, so pixels stay crisp without crawling as the
	# camera moves); Low effects renders the fight a little coarser for speed
	pixel = ((1.0 if UIKit.lights_on() else 1.5) if chunky else 1.0) * _res_drop
	var S := Vector2i(maxi(16, int(ceil(phys.x / pixel))), maxi(16, int(ceil(phys.y / pixel))))
	world_vp.size = S
	cam.view_scale = L / Vector2(S)
	# whole-pixel scales stay hard-edged; in-between ones are smoothed rather than drawn with uneven pixels
	world_rect.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if is_zero_approx(fmod(pixel, 1.0)) else CanvasItem.TEXTURE_FILTER_LINEAR


## The fight's camera: frames between the king and where the fighting is (keeping him in shot), eased with smooth
## damping; plays short beats (the boss entrance, a flank landing, the last few, the end); the player can pan away
## (it drifts back after a while, or Recentre / F) and zoom on top.
func _battle_cam(dt: float) -> void:
	_act_t -= dt
	if _act_t <= 0.0:
		_act_t = 0.3
		_act_pt = _action_point()
	var kp := BattleCamera.to3d(sim.pos[0])
	var want := kp
	if not king_dead:
		want = kp.lerp(_act_pt, 0.42)
		var off := want - kp
		if off.length() > 7.0:
			want = kp + off.normalized() * 7.0
	var n_alive := 0
	var foes := 0
	for i in range(1, sim.n):
		if sim.alive[i] == 1:
			n_alive += 1
			if sim.team[i] == 1:
				foes += 1
	var base := lerpf(17.0, 27.0, clampf(n_alive / 160.0, 0.0, 1.0))
	if foes > 0 and foes <= 5:
		base *= 0.78  # the last few: push in
	var dmul := 1.0
	var pitch_goal := BATTLE_PITCH
	if not _beat.is_empty():
		_beat["t"] = float(_beat["t"]) + dt
		var u := clampf(float(_beat["t"]) / float(_beat["dur"]), 0.0, 1.0)
		var env := sin(u * PI) if u < 1.0 else 0.0
		env = minf(1.0, env * 1.6)
		want = want.lerp(_beat["pos"], float(_beat["w"]) * env)
		dmul = lerpf(1.0, float(_beat["dist"]), env)
		pitch_goal = lerpf(BATTLE_PITCH, float(_beat.get("pitch", BATTLE_PITCH)), env)
		if u >= 1.0:
			_beat = {}
	if end_t >= 0.0 and not king_dead:
		cam.yaw += dt * 0.35  # the end of the wave: a slow turn round the field
		dmul *= 0.85
	free_t += dt
	if free_t > 6.0:
		free_off = free_off.lerp(Vector3.ZERO, 1.0 - exp(-dt * 1.5))
	want += free_off
	if recentre_btn:
		recentre_btn.visible = free_off.length() > 1.0
	battle_dist = base * zoom_mul * dmul
	var r := _damp3(cam.target, want, _vel_t, 0.35, dt)
	cam.target = r[0]
	_vel_t = r[1]
	var rd := _damp(cam.dist, battle_dist, _vel_d, 0.6, dt)
	cam.dist = rd[0]
	_vel_d = rd[1]
	cam.pitch = lerpf(cam.pitch, pitch_goal, 1.0 - exp(-dt * 3.0))


## A quadratic curve from a to c that passes through b halfway (u = 0.5): for the wave's opening camera move.
static func _thru(a: Variant, b: Variant, c: Variant, u: float) -> Variant:
	var ctl: Variant = b * 2.0 - (a + c) * 0.5
	var v := 1.0 - u
	return a * (v * v) + ctl * (2.0 * v * u) + c * (u * u)


## Where the fighting is: the middle of every unit swinging or being hit right now (the king if nothing is).
func _action_point() -> Vector3:
	var c := Vector2.ZERO
	var n := 0
	for i in range(1, sim.n):
		if sim.alive[i] == 1 and (sim.atk[i] > 0.0 or sim.hurt[i] > 0.0):
			c += sim.pos[i]
			n += 1
	if n < 3:
		return BattleCamera.to3d(sim.pos[0])
	return BattleCamera.to3d(c / n)


## A short camera beat: lean toward pos (weight w), zoom by dist, over dur seconds (rising then falling).
func cam_beat(pos: Vector2, dur: float, w: float, dist: float, pitch := -1.0) -> void:
	if not _beat.is_empty() and float(_beat.get("prio", 0.0)) >= w:
		return
	_beat = {"pos": BattleCamera.to3d(pos), "t": 0.0, "dur": dur, "w": w, "dist": dist, "prio": w,
		"pitch": pitch if pitch > 0.0 else BATTLE_PITCH}


func recentre() -> void:
	free_off = Vector3.ZERO
	free_t = 0.0


## Smooth damping (critically damped spring): eases in and out, never overshoots, frame-rate independent.
static func _damp(cur: float, goal: float, vel: float, smooth: float, dt: float) -> Array:
	var omega := 2.0 / maxf(0.0001, smooth)
	var x := omega * dt
	var e := 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
	var change := cur - goal
	var temp := (vel + omega * change) * dt
	return [goal + (change + temp) * e, (vel - omega * temp) * e]


static func _damp3(cur: Vector3, goal: Vector3, vel: Vector3, smooth: float, dt: float) -> Array:
	var omega := 2.0 / maxf(0.0001, smooth)
	var x := omega * dt
	var e := 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
	var change := cur - goal
	var temp := (vel + omega * change) * dt
	return [goal + (change + temp) * e, (vel - omega * temp) * e]


## The overlay draws in world-sized pixels: scale it by how big a sim px is on screen around the camera's target.
func _place_overlay() -> void:
	ov_k = cam.px_per_sim(Vector2(cam.target.x, cam.target.z) * U)
	over.scale = Vector2(ov_k, ov_k)
	# squad banners are labels: keep them readable but small, whatever the zoom
	top_layer.set_meta("bk", clampf(1.8 / ov_k, 0.38, 1.0))
	top_layer.queue_redraw()


func _atmos(dt: float) -> void:
	if atmos:
		var tod: String = get_meta("tod", "day")
		atmos.update(Vector2(cam.target.x, cam.target.z) * U, 60.0 / maxf(4.0, cam.dist), {"day": 0.0, "dusk": 0.3, "night": 0.65}.get(tod, 0.0) * (0.4 if state == "plan" else 1.0), Color(1, 1, 1), dt)
	for k in torches.size():
		var base_e := {"day": 0.0, "dusk": 0.8, "night": 1.6}.get(str(get_meta("tod", "day")), 0.0) as float
		(torches[k] as OmniLight3D).light_energy = base_e * (0.85 + 0.15 * sin(Time.get_ticks_msec() / 160.0 + k * 1.7))
	var tod_k := {"day": 0.5, "dusk": 1.1, "night": 1.8}.get(str(get_meta("tod", "day")), 0.5) as float
	for k in fire_lights.size():
		var ms := Time.get_ticks_msec() / 1000.0
		(fire_lights[k] as OmniLight3D).light_energy = tod_k * (0.8 + 0.12 * sin(ms * 11.0 + k * 2.3) + 0.08 * sin(ms * 23.0 + k))


# ------------------------------------------------------------------ drawing: plots, banners, guides
## Company colours by category (plots, badges): one hue each, readable on any ground.
const CAT_COL := {
	"brawler": Color(0.93, 0.32, 0.27), "reach": Color(1.0, 0.6, 0.2), "ranged": Color(0.46, 0.86, 0.3),
	"support": Color(0.36, 0.7, 1.0), "economy": Color(0.98, 0.86, 0.3), "elite": Color(0.76, 0.46, 0.96),
}
const PLOT_INK := Color(0.04, 0.03, 0.06)        # the dark under-stroke round every plot
const PLOT_LIT := Color(1.0, 0.96, 0.84)          # the bright corners of a free plot
var focus_sid := -1  # the selected company (set by the planning screen): its route, name and plate stand out
var hover_sid := -1  # the company under the pointer


static func cat_col(cat: String) -> Color:
	return CAT_COL.get(cat, Color(0.8, 0.8, 0.8))


## A plot's rectangle snapped to whole ground texels (the live ground layer has one texel per sim px).
func prect(tile: Vector2i, inset: float) -> Rect2:
	var r := trect(tile, inset)
	return Rect2(r.position.round(), r.size.round())


## A one-texel frame (filled strips: crisp at one texel per px, unlike outlined rects).
func plot_frame(layer: CanvasItem, r: Rect2, col: Color, w := 1.0) -> void:
	layer.draw_rect(Rect2(r.position, Vector2(r.size.x, w)), col)
	layer.draw_rect(Rect2(Vector2(r.position.x, r.end.y - w), Vector2(r.size.x, w)), col)
	layer.draw_rect(Rect2(Vector2(r.position.x, r.position.y + w), Vector2(w, r.size.y - w * 2.0)), col)
	layer.draw_rect(Rect2(Vector2(r.end.x - w, r.position.y + w), Vector2(w, r.size.y - w * 2.0)), col)


## Corner brackets (an empty socket's mark, and the selection's).
func plot_corners(layer: CanvasItem, r: Rect2, col: Color, arm := 4.0, w := 1.0) -> void:
	for cx in [0, 1]:
		for cy in [0, 1]:
			var x := r.position.x if cx == 0 else r.end.x - w
			var y := r.position.y if cy == 0 else r.end.y - w
			var hx := r.position.x if cx == 0 else r.end.x - arm
			var vy := r.position.y if cy == 0 else r.end.y - arm
			layer.draw_rect(Rect2(Vector2(hx, y), Vector2(arm, w)), col)
			layer.draw_rect(Rect2(Vector2(x, vy), Vector2(w, arm)), col)


## The board's plots, drawn when the board or the army changes (not every frame). Every plot gets a dark under-stroke so
## the grid reads on any ground. Free plots are empty sockets: sunken, bright corner brackets and a faint "+".
## Occupied plots are raised plates in the company's category colour (bevelled, a dark seam between neighbours);
## the general's plot is a royal plate with a gold frame and a crown.
func _draw_plots() -> void:
	if map == null:
		return
	var L := plots_layer
	for tile in run.board.tiles():
		var t: Vector2i = tile
		var r := prect(t, 1.0)
		var sid := run.board.at(t)
		L.draw_rect(r.grow(1.0), Color(PLOT_INK, 0.55))  # the under-stroke (and the seam between neighbours)
		if t == run.board.king:
			var gold := Color(1.0, 0.84, 0.3)
			L.draw_rect(r, Color(0.16, 0.1, 0.3, 0.85))
			plot_frame(L, r, gold)
			plot_frame(L, r.grow(-1.0), Color(0.55, 0.38, 0.1))
			# a pixel crown in the plot's lower half (the general stands on its upper half)
			var c := Vector2(round(r.get_center().x), r.end.y - 6.0)
			L.draw_rect(Rect2(c + Vector2(-4, 1), Vector2(9, 2)), gold)
			for dx in [-4, 0, 4]:
				L.draw_rect(Rect2(c + Vector2(dx, -2), Vector2(1, 3)), gold)
			L.draw_rect(Rect2(c + Vector2(-2, -1), Vector2(1, 2)), gold)
			L.draw_rect(Rect2(c + Vector2(2, -1), Vector2(1, 2)), gold)
			continue
		if sid >= 0:
			var s := run.stack(sid)
			var col := cat_col(DeckCards.cat(db, s["card"])) if not s.is_empty() else Color(0.7, 0.7, 0.7)
			L.draw_rect(r, Color(col.darkened(0.35), 0.82))
			# the bevel: lit top and left, shaded bottom and right, a bright rim in the company's colour
			L.draw_rect(Rect2(r.position, Vector2(r.size.x, 1)), Color(col.lightened(0.55), 0.95))
			L.draw_rect(Rect2(r.position + Vector2(0, 1), Vector2(1, r.size.y - 1)), Color(col.lightened(0.35), 0.9))
			L.draw_rect(Rect2(Vector2(r.position.x + 1, r.end.y - 2), Vector2(r.size.x - 1, 2)), Color(col.darkened(0.7), 0.9))
			L.draw_rect(Rect2(Vector2(r.end.x - 1, r.position.y + 1), Vector2(1, r.size.y - 3)), Color(col.darkened(0.6), 0.9))
			plot_frame(L, r.grow(-1.0), Color(col, 0.55))
			if sid == run.retinue_sid():
				plot_frame(L, r, UIKit.GOLD)
			continue
		# a free plot: a sunken socket
		L.draw_rect(r, Color(0.02, 0.02, 0.05, 0.22))
		L.draw_rect(Rect2(r.position, Vector2(r.size.x, 1)), Color(0, 0, 0, 0.35))
		L.draw_rect(Rect2(r.position + Vector2(0, 1), Vector2(1, r.size.y - 1)), Color(0, 0, 0, 0.3))
		L.draw_rect(Rect2(Vector2(r.position.x + 1, r.end.y - 1), Vector2(r.size.x - 1, 1)), Color(1, 1, 1, 0.16))
		var ri := r.grow(-1.0)
		plot_corners(L, Rect2(ri.position + Vector2(1, 1), ri.size), Color(PLOT_INK, 0.8), 4.0)  # the corners' shadow
		plot_corners(L, ri, Color(PLOT_LIT, 0.92), 4.0)
		var cc := r.get_center().floor()
		L.draw_rect(Rect2(cc + Vector2(-2, 0), Vector2(5, 1)), Color(PLOT_LIT, 0.35))
		L.draw_rect(Rect2(cc + Vector2(0, -2), Vector2(1, 5)), Color(PLOT_LIT, 0.35))


func _draw_plan() -> void:
	if map == null:
		return
	if state == "plan":
		_draw_routes()
		if run.scouted:
			_draw_enemy_preview()
		else:
			_draw_fog()
		if wave_info.get("boss", "") == "lane" and wave_info.has("boss_lane"):
			var bx: int = wave_info["boss_lane"]
			var x := map.col_x(bx)
			plan_layer.draw_rect(Rect2(Vector2(x - map.colw * 1.0, map.top_pad * FLAT), Vector2(map.colw * 2.0, (map.march_y - map.top_pad) * FLAT)), Color(1, 0.15, 0.1, 0.18))
		if wave_info.get("boss", "") == "area":
			for a in wave_info.get("area", []):
				plan_layer.draw_rect(trect(Vector2i(int(a[0]), int(a[1])), 3.0), Color(1, 0.2, 0.15, 0.35))
		if draw_hook.is_valid():
			draw_hook.call(plan_layer)


func _draw_top() -> void:
	if sim == null:
		return
	var f := UIKit.font("bold")
	# while planning, a badge over each of your companies: its category colour and icon and its troops, sized to fit its
	# plot so a crowded board stays readable; the hovered and the selected company add their name and draw on top. Not
	# in the fight: there the badges hid the action (the strength bar at the top tells the story)
	var groups3: Array = _battalions() if state == "plan" else []
	var bk: float = top_layer.get_meta("bk", 1.0)
	var ret := run.retinue_sid()
	var items: Array = []  # [order, centre, troops, cat, is_ret, sid]
	for G3 in groups3:
		var cen := Vector2.ZERO
		var alive_n := 0
		for i in G3["ids"]:
			if sim.alive[i] == 1:
				cen += sim.pos[i]
				alive_n += 1
		if alive_n == 0:
			continue
		cen /= float(alive_n)
		var sid := int(G3.get("sid", -1))
		var lit := sid >= 0 and (sid == focus_sid or sid == hover_sid)
		items.append([cen.y + (100000.0 if lit else 0.0), cen, int(round(alive_n * float(G3["per"]))), str(G3.get("cat", "")), sid == ret, sid])
	items.sort_custom(func(a, b): return a[0] < b[0])  # back to front; the hovered and selected last
	for it in items:
		var cen: Vector2 = it[1]
		var sid: int = it[5]
		var lit: bool = sid == focus_sid or sid == hover_sid
		var dk := depth_k(cen)
		var txt := str(it[2])
		var sc := bk * dk
		var nm := ""
		if lit:
			var S := run.stack(sid)
			nm = DeckCards.title(db, S["card"]) if not S.is_empty() else ""
		else:
			# never wider than its plot, nor much taller than a row: a packed board reads as a tidy grid of badges
			var row_px := absf(gs(cen).y - gs(cen - Vector2(0, map.rowh)).y)
			sc = minf(sc, minf(map.colw * dk * 0.9 / _badge_w(f, txt), row_px / 10.0))
		top_layer.draw_set_transform(gs(cen) + Vector2(0, -18) * dk, 0.0, Vector2(sc, sc))
		_badge(f, txt, it[3], true, it[4], nm, sid == focus_sid)
		top_layer.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# the king's banner: his coat of arms on a pole behind him
	if sim.alive[0] == 1:
		var kp := gs(sim.pos[0])
		var K := KingLook.ensure(db, Game.p["bpa"])
		var bx := kp + Vector2(-9 * sim.face[0], -30)
		top_layer.draw_line(bx + Vector2(0, 2), bx + Vector2(0, 28), Color(0.35, 0.25, 0.15), 1.0)
		top_layer.draw_texture_rect(Heraldry.texture(db, K["arms"]), Rect2(bx + Vector2(1, 0), Vector2(8, 10)), false)
	# scouted, while planning: a plate over each enemy company (troops, full strength)
	if state == "plan" and run.scouted:
		for ci in enemy_comp_info:
			var pp: Vector2 = ci["post"]
			var et := str(int(ci["n"]))
			var dk2 := minf(bk, map.colw * 0.9 / _badge_w(f, et)) * depth_k(pp)
			top_layer.draw_set_transform(gs(pp) + Vector2(0, -18) * depth_k(pp), 0.0, Vector2(dk2, dk2))
			_badge(f, et, DeckCards.cat(db, ci["card"]), false, false)
			top_layer.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# unscouted: the fog's label floats over it
	if state == "plan" and not run.scouted and map:
		var txt := "FOG OF WAR: send a scout to see their army"
		var tw := f.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x
		var lp := gs(Vector2(map.size_px().x / 2.0, map.enemy_front - map.rowh)) - Vector2(tw / 2.0, 0)
		top_layer.draw_string_outline(f, lp, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, 4, Color(0, 0, 0, 0.8))
		top_layer.draw_string(f, lp, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(1, 0.95, 0.85))
	# boss lane telegraph during the battle
	if state != "plan" and boss >= 0 and sim.alive[boss] == 1 and wave_info.get("boss", "") == "lane":
		var bx := sim.pos[boss].x
		var y0 := sim.pos[boss].y
		top_layer.draw_colored_polygon(PackedVector2Array([gs(Vector2(bx - 14, y0)), gs(Vector2(bx + 14, y0)), gs(Vector2(bx + 14, map.march_y)), gs(Vector2(bx - 14, map.march_y))]), Color(1, 0.1, 0.05, 0.08))


# ------------------------------------------------------------------ input (the king)
func _gather_input() -> Dictionary:
	var mv := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		mv.x -= 1
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		mv.x += 1
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
		mv.y -= 1
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
		mv.y += 1
	if mv != Vector2.ZERO:
		mv = mv.normalized()
	if stick and stick.vector != Vector2.ZERO:
		mv = stick.vector
	mv = mv.rotated(-cam.yaw)  # "up" walks away from the camera, however the view is turned
	var aim := Vector2.ZERO
	var attack: bool = btn.has("attack") and btn["attack"].held
	var block: bool = btn.has("block") and btn["block"].held
	if touch_mode:
		var j := sim.nearest(sim.pos[0], float(db.act["general"]["autoaim"]), 1)
		if j >= 0:
			aim = (sim.pos[j] - sim.pos[0]).normalized()
	else:
		aim = ground_mouse() - sim.pos[0]
		if not _over_hud():
			attack = attack or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
			block = block or Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT)
	var dodge := _edge("space", Input.is_physical_key_pressed(KEY_SPACE)) or bool(_key_prev.get("dodge_btn", false))
	_key_prev["dodge_btn"] = false
	if _edge("q", Input.is_physical_key_pressed(KEY_Q)):
		gen.use_ability("relic1", _aim_point())
	if _edge("e", Input.is_physical_key_pressed(KEY_E)):
		gen.use_ability("relic2", _aim_point())
	var keys := [KEY_1, KEY_2, KEY_3, KEY_4]
	var cmds := ["rally", "charge", "hold", "retreat"]
	for k in 4:
		if _edge("c%d" % k, Input.is_physical_key_pressed(keys[k])):
			command(cmds[k])
	return {"move": mv, "aim": aim, "attack": attack, "block": block, "dodge": dodge}


## The scripted king for tests and bots: holds near the middle of the line, fights what comes close, falls back when hurt.
func _auto_input() -> Dictionary:
	var kp := sim.pos[0]
	# the autopilot king rides just behind his army's centre
	var home := Vector2(map.col_x((map.c_min + map.c_max) / 2.0), map.row_y(run.board.rows) + 8.0)
	var cen := Vector2.ZERO
	var nc := 0
	for i in range(1, sim.n):
		if sim.team[i] == 0 and sim.alive[i] == 1:
			cen += sim.pos[i]
			nc += 1
	if nc > 0:
		home = cen / nc + Vector2(0, 50.0)
	var mv := Vector2.ZERO
	var aim := Vector2.ZERO
	var tap := false
	if sim.hp[0] < sim.mhp[0] * 0.35:
		mv = (map.gate() - kp).limit_length(1.0)
	else:
		var j := sim.nearest(kp, 120.0, 1)
		if j >= 0 and sim.pos[j].distance_to(home) < 170.0:
			var d := sim.pos[j] - kp
			aim = d.normalized()
			if d.length() > 22.0:
				mv = d.normalized()
			tap = true
		elif kp.distance_to(home) > 10.0:
			mv = (home - kp).normalized()
	return {"move": mv, "aim": aim, "attack": false, "tap_attack": tap, "block": false, "dodge": false}


func _edge(key: String, down: bool) -> bool:
	var was: bool = _key_prev.get(key, false)
	_key_prev[key] = down
	return down and not was


func _over_hud() -> bool:
	var c := get_viewport().gui_get_hovered_control()
	return c != null and c.mouse_filter == Control.MOUSE_FILTER_STOP


func _aim_point() -> Vector2:
	if not touch_mode:
		return ground_mouse()
	var j := sim.nearest(sim.pos[0], 260.0, 1)
	return sim.pos[j] if j >= 0 else sim.pos[0] + gen.aim * 150.0


## Rally, Charge, Hold, Retreat: they only move the retinue. The other squads keep their plots.
func command(c: String) -> void:
	if state != "battle":
		return
	if run.retinue_sid() < 0:
		_toast("You lead alone: pick a retinue squad while planning.", UIKit.DIM)
		return
	var p := _aim_point()
	if sim.command(c, p):
		var KC := KingLook.ensure(db, Game.p["bpa"])
		if c == "charge" or c == "rally":
			Sound.sfx("cry_%d" % int(KC.get("voice", 0)), -2.0, 0.0, float(KC.get("pitch", 1.0)))
		Sound.sfx("charge" if c == "charge" else "drum", -6.0)
		if c == "charge":
			fx.marker(p, 30.0, Color(1, 0.6, 0.2))
		UIKit.buzz(20)


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventScreenTouch and not touch_mode:
		touch_mode = true
		if stick:
			stick.visible = state == "battle"
	if state == "plan":
		_plan_cam_input(e)
		return
	if state != "battle":
		return
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_ESCAPE:
		menu_requested.emit()
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_F:
		recentre()
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_MIDDLE:
		_drag = e.pressed
	elif e is InputEventMouseMotion and _drag:
		_free_pan(e.position - e.relative, e.position)
	elif e is InputEventScreenTouch:
		if e.pressed:
			_touches[e.index] = e.position
		else:
			_touches.erase(e.index)
		_pinch0 = 0.0
	elif e is InputEventScreenDrag and _touches.has(e.index):
		var prev: Vector2 = _touches[e.index]
		_touches[e.index] = e.position
		if _touches.size() == 2:
			var ps: Array = _touches.values()
			var d: float = (ps[0] as Vector2).distance_to(ps[1])
			if _pinch0 > 0.0:
				zoom_mul = clampf(zoom_mul * _pinch0 / maxf(1.0, d), 0.55, 1.6)
			_pinch0 = d
			_free_pan(prev, e.position, 0.5)
	if e is InputEventMouseButton and e.pressed:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP:
			zoom_mul = clampf(zoom_mul / 1.1, 0.55, 1.6)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			zoom_mul = clampf(zoom_mul * 1.1, 0.55, 1.6)


## Planning view: wheel zooms toward the cursor, middle-drag pans, right-drag (or Q/E) turns the view around the field;
## two fingers pan, pinch and twist. WASD/arrows pan (in plan_pan).
func _plan_cam_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		if e.pressed and e.button_index == MOUSE_BUTTON_WHEEL_UP:
			_zoom_at(1.12, e.position)
		elif e.pressed and e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_zoom_at(1.0 / 1.12, e.position)
		elif e.button_index == MOUSE_BUTTON_MIDDLE:
			_drag = e.pressed
		elif e.button_index == MOUSE_BUTTON_RIGHT:
			_orbit_drag = e.pressed
	elif e is InputEventMouseMotion and _drag:
		_pan_screen(e.position - e.relative, e.position)
	elif e is InputEventMouseMotion and _orbit_drag:
		cam.yaw -= e.relative.x * 0.006
		cam.apply()
	elif e is InputEventMagnifyGesture:
		_zoom_at(e.factor, e.position)
	elif e is InputEventPanGesture:
		_pan_screen(e.position, e.position - e.delta * 8.0)
	elif e is InputEventScreenTouch:
		if e.pressed:
			_touches[e.index] = e.position
		else:
			_touches.erase(e.index)
		_pinch0 = 0.0
		_orbit_drag = _touches.size() >= 2
	elif e is InputEventScreenDrag and _touches.has(e.index):
		var prev: Vector2 = _touches[e.index]
		_touches[e.index] = e.position
		if _touches.size() == 2:
			var ps: Array = _touches.values()
			var a: Vector2 = ps[0]
			var b2: Vector2 = ps[1]
			var d: float = a.distance_to(b2)
			var ang := (b2 - a).angle()
			if _pinch0 > 0.0:
				_zoom_at(d / _pinch0, (a + b2) / 2.0)
				cam.yaw -= wrapf(ang - float(get_meta("twist", ang)), -PI, PI)
			_pinch0 = d
			set_meta("twist", ang)
			_pan_screen(prev, e.position, 0.5)
			get_viewport().set_input_as_handled()


## In battle: drag the view away from the fight (it drifts back after a few seconds; Recentre or F snaps back).
func _free_pan(a: Vector2, b: Vector2, factor := 1.0) -> void:
	var d := (cam.ground_at(a) - cam.ground_at(b)) * factor / U
	free_off += Vector3(d.x, 0.0, d.y)
	free_off = free_off.limit_length(30.0)
	free_t = 0.0


## Drag the ground under the cursor from screen point a to b (factor < 1 for two-finger drags, each finger half).
func _pan_screen(a: Vector2, b: Vector2, factor := 1.0) -> void:
	_plan_goal = []
	var ga := cam.ground_at(a)
	var gb := cam.ground_at(b)
	var d := (ga - gb) * factor / U
	cam.target += Vector3(d.x, 0.0, d.y)
	_clamp_target()
	cam.apply()


## Zoom toward a screen point: the ground under it stays put.
func _zoom_at(f: float, screen_p: Vector2) -> void:
	_plan_goal = []
	var before := cam.ground_at(screen_p)
	cam.dist = clampf(cam.dist / f, 6.0, 140.0)
	cam.apply()
	var after := cam.ground_at(screen_p)
	var d := (before - after) / U
	cam.target += Vector3(d.x, 0.0, d.y)
	_clamp_target()
	cam.apply()


func _clamp_target() -> void:
	var mp := map.size_px() / U
	cam.target.x = clampf(cam.target.x, 0.0, mp.x)
	cam.target.z = clampf(cam.target.z, 0.0, mp.y)


func plan_pan(dt: float) -> void:
	var mv := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		mv.x -= 1
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		mv.x += 1
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
		mv.y -= 1
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
		mv.y += 1
	var turn := 0.0
	if Input.is_physical_key_pressed(KEY_Q):
		turn += 1.0
	if Input.is_physical_key_pressed(KEY_E):
		turn -= 1.0
	_orbit_drag = _orbit_drag or turn != 0.0
	if turn != 0.0:
		cam.yaw += turn * 1.2 * dt
	elif not Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) and _touches.size() < 2:
		_orbit_drag = false
	if mv != Vector2.ZERO:
		var m := mv.rotated(-cam.yaw) * 26.0 * dt * cam.dist / 30.0
		cam.target += Vector3(m.x, 0.0, m.y)
		_clamp_target()


# ------------------------------------------------------------------ the battle HUD
func _build_hud() -> void:
	hud = CanvasLayer.new()
	hud.layer = 12
	hud.visible = false
	add_child(hud)
	hud_root = Control.new()
	hud_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(hud_root)
	# a red edge when the king is badly hurt
	vignette = TextureRect.new()
	var gt := GradientTexture2D.new()
	var gr := Gradient.new()
	gr.set_color(0, Color(0.8, 0.0, 0.0, 0.0))
	gr.set_color(1, Color(0.7, 0.0, 0.0, 0.75))
	gr.add_point(0.55, Color(0.8, 0.0, 0.0, 0.0))
	gt.gradient = gr
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5)
	gt.fill_to = Vector2(1.0, 0.5)
	vignette.texture = gt
	vignette.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vignette.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	vignette.stretch_mode = TextureRect.STRETCH_SCALE
	vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vignette.modulate.a = 0.0
	hud_root.add_child(vignette)
	# top left: the king
	var kp := UIKit.framed("dark", 10)
	king_plate = kp
	kp.position = Vector2(8, 8)
	kp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(kp)
	var kv := VBoxContainer.new()
	kv.add_theme_constant_override("separation", 3)
	kv.mouse_filter = Control.MOUSE_FILTER_IGNORE
	kp.add_child(kv)
	var kh := HBoxContainer.new()
	kh.mouse_filter = Control.MOUSE_FILTER_IGNORE
	kv.add_child(kh)
	var crown := UIKit.tex_rect(UIKit.icon("crown"), 2.0)
	crown.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	kh.add_child(crown)
	king_lbl = UIKit.label(KingLook.full_name(KingLook.ensure(db, Game.p["bpa"])).to_upper(), 20, UIKit.GOLD)
	king_lbl.add_theme_font_override("font", UIKit.font("title"))
	kh.add_child(king_lbl)
	king_bar = UIKit.bar("red", 18)
	king_bar.custom_minimum_size.x = 250
	kv.add_child(king_bar)
	ret_lbl = UIKit.label("", 13, UIKit.INK)
	kv.add_child(ret_lbl)
	# top centre: the wave
	var tc := VBoxContainer.new()
	tc.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	tc.position = Vector2(-230, 8)
	tc.custom_minimum_size = Vector2(460, 0)
	tc.add_theme_constant_override("separation", 6)
	tc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(tc)
	var wp := UIKit.framed("dark", 8)
	wp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	wp.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	tc.add_child(wp)
	var wh := HBoxContainer.new()
	wh.add_theme_constant_override("separation", 8)
	wh.mouse_filter = Control.MOUSE_FILTER_IGNORE
	wp.add_child(wh)
	wave_lbl = UIKit.label("", 22, UIKit.GOLD)
	wave_lbl.add_theme_font_override("font", UIKit.font("title"))
	wh.add_child(wave_lbl)
	# the troop counters live on the ends of the tug of war now (kept, hidden, for their pop animations' callers)
	camp_chip = UIKit.chip("crown", "", 15, Color(0.6, 1.0, 0.6))
	camp_chip.visible = false
	wh.add_child(camp_chip)
	foes_chip = UIKit.chip("skull", "", 15, Color(1.0, 0.65, 0.6))
	foes_chip.visible = false
	wh.add_child(foes_chip)
	flank_chip = UIKit.chip("charge", "", 13, UIKit.GOLD)
	wh.add_child(flank_chip)
	# the tug of war: one wide bar the two armies push across
	tug = BattleTug.new()
	tug.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	tug.custom_minimum_size = Vector2(500, 46)
	tc.add_child(tug)
	boss_box = VBoxContainer.new()
	boss_box.visible = false
	boss_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tc.add_child(boss_box)
	boss_lbl = UIKit.label("", 16, Color(1, 0.6, 0.55), HORIZONTAL_ALIGNMENT_CENTER)
	boss_box.add_child(boss_lbl)
	boss_bar = UIKit.bar("violet", 14)
	boss_bar.custom_minimum_size.x = 440
	boss_box.add_child(boss_bar)
	toast_box = VBoxContainer.new()
	toast_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tc.add_child(toast_box)
	# top right: pause
	var pb := UIKit.button("II", func(): menu_requested.emit(), 18, Vector2(48, 44))
	recentre_btn = UIKit.button("Recentre (F)", recentre, 15, Vector2(130, 44))
	recentre_btn.name = "Recentre"
	recentre_btn.visible = false
	pb.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	pb.position = Vector2(-60, 10)
	hud_root.add_child(pb)
	recentre_btn.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	recentre_btn.position = Vector2(-200, 10)
	hud_root.add_child(recentre_btn)
	# the intro banner
	var bc := CenterContainer.new()
	bc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(bc)
	banner = PanelContainer.new()
	banner.visible = false
	banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	banner.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	bc.add_child(banner)
	# bottom: stick, combat and retinue buttons
	var bl := Control.new()
	bl.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	bl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(bl)
	stick = Joystick.new()
	bl.add_child(stick)
	stick.position = Vector2(16, -stick.size.y - 8)
	stick.visible = touch_mode
	var br := Control.new()
	br.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	br.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(br)
	var add_btn := func(id: String, icon_name: String, lbl: String, key: String, r: float, at: Vector2) -> TouchButton:
		var tb := TouchButton.new().setup(icon_name, lbl, key, r)
		tb.position = at - Vector2(r, r)
		br.add_child(tb)
		btn[id] = tb
		return tb
	add_btn.call("attack", "attack", "", "LMB", 52.0, Vector2(-78, -82))
	add_btn.call("block", "block", "Block", "RMB", 34.0, Vector2(-182, -46))
	add_btn.call("dodge", "dodge", "Dodge", "Spc", 34.0, Vector2(-70, -186))
	btn["dodge"].pressed.connect(func(): _key_prev["dodge_btn"] = true)
	# the retinue's commands sit right under the king's plate
	var cl := Control.new()
	cl.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
	cl.position = Vector2(8, 104)
	cl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(cl)
	var cmds := ["rally", "charge", "hold", "retreat"]
	for k in cmds.size():
		var c: String = cmds[k]
		var r := 24.0
		var tb := TouchButton.new().setup(c, db.act["commands"][c]["name"], str(k + 1), r)
		tb.position = Vector2(28 + k * 58, 26) - Vector2(r, r)
		cl.add_child(tb)
		btn[c] = tb
		btn[c].pressed.connect(command.bind(c))


func _refresh_hud() -> void:
	if sim == null:
		return
	king_bar.max_value = sim.mhp[0]
	king_bar.value = maxf(0.0, sim.hp[0])
	var ret := run.retinue_sid()
	if ret >= 0:
		var n := 0
		var si_r := -1
		for si in squads:
			if int(squads[si]["sid"]) == ret:
				si_r = si
		for i in range(1, sim.n):
			if sim.squad[i] == si_r and sim.alive[i] == 1 and sim.team[i] == 0:
				n += 1
		ret_lbl.text = "Retinue: %s  (%d)" % [squads[si_r]["name"] if si_r >= 0 else "?", int(round(n * float(squads[si_r]["per"]))) if si_r >= 0 else 0]
	else:
		ret_lbl.text = "No retinue: you lead alone"
	for c in ["rally", "charge", "hold", "retreat"]:
		btn[c].visible = ret >= 0
	wave_lbl.text = "WAVE %d" % run.wave
	var left := sim.monsters_alive()
	var foes := int(round(left * enemy_per))
	var ours := _army_troops()
	UIKit.chip_set(foes_chip, str(foes))
	UIKit.chip_set(camp_chip, str(ours))
	# strength: health still standing, each unit weighted by the troops it stands for
	var so := 0.0
	var st := 0.0
	for i in range(1, sim.n):
		if sim.alive[i] == 1:
			if sim.team[i] == 0:
				var sq: Dictionary = squads.get(sim.squad[i], {})
				so += maxf(0.0, sim.hp[i]) * float(sq.get("per", 1.0))
			else:
				st += maxf(0.0, sim.hp[i]) * enemy_per
	tug.ours = so
	tug.theirs = st
	tug.ours_n = ours
	tug.theirs_n = foes
	UIKit.chip_set(flank_chip, "Flank %d" % int(sim.flank_hits[0]))
	flank_chip.visible = int(sim.flank_hits[0]) > 0
	boss_box.visible = boss >= 0 and sim.alive[boss] == 1
	if boss_box.visible:
		boss_lbl.text = boss_name
		boss_bar.max_value = sim.mhp[boss]
		boss_bar.value = sim.hp[boss]
	var hpf := sim.hp[0] / maxf(1.0, sim.mhp[0])
	var gm := 0.25 if bool(Game.p["settings"].get("reduced_flashes", false)) else 0.6
	vignette.modulate.a = maxf(clampf((0.45 - hpf) / 0.3, 0.0, 1.0), grief * gm)
	if stick:
		stick.visible = touch_mode
	for id in ["attack", "block", "dodge"]:
		btn[id].visible = touch_mode


func _toast(text: String, col: Color = UIKit.INK) -> void:
	for c in toast_box.get_children():
		if c.has_meta("text") and str(c.get_meta("text")) == text:
			return  # already showing
	var l := PanelContainer.new()
	l.set_meta("text", text)
	l.add_theme_stylebox_override("panel", UIKit.sbt("chip_dark", 3, Vector4(12, 4, 12, 6)))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var tl := UIKit.label(text, 16, col, HORIZONTAL_ALIGNMENT_CENTER)
	tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tl.custom_minimum_size = Vector2(minf(440.0, UIKit.font("body").get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 6), 0)
	l.add_child(tl)
	toast_box.add_child(l)
	while toast_box.get_child_count() > 3:
		var c := toast_box.get_child(0)
		toast_box.remove_child(c)
		c.queue_free()
	var tw := l.create_tween()
	tw.tween_interval(2.5)
	tw.tween_property(l, "modulate:a", 0.0, 0.5)
	tw.tween_callback(l.queue_free)


## The boss's entrance: a portrait card with the leader at 4x slides in from the right, then slides away.
func _boss_card(F: Dictionary, fid: String, sprite := "", who := "") -> void:
	var path := sprite if sprite != "" else "res://assets/gen/deck/%s_cmd.png" % fid
	if not ResourceLoader.exists(path) or banner == null:
		return
	var tex: Texture2D = UIKit.tex(path)
	var h := tex.get_height()
	var at := AtlasTexture.new()
	at.atlas = tex
	at.region = Rect2(0, 0, h, h)
	var card := UIKit.framed("main", 12)
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_child(row)
	var art := UIKit.tex_rect(at, clampf(176.0 / h, 2.0, 5.0))
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(art)
	var v := VBoxContainer.new()
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(v)
	v.add_child(UIKit.label("BOSS", 16, UIKit.RED))
	var nm := UIKit.label((who if who != "" else str(F["commander"])).to_upper(), 26, UIKit.GOLD)
	nm.add_theme_font_override("font", UIKit.font("title"))
	v.add_child(nm)
	v.add_child(UIKit.label(str(wave_info.get("army_name", F["name"])), 15, UIKit.INK))
	v.add_child(UIKit.label("%s: %s" % [F["mech_name"], F["mech_desc"]], 13, UIKit.DIM))
	banner.get_parent().add_child(card)
	var vs := get_viewport_rect().size
	await get_tree().process_frame
	var w := card.size.x
	card.position = Vector2(vs.x + 10, vs.y * 0.28)
	var tw := card.create_tween()
	tw.tween_property(card, "position:x", vs.x - w - 16, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_interval(2.0)
	tw.tween_property(card, "position:x", vs.x + 10, 0.3)
	tw.tween_callback(card.queue_free)


func _banner(title: String, sub: String) -> void:
	UIKit.clear(banner)
	var v := VBoxContainer.new()
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_theme_constant_override("separation", 4)
	banner.add_child(v)
	var rb := UIKit.ribbon(title, 28)
	v.add_child(rb)
	var sl := UIKit.label(sub, 16, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	sl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	sl.custom_minimum_size = Vector2(560, 0)
	v.add_child(sl)
	banner.visible = true
	banner.modulate.a = 0.0
	var tw := banner.create_tween()
	tw.tween_property(banner, "modulate:a", 1.0, 0.3)
	tw.tween_interval(2.2)
	tw.tween_property(banner, "modulate:a", 0.0, 0.5)
	tw.tween_callback(func(): banner.visible = false)


# ------------------------------------------------------------------ the stand-off: both lines, plans, routes, fog
## How a company moves: its card's movement pattern (scripts/deck/tactics.gd: charge, flank, skirmish, escort, guard).
## Flankers only ride round from the outer quarter of the line (flank_l / flank_r); elsewhere they charge.
func plan_of(card: Dictionary, tile_x: int, cols: int) -> String:
	var mv := Tactics.move_of(db, card)
	if mv == "flank":
		var q := maxi(1, int(ceil(cols * 0.25)))
		if tile_x < q:
			return "flank_l"
		if tile_x >= cols - q:
			return "flank_r"
		return "charge"
	return mv


## A flank ride: out to the open ground past the end of the lines, forward past the enemy's rear rank, then in.
func route(tm: int, plan: String, from: Vector2) -> Array:
	if not plan.begins_with("flank"):
		return []
	var left := plan == "flank_l"
	var fx_ := map.flank_x(left)
	var back := (map.top_pad - 8.0) if tm == 0 else (map.march_y + 12.0)
	var inner := map.col_x(map.c_min + 1) if left else map.col_x(map.c_max - 1)
	return [Vector2(fx_, from.y + (-24.0 if tm == 0 else 24.0)), Vector2(fx_, back), Vector2(inner, back)]


## The enemy formation as it will stand (for the scouted preview and for deployment).
func _preview_enemy() -> void:
	enemy_comp_info.clear()
	var F: Dictionary = map.formation
	for c in F.get("companies", []):
		enemy_comp_info.append({"card": c["card"], "n": int(c["n"]), "post": map.enemy_post(c["tile"]), "plan": str(c["plan"])})
	_build_preview_3d()


## While planning: scouted, the enemy's companies stand in 3D where they will fight (a few soldiers each); unscouted,
## a bank of fog hangs over their half of the field. Both go when the wave starts.
func _build_preview_3d() -> void:
	if preview3d:
		preview3d.queue_free()
	preview3d = Node3D.new()
	world3d.add_child(preview3d)
	if state != "plan":
		return
	if run.scouted:
		# companies with a 3D model stand as that model (at rest, facing your line), the rest as their sprites
		var crowd: ModelCrowd = null
		if Units3D.enabled():
			crowd = ModelCrowd.new()
			preview3d.add_child(crowd)
		for ci in enemy_comp_info:
			var st := DeckCards.stats(db, ci["card"])
			var path: String = st["sprite"]
			var tn: Array = st["tint"]
			var tc := Color(float(tn[0]), float(tn[1]), float(tn[2]))
			var post: Vector2 = ci["post"]
			var n := mini(9, maxi(1, int(ci["n"]) / 3))
			var key := Units3D.key_for_card(db, ci["card"], _stage()) if crowd else ""
			if key != "":
				for k in n:
					var off := Vector2((k % 3 - 1) * 9.0, (k / 3) * 7.0 - 7.0)
					var wp := (post + off) / U
					crowd.add(key, Vector3(wp.x, hill_h(wp.x, wp.y), wp.y), 0.0, 1.0, Units3D.IDLE, tc)
				continue
			if not ResourceLoader.exists(path):
				continue
			var tex: Texture2D = UIKit.tex(path)
			var frames := maxi(1, int(round(float(tex.get_width()) / tex.get_height())))
			for k in n:
				var off := Vector2((k % 3 - 1) * 9.0, (k / 3) * 7.0 - 7.0)
				_billboard(preview3d, tex, post + off, 1.0, tc, frames)
		return
	# the fog bank: sheets of mist at rising heights, and a curtain along its open edge
	var mp := map.size_px() / U
	var bot := (map.enemy_front + map.gap * 0.35) / U
	var fc := Color(0.78, 0.8, 0.86) if str(get_meta("tod", "day")) == "day" else Color(0.45, 0.48, 0.6)
	var sh: Shader = load("res://shaders/fog_bank.gdshader")
	var noise: Texture2D = UIKit.tex("res://assets/gen/fx/fog_noise.png")
	var heights := [0.35, 1.1, 2.0, 3.1, 4.4]
	for k in heights.size():
		var mi := MeshInstance3D.new()
		var pm := PlaneMesh.new()
		pm.size = Vector2(mp.x + 40.0, bot + 20.0)
		mi.mesh = pm
		mi.position = Vector3(mp.x / 2.0, heights[k], (bot - 20.0) / 2.0)
		var mat := ShaderMaterial.new()
		mat.shader = sh
		mat.set_shader_parameter("noise_tex", noise)
		mat.set_shader_parameter("fog_col", fc)
		mat.set_shader_parameter("layer", float(k))
		mat.set_shader_parameter("density", 0.62 - k * 0.07)
		mat.set_shader_parameter("edge", 0.18)
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		preview3d.add_child(mi)
	var cur := MeshInstance3D.new()
	var qm := QuadMesh.new()
	qm.size = Vector2(mp.x + 40.0, 6.0)
	cur.mesh = qm
	cur.position = Vector3(mp.x / 2.0, 3.0, bot)
	var cm := ShaderMaterial.new()
	cm.shader = sh
	cm.set_shader_parameter("noise_tex", noise)
	cm.set_shader_parameter("fog_col", fc)
	cm.set_shader_parameter("curtain", 1.0)
	cm.set_shader_parameter("density", 0.85)
	cur.material_override = cm
	cur.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	preview3d.add_child(cur)


## Both armies take the field as companies: yours from your plots, theirs from their formation.
func _deploy_lines() -> void:
	sim.line_mode = true
	sim.line_hunt = false
	sim.line_freeze = true
	sim.facing = B.get("facing", sim.facing)
	sim.comps.clear()
	sim.unit_comp.clear()
	comp_meta.clear()
	sim.flank_hits = [0, 0]
	# your companies (the retinue stays with the king)
	var by_squad := {}
	for i in range(1, sim.n):
		if sim.team[i] == 0 and sim.squad[i] >= 0 and sim.posted.has(sim.squad[i]):
			if not by_squad.has(sim.squad[i]):
				by_squad[sim.squad[i]] = []
			by_squad[sim.squad[i]].append(i)
	for si in by_squad:
		var S: Dictionary = squads[si]
		var post := map.post(S["tile"])
		var plan := plan_of(S["card"], int(S["tile"].x), map.cols)
		sim.add_company(0, by_squad[si], plan, route(0, plan, post), post)
	# the enemy line
	var stat := float(db.deck_run.get("enemy_stat", 1.0)) * float(B.get("enemy_k", 1.0)) * float(wave_info.get("stat", 1.0))
	var F: Dictionary = map.formation
	enemy_bonus = float(F.get("bonus", 1.0))
	stat *= enemy_bonus
	var troop_sum := 0
	for c in F.get("companies", []):
		troop_sum += int(c["n"])
	enemy_per = maxf(1.0, ceil(float(troop_sum) / float(B["cap_enemy"])))
	groups.clear()
	for ci in enemy_comp_info:
		var cnt := maxi(1, int(ceil(int(ci["n"]) / enemy_per)))
		var per := float(int(ci["n"])) / cnt
		var sq := DeckCards.sim_squad(db, ci["card"], per, stat)
		Units3D.tag_squad(db, ci["card"], sq, _stage())
		sq["speed"] = float(sq["speed"]) * float(db.deck_run["enemy_speed"]) * 1.25
		var post: Vector2 = ci["post"]
		var cols := clampi(int(ceil(sqrt(cnt * 1.6))), 1, 7)
		var rws := int(ceil(cnt / float(cols)))
		var ids: Array = []
		for k in cnt:
			var off := Vector2((k % cols - (cols - 1) / 2.0) * 6.0, (k / cols - (rws - 1) / 2.0) * 5.0)
			var i := sim.spawn_deck_enemy(sq, post + off)
			sim.face[i] = 1.0
			sim.set_meta("per_%d" % i, per)
			ids.append(i)
			spawned += 1
		enemy_soldiers += cnt
		var cidx := sim.add_company(1, ids, str(ci["plan"]), route(1, str(ci["plan"]), post), post)
		comp_meta[cidx] = {"card": ci["card"], "per": per}
	boss_due = -1.0
	if str(wave_info.get("boss", "")) != "":
		_spawn_boss()


func _army_troops() -> int:
	var n := 0.0
	for si in squads:
		var S: Dictionary = squads[si]
		for i in range(1, sim.n):
			if sim.team[i] == 0 and sim.squad[i] == si and sim.alive[i] == 1:
				n += float(S["per"])
	return int(round(n))


func _arrow(pts: Array, col: Color, dashed := false, w := 2.0) -> void:
	if pts.size() < 2:
		return
	for k in pts.size() - 1:
		var a: Vector2 = g(pts[k])
		var b2: Vector2 = g(pts[k + 1])
		if dashed:
			var L := a.distance_to(b2)
			var n := int(L / 8.0)
			for j in n:
				if j % 2 == 0:
					plan_layer.draw_line(a.lerp(b2, j / float(maxi(1, n))), a.lerp(b2, (j + 1) / float(maxi(1, n))), col, w)
		else:
			plan_layer.draw_line(a, b2, col, w)
	var e: Vector2 = g(pts[-1])
	var d: Vector2 = (e - g(pts[-2])).normalized()
	var hk := w / 2.0 + 1.0
	plan_layer.draw_colored_polygon(PackedVector2Array([e + d * (4.0 + hk), e - d * (2.0 + hk) + d.orthogonal() * (3.0 + hk), e - d * (2.0 + hk) - d.orthogonal() * (3.0 + hk)]), col)


## Your companies' routes: straight at the enemy, or round the flank. Only the selected and the hovered company's (a
## small army shows them all, faintly): a crowded board stays readable.
func _draw_routes() -> void:
	var ret := run.retinue_sid()
	var dep := run.deployed()
	var all_faint := dep.size() <= 8
	for d in dep:
		var sid := int(d["sid"])
		if sid == ret:
			continue
		var lit := sid == focus_sid or sid == hover_sid
		if not lit and not all_faint:
			continue
		var a := 1.0 if lit else 0.45
		var post := map.post(d["tile"])
		var plan := plan_of(d["card"], int(d["tile"].x), map.cols)
		var pts: Array = [post]
		var col := Color(0.6, 0.95, 0.6, 0.85 * a)
		match plan:
			"flank_l", "flank_r":
				pts.append_array(route(0, plan, post))
				col = Color(1.0, 0.85, 0.3, 0.95 * a)
			"skirmish":
				pts.append(Vector2(post.x, map.field_px - map.gap * 0.45))
				col = Color(0.6, 0.85, 1.0, 0.85 * a)
			"escort":
				pts.append(post + Vector2(0, -28.0))
				col = Color(0.85, 0.85, 0.85, 0.7 * a)
			"guard":
				# a guard holds: a ring round its post instead of an arrow
				var gc := g(post)
				var rc := Color(0.55, 0.75, 1.0, 0.9 * a)
				plan_layer.draw_arc(gc, 16.0, 0.0, TAU, 28, Color(PLOT_INK, 0.5 * a), 4.0)
				plan_layer.draw_arc(gc, 16.0, 0.0, TAU, 28, rc, 2.0)
				plan_layer.draw_arc(gc, 20.0, PI * 1.15, PI * 1.85, 10, rc, 3.0)
				continue
			_:
				pts.append(Vector2(post.x, map.enemy_front + 6.0))
		if lit:
			_arrow(pts, Color(PLOT_INK, 0.6), false, 4.0)  # a dark under-stroke so the route reads on any ground
		_arrow(pts, col, false, 2.0)


## The fog over the enemy's side of the field (pay a scout to lift it).
func _draw_fog() -> void:
	# the fog itself hangs in 3D (_build_preview_3d); on the ground just a soft shadow under it
	var w := map.size_px().x
	var bot := map.enemy_front + map.gap * 0.35
	plan_layer.draw_rect(Rect2(Vector2(0, 0), Vector2(w, bot * FLAT)), Color(0.55, 0.58, 0.65, 0.35))


## Scouted: the enemy companies standing in their formation, and their flank routes.
func _draw_enemy_preview() -> void:
	# the soldiers stand in 3D and carry plates (_build_preview_3d, _draw_top); here a dark patch marks their ground
	for ci in enemy_comp_info:
		var post: Vector2 = ci["post"]
		plan_layer.draw_circle(g(post), 14.0, Color(0.3, 0.05, 0.05, 0.25))
		if str(ci["plan"]).begins_with("flank"):
			var pts: Array = [post]
			pts.append_array(route(1, str(ci["plan"]), post))
			_arrow(pts, Color(1.0, 0.35, 0.3, 0.8), true)

