class_name Card3DView
extends SubViewportContainer
## One 3D card (Card3D) on screen, for the places a single card has the stage: the pack reveal's spotlight and the
## card inspector's zoom. Full effects (the window's depth, the foil, the tier edges) on this one card only; grids, the
## board and the hand keep the flat 2D cards. Its own small world: a SubViewport with a camera; the card turns toward
## the pointer (or sways when left alone). Where 3D is off (the Low graphics preset, headless runs and tests) callers
## keep the flat card: check available() first.

const MARGIN := 1.3      # the view is this much bigger than the card, so it has room to turn
const LIGHT := Vector3(-0.5, 0.7, 0.8)

var card3d: Card3D
## The card has really been drawn (its face baked and a couple of frames out): a showing's clock starts from here, never
## from its creation (building it can hold up a frame or two, most of all the first one on the web).
signal shown
var is_shown := false
var ss := 1.0  # how many times its size it renders at (drawn scaled down by it)
var vp: SubViewport


static func available() -> bool:
	if Engine.has_meta("headless_test") or DisplayServer.get_name() == "headless":
		return false
	return Gfx.level() > Gfx.LOW  # (the Low preset, phones included, keeps the flat card)


## A view for card c whose card shows at rect (screen space, the size the flat card would have).
## ss_min: render at least this many times its size (a card that will be shown bigger stays crisp when it is).
func setup(c: Dictionary, rect: Rect2, stack := {}, ss_min := 1.0) -> Card3DView:
	mouse_filter = Control.MOUSE_FILTER_PASS
	var sz := (rect.size * MARGIN).round()
	# rendered at SS times its size (and the screen's pixel ratio) and drawn scaled down: crisp text and edges, still or
	# moving (a big card on a dense screen stays under 1600 px)
	var ss := clampf(maxf(1.0, DisplayServer.screen_get_scale()) * 1.5, 1.5, 3.0)
	ss = minf(maxf(ss, ss_min), maxf(1.0, 1600.0 / maxf(1.0, sz.y)))
	self.ss = ss
	stretch = false
	custom_minimum_size = sz
	size = (sz * ss).round()
	scale = Vector2.ONE / ss
	position = (rect.get_center() - sz / 2.0).round()
	vp = SubViewport.new()
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.msaa_3d = Viewport.MSAA_2X
	vp.size = Vector2i((sz * ss).round())
	add_child(vp)
	var cam := Camera3D.new()
	cam.fov = 30.0
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.position = Vector3(0, 0, Card3D.H * MARGIN / (2.0 * tan(deg_to_rad(15.0))))
	vp.add_child(cam)
	card3d = Card3D.new()
	card3d.stack = stack  # its face shows the stack's power
	# bake the face at about the size it shows (sharper text on a big zoom), 240x336 at the least
	card3d.face_k = clampf(rect.size.y * ss / 84.0, 4.0, 12.0)
	# its diorama renders at the card's own size on screen in device pixels, a little over (crisp, never upscaled)
	card3d.dio_h = clampi(int(rect.size.y * ss), 360, 1200)
	vp.add_child(card3d.setup(c))
	card3d.set_light(LIGHT)
	card3d.baked.connect(_on_baked, CONNECT_ONE_SHOT)
	card3d.bake_face()
	return self


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion or e is InputEventScreenDrag:
		card3d.aim = (e.position / size - Vector2(0.5, 0.5)) * MARGIN


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT and card3d:
		card3d.aim = Vector2.INF


func _on_baked() -> void:
	for i in 2:
		await RenderingServer.frame_post_draw
	if is_instance_valid(self):
		is_shown = true
		shown.emit()
