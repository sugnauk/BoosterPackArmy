class_name Atmosphere
extends Node
## Screen-space atmosphere for the REPLACED-style look: drifting fog anchored to the world,
## rain and snow, a dark foreground foliage layer that parallaxes faster than the ground
## (depth), and a final colour grade (bloom, split-tone, vignette, grain).

var fog_rect: ColorRect
var fog_mat: ShaderMaterial
var post_rect: ColorRect
var post_mat: ShaderMaterial
var rain: CPUParticles2D
var snow: CPUParticles2D
var fg: Control
var fg_tex: Texture2D
var fg_offset := 0.0
var fg_scale := 2.0   # the foreground band's pixel scale (the 3D battlefield draws it smaller)
var fg_alpha := 0.92
var fg_on := true     # false: no foreground band (the low-poly battlefield stands real stakes in the world instead)
var weather := "clear"
var darkness := 0.0
var region := "marsh"
var enabled := true


func build(parent: Node) -> void:
	enabled = UIKit.lights_on()
	var fog_layer := CanvasLayer.new()
	fog_layer.layer = 2
	parent.add_child(fog_layer)
	fog_rect = ColorRect.new()
	fog_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	fog_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fog_mat = ShaderMaterial.new()
	fog_mat.shader = load("res://shaders/fog.gdshader")
	fog_mat.set_shader_parameter("noise_tex", UIKit.tex("res://assets/gen/fx/fog_noise.png"))
	fog_rect.material = fog_mat
	fog_layer.add_child(fog_rect)
	var wx_layer := CanvasLayer.new()
	wx_layer.layer = 3
	parent.add_child(wx_layer)
	rain = _particles(wx_layer, true)
	snow = _particles(wx_layer, false)
	fg = Control.new()
	fg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	fg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fg.draw.connect(_draw_fg)
	wx_layer.add_child(fg)
	if enabled:
		var post_layer := CanvasLayer.new()
		post_layer.layer = 4
		parent.add_child(post_layer)
		post_rect = ColorRect.new()
		post_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		post_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		post_mat = ShaderMaterial.new()
		post_mat.shader = load("res://shaders/postfx.gdshader")
		post_rect.material = post_mat
		post_layer.add_child(post_rect)
	set_region("marsh")


func _particles(parent: Node, is_rain: bool) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	var vp := Vector2(1600, 800)
	var img := Image.create(1 if is_rain else 2, 6 if is_rain else 2, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.75, 0.85, 1.0, 0.55) if is_rain else Color(1, 1, 1, 0.9))
	p.texture = ImageTexture.create_from_image(img)
	p.amount = 260 if is_rain else 160
	p.lifetime = 1.1 if is_rain else 6.0
	p.preprocess = 2.0
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(vp.x * 0.7, 10)
	p.position = Vector2(vp.x / 2.0, -20)
	p.direction = Vector2(-0.15, 1) if is_rain else Vector2(0.2, 1)
	p.spread = 3.0 if is_rain else 25.0
	p.gravity = Vector2(0, 0)
	p.initial_velocity_min = 700.0 if is_rain else 40.0
	p.initial_velocity_max = 900.0 if is_rain else 90.0
	p.scale_amount_min = 1.0
	p.scale_amount_max = 2.0 if is_rain else 2.5
	p.emitting = false
	if is_rain:
		p.rotation = -0.15
	parent.add_child(p)
	return p


func set_weather(w: String) -> void:
	weather = w
	rain.emitting = w == "rain"
	snow.emitting = w == "snow"


func set_region(fac: String) -> void:
	region = fac
	var path := "res://assets/gen/fx/fg_%s.png" % fac
	fg_tex = UIKit.tex(path) if ResourceLoader.exists(path) else null
	fg.queue_redraw()


func update(cam_pos: Vector2, zoom: float, dk: float, tint: Color, delta: float) -> void:
	darkness = dk
	var dens := 0.18 + dk * 0.12
	match weather:
		"fog": dens = 0.55
		"rain": dens = 0.28
		"snow": dens = 0.35
		"heat": dens = 0.08
		"embers": dens = 0.05  # [maps] a fire-lit night: clear air, no drifting murk over the hosts
	if region == "crown":
		dens += 0.2
	fog_mat.set_shader_parameter("cam", cam_pos)
	fog_mat.set_shader_parameter("zoom", zoom)
	fog_mat.set_shader_parameter("density", dens)
	var fc := Color(0.72, 0.78, 0.9).lerp(Color(0.12, 0.14, 0.24), dk)
	if region == "crown":
		fc = Color(0.55, 0.4, 0.65).lerp(Color(0.15, 0.08, 0.2), dk)
	fog_mat.set_shader_parameter("fog_color", fc)
	if post_mat:
		var t := Vector3(tint.r, tint.g, tint.b)
		if weather == "heat":
			t *= Vector3(1.06, 1.0, 0.88)
		post_mat.set_shader_parameter("tint", t)
		post_mat.set_shader_parameter("darkness", dk)
	var nfg := cam_pos.x * 1.35
	if absf(nfg - fg_offset) > 0.5:
		fg_offset = nfg
		fg.queue_redraw()


func _draw_fg() -> void:
	if fg_tex == null or not fg_on:
		return
	var vs := fg.get_viewport_rect().size
	var sc := fg_scale
	var w := fg_tex.get_width() * sc
	var h := fg_tex.get_height() * sc
	var start := -fmod(fg_offset, w) - w
	var x := start
	var col := Color(1, 1, 1, fg_alpha)
	while x < vs.x + w:
		fg.draw_texture_rect(fg_tex, Rect2(x, vs.y - h + 13 * sc, w, h), false, col)
		x += w
