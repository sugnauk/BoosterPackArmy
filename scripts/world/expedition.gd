class_name Expedition
extends Node2D
## The expedition: a procedurally generated world, up to 4 armies, fog, day/night, rations,
## hidden packs, roaming armies and rival collectors. Real-time with direct control.

signal ended(kind: String)

const INTERACT_R := 24.0
const CONTACT_R := 14.0
const ALLY_R := 90.0
const FIRE_SAFE_R := 64.0
const SAVE_EVERY := 8.0

var e: Dictionary
var world: Dictionary
var cfg: Dictionary
var rng := RandomNumberGenerator.new()
var ground: TileMapLayer
var entities: Node2D
var canvas_mod: CanvasModulate
var camera: Camera2D
var fog_img: Image
var fog_tex: ImageTexture
var fog_sprite: Sprite2D
var hud: CanvasLayer
var overlay: CanvasLayer
var joystick: Joystick
var groups: Dictionary = {}       # army id -> UnitGroup
var sites: Dictionary = {}        # site id -> {site, node, light}
var enemies: Array = []
var fire_nodes: Array = []
var fires: Array = []             # positions of campfires (incl. home)
var home_pos := Vector2.ZERO
var selected := -1
var move_target = null
var paused := false
var busy_dig := 0.0
var dig_site := ""
var drain_acc: Dictionary = {}
var starve_acc: Dictionary = {}
var save_acc := 0.0
var last_tile: Dictionary = {}
var last_region := ""
var night_index := -1
var night_spawn_id := 0
var anim_t := 0.0
# HUD
var army_bar: HBoxContainer
var day_label: Label
var day_icon: TextureRect
var satchel_btn: Button
var action_btn: Button
var toast: Label
var hint: Label
var action_kind := ""
var pointers: Pointers
var action_ref := ""


var lights_on := true


func _ready() -> void:
	lights_on = UIKit.lights_on()
	e = Game.expd()
	cfg = Data.world["expedition"]
	rng.seed = int(e["seed"]) + int(float(e["time"]) * 10.0)
	world = WorldGen.generate(Data, int(e["seed"]))
	home_pos = Vector2(world["start"][0], world["start"][1])
	_build_ground()
	entities = Node2D.new()
	entities.y_sort_enabled = true
	add_child(entities)
	_build_decor()
	_build_sites()
	_build_armies()
	_build_enemies()
	_build_fog()
	canvas_mod = CanvasModulate.new()
	add_child(canvas_mod)
	camera = Camera2D.new()
	camera.zoom = Vector2(3, 3)
	camera.position_smoothing_enabled = true
	camera.position_smoothing_speed = 6.0
	camera.limit_left = 0
	camera.limit_top = 0
	camera.limit_right = WorldGen.W * WorldGen.TILE
	camera.limit_bottom = WorldGen.H * WorldGen.TILE
	add_child(camera)
	_build_hud()
	if not groups.has(int(e.get("sel", -1))):
		e["sel"] = groups.keys()[0] if not groups.is_empty() else -1
	_select(int(e["sel"]))
	camera.position = groups[selected].position if groups.has(selected) else home_pos
	camera.reset_smoothing()
	_update_daylight()
	if float(e["time"]) <= 21.0:
		_toast("Find the buried packs. One shimmers close to camp.", 5.0)


# ------------------------------------------------------------------ building
func _build_ground() -> void:
	var ts := TileSet.new()
	ts.tile_size = Vector2i(16, 16)
	var src := TileSetAtlasSource.new()
	src.texture = UIKit.tex("res://assets/gen/tiles.png")
	src.texture_region_size = Vector2i(16, 16)
	for row in 12:
		for col in 4:
			src.create_tile(Vector2i(col, row))
	ts.add_source(src, 0)
	ground = TileMapLayer.new()
	ground.tile_set = ts
	add_child(ground)
	var tiles: PackedByteArray = world["tiles"]
	for y in WorldGen.H:
		for x in WorldGen.W:
			var v := (x * 7 + y * 13 + (x * y) % 5) % 4
			ground.set_cell(Vector2i(x, y), 0, Vector2i(v, tiles[y * WorldGen.W + x]))


func _sprite(path: String, pos: Vector2, hframes: int = 1) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = UIKit.tex(path)
	s.hframes = hframes
	s.offset = Vector2(0, -s.texture.get_height() / 2.0)
	s.position = pos
	entities.add_child(s)
	return s


func _light(parent: Node2D, col: Color, scale_: float, energy: float, offset := Vector2(0, -6)) -> PointLight2D:
	if not lights_on:
		return null
	var l := PointLight2D.new()
	l.texture = UIKit.light_texture()
	l.texture_scale = scale_
	l.color = col
	l.energy = energy
	l.position = offset
	l.set_meta("base", energy)
	parent.add_child(l)
	return l


func _build_decor() -> void:
	for d in world["decor"]:
		var s := _sprite("res://assets/gen/props/%s.png" % d[0], Vector2(d[1], d[2]))
		if (int(d[1]) + int(d[2])) % 2 == 0:
			s.flip_h = true
	# Home: signpost and the expedition's campfire.
	_sprite("res://assets/gen/props/signpost.png", home_pos + Vector2(-26, 4))
	var hf := _sprite("res://assets/gen/props/bigfire.png", home_pos + Vector2(0, -8), 2)
	fire_nodes.append(hf)
	_light(hf, Color(1.0, 0.65, 0.35), 2.6, 1.2)
	fires.append(home_pos)


func _build_sites() -> void:
	var taken: Dictionary = e["taken"]
	var today := Game.expedition_day()
	for s in world["sites"]:
		var id: String = s["id"]
		var pos := Vector2(s["pos"][0], s["pos"][1])
		var node: Sprite2D = null
		var light: PointLight2D = null
		match s["kind"]:
			"cache":
				if taken.has(id): continue
				node = _sprite("res://assets/gen/props/cache.png", pos, 2)
				light = _light(node, Color(1.0, 0.9, 0.6), 0.5, 0.6)
			"night":
				if taken.has(id): continue
				node = _sprite("res://assets/gen/props/cache_night.png", pos, 2)
				light = _light(node, Color(0.5, 0.7, 1.0), 0.8, 1.0)
			"ruin":
				node = _sprite("res://assets/gen/props/ruin.png", pos)
				if not taken.has(id):
					var gp := Sprite2D.new()
					gp.texture = UIKit.tex("res://assets/gen/props/ground_pack.png")
					gp.position = Vector2(0, -4)
					node.add_child(gp)
					light = _light(node, Color(1.0, 0.9, 0.6), 0.6, 0.6)
			"camp":
				node = _sprite("res://assets/gen/props/enemy_tent.png" if s["fac"] != "crown" else "res://assets/gen/props/shrine.png", pos)
				light = _light(node, Color(1.0, 0.5, 0.3) if s["fac"] != "crown" else Color(0.8, 0.5, 1.0), 1.4, 0.9)
			"fire":
				node = _sprite("res://assets/gen/props/campfire.png", pos, 2)
				fire_nodes.append(node)
				light = _light(node, Color(1.0, 0.65, 0.35), 2.0, 1.1)
				fires.append(pos)
			"bush":
				var used := int(taken.get("bush:" + id, -1)) == today
				node = _sprite("res://assets/gen/props/%s.png" % ("bush_empty" if used else "bush"), pos)
		if node:
			sites[id] = {"site": s, "node": node, "light": light}


func _place_army(a: Dictionary, i: int) -> Vector2:
	var p: Array = a.get("pos", [0, 0])
	if p.size() == 2 and (float(p[0]) != 0.0 or float(p[1]) != 0.0):
		return Vector2(p[0], p[1])
	return home_pos + Vector2(30, -24 + i * 22)


func _build_armies() -> void:
	var arms := Game.field_armies()
	for i in arms.size():
		_add_group(arms[i], _place_army(arms[i], i))


func _add_group(a: Dictionary, pos: Vector2) -> UnitGroup:
	var g: UnitGroup = UnitGroup.new().setup(a, true)
	g.position = pos
	entities.add_child(g)
	groups[int(a["id"])] = g
	drain_acc[int(a["id"])] = 0.0
	starve_acc[int(a["id"])] = 0.0
	return g


func _build_enemies() -> void:
	var defeated: Dictionary = e["defeated"]
	for r in world["roamers"]:
		if not defeated.has(r["id"]):
			_add_enemy(r["id"], "roamer", r["army"], Vector2(r["pos"][0], r["pos"][1]), "")
	for r in world["rivals"]:
		if defeated.has(r["id"]):
			continue
		var st: Dictionary = e["rivals"].get(r["id"], {})
		var pos := Vector2(r["pos"][0], r["pos"][1])
		if st.has("pos"):
			pos = Vector2(st["pos"][0], st["pos"][1])
		_add_enemy(r["id"], "rival", r["army"], pos, "", int(st.get("packs", 0)))
	for s in world["sites"]:
		if s["kind"] == "camp" and not defeated.has(s["id"]):
			_add_enemy(s["id"], "guard", s["guard"], Vector2(s["pos"][0] + 18, s["pos"][1] + 10), s["id"])


func _add_enemy(id: String, kind: String, def: Dictionary, pos: Vector2, site_id: String, packs: int = 0) -> Dictionary:
	var army := WorldGen.enemy_army(Data, def, packs)
	if kind == "rival":
		army["faction"] = def["f"]
	var g: UnitGroup = UnitGroup.new().setup(army, false)
	if kind == "rival":
		g.banner_col = Color(0.6, 0.3, 0.8)
	g.position = pos
	entities.add_child(g)
	var en := {"id": id, "kind": kind, "def": def, "army": army, "node": g, "home": pos, "target": pos, "cool": 0.0,
		"wander": 0.0, "site": site_id, "packs": packs}
	enemies.append(en)
	return en


func _build_fog() -> void:
	fog_img = Image.create(WorldGen.W, WorldGen.H, false, Image.FORMAT_LA8)
	var raw: String = e.get("fog", "")
	var loaded := false
	if raw != "":
		var data := Marshalls.base64_to_raw(raw).decompress(WorldGen.W * WorldGen.H * 2, FileAccess.COMPRESSION_DEFLATE)
		if data.size() == WorldGen.W * WorldGen.H * 2:
			fog_img.set_data(WorldGen.W, WorldGen.H, false, Image.FORMAT_LA8, data)
			loaded = true
	if not loaded:
		fog_img.fill(Color(0, 0, 0, 1))
	fog_tex = ImageTexture.create_from_image(fog_img)
	fog_sprite = Sprite2D.new()
	fog_sprite.texture = fog_tex
	fog_sprite.centered = false
	fog_sprite.scale = Vector2(WorldGen.TILE, WorldGen.TILE)
	fog_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	fog_sprite.z_index = 100
	add_child(fog_sprite)
	_reveal(home_pos, 8)
	if float(e["time"]) <= 21.0 and not world["sites"].is_empty():
		var first: Dictionary = world["sites"][0]
		_reveal(Vector2(first["pos"][0], first["pos"][1]), 3)
	# Scouts at home reveal a few buried packs on this map.
	if int(e.get("scout", 0)) > 0 and not e.get("scouted", false):
		var n := int(e["scout"])
		for s in world["sites"]:
			if n <= 0:
				break
			if s["kind"] == "cache" and not e["taken"].has(s["id"]):
				_reveal(Vector2(s["pos"][0], s["pos"][1]), 4)
				n -= 1
		e["scouted"] = true


func _reveal(pos: Vector2, r: int) -> void:
	var cx := int(pos.x) / WorldGen.TILE
	var cy := int(pos.y) / WorldGen.TILE
	var changed := false
	for y in range(maxi(0, cy - r - 1), mini(WorldGen.H, cy + r + 2)):
		for x in range(maxi(0, cx - r - 1), mini(WorldGen.W, cx + r + 2)):
			var d := Vector2(x - cx, y - cy).length()
			var a := clampf((d - (r - 2.0)) / 2.5, 0.0, 1.0)
			var cur := fog_img.get_pixel(x, y).a
			if a < cur - 0.01:
				fog_img.set_pixel(x, y, Color(0, 0, 0, a))
				changed = true
	if changed and fog_tex:
		fog_tex.update(fog_img)


func _fogged(pos: Vector2) -> bool:
	var x := clampi(int(pos.x) / WorldGen.TILE, 0, WorldGen.W - 1)
	var y := clampi(int(pos.y) / WorldGen.TILE, 0, WorldGen.H - 1)
	return fog_img.get_pixel(x, y).a > 0.5


# ------------------------------------------------------------------ HUD
func _build_hud() -> void:
	hud = CanvasLayer.new()
	hud.layer = 5
	add_child(hud)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = UIKit.theme()
	hud.add_child(root)
	army_bar = HBoxContainer.new()
	army_bar.position = Vector2(10, 10)
	army_bar.add_theme_constant_override("separation", 8)
	root.add_child(army_bar)
	var tr := HBoxContainer.new()
	tr.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	tr.position = Vector2(-420, 10)
	tr.custom_minimum_size = Vector2(410, 0)
	tr.alignment = BoxContainer.ALIGNMENT_END
	tr.add_theme_constant_override("separation", 8)
	root.add_child(tr)
	var dp := PanelContainer.new()
	var dh := HBoxContainer.new()
	dp.add_child(dh)
	day_icon = UIKit.tex_rect(UIKit.icon("sun"), 2.5)
	day_icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	dh.add_child(day_icon)
	day_label = UIKit.label("Day 1", 20)
	dh.add_child(day_label)
	tr.add_child(dp)
	satchel_btn = UIKit.button("Packs 0/3", _open_satchel, 20, Vector2(150, 56))
	satchel_btn.icon = UIKit.icon("pack")
	satchel_btn.expand_icon = false
	tr.add_child(satchel_btn)
	var menu := UIKit.button("Menu", _open_menu, 18, Vector2(84, 56))
	tr.add_child(menu)
	pointers = Pointers.new()
	pointers.camera = camera
	root.add_child(pointers)
	joystick = Joystick.new()
	root.add_child(joystick)
	_anchor(joystick, Vector2(0, 1), Vector2(16, -16 - joystick.size.y), joystick.size)
	action_btn = UIKit.button("", _on_action, 26, Vector2(270, 86))
	root.add_child(action_btn)
	_anchor(action_btn, Vector2(1, 1), Vector2(-290, -116), Vector2(270, 86))
	action_btn.visible = false
	toast = UIKit.label("", 24, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	toast.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	toast.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(toast)
	toast.anchor_right = 1.0
	toast.offset_left = 200
	toast.offset_right = -200
	toast.offset_top = 110
	toast.offset_bottom = 180
	hint = UIKit.label("Stick or tap the ground to move · Tap an army card to switch", 16, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(hint)
	hint.anchor_top = 1.0
	hint.anchor_bottom = 1.0
	hint.anchor_right = 1.0
	hint.offset_top = -30
	hint.offset_bottom = -6
	overlay = CanvasLayer.new()
	overlay.layer = 10
	add_child(overlay)
	_refresh_hud()


func _anchor(c: Control, anchor: Vector2, offset: Vector2, size_: Vector2) -> void:
	c.anchor_left = anchor.x
	c.anchor_right = anchor.x
	c.anchor_top = anchor.y
	c.anchor_bottom = anchor.y
	c.offset_left = offset.x
	c.offset_top = offset.y
	c.offset_right = offset.x + size_.x
	c.offset_bottom = offset.y + size_.y


func _update_pointers() -> void:
	var t: Array = [{"pos": home_pos, "col": Color(1, 0.8, 0.45), "text": "HOME"}]
	var night := is_night()
	for id in sites:
		var s: Dictionary = sites[id]["site"]
		if not (s["kind"] == "cache" or (s["kind"] == "night" and night) or (s["kind"] == "ruin" and not e["taken"].has(id))):
			continue
		var p := Vector2(s["pos"][0], s["pos"][1])
		if _fogged(p):
			continue
		t.append({"pos": p, "col": Color(0.6, 0.8, 1.0) if s["kind"] == "night" else UIKit.GOLD, "text": "PACK"})
	for gid in groups:
		if gid != selected:
			t.append({"pos": groups[gid].position, "col": Data.faction_color(groups[gid].army["faction"]).lightened(0.3), "text": String(groups[gid].army["name"]).trim_prefix("The ")})
	pointers.targets = t


func _refresh_hud() -> void:
	UIKit.clear(army_bar)
	for a in Game.field_armies():
		var id := int(a["id"])
		var pc := PanelContainer.new()
		var on := id == selected
		pc.add_theme_stylebox_override("panel", UIKit.box(Color(0.12, 0.09, 0.1, 0.92), UIKit.GOLD if on else UIKit.EDGE, 3 if on else 2, 6, 6))
		pc.custom_minimum_size = Vector2(180, 0)
		pc.mouse_filter = Control.MOUSE_FILTER_STOP
		pc.gui_input.connect(_on_army_card.bind(id))
		var v := VBoxContainer.new()
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_theme_constant_override("separation", 0)
		pc.add_child(v)
		var lead := PackRules.leader_of(a)
		var nm := UIKit.label(("Led · " if not lead.is_empty() else "") + String(a["name"]).trim_prefix("The "), 16, Data.faction_color(a["faction"]).lightened(0.3))
		nm.mouse_filter = Control.MOUSE_FILTER_IGNORE
		nm.clip_text = true
		nm.custom_minimum_size = Vector2(168, 0)
		v.add_child(nm)
		var row := HBoxContainer.new()
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(UIKit.icon_text("sword", str(a["cards"].size()), 16))
		var rc := UIKit.RED if int(a["rations"]) <= 2 else UIKit.INK
		row.add_child(UIKit.icon_text("ration", str(a["rations"]), 16, rc))
		if int(a.get("armor", 0)) > 0:
			row.add_child(UIKit.icon_text("armor", str(a["armor"]), 16))
		v.add_child(row)
		var fb := UIKit.button("Following" if a.get("follow", false) else "Holding", _toggle_follow.bind(id), 14, Vector2(0, 34))
		if id == selected:
			fb.text = "Leading"
			fb.disabled = true
		v.add_child(fb)
		army_bar.add_child(pc)
	satchel_btn.text = "Packs %d/%d" % [e["satchel"].size(), int(cfg["satchel"])]


func _on_army_card(ev: InputEvent, id: int) -> void:
	if ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
		_select(id)


func _toggle_follow(id: int) -> void:
	var a := Game.find_field_army(id)
	a["follow"] = not a.get("follow", false)
	_refresh_hud()


func _select(id: int) -> void:
	if not groups.has(id):
		return
	selected = id
	e["sel"] = id
	move_target = null
	for gid in groups:
		groups[gid].set_selected(gid == id)
		var a: Dictionary = groups[gid].army
		groups[gid].set_label("%s · %d" % [a["name"], a["cards"].size()], UIKit.GOLD)
	_refresh_hud()


func _toast(text: String, secs: float = 2.6) -> void:
	toast.text = text
	toast.modulate.a = 1.0
	var tw := create_tween()
	tw.tween_interval(secs)
	tw.tween_property(toast, "modulate:a", 0.0, 0.6)


# ------------------------------------------------------------------ loop
func _unhandled_input(ev: InputEvent) -> void:
	if paused or busy_dig > 0.0:
		return
	if ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
		var wp := get_global_mouse_position()
		# Tapping one of your armies switches to it.
		for gid in groups:
			if groups[gid].position.distance_to(wp) < 18.0:
				_select(gid)
				return
		move_target = wp


func is_night() -> bool:
	var ph := fmod(float(e["time"]), float(cfg["day_length"])) / float(cfg["day_length"])
	return ph >= float(cfg["night_start"]) and ph < float(cfg["night_end"])


func _darkness() -> float:
	var ph := fmod(float(e["time"]), float(cfg["day_length"])) / float(cfg["day_length"])
	var ns := float(cfg["night_start"])
	var ne := float(cfg["night_end"])
	if ph < 0.05:
		return lerpf(0.55, 0.0, ph / 0.05)
	if ph < ns - 0.07:
		return 0.0
	if ph < ns:
		return lerpf(0.0, 0.85, (ph - (ns - 0.07)) / 0.07)
	if ph < ne:
		return 0.85
	return lerpf(0.85, 0.55, (ph - ne) / (1.0 - ne))


func _update_daylight() -> void:
	var dk := _darkness()
	var day_col := Color(1.0, 0.98, 0.95)
	var dusk_col := Color(0.85, 0.55, 0.5)
	var night_col := Color(0.16, 0.18, 0.34)
	var c := day_col.lerp(dusk_col, clampf(dk / 0.45, 0.0, 1.0)) if dk < 0.45 else dusk_col.lerp(night_col, clampf((dk - 0.45) / 0.4, 0.0, 1.0))
	if not lights_on:
		c = c.lerp(Color(1, 1, 1), 0.35)  # no lights to see by, so keep nights readable
	canvas_mod.color = c
	var night := is_night()
	for id in sites:
		var st: Dictionary = sites[id]
		if st["light"]:
			st["light"].energy = float(st["light"].get_meta("base")) * (0.1 + dk * 0.75)
		if st["site"]["kind"] == "night":
			st["node"].visible = night
	for g in groups.values():
		if g.light:
			g.light.energy = 0.05 + dk * 0.55
	for f in fire_nodes:
		for ch in f.get_children():
			if ch is PointLight2D:
				ch.energy = float(ch.get_meta("base")) * (0.15 + dk * 0.7)
	day_label.text = "Day %d · %s" % [Game.expedition_day(), "Night" if night else ("Dusk" if dk > 0.2 else "Day")]
	day_icon.texture = UIKit.icon("moon" if night else "sun")


func _process(delta: float) -> void:
	anim_t += delta
	var fr := int(anim_t * 4.0) % 2
	for f in fire_nodes:
		f.frame = fr
	for id in sites:
		var k: String = sites[id]["site"]["kind"]
		if k == "cache" or k == "night":
			sites[id]["node"].frame = int(anim_t * 2.0 + id.hash() % 7) % 2
	if paused:
		return
	e["time"] = float(e["time"]) + delta
	_update_daylight()
	_night_events()
	if busy_dig > 0.0:
		busy_dig -= delta
		action_btn.text = "Digging" + ".".repeat(int(anim_t * 4.0) % 4)
		if busy_dig <= 0.0:
			_finish_dig()
		return
	_move_player(delta)
	_move_enemies(delta)
	if paused:
		return
	_rations(delta)
	if paused:
		return
	_update_action()
	_update_pointers()
	if groups.has(selected):
		camera.position = groups[selected].position
	save_acc += delta
	if save_acc >= SAVE_EVERY:
		save_acc = 0.0
		_save()
		if OS.is_debug_build() or OS.has_feature("web"):
			print("fps %d, time %.1f" % [Engine.get_frames_per_second(), float(e["time"])])


func _input_vector() -> Vector2:
	var v := Vector2(Input.get_axis("ui_left", "ui_right"), Input.get_axis("ui_up", "ui_down"))
	if Input.is_physical_key_pressed(KEY_A): v.x -= 1
	if Input.is_physical_key_pressed(KEY_D): v.x += 1
	if Input.is_physical_key_pressed(KEY_W): v.y -= 1
	if Input.is_physical_key_pressed(KEY_S): v.y += 1
	if joystick.vector != Vector2.ZERO:
		v = joystick.vector
	return v.limit_length(1.0)


func _step(node: Node2D, dir: Vector2, speed: float, delta: float) -> bool:
	if dir == Vector2.ZERO:
		return false
	var step := dir * speed * delta
	var np := node.position + step
	if WorldGen.walkable(world, np + Vector2(0, -2)):
		node.position = np
		return true
	if WorldGen.walkable(world, node.position + Vector2(step.x, -2)):
		node.position.x += step.x
		return absf(step.x) > 0.01
	if WorldGen.walkable(world, node.position + Vector2(0, step.y - 2)):
		node.position.y += step.y
		return absf(step.y) > 0.01
	return false


func _move_player(delta: float) -> void:
	var speed := float(cfg["army_speed"])
	var v := _input_vector()
	if v != Vector2.ZERO:
		move_target = null
	for gid in groups:
		var g: UnitGroup = groups[gid]
		var dir := Vector2.ZERO
		if gid == selected:
			if v != Vector2.ZERO:
				dir = v
			elif move_target != null:
				var d: Vector2 = move_target - g.position
				if d.length() < 3.0:
					move_target = null
				else:
					dir = d.normalized()
		elif g.army.get("follow", false) and groups.has(selected):
			var lead: UnitGroup = groups[selected]
			var off := Vector2(-28, (list_index(gid) - 1.5) * 18)
			var d := lead.position + off - g.position
			if d.length() > 10.0:
				dir = d.normalized() * minf(1.0, d.length() / 30.0)
		var moved := _step(g, dir, speed, delta)
		g.moving = moved
		if moved:
			g.set_facing(dir.x)
			var tile := Vector2i(int(g.position.x) / WorldGen.TILE, int(g.position.y) / WorldGen.TILE)
			if last_tile.get(gid, Vector2i(-1, -1)) != tile:
				last_tile[gid] = tile
				_reveal(g.position, 7)
				if gid == selected:
					var reg := WorldGen.faction_at(world, g.position)
					if reg != last_region:
						if last_region != "":
							_toast("Entering the %s" % Data.faction(reg).get("name", reg))
						last_region = reg
		elif gid == selected and move_target != null and dir != Vector2.ZERO:
			move_target = null


func list_index(gid: int) -> int:
	var i := 0
	for k in groups:
		if k == gid:
			return i
		i += 1
	return 0


func _near_fire(pos: Vector2) -> bool:
	for f in fires:
		if pos.distance_to(f) < FIRE_SAFE_R:
			return true
	return false


func _move_enemies(delta: float) -> void:
	var night := is_night()
	for en in enemies.duplicate():
		var g: UnitGroup = en["node"]
		en["cool"] = maxf(0.0, float(en["cool"]) - delta)
		var speed := 30.0 if not night else 42.0
		var aggro := 70.0 if not night else 120.0
		var chase: UnitGroup = null
		var best := 1e9
		for pg: UnitGroup in groups.values():
			var d := pg.position.distance_to(g.position)
			if d < best and not _near_fire(pg.position):
				best = d
				chase = pg
		var dir := Vector2.ZERO
		match en["kind"]:
			"guard":
				if chase and best < 60.0 and chase.position.distance_to(en["home"]) < 110.0 and en["cool"] <= 0.0:
					dir = (chase.position - g.position).normalized()
				elif g.position.distance_to(en["home"]) > 3.0:
					dir = (en["home"] - g.position).normalized() * 0.6
			"rival":
				if chase and best < 50.0 and en["cool"] <= 0.0:
					dir = (chase.position - g.position).normalized()
				else:
					var tgt := _rival_target(en)
					if tgt != "":
						var tp := Vector2(sites[tgt]["site"]["pos"][0], sites[tgt]["site"]["pos"][1])
						if g.position.distance_to(tp) < 6.0:
							_rival_take(en, tgt)
						else:
							dir = (tp - g.position).normalized()
				speed = 34.0
			_:
				if chase and best < aggro and en["cool"] <= 0.0:
					dir = (chase.position - g.position).normalized()
				else:
					en["wander"] = float(en["wander"]) - delta
					if en["wander"] <= 0.0 or g.position.distance_to(en["target"]) < 4.0:
						en["wander"] = rng.randf_range(2.0, 5.0)
						en["target"] = en["home"] + Vector2(rng.randf_range(-120, 120), rng.randf_range(-120, 120))
					dir = (en["target"] - g.position).normalized() * 0.5
		var moved := _step(g, dir, speed, delta)
		g.moving = moved
		if moved:
			g.set_facing(dir.x)
		elif dir != Vector2.ZERO and en["kind"] == "roamer":
			en["wander"] = 0.0
		var fog := _fogged(g.position)
		g.visible = not fog
		var near := best < 150.0
		g.set_selected(false)
		g.name_label.visible = near and not fog
		if near:
			g.set_label(_enemy_title(en) + " · %d" % g.army["cards"].size(), Color(1, 0.55, 0.5))
		if chase and best < CONTACT_R and en["cool"] <= 0.0:
			_start_battle(en, chase)
			return


func _rival_target(en: Dictionary) -> String:
	var g: UnitGroup = en["node"]
	var best := ""
	var bd := 1e9
	for id in sites:
		var s: Dictionary = sites[id]["site"]
		if s["kind"] != "cache" and not (s["kind"] == "night" and is_night()):
			continue
		var d := g.position.distance_to(Vector2(s["pos"][0], s["pos"][1]))
		if d < bd:
			bd = d
			best = id
	return best


func _rival_take(en: Dictionary, site_id: String) -> void:
	_remove_site(site_id)
	en["packs"] = int(en["packs"]) + 1
	en["army"] = WorldGen.enemy_army(Data, en["def"], int(en["packs"]))
	var g: UnitGroup = en["node"]
	g.army = en["army"]
	g.rebuild()
	e["rivals"][en["id"]] = {"packs": en["packs"], "pos": [g.position.x, g.position.y]}
	Game.mark_taken(site_id)
	if not _fogged(g.position):
		_toast("A rival collector dug up a pack. Its army grows.")


func _remove_site(id: String) -> void:
	if not sites.has(id):
		return
	var st: Dictionary = sites[id]
	if st["site"]["kind"] == "ruin":
		for ch in st["node"].get_children():
			ch.queue_free()
		st["light"] = null
		return
	st["node"].queue_free()
	sites.erase(id)


func _enemy_title(en: Dictionary) -> String:
	match en["kind"]:
		"guard":
			return "The Crown Remnant" if en["def"]["f"] == "crown" else "War-camp guard"
		"rival":
			return "Rival collector"
		"night":
			return "Night stalkers"
	return "%s raiders" % Data.faction(en["def"]["f"]).get("name", "")


func _night_events() -> void:
	var idx := int(float(e["time"]) / float(cfg["day_length"]))
	if is_night() and night_index != idx:
		night_index = idx
		_toast("Night falls. Moonlit packs glow — and worse things wander.", 3.5)
		for k in 3:
			if groups.is_empty():
				break
			var anchor: UnitGroup = groups.values()[rng.randi() % groups.size()]
			for attempt in 20:
				var p := anchor.position + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(220, 320)
				if WorldGen.walkable(world, p) and not _near_fire(p):
					night_spawn_id += 1
					var fac := WorldGen.faction_at(world, p)
					var d := p.distance_to(Vector2(WorldGen.W, WorldGen.H) * WorldGen.TILE / 2.0) / (WorldGen.W * WorldGen.TILE / 2.0)
					var def := {"f": fac, "tier": WorldGen._danger_tier(d), "seed": rng.randi(), "cap": WorldGen._cap_for(d) + 1}
					_add_enemy("n%d_%d" % [idx, night_spawn_id], "night", def, p, "")
					break
	elif not is_night() and night_index == idx:
		# Dawn: the night stalkers fade back into the dark.
		for en in enemies.duplicate():
			if en["kind"] == "night":
				en["node"].queue_free()
				enemies.erase(en)
		night_index = -2


# ------------------------------------------------------------------ rations
func _rations(delta: float) -> void:
	var drain := float(cfg["ration_drain_seconds"])
	var starve := float(cfg["starve_seconds"])
	var dirty := false
	for a in Game.field_armies().duplicate():
		var id := int(a["id"])
		drain_acc[id] = float(drain_acc.get(id, 0.0)) + delta
		if drain_acc[id] >= drain:
			drain_acc[id] = 0.0
			if int(a["rations"]) > 0:
				a["rations"] = int(a["rations"]) - 1
				dirty = true
				if int(a["rations"]) == 2:
					_toast("%s is running out of rations. Forage berry bushes!" % a["name"])
		if int(a["rations"]) <= 0:
			starve_acc[id] = float(starve_acc.get(id, 0.0)) + delta
			if starve_acc[id] >= starve:
				starve_acc[id] = 0.0
				var before: int = a["cards"].size()
				var res := Game.starve(id, rng)
				_toast("%s is starving — a soldier has died." % a["name"])
				if before <= 1 or res == "lost":
					_army_gone(id)
				else:
					groups[id].rebuild()
				if res == "lost":
					_lost()
					return
				dirty = true
		else:
			starve_acc[id] = 0.0
	if dirty:
		_refresh_hud()


# ------------------------------------------------------------------ interactions
func _update_action() -> void:
	action_kind = ""
	action_ref = ""
	if not groups.has(selected):
		action_btn.visible = false
		return
	var pos: Vector2 = groups[selected].position
	if pos.distance_to(home_pos) < 40.0:
		action_kind = "home"
		action_btn.text = "Send army home"
	else:
		var best := INTERACT_R
		for id in sites:
			var s: Dictionary = sites[id]["site"]
			var d := pos.distance_to(Vector2(s["pos"][0], s["pos"][1]))
			if d > best:
				continue
			match s["kind"]:
				"cache":
					action_kind = "dig"; action_btn.text = "Dig up pack"
				"night":
					if is_night():
						action_kind = "dig"; action_btn.text = "Dig moonlit pack"
					else:
						continue
				"ruin":
					if e["taken"].has(id):
						continue
					action_kind = "dig"; action_btn.text = "Search ruin"
				"bush":
					if int(e["taken"].get("bush:" + id, -1)) == Game.expedition_day():
						continue
					action_kind = "forage"; action_btn.text = "Forage (+%d)" % int(cfg["forage_rations"])
				"fire":
					if is_night():
						action_kind = "rest"; action_btn.text = "Rest until dawn"
					else:
						continue
				_:
					continue
			best = d
			action_ref = id
	action_btn.visible = action_kind != ""


func _on_action() -> void:
	if paused or busy_dig > 0.0:
		return
	match action_kind:
		"dig":
			busy_dig = 0.9 if sites[action_ref]["site"]["kind"] != "ruin" else 0.4
			dig_site = action_ref
			groups[selected].moving = false
		"forage":
			var a := Game.find_field_army(selected)
			a["rations"] = int(a["rations"]) + int(cfg["forage_rations"])
			e["taken"]["bush:" + action_ref] = Game.expedition_day()
			var st: Dictionary = sites[action_ref]
			st["node"].texture = UIKit.tex("res://assets/gen/props/bush_empty.png")
			_toast("+%d rations for %s" % [int(cfg["forage_rations"]), a["name"]])
			Game.save()
			_refresh_hud()
		"rest":
			_rest_until_dawn()
		"home":
			_confirm_home()


func _finish_dig() -> void:
	var id := dig_site
	if not sites.has(id):
		return
	var s: Dictionary = sites[id]["site"]
	var pack := WorldGen.pack_for_site(s, Game.take_uids(1))
	if s["fac"] == "crown":
		pack["f"] = "crown"
	if Game.add_to_satchel(pack, id):
		_remove_site(id)
		_toast("You found a %s! (%s)" % [Data.tier(pack["tier"]).get("name", "pack"), Data.faction(pack["f"]).get("name", "")], 3.0)
		_pack_found_flourish(Vector2(s["pos"][0], s["pos"][1]))
	else:
		_toast("Your satchel is full. Open a pack to make room, or leave this one.", 3.5)
	_refresh_hud()


func _pack_found_flourish(pos: Vector2) -> void:
	var spr := Sprite2D.new()
	spr.texture = UIKit.tex("res://assets/gen/props/ground_pack.png")
	spr.position = pos + Vector2(0, -10)
	spr.z_index = 50
	add_child(spr)
	var tw := create_tween()
	tw.tween_property(spr, "position:y", pos.y - 34, 0.5).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(spr, "scale", Vector2(1.6, 1.6), 0.5)
	tw.tween_property(spr, "modulate:a", 0.0, 0.4)
	tw.tween_callback(spr.queue_free)


func _rest_until_dawn() -> void:
	var dl := float(cfg["day_length"])
	var t := float(e["time"])
	var cycle := floorf(t / dl)
	e["time"] = (cycle + 1.0) * dl + 1.0
	for a in Game.field_armies():
		a["rations"] = maxi(0, int(a["rations"]) - 3)
	for en in enemies.duplicate():
		if en["kind"] == "night":
			en["node"].queue_free()
			enemies.erase(en)
	night_index = -2
	_toast("Your armies rest by the fire until dawn (-3 rations each).", 3.0)
	_save()
	_refresh_hud()


func _confirm_home() -> void:
	var a := Game.find_field_army(selected)
	_dialog("Send %s home?" % a["name"], "They walk back to the village and settle there, safe for good. They leave this expedition.",
		[["Send home", _send_home], ["Stay", func(): pass]])


func _send_home() -> void:
	var id := selected
	_save()
	var res := Game.return_home(id)
	if groups.has(id):
		groups[id].queue_free()
		groups.erase(id)
	if res == "ended":
		ended.emit("home")
		return
	_select(groups.keys()[0])
	_toast("They're safe. The village will welcome them.")


# ------------------------------------------------------------------ satchel & packs
func _open_satchel() -> void:
	if paused:
		return
	var panel := _overlay_panel("Satchel")
	var v: VBoxContainer = panel.get_meta("body")
	if e["satchel"].is_empty():
		v.add_child(UIKit.label("No sealed packs. Dig them up across the land.", 20, UIKit.DIM))
	var full := Game.field_armies().size() >= int(cfg["max_armies"])
	for pk in e["satchel"]:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 12)
		var wf: String = pk["f"]
		row.add_child(UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/wrapper_%s.png" % wf), 0.8))
		var info := VBoxContainer.new()
		info.add_child(UIKit.label(Data.tier(pk["tier"]).get("name", "Pack"), 22, UIKit.GOLD))
		info.add_child(UIKit.label(Data.faction(wf).get("name", ""), 18, Data.faction_color(wf).lightened(0.3)))
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(info)
		var b := UIKit.button("Open" if not full else "4 armies out", _open_pack.bind(int(pk["uid"]), panel), 20, Vector2(170, 56))
		b.disabled = full
		row.add_child(b)
		v.add_child(row)
	if full:
		v.add_child(UIKit.label("You can field 4 armies. Send one home to open more packs here.", 16, UIKit.DIM))
	v.add_child(UIKit.label("Packs carried home go to your storehouse. If every army falls, the satchel is lost.", 16, UIKit.DIM))


func _open_pack(uid: int, panel: Control) -> void:
	panel.get_parent().queue_free()
	var pos: Vector2 = groups[selected].position + Vector2(-26, 14) if groups.has(selected) else home_pos
	if not WorldGen.walkable(world, pos):
		pos = groups[selected].position if groups.has(selected) else home_pos
	var pk: Dictionary = {}
	for x in e["satchel"]:
		if int(x["uid"]) == uid:
			pk = x.duplicate()
	var army := Game.open_satchel_pack(uid, pos)
	if army.is_empty():
		paused = false
		return
	paused = true
	var pv := PackView.new()
	pv.theme = UIKit.theme()
	overlay.add_child(pv)
	pv.open(army, pk.get("f", army["faction"]), pk.get("tier", "field"))
	pv.finished.connect(func():
		pv.queue_free()
		paused = false
		var g := _add_group(army, pos)
		g.modulate = Color(3, 3, 2, 0)
		create_tween().tween_property(g, "modulate", Color.WHITE, 0.8)
		_select(int(army["id"]))
		_toast("%s joins the expedition!" % army["name"]))


func _overlay_panel(title: String) -> PanelContainer:
	paused = true
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.theme = UIKit.theme()
	overlay.add_child(root)
	root.add_child(UIKit.dimmer(0.6))
	var panel := PanelContainer.new()
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	v.custom_minimum_size = Vector2(640, 0)
	panel.add_child(v)
	var head := HBoxContainer.new()
	var t := UIKit.label(title, 28, UIKit.GOLD)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(t)
	var close := func():
		root.queue_free()
		paused = false
	head.add_child(UIKit.button("Close", close, 20, Vector2(120, 52)))
	v.add_child(head)
	var body := VBoxContainer.new()
	body.add_theme_constant_override("separation", 10)
	v.add_child(body)
	panel.set_meta("body", body)
	root.add_child(panel)
	panel.reset_size()
	panel.position = (get_viewport_rect().size - Vector2(680, 420)) / 2.0
	return panel


func _dialog(title: String, text: String, buttons: Array) -> void:
	var panel := _overlay_panel(title)
	var v: VBoxContainer = panel.get_meta("body")
	var l := UIKit.label(text, 20)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(620, 0)
	v.add_child(l)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	for b in buttons:
		var cb: Callable = b[1]
		var press := func():
			panel.get_parent().queue_free()
			paused = false
			cb.call()
		row.add_child(UIKit.button(b[0], press, 22, Vector2(200, 60)))
	v.add_child(row)


func _open_menu() -> void:
	var panel := _overlay_panel("Expedition")
	var v: VBoxContainer = panel.get_meta("body")
	v.add_child(UIKit.label("Day %d · %d packs found · %d fallen" % [Game.expedition_day(), int(e.get("found", 0)), int(e.get("fallen", 0))], 20))
	v.add_child(UIKit.label("Walk an army to the campfire by the signpost (west) to send it home.", 18, UIKit.DIM))
	var rf := CheckButton.new()
	rf.text = "Reduced flashes"
	rf.button_pressed = bool(Game.p["settings"].get("reduced_flashes", false))
	rf.toggled.connect(func(on): Game.p["settings"]["reduced_flashes"] = on; Game.save())
	v.add_child(rf)
	var lf := CheckButton.new()
	lf.text = "Low effects (no dynamic lights, faster on weak phones)"
	lf.button_pressed = bool(Game.p["settings"].get("low_fx", false))
	lf.toggled.connect(func(on): Game.p["settings"]["low_fx"] = on; Game.save())
	v.add_child(lf)
	v.add_child(UIKit.label("Effects change applies when you next enter the map.", 14, UIKit.DIM))


# ------------------------------------------------------------------ battle
func _start_battle(en: Dictionary, contact: UnitGroup) -> void:
	paused = true
	move_target = null
	var armies: Array = []
	var ids: Array = []
	for gid in groups:
		var g: UnitGroup = groups[gid]
		if g == contact or g.position.distance_to(contact.position) < ALLY_R:
			armies.append(Game.find_field_army(gid))
			ids.append(gid)
			g.moving = false
			g.play_attack()
	en["node"].play_attack()
	var br := BattleRules.new()
	var night_bonus := 1 if is_night() and en["kind"] in ["roamer", "night"] else 0
	br.setup(Data, armies, en["army"], int(e["seed"]) ^ hash(en["id"]) ^ int(float(e["time"]) * 100.0), night_bonus)
	var bv := BattleView.new()
	bv.theme = UIKit.theme()
	overlay.add_child(bv)
	var title := _enemy_title(en)
	if armies.size() > 1:
		title += "  —  %d of your armies fight together" % armies.size()
	bv.open(br, title)
	bv.finished.connect(_after_battle.bind(bv, en, ids))


func _after_battle(outcome: Dictionary, bv: BattleView, en: Dictionary, ids: Array) -> void:
	bv.queue_free()
	_save_positions()
	var cause := "fell to %s on day %d" % [_enemy_title(en).to_lower(), Game.expedition_day()]
	var res := Game.apply_battle(outcome, cause)
	for gid in ids:
		if Game.find_field_army(gid).is_empty():
			_army_gone(gid)
		elif groups.has(gid):
			groups[gid].army = Game.find_field_army(gid)
			groups[gid].rebuild()
	if res == "lost":
		_lost()
		return
	if outcome["won"]:
		_enemy_defeated(en)
	else:
		en["cool"] = 5.0
		for gid in ids:
			if groups.has(gid):
				var g: UnitGroup = groups[gid]
				var away: Vector2 = (g.position - en["node"].position).normalized()
				for k in 10:
					_step(g, away, 6.0, 1.0)
	paused = false
	_select(selected if groups.has(selected) else groups.keys()[0])
	Game.save()


func _enemy_defeated(en: Dictionary) -> void:
	enemies.erase(en)
	var g: UnitGroup = en["node"]
	var tw := create_tween()
	tw.tween_property(g, "modulate:a", 0.0, 0.5)
	tw.tween_callback(g.queue_free)
	if en["kind"] != "night":
		e["defeated"][en["id"]] = true
	var loot: Array = []
	if en["kind"] == "guard":
		for s in world["sites"]:
			if s["id"] == en["site"]:
				var pk := WorldGen.pack_for_site(s, Game.take_uids(1))
				if s["fac"] == "crown":
					pk["f"] = "crown"
				loot.append(pk)
	elif en["kind"] == "rival":
		for k in int(en["packs"]) + 1:
			loot.append({"uid": Game.take_uids(1), "f": en["def"]["f"], "tier": "ruin", "seed": int(en["def"]["seed"]) + 1000 * (k + 1)})
	var got := 0
	for pk in loot:
		if Game.add_to_satchel(pk, ""):
			got += 1
	if got > 0:
		_toast("Victory! %d pack%s claimed." % [got, "s" if got > 1 else ""], 3.0)
		_pack_found_flourish(g.position)
	elif not loot.is_empty():
		_toast("Victory — but your satchel is full. The packs are lost to the mud.", 3.5)
	else:
		_toast("Victory! Rations recovered from the field.")
	_refresh_hud()


func _army_gone(id: int) -> void:
	if groups.has(id):
		var g: UnitGroup = groups[id]
		groups.erase(id)
		var tw := create_tween()
		tw.tween_property(g, "modulate:a", 0.0, 0.8)
		tw.tween_callback(g.queue_free)
	if selected == id and not groups.is_empty():
		_select(groups.keys()[0])


func _lost() -> void:
	paused = true
	var last: Dictionary = Game.p.get("last_expedition", {})
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.theme = UIKit.theme()
	overlay.add_child(root)
	root.add_child(UIKit.dimmer(0.9))
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 14)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(v)
	v.add_child(UIKit.label("YOUR EXPEDITION HAS FALLEN", 40, UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Every army you led is gone. This land is lost to you.", 22, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Survived %d days · %d packs found · %d sealed packs lost with them" % [int(last.get("day", 1)), int(last.get("found", 0)), int(last.get("satchel_lost", 0))], 20, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Their names are carved on the village memorial.", 20, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	var b := UIKit.button("Return to the village", func(): ended.emit("lost"), 24, Vector2(340, 70))
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(b)


# ------------------------------------------------------------------ save
func _save_positions() -> void:
	for a in Game.field_armies():
		var id := int(a["id"])
		if groups.has(id):
			a["pos"] = [groups[id].position.x, groups[id].position.y]
	for en in enemies:
		if en["kind"] == "rival":
			e["rivals"][en["id"]] = {"packs": en["packs"], "pos": [en["node"].position.x, en["node"].position.y]}


func _save() -> void:
	if not Game.in_expedition():
		return
	_save_positions()
	e["fog"] = Marshalls.raw_to_base64(fog_img.get_data().compress(FileAccess.COMPRESSION_DEFLATE))
	Game.save()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST or what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		if is_inside_tree() and Game.in_expedition() and fog_img:
			_save()
