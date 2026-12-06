class_name Props3D
extends RefCounted
## The low-poly battlefield props (trees, rocks, tents, banners, debris, the placement board's plots), baked by
## tools/import_props3d.py from the procedural kit in design/models3d/props/ into one compact file
## (assets/gen/props3d/props.p3d) and an index (props3d.json). Each prop becomes a flat-shaded, vertex-coloured
## ArrayMesh, drawn as one MultiMesh per kind with shaders/prop3d.gdshader.
## Vertex colour alpha carries the face's kind: 1 = a fixed colour, 0 = recoloured per instance (the grey is the shade:
## banners and tents in the army's colour, plinths in their company's, grass and rocks in the region's), 0.5 = emissive
## (sci-fi lights; a fire's flames are not in the mesh: its fire sites get scripts/deck/fire_fx.gd), 0.8 = a night light (lamp_* faces: windows, lanterns, searchlight lenses, lit at dusk and night).
## Per instance, INSTANCE_CUSTOM = (tint r, g, b, phase) (the phase drives sway, flicker and a small
## brightness variation).

const INDEX := "res://assets/gen/props3d/props3d.json"
const MAGIC := "P3D1"

static var _index := {}
static var _loaded := false
static var _meshes := {}
static var _shader: Shader
static var _raw := PackedByteArray()
static var _offsets := {}  # name -> byte offset of its record in the decompressed file
static var _cols: Array = []  # [Color (alpha = kind)]


static func index() -> Dictionary:
	if not _loaded:
		_loaded = true
		if FileAccess.file_exists(INDEX):
			var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(INDEX))
			if j is Dictionary:
				_index = j
				_read_file(str(_index.get("file", "")))
	return _index


static func available() -> bool:
	return not index().is_empty() and not _offsets.is_empty()


static func has(name: String) -> bool:
	return available() and _offsets.has(name)


static func info(name: String) -> Dictionary:
	return (index().get("props", {}) as Dictionary).get(name, {})


static func names_in(group: String) -> Array:
	return (index().get("groups", {}) as Dictionary).get(group, [])


static func _read_file(path: String) -> void:
	if path == "" or not FileAccess.file_exists(path):
		return
	var packed := FileAccess.get_file_as_bytes(path)
	if packed.is_empty():
		return
	_raw = packed.decompress_dynamic(-1, FileAccess.COMPRESSION_DEFLATE)
	if _raw.size() < 7 or _raw.slice(0, 4).get_string_from_ascii() != MAGIC:
		_raw = PackedByteArray()
		return
	var n := _raw.decode_u16(4)
	var nc := _raw.decode_u8(6)
	var o := 7
	_cols.clear()
	for k in nc:
		var kind := _raw[o + 3]
		_cols.append(Color8(_raw[o], _raw[o + 1], _raw[o + 2], [255, 0, 128, 204][mini(kind, 3)]))
		o += 4
	# walk the records once, noting where each prop starts
	for k in n:
		var ln := _raw[o]
		var name := _raw.slice(o + 1, o + 1 + ln).get_string_from_utf8()
		_offsets[name] = o
		o += 1 + ln
		var nv := _raw.decode_u16(o)
		var ni := _raw.decode_u32(o + 2)
		o += 6 + 24 + nv * 6 + nv * 3 + nv + ni * 2


## The prop's mesh (built once, then cached): {} when the library or the prop is missing.
static func mesh(name: String) -> ArrayMesh:
	if _meshes.has(name):
		return _meshes[name]
	if not has(name):
		return null
	var o: int = _offsets[name]
	o += 1 + _raw[o]
	var nv := _raw.decode_u16(o)
	var ni := _raw.decode_u32(o + 2)
	o += 6
	var lo := Vector3(_raw.decode_float(o), _raw.decode_float(o + 4), _raw.decode_float(o + 8))
	var hi := Vector3(_raw.decode_float(o + 12), _raw.decode_float(o + 16), _raw.decode_float(o + 20))
	o += 24
	var span := (hi - lo) / 65535.0
	var pos := PackedVector3Array()
	pos.resize(nv)
	var q := [0, 0, 0]
	var px := PackedInt32Array()
	px.resize(nv * 3)
	for a in 3:
		var acc := 0
		for i in nv:
			acc = (acc + _raw.decode_s16(o + i * 2)) & 0xFFFF
			px[i * 3 + a] = acc
		o += nv * 2
	for i in nv:
		pos[i] = lo + Vector3(px[i * 3] * span.x, px[i * 3 + 1] * span.y, px[i * 3 + 2] * span.z)
	var nrm := PackedVector3Array()
	nrm.resize(nv)
	for i in nv:
		nrm[i] = Vector3(_raw.decode_s8(o + i), _raw.decode_s8(o + nv + i), _raw.decode_s8(o + nv * 2 + i)).normalized()
	o += nv * 3
	var col := PackedColorArray()
	col.resize(nv)
	for i in nv:
		col[i] = _cols[_raw[o + i]]
	o += nv
	var idx := PackedInt32Array()
	idx.resize(ni)
	for i in range(0, ni, 3):  # glTF's counter-clockwise front faces -> Godot's clockwise
		idx[i] = _raw.decode_u16(o + i * 2)
		idx[i + 1] = _raw.decode_u16(o + i * 2 + 4)
		idx[i + 2] = _raw.decode_u16(o + i * 2 + 2)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = pos
	arr[Mesh.ARRAY_NORMAL] = nrm
	arr[Mesh.ARRAY_COLOR] = col
	arr[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_meshes[name] = m
	return m


static func shader() -> Shader:
	if _shader == null:
		_shader = load("res://shaders/prop3d.gdshader")
	return _shader


## A material for one prop kind: its wind sway and height (for the sway's falloff).
static func material(name: String) -> ShaderMaterial:
	var I := info(name)
	var mat := ShaderMaterial.new()
	mat.shader = shader()
	mat.set_shader_parameter("sway", float(I.get("sway", 0.0)))
	mat.set_shader_parameter("height", maxf(0.1, float(I.get("height", 1.0))))
	mat.set_shader_parameter("cloth", float(I.get("cloth", 0.0)))    # flags flap, tents breathe (their tinted cloth)
	mat.set_shader_parameter("billow", float(I.get("billow", 0.0)))
	return mat


## One MultiMesh of a prop. items: [Transform3D, Color tint (alpha = phase 0..1)]. Returns null when the prop is missing.
static func multimesh(name: String, items: Array, shadow := true) -> MultiMeshInstance3D:
	var m := mesh(name)
	if m == null or items.is_empty():
		return null
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.use_colors = true  # (white: the Compatibility renderer multiplies the vertex colour by the instance colour)
	mm.mesh = m
	mm.instance_count = items.size()
	for i in items.size():
		var it: Array = items[i]
		mm.set_instance_transform(i, it[0])
		mm.set_instance_custom_data(i, it[1])
		mm.set_instance_color(i, Color.WHITE)
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = material(name)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.name = name
	# its fires (a bonfire's, a brazier's, a torch's, a beacon's): the shared animated fire at each of its fire sites
	var fires := FireFX.batch(FireFX.prop_sites(name, items))
	if fires:
		mi.add_child(fires)
	return mi


static func clear_cache() -> void:
	_meshes.clear()
