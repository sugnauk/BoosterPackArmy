extends Node
## The slice benchmark (issue #51): the slice's ten cards against its three encounters (Slice.ENCOUNTERS), in each mode
## (A the current game, B small battalions + live bonds, C B + the commander) with a good and a bad deployment, on
## matched seeds (the same seed: the same enemy, field and rolls for every mode and deployment). Every fight is a quick
## battle (the real ticks, no 3D) with the king on autopilot (in C: at his post, the autopilot commander giving orders).
##   godot --headless --path . res://tests/slice_bench.tscn
## Env: SLICE_SEEDS (default 6), SLICE_MODES (ABC), SLICE_ENCS (front,flank,ranged), SLICE_OUT (a JSON file of every
## fight), SLICE_CHECK=1 (the CI check instead: the bonds turn on and off as they should, a bad deployment costs more
## than a good one in B, the commander completes a battle without the king fighting, the baseline is untouched).

var failures := 0
var rows: Array = []


func check(cond: bool, msg: String) -> void:
	printerr(("ok  - " if cond else "FAIL: ") + msg)
	if not cond:
		failures += 1


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func _ready() -> void:
	get_tree().create_timer(float(OS.get_environment("SLICE_TIMEOUT")) if OS.get_environment("SLICE_TIMEOUT") != "" else 3000.0).timeout.connect(func():
		printerr("FAIL: slice bench timed out")
		get_tree().quit(1))
	Engine.set_meta("headless_test", true)
	if OS.get_environment("SLICE_CHECK") != "":
		await run_checks(self)
	else:
		await bench()
	Slice.forced = ""
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://slice_bench_profile.json"))
	get_tree().quit(1 if failures > 0 else 0)


## One fight: mode m, encounter enc, deployment dep, seed sd. Returns the row of metrics. keep: leave the screen up
## (the caller frees it) and stop at the start of the fight when `at_start` is set.
static func fight(host: Node, m: String, enc: String, dep: String, sd: int) -> Dictionary:
	Slice.forced = m
	Game.save_path = "user://slice_bench_profile.json"
	Game.new_profile()
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var ds := DeckScreen.new(sd)
	host.add_child(ds)
	for k in 3:
		await host.get_tree().process_frame
	ds._close_overlay()
	ds.field.autopilot = true
	ds.field.quick = true
	ds.field.fixed_dt = 0.05
	Slice.setup_run(ds.run, enc, dep, m)
	ds._changed()
	ds._start_wave()
	ds._tally_done()
	var guard := 0
	while ds.overlay == null and guard < 40000:
		guard += 1
		await host.get_tree().process_frame
	var L: Dictionary = ds.field.last_out
	var X: Dictionary = L.get("slice", {})
	var lost := 0
	var start := 0
	for sid in L.get("stacks", {}):
		lost += int(L["stacks"][sid]["lost"])
		start += int(L["stacks"][sid]["lost"]) + int(L["stacks"][sid]["troops"])
	var won := not bool(L.get("king_dead", false)) and int(X.get("foes_left", 1)) == 0 and str(L.get("outcome", "won")) != "defeat" and str(L.get("outcome", "")) != "timeout" and float(L.get("time", 0.0)) < 239.0
	var row := {"mode": m, "enc": enc, "dep": dep, "seed": sd, "won": won, "outcome": str(L.get("outcome", "")), "king_dead": bool(L.get("king_dead", false)),
		"lost": lost, "of": start, "time": snappedf(float(L.get("time", 0.0)), 0.1), "first_kill": snappedf(float(L.get("first_kill", -1.0)), 0.1),
		"foes_left": int(X.get("foes_left", -1)), "foes0": int(X.get("foes0", 0)),
		"king_dealt": roundi(float(X.get("king_dealt", 0.0))), "army_dealt": roundi(float(X.get("army_dealt", 0.0))),
		"king_hp": snappedf(float(X.get("king_hp", 0.0)), 0.01), "commands": int(X.get("commands", 0)), "first_cmd": float(X.get("first_cmd", -1.0)),
		"bonds": X.get("bonds", {}), "flank": [int(L.get("flank_hits", 0)), int(L.get("flanked", 0))],
		"why": (X.get("orders", []) as Array).map(func(o): return str(o["why"]))}
	ds.queue_free()
	for k in 2:
		await host.get_tree().process_frame
	return row


func bench() -> void:
	var seeds := int(OS.get_environment("SLICE_SEEDS")) if OS.get_environment("SLICE_SEEDS") != "" else 6
	var modes := OS.get_environment("SLICE_MODES") if OS.get_environment("SLICE_MODES") != "" else "ABC"
	var encs: Array = (OS.get_environment("SLICE_ENCS") if OS.get_environment("SLICE_ENCS") != "" else "front,flank,ranged").split(",")
	var t0 := Time.get_ticks_msec()
	for enc in encs:
		for m in modes:
			for dep in ["good", "bad"]:
				for k in seeds:
					var r: Dictionary = await fight(self, m, enc, dep, 1000 + k * 37)
					rows.append(r)
					printerr("  %s %s %-4s seed %d: %s in %5.1fs, lost %2d/%d, foes left %3d/%d, king %4d vs army %5d dmg, %d orders %s" % [enc, m, dep, r["seed"],
						"WON " if r["won"] else ("KING" if r["king_dead"] else "LOST"), r["time"], r["lost"], r["of"], r["foes_left"], r["foes0"],
						r["king_dealt"], r["army_dealt"], r["commands"], str(r["bonds"]) if not (r["bonds"] as Dictionary).is_empty() else ""])
	printerr("\nSUMMARY (%d fights, %.0f s)" % [rows.size(), (Time.get_ticks_msec() - t0) / 1000.0])
	printerr("enc     mode dep   win%%  lost%%  time  foes-left%%  king%%dmg  orders")
	for enc in encs:
		for m in modes:
			for dep in ["good", "bad"]:
				var R: Array = rows.filter(func(r): return r["enc"] == enc and r["mode"] == m and r["dep"] == dep)
				if R.is_empty():
					continue
				printerr(_line(enc, m, dep, R))
	if OS.get_environment("SLICE_OUT") != "":
		var f := FileAccess.open(OS.get_environment("SLICE_OUT"), FileAccess.WRITE)
		f.store_string(JSON.stringify(rows, " "))


static func _line(enc: String, m: String, dep: String, R: Array) -> String:
	var w := 0.0
	var lost := 0.0
	var tm := 0.0
	var fl := 0.0
	var kd := 0.0
	var ad := 0.0
	var cmd := 0.0
	for r in R:
		w += 1.0 if r["won"] else 0.0
		lost += float(r["lost"]) / maxf(1.0, float(r["of"]))
		tm += float(r["time"])
		fl += float(r["foes_left"]) / maxf(1.0, float(r["foes0"]))
		kd += float(r["king_dealt"])
		ad += float(r["army_dealt"])
		cmd += float(r["commands"])
	var n := float(R.size())
	return "%-7s %s    %-4s  %3.0f  %5.0f  %4.0f  %9.0f  %7.1f  %5.1f" % [enc, m, dep, 100.0 * w / n, 100.0 * lost / n, tm / n, 100.0 * fl / n, 100.0 * kd / maxf(1.0, kd + ad), cmd / n]


# ------------------------------------------------------------------ the CI check (tests/quick_battle.gd runs it too)
static func run_checks(T: Node) -> void:
	check_small_boxes(T)
	await check_bonds(T)
	# B: the same cards and seed, a good and a bad deployment: the bad one costs more (in at least two encounters)
	var worse := 0
	for enc in ["front", "flank", "ranged"]:
		var g: Dictionary = await fight(T, "B", enc, "good", 1000)
		var b: Dictionary = await fight(T, "B", enc, "bad", 1000)
		var gs := _score(g)
		var bs := _score(b)
		printerr("    B %s: good %s (lost %d, foes left %d), bad %s (lost %d, foes left %d)" % [enc, "won" if g["won"] else "lost", g["lost"], g["foes_left"],
			"won" if b["won"] else "lost", b["lost"], b["foes_left"]])
		if gs > bs:
			worse += 1
	T.check(worse >= 2, "B: a bad deployment of the same cards does worse than a good one on the same seed (%d of 3 encounters)" % worse)
	# C: the commander finishes a battle with the king at his post, giving orders
	var c: Dictionary = await fight(T, "C", "flank", "good", 1000)
	T.check(float(c["time"]) < 239.0, "C: the battle runs to its end with the king at his post, no king input (%s in %.0f s)" % ["won" if c["won"] else "lost", c["time"]])
	T.check(int(c["commands"]) >= 2, "C: the commander answers the enemy at least twice in a battle (%d orders: %s)" % [c["commands"], ", ".join(c["why"])])
	T.check(int(c["king_dealt"]) * 4 < int(c["army_dealt"]), "C: the army, not the king, does the fighting (king %d vs army %d damage)" % [c["king_dealt"], c["army_dealt"]])
	# A: the flag's baseline is the game as it is (no bonds, no commander, a box of ten)
	var a: Dictionary = await fight(T, "A", "front", "good", 1000)
	T.check((a["bonds"] as Dictionary).is_empty() and int(a["commands"]) == 0, "A: the baseline has no bonds and no commander")
	Slice.forced = ""
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://slice_bench_profile.json"))


## [#44] B from the first cards: new cards fill 2-3 small boxes (partial, never sealed), each with an order; the boxes
## survive a save and load; without the flag the same cards fill one box of ten as before.
static func check_small_boxes(T: Node) -> void:
	for m in ["B", "-"]:
		Slice.forced = m
		var r := DeckRun.new(Data, 77)
		r.manual = false
		for d in Slice.DECK.slice(0, 7):
			r.add_card(DeckCards.make(Data, "recruit", str(d[0]), 0, str(d[1])))
		var sizes: Array = r.battalions.map(func(b): return Battalions.members(r, int(b["id"])).size())
		if m == "B":
			var sealed := r.battalions.any(func(b): return bool(b.get("sealed", false)))
			T.check(r.battalions.size() == 3 and sizes.max() <= Slice.SMALL_MAX and sizes.min() >= 2 and not sealed and Battalions.multi(r),
				"B: seven cards make three small battalions %s, none sealed, routes and orders on" % str(sizes))
			T.check(r.battalions.all(func(b): return str(b.get("order", "")) != ""), "B: every small battalion has an order (%s)" % str(r.battalions.map(func(b): return b.get("order", ""))))
			var save := r.battalions_to_save()
			var r2 := DeckRun.new(Data, 77)
			r2.board = r.board
			r2.stacks = r.stacks
			r2.battalions_from_save(JSON.parse_string(JSON.stringify(save)))
			T.check(r2.battalions.size() == 3 and r2.battalions.map(func(b): return Battalions.members(r2, int(b["id"])).size()) == sizes,
				"B: the small battalions come back from a save as they were")
		else:
			T.check(sizes[0] == 7 and not Battalions.multi(r), "off: the same cards fill one box as before %s" % str(sizes))
	Slice.forced = ""


## How well a fight went: a win, then the share of the enemy beaten, less the share of your men lost.
static func _score(r: Dictionary) -> float:
	return (1.0 if r["won"] else 0.0) + (1.0 - float(r["foes_left"]) / maxf(1.0, float(r["foes0"]))) - float(r["lost"]) / maxf(1.0, float(r["of"]))


## [#48] A support bond: on in range, off out of range (past the hysteresis), back on, off when its source dies.
static func check_bonds(T: Node) -> void:
	Slice.forced = "B"
	Game.save_path = "user://slice_bench_profile.json"
	Game.new_profile()
	var ds := DeckScreen.new(1000)
	T.add_child(ds)
	for k in 3:
		await T.get_tree().process_frame
	ds._close_overlay()
	ds.field.autopilot = true
	ds.field.quick = true
	ds.field.fixed_dt = 0.05
	Slice.setup_run(ds.run, "front", "good", "B")
	ds._changed()
	ds._start_wave()
	ds._tally_done()
	await T.get_tree().process_frame
	var F: DeckField = ds.field
	F.paused = true
	var ctl: BattalionCtl = F.bctl
	T.check(ctl != null and ctl.slice.has("bonds") and ctl.bats.size() == 3, "B: three small battalions from the first battle, with live bonds")
	if ctl == null or not ctl.slice.has("bonds"):
		ds.queue_free()
		return
	var bonds: LiveBonds = ctl.slice["bonds"]
	var line: Dictionary = ctl.bats[0]
	var arch: Dictionary = ctl.bats[1]
	bonds.tick(0.1)
	T.check(bonds.on(int(line["bid"]), "support"), "support: the shield line beside the drummers' box is supported (%s)" % str(bonds.why(int(line["bid"]))))
	T.check(bonds.on(int(arch["bid"]), "screen"), "screen: the archers behind the shield line are screened")
	var gap := ctl.anchor(arch).distance_to(ctl.anchor(line))
	var dir := (ctl.anchor(arch) - ctl.anchor(line)).normalized()
	var push := dir * (LiveBonds.SUP_ON - gap + 15.0)
	_shift(F, ctl, arch, push)
	bonds.tick(0.1)
	T.check(bonds.on(int(line["bid"]), "support"), "support: just past the turn-on range it stays on (hysteresis)")
	_shift(F, ctl, arch, Vector2(300.0, 0.0))
	bonds.tick(0.1)
	T.check(not bonds.on(int(line["bid"]), "support") and not F.sim.pos_fx.has(int(line["ids"][0])), "support: out of range it turns off, and the soldiers lose the bonus")
	_shift(F, ctl, arch, Vector2(-300.0, 0.0) - push)
	bonds.tick(0.1)
	T.check(bonds.on(int(line["bid"]), "support") and float(F.sim.pos_fx.get(int(line["ids"][0]), [1.0])[0]) > 1.0, "support: back in range it returns")
	for i in bonds.S[int(arch["bid"])]["sup_ids"]:
		F.sim.alive[i] = 0
	bonds.tick(0.1)
	T.check(not bonds.on(int(line["bid"]), "support"), "support: when the source's men are dead it turns off")
	# brace: standing still braces after BRACE_T
	for k in 20:
		bonds.tick(0.1)
	T.check(bonds.on(int(line["bid"]), "brace"), "brace: the holding shield line braces after standing %.1f s" % LiveBonds.BRACE_T)
	var t0 := Time.get_ticks_usec()
	for k in 200:
		bonds.tick(0.1)
	var us := (Time.get_ticks_usec() - t0) / 200.0
	T.check(us < 6000.0, "bonds: a tick costs %.0f us (3 boxes, at 10 Hz; well under a frame even on a loaded machine)" % us)
	F.paused = false
	ds.queue_free()
	for k in 2:
		await T.get_tree().process_frame


## Move a box (its companies and men) by d.
static func _shift(F: DeckField, ctl: BattalionCtl, st: Dictionary, d: Vector2) -> void:
	for ci in st["cis"]:
		var C: Dictionary = F.sim.comps[int(ci)]
		C["anchor"] = (C["anchor"] as Vector2) + d
	for i in st["ids"]:
		F.sim.pos[i] += d
		F.sim.anchor[i] += d
