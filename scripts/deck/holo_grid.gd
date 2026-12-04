class_name HoloGrid
extends MeshInstance3D
## The planning grid as a hologram over the 3D field: the battalions' slots, rows and formation outlines, your routes
## and waypoints, as glowing ribbons laid on the ground (following its height) and drawn through everything standing
## on them (shaders/holo_grid.gdshader: depth test off, a bright core and halo, faint drifting scanlines, a flicker).
## The planner (BattlePlanner._draw) describes it each frame it redraws, in sim px; it is built on the next frame and
## hides itself once the planner stops describing it. Each line keeps about the same width on screen, near or far.

const LIFT := 0.06  # above the ground (world units)
const HALO := 3.2   # the ribbon is this many times the line's width: the core, then a soft halo
const SEG := 1.2    # longest piece of a ribbon (world units), so long lines follow the hills

var cam: Camera3D
var u := 11.5
var _im := ImmediateMesh.new()
var _lines: Array = []  # [PackedVector2Array (sim px), Color, width px, closed]
var _drawn := -100  # the frame the planner last described the grid on
var _dirty := false


func _init() -> void:
	mesh = _im
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/holo_grid.gdshader")
	m.render_priority = 20  # over the field's other see-through things
	material_override = m
	extra_cull_margin = 16384.0  # (rebuilt every frame: never culled on stale bounds)


## The planner starts describing this frame's grid.
func begin() -> void:
	_lines.clear()
	_drawn = Engine.get_process_frames()
	_dirty = true


func line(pts: Array, col: Color, w := 1.5, closed := false) -> void:
	if pts.size() >= 2:
		_lines.append([PackedVector2Array(pts), col, w, closed])


func ring(c: Vector2, r: float, col: Color, w := 1.5, n := 12) -> void:
	var P: Array = []
	for k in n:
		P.append(c + Vector2.from_angle(TAU * k / n) * r)
	line(P, col, w, true)


func _process(_dt: float) -> void:
	var on := Engine.get_process_frames() - _drawn <= 2
	visible = on and not _lines.is_empty()
	if on and _dirty:
		_dirty = false
		_build()


func _px_world(p: Vector3) -> float:
	if cam == null:
		return 0.05
	var h := float(cam.get_viewport().get_visible_rect().size.y) if cam.get_viewport() else 720.0
	var d := maxf(0.5, cam.global_position.distance_to(p))
	if cam.projection == Camera3D.PROJECTION_ORTHOGONAL:
		return cam.size / maxf(1.0, h)
	return 2.0 * d * tan(deg_to_rad(cam.fov) * 0.5) / maxf(1.0, h)


func _g(p: Vector2) -> Vector3:
	var x := p.x / u
	var z := p.y / u
	return Vector3(x, Terrain3D.ground_y(x, z) + LIFT, z)


func _build() -> void:
	_im.clear_surfaces()
	if _lines.is_empty():
		return
	_im.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for L in _lines:
		var P: PackedVector2Array = L[0]
		var col: Color = L[1]
		var wpx: float = L[2]
		var n := P.size()
		var segs := n if bool(L[3]) else n - 1
		for k in segs:
			var a := P[k]
			var b := P[(k + 1) % n]
			var len3 := a.distance_to(b) / u
			var m := maxi(1, int(ceil(len3 / SEG)))
			var dir := (b - a).normalized()
			var nrm := Vector3(-dir.y, 0.0, dir.x)
			for j in m:
				var pa := _g(a.lerp(b, float(j) / m))
				var pb := _g(a.lerp(b, float(j + 1) / m))
				var w := wpx * HALO * 0.5 * _px_world((pa + pb) * 0.5)
				var o := nrm * w
				_quad(pa - o, pa + o, pb + o, pb - o, col)
	_im.surface_end()


func _quad(a0: Vector3, a1: Vector3, b1: Vector3, b0: Vector3, col: Color) -> void:
	for v in [[a0, 0.0], [a1, 1.0], [b1, 1.0], [a0, 0.0], [b1, 1.0], [b0, 0.0]]:
		_im.surface_set_color(col)
		_im.surface_set_uv(Vector2(0.0, float(v[1])))
		_im.surface_add_vertex(v[0])
