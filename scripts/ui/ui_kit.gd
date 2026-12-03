class_name UIKit
extends RefCounted
## Shared look: theme, textures, labels and buttons sized for touch.
##
## The war-epic dark theme: blackened iron and obsidian panels, worn bronze and ember-gold trim, blood red for danger and
## the enemy, cold steel blue for your side, bone for headings. The 9-slice art comes from tools/gen_ui_dark.py
## (assets/gen/ui/dark/, drawn on the same grid as the older kit so every margin below still fits); sbt() prefers it.
## Text stays high-contrast: bone on soot with a black outline.

const INK := Color(0.93, 0.89, 0.8)         # bone: body text
const DIM := Color(0.68, 0.63, 0.56)        # ash: secondary text (still 6:1 on the panels)
const GOLD := Color(0.96, 0.72, 0.32)       # ember gold: headings, values, the primary action
const RED := Color(0.92, 0.3, 0.24)         # blood: danger, the enemy
const GREEN := Color(0.56, 0.82, 0.46)      # gains
const BLUE := Color(0.56, 0.74, 0.92)       # steel: your side
const PANEL := Color(0.055, 0.048, 0.052, 0.95)
const EDGE := Color(0.55, 0.4, 0.2)         # worn bronze
const BONE := Color(0.9, 0.84, 0.7)         # parchment headings
const EMBER := Color(1.0, 0.55, 0.2)
const SOOT := Color(0.03, 0.025, 0.025)
const STEEL := Color(0.24, 0.37, 0.5)
const BLOOD := Color(0.56, 0.12, 0.1)
## Banner colours a player can give an army (index stored on the army; -1 = faction colour).
const BANNERS := [Color(0.85, 0.2, 0.2), Color(0.95, 0.6, 0.15), Color(0.95, 0.85, 0.3), Color(0.35, 0.75, 0.35),
	Color(0.25, 0.6, 0.9), Color(0.55, 0.35, 0.85), Color(0.9, 0.9, 0.9), Color(0.15, 0.15, 0.2)]

static var _tex_cache := {}
static var _theme: Theme
static var _light: Texture2D
static var _holo: Shader


static func tex(path: String) -> Texture2D:
	if not _tex_cache.has(path):
		_tex_cache[path] = load(path)
	return _tex_cache[path]


static func unit_tex(tid: String) -> Texture2D:
	return tex("res://assets/gen/units/%s.png" % tid)


static func unit_frame(tid: String, frame: int, size: int) -> AtlasTexture:
	var a := AtlasTexture.new()
	a.atlas = unit_tex(tid)
	a.region = Rect2(frame * size, 0, size, size)
	return a


static func icon(name: String) -> Texture2D:
	return tex("res://assets/gen/icons/%s.png" % name)


static func gem(rarity: String) -> Texture2D:
	return tex("res://assets/gen/cards/gem_%s.png" % rarity)


static func portrait(tid: String) -> Texture2D:
	return tex("res://assets/gen/portraits/%s.png" % tid)


## A texture with its generated normal map, so 2D lights wrap around it (falls back to flat).
static func lit_tex(path: String) -> Texture2D:
	var key := "lit:" + path
	if _tex_cache.has(key):
		return _tex_cache[key]
	var base: Texture2D = tex(path)
	var npath := path.replace(".png", "_n.png")
	var out: Texture2D = base
	if lights_on() and ResourceLoader.exists(npath):
		var ct := CanvasTexture.new()
		ct.diffuse_texture = base
		ct.normal_texture = tex(npath)
		ct.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		out = ct
	_tex_cache[key] = out
	return out


static func army_color(army: Dictionary) -> Color:
	var b := int(army.get("banner", -1))
	if b >= 0 and b < BANNERS.size():
		return BANNERS[b]
	return (Engine.get_main_loop() as SceneTree).root.get_node("Data").faction_color(army.get("faction", "marsh"))


## Saves what's on screen as a PNG: a download in the browser, a file in user:// elsewhere. Returns where it went.
static func share_screenshot(vp: Viewport, name: String) -> String:
	var img := vp.get_texture().get_image()
	var buf := img.save_png_to_buffer()
	var file := "%s_%d.png" % [name, int(Time.get_unix_time_from_system())]
	if OS.has_feature("web"):
		JavaScriptBridge.download_buffer(buf, file, "image/png")
		return file
	var path := "user://" + file
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f:
		f.store_buffer(buf)
		f.close()
	return ProjectSettings.globalize_path(path)


static func version() -> String:
	return "v" + str(ProjectSettings.get_setting("application/config/version", "dev"))


## Phones held sideways are short: scale the whole UI up so text stays readable (about 480 px of layout height).
static func auto_scale() -> float:
	if OS.has_feature("web"):
		var h: Variant = JavaScriptBridge.eval("Math.min(window.innerHeight, window.innerWidth)", true)
		if h != null and float(h) > 0.0 and float(h) < 560.0:
			return 1.45
	elif OS.has_feature("mobile"):
		return 1.45
	return 1.0


static func toggle_fullscreen() -> void:
	var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)


static func sfx(name: String, vol: float = 0.0) -> void:
	var s = (Engine.get_main_loop() as SceneTree).root.get_node_or_null("Sound")
	if s:
		s.sfx(name, vol)


static func buzz(ms: int = 40) -> void:
	var s = (Engine.get_main_loop() as SceneTree).root.get_node_or_null("Sound")
	if s:
		s.buzz(ms)


## Dynamic 2D lights can be switched off for weak devices (Menu at Low effects, or ?lowfx in the URL).
static func lights_on() -> bool:
	var g = (Engine.get_main_loop() as SceneTree).root.get_node_or_null("Game")
	if g and bool(g.p.get("settings", {}).get("low_fx", false)):
		return false
	if OS.has_feature("web"):
		var q: Variant = JavaScriptBridge.eval("location.search", true)
		if q != null and str(q).contains("lowfx"):
			return false
	return true


static func light_texture() -> Texture2D:
	if _light == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 1))
		g.set_color(1, Color(1, 1, 1, 0))
		g.add_point(0.45, Color(1, 1, 1, 0.45))
		var gt := GradientTexture2D.new()
		gt.gradient = g
		gt.fill = GradientTexture2D.FILL_RADIAL
		gt.fill_from = Vector2(0.5, 0.5)
		gt.fill_to = Vector2(1.0, 0.5)
		gt.width = 128
		gt.height = 128
		_light = gt
	return _light


## The overlay material for a card finish ("holo" rainbow or "foil" silver), or null for none.
static func finish_material(fin: String) -> ShaderMaterial:
	if fin == "holo":
		return holo_material()
	if fin == "foil":
		var m := ShaderMaterial.new()
		m.shader = tex_shader("res://shaders/foil.gdshader")
		return m
	return null


static func tex_shader(path: String) -> Shader:
	if not _tex_cache.has(path):
		_tex_cache[path] = load(path)
	return _tex_cache[path]


static func holo_material() -> ShaderMaterial:
	if _holo == null:
		_holo = load("res://shaders/holo.gdshader")
	var m := ShaderMaterial.new()
	m.shader = _holo
	return m


static func box(bg: Color, edge: Color, width: int = 2, radius: int = 4, pad: int = 8) -> StyleBoxFlat:
	# square corners and no anti-aliasing: flat boxes read as pixel art next to the 9-slice kit
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = edge
	s.set_border_width_all(width)
	s.set_corner_radius_all(0 if radius <= 8 else radius)
	s.anti_aliasing = false
	s.set_content_margin_all(pad)
	return s


# ------------------------------------------------------------------ pixel UI kit (art from tools/gen_ui_art.py)
## Pixel grid scale of the generated UI art: every slice margin below is in art pixels times this.
const UI_PX := 3.0
const INK_DARK := Color(0.16, 0.09, 0.04)
static var _fonts := {}


## The game's fonts: "body" (Pixelify Sans), "bold" (Pixelify Sans SemiBold) and "title" (Jersey 10, a tall display face).
static func font(kind: String = "body") -> Font:
	if _fonts.has(kind):
		return _fonts[kind]
	var path: String = {"body": "res://assets/fonts/pixelify-sans-latin-400-normal.woff2",
		"bold": "res://assets/fonts/pixelify-sans-latin-600-normal.woff2",
		"title": "res://assets/fonts/jersey-10-latin-400-normal.woff2"}[kind]
	var f: FontFile = load(path)
	f.antialiasing = TextServer.FONT_ANTIALIASING_GRAY
	f.hinting = TextServer.HINTING_NONE
	f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	# no ligatures: the pixel faces' "fi"/"fl" glyphs read as other letters at small sizes
	var ts := TextServerManager.get_primary_interface()
	f.opentype_feature_overrides = {ts.name_to_tag("liga"): 0, ts.name_to_tag("clig"): 0}
	var fb: Array[Font] = []
	if ResourceLoader.exists("res://assets/fonts/pixelify-sans-latin-ext-400-normal.woff2"):
		fb.append(load("res://assets/fonts/pixelify-sans-latin-ext-400-normal.woff2"))
	if not _fonts.has("_engine"):
		_fonts["_engine"] = ThemeDB.fallback_font
	if _fonts["_engine"]:
		fb.append(_fonts["_engine"])
	f.fallbacks = fb
	_fonts[kind] = f
	return f


## A 9-slice StyleBox from a generated UI image. `m` = slice margin in art pixels; pad = content margins (l, t, r, b) in screen px.
static func sbt(name: String, m: float, pad := Vector4(12, 8, 12, 8), tint := Color.WHITE) -> StyleBoxTexture:
	var s := StyleBoxTexture.new()
	s.texture = tex(ui_path(name))
	s.texture_margin_left = m * UI_PX
	s.texture_margin_top = m * UI_PX
	s.texture_margin_right = m * UI_PX
	s.texture_margin_bottom = m * UI_PX
	s.content_margin_left = pad.x
	s.content_margin_top = pad.y
	s.content_margin_right = pad.z
	s.content_margin_bottom = pad.w
	s.modulate_color = tint
	return s


static var _dark_has := {}


## The image for a UI piece: the dark kit's when it has one, else the older kit's.
static func ui_path(name: String) -> String:
	if not _dark_has.has(name):
		_dark_has[name] = ResourceLoader.exists("res://assets/gen/ui/dark/%s.png" % name)
	return ("res://assets/gen/ui/dark/%s.png" if _dark_has[name] else "res://assets/gen/ui/%s.png") % name


static func _btn_boxes(kind: String) -> Dictionary:
	if kind == "cta" or kind == "seal":
		var base := "plate_cta" if kind == "cta" else "seal"
		var m := 6.0 if kind == "cta" else 4.0
		var cp := Vector4(22, 16, 22, 18) if kind == "cta" else Vector4(16, 9, 16, 11)
		var cpp := Vector4(22, 20, 22, 14) if kind == "cta" else Vector4(16, 11, 16, 9)
		return {"normal": sbt(base, m, cp), "hover": sbt(base + "_hover", m, cp), "pressed": sbt(base + "_pressed", m, cpp),
			"disabled": sbt("btn_disabled", 4, Vector4(14, 8, 14, 13)), "hover_pressed": sbt(base + "_pressed", m, cpp)}
	var k := "" if kind == "normal" else kind + "_"
	var nrm := "normal" if kind == "normal" else kind
	var hov := "hover" if kind == "normal" else kind + "_hover"
	var pad := Vector4(14, 8, 14, 13)
	var ppad := Vector4(14, 14, 14, 7)
	return {"normal": sbt("btn_" + nrm, 4, pad), "hover": sbt("btn_" + hov, 4, pad),
		"pressed": sbt("btn_%spressed" % k, 4, ppad), "disabled": sbt("btn_disabled", 4, pad),
		"hover_pressed": sbt("btn_%spressed" % k, 4, ppad)}


## Restyle a button: "primary" (ember gold, the main action), "cta" (the big forged plate: START WAVE, Play), "seal" (wax
## red, weighty confirmations), "danger" (blood), "good" (green), "tab"/"tab_on", "std"/"std_on" (war standards), "flat"
## or "normal". Primary and cta buttons glow with a slow pulse and land with a heavier sound.
static func style(b: Button, kind: String) -> Button:
	if kind == "std" or kind == "std_on":
		var son := kind == "std_on"
		var sb := sbt("std_on" if son else "std_off", 3, Vector4(10, 8, 10, 12))
		sb.texture_margin_bottom = 5 * UI_PX
		for st in ["normal", "hover", "pressed", "hover_pressed", "disabled"]:
			b.add_theme_stylebox_override(st, sb if (son or st == "normal" or st == "disabled") else sbt("std_on", 3, Vector4(10, 8, 10, 12)))
		b.add_theme_color_override("font_color", BONE if son else DIM)
		b.add_theme_color_override("font_hover_color", GOLD)
		return b
	if kind == "tab" or kind == "tab_on":
		var on := kind == "tab_on"
		var bx := sbt("tab_on" if on else "tab_off", 3, Vector4(10, 6, 10, 6))
		for st in ["normal", "hover", "pressed", "hover_pressed", "disabled"]:
			b.add_theme_stylebox_override(st, bx if (on or st == "normal" or st == "disabled") else sbt("tab_on", 3, Vector4(10, 6, 10, 6)))
		b.add_theme_color_override("font_color", GOLD if on else DIM)
		b.add_theme_color_override("font_hover_color", GOLD if on else INK)
		return b
	if kind == "flat":
		for st in ["normal", "hover", "pressed", "hover_pressed", "disabled"]:
			b.add_theme_stylebox_override(st, StyleBoxEmpty.new())
		b.add_theme_color_override("font_hover_color", GOLD)
		return b
	var boxes := _btn_boxes(kind)
	for st in boxes:
		b.add_theme_stylebox_override(st, boxes[st])
	if kind == "primary" or kind == "cta":
		for c in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_focus_color"]:
			b.add_theme_color_override(c, INK_DARK)
		b.add_theme_constant_override("outline_size", 0)
		if kind == "cta":
			b.add_theme_font_override("font", font("title"))
		pulse(b)
		if not b.has_meta("thump"):
			b.set_meta("thump", true)
			b.pressed.connect(func(): sfx("stamp", -10.0))
	elif kind == "seal":
		for c in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_focus_color"]:
			b.add_theme_color_override(c, BONE)
	return b


## A slow glow on a primary action (cheap: one looping tween on the button's own modulate, gone with the button).
static func pulse(c: CanvasItem, amount := 0.14, period := 1.8) -> void:
	if c.has_meta("pulse"):
		return
	c.set_meta("pulse", true)
	var tw := c.create_tween().set_loops()
	tw.tween_property(c, "self_modulate", Color(1.0 + amount, 1.0 + amount * 0.7, 1.0 + amount * 0.3), period * 0.5).set_trans(Tween.TRANS_SINE)
	tw.tween_property(c, "self_modulate", Color.WHITE, period * 0.5).set_trans(Tween.TRANS_SINE)


## A small HUD pill: optional icon plus text.
static func chip(icon_name: String, text: String, size: int = 18, color: Color = INK, kind: String = "dark") -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", sbt("chip_" + kind, 3, Vector4(10, 3, 12, 4)))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 6)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(h)
	if icon_name != "" and ResourceLoader.exists("res://assets/gen/icons/%s.png" % icon_name):
		var ic := tex_rect(icon(icon_name), roundf(size / 12.0 * 1.2))
		ic.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(ic)
	var l := label(text, size, color)
	l.name = "Text"
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(l)
	return p


static func chip_set(c: PanelContainer, text: String) -> void:
	var l: Label = c.find_child("Text", true, false)
	if l:
		l.text = text


## A titled section: a dark inset box with a heading. Returns the VBox to fill.
static func section(parent: Node, title: String = "", kind: String = "dark") -> VBoxContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", sbt("inset_" + kind, 3, Vector4(12, 10, 12, 12)))
	parent.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	p.add_child(v)
	if title != "":
		v.add_child(heading(title, 22))
	return v


## A heading in the display font with a gold rule underneath.
static func heading(text: String, size: int = 26, color: Color = GOLD, rule: bool = true) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var l := title_label(text, int(size * 1.3), color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(l)
	if rule:
		v.add_child(divider())
	return v


static func divider() -> Control:
	var d := PanelContainer.new()
	var sb := sbt("divider", 0)
	sb.texture_margin_left = 7 * UI_PX
	sb.texture_margin_right = 3 * UI_PX
	sb.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_STRETCH
	sb.set_content_margin_all(0)
	d.add_theme_stylebox_override("panel", sb)
	d.custom_minimum_size = Vector2(0, 5 * UI_PX)
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return d


## A red title banner with centred text.
static func ribbon(text: String, size: int = 28) -> PanelContainer:
	var p := PanelContainer.new()
	var sb := sbt("ribbon", 0, Vector4(40, 2, 40, 16))
	sb.texture_margin_left = 8 * UI_PX
	sb.texture_margin_right = 8 * UI_PX
	sb.texture_margin_top = 3 * UI_PX
	sb.texture_margin_bottom = 5 * UI_PX
	p.add_theme_stylebox_override("panel", sb)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var l := title_label(text, int(size * 1.3), BONE, HORIZONTAL_ALIGNMENT_CENTER)
	p.add_child(l)
	p.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	return p


## A pixel progress bar in one of: gold, red, green, blue, violet.
static func bar(color_name: String = "gold", h: float = 18.0, tint := Color.WHITE) -> ProgressBar:
	var pb := ProgressBar.new()
	pb.show_percentage = false
	pb.custom_minimum_size = Vector2(0, h)
	pb.add_theme_stylebox_override("background", sbt("bar_bg", 2, Vector4(0, 0, 0, 0)))
	var f := sbt("bar_" + color_name, 1, Vector4(0, 0, 0, 0), tint)
	f.expand_margin_top = -UI_PX
	f.expand_margin_bottom = -UI_PX
	f.expand_margin_left = -UI_PX
	f.expand_margin_right = -UI_PX
	pb.add_theme_stylebox_override("fill", f)
	pb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return pb


## Wraps a control in a framed panel ("main" brass frame, "dark" or "parch").
static func framed(kind: String = "main", pad: float = 16.0) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", sbt("panel_" + kind, 5, Vector4(pad, pad, pad, pad)))
	return p


static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = font("body")
	t.default_font_size = 20
	t.set_color("font_color", "Label", INK)
	t.set_color("font_shadow_color", "Label", Color(0, 0, 0, 0.85))
	t.set_constant("shadow_offset_x", "Label", 2)
	t.set_constant("shadow_offset_y", "Label", 2)
	t.set_stylebox("panel", "PanelContainer", sbt("panel_main", 5, Vector4(16, 16, 16, 16)))
	t.set_stylebox("panel", "Panel", sbt("panel_main", 5, Vector4(16, 16, 16, 16)))
	var bx := _btn_boxes("normal")
	for st in bx:
		t.set_stylebox(st, "Button", bx[st])
	t.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	t.set_font("font", "Button", font("bold"))
	t.set_color("font_color", "Button", INK)
	t.set_color("font_hover_color", "Button", Color(1, 0.9, 0.7))
	t.set_color("font_pressed_color", "Button", GOLD)
	t.set_color("font_hover_pressed_color", "Button", GOLD)
	t.set_color("font_disabled_color", "Button", Color(0.42, 0.39, 0.37))
	t.set_color("font_outline_color", "Button", SOOT)
	t.set_constant("outline_size", "Button", 4)
	var ob := _btn_boxes("normal")
	for st in ["normal", "hover", "pressed", "disabled"]:
		t.set_stylebox(st, "OptionButton", ob[st])
	t.set_stylebox("focus", "OptionButton", StyleBoxEmpty.new())
	t.set_font("font", "OptionButton", font("bold"))
	t.set_stylebox("panel", "PopupMenu", sbt("panel_dark", 5, Vector4(10, 10, 10, 10)))
	t.set_stylebox("hover", "PopupMenu", sbt("inset_light", 3, Vector4(8, 4, 8, 4)))
	t.set_font_size("font_size", "PopupMenu", 22)
	t.set_stylebox("panel", "TabContainer", sbt("panel_main", 5, Vector4(12, 12, 12, 12)))
	t.set_stylebox("background", "ProgressBar", sbt("bar_bg", 2, Vector4(0, 0, 0, 0)))
	var fill := sbt("bar_gold", 1, Vector4(0, 0, 0, 0))
	fill.expand_margin_top = -UI_PX
	fill.expand_margin_bottom = -UI_PX
	fill.expand_margin_left = -UI_PX
	fill.expand_margin_right = -UI_PX
	t.set_stylebox("fill", "ProgressBar", fill)
	for sbn in ["VScrollBar", "HScrollBar"]:
		t.set_stylebox("scroll", sbn, sbt("scroll_bg", 2, Vector4(6, 6, 6, 6)))
		t.set_stylebox("grabber", sbn, sbt("grab_normal", 2, Vector4(6, 8, 6, 8)))
		t.set_stylebox("grabber_highlight", sbn, sbt("grab_hover", 2, Vector4(6, 8, 6, 8)))
		t.set_stylebox("grabber_pressed", sbn, sbt("grab_hover", 2, Vector4(6, 8, 6, 8)))
	t.set_stylebox("panel", "TooltipPanel", sbt("panel_main", 5, Vector4(12, 10, 12, 10)))
	t.set_color("font_color", "TooltipLabel", INK)
	t.set_font_size("font_size", "TooltipLabel", 16)
	for le in ["LineEdit", "TextEdit"]:
		t.set_stylebox("normal", le, sbt("inset_dark", 3, Vector4(10, 6, 10, 6)))
		t.set_stylebox("focus", le, sbt("inset_light", 3, Vector4(10, 6, 10, 6)))
	t.set_stylebox("slider", "HSlider", sbt("bar_bg", 2, Vector4(0, 4, 0, 4)))
	t.set_stylebox("grabber_area", "HSlider", sbt("bar_gold", 1, Vector4(0, 4, 0, 4)))
	t.set_stylebox("grabber_area_highlight", "HSlider", sbt("bar_gold", 1, Vector4(0, 4, 0, 4)))
	_theme = t
	return t


## Install the theme everywhere: the root window's theme does not reach controls under CanvasLayers and Node2Ds,
## so it is also merged into the engine's default theme (and its default font).
static func install(tree: SceneTree) -> void:
	var t := theme()
	tree.root.theme = t
	var d := ThemeDB.get_default_theme()
	d.merge_with(t)
	d.default_font = t.default_font
	d.default_font_size = t.default_font_size
	ThemeDB.fallback_font = t.default_font
	ThemeDB.fallback_font_size = t.default_font_size


static func label(text: String, size: int = 20, color: Color = INK, align := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", SOOT)
	l.add_theme_constant_override("outline_size", maxi(3, size / 5))
	var so := maxi(1, size / 11)
	l.add_theme_constant_override("shadow_offset_x", so)
	l.add_theme_constant_override("shadow_offset_y", so)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.75))
	l.horizontal_alignment = align
	return l


static func button(text: String, cb: Callable, size: int = 22, min_size := Vector2(0, 60)) -> Button:
	var b := Button.new()
	b.text = text
	b.add_theme_font_size_override("font_size", size)
	b.custom_minimum_size = min_size
	b.pressed.connect(func(): sfx("click", -8.0))
	b.pressed.connect(cb)
	return b


static func tex_rect(t: Texture2D, scale: float) -> TextureRect:
	var r := TextureRect.new()
	r.texture = t
	r.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.custom_minimum_size = Vector2(t.get_width(), t.get_height()) * scale
	r.size = r.custom_minimum_size
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


static func icon_text(icon_name: String, text: String, size: int = 18, color: Color = INK) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 4)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var ic := tex_rect(icon(icon_name), size / 12.0 * 1.5)
	ic.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(ic)
	var l := label(text, size, color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(l)
	return h


## A full-screen menu backdrop: a dark tiled pattern with a soft light in the middle. Ignores input.
static func backdrop() -> Control:
	var c := Control.new()
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tr := TextureRect.new()
	tr.texture = tex("res://assets/gen/ui/bg_tile.png")
	tr.stretch_mode = TextureRect.STRETCH_TILE
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	tr.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.add_child(tr)
	var glow := TextureRect.new()
	glow.texture = light_texture()
	glow.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	glow.stretch_mode = TextureRect.STRETCH_SCALE
	glow.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	glow.modulate = Color(0.9, 0.38, 0.12, 0.16)
	glow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	glow.anchor_top = 0.35
	c.add_child(glow)
	atmosphere(c)
	return c


## Full-screen dark backdrop that eats input underneath an overlay.
static func dimmer(alpha: float = 0.72) -> ColorRect:
	var c := ColorRect.new()
	c.color = Color(0.02, 0.015, 0.015, alpha)
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_STOP
	return c


static func clear(node: Node) -> void:
	for c in node.get_children():
		node.remove_child(c)
		c.queue_free()


# ------------------------------------------------------------------ the war-epic look: titles, banners, embers, smoke
## A title in the display face, carved: a heavy soot outline and a deep drop shadow so it reads over anything.
static func title_label(text: String, size: int = 32, color: Color = GOLD, align := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := label(text, size, color, align)
	l.add_theme_font_override("font", font("title"))
	l.add_theme_constant_override("outline_size", maxi(4, size / 6))
	var so := maxi(2, size / 12)
	l.add_theme_constant_override("shadow_offset_x", 0)
	l.add_theme_constant_override("shadow_offset_y", so)
	l.add_theme_color_override("font_shadow_color", Color(0.25, 0.05, 0.02, 0.9))
	return l


## A hanging black war banner with a bronze hem and the text in bone (for screen titles).
static func banner(text: String, size: int = 28) -> PanelContainer:
	var p := ribbon(text, size)
	var sb: StyleBoxTexture = p.get_theme_stylebox("panel").duplicate()
	sb.texture = tex(ui_path("banner"))
	p.add_theme_stylebox_override("panel", sb)
	return p


## Smoky film over a menu: the vignette, a slow drift of smoke, rising embers and grain. All cheap CPU particles and
## TextureRects; `low` (or Low effects) keeps only the vignette.
static func atmosphere(parent: Control, embers_n: int = 26, low := false) -> Control:
	var c := Control.new()
	c.name = "Atmosphere"
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(c)
	low = low or not lights_on()
	if not low:
		smoke(c, 5)
		embers(c, embers_n)
		var gr := TextureRect.new()
		gr.texture = tex(ui_path("grain"))
		gr.stretch_mode = TextureRect.STRETCH_TILE
		gr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		gr.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		gr.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		gr.mouse_filter = Control.MOUSE_FILTER_IGNORE
		c.add_child(gr)
	c.add_child(vignette())
	return c


static func vignette(alpha := 1.0) -> TextureRect:
	var v := TextureRect.new()
	v.texture = tex(ui_path("vignette"))
	v.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	v.stretch_mode = TextureRect.STRETCH_SCALE
	v.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.modulate.a = alpha
	return v


## Embers rising from the bottom of `parent` (or from a band `rect` in its coordinates): CPU particles, a few dozen.
static func embers(parent: Control, amount: int = 24, rect := Rect2()) -> CPUParticles2D:
	var e := CPUParticles2D.new()
	e.name = "Embers"
	e.amount = amount
	e.lifetime = 5.0
	e.preprocess = 5.0
	e.texture = tex(ui_path("ember"))
	e.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	e.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	e.direction = Vector2(0.15, -1)
	e.spread = 18.0
	e.gravity = Vector2(6, -6)
	e.initial_velocity_min = 18.0
	e.initial_velocity_max = 46.0
	e.angular_velocity_min = -90.0
	e.angular_velocity_max = 90.0
	e.scale_amount_min = 0.6
	e.scale_amount_max = 1.5
	var g := Gradient.new()
	g.set_color(0, Color(1, 0.75, 0.4, 0.0))
	g.add_point(0.12, Color(1, 0.7, 0.35, 1.0))
	g.add_point(0.7, Color(1, 0.4, 0.15, 0.7))
	g.set_color(g.get_point_count() - 1, Color(0.6, 0.15, 0.05, 0.0))
	e.color_ramp = g
	parent.add_child(e)
	var place := func():
		var r: Rect2 = rect if rect.size != Vector2.ZERO else Rect2(Vector2(0, parent.size.y * 0.75), Vector2(parent.size.x, parent.size.y * 0.3))
		e.position = r.get_center()
		e.emission_rect_extents = r.size / 2.0
	place.call()
	parent.resized.connect(place)
	return e


## A few big pixel smoke wisps drifting slowly sideways across `parent` (tweened TextureRects, looping).
static func smoke(parent: Control, n: int = 4, tint := Color(0.55, 0.5, 0.48, 0.32)) -> void:
	for i in n:
		var s := TextureRect.new()
		s.texture = tex(ui_path("smoke"))
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		s.mouse_filter = Control.MOUSE_FILTER_IGNORE
		s.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		s.stretch_mode = TextureRect.STRETCH_SCALE
		var k := 3.0 + (i % 3) * 1.5
		s.size = Vector2(72, 72) * k
		s.modulate = tint
		parent.add_child(s)
		var y0 := 0.15 + 0.7 * fmod(i * 0.37, 1.0)
		var dur := 38.0 + i * 9.0
		var run := func(first: bool):
			var w := parent.size.x if parent.size.x > 0 else 1280.0
			var h := parent.size.y if parent.size.y > 0 else 720.0
			var x0 := (-s.size.x + fmod(i * 0.41, 1.0) * (w + s.size.x)) if first else -s.size.x
			s.position = Vector2(x0, h * y0 - s.size.y / 2.0)
			var tw := s.create_tween()
			tw.tween_property(s, "position:x", w + 10.0, dur * (w + 10.0 - x0) / (w + s.size.x))
			return tw
		var loop: Callable
		loop = func(first: bool):
			var tw: Tween = run.call(first)
			tw.finished.connect(func(): loop.call(false))
		loop.call(true)


## A banner or title slams in: from big and transparent to its place, with a thump (and a little dust of embers).
static func slam_in(c: Control, delay := 0.0, sound := "stamp") -> void:
	c.pivot_offset = c.size / 2.0
	c.scale = Vector2(1.6, 1.6)
	c.modulate.a = 0.0
	var tw := c.create_tween()
	tw.tween_interval(delay)
	tw.tween_callback(func(): c.pivot_offset = c.size / 2.0)
	tw.tween_property(c, "scale", Vector2(0.96, 0.96), 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.parallel().tween_property(c, "modulate:a", 1.0, 0.12)
	tw.tween_callback(func():
		if sound != "":
			sfx(sound, -6.0)
		buzz(30))
	tw.tween_property(c, "scale", Vector2.ONE, 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## An ink-burn wipe: the screen goes to soot from the edges in, `mid` runs while it is black, then it burns away.
static func ink_burn(tree: SceneTree, mid: Callable, dur := 0.5) -> void:
	var layer := CanvasLayer.new()
	layer.layer = 120
	tree.root.add_child(layer)
	var r := ColorRect.new()
	r.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_STOP
	r.color = SOOT
	var m := ShaderMaterial.new()
	m.shader = tex_shader("res://shaders/ink_burn.gdshader")
	m.set_shader_parameter("t", 0.0)
	r.material = m
	layer.add_child(r)
	var tw := layer.create_tween()
	tw.tween_method(func(v: float): m.set_shader_parameter("t", v), 0.0, 1.0, dur * 0.5)
	tw.tween_callback(mid)
	tw.tween_method(func(v: float): m.set_shader_parameter("t", v), 1.0, 0.0, dur * 0.6)
	tw.tween_callback(layer.queue_free)


## The key art (tools/gen_key_art.py: the army on the ridge at night) filling `parent` like CSS cover, pixel-crisp,
## with the atmosphere on top. The web loader shows the same picture, so the hand-off from it doesn't flash.
static func key_art_backdrop(parent: Node, dim := 0.0) -> Control:
	var c := Control.new()
	c.name = "KeyArt"
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(c)
	var bg := ColorRect.new()
	bg.color = Color(0.04, 0.03, 0.03)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.add_child(bg)
	var art := TextureRect.new()
	art.texture = tex("res://assets/gen/ui/key_art.png")
	art.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	art.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.add_child(art)
	if dim > 0.0:
		var d := ColorRect.new()
		d.color = Color(0.03, 0.02, 0.02, dim)
		d.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		d.mouse_filter = Control.MOUSE_FILTER_IGNORE
		c.add_child(d)
	atmosphere(c, 20)
	return c
