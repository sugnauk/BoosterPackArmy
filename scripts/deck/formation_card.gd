class_name FormationCard
extends Button
## A formation as a war-room line-up (docs/tactical_design_v2.md section 17.9): its 10 slots drawn as shields in the
## shape they stand in, the enemy's edge at the top, the name and its front-middle-rear notation below. The box
## editor shows one per formation as a row of tabs; the chosen one is lit gold.

const W := 104.0
const H := 112.0
var form := ""
var picked := false


static func make(f: String, on: bool, cb: Callable) -> FormationCard:
	var c := FormationCard.new()
	c.form = f
	c.picked = on
	c.custom_minimum_size = Vector2(W, H)
	c.focus_mode = Control.FOCUS_NONE
	c.toggle_mode = false
	c.text = ""
	var F: Dictionary = Battalions.cfg()["forms"][f]
	c.tooltip_text = "%s %s: %s" % [str(F["name"]), str(F["notation"]), str(F.get("about", ""))]
	UIKit.style(c, "primary" if on else "normal")
	c.pressed.connect(cb)
	return c


func _draw() -> void:
	var F: Dictionary = Battalions.cfg()["forms"][form]
	var S := Battalions.shape(form)
	var gold: Color = UIKit.base("GOLD")
	var ink := Color(0.08, 0.07, 0.06)
	# the pitch: a dark field, the enemy's edge in red at the top
	var pitch := Rect2(Vector2(8, 8), Vector2(size.x - 16, 58))
	draw_rect(pitch, Color(0.1, 0.12, 0.1, 0.9))
	draw_line(pitch.position, Vector2(pitch.end.x, pitch.position.y), Color(UIKit.base("RED"), 0.9), 2.0)
	var sz: Vector2i = S["size"]
	var cell := minf(minf((pitch.size.x - 10) / maxf(1.0, sz.x * float(F.get("sx", 1.0))), (pitch.size.y - 12) / maxf(1.0, sz.y + 0.6)), 15.0)
	var trail := float(F.get("trail", 0.0))
	var o := pitch.get_center() - Vector2((sz.x - 1) * cell, (sz.y - 1) * cell) * 0.5 + Vector2(0, 2)
	var cx := (sz.x - 1) * 0.5
	for c in S["cells"]:
		var g := c as Vector2i
		# the wings trail back (a wedge's sides) or reach forward (the horns), as on the field
		var p := o + Vector2(g.x * cell * float(F.get("sx", 1.0)) - (float(F.get("sx", 1.0)) - 1.0) * cx * cell,
			g.y * cell + absf(g.x - cx) * cell * trail * 0.5)
		var r := cell * 0.42
		var col: Color = gold if picked else Color(0.78, 0.8, 0.84)
		if S["rows"][g.y] == "front":
			col = col.lightened(0.15)
		draw_circle(p, r, col)
		draw_arc(p, r, 0.0, TAU, 14, ink, 1.0)
		draw_line(p - Vector2(0, r * 0.6), p + Vector2(0, r * 0.6), Color(ink, 0.6), 1.0)
	var font := UIKit.font("body")
	var nm := str(F["name"])
	var nw := font.get_string_size(nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
	draw_string(font, Vector2((size.x - nw) * 0.5, 84), nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, ink if picked else UIKit.INK)
	var nt := str(F["notation"])
	var tw := font.get_string_size(nt, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
	draw_string(font, Vector2((size.x - tw) * 0.5, 102), nt, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(ink, 0.75) if picked else UIKit.DIM)
