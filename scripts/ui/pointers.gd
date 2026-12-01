class_name Pointers
extends Control
## Edge-of-screen arrows toward off-screen places worth knowing about (home, packs you've seen).

var targets: Array = []  # [{pos: Vector2 (world), col: Color, text: String}]
var camera: Camera2D
var world: Node2D  # if set, target positions are in this node's (logical) space


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _process(_d: float) -> void:
	queue_redraw()


func _draw() -> void:
	if camera == null:
		return
	var vs := get_viewport_rect().size
	var center := camera.get_screen_center_position()
	var font := get_theme_default_font()
	for t in targets:
		var gp: Vector2 = world.to_global(t["pos"]) if world else t["pos"]
		var sp: Vector2 = (gp - center) * camera.zoom + vs / 2.0
		var margin := 70.0
		if Rect2(Vector2(margin, margin), vs - Vector2(margin, margin) * 2).has_point(sp):
			continue
		var dir := (sp - vs / 2.0).normalized()
		var edge := vs / 2.0 + dir * 4000.0
		edge.x = clampf(edge.x, margin, vs.x - margin)
		edge.y = clampf(edge.y, margin + 60, vs.y - margin - 30)
		var tip := edge + dir * 18.0
		var side := dir.orthogonal() * 11.0
		draw_colored_polygon(PackedVector2Array([tip, edge - side, edge + side]), t["col"])
		var txt: String = t["text"]
		var w := font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
		var at := edge - dir * 18.0 + Vector2(-w / 2.0, 5)
		draw_string_outline(font, at, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, 4, Color(0, 0, 0))
		draw_string(font, at, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, t["col"])
