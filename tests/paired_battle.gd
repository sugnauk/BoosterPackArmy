extends "res://tests/deck_battle.gd"
## Paired battle fixtures (#65): positioning isolated from economy and card choice. For each seed one army is built
## the same way every time (the same starting picks, boosters, keeps and retinue, so the same cards, troops and
## enemy), then fought once per variant, each changing exactly one thing against the baseline (Auto boxes, default
## formation, default routes):
##   counter_form    each box takes the formation the recon counsels (the careful bot's rule: skirmish vs shooters,
##                   square vs riders, else shield wall then horns)
##   column_form     each box marches in column (a formation chosen against the recon's advice)
##   mirror          the boxes stand mirrored across the field (same shapes and members, other side)
##   shuffled_ranks  each box's members are laid out in a seeded random order instead of by role
##   supports_front  each box's supports and shooters stand in the front rank, its fighters behind
## Every fight is a quick battle (BattleSim's own ticks, as in the game). The army's fingerprint is checked identical
## across a seed's variants, so only the declared variable differs. Results are reported per seed and as the mean
## change against the baseline, neutral and negative cases included; nothing is enforced (it is evidence, not a gate).
##   godot --headless --path . res://tests/paired_battle.tscn
## Env: PB_SEEDS (default 11,22,33), PB_STAGE (the stage fought, default 8), PB_PACKS (boosters opened first, default
## PB_STAGE / 2 + 2), PB_VARIANTS (comma list), PB_JSON=<file> (one JSON line per fight).

const VARIANTS := ["baseline", "counter_form", "column_form", "mirror", "shuffled_ranks", "supports_front"]


func _ready() -> void:
	get_tree().create_timer(3600.0).timeout.connect(func():
		printerr("FAIL: paired battles timed out")
		get_tree().quit(1))
	Engine.set_meta("headless_test", true)
	FL = Data.deck_run["battle"]["flankers"]
	var seeds: Array = [11, 22, 33]
	if OS.get_environment("PB_SEEDS") != "":
		seeds = Array(OS.get_environment("PB_SEEDS").split(",", false)).map(func(x): return int(x))
	var stage := int(OS.get_environment("PB_STAGE")) if OS.get_environment("PB_STAGE") != "" else 8
	var packs := int(OS.get_environment("PB_PACKS")) if OS.get_environment("PB_PACKS") != "" else stage / 2 + 2
	var vars: Array = VARIANTS.duplicate()
	if OS.get_environment("PB_VARIANTS") != "":
		vars = Array(OS.get_environment("PB_VARIANTS").split(",", false))
		if not vars.has("baseline"):
			vars.push_front("baseline")
	var rows: Array = []
	for sd in seeds:
		var base := {}
		for v in vars:
			var o: Dictionary = await fight(int(sd), str(v), stage, packs)
			rows.append(o)
			if v == "baseline":
				base = o
			else:
				check(str(o["army"]) == str(base["army"]), "seed %d %s: the same army as the baseline (only the %s differs)" % [int(sd), v, v])
			printerr("  seed %d %-15s %-8s lost %3d of %3d, kills %3d, king kills %2d, foes left %3d, %5.1fs" % [int(sd), v, o["outcome"], int(o["lost"]),
				int(o["troops"]), int(o["kills"]), int(o["king_kills"]), int(o["foes_left"]), float(o["time"])])
			if OS.get_environment("PB_JSON") != "":
				var jf := FileAccess.open(OS.get_environment("PB_JSON"), FileAccess.READ_WRITE if FileAccess.file_exists(OS.get_environment("PB_JSON")) else FileAccess.WRITE)
				if jf:
					jf.seek_end()
					jf.store_line(JSON.stringify(o))
					jf.close()
	# against the baseline, per variant: mean change in losses and time, and wins
	printerr("  paired summary (stage %d, %d seeds; negative lost = fewer casualties than the baseline):" % [stage, seeds.size()])
	for v in vars:
		if v == "baseline":
			continue
		var dl := 0.0
		var dt := 0.0
		var wins := 0
		var bw := 0
		var n := 0
		var better := 0
		var worse := 0
		for sd in seeds:
			var b: Dictionary = rows.filter(func(x): return int(x["seed"]) == int(sd) and x["variant"] == "baseline")[0]
			var o: Dictionary = rows.filter(func(x): return int(x["seed"]) == int(sd) and x["variant"] == v)[0]
			var d := int(o["lost"]) - int(b["lost"])
			dl += d
			dt += float(o["time"]) - float(b["time"])
			wins += 1 if o["outcome"] == "victory" else 0
			bw += 1 if b["outcome"] == "victory" else 0
			better += 1 if d < 0 else 0
			worse += 1 if d > 0 else 0
			n += 1
		printerr("    %-15s lost %+6.1f, time %+6.1fs, victories %d/%d (baseline %d/%d); fewer losses on %d seeds, more on %d, same on %d" % [v,
			dl / maxf(1, n), dt / maxf(1, n), wins, n, bw, n, better, worse, n - better - worse])
	printerr("paired battle: %d failures" % failures)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://paired_battle_profile.json"))
	get_tree().quit(1 if failures > 0 else 0)


## One army for seed sd, built the same way every time, fought at stage st in quick mode with variant v applied.
func fight(sd: int, v: String, st: int, np: int) -> Dictionary:
	Game.save_path = "user://paired_battle_profile.json"
	Game.new_profile()
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var ds := DeckScreen.new(sd)
	add_child(ds)
	await frames(3)
	ds.field.autopilot = true
	ds.field.quick = true
	ds.field.fixed_dt = 0.05
	var r := ds.run
	r.manual = false
	if not r.start_hand.is_empty():
		r.pick_start(start_pick(r, true))
		ds._close_overlay()
	# the progression of a run that won its way to stage st, with np boosters to open (as BOT_START does)
	r.wave = st
	r.wins = st - 1
	r.at_stage = st - 1
	for k in range(1, st):
		r.conquered[k] = true
	for k in np:
		r.pending.append({"kind": "free", "tier": r.tier_for_wave(st)})
	r.close_pack()
	while not r.pending.is_empty():
		var p := r.open_pack()
		var sc: Array = []
		for i in p["offers"].size():
			sc.append([_value(p["offers"][i], true), i])
		sc.sort_custom(func(a, b): return a[0] > b[0])
		r.keep(sc[0][1])
		r.keep(sc[1][1])
		r.close_pack()
	var best := -1
	var bn := 0
	for s in r.stacks:
		if DeckCards.is_front(Data, s["card"]) and not FL.has(DeckCards.body(Data, s["card"])) and int(s["troops"]) > bn:
			bn = int(s["troops"])
			best = int(s["sid"])
	Battalions.set_retinue(r, best)
	Battalions.organize(r, true)
	for b in r.battalions:
		r.set_end(int(b["id"]), "engage")
	var army := []
	for s in r.stacks:
		army.append([str(s["card"].get("id", "")), str(s["card"].get("r", "")), int(s["troops"]), snappedf(float(s.get("vet", 1.0)), 0.001)])
	army.sort()
	_apply(r, v, sd)
	ds._changed()
	var troops := 0
	for d in r.deployed():
		troops += int(d["troops"])
	ds._start_wave()
	ds._tally_done()
	var guard := 0
	while ds.overlay == null and guard < 40000:
		guard += 1
		await get_tree().process_frame
	var rep: Dictionary = r.history[-1] if not r.history.is_empty() else {}
	var L: Dictionary = ds.field.last_out
	var kills := 0
	for sid in L.get("stacks", {}):
		kills += int(L["stacks"][sid]["kills"])
	var o := {"seed": sd, "variant": v, "stage": st, "army": JSON.stringify(army), "troops": troops, "outcome": str(rep.get("outcome", "none")),
		"lost": int(rep.get("lost", 0)), "kills": kills, "king_kills": int(L.get("king_kills", 0)), "king_dead": bool(L.get("king_dead", false)),
		"foes_left": int(rep.get("foes_left", 0)), "time": float(L.get("time", 0.0)), "flank": [int(L.get("flank_hits", 0)), int(L.get("flanked", 0))]}
	ds.queue_free()
	await frames(2)
	return o


## The one variable each fixture changes (see the header).
func _apply(r: DeckRun, v: String, sd: int) -> void:
	var bids: Array = r.battalions.filter(func(b): return not r.battalion_sids(int(b["id"])).is_empty()).map(func(b): return int(b["id"]))
	var rng := RandomNumberGenerator.new()
	rng.seed = sd * 7919 + 3
	match v:
		"counter_form":
			for i in bids.size():
				r.set_form(int(bids[i]), _counter(r, i == 0))
		"column_form":
			var F: Array = Battalions.forms()
			var col := "column" if F.has("column") else str(F[-1])
			for bid in bids:
				r.set_form(int(bid), col)
		"mirror":
			for bid in bids:
				var at := Battalions.at_of(r, int(bid))
				var w := Battalions.size_of(r.battalion(int(bid))).x
				var to := Vector2i(r.board.cols - at.x - w, at.y)
				if to != at and not Battalions.place(r, int(bid), to):
					printerr("    (mirror: box %d could not stand at %s)" % [int(bid), str(to)])
				r.battalion(int(bid))["route"] = Battalions.default_route(r, int(bid))
		"shuffled_ranks", "supports_front":
			for bid in bids:
				var sids: Array = Battalions.members(r, int(bid))
				if v == "shuffled_ranks":
					for i in range(sids.size() - 1, 0, -1):
						var j := rng.randi_range(0, i)
						var t = sids[i]
						sids[i] = sids[j]
						sids[j] = t
				else:
					var back: Array = sids.filter(func(s): return DeckCards.cat(Data, r.stack(int(s))["card"]) in ["support", "ranged", "economy"])
					sids = back + sids.filter(func(s): return not back.has(s))
				for t in Battalions.cells_of(r, int(bid)):
					if r.board.at(t) in sids:
						r.board.place.erase(t)
				Battalions._lay(r, int(bid), sids)
