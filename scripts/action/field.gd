class_name Field
extends Node2D
## One expedition: the general and their booster-pack army in a generated region. Fight, loot, find
## an extraction point and hold it for 20 seconds, or die and lose most of what you carried.

signal ended(summary: Dictionary)

const FLAT := 0.75
var db: DataDB
var b: Dictionary
var run: Dictionary
var region: Dictionary
var R: Dictionary
var sim: BattleSim
var gen: GeneralCtl
var director: Director
var render: UnitRender
var fx: FxLayer
var world: Node2D
var cam: Camera2D
var light: PointLight2D
var rng := RandomNumberGenerator.new()
var loot := {"gold": 0.0, "salvage": 0, "items": [], "sealed": [], "renown": 0}
var gold_mult := 1.0
var loot_mult := 1.0
var boss_ids: Array = []
var boss_spawned := false
var boss_idx := -1
var extract_i := -1
var extract_p := 0.0
var state := "play"  # play, menu, done
var touch_mode := false
var flow_t := 0.0
var hud_t := 0.0
var interact_target := -1
var time := 0.0
var army: Dictionary
var heroic := false

# HUD
var hud: CanvasLayer
var hp_bar: ProgressBar
var hp_lbl: Label
var army_lbl: Label
var heroes: Array = []  # {card, squad, view, lbl, lost}
var phase_lbl: Label
var obj_lbl: Label
var gold_lbl: Label
var bag_lbl: Label
var boss_box: VBoxContainer
var boss_bar: ProgressBar
var boss_lbl: Label
var toast_box: VBoxContainer
var stick: Joystick
var btn := {}
var minimap: Control
var overlay: Control
var _key_prev := {}
var _mouse_r := false


func _init(run_: Dictionary) -> void:
	run = run_


func _ready() -> void:
	db = Data
	b = Game.p["bpa"]
	army = run["army"]
	rng.seed = int(run["seed"]) + 5
	heroic = Progress.perk(b, "heroic") > 0
	region = RegionGen.generate(db, run["region"], int(run["seed"]))
	R = db.act["regions"][run["region"]]
	loot_mult = float(R["loot"]) * (1.5 if heroic else 1.0)
	touch_mode = DisplayServer.is_touchscreen_available()
	_build_world()
	_build_sim()
	_build_hud()
	Sound.music(R["music"])
	Sound.sfx("horn", -6.0)
	toast("%s marches into %s." % [army["name"], R["name"]], UIKit.GOLD)
	toast("Find an extraction point and hold it for %ds. Or push your luck." % int(db.act["region"]["extract_hold"]), UIKit.INK)


# ------------------------------------------------------------------ world
func _build_world() -> void:
	world = Node2D.new()
	add_child(world)
	var cm := CanvasModulate.new()
	var tnt: Array = R["tint"]
	cm.color = Color(float(tnt[0]), float(tnt[1]), float(tnt[2])) * (0.78 if UIKit.lights_on() else 1.0)
	cm.color.a = 1.0
	add_child(cm)
	var ts := TileSet.new()
	ts.tile_size = Vector2i(16, 12)
	var src := TileSetAtlasSource.new()
	src.texture = UIKit.tex("res://assets/gen/tiles_flat.png")
	src.texture_region_size = Vector2i(16, 12)
	var rows := RegionGen.TERRAINS.size()
	for y in rows:
		for x in 4:
			src.create_tile(Vector2i(x, y))
	ts.add_source(src, 0)
	var tm := TileMapLayer.new()
	tm.tile_set = ts
	tm.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	world.add_child(tm)
	var S: int = region["w"]
	var ground: PackedByteArray = region["ground"]
	var tree: PackedByteArray = region["tree"]
	var tree_pos := PackedVector2Array()
	for y in S:
		for x in S:
			var i := y * S + x
			tm.set_cell(Vector2i(x, y), 0, Vector2i((x * 7 + y * 13) % 4, ground[i]))
			if tree[i] == 1 and (x * 31 + y * 17) % 3 != 0:
				tree_pos.append(Vector2(x * 16 + 8 + ((x * 5 + y) % 5) - 2, y * 16 + 14))
	# trees: one static MultiMesh
	var ttex: Texture2D = UIKit.lit_tex("res://assets/gen/props/%s.png" % R["tree"])
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_2D
	mm.mesh = UnitRender._quad(Vector2(16, 24), false)
	mm.instance_count = tree_pos.size()
	for k in tree_pos.size():
		var p := tree_pos[k]
		var s := 0.9 + ((int(p.x) * 13 + int(p.y)) % 5) * 0.06
		mm.set_instance_transform_2d(k, Transform2D(0.0, Vector2(s, s), 0.0, Vector2(p.x, p.y * FLAT)))
	var mmi := MultiMeshInstance2D.new()
	mmi.multimesh = mm
	mmi.texture = ttex
	world.add_child(mmi)
	# points of interest
	for k in region["pois"].size():
		var poi: Dictionary = region["pois"][k]
		var tex_name := {"chest": "cache", "nest": "lair", "merchant": "caravan", "shrine": "bless_shrine", "ruins": "ruin",
			"caravan": "caravan", "ambush": "bones", "rare_pack": "ground_pack"}.get(poi["type"], "cache") as String
		var spr := Sprite2D.new()
		spr.texture = UIKit.lit_tex("res://assets/gen/props/%s.png" % tex_name)
		if poi["type"] == "chest" or poi["type"] == "rare_pack":
			spr.hframes = 2 if tex_name == "cache" else 1
		spr.offset = Vector2(0, -spr.texture.get_height() / 2.0)
		spr.position = Vector2(poi["pos"].x, poi["pos"].y * FLAT)
		if poi["type"] == "caravan":
			spr.modulate = Color(0.7, 0.6, 0.55)
		world.add_child(spr)
		poi["node"] = spr
		poi["state"] = 0
		poi["t"] = 0.0
	for e in region["extracts"]:
		var sp := Sprite2D.new()
		sp.texture = UIKit.lit_tex("res://assets/gen/props/signpost.png")
		sp.offset = Vector2(0, -11)
		sp.position = Vector2(e.x, e.y * FLAT)
		world.add_child(sp)
		if UIKit.lights_on():
			var l := PointLight2D.new()
			l.texture = UIKit.light_texture()
			l.color = Color(0.5, 1.0, 0.6)
			l.energy = 0.8
			l.texture_scale = 1.6
			l.scale = Vector2(1, FLAT)
			l.position = sp.position
			world.add_child(l)
	var bt := Sprite2D.new()
	bt.texture = UIKit.lit_tex("res://assets/gen/props/warlord_tent.png")
	bt.offset = Vector2(0, -12)
	var bp: Vector2 = region["boss"]
	bt.position = Vector2(bp.x, bp.y * FLAT - 30)
	world.add_child(bt)


func _build_sim() -> void:
	var loadout := Progress.loadout(b)
	var gstats := GeneralCtl.gear_stats(db, loadout, db.act["general"])
	gstats["hp"] = float(gstats["hp"]) + 20.0 * Progress.upg(b, "vitality")
	sim = BattleSim.new(db, region, int(run["seed"]))
	var built := ArmyGen.build(db, army, GeneralCtl.banner_mods(db, loadout))
	sim.setup_army(built, region["spawn"], gstats)
	sim.mhp[0] *= 1.0 + float(built["mods"].get("gen_hp", 0.0))
	sim.hp[0] = sim.mhp[0]
	sim.gen_block_dr = float(db.act["general"]["block_dr"])
	sim.gen_parry = float(db.act["general"]["parry_window"])
	gold_mult = 1.0 + float(built["mods"].get("gold", 0.0))
	sim.update_flow(sim.pos[0])
	gen = GeneralCtl.new()
	gen.setup(sim, db, loadout)
	director = Director.new()
	director.setup(db, sim, region, int(run["seed"]), heroic)
	render = UnitRender.new()
	world.add_child(render)
	render.setup(sim)
	fx = FxLayer.new()
	fx.sim = sim
	world.add_child(fx)
	cam = Camera2D.new()
	cam.zoom = Vector2(2.6, 2.6)
	cam.limit_left = 0
	cam.limit_top = 0
	cam.limit_right = int(sim.world_size.x)
	cam.limit_bottom = int(sim.world_size.y * FLAT)
	cam.position_smoothing_enabled = true
	cam.position_smoothing_speed = 8.0
	world.add_child(cam)
	cam.position = Vector2(sim.pos[0].x, sim.pos[0].y * FLAT)
	if UIKit.lights_on():
		light = PointLight2D.new()
		light.texture = UIKit.light_texture()
		light.color = Color(1.0, 0.8, 0.55)
		light.energy = 0.9
		light.texture_scale = 3.0
		light.scale = Vector2(1, FLAT)
		world.add_child(light)


# ------------------------------------------------------------------ HUD
func _build_hud() -> void:
	hud = CanvasLayer.new()
	hud.layer = 10
	add_child(hud)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(root)
	# top-left: general + army
	var tl := VBoxContainer.new()
	tl.position = Vector2(14, 10)
	tl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(tl)
	hp_lbl = UIKit.label("General", 16, UIKit.INK)
	tl.add_child(hp_lbl)
	hp_bar = _bar(Color(0.85, 0.25, 0.2), Vector2(260, 16))
	tl.add_child(hp_bar)
	army_lbl = UIKit.label("", 16, UIKit.INK)
	tl.add_child(army_lbl)
	_build_heroes(tl)
	# top centre: phase and objective, boss bar
	var tc := VBoxContainer.new()
	tc.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	tc.position = Vector2(-220, 8)
	tc.custom_minimum_size = Vector2(440, 0)
	tc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(tc)
	phase_lbl = UIKit.label("", 20, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	tc.add_child(phase_lbl)
	obj_lbl = UIKit.label("", 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	tc.add_child(obj_lbl)
	boss_box = VBoxContainer.new()
	boss_box.visible = false
	tc.add_child(boss_box)
	boss_lbl = UIKit.label("", 16, Color(1, 0.6, 0.9), HORIZONTAL_ALIGNMENT_CENTER)
	boss_box.add_child(boss_lbl)
	boss_bar = _bar(Color(0.7, 0.2, 0.7), Vector2(440, 14))
	boss_box.add_child(boss_bar)
	toast_box = VBoxContainer.new()
	toast_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tc.add_child(toast_box)
	# top-right: loot, menu, minimap
	var tr := VBoxContainer.new()
	tr.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	tr.position = Vector2(-190, 8)
	tr.custom_minimum_size = Vector2(180, 0)
	root.add_child(tr)
	var row := HBoxContainer.new()
	tr.add_child(row)
	gold_lbl = UIKit.label("0", 18, UIKit.GOLD)
	row.add_child(UIKit.tex_rect(UIKit.icon("gold"), 1.5))
	row.add_child(gold_lbl)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(sp)
	row.add_child(UIKit.button("II", _open_menu, 18, Vector2(48, 40)))
	bag_lbl = UIKit.label("", 14, UIKit.DIM)
	tr.add_child(bag_lbl)
	minimap = Control.new()
	minimap.custom_minimum_size = Vector2(150, 150)
	minimap.draw.connect(_draw_minimap)
	minimap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tr.add_child(minimap)
	# bottom-left stick
	var bl := Control.new()
	bl.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	bl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(bl)
	stick = Joystick.new()
	bl.add_child(stick)
	stick.position = Vector2(16, -stick.size.y - 8)
	stick.visible = touch_mode
	# bottom-right cluster
	var br := Control.new()
	br.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	br.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(br)
	var add_btn := func(id: String, icon_name: String, lbl: String, key: String, r: float, at: Vector2) -> TouchButton:
		var t := TouchButton.new().setup(icon_name, lbl, key, r)
		t.position = at - Vector2(r, r)
		br.add_child(t)
		btn[id] = t
		return t
	add_btn.call("attack", "attack", "", "LMB", 52.0, Vector2(-78, -82))
	add_btn.call("block", "block", "Block", "RMB", 34.0, Vector2(-182, -46))
	add_btn.call("dodge", "dodge", "Dodge", "Spc", 34.0, Vector2(-70, -186))
	add_btn.call("relic1", "ability", "Q", "Q", 28.0, Vector2(-166, -126))
	add_btn.call("relic2", "ability", "E", "E", 28.0, Vector2(-232, -98))
	add_btn.call("ability", "ability", "Army", "R", 34.0, Vector2(-160, -206))
	add_btn.call("interact", "interact", "Use", "F", 32.0, Vector2(-278, -42))
	btn["interact"].visible = false
	var ab: Dictionary = db.act["abilities"][sim.army_build["ability"]]
	btn["ability"].label = ab["name"].split(" ")[0]
	btn["ability"].tint = Color(0.8, 0.6, 1.0)
	var cmds := ["rally", "charge", "hold", "retreat"]
	for k in cmds.size():
		var c: String = cmds[k]
		add_btn.call(c, c, db.act["commands"][c]["name"], str(k + 1), 27.0, Vector2(-560 + k * 62, -36))
	for s in ["relic1", "relic2"]:
		btn[s].visible = gen.gear.has(s)
		if gen.gear.has(s):
			btn[s].label = gen.gear[s]["def"]["name"].split(" ")[0]
	btn["ability"].pressed.connect(func(): _do_ability())
	for c in cmds:
		btn[c].pressed.connect(_do_command.bind(c))
	btn["relic1"].pressed.connect(func(): _do_relic("relic1"))
	btn["relic2"].pressed.connect(func(): _do_relic("relic2"))
	btn["interact"].pressed.connect(_interact)
	btn["dodge"].pressed.connect(func(): _key_prev["dodge_btn"] = true)
	_refresh_hud()


## "Bringing home": the army's hero cards (Legendary+, finished, the leader) with their surviving soldiers.
## They only join your collection if you extract with them alive.
func _build_heroes(parent: Control) -> void:
	var hc := HomeRules.hero_cards(db, army)
	if hc.is_empty():
		return
	parent.add_child(UIKit.label("Bringing home:", 13, UIKit.GOLD))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 3)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(row)
	var sq := HomeRules.squad_of_cards(army)
	var rings := {}
	for ci in army["cards"].size():
		var c: Dictionary = army["cards"][ci]
		if not HomeRules.is_hero_card(db, c):
			continue
		var col := VBoxContainer.new()
		col.add_theme_constant_override("separation", 0)
		col.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var view := ACard.new().setup(c, army["faction"], 0.45, true)
		col.add_child(view)
		var lbl := UIKit.label("", 12, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
		col.add_child(lbl)
		row.add_child(col)
		heroes.append({"card": c, "squad": int(sq[ci]), "view": view, "lbl": lbl, "lost": false})
		if int(sq[ci]) >= 0:
			rings[int(sq[ci])] = db.arar_color(c["r"]) if str(c.get("fin", "")) == "" else Color(0.7, 1.0, 1.0)
	fx.hero_squads = rings


func _squad_alive() -> Array:
	var out: Array = []
	out.resize(sim.army_build.get("squads", []).size())
	out.fill(0)
	for i in range(1, sim.n):
		if sim.alive[i] == 1 and sim.team[i] == 0 and sim.squad[i] >= 0 and not (sim.flags[i] & BattleSim.F_SPECTRAL):
			out[sim.squad[i]] += 1
	return out


func _hero_tick() -> int:
	var alive := _squad_alive()
	var safe := 0
	for h in heroes:
		var n: int = alive[h["squad"]] if h["squad"] >= 0 else (0 if sim.general_dead else 1)
		var lbl: Label = h["lbl"]
		lbl.text = str(n) if h["squad"] >= 0 else ("safe" if n > 0 else "X")
		if n > 0:
			safe += 1
		elif not h["lost"]:
			h["lost"] = true
			(h["view"] as Control).modulate = Color(0.35, 0.3, 0.3)
			lbl.text = "lost"
			lbl.add_theme_color_override("font_color", UIKit.RED)
			if not sim.general_dead:
				toast("Your %s are lost." % HomeRules.hero_label(db, h["card"], army["faction"]), UIKit.RED)
				Sound.sfx("death", -2.0)
	return safe


func _bar(col: Color, sz: Vector2) -> ProgressBar:
	var pb := ProgressBar.new()
	pb.custom_minimum_size = sz
	pb.show_percentage = false
	pb.add_theme_stylebox_override("background", UIKit.box(Color(0.1, 0.06, 0.06, 0.8), Color(0.3, 0.2, 0.15), 1, 3, 0))
	pb.add_theme_stylebox_override("fill", UIKit.box(col, col.lightened(0.3), 1, 3, 0))
	pb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return pb


func toast(text: String, col: Color = UIKit.INK) -> void:
	if toast_box == null:
		return
	var l := UIKit.label(text, 17, col, HORIZONTAL_ALIGNMENT_CENTER)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(440, 0)
	toast_box.add_child(l)
	while toast_box.get_child_count() > 3:
		toast_box.get_child(0).queue_free()
		toast_box.remove_child(toast_box.get_child(0))
	var tw := l.create_tween()
	tw.tween_interval(3.5)
	tw.tween_property(l, "modulate:a", 0.0, 0.8)
	tw.tween_callback(l.queue_free)


# ------------------------------------------------------------------ input
func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventScreenTouch and not touch_mode:
		touch_mode = true
		stick.visible = true
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_ESCAPE:
		if state == "play":
			_open_menu()
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_WHEEL_UP and e.pressed:
		cam.zoom = (cam.zoom * 1.1).clamp(Vector2(1.6, 1.6), Vector2(3.6, 3.6))
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_WHEEL_DOWN and e.pressed:
		cam.zoom = (cam.zoom / 1.1).clamp(Vector2(1.6, 1.6), Vector2(3.6, 3.6))


var _pinch := {}
var _pinch_d := 0.0


## Two free fingers (not on the stick or a button) pinch to zoom.
func _input(e: InputEvent) -> void:
	if e is InputEventScreenTouch:
		var claimed: bool = e.index == stick.finger
		for k in btn:
			if btn[k].finger == e.index:
				claimed = true
		if e.pressed and not claimed:
			_pinch[e.index] = e.position
		else:
			_pinch.erase(e.index)
		_pinch_d = 0.0
	elif e is InputEventScreenDrag and _pinch.has(e.index):
		_pinch[e.index] = e.position
		if _pinch.size() == 2:
			var ps: Array = _pinch.values()
			var d: float = (ps[0] as Vector2).distance_to(ps[1])
			if _pinch_d > 0.0:
				cam.zoom = (cam.zoom * (d / _pinch_d)).clamp(Vector2(1.6, 1.6), Vector2(3.6, 3.6))
			_pinch_d = d
	elif e is InputEventMagnifyGesture:
		cam.zoom = (cam.zoom * e.factor).clamp(Vector2(1.6, 1.6), Vector2(3.6, 3.6))


func _edge(key: String, down: bool) -> bool:
	var was: bool = _key_prev.get(key, false)
	_key_prev[key] = down
	return down and not was


func _mouse_ground() -> Vector2:
	var m := world.get_local_mouse_position()
	return Vector2(m.x, m.y / FLAT)


func _over_hud() -> bool:
	var c := get_viewport().gui_get_hovered_control()
	return c != null and c.mouse_filter == Control.MOUSE_FILTER_STOP


## Where commands and abilities aim: the mouse on desktop, the nearest enemy mass on touch.
func _aim_point() -> Vector2:
	if not touch_mode:
		return _mouse_ground()
	var j := sim.nearest(sim.pos[0], 260.0, 1)
	if j >= 0:
		return sim.pos[j]
	return sim.pos[0] + gen.aim * 150.0


func _gather_input() -> Dictionary:
	var mv := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		mv.x -= 1
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		mv.x += 1
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
		mv.y -= 1
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
		mv.y += 1
	if mv != Vector2.ZERO:
		mv = mv.normalized()
	if stick.vector != Vector2.ZERO:
		mv = stick.vector
	var aim := Vector2.ZERO
	var attack: bool = btn["attack"].held
	var block: bool = btn["block"].held
	if touch_mode:
		var j := sim.nearest(sim.pos[0], float(db.act["general"]["autoaim"]), 1)
		if j >= 0:
			aim = (sim.pos[j] - sim.pos[0]).normalized()
	else:
		aim = (_mouse_ground() - sim.pos[0])
		if not _over_hud():
			attack = attack or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
			block = block or Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT)
	var dodge := _edge("space", Input.is_physical_key_pressed(KEY_SPACE)) or bool(_key_prev.get("dodge_btn", false))
	_key_prev["dodge_btn"] = false
	if _edge("q", Input.is_physical_key_pressed(KEY_Q)):
		_do_relic("relic1")
	if _edge("e", Input.is_physical_key_pressed(KEY_E)):
		_do_relic("relic2")
	if _edge("r", Input.is_physical_key_pressed(KEY_R)):
		_do_ability()
	if _edge("f", Input.is_physical_key_pressed(KEY_F)):
		_interact()
	var keys := [KEY_1, KEY_2, KEY_3, KEY_4]
	var cmds := ["rally", "charge", "hold", "retreat"]
	for k in 4:
		if _edge("c%d" % k, Input.is_physical_key_pressed(keys[k])):
			_do_command(cmds[k])
	return {"move": mv, "aim": aim, "attack": attack, "block": block, "dodge": dodge}


func _do_command(c: String) -> void:
	if state != "play":
		return
	var p := _aim_point()
	if sim.command(c, p):
		Sound.sfx("drum" if c != "charge" else "horn", -6.0)
		if c == "charge":
			fx.marker(p, 30.0, Color(1, 0.6, 0.2))
		UIKit.buzz(20)


func _do_ability() -> void:
	if state != "play":
		return
	var p := _aim_point()
	if sim.use_ability(p):
		Sound.sfx("horn", -2.0)
		fx.marker(p, 60.0, Color(0.8, 0.6, 1.0))
		toast(db.act["abilities"][sim.army_build["ability"]]["name"] + "!", Color(0.85, 0.7, 1.0))
		UIKit.buzz(40)


func _do_relic(slot: String) -> void:
	if state != "play":
		return
	if gen.use_ability(slot, _aim_point()):
		Sound.sfx("whoosh", -4.0)


# ------------------------------------------------------------------ main loop
func _process(delta: float) -> void:
	if state != "play":
		return
	var dt := minf(delta, 1.0 / 20.0)
	time += dt
	var inp := _gather_input()
	gen.update(dt, inp)
	for ev in gen.events:
		match ev:
			"swing", "charged":
				Sound.sfx("whoosh", -10.0)
			"swing_hit", "charged_hit":
				Sound.sfx("hit", -4.0)
			"dodge":
				Sound.sfx("whoosh", -8.0, 0.2)
	sim.step(dt)
	flow_t -= dt
	if flow_t <= 0.0:
		flow_t = 0.35
		sim.update_flow(sim.pos[0])
	director.update(dt)
	for ev in director.events:
		match str(ev["k"]):
			"ambush":
				toast("Ambush!", UIKit.RED)
				Sound.sfx("horn", -4.0)
			"elite":
				toast("Elite: " + str(ev["name"]), Color(1, 0.7, 0.3))
			"hunter":
				toast("%s is hunting you!" % ev["name"], Color(1, 0.4, 0.8))
				Sound.sfx("horn", 0.0)
	_sim_events()
	_pois(dt)
	_extraction(dt)
	render.gen_frame = gen.frame
	fx.gen_aim = gen.aim
	fx.charge_ratio = gen.charge_ratio()
	fx.swing_t = gen.swing_t
	var gp := Vector2(sim.pos[0].x, sim.pos[0].y * FLAT)
	cam.position = gp
	if light:
		light.position = gp + Vector2(0, -8)
	hud_t -= dt
	if hud_t <= 0.0:
		hud_t = 0.12
		_refresh_hud()
	if sim.general_dead:
		_finish(false)


func _sim_events() -> void:
	var sounds := 0
	for ev in sim.events:
		match str(ev["k"]):
			"hit":
				if ev.get("gen", false):
					fx.number(ev["pos"], str(ev["n"]), UIKit.RED)
					UIKit.buzz(25)
					if sounds < 2:
						Sound.sfx("hit", -6.0)
						sounds += 1
				elif int(ev["n"]) >= 10:
					fx.number(ev["pos"], str(ev["n"]), Color(1, 0.95, 0.7))
			"crit":
				fx.number(ev["pos"], "CRIT", Color(1, 0.8, 0.2))
			"kill":
				var g := float(ev["gold"]) * gold_mult * loot_mult
				loot["gold"] = float(loot["gold"]) + g
				if ev["elite"]:
					loot["salvage"] = int(loot["salvage"]) + 3
					fx.number(ev["pos"], "+%d" % int(g), UIKit.GOLD)
					Sound.sfx("coin", -4.0)
				if ev["boss"]:
					_boss_down(ev)
			"death":
				if sounds < 3:
					Sound.sfx("death", -12.0)
					sounds += 1
			"parry":
				fx.number(ev["pos"], "PARRY", Color(0.7, 0.9, 1.0))
				Sound.sfx("chime", -6.0)
			"block":
				if sounds < 2:
					Sound.sfx("stamp", -10.0)
					sounds += 1
			"boom":
				fx.boom(ev["pos"], float(ev["r"]), int(ev["kind"]))
			"reassemble", "rise", "reserve":
				fx.marker(ev["pos"], 10.0, Color(0.5, 1.0, 0.8) if ev["k"] != "reserve" else Color(0.9, 0.8, 1.0))
			"lance":
				fx.marker(ev["pos"], 12.0, Color(1, 1, 0.7))
			"heal":
				pass
			"shot":
				if sounds < 2:
					Sound.sfx("stamp", -16.0, 0.3)
					sounds += 1
			"general_dead":
				Sound.sfx("defeat", 0.0)
	sim.events.clear()


# ------------------------------------------------------------------ points of interest
func _pois(dt: float) -> void:
	var gp := sim.pos[0]
	interact_target = -1
	var best := 9999.0
	var pois: Array = region["pois"]
	for k in pois.size():
		var poi: Dictionary = pois[k]
		if poi["done"]:
			continue
		var d := gp.distance_to(poi["pos"])
		var typ: String = poi["type"]
		match typ:
			"chest":
				if int(poi["state"]) == 0 and d < 230.0:
					poi["state"] = 1
					director.spawn_at(poi["pos"], 3, ["swarm", "armored", "flanker"], false)
			"ruins":
				if int(poi["state"]) == 0 and d < 250.0:
					poi["state"] = 1
					director.spawn_at(poi["pos"], 5, ["swarm", "armored", "brute"], true)
					toast("The ruins are guarded.", Color(1, 0.7, 0.3))
			"nest":
				if d < 320.0:
					poi["t"] = float(poi["t"]) - dt
					if float(poi["t"]) <= 0.0:
						poi["t"] = 7.0
						poi["state"] = int(poi["state"]) + 1
						director.spawn_at(poi["pos"], 4, ["swarm", "flanker", "flyer", "armored"], int(poi["state"]) == 5)
						if int(poi["state"]) == 1:
							toast("A monster nest stirs.", UIKit.RED)
						if int(poi["state"]) >= 5:
							_to_chest(poi, "The nest is spent. Something glints inside.")
			"ambush":
				if int(poi["state"]) == 0 and d < 140.0:
					poi["state"] = 1
					poi["t"] = 25.0
					director.spawn_at(poi["pos"], 12, ["swarm", "flanker", "brute", "ranged"], true)
					toast("Ambush in the clearing!", UIKit.RED)
					Sound.sfx("horn", -2.0)
				elif int(poi["state"]) == 1:
					poi["t"] = float(poi["t"]) - dt
					if float(poi["t"]) <= 0.0:
						_to_chest(poi, "The clearing falls quiet. The ambushers left their spoils.")
		if _interactable(typ, poi) and d < 46.0 and d < best:
			best = d
			interact_target = k
	# boss arena
	if not boss_spawned and gp.distance_to(region["boss"]) < 240.0:
		boss_spawned = true
		boss_idx = director.spawn_boss(region["boss"])
		toast("%s awakens!" % db.act["bosses"][R["boss"]]["name"], Color(1, 0.4, 0.8))
		Sound.sfx("horn", 2.0)
	# extraction points are interactable too
	for k in region["extracts"].size():
		var d := gp.distance_to(region["extracts"][k])
		if d < 60.0 and d < best and extract_i != k:
			best = d
			interact_target = 1000 + k
	btn["interact"].visible = interact_target >= 0
	if interact_target >= 0:
		btn["interact"].label = _interact_name(interact_target)


func _interactable(typ: String, poi: Dictionary) -> bool:
	return typ in ["chest", "ruins", "caravan", "merchant", "shrine", "rare_pack"]


func _interact_name(k: int) -> String:
	if k >= 1000:
		return "Extract"
	return {"chest": "Open", "ruins": "Search", "caravan": "Loot", "merchant": "Trade", "shrine": "Pray", "rare_pack": "Take"}.get(region["pois"][k]["type"], "Use")


func _to_chest(poi: Dictionary, msg: String) -> void:
	poi["type"] = "chest"
	poi["state"] = 2
	poi["bonus"] = true
	var spr: Sprite2D = poi["node"]
	spr.texture = UIKit.lit_tex("res://assets/gen/props/cache.png")
	spr.hframes = 2
	spr.offset = Vector2(0, -8)
	toast(msg, UIKit.GOLD)


func _interact() -> void:
	if state != "play" or interact_target < 0:
		return
	if interact_target >= 1000:
		extract_i = interact_target - 1000
		extract_p = 0.0
		toast("Hold the extraction point! Stay close.", Color(0.6, 1, 0.7))
		Sound.sfx("horn", -2.0)
		return
	var poi: Dictionary = region["pois"][interact_target]
	match str(poi["type"]):
		"chest":
			_open_chest(poi, "ruins" if poi.get("bonus", false) else "chest")
		"ruins":
			_open_chest(poi, "ruins")
		"caravan":
			var g := rng.randi_range(80, 150) * loot_mult
			loot["gold"] = float(loot["gold"]) + g
			loot["salvage"] = int(loot["salvage"]) + rng.randi_range(4, 9)
			poi["done"] = true
			(poi["node"] as Sprite2D).modulate = Color(0.4, 0.35, 0.3)
			toast("+%d gold and salvage from the wreck... and company!" % int(g), UIKit.GOLD)
			director.spawn_at(poi["pos"], 8, ["flanker", "flyer"], false)
			Sound.sfx("coin")
		"merchant":
			_open_shop()
		"shrine":
			_open_shrine(poi)
		"rare_pack":
			poi["done"] = true
			loot["sealed"].append(rng.randi())
			(poi["node"] as Sprite2D).visible = false
			toast("A sealed booster! Extract to keep it; it opens next expedition.", Color(0.6, 1, 0.9))
			Sound.sfx("holo")


func _open_chest(poi: Dictionary, odds: String) -> void:
	poi["done"] = true
	var spr: Sprite2D = poi["node"]
	if spr.hframes > 1:
		spr.frame = 1
	spr.modulate = Color(0.6, 0.6, 0.6)
	var g := rng.randi_range(25, 70) * loot_mult * (2.0 if odds == "ruins" else 1.0)
	loot["gold"] = float(loot["gold"]) + g
	loot["salvage"] = int(loot["salvage"]) + rng.randi_range(2, 6)
	var msg := "+%d gold" % int(g)
	if odds == "ruins" or rng.randf() < 0.35:
		var it := Progress.roll_item(db, rng, odds, Progress.upg(b, "luck"))
		loot["items"].append(it)
		msg += ", " + Progress.item_name(db, it)
		Sound.sfx("chime")
	Sound.sfx("coin")
	toast(msg, UIKit.GOLD)


func _boss_down(ev: Dictionary) -> void:
	var bid: String = ev.get("id", "")
	if bid == "":
		bid = R["boss"]
	boss_ids.append(bid)
	var B: Dictionary = db.act["bosses"][bid]
	for k in 2:
		loot["items"].append(Progress.roll_item(db, rng, "boss", Progress.upg(b, "luck")))
	loot["gold"] = float(loot["gold"]) + 300.0 * loot_mult
	loot["renown"] = int(loot["renown"]) + int(B["renown"])
	toast("%s is slain! Its hoard is yours, if you get it home." % B["name"], Color(1, 0.5, 0.9))
	Sound.sfx("victory")
	UIKit.buzz(120)


# ------------------------------------------------------------------ extraction
func _extraction(dt: float) -> void:
	var rings: Array = []
	for k in region["extracts"].size():
		var p: Vector2 = region["extracts"][k]
		rings.append([p, 60.0, Color(0.4, 1.0, 0.55, 0.7), extract_p if k == extract_i else 0.0])
	if not boss_spawned:
		rings.append([region["boss"], 40.0, Color(0.8, 0.3, 0.8, 0.5)])
	fx.rings = rings
	if extract_i < 0:
		director.surge = 0.0
		return
	var hold := float(db.act["region"]["extract_hold"])
	var inside := sim.pos[0].distance_to(region["extracts"][extract_i]) < 72.0
	director.surge = 1.0
	if inside:
		extract_p += dt / hold
	else:
		extract_p -= dt / hold * 0.5
		if extract_p <= 0.0:
			extract_i = -1
			extract_p = 0.0
			toast("Extraction abandoned.", UIKit.DIM)
			return
	if extract_p >= 1.0:
		_finish(true)


# ------------------------------------------------------------------ HUD refresh and minimap
func _refresh_hud() -> void:
	hp_bar.max_value = sim.mhp[0]
	hp_bar.value = maxf(0.0, sim.hp[0])
	hp_lbl.text = "General  %d / %d" % [int(maxf(0.0, sim.hp[0])), int(sim.mhp[0])]
	var alive := sim.soldiers_alive()
	var t := "%s: %d / %d soldiers" % [army["name"], alive, sim.start_soldiers]
	if sim.reserve > 0:
		t += "  (reserve %d)" % sim.reserve
	if sim.spectral > 0:
		t += "  +%d spirits" % sim.spectral
	if sim.mode == BattleSim.Mode.HOLD:
		t += "  HOLDING"
	army_lbl.text = t
	_hero_tick()
	var P := director.phase()
	phase_lbl.text = "%s   %d:%02d" % [P["name"], int(time) / 60, int(time) % 60]
	if extract_i >= 0:
		obj_lbl.text = "Extracting... %d%%" % int(extract_p * 100.0)
	else:
		obj_lbl.text = "Extraction points are green on the map. Danger rises over time."
	gold_lbl.text = str(int(loot["gold"]))
	bag_lbl.text = "Bag: %d items, %d salvage%s" % [loot["items"].size(), int(loot["salvage"]),
		(", %d sealed booster" % loot["sealed"].size()) if loot["sealed"].size() > 0 else ""]
	var boss := -1
	for i in sim.boss_info:
		if sim.alive[i] == 1:
			boss = i
	boss_box.visible = boss >= 0
	if boss >= 0:
		boss_lbl.text = sim.boss_info[boss]["name"]
		boss_bar.max_value = sim.mhp[boss]
		boss_bar.value = sim.hp[boss]
	btn["ability"].set_cooldown(float(sim.cmd_cd["ability"]) / sim.ability_cd_max())
	for c in ["rally", "charge", "retreat"]:
		btn[c].set_cooldown(float(sim.cmd_cd[c]) / (float(db.act["commands"][c]["cd"]) * sim.cmd_mult()))
	btn["hold"].active = sim.mode == BattleSim.Mode.HOLD
	btn["hold"].queue_redraw()
	btn["dodge"].set_cooldown(gen.dodge_cd / float(db.act["general"]["dodge_cd"]))
	for s in ["relic1", "relic2"]:
		if gen.gear.has(s):
			btn[s].set_cooldown(gen.ability_ratio(s))
	minimap.queue_redraw()


func _draw_minimap() -> void:
	var sz := minimap.size
	minimap.draw_rect(Rect2(Vector2.ZERO, sz), Color(0, 0, 0, 0.5))
	minimap.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.5, 0.4, 0.3), false, 1.0)
	var k := sz.x / sim.world_size.x
	for poi in region["pois"]:
		if poi["done"]:
			continue
		var c := {"chest": UIKit.GOLD, "nest": UIKit.RED, "merchant": UIKit.BLUE, "shrine": Color(0.9, 0.9, 1), "ruins": Color(1, 0.6, 0.3),
			"caravan": Color(0.8, 0.6, 0.4), "ambush": Color(0.7, 0.7, 0.7), "rare_pack": Color(0.4, 1, 0.9)}.get(poi["type"], Color.WHITE) as Color
		minimap.draw_rect(Rect2(poi["pos"] * k - Vector2(2, 2), Vector2(4, 4)), c)
	for e in region["extracts"]:
		minimap.draw_circle(e * k, 4.0, Color(0.4, 1, 0.5))
	minimap.draw_circle(region["boss"] * k, 4.0, Color(0.85, 0.3, 0.85))
	var step := maxi(1, sim.n / 150)
	for i in range(1, sim.n, step):
		if sim.alive[i] == 1 and sim.team[i] == 1:
			minimap.draw_rect(Rect2(sim.pos[i] * k, Vector2(1.5, 1.5)), Color(1, 0.3, 0.25))
	minimap.draw_circle(sim.pos[0] * k, 3.0, Color(1, 0.9, 0.4))


# ------------------------------------------------------------------ overlays
func _overlay() -> VBoxContainer:
	if overlay:
		overlay.queue_free()
	overlay = Control.new()
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud.add_child(overlay)
	overlay.add_child(UIKit.dimmer(0.6))
	var cc := CenterContainer.new()
	cc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	overlay.add_child(cc)
	var panel := PanelContainer.new()
	cc.add_child(panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	v.custom_minimum_size = Vector2(560, 0)
	panel.add_child(v)
	return v


func _close_overlay() -> void:
	if overlay:
		overlay.queue_free()
		overlay = null
	if state == "menu":
		state = "play"


func _open_menu() -> void:
	if state != "play":
		return
	state = "menu"
	var v := _overlay()
	v.add_child(UIKit.label("Paused", 32, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	var F: Dictionary = db.factions_a[army["faction"]]
	if not heroes.is_empty():
		v.add_child(UIKit.label("Heroes coming home if you extract now: %d of %d" % [_hero_tick(), heroes.size()], 17, UIKit.GOLD))
	var how := UIKit.label("%s\n%s\nWeak to: %s" % [F["name"], F["play"], F["weakness"]], 16, UIKit.INK)
	how.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(how)
	var keys := UIKit.label("WASD move, mouse aim, LMB attack (hold to charge), RMB block (tap just before a hit to parry), Space dodge,\n"
		+ "1 Rally, 2 Charge, 3 Hold, 4 Retreat, R army ability, Q/E gear, F use. Touch: stick, buttons, auto-aim.", 14, UIKit.DIM)
	keys.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(keys)
	v.add_child(UIKit.button("Resume", _close_overlay, 24))
	v.add_child(UIKit.button("Fullscreen", func(): UIKit.toggle_fullscreen(), 20))
	v.add_child(UIKit.button("Abandon expedition (counts as a death)", func(): _close_overlay(); _finish(false), 18))


func _open_shop() -> void:
	state = "menu"
	var v := _overlay()
	v.add_child(UIKit.label("Wandering Merchant", 28, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Pays in the gold you carry. Nothing here can add soldiers.", 15, UIKit.DIM))
	var shop: Dictionary = db.act["field_shop"]
	for id in shop:
		var item: Dictionary = shop[id]
		var bt := UIKit.button("%s  (%d gold)" % [item["name"], int(item["cost"])], _buy_field.bind(id), 18)
		bt.disabled = float(loot["gold"]) < float(item["cost"])
		v.add_child(bt)
	v.add_child(UIKit.button("Leave", _close_overlay, 20))


func _buy_field(id: String) -> void:
	var item: Dictionary = db.act["field_shop"][id]
	if float(loot["gold"]) < float(item["cost"]):
		return
	loot["gold"] = float(loot["gold"]) - float(item["cost"])
	match id:
		"heal":
			sim.hp[0] = minf(sim.mhp[0], sim.hp[0] + sim.mhp[0] * 0.5)
		"sharpen":
			sim.field_dmg += 0.15
		"potion":
			for i in sim._allies():
				sim.hp[i] = minf(sim.mhp[i], sim.hp[i] + sim.mhp[i] * 0.4)
	Sound.sfx("coin")
	_open_shop()


func _open_shrine(poi: Dictionary) -> void:
	state = "menu"
	var v := _overlay()
	v.add_child(UIKit.label("Old Shrine", 28, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Choose one blessing.", 16, UIKit.DIM))
	var pick := func(kind: String) -> void:
		poi["done"] = true
		(poi["node"] as Sprite2D).modulate = Color(0.5, 0.5, 0.6)
		match kind:
			"vigor":
				for i in sim._allies():
					sim.hp[i] = minf(sim.mhp[i], sim.hp[i] + sim.mhp[i] * 0.5)
				sim.hp[0] = minf(sim.mhp[0], sim.hp[0] + sim.mhp[0] * 0.5)
			"wrath":
				sim.field_dmg += 0.2
			"fortune":
				loot["gold"] = float(loot["gold"]) + 60.0 * loot_mult
		Sound.sfx("chime")
		_close_overlay()
	v.add_child(UIKit.button("Vigour: heal your general and army 50%", pick.bind("vigor"), 18))
	v.add_child(UIKit.button("Wrath: +20% army damage for this expedition", pick.bind("wrath"), 18))
	v.add_child(UIKit.button("Fortune: +%d gold" % int(60.0 * loot_mult), pick.bind("fortune"), 18))


# ------------------------------------------------------------------ the end
func _finish(extracted: bool) -> void:
	if state == "done":
		return
	state = "done"
	var result := {"extracted": extracted, "time": time, "stats": sim.stats, "boss_ids": boss_ids, "kills_by": sim.kills_by,
		"loot": loot, "army": army, "region": run["region"], "started": sim.start_soldiers, "survivors": sim.soldiers_alive(),
		"squad_alive": _squad_alive()}
	var summary := Progress.finish_run(db, b, result)
	Game.save()
	Sound.sfx("victory" if extracted else "defeat")
	Sound.music("music_village" if extracted else "music_night")
	var v := _overlay()
	v.add_child(UIKit.label("EXTRACTED" if extracted else "FALLEN", 40, UIKit.GREEN if extracted else UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER))
	var lines := [
		"%s in %s, %d:%02d" % [army["name"], R["name"], int(time) / 60, int(time) % 60],
		"Monsters slain: %d (elites %d, bosses %d)" % [int(sim.stats["kills"]), int(sim.stats["elites"]), boss_ids.size()],
		"Soldiers: %d of %d came home" % [sim.soldiers_alive() if extracted else 0, sim.start_soldiers],
		"Banked: %d gold, %d salvage%s" % [int(summary["gold"]), int(summary["salvage"]), "" if extracted else " (most of the bag was lost)"],
	]
	if extracted and summary["items"].size() > 0:
		var names: Array = []
		for it in summary["items"]:
			names.append(Progress.item_name(db, it))
		lines.append("Gear (usable next expedition): " + ", ".join(names))
	if summary["sealed"].size() > 0:
		lines.append("Sealed boosters: %d" % summary["sealed"].size())
	if int(summary["renown"]) > 0:
		lines.append("Renown: +%d" % int(summary["renown"]))
	lines.append("XP +%d%s" % [int(summary["xp"]), ("   LEVEL UP!" if int(summary["levels"]) > 0 else "")])
	if summary["hall"]:
		lines.append("Entered the Hall of Fame!")
	var hh: Array = []
	for c in summary["heroes_home"]:
		hh.append(HomeRules.hero_label(db, c, army["faction"]))
	var hl: Array = []
	for c in summary["heroes_lost"]:
		hl.append(HomeRules.hero_label(db, c, army["faction"]))
	if not hh.is_empty():
		lines.append("HEROES HOME: " + ", ".join(hh))
	if extracted:
		lines.append("%d survivors move into the village." % (int(summary["residents"]) + hh.size()))
	if not hl.is_empty():
		lines.append("Lost forever: " + ", ".join(hl))
	var lab := UIKit.label("\n".join(lines), 18, UIKit.INK)
	lab.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(lab)
	v.add_child(UIKit.label("The army is spent either way. Open new boosters at home.", 14, UIKit.DIM))
	v.add_child(UIKit.button("Return home", func(): ended.emit(summary), 24))
