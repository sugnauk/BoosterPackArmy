extends Node
## Screenshots of the booster packs (not a CI suite: a capture tool for reviews).
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/pack_shots.tscn
## Env: SHOT_DIR (where the PNGs go), SHOT_TAG (a name suffix, e.g. 1280).
## Shots: shop (the war camp's boosters), army_present / army_tear / army_torn / army_reveal (an army pack opened),
## rewards_army / rewards_boss (the battle report's dropped pack), boss_present / boss_tear (a boss pack), gallery
## (every fixed pack, some army and boss packs, at full and tile size).

var dir := ""
var tag := ""
var ds: DeckScreen


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func wait(s: float) -> void:
	await get_tree().create_timer(s).timeout


func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png("%s/%s_%s.png" % [dir, name, tag])
	printerr("  shot %s_%s" % [name, tag])


## The first campaign wave at or after w with (boss) or without a boss pack.
func _wave(w: int, boss: bool) -> int:
	while w < 100:
		var sk := ds.run.skin(w)
		if not sk.is_empty() and ds.run.is_boss_wave(w) == boss and (not boss or sk.get("boss") != null):
			return w
		w += 1
	return 1


func _open(p: Dictionary, name: String) -> void:
	ds._close_overlay()
	ds.run.close_pack()
	ds.run.pending.clear()
	ds.run.pending.append(p)
	ds._open_pack_flow()
	var po: PackOpening = ds.overlay
	await wait(1.2)
	await shot(name + "_present")
	var a := po.pack_box.global_position + Vector2(po.pack_box.size.x * 0.08, po.strip_n * po.pps * 0.5)
	po._press(a)
	po._drag(a + Vector2(po.pack_box.size.x * 0.5, 0))
	await frames(2)
	await shot(name + "_tear")
	if name == "army":
		po._tear()
		await wait(0.22)
		await shot(name + "_torn")
		await wait(3.0)
		po.skip()
		await wait(2.0)
		await shot(name + "_reveal")
	ds._close_overlay()
	ds.run.close_pack()


func _report(w: int, boss: bool, name: String) -> void:
	ds._close_overlay()
	var sk := ds.run.skin(w)
	var rep := {"wave": w, "army": str(sk.get("army", "")), "stacks": {}, "gold": 12, "lost": 3, "healed": 2}
	if boss:
		rep["premium"] = str(sk.get("fid", Data.deck_f.keys()[0]))
		rep["boss_pack"] = str((sk["boss"] as Dictionary)["name"])
	else:
		rep["army_pack"] = str(sk.get("fid", ""))
	ds._end_wave(rep, {}, {})
	await wait(0.6)
	await shot(name)
	ds._close_overlay()


func _gallery() -> void:
	ds._close_overlay()
	var vp := get_viewport().get_visible_rect().size
	var cl := CanvasLayer.new()
	cl.layer = 120
	add_child(cl)
	var bg := ColorRect.new()
	bg.color = Color("12161b")
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	cl.add_child(bg)
	var ids := ["age_1", "age_2", "age_3", "age_4", "age_5", "age_6", "age_7", "age_8", "age_9", "age_10", "shop_attack",
		"shop_support", "shop_elite", "shop_mythic", "legend"]
	var infos: Array = []
	for id in ids:
		infos.append(PackArt.info({"kind": "free", "art": id}))
	var A: Array = PackArt.meta()["armies"].keys()
	var B: Array = PackArt.meta()["bosses"].keys()
	A.sort_custom(func(a, b): return int(a) < int(b))
	B.sort_custom(func(a, b): return int(a) < int(b))
	for k in [A[2], A[A.size() / 2], A[A.size() - 1]]:
		infos.append(PackArt.info({"kind": "army", "art_id": int(k)}))
	for k in [B[0], B[B.size() / 2], B[B.size() - 1], B[B.size() / 3]]:
		infos.append(PackArt.info({"kind": "boss", "art_id": int(k)}))
	var cols := 11
	var h := (vp.y - 30.0) / 2.0
	var cw := (vp.x - 20.0) / cols
	h = minf(h, cw / 0.625 - 6.0)
	for i in infos.size():
		var c := PackArt.make(infos[i], h if i < 22 else h, h < 200.0)
		c.position = Vector2(10 + (i % cols) * cw, 10 + (i / cols) * (h + 10))
		bg.add_child(c)
	await wait(0.4)
	await shot("gallery")
	cl.queue_free()


func _ready() -> void:
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("SHOT_TAG") if OS.get_environment("SHOT_TAG") != "" else str(get_viewport().get_visible_rect().size.x)
	Game.save_path = "user://pack_shots_profile.json"
	Game.new_profile()
	seed(77)
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	ds = DeckScreen.new(2024)
	add_child(ds)
	await frames(3)
	var r: DeckRun = ds.run
	ds._close_overlay()
	r.close_pack()
	r.pending.clear()
	r.wave = 14
	await frames(4)
	# the shop: a Recruit booster, an Age booster, a Mythic
	r.gold = 60
	var kinds := [["recruit", ""], ["age", "age3"], ["mythic", ""]]
	for i in mini(3, r.shop.size()):
		var K: Dictionary = Data.deck_rec["shop"]["kinds"][kinds[i][0]]
		r.shop[i] = {"kind": kinds[i][0], "style": kinds[i][1], "name": K["name"], "desc": K["desc"], "wrap": K.get("wrap", ""),
			"price": int(K["price"]), "sold": false}
		if kinds[i][1] != "":
			r.shop[i]["name"] = "%s Booster" % Data.deck_rec["styles"][kinds[i][1]]["name"]
			r.shop[i]["desc"] = Data.deck_rec["styles"][kinds[i][1]]["desc"]
	ds._open_shop()
	await wait(0.8)
	await shot("shop")
	ds._close_overlay()
	var aw := _wave(14, false)
	await _open({"kind": "army", "skin": aw, "art": ""}, "army")
	await _report(aw, false, "rewards_army")
	await _report(3, true, "rewards_boss")
	await _open({"kind": "boss", "skin": 3, "art": "", "legend": false}, "boss")
	await _gallery()
	get_tree().quit(0)
