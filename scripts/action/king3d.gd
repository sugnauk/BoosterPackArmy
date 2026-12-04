class_name King3D
extends RefCounted
## The general as a low-poly 3D figure, mixed at runtime from the modular kit (design/models3d/king ->
## tools/import_king3d.py -> assets/gen/king3d/king.k3d, indexed in data/deck/king3d.json). Every part (outfit, hair,
## beard, headgear, weapon, shield, items...) is rigged to one shared skeleton; a look (KingLook's `k`) picks the
## parts, the player's colours replace the king_ recolour channels, the build reshapes the bones, and the weapon picks
## the bone animation (Idle, Walk and an Attack that fits it, with or without a shield). The result is a model like
## Units3D's ({mesh, material, bones, k, height...}), drawn by the same shader, so the battle, the planning board, the
## village and the creator all show the same general. Units3D.model() hands "king3d:" keys here.

const INDEX := "res://data/deck/king3d.json"
## The general stands taller than his soldiers (and a gold ring marks him on the field: UnitRender3D).
const K := Units3D.K * 1.3
const PREFIX := "king3d:"
## How many mixed looks stay built (the creator's previews come and go).
const KEEP := 24
const CATS := ["armour", "cape", "face", "hair", "beard", "moustache", "head", "weapon", "shield", "shoulders", "neck",
	"belt", "hands", "feet", "back", "pet", "trinket"]
## Eras a random general is drawn from (and how often).
const ERAS := {"ancient": 0.26, "medieval": 0.34, "gunpowder": 0.2, "modern": 0.1, "future": 0.1}
## How often a random general wears each kind of extra (the rest: none).
const EXTRA_P := {"cape": 0.7, "shoulders": 0.32, "neck": 0.42, "belt": 0.5, "hands": 0.4, "feet": 0.3, "back": 0.22,
	"pet": 0.14, "trinket": 0.14}
## Pixel builds for the sprite fallback.
const PX_BUILD := {"average": "normal", "tall": "normal", "slim": "slim", "lanky": "slim", "lithe": "slim",
	"broad": "broad", "heavy": "broad", "stout": "broad", "towering": "broad"}

static var _index := {}
static var _loaded := false
static var _opt := {}  # cat -> {id: option}
static var _raw := PackedByteArray()
static var _parts := {}  # part id -> decoded {P, N, C, B, I}
static var _anims := {}  # anim id -> PackedFloat32Array (frames * bones * 12)
static var _looks := {}  # key -> {k, pal}
static var _models := {}  # key -> model
static var _lru: Array = []


static func index() -> Dictionary:
	if not _loaded:
		_loaded = true
		if FileAccess.file_exists(INDEX):
			var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(INDEX))
			if j is Dictionary:
				_index = j
				for C in _index["categories"]:
					var m := {}
					for o in C["options"]:
						m[str(o["id"])] = o
					_opt[str(C["id"])] = m
	return _index


## Whether the kit shipped (the pixel sprite stands in when it didn't).
static func available() -> bool:
	return not index().is_empty() and FileAccess.file_exists(str(_index.get("file", "")))


## Whether the general is drawn in 3D here: the kit exists and 3D units are on (not ?units=sprite / ?lowfx).
static func enabled() -> bool:
	return available() and Units3D.enabled()


static func ids(cat: String) -> Array:
	if cat == "build":
		return builds().map(func(B): return str(B["id"]))
	index()
	return (_opt.get(cat, {}) as Dictionary).keys()


static func names(cat: String) -> Array:
	if cat == "build":
		return builds().map(func(B): return str(B["name"]))
	index()
	return (_opt.get(cat, {}) as Dictionary).values().map(func(o): return str(o["name"]))


static func option(cat: String, id: String) -> Dictionary:
	index()
	return (_opt.get(cat, {}) as Dictionary).get(id, {})


static func has_option(cat: String, id: String) -> bool:
	if cat == "build":
		return ids("build").has(id)
	return not option(cat, id).is_empty()


static func builds() -> Array:
	return index().get("builds", [])


static func build_spec(id: String) -> Dictionary:
	for B in builds():
		if str(B["id"]) == id:
			return B
	return {}


# ------------------------------------------------------------------ random looks
static func _fits(o: Dictionary, era: String) -> bool:
	var E: Array = o.get("eras", ["any"])
	return E.has("any") or E.has(era)


static func _pick(rng: RandomNumberGenerator, cat: String, era: String, filter := Callable(), allow_none := false) -> String:
	var pool: Array = []
	for id in ids(cat):
		var o := option(cat, id)
		if id == "none" and not allow_none:
			continue
		if not _fits(o, era):
			continue
		if filter.is_valid() and not filter.call(o):
			continue
		pool.append(id)
	if pool.is_empty():
		return "none" if has_option(cat, "none") else str(ids(cat)[0])
	return str(pool[rng.randi() % pool.size()])


## A whole look for a random general (the 3D categories of KingLook's `k`): an era first, so the gear goes together,
## a crown more often than not, a beard on most. `full` drops those leanings: any era, build, face, headgear and extras
## are equally likely (the King creator's "Randomise all").
static func random_look(rng: RandomNumberGenerator, full := false) -> Dictionary:
	if full:
		return _random_full(rng)
	var L := {}
	var roll := rng.randf()
	var era := "medieval"
	for e in ERAS:
		roll -= float(ERAS[e])
		if roll <= 0.0:
			era = e
			break
	L["era"] = era
	var B: Array = ids("build")
	L["build"] = "average" if rng.randf() < 0.3 else str(B[rng.randi() % B.size()])
	L["armour"] = _pick(rng, "armour", era)
	L["face"] = _pick(rng, "face", era, func(o): return not (str(o["id"]) in ["cyborg", "masked"]) or era == "future")
	if rng.randf() < 0.45:
		L["face"] = ["plain", "stern", "fierce", "kind"][rng.randi() % 4]
	L["hair"] = _pick(rng, "hair", era, Callable(), true)
	var bearded := rng.randf() < 0.62
	L["beard"] = _pick(rng, "beard", era) if bearded else "none"
	L["moustache"] = _pick(rng, "moustache", era) if rng.randf() < (0.25 if bearded else 0.35) else "none"
	if rng.randf() < 0.58:
		L["head"] = _pick(rng, "head", era, func(o): return bool(o.get("crown", false)))
		if not bool(option("head", L["head"]).get("crown", false)):
			L["head"] = _pick(rng, "head", "any", func(o): return bool(o.get("crown", false)))
	else:
		L["head"] = _pick(rng, "head", era, Callable(), rng.randf() < 0.25)
	L["weapon"] = _pick(rng, "weapon", era)
	var two := bool(option("weapon", L["weapon"]).get("two", false))
	L["shield"] = "none" if two or rng.randf() < 0.42 else _pick(rng, "shield", era)
	for cat in EXTRA_P:
		L[cat] = _pick(rng, cat, era) if rng.randf() < float(EXTRA_P[cat]) else "none"
	if L["back"] in ["angel", "bat", "jetpack"] and L["cape"] != "none":
		L["cape"] = "none"  # wings and capes fight for the same back
	return L


## An unbiased look: era picked evenly, every category a coin flip between none (where allowed) and any option that
## fits the era.
static func _random_full(rng: RandomNumberGenerator) -> Dictionary:
	var L := {}
	var era: String = ERAS.keys()[rng.randi() % ERAS.size()]
	L["era"] = era
	var B: Array = ids("build")
	L["build"] = str(B[rng.randi() % B.size()])
	L["armour"] = _pick(rng, "armour", era)
	L["face"] = _pick(rng, "face", era)
	L["hair"] = _pick(rng, "hair", era, Callable(), true)
	for cat in ["beard", "moustache", "head"]:
		L[cat] = _pick(rng, cat, era) if rng.randf() < 0.5 else "none"
	L["weapon"] = _pick(rng, "weapon", era)
	var two := bool(option("weapon", L["weapon"]).get("two", false))
	L["shield"] = "none" if two or rng.randf() < 0.5 else _pick(rng, "shield", era)
	for cat in EXTRA_P:
		L[cat] = _pick(rng, cat, era) if rng.randf() < 0.5 else "none"
	if L["back"] in ["angel", "bat", "jetpack"] and L["cape"] != "none":
		L["cape"] = "none"
	return L


## Valid 3D ids for every category of `k` (old pixel ids mapped over; anything unknown -> a sensible default).
static func migrate(k: Dictionary) -> void:
	if not available():
		return
	var LG: Dictionary = index().get("legacy", {})
	if not k.has("v3d"):
		# a pixel-era king: his old choices map over, the new extras start empty
		if str(k.get("beard", "")) == "moustache":
			k["beard"] = "none"
			k["moustache"] = "plain"
		for cat in CATS + ["build"]:
			var v := str(k.get(cat, ""))
			if LG.has(cat) and (LG[cat] as Dictionary).has(v):
				k[cat] = str(LG[cat][v])
			if not k.has(cat):
				k[cat] = "none"
		k["v3d"] = 1
	for cat in CATS + ["build"]:
		var v := str(k.get(cat, ""))
		if not has_option(cat, v):
			k[cat] = "average" if cat == "build" else ("none" if has_option(cat, "none") else str(ids(cat)[0]))
	if bool(option("weapon", str(k["weapon"])).get("two", false)):
		k["shield"] = "none"


## The pixel sprite's choice for one of its categories (the sprite fallback draws the nearest pixel part).
static func px(cat: String, id: String) -> String:
	if cat == "build":
		return str(PX_BUILD.get(id, id))
	var o := option(cat, id)
	return str(o.get("px", id))


# ------------------------------------------------------------------ the parts of a look
## [part id, Transform3D (anchor, or identity), bone name ("" = the part's own)] for every piece of this look.
static func parts_of(k: Dictionary) -> Array:
	var out: Array = []
	var I := Transform3D.IDENTITY
	var add := func(pid: String) -> void:
		if (index()["parts"] as Dictionary).has(pid):
			out.append([pid, I, ""])
	add.call("base/head")
	var head := option("head", str(k.get("head", "none")))
	var hair_mode := str(head.get("hair", "show"))
	for cat in CATS:
		var id := str(k.get(cat, "none"))
		var o := option(cat, id)
		if o.is_empty():
			continue
		if cat == "face" and head.get("face", true) == false:
			continue
		if cat in ["beard", "moustache"] and head.get("beard", true) == false:
			continue
		if cat == "shield" and bool(option("weapon", str(k.get("weapon", ""))).get("two", false)):
			continue
		for pid in o.get("parts", []):
			var p := str(pid)
			if cat == "hair":
				if hair_mode == "hide" or (hair_mode == "tail" and p.ends_with("/cap")):
					continue
			add.call(p)
	# heraldry: the arms on the shield, the surcoat and the banner
	var A: Dictionary = k.get("arms", {}) if k.get("arms") is Dictionary else {}
	var div := str(A.get("division", "plain"))
	var ch := str(A.get("charge", "none"))
	var sh := str(k.get("shield", "none"))
	var places: Array = []
	if bool(option("shield", sh).get("heraldry", false)) and out.any(func(e): return e[0] == "shield/" + sh):
		places.append(["shield_" + sh, sh])
	var arm_anchor := str(option("armour", str(k.get("armour", ""))).get("anchors", ""))
	if arm_anchor != "":
		places.append([arm_anchor, ""])
	var wpn_anchor := str(option("weapon", str(k.get("weapon", ""))).get("anchors", ""))
	if wpn_anchor != "":
		places.append([wpn_anchor, ""])
	for pl in places:
		for a in (index()["anchors"] as Dictionary).get(pl[0], []):
			var T := _mat(a["m"])
			if pl[1] != "" and div != "plain":
				var dp := "div/%s/%s" % [pl[1], div]
				if (index()["parts"] as Dictionary).has(dp):
					out.append([dp, T, str(a["bone"])])
			if ch != "none" and (index()["parts"] as Dictionary).has("charge/" + ch):
				out.append(["charge/" + ch, T, str(a["bone"])])
	return out


static func _mat(m: Array) -> Transform3D:
	return Transform3D(Basis(Vector3(m[0][0], m[1][0], m[2][0]), Vector3(m[0][1], m[1][1], m[2][1]),
		Vector3(m[0][2], m[1][2], m[2][2])), Vector3(m[0][3], m[1][3], m[2][3]))


## The animation set of a look: the weapon's, with the shield arm when a shield is carried.
static func set_of(k: Dictionary) -> String:
	var w := str(k.get("weapon", "sword"))
	var S: Dictionary = index().get("sets", {})
	var sh := str(k.get("shield", "none"))
	if sh != "none" and S.has(w + "+shield") and not bool(option("weapon", w).get("two", false)):
		return w + "+shield"
	return w if S.has(w) else str(S.keys()[0])


# ------------------------------------------------------------------ colours
static func _c(a: Array) -> Color:
	return Color8(int(a[0]), int(a[1]), int(a[2]))


## The colour of every palette entry the kit uses, with the king_ channels filled from the look.
static func palette(db: DataDB, k: Dictionary) -> PackedColorArray:
	var KD: Dictionary = db.act["king"]
	var base := {
		"skin": KingLook.tint_of(db, k, "skin"), "hair": KingLook.tint_of(db, k, "hair"),
		"pri": KingLook.tint_of(db, k, "primary"), "sec": KingLook.tint_of(db, k, "secondary"),
		"metal": KingLook.tint_of(db, k, "metal")}
	var A: Dictionary = k.get("arms", {}) if k.get("arms") is Dictionary else {}
	var cols: Array = KD["colors"]
	var tin: Array = (KD["heraldry"] as Dictionary).get("tinctures", [[215, 180, 60]])
	base["field"] = _c(cols[int(A.get("field", 5)) % cols.size()])
	base["field2"] = _c(cols[int(A.get("field2", 9)) % cols.size()])
	base["charge"] = _c(tin[int(A.get("tincture", 0)) % tin.size()])
	var out := PackedColorArray()
	var C: Array = index()["colors"]
	var ref := {}
	for e in C:
		ref[str(e["n"])] = _c(e["rgb"])
	for e in C:
		var n := str(e["n"])
		var c := _c(e["rgb"])
		if n.begins_with("king_"):
			var parts := n.substr(5).split("_")
			var ch := parts[0]
			if base.has(ch):
				c = base[ch]
				if parts.size() > 1 and ref.has("king_" + ch):
					# a shade of the channel: the same step from the player's colour as the preview palette takes
					var r0: Color = ref["king_" + ch]
					var r1: Color = ref[n]
					var l0 := maxf(0.05, r0.get_luminance())
					var f := r1.get_luminance() / l0
					if parts[1] == "light" or f > 1.0:
						c = c.lerp(Color.WHITE, clampf((r1.get_luminance() - l0) / maxf(0.05, 1.0 - l0), 0.15, 0.6))
					else:
						c = Color(c.r * f, c.g * f, c.b * f)
		out.append(c)
	return out


# ------------------------------------------------------------------ models
## The key a look's model goes by (Units3D.model and ModelCrowd.add take it). The look is copied: changing `k`
## afterwards needs a new key.
static func key(db: DataDB, k: Dictionary) -> String:
	var sig := []
	for cat in CATS + ["build"]:
		sig.append(str(k.get(cat, "")))
	var A: Dictionary = k.get("arms", {}) if k.get("arms") is Dictionary else {}
	for a in ["division", "charge", "field", "field2", "tincture"]:
		sig.append(str(A.get(a, "")))
	for t in ["skin", "hair_col", "primary", "secondary", "metal"]:
		sig.append(str(k.get(t, "")))
	var kk := PREFIX + "|".join(sig).md5_text().substr(0, 16)
	if not _looks.has(kk):
		_looks[kk] = {"k": k.duplicate(true), "pal": palette(db, k)}
	return kk


static func model(key_: String) -> Dictionary:
	if _models.has(key_):
		_lru.erase(key_)
		_lru.append(key_)
		return _models[key_]
	if not _looks.has(key_) or not available():
		return {}
	var L: Dictionary = _looks[key_]
	var M := build(L["k"], L["pal"])
	M["key"] = key_
	_models[key_] = M
	_lru.append(key_)
	while _lru.size() > KEEP:
		var old: String = _lru.pop_front()
		_models.erase(old)
	return M


static func _blob() -> PackedByteArray:
	if _raw.is_empty():
		var packed := FileAccess.get_file_as_bytes(str(index()["file"]))
		_raw = packed.decompress_dynamic(-1, FileAccess.COMPRESSION_DEFLATE)
		if _raw.slice(0, 4).get_string_from_ascii() != "K3D1":
			push_warning("king3d: bad kit file")
			_raw = PackedByteArray([0])
	return _raw


static func _part(pid: String) -> Dictionary:
	if _parts.has(pid):
		return _parts[pid]
	var I: Dictionary = (index()["parts"] as Dictionary).get(pid, {})
	if I.is_empty():
		return {}
	var raw := _blob()
	var o := int(I["o"])
	var nv := int(I["v"])
	var nt := int(I["t"])
	var lo := Vector3(I["lo"][0], I["lo"][1], I["lo"][2])
	var span := (Vector3(I["hi"][0], I["hi"][1], I["hi"][2]) - lo) / 65535.0
	var P := PackedVector3Array()
	P.resize(nv)
	for v in nv:
		P[v] = lo + Vector3(raw.decode_u16(o + v * 2) * span.x, raw.decode_u16(o + nv * 2 + v * 2) * span.y,
			raw.decode_u16(o + nv * 4 + v * 2) * span.z)
	o += nv * 6
	var N := PackedVector3Array()
	N.resize(nv)
	for v in nv:
		N[v] = Vector3(raw.decode_s8(o + v), raw.decode_s8(o + nv + v), raw.decode_s8(o + nv * 2 + v)) / 127.0
	o += nv * 3
	var C := raw.slice(o, o + nv)
	o += nv
	var B := raw.slice(o, o + nv)
	o += nv
	var IX := PackedInt32Array()
	IX.resize(nt * 3)
	for q in nt * 3:
		IX[q] = raw.decode_u16(o + q * 2)
	var D := {"P": P, "N": N, "C": C, "B": B, "I": IX}
	_parts[pid] = D
	return D


static func _anim(aid: String) -> PackedFloat32Array:
	if _anims.has(aid):
		return _anims[aid]
	var A: Dictionary = index()["anims"][aid]
	var raw := _blob()
	var o := int(A["o"])
	var n := int(A["frames"]) * (A["bones"] as Array).size() * 12
	var F := PackedFloat32Array()
	F.resize(n)
	for q in n:
		F[q] = raw.decode_half(o + q * 2)
	_anims[aid] = F
	return F


## The rest-space reshaping of every bone for a build: thicker or thinner across the bone (about its rest line),
## arms set out a little for broad chests.
static func _reshape(spec: Dictionary, bones: Array) -> Array:
	var R: Dictionary = index().get("rest", {})
	var BS: Dictionary = spec.get("bones", {})
	var out_ := float(spec.get("arm_out", 0.0))
	var res: Array = []
	for bn in bones:
		var name := str(bn)
		var T := Transform3D.IDENTITY
		var base := name.split(".")[0]
		if BS.has(base) and R.has(name):
			var s: Array = BS[base]
			var h := Vector3(R[name][0][0], R[name][0][1], R[name][0][2])
			var t := Vector3(R[name][1][0], R[name][1][1], R[name][1][2])
			var y := (t - h).normalized()
			if y.length_squared() < 0.5:
				y = Vector3.UP
			var x := (Vector3.RIGHT - y * y.dot(Vector3.RIGHT))
			x = x.normalized() if x.length_squared() > 1e-4 else Vector3.FORWARD
			var z := x.cross(y)
			var Rb := Basis(x, y, z)
			var S := Rb * Basis.from_scale(Vector3(float(s[0]), float(s[1]), float(s[2]))) * Rb.transposed()
			T = Transform3D(Basis.IDENTITY, h) * Transform3D(S, Vector3.ZERO) * Transform3D(Basis.IDENTITY, -h)
		if out_ != 0.0 and (base in ["upperarm", "forearm", "hand"]):
			var sx := -1.0 if name.ends_with(".R") else 1.0
			T = Transform3D(Basis.IDENTITY, Vector3(sx * out_, 0, 0)) * T
		res.append(T)
	return res


static func build(k: Dictionary, pal: PackedColorArray) -> Dictionary:
	var IX: Dictionary = index()
	var sid := set_of(k)
	var aid := str(IX["sets"][sid])
	var A: Dictionary = IX["anims"][aid]
	var sbones: Array = A["bones"]
	var gbones: Array = IX["bones"]
	var remap := PackedByteArray()
	remap.resize(gbones.size())
	for g in gbones.size():
		var j := sbones.find(gbones[g])
		if j < 0:
			# a bone this animation doesn't move (another weapon's): ride the hand, else the root
			j = maxi(0, sbones.find("hand.R"))
		remap[g] = j
	var P := PackedVector3Array()
	var N := PackedVector3Array()
	var C := PackedColorArray()
	var UV := PackedVector2Array()
	var IDX := PackedInt32Array()
	var hi_y := 0.0
	var rad := 0.0
	for e in parts_of(k):
		var D := _part(e[0])
		if D.is_empty():
			continue
		var T: Transform3D = e[1]
		var fixed := -1
		if str(e[2]) != "":
			fixed = sbones.find(str(e[2]))
		var base := P.size()
		var dp: PackedVector3Array = D["P"]
		var dn: PackedVector3Array = D["N"]
		var dc: PackedByteArray = D["C"]
		var db_: PackedByteArray = D["B"]
		var nv := dp.size()
		var ident := T == Transform3D.IDENTITY
		for v in nv:
			var p: Vector3 = dp[v] if ident else T * dp[v]
			P.append(p)
			N.append(dn[v] if ident else (T.basis * dn[v]).normalized())
			C.append(pal[dc[v]] if dc[v] < pal.size() else Color.MAGENTA)
			UV.append(Vector2(float(fixed if fixed >= 0 else remap[db_[v]]) + 0.5, 0.0))
			hi_y = maxf(hi_y, p.y)
			rad = maxf(rad, Vector2(p.x, p.z).length())
		var di: PackedInt32Array = D["I"]
		for q in di.size():
			IDX.append(base + di[q])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = P
	arr[Mesh.ARRAY_NORMAL] = N
	arr[Mesh.ARRAY_COLOR] = C
	arr[Mesh.ARRAY_TEX_UV] = UV
	arr[Mesh.ARRAY_INDEX] = IDX
	var mesh := ArrayMesh.new()
	if P.size() > 0:
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	mesh.custom_aabb = AABB(Vector3(-2.5, -0.5, -2.5), Vector3(5, 4, 5))
	# the bone texture: the set's animation, reshaped for the build
	var spec := build_spec(str(k.get("build", "average")))
	var gs: Array = spec.get("scale", [1, 1, 1])
	var G := Basis.from_scale(Vector3(float(gs[0]), float(gs[2]), float(gs[1])))
	var RS := _reshape(spec, sbones)
	var F := _anim(aid)
	var nb := sbones.size()
	var nf := int(A["frames"])
	var bytes := PackedByteArray()
	bytes.resize(nf * nb * 24)
	var plain := G == Basis.IDENTITY and RS.all(func(t): return t == Transform3D.IDENTITY)
	for f in nf:
		for b in nb:
			var q := (f * nb + b) * 12
			var o := q * 2
			if plain:
				for j in 12:
					bytes.encode_half(o + j * 2, F[q + j])
				continue
			var M := Transform3D(Basis(Vector3(F[q], F[q + 4], F[q + 8]), Vector3(F[q + 1], F[q + 5], F[q + 9]),
				Vector3(F[q + 2], F[q + 6], F[q + 10])), Vector3(F[q + 3], F[q + 7], F[q + 11]))
			M = Transform3D(G, Vector3.ZERO) * M * (RS[b] as Transform3D)
			var rows := [M.basis.x.x, M.basis.y.x, M.basis.z.x, M.origin.x, M.basis.x.y, M.basis.y.y, M.basis.z.y,
				M.origin.y, M.basis.x.z, M.basis.y.z, M.basis.z.z, M.origin.z]
			for j in 12:
				bytes.encode_half(o + j * 2, rows[j])
	var img := Image.create_from_data(nb * 3, nf, false, Image.FORMAT_RGBAH, bytes)
	var tex := ImageTexture.create_from_image(img)
	var mat := ShaderMaterial.new()
	mat.shader = Units3D.shader()
	mat.set_shader_parameter("bones", tex)
	return {"mesh": mesh, "material": mat, "bones": tex, "height": hi_y * float(gs[2]), "k": K,
		"radius": maxf(0.3, rad * 0.6), "boss": true, "type": "general", "verts": P.size(), "tris": IDX.size() / 3,
		"frames": nf, "nbones": nb, "set": sid}


static func clear_cache() -> void:
	_models.clear()
	_lru.clear()
	_looks.clear()
