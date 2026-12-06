extends "res://tests/lowpoly_shots.gd"
## The King's banner in battle (not a CI suite: a capture tool for art reviews): for a few generals (looks and arms
## from KingLook.random), a shot over his shoulder a few seconds into the fight, one half way out and one at the
## default battle zoom.
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/king_flag_shots.tscn
## Env: SHOT_DIR, SHOT_TAG, KING_SEEDS ("1,5,9": KingLook.random seeds), SHOT_WAVE (default 1).


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("SHOT_TAG") if OS.get_environment("SHOT_TAG") != "" else "flag"
	var seeds := (OS.get_environment("KING_SEEDS") if OS.get_environment("KING_SEEDS") != "" else "1,5,9").split(",")
	var wv := int(OS.get_environment("SHOT_WAVE")) if OS.get_environment("SHOT_WAVE") != "" else 1
	for sd in seeds:
		await _king(int(sd), wv)
	get_tree().quit(0)


func _king(sd: int, wv: int) -> void:
	Game.save_path = "user://king_flag_shots_profile.json"
	Game.new_profile()
	seed(77)
	var king := KingLook.random(Data, sd)
	king["created"] = true
	Game.p["bpa"]["king"] = king
	printerr("king %d: %s arms %s" % [sd, KingLook.full_name(king), JSON.stringify(KingLook.ensure(Data, Game.p["bpa"])["arms"])])
	var ds := DeckScreen.new(2024)
	add_child(ds)
	await frames(3)
	var r: DeckRun = ds.run
	r.wave = wv
	r.at_stage = wv - 1
	ds._close_overlay()
	r.close_pack()
	r.pending.clear()
	for c in _cards(9, 1):
		r.add_card(DeckCards.make(Data, "recruit", str(c[0]), 0, str(c[1])))
	ds._changed()
	await frames(4)
	Battalions.organize(r, true)
	ds._changed()
	await frames(4)
	ds.planner.select(-1)
	await frames(4)
	var F: DeckField = ds.field
	ds.confirm_wave = r.wave  # (fight without the cards left on the bench: no question)
	ds.prompt_wave = r.wave
	ds._start_wave()
	printerr("  start: state %s, deployed %d, tally_t %.2f" % [r.state, r.deployed().size(), ds.tally_t])
	ds._tally_done()
	F.autopilot = true
	F.fixed_dt = 1.0 / 30.0
	F._intro_skip = true
	var g := 0
	while F.state != "battle" and g < 3000:
		g += 1
		if g % 100 == 0:
			printerr("  frame %d: %s" % [g, F.state])
		await get_tree().process_frame
	printerr("  battle after %d frames" % g)
	F.zoom_goal = 0.0
	F.zoom_mul = 0.0
	for k in 90:
		await get_tree().process_frame
	var m0: int = F.sim.model[0]
	printerr("  general: model %d, height %.2f, scale %.2f, banner %.2f" % [m0, F.render.mdl_h[m0] if m0 >= 0 else -1.0, F.sim.scl[0], F._banner_h])
	await shot("king%d_close" % sd)
	F.zoom_goal = 0.45
	for k in 90:
		await get_tree().process_frame
	await shot("king%d_mid" % sd)
	F.zoom_goal = F.ZOOM_DEFAULT
	for k in 90:
		await get_tree().process_frame
	await shot("king%d_battle" % sd)
	ds.queue_free()
	await frames(5)
