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


func setup(db_: DataDB, sim_: BattleSim, region_: Dictionary, seed_: int, heroic: bool) -> void:
	db = db_
	sim = sim_
	region = region_
	R = db.act["regions"][region["region"]]
	rng.seed = seed_ + 99
	hp_mult = float(R["mult"]) * (1.4 if heroic else 1.0)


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
	if rng.randf() < float(P["elite"]):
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
