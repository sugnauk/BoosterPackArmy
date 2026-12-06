class_name GlobeView
extends Control
## The conquest globe: a low-poly Earth floating in space, with the campaign's 100 territories where their armies stood.
## Drag to turn it, scroll or pinch to zoom, click a territory to see who holds it.
##
## Each territory shows a landmark of its era (temple, castle, city, base) coloured by its state: gold open, blood a
## boss, steel yours, ash passed, iron locked; each carries its stage number. The route is drawn in dots over the world,
## along gently winding roads that hug the ground (_road): the way you came (steel, the last few legs in order, older
## ones fainter, a chevron on each the way you went), and from where the army stands to the next march (gold dots
## marching on, an arrowhead, a ring on the target). The camera glides in to frame where you
## are and where you go next; marching pulls back out to the whole age, the army's shield travels the route, and it
## glides in again (DeckRun.travel picks the next wave). Markers shrink as you pull out, and the lesser ones step aside
## where they would overlap.
## The world is a faceted icosphere (GlobeWorld, from tools/gen_globe.py's relief map: flat-shaded land and sea, the
## continents raised, the ranges higher, the ice sheets white) in levels of detail: the facets stay about the same size
## on screen as you zoom, the finer levels built a little a frame and dissolved in face by face (_lod). Low-poly clouds
## drift over it; the landmarks
## and the army's shield are low-poly props (design/models3d/props/globe.py) in their state's colour, standing on the
## ground and turned to face you, a fixed size on screen. Places from data/deck/globe.json.

signal chosen(stage: int)
signal closed

const SHRINK := 1            # the 3D renders at the screen's resolution (it was a third: chunky pixels)
const DIST := 4.2
const FOV := 32.0
const MARK_PX := 46.0        # a landmark's height on screen (px, at full size: smaller pulled out, mark_k)
const ROUTE_LEGS := 5        # the way you came: the last this many legs are drawn (fading with age)
## The landmarks' colours by state (their prop_tint faces): gold open, blood a boss, steel yours, ash passed, iron ahead.
## (Bright: the props' shader takes them to linear light, where mid tones go dark.)
const STATE_COL := {"open": Color(1.0, 0.8, 0.32), "boss": Color(0.98, 0.32, 0.24), "won": Color(0.6, 0.78, 1.0),
	"passed": Color(0.72, 0.68, 0.62), "locked": Color(0.58, 0.57, 0.62)}



var run: DeckRun
var db: DataDB
var G: Dictionary = {}
var choose := false          # opened after a victory: pick where to march next

var vpc: SubViewportContainer
var vp: SubViewport
var cam: Camera3D
var holder: Node3D           # floats
var pivot: Node3D            # turns
var markers := {}            # stage -> Node3D: the spot on the ground where its landmark stands (drawn by site_mm)
var site_mm := {}            # site type -> MultiMeshInstance3D of its landmarks
var site_of := {}            # stage -> [site type, instance]
var token: Node3D            # where the army's shield stands
var token_mm: MultiMeshInstance3D
var clouds: Node3D
var sun: DirectionalLight3D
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
# the world's levels of detail (GlobeWorld.LEVELS): per face of the icosahedron, the level it shows and its meshes
var earth: Node3D
var earth_mat: ShaderMaterial
var lod_mi := {}             # [level, face] -> MeshInstance3D (made once that face's mesh is built)
var lod_show := PackedInt32Array()  # per face: the level shown
var lod_fade := {}           # face -> [from level, to level, 0..1]: dissolving from one to the other
var lod_target := 0          # the level the zoom asks for
var lod_seen := PackedByteArray()  # per face: (maybe) in view; the others aren't drawn
var mark_face := {}          # stage -> the face its landmark stands on
const LOD_BUDGET_US := 5000  # building the finer levels: this long a frame at most (the web has no threads)
const LOD_FADE := 0.35       # seconds to dissolve a face from one level to the next


func setup(run_: DeckRun, db_: DataDB, choose_ := false) -> GlobeView:
	run = run_
	db = db_
	choose = choose_
	var f := FileAccess.open("res://data/deck/globe.json", FileAccess.READ)
	if f:
		G = JSON.parse_string(f.get_as_text())
	return self


static func to3(lat: float, lon: float) -> Vector3:
	return GlobeWorld.to3(lat, lon)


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
	vpc.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	vpc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vpc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(vpc)
	vp = SubViewport.new()
	vp.own_world_3d = true
	vp.transparent_bg = false
	vp.msaa_3d = Viewport.MSAA_2X  # (clean facet edges)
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
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.5, 0.55, 0.7)
	env.ambient_light_energy = 0.9
	we.environment = env
	vp.add_child(we)
	cam = Camera3D.new()
	cam.fov = FOV
	cam.position = Vector3(0, 0, DIST)
	vp.add_child(cam)
	# the sun rides with the camera: the lit side always faces you (the globe's own shader takes the same direction)
	sun = DirectionalLight3D.new()
	sun.basis = Basis.looking_at(-Vector3(-0.55, 0.45, 0.7).normalized())
	sun.light_energy = 1.5
	cam.add_child(sun)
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
	var gm := ShaderMaterial.new()
	gm.shader = load("res://shaders/globe.gdshader")
	earth_mat = gm
	earth = Node3D.new()
	pivot.add_child(earth)
	GlobeWorld.level(GlobeWorld.FREQ, true)  # the coarsest level, built at once (and kept for the session)
	lod_show.resize(20)
	lod_seen.resize(20)
	for f in 20:
		_lod_mi(0, f)
	holder.add_child(_sphere(1.09, load("res://shaders/globe_atmo.gdshader"), {}))
	_build_clouds(gm)
	# the landmarks: a spot on the ground per territory, one MultiMesh per kind of landmark
	var by_type := {}
	for k in (G.get("stages", {}) as Dictionary):
		var w := int(k)
		var a := Node3D.new()
		var d := to3(float(G["stages"][k]["lat"]), float(G["stages"][k]["lon"]))
		mark_face[w] = GlobeWorld.face_of(d)
		a.position = d * GlobeWorld.ground(d, GlobeWorld.FREQ)
		pivot.add_child(a)
		markers[w] = a
		var ty := site_type(w)
		if not by_type.has(ty):
			by_type[ty] = []
		site_of[w] = [ty, (by_type[ty] as Array).size()]
		(by_type[ty] as Array).append(w)
	for ty in by_type:
		var items: Array = []
		for w in by_type[ty]:
			items.append([Transform3D(), Color(1, 1, 1, 0.5)])
		var mi := Props3D.multimesh("globe_" + str(ty), items, false)
		if mi:
			pivot.add_child(mi)
			site_mm[ty] = mi
	token = Node3D.new()
	pivot.add_child(token)
	token_mm = Props3D.multimesh("globe_army", [[Transform3D(), _house_col()]], false)
	if token_mm:
		pivot.add_child(token_mm)
	_paint_markers()
	_place_token(run.at_stage if run.at_stage > 0 else 1)


## Your army's colour (the King's house), for the shield that marks where it stands.
func _house_col() -> Color:
	var g := get_node_or_null("/root/Game")
	if g and db and g.get("p") is Dictionary and (g.get("p") as Dictionary).get("bpa") is Dictionary:
		var HC := KingLook.house_colors(db, KingLook.ensure(db, g.get("p")["bpa"]))
		var c: Color = HC.get("pri", Color(0.16, 0.35, 0.78))
		return Color(c.r, c.g, c.b, 0.5)
	return Color(0.16, 0.35, 0.78, 0.5)


## Low-poly clouds: faceted puffs drifting over the world (they clear away as you close in).
func _build_clouds(gm: ShaderMaterial) -> void:
	clouds = Node3D.new()
	pivot.add_child(clouds)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = FxMeshes.make("blob")
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var n := 22
	mm.instance_count = n * 3
	for i in n:
		var up := Vector3(rng.randf_range(-1, 1), rng.randf_range(-0.75, 0.75), rng.randf_range(-1, 1)).normalized()
		var ref := Vector3.UP if absf(up.y) < 0.95 else Vector3.RIGHT
		var x := ref.cross(up).normalized()
		var bs := Basis(x, up, x.cross(up))
		var big := rng.randf_range(0.7, 1.3)
		for j in 3:  # three lumps to a cloud, the middle one biggest
			var o := x * (j - 1) * 0.06 * big + x.cross(up) * rng.randf_range(-0.02, 0.02)
			var sc := Vector3(rng.randf_range(0.07, 0.1), rng.randf_range(0.03, 0.045), rng.randf_range(0.05, 0.08)) * big
			sc *= 1.2 if j == 1 else 0.85
			mm.set_instance_transform(i * 3 + j, Transform3D(bs * Basis.from_scale(sc), up * (1.075 + (0.012 if j == 1 else 0.0)) + o))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	var cm := gm.duplicate() as ShaderMaterial
	cm.set_shader_parameter("cloud", true)
	mi.material_override = cm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	clouds.add_child(mi)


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
		var boss := run.is_boss_wave(w)
		var st := state_of(w)
		var col: Color = STATE_COL[{"won": "won", "open": "boss" if boss else "open", "passed": "passed"}.get(st, "locked")]
		if st == "ahead" and boss:
			col = col.lerp(Color(0.9, 0.42, 0.36), 0.6)  # a boss of a later age: iron with a blood cast
		var so: Array = site_of[w]
		if site_mm.has(so[0]):
			(site_mm[so[0]] as MultiMeshInstance3D).multimesh.set_instance_custom_data(int(so[1]), Color(col.r, col.g, col.b, 0.5))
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
	var d := to3v(w)
	token.position = d * _ground(d)


## The ground under a direction on the level of detail its face shows (where the landmarks stand).
func _ground(d: Vector3) -> float:
	var f := GlobeWorld.face_of(d)
	return GlobeWorld.ground(d, GlobeWorld.LEVELS[lod_show[f] if f < lod_show.size() else 0])


# ------------------------------------------------------------------ levels of detail
## A face's mesh instance at a level (made the first time it is asked for; its mesh must be built).
func _lod_mi(li: int, f: int) -> MeshInstance3D:
	var key := li * 20 + f
	if lod_mi.has(key):
		return lod_mi[key]
	var mi := MeshInstance3D.new()
	mi.mesh = GlobeWorld.face_mesh(GlobeWorld.LEVELS[li], f)
	mi.material_override = earth_mat.duplicate()  # (its own: the dissolve between levels is per face)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visible = false
	earth.add_child(mi)
	lod_mi[key] = mi
	return mi


## The finer levels as you close in: which faces are in view, the level the zoom asks for (dissolving each face over
## to it once its mesh is built), and building the meshes wanted next, a few milliseconds a frame (the faces in view
## first, nearest the middle of the screen first; then the middle level everywhere, for turning the world).
func _lod(dt: float) -> void:
	var L: Array = GlobeWorld.LEVELS
	var want := 0
	for i in GlobeWorld.FINE.size():
		var z: float = GlobeWorld.FINE[i]
		if zoom < z - (0.08 if lod_target <= i else -0.08):  # (a little hysteresis)
			want = i + 1
	lod_target = want
	# the faces in view: those reaching into the patch of the globe the screen can see (a cap round the point under the
	# camera: as far as the screen's corners reach, or the horizon; with a margin for the panel's slide and the ranges)
	var cdir := (pivot.global_transform.affine_inverse() * cam.global_position).normalized()
	var D := maxf(cam.global_position.length(), 1.01)
	var asp := (vp.size.x / maxf(1.0, vp.size.y)) if vp else 16.0 / 9.0
	var al := atan(tan(deg_to_rad(FOV) / 2.0) * sqrt(1.0 + asp * asp)) + atan2(absf(cam.h_offset), D - 1.0) + 0.08
	var cap := acos(1.0 / D) if D * sin(al) >= 1.0 else asin(D * sin(al)) - al
	for f in 20:
		lod_seen[f] = 1 if GlobeWorld.face_centre(f).angle_to(cdir) < cap + GlobeWorld.FACE_R + 0.1 else 0
	# show: each face on the finest built level up to the one wanted, dissolving over
	for f in 20:
		if lod_fade.has(f):
			var F: Array = lod_fade[f]
			F[2] = minf(1.0, float(F[2]) + dt / LOD_FADE)
			_lod_mix(f, int(F[0]), int(F[1]), float(F[2]))
			if float(F[2]) >= 1.0:
				lod_fade.erase(f)
			continue
		var li := lod_target
		while li > 0 and GlobeWorld.face_mesh(L[li], f) == null:
			li -= 1
		if li != lod_show[f]:
			var from := lod_show[f]
			lod_show[f] = li
			if lod_seen[f]:
				lod_fade[f] = [from, li, 0.0]
				_lod_mix(f, from, li, 0.0)
			else:
				_lod_mix(f, from, li, 1.0)
			_reground(f)
	for f in 20:
		var on := lod_seen[f] == 1
		var shown_l := lod_show[f]
		for li in L.size():
			var key := li * 20 + f
			if lod_mi.has(key):
				var mi: MeshInstance3D = lod_mi[key]
				var keep := li == shown_l or (lod_fade.has(f) and int(lod_fade[f][0]) == li)
				mi.visible = on and keep
	# build: what the faces in view want, then what they'd want a little closer, then the middle level all round
	var job := Vector2i(-1, -1)
	var best := INF
	for pass_i in 3:
		for f in 20:
			if pass_i < 2 and not lod_seen[f]:
				continue
			var li := lod_target if pass_i == 0 else (mini(lod_target + 1, L.size() - 1) if pass_i == 1 else 1)
			if pass_i == 1 and (li == lod_target or zoom > float(GlobeWorld.FINE[li - 1]) + 0.4):
				continue
			if li == 0 or GlobeWorld.face_mesh(L[li], f) != null:
				continue
			var dd := -GlobeWorld.face_centre(f).dot(cdir)  # (nearest the screen's middle first)
			if dd < best:
				best = dd
				job = Vector2i(li, f)
		if job.x >= 0:
			break
	if job.x >= 0:
		GlobeWorld.build(L[job.x], job.y, LOD_BUDGET_US)


## A face part way through dissolving from one level to another (k: 0 all the old, 1 all the new): each draws its share
## of the pixels, in a fine dither, so together they cover every pixel once.
func _lod_mix(f: int, from: int, to: int, k: float) -> void:
	var a := _lod_mi(from, f).material_override as ShaderMaterial
	var b := _lod_mi(to, f).material_override as ShaderMaterial
	a.set_shader_parameter("lo", k if k < 1.0 else 0.0)
	a.set_shader_parameter("hi", 2.0)
	b.set_shader_parameter("lo", 0.0)
	b.set_shader_parameter("hi", k if k < 1.0 else 2.0)


## The landmarks on a face stand on the level it now shows.
func _reground(f: int) -> void:
	for w in markers:
		if int(mark_face[w]) == f:
			var a: Node3D = markers[w]
			var d := a.position.normalized()
			a.position = d * GlobeWorld.ground(d, GlobeWorld.LEVELS[lod_show[f]])
	if travel_t <= 0.0 and token and GlobeWorld.face_of(token.position.normalized()) == f:
		_place_token(_here())


## How big the landmarks are drawn: full size close in, smaller pulled out (mark_k).
func _fit_pixels() -> void:
	mark_k = clampf(remap(zoom, 4.6, 1.6, 0.7, 1.0), 0.7, 1.0)


## World units a screen pixel spans at a point (at its distance from the camera).
func _px_world(gp: Vector3) -> float:
	var h := maxf(120.0, vp.size.y if vp else size.y)
	return 2.0 * cam.global_position.distance_to(gp) * tan(deg_to_rad(FOV) / 2.0) / h


## The landmarks (and the army's shield) stand on their spots, upright on the ground, turned toward the camera and sized
## to a fixed height on screen; the open ones pulse, the selected and hovered ones grow, the decluttered ones hide.
func _place_markers() -> void:
	var cam_l := pivot.global_transform.affine_inverse() * cam.global_position
	var pulse := 1.0 + 0.1 * sin(t * 4.0)
	for w in markers:
		var a: Node3D = markers[w]
		var so: Array = site_of[w]
		if not site_mm.has(so[0]):
			continue
		var mm: MultiMesh = (site_mm[so[0]] as MultiMeshInstance3D).multimesh
		if not a.visible:
			mm.set_instance_transform(int(so[1]), Transform3D(Basis().scaled(Vector3.ONE * 1e-4), a.position))  # (hidden)
			continue
		var k := (pulse if state_of(w) == "open" else 1.0) * (1.3 if w == sel or w == hover else 1.0)
		mm.set_instance_transform(int(so[1]), _stand(a.position, cam_l, MARK_PX * mark_k * k * _px_world(a.global_position)))
	if token_mm:
		token_mm.multimesh.set_instance_transform(0, _stand(token.position, cam_l, MARK_PX * 1.15 * _px_world(token.global_position)))


## A transform standing a model at p (on the globe, in its own space) upright on the ground, facing toward `look`.
func _stand(p: Vector3, look: Vector3, sc: float) -> Transform3D:
	var up := p.normalized()
	var f := look - p
	f -= up * f.dot(up)
	if f.length_squared() < 1e-8:
		f = Vector3.UP - up * up.y
		if f.length_squared() < 1e-8:
			f = Vector3.FORWARD
	f = f.normalized()
	return Transform3D(Basis(up.cross(f), up, f) * Basis.from_scale(Vector3(sc, sc, sc)), p)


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


## The route is drawn in 2D over the render (_draw_overlay): thicker and crisper than lines in 3D.
func _draw_trail() -> void:
	if overlay:
		overlay.queue_redraw()


## A point (in the globe's space) f of the way along the road between two territories: not the straight great circle
## but a gentle bow to one side with a soft S in it (which side and which way it bends set by the pair, so a leg keeps
## its shape), hugging the ground a little above it. The army's shield marches the same road.
func _road(wa: int, wb: int, f: float, lift := 0.006) -> Vector3:
	var a := to3v(wa)
	var b := to3v(wb)
	var ang := a.angle_to(b)
	var side := 1.0 if (mini(wa, wb) * 7 + maxi(wa, wb) * 3) % 2 == 0 else -1.0
	var s2 := 1.0 if (wa + wb) % 3 == 0 else -1.0
	var nrm := a.cross(b)
	nrm = nrm.normalized() if nrm.length_squared() > 1e-10 else Vector3.UP
	var bow := (0.16 * sin(PI * f) + 0.05 * s2 * sin(TAU * f)) * minf(ang, 0.9) * side
	var d := (a.slerp(b, f).normalized() + nrm * bow).normalized()
	return d * (GlobeWorld.surface(d) + lift)


func _arc(wa: int, wb: int, f: float) -> Vector3:
	return _road(wa, wb, f, 0.0)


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
	var bd := 24.0
	var cp := cam.global_position
	for w in markers:
		var a: Node3D = markers[w]
		var gp := a.global_position
		if gp.dot(cp - gp) <= 0.0:
			continue  # round the back of the world
		if not a.visible:
			continue
		var sp := _screen(gp) + Vector2(0, -MARK_PX * 0.45 * mark_k)  # (the landmark's middle)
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
	clouds.rotation.y += dt * 0.012  # the clouds drift east
	clouds.visible = zoom > 2.6  # (and clear away as you close in)
	_lod(dt)
	_declutter()
	_place_markers()
	overlay.queue_redraw()
	if travel_t < 0.0 and travel_to > 0:
		travel_t = minf(0.0, travel_t + dt)
		if travel_t >= 0.0:
			travel_t = 0.001
	if travel_t > 0.0 and travel_to > 0:
		travel_t += dt / 1.6
		var f := smoothstep(0.0, 1.0, minf(1.0, travel_t))
		token.position = _arc(_here(), travel_to, f)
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
	return (markers[w] as Node3D).global_position if markers.has(w) else Vector3.ZERO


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
	var gap := MARK_PX * 0.85 * mark_k  # a landmark's width on screen, and its number
	var placed: Array = []
	for w in order:
		var s: Node3D = markers[w]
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


## Points along the road from one territory to another on screen (_road); null where round the back.
func _arc_pts(wa: int, wb: int) -> Array:
	var out: Array = []
	var n := clampi(int(to3v(wa).angle_to(to3v(wb)) * 90.0), 8, 80)
	var M := pivot.global_transform
	for k in n + 1:
		var sp := _screen(M * _road(wa, wb, float(k) / n))
		out.append(sp if sp.x >= 0.0 else null)
	return out


## A dotted line along screen points (null: a gap): round dots evenly spaced, each with a soot rim, marching forward
## by `phase` (px). Returns where the dots ended and which way they were heading (for an arrowhead), or [].
func _dots(pts: Array, col: Color, r: float, gap: float, phase := 0.0) -> Array:
	var rim := Color(0.02, 0.015, 0.01, 0.85 * col.a)
	var acc := fposmod(-phase, gap)
	var end: Array = []
	for i in pts.size() - 1:
		if pts[i] == null or pts[i + 1] == null:
			continue
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[i + 1]
		var L := a.distance_to(b)
		if L < 0.01 or L > 400.0:
			continue
		var u := gap - acc if acc > 0.0 else 0.0
		while u <= L:
			var c := a.lerp(b, u / L)
			overlay.draw_circle(c, r + 1.6, rim)
			overlay.draw_circle(c, r, col)
			u += gap
		acc = fposmod(acc + L, gap)
		end = [b, (b - a) / L]
	return end


## The order of the march: a small chevron part way along a leg, pointing the way the army went.
func _chevron(pts: Array, at: float, col: Color, sz: float) -> void:
	var i := clampi(int(at * (pts.size() - 1)), 0, pts.size() - 2)
	if pts[i] == null or pts[i + 1] == null:
		return
	var a: Vector2 = pts[i]
	var b: Vector2 = pts[i + 1]
	if a.distance_to(b) < 0.01:
		return
	var d := (b - a).normalized()
	var nrm := Vector2(-d.y, d.x)
	var c := a.lerp(b, 0.5)
	var arm := PackedVector2Array([c - d * sz + nrm * sz, c + d * sz * 0.6, c - d * sz - nrm * sz])
	overlay.draw_polyline(arm, Color(0.02, 0.015, 0.01, 0.85 * col.a), 5.5)
	overlay.draw_polyline(arm, col, 2.6)


func _draw_overlay() -> void:
	if not is_instance_valid(cam) or not is_instance_valid(overlay):
		return
	var here := _here()
	# the way you came: steel dots along the last few legs, in order (the older the fainter; the rest of the road is in
	# the territories' steel), each with a chevron the way the army went
	var legs: Array = []
	var prev := -1
	for w in route_done:
		if prev > 0 and prev != w:
			legs.append([prev, w])
		prev = w
	var steel := Color(0.62, 0.8, 1.0)
	var first := maxi(0, legs.size() - ROUTE_LEGS)
	for i in range(first, legs.size()):
		var k := float(i - first + 1) / float(legs.size() - first)  # 1 the latest leg
		var c := Color(steel.r, steel.g, steel.b, lerpf(0.3, 1.0, k))
		var pts := _arc_pts(int(legs[i][0]), int(legs[i][1]))
		_dots(pts, c, lerpf(2.4, 3.4, k), 13.0)
		_chevron(pts, 0.5, c, 5.0)
	# the way ahead: gold dots marching from here to the target, an arrowhead, a ring on the target
	var nxt := travel_to if travel_to > 0 else (sel if sel > 0 and state_of(sel) == "open" else -1)
	if nxt > 0 and nxt != here:
		var pts := _arc_pts(here, nxt)
		var ahead := pts
		if travel_t > 0.0:
			var cut := int(smoothstep(0.0, 1.0, minf(1.0, travel_t)) * (pts.size() - 1))
			_dots(pts.slice(0, cut + 1), steel, 3.4, 13.0)
			ahead = pts.slice(cut)
		var tip := _dots(ahead, Color(1.0, 0.78, 0.32), 4.4, 15.0, t * 30.0)
		if tip.size() == 2 and ahead[ahead.size() - 1] != null:
			var d: Vector2 = tip[1]
			var last: Vector2 = tip[0]
			var nrm := Vector2(-d.y, d.x)
			var tp: Vector2 = last - d * 16.0
			var tri := PackedVector2Array([tp + d * 14.0, tp - d * 6.0 + nrm * 11.0, tp - d * 6.0 - nrm * 11.0])
			var edge := PackedVector2Array([tri[0] + d * 4.0, tri[1] + (nrm - d) * 3.0, tri[2] + (-nrm - d) * 3.0])
			overlay.draw_colored_polygon(edge, Color(0.02, 0.015, 0.01))
			overlay.draw_colored_polygon(tri, Color(1.0, 0.8, 0.36))
		var ts := _screen(_gp(nxt))
		if ts.x >= 0.0:
			# a gold ring round the target's foot, lying on the ground
			var rr := MARK_PX * 0.62 * (1.0 + 0.1 * sin(t * 5.0)) * maxf(0.7, mark_k)
			overlay.draw_set_transform(ts + Vector2(0, -2.0), 0.0, Vector2(1.0, 0.5))
			overlay.draw_arc(Vector2.ZERO, rr, 0.0, TAU, 40, Color(0.02, 0.015, 0.01, 0.9), 8.0, true)
			overlay.draw_arc(Vector2.ZERO, rr, 0.0, TAU, 40, Color(1.0, 0.8, 0.36), 4.0, true)
			overlay.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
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
