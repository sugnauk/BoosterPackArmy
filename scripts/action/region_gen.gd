class_name RegionGen
extends RefCounted
## Builds one expedition region from a seed: biome ground, blocking lakes/rocks/forests (natural chokepoints),
## roads that connect every point of interest, extraction points, monster nests, events and a boss arena.

const TERRAINS := ["marsh", "water", "frost", "frost_rock", "steppe", "steppe_dirt", "kiln", "kiln_dark",
	"crown", "crown_bone", "home", "path", "sand", "bridge"]


static func generate(db: DataDB, region_id: String, seed_: int, opts: Dictionary = {}) -> Dictionary:
	var R: Dictionary = db.act["regions"][region_id]
	var cfg: Dictionary = db.act["region"]
	var S: int = int(cfg["size"])
	var T: int = int(cfg["tile"])
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	var ground := PackedByteArray()
	ground.resize(S * S)
	var blocked := PackedByteArray()
	blocked.resize(S * S)
	var tree := PackedByteArray()
	tree.resize(S * S)
	var n1 := FastNoiseLite.new()
	n1.seed = seed_
	n1.frequency = 0.035
	n1.fractal_octaves = 2
	var n2 := FastNoiseLite.new()
	n2.seed = seed_ + 11
	n2.frequency = 0.045
	n2.fractal_octaves = 2
	var n3 := FastNoiseLite.new()
	n3.seed = seed_ + 23
	n3.frequency = 0.06
	n3.fractal_octaves = 2
	var g0 := TERRAINS.find(R["ground"][0])
	var g1 := TERRAINS.find(R["ground"][1])
	var gpath := TERRAINS.find(R["ground"][2])
	var gblock := TERRAINS.find(R["block"])
	for y in S:
		for x in S:
			var i := y * S + x
			ground[i] = g0 if n1.get_noise_2d(x, y) < 0.1 else g1
			var edge := x < 2 or y < 2 or x >= S - 2 or y >= S - 2
			if edge or n2.get_noise_2d(x, y) > 0.38:
				blocked[i] = 1
				ground[i] = gblock
			elif n3.get_noise_2d(x, y) > 0.42 and rng.randf() < 0.8:
				blocked[i] = 1
				tree[i] = 1
	var spawn := Vector2i(S / 2, S - 14)
	var corners := [Vector2i(16, 16), Vector2i(S - 17, 16), Vector2i(16, S / 2), Vector2i(S - 17, S / 2)]
	var boss_i := rng.randi() % 2
	var boss: Vector2i = corners[boss_i]
	var extracts: Array = []
	for k in corners.size():
		if k != boss_i and extracts.size() < int(cfg["extracts"]):
			extracts.append(corners[k] + Vector2i(rng.randi_range(-4, 4), rng.randi_range(-4, 4)))
	var pois: Array = []
	var taken: Array = [spawn, boss]
	taken.append_array(extracts)
	var evw: Dictionary = db.act["events"]
	var ev_ids: Array = evw.keys()
	ev_ids.sort()
	var plan: Array = []
	for k in int(cfg["chests"]):
		plan.append("chest")
	for k in int(cfg["nests"]):
		plan.append("nest")
	for k in int(cfg["events"]):
		var tot := 0.0
		for e in ev_ids:
			tot += float(evw[e]["weight"])
		var x := rng.randf() * tot
		var pick: String = ev_ids[0]
		for e in ev_ids:
			x -= float(evw[e]["weight"])
			if x <= 0.0:
				pick = e
				break
		if opts.get("no_merchant", false) and (pick == "merchant" or pick == "shrine"):
			pick = "ruins"
		plan.append(pick)
	match str(opts.get("feature", "")):
		"cache":
			plan.push_front("rare_pack")
		"merchant":
			plan.push_front("merchant")
		"shrine":
			plan.push_front("shrine")
		"mercs":
			plan.push_front("mercs")
		"elite":
			plan.push_front("ruins")
			plan.push_front("ruins")
	for kind in plan:
		for attempt in 60:
			var p := Vector2i(rng.randi_range(8, S - 9), rng.randi_range(8, S - 9))
			var ok := true
			for q in taken:
				if (Vector2(q) - Vector2(p)).length() < (14.0 if kind != "chest" else 10.0):
					ok = false
					break
			if ok and (Vector2(p) - Vector2(spawn)).length() > 18.0:
				taken.append(p)
				pois.append({"type": kind, "tile": p})
				break
	# roads: wobbly lines from spawn to everything, so every point is reachable
	var targets: Array = [boss]
	targets.append_array(extracts)
	for p in pois:
		targets.append(p["tile"])
	for t in targets:
		_road(Vector2(spawn), Vector2(t), S, ground, blocked, tree, gpath, rng)
	_clear(spawn, 6, S, ground, blocked, tree, g0)
	for e in extracts:
		_clear(e, 5, S, ground, blocked, tree, gpath)
	for p in pois:
		_clear(p["tile"], 3, S, ground, blocked, tree, -1)
	_clear(boss, 9, S, ground, blocked, tree, gpath)
	# arena ring with an opening toward the map centre
	var to_c := (Vector2(S / 2.0, S / 2.0) - Vector2(boss)).normalized()
	for a in 72:
		var ang := TAU * a / 72.0
		var d := Vector2(cos(ang), sin(ang))
		if d.dot(to_c) > 0.8:
			continue
		var t := boss + Vector2i((d * 11.0).round())
		if t.x > 1 and t.y > 1 and t.x < S - 2 and t.y < S - 2:
			blocked[t.y * S + t.x] = 1
			ground[t.y * S + t.x] = gblock
			tree[t.y * S + t.x] = 0
	var tp := func(t: Vector2i) -> Vector2: return Vector2(t) * T + Vector2(T, T) * 0.5
	# barricades across a few roads, away from the spawn: chokepoints you break through (or go around)
	var bars: Array = []
	var nb := int(db.act["run"].get("barricades", 0))
	for attempt in 400:
		if bars.size() >= nb:
			break
		var x := rng.randi_range(10, S - 11)
		var y := rng.randi_range(10, S - 11)
		var i := y * S + x
		if ground[i] != gpath or blocked[i] == 1:
			continue
		var c := Vector2i(x, y)
		if (Vector2(c) - Vector2(spawn)).length() < 22.0:
			continue
		var near := false
		for p in pois:
			if (Vector2(p["tile"]) - Vector2(c)).length() < 8.0:
				near = true
		for b in bars:
			if (Vector2(b) - Vector2(c)).length() < 20.0:
				near = true
		if not near:
			bars.append(c)
	var bar_px: Array = []
	for c in bars:
		bar_px.append(tp.call(c))
	var ex_px: Array = []
	for e in extracts:
		ex_px.append(tp.call(e))
	for p in pois:
		p["pos"] = tp.call(p["tile"])
		p["done"] = false
	return {"w": S, "h": S, "tile": T, "ground": ground, "blocked": blocked, "tree": tree, "region": region_id,
		"spawn": tp.call(spawn), "extracts": ex_px, "boss": tp.call(boss), "pois": pois, "seed": seed_, "barricades": bar_px}


static func _road(a: Vector2, b: Vector2, S: int, ground: PackedByteArray, blocked: PackedByteArray, tree: PackedByteArray,
		gpath: int, rng: RandomNumberGenerator) -> void:
	var p := a
	var steps := int(a.distance_to(b) * 1.6) + 10
	for k in steps:
		var d := (b - p)
		if d.length() < 1.0:
			break
		var dir := d.normalized().rotated(rng.randf_range(-0.7, 0.7))
		p += dir
		var c := Vector2i(p.round())
		for oy in range(-1, 2):
			for ox in range(-1, 2):
				var x := c.x + ox
				var y := c.y + oy
				if x > 1 and y > 1 and x < S - 2 and y < S - 2:
					var i := y * S + x
					blocked[i] = 0
					tree[i] = 0
					if ox == 0 and oy == 0 and rng.randf() < 0.7:
						ground[i] = gpath


static func _clear(c: Vector2i, r: int, S: int, ground: PackedByteArray, blocked: PackedByteArray, tree: PackedByteArray, g: int) -> void:
	for y in range(c.y - r, c.y + r + 1):
		for x in range(c.x - r, c.x + r + 1):
			if x > 1 and y > 1 and x < S - 2 and y < S - 2 and Vector2(x - c.x, y - c.y).length() <= r + 0.3:
				var i := y * S + x
				if blocked[i] == 1 and g >= 0:
					ground[i] = g
				elif blocked[i] == 1:
					ground[i] = ground[c.y * S + c.x]
				blocked[i] = 0
				tree[i] = 0
