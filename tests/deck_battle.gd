extends Node
## Battle bot: the scripted king plays the opening waves of a campaign on the real battlefield (DeckField), headless.
##   godot --headless --path . res://tests/deck_battle.tscn
## Buys boosters in the shop, opens every booster (keeps the best two), deploys new stacks near the lanes, picks a retinue,
## plays the tally and fights each wave.

const WAVES := 12
var failures := 0


func check(cond: bool, msg: String) -> void:
	printerr(("ok  - " if cond else "FAIL: ") + msg)
	if not cond:
		failures += 1


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func _ready() -> void:
	get_tree().create_timer(900.0).timeout.connect(func():
		printerr("FAIL: battle bot timed out")
		get_tree().quit(1))
	Engine.set_meta("headless_test", true)
	Game.save_path = "user://deck_battle_profile.json"
	Game.new_profile()
	# a fixed king, so the origin (e.g. a premium first booster) doesn't vary between runs
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var ds := DeckScreen.new(2024)
	add_child(ds)
	await frames(3)
	ds.field.autopilot = true
	ds.field.fixed_dt = 0.05
	var cleared := 0
	var t0 := Time.get_ticks_msec()
	for w in WAVES:
		var r := ds.run
		# the shop: buy attack and support boosters while there's gold, keeping some back for interest late on
		ds._close_overlay()
		r.close_pack()
		# break camp: rest before a boss wave, otherwise press on
		if r.pending_camp:
			r.camp_action("rest" if r.is_boss_wave(r.wave) else "press")
		for i in r.shop.size():
			var e: Dictionary = r.shop[i]
			if e["kind"] in ["attack", "support", "style", "elite", "mythic"] and r.gold - int(e["price"]) >= (10 if r.wave > 8 else 0):
				r.buy(i)
		# boosters: keep the two strongest offers (supports count for what they'd add)
		while not r.pending.is_empty():
			var p := r.open_pack()
			var sc: Array = []
			for i in p["offers"].size():
				var c: Dictionary = p["offers"][i]
				var st := DeckCards.stats(Data, c)
				var val := float(st["dmg"]) * float(st["hp"]) * int(c["n"])
				if DeckCards.cat(Data, c) in ["support", "economy"]:
					val = 400.0 + DeckCards.rar_i(c["r"]) * 100.0
				sc.append([val, i])
			sc.sort_custom(func(a, b): return a[0] > b[0])
			r.keep(sc[0][1])
			r.keep(sc[1][1])
			r.close_pack()
		# expand when it's cheap, then deploy the bench near the lanes, front rows first
		while r.gold >= r.expand_cost() and r.board.cols < 40:
			r.expand("right" if r.expansions % 2 == 0 else "left")
		var lanes: Array = r.next_wave()["lanes"]
		for s in r.stacks:
			if r.board.tile_of(int(s["sid"])) != Vector2i(-1, -1):
				continue
			var placed := false
			for y in r.board.rows:
				for d in r.board.cols:
					for l in lanes:
						var t := Vector2i(int(l) + d, y)
						if not placed and r.board.inside(t) and r.board.at(t) < 0:
							placed = r.place(int(s["sid"]), t)
		# the biggest melee stack marches with the king
		var best := -1
		var bn := 0
		for s in r.deployed():
			if DeckCards.is_front(Data, s["card"]) and int(s["troops"]) > bn:
				bn = int(s["troops"])
				best = int(s["sid"])
		r.retinue = best
		r.scout()
		ds._changed()
		ds._start_wave()
		ds._tally_done()
		var guard := 0
		while ds.overlay == null and guard < 30000:
			guard += 1
			await get_tree().process_frame
		var rep: Dictionary = r.history[-1] if not r.history.is_empty() else {}
		var fc := Supply.forecast(Data, r.acct, r)
		printerr("    supply: army %d / support %d / tents %d, food lasts %d, granary %d, reserve %d, morale -%d%%" % [int(fc["soldiers"]), int(fc["support"]), int(fc["camp"]), int(fc["lasts"]), int(fc["granary"]), int(fc["reserve"]), int(r.morale * 100)])
		printerr("  wave %d vs %s (%s%s): camp %d, lost %d, troops %d, king %s, board %dx%d, gold %d" % [rep.get("wave", 0), rep.get("army", "?"), r.wave_def(int(rep.get("wave", 1)))["rarity"],
			", BOSS" if str(rep.get("boss", "")) != "" else "", r.camp, int(rep.get("lost", 0)), r.troops_total(), "FELL" if rep.get("king_dead", false) else "lives", r.board.cols, r.board.rows, r.gold])
		if r.state == "over":
			break
		cleared += 1
		ds._close_overlay()
		ds._after_report()
		await frames(2)
	printerr("  %d waves in %.1fs" % [cleared, (Time.get_ticks_msec() - t0) / 1000.0])
	check(cleared >= 6, "the autopilot king clears the opening waves (at least 6)")
	check(cleared >= 5, "the first boss (wave 5) can be beaten")
	printerr("deck battle: %d failures" % failures)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://deck_battle_profile.json"))
	get_tree().quit(1 if failures > 0 else 0)
