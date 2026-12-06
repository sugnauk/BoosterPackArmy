extends Node
## Frames of the battlefield's fires for reviews (not a CI suite: a capture tool), with a cost readout.
##   xvfb-run -s "-screen 0 844x390x24" godot --path . --rendering-driver opengl3 --resolution 844x390 --fixed-fps 15 res://tests/fire_shots.tscn
## Env: FIRE_DIR (where the PNGs go), FIRE_TAG (a name suffix), FIRE_MODE:
##   close  - the fire props side by side at dusk (a ruin, a bonfire, a cookfire, a brazier, a torch; FIRE_EYE moves the camera);
##   field  - a stage (FIRE_WAVE, default 4: a night lit by fires), the planning view or a camera of its own (below);
##   stress - 120 fires in a grid (the cost readout only);
##   fight  - a battle on autopilot on stage FIRE_WAVE where every enemy company casts FIRE_ABIL (default flamethrower)
##            every FIRE_EVERY s (default 2), the camera leaning in on each cast; FIRE_SKIP s of it pass unrecorded first
##            (default 6), then a camera of its own frames the next cast (FIRE_CAM "distance,height,yaw", default
##            9,6,0) and FIRE_FRAMES frames are saved (the flames, explosions, burning ground and burning men; FIRE_IGNITE=n
##            sets n men round that cast alight first). E.g. FIRE_ABIL=grenade_lob for explosions.
## FIRE_CLOSE (a fire's index: a camera beside it, FIRE_CAM "distance,height,yaw[,look height]") or FIRE_WIDE ("distance,height,yaw[,a fire to centre on]") with field.
## FIRE_FRAMES (frames saved, default 30), FIRE_ERA (the close-up's era, default tudor), FIRE_GFX (low, medium, high).
## Run with --fixed-fps so the shaders' clock steps evenly between the saved frames.

var dir := ""
var tag := ""
var mode := "close"


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


var vp: Viewport = null  # (the 3D view alone, without the planner's UI, when set)


func save(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := (vp if vp else get_viewport()).get_texture().get_image()
	if img.get_size() != Vector2i(844, 390):
		img.resize(844, 390, Image.INTERPOLATE_BILINEAR)
	img.save_png("%s/%s.png" % [dir, name])


func measure(label: String, n := 60) -> void:
	await frames(10)
	var t0 := Time.get_ticks_usec()
	await frames(n)
	var ms := float(Time.get_ticks_usec() - t0) / 1000.0 / n
	var dc := Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
	var pr := Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
	var ob := Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)
	printerr("  cost %s_%s: %.2f ms/frame, %d draw calls, %d objects, %d primitives" % [label, tag, ms, dc, ob, pr])


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	dir = OS.get_environment("FIRE_DIR") if OS.get_environment("FIRE_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("FIRE_TAG") if OS.get_environment("FIRE_TAG") != "" else "x"
	mode = OS.get_environment("FIRE_MODE") if OS.get_environment("FIRE_MODE") != "" else "close"
	if OS.get_environment("FIRE_GFX") != "":
		Engine.set_meta("gfx_level", Gfx.NAMES.find(OS.get_environment("FIRE_GFX")))
	match mode:
		"fight":
			await _fight(int(OS.get_environment("FIRE_WAVE")) if OS.get_environment("FIRE_WAVE") != "" else 4)
		"field":
			await _field(int(OS.get_environment("FIRE_WAVE")) if OS.get_environment("FIRE_WAVE") != "" else 4)
		_:
			await _close(mode == "stress")
	get_tree().quit(0)


func _record(name: String) -> void:
	var n := int(OS.get_environment("FIRE_FRAMES")) if OS.get_environment("FIRE_FRAMES") != "" else 30
	for k in n:
		await save("%s_%s_%03d" % [name, tag, k])


# ------------------------------------------------------------------ close up: a burning ruin and the camp's fires
func _close(stress: bool) -> void:
	var era := OS.get_environment("FIRE_ERA") if OS.get_environment("FIRE_ERA") != "" else "tudor"
	var root := Node3D.new()
	add_child(root)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.16, 0.13, 0.17)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.42, 0.38, 0.5)
	env.ambient_light_energy = 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = Gfx.k("glow")
	env.glow_intensity = 0.6
	env.glow_bloom = 0.05
	var we := WorldEnvironment.new()
	we.environment = env
	root.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.62, 0.42)
	sun.light_energy = 0.55
	sun.rotation_degrees = Vector3(-24, -50, 0)
	root.add_child(sun)
	var ground := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(200, 200)
	ground.mesh = pm
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.27, 0.26, 0.18)
	gm.roughness = 1.0
	ground.material_override = gm
	root.add_child(ground)
	var cam := Camera3D.new()
	cam.fov = 40.0
	root.add_child(cam)
	var put := {}
	var add := func(kind: String, p: Vector3, s: float, yaw: float, ph: float) -> void:
		var k := BattleEra.kind(kind, era)
		if not put.has(k):
			put[k] = []
		put[k].append([Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3(s, s, s)), p), Color(1, 1, 1, ph)])
	if stress:
		var r := RandomNumberGenerator.new()
		r.seed = 7
		for i in 12:
			for j in 10:
				var kind: String = ["fire_big", "campfire", "brazier", "torch_post"][(i + j) % 4]
				add.call(kind, Vector3(i * 4.0 - 22.0, 0, j * 4.0 - 30.0), 1.0, r.randf() * TAU, r.randf())
		cam.position = Vector3(0, 26, 22)
		cam.look_at(Vector3(0, 0, -10))
	else:
		add.call("ruin_house", Vector3(0, 0, 0), 1.5, 0.35, 0.1)
		add.call("fire_big", Vector3(0.3, 0, -0.2), 1.1, 0.0, 0.3)
		add.call("campfire", Vector3(-1.9, 0, 1.6), 0.9, 1.0, 0.7)
		add.call("fire_big", Vector3(3.6, 0, 1.4), 1.0, 2.0, 0.55)
		add.call("brazier", Vector3(-3.2, 0, 3.4), 1.0, 0.0, 0.2)
		add.call("torch_post", Vector3(1.4, 0, 3.6), 1.0, 0.0, 0.9)
		cam.position = Vector3(0.2, 3.6, 9.6)
		cam.look_at(Vector3(0.0, 1.0, 0.6))
		if OS.get_environment("FIRE_EYE") != "":  # "x,y,z,at x,at y,at z"
			var e := OS.get_environment("FIRE_EYE").split(",")
			cam.position = Vector3(float(e[0]), float(e[1]), float(e[2]))
			cam.look_at(Vector3(float(e[3]), float(e[4]), float(e[5])))
	for k in put:
		var mi := Props3D.multimesh(k, put[k], true)
		if mi:
			root.add_child(mi)
	if not stress:
		var L := OmniLight3D.new()
		L.light_color = Color(1.0, 0.6, 0.3)
		L.omni_range = 7.0
		L.light_energy = 1.4
		L.position = Vector3(0.3, 1.4, -0.2)
		root.add_child(L)
	await frames(20)
	if stress:
		await measure("stress", 90)
		return
	await _record("close")
	await measure("close")


# ------------------------------------------------------------------ a fight full of fire abilities
func _fight(wv: int) -> void:
	var ab := OS.get_environment("FIRE_ABIL") if OS.get_environment("FIRE_ABIL") != "" else "flamethrower"
	var every := float(OS.get_environment("FIRE_EVERY")) if OS.get_environment("FIRE_EVERY") != "" else 2.0
	Engine.set_meta("abil_demo", {"every": every, "only": ab, "follow": true})
	var ds := await _stage(wv)
	var r: DeckRun = ds.run
	r.manual = false  # (new cards join the box being built on their own)
	for c in _cards(9, 1):
		r.add_card(DeckCards.make(Data, "recruit", str(c[0]), 0, str(c[1])))
	ds._changed()
	await frames(4)
	ds.planner.seal(int(r.battalions[0]["id"]))
	for c in _cards(9, 11):
		r.add_card(DeckCards.make(Data, "recruit", str(c[0]), 0, str(c[1])))
	ds._changed()
	await frames(4)
	if r.deployed().is_empty():
		Battalions.organize(r, true)
		ds.field.rebuild()
	ds.confirm_wave = r.wave  # (no prompts before the fight)
	ds.prompt_wave = r.wave
	ds._start_wave()
	ds._tally_done()
	var F: DeckField = ds.field
	printerr("  start: run %s, deployed %d, field %s" % [r.state, r.deployed().size(), F.state])
	F.autopilot = true
	F.fixed_dt = 1.0 / 15.0
	F._intro_skip = true
	var g := 0
	while F.state != "battle" and g < 3000:
		g += 1
		await get_tree().process_frame
	# (the casts seen, to frame the camera on the next one)
	var seen: Array = []
	var sink: Callable = F.sim.fx_sink
	F.sim.fx_sink = func(ev: Dictionary) -> void:
		if str(ev["k"]) == "abil":
			seen.append(ev)
		sink.call(ev)
	var skip := float(OS.get_environment("FIRE_SKIP")) if OS.get_environment("FIRE_SKIP") != "" else 6.0
	await frames(int(skip * 15.0))
	# then a camera of its own beside the next cast (FIRE_CAM "distance,height,yaw degrees", default 9,6,0)
	var n0 := seen.size()
	var w := 0
	while seen.size() == n0 and w < 150:
		w += 1
		await get_tree().process_frame
	if seen.size() > n0:
		var ev: Dictionary = seen[seen.size() - 1]
		var mid: Vector2 = ((ev["from"] as Vector2) + (ev["to"] as Vector2)) * 0.5
		var c := (OS.get_environment("FIRE_CAM") if OS.get_environment("FIRE_CAM") != "" else "9,6,0").split(",")
		var x := mid.x / WorldScale.U
		var z := mid.y / WorldScale.U
		var at := Vector3(x, F.hill_h(x, z) + 0.6, z)
		var yaw := deg_to_rad(float(c[2]))
		var cam := Camera3D.new()
		cam.fov = 40.0
		cam.far = 400.0
		F.world3d.add_child(cam)
		cam.global_position = at + Vector3(sin(yaw), 0, cos(yaw)) * float(c[0]) + Vector3(0, float(c[1]), 0)
		cam.look_at(at)
		cam.current = true
		vp = F.world_vp
		# FIRE_IGNITE=n: n of the men round the cast set alight (to see men burning)
		var ign := int(OS.get_environment("FIRE_IGNITE")) if OS.get_environment("FIRE_IGNITE") != "" else 0
		for j in F.sim.units_in(mid, 60.0, -1):
			if ign <= 0:
				break
			F.sim.phys.ignite(j, -1, mid, "ability")
			ign -= 1
	printerr("fight: stage %d, %s every %.1f s, %d casts, %d men burning" % [wv, ab, every, int(F.sim.abil_stats["casts"]), F.sim.burning.size()])
	await _record("fight_" + ab)
	await measure("fight_" + ab)
	ds.queue_free()
	await frames(5)


## n recruit cards of the first ages (as tests/lowpoly_shots.gd picks them).
func _cards(n: int, salt: int) -> Array:
	var ids: Array = []
	for id in Data.deck_rec["units"]:
		var u: Dictionary = Data.deck_rec["units"][id]
		if str(u.get("style", "")) in ["age1", "age2"] and not bool(u.get("retired", false)) and not bool(u.get("refund", false)):
			ids.append(str(id))
	ids.sort()
	var out: Array = []
	var rs := ["common", "uncommon", "rare", "epic"]
	for k in n:
		out.append([ids[(k * 7 + salt) % ids.size()], rs[(k + salt) % rs.size()]])
	return out


## The deck screen on stage wv, planning (the profile fresh, the earlier stages won).
func _stage(wv: int) -> DeckScreen:
	Game.save_path = "user://fire_shots_profile.json"
	Game.new_profile()
	seed(77)
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var ds := DeckScreen.new(2024)
	add_child(ds)
	await frames(3)
	var r: DeckRun = ds.run
	r.wave = wv
	r.at_stage = wv - 1
	for k in range(1, wv):
		r.conquered[k] = true
	ds._close_overlay()
	r.close_pack()
	r.pending.clear()
	ds._changed()
	await frames(4)
	return ds


# ------------------------------------------------------------------ the battlefield at night, lit by its fires
func _field(wv: int) -> void:
	var ds := await _stage(wv)
	ds.planner.select(-1)
	var F: DeckField = ds.field
	printerr("stage %d: biome %s, scenario %s, %s, %d fires" % [wv, F.biome, str(F.battlefield.get("scenario", "")), F.conditions_text(), F._burning.size()])
	F.top_down = false
	F.fit_plan_camera(OS.get_environment("FIRE_ALL") != "")
	var name := "field"
	var cam_at := Vector3.INF
	var cam_from := Vector3.ZERO
	if OS.get_environment("FIRE_CLOSE") != "":
		# beside one of the fires (FIRE_CLOSE: its index; FIRE_CAM: "distance,height,yaw degrees")
		var f: Vector2 = F._burning[int(OS.get_environment("FIRE_CLOSE")) % F._burning.size()]
		var c := (OS.get_environment("FIRE_CAM") if OS.get_environment("FIRE_CAM") != "" else "7,3,0").split(",")
		var x := f.x / WorldScale.U
		var z := f.y / WorldScale.U
		cam_at = Vector3(x, F.hill_h(x, z) + (float(c[3]) if c.size() > 3 else 1.0), z)
		var yaw := deg_to_rad(float(c[2]))
		cam_from = cam_at + Vector3(sin(yaw), 0, cos(yaw)) * float(c[0]) + Vector3(0, float(c[1]), 0)
		name = "near"
	elif OS.get_environment("FIRE_WIDE") != "":
		# over the fires in the field's middle (FIRE_WIDE: "distance,height,yaw degrees")
		var c := OS.get_environment("FIRE_WIDE").split(",")
		var mid := Vector2.ZERO
		var near: Array = []
		for f in F._burning:
			near.append(f)
		var ctr := F.play_rect.get_center() * WorldScale.U if "play_rect" in F else Vector2.ZERO
		near.sort_custom(func(a, b): return (a as Vector2).distance_to(ctr) < (b as Vector2).distance_to(ctr))
		near = near.slice(0, 5) if c.size() < 4 else [F._burning[int(c[3]) % F._burning.size()]]
		for f in near:
			mid += f / near.size()
		var x := mid.x / WorldScale.U
		var z := mid.y / WorldScale.U
		cam_at = Vector3(x, F.hill_h(x, z), z)
		var yaw := deg_to_rad(float(c[2]))
		cam_from = cam_at + Vector3(sin(yaw), 0, cos(yaw)) * float(c[0]) + Vector3(0, float(c[1]), 0)
		name = "wide"
	if cam_at != Vector3.INF:
		var cam := Camera3D.new()
		cam.fov = 40.0
		cam.far = 400.0
		F.world3d.add_child(cam)
		cam.global_position = cam_from
		cam.look_at(cam_at)
		cam.current = true
		vp = F.world_vp
		# (the weather's box round this camera's view, not the planner camera's)
		if F.has_meta("weather_fx"):
			var wx: WeatherFx = F.get_meta("weather_fx")
			wx.field = null
			wx.center = cam_at
	await frames(60)
	await _record(name)
	await measure(name)
	ds.queue_free()
	await frames(5)
