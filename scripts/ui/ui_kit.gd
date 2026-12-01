class_name UIKit
extends RefCounted
## Shared look: theme, textures, labels and buttons sized for touch.

const INK := Color(0.96, 0.92, 0.84)
const DIM := Color(0.72, 0.68, 0.62)
const GOLD := Color(1.0, 0.82, 0.35)
const RED := Color(0.95, 0.35, 0.3)
const GREEN := Color(0.5, 0.9, 0.5)
const BLUE := Color(0.5, 0.75, 1.0)
const PANEL := Color(0.09, 0.07, 0.1, 0.93)
const EDGE := Color(0.45, 0.32, 0.22)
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
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = edge
	s.set_border_width_all(width)
	s.set_corner_radius_all(radius)
	s.set_content_margin_all(pad)
	return s


static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font_size = 20
	t.set_color("font_color", "Label", INK)
	t.set_stylebox("panel", "PanelContainer", box(PANEL, EDGE, 2, 6, 10))
	t.set_stylebox("panel", "Panel", box(PANEL, EDGE, 2, 6, 10))
	t.set_stylebox("normal", "Button", box(Color(0.27, 0.19, 0.14), Color(0.55, 0.4, 0.27), 2, 5, 10))
	t.set_stylebox("hover", "Button", box(Color(0.36, 0.26, 0.18), Color(0.75, 0.55, 0.32), 2, 5, 10))
	t.set_stylebox("pressed", "Button", box(Color(0.18, 0.12, 0.09), Color(0.9, 0.7, 0.4), 2, 5, 10))
	t.set_stylebox("disabled", "Button", box(Color(0.16, 0.14, 0.14), Color(0.3, 0.27, 0.25), 2, 5, 10))
	t.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	t.set_color("font_color", "Button", INK)
	t.set_color("font_hover_color", "Button", Color(1, 0.95, 0.8))
	t.set_color("font_pressed_color", "Button", GOLD)
	t.set_color("font_disabled_color", "Button", Color(0.5, 0.47, 0.44))
	t.set_stylebox("normal", "OptionButton", box(Color(0.2, 0.16, 0.13), Color(0.45, 0.33, 0.24), 2, 5, 8))
	t.set_stylebox("hover", "OptionButton", box(Color(0.28, 0.21, 0.16), Color(0.6, 0.45, 0.3), 2, 5, 8))
	t.set_stylebox("pressed", "OptionButton", box(Color(0.16, 0.12, 0.1), Color(0.6, 0.45, 0.3), 2, 5, 8))
	t.set_stylebox("focus", "OptionButton", StyleBoxEmpty.new())
	t.set_stylebox("panel", "PopupMenu", box(Color(0.12, 0.09, 0.1), EDGE, 2, 4, 6))
	t.set_font_size("font_size", "PopupMenu", 22)
	t.set_stylebox("panel", "TabContainer", box(PANEL, EDGE, 2, 6, 8))
	_theme = t
	return t


static func label(text: String, size: int = 20, color: Color = INK, align := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0.05, 0.03, 0.06))
	l.add_theme_constant_override("outline_size", maxi(2, size / 6))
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


## Full-screen dark backdrop that eats input underneath an overlay.
static func dimmer(alpha: float = 0.72) -> ColorRect:
	var c := ColorRect.new()
	c.color = Color(0.02, 0.01, 0.04, alpha)
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_STOP
	return c


static func clear(node: Node) -> void:
	for c in node.get_children():
		node.remove_child(c)
		c.queue_free()
