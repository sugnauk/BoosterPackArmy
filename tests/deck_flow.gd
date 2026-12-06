extends Node
## Drives the real deckbuilder screens: the title -> MARCH -> booster (keep 2) -> place -> wave -> report -> ... -> end -> the King's camp.
##   godot --headless --path . res://tests/deck_flow.tscn

var failures := 0


func check(cond: bool, msg: String) -> void:
	if not cond:
		failures += 1
		printerr("FAIL: " + msg)
	else:
		printerr("ok  - " + msg)


## Wheel notches, fast and both ways, at points all over the screen (n notches, a frame every few).
func _wheel_spam(F: DeckField, n: int) -> void:
	var vs := F.get_viewport().get_visible_rect().size
	for k in n:
		var ev := InputEventMouseButton.new()
		ev.button_index = MOUSE_BUTTON_WHEEL_UP if (k / 7) % 2 == 0 else MOUSE_BUTTON_WHEEL_DOWN
		ev.position = Vector2(fmod(k * 173.0, vs.x), fmod(k * 97.0, vs.y))
		ev.global_position = ev.position
		ev.pressed = true
		ev.factor = 1.0
		Input.parse_input_event(ev)
		var up: InputEventMouseButton = ev.duplicate()
		up.pressed = false
		Input.parse_input_event(up)
		if k % 3 == 0:
			await get_tree().process_frame


func _cam_ok(F: DeckField) -> bool:
	var c := F.cam
	return c.target.is_finite() and is_finite(c.dist) and is_finite(c.pitch) and is_finite(c.yaw) and is_finite(c.fov) \
		and c.transform.origin.is_finite() and c.dist > 0.01


func _cam_str(F: DeckField) -> String:
	var c := F.cam
	return "target %s dist %.2f pitch %.2f yaw %.2f fov %.1f eye %s" % [c.target, c.dist, c.pitch, c.yaw, c.fov, c.transform.origin]


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func _ready() -> void:
	get_tree().create_timer(240.0).timeout.connect(func():
		printerr("FAIL: deck flow timed out")
		get_tree().quit(1))
	Engine.set_meta("headless_test", true)
	Game.save_path = "user://deck_flow_profile.json"
	Game.new_profile()
	# a fixed king, so the origin (e.g. a premium first booster) doesn't vary between runs
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var b: Dictionary = Game.p["bpa"]
	var tv := Hub.new()
	add_child(tv)
	await frames(3)
	var got := [-1]
	tv.start_run.connect(func(sd: int): got[0] = sd)
	(tv.find_child("Play", true, false) as Button).pressed.emit()
	check(got[0] >= 0, "MARCH on the title starts a run")
	tv.queue_free()
	await frames(1)
	var ds := DeckScreen.new(4242)
	add_child(ds)
	await frames(3)
	# the starting hand: five different packs, pick three
	check(ds.overlay != null and ds.overlay.name == "StartHand" and ds.run.pending.is_empty(), "a run opens on the starting hand")
	check(ds.start_tiles.size() == 5 and ds.run.start_pick_n() == 3, "five starting packs to choose three from")
	var hand_txt := _all_text(ds.overlay)
	check(hand_txt.contains(str(ds.run.start_hand[0]["pitch"])) and ds.run.start_hand.all(func(h): return hand_txt.contains(str(h["name"]).to_upper())) \
		and ds.run.start_hand.any(func(h): return str(h["name"]).begins_with("Wildcard ")), "each starting pack shows its name (by the pack ladder) and its pitch")
	var sob: Button = ds.overlay.find_child("StartOpen", true, false)
	check(sob != null and sob.disabled, "nothing opens until three are picked")
	(ds.start_tiles[0] as Button).pressed.emit()
	ds._toggle_start(3)
	ds._toggle_start(3)
	ds._toggle_start(1)
	ds._toggle_start(4)
	check(ds.start_sel == [0, 1, 4] and not sob.disabled and sob.text.contains("Open these 3"), "tapping picks and unpicks a pack; three picked")
	ds._toggle_start(2)
	check(ds.start_sel == [1, 4, 2], "a fourth pick replaces the oldest")
	sob.pressed.emit()
	await frames(2)
	check(ds.overlay is PackOpening and ds.run.pending.size() == 2 and (ds.overlay as PackOpening).pack_total == 3,
		"the three picks open one after another (pack 1 of 3)")
	check(str(ds.run.pack.get("handout", "")) == "start" and ds.run.pack["name"] == PackTier.pack_name(Data, {"kind": "support"}), "the first pick opens first, handed out")
	check(ds.overlay != null and not ds.run.pack.is_empty(), "the first starting pack opens straight away")
	# flip all four, keep two
	check(ds.overlay is PackOpening, "the booster opens as a pack to tear")
	var po: PackOpening = ds.overlay
	check(po.state == "reveal", "the tear deals the cards (instant in tests)")
	var v: Control = po
	var views: Array = po.views
	check(views.size() == 4, "four cards in the booster")
	po.finish()
	check(po.has_node("Confirm") and po.state == "reveal", "keeping fewer cards than allowed asks first")
	po.get_node("Confirm").free()
	for i in 4:
		ds._card_tap(views, i)
	var up := 0
	for cv in views:
		up += 1 if (cv as DeckCardView).face_up else 0
	check(up == 4, "tapping flips each card face up")
	ds._card_tap(views, 0)
	ds._card_tap(views, 1)
	ds._card_tap(views, 2)
	check((v.get_meta("picks") as Array).size() == 2, "only two can be kept")
	var before := ds.run.stacks.size()
	ds._finish_pack(views)
	await frames(2)
	check(ds.run.stacks.size() >= before, "kept cards join the roster")
	check(ds.overlay is PackOpening and ds.run.pending.size() == 1, "the next starting pack opens on its own")
	var nst := 0
	while ds.overlay is PackOpening and nst < 5:
		var vs0: Array = (ds.overlay as PackOpening).views
		for i in vs0.size():
			ds._card_tap(vs0, i)
		ds._card_tap(vs0, 0)
		ds._card_tap(vs0, 1)
		ds._finish_pack(vs0)
		nst += 1
		await frames(2)
	check(nst == 2 and ds.run.pending.is_empty() and ds.run.pack.is_empty() and ds.overlay == null, "all three starting packs opened, then the plan")
	check(ds.run.stacks.size() >= 5, "the army begins from the starting picks alone (no starter troops)")
	check(ds.run.deployed().is_empty() and ds.run.unplaced().size() == ds.run.stacks.size(), "every pack card waits in the tray, unplaced")
	ds._refresh()
	check(ds.tray_filter == "bench" and ds.cards.size() == ds.run.stacks.size() and (ds.filter_btns["bench"] as Button).text == "%d to place" % ds.run.stacks.size(),
		"the tray shows the cards to place, with a count")
	# an archer joins too (to show its reach below)
	ds.run.add_card(DeckCards.make(Data, "recruit", "slingers", 0, "common"))
	# place each card by hand: tap it in the tray (it is picked up: the free slots glow), then tap a slot
	var b_act := Battalions.active(ds.run)
	var placed_by_tap := true
	for s in ds.run.stacks.duplicate():
		var ps := int(s["sid"])
		ds._card_tapped(ps)
		var tt := Battalions.free_cell(ds.run, b_act, ps)
		if ds.move_sid != ps or tt.x < 0:
			placed_by_tap = false
			break
		ds._click_tile(tt)
		if ds.run.board.tile_of(ps) != tt or ds.move_sid >= 0:
			placed_by_tap = false
	check(placed_by_tap and ds.run.unplaced().is_empty(), "tap a card, then a glowing slot: each one is placed by hand")
	# selecting is not moving: tap a placed card, then another, and the second is simply selected (no swap)
	var sa := int(ds.run.stacks[0]["sid"])
	var sb2 := int(ds.run.stacks[1]["sid"])
	var ta := ds.run.board.tile_of(sa)
	var tb := ds.run.board.tile_of(sb2)
	ds._click_tile(ta)
	ds._click_tile(tb)
	check(ds.selected == sb2 and ds.move_sid < 0 and ds.run.board.tile_of(sa) == ta and ds.run.board.tile_of(sb2) == tb,
		"tapping another troop selects it to inspect: nothing moves")
	# Move, then a troop: the two swap
	ds._toggle_move()
	check(ds.move_sid == sb2 and ds.ins["Move"].text == "Cancel", "Move picks the selected troop up")
	ds._click_tile(ta)
	check(ds.run.board.tile_of(sb2) == ta and ds.run.board.tile_of(sa) == tb and ds.move_sid < 0, "tapping another troop while moving swaps the two")
	# Move, then empty ground (off every box) cancels
	ds._toggle_move()
	var off := Vector2i(0, ds.run.board.rows - 1)
	ds._click_tile(off)
	check(ds.move_sid < 0 and ds.run.board.tile_of(sb2) == ta, "empty ground cancels the move")
	ds._toggle_move()
	ds._unhandled_input(_key(KEY_ESCAPE))
	check(ds.move_sid < 0 and ds.selected == sb2, "Escape cancels the move (the troop stays selected)")
	ds._click_tile(off)
	check(ds.selected < 0, "and empty ground lets go of the selection")
	# selecting shows highlights: the archer's reach covers field tiles
	var arch := -1
	for s in ds.run.stacks:
		if s["card"]["id"] == "slingers":
			arch = int(s["sid"])
	var A := ds.affect(ds.run.stack(arch)["card"], ds.run.board.tile_of(arch), arch)
	check(A["reach"].size() > 0, "a selected archer shows its attack reach")
	# no fog of war: the enemy formation stands in plain view while you plan, and there is no scout to pay
	check(ds.field.enemy_comp_info.size() > 0 and ds.field.preview3d.get_child_count() > 0, "the enemy army stands in plain view while planning")
	check(ds.find_child("Scout", true, false) == null, "no Scout button")
	# the conquest globe: open it and march on another territory of the age; the field gets ready for that wave
	ds._open_globe(false)
	await frames(3)
	check(ds.overlay is GlobeView and (ds.overlay as GlobeView).markers.size() == 100, "the world map is a 3D globe with all 100 territories")
	var gv: GlobeView = ds.overlay
	check(GlobeView.to3(0.0, 0.0).is_equal_approx(Vector3(0, 0, 1)) and GlobeView.to3(90.0, 0.0).is_equal_approx(Vector3(0, 1, 0)), "latitude and longitude land on the sphere")
	check(gv.state_of(3) == "open" and gv.state_of(14) == "ahead", "this age's territories are open, later ages wait")
	gv._select(3)
	await frames(1)
	check(gv.info.find_child("March", true, false) != null, "an open territory offers the march")
	gv.chosen.emit(3)  # (the travel animation, skipped)
	await frames(2)
	check(ds.run.wave == 3 and ds.overlay == null and int(ds.field.wave_info["wave"]) == 3, "marching picks the next wave and the field gets ready for it")
	ds.run.travel(1)
	ds.field.rebuild()
	# the styles panel and the shop
	check(ds.army_lbl.text.find("Cash next wave") >= 0, "the panel shows next wave's cash")
	check(ds.army_lbl.text.contains("Spoils") and not ds.hud.has("m_support") and not ds.hud.has("food") and not ds.hud.has("camp"),
		"the Army drawer shows the army and spoils; no camp, no village caps")
	# the layout: every key control on screen, START WAVE in reach without scrolling
	var vr := ds.get_viewport_rect()
	var on_screen := true
	for nm in ["StartWave", "Booster", "Shop", "Menu", "Fit", "Tab_enemy", "Tab_styles", "Tray"]:
		var c: Control = ds.ui_root.find_child(nm, true, false)
		if c == null or not c.is_visible_in_tree() or not vr.encloses(c.get_global_rect()):
			on_screen = false
			printerr("  off screen or missing: ", nm, " ", c.get_global_rect() if c else "", " in ", vr)
	check(on_screen, "START WAVE, Booster, Shop, Menu, the drawer buttons and the army tray are all on screen")
	check(ds.ui_root.find_child("Tab_supply", true, false) == null and ds.ui_root.find_child("Tab_board", true, false) == null
		and not ds.drawer_sections.has("supply") and not ds.drawer_sections.has("board"), "no Camp or Board drawers (retired systems)")
	# the 3D battlefield: a board tile seen on screen picks back to the same tile, and sits inside the free view
	var F := ds.field
	var picks_ok := true
	# the planning camera frames your army (its plots), or the whole board while it is empty
	var tiles: Array = ds.run.board.place.keys()
	if tiles.is_empty():
		tiles = ds.run.board.tiles()
	for t in [tiles[0], tiles[tiles.size() / 2], tiles[-1]]:
		var sp := F.cam.screen_of(F.map.post(t))
		if F.map.tile_at(F.cam.ground_at(sp)) != t or not F.view_rect.grow(4.0).has_point(sp):
			picks_ok = false
			printerr("  pick mismatch: ", t, " -> ", sp, " -> ", F.map.tile_at(F.cam.ground_at(sp)), " view ", F.view_rect)
	check(picks_ok, "3D picking: a tile on screen maps back to that tile, inside the planning view")
	var dist_army := F.cam.dist
	F.fit_plan_camera(true)
	check(F.cam.dist > dist_army, "the planning camera closes on the army (Fit shows the whole field)")
	F.fit_plan_camera()
	check(F.world3d != null and F.ground_vp.size.x > 0, "the battlefield is a 3D scene with a painted ground")
	# the board stands on the field in 3D: one tile per plot (sockets, plinths, the king's royal plinth)
	var n_tiles := 0
	var royal := false
	for mi in F.board3d.get_children():
		if mi is MultiMeshInstance3D and not mi.is_queued_for_deletion():
			n_tiles += (mi as MultiMeshInstance3D).multimesh.instance_count
			royal = royal or str(mi.name).begins_with("plot_royal")
	# only the plots that matter stand: the boxes' plots, any plot holding a card, and the king's
	var shown := 0
	for t in ds.run.board.tiles():
		if ds.run.board.at(t) >= 0 or t == ds.run.board.king or Battalions.on_board(ds.run, t):
			shown += 1
	if n_tiles != shown or not royal:
		printerr("  board tiles: ", n_tiles, " of ", shown, " royal ", royal, " ", F.board3d.get_children().map(func(c): return c.name))
	check(not Props3D.available() or (n_tiles == shown and royal), "every box plot is a 3D board tile, the king's is royal")
	# dragging a card shows its company as a see-through ghost on the target plot
	var gcard: Dictionary = (ds.run.stacks[0]["card"] as Dictionary) if not ds.run.stacks.is_empty() else {}
	if not gcard.is_empty() and not ds.run.board.tiles().is_empty():
		F.set_ghost(gcard, ds.run.board.tiles()[0])
		var g_ok: bool = F._ghost != null and F._ghost.get_child_count() > 0
		F.clear_ghost()
		check(g_ok and F._ghost == null, "a dragged card's ghost stands on its plot and clears")
	# the world renders at the screen's resolution, drawn smoothly over the whole screen
	var scr := F.get_viewport().get_visible_rect().size
	var wr := F.world_rect.get_rect()
	var phys := Vector2(F.get_viewport().size)
	check(is_equal_approx(F.render_scale, 1.0) and absi(F.world_vp.size.x - int(round(phys.x))) <= 1
		and F.world_rect.texture_filter == CanvasItem.TEXTURE_FILTER_LINEAR and wr.position.x <= 0.0
		and wr.position.y <= 0.0 and wr.end.x >= scr.x - 0.5 and wr.end.y >= scr.y - 0.5,
		"the world renders at full resolution, smoothly filtered, over the whole screen")
	check(ds.drawer == "", "the battlefield comes first: the info drawers start closed")
	ds._toggle_panel("styles")
	await frames(1)
	check(ds.drawer == "styles" and ds.drawer_sections["styles"].visible and not ds.drawer_sections["enemy"].visible, "each drawer button opens its own drawer")
	ds._toggle_panel("enemy")
	await frames(1)
	check(ds.drawer == "enemy" and ds.drawer_sections["enemy"].is_visible_in_tree() and not ds.drawer_sections["styles"].visible, "the Enemy intel opens from its button, one drawer at a time")
	ds._toggle_panel("enemy")
	await frames(1)
	check(ds.drawer == "" and not ds.drawer_panel.visible, "and closes from it")
	# the army tray and the inspector: a card per benched company; selecting one opens the inspector, which closes again
	ds.tray_filter = "all"
	ds._refresh()
	check(ds.cards.size() == ds.run.stacks.size() and ds.tray_filter == "all", "the tray shows a card for every company (Everyone)")
	var sid0 := int(ds.run.stacks[0]["sid"])
	ds._select(sid0)
	await frames(1)
	check(ds.inspector.visible and (ds.cards[sid0] as UnitCard).picked and ds.ins["Sell"].text.contains("$"), "selecting a company opens the inspector with its actions")
	# the power number: the tray card, the zoomed card and a fresh face of the stack all show the stack's power
	var pst := ds.run.stack(sid0)
	var pwant := DeckCards.stack_power(Data, pst)
	ds._open_card_zoom()
	await frames(1)
	var zc := ds.ui_root.get_node_or_null("CardZoom/ZoomCard") as DeckCardView
	var hc: Dictionary = (pst["card"] as Dictionary).duplicate(true)
	hc["hon"] = "fullart"
	var pcv := DeckCardView.new().set_stack(pst).setup(hc, 2.0)
	check((ds.cards[sid0] as UnitCard).power == pwant and zc != null and zc.power == pwant and pcv.power == pwant,
		"the tray, the inspector's zoom and an honours face show the same power (%d)" % pwant)
	pcv.free()
	ds._close_card_zoom()
	await frames(1)
	var t_old := ds.run.board.tile_of(sid0)
	var t_free := Battalions.free_cell(ds.run, ds.run.battalion_of(sid0), sid0)  # a free plot in its box
	ds._begin_drag(sid0, "board")
	ds.hover = t_free
	ds._drag_end(ds.field.cam.screen_of(ds.field.map.post(t_free)))
	check(ds.drag_sid < 0 and ds.run.board.tile_of(sid0) == t_free and t_free != t_old, "dragging a company onto a free plot of its box moves it there")
	ds._begin_drag(sid0, "board")
	ds._drag_end(ds.tray_panel.get_global_rect().get_center())
	check(ds.run.board.tile_of(sid0) == Vector2i(-1, -1), "dropping it on the tray benches it")
	ds._bench_or_deploy()
	check(ds.run.board.tile_of(sid0) != Vector2i(-1, -1), "Slot it puts a benched company in a free slot of the box")
	# retraining from the inspector: the choice of next steps, each with its price
	var g_r := ds.run.gold
	ds.run.gold = 60
	var ro := ds.run.retrain_options(sid0)
	ds._refresh()
	ds._retrain_selected()
	await frames(2)
	var rt_txt := _all_text(ds.overlay) if ds.overlay != null else ""
	check(ro.is_empty() or (rt_txt.contains("RETRAIN") and rt_txt.contains("$%d" % int(ro[0]["cost"]))), "Retrain lists the battalion's next steps with their prices")
	if not ro.is_empty():
		var rbtn: Button = ds.overlay.find_child("Retrain_" + str(ro[0]["id"]), true, false)
		rbtn.pressed.emit()
		await frames(1)
		check(str(ds.run.stack(sid0)["card"]["id"]) == str(ro[0]["id"]) and ds.run.gold == 60 - int(ro[0]["cost"]) and ds.overlay == null, "picking one retrains it for gold")
	ds.run.gold = g_r
	ds._close_overlay()
	ds._select(sid0)
	ds._deselect()
	await frames(1)
	check(not ds.inspector.visible, "closing the selection hides the inspector")
	ds.tray_filter = "bench"
	ds._open_shop()
	await frames(2)
	check(ds.overlay != null and ds.run.shop.size() == 3, "the shop offers three boosters")
	ds.run.gold = 50
	ds._open_shop()
	await frames(2)
	var pend := ds.run.pending.size()
	var price0 := int(ds.run.shop[0]["price"])
	var tile_txt := _all_text(ds.overlay)
	check(tile_txt.contains("Buy 1 ($%d)" % price0), "the shop tile buys one booster at a time")
	ds._buy(0)
	await frames(2)
	check(ds.run.gold == 50 - price0 and ds.run.pending.size() == pend + 1, "one buy takes one booster and one price")
	check(ds.run.pack.is_empty() and not (ds.overlay is PackOpening), "a bought booster doesn't open on its own")
	check(ds.overlay.find_child("OpenNow", true, false) != null and ds.shop_stack != null and ds.shop_stack.count() == pend + 1,
		"after a buy the shop offers Open now, with the bought pack in its stack")
	# the trading-card feel on the packs: under the pointer a pack leans and grows, then settles back exactly
	var hovers := ds.overlay.find_children("Hover", "PackHover", true, false)
	check(hovers.size() >= 3, "every pack in the shop has the hover feel")
	if not hovers.is_empty():
		var hv: PackHover = hovers[0]
		var r0 := hv.art.rotation
		var s0 := hv.art.scale
		hv._enter()
		await frames(12)
		check(hv.art.scale.x > s0.x * 1.02, "a hovered pack grows toward you")
		hv.over = false
		hv.squash = 0.0
		for f in 120:
			if not hv._live:
				break
			await frames(1)
		check(not hv._live and hv.art.scale == s0 and is_equal_approx(hv.art.rotation, r0), "and settles back where it was")
	ds._buy(0)
	await frames(2)
	var rise := int(Data.deck_rec["shop"]["rise"])
	check(ds.run.gold == 50 - 2 * price0 - rise and ds.run.pending.size() == pend + 2, "buying again takes a second copy, at the risen price")
	ds._leave_shop()
	await frames(2)
	var opened := 0
	while ds.overlay is PackOpening and opened < 20:
		var vw: Array = (ds.overlay as PackOpening).views
		for i in vw.size():
			ds._card_tap(vw, i)
		ds._card_tap(vw, 0)
		ds._finish_pack(vw)
		opened += 1
		await frames(2)
	check(ds.run.bought_count() == 2, "leaving the shop leaves the bought boosters unopened")
	# the waiting packs in plain sight: a fanned stack in the corner of the field, a count badge, Open all
	ds._place_stack()
	var stk: PackStack = ds.pack_stack
	check(stk.visible and stk.count() == 2 and stk.fan.get_child_count() == 2 and stk.badge_lbl.text == "2", "the bought packs wait in plain sight, fanned, with a count")
	var vr0: Rect2 = ds.field.view_rect
	check(vr0.grow(2.0).encloses(stk.get_global_rect()) and not stk.get_global_rect().intersects(ds.tray_panel.get_global_rect()),
		"the stack sits in the field's corner, clear of the tray")
	check(ds.btn_pack.text == "Open all (2)", "the tray's button opens them all")
	check(stk.fan.get_children().all(func(c): return c.get_node_or_null("Hover") is PackHover), "the waiting packs have the hover feel too")
	ds._close_overlay()
	ds._open_pack_flow()
	await frames(2)
	opened = 0
	while ds.overlay is PackOpening and opened < 20:
		var views2: Array = (ds.overlay as PackOpening).views
		for i in views2.size():
			ds._card_tap(views2, i)
		ds._card_tap(views2, 0)
		ds._finish_pack(views2)
		opened += 1
		await frames(2)
	check(opened >= 1 and ds.run.bought_count() == 1, "the Boosters button opens one bought booster at a time")
	ds._open_pack_flow()
	await frames(2)
	if ds.overlay is PackOpening:
		var v3: Array = (ds.overlay as PackOpening).views
		for i in v3.size():
			ds._card_tap(v3, i)
		ds._card_tap(v3, 0)
		ds._finish_pack(v3)
		await frames(2)
	check(ds.run.bought_count() == 0, "and the next one when asked")
	ds._open_shop()
	await frames(2)
	check(ds.overlay != null and ds.overlay.get_meta("v").get_child_count() > 0, "the shop opens again")
	ds._leave_shop()
	await frames(2)
	_place_all(ds)
	# START WAVE with a pack still waiting asks to open it first
	ds.run.pending.append({"kind": "attack", "style": "", "bought": true})
	ds._refresh()
	ds._start_wave()
	check(ds.overlay != null and ds.overlay.name == "OpenFirst" and ds.tally_t < 0.0 and _all_text(ds.overlay).contains("Open your 1 pack first?"),
		"START WAVE with a pack unopened asks: open it first?")
	(ds.overlay.find_child("Open", true, false) as Button).pressed.emit()
	await frames(2)
	check(ds.overlay is PackOpening, "Open opens it")
	var vw4: Array = (ds.overlay as PackOpening).views
	for i in vw4.size():
		ds._card_tap(vw4, i)
	ds._card_tap(vw4, 0)
	ds._finish_pack(vw4)
	await frames(2)
	check(ds.run.pending.is_empty() and ds.overlay == null, "and then back to the plan")
	_place_all(ds)
	# the mouse wheel spun hard both ways over the whole planning view (the sky above the field too): the camera stays
	# a camera (issue #40: a wheel froze the screen)
	await _wheel_spam(ds.field, 60)
	check(_cam_ok(ds.field), "a wheel spun hard over the planning view leaves the camera sound (%s)" % _cam_str(ds.field))
	ds.field.autopilot = true
	ds.field.fixed_dt = 0.05
	# START WAVE with cards not placed asks first ("fight anyway?"); Fight anyway goes on
	var extra := ds.run.add_card(DeckCards.make(Data, "recruit", "club_band", 0, "legendary"))
	ds._refresh()
	ds._start_wave()
	check(ds.overlay != null and ds.overlay.name == "Unplaced" and ds.tally_t < 0.0 and _all_text(ds.overlay).contains("1 card not placed"),
		"START WAVE with a card not placed asks: fight anyway?")
	(ds.overlay.find_child("PlaceThem", true, false) as Button).pressed.emit()
	await frames(1)
	check(ds.overlay == null and ds.tally_t < 0.0 and ds.run.board.tile_of(extra) == Vector2i(-1, -1), "Place them goes back to the plan")
	ds._start_wave()
	(ds.overlay.find_child("FightAnyway", true, false) as Button).pressed.emit()
	await frames(1)
	check(ds.tally_t >= 0.0, "START WAVE plays the tally first")
	check(ds.field.enemy_comp_info.size() > 0, "the enemy army is drawn up across the field")
	ds._tally_done()
	check(ds.field.sim.line_mode and ds.field.sim.comps.size() > 1, "both armies take the field as companies")
	check(ds.run.board.inside(ds.run.board.king) and ds.field.sim.pos[0].distance_to(ds.field.map.post(ds.run.board.king)) < 30.0, "the general starts the round on his plot of the grid")
	var teams := {}
	for C in ds.field.sim.comps:
		teams[int(C["team"])] = true
	check(teams.size() == 2, "the two lines face each other")
	await get_tree().create_timer(0.6).timeout
	check(ds.field.plots_layer.modulate.a < 0.5, "the grid disappears when the fight starts")
	check(ds.run.state == "combat" and ds.field.state != "plan", "the wave starts on the battlefield")
	var tour0: Array = [ds.field.cam.target, ds.field.cam.dist, ds.field.cam.pitch, ds.field.cam.yaw]
	var it0 := ds.field.intro_t
	await get_tree().create_timer(0.4).timeout
	check(not ds.field.paused and not get_tree().paused and (ds.field.state == "battle" or ds.field.intro_t < it0)
		and [ds.field.cam.target, ds.field.cam.dist, ds.field.cam.pitch, ds.field.cam.yaw] != tour0,
		"the fight runs once it starts: the field isn't held paused and the opening tour moves the camera")
	check(DeckField.last_crumb == "ok", "the battle's start and first frames leave their web breadcrumbs, ending on ok (%s)" % DeckField.last_crumb)
	# the fight's watchdog (main.gd calls it twice a second): a stray pause is lifted, a stuck opening move ends
	var Fw: DeckField = ds.field
	if Fw.state == "intro":
		Fw.paused = true
		var w1 := Fw.watchdog(false)
		Fw.watchdog(false)
		Fw._watch_ms = Time.get_ticks_msec() - 5000
		var w2 := Fw.watchdog(false)
		check(w1.contains("unpaused") and not Fw.paused and w2.contains("opening move") and Fw.state == "battle" and Fw.intro_t <= 0.0,
			"the watchdog lifts a stray pause and ends an opening move that stopped (%s / %s)" % [w1, w2])
		for i in 30:  # (the battle camera settles from wherever the tour stopped)
			await get_tree().process_frame
	# an army that stands still while the clock runs (lines held frozen) is released, and the cause is named
	if Fw.state == "battle":
		var t0 := Fw.t
		var hunt0 := Fw.sim.line_hunt
		Fw.sim.line_freeze = true
		Fw._still_t = -1.0
		Fw._still_watch()
		Fw.t += DeckField.STILL_S + 0.5
		var ws := Fw._still_watch()
		check(ws.contains("lines frozen") and not Fw.sim.line_freeze and Fw.sim.line_hunt and Fw._still_watch() == "",
			"the watchdog releases an army that stands still in the battle and says why (%s)" % ws)
		Fw.t = t0
		Fw.sim.line_hunt = hunt0
		# a frame whose ticks have spent their time budget stops there (no catch-up spiral on a slow phone)
		var fd0 := Fw.fixed_dt
		var bu0 := Fw._tick_budget_us
		var tb0 := Fw.t
		Fw.fixed_dt = 0.0
		Fw._tick_budget_us = 0
		Fw.hitstop = 0.0
		Fw.slowmo = 0.0
		Fw._acc = 4.0 / DeckField.sim_hz
		Fw._process_field(0.0)
		var stepped := (Fw.t - tb0) * DeckField.sim_hz
		Fw.fixed_dt = fd0
		Fw._tick_budget_us = bu0
		check(Fw.state != "battle" or (absf(stepped - 1.0) < 0.01 and Fw._acc <= 1.0 / DeckField.sim_hz + 1e-6),
			"a frame's ticks stop once its time budget is spent, with no backlog carried on (%.2f ticks)" % stepped)
		# a battle clock that stands still (a NaN backlog, an endless slow motion) is restarted, and what held it said
		var tc := Fw.t
		Fw._acc = NAN
		Fw._process_field(NAN)
		check(is_finite(Fw._acc) and is_finite(Fw.hitstop), "a frame time or backlog that isn't a number can't poison the battle clock")
		Fw.slowmo = INF
		Fw._acc = -INF
		Fw._watch_v = Fw.t - Fw.intro_t
		Fw._watch_ms = Time.get_ticks_msec() - 3500
		var wc := Fw.watchdog(false)
		for i in 10:
			await get_tree().process_frame
		check(wc.contains("battle clock was stuck") and wc.contains("acc ") and Fw.slowmo == 0.0 and Fw.state == "battle" and Fw.t > tc,
			"the watchdog restarts a battle clock that stood still and reports what held it (%s; t %.2f -> %.2f)" % [wc, tc, Fw.t])
	check(ds.field.sim.n > 1 and ds.field.sim.posted.size() > 0, "the squads stand on their plots")
	var Kt: Dictionary = Data.deck_run["battle"]["king"]
	check(is_equal_approx(ds.field.gen.dmg_mult, float(Kt["dmg"])) or ds.field.gen.dmg_mult < 1.0, "the king hits softly: a melee leader, not a hero")
	check(float(ds.field.gen.G["dodge_cd"]) >= 2.0 and ds.field.sim.speed[0] < float(Data.act["general"]["speed"]), "the king is slow and his step is short")
	check(ds.field._battalions().size() > 0, "every battalion is known (plates while planning; none in the fight)")
	check(ds.field.tug != null and ds.field.tug.ours > 0.0 and ds.field.tug.theirs > 0.0 and ds.field.tug.share() > 0.0 and ds.field.tug.share() < 1.0, "the tug of war weighs both armies' strength")
	check(ds.field.sim.aura_r > 0.0 and ds.field.sim.aura_r <= float(Data.act["morale"]["aura_r"]) and ds.field.sim.aura_def > 0.0, "the king's aura is a small circle that hardens the soldiers in it")
	check(ds.field.fx.aura_r == ds.field.sim.aura_r or ds.field.king_dead or ds.field.state == "intro", "the aura is drawn on the ground around him")
	var sides := {}
	var C: Dictionary = ds.field.render.core.collect(0.0)
	var L: PackedFloat32Array = C["items"]
	for q in L.size() / UnitRender.IT:
		sides[int(L[q * UnitRender.IT + 15])] = true
	check(sides.has(0) and sides.has(1), "each soldier carries its side (the ring under it)")
	ds.field.free_off = Vector3(6, 0, 0)
	ds.field.recentre()
	check(ds.field.free_off == Vector3.ZERO, "Recentre brings the camera back to the fight")
	ds.field.cam_beat(ds.field.sim.pos[0], 1.0, 0.5, 0.7)
	check(not ds.field._beat.is_empty(), "the battle camera plays beats (boss, flanks, the end)")
	check(ds.field._tour.size() >= 3 and ds.field._tour_len >= 4.0, "the wave opens with a tour of the enemy (%d shots, %.1fs)" % [ds.field._tour.size(), ds.field._tour_len])
	# the live battle keeps the king in frame whatever pulls the camera away: a beat far off, a hard pan, both zooms
	var gw := 0
	while ds.field.state != "battle" and gw < 2000:
		gw += 1
		await get_tree().process_frame
	check(ds.field.sim.rush_t > 0.0 or ds.field.first_kill_t >= 0.0, "the battle opens with both lines charging")
	# a player's army (no autopilot: no bot's horn, the king left standing) advances once the charge sounds
	var Fh: DeckField = ds.field
	Fh.autopilot = false
	var ys := func(tm: int) -> float:
		var sy := 0.0
		var c := 0
		for i in range(1, Fh.sim.n):
			if Fh.sim.alive[i] == 1 and Fh.sim.team[i] == tm:
				sy += Fh.sim.pos[i].y
				c += 1
		return sy / maxf(1.0, c)
	var y0: float = ys.call(0)
	var e0: float = ys.call(1)
	var hw := 0
	while Fh.state == "battle" and Fh.t < 2.5 and hw < 400:
		hw += 1
		await get_tree().process_frame
	check(Fh.state != "battle" or (ys.call(0) < y0 - 15.0 and ys.call(1) > e0 + 15.0),
		"a player's army advances after the intro, and so does the enemy (ours %.0f -> %.0f, theirs %.0f -> %.0f at %.1f s)" % [y0, ys.call(0), e0, ys.call(1), Fh.t])
	# and the king answers the player's keys (no autopilot): D held walks him
	if Fh.state == "battle" and not Fh.king_dead:
		var kp0: Vector2 = Fh.sim.pos[0]
		var kd := InputEventKey.new()
		kd.physical_keycode = KEY_D
		kd.pressed = true
		Input.parse_input_event(kd)
		for i in 20:
			await get_tree().process_frame
		var kp1: Vector2 = Fh.sim.pos[0]
		var ku := InputEventKey.new()
		ku.physical_keycode = KEY_D
		ku.pressed = false
		Input.parse_input_event(ku)
		await frames(2)
		check(Fh.state != "battle" or kp1.distance_to(kp0) > 4.0, "the king takes the player's orders in the battle (moved %.1f)" % kp1.distance_to(kp0))
	# the wheel spun hard in the battle, all the way in to his shoulder, the pointer off to the side and the king
	# standing: the view stays on the fight (issue #40: it swung round to face the side, chasing the pointer, and the
	# fight went out of sight), the camera stays sound, and the army still advances
	if Fh.state == "battle" and not Fh.king_dead:
		var zg0 := DeckField.zoom_goal
		await _wheel_spam(Fh, 24)
		DeckField.zoom_goal = 0.0
		var vs := Fh.get_viewport().get_visible_rect().size
		var mm := InputEventMouseMotion.new()
		mm.position = Vector2(vs.x * 0.95, vs.y * 0.5)
		mm.global_position = mm.position
		Input.parse_input_event(mm)
		for i in 20:  # (in to his shoulder: the view settles behind him, the way he last walked)
			await get_tree().process_frame
		var yaw0 := Fh.cam.yaw
		var ay0: float = ys.call(0)
		var yaw_far := 0.0
		for i in 50:
			await get_tree().process_frame
			yaw_far = maxf(yaw_far, absf(wrapf(Fh.cam.yaw - yaw0, -PI, PI)))
		check(Fh.state != "battle" or (yaw_far < 0.5 and _cam_ok(Fh)),
			"zoomed in by the wheel with the pointer aside, the view keeps facing the fight (turned %.2f; %s)" % [yaw_far, _cam_str(Fh)])
		check(Fh.state != "battle" or ys.call(0) < ay0 - 5.0 or Fh.first_kill_t >= 0.0, "and the army fights on meanwhile")
		DeckField.zoom_goal = zg0
		mm.position = vs * 0.5
		mm.global_position = mm.position
		Input.parse_input_event(mm)
	Fh.autopilot = true
	F = ds.field
	check(DeckField.zoom_goal > 0.0 or (F.cam.dist < 9.0 and F.cam.fov > 45.0),
		"the tour swoops down to the General's shoulder (dist %.1f, fov %.0f)" % [F.cam.dist, F.cam.fov])
	var Lsz := F.get_viewport().get_visible_rect().size
	var box := Rect2(DeckField.KEEP_BOX.position * Lsz, DeckField.KEEP_BOX.size * Lsz).grow(2.0)
	var far := Vector2(F.map.col_x(F.map.c_min), F.map.enemy_front - 300.0)
	var inside := true
	var worst := Vector2.ZERO
	var close := {}
	for k in 90:
		if k % 30 == 0:
			F._beat = {}
			F.cam_beat(far, 3.0, 1.0, 1.3)
			F._battle_zoom(0.3 if k == 30 else 3.0)
		F.free_off = Vector3(-40.0, 0.0, -40.0)
		await get_tree().process_frame
		if F.state != "battle" or F.king_dead:
			break
		if k == 59:
			close = {"dist": F.cam.dist, "occ": F.render.occ_on, "lim": F.cam.yaw_limit}
		var sp := F.cam.screen_of(F.king_pos())
		if not box.has_point(sp):
			inside = false
			worst = sp
			printerr("  out of the box at frame %d: zoom %.2f dist %.1f pitch %.2f yaw %.2f fov %.0f view %s peek %s" % [k, F.zoom_mul, F.cam.dist, F.cam.pitch, F.cam.yaw, F.cam.fov, Lsz, F._peek])
	check(inside, "the king never leaves the frame in battle (beats, pans, zoom) %s" % [worst])
	check(close.is_empty() or (float(close["dist"]) < 9.0 and bool(close["occ"]) and float(close["lim"]) > 3.0),
		"zoomed in, the camera rides low behind him and fades the men in the way %s" % [close])
	F.recentre()
	check(DeckField.zoom_goal == DeckField.ZOOM_DEFAULT, "F / a double tap goes back to the default wide view")
	# the end-of-wave crash (Compatibility/WebGL2): the battle's overlay drew the old FxLayer's shot MultiMeshes, and the
	# rebuild after the wave freed that layer while the overlay's draw commands still named them. Just after the
	# report's rebuild (after the cinematic), the old layer must have let go of the overlay.
	var old_fx: FxLayer = ds.field.fx
	var fx_seen := {}
	# the wave-end cinematic plays (headless too, here): its banner comes in, its flash fades, and it hands over to
	# the report (a stuck flash once held the whole screen pale after a won wave)
	WaveCinematic.force = true
	var cine := {"banner": 0.0, "flash_max": 0.0, "flash_end": -1.0, "frames": 0, "t": 0.0}
	var guard := 0
	while ds.overlay == null and guard < 20000:
		guard += 1
		await get_tree().process_frame
		var wcs := ds.find_children("*", "WaveCinematic", false, false)
		if not wcs.is_empty():
			var wc: WaveCinematic = wcs[0]
			cine["frames"] = int(cine["frames"]) + 1
			cine["t"] = wc.t
			if wc.banner:
				cine["banner"] = maxf(float(cine["banner"]), wc.banner.modulate.a)
			if wc.flash:
				cine["flash_max"] = maxf(float(cine["flash_max"]), wc.flash.color.a)
				cine["flash_end"] = wc.flash.color.a
	WaveCinematic.force = false
	var hooked := false
	for c in ds.field.over.draw.get_connections():
		hooked = hooked or (c["callable"] as Callable).get_object() == old_fx
	fx_seen["rebuilt"] = ds.field.fx != old_fx
	fx_seen["released"] = not is_instance_valid(old_fx) or (old_fx.upright == null and not hooked)
	fx_seen["live"] = ds.field.fx.upright == ds.field.over
	check(ds.overlay != null and (ds.run.wave == 2 or ds.run.state == "over"), "the wave resolves into a report")
	check(int(cine["frames"]) > 10 and float(cine["banner"]) > 0.9 and float(cine["flash_max"]) > 0.2 and float(cine["flash_end"]) < 0.05
		and ds.find_children("*", "WaveCinematic", false, false).is_empty(),
		"the wave-end cinematic shows its banner, its flash fades out, and it gives way to the report %s" % [cine])
	# a cinematic whose frames stop (a stalled page, a hidden tab) still ends, by its real-time failsafe, flash and all
	var wc2 := WaveCinematic.new().setup(ds.field, ds.run, {"wave": 1, "stacks": {}})
	var ended := {"done": false}
	wc2.done.connect(func(): ended["done"] = true)
	ds.add_child(wc2)
	await get_tree().process_frame
	wc2.set_process(false)
	wc2._flash_set(Color(1, 0.95, 0.8, 0.75), 3.2)
	wc2._flash_tick()
	wc2._failsafe()
	check(ended["done"] and not wc2.root.visible, "a stalled wave-end cinematic is ended by its failsafe and leaves nothing on screen")
	await get_tree().process_frame
	# frames that come with no time (a frame time of zero or not a number): its clock stands still, but the wall clock
	# still ends it a moment after its length
	var wc3 := WaveCinematic.new().setup(ds.field, ds.run, {"wave": 1, "stacks": {}})
	var ended3 := {"done": false}
	wc3.done.connect(func(): ended3["done"] = true)
	ds.add_child(wc3)
	wc3.set_process(false)
	wc3._process(0.0)
	var mid3: bool = not ended3["done"] and wc3.flash.color.a > 0.2
	wc3._ms0 -= int((wc3.dur + 2.5) * 1000.0)
	wc3._process(0.0)
	wc3._process(NAN)
	check(mid3 and ended3["done"] and not wc3.root.visible and wc3.t == 0.0,
		"a wave-end cinematic whose frames bring no time still ends by the wall clock (t %.2f)" % wc3.t)
	await get_tree().process_frame
	# the hand-over to the report can't hang: a cinematic that can't be made, or one that never ticks nor ends (its own
	# failsafe gone too), still leads on to the report, once, by the screen's own deadline, with nothing left on screen
	WaveCinematic.force = true
	for mode in ["setup", "stall"]:
		WaveCinematic.test_fail = mode
		var hand := {"n": 0}
		var t0 := Time.get_ticks_msec()
		ds.play_cinematic({"wave": 1, "stacks": {}}, func(): hand["n"] = int(hand["n"]) + 1)
		while int(hand["n"]) == 0 and Time.get_ticks_msec() - t0 < 15000:
			await get_tree().process_frame
		var waited := (Time.get_ticks_msec() - t0) / 1000.0
		for k in 3:
			await get_tree().process_frame
		var left := false
		for c in ds.find_children("*", "WaveCinematic", false, false):
			left = left or ((c as WaveCinematic).root != null and (c as WaveCinematic).root.visible and not (c as WaveCinematic).is_queued_for_deletion())
		check(int(hand["n"]) == 1 and not left and waited < 12.0,
			"a wave-end cinematic that %s still hands over to the report, once (%.1f s, calls %d, left on screen %s)" % [
				"can't be made" if mode == "setup" else "never runs or ends", waited, int(hand["n"]), left])
	WaveCinematic.test_fail = ""
	# the end watch (main.gd's watchdog): a wave over with no report a while later is written up in a corner of the
	# screen and to the console, and the stuck cinematic is ended and handed over
	var ov0 := ds.overlay
	var st0 := ds.field.state
	var args0 := ds.end_args
	ds.overlay = null
	ds.field.state = "done"
	ds.end_args = []
	WaveCinematic.test_fail = "stall"
	var hand2 := {"n": 0}
	ds.play_cinematic({"wave": 1, "stacks": {}}, func(): hand2["n"] = int(hand2["n"]) + 1)
	WaveCinematic.test_fail = ""
	var rms := EndWatch.report_ms
	var slack := EndWatch.cine_slack
	EndWatch.report_ms = 300
	EndWatch.cine_slack = -100.0
	var ew := EndWatch.new()
	get_tree().root.add_child(ew)
	var r0 := EndWatch.reports
	for k in 10:
		ew.check(ds, 0.016, 0)
		await get_tree().create_timer(0.1).timeout
		if int(hand2["n"]) > 0:
			break
	var left2 := false
	for c in ds.find_children("*", "WaveCinematic", false, false):
		left2 = left2 or ((c as WaveCinematic).root.visible and not (c as WaveCinematic).is_queued_for_deletion())
	check(int(hand2["n"]) == 1 and EndWatch.reports == r0 + 1 and ew.label.visible and not left2
		and EndWatch.last_text.contains("END WATCH") and EndWatch.last_text.contains(" t 0.000 real "),
		"the end watch reports a wave's end with no report on screen, ends the stuck cinematic and hands over (%d, %d) %s" % [
			int(hand2["n"]), EndWatch.reports - r0, EndWatch.last_text])
	ew.queue_free()
	EndWatch.report_ms = rms
	EndWatch.cine_slack = slack
	ds.overlay = ov0
	ds.field.state = st0
	ds.end_args = args0
	# the user's freeze: the last foe down, the end's slow motion five ticks in (end_t 0.067), and the field no longer
	# run at all. The end watch says so (the field's frames stand still), wakes it and finishes the battle, once.
	WaveCinematic.test_fail = ""
	var Fs: DeckField = ds.field
	var ov1 := ds.overlay
	var st1 := Fs.state
	ds.overlay = null
	Fs.state = "battle"
	Fs.end_t = 0.067
	Fs.hitstop = -0.015
	Fs._acc = 0.038
	Fs.set_process(false)
	var fin := {"n": 0}
	var fin_cb := func(_o: Dictionary): fin["n"] = int(fin["n"]) + 1
	Fs.finished.disconnect(ds._on_battle_done)
	Fs.finished.connect(fin_cb)
	var bms := EndWatch.battle_ms
	EndWatch.battle_ms = 300
	var ew2 := EndWatch.new()
	get_tree().root.add_child(ew2)
	var r1 := EndWatch.reports
	for k in 8:
		ew2.check(ds, 0.016, 0)
		await get_tree().create_timer(0.1).timeout
	var txt := EndWatch.last_text
	check(int(fin["n"]) == 1 and Fs.state == "done" and Fs.is_processing() and EndWatch.reports == r1 + 1
		and txt.contains("field runs false") and txt.contains("the battle never finished") and ew2.label.text.contains("finish the battle ok"),
		"a field that stops being run in the end's slow motion is reported, woken and finished, once (%d) %s" % [int(fin["n"]), ew2.label.text])
	ew2.queue_free()
	# the same end, the field running as normal (v0.2.19): the plain end plays its last ticks at full speed, and if they
	# don't finish the wave the field finishes it itself by the wall clock, with no end watch at all
	Fs.state = "battle"
	Fs.end_t = 0.067
	Fs.hitstop = 0.0
	Fs.slowmo = 0.0
	Fs._acc = 0.012
	Fs._end_ms0 = 0
	Fs.set_process(true)
	Fs.paused = false
	var fin2 := {"n": 0}
	var fin2_cb := func(_o: Dictionary): fin2["n"] = int(fin2["n"]) + 1
	Fs.finished.disconnect(fin_cb)
	Fs.finished.connect(fin2_cb)
	var t2 := Time.get_ticks_msec()
	var slow_seen := -1.0
	while Fs.state == "battle" and Time.get_ticks_msec() - t2 < 5000:
		await get_tree().process_frame
		if Fs.state == "battle":
			slow_seen = Fs._last_slow
	print("plain end: finished after %d ms, slow %s, mark %s, n %d" % [Time.get_ticks_msec() - t2, str(slow_seen), Fs.mark, int(fin2["n"])])
	check(int(fin2["n"]) == 1 and Fs.state == "done" and Time.get_ticks_msec() - t2 < 3500,
		"a wave over in the plain end finishes by itself, at full speed or by the wall clock (%d ms, slow %s, mark %s)" % [
			Time.get_ticks_msec() - t2, str(slow_seen), Fs.mark])
	Fs.finished.disconnect(fin2_cb)
	Fs.finished.connect(fin_cb)
	EndWatch.battle_ms = bms
	Fs.finished.disconnect(fin_cb)
	Fs.finished.connect(ds._on_battle_done)
	Fs.state = st1
	Fs.hud.visible = false
	Fs.cam_mode("plan")
	ds.overlay = ov1
	WaveCinematic.force = false
	check(ds.run.state == "over" or (fx_seen.get("rebuilt", false) and fx_seen.get("released", false) and fx_seen.get("live", false)),
		"the field rebuilt after the wave lets the old effects layer off the overlay before freeing it %s" % [fx_seen])
	check(ds.field.sim.stats["kills"] == 0 or ds.field.render.corpses.size() > 0, "the fallen leave bodies on the field")
	check(ds.field.sim.stats["kills"] == 0 or ds.field.stains.stains.size() > 0, "blood stains the ground where they fell")
	printerr("  wave 1 result: state %s, camp %d, troops %d, king %s" % [ds.run.state, ds.run.camp, ds.run.troops_total(), "fell" if ds.field.king_dead else "lives"])
	# #66: modals closed and reopened within a frame leave their deferred layout pass pointing at freed nodes; it must
	# skip them quietly (a typed callback errored "Cannot convert argument 1 from Object to Object")
	for k in 4:
		ds._open_shop()
		ds._menu()
		ds._close_overlay()
		ds._open_shop()
		if k % 2 == 1:
			await frames(1)
	await frames(2)
	ds._fit_modal()  # a second pass on the live modal is harmless
	var live_v: VBoxContainer = ds.overlay.get_meta("v") if ds.overlay != null else null
	check(live_v != null and (live_v.get_parent() as ScrollContainer).custom_minimum_size.y > 0.0 and not ds.field.paused,
		"rapid modal close/reopen: the stale layout passes are skipped and the live modal is still fitted")
	# after the report: the shop, then straight on to the boosters and planning (no camp break)
	ds._after_report()
	await frames(2)
	ds._leave_shop()
	await frames(2)
	check(not ds.has_method("_open_camp") and not ds.run.has_method("camp_action"), "no camp break between waves")
	check(ds.run.state == "plan" or ds.run.state == "over", "the shop leads straight back to planning")
	# finish the run quickly with the rules, then end through the screen
	ds._close_overlay()
	ds.run.close_pack()
	ds.run.pack = {}
	ds.run.state = "over"
	ds.run.won_run = true
	var g0 := int(b["gold"])
	ds._end_run()
	await frames(2)
	check(int(b["gold"]) > g0, "the run banks its haul at home")
	var deck_hall := false
	for e in b["hall"]:
		if e.get("deck", false):
			deck_hall = true
	check(deck_hall, "the run is in the Hall of Fame")
	# the King's camp over the title: every tab opens after a deck run; a leadership point is spent in the King tab
	var tv2 := Hub.new()
	add_child(tv2)
	await frames(3)
	var camp: Camp = tv2.open_camp("general")
	await frames(2)
	check(camp != null and camp.tab == "general", "the King opens the camp on its King tab")
	for t in Camp.TABS:
		camp._set_tab(t[0])
		await frames(1)
	check(camp.tab == "settings", "every camp tab opens after a deck run")
	b["econ"]["lead"]["points"] = 1
	camp._set_tab("general")
	await frames(1)
	camp._lead_point("logistics")
	check(Supply.rank(b["econ"], "logistics") == 1, "a leadership point is spent in the King tab")
	tv2.queue_free()
	await frames(2)
	printerr("deck flow: %d failures" % failures)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://deck_flow_profile.json"))
	get_tree().quit(1 if failures > 0 else 0)


## Every Label and Button text under n, joined (to check what the screen says).
## Place every card still waiting into the first box with a free slot (as a player would, one by one).
func _place_all(ds: DeckScreen) -> void:
	for sid in ds.run.unplaced():
		for b in ds.run.battalions:
			var t := Battalions.free_cell(ds.run, int(b["id"]), sid)
			if t.x >= 0 and ds.run.place(sid, t):
				break
	ds._changed()


func _key(k: Key) -> InputEventKey:
	var e := InputEventKey.new()
	e.keycode = k
	e.pressed = true
	return e


func _all_text(n: Node) -> String:
	if n == null:
		return ""
	var t := ""
	if n is Label:
		t += (n as Label).text + "\n"
	elif n is Button:
		t += (n as Button).text + "\n"
	for c in n.get_children():
		t += _all_text(c)
	return t
