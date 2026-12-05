extends Node
## Battle bots: two scripted kings play the opening waves of a campaign on the real battlefield (DeckField), headless.
##   godot --headless --path . res://tests/deck_battle.tscn
## The difficulty is tuned so that choices matter:
##   careful: quality over quantity, stays near the village's support, supports beside the melee, fast units on the
##            flanks, scouts, rests before bosses, forages when food runs short, keeps cash for interest;
##   greedy:  keeps whatever brings the most troops, over-expands, no scouting, presses on regardless.
## Balance is being reworked: the bots must play through; their wave counts are reported, not enforced. Env overrides for tuning: BOT_WAVES, BOT_ONLY (careful|greedy),
## ET_BASE / ET_LIN / ET_POW / E_STAT (enemy army size and strength). Late stages:
## BOT_START=S starts the run at stage S with BOT_PACKS (default S / 2) of that stage's boosters opened first.
## BOT_DT=<seconds> plays at another frame time (the fixed-rate sim must give the same results).
## BOT_QUICK=1 fights every wave as a quick battle (QuickBattle: the same ticks, no 3D presentation; 2-3x
## faster, the sim being most of the cost). Each wave's line starts with its wall time, so a full and a quick run can be set side by side; BOT_PROF=1
## adds where the time went (the Prof timing hooks).
## tests/quick_battle.tscn plays the same waves both ways and checks the outcomes match.
## Evidence across seeds and skill (#63): BOT_SEED=<run seed> (default 2024), BOT_STRATS=careful,greedy,novice (novice:
## a poor player who picks, buys and forms up at random, seeded) and BOT_JSON=<file> appends one JSON line per bot with
## its wins, draws, losses, first loss, casualties, gold and final strength. tools/bot_seeds.py runs many seeds in
## parallel and sums them up.

var failures := 0
var FL: Array = []
var _sup_full := false  # careful has supports enough (SUP_N)
var outcomes: Array = []  # per wave: what the battle left behind (tests/quick_battle.gd compares them)
var novice_rng := RandomNumberGenerator.new()  # the novice bot's choices (seeded from the run seed)
var last_result := {}  # the last play()'s figures (BOT_JSON)


func check(cond: bool, msg: String) -> void:
	printerr(("ok  - " if cond else "FAIL: ") + msg)
	if not cond:
		failures += 1


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func _ready() -> void:
	get_tree().create_timer(float(OS.get_environment("BOT_TIMEOUT")) if OS.get_environment("BOT_TIMEOUT") != "" else 1500.0).timeout.connect(func():
		printerr("FAIL: battle bot timed out")
		get_tree().quit(1))
	Engine.set_meta("headless_test", true)
	var ET: Dictionary = Data.deck_run["enemy_troops"]
	for pair in [["ET_BASE", "base"], ["ET_LIN", "lin"], ["ET_POW", "pow"]]:
		if OS.get_environment(pair[0]) != "":
			ET[pair[1]] = float(OS.get_environment(pair[0]))
	if OS.get_environment("ER_PER") != "":  # the early-game climb (run.json "enemy_ramp")
		Data.deck_run["enemy_ramp"]["per"] = float(OS.get_environment("ER_PER"))
	if OS.get_environment("BB_K") != "":  # the enemy's guns (run.json "bombard"): 0 switches them off
		Data.deck_run["bombard"]["dmg_k"] = float(OS.get_environment("BB_K"))
	if OS.get_environment("BB_EVERY") != "":
		Data.deck_run["bombard"]["every"] = float(OS.get_environment("BB_EVERY"))
	if OS.get_environment("ER_TO") != "":
		Data.deck_run["enemy_ramp"]["to"] = int(OS.get_environment("ER_TO"))
	if OS.get_environment("F_SIDE") != "":  # side and rear hits (run.json battle.facing)
		Data.deck_run["battle"]["facing"]["side"] = float(OS.get_environment("F_SIDE"))
		Data.deck_run["battle"]["facing"]["rear"] = float(OS.get_environment("F_REAR"))
	if OS.get_environment("E_STAT") != "":
		Data.deck_run["enemy_stat"] = float(OS.get_environment("E_STAT"))
	if OS.get_environment("NO_ABIL") != "":
		Engine.set_meta("no_abil", true)  # A/B: the enemy abilities off (BattleSim reads it)
	FL = Data.deck_run["battle"]["flankers"]
	_tally_fixtures()
	var waves := int(OS.get_environment("BOT_WAVES")) if OS.get_environment("BOT_WAVES") != "" else 15
	var only := OS.get_environment("BOT_ONLY")
	var res := {}
	var strats: Array = ["careful", "greedy"]
	if OS.get_environment("BOT_STRATS") != "":
		strats = Array(OS.get_environment("BOT_STRATS").split(",", false))
	for strat in strats:
		if only != "" and only != strat:
			continue
		res[strat] = await play(strat, waves)
		if OS.get_environment("BOT_JSON") != "":
			var jf := FileAccess.open(OS.get_environment("BOT_JSON"), FileAccess.READ_WRITE if FileAccess.file_exists(OS.get_environment("BOT_JSON")) else FileAccess.WRITE)
			if jf:
				jf.seek_end()
				jf.store_line(JSON.stringify(last_result))
				jf.close()
	if only == "" and res.has("careful") and res.has("greedy"):
		var c := int(res["careful"])
		var g := int(res["greedy"])
		# balance is being reworked with the 100-stage campaign: the bots must play through, and their results are
		# reported, not enforced
		check(c >= 1 and g >= 1, "both bots win battles on the real battlefield (careful %d, greedy %d victories)" % [c, g])
		printerr("  balance (info only): careful %d victories, greedy %d victories" % [c, g])
	printerr("deck battle: %d failures" % failures)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://deck_battle_profile%s.json" % OS.get_environment("BOT_TAG")))
	get_tree().quit(1 if failures > 0 else 0)


## quick: 1 quick battles, 0 the full 3D battle, -1 as BOT_QUICK says.
func play(strat: String, waves: int, quick := -1) -> int:
	Game.save_path = "user://deck_battle_profile%s.json" % OS.get_environment("BOT_TAG")  # (BOT_TAG: parallel runs)
	Game.new_profile()
	# a fixed king, so the origin (e.g. a premium first booster) doesn't vary between runs
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var run_seed := int(OS.get_environment("BOT_SEED")) if OS.get_environment("BOT_SEED") != "" else 2024
	novice_rng.seed = run_seed * 31 + 7
	var ds := DeckScreen.new(run_seed)
	add_child(ds)
	await frames(3)
	ds.field.autopilot = true
	ds.run.manual = false  # the bots: new cards join the box being built on their own (Battalions.auto_place)
	if quick >= 0:
		ds.field.quick = quick == 1
	printerr("  [%s] %s battles" % [strat, "quick" if ds.field.quick else "full 3D"])
	# BOT_DT: the frame time (default 0.05). The sim ticks at a fixed rate whatever it is, so the results must match
	ds.field.fixed_dt = float(OS.get_environment("BOT_DT")) if OS.get_environment("BOT_DT") != "" else 0.05
	var careful := strat == "careful"
	var novice := strat == "novice"
	# the starting hand: each bot picks by its own rule
	if not ds.run.start_hand.is_empty():
		ds.run.pick_start(_novice_pick(ds.run) if novice else start_pick(ds.run, careful))
		ds._close_overlay()
	var cleared := 0  # real victories (a timeout is a draw, #64)
	var draws := 0
	var losses := 0
	var first_loss := -1  # the stage of the first battle not won
	var attempts := 0
	var stall := 0  # draws in a row on the same stage
	var legacy_n := 0  # waves the legacy tile resolver was also asked about (#70)
	var legacy_agree := 0
	var debriefs := 0
	Prof.on = OS.get_environment("BOT_PROF") != ""  # BOT_PROF=1: where the time goes (the combat timing hooks)
	Prof.acc = {}
	var t0 := Time.get_ticks_msec()
	var start := int(OS.get_environment("BOT_START")) if OS.get_environment("BOT_START") != "" else 1
	if start > 1:
		var r0 := ds.run
		r0.wave = start
		r0.wins = start - 1  # the progression of a run that won its way here
		r0.at_stage = start - 1
		for k in range(1, start):
			r0.conquered[k] = true
		var np := int(OS.get_environment("BOT_PACKS")) if OS.get_environment("BOT_PACKS") != "" else start / 2
		for k in np:
			r0.pending.append({"kind": "free", "tier": r0.tier_for_wave(start)})
		r0.gold += start * 6
	var btime := 0.0
	var wall := 0.0
	var nw := 0
	var bought := 0
	var retrains := 0
	var gold_in := 0
	for w in waves:
		var r := ds.run
		ds._close_overlay()
		r.close_pack()
		# the shop
		var reserve := (10 if r.wave > 4 else 0) if careful else 0
		for i in r.shop.size():
			var e: Dictionary = r.shop[i]
			var want: bool = e["kind"] in (["support", "age", "elite", "mythic", "attack"] if careful else ["attack", "elite", "mythic", "age", "support"])
			if novice:
				want = novice_rng.randf() < 0.5
			if want and r.gold - int(e["price"]) >= reserve:
				if r.buy(i):
					bought += 1
		# careful: retrain a battalion that has fallen an age behind, when the gold is there
		if careful:
			for s in r.deployed():
				if r.card_age(s["card"]) > 0 and r.card_age(s["card"]) < r.troop_age():
					var ro: Array = r.retrain_options(int(s["sid"]))
					if not ro.is_empty() and r.gold - int(ro[0]["cost"]) >= reserve and r.retrain(int(s["sid"]), str(ro[0]["id"])):
						retrains += 1
		# boosters: careful values quality (and supports); greedy values sheer numbers
		while not r.pending.is_empty():
			# careful keeps supports to about one card in SUP_N (they buff the fighters; they do not fight)
			var ns := 0
			for s in r.stacks:
				ns += 1 if DeckCards.cat(Data, s["card"]) == "support" else 0
			var sup_n := int(OS.get_environment("SUP_N")) if OS.get_environment("SUP_N") != "" else 5
			_sup_full = sup_n > 0 and ns * sup_n >= maxi(sup_n, r.stacks.size())
			var p := r.open_pack()
			var sc: Array = []
			for i in p["offers"].size():
				var c: Dictionary = p["offers"][i]
				sc.append([_value(c, careful), i])
			sc.sort_custom(func(a, b): return a[0] > b[0])
			if novice:
				for i in sc.size():
					sc[i][0] = novice_rng.randf()
				sc.sort_custom(func(a, b): return a[0] > b[0])
			r.keep(sc[0][1])
			r.keep(sc[1][1])
			r.close_pack()
		if careful:
			# quality over quantity: sell the weakest companies past a size
			var sup := maxi(250, int(r.troops_for(r.wave) * (float(OS.get_environment("CAP_K")) if OS.get_environment("CAP_K") != "" else 0.6)))
			while r.troops_total() > int(sup * 1.15) and r.stacks.size() > 3:
				var worst := -1
				var wv := 1e18
				for s in r.stacks:
					var v := _value(s["card"], true) / maxf(1.0, int(s["card"]["n"]))
					if v < wv:
						wv = v
						worst = int(s["sid"])
				if r.sell(worst) <= 0:
					break
		elif not novice:
			while r.gold >= r.expand_cost() and r.board.cols < 40:
				r.expand("right" if r.expansions % 2 == 0 else "left")
		# the retinue first (the biggest front-line company marches with the king), then the battalions
		var best := -1
		var bn := 0
		for s in r.stacks:
			if DeckCards.is_front(Data, s["card"]) and not FL.has(DeckCards.body(Data, s["card"])) and int(s["troops"]) > bn:
				bn = int(s["troops"])
				best = int(s["sid"])
		Battalions.set_retinue(r, best)
		if novice:
			_deploy_novice(r)
		else:
			_deploy(r, careful)
		ds._changed()
		if OS.get_environment("BOT_DEBUG") != "":
			var dn := 0
			for s in r.deployed():
				dn += int(s["troops"])
			printerr("    retinue %d at %s king %s" % [r.retinue, str(r.board.tile_of(r.retinue)), str(r.board.king)])
			printerr("    pre: stacks %d deployed %d (%d troops of %d) battalions %s" % [r.stacks.size(), r.deployed().size(), dn, r.troops_total(), str(r.battalions.map(func(b): return [b["name"], r.battalion_sids(int(b["id"])).size(), b.get("sealed", false)]))])
		var w0 := Time.get_ticks_msec()
		var before := snap(r)
		var stage0 := r.wave
		var legacy := legacy_verdict(r)
		ds._start_wave()
		if OS.get_environment("BOT_DEBUG") != "":
			var dn2 := 0
			for s in r.deployed():
				dn2 += int(s["troops"])
			printerr("    start: deployed %d (%d troops)" % [r.deployed().size(), dn2])
			for s in r.stacks:
				if r.board.tile_of(int(s["sid"])) == Vector2i(-1, -1):
					printerr("      benched %d %s %d troops (%s/%s)" % [int(s["sid"]), str(s["card"].get("unit", s["card"].get("id", "?"))), int(s["troops"]), DeckCards.cat(Data, s["card"]), Tactics.move_of(Data, s["card"])])
		ds._tally_done()
		var guard := 0
		while ds.overlay == null and guard < 40000:
			guard += 1
			await get_tree().process_frame
		if guard >= 40000:
			check(false, "[%s] the battle on stage %d finished" % [strat, stage0])
			break
		var oc := tally(before, r)
		if oc.begins_with("bad:"):
			check(false, "[%s] stage %d: %s" % [strat, stage0, oc.substr(4)])
			break
		var ws := (Time.get_ticks_msec() - w0) / 1000.0
		wall += ws
		nw += 1
		var rep: Dictionary = r.history[-1] if not r.history.is_empty() else {}
		outcomes.append(_outcome(ds, rep))
		gold_in += int(rep.get("gold", 0))
		btime += float(ds.field.last_out.get("time", 0.0))
		printerr("  [%s] %5.1fs wall %3.0fs (contact %.0fs)  wave %d vs %s (%s%s): enemy %d, lost %d, army %d (%d stacks), flank %d/%d, %s" % [strat, ws, float(ds.field.last_out.get("time", 0.0)), float(ds.field.last_out.get("first_kill", -1.0)),
			rep.get("wave", 0), rep.get("army", "?"), r.wave_def(int(rep.get("wave", 1)))["rarity"], ", BOSS" if str(rep.get("boss", "")) != "" else "",
			int(r.wave_def(int(rep.get("wave", 1)))["troops"]), int(rep.get("lost", 0)), r.troops_total(), r.stacks.size(), int(ds.field.last_out.get("flank_hits", 0)), int(ds.field.last_out.get("flanked", 0)),
			"KING FELL" if rep.get("king_dead", false) else ("ARMY LOST" if rep.get("army_lost", false) else str(rep.get("outcome", "won")))])
		# [debrief] from two boxes the report explains the battle (section 12)
		var dbx: Node = ds.overlay.find_child("Debrief", true, false) if ds.overlay else null
		if dbx:
			debriefs += 1
			if debriefs <= 2:
				printerr("    debrief: %s" % " | ".join(dbx.find_children("*", "Label", true, false).map(func(l): return (l as Label).text)))
		attempts += 1
		legacy_n += 1
		legacy_agree += 1 if (oc == "win") == bool(legacy["cleared"]) else 0
		if oc != "win" and bool(legacy["cleared"]) or OS.get_environment("BOT_DEBUG") != "":
			printerr("    legacy tile resolver on this deployment: %s, lost %d (BattleSim: %s, lost %d)" % ["cleared" if legacy["cleared"] else "not cleared", int(legacy["lost"]), oc, int(rep.get("lost", 0))])
		if oc == "win":
			cleared += 1
			stall = 0
		elif oc == "draw":
			draws += 1
			stall += 1
		else:
			losses += 1
		if oc != "win" and first_loss < 0:
			first_loss = stage0
		if r.state == "over":
			break
		if stall >= 3:
			printerr("  [%s] stage %d drawn %d times in a row: the bot stops here" % [strat, stage0, stall])
			break
		ds._close_overlay()
		ds._after_report()
		await frames(2)
	printerr("  [%s] results: %d wins, %d draws, %d losses, %d attempts" % [strat, cleared, draws, losses, attempts])
	printerr("  [%s] legacy tile resolver (DeckSim, not the game's battle) agreed with BattleSim on %d of %d waves: not a balance signal" % [strat, legacy_agree, legacy_n])
	printerr("  [%s] %d victories in %.1fs (battle time %.0fs; battles %.1fs wall, %.1fs a wave)" % [strat, cleared, (Time.get_ticks_msec() - t0) / 1000.0, btime, wall, wall / maxf(1.0, nw)])
	if Prof.on:
		var keys: Array = Prof.acc.keys()
		keys.sort_custom(func(x, y): return int(Prof.acc[x]) > int(Prof.acc[y]))
		printerr("  [%s] time by part: %s" % [strat, ", ".join(keys.map(func(k): return "%s %.1fs" % [k, Prof.acc[k] / 1e6]))])
	printerr("  [%s] economy: %d gold earned, %d boosters bought (%.2f per wave), %d retrains, %d gold left" % [strat, gold_in, bought, float(bought) / maxf(1.0, cleared), retrains, ds.run.gold])
	var pw := 0
	for s in ds.run.stacks:
		pw += DeckCards.power(Data, s["card"], int(s["troops"]), float(s.get("vet", 1.0)))
	last_result = {"seed": run_seed, "strat": strat, "waves": waves, "wins": cleared, "draws": draws, "losses": losses, "attempts": attempts,
		"first_loss": first_loss, "stage": ds.run.wave, "over": ds.run.state == "over", "lost": ds.run.lost_total, "kills": ds.run.kills_total,
		"gold_earned": gold_in, "gold_left": ds.run.gold, "bought": bought, "retrains": retrains, "troops": ds.run.troops_total(),
		"stacks": ds.run.stacks.size(), "power": pw, "battle_s": btime}
	ds.queue_free()
	await frames(2)
	return cleared


## The legacy tile resolver's verdict (#70) on the run's current deployment, without touching the run: whether it
## clears the field before its own bell (its "won" is set on the bell too, with the survivors walking into the camp,
## so that alone means nothing) and what it loses. DeckSim is a rules sandbox for unit tests; the game's battles,
## and every balance figure, come from BattleSim through DeckField (full or quick).
static func legacy_verdict(r: DeckRun) -> Dictionary:
	var sim := DeckSim.new(r.db, r.seed * 1000 + r.wave)
	sim.timeout = float(r.RUN["wave_timeout"])
	sim.add_allies(r.deployed(), r.board.cols, r.board.rows)
	sim.add_enemies(r.next_wave())
	sim.begin()
	sim.run_to_end()
	var lost := 0
	var res := sim.results()
	for sid in res:
		lost += int(res[sid]["lost"])
	return {"cleared": sim.t < sim.timeout, "lost": lost}


## The run's bookkeeping before a battle (for tally()).
static func snap(r: DeckRun) -> Dictionary:
	return {"hist": r.history.size(), "wins": r.wins, "stage": r.wave, "claimed": r.claimed.has(r.wave), "state": r.state}


## What a battle really decided (#64): "win", "draw" or "loss", checked against the run's own books, or "bad:why"
## when the books don't add up (no fresh report, a draw that paid, a victory that didn't move on...). A surviving
## army is not a victory: only the report's outcome and the run's win count are.
static func tally(before: Dictionary, r: DeckRun) -> String:
	if r.history.size() != int(before["hist"]) + 1:
		return "bad:the battle left no fresh report (stale report)"
	var rep: Dictionary = r.history[-1]
	var st := int(before["stage"])
	if int(rep.get("wave", -1)) != st:
		return "bad:the report is for stage %d, not %d" % [int(rep.get("wave", -1)), st]
	var oc := str(rep.get("outcome", ""))
	if oc == "victory":
		var dw := 0 if bool(before["claimed"]) else 1
		if r.wins != int(before["wins"]) + dw or not r.claimed.has(st):
			return "bad:the victory was not credited once (wins %d -> %d)" % [int(before["wins"]), r.wins]
		if r.state != "over" and r.wave == st:
			return "bad:the victory did not march on from stage %d" % st
		return "win"
	if oc == "timeout":
		if r.wins != int(before["wins"]) or r.claimed.has(st) != bool(before["claimed"]) or int(rep.get("gold", 0)) != 0:
			return "bad:a draw was paid like a victory"
		if r.state != "over" and r.wave != st:
			return "bad:a draw moved the army on"
		return "draw"
	if oc == "defeat":
		if r.wins != int(before["wins"]) or int(rep.get("gold", 0)) != 0:
			return "bad:a defeat was paid"
		return "loss"
	return "bad:unknown outcome '%s'" % oc


## The tally's fixtures: a scripted win, draw (timeout), king's defeat and a stale report, on a bare run.
func _tally_fixtures() -> void:
	var cases := {"victory": "win", "timeout": "draw", "defeat": "loss"}
	for oc in cases:
		var r := DeckRun.new(Data, 77)
		r.pick_start(range(r.start_pick_n()))
		while not r.pending.is_empty():
			r.open_pack()
			r.keep(0)
			r.close_pack()
		var res := {}
		for s in r.stacks:
			res[int(s["sid"])] = {"troops": int(s["troops"]), "lost": 0, "kills": 1}
		var b := snap(r)
		r.state = "combat"
		r.finish_wave({"stacks": res, "camp_dmg": 0, "king_dead": oc == "defeat", "outcome": oc, "foes_left": 3 if oc == "timeout" else 0})
		var got := tally(b, r)
		check(got == cases[oc], "bot tally: a scripted %s counts as a %s (got %s)" % [oc, cases[oc], got])
		check(tally(snap(r), r).begins_with("bad:"), "bot tally: no fresh report after the %s is caught as stale" % oc)
	# a draw whose books were faked to pay out is caught
	var r2 := DeckRun.new(Data, 78)
	var b2 := snap(r2)
	r2.history.append({"wave": r2.wave, "outcome": "timeout", "gold": 5})
	check(tally(b2, r2).begins_with("bad:"), "bot tally: a draw that paid out is caught")


## What a wave's battle decided: the report and the field's results (kept for comparing a full and a quick run).
func _outcome(ds: DeckScreen, rep: Dictionary) -> Dictionary:
	var L: Dictionary = ds.field.last_out
	var st := {}
	for sid in L.get("stacks", {}):
		var S: Dictionary = L["stacks"][sid]
		st[int(sid)] = [int(S["troops"]), int(S["lost"]), int(S["kills"])]
	return {"wave": int(rep.get("wave", 0)), "lost": int(rep.get("lost", 0)), "king_dead": bool(L.get("king_dead", false)),
		"army_lost": bool(L.get("army_lost", false)), "outcome": str(L.get("outcome", "")), "time": float(L.get("time", 0.0)), "first_kill": float(L.get("first_kill", -1.0)),
		"king_kills": int(L.get("king_kills", 0)), "flank": [int(L.get("flank_hits", 0)), int(L.get("flanked", 0))],
		"stacks": st, "gold": ds.run.gold}


func _value(c: Dictionary, careful: bool) -> float:
	var st := DeckCards.stats(Data, c)
	var cat := DeckCards.cat(Data, c)
	if not careful:
		return float(c["n"]) * 10.0 + float(st["hp"])
	if cat == "support" and not _sup_full:
		return 900.0 + DeckCards.rar_i(c["r"]) * 150.0
	if cat == "economy":
		return 300.0
	var npow := float(OS.get_environment("Q_NPOW")) if OS.get_environment("Q_NPOW") != "" else 1.5
	return float(st["dmg"]) * float(st["hp"]) * pow(float(c["n"]), npow) * (1.0 + 0.25 * DeckCards.rar_i(c["r"]))


## The army in boxes (design v2 section 17): both bots box the army with Auto (strongest cards first, 15 to a box,
## each laid out by role). With two boxes or more, careful times them: the first box goes at once and the others move
## When it engages; greedy sends every box straight in at once. Formations (section 17.6): careful holds the first box in
## a line and sends the rest in wedges; greedy rushes in columns.
func _deploy(r: DeckRun, careful: bool) -> void:
	Battalions.organize(r, true)
	if not Battalions.multi(r):
		return
	var first := int(r.battalions[0]["id"])
	for b in r.battalions:
		var bid := int(b["id"])
		if r.battalion_sids(bid).is_empty():
			continue
		if careful and bid != first and OS.get_environment("BOT_NOW") == "":
			r.set_trigger(bid, "engages", first)
		elif not careful:
			var at := Battalions.at_of(r, bid)
			r.set_route(bid, [[at.x + 2.0, -13.0]])
		r.set_end(bid, "engage")
		# [formations] careful reads the recon: a shooting army meets a skirmish line, a riding one a square, else the
		# first box holds a shield wall and the rest go in as horns. Greedy keeps the default.
		var ff := OS.get_environment("BOT_FORM") if careful else ""  # (tuning: one formation for every careful box)
		if ff != "":
			r.set_form(bid, ff)
		elif careful:
			r.set_form(bid, _counter(r, bid == first))


## Careful's formation from the recon (the wave's enemy groups): skirmish against shooters, a square against riders.
func _counter(r: DeckRun, first: bool) -> String:
	var G: Array = r.enemy_groups(r.next_wave()).get("groups", [])
	var tot := 0.0
	var shoot := 0.0
	var ride := 0.0
	for g in G:
		var n := float(g.get("n", 1))
		tot += n
		if DeckCards.cat(Data, g["card"]) == "ranged":
			shoot += n
		if Tactics.move_of(Data, g["card"]) == "flank":
			ride += n
	if tot > 0.0 and shoot / tot > 0.4:
		return "skirmish"
	if tot > 0.0 and ride / tot > 0.3:
		return "square"
	return "shield_wall" if first else "horns"


## The novice (#63): boxes the army with Auto and picks any formation, no timing or routes.
func _deploy_novice(r: DeckRun) -> void:
	Battalions.organize(r, true)
	var F: Array = Battalions.forms()
	for b in r.battalions:
		if not r.battalion_sids(int(b["id"])).is_empty() and not F.is_empty():
			r.set_form(int(b["id"]), str(F[novice_rng.randi() % F.size()]))


func _novice_pick(r: DeckRun) -> Array:
	var idx: Array = range(r.start_hand.size())
	var out: Array = []
	while out.size() < r.start_pick_n() and not idx.is_empty():
		out.append(idx.pop_at(novice_rng.randi() % idx.size()))
	return out


## The bots' starting picks: careful wants support and an age set, greedy wants fighters and numbers.
static func start_pick(r: DeckRun, careful: bool) -> Array:
	var pref := ["support", "age", "wild", "attack", "recruit"] if careful else ["attack", "recruit", "wild", "age", "support"]
	var out: Array = []
	for want in pref:
		for i in r.start_hand.size():
			var h: Dictionary = r.start_hand[i]
			if ("wild" if bool(h.get("wild", false)) else str(h["kind"])) == want and not out.has(i):
				out.append(i)
	return out.slice(0, r.start_pick_n())
