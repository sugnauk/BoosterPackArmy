extends Node3D
## PHASE 1 mockup of 3D trading cards (scripts/deck/card3d/card3d.gd): a Standard, a Renown and an Immortal card
## tilting under one light. Not a CI suite. Capture (one GIF's frames, a still, a perf line):
##   SHOT_DIR=scratch/card3d xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 \
##     --resolution 1280x720 --fixed-fps 15 res://tests/card3d_demo.tscn
## Without SHOT_DIR it just runs.

const LIGHT := Vector3(-0.5, 0.7, 0.8)
var cards: Array = []
var t := 0.0


func _ready() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.05, 0.045, 0.06)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.6, 0.68)
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var cam := Camera3D.new()
	cam.fov = 38.0
	cam.position = Vector3(0, 0, 4.3)
	add_child(cam)
	var db: DataDB = Data
	var spec := [["hoplite", "", "rare"], ["war_chariot", "fullart", "rare"], ["praetorian", "gold", "legendary"]]
	for i in spec.size():
		var c := DeckCards.make(db, "recruit", spec[i][0], 0, spec[i][2])
		if spec[i][1] != "":
			c["hon"] = spec[i][1]
		var k := Card3D.new().setup(c)
		k.position = Vector3((i - 1) * 1.6, 0.05, 0)
		add_child(k)
		k.set_light(LIGHT)
		cards.append(k)
	for k in cards:
		await k.bake_face()
	var dir := OS.get_environment("SHOT_DIR")
	if dir == "":
		return
	DirAccess.make_dir_recursive_absolute(dir)
	# 4 s at 15 fps (run with --fixed-fps 15), then a still and the frame time
	for f in 60:
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/f_%03d.png" % [dir, f])
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/still.png" % dir)
	var t0 := Time.get_ticks_usec()
	for f in 120:
		await get_tree().process_frame
	var ms := (Time.get_ticks_usec() - t0) / 120000.0
	printerr("PERF %.2f ms/frame, texture mem %.1f MB, video mem %.1f MB, draw calls %d" % [ms,
		Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0,
		Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0,
		Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])
	get_tree().quit()


func _process(delta: float) -> void:
	t += delta
	for i in cards.size():
		var k: Card3D = cards[i]
		var ph := t * TAU / 4.0 + i * 0.6
		k.aim = Vector2(sin(ph) * 0.75, sin(ph * 2.0) * 0.3)  # (the card turns toward its aim)
