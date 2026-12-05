extends Node
## Drives the real title menu, the hub between runs (scripts/hub.gd): an old save from the Town's days loads (its town
## dropped, its binder and King kept), the title shows MARCH, Binder, King, Records and Settings and no Town, MARCH starts
## a run that ends back on the title, the Binder opens and turns its pages, and the King, Records and Settings open over
## the title with a way back.
##   godot --headless --path . res://tests/hub_flow.tscn

const SAVE := "user://hub_flow_profile.json"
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
	get_tree().create_timer(300.0).timeout.connect(func():
		printerr("FAIL: hub flow timed out")
		get_tree().quit(1))
	Engine.set_meta("headless_test", true)
	Game.save_path = SAVE
	# an old save on disk, from the Town's days: a town with coin, a raid at the gates and a hero offer, heroes, a binder
	var king := KingLook.random(Data, 2)
	king["created"] = true
	var bpa := Progress.fresh()
	bpa["timeline"] = CampaignAges.TIMELINE
	bpa["king"] = king
	bpa["gold"] = 77
	bpa["town"] = {"v": 1, "era": 3, "coin": 4000, "buildings": [{"id": 1, "type": "wonder", "level": 1, "era": 3, "x": -1, "y": -1}],
		"raid": {"at": 1.0, "deadline": 2.0, "era": 3, "stage": 18, "troops": 48}, "hero_offer": {"card": {"src": "recruit", "id": "hoplite", "r": "rare"}, "kills": 30}}
	bpa["heroes_v2"] = [{"id": 1, "card": {"src": "recruit", "id": "hoplite", "r": "rare"}, "kills": 30, "honours": 1}]
	bpa["binder_v2"] = {"slots": {"recruit:hoplite": {"n": 1, "best": "rare"}, "faction:troy:2@3": {"n": 1, "best": "epic"}}, "claimed": {}}
	bpa["journal"]["stages"] = {"3": 1}
	bpa["records"]["deaths"] = 2
	var old := {"v": GameState.VERSION, "uid_next": 1, "packs_opened": 0, "village": {"armies": [], "storehouse": [], "abandoned": 0},
		"memorial": [], "collection": {}, "expedition": null, "stats": {"expeditions": 3, "lost": 0, "best_day": 0, "packs_found": 0},
		"settings": {"music": false, "sfx": true, "ui_scale": 1.0}, "bpa": bpa}
	var f := FileAccess.open(SAVE, FileAccess.WRITE)
	f.store_string(JSON.stringify(old))
	f.close()
	Game.load_or_new()
	var b: Dictionary = Game.p["bpa"]
	check(not b.has("town") and not b.has("heroes_v2"), "an old save loads without its Town and heroes")
	check(b["binder_v2"]["slots"].has("recruit:hoplite") and b["binder_v2"]["slots"].has("faction:troy:2"), "its binder is kept (and brought up to date)")
	check(b["king"]["created"] and int(b["gold"]) == 77 and int(b["records"]["deaths"]) == 2 and b["journal"]["stages"].has("3"),
		"its King, gold, records and campaign progress are kept")
	check(Game.p["settings"]["music"] == false, "its settings are kept")

	# the title is the hub
	var hub := Hub.new()
	add_child(hub)
	await frames(3)
	var dock: Node = hub.find_child("Dock", true, false)
	var names: Array = dock.get_children().map(func(c): return str(c.name))
	check(names == ["DockBinder", "DockKing", "DockRecords", "Play", "DockSettings", "DockFullscreen", "DockSound"],
		"the title offers MARCH, Binder, King, Records and Settings %s" % [names])
	check(not names.has("DockTown") and not _all_text(hub).contains("Town"), "and no Town")

	# the Binder over the title
	(dock.get_node("DockBinder") as Button).pressed.emit()
	await frames(3)
	var bn := hub.binder
	check(bn != null and bn.is_inside_tree() and bn.page_id != "", "the Binder opens over the title on a page you have cards on (%s)" % (bn.page_id if bn else ""))
	check(bn.tabs.get_child_count() > 0 and bn.total_lbl.text.contains("/ 501"), "with its chapter tabs and the whole binder's count (%s)" % bn.total_lbl.text)
	var shown := 0
	for side in [bn.left, bn.right]:
		for pocket in side.get_children():
			if pocket.has_node("Card"):
				shown += 1
	check(shown >= 1, "collected cards sit in their pockets")
	bn.show_page("age1")
	await frames(1)
	var s0 := bn.sheet
	bn.flip(1)
	await get_tree().create_timer(0.5).timeout
	check(bn.sheets() == 1 or bn.sheet == s0 + 1, "the pages turn")
	(bn.find_child("Close", true, false) as Button).pressed.emit()
	await frames(2)
	check(hub.binder == null and hub.overlay == null, "Back closes the Binder")

	# the King, Records and Settings over the title
	for it in [["DockKing", "general"], ["DockRecords", "records"], ["DockSettings", "settings"]]:
		(dock.get_node(str(it[0])) as Button).pressed.emit()
		await frames(3)
		var camp: Camp = null
		if hub.overlay:
			for ch in hub.overlay.get_children():
				if ch is Camp:
					camp = ch
		check(camp != null and camp.tab == str(it[1]), "%s opens the camp on its %s tab" % [it[0], it[1]])
		(hub.overlay.find_child("Back", true, false) as Button).pressed.emit()
		await frames(2)
		check(hub.overlay == null, "and Back returns to the title")

	# MARCH starts a run; the run ends back on the title
	var main: Node = load("res://scripts/main.gd").new()
	main.set_process(false)
	add_child(main)
	hub.queue_free()
	await frames(3)
	var h2: Hub = main.current as Hub
	check(h2 != null, "the game opens on the title")
	(h2.find_child("Play", true, false) as Button).pressed.emit()
	await frames(4)
	var ds := main.current as DeckScreen
	check(ds != null, "MARCH starts a run")
	ds._close_overlay()
	ds.run.close_pack()
	ds.run.pack = {}
	ds.run.state = "over"
	var runs0 := int(b["runs"])
	ds._end_run()
	await frames(2)
	check(int(Game.p["bpa"]["runs"]) == runs0 + 1 and _all_text(ds.overlay).contains("Back to the title"), "the run ends with a way back to the title")
	for btn in ds.overlay.find_children("*", "Button", true, false):
		if (btn as Button).text == "Back to the title":
			(btn as Button).pressed.emit()
	await frames(4)
	check(main.current is Hub, "and the title is the hub again")
	await _level_test(main)
	main.queue_free()
	await frames(2)
	printerr("hub flow: %d failures" % failures)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE))
	get_tree().quit(1 if failures > 0 else 0)


## [level test] The title's Level test opens the picker; wave 40 (auto army) starts a test run there, labelled TEST,
## fights (a quick battle), offers retry / next / the picker, and leaves the save as it was.
func _level_test(main: Node) -> void:
	var before := JSON.stringify(Game.p)
	var disk := FileAccess.get_file_as_string(SAVE)
	var h: Hub = main.current as Hub
	(h.find_child("LevelTest", true, false) as Button).pressed.emit()
	await frames(3)
	var lp: LevelPicker = h.find_child("LevelPicker", true, false)
	var n := 0
	for G in LevelTest.catalogue(Data):
		n += (G["stages"] as Array).size()
	check(lp != null and lp.find_child("W40", true, false) != null and lp.find_child("W101", true, false) != null and n == 100 + LevelTest.ENDLESS.size(),
		"Level test opens the picker: the hundred stages and a few Endless waves (%d)" % n)
	check(_all_text(lp).contains("[BOSS]") and _all_text(lp).contains("Hold the ridge"), "each with its title, army, boss marker and map")
	(lp.find_child("W40", true, false) as Button).pressed.emit()
	await frames(8)
	var ds := main.current as DeckScreen
	check(ds != null and ds.test_wave == 40 and ds.run.wave == 40 and int(ds.run.wins) == 39 and ds.run.conquered.has(39),
		"a pick starts a test run at that wave, as if won through to it")
	check(ds != null and ds.run.deployed().size() >= 3, "with an auto army drawn up (%d companies)" % (ds.run.deployed().size() if ds else 0))
	var hud: Node = ds.get_node_or_null("TestHud") if ds else null
	check(hud != null and _all_text(hud).contains("TEST"), "the HUD says TEST")
	check(Game.muted_saves, "saving is off during the test")
	if ds == null:
		return
	ds.field.quick = true
	ds.field.autopilot = true
	ds.field.fixed_dt = 0.05
	ds.confirm_wave = ds.run.wave
	ds.prompt_wave = ds.run.wave
	ds._start_wave()
	ds._tally_done()
	var g := 0
	while (ds.overlay == null or ds.overlay.find_child("TestNext", true, false) == null) and g < 20000:
		g += 1
		await get_tree().process_frame
	var row: Node = ds.overlay.find_child("TestNext", true, false) if ds.overlay else null
	check(row != null and row.has_node("Retry") and row.has_node("Next") and row.has_node("Picker"),
		"the wave fights to its end (%s) and offers retry, next wave and the picker" % str(ds.run.history[-1].get("outcome", "?") if not ds.run.history.is_empty() else "?"))
	if row == null:
		return
	(row.get_node("Picker") as Button).pressed.emit()
	await frames(5)
	check(main.current is Hub and (main.current as Hub).find_child("LevelPicker", true, false) != null, "back to the picker over the title")
	check(not Game.muted_saves and JSON.stringify(Game.p) == before and FileAccess.get_file_as_string(SAVE) == disk,
		"and the save is untouched (the profile and the file as they were)")
	(main.current as Hub).close_overlay()


## Every Label and Button text under n, joined (to check what the screen says).
func _all_text(n: Node) -> String:
	if n == null:
		return ""
	var t := ""
	if n is Label:
		t += (n as Label).text + "\n"
	elif n is Button:
		t += (n as Button).text + "\n"
	for c in n.get_children():
		t += _all_text(c)
	return t
