class_name Camp
extends Control
## The hub between expeditions: buy and open boosters, pick an army, equip the general, trade, upgrade,
## read the journal and Hall of Fame, and prestige. Embedded in the Home screen as its side panel (the live village shows behind).

signal deploy(run: Dictionary)
signal to_village

var db: DataDB
var b: Dictionary
var tab := "play"
var content: VBoxContainer
var header: Label
var xp_bar: ProgressBar
var msg: Label
var msg_box: PanelContainer
var chips := {}
var level_lbl: Label
var sealed_pick: Array = []
var booster: BoosterView
var nav: Container
var embedded := false
signal changed
signal place_decor(id: String)
signal edit_decor
signal raid_start
signal start_run(seed: int)
signal edit_king
const TABS := [["play", "Play"], ["village", "Village"], ["heroes", "Heroes"], ["general", "King"], ["merchant", "Merchant"], ["upgrades", "Upgrades"],
	["binder", "Binder"], ["journal", "Journal"], ["hall", "Hall of Fame"], ["prestige", "Prestige"], ["settings", "Settings"]]


func _ready() -> void:
	db = Data
	b = Game.p["bpa"]
	if not embedded:
		set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var bg := Panel.new()
	bg.add_theme_stylebox_override("panel", UIKit.sbt("panel_main", 5))
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(bg)
	if not embedded and get_viewport_rect().size.y >= 600.0:
		_scenery()
	var outer := VBoxContainer.new()
	outer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	outer.offset_left = 18
	outer.offset_right = -18
	outer.offset_top = 16
	outer.offset_bottom = -16
	outer.add_theme_constant_override("separation", 8)
	add_child(outer)
	# resources: chips plus the level and its XP bar
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 6)
	outer.add_child(top)
	if not embedded:
		top.add_child(UIKit.heading("HOME", 26, UIKit.GOLD, false))
	chips = {}
	for k in [["gold", "gold"], ["salvage", "salvage"], ["renown", "renown"]]:
		var c := UIKit.chip(k[1], "0", 17, UIKit.INK)
		top.add_child(c)
		chips[k[0]] = c
	header = UIKit.label("", 1, UIKit.INK)
	header.visible = false
	top.add_child(header)
	var lvbox := VBoxContainer.new()
	lvbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	lvbox.add_theme_constant_override("separation", 1)
	top.add_child(lvbox)
	level_lbl = UIKit.label("", 15, UIKit.GOLD, HORIZONTAL_ALIGNMENT_RIGHT)
	lvbox.add_child(level_lbl)
	xp_bar = UIKit.bar("blue", 15)
	xp_bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	lvbox.add_child(xp_bar)
	msg_box = PanelContainer.new()
	msg_box.add_theme_stylebox_override("panel", UIKit.sbt("inset_light", 3, Vector4(12, 6, 12, 8)))
	outer.add_child(msg_box)
	msg = UIKit.label("", 15, UIKit.GREEN)
	msg.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	msg_box.add_child(msg)
	msg_box.visible = false
	msg_box.mouse_filter = Control.MOUSE_FILTER_STOP
	msg_box.gui_input.connect(func(e: InputEvent): if e is InputEventMouseButton and e.pressed: msg_box.visible = false)
	var body: BoxContainer = VBoxContainer.new() if embedded else HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_theme_constant_override("separation", 0 if embedded else 12)
	outer.add_child(body)
	if embedded:
		# a wrapping strip of tabs across the top of the panel
		var flow := HFlowContainer.new()
		flow.add_theme_constant_override("h_separation", 3)
		flow.add_theme_constant_override("v_separation", 3)
		body.add_child(flow)
		nav = flow
		for t in TABS:
			nav.add_child(UIKit.style(UIKit.button(t[1], _set_tab.bind(t[0]), 15, Vector2(0, 36)), "tab"))
	else:
		var nav_scroll := ScrollContainer.new()
		nav_scroll.custom_minimum_size = Vector2(196, 0)
		nav_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		body.add_child(nav_scroll)
		var vnav := VBoxContainer.new()
		vnav.custom_minimum_size = Vector2(186, 0)
		vnav.add_theme_constant_override("separation", 5)
		nav_scroll.add_child(vnav)
		nav = vnav
		for t in TABS:
			nav.add_child(UIKit.style(UIKit.button(t[1], _set_tab.bind(t[0]), 19, Vector2(186, 46)), "tab"))
	var page := PanelContainer.new()
	page.add_theme_stylebox_override("panel", UIKit.sbt("inset_dark", 3, Vector4(14, 12, 8, 12)))
	page.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	page.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(page)
	var scroll := ScrollContainer.new()
	scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	page.add_child(scroll)
	content = VBoxContainer.new()
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	content.add_theme_constant_override("separation", 10)
	scroll.add_child(content)
	Sound.music("music_village")
	if Game.bpa_note != "":
		_say(Game.bpa_note)
		Game.bpa_note = ""
	elif int(b["runs"]) == 0:
		_say("Welcome, Your Majesty. Start a run: build an army from boosters, then lead it on the field yourself. Every run builds this village. (Tap to dismiss.)")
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
	msg_box.visible = t != ""
	msg.add_theme_color_override("font_color", col)


func _set_tab(t: String) -> void:
	tab = t
	_say("")
	_refresh()


func _save_refresh() -> void:
	Game.save()
	_refresh()
	changed.emit()


func _refresh() -> void:
	refresh_header()
	for i in TABS.size():
		var bt: Button = nav.get_child(i)
		UIKit.style(bt, "tab_on" if TABS[i][0] == tab else "tab")
	UIKit.clear(content)
	call("_tab_" + tab)


func refresh_header() -> void:
	var lv := int(b["level"])
	header.text = "Gold %d    Salvage %d    Renown %d    Level %d%s" % [int(b["gold"]), int(b["salvage"]), int(b["renown"]), lv,
		("    Prestige %d" % int(b["prestige"])) if int(b["prestige"]) > 0 else ""]
	UIKit.chip_set(chips["gold"], str(int(b["gold"])))
	UIKit.chip_set(chips["salvage"], str(int(b["salvage"])))
	UIKit.chip_set(chips["renown"], str(int(b["renown"])))
	level_lbl.text = "Level %d%s" % [lv, ("  ·  Prestige %d" % int(b["prestige"])) if int(b["prestige"]) > 0 else ""]
	var bounds := Progress.xp_bounds(db, lv)
	xp_bar.min_value = bounds.x
	xp_bar.max_value = bounds.y
	xp_bar.value = int(b["xp"])


func _h(t: String) -> void:
	content.add_child(UIKit.heading(t, 22))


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
			UIKit.style(bt, "primary")
		rf.add_child(bt)
	var cur: Dictionary = db.act["regions"][b["region"]]
	_p("%s: %s Boss: %s. Danger x%.1f, loot x%.1f." % [cur["name"], cur["desc"], db.act["bosses"][cur["boss"]]["name"], float(cur["mult"]), float(cur["loot"])], UIKit.DIM, 15)
	var day := Progress.today()
	if Progress.daily_ready(b, day):
		var claim := func() -> void:
			var tier := Progress.claim_daily(db, b, day)
			_say("Daily booster: a sealed %s (streak %d). It's in your vault below." % [db.act["pack_tiers"][tier]["name"], int(b["daily"]["streak"])])
			Sound.sfx("holo")
			_save_refresh()
		_row("A free daily booster is waiting (login streak %d)." % int(b["daily"].get("streak", 0)), UIKit.GOLD, [UIKit.button("Claim", claim, 16, Vector2(110, 44))])
	_h("Boosters (open %d, keep one army)" % Progress.booster_count(b))
	_p("An Epic or better is guaranteed within %d boosters." % Progress.pity_left(db, b), UIKit.DIM, 14)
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
		_h("Your vault: sealed boosters")
		_p("Add them to the choice for free, or keep them sealed: field boosters age into better Aged boosters after %d expeditions." % int(db.act["collection"]["vault_age"]), UIKit.DIM, 14)
		for i in b["sealed"].size():
			var on := sealed_pick.has(i)
			var s0: Dictionary = b["sealed"][i]
			var tier := Progress.sealed_tier(db, b, s0)
			var bt := UIKit.button("Included" if on else "Include", func(): (sealed_pick.erase(i) if sealed_pick.has(i) else sealed_pick.append(i)); _refresh(), 16, Vector2(130, 44))
			_row("%s (sealed %d expeditions ago)" % [db.act["pack_tiers"][tier]["name"], int(b["runs"]) - int(s0.get("found", 0))], Color(0.6, 1, 0.9), [bt])
	var nonheroes := 0
	for r in b["village"]["residents"]:
		if not r.get("hero", false):
			nonheroes += 1
	if nonheroes >= 3:
		var drf := func() -> void:
			if Progress.start_draft(db, b, b["region"], randi()):
				Game.save()
				deploy.emit(b["run"])
		_row("Short of boosters? Draft the village militia: up to %d villagers march for free, but the ones who fall don't come back." % int(db.act["home"]["draft"]["max"]),
			UIKit.INK, [UIKit.button("Draft", drf, 15, Vector2(100, 42))])
	var hs := HomeRules.heroes(b)
	if not hs.is_empty():
		_h("Champions: risk your heroes")
		_p("Up to %d heroes can march with the next army: strong, with an active ability (C). If they die, they're gone from your village." % int(db.act["collection"]["max_champions"]), UIKit.DIM, 14)
		var csel: Array = b.get("champ_sel", [])
		b["champ_sel"] = csel
		for r in hs:
			var rid := int(r["id"])
			var picked := csel.has(rid)
			var toggle_c := func() -> void:
				if csel.has(rid):
					csel.erase(rid)
				elif csel.size() < int(db.act["collection"]["max_champions"]):
					csel.append(rid)
				_save_refresh()
			var cb := UIKit.button("Marching" if picked else "Take", toggle_c, 15, Vector2(110, 42))
			_row("%s %s (%s, %d stars)" % [r["name"], HomeRules.hero_label(db, r.get("card", {"k": "unit", "name": r["cls"], "r": r["r"], "fin": r["fin"]}), r["f"]),
				HomeRules.faction_name(db, r["f"]), int(r.get("stars", 1))], UIKit.GOLD if picked else db.arar_color(r["r"]), [cb])
	if int(b.get("charms", 0)) > 0:
		var tc := func() -> void:
			b["use_charm"] = not b.get("use_charm", false)
			_save_refresh()
		_row("Warding Charms: %d. Carry one so your best hero card comes home even if you fall." % int(b["charms"]), UIKit.INK,
			[UIKit.button("Carrying" if b.get("use_charm", false) else "Carry one", tc, 15, Vector2(120, 42))])
	_h("Heat (optional curses for more loot)")
	var sel: Array = b.get("heat_sel", [])
	b["heat_sel"] = sel
	var hfx := RunRules.heat_effects(db, sel)
	_p("Heat %d: loot x%.2f. Each run also comes with a random contract for a bonus." % [int(hfx["points"]), float(hfx["loot"])], UIKit.DIM, 14)
	for hid in db.act["run"]["heat"]:
		var H: Dictionary = db.act["run"]["heat"][hid]
		var on := sel.has(hid)
		var hb := UIKit.button("On" if on else "Off", func(): (sel.erase(hid) if sel.has(hid) else sel.append(hid)); _save_refresh(), 15, Vector2(80, 40))
		_row("%s (+%d): %s" % [H["name"], int(H["points"]), H["desc"]], Color(1, 0.6, 0.5) if on else UIKit.INK, [hb])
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
	(get_parent() if embedded else self).add_child(booster)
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
func _tab_play() -> void:
	_h("Army Deckbuilder")
	_p("You are the king. A campaign is 100 waves, one for each army from history, prehistory, myth and the future. Before each wave you open a free booster (keep up to two cards), buy more in the shop (attack, support, economy, style...), and set your formation in front of the camp. Every buff and set bonus is tallied into final Attack and Health, then you take the field: one squad marches with you as your retinue while the rest hold their plots. Troops die for good, and if the king falls the run is over. Every 5th wave a commander leads the army as a boss.", UIKit.INK, 15)
	_p("Beat wave 100 to win, then keep going in Endless: random mixes of armies, stronger every wave. Every run pays the village in gold, and after a win the survivors on your board move in. Your class and gear (General tab) go with you.", UIKit.DIM, 14)
	var go := func() -> void:
		start_run.emit(randi() % 1000000)
	content.add_child(UIKit.style(UIKit.button("START A RUN", go, 26, Vector2(320, 70)), "primary"))
	var deck_runs: Array = b["hall"].filter(func(e): return e.get("deck", false))
	if not deck_runs.is_empty():
		_h("Best runs")
		for e in deck_runs.slice(0, 5):
			var sd := int(e["seed"])
			var again := func() -> void:
				start_run.emit(sd)
			_row("%s: waves %d, score %d, seed %d" % ["Victory" if e["won"] else "Fell", int(e["waves"]), int(e["score"]), sd], UIKit.INK,
				[UIKit.button("Replay seed", again, 14, Vector2(130, 40))])


func _tab_general() -> void:
	var K := KingLook.ensure(db, b)
	_h(KingLook.full_name(K))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	content.add_child(row)
	var a := AtlasTexture.new()
	a.atlas = KingLook.texture(db, K)
	a.region = Rect2(0, 0, 24, 24)
	var tr := UIKit.tex_rect(a, 4.0)
	row.add_child(tr)
	row.add_child(UIKit.tex_rect(Heraldry.texture(db, K["arms"]), 4.0))
	var info := VBoxContainer.new()
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(info)
	var O: Dictionary = db.act["king"]["origins"].get(K["origin"], {})
	var ol := UIKit.label("Origin: %s. %s" % [O.get("name", "?"), O.get("desc", "")], 14, UIKit.INK)
	ol.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.add_child(ol)
	info.add_child(UIKit.style(UIKit.button("Edit your king", func(): edit_king.emit(), 17, Vector2(200, 46)), "primary"))
	_leadership()
	_h("Class")
	var cur: String = b.get("gen_class", "warlord")
	for cid in db.act["classes"]:
		var C: Dictionary = db.act["classes"][cid]
		var ok := int(b["level"]) >= int(C["level"])
		var cb := UIKit.button("Chosen" if cid == cur else ("Choose" if ok else "Level %d" % int(C["level"])), func(): b["gen_class"] = cid; _save_refresh(), 15, Vector2(110, 42))
		cb.disabled = not ok or cid == cur
		_row("%s: %s" % [C["name"], C["desc"]], UIKit.GOLD if cid == cur else UIKit.INK, [cb])
	_h("Loadout")
	_p("Your general wears this gear on every run. Bought gear can be used straight away.", UIKit.DIM, 14)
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
	var I: Dictionary = db.act["collection"]["insurance"]
	_h(I["name"])
	_p(I["desc"] + ". You have %d." % int(b.get("charms", 0)), UIKit.INK, 15)
	var cg := UIKit.button("Buy %d gold" % int(I["gold"]), func(): Progress.buy_charm(db, b, "gold"); _save_refresh(), 15, Vector2(140, 42))
	cg.disabled = int(b["gold"]) < int(I["gold"])
	var cs := UIKit.button("Buy %d salvage" % int(I["salvage"]), func(): Progress.buy_charm(db, b, "salvage"); _save_refresh(), 15, Vector2(150, 42))
	cs.disabled = int(b["salvage"]) < int(I["salvage"])
	_row("", UIKit.INK, [cg, cs])
	_h("Merchant")
	_p("New stock after every run.", UIKit.DIM, 14)
	var stock := Progress.shop_stock(db, b)
	for i in stock.size():
		var it: Dictionary = stock[i]
		var E: Dictionary = db.act["equipment"][it["id"]]
		var bt := UIKit.button("Buy %d" % int(it["price"]), func(): (_say("Bought.") if Progress.buy_item(db, b, i) else _say("Can't buy that (gold or stash space).", UIKit.RED)); _save_refresh(), 15, Vector2(120, 44))
		bt.disabled = int(b["gold"]) < int(it["price"])
		_row("%s [%s]: %s" % [Progress.item_name(db, it), E["slot"], E["desc"]], db.arar_color(it["r"]), [bt])
	if stock.is_empty():
		_p("Sold out until the next run.", UIKit.DIM)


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
		if e.get("deck", false):
			_p("%s  Waves %d/%d, %d enemies slain, %d troops lost, score %d (seed %d)" % ["VICTORY" if e["won"] else "Fell", int(e["waves"]), int(db.deck_run["waves"]),
				int(e["kills"]), int(e["lost"]), int(e["score"]), int(e["seed"])], UIKit.GREEN if e["won"] else UIKit.RED, 16)
			var ds := HFlowContainer.new()
			ds.add_theme_constant_override("h_separation", 2)
			for cc in e.get("cards", []):
				ds.add_child(DeckCardView.new().setup(cc, 0.6))
			content.add_child(ds)
			continue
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
	for pair in [["auto_attack", "Auto-attack (your general swings at nearby monsters)"], ["music", "Music"], ["sfx", "Sound effects"], ["haptics", "Vibration"], ["low_fx", "Low effects (no dynamic lights)"], ["reduced_flashes", "Reduced flashes"]]:
		var key: String = pair[0]
		var on: bool = bool(S.get(key, false))
		var tog := func() -> void:
			S[key] = not bool(S.get(key, false))
			Sound.refresh_music()
			_save_refresh()
		_row("%s: %s" % [pair[1], "on" if on else "off"], UIKit.INK, [UIKit.button("Toggle", tog, 15, Vector2(110, 44))])
	_h("Volume")
	for vp in [["vol_music", "Music"], ["vol_sfx", "Effects"], ["vol_amb", "Ambience"]]:
		var vkey: String = vp[0]
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		var vl := UIKit.label(vp[1], 15, UIKit.INK)
		vl.custom_minimum_size = Vector2(110, 0)
		row.add_child(vl)
		var sl := HSlider.new()
		sl.min_value = 0.0
		sl.max_value = 1.0
		sl.step = 0.05
		sl.value = float(S.get(vkey, 0.8))
		sl.custom_minimum_size = Vector2(240, 32)
		sl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var pct := UIKit.label("%d%%" % int(sl.value * 100), 14, UIKit.DIM)
		sl.value_changed.connect(func(v: float): S[vkey] = v; pct.text = "%d%%" % int(v * 100); Sound.apply_volumes())
		sl.drag_ended.connect(func(_c): Game.save(); Sound.sfx("click"))
		row.add_child(sl)
		row.add_child(pct)
		content.add_child(row)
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
	_p("Booster Pack Army " + UIKit.version(), UIKit.DIM, 14)
	_h("Controls")
	_p("Planning: click a stack, then a plot to move it; right click benches; mouse wheel zooms, middle-drag or WASD pans, Fit reframes.\nBattle (you are the king): WASD move, mouse aim, LMB attack (hold for a charged sweep), RMB block (just before a hit: parry), Space dodge, Q/E gear abilities, 1-4 Rally/Charge/Hold/Retreat for your retinue, Esc pause.\nTouch: left stick to move; buttons on the right; attacks auto-aim; pinch and two-finger drag move the planning view.", UIKit.INK, 14)


# ------------------------------------------------------------------ village and heroes
func _tab_village() -> void:
	var H: Dictionary = db.act["home"]
	var V: Dictionary = b["village"]
	var t := HomeRules.tier(db, b)
	var nxt := HomeRules.next_tier_pop(db, b)
	_h("%s: %d people, %d heroes" % [H["tiers"][t]["name"], V["residents"].size(), HomeRules.heroes(b).size()])
	_p("Village size %d%s. Heroes count %dx. Survivors you bring home move in." % [HomeRules.population(db, b),
		(", next tier at %d" % nxt) if nxt > 0 else " (largest)", int(H["hero_weight"])], UIKit.DIM, 15)
	var rt := HomeRules.rates(db, b)
	_p("Earning per hour: %.0f gold, %.1f salvage, %.0f XP. Keeps earning while you're away (up to %d hours)." % [float(rt["gold"]),
		float(rt["salvage"]), float(rt["xp"]), int(H["offline_cap_h"])], UIKit.GREEN, 15)
	var now := Time.get_unix_time_from_system()
	if not V["raid"].is_empty():
		var left := maxf(0.0, float(V["raid"]["deadline"]) - now)
		_row("RAID! Monsters at the gates. Defend now, or your guards fight alone in %d min (defence %.0f vs %.0f)." % [int(left / 60.0),
			HomeRules.defense(db, b), float(V["raid"]["strength"])], UIKit.RED, [UIKit.button("Defend", func(): raid_start.emit(), 16, Vector2(110, 44))])
	var vis: Dictionary = V["visitor"]
	if not vis.is_empty():
		var VK: Dictionary = H["visitors"]["kinds"][vis["kind"]]
		var vtext: String = VK["name"] + ": " + VK["desc"]
		var vb := UIKit.button("Accept", func(): _say(HomeRules.visitor_accept(db, b)); _save_refresh(), 15, Vector2(100, 42))
		match str(vis["kind"]):
			"trader":
				vtext += " (%s for %d gold)" % [Progress.item_name(db, vis["item"]), int(vis["price"])]
				vb.disabled = int(b["gold"]) < int(vis["price"])
			"collector":
				for r in V["residents"]:
					if int(r["id"]) == int(vis.get("rid", -1)):
						vtext += " (wants %s)" % r["name"]
		_row(vtext, UIKit.GOLD, [vb])
	var F2: Dictionary = H["festival"]
	if HomeRules.festival_active(b, now):
		_p("A festival is on! Everyone works 25% harder and your next booster opening is luckier.", UIKit.GREEN, 15)
	else:
		var fb := UIKit.button("Festival %d" % int(F2["cost"]), func(): HomeRules.start_festival(db, b, now); _save_refresh(), 15, Vector2(130, 42))
		fb.disabled = int(b["gold"]) < int(F2["cost"])
		_row("Hold a festival: an hour of +25% work and +1 luck on your next booster opening.", UIKit.INK, [fb])
	_army_section()
	_h("Buildings")
	for id in H["buildings"]:
		var B: Dictionary = H["buildings"][id]
		var built: bool = V["buildings"].has(id)
		var jobs: Array = []
		for j in H["jobs"]:
			if H["jobs"][j]["building"] == id:
				jobs.append(H["jobs"][j]["name"])
		var btns: Array = []
		var text := "%s (%s)" % [B["name"], ", ".join(jobs)]
		if built:
			text += ": built"
			if HomeRules.burned(b, id, now):
				text += " (BURNED: idle for a while)"
			var mg := HomeRules.manager_of(b, id)
			var hs2 := HomeRules.heroes(b)
			if not hs2.is_empty():
				var ob := OptionButton.new()
				ob.custom_minimum_size = Vector2(170, 40)
				ob.add_item("No manager", 0)
				for k in hs2.size():
					ob.add_item(str(hs2[k]["name"]), k + 1)
					if not mg.is_empty() and int(hs2[k]["id"]) == int(mg["id"]):
						ob.select(k + 1)
				var bid: String = id
				var on_sel := func(k: int) -> void:
					if k == 0:
						V["managers"].erase(bid)
					else:
						HomeRules.set_manager(db, b, bid, int(hs2[k - 1]["id"]))
					_save_refresh()
				ob.item_selected.connect(on_sel)
				btns.append(ob)
				var sp: Dictionary = H["managers"]["special"].get(id, {})
				text += ". Manager: +%d%% work" % int(HomeRules.manager_bonus(db, b, id) * 100.0)
				if not sp.is_empty():
					text += "; a Legendary+ manager adds: " + str(sp["desc"])
		else:
			var bt := UIKit.button("Build %d" % int(B["cost"]), func(): HomeRules.build(db, b, id); _save_refresh(), 15, Vector2(120, 42))
			bt.disabled = not HomeRules.can_build(db, b, id)
			if t < int(B["tier"]):
				text += ": needs %s" % H["tiers"][int(B["tier"])]["name"]
			btns.append(bt)
		_row(text, UIKit.INK if built else UIKit.DIM, btns)
	_h("Decorations")
	_p("Buy one, then tap the village to place it. Removing one refunds half.", UIKit.DIM, 14)
	var dflow := HFlowContainer.new()
	dflow.add_theme_constant_override("h_separation", 6)
	dflow.add_theme_constant_override("v_separation", 6)
	content.add_child(dflow)
	for did in H["decor"]:
		var D: Dictionary = H["decor"][did]
		var db_btn := UIKit.button("%s %d" % [D["name"], int(D["cost"])], func(): place_decor.emit(did), 14, Vector2(0, 40))
		db_btn.disabled = int(b["gold"]) < int(D["cost"])
		dflow.add_child(db_btn)
	if not V["decor"].is_empty():
		dflow.add_child(UIKit.button("Remove...", func(): edit_decor.emit(), 14, Vector2(0, 40)))
	_h("Residents")
	if V["residents"].is_empty():
		_p("Nobody lives here yet. Extract with soldiers alive and they'll move in.", UIKit.DIM)
		return
	var job_ids: Array = []
	for j in H["jobs"]:
		if V["buildings"].has(H["jobs"][j]["building"]):
			job_ids.append(j)
	var list: Array = V["residents"].duplicate()
	list.sort_custom(func(x, y):
		if x.get("hero", false) != y.get("hero", false):
			return x.get("hero", false)
		return db.arar_index(x["r"]) > db.arar_index(y["r"]))
	var shown := 0
	for r in list:
		if shown >= 80:
			_p("...and %d more." % (list.size() - shown), UIKit.DIM, 14)
			break
		shown += 1
		var ob := OptionButton.new()
		ob.custom_minimum_size = Vector2(150, 40)
		for k in job_ids.size():
			ob.add_item(H["jobs"][job_ids[k]]["name"], k)
			if job_ids[k] == r["job"]:
				ob.select(k)
		var rid := int(r["id"])
		ob.item_selected.connect(func(k: int): HomeRules.set_job(db, b, rid, job_ids[k]); Game.save(); changed.emit())
		var who := "%s%s, %s %s" % ["HERO " if r.get("hero", false) else "", r["name"], HomeRules.faction_name(db, r["f"]), HomeRules.unit_name(db, r["cls"])]
		_row(who, db.arar_color(r["r"]) if r.get("hero", false) or db.arar_index(r["r"]) >= 2 else UIKit.INK, [ob])


func _tab_heroes() -> void:
	var hs := HomeRules.heroes(b)
	var lost: Array = b["village"]["lost"]
	_h("Heroes at home: %d" % hs.size())
	_p("Legendary, Mythic and Secret cards, finished cards and leaders become heroes, but only if you extract with them alive.", UIKit.DIM, 14)
	var flow := HFlowContainer.new()
	flow.add_theme_constant_override("h_separation", 6)
	flow.add_theme_constant_override("v_separation", 6)
	content.add_child(flow)
	var sorted_h := hs.duplicate()
	sorted_h.sort_custom(func(x, y): return db.arar_index(x["r"]) > db.arar_index(y["r"]))
	for r in sorted_h:
		var col := VBoxContainer.new()
		if r.has("card") and (r["card"] as Dictionary).has("src"):
			col.add_child(DeckCardView.new().setup(r["card"], 1.0))
		else:
			col.add_child(ACard.new().setup(r.get("card", {"k": "unit", "cls": r["cls"], "name": r["name"], "n": 1, "r": r["r"], "fin": r["fin"]}), r["f"], 1.0, true))
		var nl := UIKit.label(str(r["name"]), 12, db.arar_color(r["r"]), HORIZONTAL_ALIGNMENT_CENTER)
		nl.custom_minimum_size = Vector2(72, 0)
		nl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		col.add_child(nl)
		flow.add_child(col)
	if hs.is_empty():
		_p("No heroes yet.", UIKit.DIM)
	_h("Lost: %d" % lost.size())
	var lf := HFlowContainer.new()
	lf.add_theme_constant_override("h_separation", 6)
	content.add_child(lf)
	for k in range(lost.size() - 1, maxi(-1, lost.size() - 31), -1):
		var L: Dictionary = lost[k]
		var col2 := VBoxContainer.new()
		var cv: Control = DeckCardView.new().setup(L["card"], 0.8) if (L["card"] as Dictionary).has("src") else ACard.new().setup(L["card"], L["f"], 0.8, true)
		cv.modulate = Color(0.4, 0.37, 0.37)
		col2.add_child(cv)
		var ll := UIKit.label(str(L["why"]), 11, UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER)
		ll.custom_minimum_size = Vector2(56, 0)
		ll.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		col2.add_child(ll)
		lf.add_child(col2)


# ------------------------------------------------------------------ binder
func _tab_binder() -> void:
	_h("Binder")
	_p("A page per faction. Complete a page (pull every unit it can field) for a free sealed booster. Finishes collected are listed too.", UIKit.DIM, 14)
	var J: Dictionary = b["journal"]
	for fid in db.factions_a:
		var F: Dictionary = db.factions_a[fid]
		if not J["factions"].has(fid):
			_row("??? (%s, set %d)" % [F["rarity"], int(F.get("set", 1))], UIKit.DIM, [])
			continue
		var pg := Progress.binder_page(db, b, fid)
		var btns: Array = []
		if pg["complete"] and not b["binder_claimed"].has(fid):
			btns.append(UIKit.button("Claim", func(): Progress.claim_binder(db, b, fid); _say("Page complete: a sealed booster is in your vault."); _save_refresh(), 15, Vector2(100, 42)))
		var done: String = " (claimed)" if b["binder_claimed"].has(fid) else ""
		var fins: Array = pg["finishes"]
		_row("%s: %d/%d units%s%s" % [F["name"], int(pg["seen"]), pg["classes"].size(), done,
			("  Finishes: " + ", ".join(fins)) if not fins.is_empty() else ""], db.arar_color(F["rarity"]), btns)
		var strip := HFlowContainer.new()
		strip.add_theme_constant_override("h_separation", 2)
		for u in F["units"]:
			var seen: bool = J["units"].has(fid + ":" + u["cls"])
			var cv := ACard.new().setup({"k": "unit", "cls": u["cls"], "name": u["name"], "n": 1, "r": F["rarity"], "fin": ""}, fid, 0.55, true)
			if not seen:
				cv.modulate = Color(0.15, 0.15, 0.18)
			strip.add_child(cv)
		content.add_child(strip)


## The army's infrastructure: the village decides how many soldiers you can support, feed and shelter on an
## expedition (data/economy.json, scripts/deck/supply.gd). Gold and materials build it.
func _army_section() -> void:
	var E := Supply.acct(db, b)
	var C := Supply.caps(db, E)
	_h("Army infrastructure")
	_p("Gold %d · Materials %d · Food %d/%d crates in the granary · Horses %d/%d" % [int(b["gold"]), int(E["materials"]), int(E["food"]),
		int(C["storage"]), int(E["horses"]), int(C["herd"])], UIKit.GOLD, 15)
	_p("Each expedition can field %d soldiers without command penalties and shelter %d in tents. The farms make %d crates a wave and the depot delivers up to %d, as far as %d stages from home (the front moves up to 10 stages away)." % [
		int(C["support"]), int(C["camp"]), int(C["produce"]), int(C["delivery"]), int(C["reach"])], UIKit.INK, 14)
	var BL: Dictionary = db.econ["buildings"]
	for id in BL:
		var Bd: Dictionary = BL[id]
		var lv := Supply.level(E, id)
		var cst := Supply.cost(db, E, id)
		var maxed := lv >= int(Bd["max"])
		var text := "%s (level %d): %s" % [Bd["name"], lv, Bd["desc"]]
		if not maxed:
			text += " Next: %d gold, %d materials." % [int(cst["gold"]), int(cst["materials"])]
		var btns: Array = []
		if id == "workshop" and not maxed:
			for perk in Supply.workshop_offer(db, E):
				var pk: String = perk
				var pb := UIKit.button(str(db.econ["workshop_perks"][pk]["name"]), func(): _build_army(id, pk), 13, Vector2(150, 42))
				pb.tooltip_text = str(db.econ["workshop_perks"][pk]["desc"])
				pb.disabled = not Supply.can_build(db, b, id)
				btns.append(pb)
		elif not maxed:
			var bid: String = id
			var ub := UIKit.button("Upgrade", func(): _build_army(bid), 15, Vector2(120, 42))
			ub.disabled = not Supply.can_build(db, b, id)
			btns.append(ub)
		_row(text, UIKit.INK if not maxed else UIKit.DIM, btns)
	if not (E["workshop"] as Array).is_empty():
		var names: Array = []
		for pk in E["workshop"]:
			names.append(db.econ["workshop_perks"][pk]["name"])
		_p("Workshop upgrades: " + ", ".join(names) + ".", UIKit.GREEN, 14)


func _build_army(id: String, perk: String = "") -> void:
	if Supply.build(db, b, id, perk):
		Sound.sfx("stamp")
		_say("%s upgraded." % db.econ["buildings"][id]["name"])
		_save_refresh()


## Leadership: deeds on expeditions earn XP; each level is a point to spend on a branch (data/economy.json).
func _leadership() -> void:
	var E := Supply.acct(db, b)
	var L: Dictionary = E["lead"]
	var LD: Dictionary = db.econ["leadership"]
	_h("Leadership (level %d)" % int(L["level"]))
	_p("XP %d / %d. Earned on expeditions: a large army kept fully supplied (logistics), winning outnumbered (tactics), few casualties (recovery), long campaigns, foraging and resting (fieldcraft)." % [
		int(L["xp"]), Supply.xp_to_next(db, E)], UIKit.DIM, 14)
	if int(L["points"]) > 0:
		_p("%d point%s to spend." % [int(L["points"]), "" if int(L["points"]) == 1 else "s"], UIKit.GREEN, 15)
	for br in LD["branches"]:
		var B: Dictionary = LD["branches"][br]
		var r := Supply.rank(E, br)
		var pips := ""
		for k in int(LD["max_rank"]):
			pips += "#" if k < r else "-"
		var bb: String = br
		var btn := UIKit.button("+1", func(): _lead_point(bb), 15, Vector2(70, 40))
		btn.disabled = int(L["points"]) <= 0 or r >= int(LD["max_rank"])
		_row("%s [%s] %s" % [B["name"], pips, B["desc"]], UIKit.INK, [btn])


func _lead_point(branch: String) -> void:
	if Supply.spend_point(db, Supply.acct(db, b), branch):
		Sound.sfx("chime")
		_say("%s rank up." % db.econ["leadership"]["branches"][branch]["name"])
		_save_refresh()

