class_name Village
extends Node2D
## The village: your base and your collection. It grows from a lone campfire to a walled town
## as you open packs, and every army you own lives here in a dwelling of its faction.

signal set_out(army_ids: Array, pack_uids: Array)

const FIRE := Vector2(300, 190)
const PANEL_W := 500.0

var entities: Node2D
var ui: CanvasLayer
var root: Control
var panel_body: VBoxContainer
var tab := "armies"
var chosen_armies: Dictionary = {}
var chosen_packs: Dictionary = {}
var set_out_btn: Button
var title_label: Label
var sub_label: Label
var fire_spr: Sprite2D
var anim_t := 0.0
var idlers: Array = []


func _ready() -> void:
	var g := Node2D.new()
	add_child(g)
	_ground(g)
	entities = Node2D.new()
	entities.y_sort_enabled = true
	add_child(entities)
	var cm := CanvasModulate.new()
	cm.color = Color(0.42, 0.4, 0.6) if UIKit.lights_on() else Color(0.75, 0.72, 0.85)
	add_child(cm)
	var cam := Camera2D.new()
	cam.zoom = Vector2(2.5, 2.5)
	var vp := get_viewport_rect().size
	cam.position = FIRE + Vector2(PANEL_W / 2.0 / 2.5, -10)
	add_child(cam)
	_build_scene()
	_build_ui()
	var arms: Array = Game.p["village"]["armies"]
	if arms.size() <= 4:
		for a in arms:
			chosen_armies[int(a["id"])] = true
	_refresh()
	if Game.p.has("last_expedition"):
		_summary()


func _ground(parent: Node2D) -> void:
	var ts := TileSet.new()
	ts.tile_size = Vector2i(16, 16)
	var src := TileSetAtlasSource.new()
	src.texture = UIKit.tex("res://assets/gen/tiles.png")
	src.texture_region_size = Vector2i(16, 16)
	for row in 12:
		for col in 4:
			src.create_tile(Vector2i(col, row))
	ts.add_source(src, 0)
	var tm := TileMapLayer.new()
	tm.tile_set = ts
	parent.add_child(tm)
	for y in range(-12, 40):
		for x in range(-20, 70):
			var p := Vector2(x * 16 + 8, y * 16 + 8)
			var d := Vector2((p.x - FIRE.x) / 1.0, (p.y - FIRE.y) / 0.62).length()
			var row := 10
			if d < 26.0 or (absf(p.y - FIRE.y - 4) < 8.0 and p.x < FIRE.x and d < 330.0):
				row = 11
			elif d > 300.0:
				row = 0
			tm.set_cell(Vector2i(x, y), 0, Vector2i((x * 7 + y * 3) % 4, row))


func _spr(path: String, pos: Vector2, hframes := 1) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = UIKit.tex(path)
	s.hframes = hframes
	s.offset = Vector2(0, -s.texture.get_height() / 2.0)
	s.position = pos
	entities.add_child(s)
	return s


func _light(parent: Node2D, col: Color, sc: float, en: float, off := Vector2(0, -8)) -> void:
	if not UIKit.lights_on():
		return
	var l := PointLight2D.new()
	l.texture = UIKit.light_texture()
	l.texture_scale = sc
	l.color = col
	l.energy = en
	l.position = off
	parent.add_child(l)


func _slot(i: int) -> Vector2:
	var ring := i / 7
	var ang := (float(i % 7) / 7.0) * TAU + ring * 0.45 + 0.3
	var r := 92.0 + ring * 58.0
	return FIRE + Vector2(cos(ang) * r, sin(ang) * r * 0.6)


func _build_scene() -> void:
	UIKit.clear(entities)
	idlers = []
	var tier := Game.village_tier()
	fire_spr = _spr("res://assets/gen/props/bigfire.png", FIRE, 2)
	_light(fire_spr, Color(1.0, 0.62, 0.32), 3.2, 0.95)
	var mem := _spr("res://assets/gen/buildings/memorial.png", FIRE + Vector2(-46, -30))
	_light(mem, Color(0.6, 0.7, 1.0), 0.6, 0.4)
	if tier >= 1:
		_spr("res://assets/gen/buildings/storehouse.png", FIRE + Vector2(52, -34))
	var arms: Array = Game.p["village"]["armies"]
	var slot := 0
	for a in arms:
		var pos := _slot(slot)
		slot += 1
		var fac: String = a["faction"]
		var lead := PackRules.leader_of(a)
		var grand := not lead.is_empty() and DataDB.RARITIES.find(Data.type_def(lead["t"])["rarity"]) >= 3
		var path := "res://assets/gen/buildings/bedroll.png"
		if tier >= 3 and grand:
			path = "res://assets/gen/buildings/landmark.png"
		elif tier >= 3:
			path = "res://assets/gen/buildings/house_%s.png" % fac
		elif tier == 2:
			path = "res://assets/gen/buildings/hut_%s.png" % fac
		elif tier == 1:
			path = "res://assets/gen/buildings/tent_%s.png" % fac
		var b := _spr(path, pos)
		if tier >= 2:
			_light(b, Color(1.0, 0.75, 0.4), 0.9, 0.7, Vector2(0, -10))
		# One of the army's soldiers idles outside, facing the fire.
		var rep: Dictionary = lead if not lead.is_empty() else a["cards"][0]
		var size: int = Data.unit_size(rep["t"])
		var u := _spr("res://assets/gen/units/%s.png" % rep["t"], pos + Vector2(-14 if pos.x > FIRE.x else 14, 8), 8)
		u.offset = Vector2(0, -size / 2.0)
		u.flip_h = pos.x > FIRE.x
		idlers.append(u)
	for k in int(Game.p["village"]["abandoned"]):
		_spr("res://assets/gen/buildings/abandoned.png", _slot(slot))
		slot += 1
	if tier >= 4:
		var rings := 1 + slot / 7
		var r := 92.0 + rings * 58.0 + 20.0
		var n := int(r * 0.42)
		for k in n:
			var ang := float(k) / n * TAU
			if absf(ang - PI) < 0.18:
				continue  # the gate faces the road home
			_spr("res://assets/gen/buildings/palisade.png", FIRE + Vector2(cos(ang) * r, sin(ang) * r * 0.6))


func _process(delta: float) -> void:
	anim_t += delta
	if fire_spr:
		fire_spr.frame = int(anim_t * 4.0) % 2
	for i in idlers.size():
		idlers[i].frame = int(anim_t * 2.0 + i * 0.3) % 2


# ------------------------------------------------------------------ UI
func _build_ui() -> void:
	ui = CanvasLayer.new()
	ui.layer = 5
	add_child(ui)
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = UIKit.theme()
	ui.add_child(root)
	var head := VBoxContainer.new()
	head.position = Vector2(20, 14)
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(head)
	title_label = UIKit.label("", 34, UIKit.GOLD)
	head.add_child(title_label)
	sub_label = UIKit.label("", 18, UIKit.INK)
	head.add_child(sub_label)
	var gear := UIKit.button("Menu", _settings, 18, Vector2(90, 52))
	gear.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	gear.position = Vector2(16, -72)
	root.add_child(gear)
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_RIGHT_WIDE)
	panel.offset_left = -PANEL_W
	panel.offset_right = -8
	panel.offset_top = 8
	panel.offset_bottom = -8
	root.add_child(panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	panel.add_child(v)
	var tabs := HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 6)
	for t in [["armies", "Armies"], ["store", "Storehouse"], ["memorial", "Memorial"], ["book", "Book"]]:
		var b := UIKit.button(t[1], _set_tab.bind(t[0]), 17, Vector2(0, 50))
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.set_meta("tab", t[0])
		tabs.add_child(b)
	v.add_child(tabs)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	v.add_child(scroll)
	panel_body = VBoxContainer.new()
	panel_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	panel_body.add_theme_constant_override("separation", 8)
	scroll.add_child(panel_body)
	set_out_btn = UIKit.button("Set out", _on_set_out, 26, Vector2(0, 72))
	v.add_child(set_out_btn)
	panel.set_meta("tabs", tabs)
	root.set_meta("tabs", tabs)


func _set_tab(t: String) -> void:
	tab = t
	_refresh()


func _refresh() -> void:
	var tier := Game.village_tier()
	var tiers: Array = Data.world["village_tiers"]
	title_label.text = "Your Village · %s" % tiers[tier]["name"]
	var nxt := ""
	if tier + 1 < tiers.size():
		nxt = " · %s at %d" % [tiers[tier + 1]["name"], int(tiers[tier + 1]["packs"])]
	var st: Dictionary = Game.p["stats"]
	sub_label.text = "%d pack%s opened%s\n%d armies at home · %d expeditions · longest: %d day%s" % [int(Game.p["packs_opened"]), "" if int(Game.p["packs_opened"]) == 1 else "s", nxt,
		Game.p["village"]["armies"].size(), int(st["expeditions"]), int(st["best_day"]), "" if int(st["best_day"]) == 1 else "s"]
	for b in root.get_meta("tabs").get_children():
		b.add_theme_color_override("font_color", UIKit.GOLD if b.get_meta("tab") == tab else UIKit.INK)
	UIKit.clear(panel_body)
	match tab:
		"armies": _tab_armies()
		"store": _tab_store()
		"memorial": _tab_memorial()
		"book": _tab_book()
	var na := chosen_armies.size()
	set_out_btn.text = "Set out · %d arm%s · %d pack%s" % [na, "y" if na == 1 else "ies", chosen_packs.size(), "" if chosen_packs.size() == 1 else "s"]
	set_out_btn.disabled = na == 0


func _tab_armies() -> void:
	var arms: Array = Game.p["village"]["armies"]
	panel_body.add_child(UIKit.label("Pick up to 4 armies to lead out. The rest work the village.", 16, UIKit.DIM))
	for a in arms:
		var id := int(a["id"])
		var pc := PanelContainer.new()
		pc.add_theme_stylebox_override("panel", UIKit.box(Color(0.15, 0.11, 0.11, 0.95), Data.faction_color(a["faction"]) if chosen_armies.has(id) else UIKit.EDGE, 3 if chosen_armies.has(id) else 1, 6, 8))
		var v := VBoxContainer.new()
		pc.add_child(v)
		var top := HBoxContainer.new()
		var lead := PackRules.leader_of(a)
		var rep: Dictionary = lead if not lead.is_empty() else a["cards"][0]
		var ic := UIKit.tex_rect(UIKit.unit_frame(rep["t"], 0, Data.unit_size(rep["t"])), 3.0 if Data.unit_size(rep["t"]) <= 16 else 2.0)
		top.add_child(ic)
		var info := VBoxContainer.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.add_child(UIKit.label(a["name"], 21, Data.faction_color(a["faction"]).lightened(0.35)))
		var lt: String = ("Led by " + lead["n"]) if not lead.is_empty() else "No leader"
		info.add_child(UIKit.label("%d cards · %s" % [a["cards"].size(), lt], 16, UIKit.GOLD if not lead.is_empty() else UIKit.DIM))
		top.add_child(info)
		var take := CheckButton.new()
		take.text = "Take"
		take.button_pressed = chosen_armies.has(id)
		take.toggled.connect(_toggle_army.bind(id))
		top.add_child(take)
		v.add_child(top)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 8)
		var job := OptionButton.new()
		var keys: Array = Data.world["jobs"].keys()
		for k in keys.size():
			job.add_item(Data.world["jobs"][keys[k]]["name"], k)
			if keys[k] == a.get("job", "idle"):
				job.select(k)
		job.custom_minimum_size = Vector2(150, 48)
		job.disabled = chosen_armies.has(id)
		job.item_selected.connect(func(ix): Game.set_job(id, keys[ix]); _refresh())
		row.add_child(job)
		var jt := UIKit.label(Data.world["jobs"][a.get("job", "idle")]["text"] if not chosen_armies.has(id) else "Leaving on the expedition.", 14, UIKit.DIM)
		jt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		jt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(jt)
		row.add_child(UIKit.button("Cards", _show_cards.bind(a), 16, Vector2(90, 48)))
		v.add_child(row)
		panel_body.add_child(pc)


func _toggle_army(on: bool, id: int) -> void:
	if on and chosen_armies.size() >= int(Data.exp_cfg("max_armies")):
		_refresh()
		return
	if on:
		chosen_armies[id] = true
	else:
		chosen_armies.erase(id)
	_refresh()


func _tab_store() -> void:
	var store: Array = Game.p["village"]["storehouse"]
	panel_body.add_child(UIKit.label("Storehouse %d / %d · Take up to %d packs in your satchel" % [store.size(), Game.storage_capacity(), int(Data.exp_cfg("satchel"))], 18))
	if Game.village_tier() < 1:
		panel_body.add_child(UIKit.label("Open your first pack to build a storehouse.", 16, UIKit.DIM))
	if store.is_empty():
		panel_body.add_child(UIKit.label("No sealed packs. Carry unopened packs home to store them here.", 16, UIKit.DIM))
	for pk in store:
		var uid := int(pk["uid"])
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		row.add_child(UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/wrapper_%s.png" % pk["f"]), 0.7))
		var info := VBoxContainer.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.add_child(UIKit.label(Data.tier(pk["tier"]).get("name", "Pack"), 20, UIKit.GOLD))
		info.add_child(UIKit.label(Data.faction(pk["f"]).get("name", ""), 16, Data.faction_color(pk["f"]).lightened(0.3)))
		row.add_child(info)
		var take := CheckButton.new()
		take.text = "Take"
		take.button_pressed = chosen_packs.has(uid)
		take.toggled.connect(_toggle_pack.bind(uid))
		row.add_child(take)
		row.add_child(UIKit.button("Open", _open_stored.bind(pk), 18, Vector2(90, 52)))
		panel_body.add_child(row)


func _toggle_pack(on: bool, uid: int) -> void:
	if on and chosen_packs.size() >= int(Data.exp_cfg("satchel")):
		_refresh()
		return
	if on:
		chosen_packs[uid] = true
	else:
		chosen_packs.erase(uid)
	_refresh()


func _open_stored(pk: Dictionary) -> void:
	chosen_packs.erase(int(pk["uid"]))
	var army := Game.open_stored_pack(int(pk["uid"]))
	if army.is_empty():
		return
	var pv := PackView.new()
	pv.theme = UIKit.theme()
	ui.add_child(pv)
	pv.open(army, pk["f"], pk["tier"])
	pv.finished.connect(func():
		pv.queue_free()
		_build_scene()
		_refresh())


func _tab_memorial() -> void:
	var mem: Array = Game.p["memorial"]
	panel_body.add_child(UIKit.label("Carved in stone: %d fallen" % mem.size(), 20, UIKit.INK))
	if mem.is_empty():
		panel_body.add_child(UIKit.label("The stone is blank. Keep it that way, if you can.", 16, UIKit.DIM))
	for m in mem.slice(0, 80):
		var t := Data.type_def(m["t"])
		var l := UIKit.label("%s%s — %s, %s. %s." % ["Leader " if m.get("holo", false) else "", m["n"], t.get("name", ""), m["army"], String(m["cause"]).capitalize() if m["cause"] == "starved" else m["cause"]], 16, UIKit.GOLD if m.get("holo", false) else UIKit.INK)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		panel_body.add_child(l)


func _tab_book() -> void:
	var col: Dictionary = Game.p["collection"]
	panel_body.add_child(UIKit.label("Collection: %d / %d discovered" % [col.size(), Data.types.size()], 20))
	var grid := GridContainer.new()
	grid.columns = 5
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 8)
	var ids: Array = Data.types.keys()
	ids.sort_custom(func(a, b):
		var fa: String = Data.type_def(a)["faction"]
		var fb: String = Data.type_def(b)["faction"]
		if fa != fb:
			return DataDB.FACTIONS.find(fa) < DataDB.FACTIONS.find(fb)
		return DataDB.RARITIES.find(Data.type_def(a)["rarity"]) < DataDB.RARITIES.find(Data.type_def(b)["rarity"]))
	for tid in ids:
		var box := VBoxContainer.new()
		var e: Dictionary = col.get(tid, {})
		var v: CardView = CardView.new().setup({"t": tid, "n": "", "holo": int(e.get("h", 0)) > 0}, 1.1)
		v.set_face_up(not e.is_empty())
		box.add_child(v)
		box.add_child(UIKit.label("x%d%s" % [int(e.get("c", 0)), "  holo %d" % int(e["h"]) if int(e.get("h", 0)) > 0 else ""] if not e.is_empty() else "?", 14, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
		grid.add_child(box)
	panel_body.add_child(grid)


func _show_cards(a: Dictionary) -> void:
	var over := Control.new()
	over.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	over.theme = UIKit.theme()
	ui.add_child(over)
	over.add_child(UIKit.dimmer(0.85))
	var vp := get_viewport_rect().size
	var t := UIKit.label(a["name"], 30, Data.faction_color(a["faction"]).lightened(0.35), HORIZONTAL_ALIGNMENT_CENTER)
	t.position = Vector2(0, 14)
	t.size = Vector2(vp.x, 40)
	over.add_child(t)
	var s := 1.8
	var per := mini(a["cards"].size(), int((vp.x - 40) / (60 * s + 10)))
	for i: int in a["cards"].size():
		var c: Dictionary = a["cards"][i]
		var v: CardView = CardView.new().setup(c, s)
		var row := i / per
		var colx := i % per
		var inrow := mini(per, a["cards"].size() - row * per)
		var w := inrow * (60 * s + 10) - 10
		v.position = Vector2((vp.x - w) / 2.0 + colx * (60 * s + 10), 70 + row * (84 * s + 40))
		over.add_child(v)
		var vet := "%d battles · %d kills" % [int(c.get("b", 0)), int(c.get("k", 0))]
		var l := UIKit.label(vet, 14, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
		l.position = v.position + Vector2(0, 84 * s + 4)
		l.size = Vector2(60 * s, 20)
		over.add_child(l)
	var lead := PackRules.leader_of(a)
	var lt := "No leader: plays 1 card a round and may hesitate."
	if not lead.is_empty():
		var ld := Data.leader_def(Data.type_def(lead["t"])["leader"])
		lt = "Leader %s — %s: %s  (plays 2 cards a round)" % [lead["n"], ld.get("name", ""), ld.get("text", "")]
	var ll := UIKit.label(lt, 18, UIKit.GOLD if not lead.is_empty() else UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	ll.position = Vector2(0, vp.y - 110)
	ll.size = Vector2(vp.x, 26)
	over.add_child(ll)
	var close := UIKit.button("Close", over.queue_free, 22, Vector2(200, 60))
	close.position = Vector2((vp.x - 200) / 2.0, vp.y - 74)
	over.add_child(close)


func _modal(title: String, lines: Array, buttons: Array) -> void:
	var over := Control.new()
	over.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	over.theme = UIKit.theme()
	ui.add_child(over)
	over.add_child(UIKit.dimmer(0.7))
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	over.add_child(center)
	var pc := PanelContainer.new()
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	v.custom_minimum_size = Vector2(600, 0)
	pc.add_child(v)
	v.add_child(UIKit.label(title, 30, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	for ln in lines:
		var l := UIKit.label(ln, 20, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size = Vector2(580, 0)
		v.add_child(l)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12)
	for b in buttons:
		var cb: Callable = b[1]
		var press := func():
			over.queue_free()
			cb.call()
		row.add_child(UIKit.button(b[0], press, 22, Vector2(200, 60)))
	v.add_child(row)
	center.add_child(pc)


func _summary() -> void:
	var last: Dictionary = Game.p["last_expedition"]
	Game.p.erase("last_expedition")
	Game.save()
	if last.get("lost", false):
		_modal("The expedition fell", ["They lasted %d days and found %d packs." % [int(last["day"]), int(last["found"])],
			"%d names were added to the memorial." % int(last["fallen"]), "The village endures. Choose who goes next."], [["Onward", func(): pass]])
	else:
		_modal("The expedition is home", ["%d days in the wild · %d packs found · %d fallen." % [int(last["day"]), int(last["found"]), int(last["fallen"])],
			"Survivors settle in the village. Unopened packs went to the storehouse."], [["Welcome home", func(): pass]])


func _settings() -> void:
	var reduced := bool(Game.p["settings"].get("reduced_flashes", false))
	var low := bool(Game.p["settings"].get("low_fx", false))
	_modal("Settings", ["Reduced flashes: %s · Low effects: %s" % ["on" if reduced else "off", "on" if low else "off"]], [
		["Toggle flashes", func(): Game.p["settings"]["reduced_flashes"] = not reduced; Game.save()],
		["Toggle effects", func(): Game.p["settings"]["low_fx"] = not low; Game.save(); _build_scene(); _rebuild_canvas()],
		["New village", func(): _modal("Start over?", ["This erases your village, armies and memorial."], [["Erase", func(): Game.new_profile(); _rebuild_all()], ["Keep", func(): pass]])],
		["Close", func(): pass]])


func _rebuild_canvas() -> void:
	for c in get_children():
		if c is CanvasModulate:
			c.color = Color(0.42, 0.4, 0.6) if UIKit.lights_on() else Color(0.75, 0.72, 0.85)


func _rebuild_all() -> void:
	chosen_armies = {}
	chosen_packs = {}
	for a in Game.p["village"]["armies"]:
		chosen_armies[int(a["id"])] = true
	_build_scene()
	_refresh()


func _on_set_out() -> void:
	set_out.emit(chosen_armies.keys(), chosen_packs.keys())
