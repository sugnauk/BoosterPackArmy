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
var beaten: Array = []   # armies defeated (the village journal records them)
var state := "plan"      # plan, combat, over
var won_run := false
var history: Array = []  # per-wave reports
var lost_total := 0
var kills_total := 0
var roster_log := {}  # sid -> {card, kills}: every company fielded this run, kept after it falls (the town's run report)
var retinue := -1  # sid of the stack that marches with the king (-1: the king leads alone)
var shop: Array = []     # boosters on sale this round: {kind, style, name, desc, price, sold}
var rerolls := 0         # paid rerolls this round (each costs one more)
var free_rerolls := 0
var RUN: Dictionary
var REC: Dictionary
# ---- the settlement camp (the village doesn't limit the army: no support cap, food, tents or horses to run short of)
var acct: Dictionary       # the village's economy state (profile bpa.econ), or a stand-in for tests
var fortified := false     # a palisade raised for the next wave
var haul := {"gold": 0, "materials": 0}  # what the expedition brings home (banked at the end)
var horses_lost := 0
var next_mult := 1.0       # the next wave's troop multiplier (rest, ambush)
var press := false
var pending_camp := false  # a camp action is due before the next wave
var returned_home := false
var last_losses := {}      # sid -> troops lost in the last wave (for resting)
var site_leg := 0
var scouted := false       # paid a scout this wave: the enemy formation is visible
var origin_heal := 0.0     # Holy See: the wounded heal more
var deeds := {}            # leadership deeds this expedition: logistics, tactics, recovery, fieldcraft
# ---- the conquest globe: the 100 stages are territories; within an age you choose which to march on next
var conquered := {}        # stage -> true once won
var at_stage := 0          # the territory the army last took (0: still at home)
# ---- the Town's king power (TownRules.power): the elite guard beside the king, the king's abilities, his small stat
# steps. Flat: it never scales with the stage. Empty: none (no town, or a test)
var town_power := {}
## A defence raid (TownRules.next_raid): a single wave of raid.stage's army with raid.troops soldiers, no boss. Empty for
## a campaign run.
var raid := {}
## The last stage of each age (I Ancient .. IX Far Future).
const AGE_END := [12, 24, 35, 46, 57, 68, 79, 90, 100]


func _init(db_: DataDB, seed_: int) -> void:
	db = db_
	seed = seed_
	rng.seed = seed_
	RUN = db.deck_run
	REC = db.deck_rec
	acct = Supply.fresh(db)
	camp = int(RUN["camp_hp"])
	gold = int(RUN["start_gold"])
	board = DeckBoard.new(int(RUN["board"]["cols"]), int(RUN["board"]["rows"]))
	for rid in REC["starter"]:
		add_card(DeckCards.make(db, "recruit", rid, 0, REC["units"][rid]["r"]))
	# starter formation: the melee stacks in front, the archers behind
	var mid := board.cols / 2
	var front := 0
	for s in stacks:
		if DeckCards.is_front(db, s["card"]):
			board.put(int(s["sid"]), Vector2i(clampi(mid - 1 + front, 0, board.cols - 1), 0))
			front += 1
		else:
			board.put(int(s["sid"]), Vector2i(mid, 1))
	board.place_king()
	_plan_waves()
	pending.append({"kind": "free", "tier": tier_for_wave(wave)})
	_roll_shop()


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
			var sid := add_card(DeckCards.make(db, "recruit", "spear_band", 0, "uncommon"))
			for t in board.tiles():
				if board.is_free(t) and t.y == 1:
					board.put(sid, t)
					break
		"coastal":
			gold += 5
		"holy":
			origin_heal = 0.1
		"merchant":
			if not pending.is_empty():
				pending[0] = {"kind": "premium"}


func is_boss_wave(w: int) -> bool:
	# the campaign's featured bosses (every fifth wave and the named leaders between); Endless keeps the rhythm
	var CB: Dictionary = db.campaign.get("bosses", {})
	if not CB.is_empty() and not is_endless(w):
		return CB.has(str(w))
	return w % int(RUN["boss_every"]) == 0


## The campaign stage's skin for wave w (its army, the six enemy types and boss in the supplied art), {} if none yet.
func skin(w: int) -> Dictionary:
	return (db.campaign.get("waves", {}) as Dictionary).get(str(w), {})


## Whether the stage's art has arrived (its six units drawn): until then it fights in the old army's look, under its
## own name and boss.
func has_art(w: int) -> bool:
	return not (skin(w).get("units", []) as Array).is_empty()


## The featured boss of wave w: the stage's boss (by the level roster), else the source army's commander.
func boss_name(w: int) -> String:
	var SK := skin(w)
	if SK.get("boss") != null and not SK.is_empty():
		return str((SK["boss"] as Dictionary)["name"])
	var bn := str((db.campaign.get("bosses", {}) as Dictionary).get(str(w), ""))
	if bn != "" and not is_endless(w):
		return bn
	return str(db.deck_f[wave_def(w)["army"]]["commander"])


# ------------------------------------------------------------------ the conquest globe
## The age (1-9) a stage belongs to; 10 for Endless.
func age_of(w: int) -> int:
	for a in AGE_END.size():
		if w <= int(AGE_END[a]):
			return a + 1
	return AGE_END.size() + 1


func age_stages(a: int) -> Array:
	var out: Array = []
	if a < 1 or a > AGE_END.size():
		return out
	for w in range(1 if a == 1 else int(AGE_END[a - 2]) + 1, int(AGE_END[a - 1]) + 1):
		out.append(w)
	return out


## The age being conquered: the first whose bosses are not all beaten (10 once the campaign is won).
## Its other territories are optional: take them for the loot, or march straight on the bosses.
func current_age() -> int:
	for a in range(1, AGE_END.size() + 1):
		for w in age_stages(a):
			if is_boss_wave(w) and not conquered.has(w):
				return a
	return AGE_END.size() + 1


## The territories you can march on now: the current age's unconquered ones (in Endless just the next wave).
func open_stages() -> Array:
	if won_run or is_endless(wave):
		return [wave]
	var out: Array = []
	for w in age_stages(current_age()):
		if not conquered.has(w):
			out.append(w)
	return out


## A territory of an age already left behind that was never taken.
func passed_by(w: int) -> bool:
	return not conquered.has(w) and age_of(w) < current_age()


## March on territory w (one of open_stages()) for the next wave. Difficulty is the territory's own: later stages of
## an age are harder.
func travel(w: int) -> bool:
	if state != "plan" or not pack.is_empty() or not open_stages().has(w):
		return false
	if w != wave:
		wave = w
		scouted = false
	return true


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
	var sk := {}
	if not is_endless(w):
		var order: Array = RUN.get("wave_order", fids)
		army = order[(w - 1) % order.size()]
		sk = skin(w)
		if not sk.is_empty() and db.deck_f.has(str(sk["fid"])):
			army = str(sk["fid"])  # the stage fights with its source army's rules, in its own colours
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
	var E := {"wave": w, "army": army, "mix": mix, "rarity": rarity_for(w), "boss": boss, "troops": troops, "stat": stat,
		"boss_mult": 1.0 + (maxi(1, w / int(RUN["boss_every"])) - 1) * 0.15 if boss != "" else 1.0}
	if not sk.is_empty():
		E["army_name"] = str(sk["army"])
		if str(sk.get("subtitle", "")) != "":
			E["subtitle"] = str(sk["subtitle"])  # the army's era and years ("Wehrmacht, 1939–45")
		if has_art(w):
			E["skin"] = w
	return E


## The plan entry for wave w, generating Endless waves on demand.
func wave_def(w: int) -> Dictionary:
	while plan.size() < w:
		plan.append(_wave_entry(plan.size() + 1))
	return plan[w - 1]


## The wave about to be fought, with lanes and boss telegraphs worked out for the current board.
func next_wave() -> Dictionary:
	var W: Dictionary = wave_def(wave).duplicate(true)
	W["troops"] = int(round(int(W["troops"]) * next_mult))
	if not raid.is_empty():
		W["troops"] = int(raid["troops"])
		W["boss"] = ""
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
	if not c.has("age"):
		c["age"] = mini(current_age(), AGE_END.size())  # the card design remembers the age it was won in
	var k := DeckCards.key(c)
	for s in stacks:
		if DeckCards.key(s["card"]) == k:
			s["troops"] = int(s["troops"]) + int(c["n"])
			if bool(c.get("live", false)):
				s["card"]["live"] = true
			return int(s["sid"])
	var sid := next_sid
	next_sid += 1
	stacks.append({"sid": sid, "card": c, "troops": int(c["n"])})
	roster_log[sid] = {"card": c, "kills": 0}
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
	roster_log[nid] = {"card": c, "kills": 0}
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


## Kept for the screens: the free booster is a single general pack now (the shop sells the rest).
func pack_choices() -> Array:
	return [{"kind": "free", "name": "Recruit Booster", "desc": "Any soldier from your pool."}]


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


## The troops a booster of this kind can contain: [[id, src, base rarity], ...]. Enemy armies and retired cards never
## appear here. `style` narrows it to one age ("age3"), as an Age booster does.
func pool(kind: String, style: String = "") -> Array:
	var out: Array = []
	for id in REC["units"]:
		var U: Dictionary = REC["units"][id]
		if bool(U.get("retired", false)):
			continue
		var src := str(U.get("src", "recruit"))
		var base: String = U["r"]
		var c := str(U["cat"])
		var ok := true
		match kind:
			"attack":
				ok = c in ["brawler", "reach", "ranged"]
			"support":
				ok = c == "support"
			"age", "style":
				ok = str(U["style"]) == style
		if ok:
			out.append([id, src, base])
	return out


## Odds for a booster kind (rarity weights, common..secret).
func odds_for(kind: String, tier: String = "") -> Array:
	match kind:
		"premium", "elite":
			return RUN["tier_odds"]["premium"]
		"mythic":
			return [0, 0, 0, 60, 30, 8, 2]
	var t := tier if tier != "" else tier_for_wave(wave)
	return db.act["pack_tiers"][t]["odds"]


func _offer(kind: String, style: String, odds: Array) -> Dictionary:
	var P := pool(kind, style)
	if P.is_empty():
		P = pool("free")
	var r := _roll_rarity(odds)
	# Forge Masters and the like: a chance to roll one step better
	var up := int(econ()["rarity_up"])
	for k in up:
		if rng.randf() < 0.3:
			r = DeckCards.RAR[mini(DeckCards.rar_i(r) + 1, 6)]
	var ri := DeckCards.rar_i(r)
	var fit: Array = P.filter(func(e): return DeckCards.rar_i(e[2]) <= ri)
	if fit.is_empty():
		fit = P
	var e: Array = fit[rng.randi() % fit.size()]
	if e[1] == "monster":
		return DeckCards.make(db, "monster", e[0], 0, e[2])
	return DeckCards.make(db, "recruit", e[0], 0, DeckCards.RAR[maxi(ri, DeckCards.rar_i(e[2]))])


## How many cards a booster shows (Quartermasters and Trappers add one each).
func pack_size() -> int:
	return int(RUN["pack"]["open"]) + int(econ()["pack_extra"])


## Open the next pending booster. With {"auto": true} only a handed-out booster opens (free, boss, premium), never a
## bought one: those wait until the player opens them.
func open_pack(choice: Dictionary = {}) -> Dictionary:
	if pending.is_empty() or state != "plan" or not pack.is_empty():
		return {}
	var at := 0
	if bool(choice.get("auto", false)):
		at = -1
		for k in pending.size():
			if not bool(pending[k].get("bought", false)):
				at = k
				break
		if at < 0:
			return {}
	var p: Dictionary = pending[at]
	pending.remove_at(at)
	var kind := str(p.get("kind", "free"))
	var style := str(p.get("style", ""))
	var odds := odds_for(kind, str(p.get("tier", "")))
	var offers: Array = []
	if kind == "boss":
		# a boss pack: troops from the beaten army (in its own art), Rare or better
		var SK := skin(int(p.get("skin", wave)))
		var fid := str(SK.get("fid", ""))
		# first, the boss: a mini leader who joins you with a squadron of their army's troops that fights smarter (no aura)
		var lc := DeckCards.make(db, "commander", fid, 0, "legendary")
		lc["skin"] = int(p.get("skin", wave))
		lc["n"] = DeckCards.troops_per_card(db, lc)  # the boss and their squadron
		offers.append(lc)
		for k in pack_size() - 1:
			var r := _roll_rarity(RUN["tier_odds"]["premium"])
			if DeckCards.rar_i(r) < 2:
				r = "rare"
			var bc := DeckCards.make(db, "faction", fid, rng.randi() % 5, r)
			bc["skin"] = int(p.get("skin", wave))
			offers.append(scale_card(bc))
	else:
		for k in pack_size():
			offers.append(scale_card(_offer(kind, style, odds)))
	if kind in ["premium", "elite"]:
		# guarantee: at least one Rare or better
		var best := 0
		for c in offers:
			best = maxi(best, DeckCards.rar_i(c["r"]))
		if best < 2:
			var c0: Dictionary = offers[-1]
			if c0["src"] == "recruit":
				c0["r"] = "rare"
	var nm := "Recruit Booster"
	if kind == "boss":
		var SKb := skin(int(p.get("skin", wave)))
		nm = "%s's Pack" % str((SKb.get("boss", {}) as Dictionary).get("name", "Boss"))
	elif kind == "premium":
		nm = "Boss Premium Booster"
	elif REC["shop"]["kinds"].has(kind):
		nm = REC["shop"]["kinds"][kind]["name"]
		if kind in ["age", "style"]:
			nm = "%s Booster" % REC["styles"][style]["name"]
	# the card designs follow the age the pack is opened in; a few cards come out "live" (a moving picture, cosmetic only).
	# The live roll uses its own hash so the run's random stream (and so every other roll) is unchanged.
	for oi in offers.size():
		var oc: Dictionary = offers[oi]
		oc["age"] = mini(current_age(), AGE_END.size())
		if not DeckCards.is_live(oc) and float(absi(hash("%d:%d:%d:%d" % [seed, wave, next_sid, oi])) % 10000) / 10000.0 < DeckCards.LIVE_CHANCE:
			oc["live"] = true
	pack = {"kind": kind, "style": style, "tier": p.get("tier", ""), "offers": offers, "kept": [], "name": nm,
		"art": str(p.get("art", pack_art(wave)))}
	return pack


## The pack art for a wave: its campaign age's era pack (tools/gen_packs.py), "" when that age has none yet.
static func pack_art(w: int) -> String:
	var f := FileAccess.open("res://assets/gen/packs/packs.json", FileAccess.READ)
	if f == null:
		return ""
	var P: Dictionary = JSON.parse_string(f.get_as_text())
	var ages: Array = P.get("ages", [])
	for k in ages.size():
		if w >= int(ages[k]["first"]) and w <= int(ages[k]["last"]):
			var id := "age_%d" % (k + 1)
			return id if (P.get("packs", {}) as Dictionary).has(id) else ""
	return ""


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


# ------------------------------------------------------------------ the shop (boosters only)
func _roll_shop() -> void:
	shop.clear()
	var SH: Dictionary = REC["shop"]
	var kinds: Array = []
	var tot := 0.0
	for k in SH["kinds"]:
		if wave >= int(SH["kinds"][k]["from"]):
			kinds.append(k)
			tot += float(SH["kinds"][k]["w"])
	var styles: Array = REC["styles"].keys().filter(func(k): return int(REC["styles"][k].get("age", 0)) > 0)
	for i in int(SH["slots"]):
		var r := rng.randf() * tot
		var pick: String = kinds[0]
		for k in kinds:
			r -= float(SH["kinds"][k]["w"])
			if r <= 0.0:
				pick = k
				break
		var K: Dictionary = SH["kinds"][pick]
		var e := {"kind": pick, "style": "", "name": K["name"], "desc": K["desc"], "wrap": K.get("wrap", "wrapper_crown"),
			"price": int(K["price"]) + wave / int(SH["per_wave"]), "sold": false}
		if pick in ["age", "style"]:
			e["style"] = styles[rng.randi() % styles.size()]
			e["name"] = "%s Booster" % REC["styles"][e["style"]]["name"]
			e["desc"] = REC["styles"][e["style"]]["desc"]
		shop.append(e)


func reroll_cost() -> int:
	return 0 if free_rerolls > 0 else int(REC["shop"]["reroll"]) + rerolls


func reroll() -> bool:
	var c := reroll_cost()
	if state != "plan" or gold < c:
		return false
	if free_rerolls > 0:
		free_rerolls -= 1
	else:
		gold -= c
		rerolls += 1
	_roll_shop()
	return true


## Buy ONE of shop booster i. It waits, unopened, with your other bought boosters until you choose to open it
## (the Boosters button). A slot stays in stock: buy it again for another copy while the cash lasts.
func buy(i: int) -> bool:
	if state != "plan" or i < 0 or i >= shop.size():
		return false
	var e: Dictionary = shop[i]
	if gold < int(e["price"]):
		return false
	gold -= int(e["price"])
	pending.append({"kind": e["kind"], "style": e["style"], "bought": true})
	return true


## Bought boosters still waiting to be opened.
func bought_count() -> int:
	var n := 0
	for p in pending:
		if bool(p.get("bought", false)):
			n += 1
	return n


## True when a booster the game hands you (the free one each wave, boss and premium packs) is waiting. Those open on
## their own; bought ones only open when the player asks.
func has_auto_pack() -> bool:
	for p in pending:
		if not bool(p.get("bought", false)):
			return true
	return false


func sell_value(sid: int) -> int:
	var s := stack(sid)
	if s.is_empty():
		return 0
	var SL: Dictionary = REC["sell"]
	return int(SL["rarity"][maxi(0, DeckCards.rar_i(s["card"]["r"]))]) + int(s["troops"]) / int(SL["per_troops"])


## Sell a stack for gold (it leaves the roster and the board). The last stack can't be sold.
func sell(sid: int) -> int:
	var s := stack(sid)
	if s.is_empty() or state != "plan" or stacks.size() <= 1:
		return 0
	var v := sell_value(sid)
	board.bench(sid)
	stacks.erase(s)
	if retinue == sid:
		retinue = -1
	gold += v
	return v


# ------------------------------------------------------------------ styles, economy and the pre-battle tally
## Distinct units per style on the board: split halves and other rarities of one soldier count once.
func style_counts() -> Dictionary:
	var out := {}
	var seen := {}
	for d in deployed():
		var st := DeckCards.style(db, d["card"])
		var uk := DeckCards.unit_key(d["card"])
		if st != "" and not seen.has(uk):
			seen[uk] = true
			out[st] = int(out.get(st, 0)) + 1
	return out


## Every style on the board with its progress: {style, name, n, tier (how many thresholds reached), next}.
func sets() -> Array:
	var out: Array = []
	var cnt := style_counts()
	for st in cnt:
		var tiers: Array = REC["styles"][st]["tiers"]
		var reached := 0
		for T in tiers:
			if int(cnt[st]) >= int(T["n"]):
				reached += 1
		out.append({"style": st, "name": REC["styles"][st]["name"], "n": int(cnt[st]), "tier": reached,
			"next": int(tiers[reached]["n"]) if reached < tiers.size() else -1})
	out.sort_custom(func(a, b): return int(a["n"]) > int(b["n"]))
	return out


## Effects from active set tiers: [[style, fx], ...]
func _set_fx() -> Array:
	var out: Array = []
	for S in sets():
		var tiers: Array = REC["styles"][S["style"]]["tiers"]
		for i in int(S["tier"]):
			for e in tiers[i]["fx"]:
				out.append([S["style"], e])
	return out


## Economy and pack perks from deployed cards (and Pirate sets). Each unit pays once: copies of one card (split
## halves, other rarities) don't stack, the strongest counts.
func econ() -> Dictionary:
	var out := {"gold_wave": 0, "interest": 0, "gold_kill": 0, "pack_extra": 0, "reroll_free": 0, "rarity_up": 0, "cards": []}
	var best := {}  # "unit|key" -> [key, v, title]
	for d in deployed():
		for e in DeckCards.stats(db, d["card"])["fx"]:
			var k := str(e["k"])
			if out.has(k) and k != "cards":
				var bk := DeckCards.unit_key(d["card"]) + "|" + k
				if not best.has(bk) or int(e.get("v", 1)) > int(best[bk][1]):
					best[bk] = [k, int(e.get("v", 1)), DeckCards.title(db, d["card"])]
	for bk in best:
		var k2: String = best[bk][0]
		out[k2] = int(out[k2]) + int(best[bk][1])
		if k2 == "gold_wave":
			out["cards"].append([best[bk][2], int(best[bk][1])])
	for pe in _set_fx():
		if str(pe[1].get("k", "")) == "gold_kill":
			out["gold_kill"] = int(out["gold_kill"]) + int(pe[1]["v"])
	return out


## Gold paid after the wave: clear + per 10 waves + boss, interest on gold held, economy cards, kills.
func income(kills: int = 0, w: int = -1) -> Dictionary:
	var ww := wave if w < 0 else w
	var E := econ()
	var I: Dictionary = REC["interest"]
	var base := int(RUN["gold_clear"]) + int(RUN.get("gold_per_10", 0)) * (ww / 10)
	var boss := int(RUN["gold_boss"]) if is_boss_wave(ww) else 0
	var interest := mini(int(I["cap"]) + int(E["interest"]), gold / int(I["per"]))
	var kg := int(E["gold_kill"]) * (kills / 10)
	return {"base": base, "boss": boss, "interest": interest, "interest_cap": int(I["cap"]) + int(E["interest"]),
		"cards": int(E["gold_wave"]), "card_list": E["cards"], "kills": kg,
		"total": base + boss + interest + int(E["gold_wave"]) + kg}


static func _cheb(a: Vector2i, b: Vector2i) -> int:
	return maxi(absi(a.x - b.x), absi(a.y - b.y))


func _matches(to: String, src_style: String, tgt: Dictionary) -> bool:
	if to == "all":
		return true
	if to == "style":
		return str(tgt["style"]) == src_style
	if to.begins_with("style:"):
		return str(tgt["style"]) == to.substr(6)
	if to.begins_with("cat:"):
		return str(tgt["cat"]) == to.substr(4)
	return false


static func _apply(R: Dictionary, stat: String, op: String, v: float) -> void:
	var key := "atk" if stat == "atk" else "hp"
	if op == "mult":
		R[key] = float(R[key]) * v
	else:
		R[key] = float(R[key]) + v


## The Balatro-style tally: every effect is worked out BEFORE the battle into a final Attack and Health per troop (and a
## troop count) for each deployed stack. Order: base (card, rarity, keywords) -> scaling (grow) -> buffer cards' adds ->
## buffer cards' multipliers -> style sets. Sources are taken in board order (front row first, left to right).
## Returns {stacks: {sid: {atk, hp, troops, base_atk, base_hp, fx, cat, style, tile, log}}, tally: [steps], sets}.
func resolve() -> Dictionary:
	var dep := deployed()
	dep.sort_custom(func(a, b): return a["tile"].y < b["tile"].y or (a["tile"].y == b["tile"].y and a["tile"].x < b["tile"].x))
	var out := {}
	var tally: Array = []
	for d in dep:
		var st := DeckCards.stats(db, d["card"])
		var s := stack(int(d["sid"]))
		var R := {"atk": float(st["dmg"]), "hp": float(st["hp"]), "troops": int(d["troops"]), "fx": [], "tile": d["tile"],
			"cat": DeckCards.cat(db, d["card"]), "style": DeckCards.style(db, d["card"]), "log": []}
		R["base_atk"] = R["atk"]
		R["base_hp"] = R["hp"]
		for km in DeckCards.keyword_mult(db, st["fx"]):
			R["atk"] = float(R["atk"]) * float(km[1])
			R["log"].append({"k": "keyword", "name": str(km[0]), "stat": "atk", "op": "mult", "v": float(km[1])})
		var g: Dictionary = s.get("grow", {})
		for stat in ["atk", "hp"]:
			if float(g.get(stat, 0.0)) != 0.0:
				_apply(R, stat, "add", float(g[stat]))
				R["log"].append({"k": "grow", "stat": stat, "op": "add", "v": float(g[stat])})
		out[int(d["sid"])] = R
	# a support's buff counts once per target: copies of one unit (split halves, other rarities) don't stack, the
	# strongest copy in range gives it. pick[target sid]["unit#effect"] = [the source sid that applies it, v]
	var fx_of := {}
	for d in dep:
		fx_of[int(d["sid"])] = DeckCards.stats(db, d["card"])["fx"]
	var pick := {}
	for d2 in dep:
		var P := {}
		var T0: Dictionary = out[int(d2["sid"])]
		for d in dep:
			if int(d2["sid"]) == int(d["sid"]):
				continue
			var fl: Array = fx_of[int(d["sid"])]
			for ei in fl.size():
				var e0: Dictionary = fl[ei]
				if str(e0["k"]) != "buff" or _cheb(d["tile"], d2["tile"]) > int(e0["r"]) or not _matches(str(e0["to"]), DeckCards.style(db, d["card"]), T0):
					continue
				var bk := "%s#%d" % [DeckCards.unit_key(d["card"]), ei]
				if not P.has(bk) or float(e0["v"]) > float(P[bk][1]):
					P[bk] = [int(d["sid"]), float(e0["v"])]
		pick[int(d2["sid"])] = P
	for op in ["add", "mult"]:
		for d in dep:
			var fl2: Array = fx_of[int(d["sid"])]
			var uk := DeckCards.unit_key(d["card"])
			for ei2 in fl2.size():
				var e: Dictionary = fl2[ei2]
				if str(e["k"]) != "buff" or str(e["op"]) != op:
					continue
				for d2 in dep:
					var P2: Dictionary = pick[int(d2["sid"])]
					var bk2 := "%s#%d" % [uk, ei2]
					if not P2.has(bk2) or int(P2[bk2][0]) != int(d["sid"]):
						continue
					var T: Dictionary = out[int(d2["sid"])]
					_apply(T, str(e["stat"]), op, float(e["v"]))
					var step := {"k": "buff", "from": int(d["sid"]), "to": int(d2["sid"]), "stat": str(e["stat"]), "op": op, "v": float(e["v"])}
					T["log"].append(step)
					tally.append(step)
	for pe in _set_fx():
		var stl: String = pe[0]
		var e: Dictionary = pe[1]
		for sid in out:
			var T: Dictionary = out[sid]
			if str(T["style"]) != stl:
				continue
			if e.has("stat") and e.has("op"):
				_apply(T, str(e["stat"]), str(e["op"]), float(e["v"]))
				var step2 := {"k": "set", "style": stl, "to": int(sid), "stat": str(e["stat"]), "op": str(e["op"]), "v": float(e["v"])}
				T["log"].append(step2)
				tally.append(step2)
			elif str(e.get("k", "")) == "troops_pct":
				T["troops"] = int(round(int(T["troops"]) * (1.0 + float(e["v"]))))
				T["log"].append({"k": "set", "style": stl, "stat": "troops", "op": "mult", "v": 1.0 + float(e["v"])})
			elif not str(e.get("k", "")) in ["grow_all", "gold_kill"]:
				# a battle keyword (reassemble, burn, regen...): the later tier replaces the earlier
				var fx: Array = T["fx"]
				fx = fx.filter(func(x): return str(x["k"]) != str(e["k"]))
				fx.append(e)
				T["fx"] = fx
	# the settlement camp: a palisade raised between waves (the village no longer weakens the army)
	if fortified:
		var fv := float(db.econ["fortify_hp"])
		for sid in out:
			_apply(out[sid], "hp", "mult", fv)
			out[sid]["log"].append({"k": "supply", "name": "Fortified", "stat": "hp", "op": "mult", "v": fv})
		if not out.is_empty():
			tally.append({"k": "supply", "label": "Fortified", "to": int(out.keys()[0]), "stat": "hp", "op": "mult", "v": fv})
	for sid in out:
		out[sid]["atk"] = snappedf(float(out[sid]["atk"]), 0.1)
		out[sid]["hp"] = snappedf(float(out[sid]["hp"]), 0.1)
	return {"stacks": out, "tally": tally, "sets": sets()}


## After a cleared wave: scaling cards grow, recruiters feed their neighbours, sets that grow do so.
func _grow_after_wave() -> Array:
	var notes: Array = []
	var dep := deployed()
	var add_troops := {}
	var fed := {}  # "target|unit|kind": one feed per target from each unit (copies don't stack)
	for d in dep:
		var s := stack(int(d["sid"]))
		for e in DeckCards.stats(db, d["card"])["fx"]:
			match str(e["k"]):
				"grow":
					var stat := str(e["stat"])
					if stat == "troops":
						add_troops[int(d["sid"])] = float(add_troops.get(int(d["sid"]), 0.0)) + float(e["v"])
					else:
						var g: Dictionary = s.get("grow", {})
						g[stat] = float(g.get(stat, 0.0)) + float(e["v"])
						s["grow"] = g
						notes.append("%s +%s %s" % [DeckCards.title(db, d["card"]), str(e["v"]), stat.to_upper()])
				"feed":
					for d2 in dep:
						var fk := "%d|%s|feed" % [int(d2["sid"]), DeckCards.unit_key(d["card"])]
						if int(d2["sid"]) != int(d["sid"]) and _cheb(d["tile"], d2["tile"]) <= 1 and not fed.has(fk):
							fed[fk] = true
							add_troops[int(d2["sid"])] = float(add_troops.get(int(d2["sid"]), 0.0)) + float(e["v"])
				"grow_style":
					var stl := DeckCards.style(db, d["card"])
					for d3 in dep:
						var gk := "%d|%s|grow_style" % [int(d3["sid"]), DeckCards.unit_key(d["card"])]
						if DeckCards.style(db, d3["card"]) == stl and not fed.has(gk):
							fed[gk] = true
							add_troops[int(d3["sid"])] = float(add_troops.get(int(d3["sid"]), 0.0)) + float(e["v"])
	for pe in _set_fx():
		if str(pe[1].get("k", "")) == "grow_all":
			for d4 in dep:
				if DeckCards.style(db, d4["card"]) == str(pe[0]):
					var s4 := stack(int(d4["sid"]))
					var g4: Dictionary = s4.get("grow", {})
					g4[str(pe[1]["stat"])] = float(g4.get(str(pe[1]["stat"]), 0.0)) + float(pe[1]["v"])
					s4["grow"] = g4
	for sid in add_troops:
		var s5 := stack(int(sid))
		if s5.is_empty() or int(s5["troops"]) <= 0:
			continue
		var add := maxi(1, int(round(int(s5["troops"]) * float(add_troops[sid]) / 100.0)))
		s5["troops"] = int(s5["troops"]) + add
		notes.append("%s +%d troops" % [DeckCards.title(db, s5["card"]), add])
	return notes


# ------------------------------------------------------------------ enemy waves
## The enemy army as groups: each group is one unit (a signature unit of the army, or one of its era's shared basics),
## a lane and a troop count. Enemy supports raise the whole wave's ATK and HP before the battle (same tally idea).
## Returns {groups: [{card, n, lane, k}], bonus: x, supports: n}.
func enemy_groups(W: Dictionary) -> Dictionary:
	var lanes: Array = W.get("lanes", [0])
	var total := int(W["troops"])
	var per_chunk := maxi(1, int(ceil(float(total) / maxf(1.0, lanes.size() * 1.5))))
	var armies: Array = W.get("mix", []) if not (W.get("mix", []) as Array).is_empty() else [W["army"]]
	var prng := RandomNumberGenerator.new()
	prng.seed = seed * 31 + int(W["wave"]) * 7
	var ri := DeckCards.rar_i(W["rarity"])
	var share := float(RUN["sig_share"][clampi(ri, 0, 6)])
	var out: Array = []
	var made := 0
	var k := 0
	var supports := 0
	while made < total and k < 400:
		var aid: String = armies[k % armies.size()]
		var F: Dictionary = db.deck_f[aid]
		var card: Dictionary
		var arch: String
		if k < 1 or prng.randf() < share:
			# the first group is always one of the army's own
			var ui := _weighted(prng, F["units"], RUN["sig_w"], ri)
			card = {"src": "faction", "id": aid, "u": ui, "r": W["rarity"], "fin": ""}
			if W.has("skin"):
				card["skin"] = int(W["skin"])
			arch = F["units"][ui]["arch"]
		else:
			var BL: Array = RUN["basics"][F["era"]]
			var bi := _weighted(prng, BL, RUN["basic_w"], 0)
			card = {"src": "basic", "id": F["era"], "u": bi, "r": W["rarity"], "fin": "", "tint": _army_tint(F)}
			if W.has("skin"):
				card["skin"] = int(W["skin"])  # the stage's sixth type stands in for its era's rank and file
				card["tint"] = [1, 1, 1]
			arch = BL[bi]["arch"]
		var A: Dictionary = RUN["arch"][arch]
		var chunk := mini(per_chunk, total - made)
		var n := maxi(1, int(round(chunk * clampf(float(A["n"]) / 8.0, 0.15, 3.0))))
		if DeckCards.cat(db, card) == "support":
			supports += 1
		out.append({"card": card, "n": n, "lane": int(lanes[k % lanes.size()]), "k": k, "army": aid})
		made += chunk
		k += 1
	var ES: Dictionary = RUN["enemy_support"]
	var bonus := 1.0 + minf(float(ES["cap"]), float(ES["atk"]) * supports)
	return {"groups": out, "bonus": bonus, "supports": supports}


## The stand-off: the enemy army drawn up as companies on a grid as wide as yours, facing your line. Melee in the front
## ranks, ranged and support behind, fast units on the edge columns (they flank). Seeded.
## Returns {companies: [{card, n, tile (x = column, y = rank from their front), plan}], rows, cols, bonus, supports}.
func enemy_formation(W: Dictionary) -> Dictionary:
	var EG := enemy_groups(W)
	var cols := maxi(6, board.cols)
	var FL: Array = RUN["battle"]["flankers"]
	var front: Array = []
	var back: Array = []
	var flank: Array = []
	for g in EG["groups"]:
		var c: Dictionary = g["card"]
		var cat := DeckCards.cat(db, c)
		if (FL as Array).has(DeckCards.body(db, c)):
			flank.append(g)
		elif cat in ["ranged", "support"]:
			back.append(g)
		else:
			front.append(g)
	var out: Array = []
	var inner := maxi(2, cols - 4)
	var per_row := maxi(1, inner / 2)
	var rows := 0
	for pass_ in [[front, "front"], [back, "back"]]:
		var L: Array = pass_[0]
		var k := 0
		while k < L.size():
			var n := mini(per_row, L.size() - k)
			for j in n:
				var g2: Dictionary = L[k + j]
				var x := 2 + int(floor((j + 0.5) * inner / float(n)))
				# each company moves by its own pattern (scripts/deck/tactics.gd); only the edge columns ride round
				var plan: String = Tactics.move_of(db, g2["card"])
				if plan == "flank":
					plan = "charge"
				out.append({"card": g2["card"], "n": int(g2["n"]), "tile": Vector2i(clampi(x, 0, cols - 1), rows), "plan": plan, "line": pass_[1]})
			k += n
			rows += 1
	for j in flank.size():
		var left := j % 2 == 0
		var rr := j / 2
		out.append({"card": flank[j]["card"], "n": int(flank[j]["n"]), "tile": Vector2i(0 if left else cols - 1, rr), "plan": "flank_l" if left else "flank_r", "line": "flank"})
		rows = maxi(rows, rr + 1)
	# every soldier's own slot in the stage's historical order of battle (scripts/deck/formations.gd): local to the
	# front edge's centre, u across, v back; the enemy's ground deepens to hold it
	var stage := int(W.get("wave", wave))
	var LY := Formations.for_stage(stage)
	var BT: Dictionary = RUN["battle"]
	var cnt := Formations.counts(out, float(BT["cap_enemy"]))
	var colw := float(BT["lane_w"])
	# (DeckMap: the army's centre stands mid-board, the open ground ends at flank_x, 0.45 of the margin in)
	var margin := ceilf(float(BT.get("flank_px", 210.0)) / colw)
	var lim := (cols * 0.5 + margin * 0.55) * colw - 12.0
	var frontage := (cols + margin * 0.6) * colw
	var placed := Formations.place(db, out, cnt, LY["P"], frontage, lim - frontage * 0.5, seed * 131 + stage * 17,
		float(BT.get("enemy_depth", 300.0)))
	for i in out.size():
		out[i]["slots"] = placed["slots"][i]
		out[i]["role"] = placed["roles"][i]
	rows = maxi(rows, int(ceil((float(placed["depth"]) + 12.0) / float(BT["row_h"]))))
	return {"companies": out, "rows": maxi(1, rows), "cols": cols, "bonus": EG["bonus"], "supports": EG["supports"],
		"layout": {"id": LY["id"], "title": LY["title"], "note": LY["note"]}}


## A scout reveals the enemy formation for this wave (run cash). Fieldcraft makes scouting cheaper.
func scout_cost() -> int:
	var SC: Dictionary = RUN["scout"]
	return maxi(1, int(SC["base"]) + int(SC["per_10"]) * ((wave - 1) / 10) - Supply.rank(acct, "fieldcraft"))


func scout() -> bool:
	if scouted or state != "plan" or gold < scout_cost():
		return false
	gold -= scout_cost()
	scouted = true
	return true


func _weighted(prng: RandomNumberGenerator, units: Array, w: Dictionary, ri: int) -> int:
	var ws: Array = []
	var tot := 0.0
	for u in units:
		var x := float(w.get(str(u["cat"]), 1.0))
		if str(u["cat"]) == "elite":
			x += 0.15 * ri
		ws.append(x)
		tot += x
	var r := prng.randf() * tot
	for i in ws.size():
		r -= float(ws[i])
		if r <= 0.0:
			return i
	return ws.size() - 1


static func _army_tint(F: Dictionary) -> Array:
	var c: Array = F["colors"][0]
	return [0.55 + float(c[0]) / 255.0 * 0.6, 0.55 + float(c[1]) / 255.0 * 0.6, 0.55 + float(c[2]) / 255.0 * 0.6]


# ------------------------------------------------------------------ combat
## The retinue, if it still exists and is deployed.
## The Town's elite guard for this run ({} without a barracks): flat stats in card units, model keys.
func guard() -> Dictionary:
	return town_power.get("guard", {}) if town_power.get("guard") is Dictionary else {}


## The king's equipped abilities (town.json ability defs).
func king_abilities() -> Array:
	return town_power.get("equipped", []) if town_power.get("equipped") is Array else []


## Set up a defence raid: the run fights one wave, raid.stage's army with raid.troops soldiers.
func setup_raid(r: Dictionary) -> void:
	raid = r.duplicate(true)
	wave = maxi(1, int(r.get("stage", 1)))
	pending.clear()
	pack = {}


func retinue_sid() -> int:
	if retinue >= 0 and not stack(retinue).is_empty() and board.tile_of(retinue) != Vector2i(-1, -1):
		return retinue
	return -1


## Start a real-time battle (DeckField). Returns false if a booster is still open or a wave is already running.
func begin_battle() -> bool:
	if state != "plan" or not pack.is_empty():
		return false
	_pre_wave()
	state = "combat"
	return true


## The start of a wave: a camp action you skipped counts as pressing on; a new leg moves the settlement (the palisade
## stays behind).
func _pre_wave() -> void:
	if pending_camp:
		camp_action("press")
	var lg := Supply.leg(db, wave)
	if lg != site_leg:
		site_leg = lg
		fortified = false


func start_wave() -> DeckSim:
	if state != "plan" or not pack.is_empty():
		return null
	_pre_wave()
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
	var heal_k := float(Supply.caps(db, acct)["heal"]) + origin_heal
	var healed := 0
	last_losses.clear()
	for sid in res:
		var s := stack(int(sid))
		if s.is_empty():
			continue
		var l := int(res[sid]["lost"])
		lost += l
		kills_total += int(res[sid]["kills"])
		if roster_log.has(int(sid)):
			roster_log[int(sid)]["kills"] = int(roster_log[int(sid)]["kills"]) + int(res[sid]["kills"])
		s["troops"] = int(res[sid]["troops"])
		last_losses[int(sid)] = l
		if Supply.is_mounted(db, s["card"]):
			horses_lost += int(ceil(l / float(db.econ["horse_per"])))
		# the wounded of every surviving company recover between waves
		if l > 0 and int(s["troops"]) > 0:
			var h := int(round(l * heal_k))
			s["troops"] = int(s["troops"]) + h
			healed += h
	fortified = false
	lost_total += lost
	# empty stacks leave the roster and the board
	for s in stacks.duplicate():
		if int(s["troops"]) <= 0:
			board.bench(int(s["sid"]))
			stacks.erase(s)
	camp -= camp_hit
	var army_lost := troops_total() <= 0 and not (out is DeckSim)
	var W: Dictionary = wave_def(wave)
	var report := {"wave": wave, "army": W["army"], "boss": W["boss"], "camp_dmg": camp_hit, "lost": lost, "stacks": res, "gold": 0, "king_dead": king_dead,
		"healed": healed}
	report["army_lost"] = army_lost
	# the run ends only when the king falls (or the camp is razed); a king who outlives his army rebuilds it
	if camp <= 0 or king_dead:
		camp = maxi(0, camp)
		state = "over"  # won_run stays true if the campaign was already won (a fall in Endless)
		history.append(report)
		return report
	if not claimed.has(wave):
		claimed[wave] = true
		var wk := 0
		for sid in res:
			wk += int(res[sid]["kills"])
		var inc := income(wk)
		var cash := int(inc["total"])
		if press:
			cash = int(round(cash * (1.0 + float(db.econ["press"]["bonus"]))))
		gold += cash
		report["gold"] = cash
		var H: Dictionary = db.econ["haul"]
		var hk := 1.0 + (float(db.econ["press"]["bonus"]) if press else 0.0)
		var hg := int(round((int(H["gold"]) + (int(H["gold_boss"]) if W["boss"] != "" else 0)) * hk))
		var hm := int(round((int(H["materials"]) + (int(H["materials_boss"]) if W["boss"] != "" else 0)) * hk))
		haul["gold"] = int(haul["gold"]) + hg
		haul["materials"] = int(haul["materials"]) + hm
		report["haul"] = {"gold": hg, "materials": hm}
		report["deeds"] = _deeds(W, lost, res)
		report["income"] = inc
		report["growth"] = _grow_after_wave()
		if not beaten.has(W["army"]):
			beaten.append(W["army"])
		conquered[wave] = true
		at_stage = wave
		if W["boss"] != "":
			var SK := skin(int(W["wave"]))
			if not SK.is_empty() and SK.get("boss") != null:
				# the boss's own pack: troops from the army you just beat
				pending.append({"kind": "boss", "skin": int(W["wave"]), "art": str(SK.get("pack", ""))})
				report["premium"] = W["army"]
				report["boss_pack"] = str((SK["boss"] as Dictionary)["name"])
			else:
				pending.append({"kind": "premium"})
				report["premium"] = W["army"]
	history.append(report)
	if not won_run and not is_endless(wave) and current_age() > AGE_END.size():
		won_run = true  # the campaign is won; the run carries on into Endless
		report["victory"] = true
	var CR: Dictionary = RUN["camp_repair"]
	if wave % int(CR["every"]) == 0 and camp < int(RUN["camp_hp"]):
		camp = mini(int(RUN["camp_hp"]), camp + int(CR["hp"]))
		report["repaired"] = int(CR["hp"])
	# march on: by default the first open territory of the age (choose another on the globe)
	if won_run or is_endless(wave):
		wave = maxi(wave, int(RUN["waves"])) + 1
	else:
		var op := open_stages()
		wave = int(op[0]) if not op.is_empty() else int(RUN["waves"]) + 1
	state = "plan"
	pending.push_front({"kind": "free", "tier": tier_for_wave(wave)})
	rerolls = 0
	free_rerolls = int(econ()["reroll_free"])
	_roll_shop()
	press = false
	next_mult = 1.0
	scouted = false
	pending_camp = true
	return report


## The leadership deeds a cleared wave earns.
func _deeds(W: Dictionary, lost: int, res: Dictionary) -> Array:
	var got: Array = []
	if int(Supply.counts(db, self)["soldiers"]) >= int(db.econ["leadership"]["large_army"]):
		got.append("logistics")  # a large army kept in the field
	var before := 0
	for sid in res:
		before += int(res[sid]["troops"]) + int(res[sid]["lost"])
	if before > 0 and before < int(W["troops"]):
		got.append("tactics")  # won while outnumbered
	if before > 0 and lost * 10 < before:
		got.append("recovery")  # few casualties
	if wave > 10:
		got.append("fieldcraft")  # long away from home
	for d in got:
		deeds[d] = int(deeds.get(d, 0)) + 1
	return got


# ------------------------------------------------------------------ camp actions (one between waves)
## kind: press, rest, improve (opt: palisade) or home. Returns a short result.
func camp_action(kind: String, opt: String = "") -> Dictionary:
	if state != "plan":
		return {}
	var out := {"kind": kind}
	match kind:
		"press":
			press = true
		"rest":
			var extra := 0
			for s in stacks:
				var l := int(last_losses.get(int(s["sid"]), 0))
				var h := int(round(l * float(db.econ["rest"]["heal"])))
				s["troops"] = int(s["troops"]) + h
				extra += h
			out["healed"] = extra
			next_mult *= 1.0 + float(db.econ["rest"]["troops"])
		"improve":
			var I: Dictionary = db.econ["improve"].get(opt, {})
			if I.is_empty() or gold < int(I["cash"]):
				return {}
			gold -= int(I["cash"])
			if opt == "palisade":
				fortified = true
				camp = mini(int(RUN["camp_hp"]) + 2, camp + 1)
			out["opt"] = opt
		"home":
			returned_home = true
			state = "over"
		_:
			return {}
	if kind == "rest":
		deeds["fieldcraft"] = int(deeds.get("fieldcraft", 0)) + 1
	pending_camp = false
	return out
