class_name WeatherFx
extends Node3D
## Battle weather on the 3D field, HD-2D style: rain angled by the wind with splashes and puddles that catch the light,
## thunderstorms with lightning (a jagged bolt, a white frame, the sun flaring so every soldier throws a hard shadow, the
## thunder after it and a small shake), snow and blizzards, rolling fog banks, desert sandstorms, ash and embers over
## burning fields, and a few falling leaves on calm days. Chosen per battle by `pick` (the field, the era, the stage, the
## wave and the run's seed; storms on certain stages); purely visual: nothing here touches the fight.
##
## Lag friendly: every drop, flake and bank is one MultiMesh instance moved by the shader (shaders/fx_weather*.gdshader)
## from its index and the clock in a box that follows the camera, so the CPU only sets a few uniforms a frame; counts
## are capped and cut on Low effects (?lowfx), on phones and when the field's performance guard steps in. Lightning
## builds a few dozen triangles once per strike. The deck field adds it at the end of `_env()` (`attach`), and it eases
## the sun, sky, fog and ground the field just set toward the weather (it never rewrites them).

const KINDS := ["clear", "leaves", "rain", "storm", "snow", "blizzard", "fog", "sand", "ash", "embers"]
# stages with a thunderstorm whatever the land (famous storms and a few for the drama)
const STORM_STAGES := [4, 11, 19, 27, 33, 42, 50, 57, 64, 71, 78, 86, 93, 99]
const NAMES := {"clear": "Clear", "leaves": "Breeze", "rain": "Rain", "storm": "Thunderstorm", "snow": "Snow",
	"blizzard": "Blizzard", "fog": "Fog", "sand": "Sandstorm", "ash": "Ash fall", "embers": "Embers"}

var field: Node
var kind := "clear"
var low := false
var scale_n := 1.0           # particle counts (Low effects, phones, the performance guard)
var layers: Array = []       # [MultiMeshInstance3D, ShaderMaterial, full count]
var center := Vector3.ZERO
var _t := 0.0
var _next_bolt := 0.0
var _bolts: Array = []       # [node, start, flashes]
var _flash: ColorRect
var _flash_q: Array = []     # [start, peak]
var _sun_base := -1.0
var _sun_col := Color.WHITE
var _amb_base := -1.0
var _pulse := 0.0
var _rng := RandomNumberGenerator.new()
var strikes := 0             # lightning so far (tests, captures)
var lifts := false           # [conditions] a dawn fog: low, thick and dark-grey, it lifts once the fight starts
var _lift := 0.0             # how far it has lifted (0..1)
var _fog_base := Vector3.ZERO  # the air's fog (density, depth begin, depth end) before it lifts
var _bank_a: Array = []      # [material, colour] of the fog banks
var lit_y := 0.0


## Which weather a battle gets. Deterministic for a stage, wave and seed.
static func pick(stage: int, biome: String, wave: int, seed_: int) -> String:
	var r := RandomNumberGenerator.new()
	r.seed = seed_ * 131 + stage * 17 + wave * 7 + 3
	var u := r.randf()
	if STORM_STAGES.has(stage) and wave % 2 == 1:
		return "storm"
	match biome:
		"frost":
			return "blizzard" if u < 0.3 else ("snow" if u < 0.85 else "fog")
		"pine":
			return "snow" if u < 0.35 else ("fog" if u < 0.55 else ("rain" if u < 0.7 else "leaves"))
		"desert", "badlands", "mars":
			return "sand" if u < 0.55 else "clear"
		"savanna", "steppe":
			return "sand" if u < 0.2 else ("storm" if u < 0.3 else ("rain" if u < 0.4 else "leaves"))
		"wasteland", "mud":
			return "ash" if u < 0.5 else ("rain" if u < 0.75 else ("storm" if u < 0.85 else "fog"))
		"marsh", "jungle":
			return "rain" if u < 0.4 else ("storm" if u < 0.55 else ("fog" if u < 0.8 else "leaves"))
		"coast":
			return "rain" if u < 0.25 else ("storm" if u < 0.35 else ("fog" if u < 0.5 else "leaves"))
		"alien":
			return "ash" if u < 0.4 else ("storm" if u < 0.6 else "fog")
	return "rain" if u < 0.18 else ("storm" if u < 0.25 else ("fog" if u < 0.37 else ("leaves" if u < 0.85 else "clear")))


## Put this battle's weather on the deck field (replacing any from before). A demo or test can force the kind with
## Engine meta "weather" (main.gd's `&weather=`).
static func attach(f: Node) -> WeatherFx:
	if f.has_meta("weather_fx") and is_instance_valid(f.get_meta("weather_fx")):
		(f.get_meta("weather_fx") as Node).queue_free()
	var stage := int(f.call("_stage")) if f.has_method("_stage") else 1
	var run_: Variant = f.get("run")
	var wave := int(run_.wave) if run_ != null else 1
	var seed_ := int(run_.seed) if run_ != null else 1
	var k := pick(stage, str(f.get("biome")), wave, seed_)
	# [conditions] the stage's war condition sets the weather: a storm (a blizzard on snow), a dawn fog, falling ash
	var cond := str(f.call("cond_now")) if f.has_method("cond_now") else ""
	if cond in ["storm", "fog", "ash", "rain", "snow"]:
		k = "blizzard" if cond == "storm" and str(f.get("biome")) == "frost" else cond
	elif cond == "fires":
		k = "embers"  # [maps] a night lit by fires: sparks rising over the hosts, no mist banks dimming them
	if Engine.has_meta("weather"):
		k = str(Engine.get_meta("weather"))
	var w := WeatherFx.new()
	w.field = f
	w.kind = k if KINDS.has(k) else "clear"
	w.lifts = w.kind == "fog" and cond == "fog"
	f.set_meta("weather_fx", w)
	(f.get("world3d") as Node).add_child(w)
	return w


func _ready() -> void:
	_rng.seed = 909
	low = not UIKit.lights_on() if is_inside_tree() else false
	scale_n = float(Gfx.k("weather")) if is_inside_tree() else 1.0  # (by the graphics preset)
	_build()
	_mood()
	# the screen-space atmosphere keeps its grade, matched to the weather; its flat 2D fog, rain and snow give way
	var atm: Variant = field.get("atmos") if field else null
	if atm != null:
		atm.weather = {"rain": "rain", "storm": "rain", "snow": "snow", "blizzard": "snow", "fog": "fog", "sand": "heat", "embers": "embers"}.get(kind, "clear")
		atm.rain.emitting = false
		atm.snow.emitting = false
		# the battlefield's mist is 3D (the depth fog fading the far field and the weather's low banks on the ground):
		# the flat screen-space fog layer, a full-screen sheet of drifting diagonal streaks over the troops whatever the
		# weather (thickest in fog and snow), stays off on it
		if atm.fog_rect:
			atm.fog_rect.visible = false
	_next_bolt = 1.2
	var cl := CanvasLayer.new()
	cl.layer = 4
	add_child(cl)
	_flash = ColorRect.new()
	_flash.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_flash.color = Color(1, 1, 1, 0)
	_flash.visible = false
	cl.add_child(_flash)
	var snd := AbilityFx.audio()
	if snd:
		snd.call("ambient", {"rain": "loop_rain", "storm": "loop_storm", "blizzard": "loop_blizzard", "sand": "loop_sand",
			"snow": "loop_wind", "ash": "loop_fire"}.get(kind, ""))


func _exit_tree() -> void:
	var snd := AbilityFx.audio()
	if snd and is_instance_valid(snd):
		snd.call("ambient", "")


# ------------------------------------------------------------------ the layers
func _layer(style: int, n: int, soft := false, mesh: Mesh = null) -> ShaderMaterial:
	var cnt := maxi(1, int(n * scale_n)) if style != 4 else (n if not low else maxi(2, n / 2))
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	if mesh == null:
		var q := QuadMesh.new()
		q.size = Vector2.ONE
		mesh = q
	mm.mesh = mesh
	mm.instance_count = cnt
	mm.custom_aabb = AABB(Vector3(-400, -20, -400), Vector3(800, 120, 800))
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/fx_weather_soft.gdshader" if soft else "res://shaders/fx_weather.gdshader")
	mat.set_shader_parameter("style", style)
	if style == 2:
		mat.set_shader_parameter("atlas", load("res://assets/gen/fx/abil_atlas.png"))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = mm.custom_aabb
	add_child(mi)
	layers.append([mi, mat, cnt])
	return mat


func _apply(m: ShaderMaterial, P: Dictionary) -> void:
	for k in P:
		m.set_shader_parameter(k, P[k])


func _build() -> void:
	var wind := Vector3(_rng.randf_range(-3.5, -1.5), 0.0, _rng.randf_range(-0.8, 0.8))
	match kind:
		"rain", "storm":
			var heavy := kind == "storm"
			# thin, faint, alpha-blended streaks (dithered ones read as blocky columns)
			_apply(_layer(0, 2000 if heavy else 1300, true), {"vel": Vector3(wind.x * (2.2 if heavy else 1.3), -24.0, wind.z), "size": Vector2(0.04, 0.6 if heavy else 0.5),
				"col": Color(0.78, 0.85, 1.0, 0.4 if heavy else 0.34), "box": Vector3(64, 20, 56)})
			_apply(_layer(5, 260 if heavy else 170), {"size": Vector2(0.2, 0.7), "col": Color(0.82, 0.88, 1.0, 0.75), "period": 0.55, "box": Vector3(56, 1, 48)})
			_apply(_layer(4, 10 if heavy else 6, true), {"vel": Vector3(wind.x * 0.5, 0.0, wind.z * 0.3), "size": Vector2(18, 30), "col": Color(0.55, 0.6, 0.68, 0.2 if heavy else 0.13),
				"box": Vector3(90, 4, 80), "vel_jitter": Vector3(0.3, 0, 0.3)})
			_puddles(26 if heavy else 18)
		"snow", "blizzard":
			var bz := kind == "blizzard"
			# (sparse and grey-blue, falling: weather, not bright specks on the field; the dark battle theme)
			_apply(_layer(1, 1100 if bz else 520), {"vel": Vector3(wind.x * (3.0 if bz else 0.4), -1.6 if bz else -1.1, wind.z), "size": Vector2(0.1, 0.18),
				"col": Color(0.7, 0.74, 0.8, 0.7), "sway": 0.25 if bz else 0.6, "box": Vector3(64, 18, 56), "vel_jitter": Vector3(0.4, 0.3, 0.4)})
			if bz:
				_apply(_layer(0, 500, true), {"vel": Vector3(wind.x * 5.0, -1.5, wind.z), "size": Vector2(0.05, 0.45), "col": Color(0.72, 0.76, 0.82, 0.3), "box": Vector3(60, 14, 50)})
			_apply(_layer(4, 9 if bz else 5, true), {"vel": Vector3(wind.x * (1.2 if bz else 0.3), 0.0, 0.0), "size": Vector2(18, 32), "col": Color(0.92, 0.94, 0.98, 0.45 if bz else 0.2),
				"box": Vector3(90, 4, 80)})
		"fog":
			# low, wide, faint banks lying on the ground out between the armies and beyond (the shader thins any between
			# the lens and the troops and caps how much of the screen one covers); the depth fog fades the far field
			# (a dawn fog: a few more, grey-blue and a little thicker; they thin away as it lifts)
			var bc := Color(0.6, 0.63, 0.67, 0.26) if lifts else Color(0.82, 0.85, 0.88, 0.16)
			var bm := _layer(4, 14 if lifts else 10, true)
			_apply(bm, {"vel": Vector3(wind.x * 0.35, 0.0, wind.z * 0.2), "size": Vector2(22, 38), "bank_h": 0.22, "col": bc,
				"box": Vector3(110, 2, 100), "vel_jitter": Vector3(0.4, 0, 0.4)})
			_bank_a = [bm, bc]
		"sand":
			# wind-blown sand: thin, short, faint streaks tinted to the haze (alpha-blended, not dithered) and a light
			# haze, so the armies stay readable (no floating motes: they read as specks)
			_apply(_layer(0, 280, true), {"vel": Vector3(wind.x * 6.0 - 6.0, -0.6, wind.z * 2.0), "size": Vector2(0.05, 0.36),
				"col": Color(0.45, 0.37, 0.28, 0.22), "box": Vector3(64, 8, 56), "vel_jitter": Vector3(0.4, 0.5, 0.4)})
			_apply(_layer(4, 6, true), {"vel": Vector3(wind.x * 2.0 - 3.0, 0.0, 0.0), "size": Vector2(20, 34), "col": Color(0.86, 0.74, 0.54, 0.22), "box": Vector3(100, 5, 80)})
		"ash":
			_apply(_layer(1, 380), {"vel": Vector3(wind.x * 0.4, -0.7, wind.z * 0.3), "size": Vector2(0.1, 0.16), "col": Color(0.24, 0.22, 0.21, 0.8), "sway": 0.5, "box": Vector3(60, 16, 54)})
			_apply(_layer(3, 70), {"vel": Vector3(wind.x * 0.6, 0.9, wind.z * 0.3), "size": Vector2(0.07, 0.12), "col": Color(1.4, 0.5, 0.15, 0.9), "sway": 0.4, "box": Vector3(56, 10, 50)})
			_apply(_layer(4, 7, true), {"vel": Vector3(wind.x * 0.4, 0.0, 0.0), "size": Vector2(20, 32), "col": Color(0.4, 0.33, 0.3, 0.3), "box": Vector3(90, 5, 80)})
		"embers":
			# [maps] the fire-lit night (as on the title scenes): the field fire's own faceted sparks (FireFX) drifting
			# up over the field, tumbling and cooling from white-hot to dark red as they climb, and a few bigger cinders;
			# clear air. (8 triangles a spark; thinned like every layer on Low and by the performance guard)
			var sp := FireFX.spark_mesh()
			_apply(_layer(6, 160, false, sp), {"vel": Vector3(wind.x * 0.3, 1.1, wind.z * 0.3), "size": Vector2(0.1, 0.16), "col": Color(1.3, 1.3, 1.3, 0.95),
				"sway": 0.5, "box": Vector3(48, 8, 44)})
			_apply(_layer(6, 40, false, sp), {"vel": Vector3(wind.x * 0.5, 0.7, wind.z * 0.3), "size": Vector2(0.22, 0.34), "col": Color(1.1, 1.1, 1.1, 0.9),
				"sway": 0.8, "box": Vector3(44, 7, 40)})
		"leaves":
			# (dark, few leaves and no pollen motes: those bright specks went against the dark battle theme)
			_apply(_layer(2, 50), {"vel": Vector3(wind.x * 0.9, -0.6, wind.z * 0.5), "size": Vector2(0.28, 0.42), "col": Color(0.36, 0.33, 0.27, 1), "sway": 0.9, "box": Vector3(56, 10, 50)})


## Puddles: flat dark mirrors in the low ground that catch the sun (rain and storms; not on Low effects).
func _puddles(n: int) -> void:
	if low or field == null:
		return
	var pr: Rect2 = field.get("play_rect")
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	var pm := PlaneMesh.new()
	pm.size = Vector2.ONE
	mm.mesh = pm
	mm.instance_count = n
	for k in n:
		var p := Vector3(_rng.randf_range(pr.position.x, pr.end.x), 0.0, _rng.randf_range(pr.position.y, pr.end.y))
		p.y = AbilityFx.gy(p.x, p.z) + 0.03
		var s := _rng.randf_range(0.8, 2.4)
		mm.set_instance_transform(k, Transform3D(Basis().rotated(Vector3.UP, _rng.randf() * TAU).scaled(Vector3(s, 1.0, s * _rng.randf_range(0.45, 0.8))), p))
	# a soft round sheen (radial fade), not a hard-edged dark tile
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 0.7))
	g.set_color(1, Color(1, 1, 1, 0.0))
	g.add_point(0.55, Color(1, 1, 1, 0.5))
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5)
	gt.fill_to = Vector2(0.5, 0.0)
	gt.width = 32
	gt.height = 32
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.2, 0.24, 0.3)
	mat.albedo_texture = gt
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 0.08
	mat.metallic_specular = 1.0
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


## The light and air of the weather: eases what the field's `_env()` just set (sun, sky, fog, ground).
func _mood() -> void:
	if field == null:
		return
	var sun: DirectionalLight3D = field.get("sun")
	var envn: WorldEnvironment = field.get("env")
	var E: Environment = envn.environment if envn else null
	var gm: MeshInstance3D = field.get("ground_mesh")
	# [sun energy, sun tint, fog begin, fog end, fog colour (lerp), ambient, clouds, ground wet, exposure]
	var M := {
		"rain": [0.62, Color(0.85, 0.9, 1.0), 28.0, 200.0, Color(0.58, 0.62, 0.7), 0.9, 0.95, 0.78, 0.86],
		"storm": [0.42, Color(0.78, 0.84, 1.0), 28.0, 190.0, Color(0.36, 0.4, 0.48), 0.6, 1.0, 0.7, 0.72],
		"snow": [0.85, Color(0.92, 0.95, 1.0), 26.0, 170.0, Color(0.82, 0.85, 0.9), 1.1, 0.85, 1.0, 1.0],
		"blizzard": [0.6, Color(0.9, 0.94, 1.0), 9.0, 80.0, Color(0.88, 0.9, 0.94), 1.15, 1.0, 1.0, 0.95],
		"fog": [0.75, Color(0.95, 0.96, 1.0), 14.0, 120.0, Color(0.78, 0.8, 0.83), 1.05, 0.8, 0.92, 0.95],
		"sand": [0.88, Color(1.0, 0.91, 0.78), 22.0, 160.0, Color(0.82, 0.72, 0.56), 1.0, 0.4, 1.0, 1.0],  # a light haze: armies stay readable
		"ash": [0.6, Color(1.0, 0.72, 0.55), 18.0, 130.0, Color(0.42, 0.34, 0.3), 0.85, 0.9, 0.92, 0.85],
		"leaves": [1.04, Color(1.0, 0.97, 0.88), -1.0, -1.0, Color(), 1.0, 0.45, 1.0, 1.02],
	}
	if lifts:
		# (the depth fog starts past the armies and fades the far field: the hosts stay readable in it)
		M["fog"] = [0.68, Color(0.84, 0.86, 0.92), 16.0, 95.0, Color(0.5, 0.53, 0.58), 0.92, 0.9, 0.9, 0.9]
	if not M.has(kind):
		return
	var m: Array = M[kind]
	if sun:
		sun.light_energy *= float(m[0])
		sun.light_color = sun.light_color * (m[1] as Color)
	if E:
		if float(m[2]) > 0.0:
			# (the table's distances are for the old, smaller world: the field is WorldScale.U / 8 bigger now)
			E.fog_depth_begin = float(m[2]) * WorldScale.U / 8.0
			E.fog_depth_end = float(m[3]) * WorldScale.U / 8.0
			var fl := 0.5 if kind == "sand" else 0.7  # how far the air takes the weather's colour
			# depth fog's full strength: the haze stays a haze, not a wall, and the armies stay readable
			E.fog_density *= float({"sand": 0.7, "storm": 0.6, "rain": 0.6, "fog": 0.65}.get(kind, 1.0))
			E.fog_light_color = E.fog_light_color.lerp(m[4], fl)
			E.background_color = E.background_color.lerp(m[4], fl * 0.7)
		E.ambient_light_energy *= float(m[5])
		E.tonemap_exposure *= float(m[8])
		if E.sky and E.sky.sky_material is ShaderMaterial:
			var sm := E.sky.sky_material as ShaderMaterial
			sm.set_shader_parameter("clouds", float(m[6]))
			if float(m[2]) > 0.0:
				for p in ["top", "horizon", "cloud_col"]:
					var c: Variant = sm.get_shader_parameter(p)
					if c is Color:
						sm.set_shader_parameter(p, (c as Color).lerp(m[4], 0.7 if kind == "storm" else (0.4 if kind == "sand" else 0.55)))
	if gm and gm.material_override is ShaderMaterial and float(m[7]) < 1.0:
		var gmat := gm.material_override as ShaderMaterial
		var tint: Variant = gmat.get_shader_parameter("terrain_tint")
		if tint is Color:
			var w := float(m[7])
			gmat.set_shader_parameter("terrain_tint", (tint as Color) * Color(w, w, w * 1.04))  # wet ground: darker, a touch cooler
	if sun:
		_sun_base = sun.light_energy
		_sun_col = sun.light_color
	if E:
		_amb_base = E.ambient_light_energy
		_fog_base = Vector3(E.fog_density, E.fog_depth_begin, E.fog_depth_end)


# ------------------------------------------------------------------ every frame: a few uniforms, and the storm
func _process(dt: float) -> void:
	_t += dt
	if field:
		var cam: Variant = field.get("cam")
		if cam != null:
			var tg: Vector3 = cam.target
			center = Vector3(tg.x, AbilityFx.gy(tg.x, tg.z), tg.z)  # the weather box stands on the terrain under the view
		if float(field.get("render_scale")) < float(Gfx.k("render")) and scale_n > 0.5:
			# the performance guard stepped in: thin every layer
			scale_n = 0.5
			for L in layers:
				(L[0] as MultiMeshInstance3D).multimesh.visible_instance_count = int(int(L[2]) * 0.5)
	for L in layers:
		(L[1] as ShaderMaterial).set_shader_parameter("center", center)
		(L[1] as ShaderMaterial).set_shader_parameter("y0", center.y)
	if kind == "storm":
		_storm(dt)
	if lifts and _lift < 1.0 and field and str(field.get("state")) == "battle":
		_lift_fog(dt)


## [conditions] The dawn fog lifts over the first seconds of the fight: the banks thin away, the air clears.
func _lift_fog(dt: float) -> void:
	_lift = minf(1.0, _lift + dt / 7.0)
	var k := smoothstep(0.0, 1.0, _lift)
	if not _bank_a.is_empty():
		var c: Color = _bank_a[1]
		(_bank_a[0] as ShaderMaterial).set_shader_parameter("col", Color(c, c.a * (1.0 - k * 0.85)))
	var envn: WorldEnvironment = field.get("env")
	if envn and envn.environment and _fog_base != Vector3.ZERO:
		var E := envn.environment
		E.fog_density = lerpf(_fog_base.x, _fog_base.x * 0.4, k)
		E.fog_depth_end = lerpf(_fog_base.z, _fog_base.z * 2.5, k)


func _storm(dt: float) -> void:
	_next_bolt -= dt
	if _next_bolt <= 0.0:
		_next_bolt = _rng.randf_range(3.5, 9.0)
		strike(_rng.randf() < 0.25)
	# the bolts flicker in steps: on, off, on, then gone
	var k := 0
	while k < _bolts.size():
		var B: Array = _bolts[k]
		var e := _t - float(B[1])
		var node: Node3D = B[0]
		node.visible = (e < 0.07) or (e > 0.12 and e < 0.2) or (e > 0.26 and e < 0.3 and bool(B[2]))
		if e > 0.4:
			node.queue_free()
			_bolts.remove_at(k)
		else:
			k += 1
	# the flash: the sun flares (hard shadows from every soldier) and the sky whitens for a frame or two
	var f := 0.0
	var j := 0
	while j < _flash_q.size():
		var Q: Array = _flash_q[j]
		var e2 := _t - float(Q[0])
		if e2 > 0.45:
			_flash_q.remove_at(j)
			continue
		j += 1
		if e2 >= 0.0:
			var a := 1.0 if e2 < 0.05 else (0.0 if e2 < 0.11 else (0.6 if e2 < 0.18 else maxf(0.0, 0.35 - (e2 - 0.18))))
			f = maxf(f, a * float(Q[1]))
	_pulse = f
	_flash.visible = f > 0.02
	_flash.color = Color(0.92, 0.95, 1.0, floor(f * 0.55 * 16.0) / 16.0)
	if field:
		var sun: DirectionalLight3D = field.get("sun")
		if sun and _sun_base >= 0.0:
			sun.light_energy = _sun_base + f * 2.6
			sun.light_color = _sun_col.lerp(Color(0.85, 0.9, 1.0), f)
		var envn: WorldEnvironment = field.get("env")
		if envn and _amb_base >= 0.0:
			envn.environment.ambient_light_energy = _amb_base + f * 0.9


## A lightning strike: far off over the hills, or (near) on the field's edge. Purely visual.
func strike(near: bool) -> void:
	if field == null:
		return
	strikes += 1
	var pr: Rect2 = field.get("play_rect")
	var c := pr.get_center()
	var at: Vector3
	if near:
		# on the field's edge: a flank or behind the enemy's lines
		var side := _rng.randi() % 3
		match side:
			0:
				at = Vector3(pr.position.x - 2.0, 0.0, _rng.randf_range(pr.position.y, pr.end.y))
			1:
				at = Vector3(pr.end.x + 2.0, 0.0, _rng.randf_range(pr.position.y, pr.end.y))
			_:
				at = Vector3(_rng.randf_range(pr.position.x, pr.end.x), 0.0, pr.position.y - 3.0)
	else:
		var a := _rng.randf_range(-PI * 0.85, -PI * 0.15)
		at = Vector3(c.x, 0.0, c.y) + Vector3(cos(a), 0.0, sin(a)) * _rng.randf_range(70.0, 140.0)
	at.y = AbilityFx.gy(at.x, at.z)
	var top := at + Vector3(_rng.randf_range(-6, 6), 46.0 if not near else 30.0, _rng.randf_range(-4, 4))
	var bolt := _bolt_mesh(top, at, 0.22 if near else 0.6)
	add_child(bolt)
	_bolts.append([bolt, _t, _rng.randf() < 0.6])
	_flash_q.append([_t, 1.0 if near else 0.55])
	var dist := Vector3(c.x, 0, c.y).distance_to(at)
	var snd := AbilityFx.audio()
	var delay := 0.15 + dist * 0.018
	var nm := "wx_thunder_near" if near else "wx_thunder_far"
	get_tree().create_timer(delay).timeout.connect(func():
		if snd and is_instance_valid(snd):
			snd.call("sfx", nm, -1.0 if near else -4.0, 0.08)
		if near and is_instance_valid(field):
			field.set("shake", maxf(float(field.get("shake")), 3.0)))
	if near and not low:
		# where it hits: a glow on the ground and a scorch that stays
		var L := OmniLight3D.new()
		L.light_color = Color(0.75, 0.82, 1.0)
		L.light_energy = 8.0
		L.omni_range = 14.0
		L.position = at + Vector3(0, 2, 0)
		add_child(L)
		var tw := create_tween()
		tw.tween_property(L, "light_energy", 0.0, 0.35).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)
		tw.tween_callback(L.queue_free)
		var fx: Variant = field.get_meta("abil_fx") if field.has_meta("abil_fx") else null
		if fx != null and is_instance_valid(fx):
			(fx as AbilityFx).sparks(0.0, at + Vector3(0, 0.3, 0), 10, Color(1.6, 1.9, 2.8), 4.0, 3.0)
			(fx as AbilityFx).mark(0.0, at, AbilityFx.F_SCORCH, 2.2, 20.0, Color(1, 1, 1, 0.9))


## A jagged bolt from the clouds to the ground (with a branch or two): flat ribbons facing the camera's side, white-hot
## and glowing, as real geometry in the scene.
func _bolt_mesh(top: Vector3, at: Vector3, w: float) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var pts := _jag(top, at, 14, 2.6)
	_ribbon(st, pts, w)
	for b in 2:
		var from: Vector3 = pts[_rng.randi_range(3, 8)]
		var to := from + Vector3(_rng.randf_range(-8, 8), -_rng.randf_range(6, 14), _rng.randf_range(-4, 4))
		_ribbon(st, _jag(from, to, 6, 1.4), w * 0.55)
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(0.9, 0.94, 1.0)
	mat.emission_enabled = true
	mat.emission = Color(0.7, 0.8, 1.0)
	mat.emission_energy_multiplier = 4.0
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


func _jag(a: Vector3, b: Vector3, n: int, amp: float) -> Array:
	var out: Array = [a]
	for k in range(1, n):
		var u := float(k) / n
		out.append(a.lerp(b, u) + Vector3(_rng.randf_range(-amp, amp), _rng.randf_range(-amp, amp) * 0.3, _rng.randf_range(-amp, amp) * 0.5))
	out.append(b)
	return out


func _ribbon(st: SurfaceTool, pts: Array, w: float) -> void:
	for k in pts.size() - 1:
		var a: Vector3 = pts[k]
		var b: Vector3 = pts[k + 1]
		var side := Vector3(w, 0, 0)
		var side2 := Vector3(0, 0, w)
		for s in [side, side2]:
			st.add_vertex(a - s)
			st.add_vertex(a + s)
			st.add_vertex(b + s)
			st.add_vertex(a - s)
			st.add_vertex(b + s)
			st.add_vertex(b - s)
