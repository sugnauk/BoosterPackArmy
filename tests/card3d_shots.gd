extends Node
## Screenshots of the 3D cards in the game (not a CI suite: a capture tool for reviews): the pack reveal's spotlight
## (an Immortal and a Renown card in 3D, a Standard Field plate card in the row) and the card inspector's zoom.
##   SHOT_DIR=... xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 \
##     res://tests/card3d_shots.tscn
## Env: SHOT_DIR (where the PNGs go), SHOT_TAG (a name suffix; default the screen width).

var dir := ""
var tag := ""


func wait(s: float) -> void:
	await get_tree().create_timer(s).timeout


func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s_%s.png" % [dir, name, tag])
	printerr("  shot %s_%s" % [name, tag])


func _card(id: String, r: String, hon := "") -> Dictionary:
	var c := DeckCards.make(Data, "recruit", id, 0, r)
	if hon != "":
		c["hon"] = hon
	return c


func _ready() -> void:
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("SHOT_TAG") if OS.get_environment("SHOT_TAG") != "" else str(get_viewport().get_visible_rect().size.x)
	Game.save_path = "user://card3d_shots_profile.json"
	Game.new_profile()
	seed(77)
	var king := KingLook.random(Data, 1)
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var ds := DeckScreen.new(2024)
	add_child(ds)
	await wait(0.3)
	var r: DeckRun = ds.run
	printerr("  3D cards: %s" % ("on" if Card3DView.available() else "OFF"))
	# a pack whose first cards are a Standard recruit, a Renown and an Immortal
	ds._close_overlay()
	r.close_pack()
	r.pending.clear()
	r.pending.append({"kind": "army", "skin": 2, "art": ""})
	var pk := r.open_pack()
	var mine := [_card("hoplite", "rare"), _card("war_chariot", "rare", "fullart"), _card("praetorian", "legendary", "gold")]
	var offers: Array = pk["offers"]
	for i in mini(mine.size(), offers.size()):
		offers[i] = mine[i]
	ds._reveal(pk)
	var po: PackOpening = ds.overlay
	await wait(1.0)
	po._tear()
	await wait(3.2)
	po.tap(0)
	await wait(1.0)
	po.tap(2)
	await wait(1.1)
	await shot("reveal_immortal")
	await wait(2.4)
	po.tap(1)
	await wait(1.1)
	await shot("reveal_renown")
	await wait(2.4)
	await shot("reveal_row")
	ds._close_overlay()
	r.close_pack()
	await wait(0.3)
	# the inspector's zoom: the Immortal in 3D, then a Standard card
	for c in [_card("praetorian", "legendary", "gold"), _card("hoplite", "rare")]:
		var sid := r.add_card(c)
		ds._changed()
		ds._select(sid)
		await wait(0.4)
		ds._open_card_zoom()
		await wait(1.2)
		await shot("zoom_" + ("immortal" if c.has("hon") else "standard"))
		ds._close_card_zoom()
		await wait(0.2)
	printerr("  shots done (%s)" % dir)
	get_tree().quit(0)
