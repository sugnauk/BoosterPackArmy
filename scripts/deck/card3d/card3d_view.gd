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
var vp: SubViewport


static func available() -> bool:
	if Engine.has_meta("headless_test") or DisplayServer.get_name() == "headless":
		return false
	# (not in the browser: its extra 3D viewports and face bakes are the riskiest load on a phone's WebGL; the flat
	# card shows instead)
	if OS.has_feature("web"):
		return false
	return Gfx.level() > Gfx.LOW


## A view for card c whose card shows at rect (screen space, the size the flat card would have).
func setup(c: Dictionary, rect: Rect2, stack := {}) -> Card3DView:
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_PASS
	var mg := MARGIN * (1.35 if Card3D.shadowbox_of(c) != "" else 1.0)  # (a Layered card pops out past its edges)
	var sz := (rect.size * mg).round()
	custom_minimum_size = sz
	size = sz
	position = (rect.get_center() - sz / 2.0).round()
	vp = SubViewport.new()
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.msaa_3d = Viewport.MSAA_2X
	vp.size = Vector2i(sz)
	add_child(vp)
	var cam := Camera3D.new()
	cam.fov = 30.0
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.position = Vector3(0, 0, Card3D.H * mg / (2.0 * tan(deg_to_rad(15.0))))
	vp.add_child(cam)
	card3d = Card3D.new()
	card3d.stack = stack  # its face shows the stack's power
	# bake the face at about the size it shows (sharper text on a big zoom), 240x336 at the least
	card3d.face_k = clampf(rect.size.y / 84.0, 4.0, 8.0)
	vp.add_child(card3d.setup(c))
	card3d.set_light(LIGHT)
	card3d.bake_face()
	return self


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion or e is InputEventScreenDrag:
		card3d.aim = (e.position / size - Vector2(0.5, 0.5)) * MARGIN


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT and card3d:
		card3d.aim = Vector2.INF
