extends Node
## Screenshots of the pre-battle line-ups for reviews (not a CI suite: a capture tool): the opening move's first shot (the
## enemy crowd, low), the boss's shot on a boss wave, and the charge (the crowds spreading into their lines).
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/lineup_shots.tscn
## Env: SHOT_DIR (where the PNGs go), SHOT_TAG (a name suffix), SHOT_WAVES ("1,2,38": the stages to shoot),
## SHOT_FAST (battle shots only, no plan shot or cost readout), SHOT_TOUR (a shot of each of the opening tour's cuts,
## a moment in), SHOT_GIF (every third frame of the tour's first four seconds: frames for a GIF).
## Shots per stage: plan (the planning view, angled 3D), battle (the fight camera, a few seconds in).
## Prints per view: the frame time (ms, averaged; vsync off), draw calls and primitives in a frame.

var dir := ""
var tag := ""


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png("%s/%s_%s.png" % [dir, name, tag])
	printerr("  shot %s_%s" % [name, tag])


## The average frame time over n frames, and the draw calls and primitives of the last one.
func measure(label: String, n := 90) -> void:
	await frames(10)
	var t0 := Time.get_ticks_usec()
	await frames(n)
	var ms := float(Time.get_ticks_usec() - t0) / 1000.0 / n
	var dc := Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
	var pr := Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
	printerr("  cost %s_%s: %.2f ms/frame, %d draw calls, %d primitives" % [label, tag, ms, dc, pr])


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


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("SHOT_TAG") if OS.get_environment("SHOT_TAG") != "" else str(get_viewport().get_visible_rect().size.x)
	var waves := (OS.get_environment("SHOT_WAVES") if OS.get_environment("SHOT_WAVES") != "" else "1,2,38").split(",")
	for w in waves:
		await _stage(int(w))
	get_tree().quit(0)


func _stage(wv: int) -> void:
	Game.save_path = "user://lineup_shots_profile.json"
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
	for c in _cards(18, 1):
		r.add_card(DeckCards.make(Data, "recruit", str(c[0]), 0, str(c[1])))
	Battalions.organize(r, true)  # (the Auto button: every card boxed and placed)
	ds._changed()
	await frames(4)
	printerr("  placed %d of %d" % [r.deployed().size(), r.stacks.size()])
	ds.planner.select(-1)
	var F: DeckField = ds.field
	printerr("stage %d: biome %s, scenario %s" % [wv, F.biome, str(F.battlefield.get("scenario", ""))])
	F.top_down = false  # the planner's angled 3D view, framed on your boxes
	F.fit_plan_camera(false)
	var fast := OS.get_environment("SHOT_FAST") != ""
	await frames(60)
	if not fast:
		await shot("w%d_plan" % wv)
	if OS.get_environment("SHOT_FIELD") != "":
		# the whole field from the angled planner view, without the far-zoom fog: where the ruins and the camp line stand
		if F.atmos and F.atmos.fog_rect:
			F.atmos.fog_rect.visible = false
		F.fit_plan_camera(true)
		await frames(60)
		await shot("w%d_field" % wv)
		ds.queue_free()
		await frames(5)
		return
	if not fast:
		await measure("w%d_plan" % wv)
	ds._start_wave()
	ds._tally_done()
	F.autopilot = true
	F.fixed_dt = 1.0 / 30.0
	var g := 0
	var took := {}
	var tour := OS.get_environment("SHOT_TOUR") != ""
	var gif := OS.get_environment("SHOT_GIF") != ""
	while F.state != "battle" and g < 3000:
		g += 1
		await get_tree().process_frame
		var el := F._tour_sim - F.intro_t
		if tour and F.state == "intro" and F._tour_i >= 0 and not took.has("t%d" % F._tour_i):
			took["t%d" % F._tour_i] = g
		if tour and F.state == "intro" and took.has("t%d" % F._tour_i) and g - int(took["t%d" % F._tour_i]) == 24:
			await shot("w%d_tour%d" % [wv, F._tour_i])
		if gif and F.state == "intro" and g % 3 == 0 and g <= 120:
			await shot("w%d_gif%03d" % [wv, g / 3])
		if F.state == "intro" and el > 1.2 and not took.has("crowd"):
			took["crowd"] = true
			await shot("w%d_crowd" % wv)
		if F.state == "intro" and F._tour_i >= 0 and str(F._tour[F._tour_i][5]) == "boss" and not took.has("boss"):
			for k in 30:
				await get_tree().process_frame
			took["boss"] = true
			printerr("  boss shot: lens clear %s, lift %.2f, arm %.2f, probe cells %d" % [F.cam_clear(), F._tour_lift, F.cam.arm, F.cam_probe.size()])
			await shot("w%d_boss" % wv)
	for k in 20:
		await get_tree().process_frame
	await shot("w%d_charge" % wv)
	for k in 60:
		await get_tree().process_frame
	await shot("w%d_lines" % wv)
	ds.queue_free()
	await frames(5)
