class_name SquadBar
extends HBoxContainer
## One chip per squad: its unit, how many are left, a health bar and a morale tint. Tap (or press 5-9) to select a
## squad, then tap the ground to send just that squad there. Also the readability strip for squad health.

signal picked(si: int)

var sim: BattleSim
var fid := ""
var chips: Array = []
var selected := -1


func setup(sim_: BattleSim, faction: String) -> void:
	sim = sim_
	fid = faction
	add_theme_constant_override("separation", 4)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	rebuild()


func rebuild() -> void:
	UIKit.clear(self)
	chips.clear()
	var squads: Array = sim.army_build.get("squads", [])
	for si in squads.size():
		var s: Dictionary = squads[si]
		var c := Control.new()
		c.custom_minimum_size = Vector2(52, 46)
		c.mouse_filter = Control.MOUSE_FILTER_STOP
		var path := "res://assets/gen/army/%s_%s.png" % [s.get("fid", fid), s["cls"]]
		var tex: Texture2D = UIKit.tex(path) if ResourceLoader.exists(path) else null
		var idx := si
		c.draw.connect(func(): _draw_chip(c, idx, tex))
		var on_input := func(e: InputEvent) -> void:
			if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
				select(idx if selected != idx else -1)
				c.accept_event()
		c.gui_input.connect(on_input)
		add_child(c)
		chips.append(c)


func select(si: int) -> void:
	selected = si
	picked.emit(si)
	for c in chips:
		c.queue_redraw()


func refresh() -> void:
	if chips.size() != sim.army_build.get("squads", []).size():
		rebuild()
	for c in chips:
		c.queue_redraw()


func _draw_chip(c: Control, si: int, tex: Texture2D) -> void:
	var alive := 0
	var hp := 0.0
	var mhp := 0.0
	var mor := 0.0
	for i in range(1, sim.n):
		if sim.team[i] == 0 and sim.squad[i] == si and not (sim.flags[i] & BattleSim.F_SPECTRAL):
			mhp += sim.mhp[i]
			if sim.alive[i] == 1:
				alive += 1
				hp += sim.hp[i]
				mor += sim.morale[i]
	var sz := c.size
	var sel := si == selected
	c.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.1, 0.08, 0.1, 0.75) if not sel else Color(0.15, 0.3, 0.45, 0.9))
	c.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.6, 0.9, 1.0) if sel else Color(0.45, 0.35, 0.25), false, 2.0 if sel else 1.0)
	if tex:
		var fs := float(tex.get_height())
		c.draw_texture_rect_region(tex, Rect2(4, 2, 28, 28), Rect2(0, 0, fs, fs), Color(1, 1, 1, 1.0 if alive > 0 else 0.3))
	var f := ThemeDB.fallback_font
	c.draw_string(f, Vector2(30, 18), str(alive), HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(1, 1, 1) if alive > 0 else UIKit.RED)
	var ratio := hp / mhp if mhp > 0.0 else 0.0
	c.draw_rect(Rect2(3, sz.y - 12, sz.x - 6, 5), Color(0.2, 0.05, 0.05))
	c.draw_rect(Rect2(3, sz.y - 12, (sz.x - 6) * ratio, 5), Color(0.3, 0.85, 0.35).lerp(Color(0.9, 0.3, 0.2), 1.0 - ratio))
	var mr := mor / alive if alive > 0 else 0.0
	c.draw_rect(Rect2(3, sz.y - 6, (sz.x - 6) * mr, 3), Color(0.5, 0.7, 1.0))
	if sim.squad_order.has(si):
		c.draw_string(f, Vector2(32, 34), "ord", HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color(0.6, 0.9, 1.0))
