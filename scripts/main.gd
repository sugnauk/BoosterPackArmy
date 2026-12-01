extends Node
## Routes between the village and the running expedition.
## Web-only preview hooks (never touch the save): ?demo=pack, ?demo=battle

var current: Node


func _ready() -> void:
	get_tree().root.theme = UIKit.theme()
	get_tree().root.content_scale_factor = float(Game.p["settings"].get("ui_scale", 1.0))
	if OS.has_feature("web"):
		var q := str(JavaScriptBridge.eval("location.search", true))
		if q.contains("demo="):
			_demo(q)
			return
	show_screen()


func show_screen() -> void:
	if current:
		current.queue_free()
		current = null
	if Game.in_expedition():
		var ex := Expedition.new()
		ex.ended.connect(func(_kind): show_screen.call_deferred())
		current = ex
	else:
		var v := Village.new()
		v.set_out.connect(_on_set_out)
		current = v
	add_child(current)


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
