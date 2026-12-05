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
	elif OS.get_environment("VERBOSE") != "":
		print("ok  ", msg)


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
	test_battalion_routes()
	print("action tests: %d checks, %d failures" % [checks, fails])
	quit(1 if fails > 0 else 0)


func open_map() -> Dictionary:
	var S := 150
	var b := PackedByteArray()
	b.resize(S * S)
	return {"w": S, "h": S, "tile": 16, "blocked": b}


## A battle with a small starting muster's companies (as a deck battle builds them: DeckCards.sim_squad), the king at 1200, 1200.
func make_sim() -> BattleSim:
	var sim := BattleSim.new(db, open_map(), 3)
	var squads: Array = []
	for rid in ["spear_band", "club_band", "slingers"]:  # (a run starts with no troops: the old starting three)
		var c := DeckCards.make(db, "recruit", rid, 0, str(db.deck_rec["units"][rid]["r"]))
		var q := DeckCards.sim_squad(db, c, 1.0)
		q["n"] = int(c["n"])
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
	var full_ok := true
	var bloods := {}
	var eras := {}
	for s in 40:
		var kf := KingLook.random(db, 500 + s, true)
		bloods[int(kf["blood"])] = true
		eras[str(kf.get("era", ""))] = true
		if King3D.available():
			for cat in King3D.CATS + ["build"]:
				if not King3D.has_option(cat, str(kf.get(cat, ""))):
					full_ok = false
	ok(full_ok and bloods.size() > 1 and (eras.size() > 2 or not King3D.available()), "Randomise all rolls valid looks across eras and blood colours")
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
	var wild: Array = r4.start_hand.filter(func(h): return bool(h.get("wild", false)))
	ok(wild.size() == 1 and bool(wild[0].get("premium", false)), "Merchant origin: the starting hand's wildcard is premium")
	var wi := r4.start_hand.find(wild[0])
	var others: Array = range(r4.start_hand.size()).filter(func(i): return i != wi)
	r4.pick_start([wi] + others.slice(0, r4.start_pick_n() - 1))
	var best := 0
	for c in r4.open_pack()["offers"]:
		best = maxi(best, DeckCards.rar_i(c["r"]))
	ok(best >= 2, "Merchant origin: the premium wildcard holds a Rare or better")


## The mixer: a busy melee can't pile up copies of one sound; new and old effect names exist; buses are set up.
func test_sound() -> void:
	var snd: Node = load("res://scripts/core/sound.gd").new()
	var started := 0
	for k in 60:
		if snd.allow("hit", 10.0 + k * 0.0005, 0):
			started += 1
	ok(started == 1, "60 hits in the same instant start only one sound")
	ok(snd.allow("hit", 10.2, 0) and not snd.allow("hit", 10.4, 3), "a hit can play again after the gap, but never past its live-copy cap")
	var bed_ok := 0
	for k in 20:
		if snd.bed_allow(20.0 + k * 0.001, 0, 16):
			bed_ok += 1
	ok(bed_ok == snd.BED_BURST and snd.bed_allow(20.5, 0, 16) and not snd.bed_allow(21.0, 12, 16),
		"the fight's small sounds share a budget of starts and leave voices free for the war cries")
	ok(snd.stem("warcry_gunpowder") == "warcry" and snd.stem("shot_far") == "shot_far" and snd.allow("warcry_modern", 30.0, 0)
		and not snd.allow("warcry_modern", 31.0, 0), "era sounds share their stem's limit (one war cry at a time)")
	ok(snd.era_of("napoleon") == "gunpowder" and snd.era_of("rome") == "ancient" and snd.era_of("future") == "future"
		and snd.era_of("") == "medieval", "every battlefield era set has a sound era")
	snd.free()
	var era_ok := true
	for e in ["ancient", "medieval", "gunpowder", "modern", "future"]:
		for base in ["warcry", "signal"]:
			if not ResourceLoader.exists("res://assets/audio/%s_%s.ogg" % [base, e]):
				era_ok = false
				print("  missing sound %s_%s" % [base, e])
	for n in ["loop_melee", "loop_volleys", "cannon_far", "bark_alarm", "bark_cheer", "bark_call"]:
		if not ResourceLoader.exists("res://assets/audio/%s.ogg" % n):
			era_ok = false
			print("  missing sound ", n)
	for n in ["clang_4", "death_4", "bow_2", "shot_musket_2", "shot_rifle_2", "shot_energy_2", "shot_far", "impact_thunk"]:
		if not ResourceLoader.exists("res://assets/audio/%s.wav" % n):
			era_ok = false
			print("  missing sound ", n)
	ok(era_ok, "every era has its war cry and signal; the fight has its steel, shots, death cries and murmur")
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


## The King's account (data/economy.json): leadership and the wounded's recovery; the retired village's stores and
## buildings are gone.
func test_army_economy() -> void:
	var b := Progress.fresh()
	var E := Supply.acct(db, b)
	ok(is_equal_approx(float(Supply.caps(db, E)["heal"]), float(db.econ["heal"])), "a new King's wounded recover at the base rate")
	E["lead"]["ranks"]["recovery"] = 2
	ok(float(Supply.caps(db, E)["heal"]) > float(db.econ["heal"]), "Recovery ranks heal more")
	ok(not E.has("materials") and not db.econ.has("buildings"), "no village stores or buildings")
	# an old profile gains the account
	var old := {"bpa": Progress.fresh()}
	old["bpa"].erase("econ")
	Progress.ensure(old, db)
	ok(old["bpa"].has("econ") and int(old["bpa"]["econ"]["lead"]["level"]) == 0, "an older save gains the King's account")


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


# ------------------------------------------------------------------ battalions on routes (design v2 section 17)
## What BattalionCtl reads from the battlefield (DeckField): the sim, the run, the map, the squads, the old company plans.
class FieldStub extends Node:
	var sim: BattleSim
	var run: DeckRun
	var map: DeckMap
	var squads := {}
	var autopilot := false
	func plan_of(_c: Dictionary, _x: int, _cols: int) -> String:
		return "charge"
	func route(_tm: int, _plan: String, _from: Vector2) -> Array:
		return []


## A battle of battalions: `bats` is [{cards: [[recruit id, rank], ..], route: [[x, y], ..], trigger: [kind, v], end}];
## the enemy is a block of `foes` club men standing guard at plot `foe_at` (plot units). Built as DeckField builds one.
func bat_battle(bats: Array, foes: int, foe_at: Vector2, seed_ := 7) -> FieldStub:
	var r := DeckRun.new(db, seed_)
	for s in r.stacks.duplicate():
		r.board.bench(int(s["sid"]))
	r.stacks.clear()
	r.battalions.clear()
	r.next_bid = 1
	var x := 2
	for B in bats:
		var bid := r.new_battalion("B%d" % r.next_bid, true)
		r.battalion(bid)["at"] = [x, 0]
		var used := {}
		for cr in B["cards"]:
			var sid := r.add_card(DeckCards.make(db, "recruit", str(cr[0]), 0, "common"))
			r.board.bench(sid)
			var row := {"front": 0, "second": 1, "middle": 1, "support": 2, "rear": 2}[str(cr[1])] as int
			var col := int(used.get(row, 0))
			used[row] = col + 1
			r.board.place[Vector2i(x + col, row)] = sid
		x += 6
		r.set_route(bid, B.get("route", []))
		var tr: Array = B.get("trigger", ["now", 0])
		r.set_trigger(bid, str(tr[0]), int(tr[1]))
		r.set_end(bid, str(B.get("end", "hold")))
	var F := FieldStub.new()
	F.run = r
	F.map = DeckMap.build(db, r, 3)
	F.sim = BattleSim.new(db, F.map.to_sim_map(), seed_)
	var sim := F.sim
	var build := {"squads": [], "doctrine": {}, "mods": {}, "faction": "militia", "ability": "levy"}
	var dep := r.deployed()
	for d in dep:
		var q := DeckCards.sim_squad(db, d["card"], 1.0)
		q["n"] = int(d["troops"])
		F.squads[build["squads"].size()] = {"sid": int(d["sid"]), "tile": d["tile"], "card": d["card"]}
		build["squads"].append(q)
	sim.setup_army(build, F.map.gate(), db.act["general"])
	var by_squad := {}
	for i in range(1, sim.n):
		if not by_squad.has(sim.squad[i]):
			by_squad[sim.squad[i]] = []
		by_squad[sim.squad[i]].append(i)
	for si in by_squad:
		sim.posted[si] = true
		var c: Vector2 = F.map.post(F.squads[si]["tile"])
		var ids: Array = by_squad[si]
		for k in ids.size():
			sim.pos[ids[k]] = c + Vector2((k % 5 - 2) * 5.0, (k / 5) * 4.0 - 4.0)
			sim.anchor[ids[k]] = sim.pos[ids[k]]
	sim.line_mode = true
	if foes > 0:
		var q2 := DeckCards.sim_squad(db, DeckCards.make(db, "recruit", "club_band", 0, "common"), 1.0)
		var fp := Battalions.route_px(F.map, [foe_at.x, foe_at.y])
		var ids2: Array = []
		for k in foes:
			ids2.append(sim.spawn_deck_enemy(q2, fp + Vector2((k % 6 - 2.5) * 6.0, (k / 6) * 5.0)))
		sim.add_company(1, ids2, "guard", [], fp)
	F.set_meta("ctl", BattalionCtl.new().deploy(F, by_squad, true))
	return F


func bat_run(F: FieldStub, secs: float, until := Callable()) -> float:
	var ctl: BattalionCtl = F.get_meta("ctl")
	var dt := 0.05
	var t0 := ctl.t
	while ctl.t - t0 < secs:
		F.sim.save_prev()
		F.sim.step(dt)
		ctl.tick(dt)
		if until.is_valid() and until.call():
			break
	return ctl.t


func test_battalion_routes() -> void:
	# 1. a battalion follows its drawn route in formation: every man keeps his slot round the moving anchor
	var F := bat_battle([{"cards": [["club_band", "front"], ["slingers", "second"]], "route": [[3.0, -4.0], [8.0, -6.0]], "end": "hold"}], 0, Vector2.ZERO)
	var ctl: BattalionCtl = F.get_meta("ctl")
	var st: Dictionary = ctl.bats[0]
	var slot := func(i: int) -> Vector2:
		var ci: int = F.sim.unit_comp[i]
		return (F.sim.comps[ci]["offs"][i] as Vector2) + (st["off"][ci] as Vector2)
	var goal := Battalions.route_px(F.map, [8.0, -6.0])
	var worst := [0.0, 0.0]  # (lambdas capture locals by value: keep the tally in an array)
	var t_end := bat_run(F, 30.0, func():
		# the block's shape: each man's place relative to the block's centre against his slot relative to the slots'
		var ids: Array = st["ids"]
		var cp := Vector2.ZERO
		var co := Vector2.ZERO
		for i in ids:
			cp += F.sim.pos[i] / ids.size()
			co += (slot.call(i) as Vector2) / ids.size()
		var mean := 0.0
		for i in ids:
			var d := (F.sim.pos[i] - cp).distance_to((slot.call(i) as Vector2) - co)
			mean += d / ids.size()
			worst[0] = maxf(worst[0], d)
		worst[1] = maxf(worst[1], mean)
		return str(st["state"]) == "end")
	ok(str(st["state"]) == "end" and ctl.anchor(st).distance_to(goal) < 14.0, "a battalion marches its route to the last waypoint (%.1fs, %s)" % [t_end, str(ctl.anchor(st))])
	ok(worst[1] < 12.0, "its men keep their places in the block on the march (mean off-slot at worst %.1f px, one man %.1f)" % [worst[1], worst[0]])
	ok(ctl.events.any(func(e): return str(e["kind"]) == "arrive"), "the arrival is logged")
	# 2. After N seconds: it stands until then
	F = bat_battle([{"cards": [["club_band", "front"]], "route": [[3.0, -6.0]], "trigger": ["after", 4]}], 0, Vector2.ZERO)
	ctl = F.get_meta("ctl")
	st = ctl.bats[0]
	var a0: Vector2 = ctl.anchor(st)
	bat_run(F, 3.5)
	var still := (ctl.anchor(st)).distance_to(a0) < 2.0
	bat_run(F, 2.0)
	ok(still and str(st["state"]) == "march" and float(st["fired_t"]) >= 4.0, "After 4 s: it waits, then marches (fired at %.1f)" % float(st["fired_t"]))
	# 3. hammer and anvil: the anvil marches straight in; the hammer, set to move When the anvil engages, rides round
	F = bat_battle([
		{"cards": [["shield_bearers", "front"], ["club_band", "front"]], "route": [[4.0, -12.0]], "end": "engage"},
		{"cards": [["war_chariot", "front"]], "route": [[11.0, -8.0], [7.5, -13.5]], "trigger": ["engages", 1], "end": "engage"}], 40, Vector2(4.5, -13.5))
	ctl = F.get_meta("ctl")
	var anvil: Dictionary = ctl.by_bid[1]
	var hammer: Dictionary = ctl.by_bid[2]
	var waited := [true]
	bat_run(F, 60.0, func():
		if not bool(anvil["ever"]) and str(hammer["state"]) != "wait":
			waited[0] = false
		return bool(hammer["ever"]))
	ok(waited[0] and float(hammer["fired_t"]) >= float(anvil["contact_t"]) and float(anvil["contact_t"]) > 0.0,
		"When X engages: the hammer waits for the anvil's contact (%.1fs), then goes (%.1fs)" % [float(anvil["contact_t"]), float(hammer["fired_t"])])
	ok(bool(hammer["ever"]) and float(hammer["contact_t"]) - float(anvil["contact_t"]) < 25.0, "both battalions are in the fight at the same time (hammer in at %.1fs; %s at %s, foes left %d)" % [float(hammer["contact_t"]), str(hammer["state"]), str(ctl.anchor(hammer)), range(F.sim.n).filter(func(i): return F.sim.team[i] == 1 and F.sim.alive[i] == 1).size()])
	# 4. contact: a marching battalion halts at the enemy line and fights (it doesn't walk through)
	F = bat_battle([{"cards": [["club_band", "front"], ["spear_band", "front"]], "route": [[3.0, -20.0]], "end": "hold"}], 18, Vector2(3.5, -9.0))
	ctl = F.get_meta("ctl")
	st = ctl.bats[0]
	bat_run(F, 30.0, func(): return str(st["state"]) == "contact")
	var foe_y := Battalions.route_px(F.map, [3.5, -9.0]).y
	ok(str(st["state"]) == "contact" and (ctl.anchor(st)).y > foe_y - 20.0, "a battalion halts at contact instead of marching through (%s)" % str(st["state"]))
	ok(not ctl.arcs_of(1).is_empty() and ctl.contacts.any(func(c): return int(c["bid"]) == 1),
		"its footprint touches theirs: a contact on its %s" % str(ctl.arcs_of(1)))
	# 4b. arcs: front, flanks and rear against the way a box faces
	var up := Vector2.UP
	ok(BattalionCtl.arc_of(up, Vector2(0, -10), 0.5) == "front" and BattalionCtl.arc_of(up, Vector2(0, 10), 0.5) == "rear"
		and BattalionCtl.arc_of(up, Vector2(-10, 0), 0.5) == "left" and BattalionCtl.arc_of(up, Vector2(10, 0), 0.5) == "right",
		"contact arcs: front, left, right and rear of the way a box faces")
	# 4c. flanked: a box holding its ground, foes come at its side; and no pass-through for a company riding a route
	F = bat_battle([{"cards": [["shield_bearers", "front"], ["club_band", "front"]], "route": [], "end": "hold"}], 0, Vector2.ZERO)
	ctl = F.get_meta("ctl")
	st = ctl.bats[0]
	var bc: Vector2 = ctl.anchor(st)
	var q3 := DeckCards.sim_squad(db, DeckCards.make(db, "recruit", "club_band", 0, "common"), 1.0)
	var ids3: Array = []
	for k in 12:
		ids3.append(F.sim.spawn_deck_enemy(q3, bc + Vector2(260.0 + (k % 4) * 6.0, (k / 4) * 5.0)))
	# they ride a route that runs right through the box and on behind it
	var eci := F.sim.add_company(1, ids3, "flank_r", [bc + Vector2(-260.0, 0.0), bc + Vector2(-260.0, 300.0)], bc + Vector2(260.0, 0.0))
	F.sim.comps[eci]["lock"] = true
	var min_x := [INF]
	bat_run(F, 25.0, func():
		var ec := Vector2.ZERO
		var n := 0
		for i in ids3:
			if F.sim.alive[i] == 1:
				ec += F.sim.pos[i]
				n += 1
		if n > 0:
			min_x[0] = minf(min_x[0], (ec / n).x)
		return false)
	ok(ctl.events.any(func(e): return str(e["kind"]) == "flanked" and str(e["arc"]) in ["left", "right"]) and int(ctl.stats[1]["flanked"]) >= 1,
		"a blow on a box's side is logged as a flank (%d)" % int(ctl.stats[1]["flanked"]))
	ok((F.sim.comps[eci]["wps"] as Array).is_empty() and min_x[0] > bc.x - 40.0,
		"no pass-through: the riders stop where they meet the box (their centre got to %.0f, the box's at %.0f)" % [min_x[0] - bc.x, 0.0])
	# 4d. [terrain] rough ground slows a march (BattleSim.ground_k): the same route takes longer through woods
	var t_open := 0.0
	var t_wood := 0.0
	for rough in [false, true]:
		F = bat_battle([{"cards": [["club_band", "front"]], "route": [[3.0, -8.0]], "end": "hold"}], 0, Vector2.ZERO)
		ctl = F.get_meta("ctl")
		st = ctl.bats[0]
		if rough:
			F.sim.ground_k.resize(F.sim.mw * F.sim.mh)
			F.sim.ground_k.fill(0.6)
		var tt := bat_run(F, 40.0, func(): return str(st["state"]) == "end")
		if rough:
			t_wood = tt
		else:
			t_open = tt
	ok(t_wood > t_open * 1.3, "rough ground slows the march (%.1fs through woods, %.1fs in the open)" % [t_wood, t_open])
	# 5. On signal, and a mid-battle Re-order
	F = bat_battle([{"cards": [["club_band", "front"]], "route": [[3.0, -4.0]], "trigger": ["signal", 0]},
		{"cards": [["spear_band", "front"]], "route": [], "end": "hold"}], 0, Vector2.ZERO)
	ctl = F.get_meta("ctl")
	bat_run(F, 2.0)
	ok(str(ctl.by_bid[1]["state"]) == "wait" and ctl.sound_horn() and not ctl.sound_horn(), "On signal: it waits for the horn, which sounds once")
	bat_run(F, 0.3)
	ok(str(ctl.by_bid[1]["state"]) == "march", "the horn releases it")
	var to := Battalions.route_px(F.map, [9.0, -5.0])
	ok(ctl.reorder(2, [to], "hold") and int(ctl.charges["reorder"]) == 1 and not ctl.reorder(2, [to]), "Re-order spends a charge; the shared gap blocks the next command")
	bat_run(F, 25.0, func(): return str(ctl.by_bid[2]["state"]) == "end")
	ok(ctl.anchor(ctl.by_bid[2]).distance_to(to) < 14.0, "a re-ordered battalion marches its new route")
	ok(F.sim.no_rout, "no routing in battalion battles")
	# 5b. [hold] Hold the Line (section 11.3): a braced box takes less from the front (not the rear) and a charge breaks on it
	F = bat_battle([{"cards": [["shield_bearers", "front"], ["club_band", "front"]], "route": [], "end": "hold"}], 0, Vector2.ZERO)
	ctl = F.get_meta("ctl")
	st = ctl.bats[0]
	F.sim.pos[0] = ctl.anchor(st) + Vector2(0, 30)  # the king beside the box
	ok(ctl.hold_line() and str(st["state"]) == "brace" and (st["ids"] as Array).all(func(i): return F.sim.brace.has(i)),
		"Hold the Line: a box near the king braces")
	var i0: int = (st["ids"] as Array)[0]
	var qf := DeckCards.sim_squad(db, DeckCards.make(db, "recruit", "club_band", 0, "common"), 1.0)
	var jf := F.sim.spawn_deck_enemy(qf, F.sim.pos[i0] + Vector2(0, -30))
	var jr := F.sim.spawn_deck_enemy(qf, F.sim.pos[i0] + Vector2(0, 30))
	var took := func(j: int) -> float:
		var tot := 0.0
		for k in 40:
			F.sim.hp[i0] = 1e6
			F.sim.damage(i0, 10.0, j, false)
			tot += 1e6 - F.sim.hp[i0]
		return tot
	var tf: float = took.call(jf)
	var tr: float = took.call(jr)
	ok(tf < tr * 0.8, "braced: blows from the front are cut, from the rear not (%.0f against %.0f)" % [tf, tr])
	F.sim.mstate[jf] = 2
	F.sim.hp[i0] = 1e6
	F.sim.damage(i0, 10.0, jf, false)
	ok(F.sim.stun[jf] >= 1.0 and F.sim.mstate[jf] == 0, "a charge into a braced front breaks on it (the charger stunned)")
	# [rally] Rally to the Standard: the ranks close, except in a box Encircled (in contact on 3 arcs)
	var C0: Dictionary = F.sim.comps[int(st["cis"][0])]
	var front_i := -1
	for i in C0["ids"]:
		if front_i < 0 or (C0["offs"][i] as Vector2).y < (C0["offs"][front_i] as Vector2).y:
			front_i = i
	var hole: Vector2 = C0["offs"][front_i]
	F.sim.alive[front_i] = 0
	st["arcs"] = {"front": 1, "left": 1, "right": 1}
	ctl.gap = 0.0
	ok(ctl.rally() and not (C0["ids"] as Array).any(func(i): return F.sim.alive[i] == 1 and C0["offs"][i] == hole),
		"Rally: an Encircled box (3 arcs) can't re-form")
	st["arcs"] = {}
	ctl.gap = 0.0
	ctl.charges["rally"] = 1
	ok(ctl.rally() and (C0["ids"] as Array).any(func(i): return F.sim.alive[i] == 1 and C0["offs"][i] == hole),
		"Rally: otherwise the living close up into the gap at the front")
	# [formations] (section 17.9): a square has no weak flank; a column's side is weaker than plain; a shield wall's front holds
	var fi: int = (st["ids"] as Array)[1]
	var side_foe := F.sim.spawn_deck_enemy(qf, F.sim.pos[fi] + Vector2(40, 0))
	F.sim.target[fi] = jf
	F.sim.pos[jf] = F.sim.pos[fi] + Vector2(0, -30)
	F.sim.form_fx.clear()
	var plain := F.sim._facing_mult(fi, side_foe)
	F.sim.form_fx[fi] = [0.0, 1.0, 1.0, 1.0, 1.0, 1.0]
	var sq := F.sim._facing_mult(fi, side_foe)
	F.sim.form_fx[fi] = [0.0, 1.3, 0.0, 1.0, 1.0, 1.0]
	var col := F.sim._facing_mult(fi, side_foe)
	F.sim.form_fx[fi] = [0.2, 1.0, 0.0, 1.0, 1.0, 1.0]
	var wall := F.sim._facing_mult(fi, jf)
	ok(plain > 1.0 and sq == 1.0 and col > plain and absf(wall - 0.8) < 0.01,
		"formations: a square has no flank (%.2f), a column's side is weaker (%.2f > %.2f), a shield wall's front holds (%.2f)" % [sq, col, plain, wall])
	F.sim.form_fx.clear()
	# 6. cheap: the controller's tick
	var t0 := Time.get_ticks_usec()
	for k in 200:
		ctl.tick(0.1)
	var us := (Time.get_ticks_usec() - t0) / 200.0
	ok(us < 500.0, "a battalion tick costs %.0f us (2 battalions)" % us)
	print("  battalion tick: %.0f us" % us)
