extends SceneTree
## Headless test runner: godot --headless --path . --script tests/run_tests.gd
## Exits with code 1 if any check fails.

var failures := 0
var checks := 0
var db: DataDB


func check(cond: bool, msg: String) -> void:
	checks += 1
	if not cond:
		failures += 1
		printerr("FAIL: " + msg)


func _init() -> void:
	db = DataDB.new()
	test_data()
	test_pack_odds_and_determinism()
	test_battle_determinism()
	test_battle_balance()
	test_leader_rules()
	test_world_gen()
	test_profile_flow()
	print("%d checks, %d failures" % [checks, failures])
	db.free()
	quit(1 if failures > 0 else 0)


func test_data() -> void:
	check(db.types.size() == 24, "24 card types (got %d)" % db.types.size())
	for tid in db.types:
		var t: Dictionary = db.types[tid]
		check(db.cards["abilities"].has(t["ability"]), tid + " has a known ability")
		check(db.cards["leader_abilities"].has(t["leader"]), tid + " has a known leader ability")
		check(FileAccess.file_exists("res://assets/gen/units/%s.png" % tid), tid + " has a sprite")


func test_pack_odds_and_determinism() -> void:
	for f in ["marsh", "frost", "steppe", "kiln", "crown"]:
		for tier in db.world["pack_tiers"]:
			var od := PackRules.odds(db, f, tier)
			var s := 0.0
			for r in od:
				s += float(od[r])
			check(absf(s - 1.0) < 0.001, "odds sum to 1 for %s/%s" % [f, tier])
	var pack := {"uid": 1, "f": "frost", "tier": "night", "seed": 12345}
	var a := PackRules.open_pack(db, pack, 100)
	var b := PackRules.open_pack(db, pack, 100)
	check(JSON.stringify(a) == JSON.stringify(b), "same pack seed gives the same army")
	var size: Array = db.tier("night")["size"]
	check(a["cards"].size() >= int(size[0]) and a["cards"].size() <= int(size[1]), "pack size within range")
	var holos := 0
	for c in a["cards"]:
		if c["holo"]:
			holos += 1
	check(holos <= 1, "at most one holo leader per pack")
	# Leader rate over many packs roughly follows the tier's holo chance.
	var led := 0
	for i in 400:
		if not PackRules.leader_of(PackRules.open_pack(db, {"uid": i, "f": "marsh", "tier": "field", "seed": i * 7919}, 0)).is_empty():
			led += 1
	check(led > 100 and led < 190, "field packs have a leader ~35%% of the time (got %d/400)" % led)


func _greedy(br: BattleRules) -> Array:
	var plays: Array = []
	var target := -1
	if not br.intents.is_empty():
		target = int(br.intents[0]["i"])
	var ranked := br.hand.duplicate()
	ranked.sort_custom(func(x, y): return int(br.fighter(0, x)["atk"]) > int(br.fighter(0, y)["atk"]))
	for i in ranked.slice(0, br.plays_allowed()):
		plays.append({"i": i, "target": target})
	return plays


func _fight(player: Dictionary, enemy: Dictionary, seed_value: int) -> BattleRules:
	var br := BattleRules.new()
	br.setup(db, [player], enemy, seed_value)
	while not br.is_over():
		br.start_round()
		if br.has_leader(0) and br.round_no == 1:
			br.use_command(-1)
		br.resolve(_greedy(br))
	return br


func test_battle_determinism() -> void:
	var starter := PackRules.starter_army(db, 1, 5)
	var enemy := WorldGen.enemy_army(db, {"f": "frost", "tier": "field", "seed": 77, "cap": 4})
	var a := _fight(starter.duplicate(true), enemy.duplicate(true), 99)
	var b := _fight(starter.duplicate(true), enemy.duplicate(true), 99)
	check(JSON.stringify(a.outcome()) == JSON.stringify(b.outcome()), "battles are deterministic for a seed")
	check(a.round_no <= BattleRules.MAX_ROUNDS, "battle lasts at most 3 rounds")


func test_battle_balance() -> void:
	var wins_weak := 0
	var wins_hard := 0
	var deaths := 0
	for i in 200:
		var starter := PackRules.starter_army(db, 1, i)
		var weak := WorldGen.enemy_army(db, {"f": ["frost", "steppe", "kiln", "marsh"][i % 4], "tier": "field", "seed": i * 31 + 1, "cap": 3})
		var br := _fight(starter, weak, i)
		if br.player_won():
			wins_weak += 1
		deaths += br.outcome()["dead"].size()
		var hard := WorldGen.enemy_army(db, {"f": "kiln", "tier": "camp", "seed": i * 17 + 3, "cap": 9})
		if _fight(PackRules.starter_army(db, 1, i), hard, i).player_won():
			wins_hard += 1
	print("balance: starter beats weak edge band %d/200 (avg %.2f deaths), beats camp guard %d/200" % [wins_weak, deaths / 200.0, wins_hard])
	check(wins_weak >= 150, "starter army usually beats a weak edge band")
	check(wins_hard <= 120, "camp guards are a real threat to a starter army")
	check(deaths / 200.0 < 2.0, "edge fights cost under 2 cards on average")


func test_leader_rules() -> void:
	var led := PackRules.starter_army(db, 1, 3)
	led["cards"][0]["holo"] = true
	var br := BattleRules.new()
	br.setup(db, [led], WorldGen.enemy_army(db, {"f": "marsh", "tier": "field", "seed": 5, "cap": 3}), 1)
	br.start_round()
	check(br.plays_allowed() == 2, "a living leader allows 2 plays")
	var ev := br.use_command(-1)
	check(not ev.is_empty() and ev[0]["e"] == "command", "leader command resolves")
	check(br.use_command(-1).is_empty(), "leader command is once per battle")
	var plain := BattleRules.new()
	plain.setup(db, [PackRules.starter_army(db, 1, 3)], WorldGen.enemy_army(db, {"f": "marsh", "tier": "field", "seed": 5, "cap": 3}), 1)
	plain.start_round()
	check(plain.plays_allowed() == 1, "a leaderless army plays 1 card")
	# Retreat always costs exactly one card.
	var r := BattleRules.new()
	r.setup(db, [PackRules.starter_army(db, 1, 3)], WorldGen.enemy_army(db, {"f": "kiln", "tier": "camp", "seed": 5, "cap": 8}), 1)
	r.start_round()
	r.retreat()
	check(r.outcome()["dead"].size() == 1 and r.result == "retreat", "retreat loses exactly one card")


func test_world_gen() -> void:
	var w1 := WorldGen.generate(db, 4242)
	var w2 := WorldGen.generate(db, 4242)
	check(w1["tiles"] == w2["tiles"], "world tiles are deterministic")
	check(JSON.stringify(w1["sites"]) == JSON.stringify(w2["sites"]), "world sites are deterministic")
	var start := Vector2(w1["start"][0], w1["start"][1])
	check(WorldGen.walkable(w1, start), "start is on land")
	var kinds := {}
	for s in w1["sites"]:
		kinds[s["kind"]] = kinds.get(s["kind"], 0) + 1
		check(WorldGen.walkable(w1, Vector2(s["pos"][0], s["pos"][1])), "site %s on land" % s["id"])
	check(kinds.get("cache", 0) >= 15, "plenty of buried packs (%d)" % kinds.get("cache", 0))
	check(kinds.get("night", 0) >= 5, "night packs exist")
	check(kinds.get("camp", 0) >= 5, "guarded camps exist")
	var first := Vector2(w1["sites"][0]["pos"][0], w1["sites"][0]["pos"][1])
	check(first.distance_to(start) < 260.0, "a first pack is a short walk from home (%.0f px)" % first.distance_to(start))
	for seed_value in [1, 2, 3, 99, 31337]:
		var w := WorldGen.generate(db, seed_value)
		check(WorldGen.walkable(w, Vector2(w["start"][0], w["start"][1])), "start on land for seed %d" % seed_value)


func test_profile_flow() -> void:
	var gs := GameState.new()
	gs.db = db
	gs.save_path = "user://test_profile.json"
	gs.new_profile()
	check(gs.p["village"]["armies"].size() == 1, "fresh profile has one starter army")
	check(gs.p["village"]["armies"][0]["cards"].size() == 6, "starter army has 6 cards")
	check(gs.village_tier() == 0, "village starts as a campfire")
	var starter_id := int(gs.p["village"]["armies"][0]["id"])
	gs.p["village"]["storehouse"].append({"uid": 555, "f": "marsh", "tier": "field", "seed": 9})
	gs.start_expedition([starter_id], [555], 777)
	check(gs.in_expedition() and gs.field_armies().size() == 1, "expedition starts with the chosen army")
	check(gs.expd()["satchel"].size() == 1, "pack moved into the satchel")
	# Open in the field, then reload: the army exists once and the pack is gone.
	var army := gs.open_satchel_pack(555, Vector2(10, 10))
	check(not army.is_empty(), "satchel pack opens in the field")
	check(gs.village_tier() == 1, "opening a pack grows the village to tents")
	var gs2 := GameState.new()
	gs2.db = db
	gs2.save_path = gs.save_path
	gs2.load_or_new()
	check(gs2.field_armies().size() == 2, "opened army survives a reload")
	check(gs2.expd()["satchel"].is_empty(), "opened pack can't be opened twice after reload")
	check(gs2.open_satchel_pack(555, Vector2.ZERO).is_empty(), "second open of the same pack fails")
	# A battle kills a card permanently and it goes on the memorial.
	var victim: Dictionary = gs2.field_armies()[0]["cards"][0]
	var res := gs2.apply_battle({"won": true, "dead": [{"uid": victim["uid"]}], "survivors": [], "armor": {}, "enemy_dead": 2}, "fell to raiders")
	check(res == "ok", "battle applied")
	check(gs2.p["memorial"].size() == 1 and gs2.p["memorial"][0]["n"] == victim["n"], "fallen card is on the memorial")
	# Bring the opened army home: it is safe in the village.
	var home_id := int(gs2.field_armies()[1]["id"])
	check(gs2.return_home(home_id) == "ok", "army walks home")
	check(not gs2.find_village_army(home_id).is_empty(), "returned army lives in the village")
	# Wipe out the last field army: the expedition is lost, the village survives.
	var last: Dictionary = gs2.field_armies()[0]
	var dead: Array = []
	for c in last["cards"]:
		dead.append({"uid": c["uid"]})
	check(gs2.apply_battle({"won": false, "dead": dead, "survivors": [], "armor": {}}, "overrun") == "lost", "losing every army ends the expedition")
	check(not gs2.in_expedition(), "expedition cleared after defeat")
	check(not gs2.find_village_army(home_id).is_empty(), "village armies survive a lost expedition")
	check(gs2.p["village"]["abandoned"] == 1, "the wiped army's dwelling is abandoned")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(gs.save_path))
	gs.free()
	gs2.free()
