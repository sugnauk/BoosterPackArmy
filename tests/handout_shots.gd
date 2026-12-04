extends Node
## Screenshots and frame sequences of the starting hand, the pack hand-outs and the waiting-pack stack (not a CI suite:
## a capture tool for reviews). Run at a fixed frame rate so the animations step evenly however slow the capture is:
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 --fixed-fps 20 \
##     res://tests/handout_shots.tscn
## Env: SHOT_DIR (where the PNGs go; sequences in SHOT_DIR/seq_<name>_<tag>/), SHOT_TAG (a name suffix, e.g. 1280),
## SHOT_ONLY=start (just the starting hand's still).
## Stills: start_hand, start_picked, army_handout_mid, army_handout_end, boss_handout_mid, boss_handout_end,
## legend_handout_end, stack, shop_open_now. Sequences: start, army, boss, legend, stack.

var dir := ""
var tag := ""
var ds: DeckScreen
var rec := ""
var rec_n := 0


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


var rec_f := 0


## Every other frame of a sequence (10 a second at --fixed-fps 20), as a JPEG (fast enough not to drag the capture).
func _post_draw() -> void:
	if rec == "":
		return
	rec_f += 1
	if rec_f % 2 == 0:
		return
	var img := get_viewport().get_texture().get_image()
	img.save_jpg("%s/seq_%s_%s/%04d.jpg" % [dir, rec, tag, rec_n], 0.9)
	rec_n += 1


func record(name: String) -> void:
	DirAccess.make_dir_recursive_absolute("%s/seq_%s_%s" % [dir, name, tag])
	rec = name
	rec_n = 0


func stop() -> void:
	printerr("  sequence %s_%s: %d frames" % [rec, tag, rec_n])
	rec = ""


## The first campaign wave at or after w with (boss) or without a boss pack.
func _wave(w: int, boss: bool) -> int:
	while w < 100:
		var sk := ds.run.skin(w)
		if not sk.is_empty() and ds.run.is_boss_wave(w) == boss and (not boss or sk.get("boss") != null):
			return w
		w += 1
	return 1


func _handout(p: Dictionary, name: String, mid: float, total: float) -> void:
	ds._close_overlay()
	ds.run.close_pack()
	ds.run.pending.clear()
	ds.run.pending.append(p)
	await frames(2)
	record(name)
	ds._open_pack_flow(true)
	await wait(mid)
	await shot(name + "_handout_mid")
	await wait(total - mid)
	await shot(name + "_handout_end")
	stop()
	ds._close_overlay()
	ds.run.close_pack()


func _ready() -> void:
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("SHOT_TAG") if OS.get_environment("SHOT_TAG") != "" else str(get_viewport().get_visible_rect().size.x)
	RenderingServer.frame_post_draw.connect(_post_draw)
	Game.save_path = "user://handout_shots_profile.json"
	Game.new_profile()
	seed(77)
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	ds = DeckScreen.new(2024)
	add_child(ds)
	var r: DeckRun = ds.run
	# the starting hand: pick three, and the first flies in from its tile
	await wait(0.8)
	await shot("start_hand")
	if OS.get_environment("SHOT_ONLY") == "start":  # (a quick check of the hand's layout)
		get_tree().quit(0)
		return
	record("start")
	await wait(0.5)
	for i in [1, 2, 4]:
		ds._toggle_start(i)
		await wait(0.45)
	await shot("start_picked")
	await wait(0.4)
	ds._confirm_start()
	await wait(2.0)
	stop()
	# (the three starting packs, opened)
	while ds.overlay is PackOpening:
		var po: PackOpening = ds.overlay
		po.instant = true
		po.skip()
		var vw: Array = po.views
		for i in mini(2, vw.size()):
			ds._card_tap(vw, i)
		ds._finish_pack(vw)
		await frames(2)
	r.wave = 14
	await frames(4)
	# the hand-outs: a beaten army's pack, a boss's, a Legend
	await _handout({"kind": "army", "skin": _wave(14, false), "art": ""}, "army", 1.05, 2.9)
	await _handout({"kind": "boss", "skin": 3, "art": "", "legend": false}, "boss", 0.95, 3.4)
	await _handout({"kind": "legend"}, "legend", 1.0, 2.8)
	# the waiting packs: bought ones fanned in the corner of the field, the shop's Open now, then Open all
	ds._close_overlay()
	r.close_pack()
	r.pending.clear()
	for p in [{"kind": "attack"}, {"kind": "age", "style": "age3"}, {"kind": "support"}]:
		p["bought"] = true
		r.pending.append(p)
	r.gold = 60
	ds._refresh()
	await wait(1.0)
	await shot("stack")
	record("stack")
	await wait(0.8)
	ds._open_shop()
	await wait(0.8)
	ds._buy(0)
	await wait(1.1)
	await shot("shop_open_now")
	ds._leave_shop()
	await wait(4.8)  # the stack nudges now and then
	ds._open_all()
	await wait(1.6)
	stop()
	get_tree().quit(0)
