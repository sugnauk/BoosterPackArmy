extends Node
## Screenshots of the battlefield's ground for reviews (not a CI suite: a capture tool), with a rough cost readout.
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/lowpoly_shots.tscn
## Env: SHOT_DIR (where the PNGs go), SHOT_TAG (a name suffix), SHOT_WAVES ("1,2,38": the stages to shoot),
## SHOT_FAST (battle shots only, no plan shot or cost readout), SHOT_LINEUP (the battle camera on both lines before the
## charge, then on to the next stage), SHOT_SHOULDER (after the battle shot, one over the king's shoulder), SHOT_PLAN_ONLY (the planning view only), SHOT_GROUND (the ground detail 0..2),
## SHOT_GFX (the graphics preset: low, medium, high).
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
	if OS.get_environment("SHOT_GFX") != "":  # the graphics preset: low, medium or high
		Engine.set_meta("gfx_level", Gfx.NAMES.find(OS.get_environment("SHOT_GFX")))
	if OS.get_environment("SHOT_GROUND") != "":  # the war-torn ground's detail: 0 (the plain facets) .. 2
		Engine.set_meta("ground_detail", int(OS.get_environment("SHOT_GROUND")))
	var waves := (OS.get_environment("SHOT_WAVES") if OS.get_environment("SHOT_WAVES") != "" else "1,2,38").split(",")
	for w in waves:
		await _stage(int(w))
	get_tree().quit(0)


func _stage(wv: int) -> void:
	Game.save_path = "user://lowpoly_shots_profile.json"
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
	for c in _cards(9, 1):
		r.add_card(DeckCards.make(Data, "recruit", str(c[0]), 0, str(c[1])))
	ds._changed()
	await frames(4)
	var b1 := int(r.battalions[0]["id"])
	ds.planner.seal(b1)
	for c in _cards(9, 11):
		r.add_card(DeckCards.make(Data, "recruit", str(c[0]), 0, str(c[1])))
	ds._changed()
	await frames(4)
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
	if OS.get_environment("SHOT_PLAN_ONLY") != "":  # the line-up only (the planning view): quick on software GL
		ds.queue_free()
		await frames(5)
		return
	if not fast:
		await measure("w%d_plan" % wv)
	if r.deployed().is_empty():  # (the army in boxes, as the benchmark deploys it: Auto, every box straight in)
		Battalions.organize(r, true)
		ds.field.rebuild()
	ds.confirm_wave = r.wave  # (no "fight without the bench?" or "open your packs first?" prompts)
	ds.prompt_wave = r.wave
	ds._start_wave()
	ds._tally_done()
	printerr("  start w%d: run %s, deployed %d, field %s" % [wv, r.state, r.deployed().size(), ds.field.state])
	if OS.get_environment("SHOT_LINEUP") != "":
		# both lines formed and held (the opening move), seen from the battle camera: the line-up before the charge
		var F2: DeckField = ds.field
		var g2 := 0
		while F2.state != "intro" and F2.state != "battle" and g2 < 900:
			g2 += 1
			await get_tree().process_frame
		printerr("  lineup w%d: state %s after %d frames" % [wv, F2.state, g2])
		F2.fixed_dt = 1.0 / 30.0
		F2._intro_end()  # (the tour cut short: the battle camera's wide opening view, both lines still apart)
		for k in 45:
			await get_tree().process_frame
		await shot("w%d_lineup" % wv)
		ds.queue_free()
		await frames(5)
		return
	F.autopilot = true
	F.fixed_dt = 1.0 / 30.0
	F._intro_skip = true
	var g := 0
	while F.state != "battle" and g < 3000:
		g += 1
		await get_tree().process_frame
	for k in 150:
		await get_tree().process_frame
	await shot("w%d_battle" % wv)
	var gm: Mesh = F.ground_mesh.mesh
	printerr("  ground w%d: cell %.2f, %d triangles (preset %s)" % [wv, Terrain3D.cell, gm.get_faces().size() / 3 if gm else 0, Gfx.NAMES[Gfx.level()]])
	if OS.get_environment("SHOT_SHOULDER") != "":  # the camera right over his shoulder (pinched all the way in)
		F.zoom_goal = 0.0
		F.zoom_mul = 0.0
		for k in 90:
			await get_tree().process_frame
		await shot("w%d_shoulder" % wv)
	printerr("  banner w%d: %s" % [wv, F.conditions_text()])
	if not fast:
		await measure("w%d_battle" % wv)
	ds.queue_free()
	await frames(5)
