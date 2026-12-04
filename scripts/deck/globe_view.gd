class_name GlobeView
extends Control
## The conquest globe: a 3D pixel Earth floating in space, with the campaign's 100 territories where their armies stood.
## Drag to turn it, scroll or pinch to zoom, click a territory to see who holds it.
##
## Each territory shows a landmark of its era (temple, castle, city, base) coloured by its state: gold open, blood a
## boss, steel yours, ash passed, iron locked; each carries its stage number. The route is drawn thick and glowing over
## the world: the way you came (steel, through every territory you took, in order), and from where the army stands to
## the next march (gold, marching dashes, an arrowhead, a ring on the target). The camera glides in to frame where you
## are and where you go next; marching pulls back out to the whole age, the army's shield travels the route, and it
## glides in again (DeckRun.travel picks the next wave). Markers shrink as you pull out, and the lesser ones step aside
## where they would overlap. Art from tools/gen_globe.py; places from data/deck/globe.json.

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
var overlay: Control         # the route, numbers and names, drawn crisp over the 3D
var fly_tw: Tween
var shown := {}              # stage -> screen position, for markers drawn this frame (after decluttering)
var route_done: Array = []   # stages in the order you took them
var mark_k := 1.0            # marker scale (smaller when pulled out)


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
	bg.color = Color(0.02, 0.016, 0.022)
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
	zoom = DIST
	_select(run.wave if run.open_stages().has(run.wave) else -1, false)
	resized.connect(_fit_pixels)
	_fit_pixels()
	# from the whole world, glide in on where you stand and where you go next
	var v := _frame([_here(), sel if sel > 0 else run.wave])
	_fly(v, 1.6, 0.25)


# ------------------------------------------------------------------ the world
func _build_world() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.02, 0.016, 0.022)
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
		s.no_depth_test = false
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
		var col: String = {"won": "won", "open": "boss" if boss else "open", "passed": "passed"}.get(st, "locked")
		s.texture = UIKit.tex("res://assets/gen/globe/site_%s_%s.png" % [site_type(w), col])
		s.modulate = Color(1, 0.6, 0.55) if st == "ahead" and boss else Color.WHITE
		# the landmark stands on its spot
		s.offset = Vector2(0, s.texture.get_height() / 2.0 - 1.0)
		s.set_meta("flag", true)
	route_done.clear()
	for w in run.conquered:
		route_done.append(int(w))


## The landmark a territory shows: its era's (temple for the ancient ages, castle the medieval, city gunpowder to the
## world wars, base the modern and the future).
## The Age of Myth's territories are temples, its last a castle.
static func site_type(w: int) -> String:
	var a := CampaignAges.skin_of(w)  # the army's art id: its first-timeline stage
	if a > CampaignAges.MYTH_LAST:
		return "base"
	if a >= CampaignAges.MYTH_FIRST:
		return "castle" if a == CampaignAges.MYTH_LAST else "temple"
	if a <= 26:
		return "temple"
	if a <= 55:
		return "castle"
	if a <= 79:
		return "city"
	return "base"


func _here() -> int:
	return run.at_stage if run.at_stage > 0 else 1


func _place_token(w: int) -> void:
	var P := place(w)
	token.position = to3(float(P["lat"]), float(P["lon"])) * 1.03
	token.offset = Vector2(0, 6)


## Size sprite pixels to match the render's pixels, whatever the window and zoom.
func _fit_pixels() -> void:
	var h := maxf(120.0, size.y / SHRINK)
	# whole render pixels at the globe's surface (the camera is zoom - 1 from it), a little smaller pulled out
	mark_k = clampf(remap(zoom, 4.6, 1.6, 0.55, 1.0), 0.55, 1.0)
	var ps := 2.0 * (zoom - 0.9) * tan(deg_to_rad(FOV) / 2.0) / h * 0.9
	for w in markers:
		(markers[w] as Sprite3D).pixel_size = ps * mark_k
	token.pixel_size = ps


# ------------------------------------------------------------------ UI
func _build_ui() -> void:
	UIKit.use("base")  # labels over the dark globe
	var top := VBoxContainer.new()
	top.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	top.offset_top = 10
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(top)
	var a := run.current_age()
	var ages: Array = G.get("ages", [])
	var roman := ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
	var title := "THE WORLD CONQUERED" if a > ages.size() else "AGE %s · %s" % [roman[a - 1], str(ages[a - 1]).to_upper()]
	overlay = Control.new()
	overlay.name = "Route"
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.draw.connect(_draw_overlay)
	add_child(overlay)
	move_child(overlay, top.get_index())
	UIKit.atmosphere(self, 0, true)
	move_child(top, -1)
	var tb := UIKit.banner(title, 22)
	top.add_child(tb)
	UIKit.slam_in(tb, 0.2)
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
	panel.add_theme_stylebox_override("panel", UIKit.sbt("panel_main", 5, Vector4(16, 14, 16, 14)))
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
	var fb := UIKit.button("Whole age", func(): _fly(_frame(run.age_stages(run.current_age()) if run.current_age() <= DeckRun.AGE_END.size() else route_done), 1.1), 15, Vector2(130, 48))
	fb.name = "WholeAge"
	foot.add_child(fb)
	var leg := UIKit.label("  Gold: open   Red: boss   Steel: yours   Grey: ages ahead   Temple · Castle · City · Base: the era", 13, UIKit.DIM)
	leg.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	foot.add_child(leg)
	tip = UIKit.label("", 15, UIKit.BONE)
	tip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tip.visible = false
	add_child(tip)


func _select(w: int, glide := true) -> void:
	UIKit.use("base")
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
		_fly(_frame([_here(), w]), 1.1)
	var SK := run.skin(w)
	var army := str(SK.get("army", db.deck_f.get(run.wave_def(w)["army"], {}).get("name", "")))
	var st := state_of(w)
	info.add_child(UIKit.title_label(str(P["place"]).to_upper(), 30, UIKit.GOLD))
	info.add_child(UIKit.label("Stage %d · %s · %s" % [w, army, site_type(w).capitalize()], 15, UIKit.INK))
	if str(SK.get("subtitle", "")) != "":
		info.add_child(UIKit.label(str(SK["subtitle"]), 13, UIKit.DIM))  # the army's era and years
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
		var mb := UIKit.style(UIKit.button("MARCH ON %s" % str(P["place"]).to_upper(), func(): _march(w), 18, Vector2(300, 56)), "cta")
		mb.name = "March"
		mb.clip_text = true
		info.add_child(mb)


## The route from where the army stands to the selected territory: a dotted arc lifted off the surface.
func _draw_trail() -> void:
	trail_mesh.clear_surfaces()
	if overlay:
		overlay.queue_redraw()
	if true:
		return  # the route is drawn in 2D over the render (_draw_overlay): thicker and crisper than lines in 3D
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
	if travel_to > 0:
		return
	travel_to = w
	travel_t = -0.6  # a beat to pull out first
	Sound.sfx("horn", -8.0)
	# pull back to the whole age, then glide in on the destination as the army arrives
	var age: Array = run.age_stages(run.current_age()) if run.current_age() <= DeckRun.AGE_END.size() else [w]
	_fly(_frame(age + [_here(), w]), 0.7)
	get_tree().create_timer(0.75).timeout.connect(func():
		if is_instance_valid(self):
			_fly(_frame([w]), 1.6))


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
			_stop_fly()
			_zoom(0.9)
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_stop_fly()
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
			if drag_moved > 6.0:
				_stop_fly()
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
		_stop_fly()
		_zoom(1.0 / (e as InputEventMagnifyGesture).factor)


const ZMIN := 1.5
const ZMAX := 5.5


func _zoom(f: float) -> void:
	zoom = clampf(1.0 + (zoom - 1.0) * f, ZMIN, ZMAX)
	_fit_pixels()


# ------------------------------------------------------------------ the camera
## The view (pitch, yaw, zoom) that frames these territories: centred on them, close enough that they fill the middle
## of the screen (never closer than ZMIN).
func _frame(stages: Array) -> Vector3:
	var c := Vector3.ZERO
	var pts: Array = []
	for w in stages:
		if int(w) < 1:
			continue
		var v := to3v(int(w))
		pts.append(v)
		c += v
	if pts.is_empty():
		return Vector3(pitch, yaw, zoom)
	c = c.normalized() if c.length() > 0.001 else (pts[0] as Vector3)
	var ang := 0.0
	for v in pts:
		ang = maxf(ang, c.angle_to(v))
	var half := tan(deg_to_rad(FOV) / 2.0)
	var z := 1.0 + (sin(minf(ang, 1.4)) * 1.25 + 0.16) / half
	return Vector3(clampf(asin(c.y), -1.2, 1.2), -atan2(c.x, c.z), clampf(z, ZMIN, 4.6))


## Glide to a view: one eased move of pitch, yaw and zoom together (rising above the world when the turn is long).
func _fly(v: Vector3, dur := 1.2, delay := 0.0) -> void:
	_stop_fly()
	goal = Vector2(INF, INF)
	yaw_v = 0.0
	var p0 := pitch
	var y0 := yaw
	var z0 := zoom
	var turn := absf(angle_difference(y0, v.y)) + absf(v.x - p0)
	var lift := clampf(turn * 0.9, 0.0, 1.6)
	fly_tw = create_tween()
	if delay > 0.0:
		fly_tw.tween_interval(delay)
	fly_tw.tween_method(func(f: float):
		var e := f * f * (3.0 - 2.0 * f)
		pitch = lerp_angle(p0, v.x, e)
		yaw = lerp_angle(y0, v.y, e)
		zoom = clampf(lerpf(z0, v.z, e) + lift * sin(PI * f), ZMIN, ZMAX + 1.0)
		_fit_pixels(), 0.0, 1.0, dur)


func _stop_fly() -> void:
	if fly_tw and fly_tw.is_valid():
		fly_tw.kill()
	fly_tw = null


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
		if not s.visible:
			continue
		var sp := _screen(gp) + Vector2(0, -s.texture.get_height() * 0.45 * SHRINK * 0.9 * mark_k)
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
	cam.position.z = lerpf(cam.position.z, zoom, minf(1.0, dt * 8.0))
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
	var pulse := 1.0 + 0.1 * sin(t * 4.0)
	for w in markers:
		var s: Sprite3D = markers[w]
		s.scale = Vector3.ONE * ((pulse if state_of(w) == "open" else 1.0) * (1.3 if w == sel or w == hover else 1.0))
	_declutter()
	overlay.queue_redraw()
	if travel_t < 0.0 and travel_to > 0:
		travel_t = minf(0.0, travel_t + dt)
		if travel_t >= 0.0:
			travel_t = 0.001
	if travel_t > 0.0 and travel_to > 0:
		travel_t += dt / 1.6
		var A := place(run.at_stage if run.at_stage > 0 else 1)
		var B := place(travel_to)
		var f := smoothstep(0.0, 1.0, minf(1.0, travel_t))
		token.position = _arc(to3(float(A["lat"]), float(A["lon"])), to3(float(B["lat"]), float(B["lon"])), f) * 1.01
		if travel_t >= 1.15:
			travel_t = -1.0
			var to := travel_to
			travel_to = -1
			chosen.emit(to)


# ------------------------------------------------------------------ the route, numbers and names (2D, over the render)
func to3v(w: int) -> Vector3:
	var P := place(w)
	return to3(float(P["lat"]), float(P["lon"]))


## Where a point on the globe lands on screen (snapped to the render's pixels), or (-1, -1) round the back.
func _screen(gp: Vector3) -> Vector2:
	if gp.dot(cam.global_position - gp) <= 0.02:
		return Vector2(-1, -1)
	return (cam.unproject_position(gp) * SHRINK).snapped(Vector2(SHRINK, SHRINK))


func _gp(w: int) -> Vector3:
	return (markers[w] as Sprite3D).global_position if markers.has(w) else Vector3.ZERO


## The marker that matters most where several would overlap: the selection and the hovered one, then the next march
## and where the army stands, the open ones (a boss first), yours, the rest.
func _rank(w: int, nxt: int) -> int:
	if w == sel or w == hover:
		return 0
	if w == nxt or w == _here():
		return 1
	var st := state_of(w)
	var r: int = {"open": 3, "won": 5, "passed": 8}.get(st, 9)
	if run.is_boss_wave(w) and st != "passed":
		r -= 1
	return r


## Hide the lesser markers that would overlap a more important one.
func _declutter() -> void:
	shown.clear()
	var nxt := sel if sel > 0 else run.wave
	var order: Array = markers.keys()
	var ranks := {}
	for w in order:
		ranks[w] = _rank(int(w), nxt)
	order.sort_custom(func(a, b): return ranks[a] < ranks[b] or (ranks[a] == ranks[b] and a < b))
	var gap := 15.0 * SHRINK * 0.9 * mark_k * 1.15  # a landmark is 15 sprite px (each 0.9 of a render px), and its number
	var placed: Array = []
	for w in order:
		var s: Sprite3D = markers[w]
		var sp := _screen(s.global_position)
		var ok := sp.x >= 0.0
		if ok:
			for q in placed:
				if (q as Vector2).distance_to(sp) < gap:
					ok = false
					break
		s.visible = ok
		if ok:
			placed.append(sp)
			shown[w] = sp


## Points along the great-circle arc a -> b on screen, lifted a little off the ground; null where round the back.
func _arc_pts(a: Vector3, b: Vector3, lift := 1.0) -> Array:
	var out: Array = []
	var n := clampi(int(a.distance_to(b) * 60.0), 6, 48)
	for k in n + 1:
		var f := float(k) / n
		var p := a.slerp(b, f).normalized() * (1.012 + 0.08 * lift * sin(PI * f) * clampf(a.distance_to(b), 0.1, 1.0))
		var sp := _screen(pivot.global_transform * p)
		out.append(sp if sp.x >= 0.0 else null)
	return out


## A thick path with a soot edge and a soft glow; dashed (marching by `phase`) when dash > 0.
func _stroke(pts: Array, col: Color, w: float, glow := true, dash := 0.0, phase := 0.0) -> void:
	var cur := PackedVector2Array()
	var segs: Array = []
	for p in pts:
		if p == null:
			if cur.size() > 1:
				segs.append(cur)
			cur = PackedVector2Array()
		else:
			cur.append(p)
	if cur.size() > 1:
		segs.append(cur)
	for sg in segs:
		if glow:
			overlay.draw_polyline(sg, Color(col.r, col.g * 0.75, col.b * 0.55, 0.2), w * 3.2)
		overlay.draw_polyline(sg, Color(0.02, 0.015, 0.01, 0.9), w + 4.0)
		if dash <= 0.0:
			overlay.draw_polyline(sg, col, w)
			continue
		overlay.draw_polyline(sg, col.darkened(0.55), w)
		var acc := phase
		for i in sg.size() - 1:
			var a: Vector2 = sg[i]
			var b: Vector2 = sg[i + 1]
			var L := a.distance_to(b)
			if L < 0.5:
				continue
			var u := 0.0
			while u < L:
				var cyc := fposmod(acc + u, dash * 2.0)
				var on := cyc < dash
				var step := minf(L - u, (dash - cyc) if on else (dash * 2.0 - cyc))
				step = maxf(step, 0.5)
				if on:
					overlay.draw_line(a.lerp(b, u / L), a.lerp(b, minf(1.0, (u + step) / L)), col, w)
				u += step
			acc += L


func _draw_overlay() -> void:
	if not is_instance_valid(cam) or not is_instance_valid(overlay):
		return
	var here := _here()
	# the way you came: steel, through every territory taken, in order
	var prev := -1
	for w in route_done:
		if prev > 0 and prev != w:
			_stroke(_arc_pts(to3v(prev), to3v(w), 0.4), Color(0.5, 0.7, 0.92), 4.0)
		prev = w
	# the way ahead: gold marching dashes from here to the target, an arrowhead, a ring on the target
	var nxt := travel_to if travel_to > 0 else (sel if sel > 0 and state_of(sel) == "open" else -1)
	if nxt > 0 and nxt != here:
		var pts := _arc_pts(to3v(here), to3v(nxt))
		var ahead := pts
		if travel_t > 0.0:
			var cut := int(smoothstep(0.0, 1.0, minf(1.0, travel_t)) * (pts.size() - 1))
			_stroke(pts.slice(0, cut + 1), Color(0.5, 0.7, 0.92), 5.0)
			ahead = pts.slice(cut)
		_stroke(ahead, Color(1.0, 0.74, 0.3), 6.0, true, 12.0, -t * 40.0)
		var last: Variant = pts[pts.size() - 1]
		var before: Variant = pts[maxi(0, pts.size() - 4)]
		if last != null and before != null and (last as Vector2).distance_to(before) > 1.0:
			var d := ((last as Vector2) - (before as Vector2)).normalized()
			var nrm := Vector2(-d.y, d.x)
			var tp: Vector2 = (last as Vector2) - d * 16.0
			var tri := PackedVector2Array([tp + d * 14.0, tp - d * 6.0 + nrm * 11.0, tp - d * 6.0 - nrm * 11.0])
			var edge := PackedVector2Array([tri[0] + d * 4.0, tri[1] + (nrm - d) * 3.0, tri[2] + (-nrm - d) * 3.0])
			overlay.draw_colored_polygon(edge, Color(0.02, 0.015, 0.01))
			overlay.draw_colored_polygon(tri, Color(1.0, 0.8, 0.36))
		var ts := _screen(_gp(nxt))
		if ts.x >= 0.0:
			var ring: Texture2D = UIKit.tex("res://assets/gen/globe/ring_next.png")
			var rk := roundf(SHRINK * (1.3 + 0.2 * sin(t * 5.0)) * maxf(0.7, mark_k))
			var rs := ring.get_size() * rk
			overlay.draw_texture_rect(ring, Rect2((ts - rs / 2.0 - Vector2(0, rs.y * 0.22)).round(), rs), false)
	# numbers under every shown landmark; names for here, the target, the selection and the hovered one
	var f := UIKit.font("bold", "base")
	var ft := UIKit.font("title")
	for w in shown:
		var sp: Vector2 = shown[w]
		var st := state_of(w)
		var num := str(w)
		var fs := 13 if mark_k > 0.8 else 11
		var tw := f.get_string_size(num, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var r := Rect2((sp + Vector2(-tw / 2.0 - 4.0, 3.0)).round(), Vector2(roundf(tw) + 8.0, fs + 4.0))
		var bg: Color = {"open": Color(0.3, 0.17, 0.05, 0.94), "won": Color(0.08, 0.14, 0.24, 0.94)}.get(st, Color(0.05, 0.045, 0.045, 0.85))
		if run.is_boss_wave(w) and st == "open":
			bg = Color(0.36, 0.06, 0.05, 0.95)
		overlay.draw_rect(r.grow(1.0), Color(0.02, 0.015, 0.012))
		overlay.draw_rect(r, bg)
		var nc: Color = UIKit.base("GOLD") if st == "open" else (UIKit.base("BLUE") if st == "won" else UIKit.base("DIM"))
		overlay.draw_string(f, Vector2(r.position.x + 4.0, r.end.y - 4.0), num, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, nc)
		if w == sel or w == hover or w == here or w == nxt:
			var nm := str(place(w)["place"]).to_upper()
			if w == here:
				nm = "YOUR ARMY · " + nm
			var nw := ft.get_string_size(nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x
			var np := Vector2(roundf(sp.x - nw / 2.0), r.end.y + 22.0)
			overlay.draw_string_outline(ft, np, nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 24, 6, Color(0.02, 0.015, 0.012))
			overlay.draw_string(ft, np, nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 24, UIKit.base("GOLD") if w == nxt else UIKit.base("BONE"))
