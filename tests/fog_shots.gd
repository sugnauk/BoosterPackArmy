extends Node
## Screenshots of the battle fog for reviews (not a CI suite: a capture tool): per stage, the planning view, a cut of the
## opening tour, the fight at its default zoom and close over the General's shoulder.
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/fog_shots.tscn
## Env: SHOT_DIR (where the PNGs go), SHOT_TAG (a name suffix), SHOT_WAVES ("2,12": the stages; 2 and 12 have the dawn
## fog), SHOT_WEATHER (force a weather kind, as main.gd's &weather=), SHOT_GIF (frames of the fight's camera for a GIF),
## SHOT_SKIP (cut the opening tour short after its shot).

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
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("SHOT_TAG") if OS.get_environment("SHOT_TAG") != "" else str(get_viewport().get_visible_rect().size.x)
	if OS.get_environment("SHOT_WEATHER") != "":
		Engine.set_meta("weather", OS.get_environment("SHOT_WEATHER"))
	var waves := (OS.get_environment("SHOT_WAVES") if OS.get_environment("SHOT_WAVES") != "" else "2,12").split(",")
	for w in waves:
		await _stage(int(w))
	get_tree().quit(0)


func _stage(wv: int) -> void:
	Game.save_path = "user://fog_shots_profile.json"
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
	Battalions.organize(r, true)
	ds._changed()
	await frames(4)
	ds.planner.select(-1)
	var F: DeckField = ds.field
	var wx: Variant = F.get_meta("weather_fx") if F.has_meta("weather_fx") else null
	printerr("stage %d: biome %s, cond %s, weather %s" % [wv, F.biome, F.cond_now(), str(wx.kind) if wx else "-"])
	F.top_down = false
	F.fit_plan_camera(false)
	await frames(60)
	await shot("w%d_plan" % wv)
	DeckField.zoom_goal = DeckField.ZOOM_DEFAULT
	ds._start_wave()
	ds._tally_done()
	F.autopilot = true
	F.fixed_dt = 1.0 / 30.0
	var g := 0
	var took := false
	var gif := OS.get_environment("SHOT_GIF") != ""
	while F.state != "battle" and g < 3000:
		g += 1
		await get_tree().process_frame
		if F.state == "intro" and F._tour_i >= 1 and not took:
			await frames(20)
			took = true
			await shot("w%d_tour" % wv)
			if OS.get_environment("SHOT_SKIP") != "":
				F._intro_end()  # (straight to the fight: quicker captures)
	# the fight, a second in (the dawn fog still lying thick), at the default zoom
	await frames(30)
	await shot("w%d_battle" % wv)
	if gif:
		for k in 40:
			await frames(2)
			await shot("w%d_gif%03d" % [wv, k])
	# close in over his shoulder
	DeckField.zoom_goal = 0.0
	await frames(45)
	await shot("w%d_close" % wv)
	DeckField.zoom_goal = DeckField.ZOOM_DEFAULT
	ds.queue_free()
	await frames(5)
