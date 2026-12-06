extends Node
## Frames of the round's end (RoundEnd) for reviews (not a CI suite: a capture tool): a real wave on autopilot, ended on
## cue (every foe struck down, or the king), then the round's end recorded frame by frame on a stepped clock (so a slow
## software renderer still gives an even sequence), then the report.
##   xvfb-run -s "-screen 0 844x390x24" godot --path . --rendering-driver opengl3 --resolution 844x390 --fixed-fps 15 \
##     res://tests/round_end_shots.tscn
## Env: SHOT_DIR (where the frames go: SHOT_DIR/<kind>_<tag>/NNNN.png and <kind>_<tag>_report.png), SHOT_TAG (a name
## suffix), SHOT_KINDS (clear,boss,death by default).

const FPS := 15
var dir := ""
var tag := ""


func frames(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func shot(path: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path)


func _ready() -> void:
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("SHOT_TAG") if OS.get_environment("SHOT_TAG") != "" else str(get_viewport().get_visible_rect().size.x)
	var kinds := (OS.get_environment("SHOT_KINDS") if OS.get_environment("SHOT_KINDS") != "" else "clear,boss,death").split(",")
	for k in kinds:
		await _one(k)
	get_tree().quit(0)


func _one(which: String) -> void:
	Game.save_path = "user://round_end_shots_profile.json"
	Game.new_profile()
	seed(31)
	var king := KingLook.random(Data, 3)
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var ds := DeckScreen.new(4242)
	add_child(ds)
	await frames(2)
	var wv := 1
	if which == "boss":
		for w in range(2, 40):
			if ds.run.is_boss_wave(w):
				wv = w
				break
	LevelTest.prepare(ds, wv, true)  # (the level test's auto army)
	await frames(2)
	ds.field.autopilot = true
	ds._start_wave()
	ds._tally_done()
	printerr("  %s: wave %d, field %s" % [which, ds.run.wave, ds.field.state])
	var g := 0
	while ds.field.state != "battle":
		ds.field._intro_skip = true  # (the opening tour at its hurried pace)
		g += 1
		if g % 60 == 0:
			printerr("    field %s intro %.2f" % [ds.field.state, ds.field.intro_t])
		await get_tree().process_frame
	await frames(FPS * 2)
	var sim := ds.field.sim
	if which == "death":
		sim._kill(0, 0, false)
	else:
		for i in sim.n:
			if sim.team[i] == 1 and sim.alive[i] == 1:
				sim._kill(i, 0, false)
	await frames(1)
	if ds.field.fx:
		ds.field.fx.tally.clear()  # (the cue struck them all down in the king's name: not his real tally)
	printerr("  %s: the end on cue" % which)
	while not is_instance_valid(ds.round_end):
		await get_tree().process_frame
	# hold the report and step the animation's clock one frame at a time
	ds.end_due_ms = Time.get_ticks_msec() + 600000
	var re := ds.round_end
	var vt := {"ms": 0}
	re.clock = func(): return vt["ms"]
	re.ms0 = 0
	var sub := "%s/%s_%s" % [dir, which, tag]
	DirAccess.make_dir_recursive_absolute(sub)
	var n := 0
	while vt["ms"] <= DeckScreen.END_ANIM_MS:
		re._frame()
		await shot("%s/%04d.png" % [sub, n])
		n += 1
		vt["ms"] += 1000 / FPS
	printerr("  %s: %d frames (%s)" % [which, n, re.kind])
	ds.end_due_ms = 1
	await frames(FPS * 2)
	await shot("%s/%s_%s_report.png" % [dir, which, tag])
	ds.queue_free()
	await frames(3)
