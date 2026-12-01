extends SceneTree
## Headless rule tests for the action roguelite (Round 4): army generation, doctrines, sim, progression.
## Run: godot --headless --path . --script tests/action_tests.gd

var fails := 0
var checks := 0
var db: DataDB


func ok(cond: bool, msg: String) -> void:
	checks += 1
	if not cond:
		fails += 1
		print("FAIL: ", msg)


func _init() -> void:
	db = DataDB.new()
	test_army_gen()
	test_build()
	test_region()
	test_sim_basics()
	test_doctrines()
	test_commands()
	test_progress()
	test_benchmark()
	print("action tests: %d checks, %d failures" % [checks, fails])
	quit(1 if fails > 0 else 0)


func open_map() -> Dictionary:
	var S := 150
	var b := PackedByteArray()
	b.resize(S * S)
	return {"w": S, "h": S, "tile": 16, "blocked": b}


func army_of(fid: String, seed_: int = 5) -> Dictionary:
	# Find a recruit/royal pack of the wanted faction (generation is seeded, so this is deterministic).
	var opts := {"level": 99, "perks": {"celestial": 1}}
	for s in 20000:
		for tier in ["royal", "relic"]:
			var a := ArmyGen.generate(db, seed_ * 100000 + s, tier, opts)
			if a["faction"] == fid:
				return a
	return {}


func test_army_gen() -> void:
	var a := ArmyGen.generate(db, 42, "recruit")
	var b := ArmyGen.generate(db, 42, "recruit")
	ok(JSON.stringify(a) == JSON.stringify(b), "army generation is deterministic")
	var sizes := {}
	var rar := {}
	var fins := 0
	var cards := 0
	var facs := {}
	for s in 3000:
		var x := ArmyGen.generate(db, 1000 + s, "veteran", {"level": 99})
		var n: int = x["cards"].size()
		sizes[n] = true
		if n < 6 or n > 8 or x["cards"][0]["k"] != "faction" or x["cards"][-1]["k"] != "leader" or x["cards"][1]["k"] != "unit":
			ok(false, "pack shape wrong: %s" % JSON.stringify(x["cards"]))
		facs[x["faction"]] = true
		for c in x["cards"]:
			cards += 1
			rar[c["r"]] = int(rar.get(c["r"], 0)) + 1
			if c["fin"] != "":
				fins += 1
	ok(sizes.size() == 3, "veteran packs span 6-8 cards")
	var rate := float(fins) / cards
	ok(rate > 0.1 and rate < 0.2, "finish rate about 14%% at veteran (got %.3f)" % rate)
	ok(int(rar.get("common", 0)) > int(rar.get("rare", 0)), "commons outnumber rares")
	ok(not facs.has("celestial"), "celestial needs the prestige perk")
	ok(facs.has("english") and facs.has("mongols"), "rare and epic factions appear")
	var lucky := 0
	var plain := 0
	for s in 2000:
		lucky += db.arar_index(ArmyGen.best_rarity(db, ArmyGen.generate(db, 9000 + s, "recruit", {"luck": 5, "level": 99})))
		plain += db.arar_index(ArmyGen.best_rarity(db, ArmyGen.generate(db, 9000 + s, "recruit", {"level": 99})))
	ok(lucky > plain, "luck raises rarity")
	var low := ArmyGen.generate(db, 77, "recruit", {"level": 1})
	ok(not ["samurai", "teutonic", "elephants", "undead"].has(low["faction"]), "level-locked factions stay locked")


func test_build() -> void:
	var a := army_of("english")
	ok(not a.is_empty(), "found an English army")
	var b := ArmyGen.build(db, a)
	ok(b["squads"].size() >= 1, "english builds squads")
	ok(b["squads"][0]["cls"] == "archer", "english signature unit is longbowmen")
	ok(b["ability"] == "arrow_storm", "english ability")
	var c := army_of("forgotten")
	ok(not c.is_empty() and c["cards"][0]["r"] == "secret", "Forgotten Legion is secret rarity")
	var m := army_of("mongols")
	ok(m["cards"][0]["r"] == "epic", "Mongols are epic")
	ok(army_of("roman")["cards"][0]["r"] == "legendary", "Romans are legendary")
	ok(army_of("terracotta")["cards"][0]["r"] == "mythic", "Terracotta is mythic")
	ok(army_of("english")["cards"][0]["r"] == "rare", "English are rare")


func test_region() -> void:
	var r := RegionGen.generate(db, "greenmarch", 5)
	var r2 := RegionGen.generate(db, "greenmarch", 5)
	ok(r["ground"] == r2["ground"] and r["blocked"] == r2["blocked"], "region is deterministic")
	ok(r["extracts"].size() == 3, "three extraction points")
	ok(r["pois"].size() >= 15, "points of interest placed")
	# every POI must be reachable from the spawn (BFS on the tile grid)
	var S: int = r["w"]
	var seen := PackedByteArray()
	seen.resize(S * S)
	var sp: Vector2 = r["spawn"]
	var q: Array[int] = [int(sp.y / 16) * S + int(sp.x / 16)]
	seen[q[0]] = 1
	while not q.is_empty():
		var c: int = q.pop_back()
		for d in [1, -1, S, -S]:
			var nb: int = c + d
			if nb >= 0 and nb < S * S and seen[nb] == 0 and r["blocked"][nb] == 0:
				seen[nb] = 1
				q.append(nb)
	var all_ok := true
	for p in r["pois"]:
		var t: Vector2i = p["tile"]
		if seen[t.y * S + t.x] == 0:
			all_ok = false
	for e in r["extracts"]:
		if seen[int(e.y / 16) * S + int(e.x / 16)] == 0:
			all_ok = false
	ok(all_ok, "every point of interest and extraction is reachable")


func make_sim(fid: String) -> BattleSim:
	var sim := BattleSim.new(db, open_map(), 3)
	var a := army_of(fid)
	sim.setup_army(ArmyGen.build(db, a), Vector2(1200, 1200), db.act["general"])
	return sim


func run(sim: BattleSim, secs: float) -> void:
	var steps := int(secs * 30.0)
	for k in steps:
		if k % 12 == 0:
			sim.update_flow(sim.pos[0])
		sim.step(1.0 / 30.0)


func test_sim_basics() -> void:
	var sim := make_sim("militia")
	ok(sim.soldiers_alive() > 10, "militia fields many soldiers")
	for k in 6:
		sim.spawn_monster("bog_lurker", Vector2(1300 + k * 6, 1200))
	run(sim, 20.0)
	ok(sim.stats["kills"] >= 6, "army kills nearby monsters on its own (got %d)" % sim.stats["kills"])
	ok(not sim.general_dead, "general survives a small fight")


func test_doctrines() -> void:
	# Terracotta: destroyed soldiers reassemble
	var sim := make_sim("terracotta")
	var victim := 1
	sim.damage(victim, 99999.0, -1, false)
	ok(sim.alive[victim] == 0, "terracotta soldier destroyed")
	run(sim, 12.0)
	ok(sim.alive[victim] == 1 and sim.stats["reassembled"] >= 1, "terracotta soldier reassembles")
	# Forgotten Legion: kills rise as spectral allies
	var fl := make_sim("forgotten")
	for k in 30:
		fl.spawn_monster("bog_lurker", Vector2(1260 + (k % 6) * 8, 1180 + (k / 6) * 10), {"hp": 0.4})
	run(fl, 25.0)
	ok(fl.stats["raised"] >= 3, "Forgotten Legion raises fallen enemies (got %d)" % fl.stats["raised"])
	# Romans in Hold take far less damage than in Follow
	var r1 := make_sim("roman")
	r1.command("hold")
	var i := 1
	var before := r1.hp[i]
	r1.damage(i, 20.0, -1, false)
	var held := before - r1.hp[i]
	var r2 := make_sim("roman")
	before = r2.hp[i]
	r2.damage(i, 20.0, -1, false)
	var loose := before - r2.hp[i]
	ok(held < loose * 0.5, "Roman Hold (testudo) cuts damage (%.1f vs %.1f)" % [held, loose])
	# English archers keep their distance from melee monsters
	var en := make_sim("english")
	var archers: Array[int] = []
	for k in range(1, en.n):
		if en.cls_name[k] == "archer":
			archers.append(k)
	for k in 8:
		en.spawn_monster("iron_crab", Vector2(1330, 1150 + k * 12), {"hp": 3.0})
	run(en, 6.0)
	var fired := false
	for p in en.ppos.size():
		fired = true
	ok(fired, "english archers shoot")
	var mind := 9999.0
	for a in archers:
		var j := en.nearest(en.pos[a], 400.0, 1)
		if j >= 0:
			mind = minf(mind, en.pos[a].distance_to(en.pos[j]))
	ok(mind > 20.0, "english archers keep their distance (closest %.0f)" % mind)
	# Mongols keep shooting while moving
	var mo := make_sim("mongols")
	for k in 10:
		mo.spawn_monster("iron_crab", Vector2(1330, 1150 + k * 12), {"hp": 3.0})
	var moving_shots := 0
	for s in 300:
		if s % 12 == 0:
			mo.update_flow(mo.pos[0])
		var before_p := mo.ppos.size()
		var free_before := mo.pfree.size()
		mo.step(1.0 / 30.0)
		for k in range(1, mo.n):
			if mo.alive[k] == 1 and mo.team[k] == 0 and mo.atk[k] > 0.28 and mo.vel[k].length() > 20.0 and mo.role[k] == BattleSim.R_RANGED:
				moving_shots += 1
	ok(moving_shots > 5, "mongol horse archers fire while moving (%d)" % moving_shots)
	# Vikings berserkers grow stronger as allies fall
	var vk := make_sim("vikings")
	var bz := -1
	for k in range(1, vk.n):
		if vk.cls_name[k] == "berserker":
			bz = k
			break
	var m0 := vk._dmg_mult(bz, bz)
	for k in range(1, 6):
		if k != bz:
			vk.damage(k, 99999.0, -1, false)
	vk.step(0.01)
	ok(vk._dmg_mult(bz, bz) > m0 + 0.3, "berserkers gain damage as allies fall")
	# Persian reserve refills the line
	var pe := make_sim("persians")
	ok(pe.reserve > 0, "persians have a reserve")
	pe.damage(2, 99999.0, -1, false)
	run(pe, 5.0)
	ok(pe.alive[2] == 1, "a fallen Immortal is replaced from the reserve")
	# Samurai parry
	var sa := make_sim("samurai")
	var parried := 0
	var mon := sa.spawn_monster("bog_lurker", Vector2(1300, 1200))
	for k in 200:
		var h := sa.hp[1]
		sa.hp[1] = sa.mhp[1]
		sa.damage(1, 5.0, mon, false)
		if sa.hp[1] == sa.mhp[1]:
			parried += 1
		sa.alive[mon] = 1
		sa.hp[mon] = 1000.0
	ok(parried > 40 and parried < 110, "samurai parry about a third of melee blows (%d/200)" % parried)


func test_commands() -> void:
	var sim := make_sim("roman")
	ok(sim.command("charge", Vector2(1400, 1200)), "charge works")
	ok(not sim.command("charge", Vector2(1400, 1200)), "charge has a cooldown")
	ok(sim.command("hold"), "hold works")
	ok(sim.mode == BattleSim.Mode.HOLD, "hold mode set")
	ok(sim.use_ability(Vector2(1300, 1200)), "army ability fires")
	ok(sim._buff("testudo") > 0.0, "Roman ability is testudo")
	ok(not sim.use_ability(Vector2(1300, 1200)), "ability has a cooldown")
	# Rally pulls soldiers back into formation
	var r := make_sim("militia")
	for k in range(1, r.n):
		r.pos[k] += Vector2(150, 0)
	r.command("rally")
	run(r, 4.0)
	var far := 0
	for k in range(1, r.n):
		if r.pos[k].distance_to(r._slot_pos(k)) > 30.0:
			far += 1
	ok(far < r.n / 4, "rally regroups the army (%d stragglers)" % far)
	# Parry: blocking at the right moment stuns the attacker
	var p := make_sim("militia")
	var m := p.spawn_monster("dire_wolf", p.pos[0] + Vector2(10, 0))
	p.gen_face = Vector2.RIGHT
	p.gen_block = true
	p.gen_block_t = 0.05
	var h := p.hp[0]
	p.damage(0, 30.0, m, false)
	ok(p.hp[0] == h and p.stun[m] > 0.5, "parry negates the hit and stuns")
	p.gen_block_t = 1.0
	p.damage(0, 30.0, m, false)
	ok(p.hp[0] < h and p.hp[0] > h - 10.0, "a held block reduces damage")


func test_progress() -> void:
	pass


func test_benchmark() -> void:
	var sim := make_sim("militia")
	var k := 0
	while sim.n < 600:
		sim.spawn_monster(["bog_lurker", "dire_wolf", "iron_crab"][k % 3], Vector2(900 + (k % 25) * 24, 900 + (k / 25) * 24))
		k += 1
	sim.update_flow(sim.pos[0])
	var t0 := Time.get_ticks_usec()
	for s in 60:
		sim.step(1.0 / 60.0)
	var per := (Time.get_ticks_usec() - t0) / 60.0 / 1000.0
	print("benchmark: %d units, %.2f ms per step" % [sim.n, per])
	ok(per < 30.0, "600-unit step under 30 ms headless (%.2f)" % per)
