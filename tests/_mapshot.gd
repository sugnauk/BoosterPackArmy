extends Node
# temporary (not committed): render the battlefield locally under xvfb and save screenshots
func _ready() -> void:
	Game.muted_saves = true
	var q := OS.get_environment("SHOT_Q")
	if OS.get_environment("SHOT_LOOK") != "":
		Game.p["settings"]["pixel_look"] = OS.get_environment("SHOT_LOOK")
	if not Game.p["bpa"].has("king") or not Game.p["bpa"]["king"].get("created", false):
		var k := KingLook.random(Data, 3)
		k["created"] = true
		Game.p["bpa"]["king"] = k
	var ds := DeckScreen.new(4242)
	add_child(ds)
	for i in 3:
		await get_tree().process_frame
	ds._close_overlay()
	var p := ds.run.pack if not ds.run.pack.is_empty() else ds.run.open_pack()
	if not p.is_empty():
		ds.run.keep(0)
		ds.run.keep(1)
		ds.run.close_pack()
	ds.run.gold = 30
	if OS.get_environment("SHOT_WAVE") != "":
		ds.run.wave = int(OS.get_environment("SHOT_WAVE"))
	if not q.contains("noscout"):
		ds.run.scout()
	ds._changed()
	var F := ds.field
	if q.contains("noatm") and F.atmos:
		for c in F.get_children():
			if c is CanvasLayer and c != F.hud and c != F.overlay and c != F.world_layer:
				c.visible = false
	if q.contains("noov"):
		for c in F.board3d.get_children():
			(c.material_override as ShaderMaterial).set_shader_parameter("overlay", false)
	if q.contains("noline") and F._outline:
		F._outline.visible = false
	if q.contains("noprops"):
		F.props3d.visible = false
	if q.contains("noboard"):
		F.board3d.visible = false
	if q.contains("noground"):
		F.ground_mesh.visible = false
	if q.contains("nosun"):
		F.sun.shadow_enabled = false
	if q.contains("nosky"):
		F.env.environment.background_mode = Environment.BG_COLOR
	if q.contains("noridge"):
		for r in F.ridges:
			(r[0] as ShaderMaterial).shader = null
	if q.contains("nofog"):
		F.env.environment.fog_enabled = false
	var waits: Array = [2.0]
	if q.contains("settle"):
		for i in 40:
			await get_tree().process_frame
	if q.contains("fight"):
		ds.field.autopilot = true
		ds._start_wave()
		ds._tally_done()
		waits = [0.4, 1.4] if q.contains("intro") else [6.0, 14.0]
		if OS.get_environment("SHOT_WAITS") != "":
			waits = Array(OS.get_environment("SHOT_WAITS").split(",")).map(func(x): return float(x))
	if q.contains("gcam"):
		# a fixed camera over the enemy line as it advances (set after the field's own camera each frame)
		var M = F.map
		var gx: float = M.col_x((M.c_min + M.c_max) / 2.0)
		var gz: float = M.enemy_front + 40.0
		RenderingServer.frame_pre_draw.connect(func():
			F.cam.target = BattleCamera.to3d(Vector2(gx, gz), 1.0)
			F.cam.dist = 70.0
			F.cam.pitch = 0.55
			F.cam.yaw = 0.25
			F.cam.fov = 34.0
			F.cam.apply())
	if OS.get_environment("SHOT_FRAMES") != "":
		var fr := Array(OS.get_environment("SHOT_FRAMES").split(",")).map(func(x): return int(x))
		ds.field.fixed_dt = 1.0 / 30.0
		for f in fr[0]:
			await get_tree().process_frame
		for k in fr[1]:
			for j in fr[2]:
				await get_tree().process_frame
			print("DBG cam ", F.state, " it=", F.intro_t, " p=", F.cam.pitch, " d=", F.cam.dist, " t=", F.cam.target, " from=", F._intro_from)
			get_viewport().get_texture().get_image().save_png(OS.get_environment("SHOT_OUT") + "_%d.png" % k)
		get_tree().quit()
		return
	if q.contains("ref"):
		# every enemy wears one of the wave-1 reference sprites (HD: 2 sprite px per sim px)
		var names := ["club_warriors", "spear_band", "hunters", "shaman", "tribal_drummer", "cave_bear"]
		var ks: Array = []
		for n in names:
			var sz := 96 if n == "cave_bear" else 64
			ks.append(F.sim.sheet_index("res://assets/gen/reftest/%s.png" % n, sz, sz / 2.0))
		var swap := func():
			for i in range(1, F.sim.n):
				if F.sim.team[i] == 1:
					F.sim.sheet[i] = ks[(i * 7) % 5 if (i % 11) != 0 else 5]
			if q.contains("refcam") and F.state == "battle":
				var c := Vector2.ZERO
				var n := 0
				var near: Array = []
				for i in range(1, F.sim.n):
					if F.sim.team[i] == 1 and F.sim.alive[i] == 1:
						near.append([F.sim.pos[i].y, F.sim.pos[i]])
				near.sort_custom(func(a, b): return a[0] > b[0])
				for k in mini(12, near.size()):
					c += near[k][1]
					n += 1
				if n > 0:
					F.free_off = BattleCamera.to3d(c / n + Vector2(0, -70)) - BattleCamera.to3d(F.sim.pos[0])
					F.free_t = 0.0
					F.zoom_mul = float(OS.get_environment("REF_ZOOM")) if OS.get_environment("REF_ZOOM") != "" else 1.0
		get_tree().process_frame.connect(swap)
	if q.contains("low"):
		await get_tree().create_timer(1.5).timeout
		F.paused = true
		var ms: Vector2 = F.map.size_px()
		F.cam.target = BattleCamera.to3d(Vector2(ms.x * 0.5, F.map.march_y * 0.45))
		F.cam.dist = 34.0
		F.cam.pitch = 0.2
		F.cam.yaw = 0.35
		F.cam.apply()
		F._place_overlay()
	if q.contains("close"):
		await get_tree().create_timer(1.5).timeout
		F.paused = true
		var kt: Vector2i = F.run.board.king
		var kp: Vector2 = F.map.post(kt)
		var ap: Vector2 = F.map.post(Vector2i(10, 1))
		kt = Vector2i(11, 1)
		F.run.board.king = kt  # (shot only) bring the royal plot next to the army
		F._build_board3d()
		F.cam.target = BattleCamera.to3d(ap + Vector2(0, 10))
		F.cam.dist = 10.0
		F.cam.pitch = 0.72
		F.cam.yaw = 0.2
		F.cam.apply()
		F._place_overlay()
		F.top_layer.queue_redraw()
	if q.contains("form"):
		await get_tree().create_timer(2.0).timeout
		F.paused = true
		var M = F.map
		var cx: float = M.col_x((M.c_min + M.c_max) / 2.0)
		var dep: float = M.enemy_front - M.top_pad
		print("DBG form ", F.formation_title(), " depth=", dep)
		F.cam.target = BattleCamera.to3d(Vector2(cx, M.enemy_front - dep * 0.4), 1.0)
		F.cam.dist = 46.0
		F.cam.pitch = 0.16
		F.cam.yaw = 0.3
		F.cam.fov = 30.0
		F.cam.apply()
		F._place_overlay()
		await get_tree().create_timer(0.8).timeout
		get_viewport().get_texture().get_image().save_png(OS.get_environment("SHOT_OUT") + "_low.png")
		F.cam.target = BattleCamera.to3d(Vector2(cx, (M.top_pad + M.enemy_front) * 0.5))
		F.cam.dist = 88.0
		F.cam.pitch = 1.2
		F.cam.yaw = 0.0
		F.cam.fov = 36.0
		F.cam.apply()
		F._place_overlay()
		await get_tree().create_timer(0.8).timeout
		get_viewport().get_texture().get_image().save_png(OS.get_environment("SHOT_OUT") + "_top.png")
		get_tree().quit()
		return
	var t0 := 0.0
	for k in waits.size():
		await get_tree().create_timer(float(waits[k]) - t0).timeout
		t0 = float(waits[k])
		get_viewport().get_texture().get_image().save_png(OS.get_environment("SHOT_OUT") + "_%d.png" % k)
		print("DBG place=", F.run.board.place, " board=", F.run.board.cols, "x", F.run.board.rows, " goal=", F._plan_goal, " view=", F.view_rect, " march=", F.map.march_y, " tr00=", F.trect(Vector2i(0,0),0.0))
		var wv: SubViewport = F.world_vp
		print("DBG prims=", wv.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME), " draws=", wv.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME), " objs=", wv.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_OBJECTS_IN_FRAME))
		print("DBG fps=", Engine.get_frames_per_second(), " drop=", F._res_drop, " shadows=", F.sun.shadow_enabled, " vp=", F.world_vp.size, " state=", F.state)
	get_tree().quit()
