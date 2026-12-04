class_name GlobeWorld
extends RefCounted
## The conquest globe's low-poly world (GlobeView draws it): a faceted icosphere built from tools/gen_globe.py's relief
## map (assets/gen/globe/relief.png: colour, and in the alpha the height: sea below 128, land and ranges above), each
## corner raised to the ground's height there and each facet flat in the colour under its middle. Built once, cached.
## (Its own script, free of the autoloads, so the tests can build and measure it.)

const FREQ := 40             # the icosphere's frequency: each of its 20 faces cut into FREQ^2 facets (32000 in all)
const LAND := 0.008          # the land stands this far above the sea (the globe's radius is 1)
const RELIEF := 0.045        # and the highest ranges this much more

static var _globe_mesh: ArrayMesh
static var _rel := PackedByteArray()  # the relief map's RGBA bytes
static var _rw := 0
static var _rh := 0


## A direction from the globe's centre for a latitude and longitude (degrees): +Z at (0, 0), +Y the north pole.
static func to3(lat: float, lon: float) -> Vector3:
	var la := deg_to_rad(lat)
	var lo := deg_to_rad(lon)
	return Vector3(cos(la) * sin(lo), sin(la), cos(la) * cos(lo))


static func _relief() -> void:
	if _rw > 0:
		return
	var tex: Texture2D = load("res://assets/gen/globe/relief.png")
	var img := tex.get_image() if tex else null
	if img == null:
		_rw = 1
		_rh = 1
		_rel = PackedByteArray([40, 80, 140, 1])
		return
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	_rw = img.get_width()
	_rh = img.get_height()
	_rel = img.get_data()


## The relief map's cell under a direction from the globe's centre (byte offset of its RGBA).
static func _cell(d: Vector3) -> int:
	var lat := asin(clampf(d.y, -1.0, 1.0))
	var lon := atan2(d.x, d.z)
	var x := clampi(int((lon / TAU + 0.5) * _rw), 0, _rw - 1)
	var y := clampi(int((0.5 - lat / PI) * _rh), 0, _rh - 1)
	return (y * _rw + x) * 4


## The ground's distance from the globe's centre in a direction: 1 on the sea, higher on land and in the ranges.
static func surface(d: Vector3) -> float:
	_relief()
	return _height(_rel[_cell(d.normalized()) + 3])


static func _height(a: int) -> float:
	return 1.0 + LAND + RELIEF * (a - 128) / 127.0 if a >= 128 else 1.0


## The faceted Earth: an icosphere of frequency FREQ, each corner raised to the ground's height there and each facet
## flat in the colour under its middle (the sea's facets lighter where they climb to a coast: the shallows). Built once.
static func mesh() -> ArrayMesh:
	if _globe_mesh:
		return _globe_mesh
	_relief()
	var g := (1.0 + sqrt(5.0)) / 2.0
	var IV := [Vector3(-1, g, 0), Vector3(1, g, 0), Vector3(-1, -g, 0), Vector3(1, -g, 0), Vector3(0, -1, g),
		Vector3(0, 1, g), Vector3(0, -1, -g), Vector3(0, 1, -g), Vector3(g, 0, -1), Vector3(g, 0, 1), Vector3(-g, 0, -1),
		Vector3(-g, 0, 1)]
	var IF := [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6],
		[7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7],
		[9, 8, 1]]
	var n := FREQ
	var nv := 20 * n * n * 3
	var pos := PackedVector3Array()
	var nrm := PackedVector3Array()
	var col := PackedColorArray()
	pos.resize(nv)
	nrm.resize(nv)
	col.resize(nv)
	var np := (n + 1) * (n + 2) / 2
	var off := PackedInt32Array()
	off.resize(n + 2)
	for i in n + 2:
		off[i] = i * (n + 1) - i * (i - 1) / 2  # where row i of the triangle grid starts
	var P := PackedVector3Array()
	P.resize(np)
	var land := PackedByteArray()
	land.resize(np)
	var shallow := Color(0.38, 0.66, 0.8)
	var o := 0
	for fc in IF:
		var A: Vector3 = IV[fc[0]]
		var B: Vector3 = IV[fc[1]]
		var C: Vector3 = IV[fc[2]]
		for i in n + 1:
			for j in n + 1 - i:
				var d := (A * (n - i - j) + B * i + C * j).normalized()
				var a := _rel[_cell(d) + 3]
				land[off[i] + j] = 1 if a >= 128 else 0
				P[off[i] + j] = d * _height(a)
		for i in n:
			for j in n - i:
				for k in 2:
					var ia := off[i] + j
					var ib := off[i + 1] + j
					var ic := off[i] + j + 1
					if k == 1:
						if j >= n - i - 1:
							continue
						ia = off[i + 1] + j
						ib = off[i + 1] + j + 1
					var pa := P[ia]
					var pb := P[ib]
					var pc := P[ic]
					var m := (pa + pb + pc).normalized()
					var fn := (pb - pa).cross(pc - pa)
					if fn.dot(m) > 0.0:  # (Godot's front faces wind clockwise, seen from outside)
						var sw := pb
						pb = pc
						pc = sw
					else:
						fn = -fn
					fn = fn.normalized()
					var c2 := _cell(m)
					var cc := Color8(_rel[c2], _rel[c2 + 1], _rel[c2 + 2])
					if _rel[c2 + 3] < 128 and land[ia] + land[ib] + land[ic] > 0:
						cc = cc.lerp(shallow, 0.35)  # the shallows climbing to the shore
					var hsh := ((ia * 7919 + o * 104729) >> 3) & 255
					cc = cc.lightened(0.05 * hsh / 255.0) if hsh & 1 else cc.darkened(0.05 * hsh / 255.0)
					pos[o] = pa
					pos[o + 1] = pb
					pos[o + 2] = pc
					nrm[o] = fn
					nrm[o + 1] = fn
					nrm[o + 2] = fn
					col[o] = cc
					col[o + 1] = cc
					col[o + 2] = cc
					o += 3
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = pos
	arr[Mesh.ARRAY_NORMAL] = nrm
	arr[Mesh.ARRAY_COLOR] = col
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_globe_mesh = am
	return am
