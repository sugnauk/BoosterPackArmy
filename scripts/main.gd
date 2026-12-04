extends Node
## Routes between the Town (the hub), a deck run and a Town raid.
## Web-only preview hooks (never touch the save): ?demo=pack (the deck booster opening), and the
## layout previews ?demo=plan, ?demo=fight, ?demo=globe, ?demo=cards (plan and fight take &wave=N for a campaign
## stage and &boss=N for that stage's boss squadron, &crowd=N for N companies on the board (&mine=S: of stage S's army)
## and &nosel=1 for no selection; fight takes &slow=N and &ff=S for captures; globe takes &won=N: the first N stages
## conquered), ?demo=army3d&stage=N (a stage's whole army as 3D models); &units=sprite|3d picks how battle units are drawn;
## (?demo=town&era=N and ?demo=binder: see scripts/town/town_demo.gd)
## plan and fight take &weather=storm|rain|snow|blizzard|fog|sand|ash|leaves and fight &abil=1|<id> (&every=S) and &ult=S
## (the enemy abilities, see below)
## &hon=1 on cards, pack, plan (and binder) shows cards with honours (CardFinish.showcase)

var current: Node
var portrait_layer: CanvasLayer
var splash: CanvasLayer
var sound_btn: Button  # the title's Sound toggle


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
	UIKit.key_art_backdrop(splash)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	splash.add_child(root)
	UIKit.region(root, "battle")  # the title's buttons: slate glass with the gold call to action
	# the logo where the web loader has it (the upper sky), the actions low over the army
	var top := VBoxContainer.new()
	top.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	top.anchor_top = 0.07
	top.add_theme_constant_override("separation", 2)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(top)
	# tools/gen_logo.py: drawn 1:1 on desktop; at 2/3 on phones (the canvas stretches to fill a small screen, so 1:1
	# filled a third of it) and on short screens, still whole art pixels
	var logo := UIKit.tex_rect(UIKit.tex("res://assets/gen/ui/logo.png"), 1.0)
	logo.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	top.add_child(logo)
	var phone := OS.has_feature("mobile") or OS.has_feature("web_android") or OS.has_feature("web_ios")
	var fit := func():
		logo.custom_minimum_size = logo.texture.get_size() * (2.0 / 3.0 if phone or root.size.y < 560.0 else 1.0)
	root.resized.connect(fit)
	fit.call()
	top.add_child(UIKit.label("Every pack is an army. Build it, lead it, bring it home.", 22, UIKit.BONE, HORIZONTAL_ALIGNMENT_CENTER))
	# one big MARCH (straight into a run), an icon dock either side: the Town, the King, Records | Settings, Fullscreen, Sound
	var h := HBoxContainer.new()
	h.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	h.offset_top = -148
	h.offset_bottom = -52
	h.grow_horizontal = Control.GROW_DIRECTION_BOTH
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 10)
	root.add_child(h)
	h.add_child(_dock_btn("Town", "home", _start.bind("")))
	h.add_child(_dock_btn("King", "crown", _start.bind("general")))
	h.add_child(_dock_btn("Records", "scroll", _start.bind("records")))
	var march := UIKit.style(UIKit.button("MARCH", _start.bind("march"), 44, Vector2(360, 92)), "cta")
	march.name = "Play"
	march.add_theme_font_override("font", UIKit.font("title"))
	march.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(march)
	h.add_child(_dock_btn("Settings", "disk", _start.bind("settings")))
	h.add_child(_dock_btn("Fullscreen", "eye", _fullscreen))
	sound_btn = _dock_btn("Sound", "rally", _toggle_sound)
	h.add_child(sound_btn)
	_show_sound()
	var ver := UIKit.label(UIKit.version() + "   ·   Tip: on iPhone, tap Share, then Add to Home Screen, to play fullscreen.", 14, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	ver.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	ver.offset_top = -34
	root.add_child(ver)
	UIKit.slam_in(logo, 0.35, "")


## A square dock button on the title: an icon over a small label.
func _dock_btn(text: String, ic: String, cb: Callable) -> Button:
	var b := UIKit.button("", cb, 13, Vector2(76, 76))
	b.name = "Dock" + text
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var vb := VBoxContainer.new()
	vb.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vb.alignment = BoxContainer.ALIGNMENT_CENTER
	vb.add_theme_constant_override("separation", 2)
	vb.name = "V"
	vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var icr := UIKit.tex_rect(UIKit.icon(ic), 2.0)
	icr.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	vb.add_child(icr)
	var l := UIKit.label(text, 13, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	l.name = "Text"
	vb.add_child(l)
	b.add_child(vb)
	return b


func _sound_on() -> bool:
	var S: Dictionary = Game.p["settings"]
	return bool(S.get("music", true)) or bool(S.get("sfx", true))


## The dock's Sound button: music and effects both off, or both back on (the same switches as Settings).
func _toggle_sound() -> void:
	var on := not _sound_on()
	Game.p["settings"]["music"] = on
	Game.p["settings"]["sfx"] = on
	Game.save()
	Sound.refresh_music()
	if on:
		UIKit.sfx("click")
	_show_sound()


func _show_sound() -> void:
	if sound_btn == null:
		return
	var on := _sound_on()
	sound_btn.get_node("V/Text").text = "Sound" if on else "Muted"
	sound_btn.modulate = Color(1, 1, 1) if on else Color(0.62, 0.62, 0.66)


func _fullscreen() -> void:
	var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)


## Leave the title: "march" starts a run, a Camp tab ("general", "records", "settings") opens over the Town, "" is the Town.
func _start(to: String) -> void:
	Engine.set_meta("splashed", true)
	get_tree().paused = false
	Sound.refresh_music()
	UIKit.sfx("horn", -8.0)
	var sp := splash
	splash = null
	sound_btn = null
	UIKit.ink_burn(get_tree(), func(): sp.queue_free(), 0.7)
	var tv := current as TownView
	if tv == null:
		return
	if to == "march":
		tv._play()
	elif to != "":
		tv._open_camp(to)


func show_screen() -> void:
	if current:
		current.queue_free()
		current = null
	# [town hub] the Town is the hub (scripts/town/town_view.gd): Play starts a deck run; a raid starts a defence battle
	var tv := TownView.new()
	tv.start_run.connect(_start_run)
	tv.raid_start.connect(_start_town_raid)
	current = tv
	# [/town hub]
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


## [town power] Demos: &town=N gives the profile a veteran Town in era N (a barracks, that era's guard and ability;
## &tabil=<id> equips another, &tabil2=<id> a second).
func _demo_town(q: String) -> void:
	var tm := RegEx.create_from_string("town=(\\d+)").search(q)
	if tm == null:
		return
	var era := clampi(int(tm.get_string(1)), 1, TownRules.eras().size() - 1)
	TownRules.ensure(Game.p, Time.get_unix_time_from_system())
	var T := TownRules.town(Game.p)
	T["era"] = era
	if TownRules.count_type(Game.p, "barracks") == 0:
		T["buildings"].append({"id": 9990, "type": "barracks", "level": 1, "era": era, "x": 5, "y": 5, "spent": 0, "damaged": false})
	TownRules.set_guard(Game.p, str(TownRules.era_def(era)["id"]))
	var ids: Array = [str(TownRules.era_def(era)["ability"]["id"])]
	var am := RegEx.create_from_string("tabil=([a-z_]+)").search(q)
	if am:
		ids = [am.get_string(1)]
	var am2 := RegEx.create_from_string("tabil2=([a-z_]+)").search(q)
	if am2:
		ids.append(am2.get_string(1))
	TownRules.equip(Game.p, ids)


## [town hub] A defence raid on the Town: a short battle on the deck engine (scripts/town/town_raid.gd), then back.
func _start_town_raid(raid: Dictionary) -> void:
	if current:
		current.queue_free()
	var r := TownRaid.new().setup(raid)
	r.ended.connect(func(_res): show_screen.call_deferred())
	r.process_mode = Node.PROCESS_MODE_PAUSABLE
	current = r
	add_child(r)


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
	if q.contains("demo=town") or q.contains("demo=binder"):
		layer.queue_free()
		TownDemo.run(self, q)  # [town hub] ?demo=town&era=N, ?demo=binder (scripts/town/town_demo.gd)
		return
	if q.contains("demo=model3d") or q.contains("demo=army3d") or q.contains("demo=king3d"):
		layer.queue_free()
		_demo_model3d(q)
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
		# layout previews: the deck planning screen (scouted, a company selected), a battle, or the globe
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
		_demo_town(q)  # [town power] &town=N: a veteran Town's guard and ability in the battle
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
			ds.field.auto_abil = not q.contains("abilauto=0")  # [town power] fire the king's abilities by hand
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
	if q.contains("demo=raid"):
		# [town power] a defence raid on the Town: ?demo=raid&era=N (default 6; &wait=1 shows the call to arms first)
		layer.queue_free()
		if not Game.p["bpa"].has("king") or not Game.p["bpa"]["king"].get("created", false):
			var kr := KingLook.random(Data, 3)
			kr["created"] = true
			Game.p["bpa"]["king"] = kr
		var erm := RegEx.create_from_string("era=(\\d+)").search(q)
		var era := int(erm.get_string(1)) if erm else 6
		_demo_town("town=%d" % era)
		var RD: Dictionary = TownRules.data()["raids"]
		var raid := {"at": 1.0, "deadline": 1e12, "era": era, "stage": int(TownRules.era_def(era)["gate"][0]),
			"troops": int(RD["troops"][0]) + int(RD["troops"][1]) * era}
		TownRules.town(Game.p)["raid"] = raid
		var rb := TownRaid.new().setup(raid, 3)
		if not q.contains("wait=1"):
			rb.autostart = 0.6
		add_child(rb)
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
