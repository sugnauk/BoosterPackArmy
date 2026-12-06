class_name ShadowTwin
extends Label
## A label's drop shadow drawn by a twin behind it, so a line of text costs four draw calls instead of two a letter.
## Godot's Label draws a shadow with an outline (shadow_outline_size > 0) glyph by glyph: each letter's shadow, then its
## shadow outline, from two different glyph textures, and the 2D renderer starts a new batch at every texture change.
## The battle HUD's labels cost about 250 draw calls a frame that way. The twin is a label in the shadow's colour whose
## outline is the shadow's outline: it draws the same glyphs in the same colour, all the outlines and then all the fills
## (two batches). Over one colour the order of the blends doesn't change the result, so the text looks as it did; the
## label then draws no shadow of its own.
## Where the twin hangs matters, because 2D transforms are snapped to the pixel (project setting): a canvas item's
## parent transform is snapped before its own is applied, so a twin under the label (whose place on screen is fractional
## when the window is scaled) would land up to half a pixel off. It hangs instead under an anchor, a Node2D at its
## label's parent's origin placed just before the label (containers leave Node2Ds alone), at the label's own place
## plus the shadow's offset: snapped the same way as the label, drawn just before it.
## Only labels whose look this keeps are taken over (a shadow outline, nothing drawn by their "normal" box, no clipping,
## no LabelSettings); the twin follows its label's text, layout, place and visibility.

var _src: Label
var _anchor: Node2D
var _shadow := Color(0, 0, 0, 0)
var _look: Array = []  # the theme values last copied from the label

const _PROPS := ["text", "horizontal_alignment", "vertical_alignment", "autowrap_mode", "justification_flags",
	"text_overrun_behavior", "ellipsis_char", "uppercase", "tab_stops", "lines_skipped", "max_lines_visible",
	"visible_characters_behavior", "visible_characters", "text_direction", "language", "structured_text_bidi_override",
	"structured_text_bidi_override_options", "paragraph_separator", "z_index", "z_as_relative", "texture_filter",
	"texture_repeat", "pivot_offset", "rotation", "scale"]


## Every Label under `root`, now and as they come: a shadow twin where it keeps the look.
static func watch(root: Node) -> void:
	for l in root.find_children("*", "Label", true, false):
		attach(l)
	var w := _Watch.new()
	w.root = root
	root.add_child(w, false, Node.INTERNAL_MODE_BACK)
	root.get_tree().node_added.connect(w.added)  # (gone with the watcher, and so with root)


class _Watch extends Node:
	var root: Node

	func added(n: Node) -> void:
		if n is Label and not n is ShadowTwin and root.is_ancestor_of(n):
			ShadowTwin.attach.call_deferred(n)


## Give label `l` a shadow twin (once), if its shadow is one the twin draws the same.
static func attach(l: Label) -> void:
	if not is_instance_valid(l) or l is ShadowTwin or l.has_meta("shadow_twin") or not l.is_inside_tree():
		return
	if l.label_settings != null or l.clip_text or l.clip_contents or l.top_level or not l.get_parent() is CanvasItem:
		return
	if not l.get_theme_stylebox("normal") is StyleBoxEmpty:
		return  # (the twin draws before the whole label, its box included: only right when the box draws nothing)
	var tw := ShadowTwin.new()
	tw._src = l
	tw.set_meta("no_floor", true)  # (its size is its label's: UIKit.text_floor sees to that one)
	tw._anchor = Node2D.new()
	tw._anchor.name = "ShadowTwinAnchor"
	tw._anchor.add_child(tw)
	l.set_meta("shadow_twin", tw)
	l.draw.connect(tw._sync)
	l.item_rect_changed.connect(tw._moved)
	l.visibility_changed.connect(tw._moved)
	l.tree_exiting.connect(tw._detach)
	tw._hang()
	tw._sync()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0))


## The anchor just before the label under its parent.
func _hang() -> void:
	if not is_instance_valid(_src) or not is_instance_valid(_anchor) or not _src.is_inside_tree():
		return
	var par := _src.get_parent()
	if _anchor.get_parent() != par:
		if _anchor.get_parent():
			_anchor.get_parent().remove_child(_anchor)
		par.add_child(_anchor)
	var want := _src.get_index()
	var at := _anchor.get_index()
	if at != want - 1:
		par.move_child(_anchor, want if at > want else want - 1)


## The label leaves: its shadow back, the twin gone (a twin comes again if it comes back).
func _detach() -> void:
	if is_instance_valid(_src):
		if _shadow.a > 0.0 and _src.get_theme_color("font_shadow_color").a <= 0.0:
			_src.add_theme_color_override("font_shadow_color", _shadow)
		_src.remove_meta("shadow_twin")
		for sg in [[_src.draw, _sync], [_src.item_rect_changed, _moved], [_src.visibility_changed, _moved],
				[_src.tree_exiting, _detach]]:
			if (sg[0] as Signal).is_connected(sg[1]):
				(sg[0] as Signal).disconnect(sg[1])
	if is_instance_valid(_anchor):
		_anchor.queue_free()


## Whether label l's shadow is one a twin draws the same (whatever its colour).
static func _fits(l: Label) -> bool:
	return l.get_theme_constant("shadow_outline_size") > 0


func _moved() -> void:
	var _p0 := Prof.t()
	_place()
	Prof.add("hud.shadow_twin", _p0)


## Where and whether the twin shows: at the label's place plus the shadow's offset (in the label's frame).
func _place() -> void:
	if not is_instance_valid(_src) or not is_instance_valid(_anchor):
		return
	_anchor.visible = _src.visible and visible
	if not _anchor.visible:
		return
	if _anchor.get_index() != _src.get_index() - 1 or _anchor.get_parent() != _src.get_parent():
		_hang.call_deferred()
	var so := Vector2(_src.get_theme_constant("shadow_offset_x"), _src.get_theme_constant("shadow_offset_y"))
	var at := _src.position + _src.get_transform().basis_xform(so)
	if position != at:
		position = at
	var want := _src.size
	if size != want:
		size = want
		if size != want:
			update_minimum_size()  # (a wrapping label's height follows its width: measured again now the width is in)
			size = want
	modulate = _src.modulate
	self_modulate = _src.self_modulate


## Copies the label's text and layout (on each of its redraws); takes its shadow over, or gives it back, a moment later
## (not while it draws).
func _sync() -> void:
	if not is_instance_valid(_src):
		return
	var _p0 := Prof.t()
	var sc := _src.get_theme_color("font_shadow_color")
	var fits := _fits(_src)
	if (sc.a > 0.0 and fits) or (_shadow.a > 0.0 and not fits):
		_take.call_deferred()
	visible = _shadow.a > 0.0 and fits and sc.a <= 0.0  # (else the label draws its own shadow this time)
	if visible:
		for p in _PROPS:
			var v: Variant = _src.get(p)
			if v != null and get(p) != v:
				set(p, v)
		# (theme overrides only when they change: each one lays the twin out again)
		var sb := _src.get_theme_stylebox("normal")
		var look := [_src.get_theme_font("font"), _src.get_theme_font_size("font_size"), _src.get_theme_constant("line_spacing"),
			_src.get_theme_constant("paragraph_spacing"), _src.get_theme_constant("shadow_outline_size"), _shadow,
			sb.get_margin(SIDE_LEFT), sb.get_margin(SIDE_TOP), sb.get_margin(SIDE_RIGHT), sb.get_margin(SIDE_BOTTOM)]
		if look != _look:
			_look = look
			add_theme_font_override("font", look[0])
			add_theme_font_size_override("font_size", look[1])
			add_theme_constant_override("line_spacing", look[2])
			add_theme_constant_override("paragraph_spacing", look[3])
			add_theme_constant_override("outline_size", look[4])
			add_theme_color_override("font_color", _shadow)
			add_theme_color_override("font_outline_color", _shadow)
			var e := StyleBoxEmpty.new()
			e.content_margin_left = look[6]
			e.content_margin_top = look[7]
			e.content_margin_right = look[8]
			e.content_margin_bottom = look[9]
			add_theme_stylebox_override("normal", e)
	_place()
	Prof.add("hud.shadow_twin", _p0)


func _process(_dt: float) -> void:
	# (what changes the label without a redraw or a signal: its turn, its scale, its modulate)
	var _p0 := Prof.t()
	if is_instance_valid(_src) and visible and (rotation != _src.rotation or scale != _src.scale
			or modulate != _src.modulate or self_modulate != _src.self_modulate):
		rotation = _src.rotation
		scale = _src.scale
		_place()
	Prof.add("hud.shadow_twin", _p0)


func _take() -> void:
	if not is_instance_valid(_src):
		return
	var sc := _src.get_theme_color("font_shadow_color")
	if not _fits(_src):
		# (no longer a shadow the twin draws the same: give it back)
		if _shadow.a > 0.0 and sc.a <= 0.0:
			_src.add_theme_color_override("font_shadow_color", _shadow)
		_shadow = Color(0, 0, 0, 0)
	elif sc.a > 0.0:
		_shadow = sc
		_src.add_theme_color_override("font_shadow_color", Color(sc, 0.0))  # (redraws the label, and so this again)
	_sync()
