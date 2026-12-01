class_name UnitGroup
extends Node2D
## An army on the map: a few representative pixel soldiers in a loose formation, a banner,
## blob shadows and (for player armies) a lantern light. Origin = the army's feet.

const OFFSETS := [Vector2(6, 0), Vector2(-6, -5), Vector2(-6, 5), Vector2(-17, 0), Vector2(-15, -10), Vector2(-15, 10)]

var army: Dictionary = {}
var is_player := true
var selected := false
var moving := false
var facing := 1.0
var sprites: Array = []
var banner_col := Color.WHITE
var light: PointLight2D
var name_label: Label
var _anim_t := 0.0
var _attack_t := 0.0


func setup(army_: Dictionary, player: bool) -> UnitGroup:
	army = army_
	is_player = player
	banner_col = Data.faction_color(army.get("faction", "marsh")) if player else Color(0.75, 0.2, 0.2)
	rebuild()
	if player and UIKit.lights_on():
		light = PointLight2D.new()
		light.texture = UIKit.light_texture()
		light.texture_scale = 1.4
		light.color = Color(1.0, 0.78, 0.55)
		light.energy = 0.0
		light.position = Vector2(0, -6)
		add_child(light)
	name_label = Label.new()
	name_label.add_theme_font_size_override("font_size", 16)
	name_label.add_theme_color_override("font_outline_color", Color(0, 0, 0))
	name_label.add_theme_constant_override("outline_size", 4)
	name_label.scale = Vector2(1.0 / 3.0, 1.0 / 3.0)
	name_label.position = Vector2(-60, -34)
	name_label.size = Vector2(360, 20)
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	name_label.visible = false
	add_child(name_label)
	return self


## Which cards represent the army on the map: the leader first, then the rarest.
func _representatives() -> Array:
	var cards: Array = army.get("cards", []).duplicate()
	cards.sort_custom(func(a, b):
		if a.get("holo", false) != b.get("holo", false):
			return a.get("holo", false)
		return DataDB.RARITIES.find(Data.type_def(a["t"])["rarity"]) > DataDB.RARITIES.find(Data.type_def(b["t"])["rarity"]))
	return cards.slice(0, OFFSETS.size())


func rebuild() -> void:
	for s in sprites:
		s.queue_free()
	sprites = []
	var reps := _representatives()
	for i in reps.size():
		var c: Dictionary = reps[i]
		var spr := Sprite2D.new()
		var size: int = Data.unit_size(c["t"])
		spr.texture = UIKit.unit_tex(c["t"])
		spr.hframes = 8
		spr.offset = Vector2(0, -size / 2.0)
		spr.position = OFFSETS[i]
		if not is_player:
			spr.modulate = Color(1.0, 0.82, 0.82)
		add_child(spr)
		sprites.append(spr)
	queue_redraw()


func set_selected(on: bool) -> void:
	selected = on
	if name_label:
		name_label.visible = on
	queue_redraw()


func set_label(text: String, col: Color = UIKit.INK) -> void:
	name_label.text = text
	name_label.add_theme_color_override("font_color", col)


func play_attack() -> void:
	_attack_t = 0.5


func _process(delta: float) -> void:
	_anim_t += delta
	_attack_t = maxf(0.0, _attack_t - delta)
	for i in sprites.size():
		var spr: Sprite2D = sprites[i]
		var phase := int((_anim_t + i * 0.17) * (7.0 if moving else 2.5)) % 2
		if _attack_t > 0.0:
			spr.frame = 4 + (1 if _attack_t < 0.25 else 0)
		elif moving:
			spr.frame = 2 + phase
		else:
			spr.frame = phase
		spr.flip_h = facing < 0
		spr.position = Vector2(OFFSETS[i].x * facing, OFFSETS[i].y)


func _draw() -> void:
	for i in sprites.size():
		var o: Vector2 = OFFSETS[i]
		draw_set_transform(Vector2(o.x * facing, o.y), 0, Vector2(1, 0.45))
		draw_circle(Vector2.ZERO, 5, Color(0, 0, 0, 0.35))
	draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	if selected:
		draw_set_transform(Vector2(-5, 0), 0, Vector2(1, 0.5))
		draw_arc(Vector2.ZERO, 22, 0, TAU, 32, UIKit.GOLD, 1.0)
		draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	# banner pole
	var bx := 10.0 * facing
	draw_line(Vector2(bx, 0), Vector2(bx, -26), Color(0.35, 0.25, 0.15), 1.0)
	var flag := PackedVector2Array([Vector2(bx, -26), Vector2(bx + 9 * facing, -23), Vector2(bx, -19)])
	draw_colored_polygon(flag, banner_col)
	if not is_player:
		return
	if not PackRules.leader_of(army).is_empty():
		draw_circle(Vector2(bx + 3 * facing, -23), 1.2, UIKit.GOLD)


func set_facing(f: float) -> void:
	if signf(f) != 0.0 and signf(f) != facing:
		facing = signf(f)
		queue_redraw()
