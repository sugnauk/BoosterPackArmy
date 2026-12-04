class_name GearLayer
extends Node3D
## The gear the dead drop on the 3D battlefield: when a man falls his own helmet, shield or weapon (cut from his model's
## kit by tools/gen_gear3d.py, so it is his army's and his age's: a crested bronze helmet, a kettle hat, a shako, a
## Brodie helmet) is tossed off him, bounces, settles and lies there until the wave ends; when a boss dies his banner
## topples, slowly, and stays. Drawn only: it reads where the sim's dead are, never changes the sim.
## One MultiMesh per piece (its instances are the copies on the ground); only pieces still moving are rewritten each
## frame. Capped by the graphics preset (Gfx "fx"): past the cap the oldest piece on the ground sinks away first.

const INDEX := "res://data/deck/gear3d.json"
const KINDS := ["helmet", "shield", "weapon", "banner"]
const G := 16.0  # world units / s^2 (snappier than real: the pieces are small)
const SINK_T := 0.6
const BANNER_T := 2.4  # a boss's banner takes this long to fall (slow motion)

static var _index: Dictionary = {}
static var _faction_cache: Dictionary = {}  # faction -> Array of piece dicts {mesh, kind, c (rest middle), half}

var sim: BattleSim
var U := 11.5
var cap := 360
var drop_p := {"helmet": 0.55, "shield": 0.45, "weapon": 0.4, "banner": 1.0}
var _mat: StandardMaterial3D
var _mm := {}  # piece key "fid#n" -> MultiMeshInstance3D
var _pieces := {}  # piece key -> piece dict
var _live: Array = []  # {key, ix (instance), p: Vector3, v: Vector3, q: Quaternion, w: Vector3, t, rest, sink, s, born}
var _by_mm := {}  # piece key -> Array of live entries in instance order
var _banners: Array = []  # {node, t, base, axis}
var _born := 0
var dropped := 0  # pieces dropped this battle (tests, benches)


static func index() -> Dictionary:
	if _index.is_empty() and FileAccess.file_exists(INDEX):
		_index = JSON.parse_string(FileAccess.get_file_as_string(INDEX))
	return _index


func _ready() -> void:
	cap = maxi(60, int(360 * float(Gfx.k("fx"))))
	_mat = StandardMaterial3D.new()
	_mat.vertex_color_use_as_albedo = true
	_mat.roughness = 1.0
	_mat.cull_mode = BaseMaterial3D.CULL_DISABLED


## The pieces of a faction's gear file (decoded once per run of the game).
static func faction(fid: String) -> Array:
	if _faction_cache.has(fid):
		return _faction_cache[fid]
	var out: Array = []
	var path := str((index().get("factions", {}) as Dictionary).get(fid, ""))
	if path != "" and FileAccess.file_exists(path):
		var raw := FileAccess.get_file_as_bytes(path).decompress_dynamic(-1, FileAccess.COMPRESSION_DEFLATE)
		if raw.size() > 9 and raw.slice(0, 5).get_string_from_ascii() == "GEAR1":
			out = _decode(raw)
	_faction_cache[fid] = out
	return out


static func _decode(raw: PackedByteArray) -> Array:
	var o := 5
	var nc := raw.decode_u16(o)
	var npc := raw.decode_u16(o + 2)
	o += 4
	var cols: Array = []
	for i in nc:
		cols.append(Color8(raw[o + 3 * i], raw[o + 3 * i + 1], raw[o + 3 * i + 2]))
	o += 3 * nc
	var out: Array = []
	for n in npc:
		var kind := raw[o]
		var c := Vector3(raw.decode_float(o + 1), raw.decode_float(o + 5), raw.decode_float(o + 9))
		var h := raw.decode_float(o + 13)
		var nv := raw.decode_u16(o + 17)
		var nt := raw.decode_u16(o + 19)
		o += 21
		var V := PackedVector3Array()
		V.resize(nv)
		for i in nv:
			V[i] = Vector3(raw.decode_s8(o), raw.decode_s8(o + 1), raw.decode_s8(o + 2)) * (h / 127.0)
			o += 3
		var T := PackedInt32Array()
		T.resize(nt * 3)
		if nv <= 255:
			for i in nt * 3:
				T[i] = raw[o + i]
			o += nt * 3
		else:
			for i in nt * 3:
				T[i] = raw.decode_u16(o + 2 * i)
			o += nt * 6
		# flat shaded: each triangle its own three vertices, its colour and its face normal
		var P := PackedVector3Array()
		var N := PackedVector3Array()
		var C := PackedColorArray()
		P.resize(nt * 3)
		N.resize(nt * 3)
		C.resize(nt * 3)
		for t in nt:
			var a := V[T[t * 3]]
			var b := V[T[t * 3 + 1]]
			var d := V[T[t * 3 + 2]]
			var nn := (b - a).cross(d - a).normalized()
			var col: Color = cols[raw[o + t]]
			# (glTF winding: counter-clockwise seen from outside)
			P[t * 3] = a
			P[t * 3 + 1] = d
			P[t * 3 + 2] = b
			for q in 3:
				N[t * 3 + q] = nn
				C[t * 3 + q] = col
		o += nt
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = P
		arr[Mesh.ARRAY_NORMAL] = N
		arr[Mesh.ARRAY_COLOR] = C
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		out.append({"mesh": m, "kind": KINDS[mini(kind, KINDS.size() - 1)], "c": c, "half": h})
	return out


## Unit i (dead at sim point p, struck from `from`) drops some of his gear; a boss his banner too (col: his army's).
func drop(i: int, p: Vector2, from: Vector2, big := 1.0, boss := false, col := Color(0.7, 0.15, 0.12)) -> void:
	if sim == null or i < 0 or i >= sim.n:
		return
	var key := sim.models[sim.model[i]] if i < sim.model.size() and sim.model[i] >= 0 and sim.model[i] < sim.models.size() else ""
	var L: Array = (index().get("units", {}) as Dictionary).get(key, [])
	var M := Units3D.model(key) if key != "" else {}
	var k := float(M.get("k", 0.0))
	var got_banner := false
	if not L.is_empty() and k > 0.0:
		var fid := key.get_slice("/", 0)
		var P := faction(fid)
		var yaw := 0.0
		if i < sim.face.size():
			yaw = 0.0 if sim.face[i] >= 0.0 else PI
		var away := (p - from).normalized() if (p - from).length_squared() > 0.01 else Vector2.from_angle(randf() * TAU)
		var n := 0
		for pi in L:
			if int(pi) >= P.size():
				continue
			var D: Dictionary = P[int(pi)]
			var kd := str(D["kind"])
			if kd == "banner":
				if boss:
					got_banner = true
					_banner(p, away, D, k, fid + "#" + str(pi))
				elif randf() < 0.5:
					_toss(fid + "#" + str(pi), D, p, away, k, yaw, big)
				continue
			if n >= 2 or randf() > float(drop_p.get(kd, 0.4)) * (1.3 if boss else 1.0):
				continue
			n += 1
			_toss(fid + "#" + str(pi), D, p, away, k, yaw, big)
	if boss and not got_banner:
		_banner(p, (p - from).normalized() if (p - from).length_squared() > 0.01 else Vector2.RIGHT, {}, 1.0, "", col)


func _ground(x: float, z: float) -> float:
	return Terrain3D.ground_y(x, z)


func _mmi(pk: String, D: Dictionary) -> MultiMeshInstance3D:
	if _mm.has(pk):
		return _mm[pk]
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = D["mesh"]
	mm.instance_count = 8
	mm.visible_instance_count = 0
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = _mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	_mm[pk] = mi
	_pieces[pk] = D
	_by_mm[pk] = []
	return mi


func _toss(pk: String, D: Dictionary, p: Vector2, away: Vector2, k: float, yaw: float, big: float) -> void:
	if _live.size() >= cap:
		_sink_oldest()
	var mi := _mmi(pk, D)
	var lst: Array = _by_mm[pk]
	var mm := mi.multimesh
	if lst.size() >= mm.instance_count:
		var nb := mm.instance_count * 2
		var keep: Array = []
		for e in lst:
			keep.append(mm.get_instance_transform(int(e["ix"])))
		mm.instance_count = nb  # (resizing clears the buffer: put the live ones back)
		for q in keep.size():
			mm.set_instance_transform(q, keep[q])
	var c: Vector3 = (D["c"] as Vector3).rotated(Vector3.UP, yaw) * k
	var base := Vector3(p.x / U, _ground(p.x / U, p.y / U), p.y / U)
	var side := away.orthogonal() * randf_range(-0.6, 0.6)
	var hv := (away + side) * randf_range(1.2, 2.6) * clampf(big, 0.8, 1.6)
	var e := {"key": pk, "ix": lst.size(), "p": base + c, "v": Vector3(hv.x, randf_range(2.2, 3.8), hv.y),
		"q": Quaternion(Vector3.UP, yaw), "w": Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized() * randf_range(6.0, 12.0),
		"t": 0.0, "rest": false, "sink": -1.0, "s": k, "h": float(D["half"]) * k, "born": _born}
	_born += 1
	dropped += 1
	lst.append(e)
	_live.append(e)
	mm.visible_instance_count = lst.size()
	_write(e)


func _write(e: Dictionary) -> void:
	var mi: MultiMeshInstance3D = _mm[e["key"]]
	var s := float(e["s"])
	if float(e["sink"]) >= 0.0:
		s *= clampf(1.0 - float(e["sink"]) / SINK_T, 0.0, 1.0)
	mi.multimesh.set_instance_transform(int(e["ix"]), Transform3D(Basis(e["q"] as Quaternion).scaled(Vector3(s, s, s)), e["p"]))


## Past the cap: the oldest piece lying on the ground sinks away (or, all still flying, the oldest goes at once).
func _sink_oldest() -> void:
	var best: Dictionary = {}
	for e in _live:
		if bool(e["rest"]) and float(e["sink"]) < 0.0 and (best.is_empty() or int(e["born"]) < int(best["born"])):
			best = e
	if best.is_empty():
		_remove(_live[0])
		return
	best["sink"] = 0.0
	# (it no longer counts against the cap: it is on its way out)
	_live.erase(best)
	_sinking.append(best)


var _sinking: Array = []


func _remove(e: Dictionary) -> void:
	_live.erase(e)
	_sinking.erase(e)
	var lst: Array = _by_mm[e["key"]]
	var ix := int(e["ix"])
	var last: Dictionary = lst[lst.size() - 1]
	var mi: MultiMeshInstance3D = _mm[e["key"]]
	if last != e:
		lst[ix] = last
		last["ix"] = ix
		mi.multimesh.set_instance_transform(ix, mi.multimesh.get_instance_transform(lst.size() - 1))
	lst.pop_back()
	mi.multimesh.visible_instance_count = lst.size()


func _process(delta: float) -> void:
	if _live.is_empty() and _sinking.is_empty() and _banners.is_empty():
		return
	var _p0 := Prof.t()
	for e in _live:
		if bool(e["rest"]):
			continue
		e["t"] = float(e["t"]) + delta
		var v: Vector3 = e["v"]
		v.y -= G * delta
		var p: Vector3 = (e["p"] as Vector3) + v * delta
		var q: Quaternion = e["q"]
		var w: Vector3 = e["w"]
		if w.length_squared() > 0.0001:
			q = (Quaternion(w.normalized(), w.length() * delta) * q).normalized()
		var gy := _ground(p.x, p.z) + float(e["h"]) * 0.45
		if p.y <= gy:
			p.y = gy
			if v.y < -1.4:
				# a bounce: it loses most of its spin and speed
				v = Vector3(v.x * 0.45, -v.y * 0.3, v.z * 0.45)
				w *= 0.45
			else:
				# settled: it tips onto its nearest flat side, and lies there
				v = Vector3.ZERO
				w = Vector3.ZERO
				q = _lie(q)
				e["rest"] = true
		e["v"] = v
		e["p"] = p
		e["q"] = q
		e["w"] = w
		_write(e)
	if not _sinking.is_empty():
		for e in _sinking.duplicate():
			e["sink"] = float(e["sink"]) + delta
			e["p"] = (e["p"] as Vector3) - Vector3(0, delta * float(e["h"]) * 1.5, 0)
			if float(e["sink"]) >= SINK_T:
				_remove(e)
			else:
				_write(e)
	for b in _banners:
		if float(b["t"]) >= BANNER_T + 0.6:
			continue
		b["t"] = float(b["t"]) + delta
		var u := clampf(float(b["t"]) / BANNER_T, 0.0, 1.0)
		# it leans, hangs a moment, then falls ever faster; a small bounce where it lands
		var a := (PI * 0.5 - 0.08) * u * u * u
		if float(b["t"]) > BANNER_T:
			a -= sin((float(b["t"]) - BANNER_T) / 0.6 * PI) * 0.06
		var nd := b["node"] as Node3D
		nd.basis = Basis(b["axis"] as Vector3, a) * (b["b0"] as Basis)
	Prof.add("field.gear", _p0)


## The orientation it rests in: its local axis nearest pointing down turned to point straight down.
static func _lie(q: Quaternion) -> Quaternion:
	var B := Basis(q)
	var best := Vector3.DOWN
	var bd := -2.0
	for ax in [B.x, -B.x, B.y, -B.y, B.z, -B.z]:
		var d := (ax as Vector3).normalized().dot(Vector3.DOWN)
		if d > bd:
			bd = d
			best = (ax as Vector3).normalized()
	var fix := Quaternion(best, Vector3.DOWN) if bd < 0.9999 else Quaternion.IDENTITY
	return (fix * q).normalized()


## A boss's banner toppling over: its own (D, from his model) or a pole and a flag in his army's colour.
func _banner(p: Vector2, away: Vector2, D: Dictionary, k: float, pk: String, col := Color(0.7, 0.15, 0.12)) -> void:
	var nd := Node3D.new()
	var base := Vector3(p.x / U, _ground(p.x / U, p.y / U), p.y / U)
	nd.position = base
	add_child(nd)
	if not D.is_empty():
		var mi := MeshInstance3D.new()
		mi.mesh = D["mesh"]
		mi.material_override = _mat
		mi.scale = Vector3.ONE * k * 1.6
		mi.position = Vector3(0, float(D["half"]) * k * 1.6, 0)
		nd.add_child(mi)
	else:
		var pole := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(0.05, 2.0, 0.05)
		pole.mesh = bm
		var pm := StandardMaterial3D.new()
		pm.albedo_color = Color(0.4, 0.28, 0.16)
		pm.roughness = 1.0
		pole.material_override = pm
		pole.position = Vector3(0, 1.0, 0)
		nd.add_child(pole)
		var flag := MeshInstance3D.new()
		var fm := BoxMesh.new()
		fm.size = Vector3(0.7, 0.5, 0.03)
		flag.mesh = fm
		var m2 := StandardMaterial3D.new()
		m2.albedo_color = col
		m2.roughness = 1.0
		m2.cull_mode = BaseMaterial3D.CULL_DISABLED
		flag.material_override = m2
		flag.position = Vector3(0.36, 1.7, 0)
		nd.add_child(flag)
		var tip := MeshInstance3D.new()
		var tm := BoxMesh.new()
		tm.size = Vector3(0.09, 0.12, 0.09)
		tip.mesh = tm
		var m3 := StandardMaterial3D.new()
		m3.albedo_color = Color(0.85, 0.7, 0.3)
		tip.material_override = m3
		tip.position = Vector3(0, 2.05, 0)
		nd.add_child(tip)
	# it falls away from the blow
	var dir := Vector3(away.x, 0, away.y).normalized()
	if dir.length_squared() < 0.5:
		dir = Vector3.RIGHT
	nd.basis = Basis(Vector3.UP, randf_range(0.0, TAU))
	_banners.append({"node": nd, "t": 0.0, "axis": Vector3.UP.cross(dir).normalized(), "b0": nd.basis})
	dropped += 1


## The wave is over: everything on the ground goes.
func clear() -> void:
	for pk in _mm:
		(_mm[pk] as MultiMeshInstance3D).multimesh.visible_instance_count = 0
		_by_mm[pk] = []
	_live.clear()
	_sinking.clear()
	for b in _banners:
		(b["node"] as Node3D).queue_free()
	_banners.clear()


## Whether unit i has 3D gear to drop (else the field's flat gear sprites fly off him).
func has_gear(i: int) -> bool:
	if sim == null or i < 0 or i >= sim.model.size() or sim.model[i] < 0 or sim.model[i] >= sim.models.size():
		return false
	return (index().get("units", {}) as Dictionary).has(sim.models[sim.model[i]])


func pieces_on_ground() -> int:
	return _live.size() + _sinking.size()
