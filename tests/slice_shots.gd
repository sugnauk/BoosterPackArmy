extends Node
## Stills of the slice's modes in the full 3D battle (not a CI suite: a capture tool for reviews).
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/slice_shots.tscn
## Env: SHOT_DIR (where the PNGs go, default user://), SHOT_MODES (default BC), SHOT_ENC (default front), SHOT_T (battle
## seconds before the shot, default 14).


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func _ready() -> void:
	Engine.set_meta("headless_test", true)
	var dir := OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	var enc := OS.get_environment("SHOT_ENC") if OS.get_environment("SHOT_ENC") != "" else "front"
	var at := float(OS.get_environment("SHOT_T")) if OS.get_environment("SHOT_T") != "" else 14.0
	for m in (OS.get_environment("SHOT_MODES") if OS.get_environment("SHOT_MODES") != "" else "BC"):
		Slice.forced = m
		Game.save_path = "user://slice_shots_profile.json"
		Game.new_profile()
		var ds := DeckScreen.new(1000)
		add_child(ds)
		await frames(3)
		ds._close_overlay()
		ds.field.autopilot = true
		Slice.setup_run(ds.run, enc, "good", m)
		ds._changed()
		await frames(10)
		ds._start_wave()
		ds._tally_done()
		var guard := 0
		while (ds.field.state != "battle" or float(ds.field.t) < at) and guard < 20000:
			guard += 1
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		var path := "%s/slice_%s_%s.png" % [dir, m, enc]
		img.save_png(path)
		printerr("  shot %s" % path)
		ds.queue_free()
		await frames(3)
	Slice.forced = ""
	get_tree().quit(0)
