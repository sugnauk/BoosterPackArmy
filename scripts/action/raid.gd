class_name Raid
extends Node2D
## A raid on the village: your residents defend in a short real-time battle. You can't steer the captain, but you
## command the defenders (Rally, Charge, Hold, Retreat). Win for loot; lose and a building burns for a day.

signal ended

const FLAT := 0.75
var db: DataDB
var b: Dictionary
var sim: BattleSim
var render: UnitRender
var fx: FxLayer
var cam: Camera2D
var wave := 0
var wave_t := 3.0
var waves := 3
var strength := 10.0
var state := "play"
var hud: CanvasLayer
var info: Label
var btn := {}
var rng := RandomNumberGenerator.new()
var defenders := 0


func _ready() -> void:
	db = Data
	b = Game.p["bpa"]
	var V: Dictionary = b["village"]
	strength = float(V["raid"].get("strength", 10.0))
	waves = int(db.act["home"]["raids"]["waves"])
	rng.seed = int(Time.get_unix_time_from_system())
	var S := 50
	var blocked := PackedByteArray()
	blocked.resize(S * S)
	for k in S:
		blocked[k] = 1
		blocked[(S - 1) * S + k] = 1
		blocked[k * S] = 1
		blocked[k * S + S - 1] = 1
	var map := {"w": S, "h": S, "tile": 16, "blocked": blocked}
	var ground := Node2D.new()
	add_child(ground)
	var ts := TileSet.new()
	ts.tile_size = Vector2i(16, 12)
	var src := TileSetAtlasSource.new()
	src.texture = UIKit.tex("res://assets/gen/tiles_flat.png")
	src.texture_region_size = Vector2i(16, 12)
	for row in src.texture.get_height() / 12:
		for col in 4:
			src.create_tile(Vector2i(col, row))
	ts.add_source(src, 0)
	var tm := TileMapLayer.new()
	tm.tile_set = ts
	ground.add_child(tm)
	for y in S:
		for x in S:
			var d := Vector2(x - S / 2.0, y - S / 2.0).length()
			tm.set_cell(Vector2i(x, y), 0, Vector2i((x * 7 + y * 3) & 3, 11 if d < 3.0 else 10))
	var center := Vector2(S * 8, S * 8)
	# a ring of houses around the square
	for k in 10:
		var a := float(k) / 10.0 * TAU
		var hs := Sprite2D.new()
		hs.texture = UIKit.tex("res://assets/gen/buildings/house_marsh.png")
		hs.offset = Vector2(0, -hs.texture.get_height() / 2.0)
		var p := center + Vector2(cos(a), sin(a)) * 150.0
		hs.position = Vector2(p.x, p.y * FLAT)
		ground.add_child(hs)
	sim = BattleSim.new(db, map, rng.randi())
	sim.setup_army({"squads": [], "doctrine": {}, "mods": {}, "ability": "levy", "faction": "militia"}, center, {"hp": 1600.0, "armor": 0.3, "speed": 0.0})
	# defenders: guards first, then heroes, then everyone else, grouped by faction and class
	var res: Array = V["residents"].duplicate()
	res.sort_custom(func(x, y):
		var gx: int = 2 if x["job"] == "guard" else (1 if x.get("hero", false) else 0)
		var gy: int = 2 if y["job"] == "guard" else (1 if y.get("hero", false) else 0)
		return gx > gy)
	res = res.slice(0, int(db.act["home"]["raids"]["max_defenders"]))
	var groups := {}
	for r in res:
		var key: String = r["f"] + "|" + r["cls"]
		if not groups.has(key):
			groups[key] = []
		groups[key].append(r)
	for key in groups:
		var g: Array = groups[key]
		var r0: Dictionary = g[0]
		var fake := {"faction": r0["f"], "cards": [{"k": "faction", "f": r0["f"], "r": "common", "fin": ""},
			{"k": "unit", "cls": r0["cls"], "name": r0["cls"], "n": g.size(), "r": r0["r"], "fin": ""}]}
		var sq: Dictionary = ArmyGen.build(db, fake)["squads"][0]
		sq["fid"] = r0["f"]
		sim.add_squad(sq, r0["f"])
	defenders = sim.soldiers_alive()
	sim.update_flow(center)
	render = UnitRender.new()
	add_child(render)
	render.setup(sim)
	fx = FxLayer.new()
	fx.sim = sim
	add_child(fx)
	cam = Camera2D.new()
	cam.position = Vector2(center.x, center.y * FLAT)
	cam.zoom = Vector2(1.8, 1.8)
	add_child(cam)
	_hud()
	Sound.music("music_battle")
	Sound.sfx("horn")


func _hud() -> void:
	hud = CanvasLayer.new()
	hud.layer = 10
	add_child(hud)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(root)
	info = UIKit.label("", 22, UIKit.GOLD)
	info.position = Vector2(16, 10)
	root.add_child(info)
	var tip := UIKit.label("Your villagers defend the square. Command them; the captain holds the banner.", 15, UIKit.INK)
	tip.position = Vector2(16, 44)
	root.add_child(tip)
	var br := Control.new()
	br.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	br.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(br)
	var cmds := ["rally", "charge", "hold", "retreat"]
	for k in cmds.size():
		var c: String = cmds[k]
		var t := TouchButton.new().setup(c, db.act["commands"][c]["name"], str(k + 1), 34.0)
		t.position = Vector2(-90 - k * 80, -90)
		br.add_child(t)
		btn[c] = t
		t.pressed.connect(_cmd.bind(c))


func _cmd(c: String) -> void:
	var j := sim.nearest(sim.pos[0], 600.0, 1)
	sim.command(c, sim.pos[j] if j >= 0 else sim.pos[0])
	Sound.sfx("drum", -6.0)


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.keycode >= KEY_1 and e.keycode <= KEY_4:
		_cmd(["rally", "charge", "hold", "retreat"][e.keycode - KEY_1])


func _process(delta: float) -> void:
	if state != "play":
		return
	var dt := minf(delta, 0.05)
	wave_t -= dt
	if wave_t <= 0.0 and wave < waves:
		wave += 1
		wave_t = 22.0
		var R: Dictionary = db.act["home"]["raids"]
		var n := rng.randi_range(int(R["per_wave"][0]), int(R["per_wave"][1])) + int(strength / 8.0)
		var side := rng.randf() * TAU
		var pool := ["bog_lurker", "dire_wolf", "iron_crab", "lantern_toad"]
		for k in n:
			var at := sim.pos[0] + Vector2.RIGHT.rotated(side + rng.randf_range(-0.5, 0.5)) * rng.randf_range(300, 360)
			sim.spawn_monster(pool[rng.randi() % pool.size()], sim._unstick(at), {"hp": 0.8 + strength / 40.0})
		Sound.sfx("horn", -4.0)
	sim.step(dt)
	if Engine.get_process_frames() % 20 == 0:
		sim.update_flow(sim.pos[0])
	for ev in sim.events:
		if ev["k"] == "boom":
			fx.boom(ev["pos"], float(ev["r"]), int(ev["kind"]))
	sim.events.clear()
	info.text = "Raid: wave %d of %d   Defenders %d/%d   Monsters %d" % [wave, waves, sim.soldiers_alive(), defenders, sim.monsters_alive()]
	if wave >= waves and sim.monsters_alive() == 0:
		_end(true)
	elif sim.soldiers_alive() == 0 or sim.general_dead:
		_end(false)


func _end(won: bool) -> void:
	state = "done"
	var out := HomeRules.raid_result(db, b, won, Time.get_unix_time_from_system())
	Game.save()
	Sound.sfx("victory" if won else "defeat")
	var dim := UIKit.dimmer(0.6)
	hud.add_child(dim)
	var cc := CenterContainer.new()
	cc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud.add_child(cc)
	var p := PanelContainer.new()
	cc.add_child(p)
	var v := VBoxContainer.new()
	v.custom_minimum_size = Vector2(460, 0)
	p.add_child(v)
	v.add_child(UIKit.label("RAID REPELLED" if won else "THE RAIDERS GOT THROUGH", 30, UIKit.GREEN if won else UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER))
	var msg := ("+%d gold, +%d salvage from the raiders' loot." % [int(out.get("gold", 0)), int(out.get("salvage", 0))]) if won else \
		("The %s burned and will stand idle for a day. Nobody was killed." % db.act["home"]["buildings"][out["burned"]]["name"])
	var l := UIKit.label(msg, 17, UIKit.INK)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(l)
	v.add_child(UIKit.style(UIKit.button("Back to the village", func(): ended.emit(), 22), "primary"))
