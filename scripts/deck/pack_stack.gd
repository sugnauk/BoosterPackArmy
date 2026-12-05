class_name PackStack
extends Control
## The packs waiting to be opened, in plain sight: a small fanned stack of their actual wrappers (PackArt), newest on
## top, with a count badge and a soft glow; every few seconds the top pack hops to remind you. Tap a pack to open it.
## The planning screen keeps one in the corner of the field (DeckScreen places it clear of the battalion panel), the
## shop a mini one beside its buttons (where a bought pack flies to).

signal open_at(i: int)  # tapped: the index of that pack in run.pending

const SHOW := 4  # at most this many wrappers in the fan

var run: DeckRun
var ph := 110.0       # a pack's height on screen
var key := ""         # what the fan shows (rebuilt only when it changes)
var hidden_last := false  # the newest pack is still flying in (the shop's buy): hold its place
var glow: TextureRect
var fan: Control
var badge: PanelContainer
var badge_lbl: Label
var t := 0.0
var nudge_t := 3.0
var nudge := true     # hop now and then (off in the shop, where the stack isn't what you're looking at)


func setup(run_: DeckRun, height: float, nudge_ := true) -> PackStack:
	run = run_
	ph = height
	nudge = nudge_
	name = "PackStack"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	glow = UIKit.tex_rect(UIKit.tex("res://assets/gen/fx/pack_glow.png"), 1.0)
	glow.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	glow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	glow.modulate = Color(1.0, 0.82, 0.4, 0.3)
	add_child(glow)
	fan = Control.new()
	fan.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(fan)
	badge = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.78, 0.16, 0.12)
	sb.border_color = Color(1.0, 0.9, 0.6)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(64)
	sb.content_margin_left = 6
	sb.content_margin_right = 6
	badge.add_theme_stylebox_override("panel", sb)
	badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	badge_lbl = UIKit.label("0", maxi(13, int(ph * 0.15)), Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER)
	badge_lbl.add_theme_font_override("font", UIKit.font("title"))
	badge.add_child(badge_lbl)
	add_child(badge)
	refresh()
	return self


## The pack art of run.pending[i] (an army or boss pack wears its army's, a starting pick its own wrapper).
func info_of(p: Dictionary) -> Dictionary:
	var q := p.duplicate()
	if str(p.get("kind", "")) in ["army", "boss"]:
		q["art_id"] = int(run.skin(int(p.get("skin", run.wave))).get("skin", 0))
	return PackArt.info(q)


func count() -> int:
	return run.pending.size()


## Rebuild the fan if the waiting packs changed.
func refresh() -> void:
	var n := count()
	var k := "%d|%s|%s" % [n, str(hidden_last), str(run.pending.slice(maxi(0, n - SHOW)))]
	if k == key:
		return
	key = k
	for c in fan.get_children():
		c.queue_free()
	var shown := mini(n, SHOW)
	var pw := ph * 0.625
	var step := ph * 0.26
	size = Vector2(pw + step * maxf(0.0, shown - 1), ph)
	custom_minimum_size = size
	for j in shown:
		var i := n - shown + j  # the index in run.pending, oldest of the shown first
		var art := PackArt.make(info_of(run.pending[i]), ph, true)
		art.name = "Pack%d" % i
		art.position = Vector2(j * step, 0)
		art.pivot_offset = Vector2(pw / 2.0, ph)
		art.rotation = (j - (shown - 1) / 2.0) * 0.09
		art.mouse_filter = Control.MOUSE_FILTER_STOP
		art.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		var P: Dictionary = run.pending[i]
		art.tooltip_text = "Open this pack" + ((" (strength Lv %d, fixed when you got it)" % int(P["lvl"])) if P.has("lvl") else "")
		art.visible = not (hidden_last and i == n - 1)
		var idx := i
		art.gui_input.connect(func(e: InputEvent):
			if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
				open_at.emit(idx))
		fan.add_child(art)
		PackHover.attach(art)
	var gs := maxf(size.x, size.y) * 1.5 / maxf(1.0, glow.texture.get_size().x)
	glow.size = glow.texture.get_size() * gs
	glow.position = size / 2.0 - glow.size / 2.0
	badge_lbl.text = str(n)
	badge.visible = n > 0
	badge.reset_size()
	badge.size = Vector2(maxf(badge.get_combined_minimum_size().x, badge.get_combined_minimum_size().y), badge.get_combined_minimum_size().y)
	badge.position = Vector2(size.x - badge.size.x * 0.6, -badge.size.y * 0.35)


## The newest pack's place in the fan (where a bought pack flies to), in global coordinates.
func top_rect() -> Rect2:
	var c := fan.get_child_count()
	if c == 0:
		return get_global_rect()
	var last: Control = fan.get_child(c - 1)
	return Rect2(last.global_position, Vector2(ph * 0.625, ph))


## The pack just flown in takes its place: a little bounce and the badge pops.
func land() -> void:
	hidden_last = false
	refresh()
	var c := fan.get_child_count()
	if c > 0:
		var last: Control = fan.get_child(c - 1)
		last.scale = Vector2(1.15, 1.15)
		create_tween().tween_property(last, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_pop_badge()


func _pop_badge() -> void:
	badge.pivot_offset = badge.size / 2.0
	badge.scale = Vector2(1.5, 1.5)
	create_tween().tween_property(badge, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	t += delta
	glow.modulate.a = 0.22 + 0.12 * sin(t * 2.4)
	if not nudge or count() == 0:
		return
	nudge_t -= delta
	if nudge_t <= 0.0:
		nudge_t = 4.5
		var c := fan.get_child_count()
		if c > 0:
			var top: Control = fan.get_child(c - 1)
			var hv := top.get_node_or_null("Hover") as PackHover
			if hv and hv._live:
				return  # under the pointer: the hover owns it
			var y0 := 0.0
			var r0 := top.rotation
			var tw := create_tween()
			tw.tween_property(top, "position:y", y0 - ph * 0.12, 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
			tw.parallel().tween_property(top, "rotation", r0 - 0.08, 0.16)
			tw.tween_property(top, "position:y", y0, 0.3).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
			tw.parallel().tween_property(top, "rotation", r0, 0.3)
		_pop_badge()
