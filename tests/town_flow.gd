extends Node
## Drives the real Town screen (scripts/town/town_view.gd): it opens as the hub, a building is placed through the build
## drawer and the ghost (and by tapping), roads are painted, a building is upgraded from its info card, the era advance
## renovates every sprite, missing era art falls back, a raid damages a building, the hero offer is accepted and
## declined, and the Binder opens and turns its pages.
##   godot --headless --path . res://tests/town_flow.tscn

var failures := 0


func check(cond: bool, msg: String) -> void:
	if not cond:
		failures += 1
		printerr("FAIL: " + msg)
	else:
		printerr("ok  - " + msg)


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func _ready() -> void:
	get_tree().create_timer(120.0).timeout.connect(func():
		printerr("FAIL: town flow timed out")
		get_tree().quit(1))
	Engine.set_meta("headless_test", true)
	Game.save_path = "user://town_flow_profile.json"
	Game.new_profile()
	var king := KingLook.random(Data, 1)
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var p: Dictionary = Game.p
	var T := TownRules.town(p)
	T["coin"] = 5000

	# the hub opens
	var tv := TownView.new()
	tv.fx_speed = 25.0
	add_child(tv)
	await frames(3)
	var non_road := 0
	for bld in T["buildings"]:
		if str(bld["type"]) != "road":
			non_road += 1
	check(tv.map.vis.size() == non_road and non_road == 4, "the town opens with a sprite for every building (the campfire and three homes)")
	var spr: Sprite2D = tv.map.vis[int(TownRules.building_at(p, Vector2i(0, 0))["id"])]["spr"]
	check(spr.texture != null and spr.texture.resource_path.ends_with("campfire/wonder_1.png"), "the wonder wears the campfire's art")
	check(tv.era_title.text.contains("CAMPFIRE") and tv.era_btn.visible, "the top bar names the era and offers the next")
	check(tv.map.roads.size() == 5, "the starter path is drawn as road tiles")

	# placing through the drawer and the ghost
	tv.toggle_drawer()
	check(tv.drawer.visible and tv.drawer_row.has_node("Type_homes") and (tv.drawer_row.get_node("Type_workshop") as Button).disabled
		and not tv.drawer_row.has_node("Type_market"), "the build drawer lists unlocked types (and next era's, locked)")
	(tv.drawer_row.get_node("Type_homes") as Button).pressed.emit()
	check(tv.mode == "place" and tv.map.ghost.visible and tv.place_bar.visible, "tapping a type shows the placement ghost")
	tv.set_ghost_cell(Vector2i(0, 0))
	check(not tv.map.ghost_ok and tv.place_ok_btn.disabled and tv.place_msg.text.contains("room"), "the ghost turns red over the campfire, with the reason")
	tv.set_ghost_cell(Vector2i(3, 3))
	check(tv.map.ghost_ok and not tv.place_ok_btn.disabled, "and green on free land")
	var homes := TownRules.count_type(p, "homes")
	var coin := int(T["coin"])
	tv.place_ok_btn.pressed.emit()
	await frames(1)
	check(TownRules.count_type(p, "homes") == homes + 1 and int(T["coin"]) < coin, "Build places it and pays")
	var placed := TownRules.building_at(p, Vector2i(3, 3))
	check(not placed.is_empty() and tv.map.vis.has(int(placed["id"])), "the new home gets its sprite")
	# tapping: the first tap moves the ghost, a second tap on it builds
	var cell := Vector2i(-4, 3)
	var scr := tv.get_canvas_transform() * TownArt.iso(cell.x, cell.y)
	tv._tap(scr)
	check(tv.ghost_cell == cell, "a tap moves the ghost there")
	tv._tap(scr)
	check(TownRules.building_at(p, cell).get("type", "") == "homes", "tapping the ghost again builds")
	tv.cancel_mode()
	check(tv.mode == "" and not tv.map.ghost.visible, "Done leaves placement")

	# roads paint and autotile
	tv.enter_place("road")
	for c in [Vector2i(-3, -2), Vector2i(-3, -1), Vector2i(-3, 0)]:
		tv._paint(c)
	check(TownRules.is_road(p, Vector2i(-3, -1)) and TownRules.road_mask(p, -3, -1) == 1 | 4 and tv.map.roads.has(Vector2i(-3, 0)), "dragging paints joined-up road")
	tv.confirm_place()  # the bar's second button toggles the eraser
	tv._paint(Vector2i(-3, 0))
	check(not TownRules.is_road(p, Vector2i(-3, 0)), "the eraser takes road up")
	tv.cancel_mode()

	# depth: a home against the wonder's near (+x) side draws after it, though its front corner is no further forward
	var side := TownRules.place(p, "homes", 2, -1)
	tv._changed()
	var wid := int(TownRules.building_at(p, Vector2i(0, 0))["id"])
	check(not side.is_empty() and (tv.map.vis[int(side["id"])]["wrap"] as Node2D).position.y > (tv.map.vis[wid]["wrap"] as Node2D).position.y,
		"a small building in front of the wonder's side is drawn over it")

	# the info card: upgrade, move, sell
	var hid := int(placed["id"])
	tv.open_info(hid)
	check(tv.info.visible and tv.info.find_child("Upgrade", true, false) != null, "tapping a building opens its card with an upgrade")
	(tv.info.find_child("Upgrade", true, false) as Button).pressed.emit()
	await frames(1)
	check(int(TownRules.find(p, hid)["level"]) == 2 and (tv.map.vis[hid]["spr"] as Sprite2D).texture.resource_path.ends_with("homes_2.png"), "upgrading raises the level and the sprite")
	(tv.info.find_child("Move", true, false) as Button).pressed.emit()
	check(tv.mode == "move", "Move picks it up")
	tv.set_ghost_cell(Vector2i(3, -4))
	tv.confirm_place()
	check(int(TownRules.find(p, hid)["x"]) == 3 and int(TownRules.find(p, hid)["y"]) == -4, "and puts it down elsewhere")
	tv.open_info(hid)
	var c0 := int(T["coin"])
	(tv.info.find_child("Sell", true, false) as Button).pressed.emit()
	check(TownRules.find(p, hid).is_empty() and int(T["coin"]) > c0 and not tv.map.vis.has(hid), "selling refunds and removes the sprite")

	# the era advance renovates every sprite
	p["bpa"]["journal"]["stages"]["3"] = 1
	T["coin"] = 10000
	tv.refresh()
	check(tv.era_btn.text == "Advance!", "the era button lights up when the gate is open")
	tv.open_era_panel()
	var adv: Button = tv.popup.find_child("Advance", true, false)
	check(adv != null and not adv.disabled, "the era panel offers the advance")
	adv.pressed.emit()
	await tv.advance_done
	check(TownRules.era_of(p) == 1 and tv.map.land == TownRules.bounds(p), "Troy: the land grows")
	var all_troy := true
	for id in tv.map.vis:
		var s: Sprite2D = tv.map.vis[id]["spr"]
		all_troy = all_troy and s.texture != null and s.texture.resource_path.contains("/troy/")
	check(all_troy, "every building now wears Troy's art")
	tv.toggle_drawer()
	check(tv.drawer_row.has_node("Type_workshop"), "and Troy's new buildings are in the drawer")
	tv.toggle_drawer()

	var trees_up := true
	for t in tv.map.trees:
		trees_up = trees_up and (t["wrap"] as Node2D).modulate.a == 1.0
	check(not tv.map.trees.is_empty() and trees_up and tv.map.fading.is_empty(), "the new wilds' trees have risen with the land")
	# a barracks musters the era's guard, who patrol the streets
	var bx := Vector2i(-3, 3)
	TownRules.place(p, "road", -1, 3)
	TownRules.place(p, "road", -1, 4)
	TownRules.place(p, "barracks", -3, 3)
	tv._changed()
	await frames(3)
	var guards := tv.map.walkers.filter(func(w): return w.get("guard", false))
	check(TownRules.building_at(p, bx).get("type", "") == "barracks" and not guards.is_empty(), "guards patrol by the barracks")
	check((guards[0]["spr"] as Sprite2D).scale == Vector2.ONE if not guards.is_empty() else false, "in their army's soldier sprite")
	var res := tv.map.walkers.filter(func(w): return not w.get("guard", false) and int(w["hero"]) < 0)
	check(not res.is_empty() and (res[0]["spr"] as Sprite2D).scale == Vector2(2, 2), "residents are drawn at 2x to read at 1x zoom")

	# missing era art falls back to the nearest earlier era that has it
	var late := TownArt.building(12, "homes", 2)
	check(not late.is_empty() and int(late["era_shown"]) <= 12 and late["tex"] != null, "a late era without art yet falls back to an earlier era's")
	check(TownArt.road(12, 5) != null, "and so do its roads")

	# raids: the stub settles one; a loss damages a building, shown with smoke
	T["next_raid"] = tv._now() - 5.0
	tv._refresh_raid()
	check(tv.raid_btn.visible, "a raid at the gates shows the warning")
	tv._settle_raid(false)
	var dmg := {}
	for bld in T["buildings"]:
		if bld.get("damaged", false):
			dmg = bld
	check(not dmg.is_empty() and tv.map.vis[int(dmg["id"])].has("smoke") and not tv.raid_btn.visible, "a lost raid leaves a smoking building")
	tv.open_info(int(dmg["id"]))
	(tv.info.find_child("Repair", true, false) as Button).pressed.emit()
	check(not TownRules.find(p, int(dmg["id"]))["damaged"] and not tv.map.vis[int(dmg["id"])].has("smoke"), "Repair fixes it")
	tv._close_info()

	# the hero offer
	var hc := DeckCards.make(Data, "monster", str(Data.deck_m.keys()[1]), 0, "epic")
	T["hero_offer"] = {"card": hc, "kills": 61, "run": 1}
	tv.show_hero_offer()
	check(tv.offer_popup != null and tv.offer_popup.find_child("Accept", true, false) != null, "a waiting hero offer pops up")
	(tv.offer_popup.find_child("Accept", true, false) as Button).pressed.emit()
	await frames(1)
	var H: Array = p["bpa"]["heroes_v2"]
	check(H.size() == 1 and int(H[0]["kills"]) == 61 and (T["hero_offer"] as Dictionary).is_empty(), "Accept makes a hero")
	tv.toggle_drawer()
	var mon := tv.drawer_row.get_node_or_null("Monument_%d" % int(H[0]["id"]))
	check(mon != null, "their monument is in the build drawer")
	(mon as Button).pressed.emit()
	tv.set_ghost_cell(Vector2i(-5, 4))
	check(tv.confirm_place(), "the monument is placed")
	var mb := TownRules.building_at(p, Vector2i(-5, 4))
	check(str(mb.get("type", "")) == "hero_monument" and tv.map.vis[int(mb["id"])].has("statue"), "with the hero as a statue on its plinth")
	T["hero_offer"] = {"card": hc, "kills": 12, "run": 2}
	tv.show_hero_offer()
	(tv.offer_popup.find_child("Decline", true, false) as Button).pressed.emit()
	check((T["hero_offer"] as Dictionary).is_empty() and H.size() == 1, "Decline lets it go")

	# walkers on the roads
	await frames(5)
	check(tv.map.walkers.size() > 0 and tv.map.walkers.size() <= TownMap.MAX_WALKERS, "residents walk the roads")

	# the binder
	var rids: Array = Data.deck_rec["units"].keys().filter(func(id): return Data.deck_rec["units"][id].has("n"))
	for u in DeckCards.RAR.size():
		TownRules.binder_add(p, DeckCards.make(Data, "recruit", str(rids[u]), 0, DeckCards.RAR[u]))
	var bn := tv.open_binder("recruits")
	await frames(2)
	check(bn != null and bn.page_id == "recruits" and bn.left.get_child_count() == bn.per_sheet(), "the binder opens on a page of pockets")
	var filled := 0
	for g in [bn.left, bn.right]:
		for pk in g.get_children():
			if pk.has_node("Card"):
				filled += 1
	check(filled >= 1, "collected cards fill their pockets")
	check(bn.sheets() > 1, "a big page spans several sheets")
	bn.flip(1)
	await get_tree().create_timer(0.5).timeout
	check(bn.sheet == 1, "the page turns")
	bn.show_page("era_troy")
	check(not bn.claim_btn.visible, "an unfinished page has nothing to claim")
	bn.closed.emit()
	await frames(1)
	check(tv.binder == null, "the binder closes back to the town")

	# Play starts a run
	var got := [-1]
	tv.start_run.connect(func(sd: int): got[0] = sd)
	tv.play_btn.pressed.emit()
	check(got[0] >= 0, "Play starts a deck run")

	printerr("town flow: %d failures" % failures)
	get_tree().quit(1 if failures > 0 else 0)
