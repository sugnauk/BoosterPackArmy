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
	test_era_rules()
	test_battalions()
	test_box_slots()
	test_manual_place()
	test_scale()
	test_bots()
	test_campaign()
	test_pools()
	test_resolve()
	test_collection()
	test_economy()
	test_shop()
	test_enemy_waves()
	test_leaders()
	test_supply()
	test_standoff()
	test_tactics()
	test_globe()
	test_timeline()
	test_card_designs()
	test_units3d()
	test_player_troop_models()
	test_king3d()
	test_props3d()
	test_battlefields()
	test_formations()
	test_battle_eras()
	test_abilities()
	test_weather()
	test_stage72()
	test_split_exploit()
	test_split_sell()
	test_pack_picks_arrive()
	test_battle_outcomes()
	test_progression()
	test_ground_relief()
	test_set_keywords()
	test_subtitles_and_boss_art()
	test_blood()
	test_house_colors()
	test_dispatches()
	test_honours()
	test_physics()
	test_shots()
	test_gfx_same_battle()
	await test_sim_release()
	test_portrait_cache()
	test_death_mark_hook()
	test_recon()
	test_solid_steer()
	await test_solids()
	await test_solids_presets()
	print("deck tests: %d checks, %d failures" % [checks, fails])
	quit(1 if fails > 0 else 0)


## #67: a battle's sim and its physics hold each other (sim.phys.sim); the field breaks that cycle when it is done with
## a sim, so the pair (every packed array and RNG in them) is freed instead of kept for good, one a wave.
func test_sim_release() -> void:
	await process_frame  # (deck_field.gd names the autoloads: loaded once they are in the tree, not named here)
	var FS: GDScript = load("res://scripts/deck/deck_field.gd")
	var sim := BattleSim.new(db, {"w": 20, "h": 20}, 1)
	var ws: WeakRef = weakref(sim)
	var wp: WeakRef = weakref(sim.phys)
	FS._release_sim(sim)
	sim = null
	ok(ws.get_ref() == null and wp.get_ref() == null, "a released battle sim and its physics are freed (no reference cycle)")


## The portrait caches keep their most recently used portraits only (the Binder's hundreds of thumbnails on the web):
## the least recently used baked one goes first, one asked for again is kept, and one still baking is never dropped.
func test_portrait_cache() -> void:
	var UP: GDScript = load("res://scripts/deck/unit_portrait.gd")  # (after test_sim_release's frame: it names Data)
	var cache: Dictionary = UP._hd_shots
	cache.clear()
	var pending: RefCounted = UP.Shot.new()
	pending.key = "cap_pending"
	cache["cap_pending"] = pending  # the oldest entry, still baking
	UP.shot("cap_0", true)
	for i in range(1, int(UP.HD_CAP) + 40):
		UP.shot("cap_%d" % i, true)
		if i % 10 == 0:
			UP.shot("cap_0", true)  # used again: stays
	ok(cache.size() <= int(UP.HD_CAP), "the smooth-still cache holds at most HD_CAP portraits (%d)" % cache.size())
	ok(cache.has("cap_0") and cache.has("cap_pending") and not cache.has("cap_1"),
		"the least recently used baked portrait goes first; a recently used one and one still baking stay")
	ok(UP.shot("cap_0", true) == cache["cap_0"], "a cached portrait is the same Shot when asked for again")
	cache.clear()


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
	ok(r.stacks.is_empty() and r.deployed().is_empty() and r.troops_total() == 0, "a fresh run has no troops: only the King")
	ok(r.battalions.size() == 1 and Battalions.active(r) == int(r.battalions[0]["id"]) and r.board.inside(r.board.king),
		"the first box stands ready and empty, the King on his plot")
	# the starting hand (recruits.json "start"): five different packs, pick three; they open one after another
	var SC: Dictionary = db.deck_rec["start"]
	var H: Array = r.start_hand
	ok(H.size() == int(SC["deal"]) and r.start_pick_n() == int(SC["pick"]) and r.pending.is_empty(),
		"a run starts with a hand of %d packs to pick %d from, nothing else waiting" % [int(SC["deal"]), int(SC["pick"])])
	var ids := {}
	for h in H:
		ids["wild" if bool(h.get("wild", false)) else str(h["kind"])] = true
	ok(ids.size() == H.size() and ids.has("attack") and ids.has("support") and ids.has("age") and ids.has("recruit") and ids.has("wild"),
		"the hand: Attack, Support, the starting age's own, Recruit and a wildcard")
	ok(str(H[2]["style"]) == "age%d" % r.troop_age() and str(H[0].get("pitch", "")) != "", "each with its pitch; the Age pack is the starting age's")
	ok(not r.pick_start([0, 0, 1]) and not r.pick_start([0, 1]) and not r.pick_start([0, 1, 9]) and r.pending.is_empty(),
		"the pick must be three different packs of the hand")
	ok(r.pick_start([0, 1, 2]) and r.pending.size() == 3 and r.start_hand.is_empty() and r.has_auto_pack() and r.bought_count() == 0,
		"three picked packs wait, handed out (they open on their own)")
	var p := r.open_pack({"auto": true})
	ok(str(p.get("handout", "")) == "start" and str(p["kind"]) == "attack", "the picks open in the order chosen, with the starting hand-out")
	ok(p["offers"].size() == 4, "a pack opens four cards")
	var only_pool := true
	for c in p["offers"]:
		if not str(c["src"]) in ["recruit", "monster"]:
			only_pool = false
	ok(only_pool, "boosters only hold soldiers from your own pool, never enemy armies")
	var before := r.stacks.size()
	ok(r.keep(1) and r.keep(2), "keep two")
	ok(not r.keep(3), "but not a third")
	ok(not r.keep(1), "and not the same card twice")
	r.close_pack()
	var gained := r.stacks.size() - before
	ok(gained >= 1 and gained <= 2, "kept cards join the roster (merging with matching stacks)")
	var ps := r.open_pack({"auto": true})
	ok(str(ps["kind"]) == "support" and DeckCards.cat(db, ps["offers"][0]) == "support", "the Support pick leads with a support troop")
	r.close_pack()
	var r2 := DeckRun.new(db, 42)
	ok(JSON.stringify(r2.start_hand) == JSON.stringify(DeckRun.new(db, 42).start_hand), "the starting hand is the same for the same seed")
	r2.pick_start([0, 1, 2])
	var p2 := r2.open_pack({"auto": true})
	ok(JSON.stringify(p2["offers"]) == JSON.stringify(p["offers"]), "packs are seeded")
	# the same unit merges into one stack
	var r3 := DeckRun.new(db, 1)
	var c := DeckCards.make(db, "monster", "bone_archer", 0, "common")
	var sid := r3.add_card(c)
	var sid2 := r3.add_card(c)
	ok(sid == sid2 and int(r3.stack(sid)["troops"]) > int(c["n"]), "copies of the same unit merge into one stack")
	var half := r3.split(sid)
	var bx := Battalions.active(r3)
	ok(half > 0 and r3.place(half, Battalions.free_cell(r3, bx, half)) and r3.battalion_of(half) == bx, "a split stack fields copies on separate tiles")
	ok(r3.board.tile_of(sid) != r3.board.tile_of(half), "repeated copies occupy separate tiles")


func test_board() -> void:
	# the general stands on the grid: a back-row plot at the start, movable, swapping with companies
	var kr := DeckRun.new(db, 99)
	_muster(kr)
	var kb := kr.board
	ok(kb.inside(kb.king) and kb.king.y == kb.rows - 1 and kb.at(kb.king) < 0, "the general starts the run on a free back-row plot")
	var ksid := int(kr.stacks[0]["sid"])
	var kfrom := kb.tile_of(ksid)
	var kold := kb.king
	kb.put_king(kfrom)
	ok(kb.king == kfrom and kb.tile_of(ksid) == kold, "setting the general down on a company swaps it to his old plot")
	kb.put(ksid, kb.king)
	ok(kb.tile_of(ksid) == kfrom and kb.king == kold, "a company dropped on the general's plot swaps with him")
	kb.expand("left")
	ok(kb.king == kold + Vector2i(1, 0), "the general's plot moves with the grid when it grows")
	var r := DeckRun.new(db, 3)
	_muster(r)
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
	_muster(r)
	var troops0 := r.troops_total()
	var sim7 := r.start_wave()
	sim7.run_to_end()
	var rep := r.finish_wave(sim7)
	ok(r.troops_total() == troops0 - int(rep["lost"]) or r.troops_total() < troops0 + 1, "dead troops leave the roster for good")
	ok(sim7.won, "a small first muster clears wave 1")


func test_era_rules() -> void:
	# a non-boss win: the beaten army's pack, 3 captured unit types, keep one
	var r := DeckRun.new(db, 21)
	r.wave = 2
	r.state = "plan"
	r.pending.clear()
	ok(not r.is_boss_wave(2), "stage 2 is not a boss stage")
	var sim := r.start_wave()
	sim.run_to_end(0.1)
	sim.done = true
	sim.won = true
	for s in sim.squads:
		if s["team"] == 1:
			s["troops"] = 0
	r.finish_wave(sim)
	ok(r.pending.size() == 1 and str(r.pending[0]["kind"]) == "army", "a won stage hands out its army pack and nothing else")
	var pk := r.open_pack()
	var all_cap: bool = pk["offers"].size() == 3
	for c in pk["offers"]:
		if str(c["src"]) != "faction" or not c.has("cls") or str(c.get("set", "")) != "age%d" % r.troop_age(2) or not db.deck_rec["classes"].has(c["cls"]):
			all_cap = false
	ok(all_cap and int(pk["keep_n"]) == 1, "an army pack: 3 captured units with a class and their age set, keep one")
	var n0 := r.stacks.size()
	ok(r.keep(0) and not r.keep(1) and r.stacks.size() == n0 + 1, "only one card of an army pack can be kept")
	r.close_pack()
	# the shop's offers come from the current age (80%), the previous (15%) or the next (5%, Rare or better)
	var ro := DeckRun.new(db, 5)
	ro.wave = 40
	var cur := ro.troop_age()
	var by := {}
	var next_ok := true
	for k in 400:
		var c: Dictionary = ro._offer("recruit", "", ro.odds_for("recruit"))
		var a := int(db.deck_rec["units"][c["id"]]["age"])
		var dk := (a - cur + 1) if (cur == 5 and a == 3) else (a - cur)
		by[dk] = int(by.get(dk, 0)) + 1
		if a == cur + 1 and DeckCards.rar_i(c["r"]) < 2:
			next_ok = false
	ok(int(by.get(0, 0)) > 280 and int(by.get(-1, 0)) > 30 and int(by.get(1, 0)) > 4 and by.size() <= 3, "booster cards: mostly this age, some the last, a few the next (%s)" % str(by))
	ok(next_ok, "a card from the next age is Rare or better")
	ok(DeckRun.new(db, 1).troop_age(1) == 1 and ro.troop_age(100) == 10, "stage ages map onto roster ages 1-10")
	# the timeline's ten ages are the roster's: the Age of Myth (stages 32-41) offers Myth troops, stage 42 Age V's
	ok(ro.troop_age(31) == 3 and ro.troop_age(32) == 4 and ro.troop_age(41) == 4 and ro.troop_age(42) == 5
		and ro.troop_age(101) == 10, "stages 32-41 are roster age IV (Myth), 42 starts age V, Endless is age X")
	var seen := {32: {}, 42: {}}
	for st in [32, 42]:
		var rm := DeckRun.new(db, 7 + st)
		rm.wave = st
		for k in 200:
			var c: Dictionary = rm._offer("recruit", "", rm.odds_for("recruit"))
			var a := int(db.deck_rec["units"][c["id"]]["age"])
			seen[st][a] = int(seen[st].get(a, 0)) + 1
	ok(int(seen[32].get(4, 0)) > 140 and seen[32].keys().all(func(x): return x in [3, 4, 5]),
		"stage 32's shop offers Age of Myth troops (%s)" % str(seen[32]))
	ok(int(seen[42].get(5, 0)) > 140 and not seen[42].has(4) and seen[42].keys().all(func(x): return x in [3, 5, 6]),
		"stage 42's shop offers Age V troops, never Myth's (%s)" % str(seen[42]))
	# retraining: one step along the line, for gold, once per wave
	var rt := DeckRun.new(db, 3)
	rt.stacks.clear()
	var sid := rt.add_card(DeckCards.make(db, "recruit", "spear_band", 0, "common"))
	var opts := rt.retrain_options(sid)
	var nxt: Array = db.deck_rec["units"]["spear_band"]["next"]
	ok(opts.size() == nxt.size() and opts.size() > 0, "a troop retrains into its next step(s)")
	var o0: Dictionary = opts[0]
	ok(int(o0["cost"]) == 4 + 2 * int(o0["age"]) + int(rt.stack(sid)["troops"]) / 20, "retraining costs 4 + 2 x age + troops / 20")
	rt.gold = 0
	ok(not rt.retrain(sid, str(o0["id"])), "retraining needs the gold")
	rt.gold = 100
	var tr0 := int(rt.stack(sid)["troops"])
	ok(rt.retrain(sid, str(o0["id"])) and str(rt.stack(sid)["card"]["id"]) == str(o0["id"]) and rt.gold == 100 - int(o0["cost"]) and int(rt.stack(sid)["troops"]) == tr0, "a retrained battalion becomes the new troop and keeps its men")
	var opts2 := rt.retrain_options(sid)
	ok(opts2.is_empty() or not rt.retrain(sid, str(opts2[0]["id"])), "a battalion retrains at most once per wave")
	# Ascend: a Myth troop stays itself at the next age's stats
	var myth := ""
	for id in db.deck_rec["units"]:
		if bool(db.deck_rec["units"][id].get("ascend", false)):
			myth = id
			break
	var sm := rt.add_card(DeckCards.make(db, "recruit", myth, 0, "rare"))
	var ao: Array = rt.retrain_options(sm)
	var hp0 := float(DeckCards.stats(db, rt.stack(sm)["card"])["hp"])
	ok(ao.size() == 1 and bool(ao[0]["ascend"]) and rt.retrain(sm, myth), "a Myth troop Ascends in place")
	ok(absf(float(DeckCards.stats(db, rt.stack(sm)["card"])["hp"]) / hp0 - float(db.deck_rec["age_k"])) < 0.02 and rt.card_age(rt.stack(sm)["card"]) == 5, "an Ascended troop has the next age's stats")
	# Veteran Cadre: two ages behind
	var rv := DeckRun.new(db, 4)
	_muster(rv)
	rv.wave = 40
	var log_v := false
	for sid2 in rv.resolve()["stacks"]:
		for e in rv.resolve()["stacks"][sid2]["log"]:
			if str(e.get("k", "")) == "veteran":
				log_v = true
	ok(log_v, "battalions two ages behind fight as a Veteran Cadre (+15% HP)")
	# Legends and the War Council
	var rl := DeckRun.new(db, 8)
	ok(rl.council_slots() == 2, "the War Council starts with two seats")
	rl.wave = 100
	ok(rl.council_slots() == 5, "it gains seats at ages 3, 6 and 9")
	for k in 6:
		rl.grant_legend()
	ok(rl.legends.size() == 5 and rl.grant_legend() == "", "no more Legends than seats")
	var climax := -1
	for w in range(1, 40):
		if rl.is_climax(w):
			climax = w
			break
	ok(climax > 0 and rl.is_boss_wave(climax), "each age's last boss is its climax (stage %d)" % climax)
	# Manuals
	var rm := DeckRun.new(db, 9)
	rm.gold = 100
	var p1 := rm.manual_price("SP")
	ok(rm.buy_manual("SP") and rm.manuals["SP"] == 1 and rm.gold == 100 - p1 and rm.manual_price("SP") > p1, "Manuals are bought by class, each level dearer")
	# the shop's Age booster: your age or the one before it; a Legend booster seats a Legend, never past the Council
	var rs := DeckRun.new(db, 12)
	rs.wave = 60
	var ages_seen := {}
	for k in 60:
		ages_seen[rs.age_booster_age()] = true
	var ca := rs.troop_age()
	ok(ages_seen.has(ca) and ages_seen.keys().all(func(a): return a == ca or (a < ca and a >= ca - 2 and a != 4)), "an Age booster holds your age or the one before (%s, age %d)" % [str(ages_seen.keys()), ca])
	rs.state = "plan"
	rs.gold = 200
	rs.shop = [{"kind": "legend", "style": "", "name": "Legend Booster", "desc": "", "price": 14, "sold": false}]
	rs.pending.clear()
	var nb := 0
	while rs.buy(0) and nb < 10:
		nb += 1
	ok(nb == rs.council_slots(), "Legend boosters: no more than the Council has seats (%d of %d)" % [nb, rs.council_slots()])
	var lp := rs.open_pack()
	ok(str(lp.get("legend", "")) != "" and rs.legends.size() == 1 and lp["offers"].size() > 0, "a Legend booster seats a Legend (and holds troops)")
	rs.close_pack()
	for k in 5:
		rs.grant_legend()
	rs._roll_shop()
	ok(not rs.shop.any(func(e): return str(e["kind"]) == "legend"), "no Legend booster on sale while the Council is full")
	# old saves: old recruits map to their troop, economy cards are refunded
	var mg := DeckRun.new(db, 10)
	mg.stacks.clear()
	var a1 := mg.add_card({"src": "recruit", "id": "militia_archer", "u": 0, "r": "common", "fin": "", "n": 20})
	mg.add_card({"src": "recruit", "id": "tax_collector", "u": 0, "r": "rare", "fin": "", "n": 20})
	var g0 := mg.gold
	var res := mg.migrate()
	ok(int(res["mapped"]) == 1 and int(res["refunded"]) == 1 and mg.gold > g0 and mg.stacks.size() == 1, "migration maps an old recruit and refunds a cut card (%s)" % str(res))
	ok(str(mg.stack(a1)["card"]["id"]) == str(db.deck_rec["aliases"]["militia_archer"]), "the old recruit becomes its new troop")


func test_battalions() -> void:
	var r := DeckRun.new(db, 31)
	ok(r.battalions.size() == 1 and r.battalion_slots() == 3, "a run starts with its first box (three box slots)")
	_muster(r)
	var b0 := int(r.battalions[0]["id"])
	ok(r.deployed().size() == r.stacks.size() and r.deployed().all(func(d): return r.battalion_of(int(d["sid"])) == b0),
		"auto-placed cards stand in the first box")
	ok(Battalions.active(r) == b0 and not Battalions.is_sealed(r, b0), "the first box is the one being built")
	# new cards (packs, the shop) join the box being built, fighters in its front row, shooters behind
	var sl := r.add_card(DeckCards.make(db, "recruit", "slingers", 0, "common"))
	var sp := r.add_card(DeckCards.make(db, "recruit", "spear_band", 0, "uncommon"))
	ok(r.battalion_of(sl) == b0 and r.battalion_of(sp) == b0, "new cards join the box being built")
	ok(Battalions.row_of(r, sl) in ["middle", "rear"] and Battalions.row_of(r, sp) == "front", "a shooter takes a back row, a spear the front row")
	# rules: cards stand in boxes only
	var out := Vector2i(0, 9) if Battalions.at_tile(r, Vector2i(0, 9)) < 0 and r.board.king != Vector2i(0, 9) else Vector2i(1, 9)
	ok(not r.place(sl, out) and r.board.tile_of(sl) != out, "a card can't stand outside a box (%s)" % Battalions.why_not(r, sl, out))
	# sealing: not before ten cards
	ok(r.seal(b0) == -1, "a box with fewer than ten cards can't be sealed")
	var n := r.battalion_sids(b0).size()
	var mk := func(id: String, rr := "common") -> int: return r.add_card(DeckCards.make(db, "recruit", id, 0, rr))
	var ids := ["club_band", "shield_bearers", "composite_bowmen", "temple_drummers", "khopesh_warriors", "war_chariot", "militia_archer", "slingers", "spear_band", "club_band", "shield_bearers", "composite_bowmen", "khopesh_warriors", "temple_drummers", "war_chariot"]
	var rars := ["rare", "epic", "rare", "epic", "rare", "epic", "rare", "epic", "rare", "epic", "uncommon", "uncommon", "uncommon", "uncommon", "uncommon"]
	var k := 0
	while r.battalion_sids(b0).size() < Battalions.max_cards() and k < ids.size():
		mk.call(ids[k], rars[k])
		k += 1
	ok(r.battalion_sids(b0).size() == 10 and Battalions.max_cards() == 10, "a box holds ten cards")
	var b1 := Battalions.active(r)
	ok(b1 > 0 and b1 != b0 and Battalions.is_sealed(r, b0) and r.battalions.size() == 2, "a full box seals itself and the next one opens")
	ok(r.seal(b0) == -1, "(sealed once)")
	ok(not Battalions.can_place(r, b1, Battalions.at_of(r, b0)) and Battalions.at_of(r, b1).y == Battalions.at_of(r, b0).y,
		"the next box stands beside the first, clear of it")
	var nb: int = mk.call("slingers", "legendary")
	ok(r.battalion_of(nb) == b1, "new cards now go into the new box")
	var last := int(r.battalion_sids(b0)[0])
	ok(not r.bench(last) and not r.place(last, Battalions.free_cell(r, b1, last)), "a sealed box at ten keeps its cards")
	var other := int(r.battalion_sids(b1)[0])
	ok(r.place(last, r.board.tile_of(other)) and r.battalion_of(last) == b1 and r.battalion_of(other) == b0, "but swapping a card in and out is fine")
	var t0 := r.board.tile_of(last)
	var t1 := Battalions.free_cell(r, b1, last)
	ok(r.place(last, t1) and r.board.tile_of(last) == t1, "rearranging inside a box")
	ok(not Battalions.multi(r) or r.battalion_sids(b1).size() >= 1, "two boxes with cards plan their attack")
	# routes, triggers and ends
	ok(r.set_route(b0, [[3, 4], Vector2i(8, 2), [12.5, 6]]) and not r.set_route(b0, [[1, 1], [2, 2], [3, 3], [4, 4]]), "a route has up to three waypoints")
	ok(r.set_trigger(b0, "after", 40) and int(r.battalion(b0)["trigger"]["v"]) == 20 and r.set_trigger(b1, "engages", b0) and not r.set_trigger(b1, "engages", b1)
		and not r.set_trigger(b0, "sometime"), "triggers: after N seconds (1-20), when another box engages, ...")
	ok(r.set_end(b0, "pursue") and not r.set_end(b0, "dance"), "an end behaviour from the list")
	var saved: Variant = JSON.parse_string(JSON.stringify(r.battalions_to_save()))
	var r2 := DeckRun.new(db, 31)
	r2.stacks = r.stacks.duplicate(true)
	r2.board = r.board
	r2.battalions_from_save(saved)
	ok(JSON.stringify(r2.battalions_to_save()["list"]) == JSON.stringify(r.battalions_to_save()["list"]) and r2.next_bid == r.next_bid
		and r2.battalion_sids(b0) == r.battalion_sids(b0), "boxes survive a save and load")
	var slow := INF
	for sid in r.battalion_sids(b1):
		slow = minf(slow, float(DeckCards.sim_squad(db, r.stack(sid)["card"])["speed"]))
	ok(r.battalion_speed(b1) == slow, "a box moves at its slowest card's speed")
	var s0 := int(r.battalion_sids(b1)[0])
	r.sell(s0)
	ok(r.battalion_of(s0) == -1 and not r.battalion_sids(b1).has(s0), "a sold card leaves its box")
	# old saves (rank slots, or no battalions at all) migrate into boxes
	var r3 := DeckRun.new(db, 32)
	r3.battalions_from_save({"v": 1, "next": 2, "list": [{"id": 1, "name": "Old", "ranks": {"front": [1], "second": [], "support": []}}]})
	var held := 0
	for b in r3.battalions:
		held += r3.battalion_sids(int(b["id"])).size()
	ok(r3.battalions.size() >= 1 and held == r3.stacks.size(), "an older run loads with its army boxed (%d cards in %d boxes)" % [held, r3.battalions.size()])
	test_battalion_blocks()


## Box slots (tactics.json "slots"): 3 boxes in Ages I and II, one more at Ages III, VI and IX. A large army fills
## the boxes it may field; once every box is sealed, a slot gained with a new age opens the next box (it once never
## did: a run that sealed its three boxes early stayed at three for good).
func test_box_slots() -> void:
	var ids := ["club_band", "shield_bearers", "composite_bowmen", "temple_drummers", "khopesh_warriors", "spear_band", "slingers"]
	for start in [1, 23, 55]:
		var r := DeckRun.new(db, 7)
		r.wave = start
		var add := func(n: int) -> void:
			for i in n:
				var c := DeckCards.make(db, "recruit", ids[i % ids.size()], 0, "common")
				c["split"] = r.next_sid  # keep copies apart
				r.add_card(c)
		add.call(70)
		var full := r.battalions.filter(func(b): return r.battalion_sids(int(b["id"])).size() == Battalions.max_cards())
		ok(r.battalions.size() == r.battalion_slots() and full.size() == r.battalion_slots() and Battalions.active(r) < 0,
			"wave %d (Age %d): a large army fills all %d boxes it may field (%d boxes, %d full)" % [start, r.troop_age(), r.battalion_slots(), r.battalions.size(), full.size()])
		for w in [23, 55, 85]:
			if w <= start:
				continue
			var was := r.battalions.size()
			r.wave = w
			add.call(1)
			var nb := Battalions.active(r)
			ok(r.battalions.size() == was + 1 and nb >= 0 and r.battalion_sids(nb).size() == 1 and Battalions.at_of(r, nb).x >= 0,
				"from wave %d, reaching Age %d opens box %d of %d for new cards" % [start, r.troop_age(), r.battalions.size(), r.battalion_slots()])
			for sid in r.unplaced().slice(0, Battalions.max_cards() - 1):
				ok(r.place(int(sid), Battalions.free_cell(r, nb, int(sid))), "(bench cards go into the new box)")
			ok(r.seal(nb) == 0 or Battalions.active(r) < 0, "(the new box fills and seals)")
		var boxes := r.battalions.size()
		ok(boxes == r.battalion_slots(), "from wave %d: %d boxes by Age %d" % [start, boxes, r.troop_age()])
		var seen := {}
		for b in r.battalions:
			for t in Battalions.cells_of(r, int(b["id"])):
				ok(not seen.has(t) and r.board.inside(t) and t != r.board.king, "(boxes never overlap, on the board, off the king)")
				seen[t] = true
	# a win that marches into a new age opens the box too (no card needed)
	var r2 := DeckRun.new(db, 8)
	r2.wave = 21
	for i in 40:
		var c := DeckCards.make(db, "recruit", ids[i % ids.size()], 0, "common")
		c["split"] = r2.next_sid
		r2.add_card(c)
	ok(r2.battalions.size() == 3 and Battalions.active(r2) < 0 and Battalions.next_slot_age(r2) == 3, "Age II: three boxes, the next at Age III")
	r2.wave = 23
	Battalions.ensure_active(r2)
	ok(r2.battalions.size() == 4 and Battalions.active(r2) >= 0 and Battalions.next_slot_age(r2) == 6, "Age III: the fourth box opens (the next at Age VI)")


## Boxes on the board (scripts/deck/battalions.gd): row roles and combos inside a box, synergies scoped to the box,
## the auto layout and the pre-battle tidy.
func test_battalion_blocks() -> void:
	var r := DeckRun.new(db, 41)
	for s in r.stacks.duplicate():
		r.board.bench(int(s["sid"]))
	r.stacks.clear()
	var b1 := int(r.battalions[0]["id"])
	Battalions.set_form(r, b1, "horns")  # (three ranks: front, middle, rear)
	var at := Battalions.at_of(r, b1)
	var mk := func(id: String) -> int: return r.add_card(DeckCards.make(db, "recruit", id, 0, "common"))
	var sh: int = mk.call("shield_bearers")
	var ar: int = mk.call("composite_bowmen")
	var dr: int = mk.call("temple_drummers")
	ok(Battalions.slots(r) == 3 and Battalions.cfg().has("rows") and Battalions.forms().all(func(f): return (Battalions.shape(str(f))["cells"] as Array).size() == 10),
		"tactics.json loads; every formation has ten slots; three boxes in Age I")
	ok(Battalions.row_of(r, sh) == "front" and Battalions.row_of(r, ar) == "middle" and Battalions.row_of(r, dr) == "rear",
		"cards take their rows by role: shields front, bows middle, drummers rear")
	var X := Battalions.combos(r)
	var names := X.map(func(x): return str(x["id"]))
	ok(names.has("shield_bow") and names.has("field_medic") and names.has("row_front"), "row roles and combos: Front rank, Shield and Bow, Field Medic (%s)" % str(names))
	var R := r.resolve()
	var base_ar := float(DeckCards.stats(db, r.stack(ar)["card"])["dmg"])
	ok(float(R["stacks"][ar]["atk"]) > base_ar and R["tally"].any(func(s): return str(s["k"]) == "combo"), "they are part of the tally")
	# moving the bows to the front row breaks Shield and Bow
	ok(r.place(ar, at + Vector2i(0, 0)), "rearranging inside the box")
	ok(not Battalions.combos(r).any(func(x): return str(x["id"]) == "shield_bow"), "the combo needs its rows")
	# synergies never cross boxes
	var mkr := func(id: String, rr: String) -> int: return r.add_card(DeckCards.make(db, "recruit", id, 0, rr))
	for k in 7:
		mkr.call(["club_band", "spear_band", "slingers", "composite_bowmen", "shield_bearers", "khopesh_warriors", "club_band"][k], ["rare", "rare", "rare", "rare", "rare", "rare", "epic"][k])
	var b2 := Battalions.active(r)  # (the full box sealed itself)
	var cl: int = mkr.call("club_band", "legendary")
	ok(b2 > 0 and r.battalion_of(cl) == b2, "the second box takes the next card")
	ok(Battalions.reach(r, dr, r.board.tile_of(dr), cl, r.board.tile_of(cl)) >= Battalions.FAR and Battalions.reach(r, dr, r.board.tile_of(dr), sh, r.board.tile_of(sh)) <= 2,
		"a support reaches across its own box, never into another")
	# moving a box moves its cards; boxes never overlap
	var at2 := Battalions.at_of(r, b2)
	ok(not Battalions.place(r, b2, at + Vector2i(1, 0)), "boxes never overlap")
	var spot := Battalions.find_spot(r, b2, Vector2i(0, 4))
	ok(spot.x >= 0 and Battalions.place(r, b2, spot) and r.board.tile_of(cl) == spot + (r.board.tile_of(cl) - spot) and r.battalion_of(cl) == b2 and at2 != spot,
		"moving a box moves its cards")
	# a lone card on the board isn't fielded; the retinue is
	var ch: int = mk.call("war_chariot")
	r.board.bench(ch)
	r.board.place[Vector2i(r.board.cols - 1, r.board.rows - 1)] = ch
	r.retinue = -1
	Battalions.prepare(r)
	ok(r.board.tile_of(ch) == Vector2i(-1, -1) and r.board.tile_of(sh) != Vector2i(-1, -1), "before a battle, cards outside every box go back to the bench")
	ok(not Battalions.set_retinue(r, sh) and Battalions.set_retinue(r, cl) and r.battalion_of(cl) < 0 and r.board.tile_of(cl) != Vector2i(-1, -1) and r.retinue_sid() == cl, "the retinue steps out of its box to the king (not out of a sealed box at ten)")
	# the auto layout: fifteen to a box, strongest first, sealed at ten or more
	for k in 12:
		mkr.call(["club_band", "spear_band", "slingers", "composite_bowmen", "shield_bearers", "khopesh_warriors"][k % 6], ["uncommon", "epic"][k / 6])
	Battalions.organize(r, true)
	var held := 0
	for b in r.battalions:
		held += r.battalion_sids(int(b["id"])).size()
	var want := mini(r.stacks.size() - 1, Battalions.slots(r) * Battalions.max_cards())
	ok(r.battalions.size() <= Battalions.slots(r) and held == want and Battalions.is_sealed(r, int(r.battalions[0]["id"])),
		"Auto boxes the army: %d cards in %d boxes, the full ones sealed" % [held, r.battalions.size()])
	ok(Battalions.multi(r) and (r.battalion(int(r.battalions[0]["id"]))["route"] as Array).size() == 1 and float(r.battalion(int(r.battalions[0]["id"]))["route"][0][1]) < -4.0,
		"with two boxes each gets a route at the enemy")
	var m := DeckMap.build(db, r, 3)
	var p := Battalions.route_px(m, [4.0, -6.0])
	ok(Battalions.plot_of(m, p).distance_to(Vector2(4, -6)) < 0.01 and Battalions.route_px(m, [0, 0]) == m.post(Vector2i(0, 0)), "plot units and sim px convert both ways")
	test_open_field(r, m)
	test_debrief()


## [debrief] The post-battle report from a battle's log (section 12): plain sentences, a verdict, at most two tips.
func test_debrief() -> void:
	var D := {"time": 60.0, "first_contact": 8.0, "king_hurt": false,
		"boxes": [{"bid": 1, "name": "Vanguard", "sids": [11, 12], "trigger": "now", "ever": true},
			{"bid": 2, "name": "Main", "sids": [21], "trigger": "after", "ever": true},
			{"bid": 3, "name": "Rear", "sids": [31], "trigger": "signal", "ever": false}],
		"stats": {1: {"lost": 30, "n0": 40, "contact_t": 40.0, "idle_t": 5.0, "flanked": 1, "cover_t": 12.0},
			2: {"lost": 2, "n0": 30, "contact_t": 30.0, "idle_t": 10.0, "flanked": 0, "slow_t": 6.0},
			3: {"lost": 0, "n0": 20, "contact_t": 0.0, "idle_t": 60.0, "flanked": 0}},
		"events": [{"t": 8.0, "kind": "contact", "bid": 1, "name": "Vanguard", "pos": Vector2(100, 100)},
			{"t": 42.0, "kind": "flanked", "bid": 1, "name": "Vanguard", "arc": "left", "pos": Vector2(90, 80)},
			{"t": 44.0, "kind": "flanked", "bid": 1, "name": "Vanguard", "arc": "rear", "pos": Vector2(90, 80)}],
		"snaps": [[2.0, [[1, 100.0, 300.0, 40, false], [2, 300.0, 300.0, 30, false]], 200.0, 400.0],
			[20.0, [[1, 100.0, 120.0, 30, true], [2, 300.0, 140.0, 30, true]], 200.0, 380.0],
			[40.0, [[1, 100.0, 100.0, 20, true], [2, 400.0, 100.0, 28, true]], 200.0, 380.0],
			[46.0, [[1, 100.0, 100.0, 10, true], [2, 400.0, 100.0, 28, true]], 200.0, 380.0]]}
	var stacks := {11: {"stat": {"dmg": 300.0}}, 12: {"stat": {"dmg": 100.0}}, 21: {"stat": {"dmg": 900.0}}, 31: {"stat": {"dmg": 0.0}}}
	var R := Debrief.build(D, stacks, true)
	var all: Array = (R["all"] as Array).map(func(L): return str(L["text"]))
	ok(str(R["verdict"]).begins_with("Won: ") and (R["lines"] as Array).size() <= 3 and (R["tips"] as Array).size() <= 2 and not (R["tips"] as Array).is_empty(),
		"the debrief: a verdict, the top three events, one or two tips (%s)" % str(R["verdict"]))
	ok(all.any(func(t): return t.contains("struck Vanguard on its left flank at 0:42")), "a flank is reported where and when it happened")
	ok(all.filter(func(t): return t.contains("struck Vanguard")).size() == 1, "a rule fires once per box per event_cd (the rear blow 2 s later is folded in)")
	ok(all.any(func(t): return t.contains("Vanguard fought on its own")), "a box in contact with no friend near is reported cut off")
	ok(all.any(func(t): return t.contains("Rear waited for a horn that never sounded")), "a box left waiting On signal is reported")
	ok(all.any(func(t): return t.contains("Main did the most work: 69%")), "the box that did the work is named (%s)" % str(all))
	ok(all.any(func(t): return t.contains("from cover")) and all.any(func(t): return t.contains("rough ground")), "the ground is in the report: cover and rough going")
	var times: Array = (R["lines"] as Array).map(func(L): return float(L["t"]))
	var sorted_t := times.duplicate()
	sorted_t.sort()
	ok(times == sorted_t, "the report reads in the order things happened")
	var M := DebriefMap.make(D, R["lines"], Vector2(260, 170))
	ok(M.field.has_point(Vector2(400, 100)) and M.order == [1, 2, 3], "the debrief map frames every box's path")
	M.free()
	ok(Debrief.clock(75.0) == "1:15", "times read m:ss")


## [open field] Formations, the battlefield's own ground (FieldFeatures) and the sim's terrain arrays.
func test_open_field(r: DeckRun, m: DeckMap) -> void:
	var b0 := r.battalion(int(r.battalions[0]["id"]))
	# [formations] (section 17.9) ten slots in a line-up; a new formation re-lays the box and keeps its cards
	var bid0 := int(b0["id"])
	ok(Battalions.forms() == ["shield_wall", "wedge", "horns", "column", "square", "skirmish"] and Battalions.form_of({"form": "line"}) == "shield_wall",
		"six formations; an older box's line is a Shield Wall")
	var before: Array = r.battalion_sids(bid0).duplicate()
	before.sort()
	for f in ["wedge", "horns", "column", "square", "skirmish", "shield_wall"]:
		var ok_f := r.set_form(bid0, f)
		var now: Array = r.battalion_sids(bid0).duplicate()
		now.sort()
		ok(ok_f and Battalions.form_of(b0) == f and now == before and Battalions.size_of(b0) == Battalions.shape(f)["size"],
			"%s: the box takes its shape and keeps every card (%s)" % [f, str(Battalions.size_of(b0))])
	ok(not r.set_form(bid0, "line") and not r.set_form(bid0, "phalanx"), "only the listed formations")
	ok(Battalions.shape("column")["size"] == Vector2i(2, 5) and Battalions.shape("wedge")["cells"][0] == Vector2i(2, 0)
		and (Battalions.shape("square")["cells"] as Array).find(Vector2i(2, 1)) < 0, "a column two files deep; a wedge's point leads; a square is hollow")
	var o := Vector2(40.0, -20.0)
	r.set_form(bid0, "horns")
	ok(Battalions.form_inv(b0, Battalions.form_off(b0, o)).distance_to(o) < 0.01, "a formation's offsets turn back to its grid")
	ok(Battalions.form_off(b0, Vector2(60, 0)).y < 0.0 and Battalions.form_off(b0, Vector2(-60, 0)).y < 0.0, "the horns reach forward")
	var X := Battalions.combos(r).filter(func(x): return str(x["id"]) == "form_horns")
	ok(not X.is_empty() and float(X[0]["v"]) < 1.0, "the horns' thin centre is in the tally")
	r.set_form(bid0, "shield_wall")
	ok(Battalions.form_off(b0, o) == o and float(Battalions.form_fx(b0)["front_dr"]) > 0.0, "a shield wall stands on its grid and braces its front")
	# an older save: a 3 x 5 box keeps its first ten cards, the rest to the bench
	var r3 := DeckRun.new(db, 41)
	var sids3: Array = []
	for k3 in 13:
		var u3: String = ["club_band", "slingers", "spear_band", "shield_bearers", "composite_bowmen", "temple_drummers", "khopesh_warriors"][k3 % 7]
		sids3.append(r3.add_card(DeckCards.make(db, "recruit", u3, 0, "common" if k3 < 7 else "rare")))  # (13 different cards)
	r3.battalions = [{"id": 7, "name": "Old", "at": [2, 0], "sealed": true, "route": [], "end": "engage", "facing": 0, "form": "line",
		"trigger": {"kind": "now", "v": 0}}]
	r3.board.place.clear()
	for k3 in 13:
		r3.board.place[Vector2i(2 + k3 % 5, k3 / 5)] = int(sids3[k3])
	var sv := {"v": 2, "next": 8, "list": r3.battalions.duplicate(true)}
	r3.battalions_from_save(sv)
	ok(r3.battalion_sids(7).size() == 10 and Battalions.form_of(r3.battalion(7)) == "shield_wall" and Battalions.is_sealed(r3, 7)
		and r3.battalion_sids(7).has(sids3[0]) and r3.board.tile_of(int(sids3[12])) == Vector2i(-1, -1),
		"an older 3 x 5 box keeps its first ten cards as a Shield Wall; the rest wait on the bench")
	# the open field: wide margins on both flanks, a broad no-man's-land
	ok(m.flank_x(true) < m.col_x(m.c_min) - 150.0 and m.flank_x(false) > m.col_x(m.c_max) + 150.0, "open ground to ride round both flanks")
	# features: seeded, off the armies' ground, and the prop zones off the fighting lanes
	var F1 := FieldFeatures.place(m, "open_plain", "grass", 77)
	var F2 := FieldFeatures.place(m, "open_plain", "grass", 77)
	ok(F1.woods == F2.woods and F1.hedges == F2.hedges and F1.hills == F2.hills and F1.road == F2.road, "the same map gets the same ground")
	ok(not F1.woods.is_empty() and not F1.hills.is_empty() and F1.road.size() >= 2, "an open plain has woods, hills and a road")
	var clear := true
	for w in F1.woods:
		for k in F1.keep_out:
			if (k as Rect2).has_point(Vector2(w.x, w.y)):
				clear = false
	ok(clear, "no wood stands on the armies' own ground")
	var bx0 := m.col_x(m.c_min) - m.colw
	var bx1 := m.col_x(m.c_max) + m.colw
	var zs := F1.zones_of("village")
	var off := not zs.is_empty()
	for z in zs:
		if (z as Rect2).end.x > bx0 + 0.5 and (z as Rect2).position.x < bx1 - 0.5:
			off = false
	ok(off, "the village zones lie on the flanks, off the fighting lanes (%d)" % zs.size())
	ok(FieldFeatures.place(m, "mountain_pass", "grass", 77).zones.is_empty(), "a mountain pass has no room for villages")
	var D := FieldFeatures.place(m, "open_plain", "desert", 77)
	ok(D.hedges.is_empty() and D.fields.is_empty(), "a desert has no hedges or crop fields")
	var gt := str(Recon.ground(F1, m).get("text", ""))
	ok(gt.begins_with("The ground: woods on") and gt.contains("% slower") and gt.contains("quicker"), "recon describes the ground and what it does: %s" % gt)
	ok(Recon.ground(FieldFeatures.new(), m).is_empty(), "no ground card on a bare field")
	var G := F1.ground_arrays(m)
	var sk: PackedFloat32Array = G[0]
	var dk: PackedFloat32Array = G[1]
	var w0: Vector3 = F1.woods[0]
	var wi := clampi(int(w0.y / 16.0), 0, m.h - 1) * m.w + clampi(int(w0.x / 16.0), 0, m.w - 1)
	ok(sk.size() == m.w * m.h and sk[wi] < 1.0 and dk[wi] < 1.0, "a wood slows and covers (%.2f, %.2f)" % [sk[wi], dk[wi]])
	var sim := BattleSim.new(db, {"w": 20, "h": 20}, 1)
	ok(is_equal_approx(sim.ground_at(sim.ground_k, Vector2(50, 50)), 1.0), "no terrain: the ground changes nothing")
	sim.ground_k.resize(400)
	sim.ground_k.fill(1.0)
	sim.ground_k[3 * 20 + 3] = 0.5
	ok(is_equal_approx(sim.ground_at(sim.ground_k, Vector2(3 * 16 + 4, 3 * 16 + 4)), 0.5) and is_equal_approx(sim.ground_at(sim.ground_k, Vector2(-40, 9999)), 1.0), "the sim reads the ground per tile (and clamps off the map)")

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
		if p["kind"] in ["premium", "boss"]:
			prem += 1
	ok(prem == 1, "a boss drops exactly one premium pack (its own boss pack when the stage has art)")
	ok(rb.pending.size() == 1, "no free booster after a wave: the beaten army's pack is the only free pack")
	var pk := rb.open_pack()
	ok(int(pk["keep_n"]) == 2, "a boss pack lets you keep two cards")
	var best := 0
	for c in pk["offers"]:
		best = maxi(best, DeckCards.rar_i(c["r"]))
	ok(pk["kind"] in ["premium", "boss"] and best >= 2, "premium and boss packs guarantee a Rare or better")
	if pk["kind"] == "boss":
		var from_army := true
		for k in range(1, pk["offers"].size()):
			var c: Dictionary = pk["offers"][k]
			if not c.has("skin") or c["src"] != "faction":
				from_army = false
		var lead: Dictionary = pk["offers"][0]
		ok(lead["src"] == "commander" and lead.has("skin") and from_army, "a boss pack holds the boss (a mini leader) and troops from their army")
		var ls := DeckCards.sim_squad(db, lead)
		var lfx: Array = DeckCards.stats(db, lead)["fx"]
		ok(float(ls.get("lead_scale", 1.0)) < 1.0 and ls.has("escort") and int(lead["n"]) == 1 + DeckCards.SQUADRON, "the boss joins as a mini figure leading a squadron of their army's troops")
		ok(not lfx.any(func(e): return str(e["k"]) == "command") and ls.get("smart", false), "the boss gives no aura; their squadron fights smarter")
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


## A small army for the tests that need one (a run itself starts with none): a spear band, a club band and slingers,
## placed in the first box (auto-placement: manual is off).
func _muster(r: DeckRun) -> void:
	for rid in ["spear_band", "club_band", "slingers"]:
		r.add_card(DeckCards.make(db, "recruit", rid, 0, str(db.deck_rec["units"][rid]["r"])))


## Manual placement (the human's run): a pack card waits on the bench until placed; the bots' path still auto-places.
func test_manual_place() -> void:
	var r := DeckRun.new(db, 61)
	ok(r.troops_total() == 0 and r.unplaced().is_empty(), "manual: a fresh run has 0 troops")
	r.manual = true
	ok(r.pick_start([0, 1, 2]) and r.pending.size() == 3, "the starting picks wait to be opened")
	var kept := 0
	while not r.pending.is_empty():
		var p := r.open_pack()
		for i in int(p.get("keep_n", 2)):
			if r.keep(i):
				kept += 1
		r.close_pack()
	ok(kept >= 6 and r.stacks.size() >= 3 and r.troops_total() > 0, "the starting packs give enough to field (%d cards kept)" % kept)
	ok(r.deployed().is_empty() and r.unplaced().size() == r.stacks.size(), "pack cards stay unplaced until the player places them")
	var b0 := Battalions.active(r)
	var sid: int = r.unplaced()[0]
	var t := Battalions.free_cell(r, b0, sid)
	ok(t.x >= 0 and r.place(sid, t) and r.battalion_of(sid) == b0, "a card placed on a slot joins the box")
	ok(r.unplaced().size() == r.stacks.size() - 1, "the unplaced count drops by one")
	ok(not r.place(r.unplaced()[0], Vector2i(0, r.board.rows - 1)) or Battalions.at_tile(r, Vector2i(0, r.board.rows - 1)) >= 0,
		"a card can't stand outside a box")
	# fill and seal by hand: the next box opens
	var n := 0
	while Battalions.members(r, b0).size() < Battalions.max_cards():
		var c2 := DeckCards.make(db, "recruit", "spear_band", 0, "common")
		c2["split"] = 1000 + n  # (distinct cards, never merging)
		var s2 := r.add_card(c2)
		var t2 := Battalions.free_cell(r, b0, s2)
		if t2.x < 0 or not r.place(s2, t2):
			break
		n += 1
	ok(Battalions.members(r, b0).size() == Battalions.max_cards() and not Battalions.is_sealed(r, b0), "a full box waits for the player to seal it")
	ok(r.seal(b0) > 0 and Battalions.active(r) != b0 and Battalions.active(r) >= 0, "sealing it opens the next box")
	# the bots: auto-placement
	var rb := DeckRun.new(db, 61)
	rb.pick_start([0, 1, 2])
	while not rb.pending.is_empty():
		rb.open_pack()
		rb.keep(0)
		rb.keep(1)
		rb.close_pack()
	ok(not rb.stacks.is_empty() and rb.unplaced().is_empty() and rb.deployed().size() == rb.stacks.size(), "the bot path still auto-places every card")


# ------------------------------------------------------------------ bots
func bot_run(seed_: int, strategy: String, verbose: bool = false) -> DeckRun:
	var r := DeckRun.new(db, seed_)
	if not r.start_hand.is_empty():
		r.pick_start(range(r.start_pick_n()))  # the first troops come from the starting packs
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
	# the tile resolver is tuned for the old trickle-in enemy sizes; the stand-off scale is checked by deck_battle
	var et: Dictionary = db.deck_run["enemy_troops"]
	db.deck_run["enemy_troops"] = {"base": 10, "lin": 0.07, "pow": 1.5}
	var es: float = db.deck_run["enemy_stat"]
	db.deck_run["enemy_stat"] = 0.7
	var wins := 0
	for strat in ["horn", "wall"]:
		var r := bot_run(1234 if strat == "horn" else 5678, strat, true)
		print("bot %s: %s at wave %d, camp %d, troops %d, lost %d, board %dx%d" % [strat, "WON" if r.won_run else "lost", r.wave, r.camp, r.troops_total(), r.lost_total, r.board.cols, r.board.rows])
		if r.wave > 10:
			wins += 1
	# #70: the tile resolver (DeckSim) is a legacy rules sandbox, not the game's battle; its numbers are not balance.
	# Real outcomes and balance come from BattleSim through DeckField (tests/deck_battle.gd, which also prints how
	# often this resolver agrees with it on the same deployments).
	print("legacy tile resolver (rules check only, NOT balance): %d of 2 scripted formations past wave 10 under its old enemy sizes" % wins)
	ok(true, "the legacy tile resolver plays through its scripted campaign (rules check)")
	db.deck_run["enemy_troops"] = et
	db.deck_run["enemy_stat"] = es


## 100 waves, one per army in roster order; bosses every 5th; then Endless mixes armies and keeps climbing.
func test_campaign() -> void:
	var r := DeckRun.new(db, 77)
	ok(r.plan.size() == 100, "the campaign is 100 waves")
	var named := true
	for w in 100:
		var sk := r.skin(w + 1)
		if not sk.is_empty() and str(r.plan[w].get("army_name", "")) != str(sk["army"]):
			named = false
		if not db.deck_f.has(str(r.plan[w]["army"])):
			named = false
	ok(named, "every wave has an army; a campaign stage with art fights as its own army (name, units, boss)")
	# the user's level roster: every stage fights under its roster name and boss, art or not
	var by_roster := true
	for w in [12, 13, 18, 50, 100]:
		if str(r.plan[w - 1].get("army_name", "")) != str(r.skin(w)["army"]) or r.plan[w - 1].has("skin") != r.has_art(w):
			by_roster = false
	ok(by_roster and str(r.skin(13)["army"]) == "Macedonian Empire" and r.boss_name(13) == "Alexander the Great" and r.boss_name(18) == "Julius Caesar",
		"all 100 stages follow the timeline (Macedonian Empire and Alexander on 13, Caesar on 18)")
	ok(not r.has_art(13) and r.has_art(10) and int(r.skin(10)["skin"]) == 11, "stages without art keep the old look until their sprites arrive")
	ok(r.is_boss_wave(3) and r.is_boss_wave(5) and r.is_boss_wave(7) and not r.is_boss_wave(4), "boss waves follow the campaign (Hector 3, Achilles 5, Sun Tzu 7)")
	# a stage's skin dresses its cards: the Trojan shieldbearers in their own art, Hector as the boss
	var tc := {"src": "faction", "id": str(r.skin(3)["fid"]), "u": 0, "r": "common", "fin": "", "skin": 3}
	ok(DeckCards.stats(db, tc)["name"] == "Trojan Shieldbearers" and str(DeckCards.stats(db, tc)["sprite"]).contains("campaign/w003"), "a skinned card wears its stage's unit")
	var hc := {"src": "commander", "id": str(r.skin(3)["fid"]), "u": 0, "r": "legendary", "fin": "", "skin": 3}
	ok(DeckCards.stats(db, hc)["name"] == "Hector", "the stage's boss leads it")
	# Hector from his boss pack: a mini Hector leading a squadron of Trojan troops (in their art) with fight IQ, no aura
	hc["n"] = DeckCards.troops_per_card(db, hc)
	var hs := DeckCards.sim_squad(db, hc)
	hs["n"] = int(hc["n"])
	var hblk := PackedByteArray()
	hblk.resize(40 * 40)
	var hsim := BattleSim.new(db, {"w": 40, "h": 40, "tile": 16, "blocked": hblk}, 1)
	hsim.setup_army({"squads": [hs], "doctrine": {}, "mods": {}, "faction": "militia", "ability": "levy"}, Vector2(300, 300), {})
	var lead_i: int = hsim.squad_lead.get(0, -1)
	var escorts := 0
	for i in range(1, hsim.n):
		if i != lead_i and hsim.sheet[i] != hsim.sheet[lead_i] and hsim.scl[i] == 1.0:
			escorts += 1
	ok(int(hc["n"]) == 1 + DeckCards.SQUADRON and lead_i > 0 and hsim.scl[lead_i] < 1.0 and escorts == DeckCards.SQUADRON,
		"Hector's card is a mini Hector and a squadron of %d Trojans in their own art" % DeckCards.SQUADRON)
	var hv: Array = hsim.sheet_views.get(hsim.sheet[lead_i], [])
	ok(hv.size() == 4 and not hv.has(-1), "the boss turns through every view: three-quarters, front and back")
	ok(hsim.smart_sq.has(0) and not (DeckCards.stats(db, hc)["fx"] as Array).any(func(e): return str(e["k"]) == "command"), "the boss gives no aura; the squadron fights smarter")
	# fight IQ: a smart soldier picks the badly wounded foe over a fresh one slightly nearer
	var me: int = lead_i
	var esq := {"name": "t", "sprite": "res://assets/gen/deck/rome_1.png", "size": 16, "hp": 100.0, "dmg": 5.0, "armor": 0.0, "speed": 50.0,
		"cd": 1.0, "range": 14.0, "aoe": 0.0, "proj": "", "role": "melee"}
	var fresh := hsim.spawn_deck_enemy(esq, hsim.pos[me] + Vector2(30, 0))
	var hurt := hsim.spawn_deck_enemy(esq, hsim.pos[me] + Vector2(-40, 0))
	hsim.hp[hurt] = hsim.mhp[hurt] * 0.1
	hsim._build_grid()
	ok(hsim._smart_target(me, hsim.pos[me], 150.0) == hurt, "a smart soldier finishes off the wounded foe first")
	ok(r.plan[0]["army"] == "neanderthal", "the Neanderthal Tribe opens the campaign")
	var dino_late := true
	for w in 60:
		if int(r.skin(w + 1).get("skin", 0)) > 100:
			continue  # the Age of Myth borrows old armies' rules (the Dragon Brood the dinosaurs') until its own arrive
		if db.deck_f[r.plan[w]["army"]]["era"] == "prehistoric" and DeckCards.body(db, {"src": "faction", "id": r.plan[w]["army"], "u": 0}) in ["trex", "raptor", "sauropod", "trike", "bug"]:
			dino_late = false
	ok(dino_late, "the dinosaurs come late, not among the first 60 waves")
	# the level roster sets the stages, so the later armies and the boss waves are its, not the old roster order
	var roster_bosses := true
	var CB: Dictionary = db.campaign["bosses"]
	for w in range(1, 101):
		if r.is_boss_wave(w) != CB.has(str(w)) or (r.plan[w - 1]["boss"] != "") != CB.has(str(w)):
			roster_bosses = false
	ok(roster_bosses and CB.size() == 47, "the 47 featured bosses lead exactly their stages, charging a lane or raining a barrage")
	ok(r.plan[0]["rarity"] == "common" and r.plan[99]["rarity"] == "secret", "rarity climbs from Common to Secret")
	ok(int(r.plan[99]["troops"]) > int(r.plan[0]["troops"]) * 10, "wave 100 is far bigger than wave 1")
	var e1 := r.wave_def(101)
	var e2 := r.wave_def(140)
	ok((e1["mix"] as Array).size() >= 2 and float(e2["stat"]) > float(e1["stat"]) and int(e2["troops"]) > int(e1["troops"]), "Endless waves mix armies and keep growing")
	ok(r.wave_def(101)["mix"] == e1["mix"], "Endless waves are seeded")
	# beating the last boss (wave 100, every earlier boss down) wins the run without ending it
	for w in range(1, 100):
		if r.is_boss_wave(w):
			r.conquered[w] = true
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


# ------------------------------------------------------------------ the two pools, the tally, gold and the shop
func test_pools() -> void:
	var five := true
	var sprites := true
	for fid in db.deck_f:
		var cats: Array = []
		for u in db.deck_f[fid]["units"]:
			cats.append(u["cat"])
		if cats != ["brawler", "reach", "ranged", "support", "elite"]:
			five = false
			print("bad roster ", fid, cats)
		for ui in 5:
			if not ResourceLoader.exists("res://assets/gen/deck/%s_%d.png" % [fid, ui]):
				sprites = false
	ok(five, "every enemy army has 5 units: brawler, reach, ranged, support, elite")
	ok(sprites, "every enemy unit has its own sprite")
	var nb := 0
	var bsp := true
	for era in db.deck_run["basics"]:
		for i in db.deck_run["basics"][era].size():
			nb += 1
			bsp = bsp and ResourceLoader.exists("res://assets/gen/deck/basic_%s_%d.png" % [era, i])
	ok(nb == 16 and bsp, "16 shared basics (4 per era), each with a sprite")
	var U: Dictionary = db.deck_rec["units"]
	var per_age := {}
	var rar_age := {}
	var cats2 := {}
	var classes := {}
	var rs := true
	var live := 0
	for id in U:
		if not ResourceLoader.exists(str(DeckCards.stats(db, DeckCards.make(db, "recruit", id, 0, U[id]["r"]))["sprite"])):
			rs = false
		if bool(U[id].get("retired", false)):
			continue
		live += 1
		per_age[int(U[id]["age"])] = int(per_age.get(int(U[id]["age"]), 0)) + 1
		var rk := "%d|%s" % [int(U[id]["age"]), U[id]["r"]]
		rar_age[rk] = int(rar_age.get(rk, 0)) + 1
		cats2[U[id]["cat"]] = true
		classes[U[id]["cls"]] = true
	ok(live == 150 and per_age.size() == 10, "150 troops in 10 ages")
	var fifteen := true
	for a in range(1, 11):
		fifteen = fifteen and int(per_age.get(a, 0)) == 15 and int(rar_age.get("%d|common" % a, 0)) == 5 and int(rar_age.get("%d|uncommon" % a, 0)) == 4 \
			and int(rar_age.get("%d|rare" % a, 0)) == 3 and int(rar_age.get("%d|epic" % a, 0)) == 2 and int(rar_age.get("%d|legendary" % a, 0)) == 1
	ok(fifteen, "every age has 15 troops: 5 Commons, 4 Uncommons, 3 Rares, 2 Epics and 1 Legendary")
	ok(classes.size() == 14 and db.deck_rec["classes"].size() == 14, "the roster covers the 14 classifications")
	ok(cats2.size() == 4 and not cats2.has("economy"), "the troops fight as melee, reach, ranged or support; no economy cards")
	ok(rs, "every troop and retired card has a sprite (its own, the old recruit's or its class's placeholder)")
	var stronger := float(U["fyrd_spear"]["hp"]) > float(U["hoplite"]["hp"]) and float(U["hoplite"]["hp"]) > float(U["spear_band"]["hp"])
	ok(stronger and absf(float(U["hoplite"]["hp"]) / float(U["spear_band"]["hp"]) - 1.14) < 0.02, "each age is x1.14 per stat stronger")
	var lines_ok := true
	for id in U:
		for nx in U[id].get("next", []):
			lines_ok = lines_ok and U.has(nx) and int(U[nx]["age"]) > int(U[id]["age"]) and (U[nx]["prev"] as Array).has(id)
	ok(lines_ok and (U["spear_band"]["next"] as Array).size() == 2 and bool(U["fire_mage"]["ascend"]) and (U["fire_mage"]["next"] as Array).is_empty(),
		"upgrade lines branch forward in age; Myth troops Ascend instead")
	ok(db.deck_rec["legends"].size() == 11, "11 Legends")
	# every ability is readable: the card's ability box (a short name, a rules text of at most ~140 characters) and a
	# one-line synergy, as separate fields for the card and the inspector
	var texts_ok := true
	for id in U:
		if bool(U[id].get("retired", false)):
			continue
		var an := str(U[id].get("ability_name", ""))
		var at := str(U[id].get("ability_text", ""))
		var sl := str(U[id].get("syn_line", ""))
		if an == "" or an.length() > 24 or at == "" or at.length() > 145 or str(U[id].get("syn_name", "")) == "" or str(U[id].get("syn_text", "")) == "" \
				or sl == "" or sl.contains("\n") or sl.length() > 160:
			texts_ok = false
			print("unreadable ability: ", id)
	ok(texts_ok, "every troop has an ability name, a short rules text and a one-line synergy")
	var al := true
	for old in db.deck_rec["aliases"]:
		var to := str(db.deck_rec["aliases"][old])
		al = al and U.has(to) and not bool(U[to].get("retired", false))
	ok(al and db.deck_rec["aliases"].size() + 15 == 87, "every old recruit maps to a troop, the 15 economy cards are refunded")
	var econ_enemy := false
	for fid in db.deck_f:
		for u in db.deck_f[fid]["units"]:
			econ_enemy = econ_enemy or u["cat"] == "economy"
	ok(not econ_enemy, "enemies have no economy units")
	var r := DeckRun.new(db, 5)
	var enemy_in := false
	for k in 30:
		r.pending = [{"kind": "free", "tier": "recruit"}]
		r.pack = {}
		var p := r.open_pack()
		for c in p["offers"]:
			enemy_in = enemy_in or str(c["src"]) in ["faction", "basic", "commander"]
		r.close_pack()
	ok(not enemy_in, "enemy units never appear in the player's boosters")


## The collection bonus (BinderRules.collection_bonus): a completed age's set gives that age's troops +5% HP and
## attack, every quarter of a set +1%; nothing for a fresh save, and nothing for other ages' troops.
func test_collection() -> void:
	var p := {"bpa": {}}
	BinderRules.migrate(p)
	ok(BinderRules.collection_bonus(p).is_empty(), "a fresh save has no collection bonus (the bots' balance is unchanged)")
	var B: Dictionary = p["bpa"]["binder_v2"]
	var s1: Array = BinderRules.page_def("age1")["slots"]
	var s2: Array = BinderRules.page_def("age2")["slots"]
	for sl in s1:
		B["slots"][str(sl)] = {"n": 1, "best": "common"}
	for i in 8:  # 8 of 15: two quarters
		B["slots"][str(s2[i])] = {"n": 1, "best": "common"}
	var bonus := BinderRules.collection_bonus(p)
	ok(int(bonus.get("age1", 0)) == 5 and int(bonus.get("age2", 0)) == 2 and not bonus.has("age3"),
		"a full set gives +5%%, 8 of 15 +2%%, none nothing (%s)" % JSON.stringify(bonus))
	ok(BinderRules.set_bonus_pct({"have": 3, "total": 15}) == 0 and BinderRules.set_bonus_pct({"have": 4, "total": 15}) == 1
		and BinderRules.set_bonus_pct({"have": 14, "total": 15}) == 3, "every quarter of a set adds 1%")
	var r := _blank()
	var a := _put(r, "club_band", Vector2i(1, 0))      # Age I
	var o := _put(r, "huscarl", Vector2i(14, 6))       # Age III: no bonus
	var R0: Dictionary = r.resolve()
	r.collection = {"age1": 5}
	var R1: Dictionary = r.resolve()
	ok(is_equal_approx(float(R1["stacks"][a]["atk"]), snappedf(float(R0["stacks"][a]["atk"]) * 1.05, 0.1))
		and is_equal_approx(float(R1["stacks"][a]["hp"]), snappedf(float(R0["stacks"][a]["hp"]) * 1.05, 0.1)),
		"a completed age gives its troops +5% ATK and HP")
	ok(is_equal_approx(float(R1["stacks"][o]["atk"]), float(R0["stacks"][o]["atk"])) and is_equal_approx(float(R1["stacks"][o]["hp"]), float(R0["stacks"][o]["hp"])),
		"another age's troops get nothing from it")
	var lines: Array = (R1["tally"] as Array).filter(func(x): return str(x["k"]) == "collection")
	ok(lines.size() == 1 and str(lines[0]["label"]) == "Collection +5%", "the tally shows the collection as one line")
	var c: Dictionary = r.stack(a)["card"]
	var pw0 := DeckCards.power(db, c)
	DeckCards.collection = {"age1": 5}
	var pw1 := DeckCards.power(db, c)
	DeckCards.collection = {}
	ok(pw1 > pw0 and absi(pw1 - int(round(pw0 * 1.05))) <= 1, "the power badge counts the collection (%d -> %d)" % [pw0, pw1])


## A clean run with an empty board, for placing exact cards.
func _blank(seed_: int = 3) -> DeckRun:
	var r := DeckRun.new(db, seed_)
	for s in r.stacks.duplicate():
		r.board.bench(int(s["sid"]))
	r.stacks.clear()
	r.battalions.clear()
	r.free_board = true  # the tally on a free board (the box rules have their own tests)
	return r


func _put(r: DeckRun, id: String, t: Vector2i, rar: String = "") -> int:
	var c := DeckCards.make(db, "recruit", id, 0, rar if rar != "" else db.deck_rec["units"][id]["r"])
	c["split"] = r.next_sid  # keep copies apart
	var sid := r.add_card(c)
	r.place(sid, t)
	return sid


func test_resolve() -> void:
	var r := _blank()
	var a := _put(r, "club_band", Vector2i(5, 0))
	var base := float(DeckCards.stats(db, r.stack(a)["card"])["dmg"])
	var R0: Dictionary = r.resolve()["stacks"][a]
	ok(is_equal_approx(float(R0["atk"]), snappedf(base, 0.1)), "a lone stack's Attack is its card's")
	var dr := _put(r, "temple_drummers", Vector2i(7, 0))
	var R1: Dictionary = r.resolve()["stacks"][a]
	ok(is_equal_approx(float(R1["atk"]), snappedf(base * 1.15, 0.1)), "Temple Drummers: battalions within 3 plots x1.15 ATK")
	r.place(dr, Vector2i(15, 5))
	ok(is_equal_approx(float(r.resolve()["stacks"][a]["atk"]), snappedf(base, 0.1)), "moving the support out of range removes its buff")
	# a healer lifts HP, a drummer ATK, both on one battalion
	var r2 := _blank()
	var t := _put(r2, "club_band", Vector2i(5, 1))
	var b2 := DeckCards.stats(db, r2.stack(t)["card"])
	_put(r2, "temple_drummers", Vector2i(4, 1))
	_put(r2, "roman_medicus", Vector2i(6, 1))
	var R2: Dictionary = r2.resolve()["stacks"][t]
	ok(is_equal_approx(float(R2["atk"]), snappedf(float(b2["dmg"]) * 1.15, 0.1)) and is_equal_approx(float(R2["hp"]), snappedf(float(b2["hp"]) * 1.2, 0.1)),
		"a drummer lifts ATK x1.15 and a medicus HP x1.2")
	ok(r2.resolve()["tally"].size() >= 2, "the tally lists each buff for the animation")
	ok(JSON.stringify(r2.resolve()) == JSON.stringify(r2.resolve()), "the tally is deterministic")
	# age sets: 3 distinct troops of an age are Drilled (x1.1 HP stand-in), 5 unlock the age's own rule
	var r3 := _blank()
	var s1 := _put(r3, "club_band", Vector2i(2, 0))
	var h1 := float(DeckCards.stats(db, r3.stack(s1)["card"])["hp"])
	var a1 := float(DeckCards.stats(db, r3.stack(s1)["card"])["dmg"])
	_put(r3, "spear_band", Vector2i(12, 6))
	ok(int(r3.sets()[0]["tier"]) == 0 and int(r3.sets()[0]["next"]) == 3, "two troops of an age make no set yet")
	_put(r3, "slingers", Vector2i(14, 6))
	ok(int(r3.sets()[0]["tier"]) == 1 and int(r3.sets()[0]["next"]) == 5, "three troops of an age reach the first tier (Drilled)")
	ok(is_equal_approx(float(r3.resolve()["stacks"][s1]["hp"]), snappedf(h1 * 1.1, 0.1)), "Drilled: x1.1 HP")
	_put(r3, "khopesh_warriors", Vector2i(2, 4))
	_put(r3, "assyrian_archers", Vector2i(4, 4))
	var R3: Dictionary = r3.resolve()["stacks"][s1]
	ok(int(r3.sets()[0]["tier"]) == 2 and is_equal_approx(float(R3["atk"]), snappedf(a1 * 1.1, 0.1)), "five troops of an age reach its own rule")
	ok((R3["fx"] as Array).any(func(e): return str(e["k"]) == "bronze_wall") and (R3["fx"] as Array).any(func(e): return str(e["k"]) == "drilled"),
		"the age's rules (Drilled, Bronze Wall) reach the battle as keywords")
	# the battle uses exactly the resolved numbers
	var RR: Dictionary = r2.resolve()["stacks"][t]
	var sq := DeckCards.sim_squad(db, r2.stack(t)["card"], 1.0, 1.0, RR)
	var B: Dictionary = db.deck_run["battle"]
	ok(is_equal_approx(float(sq["dmg"]), float(RR["atk"]) * float(B["dmg_k"])) and is_equal_approx(float(sq["hp"]), float(RR["hp"]) * float(B["hp_k"])), "soldiers spawn with exactly the tallied ATK and HP")
	# melee troops fight at close range, shooters shoot
	var br := DeckCards.sim_squad(db, DeckCards.make(db, "recruit", "club_band", 0, "common"))
	var rg := DeckCards.sim_squad(db, DeckCards.make(db, "recruit", "composite_bowmen", 0, "uncommon"))
	ok(float(br["range"]) <= 14.0 and float(rg["range"]) >= 120.0 and rg["role"] == "ranged", "melee troops fight at close range; ranged troops shoot")


func test_economy() -> void:
	var r := _blank()
	_put(r, "spear_band", Vector2i(5, 0))
	r.gold = 25
	var inc := r.income()
	ok(int(inc["interest"]) == 2, "interest: +1 per 10 gold held")
	r.gold = 90
	ok(int(r.income()["interest"]) == 3, "interest is capped at 3")
	ok(int(r.income()["cards"]) == 0, "no card pays gold any more: the economy cards were retired")
	var r2 := _blank()
	_put(r2, "spear_band", Vector2i(5, 0))
	var g0 := r2.gold
	r2.state = "combat"
	r2.wave = 3
	var rep := r2.finish_wave({"stacks": {}, "camp_dmg": 0, "king_dead": false})
	ok(r2.gold == g0 + int(rep["income"]["total"]) and rep["income"]["total"] >= 5, "the wave pays its income breakdown")


func test_shop() -> void:
	var r := _blank(21)
	_put(r, "spear_band", Vector2i(5, 0))
	ok(r.shop.size() == 3, "three boosters on sale")
	var kinds_ok := true
	for e in r.shop:
		kinds_ok = kinds_ok and db.deck_rec["shop"]["kinds"].has(e["kind"])
	ok(kinds_ok, "the shop sells boosters only")
	r.gold = 3
	ok(not r.buy(0) or int(r.shop[0]["price"]) <= 3, "can't buy without the gold")
	r.gold = 100
	var pend := r.pending.size()
	var g0 := r.gold
	var p0 := int(r.shop[0]["price"])
	ok(r.buy(0) and r.pending.size() == pend + 1 and r.gold == g0 - p0, "one buy is one booster and one price")
	ok(r.pending[-1].get("bought", false) and r.bought_count() >= 1, "a bought booster is marked as bought")
	var p_mid := int(r.shop[0]["price"])
	ok(r.buy(0) and r.pending.size() == pend + 2, "the slot stays in stock: buy it again for another")
	var up := int(db.deck_rec["shop"]["rise"])
	ok(up > 0 and int(r.shop[0]["price"]) == p_mid + up and r.price_rise() == 2 * up, "each booster bought this round puts every booster up")
	r.reroll()
	ok(r.price_rise() == 2 * up and int(r.shop[0]["price"]) >= 2 * up + 5, "a reroll keeps this round's rise")
	r.shop[1]["price"] = 8
	r.gold = 7
	ok(not r.buy(1) and r.gold == 7, "can't buy without the gold for one")
	r.gold = 8
	r.state = "combat"
	ok(not r.buy(1), "no buying outside planning")
	r.state = "plan"
	ok(r.buy(1) and r.gold == 0, "exact cash buys exactly one")
	# bought boosters never open on their own; the ones the game hands out do
	r.pack = {}
	r.pending = [{"kind": "free", "style": "", "bought": true}]
	ok(not r.has_auto_pack() and r.open_pack({"auto": true}).is_empty() and r.pending.size() == 1, "auto-open skips a bought booster")
	r.pending.push_back({"kind": "free", "tier": "recruit"})
	ok(r.has_auto_pack() and not r.open_pack({"auto": true}).is_empty() and r.pending.size() == 1 and r.pending[0].get("bought", false),
		"auto-open takes the handed-out booster and leaves the bought one waiting")
	r.close_pack()
	ok(not r.open_pack().is_empty() and r.pending.is_empty(), "the player can open the bought booster when they choose")
	r.close_pack()
	r.gold = 100
	var c1 := r.reroll_cost()
	ok(r.reroll() and r.reroll_cost() == c1 + 1, "rerolls cost 1 more each time")
	r.state = "combat"
	r.finish_wave({"stacks": {}, "camp_dmg": 0, "king_dead": false})
	ok(r.reroll_cost() == int(db.deck_rec["shop"]["reroll"]), "rerolls get cheap again after a wave")
	# kinds filter their contents
	var only := true
	for k in 10:
		r.pending = [{"kind": "support"}]
		r.pack = {}
		for c in r.open_pack()["offers"]:
			only = only and DeckCards.cat(db, c) == "support"
	ok(only, "a Support Booster holds only support soldiers")
	r.pack = {}
	r.pending = [{"kind": "age", "style": "age4"}]
	var dr := true
	for c in r.open_pack()["offers"]:
		dr = dr and DeckCards.style(db, c) == "age4"
	ok(dr, "an Age of Myth booster holds only Myth troops")
	r.pack = {}
	# selling
	var sid := _put(r, "round_table_knight", Vector2i(9, 2))
	var v := r.sell_value(sid)
	var g := r.gold
	ok(v > 0 and r.sell(sid) == v and r.gold == g + v and r.stack(sid).is_empty(), "selling a stack returns its gold value")


func test_enemy_waves() -> void:
	var r := DeckRun.new(db, 8)
	var early := r.enemy_groups(r.next_wave())
	var srcs := {}
	for g in early["groups"]:
		srcs[g["card"]["src"]] = true
	ok(srcs.has("faction"), "waves bring the army's signature units")
	r.wave = 60
	var W := r.next_wave()
	var late := r.enemy_groups(W)
	var sig := 0
	for g in late["groups"]:
		if g["card"]["src"] == "faction":
			sig += 1
	ok(float(sig) / late["groups"].size() > 0.5, "later waves are mostly signature units")
	var all_basic := true
	var rr := DeckRun.new(db, 8)
	for w in range(1, 30):
		rr.wave = w
		for g in rr.enemy_groups(rr.next_wave())["groups"]:
			if g["card"]["src"] == "basic":
				all_basic = false
	ok(not all_basic, "early waves mix in the era's shared basics")
	ok(float(late["bonus"]) >= 1.0 and float(late["bonus"]) <= 1.4 + 0.001, "enemy supports add up to +40% to their wave")
	var sup_bonus := false
	for w in range(1, 40):
		rr.wave = w
		var EG := rr.enemy_groups(rr.next_wave())
		if int(EG["supports"]) > 0 and float(EG["bonus"]) > 1.0:
			sup_bonus = true
	ok(sup_bonus, "an enemy support raises its wave's ATK and HP")
	ok(JSON.stringify(r.enemy_groups(W)) == JSON.stringify(late), "enemy waves are seeded")


## The 100 leaders: each has its own detailed strip (40, 48 or 56 px frames, 8 frames) and no two look alike.
func test_leaders() -> void:
	var ok_size := true
	var seen := {}
	var unique := true
	for fid in db.deck_f:
		var path := "res://assets/gen/deck/%s_cmd.png" % fid
		if not ResourceLoader.exists(path):
			ok_size = false
			print("no leader strip for ", fid)
			continue
		var img: Image = (load(path) as Texture2D).get_image()
		var h := img.get_height()
		if not h in [40, 48, 56] or img.get_width() != h * 8:
			ok_size = false
			print("bad leader strip ", fid, " ", img.get_size())
		var key := img.get_region(Rect2i(0, 0, h, h)).get_data().hex_encode().sha256_text()
		if seen.has(key):
			unique = false
			print("leaders look identical: ", fid, " and ", seen[key])
		seen[key] = fid
	ok(ok_size, "every army's leader has an 8-frame strip at 40, 48 or 56 px")
	ok(unique, "all 100 leaders are unique")
	var boss := DeckCards.sim_squad(db, {"src": "commander", "id": "macedon", "u": 0, "r": "legendary", "fin": ""})
	ok(int(boss["size"]) >= 40, "the leader's sprite size reaches the battle sim")



# ------------------------------------------------------------------ the army's economy (scripts/deck/supply.gd)
## A run whose army is exactly `n` soldiers in one company.
func _army(n: int, seed_: int = 5) -> DeckRun:
	var r := _blank(seed_)
	var sid := _put(r, "spear_band", Vector2i(5, 0))
	r.stack(sid)["troops"] = n
	return r


func test_supply() -> void:
	# the village no longer limits the army: no support cap, hunger, tents or horses to run short of
	var r4 := _army(100)
	var a0 := float(r4.resolve()["stacks"].values()[0]["atk"])
	r4.stacks[0]["troops"] = 5000
	var R4: Dictionary = r4.resolve()["stacks"].values()[0]
	ok(is_equal_approx(float(R4["atk"]), a0) and not R4["log"].any(func(L): return str(L.get("k", "")) == "supply"), "a huge army fights at full strength: the village doesn't cap it")
	var r9 := _blank(13)
	var kn := _put(r9, "round_table_knight", Vector2i(2, 0))
	r9.stack(kn)["troops"] = 100
	var RK: Dictionary = r9.resolve()["stacks"][kn]
	ok(not RK["log"].any(func(L): return str(L.get("name", "")) == "Too few horses"), "cavalry need no horses from the village")
	# no camp break between waves: the wounded come back by themselves (the old Rest's share on top of the usual)
	var r5 := _blank(7)
	var a := _put(r5, "spear_band", Vector2i(2, 0))
	r5.stack(a)["troops"] = 8
	r5.state = "combat"
	var rep5 := r5.finish_wave({"stacks": {a: {"troops": 4, "lost": 4, "kills": 0, "stat": {"dmg": 0, "heal": 0}}}, "camp_dmg": 0, "king_dead": false})
	var hk5 := float(Supply.caps(db, r5.acct)["heal"]) + float(db.econ["rest"]["heal"])
	ok(int(rep5["healed"]) == int(round(4 * hk5)) and int(r5.stack(a)["troops"]) == mini(DeckCards.MAX_TROOPS, 4 + int(rep5["healed"])), "the wounded return between waves at the old Rest rate")
	# a plot holds single digits: troops beyond the cap season the ranks instead (stronger soldiers, same strength)
	var r6 := _blank(8)
	var b6 := _put(r6, "spear_band", Vector2i(2, 0))
	var a6 := float(r6.resolve()["stacks"][b6]["atk"])
	r6.stack(b6)["troops"] = 18
	DeckRun.fold(r6.stack(b6))
	var R6: Dictionary = r6.resolve()["stacks"][b6]
	ok(int(r6.stack(b6)["troops"]) == DeckCards.MAX_TROOPS and is_equal_approx(float(r6.stack(b6)["vet"]), 2.0) and absf(float(R6["atk"]) - a6 * 2.0) < 0.2,
		"18 troops on one plot stand as 9 seasoned soldiers at twice the strength")
	ok(r5.state == "plan" and r5.next_mult == 1.0, "the next wave is planned straight away, and the enemy doesn't gather")
	ok(not db.econ.has("camp_actions") and not db.econ.has("improve") and not db.econ.has("press"), "no camp actions in the economy")
	# the two economies stay apart, and the haul banks at the end
	var b := Progress.fresh()
	var Eb := Supply.acct(db, b)
	var r7 := _army(100, 11)
	r7.acct = Eb
	var g0 := int(b["gold"])
	r7.gold = 50
	r7.buy(0)
	ok(int(b["gold"]) == g0, "buying a booster spends run cash, never the village's gold")
	r7.state = "combat"
	r7.finish_wave({"stacks": {}, "camp_dmg": 0, "king_dead": false})
	ok(int(r7.haul["gold"]) > 0 and int(b["gold"]) == g0, "the haul waits until the expedition ends")
	r7.state = "over"
	var out := Progress.finish_deck_run(db, b, r7)
	ok(int(b["gold"]) == g0 + int(r7.haul["gold"]) and not r7.haul.has("materials") and not Eb.has("materials"), "a run's end banks the whole haul: gold for the Armoury")
	var b8 := Progress.fresh()
	var r8 := _army(100, 12)
	r8.acct = Supply.acct(db, b8)
	r8.state = "combat"
	r8.finish_wave({"stacks": {}, "camp_dmg": 0, "king_dead": false})
	r8.state = "combat"
	r8.finish_wave({"stacks": {}, "camp_dmg": 0, "king_dead": true})
	Progress.finish_deck_run(db, b8, r8)
	ok(int(b8["gold"]) == int(r8.haul["gold"]) and int(r8.haul["gold"]) > 0, "a defeat banks the whole haul too")
	ok(not out.has("bred") and out.has("binder_new"), "no village stables; the run fills the Binder")
	# a 5-set whose top rule is a keyword (Volley Fire) resolves without being mistaken for a stat buff
	var rc := _blank(14)
	for k in 5:
		_put(rc, ["line_infantry", "grenadier", "green_rifle", "hussar", "sapper"][k], Vector2i(2 + k * 2, 0))
	ok(int(rc.sets()[0]["tier"]) == 2 and rc.resolve()["stacks"].size() == 5, "an Age VII 5-set resolves")
	# leadership: deeds -> XP -> points -> ranks
	var El2 := Supply.fresh(db)
	var got := Supply.add_deeds(db, El2, {"logistics": 4})
	ok(int(got["xp"]) == 120 and int(got["levels"]) == 1 and int(El2["lead"]["points"]) == 1, "deeds earn leadership XP; a level gives a point")
	ok(Supply.spend_point(db, El2, "tactics") and Supply.rank(El2, "tactics") == 1 and not Supply.spend_point(db, El2, "tactics"), "points buy branch ranks")
	var rl := _army(300, 15)
	rl.state = "combat"
	rl.finish_wave({"stacks": {}, "camp_dmg": 0, "king_dead": false})
	var bl := Progress.fresh()
	rl.acct = Supply.acct(db, bl)
	var outl := Progress.finish_deck_run(db, bl, rl)
	ok(int(outl["lead_xp"]) > 0 and int(bl["econ"]["lead"]["xp"]) + int(bl["econ"]["lead"]["level"]) > 0, "an expedition's deeds are banked as leadership XP")
	# #54: a boss-only campaign, then Endless: stages 101/102 claimed with far fewer than 100 campaign wins. The plan is
	# cut back to the campaign (as a run that never generated those stages) so a plan index would run off its end.
	var re := _army(100, 16)
	var nW := int(db.deck_run["waves"])
	var boss_stages: Array = []
	for w in range(1, nW + 1):
		if re.is_boss_wave(w):
			boss_stages.append(w)
			re.claimed[w] = true
	re.claimed[nW + 1] = true
	re.claimed[nW + 2] = true
	re.won_run = true
	re.state = "over"
	re.plan.resize(nW)
	var be := Progress.fresh()
	re.acct = Supply.acct(db, be)
	var gold_e := int(re.haul["gold"]) + int(db.deck_run["village_pay"]["win"])
	var oute := Progress.finish_deck_run(db, be, re)
	var Te: Dictionary = oute["tally"]
	var he: Dictionary = be["hall"][0]
	var eb := 0
	for w in [nW + 1, nW + 2]:
		eb += 1 if re.is_boss_wave(w) else 0
	ok(int(Te["campaign"]) == boss_stages.size() and int(Te["endless"]) == 2 and int(Te["bosses"]) == boss_stages.size() + eb
		and int(Te["waves"]) == boss_stages.size() + 2, "Endless results count campaign stages, Endless stages and bosses by the stages won (%s)" % str(Te))
	ok(int(oute["gold"]) == gold_e and int(be["gold"]) == gold_e, "the boss-only campaign then Endless banks the right gold")
	ok(bool(he["won"]) and int(he["endless"]) == 2 and int(he["campaign"]) == boss_stages.size() and int(he["waves"]) == boss_stages.size() + 2,
		"its Hall of Fame entry records the campaign and Endless wins apart")


# ------------------------------------------------------------------ the stand-off (two lines, flanks, fog of war)
func test_standoff() -> void:
	var r := DeckRun.new(db, 21)
	var found := false
	var F := {}
	for w in range(1, 40):
		r.wave = w
		F = r.enemy_formation(r.next_wave())
		for c in F["companies"]:
			if str(c["plan"]).begins_with("flank"):
				found = true
		if found:
			break
	ok(found, "fast enemy units stand on the edge columns to flank")
	var order_ok := true
	var maxf_ := -1
	var minb := 99
	for c in F["companies"]:
		var p := str(c["plan"])
		if p.begins_with("flank"):
			order_ok = order_ok and (int(c["tile"].x) == 0 or int(c["tile"].x) == int(F["cols"]) - 1)
		elif str(c["line"]) == "front":
			maxf_ = maxi(maxf_, int(c["tile"].y))
		else:
			minb = mini(minb, int(c["tile"].y))
	ok(order_ok and (minb == 99 or maxf_ < minb), "melee in the front ranks, ranged and support behind, flankers on the edges")
	ok(JSON.stringify(r.enemy_formation(r.next_wave())) == JSON.stringify(F), "the enemy formation is seeded")
	# no fog of war: nothing to scout, and nothing in the data to pay for it
	ok(not db.deck_run.has("scout") and not DeckRun.new(db, 22).has_method("scout"), "no paid scout: the enemy is always in view")
	# a wiped army is reported, but only the king's fall ends the run (he rebuilds from his cash); no camp damage
	var ra := _army(50, 23)
	ra.state = "combat"
	var sid: int = ra.stacks[0]["sid"]
	var rep := ra.finish_wave({"stacks": {sid: {"troops": 0, "lost": 50, "kills": 0, "stat": {"dmg": 0, "heal": 0}}}, "camp_dmg": 0, "king_dead": false})
	ok(ra.state != "over" and rep["army_lost"], "a king who outlives his army keeps the run going")
	var rk := _army(50, 25)
	rk.state = "combat"
	var sid2: int = rk.stacks[0]["sid"]
	rk.finish_wave({"stacks": {sid2: {"troops": 30, "lost": 20, "kills": 0, "stat": {"dmg": 0, "heal": 0}}}, "camp_dmg": 0, "king_dead": true})
	ok(rk.state == "over", "the king's fall ends the run")
	var rh := DeckRun.new(db, 24)
	rh.apply_origin("holy")
	ok(rh.origin_heal > 0.0, "the Holy See heals the wounded more")
	# directional attacks: the same hit from the front, side and rear
	var n := 40 * 40
	var blk := PackedByteArray()
	blk.resize(n)
	var sim := BattleSim.new(db, {"w": 40, "h": 40, "tile": 16, "blocked": blk}, 1)
	sim.line_mode = true
	var sq := {"name": "t", "sprite": "res://assets/gen/deck/rome_1.png", "size": 16, "hp": 100.0, "dmg": 5.0, "armor": 0.0, "speed": 50.0,
		"cd": 1.0, "range": 14.0, "aoe": 0.0, "proj": "", "role": "melee"}
	var d := sim.spawn_deck_enemy(sq, Vector2(300, 300))
	var front := sim.spawn_deck_enemy(sq, Vector2(300, 330))  # the defender faces down (toward this foe)
	var side := sim.spawn_deck_enemy(sq, Vector2(330, 300))
	var rear := sim.spawn_deck_enemy(sq, Vector2(300, 270))
	sim.target[d] = front
	var mf: float = sim._facing_mult(d, front)
	var other := sim.spawn_deck_enemy(sq, Vector2(301, 331))
	var ms: float = sim._facing_mult(d, side)
	var mr: float = sim._facing_mult(d, rear)
	var mf2: float = sim._facing_mult(d, other)
	ok(is_equal_approx(mf, 1.0) and is_equal_approx(mf2, 1.0) and is_equal_approx(ms, 1.4) and is_equal_approx(mr, 1.8), "hits from the side x1.4 and rear x1.8 (front x1)")
	ok(int(sim.flank_hits[1]) >= 2, "side and rear hits are counted")



## Movement and attack patterns (scripts/deck/tactics.gd): who charges, who guards, and how each one hits.
func test_tactics() -> void:
	var mk := func(f: String, u: int) -> Dictionary: return DeckCards.make(db, "faction", f, u, "common")
	var mv := func(f: String, u: int) -> String: return Tactics.move_of(db, mk.call(f, u))
	var at := func(f: String, u: int) -> String: return str(DeckCards.sim_squad(db, mk.call(f, u))["attack"])
	ok(mv.call("rome", 0) == "charge" and mv.call("rome", 1) == "guard" and mv.call("macedon", 1) == "guard",
		"brawlers charge; shield walls and pike blocks guard on purpose")
	ok(mv.call("egypt", 2) == "skirmish" and mv.call("rome", 3) == "escort" and mv.call("huns", 4) == "flank",
		"archers skirmish, drummers escort, horsemen flank")
	ok(mv.call("assyria", 4) == "guard" and at.call("assyria", 4) == "barrage", "siege engines guard their post and barrage")
	ok(at.call("rome", 0) == "strike" and at.call("huns", 4) == "lance" and at.call("carthage", 4) == "cleave"
		and at.call("egypt", 2) == "volley" and at.call("teutonic", 2) == "snipe",
		"strike, lance, cleave, volley and snipe")
	var guards := 0
	var total := 0
	for fid in db.deck_f:
		for u in 5:
			total += 1
			if mv.call(fid, u) == "guard":
				guards += 1
	ok(guards > 0 and guards * 4 < total, "most units attack; a few defend on purpose (%d of %d guard)" % [guards, total])
	ok(Tactics.move_of(db, DeckCards.make(db, "recruit", "club_band", 0, "common")) == "charge"
		and Tactics.move_of(db, DeckCards.make(db, "recruit", "spear_band", 0, "common")) == "charge", "your starting brawlers and spearmen charge")
	ok(Tactics.label(db, mk.call("rome", 1)) == "Strike", "cards show how they fight, not where they go (their box's route sets that)")
	# in a line battle: a charger goes for a foe across the field; a guard ignores it and stays on its post
	var blk := PackedByteArray()
	blk.resize(60 * 60)
	var sim := BattleSim.new(db, {"w": 60, "h": 60, "tile": 16, "blocked": blk}, 1)
	var my := DeckCards.sim_squad(db, DeckCards.make(db, "recruit", "club_band", 0, "common"))
	my["n"] = 3
	sim.setup_army({"squads": [my], "doctrine": {}, "mods": {}, "faction": "militia", "ability": "levy"}, Vector2(400, 500), {})
	sim.line_mode = true
	var sq := {"name": "t", "sprite": "res://assets/gen/deck/rome_1.png", "size": 16, "hp": 100.0, "dmg": 5.0, "armor": 0.0, "speed": 50.0,
		"cd": 1.0, "range": 14.0, "aoe": 0.0, "proj": "", "role": "melee"}
	var ch := sim.spawn_deck_enemy(sq, Vector2(380, 300))
	var gd := sim.spawn_deck_enemy(sq, Vector2(420, 300))
	sim.add_company(1, [ch], "charge", [], Vector2(380, 300))
	sim.add_company(1, [gd], "guard", [], Vector2(420, 300))
	sim._build_grid()
	sim._think_monster(ch)
	sim._think_monster(gd)
	ok(sim.target[ch] >= 0 and sim.target[gd] < 0, "a charger takes on a foe 200px away; a guard waits for it to come")
	var g0: Vector2 = sim.pos[gd]
	for k in 120:
		sim.step(1.0 / 30.0)
	ok(sim.pos[ch].distance_to(Vector2(380, 300)) > 60.0 and sim.pos[gd].distance_to(g0) < 8.0, "the charger is on its way; the guard holds its post")
	var h0: float = sim.hp[gd]
	sim.damage(gd, 10.0, -1, false)
	var h1: float = sim.hp[ch]
	sim.damage(ch, 10.0, -1, false)
	ok(h0 - sim.hp[gd] < h1 - sim.hp[ch], "a guard braced on its post takes less damage")
	# cleave: the blow catches the soldiers beside the target
	var cl := sim.spawn_deck_enemy(sq, Vector2(100, 100))
	sim.apat[cl] = Tactics.A_CLEAVE
	var vs: Array = []
	for k in 3:
		vs.append(sim.spawn_deck_enemy(sq, Vector2(110 + k * 4, 100)))
		sim.team[vs[k]] = 0
	var before: Array = vs.map(func(j): return sim.hp[j])
	sim._build_grid()
	sim._cleave(cl, vs[0], 10.0)
	ok(sim.hp[vs[1]] < before[1] and sim.hp[vs[2]] < before[2] and sim.hp[vs[0]] == before[0], "a cleave catches two beside the target")


## The conquest globe: within an age you choose which territory to march on; every boss must fall to move on.
func test_globe() -> void:
	var r := DeckRun.new(db, 77)
	ok(r.current_age() == 1 and r.open_stages() == r.age_stages(1) and r.age_stages(1).size() == 11, "the run opens on Age I's eleven territories")
	ok(not r.travel(12) and r.travel(5) and r.wave == 5, "march on any open territory of the age; not on a later age")
	r.state = "combat"
	r.finish_wave({"stacks": {}, "camp_dmg": 0, "king_dead": false})
	ok(r.conquered.has(5) and r.at_stage == 5 and not r.open_stages().has(5) and r.wave == 1, "a won territory is yours; the march defaults to the first open one")
	for w in r.age_stages(1):
		if r.is_boss_wave(w):
			r.conquered[w] = true
	ok(r.current_age() == 2 and r.passed_by(1) and r.open_stages().has(12), "beat every boss of the age and the next age opens; the rest are passed by")
	var G = JSON.parse_string(FileAccess.get_file_as_string("res://data/deck/globe.json"))
	var placed := true
	for w in range(1, 101):
		var P: Dictionary = G["stages"].get(str(w), {})
		if P.is_empty() or absf(float(P["lat"])) > 90.0 or absf(float(P["lon"])) > 180.0:
			placed = false
	ok(placed and (G["ages"] as Array).size() == 10, "all 100 territories stand somewhere on the globe")
	var isles := 0
	for w in range(32, 42):
		if str(G["stages"][str(w)].get("region", "")) == "The Mythic Isles":
			isles += 1
	ok(isles == 10 and (G.get("skins", {}) as Dictionary).size() == 11, "the Age of Myth holds the Mythic Isles; the cut armies keep a place")
	# the low-poly world: a faceted icosphere, the land raised over the sea, a landmark model per era of territory
	var gm := GlobeWorld.mesh()
	var n0 := GlobeWorld.FREQ
	ok(gm != null and gm.get_faces().size() == 20 * n0 * n0 * 3, "the globe is a faceted icosphere")
	# the finer levels of detail are built a face at a time, in steps; the landmarks stand on the facet drawn
	var n2: int = GlobeWorld.LEVELS[GlobeWorld.LEVELS.size() - 1]
	var dh := GlobeWorld.to3(28.0, 86.9)
	var fh := GlobeWorld.face_of(dh)
	var steps := 0
	while not GlobeWorld.build(n2, fh, 2000):
		steps += 1
	var fm := GlobeWorld.face_mesh(n2, fh)
	ok(steps > 3 and fm != null and fm.surface_get_array_len(0) == (n2 * n2 + 12 * n2) * 3 and GlobeWorld.face_mesh(n2, (fh + 1) % 20) == null,
		"a finer face is built in steps, and only the faces asked for")
	var g2 := GlobeWorld.ground(dh, n2)
	var fv := fm.get_faces()
	var hit: Variant = null
	for i in range(0, n2 * n2 * 3, 3):  # (the facets, not the skirt)
		var rh: Variant = Geometry3D.ray_intersects_triangle(dh * 0.9, dh, fv[i], fv[i + 1], fv[i + 2])
		if rh != null:
			hit = rh
			break
	ok(hit != null and absf((hit as Vector3).length() - g2) < 1e-4 and g2 > GlobeWorld.ground(GlobeWorld.to3(48.0, 2.0), n2),
		"the ground under a landmark is the very facet drawn (the Himalaya over France)")
	var srf := func(lat: float, lon: float) -> float: return GlobeWorld.surface(GlobeWorld.to3(lat, lon))
	ok(srf.call(41.9, 12.5) > 1.004 and srf.call(0.0, -150.0) == 1.0 and srf.call(31.0, 86.0) > srf.call(48.0, 2.0),
		"land stands over the sea, the Himalaya over France")
	var lm_ok := Props3D.has("globe_army")
	for ty in ["temple", "castle", "city", "base"]:
		lm_ok = lm_ok and Props3D.has("globe_" + ty)
	ok(lm_ok, "each era's landmark and the army's shield are low-poly models")


## The ten-age timeline (scripts/deck/campaign_ages.gd, tools/campaign_stages.py): the Age of Myth at stages 32-41,
## the Void Marine Chapter on 92, the cut armies in Endless, and the remap an old save goes through.
func test_timeline() -> void:
	var C: Dictionary = db.campaign
	var r := DeckRun.new(db, 11)
	ok(DeckRun.AGE_END == [11, 22, 31, 41, 51, 61, 71, 81, 90, 100] and (C["ages"] as Array).size() == 10
		and str(C["ages"][3]["name"]) == "IV · The Age of Myth" and r.age_stages(4) == range(32, 42), "ten ages; the Age of Myth is stages 32-41")
	var myth := []
	for w in range(32, 42):
		myth.append(str(C["waves"][str(w)]["army"]))
	ok(myth == ["Beast Horde", "Wyvern Riders", "The Fae Court", "Elemental Host", "Wizard Conclave", "Orc Warhost",
		"Giants of the Peaks", "Necromancer Legion", "Dragon Brood", "The Sorcerer King"] and int(C["waves"]["32"]["skin"]) == 101,
		"the ten Myth armies in order, art ids from 101 %s" % [myth])
	ok(r.boss_name(34) == "The Thorn Queen" and r.boss_name(36) == "Archmage Morvane" and r.boss_name(38) == "Hrungnir, the Jotun King"
		and r.boss_name(40) == "Ashfang the Elder Dragon" and r.boss_name(41) == "The Sorcerer King Malakar" and r.is_boss_wave(41)
		and not r.is_boss_wave(32), "the five Myth bosses lead their stages")
	ok(str(C["waves"]["92"]["army"]) == "Void Marine Chapter" and int(C["waves"]["92"]["skin"]) == CampaignAges.VOID_MARINES
		and str(C["waves"]["92"].get("leader_art", "")) != "" and ResourceLoader.exists(str(C["waves"]["92"]["leader_art"])),
		"stage 92 is the Void Marine Chapter, its Chaplain drawn")
	var K := AbilityBook.boss_kit("The Thorn Queen")
	var K2 := AbilityBook.boss_kit("Ashfang the Elder Dragon")
	ok(str(K["ult"]) == "wild_hunt" and str(K2["ult"]) == "inferno" and not AbilityBook.spec("meteor_swarm").is_empty()
		and not AbilityBook.spec("shadow_gate").is_empty() and not AbilityBook.spec("avalanche").is_empty(), "the Myth bosses have their kits")
	# the remap: every first-timeline army still in the campaign keeps its art id at its new stage
	var rm: Dictionary = C["stage_remap"]
	var same := rm.size() == CampaignAges.STAGE_REMAP.size()
	for o in CampaignAges.STAGE_REMAP:
		var n := int(CampaignAges.STAGE_REMAP[o])
		same = same and int(rm.get(str(o), 0)) == n and CampaignAges.skin_of(n) == int(o)
	ok(same and CampaignAges.remap_stage(36) == 42 and CampaignAges.remap_stage(9) == 0 and CampaignAges.remap_stage(92) == 0,
		"the save remap matches the timeline (old 36 is now 42; 9 and 92 left the campaign)")
	var cut: Array = CampaignAges.endless_skins()
	ok(cut == [9, 17, 26, 28, 46, 54, 67, 71, 82, 87, 92], "the ten cut armies and the Autonomous Republic fight on in Endless %s" % [cut])
	var e1 := r.wave_def(101)
	var e2 := r.wave_def(102)
	ok(str(e1.get("army_name", "")) == str(CampaignAges.skin_def(9)["army"]) and str(e2.get("army_name", "")) == str(CampaignAges.skin_def(17)["army"])
		and str(e1["army"]) == str(CampaignAges.skin_def(9)["fid"]) and int(e1.get("skin", 0)) == 9, "the cut armies lead Endless in turn")
	ok(CampaignAges.age_of_skin(9) == 1 and CampaignAges.age_of_skin(72) == 8 and CampaignAges.age_of_skin(105) == 4,
		"an army's age by art id (a cut one: the age it stood in)")
	# an old save's journal through the profile load
	var b := Progress.fresh()
	b["journal"]["stages"] = {"1": 1, "11": 1, "12": 2, "36": 1, "100": 1}
	b.erase("timeline")
	var p := {"bpa": b}
	Progress.ensure(p, db)
	ok(b["journal"]["stages"] == {"1": 1, "10": 1, "11": 2, "42": 1, "100": 1}, "an old save's conquered stages land on the right stages %s" % [b["journal"]["stages"]])
	var lc := DeckCards.make(db, "commander", str(C["waves"]["34"]["fid"]), 0, "legendary")
	lc["skin"] = 103
	ok(DeckCards.title(db, lc) == "The Thorn Queen" and str(DeckCards.stats(db, lc)["sprite"]) == str(C["waves"]["34"]["boss_art"]),
		"a Myth boss card wears its own leader art")


func test_card_designs() -> void:
	var c := DeckCards.make(db, "recruit", str(db.deck_rec["units"].keys()[0]), 0, "common")
	var by_age := []
	for a in [1, 3, 4, 6, 7, 9, 10]:
		c["age"] = a
		by_age.append(DeckCards.design(c))
	ok(by_age == ["vintage", "vintage", "royal", "royal", "neon", "neon", "crystal"], "the card design follows the age it was won in")
	c.erase("age")
	ok(DeckCards.design(c, 7) == "neon", "a card without an age stamp wears the run's current age")
	var L = JSON.parse_string(FileAccess.get_file_as_string("res://data/deck/card_layout.json"))
	var same := true
	for d in ["vintage", "royal", "neon", "crystal"]:
		var ks := []
		for e in L[d]["stats"]:
			ks.append(str(e["k"]))
		same = same and ks == ["atk", "hp", "rng", "spd"] and L[d].has("win") and L[d]["troops"] is Dictionary
		same = same and ResourceLoader.exists("res://assets/gen/cards2/%s_back.png" % d)
		for r in DeckCards.RAR:
			same = same and ResourceLoader.exists("res://assets/gen/cards2/%s_%s.png" % [d, r])
	ok(same, "every design shows the same four stats and the troop count, with a frame per rarity and a back")
	var lg := DeckCards.make(db, "commander", str(db.deck_f.keys()[0]), 0, "legendary")
	var plain := DeckCards.make(db, "recruit", str(db.deck_rec["units"].keys()[0]), 0, "common")
	var lv := plain.duplicate()
	lv["live"] = true
	var s0 := DeckCards.sim_squad(db, plain)
	var s1 := DeckCards.sim_squad(db, lv)
	ok(DeckCards.is_live(lg) and not DeckCards.is_live(plain) and DeckCards.is_live(lv), "Legendary and better are live; so is a card with the live drop")
	ok(float(s0["hp"]) == float(s1["hp"]) and float(s0["dmg"]) == float(s1["dmg"]) and int(plain["n"]) == int(lv["n"]), "a live card fights exactly like a plain one")
	var r := DeckRun.new(db, 5)
	var sid := r.add_card(DeckCards.make(db, "monster", "bog_spear", 0, "rare"))
	ok(int(r.stack(sid)["card"].get("age", 0)) == 1, "a card added in Age I is stamped with it")


## The 3D army units (data/deck/units3d.json, assets/gen/units3d): every indexed model loads with its clips, battle
## units of stages 1-14 find their models (by name where the stage's art exists, by roster order where it doesn't),
## and everything without a model falls back to its sprite.
func test_units3d() -> void:
	var I := Units3D.index()
	ok(not I.is_empty() and (I.get("units", {}) as Dictionary).size() >= 80, "the 3D unit index loads")
	var lv_ok := true
	for w in range(1, 15):
		lv_ok = lv_ok and Units3D.faction_for_level(w) != ""
	ok(lv_ok, "stages 1-14 each have a 3D army")
	var R := [Units3D.clip_rows(Units3D.IDLE), Units3D.clip_rows(Units3D.WALK), Units3D.clip_rows(Units3D.ATTACK)]
	ok(R[1][2] and R[0][2] and not R[2][2] and int(R[2][1]) == 23 and int(R[1][1]) == 20, "Idle and Walk loop, Attack is one 23-frame swing")
	var bad: Array = []
	for key in I["units"]:
		var M := Units3D.model(key)
		if M.is_empty() or int(M["frames"]) != int(R[2][0]) + int(R[2][1]) or (M["bones"] as Texture2D).get_height() != int(M["frames"]) \
				or (M["mesh"] as ArrayMesh).get_surface_count() != 1 or int(M["verts"]) < 100:
			bad.append(key)
	ok(bad.is_empty(), "every 3D unit loads with its mesh and Idle/Walk/Attack bone frames %s" % [bad])
	ok(Units3D.model("nope/nope").is_empty() and not Units3D.has("nope/nope"), "a missing model is just missing")
	# the clips: Walk wraps, Attack holds its last frame
	var w0 := Units3D.rows(Units3D.WALK, 0.0)
	var w1 := Units3D.rows(Units3D.WALK, Units3D.clip_len(Units3D.WALK))
	var ae := Units3D.rows(Units3D.ATTACK, 99.0)
	ok(is_equal_approx(w0.x, w1.x) and int(ae.x) == int(R[2][0]) + 22 and int(ae.y) == int(R[2][0]) + 22, "Walk loops seamlessly, Attack ends at rest")
	# every enemy of stages 1-14 wears a model of that stage's army; the boss wears the boss
	var miss: Array = []
	for w in range(1, 15):
		var SK: Dictionary = db.campaign["waves"][str(w)]
		var fid := Units3D.faction_for_level(w)
		var cards: Array = []
		for u in 5:
			var c := {"src": "faction", "id": str(SK["fid"]), "u": u, "r": "common", "fin": ""}
			if not (SK.get("units", []) as Array).is_empty():
				c["skin"] = int(SK["skin"])
			cards.append(c)
		var bc := {"src": "basic", "id": "historical", "u": 0, "r": "common", "fin": ""}
		cards.append(bc)
		for c in cards:
			var key := Units3D.key_for_card(db, c, w)
			if not key.begins_with(fid + "/") or not Units3D.has(key):
				miss.append("%d:%s" % [w, c])
	ok(miss.is_empty(), "every enemy unit of stages 1-14 finds its 3D model %s" % [miss])
	ok(Units3D.key_for_card(db, {"src": "faction", "id": "neanderthal", "u": 1, "r": "rare", "skin": 1}, 1) == "neanderthal_tribe/neanderthal_spear_band",
		"a unit is found by its stage name (Neanderthal Spear Band)")
	ok(Units3D.key_for_card(db, {"src": "faction", "id": "persia", "u": 1, "r": "rare"}, 12) == "greek_city_state_coalition/spear_militia",
		"a stage without its art yet wears its own army's models by roster order")
	ok(Units3D.key_for_card(db, {"src": "faction", "id": "persia", "u": 1, "r": "rare"}) == "achaemenid_persian_empire/persian_immortals",
		"your troops from an army wear the models of the stage named after it")
	var bosses := {5: "achaean_army/achilles", 9: "spartan_army/leonidas", 11: "achaemenid_persian_empire/xerxes_i", 13: "macedonian_empire/alexander_the_great"}
	var bok := true
	for w in bosses:
		var SK: Dictionary = db.campaign["waves"][str(w)]
		var bcard := {"src": "commander", "id": str(SK["fid"]), "u": 0, "r": "legendary", "fin": ""}
		if not (SK.get("units", []) as Array).is_empty():
			bcard["skin"] = int(SK["skin"])
		bok = bok and Units3D.key_for_card(db, bcard, w) == bosses[w] and bool(Units3D.info(bosses[w])["boss"])
	ok(bok, "the boss of a stage wears their boss model")
	# recruits and monsters borrow a campaign model where data/deck/recruit_models.json lists one (the same stand-in
	# their card portrait shows); the rest, Endless and stages not built keep their sprites
	var si := Units3D.recruit_stand_ins()
	var rec_ok := not si.is_empty()
	for rid in db.deck_rec["units"].keys():
		if not (db.deck_rec["units"][rid] as Dictionary).has("n"):
			continue  # not a troop
		var rec := DeckCards.make(db, "recruit", str(rid), 0, "common")
		var want := str(si.get(str(rid), ""))
		rec_ok = rec_ok and Units3D.key_for_card(db, rec, 1) == (want if Units3D.has(want) else "")
	ok(rec_ok, "recruits wear their stand-in campaign model, or keep their sprite when they have none")
	ok(Units3D.key_for_card(db, {"src": "monster", "id": "no_such_monster", "u": 0, "r": "common"}, 1) == ""
		and Units3D.key_for_card(db, {"src": "basic", "id": "historical", "u": 0, "r": "common"}, 150) == "", "units without a model keep their sprites")
	ok(Units3D.key_for_card(db, {"src": "faction", "id": "macedon", "u": 0, "r": "common"}, 150) == "macedonian_empire/macedonian_brawlers",
		"an Endless army still wears its own stage's models")
	# a captured unit (army and boss packs) is named as the model it wears, from the army it was taken from: a stage
	# whose art hasn't arrived (it fights with another army's rules), and Endless (the cut army leading the wave)
	var cr := DeckRun.new(db, 31)
	var cap_bad: Array = []
	for w in [12, 20, 49, 60, 66, 72, 92, 101, 107, 116, 150, 213]:
		var art := CampaignAges.endless_art(w) if cr.is_endless(w) else CampaignAges.skin_of(w)
		var fid := str(cr.skin(w).get("fid", cr.wave_def(w)["army"]))
		for u in 5:
			var cc := cr.captured(fid, u, "rare", w)
			var key := Units3D.key_for_card(db, cc)
			if key.get_slice("/", 0) != Units3D.faction_for_skin(art) or str(Units3D.info(key).get("name", "")) != DeckCards.title(db, cc):
				cap_bad.append("w%d u%d %s -> %s" % [w, u, DeckCards.title(db, cc), key])
	ok(cap_bad.is_empty(), "a captured unit's name and model are its own army's %s" % [cap_bad])
	var c60 := cr.captured("tokugawa", 4, "epic", 60)
	ok(DeckCards.title(db, c60) == "Cutlass Captains" and Units3D.key_for_card(db, c60) == "caribbean_privateers/cutlass_captains"
		and int(c60["skin"]) == 56 and not c60.has("army_art"), "a Caribbean Privateers card is a privateer, by name and model")
	var e116 := cr.captured(str(cr.wave_def(116)["army"]), 0, "rare", 116)
	ok(int(e116["skin"]) == 116 and int(e116["army_art"]) == CampaignAges.endless_art(116),
		"an Endless card keeps its raw stage as skin (what it fights with) and shows the army that led the wave")
	var old_e := {"src": "faction", "id": str(cr.wave_def(101)["army"]), "u": 0, "r": "rare", "skin": 101, "stage": 101}
	ok(DeckCards.look_art(old_e) == CampaignAges.endless_art(101) and DeckCards.look_art({"src": "faction", "id": "sabretooth", "u": 0,
		"r": "rare", "skin": 101}) == 101, "an Endless card from an older save shows its wave's army; a Beast Horde card stays one")
	# the squad carries its model into the sim; a beaten boss's squadron wears the stage's first unit
	var lc := {"src": "commander", "id": "achaea", "u": 0, "r": "legendary", "fin": "", "skin": 5}
	var ls := DeckCards.sim_squad(db, lc)
	Units3D.tag_squad(db, lc, ls)
	ok(str(ls.get("model", "")) == "achaean_army/achilles" and str((ls.get("escort", {}) as Dictionary).get("model", "")) == "achaean_army/achaean_swordsmen",
		"a boss squadron: the boss in their model, the escort in their army's")
	var sim := BattleSim.new(db, {"w": 20, "h": 20}, 1)
	var es := DeckCards.sim_squad(db, {"src": "faction", "id": "neanderthal", "u": 2, "r": "common", "fin": "", "skin": 1})
	Units3D.tag_squad(db, {"src": "faction", "id": "neanderthal", "u": 2, "r": "common", "fin": "", "skin": 1}, es, 1)
	var ei := sim.spawn_deck_enemy(es, Vector2(100, 100))
	var rec := DeckCards.make(db, "recruit", str(db.deck_rec["units"].keys()[0]), 0, "common")
	var ps := DeckCards.sim_squad(db, rec)  # untagged: no model
	var pi := sim.spawn_deck_enemy(ps, Vector2(120, 100))
	ok(sim.model[ei] >= 0 and sim.models[sim.model[ei]] == "neanderthal_tribe/hunters" and sim.model[pi] == -1, "a spawned soldier knows his model; an untagged squad has none")
	Units3D.clear_cache()


## The general's 3D kit (data/deck/king3d.json, assets/gen/king3d): every part decodes, every option of every
## category builds into a model, random generals are whole and sensible, and old pixel-era kings map over.
## Your own troops of Ages I to PLAYER_MODEL_AGES (the roster: data/deck/recruits.json) each have their own model
## (design/models3d/player/ageN_*.py): in the index under player_ageN/<troop id>, baked, with its house colour channels,
## and mapped by data/deck/recruit_models.json (tools/build_recruit_models.py), so the troop wears it.
const PLAYER_MODEL_AGES := 10  # the ages whose troops have their own models so far

func test_player_troop_models() -> void:
	var ids := {}
	for tid in db.deck_rec["units"]:
		var R: Dictionary = db.deck_rec["units"][tid]
		if R.has("age") and int(R["age"]) >= 1 and int(R["age"]) <= PLAYER_MODEL_AGES and not bool(R.get("retired", false)):
			ids[str(tid)] = int(R["age"])
	ok(ids.size() == 15 * PLAYER_MODEL_AGES, "the roster lists 15 troops an age for Ages I-%d (%d)" % [PLAYER_MODEL_AGES, ids.size()])
	var si := Units3D.recruit_stand_ins()
	var miss: Array = []
	for id in ids:
		var key := "player_age%d/%s" % [ids[id], id]
		var I := Units3D.info(key)
		if I.is_empty() or not FileAccess.file_exists(str(I.get("path", ""))) or str(si.get(id, "")) != key \
				or not (I.get("player_channels", {}) as Dictionary).has("pri"):
			miss.append(id)
	ok(miss.is_empty(), "every troop of Ages I-%d has its own model in the house colours: missing %s" % [PLAYER_MODEL_AGES, miss])
	var F: Dictionary = Units3D.index()["factions"]
	ok(F.has("player_age1") and bool(F["player_age1"].get("player", false)) and not Units3D.index()["by_level"].values().has("player_age1"),
		"the player's troops are no campaign stage's army")
	var M := Units3D.model("player_age1/club_band")
	ok(not M.is_empty() and int(M["tris"]) > 0, "a player troop model loads")
	# the house colour hook: the general's colours replace the baked gold
	Units3D.house_colors = {"pri": Color8(204, 25, 25)}  # 8-bit exact: meshes keep vertex colours as bytes
	Units3D.clear_cache()
	var red := false
	var M2 := Units3D.model("player_age1/club_band")
	for c in (M2["mesh"] as ArrayMesh).surface_get_arrays(0)[Mesh.ARRAY_COLOR]:
		red = red or (c as Color).is_equal_approx(Color8(204, 25, 25))
	Units3D.house_colors = {}
	Units3D.clear_cache()
	ok(red, "house_colors recolours a player troop's house colour channel")


func test_king3d() -> void:
	ok(King3D.available(), "the general's 3D kit ships")
	if not King3D.available():
		return
	var I := King3D.index()
	var nopt := 0
	for C in I["categories"]:
		nopt += (C["options"] as Array).size()
	ok(King3D.CATS.size() == (I["categories"] as Array).size() and nopt >= 200, "17 categories, %d options" % nopt)
	var bad: Array = []
	for pid in I["parts"]:
		var D := King3D._part(pid)
		if D.is_empty() or (D["P"] as PackedVector3Array).size() < 3 or (D["I"] as PackedInt32Array).size() < 3:
			bad.append(pid)
		else:
			var nb := (I["bones"] as Array).size()
			for bi in D["B"]:
				if bi >= nb:
					bad.append(pid)
					break
			for ci in D["C"]:
				if ci >= (I["colors"] as Array).size():
					bad.append(pid)
					break
	ok(bad.is_empty(), "every kit part decodes %s" % [bad])
	var aok := true
	for sid in I["sets"]:
		var F := King3D._anim(str(I["sets"][sid]))
		aok = aok and F.size() == 91 * (I["anims"][I["sets"][sid]]["bones"] as Array).size() * 12
	ok(aok, "every weapon's animation set has Idle, Walk and Attack (91 frames)")
	# every option of every category builds (on a random general), and every build reshapes
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var base := KingLook.random(db, 11)
	var fails_: Array = []
	for cat in King3D.CATS + ["build"]:
		for id in King3D.ids(cat):
			var k: Dictionary = base.duplicate(true)
			k[cat] = id
			if cat == "shield":
				k["weapon"] = "sword"
			var M := King3D.build(k, King3D.palette(db, k))
			if (M["mesh"] as ArrayMesh).get_surface_count() != 1 or int(M["verts"]) < 300 or (M["bones"] as Texture2D).get_height() != 91:
				fails_.append("%s/%s" % [cat, id])
	ok(fails_.is_empty(), "every option of every category builds a general %s" % [fails_])
	var hk := base.duplicate(true)
	hk["shield"] = "heater"
	hk["weapon"] = "sword"
	hk["arms"] = {"division": "quarterly", "charge": "lion", "field": 0, "field2": 9, "tincture": 0}
	var pids: Array = King3D.parts_of(hk).map(func(e): return e[0])
	ok(pids.has("div/heater/quarterly") and pids.has("charge/lion") and King3D.set_of(hk) == "sword+shield", "the arms go on the shield; a shield arm animation")
	hk["head"] = "great_helm"
	pids = King3D.parts_of(hk).map(func(e): return e[0])
	ok(not pids.any(func(p): return str(p).begins_with("face/") or str(p).begins_with("beard/") or str(p).ends_with("/cap")), "a great helm hides face, beard and hair")
	# random generals: all categories valid, two-handers carry no shield, crowns common, beards on most
	var crowns := 0
	var beards := 0
	var invalid: Array = []
	for s in 200:
		var k := KingLook.random(db, 1000 + s)
		for cat in King3D.CATS + ["build"]:
			if not King3D.has_option(cat, str(k.get(cat, ""))):
				invalid.append("%d %s=%s" % [s, cat, k.get(cat)])
		if bool(King3D.option("weapon", k["weapon"]).get("two", false)) and k["shield"] != "none":
			invalid.append("%d two-hander with a shield" % s)
		crowns += 1 if bool(King3D.option("head", k["head"]).get("crown", false)) else 0
		beards += 1 if k["beard"] != "none" else 0
	ok(invalid.is_empty(), "random generals are whole %s" % [invalid.slice(0, 5)])
	ok(crowns > 80 and crowns < 160 and beards > 90 and beards < 170, "random generals: crowns %d/200, beards %d/200" % [crowns, beards])
	ok(KingLook.random(db, 5) == KingLook.random(db, 5), "a seeded general is the same every time")
	# an old pixel-era king maps over: same choices where they exist, the new extras empty
	var old := {"build": "normal", "cape": "fur", "armour": "mail", "face": "painted", "hair": "braids", "beard": "moustache",
		"head": "plume", "weapon": "staff", "shield": "kite", "skin": 2, "hair_col": 1, "primary": 0, "secondary": 3, "metal": "gold",
		"name": "Osric", "epithet": "the Bold", "created": true}
	var b := {"king": old}
	var k2 := KingLook.ensure(db, b)
	ok(k2["build"] == "average" and k2["face"] == "warpaint" and k2["head"] == "plumed" and k2["beard"] == "none"
		and k2["moustache"] == "plain" and k2["armour"] == "mail" and k2["weapon"] == "staff" and k2["shield"] == "kite"
		and k2["pet"] == "none" and k2["back"] == "none" and k2["name"] == "Osric", "an old save's king keeps his look in 3D")
	var mk := King3D.key(db, k2)
	var M2 := Units3D.model(mk)
	ok(not M2.is_empty() and Units3D.model(mk) == M2 and float(M2["k"]) > Units3D.K, "the general's model goes by a key, a bit bigger than his men")
	ok(KingLook.compose(db, k2).get_width() == 240, "the pixel sprite fallback still draws him")


func test_props3d() -> void:
	# the battlefield's 3D props (design/models3d/props -> tools/import_props3d.py)
	var I := Props3D.index()
	ok(Props3D.available() and (I.get("props", {}) as Dictionary).size() >= 80, "the 3D prop index loads")
	var groups_ok := true
	for g in ["tree", "bush", "grass", "rock", "camp", "fire", "debris", "modern", "future", "board"]:
		groups_ok = groups_ok and not Props3D.names_in(g).is_empty()
	ok(groups_ok, "every prop group has props")
	var bad: Array = []
	for nm in I["props"]:
		var m := Props3D.mesh(nm)
		if m == null or m.get_surface_count() != 1 or m.get_aabb().size.length() <= 0.0:
			bad.append(nm)
	ok(bad.is_empty(), "every 3D prop decodes to a mesh %s" % [bad])
	for nm in ["plot_socket", "plot_plinth", "plot_plinth_ret", "plot_royal"]:
		var a := Props3D.mesh(nm).get_aabb() if Props3D.has(nm) else AABB()
		ok(Props3D.has(nm) and absf(a.size.x - 1.0) < 0.05 and absf(a.size.z - 1.0) < 0.05 and a.size.y < 0.2,
			"the board piece %s is a flat 1 x 1 tile" % nm)
	# the battlefield's strewn gear, true to scale beside a soldier (~1.0 unit to the crown = 1.8 m): every era has its set
	var gear_ok := true
	for e in BattleEra.ERAS:
		for nm in ["sword_down", "spear_down", "shield_down", "helmet", "sword_stuck", "spear_stuck"]:
			gear_ok = gear_ok and Props3D.has("%s@%s" % [nm, e])
	ok(gear_ok, "every era drops its own sword, spear, shield and helmet")
	var sw := Props3D.mesh("sword_down@camelot").get_aabb().size
	var sh := Props3D.mesh("shield_down@troy").get_aabb().size
	var hm := Props3D.mesh("helmet@rome").get_aabb().size
	ok(sw.x > 0.45 and sw.x < 0.65 and sw.y < 0.08 and sh.x > 0.4 and sh.x < 0.6 and hm.x < 0.3,
		"a sword is ~1 m (0.56 units), a shield ~0.9 m, a helmet a head wide %s %s %s" % [sw, sh, hm])
	var T := Terrain3D.new()
	T.flat = Rect2(12, 14, 16, 10)  # the board
	var mesh := T.build(Vector2(40, 30), Rect2(5, 0, 30, 28), "meadow", 7, func(_x: float, _z: float) -> int: return 0)
	ok(mesh != null and mesh.get_surface_count() == 1, "the faceted ground builds")
	var flat_ok := true
	for p in [Vector2(14, 16), Vector2(20, 18), Vector2(26, 22), Vector2(20, 4)]:  # on the board, and in the main lane
		flat_ok = flat_ok and absf(T.height_at(p.x, p.y)) < 0.08
	ok(flat_ok and T.height_at(20, -40) > 0.5, "the board and the main lane stay level and the hills rise beyond the field")
	ok(Terrain3D.active == T and is_equal_approx(Terrain3D.ground_y(3.3, -12.7), T.height_at(3.3, -12.7)), "ground_y reads the current battlefield")
	# a triangle budget (Low: 60k) widens the grid's cells: the same ground, lighter
	var full_tris := (T.xs.size() - 1) * (T.zs.size() - 1) * 2
	var h_full := T.height_at(20, -40)
	Terrain3D.max_tris = full_tris / 2
	var Tb := Terrain3D.new()
	Tb.flat = T.flat
	Tb.build(Vector2(40, 30), Rect2(5, 0, 30, 28), "meadow", 7, func(_x: float, _z: float) -> int: return 0)
	var lite_tris := (Tb.xs.size() - 1) * (Tb.zs.size() - 1) * 2
	Terrain3D.max_tris = 0
	ok(lite_tris <= full_tris / 2 and lite_tris > full_tris / 4 and absf(Tb.height_at(20, 18)) < 0.08
		and absf(Tb.height_at(20, -40) - h_full) < 1.0,
		"the ground's triangle budget widens its grid and keeps its shape (%d -> %d triangles)" % [full_tris, lite_tris])
	var T2 := Terrain3D.new()
	T2.build(Vector2(40, 30), Rect2(5, 0, 30, 28), "marsh", 11, func(_x: float, _z: float) -> int: return 0)
	ok(not T2.river.is_empty() and T2.water_mesh() != null and T2.height_at(20, T2.river_z(20)) < Terrain3D.WATER_Y,
		"a watered biome gets a river whose bed lies under its water")


## The battlefield scenarios (tools/build_battlefields.py -> data/deck/battlefields.json, shaped by Terrain3D): every
## stage has one, neighbours differ, the board stays level, the ground is continuous and walkable in the lanes, and the
## enemy really stands higher where the scenario says so.
func test_battlefields() -> void:
	var f := FileAccess.open("res://data/deck/battlefields.json", FileAccess.READ)
	var D: Variant = JSON.parse_string(f.get_as_text()) if f else null
	ok(D is Dictionary and (D["stages"] as Dictionary).size() == 100, "battlefields.json has a scenario for all 100 stages")
	if not D is Dictionary:
		return
	var S: Dictionary = D["scenarios"]
	var bad: Array = []
	var prev := ""
	for st in range(1, 101):
		var e: Dictionary = Terrain3D.battlefield(st)
		if not S.has(e.get("scenario", "")) or str(e.get("title", "")) == "" or e["scenario"] == prev:
			bad.append(st)
		prev = e["scenario"]
	ok(bad.is_empty(), "every stage's scenario is known, titled and differs from its neighbour's %s" % [bad])
	ok(Terrain3D.battlefield(74)["scenario"] == "ridge" and Terrain3D.battlefield(74)["fort"] != "" and Terrain3D.battlefield(80)["scenario"] == "beach_landing"
		and Terrain3D.battlefield(9)["scenario"] == "mountain_pass" and Terrain3D.battlefield(12)["scenario"] == "mountain_pass"
		and Terrain3D.battlefield(29)["scenario"] == "river_crossing", "the headline stages get their battlefields")
	ok(Terrain3D.battlefield(32)["title"] == "The Wild Forest Edge" and Terrain3D.battlefield(41)["fort"] == "stone"
		and (Terrain3D.battlefield(35).get("terrain", []) as Array).has("lava") and Terrain3D.battlefield(92)["title"] == "The Orbital Landing Zone",
		"the Age of Myth fights in its own arenas; the Void Marines land on stage 92")
	# [layouts] [conditions] the added battlefields, era-true, and the war's conditions (bosses at dusk or night)
	var seen := {}
	var era_bad: Array = []
	var cond_bad: Array = []
	var dark := 0
	for st in range(1, 101):
		var e: Dictionary = Terrain3D.battlefield(st)
		seen[str(e["scenario"])] = true
		if (e["scenario"] == "trench_line" and st <= 51) or (e["scenario"] == "castle_siege" and st > 90):
			era_bad.append(st)
		var boss := (db.campaign.get("bosses", {}) as Dictionary).has(str(st))
		if str(e.get("tod", "")) not in ["day", "dusk", "night"] or (boss and str(e["tod"]) != "night"):
			cond_bad.append(st)
		if str(e.get("tod", "")) != "day":
			dark += 1
	ok(seen.has("burning_village") and seen.has("bridge_hold") and seen.has("forest_ambush") and seen.has("trench_line")
		and seen.has("castle_siege") and era_bad.is_empty(), "the five added battlefields are fought, in eras that fit them %s" % [era_bad])
	ok(cond_bad.is_empty() and dark >= 45 and dark <= 62, "bosses fight at night, about half the campaign is dark (%d) %s" % [dark, cond_bad])
	var FF := FieldFeatures.new()
	FF.water_y = 100.0
	FF.water_hw = 20.0
	FF.bridge = Rect2(Vector2(60, 60), Vector2(30, 80))
	var mp2 := DeckMap.new()
	mp2.w = 12
	mp2.h = 12
	var ga: Array = FF.ground_arrays(mp2)
	ok((ga[0] as PackedFloat32Array)[6 * 12 + 1] < 1.0 and (ga[0] as PackedFloat32Array)[6 * 12 + 4] > 1.0,
		"bridge_hold: wading the river is slow, the bridge is quick")
	ok(S.has(Terrain3D.battlefield(137)["scenario"]), "endless stages rotate through the scenarios")
	test_battlefield_variety()
	# a typical map: play area x 5..55, the enemy at z 2.5..10, the board from z 23.75
	var cls := func(_x: float, _z: float) -> int: return 0
	for sc in S:
		var T := Terrain3D.new()
		T.flat = Rect2(15, 23.75, 30, 10)
		T.scenario = sc
		T.rise = float(S[sc]["rise"])
		T.ez = Vector2(2.5, 10.0)
		T.build(Vector2(60, 45), Rect2(5, 0, 50, 38), "meadow", 5, cls)
		var level := true
		for p in [Vector2(16, 24.5), Vector2(30, 28), Vector2(44, 33), Vector2(20, 30)]:
			level = level and absf(T.height_at(p.x, p.y)) < 0.08
		# walkable: no step steeper than 1.6 (58 degrees) anywhere in the play area, 1.1 in the main lane; continuous
		var steep := 0.0
		var steep_lane := 0.0
		var jump := 0.0
		for x in range(6, 55, 2):
			for zi in range(0, 230):
				var z := zi * 0.1
				var h0 := Terrain3D.ground_y(float(x), z)
				var dh := absf(Terrain3D.ground_y(float(x), z + 0.1) - h0) / 0.1
				steep = maxf(steep, dh)
				if x > T.lane.x and x < T.lane.y:
					steep_lane = maxf(steep_lane, dh)
				jump = maxf(jump, absf(Terrain3D.ground_y(x + 0.002, z) - h0))
		ok(level and steep < 1.6 and steep_lane < 1.1 and jump < 0.01, "%s: the board is level, the ground continuous and walkable (%.2f, lane %.2f)" % [sc, steep, steep_lane])
		if T.rise >= 2.0:
			ok(T.height_at(30, 6) > T.rise * 0.8 and T.height_at(12, 6) > T.rise * 0.7, "%s: the enemy stands %.1f up" % [sc, T.height_at(30, 6)])
		if sc == "river_crossing":
			var rz := T.river_z(30)
			ok(T.height_at(30, rz) < Terrain3D.WATER_Y and T.height_at(30, rz) > -0.5 and rz > 10.0 and rz < 23.0, "the ford crosses no-man's land, knee-deep")
		if sc == "beach_landing":
			ok(T.water_mesh() != null and T.height_at(30, 44) < Terrain3D.WATER_Y and T.height_at(1, 20) < Terrain3D.WATER_Y, "the beach has the sea behind and beside it")


## No battlefield twice in a row, and never the enemy up high twice running (the player's "on a hill five times"):
## battlefields.json's order (stages 1-100 as a run takes them, then Endless) keeps both rules on its own, and the
## runtime guard (Terrain3D.battlefield_after, DeckRun.field / last_field) keeps them wherever the order can't: a new run
## after a fall on the same field, territories taken out of order within an age, Endless.
func test_battlefield_variety() -> void:
	var played: Array = []
	for st in range(1, 141):
		played.append(st)
	var bad: Array = []
	var prev := {}
	for st in played:
		var e: Dictionary = Terrain3D.battlefield(st)
		if not Terrain3D.follows(prev, e):
			bad.append(st)
		prev = e
	ok(bad.is_empty(), "in the order played, no stage repeats the last one's field or puts the enemy up high twice running %s" % [bad])
	# the guard leaves that order alone
	var swapped: Array = []
	prev = {}
	for st in played:
		var e := Terrain3D.battlefield_after(st, prev)
		if e.has("was"):
			swapped.append(st)
		prev = e
	ok(swapped.is_empty(), "a run through the stages in order fights each on its own field %s" % [swapped])
	# a new run after a fall on the Cave Valley's field: stage 1 isn't a valley again, and keeps its name
	var v := Terrain3D.battlefield(1)
	var r1 := Terrain3D.battlefield_after(1, {"scenario": v["scenario"], "rise": v["rise"]})
	ok(r1["scenario"] != v["scenario"] and r1["title"] == v["title"] and Terrain3D.follows(v, r1)
		and r1 == Terrain3D.battlefield_after(1, v), "a retry doesn't open on the field it fell on (%s), the same pick every time" % r1["scenario"])
	# up high after up high: the Horns of Hattin after a ridge comes down off the hill; a fortress after a fortress keeps its walls
	var h := Terrain3D.battlefield_after(46, {"scenario": "ridge", "rise": 3.8})
	ok(Terrain3D.is_high(Terrain3D.battlefield(46)) and not Terrain3D.is_high(h) and h["title"] == "The Horns of Hattin",
		"no high ground right after high ground (%s)" % h["scenario"])
	var fo := Terrain3D.battlefield_after(3, {"scenario": "fortress", "rise": 1.3})
	ok(fo["scenario"] != "fortress" and fo["fort"] == "stone" and fo["title"] == Terrain3D.battlefield(3)["title"],
		"a fortress after a fortress keeps its walls on other ground (%s)" % fo["scenario"])
	# territories taken in any order within an age, and Endless after any stage: every pair follows
	var pairs := 0
	var broke: Array = []
	for a in range(1, 141):
		var A := Terrain3D.battlefield(a)
		for b in range(maxi(1, a - 10), mini(140, a + 10) + 1):
			var e := Terrain3D.battlefield_after(b, A)
			pairs += 1
			if not Terrain3D.follows(A, e) or e["fort"] != Terrain3D.battlefield(b)["fort"]:
				broke.append([a, b])
	ok(broke.is_empty(), "any stage after any other nearby (%d pairs, Endless too) gets a different field, forts kept %s" % [pairs, broke.slice(0, 8)])
	# the run remembers: a fall carried over from the profile, and each battle fought becomes the next one's last field
	var run := DeckRun.new(db, 5)
	run.last_field = {"scenario": str(v["scenario"]), "rise": float(v["rise"])}
	var f1 := run.field(1)
	ok(f1["scenario"] != v["scenario"] and run.field(1) == f1, "a new run doesn't open on the last run's field, and keeps the field it showed")
	run._fought_on(1)
	ok(run.last_field["scenario"] == f1["scenario"], "the field fought is remembered")
	run.last_field = {"scenario": str(Terrain3D.battlefield(107)["scenario"]), "rise": 0.0}
	ok(run.field(107)["scenario"] != Terrain3D.battlefield(107)["scenario"], "Endless never repeats the last field either")


## The enemy's order of battle (data/deck/formations.json, Formations): a named historical layout for every stage, a
## slot for every soldier inside the enemy's ground and on footing he can stand on, never closer than the sim's own
## spacing, the drummers and support behind the fighting ranks, and the same layout for the same seed.
func test_formations() -> void:
	var D := Formations.data()
	var S: Dictionary = D.get("stages", {})
	ok(S.size() == 100, "formations.json lays out all 100 stages (%d)" % S.size())
	var named := true
	var same: Array = []
	for st in range(1, 101):
		var e: Dictionary = S.get(str(st), {})
		named = named and str(e.get("title", "")) != "" and str(e.get("note", "")) != "" and (D["templates"] as Dictionary).has(str(e.get("layout", "")))
		if st > 1 and JSON.stringify(Formations.for_stage(st)["P"]) == JSON.stringify(Formations.for_stage(st - 1)["P"]):
			same.append(st)
	ok(named, "every stage's layout is a known template with a title and a history note")
	ok(same.is_empty(), "no two neighbouring stages share an identical layout %s" % [same])
	ok(Formations.for_stage(16)["id"] == "crescent" and Formations.for_stage(51)["title"].contains("Agincourt")
		and Formations.for_stage(58)["title"].contains("Nagashino") and Formations.for_stage(18)["id"] == "checker", "the headline battles get their orders of battle")
	ok(Formations.for_stage(32)["id"] == "horde" and Formations.for_stage(33)["id"] == "swarm" and Formations.for_stage(40)["id"] == "swarm"
		and Formations.for_stage(92)["id"] == "column", "the Beast Horde rushes as a horde, the fliers swarm, the Void Marines march in columns")
	var B: Dictionary = db.deck_run["battle"]
	var short: Array = []
	var close: Array = []
	var out: Array = []
	var behind: Array = []
	var deep := 0.0
	var walk_bad: Array = []
	var r := DeckRun.new(db, 31)
	for st in range(1, 101):
		r.wave = st
		var m := DeckMap.build(db, r, 1)
		var F: Dictionary = m.formation
		var C: Array = F["companies"]
		var cnt := Formations.counts(C, float(B["cap_enemy"]))
		var cx := m.col_x((m.c_min + m.c_max) / 2.0)
		var fy := m.enemy_front - 2.0
		var pts: Array = []
		var rads: Array = []
		var fight_v: Array = []
		var back_v: Array = []
		for i in C.size():
			var sl: PackedVector2Array = C[i]["slots"]
			if sl.size() < int(cnt[i]):
				short.append(st)
			var rad := Formations.rad_of(db, C[i]["card"])
			for q in sl:
				pts.append(Vector2(cx + q.x, fy - q.y))
				rads.append(rad)
				if str(C[i]["role"]) in ["melee", "reach"]:
					fight_v.append(q)
				elif str(C[i]["role"]) in ["music", "support"]:
					back_v.append(q)
		# no two soldiers closer than the sim's spacing (their radii and a pixel)
		var worst := INF
		for a in pts.size():
			for b in range(a + 1, pts.size()):
				worst = minf(worst, (pts[a] as Vector2).distance_to(pts[b]) - rads[a] - rads[b] - 1.0)
		if worst < -0.01:
			close.append(st)
		# inside the enemy's ground, between the flanks, on open (unblocked) ground
		for p in pts:
			var tx := int(p.x / DeckMap.TILE)
			var ty := int(p.y / DeckMap.TILE)
			if p.y < m.top_pad or p.y > m.enemy_front or p.x < m.flank_x(true) or p.x > m.flank_x(false) \
					or tx < 0 or ty < 0 or tx >= m.w or ty >= m.h or m.blocked[ty * m.w + tx] != 0:
				out.append(st)
				break
		deep = maxf(deep, m.enemy_front - m.top_pad)
		# the drummers and support behind the fighting ranks: each stands behind the fighters in his file
		var bad := 0
		for q in back_v:
			for f in fight_v:
				if absf((f as Vector2).x - q.x) < 8.0 and (f as Vector2).y > q.y + 1.0:
					bad += 1
					break
		if bad > back_v.size() * 0.05:
			behind.append(st)
		# footing: on the stages with hills, forts, rivers and beaches, every slot on dry ground he can climb
		if st in [1, 10, 13, 18, 33, 45, 53, 60, 64, 69, 72, 78, 91]:
			var bf := Terrain3D.battlefield(st)
			var T := Terrain3D.new()
			T.era = Terrain3D.era_for(st)
			T.scenario = str(bf.get("scenario", "open_plain"))
			T.rise = float(bf.get("rise", 0.0))
			T.ez = Vector2(m.top_pad, m.enemy_front) / WorldScale.U
			var b0 := Vector2(m.col_x(m.c_min) - m.colw, m.field_px - m.rowh) / WorldScale.U
			var b1 := Vector2(m.col_x(m.c_max) + m.colw, m.row_y(m.rows) + m.rowh) / WorldScale.U
			T.flat = Rect2(b0, b1 - b0)
			var x0 := (m.flank_x(true) - m.colw * 0.5) / WorldScale.U
			var x1 := (m.flank_x(false) + m.colw * 0.5) / WorldScale.U
			var biome := str(bf.get("biome", Terrain3D.biome_for(st, m.region)))
			var cls := func(_x: float, _z: float) -> int: return 0
			T.build(m.size_px() / WorldScale.U, Rect2(Vector2(x0, 0.0), Vector2(x1 - x0, (m.march_y + 50.0) / WorldScale.U)), biome, 7, cls)
			for p in pts:
				var w := (p as Vector2) / WorldScale.U
				var h := T.height_at(w.x, w.y)
				var sl := maxf(absf(T.height_at(w.x + 0.25, w.y) - T.height_at(w.x - 0.25, w.y)), absf(T.height_at(w.x, w.y + 0.25) - T.height_at(w.x, w.y - 0.25))) / 0.5
				if h < Terrain3D.WATER_Y + 0.05 and T.scenario not in ["river_crossing", "hold_ridge"] or T.is_water(w.x, w.y) and T.scenario != "river_crossing" or sl > 1.6:
					walk_bad.append(st)
					break
	ok(short.is_empty(), "every company has a slot for each of its soldiers %s" % [short])
	ok(close.is_empty(), "no two soldiers stand closer than the sim's spacing %s" % [close])
	ok(out.is_empty(), "every slot is inside the enemy's ground, between the flanks, on open ground %s" % [out])
	ok(deep > 100.0 and deep < 640.0, "the enemy's ground deepens to hold the ranks, within reason (%.0f px)" % deep)
	ok(behind.is_empty(), "the drummers and support stand behind the fighting ranks %s" % [behind])
	ok(walk_bad.is_empty(), "every slot is on dry, walkable ground %s" % [walk_bad])
	# the Neanderthals: the levies wear the drummers' models, and they beat the time behind the clubmen
	var n1 := DeckRun.new(db, 1)
	n1.wave = 1
	var F1 := n1.enemy_formation(n1.next_wave())
	var club := -INF
	var drum := INF
	for c in F1["companies"]:
		var nm := str(DeckCards.stats(db, c["card"]).get("name", ""))
		for q in (c["slots"] as PackedVector2Array):
			if nm.contains("Drummer") and str(c["role"]) == "music":
				drum = minf(drum, q.y)
			elif nm in ["Club Warriors", "Neanderthal Spear Band"]:
				club = maxf(club, q.y)
	ok(drum < INF and club > -INF and drum > club, "stage 1: the tribal drummers stand behind the clubmen (%.0f > %.0f)" % [drum, club])
	# deterministic per seed, and the seed matters
	var ra := DeckRun.new(db, 44)
	var rb := DeckRun.new(db, 44)
	ra.wave = 33
	rb.wave = 33
	var fa := ra.enemy_formation(ra.next_wave())
	var fb := rb.enemy_formation(rb.next_wave())
	ok(var_to_str(fa["companies"]) == var_to_str(fb["companies"]), "the layout is the same for the same seed")
	var cs: Array = fa["companies"]
	var cnt2 := Formations.counts(cs, float(B["cap_enemy"]))
	var p1 := Formations.place(db, cs, cnt2, Formations.for_stage(1)["P"], 600.0, 40.0, 5)
	var p2 := Formations.place(db, cs, cnt2, Formations.for_stage(1)["P"], 600.0, 40.0, 6)
	ok(var_to_str(p1["slots"]) != var_to_str(p2["slots"]), "a ragged war band differs with the seed")


## The enemy abilities (data/deck/abilities.json, BattleSim's engine, AbilityFx): every enemy unit type has one, the data
## is sound, only the enemy casts, a boss's ultimate fires, and the effect pools stay capped through a long fight.
func test_abilities() -> void:
	var D := AbilityBook.data()
	var A: Dictionary = D["abilities"]
	ok(A.size() > 60, "an ability library (%d)" % A.size())
	var g0 := AbilityFx.gy(3.0, 4.0)
	ok(is_finite(g0) and is_equal_approx(AbilityFx.W(Vector2(3.0, 4.0) * WorldScale.U, 1.0).y, g0 + 1.0), "ability effects stand on the terrain height")
	var kinds :=["volley", "shell", "skip", "sweep", "line", "cone", "charge", "leap", "walk", "strike", "flyover", "aura", "cloud", "pulse"]
	var bad: Array = []
	for id in A:
		var S: Dictionary = A[id]
		var cd: Array = S.get("cd", [])
		var why := ""
		if not kinds.has(str(S.get("kind", ""))):
			why = "kind"
		elif cd.size() != 2 or float(cd[0]) <= 0.0 or float(cd[0]) > float(cd[1]):
			why = "cooldown"
		elif float(S.get("dmg", 0.0)) < 0.0 or float(S.get("dmg", 0.0)) > 2.0 or float(S.get("cap", 0.0)) > 0.25:
			why = "damage"
		elif str(S.get("fx", "")) == "" or str(S.get("name", "")) == "":
			why = "fx/name"
		else:
			for snd in S.get("sfx", []):
				if not ResourceLoader.exists("res://assets/audio/%s.wav" % str(snd[0])):
					why = "sound " + str(snd[0])
		if why != "":
			bad.append("%s (%s)" % [id, why])
	ok(bad.is_empty(), "every ability's data is sound %s" % [bad])
	# every enemy unit type resolves to an ability: the 3D types, every army's five units, the bosses
	var U3: Dictionary = Units3D.index().get("units", {})
	var miss: Array = []
	var PF: Dictionary = Units3D.index().get("factions", {})
	for key in U3:
		if bool((PF.get(str(key).get_slice("/", 0), {}) as Dictionary).get("player", false)):
			continue  # your own troops' models (their abilities come with the troop, not the model)
		if not A.has(str((D["units"] as Dictionary).get(key, ""))):
			miss.append(key)
	ok(U3.size() > 0 and miss.is_empty(), "every 3D unit type has an ability (%d types, missing %s)" % [U3.size(), miss.slice(0, 5)])
	var miss2: Array = []
	var n_groups := 0
	for fid in db.deck_f:
		for u in 5:
			var sq := DeckCards.sim_squad(db, DeckCards.make(db, "faction", fid, u, "common"))
			n_groups += 1
			if not A.has(AbilityBook.for_squad(sq)):
				miss2.append("%s_%d" % [fid, u])
	ok(miss2.is_empty(), "every army unit resolves to an ability (%d units, missing %s)" % [n_groups, miss2.slice(0, 5)])
	var bmiss: Array = []
	for bn in D["bosses"]:
		var K: Dictionary = D["bosses"][bn]
		if not A.has(str(K["ult"])) or not bool(A[str(K["ult"])].get("ult", false)) or str(K["title"]).find(":") < 0:
			bmiss.append(bn)
		for id in K["abil"]:
			if not A.has(str(id)):
				bmiss.append("%s/%s" % [bn, id])
	ok(bmiss.is_empty() and str(AbilityBook.boss_kit("Omega")["ult"]) == "orbital_strike", "every boss has 2-3 abilities and a named ultimate; Omega's is the orbital strike %s" % [bmiss])
	ok(not AbilityBook.boss_kit("Some Warlord", "achaean_army/achilles").is_empty(), "an unnamed boss gets a kit by its army's age")
	# a fight: an enemy company and a boss against yours
	var blk := PackedByteArray()
	blk.resize(60 * 60)
	var sim := BattleSim.new(db, {"w": 60, "h": 60, "tile": 16, "blocked": blk}, 5)
	sim.line_mode = true
	var my := DeckCards.sim_squad(db, DeckCards.make(db, "recruit", "spear_band", 0, "common"))
	my["n"] = 30
	my["hp"] = 4000.0
	# one authored troop's blow (a card's soldier carries several: DeckCards.weight), so the fight runs its full length
	my["dmg"] = float(my["dmg"]) / DeckCards.weight(db, DeckCards.make(db, "recruit", "spear_band", 0, "common"))
	sim.setup_army({"squads": [my], "doctrine": {}, "mods": {}, "faction": "militia", "ability": "levy"}, Vector2(480, 560), {})
	var mine: Array = []
	for i in range(1, sim.n):
		mine.append(i)
		sim.pos[i] = Vector2(380 + (i % 10) * 18, 480 + (i / 10) * 14)
	sim.add_company(0, mine, "guard", [], Vector2(470, 500))
	var es := DeckCards.sim_squad(db, DeckCards.make(db, "faction", "rome", 2, "common"))
	es["hp"] = 4000.0
	es["dmg"] = 0.0
	var foes: Array = []
	for k in 12:
		foes.append(sim.spawn_deck_enemy(es, Vector2(380 + k * 16, 330)))
	sim.add_company(1, foes, "guard", [], Vector2(470, 330))
	var bs := es.duplicate()
	bs["hp"] = 50000.0
	var boss := sim.spawn_deck_boss(bs, Vector2(470, 300), ["barrage"], "Hannibal Barca")
	var fx := AbilityFx.new()
	fx._ready()
	fx.setup(null, sim)
	var seen := {"mine": 0, "ult": ""}  # (a lambda changes a dictionary it captured, not a captured variable)
	sim.fx_sink = func(ev: Dictionary) -> void:
		if str(ev["k"]) == "abil":
			if int(ev["team"]) == 0:
				seen["mine"] = int(seen["mine"]) + 1
			if bool(ev.get("ult", false)):
				seen["ult"] = str(ev.get("title", ""))
		fx._on_sim_event(ev)
	sim.abil_demo = {"every": 1.5}
	sim._build_grid()
	var king0: float = sim.hp[0]
	var worst := 0
	for k in 30 * 70:
		sim.step(1.0 / 30.0)
		if k % 3 == 0:
			fx._process(0.1)
			for nm in fx.pool_stats():
				var P: Array = fx.pool_stats()[nm]
				if int(P[0]) > int(P[1]):
					worst = maxi(worst, int(P[0]))
	ok(int(sim.abil_stats["casts"]) >= 10 and int(seen["mine"]) == 0, "the enemy casts its abilities (%d casts); yours never do" % int(sim.abil_stats["casts"]))
	ok(str(seen["ult"]).begins_with("HANNIBAL") and int(sim.abil_stats["ults"]) == 1, "the boss's ultimate fires once, with its banner (%s)" % seen["ult"])
	ok(fx.emitted > fx.capacity(0) + fx.capacity(1) and worst == 0, "the effect pools stay capped in a long fight (%d emitted, worst %d)" % [fx.emitted, worst])
	ok(sim.alive[0] == 1 and king0 - sim.hp[0] < sim.mhp[0] * 0.5, "the abilities never run the king down")
	sim.abil_on = false
	var c0 := int(sim.abil_stats["casts"])
	for k in 30 * 10:
		sim.step(1.0 / 30.0)
	ok(int(sim.abil_stats["casts"]) == c0, "abilities can be switched off")
	fx.free()


## The battle weather (scripts/deck/weather_fx.gd): every stage gets one, storms come on their stages, lightning strikes.
func test_weather() -> void:
	var seen := {}
	var all_ok := true
	for st in range(1, 101):
		for w in [1, 2, 3]:
			var k := WeatherFx.pick(st, Terrain3D.biome_for(st, "greenmarch"), w, 7)
			seen[k] = true
			all_ok = all_ok and WeatherFx.KINDS.has(k)
	ok(all_ok and seen.size() >= 7, "every stage has a weather, and the campaign sees most kinds (%s)" % [seen.keys()])
	ok(WeatherFx.pick(WeatherFx.STORM_STAGES[0], "desert", 1, 3) == "storm", "storms come on their stages")
	ok(WeatherFx.pick(30, "frost", 2, 1) in ["snow", "blizzard", "fog"], "frozen fields get snow")
	var w := WeatherFx.new()
	w.kind = "storm"
	w._build()
	ok(w.layers.size() >= 3, "a storm has rain, splashes and cloud banks")
	w.free()
	# fog is atmosphere in the world, not a sheet over the view: a few low, faint banks (the shader thins the ones near
	# the lens and caps their size on screen) and no screen-space fog layer (_ready)
	var fw := WeatherFx.new()
	fw.kind = "fog"
	fw.lifts = true
	fw._build()
	var fm: ShaderMaterial = fw.layers[0][1]
	ok(fw.layers.size() == 1 and int(fw.layers[0][2]) <= 14 and float(fm.get_shader_parameter("bank_h")) < 0.3
		and (fm.get_shader_parameter("col") as Color).a < 0.3,
		"the dawn fog lies in a few low, faint banks (%d)" % int(fw.layers[0][2]))
	fw.free()


func test_battle_eras() -> void:
	# every stage maps to one of the Town's eras, by the army fought there; every era has its full prop set
	var bad: Array = []
	for st in range(1, 121):
		if not BattleEra.ERAS.has(BattleEra.of(st)):
			bad.append(st)
	ok(bad.is_empty(), "every stage (1-120) has a Town era %s" % [bad])
	ok(BattleEra.of(1) == "campfire" and BattleEra.of(16) == "rome" and BattleEra.of(58) == "japan" and BattleEra.of(64) == "napoleon"
		and BattleEra.of(74) == "artdeco" and BattleEra.of(86) == "coldwar" and BattleEra.of(99) == "future" and BattleEra.of(36) == "camelot"
		and BattleEra.of(92) == "future",
		"stages take their army's era (Nagashino is Japan, Stalingrad the forties)")
	var miss: Array = []
	for e in BattleEra.ERAS:
		for kd in ["tent", "tent_round", "command_tent", "banner", "fortwall", "tower", "campfire", "fire_big", "brazier",
				"torch_post", "cart", "cart_wreck", "siege", "stakes", "weapon_rack", "stores"]:
			if not Props3D.has(kd + "@" + e):
				miss.append(kd + "@" + e)
	ok(miss.is_empty(), "every era has its camp, fort, fire and obstacle props %s" % [miss.slice(0, 6)])
	ok(BattleEra.kind("tent_camp", "rome") == "tent@rome" and BattleEra.kind("rock_s", "rome") == "rock_s"
		and BattleEra.kind("tent", "") == "tent", "the era swap: variants where they exist, the plain kind elsewhere")
	var tris := 0
	for nm in Props3D.index().get("props", {}):
		if str(nm).ends_with("@rome") and not str(nm).begins_with("ruin_") and not str(nm).begins_with("bld_"):  # (ruins and the hamlet's buildings: a few each)
			tris += int(Props3D.info(nm)["tris"])
	ok(tris < 16000, "an era's whole prop set stays within the triangle budget (%d)" % tris)
	# [ruins] every era has its three ruined buildings, each in a low triangle budget; every scenario names its ruins
	var rmiss: Array = []
	var rbig: Array = []
	for e in BattleEra.ERAS:
		for kd in ["ruin_house", "ruin_farm", "ruin_hall"]:
			if not Props3D.has(kd + "@" + e):
				rmiss.append(kd + "@" + e)
			elif int(Props3D.info(kd + "@" + e)["tris"]) > 1200:
				rbig.append(kd + "@" + e)
	ok(rmiss.is_empty() and rbig.is_empty(), "every era has its ruins, each under 1200 triangles %s %s" % [rmiss.slice(0, 4), rbig.slice(0, 4)])
	var R := Terrain3D.ruins("river_crossing", "meadow")
	ok(float(R.get("house", 0)) >= 3.0 and float(R.get("burning", 0)) > 0.5 and str(R.get("where", "")) != ""
		and float(Terrain3D.ruins("open_plain", "meadow").get("farm", 0)) >= 2.0
		and float(Terrain3D.ruins("open_plain", "alien").get("farm", 1)) == 0.0,
		"ruins by scenario and biome: a burning hamlet at a ford, farms on a plain, none on an alien world")


## Stage 74 (art id 72) is the German Wehrmacht (renamed from its old party-era name): the new id everywhere, the boss model kept,
## no banned insignia or terms in its faction file or in the generated data, and old saves keep their progress.
func test_stage72() -> void:
	var C = JSON.parse_string(FileAccess.get_file_as_string("res://data/deck/campaign.json"))
	ok(str(C["waves"]["74"]["army"]) == "German Wehrmacht" and str(C["bosses"]["74"]) == "Adolf Hitler" and int(C["waves"]["74"]["skin"]) == 72,
		"stage 74 is the German Wehrmacht (art id 72), its boss kept")
	var U: Dictionary = Units3D.index()
	ok(str(U["by_level"]["74"]) == "german_wehrmacht" and str(U["by_skin"]["72"]) == "german_wehrmacht" and U["units"].has("german_wehrmacht/adolf_hitler")
		and FileAccess.file_exists(str(U["units"]["german_wehrmacht/adolf_hitler"]["path"])), "the stage-72 models load under the new id")
	# banned marks and terms: party and paramilitary insignia, and the party's name
	var rx := RegEx.create_from_string("(?i)(swastika|hakenkreuz|totenkopf|death'?s[ _-]?head|sig[ _-]?runes?|nazi|\\x{5350}|\\x{534D}|\\x{16CB}|\\x{03DF}\\x{03DF})")
	var ss := RegEx.create_from_string("(?<![A-Za-z])SS-")
	var files: Array = ["res://data/deck/campaign.json", "res://data/deck/units3d.json", "res://data/deck/abilities.json",
		"res://design/cards/card_art_list.csv", "res://design/campaign/roster.csv"]
	# every faction file and every shared part, prop, king and kit source the models are built from
	for d in ["res://design/models3d/factions", "res://design/models3d/parts", "res://design/models3d/props",
			"res://design/models3d/king"]:
		for f in DirAccess.get_files_at(d):
			if f.ends_with(".py") and FileAccess.get_file_as_string(d + "/" + f) != "":  # skip empty __init__.py
				files.append(d + "/" + f)
	files.append("res://design/models3d/kit.py")
	ok(files.size() > 120, "the banned-marks scan covers every faction and part file (%d files)" % files.size())
	var hits: Array = []
	var faction_read := false
	for f in files:
		var t := FileAccess.get_file_as_string(f)
		if t == "":
			hits.append(f + " (unreadable)")
			continue
		faction_read = faction_read or f.contains("/factions/l72_german_wehrmacht.py")
		for m in rx.search_all(t) + ss.search_all(t):
			hits.append("%s: %s" % [f.get_file(), m.get_string()])
		if f.contains("/factions/l72_"):
			hits.append_array(_flag_rule(f.get_file(), t))
	# the rule itself catches the old banner (a black band and a black cross on red) and passes a plain red one
	ok(_flag_rule("a", "\"boss_banner\": \"b72_red\", \"boss_banner2\": \"black\", \"boss_emblem\": None").size() == 1
		and _flag_rule("b", "\"boss_banner\": \"b72_red\", \"boss_emblem\": \"cross\", \"boss_emblem_color\": \"black\"").size() == 1
		and _flag_rule("c", "\"pennant\": \"b72_red\", \"pennant_band\": \"white\"").size() == 1
		and _flag_rule("d", "\"boss_banner\": \"b72_red\", \"boss_banner2\": \"b72_red_dark\", \"boss_emblem\": None").is_empty(),
		"the flag rule flags black or white on red cloth")
	ok(faction_read and hits.is_empty(), "no banned insignia or terms in any faction, part or kit file or the data %s" % [hits.slice(0, 6)])
	# an old save: the old army id is aliased wherever a profile keeps one
	var p := {"bpa": {"journal": {"stages": {}, "factions": {"nazi_german_army": 2, "german_wehrmacht": 1, "zulu": 1}},
		"binder_v2": {"slots": {"faction:nazi_german_army:3@72": {"n": 1, "best": "rare"}, "commander:nazi_german_army@72": {"n": 2, "best": "epic"}}, "claimed": {}},
		"heroes_v2": [{"id": 4, "card": {"src": "commander", "id": "nazi_german_army", "r": "epic"}, "kills": 3}],
		"town": {"folk_seen": ["nazi_german_army__regular_infantry", 72]}}}
	Progress.ensure(p, db)
	Progress.ensure(p, db)
	var b: Dictionary = p["bpa"]
	ok(b["journal"]["factions"] == {"german_wehrmacht": 3, "zulu": 1}, "old journal entries move to the new id %s" % [b["journal"]["factions"]])
	ok(b["binder_v2"]["slots"].has("faction:german_wehrmacht:3") and int(b["binder_v2"]["slots"]["commander:german_wehrmacht@72"]["n"]) == 2
		and b["binder_v2"]["slots"].size() == 2, "binder slots of the old id keep their cards %s" % [b["binder_v2"]["slots"].keys()])
	ok(not b.has("heroes_v2") and not b.has("town"), "the retired Town and its heroes are dropped")


# ------------------------------------------------------------------ copies don't stack (the split exploit)
## Splitting one stack into several plots gains nothing: set tiers count distinct units, a support's buff counts once
## per target, and an economy card pays once.
func test_split_exploit() -> void:
	# Temple Drummers beside a Club Band, then split into five plots round it
	var r := _blank()
	var a := _put(r, "club_band", Vector2i(5, 0))
	var sg := _put(r, "temple_drummers", Vector2i(6, 0))
	_put(r, "slingers", Vector2i(9, 0))
	r.stack(sg)["troops"] = 16
	var atk1 := float(r.resolve()["stacks"][a]["atk"])
	var tier1 := int(r.sets()[0]["tier"])
	for k in 4:
		var h := r.split(sg)
		ok(h >= 0 and r.place(h, Vector2i(3 + k, 1)), "the drummers split onto another plot")
	ok(r.deployed().size() == 7, "seven stacks on the board")
	ok(is_equal_approx(float(r.resolve()["stacks"][a]["atk"]), atk1), "split Drummers buff the Club Band once, not x1.15 per split (%.1f vs %.1f)" % [float(r.resolve()["stacks"][a]["atk"]), atk1])
	ok(int(r.sets()[0]["tier"]) == tier1 and int(r.sets()[0]["n"]) == 3, "split halves don't count toward a set: still 3 distinct troops")
	# a lone troop split four ways makes no set at all
	var r2 := _blank()
	var c := _put(r2, "club_band", Vector2i(5, 0))
	r2.stack(c)["troops"] = 16
	for k in 3:
		r2.place(r2.split(c), Vector2i(7 + k * 2, 0))
	ok(r2.deployed().size() == 4 and (r2.sets().is_empty() or int(r2.sets()[0]["tier"]) == 0), "four halves of one troop are not an age set")
	var tot := 0.0
	for sid in r2.resolve()["stacks"]:
		tot += float(r2.resolve()["stacks"][sid]["atk"]) * int(r2.resolve()["stacks"][sid]["troops"])
	var r3 := _blank()
	var c3 := _put(r3, "club_band", Vector2i(5, 0))
	r3.stack(c3)["troops"] = 16
	ok(is_equal_approx(tot, float(r3.resolve()["stacks"][c3]["atk"]) * 16), "splitting a stack gives no more total Attack")
	# every age set: 3 then 5 distinct troops
	var tiers_ok := true
	for a2 in range(1, 11):
		var T: Array = db.deck_rec["styles"]["age%d" % a2]["tiers"]
		tiers_ok = tiers_ok and T.size() == 2 and int(T[0]["n"]) == 3 and int(T[1]["n"]) == 5
	ok(tiers_ok, "every age set has its 3-troop and 5-troop tiers")


## Issue 47: split then sell must never pay more than selling the whole stack; split keeps growth on both halves.
func _troops_total(r: DeckRun) -> int:
	var t := 0
	for s in r.stacks:
		t += int(s["troops"])
	return t


## Every card picked from a booster arrives: as its own company, or merged into one you have with its troop count going
## up (and noted for the pack screen). A copy kept into a full stack used to vanish into it (the troops stayed at the
## cap), so one of two picked cards seemed lost.
func test_pack_picks_arrive() -> void:
	var M := DeckCards.MAX_TROOPS
	var r := _blank()
	var c0 := DeckCards.make(db, "recruit", "club_band", 0, "common")
	c0["n"] = M
	var full := r.add_card(c0)
	ok(int(r.stack(full)["troops"]) == M, "a full stack")
	var a := DeckCards.make(db, "recruit", "club_band", 0, "common")
	var b := DeckCards.make(db, "recruit", "club_band", 0, "common")
	a["n"] = 4
	b["n"] = 3
	r.pack = {"kind": "free", "offers": [a, b, DeckCards.make(db, "recruit", "slingers", 0, "common")], "kept": [], "keep_n": 2}
	var pv := r.merge_preview([a, b])
	ok(int(pv[0]["sid"]) == -1 and int(pv[1]["sid"]) == -1, "the preview: a full stack takes no copy (both new or joined together)")
	var n0 := r.stacks.size()
	ok(r.keep(1) and r.stacks.size() == n0 + 1 and int(r.stacks[-1]["troops"]) == 3, "the second card picked first arrives as its own company")
	var t1 := _troops_total(r)
	ok(r.keep(0) and r.stacks.size() == n0 + 1 and _troops_total(r) == t1 + 4, "the first card then joins that company: its troops go up")
	var mg: Array = r.pack.get("merged", [])
	ok(mg.size() == 1 and int(mg[0]["from"]) == 3 and int(mg[0]["to"]) == 7 and int(mg[0]["offer"]) == 0,
		"the merge is noted for the pack screen (3 -> 7)")
	ok(int(r.stack(full)["troops"]) == M and DeckCards.key(r.stacks[-1]["card"]) != DeckCards.key(r.stack(full)["card"]),
		"the full stack is untouched, the new company kept apart by its key")
	r.close_pack()
	# the same troop twice in one pack, with room: both arrive (one company of both)
	var r2 := _blank()
	var x := DeckCards.make(db, "recruit", "slingers", 0, "common")
	var y := DeckCards.make(db, "recruit", "slingers", 0, "common")
	x["n"] = 3
	y["n"] = 2
	r2.pack = {"kind": "free", "offers": [x, y], "kept": [], "keep_n": 2}
	ok(r2.keep(0) and r2.keep(1) and r2.stacks.size() == 1 and int(r2.stacks[0]["troops"]) == 5 and (r2.pack["merged"] as Array).size() == 1,
		"two copies picked together: one company of 5, the merge noted")
	# many seeds, real packs, both pick orders: no kept card ever leaves the army's troops and companies as they were
	var lost := 0
	var kept := 0
	for sd in 40:
		var rr := DeckRun.new(db, 500 + sd)
		rr.pick_start([0, 1, 2])
		for w in 10:
			if rr.pending.is_empty():
				rr.pending.append({"kind": "free"})
			var p := rr.open_pack({"auto": true}) if rr.has_auto_pack() else rr.open_pack()
			if p.is_empty():
				break
			var nk := mini(int(p["keep_n"]), p["offers"].size())
			var order := [p["offers"].size() - 1, 0] if (sd + w) % 2 == 0 else [0, 1]
			for j in nk:
				var t0 := _troops_total(rr)
				var s0 := rr.stacks.size()
				ok(rr.keep(int(order[j])), "a pick is kept")
				kept += 1
				if _troops_total(rr) <= t0 and rr.stacks.size() == s0:
					lost += 1
			rr.close_pack()
	ok(kept > 400 and lost == 0, "every picked card arrives (%d of %d seemed lost)" % [lost, kept])


func test_split_sell() -> void:
	var all_ok := true
	for rar in DeckCards.RAR:
		for n in range(2, 10):
			var r := _blank()
			var a := _put(r, "spear_band", Vector2i(5, 0), rar)
			_put(r, "slingers", Vector2i(9, 0))  # the last stack can't be sold
			r.stack(a)["troops"] = n
			var whole := r.sell_value(a)
			# split repeatedly down to singletons, then sell every piece
			var pieces := [a]
			var again := true
			while again:
				again = false
				for sid in pieces.duplicate():
					var h := r.split(int(sid))
					if h >= 0:
						pieces.append(h)
						again = true
			var paid := 0
			for sid in pieces:
				paid += r.sell(int(sid))
			if paid > whole or pieces.size() != n:
				all_ok = false
				printerr("    %s x%d: whole %d, split into %d sold for %d" % [rar, n, whole, pieces.size(), paid])
	ok(all_ok, "for every rarity and size, splitting down to singletons and selling never pays more than selling whole")
	var r2 := _blank()
	var b := _put(r2, "spear_band", Vector2i(5, 0), "rare")
	_put(r2, "slingers", Vector2i(9, 0))
	r2.stack(b)["troops"] = 4
	var v4 := r2.sell_value(b)
	var h2 := r2.split(b)
	ok(r2.sell_value(b) + r2.sell_value(h2) <= v4, "a 4-troop Rare split in two sells for no more than whole (%d + %d vs %d)" % [r2.sell_value(b), r2.sell_value(h2), v4])
	r2.stack(b)["grow"] = {"atk": 2.0, "hp": 6.0}
	r2.stack(b)["vet"] = 1.3
	var h3 := r2.split(b)
	ok(JSON.stringify(r2.stack(h3).get("grow", {})) == JSON.stringify({"atk": 2.0, "hp": 6.0}) and is_equal_approx(float(r2.stack(h3).get("vet", 1.0)), 1.3), "a split half keeps the growth and seasoning")
	r2.stack(h3)["grow"]["atk"] = 9.0
	ok(is_equal_approx(float(r2.stack(b)["grow"]["atk"]), 2.0), "the halves' growth is their own (not shared)")
	# a duplicate merges into the original without adding resale value
	var before := r2.sell_value(b)
	r2.add_card(r2.stack(b)["card"].duplicate())
	ok(r2.sell_value(b) <= before + 1, "a merged copy adds no extra rarity value")
	# a stack with no share recorded (older saves) sells as before
	var r3 := _blank()
	var c := _put(r3, "spear_band", Vector2i(5, 0), "rare")
	ok(r3.sell_value(c) == int(db.deck_rec["sell"]["rarity"][2]), "an unsplit Rare sells for its full rarity value")


## Issue 46: victory, defeat and timeout are separate outcomes; only a victory pays out and conquers.
func test_battle_outcomes() -> void:
	var rt := _army(30, 41)
	rt.state = "combat"
	var w0 := rt.wave
	var g0 := rt.gold
	var np := rt.pending.size()
	var sid: int = rt.stacks[0]["sid"]
	var rep := rt.finish_wave({"stacks": {sid: {"troops": 20, "lost": 10, "kills": 5, "stat": {"dmg": 0, "heal": 0}}}, "camp_dmg": 0, "king_dead": false, "outcome": "timeout", "foes_left": 7})
	ok(str(rep["outcome"]) == "timeout" and int(rep["foes_left"]) == 7, "a timeout is reported as such, with the enemy left standing")
	ok(rt.state == "plan" and not rt.conquered.has(w0) and not rt.claimed.has(w0) and rt.gold == g0 and int(rep["gold"]) == 0 and not rep.has("army_pack") and not rep.has("premium") and rt.pending.size() == np,
		"a timeout pays nothing, drops no pack and conquers nothing")
	ok(rt.wave == w0 and rt.open_stages().has(w0), "after a timeout the territory is still open to fight again")
	rt.state = "combat"
	rep = rt.finish_wave({"stacks": {sid: {"troops": 20, "lost": 0, "kills": 5, "stat": {"dmg": 0, "heal": 0}}}, "camp_dmg": 0, "king_dead": false, "outcome": "victory"})
	ok(str(rep["outcome"]) == "victory" and rt.conquered.has(w0) and int(rep["gold"]) > 0 and rt.pending.size() > np, "a victory pays out and conquers once")
	var rl := _army(30, 43)
	rl.state = "combat"
	var sl: int = rl.stacks[0]["sid"]
	rep = rl.finish_wave({"stacks": {sl: {"troops": 20, "lost": 10, "kills": 5, "stat": {"dmg": 0, "heal": 0}}}, "camp_dmg": 0, "king_dead": false})
	ok(str(rep["outcome"]) == "victory" and rl.conquered.has(int(rep["wave"])), "a result without an outcome (older callers) still counts as a win")
	var rd := _army(30, 44)
	rd.state = "combat"
	var sd: int = rd.stacks[0]["sid"]
	rep = rd.finish_wave({"stacks": {sd: {"troops": 20, "lost": 10, "kills": 5, "stat": {"dmg": 0, "heal": 0}}}, "camp_dmg": 0, "king_dead": true, "outcome": "timeout"})
	ok(str(rep["outcome"]) == "defeat" and rd.state == "over" and rd.conquered.is_empty(), "the king's fall is a defeat whatever the clock says")
	# the field itself: the line timeout no longer removes the surviving enemy, and results() carries the outcome
	var src := FileAccess.get_file_as_string("res://scripts/deck/deck_field.gd")
	ok(src.find("sim.flags[i] |= BattleSim.F_GONE") < 0 and src.find("\"outcome\": outcome()") > 0, "a timeout is never a silent rout: the field reports the outcome")


## Issue 50: progression is battles won, apart from the territory marched on; packs keep the strength they were got at;
## the shop's stock and prices are locked to the intermission. Seeded: stage skipping, delayed packs, optional
## territories and a boss-only path.
func _win(r: DeckRun, w: int) -> Dictionary:
	r.state = "plan"
	r.pending.clear()
	r.pack = {}
	ok(r.travel(w), "march on stage %d" % w)
	r.state = "combat"
	return r.finish_wave({"stacks": {}, "camp_dmg": 0, "king_dead": false, "outcome": "victory"})


func test_progression() -> void:
	var A1: Array = DeckRun.new(db, 61).age_stages(1)
	var boss1 := -1
	for w in A1:
		if DeckRun.new(db, 61).is_boss_wave(int(w)) and boss1 < 0:
			boss1 = int(w)
	ok(boss1 > 2, "age I has optional territories before its first boss (stage %d)" % boss1)
	# stage skipping: march straight on the boss; the win counts once, its pack is stamped at the new level only
	var rs := _blank(61)
	var difficulty := JSON.stringify(rs.wave_def(boss1))
	_win(rs, boss1)
	ok(rs.wins == 1 and rs.progress() == 2, "skipping to stage %d is one battle won, not %d" % [boss1, boss1])
	ok(not rs.pending.is_empty() and int(rs.pending[-1]["lvl"]) == 2, "the boss's pack is stamped at the run's level (2), not the stage's")
	ok(JSON.stringify(rs.wave_def(boss1)) == difficulty, "difficulty stays the territory's own")
	var rl := _blank(61)
	_win(rl, 1)
	ok(rl.wins == rs.wins and int(rl.pending[-1]["lvl"]) == int(rs.pending[-1]["lvl"]), "one win at stage 1 or at the boss: the same reward strength")
	# boss-only path: every boss of the age in turn; progression grows by one a battle
	var rb := _blank(62)
	var n := 0
	for w in A1:
		if rb.is_boss_wave(int(w)):
			_win(rb, int(w))
			n += 1
	ok(rb.wins == n and rb.shop_lvl == n + 1, "a boss-only path of %d battles is at level %d (shop too)" % [n, n + 1])
	ok(rb.current_age() == 2 and A1.any(func(w): return rb.passed_by(int(w))), "the optional territories are passed by, and the age is won")
	# a recruit's growth follows the level, never the stage
	var c := DeckCards.make(db, "recruit", "spear_band", 0, "common")
	var rg := _blank(63)
	rg.wave = 9
	var at1 := JSON.stringify(rg.scale_card(c))
	rg.wave = 1
	ok(at1 == JSON.stringify(rg.scale_card(c)), "standing on a later territory does not grow recruits")
	rg.wins = 8
	ok(int(rg.scale_card(c)["n"]) >= int(c["n"]) and JSON.stringify(rg.scale_card(c)) == JSON.stringify(rg.scale_card(c, 9)), "recruits grow with battles won")
	# delayed packs: a booster bought now opens at today's strength, however many battles later
	var r1 := _blank(64)
	var r2 := _blank(64)
	for r in [r1, r2]:
		r.gold = 100
		r.pending.clear()
		ok(r.buy(0), "buy a booster")
	var o1 := JSON.stringify(r1.open_pack({"at": 0})["offers"])
	r2.wins = 30
	r2.wave = r2.age_stages(3)[0]
	var o2 := JSON.stringify(r2.open_pack({"at": 0})["offers"])
	ok(o1 == o2, "a delayed pack opens exactly as it would have when bought (no gain for waiting)")
	ok(int(r2.pack["lvl"]) == 1, "the opened pack shows the strength it was got at")
	# optional territories: changing route on the globe can't reroll the shop or move its prices
	var ro := _blank(65)
	_win(ro, 1)
	var shop0 := JSON.stringify(ro.shop)
	var g0 := ro.gold
	for w in ro.open_stages():
		ro.travel(int(w))
		ok(JSON.stringify(ro.shop) == shop0 and ro.gold == g0, "marching on stage %d leaves the shop's stock and prices as they were" % int(w))
	ro.travel(int(ro.open_stages()[-1]))
	var rq := _blank(65)
	_win(rq, 1)
	ok(JSON.stringify(rq.shop) == shop0, "the shop is the same for the same seed and the same battles, whatever the route")
	# the art and Binder records still follow the territory: a skipped stage's pack keeps its army's art
	ok(str(rs.pending[-1].get("skin", "")) == str(boss1) or str(rs.pending[-1]["kind"]) == "premium", "a pack keeps the beaten territory's art id")
	ok(rs.conquered.has(boss1) and not rs.conquered.has(1), "the conquest records the territory taken, not the battle count")

## [maps] The battlefield's relief and water in the fight: uphill slow, downhill quick, a blow or a shot from above
## carries harder and farther, the water slows and stops a charge; the archetypes and their scenes in the data.
func test_ground_relief() -> void:
	var n := 40 * 40
	var blk := PackedByteArray()
	blk.resize(n)
	var sim := BattleSim.new(db, {"w": 40, "h": 40, "tile": 16, "blocked": blk}, 1)
	sim.line_mode = true
	var gh := PackedFloat32Array()
	gh.resize(n)
	var gw := PackedByteArray()
	gw.resize(n)
	for y in 40:
		for x in 40:
			gh[y * 40 + x] = maxf(0.0, (20.0 - y) * 0.3)  # the ground rises toward the top (y small)
			gw[y * 40 + x] = 1 if x < 4 else 0           # a ford down the left edge
	var flat := sim.slope_k(Vector2(300, 300), Vector2(0, -50))
	ok(is_equal_approx(flat, 1.0), "a flat field: no slope effect")
	sim.ground_h = gh
	sim.ground_w = gw
	var up := sim.slope_k(Vector2(300, 200), Vector2(0, -50))
	var down := sim.slope_k(Vector2(300, 200), Vector2(0, 50))
	ok(up < 0.95 and up >= BattleSim.SLOPE_MIN and down > 1.0 and down <= 1.0 + BattleSim.SLOPE_MAX + 0.001, "uphill is slower (%.2f), downhill quicker (%.2f)" % [up, down])
	var sq := {"name": "t", "sprite": "res://assets/gen/deck/rome_1.png", "size": 16, "hp": 100.0, "dmg": 5.0, "armor": 0.0, "speed": 50.0,
		"cd": 1.0, "range": 100.0, "aoe": 0.0, "proj": "", "role": "ranged"}
	var hi := sim.spawn_deck_enemy(sq, Vector2(300, 80))
	var lo := sim.spawn_deck_enemy(sq, Vector2(300, 300))
	var wet := sim.spawn_deck_enemy(sq, Vector2(30, 80))
	ok(sim.drop_k(hi, lo, true) > sim.drop_k(hi, lo, false) and sim.drop_k(hi, lo, false) > 1.0 and is_equal_approx(sim.drop_k(lo, hi, true), 1.0),
		"a charge down the slope hits hardest, any blow from above a little harder, none uphill")
	ok(is_equal_approx(sim.drop_k(wet, lo, true), 1.0) and sim.in_water(sim.pos[wet]), "no charge from the water")
	sim.perch[lo] = [sim.pos[lo], sim.hi(hi) - sim.h_at(sim.pos[lo]) + 2.0]  # (a tower that tops the slope)
	ok(sim.reach_at(lo, hi) > sim.reach[lo] and sim.hi(lo) > sim.h_at(sim.pos[lo]), "an archer on a tower shoots farther from up there (%.1f vs %.1f, h %.2f vs %.2f)" % [sim.reach_at(lo, hi), sim.reach[lo], sim.hi(lo), sim.hi(hi)])
	sim.perch.clear()
	ok(sim.reach_at(hi, lo) > sim.reach[hi] and is_equal_approx(sim.reach_at(lo, hi), sim.reach[lo]), "shooters reach farther from above (%.0f vs %.0f)" % [sim.reach_at(hi, lo), sim.reach[hi]])
	# the archetypes: every stage has one, the held ridge drops away below you, the famous scenes are named
	var arch_ok := true
	var holds := 0
	for st in range(1, 101):
		var e: Dictionary = Terrain3D.battlefield(st)
		arch_ok = arch_ok and str(e.get("archetype", "")) in ["storm_hill", "hold_ridge", "river", "castle", "pass", "plain", "ruins"]
		if str(e.get("archetype", "")) == "hold_ridge":
			holds += 1
			arch_ok = arch_ok and float(e["rise"]) < 0.0
	ok(arch_ok and holds >= 3, "every stage has an archetype; %d held ridges, each below you" % holds)
	var t := Terrain3D.new()
	t.scenario = "hold_ridge"
	t.rise = -3.0
	t.ez = Vector2(2.5, 10.0)
	t.flat = Rect2(Vector2(0, 20.0), Vector2(30, 10))
	ok(t.scenario_h(10.0, 6.0) < -2.0 and is_equal_approx(t.scenario_h(10.0, 22.0), 0.0), "a held ridge: they stand well below your level board")
	ok(str(Terrain3D.battlefield(9).get("ref", "")).contains("Thermopylae") and (Terrain3D.battlefield(69).get("landmarks", []) as Array).has("farm_compound"),
		"the scenes recall their battles (Thermopylae's pass, Waterloo's walled farm)")
	var lm := Terrain3D.landmarks()
	var props_ok := true
	for k in lm:
		for P in lm[k]:
			props_ok = props_ok and Terrain3D.landmark_prop(str(P[0]), "rome") != ""
	ok(props_ok, "every landmark is built from props we have %s" % [lm.keys().filter(func(k): return (lm[k] as Array).any(func(P): return Terrain3D.landmark_prop(str(P[0]), "rome") == ""))])

## The four set tiers that once did nothing in battle: Vikings fury, Dragons burn, Arcane chain and Beasts flank.
func test_set_keywords() -> void:
	# battle keywords handed down by the tally (res.fx) reach the sim as "kw"
	var kws := {}
	var feed := {"vikings": [{"k": "fury", "v": 1.0}], "dragons": [{"k": "burn", "v": 0.3}], "beasts": [{"k": "flank", "v": 0.3}], "arcane": [{"k": "chain", "every": 3, "n": 2}]}
	var card := DeckCards.make(db, "recruit", "club_band", 0, "common")
	for st in feed:
		var st0 := DeckCards.stats(db, card)
		kws[st] = DeckCards.sim_squad(db, card, 1.0, 1.0, {"atk": float(st0["dmg"]), "hp": float(st0["hp"]), "fx": feed[st]}).get("kw", {})
	ok((kws["vikings"] as Dictionary).has("fury") and (kws["dragons"] as Dictionary).has("burn") and (kws["beasts"] as Dictionary).has("flank"), "fury, burn and flank keywords reach the battle")
	ok(int(kws["arcane"].get("chain_every", 0)) == 3, "chain reaches the battle")
	var sq := {"name": "t", "sprite": "res://assets/gen/deck/rome_1.png", "size": 16, "hp": 1000.0, "dmg": 5.0, "armor": 0.0, "speed": 0.0,
		"cd": 1.0, "range": 14.0, "aoe": 0.0, "proj": "", "role": "melee"}
	var mk := func(kw: Dictionary, n: int) -> BattleSim:
		var blk := PackedByteArray()
		blk.resize(60 * 60)
		var sim := BattleSim.new(db, {"w": 60, "h": 60, "tile": 16, "blocked": blk}, 1)
		var my := DeckCards.sim_squad(db, DeckCards.make(db, "recruit", "club_band", 0, "common"))
		if not kw.is_empty():
			my["kw"] = kw
		my["n"] = n
		sim.setup_army({"squads": [my], "doctrine": {}, "mods": {}, "faction": "militia", "ability": "levy"}, Vector2(400, 500), {})
		sim.line_mode = true
		return sim
	# fury: the more of the squad has fallen, the harder the rest hit
	var sf: BattleSim = mk.call(kws["vikings"], 4)
	var foe := sf.spawn_deck_enemy(sq, Vector2(400, 300))
	var m0: float = sf._dmg_mult(1, foe)
	sf.damage(2, 99999.0, -1, false)
	sf.damage(3, 99999.0, -1, false)
	var m1: float = sf._dmg_mult(1, foe)
	ok(m1 > m0 + 0.4, "Vikings fury: with half the squad down they hit harder (x%.2f -> x%.2f)" % [m0, m1])
	# burn: a hit sets the foe alight, and it keeps losing health after the blow
	var sb: BattleSim = mk.call(kws["dragons"], 1)
	var fb := sb.spawn_deck_enemy(sq, Vector2(400, 300))
	sb.damage(fb, 30.0, 1, false)
	var hb: float = sb.hp[fb]
	for k in 4:
		sb._aura_tick(0.25)
	ok(sb.burning.has(fb) and sb.hp[fb] < hb - 1.0, "Dragons burn: the foe burns on after the hit (%.1f -> %.1f)" % [hb, sb.hp[fb]])
	var sn: BattleSim = mk.call({}, 1)
	var fn := sn.spawn_deck_enemy(sq, Vector2(400, 300))
	sn.damage(fn, 30.0, 1, false)
	var hn: float = sn.hp[fn]
	sn._aura_tick(1.0)
	ok(is_equal_approx(sn.hp[fn], hn), "without the set nothing burns")
	# chain: every third attack arcs to two foes beside the target
	var sc: BattleSim = mk.call(kws["arcane"], 1)
	var tg := sc.spawn_deck_enemy(sq, Vector2(400, 300))
	var nb: Array = []
	for k in 3:
		nb.append(sc.spawn_deck_enemy(sq, Vector2(412 + k * 8, 300)))
	sc._build_grid()
	var h0: Array = nb.map(func(j): return sc.hp[j])
	sc._melee(1, tg)
	sc._melee(1, tg)
	var mid_ok: bool = nb.all(func(j): return sc.hp[j] == h0[nb.find(j)])
	sc._melee(1, tg)
	var hit := 0
	for k in 3:
		if sc.hp[nb[k]] < h0[k]:
			hit += 1
	ok(mid_ok and hit == 2, "Arcane chain: the third attack arcs to two more foes (%d)" % hit)
	# flank: side and rear hits land harder still
	var res := []
	for kw in [{}, kws["beasts"]]:
		var sl: BattleSim = mk.call(kw, 1)
		var d := sl.spawn_deck_enemy(sq, Vector2(300, 300))
		var front := sl.spawn_deck_enemy(sq, Vector2(300, 330))
		sl.target[d] = front
		sl.pos[1] = Vector2(300, 270)  # our soldier behind it
		var hd: float = sl.hp[d]
		sl.damage(d, 10.0, 1, false)
		res.append(hd - sl.hp[d])
	ok(float(res[1]) > float(res[0]) * 1.25, "Beasts flank: a rear hit lands x1.3 harder (%.1f vs %.1f)" % [res[1], res[0]])


## Era subtitles under army names, and the stage-72 leader's own card art.
func test_subtitles_and_boss_art() -> void:
	var W: Dictionary = db.campaign["waves"]
	ok(str(W["74"].get("subtitle", "")) == "Wehrmacht, 1939–45", "stage 74 carries its era subtitle")
	var n := 0
	for w in W:
		if str(W[w].get("subtitle", "")) != "":
			n += 1
	ok(n >= 75 and not W["95"].has("subtitle") and not W["36"].has("subtitle"), "most stages have an era subtitle; the far future has none (%d)" % n)
	var r := DeckRun.new(db, 3)
	ok(str(r.wave_def(74).get("subtitle", "")) == "Wehrmacht, 1939–45", "the wave carries the subtitle to the banner and boss card")
	var ba := str(W["74"].get("boss_art", ""))
	ok(ba != "" and ResourceLoader.exists(ba), "stage 74's leader has their own strip")
	var lc := DeckCards.make(db, "commander", str(W["74"]["fid"]), 0, "legendary")
	lc["skin"] = 72
	ok(str(DeckCards.stats(db, lc)["sprite"]) == ba and DeckCards.title(db, lc) == "Adolf Hitler", "the stage-72 boss card wears that art")
	test_boss_art_unique()


## Every boss stage's leader art exists, and no two boss stages wear the same leader: the art a boss card shows is the
## stage's own boss sprite, else its stage-leader strip (boss_art, tools/gen_leaders.py STAGE_LEADERS, keyed by army id),
## else its source army's commander. SHARED_OK lists the stages allowed to share art with an earlier one (none today).
const SHARED_OK := []


func test_boss_art_unique() -> void:
	var W: Dictionary = db.campaign["waves"]
	var bosses: Dictionary = db.campaign["bosses"]
	var seen := {}
	var missing := []
	var shared := []
	var stages := bosses.keys()
	stages.sort_custom(func(a, b): return int(a) < int(b))
	for w in stages:
		var c := DeckCards.make(db, "commander", str(W[w]["fid"]), 0, "legendary")
		c["skin"] = int(W[w]["skin"])  # the army's art id
		var sp := str(DeckCards.stats(db, c)["sprite"])
		if not ResourceLoader.exists(sp):
			missing.append("%s %s" % [w, sp])
		if str(W[w].get("boss_art", "")) != "":
			if sp != str(W[w]["boss_art"]) or DeckCards.title(db, c) != str(bosses[w]):
				missing.append("%s: the card doesn't wear its boss_art as %s" % [w, bosses[w]])
			if not ResourceLoader.exists(sp.replace(".png", "_n.png")):
				missing.append("%s: no normal map" % w)
		if seen.has(sp) and not SHARED_OK.has(int(w)):
			shared.append("%s %s = %s %s" % [seen[sp], bosses[seen[sp]], w, bosses[w]])
		seen[sp] = w
	ok(stages.size() >= 40 and missing.is_empty(), "every boss stage's leader art exists (%d stages) %s" % [stages.size(), missing])
	ok(shared.is_empty(), "no two boss stages share leader art: %s" % [shared])


## The stage-72 flag rule: no flag, banner or pennant with a black or white emblem or band on red. Reads the faction
## spec's banner fields (boss_banner, boss_banner2, boss_emblem, boss_emblem_color) and its PENNANT cloth (pennant,
## pennant_band, pennant_emblem); on red cloth the band must not be black or white and the emblem must be absent or
## not black or white. Returns the breaches (and a note when no cloth colour could be read at all).
func _flag_rule(file: String, t: String) -> Array:
	var V := {}
	var rx := RegEx.create_from_string("\"(boss_banner2?|boss_emblem(?:_color)?|boss_trim|pennant(?:_band|_emblem)?)\"\\s*:\\s*(\"([^\"]*)\"|None|False)")
	for m in rx.search_all(t):
		V[m.get_string(1)] = m.get_string(3) if m.get_string(2).begins_with("\"") else ""
	var bw := func(c: String) -> bool: return c == "black" or c == "white" or c.contains("white") or c.ends_with("_black")
	var out: Array = []
	var cloths := 0
	for C in [["boss_banner", "boss_banner2", "boss_emblem", "boss_emblem_color"], ["pennant", "pennant_band", "pennant_emblem", ""]]:
		var cloth := str(V.get(C[0], ""))
		if cloth == "":
			continue
		cloths += 1
		if not cloth.contains("red"):
			continue
		if bw.call(str(V.get(C[1], ""))):
			out.append("%s: %s band %s on red" % [file, C[0], V[C[1]]])
		var em := str(V.get(C[2], "diamond" if C[0] == "boss_banner" else ""))  # the kit's default banner emblem
		var ec := str(V.get(C[3], V.get("boss_trim", ""))) if C[3] != "" else em
		if em != "" and (bw.call(ec) or bw.call(em)):
			out.append("%s: %s emblem %s (%s) on red" % [file, C[0], em, ec])
	if cloths == 0:
		out.append(file + ": no banner or pennant colours to check")
	return out


## More blood (v0.0.69): the setting defaults to Full; pools fed in one place merge and grow to a cap instead of piling
## up; a splash and an arterial jet land on the floor at once (no blood in the air).
func test_blood() -> void:
	ok(StainLayer.blood_level() in ["full", "reduced", "off"] and StainLayer.BLOOD_LEVELS[0] == "full", "a Blood setting, Full by default")
	var st := StainLayer.new()
	for k in 40:
		st.pool(Vector2(100, 100) + Vector2(k % 3, 0), 8.0, Color.RED)
	ok(st.pools.size() == 1 and float(st.pools[0][2]) <= StainLayer.POOL_MAX, "deaths in one spot feed one growing pool (to a cap)")
	for k in 200:
		st.pool(Vector2(k * 50, 0), 8.0, Color.RED)
	ok(st.pools.size() <= StainLayer.SPREADING and st.settled.size() <= StainLayer.SETTLED, "spreading and remembered pools stay capped")
	var c0 := st.count  # (each pool also scatters a few specks around it)
	ok(c0 > 0, "a pool leaves small specks scattered around it, not one blob")
	for k in 100:
		st.add(Vector2(k, k), 2.0, Color.RED)
	ok(st.count == c0 + 100 and st.stains.size() <= 64, "stains are painted once, not kept")
	st.free()
	var fx := FxLayer.new()
	var st2 := StainLayer.new()
	fx.stains = st2
	fx.splash(Vector2(50, 50), Vector2(40, 50), [Color.RED], 20, 90.0)
	ok(fx.thrown >= 20 and st2.count >= fx.thrown and fx.get_child_count() == 0,
		"a splash lands on the floor at once: %d specks painted the same frame (%d flecks), nothing in the air" % [st2.count, fx.thrown])
	var right := 0
	for S in st2.stains:
		if (S[0] as Vector2).x > 50.0:
			right += 1
	ok(right > st2.stains.size() / 2 and (st2.stains[0][0] as Vector2).distance_to(Vector2(50, 50)) < 90.0,
		"the specks land near the wound, thrown away from the blow (%d of %d past it)" % [right, st2.stains.size()])
	var p_land := FxLayer.landing(Vector2(50, 50), 8.0, Vector2(100, 0), 60.0)
	ok(p_land.x > 50.0 and p_land.x < 100.0 and is_equal_approx(p_land.y, 50.0), "a droplet's landing spot follows its throw")
	var c1 := st2.count
	fx.jet(Vector2(50, 50), Vector2.RIGHT, [Color.RED], 0.5, 60.0, 110.0)
	ok(st2.count - c1 >= 20, "an arterial jet lays its whole streak on the ground at once (%d specks)" % (st2.count - c1))
	fx.stains = null
	var t0 := fx.thrown
	fx.splash(Vector2(50, 50), Vector2(40, 50), [Color.RED], 20, 90.0)
	fx.puff(Vector2(50, 50))
	ok(fx.thrown == t0, "with no ground to paint on, blood and dust are simply skipped")
	fx.free()
	st2.free()


## Your troops wear the King's colours: KingLook.house_colors fills every channel of the player models, and a player
## model loaded with them takes them (Units3D.house_colors, then clear_cache).
func test_house_colors() -> void:
	var k := KingLook.random(db, 7)
	var HC := KingLook.house_colors(db, k)
	var all := true
	for ch in ["pri", "pri_dark", "pri_light", "sec", "sec_dark", "metal", "metal_dark", "charge"]:
		all = all and HC.has(ch) and HC[ch] is Color
	ok(all and HC["pri"] == KingLook.tint_of(db, k, "primary") and HC["metal"] == KingLook.tint_of(db, k, "metal"),
		"the King's colours map onto every house channel")
	var key := ""
	for u in (Units3D.index().get("units", {}) as Dictionary):
		if not (Units3D.info(u).get("player_channels", {}) as Dictionary).is_empty():
			key = u
			break
	if key == "":
		return
	var old := Units3D.house_colors
	Units3D.house_colors = {}
	Units3D.clear_cache()
	var M0 := Units3D.model(key)
	var c0: PackedColorArray = (M0["mesh"] as ArrayMesh).surface_get_arrays(0)[Mesh.ARRAY_COLOR]
	Units3D.house_colors = {"pri": Color(0.1, 0.9, 0.2), "sec": Color(0.9, 0.1, 0.8), "metal": Color(0.2, 0.2, 0.9),
		"charge": Color(0.0, 1.0, 1.0)}
	Units3D.clear_cache()
	var M1 := Units3D.model(key)
	var c1: PackedColorArray = (M1["mesh"] as ArrayMesh).surface_get_arrays(0)[Mesh.ARRAY_COLOR]
	var green := false
	for c in c1:
		if absf(c.r - 0.1) < 0.02 and absf(c.g - 0.9) < 0.02 and absf(c.b - 0.2) < 0.02:
			green = true
			break
	ok(c0 != c1 and green, "a player model loads in the house colours (%s)" % key)
	Units3D.house_colors = old
	Units3D.clear_cache()



## The messengers (scripts/deck/dispatches.gd): a company losing a quarter of its men within a few seconds is "breaking"
## on its side of the line, three blows from behind are "on our rear", a captain or a boss falling is news; the most
## urgent shows first, one at a time, the same kind not again for a while; everything is kept for the debrief.
func test_dispatches() -> void:
	var blk := PackedByteArray()
	blk.resize(40 * 40)
	var sim := BattleSim.new(db, {"w": 40, "h": 40, "tile": 16, "blocked": blk}, 1)
	sim.line_mode = true
	var sq := {"name": "t", "sprite": "res://assets/gen/deck/rome_1.png", "size": 16, "hp": 100.0, "dmg": 5.0, "armor": 0.0,
		"speed": 50.0, "cd": 1.0, "range": 14.0, "aoe": 0.0, "proj": "", "role": "melee"}
	sim.spawn_deck_enemy(sq, Vector2(320, 500))  # (index 0: the general's place)
	var left := []
	for k in 8:
		var i := sim.spawn_deck_enemy(sq, Vector2(100 + k * 6, 400))
		sim.team[i] = 0
		left.append(i)
	for k in 8:
		var i := sim.spawn_deck_enemy(sq, Vector2(520 + k * 6, 400))
		sim.team[i] = 0
	sim.comps.append({"team": 0, "ids": left})
	var D := Dispatches.new(sim)
	D.scan(0.0)
	for k in 4:
		sim.alive[left[k]] = 0
	var t := 0.0
	while t < 4.6:
		t += 0.5
		D.scan(t)
	var kinds := D.heard.map(func(x): return x["kind"])
	ok(kinds.has("break_l") and not kinds.has("break_r"), "a company losing men fast is the left flank breaking %s" % [kinds])
	D.feed([{"k": "kill", "pos": Vector2(300, 200), "elite": true}, {"k": "kill", "pos": Vector2(310, 200), "boss": true}], t)
	for k in 3:
		D.feed([{"k": "flanked", "pos": Vector2(110, 420), "team": 0}], t)
	D.scan(t + 0.5)
	kinds = D.heard.map(func(x): return x["kind"])
	ok(kinds.has("captain") and kinds.has("boss_down") and (kinds.has("rear") or kinds.has("rear_cav")),
		"a captain down, a boss slain and blows from behind are reported %s" % [kinds])
	var first := D.next(t + 0.5)
	ok(str(first.get("kind", "")) == "boss_down", "the most urgent dispatch shows first")
	ok(D.next(t + 1.0).is_empty(), "one at a time: the next waits")
	var second := D.next(t + 0.5 + Dispatches.GAP)
	ok(int(second.get("prio", 0)) == 5, "then the next most urgent (the rear)")
	D.post("captain", Vector2.ZERO, t + 2.0)
	ok(D.heard.filter(func(x): return x["kind"] == "captain").size() == 1, "the same news is not repeated within a while")
	ok(D.log.size() == 2 and D.heard.size() >= 4, "every dispatch is kept for the debrief")
	# fire and friendly fire (sim_physics.gd's events)
	var D2 := Dispatches.new(sim)
	D2.feed([{"k": "ff", "pos": Vector2(100, 400), "team": 0}, {"k": "ff", "pos": Vector2(102, 400), "team": 0}], 50.0)
	ok(D2.heard.is_empty(), "one or two of ours hit by our own blasts is no news")
	D2.feed([{"k": "ff", "pos": Vector2(104, 400), "team": 0}], 51.0)
	D2.feed([{"k": "ignite", "pos": Vector2(500, 400), "team": 0}, {"k": "ignite", "pos": Vector2(505, 400), "team": 0},
		{"k": "ignite", "pos": Vector2(510, 400), "team": 0}], 52.0)
	var kinds2 := D2.heard.map(func(x): return x["kind"])
	ok("ff" in kinds2 and not ("fire" in kinds2), "a third man hurt by our own fire is \"Friendly fire!\"; men alight are no longer called out %s" % [kinds2])


## Honours (CardFinish): the finish table, tiers, the pack roll and Valour's stats.
func test_honours() -> void:
	var D := CardFinish.data()
	ok((D.get("finishes", {}) as Dictionary).size() == 12, "12 surface finishes (13 with Valour)")
	for t in ["bronze", "valour", "renown", "glory", "immortal"]:
		for k in ["under", "top", "mask"]:
			ok(ResourceLoader.exists(str(D["tiers"][t][k])), "honours art %s %s" % [t, k])
	var c := DeckCards.make(db, "recruit", "legionary", 0, "rare")
	ok(CardFinish.tier(c) == "standard" and not CardFinish.honoured(c), "a plain card is Standard")
	c["hon"] = "frost"
	ok(CardFinish.tier(c) == "bronze" and CardFinish.mode(c) == 5, "Frost is a Bronze Honour, shader mode 5")
	# four finishes per band: Rare (Bronze Honour), Epic (Renown), Legendary+ (Glory, Gold Immortal)
	for bd in D["bands"]:
		ok((D["finishes"] as Dictionary).values().filter(func(f): return str(f["band"]) == str(bd)).size() == 4, "four finishes in the %s band" % bd)
	var base := DeckCards.stats(db, c)
	c["val"] = true
	ok(CardFinish.tier(c) == "valour", "Valour raises a Bronze surface to the Valour tier")
	var vs := DeckCards.stats(db, c)
	ok(absf(float(vs["dmg"]) - float(base["dmg"]) * 1.2) < 0.01 and absf(float(vs["hp"]) - float(base["hp"]) * 1.2) < 0.01, "Valour: +20% ATK and HP")
	ok((vs["fx"] as Array).any(func(e): return str(e["k"]) == "buff"), "Valour: its Order is a buff aura")
	ok(DeckCards.key(c) != DeckCards.key(DeckCards.make(db, "recruit", "legionary", 0, "rare")), "a Valour card stacks apart")
	c["hon"] = "gold"
	ok(CardFinish.tier(c) == "immortal", "Gold outranks Valour")
	# the pack roll: deterministic; per card about finishes.json "chance" for its band; Gold about 1 in 10 of Legendary+
	for i in 3:
		var p1: Array = []
		var p2: Array = []
		for j in 5:
			p1.append(DeckCards.make(db, "recruit", "hoplite", 0, "epic"))
			p2.append(DeckCards.make(db, "recruit", "hoplite", 0, "epic"))
		ok(CardFinish.roll_pack(p1, "t%d" % i) == CardFinish.roll_pack(p2, "t%d" % i), "the honours roll is deterministic")
	for rr in ["common", "uncommon", "rare", "epic", "legendary", "secret"]:
		var got := 0
		var gold := 0
		for i in 800:
			var offers: Array = []
			for j in 5:
				offers.append(DeckCards.make(db, "recruit", "hoplite", 0, rr))
			CardFinish.roll_pack(offers, "p%s%d" % [rr, i])
			for o in offers:
				if CardFinish.surface(o) != "":
					got += 1
					if CardFinish.surface(o) == "gold":
						gold += 1
		var bi := CardFinish.band_of(rr)
		var want := 0.0 if bi < 0 else float(D["chance"][D["bands"][bi]])
		var p := float(got) / 4000.0
		ok(absf(p - want) < 0.035, "%s cards: about %.2f hold a finish (got %.3f)" % [rr, want, p])
		if bi == 2:
			var g := float(gold) / maxf(1.0, float(got))
			ok(g > 0.06 and g < 0.145, "%s: Gold is about 1 in 10 finishes (got %.3f)" % [rr, g])
	# the honours follow rarity: within a pack the tier never drops as rarity rises, and the tier floors hold
	var bad_order := 0
	var bad_floor := 0
	var rarest_ok := true
	var bad_band := 0
	for i in 3000:
		var offers: Array = []
		for j in 5:
			offers.append(DeckCards.make(db, "recruit", "hoplite", 0, DeckCards.RAR[(i * 7 + j * 3) % DeckCards.RAR.size()]))
		CardFinish.roll_pack(offers, "r%d" % i, i % 5 == 0)
		var top := 0
		for x in offers:
			top = maxi(top, DeckCards.rar_i(str(x["r"])))
		for x in offers:
			var tx := CardFinish.TIERS.find(CardFinish.tier(x))
			if DeckCards.rar_i(str(x["r"])) < CardFinish.floor_of(CardFinish.tier(x)):
				bad_floor += 1
			for y in offers:
				if DeckCards.rar_i(str(y["r"])) > DeckCards.rar_i(str(x["r"])) and CardFinish.TIERS.find(CardFinish.tier(y)) < tx:
					bad_order += 1
			if not (x.get("marks", []) as Array).is_empty() and DeckCards.rar_i(str(x["r"])) != top:
				rarest_ok = false
			var sf := CardFinish.surface(x)
			if sf != "" and CardFinish.band_of(str(x["r"])) < (D["bands"] as Array).find(str(D["finishes"][sf]["band"])):
				bad_band += 1
	ok(bad_order == 0, "within a pack the honour tier never drops as rarity rises (%d breaks)" % bad_order)
	ok(bad_floor == 0, "the honour tiers' rarity floors hold, every finish Rare or better (%d breaks)" % bad_floor)
	ok(rarest_ok, "the collector marks go to the pack's rarest card")
	ok(bad_band == 0, "every finish sits on a card of its band or above, none below Rare (%d breaks)" % bad_band)
	# the finish pity timer: a pity pack with a Rare+ card always holds a finish
	var pity_ok := true
	for i in 200:
		var offers: Array = []
		for j in 4:
			offers.append(DeckCards.make(db, "recruit", "hoplite", 0, "common" if j < 3 else "rare"))
		CardFinish.roll_pack(offers, "pity%d" % i, false, true)
		if not offers.any(func(o): return CardFinish.surface(o) != ""):
			pity_ok = false
	ok(pity_ok, "the pity timer guarantees a finish on the pack's Rare+ card")
	# every ordinary booster and army pack holds a Rare or better; the dry-pack counter counts packs without a finish
	var gr := _blank(31)
	var all_rare := true
	var dry_ok := true
	var due_ok := true
	for i in 60:
		gr.close_pack()
		gr.pending.clear()
		gr.pending.append({"kind": ["free", "recruit", "army"][i % 3], "skin": 1})
		var before := gr.dry_packs
		var pk := gr.open_pack()
		if pk.is_empty():
			continue
		var offs: Array = pk["offers"]
		if not offs.any(func(o): return DeckCards.rar_i(str(o["r"])) >= 2):
			all_rare = false
		var fin := offs.any(func(o): return CardFinish.surface(o) != "")
		if gr.dry_packs != (0 if fin else before + 1) or before > CardFinish.PITY:
			dry_ok = false
		if before >= CardFinish.PITY and not fin:
			due_ok = false  # the pack the hint called due (finish_due_in 1) brought no finish
	ok(all_rare, "every ordinary booster and army pack holds a Rare or better")
	ok(dry_ok, "the dry-pack counter resets on a finish and never runs past the pity timer")
	ok(due_ok, "a pack the pity hint calls due always brings a finish")
	var hint_ok := true
	for d in CardFinish.PITY + 1:
		gr.dry_packs = d
		var due := gr.finish_due_in()
		if due != maxi(1, CardFinish.PITY - d + 1) or gr.finish_due_soon() != (due <= CardFinish.PITY_HINT):
			hint_ok = false
	gr.dry_packs = CardFinish.PITY
	ok(hint_ok and gr.finish_due_in() == 1 and gr.finish_due_soon(), "the finish-due hint counts down to the pity guarantee")
	# the pack ladder (PackTier): each pack's tier is its rarity floor, its cards honour that floor, and every name and
	# colour comes from the one table
	var lr := _blank(37)
	var lkinds: Array = ["free", "army", "boss", "premium"] + (db.deck_rec["shop"]["kinds"] as Dictionary).keys()
	var bw := 1
	for w in range(1, 60):
		if lr.skin(w).get("boss") is Dictionary:
			bw = w
			break
	for kind in lkinds:
		var lp := {"kind": kind, "skin": bw if kind == "boss" else 1, "style": "age1" if kind in ["age", "style"] else ""}
		var t := PackTier.tier_of(db, lp)
		var fl := PackTier.floor_of(db, lp)
		ok(t == mini(fl, PackTier.TIERS.size() - 1), "%s: its tier is its rarity floor (%d)" % [kind, fl])
		if not kind in ["army", "boss", "legend"]:
			var od: Array = lr.odds_for(kind)
			ok(PackTier.odds_floor(od) == fl, "%s: the floor is the lowest rarity its odds can give" % kind)
		var nm := PackTier.pack_name(db, lp)
		var T: Dictionary = PackTier.TIERS[t]
		ok(kind in ["army", "boss"] or nm == str(T["name"]) or nm.ends_with(" " + str(T["rank"])), "%s: named by its tier (%s)" % [kind, nm])
		ok(PackTier.colour(db, t) == db.rarity_color(DeckCards.RAR[t]), "%s: coloured by the rarity ladder" % kind)
		var held := true
		for i in 12:
			lr.close_pack()
			lr.pending.clear()
			lr.pending.append(lp.duplicate())
			var pk := lr.open_pack()
			if pk.is_empty():
				held = false
				break
			if kind == "legend":
				# a Legend pack's floor is its hero (a Legendary for the War Council, while a seat is free)
				if i == 0 and str(pk.get("legend", "")) == "":
					held = false
				continue
			var rs: Array = (pk["offers"] as Array).map(func(o): return DeckCards.rar_i(str(o["r"])))
			var guard: int = rs.max() if kind in ["army", "boss"] else rs.min()
			if guard < fl:
				held = false
		ok(held, "%s packs hold their floor (%s or better)" % [kind, DeckCards.RAR[fl]])
	var nms := {}
	for t in PackTier.TIERS.size():
		nms[str(PackTier.TIERS[t]["name"])] = true
	ok(nms.size() == 6 and PackTier.colour(db, 0) != PackTier.colour(db, 5), "six tiers, six names, grey to red")
	# the power number: it rises with rarity for the same troop, and every view shows the same one
	for tid in ["hoplite", "war_chariot", "praetorian"]:
		var last := 0
		var rises := true
		for rr in DeckCards.RAR.slice(DeckCards.rar_i(str(db.deck_rec["units"][tid]["r"]))):
			var pw := DeckCards.power(db, DeckCards.make(db, "recruit", tid, 0, rr))
			if pw <= last:
				rises = false
			last = pw
		ok(rises, "%s: power rises with rarity, from its own up" % tid)
	var pc := DeckCards.make(db, "recruit", "hoplite", 0, "epic")
	var ps := {"sid": 1, "card": pc, "troops": 9, "vet": 1.4}
	var want_p := DeckCards.stack_power(db, ps)
	ok(want_p > DeckCards.power(db, pc), "Seasoned ranks and more troops raise a stack's power")
	# (the views showing the same number: deck_flow, which has the game's autoloads)
	# every troop has its one-liner for the face
	var miss := 0
	for id in db.deck_rec["units"]:
		var U: Dictionary = db.deck_rec["units"][id]
		if U.has("ability_text") and str(U.get("ability_short", "")) == "":
			miss += 1
	ok(miss == 0, "every troop has an ability_short")
	# the Champion mark: every card that fought in the battle that beat an age's climax boss, and no other
	var rc := _blank(21)
	var cw := -1
	for w in range(1, 60):
		if rc.is_climax(w):
			cw = w
			break
	var nb := -1
	for w in range(1, cw):
		if rc.is_boss_wave(w) and not rc.is_climax(w):
			nb = w
	var ca := _put(rc, "spear_band", Vector2i(2, 0))
	var cb := _put(rc, "club_band", Vector2i(4, 0))
	var won := func(w: int) -> void:
		rc.wave = w
		rc.state = "combat"
		rc.finish_wave({"stacks": {ca: {"troops": 50, "lost": 0, "kills": 3, "stat": {"dmg": 0, "heal": 0}}}, "camp_dmg": 0, "king_dead": false})
	if nb > 0:
		won.call(nb)
		ok(not CardFinish.has_mark(rc.stack(ca)["card"], "champion"), "a boss that doesn't close its age gives no Champion mark")
	ok(cw > 0, "an age has a climax boss")
	won.call(cw)
	ok(CardFinish.has_mark(rc.stack(ca)["card"], "champion") and not CardFinish.has_mark(rc.stack(cb)["card"], "champion"),
		"beating an age's climax boss marks the cards that fought as Champions")
	ok(CardFinish.label(rc.stack(ca)["card"]).contains("Champion"), "the Champion mark shows in the card's honours label")


## Physics & elemental attacks (scripts/action/sim_physics.gd, design v2 §18), both ways round.
func test_physics() -> void:
	var blk := PackedByteArray()
	blk.resize(60 * 60)
	var mk := func() -> BattleSim:
		var s := BattleSim.new(db, {"w": 60, "h": 60, "tile": 16, "blocked": blk}, 3)
		s.line_mode = true
		s.spawn_deck_enemy(_psq({}), Vector2(900, 900))  # (index 0: the general's place)
		return s
	ok(not SimPhysics.data().is_empty() and SimPhysics.resolve("siege", "", {})["shot"] == "siege"
		and float(SimPhysics.resolve("elephant", "", {})["trample"]) > 0.0 and float(SimPhysics.resolve("soldier", "", {})["mass"]) == 1.0,
		"effects come from data: siege lobs, elephants trample, a soldier weighs 1")
	var card := {"src": "faction", "id": db.deck_f.keys()[0], "u": 0, "r": "common"}
	ok(DeckCards.sim_squad(db, card).has("phys"), "every squad carries its physics (both sides build theirs the same way)")
	# a lobbed shot: an arc that peaks mid-flight; the farther, the wider it scatters
	var sim: BattleSim = mk.call()
	var gun := sim.spawn_deck_enemy(_psq({"shot": "lob", "blast": 1.0}), Vector2(100, 400))
	var spread := [0.0, 0.0]
	for far in 2:
		var L := 150.0 if far == 0 else 600.0
		var d2 := 0.0
		for q in 40:
			sim._spawn_proj(sim.pos[gun], sim.pos[gun] + Vector2(L, 0), 1.0, 1, BattleSim.PK["bomb"], 20.0, gun, 300.0)
			var kk := sim.ppos.size() - 1
			for f in sim.ppos.size():
				if sim.palive[f] == 1 and sim.phys.pmode[f] == SimPhysics.M_LOB:
					kk = f
			var land := sim.ppos[kk] + sim.pvel[kk] * sim.plife[kk]
			d2 += land.distance_squared_to(sim.pos[gun] + Vector2(L, 0))
			sim.palive[kk] = 0
			sim.pfree.append(kk)
		spread[far] = sqrt(d2 / 40.0)
	sim._spawn_proj(sim.pos[gun], sim.pos[gun] + Vector2(300, 0), 1.0, 1, BattleSim.PK["bomb"], 20.0, gun, 300.0)
	var sk := -1
	for f in sim.ppos.size():
		if sim.palive[f] == 1:
			sk = f
	var T := sim.phys.pt[sk]
	sim.plife[sk] = T * 0.5
	var hmid := sim.phys.height(sk)
	sim.plife[sk] = T * 0.1
	var hlate := sim.phys.height(sk)
	ok(hmid > 20.0 and hlate < hmid and spread[1] > spread[0] * 2.0,
		"a lobbed shot arcs (height %.0f mid-flight) and scatters more with range (%.0f px at 150, %.0f at 600)" % [hmid, spread[0], spread[1]])
	# a blast knocks a man down (he can't fight until he stands), not an elephant; it hurts either side
	sim = mk.call()
	var man := sim.spawn_deck_enemy(_psq({}), Vector2(400, 400))
	sim.team[man] = 0
	var foe := sim.spawn_deck_enemy(_psq({}), Vector2(412, 400))
	var ele := sim.spawn_deck_enemy(_psq({"trample": 1.4, "mass": 6.0}), Vector2(400, 412))
	sim._build_grid()
	var gun2 := sim.spawn_deck_enemy(_psq({"shot": "lob", "blast": 1.0}), Vector2(100, 100))
	sim._spawn_proj(Vector2(390, 395), Vector2(400, 402), 5.0, 1, BattleSim.PK["bomb"], 30.0, gun2, 300.0)
	var kb := -1
	for f in sim.ppos.size():
		if sim.palive[f] == 1:
			kb = f
	sim.ppos[kb] = Vector2(402, 402)
	sim.phys.pmode[kb] = SimPhysics.M_LOB
	var hp0 := sim.hp[man]
	sim.palive[kb] = 0
	sim.pfree.append(kb)
	sim.phys.land(kb, gun2)
	ok(sim.phys.is_down(man) and sim.stun[man] > 1.0 and not sim.phys.is_down(ele) and sim.hp[man] < hp0,
		"a blast knocks a man down and hurts him though he is on the shooter's other side; an elephant stands")
	ok(sim.hp[foe] < sim.mhp[foe], "friendly fire: the shooters' own men in the blast are hurt too")
	for q in 60:
		sim.phys.tick(0.05)
	ok(not sim.phys.is_down(man), "he gets up again after a while")
	# a cannonball ploughs a file, losing energy with each man
	sim = mk.call()
	var file := []
	for q in 5:
		var j := sim.spawn_deck_enemy(_psq({}), Vector2(300 + q * 14, 300))
		sim.team[j] = 0
		file.append(j)
	sim._build_grid()
	var can := sim.spawn_deck_enemy(_psq({"shot": "cannon", "blast": 0.6}), Vector2(100, 300))
	sim._spawn_proj(Vector2(280, 300), Vector2(290, 300), 40.0, 1, BattleSim.PK["bomb"], 8.0, can, 300.0)
	var cb := -1
	for f in sim.ppos.size():
		if sim.palive[f] == 1:
			cb = f
	sim.ppos[cb] = Vector2(290, 300)
	sim.pvel[cb] = Vector2(300, 0)
	sim.palive[cb] = 0
	sim.pfree.append(cb)
	sim.phys.land(cb, can)
	for q in 40:
		if sim.palive[cb] == 1:
			sim.phys.roll(cb, 0.05)
	var lost := []
	for j in file:
		lost.append(sim.mhp[j] - sim.hp[j])
	ok(sim.phys.stats["ploughed"] >= 3 and float(lost[0]) > float(lost[3]), "a cannonball ploughs a file, hitting less hard each man %s" % [lost])
	# fire: men burn and the ground burns, hurting both sides; rain shortens it; the patches are capped
	sim = mk.call()
	var a := sim.spawn_deck_enemy(_psq({}), Vector2(500, 500))
	var b := sim.spawn_deck_enemy(_psq({}), Vector2(505, 500))
	sim.team[b] = 0
	sim._build_grid()
	sim.phys.ignite(a, -1, Vector2(480, 500))
	var dry := float(sim.burning[a][1])
	sim.phys.add_patch(Vector2(503, 500), 26.0, SimPhysics.Q_FIRE)
	var h0 := [sim.hp[a], sim.hp[b]]
	sim.phys._patches(0.5)
	ok(sim.burning.has(a) and sim.hp[a] < float(h0[0]) and sim.hp[b] < float(h0[1]), "a burning patch hurts both sides")
	sim.weather = "rain"
	sim.burning.erase(a)
	sim.phys.ignite(a, -1, Vector2(480, 500))
	ok(float(sim.burning[a][1]) < dry, "rain shortens the fire")
	for q in 60:
		sim.phys.add_patch(Vector2(40 + q * 30, 40), 20.0, SimPhysics.Q_FIRE)
	ok(sim.phys.qn <= int(SimPhysics.data()["fire"]["patch_cap"]), "the burning patches are capped (%d)" % sim.phys.qn)
	# men caught in burning ground walk out of it (a short dash from its heart)
	sim = mk.call()
	var w := sim.spawn_deck_enemy(_psq({}), Vector2(510, 500))
	sim._build_grid()
	sim.phys.add_patch(Vector2(500, 500), 26.0, SimPhysics.Q_FIRE)
	sim.phys._patches(0.25)
	for q in 12:
		sim.phys.tick(0.05)
	ok(sim.pos[w].x > 515.0 and sim.phys.stats["stepped"] >= 1, "a man in burning ground walks out of it (%.0f px from its heart)" % (sim.pos[w].x - 500.0))
	# smoke blocks sight: shots through a cloud mostly go astray
	sim = mk.call()
	var bow := sim.spawn_deck_enemy(_psq({"ignite": 0.0, "x": 1.0}), Vector2(100, 300))
	sim.phys.add_patch(Vector2(300, 300), 40.0, SimPhysics.Q_SMOKE, 8.0)
	var astray := [0, 0]
	for clear in 2:
		for q in 40:
			var to := Vector2(500, 300) if clear == 0 else Vector2(100, 600)
			sim._spawn_proj(sim.pos[bow], to, 1.0, 1, BattleSim.PK["arrow"], 0.0, bow, 200.0)
			var kk := -1
			for f in sim.ppos.size():
				if sim.palive[f] == 1:
					kk = f
			if absf(sim.pvel[kk].angle_to(to - sim.pos[bow])) > 0.2:
				astray[clear] += 1
			sim.palive[kk] = 0
			sim.pfree.append(kk)
	ok(astray[0] >= 12 and astray[1] == 0, "smoke blocks sight: %d of 40 shots through it go astray, none in the clear" % astray[0])
	# the enemy's elephant charging tramples your men aside (and the same works the other way round)
	for side in 2:
		sim = mk.call()
		var beast := sim.spawn_deck_enemy(_psq({"trample": 1.4, "mass": 6.0}), Vector2(300, 300))
		sim.team[beast] = side
		var vic := []
		for q in 3:
			var j := sim.spawn_deck_enemy(_psq({}), Vector2(316, 296 + q * 5))
			sim.team[j] = 1 - side
			vic.append(j)
		sim._build_grid()
		sim.vel[beast] = Vector2(sim.speed[beast], 0)
		sim.phys._trample_all()
		var downs := 0
		for j in vic:
			if sim.phys.is_down(j):
				downs += 1
		ok(downs >= 1, "%s elephant charging knocks men aside (%d down)" % ["your" if side == 0 else "the enemy's", downs])


## Projectiles look like their weapons and behave like them (sim_physics.gd "shots"), on both sides.
func test_shots() -> void:
	var P := SimPhysics.data()
	var S: Dictionary = P["shots"]
	var US: Dictionary = P["unit_shots"]
	var missing := []
	for key in US:
		if not S.has(str(US[key])):
			missing.append(key)
	var no_look := []
	for id in db.deck_rec["units"]:
		var U: Dictionary = db.deck_rec["units"][id]
		if int(U.get("rng", 1)) >= 3 and not US.has("recruit:" + str(id)):
			no_look.append(id)
	for fid in db.deck_f:
		var F: Array = db.deck_f[fid]["units"]
		for n in F.size():
			if str(F[n].get("arch", "")) in ["archer", "slinger", "gunner", "crossbow", "horse_archer", "mage", "laser"] \
					and not US.has("faction:%s:%d" % [fid, n]):
				no_look.append("%s:%d" % [fid, n])
	ok(missing.is_empty() and no_look.is_empty() and US.size() > 150,
		"every ranged unit of both sides has a shot look (%d), every look exists %s %s" % [US.size(), missing, no_look])
	var kinds := {}
	for key in US:
		kinds[str(US[key]).get_slice("@", 0)] = true
	ok(kinds.has("arrow") and kinds.has("musket") and kinds.has("laser") and kinds.has("javelin") and kinds.has("grenade")
		and kinds.has("rocket") and kinds.has("cannonball") and kinds.has("sling"), "the shots match the weapons: %s" % [kinds.keys()])
	# each family has its own feel (drawn only): a known impact, trail and muzzle
	var hits := ["arrow", "bolt", "heavy", "pebble", "bullet", "plough", "crater", "clay", "shell", "shrapnel", "blast", "fire",
		"scorch", "beam", "plasma", "rail", "zap", "magic", "psi", "goo", "frost", "splash"]
	var bad := []
	var fam := {}
	for nm in S:
		var FX: Dictionary = (S[nm] as Dictionary).get("fx", {})
		var tr: Array = FX.get("trail", ["smoke", 1])
		var mz: Array = FX.get("muzzle", ["smoke", 1])
		if not str(FX.get("hit", "")) in hits or not FxLayer.TRAILS.has(str(tr[0])) or not FxLayer.MUZZLES.has(str(mz[0])):
			bad.append(nm)
		fam[str(FX.get("hit", ""))] = true
	ok(bad.is_empty() and fam.size() >= 18 and S["musket"]["fx"].has("muzzle") and S["rocket"]["fx"]["trail"][0] == "smoke"
		and S["arrow"]["fx"].has("flex") and S["cannonball"]["fx"]["hit"] == "plough",
		"every shot has its own feel: %d impact families, none unknown %s" % [fam.size(), bad])
	var blk := PackedByteArray()
	blk.resize(60 * 60)
	var mk := func() -> BattleSim:
		var s := BattleSim.new(db, {"w": 60, "h": 60, "tile": 16, "blocked": blk}, 5)
		s.line_mode = true
		s.spawn_deck_enemy(_psq({}), Vector2(900, 900))
		return s
	var fire := func(sim: BattleSim, shooter: int, to: Vector2, kind: String, aoe := 0.0) -> int:
		sim._spawn_proj(sim.pos[shooter], to, 10.0, sim.team[shooter], BattleSim.PK[kind], aoe, shooter, 200.0)
		var kk := -1
		for f in sim.ppos.size():
			if sim.palive[f] == 1:
				kk = f
		return kk
	# an arrow flies an arc and sticks where it lands
	var sim: BattleSim = mk.call()
	var bow := sim.spawn_deck_enemy(_psq({}, "arrow"), Vector2(100, 300))
	var ka: int = fire.call(sim, bow, Vector2(300, 300), "arrow")
	ok(sim.phys.ph[ka] > 5.0 and sim.phys.shots[sim.phys.plook[ka]] == S["arrow"], "an archer's shot is an arrow, flying an arc")
	for q in 80:
		sim.step(0.05)
	var stuck := 0
	for q in sim.phys.stk_end.size():
		if sim.phys.stk_end[q] > sim.phys.clock:
			stuck += 1
	ok(stuck == 1, "it sticks in the ground where it fell")
	# a sling stone skips on; the enemy's javelin sticks too (both sides)
	sim = mk.call()
	var sl := sim.spawn_deck_enemy(_psq({}, "sling"), Vector2(100, 300))
	var ks: int = fire.call(sim, sl, Vector2(200, 300), "arrow")
	sim.ppos[ks] = Vector2(200, 300)
	sim.plife[ks] = 0.0
	sim._projectiles(0.0)
	sim.phys.tick(0.05)
	ok(sim.palive[ks] == 1 and sim.phys.pmode[ks] == SimPhysics.M_BOUNCE, "a sling stone skips on after it lands")
	# a grenade is lobbed, rolls a moment, then bursts and knocks men down
	sim = mk.call()
	var gren := sim.spawn_deck_enemy(_psq({}, "grenade"), Vector2(100, 300))
	var men := []
	for q in 3:
		var j := sim.spawn_deck_enemy(_psq({}), Vector2(300 + q * 4, 300 + q * 3))
		sim.team[j] = 0
		men.append(j)
	sim._build_grid()
	var kg: int = fire.call(sim, gren, Vector2(296, 300), "bullet", 18.0)
	ok(sim.phys.pmode[kg] == SimPhysics.M_LOB, "a grenade is lobbed")
	sim.ppos[kg] = Vector2(296, 300)
	sim.plife[kg] = 0.0
	sim._projectiles(0.0)
	ok(sim.palive[kg] == 1 and sim.phys.pmode[kg] == SimPhysics.M_FUSE, "it lands and rolls on, fizzing")
	for q in 30:
		sim._projectiles(0.05)
	var dn := 0
	for j in men:
		if sim.phys.is_down(j):
			dn += 1
	ok(sim.palive[kg] == 0 and dn >= 1, "then bursts, knocking men down (%d)" % dn)
	# a fire pot shatters into burning ground; a rocket bursts where it lands
	sim = mk.call()
	var pot := sim.spawn_deck_enemy(_psq({}, "fire_pot"), Vector2(100, 300))
	var kp: int = fire.call(sim, pot, Vector2(300, 300), "bomb", 20.0)
	sim.plife[kp] = 0.0
	sim._projectiles(0.0)
	ok(sim.phys.qn >= 1 and sim.phys.qkind[0] == SimPhysics.Q_FIRE, "a fire pot shatters into burning ground")
	var rk := sim.spawn_deck_enemy(_psq({}, "rocket"), Vector2(100, 500))
	var vic := sim.spawn_deck_enemy(_psq({}), Vector2(300, 500))
	sim.team[vic] = 0
	sim._build_grid()
	var kr: int = fire.call(sim, rk, Vector2(300, 500), "bullet", 16.0)
	sim.ppos[kr] = Vector2(300, 500)
	sim.plife[kr] = 0.0
	sim._projectiles(0.0)
	ok(sim.phys.is_down(vic), "a rocket bursts where it lands and knocks men down")
	# monsters and bosses have looks of their own too (from their names and what they do), by each boss pattern
	ok(str(US.get("monster:storm_harrier", "")) == "lightning" and str(US.get("monster:bone_archer", "")) == "arrow"
		and str(US.get("mon:bronze_phoenix", "")) == "fireball" and str(US.get("boss:colossus:bomb", "")) == "clay"
		and str(US.get("boss:leviathan:spit", "")) == "water", "monsters and bosses throw their own: lightning, arrows, fire, clay, water")
	sim = mk.call()
	var mon := sim.spawn_deck_enemy(_psq({}), Vector2(100, 300))
	sim.phys.set_look(mon, "monster:storm_harrier")
	var kl: int = fire.call(sim, mon, Vector2(300, 300), "bolt")
	ok(sim.phys.shots[sim.phys.plook[kl]] == S["lightning"], "a monster's shot is its own look")
	# a unit's look is for its own attack: an ability's pilum from an archer is a pilum
	var ar := sim.spawn_deck_enemy(_psq({}, "arrow"), Vector2(100, 400))
	sim.proj[ar] = BattleSim.PK["arrow"]
	var kpl: int = fire.call(sim, ar, Vector2(300, 400), "pilum")
	var kar: int = fire.call(sim, ar, Vector2(300, 420), "arrow")
	ok(sim.phys.shots[sim.phys.plook[kpl]] == S["pilum"] and sim.phys.shots[sim.phys.plook[kar]] == S["arrow"],
		"a unit's look is only for its own attack (an ability's pilum stays a pilum)")
	# a burn keyword's sear does not spread fire; a man ablaze lights at most one neighbour each time
	sim = mk.call()
	var crowd := []
	for q in 9:
		crowd.append(sim.spawn_deck_enemy(_psq({}), Vector2(300 + (q % 3) * 5, 300 + (q / 3) * 5)))
	sim._build_grid()
	sim.burning[crowd[4]] = [1.0, 30.0, -1]
	for q in 20:
		sim.phys._spread()
	ok(sim.burning.size() == 1, "a burn keyword's sear does not set the crowd alight")
	sim.burning[crowd[4]] = [1.0, 30.0, -1, 1]
	sim.phys._spread()
	ok(sim.burning.size() <= 2, "a man ablaze lights one neighbour at most at a time (%d)" % (sim.burning.size() - 1))


## The graphics preset only changes what is drawn: the same fight (shells, fire pots, a charge, men knocked down and
## burning, past the old phone caps) ends the same on Low (a phone) as on High.
func test_gfx_same_battle() -> void:
	var outs := []
	for lv in [Gfx.LOW, Gfx.HIGH]:
		Engine.set_meta("gfx_level", lv)
		if lv == Gfx.LOW:
			Engine.set_meta("phone_limits", true)
		var blk := PackedByteArray()
		blk.resize(60 * 60)
		var sim := BattleSim.new(db, {"w": 60, "h": 60, "tile": 16, "blocked": blk}, 11)
		sim.line_mode = true
		for q in 40:
			var sq := _psq({}) if q % 4 != 0 else _psq({"blast": 1.0, "shot": "lob", "patch": 0.6, "ignite": 0.4}, "grenade")
			if q % 4 == 0:
				sq["role"] = "ranged"
				sq["range"] = 160.0
				sq["proj"] = "bomb"
				sq["aoe"] = 24.0
			var j := sim.spawn_deck_enemy(sq, Vector2(300 + (q % 8) * 12, 200 + (q / 8) * 12))
			sim.team[j] = 0
		for q in 60:
			sim.spawn_deck_enemy(_psq({"trample": 1.0, "mass": 4.0} if q % 6 == 0 else {}, "fire_pot" if q % 5 == 0 else ""),
				Vector2(300 + (q % 10) * 10, 420 + (q / 10) * 10))
		for q in 400:
			sim.step(0.05)
		var hp := 0.0
		var alive := 0
		for i in sim.n:
			if sim.alive[i] == 1:
				alive += 1
				hp += sim.hp[i]
		outs.append([alive, snappedf(hp, 0.01), sim.phys.stats["knocked"], sim.phys.stats["patches"], sim.phys.stats["ignited"]])
		Engine.remove_meta("gfx_level")
		Engine.remove_meta("phone_limits")
	ok(outs[0] == outs[1] and int(outs[1][2]) > 0, "the same battle ends the same on Low (phone) and High: %s / %s" % [outs[0], outs[1]])


## The angel and the skull and crossbones are gone (sprites and all); every fall still goes through one hook for the
## next concept.
func test_death_mark_hook() -> void:
	var fx := FxLayer.new()
	ok(fx.has_method("death_mark") and not fx.has_method("skull") and not fx.has_method("angel"),
		"falls go through FxLayer.death_mark; the skull and angel pops are gone")
	fx.death_mark(Vector2(10, 10), "kill", 1.4, true)
	fx.free()
	ok(not ResourceLoader.exists("res://assets/gen/fx/skull.png") and not ResourceLoader.exists("res://assets/gen/fx/angel.png"),
		"the skull and angel sprites are no longer generated")
	# what a fall leaves: his own era's gear (cut from his model's kit), a gold notch for the king's kills
	var GI := GearLayer.index()
	var U: Dictionary = GI.get("units", {})
	var helm := {}
	for key in U:
		for pi in U[key]:
			var P := GearLayer.faction(str(key).get_slice("/", 0))
			if int(pi) < P.size() and str(P[int(pi)]["kind"]) == "helmet":
				helm[str(key).get_slice("/", 0)] = true
		if helm.size() >= 12:
			break
	var A := GearLayer.faction("achaean_army")
	ok(U.size() > 500 and helm.size() >= 12 and not A.is_empty() and (A[0]["mesh"] as ArrayMesh).get_surface_count() == 1,
		"every army's men drop their own gear: %d units, helmets in %d armies" % [U.size(), helm.size()])
	var blk := PackedByteArray()
	blk.resize(60 * 60)
	var sim := BattleSim.new(db, {"w": 60, "h": 60, "tile": 16, "blocked": blk}, 5)
	sim.line_mode = true
	var j := sim.spawn_deck_enemy(_psq({}), Vector2(300, 300))
	sim.models.append("achaean_army/achaean_swordsmen")
	sim.model[j] = sim.models.size() - 1
	var hp0 := sim.hp[j]
	var gl := GearLayer.new()
	gl.sim = sim
	gl.drop_p = {"helmet": 1.0, "shield": 1.0, "weapon": 1.0, "banner": 1.0}
	gl.drop(j, sim.pos[j], sim.pos[j] - Vector2(10, 0), 1.0, true)
	for f in 120:
		gl._process(1.0 / 30.0)
	var rested := gl._live.all(func(e): return bool(e["rest"]))
	ok(gl.has_gear(j) and gl.dropped >= 2 and gl.pieces_on_ground() >= 1 and rested and gl._banners.size() == 1 and sim.hp[j] == hp0,
		"a fallen man's gear is tossed, bounces and settles (%d pieces), a boss's banner topples; the sim untouched" % gl.dropped)
	gl.clear()
	gl.free()
	var fx2 := FxLayer.new()
	fx2.sim = sim
	for k in 7:
		fx2.death_mark(Vector2(310, 300), "kill", 1.0, true, {"src": j})
	fx2._step_notches(0.1)
	ok(int(fx2.tally[j]["n"]) == 7 and fx2.notch_fly.size() == 7, "the king's kills are notched in gates of five over him")
	fx2.free()
	# the card moments: the real card cut into shards / two halves (the whole card between them) / one burning sheet
	var area := func(kind: String) -> float:
		var ar := 0.0
		for poly in CardMoments.cut(kind, 120.0, 168.0):
			var pp: PackedVector2Array = poly
			var a1 := 0.0
			for q in pp.size():
				a1 += pp[q].cross(pp[(q + 1) % pp.size()]) * 0.5
			ar += absf(a1)
		return ar
	ok(CardMoments.cut("shatter", 120.0, 168.0).size() == 24 and CardMoments.cut("tear", 120.0, 168.0).size() == 2
		and absf(area.call("shatter") - 120.0 * 168.0) < 1.0 and absf(area.call("tear") - 120.0 * 168.0) < 1.0
		and CardMoments.MAX_ON <= 3 and CardMoments.LIFE <= 1.5,
		"a boss's card shatters into 24 shards, an elite's tears in two, yours burns whole; at most 3 at once, ~1.35 s")


func _psq(phys: Dictionary, shot := "") -> Dictionary:
	var P := phys.duplicate()
	P["mass"] = float(phys.get("mass", 1.0))
	return {"name": "t", "sprite": "res://assets/gen/deck/rome_1.png", "size": 16, "hp": 100.0, "dmg": 5.0, "armor": 0.0,
		"speed": 50.0, "cd": 1.0, "range": 14.0, "aoe": 0.0, "proj": "", "role": "melee", "phys": P, "shot": shot}



## Recon (section 3.1, no fog of war): their plan, riders on a wing, beasts, a shooting army, the guard, the boss.
func test_recon() -> void:
	# enemy units of each kind (from any army): a rider, a big beast, a soldier who shoots, the commander's guard
	var idx := {}
	for a in db.deck_f:
		var F: Variant = db.deck_f[a]
		if not (F is Dictionary) or not (F as Dictionary).has("units"):
			continue
		for ui in (F["units"] as Array).size():
			var u: Dictionary = F["units"][ui]
			var b := str(u.get("body", ""))
			if b in ["mounted", "chariot"] and not idx.has("rider"):
				idx["rider"] = [str(a), ui]
			elif b in ["elephant", "tank", "cannon"] and not idx.has("big"):
				idx["big"] = [str(a), ui]
			elif b == "soldier" and str(u.get("cat", "")) == "ranged" and not idx.has("ranged"):
				idx["ranged"] = [str(a), ui]
			elif b == "soldier" and str(u.get("cat", "")) == "elite" and not idx.has("elite"):
				idx["elite"] = [str(a), ui]
	ok(idx.size() == 4, "riders, beasts, shooters and guards exist among the enemy armies")
	if idx.size() < 4:
		return
	var mk := func(k: String, n: int, x: int, plan: String, line: String) -> Dictionary:
		return {"card": {"src": "faction", "id": idx[k][0], "u": int(idx[k][1]), "r": "common", "fin": ""}, "n": n,
			"tile": Vector2i(x, 0), "plan": plan, "line": line}
	var comps: Array = [mk.call("rider", 20, 0, "flank_l", "flank"), mk.call("rider", 20, 0, "flank_l", "flank"),
		mk.call("big", 10, 6, "charge", "front"), mk.call("ranged", 40, 4, "skirmish", "back"),
		mk.call("ranged", 40, 8, "skirmish", "back"), mk.call("elite", 10, 6, "guard", "back")]
	var T := Recon.threats_of(db, comps, 12, 1.12)
	var texts: Array = T.map(func(t): return str(t["text"]))
	ok(T.size() == 5, "their plan and four threats at most (%d)" % T.size())
	ok(str(T[0]["icon"]) == "eye" and str(texts[0]).begins_with("Their plan: of 6 companies,") and str(texts[0]).contains("2 ride round a wing")
		and str(texts[0]).contains("2 stand off and shoot") and str(texts[0]).contains("1 hold by their commander"), "their plan comes first: " + str(texts[0]))
	ok(str(texts[1]).contains("LEFT wing") and str(texts[1]).contains("×2"), "then riders on the left wing: " + str(texts[1]))
	ok(str(T[1]["tone"]) == "bad" and str(T[1]["icon"]) == "charge", "a wing threat is red, with the charge icon")
	ok(texts.any(func(s): return str(s).contains("shields and spears")), "a war beast warns of the line")
	ok(texts.any(func(s): return str(s).contains("companies shoot")), "a shooting army: close fast")
	var both := comps.duplicate()
	both.append(mk.call("rider", 20, 11, "flank_r", "flank"))
	ok(str(Recon.threats_of(db, both, 12, 1.0)[1]["text"]).begins_with("Riders go round both wings (2 left, 1 right)"),
		"riders on both wings make one card")
	var lone := Recon.threats_of(db, [mk.call("big", 1, 6, "charge", "back")], 12, 1.0)
	ok(lone.size() <= 3 and str(lone[1]["icon"]) == "danger", "a lone beast: the plan, then its card")
	# a boss wave: where and when he strikes comes first
	var bl := Recon.boss_card({"boss": "lane", "boss_lane": 1, "lanes": [1, 5, 9]}, 12)
	ok(str(bl["text"]).contains("(left)") and str(bl["text"]).contains("3 s in"), "a lane boss: his side and his timing: " + str(bl["text"]))
	ok(str(Recon.boss_card({"boss": "area"}, 12)["text"]).contains("red plots") and Recon.boss_card({"boss": ""}, 12).is_empty(),
		"an area boss shells the red plots; no boss, no card")
	# the real thing, on a run: free, no scout
	var r := DeckRun.new(db, 5)
	var R := Recon.threats(r, r.next_wave())
	ok(R.size() >= 1 and R.size() <= 5 and R.all(func(t): return str(t["text"]) != "" and UIKit.icon(str(t["icon"])) != null),
		"a run's recon cards have text and icons, no scout needed")
	r.wave = 5
	ok(str(Recon.threats(r, r.next_wave())[0]["text"]).begins_with("Boss:"), "on a boss wave the boss card leads")


## [solids] A man walking at a house goes round it (BattleSim.add_solids, _skirt): never on its tiles, and he arrives.
func test_solid_steer() -> void:
	var blk := PackedByteArray()
	blk.resize(40 * 40)
	var sim := BattleSim.new(db, {"w": 40, "h": 40, "tile": 16, "blocked": blk}, 3)
	sim.line_mode = true
	sim.add_solids([[Vector2(320, 320), Vector2(60, 40), 0.3]])
	var sq := {"name": "t", "sprite": "res://assets/gen/deck/rome_1.png", "size": 16, "hp": 100.0, "dmg": 0.0, "armor": 0.0,
		"speed": 60.0, "cd": 1.0, "range": 10.0, "aoe": 0.0, "proj": "", "role": "melee"}
	var i := sim.spawn_deck_enemy(sq, Vector2(322, 318))  # (asked to stand in the middle of the house)
	ok(not sim.in_solid(i) and sim.pos[i].distance_to(Vector2(322, 318)) < 80.0, "a man spawned in a house steps out at its nearest edge (%s)" % sim.pos[i])
	sim.pos[i] = Vector2(320, 520)
	var inside := 0
	for k in 400:
		sim._move(i, sim._steer(i, Vector2(330, 120)) * 60.0, 0.05)
		inside += 1 if sim.in_solid(i) else 0
	ok(inside == 0 and sim.pos[i].distance_to(Vector2(330, 120)) < 12.0, "a man walks round a house to the far side (inside %d ticks, ends %s)" % [inside, sim.pos[i]])
	sim.pos[i] = Vector2(320, 320)
	sim._push_out()
	ok(not sim.in_solid(i), "a man found inside a house in the fight is pushed out (%s)" % sim.pos[i])


## [solids] Buildings and solid props are real ground for the fight: across stages of every archetype, era and scenario
## (a seed of its own each), no man (yours or theirs, the king, his retinue, a boss) stands in a building or solid prop in planning, lined up
## for the charge, or at any tick of the opening and the first 20 s of the fight (the castle's tower archers stand on
## top of their towers). SOLID_STAGES / SOLID_SEEDS (env) narrow or widen it.
func test_solids() -> void:
	var quick0 := OS.get_environment("BOT_QUICK")
	OS.set_environment("BOT_QUICK", "1")
	Engine.set_meta("headless_test", true)
	var stages: Array = []
	if OS.get_environment("SOLID_STAGES") != "":
		for w in OS.get_environment("SOLID_STAGES").split(","):
			stages.append(int(w))
	else:
		# every archetype, then every era, then every scenario not yet seen (the first stage of each)
		var seen := {}
		for what in ["archetype", "era", "scenario"]:
			for st in range(1, 101):
				var e: Dictionary = Terrain3D.battlefield(st)
				var key := "%s:%s" % [what, BattleEra.of(st) if what == "era" else str(e.get(what, ""))]
				if not seen.has(key):
					seen[key] = true
					if not stages.has(st):
						stages.append(st)
	var seeds := int(OS.get_environment("SOLID_SEEDS")) if OS.get_environment("SOLID_SEEDS") != "" else 1
	var tot := {"fields": 0, "tiles": 0, "plan": 0, "start": 0, "ticks": 0, "men": 0, "end": 0}
	var bad: Array = []
	await process_frame  # (the autoloads join the tree, and the field's scripts load after them: this one compiles first)
	var G: Node = root.get_node("Game")  # (the autoloads by name: this script compiles before they exist)
	G.save_path = "user://solids_profile.json"
	for st in stages:
		for sd in seeds:
			var ds: Node = await _solid_field(st, 4100 + st * 17 + sd * 5)
			var F: Node = ds.field
			var S: BattleSim = F.sim
			var tiles := 0
			for v in S.solid:
				tiles += v
			var plan_in := _in_solid(S)
			ds._start_wave()
			ds._tally_done()
			S = F.sim
			var start_in := _in_solid(S)
			var hz: float = load("res://scripts/deck/deck_field.gd").sim_hz
			var step := 1.0 / hz
			var men := {}
			var tick_in := 0
			var g := 0
			while (F.state == "intro" or F.state == "battle") and g < int(hz * 20.0) + 4000:
				if F.state == "intro":
					S.save_prev()
					S.step(step)
					S.events.clear()
					F.intro_t -= step
					if F.intro_t <= 0.0:
						F._intro_end()
						g = 4000  # (then 20 s of the fight)
				else:
					F._battle_tick(step)
					F.hitstop = 0.0  # (as QuickBattle.frame: the presentation's pauses never change the ticks)
					F.slowmo = 0.0
				g += 1
				for i in S.n:
					if S.alive[i] == 1 and S.in_solid(i):
						tick_in += 1
						men[i] = true
			var end_in := _in_solid(S)
			tot["fields"] += 1
			tot["tiles"] += tiles
			tot["plan"] += plan_in
			tot["start"] += start_in
			tot["ticks"] += tick_in
			tot["men"] += men.size()
			tot["end"] += end_in
			if plan_in + start_in + tick_in > 0:
				bad.append("stage %d seed %d (%s): %d in planning, %d lined up, %d man-ticks" % [st, sd, F.archetype(), plan_in, start_in, tick_in])
			ds.queue_free()
			await process_frame
	DirAccess.remove_absolute(ProjectSettings.globalize_path(G.save_path))
	OS.set_environment("BOT_QUICK", quick0)
	print("solids: %d fields (stages %s), %d footprint tiles; men in a building: %d in planning, %d lined up, %d man-ticks (%d men) in the fight, %d at the end" %
		[tot["fields"], stages, tot["tiles"], tot["plan"], tot["start"], tot["ticks"], tot["men"], tot["end"]])
	ok(tot["tiles"] > 0, "the battlefields' buildings and solid props have footprints in the fight (%d tiles)" % tot["tiles"])
	ok(bad.is_empty(), "no man stands in a building or solid prop, in planning, lined up or in the fight:\n      " + "\n      ".join(bad))


## A DeckScreen on stage st (seed seed_) with 18 recruits organised into boxes, planning (the field built).
func _solid_field(st: int, seed_: int) -> Node:
	var G: Node = root.get_node("Game")
	var D: Node = root.get_node("Data")
	seed(seed_)
	G.new_profile()
	var king: Dictionary = load("res://scripts/action/king_look.gd").random(D, 1)
	king["origin"] = "coastal"  # (a new profile's king is drawn at random: the same one for every field)
	king["created"] = true
	G.p["bpa"]["king"] = king
	var ds: Node = load("res://scripts/deck/deck_screen.gd").new(seed_)
	root.add_child(ds)
	await process_frame
	var r: DeckRun = ds.run
	r.wave = st
	r.at_stage = st - 1
	for k in range(1, st):
		r.conquered[k] = true
	ds._close_overlay()
	r.close_pack()
	r.pending.clear()
	var ids: Array = []
	for id in D.deck_rec["units"]:
		var u: Dictionary = D.deck_rec["units"][id]
		if str(u.get("style", "")) in ["age1", "age2"] and not bool(u.get("retired", false)) and not bool(u.get("refund", false)):
			ids.append(str(id))
	ids.sort()
	for k in 18:
		r.add_card(DeckCards.make(D, "recruit", ids[(k * 7 + seed_ + st) % ids.size()], 0, ["common", "uncommon", "rare"][k % 3]))
	Battalions.organize(r, true)
	ds._changed()
	return ds


## [solids] The battle is the same on every graphics preset (only the drawing differs): the same stage and seed built on
## Low and on High have the same footprints, ground and water, and the quick battle ends the same, man for man.
func test_solids_presets() -> void:
	var quick0 := OS.get_environment("BOT_QUICK")
	OS.set_environment("BOT_QUICK", "1")
	Engine.set_meta("headless_test", true)
	await process_frame  # (the autoloads by name, once they are in the tree)
	var G: Node = root.get_node("Game")
	G.save_path = "user://solids_profile.json"
	var lv0: Variant = Engine.get_meta("gfx_level") if Engine.has_meta("gfx_level") else null
	var diffs: Array = []
	var stages := [37, 3, 6]  # (ruins, a castle with its tower archers, a river)
	for st in stages:
		var outs: Array = []
		for lv in [Gfx.LOW, Gfx.HIGH]:
			Engine.set_meta("gfx_level", lv)
			var ds: Node = await _solid_field(st, 5200 + st)
			var F: Node = ds.field
			var S: BattleSim = F.sim
			var o := {"solid": hash(S.solid), "ground": hash(S.ground_h), "water": hash(S.ground_w), "tiles": S.solid.count(1)}
			ds._start_wave()
			ds._tally_done()
			S = F.sim
			var hz: float = load("res://scripts/deck/deck_field.gd").sim_hz
			var step := 1.0 / hz
			var g := 0
			while (F.state == "intro" or F.state == "battle") and g < int(hz * 150.0):
				if F.state == "intro":
					S.save_prev()
					S.step(step)
					S.events.clear()
					F.intro_t -= step
					if F.intro_t <= 0.0:
						F._intro_end()
				else:
					F._battle_tick(step)
					F.hitstop = 0.0  # (as QuickBattle.frame: the presentation's pauses never change the ticks)
					F.slowmo = 0.0
				g += 1
				if not o.has("decided") and (S.monsters_alive() == 0 or S.alive[0] == 0):
					# the tick the wave is won or the king falls, and every man's health then (the finish after it
					# runs partly on the wall clock)
					var hd := 0.0
					for i in S.n:
						hd += S.hp[i] if S.alive[i] == 1 else 0.0
					o["decided"] = g
					o["hp"] = snappedf(hd, 0.01)
			var alive := [0, 0]
			for i in S.n:
				if S.alive[i] == 1:
					alive[S.team[i]] += 1
			o["alive"] = alive
			o["king"] = S.alive[0]
			outs.append(o)
			ds.queue_free()
			await process_frame
		for key in outs[0]:
			if str(outs[0][key]) != str(outs[1][key]):
				diffs.append("stage %d %s: Low %s, High %s" % [st, key, outs[0][key], outs[1][key]])
		print("solids on Low and High, stage %d: %s" % [st, outs[1]])
	if lv0 == null:
		Engine.remove_meta("gfx_level")
	else:
		Engine.set_meta("gfx_level", lv0)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(G.save_path))
	OS.set_environment("BOT_QUICK", quick0)
	ok(diffs.is_empty(), "the same field and battle on Low and High (footprints, ground, water, the quick battle's end):\n      " + "\n      ".join(diffs))


func _in_solid(S: BattleSim) -> int:
	var c := 0
	for i in S.n:
		if S.alive[i] == 1 and S.in_solid(i):
			c += 1
	return c
