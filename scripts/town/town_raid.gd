class_name TownRaid
extends Node2D
## A defence raid on the Town (TownRules.next_raid): one short battle on the deck battle engine. A single wave of the
## raid's stage army (raid.troops soldiers, no boss) attacks the town arena (DeckField's "town" scenario: an open plain
## inside the palisade wings). Defending: the king (with the Town's small stat step), his elite guard (with a barracks)
## and a small town militia of recruit squads that grows with the era. The king's abilities work as in a run.
## The end settles the raid (TownRules.raid_result) and shows what it brought; then `ended` returns to the Town.

signal ended(res: Dictionary)

const ARENA := {"scenario": "town", "title": "The Town Gates", "rise": 0.0, "fort": "", "biome": "meadow"}
## Militia squads beyond the three starters, and their rarity, by era (index: era).
const MILITIA_EXTRA := [0, 0, 1, 1, 2, 2, 3, 4, 6, 7, 8, 9, 10]
const MILITIA_IDS := ["militia_spear", "militia_archer", "pitchfork_brawler", "crossbow_squire", "shieldmaiden", "yumi_archer", "legionary", "village_priest"]
const MILITIA_RARITY := ["common", "common", "common", "uncommon", "uncommon", "rare", "rare", "epic", "epic", "legendary", "legendary", "mythic", "mythic"]

var raid := {}
var run: DeckRun
var field: DeckField
var ui: CanvasLayer
var panel: Control
var result := {}
var autostart := -1.0     # tests: start the battle after this many seconds (-1: wait for the player)
var settle_time := -1.0   # the clock the result is settled at (tests pass their own)


func setup(raid_: Dictionary, seed_: int = -1) -> TownRaid:
	raid = raid_.duplicate(true)
	run = DeckRun.new(Data, seed_ if seed_ >= 0 else int(float(raid.get("at", 1.0))) % 1000000 + 7)
	run.acct = Supply.fresh(Data)
	run.setup_raid(raid)
	if Game.p["bpa"].get("town") is Dictionary:
		run.town_power = TownRules.power(Game.p)
	_muster_militia(int(raid.get("era", 1)))
	return self


## The town militia: the starter recruits plus, with a barracks, a few more squads as the era rises (better trained, too). Each is its own
## squad on its own plot (a split key keeps the same recruit from merging into one stack).
func _muster_militia(era: int) -> void:
	var e := clampi(era, 0, MILITIA_EXTRA.size() - 1)
	# the barracks drills them: without one only the three starters turn out, less trained (losable from mid-eras)
	var drilled := bool(run.town_power.get("barracks", false))
	var r := str(MILITIA_RARITY[e if drilled else e / 2])
	for s in run.stacks:
		s["card"]["r"] = r
	for k in (int(MILITIA_EXTRA[e]) if drilled else 0):
		var c := DeckCards.make(Data, "recruit", str(MILITIA_IDS[k % MILITIA_IDS.size()]), 0, r)
		c["split"] = 500 + k
		var sid := run.add_card(c)
		for t in run.board.tiles():
			if run.board.at(t) < 0 and t != run.board.king:
				run.place(sid, t)
				break
	run.retinue = -1


func _ready() -> void:
	field = DeckField.new().setup(run)
	field.battlefield_override = ARENA
	field.tod_override = "day"  # raids come by daylight, in fair weather
	field.weather_override = "clear"
	add_child(field)
	field.finished.connect(_on_done)
	field.menu_requested.connect(_pause)
	ui = CanvasLayer.new()
	ui.layer = 14
	add_child(ui)
	var vs := get_viewport_rect().size
	field.view_rect = Rect2(Vector2(20, 60), vs - Vector2(40, 200))
	field.fit_plan_camera()  # close on the defenders and the gate
	Sound.music("music_plan")
	if autostart >= 0.0:
		get_tree().create_timer(autostart).timeout.connect(start)
	else:
		_intro()


## The call to arms over the arena: who comes, who defends, and Defend.
func _intro() -> void:
	var v := _panel("RAID ON THE TOWN")
	var W := run.next_wave()
	var P := run.town_power
	var who := "Your king"
	if not run.guard().is_empty():
		who += ", the %s" % str(run.guard()["name"])
	who += " and %d militia squads" % run.stacks.size()
	var l := UIKit.label("%d raiders of %s march on the town.\n%s hold the gates." % [int(raid.get("troops", 0)),
		str(W.get("army_name", Data.deck_f[W["army"]]["name"])), who], 18, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(460, 0)
	v.add_child(l)
	if not (P.get("equipped", []) as Array).is_empty():
		var names: Array = (P["equipped"] as Array).map(func(a): return str(a["name"]))
		v.add_child(UIKit.label("King's abilities: " + ", ".join(names) + ("" if DisplayServer.is_touchscreen_available() else " (Q / E)"), 14, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	var go := UIKit.style(UIKit.button("DEFEND!", start, 26, Vector2(300, 64)), "cta")
	go.name = "Defend"
	go.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(go)


func start() -> void:
	if field.state != "plan":
		return
	_close()
	if not run.begin_battle():
		return
	field.start_battle()


func _on_done(out: Dictionary) -> void:
	var won := not bool(out.get("king_dead", false))
	var now := settle_time if settle_time >= 0.0 else Time.get_unix_time_from_system()
	result = TownRules.raid_result(Game.p, won, now)
	result["time"] = float(out.get("time", 0.0))
	Game.save()
	var v := _panel("THE RAID IS BEATEN OFF" if won else "THE RAIDERS BROKE IN")
	var txt := ""
	if won:
		txt = "The town is safe. +%d coin for the treasury." % int(result.get("coin", 0))
		Sound.sfx("victory")
	else:
		var b := TownRules.find(Game.p, int(result.get("damaged", -1)))
		txt = ("The king fell back and the raiders damaged the %s. Repair it in the town (%d coin)." % [
			str(TownRules.type_def(str(b["type"])).get("name", "building")).to_lower(), int(result.get("fee", 0))]) if not b.is_empty() else "The king fell back; the raiders plundered what they could."
		Sound.sfx("defeat")
	var l := UIKit.label(txt, 18, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(460, 0)
	v.add_child(l)
	var back := UIKit.style(UIKit.button("Back to the town", func(): ended.emit(result), 22, Vector2(320, 58)), "primary")
	back.name = "Back"
	back.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(back)


func _pause() -> void:
	if panel:
		return
	field.paused = true
	var v := _panel("PAUSED")
	v.add_child(UIKit.style(UIKit.button("Resume", func(): _close(); field.paused = false, 22, Vector2(300, 56)), "primary"))
	v.add_child(UIKit.style(UIKit.button("Abandon the defence (a loss)", func():
		_close()
		field.paused = false
		field.state = "done"
		field.hud.visible = false
		_on_done({"king_dead": true, "time": field.t}), 18, Vector2(300, 50)), "danger"))


func _panel(title: String) -> VBoxContainer:
	_close()
	var c := CenterContainer.new()
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.add_child(c)
	panel = c
	var pc := PanelContainer.new()
	pc.add_theme_stylebox_override("panel", UIKit.sbt("panel_dark", 6, Vector4(26, 20, 26, 22)))
	c.add_child(pc)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	pc.add_child(v)
	v.add_child(UIKit.title_label(title, 34, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	return v


func _close() -> void:
	if panel:
		panel.queue_free()
		panel = null
