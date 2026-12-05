extends Node
## Stills of the battlefield archetypes for reviews (not a CI suite: a capture tool): per stage, the opening tour's
## establishing shot of the scene (DeckField._drama_pose: up at the ridge, down from the crest, across the ford, up at
## the walls...) and the lines meeting a moment after the charge.
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/map_shots.tscn
## Env: SHOT_GFX (the graphics preset 0-2, default 1), SHOT_DIR (where the PNGs go), SHOT_WAVES (the stages, default "9,43,16,69,56,51").

var dir := ""


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [dir, name])
	printerr("  shot %s" % name)


func _cards(n: int, salt: int, age: int) -> Array:
	var ids: Array = []
	for id in Data.deck_rec["units"]:
		var u: Dictionary = Data.deck_rec["units"][id]
		if str(u.get("style", "")) == "age%d" % age and not bool(u.get("retired", false)) and not bool(u.get("refund", false)):
			ids.append(str(id))
	if ids.is_empty():
		return _cards(n, salt, 2)
	ids.sort()
	var out: Array = []
	for k in n:
		out.append(ids[(k * 7 + salt) % ids.size()])
	return out


func _ready() -> void:
	if OS.get_environment("SHOT_WEATHER") != "":
		Engine.set_meta("weather", OS.get_environment("SHOT_WEATHER"))
	Engine.set_meta("gfx_level", int(OS.get_environment("SHOT_GFX")) if OS.get_environment("SHOT_GFX") != "" else 1)
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	var waves := (OS.get_environment("SHOT_WAVES") if OS.get_environment("SHOT_WAVES") != "" else "9,43,16,69,56,51").split(",")
	for w in waves:
		await _stage(int(w))
	get_tree().quit(0)


func _stage(wv: int) -> void:
	Game.save_path = "user://map_shots_profile.json"
	Game.new_profile()
	seed(77)
	var king := KingLook.random(Data, 1)
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var ds := DeckScreen.new(2024)
	add_child(ds)
	await frames(3)
	var r: DeckRun = ds.run
	r.wave = wv
	r.wins = wv - 1
	r.at_stage = wv - 1
	for k in range(1, wv):
		r.conquered[k] = true
	ds._close_overlay()
	r.close_pack()
	r.pending.clear()
	r.manual = false  # (the cards place themselves, as the bots' do)
	var age := clampi(r.troop_age(), 1, 10)
	for id in _cards(9, 1, age):
		r.add_card(DeckCards.make(Data, "recruit", str(id), 0, "rare"))
	ds._changed()
	await frames(4)
	if not r.battalions.is_empty():
		ds.planner.seal(int(r.battalions[0]["id"]))
	for id in _cards(9, 11, age):
		r.add_card(DeckCards.make(Data, "recruit", str(id), 0, "rare"))
	ds._changed()
	await frames(4)
	ds.planner.select(-1)
	var F: DeckField = ds.field
	F.fixed_dt = 1.0 / 30.0
	var bf: Dictionary = F.battlefield
	printerr("stage %d: %s (%s, %s), %s %s: %s" % [wv, str(bf.get("title", "")), str(bf.get("scenario", "")), F.archetype(),
		str(bf.get("tod", "")), str(bf.get("cond", "")), str(bf.get("ref", ""))])
	await frames(3)
	ds.confirm_wave = r.wave
	ds.prompt_wave = r.wave
	printerr("  deployed %d" % r.deployed().size())
	ds._start_wave()
	ds._tally_done()
	F.autopilot = true
	var g := 0
	while F.state != "intro" and g < 3000:
		g += 1
		await get_tree().process_frame
		if g % 20 == 0:
			printerr("    waiting: state %s, %.1f fps" % [F.state, Engine.get_frames_per_second()])
	# the lines drawn up, frozen: the establishing shot (the scene's own pose; the enemy host wide where there is none)
	# and the wide shot of their host, then the battle runs on
	F.set_process(false)
	F.set_physics_process(false)
	F.hud.visible = false
	F.overlay.visible = false
	ds.ui.visible = false
	if ds.planner is CanvasItem:
		(ds.planner as CanvasItem).visible = false
	for c in F.find_children("*", "Label3D", true, false):
		(c as Node3D).visible = false
	F.cam.end_blend()
	F.cam.arm = 1.0
	F.cam.ortho = false
	var D := F._drama_pose()
	var poses := [["scene", D if not D.is_empty() else F._tour[0][2]], ["host", F._tour[0][2]]]
	for P in poses:
		var A: Array = P[1]
		F.cam.target = A[0]
		F.cam.dist = float(A[1])
		F.cam.pitch = float(A[2])
		F.cam.yaw = float(A[3])
		F.cam.fov = float(A[4])
		F.cam.shake = 0.0
		F.cam.apply()
		await frames(3)
		await shot("w%d_%s_%s" % [wv, F.archetype(), P[0]])
	F.set_process(true)
	F.set_physics_process(true)
	F.fixed_dt = 1.0 / 30.0
	F._intro_skip = true
	while F.state != "battle" and g < 9000:
		g += 1
		await get_tree().process_frame
	for k in 75:
		await get_tree().process_frame
	await shot("w%d_%s_clash" % [wv, F.archetype()])
	ds.queue_free()
	await frames(5)
