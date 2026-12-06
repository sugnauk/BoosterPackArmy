class_name UIKit
extends RefCounted
## Shared look: theme, textures, labels and buttons sized for touch.
##
## Skins by region. A screen region asks for a skin with UIKit.region(root, "plan") (its Theme, for the default look of
## every Button, PanelContainer and Label under it), which also calls UIKit.use("plan"): the palette below, the 9-slice
## kit and the body font that UIKit's builders read while the region is built. Every region wears Slate & Parchment in
## Field Iron: cool slate glass with a faint map grid, kept clean where text sits, with the grit on the rims (a dark
## forged-iron frame, chipped corners, rivets, an ember line along the foot), a parchment-cream top rule and dispatch
## tabs, a forged gold call to action, the amber PLAY plate (play_button), red-pencil dividers. The regions:
##   base       screens given no skin.
##   plan       planning between waves: placement and the bench, the shop, the unit inspector, camp overlays, the
##              Town's building and info panels.
##   battle     the battle HUD, the Town's HUD bar and the title's buttons.
##   celebrate  the same glass with a brighter gold for banners and headers that celebrate (pack opening, victory, era
##              advances): its kit (slate_gold) only draws those pieces and falls back to slate for the rest.
## The kits come from tools/gen_ui_skins.py (assets/gen/ui/<kit>/), drawn on the grid of tools/gen_ui_dark.py
## (assets/gen/ui/dark/), so every slice margin below fits all of them; a piece a kit does not draw falls back (its
## "fallback" kit, then the dark one). The palette is static state: use() sets it and it drops back to base at the next
## frame, so a builder that runs later (a timer, a refresh) calls use() again; buttons made by UIKit.button() do that
## for their callback. Text on a scene (over the battlefield or the town, not on a panel) takes base() colours and scene().
## Fonts: Handjet Bold for titles, headers and big numbers; Barlow Semi Condensed (Medium, SemiBold for bold) for body
## text, labels and small numbers, antialiased, with tabular figures. Small text never goes below a floor on screen:
## see text_floor().

const SLATE := {"INK": Color("eef0ec"), "DIM": Color("a8b2b8"), "GOLD": Color("e6c870"), "RED": Color("ec5c4c"),
	"GREEN": Color("98cc78"), "BLUE": Color("80b6ea"), "PANEL": Color(0.086, 0.11, 0.133, 0.9), "EDGE": Color("e6d6b0"),
	"BONE": Color("f8f2e2"), "EMBER": Color("d8b860"), "STEEL": Color("3a5a7a"), "BLOOD": Color("a8302a"),
	"INK_DARK": Color("221a06"), "OUTLINE": Color("05070a"), "SHADOW": Color(0, 0, 0, 0.55),
	"TSHADOW": Color(0, 0, 0, 0.6), "OUT_K": 6, "OUT_MIN": 2, "DIMMER": Color(0.02, 0.026, 0.032),
	"BTN": Color("eef0ec"), "BTN_HOVER": Color("e6c870"), "BTN_DOWN": Color("d8b860"), "BTN_OFF": Color("8a949a"),
	"BTN_OUT": 2, "SEAL_TEXT": Color("f8f2e2"), "TILE": true, "BANNER": Color("f0d890"),
	"kit": "slate", "fallback": "", "body": "barlow-semi-condensed-latin-500-normal",
	"bold": "barlow-semi-condensed-latin-600-normal"}
## celebrations: the same glass, a brighter gold
const CELEBRATE := {"INK": Color("fff8e8"), "DIM": Color("c8c6bc"), "GOLD": Color("ffd86a"), "RED": Color("ff6a5a"),
	"GREEN": Color("98cc78"), "BLUE": Color("80b6ea"), "PANEL": Color(0.086, 0.11, 0.133, 0.9), "EDGE": Color("f0c860"),
	"BONE": Color("fff6e0"), "EMBER": Color("f0c860"), "STEEL": Color("3a5a7a"), "BLOOD": Color("a8302a"),
	"INK_DARK": Color("221a06"), "OUTLINE": Color("05070a"), "SHADOW": Color(0, 0, 0, 0.6),
	"TSHADOW": Color(0, 0, 0, 0.65), "OUT_K": 6, "OUT_MIN": 2, "DIMMER": Color(0.02, 0.026, 0.032),
	"BTN": Color("eef0ec"), "BTN_HOVER": Color("ffd86a"), "BTN_DOWN": Color("f0c860"), "BTN_OFF": Color("8a949a"),
	"BTN_OUT": 2, "SEAL_TEXT": Color("fff6e0"), "TILE": true, "BANNER": Color("ffe090"),
	"kit": "slate_gold", "fallback": "slate", "body": "barlow-semi-condensed-latin-500-normal",
	"bold": "barlow-semi-condensed-latin-600-normal"}
const SKINS := {"base": SLATE, "plan": SLATE, "battle": SLATE, "celebrate": CELEBRATE}
const TITLE_FONT := "handjet-latin-700-normal"
const SOOT := Color(0.03, 0.025, 0.025)       # the black of wipes and hard outlines (every skin)

static var skin := "base"
static var INK: Color = SKINS["base"]["INK"]            # body text
static var DIM: Color = SKINS["base"]["DIM"]            # secondary text (still 6:1 on the panels)
static var GOLD: Color = SKINS["base"]["GOLD"]          # headings, values, the primary action
static var RED: Color = SKINS["base"]["RED"]            # danger, the enemy
static var GREEN: Color = SKINS["base"]["GREEN"]        # gains
static var BLUE: Color = SKINS["base"]["BLUE"]          # your side
static var PANEL: Color = SKINS["base"]["PANEL"]
static var EDGE: Color = SKINS["base"]["EDGE"]          # the trim
static var BONE: Color = SKINS["base"]["BONE"]          # text on banners and seals
static var EMBER: Color = SKINS["base"]["EMBER"]
static var STEEL: Color = SKINS["base"]["STEEL"]
static var BLOOD: Color = SKINS["base"]["BLOOD"]
static var INK_DARK: Color = SKINS["base"]["INK_DARK"]  # text on a gold plate or call to action
static var OUTLINE: Color = SKINS["base"]["OUTLINE"]    # label outlines
static var _reset_armed := false


## Switch the palette, kit and body font to a skin ("base", "plan", "battle", "celebrate") for what is built next and
## return the skin that was on. It drops back to base at the next frame.
static func use(name: String) -> String:
	var prev := skin
	if not SKINS.has(name):
		name = "base"
	if name != skin:
		skin = name
		var P: Dictionary = SKINS[name]
		INK = P["INK"]
		DIM = P["DIM"]
		GOLD = P["GOLD"]
		RED = P["RED"]
		GREEN = P["GREEN"]
		BLUE = P["BLUE"]
		PANEL = P["PANEL"]
		EDGE = P["EDGE"]
		BONE = P["BONE"]
		EMBER = P["EMBER"]
		STEEL = P["STEEL"]
		BLOOD = P["BLOOD"]
		INK_DARK = P["INK_DARK"]
		OUTLINE = P["OUTLINE"]
	if name != "base" and not _reset_armed:
		var tree := Engine.get_main_loop() as SceneTree
		if tree:
			_reset_armed = true
			tree.process_frame.connect(_reset_skin, CONNECT_ONE_SHOT)
	return prev


static func _reset_skin() -> void:
	_reset_armed = false
	use("base")


## A value of the current skin (or of `name`): a colour above, or a number such as OUT_K.
static func pal(key: String, name: String = "") -> Variant:
	return SKINS[name if name != "" else skin][key]


## A base (light) colour, whatever skin is on: for text that sits on a scene rather than on a panel.
static func base(key: String) -> Color:
	return SKINS["base"][key]


## Make `c` a skin region: use() the skin now, and give `c` the skin's Theme so the default Buttons, panels and labels
## under it take the skin's look too. Returns `c`.
static func region(c: Control, name: String) -> Control:
	use(name)
	c.theme = theme(name)
	return c


## The current skin's colour as BBCode hex: "[color=#%s]" % UIKit.hex("GOLD").
static func hex(key: String) -> String:
	return (SKINS[skin][key] as Color).to_html(false)


## A colour for text on the current skin's panels: a dark colour (an ink tint) is lifted until it reads on the glass
## (at least 4.5:1); light colours (rarities, stat tints) are returned as they are.
static func ink(c: Color) -> Color:
	return lit(c) if c.get_luminance() < 0.3 else c


## A colour for text over a scene (the battlefield, the town): a dark ink colour is lifted until it reads on dark art.
static func lit(c: Color) -> Color:
	var l := c.get_luminance()
	if l >= 0.5:
		return c
	return Color(c.lightened(clampf((0.5 - l) / maxf(0.01, 1.0 - l), 0.0, 0.85)), c.a)


## A label that sits on a scene, not a panel: light text with the base dark outline and shadow (any skin).
static func scene(l: Label) -> Label:
	l.add_theme_color_override("font_outline_color", SOOT)
	var size := l.get_theme_font_size("font_size")
	l.add_theme_constant_override("outline_size", maxi(3, size / 5))
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.75))
	return l
## Banner colours a player can give an army (index stored on the army; -1 = faction colour).
const BANNERS := [Color(0.85, 0.2, 0.2), Color(0.95, 0.6, 0.15), Color(0.95, 0.85, 0.3), Color(0.35, 0.75, 0.35),
	Color(0.25, 0.6, 0.9), Color(0.55, 0.35, 0.85), Color(0.9, 0.9, 0.9), Color(0.15, 0.15, 0.2)]

static var _tex_cache := {}
static var _themes := {}
static var _light: Texture2D
static var _holo: Shader


static func tex(path: String) -> Texture2D:
	if not _tex_cache.has(path):
		_tex_cache[path] = load(path)
	return _tex_cache[path]


## A UI icon (assets/gen/icons, low-poly renders by tools/gen_icons3d.py, 48 px) at px pixels across: downsampled once
## and cached, so it is drawn 1:1 under the UI's nearest filtering. The default 12 is the icons' logical size (the old
## pixel icons' size, so layouts keep it); tex_rect() asks for the size it shows an icon at.
static func icon(name: String, px := 12) -> Texture2D:
	var key := "icon:%s:%d" % [name, px]
	if _tex_cache.has(key):
		return _tex_cache[key]
	var src: Texture2D = tex("res://assets/gen/icons/%s.png" % name)
	var out: Texture2D = src
	var img: Image = src.get_image() if src else null
	if img:
		if img.is_compressed():
			img.decompress()
		if img.get_width() != px:
			img.resize(px, px, Image.INTERPOLATE_LANCZOS)
		out = ImageTexture.create_from_image(img)
	if out:
		out.set_meta("icon", name)
	_tex_cache[key] = out
	return out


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


## Dynamic lights and the richer effects: off on the Low graphics preset (Gfx: Settings > Graphics, Auto on a phone,
## or ?lowfx in the URL).
static func lights_on() -> bool:
	return bool(Gfx.k("lights"))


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
static var _fonts := {}


## The game's fonts: "title" and "num" (Handjet Bold: titles, headers and big numbers), "body" and "bold" (Barlow Semi
## Condensed Medium and SemiBold: body text, labels and small numbers). `for_skin` picks a skin's body face (default:
## the current). Body faces are smooth (antialiased, lightly hinted) with tabular figures, so numbers line up.
static func font(kind: String = "body", for_skin: String = "") -> Font:
	var face: String = TITLE_FONT if kind == "title" or kind == "num" else str(SKINS[for_skin if for_skin != "" else skin][kind])
	if _fonts.has(face):
		return _fonts[face]
	var f: FontFile = load("res://assets/fonts/%s.woff2" % face)
	var smooth := face != TITLE_FONT
	f.antialiasing = TextServer.FONT_ANTIALIASING_GRAY
	f.hinting = TextServer.HINTING_LIGHT if smooth else TextServer.HINTING_NONE
	f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_AUTO if smooth else TextServer.SUBPIXEL_POSITIONING_DISABLED
	# no ligatures: the pixel faces' "fi"/"fl" glyphs read as other letters at small sizes
	var ts := TextServerManager.get_primary_interface()
	f.opentype_feature_overrides = {ts.name_to_tag("liga"): 0, ts.name_to_tag("clig"): 0}
	if smooth:
		f.opentype_feature_overrides[ts.name_to_tag("tnum")] = 1  # tabular figures
	var fb: Array[Font] = []
	if ResourceLoader.exists("res://assets/fonts/barlow-semi-condensed-latin-ext-500-normal.woff2"):
		fb.append(load("res://assets/fonts/barlow-semi-condensed-latin-ext-500-normal.woff2"))
	if not _fonts.has("_engine"):
		_fonts["_engine"] = ThemeDB.fallback_font
	if _fonts["_engine"]:
		fb.append(_fonts["_engine"])
	f.fallbacks = fb
	_fonts[face] = f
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
	if SKINS[skin]["TILE"]:
		# the panel's map grid tiles instead of stretching (a stretched grid smears)
		s.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
		s.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
	return s


static var _kit_has := {}


## The image for a UI piece in the current skin's kit, else its fallback kit's, else the dark kit's.
static func ui_path(name: String) -> String:
	var key: String = str(SKINS[skin]["kit"]) + "/" + name
	if not _kit_has.has(key):
		var p := "res://assets/gen/ui/%s.png" % key
		var fb := str(SKINS[skin].get("fallback", ""))
		if not ResourceLoader.exists(p) and fb != "":
			p = "res://assets/gen/ui/%s/%s.png" % [fb, name]
		if not ResourceLoader.exists(p):
			p = "res://assets/gen/ui/dark/%s.png" % name
		_kit_has[key] = p
	return _kit_has[key]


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


## Restyle a button: "primary" (ember gold, the main action), "cta" (the big forged plate: START WAVE), "seal" (wax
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
	if skin != "base":
		_btn_colors(b)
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
			b.add_theme_color_override(c, pal("SEAL_TEXT"))
		# a wax seal is dark in every skin: its text keeps a dark outline
		b.add_theme_color_override("font_outline_color", OUTLINE)
		b.add_theme_constant_override("outline_size", int(pal("BTN_OUT")))
	return b


## The current skin's text colours on a button (its kit's plain button), so it reads whatever theme is above it.
static func _btn_colors(b: Button) -> void:
	b.add_theme_color_override("font_color", pal("BTN"))
	b.add_theme_color_override("font_focus_color", pal("BTN"))
	b.add_theme_color_override("font_hover_color", pal("BTN_HOVER"))
	b.add_theme_color_override("font_pressed_color", pal("BTN_DOWN"))
	b.add_theme_color_override("font_hover_pressed_color", pal("BTN_DOWN"))
	b.add_theme_color_override("font_disabled_color", pal("BTN_OFF"))
	b.add_theme_color_override("font_outline_color", OUTLINE)
	b.add_theme_constant_override("outline_size", int(pal("BTN_OUT")))


## A slow glow on a primary action (cheap: one looping tween on the button's own modulate, gone with the button).
static func pulse(c: CanvasItem, amount := 0.14, period := 1.8) -> void:
	if c.has_meta("pulse"):
		return
	c.set_meta("pulse", true)
	var tw := c.create_tween().set_loops()
	tw.tween_property(c, "self_modulate", Color(1.0 + amount, 1.0 + amount * 0.7, 1.0 + amount * 0.3), period * 0.5).set_trans(Tween.TRANS_SINE)
	tw.tween_property(c, "self_modulate", Color.WHITE, period * 0.5).set_trans(Tween.TRANS_SINE)


## The title's PLAY: the amber plate (tools/gen_ui_skins.py, plate_play*) in its forged frame, the one focal point of the
## hub. Idle: a dark pool behind it (so the orange lifts off the ember-lit key art), a warm halo that breathes, the plate
## warming and cooling, a glint sweeping its face and a few sparks off its top edge. Pressed: the plate sinks into the
## frame, the rim lights ember and sparks burst. On the Low graphics preset only the halo breathes (one tween).
static func play_button(text: String, cb: Callable, size := Vector2(440, 108), font_size := 76) -> Button:
	var b := button(text, cb, font_size, size)
	b.add_theme_font_override("font", font("title"))
	var boxes := {}
	for st in ["normal", "hover", "pressed"]:
		var s := StyleBoxTexture.new()
		s.texture = tex(ui_path("plate_play" + ("" if st == "normal" else "_" + st)))
		s.texture_margin_left = 4 * UI_PX
		s.texture_margin_right = 4 * UI_PX
		s.texture_margin_top = 4 * UI_PX
		s.texture_margin_bottom = 7 * UI_PX
		var down := 6.0 if st == "pressed" else 0.0
		s.content_margin_left = 24
		s.content_margin_right = 24
		s.content_margin_top = 6 + down
		s.content_margin_bottom = 22 - down
		boxes[st] = s
	for st in ["normal", "focus", "disabled"]:
		b.add_theme_stylebox_override(st, boxes["normal"])
	b.add_theme_stylebox_override("hover", boxes["hover"])
	b.add_theme_stylebox_override("pressed", boxes["pressed"])
	b.add_theme_stylebox_override("hover_pressed", boxes["pressed"])
	for c in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_focus_color"]:
		b.add_theme_color_override(c, Color("220c02"))  # 5.7:1 on the face's darkest orange
	b.add_theme_constant_override("outline_size", 0)
	b.pressed.connect(func(): sfx("stamp", -10.0))
	_play_fx(b, size)
	return b


static func _soft(col: Color, inner: float, w := 128, h := 64) -> GradientTexture2D:
	var g := Gradient.new()
	g.set_color(0, Color(col, inner))
	g.add_point(0.5, Color(col, inner * 0.45))
	g.set_color(g.get_point_count() - 1, Color(col, 0.0))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	t.width = w
	t.height = h
	return t


## A soft texture under a button, `grow` px past its edges (drawn behind it, kept to its size).
static func _behind(b: Button, t: Texture2D, grow: Vector2, add: bool) -> TextureRect:
	var r := TextureRect.new()
	r.texture = t
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.show_behind_parent = true
	r.position = -grow
	r.size = b.custom_minimum_size + grow * 2.0
	if add:
		var m := CanvasItemMaterial.new()
		m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		r.material = m
	b.add_child(r)
	b.resized.connect(func(): r.size = b.size + grow * 2.0)
	return r


static func _play_fx(b: Button, size: Vector2) -> void:
	# the dark pool under the plate, then the warm halo that breathes
	# (kept within the gaps either side, so it never draws over the dock buttons beside it)
	_behind(b, _soft(Color(0.01, 0.008, 0.01), 0.9), Vector2(14, 70), false).name = "Shade"
	var halo := _behind(b, _soft(Color(1.0, 0.5, 0.12), 0.8), Vector2(12, 40), true)
	halo.name = "Halo"
	halo.modulate.a = 0.3
	var ht := halo.create_tween().set_loops()
	ht.tween_property(halo, "modulate:a", 0.7, 1.2).set_trans(Tween.TRANS_SINE)
	ht.tween_property(halo, "modulate:a", 0.3, 1.2).set_trans(Tween.TRANS_SINE)
	if Gfx.level() == Gfx.LOW:
		return
	# the plate warms and cools with the halo
	var bt := b.create_tween().set_loops()
	bt.tween_property(b, "self_modulate", Color(1.1, 1.03, 0.94), 1.2).set_trans(Tween.TRANS_SINE)
	bt.tween_property(b, "self_modulate", Color.WHITE, 1.2).set_trans(Tween.TRANS_SINE)
	# a glint sweeping the face every few seconds
	var clip := Control.new()
	clip.name = "Glint"
	clip.clip_contents = true
	clip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip.position = Vector2(9, 9)
	clip.size = size - Vector2(18, 30)
	b.add_child(clip)
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 0))
	g.add_point(0.5, Color(1, 0.96, 0.85, 0.5))
	g.set_color(g.get_point_count() - 1, Color(1, 1, 1, 0))
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.width = 32
	gt.height = 4
	var bar := TextureRect.new()
	bar.texture = gt
	bar.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	bar.stretch_mode = TextureRect.STRETCH_SCALE
	bar.size = Vector2(46, size.y * 1.6)
	bar.rotation = deg_to_rad(18)
	bar.position = Vector2(-120, -size.y * 0.4)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var am := CanvasItemMaterial.new()
	am.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	bar.material = am
	clip.add_child(bar)
	var sw := bar.create_tween().set_loops()
	sw.tween_interval(2.6)
	sw.tween_property(bar, "position:x", size.x + 80.0, 1.0).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	sw.tween_property(bar, "position:x", -120.0, 0.0)
	# a few sparks lifting off the top edge, and a burst on the press
	_sparks(b, 9, size).name = "Sparks"
	b.button_down.connect(func():
		var burst := _sparks(b, 22, size)
		burst.one_shot = true
		burst.explosiveness = 0.9
		burst.preprocess = 0.0
		burst.initial_velocity_max = 140.0
		burst.position = size / 2.0
		burst.emission_rect_extents = Vector2(size.x * 0.45, size.y * 0.35)
		burst.spread = 80.0
		burst.finished.connect(burst.queue_free)
		burst.restart())


static func _sparks(b: Control, amount: int, size: Vector2) -> CPUParticles2D:
	var e := CPUParticles2D.new()
	e.amount = amount
	e.lifetime = 1.6
	e.preprocess = 2.0
	e.texture = tex(ui_path("ember"))
	e.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	e.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	e.emission_rect_extents = Vector2(size.x * 0.45, 4)
	e.position = Vector2(size.x / 2.0, 14)
	e.direction = Vector2(0, -1)
	e.spread = 25.0
	e.gravity = Vector2(0, -20)
	e.initial_velocity_min = 20.0
	e.initial_velocity_max = 55.0
	e.scale_amount_min = 1.0
	e.scale_amount_max = 2.0
	var g := Gradient.new()
	g.set_color(0, Color(1, 0.95, 0.7, 0.0))
	g.add_point(0.1, Color(1, 0.9, 0.55, 1.0))
	g.add_point(0.6, Color(1, 0.45, 0.1, 0.8))
	g.set_color(g.get_point_count() - 1, Color(0.6, 0.15, 0.05, 0.0))
	e.color_ramp = g
	b.add_child(e)
	return e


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


## A celebration header in gold-leaf cloth (the celebrate skin), whatever skin is on: a crimson ribbon, or with
## `royal` the royal-blue banner. Use it for banners and headers only.
static func cloth(text: String, size: int = 28, royal := false) -> PanelContainer:
	var prev := use("celebrate")
	var p := banner(text, size) if royal else ribbon(text, size)
	use(prev)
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


## A skin's Theme (default: base, the one install() puts on the whole game); cached per skin.
static func theme(name: String = "base") -> Theme:
	if _themes.has(name):
		return _themes[name]
	var prev := use(name)
	var t := _build_theme()
	use(prev)
	_themes[name] = t
	return t


static func _build_theme() -> Theme:
	var t := Theme.new()
	t.default_font = font("body")
	t.default_font_size = 20
	t.set_color("font_color", "Label", INK)
	t.set_color("font_shadow_color", "Label", Color(0, 0, 0, 0.85) if skin == "base" else pal("SHADOW"))
	t.set_constant("shadow_offset_x", "Label", 2)
	t.set_constant("shadow_offset_y", "Label", 2)
	for rt in ["RichTextLabel"]:
		t.set_color("default_color", rt, INK)
		t.set_font("normal_font", rt, font("body"))
		t.set_font("bold_font", rt, font("bold"))
	t.set_stylebox("panel", "PanelContainer", sbt("panel_main", 5, Vector4(16, 16, 16, 16)))
	t.set_stylebox("panel", "Panel", sbt("panel_main", 5, Vector4(16, 16, 16, 16)))
	var bx := _btn_boxes("normal")
	for st in bx:
		t.set_stylebox(st, "Button", bx[st])
	t.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	t.set_font("font", "Button", font("bold"))
	t.set_color("font_color", "Button", pal("BTN"))
	t.set_color("font_hover_color", "Button", pal("BTN_HOVER"))
	t.set_color("font_pressed_color", "Button", pal("BTN_DOWN"))
	t.set_color("font_hover_pressed_color", "Button", pal("BTN_DOWN"))
	t.set_color("font_disabled_color", "Button", pal("BTN_OFF"))
	t.set_color("font_outline_color", "Button", OUTLINE)
	t.set_constant("outline_size", "Button", int(pal("BTN_OUT")))
	t.set_color("font_color", "OptionButton", pal("BTN"))
	t.set_color("font_color", "CheckBox", INK)
	t.set_color("font_color", "CheckButton", INK)
	t.set_color("font_color", "LineEdit", INK)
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
	return t


## The smallest text on screen, in physical pixels: labels and captions 14, stat numbers 18. On a phone the canvas is
## scaled down, so the floor in canvas units grows to match (14 px on screen is about 18 canvas px at 844x390).
const FLOOR_TEXT := 14.0
const FLOOR_NUM := 18.0
static var _num_re: RegEx


static func _on_node_added(n: Node) -> void:
	if n is Label or n is Button or n is RichTextLabel or n is LineEdit:
		text_floor.call_deferred(n)


## How many canvas pixels one screen pixel is worth (above 1 on a phone, whose canvas is scaled down).
static func screen_k() -> float:
	var tree := Engine.get_main_loop() as SceneTree
	if tree == null:
		return 1.0
	var win := tree.root
	var phys := minf(float(win.size.y) / 720.0, float(win.size.x) / 1280.0) * win.content_scale_factor
	return 1.0 / clampf(phys, 0.5, 1.0)


## Raise a control's text to the floor (a label whose text is a number gets the number floor). Runs on every Label,
## Button, RichTextLabel and LineEdit as it enters the tree; call it again after giving a label a number later.
static func text_floor(c: Control) -> void:
	if not is_instance_valid(c) or not c.is_inside_tree() or c.has_meta("no_floor"):
		return
	if _num_re == null:
		_num_re = RegEx.create_from_string("^[\\s$+\\-x×]*[0-9][0-9,.:/%\\s+\\-]*[a-zA-Z%]{0,2}$")
	var key := "normal_font_size" if c is RichTextLabel else "font_size"
	var k := screen_k()
	var want := int(ceil(FLOOR_TEXT * k))
	if c is Label and _num_re.search(str((c as Label).text).strip_edges()) != null:
		want = int(ceil(FLOOR_NUM * k))
	if c.get_theme_font_size(key) < want:
		c.add_theme_font_size_override(key, want)
	if c is RichTextLabel:
		for k2 in ["bold_font_size", "italics_font_size", "mono_font_size", "bold_italics_font_size"]:
			if c.get_theme_font_size(k2) < want:
				c.add_theme_font_size_override(k2, want)


## Install the theme everywhere: the root window's theme does not reach controls under CanvasLayers and Node2Ds,
## so it is also merged into the engine's default theme (and its default font).
static func install(tree: SceneTree) -> void:
	if not tree.node_added.is_connected(_on_node_added):
		tree.node_added.connect(_on_node_added)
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
	l.add_theme_color_override("font_outline_color", OUTLINE)
	l.add_theme_constant_override("outline_size", maxi(int(pal("OUT_MIN")), size / int(pal("OUT_K"))))
	var so := maxi(1, size / 11)
	l.add_theme_constant_override("shadow_offset_x", so)
	l.add_theme_constant_override("shadow_offset_y", so)
	l.add_theme_color_override("font_shadow_color", pal("SHADOW"))
	if skin != "base":
		l.add_theme_font_override("font", font("body"))
	l.horizontal_alignment = align
	return l


## A button sized for touch. Built while a skin is on, it takes that skin's plain look, and its callback runs with that
## skin on (so whatever it rebuilds matches the region it sits in).
static func button(text: String, cb: Callable, size: int = 22, min_size := Vector2(0, 60)) -> Button:
	var b := Button.new()
	b.text = text
	b.add_theme_font_size_override("font_size", size)
	b.custom_minimum_size = min_size
	b.pressed.connect(func(): sfx("click", -8.0))
	var sk := skin
	if sk != "base":
		var boxes := _btn_boxes("normal")
		for st in boxes:
			b.add_theme_stylebox_override(st, boxes[st])
		b.add_theme_font_override("font", font("bold"))
		_btn_colors(b)
		b.pressed.connect(func():
			use(sk)
			cb.call())
	else:
		b.pressed.connect(cb)
	return b


static func tex_rect(t: Texture2D, scale: float) -> TextureRect:
	if t and t.has_meta("icon") and scale != 1.0:  # an icon: drawn from a copy made at the size it is shown at
		t = icon(str(t.get_meta("icon")), maxi(1, roundi(t.get_width() * scale)))
		scale = 1.0
	var r := TextureRect.new()
	r.texture = t
	r.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.custom_minimum_size = Vector2(t.get_width(), t.get_height()) * scale
	r.size = r.custom_minimum_size
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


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


## Full-screen backdrop that eats input underneath an overlay: a dark slate wash, so an overlay's text never sits
## straight on busy art.
static func dimmer(alpha: float = 0.72) -> ColorRect:
	var c := ColorRect.new()
	var dc: Color = pal("DIMMER")
	dc.a = alpha
	c.color = dc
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
	l.add_theme_constant_override("outline_size", maxi(int(pal("OUT_MIN")) + 1, size / 6))
	var so := maxi(2, size / 12)
	l.add_theme_constant_override("shadow_offset_x", 0)
	l.add_theme_constant_override("shadow_offset_y", so)
	l.add_theme_color_override("font_shadow_color", pal("TSHADOW"))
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
	if skin == "celebrate":
		# gold-leaf sparkle instead of embers
		g.set_color(0, Color(1, 0.95, 0.6, 0.0))
		g.add_point(0.12, Color(1, 0.95, 0.6, 1.0))
		g.add_point(0.7, Color(1, 0.8, 0.25, 0.7))
		g.set_color(g.get_point_count() - 1, Color(1, 0.8, 0.25, 0.0))
	else:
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
		# (a lambda captures by value, so the loop finds itself on the wisp: captured directly it would be a null Callable)
		var loop := func(first: bool):
			var tw: Tween = run.call(first)
			tw.finished.connect(func(): if is_instance_valid(s): (s.get_meta("drift") as Callable).call(false))
		s.set_meta("drift", loop)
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


## The title scenes (tools/gen_title_art.py: one low-poly host per age, 1280x720): the backdrop shows one, picked at
## random for each 15-minute slot of wall-clock time, so everyone sees a new one every quarter hour. Settings > Title
## background picks them ("lowpoly", the default: live in 3D where the device can, TitleLive) or the 8-bit scenes
## ("pixel": the old key art and its companions, tools/gen_key_art.py), on the same shuffle.
const TITLE_SCENES := ["stone", "bronze", "classical", "viking", "myth", "medieval", "gunpowder", "napoleonic",
	"worldwar", "future"]
const PIXEL_SCENES := ["key_art", "pyramids", "castle", "legion", "redcoats", "trenches"]
const TITLE_SLOT_S := 900.0
const TITLE_FADE_S := 6.0
## Where the faces are in each kind of still (CoverArt keeps them in shot on any screen shape).
const TITLE_FOCUS := Vector2(0.5, 0.66)
const PIXEL_FOCUS := Vector2(0.47, 0.7)


static func title_slot() -> int:
	return int(Time.get_unix_time_from_system() / TITLE_SLOT_S)


## The low-poly scene for a slot ("" when none is in the build).
static func title_scene(slot: int) -> String:
	return _shuffled(TITLE_SCENES, slot, "res://assets/gen/ui/title/%s.webp")


## The 8-bit scene for a slot (the key art when the others are missing).
static func pixel_scene(slot: int) -> String:
	var p := _shuffled(PIXEL_SCENES, slot, "res://assets/gen/ui/pixel/%s.png")
	return p if p != "" else "res://assets/gen/ui/key_art.png"


## The backdrop the setting asks for now.
static func title_backdrop(slot: int) -> String:
	var g = Engine.get_main_loop().root.get_node_or_null("Game") if Engine.get_main_loop() is SceneTree else null
	var mode := str(g.p.get("settings", {}).get("title_bg", "lowpoly")) if g else "lowpoly"
	if mode == "pixel":
		return pixel_scene(slot)
	var p := title_scene(slot)
	return p if p != "" else pixel_scene(slot)


## Slots go round in shuffled cycles (each cycle a fresh order of every scene, the first never the one the last cycle
## ended on), so a scene never follows itself and every one comes up once in each run of len(ids) slots.
static func _shuffled(ids: Array, slot: int, pat: String) -> String:
	var have: Array = []
	for id in ids:
		var path: String = "res://assets/gen/ui/key_art.png" if id == "key_art" else pat % id
		if ResourceLoader.exists(path):
			have.append(path)
	if have.is_empty():
		return ""
	var n := have.size()
	var cyc := floori(float(slot) / n)
	var order := _title_order(cyc, n)
	if n > 1 and order[0] == _title_order(cyc - 1, n)[n - 1]:
		var t: int = order[0]
		order[0] = order[1]
		order[1] = t
	return have[order[posmod(slot, n)]]


static func _title_order(cycle: int, n: int) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(cycle * 7919 + 17)
	var order := range(n)
	for i in range(n - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var t: int = order[i]
		order[i] = order[j]
		order[j] = t
	return order


static func _backdrop_art(path: String) -> CoverArt:
	var pixel := path == "" or path.ends_with(".png")
	var art := CoverArt.new(tex(path if path != "" else "res://assets/gen/ui/key_art.png"), PIXEL_FOCUS if pixel else TITLE_FOCUS)
	art.name = "Art"
	# the 8-bit scenes pixel-crisp, the low-poly ones smooth
	art.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if pixel else CanvasItem.TEXTURE_FILTER_LINEAR
	art.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	art.set_meta("scene", path)
	return art


## The title backdrop filling `parent`: this slot's scene (CoverArt), with the atmosphere on top. At each slot boundary,
## or when the setting changes (refresh_backdrops), the next scene crossfades in slowly over the last. live: the hub's,
## which brings the low-poly scene to life in 3D (TitleLive) once the menu is up, where the device can.
static func key_art_backdrop(parent: Node, dim := 0.0, live := false) -> Control:
	var c := Control.new()
	c.name = "KeyArt"
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.add_to_group("title_backdrop")
	c.set_meta("live", live)
	c.set_meta("host", parent)
	parent.add_child(c)
	var bg := ColorRect.new()
	bg.color = Color(0.04, 0.03, 0.03)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.add_child(bg)
	var art := _backdrop_art(title_backdrop(title_slot()))
	c.add_child(art)
	if dim > 0.0:
		var d := ColorRect.new()
		d.name = "Dim"
		d.color = Color(0.03, 0.02, 0.02, dim)
		d.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		d.mouse_filter = Control.MOUSE_FILTER_IGNORE
		c.add_child(d)
	# the low-poly scenes' shade behind the logo, over the still and the live scene alike (TitleLive)
	var shade := TitleLive.logo_shade()
	shade.name = "Shade"
	shade.visible = str(art.get_meta("scene")).ends_with(".webp")
	c.add_child(shade)
	atmosphere(c, 20)
	var timer := Timer.new()
	timer.name = "SceneTimer"
	timer.one_shot = true
	c.add_child(timer)
	var arm := func() -> void:
		var now := Time.get_unix_time_from_system()
		timer.start(maxf(1.0, (floorf(now / TITLE_SLOT_S) + 1.0) * TITLE_SLOT_S - now + 0.5))
	timer.timeout.connect(func() -> void:
		refresh_backdrop(c, TITLE_FADE_S)
		arm.call())
	arm.call()
	if live:  # once the menu has come in
		# (through a weak reference: a lambda that captures a node freed before it runs, a title left within the
		# second, logs an error when it is called)
		var cw: WeakRef = weakref(c)
		c.get_tree().create_timer(0.9).timeout.connect(func():
			var cc: Control = cw.get_ref()
			if cc != null:
				_live_backdrop(cc))
	return c


## Every title backdrop to the scene the setting and the slot ask for (Settings > Title background).
static func refresh_backdrops(tree: SceneTree) -> void:
	for c in tree.get_nodes_in_group("title_backdrop"):
		refresh_backdrop(c, 1.2)


static func refresh_backdrop(c: Control, fade: float) -> void:
	var cur: Control = c.get_node_or_null("Art")
	var path := title_backdrop(title_slot())
	if cur != null and path != cur.get_meta("scene"):
		var nxt := _backdrop_art(path)
		nxt.modulate.a = 0.0
		cur.name = "ArtOld"
		c.add_child(nxt)
		c.move_child(nxt, cur.get_index() + 1)
		var tw := c.create_tween()
		tw.tween_property(nxt, "modulate:a", 1.0, fade).set_trans(Tween.TRANS_SINE)
		tw.tween_callback(cur.queue_free)
	var shade: Control = c.get_node_or_null("Shade")
	if shade != null:
		shade.visible = path.ends_with(".webp")
	_live_backdrop(c)


## The live scene for the backdrop's still (a new age at a new slot; none for the pixel scenes or where it is not
## wanted). The old one stays until the new one has faded in over it.
static func _live_backdrop(c: Control) -> void:
	if not bool(c.get_meta("live", false)):
		return
	var art: Control = c.get_node_or_null("Art")
	var path: String = art.get_meta("scene") if art else ""
	var id := path.get_file().get_basename() if path.ends_with(".webp") else ""
	var old: TitleLive = c.get_node_or_null("Live")
	if old != null and old.era == id:
		return
	if old != null:
		old.name = "LiveOld"
		if id == "":
			old.fade_out()
	if id == "" or not TitleLive.wanted(id):
		return
	var lv := TitleLive.new(id, c.get_meta("host"))
	if old != null:  # the new age picks up the camera where the old one is, so the crossfade is one unbroken move
		lv.start_t = old.t
	c.add_child(lv)
	c.move_child(lv, (old if old != null else art).get_index() + 1)
	if old != null:
		lv.shown.connect(old.queue_free)
