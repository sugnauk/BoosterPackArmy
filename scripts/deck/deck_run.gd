class_name DeckRun
extends RefCounted
## One deckbuilder run: ten waves against armies from the 100-army roster, a board you grow, a roster of stacks you
## recruit from boosters, gold and camp HP. Pure and seeded; the screens only call into this.

var db: DataDB
var seed := 1
var rng := RandomNumberGenerator.new()
var wave := 1
var gold := 0
var camp := 10
var board: DeckBoard
var stacks: Array = []   # {sid, card, troops}
var next_sid := 1
var plan: Array = []     # the ten waves, decided up front from the seed
var pack: Dictionary = {}  # the pack being opened: {kind, tier, offers, kept: []}
var pending: Array = []  # packs waiting to be opened (one standard per round + boss premiums)
var claimed := {}        # wave -> true once its reward is paid
var expansions := 0
var beaten: Array = []   # armies defeated (their cards turn up in packs)
var state := "plan"      # plan, combat, over
var won_run := false
var history: Array = []  # per-wave reports
var lost_total := 0
var kills_total := 0
var retinue := -1  # sid of the stack that marches with the king (-1: the king leads alone)
var RUN: Dictionary


func _init(db_: DataDB, seed_: int) -> void:
	db = db_
	seed = seed_
	rng.seed = seed_
	RUN = db.deck_run
	camp = int(RUN["camp_hp"])
	gold = int(RUN["start_gold"])
	board = DeckBoard.new(int(RUN["board"]["cols"]), int(RUN["board"]["rows"]))
	for mid in RUN["starter"]:
		var sid := add_card(DeckCards.make(db, "monster", mid, 0, db.deck_m[mid]["r"]))
	# starter formation: husk and goblin in front, archer behind
	var mid := board.cols / 2
	var front := 0
	for s in stacks:
		if DeckCards.is_front(db, s["card"]):
			board.put(int(s["sid"]), Vector2i(clampi(mid - 1 + front, 0, board.cols - 1), 0))
			front += 1
		else:
			board.put(int(s["sid"]), Vector2i(mid, 1))
	_plan_waves()
	pending.append({"kind": "choice", "tier": tier_for_wave(wave)})


# ------------------------------------------------------------------ waves
func lanes_for(w: int) -> int:
	var L: Dictionary = RUN["lanes"]
	return mini(int(L["max"]), int(L["base"]) + (w - 1) / int(L["every"]))


## The campaign: one wave per army, in roster order (the user's list, 1 to 100). Every 5th wave the army's commander
## leads it as a boss, alternating a lane charge and a barrage. Waves past the last are Endless (see wave_def).
func _plan_waves() -> void:
	plan.clear()
	for w in range(1, int(RUN["waves"]) + 1):
		plan.append(_wave_entry(w))


## The king's origin: a small edge at the start of the run (data/action.json king.origins).
func apply_origin(oid: String) -> void:
	match oid:
		"highland":
			var sid := add_card(DeckCards.make(db, "monster", "bog_spear", 0, db.deck_m["bog_spear"]["r"]))
			for t in board.tiles():
				if board.at(t) < 0 and t.y == 1:
					board.put(sid, t)
					break
		"coastal":
			gold += 5
		"holy":
			camp += 1
		"merchant":
			if not pending.is_empty():
				pending[0] = {"kind": "premium", "army": wave_def(1)["army"]}


func is_boss_wave(w: int) -> bool:
	return w % int(RUN["boss_every"]) == 0


func is_endless(w: int = -1) -> bool:
	return (wave if w < 0 else w) > int(RUN["waves"])


func rarity_for(w: int) -> String:
	var bands: Array = RUN["rarity_bands"]
	for i in bands.size():
		if w <= int(bands[i]):
			return DeckCards.RAR[i]
	return DeckCards.RAR[mini(bands.size(), DeckCards.RAR.size() - 1)]


func troops_for(w: int) -> int:
	var E: Dictionary = RUN["enemy_troops"]
	var n := float(E["base"]) * pow(1.0 + float(E["lin"]) * (w - 1), float(E["pow"]))
	if is_endless(w):
		n *= 1.0 + float(RUN["endless"]["troop_step"]) * (w - int(RUN["waves"]))
	return int(round(n))


func _wave_entry(w: int) -> Dictionary:
	var fids: Array = db.deck_f.keys()
	var army: String
	var mix: Array = []
	var stat := 1.0
	if not is_endless(w):
		var order: Array = RUN.get("wave_order", fids)
		army = order[(w - 1) % order.size()]
	else:
		var prng := RandomNumberGenerator.new()
		prng.seed = seed * 17 + w * 131
		var mr: Array = RUN["endless"]["mix"]
		var k := prng.randi_range(int(mr[0]), int(mr[1]))
		while mix.size() < k:
			var f: String = fids[prng.randi() % fids.size()]
			if not mix.has(f):
				mix.append(f)
		army = mix[0]
		stat = 1.0 + float(RUN["endless"]["stat_step"]) * (w - int(RUN["waves"]))
	var boss := ""
	var troops := troops_for(w)
	if is_boss_wave(w):
		# ranged armies drop a barrage; everyone else charges down a lane
		boss = "area" if (RUN.get("boss_area_mechs", []) as Array).has(db.deck_f[army]["mechanic"]) else "lane"
		troops = int(round(troops * float(RUN.get("boss_escort", 1.0))))
	return {"wave": w, "army": army, "mix": mix, "rarity": rarity_for(w), "boss": boss, "troops": troops, "stat": stat,
		"boss_mult": 1.0 + (w / int(RUN["boss_every"]) - 1) * 0.15 if boss != "" else 1.0}


## The plan entry for wave w, generating Endless waves on demand.
func wave_def(w: int) -> Dictionary:
	while plan.size() < w:
		plan.append(_wave_entry(plan.size() + 1))
	return plan[w - 1]


## The wave about to be fought, with lanes and boss telegraphs worked out for the current board.
func next_wave() -> Dictionary:
	var W: Dictionary = wave_def(wave).duplicate(true)
	var L := mini(lanes_for(wave), board.cols)
	var lanes: Array = []
	for k in L:
		# spread evenly across the width of the battle line
		lanes.append(clampi(int(floor((k + 0.5) * board.cols / float(L))), 0, board.cols - 1))
	W["lanes"] = lanes
	if W["boss"] == "lane":
		var prng := RandomNumberGenerator.new()
		prng.seed = seed * 7 + wave
		W["boss_lane"] = lanes[prng.randi() % lanes.size()]
	elif W["boss"] == "area":
		W["area"] = area_tiles()
	return W


## Hollow Bell-style barrage: a 2x2 block of tiles, fixed for this planning phase (seeded by wave and board size).
func area_tiles() -> Array:
	var prng := RandomNumberGenerator.new()
	prng.seed = seed * 11 + wave * 101 + board.cols * 7 + board.rows
	var x := prng.randi_range(0, maxi(0, board.cols - 4))
	var y := prng.randi_range(0, maxi(0, board.rows - 4))
	var out: Array = []
	for dy in 4:
		for dx in 4:
			if x + dx < board.cols and y + dy < board.rows:
				out.append([x + dx, y + dy])
	return out


# ------------------------------------------------------------------ roster
## Squads you recruit later in the run are bigger (the war escalates on both sides).
func scale_card(c: Dictionary) -> Dictionary:
	var out := c.duplicate()
	if c["src"] != "commander":
		out["n"] = maxi(1, int(round(int(c["n"]) * (1.0 + float(RUN["recruit_growth"]) * (wave - 1)))))
	return out


func add_card(c: Dictionary) -> int:
	var k := DeckCards.key(c)
	for s in stacks:
		if DeckCards.key(s["card"]) == k:
			s["troops"] = int(s["troops"]) + int(c["n"])
			return int(s["sid"])
	var sid := next_sid
	next_sid += 1
	stacks.append({"sid": sid, "card": c, "troops": int(c["n"])})
	return sid


func stack(sid: int) -> Dictionary:
	for s in stacks:
		if int(s["sid"]) == sid:
			return s
	return {}


## Split a stack so copies can be fielded on separate tiles.
func split(sid: int) -> int:
	var s := stack(sid)
	if s.is_empty() or int(s["troops"]) < 2 or state != "plan":
		return -1
	var half := int(s["troops"]) / 2
	s["troops"] = int(s["troops"]) - half
	var nid := next_sid
	next_sid += 1
	var c: Dictionary = s["card"].duplicate()
	c["split"] = nid  # keeps the key distinct so the halves stay separate
	stacks.append({"sid": nid, "card": c, "troops": half})
	return nid


func place(sid: int, t: Vector2i) -> bool:
	if state != "plan" or stack(sid).is_empty():
		return false
	return board.put(sid, t)


func bench(sid: int) -> void:
	if state == "plan":
		board.bench(sid)


func deployed() -> Array:
	var out: Array = []
	for t in board.place:
		var s := stack(int(board.place[t]))
		if not s.is_empty() and int(s["troops"]) > 0:
			out.append({"sid": s["sid"], "card": s["card"], "troops": s["troops"], "tile": t})
	return out


func troops_total() -> int:
	var n := 0
	for s in stacks:
		n += int(s["troops"])
	return n


# ------------------------------------------------------------------ board expansion
func expand_cost() -> int:
	var E: Dictionary = RUN["expand"]
	return int(E["base"]) + int(E["step"]) * expansions


## How many columns or rows one purchase adds on this side.
func expand_n(side: String) -> int:
	return int(RUN["expand"]["cols"]) if side in ["left", "right"] else int(RUN["expand"]["rows"])


func expand(side: String) -> bool:
	var c := expand_cost()
	if state != "plan" or gold < c or not side in ["left", "right", "front", "back"]:
		return false
	gold -= c
	expansions += 1
	board.expand(side, expand_n(side))
	return true


# ------------------------------------------------------------------ packs
func tier_for_wave(w: int) -> String:
	var TB: Dictionary = RUN["tier_bands"]
	for tid in ["recruit", "veteran", "elite"]:
		if w <= int(TB[tid]):
			return tid
	return "royal"


## The pack kinds you can choose between this round.
func pack_choices() -> Array:
	var out: Array = [{"kind": "monster", "name": "Monster Pack", "desc": "Neutral recruits: goblins, archers, hexers, horns..."}]
	if not beaten.is_empty():
		var f: String = beaten[-1]
		out.append({"kind": "army", "army": f, "name": "%s Pack" % db.deck_f[f]["name"], "desc": "Recruits from the army you just beat."})
	out.append({"kind": "mixed", "name": "Mixed Pack", "desc": "Any army from the roster, plus monsters."})
	return out


func _roll_rarity(odds: Array) -> String:
	var tot := 0.0
	for x in odds:
		tot += float(x)
	var r := rng.randf() * tot
	for i in odds.size():
		r -= float(odds[i])
		if r <= 0.0 and float(odds[i]) > 0.0:
			return DeckCards.RAR[i]
	return "common"


func _offer(kind: String, army: String, odds: Array, want_front: bool) -> Dictionary:
	for attempt in 40:
		var c := {}
		var use_monster := kind == "monster" or (kind == "mixed" and rng.randf() < float(RUN["monster_share"]))
		if use_monster:
			var mids: Array = db.deck_m.keys()
			mids.sort()
			var mr := _roll_rarity(odds)
			var pool: Array = []
			for mid in mids:
				if DeckCards.rar_i(db.deck_m[mid]["r"]) <= DeckCards.rar_i(mr):
					pool.append(mid)
			var mid2: String = pool[rng.randi() % pool.size()]
			c = DeckCards.make(db, "monster", mid2, 0, db.deck_m[mid2]["r"])
		else:
			var fid := army
			if fid == "":
				var pool2: Array = beaten.duplicate() if not beaten.is_empty() and rng.randf() < 0.5 else db.deck_f.keys()
				pool2.sort()
				fid = pool2[rng.randi() % pool2.size()]
			var r := _roll_rarity(odds)
			if DeckCards.rar_i(r) >= 4 and rng.randf() < 0.4:
				c = DeckCards.make(db, "commander", fid, 0, r)
			else:
				c = DeckCards.make(db, "faction", fid, rng.randi() % db.deck_f[fid]["units"].size(), r)
		if not want_front or DeckCards.is_front(db, c):
			return c
	return DeckCards.make(db, "monster", "shield_husk", 0, "common")


## Open the next pending pack. choice: one of pack_choices() for a standard pack.
func open_pack(choice: Dictionary = {}) -> Dictionary:
	if pending.is_empty() or state != "plan" or not pack.is_empty():
		return {}
	var p: Dictionary = pending.pop_front()
	var n := int(RUN["pack"]["open"])
	var offers: Array = []
	if p["kind"] == "premium":
		var odds: Array = RUN["tier_odds"]["premium"]
		for k in n:
			offers.append(scale_card(_offer("army", p["army"], odds, k == 0)))
		# guarantee: at least one Rare or better
		var best := 0
		for c in offers:
			best = maxi(best, DeckCards.rar_i(c["r"]))
		if best < 2:
			offers[n - 1] = scale_card(DeckCards.make(db, "faction", p["army"], 0, "rare"))
		pack = {"kind": "premium", "army": p["army"], "offers": offers, "kept": [], "name": "%s Premium Pack" % db.deck_f[p["army"]]["name"]}
	else:
		var kind: String = choice.get("kind", "mixed")
		var odds2: Array = db.act["pack_tiers"][p["tier"]]["odds"]
		for k in n:
			# every standard pack seeds one frontline-capable offer
			offers.append(scale_card(_offer(kind, choice.get("army", ""), odds2, k == 0)))
		pack = {"kind": kind, "tier": p["tier"], "offers": offers, "kept": [], "name": choice.get("name", "Pack")}
	return pack


func keep(i: int) -> bool:
	if pack.is_empty() or i < 0 or i >= pack["offers"].size() or (pack["kept"] as Array).has(i):
		return false
	if pack["kept"].size() >= int(RUN["pack"]["keep"]):
		return false
	pack["kept"].append(i)
	add_card(pack["offers"][i])
	return true


func close_pack() -> void:
	pack = {}


# ------------------------------------------------------------------ combat
## The retinue, if it still exists and is deployed.
func retinue_sid() -> int:
	if retinue >= 0 and not stack(retinue).is_empty() and board.tile_of(retinue) != Vector2i(-1, -1):
		return retinue
	return -1


## Start a real-time battle (DeckField). Returns false if a booster is still open or a wave is already running.
func begin_battle() -> bool:
	if state != "plan" or not pack.is_empty():
		return false
	state = "combat"
	return true


func start_wave() -> DeckSim:
	if state != "plan" or not pack.is_empty():
		return null
	state = "combat"
	var sim := DeckSim.new(db, seed * 1000 + wave)
	sim.timeout = float(RUN["wave_timeout"])
	sim.add_allies(deployed(), board.cols, board.rows)
	sim.add_enemies(next_wave())
	sim.begin()
	return sim


## Apply a finished wave. Rewards are paid once per wave.
## Settle a wave. `out` is a result from the real-time battle (DeckField.results(): stacks, camp_dmg, king_dead) or,
## for the older tile resolver, a DeckSim.
func finish_wave(out) -> Dictionary:
	if state != "combat":
		return {}
	var res: Dictionary
	var camp_hit := 0
	var king_dead := false
	if out is DeckSim:
		res = (out as DeckSim).results()
		camp_hit = (out as DeckSim).camp_dmg
	else:
		res = out["stacks"]
		camp_hit = int(out.get("camp_dmg", 0))
		king_dead = bool(out.get("king_dead", false))
	var lost := 0
	for sid in res:
		var s := stack(int(sid))
		if s.is_empty():
			continue
		lost += int(res[sid]["lost"])
		kills_total += int(res[sid]["kills"])
		s["troops"] = int(res[sid]["troops"])
	lost_total += lost
	# empty stacks leave the roster and the board
	for s in stacks.duplicate():
		if int(s["troops"]) <= 0:
			board.bench(int(s["sid"]))
			stacks.erase(s)
	camp -= camp_hit
	var W: Dictionary = wave_def(wave)
	var report := {"wave": wave, "army": W["army"], "boss": W["boss"], "camp_dmg": camp_hit, "lost": lost, "stacks": res, "gold": 0, "king_dead": king_dead}
	if camp <= 0 or king_dead:
		camp = maxi(0, camp)
		state = "over"  # won_run stays true if the campaign was already won (a fall in Endless)
		history.append(report)
		return report
	if not claimed.has(wave):
		claimed[wave] = true
		var g := int(RUN["gold_clear"]) + int(RUN.get("gold_per_10", 0)) * (wave / 10) + (int(RUN["gold_boss"]) if W["boss"] != "" else 0)
		gold += g
		report["gold"] = g
		if not beaten.has(W["army"]):
			beaten.append(W["army"])
		if W["boss"] != "":
			pending.append({"kind": "premium", "army": W["army"]})
			report["premium"] = W["army"]
	history.append(report)
	if wave == int(RUN["waves"]) and not won_run:
		won_run = true  # the campaign is won; the run carries on into Endless
		report["victory"] = true
	var CR: Dictionary = RUN["camp_repair"]
	if wave % int(CR["every"]) == 0 and camp < int(RUN["camp_hp"]):
		camp = mini(int(RUN["camp_hp"]), camp + int(CR["hp"]))
		report["repaired"] = int(CR["hp"])
	wave += 1
	state = "plan"
	pending.push_front({"kind": "choice", "tier": tier_for_wave(wave)})
	return report
