class_name Units3D
extends RefCounted
## The low-poly 3D army units (design/models3d -> tools/import_units3d.py -> assets/gen/units3d/<faction>/<unit>.u3d,
## indexed in data/deck/units3d.json): which battle unit wears which model, and the models themselves, ready to draw
## hundreds at a time with one MultiMeshInstance3D per unit type (shaders/unit_vat.gdshader skins each instance on the
## GPU from a bone-matrix texture: every bone at every frame of Idle, Walk and Attack).
##
## The mapping: a card's army art id (its skin, its stage stamp, the art id of the stage it is fought in, or of a stage
## of its army; CampaignAges) gives the model faction (by_skin), and the unit is found by the army's unit name
## ("Neanderthal Spear Band" -> neanderthal_spear_band) or, for stages whose art hasn't arrived yet, by roster order:
## an army's unit u wears the faction's u-th unit, an era basic the sixth, a commander the boss.
## Anything without a model (recruits, monsters, the king, stages not built yet) keeps its billboard sprite.

const INDEX := "res://data/deck/units3d.json"
const FPS := 24.0
## The clips by number (the order of the rows in every file's bone texture).
const IDLE := 0
const WALK := 1
const ATTACK := 2
const CLIP_NAMES := ["Idle", "Walk", "Attack"]
## The Attack clip's beats (frames at 24 fps): wind-up, impact (the hit lands), back at rest.
const COCK_F := 7.0
const IMPACT_F := 10.0
const END_F := 22.0
## Model units -> world units (1 world unit = 16 sim px): a soldier stands about as tall as his sprite's figure
## (measured over the campaign's sprites: figures are ~1.16x the models' height, weapons included).
const K := 1.22
## Body types the sprites draw bigger than life (a chariot team, a cave bear): their models grow a little to match,
## still in proportion with the men around them.
const TYPE_K := {"chariot": 1.25, "beast": 1.6, "elephant": 1.1}
## How far the Walk loop carries a model (model units per second at normal speed): Walk plays faster or slower to
## match the ground the unit covers, so feet don't skate.
const WALK_SPEED := 1.05

## Levels of detail per model (the full mesh, then about 1/2, 1/4 and 1/12 of its triangles: tools/import_units3d.py);
## models without them repeat the lightest they have.
const LODS := 4

static var _index := {}
static var _loaded := false
static var _cache := {}
static var _shader: Shader
static var _fid_stage := {}
## ?units=sprite|3d overrides the setting (set from the URL once).
static var _url_mode := "?"
## The house colours of your own troops' models (design/models3d/player/, tools/import_units3d.py's player_channels):
## channel ("pri", "pri_dark", "pri_light", "sec", "sec_dark", "metal", "metal_dark", "charge") -> Color. Empty keeps
## the baked defaults (the general's gold and blue). Models already loaded keep their colours until clear_cache().
static var house_colors := {}
## Forced off/on by code (tests, demos); "" = follow the setting.
static var force := ""


static func index() -> Dictionary:
	if not _loaded:
		_loaded = true
		if FileAccess.file_exists(INDEX):
			var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(INDEX))
			if j is Dictionary:
				_index = j
	return _index


## Whether battles draw units as 3D models: on unless ?units=sprite, the "3D units" setting is off, or (on the web)
## ?lowfx asks for the lightest rendering.
static func enabled() -> bool:
	if force != "":
		return force == "3d"
	if _url_mode == "?":
		_url_mode = ""
		if OS.has_feature("web"):
			var q: Variant = JavaScriptBridge.eval("location.search", true)
			if q != null:
				var m := RegEx.create_from_string("units=(sprite|3d)").search(str(q))
				if m:
					_url_mode = m.get_string(1)
				elif str(q).contains("lowfx"):
					_url_mode = "sprite"
	if _url_mode != "":
		return _url_mode == "3d"
	var tree := Engine.get_main_loop() as SceneTree
	var g = tree.root.get_node_or_null("Game") if tree else null
	if g and not bool(g.p.get("settings", {}).get("units_3d", true)):
		return false
	return not index().is_empty()


static func has(key: String) -> bool:
	return key != "" and (index().get("units", {}) as Dictionary).has(key)


static func info(key: String) -> Dictionary:
	return (index().get("units", {}) as Dictionary).get(key, {})


## The model faction of a campaign stage (by_level: stage -> faction).
static func faction_for_level(lv: int) -> String:
	return str((index().get("by_level", {}) as Dictionary).get(str(lv), ""))


## The model faction of an army by art id (by_skin), the cut armies of Endless and raids included.
static func faction_for_skin(art: int) -> String:
	return str((index().get("by_skin", {}) as Dictionary).get(str(art), ""))


## The clip rows in the bone texture: [start row, frames, loops].
static func clip_rows(clip: int) -> Array:
	_rows_init()
	return [_cs[clip], _cn[clip], _cl[clip] == 1]


static var _cs := PackedInt32Array()
static var _cn := PackedInt32Array()
static var _cl := PackedInt32Array()


static func _rows_init() -> void:
	if not _cs.is_empty():
		return
	var D := [[0, 48, true], [48, 20, true], [68, 23, false]]
	for c in 3:
		var R: Dictionary = (index().get("clip_rows", {}) as Dictionary).get(CLIP_NAMES[c], {})
		_cs.append(int(R.get("start", D[c][0])))
		_cn.append(int(R.get("frames", D[c][1])))
		_cl.append(1 if bool(R.get("loop", D[c][2])) else 0)


## The instance custom (x, y) for a clip at time t: x = row A + the blend toward row B, y = row B.
static func rows(clip: int, t: float) -> Vector2:
	_rows_init()
	var n := _cn[clip]
	var f := t * FPS
	var a: int
	var b: int
	if _cl[clip] == 1:
		f = fposmod(f, float(n))
		a = int(f)
		b = a + 1 if a + 1 < n else 0
	else:
		f = clampf(f, 0.0, float(n - 1))
		a = int(f)
		b = mini(a + 1, n - 1)
	return Vector2(float(_cs[clip] + a) + minf(f - a, 0.999), float(_cs[clip] + b))


## The nearest row of a clip at time t (for crossfades between two clips).
static func row(clip: int, t: float) -> float:
	_rows_init()
	var n := _cn[clip]
	var f := t * FPS
	if _cl[clip] == 1:
		return float(_cs[clip] + int(round(fposmod(f, float(n)))) % n)
	return float(_cs[clip] + clampi(int(round(f)), 0, n - 1))


static func clip_len(clip: int) -> float:
	_rows_init()
	return float(_cn[clip] if _cl[clip] == 1 else _cn[clip] - 1) / FPS


# ------------------------------------------------------------------ which model
static func _alnum(s: String) -> String:
	var out := ""
	for ch in s.to_lower():
		if (ch >= "a" and ch <= "z") or (ch >= "0" and ch <= "9"):
			out += ch
	return out


## The art id of an army whose rules are `fid` and that has models (preferring the one named after the army: Persia
## lends its rules to two stages, the Achaemenids are the one called "Achaemenid Persian Empire"; campaign stages
## before the cut armies). -1 when none.
static func stage_for_army(db: DataDB, fid: String) -> int:
	if _fid_stage.has(fid):
		return _fid_stage[fid]
	var best := -1
	var SKS: Dictionary = db.campaign.get("skins", {})
	var nm := str((db.deck_f.get(fid, {}) as Dictionary).get("name", ""))
	var arts: Array = []
	for w in range(1, 101):
		arts.append(CampaignAges.skin_of(w))
	arts.append_array(CampaignAges.endless_skins())
	for a in arts:
		var SK: Dictionary = SKS.get(str(int(a)), {})
		if str(SK.get("fid", "")) != fid or faction_for_skin(int(a)) == "":
			continue
		if str(SK.get("army", "")) == nm:
			best = int(a)
			break
		if best < 0:
			best = int(a)
	_fid_stage[fid] = best
	return best


## The model ("faction/unit") a card's soldiers wear, "" for none. `stage` is the wave being fought, for enemy cards
## (an enemy's card belongs to the stage it is fought in even before that stage's art exists).
static var _recruit_si: Variant = null


## Recruit card id -> the campaign model it borrows (data/deck/recruit_models.json, tools/build_recruit_models.py).
static func recruit_stand_ins() -> Dictionary:
	if _recruit_si == null:
		_recruit_si = {}
		var path := "res://data/deck/recruit_models.json"
		if FileAccess.file_exists(path):
			var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
			if j is Dictionary:
				_recruit_si = (j as Dictionary).get("units", {})
	return _recruit_si


static func key_for_card(db: DataDB, c: Dictionary, stage := -1) -> String:
	if index().is_empty():
		return ""
	var src := str(c.get("src", ""))
	if src in ["recruit", "monster"]:
		# recruits have no models of their own: they borrow a campaign model (data/deck/recruit_models.json), the
		# same stand-in their card portrait shows
		var k := str(recruit_stand_ins().get(str(c.get("id", "")), ""))
		return k if has(k) else ""
	if not src in ["faction", "commander", "basic"]:
		return ""
	return key_for_skin(db, card_skin(db, c, stage), src, int(c.get("u", 0)))


## The army art id a card's soldiers are drawn from: a captured unit's army (DeckCards.look_art: its skin, or for an
## Endless card the army that led the stage), its skin, its stage stamp (both art ids), the army of the stage it is
## fought in (an enemy's card belongs to its stage's army even before that army's art exists), else an army with its
## rules. -1 for none.
static func card_skin(db: DataDB, c: Dictionary, stage := -1) -> int:
	var src := str(c.get("src", ""))
	var W: Dictionary = db.campaign.get("waves", {})
	if src == "faction" and c.has("skin"):
		return DeckCards.look_art(c)  # a captured Endless card shows the army it was taken from
	if c.has("skin"):
		return int(c["skin"])
	if c.has("stage"):
		return int(c["stage"])
	if stage > 0 and (src == "basic" or str((W.get(str(stage), {}) as Dictionary).get("fid", "")) == str(c.get("id", ""))):
		return CampaignAges.skin_of(stage)
	if src != "basic":
		return stage_for_army(db, str(c.get("id", "")))
	return -1


## The model of campaign stage w's unit: src "faction" (unit u 0-4), "basic" (the sixth type) or "commander" (the boss).
static func key_for_stage(db: DataDB, w: int, src: String, u := 0) -> String:
	return key_for_skin(db, CampaignAges.skin_of(w), src, u)


## The model of an army's unit, by the army's art id.
static func key_for_skin(db: DataDB, w: int, src: String, u := 0) -> String:
	var fid := faction_for_skin(w)
	if w <= 0 or fid == "":
		return ""
	var F: Dictionary = index()["factions"][fid]
	var troops: Array = []
	var boss := ""
	for uid in F["units"]:
		if bool(info("%s/%s" % [fid, uid]).get("boss", false)):
			if boss == "":
				boss = str(uid)
		else:
			troops.append(str(uid))
	var SK: Dictionary = (db.campaign.get("skins", {}) as Dictionary).get(str(w), {})
	if src == "commander":
		if SK.get("boss") is Dictionary:
			var bn := _alnum(str(SK["boss"]["name"]))
			for uid in F["units"]:
				if _alnum(str(uid)) == bn:
					return "%s/%s" % [fid, uid]
		return "%s/%s" % [fid, boss] if boss != "" else ""
	var k := 5 if src == "basic" else u
	var U: Array = SK.get("units", [])
	if k < U.size():
		var want := _alnum(str(U[k]["name"]))
		for uid in troops:
			if _alnum(uid) == want:
				return "%s/%s" % [fid, uid]
	if k >= 0 and k < troops.size():
		return "%s/%s" % [fid, troops[k]]
	return ""


## Tag a sim squad (DeckCards.sim_squad) with its model, and its escort's (a beaten boss's squadron wears the stage's
## first unit).
static func tag_squad(db: DataDB, c: Dictionary, s: Dictionary, stage := -1) -> void:
	var key := key_for_card(db, c, stage)
	if key != "":
		s["model"] = key
	if s.has("escort") and str(c.get("src", "")) == "commander":
		var ek := key_for_skin(db, card_skin(db, c, stage), "faction", 0)
		if ek != "":
			(s["escort"] as Dictionary)["model"] = ek


# ------------------------------------------------------------------ the models
## A model ready to draw: {key, mesh, lods (LODS meshes, full first), material, bones (texture), height, radius, boss,
## type}; {} when missing or broken.
static func model(key: String) -> Dictionary:
	if key.begins_with(King3D.PREFIX):
		return King3D.model(key)  # the general, mixed from his kit
	if _cache.has(key):
		return _cache[key]
	var M := _load(key)
	_cache[key] = M
	return M


static func shader() -> Shader:
	if _shader == null:
		_shader = load("res://shaders/unit_vat.gdshader")
	return _shader


static func _load(key: String) -> Dictionary:
	var I := info(key)
	if I.is_empty():
		return {}
	var path := str(I["path"])
	if not FileAccess.file_exists(path):
		return {}
	var packed := FileAccess.get_file_as_bytes(path)
	if packed.is_empty():
		return {}
	var raw := packed.decompress_dynamic(-1, FileAccess.COMPRESSION_DEFLATE)
	if raw.size() < 38 or raw.slice(0, 4).get_string_from_ascii() != "U3D3":
		push_warning("units3d: bad file %s" % path)
		return {}
	var nv := raw.decode_u16(4)
	var ni := raw.decode_u32(6)
	var nb := raw.decode_u8(10)
	var nc := raw.decode_u8(11)
	var nf := raw.decode_u16(12)
	var lo := Vector3(raw.decode_float(14), raw.decode_float(18), raw.decode_float(22))
	var hi := Vector3(raw.decode_float(26), raw.decode_float(30), raw.decode_float(34))
	var o := 38
	var pal := PackedColorArray()
	for k in nc:
		pal.append(Color8(raw[o + k * 3], raw[o + k * 3 + 1], raw[o + k * 3 + 2]))
	o += nc * 3
	var PC: Dictionary = I.get("player_channels", {})
	for ch in PC:
		if house_colors.has(ch) and int(PC[ch]) < pal.size():
			pal[int(PC[ch])] = house_colors[ch]
	var need := o + nv * 6 + nv * 3 + nv * 2 + ni * 2 + nf * nb * 24
	if raw.size() < need:
		push_warning("units3d: short file %s" % path)
		return {}
	var span := (hi - lo) / 65535.0
	var P := PackedVector3Array()
	P.resize(nv)
	var ax := [PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array()]
	for c in 3:
		var A: PackedFloat32Array = ax[c]
		A.resize(nv)
		var acc := 0
		for v in nv:
			acc = (acc + raw.decode_u16(o + v * 2)) & 0xFFFF
			A[v] = acc
		o += nv * 2
	var X: PackedFloat32Array = ax[0]
	var Y: PackedFloat32Array = ax[1]
	var Z: PackedFloat32Array = ax[2]
	for v in nv:
		P[v] = lo + Vector3(X[v] * span.x, Y[v] * span.y, Z[v] * span.z)
	var N := PackedVector3Array()
	N.resize(nv)
	for v in nv:
		N[v] = Vector3(raw.decode_s8(o + v), raw.decode_s8(o + nv + v), raw.decode_s8(o + nv * 2 + v)) / 127.0
	o += nv * 3
	var C := PackedColorArray()
	C.resize(nv)
	for v in nv:
		C[v] = pal[raw[o + v]]
	o += nv
	var UV := PackedVector2Array()
	UV.resize(nv)
	for v in nv:
		UV[v] = Vector2(float(raw[o + v]) + 0.5, 0.0)
	o += nv
	var IX := _indices(raw, o, ni)
	o += ni * 2
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = P
	arr[Mesh.ARRAY_NORMAL] = N
	arr[Mesh.ARRAY_COLOR] = C
	arr[Mesh.ARRAY_TEX_UV] = UV
	arr[Mesh.ARRAY_INDEX] = IX
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	# skinning stretches the model well past its rest bounds (spears thrust, riders lean): cull generously
	mesh.custom_aabb = AABB(Vector3(-2.5, -0.5, -2.5), Vector3(5, 4, 5))
	var img := Image.create_from_data(nb * 3, nf, false, Image.FORMAT_RGBAH, _anim(raw, o, nf, nb * 12))
	o += nf * nb * 24
	# the levels of detail: index lists over the same vertices, about 60% and a quarter of the triangles
	var lods: Array[Mesh] = [mesh]
	if o < raw.size():
		var nl := raw.decode_u8(o)
		o += 1
		for l in nl:
			if o + 4 > raw.size():
				break
			var nix := raw.decode_u32(o)
			o += 4
			if o + nix * 2 > raw.size():
				break
			var LX := _indices(raw, o, nix)
			o += nix * 2
			arr[Mesh.ARRAY_INDEX] = LX
			var lm := ArrayMesh.new()
			lm.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			lm.custom_aabb = mesh.custom_aabb
			lods.append(lm)
	while lods.size() < LODS:
		lods.append(lods[lods.size() - 1])
	var tex := ImageTexture.create_from_image(img)
	var mat := ShaderMaterial.new()
	mat.shader = shader()
	mat.set_shader_parameter("bones", tex)
	return {"key": key, "mesh": mesh, "lods": lods, "material": mat, "bones": tex, "height": float(I.get("height", 1.0)),
		"k": K * type_k(str(I.get("type", "humanoid"))),
		"radius": float(I.get("radius", 0.3)), "boss": bool(I.get("boss", false)), "type": str(I.get("type", "humanoid")),
		"verts": nv, "tris": ni / 3, "frames": nf, "nbones": nb}


## n triangle indices at o: wrapping 16-bit deltas from the previous index, as byte planes (lows, then highs).
static func _indices(raw: PackedByteArray, o: int, n: int) -> PackedInt32Array:
	var out := PackedInt32Array()
	out.resize(n)
	var acc := 0
	for k in n:
		acc = (acc + (raw[o + k] | (raw[o + n + k] << 8))) & 0xFFFF
		out[k] = acc
	return out


## The bone texture's bytes (nf rows of ch half floats) from its packing at o: each channel's run over the frames as
## wrapping deltas from the frame before, as byte planes (lows, then highs); rebuilt bit for bit.
static func _anim(raw: PackedByteArray, o: int, nf: int, ch: int) -> PackedByteArray:
	var n := nf * ch
	var out := PackedByteArray()
	out.resize(n * 2)
	for c in ch:
		var acc := 0
		var s := o + c * nf
		for f in nf:
			acc = (acc + (raw[s + f] | (raw[s + n + f] << 8))) & 0xFFFF
			out.encode_u16((f * ch + c) * 2, acc)
	return out


## The size boost of a body type ("b85_beast" counts as a beast).
static func type_k(t: String) -> float:
	for k in TYPE_K:
		if t == k or t.ends_with("_" + k):
			return float(TYPE_K[k])
	return 1.0


static func clear_cache() -> void:
	_cache.clear()
