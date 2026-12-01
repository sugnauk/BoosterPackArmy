class_name WorldGen
extends RefCounted
## Pure procedural world generation. The same seed always yields the same world, so a save
## only stores the seed plus what changed (packs taken, armies defeated, fog).

const W := 150
const H := 150
const TILE := 16
# Terrain rows in assets/gen/tiles.png (see manifest.json "terrains").
const T_MARSH := 0
const T_WATER := 1
const T_FROST := 2
const T_FROST_ROCK := 3
const T_STEPPE := 4
const T_STEPPE_DIRT := 5
const T_KILN := 6
const T_KILN_DARK := 7
const T_CROWN := 8
const T_CROWN_BONE := 9
const T_HOME := 10
const T_PATH := 11

const SECTORS := ["frost", "steppe", "kiln", "marsh"]
const BASE := {"marsh": [T_MARSH, T_MARSH], "frost": [T_FROST, T_FROST_ROCK], "steppe": [T_STEPPE, T_STEPPE_DIRT],
	"kiln": [T_KILN, T_KILN_DARK], "crown": [T_CROWN, T_CROWN_BONE]}


static func generate(db: DataDB, seed_value: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var warp := FastNoiseLite.new()
	warp.seed = seed_value
	warp.frequency = 0.035
	var detail := FastNoiseLite.new()
	detail.seed = seed_value + 7
	detail.frequency = 0.08
	var lakes := FastNoiseLite.new()
	lakes.seed = seed_value + 13
	lakes.frequency = 0.06

	var tiles := PackedByteArray()
	tiles.resize(W * H)
	var region := PackedByteArray()  # 0..3 sector index, 4 crown
	region.resize(W * H)
	var cx := W / 2.0
	var cy := H / 2.0
	for y in H:
		for x in W:
			var dx := x - cx
			var dy := y - cy
			var d := sqrt(dx * dx + dy * dy) / (W / 2.0)
			var ang := atan2(dy, dx) + warp.get_noise_2d(x, y) * 0.9
			var sector := posmod(int(round((ang + PI / 2.0) / (PI / 2.0))), 4)
			var fac: String = SECTORS[sector]
			var crown := d + warp.get_noise_2d(x + 300, y) * 0.08 < 0.2
			if crown:
				fac = "crown"
			region[y * W + x] = 4 if crown else sector
			var pair: Array = BASE[fac]
			var t: int = pair[0] if detail.get_noise_2d(x, y) < 0.25 else pair[1]
			var edge := mini(mini(x, y), mini(W - 1 - x, H - 1 - y))
			if edge < 3 or d > 1.02 + warp.get_noise_2d(x, y + 99) * 0.08:
				t = T_WATER
			elif fac == "marsh" and lakes.get_noise_2d(x, y) > 0.38:
				t = T_WATER
			elif fac == "frost" and lakes.get_noise_2d(x, y) > 0.55:
				t = T_WATER
			tiles[y * W + x] = t

	# Home road: the start camp sits on the marsh edge (west).
	var start := Vector2i(int(cx - 0.78 * W / 2.0), int(cy))
	for y in range(start.y - 6, start.y + 7):
		for x in range(start.x - 6, start.x + 7):
			if Vector2(x - start.x, y - start.y).length() <= 6.0:
				tiles[y * W + x] = T_HOME
	# A rough path from home toward the centre, so the way in is never blocked by lakes.
	var pth := Vector2(start)
	var goal := Vector2(cx, cy)
	while pth.distance_to(goal) > 2.0:
		pth += (goal - pth).normalized() + Vector2(rng.randf_range(-0.6, 0.6), rng.randf_range(-0.6, 0.6))
		for oy in range(-1, 2):
			for ox in range(-1, 2):
				var tx := clampi(int(pth.x) + ox, 3, W - 4)
				var ty := clampi(int(pth.y) + oy, 3, H - 4)
				if tiles[ty * W + tx] == T_WATER:
					tiles[ty * W + tx] = T_PATH

	var world := {"seed": seed_value, "w": W, "h": H, "tiles": tiles, "region": region,
		"start": [start.x * TILE + 8, start.y * TILE + 8], "sites": [], "roamers": [], "rivals": [], "decor": []}
	var used: Array = [Vector2(world["start"][0], world["start"][1])]

	var place := func(kind: String, n: int, min_gap: float, min_home: float, d_range: Vector2) -> Array:
		var out: Array = []
		var tries := 0
		while out.size() < n and tries < n * 400:
			tries += 1
			var tx := rng.randi_range(4, W - 5)
			var ty := rng.randi_range(4, H - 5)
			if tiles[ty * W + tx] == T_WATER:
				continue
			var d := Vector2(tx - cx, ty - cy).length() / (W / 2.0)
			if d < d_range.x or d > d_range.y:
				continue
			var pos := Vector2(tx * TILE + 8, ty * TILE + 8)
			if pos.distance_to(used[0]) < min_home:
				continue
			var ok := true
			for u in used:
				if pos.distance_to(u) < min_gap:
					ok = false
					break
			if not ok:
				continue
			used.append(pos)
			out.append({"pos": pos, "d": d, "fac": _fac_at(region, tx, ty)})
		return out

	var sid := 0
	# A guaranteed first pack a short walk from home.
	var home: Vector2 = used[0]
	for attempt in 200:
		var ang := rng.randf() * TAU
		var pos := home + Vector2(cos(ang), sin(ang)) * rng.randf_range(130.0, 200.0)
		if WorldGen.walkable({"tiles": tiles}, pos):
			var tx := int(pos.x) / TILE
			var ty := int(pos.y) / TILE
			var s0 := {"pos": Vector2(tx * TILE + 8, ty * TILE + 8), "fac": _fac_at(region, tx, ty)}
			used.append(s0["pos"])
			world["sites"].append(_site("s%d" % sid, "cache", s0, "field", rng)); sid += 1
			break
	for s in place.call("cache", 22, 90.0, 220.0, Vector2(0.22, 0.98)):
		world["sites"].append(_site("s%d" % sid, "cache", s, _tier_for(s["d"]), rng)); sid += 1
	for s in place.call("night", 9, 90.0, 300.0, Vector2(0.2, 0.95)):
		world["sites"].append(_site("s%d" % sid, "night", s, "night", rng)); sid += 1
	for s in place.call("ruin", 7, 110.0, 300.0, Vector2(0.25, 0.9)):
		world["sites"].append(_site("s%d" % sid, "ruin", s, "ruin", rng)); sid += 1
	for s in place.call("camp", 7, 130.0, 420.0, Vector2(0.22, 0.85)):
		var site := _site("s%d" % sid, "camp", s, "camp", rng)
		site["guard"] = _enemy_def(s["fac"], _danger_tier(s["d"]), rng.randi(), _cap_for(s["d"]) + 2)
		world["sites"].append(site); sid += 1
	# The Crown pack at the very centre, guarded by the strongest army in the world.
	var crown_site := {"id": "crown", "kind": "camp", "pos": [cx * TILE, cy * TILE], "fac": "crown", "tier": "crown",
		"seed": rng.randi(), "guard": _enemy_def("crown", "crown", rng.randi(), 12)}
	world["sites"].append(crown_site)
	for s in place.call("fire", 10, 160.0, 250.0, Vector2(0.25, 0.98)):
		world["sites"].append({"id": "s%d" % sid, "kind": "fire", "pos": [s["pos"].x, s["pos"].y], "fac": s["fac"]}); sid += 1
	for s in place.call("bush", 80, 40.0, 60.0, Vector2(0.15, 0.99)):
		world["sites"].append({"id": "s%d" % sid, "kind": "bush", "pos": [s["pos"].x, s["pos"].y], "fac": s["fac"]}); sid += 1

	var rid := 0
	for s in place.call("roamer", 14, 120.0, 380.0, Vector2(0.2, 0.95)):
		world["roamers"].append({"id": "r%d" % rid, "pos": [s["pos"].x, s["pos"].y], "army": _enemy_def(s["fac"], _danger_tier(s["d"]), rng.randi(), _cap_for(s["d"]))})
		rid += 1
	for s in place.call("rival", 2, 300.0, 700.0, Vector2(0.3, 0.8)):
		world["rivals"].append({"id": "v%d" % rid, "pos": [s["pos"].x, s["pos"].y], "army": _enemy_def(s["fac"], "ruin", rng.randi(), 6)})
		rid += 1

	# Decoration (purely visual, never blocks movement).
	for i in 900:
		var tx := rng.randi_range(3, W - 4)
		var ty := rng.randi_range(3, H - 4)
		var t := tiles[ty * W + tx]
		if t == T_WATER or t == T_HOME or t == T_PATH:
			continue
		var fac := _fac_at(region, tx, ty)
		var kind := "tree_" + fac
		var r := rng.randf()
		if r < 0.2:
			kind = "rock"
		elif r < 0.32 and fac == "marsh":
			kind = "reeds"
		elif r < 0.32 and fac == "crown":
			kind = "bones"
		world["decor"].append([kind, tx * TILE + rng.randi_range(0, 15), ty * TILE + rng.randi_range(0, 15)])
	return world


static func _fac_at(region: PackedByteArray, tx: int, ty: int) -> String:
	var r := region[ty * W + tx]
	return "crown" if r == 4 else SECTORS[r]


static func _site(id: String, kind: String, s: Dictionary, tier: String, rng: RandomNumberGenerator) -> Dictionary:
	return {"id": id, "kind": kind, "pos": [s["pos"].x, s["pos"].y], "fac": s["fac"], "tier": tier, "seed": rng.randi()}


static func _tier_for(d: float) -> String:
	return "field" if d > 0.55 else "ruin"


static func _danger_tier(d: float) -> String:
	if d > 0.62:
		return "field"
	if d > 0.35:
		return "ruin"
	return "camp"


static func _cap_for(d: float) -> int:
	if d > 0.7:
		return 3
	if d > 0.55:
		return 4
	if d > 0.4:
		return 6
	return 8


static func _enemy_def(fac: String, tier: String, seed_value: int, cap: int) -> Dictionary:
	return {"f": fac, "tier": tier, "seed": seed_value, "cap": cap}


## Builds an enemy army from its definition: enemies are rolled from the same packs you open.
static func enemy_army(db: DataDB, def: Dictionary, extra_packs: int = 0) -> Dictionary:
	var army := PackRules.open_pack(db, {"f": def["f"], "tier": def["tier"], "seed": int(def["seed"])}, 900000)
	var cards: Array = army["cards"]
	cards.sort_custom(func(a, b): return DataDB.RARITIES.find(db.type_def(a["t"])["rarity"]) < DataDB.RARITIES.find(db.type_def(b["t"])["rarity"]))
	var cap := int(def.get("cap", 8))
	# Keep the leader (holo) if there is one, then fill up to the cap.
	var keep: Array = []
	for c in cards:
		if c.get("holo", false):
			keep.append(c)
	for c in cards:
		if keep.size() >= cap:
			break
		if not c.get("holo", false):
			keep.append(c)
	for k in extra_packs:
		var more := PackRules.open_pack(db, {"f": def["f"], "tier": "field", "seed": int(def["seed"]) + 31 * (k + 1)}, 910000 + k * 20)
		for c in more["cards"].slice(0, 3):
			c["holo"] = false
			keep.append(c)
	army["cards"] = keep.slice(0, 14)
	army["id"] = -1
	return army


static func tile_at(world: Dictionary, pos: Vector2) -> int:
	var tx := int(pos.x) / TILE
	var ty := int(pos.y) / TILE
	if tx < 0 or ty < 0 or tx >= W or ty >= H:
		return T_WATER
	return world["tiles"][ty * W + tx]


static func walkable(world: Dictionary, pos: Vector2) -> bool:
	return tile_at(world, pos) != T_WATER


static func faction_at(world: Dictionary, pos: Vector2) -> String:
	var tx := clampi(int(pos.x) / TILE, 0, W - 1)
	var ty := clampi(int(pos.y) / TILE, 0, H - 1)
	return _fac_at(world["region"], tx, ty)


static func pack_for_site(site: Dictionary, uid: int) -> Dictionary:
	var f: String = site["fac"]
	return {"uid": uid, "f": f, "tier": site["tier"], "seed": int(site["seed"])}
