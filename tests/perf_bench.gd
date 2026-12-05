extends Node
## The combat benchmark (not a CI suite: a measuring tool; README "Combat benchmark").
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 res://tests/perf_bench.tscn
## Env (also PB_ZOOM, PB_LODB, PB_ZOOM2 / PB_ZOOM2_AT: the fight camera's zoom, the LOD bias, a zoom change at frame N):
## PB_WAVES="1,9,30,72,95"  PB_FRAMES=600  PB_DT=0.0333  PB_OUT=<json path>  PB_LIGHT=1 (degraded: perf guard's
## "deck_3d_light" tier)  PB_SKIP=60 (frames ignored at the start of the fight)  PB_SHOT=<dir> (screenshots of the whole
## screen, every PB_SHOT_EVERY frames)  PB_PHONE=1/0 (the phone limits on or off; by default on when the window is
## phone-shaped, wider than 2:1, e.g. 2400x1080 or 844x390; then the graphics preset's Auto is Low)
## PB_GFX=low|medium|high (the graphics preset, Gfx; default its Auto)  PB_ABL=<ablations, see _ablate>  PB_COLL=1 (collision metrics)  PB_DUMP=1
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
	var dt := float(_env("PB_DT")) if _env("PB_DT") != "" else 1.0 / 30.0
	F.fixed_dt = dt
	var ff := _env("PB_NOFF") == ""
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
	while F.state != "battle" and guard < 2000:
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
	await frames(5)
	var root_rid := get_viewport().get_viewport_rid()
	var wrid := F.world_vp.get_viewport_rid()
	var grid := F.ground_vp.get_viewport_rid()
	for rid in [root_rid, wrid, grid]:
		RenderingServer.viewport_set_measure_render_time(rid, true)
	var nframes := int(_env("PB_FRAMES")) if _env("PB_FRAMES") != "" else 600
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
			"alive": _alive(F),
		}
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
		last = Time.get_ticks_usec()
		if F.state != "battle":
			break
	Prof.on = false
	print("PB_MEASURE_END")
	printerr("  wave %d physics: %s, patches now %d, men down now %d, burning now %d, our dealt %.0f" % [start, F.sim.phys.stats,
		F.sim.phys.qn, F.sim.phys.knocked.size(), F.sim.burning.size(), float(F.sim.stats["dealt"])])
	var info := _scene_info(F)
	info["props_top"] = _prop_tris(F, F.props3d)
	info["units_top"] = _prop_tris(F, F.render)
	info["phone_limits"] = Engine.has_meta("phone_limits")
	info["physics_on"] = F.sim.phys != null and F.sim.phys.on
	info["gfx"] = Gfx.NAMES[Gfx.level()]
	info["render_scale"] = F.render_scale
	var summary := _summarise(start, rows.slice(skip), info)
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
