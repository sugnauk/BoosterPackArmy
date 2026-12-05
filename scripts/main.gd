extends Node
## Routes between the title menu (the hub: scripts/hub.gd) and a deck run.
## Web-only preview hooks (never touch the save): ?demo=pack (the deck booster opening), and the
## layout previews ?demo=plan, ?demo=fight, ?demo=globe, ?demo=cards (plan and fight take &wave=N for a campaign
## stage and &boss=N for that stage's boss squadron, &crowd=N for N companies on the board (&mine=S: of stage S's army)
## and &nosel=1 for no selection; fight takes &slow=N and &ff=S for captures; globe takes &won=N: the first N stages
## conquered), ?demo=army3d&stage=N (a stage's whole army as 3D models); &units=sprite|3d picks how battle units are drawn;
## ?demo=binder: a well-thumbed Binder (&page=<id>, &sheet=N)
## plan and fight take &weather=storm|rain|snow|blizzard|fog|sand|ash|leaves and fight &abil=1|<id> (&every=S) and &ult=S
## (the enemy abilities, see below)
## &hon=1 on cards, pack, plan (and binder) shows cards with honours (CardFinish.showcase)
## ?test=N: a level test run at wave N (LevelTest; &build=1: build the army yourself), never saved; the title's
## "Level test" button opens the same from a picker (LevelPicker)

var current: Node
var portrait_layer: CanvasLayer


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	UIKit.install(get_tree())
	get_tree().root.content_scale_factor = float(Game.p["settings"].get("ui_scale", 1.0)) * UIKit.auto_scale()
	if OS.has_feature("web"):
		var q := str(JavaScriptBridge.eval("location.search", true))
		if q.contains("demo="):
			_demo(q)
			return
		var tqm := RegEx.create_from_string("[?&]test=(\\d+)").search(q)
		if tqm:
			# [level test] ?test=N: straight into a test run at wave N (&build=1: build the army yourself)
			_build_portrait_guard()
			start_test(clampi(int(tqm.get_string(1)), 1, 200), not q.contains("build=1"))
			return
	show_screen()
	_build_portrait_guard()


## Phones held upright get a "turn sideways" card and the game pauses until they do.
func _build_portrait_guard() -> void:
	portrait_layer = CanvasLayer.new()
	portrait_layer.layer = 100
	portrait_layer.process_mode = Node.PROCESS_MODE_ALWAYS
	portrait_layer.visible = false
	add_child(portrait_layer)
	var bg := ColorRect.new()
	bg.color = Color(0.04, 0.03, 0.03)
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
	phone.add_theme_stylebox_override("panel", UIKit.box(Color(0.1, 0.09, 0.09), UIKit.EDGE, 6, 18, 0))
	v.add_child(phone)
	v.add_child(UIKit.label("Turn your phone sideways", 64, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Booster Pack Army is played in landscape.", 40, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))


var _beat_ms := 0


var demo_slow := false  # a demo flag slowed the clock on purpose (the watchdog leaves its time scale be)
var _last_d := 0.0
var _bad_d := 0  # frames whose time wasn't a number or was below zero
var end_watch: EndWatch


var _prev_us := 0


func _process(_d: float) -> void:
	_last_d = _d
	var us := Time.get_ticks_usec()
	if _prev_us > 0:
		EndWatch.real_d = (us - _prev_us) / 1000000.0  # (the frame's wall-clock time, beside the engine's)
	_prev_us = us
	if not is_finite(_d) or _d < 0.0:
		_bad_d += 1
	var now := Time.get_ticks_msec()  # (real time: a frame time stuck at zero can't hold the watchdog off)
	if now - _beat_ms >= 500:
		_beat_ms = now
		_watch()
		if OS.has_feature("web"):
			_heartbeat()
	if portrait_layer == null:
		return
	var sz := get_viewport().get_visible_rect().size
	var upright := sz.y > sz.x * 1.05
	if upright != portrait_layer.visible:
		portrait_layer.visible = upright
		get_tree().paused = upright


## The fight's watchdog (DeckField.watchdog): a fight that should be running never sits still; and the portrait guard's
## pause never outlives the portrait view, nor a time scale of zero the frame.
func _watch() -> void:
	if get_tree().paused and (portrait_layer == null or not portrait_layer.visible):
		get_tree().paused = false
		push_warning("watchdog: the tree was paused with no portrait guard up")
	if not demo_slow and (not is_finite(Engine.time_scale) or Engine.time_scale < 0.05):
		push_warning("watchdog: the time scale was %s; set back to 1" % str(Engine.time_scale))
		Engine.time_scale = 1.0  # (a clock slowed to nothing holds every timer and the wave's end for ever)
	var ds := current as DeckScreen
	if ds != null and is_instance_valid(ds.field):
		ds.field.watchdog(ds.overlay != null)
		if end_watch == null:
			end_watch = EndWatch.new()
			add_child(end_watch)
		end_watch.check(ds, _last_d, _bad_d)


## The web watchdog's heartbeat (web/shell.template.html): the main loop's frame, and the field's when a run is on
## (its state, whether it is paused, an overlay up, the tree paused by the portrait guard), so a fight that stops moving
## while the page still draws is reported on screen.
func _heartbeat() -> void:
	var B := {"m": Engine.get_process_frames(), "tp": get_tree().paused, "port": portrait_layer != null and portrait_layer.visible}
	var ds := current as DeckScreen
	if ds != null and is_instance_valid(ds.field):
		B["st"] = ds.field.state
		B["ff"] = ds.field.frames_run
		B["bt"] = snappedf(ds.field.t - ds.field.intro_t, 0.001)  # the fight's clock: the opening move, then the battle
		B["it"] = snappedf(ds.field.intro_t, 0.01)
		B["rs"] = ds.run.state
		B["cam"] = ds.field.cam_state
		B["tl"] = snappedf(ds.tally_t, 0.01)
		B["ticks"] = ds.field.sim.frame if ds.field.sim != null else -1
		B["fp"] = ds.field.paused
		B["ov"] = ds.overlay != null
		B["wd"] = ds.field.last_watch  # the fight watchdog's last finding (DeckField.watchdog)
	JavaScriptBridge.eval("window.bpaBeat=%s" % JSON.stringify(B), true)


func show_screen() -> void:
	if current:
		current.queue_free()
		current = null
	var hub := Hub.new()
	hub.start_run.connect(_start_run)
	hub.start_test.connect(start_test)
	current = hub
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


# ------------------------------------------------------------------ [level test]
var _test_saved: Variant = null  # the profile as it was before the test (put back when it ends)


## A test run at wave w (LevelTest): saving muted and the profile kept aside, so nothing it does survives it.
func start_test(w: int, auto: bool) -> void:
	if _test_saved == null:
		_test_saved = Game.p.duplicate(true)
		Game.muted_saves = true
	if current:
		current.queue_free()
		current = null
	if not bool(KingLook.ensure(Data, Game.p["bpa"]).get("created", false)):
		var k := KingLook.random(Data, 3)  # (a test needs a king: a stand-in, not kept)
		k["created"] = true
		Game.p["bpa"]["king"] = k
	var d := DeckScreen.new(randi() % 1000000)
	d.process_mode = Node.PROCESS_MODE_PAUSABLE
	d.test_wave = w
	d.ended.connect(func(): end_test.call_deferred(false))
	d.test_next.connect(_test_next.bind(w, auto))
	current = d
	add_child(d)
	await get_tree().process_frame
	await get_tree().process_frame
	if is_instance_valid(d) and current == d:
		LevelTest.prepare(d, w, auto)


func _test_next(kind: String, w: int, auto: bool) -> void:
	if kind == "retry":
		start_test.call_deferred(w, auto)
	elif kind == "next":
		start_test.call_deferred(w + 1, auto)
	else:
		end_test.call_deferred(true)


## The test is over: the profile back as it was, saving on again, the title (with the picker open again: picker).
func end_test(picker: bool) -> void:
	if _test_saved != null:
		Game.p = _test_saved
		_test_saved = null
		Game.muted_saves = false
	show_screen()
	if picker and current is Hub:
		(current as Hub).open_level_test.call_deferred()


func _demo(q: String) -> void:
	Game.muted_saves = true
	if q.contains("hills=1"):
		Terrain3D.units_follow_ground = true  # preview: the play area's rolling hills, units standing on them
	var layer := CanvasLayer.new()
	add_child(layer)
	var bg := ColorRect.new()
	bg.color = Color(0.04, 0.03, 0.03)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.add_child(bg)
	if q.contains("demo=binder"):
		layer.queue_free()
		_demo_binder(q)
		return
	if q.contains("demo=model3d") or q.contains("demo=army3d") or q.contains("demo=king3d"):
		layer.queue_free()
		_demo_model3d(q)
		return
	if q.contains("demo=card3d"):
		# four honours cards in 3D (the inspector's view) with their live dioramas, swaying
		var ids := [["hoplite", "rare", "holo"], ["war_chariot", "epic", "fullart"], ["cataphract", "legendary", "rainbow"],
			["praetorian", "legendary", "gold"]]
		var vs := get_viewport().get_visible_rect().size
		var ch := minf(vs.y * 0.8, vs.x / 4.0 / Card3DView.MARGIN * 168.0 / 120.0)
		for i in ids.size():
			var c := DeckCards.make(Data, "recruit", ids[i][0], 0, ids[i][1])
			c["hon"] = ids[i][2]
			var cw := ch * 120.0 / 168.0
			var r := Rect2(Vector2(vs.x / 4.0 * (i + 0.5) - cw / 2.0, (vs.y - ch) / 2.0), Vector2(cw, ch))
			if Card3DView.available():
				layer.add_child(Card3DView.new().setup(c, r))
		print("demo card3d: available=%s" % Card3DView.available())
		return
	if q.contains("demo=kingrow"):
		# one random general (&seed=N) three times, as the creator shows him: at rest, marching, striking (&slow=N)
		var srm := RegEx.create_from_string("seed=(\\d+)").search(q)
		var kr := KingLook.random(Data, int(srm.get_string(1)) if srm else 3)
		var row := HBoxContainer.new()
		row.alignment = BoxContainer.ALIGNMENT_CENTER
		row.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		layer.add_child(row)
		for c in [Units3D.IDLE, Units3D.WALK, Units3D.ATTACK]:
			var kv := KingPixelView.new(Vector2i(300, 360), 1.75)
			kv.yaw = -0.5
			kv.clip = c
			row.add_child(KingPixelView.rect(kv, 1.0))
			kv.show_look(Data, kr)
		var slr := RegEx.create_from_string("slow=(\\d+)").search(q)
		if slr:
			demo_slow = true
			Engine.time_scale = 1.0 / float(slr.get_string(1))
		print("demo kingrow: %s" % KingLook.full_name(kr))
		return
	if q.contains("demo=kingmaker"):
		# the King creator over a random general (&seed=N)
		layer.queue_free()
		var skm := RegEx.create_from_string("seed=(\\d+)").search(q)
		var kk := KingLook.random(Data, int(skm.get_string(1)) if skm else 3)
		Game.p["bpa"]["king"] = kk
		var kc := KingCreator.new()
		add_child(kc)
		return
	if q.contains("demo=plan") or q.contains("demo=fight") or q.contains("demo=globe"):
		# layout previews: the deck planning screen (a company selected), a battle, or the globe
		layer.queue_free()
		# [abilities/weather demo] &weather=storm|rain|snow|blizzard|fog|sand|ash|leaves|clear forces the battle's weather;
		# &abil=1 makes every enemy company cast its ability every few seconds (&abil=<id>: all cast that one, &every=S),
		# &ult=S fires the boss's ultimate S seconds in (with &boss=N or a boss stage)
		var wxm := RegEx.create_from_string("weather=([a-z]+)").search(q)
		if wxm:
			Engine.set_meta("weather", wxm.get_string(1))
		var abm := RegEx.create_from_string("abil=([a-z_0-9]+)").search(q)
		var ulm := RegEx.create_from_string("ult=([0-9.]+)").search(q)
		if abm or ulm:
			var evm := RegEx.create_from_string("every=([0-9.]+)").search(q)
			var AD := {"every": float(evm.get_string(1)) if evm else 3.0}
			if abm and abm.get_string(1) != "1":
				AD["only"] = abm.get_string(1)
			if ulm:
				AD["ult"] = float(ulm.get_string(1))
			AD["follow"] = not q.contains("follow=0")  # the camera leans in on each cast (&follow=0: it doesn't)
			Engine.set_meta("abil_demo", AD)
		# [/abilities/weather demo]
		if not Game.p["bpa"].has("king") or not Game.p["bpa"]["king"].get("created", false):
			var k := KingLook.random(Data, 3)
			k["created"] = true
			Game.p["bpa"]["king"] = k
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
			ds.run.wins = ds.run.wave - 1  # as if the run had won its way there
		var bm := RegEx.create_from_string("boss=(\\d+)").search(q)
		if bm and not ds.run.skin(int(bm.get_string(1))).is_empty():
			var bw := int(bm.get_string(1))
			var lc := DeckCards.make(Data, "commander", str(ds.run.skin(bw)["fid"]), 0, "legendary")
			lc["skin"] = CampaignAges.skin_of(bw)  # the army's art id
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
						cc["skin"] = CampaignAges.skin_of(mine)
				cc["split"] = 1000 + k
				ds.run.place(ds.run.add_card(cc), t)
				k += 1
		if q.contains("hon=1") and ds.run.stacks.size() > 0:
			# &hon=1: the selected company is a Valour card with the Fire finish
			var hc3: Dictionary = CardFinish.showcase(Data)[6]
			ds.run.stacks[0]["card"]["hon"] = hc3["hon"]
			ds.run.stacks[0]["card"]["val"] = true
			ds.run.stacks[0]["card"]["id"] = hc3["id"]
			ds.run.stacks[0]["card"]["r"] = hc3["r"]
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
				demo_slow = true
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
		# both galleries wrap to the screen's width (a phone held sideways gets fewer cards a row) and scroll
		var flow := _card_gallery(layer)
		if q.contains("hon=1"):
			# every honour once (CardFinish.showcase)
			var hc := CardFinish.showcase(Data)
			var hk := clampf((flow.custom_minimum_size.x - 14.0) / 2.0 / 60.0, 1.4, 2.4)
			for i in hc.size():
				flow.add_child(DeckCardView.new().setup(hc[i], hk, true))
			return
		var gk := clampf((flow.custom_minimum_size.x - 14.0) / 2.0 / 60.0, 1.4, 2.6)
		for i in 8:
			flow.add_child(DeckCardView.new().setup(cards[mini(i, 6)], gk, i < 7))
		return
	if q.contains("demo=style"):
		layer.queue_free()
		add_child(StyleBoard.new())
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
			# (a new run starts without a pack in hand now: open a Mythic pack instead)
			ds2.run.pending.append({"kind": "mythic"})
			ds2._open_pack_flow()
			return
		pk["offers"][1]["r"] = "rare"
		pk["offers"][2]["r"] = "epic"
		pk["offers"][3]["r"] = "mythic"
		if q.contains("hon=1"):
			# &hon=1: the pack holds cards with honours (CardFinish.showcase)
			var hc2 := CardFinish.showcase(Data)
			var pick := [1, 6, 2, 13, 9, 3, 7]
			for i in pk["offers"].size():
				pk["offers"][i] = hc2[pick[i % pick.size()]]
				pk["offers"][i]["age"] = 2
		ds2.pack_seq_total = 0
		ds2._reveal(pk)
		return


## ?demo=binder: the Binder over the title, a seeded collection in it (&page=<id> opens that page, &sheet=N turns N
## sheets; &hon=1 adds cards with honours).
func _demo_binder(q: String) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var R := ["common", "common", "uncommon", "rare", "epic", "legendary", "mythic"]
	for rid in Data.deck_rec["units"]:
		if rng.randf() < 0.6:
			BinderRules.add(Game.p, DeckCards.make(Data, "recruit", str(rid), 0, R[rng.randi() % R.size()]))
	for pg in ["army_troy", "army_achaea", "army_egypt", "army_sparta"]:
		for s in BinderRules.page_def(pg).get("slots", []):
			if pg == "army_troy" or rng.randf() < 0.45:
				var c := Binder.slot_card(str(s), R[rng.randi() % R.size()])
				if not c.is_empty():
					BinderRules.add(Game.p, c)
	if q.contains("hon=1"):
		for hc in CardFinish.showcase(Data):
			BinderRules.add(Game.p, hc)
	var hub := Hub.new()
	add_child(hub)
	var pm := RegEx.create_from_string("page=([a-z_0-9]+)").search(q)
	var bn := hub.open_binder(pm.get_string(1) if pm else "")
	var sm := RegEx.create_from_string("sheet=(\\d+)").search(q)
	for i in (int(sm.get_string(1)) if sm else 0):
		await get_tree().create_timer(0.5).timeout
		bn.flip(1)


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


## ?demo=king3d: twelve random generals (King3D), four by three, at rest (&clip=walk|attack|mix, &seed=N for another
## twelve, &n=N for fewer), on stage 1's field seen by the battle camera.
func _demo_kings(q: String, f: DeckField, c: Vector3) -> void:
	var sdm := RegEx.create_from_string("seed=(\\d+)").search(q)
	var s0 := int(sdm.get_string(1)) if sdm else 100
	var nm := RegEx.create_from_string("[?&]n=(\\d+)").search(q)
	var n := int(nm.get_string(1)) if nm else 12
	var cm := RegEx.create_from_string("clip=(\\w+)").search(q)
	var clip := cm.get_string(1) if cm else "idle"
	var crowd := ModelCrowd.new()
	f.world3d.add_child(crowd)
	var cols := mini(n, 4)
	for i in n:
		var k := KingLook.random(Data, s0 + i)
		var key := King3D.key(Data, k)
		var x := c.x + (i % cols - (cols - 1) / 2.0) * 1.7
		var z := c.z - 1.5 + (i / cols) * 2.0
		var cl := Units3D.IDLE
		if clip == "walk" or (clip == "mix" and i % 3 == 1):
			cl = Units3D.WALK
		elif clip == "attack" or (clip == "mix" and i % 3 == 2):
			cl = Units3D.ATTACK
		crowd.add(key, Vector3(x, f.hill_h(x, z), z), 0.3, 1.0, cl, Color.WHITE, i * 0.21)
		print("demo king3d %d: %s %s | %s" % [i, KingLook.full_name(k), k.get("era", ""), " ".join(King3D.CATS.map(func(ct): return "%s=%s" % [ct, k[ct]]))])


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
		demo_slow = true
		Engine.time_scale = 1.0 / float(sm.get_string(1))  # for frame-by-frame captures in slow browsers
	if q.contains("demo=king3d"):
		_demo_kings(q, f, c)
		return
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


## The cards demo's gallery: a scrolling flow that wraps the cards to the screen's width.
func _card_gallery(layer: CanvasLayer) -> HFlowContainer:
	var vs := get_viewport().get_visible_rect().size
	var sc := ScrollContainer.new()
	sc.name = "Gallery"
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	sc.position = Vector2.ZERO
	sc.size = vs
	layer.add_child(sc)
	var m := MarginContainer.new()
	for side in ["left", "right", "top", "bottom"]:
		m.add_theme_constant_override("margin_" + side, 24 if vs.x >= 700.0 else 12)
	sc.add_child(m)
	var flow := HFlowContainer.new()
	flow.add_theme_constant_override("h_separation", 14)
	flow.add_theme_constant_override("v_separation", 20)
	flow.custom_minimum_size = Vector2(vs.x - (48.0 if vs.x >= 700.0 else 24.0), 0)
	m.add_child(flow)
	get_viewport().size_changed.connect(func() -> void:
		var v2 := get_viewport().get_visible_rect().size
		sc.size = v2
		flow.custom_minimum_size.x = v2.x - (48.0 if v2.x >= 700.0 else 24.0))
	return flow
