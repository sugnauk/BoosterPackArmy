class_name Village
extends Node2D
## The village: your base and your collection. It grows from a lone campfire to a walled town
## as you open packs, and every army you own lives here in a dwelling of its faction.
## Elders sit by the fire, statues honour the great dead, villagers walk between the houses,
## and the light turns from dusk to night and back.

signal set_out(army_ids: Array, pack_uids: Array, daily: bool)
signal to_camp

const FIRE := Vector2(300, 190)
const PANEL_W := 500.0
const CYCLE := 120.0
const FLAT := 0.75  # the same low 3/4 camera as the expedition

var entities: Node2D
var world_root: Node2D
var ui: CanvasLayer
var root: Control
var panel_body: VBoxContainer
var tab := "armies"
var chosen_armies: Dictionary = {}
var chosen_packs: Dictionary = {}
var set_out_btn: Button
var daily_btn: Button
var title_label: Label
var sub_label: Label
var fire_spr: Sprite2D
var anim_t := 0.0
var idlers: Array = []
var walkers: Array = []
var window_lights: Array = []
var slots_used: Array = []
var canvas_mod: CanvasModulate
var atmos: Atmosphere
var cam: Camera2D
var queue: Array = []  # modal steps waiting to be shown (report, visitor, build choice)


func _ready() -> void:
	var g := Node2D.new()
	add_child(g)
	_ground(g)
	world_root = Node2D.new()
	world_root.scale = Vector2(1, FLAT)
	add_child(world_root)
	entities = Node2D.new()
	entities.y_sort_enabled = true
	world_root.add_child(entities)
	canvas_mod = CanvasModulate.new()
	add_child(canvas_mod)
	cam = Camera2D.new()
	cam.zoom = Vector2(2.5, 2.5)
	cam.position = FIRE + Vector2(PANEL_W / 2.0 / 2.5, -10)
	world_root.add_child(cam)
	atmos = Atmosphere.new()
	add_child(atmos)
	atmos.build(self)
	atmos.set_region("none")
	_build_scene()
	_build_ui()
	var arms: Array = Game.p["village"]["armies"]
	if arms.size() <= 4:
		for a in arms:
			chosen_armies[int(a["id"])] = true
	_refresh()
	Sound.music("music_village")
	Sound.ambient("loop_fire")
	_queue_events()


func _ground(parent: Node2D) -> void:
	var ts := TileSet.new()
	ts.tile_size = Vector2i(16, 12)
	var src := TileSetAtlasSource.new()
	src.texture = UIKit.tex("res://assets/gen/tiles_flat.png")
	src.texture_region_size = Vector2i(16, 12)
	var rows := src.texture.get_height() / 12
	for row in rows:
		for col in 4:
			src.create_tile(Vector2i(col, row))
	ts.add_source(src, 0)
	var tm := TileMapLayer.new()
	tm.tile_set = ts
	parent.add_child(tm)
	for y in range(-14, 42):
		for x in range(-24, 74):
			var p := Vector2(x * 16 + 8, y * 16 + 8)
			var d := Vector2((p.x - FIRE.x) / 1.0, (p.y - FIRE.y) / 0.62).length()
			var row := 10
			if d < 26.0 or (absf(p.y - FIRE.y - 4) < 8.0 and p.x < FIRE.x and d < 330.0):
				row = 11
			elif d > 330.0:
				row = 0
			tm.set_cell(Vector2i(x, y), 0, Vector2i((x * 7 + y * 3) % 4, row))


func _spr(path: String, pos: Vector2, hframes := 1) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = UIKit.lit_tex(path) if hframes == 1 else UIKit.tex(path)
	s.hframes = hframes
	s.offset = Vector2(0, -UIKit.tex(path).get_height() / 2.0)
	s.position = pos
	s.scale = Vector2(1, 1.0 / FLAT)  # standing things stay upright on the flattened ground
	var sh := Sprite2D.new()
	sh.texture = UIKit.tex("res://assets/gen/fx/shadow.png")
	var k := UIKit.tex(path).get_width() / float(hframes) * 0.85 / 24.0
	sh.scale = Vector2(k, k * FLAT)
	sh.position = Vector2(0, -1)
	sh.show_behind_parent = true
	s.add_child(sh)
	entities.add_child(s)
	return s


func _light(parent: Node2D, col: Color, sc: float, en: float, off := Vector2(0, -8)) -> PointLight2D:
	if not UIKit.lights_on():
		return null
	var l := PointLight2D.new()
	l.texture = UIKit.light_texture()
	l.texture_scale = sc
	l.color = col
	l.energy = en
	l.height = 30.0
	l.position = off
	l.scale = Vector2(1, FLAT)
	l.set_meta("base", en)
	parent.add_child(l)
	return l


func _slot(i: int) -> Vector2:
	var ring := i / 7
	var ang := (float(i % 7) / 7.0) * TAU + ring * 0.45 + 0.3
	var r := 92.0 + ring * 58.0
	return FIRE + Vector2(cos(ang) * r, sin(ang) * r * 0.6)


func _outer(k: int, r: float) -> Vector2:
	var ang := 0.55 + k * 0.72
	return FIRE + Vector2(cos(ang) * r, sin(ang) * r * 0.6)


func _build_scene() -> void:
	UIKit.clear(entities)
	idlers = []
	walkers = []
	window_lights = []
	slots_used = []
	var tier := Game.village_tier()
	fire_spr = _spr("res://assets/gen/props/bigfire.png", FIRE, 2)
	_light(fire_spr, Color(1.0, 0.62, 0.32), 3.2, 0.95)
	if UIKit.lights_on():
		var shaft := Sprite2D.new()
		shaft.texture = UIKit.tex("res://assets/gen/fx/light_shaft.png")
		shaft.offset = Vector2(0, -48)
		shaft.modulate = Color(1, 0.7, 0.4, 0.45)
		var m := CanvasItemMaterial.new()
		m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		shaft.material = m
		fire_spr.add_child(shaft)
	var mem := _spr("res://assets/gen/buildings/memorial.png", FIRE + Vector2(-46, -30))
	_light(mem, Color(0.6, 0.7, 1.0), 0.6, 0.4)
	var statues: Array = Game.p["village"]["statues"]
	for k in statues.size():
		_spr("res://assets/gen/buildings/statue.png", FIRE + Vector2(-70 - k * 14, -36 + (k % 2) * 8))
	if tier >= 1:
		_spr("res://assets/gen/buildings/storehouse.png", FIRE + Vector2(52, -34))
	var arms: Array = Game.p["village"]["armies"]
	var slot := 0
	for a in arms:
		var pos := _slot(slot)
		slot += 1
		slots_used.append(pos)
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
			var wl := _light(b, Color(1.0, 0.75, 0.4), 0.9, 0.7, Vector2(0, -10))
			if wl:
				window_lights.append(wl)
		# A banner in the army's colours flies outside.
		var flag := Polygon2D.new()
		flag.polygon = PackedVector2Array([Vector2(0, -26), Vector2(8, -23), Vector2(0, -20)])
		flag.color = UIKit.army_color(a)
		flag.position = pos + Vector2(14, 2)
		var pole := Line2D.new()
		pole.points = PackedVector2Array([Vector2(0, 0), Vector2(0, -26)])
		pole.width = 1.0
		pole.default_color = Color(0.35, 0.25, 0.15)
		flag.add_child(pole)
		flag.scale = Vector2(1, 1.0 / FLAT)
		entities.add_child(flag)
		var rep: Dictionary = lead if not lead.is_empty() else a["cards"][0]
		var size: int = Data.unit_size(rep["t"])
		var u := _spr("res://assets/gen/units/%s.png" % rep["t"], pos + Vector2(-14 if pos.x > FIRE.x else 14, 8), 8)
		u.offset = Vector2(0, -size / 2.0)
		u.flip_h = pos.x > FIRE.x
		idlers.append(u)
	for k in int(Game.p["village"]["abandoned"]):
		_spr("res://assets/gen/buildings/abandoned.png", _slot(slot))
		slot += 1
	# Buildings you chose, on the outer ring.
	var blds: Array = Game.p["village"]["buildings"]
	for k in blds.size():
		var bp := _outer(k, 250.0)
		var bs := _spr("res://assets/gen/buildings/b_%s.png" % blds[k], bp)
		var wl2 := _light(bs, Color(1.0, 0.75, 0.4), 1.0, 0.6, Vector2(0, -12))
		if wl2:
			window_lights.append(wl2)
	# Landmarks for completed faction pages in the book.
	var lk := 0
	for fac in ["marsh", "frost", "steppe", "kiln", "tide"]:
		if Game.set_complete(fac):
			_spr("res://assets/gen/buildings/landmark_%s.png" % fac, _outer(lk + 7, 300.0))
			lk += 1
	# Elders sit by the fire.
	var elders: Array = Game.p["village"]["elders"]
	for k in elders.size():
		var ang := PI * 0.7 + k * 0.55
		var ep := FIRE + Vector2(cos(ang) * 30.0, sin(ang) * 18.0 + 6)
		var el := _spr("res://assets/gen/people/elder.png", ep, 2)
		el.offset = Vector2(0, -8)
		idlers.append(el)
	# Villagers walk between the houses and the fire.
	var nvill := mini(slots_used.size() + 1, 8)
	for k in nvill:
		var vs := _spr("res://assets/gen/people/villager.png", FIRE + Vector2(40 + k * 6, 20), 2)
		vs.offset = Vector2(0, -8)
		vs.set_meta("to", _walk_target(k))
		walkers.append(vs)
	if tier >= 4:
		var rings := 1 + slot / 7
		var r := 92.0 + rings * 58.0 + 20.0
		var n := int(r * 0.42)
		for k in n:
			var ang := float(k) / n * TAU
			if absf(ang - PI) < 0.18:
				continue  # the gate faces the road home
			_spr("res://assets/gen/buildings/palisade.png", FIRE + Vector2(cos(ang) * r, sin(ang) * r * 0.6))
	var vis: Dictionary = Game.p["village"]["visitor"]
	if not vis.is_empty():
		var who := _spr("res://assets/gen/people/%s.png" % ("refugee" if vis["kind"] == "refugees" else vis["kind"]), FIRE + Vector2(26, 14), 2)
		who.offset = Vector2(0, -8)
		idlers.append(who)


func _walk_target(k: int) -> Vector2:
	if slots_used.is_empty() or randf() < 0.4:
		return FIRE + Vector2(randf_range(-30, 30), randf_range(10, 24))
	return slots_used[(k + randi()) % slots_used.size()] + Vector2(randf_range(-10, 10), 10)


func _process(delta: float) -> void:
	anim_t += delta
	if fire_spr:
		fire_spr.frame = int(anim_t * 4.0) % 2
	for i in idlers.size():
		idlers[i].frame = int(anim_t * 2.0 + i * 0.3) % 2
	for w in walkers:
		var to: Vector2 = w.get_meta("to")
		var d: Vector2 = to - w.position
		if d.length() < 2.0:
			w.set_meta("to", _walk_target(walkers.find(w)))
		else:
			w.position += d.normalized() * 14.0 * delta
			w.flip_h = d.x < 0
			w.frame = int(anim_t * 6.0) % 2
	# Village day/night: dusk light, deep night, warm windows.
	var ph := fmod(anim_t, CYCLE) / CYCLE
	var night := 0.5 - 0.5 * cos(ph * TAU)
	var lit := UIKit.lights_on()
	var dusk := Color(0.55, 0.48, 0.62) if lit else Color(0.85, 0.8, 0.9)
	var deep := Color(0.24, 0.24, 0.42) if lit else Color(0.7, 0.7, 0.85)
	canvas_mod.color = dusk.lerp(deep, night)
	for wl in window_lights:
		wl.energy = float(wl.get_meta("base")) * (0.4 + night * 0.9)
	atmos.update(cam.get_screen_center_position(), 2.5, night * 0.8, Color(1, 1, 1), delta)
	if int(anim_t / 5.0) != int((anim_t - delta) / 5.0) and sub_label:
		sub_label.text = _header_text()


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
	title_label = UIKit.label("", 32, UIKit.GOLD)
	head.add_child(title_label)
	sub_label = UIKit.label("", 17, UIKit.INK)
	head.add_child(sub_label)
	var gear := UIKit.button("Menu", _settings, 18, Vector2(90, 52))
	root.add_child(gear)
	gear.anchor_top = 1.0
	gear.anchor_bottom = 1.0
	gear.offset_left = 16
	gear.offset_top = -68
	gear.offset_right = 106
	gear.offset_bottom = -16
	var camp_btn := UIKit.button("Camp", func(): to_camp.emit(), 18, Vector2(90, 52))
	root.add_child(camp_btn)
	camp_btn.anchor_top = 1.0
	camp_btn.anchor_bottom = 1.0
	camp_btn.offset_left = 116
	camp_btn.offset_top = -68
	camp_btn.offset_right = 206
	camp_btn.offset_bottom = -16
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
	for t in [["armies", "Armies"], ["supplies", "Supplies"], ["store", "Store"], ["memorial", "Memorial"], ["book", "Book"]]:
		var b := UIKit.button(t[1], _set_tab.bind(t[0]), 15, Vector2(0, 50))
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
	var brow := HBoxContainer.new()
	brow.add_theme_constant_override("separation", 8)
	set_out_btn = UIKit.button("Set out", _on_set_out.bind(false), 24, Vector2(0, 72))
	set_out_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	brow.add_child(set_out_btn)
	daily_btn = UIKit.button("Daily\nworld", _on_set_out.bind(true), 15, Vector2(96, 72))
	brow.add_child(daily_btn)
	v.add_child(brow)
	root.set_meta("tabs", tabs)


func _set_tab(t: String) -> void:
	tab = t
	_refresh()


func _header_text() -> String:
	var tier := Game.village_tier()
	var tiers: Array = Data.world["village_tiers"]
	var nxt := ""
	if tier + 1 < tiers.size():
		nxt = " · %s at %d" % [tiers[tier + 1]["name"], int(tiers[tier + 1]["packs"])]
	var st: Dictionary = Game.p["stats"]
	var opened := int(Game.p["packs_opened"])
	var daily: Dictionary = Game.p["daily"].get(GameState.daily_key(), {})
	return "Silver %d (+%d/h)  ·  %d pack%s opened%s · %s next\n%d armies at home · %d expeditions · longest: %d day%s · renown %d%s" % [int(Game.p["silver"]), int(round(Game.silver_per_hour())), opened, "" if opened == 1 else "s", nxt,
		Data.world["seasons"][Game.season()]["name"], Game.p["village"]["armies"].size(), int(st["expeditions"]), int(st["best_day"]),
		"" if int(st["best_day"]) == 1 else "s", int(Game.p["renown"]),
		"\nToday's daily world: best %d packs, %d days" % [int(daily["packs"]), int(daily["days"])] if not daily.is_empty() else ""]


func _refresh() -> void:
	var tier := Game.village_tier()
	var tiers: Array = Data.world["village_tiers"]
	title_label.text = "%sYour Village · %s" % ["HARDCORE · " if Game.p.get("hardcore", false) else "", tiers[tier]["name"]]
	var nxt := ""
	if tier + 1 < tiers.size():
		nxt = " · %s at %d" % [tiers[tier + 1]["name"], int(tiers[tier + 1]["packs"])]
	sub_label.text = _header_text()
	for b in root.get_meta("tabs").get_children():
		b.add_theme_color_override("font_color", UIKit.GOLD if b.get_meta("tab") == tab else UIKit.INK)
	UIKit.clear(panel_body)
	match tab:
		"armies": _tab_armies()
		"store": _tab_store()
		"supplies": _tab_supplies()
		"memorial": _tab_memorial()
		"book": _tab_book()
	var na := chosen_armies.size()
	set_out_btn.text = "Set out · %d arm%s · %d pack%s" % [na, "y" if na == 1 else "ies", chosen_packs.size(), "" if chosen_packs.size() == 1 else "s"]
	set_out_btn.disabled = na == 0
	daily_btn.disabled = na == 0


func _tab_armies() -> void:
	var arms: Array = Game.p["village"]["armies"]
	panel_body.add_child(UIKit.label("Pick up to 4 armies to lead out. The rest work the village.", 16, UIKit.DIM))
	if int(Game.p["village"]["pending_builds"]) > 0:
		panel_body.add_child(UIKit.button("Raise a new building (%d free plot%s)" % [int(Game.p["village"]["pending_builds"]), "" if int(Game.p["village"]["pending_builds"]) == 1 else "s"], _build_choice, 17, Vector2(0, 54)))
	for a in arms:
		var id := int(a["id"])
		var pc := PanelContainer.new()
		pc.add_theme_stylebox_override("panel", UIKit.box(Color(0.15, 0.11, 0.11, 0.95), UIKit.army_color(a) if chosen_armies.has(id) else UIKit.EDGE, 3 if chosen_armies.has(id) else 1, 6, 8))
		var v := VBoxContainer.new()
		pc.add_child(v)
		var top := HBoxContainer.new()
		var lead := PackRules.leader_of(a)
		var acting := PackRules.acting_leader_of(a)
		var rep: Dictionary = lead if not lead.is_empty() else a["cards"][0]
		var ic := UIKit.tex_rect(UIKit.portrait(rep["t"]), 1.2)
		top.add_child(ic)
		var info := VBoxContainer.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.add_child(UIKit.label(a["name"], 20, UIKit.army_color(a).lightened(0.35)))
		var lt := "No leader"
		if not lead.is_empty():
			lt = "Led by " + String(lead["n"])
		elif not acting.is_empty():
			lt = "Acting leader " + String(acting["n"])
		var tr: String = Data.world["traits"].get(a.get("trait", ""), {}).get("name", "")
		info.add_child(UIKit.label("%d cards · %s" % [a["cards"].size(), lt], 15, UIKit.GOLD if not lead.is_empty() else UIKit.DIM))
		info.add_child(UIKit.label("%s · morale %d%s" % [tr, int(a.get("morale", 60)), " · " + String(a["song"]) if a.has("song") else ""], 13, UIKit.DIM))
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
		var keys: Array = Data.world["activities"].keys()
		for k in keys.size():
			var probe: Dictionary = a.duplicate()
			probe["job"] = keys[k]
			var rate := Game.activity_rate(probe)
			job.add_item("%s%s" % [Data.world["activities"][keys[k]]["name"], " +%d/h" % int(round(rate)) if rate > 0.0 else ""], k)
			if keys[k] == a.get("job", "idle"):
				job.select(k)
		job.custom_minimum_size = Vector2(150, 48)
		job.disabled = chosen_armies.has(id)
		job.item_selected.connect(func(ix): Game.accrue(GameState.now()); Game.set_job(id, keys[ix]); _refresh())
		row.add_child(job)
		var act: Dictionary = Data.world["activities"].get(a.get("job", "idle"), {})
		var jt := UIKit.label(act.get("text", "") if not chosen_armies.has(id) else "Leaving on the expedition.", 13, UIKit.DIM)
		jt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		jt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(jt)
		row.add_child(UIKit.button("Cards", _show_cards.bind(a), 16, Vector2(86, 48)))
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


func _wrapper_rect(pk: Dictionary, sc: float) -> Control:
	var box := Control.new()
	var key: String = pk["f"]
	if pk.get("tier", "") in ["cursed", "warlord", "legend"]:
		key = pk["tier"]
	var base := UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/wrapper_%s.png" % key), sc)
	box.custom_minimum_size = base.size
	box.add_child(base)
	if pk.get("cond", "fine") != "fine":
		box.add_child(UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/cond_%s.png" % pk["cond"]), sc))
	if Game.set_complete(pk["f"]):
		box.add_child(UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/gold_trim.png"), sc))
	return box


func _tab_store() -> void:
	var store: Array = Game.p["village"]["storehouse"]
	panel_body.add_child(UIKit.label("Storehouse %d / %d · Take up to %d packs in your satchel" % [store.size(), Game.storage_capacity(), int(Data.exp_cfg("satchel"))], 18))
	panel_body.add_child(UIKit.label("Sealed packs ripen: after %d expeditions in store, a pack rises a tier." % int(Data.world["aging_expeditions"]), 14, UIKit.DIM))
	var do_expand := func():
		if Game.buy_storage():
			UIKit.sfx("coin")
		_refresh()
	var expand := UIKit.button("Expand storehouse +1 (%d Silver)" % Game.storage_cost(), do_expand, 15, Vector2(0, 48))
	expand.disabled = float(Game.p["silver"]) < Game.storage_cost()
	panel_body.add_child(expand)
	if store.is_empty():
		panel_body.add_child(UIKit.label("No sealed packs. Carry unopened packs home to store them here.", 16, UIKit.DIM))
	for pk in store:
		var uid := int(pk["uid"])
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		row.add_child(_wrapper_rect(pk, 0.7))
		var info := VBoxContainer.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.add_child(UIKit.label(Data.tier(pk["tier"]).get("name", "Pack"), 19, UIKit.GOLD))
		info.add_child(UIKit.label(Data.faction(pk["f"]).get("name", ""), 15, Data.faction_color(pk["f"]).lightened(0.3)))
		var up: String = Data.world["tier_upgrade"].get(pk["tier"], "")
		if up != "":
			info.add_child(UIKit.label("Ripening %d/%d" % [int(pk.get("age", 0)), int(Data.world["aging_expeditions"])], 13, UIKit.DIM))
		row.add_child(info)
		var take := CheckButton.new()
		take.text = "Take"
		take.button_pressed = chosen_packs.has(uid)
		take.toggled.connect(_toggle_pack.bind(uid))
		row.add_child(take)
		row.add_child(UIKit.button("Open", _open_stored.bind(pk), 18, Vector2(86, 52)))
		panel_body.add_child(row)


func _tab_supplies() -> void:
	panel_body.add_child(UIKit.label("Quartermaster · Silver %d" % int(Game.p["silver"]), 19, UIKit.GOLD))
	var intro := UIKit.label("Armies at home earn Silver from their activity, even while you're away (up to %d hours). Spend it on supplies for the next expedition." % int(Data.world["economy"]["offline_cap_hours"]), 14, UIKit.DIM)
	intro.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	intro.custom_minimum_size = Vector2(440, 0)
	panel_body.add_child(intro)
	var stock: Dictionary = Game.p["village"]["supplies"]
	for sid in Data.world["supplies"]:
		var sup: Dictionary = Data.world["supplies"][sid]
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		var info := VBoxContainer.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.add_child(UIKit.label("%s  x%d" % [sup["name"], int(stock.get(sid, 0))], 18, UIKit.INK))
		var tl := UIKit.label(sup["text"], 13, UIKit.DIM)
		tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		tl.custom_minimum_size = Vector2(300, 0)
		info.add_child(tl)
		row.add_child(info)
		var buy_id: String = sid
		var do_buy := func():
			if Game.buy_supply(buy_id):
				UIKit.sfx("coin")
			_refresh()
		var b := UIKit.button("Buy · %d" % int(sup["cost"]), do_buy, 16, Vector2(110, 50))
		b.disabled = float(Game.p["silver"]) < float(sup["cost"])
		row.add_child(b)
		panel_body.add_child(row)
	panel_body.add_child(UIKit.label("Supplies go with the next expedition and are used up.", 13, UIKit.DIM))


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
	pv.open(army, pk["f"], pk["tier"], pk.get("cond", "fine"))
	pv.finished.connect(func():
		pv.queue_free()
		_build_scene()
		_refresh()
		_queue_events())


func _tab_memorial() -> void:
	var mem: Array = Game.p["memorial"]
	panel_body.add_child(UIKit.label("Carved in stone: %d fallen" % mem.size(), 20, UIKit.INK))
	var do_pay := func():
		Game.pay_respects()
		UIKit.sfx("chime")
		_refresh()
	var pay := UIKit.button("Pay respects (+%d morale on the next expedition)" % int(Data.world["morale"]["respects"]), do_pay, 15, Vector2(0, 50))
	pay.disabled = Game.p["village"]["respects"] or mem.is_empty()
	if Game.p["village"]["respects"]:
		pay.text = "You have paid your respects."
	panel_body.add_child(pay)
	var statues: Array = Game.p["village"]["statues"]
	if not statues.is_empty():
		panel_body.add_child(UIKit.label("Statues: " + ", ".join(statues.map(func(x): return String(x["n"]))), 15, UIKit.GOLD))
	if mem.is_empty():
		panel_body.add_child(UIKit.label("The stone is blank. Keep it that way, if you can.", 16, UIKit.DIM))
	for m in mem.slice(0, 80):
		var t := Data.type_def(m["t"])
		var l := UIKit.label("%s%s — %s, %s. %s." % ["Leader " if m.get("lead", m.get("holo", false)) else "", m["n"], t.get("name", ""), m["army"], String(m["cause"]).capitalize() if m["cause"] == "starved" else m["cause"]], 15, UIKit.GOLD if m.get("lead", m.get("holo", false)) else UIKit.INK)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		panel_body.add_child(l)
	var elders: Array = Game.p["village"]["elders"]
	if not elders.is_empty():
		panel_body.add_child(UIKit.label("Elders by the fire:", 17, UIKit.INK))
		for el in elders:
			panel_body.add_child(UIKit.label("%s (%s) — %s" % [el["n"], Data.type_def(el["t"]).get("name", ""), Data.world["elders"].get(el.get("kind", "soldier"), {}).get("text", "")], 14, UIKit.DIM))


func _tab_book() -> void:
	var col: Dictionary = Game.p["collection"]
	panel_body.add_child(UIKit.label("Collection: %d / %d discovered" % [col.size(), Data.types.size()], 20))
	panel_body.add_child(UIKit.label(Data.world["set_rewards"]["text"], 14, UIKit.DIM))
	var hunts: Dictionary = Game.p["hunts"]
	var ht: Array = []
	for hid in hunts:
		ht.append("%s %d/3" % [Data.type_def(hid).get("name", hid), int(hunts[hid])])
	panel_body.add_child(UIKit.label("Legend hunts: " + ", ".join(ht), 14, UIKit.GOLD))
	for fac in ["marsh", "frost", "steppe", "kiln", "tide"]:
		var ids: Array = []
		for tid in Data.types:
			if Data.type_def(tid)["faction"] == fac:
				ids.append(tid)
		ids.sort_custom(func(a, b): return DataDB.RARITIES.find(Data.type_def(a)["rarity"]) < DataDB.RARITIES.find(Data.type_def(b)["rarity"]))
		var have := 0
		for tid in ids:
			if col.has(tid):
				have += 1
		var done := Game.set_complete(fac)
		panel_body.add_child(UIKit.label("%s — %d/%d%s" % [Data.faction(fac)["name"], have, ids.size(), "  · PAGE COMPLETE" if done else ""], 17, UIKit.GOLD if done else Data.faction_color(fac).lightened(0.3)))
		var grid := GridContainer.new()
		grid.columns = 5
		grid.add_theme_constant_override("h_separation", 8)
		grid.add_theme_constant_override("v_separation", 8)
		for tid in ids:
			var box := VBoxContainer.new()
			var en: Dictionary = col.get(tid, {})
			var fin := "holo" if int(en.get("h", 0)) > 0 else ("foil" if int(en.get("f", 0)) > 0 else "")
			var v: CardView = CardView.new().setup({"t": tid, "n": "", "fin": fin, "gild": int(en.get("g", 0)) > 0}, 1.1)
			v.set_face_up(not en.is_empty())
			box.add_child(v)
			var cap := "?"
			if not en.is_empty():
				cap = "x%d" % int(en.get("c", 0))
				if int(en.get("h", 0)) > 0:
					cap += " holo %d" % int(en["h"])
				if int(en.get("f", 0)) > 0:
					cap += " foil %d" % int(en["f"])
				if int(en.get("g", 0)) > 0:
					cap += " gild"
			box.add_child(UIKit.label(cap, 13, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
			grid.add_child(box)
		panel_body.add_child(grid)


func _show_cards(a: Dictionary) -> void:
	var over := Control.new()
	over.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	over.theme = UIKit.theme()
	ui.add_child(over)
	over.add_child(UIKit.dimmer(0.88))
	var vp := get_viewport_rect().size
	# Rename and banner colour
	var head := HBoxContainer.new()
	head.position = Vector2(20, 10)
	head.add_theme_constant_override("separation", 8)
	var name_edit := LineEdit.new()
	name_edit.text = a["name"]
	name_edit.custom_minimum_size = Vector2(300, 48)
	name_edit.add_theme_font_size_override("font_size", 20)
	head.add_child(name_edit)
	var do_rename := func():
		Game.rename_army(int(a["id"]), name_edit.text)
		_build_scene()
		_refresh()
	head.add_child(UIKit.button("Rename", do_rename, 16, Vector2(100, 48)))
	head.add_child(UIKit.label("Banner:", 16))
	for k in UIKit.BANNERS.size():
		var sw := Button.new()
		sw.custom_minimum_size = Vector2(40, 40)
		var sb := UIKit.box(UIKit.BANNERS[k], Color(1, 1, 1) if int(a.get("banner", -1)) == k else Color(0, 0, 0), 2, 4, 0)
		sw.add_theme_stylebox_override("normal", sb)
		sw.add_theme_stylebox_override("hover", sb)
		sw.add_theme_stylebox_override("pressed", sb)
		sw.pressed.connect(func():
			Game.set_banner(int(a["id"]), k)
			over.queue_free()
			_build_scene()
			_refresh()
			_show_cards(Game.find_village_army(int(a["id"]))))
		head.add_child(sw)
	over.add_child(head)
	var s := 1.45
	# The leader stands first, on its bigger card; the rest flow in rows beside it.
	var ordered: Array = a["cards"].duplicate()
	ordered.sort_custom(func(x, y): return x.get("lead", false) and not y.get("lead", false))
	var x0 := 20.0
	var x := x0
	var y := 66.0
	var row_h := 0.0
	for i: int in ordered.size():
		var c: Dictionary = ordered[i]
		var v: CardView = CardView.new().setup(c, s)
		if x + v.size.x > vp.x - 20.0:
			x = x0
			y += row_h + 50.0
			row_h = 0.0
		v.position = Vector2(x, y)
		x += v.size.x + 10.0
		row_h = maxf(row_h, v.size.y)
		if c.get("lead", false):
			x0 = x  # following rows start right of the leader
		over.add_child(v)
		var vet := "%d battles · %d kills" % [int(c.get("b", 0)), int(c.get("k", 0))]
		var l := UIKit.label(vet, 13, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
		l.position = v.position + Vector2(0, v.size.y + 2)
		l.size = Vector2(v.size.x, 18)
		over.add_child(l)
		if int(c.get("b", 0)) >= 3 and a["cards"].size() > 1:
			var do_retire := func():
				if Game.retire_card(int(a["id"]), int(c["uid"])):
					UIKit.sfx("chime")
					over.queue_free()
					_build_scene()
					_refresh()
					_show_cards(Game.find_village_army(int(a["id"])))
			var rb := UIKit.button("Retire as elder", do_retire, 12, Vector2(v.size.x, 30))
			rb.position = v.position + Vector2(0, v.size.y + 20)
			over.add_child(rb)
	var lead := PackRules.leader_of(a)
	var lt := "No leader: plays 1 card a round and may hesitate."
	if not lead.is_empty():
		var ld := Data.leader_def(Data.type_def(lead["t"])["leader"])
		lt = "Leader %s — %s: %s  (plays 2 cards a round)" % [lead["n"], ld.get("name", ""), ld.get("text", "")]
	var tr: Dictionary = Data.world["traits"].get(a.get("trait", ""), {})
	var comp := PackRules.composition(Data, a)
	var extra := "  ·  Trait: %s — %s" % [tr.get("name", ""), tr.get("text", "")]
	if comp == "pure":
		extra += "  ·  Pure-blood: +1 block a round"
	elif comp == "motley":
		extra += "  ·  Motley crew: +1 ATK"
	var ll := UIKit.label(lt + extra, 15, UIKit.GOLD if not lead.is_empty() else UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	ll.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	ll.position = Vector2(20, vp.y - 128)
	ll.size = Vector2(vp.x - 40, 50)
	over.add_child(ll)
	var close := UIKit.button("Close", over.queue_free, 22, Vector2(200, 60))
	close.position = Vector2((vp.x - 200) / 2.0, vp.y - 72)
	over.add_child(close)


func _modal(title: String, lines: Array, buttons: Array, extra: Control = null) -> void:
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
	v.custom_minimum_size = Vector2(620, 0)
	pc.add_child(v)
	v.add_child(UIKit.label(title, 30, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	for ln in lines:
		var l := UIKit.label(ln, 19, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size = Vector2(600, 0)
		v.add_child(l)
	if extra:
		v.add_child(extra)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12)
	for b in buttons:
		var cb: Callable = b[1]
		var press := func():
			over.queue_free()
			cb.call()
		row.add_child(UIKit.button(b[0], press, 20, Vector2(190, 58)))
	v.add_child(row)
	center.add_child(pc)


# ------------------------------------------------------------------ between-expedition events
func _queue_events() -> void:
	queue = []
	var last: Dictionary = Game.p.get("last_expedition", {})
	if not last.is_empty():
		queue.append("summary")
	var away := int(Game.p["village"].get("away", 0))
	if away > 0:
		Game.p["village"]["report"].push_front("Your armies earned %d Silver while you were away." % away)
		Game.p["village"]["away"] = 0
	if not Game.p["village"]["report"].is_empty():
		queue.append("report")
	if not Game.p["village"]["visitor"].is_empty():
		queue.append("visitor")
	if int(Game.p["village"]["pending_builds"]) > 0:
		queue.append("build")
	_next_event()


func _next_event() -> void:
	if queue.is_empty():
		_refresh()
		return
	var ev: String = queue.pop_front()
	match ev:
		"summary": _summary()
		"report": _report()
		"visitor": _visitor()
		"build": _build_choice()


func _summary() -> void:
	var last: Dictionary = Game.p["last_expedition"]
	Game.p.erase("last_expedition")
	Game.save()
	if last.get("hardcore", false):
		_modal("Your village has fallen", ["Hardcore: the expedition was lost, and the village with it.", "Every name is on the memorial. A new fire waits to be lit."],
			[["Start anew (hardcore)", func(): Game.new_profile(true); _rebuild_all()], ["Start anew (normal)", func(): Game.new_profile(false); _rebuild_all()]])
		return
	var goal_line := ""
	if last.get("goal", "") != "":
		goal_line = "Goal: %s — %s" % [last["goal"], "complete!" if last.get("goal_ok", false) else "not done"]
	if last.get("lost", false):
		_modal("The expedition fell", ["They lasted %d days and found %d packs." % [int(last["day"]), int(last["found"])],
			"%d names were added to the memorial." % int(last["fallen"]), goal_line, "The village endures. Choose who goes next."], [["Onward", _next_event]])
	else:
		_modal("The expedition is home", ["%d days in the wild · %d packs found · %d fallen." % [int(last["day"]), int(last["found"]), int(last["fallen"])],
			goal_line, "Survivors settle in the village. Unopened packs went to the storehouse."], [["Welcome home", _next_event]])


func _report() -> void:
	var lines: Array = Game.p["village"]["report"].duplicate()
	Game.p["village"]["report"] = []
	Game.save()
	_modal("While you were away", lines, [["Continue", _next_event]])


func _visitor() -> void:
	var vis: Dictionary = Game.p["village"]["visitor"]
	var vdef: Dictionary = Data.world["visitors"].get(vis.get("kind", ""), {})
	match vis.get("kind", ""):
		"trader":
			var offer: Dictionary = vis["offer"]
			var store: Array = Game.p["village"]["storehouse"]
			var box := HBoxContainer.new()
			box.alignment = BoxContainer.ALIGNMENT_CENTER
			box.add_child(_wrapper_rect(offer, 0.8))
			box.add_child(UIKit.label("  offers a sealed %s\n  from the %s" % [Data.tier(offer["tier"])["name"], Data.faction(offer["f"])["name"]], 18))
			var buttons: Array = []
			for pk in store.slice(0, 3):
				var uid := int(pk["uid"])
				buttons.append(["Give %s" % Data.tier(pk["tier"])["name"], func():
					_toast_modal(Game.resolve_visitor(true, uid))])
			buttons.append(["No thanks", func():
				Game.resolve_visitor(false)
				_build_scene()
				_next_event()])
			var lines: Array = [vdef.get("text", "")]
			if store.is_empty():
				lines.append("You have nothing stored to trade.")
			_modal(vdef.get("name", "A visitor"), lines, buttons, box)
		"bard":
			_modal(vdef.get("name", "A visitor"), [vdef.get("text", ""), "\"%s\"" % vis.get("song", "")], [["Listen", func(): _toast_modal(Game.resolve_visitor(true))]])
		"refugees":
			_modal(vdef.get("name", "A visitor"), [vdef.get("text", "")], [["Take them in", func(): _toast_modal(Game.resolve_visitor(true))], ["Turn them away", func():
				Game.resolve_visitor(false)
				_build_scene()
				_next_event()]])
		_:
			Game.resolve_visitor(false)
			_next_event()


func _toast_modal(msg: String) -> void:
	_build_scene()
	_refresh()
	if msg == "":
		_next_event()
	else:
		_modal("", [msg], [["Good", _next_event]])


func _build_choice() -> void:
	var opts: Array = []
	for bid in Data.world["buildings"]:
		if not Game.has_building(bid):
			opts.append(bid)
	if opts.is_empty():
		Game.p["village"]["pending_builds"] = 0
		Game.save()
		_next_event()
		return
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 10)
	for bid in opts:
		var b: Dictionary = Data.world["buildings"][bid]
		var pc := PanelContainer.new()
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 8)
		pc.add_child(h)
		h.add_child(UIKit.tex_rect(UIKit.tex("res://assets/gen/buildings/b_%s.png" % bid), 1.5))
		var v := VBoxContainer.new()
		v.add_child(UIKit.label(b["name"], 18, UIKit.GOLD))
		var tl := UIKit.label(b["text"], 13, UIKit.DIM)
		tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		tl.custom_minimum_size = Vector2(170, 0)
		v.add_child(tl)
		var choose_id: String = bid
		var do_build := func():
			if not Game.choose_building(choose_id):
				return
			UIKit.sfx("stamp")
			get_tree().call_group("village_modal", "queue_free")
			_build_scene()
			_refresh()
			if int(Game.p["village"]["pending_builds"]) > 0:
				queue.push_front("build")
			_next_event()
		var bb := UIKit.button("Build · %d" % Game.building_cost(), do_build, 15, Vector2(120, 44))
		bb.disabled = float(Game.p["silver"]) < Game.building_cost()
		v.add_child(bb)
		h.add_child(v)
		grid.add_child(pc)
	_modal("Raise a building", ["Your village has room for a new building. Each costs %d Silver (you have %d)." % [Game.building_cost(), int(Game.p["silver"])]], [["Later", _next_event]], grid)
	# The last modal added is the build choice; tag it so a Build button can close it.
	ui.get_child(ui.get_child_count() - 1).add_to_group("village_modal")


func _settings() -> void:
	var grid := GridContainer.new()
	grid.columns = 2
	for item in [["reduced_flashes", "Reduced flashes"], ["low_fx", "Low effects"], ["music", "Music"], ["sfx", "Sound effects"], ["haptics", "Vibration"], ["auto", "Auto-battle easy fights"]]:
		var cb := CheckButton.new()
		cb.text = item[1]
		cb.button_pressed = bool(Game.p["settings"].get(item[0], false))
		var key: String = item[0]
		cb.toggled.connect(func(on):
			Game.p["settings"][key] = on
			Game.save()
			if key == "music":
				Sound.refresh_music()
			if key == "low_fx":
				get_tree().reload_current_scene())
		grid.add_child(cb)
	var sizes := HBoxContainer.new()
	sizes.add_child(UIKit.label("Text size: ", 16))
	for opt in [[1.0, "Normal"], [1.15, "Large"], [1.3, "Huge"]]:
		var f: float = opt[0]
		var set_size := func():
			Game.p["settings"]["ui_scale"] = f
			Game.save()
			get_tree().root.content_scale_factor = f * UIKit.auto_scale()
		sizes.add_child(UIKit.button(opt[1], set_size, 15, Vector2(90, 44)))
	var box := VBoxContainer.new()
	box.add_child(grid)
	box.add_child(sizes)
	box.add_child(UIKit.button("Fullscreen on/off", UIKit.toggle_fullscreen, 16, Vector2(0, 48)))
	_modal("Settings", [], [
		["New village", func(): _modal("Start over?", ["This erases your village, armies and memorial.", "Hardcore: if an expedition falls, the whole village falls with it."],
			[["Normal", func(): Game.new_profile(false); _rebuild_all()], ["Hardcore", func(): Game.new_profile(true); _rebuild_all()], ["Keep", func(): pass]])],
		["Close", func(): pass]], box)


func _rebuild_all() -> void:
	chosen_armies = {}
	chosen_packs = {}
	for a in Game.p["village"]["armies"]:
		chosen_armies[int(a["id"])] = true
	_build_scene()
	_refresh()


func _on_set_out(daily: bool) -> void:
	UIKit.sfx("horn", -6.0)
	set_out.emit(chosen_armies.keys(), chosen_packs.keys(), daily)
