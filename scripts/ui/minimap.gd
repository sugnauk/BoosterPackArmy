class_name Minimap
extends Control
## The explored map: terrain under fog, with pins for home, your armies, and packs you know of.
## Tap to open the full map.

signal tapped

var terrain_img: Image
var tex: ImageTexture
var pins: Array = []  # [{pos (world), col, r}]
var big := false

const TERRAIN_COLORS := [Color8(62, 98, 64), Color8(40, 70, 92), Color8(206, 218, 228), Color8(120, 128, 140),
	Color8(150, 140, 74), Color8(150, 116, 76), Color8(160, 92, 62), Color8(104, 66, 54), Color8(78, 66, 86),
	Color8(110, 98, 110), Color8(84, 108, 60), Color8(122, 100, 70), Color8(196, 178, 128), Color8(120, 86, 52)]


func build(world: Dictionary) -> void:
	terrain_img = Image.create(WorldGen.W, WorldGen.H, false, Image.FORMAT_RGBA8)
	var tiles: PackedByteArray = world["tiles"]
	for y in WorldGen.H:
		for x in WorldGen.W:
			terrain_img.set_pixel(x, y, TERRAIN_COLORS[mini(tiles[y * WorldGen.W + x], TERRAIN_COLORS.size() - 1)])
	tex = ImageTexture.create_from_image(terrain_img)
	mouse_filter = Control.MOUSE_FILTER_STOP


## Darken what hasn't been explored, using the fog image (alpha 1 = unknown).
func refresh(fog: Image) -> void:
	var img: Image = terrain_img.duplicate()
	for y in WorldGen.H:
		for x in WorldGen.W:
			var a := fog.get_pixel(x, y).a
			if a > 0.02:
				var c := img.get_pixel(x, y)
				img.set_pixel(x, y, c.lerp(Color(0.05, 0.04, 0.07), clampf(a, 0.0, 0.92)))
	tex.update(img)
	queue_redraw()


func _draw() -> void:
	var r := Rect2(Vector2.ZERO, size)
	draw_rect(r.grow(3), Color(0.08, 0.06, 0.08, 0.92))
	if tex:
		draw_texture_rect(tex, r, false)
	draw_rect(r.grow(2), UIKit.EDGE, false, 2.0)
	var k := size.x / float(WorldGen.W * WorldGen.TILE)
	for p in pins:
		var at: Vector2 = p["pos"] * k
		draw_circle(at, float(p.get("r", 3.0)) * (1.6 if big else 1.0), Color(0, 0, 0, 0.8))
		draw_circle(at, float(p.get("r", 3.0)) * (1.6 if big else 1.0) - 1.0, p["col"])


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		tapped.emit()
		accept_event()
