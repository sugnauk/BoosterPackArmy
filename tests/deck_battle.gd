extends Node
## Battle bots: two scripted kings play the opening waves of a campaign on the real battlefield (DeckField), headless.
##   godot --headless --path . res://tests/deck_battle.tscn
## The difficulty is tuned so that choices matter:
##   careful: quality over quantity, stays near the village's support, supports beside the melee, fast units on the
##            flanks, scouts, rests before bosses, forages when food runs short, keeps cash for interest;
##   greedy:  keeps whatever brings the most troops, over-expands, no scouting, presses on regardless.
## Balance is being reworked: the bots must play through; their wave counts are reported, not enforced. Env overrides for tuning: BOT_WAVES, BOT_ONLY (careful|greedy),
## ET_BASE / ET_LIN / ET_POW / E_STAT (enemy army size and strength). King power from the Town: BOT_TOWN=N (a veteran town
## in era N with a barracks, its era's guard and ability), BOT_ABIL=<id> (equip that ability instead). Late stages:
## BOT_START=S starts the run at stage S with BOT_PACKS (default S / 2) of that stage's boosters opened first.
## BOT_DT=<seconds> plays at another frame time (the fixed-rate sim must give the same results).

var failures := 0
var FL: Array = []


func check(cond: bool, msg: String) -> void:
	printerr(("ok  - " if cond else "FAIL: ") + msg)
	if not cond:
		failures += 1


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func _ready() -> void:
	get_tree().create_timer(1500.0).timeout.connect(func():
		printerr("FAIL: battle bot timed out")
		get_tree().quit(1))
	Engine.set_meta("headless_test", true)
	var ET: Dictionary = Data.deck_run["enemy_troops"]
	for pair in [["ET_BASE", "base"], ["ET_LIN", "lin"], ["ET_POW", "pow"]]:
		if OS.get_environment(pair[0]) != "":
			ET[pair[1]] = float(OS.get_environment(pair[0]))
	if OS.get_environment("E_STAT") != "":
		Data.deck_run["enemy_stat"] = float(OS.get_environment("E_STAT"))
	if OS.get_environment("NO_ABIL") != "":
		Engine.set_meta("no_abil", true)  # A/B: the enemy abilities off (BattleSim reads it)
	FL = Data.deck_run["battle"]["flankers"]
	var waves := int(OS.get_environment("BOT_WAVES")) if OS.get_environment("BOT_WAVES") != "" else 15
	var only := OS.get_environment("BOT_ONLY")
	var res := {}
	for strat in ["careful", "greedy"]:
		if only != "" and only != strat:
			continue
		res[strat] = await play(strat, waves)
	if only == "":
		var c := int(res["careful"])
		var g := int(res["greedy"])
		# balance is being reworked with the 100-stage campaign: the bots must play through, and their results are
		# reported, not enforced
		check(c >= 1 and g >= 1, "both bots play through waves on the real battlefield (careful %d, greedy %d)" % [c, g])
		printerr("  balance (info only): careful %d waves, greedy %d waves" % [c, g])
	printerr("deck battle: %d failures" % failures)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://deck_battle_profile%s.json" % OS.get_environment("BOT_TAG")))
	get_tree().quit(1 if failures > 0 else 0)


func play(strat: String, waves: int) -> int:
	Game.save_path = "user://deck_battle_profile%s.json" % OS.get_environment("BOT_TAG")  # (BOT_TAG: parallel runs)
	Game.new_profile()
	# a fixed king, so the origin (e.g. a premium first booster) doesn't vary between runs
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	if OS.get_environment("BOT_TOWN") != "":
		_veteran_town(int(OS.get_environment("BOT_TOWN")), OS.get_environment("BOT_ABIL"))
	if OS.get_environment("BOT_VILLAGE") != "":
		var lv := int(OS.get_environment("BOT_VILLAGE"))
		var E := Supply.acct(Data, Game.p["bpa"])
		for id in ["farms", "granary", "barracks", "tentwright", "roads", "stables"]:
			E["levels"][id] = lv
	var ds := DeckScreen.new(2024)
	add_child(ds)
	await frames(3)
	ds.field.autopilot = true
	# BOT_DT: the frame time (default 0.05). The sim ticks at a fixed rate whatever it is, so the results must match
	ds.field.fixed_dt = float(OS.get_environment("BOT_DT")) if OS.get_environment("BOT_DT") != "" else 0.05
	var careful := strat == "careful"
	var cleared := 0
	var t0 := Time.get_ticks_msec()
	var start := int(OS.get_environment("BOT_START")) if OS.get_environment("BOT_START") != "" else 1
	if start > 1:
		var r0 := ds.run
		r0.wave = start
		r0.at_stage = start - 1
		for k in range(1, start):
			r0.conquered[k] = true
		var np := int(OS.get_environment("BOT_PACKS")) if OS.get_environment("BOT_PACKS") != "" else start / 2
		for k in np:
			r0.pending.append({"kind": "free", "tier": r0.tier_for_wave(start)})
		r0.gold += start * 6
	var btime := 0.0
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
			var p := r.open_pack()
			var sc: Array = []
			for i in p["offers"].size():
				var c: Dictionary = p["offers"][i]
				sc.append([_value(c, careful), i])
			sc.sort_custom(func(a, b): return a[0] > b[0])
			r.keep(sc[0][1])
			r.keep(sc[1][1])
			r.close_pack()
		if careful:
			# quality over quantity: sell the weakest companies past a size
			var sup := 250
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
		else:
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
		_deploy(r, careful)
		if careful:
			r.scout()
		ds._changed()
		if OS.get_environment("BOT_DEBUG") != "":
			var dn := 0
			for s in r.deployed():
				dn += int(s["troops"])
			printerr("    retinue %d at %s king %s" % [r.retinue, str(r.board.tile_of(r.retinue)), str(r.board.king)])
			printerr("    pre: stacks %d deployed %d (%d troops of %d) battalions %s" % [r.stacks.size(), r.deployed().size(), dn, r.troops_total(), str(r.battalions.map(func(b): return [b["name"], r.battalion_sids(int(b["id"])).size(), b.get("sealed", false)]))])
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
		var rep: Dictionary = r.history[-1] if not r.history.is_empty() else {}
		gold_in += int(rep.get("gold", 0))
		btime += float(ds.field.last_out.get("time", 0.0))
		printerr("  [%s] %3.0fs (contact %.0fs)  wave %d vs %s (%s%s): enemy %d, lost %d, army %d (%d stacks), flank %d/%d, %s" % [strat, float(ds.field.last_out.get("time", 0.0)), float(ds.field.last_out.get("first_kill", -1.0)),
			rep.get("wave", 0), rep.get("army", "?"), r.wave_def(int(rep.get("wave", 1)))["rarity"], ", BOSS" if str(rep.get("boss", "")) != "" else "",
			int(r.wave_def(int(rep.get("wave", 1)))["troops"]), int(rep.get("lost", 0)), r.troops_total(), r.stacks.size(), int(ds.field.last_out.get("flank_hits", 0)), int(ds.field.last_out.get("flanked", 0)),
			"KING FELL" if rep.get("king_dead", false) else ("ARMY LOST" if rep.get("army_lost", false) else "won")]
			+ ("  (guard %d/%d, %d dmg, %d kills; casts %s)" % [int(ds.field.last_out["guard"][0]), int(ds.field.last_out["guard"][1]), int(ds.field.last_out["guard_dmg"]), int(ds.field.last_out["guard_kills"]), str(ds.field.last_out["abil_casts"])] if ds.field.guard_si >= 0 or not ds.field.abil.is_empty() else ""))
		if r.state == "over":
			break
		cleared += 1
		ds._close_overlay()
		ds._after_report()
		await frames(2)
	printerr("  [%s] %d waves in %.1fs (battle time %.0fs)" % [strat, cleared, (Time.get_ticks_msec() - t0) / 1000.0, btime])
	printerr("  [%s] economy: %d gold earned, %d boosters bought (%.2f per wave), %d retrains, %d gold left" % [strat, gold_in, bought, float(bought) / maxf(1.0, cleared), retrains, ds.run.gold])
	ds.queue_free()
	await frames(2)
	return cleared


## A veteran Town in era `era`: a barracks, that era's guard and ability (or `abil`), the king's step for the era.
func _veteran_town(era: int, abil: String) -> void:
	TownRules.ensure(Game.p, Time.get_unix_time_from_system())
	var T := TownRules.town(Game.p)
	T["era"] = era
	TownRules.place(Game.p, "barracks", 2, 2)
	if TownRules.count_type(Game.p, "barracks") == 0:
		T["buildings"].append({"id": 999, "type": "barracks", "level": 1, "era": era, "x": 4, "y": 4, "spent": 0, "damaged": false})
	TownRules.set_guard(Game.p, str(TownRules.era_def(era)["id"]))
	var id := abil if abil != "" else str(TownRules.era_def(era)["ability"]["id"])
	TownRules.equip(Game.p, [id])
	var P := TownRules.power(Game.p)
	printerr("  town: era %d, guard %s, abilities %s, king +%d%% hp +%d%% dmg" % [era, str(P["guard"].get("name", "-")),
		str(P["equipped"].map(func(a): return a["name"])), int(P["king"]["hp"] * 100), int(P["king"]["dmg"] * 100)])


func _value(c: Dictionary, careful: bool) -> float:
	var st := DeckCards.stats(Data, c)
	var cat := DeckCards.cat(Data, c)
	if not careful:
		return float(c["n"]) * 10.0 + float(st["hp"])
	if cat == "support":
		return 900.0 + DeckCards.rar_i(c["r"]) * 150.0
	if cat == "economy":
		return 300.0
	return float(st["dmg"]) * float(st["hp"]) * float(c["n"]) * (1.0 + 0.25 * DeckCards.rar_i(c["r"]))


## The army in boxes (design v2 section 17): both bots box the army with Auto (strongest cards first, 15 to a box,
## each laid out by role). With two boxes or more, careful times them: the first box goes at once and the others move
## When it engages; greedy sends every box straight in at once.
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
