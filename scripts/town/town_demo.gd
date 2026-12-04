class_name TownDemo
extends RefCounted
## Screenshot previews of the Town (web only, never saved; main.gd routes ?demo=town and ?demo=binder here):
##   ?demo=town&era=N     a sample town grown to era N (0-12): road grid, every unlocked type, a hero monument
##       &advance=1         plays the era advance after &wait=S seconds (&slow=N: N times slower, for captures); (the next gate counts as beaten, the coin is there)
##       &place=<type>      opens placement with the ghost; &road=1 shows road painting; &drawer=1 the build drawer
##       &info=<type>       the info card of the first building of that type; &offer=1 the hero offer
##       &raid=1            a raid at the gates (and a damaged building); &heroes=1 the hero list; &zoom=N
##       &arrive=0          the conquered armies' folk already live here (no New arrivals parade);
##       &parade=S          after S seconds the two newest armies arrive and march in (with &zoom=N the camera looks at that edge)
##   ?demo=binder           a well-thumbed binder (&page=<id>, &sheet=N; &hon=1: with cards with honours)


static func _int(q: String, key: String, dflt: int) -> int:
	var m := RegEx.create_from_string("[?&]%s=(-?\\d+)" % key).search(q)
	return int(m.get_string(1)) if m else dflt


static func _str(q: String, key: String) -> String:
	var m := RegEx.create_from_string("[?&]%s=([a-z_0-9]+)" % key).search(q)
	return m.get_string(1) if m else ""


## Grows a town at `era`: the starter campfire, a grid of roads every six tiles, blocks of workplaces and homes, some
## upgraded, a hero with a monument. Deterministic per era.
static func fill(p: Dictionary, era: int, now: float) -> void:
	var b: Dictionary = p["bpa"]
	b.erase("town")
	TownRules.ensure(p, now)
	var T := TownRules.town(p)
	for e in range(1, mini(era + 2, TownRules.eras().size())):
		var g: Array = TownRules.era_def(e)["gate"]
		if not g.is_empty():
			b["journal"]["stages"][str(int(g[0]))] = 1
	T["coin"] = 1_000_000_000
	while TownRules.era_of(p) < era and TownRules.advance(p):
		pass
	var bd := TownRules.bounds(p)
	for y in range(bd.position.y, bd.end.y):
		for x in range(bd.position.x, bd.end.x):
			if posmod(x - 2, 6) == 0 or posmod(y - 2, 6) == 0:
				TownRules.place(p, "road", x, y)
	var rng := RandomNumberGenerator.new()
	rng.seed = 77 + era
	var bigs := ["food", "workshop", "market", "barracks", "food", "workshop"]
	var cells: Array = []
	for y in range(bd.position.y, bd.end.y):
		for x in range(bd.position.x, bd.end.x):
			cells.append(Vector2i(x, y))
	# workplaces first, on the corners of the blocks
	for c in cells:
		if posmod(c.x, 3) == 0 and posmod(c.y, 3) == 0 and rng.randf() < 0.5:
			var t: String = bigs[rng.randi() % bigs.size()]
			if TownRules.place_check(p, t, c.x, c.y) != "":
				t = "food"
			TownRules.place(p, t, c.x, c.y)
	# then homes along the roads, a few decorations, some open grass
	for c in cells:
		if not TownRules.fits(p, "homes", c.x, c.y):
			continue
		var by_road := false
		for d in TownRules.DIRS:
			by_road = by_road or TownRules.is_road(p, c + d)
		var roll := rng.randf()
		if by_road and roll < 0.78:
			TownRules.place(p, "homes", c.x, c.y)
		elif roll < 0.18:
			TownRules.place(p, "decor", c.x, c.y)
	for bld in T["buildings"]:
		if str(bld["type"]) != "road" and rng.randf() < 0.25 + era * 0.05:
			TownRules.upgrade(p, int(bld["id"]))
			if rng.randf() < 0.4:
				TownRules.upgrade(p, int(bld["id"]))
	# a hero with a monument by the wonder, another waiting in the stores
	var rids: Array = Data.deck_rec["units"].keys().filter(func(id): return Data.deck_rec["units"][id].has("n"))
	var h1 := DeckCards.make(Data, "recruit", str(rids[3]), 0, "legendary")
	TownRules.accept_hero(p, h1)
	var hid := int(b["heroes_v2"][-1]["id"])
	for c in cells:
		if TownRules.place_check(p, "hero_monument", c.x, c.y, {"hero": hid}) == "" and absi(c.x) + absi(c.y) <= 4:
			TownRules.place(p, "hero_monument", c.x, c.y, {"hero": hid})
			break
	TownRules.accept_hero(p, DeckCards.make(Data, "monster", str(Data.deck_m.keys()[2]), 0, "epic"))
	T["coin"] = int(TownRules.era_def(mini(era + 1, 12))["milestone"]) + 340 + era * 97
	T["last_tick"] = now
	T["bank"] = 0.0
	T["next_raid"] = now + 3600.0 * 8.0


## A raid at the gates, and a building it already damaged.
static func raid(p: Dictionary, now: float) -> void:
	var T := TownRules.town(p)
	if TownRules.era_of(p) < 1:
		return
	T["next_raid"] = now - 10.0
	TownRules.next_raid(p, now)
	for bld in T["buildings"]:
		if str(bld["type"]) in ["workshop", "food", "market"]:
			bld["damaged"] = true
			break


static func fill_binder(p: Dictionary) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var R := ["common", "common", "uncommon", "rare", "epic", "legendary", "mythic"]
	var ids: Array = Data.deck_rec["units"].keys()
	for i in ids.size():
		if rng.randf() < 0.55:
			var rc := TownBinder.slot_card("recruit:" + str(ids[i]), R[rng.randi() % R.size()])
			if not rc.is_empty():
				TownRules.binder_add(p, rc)
	for mid in Data.deck_m:
		if rng.randf() < 0.7:
			TownRules.binder_add(p, DeckCards.make(Data, "monster", str(mid), 0, R[rng.randi() % R.size()]))
	for pg in ["army_troy", "army_achaea", "army_egypt", "army_sparta"]:
		for s in TownRules.page_def(pg)["slots"]:
			if pg == "army_troy" or rng.randf() < 0.45:
				var c := TownBinder.slot_card(str(s), R[rng.randi() % R.size()])
				if not c.is_empty():
					TownRules.binder_add(p, c)


static func run(host: Node, q: String) -> void:
	var now := Time.get_unix_time_from_system()
	var p: Dictionary = Game.p
	if not p["bpa"].has("king") or not p["bpa"]["king"].get("created", false):
		var k := KingLook.random(Data, 3)
		k["created"] = true
		p["bpa"]["king"] = k
	var era := clampi(_int(q, "era", 2), 0, TownRules.eras().size() - 1)
	fill(p, era, now)
	if q.contains("arrive=0"):
		TownRules.folk_mark_seen(p)  # the conquered folk already live here: no arrivals parade
	if q.contains("raid=1"):
		raid(p, now)
	if q.contains("demo=binder"):
		fill_binder(p)
		if q.contains("hon=1"):
			for hc in CardFinish.showcase(Data):
				TownRules.binder_add(p, hc)
	if q.contains("offer=1"):
		var oc := DeckCards.make(Data, "faction", "troy", 2, "epic")
		oc["skin"] = 3
		TownRules.town(p)["hero_offer"] = {"card": oc, "kills": 87, "run": 1}
	var tv := TownView.new()
	host.add_child(tv)
	for i in 3:
		await host.get_tree().process_frame
	var zm := _int(q, "zoom", 0)
	if zm > 0:
		tv.zoom_to(zm)
	var pd := _int(q, "parade", -1)
	if pd >= 0:
		# the newest armies arrive after S seconds, with the camera on the edge they march in by
		await host.get_tree().create_timer(float(pd)).timeout
		var A := TownRules.folk_armies(p)
		TownRules.town(p)["folk_seen"] = A.slice(0, maxi(0, A.size() - 2))
		tv.check_arrivals()
		await host.get_tree().process_frame
		var route := tv.map._parade_route()
		if not route.is_empty() and zm > 1:
			var c: Vector2i = route[-1]
			tv.cam.position = tv.map.position + TownArt.iso(c.x - 2, c.y - 2)
			tv._clamp_cam()
		return
	if q.contains("demo=binder"):
		var bn := tv.open_binder(_str(q, "page"))
		for i in _int(q, "sheet", 0):
			await host.get_tree().create_timer(0.5).timeout
			bn.flip(1)
		return
	if q.contains("drawer=1"):
		tv.toggle_drawer()
	var pl := _str(q, "place")
	if pl != "":
		tv.enter_place(pl)
		var cm := RegEx.create_from_string("cell=(-?\\d+),(-?\\d+)").search(q)
		if cm:
			tv.set_ghost_cell(Vector2i(int(cm.get_string(1)), int(cm.get_string(2))))
	if q.contains("road=1"):
		tv.enter_place("road")
	var inf := _str(q, "info")
	if inf != "":
		for bld in TownRules.town(p)["buildings"]:
			if str(bld["type"]) == inf:
				tv.open_info(int(bld["id"]))
				break
	if q.contains("heroes=1"):
		tv.open_heroes()
	if q.contains("power=1"):
		tv.open_power()
	if q.contains("eras=1"):
		tv.open_era_panel()
	if q.contains("advance=1"):
		await host.get_tree().create_timer(float(_int(q, "wait", 2))).timeout
		var sl := _int(q, "slow", 1)
		Engine.time_scale = 1.0 / maxf(1.0, sl)  # captures in slow browsers
		await tv.do_advance()
		Engine.time_scale = 1.0
