class_name GlobeView
extends Control
## The conquest globe: a 3D pixel Earth floating in space, with the campaign's 100 territories where their armies stood.
## Drag to turn it, scroll or pinch to zoom, click a territory to see who holds it. The current age's territories fly
## gold flags (a boss's is a red banner); the ones you took fly your blue; the ages ahead are grey dots. March on an
## open territory and your army's shield travels there along an arc (DeckRun.travel picks the next wave).
## Art from tools/gen_globe.py; places from data/deck/globe.json.

signal chosen(stage: int)
signal closed

const SHRINK := 3            # the 3D renders at a third of the screen's resolution, scaled up: chunky pixels
const DIST := 4.2
const FOV := 32.0

var run: DeckRun
var db: DataDB
var G: Dictionary = {}
var choose := false          # opened after a victory: pick where to march next

var vpc: SubViewportContainer
var vp: SubViewport
var cam: Camera3D
var holder: Node3D           # floats
var pivot: Node3D            # turns
var markers := {}            # stage -> Sprite3D
var token: Sprite3D
var trail: MeshInstance3D
var trail_mesh: ImmediateMesh
var yaw := 0.0
var pitch := 0.35
var yaw_v := 0.0
var goal := Vector2(INF, INF)  # (pitch, yaw) to glide to
var zoom := DIST
var dragging := false
var drag_moved := 0.0
var sel := -1
var hover := -1
var t := 0.0
var travel_t := -1.0
var travel_to := -1
var panel: PanelContainer
var info: VBoxContainer
var tip: Label
var states := {}             # stage -> won / open / passed / ahead (worked out once when painted)


func setup(run_: DeckRun, db_: DataDB, choose_ := false) -> GlobeView:
	run = run_
	db = db_
	choose = choose_
	var f := FileAccess.open("res://data/deck/globe.json", FileAccess.READ)
	if f:
		G = JSON.parse_string(f.get_as_text())
	return self


static func to3(lat: float, lon: float) -> Vector3:
	var la := deg_to_rad(lat)
	var lo := deg_to_rad(lon)
	return Vector3(cos(la) * sin(lo), sin(la), cos(la) * cos(lo))


func place(w: int) -> Dictionary:
	return (G.get("stages", {}) as Dictionary).get(str(w), {"place": "Stage %d" % w, "lat": 0.0, "lon": 0.0})


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var bg := ColorRect.new()
	bg.color = Color(0.02, 0.02, 0.06)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	vpc = SubViewportContainer.new()
	vpc.stretch = true
	vpc.stretch_shrink = SHRINK
	vpc.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	vpc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vpc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(vpc)
	vp = SubViewport.new()
	vp.own_world_3d = true
	vp.transparent_bg = false
	vpc.add_child(vp)
	_build_world()
	_build_ui()
	var start := run.at_stage if run.at_stage > 0 else run.wave
	var P := place(start)
	pitch = clampf(float(P["lat"]) * PI / 180.0, -1.1, 1.1)
	yaw = -float(P["lon"]) * PI / 180.0
	_select(run.wave if run.open_stages().has(run.wave) else -1, false)
	resized.connect(_fit_pixels)
	_fit_pixels()


# ------------------------------------------------------------------ the world
func _build_world() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.02, 0.02, 0.06)
	we.environment = env
	vp.add_child(we)
	cam = Camera3D.new()
	cam.fov = FOV
	cam.position = Vector3(0, 0, DIST)
	vp.add_child(cam)
	# the stars, far behind
	var st := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(24, 12)
	st.mesh = q
	st.position = Vector3(0, 0, -9)
	var sm := StandardMaterial3D.new()
	sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sm.albedo_texture = UIKit.tex("res://assets/gen/globe/stars.png")
	sm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	st.material_override = sm
	vp.add_child(st)
	holder = Node3D.new()
	vp.add_child(holder)
	pivot = Node3D.new()
	holder.add_child(pivot)
	var sh: Shader = load("res://shaders/globe.gdshader")
	pivot.add_child(_sphere(1.0, sh, {"map_tex": UIKit.tex("res://assets/gen/globe/earth.png")}))
	pivot.add_child(_sphere(1.018, sh, {"map_tex": UIKit.tex("res://assets/gen/globe/clouds.png"), "clouds": true, "spin": 0.004}))
	holder.add_child(_sphere(1.09, load("res://shaders/globe_atmo.gdshader"), {}))
	for k in (G.get("stages", {}) as Dictionary):
		var w := int(k)
		var s := Sprite3D.new()
		s.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		s.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		s.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
		s.shaded = false
		s.position = to3(float(G["stages"][k]["lat"]), float(G["stages"][k]["lon"])) * 1.012
		pivot.add_child(s)
		markers[w] = s
	token = Sprite3D.new()
	token.texture = UIKit.tex("res://assets/gen/globe/army.png")
	token.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	token.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	token.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	token.shaded = false
	token.no_depth_test = false
	pivot.add_child(token)
	trail_mesh = ImmediateMesh.new()
	trail = MeshInstance3D.new()
	trail.mesh = trail_mesh
	var tm := StandardMaterial3D.new()
	tm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	tm.vertex_color_use_as_albedo = true
	trail.material_override = tm
	pivot.add_child(trail)
	_paint_markers()
	_place_token(run.at_stage if run.at_stage > 0 else 1)


func _sphere(r: float, sh: Shader, params: Dictionary) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var m := SphereMesh.new()
	m.radius = r
	m.height = r * 2.0
	m.radial_segments = 96
	m.rings = 48
	mi.mesh = m
	var mat := ShaderMaterial.new()
	mat.shader = sh
	for p in params:
		mat.set_shader_parameter(p, params[p])
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


## What a territory is to you now: won, open (march on it), passed (an age left behind) or ahead (a later age).
func state_of(w: int) -> String:
	if states.has(w):
		return states[w]
	if run.conquered.has(w):
		return "won"
	if run.open_stages().has(w):
		return "open"
	if run.passed_by(w):
		return "passed"
	return "ahead"


func _paint_markers() -> void:
	states.clear()
	for w in markers:
		states[w] = state_of(w)
	for w in markers:
		var s: Sprite3D = markers[w]
		var boss := run.is_boss_wave(w)
		var st := state_of(w)
		var n := "dot_locked"
		match st:
			"won":
				n = "flag_boss_won" if boss else "flag_won"
			"open":
				n = "flag_boss" if boss else "flag_open"
			"passed":
				n = "dot_passed"
		s.texture = UIKit.tex("res://assets/gen/globe/%s.png" % n)
		s.modulate = Color(1, 0.55, 0.55) if st == "ahead" and boss else Color.WHITE
		# flags stand on their pole's foot; dots sit on the spot
		var sz := s.texture.get_size()
		s.offset = Vector2(sz.x / 2.0, sz.y / 2.0) if n.begins_with("flag") else Vector2.ZERO
		s.set_meta("flag", n.begins_with("flag"))


func _place_token(w: int) -> void:
	var P := place(w)
	token.position = to3(float(P["lat"]), float(P["lon"])) * 1.03
	token.offset = Vector2(0, 6)


## Size sprite pixels to match the render's pixels, whatever the window and zoom.
func _fit_pixels() -> void:
	var h := maxf(120.0, size.y / SHRINK)
	var ps := 2.0 * zoom * tan(deg_to_rad(FOV) / 2.0) / h * 0.9
	for w in markers:
		(markers[w] as Sprite3D).pixel_size = ps
	token.pixel_size = ps


# ------------------------------------------------------------------ UI
func _build_ui() -> void:
	var top := VBoxContainer.new()
	top.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	top.offset_top = 10
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(top)
	var a := run.current_age()
	var ages: Array = G.get("ages", [])
	var roman := ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"]
	var title := "THE WORLD CONQUERED" if a > ages.size() else "AGE %s · %s" % [roman[a - 1], str(ages[a - 1]).to_upper()]
	top.add_child(UIKit.label(title, 26, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	var sub := "Territories taken: %d of 100" % run.conquered.size()
	if a <= ages.size():
		var bt := 0
		var bw := 0
		for w in run.age_stages(a):
			if run.is_boss_wave(w):
				bt += 1
				if run.conquered.has(w):
					bw += 1
		sub += "   ·   Bosses of this age beaten: %d of %d (beat them all to reach the next age)" % [bw, bt]
	top.add_child(UIKit.label(sub, 15, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))
	var hint := "Choose where your army marches next." if choose else "Drag to turn the world, scroll to zoom, click a territory."
	top.add_child(UIKit.label(hint, 13, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	panel = PanelContainer.new()
	panel.add_theme_stylebox_override("panel", UIKit.sbt("inset_dark", 3, Vector4(14, 12, 14, 12)))
	panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
	panel.custom_minimum_size = Vector2(340, 0)
	panel.offset_left = -360
	panel.offset_right = -16
	panel.grow_vertical = Control.GROW_DIRECTION_BOTH
	add_child(panel)
	info = VBoxContainer.new()
	info.add_theme_constant_override("separation", 6)
	panel.add_child(info)
	var foot := HBoxContainer.new()
	foot.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	foot.offset_left = 16
	foot.offset_top = -64
	foot.offset_bottom = -14
	foot.grow_vertical = Control.GROW_DIRECTION_BEGIN
	add_child(foot)
	var back := UIKit.button("Keep this march" if choose else "Back to camp", func(): closed.emit(), 18, Vector2(220, 48))
	back.name = "GlobeBack"
	foot.add_child(back)
	var leg := UIKit.label("  Gold flag: open   Red banner: boss   Blue: yours   Grey: ages ahead", 13, UIKit.DIM)
	foot.add_child(leg)
	tip = UIKit.label("", 14, UIKit.INK)
	tip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tip.visible = false
	add_child(tip)


func _select(w: int, glide := true) -> void:
	sel = w
	for c in info.get_children():
		info.remove_child(c)
		c.queue_free()
	_draw_trail()
	if w < 1:
		panel.visible = false
		return
	panel.visible = true
	var P := place(w)
	if glide:
		goal = Vector2(clampf(deg_to_rad(float(P["lat"])), -1.1, 1.1), -deg_to_rad(float(P["lon"])))
	var SK := run.skin(w)
	var army := str(SK.get("army", db.deck_f.get(run.wave_def(w)["army"], {}).get("name", "")))
	var st := state_of(w)
	info.add_child(UIKit.label(str(P["place"]).to_upper(), 24, UIKit.GOLD))
	info.add_child(UIKit.label("Stage %d · %s" % [w, army], 15, UIKit.INK))
	if run.is_boss_wave(w):
		info.add_child(UIKit.label("BOSS: %s" % run.boss_name(w), 17, Color(1, 0.55, 0.45)))
	var W := run.wave_def(w)
	info.add_child(UIKit.label("About %d enemy troops · %s" % [int(W["troops"]), str(W["rarity"]).capitalize()], 14, UIKit.DIM))
	var stl: String = {"won": "Conquered. Your banner flies here.", "open": "Open: you can march on it now.",
		"passed": "Passed by: its age is over.", "ahead": "A later age: beat this age's bosses first."}[st]
	var sl := UIKit.label(stl, 14, UIKit.GREEN if st in ["won", "open"] else UIKit.DIM)
	sl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.add_child(sl)
	if st == "open":
		if w == run.wave:
			info.add_child(UIKit.label("Your army is already marching here.", 14, UIKit.GOLD))
		var mb := UIKit.style(UIKit.button("MARCH ON %s" % str(P["place"]).to_upper(), func(): _march(w), 18, Vector2(300, 52)), "primary")
		mb.name = "March"
		mb.clip_text = true
		info.add_child(mb)


## The route from where the army stands to the selected territory: a dotted arc lifted off the surface.
func _draw_trail() -> void:
	trail_mesh.clear_surfaces()
	if sel < 1 or state_of(sel) != "open":
		return
	var A := place(run.at_stage if run.at_stage > 0 else 1)
	var B := place(sel)
	var a := to3(float(A["lat"]), float(A["lon"]))
	var b := to3(float(B["lat"]), float(B["lon"]))
	if a.distance_to(b) < 0.001:
		return
	trail_mesh.surface_begin(Mesh.PRIMITIVE_LINES)
	var n := 40
	for k in n:
		if k % 2 == 1:
			continue
		for e in [k, k + 1]:
			var f := float(e) / n
			trail_mesh.surface_set_color(Color(1.0, 0.85, 0.3))
			trail_mesh.surface_add_vertex(_arc(a, b, f))
	trail_mesh.surface_end()


func _arc(a: Vector3, b: Vector3, f: float) -> Vector3:
	return a.slerp(b, f).normalized() * (1.02 + 0.12 * sin(PI * f) * clampf(a.distance_to(b), 0.2, 1.0))


func _march(w: int) -> void:
	if travel_t >= 0.0:
		return
	travel_to = w
	travel_t = 0.0
	Sound.sfx("click")


# ------------------------------------------------------------------ input
func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		var mb := e as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			if mb.pressed:
				dragging = true
				drag_moved = 0.0
			else:
				dragging = false
				if drag_moved < 6.0:
					var w := _pick(mb.position)
					if w > 0:
						Sound.sfx("click")
					_select(w)
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_UP:
			_zoom(0.9)
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_zoom(1.1)
	elif e is InputEventMouseMotion:
		var mm := e as InputEventMouseMotion
		if dragging:
			var k := 0.006 * zoom / DIST
			yaw += mm.relative.x * k
			pitch = clampf(pitch + mm.relative.y * k, -1.3, 1.3)
			yaw_v = mm.relative.x * k * 60.0
			drag_moved += mm.relative.length()
			goal = Vector2(INF, INF)
		else:
			hover = _pick(mm.position)
			tip.visible = hover > 0
			if hover > 0:
				var nm := str(place(hover)["place"])
				if run.is_boss_wave(hover):
					nm += " · " + run.boss_name(hover)
				tip.text = nm
				tip.position = mm.position + Vector2(16, -8)
	elif e is InputEventMagnifyGesture:
		_zoom(1.0 / (e as InputEventMagnifyGesture).factor)


func _zoom(f: float) -> void:
	zoom = clampf(zoom * f, 2.3, 5.5)
	_fit_pixels()


## The territory under a screen point: the nearest marker facing the camera, within a few pixels.
func _pick(p: Vector2) -> int:
	var best := -1
	var bd := 22.0
	var cp := cam.global_position
	for w in markers:
		var s: Sprite3D = markers[w]
		var gp := s.global_position
		if gp.dot(cp - gp) <= 0.0:
			continue  # round the back of the world
		var sp := cam.unproject_position(gp) * SHRINK
		if s.get_meta("flag", false):
			sp += Vector2(s.texture.get_width() * 0.5, -s.texture.get_height() * 0.5) * SHRINK * 0.9
		var d := sp.distance_to(p)
		if d < bd:
			bd = d
			best = w
	return best


# ------------------------------------------------------------------ motion
func _process(dt: float) -> void:
	t += dt
	# floating in space: a slow bob and sway
	holder.position.y = sin(t * 0.9) * 0.05
	holder.rotation.z = sin(t * 0.45) * 0.04
	cam.position.z = lerpf(cam.position.z, zoom, minf(1.0, dt * 6.0))
	# with the territory panel open the world slides left, clear of it
	var off := 0.0
	if panel.visible and size.x > 0.0:
		off = 2.0 * zoom * tan(deg_to_rad(FOV) / 2.0) * (size.x / maxf(1.0, size.y)) * (190.0 / size.x)
	cam.h_offset = lerpf(cam.h_offset, off, minf(1.0, dt * 4.0))
	if goal.x != INF:
		pitch = lerp_angle(pitch, goal.x, minf(1.0, dt * 3.0))
		yaw = lerp_angle(yaw, goal.y, minf(1.0, dt * 3.0))
		if absf(angle_difference(yaw, goal.y)) < 0.002 and absf(pitch - goal.x) < 0.002:
			goal = Vector2(INF, INF)
	elif not dragging:
		yaw += yaw_v * dt
		yaw_v *= pow(0.05, dt)
		if sel < 1 and absf(yaw_v) < 0.05:
			yaw += 0.06 * dt  # idle: the world turns slowly
	pivot.basis = Basis(Vector3.RIGHT, pitch) * Basis(Vector3.UP, yaw)
	# open territories pulse
	var pulse := 1.0 + 0.12 * sin(t * 4.0)
	for w in markers:
		var s: Sprite3D = markers[w]
		s.scale = Vector3.ONE * ((pulse if state_of(w) == "open" else 1.0) * (1.35 if w == sel or w == hover else 1.0))
	if travel_t >= 0.0:
		travel_t += dt / 1.6
		var A := place(run.at_stage if run.at_stage > 0 else 1)
		var B := place(travel_to)
		var f := smoothstep(0.0, 1.0, minf(1.0, travel_t))
		token.position = _arc(to3(float(A["lat"]), float(A["lon"])), to3(float(B["lat"]), float(B["lon"])), f) * 1.01
		if travel_t >= 1.15:
			travel_t = -1.0
			chosen.emit(travel_to)
