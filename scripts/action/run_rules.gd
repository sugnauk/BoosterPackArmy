class_name RunRules
extends RefCounted
## Pure rules for the shape of an expedition: the zone ladder (extract or go deeper), route choices,
## weather and time of day per zone, opt-in heat curses, contracts and the run journal.


static func zone_def(db: DataDB, zone: int) -> Dictionary:
	var Z: Array = db.act["run"]["zones"]
	return Z[clampi(zone, 0, Z.size() - 1)]


static func max_zones(db: DataDB) -> int:
	return db.act["run"]["zones"].size()


static func weather_for(db: DataDB, region: String, seed_: int, zone: int) -> String:
	var opts: Array = db.act["run"]["weather"].get(region, ["clear"])
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_ * 7 + zone * 131
	return opts[rng.randi() % opts.size()]


## Two paths to choose from at a gate: a region (unlocked, or up to two levels above you) plus a known feature.
static func route_options(db: DataDB, level: int, seed_: int, zone: int) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_ * 3 + zone * 977
	var regions: Array = []
	for rid in db.act["regions"]:
		if int(db.act["regions"][rid]["level"]) <= level + 2:
			regions.append(rid)
	regions.sort()
	var feats: Array = db.act["run"]["features"].keys()
	feats.sort()
	var out: Array = []
	for k in 2:
		var rid: String = regions[rng.randi() % regions.size()]
		var f: String = feats[rng.randi() % feats.size()]
		if k == 1 and out[0]["region"] == rid and regions.size() > 1:
			rid = regions[(regions.find(rid) + 1) % regions.size()]
		out.append({"region": rid, "feature": f})
	return out


static func heat_effects(db: DataDB, ids: Array) -> Dictionary:
	var H: Dictionary = db.act["run"]["heat"]
	var e := {"points": 0, "mon_speed": 0.0, "mon_hp": 0.0, "elite": 0.0, "gen_hp": 0.0, "no_merchant": false, "gate_mult": 1.0}
	for id in ids:
		if not H.has(id):
			continue
		var h: Dictionary = H[id]
		e["points"] = int(e["points"]) + int(h["points"])
		for k in ["mon_speed", "mon_hp", "elite", "gen_hp"]:
			e[k] = float(e[k]) + float(h.get(k, 0.0))
		if id == "no_merchant":
			e["no_merchant"] = true
		if id == "closed_gates":
			e["gate_mult"] = 0.5
	e["loot"] = 1.0 + float(db.act["run"]["heat_loot"]) * int(e["points"])
	return e


static func roll_contract(db: DataDB, seed_: int) -> Dictionary:
	var C: Dictionary = db.act["run"]["contracts"]
	var ids: Array = C.keys()
	ids.sort()
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_ + 4242
	var id: String = ids[rng.randi() % ids.size()]
	var n := rng.randi_range(int(C[id]["n"][0]), int(C[id]["n"][1]))
	var desc: String = C[id]["desc"]
	return {"id": id, "n": n, "desc": desc % n if desc.contains("%d") else desc, "reward": int(C[id]["reward"])}


## st: {elites, bosses, chests, zone (1-based), soldiers, time, extracted}
static func contract_done(c: Dictionary, st: Dictionary) -> bool:
	if c.is_empty():
		return false
	var n := int(c["n"])
	match str(c["id"]):
		"elites":
			return int(st.get("elites", 0)) >= n
		"boss":
			return int(st.get("bosses", 0)) >= n
		"chests":
			return int(st.get("chests", 0)) >= n
		"deep":
			return st.get("extracted", false) and int(st.get("zone", 1)) >= n
		"soldiers":
			return st.get("extracted", false) and int(st.get("soldiers", 0)) >= n
		"swift":
			return st.get("extracted", false) and float(st.get("time", 9999.0)) <= n * 60.0
	return false


## Gates open and close on a cycle (each gate offset), so leaving is a decision, not a given.
static func gate_open(db: DataDB, time: float, k: int, mult: float = 1.0) -> bool:
	var G: Dictionary = db.act["run"]["gate"]
	var op := float(G["open"]) * mult
	var cyc := op + float(G["closed"])
	return fmod(time + k * 37.0 + 10.0, cyc) < op


static func gate_wait(db: DataDB, time: float, k: int, mult: float = 1.0) -> float:
	var G: Dictionary = db.act["run"]["gate"]
	var op := float(G["open"]) * mult
	var cyc := op + float(G["closed"])
	var ph := fmod(time + k * 37.0 + 10.0, cyc)
	return 0.0 if ph < op else cyc - ph
