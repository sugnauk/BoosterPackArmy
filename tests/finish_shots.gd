extends Node
## Screenshots of the wrapper finishes (not a CI suite: a capture tool for reviews; tools/pack_art/finishes.py).
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/finish_shots.tscn
## Env: SHOT_DIR (where the PNGs go), SHOT_TAG (a name suffix).
## Shots: shop (Elite, Mythic, Legend, General, Warlord boosters), start (the starting hand), opening (a finished pack
## being opened), gallery_a / gallery_b (every finish at full size, two moments of its animation, with the boss pack's
## War-Scorched for reference).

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
	# each finish on a pack of its tier (the kind that wears it, or a pack its tier's pool gives it to)
	var rows := [[{"kind": "boss", "art_id": 10}, ""],
		[{"kind": "premium", "wrap": "shop_elite"}, "frostbitten"], [{"kind": "elite"}, "verdigris"],
		[{"kind": "mythic"}, "shrapnel"], [{"kind": "mythic", "art": "age_5", "wrap": "age_5"}, "blood_oath"],
		[{"kind": "legend", "wrap": "legend"}, "gilded"], [{"kind": "general"}, "stormglass"],
		[{"kind": "warlord", "wrap": "age_4"}, "obsidian"], [{"kind": "warlord"}, "meteor"]]
	var cols := 5
	var h := minf((vp.y - 40.0) / 2.0, (vp.x - 20.0) / cols / 0.625 - 6.0)
	var cw := (vp.x - 20.0) / cols
	for i in rows.size():
		var I := PackArt.info(rows[i][0])
		if rows[i][1] != "":
			I["finish"] = rows[i][1]
		var c := PackArt.make(I, h)
		c.position = Vector2(10 + (i % cols) * cw, 10 + (i / cols) * (h + 14))
		bg.add_child(c)
		var lb := UIKit.label("%s  (tier %d)" % [str(rows[i][1]) if rows[i][1] != "" else "war-scorched (baked)", int(I["tier"])], 13,
			Color.WHITE)
		lb.position = c.position + Vector2(0, h - 4)
		bg.add_child(lb)
	await wait(0.5)
	await shot("gallery_a")
	await wait(0.9)
	await shot("gallery_b")
	cl.queue_free()


func _ready() -> void:
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("SHOT_TAG") if OS.get_environment("SHOT_TAG") != "" else str(get_viewport().get_visible_rect().size.x)
	Game.save_path = "user://finish_shots_profile.json"
	Game.new_profile()
	seed(77)
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	ds = DeckScreen.new(2024)
	add_child(ds)
	await frames(3)
	if ds.overlay != null and str(ds.overlay.name) == "StartHand":
		await wait(0.8)
		await shot("start")
	var r: DeckRun = ds.run
	ds._close_overlay()
	r.close_pack()
	r.pending.clear()
	r.wave = 14
	await frames(4)
	r.gold = 999
	var kinds := ["elite", "mythic", "legend", "general", "warlord"]
	r.shop.clear()
	for k in kinds:
		var K: Dictionary = Data.deck_rec["shop"]["kinds"][k]
		r.shop.append({"kind": k, "style": "", "name": K["name"], "desc": K["desc"], "wrap": K.get("wrap", ""),
			"price": int(K["price"]), "sold": false})
	ds._open_shop()
	await wait(0.8)
	await shot("shop")
	ds._close_overlay()
	r.pending.append({"kind": "mythic", "style": "", "bought": true})
	ds._open_pack_flow()
	await wait(1.2)
	await shot("opening")
	ds._close_overlay()
	r.close_pack()
	r.pending.clear()
	await _gallery()
	get_tree().quit(0)
