extends Node
## Screenshots and frame sequences of the packs' feel (not a CI suite: a capture tool for reviews): the pointer over
## the shop's packs and the waiting stack (tilt, lean, wiggle, press), then two openings: one torn by a slow drag
## (ticks, sparks along the tear, the rumble, the foil flare and rarity ring) with the face-down cards hovered and turned
## one by one (the shiver and the foil flash), and one torn by a tap (the wind-up) holding a Mythic (glints, hold).
## The pointer is driven through real input events, so the hover goes through the same path a mouse does.
##   xvfb-run -s "-screen 0 1280x720x24" godot --path . --rendering-driver opengl3 --resolution 1280x720 --fixed-fps 20 \
##     res://tests/juice_shots.tscn
## Env: SHOT_DIR (where the PNGs go; sequences in SHOT_DIR/seq_<name>_<tag>/), SHOT_TAG (a name suffix, e.g. 1280).
## Stills: shop_hover, stack_hover, open_present, open_tear, open_torn, open_hover, open_flip, open_done, tap_windup,
## tap_mythic. Sequences: shop, stack, open, tap.

var dir := ""
var tag := ""
var ds: DeckScreen
var rec := ""
var rec_n := 0
var rec_f := 0
var mouse := Vector2.ZERO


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


## Move the pointer to p (a motion event, as a mouse would send).
func move(p: Vector2) -> void:
	var e := InputEventMouseMotion.new()
	e.position = p
	e.global_position = p
	e.relative = p - mouse
	e.button_mask = MOUSE_BUTTON_MASK_LEFT if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) else 0
	mouse = p
	get_viewport().warp_mouse(p)
	Input.parse_input_event(e)


## Glide the pointer from a to b over s seconds.
func glide(a: Vector2, b: Vector2, s: float, held := false) -> void:
	var n := maxi(2, int(s * 20.0))
	for j in n + 1:
		var p := a.lerp(b, float(j) / n)
		var e := InputEventMouseMotion.new()
		e.position = p
		e.global_position = p
		e.relative = p - mouse
		e.button_mask = MOUSE_BUTTON_MASK_LEFT if held else 0
		mouse = p
		get_viewport().warp_mouse(p)
		Input.parse_input_event(e)
		await get_tree().process_frame


func button(p: Vector2, down: bool) -> void:
	var e := InputEventMouseButton.new()
	e.position = p
	e.global_position = p
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = down
	e.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
	Input.parse_input_event(e)


func click(p: Vector2) -> void:
	await glide(mouse, p, 0.2)
	button(p, true)
	await frames(3)
	button(p, false)


## The packs under a node (each PackArt.make carries a PackHover), left to right.
func _packs(root: Node) -> Array:
	var out: Array = []
	for h in root.find_children("Hover", "PackHover", true, false):
		if (h as PackHover).art.is_visible_in_tree():
			out.append((h as PackHover).art)
	out.sort_custom(func(a, b): return a.get_global_rect().position.x < b.get_global_rect().position.x)
	return out


## Sweep the pointer over each pack: in at the left, across, and on to the next.
func _sweep(packs: Array, each: float) -> void:
	for a in packs:
		var r: Rect2 = (a as Control).get_global_rect()
		await glide(mouse, r.position + Vector2(r.size.x * 0.15, r.size.y * 0.35), 0.25)
		await glide(mouse, r.position + Vector2(r.size.x * 0.85, r.size.y * 0.65), each)


## A pack opened with the given rarities dealt (so the rarer effects are sure to show).
func _open_with(p: Dictionary, rars: Array) -> PackOpening:
	ds._close_overlay()
	ds.run.close_pack()
	ds.run.pending.clear()
	ds.run.pending.append(p)
	var pk: Dictionary = ds.run.open_pack({"at": 0})
	var offers: Array = pk["offers"]
	for i in offers.size():
		offers[i]["r"] = rars[i % rars.size()]
	ds._reveal(pk)
	return ds.overlay as PackOpening


func _ready() -> void:
	dir = OS.get_environment("SHOT_DIR") if OS.get_environment("SHOT_DIR") != "" else ProjectSettings.globalize_path("user://")
	tag = OS.get_environment("SHOT_TAG") if OS.get_environment("SHOT_TAG") != "" else str(get_viewport().get_visible_rect().size.x)
	RenderingServer.frame_post_draw.connect(_post_draw)
	Game.save_path = "user://juice_shots_profile.json"
	Game.new_profile()
	seed(91)
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	ds = DeckScreen.new(2024)
	add_child(ds)
	var r: DeckRun = ds.run
	var vp := get_viewport().get_visible_rect().size
	mouse = vp / 2.0
	await wait(0.6)
	# (the starting hand: the first three, opened at once)
	for i in [0, 1, 2]:
		ds._toggle_start(i)
	ds._confirm_start()
	await frames(2)
	while ds.overlay is PackOpening:
		var po0: PackOpening = ds.overlay
		po0.instant = true
		po0.skip()
		var vw: Array = po0.views
		for i in mini(2, vw.size()):
			ds._card_tap(vw, i)
		ds._finish_pack(vw)
		await frames(2)
	# the shop: the pointer over each booster, then a press on one (it is bought and flies to the stack)
	r.gold = 80
	r.pending.clear()
	ds._refresh()
	ds._open_shop()
	await wait(0.8)
	record("shop")
	var shop := _packs(ds.overlay)
	await _sweep(shop.slice(0, 4), 0.7)
	await shot("shop_hover")
	if shop.size() > 1:
		var b: Rect2 = (shop[1] as Control).get_global_rect()
		await glide(mouse, b.get_center(), 0.3)
		await wait(0.3)
		await click(b.get_center())
		await wait(1.2)
	stop()
	ds._leave_shop()
	# the stack of waiting packs
	for p in [{"kind": "attack"}, {"kind": "age", "style": "age3"}]:
		p["bought"] = true
		r.pending.append(p)
	ds._refresh()
	await wait(0.6)
	record("stack")
	await glide(mouse, vp / 2.0, 0.2)
	await _sweep(_packs(ds.pack_stack), 0.55)
	await shot("stack_hover")
	await glide(mouse, vp * Vector2(0.4, 0.4), 0.4)
	await wait(0.6)
	stop()
	# a pack torn by a slow drag, its cards hovered and turned one by one
	await glide(mouse, vp * Vector2(0.3, 0.3), 0.1)
	var po := _open_with({"kind": "attack", "bought": true}, ["common", "rare", "legendary", "uncommon", "epic"])
	record("open")
	await wait(1.1)
	var pr := po.pack_box.get_global_rect()
	await glide(mouse, pr.position + pr.size * Vector2(0.2, 0.5), 0.5)
	await glide(mouse, pr.position + pr.size * Vector2(0.8, 0.4), 0.7)
	await shot("open_present")
	var a := po.pack_box.global_position + Vector2(po.pack_box.size.x * 0.06, po.strip_n * po.pps * 0.5)
	await glide(mouse, a, 0.3)
	button(a, true)
	await frames(2)
	var mid := a + Vector2(po.pack_box.size.x * 0.55, 0)
	await glide(a, mid, 0.9, true)
	await shot("open_tear")
	await glide(mid, a + Vector2(po.pack_box.size.x * 0.95, 0), 0.4, true)
	button(mouse, false)
	await wait(0.25)
	await shot("open_torn")
	while po.state != "reveal":
		await frames(1)
	await wait(0.3)
	var order: Array = [0, 1, 3, 4, 2]
	for i in order:
		if i >= po.views.size():
			continue
		var cv: Control = po.views[i]
		var c := cv.get_global_rect().get_center()
		await glide(mouse, c, 0.25)
		await wait(0.45)
		if i == 4:
			await shot("open_hover")
		await click(c)
		if i == 2:
			await wait(0.12)
			await shot("open_flip")
		await wait(0.9)
		while po.show_i >= 0:
			await wait(0.6)
			po._end_showcase()
			await wait(0.3)
	await wait(0.6)
	await shot("open_done")
	stop()
	ds._close_overlay()
	r.close_pack()
	# a pack torn by a tap (the wind-up), with a Mythic inside: the glints, then a held card
	var po2 := _open_with({"kind": "age", "style": "age5", "bought": true}, ["uncommon", "mythic", "rare", "common", "legendary"])
	record("tap")
	await wait(2.4)
	var c2 := po2.pack_box.get_global_rect().get_center()
	await glide(mouse, c2, 0.3)
	button(c2, true)
	await frames(2)
	button(c2, false)
	await wait(0.1)
	await shot("tap_windup")
	while po2.state != "reveal":
		await frames(1)
	await wait(0.4)
	var m: Control = po2.views[1]
	var mc := m.get_global_rect().get_center()
	await glide(mouse, mc, 0.3)
	await wait(0.5)
	button(mc, true)
	await wait(0.6)
	await shot("tap_mythic")
	await wait(0.5)
	button(mc, false)
	await wait(2.2)
	stop()
	get_tree().quit(0)
