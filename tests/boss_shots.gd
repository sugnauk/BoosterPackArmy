extends Node
## Screenshots of the boss portraits for reviews (not a CI suite: a capture tool): the enemy intel on a boss wave (the
## enemy chip's drawer), and a sheet of boss portraits across the ages. It also checks that every campaign boss has a
## low-poly model to show.
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/boss_shots.tscn
## Env: SHOT_DIR (where the PNGs go), SHOT_TAG (a name suffix), SHOT_WAVE (the boss wave, 5), SHOT_SPRITE=1 (the old
## sprite portraits, for a before shot), SHOT_SHEET=1 (the sheet as well).

const SHEET := [5, 9, 13, 18, 22, 29, 40, 50, 64, 77, 95, 100]

var dir := ""
var tag := ""


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func shot(name: String, h := 0) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	if h > 0:
		img = img.get_region(Rect2i(0, 0, img.get_width(), mini(h, img.get_height())))
	img.save_png("%s/%s_%s.png" % [dir, name, tag])
	printerr("  shot %s_%s" % [name, tag])


func _ready() -> void:
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("SHOT_TAG") if OS.get_environment("SHOT_TAG") != "" else str(get_viewport().get_visible_rect().size.x)
	UnitPortrait.force_off = OS.get_environment("SHOT_SPRITE") == "1"
	# every campaign boss has a model to show
	var BS: Dictionary = Data.campaign.get("bosses", {})
	var missing: Array = []
	for w in BS:
		if Units3D.key_for_stage(Data, int(w), "commander") == "":
			missing.append("%s %s" % [w, BS[w]])
	printerr("  bosses with a model: %d / %d %s" % [BS.size() - missing.size(), BS.size(), missing])
	Game.save_path = "user://boss_shots_profile.json"
	Game.new_profile()
	seed(77)
	var w := int(OS.get_environment("SHOT_WAVE")) if OS.get_environment("SHOT_WAVE") != "" else 5
	var ds := DeckScreen.new(2024)
	add_child(ds)
	await frames(3)
	LevelTest.prepare(ds, w, true)
	await frames(10)
	ds._toggle_panel("enemy")
	ds._refresh()
	await frames(40)
	await shot("intel")
	if OS.get_environment("SHOT_SHEET") == "1":
		ds.queue_free()
		await frames(2)
		await _sheet()
	get_tree().quit(0)


## Twelve bosses across the ages, as the intel and the boss's entrance show them.
func _sheet() -> void:
	var bg := ColorRect.new()
	bg.color = Color(0.13, 0.12, 0.11)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var g := GridContainer.new()
	g.columns = 6
	g.add_theme_constant_override("h_separation", 12)
	g.add_theme_constant_override("v_separation", 10)
	g.position = Vector2(24, 24)
	bg.add_child(g)
	var BS: Dictionary = Data.campaign.get("bosses", {})
	for w in SHEET:
		var v := VBoxContainer.new()
		g.add_child(v)
		var p := PanelContainer.new()
		p.add_theme_stylebox_override("panel", UIKit.sbt("inset_light", 3, Vector4(4, 4, 4, 4)))
		v.add_child(p)
		var r := TextureRect.new()
		r.custom_minimum_size = Vector2(190, 190)
		r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		p.add_child(r)
		UnitPortrait.show_still(r, Units3D.key_for_stage(Data, w, "commander"))
		var l := UIKit.label("%d · %s" % [w, str(BS.get(str(w), "?"))], 13, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
		l.custom_minimum_size = Vector2(198, 0)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(l)
	await frames(60)
	await shot("sheet", int(g.position.y + g.size.y + 20.0))
