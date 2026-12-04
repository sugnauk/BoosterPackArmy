class_name BattleCamera
extends Camera3D
## The 3D battlefield's camera: an orbit rig around a target on the ground (world units; 1 unit = 16 sim px).
## yaw turns around the field (kept within a gentle arc so the two lines stay readable), pitch tilts down at it,
## dist pulls back. Shake jitters the lens offsets. Helpers project sim points to the screen and screen points to the
## ground, and fit a sim-space rectangle into a screen rectangle (the free area between the planning drawers).

const U := WorldScale.U  # sim px per world unit (one source: WorldScale)
var target := Vector3.ZERO
var yaw := 0.0
var pitch := deg_to_rad(52.0)
var dist := 30.0
var yaw_limit := deg_to_rad(28.0)
var shake := 0.0
var view_scale := Vector2.ONE  # UI (logical) pixels per rendered pixel: the 3D renders into a smaller viewport
var view_offset := Vector2.ZERO  # where the rendered image's corner sits on screen (UI px): the pixel look's crop and snap
# the pixel look's snap: the camera moves in whole world pixels (so the pixels stay put on the world instead of
# crawling over it) and the image (snap_rect) slides by the remainder, so the view still glides smoothly
var snap_h := 0.0  # the rendered image's height in world pixels (0 = no snapping)
var base_offset := Vector2.ZERO
var snap_rect: Control
## The top-down planning view (design v2 section 17.5): straight down and orthographic. `dist` still sets the framing
## (the view is as wide as a perspective view's at that distance), so fit() and zooming work unchanged.
var ortho := false
## The third-person spring arm (DeckField._spring_arm): the eye is pulled in along the line from `arm_pivot` (the
## General's head) by this much (1 = not at all), still looking at the target, so the lens stops short of what's in the
## way without the rig's own target, distance, pitch or yaw changing.
var arm := 1.0
var arm_pivot := Vector3.ZERO
## The hand-off between camera modes (DeckField.cam_mode): what was on screen is held and eased (one smootherstep of
## position, rotation and field of view) into whatever the new mode's rig says, over `dur` seconds. Only what is shown
## blends: the rig (target, dist, pitch, yaw, fov as the modes set them) is never touched, so nothing fights over it.
var _bl_from := Transform3D()
var _bl_fov := 36.0
var _bl_t := 1.0
var _bl_dur := 0.0
var _rig_fov := 36.0   # the rig's own field of view while a blend shows another
var _shown_fov := -1.0
var solving := false   # fit(): framing is solved on the rig, unblended
var _rng := RandomNumberGenerator.new()


func _init() -> void:
	fov = 36.0
	near = 0.5
	far = 400.0


## Start a hand-off: from what is on screen now, ease into the rig over dur seconds (0 = cut).
func hand_off(dur: float) -> void:
	if not is_inside_tree():
		return
	var showing := blending()
	_bl_from = transform
	_bl_fov = fov
	if not showing:
		_rig_fov = fov
	_shown_fov = fov
	_bl_t = 0.0
	_bl_dur = dur


## Stop a hand-off at once (the player took the camera: pan, zoom, turn).
func end_blend() -> void:
	if blending():
		fov = _rig_fov
	_bl_t = _bl_dur
	_shown_fov = -1.0


func blending() -> bool:
	return _bl_t < _bl_dur


func _process(delta: float) -> void:
	if blending():
		_bl_t += delta
		if not blending():
			fov = _rig_fov  # (the last apply of the blend is this frame's: the next shows the rig itself)
			_shown_fov = -1.0


func apply() -> void:
	if blending() and not solving:
		if fov != _shown_fov:
			_rig_fov = fov  # the mode set its lens since the last frame
	yaw = clampf(yaw, -yaw_limit, yaw_limit)
	var b := Basis.from_euler(Vector3(-pitch, yaw, 0.0))
	var eye := target + b * Vector3(0, 0, dist)
	if arm < 0.999 and not ortho:
		eye = arm_pivot + (eye - arm_pivot) * arm
		if eye.distance_to(target) > 0.05:
			b = Basis.looking_at(target - eye, Vector3.UP)
	transform = Transform3D(b, eye)
	if blending() and not solving:
		var u := clampf(_bl_t / maxf(0.001, _bl_dur), 0.0, 1.0)
		var e := u * u * u * (u * (u * 6.0 - 15.0) + 10.0)
		transform = _bl_from.interpolate_with(transform, e)
		fov = lerpf(_bl_fov, _rig_fov, e)
		_shown_fov = fov
		b = transform.basis
	if ortho:
		projection = PROJECTION_ORTHOGONAL
		size = 2.0 * dist * tan(deg_to_rad(fov) * 0.5)
	elif projection != PROJECTION_PERSPECTIVE:
		projection = PROJECTION_PERSPECTIVE
	if shake > 0.0:
		h_offset = _rng.randf_range(-shake, shake) * 0.02 * dist / 30.0
		v_offset = _rng.randf_range(-shake, shake) * 0.02 * dist / 30.0
	else:
		h_offset = 0.0
		v_offset = 0.0
	view_offset = base_offset
	if snap_h > 0.0:
		# world units per world pixel at the target's distance; snap the eye along the screen's right and up axes
		var k := 2.0 * dist * tan(deg_to_rad(fov) * 0.5) / snap_h
		var rx := transform.origin.dot(b.x) / k
		var ry := transform.origin.dot(b.y) / k
		var fx := rx - roundf(rx)
		var fy := ry - roundf(ry)
		transform.origin -= b.x * (fx * k) + b.y * (fy * k)
		# the snapped eye shifted the image by (+fx, -fy) world pixels: slide it back on screen
		view_offset = base_offset + Vector2(-fx, fy) * view_scale
	if snap_rect:
		snap_rect.position = view_offset


static func to3d(p: Vector2, h := 0.0) -> Vector3:
	return Vector3(p.x / U, h, p.y / U)


## A sim point (on the ground, `lift` sim px above it) on screen.
func screen_of(p: Vector2, lift := 0.0) -> Vector2:
	return unproject_position(to3d(p, lift / U + Terrain3D.ground_y(p.x / U, p.y / U))) * view_scale + view_offset


## Screen pixels per sim px around a sim point (for sizing overlay drawings like the world they sit on).
func px_per_sim(p: Vector2) -> float:
	var a := screen_of(p)
	var b := screen_of(p + Vector2(16, 0))
	return maxf(0.05, a.distance_to(b) / 16.0)


## The sim point on the ground under a screen point.
func ground_at(screen_p: Vector2) -> Vector2:
	var sp := (screen_p - view_offset) / view_scale
	var o := project_ray_origin(sp)
	var d := project_ray_normal(sp)
	if absf(d.y) < 1e-5:
		return Vector2(o.x, o.z) * U
	var k := -o.y / d.y
	var hit := o + d * k
	# the ground has hills: step along the ray to where it meets them (a few fixed-point steps; level ground needs none)
	for it in 4:
		var gy := Terrain3D.ground_y(hit.x, hit.z)
		if absf(hit.y - gy) < 0.002:
			break
		k = (gy - o.y) / d.y
		hit = o + d * k
	return Vector2(hit.x, hit.z) * U


## Frame the sim rectangle `r` inside the screen rectangle `view`: the shortest distance at which all four corners
## fit, with the rectangle's centre at the view's centre.
func fit(r: Rect2, view: Rect2) -> void:
	var c := r.get_center()
	target = to3d(c)
	solving = true
	if blending():
		fov = _rig_fov
	var lo := 3.0
	var hi := 260.0
	for it in 22:
		dist = (lo + hi) * 0.5
		apply()
		_recenter(c, view.get_center())
		if _fits(r, view):
			hi = dist
		else:
			lo = dist
	dist = hi
	apply()
	_recenter(c, view.get_center())
	solving = false


func _fits(r: Rect2, view: Rect2) -> bool:
	for q in [r.position, Vector2(r.end.x, r.position.y), Vector2(r.position.x, r.end.y), r.end]:
		if is_position_behind(to3d(q)) or not view.grow(1.0).has_point(screen_of(q)):
			return false
	return true


## Move the target on the ground so that sim point `c` lands on screen point `want` (two Newton steps on a 2x2).
func _recenter(c: Vector2, want: Vector2) -> void:
	for it in 3:
		var s0 := screen_of(c)
		var err := want - s0
		if err.length() < 0.5:
			return
		var e := 0.5
		target.x += e
		apply()
		var sx := screen_of(c) - s0
		target.x -= e
		target.z += e
		apply()
		var sz := screen_of(c) - s0
		target.z -= e
		var det := sx.x * sz.y - sx.y * sz.x
		if absf(det) < 1e-6:
			apply()
			return
		var ax := (err.x * sz.y - err.y * sz.x) / det
		var az := (sx.x * err.y - sx.y * err.x) / det
		target.x += ax * e
		target.z += az * e
		apply()
