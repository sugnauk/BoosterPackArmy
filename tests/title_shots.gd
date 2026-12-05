extends Node
## Screenshots of the title (not a CI suite: a capture tool for reviews): the hub over its backdrop, live 3D or 8-bit.
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 --fixed-fps 30 \
##     res://tests/title_shots.tscn
## Env: SHOT_DIR (where the PNGs go), SHOT_TAG (a name suffix), TITLE_MODE (lowpoly | pixel), TITLE_ERA (a TITLE_SCENES
## id: shown instead of this slot's), PHONE=1 (phone limits and UI scale: the phone's HUD and live-title settings), SEQ=N (N more
## frames after the still (from SEQ_T0 s on the loop), TITLE_T=a,b,.. stills at those times on the camera loop; every SEQ_EVERY-th frame (default 3), the clock at SEQ_SPEED (default 1)).

var dir := ""
var tag := ""


func _ready() -> void:
	dir = OS.get_environment("SHOT_DIR")
	if dir == "":
		dir = "user://"
	tag = OS.get_environment("SHOT_TAG")
	Game.muted_saves = true
	Engine.set_meta("title_no_guard", true)  # (a fixed 30 fps capture would trip the live title's guard)
	if OS.get_environment("PHONE") == "1":  # a phone: its limits and its 1.45 UI scale (UIKit.auto_scale)
		Engine.set_meta("phone_limits", true)
		get_tree().root.content_scale_factor = 1.45
	var mode := OS.get_environment("TITLE_MODE")
	Game.p["settings"]["title_bg"] = mode if mode != "" else "lowpoly"
	Game.p["settings"].erase("title_still")
	var era := OS.get_environment("TITLE_ERA")
	var hub := Hub.new()
	add_child(hub)
	var c: Control = hub.get_node("KeyArt")
	if era != "":  # this era's still and live scene, whatever the clock says
		var art: CoverArt = c.get_node("Art")
		art.texture = UIKit.tex("res://assets/gen/ui/title/%s.webp" % era)
		art.set_meta("scene", "res://assets/gen/ui/title/%s.webp" % era)
	var live: TitleLive = null
	for k in 900:
		await get_tree().process_frame
		live = c.get_node_or_null("Live")
		if mode == "pixel" and k > 40:
			break
		if live != null and live.built and live.modulate.a >= 0.999:
			break
	printerr("  live: %s %s" % [live != null and live.built, c.get_children().map(func(n): return n.name)])
	await shot("title")
	var ts := OS.get_environment("TITLE_T")  # stills along the camera loop: "0,9,22" (seconds)
	if ts != "" and live != null:
		for v in ts.split(","):
			live.t = float(v)
			live._step(0.0)
			live.vp.render_target_update_mode = SubViewport.UPDATE_ONCE
			await get_tree().process_frame
			await shot("t%s" % v)
	var n := int(OS.get_environment("SEQ"))
	if n > 0:
		if OS.get_environment("SEQ_T0") != "" and live != null:  # where on the camera loop the sequence starts
			live.t = float(OS.get_environment("SEQ_T0"))
		Engine.time_scale = maxf(1.0, float(OS.get_environment("SEQ_SPEED")))
		var every := maxi(1, int(OS.get_environment("SEQ_EVERY")) if OS.get_environment("SEQ_EVERY") != "" else 3)
		for f in n:
			for k in every:
				await get_tree().process_frame
			await shot("seq_%03d" % f)
	get_tree().quit()


func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png("%s/%s_%s.png" % [dir, name, tag])
