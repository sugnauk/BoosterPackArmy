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
	test_pack_round2()
	test_battle_round2()
	test_world_round2()
	test_profile_round2()
	test_economy()
	print("%d checks, %d failures" % [checks, failures])
	db.free()
	quit(1 if failures > 0 else 0)


func test_data() -> void:
	check(db.types.size() == 30, "30 card types (got %d)" % db.types.size())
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
	# Every pack has exactly one leader, and it is the last card.
	var all_led := true
	var foil := 0
	var holo := 0
	var total := 0
	var small := 99
	var big := 0
	for i in 600:
		var pk := PackRules.open_pack(db, {"uid": i, "f": "marsh", "tier": "field", "seed": i * 7919}, 0)
		var leads := 0
		for c in pk["cards"]:
			total += 1
			if c["lead"]:
				leads += 1
			if c["fin"] == "foil":
				foil += 1
			elif c["fin"] == "holo":
				holo += 1
		small = mini(small, pk["cards"].size())
		big = maxi(big, pk["cards"].size())
		if leads != 1 or not pk["cards"][-1]["lead"]:
			all_led = false
	check(all_led, "every pack has exactly one leader, dealt last")
	check(small == 4 and big == 7, "buried packs hold 4-7 cards (saw %d-%d)" % [small, big])
	check(absf(float(foil) / total - 0.08) < 0.025, "about 8%% of cards are foil (%.3f)" % (float(foil) / total))
	check(absf(float(holo) / total - 0.03) < 0.015, "about 3%% of cards are holo (%.3f)" % (float(holo) / total))
	var cmax := 0
	for i in 300:
		cmax = maxi(cmax, PackRules.open_pack(db, {"uid": i, "f": "crown", "tier": "crown", "seed": i * 31}, 0)["cards"].size())
	check(cmax == 10, "the best packs reach 10 cards")
	var plain := {"t": "reed_shield", "fin": ""}
	var foil_c := {"t": "reed_shield", "fin": "foil"}
	var holo_c := {"t": "reed_shield", "fin": "holo"}
	var sp := BattleRules.card_stats(db, plain)
	check(BattleRules.card_stats(db, foil_c)["atk"] == sp["atk"] + 1, "foil cards get +1 ATK")
	check(BattleRules.card_stats(db, holo_c)["atk"] == sp["atk"] + 1 and BattleRules.card_stats(db, holo_c)["hp"] == sp["hp"] + 2, "holo cards get +1 ATK and +2 HP")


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
	check(wins_weak >= 140, "starter army usually beats a weak edge band (70%+)")
	check(wins_hard <= 120, "camp guards are a real threat to a starter army")
	check(deaths / 200.0 < 2.0, "edge fights cost under 2 cards on average")


func test_leader_rules() -> void:
	var led := PackRules.starter_army(db, 1, 3)
	led["cards"][0]["lead"] = true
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


# ------------------------------------------------------------------ round 2
func _army_of(tids: Array, lead_first := false, extra := {}) -> Dictionary:
	var cards: Array = []
	for i in tids.size():
		cards.append({"uid": 500 + i, "t": tids[i], "n": "C%d" % i, "lead": lead_first and i == 0, "fin": "", "sc": 0, "b": 0, "k": 0})
	var a := {"id": 77, "name": "Test", "faction": db.type_def(tids[0])["faction"], "cards": cards, "morale": 60, "trait": "hardy"}
	a.merge(extra, true)
	return a


func test_pack_round2() -> void:
	var base := {"uid": 1, "f": "kiln", "tier": "camp", "seed": 4321}
	var fine := PackRules.open_pack(db, base, 0)
	var torn_pk := base.duplicate()
	torn_pk["cond"] = "torn"
	check(PackRules.open_pack(db, torn_pk, 0)["cards"].size() == maxi(4, fine["cards"].size() - 1), "a torn pack holds one card fewer (never under 4)")
	check(PackRules.odds(db, "kiln", "camp", "bloodied")["rare"] > PackRules.odds(db, "kiln", "camp")["rare"], "bloodied packs favour rare cards")
	var dew_pk := base.duplicate()
	dew_pk["cond"] = "dew"
	check(absf(float(PackRules.finish_odds(db, dew_pk)["holo"]) - 2.0 * float(PackRules.finish_odds(db, base)["holo"])) < 0.001, "moon-dewed packs double foil and holo chances")
	var cursed := PackRules.open_pack(db, {"uid": 2, "f": "marsh", "tier": "cursed", "seed": 99}, 0)
	var top := 0
	for c in cursed["cards"]:
		top = maxi(top, DataDB.RARITIES.find(db.type_def(c["t"])["rarity"]))
	check(top >= 3, "cursed packs guarantee an epic or better")
	check(cursed.get("cursed", false) and cursed["trait"] == "cowardly" and int(cursed["morale"]) == 20, "cursed armies arrive cowardly and shaken")
	var legend := PackRules.open_pack(db, {"uid": 3, "f": "tide", "tier": "legend", "seed": 5, "legend": "deep_leviathan"}, 0)
	check(legend["cards"][-1]["t"] == "deep_leviathan" and legend["cards"][-1]["lead"], "a legend's pack holds the legend as its leader")
	var gilded := 0
	var traits := {}
	for i in 600:
		var a := PackRules.open_pack(db, {"uid": i, "f": "steppe", "tier": "field", "seed": i * 31 + 7}, 0)
		traits[a["trait"]] = true
		for c in a["cards"]:
			if c.get("gild", false):
				gilded += 1
	check(gilded > 5 and gilded < 120, "gilded cards are rare (~1%%): %d" % gilded)
	check(traits.size() == db.world["traits"].size(), "every army trait can roll")
	# Succession: a fallen leader's place goes to the most seasoned survivor.
	var a := _army_of(["reed_shield", "rain_bow", "mill_sling"])
	a["cards"][1]["b"] = 4
	a["cards"][2]["b"] = 2
	var heir := PackRules.succession(a)
	check(not heir.is_empty() and heir["uid"] == a["cards"][1]["uid"] and PackRules.acting_leader_of(a)["uid"] == heir["uid"], "the most seasoned card becomes acting leader")
	check(PackRules.succession(_army_of(["reed_shield", "rain_bow"])).is_empty(), "green armies stay leaderless")
	check(PackRules.composition(db, _army_of(["reed_shield", "rain_bow", "mill_sling"])) == "pure", "one faction is pure-blood")
	check(PackRules.composition(db, _army_of(["reed_shield", "raven_raider", "kiln_watch"])) == "motley", "three factions is a motley crew")


func _atk_of(br: BattleRules, side: int, tid: String) -> int:
	for f in br.sides[side]["f"]:
		if f["t"] == tid:
			return int(f["atk"])
	return -1


func test_battle_round2() -> void:
	var enemy := _army_of(["kiln_watch", "glaze_sling", "kiln_watch"])
	var plain := BattleRules.new()
	plain.setup(db, [_army_of(["horse_archer", "bog_lurker", "dire_wolf"])], enemy, 1, {})
	var steppe := BattleRules.new()
	steppe.setup(db, [_army_of(["horse_archer", "bog_lurker", "dire_wolf"])], enemy, 1, {"terrain": "steppe"})
	check(_atk_of(steppe, 0, "horse_archer") == _atk_of(plain, 0, "horse_archer") + 1, "mounted cards gain +1 ATK on the steppe")
	var marsh := BattleRules.new()
	marsh.setup(db, [_army_of(["horse_archer", "bog_lurker", "dire_wolf"])], enemy, 1, {"terrain": "marsh"})
	check(_atk_of(marsh, 0, "bog_lurker") == _atk_of(plain, 0, "bog_lurker") - 1, "heavy monsters lose 1 ATK in marsh mud")
	var night := BattleRules.new()
	night.setup(db, [_army_of(["horse_archer", "bog_lurker", "dire_wolf"])], enemy, 1, {"night": true})
	check(_atk_of(night, 0, "dire_wolf") == _atk_of(plain, 0, "dire_wolf") + 1, "night creatures hit harder after dark")
	var amb := BattleRules.new()
	amb.setup(db, [PackRules.starter_army(db, 1, 3)], enemy, 3, {"ambush": "player"})
	var ev := amb.start_round()
	check(not ev.is_empty() and ev[0]["e"] == "ambush" and amb.cancelled.size() == amb.intents.size(), "ambushing an enemy wins a free first round")
	var ambd := BattleRules.new()
	ambd.setup(db, [PackRules.starter_army(db, 1, 3)], enemy, 3, {"ambush": "enemy"})
	var ev2 := ambd.start_round()
	var hit := false
	for x in ev2:
		if x["e"] == "dmg":
			hit = true
	check(hit, "being ambushed costs you an opening volley")
	var cb := BattleRules.new()
	cb.setup(db, [_army_of(["reed_shield", "rain_bow", "reed_shield"], true)], enemy, 3, {})
	check(cb.combo_for(0, 1).get("name", "") == "Shield and Bow", "guard + volley is the Shield and Bow combo")
	check(cb.combo_for(0, 2).get("name", "").contains("Marshlands"), "two cards of a faction make a faction combo")
	var boss_army := enemy.duplicate(true)
	boss_army["boss"] = "double"
	var dbl := BattleRules.new()
	dbl.setup(db, [PackRules.starter_army(db, 1, 3)], boss_army, 3, {})
	dbl.start_round()
	check(dbl.intents.size() == 2, "a Two Hands warlord always acts twice")
	var refl := BattleRules.new()
	var rb := enemy.duplicate(true)
	rb["boss"] = "reflect"
	refl.setup(db, [PackRules.starter_army(db, 1, 3)], rb, 3, {})
	refl.start_round()
	var refl_ev := refl.resolve([{"i": refl.hand[0], "target": 0}])
	var reflected := false
	for x in refl_ev:
		if x["e"] == "boss" and x["rule"] == "reflect":
			reflected = true
	check(reflected, "a Mirror Shield warlord reflects the first hit")
	var inf := BattleRules.new()
	inf.setup(db, [_army_of(["rain_bow"])], _army_of(["frost_troll", "frost_troll", "frost_troll"]), 3, {"infirmary": true})
	BattleRules.autoplay(inf)
	check(inf.saved_uid >= 0, "the infirmary saves the first card that would die")
	var big := BattleRules.new()
	var strong := _army_of(["frost_troll", "frost_troll", "frost_troll", "clay_golem"], true)
	big.setup(db, [strong], _army_of(["rain_bow", "reed_shield"]), 5, {})
	BattleRules.autoplay(big)
	check(big.player_won() and not big.capturable().is_empty(), "a big win offers prisoners to capture")
	var cow := BattleRules.new()
	var coward := PackRules.starter_army(db, 1, 3)
	coward["trait"] = "cowardly"
	cow.setup(db, [coward], enemy, 3, {})
	cow.start_round()
	cow.retreat()
	check(cow.outcome()["dead"].is_empty(), "cowardly armies retreat without loss")
	var th := BattleRules.threat(db, [strong], _army_of(["rain_bow", "reed_shield"]), {}, 8)
	check(th["label"] == "Easy", "the threat preview calls a mismatch Easy")
	var th2 := BattleRules.threat(db, [_army_of(["rain_bow"])], _army_of(["frost_troll", "frost_troll", "clay_golem"]), {}, 8)
	check(th2["label"] == "Deadly", "the threat preview calls a hopeless fight Deadly")
	var auto := BattleRules.new()
	auto.setup(db, [PackRules.starter_army(db, 1, 3)], enemy, 9, {})
	BattleRules.autoplay(auto)
	check(auto.is_over(), "auto-play always finishes a battle")


func test_world_round2() -> void:
	var w := WorldGen.generate(db, 2024, {"thunder_herd": 2, "bronze_phoenix": 0, "deep_leviathan": 3})
	var kinds := {}
	for s in w["sites"]:
		kinds[s["kind"]] = kinds.get(s["kind"], 0) + 1
	for k in ["well", "fort", "blessing", "scrap", "cursed"]:
		check(kinds.get(k, 0) > 0, "world has %s sites" % k)
	var warlords := 0
	var lair := false
	var clue := false
	for s in w["sites"]:
		if s.has("warlord") and s["id"] != "crown" and s["kind"] == "camp":
			warlords += 1
		if s["kind"] == "lair" and s["hunt"] == "thunder_herd":
			lair = true
			check(s.has("guard") and s["guard"].get("boss", "") != "", "a lair is guarded by a warlord")
			check(WorldGen.faction_at(w, Vector2(s["pos"][0], s["pos"][1])) == "steppe", "the Thunder Herd's lair is on the steppe")
		if s["kind"] == "clue" and s["hunt"] == "bronze_phoenix":
			clue = true
		check(not (s.get("hunt", "") == "deep_leviathan"), "finished hunts leave no clue")
	check(warlords == 2, "two war-camps are held by warlords")
	check(lair and clue, "legend hunts place clues and lairs")
	var tide := 0
	var bridges := 0
	for i in w["tiles"].size():
		if w["region"][i] == 5:
			tide += 1
		if w["tiles"][i] == WorldGen.T_BRIDGE:
			bridges += 1
	check(tide > 500, "the Tide Coast runs along the sea (%d tiles)" % tide)
	check(w.has("caravan") and w.has("patrol"), "a caravan and a Crown patrol exist")
	var pk := WorldGen.pack_for_site({"fac": "steppe", "tier": "legend", "seed": 3, "hunt": "thunder_herd"}, 9)
	check(pk["legend"] == "thunder_herd", "a lair yields the legend's pack")


func _gs() -> GameState:
	var gs := GameState.new()
	gs.db = db
	gs.save_path = "user://test_profile2.json"
	gs.new_profile()
	return gs


func test_profile_round2() -> void:
	var gs := _gs()
	check(gs.season() == "spring" and gs.p["tutorial"] == 0, "a new village starts in spring with the tutorial")
	var sid := int(gs.p["village"]["armies"][0]["id"])
	# Pack aging: 3 expeditions in the storehouse upgrades the tier.
	gs.p["village"]["storehouse"].append({"uid": 900, "f": "marsh", "tier": "field", "seed": 1, "age": 0})
	gs.db.world["raid_chance"] = 0.0
	for k in 3:
		gs.start_expedition([sid], [], 10 + k)
		gs.return_home(sid)
	var aged: Dictionary = {}
	for pk in gs.p["village"]["storehouse"]:
		if int(pk["uid"]) == 900:
			aged = pk
	check(not aged.is_empty() and aged["tier"] == "ruin", "a pack stored for 3 expeditions ripens into a Ruin Pack")
	check(gs.season() == "winter", "seasons turn with each expedition")
	# Raids: unguarded storehouses lose a pack; guards drive raiders off.
	gs.db.world["raid_chance"] = 1.0
	var before: int = gs.p["village"]["storehouse"].size()
	gs.start_expedition([sid], [], 50)
	gs.return_home(sid)
	check(gs.p["village"]["storehouse"].size() <= before, "raiders can steal from an unguarded storehouse")
	gs.p["village"]["storehouse"].append({"uid": 901, "f": "kiln", "tier": "field", "seed": 2, "age": 0})
	var extra := PackRules.open_pack(db, {"uid": 1, "f": "frost", "tier": "field", "seed": 3}, gs.take_uids(20))
	extra["job"] = "guard"
	gs.p["village"]["armies"].append(extra)
	var before2: int = gs.p["village"]["storehouse"].size()
	gs.start_expedition([sid], [], 51)
	gs.return_home(sid)
	check(gs.p["village"]["storehouse"].size() >= before2, "guards keep the storehouse safe")
	gs.db.world["raid_chance"] = 0.25
	# Buildings and tier-ups.
	gs.p["village"]["pending_builds"] = 1
	check(not gs.choose_building("infirmary"), "a building can't be raised without Silver")
	gs.p["silver"] = 500.0
	gs.choose_building("infirmary")
	check(gs.has_building("infirmary") and int(gs.p["village"]["pending_builds"]) == 0, "a chosen building is raised")
	gs.start_expedition([sid], [], 52)
	check(gs.expd()["infirmary"] == true, "the infirmary watches over the expedition")
	check(gs.expd()["goal"].has("text"), "every expedition has a goal")
	# Morale, desertion and the deserters' return.
	var a: Dictionary = gs.field_armies()[0]
	a["morale"] = 5
	var r := RandomNumberGenerator.new()
	r.seed = 3
	var msgs := gs.dawn_desertion(r)
	check(msgs.size() == 1 and gs.p["deserters"].size() == 1, "a broken army loses a deserter at dawn")
	a["morale"] = 5
	gs.dawn_desertion(r)
	# Capture and ransom.
	var size_before: int = a["cards"].size()
	check(gs.capture(int(a["id"]), {"t": "raven_raider", "n": "Prisoner"}), "a prisoner can join your army")
	check(a["cards"].size() == size_before + 1 and a["cards"][-1].get("captured", false), "the prisoner is marked captured")
	var rat := int(a["rations"])
	gs.ransom(int(a["id"]))
	check(int(a["rations"]) == rat + int(db.exp_cfg("ransom_rations")), "ransom pays rations")
	# Lone leader.
	gs.expd()["lone"] = [{"t": "drummer", "n": "Lone Halvar"}]
	for c in a["cards"]:
		c["lead"] = false
	check(gs.appoint_lone_leader(int(a["id"])) and not PackRules.leader_of(a).is_empty(), "a lone leader takes command of a leaderless army")
	# Caravan trade.
	gs.expd()["satchel"] = [{"uid": 777, "f": "marsh", "tier": "field", "seed": 5}]
	var offer: int = int(gs.expd()["caravan"][0]["uid"])
	check(gs.caravan_trade(777, offer) and int(gs.expd()["satchel"][0]["uid"]) == offer, "the caravan swaps sealed packs")
	gs.return_home(int(a["id"]))
	# Deserters return as a band on the next expedition.
	check(gs.p["deserters"].size() >= 2, "deserters are remembered")
	gs.start_expedition([sid], [], 53)
	check(gs.expd()["deserters"].size() >= 2, "deserters come back as a band")
	gs.return_home(sid)
	# Retire a veteran as an elder.
	var vet_army: Dictionary = gs.find_village_army(sid)
	vet_army["cards"][1]["b"] = 3
	var vet_uid := int(vet_army["cards"][1]["uid"])
	check(gs.retire_card(sid, vet_uid) and gs.p["village"]["elders"].size() == 1, "a veteran retires as a village elder")
	# Visitors.
	gs.p["village"]["visitor"] = {"kind": "refugees", "pack": {"f": "tide", "tier": "field", "seed": 8}}
	var n_armies: int = gs.p["village"]["armies"].size()
	gs.resolve_visitor(true)
	check(gs.p["village"]["armies"].size() == n_armies + 1, "refugees settle as a new leaderless army")
	gs.p["village"]["storehouse"].append({"uid": 902, "f": "kiln", "tier": "field", "seed": 2, "age": 0})
	gs.p["village"]["visitor"] = {"kind": "trader", "offer": {"f": "tide", "tier": "night", "seed": 4}}
	gs.resolve_visitor(true, 902)
	var traded := false
	for pk in gs.p["village"]["storehouse"]:
		if pk["tier"] == "night" and pk["f"] == "tide":
			traded = true
	check(traded, "the trader swaps a stored pack")
	# Rename and banner.
	gs.rename_army(sid, "  The Night Lanterns  ")
	gs.set_banner(sid, 3)
	check(gs.find_village_army(sid)["name"] == "The Night Lanterns" and gs.find_village_army(sid)["banner"] == 3, "armies can be renamed and given a banner colour")
	# Daily world bests are kept locally.
	gs.start_expedition([sid], [], GameState.daily_seed(), true)
	gs.expd()["found"] = 4
	gs.return_home(sid)
	check(int(gs.p["daily"][GameState.daily_key()]["packs"]) == 4, "the daily world records your best")
	# Hardcore: losing the expedition loses the village.
	var hc := _gs()
	hc.new_profile(true)
	var hid := int(hc.p["village"]["armies"][0]["id"])
	hc.start_expedition([hid], [], 60)
	var dead: Array = []
	for c in hc.field_armies()[0]["cards"]:
		dead.append({"uid": c["uid"]})
	hc.apply_battle({"won": false, "dead": dead, "survivors": [], "armor": {}}, "overrun")
	check(hc.p["village"]["armies"].is_empty() and hc.p["last_expedition"]["hardcore"], "hardcore: a lost expedition loses the village")
	# Collection sets unlock a landmark.
	for tid in db.types:
		if db.type_def(tid)["faction"] == "tide":
			gs._record({"t": tid})
	gs._check_sets()
	check(gs.set_complete("tide"), "completing a faction page unlocks its landmark")
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://test_profile2.json"))
	gs.free()
	hc.free()


func test_economy() -> void:
	var gs := _gs()
	var a: Dictionary = gs.p["village"]["armies"][0]
	var base_n: int = a["cards"].size()
	a["job"] = "fishing"   # the starter is a Marsh army: fishing is an affinity
	var ec: Dictionary = db.world["economy"]
	var expect := float(ec["silver_per_hour"]) * float(base_n) / float(ec["cards_norm"]) * float(ec["affinity"])
	check(absf(gs.activity_rate(a) - expect) < 0.01, "Marsh armies fish at the affinity rate")
	a["job"] = "mining"
	check(absf(gs.activity_rate(a) - expect / float(ec["affinity"])) < 0.01, "off-affinity activities earn the base rate")
	a["job"] = "idle"
	check(gs.activity_rate(a) == 0.0, "resting earns no Silver")
	a["job"] = "fishing"
	gs.p["silver"] = 0.0
	gs.p["village"]["last_tick"] = 1000.0
	var got := gs.accrue(1000.0 + 3600.0)
	check(absf(got - expect) < 0.01 and absf(float(gs.p["silver"]) - expect) < 0.01, "an hour of fishing pays an hour of Silver")
	gs.p["village"]["last_tick"] = 1000.0
	var capped := gs.accrue(1000.0 + 3600.0 * 48.0)
	check(absf(capped - expect * float(ec["offline_cap_hours"])) < 0.1, "offline earnings are capped at %d hours" % int(ec["offline_cap_hours"]))
	gs.p["silver"] = 100.0
	check(gs.buy_supply("rations") and gs.buy_supply("armor") and gs.buy_supply("camp_kit") and gs.buy_supply("scout_map"), "supplies can be bought with Silver")
	var spent := 0.0
	for k in db.world["supplies"]:
		spent += float(db.world["supplies"][k]["cost"])
	check(absf(float(gs.p["silver"]) - (100.0 - spent)) < 0.01, "supplies cost what they say")
	gs.p["silver"] = 0.0
	check(not gs.buy_supply("rations"), "no Silver, no supplies")
	var cap0 := gs.storage_capacity()
	gs.p["silver"] = 1000.0
	check(gs.buy_storage() and gs.storage_capacity() == cap0 + 1, "Silver buys storehouse space")
	var id := int(a["id"])
	gs.start_expedition([id], [], 5)
	var fa: Dictionary = gs.field_armies()[0]
	check(int(fa["rations"]) == int(db.exp_cfg("start_rations")) + 5, "a rations crate adds 5 rations per army")
	check(int(fa["armor"]) == 1, "an armour token goes to a departing army")
	check(int(gs.expd()["camp_kits"]) == 1 and int(gs.expd()["scout"]) == 2, "camp kits and scout maps go with the expedition")
	check(gs.p["village"]["supplies"].is_empty(), "supplies are used up when the expedition leaves")
	# Migration of an older save: holo leaders and old jobs.
	var old := {"id": 5, "name": "Old", "faction": "frost", "job": "farm", "cards": [{"uid": 1, "t": "raven_raider", "holo": true}, {"uid": 2, "t": "pine_axe", "holo": false}]}
	gs._fix_army(old)
	check(old["cards"][0]["lead"] and old["cards"][0]["fin"] == "holo" and not old["cards"][1].get("lead", false), "old holo leaders become leaders with a holo finish")
	check(old["job"] == "gathering", "old Farm jobs become Gathering")
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://test_profile2.json"))
	gs.free()
