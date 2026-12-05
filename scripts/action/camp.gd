class_name Camp
extends Control
## The King's camp, opened from the title (scripts/hub.gd): the king and his leadership, the Armoury (his gear), the
## Records (the journal and the Hall of Fame) and the Settings.

var db: DataDB
var b: Dictionary
var tab := "general"
var content: VBoxContainer
var header: Label
var xp_bar: ProgressBar
var msg: Label
var msg_box: PanelContainer
var chips := {}
var level_lbl: Label
var nav: Container
signal changed
signal edit_king
## One button per area, each with one job (the dock down the side of the menu).
const TABS := [["general", "King", "crown"], ["armoury", "Armoury", "shield"], ["records", "Records", "scroll"],
	["settings", "Settings", "disk"]]
## Older area names still open the right place.
const TAB_ALIAS := {"merchant": "armoury", "journal": "records", "hall": "records"}
var sub := ""  # the sub-tab inside Records


func _ready() -> void:
	db = Data
	b = Game.p["bpa"]
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var bg := Panel.new()
	bg.add_theme_stylebox_override("panel", UIKit.sbt("panel_main", 5))
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(bg)
	if get_viewport_rect().size.y >= 600.0:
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
	top.add_child(UIKit.heading("HOME", 26, UIKit.GOLD, false))
	chips = {}
	for k in [["gold", "gold"], ["salvage", "salvage"]]:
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
	var body := HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_theme_constant_override("separation", 8)
	outer.add_child(body)
	# the dock: one icon button per area, down the left side
	var compact := get_viewport_rect().size.y < 600.0
	var nav_scroll := ScrollContainer.new()
	nav_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	# phones: two columns, so every area fits without scrolling
	var dock_w := 92.0
	var cols := 2 if compact else 1
	nav_scroll.custom_minimum_size = Vector2(dock_w * cols + 4.0 * (cols - 1) + 6.0, 0)
	body.add_child(nav_scroll)
	var vnav := GridContainer.new()
	vnav.columns = cols
	vnav.add_theme_constant_override("h_separation", 4)
	vnav.add_theme_constant_override("v_separation", 4)
	nav_scroll.add_child(vnav)
	nav = vnav
	for t in TABS:
		vnav.add_child(_dock_button(t, dock_w, compact))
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
	if TAB_ALIAS.has(t):
		sub = t
		t = TAB_ALIAS[t]
	elif t != tab:
		sub = ""
	tab = t
	_say("")
	_refresh()


## A dock button: the area's icon over its name; a dot when something there wants attention.
func _dock_button(t: Array, w: float, compact: bool) -> Button:
	var bt := UIKit.button("", _set_tab.bind(t[0]), 12 if compact else 13, Vector2(w, 38 if compact else 48))
	bt.name = "Dock_" + str(t[0])
	bt.tooltip_text = str(t[1])
	var v := VBoxContainer.new()
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 1)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bt.add_child(v)
	var ic := UIKit.tex_rect(UIKit.icon(str(t[2])), 1.5 if compact else 2.0)
	ic.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(ic)
	var l := UIKit.label(str(t[1]), 11 if compact else 12, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	l.name = "Name"
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(l)
	return bt


## Areas that want attention: leadership points to spend (King).
func _badges() -> Dictionary:
	var out := {}
	if int(Supply.acct(db, b)["lead"]["points"]) > 0:
		out["general"] = true
	return out


func _save_refresh() -> void:
	Game.save()
	_refresh()
	changed.emit()


func _refresh() -> void:
	UIKit.use("plan" if theme == UIKit.theme("plan") else "base")  # rebuilt in the skin the title gave it
	refresh_header()
	var bd := _badges()
	for i in TABS.size():
		var bt: Button = nav.get_child(i)
		UIKit.style(bt, "std_on" if TABS[i][0] == tab else "std")
		var nl: Label = bt.find_child("Name", true, false)
		if nl:
			nl.text = str(TABS[i][1]) + (" •" if bd.has(TABS[i][0]) else "")
			nl.add_theme_color_override("font_color", UIKit.GOLD if TABS[i][0] == tab else (UIKit.RED if bd.has(TABS[i][0]) else UIKit.INK))
	UIKit.clear(content)
	call("_tab_" + tab)


func refresh_header() -> void:
	var lv := int(b["level"])
	header.text = "Gold %d    Salvage %d    Renown %d    Level %d%s" % [int(b["gold"]), int(b["salvage"]), int(b["renown"]), lv,
		("    Prestige %d" % int(b["prestige"])) if int(b["prestige"]) > 0 else ""]
	UIKit.chip_set(chips["gold"], str(int(b["gold"])))
	UIKit.chip_set(chips["salvage"], str(int(b["salvage"])))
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


# ------------------------------------------------------------------ general


func _tab_general() -> void:
	var K := KingLook.ensure(db, b)
	_h(KingLook.full_name(K))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	content.add_child(row)
	if King3D.enabled():
		var kv := KingPixelView.new(Vector2i(160, 208), 2.3)  # his 3D figure as pixel art
		kv.spin = 0.4
		var tr3 := KingPixelView.rect(kv, 1.0)
		kv.show_look(db, K)
		row.add_child(tr3)
	else:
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


# ------------------------------------------------------------------ merchant
func _tab_merchant() -> void:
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


# ------------------------------------------------------------------ journal and hall
func _tab_journal() -> void:
	var J: Dictionary = b["journal"]
	# the armies beaten on deck runs (finish_deck_run), by campaign army
	var beaten: Array = J["factions"].keys().filter(func(fid): return db.deck_f.has(fid))
	_h("Armies beaten (%d / %d)" % [beaten.size(), db.deck_f.size()])
	if not beaten.is_empty():
		_p(", ".join(beaten.map(func(fid): return "%s %dx" % [str(db.deck_f[fid].get("name", fid)), int(J["factions"][fid])])), UIKit.INK, 15)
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
			UIKit.GREEN if e["extracted"] else UIKit.RED, 16)  # (an expedition from before the deckbuilder)


func _tab_settings() -> void:
	_h("Settings")
	var S: Dictionary = Game.p["settings"]
	for pair in [["auto_attack", "Auto-attack (your general swings at nearby monsters)"], ["music", "Music"], ["sfx", "Sound effects"], ["haptics", "Vibration"], ["units_3d", "3D units in battle (off: pixel sprites)"], ["reduced_flashes", "Reduced flashes"], ["pack_warn", "Ask before keeping fewer booster cards than allowed"], ["quick_battle", "Dev: quick battles (no 3D fight, dots and a skip button; from the next run)"]]:
		var key: String = pair[0]
		var dflt := key in ["pack_warn", "units_3d"]  # on unless switched off
		var on: bool = bool(S.get(key, dflt))
		var tog := func() -> void:
			S[key] = not bool(S.get(key, dflt))
			Sound.refresh_music()
			_save_refresh()
		_row("%s: %s" % [pair[1], "on" if on else "off"], UIKit.INK, [UIKit.button("Toggle", tog, 15, Vector2(110, 44))])
	# the graphics preset (Gfx): Auto is Low on a phone and High elsewhere; Low drops the render scale, shadows, glow and
	# lights and thins every effect (the battles play the same); from the next battle
	var gq: Array = []
	var cur := str(S.get("graphics", "auto"))
	if cur == "auto" and bool(S.get("low_fx", false)):
		cur = "low"
	for opt in [["auto", "Auto"], ["low", "Low"], ["medium", "Medium"], ["high", "High"]]:
		var gk: String = opt[0]
		var set_g := func() -> void:
			S["graphics"] = gk
			S["low_fx"] = false
			_save_refresh()
		var gb := UIKit.button(opt[1] + (" *" if gk == cur else ""), set_g, 14, Vector2(72, 44))
		gq.append(gb)
	var now := "Auto (%s)" % Gfx.NAMES[Gfx.level()].capitalize() if cur == "auto" else cur.capitalize()
	_row("Graphics: %s" % now, UIKit.INK, gq)
	# the title's backdrop: the low-poly ages (live in 3D where the device can) or the 8-bit scenes
	var tq: Array = []
	var tb := str(S.get("title_bg", "lowpoly"))
	for opt in [["lowpoly", "Low-poly"], ["pixel", "Pixel art"]]:
		var tk: String = opt[0]
		var set_t := func() -> void:
			S["title_bg"] = tk
			UIKit.refresh_backdrops(get_tree())
			_save_refresh()
		tq.append(UIKit.button(opt[1] + (" *" if tk == tb else ""), set_t, 14, Vector2(110, 44)))
	_row("Title background: %s" % ("Pixel art" if tb == "pixel" else "Low-poly"), UIKit.INK, tq)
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
	# how much blood the battles show (StainLayer.blood_level): Full (default), Reduced or Off
	var bloods: Array = []
	for opt in [["full", "Full"], ["reduced", "Reduced"], ["off", "Off"]]:
		var bl: String = opt[0]
		bloods.append(UIKit.button(opt[1], func() -> void: S["blood"] = bl; _save_refresh(), 15, Vector2(90, 44)))
	_row("Blood: %s" % StainLayer.blood_level().capitalize(), UIKit.INK, bloods)
	_p("Booster Pack Army " + UIKit.version(), UIKit.DIM, 14)
	_h("Controls")
	_p("Planning: click a stack, then a plot to move it; right click benches; mouse wheel zooms, middle-drag or WASD pans, Fit reframes.\nBattle (you are the king): WASD move, mouse aim, LMB attack (hold for a charged sweep), RMB block (just before a hit: parry), Space dodge, Q/E gear abilities, 1-4 Rally/Charge/Hold/Retreat for your retinue, Esc pause.\nTouch: left stick to move; buttons on the right; attacks auto-aim; pinch and two-finger drag move the planning view.", UIKit.INK, 14)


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


func _loadout_stash() -> void:
	_h("Loadout")
	_p("Your king wears this gear on every run. Bought gear can be used straight away.", UIKit.DIM, 14)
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


func _tab_armoury() -> void:
	_loadout_stash()
	_tab_merchant()


func _subtabs(items: Array) -> void:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 4)
	content.add_child(h)
	if sub == "" or not items.any(func(x): return x[0] == sub):
		sub = items[0][0]
	for it in items:
		var key: String = it[0]
		h.add_child(UIKit.style(UIKit.button(str(it[1]), func(): sub = key; _refresh(), 15, Vector2(0, 38)), "tab_on" if key == sub else "tab"))


func _tab_records() -> void:
	_subtabs([["journal", "Journal"], ["hall", "Hall of Fame"]])
	call("_tab_" + sub)