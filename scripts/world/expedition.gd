class_name Expedition
extends Node2D
## The expedition: a procedurally generated world, up to 4 armies, fog, day/night, weather,
## seasons, rations, morale, hidden packs, roaming armies, warlords, rival collectors and a
## trading caravan. Real-time with direct control.

signal ended(kind: String)

const INTERACT_R := 24.0
const CONTACT_R := 14.0
const ALLY_R := 90.0
const FIRE_SAFE_R := 64.0
const SAVE_EVERY := 8.0
const ZOOMS := [2.4, 3.0, 3.8]
## 3/4 camera: the ground is drawn at 75% height (a flatter viewing angle) while soldiers, trees and
## buildings stay upright, so the world reads as a 3D stage seen from a low angle.
const FLAT := 0.75

var e: Dictionary
var world: Dictionary
var cfg: Dictionary
var rng := RandomNumberGenerator.new()
var lights_on := true
var ground: TileMapLayer
var entities: Node2D
var world_root: Node2D
var canvas_mod: CanvasModulate
var camera: Camera2D
var fog_img: Image
var fog_tex: ImageTexture
var fog_sprite: Sprite2D
var atmos: Atmosphere
var pathing: Pathing
var hud: CanvasLayer
var overlay: CanvasLayer
var joystick: Joystick
var minimap: Minimap
var pointers: Pointers
var groups: Dictionary = {}       # army id -> UnitGroup
var sites: Dictionary = {}        # site id -> {site, node, light}
var enemies: Array = []
var fire_nodes: Array = []
var fires: Array = []             # positions of safe fires (campfires, forts, home, made camps)
var home_pos := Vector2.ZERO
var selected := -1
var move_target = null
var orders: Dictionary = {}       # army id -> PackedVector2Array path home
var paused := false
var busy_dig := 0.0
var dig_site := ""
var drain_acc: Dictionary = {}
var starve_acc: Dictionary = {}
var save_acc := 0.0
var map_acc := 0.0
var last_tile: Dictionary = {}
var last_region := ""
var night_index := -1
var last_day := -1
var night_spawn_id := 0
var anim_t := 0.0
var zoom_i := 1
var touches: Dictionary = {}
var pinch_d := 0.0
var last_tap := 0.0
var alert_cool: Dictionary = {}
var footprints: Array = []
var bridge_rolls: Dictionary = {}
var caravan_node: Node2D
var caravan_target := Vector2.ZERO
var weather := "clear"
var tutorial_moved := 0.0
var fx_probe := false
var fx_t := 0.0
var fx_frames := 0
# HUD
var army_bar: HBoxContainer
var day_label: Label
var day_icon: TextureRect
var wx_icon: TextureRect
var goal_label: Label
var satchel_btn: Button
var action_btn: Button
var toast: Label
var hint: Label
var save_icon: TextureRect
var tut_panel: PanelContainer
var tut_label: Label
var action_kind := ""
var action_ref := ""


func _ready() -> void:
	lights_on = UIKit.lights_on()
	e = Game.expd()
	cfg = Data.world["expedition"]
	rng.seed = int(e["seed"]) + int(float(e["time"]) * 10.0)
	world = WorldGen.generate(Data, int(e["seed"]), Game.p["hunts"])
	home_pos = Vector2(world["start"][0], world["start"][1])
	_build_ground()
	world_root = Node2D.new()
	world_root.scale = Vector2(1, FLAT)
	add_child(world_root)
	entities = Node2D.new()
	entities.y_sort_enabled = true
	world_root.add_child(entities)
	_build_decor()
	_build_sites()
	_build_armies()
	_build_enemies()
	_build_caravan()
	_build_fog()
	canvas_mod = CanvasModulate.new()
	add_child(canvas_mod)
	camera = Camera2D.new()
	camera.zoom = Vector2.ONE * ZOOMS[zoom_i]
	camera.position_smoothing_enabled = true
	camera.position_smoothing_speed = 6.0
	camera.limit_left = 0
	camera.limit_top = 0
	camera.limit_right = WorldGen.W * WorldGen.TILE
	camera.limit_bottom = int(WorldGen.H * WorldGen.TILE * FLAT)
	world_root.add_child(camera)
	atmos = Atmosphere.new()
	add_child(atmos)
	atmos.build(self)
	pathing = Pathing.new()
	pathing.build(world)
	_build_hud()
	if not groups.has(int(e.get("sel", -1))):
		e["sel"] = groups.keys()[0] if not groups.is_empty() else -1
	_select(int(e["sel"]))
	camera.position = groups[selected].position if groups.has(selected) else home_pos
	camera.reset_smoothing()
	last_day = Game.expedition_day()
	weather = Game.weather_for_day(last_day)
	atmos.set_weather(weather)
	_update_daylight()
	Game.saved.connect(_on_saved)
	if float(e["time"]) <= 21.0:
		var g: Dictionary = e.get("goal", {})
		_toast("%s expedition · %s\nGoal: %s" % [Data.world["seasons"][e.get("season", "spring")]["name"], Data.world["weather"][weather]["name"], g.get("text", "")], 5.0)
		if e.get("tavern", false):
			_rumour("The tavern keeper whispered of")
	_update_tutorial()
	# On a first run with full effects, measure the frame rate and fall back to Low effects if the device struggles.
	fx_probe = lights_on and not bool(Game.p["settings"].get("fx_checked", false))


func _probe_fx(delta: float) -> void:
	fx_t += delta
	fx_frames += 1
	if fx_t < 6.0:
		return
	fx_probe = false
	Game.p["settings"]["fx_checked"] = true
	var fps := fx_frames / fx_t
	if fps < 24.0:
		Game.p["settings"]["low_fx"] = true
		_apply_low_fx()
		_toast("This device runs slowly with full lighting, so Low effects is on (Menu to change).", 4.0)
	Game.save()


## Switch to Low effects on the spot (no reload): drop the dynamic lights, shafts and the colour grade.
func _apply_low_fx() -> void:
	lights_on = false
	for n in find_children("*", "PointLight2D", true, false):
		n.queue_free()
	for n in find_children("*", "Sprite2D", true, false):
		if n.has_meta("shaft"):
			n.visible = false
	for g in groups.values():
		g.light = null
	for id in sites:
		sites[id]["light"] = null
	atmos.set_post(false)


# ------------------------------------------------------------------ building
func _build_ground() -> void:
	var ts := TileSet.new()
	# Foreshortened 16x12 tiles: the ground seen at a flatter angle, pixel-exact (no fractional scaling).
	var th := int(WorldGen.TILE * FLAT)
	ts.tile_size = Vector2i(16, th)
	var src := TileSetAtlasSource.new()
	src.texture = UIKit.tex("res://assets/gen/tiles_flat.png")
	src.texture_region_size = Vector2i(16, th)
	var rows := src.texture.get_height() / th
	for row in rows:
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
			ground.set_cell(Vector2i(x, y), 0, Vector2i(v, mini(tiles[y * WorldGen.W + x], rows - 1)))


func _sprite(path: String, pos: Vector2, hframes: int = 1, shadow: bool = true) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = UIKit.lit_tex(path) if hframes == 1 else UIKit.tex(path)
	s.hframes = hframes
	var h := UIKit.tex(path).get_height()
	s.offset = Vector2(0, -h / 2.0)
	s.position = pos
	upright(s)
	if shadow:
		_contact_shadow(s, UIKit.tex(path).get_width() / float(hframes))
	entities.add_child(s)
	return s


## Things that stand (soldiers, trees, buildings) cancel the ground's squash so they stay upright.
func upright(n: Node2D) -> void:
	n.scale = Vector2(1, 1.0 / FLAT)


## A soft shadow lying flat on the ground under an upright thing.
func _contact_shadow(parent: Node2D, w: float) -> void:
	var sh := Sprite2D.new()
	sh.texture = UIKit.tex("res://assets/gen/fx/shadow.png")
	var k := w * 0.85 / 24.0
	sh.scale = Vector2(k, k * FLAT)
	sh.position = Vector2(0, -1)
	sh.show_behind_parent = true
	parent.add_child(sh)


func _light(parent: Node2D, col: Color, scale_: float, energy: float, offset := Vector2(0, -6)) -> PointLight2D:
	if not lights_on:
		return null
	var l := PointLight2D.new()
	l.texture = UIKit.light_texture()
	l.texture_scale = scale_
	l.color = col
	l.energy = energy
	l.height = 30.0
	l.position = offset
	l.scale = Vector2(1, FLAT)  # light pools lie flat on the ground
	l.set_meta("base", energy)
	parent.add_child(l)
	return l


## A soft additive light shaft over a fire: the REPLACED-style glow in the haze.
func _shaft(parent: Node2D, col: Color) -> void:
	if not lights_on:
		return
	var s := Sprite2D.new()
	s.texture = UIKit.tex("res://assets/gen/fx/light_shaft.png")
	s.offset = Vector2(0, -48)
	s.position = Vector2(0, 2)
	s.modulate = col
	var m := CanvasItemMaterial.new()
	m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	s.material = m
	s.z_index = 5
	s.set_meta("shaft", true)
	parent.add_child(s)


func _add_fire(pos: Vector2, big: bool) -> Sprite2D:
	var f := _sprite("res://assets/gen/props/%s.png" % ("bigfire" if big else "campfire"), pos, 2)
	fire_nodes.append(f)
	_light(f, Color(1.0, 0.62, 0.32), 2.8 if big else 2.1, 1.2)
	_shaft(f, Color(1, 0.7, 0.4, 0.5))
	fires.append(pos)
	return f


func _build_decor() -> void:
	for d in world["decor"]:
		var s := _sprite("res://assets/gen/props/%s.png" % d[0], Vector2(d[1], d[2]), 1, not (d[0] in ["reeds", "bones", "shell"]))
		if (int(d[1]) + int(d[2])) % 2 == 0:
			s.flip_h = true
	_sprite("res://assets/gen/props/signpost.png", home_pos + Vector2(-26, 4))
	_add_fire(home_pos + Vector2(0, -8), true)
	for c in e.get("camps", []):
		_sprite("res://assets/gen/props/made_camp.png", Vector2(c[0], c[1]) + Vector2(-12, -4))
		_add_fire(Vector2(c[0], c[1]), false)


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
			"cursed":
				if taken.has(id): continue
				node = _sprite("res://assets/gen/props/cursed_cache.png", pos)
				light = _light(node, Color(0.9, 0.2, 0.35), 0.7, 0.8)
			"ruin":
				node = _sprite("res://assets/gen/props/ruin.png", pos)
				if not taken.has(id):
					var gp := Sprite2D.new()
					gp.texture = UIKit.tex("res://assets/gen/props/ground_pack.png")
					gp.position = Vector2(0, -4)
					node.add_child(gp)
					light = _light(node, Color(1.0, 0.9, 0.6), 0.6, 0.6)
			"camp", "lair":
				var art := "enemy_tent"
				if s["fac"] == "crown":
					art = "shrine"
				elif s["kind"] == "lair":
					art = "lair"
				elif s.has("warlord"):
					art = "warlord_tent"
				node = _sprite("res://assets/gen/props/%s.png" % art, pos)
				light = _light(node, Color(1.0, 0.5, 0.3) if s["fac"] != "crown" else Color(0.8, 0.5, 1.0), 1.4, 0.9)
			"fire":
				node = _add_fire(pos, false)
			"bush":
				var used := int(taken.get("bush:" + id, -1)) == today
				node = _sprite("res://assets/gen/props/%s.png" % ("bush_empty" if used else "bush"), pos)
			"well":
				node = _sprite("res://assets/gen/props/well.png", pos)
			"fort":
				node = _sprite("res://assets/gen/props/fort.png", pos)
				light = _light(node, Color(1.0, 0.7, 0.4), 1.8, 0.9, Vector2(0, -14))
				fires.append(pos)
			"blessing":
				node = _sprite("res://assets/gen/props/bless_shrine.png", pos)
				light = _light(node, Color(1.0, 0.95, 0.7), 1.0, 0.8, Vector2(0, -18))
			"scrap":
				if taken.has(id): continue
				node = _sprite("res://assets/gen/props/map_scrap.png", pos)
			"lone":
				if taken.has(id): continue
				node = _sprite("res://assets/gen/props/lone_leader.png", pos)
				light = _light(node, Color(1.0, 0.85, 0.4), 0.9, 1.0, Vector2(0, -12))
			"clue":
				if taken.has(id): continue
				node = _sprite("res://assets/gen/props/clue.png", pos)
				light = _light(node, Color(1.0, 0.9, 0.5), 0.6, 0.8)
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
	for id in e.get("orders", {}):
		if groups.has(int(id)):
			_order_home(int(id), false)


func _add_group(a: Dictionary, pos: Vector2) -> UnitGroup:
	var g: UnitGroup = UnitGroup.new().setup(a, true)
	g.position = pos
	upright(g)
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
		if (s["kind"] == "camp" or s["kind"] == "lair") and not defeated.has(s["id"]):
			_add_enemy(s["id"], "guard", s["guard"], Vector2(s["pos"][0] + 18, s["pos"][1] + 10), s["id"])
	if not defeated.has("patrol"):
		var c := Vector2(WorldGen.W, WorldGen.H) * WorldGen.TILE / 2.0
		var en := _add_enemy("patrol", "patrol", world["patrol"]["army"], c + Vector2(world["patrol"]["radius"], 0), "")
		en["center"] = c
		en["radius"] = float(world["patrol"]["radius"])
	if not e.get("deserters", []).is_empty() and not defeated.has("deserters"):
		var mid := home_pos.lerp(Vector2(WorldGen.W, WorldGen.H) * WorldGen.TILE / 2.0, 0.35)
		for k in 30:
			if WorldGen.walkable(world, mid):
				break
			mid += Vector2(rng.randf_range(-40, 40), rng.randf_range(-40, 40))
		var army := WorldGen.deserter_army(e["deserters"])
		var en2 := _add_enemy("deserters", "deserters", {"f": "marsh", "tier": "field", "seed": 1, "cap": 14}, mid, "", 0, army)
		en2["home"] = mid


func _add_enemy(id: String, kind: String, def: Dictionary, pos: Vector2, site_id: String, packs: int = 0, army_override: Dictionary = {}) -> Dictionary:
	var army := army_override if not army_override.is_empty() else WorldGen.enemy_army(Data, def, packs)
	if kind == "rival":
		army["faction"] = def["f"]
	var g: UnitGroup = UnitGroup.new().setup(army, false)
	if kind == "rival":
		g.banner_col = Color(0.6, 0.3, 0.8)
	elif kind == "deserters":
		g.banner_col = Color(0.35, 0.35, 0.35)
	elif army.get("boss", "") != "":
		g.banner_col = Color(0.1, 0.05, 0.05)
	g.position = pos
	upright(g)
	entities.add_child(g)
	var en := {"id": id, "kind": kind, "def": def, "army": army, "node": g, "home": pos, "target": pos, "cool": 0.0,
		"wander": 0.0, "site": site_id, "packs": packs, "last": pos, "trail": 0.0, "vel": Vector2.ZERO, "ang": 0.0}
	enemies.append(en)
	return en


func _build_caravan() -> void:
	caravan_node = Node2D.new()
	var wagon := Sprite2D.new()
	wagon.texture = UIKit.lit_tex("res://assets/gen/props/caravan.png")
	wagon.offset = Vector2(0, -12)
	caravan_node.add_child(wagon)
	var trader := Sprite2D.new()
	trader.texture = UIKit.tex("res://assets/gen/people/trader.png")
	trader.hframes = 2
	trader.offset = Vector2(0, -8)
	trader.position = Vector2(20, 2)
	caravan_node.add_child(trader)
	_light(caravan_node, Color(1.0, 0.8, 0.5), 1.0, 0.7, Vector2(-6, -12))
	var p: Array = e.get("caravan_pos", world["caravan"])
	caravan_node.position = Vector2(p[0], p[1])
	upright(caravan_node)
	_contact_shadow(caravan_node, 34.0)
	caravan_target = caravan_node.position
	entities.add_child(caravan_node)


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
	world_root.add_child(fog_sprite)
	_reveal(home_pos, 12 if e.get("watchtower", false) else 8)
	if float(e["time"]) <= 21.0 and not world["sites"].is_empty():
		var first: Dictionary = world["sites"][0]
		_reveal(Vector2(first["pos"][0], first["pos"][1]), 3)
	# Scouts (and legendary elders) at home reveal buried packs on this map.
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


## The Crown Wastes' fog shifts back in every dusk, away from your armies.
func _regrow_crown_fog() -> void:
	for y in WorldGen.H:
		for x in WorldGen.W:
			if world["region"][y * WorldGen.W + x] != 4:
				continue
			var p := Vector2(x * WorldGen.TILE + 8, y * WorldGen.TILE + 8)
			var near := false
			for g in groups.values():
				if g.position.distance_to(p) < 120.0:
					near = true
					break
			if not near:
				fog_img.set_pixel(x, y, Color(0, 0, 0, 1))
	fog_tex.update(fog_img)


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
	pointers = Pointers.new()
	pointers.camera = camera
	pointers.world = world_root
	root.add_child(pointers)
	army_bar = HBoxContainer.new()
	army_bar.position = Vector2(10, 10)
	army_bar.add_theme_constant_override("separation", 8)
	root.add_child(army_bar)
	var tr := VBoxContainer.new()
	tr.alignment = BoxContainer.ALIGNMENT_BEGIN
	tr.add_theme_constant_override("separation", 6)
	root.add_child(tr)
	_anchor(tr, Vector2(1, 0), Vector2(-520, 8), Vector2(510, 300))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_END
	row.add_theme_constant_override("separation", 8)
	tr.add_child(row)
	save_icon = UIKit.tex_rect(UIKit.icon("disk"), 2.0)
	save_icon.modulate.a = 0.0
	save_icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(save_icon)
	var dp := PanelContainer.new()
	var dh := HBoxContainer.new()
	dp.add_child(dh)
	day_icon = UIKit.tex_rect(UIKit.icon("sun"), 2.5)
	day_icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	dh.add_child(day_icon)
	wx_icon = UIKit.tex_rect(UIKit.icon("sun"), 2.5)
	wx_icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	dh.add_child(wx_icon)
	day_label = UIKit.label("Day 1", 18)
	dh.add_child(day_label)
	row.add_child(dp)
	satchel_btn = UIKit.button("Packs 0/3", _open_satchel, 17, Vector2(120, 50))
	satchel_btn.icon = UIKit.icon("pack")
	row.add_child(satchel_btn)
	row.add_child(UIKit.button("Menu", _open_menu, 17, Vector2(76, 50)))
	var mrow := HBoxContainer.new()
	mrow.alignment = BoxContainer.ALIGNMENT_END
	tr.add_child(mrow)
	goal_label = UIKit.label("", 14, UIKit.DIM, HORIZONTAL_ALIGNMENT_RIGHT)
	goal_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	goal_label.custom_minimum_size = Vector2(240, 0)
	goal_label.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	mrow.add_child(goal_label)
	minimap = Minimap.new()
	minimap.custom_minimum_size = Vector2(150, 150)
	minimap.build(world)
	minimap.tapped.connect(_open_map)
	mrow.add_child(minimap)
	joystick = Joystick.new()
	root.add_child(joystick)
	_anchor(joystick, Vector2(0, 1), Vector2(16, -16 - joystick.size.y), joystick.size)
	action_btn = UIKit.button("", _on_action, 24, Vector2(270, 86))
	root.add_child(action_btn)
	_anchor(action_btn, Vector2(1, 1), Vector2(-290, -116), Vector2(270, 86))
	action_btn.visible = false
	toast = UIKit.label("", 22, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	toast.add_theme_constant_override("outline_size", 8)
	toast.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	toast.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(toast)
	toast.anchor_right = 1.0
	toast.offset_left = 220
	toast.offset_right = -440
	toast.offset_top = 120
	toast.offset_bottom = 200
	hint = UIKit.label("Stick or tap to move · Pinch or double-tap to zoom · Tap an army card to switch", 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(hint)
	hint.anchor_top = 1.0
	hint.anchor_bottom = 1.0
	hint.anchor_right = 1.0
	hint.offset_top = -28
	hint.offset_bottom = -6
	tut_panel = PanelContainer.new()
	tut_panel.add_theme_stylebox_override("panel", UIKit.box(Color(0.12, 0.1, 0.06, 0.95), UIKit.GOLD, 2, 6, 10))
	var th := HBoxContainer.new()
	th.add_theme_constant_override("separation", 10)
	tut_panel.add_child(th)
	tut_label = UIKit.label("", 18, UIKit.INK)
	tut_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tut_label.custom_minimum_size = Vector2(460, 0)
	th.add_child(tut_label)
	th.add_child(UIKit.button("Skip tutorial", _skip_tutorial, 15, Vector2(130, 44)))
	root.add_child(tut_panel)
	_anchor(tut_panel, Vector2(0.5, 1), Vector2(-320, -200), Vector2(640, 70))
	overlay = CanvasLayer.new()
	overlay.layer = 10
	add_child(overlay)
	_refresh_hud()
	minimap.refresh(fog_img)


func _anchor(c: Control, anchor: Vector2, offset: Vector2, size_: Vector2) -> void:
	c.anchor_left = anchor.x
	c.anchor_right = anchor.x
	c.anchor_top = anchor.y
	c.anchor_bottom = anchor.y
	c.offset_left = offset.x
	c.offset_top = offset.y
	c.offset_right = offset.x + size_.x
	c.offset_bottom = offset.y + size_.y


func _on_saved() -> void:
	if save_icon == null:
		return
	save_icon.modulate.a = 1.0
	create_tween().tween_property(save_icon, "modulate:a", 0.0, 1.2).set_delay(0.4)


func _known_pack_sites() -> Array:
	var out: Array = []
	var night := is_night()
	for id in sites:
		var s: Dictionary = sites[id]["site"]
		if not (s["kind"] in ["cache", "cursed", "scrap", "lone", "clue"] or (s["kind"] == "night" and night) or (s["kind"] == "ruin" and not e["taken"].has(id))):
			continue
		var p := Vector2(s["pos"][0], s["pos"][1])
		if _fogged(p) and not e["rumours"].has(id):
			continue
		out.append(s)
	return out


func _update_pointers() -> void:
	var t: Array = [{"pos": home_pos, "col": Color(1, 0.8, 0.45), "text": "HOME"}]
	for s in _known_pack_sites():
		var kind: String = s["kind"]
		var col := UIKit.GOLD
		var txt := "PACK"
		match kind:
			"night": col = Color(0.6, 0.8, 1.0)
			"cursed": col = Color(0.9, 0.3, 0.45); txt = "CURSED"
			"scrap": col = Color(0.85, 0.75, 0.55); txt = "MAP"
			"lone": col = Color(1, 0.9, 0.5); txt = "LEADER"
			"clue": col = Color(1, 0.95, 0.6); txt = "CLUE"
		if e["rumours"].has(s["id"]):
			txt = "RUMOUR"
		t.append({"pos": Vector2(s["pos"][0], s["pos"][1]), "col": col, "text": txt})
	for gid in groups:
		if gid != selected:
			var g: UnitGroup = groups[gid]
			var col := UIKit.army_color(g.army).lightened(0.3)
			if g.alert > 0.0:
				col = UIKit.RED
			t.append({"pos": g.position, "col": col, "text": String(g.army["name"]).trim_prefix("The ")})
	pointers.targets = t


func _update_minimap_pins() -> void:
	var pins: Array = [{"pos": home_pos, "col": Color(1, 0.8, 0.45), "r": 4.0}]
	for s in _known_pack_sites():
		pins.append({"pos": Vector2(s["pos"][0], s["pos"][1]), "col": UIKit.GOLD if s["kind"] != "night" else Color(0.6, 0.8, 1.0), "r": 2.5})
	for en in enemies:
		var g: UnitGroup = en["node"]
		if g.visible and en["kind"] in ["guard", "patrol"]:
			pins.append({"pos": g.position, "col": Color(0.85, 0.2, 0.2), "r": 2.5})
	if not _fogged(caravan_node.position):
		pins.append({"pos": caravan_node.position, "col": Color(0.9, 0.7, 0.3), "r": 3.0})
	for gid in groups:
		pins.append({"pos": groups[gid].position, "col": UIKit.army_color(groups[gid].army).lightened(0.2), "r": 4.0 if gid == selected else 3.0})
	minimap.pins = pins
	minimap.queue_redraw()


func _refresh_hud() -> void:
	UIKit.clear(army_bar)
	var lone_ready: bool = not e.get("lone", []).is_empty()
	for a in Game.field_armies():
		var id := int(a["id"])
		var pc := PanelContainer.new()
		var on := id == selected
		pc.add_theme_stylebox_override("panel", UIKit.box(Color(0.12, 0.09, 0.1, 0.92), UIKit.GOLD if on else UIKit.EDGE, 3 if on else 2, 6, 6))
		pc.custom_minimum_size = Vector2(186, 0)
		pc.mouse_filter = Control.MOUSE_FILTER_STOP
		pc.gui_input.connect(_on_army_card.bind(id))
		var v := VBoxContainer.new()
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_theme_constant_override("separation", 0)
		pc.add_child(v)
		var lead := PackRules.leader_of(a)
		var acting := PackRules.acting_leader_of(a)
		var prefix := "Led · " if not lead.is_empty() else ("Acting · " if not acting.is_empty() else "")
		var nm := UIKit.label(prefix + String(a["name"]).trim_prefix("The "), 15, UIKit.army_color(a).lightened(0.3))
		nm.mouse_filter = Control.MOUSE_FILTER_IGNORE
		nm.clip_text = true
		nm.custom_minimum_size = Vector2(174, 0)
		v.add_child(nm)
		var row := HBoxContainer.new()
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(UIKit.icon_text("sword", str(a["cards"].size()), 15))
		row.add_child(UIKit.icon_text("ration", str(a["rations"]), 15, UIKit.RED if int(a["rations"]) <= 2 else UIKit.INK))
		var mor := int(a.get("morale", 60))
		row.add_child(UIKit.icon_text("morale", str(mor), 15, UIKit.RED if mor < 30 else (UIKit.GREEN if mor >= 70 else UIKit.INK)))
		if int(a.get("armor", 0)) > 0:
			row.add_child(UIKit.icon_text("armor", str(a["armor"]), 15))
		v.add_child(row)
		var tl := UIKit.label(Data.world["traits"].get(a.get("trait", ""), {}).get("name", "") + (" · Blessed" if a.get("blessed", false) else ""), 12, UIKit.DIM)
		tl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(tl)
		var brow := HBoxContainer.new()
		brow.add_theme_constant_override("separation", 4)
		if orders.has(id):
			brow.add_child(UIKit.button("Homebound", _cancel_order.bind(id), 14, Vector2(0, 44)))
		elif id == selected:
			var fb := UIKit.button("Leading", func(): pass, 14, Vector2(0, 44))
			fb.disabled = true
			brow.add_child(fb)
		else:
			brow.add_child(UIKit.button("Following" if a.get("follow", false) else "Holding", _toggle_follow.bind(id), 14, Vector2(0, 44)))
		if not orders.has(id):
			brow.add_child(UIKit.button("Home", _order_home.bind(id, true), 14, Vector2(0, 44)))
		v.add_child(brow)
		if lone_ready and lead.is_empty():
			v.add_child(UIKit.button("Appoint leader", _appoint.bind(id), 14, Vector2(0, 44)))
		army_bar.add_child(pc)
	satchel_btn.text = "Packs %d/%d" % [e["satchel"].size(), int(cfg["satchel"])]
	var g: Dictionary = e.get("goal", {})
	goal_label.text = ("Goal ✓ " if Game.goal_done() else "Goal: ") + String(g.get("text", "")) + "\nDanger %d · %s" % [_danger(), Data.world["seasons"][e.get("season", "spring")]["name"]]
	goal_label.add_theme_color_override("font_color", UIKit.GREEN if Game.goal_done() else UIKit.DIM)


func _on_army_card(ev: InputEvent, id: int) -> void:
	if ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
		_select(id)


func _toggle_follow(id: int) -> void:
	var a := Game.find_field_army(id)
	a["follow"] = not a.get("follow", false)
	_refresh_hud()


func _appoint(id: int) -> void:
	if Game.appoint_lone_leader(id):
		groups[id].army = Game.find_field_army(id)
		groups[id].rebuild()
		groups[id].cheer()
		UIKit.sfx("holo")
		_toast("%s now has a leader. It will play 2 cards a round." % groups[id].army["name"])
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


func _toast(text: String, secs: float = 2.8) -> void:
	toast.text = text
	toast.modulate.a = 1.0
	var tw := create_tween()
	tw.tween_interval(secs)
	tw.tween_property(toast, "modulate:a", 0.0, 0.6)


# ------------------------------------------------------------------ tutorial
func _update_tutorial() -> void:
	var step := int(Game.p.get("tutorial", 0))
	var steps: Array = Data.world["tutorial"]
	if step >= steps.size():
		tut_panel.visible = false
		return
	tut_panel.visible = true
	tut_label.text = "Tutorial %d/%d · %s" % [step + 1, steps.size(), steps[step]]


func _tutorial(step: int) -> void:
	if int(Game.p.get("tutorial", 0)) == step:
		Game.p["tutorial"] = step + 1
		Game.save()
		UIKit.sfx("chime", -6.0)
		_update_tutorial()


func _skip_tutorial() -> void:
	Game.p["tutorial"] = 99
	Game.save()
	_update_tutorial()


# ------------------------------------------------------------------ input
func _input(ev: InputEvent) -> void:
	if paused:
		return
	var stick := joystick.finger if joystick else -1
	if ev is InputEventScreenTouch:
		# While a thumb holds the stick, the browser only turns that first finger into mouse events,
		# so a second finger's taps on the action button and army cards are handled here.
		if ev.pressed and stick >= 0 and ev.index != stick:
			if action_btn.visible and action_btn.get_global_rect().has_point(ev.position):
				_on_action()
				get_viewport().set_input_as_handled()
				return
			for card in army_bar.get_children():
				if card is Control and card.get_global_rect().has_point(ev.position):
					var i := card.get_index()
					var arms := Game.field_armies()
					if i < arms.size():
						_select(int(arms[i]["id"]))
					get_viewport().set_input_as_handled()
					return
		if ev.index == stick:
			return
		if ev.pressed:
			touches[ev.index] = ev.position
		else:
			touches.erase(ev.index)
		pinch_d = 0.0
	elif ev is InputEventScreenDrag and ev.index != stick and touches.size() >= 2:
		# Pinch zoom with two fingers (never counting the one on the stick).
		touches[ev.index] = ev.position
		var pts: Array = touches.values()
		var d: float = pts[0].distance_to(pts[1])
		if pinch_d > 0.0:
			var z := clampf(camera.zoom.x * (d / pinch_d), ZOOMS[0], ZOOMS[ZOOMS.size() - 1])
			camera.zoom = Vector2(z, z)
		pinch_d = d
	elif ev is InputEventMagnifyGesture:
		var z := clampf(camera.zoom.x * ev.factor, ZOOMS[0], ZOOMS[ZOOMS.size() - 1])
		camera.zoom = Vector2(z, z)


func _unhandled_input(ev: InputEvent) -> void:
	if paused or busy_dig > 0.0:
		return
	if ev is InputEventMouseButton and ev.pressed:
		if ev.button_index == MOUSE_BUTTON_WHEEL_UP or ev.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			var z := clampf(camera.zoom.x * (1.1 if ev.button_index == MOUSE_BUTTON_WHEEL_UP else 0.9), ZOOMS[0], ZOOMS[ZOOMS.size() - 1])
			camera.zoom = Vector2(z, z)
			return
		if ev.button_index != MOUSE_BUTTON_LEFT or touches.size() >= 2:
			return
		var now := Time.get_ticks_msec() / 1000.0
		if ev.double_click or now - last_tap < 0.3:
			zoom_i = (zoom_i + 1) % ZOOMS.size()
			create_tween().tween_property(camera, "zoom", Vector2.ONE * ZOOMS[zoom_i], 0.25)
			last_tap = 0.0
			return
		last_tap = now
		var wp := world_root.get_local_mouse_position()
		for gid in groups:
			if groups[gid].position.distance_to(wp) < 18.0:
				_select(gid)
				return
		move_target = wp
		orders.erase(selected)
		e["orders"].erase(str(selected))


# ------------------------------------------------------------------ time, weather, danger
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


func _danger() -> int:
	return (Game.expedition_day() - 1) / int(Data.world["danger"]["atk_every_days"])


func _season_tint() -> Color:
	var t: Array = Data.world["seasons"][e.get("season", "spring")]["tint"]
	return Color(t[0], t[1], t[2])


func _update_daylight() -> void:
	var dk := _darkness()
	var day_col := Color(1.0, 0.98, 0.95)
	var dusk_col := Color(0.85, 0.55, 0.5)
	var night_col := Color(0.16, 0.18, 0.34)
	var c := day_col.lerp(dusk_col, clampf(dk / 0.45, 0.0, 1.0)) if dk < 0.45 else dusk_col.lerp(night_col, clampf((dk - 0.45) / 0.4, 0.0, 1.0))
	if weather in ["rain", "fog", "snow"]:
		c = c.lerp(Color(0.7, 0.74, 0.82), 0.25)
	if not lights_on:
		c = c.lerp(Color(1, 1, 1), 0.35)
	canvas_mod.color = c * _season_tint()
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
			elif ch.has_meta("shaft"):
				ch.modulate.a = 0.15 + dk * 0.45
	day_label.text = "Day %d · %s" % [Game.expedition_day(), "Night" if night else ("Dusk" if dk > 0.2 else Data.world["weather"][weather]["name"])]
	day_icon.texture = UIKit.icon("moon" if night else "sun")
	wx_icon.texture = UIKit.icon(weather if weather != "clear" else ("moon" if night else "sun"))
	wx_icon.visible = weather != "clear"


func _night_events() -> void:
	var day := Game.expedition_day()
	if day != last_day:
		last_day = day
		weather = Game.weather_for_day(day)
		atmos.set_weather(weather)
		e["nights"] = int(e.get("nights", 0)) + 1
		var msgs := Game.dawn_desertion(rng)
		for gid in groups:
			groups[gid].army = Game.find_field_army(gid)
			groups[gid].rebuild()
		var txt := "Dawn of day %d · %s" % [day, Data.world["weather"][weather]["name"]]
		if not msgs.is_empty():
			txt += "\n" + "\n".join(msgs)
			UIKit.sfx("defeat", -10.0)
		_toast(txt, 4.0)
		if e.get("tavern", false) or rng.randf() < 0.4:
			_rumour("A traveller speaks of")
		_refresh_hud()
	var idx := int(float(e["time"]) / float(cfg["day_length"]))
	if is_night() and night_index != idx:
		night_index = idx
		UIKit.sfx("horn", -6.0)
		for a in Game.field_armies():
			Game.add_morale(a, int(Data.world["morale"]["nightfall"]))
		_toast("Night falls. Moonlit packs glow — and worse things wander.", 3.5)
		_regrow_crown_fog()
		var dcfg: Dictionary = Data.world["danger"]
		var count := mini(int(dcfg["night_spawn_base"]) + int(dcfg["night_spawn_per_day"]) * (day - 1), int(dcfg["max_night_spawn"]))
		for k in count:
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
		_refresh_hud()
	elif not is_night() and night_index == idx:
		for en in enemies.duplicate():
			if en["kind"] == "night":
				en["node"].queue_free()
				enemies.erase(en)
		night_index = -2


## Points the player at an unclaimed pack: a rumour reveals the spot and pins it.
func _rumour(prefix: String) -> void:
	var cands: Array = []
	for id in sites:
		var s: Dictionary = sites[id]["site"]
		if s["kind"] in ["cache", "night", "ruin", "cursed"] and not e["taken"].has(id) and not e["rumours"].has(id):
			if _fogged(Vector2(s["pos"][0], s["pos"][1])):
				cands.append(s)
	if cands.is_empty():
		return
	var s: Dictionary = cands[rng.randi() % cands.size()]
	e["rumours"].append(s["id"])
	var p := Vector2(s["pos"][0], s["pos"][1])
	_reveal(p, 3)
	var from: Vector2 = groups[selected].position if groups.has(selected) else home_pos
	var dirs := ["east", "south-east", "south", "south-west", "west", "north-west", "north", "north-east"]
	var dir: String = dirs[posmod(int(round((p - from).angle() / (PI / 4.0))), 8)]
	var tier: String = Data.tier(s.get("tier", "field")).get("name", "pack")
	if s["kind"] == "night":
		tier = "Moonlit Pack (only at night)"
	_toast("%s a %s to the %s, in the %s." % [prefix, tier, dir, Data.faction(s["fac"]).get("name", "wilds")], 4.0)
	UIKit.sfx("chime", -6.0)


# ------------------------------------------------------------------ loop
func _process(delta: float) -> void:
	anim_t += delta
	if fx_probe:
		_probe_fx(delta)
	var fr := int(anim_t * 4.0) % 2
	for f in fire_nodes:
		f.frame = fr
	for id in sites:
		var k: String = sites[id]["site"]["kind"]
		if k == "cache" or k == "night":
			sites[id]["node"].frame = int(anim_t * 2.0 + id.hash() % 7) % 2
	if caravan_node:
		caravan_node.get_child(1).frame = int(anim_t * 2.0) % 2
	if paused:
		return
	e["time"] = float(e["time"]) + delta
	_update_daylight()
	_night_events()
	atmos.update(camera.get_screen_center_position(), camera.zoom.x, _darkness(), _season_tint(), delta)
	_audio()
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
	_move_caravan(delta)
	_footprints(delta)
	_rations(delta)
	if paused:
		return
	_update_action()
	_update_pointers()
	map_acc += delta
	if map_acc > 1.0:
		map_acc = 0.0
		minimap.refresh(fog_img)
		_update_minimap_pins()
	if groups.has(selected):
		camera.position = groups[selected].position
	save_acc += delta
	if save_acc >= SAVE_EVERY:
		save_acc = 0.0
		_save()


func _audio() -> void:
	var reg := last_region if last_region != "" else "marsh"
	Sound.music("music_night" if is_night() else "music_" + reg)
	var amb := ""
	if weather == "rain":
		amb = "loop_rain"
	elif weather in ["snow", "fog"] or reg == "crown":
		amb = "loop_wind"
	elif groups.has(selected) and _near_fire(groups[selected].position):
		amb = "loop_fire"
	Sound.ambient(amb)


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


func _army_speed(a: Dictionary) -> float:
	var sp := float(cfg["army_speed"]) * float(Data.world["weather"][weather]["speed"])
	if a.get("trait", "") == "swift":
		sp *= 1.2
	return sp


func _move_player(delta: float) -> void:
	var v := _input_vector()
	if v != Vector2.ZERO:
		move_target = null
		orders.erase(selected)
	for gid in groups.keys():
		if not groups.has(gid):
			continue
		var g: UnitGroup = groups[gid]
		var dir := Vector2.ZERO
		if orders.has(gid):
			var path: PackedVector2Array = orders[gid]
			while not path.is_empty() and g.position.distance_to(path[0]) < 6.0:
				path.remove_at(0)
			orders[gid] = path
			if path.is_empty() or g.position.distance_to(home_pos) < 30.0:
				orders.erase(gid)
				e["orders"].erase(str(gid))
				_arrive_home(gid)
				continue
			dir = (path[0] - g.position).normalized()
		elif gid == selected:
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
		var moved := _step(g, dir, _army_speed(g.army), delta)
		g.moving = moved
		if moved:
			g.set_facing(dir.x)
			var tile := Vector2i(int(g.position.x) / WorldGen.TILE, int(g.position.y) / WorldGen.TILE)
			if gid == selected:
				Sound.step(WorldGen.faction_at(world, g.position))
				tutorial_moved += dir.length() * delta
				if tutorial_moved > 1.0:
					_tutorial(0)
			if last_tile.get(gid, Vector2i(-1, -1)) != tile:
				var was_bridge := WorldGen.tile_at(world, (Vector2(last_tile.get(gid, tile)) * WorldGen.TILE)) == WorldGen.T_BRIDGE
				last_tile[gid] = tile
				_reveal(g.position, int(Data.world["weather"][weather]["view"]))
				if WorldGen.tile_at(world, g.position) == WorldGen.T_BRIDGE and not was_bridge:
					_bridge_roll(gid, tile)
				if not groups.has(gid):
					continue
				if gid == selected:
					var reg := WorldGen.faction_at(world, g.position)
					if reg != last_region:
						if last_region != "":
							_toast("Entering the %s" % Data.faction(reg).get("name", reg))
						last_region = reg
						atmos.set_region(reg)
		elif gid == selected and move_target != null and dir != Vector2.ZERO:
			move_target = null


## Old planks: each new crossing has a small chance to give way under the army.
func _bridge_roll(gid: int, tile: Vector2i) -> void:
	var key := "%d,%d" % [tile.x / 6, tile.y / 6]
	if bridge_rolls.has(key):
		return
	bridge_rolls[key] = true
	if rng.randf() >= float(cfg["bridge_collapse"]):
		return
	UIKit.sfx("splash")
	UIKit.buzz(80)
	var name: String = groups[gid].army["name"]
	var res := Game.lose_card(gid, "drowned when a bridge gave way", rng)
	_toast("The bridge gave way under %s! One soldier was swept away." % name, 3.5)
	_after_card_loss(gid, res)


func _after_card_loss(gid: int, res: String) -> void:
	if Game.find_field_army(gid).is_empty():
		_army_gone(gid)
	elif groups.has(gid):
		groups[gid].army = Game.find_field_army(gid)
		groups[gid].rebuild()
	if res == "lost":
		_lost()
	else:
		_refresh_hud()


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


func _hostile(en: Dictionary) -> bool:
	return en["kind"] != "caravan"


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
			"patrol":
				en["ang"] = float(en["ang"]) + delta * 0.03
				var tgt: Vector2 = en["center"] + Vector2.from_angle(en["ang"]) * float(en["radius"])
				if chase and best < 80.0 and en["cool"] <= 0.0:
					dir = (chase.position - g.position).normalized()
				else:
					dir = (tgt - g.position).normalized() * 0.7
			"rival":
				if chase and best < 50.0 and en["cool"] <= 0.0:
					dir = (chase.position - g.position).normalized()
				else:
					var tgt_id := _rival_target(en)
					if tgt_id != "":
						var tp := Vector2(sites[tgt_id]["site"]["pos"][0], sites[tgt_id]["site"]["pos"][1])
						if g.position.distance_to(tp) < 6.0:
							_rival_take(en, tgt_id)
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
		var before := g.position
		var moved := _step(g, dir, speed, delta)
		g.moving = moved
		en["vel"] = (g.position - before) / maxf(delta, 0.001)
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
		# Warn about threats closing on armies you aren't watching.
		if chase and chase.army["id"] != selected and best < 110.0 and dir != Vector2.ZERO:
			chase.alert = 1.0
			var aid := int(chase.army["id"])
			if float(alert_cool.get(aid, 0.0)) < anim_t:
				alert_cool[aid] = anim_t + 8.0
				_toast("%s is under threat!" % chase.army["name"], 2.0)
				UIKit.sfx("drum", -6.0)
				UIKit.buzz(60)
		if chase and best < CONTACT_R and en["cool"] <= 0.0:
			_start_battle(en, chase)
			return


func _footprints(delta: float) -> void:
	var life := float(Data.world["weather"][weather]["tracks"])
	for en in enemies:
		var g: UnitGroup = en["node"]
		if g.position.distance_to(en["last"]) > 22.0:
			en["last"] = g.position
			var fp := Sprite2D.new()
			fp.texture = UIKit.tex("res://assets/gen/props/footprints.png")
			fp.position = g.position + Vector2(rng.randf_range(-3, 3), 2)
			fp.rotation = (en["vel"] as Vector2).angle() if (en["vel"] as Vector2).length() > 1.0 else 0.0
			fp.z_index = -1
			fp.set_meta("t", life)
			world_root.add_child(fp)
			footprints.append(fp)
	var keep: Array = []
	for fp in footprints:
		var t := float(fp.get_meta("t")) - delta
		fp.set_meta("t", t)
		if t <= 0.0 or footprints.size() > 260:
			fp.queue_free()
		else:
			fp.modulate.a = clampf(t / 6.0, 0.0, 0.8)
			keep.append(fp)
	footprints = keep


func _move_caravan(delta: float) -> void:
	if caravan_node.position.distance_to(caravan_target) < 6.0:
		for attempt in 10:
			var p := caravan_node.position + Vector2(rng.randf_range(-160, 160), rng.randf_range(-160, 160))
			if WorldGen.walkable(world, p):
				caravan_target = p
				break
	_step(caravan_node, (caravan_target - caravan_node.position).normalized() * 0.5, 30.0, delta)
	caravan_node.visible = not _fogged(caravan_node.position)
	e["caravan_pos"] = [caravan_node.position.x, caravan_node.position.y]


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
			for s in world["sites"]:
				if s["id"] == en["site"] and s.has("warlord"):
					return String(s["warlord"])
			return "War-camp guard"
		"patrol":
			return "The Hollow King's patrol"
		"rival":
			return "Rival collector"
		"night":
			return "Night stalkers"
		"deserters":
			return "The Deserters"
	return "%s raiders" % Data.faction(en["def"]["f"]).get("name", "")


# ------------------------------------------------------------------ rations and morale
func _rations(delta: float) -> void:
	var drain := float(cfg["ration_drain_seconds"])
	var mult := float(Data.world["weather"][weather]["drain"]) * float(Data.world["seasons"][e.get("season", "spring")]["drain"])
	var dirty := false
	for a in Game.field_armies().duplicate():
		var id := int(a["id"])
		var am := mult * (2.0 if a.get("trait", "") == "greedy" else 1.0)
		drain_acc[id] = float(drain_acc.get(id, 0.0)) + delta * am
		if drain_acc[id] >= drain:
			drain_acc[id] = 0.0
			if int(a["rations"]) > 0:
				a["rations"] = int(a["rations"]) - 1
				dirty = true
				if int(a["rations"]) == 2:
					_toast("%s is running out of rations. Forage berry bushes or find a well!" % a["name"])
			else:
				Game.add_morale(a, int(Data.world["morale"]["starve_tick"]))
		if int(a["rations"]) <= 0:
			var starve := float(cfg["starve_seconds"]) * (2.0 if a.get("trait", "") == "hardy" else 1.0)
			starve_acc[id] = float(starve_acc.get(id, 0.0)) + delta
			if starve_acc[id] >= starve:
				starve_acc[id] = 0.0
				var res := Game.starve(id, rng)
				_toast("%s is starving — a soldier has died." % a["name"])
				UIKit.sfx("death", -6.0)
				_after_card_loss(id, res)
				if res == "lost":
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
	var today := Game.expedition_day()
	if pos.distance_to(home_pos) < 50.0:
		action_kind = "home"
		action_btn.text = "Send army home"
	elif caravan_node.visible and pos.distance_to(caravan_node.position) < 34.0:
		action_kind = "trade"
		action_btn.text = "Trade with caravan"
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
				"cursed":
					action_kind = "dig"; action_btn.text = "Dig cursed pack"
				"ruin":
					if e["taken"].has(id):
						continue
					action_kind = "dig"; action_btn.text = "Search ruin"
				"scrap":
					action_kind = "dig"; action_btn.text = "Pick up map scrap"
				"lone":
					action_kind = "dig"; action_btn.text = "Raise the lone banner"
				"clue":
					action_kind = "dig"; action_btn.text = "Examine the clue"
				"bush":
					if int(e["taken"].get("bush:" + id, -1)) == today:
						continue
					action_kind = "forage"; action_btn.text = "Forage (+%d)" % int(cfg["forage_rations"])
				"well":
					if int(e["taken"].get("well:" + id, -1)) == today:
						continue
					action_kind = "well"; action_btn.text = "Draw water (+%d)" % int(cfg["well_rations"])
				"blessing":
					if int(e["taken"].get("bless:" + id, -1)) == today:
						continue
					action_kind = "bless"; action_btn.text = "Pray at the shrine"
				"fire", "fort":
					if is_night():
						action_kind = "rest"; action_btn.text = "Rest until dawn"
					elif s["kind"] == "fort" and int(e["taken"].get("fort:" + id, -1)) != today:
						action_kind = "fort"; action_btn.text = "Rest in the fort"
					else:
						continue
				_:
					continue
			best = d
			action_ref = id
		var kits := int(e.get("camp_kits", 0))
		if action_kind == "" and not _near_fire(pos) and (kits > 0 or Game.find_field_army(selected).get("rations", 0) >= int(cfg["camp_cost"])):
			var safe := true
			for en in enemies:
				if (en["node"] as Node2D).position.distance_to(pos) < 110.0:
					safe = false
					break
			if safe and is_night():
				action_kind = "camp"
				action_btn.text = "Make camp (kit)" if kits > 0 else "Make camp (-%d)" % int(cfg["camp_cost"])
	action_btn.visible = action_kind != ""


func _on_action() -> void:
	if paused or busy_dig > 0.0:
		return
	var today := Game.expedition_day()
	var a := Game.find_field_army(selected)
	match action_kind:
		"dig":
			var k: String = sites[action_ref]["site"]["kind"]
			busy_dig = 0.4 if k in ["ruin", "scrap", "lone", "clue"] else 0.9
			dig_site = action_ref
			groups[selected].moving = false
			UIKit.sfx("dig")
		"forage":
			var n := int(cfg["forage_rations"]) * (2 if a.get("trait", "") == "greedy" else 1)
			a["rations"] = int(a["rations"]) + n
			e["taken"]["bush:" + action_ref] = today
			sites[action_ref]["node"].texture = UIKit.lit_tex("res://assets/gen/props/bush_empty.png")
			_toast("+%d rations for %s" % [n, a["name"]])
			UIKit.sfx("dig", -6.0)
			Game.save()
		"well":
			a["rations"] = int(a["rations"]) + int(cfg["well_rations"])
			e["taken"]["well:" + action_ref] = today
			_toast("Fresh water: +%d rations for %s" % [int(cfg["well_rations"]), a["name"]])
			UIKit.sfx("splash", -8.0)
			Game.save()
		"bless":
			var m := int(Data.world["morale"]["shrine"]) * (2 if a.get("trait", "") == "pious" else 1)
			Game.add_morale(a, m)
			a["blessed"] = true
			e["taken"]["bless:" + action_ref] = today
			_toast("%s is blessed: +%d morale and +1 ATK in its next battle." % [a["name"], m])
			UIKit.sfx("holo", -6.0)
			groups[selected].cheer()
			Game.save()
		"fort":
			e["taken"]["fort:" + action_ref] = today
			for x in Game.field_armies():
				if groups.has(int(x["id"])) and groups[int(x["id"])].position.distance_to(groups[selected].position) < 90.0:
					Game.add_morale(x, int(Data.world["morale"]["rest"]))
			_toast("Your armies rest behind the fort's walls (+morale).")
			Game.save()
		"rest":
			_rest_until_dawn()
		"camp":
			if int(e.get("camp_kits", 0)) > 0:
				e["camp_kits"] = int(e["camp_kits"]) - 1
			else:
				a["rations"] = int(a["rations"]) - int(cfg["camp_cost"])
			var pos: Vector2 = groups[selected].position + Vector2(18, 4)
			e["camps"].append([pos.x, pos.y])
			_sprite("res://assets/gen/props/made_camp.png", pos + Vector2(-12, -4))
			_add_fire(pos, false)
			_update_daylight()
			_toast("You make camp. The fire keeps enemies at bay.")
			UIKit.sfx("whoosh")
			Game.save()
		"trade":
			_open_caravan()
		"home":
			_confirm_home()
	_refresh_hud()


func _hasty() -> bool:
	for en in enemies:
		if groups.has(selected) and (en["node"] as Node2D).position.distance_to(groups[selected].position) < 120.0:
			return true
	return false


func _finish_dig() -> void:
	var id := dig_site
	if not sites.has(id):
		return
	var s: Dictionary = sites[id]["site"]
	var pos := Vector2(s["pos"][0], s["pos"][1])
	match s["kind"]:
		"scrap":
			_remove_site(id)
			Game.mark_taken(id)
			var far: Array = []
			for x in world["sites"]:
				if x["kind"] in ["cache", "night", "ruin"] and not e["taken"].has(x["id"]) and Vector2(x["pos"][0], x["pos"][1]).distance_to(pos) > 500.0:
					far.append(x)
			if not far.is_empty():
				var t: Dictionary = far[rng.randi() % far.size()]
				var tp := Vector2(t["pos"][0], t["pos"][1])
				_reveal(tp, 18)
				e["rumours"].append(t["id"])
				_toast("The map scrap shows a far valley — and a pack hidden in it.", 3.5)
			UIKit.sfx("flip")
			minimap.refresh(fog_img)
			return
		"lone":
			_remove_site(id)
			Game.mark_taken(id)
			var r := RandomNumberGenerator.new()
			r.seed = int(s.get("seed", 1))
			var pool: Array = []
			for rar in ["rare", "epic"]:
				pool.append_array(Data.types_for(s["fac"] if s["fac"] != "crown" else "marsh", rar))
			var tid: String = pool[r.randi() % pool.size()]
			e["lone"].append({"t": tid, "n": PackRules.card_name(r, Data, tid) + " the Lone"})
			Game.save()
			UIKit.sfx("holo")
			_toast("A lost commander joins your banner. Appoint them to a leaderless army (army card).", 4.0)
			_refresh_hud()
			return
		"clue":
			_remove_site(id)
			Game.mark_taken(id)
			var hid: String = s["hunt"]
			var step := Game.advance_hunt(hid)
			var steps: Array = Data.world["hunts"][hid]["steps"]
			_toast("Legend hunt: %s (%d/3).%s" % [steps[mini(step - 1, 2)], step, " Its lair will appear on your next expedition." if step == 2 else " Another clue waits in a future land."], 4.5)
			UIKit.sfx("chime")
			return
	var pack := WorldGen.pack_for_site(s, Game.take_uids(1))
	if s["fac"] == "crown":
		pack["f"] = "crown"
	# Winter makes frost packs richer; night digs are moon-dewed; hasty digs tear the wrapper.
	if e.get("season", "") == "winter" and s["fac"] == "frost" and pack["tier"] in ["field", "ruin"]:
		pack["tier"] = Data.world["tier_upgrade"][pack["tier"]]
	if s["kind"] == "night":
		pack["cond"] = "dew"
	elif _hasty():
		pack["cond"] = "torn"
	if Game.add_to_satchel(pack, id):
		_remove_site(id)
		e["rumours"].erase(id)
		var extra := ""
		if pack["cond"] == "torn":
			extra = " Dug in haste: the wrapper is torn."
		elif s["kind"] == "cursed":
			extra = " Its black seal feels cold."
		_toast("You found a %s! (%s)%s" % [Data.tier(pack["tier"]).get("name", "pack"), Data.faction(pack["f"]).get("name", ""), extra], 3.0)
		_pack_found_flourish(pos)
		UIKit.sfx("chime")
		UIKit.buzz(30)
		_tutorial(1)
	else:
		_toast("Your satchel is full. Open a pack to make room, or leave this one.", 3.5)
	_refresh_hud()


func _pack_found_flourish(pos: Vector2) -> void:
	var spr := Sprite2D.new()
	spr.texture = UIKit.tex("res://assets/gen/props/ground_pack.png")
	spr.position = pos + Vector2(0, -10)
	spr.z_index = 50
	upright(spr)
	world_root.add_child(spr)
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
		Game.add_morale(a, int(Data.world["morale"]["rest"]))
	for en in enemies.duplicate():
		if en["kind"] == "night":
			en["node"].queue_free()
			enemies.erase(en)
	night_index = -2
	_toast("Your armies rest by the fire until dawn (-3 rations, +morale).", 3.0)
	_save()
	_refresh_hud()


func _confirm_home() -> void:
	var a := Game.find_field_army(selected)
	_dialog("Send %s home?" % a["name"], "They walk back to the village and settle there, safe for good. They leave this expedition.",
		[["Send home", _send_home], ["Stay", func(): pass]])


func _send_home() -> void:
	_arrive_home(selected)


func _arrive_home(id: int) -> void:
	_save()
	var name: String = Game.find_field_army(id).get("name", "")
	var res := Game.return_home(id)
	if groups.has(id):
		groups[id].queue_free()
		groups.erase(id)
	UIKit.sfx("victory", -8.0)
	_tutorial(4)
	if res == "ended":
		ended.emit("home")
		return
	if selected == id:
		_select(groups.keys()[0])
	_toast("%s is safe. The village will welcome them." % name)
	_refresh_hud()


## A standing order: the army walks the shortest safe path home and settles there.
func _order_home(id: int, announce: bool = true) -> void:
	if not groups.has(id):
		return
	var path := pathing.path(groups[id].position, home_pos)
	if path.is_empty():
		_toast("No safe road home from here.")
		return
	orders[id] = path
	e["orders"][str(id)] = true
	if id == selected:
		move_target = null
	if announce:
		_toast("%s is marching home." % groups[id].army["name"])
	_refresh_hud()


func _cancel_order(id: int) -> void:
	orders.erase(id)
	e["orders"].erase(str(id))
	_refresh_hud()


# ------------------------------------------------------------------ satchel, packs and caravan
func _wrapper_rect(pk: Dictionary, sc: float) -> Control:
	var box := Control.new()
	var key: String = pk["f"]
	if pk.get("tier", "") in ["cursed", "warlord", "legend"]:
		key = pk["tier"]
	var base := UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/wrapper_%s.png" % key), sc)
	box.custom_minimum_size = base.size
	box.add_child(base)
	var cond: String = pk.get("cond", "fine")
	if cond != "fine":
		box.add_child(UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/cond_%s.png" % cond), sc))
	if Game.set_complete(pk["f"]):
		box.add_child(UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/gold_trim.png"), sc))
	return box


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
		row.add_child(_wrapper_rect(pk, 0.8))
		var info := VBoxContainer.new()
		info.add_child(UIKit.label(Data.tier(pk["tier"]).get("name", "Pack"), 22, UIKit.GOLD))
		var cond: String = pk.get("cond", "fine")
		var sub: String = Data.faction(wf).get("name", "")
		if cond != "fine":
			sub += " · " + String(Data.world["conditions"][cond]["name"])
		info.add_child(UIKit.label(sub, 17, Data.faction_color(wf).lightened(0.3)))
		if cond != "fine":
			info.add_child(UIKit.label(Data.world["conditions"][cond]["text"], 14, UIKit.DIM))
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(info)
		var b := UIKit.button("Open" if not full else "4 armies out", _open_pack.bind(int(pk["uid"]), panel), 20, Vector2(170, 56))
		b.disabled = full
		row.add_child(b)
		v.add_child(row)
	if full:
		v.add_child(UIKit.label("You can field 4 armies. Send one home to open more packs here.", 16, UIKit.DIM))
	v.add_child(UIKit.label("Packs carried home go to your storehouse. If every army falls, the satchel is lost.", 15, UIKit.DIM))


func _close_panel(panel: Control) -> void:
	if panel.has_meta("root"):
		panel.get_meta("root").queue_free()
	elif panel.get_parent():
		panel.get_parent().queue_free()
	paused = false


func _open_pack(uid: int, panel: Control) -> void:
	_close_panel(panel)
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
	pv.open(army, pk.get("f", army["faction"]), pk.get("tier", "field"), pk.get("cond", "fine"))
	pv.finished.connect(func():
		pv.queue_free()
		paused = false
		var g := _add_group(army, pos)
		g.modulate = Color(3, 3, 2, 0)
		create_tween().tween_property(g, "modulate", Color.WHITE, 0.8)
		g.cheer()
		_select(int(army["id"]))
		_tutorial(2)
		var msg := "%s joins the expedition!" % army["name"]
		if army.get("cursed", false):
			msg += " Cursed: it arrives starving and shaken."
		_toast(msg))


func _open_caravan() -> void:
	var panel := _overlay_panel("Trading caravan")
	var v: VBoxContainer = panel.get_meta("body")
	v.add_child(UIKit.label("Swap one of your sealed packs for one of theirs. You see the wrapper, never the cards.", 16, UIKit.DIM))
	if e["satchel"].is_empty():
		v.add_child(UIKit.label("Your satchel is empty: nothing to trade.", 18, UIKit.INK))
		return
	var pick := [int(e["satchel"][0]["uid"])]
	var mine := HBoxContainer.new()
	mine.add_child(UIKit.label("Yours:", 18))
	var group := ButtonGroup.new()
	for pk in e["satchel"]:
		var b := Button.new()
		b.toggle_mode = true
		b.button_group = group
		b.text = "%s (%s)" % [Data.tier(pk["tier"])["name"], Data.faction(pk["f"])["name"]]
		b.button_pressed = int(pk["uid"]) == pick[0]
		b.pressed.connect(func(): pick[0] = int(pk["uid"]))
		b.custom_minimum_size = Vector2(0, 48)
		mine.add_child(b)
	v.add_child(mine)
	var theirs := HBoxContainer.new()
	theirs.add_theme_constant_override("separation", 14)
	for pk in e["caravan"]:
		var col := VBoxContainer.new()
		col.add_child(_wrapper_rect(pk, 0.7))
		col.add_child(UIKit.label("%s\n%s" % [Data.tier(pk["tier"])["name"], Data.faction(pk["f"])["name"]], 14, UIKit.INK))
		var offer_uid := int(pk["uid"])
		var do_trade := func():
			if Game.caravan_trade(pick[0], offer_uid):
				UIKit.sfx("coin")
				_toast("Traded. The caravan rolls on.")
			_close_panel(panel)
			_refresh_hud()
		col.add_child(UIKit.button("Trade", do_trade, 16, Vector2(110, 44)))
		theirs.add_child(col)
	v.add_child(theirs)


func _overlay_panel(title: String) -> PanelContainer:
	paused = true
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.theme = UIKit.theme()
	overlay.add_child(root)
	root.add_child(UIKit.dimmer(0.6))
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(center)
	var panel := PanelContainer.new()
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	v.custom_minimum_size = Vector2(680, 0)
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
	center.add_child(panel)
	# get_parent() of the panel is the CenterContainer; callers free the root via this meta
	panel.set_meta("root", root)
	return panel


func _dialog(title: String, text: String, buttons: Array) -> void:
	var panel := _overlay_panel(title)
	var v: VBoxContainer = panel.get_meta("body")
	var l := UIKit.label(text, 20)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(640, 0)
	v.add_child(l)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	for b in buttons:
		var cb: Callable = b[1]
		var press := func():
			_close_panel(panel)
			cb.call()
		row.add_child(UIKit.button(b[0], press, 22, Vector2(200, 60)))
	v.add_child(row)


func _open_map() -> void:
	var panel := _overlay_panel("Map")
	var v: VBoxContainer = panel.get_meta("body")
	var big := Minimap.new()
	big.big = true
	big.custom_minimum_size = Vector2(420, 420)
	big.terrain_img = minimap.terrain_img
	big.tex = minimap.tex
	big.pins = minimap.pins
	big.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 16)
	row.add_child(big)
	var legend := VBoxContainer.new()
	for item in [["Home", Color(1, 0.8, 0.45)], ["Your armies", UIKit.INK], ["Known packs", UIKit.GOLD], ["Moonlit packs", Color(0.6, 0.8, 1.0)], ["Warlords & patrols", Color(0.85, 0.2, 0.2)], ["Caravan", Color(0.9, 0.7, 0.3)]]:
		legend.add_child(UIKit.label("● " + String(item[0]), 16, item[1]))
	legend.add_child(UIKit.label("\nTerritories: Marshlands (west), Frost North, Steppe (east), Kiln Lands (south), the Tide Coast by the sea, the Crown Wastes at the centre.", 14, UIKit.DIM))
	for l in legend.get_children():
		if l is Label:
			l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			l.custom_minimum_size = Vector2(220, 0)
	row.add_child(legend)
	v.add_child(row)


func _open_menu() -> void:
	var panel := _overlay_panel("Expedition")
	var v: VBoxContainer = panel.get_meta("body")
	var g: Dictionary = e.get("goal", {})
	v.add_child(UIKit.label("Day %d · %s · %s · Danger %d" % [Game.expedition_day(), Data.world["seasons"][e.get("season", "spring")]["name"], Data.world["weather"][weather]["name"], _danger()], 19))
	v.add_child(UIKit.label("Goal: %s %s" % [g.get("text", ""), "(done!)" if Game.goal_done() else ""], 17, UIKit.GREEN if Game.goal_done() else UIKit.INK))
	v.add_child(UIKit.label("%d packs found · %d fallen · %d nights survived" % [int(e.get("found", 0)), int(e.get("fallen", 0)), int(e.get("nights", 0))], 16, UIKit.DIM))
	v.add_child(UIKit.label("Walk an army to the campfire by the signpost (west) to send it home, or give it the Home order.", 15, UIKit.DIM))
	v.add_child(UIKit.button("Fullscreen on/off", UIKit.toggle_fullscreen, 16, Vector2(0, 48)))
	var grid := GridContainer.new()
	grid.columns = 2
	for item in [["reduced_flashes", "Reduced flashes"], ["low_fx", "Low effects (next map)"], ["music", "Music"], ["sfx", "Sound effects"], ["haptics", "Vibration"], ["auto", "Auto-battle easy fights"]]:
		var cb := CheckButton.new()
		cb.text = item[1]
		cb.button_pressed = bool(Game.p["settings"].get(item[0], false))
		var key: String = item[0]
		cb.toggled.connect(func(on):
			Game.p["settings"][key] = on
			Game.save()
			if key == "music":
				Sound.refresh_music())
		grid.add_child(cb)
	v.add_child(grid)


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
	# Ambush: hitting an enemy from behind wins a free round; being caught idle costs an opening volley.
	var ambush := ""
	var ev: Vector2 = en["vel"]
	var to_player := (contact.position - (en["node"] as Node2D).position).normalized()
	if ev.length() > 5.0 and ev.normalized().dot(to_player) < -0.3:
		ambush = "player"
	elif int(contact.army["id"]) != selected and not contact.moving:
		ambush = "enemy"
	var night_bonus := 1 if is_night() and en["kind"] in ["roamer", "night"] else 0
	var terrain := WorldGen.faction_at(world, contact.position)
	var opts := {"night": is_night(), "terrain": terrain, "ambush": ambush, "boss": en["army"].get("boss", ""),
		"enemy_bonus": _danger(), "night_bonus": night_bonus, "infirmary": e.get("infirmary", false)}
	var br := BattleRules.new()
	br.setup(Data, armies, en["army"], int(e["seed"]) ^ hash(en["id"]) ^ int(float(e["time"]) * 100.0), opts)
	var bv := BattleView.new()
	bv.theme = UIKit.theme()
	overlay.add_child(bv)
	var title := _enemy_title(en)
	if armies.size() > 1:
		title += "  —  %d of your armies fight together" % armies.size()
	UIKit.sfx("drum")
	UIKit.buzz(50)
	Sound.music("music_battle", 0.6)
	var info := {"armies": armies, "enemy": en["army"], "opts": opts, "terrain": terrain}
	bv.open(br, title, info)
	bv.finished.connect(_after_battle.bind(bv, en, ids))


func _after_battle(outcome: Dictionary, bv: BattleView, en: Dictionary, ids: Array) -> void:
	bv.queue_free()
	_save_positions()
	var cause := "fell to %s on day %d" % [_enemy_title(en).to_lower(), Game.expedition_day()]
	var res := Game.apply_battle(outcome, cause)
	_tutorial(3)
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
		UIKit.sfx("victory")
		for gid in ids:
			if groups.has(gid):
				groups[gid].cheer()
		_enemy_defeated(en)
		var caps: Array = outcome.get("capturable", [])
		var cap_army: int = ids[0] if not ids.is_empty() and groups.has(ids[0]) else -1
		if not caps.is_empty() and cap_army >= 0:
			_capture_dialog(caps, cap_army)
			return
		if rng.randf() < 0.3:
			_rumour("With its last breath, an enemy spoke of")
	else:
		UIKit.sfx("defeat", -4.0)
		en["cool"] = 5.0
		for gid in ids:
			if groups.has(gid):
				var g: UnitGroup = groups[gid]
				var away: Vector2 = (g.position - en["node"].position).normalized()
				for k in 10:
					_step(g, away, 6.0, 1.0)
	paused = false
	if not groups.is_empty():
		_select(selected if groups.has(selected) else groups.keys()[0])
	Game.save()


func _capture_dialog(caps: Array, army_id: int) -> void:
	var panel := _overlay_panel("A crushing victory")
	var v: VBoxContainer = panel.get_meta("body")
	v.add_child(UIKit.label("Enemy survivors throw down their arms. Take one prisoner into %s, or ransom one for rations." % Game.find_field_army(army_id).get("name", ""), 17))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	for c in caps:
		var col := VBoxContainer.new()
		var cv: CardView = CardView.new().setup(c, 1.6)
		col.add_child(cv)
		var take := func():
			Game.capture(army_id, c)
			groups[army_id].army = Game.find_field_army(army_id)
			groups[army_id].rebuild()
			UIKit.sfx("stamp")
			_toast("%s joins your army as a prisoner." % c.get("n", "A soldier"))
			_close_panel(panel)
			_refresh_hud()
		col.add_child(UIKit.button("Take prisoner", take, 15, Vector2(150, 44)))
		row.add_child(col)
	v.add_child(row)
	var do_ransom := func():
		Game.ransom(army_id)
		UIKit.sfx("coin")
		_close_panel(panel)
		_refresh_hud()
	v.add_child(UIKit.button("Ransom one (+%d rations)" % int(cfg["ransom_rations"]), do_ransom, 18, Vector2(300, 54)))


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
				pk["cond"] = "bloodied"
				loot.append(pk)
				if s["kind"] == "lair":
					Game.advance_hunt(s["hunt"])
					_toast("The legend's keeper falls. Its pack is yours!", 4.0)
	elif en["kind"] == "rival":
		for k in int(en["packs"]) + 1:
			loot.append({"uid": Game.take_uids(1), "f": en["def"]["f"], "tier": "ruin", "seed": int(en["def"]["seed"]) + 1000 * (k + 1), "cond": "bloodied"})
	elif en["kind"] == "patrol":
		loot.append({"uid": Game.take_uids(1), "f": "crown", "tier": "warlord", "seed": int(en["def"]["seed"]), "cond": "bloodied"})
	elif en["kind"] == "deserters":
		_toast("The deserters are no more.")
	var got := 0
	for pk in loot:
		if Game.add_to_satchel(pk, ""):
			got += 1
	if got > 0:
		_toast("Victory! %d pack%s claimed." % [got, "s" if got > 1 else ""], 3.0)
		_pack_found_flourish(g.position)
	elif not loot.is_empty():
		_toast("Victory — but your satchel is full. The packs are lost to the mud.", 3.5)
	elif en["kind"] != "deserters":
		_toast("Victory! Rations recovered from the field.")
	_refresh_hud()


func _army_gone(id: int) -> void:
	orders.erase(id)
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
	Sound.music("music_night")
	UIKit.sfx("defeat")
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
	if last.get("hardcore", false):
		v.add_child(UIKit.label("HARDCORE: your village has fallen with them.", 22, UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER))
	else:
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
