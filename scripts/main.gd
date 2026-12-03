extends Node
## Routes between the village and the running expedition.
## Web-only preview hooks (never touch the save): ?demo=pack (the deck booster opening), ?demo=oldpack, ?demo=battle, and the
## layout previews ?demo=plan, ?demo=fight, ?demo=home, ?demo=globe, ?demo=cards (plan and fight take &wave=N for a campaign
## stage and &boss=N for that stage's boss squadron, &crowd=N for N companies on the board (&mine=S: of stage S's army)
## and &nosel=1 for no selection; fight takes &slow=N and &ff=S for captures; globe takes &won=N: the first N stages
## conquered), ?demo=army3d&stage=N (a stage's whole army as 3D models); &units=sprite|3d picks how battle units are drawn

var current: Node
var portrait_layer: CanvasLayer
var splash: CanvasLayer


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	UIKit.install(get_tree())
	get_tree().root.content_scale_factor = float(Game.p["settings"].get("ui_scale", 1.0)) * UIKit.auto_scale()
	if OS.has_feature("web"):
		var q := str(JavaScriptBridge.eval("location.search", true))
		if q.contains("demo="):
			_demo(q)
			return
	show_screen()
	_build_portrait_guard()
	if OS.has_feature("web") and not Engine.has_meta("splashed"):
		_build_splash()


## Phones held upright get a "turn sideways" card and the game pauses until they do.
func _build_portrait_guard() -> void:
	portrait_layer = CanvasLayer.new()
	portrait_layer.layer = 100
	portrait_layer.process_mode = Node.PROCESS_MODE_ALWAYS
	portrait_layer.visible = false
	add_child(portrait_layer)
	var bg := ColorRect.new()
	bg.color = Color(0.06, 0.05, 0.08)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	portrait_layer.add_child(bg)
	var v := VBoxContainer.new()
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 30)
	portrait_layer.add_child(v)
	var phone := Panel.new()
	phone.custom_minimum_size = Vector2(220, 120)
	phone.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	phone.add_theme_stylebox_override("panel", UIKit.box(Color(0.15, 0.12, 0.1), UIKit.GOLD, 6, 18, 0))
	v.add_child(phone)
	v.add_child(UIKit.label("Turn your phone sideways", 64, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Booster Pack Army is played in landscape.", 40, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))


func _process(_d: float) -> void:
	if portrait_layer == null:
		return
	var sz := get_viewport().get_visible_rect().size
	var upright := sz.y > sz.x * 1.05
	if upright != portrait_layer.visible:
		portrait_layer.visible = upright
		get_tree().paused = upright or splash != null


## A title card on the web: the first tap unlocks audio and can go fullscreen.
func _build_splash() -> void:
	get_tree().paused = true
	splash = CanvasLayer.new()
	splash.layer = 90
	splash.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(splash)
	var bg := ColorRect.new()
	bg.color = Color(0.05, 0.04, 0.07, 1.0)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	splash.add_child(bg)
	splash.add_child(UIKit.backdrop())
	var v := VBoxContainer.new()
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 14)
	splash.add_child(v)
	# a line-up from the roster
	var parade := HBoxContainer.new()
	parade.alignment = BoxContainer.ALIGNMENT_CENTER
	parade.add_theme_constant_override("separation", 6)
	v.add_child(parade)
	# one of each era: cavalry, elephants, chariots, a T. rex, a cyclops, a mammoth, a titan robot
	for u in ["macedon_0", "carthage_0", "egypt_0", "cretaceous_0", "olympian_0", "mammoth_0", "machine_0", "martian_1"]:
		var path := "res://assets/gen/deck/%s.png" % u
		if not ResourceLoader.exists(path):
			continue
		var t: Texture2D = UIKit.tex(path)
		var a := AtlasTexture.new()
		a.atlas = t
		a.region = Rect2(0, 0, t.get_height(), t.get_height())
		var tr := UIKit.tex_rect(a, 3.0)
		tr.size_flags_vertical = Control.SIZE_SHRINK_END
		parade.add_child(tr)
	var title := UIKit.label("BOOSTER PACK ARMY", 86, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	title.add_theme_font_override("font", UIKit.font("title"))
	title.add_theme_constant_override("outline_size", 14)
	title.add_theme_constant_override("shadow_offset_x", 5)
	title.add_theme_constant_override("shadow_offset_y", 5)
	v.add_child(title)
	var rule := UIKit.divider()
	rule.custom_minimum_size.x = 520
	rule.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(rule)
	v.add_child(UIKit.label("Every pack is an army. Build it, lead it, bring it home.", 22, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 16)
	row.add_child(UIKit.style(UIKit.button("Play", _start.bind(false), 28, Vector2(220, 80)), "primary"))
	row.add_child(UIKit.button("Play fullscreen", _start.bind(true), 24, Vector2(260, 80)))
	v.add_child(row)
	v.add_child(UIKit.label(UIKit.version(), 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Tip: on iPhone, tap Share, then Add to Home Screen, to play fullscreen.", 16, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))


func _start(fullscreen: bool) -> void:
	if fullscreen:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	Engine.set_meta("splashed", true)
	get_tree().paused = false
	Sound.refresh_music()
	splash.queue_free()
	splash = null


func show_screen() -> void:
	if current:
		current.queue_free()
		current = null
	var bpa: Dictionary = Game.p["bpa"]
	if bpa["run"] is Dictionary:
		var f := Field.new(bpa["run"])
		f.ended.connect(func(_s): show_screen.call_deferred())
		current = f
	else:
		# home: the live village with the camp menu as its side panel (the deckbuilder and the expedition both start from its Play tab; the old card-battle mode is retired)
		var h := Home.new()
		h.deploy.connect(func(_r): show_screen.call_deferred())
		h.raid_start.connect(_start_raid)
		h.start_run.connect(_start_run)
		current = h
	current.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(current)


func _start_run(sd: int) -> void:
	if current:
		current.queue_free()
	var d := DeckScreen.new(sd)
	d.ended.connect(func(): show_screen.call_deferred())
	d.process_mode = Node.PROCESS_MODE_PAUSABLE
	current = d
	add_child(d)


func _start_raid() -> void:
	if current:
		current.queue_free()
	var r := Raid.new()
	r.ended.connect(func(): show_screen.call_deferred())
	r.process_mode = Node.PROCESS_MODE_PAUSABLE
	current = r
	add_child(r)


func _on_set_out(army_ids: Array, pack_uids: Array, daily: bool = false) -> void:
	Game.start_expedition(army_ids, pack_uids, GameState.daily_seed() if daily else randi(), daily)
	show_screen.call_deferred()


func _demo(q: String) -> void:
	Game.muted_saves = true
	var layer := CanvasLayer.new()
	add_child(layer)
	var bg := ColorRect.new()
	bg.color = Color(0.1, 0.08, 0.12)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.add_child(bg)
	if q.contains("demo=model3d") or q.contains("demo=army3d"):
		layer.queue_free()
		_demo_model3d(q)
		return
	if q.contains("demo=plan") or q.contains("demo=fight") or q.contains("demo=home") or q.contains("demo=globe"):
		# layout previews: the deck planning screen (scouted, a company selected), a battle, or the home menu
		layer.queue_free()
		if not Game.p["bpa"].has("king") or not Game.p["bpa"]["king"].get("created", false):
			var k := KingLook.random(Data, 3)
			k["created"] = true
			Game.p["bpa"]["king"] = k
		if q.contains("demo=home"):
			var h := Home.new()
			add_child(h)
			return
		var ds := DeckScreen.new(4242)
		add_child(ds)
		await get_tree().process_frame
		await get_tree().process_frame
		ds._close_overlay()
		var p := ds.run.pack if not ds.run.pack.is_empty() else ds.run.open_pack()
		if not p.is_empty():
			ds.run.keep(0)
			ds.run.keep(1)
			ds.run.close_pack()
		ds.run.gold = 30
		# &wave=N: preview a campaign stage's army; &boss=N: field that stage's boss and squadron (from their pack)
		var wm := RegEx.create_from_string("wave=(\\d+)").search(q)
		if wm:
			ds.run.wave = int(wm.get_string(1))
		var bm := RegEx.create_from_string("boss=(\\d+)").search(q)
		if bm and not ds.run.skin(int(bm.get_string(1))).is_empty():
			var bw := int(bm.get_string(1))
			var lc := DeckCards.make(Data, "commander", str(ds.run.skin(bw)["fid"]), 0, "legendary")
			lc["skin"] = bw
			lc["n"] = DeckCards.troops_per_card(Data, lc)
			var bsid := ds.run.add_card(lc)
			for t in ds.run.board.tiles():
				if ds.run.board.is_free(t) and ds.run.place(bsid, t):
					break
		# &crowd=N: a crowded board, N varied companies (default 40) packed round the middle of the front, a few gaps
		var crm := RegEx.create_from_string("crowd=(\\d+)").search(q)
		if crm:
			var mnm := RegEx.create_from_string("mine=(\\d+)").search(q)
			var mine := int(mnm.get_string(1)) if mnm else 0
			var want := int(crm.get_string(1))
			want = 40 if want <= 1 else want
			var ids: Array = []
			for uid in Data.deck_rec["units"]:
				if ResourceLoader.exists("res://assets/gen/deck/rec_%s.png" % uid):
					ids.append(uid)
			var bd := ds.run.board
			var free: Array = []
			for t in bd.tiles():
				if bd.is_free(t):
					free.append(t)
			var mid := Vector2i(bd.cols / 2, 0)
			free.sort_custom(func(a, b): return absi(a.x - mid.x) * 2 + a.y * 3 < absi(b.x - mid.x) * 2 + b.y * 3)
			var k := 0
			for t in free:
				if k >= want:
					break
				if (t.x * 3 + t.y * 5) % 7 == 0:
					continue  # leave a few gaps
				var cc := DeckCards.make(Data, "recruit", str(ids[(k * 7) % ids.size()]), 0, ["common", "rare", "epic"][k % 3])
				if mine > 0:
					# &mine=N: the companies are stage N's army (in their 3D models where they have them)
					var SKm: Dictionary = ds.run.skin(mine)
					cc = DeckCards.make(Data, "faction", str(SKm["fid"]), k % 5, ["common", "rare", "epic"][k % 3])
					cc["stage"] = mine
					if ds.run.has_art(mine):
						cc["skin"] = mine
				cc["split"] = 1000 + k
				ds.run.place(ds.run.add_card(cc), t)
				k += 1
		ds.run.scout()
		ds._changed()
		if ds.run.stacks.size() > 0 and not q.contains("nosel=1"):
			ds._select(int(ds.run.stacks[0]["sid"]))
		if q.contains("demo=globe"):
			var gm := RegEx.create_from_string("won=(\\d+)").search(q)
			for w in range(1, (int(gm.get_string(1)) if gm else 0) + 1):
				ds.run.conquered[w] = true
				ds.run.at_stage = w
			ds.run.wave = int(ds.run.open_stages()[0])
			ds._open_globe(false)
		if q.contains("demo=fight"):
			ds.field.autopilot = true
			ds._start_wave()
			ds._tally_done()
			# captures in slow browsers: &slow=N runs the clock N times slower, &ff=S skips S seconds of the battle
			var slm := RegEx.create_from_string("slow=(\\d+)").search(q)
			if slm:
				Engine.time_scale = 1.0 / float(slm.get_string(1))
			var ffm := RegEx.create_from_string("ff=(\\d+)").search(q)
			if ffm:
				for k in int(float(ffm.get_string(1)) / 0.05):
					ds.field._process(0.05)
		# layout previews report the frame rate to the browser console (for performance checks)
		var tm := Timer.new()
		tm.wait_time = 2.0
		tm.autostart = true
		tm.timeout.connect(func(): print("demo FPS %d (process %.1f ms, %d primitives, %d draw calls, %d units, 3D %s)" % [
			Engine.get_frames_per_second(), Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0,
			int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
			int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
			ds.field.sim.n if ds.field and ds.field.sim else 0, Units3D.enabled()]))
		add_child(tm)
		return
	# the wave-end cinematics: ?demo=clear, clearboss, campaign, death, armylost (&at=T freezes at T s, &slow=N)
	var cine := RegEx.create_from_string("demo=(clear|clearboss|campaign|death|armylost)(&|$)").search(q)
	if cine:
		layer.queue_free()
		_demo_cinematic(q, cine.get_string(1))
		return
	if q.contains("demo=cards"):
		# the trading-card gallery: one card per rarity from every kind of source, and the card back; &design=vintage|
		# royal|neon|crystal picks the design (default vintage), &live=1 makes every card live
		var R: Array = ["common", "uncommon", "rare", "epic", "legendary", "mythic", "secret"]
		var fids: Array = Data.deck_f.keys()
		var rids: Array = Data.deck_rec["units"].keys()
		DeckCardView.force_design = "vintage"
		for dn in ["vintage", "royal", "neon", "crystal"]:
			if q.contains("design=" + dn):
				DeckCardView.force_design = dn
		var cards := [DeckCards.make(Data, "recruit", str(rids[0]), 0, R[0]), DeckCards.make(Data, "faction", str(fids[3]), 1, R[1]),
			DeckCards.make(Data, "basic", str(Data.deck_run["basics"].keys()[2]), 0, R[2]), DeckCards.make(Data, "faction", str(fids[40]), 4, R[3]),
			DeckCards.make(Data, "commander", str(fids[12]), 0, R[4]), DeckCards.make(Data, "monster", str(Data.deck_m.keys()[1]), 0, R[5]),
			DeckCards.make(Data, "recruit", str(rids[7]), 0, R[6])]
		if q.contains("live=1"):
			for c in cards:
				c["live"] = true
		var gk := 2.6
		for i in 8:
			var cv := DeckCardView.new().setup(cards[mini(i, 6)], gk, i < 7)
			cv.position = Vector2(60 + (i % 4) * 300, 24 + (i / 4) * 350)
			layer.add_child(cv)
		return
	if q.contains("demo=pack"):
		# the deck booster opening, with an Epic and a Mythic inside so every celebration shows
		layer.queue_free()
		if not Game.p["bpa"].has("king") or not Game.p["bpa"]["king"].get("created", false):
			var k2 := KingLook.random(Data, 3)
			k2["created"] = true
			Game.p["bpa"]["king"] = k2
		var ds2 := DeckScreen.new(4242)
		add_child(ds2)
		await get_tree().process_frame
		await get_tree().process_frame
		ds2._close_overlay()
		var pk: Dictionary = ds2.run.pack
		if pk.is_empty():
			return
		pk["offers"][1]["r"] = "rare"
		pk["offers"][2]["r"] = "epic"
		pk["offers"][3]["r"] = "mythic"
		ds2.pack_seq_total = 0
		ds2._reveal(pk)
		return
	if q.contains("demo=oldpack"):
		# Find a seed with both a foil and a holo, so every finish shows.
		var army := {}
		for s in 400:
			army = PackRules.open_pack(Data, {"f": "frost", "tier": "night", "seed": 1000 + s}, 1)
			var fins := {}
			for c in army["cards"]:
				fins[c["fin"]] = true
			if fins.has("foil") and fins.has("holo"):
				break
		var pv := PackView.new()
		layer.add_child(pv)
		pv.open(army, "frost", "night")
		pv.finished.connect(func(): get_tree().reload_current_scene())
	else:
		var mine := PackRules.starter_army(Data, 1, 3)
		mine["cards"][0]["lead"] = true
		mine["cards"][1]["fin"] = "foil"
		mine["cards"][2]["fin"] = "holo"
		mine["cards"][1]["sc"] = 2
		var other := PackRules.open_pack(Data, {"f": "kiln", "tier": "camp", "seed": 77}, 500)
		other["boss"] = "thorns"
		var opts := {"night": true, "terrain": "kiln", "ambush": "player", "boss": "thorns", "enemy_bonus": 1}
		var br := BattleRules.new()
		br.setup(Data, [mine], other, 4, opts)
		var bv := BattleView.new()
		layer.add_child(bv)
		bv.open(br, "Kettle-Jaw's war-camp (demo)", {"armies": [mine], "enemy": other, "opts": opts})
		bv.finished.connect(func(_o): get_tree().reload_current_scene())


## A real battle on autopilot, ended on cue (the enemy routed, or the king struck down) so the cinematic plays.
func _demo_cinematic(q: String, which: String) -> void:
	if not Game.p["bpa"].has("king") or not Game.p["bpa"]["king"].get("created", false):
		var k := KingLook.random(Data, 3)
		k["created"] = true
		Game.p["bpa"]["king"] = k
	WaveCinematic.verbose = true
	WaveCinematic.force_kind = {"clear": "", "clearboss": "boss", "campaign": "campaign", "death": "king", "armylost": "army"}[which]
	var am := RegEx.create_from_string("at=([0-9.]+)").search(q)
	if am:
		WaveCinematic.hold_at = float(am.get_string(1))
	var sm := RegEx.create_from_string("slow=([0-9.]+)").search(q)
	if sm:
		WaveCinematic.speed = 1.0 / maxf(1.0, float(sm.get_string(1)))
	var ds := DeckScreen.new(4242)
	add_child(ds)
	await get_tree().process_frame
	await get_tree().process_frame
	ds._close_overlay()
	var p := ds.run.pack if not ds.run.pack.is_empty() else ds.run.open_pack()
	if not p.is_empty():
		ds.run.keep(0)
		ds.run.keep(1)
		ds.run.close_pack()
	if which == "clearboss":
		for w in range(2, 40):
			if ds.run.is_boss_wave(w):
				ds.run.wave = w
				break
	ds._changed()
	ds.field.autopilot = true
	ds._start_wave()
	ds._tally_done()
	while ds.field.state != "battle":
		await get_tree().process_frame
	await get_tree().create_timer(2.5).timeout
	var sim := ds.field.sim
	if which in ["death", "armylost"]:
		sim._kill(0, 0, false)
	else:
		for i in sim.n:
			if sim.team[i] == 1 and sim.alive[i] == 1:
				sim._kill(i, 0, false)


## ?demo=army3d&stage=N (or ?demo=model3d): stage N's whole army as 3D models (data/deck/units3d.json), one column
## per unit, boss last: at rest, marching and striking, on that stage's battlefield, seen by the battle camera
## (&dist=N and &pitch=DEG change it: planning uses pitch 52; &slow=N runs the clock N times slower, for captures).
func _demo_model3d(q: String) -> void:
	var stm := RegEx.create_from_string("(?:stage|wave)=(\\d+)").search(q)
	var stage := int(stm.get_string(1)) if stm else 1
	var ds := DeckScreen.new(4242)
	add_child(ds)
	await get_tree().process_frame
	await get_tree().process_frame
	ds._close_overlay()
	ds.run.wave = stage
	ds.run.scout()
	ds._changed()
	for k in 3:
		await get_tree().process_frame
	var f: DeckField = ds.field
	var dm := RegEx.create_from_string("dist=(\\d+)").search(q)
	var c := f.cam.target + Vector3(0, 0, -3.0)
	var pm := RegEx.create_from_string("pitch=(\\d+)").search(q)
	f._plan_goal = [c, float(dm.get_string(1)) if dm else DeckField.BATTLE_DIST,
		deg_to_rad(float(pm.get_string(1))) if pm else DeckField.BATTLE_PITCH]
	var sm := RegEx.create_from_string("slow=(\\d+)").search(q)
	if sm:
		Engine.time_scale = 1.0 / float(sm.get_string(1))  # for frame-by-frame captures in slow browsers
	var fid := Units3D.faction_for_level(stage)
	if fid == "":
		print("demo army3d: stage %d has no 3D models yet" % stage)
		return
	var units: Array = Units3D.index()["factions"][fid]["units"]
	var crowd := ModelCrowd.new()
	f.world3d.add_child(crowd)
	var gap := 1.5
	for k in units.size():
		var key := "%s/%s" % [fid, units[k]]
		var x := c.x + (k - (units.size() - 1) / 2.0) * gap
		for r in 3:
			var z := c.z - 1.6 + r * 1.7
			crowd.add(key, Vector3(x, f.hill_h(x, z), z), 0.35, 1.0, [Units3D.IDLE, Units3D.WALK, Units3D.ATTACK][r], Color.WHITE, k * 0.13)
	print("demo army3d: stage %d, %s, %d units" % [stage, fid, units.size()])
