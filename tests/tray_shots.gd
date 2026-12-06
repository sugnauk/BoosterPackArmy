extends Node
## Screenshots of the placement tray for reviews (not a CI suite: a capture tool): a mixed hand (every category) on the
## bench, everyone with some placed, a card selected (the inspector open), and one category picked in the tray's tabs.
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/tray_shots.tscn
## Env: SHOT_DIR (where the PNGs go), SHOT_TAG (a name suffix), SHOT_CAT (the category the filtered shot picks).

var dir := ""
var tag := ""


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png("%s/%s_%s.png" % [dir, name, tag])
	printerr("  shot %s_%s" % [name, tag])


## A mixed hand: a few troops of each category, an economy card and a captured leader.
func _hand() -> Array:
	var want := {"brawler": 3, "reach": 2, "ranged": 3, "support": 2, "economy": 1}
	var ids: Array = Data.deck_rec["units"].keys()
	ids.sort()
	var out: Array = []
	for id in ids:
		var u: Dictionary = Data.deck_rec["units"][id]
		var cat := str(u.get("cat", ""))
		if bool(u.get("retired", false)) or bool(u.get("refund", false)) or int(want.get(cat, 0)) <= 0:
			continue
		want[cat] = int(want[cat]) - 1
		out.append(DeckCards.make(Data, "recruit", str(id), 0, ["common", "uncommon", "rare"][out.size() % 3]))
	var fids: Array = Data.deck_f.keys()
	fids.sort()
	out.append(DeckCards.make(Data, "commander", str(fids[0]), 0, "legendary"))
	return out


func _ready() -> void:
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("SHOT_TAG") if OS.get_environment("SHOT_TAG") != "" else str(get_viewport().get_visible_rect().size.x)
	Game.save_path = "user://tray_shots_profile.json"
	Game.new_profile()
	seed(77)
	var ds := DeckScreen.new(2024)
	add_child(ds)
	await frames(3)
	var r: DeckRun = ds.run
	ds._close_overlay()
	r.close_pack()
	r.pending.clear()
	for c in _hand():
		r.add_card(c)
	ds._changed()
	await frames(30)
	printerr("  %d cards held" % r.stacks.size())
	await shot("bench")
	# a few placed (the box slots taken), then everyone shown
	var placed := 0
	for st in r.stacks.duplicate():
		for b in r.battalions:
			for t in Battalions.cells_of(r, int(b["id"])):
				if placed < 3 and r.board.is_free(t) and r.board.tile_of(int(st["sid"])) == Vector2i(-1, -1):
					ds._place(int(st["sid"]), t)
					placed += 1
	ds.tray_filter = "all"
	ds._changed()
	await frames(30)
	await shot("all")
	ds._select(int(r.stacks[4]["sid"]))
	ds._refresh()
	await frames(30)
	await shot("selected")
	ds._deselect()
	if "tray_cat" in ds:
		ds.set("tray_cat", OS.get_environment("SHOT_CAT") if OS.get_environment("SHOT_CAT") != "" else "ranged")
		ds._refresh()
		await frames(30)
		await shot("filtered")
	get_tree().quit(0)
