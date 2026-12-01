class_name Director
extends RefCounted
## Escalation over time (data/action.json "escalation"): each phase adds monster roles, bigger groups,
## elites and ambushes, rather than only inflating numbers. Also runs nests, extraction surges and the
## late-game hunter boss.

var db: DataDB
var sim: BattleSim
var region: Dictionary
var R: Dictionary
var rng := RandomNumberGenerator.new()
var t := 0.0
var next_spawn := 4.0
var hunter_spawned := false
var surge := 0.0  # >0 while holding an extraction point
var hp_mult := 1.0
var events: Array = []
var heat := {}  # summed heat effects: mon_speed, mon_hp, elite
var next_wave := 50.0
var warned := {}  # pending announced wave: {type, at, dir}
var waves_on := true


func setup(db_: DataDB, sim_: BattleSim, region_: Dictionary, seed_: int, heroic: bool, heat_: Dictionary = {}, depth_hp: float = 1.0) -> void:
	db = db_
	sim = sim_
	region = region_
	R = db.act["regions"][region["region"]]
	rng.seed = seed_ + 99
	heat = heat_
	hp_mult = float(R["mult"]) * (1.4 if heroic else 1.0) * depth_hp * (1.0 + float(heat.get("mon_hp", 0.0)))
	sim.mon_speed_mult = 1.0 + float(heat.get("mon_speed", 0.0))


func phase() -> Dictionary:
	var cur: Dictionary = db.act["escalation"][0]
	for p in db.act["escalation"]:
		if t >= float(p["t"]):
			cur = p
	return cur


func phase_index() -> int:
	var k := 0
	var arr: Array = db.act["escalation"]
	for i in arr.size():
		if t >= float(arr[i]["t"]):
			k = i
	return k


func update(dt: float) -> void:
	events.clear()
	t += dt
	var P := phase()
	next_spawn -= dt * (2.2 if surge > 0.0 else 1.0)
	if next_spawn <= 0.0:
		next_spawn = float(P["every"]) * rng.randf_range(0.8, 1.2)
		if sim.monsters_alive() < int(db.act["region"]["max_monsters"]):
			_spawn_group(P)
	if waves_on:
		_special_waves(dt)
	if P.get("hunter_boss", false) and not hunter_spawned:
		hunter_spawned = true
		var at := _ring_point(sim.pos[0], 420.0, 480.0)
		sim.spawn_monster(sim.db.act["bosses"][R["boss"]]["base"], at, {"boss": R["boss"], "hp": hp_mult * 0.8, "dmg": sqrt(hp_mult)})
		events.append({"k": "hunter", "name": db.act["bosses"][R["boss"]]["name"]})


func _ring_point(c: Vector2, r0: float, r1: float) -> Vector2:
	for k in 20:
		var p := c + Vector2.RIGHT.rotated(rng.randf() * TAU) * rng.randf_range(r0, r1)
		if p.x > 40 and p.y > 40 and p.x < sim.world_size.x - 40 and p.y < sim.world_size.y - 40 and not sim._tile_blocked(p):
			return p
	return sim._unstick(c + Vector2.RIGHT.rotated(rng.randf() * TAU) * r0)


func pick_monster(roles: Array) -> String:
	var pool: Array = R["monsters"].duplicate()
	if t >= 360.0:
		pool.append_array(R["late"])
	var ok: Array = []
	for mid in pool:
		if roles.has(db.act["monsters"][mid]["role"]):
			ok.append(mid)
	if ok.is_empty():
		ok = R["monsters"]
	return ok[rng.randi() % ok.size()]


func _spawn_group(P: Dictionary) -> void:
	var lo: int = int(P["group"][0])
	var hi: int = int(P["group"][1])
	var count := rng.randi_range(lo, hi) + int(sim.soldiers_alive() * 0.08)
	if surge > 0.0:
		count = int(count * 1.4)
	var ring: Array = db.act["region"]["spawn_ring"]
	var ambush: bool = P.get("ambush", false) and rng.randf() < 0.22
	var centers: Array = []
	if ambush:
		var base := rng.randf() * TAU
		for k in 3:
			centers.append(sim.pos[0] + Vector2.RIGHT.rotated(base + k * TAU / 3.0) * float(ring[0]))
		events.append({"k": "ambush"})
	else:
		centers.append(_ring_point(sim.pos[0], float(ring[0]), float(ring[1])))
	var main := pick_monster(P["roles"])
	var hm := hp_mult * float(P["hp"]) * (1.0 + maxf(0.0, t - 900.0) / 600.0)
	var dm := sqrt(hp_mult) * (1.0 + maxf(0.0, t - 600.0) / 1200.0)
	for k in count:
		var c: Vector2 = centers[k % centers.size()]
		var mid := main if rng.randf() < 0.65 else pick_monster(P["roles"])
		var at := sim._unstick(c + Vector2(rng.randf_range(-30, 30), rng.randf_range(-30, 30)))
		sim.spawn_monster(mid, at, {"hp": hm, "dmg": dm})
	if rng.randf() < float(P["elite"]) + float(heat.get("elite", 0.0)):
		var affs: Array = db.act["elite_affixes"].keys()
		var aff: String = affs[rng.randi() % affs.size()]
		var c2: Vector2 = centers[0]
		sim.spawn_monster(main, c2, {"hp": hm, "dmg": dm, "elite": true, "affix": aff})
		events.append({"k": "elite", "name": "%s %s" % [db.act["elite_affixes"][aff]["name"], db.act["monsters"][main]["name"]]})


## Encounter spawns for points of interest (nests, guards, ambush clearings).
func spawn_at(at: Vector2, count: int, roles: Array, elite: bool) -> void:
	var main := pick_monster(roles)
	var P := phase()
	var hm := hp_mult * float(P["hp"])
	for k in count:
		var p := sim._unstick(at + Vector2.RIGHT.rotated(rng.randf() * TAU) * rng.randf_range(20, 70))
		sim.spawn_monster(main if rng.randf() < 0.7 else pick_monster(roles), p, {"hp": hm, "dmg": sqrt(hp_mult)})
	if elite:
		var affs: Array = db.act["elite_affixes"].keys()
		sim.spawn_monster(main, sim._unstick(at), {"hp": hm, "dmg": sqrt(hp_mult), "elite": true, "affix": affs[rng.randi() % affs.size()]})


func spawn_boss(at: Vector2) -> int:
	var bid: String = R["boss"]
	return sim.spawn_monster(db.act["bosses"][bid]["base"], at, {"boss": bid, "hp": hp_mult, "dmg": sqrt(hp_mult)})


# ------------------------------------------------------------------ announced special waves (each has a command that answers it)
func _special_waves(dt: float) -> void:
	if not warned.is_empty():
		if t >= float(warned["at"]):
			_spawn_wave(warned)
			warned = {}
		return
	if t < next_wave:
		return
	var W: Dictionary = db.act["run"]["waves"]
	var ok: Array = []
	for id in W:
		if t >= float(W[id]["from"]):
			ok.append(id)
	if ok.is_empty():
		return
	ok.sort()
	var id: String = ok[rng.randi() % ok.size()]
	var w: Dictionary = W[id]
	next_wave = t + rng.randf_range(float(w["every"][0]), float(w["every"][1]))
	var dir := rng.randf() * TAU
	warned = {"type": id, "at": t + 5.0, "dir": dir}
	events.append({"k": "wave", "type": id, "name": w["name"], "counter": w["counter"], "hint": w["hint"], "dir": dir})


static func dir_name(a: float) -> String:
	var names := ["east", "south-east", "south", "south-west", "west", "north-west", "north", "north-east"]
	return names[int(round(wrapf(a, 0.0, TAU) / (TAU / 8.0))) % 8]


func monsters_with_roles(roles: Array) -> Array:
	var local: Array = []
	var anyw: Array = []
	for mid in db.act["monsters"]:
		var M: Dictionary = db.act["monsters"][mid]
		if M.get("hidden", false) or not roles.has(M["role"]):
			continue
		anyw.append(mid)
		if R["monsters"].has(mid) or R["late"].has(mid):
			local.append(mid)
	return local if not local.is_empty() else anyw


func _spawn_wave(wv: Dictionary) -> void:
	var w: Dictionary = db.act["run"]["waves"][wv["type"]]
	var pool := monsters_with_roles(w["roles"])
	if pool.is_empty():
		return
	pool.sort()
	var count := rng.randi_range(int(w["count"][0]), int(w["count"][1]))
	var P := phase()
	var hm := hp_mult * float(P["hp"])
	if wv["type"] == "burrow":
		for k in count:
			var at := sim.pos[0] + Vector2(rng.randf_range(-70, 70), rng.randf_range(-60, 60))
			sim.telegraphs.append({"kind": "burrow", "pos": sim._unstick(at), "t": -k * 0.25, "tmax": 1.4, "dmg": 18.0 * sqrt(hp_mult),
				"team": 0, "r": 26.0, "src": -1, "mid": pool[rng.randi() % pool.size()], "hp": hm})
		return
	var dir: float = wv["dir"]
	var c := sim._unstick(sim.pos[0] + Vector2.RIGHT.rotated(dir) * 380.0)
	for k in count:
		var at := sim._unstick(c + Vector2(rng.randf_range(-40, 40), rng.randf_range(-40, 40)))
		sim.spawn_monster(pool[rng.randi() % pool.size()], at, {"hp": hm, "dmg": sqrt(hp_mult)})
