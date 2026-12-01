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
# run structure (zones, gates, heat, contract, weather, journal)
var zone := 0
var heat_fx := {}
var contract := {}
var journal: Array = []
var weather := "clear"
var chests_opened := 0
var rival_spawned := false
var terrain: Node2D
var canvas_mod: CanvasModulate
var atmos: Atmosphere
var squad_bar: SquadBar
var hero_names := {}
var _order_click := false
var _rival_t := 0.0
var champs: Array = []  # {res, unit, si}
var champ_cd := 0.0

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
	heat_fx = RunRules.heat_effects(db, run.get("heat", []))
	contract = run.get("contract", {})
	region = RegionGen.generate(db, run["region"], int(run["seed"]), {"no_merchant": heat_fx["no_merchant"]})
	R = db.act["regions"][run["region"]]
	_set_loot_mult()
	touch_mode = DisplayServer.is_touchscreen_available()
	var sq := HomeRules.squad_of_cards(army)
	for ci in army["cards"].size():
		if HomeRules.is_hero_card(db, army["cards"][ci]):
			hero_names[ci] = HomeRules.make_name(db, int(run["seed"]) + ci * 13)
	_build_world()
	_build_sim()
	_build_hud()
	if not Engine.has_meta("headless_test"):
		atmos = Atmosphere.new()
		add_child(atmos)
		atmos.build(self)
	_apply_zone_env()
	Sound.music(R["music"])
	Sound.sfx("horn", -6.0)
	toast("%s marches into %s." % [army["name"], R["name"]], UIKit.GOLD)
	toast("Hold an open gate for %ds to extract, or push deeper for richer loot." % int(db.act["region"]["extract_hold"]), UIKit.INK)
	if not contract.is_empty():
		toast("Contract: %s (+%d gold and a sealed booster)." % [contract["desc"], int(contract["reward"])], Color(0.8, 0.9, 1.0))
	_log("%s led %d soldiers into %s." % [army["name"], sim.start_soldiers, R["name"]])


func _set_loot_mult() -> void:
	loot_mult = float(R["loot"]) * (1.5 if heroic else 1.0) * float(RunRules.zone_def(db, zone)["loot"]) * float(heat_fx.get("loot", 1.0))


func _log(line: String) -> void:
	journal.append("%d:%02d  %s" % [int(time) / 60, int(time) % 60, line])


# ------------------------------------------------------------------ world
func _build_world() -> void:
	if world == null:
		world = Node2D.new()
		add_child(world)
		canvas_mod = CanvasModulate.new()
		add_child(canvas_mod)
	if terrain:
		terrain.queue_free()
	terrain = Node2D.new()
	world.add_child(terrain)
	world.move_child(terrain, 0)
	var tw_parent := terrain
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
	tw_parent.add_child(tm)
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
	tw_parent.add_child(mmi)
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
		if poi["type"] == "mercs":
			spr.texture = UIKit.lit_tex("res://assets/gen/props/warlord_tent.png")
			spr.offset = Vector2(0, -12)
			spr.modulate = Color(0.7, 0.8, 1.0)
		tw_parent.add_child(spr)
		poi["node"] = spr
		poi["state"] = 0
		poi["t"] = 0.0
	for e in region["extracts"]:
		var sp := Sprite2D.new()
		sp.texture = UIKit.lit_tex("res://assets/gen/props/signpost.png")
		sp.offset = Vector2(0, -11)
		sp.position = Vector2(e.x, e.y * FLAT)
		tw_parent.add_child(sp)
		if UIKit.lights_on():
			var l := PointLight2D.new()
			l.texture = UIKit.light_texture()
			l.color = Color(0.5, 1.0, 0.6)
			l.energy = 0.8
			l.texture_scale = 1.6
			l.scale = Vector2(1, FLAT)
			l.position = sp.position
			tw_parent.add_child(l)
	var bt := Sprite2D.new()
	bt.texture = UIKit.lit_tex("res://assets/gen/props/warlord_tent.png")
	bt.offset = Vector2(0, -12)
	var bp: Vector2 = region["boss"]
	bt.position = Vector2(bp.x, bp.y * FLAT - 30)
	tw_parent.add_child(bt)


func _build_sim() -> void:
	var loadout := Progress.loadout(b)
	var gstats := GeneralCtl.gear_stats(db, loadout, db.act["general"])
	gstats["hp"] = (float(gstats["hp"]) + 20.0 * Progress.upg(b, "vitality")) * (1.0 + float(heat_fx.get("gen_hp", 0.0)))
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
	gen.setup(sim, db, loadout, str(b.get("gen_class", "warlord")))
	gen.auto_attack = bool(Game.p["settings"].get("auto_attack", touch_mode))
	director = Director.new()
	director.setup(db, sim, region, int(run["seed"]), heroic, heat_fx, float(RunRules.zone_def(db, zone)["hp"]))
	_spawn_barricades()
	render = UnitRender.new()
	world.add_child(render)
	render.setup(sim)
	fx = FxLayer.new()
	fx.sim = sim
	world.add_child(fx)
	_spawn_champions()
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
	var tlp := UIKit.framed("dark", 10)
	tlp.position = Vector2(8, 8)
	tlp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(tlp)
	var tl := VBoxContainer.new()
	tl.add_theme_constant_override("separation", 3)
	tl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tlp.add_child(tl)
	hp_lbl = UIKit.label("General", 16, UIKit.INK)
	tl.add_child(hp_lbl)
	hp_bar = UIKit.bar("red", 18)
	hp_bar.custom_minimum_size.x = 260
	tl.add_child(hp_bar)
	army_lbl = UIKit.label("", 16, UIKit.INK)
	tl.add_child(army_lbl)
	_build_heroes(tl)
	# top centre: phase and objective, boss bar
	var tc := VBoxContainer.new()
	tc.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	tc.position = Vector2(-220, 8)
	tc.custom_minimum_size = Vector2(440, 0)
	tc.add_theme_constant_override("separation", 6)
	tc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(tc)
	var php := UIKit.framed("dark", 8)
	php.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tc.add_child(php)
	var phv := VBoxContainer.new()
	phv.add_theme_constant_override("separation", 0)
	phv.mouse_filter = Control.MOUSE_FILTER_IGNORE
	php.add_child(phv)
	phase_lbl = UIKit.label("", 24, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	phase_lbl.add_theme_font_override("font", UIKit.font("title"))
	phv.add_child(phase_lbl)
	obj_lbl = UIKit.label("", 14, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	obj_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	phv.add_child(obj_lbl)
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
	var trp := UIKit.framed("dark", 8)
	trp.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	trp.position = Vector2(-196, 8)
	trp.custom_minimum_size = Vector2(188, 0)
	trp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(trp)
	var tr := VBoxContainer.new()
	tr.add_theme_constant_override("separation", 4)
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	trp.add_child(tr)
	var row := HBoxContainer.new()
	tr.add_child(row)
	gold_lbl = UIKit.label("0", 18, UIKit.GOLD)
	var gico := UIKit.tex_rect(UIKit.icon("gold"), 2.0)
	gico.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(gico)
	row.add_child(gold_lbl)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(sp)
	row.add_child(UIKit.button("II", _open_menu, 18, Vector2(44, 40)))
	bag_lbl = UIKit.label("", 14, UIKit.DIM)
	tr.add_child(bag_lbl)
	minimap = Control.new()
	minimap.custom_minimum_size = Vector2(170, 150)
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
		add_btn.call(c, c, db.act["commands"][c]["name"], str(k + 1), 27.0, Vector2(-622 + k * 62, -36))
	add_btn.call("stance", "shield", "Line", "T", 27.0, Vector2(-374, -36))
	add_btn.call("champ", "crown", "Champ", "C", 30.0, Vector2(-246, -170))
	btn["champ"].visible = not champs.is_empty()
	btn["champ"].tint = UIKit.GOLD
	btn["champ"].pressed.connect(_champion_ability)
	btn["stance"].pressed.connect(_cycle_stance)
	squad_bar = SquadBar.new()
	bl.add_child(squad_bar)
	squad_bar.position = Vector2(205, -130)
	squad_bar.setup(sim, army["faction"])
	var on_pick := func(si: int) -> void:
		fx.selected_squad = si
		if si >= 0:
			toast("Tap the ground to send that squad. Rally calls everyone back.", Color(0.6, 0.9, 1.0))
	squad_bar.picked.connect(on_pick)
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
		heroes.append({"card": c, "squad": int(sq[ci]), "view": view, "lbl": lbl, "lost": false, "name": hero_names.get(ci, "")})
		if int(sq[ci]) >= 0:
			rings[int(sq[ci])] = db.arar_color(c["r"]) if str(c.get("fin", "")) == "" else Color(0.7, 1.0, 1.0)
	for k in rings:
		fx.hero_squads[k] = rings[k]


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
				_log("%s and the %s fell in %s." % [h["name"], HomeRules.hero_label(db, h["card"], army["faction"]), R["name"]])
	return safe


func _bar(col: Color, sz: Vector2) -> ProgressBar:
	var pb := UIKit.bar("white", sz.y, col.lightened(0.1))
	pb.custom_minimum_size = sz
	return pb


func toast(text: String, col: Color = UIKit.INK) -> void:
	if toast_box == null:
		return
	var l := PanelContainer.new()
	l.add_theme_stylebox_override("panel", UIKit.sbt("chip_dark", 3, Vector4(12, 4, 12, 6)))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var tlb := UIKit.label(text, 16, col, HORIZONTAL_ALIGNMENT_CENTER)
	tlb.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tlb.custom_minimum_size = Vector2(minf(420.0, tlb.get_theme_font("font").get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 4), 0)
	l.add_child(tlb)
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
	# a selected squad goes where you tap or click on the ground
	if state == "play" and squad_bar and squad_bar.selected >= 0:
		var at := Vector2(-1, -1)
		if touch_mode and e is InputEventScreenTouch and e.pressed and e.index != stick.finger:
			at = e.position
		elif not touch_mode and e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			at = e.position
			_order_click = true
		if at.x >= 0.0:
			var wp: Vector2 = get_viewport().get_canvas_transform().affine_inverse() * at
			var gp := Vector2(wp.x, wp.y / FLAT)
			sim.order_squad(squad_bar.selected, gp)
			fx.orders[squad_bar.selected] = gp
			fx.marker(gp, 16.0, Color(0.5, 0.8, 1.0))
			squad_bar.select(-1)
			Sound.sfx("drum", -10.0)
			get_viewport().set_input_as_handled()
			return
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode >= KEY_5 and e.keycode <= KEY_9 and squad_bar:
			var si: int = e.keycode - KEY_5
			if si < sim.army_build["squads"].size():
				squad_bar.select(si if squad_bar.selected != si else -1)
		elif e.keycode == KEY_T:
			_cycle_stance()
		elif e.keycode == KEY_C:
			_champion_ability()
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
		if _order_click and not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
			_order_click = false
		if not _over_hud() and not _order_click:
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


func _cycle_stance() -> void:
	var order := ["line", "wedge", "square", "skirmish"]
	var nxt: String = order[(order.find(sim.stance) + 1) % order.size()]
	sim.set_stance(nxt)
	btn["stance"].label = db.act["stances"][nxt]["name"]
	btn["stance"].queue_redraw()
	toast("%s: %s" % [db.act["stances"][nxt]["name"], db.act["stances"][nxt]["desc"]], Color(0.8, 0.9, 1.0))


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
			"wave":
				toast("%s from the %s! %s" % [ev["name"], Director.dir_name(float(ev["dir"])), ev["hint"]], Color(1, 0.55, 0.35))
				fx.arrow = {"dir": float(ev["dir"]), "t": 6.0}
				if btn.has(ev["counter"]):
					btn[ev["counter"]].pulse(7.0)
				Sound.sfx("horn", -3.0)
				_log("%s came from the %s." % [ev["name"], Director.dir_name(float(ev["dir"]))])
	_sim_events()
	_pois(dt)
	_extraction(dt)
	render.gen_frame = gen.frame
	fx.gen_aim = gen.aim
	fx.charge_ratio = gen.charge_ratio()
	fx.swing_t = gen.swing_t
	var gp := Vector2(sim.pos[0].x, sim.pos[0].y * FLAT)
	cam.position = gp
	if atmos:
		var tod: String = RunRules.zone_def(db, zone)["time"]
		atmos.update(gp, cam.zoom.x, {"day": 0.0, "dusk": 0.35, "night": 0.75}.get(tod, 0.0), Color(1, 1, 1), dt)
	_rival_tick(dt)
	champ_cd = maxf(0.0, champ_cd - dt)
	for si in fx.orders.keys():
		if not sim.squad_order.has(si):
			fx.orders.erase(si)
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
				if ev.get("rival", false):
					_rival_down(ev)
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
			"braced":
				fx.number(ev["pos"], "BRACED", Color(0.7, 0.9, 1.0))
				if sounds < 2:
					Sound.sfx("stamp", -4.0)
					sounds += 1
			"shielded":
				fx.number(ev["pos"], "BLOCKED", Color(0.7, 0.7, 0.8))
			"stagger":
				toast("%s is staggered! Hit it now." % ev["name"], Color(1, 0.9, 0.4))
				Sound.sfx("drum", 0.0)
			"boss_phase":
				var hint := ""
				if str(ev["counter"]) != "":
					hint = " (%s!)" % str(ev["counter"]).to_upper()
					if btn.has(ev["counter"]):
						btn[ev["counter"]].pulse(6.0)
				toast("%s enters phase %d%s" % [ev["name"], int(ev["phase"]), hint], Color(1, 0.4, 0.8))
			"boss_cast":
				var h: String = ev.get("hint", "")
				if h != "" and btn.has(h):
					btn[h].pulse(2.5)
			"barricade":
				fx.marker(ev["pos"], 20.0, Color(1, 0.8, 0.5))
				_log("The army broke through a barricade.")
			"rival_claim":
				_rival_claim(ev["pos"])
			"order":
				pass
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
	return typ in ["chest", "ruins", "caravan", "merchant", "shrine", "rare_pack", "mercs"]


func _interact_name(k: int) -> String:
	if k >= 1000:
		return "Extract"
	return {"chest": "Open", "ruins": "Search", "caravan": "Loot", "merchant": "Trade", "shrine": "Pray", "rare_pack": "Take", "mercs": "Hire"}.get(region["pois"][k]["type"], "Use")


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
		var gk := interact_target - 1000
		var wait := RunRules.gate_wait(db, time, gk, float(heat_fx.get("gate_mult", 1.0)))
		if wait > 0.0:
			toast("This gate is closed. It opens in %ds." % int(ceil(wait)), UIKit.RED)
			return
		extract_i = gk
		extract_p = 0.0
		toast("Hold the gate! Stay close.", Color(0.6, 1, 0.7))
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
		"mercs":
			_open_mercs(poi)
		"rare_pack":
			poi["done"] = true
			loot["sealed"].append(rng.randi())
			(poi["node"] as Sprite2D).visible = false
			toast("A sealed booster! Extract to keep it; it opens next expedition.", Color(0.6, 1, 0.9))
			Sound.sfx("holo")


func _open_chest(poi: Dictionary, odds: String) -> void:
	poi["done"] = true
	chests_opened += 1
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
		var open := RunRules.gate_open(db, time, k, float(heat_fx.get("gate_mult", 1.0)))
		rings.append([p, 60.0, Color(0.4, 1.0, 0.55, 0.7) if open else Color(1.0, 0.35, 0.3, 0.5), extract_p if k == extract_i else 0.0])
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
		extract_i = -1
		extract_p = 0.0
		if zone < RunRules.max_zones(db) - 1:
			_gate_choice()
		else:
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
		obj_lbl.text = "Holding the gate... %d%%" % int(extract_p * 100.0)
	else:
		var open_n := 0
		for k in region["extracts"].size():
			if RunRules.gate_open(db, time, k, float(heat_fx.get("gate_mult", 1.0))):
				open_n += 1
		obj_lbl.text = "Zone %d/%d  %s  Gates open: %d/%d (green on the map)" % [zone + 1, RunRules.max_zones(db), R["name"], open_n, region["extracts"].size()]
		if not contract.is_empty():
			obj_lbl.text += "\nContract: " + str(contract["desc"])
	if squad_bar:
		squad_bar.refresh()
	if btn.has("champ") and not champs.is_empty():
		btn["champ"].set_cooldown(champ_cd / float(db.act["collection"]["champion"]["cd"]))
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
	minimap.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.03, 0.02, 0.05, 0.75))
	minimap.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.05, 0.03, 0.08), false, 2.0)
	minimap.draw_rect(Rect2(Vector2(2, 2), sz - Vector2(4, 4)), Color(0.35, 0.3, 0.45), false, 1.0)
	var k := sz.x / sim.world_size.x
	for poi in region["pois"]:
		if poi["done"]:
			continue
		var c := {"chest": UIKit.GOLD, "nest": UIKit.RED, "merchant": UIKit.BLUE, "shrine": Color(0.9, 0.9, 1), "ruins": Color(1, 0.6, 0.3),
			"caravan": Color(0.8, 0.6, 0.4), "ambush": Color(0.7, 0.7, 0.7), "rare_pack": Color(0.4, 1, 0.9)}.get(poi["type"], Color.WHITE) as Color
		minimap.draw_rect(Rect2(poi["pos"] * k - Vector2(2, 2), Vector2(4, 4)), c)
	for ek in region["extracts"].size():
		var e: Vector2 = region["extracts"][ek]
		minimap.draw_circle(e * k, 4.0, Color(0.4, 1, 0.5) if RunRules.gate_open(db, time, ek, float(heat_fx.get("gate_mult", 1.0))) else Color(1, 0.35, 0.3))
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
	if not contract.is_empty():
		v.add_child(UIKit.label("Contract: %s" % contract["desc"], 15, Color(0.8, 0.9, 1.0)))
	var toggle_aa := func() -> void:
		gen.auto_attack = not gen.auto_attack
		Game.p["settings"]["auto_attack"] = gen.auto_attack
		_close_overlay()
		_open_menu()
	var aa := UIKit.button("Auto-attack: %s" % ("on" if gen.auto_attack else "off"), toggle_aa, 17)
	v.add_child(aa)
	v.add_child(UIKit.style(UIKit.button("Resume", _close_overlay, 24), "primary"))
	v.add_child(UIKit.button("Fullscreen", func(): UIKit.toggle_fullscreen(), 20))
	v.add_child(UIKit.style(UIKit.button("Abandon expedition (counts as a death)", func(): _close_overlay(); _finish(false), 18), "danger"))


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
		"loot": loot, "army": army, "region": region["region"], "started": sim.start_soldiers, "survivors": sim.soldiers_alive(),
		"squad_alive": _squad_alive(), "zone": zone + 1, "contract": contract, "journal": journal,
		"champions": run.get("champions", []), "champ_alive": _champ_alive(), "insured": run.get("insured", false)}
	_log(("Extracted with %d soldiers." % sim.soldiers_alive()) if extracted else "The general fell. The army scattered.")
	result["contract_done"] = RunRules.contract_done(contract, {"elites": int(sim.stats["elites"]), "bosses": boss_ids.size(),
		"chests": chests_opened, "zone": zone + 1, "soldiers": sim.soldiers_alive(), "time": time, "extracted": extracted})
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
	for ch in summary["champs_home"]:
		lines.append("Champion %s comes home." % ch["name"])
	for ch in summary["champs_lost"]:
		lines.append("Champion %s is lost." % ch["name"])
	lines.append("Deepest zone: %d of %d" % [zone + 1, RunRules.max_zones(db)])
	if not contract.is_empty():
		lines.append("Contract: %s (%s)" % [contract["desc"], "done! +%d gold and a sealed booster" % int(contract["reward"]) if result["contract_done"] and extracted else "not done"])
	var lab := UIKit.label("\n".join(lines), 17, UIKit.INK)
	lab.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(lab)
	var jl := UIKit.label("Journal:\n" + "\n".join(journal.slice(maxi(0, journal.size() - 6))), 13, UIKit.DIM)
	jl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(jl)
	v.add_child(UIKit.label("The army is spent either way. Open new boosters at home.", 14, UIKit.DIM))
	v.add_child(UIKit.style(UIKit.button("Return home", func(): ended.emit(summary), 24), "primary"))


# ------------------------------------------------------------------ zones: extract now, or push deeper
func _gate_choice() -> void:
	state = "menu"
	var v := _overlay()
	var nz := zone + 1
	var Z := RunRules.zone_def(db, nz)
	v.add_child(UIKit.label("The gate is held", 30, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	var heroes_safe := _hero_tick()
	var info := UIKit.label("Extract now and bank everything (%d gold, %d items, %d of %d heroes alive).\nOr push on: zone %d of %d is %s, with loot x%.1f, tougher monsters and better boosters." % [
		int(loot["gold"]), loot["items"].size(), heroes_safe, heroes.size(), nz + 1, RunRules.max_zones(db), Z["time"], float(Z["loot"])], 16, UIKit.INK)
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(info)
	v.add_child(UIKit.style(UIKit.button("Extract now", func(): _close_overlay(); _finish(true), 22), "good"))
	for opt in RunRules.route_options(db, int(b["level"]), int(run["seed"]), nz):
		var Rg: Dictionary = db.act["regions"][opt["region"]]
		var feat: String = db.act["run"]["features"][opt["feature"]]
		var o: Dictionary = opt
		v.add_child(UIKit.button("Push on to %s: %s" % [Rg["name"], feat], func(): _close_overlay(); _next_zone(o), 17))


func _next_zone(opt: Dictionary) -> void:
	zone += 1
	var rid: String = opt["region"]
	R = db.act["regions"][rid]
	region = RegionGen.generate(db, rid, int(run["seed"]) + zone * 1013, {"feature": opt["feature"], "no_merchant": heat_fx["no_merchant"]})
	_set_loot_mult()
	var old_t := director.t
	var old_wave := director.next_wave
	_build_world()
	sim.change_map(region)
	director = Director.new()
	director.setup(db, sim, region, int(run["seed"]) + zone, heroic, heat_fx, float(RunRules.zone_def(db, zone)["hp"]))
	director.t = old_t
	director.next_wave = old_wave
	director.hunter_spawned = true
	boss_spawned = false
	boss_idx = -1
	extract_i = -1
	extract_p = 0.0
	rival_spawned = false
	cam.limit_right = int(sim.world_size.x)
	cam.limit_bottom = int(sim.world_size.y * FLAT)
	cam.position = Vector2(sim.pos[0].x, sim.pos[0].y * FLAT)
	cam.reset_smoothing()
	_spawn_barricades()
	_apply_zone_env()
	Sound.music(R["music"])
	Sound.sfx("horn", -2.0)
	toast("Zone %d: %s. Loot x%.1f." % [zone + 1, R["name"], float(RunRules.zone_def(db, zone)["loot"])], UIKit.GOLD)
	_log("Pushed on into %s (zone %d)." % [R["name"], zone + 1])
	state = "play"


func _apply_zone_env() -> void:
	var tod: String = RunRules.zone_def(db, zone)["time"]
	weather = RunRules.weather_for(db, region["region"], int(run["seed"]), zone)
	sim.set_weather(weather, tod == "night")
	var tnt: Array = R["tint"]
	var base := Color(float(tnt[0]), float(tnt[1]), float(tnt[2])) * (0.78 if UIKit.lights_on() else 1.0)
	var dark := {"day": 1.0, "dusk": 0.78, "night": 0.55}.get(tod, 1.0) as float
	if not UIKit.lights_on():
		dark = lerpf(1.0, dark, 0.5)
	canvas_mod.color = Color(base.r * dark, base.g * dark, base.b * dark * (1.15 if tod == "night" else 1.0), 1.0)
	if light:
		light.energy = 0.9 if tod == "day" else 1.4
	if atmos:
		atmos.set_weather(weather)
		atmos.set_region(str(db.act["run"]["styles"].get(region["region"], "marsh")))
	if tod == "night":
		# glowing caches only show themselves at night
		for poi in region["pois"]:
			if poi["type"] == "chest" and not poi["done"]:
				poi["type"] = "rare_pack"
				var spr: Sprite2D = poi["node"]
				spr.texture = UIKit.lit_tex("res://assets/gen/props/ground_pack.png")
				spr.hframes = 1
				spr.offset = Vector2(0, -8)
				spr.modulate = Color(1.2, 1.2, 1.5)
				break
	var wname: String = db.act["run"]["weather_fx"].get(weather, {}).get("name", weather)
	if weather != "clear" or tod != "day":
		toast("%s, %s." % [tod.capitalize(), wname.to_lower()], Color(0.8, 0.85, 1.0))


func _spawn_barricades() -> void:
	for p in region.get("barricades", []):
		sim.spawn_monster("barricade", p, {"hp": director.hp_mult})


# ------------------------------------------------------------------ the rival general
func _rival_tick(dt: float) -> void:
	var RV: Dictionary = db.act["run"]["rival"]
	if not rival_spawned and zone + 1 >= int(RV["from_zone"]) and time > 20.0:
		rival_spawned = true
		var at: Vector2 = region["boss"]
		var fids: Array = db.factions_a.keys()
		var fid: String = fids[rng.randi() % fids.size()]
		var ri := sim.spawn_monster("rival", sim._unstick(at + Vector2(0, 80)), {"hp": director.hp_mult, "rival_hp": float(RV["hp"])})
		for k in int(RV["escort"]):
			var cls: String = db.factions_a[fid]["units"][k % db.factions_a[fid]["units"].size()]["cls"]
			if db.units_a[cls].get("siege", false) or cls == "elephant":
				cls = "infantry"
			sim.spawn_enemy_soldier(fid, cls, sim._unstick(sim.pos[ri] + Vector2(rng.randf_range(-30, 30), rng.randf_range(-30, 30))), director.hp_mult)
		toast("A rival general with the %s is after the same caches!" % db.factions_a[fid]["name"], Color(1, 0.5, 0.4))
		_log("A rival general marched in with the %s." % db.factions_a[fid]["name"])
	if not rival_spawned:
		return
	_rival_t -= dt
	if _rival_t > 0.0:
		return
	_rival_t = 2.0
	var ri := -1
	for i in sim.n:
		if sim.alive[i] == 1 and (sim.flags[i] & BattleSim.F_RIVAL):
			ri = i
	if ri < 0:
		return
	var best := 1e9
	sim.rival_has_goal = false
	for poi in region["pois"]:
		if poi["done"] or not (poi["type"] in ["chest", "rare_pack", "ruins"]):
			continue
		var d := sim.pos[ri].distance_to(poi["pos"])
		if d < best:
			best = d
			sim.rival_goal = poi["pos"]
			sim.rival_has_goal = true


func _rival_claim(p: Vector2) -> void:
	for poi in region["pois"]:
		if not poi["done"] and (poi["pos"] as Vector2).distance_to(p) < 30.0:
			poi["done"] = true
			(poi["node"] as Sprite2D).modulate = Color(0.4, 0.3, 0.3)
			toast("The rival general looted a %s before you!" % str(poi["type"]).replace("_", " "), UIKit.RED)
			_log("The rival beat us to a %s." % str(poi["type"]).replace("_", " "))
			return


func _rival_down(ev: Dictionary) -> void:
	var RV: Dictionary = db.act["run"]["rival"]
	loot["gold"] = float(loot["gold"]) + float(RV["gold"]) * loot_mult
	loot["sealed"].append(rng.randi())
	toast("The rival general falls! Their sealed booster is yours.", UIKit.GOLD)
	_log("We cut down the rival general and took their booster.")
	Sound.sfx("victory")


# ------------------------------------------------------------------ mercenaries
func _open_mercs(poi: Dictionary) -> void:
	state = "menu"
	var M: Dictionary = db.act["run"]["mercs"]
	if not poi.has("offer"):
		var fids: Array = db.factions_a.keys()
		fids.sort()
		var fid: String = fids[rng.randi() % fids.size()]
		var u: Dictionary = db.factions_a[fid]["units"][0]
		poi["offer"] = {"f": fid, "cls": u["cls"], "name": u["name"], "n": rng.randi_range(int(M["count"][0]), int(M["count"][1])),
			"cost": int(rng.randi_range(int(M["cost"][0]), int(M["cost"][1])) * float(RunRules.zone_def(db, zone)["loot"]))}
	var o: Dictionary = poi["offer"]
	var v := _overlay()
	v.add_child(UIKit.label("Mercenary Camp", 28, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	var t := UIKit.label("%d %s of the %s will fight for you for %d gold (paid from what you carry). They're sellswords: they won't settle in your village." % [
		int(o["n"]), o["name"], db.factions_a[o["f"]]["name"], int(o["cost"])], 16, UIKit.INK)
	t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(t)
	var hire := UIKit.style(UIKit.button("Hire them", func(): _hire(poi), 20), "primary")
	hire.disabled = float(loot["gold"]) < float(o["cost"])
	v.add_child(hire)
	v.add_child(UIKit.button("Leave", _close_overlay, 18))


func _hire(poi: Dictionary) -> void:
	var o: Dictionary = poi["offer"]
	if float(loot["gold"]) < float(o["cost"]):
		return
	loot["gold"] = float(loot["gold"]) - float(o["cost"])
	var fake := {"faction": o["f"], "cards": [{"k": "faction", "f": o["f"], "r": "common", "fin": ""},
		{"k": "unit", "cls": o["cls"], "name": o["name"], "n": int(o["n"]), "r": "uncommon", "fin": ""}]}
	var sq: Dictionary = ArmyGen.build(db, fake)["squads"][0]
	sq["merc"] = true
	sq["fid"] = o["f"]
	sim.add_squad(sq, o["f"])
	squad_bar.rebuild()
	poi["done"] = true
	(poi["node"] as Sprite2D).modulate = Color(0.5, 0.5, 0.5)
	toast("%d mercenaries join the march." % int(o["n"]), UIKit.GOLD)
	_log("Hired %d %s at a mercenary camp." % [int(o["n"]), o["name"]])
	Sound.sfx("coin")
	_close_overlay()


# ------------------------------------------------------------------ champions (heroes risked from the village)
func _spawn_champions() -> void:
	var C: Dictionary = db.act["collection"]["champion"]
	for ch in run.get("champions", []):
		var card: Dictionary = ch.get("card", {})
		var cls: String = str(card.get("cls", ch["cls"]))
		if cls == "" or not db.units_a.has(cls):
			cls = ch["cls"]
		var fake := {"faction": ch["f"], "cards": [{"k": "faction", "f": ch["f"], "r": "common", "fin": ""},
			{"k": "unit", "cls": cls, "name": ch["name"], "n": 1, "r": ch["r"], "fin": ch.get("fin", "")}]}
		var sq: Dictionary = ArmyGen.build(db, fake)["squads"][0]
		var star := 1.0 + float(C["star_bonus"]) * (int(ch.get("stars", 1)) - 1)
		sq["hp"] = float(sq["hp"]) * float(C["hp"]) * star
		sq["dmg"] = float(sq["dmg"]) * float(C["dmg"]) * star
		sq["n"] = 1
		sq["fid"] = ch["f"]
		sq["champion"] = int(ch["id"])
		var si := sim.add_squad(sq, ch["f"])
		var unit := -1
		for i in sim.n:
			if sim.squad[i] == si and sim.team[i] == 0:
				unit = i
		if unit >= 0:
			sim.scl[unit] = float(C["scale"])
			sim.tint[unit] = Color(1.25, 1.15, 0.8)
		champs.append({"res": ch, "unit": unit, "si": si})
		fx.hero_squads[si] = UIKit.GOLD
		_log("Champion %s marched with the army." % ch["name"])


func _champ_alive() -> Array:
	var out: Array = []
	for c in champs:
		if int(c["unit"]) >= 0 and sim.alive[int(c["unit"])] == 1:
			out.append(int(c["res"]["id"]))
	return out


func _champion_ability() -> void:
	if champs.is_empty() or champ_cd > 0.0 or state != "play":
		return
	champ_cd = float(db.act["collection"]["champion"]["cd"])
	var AB: Dictionary = db.act["collection"]["champion_abilities"]
	for c in champs:
		var u := int(c["unit"])
		if u < 0 or sim.alive[u] == 0:
			continue
		var r: String = c["res"]["r"]
		var a: Dictionary = AB.get(r, AB["other"])
		var p := sim.pos[u]
		match str(a["kind"]):
			"nova", "echo":
				for j in sim.units_in(p, float(a["r"]), 1):
					sim.damage(j, float(a["dmg"]) * (1.0 + 0.15 * (int(c["res"].get("stars", 1)) - 1)), u, true)
				if a["kind"] == "echo":
					for j in range(1, sim.n):
						if sim.alive[j] == 0 and sim.team[j] == 0 and not (sim.flags[j] & (BattleSim.F_SPECTRAL | BattleSim.F_GONE)) and sim.pos[j].distance_to(p) < float(a["r"]):
							sim._revive(j, 0.5)
			"cry":
				sim.add_buff("dmg", 6.0, 0.3)
			"heal":
				for j in sim.units_in(p, float(a["r"]), 0):
					sim.hp[j] = minf(sim.mhp[j], sim.hp[j] + sim.mhp[j] * 0.25)
		fx.boom(p, float(a["r"]), 9)
		toast("%s: %s!" % [c["res"]["name"], a["name"]], UIKit.GOLD)
	Sound.sfx("horn", -2.0)
