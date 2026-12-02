class_name GroundLayer
extends RefCounted
## The ground for every map (battlefield, village, field, raid): fill cells with terrain rows (RegionGen.TERRAINS, the
## same rows the old tilemaps used), then build() one sprite drawn by shaders/ground.gdshader with the generated
## swatches and decals (tools/gen_ground.py). Cells are 16x12, like the old TileMapLayer: cell (x, y) covers
## (x * 16, y * 12).

const CELL := Vector2(16, 12)
var cell := CELL  # 16x16 for a top-down ground (the 3D battlefield)
var res := 1  # texels per px: 2 draws the HD swatches and decals (the 3D battlefield; the sprite must be scaled by 1/res)

var x0 := 0
var y0 := 0
var w := 0
var h := 0
var data := PackedByteArray()

static var _meta: Dictionary = {}


func _init(x0_: int, y0_: int, w_: int, h_: int, fill := 0, cell_ := CELL) -> void:
	cell = cell_
	x0 = x0_
	y0 = y0_
	w = w_
	h = h_
	data.resize(w * h)
	data.fill(fill)


func set_cell(x: int, y: int, row: int) -> void:
	var lx := x - x0
	var ly := y - y0
	if lx >= 0 and ly >= 0 and lx < w and ly < h:
		data[ly * w + lx] = row


static func meta() -> Dictionary:
	if _meta.is_empty():
		var f := FileAccess.open("res://assets/gen/ground/ground.json", FileAccess.READ)
		_meta = JSON.parse_string(f.get_as_text()) if f else {}
	return _meta


func build(seed_ := 0) -> Sprite2D:
	var M := meta()
	var img := Image.create_from_data(w, h, false, Image.FORMAT_R8, data)
	var s := Sprite2D.new()
	s.texture = ImageTexture.create_from_image(img)
	s.centered = false
	s.scale = cell
	s.position = Vector2(x0, y0) * cell
	s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/ground.gdshader")
	mat.set_shader_parameter("idx", s.texture)
	var hd: bool = res > 1 and M.has("hd")
	var sfx := "_hd" if hd else ""
	mat.set_shader_parameter("swatches", UIKit.tex("res://assets/gen/ground/swatches%s.png" % sfx))
	mat.set_shader_parameter("decals", UIKit.tex("res://assets/gen/ground/decals%s.png" % sfx))
	mat.set_shader_parameter("res", float(res if hd else 1))
	mat.set_shader_parameter("map_px", Vector2(w, h) * cell * float(res if hd else 1))
	mat.set_shader_parameter("cell_px", cell)
	mat.set_shader_parameter("cells", Vector2(w, h))
	mat.set_shader_parameter("seed", float(seed_ % 997))
	var dens := PackedFloat32Array()
	var cnt := PackedFloat32Array()
	dens.resize(16)
	cnt.resize(16)
	var D: Array = M.get("density", [])
	var C: Array = M.get("count", [])
	for i in mini(16, D.size()):
		dens[i] = float(D[i])
		cnt[i] = float(C[i])
	mat.set_shader_parameter("dens", dens)
	mat.set_shader_parameter("dcount", cnt)
	var MS: Dictionary = M["hd"] if hd else M
	if MS.has("swatch"):
		mat.set_shader_parameter("swatch", Vector2(MS["swatch"][0], MS["swatch"][1]))
		mat.set_shader_parameter("decal", Vector2(MS["decal"][0], MS["decal"][1]))
	s.material = mat
	return s
