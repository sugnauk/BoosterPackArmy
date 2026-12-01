class_name UnitGroup
extends Node2D
## An army on the map: a few representative pixel soldiers in a loose formation, a banner,
## blob shadows and (for player armies) a lantern light. Origin = the army's feet.
## Sprites carry normal maps, so lanterns, campfires and moonlight wrap around them.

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
var alert := 0.0
var _anim_t := 0.0
var _attack_t := 0.0
var _cheer_t := 0.0


func setup(army_: Dictionary, player: bool) -> UnitGroup:
	army = army_
	is_player = player
	banner_col = UIKit.army_color(army) if player else Color(0.75, 0.2, 0.2)
	rebuild()
	if player and UIKit.lights_on():
		light = PointLight2D.new()
		light.texture = UIKit.light_texture()
		light.texture_scale = 1.4
		light.color = Color(1.0, 0.78, 0.55)
		light.energy = 0.0
		light.height = 24.0
		light.position = Vector2(4, -10)
		light.scale = Vector2(1, 0.75)  # flat pool on the 3/4 ground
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
		if a.get("lead", false) != b.get("lead", false):
			return a.get("lead", false)
		return DataDB.RARITIES.find(Data.type_def(a["t"])["rarity"]) > DataDB.RARITIES.find(Data.type_def(b["t"])["rarity"]))
	return cards.slice(0, OFFSETS.size())


func rebuild() -> void:
	for s in sprites:
		s.queue_free()
	sprites = []
	if is_player:
		banner_col = UIKit.army_color(army)
	var reps := _representatives()
	for i in reps.size():
		var c: Dictionary = reps[i]
		var spr := Sprite2D.new()
		var size: int = Data.unit_size(c["t"])
		spr.texture = UIKit.lit_tex("res://assets/gen/units/%s.png" % c["t"])
		spr.hframes = 8
		spr.offset = Vector2(0, -size / 2.0)
		spr.position = OFFSETS[i]
		if not is_player:
			spr.modulate = Color(1.0, 0.82, 0.82)
		elif c.get("fin", "") == "holo":
			spr.modulate = Color(1.1, 1.05, 1.2)
		elif c.get("gild", false):
			spr.modulate = Color(1.15, 1.05, 0.8)
		spr.set_meta("vet", int(c.get("sc", 0)))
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


## Victory pose: raised weapons and a little hop.
func cheer() -> void:
	_cheer_t = 1.6


func _process(delta: float) -> void:
	_anim_t += delta
	_attack_t = maxf(0.0, _attack_t - delta)
	_cheer_t = maxf(0.0, _cheer_t - delta)
	alert = maxf(0.0, alert - delta)
	for i in sprites.size():
		var spr: Sprite2D = sprites[i]
		var phase := int((_anim_t + i * 0.17) * (7.0 if moving else 2.5)) % 2
		var hop := 0.0
		if _cheer_t > 0.0:
			spr.frame = 4 + int(_anim_t * 6.0 + i) % 2
			hop = -absf(sin((_anim_t * 8.0) + i)) * 3.0
		elif _attack_t > 0.0:
			spr.frame = 4 + (1 if _attack_t < 0.25 else 0)
		elif moving:
			spr.frame = 2 + phase
		else:
			spr.frame = phase
		spr.flip_h = facing < 0
		spr.position = Vector2(OFFSETS[i].x * facing, OFFSETS[i].y + hop)
	if alert > 0.0 or _cheer_t > 0.0:
		queue_redraw()


func _draw() -> void:
	for i in sprites.size():
		var o: Vector2 = OFFSETS[i]
		draw_set_transform(Vector2(o.x * facing, o.y), 0, Vector2(1, 0.45))
		draw_circle(Vector2.ZERO, 5, Color(0, 0, 0, 0.4))
	draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	if selected:
		draw_set_transform(Vector2(-5, 0), 0, Vector2(1, 0.5))
		draw_arc(Vector2.ZERO, 22, 0, TAU, 32, UIKit.GOLD, 1.0)
		draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	if alert > 0.0:
		draw_set_transform(Vector2(-5, 0), 0, Vector2(1, 0.5))
		draw_arc(Vector2.ZERO, 24 + fmod(_anim_t * 20.0, 10.0), 0, TAU, 32, Color(1, 0.2, 0.15, alert), 1.0)
		draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	# veteran sashes: a red stripe at the shoulder of scarred cards
	for i in sprites.size():
		var spr: Sprite2D = sprites[i]
		if int(spr.get_meta("vet", 0)) >= 2:
			var o: Vector2 = spr.position
			draw_line(o + Vector2(-2, -10), o + Vector2(2, -6), Color(0.8, 0.1, 0.1), 1.0)
	# banner pole
	var bx := 10.0 * facing
	var top := -26.0 - (3.0 if _cheer_t > 0.0 else 0.0)
	draw_line(Vector2(bx, 0), Vector2(bx, top), Color(0.35, 0.25, 0.15), 1.0)
	var flag := PackedVector2Array([Vector2(bx, top), Vector2(bx + 9 * facing, top + 3), Vector2(bx, top + 7)])
	draw_colored_polygon(flag, banner_col)
	if not is_player:
		return
	if not PackRules.leader_of(army).is_empty():
		draw_circle(Vector2(bx + 3 * facing, top + 3), 1.2, UIKit.GOLD)


func set_facing(f: float) -> void:
	if signf(f) != 0.0 and signf(f) != facing:
		facing = signf(f)
		queue_redraw()
