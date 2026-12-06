extends Node
## The combat benchmark (not a CI suite: a measuring tool; README "Combat benchmark").
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 res://tests/perf_bench.tscn
## Env (also PB_ZOOM, PB_LODB, PB_ZOOM2 / PB_ZOOM2_AT: the fight camera's zoom, the LOD bias, a zoom change at frame N):
## PB_WAVES="1,9,30,72,95"  PB_FRAMES=600  PB_DT=0.0333  PB_OUT=<json path>  PB_LIGHT=1 (degraded: perf guard's
## "deck_3d_light" tier)  PB_SKIP=60 (frames ignored at the start of the fight)  PB_SHOT=<dir> (screenshots of the whole
## screen, every PB_SHOT_EVERY frames)  PB_PHONE=1/0 (the phone limits on or off; by default on when the window is
## phone-shaped, wider than 2:1, e.g. 2400x1080 or 844x390; then the graphics preset's Auto is Low)
## PB_GFX=low|medium|high (the graphics preset, Gfx; default its Auto)  PB_ABL=<ablations, see _ablate>  PB_COLL=1 (collision metrics)  PB_DUMP=1
## PB_WHOLE=1: frame pacing over the whole wave, from the opening tour through the fight to the round-end animation
## (PB_POST frames after the fight, default 150), each frame tagged by its phase; the summary adds p99, the frames over
## twice the median and what each of those spent its time on (pacing). PB_DT defaults to 1/60 there (a 60 FPS device:
## the 20 Hz ticks land on one frame in three, as they would). With it:
##   PB_CONTACT=1  the tour hurried, then the fight measured to PB_AFTER (3) s past first contact (the first kill); the
##                 summary's "contact" is the frames 2 s either side of it
##   PB_BOSS=1     the fight hurried until the boss is down to a quarter of his health, then measured through his death,
##                 the round's end and the report (PB_POST 200); the summary's "boss_death" is 1 s before to 3 s after
##   PB_STILLS=base,res50,grain0,noblood,noscorch,nopuddle,nomud  (with PB_CONTACT) the same paused frame of the clash
##                 in each variant (render scale, film grain x1000, the blood, the ground's scorch/puddles/mud off)
## A cold session, as on the web (WebGL keeps no compiled shaders between sessions): an override.cfg beside
## project.godot with [rendering] shader_compiler/shader_cache/enabled=false, so the desktop driver compiles every
## shader on first use as the web does (otherwise the shader cache in the user dir hides those first-use stalls).
## Fixed seed, fixed king, fixed bot (the greedy deploy of tests/deck_battle.gd) -> repeatable armies.

var FL: Array = []
var out := []


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	if _env("PB_LIGHT") != "":
		Engine.set_meta("deck_3d_light", true)
	if _env("PB_HEADLESS") != "":
		Engine.set_meta("headless_test", true)
	var vs := Vector2(DisplayServer.window_get_size())
	if _env("PB_PHONE") == "1" or (_env("PB_PHONE") != "0" and vs.y > 0.0 and vs.x / vs.y > 2.0):
		Engine.set_meta("phone_limits", true)
		printerr("perf_bench: phone limits (window %s)" % [vs])
	if _env("PB_GFX") in Gfx.NAMES:
		Engine.set_meta("gfx_level", Gfx.NAMES.find(_env("PB_GFX")))
	printerr("perf_bench: graphics %s" % Gfx.NAMES[Gfx.level()])
	FL = Data.deck_run["battle"]["flankers"]
	var waves := (_env("PB_WAVES") if _env("PB_WAVES") != "" else "1,9,30,72,95").split(",")
	for w in waves:
		var r = await bench(int(w))
		out.append(r)
		printerr(JSON.stringify(r["summary"]))
		if OS.has_feature("web"):
			print("PB_SUMMARY " + JSON.stringify(r["summary"]))
	if OS.has_feature("web"):
		print("PB_DONE")
		return
	var path := _env("PB_OUT") if _env("PB_OUT") != "" else "user://perf_bench.json"
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string(JSON.stringify(out, " "))
	f.close()
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://perf_bench_profile.json"))
	get_tree().quit(0)


## An env var, or on the web the same name in the page's query string (?PB_WAVES=9,72&PB_FRAMES=60).
func _env(name: String) -> String:
	if OS.has_feature("web"):
		var q: Variant = JavaScriptBridge.eval("location.search", true)
		var m := RegEx.create_from_string(name + "=([^&]*)").search(str(q)) if q != null else null
		return m.get_string(1).uri_decode() if m else ""
	return OS.get_environment(name)


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func bench(start: int) -> Dictionary:
	Game.save_path = "user://perf_bench_profile.json"
	_pv = PackedVector2Array()
	Game.new_profile()
	seed(4242)
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var ds := DeckScreen.new(2024)
	add_child(ds)
	await frames(3)
	var r: DeckRun = ds.run
	if not r.start_hand.is_empty():
		r.pick_start(range(r.start_pick_n()))
	if start > 1:
		r.wave = start
		r.at_stage = start - 1
		for k in range(1, start):
			r.conquered[k] = true
		for k in maxi(1, start / 2):
			r.pending.append({"kind": "free", "tier": r.tier_for_wave(start)})
		r.gold += start * 6
	ds._close_overlay()
	r.close_pack()
	for i in r.shop.size():
		var e: Dictionary = r.shop[i]
		if e["kind"] in ["support", "style", "elite", "mythic", "attack"] and r.gold - int(e["price"]) >= 0:
			r.buy(i)
	while not r.pending.is_empty():
		var p := r.open_pack()
		var sc: Array = []
		for i in p["offers"].size():
			sc.append([_value(p["offers"][i]), i])
		sc.sort_custom(func(a, b): return a[0] > b[0])
		r.keep(sc[0][1])
		r.keep(sc[1][1])
		r.close_pack()
	_deploy(r)
	ds._changed()
	ds._start_wave()
	ds._tally_done()
	var F: DeckField = ds.field
	F.autopilot = true
	var whole := _env("PB_WHOLE") != ""
	var dt := float(_env("PB_DT")) if _env("PB_DT") != "" else (1.0 / 60.0 if whole else 1.0 / 30.0)
	F.fixed_dt = dt
	var ff := _env("PB_NOFF") == "" and not whole
	# PB_CONTACT=1 (with PB_WHOLE): the tour hurried (rendered), then the fight measured until 3 s past first contact
	var contact := whole and _env("PB_CONTACT") != ""
	# PB_BOSS=1 (with PB_WHOLE): the tour and the fight hurried (rendered, a tick a frame) until the boss is down to a
	# quarter of his health, then measured at PB_DT through his death and the round's end
	var bossy := whole and _env("PB_BOSS") != ""
	if contact or bossy:
		F._intro_skip = true
		F.fixed_dt = 0.05
	# PB_ZOOM: the fight camera's zoom (0 the General's shoulder, 1 the commander's view); PB_LODB: UnitRender3D.lod_bias
	DeckField.zoom_goal = float(_env("PB_ZOOM")) if _env("PB_ZOOM") != "" else 0.0
	UnitRender3D.lod_bias = float(_env("PB_LODB")) if _env("PB_LODB") != "" else 1.0
	if ff:
		# the intro, hurried and unrendered (the measurement is the fight)
		F.world_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
		F.fixed_dt = 0.05
		F._intro_skip = true
	# wait for the fight proper (intro over)
	var guard := 0
	while F.state != "battle" and guard < 2000 and not whole:
		guard += 1
		await get_tree().process_frame
	# fast-forward to the clash (3D off meanwhile, so it's quick), then measure from first contact
	if ff:
		var lead := float(_env("PB_LEAD")) if _env("PB_LEAD") != "" else 1.0
		var g2 := 0
		while F.state == "battle" and (F.first_kill_t < 0.0 or F.t < F.first_kill_t + lead) and g2 < 3000:
			g2 += 1
			await get_tree().process_frame
		F.world_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		F.fixed_dt = dt
		printerr("  wave %d: contact at %.1fs (battle t %.1f)" % [start, F.first_kill_t, F.t])
	_ablate(F, _env("PB_ABL"))
	if not whole:
		await frames(5)
	var root_rid := get_viewport().get_viewport_rid()
	var wrid := F.world_vp.get_viewport_rid()
	var grid := F.ground_vp.get_viewport_rid()
	for rid in [root_rid, wrid, grid]:
		RenderingServer.viewport_set_measure_render_time(rid, true)
	var nframes := int(_env("PB_FRAMES")) if _env("PB_FRAMES") != "" else (20000 if whole else 600)
	var post := int(_env("PB_POST")) if _env("PB_POST") != "" else 150
	var fought := false
	var o_prev := Performance.get_monitor(Performance.OBJECT_COUNT)
	var skip := int(_env("PB_SKIP")) if _env("PB_SKIP") != "" else 0
	var rows: Array = []
	Prof.on = true
	print("PB_MEASURE_START %d" % start)
	Prof.take()
	var last := Time.get_ticks_usec()
	var VIS := RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE
	var SH := RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW
	var CV := RenderingServer.VIEWPORT_RENDER_INFO_TYPE_CANVAS
	var DC := RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME
	var PR := RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME
	var OB := RenderingServer.VIEWPORT_RENDER_INFO_OBJECTS_IN_FRAME
	for k in nframes:
		if _env("PB_ZOOM2") != "" and k == int(_env("PB_ZOOM2_AT")):
			DeckField.zoom_goal = float(_env("PB_ZOOM2"))  # (a zoom partway: the GIFs' shoulder-to-commander move)
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		var acc := Prof.take()
		var row := {
			"wall": (now - last) / 1000.0,
			"process": Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0,
			"physics": Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0,
			"r_root_cpu": RenderingServer.viewport_get_measured_render_time_cpu(root_rid),
			"r_world_cpu": RenderingServer.viewport_get_measured_render_time_cpu(wrid),
			"r_ground_cpu": RenderingServer.viewport_get_measured_render_time_cpu(grid),
			"r_world_gpu": RenderingServer.viewport_get_measured_render_time_gpu(wrid),
			"draw_calls": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
			"prims": Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
			"objects": Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
			"w_vis_dc": RenderingServer.viewport_get_render_info(wrid, VIS, DC),
			"w_vis_prims": RenderingServer.viewport_get_render_info(wrid, VIS, PR),
			"w_vis_obj": RenderingServer.viewport_get_render_info(wrid, VIS, OB),
			"w_sh_dc": RenderingServer.viewport_get_render_info(wrid, SH, DC),
			"w_sh_prims": RenderingServer.viewport_get_render_info(wrid, SH, PR),
			"g_canvas_dc": RenderingServer.viewport_get_render_info(grid, CV, DC),
			"root_canvas_dc": RenderingServer.viewport_get_render_info(root_rid, CV, DC),
			"alive": _alive(F) if is_instance_valid(F) and F.sim != null else 0,
			"phase": F.state if is_instance_valid(F) else "gone",
			"ticks": F._ticks_last if is_instance_valid(F) else 0,
			"bt": F.t if is_instance_valid(F) else 0.0,
			# the moment the men are drawn at (between the last two ticks): it stands still in a hit-stop
			"pt": (F.t - (1.0 - F._alpha) / DeckField.sim_hz) if is_instance_valid(F) else 0.0,
			"boss_down": 1 if is_instance_valid(F) and F.sim != null and F.boss >= 0 and F.boss < F.sim.n and F.sim.alive[F.boss] == 0 else 0,
			"new_objects": Performance.get_monitor(Performance.OBJECT_COUNT) - o_prev,
		}
		o_prev = Performance.get_monitor(Performance.OBJECT_COUNT)
		for key in acc:
			var ks := str(key)
			row[ks] = float(acc[key]) / 1000.0 if not (ks.ends_with("count") or ks.ends_with(".n") or ks == "fx.bits") else acc[key]
		if _env("PB_COLL") != "":
			_coll(F, row)
		if _env("PB_DUMP") != "":
			var P: Array = []
			for i in F.sim.n:
				if F.sim.alive[i] == 1:
					P.append([i, F.sim.team[i], snappedf(F.sim.pos[i].x, 0.01), snappedf(F.sim.pos[i].y, 0.01), F.sim.target[i]])
			row["P"] = P
		if _env("PB_SHOT") != "" and k % maxi(1, int(_env("PB_SHOT_EVERY"))) == 0:
			# the whole screen (3D world, ground, overlays and HUD), as the player sees it
			get_viewport().get_texture().get_image().save_png("%s/w%d_%03d.png" % [_env("PB_SHOT"), start, k])
		rows.append(row)
		if whole and k % 200 == 0:
			printerr("  frame %d %s t %.1f" % [k, str(row["phase"]), float(row["bt"])])
		last = Time.get_ticks_usec()
		if bossy and is_instance_valid(F) and F.fixed_dt != dt and F.state == "battle" and F.boss >= 0 and F.boss < F.sim.n \
				and F.sim.hp[F.boss] < 0.25 * F.sim.mhp[F.boss]:
			F.fixed_dt = dt
		if contact and is_instance_valid(F):
			if F.state == "battle" and F.fixed_dt != dt:
				F.fixed_dt = dt
			if F.first_kill_t >= 0.0 and F.t > F.first_kill_t + (float(_env("PB_AFTER")) if _env("PB_AFTER") != "" else 3.0):
				if _env("PB_STILLS") != "":
					await _stills(F, start)
				break
		if whole:
			# (after the fight: the round's end, the report and back to planning, PB_POST frames of it)
			fought = fought or (is_instance_valid(F) and F.state == "battle")
			if not is_instance_valid(F) or (fought and F.state != "battle"):
				post -= 1
				if post <= 0:
					break
		elif F.state != "battle":
			break
	Prof.on = false
	var first_kill: float = F.first_kill_t if is_instance_valid(F) else -1.0
	print("PB_MEASURE_END")
	var info := {"gfx": Gfx.NAMES[Gfx.level()], "phone_limits": Engine.has_meta("phone_limits")}
	if is_instance_valid(F) and F.sim != null and F.sim.phys != null:
		printerr("  wave %d physics: %s, patches now %d, men down now %d, burning now %d, our dealt %.0f" % [start, F.sim.phys.stats,
			F.sim.phys.qn, F.sim.phys.knocked.size(), F.sim.burning.size(), float(F.sim.stats["dealt"])])
		info.merge(_scene_info(F), true)
		info["props_top"] = _prop_tris(F, F.props3d)
		info["units_top"] = _prop_tris(F, F.render)
		info["physics_on"] = F.sim.phys.on
		info["render_scale"] = F.render_scale
		info["warmed"] = F.warm.warmed if F.get("warm") != null else -1  # (BattleWarm: the looks drawn ahead)
		info["cards_made"] = F.cards_fx.made_n if F.cards_fx != null and F.cards_fx.get("made_n") != null else -1
	var summary := _summarise(start, rows.slice(skip), info)
	summary["pacing"] = _pacing(rows.slice(skip))
	if whole:
		summary["contact"] = _contact(rows, first_kill)
		summary["boss_death"] = _boss_death(rows)
	ds.queue_free()
	await frames(3)
	return {"wave": start, "summary": summary, "rows": rows}


## Collision / look metrics for this frame (PB_COLL=1). Per frame:
##  c.overlap_x / c.overlap_s: pairs of living bodies overlapping (dist < 0.8 (rad_i + rad_j)), across teams / same team
##  c.engaged: units whose target is in reach (standing duellists); c.eng_move: mean |dpos| per frame of those (px)
##  c.eng_walk: share of engaged units whose |vel| > 8 px/s (the render plays Walk and turns them to vel: a shuffle)
##  c.reverse: share of moving units whose velocity reversed (dot < 0) since last frame (vibration)
##  c.sep_dom: share of alive units whose separation push (sep * 7) exceeds half their speed
##  c.clip_flip: animation clip changes this frame per alive unit (Walk/Idle/Attack flicker)
##  c.yaw_jit: mean |d yaw| (rad) per frame of engaged units
##  c.behind: share of your soldiers with an enemy within 40 px BEHIND them (along your army's advance): mixing
var _pv := PackedVector2Array()
var _pp := PackedVector2Array()
var _pc := PackedInt32Array()
var _py := PackedFloat32Array()


func _coll(F: DeckField, row: Dictionary) -> void:
	var S: BattleSim = F.sim
	var R: UnitRender3D = F.render
	var n := S.n
	if _pv.size() != n:
		_pv = S.vel.duplicate()
		_pp = S.pos.duplicate()
		_pc = R.a_clip.duplicate()
		_py = R.core.yaw.duplicate()
	var ox := 0
	var os := 0
	var eng := 0
	var emove := 0.0
	var ewalk := 0
	var moving := 0
	var rev := 0
	var dom := 0
	var flips := 0
	var yj := 0.0
	var alive := 0
	var c0 := Vector2.ZERO
	var c1 := Vector2.ZERO
	var n0 := 0
	var n1 := 0
	for i in n:
		if S.alive[i] == 1:
			if S.team[i] == 0:
				c0 += S.pos[i]
				n0 += 1
			else:
				c1 += S.pos[i]
				n1 += 1
	var axis := ((c1 / maxf(1, n1)) - (c0 / maxf(1, n0))).normalized()  # your advance
	var behind := 0
	for i in range(1, n):
		if S.alive[i] == 0:
			continue
		alive += 1
		var p := S.pos[i]
		var v := S.vel[i]
		if v.length_squared() > 64.0:
			moving += 1
			if i < _pv.size() and _pv[i].length_squared() > 64.0 and v.dot(_pv[i]) < 0.0:
				rev += 1
		if (S.sep[i] * 7.0).length() > S.speed[i] * 0.5:
			dom += 1
		if i < _pc.size() and R.a_clip.size() > i and R.a_clip[i] != _pc[i]:
			flips += 1
		var tg := S.target[i]
		if tg >= 0 and tg < n and S.alive[tg] == 1 and p.distance_to(S.pos[tg]) <= S.reach[i] + S.rad[tg] + S.rad[i] + 2.0:
			eng += 1
			if i < _pp.size():
				emove += p.distance_to(_pp[i])
			if v.length_squared() > 64.0:
				ewalk += 1
			if i < _py.size() and R.core.yaw.size() > i:
				yj += absf(wrapf(R.core.yaw[i] - _py[i], -PI, PI))
		# neighbours via the sim's grid (built this step)
		var c := S.ccell[i]
		var cx := c % S.gw
		var cy := c / S.gw
		var bh := false
		for oy in range(-2, 3):
			for oxx in range(-2, 3):
				var x := cx + oxx
				var y := cy + oy
				if x < 0 or y < 0 or x >= S.gw or y >= S.gh:
					continue
				var cc := y * S.gw + x
				for k in range(S.cstart[cc], S.cstart[cc + 1]):
					var j := S.citems[k]
					if j == i or S.alive[j] == 0:
						continue
					var d := p.distance_to(S.pos[j])
					if j > i and d < 0.8 * (S.rad[i] + S.rad[j]):
						if S.team[j] != S.team[i]:
							ox += 1
						else:
							os += 1
					if S.team[i] == 0 and S.team[j] == 1 and d < 40.0 and (S.pos[j] - p).dot(axis) < -4.0:
						bh = true
		if bh:
			behind += 1
	row["c.overlap_x"] = ox
	row["c.overlap_s"] = os
	row["c.engaged"] = eng
	row["c.eng_move"] = emove / maxf(1, eng)
	row["c.eng_walk"] = float(ewalk) / maxf(1, eng)
	row["c.reverse"] = float(rev) / maxf(1, moving)
	row["c.sep_dom"] = float(dom) / maxf(1, alive)
	row["c.clip_flip"] = float(flips) / maxf(1, alive)
	row["c.yaw_jit"] = yj / maxf(1, eng)
	row["c.behind"] = float(behind) / maxf(1, n0)
	_pv = S.vel.duplicate()
	_pp = S.pos.duplicate()
	_pc = R.a_clip.duplicate()
	_py = R.core.yaw.duplicate()


## Ablations, comma separated: what each costs is the wall time it saves.
func _ablate(F: DeckField, what: String) -> void:
	for a in what.split(",", false):
		match a:
			"noshadow":
				F.sun.shadow_enabled = false
				F.render.unit_shadows = false
			"nounits":
				F.render.visible = false
			"nopost":
				F.world_rect.material = null
				if F.atmos:
					if F.atmos.post_rect:
						F.atmos.post_rect.visible = false
					F.atmos.fog_rect.visible = false
			"noomni":
				for n in F.world3d.find_children("*", "OmniLight3D", true, false):
					(n as Light3D).visible = false
			"noprops":
				F.props3d.visible = false
			"noground":
				F.ground_mesh.visible = false
			"noglow":
				F.env.environment.glow_enabled = false
			"halfres":
				F.render_scale = 0.67  # dynamic resolution's lowest step
				F._fit_world_vp()
			"nohud":
				F.hud.visible = false
				F.overlay.visible = false
			"noparticles":
				for n in F.world3d.find_children("*", "GPUParticles3D", true, false) + F.world3d.find_children("*", "CPUParticles3D", true, false):
					(n as Node3D).visible = false
				for n in F.world3d.find_children("*", "CPUParticles3D", true, false):
					(n as Node3D).visible = false
			"lod2":
				UnitRender3D.lod_bias = 4.0


## PB_STILLS="base,res50,grain0,...": the same paused frame of the clash in each variant (one change from the field as
## it was each), saved as PNGs in PB_STILL_DIR (default: beside PB_OUT) named w<wave>_<gfx>_<w>x<h>_<variant>.png.
func _stills(F: DeckField, wave: int) -> void:
	get_tree().paused = true
	var dir := _env("PB_STILL_DIR") if _env("PB_STILL_DIR") != "" else _env("PB_OUT").get_base_dir()
	var rs0 := F.render_scale
	var post: ShaderMaterial = F.atmos.post_mat if F.atmos else null
	var gr0 := 0.0
	if post:
		var gv: Variant = post.get_shader_parameter("grain")  # (null while the shader's default holds)
		gr0 = float(gv) if gv != null else float(RenderingServer.shader_get_parameter_default(post.shader.get_rid(), "grain"))
	var gsm := F.ground_mesh.material_override as ShaderMaterial
	var g0 := {}
	for k in ["scorch_amt", "puddle_amt", "mud_amt"]:
		g0[k] = gsm.get_shader_parameter(k) if gsm else null
	for v in _env("PB_STILLS").split(",", false):
		F.render_scale = rs0
		F._fit_world_vp()
		if post:
			post.set_shader_parameter("grain", gr0)
		if F.blood3d:
			F.blood3d.visible = true
		for k in g0:
			if gsm and g0[k] != null:
				gsm.set_shader_parameter(k, g0[k])
		if v.begins_with("res"):
			F.render_scale = float(v.substr(3)) / 100.0
			F._fit_world_vp()
		elif v.begins_with("grain") and post:
			post.set_shader_parameter("grain", float(v.substr(5)) / 1000.0)
		elif v == "noblood" and F.blood3d:
			F.blood3d.visible = false
		elif v.begins_with("no") and gsm and g0.has(v.substr(2) + "_amt"):
			gsm.set_shader_parameter(v.substr(2) + "_amt", 0.0)
		await frames(4)
		var img := get_viewport().get_texture().get_image()
		img.save_png("%s/w%d_%s_%dx%d_%s.png" % [dir, wave, Gfx.NAMES[Gfx.level()].to_lower(), img.get_width(), img.get_height(), v])
	F.render_scale = rs0
	F._fit_world_vp()
	get_tree().paused = false


func _alive(F: DeckField) -> int:
	var c := 0
	for i in F.sim.n:
		if F.sim.alive[i] == 1:
			c += 1
	return c


## The props' triangles by kind (instances x the mesh's triangles), the heaviest first: "kind instances x tris".
func _prop_tris(F: DeckField, under: Node) -> Array:
	var rows: Array = []
	for n in under.find_children("*", "MultiMeshInstance3D", true, false):
		if not (n as Node3D).is_visible_in_tree():
			continue
		var mm := (n as MultiMeshInstance3D).multimesh
		if mm == null or mm.mesh == null:
			continue
		var tri := 0
		for si in mm.mesh.get_surface_count():
			var A := mm.mesh.surface_get_arrays(si)
			var ix = A[Mesh.ARRAY_INDEX]
			tri += (ix.size() if ix != null else (A[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()) / 3
		var inst := mm.visible_instance_count if mm.visible_instance_count >= 0 else mm.instance_count
		rows.append([inst * tri, "%s %dx%d" % [n.name, inst, tri]])
	rows.sort_custom(func(a, b): return a[0] > b[0])
	var tot := 0
	for r in rows:
		tot += int(r[0])
	var out: Array = ["total %d" % tot]
	for r in rows.slice(0, 12):
		out.append(r[1])
	return out


func _scene_info(F: DeckField) -> Dictionary:
	var omni := 0
	var omni_vis := 0
	var omni_sh := 0
	var casters := 0
	var gi := 0
	var mmi := 0
	var mmi_inst := 0
	var parts := 0
	var stack: Array = [F.world3d]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		for c in n.get_children():
			stack.append(c)
		if n is OmniLight3D or n is SpotLight3D:
			omni += 1
			if (n as Light3D).is_visible_in_tree() and (n as Light3D).light_energy > 0.0:
				omni_vis += 1
				if (n as Light3D).shadow_enabled:
					omni_sh += 1
		if n is GeometryInstance3D and (n as Node3D).is_visible_in_tree():
			gi += 1
			if (n as GeometryInstance3D).cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
				casters += 1
			if n is MultiMeshInstance3D and (n as MultiMeshInstance3D).multimesh:
				mmi += 1
				var mm := (n as MultiMeshInstance3D).multimesh
				mmi_inst += mm.visible_instance_count if mm.visible_instance_count >= 0 else mm.instance_count
			if n is GPUParticles3D or n is CPUParticles3D:
				parts += 1
	var vp_list: Array = []
	var st: Array = [get_tree().root]
	while not st.is_empty():
		var n: Node = st.pop_back()
		for c in n.get_children():
			st.append(c)
		if n is SubViewport:
			vp_list.append("%s %s upd=%d" % [n.name, str((n as SubViewport).size), (n as SubViewport).render_target_update_mode])
	return {"omni_total": omni, "omni_lit": omni_vis, "omni_shadowed": omni_sh, "shadow_casters": casters, "geom_instances": gi,
		"multimeshes": mmi, "mm_instances": mmi_inst, "particles3d": parts, "subviewports": vp_list.size(), "vp_list": vp_list,
		"sun_shadow": F.sun.shadow_enabled, "glow": F.env.environment.glow_enabled, "tod": str(F.get_meta("tod", "?")),
		"sprite_units": _sprite_units(F), "world_vp": str(F.world_vp.size), "sim_n": F.sim.n, "models": F.sim.models.size(), "sheets": F.sim.sheets.size(),
		"stains": F.stains.stains.size(), "pools": F.stains.pools.size(), "corpses": F.render.corpses.size(),
		"nodes": get_tree().get_node_count(), "era": F.era, "bera": F.bera, "biome": F.biome}


## The living soldiers still drawn as sprite billboards (no low-poly model), by sprite sheet (the General excluded: he is
## drawn as his 3D model by UnitRender3D).
func _sprite_units(F: DeckField) -> Dictionary:
	var by := {}
	for i in F.sim.n:
		if F.sim.alive[i] == 1 and F.sim.model[i] < 0 and F.sim.role[i] != BattleSim.R_GENERAL:
			var k: String = F.sim.sheets[F.sim.sheet[i]].get_file()
			by[k] = int(by.get(k, 0)) + 1
	return by


func _summarise(w: int, rows: Array, info: Dictionary) -> Dictionary:
	var keys := {}
	for row in rows:
		for k in row:
			if typeof(row[k]) in [TYPE_FLOAT, TYPE_INT]:
				keys[k] = true
	var mean := {}
	for k in keys:
		var s := 0.0
		for row in rows:
			s += float(row.get(k, 0.0))
		mean[k] = snappedf(s / maxf(1.0, rows.size()), 0.001)
	var walls: Array = rows.map(func(r): return float(r["wall"]))
	walls.sort()
	var p := func(q: float) -> float: return walls[clampi(int(q * walls.size()), 0, walls.size() - 1)] if not walls.is_empty() else 0.0
	var peak_alive := 0
	for row in rows:
		peak_alive = maxi(peak_alive, int(row["alive"]))
	return {"wave": w, "frames": rows.size(), "mean": mean, "wall_p50": p.call(0.5), "wall_p95": p.call(0.95),
		"wall_max": p.call(0.999), "peak_alive": peak_alive, "info": info}


## Frame pacing: wall-time percentiles, the frames over twice the median and, for each, where its time went: the
## largest of the ticks (the sim and the king), the units' write, the effects, the HUD, the camera, physics, the 3D and
## 2D render CPU, or "spawn" (many new objects) / "other" (nothing measured stands out: a first-use shader compile,
## the GC or the system). Also by phase (tour, fight, after) and the mean change of the frame time frame to frame.
func _pacing(rows: Array) -> Dictionary:
	if rows.is_empty():
		return {}
	var walls: Array = rows.map(func(r): return float(r["wall"]))
	var sw := walls.duplicate()
	sw.sort()
	var q := func(f: float) -> float: return float(sw[clampi(int(f * sw.size()), 0, sw.size() - 1)])
	var med: float = q.call(0.5)
	var spikes: Array = []
	var n_over := 0
	var causes := {}
	var by_phase := {}
	for i in rows.size():
		var r: Dictionary = rows[i]
		var ph := str(r.get("phase", "?"))
		if not by_phase.has(ph):
			by_phase[ph] = []
		by_phase[ph].append(float(r["wall"]))
		if float(r["wall"]) <= 2.0 * med:
			continue
		n_over += 1
		var parts := {
			"ticks": float(r.get("sim.step", 0.0)) + float(r.get("field.general", 0.0)) + float(r.get("bat.tick", 0.0)),
			"units": float(r.get("units.write", 0.0)) + float(r.get("units.collect", 0.0)),
			"fx": float(r.get("fx.draw", 0.0)) + float(r.get("fx.process", 0.0)) + float(r.get("field.fx_spawn", 0.0)),
			"hud": float(r.get("hud.refresh", 0.0)) + float(r.get("hud.draw_top", 0.0)) + float(r.get("hud.shadow_twin", 0.0)),
			"camera": float(r.get("field.camera_atmos", 0.0)) + float(r.get("field.tour_cam", 0.0)),
			"physics": float(r.get("physics", 0.0)),
			"render3d": float(r.get("r_world_cpu", 0.0)) + float(r.get("r_ground_cpu", 0.0)),
			"render2d": float(r.get("r_root_cpu", 0.0)),
		}
		var best := "other"
		var bv := (float(r["wall"]) - med) * 0.4  # (a cause must explain a good part of the excess)
		for k in parts:
			if float(parts[k]) > bv:
				bv = float(parts[k])
				best = k
		if best == "other" and int(r.get("new_objects", 0)) > 100:
			best = "spawn"
		causes[best] = int(causes.get(best, 0)) + 1
		if spikes.size() < 40:
			var pa: Array = []
			for k in parts:
				if float(parts[k]) >= 0.5:
					pa.append("%s %.1f" % [k, float(parts[k])])
			spikes.append({"i": i, "phase": ph, "wall": snappedf(float(r["wall"]), 0.1), "cause": best,
				"ticks": r.get("ticks", 0), "new_objects": r.get("new_objects", 0), "parts": " ".join(pa)})
	var phases := {}
	for ph in by_phase:
		var a: Array = by_phase[ph]
		a.sort()
		phases[ph] = {"frames": a.size(), "p50": snappedf(float(a[a.size() / 2]), 0.01),
			"p95": snappedf(float(a[int(a.size() * 0.95)]), 0.01), "max": snappedf(float(a[-1]), 0.01)}
	var jit := 0.0
	for i in range(1, walls.size()):
		jit += absf(float(walls[i]) - float(walls[i - 1]))
	return {"p50": snappedf(med, 0.01), "p95": snappedf(q.call(0.95), 0.01), "p99": snappedf(q.call(0.99), 0.01),
		"max": snappedf(float(sw[-1]), 0.01), "over_2x_median": n_over, "causes": causes,
		"jitter_ms": snappedf(jit / maxf(1.0, walls.size() - 1), 0.01), "phases": phases, "spikes": spikes}


## The frames 2 s either side of first contact (the first kill), their times, and the same pacing figures for them.
func _boss_death(rows: Array) -> Dictionary:
	var at := -1
	for i in rows.size():
		if int(rows[i].get("boss_down", 0)) == 1:
			at = i
			break
	if at < 0:
		return {}
	# 1 s before (at 60 FPS) to 3 s after, whatever the phase (the round-end animation and the report included)
	var win: Array = rows.slice(maxi(0, at - 60), mini(rows.size(), at + 180))
	var P := _pacing(win)
	P.merge(_motion(win))
	P["frame"] = at
	P["walls"] = win.map(func(r): return snappedf(float(r["wall"]), 0.1))
	return P


## How the fight moves on screen over these frames: frames where the drawn moment stood still (a hit-stop), the
## longest such run, and how evenly it moved otherwise (the mean change of its step frame to frame, ms).
func _motion(win: Array) -> Dictionary:
	var still := 0
	var run := 0
	var longest := 0
	var steps: Array = []
	for i in range(1, win.size()):
		if str(win[i].get("phase", "")) != "battle" or str(win[i - 1].get("phase", "")) != "battle":
			continue
		var d := float(win[i].get("pt", 0.0)) - float(win[i - 1].get("pt", 0.0))
		if d <= 1e-6:
			still += 1
			run += 1
			longest = maxi(longest, run)
		else:
			run = 0
		steps.append(d)
	var jit := 0.0
	for i in range(1, steps.size()):
		jit += absf(float(steps[i]) - float(steps[i - 1]))
	return {"still_frames": still, "longest_still": longest, "motion_jitter_ms": snappedf(jit / maxf(1.0, steps.size() - 1) * 1000.0, 0.01)}


func _contact(rows: Array, t0: float) -> Dictionary:
	if t0 < 0.0:
		return {}
	var win: Array = rows.filter(func(r): return str(r.get("phase", "")) == "battle" and absf(float(r.get("bt", -99.0)) - t0) <= 2.0)
	var P := _pacing(win)
	P.erase("phases")
	P.merge(_motion(win))
	P["first_kill_t"] = t0
	P["walls"] = win.map(func(r): return snappedf(float(r["wall"]), 0.1))
	return P


func _value(c: Dictionary) -> float:
	var st := DeckCards.stats(Data, c)
	var cat := DeckCards.cat(Data, c)
	if cat == "support":
		return 900.0 + DeckCards.rar_i(c["r"]) * 150.0
	if cat == "economy":
		return 300.0
	return float(st["dmg"]) * float(st["hp"]) * float(c["n"]) * (1.0 + 0.25 * DeckCards.rar_i(c["r"]))


func _deploy(r: DeckRun) -> void:
	# the army in boxes (design v2 section 17): Auto, strongest cards first, 15 to a box, every box straight in
	Battalions.organize(r, true)
