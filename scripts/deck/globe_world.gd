class_name GlobeWorld
extends RefCounted
## The conquest globe's low-poly world (GlobeView draws it): a faceted icosphere built from tools/gen_globe.py's relief
## map (assets/gen/globe/relief.png: colour, and in the alpha the height: sea below 128, land and ranges above), each
## corner raised to the ground's height there and each facet flat in the colour under its middle.
## It comes in levels of detail (LEVELS): the coarsest is built at once when the globe first opens and shows it whole;
## the finer ones are built a few milliseconds a frame after that (build) and shown as you close in, so the facets stay
## about the same size on screen. Each level is 20 meshes, one per face of the icosahedron, so the camera only draws
## the faces in view. The heights a level stands on are the relief's, box-filtered to its facets' size (SMOOTH), so the
## ranges rise as ridges, not lone spikes. Built once, cached for the session.
## (Its own script, free of the autoloads, so the tests can build and measure it.)

const LEVELS := [40, 80, 160]  # the icosphere's frequency per level: each of its 20 faces cut into F^2 facets
const SMOOTH := [3, 2, 1]      # each level's heights: the relief halved (box-filtered) this many times
const FINE := [3.3, 2.1]       # zoomed closer than these (the camera's distance from the centre), the next level shows
const FACE_R := 0.6524        # a face's corners lie this far (radians) from its middle
const FREQ := 40               # the coarsest level (32000 facets), shown far out and built at once
const LAND := 0.008            # the land stands this far above the sea (the globe's radius is 1)
const RELIEF := 0.045          # and the highest ranges this much more
const G1 := 1.618033988749895  # the golden ratio: the icosahedron's corners
const IV := [Vector3(-1, G1, 0), Vector3(1, G1, 0), Vector3(-1, -G1, 0), Vector3(1, -G1, 0), Vector3(0, -1, G1),
	Vector3(0, 1, G1), Vector3(0, -1, -G1), Vector3(0, 1, -G1), Vector3(G1, 0, -1), Vector3(G1, 0, 1), Vector3(-G1, 0, -1),
	Vector3(-G1, 0, 1)]
const IF := [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6],
	[7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7],
	[9, 8, 1]]

# (No initial values: set up on first use, so nothing hangs on the static initialisers having run.)
static var _rel: PackedByteArray  # the relief map's RGBA bytes
static var _rw: int
static var _rh: int
static var _hm: Array             # the heights halved k times: [bytes (RGBA), width, height] per k
static var _levels                # frequency -> its 20 face meshes (null until built)
static var _job                   # the face being built a step at a time
static var _inv: Array            # per face: the basis taking a direction to its barycentric weights
# the face being built: its corners (on the ground), which are land, and its facets' arrays so far
static var _off: PackedInt32Array
static var _P: PackedVector3Array
static var _land: PackedByteArray
static var _pos: PackedVector3Array
static var _nrm: PackedVector3Array
static var _col: PackedColorArray
static var _o: int


## A direction from the globe's centre for a latitude and longitude (degrees): +Z at (0, 0), +Y the north pole.
static func to3(lat: float, lon: float) -> Vector3:
	var la := deg_to_rad(lat)
	var lo := deg_to_rad(lon)
	return Vector3(cos(la) * sin(lo), sin(la), cos(la) * cos(lo))


static func _relief() -> void:
	if typeof(_rw) == TYPE_INT and _rw > 0:
		return
	var tex: Texture2D = load("res://assets/gen/globe/relief.png")
	var img := tex.get_image() if tex else null
	if img == null:
		img = Image.create(2, 1, false, Image.FORMAT_RGBA8)
		img.fill(Color8(40, 80, 140, 1))
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	_rw = img.get_width()
	_rh = img.get_height()
	_rel = img.get_data()
	_hm = []
	var im := img.duplicate() as Image
	for k in 4:
		_hm.append([im.get_data(), im.get_width(), im.get_height()])
		if im.get_width() > 2 and im.get_height() > 2:
			im.shrink_x2()  # (a 2x2 box average, alpha too)
	_inv = []
	for fc in IF:
		_inv.append(Basis(IV[fc[0]], IV[fc[1]], IV[fc[2]]).inverse())


## The relief map's cell under a direction from the globe's centre (byte offset of its RGBA).
static func _cell(d: Vector3) -> int:
	var lat := asin(clampf(d.y, -1.0, 1.0))
	var lon := atan2(d.x, d.z)
	var x := clampi(int((lon / TAU + 0.5) * _rw), 0, _rw - 1)
	var y := clampi(int((0.5 - lat / PI) * _rh), 0, _rh - 1)
	return (y * _rw + x) * 4


## The height byte (alpha) of the relief halved k times, bilinear between its cells, at a point of the map (0..1
## east from the date line, 0..1 south from the north pole).
static func _alpha(mx: float, my: float, k: int) -> float:
	var M: Array = _hm[k]
	var B: PackedByteArray = M[0]
	var w: int = M[1]
	var h: int = M[2]
	var u := mx * w - 0.5
	var v := clampf(my * h - 0.5, 0.0, h - 1.001)
	var x0 := floori(u)
	var y0 := int(v)
	var fx := u - x0
	var fy := v - y0
	var xa := posmod(x0, w)
	var xb := posmod(x0 + 1, w)
	var ra := y0 * w
	var rb := ra + w
	var top := lerpf(B[(ra + xa) * 4 + 3], B[(ra + xb) * 4 + 3], fx)
	var bot := lerpf(B[(rb + xa) * 4 + 3], B[(rb + xb) * 4 + 3], fx)
	return lerpf(top, bot, fy)


## The ground's distance from the centre at a corner of a level's mesh: 1 on the sea (where the map is sea), and on
## land the smoothed height (never below the coast's).
static func _corner(d: Vector3, k: int) -> float:
	var mx := atan2(d.x, d.z) / TAU + 0.5
	var my := 0.5 - asin(clampf(d.y, -1.0, 1.0)) / PI
	var c: int = (clampi(int(my * _rh), 0, _rh - 1) * _rw + clampi(int(mx * _rw), 0, _rw - 1)) * 4
	if _rel[c + 3] < 128:
		return 1.0
	return 1.0 + LAND + RELIEF * maxf(_alpha(mx, my, k) - 128.0, 0.0) / 127.0


## The ground's distance from the globe's centre in a direction (smooth: for the route, and as a fallback).
static func surface(d: Vector3) -> float:
	_relief()
	return _corner(d.normalized(), SMOOTH[SMOOTH.size() - 1])


## The ground exactly where a level's mesh has it: the facet under a direction, cut by the ray from the centre (so a
## landmark stands on the very facet drawn, not floating over it or sunk in it).
static func ground(d: Vector3, freq: int) -> float:
	_relief()
	d = d.normalized()
	var k: int = SMOOTH[maxi(0, LEVELS.find(freq))]
	var n := freq
	for f in 20:
		var wv: Vector3 = (_inv[f] as Basis) * d
		if wv.x < -1e-6 or wv.y < -1e-6 or wv.z < -1e-6:
			continue
		wv /= wv.x + wv.y + wv.z
		var A: Vector3 = IV[IF[f][0]]
		var B: Vector3 = IV[IF[f][1]]
		var C: Vector3 = IV[IF[f][2]]
		var fi := wv.y * n
		var fj := wv.z * n
		var i := clampi(floori(fi), 0, n - 1)
		var j := clampi(floori(fj), 0, n - 1 - i)
		var tri: Array = [[i, j], [i + 1, j], [i, j + 1]]
		if fi - i + fj - j > 1.0 and j < n - i - 1:
			tri = [[i + 1, j], [i + 1, j + 1], [i, j + 1]]
		var P := PackedVector3Array()
		for c in tri:
			var ci: int = c[0]
			var cj: int = c[1]
			var cd := (A * (n - ci - cj) + B * ci + C * cj).normalized()
			P.append(cd * _corner(cd, k))
		var nrm := (P[1] - P[0]).cross(P[2] - P[0])
		var den := nrm.dot(d)
		if absf(den) < 1e-9:
			return surface(d)
		return nrm.dot(P[0]) / den
	return surface(d)


## Which face of the icosahedron a direction from the centre passes through.
static func face_of(d: Vector3) -> int:
	_relief()
	for f in 20:
		var wv: Vector3 = (_inv[f] as Basis) * d
		if wv.x >= -1e-6 and wv.y >= -1e-6 and wv.z >= -1e-6:
			return f
	return 0


## The middle of a face (a unit direction). Every point of a face lies within FACE_R radians of it.
static func face_centre(f: int) -> Vector3:
	return ((IV[IF[f][0]] as Vector3) + IV[IF[f][1]] + IV[IF[f][2]]).normalized()


## A face's mesh at a level, or null while it isn't built.
static func face_mesh(freq: int, f: int) -> ArrayMesh:
	if not (_levels is Dictionary) or not _levels.has(freq):
		return null
	return (_levels[freq] as Array)[f]


## A level's 20 face meshes (null where a face isn't built yet); sync: build them all now, in one go.
static func level(freq: int, sync := false) -> Array:
	_relief()
	if not (_levels is Dictionary):
		_levels = {}
	if not _levels.has(freq):
		var a := []
		a.resize(20)
		_levels[freq] = a
	if sync:
		for f in 20:
			while not build(freq, f, 1000000):
				pass
	return _levels[freq]


## The coarsest level as one mesh (its 20 faces as surfaces): built at once.
static func mesh() -> ArrayMesh:
	var am := ArrayMesh.new()
	for fm in level(FREQ, true):
		var m := fm as ArrayMesh
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, m.surface_get_arrays(0))
	return am


## Builds a face of a level a step at a time: works for about `budget_us` microseconds, a row at a time; true once
## the face is done (its mesh is then face_mesh()). One face is built at a time: asking for another drops the first.
static func build(freq: int, f: int, budget_us: int) -> bool:
	var L := level(freq)
	if L[f] != null:
		return true
	var t0 := Time.get_ticks_usec()
	var n := freq
	var A: Vector3 = IV[IF[f][0]]
	var B: Vector3 = IV[IF[f][1]]
	var C: Vector3 = IV[IF[f][2]]
	if not (_job is Dictionary) or _job.get("freq", -1) != freq or _job.get("face", -1) != f:
		# a new face: its corners first, then its facets row by row, then the skirt round its edges
		_job = {"freq": freq, "face": f, "row": 0, "crow": 0}
		_off = PackedInt32Array()
		_off.resize(n + 2)
		for i in n + 2:
			_off[i] = i * (n + 1) - i * (i - 1) / 2  # where row i of the triangle grid starts
		var np := (n + 1) * (n + 2) / 2
		_P = PackedVector3Array()
		_P.resize(np)
		_land = PackedByteArray()
		_land.resize(np)
		var nv := n * n * 3 + (3 * n * 12 if freq > FREQ else 0)
		_pos = PackedVector3Array()
		_nrm = PackedVector3Array()
		_col = PackedColorArray()
		_pos.resize(nv)
		_nrm.resize(nv)
		_col.resize(nv)
		_o = 0
	var k: int = SMOOTH[maxi(0, LEVELS.find(freq))]
	while Time.get_ticks_usec() - t0 < budget_us:
		if int(_job["crow"]) <= n:
			var i: int = _job["crow"]
			var P := _P
			var land := _land
			_P = PackedVector3Array()
			_land = PackedByteArray()
			var r0 := _off[i]
			for j in n + 1 - i:
				var d := (A * (n - i - j) + B * i + C * j).normalized()
				var h := _corner(d, k)
				land[r0 + j] = 1 if h > 1.0 else 0
				P[r0 + j] = d * h
			_P = P
			_land = land
			_job["crow"] = i + 1
			continue
		if int(_job["row"]) < n:
			_facet_row(int(_job["row"]), n, f)
			_job["row"] = int(_job["row"]) + 1
			continue
		if freq > FREQ:
			_skirt(n)
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = _pos
		arr[Mesh.ARRAY_NORMAL] = _nrm
		arr[Mesh.ARRAY_COLOR] = _col
		var am := ArrayMesh.new()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		L[f] = am
		_job = {}
		_P = PackedVector3Array()
		_pos = PackedVector3Array()
		_nrm = PackedVector3Array()
		_col = PackedColorArray()
		return true
	return false


## The skirt (the finer levels'): a wall hanging from each edge of the face down under the sea, both ways round, so
## where the face meets a neighbour drawn at another level of detail (its edge a little higher or lower) no gap shows.
static func _skirt(n: int) -> void:
	var o := _o
	for e in 3:
		for s in n:
			var ia := 0
			var ib := 0
			if e == 0:
				ia = _off[0] + s
				ib = _off[0] + s + 1
			elif e == 1:
				ia = _off[s]
				ib = _off[s + 1]
			else:
				ia = _off[s] + n - s
				ib = _off[s + 1] + n - s - 1
			var pa := _P[ia]
			var pb := _P[ib]
			var qa := pa.normalized() * 0.985
			var qb := pb.normalized() * 0.985
			var c2 := _cell((pa + pb).normalized())
			var cc := Color8(_rel[c2], _rel[c2 + 1], _rel[c2 + 2]).darkened(0.25)
			var fn := (pb - pa).cross(qa - pa).normalized()
			var tris := [[pa, pb, qa], [pb, qb, qa], [pa, qa, pb], [pb, qa, qb]]
			for t in 4:
				var side := fn if t < 2 else -fn
				for v in 3:
					_pos[o + v] = tris[t][v]
					_nrm[o + v] = side
					_col[o + v] = cc
				o += 3
	_o = o


## One row of a face's facets: each flat, wound to face outward, in the colour under its middle (the sea's facets
## lighter where they climb to a coast: the shallows), with a faint per-facet shimmer.
static func _facet_row(i: int, n: int, f: int) -> void:
	# (the arrays taken out of the static vars while written, so they aren't copied: GDScript's arrays copy on write)
	var off := _off
	var P := _P
	var land := _land
	var pos := _pos
	var nrm := _nrm
	var col := _col
	_pos = PackedVector3Array()
	_nrm = PackedVector3Array()
	_col = PackedColorArray()
	var shallow := Color(0.38, 0.66, 0.8)
	var o := _o
	for j in n - i:
		for kk in 2:
			var ia := off[i] + j
			var ib := off[i + 1] + j
			var ic := off[i] + j + 1
			if kk == 1:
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
			var hsh := ((ia * 7919 + (o + f * n * n * 3) * 104729) >> 3) & 255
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
	_o = o
	_pos = pos
	_nrm = nrm
	_col = col
