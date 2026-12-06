class_name Hub
extends CanvasLayer
## The title menu, and the hub between runs: one big PLAY (straight into a run) with a dock either side: the Binder,
## the King, Records | Settings, Fullscreen, Sound. Runs are the whole game; what carries over between them is the
## Binder (BinderRules), the King's look, the records and the settings. The Binder and the Camp's tabs (the King,
## Records, Settings) open full screen over the title, each with a way back.

signal start_run(seed: int)
signal start_test(wave: int, auto: bool)  # [level test] a practice run at any wave (LevelPicker, never saved)

const LOGO_SIZE := Vector2(549, 207)  # the title logo's on-screen size (its picture is 3x this)
var root: Control
var sound_btn: Button  # the dock's Sound toggle
var overlay: CanvasLayer  # the Binder, a Camp tab or the King creator over the title
var binder: Binder


func _ready() -> void:
	UIKit.key_art_backdrop(self, 0.0, true)  # live in 3D where the device can (TitleLive)
	root = Control.new()
	root.name = "Title"
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	UIKit.region(root, "battle")  # the title's buttons: Field Iron, with the amber PLAY
	# the logo where the web loader has it (the upper sky), the actions low over the army
	var top := VBoxContainer.new()
	top.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	top.anchor_top = 0.07
	top.add_theme_constant_override("separation", 2)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(top)
	# tools/gen_logo3d.py (the low-poly logo): rendered at 3x (1647x621) and drawn at LOGO_SIZE on desktop, so it stays
	# crisp on phones and retina screens; smaller on phones and short screens (the canvas stretches to fill a small
	# screen, so full size filled a third of it), filtered smooth
	var logo_tex := UIKit.tex("res://assets/gen/ui/logo.png")
	var logo := UIKit.tex_rect(logo_tex, LOGO_SIZE.x / logo_tex.get_width())
	logo.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS  # (mipmapped on import: clean at 1/3 and below)
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE  # (so it can be drawn smaller than the picture)
	logo.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	top.add_child(logo)
	var tag := UIKit.label("Every pack is an army. Build it, lead it, bring it home.", 22, UIKit.BONE, HORIZONTAL_ALIGNMENT_CENTER)
	top.add_child(tag)
	var h := HBoxContainer.new()
	h.name = "Dock"
	h.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	h.offset_top = -170
	h.offset_bottom = -50
	h.grow_horizontal = Control.GROW_DIRECTION_BOTH
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 10)
	root.add_child(h)
	h.add_child(_dock_btn("Binder", "pack", open_binder.bind("")))
	h.add_child(_dock_btn("King", "crown", open_camp.bind("general")))
	h.add_child(_dock_btn("Records", "scroll", open_camp.bind("records")))
	var march := UIKit.play_button("PLAY", march)
	march.name = "Play"
	march.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(march)
	h.add_child(_dock_btn("Settings", "disk", open_camp.bind("settings")))
	h.add_child(_dock_btn("Fullscreen", "eye", _fullscreen))
	sound_btn = _dock_btn("Sound", "rally", _toggle_sound)
	h.add_child(sound_btn)
	_show_sound()
	# phone-sized menus: the logo, the line under it and the dock at 85% of their old phone size, so the scene shows
	# (the dock's buttons stay 65 units square: ~94 px under a phone's 1.45 UI scale, well over a 44 pt tap target)
	var fit := func():
		var small := Gfx.phone() or root.size.y < 560.0
		logo.custom_minimum_size = LOGO_SIZE * (0.57 if small else 1.0)
		tag.add_theme_font_size_override("font_size", 19 if small else 22)
		h.scale = Vector2.ONE * (0.85 if small else 1.0)
		h.pivot_offset = Vector2(h.size.x * 0.5, h.size.y)
	root.resized.connect(fit)
	h.resized.connect(fit)
	fit.call()
	var ver := UIKit.label(UIKit.version() + "   ·   Tip: on iPhone, tap Share, then Add to Home Screen, to play fullscreen.", 14, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	ver.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	ver.offset_top = -34
	root.add_child(ver)
	# [level test] small, in the corner: practise any wave (LevelPicker)
	var lt := UIKit.button("Level test", open_level_test, 14, Vector2(120, 40))
	lt.name = "LevelTest"
	lt.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	lt.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	lt.grow_vertical = Control.GROW_DIRECTION_BEGIN
	lt.offset_right = -10
	lt.offset_bottom = -8
	lt.modulate.a = 0.8
	root.add_child(lt)
	UIKit.slam_in(logo, 0.35, "")
	Sound.music("music_village")
	if Game.bpa_note != "":
		toast(Game.bpa_note)  # a one-time note from loading the save (an interrupted run)
		Game.bpa_note = ""


## A square dock button: an icon over a small label.
func _dock_btn(text: String, ic: String, cb: Callable) -> Button:
	var b := UIKit.button("", cb, 13, Vector2(76, 76))
	b.name = "Dock" + text
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var vb := VBoxContainer.new()
	vb.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vb.alignment = BoxContainer.ALIGNMENT_CENTER
	vb.add_theme_constant_override("separation", 2)
	vb.name = "V"
	vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var icr := UIKit.tex_rect(UIKit.icon(ic), 2.0)
	icr.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	vb.add_child(icr)
	var l := UIKit.label(text, 13, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	l.name = "Text"
	vb.add_child(l)
	b.add_child(vb)
	return b


func toast(text: String, col: Color = UIKit.GOLD) -> void:
	var l := UIKit.label(text, 18, col, HORIZONTAL_ALIGNMENT_CENTER)
	l.name = "Toast"
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	l.custom_minimum_size = Vector2(640, 0)
	l.grow_horizontal = Control.GROW_DIRECTION_BOTH
	l.offset_top = 12
	root.add_child(l)
	var tw := l.create_tween()
	tw.tween_interval(6.0)
	tw.tween_property(l, "modulate:a", 0.0, 0.8)
	tw.tween_callback(l.queue_free)


## PLAY: a new run (a new player makes their King first).
func march() -> void:
	if overlay != null:
		return
	UIKit.sfx("horn", -8.0)
	if not bool(KingLook.ensure(Data, Game.p["bpa"]).get("created", false)) and not Engine.has_meta("headless_test"):
		open_king_creator(march)
		return
	Game.save()
	if not Engine.has_meta("headless_test"):
		await _mustering()  # (the run's first load is heavy: say so on screen before it starts)
	start_run.emit(randi() % 1000000)


var _marching := false


## Instant feedback for PLAY: the screen dims and says the army is mustering, drawn for two frames before the run's
## heavy first load (the packs, the battlefield) takes the main thread; the run's own screen replaces it.
func _mustering() -> void:
	if _marching:
		return
	_marching = true
	var cl := CanvasLayer.new()
	cl.layer = 100
	add_child(cl)
	var dim := ColorRect.new()
	dim.color = Color(0.05, 0.04, 0.04, 0.72)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	cl.add_child(dim)
	var l := UIKit.label("MUSTERING THE ARMY...", 34, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	l.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	l.grow_horizontal = Control.GROW_DIRECTION_BOTH
	l.grow_vertical = Control.GROW_DIRECTION_BOTH
	cl.add_child(l)
	await get_tree().process_frame
	await get_tree().process_frame
	_marching = false


func _overlay(layer_n: int) -> CanvasLayer:
	close_overlay()
	overlay = CanvasLayer.new()
	overlay.layer = layer_n
	add_child(overlay)
	return overlay


func close_overlay() -> void:
	if overlay != null:
		overlay.queue_free()
	overlay = null
	binder = null


## [level test] The wave picker over the title: a pick starts a test run there.
func open_level_test() -> LevelPicker:
	var layer := _overlay(26)
	var lp := LevelPicker.new()
	lp.name = "LevelPicker"
	layer.add_child(lp)
	lp.closed.connect(close_overlay)
	lp.chosen.connect(func(w: int, auto: bool):
		close_overlay()
		start_test.emit(w, auto))
	return lp


## The King creator over the title; `then` runs once he is made.
func open_king_creator(then := Callable()) -> void:
	var layer := _overlay(30)
	var kc := KingCreator.new()
	layer.add_child(kc)
	kc.done.connect(func():
		close_overlay()
		if then.is_valid():
			then.call())


## The Binder over the title (a page id opens on that page).
func open_binder(page := "") -> Binder:
	var layer := _overlay(22)
	binder = Binder.new().setup(Game.p, page)
	layer.add_child(binder)
	binder.closed.connect(close_overlay)
	return binder


## A Camp tab ("general" the King, "records", "settings") full screen over the title, with a way back.
func open_camp(tab: String) -> Camp:
	var layer := _overlay(25)
	var camp := Camp.new()
	UIKit.region(camp, "plan")  # the King, Records and Settings
	layer.add_child(camp)
	camp.offset_top = 58
	camp.edit_king.connect(func(): open_king_creator(open_camp.bind("general")))
	camp._set_tab.call_deferred(tab)
	var head := PanelContainer.new()
	UIKit.region(head, "plan")
	head.add_theme_stylebox_override("panel", UIKit.sbt("panel_main", 5, Vector4(14, 6, 14, 6)))
	head.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	head.custom_minimum_size = Vector2(0, 58)
	layer.add_child(head)
	var h := HBoxContainer.new()
	head.add_child(h)
	var t := UIKit.title_label({"general": "THE KING", "settings": "SETTINGS"}.get(tab, tab.to_upper()), 34, UIKit.GOLD)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(t)
	var back := UIKit.style(UIKit.button("Back", close_overlay, 18, Vector2(170, 44)), "primary")
	back.name = "Back"
	h.add_child(back)
	return camp


func _sound_on() -> bool:
	var S: Dictionary = Game.p["settings"]
	return bool(S.get("music", true)) or bool(S.get("sfx", true))


## The dock's Sound button: music and effects both off, or both back on (the same switches as Settings).
func _toggle_sound() -> void:
	var on := not _sound_on()
	Game.p["settings"]["music"] = on
	Game.p["settings"]["sfx"] = on
	Game.save()
	Sound.refresh_music()
	if on:
		UIKit.sfx("click")
	_show_sound()


func _show_sound() -> void:
	var on := _sound_on()
	sound_btn.get_node("V/Text").text = "Sound" if on else "Muted"
	sound_btn.modulate = Color(1, 1, 1) if on else Color(0.62, 0.62, 0.66)


func _fullscreen() -> void:
	var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)
