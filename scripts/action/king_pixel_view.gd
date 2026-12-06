class_name KingPixelView
extends SubViewport
## The 3D general (King3D) as a pixel-art sprite: rendered small into this viewport (an orthographic camera, his own
## little world) and shown through shaders/king_pixel.gdshader (crisp pixels, light in soft bands, rich colour and a
## one-pixel outline in a deep shade of what it borders); the King creator shows the same render smooth (rect(..., true)). The village and the camp use it; the
## battle draws him with the rest of the army in the battlefield's own pixel render.
## Put it in the tree (as a child of whatever shows it) and show `get_texture()` with `pixel_material()`.

var crowd: ModelCrowd
var cam: Camera3D
var key := ""
var clip := Units3D.IDLE
var yaw := 0.45  # three-quarters toward the camera (the model faces +Z)
var spin := 0.0  # radians per second (0 = still)
static var _mat: ShaderMaterial


## res: pixels of the render; frame: how many world units of height it shows (the general is ~1.5 tall).
func _init(res := Vector2i(80, 100), frame := 2.3) -> void:
	size = res
	transparent_bg = true
	own_world_3d = true
	render_target_update_mode = SubViewport.UPDATE_ALWAYS
	msaa_3d = Viewport.MSAA_DISABLED
	var env := Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.6, 0.68)
	env.ambient_light_energy = 0.9
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(deg_to_rad(-48), deg_to_rad(35), 0)
	sun.light_energy = 1.05
	add_child(sun)
	cam = Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = frame
	var pitch := deg_to_rad(14.0)
	var c := Vector3(0, frame * 0.42, 0)
	cam.position = c + Vector3(0, sin(pitch), cos(pitch)) * 6.0
	cam.rotation = Vector3(-pitch, 0, 0)
	add_child(cam)
	crowd = ModelCrowd.new()
	crowd.shadows = false
	add_child(crowd)


## The canvas material that makes the render pixel art.
static func pixel_material() -> ShaderMaterial:
	if _mat == null:
		_mat = ShaderMaterial.new()
		_mat.shader = load("res://shaders/king_pixel.gdshader")
	return _mat


func show_look(db: DataDB, k: Dictionary) -> void:
	key = King3D.key(db, k)
	_refill()


func set_clip(c: int) -> void:
	clip = c
	_refill()


func _refill() -> void:
	crowd.clear()
	if key != "":
		crowd.add(key, Vector3.ZERO, yaw, 1.0, clip, Color.WHITE, 0.0)


func turn(d: float) -> void:
	yaw = wrapf(yaw + d, -PI, PI)
	for it in crowd.items:
		it["yaw"] = yaw


func _process(delta: float) -> void:
	if spin != 0.0:
		turn(spin * delta)


## A TextureRect showing a view (the view goes inside it), sized `px` screen pixels per render pixel. smooth: the
## low-poly model as it is (antialiased, linear filtering, no pixel shader), as the King creator shows him.
static func rect(view: KingPixelView, px := 3.0, smooth := false) -> TextureRect:
	var tr := TextureRect.new()
	tr.add_child(view)
	tr.texture = view.get_texture()
	if smooth:
		view.msaa_3d = Viewport.MSAA_4X
		tr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	else:
		tr.material = pixel_material()
		tr.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	tr.custom_minimum_size = Vector2(view.size) * px
	return tr
