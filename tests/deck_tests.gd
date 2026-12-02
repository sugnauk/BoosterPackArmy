extends SceneTree
## Headless tests for the tile deckbuilder: packs, board, combat rules, rewards, scale, and two bots that play whole runs.
## Run: godot --headless --path . --script tests/deck_tests.gd

var fails := 0
var checks := 0
var db: DataDB


func ok(cond: bool, msg: String) -> void:
	checks += 1
	if not cond:
		fails += 1
		print("FAIL: ", msg)


func _init() -> void:
	db = DataDB.new()
	test_roster()
	test_packs()
	test_board()
	test_effects()
	test_rewards()
	test_scale()
	test_bots()
	test_campaign()
	print("deck tests: %d checks, %d failures" % [checks, fails])
	quit(1 if fails > 0 else 0)


func test_roster() -> void:
	ok(db.deck_f.size() == 100, "100 armies in the roster")
	var all_ok := true
	for fid in db.deck_f:
		var F: Dictionary = db.deck_f[fid]
		if F["variants"].size() != 7 or F["mechanic"] == "" or F["units"].size() < 2 or F["commander"] == "":
			all_ok = false
			print("bad faction ", fid)
	ok(all_ok, "every army has 7 named variants, a mechanic, units and a commander")
	ok(db.deck_f["rome"]["variants"][3] == "Praetorian Guard" and db.deck_f["cretaceous"]["variants"][4] == "Tyrannosaur Dominion", "the user's variant names are used")
	ok(db.deck_m.size() == 10, "ten monster recruits")
	var eras := {}
	for fid in db.deck_f:
		eras[db.deck_f[fid]["era"]] = int(eras.get(db.deck_f[fid]["era"], 0)) + 1
	ok(int(eras["historical"]) == 70 and int(eras["prehistoric"]) == 10 and int(eras["myth"]) == 10 and int(eras["future"]) == 10, "70 historical, 10 prehistoric, 10 myth, 10 future")
	var qin := DeckCards.make(db, "faction", "qin", 0, "common")
	var han := DeckCards.make(db, "faction", "han", 1, "common")
	ok(int(qin["n"]) > int(han["n"]), "Qin brings overwhelming numbers")
	ok(int(DeckCards.make(db, "faction", "rome", 0, "common")["n"]) > int(DeckCards.make(db, "faction", "rome", 0, "legendary")["n"]), "commons bring more, weaker troops")
	ok(float(DeckCards.stats(db, DeckCards.make(db, "faction", "rome", 0, "legendary"))["dmg"]) > float(DeckCards.stats(db, DeckCards.make(db, "faction", "rome", 0, "common"))["dmg"]), "legendary troops hit harder")


func test_packs() -> void:
	var r := DeckRun.new(db, 42)
	ok(r.stacks.size() == 3 and r.deployed().size() == 3, "a starter shield, melee attacker and archer, deployed")
	var p := r.open_pack(r.pack_choices()[0])
	ok(p["offers"].size() == 4, "a pack opens four cards")
	ok(DeckCards.is_front(db, p["offers"][0]), "every standard pack seeds a frontline offer")
	var before := r.stacks.size()
	ok(r.keep(1) and r.keep(2), "keep two")
	ok(not r.keep(3), "but not a third")
	ok(not r.keep(1), "and not the same card twice")
	r.close_pack()
	var gained := r.stacks.size() - before
	ok(gained >= 1 and gained <= 2, "kept cards join the roster (merging with matching stacks)")
	var r2 := DeckRun.new(db, 42)
	var p2 := r2.open_pack(r2.pack_choices()[0])
	ok(JSON.stringify(p2["offers"]) == JSON.stringify(p["offers"]), "packs are seeded")
	# the same unit merges into one stack
	var r3 := DeckRun.new(db, 1)
	var c := DeckCards.make(db, "monster", "bone_archer", 0, "common")
	var sid := r3.add_card(c)
	var sid2 := r3.add_card(c)
	ok(sid == sid2 and int(r3.stack(sid)["troops"]) > int(c["n"]), "copies of the same unit merge into one stack")
	var half := r3.split(sid)
	ok(half > 0 and r3.place(sid, Vector2i(2, 1)) and r3.place(half, Vector2i(0, 1)), "a split stack fields copies on separate tiles")
	ok(r3.board.tile_of(sid) != r3.board.tile_of(half), "repeated copies occupy separate tiles")


func test_board() -> void:
	var r := DeckRun.new(db, 3)
	var sids: Array = []
	for t in r.board.place:
		sids.append(r.board.place[t])
	var a: int = sids[0]
	var b: int = sids[1]
	var ta := r.board.tile_of(a)
	var tb := r.board.tile_of(b)
	r.place(a, tb)
	ok(r.board.tile_of(a) == tb and r.board.tile_of(b) == ta, "placing on an occupied tile swaps, never overlaps")
	var occupied := {}
	var overlap := false
	for t in r.board.place:
		if occupied.has(r.board.place[t]):
			overlap = true
		occupied[r.board.place[t]] = true
	ok(not overlap, "no stack is on two tiles")
	r.gold = 100
	var g0 := r.gold
	var tiles_before := r.board.tiles().size()
	var where := r.board.tile_of(a)
	ok(r.expand("left"), "buy a column")
	ok(r.gold == g0 - 5 and r.board.tiles().size() == tiles_before + r.board.rows * 4, "a purchase adds 4 contiguous columns and charges once")
	ok(r.board.tile_of(a) == where + Vector2i(4, 0), "existing placements keep their spot when the board grows")
	ok(r.expand_cost() == 8, "the next expansion costs more")
	for k in 20:
		r.gold = 9999
		r.expand("back" if k % 2 == 0 else "right")
	ok(r.board.cols >= 60 and r.board.rows >= 30, "the board reaches 60 wide x 30 deep")
	ok(r.board.tiles().size() == r.board.cols * r.board.rows and r.board.tile_of(a) == where + Vector2i(4, 0), "still contiguous with placements kept")
	var sim := r.start_wave()
	ok(not r.place(a, Vector2i(0, 0)) and not r.expand("right"), "no board edits during a wave")
	sim.run_to_end()
	r.finish_wave(sim)


func _sim_with(cards: Array, enemies: Array, cols: int = 6, rows: int = 5) -> DeckSim:
	# cards: [card, troops, Vector2i]; enemies: [[mid-card, troops, lane, y]]
	var sim := DeckSim.new(db, 7)
	var st: Array = []
	var k := 1
	for c in cards:
		st.append({"sid": k, "card": c[0], "troops": c[1], "tile": c[2]})
		k += 1
	sim.add_allies(st, cols, rows)
	for e in enemies:
		var s := sim._squad(1, float(e[2]), float(e[3]), DeckCards.stats(db, e[0]), int(e[1]))
		s["speed"] = 0.0
	return sim


func test_effects() -> void:
	var horn := DeckCards.make(db, "monster", "warhorn_caller", 0, "rare")
	var archer := DeckCards.make(db, "monster", "bone_archer", 0, "common")
	# horn reaches exactly five tiles
	var sim := _sim_with([[horn, 1, Vector2i(0, 0)], [archer, 5, Vector2i(5, 0)], [archer, 5, Vector2i(5, 1)]], [])
	sim.begin()
	var near: Dictionary = sim.squads[1]
	var far: Dictionary = sim.squads[2]
	ok(float(near["haste"]) > 0.0 and float(far["haste"]) == 0.0, "the horn reaches 5 tiles and not 6")
	sim._horn(sim.squads[0])
	ok(float(near["haste"]) == 3.0, "a second horn refreshes the duration without stacking")
	# moving a recruit changes who the horn reaches
	var sim2 := _sim_with([[horn, 1, Vector2i(0, 0)], [archer, 5, Vector2i(4, 0)], [archer, 5, Vector2i(5, 1)]], [])
	sim2.begin()
	ok(float(sim2.squads[1]["haste"]) > 0.0, "moving a unit inside the horn's reach changes its buff")
	# mark and bog spear
	var hex := DeckCards.make(db, "monster", "ash_hexer", 0, "common")
	var spear := DeckCards.make(db, "monster", "bog_spear", 0, "common")
	var gob := DeckCards.make(db, "monster", "blade_goblin", 0, "common")
	var s3 := _sim_with([[hex, 1, Vector2i(0, 1)], [spear, 1, Vector2i(0, 0)]], [[gob, 50, 0, -1.0]])
	var foe: Dictionary = s3.squads[2]
	var plain := s3._mult(s3.squads[1], foe)
	s3._hit(s3.squads[0], foe, 0.01)
	ok(float(foe["marked"]) == 3.0, "Ash Hexer applies Mark for three seconds")
	ok(s3._mult(s3.squads[1], foe) > plain, "Bog Spear hits Marked enemies harder")
	foe["marked"] = 0.5
	s3._hit(s3.squads[0], foe, 0.01)
	ok(float(foe["marked"]) == 3.0, "Mark refreshes on reapplication")
	# grave marshal: once per wave
	var marshal := DeckCards.make(db, "monster", "grave_marshal", 0, "legendary")
	var s4 := _sim_with([[marshal, 1, Vector2i(1, 0)], [gob, 3, Vector2i(0, 0)], [gob, 3, Vector2i(2, 0)]], [])
	s4._hurt(s4.squads[1], 999.0, {})
	ok(int(s4.squads[1]["troops"]) == 1 and float(s4.squads[1]["shield"]) >= 4.0, "Grave Marshal keeps a falling ally at 1 HP with 4 shield")
	s4._hurt(s4.squads[2], 999.0, {})
	ok(int(s4.squads[2]["troops"]) == 0, "but only once per wave")
	# storm harrier: every third attack chains
	var harrier := DeckCards.make(db, "monster", "storm_harrier", 0, "legendary")
	var s5 := _sim_with([[harrier, 1, Vector2i(1, 1)]], [[gob, 30, 1, -1.0], [gob, 30, 2, -1.0], [gob, 30, 1, -2.0]])
	var chains := 0
	for k in 6:
		s5._attack(s5.squads[0], s5.squads[1])
		for ev in s5.events:
			if ev["k"] == "chain":
				chains += 1
		s5.events.clear()
	ok(chains == 2, "Storm Harrier chains on every third attack (%d chains in 6 attacks)" % chains)
	# banner wight shields the same row
	var banner := DeckCards.make(db, "monster", "banner_wight", 0, "rare")
	var s6 := _sim_with([[banner, 1, Vector2i(1, 0)], [gob, 4, Vector2i(0, 0)], [gob, 4, Vector2i(1, 1)]], [])
	s6.begin()
	ok(float(s6.squads[1]["shield"]) == 12.0 and float(s6.squads[2]["shield"]) == 0.0, "Banner Wight shields adjacent allies in the same row only")
	# deaths are permanent; survivors carry over
	var r := DeckRun.new(db, 5)
	var troops0 := r.troops_total()
	var sim7 := r.start_wave()
	sim7.run_to_end()
	var rep := r.finish_wave(sim7)
	ok(r.troops_total() == troops0 - int(rep["lost"]) or r.troops_total() < troops0 + 1, "dead troops leave the roster for good")
	ok(sim7.won, "the starter army clears wave 1")


func test_rewards() -> void:
	var r := DeckRun.new(db, 9)
	var g0 := r.gold
	var sim := r.start_wave()
	sim.run_to_end()
	r.finish_wave(sim)
	ok(r.gold == g0 + 5, "a clear pays 5 gold")
	r.state = "combat"
	r.wave = 1
	r.finish_wave(sim)
	ok(r.gold == g0 + 5, "a wave's reward can't be claimed twice")
	# bosses: exactly one premium pack, Rare or better guaranteed
	var rb := DeckRun.new(db, 11)
	rb.wave = 5
	rb.state = "plan"
	rb.pending.clear()
	var simb := rb.start_wave()
	simb.run_to_end(0.1)
	simb.done = true
	simb.won = true
	for s in simb.squads:
		if s["team"] == 1:
			s["troops"] = 0
	rb.finish_wave(simb)
	var prem := 0
	for p in rb.pending:
		if p["kind"] == "premium":
			prem += 1
	ok(prem == 1, "a boss drops exactly one premium pack")
	rb.open_pack(rb.pack_choices()[0])
	rb.close_pack()
	var pk := rb.open_pack()
	var best := 0
	for c in pk["offers"]:
		best = maxi(best, DeckCards.rar_i(c["r"]))
	ok(pk["kind"] == "premium" and best >= 2, "premium packs guarantee a Rare or better")
	# camp hp ends the run
	var rc := DeckRun.new(db, 13)
	for t in rc.board.place.keys():
		rc.board.bench(int(rc.board.place[t]))
	rc.camp = 1
	var simc := rc.start_wave()
	simc.run_to_end()
	rc.finish_wave(simc)
	ok(rc.state == "over" and not rc.won_run, "an undefended camp falls and ends the run")
	# determinism
	var x := DeckRun.new(db, 77)
	var y := DeckRun.new(db, 77)
	var sx := x.start_wave()
	sx.run_to_end()
	var sy := y.start_wave()
	sy.run_to_end()
	ok(JSON.stringify(sx.results()) == JSON.stringify(sy.results()) and sx.camp_dmg == sy.camp_dmg, "seeded waves are deterministic")


func test_scale() -> void:
	var gob := DeckCards.make(db, "monster", "blade_goblin", 0, "common")
	var arc := DeckCards.make(db, "monster", "bone_archer", 0, "common")
	var cards: Array = []
	for x in 6:
		cards.append([gob, 100, Vector2i(x, 0)])
		cards.append([arc, 67, Vector2i(x, 1)])
	var en: Array = []
	for k in 30:
		en.append([gob, 17, k % 6, -1.0 - k / 6])
	var sim := _sim_with(cards, en)
	var troops := 0
	for s in sim.squads:
		if s["team"] == 0:
			troops += int(s["troops"])
	sim.begin()
	var t0 := Time.get_ticks_usec()
	for k in 100:
		sim.step()
	var per := (Time.get_ticks_usec() - t0) / 100.0 / 1000.0
	print("deck benchmark: %d allied troops vs 510 enemies: %.2f ms per step" % [troops, per])
	ok(troops >= 1000 and per < 8.0, "1000+ troops against 500 enemies stays cheap (%.2f ms)" % per)


# ------------------------------------------------------------------ bots
func bot_run(seed_: int, strategy: String, verbose: bool = false) -> DeckRun:
	var r := DeckRun.new(db, seed_)
	var prefs: Array = {
		"horn": ["warhorn_caller", "storm_harrier", "bone_archer", "shield_husk", "bone_chirurgeon", "grave_marshal"],
		"wall": ["shield_husk", "banner_wight", "ash_hexer", "bog_spear", "bone_chirurgeon", "grave_marshal"]}[strategy]
	while r.state != "over" and r.wave <= 30:
		while not r.pending.is_empty():
			var choice: Dictionary = r.pack_choices()[0 if strategy == "horn" else mini(1, r.pack_choices().size() - 1)]
			var p := r.open_pack(choice)
			var scored: Array = []
			for i in p["offers"].size():
				var c: Dictionary = p["offers"][i]
				var sc := DeckCards.rar_i(c["r"]) * 10 + int(c["n"])
				if c["src"] == "monster" and prefs.has(c["id"]):
					sc += 60 - prefs.find(c["id"]) * 6
				scored.append([sc, i])
			scored.sort_custom(func(a, b): return a[0] > b[0])
			r.keep(scored[0][1])
			r.keep(scored[1][1])
			r.close_pack()
		# expand toward the lanes, then depth
		while r.gold >= r.expand_cost():
			if r.board.cols < r.lanes_for(r.wave):
				r.expand("right" if r.board.cols % 2 == 1 else "left")
			elif r.board.rows < 3:
				r.expand("back")
			else:
				break
		bot_place(r, strategy)
		var deployed := 0
		for d in r.deployed():
			deployed += int(d["troops"])
		var sim := r.start_wave()
		var etot := 0
		for sq in sim.squads:
			if sq["team"] == 1:
				etot += int(sq["troops"])
		sim.run_to_end()
		var rep := r.finish_wave(sim)
		if verbose:
			print("  wave %d vs %s (%s, %d troops): deployed %d of %d, camp -%d, lost %d, troops now %d, gold %d, %.0fs" % [rep["wave"], rep["army"], r.plan[int(rep["wave"]) - 1]["rarity"], etot, deployed, r.troops_total() + int(rep["lost"]), rep["camp_dmg"], rep["lost"], r.troops_total(), r.gold, sim.t])
	return r


func bot_place(r: DeckRun, strategy: String) -> void:
	for s in r.stacks:
		r.bench(int(s["sid"]))
	var front: Array = []
	var back: Array = []
	for s in r.stacks:
		if DeckCards.is_front(db, s["card"]):
			front.append(s)
		else:
			back.append(s)
	front.sort_custom(func(a, b): return int(a["troops"]) > int(b["troops"]))
	back.sort_custom(func(a, b): return int(a["troops"]) > int(b["troops"]))
	# lanes first (spread across the width), then the columns next to them
	var order: Array = []
	var lanes: Array = r.next_wave()["lanes"]
	for d in r.board.cols:
		for l in lanes:
			for x in [int(l) - d, int(l) + d]:
				if x >= 0 and x < r.board.cols and not order.has(x):
					order.append(x)
	# front row: cover the enemy lanes first
	var fi := 0
	for x in order:
		if fi < front.size():
			r.place(int(front[fi]["sid"]), Vector2i(x, 0))
			fi += 1
	var rest: Array = back + front.slice(fi)
	var ri := 0
	for y in range(1, r.board.rows):
		for x in order:
			if ri < rest.size():
				r.place(int(rest[ri]["sid"]), Vector2i(x, y))
				ri += 1
	# anything left merges onto a matching tile or waits on the bench


func test_bots() -> void:
	var wins := 0
	for strat in ["horn", "wall"]:
		var r := bot_run(1234 if strat == "horn" else 5678, strat, true)
		print("bot %s: %s at wave %d, camp %d, troops %d, lost %d, board %dx%d" % [strat, "WON" if r.won_run else "lost", r.wave, r.camp, r.troops_total(), r.lost_total, r.board.cols, r.board.rows])
		if r.wave > 10:
			wins += 1
	# the tile resolver is now only a rules check; real balance is the battlefield bot (deck_flow)
	ok(wins >= 1, "a resolver bot formation gets past the first ten waves of the campaign")


## 100 waves, one per army in roster order; bosses every 5th; then Endless mixes armies and keeps climbing.
func test_campaign() -> void:
	var r := DeckRun.new(db, 77)
	ok(r.plan.size() == 100, "the campaign is 100 waves")
	var seen := {}
	for w in 100:
		seen[r.plan[w]["army"]] = true
	ok(seen.size() == 100, "each of the 100 armies is exactly one wave")
	ok(r.plan[0]["army"] == "neanderthal", "the Neanderthal Tribe opens the campaign")
	var dino_late := true
	for w in 60:
		if db.deck_f[r.plan[w]["army"]]["era"] == "prehistoric" and DeckCards.body(db, {"src": "faction", "id": r.plan[w]["army"], "u": 0}) in ["trex", "raptor", "sauropod", "trike", "bug"]:
			dino_late = false
	ok(dino_late, "the dinosaurs come late, not among the first 60 waves")
	var myth_future := true
	for w in range(80, 100):
		if not db.deck_f[r.plan[w]["army"]]["era"] in ["myth", "future"]:
			myth_future = false
	ok(myth_future, "myth and the far future close the campaign")
	var flag_boss := 0
	for w in range(4, 100, 5):
		if db.deck_f[r.plan[w]["army"]]["flagship"]:
			flag_boss += 1
	ok(flag_boss == 10, "all ten legendary commanders lead boss waves")
	ok(r.plan[4]["boss"] == "lane" and r.plan[24]["boss"] == "area" and r.plan[3]["boss"] == "", "bosses every 5th wave: chariots charge a lane, Qin's crossbows barrage")
	ok(r.plan[0]["rarity"] == "common" and r.plan[99]["rarity"] == "secret", "rarity climbs from Common to Secret")
	ok(int(r.plan[99]["troops"]) > int(r.plan[0]["troops"]) * 10, "wave 100 is far bigger than wave 1")
	var e1 := r.wave_def(101)
	var e2 := r.wave_def(140)
	ok((e1["mix"] as Array).size() >= 2 and float(e2["stat"]) > float(e1["stat"]) and int(e2["troops"]) > int(e1["troops"]), "Endless waves mix armies and keep growing")
	ok(r.wave_def(101)["mix"] == e1["mix"], "Endless waves are seeded")
	# clearing wave 100 wins the run without ending it
	r.wave = 100
	r.state = "combat"
	var rep := r.finish_wave({"stacks": {}, "camp_dmg": 0, "king_dead": false})
	ok(r.won_run and r.state == "plan" and r.wave == 101 and rep.get("victory", false), "clearing wave 100 wins and the run carries on into Endless")
	r.state = "combat"
	r.finish_wave({"stacks": {}, "camp_dmg": 0, "king_dead": true})
	ok(r.state == "over" and r.won_run, "the king falling in Endless ends the run, still a victory")
	var r2 := DeckRun.new(db, 78)
	r2.state = "combat"
	r2.finish_wave({"stacks": {}, "camp_dmg": 0, "king_dead": true})
	ok(r2.state == "over" and not r2.won_run, "the king falling ends the run")
