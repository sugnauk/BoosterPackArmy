class_name Camp
extends Control
## The hub between expeditions: buy and open boosters, pick an army, equip the general, trade, upgrade,
## read the journal and Hall of Fame, and prestige. The old village is still reachable as a keepsake.

signal deploy(run: Dictionary)
signal to_village

var db: DataDB
var b: Dictionary
var tab := "expedition"
var content: VBoxContainer
var header: Label
var xp_bar: ProgressBar
var msg: Label
var sealed_pick: Array = []
var booster: BoosterView
var nav: VBoxContainer
const TABS := [["expedition", "Expedition"], ["general", "General"], ["merchant", "Merchant"], ["upgrades", "Upgrades"],
	["journal", "Journal"], ["hall", "Hall of Fame"], ["prestige", "Prestige"], ["settings", "Settings"]]


func _ready() -> void:
	db = Data
	b = Game.p["bpa"]
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color(0.07, 0.06, 0.09)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	if get_viewport_rect().size.y >= 600.0:
		_scenery()
	var outer := VBoxContainer.new()
	outer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	outer.offset_left = 12
	outer.offset_right = -12
	outer.offset_top = 8
	outer.offset_bottom = -8
	add_child(outer)
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 14)
	outer.add_child(top)
	top.add_child(UIKit.label("CAMP", 30, UIKit.GOLD))
	header = UIKit.label("", 19, UIKit.INK)
	header.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(header)
	xp_bar = ProgressBar.new()
	xp_bar.custom_minimum_size = Vector2(160, 14)
	xp_bar.show_percentage = false
	xp_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	xp_bar.add_theme_stylebox_override("background", UIKit.box(Color(0.12, 0.1, 0.12), Color(0.4, 0.3, 0.2), 1, 3, 0))
	xp_bar.add_theme_stylebox_override("fill", UIKit.box(Color(0.4, 0.7, 1.0), Color(0.6, 0.85, 1.0), 1, 3, 0))
	top.add_child(xp_bar)
	msg = UIKit.label("", 16, UIKit.GREEN)
	msg.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	outer.add_child(msg)
	var body := HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_theme_constant_override("separation", 12)
	outer.add_child(body)
	var nav_scroll := ScrollContainer.new()
	nav_scroll.custom_minimum_size = Vector2(196, 0)
	nav_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	body.add_child(nav_scroll)
	nav = VBoxContainer.new()
	nav.custom_minimum_size = Vector2(186, 0)
	nav.add_theme_constant_override("separation", 5)
	nav_scroll.add_child(nav)
	for t in TABS:
		nav.add_child(UIKit.button(t[1], _set_tab.bind(t[0]), 19, Vector2(186, 46)))
	var scroll := ScrollContainer.new()
	scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	body.add_child(scroll)
	content = VBoxContainer.new()
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	content.add_theme_constant_override("separation", 8)
	scroll.add_child(content)
	Sound.music("music_village")
	if Game.bpa_note != "":
		_say(Game.bpa_note)
		Game.bpa_note = ""
	elif int(b["runs"]) == 0:
		_say("Welcome, General. Open boosters, pick one army, and lead it into the wild. Bring it home alive with loot, or lose it trying.")
	_refresh()


func _scenery() -> void:
	# a small campfire scene in the lower left, under the menu
	var fire := UIKit.tex_rect(UIKit.tex("res://assets/gen/props/campfire.png"), 4.0)
	if fire.texture.get_width() >= 32:
		var a := AtlasTexture.new()
		a.atlas = fire.texture
		a.region = Rect2(0, 0, 16, 16)
		fire.texture = a
		fire.custom_minimum_size = Vector2(64, 64)
		fire.size = fire.custom_minimum_size
	fire.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	fire.position = Vector2(80, -90)
	add_child(fire)
	var g := AtlasTexture.new()
	g.atlas = UIKit.tex("res://assets/gen/army/general.png")
	g.region = Rect2(0, 0, 24, 24)
	var gr := UIKit.tex_rect(g, 3.0)
	gr.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	gr.position = Vector2(20, -100)
	add_child(gr)
	for k in 2:
		var tent := UIKit.tex_rect(UIKit.tex("res://assets/gen/buildings/tent_steppe.png"), 2.5)
		tent.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
		tent.position = Vector2(10 + k * 110, -190 - k * 12)
		tent.modulate = Color(0.7, 0.65, 0.7)
		add_child(tent)


func _say(t: String, col: Color = UIKit.GREEN) -> void:
	msg.text = t
	msg.add_theme_color_override("font_color", col)


func _set_tab(t: String) -> void:
	tab = t
	_say("")
	_refresh()


func _save_refresh() -> void:
	Game.save()
	_refresh()


func _refresh() -> void:
	var lv := int(b["level"])
	header.text = "Gold %d    Salvage %d    Renown %d    Level %d%s" % [int(b["gold"]), int(b["salvage"]), int(b["renown"]), lv,
		("    Prestige %d" % int(b["prestige"])) if int(b["prestige"]) > 0 else ""]
	var bounds := Progress.xp_bounds(db, lv)
	xp_bar.min_value = bounds.x
	xp_bar.max_value = bounds.y
	xp_bar.value = int(b["xp"])
	for i in TABS.size():
		var bt: Button = nav.get_child(i)
		bt.modulate = Color(1.25, 1.1, 0.8) if TABS[i][0] == tab else Color.WHITE
	UIKit.clear(content)
	call("_tab_" + tab)


func _h(t: String) -> void:
	content.add_child(UIKit.label(t, 22, UIKit.GOLD))


func _p(t: String, col: Color = UIKit.INK, size: int = 16) -> Label:
	var l := UIKit.label(t, size, col)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	content.add_child(l)
	return l


func _row(text: String, col: Color, buttons: Array) -> void:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	var l := UIKit.label(text, 16, col)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(l)
	for bt in buttons:
		h.add_child(bt)
	content.add_child(h)


# ------------------------------------------------------------------ expedition
func _tab_expedition() -> void:
	_h("Region")
	var rf := HFlowContainer.new()
	rf.add_theme_constant_override("h_separation", 8)
	rf.add_theme_constant_override("v_separation", 8)
	content.add_child(rf)
	for rid in db.act["regions"]:
		var Rg: Dictionary = db.act["regions"][rid]
		var ok := Progress.region_unlocked(db, b, rid)
		var label: String = Rg["name"] if ok else "%s (level %d)" % [Rg["name"], int(Rg["level"])]
		var bt := UIKit.button(label, func(): b["region"] = rid; _refresh(), 17, Vector2(200, 48))
		bt.disabled = not ok
		if b["region"] == rid:
			bt.modulate = Color(1.3, 1.15, 0.7)
		rf.add_child(bt)
	var cur: Dictionary = db.act["regions"][b["region"]]
	_p("%s: %s Boss: %s. Danger x%.1f, loot x%.1f." % [cur["name"], cur["desc"], db.act["bosses"][cur["boss"]]["name"], float(cur["mult"]), float(cur["loot"])], UIKit.DIM, 15)
	_h("Boosters (open %d, keep one army)" % Progress.booster_count(b))
	for tid in db.act["pack_tiers"]:
		if tid == "sealed":
			continue
		var T: Dictionary = db.act["pack_tiers"][tid]
		var ok := Progress.tier_unlocked(db, b, tid)
		var w := ArmyGen.rarity_weights(T["odds"], Progress.gen_opts(b)["luck"])
		var tot := 0.0
		var hi := 0.0
		for i in w.size():
			tot += w[i]
			if i >= 3:
				hi += w[i]
		var cost := int(T["cost"])
		var price := "Free" if cost == 0 else "%d %s" % [cost, T["cur"]]
		var desc := "%s: %s. %d-%d cards each, Epic or better %.1f%% per card." % [T["name"], price, int(T["cards"][0]), int(T["cards"][1]), hi / tot * 100.0]
		if not ok:
			desc += "  (unlocks after your first prestige)" if T.has("prestige") else "  (unlocks at level %d)" % int(T["level"])
		var bt := UIKit.button("Open", _open_boosters.bind(tid), 18, Vector2(120, 48))
		bt.disabled = not ok or not Progress.can_afford(b, T["cur"], cost)
		_row(desc, UIKit.INK if ok else UIKit.DIM, [bt])
	if b["sealed"].size() > 0:
		_h("Sealed field boosters")
		_p("Found on earlier expeditions. Add them to the choice for free.", UIKit.DIM, 14)
		for i in b["sealed"].size():
			var on := sealed_pick.has(i)
			var bt := UIKit.button("Included" if on else "Include", func(): (sealed_pick.erase(i) if sealed_pick.has(i) else sealed_pick.append(i)); _refresh(), 16, Vector2(130, 44))
			_row("Sealed booster #%d" % (i + 1), Color(0.6, 1, 0.9), [bt])
	_h("Your general")
	var lo := Progress.loadout(b)
	var parts: Array = []
	for s in Progress.SLOTS:
		if lo.has(s):
			parts.append("%s: %s" % [s.capitalize(), Progress.item_name(db, lo[s])])
	_p(", ".join(parts) if not parts.is_empty() else "No gear equipped.", UIKit.INK, 15)


func _open_boosters(tid: String) -> void:
	var packs := Progress.buy_boosters(db, b, tid, randi(), sealed_pick)
	if packs.is_empty():
		_say("You can't afford that booster.", UIKit.RED)
		return
	sealed_pick.clear()
	var armies := Progress.open_all(db, b, packs)
	Game.save()
	booster = BoosterView.new()
	add_child(booster)
	var rr := func(a: Dictionary) -> Dictionary:
		var r := Progress.reroll(db, b, a)
		Game.save()
		return r
	booster.open(armies, rr)
	booster.chosen.connect(_chose.bind(armies))


func _chose(idx: int, armies: Array) -> void:
	var removed := Progress.deploy_check(db, b)
	var gain := Progress.choose(db, b, armies, idx, b["region"], randi())
	Game.save()
	if not removed.is_empty():
		_say("Some gear was unequipped: it can't be used yet.", UIKit.RED)
	Sound.sfx("horn")
	var run: Dictionary = b["run"]
	run["salvaged"] = gain
	deploy.emit(run)


# ------------------------------------------------------------------ general
func _tab_general() -> void:
	_h("Loadout")
	_p("Gear found on an expedition can be used from the next expedition on. Bought gear can be used straight away.", UIKit.DIM, 14)
	var lo := Progress.loadout(b)
	for s in Progress.SLOTS:
		var text := ""
		var btns: Array = []
		if not Progress.slot_unlocked(db, b, s):
			text = "%s: locked until level %d" % [s.capitalize(), int(db.act["slots"][s])]
		elif lo.has(s):
			var it: Dictionary = lo[s]
			text = "%s: %s. %s" % [s.capitalize(), Progress.item_name(db, it), db.act["equipment"][it["id"]]["desc"]]
			btns.append(UIKit.button("Remove", func(): Progress.unequip(b, s); _save_refresh(), 15, Vector2(100, 42)))
		else:
			text = "%s: empty" % s.capitalize()
		_row(text, UIKit.INK, btns)
	_h("Stash (%d / %d)" % [b["stash"].size(), int(db.act["progression"]["stash_size"])])
	var equipped := {}
	for s in b["loadout"]:
		equipped[int(b["loadout"][s])] = s
	for it in b["stash"]:
		var E: Dictionary = db.act["equipment"][it["id"]]
		var uid := int(it["uid"])
		var btns: Array = []
		var status := ""
		if equipped.has(uid):
			status = " (equipped)"
		elif not Progress.usable(b, it):
			status = " (usable next expedition)"
		else:
			btns.append(UIKit.button("Equip", _equip.bind(uid), 15, Vector2(90, 42)))
		var fc := Progress.forge_cost(db, it)
		if fc >= 0:
			var fb := UIKit.button("Forge %d" % fc, func(): (_say("Forged.") if Progress.forge(db, b, uid) else _say("Not enough salvage.", UIKit.RED)); _save_refresh(), 14, Vector2(100, 42))
			fb.disabled = int(b["salvage"]) < fc
			btns.append(fb)
		btns.append(UIKit.button("Scrap", func(): _say("+%d salvage" % Progress.dismantle(db, b, uid)); _save_refresh(), 14, Vector2(80, 42)))
		_row("%s [%s]: %s%s" % [Progress.item_name(db, it), E["slot"], E["desc"], status], db.arar_color(it["r"]), btns)


func _equip(uid: int) -> void:
	var it := Progress.find_item(b, uid)
	var s: String = db.act["equipment"][it["id"]]["slot"]
	if s == "relic":
		s = "relic1"
		if b["loadout"].has("relic1") and Progress.slot_unlocked(db, b, "relic2") and not b["loadout"].has("relic2"):
			s = "relic2"
	var err := Progress.equip(db, b, s, uid)
	_say(err if err != "" else "Equipped.", UIKit.RED if err != "" else UIKit.GREEN)
	_save_refresh()


# ------------------------------------------------------------------ merchant and upgrades
func _tab_merchant() -> void:
	_h("Merchant")
	_p("New stock after every expedition.", UIKit.DIM, 14)
	var stock := Progress.shop_stock(db, b)
	for i in stock.size():
		var it: Dictionary = stock[i]
		var E: Dictionary = db.act["equipment"][it["id"]]
		var bt := UIKit.button("Buy %d" % int(it["price"]), func(): (_say("Bought.") if Progress.buy_item(db, b, i) else _say("Can't buy that (gold or stash space).", UIKit.RED)); _save_refresh(), 15, Vector2(120, 44))
		bt.disabled = int(b["gold"]) < int(it["price"])
		_row("%s [%s]: %s" % [Progress.item_name(db, it), E["slot"], E["desc"]], db.arar_color(it["r"]), [bt])
	if stock.is_empty():
		_p("Sold out until the next expedition.", UIKit.DIM)


func _tab_upgrades() -> void:
	_h("Upgrades (Gold)")
	for id in db.act["progression"]["upgrades"]:
		var U: Dictionary = db.act["progression"]["upgrades"][id]
		var lv := Progress.upg(b, id)
		var c := Progress.upgrade_cost(db, b, id)
		var bt := UIKit.button("Max" if c < 0 else "Buy %d" % c, func(): Progress.buy_upgrade(db, b, id); _save_refresh(), 15, Vector2(120, 44))
		bt.disabled = c < 0 or int(b["gold"]) < c
		_row("%s (%d/%d): %s" % [U["name"], lv, U["cost"].size(), U["desc"]], UIKit.INK, [bt])


# ------------------------------------------------------------------ journal and hall
func _tab_journal() -> void:
	var J: Dictionary = b["journal"]
	_h("Factions (%d / %d)" % [J["factions"].size(), db.factions_a.size()])
	for fid in db.factions_a:
		var F: Dictionary = db.factions_a[fid]
		if J["factions"].has(fid):
			_p("%s (%s), opened %dx. %s" % [F["name"], F["rarity"], int(J["factions"][fid]), F["signature"]], db.arar_color(F["rarity"]), 15)
		else:
			_p("??? (%s)" % ("secret" if F["rarity"] == "secret" else F["rarity"]), UIKit.DIM, 15)
	_h("Units seen: %d" % J["units"].size())
	_h("Finishes")
	var fins: Array = []
	for f in db.act["finish_order"]:
		fins.append("%s %s" % [db.act["finishes"][f]["name"], str(int(J["finishes"][f])) if J["finishes"].has(f) else "???"])
	_p(", ".join(fins), UIKit.INK, 15)
	_h("Cards by rarity")
	var rs: Array = []
	for r in db.act["rarity_order"]:
		rs.append("%s %d" % [r.capitalize(), int(J["rarities"].get(r, 0))])
	_p(", ".join(rs), UIKit.INK, 15)
	_h("Synergies discovered")
	var syn: Array = []
	for s in db.act["synergies"]:
		syn.append(("%s: %s" % [s["name"], s["desc"]]) if J["synergies"].has(s["id"]) else "??? (a hidden combination)")
	_p("\n".join(syn), UIKit.INK, 14)
	_h("Equipment found: %d of %d" % [J["equipment"].size(), db.act["equipment"].size()])
	_h("Bestiary")
	for mid in db.act["monsters"]:
		var M: Dictionary = db.act["monsters"][mid]
		_p(("%s (%s): %d slain" % [M["name"], M["role"], int(J["monsters"][mid])]) if J["monsters"].has(mid) else "???", UIKit.INK, 14)
	_h("Bosses")
	for bid in db.act["bosses"]:
		_p(("%s: slain %dx" % [db.act["bosses"][bid]["name"], int(J["bosses"][bid])]) if J["bosses"].has(bid) else "??? (undefeated)", Color(1, 0.6, 0.9), 15)
	var R: Dictionary = b["records"]
	_h("Records")
	_p("Extractions %d, deaths %d, longest expedition %d:%02d, most kills %d, bosses slain %d, boosters opened %d" % [int(R["extractions"]),
		int(R["deaths"]), int(R["best_time"]) / 60, int(R["best_time"]) % 60, int(R["most_kills"]), int(R["bosses"]), int(R["boosters"])], UIKit.INK, 15)
	if not J["legacy"].is_empty():
		_h("From the old village")
		var tot := 0
		for k in J["legacy"]:
			tot += int(J["legacy"][k])
		_p("Your first collection book: %d card types, %d cards pulled." % [J["legacy"].size(), tot], UIKit.DIM, 15)


func _tab_hall() -> void:
	_h("Hall of Fame")
	if b["hall"].is_empty():
		_p("No expeditions yet.", UIKit.DIM)
	for e in b["hall"]:
		var a: Dictionary = e["army"]
		var Rg: Dictionary = db.act["regions"].get(e["region"], {"name": "?"})
		_p("%s  %s in %s, %d:%02d, %d kills%s, score %d" % ["EXTRACTED" if e["extracted"] else "Fell", a["name"], Rg["name"], int(e["time"]) / 60,
			int(e["time"]) % 60, int(e["kills"]), (", %d bosses" % int(e["bosses"])) if int(e.get("bosses", 0)) > 0 else "", int(e["score"])],
			UIKit.GREEN if e["extracted"] else UIKit.RED, 16)
		var strip := HFlowContainer.new()
		strip.add_theme_constant_override("h_separation", 2)
		for c in a["cards"]:
			strip.add_child(ACard.new().setup(c, a["faction"], 0.55, true))
		content.add_child(strip)


# ------------------------------------------------------------------ prestige and settings
func _tab_prestige() -> void:
	var P: Dictionary = db.act["progression"]["prestige"]
	_h("Prestige")
	_p("Start over to grow stronger: Gold, Salvage, upgrades, stash, sealed boosters and your level reset. Renown, perks, the journal, records and the Hall of Fame stay. Needs level %d and a boss kill." % int(P["level"]), UIKit.INK, 15)
	var ready := Progress.prestige_ready(db, b)
	var do_p := func() -> void:
		var g := Progress.do_prestige(db, b)
		_say("Prestige! +%d Renown." % g)
		_save_refresh()
	var bt := UIKit.button("Prestige now (+%d Renown)" % Progress.prestige_gain(db, b), do_p, 18, Vector2(320, 52))
	bt.disabled = not ready
	content.add_child(bt)
	_h("Renown perks (Renown: %d)" % int(b["renown"]))
	for id in P["perks"]:
		var K: Dictionary = P["perks"][id]
		var c := Progress.perk_cost(db, b, id)
		var pb := UIKit.button("Max" if c < 0 else "Buy %d" % c, func(): Progress.buy_perk(db, b, id); _save_refresh(), 15, Vector2(120, 44))
		pb.disabled = c < 0 or int(b["renown"]) < c
		_row("%s (%d/%d): %s" % [K["name"], Progress.perk(b, id), K["cost"].size(), K["desc"]], Color(0.75, 0.9, 1.0), [pb])
	_p("Relic Boosters (bought with Renown) unlock after your first prestige.", UIKit.DIM, 14)


func _tab_settings() -> void:
	_h("Settings")
	var S: Dictionary = Game.p["settings"]
	for pair in [["music", "Music"], ["sfx", "Sound effects"], ["haptics", "Vibration"], ["low_fx", "Low effects (no dynamic lights)"], ["reduced_flashes", "Reduced flashes"]]:
		var key: String = pair[0]
		var on: bool = bool(S.get(key, false))
		var tog := func() -> void:
			S[key] = not bool(S.get(key, false))
			Sound.refresh_music()
			_save_refresh()
		_row("%s: %s" % [pair[1], "on" if on else "off"], UIKit.INK, [UIKit.button("Toggle", tog, 15, Vector2(110, 44))])
	_row("Fullscreen", UIKit.INK, [UIKit.button("Toggle", func(): UIKit.toggle_fullscreen(), 15, Vector2(110, 44))])
	var sizes: Array = []
	for opt in [[1.0, "Normal"], [1.15, "Large"], [1.3, "Huge"]]:
		var f: float = opt[0]
		var set_size := func() -> void:
			S["ui_scale"] = f
			get_tree().root.content_scale_factor = f * UIKit.auto_scale()
			_save_refresh()
		sizes.append(UIKit.button(opt[1], set_size, 15, Vector2(90, 44)))
	_row("Text size", UIKit.INK, sizes)
	_h("The old village")
	_p("Your village from the earlier version of the game is kept as it was. Visit it for old times' sake (it plays the old card-battle mode).", UIKit.DIM, 15)
	content.add_child(UIKit.button("Visit the old village", func(): to_village.emit(), 18, Vector2(280, 50)))
	_h("Controls")
	_p("Desktop: WASD move, mouse aim, LMB attack (hold for a charged sweep), RMB block (just before a hit: parry), Space dodge, Q/E gear abilities, R army ability, 1 Rally, 2 Charge, 3 Hold, 4 Retreat, F use, Esc pause.\nTouch: left stick to move; buttons on the right. Attacks auto-aim at the nearest monster; commands aim at the nearest enemy group.", UIKit.INK, 14)
