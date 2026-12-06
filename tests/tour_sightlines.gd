extends Node
## [tour sightlines] The opening tour's lenses against the tall props (not a CI suite: a check for reviews). Every
## stage is laid out from several seeds, the battle started, and each of the tour's posed keyframes (a shot's start and
## end pose; the last glide home belongs to the battle camera) tested twice: as planned (DeckField.tour_dodge off) and
## as the tour now films it (on). A keyframe counts as blocked when its lens stands inside a prop or under the ground,
## when the line from it to the subject is cut, or when props in front of the subject hide more than
## DeckField.TOUR_COVER_MAX of the middle of the frame (DeckField.tour_view). Exits 1 when any keyframe is still blocked
## with the dodge on.
##   godot --headless --path . res://tests/tour_sightlines.tscn
## Env: TS_STAGES ("1-100" or "14,37"), TS_SEEDS ("2024,7,99,1234,31337"), TS_VERBOSE=1 (every blocked keyframe).

const SEEDS := "2024,7,99,1234,31337"
const KEYS := ["keys", "before", "after", "b_in", "b_line", "b_cover", "a_in", "a_line", "a_cover"]
var worst_ms := 0.0  # the longest a shot took to aim with the dodge on (it runs as the shot cuts in)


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


func _stages() -> Array:
	var s := OS.get_environment("TS_STAGES")
	if s == "":
		s = "1-100"
	var out: Array = []
	for part in s.split(","):
		if "-" in part:
			for w in range(int(part.get_slice("-", 0)), int(part.get_slice("-", 1)) + 1):
				out.append(w)
		else:
			out.append(int(part))
	return out


func _ready() -> void:
	Engine.set_meta("headless_test", true)
	var seeds := (OS.get_environment("TS_SEEDS") if OS.get_environment("TS_SEEDS") != "" else SEEDS).split(",")
	var tot := {}
	for k in KEYS:
		tot[k] = 0
	var t0 := Time.get_ticks_msec()
	for w in _stages():
		var row: Array = []
		for sd in seeds:
			var R: Dictionary = await _stage(int(w), int(sd))
			for k in R:
				tot[k] = int(tot[k]) + int(R[k])
			row.append("%d>%d" % [int(R["before"]), int(R["after"])])
		printerr("stage %3d: blocked before>after per seed  %s" % [w, "  ".join(row)])
	printerr("tour sightlines (gfx level %d): %d keyframes; blocked before %d (inside %d, line cut %d, frame hidden %d), after %d (inside %d, line cut %d, frame hidden %d); slowest aim %.1f ms; %.0f s" % [
		Gfx.level(), tot["keys"], tot["before"], tot["b_in"], tot["b_line"], tot["b_cover"], tot["after"], tot["a_in"], tot["a_line"], tot["a_cover"], worst_ms,
		(Time.get_ticks_msec() - t0) / 1000.0])
	get_tree().quit(1 if int(tot["after"]) > 0 else 0)


func _stage(wv: int, sd: int) -> Dictionary:
	Game.save_path = "user://tour_sightlines_%d.json" % OS.get_process_id()
	Game.new_profile()
	seed(77)
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var ds := DeckScreen.new(sd)
	add_child(ds)
	await frames(2)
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
	await frames(2)
	var F: DeckField = ds.field
	ds._start_wave()
	ds._tally_done()
	var out := {}
	for k in KEYS:
		out[k] = 0
	var plan: Array = F._tour.duplicate(true)
	for mode in ["b", "a"]:
		F._tour = plan.duplicate(true)
		F.tour_dodge = mode == "a"
		for k in F._tour.size():
			var t1 := Time.get_ticks_usec()
			F._tour_aim(k)
			if mode == "a":
				worst_ms = maxf(worst_ms, (Time.get_ticks_usec() - t1) / 1000.0)
			var S: Array = F._tour[k]
			if S[1] == null:
				continue  # (the glide home: the battle camera's pose)
			for P in [S[1], S[2]]:
				var V: Array = F.tour_view(P, null)
				if mode == "a":
					out["keys"] += 1
				if bool(V[0]) or bool(V[1]) or float(V[2]) > DeckField.TOUR_COVER_MAX:
					out["before" if mode == "b" else "after"] += 1
					out[mode + "_in"] += int(bool(V[0]))
					out[mode + "_line"] += int(bool(V[1]))
					out[mode + "_cover"] += int(float(V[2]) > DeckField.TOUR_COVER_MAX)
					if OS.get_environment("TS_VERBOSE") != "":
						var rf := F.cam_probe.reach(F._probe_pivot(P[0]), DeckField._pose_eye(P), F.hill_h, 0.25, DeckField._tour_skip(float(P[1])))
						printerr("  %s stage %d seed %d shot %d (%s): inside %s, line cut %s (clear to %.2f), hidden %.0f%% (most by %s, %.0f%%); dist %.1f pitch %.2f yaw %.2f" % [
							"before" if mode == "b" else "AFTER", wv, sd, k, str(S[6][0]), V[0], V[1], rf, float(V[2]) * 100.0, V[3][0], float(V[3][1]) * 100.0, P[1], P[2], P[3]])
	F._tour = plan
	F.tour_dodge = true
	ds.queue_free()
	await frames(2)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(Game.save_path))
	return out
