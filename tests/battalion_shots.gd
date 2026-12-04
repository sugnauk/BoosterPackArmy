extends Node
## Screenshots of the box editor, the planner and the battle (not a CI suite: a capture tool for reviews).
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/battalion_shots.tscn
## Env: SHOT_DIR (where the PNGs go), SHOT_TAG (a name suffix, e.g. 1280), SHOT_SEQ=1 (also a frame sequence of the
## march, for a GIF), SHOT_PLACE=1 (only a frame sequence of placing a card and moving a box, for a GIF), SHOT_WAVE
## (another stage).
## Shots: box_editor (one box being built), sealed (the first box sealed, the second open), second_box (the second box
## filling), routes (two boxes with routes and triggers, top-down), routes_3d (the angled view), march (the boxes on
## their routes), trigger (a box released by its trigger), reorder (the tactical map, a new route drawn), reorder_after.

var dir := ""
var tag := ""


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func shot(name: String) -> void:
	if OS.get_environment("SHOT_DEBRIEF") != "" and name != "debrief":
		return  # (SHOT_DEBRIEF: only the battle report)
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png("%s/%s_%s.png" % [dir, name, tag])
	printerr("  shot %s_%s" % [name, tag])
	if OS.get_environment("SHOT_ONLY") == name:
		get_tree().quit(0)  # (SHOT_ONLY: this one shot)


## Recruits of the first ages, distinct (a rarity each so they never merge), strongest roles first.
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
	Game.save_path = "user://battalion_shots_profile.json"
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
	# SHOT_WAVE: another stage's battlefield (its biome and ground); the Ice Age by default
	var wv := int(OS.get_environment("SHOT_WAVE")) if OS.get_environment("SHOT_WAVE") != "" else 6
	r.wave = wv
	r.at_stage = wv - 1
	for k in range(1, wv):
		r.conquered[k] = true
	ds._close_overlay()
	r.close_pack()
	r.pending.clear()
	# 0. no fog of war: the recon cards (the enemy itself is shot below, with two boxes on the field)
	ds._changed()
	await frames(4)
	ds._toggle_panel("enemy")
	await frames(10)
	await shot("recon")
	ds._toggle_panel("enemy")
	await frames(3)
	# 1. the first box, being built: a few cards short of sealing
	for c in _cards(6, 1):
		r.add_card(DeckCards.make(Data, "recruit", str(c[0]), 0, str(c[1])))
	var b1 := int(r.battalions[0]["id"])
	ds._changed()
	await frames(4)
	ds._fit_camera(false)
	ds.planner.select(b1)
	await frames(30)
	if OS.get_environment("SHOT_ONLY") == "box_editor":
		# [formations] the line-up picker in view, a wedge picked (section 17.9)
		r.set_form(b1, "wedge")
		ds._changed()
		ds.planner.select(b1)
		await frames(20)
		var fl: Node = ds.find_child("Formations", true, false)
		var pn: Node = fl.get_parent() if fl else null
		while pn and not pn is ScrollContainer:
			pn = pn.get_parent()
		if pn and fl:
			(pn as ScrollContainer).ensure_control_visible(fl)
		await frames(10)
	await shot("box_editor")
	# 2. sealed: the next box opens
	for c in _cards(3, 5):
		r.add_card(DeckCards.make(Data, "recruit", str(c[0]), 0, str(c[1])))
	ds._changed()
	await frames(3)
	ds.planner.seal(b1)
	await frames(25)
	ds._fit_camera(false)
	await frames(10)
	await shot("sealed")
	# 3. the second box fills
	for c in _cards(9, 11):
		r.add_card(DeckCards.make(Data, "recruit", str(c[0]), 0, str(c[1])))
	ds._changed()
	var b2 := Battalions.active(r)
	await frames(4)
	ds._fit_camera(false)
	ds.planner.select(b2)
	await frames(25)
	await shot("second_box")
	# SHOT_PLACE=1: a frame sequence of placing a card and moving a box in 3D (the men must stand still and face the
	# enemy, then step once into their new slots: no turning on the spot), for a GIF; then quit
	if OS.get_environment("SHOT_PLACE") != "":
		var Fq: DeckField = ds.field
		Fq.top_down = false
		Fq.fit_plan_camera(true)
		await frames(30)
		var turn_max := 0.0
		var face_max := 0.0
		var seen := 0
		for k in 90:
			if k == 12:
				var c: Array = _cards(1, 40)[0]
				r.add_card(DeckCards.make(Data, "recruit", str(c[0]), 0, str(c[1])))  # a card joins the box
				ds._changed()
			if k == 36:
				Battalions.place(r, b2, Battalions.at_of(r, b2) + Vector2i(1, 1))  # the box moved
				ds._changed()
			if k == 60:
				r.set_form(b2, "wedge")  # into a wedge
				ds._changed()
			var Y: PackedFloat32Array = Fq.render.core.yaw if Fq.render else PackedFloat32Array()
			var yb := Y.duplicate()
			await frames(1)
			# how far any of your men turned this frame, and how far off facing the enemy (radians)
			var tw := 0.0
			var fo := 0.0
			Y = Fq.render.core.yaw if Fq.render else PackedFloat32Array()
			for i in range(1, mini(Fq.sim.n, mini(Y.size(), yb.size()))):
				if Fq.sim.alive[i] == 1 and Fq.sim.team[i] == 0:
					seen = maxi(seen, i)
					tw = maxf(tw, absf(wrapf(Y[i] - yb[i], -PI, PI)))
					fo = maxf(fo, absf(wrapf(Y[i] - PI, -PI, PI)))
			turn_max = maxf(turn_max, tw)
			face_max = maxf(face_max, fo)
			if k % 2 == 0:
				await shot("place_%03d" % k)
		printerr("  placing: the most any man turned in a frame %.3f rad, the most off facing the enemy %.3f rad (%d men, yaws %d)" % [turn_max, face_max, seen, Fq.render.core.yaw.size() if Fq.render else -1])
		get_tree().quit()
		return
	# 4. two boxes: routes and triggers
	var a1 := Battalions.at_of(r, b1)
	var a2 := Battalions.at_of(r, b2)
	r.set_route(b1, [[a1.x + 2.0, -6.0], [a1.x + 3.0, -13.0]])
	r.set_trigger(b1, "now")
	r.set_end(b1, "engage")
	r.set_route(b2, [[a2.x + 4.0, -4.0], [a2.x + 4.0, -14.0], [a2.x, -16.0]])
	r.set_trigger(b2, "after", 6)
	r.set_end(b2, "engage")
	r.set_form(b1, "wedge")  # [open field] the vanguard in a wedge, the main body in a line
	ds._changed()
	await frames(4)
	ds._fit_camera(true)
	ds.planner.select(b2)
	await frames(30)
	await shot("routes")
	ds.field.top_down = false
	ds.field.fit_plan_camera(true)
	await frames(30)
	await shot("routes_3d")
	# [open field] the whole battlefield in 3D, no box being edited: soft footprints, the ground round the armies
	ds.planner.select(-1)
	ds.field.fit_plan_camera(true)
	await frames(30)
	await shot("field_3d")
	# no fog of war: the whole enemy army in plain view, top-down (Fit: the whole field) and close in 3D
	ds.planner.select(-1)
	ds.field.top_down = true
	ds._fit_camera(true)
	await frames(30)
	await shot("enemy_top")
	var Fp: DeckField = ds.field
	var ER := Rect2()
	var fe := true
	for ci in Fp.enemy_comp_info:
		for q in (ci.get("slots", [ci["post"]]) as Array):
			var gq: Vector2 = Fp.g(q)
			ER = Rect2(gq, Vector2.ZERO) if fe else ER.expand(gq)
			fe = false
	ER = ER.grow_individual(Fp.map.colw, Fp.map.rowh * 1.5, Fp.map.colw, Fp.map.rowh * 0.5)
	Fp.top_down = false
	Fp.cam.ortho = false
	Fp.cam.yaw = 0.0
	Fp.cam.pitch = deg_to_rad(40.0)
	Fp.cam.fit(ER, Fp.view_rect)
	Fp._plan_goal = [Fp.cam.target, Fp.cam.dist, Fp.cam.pitch]
	await frames(30)
	await shot("enemy_3d")
	ds.field.top_down = true
	ds.field.fit_plan_camera(true)
	# SHOT_DEBRIEF=1: the battle in quick mode (no 3D: it reaches the results in seconds), then the BATTLE REPORT
	if OS.get_environment("SHOT_DEBRIEF") != "":
		ds.field.quick = true
		printerr("  quick battle: start")
		ds._start_wave()
		printerr("  quick battle: started")
		ds._tally_done()
		var gw := 0
		while ds.overlay == null and gw < 20000:
			gw += 1
			if gw % 50 == 0:
				printerr("  quick battle: frame %d state %s t %.1f" % [gw, ds.field.state, float(ds.field.t)])
			await get_tree().process_frame
		await frames(20)
		var dbx: Node = ds.overlay.find_child("Debrief", true, false) if ds.overlay else null
		if dbx:
			var pn: Node = dbx.get_parent()
			while pn and not pn is ScrollContainer:
				pn = pn.get_parent()
			if pn:
				(pn as ScrollContainer).ensure_control_visible(dbx)
			await frames(10)
		printerr("  debrief %s" % ("shown" if dbx else "missing"))
		await shot("debrief")
		printerr("  shots done (%s)" % dir)
		get_tree().quit(0)
		return
	# 5. the battle
	ds._start_wave()
	ds._tally_done()
	var F: DeckField = ds.field
	F.autopilot = true
	F.fixed_dt = 1.0 / 30.0
	F._intro_skip = true
	var g := 0
	while F.state != "battle" and g < 3000:
		g += 1
		await get_tree().process_frame
	DeckField.zoom_goal = 1.4
	var seq := OS.get_environment("SHOT_SEQ") != ""
	for k in 60:
		await get_tree().process_frame
		if seq and k % 3 == 0:
			await shot("seq_%03d" % k)
	await shot("march")
	# wait for the timed trigger (After 6 s) to release the second box
	var fired := false
	g = 0
	while F.state == "battle" and g < 900 and not fired and F.bctl:
		g += 1
		await get_tree().process_frame
		if seq and g % 3 == 0:
			await shot("seq_%03d" % (60 + g))
		for e in F.bctl.events:
			if str(e["kind"]) == "trigger":
				fired = true
	await frames(6)
	await shot("trigger")
	# Re-order on the tactical map
	var bc: BattleCommands = null
	for c in F.get_children():
		if c is CanvasLayer and c.get_child_count() > 0 and c.get_child(0) is BattleCommands:
			bc = c.get_child(0)
	if bc and F.state == "battle":
		F.bctl.gap = 0.0
		var tm := bc.open_map("reorder")
		await frames(2)
		var live: Array = F.bctl.bats.filter(func(s): return str(s["state"]) != "lost")
		if not live.is_empty():
			var st: Dictionary = live[-1]
			tm.sel = int(st["bid"])
			var a: Vector2 = F.bctl.anchor(st)
			tm.pts = [a + Vector2(-90, -40), a + Vector2(-60, -160)]
			tm._refresh()
		await frames(3)
		await shot("reorder")
		tm.commit()
		await frames(45)
		await shot("reorder_after")
	printerr("  shots done (%s)" % dir)
	get_tree().quit(0)
