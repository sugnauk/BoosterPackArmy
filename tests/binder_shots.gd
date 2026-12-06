extends Node
## Screenshots of the Binder for reviews (not a CI suite: a capture tool): a seeded collection (every rarity of a few
## cards, some honours), a troops page and an army page, then one card's variants (the inspector) and, with SHOT_GIF,
## numbered frames of browsing a page and opening a card's variants (for a GIF).
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/binder_shots.tscn
## Env: SHOT_DIR (where the PNGs go), SHOT_TAG (a name suffix), SHOT_GIF (a folder for the GIF's frames).

var dir := ""
var tag := ""
var gif := ""
var _gf := 0


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame
		if gif != "" and k % 3 == 0:
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/f%04d.png" % [gif, _gf])
			_gf += 1


func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png("%s/%s_%s.png" % [dir, name, tag])
	printerr("  shot %s_%s" % [name, tag])


func _seed() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var R := ["common", "common", "uncommon", "rare", "epic", "legendary", "mythic"]
	for rid in Data.deck_rec["units"]:
		if rng.randf() < 0.6:
			BinderRules.add(Game.p, DeckCards.make(Data, "recruit", str(rid), 0, R[rng.randi() % R.size()]))
	for pg in ["army_troy", "army_achaea", "army_egypt", "army_sparta"]:
		for s in BinderRules.page_def(pg).get("slots", []):
			if pg == "army_troy" or rng.randf() < 0.45:
				var c := Binder.slot_card(str(s), R[rng.randi() % R.size()])
				if not c.is_empty():
					BinderRules.add(Game.p, c)
	# a well-thumbed card: several rarities and honours of the first troop of Age I
	var first := str(BinderRules.page_def("age1")["slots"][0])
	for r in ["common", "uncommon", "rare", "epic", "legendary"]:
		BinderRules.add(Game.p, Binder.slot_card(first, r))
	for f in [["holo", false], ["fire", false], ["", true]]:
		var c := Binder.slot_card(first, "epic")
		c["hon"] = f[0]
		c["val"] = f[1]
		BinderRules.add(Game.p, c)
	for hc in CardFinish.showcase(Data):
		BinderRules.add(Game.p, hc)


func _ready() -> void:
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("SHOT_TAG") if OS.get_environment("SHOT_TAG") != "" else str(get_viewport().get_visible_rect().size.x)
	Game.save_path = "user://binder_shots_profile.json"
	Game.new_profile()
	BinderRules.migrate(Game.p)
	_seed()
	var hub := Hub.new()
	add_child(hub)
	await frames(2)
	var bn: Binder = hub.open_binder("age1")
	await frames(40)
	await shot("binder_age1")
	bn.show_page("army_troy")
	await frames(40)
	await shot("binder_troy")
	if bn.has_method("inspect"):
		bn.inspect(str(BinderRules.page_def("age1")["slots"][0]))
		await frames(40)
		await shot("binder_variants")
		bn.close_inspect()
		bn.inspect(str(BinderRules.page_def("army_egypt")["slots"][-1]))
		await frames(40)
		await shot("binder_variants_unowned")
		bn.close_inspect()
		# the 3D model thumbnails: a page not seen yet, timed from the first pocket to the last still
		bn.show_page("age3")
		await frames(2)
		var t0 := Time.get_ticks_usec()
		var n0 := UnitPortrait._hd_shots.size()
		bn.toggle_models()
		var want := UnitPortrait._hd_shots.size() - n0
		var fr := 0
		var t_build := (Time.get_ticks_usec() - t0) / 1000.0
		while UnitPortrait._hd_shots.values().any(func(s): return not s.done) and fr < 600:
			await get_tree().process_frame
			fr += 1
		printerr("  thumbs: %d new models on the spread, pockets built in %.1f ms, all baked after %d frames / %.0f ms (%d cached this session)"
			% [want, t_build, fr, (Time.get_ticks_usec() - t0) / 1000.0, UnitPortrait._hd_shots.size()])
		var t1 := Time.get_ticks_usec()
		bn.flip(1)
		bn.flip(-1)
		bn._fill()
		printerr("  refill with every still cached: %.1f ms" % ((Time.get_ticks_usec() - t1) / 1000.0))
		await frames(30)
		await shot("binder_models")
		bn.show_page("army_troy")
		await frames(30)
		await shot("binder_models_troy")
		bn.toggle_models()
	gif = OS.get_environment("SHOT_GIF")
	if gif != "":
		DirAccess.make_dir_recursive_absolute(gif)
		bn.show_page("age1")
		await frames(24)
		bn.flip(1)
		await frames(24)
		bn.flip(-1)
		await frames(24)
		if bn.has_method("inspect"):
			bn.inspect(str(BinderRules.page_def("age1")["slots"][0]))
			await frames(30)
			for i in 5:
				bn.pick_variant(i + 2)
				await frames(12)
			await frames(30)
			bn.close_inspect()
			await frames(12)
	get_tree().quit(0)
