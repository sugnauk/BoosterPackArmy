extends Node
## End-to-end test of the action loop with the real scenes:
##   godot --headless --path . res://tests/action_flow.tscn
## camp -> buy and open boosters -> compare -> pick -> deploy -> fight -> extract -> camp,
## then check banked loot, the next-expedition gear rule, a death run and an interrupted run.

var failures := 0


func check(cond: bool, msg: String) -> void:
	if not cond:
		failures += 1
		printerr("FAIL: " + msg)
	else:
		printerr("ok  - " + msg)


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func _ready() -> void:
	get_tree().create_timer(120.0).timeout.connect(func():
		printerr("FAIL: action flow timed out")
		get_tree().quit(1))
	Game.save_path = "user://action_flow_profile.json"
	Game.new_profile()
	var b: Dictionary = Game.p["bpa"]
	check(b["loadout"].has("weapon") and b["loadout"].has("armor"), "a new general starts with a sword and padding")
	# camp: open free boosters
	var camp := Camp.new()
	add_child(camp)
	await frames(2)
	for t in Camp.TABS:
		camp._set_tab(t[0])
		await frames(1)
	camp._set_tab("expedition")
	camp._open_boosters("recruit")
	await frames(2)
	check(camp.booster != null, "boosters open into the reveal")
	var bv: BoosterView = camp.booster
	check(bv.armies.size() == 2, "two boosters to choose from")
	bv._go_fast()
	await frames(3)
	bv.show_compare()
	await frames(2)
	check(bv.stage == "compare", "compare screen shows")
	var salv_before := int(b["salvage"])
	var picked: Dictionary = bv.armies[0]
	camp._chose(0, bv.armies)
	check(b["run"] is Dictionary and b["run"]["army"] == picked, "the chosen army goes on the run")
	check(int(b["salvage"]) > salv_before, "the other booster became salvage")
	camp.queue_free()
	# field
	var field := Field.new(b["run"])
	add_child(field)
	await frames(5)
	check(field.sim.soldiers_alive() > 0, "the army deploys")
	check(field.render.mmis.size() > 0, "units render through multimeshes")
	# bring a fight to the army
	for k in 8:
		field.sim.spawn_monster("bog_lurker", field.sim.pos[0] + Vector2(70 + k * 4, (k - 4) * 8))
	var guard := 0
	while field.time < 15.0 and int(field.sim.stats["kills"]) < 8 and guard < 40000:
		guard += 1
		await get_tree().process_frame
	check(int(field.sim.stats["kills"]) >= 4, "the army fights on its own (%d kills)" % int(field.sim.stats["kills"]))
	check(field.time > 0.0, "time passes in the field")
	# loot something, then extract by teleporting the general onto an extraction point
	field.loot["items"].append({"id": "war_axe", "r": "rare"})
	field.loot["gold"] = 100.0
	# gates open and close: wait for gate 0 to be open
	while not RunRules.gate_open(Data, field.time, 0):
		field.time += 1.0
	var ex: Vector2 = field.region["extracts"][0]
	field.sim.pos[0] = ex
	await frames(2)
	field.interact_target = 1000
	field._interact()
	check(field.extract_i == 0, "extraction starts at an open gate")
	field.extract_p = 0.9999
	for k in 3000:
		field.sim.pos[0] = ex
		await get_tree().process_frame
		if field.state != "play":
			break
	check(field.state == "menu" and field.zone == 0, "holding the gate offers extract-or-go-deeper")
	field._close_overlay()
	var opts := RunRules.route_options(Data, int(b["level"]), int(field.run["seed"]), 1)
	check(opts.size() == 2, "two routes to choose from")
	var alive_before := field.sim.soldiers_alive()
	field._next_zone(opts[0])
	await frames(3)
	check(field.zone == 1 and field.region["region"] == opts[0]["region"], "the army pushes on to zone 2")
	check(field.sim.soldiers_alive() == alive_before and field.sim.monsters_alive() <= 10, "the army comes along, the old monsters don't")
	check(field.loot_mult > 1.2, "deeper zones pay more (x%.2f)" % field.loot_mult)
	# the last zone: holding its gate extracts for good
	field.zone = RunRules.max_zones(Data) - 1
	while not RunRules.gate_open(Data, field.time, 0):
		field.time += 1.0
	ex = field.region["extracts"][0]
	field.sim.pos[0] = ex
	await frames(2)
	field.interact_target = 1000
	field._interact()
	field.extract_p = 0.9999
	var gold_before := int(b["gold"])
	for k in 3000:
		field.sim.pos[0] = ex
		await get_tree().process_frame
		if field.state == "done":
			break
	check(field.state == "done", "holding the point extracts")
	check(int(b["gold"]) >= gold_before + 100, "extraction banks the gold")
	check(b["run"] == null, "the run is over and the army is spent")
	check(b["village"]["residents"].size() > 0, "survivors moved into the village")
	var home := Home.new()
	add_child(home)
	await frames(5)
	check(home.actors.size() > 0, "residents walk around the home screen (%d)" % home.actors.size())
	check(home.camp != null and home.camp.embedded, "the camp menu is the home screen's side panel")
	for t in Camp.TABS:
		home.camp._set_tab(t[0])
		await frames(1)
	home._toggle_panel()
	await frames(2)
	check(not home.camp.visible, "the menu tucks away")
	b["village"]["last_tick"] = Time.get_unix_time_from_system() - 3.0 * 3600.0
	var g_before := int(b["gold"])
	home.tick_t = 99.0
	await frames(2)
	check(int(b["gold"]) > g_before, "three hours of village work pay out (%d)" % (int(b["gold"]) - g_before))
	home.queue_free()
	var axe := {}
	for it in b["stash"]:
		if it["id"] == "war_axe":
			axe = it
	check(not axe.is_empty(), "found gear goes to the stash")
	check(Progress.usable(b, axe), "found gear is usable from the next expedition")
	field.queue_free()
	# the next-expedition rule: gear found during a run cannot be equipped during it
	var uid := Progress.new_item(b, "spear", "epic", int(b["runs"]) + 1)
	check(Progress.equip(Data, b, "weapon", uid) != "", "gear found this run can't be equipped yet")
	b["loadout"]["weapon"] = uid
	var removed := Progress.deploy_check(Data, b)
	check(removed.has("weapon"), "the deploy check strips gear that isn't usable yet")
	# a death keeps only a portion
	var packs := Progress.buy_boosters(Data, b, "recruit", 7)
	var armies := Progress.open_all(Data, b, packs)
	Progress.choose(Data, b, armies, 1, "greenmarch", 9)
	var g0 := int(b["gold"])
	var sealed0: int = b["sealed"].size()
	var res := Progress.finish_run(Data, b, {"extracted": false, "time": 120.0, "stats": {"kills": 10, "elites": 0, "bosses": 0},
		"loot": {"gold": 400.0, "salvage": 20, "items": [{"id": "plate", "r": "legendary"}], "sealed": [5], "renown": 0},
		"army": armies[1], "region": "greenmarch", "boss_ids": []})
	check(int(b["gold"]) - g0 == 100, "death keeps a quarter of the gold (%d)" % (int(b["gold"]) - g0))
	check(res["items"].is_empty() and b["sealed"].size() == sealed0, "death loses the gear and sealed boosters")
	# an interrupted run (tab closed mid-expedition) counts as lost on the next load
	b["run"] = {"army": armies[0], "region": "greenmarch", "seed": 1, "n": 0}
	var deaths := int(b["records"]["deaths"])
	var note := Progress.ensure(Game.p, Data)
	check(b["run"] == null and int(b["records"]["deaths"]) == deaths + 1 and note != "", "an interrupted run is lost on reload")
	# old village profiles convert once
	var old := {"silver": 250.0, "collection": {"reed_shield": {"c": 3}}, "stats": {"expeditions": 4}}
	Progress.ensure(old, Data)
	check(int(old["bpa"]["gold"]) == 250 and old["bpa"]["journal"]["legacy"].has("reed_shield"), "old Silver and collection carry over")
	Progress.ensure(old, Data)
	check(int(old["bpa"]["gold"]) == 250, "conversion happens only once")
	# prestige
	b["xp"] = 999999
	b["level"] = Progress.level_for(Data, 999999)
	b["journal"]["bosses"]["troll_king"] = 1
	check(Progress.prestige_ready(Data, b), "prestige unlocks at level 10 with a boss kill")
	var keep_hall: int = b["hall"].size()
	var gain := Progress.do_prestige(Data, b)
	check(gain > 0 and int(b["level"]) == 1 and int(b["gold"]) == 0 and b["hall"].size() == keep_hall, "prestige resets progress but keeps renown and the hall")
	check(Progress.tier_unlocked(Data, b, "relic"), "relic boosters unlock after prestige")
	printerr("action flow: %d failures" % failures)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://action_flow_profile.json"))
	get_tree().quit(1 if failures > 0 else 0)
