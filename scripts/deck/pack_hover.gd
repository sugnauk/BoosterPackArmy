class_name PackHover
extends Node
## The trading-card feel for a pack thumbnail (PackArt.make): under the pointer the foil follows it, the hero leans
## out against the wrapper (parallax), and the pack leans toward the pointer and grows a little from its foot; it
## wiggles with a soft rustle as the pointer arrives, and squashes when pressed. Motion only: the art is untouched.
## Only rotation, scale and the hero's offset are written, so a container's layout of the pack is left alone.

const GROW := 0.06
const LEAN := 0.07

static var _rustle_at := -10.0  # one rustle at a time across every pack on screen

var art: Control
var hot: Control  # the control that takes the pointer (the tile's button, or the art itself)
var back_mat: ShaderMaterial
var pop: Control
var pop_home := Vector2.ZERO
var base_rot := 0.0
var base_scale := Vector2.ONE
var h := 0.0      # 0..1, eased toward 1 while the pointer is over the pack
var over := false
var wig := 0.0    # the wiggle left (1 on arrival, decays)
var squash := 0.0 # the press squash left
var tl := Vector2.ZERO
var t := 0.0
var _live := false  # this pack's transform is ours to write (else a layout or a tween owns it)


## Give `art` (a PackArt.make pack) the hover feel; `hot` takes the pointer (default: the art).
static func attach(art_: Control, hot_: Control = null) -> PackHover:
	var ph := PackHover.new()
	ph.name = "Hover"
	ph.art = art_
	ph.hot = hot_ if hot_ != null else art_
	art_.add_child(ph)
	return ph


func _ready() -> void:
	var b := art.get_node_or_null("Back") as CanvasItem
	if b:
		back_mat = b.material as ShaderMaterial
	pop = art.get_node_or_null("Pop") as Control
	if pop:
		pop_home = pop.position
	base_rot = art.rotation
	base_scale = art.scale
	if art.pivot_offset == Vector2.ZERO:
		art.pivot_offset = Vector2(art.size.x / 2.0, art.size.y)
	hot.mouse_entered.connect(_enter)
	hot.mouse_exited.connect(func(): over = false)
	hot.gui_input.connect(_input)
	set_process(false)


func _enter() -> void:
	over = true
	if not _live:
		base_rot = art.rotation
		base_scale = art.scale
	wig = 1.0
	_wake()
	var now := Time.get_ticks_msec() / 1000.0
	if now - _rustle_at > 0.25:
		_rustle_at = now
		Sound.sfx("pack_rustle", -16.0, 0.12, 1.15)


func _input(e: InputEvent) -> void:
	var down := (e is InputEventMouseButton and (e as InputEventMouseButton).pressed and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT) \
		or (e is InputEventScreenTouch and (e as InputEventScreenTouch).pressed)
	if down:
		if not _live:
			base_rot = art.rotation
			base_scale = art.scale
		squash = 1.0
		wig = maxf(wig, 0.6)
		_wake()


func _wake() -> void:
	_live = true
	set_process(true)


func _process(delta: float) -> void:
	if not is_instance_valid(art) or not art.is_visible_in_tree():
		return
	t += delta
	h = move_toward(h, 1.0 if over else 0.0, delta * (7.0 if over else 5.0))
	wig = maxf(0.0, wig - delta * 2.6)
	squash = maxf(0.0, squash - delta * 5.0)
	var want := Vector2.ZERO
	if over:
		var r := art.get_global_rect()
		var m := art.get_global_mouse_position()
		want = Vector2(clampf((m.x - r.get_center().x) / maxf(1.0, r.size.x * 0.5), -1.0, 1.0),
			clampf((m.y - r.get_center().y) / maxf(1.0, r.size.y * 0.5), -1.0, 1.0))
	tl = tl.lerp(want, minf(1.0, delta * 10.0))
	if back_mat:
		back_mat.set_shader_parameter("tilt", tl * h)
	if pop:
		pop.position = pop_home + tl * h * art.size.y * 0.03
	var g := 1.0 + GROW * h
	var sq := sin(squash * PI) * 0.08
	art.scale = base_scale * Vector2(g + sq * 0.6, g - sq)
	art.rotation = base_rot + tl.x * LEAN * h + sin(t * 26.0) * 0.06 * wig * wig
	if h <= 0.0 and wig <= 0.0 and squash <= 0.0 and tl.length() < 0.01:
		art.scale = base_scale
		art.rotation = base_rot
		if pop:
			pop.position = pop_home
		if back_mat:
			back_mat.set_shader_parameter("tilt", Vector2.ZERO)
		_live = false
		set_process(false)
