class_name DeckRender
extends Node2D
## Draws every troop of every squad (up to a visual cap per squad, with a count badge for the rest) through one
## MultiMesh per sprite strip. Squads are clusters on their tile (allies) or on their lane (enemies).

const STRIDE := 16
const CAP := 64  # troops drawn per squad; the badge shows the true number
var T := 56.0
var mmis := {}  # sheet path -> MultiMeshInstance2D
var caps := {}
var frames := {}
var anim_t := 0.0
static var _shader: Shader


func _mmi(path: String) -> MultiMeshInstance2D:
	if mmis.has(path):
		return mmis[path]
	if _shader == null:
		_shader = load("res://shaders/unit_mm.gdshader")
	var tex: Texture2D = UIKit.lit_tex(path) if ResourceLoader.exists(path) else UIKit.tex("res://assets/gen/units/bog_lurker.png")
	var raw: Texture2D = UIKit.tex(path) if ResourceLoader.exists(path) else UIKit.tex("res://assets/gen/units/bog_lurker.png")
	var size := float(raw.get_height())
	var mi := MultiMeshInstance2D.new()
	mi.texture = tex
	mi.multimesh = UnitRender._make_mm(UnitRender._quad(Vector2(size, size), false))
	var mat := ShaderMaterial.new()
	mat.shader = _shader
	frames[path] = int(round(float(raw.get_width()) / size))
	mat.set_shader_parameter("frames", float(frames[path]))
	mi.material = mat
	mi.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mi.set_meta("size", size)
	add_child(mi)
	mmis[path] = mi
	caps[path] = 0
	return mi


## squads: [{sprite, tint, x, y, troops, team, atk (0..), moving, flash}]
func draw_squads(squads: Array, delta: float) -> void:
	anim_t += delta
	var bufs := {}
	var counts := {}
	for s in squads:
		var n := mini(int(s["troops"]), CAP)
		if n <= 0:
			continue
		var path: String = s["sprite"]
		var mi := _mmi(path)
		var sz: float = mi.get_meta("size")
		if not bufs.has(path):
			bufs[path] = PackedFloat32Array()
			counts[path] = 0
		var cols := int(ceil(sqrt(float(n))))
		var cell := (T - 10.0) / cols
		var sc := clampf(cell / (sz * 0.7), 0.35, 1.6)
		var cx := float(s["x"]) * T + T * 0.5
		var cy := float(s["y"]) * T + T * 0.5
		var tn: Array = s.get("tint", [1, 1, 1])
		var col := Color(float(tn[0]), float(tn[1]), float(tn[2]))
		if int(s["team"]) == 1:
			col = col * Color(1.0, 0.82, 0.82)
		var face := 1.0 if int(s["team"]) == 0 else -1.0
		var b: PackedFloat32Array = bufs[path]
		var start := b.size()
		b.resize(start + n * STRIDE)
		for i in n:
			var gx := i % cols
			var gy := i / cols
			var jx := sin(i * 12.9898 + float(s["x"]) * 3.1) * cell * 0.18
			var jy := cos(i * 78.233 + float(s["y"]) * 1.7) * cell * 0.18
			var px := cx + (gx - (cols - 1) / 2.0) * cell + jx
			var py := cy + (gy - (cols - 1) / 2.0) * cell + jy + cell * 0.4
			var fr := 0
			if float(s.get("atk", 0.0)) > 0.0:
				fr = 4 + int(anim_t * 8.0 + i) % 2
			elif s.get("moving", false):
				fr = 2 + int(anim_t * 7.0 + i) % 2
			else:
				fr = int(anim_t * 2.0 + i * 0.37) % 2
			var o := start + i * STRIDE
			b[o] = sc
			b[o + 3] = roundf(px)
			b[o + 5] = sc
			b[o + 7] = roundf(py)
			b[o + 8] = col.r
			b[o + 9] = col.g
			b[o + 10] = col.b
			b[o + 11] = 1.0
			b[o + 12] = float(mini(fr, int(frames[path]) - 1))
			b[o + 13] = face
			b[o + 14] = float(s.get("flash", 0.0))
		bufs[path] = b
		counts[path] = int(counts[path]) + n
	for path in mmis:
		var mi: MultiMeshInstance2D = mmis[path]
		var n2: int = int(counts.get(path, 0))
		if n2 > int(caps[path]):
			caps[path] = n2 + 64
			mi.multimesh.instance_count = int(caps[path])
		mi.multimesh.visible_instance_count = n2
		if n2 > 0:
			var b2: PackedFloat32Array = bufs[path]
			b2.resize(int(caps[path]) * STRIDE)
			mi.multimesh.buffer = b2
