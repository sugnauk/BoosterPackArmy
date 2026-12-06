extends Node
## Stills of the conquest globe for reviews (not a CI suite: a capture tool): the same views far out, half way and zoomed
## right in, over Europe and the Mediterranean and over the Himalaya; the route far out and close in (thirty territories
## taken, the next march chosen); a run of frames zooming in (for a GIF); and the frame time and triangles drawn at each
## distance (the battlefield under the globe switched off for that, so it is the globe's own cost).
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/globe_shots.tscn
## Env: SHOT_DIR (where the PNGs go), SHOT_ZOOM=0 (no zoom-in frames). Each still waits for the finer levels of detail
## in view to be built and dissolved in.

const VIEWS := [["europe_far", 43.0, 14.0, 4.2], ["europe_mid", 44.0, 12.0, 2.5], ["europe_near", 45.5, 9.5, 1.5],
	["himalaya_far", 30.0, 86.0, 4.2], ["himalaya_mid", 31.0, 84.0, 2.5], ["himalaya_near", 29.5, 85.0, 1.5]]

var dir := ""
var gv: GlobeView
var ds: DeckScreen


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [dir, name])
	printerr("  shot %s" % name)


## Holds the globe still on a view: no idle turn (dragging), no panel, no bob.
func _process(_dt: float) -> void:
	if gv:
		gv.t = 0.0
		gv.goal = Vector2(INF, INF)
		gv.dragging = true
		gv.panel.visible = false
		gv.cam.h_offset = 0.0
		gv.cam.position.z = gv.zoom


## Waits a few frames, then until every face in view shows the level the zoom asks for.
func settle() -> void:
	await frames(12)
	var g := 0
	while g < 3000 and ("lod_show" in gv):
		var done: bool = gv.lod_fade.is_empty()
		for f in 20:
			if gv.lod_seen[f] and gv.lod_show[f] != gv.lod_target:
				done = false
		if done:
			break
		g += 1
		await get_tree().process_frame
	await frames(3)


func view(lat: float, lon: float, z: float) -> void:
	if gv.fly_tw:
		gv.fly_tw.kill()
	gv.pitch = deg_to_rad(lat)
	gv.yaw = -deg_to_rad(lon)
	gv.zoom = z
	gv._fit_pixels()


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	Game.save_path = "user://globe_shots_profile.json"
	Game.new_profile()
	seed(77)
	var king := KingLook.random(Data, 1)
	king["created"] = true
	Game.p["bpa"]["king"] = king
	ds = DeckScreen.new(2024)
	add_child(ds)
	await frames(3)
	for w in range(1, 31):
		ds.run.conquered[w] = true
		ds.run.at_stage = w
	ds.run.wave = int(ds.run.open_stages()[0])
	var t0 := Time.get_ticks_usec()
	ds._open_globe(false)
	printerr("globe opened in %.1f ms" % ((Time.get_ticks_usec() - t0) / 1000.0))
	gv = ds.overlay
	gv._select(-1, false)
	# (the battlefield under the globe stops rendering: hidden anyway, and the frame times are then the globe's own)
	for v in ds.field.find_children("*", "SubViewport", true, false):
		(v as SubViewport).render_target_update_mode = SubViewport.UPDATE_DISABLED
	for V in VIEWS:
		view(V[1], V[2], V[3])
		await settle()
		await shot(V[0])
	# the route: the way you came and the next march, far out and close in
	var nxt := int(ds.run.open_stages()[0])
	gv._select(nxt, false)
	var fr := gv._frame([gv._here(), nxt])
	for R in [["route_far", 4.2], ["route_near", maxf(1.6, fr.z)]]:
		gv.pitch = fr.x
		gv.yaw = fr.y
		gv.zoom = R[1]
		gv._fit_pixels()
		await settle()
		await frames(20)
		await shot(R[0])
	gv._select(-1, false)
	# the frame time and the triangles drawn at each distance (wall clock, vsync off, the battlefield's own render off;
	# the software renderer here, so compare, don't read off)
	GlobeWorld.level(GlobeWorld.LEVELS[1], true)  # (the middle level's background build done: the steady cost)
	for z in [4.2, 2.5, 1.5]:
		view(44.0, 12.0, z)
		await settle()
		var t1 := Time.get_ticks_usec()
		var proc := 0.0
		for k in 60:
			await get_tree().process_frame
			proc += Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0 / 60.0
		var tg := Time.get_ticks_usec()
		for k in 20:
			gv._process(1.0 / 60.0)
		var gproc := (Time.get_ticks_usec() - tg) / 20000.0
		var tris := gv.vp.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
		var calls := gv.vp.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
		printerr("zoom %.1f: frame %.2f ms (scripts %.2f ms, the globe's _process %.2f ms), %d triangles in %d draws" % [z, (Time.get_ticks_usec() - t1) / 60000.0, proc, gproc, tris, calls])
	if OS.get_environment("SHOT_ZOOM") != "0":
		var n := 48
		for i in n + 1:
			var f := float(i) / n
			view(lerpf(43.0, 45.5, f), lerpf(14.0, 9.5, f), 1.0 + 3.2 * pow(0.5 / 3.2, f))
			await frames(3)
			await shot("zoom_%02d" % i)
	get_tree().quit(0)
