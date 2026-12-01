extends Node
## End-to-end glue test with the real scenes (autoloads on):
##   godot --headless --path . res://tests/flow_test.tscn
## Drives an expedition: dig a pack, open it in the field, fight, send an army home,
## then lose every army and check the village survives.

var failures := 0


func check(cond: bool, msg: String) -> void:
	if not cond:
		failures += 1
		printerr("FAIL: " + msg)
	else:
		printerr("ok  - " + msg)


func _ready() -> void:
	get_tree().create_timer(90.0).timeout.connect(func():
		printerr("FAIL: flow test timed out")
		get_tree().quit(1))
	Game.save_path = "user://flow_profile.json"
	Game.new_profile()
	var starter := int(Game.p["village"]["armies"][0]["id"])
	# Village economy: a second army fishes for three hours of simulated time, then supplies are bought.
	var fisher := PackRules.open_pack(Data, {"uid": 1, "f": "tide", "tier": "field", "seed": 77}, Game.take_uids(20))
	fisher["job"] = "fishing"
	Game.p["village"]["armies"].append(fisher)
	Game.p["silver"] = 0.0
	Game.p["village"]["last_tick"] = GameState.now() - 3.0 * 3600.0
	var earned := Game.accrue(GameState.now())
	check(earned > 30.0, "three hours of fishing earn Silver (%.0f)" % earned)
	check(Game.buy_supply("rations") and Game.buy_supply("armor"), "Silver buys a rations crate and armour")
	Game.start_expedition([starter], [], 2285999451)
	check(int(Game.field_armies()[0]["rations"]) == int(Data.exp_cfg("start_rations")) + 5 and int(Game.field_armies()[0]["armor"]) == 1, "the supplies went out with the army")
	check(not Game.find_village_army(int(fisher["id"])).is_empty(), "the fishing army stayed home, safe")
	var ex := Expedition.new()
	add_child(ex)
	await get_tree().process_frame

	# Walk to the first pack and dig it up.
	var g: UnitGroup = ex.groups[ex.selected]
	var first: Dictionary = ex.world["sites"][0]
	ex.move_target = Vector2(first["pos"][0], first["pos"][1])
	for i in 80:
		ex._process(0.1)
	check(ex.action_kind == "dig", "army reaches the first buried pack")
	ex._on_action()
	for i in 12:
		ex._process(0.1)
	check(Game.expd()["satchel"].size() == 1, "digging puts the pack in the satchel")
	check(not ex.sites.has(first["id"]), "dug-up cache disappears from the map")

	# Open it in the field: the army exists before the reveal finishes.
	ex._open_satchel()
	var uid := int(Game.expd()["satchel"][0]["uid"])
	var panel: Control = ex.overlay.get_child(ex.overlay.get_child_count() - 1)
	ex._open_pack(uid, panel.get_child(1))
	check(Game.field_armies().size() == 2, "opened pack is saved as an army immediately")
	var pv: PackView = null
	for c in ex.overlay.get_children():
		if c is PackView:
			pv = c
	check(pv != null, "pack reveal opens")
	pv.finished.emit()
	await get_tree().process_frame
	check(ex.groups.size() == 2, "new army marches onto the map after the reveal")
	check(Game.village_tier() == 1, "village grows to tents after the first pack")

	# Fight the nearest roamer.
	var en: Dictionary = {}
	for e in ex.enemies:
		if e["kind"] == "roamer":
			en = e
			break
	var br := BattleRules.new()
	br.setup(Data, [Game.field_armies()[0]], en["army"], 7)
	while not br.is_over():
		br.start_round()
		var plays: Array = []
		for i in br.hand.slice(0, br.plays_allowed()):
			plays.append({"i": i, "target": -1})
		br.resolve(plays)
	var out := br.outcome()
	var before_mem: int = Game.p["memorial"].size()
	var bv := BattleView.new()
	ex.overlay.add_child(bv)
	ex._after_battle(out, bv, en, [int(Game.field_armies()[0]["id"])])
	check(Game.p["memorial"].size() == before_mem + out["dead"].size(), "every fallen card is carved on the memorial")
	if out["won"]:
		check(Game.expd()["defeated"].has(en["id"]), "a beaten army stays beaten (saved)")
	if not out.get("capturable", []).is_empty() and out["won"]:
		check(ex.paused, "a crushing win pauses for the prisoner choice")
		var cap_root: Control = ex.overlay.get_child(ex.overlay.get_child_count() - 1)
		ex._close_panel(cap_root.get_child(1))
	check(not ex.paused, "world resumes after the battle")

	# Round 2 glue: weather, rumours, wells, nightfall and dawn, the go-home order.
	check(Data.world["weather"].has(ex.weather), "the day has weather (%s)" % ex.weather)
	ex._rumour("Test rumour of")
	check(not Game.expd()["rumours"].is_empty(), "a rumour pins an unclaimed pack")
	var well: Dictionary = {}
	for st in ex.world["sites"]:
		if st["kind"] == "well":
			well = st
			break
	var gsel: UnitGroup = ex.groups[ex.selected]
	gsel.position = Vector2(well["pos"][0], well["pos"][1]) + Vector2(4, 0)
	ex._update_action()
	check(ex.action_kind == "well", "standing at a well offers water")
	var r0 := int(Game.find_field_army(ex.selected)["rations"])
	ex._on_action()
	check(int(Game.find_field_army(ex.selected)["rations"]) == r0 + int(Data.world["expedition"]["well_rations"]), "the well refills rations")
	var n_enemies := ex.enemies.size()
	var dl := float(Data.world["expedition"]["day_length"])
	Game.expd()["time"] = dl * 0.7
	ex._process(0.05)
	check(ex.is_night() and ex.enemies.size() > n_enemies, "night falls and stalkers spawn")
	Game.expd()["time"] = dl * 1.05
	ex._process(0.05)
	check(int(Game.expd()["nights"]) >= 1, "surviving the night counts toward goals")
	check(ex.pathing.path(gsel.position, ex.home_pos).size() > 2, "A* finds a road home")


	# Send one army home (if the fight left more than one standing).
	if Game.field_armies().size() < 2:
		var extra := Game.open_satchel_pack(-1, Vector2.ZERO)  # no-op: satchel empty
		check(extra.is_empty(), "no phantom pack can be opened")
		Game.add_to_satchel({"uid": Game.take_uids(1), "f": "marsh", "tier": "field", "seed": 3}, "")
		var army := Game.open_satchel_pack(int(Game.expd()["satchel"][0]["uid"]), ex.home_pos)
		ex._add_group(army, ex.home_pos)
	var home_id := int(Game.field_armies()[-1]["id"])
	ex._order_home(home_id)
	check(ex.orders.has(home_id), "an army can be ordered home")
	ex.groups[home_id].position = ex.home_pos + Vector2(40, 0)
	ex.orders[home_id] = PackedVector2Array([ex.home_pos])
	ex.paused = false
	for k in 20:
		ex._process(0.1)
		if not Game.find_village_army(home_id).is_empty():
			break
	check(not Game.find_village_army(home_id).is_empty(), "army sent home is safe in the village")
	check(Game.in_expedition(), "the expedition goes on with the armies still out")

	# Lose the rest: the expedition ends, the village endures.
	var ended := [""]
	ex.ended.connect(func(k): ended[0] = k)
	var last: Dictionary = Game.field_armies()[0]
	var dead: Array = []
	for c in last["cards"]:
		dead.append({"uid": c["uid"], "n": c["n"], "t": c["t"]})
	ex._after_battle({"won": false, "result": "loss", "dead": dead, "survivors": [], "armor": {}, "enemy_dead": 0}, BattleView.new(), ex.enemies[0], [int(last["id"])])
	check(not Game.in_expedition(), "losing every army ends the expedition")
	check(not Game.find_village_army(home_id).is_empty(), "the village keeps the army that made it home")
	check(Game.p["last_expedition"]["lost"] == true, "the loss is reported to the village")

	DirAccess.remove_absolute(ProjectSettings.globalize_path(Game.save_path))
	print("flow test: %d failures" % failures)
	get_tree().quit(1 if failures > 0 else 0)
