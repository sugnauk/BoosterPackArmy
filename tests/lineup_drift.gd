extends Node
## [line-ups] How far the men move while they should stand still: the planning view and the opening tour, per second
## (the mean and the largest step of any man; the lines are frozen until the charge, BattleSim.line_freeze), and whether
## each of the tour's shots of the enemy frames men (_tour_aim). Not a CI suite: a check for reviews. Exits 1 when the
## line-up drifts or a shot frames empty ground. DRIFT_WHY=1 says what blocks a lens that had to pull in.
##   godot --headless --path . res://tests/lineup_drift.tscn      (Env: DRIFT_WAVES "1,9,72")

var fails := 0


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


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
	var waves := (OS.get_environment("DRIFT_WAVES") if OS.get_environment("DRIFT_WAVES") != "" else "1,9,72").split(",")
	for w in waves:
		await _stage(int(w))
	printerr("lineup_drift: %s" % ("FAIL (%d)" % fails if fails > 0 else "ok"))
	get_tree().quit(1 if fails > 0 else 0)


func _snap(F: DeckField) -> PackedVector2Array:
	var out := PackedVector2Array()
	out.resize(F.sim.n)
	for i in F.sim.n:
		out[i] = F.sim.pos[i]
	return out


## [mean, max] distance moved since `a` by the living men (not the king, not a boss).
func _moved(F: DeckField, a: PackedVector2Array) -> Array:
	var s := 0.0
	var mx := 0.0
	var k := 0
	for i in range(1, mini(a.size(), F.sim.n)):
		if F.sim.alive[i] != 1 or i == F.boss:
			continue  # (a boss strides out for his entrance)
		var d := a[i].distance_to(F.sim.pos[i])
		s += d
		mx = maxf(mx, d)
		k += 1
	return [s / maxi(1, k), mx]


## How many living men stand within r (sim units) of where the camera looks.
func _framed(F: DeckField, r: float) -> int:
	var c := Vector2(F.cam.target.x, F.cam.target.z) * DeckField.U
	var k := 0
	for i in range(1, F.sim.n):
		if F.sim.alive[i] == 1 and F.sim.pos[i].distance_to(c) < r:
			k += 1
	return k


## What first blocks the lens's line (debugging the spring arm): the ground, or a prop's footprint and top.
func _why(F: DeckField) -> void:
	var b := Basis.from_euler(Vector3(-F.cam.pitch, F.cam.yaw, 0.0))
	var piv := F.cam.target
	var eye := piv + b * Vector3(0, 0, F.cam.dist)
	var d := eye - piv
	var n := maxi(2, int(ceil(d.length() / CamProbe.STEP)))
	for i in range(1, n + 1):
		var p := piv + d * (float(i) / n)
		var g := F.hill_h(p.x, p.z)
		if p.y < g + 0.3:
			printerr("    blocked by the ground at %s (ground %.2f) after %d of %d steps" % [p, g, i, n])
			return
		for o in F.cam_probe._grid.get(Vector2i(int(floor(p.x / CamProbe.CELL)), int(floor(p.z / CamProbe.CELL))), []):
			if p.y < float(o[3]) and Vector2(p.x - float(o[0]), p.z - float(o[1])).length() < float(o[2]):
				printerr("    blocked by a prop at (%.1f, %.1f) r %.2f top %.2f, at %s after %d of %d steps; pivot inside it: %s" % [o[0], o[1], o[2], o[3], p, i, n,
					Vector2(piv.x - float(o[0]), piv.z - float(o[1])).length() < float(o[2])])
				return


func _stage(wv: int) -> void:
	Game.save_path = "user://lineup_drift_profile.json"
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
	var F: DeckField = ds.field
	F.fixed_dt = 1.0 / 30.0
	await frames(30)
	# planning: 4 s
	var worst_plan := 0.0
	for sec in 4:
		var a := _snap(F)
		await frames(30)
		var m := _moved(F, a)
		worst_plan = maxf(worst_plan, m[1])
		printerr("w%d plan  s%d: mean %.2f max %.2f (n %d)" % [wv, sec, m[0], m[1], F.sim.n])
	ds._start_wave()
	ds._tally_done()
	F.autopilot = true
	var worst_tour := 0.0
	var shot_i := -2
	var shot_g := -1
	var empty_shots := 0
	var a2 := _snap(F)
	var g := 0
	var t_tour := 0.0
	while F.state == "intro" and g < 4000:
		g += 1
		await get_tree().process_frame
		t_tour += F.fixed_dt
		if F._tour_i != shot_i and F._tour_i >= 0:
			shot_i = F._tour_i
			shot_g = g
		if shot_g >= 0 and g == shot_g + 20:
			var S: Array = F._tour[shot_i]
			var what: Array = S[6] if S.size() > 6 else [""]
			var rr: float = {"host": 80.0, "comp": 40.0, "front": 40.0, "boss": 40.0, "drama": 60.0}.get(str(what[0]), 0.0)
			if str(what[0]) == "drama" and not str(what[1]) in ["storm_hill", "pass"]:
				rr = 0.0  # (the ford, the walls, the ridge in profile: a place, not the men)
			printerr("    lens: target %s dist %.1f pitch %.2f yaw %.2f arm %.2f lift %.2f clear %s" % [F.cam.target, F.cam.dist, F.cam.pitch, F.cam.yaw, F.cam.arm, F._tour_lift, F.cam_clear()])
			if F.cam.arm < 0.999 and OS.get_environment("DRIFT_WHY") != "":
				_why(F)
			if F.cam.arm < 0.5 and shot_i < F._tour.size() - 1:
				empty_shots += 1  # (the lens pulled in to the men's feet: the shot is lost)
			if rr > 0.0:
				var nfr := _framed(F, rr)
				printerr("w%d shot %d (%s %s, %s): %d men within %.0f of the lens's target" % [wv, shot_i, str(S[4]), str(S[5]), str(what[0]), nfr, rr])
				if nfr == 0:
					empty_shots += 1
		if g % 30 == 0 and F.state == "intro":
			var m := _moved(F, a2)
			worst_tour = maxf(worst_tour, m[1])
			printerr("w%d tour  %.1fs shot %d: mean %.2f max %.2f" % [wv, t_tour, F._tour_i, m[0], m[1]])
			a2 = _snap(F)
	if empty_shots > 0:
		fails += 1
		printerr("FAIL: w%d: %d shots frame no men" % [wv, empty_shots])
	if worst_plan > 0.5 or worst_tour > 0.5:
		fails += 1
		printerr("FAIL: w%d: the line-up moves (%.2f planning, %.2f in the tour)" % [wv, worst_plan, worst_tour])
	printerr("w%d: worst plan %.2f, worst tour %.2f (sim units per second)" % [wv, worst_plan, worst_tour])
	ds.queue_free()
	await frames(5)
