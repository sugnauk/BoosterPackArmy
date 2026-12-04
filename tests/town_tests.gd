extends SceneTree
## Headless tests for the Town rules (scripts/town/town_rules.gd, data/town/town.json): placement, renovation, the era
## gate, idle income and its offline cap, run coin, guard and ability unlocks, save migration, raids, the hero offer and
## the binder, and the hook in Progress.finish_deck_run.
## Run: godot --headless --path . --script tests/town_tests.gd

var fails := 0
var checks := 0
var db: DataDB
const NOW := 1_800_000_000.0


func ok(cond: bool, msg: String) -> void:
	checks += 1
	if not cond:
		fails += 1
		print("FAIL: ", msg)


func _init() -> void:
	db = DataDB.new()
	test_data()
	test_placement()
	test_renovation()
	test_era_gate()
	test_income()
	test_run_coin()
	test_power()
	test_migration()
	test_raids()
	test_hero_offer()
	test_binder()
	test_finish_run()
	test_folk()
	print("town tests: %d checks, %d failures" % [checks, fails])
	quit(1 if fails > 0 else 0)


## A brand-new profile (bpa only).
func profile() -> Dictionary:
	var p := {"bpa": Progress.fresh()}
	TownRules.ensure(p, NOW)
	return p


func beat(p: Dictionary, stage: int) -> void:
	p["bpa"]["journal"]["stages"][str(stage)] = 1


func test_data() -> void:
	var E := TownRules.eras()
	ok(E.size() == 13, "a campfire and twelve boss eras")
	var ids := {}
	var grid_up := true
	var cost_up := true
	for i in E.size():
		ids[str(E[i]["id"])] = true
		if i > 0:
			grid_up = grid_up and int(E[i]["grid"]) > int(E[i - 1]["grid"])
			cost_up = cost_up and int(E[i]["milestone"]) > int(E[i - 1]["milestone"])
	ok(ids.size() == 13, "era ids are unique")
	ok(int(E[0]["grid"]) == 8 and int(E[12]["grid"]) == 40 and grid_up, "the land grows from 8x8 to 40x40")
	ok(cost_up, "every milestone costs more than the last")
	var gates := [[], [3], [14], [18], [22], [24, 46], [53, 57], [59], [64], [71, 73], [77], [79, 82], [95, 100]]
	var gates_ok := true
	for i in E.size():
		var g: Array = (E[i]["gate"] as Array).map(func(x): return int(x))
		if g != gates[i]:
			gates_ok = false
		for s in E[i]["gate"]:
			gates_ok = gates_ok and (db.campaign["bosses"] as Dictionary).has(str(int(s)))
	ok(gates_ok, "the gates are the planned boss stages")
	var models_ok := true
	var fx_ok := true
	for i in range(1, E.size()):
		for m in E[i]["guard"]["models"]:
			models_ok = models_ok and Units3D.has(str(m))
		var A: Dictionary = E[i]["ability"]
		fx_ok = fx_ok and str(A["fx"]) != "" and float(A["cap"]) <= 0.3 and int(A["cd"]) >= 10
	ok(models_ok, "every guard wears models of its gate boss's army")
	ok(fx_ok, "every ability reuses an enemy ability's FX, with a cooldown and a capped share of the enemy army")
	var types: Array = TownRules.data()["type_order"]
	for t in ["homes", "food", "workshop", "market", "barracks", "decor", "wonder", "road", "hero_monument"]:
		ok(types.has(t) and int(TownRules.type_def(t)["unlock"]) < 13, "building type %s exists and unlocks" % t)


func test_placement() -> void:
	var p := profile()
	var T := TownRules.town(p)
	ok(int(T["era"]) == 0 and TownRules.bounds(p) == Rect2i(-4, -4, 8, 8), "a new town is an 8x8 campfire")
	ok(TownRules.count_type(p, "wonder") == 1 and TownRules.count_type(p, "homes") == 3, "it starts with the campfire and three homes")
	T["coin"] = 10000
	ok(TownRules.place_check(p, "workshop", 0, 0) == "locked", "a workshop is locked at the campfire")
	ok(TownRules.place_check(p, "food", 0, 0) == "space", "can't build on the campfire")
	ok(TownRules.place_check(p, "food", 3, 3) == "space", "a 2x2 can't hang off the edge of the land")
	ok(TownRules.place_check(p, "homes", 3, 3) == "", "a 1x1 fits in the corner")
	ok(TownRules.place_check(p, "wonder", -4, -4) == "max", "only one wonder")
	var f := TownRules.place(p, "food", 2, -2)
	ok(not f.is_empty() and int(f["level"]) == 1 and TownRules.building_at(p, Vector2i(3, -1))["id"] == f["id"], "a 2x2 covers four tiles")
	ok(not TownRules.can_place(p, "homes", 3, -1), "tiles under a building are taken")
	var c1 := TownRules.new_cost(p, "food")
	ok(c1 > int(TownRules.type_def("food")["cost"][0]), "each extra building of a type costs more")
	var coin := int(T["coin"])
	var h := TownRules.place(p, "homes", -4, 3)
	ok(int(T["coin"]) == coin - int(h["spent"]) and int(h["spent"]) > 0, "placing pays its cost")
	ok(TownRules.move(p, int(h["id"]), 3, 3) and TownRules.building_at(p, Vector2i(3, 3))["id"] == h["id"], "a building moves to a free tile")
	ok(not TownRules.move(p, int(h["id"]), 0, 0), "but not onto another")
	ok(TownRules.move(p, int(f["id"]), 2, -3), "a building can shift onto its own tiles")
	T["coin"] = 0
	ok(TownRules.place_check(p, "homes", -4, 3) == "coin", "and building needs coin")
	coin = int(T["coin"])
	var refund := TownRules.sell(p, int(h["id"]))
	ok(refund == int(h["spent"]) / 2 and int(T["coin"]) == coin + refund and TownRules.find(p, int(h["id"])).is_empty(), "selling refunds half")
	var w := TownRules.building_at(p, Vector2i(0, 0))
	ok(TownRules.sell(p, int(w["id"])) == -1, "the wonder can't be sold")
	# roads autotile
	ok(TownRules.road_mask(p, 0, 2) == 2 | 8, "a road in a row joins east and west")
	ok(TownRules.road_mask(p, -2, 2) == 2, "the end of a road joins only inward")
	T["coin"] = 100
	TownRules.place(p, "road", 0, 3)
	ok(TownRules.road_mask(p, 0, 2) == 2 | 4 | 8 and TownRules.road_mask(p, 0, 3) == 1, "a branch makes a T-junction")
	ok(TownRules.sprite(TownRules.building_at(p, Vector2i(0, 3)), 1) == "res://assets/gen/town/campfire/road_1.png"
		and TownRules.sprite(w) == "res://assets/gen/town/campfire/wonder_1.png", "sprites follow assets/gen/town/<era>/<type>_<level>.png")
	# upgrades
	T["coin"] = 10000
	var hm := TownRules.building_at(p, Vector2i(-3, -3))
	ok(TownRules.upgrade(p, int(hm["id"])) and TownRules.upgrade(p, int(hm["id"])) and int(hm["level"]) == 3, "homes upgrade to level 3")
	ok(not TownRules.upgrade(p, int(hm["id"])), "and no further")


func test_renovation() -> void:
	var p := profile()
	var T := TownRules.town(p)
	T["coin"] = 100000
	var f := TownRules.place(p, "food", 2, -2)
	TownRules.upgrade(p, int(f["id"]))
	var before := {}
	for bld in T["buildings"]:
		before[int(bld["id"])] = [str(bld["type"]), int(bld["level"]), int(bld["x"]), int(bld["y"])]
	beat(p, 3)
	ok(TownRules.advance(p), "advance to Troy")
	var same := true
	var reskinned := true
	for bld in T["buildings"]:
		same = same and JSON.stringify(before[int(bld["id"])]) == JSON.stringify([str(bld["type"]), int(bld["level"]), int(bld["x"]), int(bld["y"])])
		reskinned = reskinned and int(bld["era"]) == 1
	ok(same and T["buildings"].size() == before.size(), "renovation keeps every building's type, level and place")
	ok(reskinned and TownRules.sprite(f) == "res://assets/gen/town/troy/food_2.png", "and re-skins it in the new era's style")
	ok(TownRules.bounds(p) == Rect2i(-5, -5, 10, 10), "the land grows around the town")
	ok(TownRules.unlocked(p, "workshop") and TownRules.unlocked(p, "barracks") and not TownRules.unlocked(p, "market"), "Troy unlocks the workshop and barracks")


func test_era_gate() -> void:
	var p := profile()
	var T := TownRules.town(p)
	T["coin"] = 0
	ok(TownRules.advance_check(p) == "boss", "the era gate needs Hector beaten")
	T["coin"] = 1000000
	ok(not TownRules.can_advance(p), "coin alone doesn't open it")
	T["coin"] = 0
	beat(p, 3)
	ok(TownRules.advance_check(p) == "coin", "the boss alone doesn't either")
	var m := int(TownRules.era_def(1)["milestone"])
	T["coin"] = m
	ok(TownRules.advance(p) and int(T["coin"]) == 0 and TownRules.era_of(p) == 1, "boss and milestone: the era opens and the milestone is paid")
	T["coin"] = 1000000
	beat(p, 46)
	ok(TownRules.advance_check(p) == "boss", "a later boss doesn't open an earlier gate (Qin needs stage 14)")
	beat(p, 14)
	ok(TownRules.advance(p), "Qin opens")
	for s in [18, 22]:
		beat(p, s)
		TownRules.advance(p)
	ok(TownRules.era_of(p) == 4, "on to Egypt")
	ok(TownRules.advance(p) and TownRules.era_of(p) == 5, "Camelot opens on either of its gates (Lionheart already beaten)")
	T["era"] = 12
	ok(TownRules.advance_check(p) == "max", "the future megacity is the last era")


func test_income() -> void:
	var p := profile()
	var T := TownRules.town(p)
	T["coin"] = 0
	T["bank"] = 0.0
	var r := TownRules.rates(p)
	ok(float(r["coin_h"]) > 0.0 and int(r["pop"]) > 0, "the starter town earns a little and houses people")
	var got := TownRules.accrue(p, NOW + 3600.0)
	ok(absf(float(got["hours"]) - 1.0) < 0.001 and int(T["coin"]) == int(got["coin"]), "an hour of idle income")
	var cap := float(TownRules.econ()["offline_cap_h"])
	ok(cap == 10.0, "the offline cap is 10 hours")
	var c0 := int(T["coin"])
	var bank0 := float(T["bank"])
	got = TownRules.accrue(p, NOW + 3600.0 + 72.0 * 3600.0)
	ok(absf(float(got["hours"]) - cap) < 0.001, "three days away count as only the cap")
	var expect := float(r["coin_h"]) * cap + bank0
	ok(absf(int(T["coin"]) - c0 + float(T["bank"]) - expect) < 0.01, "and pay the capped hours")
	ok(int(TownRules.accrue(p, NOW)["coin"]) == 0, "a clock that goes backwards pays nothing")
	# workers: a workshop without people runs at a fraction
	T["coin"] = 100000
	T["era"] = 1
	var base := float(TownRules.rates(p)["coin_h"])
	ok(not TownRules.place(p, "workshop", 2, -5).is_empty() and not TownRules.place(p, "workshop", -5, 0).is_empty(), "workshops placed")
	var r2 := TownRules.rates(p)
	ok(float(r2["staff"]) < 1.0 and float(r2["coin_h"]) > base, "understaffed workshops still earn, but less")
	var more := float(r2["coin_h"])
	for x in range(-5, 5):
		TownRules.place(p, "homes", x, 4)
	ok(float(TownRules.rates(p)["staff"]) > float(r2["staff"]) and float(TownRules.rates(p)["coin_h"]) > more, "homes staff them")
	# renovation raises idle income
	var before := float(TownRules.rates(p)["coin_h"])
	beat(p, 14)
	TownRules.advance(p)
	ok(float(TownRules.rates(p)["coin_h"]) > before, "a new era earns more from the same buildings")


func test_run_coin() -> void:
	var p := profile()
	var rate := float(TownRules.econ()["coin_per_score"])
	ok(TownRules.coin_from_run(p, 1000) == int(round(1000 * rate)), "score converts at the base rate")
	ok(TownRules.coin_from_run(p, 0) == 0 and TownRules.coin_from_run(p, -50) == 0, "no score, no coin")
	var T := TownRules.town(p)
	T["era"] = 2
	T["coin"] = 100000
	TownRules.place(p, "market", 2, -6)
	ok(TownRules.coin_from_run(p, 1000) > int(round(1000 * rate)), "a market adds to run coin")
	var w := TownRules.building_at(p, Vector2i(0, 0))
	TownRules.upgrade(p, int(w["id"]))
	ok(float(TownRules.rates(p)["run_bonus"]) > float(TownRules.type_def("market")["run_bonus"][0]), "so does the wonder")
	ok(float(TownRules.rates(p)["run_bonus"]) <= float(TownRules.econ()["run_bonus_cap"]), "the bonus is capped")


func test_power() -> void:
	var p := profile()
	var P := TownRules.power(p)
	ok(P["guards"].is_empty() and P["abilities"].is_empty() and int(P["slots"]) == 0 and float(P["king"]["hp"]) == 0.0, "the campfire gives no power")
	var T := TownRules.town(p)
	T["coin"] = 1000000
	for s in [3, 14, 18]:
		beat(p, s)
		TownRules.advance(p)
	P = TownRules.power(p)
	ok(P["guards"].size() == 3 and P["abilities"].size() == 3, "each era unlocks one guard and one ability")
	ok(P["guard"].is_empty() and not P["barracks"], "the guard needs a barracks")
	TownRules.place(p, "barracks", 2, -6)
	P = TownRules.power(p)
	ok(str(P["guard"]["id"]) == "rome" and str(P["guard"]["models"][0]).begins_with("roman_republic/"), "the newest guard by default, in Rome's models")
	ok(TownRules.set_guard(p, "troy") and str(TownRules.power(p)["guard"]["id"]) == "troy", "choose the Trojan guard")
	ok(not TownRules.set_guard(p, "future"), "a locked era's guard can't be chosen")
	ok(int(P["slots"]) == 1 and P["equipped"].size() == 1, "one ability slot early on")
	ok(TownRules.equip(p, ["shield_wall"]) and str(TownRules.power(p)["equipped"][0]["id"]) == "shield_wall", "equip Shield Wall")
	ok(not TownRules.equip(p, ["shield_wall", "crossbow_volley"]), "two abilities need the second slot")
	ok(not TownRules.equip(p, ["orbital_strike"]), "a locked ability can't be equipped")
	var hp3 := float(TownRules.power(p)["king"]["hp"])
	ok(hp3 > 0.0 and hp3 < 0.1, "the king's stat step is small")
	T["era"] = 12
	P = TownRules.power(p)
	ok(int(P["slots"]) == 2 and P["guards"].size() == 12 and P["abilities"].size() == 12, "the megacity: twelve guards and abilities, two slots")
	ok(float(P["king"]["hp"]) <= float(TownRules.econ()["king"]["hp_cap"]) and float(P["king"]["dmg"]) <= 0.12, "and the king's boost stays capped")
	ok(TownRules.equip(p, ["orbital_strike", "shield_wall"]) and TownRules.power(p)["equipped"].size() == 2, "two abilities equipped")
	var g1: Dictionary = P["guards"][0]
	ok(g1.has("hp") and g1.has("dmg") and g1.has("n") and not g1.has("stage_scale"), "guard stats are flat")


func test_migration() -> void:
	# a fresh profile: no village to convert, the campfire
	var p0 := profile()
	ok(TownRules.era_of(p0) == 0 and str(TownRules.town(p0)["migrated"]) == "", "a new player starts at the campfire")
	# an old profile with a village and a journal: Qin's army beaten, Rome's not
	var b := Progress.fresh()
	# the old village hub's save (bpa.village), as older versions wrote it
	b["village"] = {"residents": [], "lost": [], "buildings": {"lumber": true}, "last_tick": -1.0,
		"bank": {"gold": 0.0, "salvage": 0.0, "xp": 0.0}, "uid": 1, "arrivals": [], "migrated_old": true, "away": {}, "raid": {},
		"next_raid": 0.0, "managers": {}, "decor": [], "festival_until": 0.0, "visitor": {}, "next_visitor": 0.0, "burned": {},
		"forge_t": 0.0, "fallen_residents": 0, "raids_won": 0}
	var hero_card := DeckCards.make(db, "faction", "troy", 1, "legendary")
	hero_card["skin"] = 3
	b["village"]["residents"] = [
		{"id": 1, "name": "Ana", "hero": true, "card": hero_card, "r": "legendary"},
		{"id": 2, "name": "Bo", "hero": false, "r": "common"},
		{"id": 3, "name": "Cy", "hero": false, "r": "common"}]
	b["village"]["buildings"] = {"lumber": true, "forge": true, "farm": true}
	b["journal"]["factions"] = {"troy": 2, "qin": 1, "maurya": 1}
	var p := {"bpa": b}
	TownRules.ensure(p, NOW)
	var T := TownRules.town(p)
	var M: Dictionary = TownRules.econ()["migration"]
	var credit := 3 * int(M["per_resident"]) + int(M["per_hero"]) + 2 * int(M["per_building"])
	ok(int(T["coin"]) == int(TownRules.econ()["start_coin"]) + credit and str(T["migrated"]) == "village", "the old village becomes a coin credit")
	ok(TownRules.era_of(p) == 2, "the town starts in the highest era whose gate boss the journal shows (Qin)")
	ok(TownRules.advance_check(p) == "boss", "its milestone counts as paid; the next gate still needs Caesar")
	ok(TownRules.count_type(p, "wonder") == 1 and TownRules.count_type(p, "homes") == 3, "a starter campfire and homes are placed")
	var reskin := true
	for bld in T["buildings"]:
		reskin = reskin and int(bld["era"]) == 2
	ok(reskin, "in the starting era's style")
	ok(b["heroes_v2"].size() == 1 and int(T["residents"]) == 3 and T["items"].size() == 1, "the village hero joins the collection with a monument; residents are remembered")
	var coin := int(T["coin"])
	TownRules.ensure(p, NOW + 100.0)
	ok(int(T["coin"]) == coin and b["heroes_v2"].size() == 1, "migration happens once")
	# a save from before the village hub: the first village's soldier cards are its residents (a finished card or the
	# leader is a hero, a hero's duplicate only ranks it up; monsters never moved in)
	var p4 := {"village": {"armies": [{"faction": "frost", "cards": [{"t": "reed_shield", "fin": "holo", "lead": true},
		{"t": "reed_shield", "fin": "foil"}, {"t": "rain_bow", "fin": ""}, {"t": "bog_lurker", "fin": ""}]},
		{"faction": "kiln", "cards": [{"t": "kiln_watch", "fin": ""}, {"t": "jade_priest", "fin": "", "lead": true}]}]}, "bpa": Progress.fresh()}
	p4["bpa"]["migrated"] = true
	TownRules.ensure(p4, NOW)
	var T4 := TownRules.town(p4)
	ok(int(T4["residents"]) == 4 and int(T4["coin"]) == int(TownRules.econ()["start_coin"]) + 4 * int(M["per_resident"]) + 2 * int(M["per_hero"])
		and str(T4["migrated"]) == "village", "an older save's first-village armies become the coin credit too (%d coin)" % int(T4["coin"]))
	# the Camp's retired shop: owned upgrade levels and Warding Charms come back once as coin; Vitality stays as health
	ok(int(TownRules.town(p0)["camp_refund"]["coin"]) == 0 and float(TownRules.power(p0)["king"]["hp_flat"]) == 0.0, "a new player has nothing to refund")
	var b5 := Progress.fresh()
	b5["upgrades"] = {"luck": 2, "salvager": 1, "vitality": 3}
	b5["charms"] = 2
	var p5 := {"bpa": b5}
	TownRules.ensure(p5, NOW)
	var T5 := TownRules.town(p5)
	var paid := 150 + 350 + 150 + 2 * TownRules.OLD_CHARM_GOLD
	ok(int(T5["coin"]) == int(TownRules.econ()["start_coin"]) + int(round(paid * TownRules.REFUND_RATE)), "owned upgrades and charms are refunded as coin (%d)" % int(T5["coin"]))
	ok(float(TownRules.power(p5)["king"]["hp_flat"]) == 60.0, "General's Vitality 3 stays as +60 king health")
	TownRules.ensure(p5, NOW + 10.0)
	ok(int(T5["coin"]) == int(TownRules.econ()["start_coin"]) + int(round(paid * TownRules.REFUND_RATE)) and float(T5["king_hp_flat"]) == 60.0, "the refund happens once")
	var b6 := Progress.fresh()
	b6["upgrades"] = {"luck": 5, "extra_choice": 1, "finish_hunter": 3, "recruiters": 3, "insurance": 2, "salvager": 2}
	b6["charms"] = 9
	var p6 := {"bpa": b6}
	TownRules.ensure(p6, NOW)
	ok(int(TownRules.town(p6)["camp_refund"]["coin"]) == TownRules.REFUND_CAP, "a big refund is capped")
	# the legacy journal: an army fought at several stages proves only the ages before it
	var b2 := Progress.fresh()
	b2["journal"]["factions"] = {"han": 1}
	var p2 := {"bpa": b2}
	TownRules.ensure(p2, NOW)
	ok(TownRules.era_of(p2) == 1, "the Han army (stages 21-26, age 2) proves Hector (age 1), not the bosses of its own age")
	var b3 := Progress.fresh()
	b3["journal"]["factions"] = {"camelot": 1}
	var p3 := {"bpa": b3}
	TownRules.ensure(p3, NOW)
	ok(TownRules.era_of(p3) == 4, "Camelot's army (age 3) proves every boss of age 2, Cleopatra included")


## A save from before the Age of Myth (no bpa.timeline): its conquered stages move onto the new timeline, a cut stage
## won stays won as an Endless territory, a raid at the gates keeps its army, and the heroes' card ages shift up past
## the new fourth age. Once only.
func test_old_save() -> void:
	var b := Progress.fresh()
	b.erase("timeline")
	b["journal"]["stages"] = {"3": 1, "9": 2, "15": 1, "40": 1, "72": 3}
	b["heroes_v2"] = [{"id": 1, "card": {"src": "faction", "id": "persia", "u": 0, "r": "epic", "age": 2, "skin": 12}, "kills": 9},
		{"id": 2, "card": {"src": "faction", "id": "rome", "u": 1, "r": "epic", "age": 5}, "kills": 4}]
	b["binder_v2"] = {"slots": {"commander:troy@3": {"n": 1, "best": "rare"}}, "claimed": {}}
	var p := {"bpa": b}
	TownRules.ensure(p, NOW)
	var T := TownRules.town(p)
	T["raid"] = {}
	var J: Dictionary = b["journal"]
	ok(int(b["timeline"]) == CampaignAges.TIMELINE and J["stages"] == {"3": 1, "14": 1, "46": 1, "74": 3}
		and J.get("endless", {}) == {"9": 2}, "an old save's stages land on the new timeline %s %s" % [J["stages"], J.get("endless", {})])
	ok(TownRules.boss_beaten(p, 2) and TownRules.boss_beaten(p, 5) and not TownRules.boss_beaten(p, 3),
		"Qin (old 15, now 14) and Richard (old 40, now 46) stay beaten; Caesar was never beaten")
	ok(int(b["heroes_v2"][0]["card"]["age"]) == 2 and int(b["heroes_v2"][1]["card"]["age"]) == 6,
		"the heroes' cards keep their age, renumbered past the Age of Myth")
	ok(b["binder_v2"]["slots"].has("commander:troy@3"), "binder slots key on art ids and need nothing")
	TownRules.ensure(p, NOW + 1.0)
	ok(J["stages"] == {"3": 1, "14": 1, "46": 1, "74": 3} and int(b["heroes_v2"][1]["card"]["age"]) == 6, "the remap runs once")
	# a raid saved at the gates under the old numbers
	var b2 := Progress.fresh()
	b2.erase("timeline")
	b2["town"] = TownRules.fresh(NOW, 2)
	b2["town"]["raid"] = {"at": NOW, "deadline": NOW + 3600.0, "era": 2, "stage": 15, "troops": 40}
	var b3 := Progress.fresh()
	b3.erase("timeline")
	b3["town"] = TownRules.fresh(NOW, 2)
	b3["town"]["raid"] = {"at": NOW, "deadline": NOW + 3600.0, "era": 2, "stage": 9, "troops": 40}
	TownRules.ensure({"bpa": b2}, NOW)
	TownRules.ensure({"bpa": b3}, NOW)
	ok(int(b2["town"]["raid"]["stage"]) == 14 and int(b3["town"]["raid"].get("skin", 0)) == 9,
		"a raid at the gates moves with its army (a cut army raids as itself)")


func test_raids() -> void:
	var p := profile()
	ok(TownRules.next_raid(p, NOW).is_empty() and float(TownRules.town(p)["next_raid"]) == 0.0, "no raids at the campfire")
	var T := TownRules.town(p)
	T["coin"] = 100000
	beat(p, 3)
	TownRules.advance(p)
	ok(TownRules.next_raid(p, NOW).is_empty() and float(T["next_raid"]) > NOW, "Troy schedules the first raid")
	var iv: Array = TownRules.data()["raids"]["interval_h"]
	ok(float(T["next_raid"]) - NOW >= float(iv[0]) * 3600.0 - 1.0 and float(T["next_raid"]) - NOW <= float(iv[1]) * 3600.0 + 1.0, "within the raid interval")
	var due := float(T["next_raid"]) + 1.0
	var raid := TownRules.next_raid(p, due)
	ok(not raid.is_empty() and int(raid["stage"]) == 3 and int(raid["troops"]) > 0, "a raid comes from the era's army")
	var c0 := int(T["coin"])
	var res := TownRules.raid_result(p, true, due + 60.0)
	ok(res["won"] and int(res["coin"]) > 0 and int(T["coin"]) == c0 + int(res["coin"]) and int(T["raids_won"]) == 1, "a win pays coin")
	ok((T["raid"] as Dictionary).is_empty() and float(T["next_raid"]) > due, "and the next raid is scheduled")
	raid = TownRules.next_raid(p, float(T["next_raid"]) + 1.0)
	var before := float(TownRules.rates(p)["coin_h"])
	res = TownRules.raid_result(p, false, float(T["next_raid"]) + 2.0)
	var hit := TownRules.find(p, int(res["damaged"]))
	ok(not res["won"] and hit["damaged"] and int(res["fee"]) > 0, "a loss damages a building, with a repair fee")
	ok(float(TownRules.rates(p)["coin_h"]) <= before, "a damaged building earns nothing")
	ok(not TownRules.upgrade(p, int(hit["id"])), "and can't be upgraded until repaired")
	c0 = int(T["coin"])
	ok(TownRules.repair(p, int(hit["id"])) and not hit["damaged"] and int(T["coin"]) == c0 - int(res["fee"]), "repairing pays the fee")
	ok(not TownRules.repair(p, int(hit["id"])), "nothing to repair twice")
	# an unfought raid: the garrison fights alone (no barracks: it's lost)
	var at := float(T["next_raid"]) + 1.0
	TownRules.next_raid(p, at)
	var lost0 := int(T["raids_lost"])
	ok(TownRules.next_raid(p, at + float(TownRules.data()["raids"]["grace_h"]) * 3600.0 + 10.0).is_empty() and int(T["raids_lost"]) == lost0 + 1
		and T["last_raid"]["auto"], "an ignored raid resolves itself")
	# every other raid one of the armies cut from the campaign comes instead (from the era it stood in)
	var cp := profile()
	var CT := TownRules.town(cp)
	CT["era"] = 3
	CT["raids_won"] = 1
	var art := TownRules.cut_raider(cp, NOW)
	ok(art > 0 and CampaignAges.endless_skins().has(art) and int(TownRules.data()["raids"]["cut"][str(art)]) <= 3,
		"a cut army raids the town (%d)" % art)
	CT["raids_won"] = 2
	ok(TownRules.cut_raider(cp, NOW) == 0, "the era's own army the rest of the time")
	CT["raid"] = {}
	CT["raids_won"] = 1
	CT["next_raid"] = NOW
	var cr := TownRules.next_raid(cp, NOW + 1.0)
	var rr := DeckRun.new(db, 5)
	rr.setup_raid(cr)
	var rw := rr.next_wave()
	ok(int(cr.get("skin", 0)) > 0 and str(rw.get("army_name", "")) == str(CampaignAges.skin_def(int(cr["skin"]))["army"]),
		"the raid fights as that army (%s)" % rw.get("army_name", ""))


func report(waves: int, bosses: int, cards: Array) -> Dictionary:
	return {"waves": waves, "bosses": bosses, "score": waves * 100, "won": false, "stages": [], "cards": cards}


func test_hero_offer() -> void:
	var a := DeckCards.make(db, "recruit", "cadet", 0, "common")
	var b := DeckCards.make(db, "monster", "bone_archer", 0, "rare")
	var c := DeckCards.make(db, "recruit", "drill_sergeant", 0, "uncommon")
	var cards := [{"card": a, "kills": 40}, {"card": b, "kills": 95}, {"card": c, "kills": 10}]
	ok(TownRules.hero_candidate(report(3, 0, cards)).is_empty(), "no hero after a short run")
	var h := TownRules.hero_candidate(report(5, 0, cards))
	ok(not h.is_empty() and str(h["card"]["id"]) == "bone_archer" and int(h["kills"]) == 95, "five waves cleared: the top killer is offered")
	ok(str(TownRules.hero_candidate(report(2, 1, cards))["card"]["id"]) == "bone_archer", "a boss beaten is a decent run too")
	ok(TownRules.hero_candidate(report(9, 2, [{"card": a, "kills": 0}])).is_empty(), "no kills, no hero")
	var p := profile()
	var out := TownRules.on_run_end(p, report(6, 1, cards), NOW)
	var T := TownRules.town(p)
	ok(not out["hero_offer"].is_empty() and str(T["hero_offer"]["card"]["id"]) == "bone_archer", "the offer waits on the profile")
	var hero := TownRules.accept_hero(p)
	var H: Array = p["bpa"]["heroes_v2"]
	ok(H.size() == 1 and int(hero["kills"]) == 95 and (T["hero_offer"] as Dictionary).is_empty(), "accepting adds it to the hero collection")
	ok(T["items"].size() == 1 and TownRules.place_check(p, "hero_monument", 3, 3, {"hero": int(hero["id"])}) == "", "and a monument to place")
	ok(TownRules.place_check(p, "hero_monument", 3, 3, {"hero": 99}) == "item", "only for a hero you have")
	var coin := int(T["coin"])
	var mon := TownRules.place(p, "hero_monument", 3, 3, {"hero": int(hero["id"])})
	ok(not mon.is_empty() and int(mon["hero"]) == int(hero["id"]) and T["items"].is_empty() and int(T["coin"]) == coin, "the monument is free to place")
	ok(TownRules.sell(p, int(mon["id"])) == 0 and T["items"].size() == 1, "picking it up returns it to the menu")
	TownRules.accept_hero(p, b)
	ok(H.size() == 1 and int(H[0]["honours"]) == 2, "the same card again adds an honour, not a second hero")
	TownRules.on_run_end(p, report(6, 0, cards), NOW)
	TownRules.decline_hero(p)
	ok((T["hero_offer"] as Dictionary).is_empty() and H.size() == 1, "declining clears the offer")


func test_binder() -> void:
	var P := TownRules.pages()
	var kinds := {}
	for pg in P:
		kinds[str(pg.get("kind", ""))] = int(kinds.get(str(pg.get("kind", "")), 0)) + 1
	var armies := {}
	for st in db.campaign["waves"]:
		armies[str(db.campaign["waves"][st]["fid"])] = true
	ok(str(P[0]["id"]) == "age1" and int(kinds.get("troops", 0)) == 10 and int(kinds.get("army", 0)) == armies.size() and str(P[-1]["id"]) == "retired",
		"pages: the troops of each age, one per army, then the Retired (%s)" % str(kinds))
	var all_slots := {}
	var dup := false
	for pg in P:
		for s in pg["slots"]:
			dup = dup or all_slots.has(s)
			all_slots[s] = true
	ok(not dup, "every slot is on one page")
	var nrec := 0
	for id in db.deck_rec["units"]:
		nrec += 1
		if not all_slots.has("recruit:" + str(id)):
			nrec = -999
	ok(nrec == db.deck_rec["units"].size(), "every troop and retired card has a slot")
	var nboss := 0
	for s in db.campaign["bosses"]:
		nboss += 1
	ok(all_slots.size() == db.deck_rec["units"].size() + db.deck_m.size() + nboss + armies.size() * 5, "every boss and each army's five units have slots")
	var troy := TownRules.page_def("army_troy")
	ok(JSON.stringify(troy["slots"]) == JSON.stringify(["commander:troy@3", "faction:troy:0", "faction:troy:1", "faction:troy:2", "faction:troy:3", "faction:troy:4"]), "the Trojan page holds Hector and his army")
	var cmd := DeckCards.make(db, "commander", "troy", 0, "legendary")
	cmd["skin"] = 3
	ok(TownRules.slot_id(cmd) == "commander:troy@3" and TownRules.slot_id(DeckCards.make(db, "recruit", "hoplite", 0, "rare")) == "recruit:hoplite", "cards map to slots")
	ok(TownRules.slot_id({"src": "basic", "id": "x", "u": 0, "r": "common"}) == "", "era basics aren't collected")
	var p := profile()
	var T := TownRules.town(p)
	T["coin"] = 0
	var r := TownRules.binder_add(p, cmd)
	ok(r["new"] and str(r["page"]) == "army_troy" and int(r["coin"]) == 0, "a new slot fills")
	ok(not TownRules.binder_add(p, cmd)["new"], "a duplicate isn't new")
	var pr := TownRules.page_progress(p, "army_troy")
	ok(int(pr["have"]) == 1 and int(pr["total"]) == 6 and not pr["complete"], "page progress: 1 of 6")
	ok(TownRules.claim_page(p, "army_troy") == 0, "an incomplete page pays nothing")
	var paid := 0
	for u in 5:
		var c := DeckCards.make(db, "faction", "troy", u, "rare")
		c["skin"] = 2 + u  # captured at any stage, the unit fills its army's slot
		paid += int(TownRules.binder_add(p, c)["coin"])
	pr = TownRules.page_progress(p, "army_troy")
	ok(pr["complete"] and pr["claimed"] and paid == int(pr["reward"]) and paid > 0 and int(T["coin"]) == paid, "completing the page pays its reward")
	ok(TownRules.claim_page(p, "army_troy") == 0, "only once")
	# the Warband left the recruit pool: its monster cards fill only their slots on the Retired page
	var mon := DeckCards.make(db, "monster", "ash_hexer", 0, "rare")
	var mr := TownRules.binder_add(p, mon)
	ok(TownRules.slot_ids(mon) == ["monster:ash_hexer"] and (mr["slots"] as Array).size() == 1 and str(mr["page"]) == "retired", "a Warband card fills its Retired slot")
	for id in db.deck_rec["units"]:
		TownRules.binder_add(p, DeckCards.make(db, "recruit", str(id), 0, "common"))
	for id in db.deck_m:
		TownRules.binder_add(p, DeckCards.make(db, "monster", str(id), 0, "common"))
	var rp := TownRules.page_progress(p, "age3")
	ok(rp["complete"] and int(rp["have"]) == 15 and rp["claimed"], "an age's troop page can be completed")
	ok(TownRules.page_progress(p, "retired")["complete"], "and so can the Retired page")
	# an old (v0.0.84) binder: era pages, stage-tagged units, old recruit ids
	var po := profile()
	var B: Dictionary = po["bpa"]["binder_v2"]
	B["slots"] = {"recruit:militia_archer": {"n": 2, "best": "rare"}, "recruit:assyrian_archers": {"n": 1, "best": "common"},
		"recruit:tax_collector": {"n": 1, "best": "common"}, "commander:troy@3": {"n": 1, "best": "legendary"}}
	for u in 5:
		B["slots"]["faction:troy:%d@3" % u] = {"n": 1, "best": "epic"}
	B["claimed"] = {"era_troy": true}
	B.erase("layout")
	po["bpa"]["heroes_v2"] = [{"id": 1, "card": {"src": "recruit", "id": "militia_archer", "u": 0, "r": "rare", "fin": "", "n": 20}, "honours": 1}]
	TownRules.ensure(po, NOW)
	var S: Dictionary = B["slots"]
	ok(S.has("recruit:assyrian_archers") and int(S["recruit:assyrian_archers"]["n"]) == 3 and str(S["recruit:assyrian_archers"]["best"]) == "rare" and not S.has("recruit:militia_archer"),
		"old recruit slots move to the troop that took them over")
	ok(S.has("recruit:tax_collector") and TownRules.page_of("recruit:tax_collector") == "retired", "a cut card keeps its slot on the Retired page")
	ok(S.has("faction:troy:0") and not S.has("faction:troy:0@3"), "captured units lose their stage tag")
	ok(B["claimed"].has("army_troy") and not B["claimed"].has("era_troy"), "a page claimed under the old layout stays paid")
	ok(str(po["bpa"]["heroes_v2"][0]["card"]["id"]) == "assyrian_archers", "the heroes' old recruit cards take their new ids")
	var before := JSON.stringify(B)
	TownRules.ensure(po, NOW)
	ok(JSON.stringify(B) == before, "the binder migration runs once")


func test_finish_run() -> void:
	var p := {"bpa": Progress.fresh()}
	Progress.ensure(p, db)
	var b: Dictionary = p["bpa"]
	ok(b.has("town") and b.has("heroes_v2") and b.has("binder_v2"), "Progress.ensure sets up the town")
	var T: Dictionary = b["town"]
	T["coin"] = 0
	var run := DeckRun.new(db, 11)
	ok(run.roster_log.size() == run.stacks.size(), "the run logs every company it fields")
	var sid0 := int(run.stacks[0]["sid"])
	var res := {}
	for s in run.stacks:
		res[int(s["sid"])] = {"troops": int(s["troops"]), "lost": 0, "kills": 30 if int(s["sid"]) == sid0 else 5}
	for w in [1, 2, 3, 4, 5]:
		run.wave = w
		run.state = "combat"
		run.finish_wave({"stacks": res, "camp_dmg": 0, "king_dead": false})
	ok(int(run.roster_log[sid0]["kills"]) == 150, "kills are tallied per company")
	var gold := int(b["gold"])
	var out := Progress.finish_deck_run(db, b, run)
	ok(out.has("town") and int(out["town"]["coin"]) == TownRules.coin_from_run(p, int(out["score"])) and int(T["coin"]) >= int(out["town"]["coin"]), "the run's score becomes town coin")
	ok(int(b["gold"]) >= gold, "the old gold haul still pays")
	ok(b["journal"]["stages"].has("3") and TownRules.boss_beaten(p, 1), "conquered stages go in the journal: Hector is beaten")
	ok(str(T["hero_offer"]["card"]["id"]) == str(run.stacks[0]["card"]["id"]) and int(T["hero_offer"]["kills"]) == 150, "the top killer is offered as a hero")
	ok(not out["town"]["binder_new"].is_empty(), "the run's cards fill binder slots")


## Folk data for the tests (the real folk.json is the art pipeline's and may be partial): two units per army, art ids
## 1-30 (CampaignAges: an army's first-timeline stage), and a named Spartan (art 10, stage 9).
static func fake_folk() -> Dictionary:
	var U := {}
	var S := {}
	for st in range(1, 31):
		S[str(st)] = []
		for j in 2:
			var k := "s%02d_u%d" % [st, j]
			U[k] = {"file": "folk/%s.png" % k, "stage": st, "army": "Army %d" % st, "name": "Soldier %d" % j}
			S[str(st)].append(k)
	U["spartan_hoplite"] = {"file": "folk/spartan_hoplite.png", "stage": 10, "army": "Spartan Army", "name": "Spartan Hoplite"}
	S["10"].append("spartan_hoplite")
	return {"frame": [12, 18], "anchor": [6, 17], "rows": ["se", "ne"], "cols": ["idle", "walk1", "walk2", "walk3", "walk4"],
		"units": U, "stages": S}


func test_folk() -> void:
	var real := TownRules.folk_data()
	ok(real is Dictionary, "folk data loads (or is empty) without errors")
	TownRules.set_folk_data({})
	var p := profile()
	ok(TownRules.folk_pool(p).is_empty() and TownRules.folk_count(p) == 0, "no folk data: no folk, no errors")
	TownRules.set_folk_data(fake_folk())
	ok(TownRules.folk_pool(p).is_empty() and TownRules.folk_count(p) == 0, "nothing conquered: nobody moves in")
	beat(p, 2)
	var pool := TownRules.folk_pool(p)
	ok(pool == ["s02_u0", "s02_u1"], "a conquered stage brings its army's folk: %s" % [pool])
	var c0 := TownRules.folk_count(p)
	ok(c0 >= 4, "an army's folk show up (at least a small group)")
	var T := TownRules.town(p)
	for i in 30:
		TownRules._put(T, "homes", 100 + i * 2, 100, {})
	ok(TownRules.folk_count(p) > c0, "a bigger town shows more (%d -> %d)" % [c0, TownRules.folk_count(p)])
	T["buildings"] = (T["buildings"] as Array).filter(func(b): return int(b["x"]) < 100)
	ok(TownRules.era_stages(1) == [1, 2, 3] and TownRules.era_stages(2) == range(4, 15) and TownRules.era_stages(0).is_empty(),
		"an era's armies: after the last era's gate up to its own")
	beat(p, 3)  # Hector, Troy's gate boss: all of the Troy era's armies join
	pool = TownRules.folk_pool(p)
	ok(pool.has("s01_u0") and pool.has("s03_u1") and not pool.has("s04_u0"), "beating an era's gate boss brings that era's armies")
	beat(p, 9)  # Leonidas: stage 9 is the Spartans' (art id 10)
	ok(TownRules.folk_pool(p).has("spartan_hoplite") and TownRules.folk_armies(p) == [1, 2, 3, 10], "and single conquered stages add theirs")
	var c1 := TownRules.folk_count(p)
	beat(p, 14)  # Qin's gate: stages 4-14
	var c2 := TownRules.folk_count(p)
	ok(c2 > c1, "more conquered armies, more folk (%d -> %d)" % [c1, c2])
	beat(p, 100)
	for e in range(1, TownRules.eras().size()):
		for g in TownRules.era_def(e)["gate"]:
			beat(p, int(g))
	ok(TownRules.folk_count(p) == TownRules.FOLK_CAP, "the folk count is capped (%d)" % TownRules.folk_count(p))
	ok(TownRules.folk_tag("spartan_hoplite") == "Spartan Hoplite · from the Spartan Army (wave 9)", "a tag says who and from where: %s" % TownRules.folk_tag("spartan_hoplite"))
	# new arrivals: once
	var q := profile()
	beat(q, 3)
	ok(TownRules.folk_new(q) == [1, 2, 3], "the Troy era's armies are new arrivals")
	TownRules.folk_mark_seen(q)
	ok(TownRules.folk_new(q).is_empty(), "and only once")
	beat(q, 9)
	ok(TownRules.folk_new(q) == [10], "a later conquest arrives on its own")
	# the Age of Myth's armies have no folk of their own yet: Camelot's (art 27) walk for them
	var mq := profile()
	beat(mq, 36)
	ok(TownRules.folk_pool(mq) == ["s27_u0", "s27_u1"], "a Myth army sends Camelot's town folk %s" % [TownRules.folk_pool(mq)])
	# old saves: an army in journal.factions counts its stages
	var r := profile()
	var wv: Dictionary = db.campaign["waves"]
	r["bpa"]["journal"]["factions"][str(wv["9"]["fid"])] = 1
	ok(TownRules.folk_stages(r).has(9), "older saves' factions count too")
	test_old_save()
	TownRules.set_folk_data(null)
	ok(TownRules.folk_data() is Dictionary, "the real folk data reloads")
