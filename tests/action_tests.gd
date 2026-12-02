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
	test_home()
	test_batch1()
	test_batch2()
	test_benchmark()
	test_king()
	test_sound()
	test_army_economy()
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


func _bpa() -> Dictionary:
	var p := {"bpa": Progress.fresh()}
	HomeRules.ensure(p, db, 1000.0)
	return p["bpa"]


func test_home() -> void:
	# hero rule
	ok(HomeRules.is_hero_card(db, {"k": "unit", "r": "mythic", "fin": ""}), "mythic cards are heroes")
	ok(HomeRules.is_hero_card(db, {"k": "unit", "r": "common", "fin": "golden"}), "finished cards are heroes")
	ok(HomeRules.is_hero_card(db, {"k": "leader", "r": "common", "fin": ""}), "the leader is a hero")
	ok(not HomeRules.is_hero_card(db, {"k": "unit", "r": "epic", "fin": ""}), "a plain epic is not a hero")
	var army := {"faction": "terracotta", "cards": [
		{"k": "faction", "f": "terracotta", "r": "mythic", "fin": ""},
		{"k": "unit", "cls": "infantry", "name": "Terracotta Warrior", "n": 18, "r": "secret", "fin": ""},
		{"k": "unit", "cls": "archer", "name": "Terracotta Crossbowman", "n": 9, "r": "common", "fin": ""},
		{"k": "unit", "cls": "cavalry", "name": "Clay Horseman", "n": 3, "r": "rare", "fin": "holo"},
		{"k": "leader", "id": "captain", "r": "common", "fin": ""}]}
	ok(HomeRules.hero_cards(db, army).size() == 4, "four hero cards (mythic faction, secret unit, holo unit, leader)")
	# extraction: the cavalry squad died, the others survived
	var b := _bpa()
	var out := HomeRules.settle(db, b, army, [12, 9, 0], true, "greenmarch", 0)
	ok(out["heroes_home"].size() == 3 and out["heroes_lost"].size() == 1, "heroes come home only with survivors (%d home, %d lost)" % [out["heroes_home"].size(), out["heroes_lost"].size()])
	ok(b["village"]["lost"].size() == 1 and b["village"]["lost"][0]["card"]["cls"] == "cavalry", "the dead holo cavalry is recorded as lost")
	ok(out["residents"] == 3 + 3, "survivors move in at 1 per 3 soldiers (%d)" % out["residents"])
	ok(HomeRules.heroes(b).size() == 3, "three heroes live in the village")
	ok(b["village"]["arrivals"].size() == 9, "arrivals queued for the welcome parade")
	# death: nothing comes home, every hero card is lost
	var b2 := _bpa()
	var out2 := HomeRules.settle(db, b2, army, [12, 9, 3], false, "frostreach", 0)
	ok(out2["heroes_home"].is_empty() and out2["heroes_lost"].size() == 4 and b2["village"]["residents"].is_empty(), "a death brings nobody home")
	# growth
	ok(HomeRules.tier(db, _bpa()) == 0, "an empty village is a campfire")
	ok(HomeRules.population(db, b) == 3 * 3 + 6 and HomeRules.tier(db, b) == 2, "heroes count triple toward growth (pop %d, tier %d)" % [HomeRules.population(db, b), HomeRules.tier(db, b)])
	# jobs and buildings
	b["gold"] = 1000
	ok(not HomeRules.build(db, b, "market"), "the market needs a bigger village")
	ok(HomeRules.build(db, b, "dock") and int(b["gold"]) == 920, "build a dock for 80 gold")
	var rid := int(b["village"]["residents"][0]["id"])
	ok(HomeRules.set_job(db, b, rid, "fishing"), "assign a resident to fishing")
	ok(not HomeRules.set_job(db, b, rid, "trading"), "can't trade without a market")
	var rt := HomeRules.rates(db, b)
	b["village"]["last_tick"] = 0.0
	var g0 := int(b["gold"])
	var got := HomeRules.accrue(db, b, 3.0 * 3600.0)
	ok(absf(int(got["gold"]) - float(rt["gold"]) * 3.0) <= 1.0 and int(b["gold"]) == g0 + int(got["gold"]), "three hours of work earn gold (%d)" % int(got["gold"]))
	ok(float(rt["food"]) > 0.0 and int(Supply.acct(db, b)["food"]) >= 9, "fishermen bring food crates to the granary")
	var got2 := HomeRules.accrue(db, b, 3.0 * 3600.0 + 48.0 * 3600.0)
	ok(absf(int(got2["gold"]) - float(rt["gold"]) * 8.0) <= 1.0, "time away is capped at 8 hours")
	var hero_r: Dictionary = HomeRules.heroes(b)[0]
	var plain: Dictionary = {}
	for r in b["village"]["residents"]:
		if not r.get("hero", false):
			plain = r
	ok(HomeRules.worker_mult(db, hero_r) > HomeRules.worker_mult(db, plain) * 1.5, "heroes work harder")
	# old village armies convert once
	var p := {"bpa": Progress.fresh(), "village": {"armies": [{"faction": "frost", "cards": [
		{"t": "reed_shield", "fin": "holo", "lead": true}, {"t": "rain_bow", "fin": ""}, {"t": "dire_wolf", "fin": ""}]}]}}
	HomeRules.ensure(p, db, 5.0)
	ok(p["bpa"]["village"]["residents"].size() == 2, "old soldiers settle in (monsters don't)")
	ok(HomeRules.heroes(p["bpa"]).size() == 1, "the old holo leader becomes a hero")
	HomeRules.ensure(p, db, 6.0)
	ok(p["bpa"]["village"]["residents"].size() == 2, "conversion only happens once")
	# a bigger village stays cheap to reason about
	var big := _bpa()
	for k in 400:
		HomeRules.add_resident(db, big, "militia", "infantry", "common", "", {}, 1)
	ok(db.act["home"]["tiers"][HomeRules.tier(db, big)]["name"] == "Megacity", "400 residents make a Megacity")
	var t0 := Time.get_ticks_usec()
	for k in 100:
		HomeRules.rates(db, big)
	ok((Time.get_ticks_usec() - t0) / 100.0 < 3000.0, "rates for 400 residents are cheap")


func test_batch1() -> void:
	# banner aura and morale
	var sim := make_sim("militia")
	var near := -1
	var far := -1
	for k in range(1, sim.n):
		sim.pos[k] = sim.pos[0] + Vector2(30, 0) if k % 2 == 0 else sim.pos[0] + Vector2(400, 0)
	run(sim, 0.2)
	for k in range(1, sim.n):
		if sim.aura_in[k] == 1 and near < 0:
			near = k
	var m0 := sim.nearest(sim.pos[0], 9999.0, 1)
	var dummy := sim.spawn_monster("iron_crab", sim.pos[0] + Vector2(10, 0))
	ok(near >= 0 and sim._dmg_mult(near, dummy) > 1.2, "soldiers inside the banner aura hit harder")
	sim.morale[1] = 0.1
	sim.step(0.05)
	ok(sim.flags[1] & BattleSim.F_ROUT, "broken morale routs a soldier")
	# squad orders
	var so := make_sim("english")
	so.order_squad(0, so.pos[0] + Vector2(200, 0))
	run(so, 6.0)
	var dist := 0.0
	var cnt := 0
	for k in range(1, so.n):
		if so.squad[k] == 0 and so.alive[k] == 1:
			dist += so.pos[k].distance_to(so.pos[0] + Vector2(200, 0))
			cnt += 1
	ok(cnt > 0 and dist / cnt < 60.0, "an ordered squad goes where it's sent (%.0f px away)" % (dist / maxi(cnt, 1)))
	so.command("rally")
	ok(so.squad_order.is_empty(), "rally recalls ordered squads")
	# stances
	var st := make_sim("roman")
	var tgt := st.spawn_monster("iron_crab", st.pos[0] + Vector2(300, 0))
	var base := st._dmg_mult(1, tgt)
	st.set_stance("wedge")
	ok(st._dmg_mult(1, tgt) > base + 0.15, "wedge stance hits harder")
	st.set_stance("square")
	var h0 := st.hp[1]
	st.damage(1, 20.0, -1, false)
	var sq_loss := h0 - st.hp[1]
	st.set_stance("line")
	h0 = st.hp[1]
	st.damage(1, 20.0, -1, false)
	ok(sq_loss < (h0 - st.hp[1]), "square stance takes less damage")
	# counters: hold braces against a charge, rally against swarms, charge against archers
	var c := make_sim("spartans")
	var ch := c.spawn_monster("thunder_herd", c.pos[1] + Vector2(10, 0))
	c.mstate[ch] = 2
	h0 = c.hp[1]
	c.damage(1, 40.0, ch, false)
	var loose_loss := h0 - c.hp[1]
	c.command("hold")
	c.mstate[ch] = 2
	h0 = c.hp[1]
	c.damage(1, 40.0, ch, false)
	ok(h0 - c.hp[1] < loose_loss * 0.5 and c.stun[ch] > 1.0, "holding braces against a charge and stuns the charger")
	var sw := make_sim("militia")
	var lurker := sw.spawn_monster("bog_lurker", sw.pos[1] + Vector2(6, 0))
	h0 = sw.hp[1]
	sw.damage(1, 10.0, lurker, false)
	var plain := h0 - sw.hp[1]
	sw.command("rally")
	h0 = sw.hp[1]
	sw.damage(1, 10.0, lurker, false)
	ok(h0 - sw.hp[1] < plain * 0.7, "rallied soldiers shrug off swarms")
	var ca := make_sim("militia")
	var toad := ca.spawn_monster("lantern_toad", ca.pos[0] + Vector2(300, 0))
	var before := ca._dmg_mult(1, toad)
	ca.command("charge", ca.pos[toad])
	ok(ca._dmg_mult(1, toad) > before * 1.5, "charging the archer line pays off")
	# shield wall: blocked from the front, open from behind
	var sh := make_sim("militia")
	var wall := sh.spawn_monster("shield_crab", sh.pos[0] + Vector2(40, 0))
	var front := sh.spawn_monster("bog_lurker", sh.pos[0])
	sh.alive[front] = 0
	sh.target[wall] = 0
	sh.hp[wall] = 500.0
	sh.damage(wall, 50.0, 0, false)
	var f_loss := 500.0 - sh.hp[wall]
	sh.hp[wall] = 500.0
	var behind := sh.spawn_monster("bog_lurker", sh.pos[wall] + Vector2(30, 0))
	sh.team[behind] = 0
	sh.damage(wall, 50.0, behind, false)
	ok(f_loss < (500.0 - sh.hp[wall]) * 0.4, "shield walls block from the front, not from behind")
	# boss stagger and phases
	var bs := make_sim("militia")
	var boss := bs.spawn_monster("frost_troll", bs.pos[0] + Vector2(200, 0), {"boss": "troll_king"})
	for k in 40:
		bs.damage(boss, bs.mhp[boss] * 0.02, 0, false)
	var got_stagger := false
	var got_phase := false
	for ev in bs.events:
		got_stagger = got_stagger or ev["k"] == "stagger"
		got_phase = got_phase or ev["k"] == "boss_phase"
	ok(got_stagger and got_phase, "bosses stagger and change phase")
	# parry riposte
	var rp := make_sim("militia")
	var wolf := rp.spawn_monster("dire_wolf", rp.pos[0] + Vector2(8, 0))
	rp.gen_face = Vector2.RIGHT
	rp.gen_block = true
	rp.gen_block_t = 0.05
	rp.cd[1] = 5.0
	rp.pos[1] = rp.pos[0] + Vector2(-10, 0)
	rp._build_grid()
	rp.damage(0, 20.0, wolf, false)
	ok(rp._buff("riposte") > 0.0 and rp.cd[1] == 0.0, "a parry readies a riposte from nearby soldiers")
	# mercenaries join as a new squad
	var mc := make_sim("militia")
	var n0 := mc.soldiers_alive()
	var fake := {"faction": "vikings", "cards": [{"k": "faction", "f": "vikings", "r": "common", "fin": ""}, {"k": "unit", "cls": "berserker", "name": "Berserker", "n": 5, "r": "common", "fin": ""}]}
	var sq: Dictionary = ArmyGen.build(db, fake)["squads"][0]
	sq["merc"] = true
	mc.add_squad(sq, "vikings")
	ok(mc.soldiers_alive() == n0 + 5, "mercenaries join the army")
	# barricades block, then open when broken
	var br := make_sim("militia")
	var bp := br.pos[0] + Vector2(160, 0)
	var bar := br.spawn_monster("barricade", bp)
	ok(br._tile_blocked(bp), "a barricade blocks its tile")
	br.damage(bar, 99999.0, 0, false)
	ok(not br._tile_blocked(bp) and int(br.stats["kills"]) == 0, "a broken barricade opens the way (and isn't a kill)")
	# burrowers: holding blunts the eruption
	var bu := make_sim("militia")
	bu.command("hold")
	bu.telegraphs.append({"kind": "burrow", "pos": bu.pos[1], "t": 0.0, "tmax": 0.01, "dmg": 30.0, "team": 0, "r": 26.0, "src": -1, "mid": "burrower", "hp": 1.0})
	h0 = bu.hp[1]
	bu.step(0.05)
	ok(bu.monsters_alive() >= 1 and h0 - bu.hp[1] < 15.0, "burrowers erupt, but a holding army takes little")
	# weather and night
	var wx := make_sim("english")
	var r0 := wx.reach[1]
	wx.set_weather("rain", true)
	ok(wx.reach[1] < r0 and wx.mon_dmg_mult > 1.0, "rain shortens bows; night makes monsters hit harder")
	# general classes
	var cl := make_sim("militia")
	var gc := GeneralCtl.new()
	gc.setup(cl, db, {}, "marshal")
	ok(cl.aura_r > 120.0 and float(cl.mods["cmd_cd"]) >= 0.25, "the Marshal has a wide aura and faster commands")
	# run rules
	ok(RunRules.max_zones(db) == 3, "three zones per run")
	var opts := RunRules.route_options(db, 5, 77, 1)
	ok(opts.size() == 2 and opts[0]["region"] != "" and opts[1]["feature"] != "", "two route options with known features")
	var hf := RunRules.heat_effects(db, ["swift", "bloodlust"])
	ok(int(hf["points"]) == 3 and float(hf["loot"]) > 1.4, "heat curses raise the loot multiplier")
	var con := RunRules.roll_contract(db, 5)
	ok(con.has("desc") and int(con["reward"]) > 0, "contracts roll with a reward")
	ok(RunRules.contract_done({"id": "elites", "n": 2}, {"elites": 3}) and not RunRules.contract_done({"id": "deep", "n": 2}, {"zone": 3, "extracted": false}), "contracts check their goals")
	var opens := 0
	for t in 120:
		if RunRules.gate_open(db, float(t), 0):
			opens += 1
	ok(opens > 60 and opens < 120, "gates open and close on a cycle (%d/120 s open)" % opens)
	var rg := RegionGen.generate(db, "greenmarch", 9, {"feature": "mercs", "no_merchant": true})
	var types := {}
	for p in rg["pois"]:
		types[p["type"]] = true
	ok(types.has("mercs") and not types.has("merchant") and not types.has("shrine"), "route features and the no-merchant curse shape the region")
	ok(rg["barricades"].size() >= 1, "regions place barricades on roads")
	ok(army_of("roman")["cards"].size() > 0 and db.units_a.has("ballista"), "siege engines exist")


func test_batch2() -> void:
	var army := {"faction": "roman", "cards": [
		{"k": "faction", "f": "roman", "r": "legendary", "fin": ""},
		{"k": "unit", "cls": "infantry", "name": "Legionary", "n": 18, "r": "mythic", "fin": ""},
		{"k": "leader", "id": "captain", "r": "common", "fin": ""}]}
	# champions leave the village for the run, and come back only if they survive
	var b := _bpa()
	HomeRules.settle(db, b, army, [10], true, "greenmarch", 0)
	var hero: Dictionary = {}
	for r in HomeRules.heroes(b):
		if r["r"] == "mythic":
			hero = r
	b["champ_sel"] = [int(hero["id"])]
	var champs := HomeRules.take_champions(db, b)
	ok(champs.size() == 1 and not b["village"]["residents"].has(hero), "a champion leaves the village to march")
	HomeRules.settle(db, b, army, [5], true, "greenmarch", 1, champs, [int(hero["id"])])
	ok(b["village"]["residents"].has(hero), "a surviving champion comes home")
	b["champ_sel"] = [int(hero["id"])]
	champs = HomeRules.take_champions(db, b)
	var lost0: int = b["village"]["lost"].size()
	HomeRules.settle(db, b, army, [5], true, "greenmarch", 2, champs, [])
	ok(not b["village"]["residents"].has(hero) and b["village"]["lost"].size() > lost0, "a champion who dies is lost for good")
	# stars: the same hero again ranks up instead of duplicating
	var b2 := _bpa()
	HomeRules.settle(db, b2, army, [10], true, "greenmarch", 0)
	var n0: int = HomeRules.heroes(b2).size()
	HomeRules.settle(db, b2, army, [10], true, "greenmarch", 1)
	var starred := false
	for r in HomeRules.heroes(b2):
		if int(r.get("stars", 1)) >= 2:
			starred = true
	ok(HomeRules.heroes(b2).size() == n0 and starred, "a duplicate hero adds a star instead of a copy")
	# insurance: the best hero card comes home even on a death
	var b3 := _bpa()
	var out := HomeRules.settle(db, b3, army, [10], false, "greenmarch", 0, [], [], true)
	ok(out["heroes_home"].size() == 1 and out["heroes_home"][0]["r"] == "mythic", "a Warding Charm saves the best hero card")
	# pity: an Epic or better within N boosters, every time
	var bp := Progress.fresh()
	bp["level"] = 99
	var worst := 0
	var since := 0
	for k in 200:
		var a: Dictionary = Progress.open_all(db, bp, [{"seed": 5000 + k, "tier": "recruit"}])[0]
		since += 1
		if db.arar_index(ArmyGen.best_rarity(db, a)) >= 3:
			worst = maxi(worst, since)
			since = 0
	ok(worst <= int(db.act["collection"]["pity"]), "the pity timer guarantees an Epic within %d boosters (worst gap %d)" % [int(db.act["collection"]["pity"]), worst])
	# god packs exist and are flagged
	var god := false
	for k in 3000:
		var a2 := ArmyGen.generate(db, 70000 + k, "royal", {"level": 99})
		if a2.get("god", false):
			god = true
			var all_fin := true
			for c in a2["cards"]:
				if c["fin"] == "":
					all_fin = false
			ok(all_fin, "every card in a god pack is finished")
			break
	ok(god, "god packs turn up (rarely)")
	# set 2 factions appear in boosters
	var seen := {}
	for k in 3000:
		seen[ArmyGen.generate(db, 90000 + k, "veteran", {"level": 99})["faction"]] = true
	ok(seen.has("corsairs") and seen.has("zulu"), "Age of Sail factions turn up in boosters")
	# vault aging
	var bv := Progress.fresh()
	bv["runs"] = 5
	ok(Progress.sealed_tier(db, bv, {"seed": 1, "found": 1}) == "sealed_aged" and Progress.sealed_tier(db, bv, {"seed": 1, "found": 4}) == "sealed", "sealed boosters age into better ones")
	# daily booster and streak
	var bd := Progress.fresh()
	ok(Progress.claim_daily(db, bd, "2026-01-01") != "" and Progress.claim_daily(db, bd, "2026-01-01") == "", "one daily booster a day")
	Progress.claim_daily(db, bd, "2026-01-02")
	ok(int(bd["daily"]["streak"]) == 2, "consecutive days build a streak")
	Progress.claim_daily(db, bd, "2026-01-05")
	ok(int(bd["daily"]["streak"]) == 1 and bd["sealed"].size() == 3, "a missed day resets the streak")
	# binder pages pay once
	var bb := Progress.fresh()
	for u in db.factions_a["zulu"]["units"]:
		bb["journal"]["units"]["zulu:" + u["cls"]] = 1
	ok(Progress.binder_page(db, bb, "zulu")["complete"] and Progress.claim_binder(db, bb, "zulu") and not Progress.claim_binder(db, bb, "zulu"), "a complete binder page pays out once")
	# new doctrines: plunder, fear, horns
	var pl := make_sim("corsairs")
	var m := pl.spawn_monster("bog_lurker", pl.pos[0] + Vector2(300, 0))
	pl.damage(m, 9999.0, 1, false)
	var gold := 0.0
	for ev in pl.events:
		if ev["k"] == "kill":
			gold = float(ev["gold"])
	ok(gold > 2.5, "corsairs plunder extra gold from kills")
	var hz := make_sim("zulu")
	ok(hz.use_ability(hz.pos[0] + Vector2(100, 0)) and hz._buff("horns") > 0.0, "the Zulu horns surround the enemy")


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


## The King creator: every part has 10 frames, looks compose into one strip, arms render, origins apply, old saves migrate.
func test_king() -> void:
	var man := KingLook.manifest()
	var frames_ok := true
	for cat in man["parts"]:
		for opt in man["parts"][cat]:
			for L in man["parts"][cat][opt]:
				var tex: Texture2D = load("res://assets/gen/king/%s.png" % L["file"])
				if tex == null or tex.get_width() != 240 or tex.get_height() != 24:
					frames_ok = false
	ok(frames_ok, "every king part is a 10-frame 24px strip")
	var shapes_ok := true
	for s in 6:
		var k := KingLook.random(db, 100 + s)
		var img := KingLook.compose(db, k)
		if img.get_width() != 240 or img.get_height() != 24 or img.is_invisible():
			shapes_ok = false
	ok(shapes_ok, "random kings compose into a visible 240x24 strip")
	var k1 := KingLook.random(db, 7)
	var key := KingLook.sprite_key(db, k1)
	ok(key.begins_with("king://") and UIKit.tex(key) != null and UIKit.lit_tex(key) != null, "the composed king is a texture the renderer can load by key")
	var arms_ok := true
	for div in db.act["king"]["heraldry"]["divisions"]:
		for ch in db.act["king"]["heraldry"]["charges"]:
			var im := Heraldry.image(db, {"division": div, "field": 0, "field2": 5, "charge": ch, "tincture": 0})
			if im.get_width() != 16 or im.get_pixel(8, 10).a == 0.0:
				arms_ok = false
	ok(arms_ok, "every division and charge renders a coat of arms")
	var gold_k := {"king": {"blood": 2}}
	var crim_k := {"king": {"blood": 1}}
	var bc1 := KingLook.blood_colors(db, gold_k)
	var bc2 := KingLook.blood_colors(db, crim_k)
	ok(bc1["foe"].r > bc1["foe"].b and bc2["foe"].b > bc2["foe"].r, "enemies bleed red, or blue when your blood is red too")
	ok(KingLook.ensure(db, {"king": {"name": "Old"}}).has("blood"), "old saves get a blood colour")
	var b := {}
	var kk := KingLook.ensure(db, b)
	ok(b.has("king") and not bool(kk["created"]) and kk.has("arms") and kk.has("origin"), "a profile without a king gets an uncreated random one (the creator opens)")
	var old := {"king": {"name": "Old", "build": "slim"}}
	var k2 := KingLook.ensure(db, old)
	ok(k2["name"] == "Old" and k2.has("arms") and k2.has("voice"), "an older king gains the new fields and keeps his name")
	var r := DeckRun.new(db, 5)
	var g0 := r.gold
	r.apply_origin("coastal")
	ok(r.gold == g0 + 5, "Coastal origin: +5 gold")
	var r2 := DeckRun.new(db, 5)
	r2.apply_origin("holy")
	ok(r2.origin_heal > 0.0, "Holy origin: the wounded heal more")
	var r3 := DeckRun.new(db, 5)
	var n0 := r3.stacks.size()
	r3.apply_origin("highland")
	ok(r3.stacks.size() == n0 + 1 and r3.deployed().size() == n0 + 1, "Highland origin: an extra Bog Spear squad, deployed")
	var r4 := DeckRun.new(db, 5)
	r4.apply_origin("merchant")
	ok(r4.pending[0]["kind"] == "premium", "Merchant origin: the first booster is premium")


## The mixer: a busy melee can't pile up copies of one sound; new and old effect names exist; buses are set up.
func test_sound() -> void:
	var snd: Node = load("res://scripts/core/sound.gd").new()
	var started := 0
	for k in 60:
		if snd.allow("hit", 10.0 + k * 0.0005, 0):
			started += 1
	ok(started == 1, "60 hits in the same instant start only one sound")
	ok(snd.allow("hit", 10.2, 0) and not snd.allow("hit", 10.4, 3), "a hit can play again after the gap, but never past its live-copy cap")
	snd.free()
	var names_ok := true
	for n in ["click", "flip", "tear", "coin", "chime", "holo", "stamp", "hit_1", "hit_2", "hit_3", "shield", "arrow", "death", "king_hurt",
			"drum", "horn", "charge", "alarm", "boss_roar", "whoosh", "victory", "defeat", "cheer", "cry_0", "cry_3", "loop_fire",
			"music_plan", "music_village", "music_battle_hist", "music_battle_pre", "music_battle_myth", "music_battle_future", "music_boss"]:
		if not ResourceLoader.exists("res://assets/audio/%s.wav" % n):
			names_ok = false
			print("  missing sound ", n)
	ok(names_ok, "every effect, battle cry and music track exists")
	var layout: AudioBusLayout = load("res://default_bus_layout.tres")
	ok(layout != null, "the bus layout (music, effects, ambience, limiter) loads")


## The village's army buildings (data/economy.json): gold and materials raise the capacities of every future expedition.
func test_army_economy() -> void:
	var b := Progress.fresh()
	var E := Supply.acct(db, b)
	var C0 := Supply.caps(db, E)
	ok(int(C0["support"]) == 250 and int(C0["camp"]) == 250 and int(C0["produce"]) == 3, "a new village supports 250 soldiers")
	ok(not Supply.build(db, b, "barracks"), "building needs gold and materials")
	b["gold"] = 2000
	E["materials"] = 200
	ok(Supply.build(db, b, "barracks") and int(Supply.caps(db, E)["support"]) == 500, "Barracks & Command Hall: +250 village support")
	ok(int(b["gold"]) == 2000 - 120 and int(E["materials"]) == 200 - 10, "paid in gold and materials")
	ok(int(Supply.cost(db, E, "barracks")["gold"]) > 120, "each level costs more")
	ok(Supply.build(db, b, "farms") and int(Supply.caps(db, E)["produce"]) == 6, "Farms: +3 crates a wave")
	ok(Supply.build(db, b, "granary") and int(Supply.caps(db, E)["storage"]) == 18 and int(Supply.caps(db, E)["delivery"]) == 6, "Granary & Depot: +9 storage, +3 delivery")
	ok(Supply.build(db, b, "tentwright") and int(Supply.caps(db, E)["camp"]) == 500, "Tentwright: +250 tents")
	ok(Supply.build(db, b, "roads") and int(Supply.caps(db, E)["reach"]) == 3, "Roads: +1 route reach")
	ok(not Supply.build(db, b, "workshop"), "the Workshop needs a chosen upgrade")
	ok(Supply.build(db, b, "workshop", "wagons") and int(Supply.caps(db, E)["delivery"]) == 8, "Workshop: heavy wagons deliver 2 more")
	ok(not Supply.workshop_offer(db, E).has("wagons"), "a taken workshop upgrade isn't offered again")
	Supply.build(db, b, "stables")
	var h0 := int(E["horses"])
	ok(Supply.breed(db, E) > 0 and int(E["horses"]) > h0 and int(E["horses"]) <= int(Supply.caps(db, E)["herd"]), "the stables breed horses up to the herd's size")
	# an old profile gains the economy
	var old := {"bpa": Progress.fresh()}
	old["bpa"].erase("econ")
	Progress.ensure(old, db)
	ok(old["bpa"].has("econ") and int(old["bpa"]["econ"]["food"]) == 9, "an older save gains the village economy")

