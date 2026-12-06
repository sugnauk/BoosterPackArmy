extends Node
## King preview stills (not a CI suite: a capture tool for art reviews): a row of KingLooks as the old pixel sprite
## (KingPixelView at 80x100 through the pixel shader) above the same look as a live low-poly preview (the same view at
## full resolution with MSAA, no pixel shader).
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 res://tests/king_shots.tscn
## Env: SHOT_DIR (default user://), KING_N (looks, default 6).

func _ready() -> void:
	var dir := OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else "user://"
	var n := int(OS.get_environment("KING_N")) if OS.get_environment("KING_N") != "" else 5
	Game.muted_saves = true
	var bg := ColorRect.new()
	bg.color = Color(0.17, 0.16, 0.2)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var looks: Array = []
	for i in n:
		looks.append(KingLook.random(Data, 72 + i * 13, true))
	for i in looks.size():
		var k: Dictionary = looks[i]
		var old := KingPixelView.new()
		var a := KingPixelView.rect(old, 3.0)
		a.position = Vector2(12 + i * 252, 10)
		bg.add_child(a)
		old.show_look(Data, k)
		var hi := KingPixelView.new(Vector2i(480, 600))
		hi.msaa_3d = Viewport.MSAA_4X
		var b := TextureRect.new()
		b.add_child(hi)
		b.texture = hi.get_texture()
		b.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		b.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		b.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		b.size = Vector2(240, 300)
		b.position = Vector2(12 + i * 252, 330)
		bg.add_child(b)
		hi.show_look(Data, k)
	for f in 20:
		await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(dir.path_join("king_before_after.png"))
	get_tree().quit(0)
