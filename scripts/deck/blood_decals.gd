class_name BloodDecals
extends Node3D
## The battle's blood, laid ON the ground rather than in it: thin sheets that copy the terrain mesh's own triangles a
## hair above it (so they follow every hill), drawn after the ground with their own shader (a darker rim where a stain
## meets the dirt, a wet sheen on the pools), so from the low shoulder camera the blood reads over the painted ground,
## the road paint and the short grass instead of sinking into them.
##
## The sheets come in chunks (CH world units square) and a chunk is only drawn once blood has landed in it, so a clean
## field costs nothing and a bloody one only the patches that are bloody. The colour itself is StainLayer's texture
## (painted once, never cleared): this only shows it. One per map (rebuilt with the terrain), reset per battle.

const CH := 10.0  # chunk size (world units: few enough draws on a phone, little blank ground in each)
const LIFT := 0.035  # how far above the ground the sheet floats (world units; a man is about one unit tall)

var mat: ShaderMaterial
var _chunks := {}  # Vector2i -> MeshInstance3D
var _shown := 0
var _u := 11.5
var _map := Vector2.ONE


## Build the sheets over the map (world units) from the terrain's own grid.
func build(ter: Terrain3D, map_size: Vector2, u: float) -> void:
	_u = u
	_map = map_size
	for c in get_children():
		c.queue_free()
	_chunks.clear()
	_shown = 0
	if mat == null:
		mat = ShaderMaterial.new()
		mat.shader = load("res://shaders/blood_decal.gdshader")
	mat.set_shader_parameter("map_size", map_size)
	mat.set_shader_parameter("lift", LIFT)
	mat.set_shader_parameter("fancy", Gfx.level() > Gfx.LOW)
	var xs := ter.xs
	var zs := ter.zs
	var nx := xs.size()
	if nx < 2 or zs.size() < 2:
		return
	# triangles per chunk, exactly as Terrain3D.build splits its cells (same diagonals, same heights)
	var V := {}
	var N := {}
	for j in zs.size() - 1:
		if zs[j + 1] <= 0.0 or zs[j] >= map_size.y:
			continue
		for i in nx - 1:
			if xs[i + 1] <= 0.0 or xs[i] >= map_size.x:
				continue
			var key := Vector2i(int(floor((xs[i] + xs[i + 1]) * 0.5 / CH)), int(floor((zs[j] + zs[j + 1]) * 0.5 / CH)))
			if not V.has(key):
				V[key] = []
				N[key] = []
			var p00 := Vector3(xs[i], ter.hs[j * nx + i], zs[j])
			var p10 := Vector3(xs[i + 1], ter.hs[j * nx + i + 1], zs[j])
			var p01 := Vector3(xs[i], ter.hs[(j + 1) * nx + i], zs[j + 1])
			var p11 := Vector3(xs[i + 1], ter.hs[(j + 1) * nx + i + 1], zs[j + 1])
			var tris: Array = [[p00, p11, p10], [p00, p01, p11]] if (i + j) % 2 == 0 else [[p00, p01, p10], [p10, p01, p11]]
			for tr in tris:
				var a: Vector3 = tr[0]
				var b: Vector3 = tr[2]
				var c: Vector3 = tr[1]
				var n := (b - a).cross(c - a).normalized()
				if n.y < 0.0:
					n = -n
				for v in [a, b, c]:
					(V[key] as Array).append(v)
					(N[key] as Array).append(n)
	for key in V:
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = PackedVector3Array(V[key])
		arr[Mesh.ARRAY_NORMAL] = PackedVector3Array(N[key])
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		var mi := MeshInstance3D.new()
		mi.mesh = m
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visible = false
		add_child(mi)
		_chunks[key] = mi


## A new battle: a clean field, this battle's blood texture.
func reset(tex: Texture2D) -> void:
	mat.set_shader_parameter("stain_tex", tex)
	for k in _chunks:
		(_chunks[k] as MeshInstance3D).visible = false
	_shown = 0


## Blood landed around sim point p (within r sim px): show the chunks it touches.
func mark(p: Vector2, r: float) -> void:
	var a := Vector2i(int(floor((p.x - r) / _u / CH)), int(floor((p.y - r) / _u / CH)))
	var b := Vector2i(int(floor((p.x + r) / _u / CH)), int(floor((p.y + r) / _u / CH)))
	for cz in range(a.y, b.y + 1):
		for cx in range(a.x, b.x + 1):
			var mi: MeshInstance3D = _chunks.get(Vector2i(cx, cz))
			if mi and not mi.visible:
				mi.visible = true
				_shown += 1


## How many chunks are drawn (tests, the benchmark).
func shown() -> int:
	return _shown


func tint(c: Color) -> void:
	if mat:
		mat.set_shader_parameter("live_tint", Vector3(c.r, c.g, c.b))
