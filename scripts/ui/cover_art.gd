class_name CoverArt
extends Control
## A picture filling its rect like CSS cover, cropped round a focus point instead of the middle: the title backdrops
## keep their huddled troops (focus: where the faces are, 0..1 of the picture) in shot on every screen shape: a laptop
## at 16:9 or 16:10, a wide phone in landscape (it loses sky, not faces), a phone held upright (the host's middle).

var texture: Texture2D
var focus := Vector2(0.5, 0.5)


func _init(tex: Texture2D = null, f := Vector2(0.5, 0.5)) -> void:
	texture = tex
	focus = f
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	resized.connect(queue_redraw)


func _draw() -> void:
	if texture == null or size.x <= 0.0 or size.y <= 0.0:
		return
	draw_texture_rect_region(texture, Rect2(Vector2.ZERO, size), region(texture.get_size(), size, focus))


## The part of a picture of size `t` shown in a rect of size `s`: the largest window of the rect's shape, centred on
## the focus as far as the picture's edges allow.
static func region(t: Vector2, s: Vector2, f: Vector2) -> Rect2:
	var k := maxf(s.x / t.x, s.y / t.y)
	var win := s / k
	var o := (t * f - win * 0.5).clamp(Vector2.ZERO, t - win)
	return Rect2(o, win)
