extends Node
## Films the title stills from the live title scene itself (TitleLive): each age's first frame, the first shot of its
## camera loop at the start of its clock, 16:9 at the stills' size, on the desktop's High preset. The still is then the
## very picture the live scene fades in over, so the change from one to the other is hard to see. Run by
## tools/gen_title_art.py --stills, which turns the PNGs into assets/gen/ui/title/<era>.webp:
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 \
##     res://tools/title_stills.tscn
## Env: STILLS_DIR (where the PNGs go; default user://), STILLS_ERAS (a comma list; default every age in the data).

const SETTLE := 6  # frames drawn at the first frame before the capture (the models' first draws, the glow)


func _ready() -> void:
	var dir := OS.get_environment("STILLS_DIR")
	if dir == "":
		dir = "user://"
	Game.muted_saves = true
	Engine.set_meta("title_no_guard", true)
	Engine.set_meta("gfx_level", Gfx.HIGH)
	var eras: Array = Array(OS.get_environment("STILLS_ERAS").split(",", false))
	if eras.is_empty():
		eras = TitleLive.data().keys()
	var fails := 0
	for era in eras:
		var lv := TitleLive.new(era)
		add_child(lv)
		for k in 1200:
			await get_tree().process_frame
			if lv.built:
				break
		if not lv.built or get_viewport().get_visible_rect().size != Vector2(1280, 720):
			printerr("  %s: not built (%s)" % [era, get_viewport().get_visible_rect().size])
			fails += 1
			lv.queue_free()
			continue
		lv.set_process(false)  # held at the first frame
		lv.vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		lv.t = 0.0
		lv._step(0.0)
		for k in SETTLE:
			await RenderingServer.frame_post_draw
		var img := lv.vp.get_texture().get_image()
		img.convert(Image.FORMAT_RGB8)
		img.save_png("%s/%s.png" % [dir, era])
		print("  %s: %s" % [era, img.get_size()])
		lv.queue_free()
		await get_tree().process_frame
	get_tree().quit(1 if fails > 0 else 0)
