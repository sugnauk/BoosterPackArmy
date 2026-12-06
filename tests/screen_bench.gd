extends Node
## Frame time of the screens around the battle (not a CI suite: a measuring tool, like tests/perf_bench.gd): the
## title menu (the hub between runs) and the planning view of a wave, each held for a while and measured.
##   xvfb-run -s "-screen 0 2400x1080x24" godot --path . --rendering-driver opengl3 --resolution 2400x1080 \
##     res://tests/screen_bench.tscn
## Env: SB_WAVE=9 (the planning view's wave)  SB_FRAMES=120  SB_OUT=<json path>  PB_GFX=low|medium|high (the graphics
## preset; by default its Auto, Low at a phone-shaped window)  SB_SHOT=<dir> (a screenshot of each screen)

var out := {}


func _env(name: String) -> String:
	return OS.get_environment(name)


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	if DisplayServer.get_name() == "headless":
		OS.low_processor_usage_mode_sleep_usec = 0  # (headless sleeps up to 6.9 ms a frame otherwise: the scripts' time hides under it)
	var vs := Vector2(DisplayServer.window_get_size())
	if _env("PB_PHONE") == "1" or (_env("PB_PHONE") != "0" and vs.y > 0.0 and vs.x / vs.y > 2.0):
		Engine.set_meta("phone_limits", true)
	if _env("PB_GFX") in Gfx.NAMES:
		Engine.set_meta("gfx_level", Gfx.NAMES.find(_env("PB_GFX")))
	out["gfx"] = Gfx.NAMES[Gfx.level()]
	out["window"] = str(vs)
	var n := int(_env("SB_FRAMES")) if _env("SB_FRAMES") != "" else 120
	Game.save_path = "user://screen_bench_profile.json"
	Game.new_profile()
	seed(4242)
	var king := KingLook.random(Data, 1)
	king["created"] = true
	Game.p["bpa"]["king"] = king
	# the title menu, the hub between runs
	var hub := Hub.new()
	add_child(hub)
	await frames(30)
	out["hub"] = await measure(n, "hub")
	hub.queue_free()
	await frames(5)
	# the planning view of a wave
	var ds := DeckScreen.new(2024)
	add_child(ds)
	await frames(3)
	var w := int(_env("SB_WAVE")) if _env("SB_WAVE") != "" else 9
	var r: DeckRun = ds.run
	if w > 1:
		r.wave = w
		r.at_stage = w - 1
		for k in range(1, w):
			r.conquered[k] = true
	ds._close_overlay()
	r.close_pack()
	ds._changed()
	await frames(30)
	out["plan"] = await measure(n, "plan")
	out["plan"]["render_scale"] = ds.field.render_scale if ds.field else -1.0
	var f := FileAccess.open(_env("SB_OUT") if _env("SB_OUT") != "" else "user://screen_bench.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(out, " "))
	f.close()
	printerr(JSON.stringify(out))
	get_tree().quit(0)


func measure(n: int, tag: String) -> Dictionary:
	var ts: Array = []
	var dc := 0.0
	var o0 := Performance.get_monitor(Performance.OBJECT_COUNT)
	var t0 := Time.get_ticks_usec()
	for k in n:
		await get_tree().process_frame
		var t1 := Time.get_ticks_usec()
		ts.append((t1 - t0) / 1000.0)
		t0 = t1
		dc += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
	if _env("SB_SHOT") != "":
		get_viewport().get_texture().get_image().save_png("%s/%s_%s.png" % [_env("SB_SHOT"), tag, out["gfx"]])
	ts.sort()
	var sum := 0.0
	for v in ts:
		sum += float(v)
	# objects: ObjectDB growth while the screen is held (a leak shows here); nodes: the tree
	return {"ms_mean": sum / n, "ms_p50": ts[n / 2], "ms_p95": ts[int(n * 0.95)], "draw_calls": dc / n,
		"objects": int(Performance.get_monitor(Performance.OBJECT_COUNT) - o0), "nodes": get_tree().get_node_count()}
