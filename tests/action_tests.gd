extends SceneTree
## Headless rule tests for the shared battle engine (BattleSim, scripts/action/sim.gd, which the deck battles run on), the
## King (look, origins), the sound mixer and the army's economy (Supply).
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
	test_sim_basics()
	test_commands()
	test_batch1()
	test_benchmark()
	test_king()
	test_sound()
	test_army_economy()
	test_interpolation()
	print("action tests: %d checks, %d failures" % [checks, fails])
	quit(1 if fails > 0 else 0)


func open_map() -> Dictionary:
	var S := 150
	var b := PackedByteArray()
	b.resize(S * S)
	return {"w": S, "h": S, "tile": 16, "blocked": b}


## A battle with the starting deck's companies (as a deck battle builds them: DeckCards.sim_squad), the king at 1200, 1200.
func make_sim() -> BattleSim:
	var sim := BattleSim.new(db, open_map(), 3)
	var r := DeckRun.new(db, 5)
	var squads: Array = []
	for st in r.stacks:
		var q := DeckCards.sim_squad(db, st["card"], 1.0)
		q["n"] = int(st["troops"])
		squads.append(q)
	sim.setup_army({"squads": squads, "doctrine": {}, "mods": {}, "faction": "militia", "ability": "levy"}, Vector2(1200, 1200), db.act["general"])
	return sim


## The first soldier of a ranged company (-1 if none).
func first_ranged(sim: BattleSim) -> int:
	for k in range(1, sim.n):
		if sim.role[k] == BattleSim.R_RANGED:
			return k
	return -1


func run(sim: BattleSim, secs: float) -> void:
	var steps := int(secs * 30.0)
	for k in steps:
		if k % 12 == 0:
			sim.update_flow(sim.pos[0])
		sim.step(1.0 / 30.0)


func test_sim_basics() -> void:
	var sim := make_sim()
	ok(sim.soldiers_alive() > 10, "militia fields many soldiers")
	for k in 6:
		sim.spawn_monster("bog_lurker", Vector2(1300 + k * 6, 1200))
	run(sim, 20.0)
	ok(sim.stats["kills"] >= 6, "army kills nearby monsters on its own (got %d)" % sim.stats["kills"])
	ok(not sim.general_dead, "general survives a small fight")


func test_commands() -> void:
	var sim := make_sim()
	ok(sim.command("charge", Vector2(1400, 1200)), "charge works")
	ok(not sim.command("charge", Vector2(1400, 1200)), "charge has a cooldown")
	ok(sim.command("hold"), "hold works")
	ok(sim.mode == BattleSim.Mode.HOLD, "hold mode set")
	ok(sim.use_ability(Vector2(1300, 1200)), "army ability fires")
	ok(sim._buff("dmg") > 0.0, "the army ability (Rouse the Levy) raises damage")
	ok(not sim.use_ability(Vector2(1300, 1200)), "ability has a cooldown")
	# Rally pulls soldiers back into formation
	var r := make_sim()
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
	var p := make_sim()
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


func test_batch1() -> void:
	# banner aura and morale
	var sim := make_sim()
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
	var so := make_sim()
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
	var st := make_sim()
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
	var c := make_sim()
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
	var sw := make_sim()
	var lurker := sw.spawn_monster("bog_lurker", sw.pos[1] + Vector2(6, 0))
	h0 = sw.hp[1]
	sw.damage(1, 10.0, lurker, false)
	var plain := h0 - sw.hp[1]
	sw.command("rally")
	h0 = sw.hp[1]
	sw.damage(1, 10.0, lurker, false)
	ok(h0 - sw.hp[1] < plain * 0.7, "rallied soldiers shrug off swarms")
	var ca := make_sim()
	var toad := ca.spawn_monster("lantern_toad", ca.pos[0] + Vector2(300, 0))
	var before := ca._dmg_mult(1, toad)
	ca.command("charge", ca.pos[toad])
	ok(ca._dmg_mult(1, toad) > before * 1.5, "charging the archer line pays off")
	# shield wall: blocked from the front, open from behind
	var sh := make_sim()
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
	var bs := make_sim()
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
	var rp := make_sim()
	var wolf := rp.spawn_monster("dire_wolf", rp.pos[0] + Vector2(8, 0))
	rp.gen_face = Vector2.RIGHT
	rp.gen_block = true
	rp.gen_block_t = 0.05
	rp.cd[1] = 5.0
	rp.pos[1] = rp.pos[0] + Vector2(-10, 0)
	rp._build_grid()
	rp.damage(0, 20.0, wolf, false)
	ok(rp._buff("riposte") > 0.0 and rp.cd[1] == 0.0, "a parry readies a riposte from nearby soldiers")
	# barricades block, then open when broken
	var br := make_sim()
	var bp := br.pos[0] + Vector2(160, 0)
	var bar := br.spawn_monster("barricade", bp)
	ok(br._tile_blocked(bp), "a barricade blocks its tile")
	br.damage(bar, 99999.0, 0, false)
	ok(not br._tile_blocked(bp) and int(br.stats["kills"]) == 0, "a broken barricade opens the way (and isn't a kill)")
	# burrowers: holding blunts the eruption
	var bu := make_sim()
	bu.command("hold")
	bu.telegraphs.append({"kind": "burrow", "pos": bu.pos[1], "t": 0.0, "tmax": 0.01, "dmg": 30.0, "team": 0, "r": 26.0, "src": -1, "mid": "burrower", "hp": 1.0})
	h0 = bu.hp[1]
	bu.step(0.05)
	ok(bu.monsters_alive() >= 1 and h0 - bu.hp[1] < 15.0, "burrowers erupt, but a holding army takes little")
	# weather and night
	var wx := make_sim()
	var wa := first_ranged(wx)
	var r0 := wx.reach[wa]
	wx.set_weather("rain", true)
	ok(wa > 0 and wx.reach[wa] < r0 and wx.mon_dmg_mult > 1.0, "rain shortens bows; night makes monsters hit harder")
	# general classes
	var cl := make_sim()
	var gc := GeneralCtl.new()
	gc.setup(cl, db, {}, "marshal")
	ok(cl.aura_r > 120.0 and float(cl.mods["cmd_cd"]) >= 0.25, "the Marshal has a wide aura and faster commands")


func test_benchmark() -> void:
	var sim := make_sim()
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
	ok(Supply.build(db, b, "workshop", "wagons"), "Workshop: an upgrade can be chosen and built")
	ok(not Supply.workshop_offer(db, E).has("wagons"), "a taken workshop upgrade isn't offered again")
	Supply.build(db, b, "stables")
	var h0 := int(E["horses"])
	ok(Supply.breed(db, E) > 0 and int(E["horses"]) > h0 and int(E["horses"]) <= int(Supply.caps(db, E)["herd"]), "the stables breed horses up to the herd's size")
	# an old profile gains the economy
	var old := {"bpa": Progress.fresh()}
	old["bpa"].erase("econ")
	Progress.ensure(old, db)
	ok(old["bpa"].has("econ") and int(old["bpa"]["econ"]["food"]) == 9, "an older save gains the village economy")



## The field ticks the sim at a fixed rate and draws the units between the last two ticks (UnitRender.ipos).
func test_interpolation() -> void:
	var sim := make_sim()
	for k in 10:
		sim.step(0.05)
	sim.save_prev()
	var before := sim.pos[0]
	sim.pos[0] = before + Vector2(20, 0)
	ok(sim.pos_prev[0] == before, "save_prev keeps its own copy of the positions")
	var core := UnitRender.new()
	core.sim = sim
	core.alpha = 0.25
	ok(core.ipos(0).distance_to(before + Vector2(5, 0)) < 0.01, "a unit is drawn a quarter of the way into the step")
	core.alpha = 1.0
	ok(core.ipos(0) == sim.pos[0], "at the tick, where the sim has it")
	sim.pos[0] = before + Vector2(400, 0)
	core.alpha = 0.5
	ok(core.ipos(0) == sim.pos[0], "a jump (teleport, respawn) is not smeared across the step")
