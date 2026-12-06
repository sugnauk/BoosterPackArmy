extends Node
## Captured army-pack cards as the game draws them (a review capture, not a CI suite): each sample's plain face and its
## Bronze Honour face (the Full Art), in a grid. Writes $SHOT_DIR/army_cards_$SHOT_TAG.png and a JSON of the cells.
##   xvfb-run -s "-screen 0 1360x1000x24" godot --path . --rendering-driver opengl3 --resolution 1360x1000 res://tests/army_model_shots.tscn

const SAMPLES := [[12, 0], [20, 2], [25, 1], [28, 0], [33, 0], [37, 3], [42, 2], [49, 1], [60, 4], [66, 1], [72, 0],
	[80, 2], [92, 0], [101, 0], [107, 2], [116, 4]]
const K := 2.4
const COLS := 8


func _ready() -> void:
	var dir := OS.get_environment("SHOT_DIR")
	var tag := OS.get_environment("SHOT_TAG")
	var db: DataDB = Data
	var run := DeckRun.new(db, 4242)
	var bg := ColorRect.new()
	bg.color = Color("12161b")
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var cw := 60.0 * K + 10.0
	var ch := 84.0 * K + 34.0
	var cells: Array = []
	var es := CampaignAges.endless_skins()
	var i := 0
	for S in SAMPLES:
		var w := int(S[0])
		var fid := str(run.skin(w).get("fid", run.wave_def(w)["army"]))
		var c := run.captured(fid, int(S[1]), "epic", w)
		var art := int(es[(w - 101) % es.size()]) if w > 100 else CampaignAges.skin_of(w)
		var army := str(CampaignAges.skin_def(art).get("army", ""))
		for hon in ["", "holo"]:
			var cc: Dictionary = c.duplicate(true)
			if hon != "":
				cc["hon"] = hon
			var v := DeckCardView.new().setup(cc, K, true)
			v.position = Vector2(8 + (i % COLS) * cw, 8 + (i / COLS) * ch)
			bg.add_child(v)
			var lb := UIKit.label("w%d %s" % [w, army] if hon == "" else "", 12, Color.WHITE)
			lb.position = v.position + Vector2(0, 84.0 * K + 2)
			bg.add_child(lb)
			cells.append({"wave": w, "u": int(S[1]), "hon": hon, "x": v.position.x, "y": v.position.y, "w": 60.0 * K,
				"h": 84.0 * K + 30, "title": DeckCards.title(db, cc), "model": Units3D.key_for_card(db, cc), "army": army})
			i += 1
	for f in 90:
		await get_tree().process_frame
	await get_tree().create_timer(2.0).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/army_cards_%s.png" % [dir, tag])
	var fo := FileAccess.open("%s/army_cards_%s.json" % [dir, tag], FileAccess.WRITE)
	fo.store_string(JSON.stringify(cells, " "))
	get_tree().quit(0)
