extends Node
## Routes between the village and the running expedition.
## Web-only preview hooks (never touch the save): ?demo=pack, ?demo=battle

var current: Node
var portrait_layer: CanvasLayer
var splash: CanvasLayer


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().root.theme = UIKit.theme()
	get_tree().root.content_scale_factor = float(Game.p["settings"].get("ui_scale", 1.0)) * UIKit.auto_scale()
	if OS.has_feature("web"):
		var q := str(JavaScriptBridge.eval("location.search", true))
		if q.contains("demo="):
			_demo(q)
			return
	show_screen()
	_build_portrait_guard()
	if OS.has_feature("web") and not Engine.has_meta("splashed"):
		_build_splash()


## Phones held upright get a "turn sideways" card and the game pauses until they do.
func _build_portrait_guard() -> void:
	portrait_layer = CanvasLayer.new()
	portrait_layer.layer = 100
	portrait_layer.process_mode = Node.PROCESS_MODE_ALWAYS
	portrait_layer.visible = false
	add_child(portrait_layer)
	var bg := ColorRect.new()
	bg.color = Color(0.06, 0.05, 0.08)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	portrait_layer.add_child(bg)
	var v := VBoxContainer.new()
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 30)
	portrait_layer.add_child(v)
	var phone := Panel.new()
	phone.custom_minimum_size = Vector2(220, 120)
	phone.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	phone.add_theme_stylebox_override("panel", UIKit.box(Color(0.15, 0.12, 0.1), UIKit.GOLD, 6, 18, 0))
	v.add_child(phone)
	v.add_child(UIKit.label("Turn your phone sideways", 64, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Booster Pack Army is played in landscape.", 40, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))


func _process(_d: float) -> void:
	if portrait_layer == null:
		return
	var sz := get_viewport().get_visible_rect().size
	var upright := sz.y > sz.x * 1.05
	if upright != portrait_layer.visible:
		portrait_layer.visible = upright
		get_tree().paused = upright or splash != null


## A title card on the web: the first tap unlocks audio and can go fullscreen.
func _build_splash() -> void:
	get_tree().paused = true
	splash = CanvasLayer.new()
	splash.layer = 90
	splash.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(splash)
	var bg := ColorRect.new()
	bg.color = Color(0.05, 0.04, 0.07, 0.96)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	splash.add_child(bg)
	var v := VBoxContainer.new()
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 18)
	splash.add_child(v)
	v.add_child(UIKit.label("BOOSTER PACK ARMY", 56, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Every pack is an army. Bring them home alive.", 22, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 16)
	row.add_child(UIKit.button("Play", _start.bind(false), 28, Vector2(220, 80)))
	row.add_child(UIKit.button("Play fullscreen", _start.bind(true), 24, Vector2(260, 80)))
	v.add_child(row)
	v.add_child(UIKit.label(UIKit.version(), 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Tip: on iPhone, tap Share, then Add to Home Screen, to play fullscreen.", 16, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))


func _start(fullscreen: bool) -> void:
	if fullscreen:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	Engine.set_meta("splashed", true)
	get_tree().paused = false
	Sound.refresh_music()
	splash.queue_free()
	splash = null


func show_screen() -> void:
	if current:
		current.queue_free()
		current = null
	var bpa: Dictionary = Game.p["bpa"]
	if bpa["run"] is Dictionary:
		var f := Field.new(bpa["run"])
		f.ended.connect(func(_s): show_screen.call_deferred())
		current = f
	else:
		# home: the live village with the camp menu as its side panel (the deckbuilder and the expedition both start from its Play tab; the old card-battle mode is retired)
		var h := Home.new()
		h.deploy.connect(func(_r): show_screen.call_deferred())
		h.raid_start.connect(_start_raid)
		h.start_run.connect(_start_run)
		current = h
	current.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(current)


func _start_run(sd: int) -> void:
	if current:
		current.queue_free()
	var d := DeckScreen.new(sd)
	d.ended.connect(func(): show_screen.call_deferred())
	d.process_mode = Node.PROCESS_MODE_PAUSABLE
	current = d
	add_child(d)


func _start_raid() -> void:
	if current:
		current.queue_free()
	var r := Raid.new()
	r.ended.connect(func(): show_screen.call_deferred())
	r.process_mode = Node.PROCESS_MODE_PAUSABLE
	current = r
	add_child(r)


func _on_set_out(army_ids: Array, pack_uids: Array, daily: bool = false) -> void:
	Game.start_expedition(army_ids, pack_uids, GameState.daily_seed() if daily else randi(), daily)
	show_screen.call_deferred()


func _demo(q: String) -> void:
	Game.muted_saves = true
	var layer := CanvasLayer.new()
	add_child(layer)
	var bg := ColorRect.new()
	bg.color = Color(0.1, 0.08, 0.12)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.add_child(bg)
	if q.contains("demo=pack"):
		# Find a seed with both a foil and a holo, so every finish shows.
		var army := {}
		for s in 400:
			army = PackRules.open_pack(Data, {"f": "frost", "tier": "night", "seed": 1000 + s}, 1)
			var fins := {}
			for c in army["cards"]:
				fins[c["fin"]] = true
			if fins.has("foil") and fins.has("holo"):
				break
		var pv := PackView.new()
		layer.add_child(pv)
		pv.open(army, "frost", "night")
		pv.finished.connect(func(): get_tree().reload_current_scene())
	else:
		var mine := PackRules.starter_army(Data, 1, 3)
		mine["cards"][0]["lead"] = true
		mine["cards"][1]["fin"] = "foil"
		mine["cards"][2]["fin"] = "holo"
		mine["cards"][1]["sc"] = 2
		var other := PackRules.open_pack(Data, {"f": "kiln", "tier": "camp", "seed": 77}, 500)
		other["boss"] = "thorns"
		var opts := {"night": true, "terrain": "kiln", "ambush": "player", "boss": "thorns", "enemy_bonus": 1}
		var br := BattleRules.new()
		br.setup(Data, [mine], other, 4, opts)
		var bv := BattleView.new()
		layer.add_child(bv)
		bv.open(br, "Kettle-Jaw's war-camp (demo)", {"armies": [mine], "enemy": other, "opts": opts})
		bv.finished.connect(func(_o): get_tree().reload_current_scene())
