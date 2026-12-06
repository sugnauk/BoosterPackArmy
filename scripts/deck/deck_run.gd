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
var packs_opened := 0     # boosters opened this run (the first one hands out First Muster)
## Packs opened in a row without a surface finish (the finish pity timer, CardFinish.PITY): kept in the profile across
## runs (DeckScreen loads and saves it).
var dry_packs := 0
var plan: Array = []     # the ten waves, decided up front from the seed
var pack: Dictionary = {}  # the pack being opened: {kind, tier, offers, kept: []}
var pending: Array = []  # packs waiting to be opened (one standard per round + boss premiums)
var start_hand: Array = []  # the starting packs dealt to choose from (recruits.json "start"); [] once picked
var claimed := {}        # wave -> true once its reward is paid
var expansions := 0
var beaten: Array = []   # armies defeated (the journal records them)
var state := "plan"      # plan, combat, over
var won_run := false
var history: Array = []  # per-wave reports
var lost_total := 0
var kills_total := 0
var roster_log := {}  # sid -> {card, kills}: every company fielded this run, kept after it falls (the Binder's record)
var retinue := -1  # sid of the stack that marches with the king (-1: the king leads alone)
var shop: Array = []     # boosters on sale this round: {kind, style, name, desc, price, sold}
var rerolls := 0         # paid rerolls this round (each costs one more)
var free_rerolls := 0
var bought_round := 0    # boosters bought this round: each one puts every booster up by shop "rise"
var RUN: Dictionary
var REC: Dictionary
# ---- the settlement camp (nothing limits the army: no support cap, food, tents or horses to run short of)
var acct: Dictionary       # the King's leadership (profile bpa.econ: Supply), or a stand-in for tests
var haul := {"gold": 0}    # the spoils: gold for the King's Armoury (banked at the end)
var next_mult := 1.0       # the next wave's troop multiplier (ambush)
var last_losses := {}      # sid -> troops lost in the last wave
var site_leg := 0
var origin_heal := 0.0     # Holy See: the wounded heal more
var deeds := {}            # leadership deeds this expedition: logistics, tactics, recovery, fieldcraft
# ---- the conquest globe: the 100 stages are territories; within an age you choose which to march on next
var conquered := {}        # stage -> true once won
var at_stage := 0          # the territory the army last took (0: still at home)
var wins := 0              # battles won: the run's progression (reward strength), apart from the territory marched on
var shop_lvl := 1          # the progression the shop's stock and prices were rolled at (locked for the intermission)
var _open_age := 0         # while a pack opens: the troop age it was stamped with when you got it
## The last stage of each age (I Ancient Legends .. X The Far Future; scripts/deck/campaign_ages.gd).
const AGE_END := CampaignAges.AGE_END
## Old recruit id -> the v2 troop that took it over (recruits.json "aliases"); see migrate().
var REC_ALIASES: Dictionary = {}
var retrained := {}        # sid -> the wave it was last retrained in (once per battalion per wave)
var manuals := {}          # class -> Manual level (1-3)
var legends: Array = []    # the Legends on your War Council (recruits.json "legends" ids)
var collection := {}       # the Binder's age-set bonus: {troops page id: %} (BinderRules.collection_bonus; {} for bots)
## The army in boxes (docs/tactical_design_v2.md section 17): each box is a battalion of 10 cards in its formation on
## the board, with a drawn route and a trigger. See the battalions section below and scripts/deck/battalions.gd.
var battalions: Array = []
var free_board := false  # no boxes: cards stand on any plot (the tally's unit tests)
## A human plays: new cards wait on the bench, unplaced, until the player puts each one on a slot (DeckScreen sets it).
## Off (bots, tests): a new card joins the box being built on its own (Battalions.auto_place).
var manual := false
var next_bid := 1
## The last battlefield fought, {scenario, rise} ({} for none): the next one never repeats it, nor puts the enemy up high
## twice running (Terrain3D.battlefield_after). Starts from the profile's (bpa.last_field), so a new run after a fall
## doesn't open on the field it fell on.
var last_field := {}
var _field := {}
var _field_at := -1


func _init(db_: DataDB, seed_: int) -> void:
	db = db_
	seed = seed_
	rng.seed = seed_
	RUN = db.deck_run
	REC = db.deck_rec
	REC_ALIASES = REC.get("aliases", {})
	acct = Supply.fresh(db)
	camp = int(RUN["camp_hp"])
	gold = int(RUN["start_gold"])
	board = DeckBoard.new(int(RUN["board"]["cols"]), int(RUN["board"]["rows"]))
	# the first box (section 17) stands ready and empty: the army is only the King; every troop comes from the packs
	Battalions.ensure_active(self)
	board.place_king()
	_plan_waves()
	start_hand = _deal_start()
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
			add_card(DeckCards.make(db, "recruit", "spear_band", 0, "uncommon"))  # it joins the box (a human places it by hand)
		"coastal":
			gold += 5
		"holy":
			origin_heal = 0.1
		"merchant":
			# the wildcard of the starting hand is guaranteed premium (Rare or better)
			for h in start_hand:
				if bool(h.get("wild", false)):
					h["premium"] = true
					h["pitch"] = str(h.get("merchant", h["pitch"]))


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
## The age (1-10) a stage belongs to; 11 for Endless.
func age_of(w: int) -> int:
	for a in AGE_END.size():
		if w <= int(AGE_END[a]):
			return a + 1
	return AGE_END.size() + 1


## The roster age (1-10) of stage w's troops: what the shop offers and which age set they count for. The campaign's
## ten ages are the roster's (the Age of Myth, stages 32-41, is age IV); Endless offers the Far Future's.
func troop_age(w: int = -1) -> int:
	if w < 0 and _open_age > 0:
		return _open_age  # a pack opening at the age it was stamped with
	return clampi(age_of(wave if w < 0 else w), 1, 10)


func age_stages(a: int) -> Array:
	var out: Array = []
	if a < 1 or a > AGE_END.size():
		return out
	for w in range(1 if a == 1 else int(AGE_END[a - 2]) + 1, int(AGE_END[a - 1]) + 1):
		out.append(w)
	return out


## The age being conquered: the first whose bosses are not all beaten (11 once the campaign is won).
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
	return true


## The run's progression level: battles won + 1. Reward strength (recruit growth, pack odds, shop prices and unlocks)
## follows it; difficulty stays the territory's own (wave_def). Marching on a harder territory or skipping optional
## ones changes the fight, never the rewards you have not yet earned. Intended difference: the cash a win pays
## (income) and the beaten army's pack (its art and troops) stay the territory's own: a harder fight won pays more.
func progress() -> int:
	return wins + 1


## Stamp a pack with its reward strength when you get it (lvl, odds tier, troop age): opening it later, or after
## changing route, opens it at that strength.
func _stamp(p: Dictionary) -> Dictionary:
	p["lvl"] = progress()
	if not p.has("tier"):
		p["tier"] = tier_for_wave(progress())
	p["age"] = troop_age()
	return p


func is_endless(w: int = -1) -> bool:
	return (wave if w < 0 else w) > int(RUN["waves"])


func rarity_for(w: int) -> String:
	var bands: Array = RUN["rarity_bands"]
	for i in bands.size():
		if w <= int(bands[i]):
			return DeckCards.RAR[i]
	return DeckCards.RAR[mini(bands.size(), DeckCards.RAR.size() - 1)]


## Wave w's enemy strength in troops as authored (run.json "enemy_troops").
func troops_for(w: int) -> int:
	return int(round(_curve(RUN["enemy_troops"], w)))


## How many soldiers wave w's enemy fields (run.json "enemy_soldiers"): more than your single-digit cards bring, each
## worth troops_for / soldiers_for authored troops (the wave's "worth"), so the wave keeps its strength.
func soldiers_for(w: int) -> int:
	return maxi(1, int(round(_curve(RUN.get("enemy_soldiers", RUN["enemy_troops"]), w))))


func _curve(E: Dictionary, w: int) -> float:
	var n := float(E["base"]) * pow(1.0 + float(E["lin"]) * (w - 1), float(E["pow"]))
	if is_endless(w):
		n *= 1.0 + float(RUN["endless"]["troop_step"]) * (w - int(RUN["waves"]))
	return n


## The early-game climb (run.json "enemy_ramp"): how much stronger wave w's enemy is than its base stats.
func ramp_for(w: int) -> float:
	var R: Dictionary = RUN.get("enemy_ramp", {})
	if R.is_empty():
		return 1.0
	return 1.0 + float(R["per"]) * clampi(w - int(R["from"]), 0, int(R["to"]) - int(R["from"]))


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
		# the armies cut from the campaign lead Endless in turn, under their own name (CampaignAges)
		if endless_art(w) > 0:
			sk = CampaignAges.skin_def(endless_art(w))
			if db.deck_f.has(str(sk.get("fid", ""))):
				army = str(sk["fid"])
				mix.erase(army)
				mix.push_front(army)
	stat *= ramp_for(w)
	var boss := ""
	var troops := soldiers_for(w)
	var worth := troops_for(w) / float(troops)  # one enemy soldier's share of the wave's strength
	if is_boss_wave(w):
		# ranged armies drop a barrage; everyone else charges down a lane
		boss = "area" if (RUN.get("boss_area_mechs", []) as Array).has(db.deck_f[army]["mechanic"]) else "lane"
		troops = int(round(troops * float(RUN.get("boss_escort", 1.0))))
	var E := {"wave": w, "army": army, "mix": mix, "rarity": rarity_for(w), "boss": boss, "troops": troops, "worth": worth, "stat": stat,
		"boss_mult": 1.0 + (maxi(1, w / int(RUN["boss_every"])) - 1) * 0.15 if boss != "" else 1.0}
	if not sk.is_empty():
		E["army_name"] = str(sk["army"])
		if str(sk.get("subtitle", "")) != "":
			E["subtitle"] = str(sk["subtitle"])  # the army's era and years ("Wehrmacht, 1939–45")
		if not (sk.get("units", []) as Array).is_empty():
			E["skin"] = int(sk.get("skin", w))  # the army's art id (CampaignAges)
	return E


## The art id of the cut army that leads Endless wave w (they take turns, CampaignAges.endless_skins), -1 for a
## campaign stage.
func endless_art(w: int) -> int:
	var es := CampaignAges.endless_skins()
	if es.is_empty() or not is_endless(w):
		return -1
	return int(es[(w - int(RUN["waves"]) - 1) % es.size()])  # CampaignAges.endless_art, by the run's own length


## The plan entry for wave w, generating Endless waves on demand.
func wave_def(w: int) -> Dictionary:
	while plan.size() < w:
		plan.append(_wave_entry(plan.size() + 1))
	return plan[w - 1]


## The wave about to be fought, with lanes and boss telegraphs worked out for the current board.
func next_wave() -> Dictionary:
	var W: Dictionary = wave_def(wave).duplicate(true)
	W["troops"] = int(round(int(W["troops"]) * next_mult))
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
func scale_card(c: Dictionary, lvl: int = -1) -> Dictionary:
	var out := c.duplicate()
	if c["src"] != "commander":
		var n := float(c["n"]) * (1.0 + float(RUN["recruit_growth"]) * ((lvl if lvl > 0 else progress()) - 1))
		out["n"] = clampi(int(round(n)), 1, DeckCards.MAX_TROOPS)
		if n > DeckCards.MAX_TROOPS:
			out["vet"] = n / DeckCards.MAX_TROOPS  # still single digits: the growth makes its soldiers stronger
	return out


## A plot holds one stack of at most DeckCards.MAX_TROOPS soldiers. Troops beyond it (merged copies, growth, the
## healed, replicas) become seasoning: s["vet"] multiplies every soldier's Attack and Health (resolve), so the stack
## keeps its strength in single digits.
static func fold(s: Dictionary) -> void:
	var t := int(s["troops"])
	if t > DeckCards.MAX_TROOPS:
		s["vet"] = float(s.get("vet", 1.0)) * t / float(DeckCards.MAX_TROOPS)
		s["troops"] = DeckCards.MAX_TROOPS


## The stack a copy of card c joins: a matching stack (the same key, or a company that spilled over from one) that still
## has room under DeckCards.MAX_TROOPS, so its troop count goes up. -1: the copy stands as its own company (a full
## stack never swallows a copy whole, or the card would seem lost). extra: sid -> troops already promised to stacks
## (picks shown together before they are kept).
func merge_target(c: Dictionary, extra: Dictionary = {}) -> int:
	var k := DeckCards.key(c)
	for s in stacks:
		var sc: Dictionary = s["card"]
		var sk := DeckCards.key(sc)
		if bool(sc.get("spill", false)):
			var base := sc.duplicate()
			base["split"] = int(c.get("split", 0))
			sk = DeckCards.key(base)
		if sk == k and int(s["troops"]) + int(extra.get(int(s["sid"]), 0)) < DeckCards.MAX_TROOPS:
			return int(s["sid"])
	return -1


## Where each of `cards` would go if kept in this order: per card {"sid": the stack it joins, or -1 for a new company,
## "from", "to": that stack's troops before and after}. The pack screen tells the player about merges with it.
func merge_preview(cards: Array) -> Array:
	var extra := {}
	var out: Array = []
	for c in cards:
		var sid := merge_target(c, extra)
		if sid < 0:
			out.append({"sid": -1})
			continue
		var t0 := int(stack(sid)["troops"]) + int(extra.get(sid, 0))
		var t1 := mini(DeckCards.MAX_TROOPS, t0 + int(c["n"]))
		extra[sid] = t1 - int(stack(sid)["troops"])
		out.append({"sid": sid, "from": t0, "to": t1})
	return out


func add_card(c: Dictionary) -> int:
	if not c.has("age"):
		c["age"] = mini(current_age(), AGE_END.size())  # the card design remembers the age it was won in
	var into := merge_target(c)
	var k := DeckCards.key(c)
	var spill := false
	for s in stacks:
		if DeckCards.key(s["card"]) == k:
			spill = true  # a full stack of it stands already: this copy becomes its own company, kept apart by its key
		if int(s["sid"]) == into:
			# the copy joins the ranks (up to the cap) and their strength is shared out
			var pw := int(s["troops"]) * float(s.get("vet", 1.0)) + int(c["n"]) * float(c.get("vet", 1.0))
			s["troops"] = mini(DeckCards.MAX_TROOPS, int(s["troops"]) + int(c["n"]))
			s["vet"] = pw / maxf(1.0, float(s["troops"]))
			if bool(c.get("live", false)):
				s["card"]["live"] = true
			return int(s["sid"])
	var sid := next_sid
	next_sid += 1
	if spill and into < 0:
		c["split"] = sid
		c["spill"] = true
	var ns := {"sid": sid, "card": c, "troops": int(c["n"])}
	if float(c.get("vet", 1.0)) != 1.0:
		ns["vet"] = float(c["vet"])
	fold(ns)
	stacks.append(ns)
	roster_log[sid] = {"card": c, "kills": 0}
	if not manual:
		Battalions.auto_place(self, sid)  # into the box being built (section 17), or the bench when it is full
	return sid


## The cards waiting on the bench, not yet placed on the field.
func unplaced() -> Array:
	var out: Array = []
	for s in stacks:
		if int(s["troops"]) > 0 and board.tile_of(int(s["sid"])) == Vector2i(-1, -1):
			out.append(int(s["sid"]))
	return out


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
	var half_s := {"sid": nid, "card": c, "troops": half}
	if s.has("vet"):
		half_s["vet"] = float(s["vet"])  # both halves keep their seasoning
	if s.has("grow"):
		half_s["grow"] = (s["grow"] as Dictionary).duplicate()  # and their growth (per soldier, like the seasoning)
	# the card's resale basis is shared out by troops, so the halves never sell for more than the whole (sell_value)
	var share := float(s.get("share", 1.0))
	half_s["share"] = share * half / float(half + int(s["troops"]))
	s["share"] = share - float(half_s["share"])
	stacks.append(half_s)
	roster_log[nid] = {"card": c, "kills": 0}
	return nid


## Put a card on a plot (swapping with whoever stands there). Cards stand in boxes (Battalions.can_put): a sealed box
## never drops below its minimum.
func place(sid: int, t: Vector2i) -> bool:
	if state != "plan" or stack(sid).is_empty() or not Battalions.can_put(self, sid, t):
		return false
	return board.put(sid, t)


## Back to the bench; false when the card's box is sealed and at its minimum.
func bench(sid: int) -> bool:
	if state != "plan" or not Battalions.can_bench(self, sid):
		return false
	board.bench(sid)
	return true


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
	Battalions.shift(self, Vector2i(expand_n(side), 0) if side == "left" else (Vector2i(0, expand_n(side)) if side == "front" else Vector2i.ZERO))
	return true


# ------------------------------------------------------------------ packs
func tier_for_wave(w: int) -> String:
	var TB: Dictionary = RUN["tier_bands"]
	for tid in ["recruit", "veteran", "elite"]:
		if w <= int(TB[tid]):
			return tid
	return "royal"


# ------------------------------------------------------------------ the starting hand
## The start of a run: recruits.json "start" deals `deal` different packs (Attack, Support, the starting age's own,
## Recruit and a premium-leaning wildcard) and the player picks `pick` of them. Each is
## {kind, style, name, desc, pitch, slots?, lean?, wild?, wrap?}. Deterministic: it rolls nothing.
func start_cfg() -> Dictionary:
	return REC.get("start", {"deal": 1, "pick": 1, "hand": [{"kind": "recruit", "pitch": ""}]})


func start_pick_n() -> int:
	return mini(int(start_cfg()["pick"]), start_hand.size())


func _deal_start() -> Array:
	var C := start_cfg()
	var H: Array = C.get("hand", [])
	var K: Dictionary = REC["shop"]["kinds"]
	var out: Array = []
	for i in mini(int(C.get("deal", H.size())), H.size()):
		var h: Dictionary = (H[i] as Dictionary).duplicate(true)
		var kind := str(h["kind"])
		h["style"] = "age%d" % troop_age() if kind in ["age", "style"] else ""
		h["name"] = PackTier.pack_name(db, h)  # the pack ladder: the tier of its rarity floor
		h["desc"] = str(h.get("pitch", ""))
		out.append(h)
	return out


## Take `idxs` (start_pick_n different indices into start_hand): those packs wait to be opened, handed out (they open
## on their own, one after another), and the hand is gone. False if the pick isn't valid.
func pick_start(idxs: Array) -> bool:
	if start_hand.is_empty() or state != "plan":
		return false
	var seen := {}
	for i in idxs:
		if int(i) < 0 or int(i) >= start_hand.size() or seen.has(int(i)):
			return false
		seen[int(i)] = true
	if idxs.size() != start_pick_n():
		return false
	for i in idxs:
		var h: Dictionary = start_hand[int(i)]
		var p := {"kind": h["kind"], "style": h["style"], "tier": tier_for_wave(progress()), "start": true, "name": h["name"]}
		for key in ["slots", "lean", "premium", "wild", "wrap"]:
			if h.has(key):
				p[key] = h[key]
		pending.append(_stamp(p))
	start_hand = []
	return true


## Kept for the screens: the free booster is a single general pack now (the shop sells the rest).
func pack_choices() -> Array:
	return [{"kind": "free", "name": PackTier.pack_name(db, {"kind": "free"}), "desc": "Any soldier from your pool."}]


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
## appear here. `style` narrows it to one age ("age3"), as an Age booster does; `age` > 0 to that roster age.
func pool(kind: String, style: String = "", age: int = 0) -> Array:
	var out: Array = []
	for id in REC["units"]:
		var U: Dictionary = REC["units"][id]
		if bool(U.get("retired", false)):
			continue
		if age > 0 and int(U.get("age", 0)) != age:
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
		"mythic", "general", "warlord":
			return PackTier.ODDS[kind]
	var t := tier if tier != "" else tier_for_wave(progress())
	return db.act["pack_tiers"][t]["odds"]


## Which age a booster card comes from (section 6.8): the current age, the previous or the next ("ahead of its time",
## Rare or better), by recruits.json "offers"; the Age of Myth only in its own age, or as the rare Wonder slot of Elite
## and Mythic boosters. Returns [age, min rarity index].
func _offer_age(kind: String) -> Array:
	var O: Dictionary = REC["offers"]
	var cur := troop_age()
	var top := kind in ["elite", "mythic", "general", "warlord"]
	if top and rng.randf() < float(O.get("wonder", 0.0)) and cur != 4:
		return [4, 0]
	var w: Array = O["elite"] if top else O["shop"]
	var x := rng.randf() * (float(w[0]) + float(w[1]) + float(w[2]))
	var a := cur
	var floor_i := 0
	if x >= float(w[0]) + float(w[1]):
		a = cur + 1
		floor_i = DeckCards.rar_i(str(O.get("next_min", "rare")))
	elif x >= float(w[0]):
		a = cur - 1
	# Myth troops stay in their own age: the ages either side reach past it (V's previous age is III)
	if a == 4 and cur != 4:
		a += -1 if cur > 4 else 1
	if a < 1 or a > 10:
		return [cur, 0]
	return [a, floor_i]


func _offer(kind: String, style: String, odds: Array) -> Dictionary:
	var age := 0
	var floor_i := 0
	if not kind in ["age", "style"]:
		var oa := _offer_age(kind)
		age = int(oa[0])
		floor_i = int(oa[1])
	var P := pool(kind, style, age)
	if P.is_empty():
		P = pool(kind, style, troop_age())
	if P.is_empty():
		P = pool("free", "", troop_age())
	var r := _roll_rarity(odds)
	if DeckCards.rar_i(r) < floor_i:
		r = DeckCards.RAR[floor_i]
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


## How many packs until the finish pity timer guarantees a finish (1: the next pack is sure to bring one).
func finish_due_in() -> int:
	return maxi(1, CardFinish.PITY - dry_packs + 1)


## Whether the pack screens hint that a finish is due soon (the guarantee is at most CardFinish.PITY_HINT packs away).
func finish_due_soon() -> bool:
	return finish_due_in() <= CardFinish.PITY_HINT


## Open the next pending booster. With {"auto": true} only a handed-out booster opens (free, boss, premium), never a
## bought one: those wait until the player opens them.
func open_pack(choice: Dictionary = {}) -> Dictionary:
	if pending.is_empty() or state != "plan" or not pack.is_empty():
		return {}
	var at := clampi(int(choice.get("at", 0)), 0, pending.size() - 1)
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
	# the strength it was stamped with when you got it (older entries: now)
	var lvl := int(p.get("lvl", progress()))
	_open_age = int(p.get("age", 0))
	var kind := str(p.get("kind", "free"))
	var style := str(p.get("style", ""))
	var odds := odds_for(kind, str(p.get("tier", "")))
	var premium := kind in ["premium", "elite"] or bool(p.get("premium", false))
	if premium or bool(p.get("lean", false)):
		odds = RUN["tier_odds"]["premium"]  # the starting wildcard: premium odds (guaranteed Rare only if premium)
	var offers: Array = []
	var PK: Dictionary = REC.get("packs", {})
	var keep_n := int(RUN["pack"]["keep"])
	if kind == "army":
		# the beaten army's own pack: 3 of its unit types (captured, in its colours), at least one Uncommon or better
		var st := int(p.get("skin", wave))
		var fid := str(skin(st).get("fid", wave_def(st)["army"]))
		var A: Dictionary = PK.get("army", {})
		keep_n = int(A.get("keep", 1))
		var ri0 := DeckCards.rar_i(str(A.get("floor", "uncommon")))
		for k in int(A.get("open", 3)):
			var r := _roll_rarity(odds)
			if k == 0 and DeckCards.rar_i(r) < ri0:
				r = DeckCards.RAR[ri0]
			offers.append(scale_card(captured(fid, rng.randi() % 5, r, st), lvl))
		# the run's own stream, not the global one (the battle's effects roll that: a full and a quick battle must leave
		# the same packs behind them)
		for k in range(offers.size() - 1, 0, -1):
			var j := rng.randi() % (k + 1)
			var tmp = offers[k]
			offers[k] = offers[j]
			offers[j] = tmp
	elif kind == "boss":
		# a boss pack: troops from the beaten army (in its own art), Rare or better
		var SK := skin(int(p.get("skin", wave)))
		var fid := str(SK.get("fid", ""))
		# first, the boss: a mini leader who joins you with a squadron of their army's troops that fights smarter (no aura)
		keep_n = int(PK.get("boss", {}).get("keep", keep_n))
		var lc := DeckCards.make(db, "commander", fid, 0, "legendary")
		lc["skin"] = int(SK.get("skin", p.get("skin", wave)))  # the army's art id
		lc["n"] = DeckCards.troops_per_card(db, lc)  # the boss and their squadron
		offers.append(lc)
		for k in pack_size() - 1:
			var r := _roll_rarity(RUN["tier_odds"]["premium"])
			if DeckCards.rar_i(r) < 2:
				r = "rare"
			offers.append(scale_card(captured(fid, rng.randi() % 5, r, int(p.get("skin", wave))), lvl))
	else:
		var slots: Array = p.get("slots", [])
		for k in pack_size():
			var sk := str(slots[k]) if k < slots.size() else kind
			offers.append(scale_card(_offer(sk, style, odds), lvl))
	if premium:
		# guarantee: at least one Rare or better
		var best := 0
		for c in offers:
			best = maxi(best, DeckCards.rar_i(c["r"]))
		if best < 2:
			var c0: Dictionary = offers[-1]
			if c0["src"] == "recruit":
				c0["r"] = "rare"
	elif kind in ["free", "recruit", "army"]:
		# every ordinary booster and army pack holds a Rare or better: if none rolled, one slot rolls again among Rare and
		# up, at the pack's own odds
		var top := 0
		for c in offers:
			top = maxi(top, DeckCards.rar_i(c["r"]))
		var slots2 := offers.filter(func(c): return c["src"] != "commander")
		if top < 2 and not slots2.is_empty():
			var up: Array = odds.duplicate()
			for i in mini(2, up.size()):
				up[i] = 0.0
			if up.reduce(func(a, b): return float(a) + float(b), 0.0) <= 0.0:
				up = [0.0, 0.0, 1.0]
			(slots2[-1] as Dictionary)["r"] = _roll_rarity(up)
	var nm := PackTier.pack_name(db, p)  # the pack ladder (army and boss packs keep their own names, below)
	if p.has("name"):
		nm = str(p["name"])
	elif kind == "army":
		nm = "%s Pack" % str(wave_def(int(p.get("skin", wave))).get("army_name", db.deck_f[str(skin(int(p.get("skin", wave))).get("fid", wave_def(int(p.get("skin", wave)))["army"]))]["name"]))
	elif kind == "boss":
		var SKb := skin(int(p.get("skin", wave)))
		nm = "%s's Pack" % str((SKb.get("boss", {}) as Dictionary).get("name", "Boss"))
	# the card designs follow the age the pack is opened in; a few cards come out "live" (a moving picture, cosmetic only).
	# The live roll uses its own hash so the run's random stream (and so every other roll) is unchanged.
	for oi in offers.size():
		var oc: Dictionary = offers[oi]
		oc["age"] = mini(current_age(), AGE_END.size())
		if not DeckCards.is_live(oc) and float(absi(hash("%d:%d:%d:%d" % [seed, lvl, next_sid, oi])) % 10000) / 10000.0 < DeckCards.LIVE_CHANCE:
			oc["live"] = true
	# honours (CardFinish): a surface finish, Valour and collector marks, on their own random stream as well
	CardFinish.roll_pack(offers, "%d:%d:%d" % [seed, lvl, next_sid], packs_opened == 0, dry_packs >= CardFinish.PITY)
	packs_opened += 1
	dry_packs = 0 if offers.any(func(c): return CardFinish.surface(c) != "") else dry_packs + 1
	_open_age = 0
	pack = {"kind": kind, "style": style, "tier": p.get("tier", ""), "lvl": lvl, "offers": offers, "kept": [], "name": nm,
		"art": str(p.get("art", pack_art(wave))), "keep_n": keep_n,
		"art_id": int(skin(int(p.get("skin", wave))).get("skin", 0)),  # an army or boss pack's art (PackArt)
		"wrap": str(p.get("wrap", "")), "look": int(p.get("look", 0)), "premium": premium, "handout": handout_of(p),
		"fid": str(skin(int(p.get("skin", wave))).get("fid", "")) if kind in ["army", "boss"] else ""}
	# an age-climax boss also offers a Legend; a Mythic booster now and then (recruits.json offers.legend_mythic)
	if kind == "legend" or bool(p.get("legend", false)) or (kind == "mythic" and rng.randf() < float(REC["offers"].get("legend_mythic", 0.0))):
		pack["legend"] = grant_legend()
	return pack


## How a pack arrives (PackOpening's hand-out scene): "start" (the starting picks), "army" (off the beaten army's
## banner), "boss" (the burning skyline), "premium" (a boss wave without its own pack), "legend" (a Legend booster,
## bought or not); "" for a bought pack, which just appears.
static func handout_of(p: Dictionary) -> String:
	var kind := str(p.get("kind", ""))
	if kind == "legend":
		return "legend"
	if bool(p.get("start", false)):
		return "start"
	if kind in ["army", "boss", "premium"]:
		return kind
	return ""


## A captured enemy unit (an army or boss pack card): unit u of army fid as beaten at stage st, in that stage's colours,
## with the class of its campaign role (recruits.json "role_class") and the age set of its army's age (section 6.9).
func captured(fid: String, u: int, r: String, st: int) -> Dictionary:
	var c := DeckCards.make(db, "faction", fid, u, r)
	c["skin"] = int(skin(st).get("skin", st))  # the army's art id (CampaignAges); st is the stage it was beaten at
	c["stage"] = int(c["skin"])
	if endless_art(st) > 0:
		# Endless: the skin stays the raw stage (what it fights with is unchanged); the card shows the cut army that led
		# the wave (its name, model and card art: DeckCards.look_art)
		c["army_art"] = endless_art(st)
	var roles: Array = (db.campaign.get("roles", {}) as Dictionary).get(str(st), [])
	var role := str(roles[u]) if u < roles.size() else ""
	c["cls"] = str(REC.get("role_class", {}).get(role, _class_of_cat(DeckCards.cat(db, c))))
	c["set"] = "age%d" % troop_age(st)
	return c


static func _class_of_cat(cat: String) -> String:
	match cat:
		"reach":
			return "SP"
		"ranged":
			return "AR"
		"support":
			return "SU"
		"elite":
			return "EL"
	return "LI"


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
	if pack["kept"].size() >= int(pack.get("keep_n", RUN["pack"]["keep"])):
		return false
	pack["kept"].append(i)
	var c: Dictionary = pack["offers"][i]
	var pv: Dictionary = merge_preview([c])[0]
	var sid := add_card(c)
	if int(pv["sid"]) >= 0:
		# it joined a stack already in the army: noted, so the pack screen can say so (the card isn't lost)
		if not pack.has("merged"):
			pack["merged"] = []
		pack["merged"].append({"offer": i, "sid": sid, "name": DeckCards.title(db, stack(sid)["card"]),
			"from": int(pv["from"]), "to": int(pv["to"])})
	return true


func close_pack() -> void:
	pack = {}


# ------------------------------------------------------------------ the shop (boosters only)
## The shop is rolled at the start of each intermission (after a battle) and on a paid reroll, at the run's progression,
## never at the territory marched on: changing route on the globe leaves its stock and prices as they are.
func _roll_shop() -> void:
	shop.clear()
	shop_lvl = progress()
	var SH: Dictionary = REC["shop"]
	var kinds: Array = []
	var tot := 0.0
	for k in SH["kinds"]:
		if k == "legend" and (legends.size() >= council_slots() or legend_choices().is_empty()):
			continue  # no Legend booster while the War Council is full
		if shop_lvl >= int(SH["kinds"][k]["from"]):
			kinds.append(k)
			tot += float(SH["kinds"][k]["w"])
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
			"price": int(K["price"]) + shop_lvl / int(SH["per_wave"]) + price_rise(), "sold": false}
		if pick in ["age", "style"]:
			e["style"] = "age%d" % age_booster_age()
			e["desc"] = REC["styles"][e["style"]]["desc"]
		e["name"] = PackTier.pack_name(db, e)  # the pack ladder
		e["look"] = absi(hash(str(rng.state))) % 1000  # its wrapper finish's pick (PackArt.finish_of); reads, never draws
		shop.append(e)


## The age an Age booster in the shop holds: your own (two in three) or the one before it (to finish a set); the Age of
## Myth only while you are in it.
func age_booster_age() -> int:
	var a := troop_age()
	if a > 1 and rng.randf() < 1.0 / 3.0:
		a -= 1
		if a == 4:
			a = 3
	return a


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
	if str(e["kind"]) == "legend" and legends.size() + _bought_legends() >= council_slots():
		return false
	gold -= int(e["price"])
	pending.append(_stamp({"kind": e["kind"], "style": e["style"], "bought": true, "look": int(e.get("look", 0))}))
	bought_round += 1
	var up := int(REC["shop"].get("rise", 0))
	for s in shop:
		s["price"] = int(s["price"]) + up
	return true


## What this round's buying has added to every booster's price (back to 0 next round).
func price_rise() -> int:
	return bought_round * int(REC["shop"].get("rise", 0))


func _bought_legends() -> int:
	var n := 0
	for p in pending:
		if str(p.get("kind", "")) == "legend":
			n += 1
	return n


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
	# the rarity value is paid once per card: a split stack carries only its share of it (split() hands it out)
	var base := float(SL["rarity"][maxi(0, DeckCards.rar_i(s["card"]["r"]))]) * float(s.get("share", 1.0))
	return int(floor(base)) + int(s["troops"]) / int(SL["per_troops"])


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
		if st != "" and not seen.has(uk) and REC["styles"].has(st):
			seen[uk] = true
			var wgt := 1
			if str(d["card"]["src"]) == "recruit":
				wgt = int(REC["units"][d["card"]["id"]].get("set_w", 1))  # the Elder Dragon counts twice
			out[st] = int(out.get(st, 0)) + wgt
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
	var G: Dictionary = REC.get("gold", {})
	var base := int(G.get("clear", RUN["gold_clear"])) + int(G.get("per_10", RUN.get("gold_per_10", 0))) * (ww / 10)
	var boss := int(G.get("boss", RUN["gold_boss"])) if is_boss_wave(ww) else 0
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
		R[key] = float(R[key]) + v * float(R.get("w", 1.0))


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
		# seasoned ranks (fold): a stack's troops beyond the cap make each soldier stronger
		var vet := float(s.get("vet", 1.0))
		if vet != 1.0:
			for stat0 in ["atk", "hp"]:
				R[stat0] = float(R[stat0]) * vet
				R["log"].append({"k": "veteran", "name": "Seasoned ranks", "stat": stat0, "op": "mult", "v": snappedf(vet, 0.01)})
		# flat bonuses are per troop as authored: a soldier carrying several gets each one's share (_apply)
		R["w"] = DeckCards.weight(db, d["card"]) * vet
		R["base_atk"] = R["atk"]
		R["base_hp"] = R["hp"]
		for km in DeckCards.keyword_mult(db, st["fx"]):
			R["atk"] = float(R["atk"]) * float(km[1])
			R["log"].append({"k": "keyword", "name": str(km[0]), "stat": "atk", "op": "mult", "v": float(km[1])})
		# Veteran Cadre: a battalion two or more ages behind the current age (section 6.7)
		var RT: Dictionary = REC.get("retrain", {})
		var ca := card_age(d["card"])
		if ca > 0 and ca <= troop_age() - int(RT.get("veteran_gap", 2)):
			_apply(R, "hp", "mult", 1.0 + float(RT.get("veteran_hp", 0.15)))
			R["log"].append({"k": "veteran", "name": "Veteran Cadre", "stat": "hp", "op": "mult", "v": 1.0 + float(RT.get("veteran_hp", 0.15))})
		# a Manual of level 2+ for the class: +5% HP and ATK
		var cl := card_class(d["card"])
		if int(manuals.get(cl, 0)) >= 2:
			for stat2 in ["atk", "hp"]:
				_apply(R, stat2, "mult", 1.05)
			R["log"].append({"k": "manual", "name": str(REC["classes"][cl]["manual"]["name"]), "stat": "hp", "op": "mult", "v": 1.05})
		# the collection: an age's set in the Binder makes that age's troops stronger (BinderRules.card_bonus_pct)
		var cpct := BinderRules.card_bonus_pct(collection, d["card"])
		if cpct > 0:
			for stat3 in ["atk", "hp"]:
				_apply(R, stat3, "mult", 1.0 + cpct / 100.0)
				R["log"].append({"k": "collection", "name": "Collection", "stat": stat3, "op": "mult", "v": 1.0 + cpct / 100.0})
			R["collection"] = cpct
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
				if str(e0["k"]) != "buff" or Battalions.reach(self, int(d["sid"]), d["tile"], int(d2["sid"]), d2["tile"]) > int(e0["r"]) or not _matches(str(e0["to"]), DeckCards.style(db, d["card"]), T0):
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
	# the collection, as one line of the tally ("Collection +X%"), over the first stack it boosts
	var best := 0
	var first := -1
	for d5 in dep:
		var cp := int(out[int(d5["sid"])].get("collection", 0))
		if cp > 0 and first < 0:
			first = int(d5["sid"])
		best = maxi(best, cp)
	if first >= 0:
		tally.append({"k": "collection", "to": first, "stat": "hp", "op": "mult", "v": 1.0 + best / 100.0, "label": "Collection +%d%%" % best})
	# the boxes' row roles and combos (section 17.1; scripts/deck/battalions.gd, tactics.json "rows", "combos")
	Battalions.apply_combos(self, out, tally)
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
	for sid in out:
		out[sid]["atk"] = snappedf(float(out[sid]["atk"]), 0.1)
		out[sid]["hp"] = snappedf(float(out[sid]["hp"]), 0.1)
	return {"stacks": out, "tally": tally, "sets": sets(), "legends": legends.duplicate(), "manuals": manuals.duplicate()}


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
		fold(s5)
		notes.append("%s +%d troops" % [DeckCards.title(db, s5["card"]), add])
	return notes


# ------------------------------------------------------------------ retraining, Legends, Manuals (section 6.7, 6.11)
## A card's roster age: a troop's own (plus its Ascensions), a captured unit's army's; 0 for others.
func card_age(c: Dictionary) -> int:
	if str(c["src"]) == "recruit":
		return int(REC["units"].get(c["id"], {}).get("age", 0)) + int(c.get("asc", 0))
	if c.has("set"):
		return int(str(c["set"]).substr(3))
	return 0


## A card's class (LI, SP, HC ...): a troop's own, a captured unit's from its campaign role; "" for others.
func card_class(c: Dictionary) -> String:
	if str(c["src"]) == "recruit":
		return str(REC["units"].get(c["id"], {}).get("cls", ""))
	return str(c.get("cls", ""))


## What battalion sid can retrain into: [{id, age, cost, ascend}]. A troop moves one step along its upgrade line (either
## branch); a Myth troop Ascends in place (the same troop at the next age's stats); a captured unit joins its class's
## line at the next age that has one.
func retrain_options(sid: int) -> Array:
	var s := stack(sid)
	if s.is_empty():
		return []
	var c: Dictionary = s["card"]
	var out: Array = []
	var ids: Array = []
	if str(c["src"]) == "recruit":
		var U: Dictionary = REC["units"].get(c["id"], {})
		if bool(U.get("ascend", false)):
			if card_age(c) < 10:
				out.append({"id": str(c["id"]), "age": card_age(c) + 1, "ascend": true})
		else:
			ids = U.get("next", [])
	elif c.has("cls") and str(c["src"]) == "faction":
		var best := 99
		for id in REC["units"]:
			var V: Dictionary = REC["units"][id]
			if bool(V.get("retired", false)) or bool(V.get("ascend", false)) or str(V.get("cls", "")) != str(c["cls"]):
				continue
			var a := int(V["age"])
			if a > card_age(c) and a <= best:
				if a < best:
					ids = []
					best = a
				ids.append(id)
	for id in ids:
		out.append({"id": str(id), "age": int(REC["units"][id]["age"]), "ascend": false})
	for o in out:
		o["cost"] = retrain_cost(sid, int(o["age"]))
	return out


## 4 + 2 x the target age + troops / 20 gold (recruits.json "retrain").
func retrain_cost(sid: int, to_age: int) -> int:
	var RT: Dictionary = REC["retrain"]
	return int(RT["base"]) + int(RT["per_age"]) * to_age + int(stack(sid).get("troops", 0)) / int(RT["per_troops"])


## Retrain battalion sid into troop to_id (one of retrain_options) for gold, once per battalion per wave. It keeps its
## troops, growth, rolled rarity steps and plot; it takes the new troop's stats, class and model.
func retrain(sid: int, to_id: String) -> bool:
	if state != "plan" or int(retrained.get(sid, -1)) == wave:
		return false
	var opt := {}
	for o in retrain_options(sid):
		if str(o["id"]) == to_id:
			opt = o
	if opt.is_empty() or gold < int(opt["cost"]):
		return false
	var s := stack(sid)
	var c: Dictionary = s["card"]
	var nc: Dictionary
	if bool(opt["ascend"]):
		nc = c.duplicate()
		nc["asc"] = int(c.get("asc", 0)) + 1
	else:
		var base_new := DeckCards.rar_i(str(REC["units"][to_id]["r"]))
		# a troop keeps its rolled steps above its base rarity; a captured unit keeps its rarity if that is higher
		var ri := maxi(base_new, DeckCards.rar_i(str(c["r"])))
		if str(c["src"]) == "recruit":
			ri = base_new + maxi(0, DeckCards.rar_i(str(c["r"])) - DeckCards.rar_i(str(REC["units"][c["id"]]["r"])))
		ri = clampi(ri, 0, 6)
		nc = DeckCards.make(db, "recruit", to_id, 0, DeckCards.RAR[ri], str(c.get("fin", "")))
		for k in ["split", "live", "age"]:
			if c.has(k):
				nc[k] = c[k]
		if not nc.has("split"):
			nc["split"] = sid  # a retrained battalion stays its own stack
	gold -= int(opt["cost"])
	s["card"] = nc
	retrained[sid] = wave
	if roster_log.has(sid):
		roster_log[sid]["card"] = nc
	return true


## War Council slots: 2, +1 at roster ages 3, 6 and 9.
func council_slots() -> int:
	var C: Dictionary = REC.get("council", {"base": 2, "plus_at": []})
	var n := int(C["base"])
	for a in C["plus_at"]:
		if troop_age() >= int(a):
			n += 1
	return n


## The Legends you could still take: of your age or earlier, not on the Council.
func legend_choices() -> Array:
	var out: Array = []
	for id in REC.get("legends", {}):
		if not legends.has(id) and int(REC["legends"][id]["age"]) <= troop_age():
			out.append(id)
	return out


## Seat a Legend on the War Council (id, or "" for a seeded one of legend_choices()). Returns its id, "" when the
## Council is full or none is left.
func grant_legend(id: String = "") -> String:
	if legends.size() >= council_slots():
		return ""
	var ch := legend_choices()
	if ch.is_empty():
		return ""
	if id == "" or not ch.has(id):
		id = str(ch[rng.randi() % ch.size()])
	legends.append(id)
	return id


## The next Manual level for class cl and its price; a Manual is bought straight from the shop (no booster).
func manual_price(cl: String) -> int:
	var M: Dictionary = REC["shop"]["manual"]
	return int(M["price"]) + int(M["step"]) * int(manuals.get(cl, 0))


func buy_manual(cl: String) -> bool:
	var M: Dictionary = REC["shop"]["manual"]
	if state != "plan" or not REC["classes"].has(cl) or int(manuals.get(cl, 0)) >= int(M["max"]) or gold < manual_price(cl):
		return false
	gold -= manual_price(cl)
	manuals[cl] = int(manuals.get(cl, 0)) + 1
	return true


## Old cards (v0.0.77 and before) in this run, mapped on load: an old recruit becomes the troop that took it over
## (REC_ALIASES) at max(its rolled rarity, the troop's base rarity), keeping its troops and growth; an economy card is
## sold for 1.5x its sell value (the Dragon's Hoard also seats a Legend). Returns {mapped, refunded, gold}.
func migrate() -> Dictionary:
	var out := {"mapped": 0, "refunded": 0, "gold": 0}
	var RF: Dictionary = REC.get("refund", {"mult": 1.5, "legend_booster": []})
	for s in stacks.duplicate():
		var c: Dictionary = s["card"]
		if str(c["src"]) != "recruit":
			continue
		var id := str(c["id"])
		if REC_ALIASES.has(id) and not (REC["units"].has(id) and not bool(REC["units"][id].get("retired", false))):
			var to := str(REC_ALIASES[id])
			c["id"] = to
			c["r"] = DeckCards.RAR[maxi(DeckCards.rar_i(str(c["r"])), DeckCards.rar_i(str(REC["units"][to]["r"])))]
			out["mapped"] = int(out["mapped"]) + 1
		elif bool(REC["units"].get(id, {}).get("refund", false)) or not REC["units"].has(id):
			var v := int(round(sell_value(int(s["sid"])) * float(RF["mult"])))
			gold += v
			out["gold"] = int(out["gold"]) + v
			out["refunded"] = int(out["refunded"]) + 1
			if (RF.get("legend_booster", []) as Array).has(id):
				grant_legend()
			board.bench(int(s["sid"]))
			stacks.erase(s)
			if retinue == int(s["sid"]):
				retinue = -1
	return out


# ------------------------------------------------------------------ battalions (section 17, the box model)
## A battalion is a box: {id, name, at: [x, y] (its block's front-left plot on the board), sealed, route: [[x, y], ..]
## (up to max_waypoints, plot units), trigger: {kind, v}, end, reserve}. Its cards are the ones standing on its block's
## plots (scripts/deck/battalions.gd: the rules, sealing, the auto layout, row roles and combos). Trigger and end
## names come from recruits.json "battalion"; the box's size from tactics.json "block".
func bat_cfg() -> Dictionary:
	return REC.get("battalion", {"max_waypoints": 3, "triggers": ["now", "after", "attacked", "engages", "signal"],
		"after_s": [1, 20], "ends": ["hold", "engage", "pursue", "return"]})


## How many boxes you may field (3 to start, more as your troops age).
func battalion_slots() -> int:
	return Battalions.slots(self)


func battalion(bid: int) -> Dictionary:
	for b in battalions:
		if int(b["id"]) == bid:
			return b
	return {}


## The box stack sid stands in (-1: none).
func battalion_of(sid: int) -> int:
	var t := board.tile_of(sid)
	return -1 if t.x < 0 else Battalions.at_tile(self, t)


## A new empty box record (no block yet: Battalions.create places it). force: past the slot limit.
func new_battalion(nm: String = "", force := false) -> int:
	if not force and battalions.size() >= battalion_slots():
		return -1
	var bid := next_bid
	next_bid += 1
	battalions.append({"id": bid, "name": nm if nm != "" else "Battalion %d" % bid, "sealed": false, "route": [],
		"trigger": {"kind": "now", "v": 0}, "end": "engage", "facing": 0})
	return bid


func remove_battalion(bid: int) -> void:
	battalions = battalions.filter(func(b): return int(b["id"]) != bid)
	for b in battalions:
		if str(b["trigger"]["kind"]) == "engages" and int(b["trigger"]["v"]) == bid:
			b["trigger"] = {"kind": "now", "v": 0}


## The cards of box bid, front row first.
func battalion_sids(bid: int) -> Array:
	return Battalions.members(self, bid)


## Seal box bid (10 cards or more); the next box opens. -1: it can't be sealed.
func seal(bid: int) -> int:
	return Battalions.seal(self, bid) if state == "plan" else -1


## A battalion moves at its slowest card's speed (0 when empty).
func battalion_speed(bid: int) -> float:
	var sp := INF
	for sid in battalion_sids(bid):
		sp = minf(sp, float(DeckCards.sim_squad(db, stack(sid)["card"]).get("speed", 62)))
	return 0.0 if sp == INF else sp


## A card's Command cost: its class's (2 for Artillery and Siege units, 1 for the rest).
func card_cmd(c: Dictionary) -> int:
	var cl := card_class(c)
	return int(REC["classes"][cl].get("cmd", 1)) if REC["classes"].has(cl) else 1


## A battalion's Command cost: the sum of its cards.
func battalion_cost(bid: int) -> int:
	var n := 0
	for sid in battalion_sids(bid):
		n += card_cmd(stack(sid)["card"])
	return n


## Draw battalion bid's route: up to max_waypoints points [x, y]; [] to hold its ground.
func set_route(bid: int, pts: Array) -> bool:
	var b := battalion(bid)
	if b.is_empty() or pts.size() > int(bat_cfg()["max_waypoints"]):
		return false
	var R: Array = []
	for pt in pts:
		if not (pt is Array or pt is Vector2 or pt is Vector2i) or (pt is Array and pt.size() != 2):
			return false
		R.append([float(pt[0]) if pt is Array else float(pt.x), float(pt[1]) if pt is Array else float(pt.y)])
	b["route"] = R
	b["route_set"] = true
	return true


## When battalion bid moves: "now", "after" (v seconds, 1-20), "attacked", "engages" (v: another battalion's id) or
## "signal" (the king's horn).
func set_trigger(bid: int, kind: String, v: int = 0) -> bool:
	var b := battalion(bid)
	var C := bat_cfg()
	if b.is_empty() or not (C["triggers"] as Array).has(kind):
		return false
	if kind == "after":
		v = clampi(v, int(C["after_s"][0]), int(C["after_s"][1]))
	elif kind == "engages":
		if v == bid or battalion(v).is_empty():
			return false
	else:
		v = 0
	b["trigger"] = {"kind": kind, "v": v}
	return true


## What battalion bid does at the end of its route: hold, engage, pursue or return.
## Box bid's formation (Battalions.forms: Shield Wall, Wedge, Horns, Column, Square, Skirmish): its slots take the
## new shape, its cards keep their order.
func set_form(bid: int, f: String) -> bool:
	return Battalions.set_form(self, bid, f)


func set_end(bid: int, e: String) -> bool:
	var b := battalion(bid)
	if b.is_empty() or not (bat_cfg()["ends"] as Array).has(e):
		return false
	b["end"] = e
	return true


## Keep the boxes in step with the board: a run always has a box to build, and an army standing outside every box (an
## older run) is boxed for you (Battalions.organize).
func sync_battalions() -> void:
	if battalions.is_empty() and not deployed().is_empty():
		Battalions.organize(self)
	Battalions.ensure_active(self)


## The boxes as saved: {v, next, list}.
func battalions_to_save() -> Dictionary:
	return {"v": 3, "next": next_bid, "list": battalions.duplicate(true)}


## Load saved boxes (JSON numbers come back as floats). Saves from before boxes (v 1 rank slots, or none at all) are
## migrated: the army deployed then is boxed (Battalions.organize), the strongest cards first.
func battalions_from_save(d: Variant) -> void:
	battalions = []
	next_bid = 1
	if d is Dictionary and int(d.get("v", 1)) >= 2 and d.get("list", null) is Array:
		next_bid = int(d.get("next", 1))
		for b0 in d["list"]:
			if not b0 is Dictionary:
				continue
			var b: Dictionary = (b0 as Dictionary).duplicate(true)
			b["id"] = int(b["id"])
			next_bid = maxi(next_bid, int(b["id"]) + 1)
			var T: Dictionary = b.get("trigger", {})
			b["trigger"] = {"kind": str(T.get("kind", "now")), "v": int(T.get("v", 0))}
			for k in [["route", []], ["end", "engage"], ["facing", 0], ["sealed", false], ["name", "Battalion %d" % int(b["id"])]]:
				if not b.has(k[0]):
					b[k[0]] = k[1]
			if b.get("at", null) is Array and (b["at"] as Array).size() == 2:
				b["at"] = [int(b["at"][0]), int(b["at"][1])]
			b["facing"] = int(b["facing"])
			b["sealed"] = bool(b["sealed"])
			battalions.append(b)
		if int(d.get("v", 1)) < 3:
			Battalions.migrate_v3(self)  # 3 x 5 boxes become 10-slot formations (section 17.9)
		Battalions.ensure_active(self)
		return
	if not deployed().is_empty():
		Battalions.organize(self)
	Battalions.ensure_active(self)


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
		var n := DeckCards.enemy_soldiers(db, A, chunk)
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
## Stage st's battlefield for this run's next battle (Terrain3D.battlefield_after last_field), the same until it's fought.
func field(st: int) -> Dictionary:
	if _field_at != st or _field.is_empty():
		_field = Terrain3D.battlefield_after(st, last_field)
		_field_at = st
	return _field


## The battle at stage st was fought on its field: the next one must follow it.
func _fought_on(st: int) -> void:
	var F := field(st)
	last_field = {"scenario": str(F.get("scenario", "")), "rise": float(F.get("rise", 0.0))}
	_field_at = -1


## The retinue, if it still exists and is deployed.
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


## The start of a wave: a new leg moves the settlement.
func _pre_wave() -> void:
	site_leg = Supply.leg(db, wave)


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
	_fought_on(wave)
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
	# how the battle ended (DeckField.outcome()); older results and the tile resolver only ever finish on a win
	var outcome := "defeat" if king_dead else (str(out.get("outcome", "victory")) if out is Dictionary else "victory")
	var lost := 0
	# the wounded return to the ranks between waves (no camp break: the old Rest's share comes back by itself)
	var heal_k := float(Supply.caps(db, acct)["heal"]) + origin_heal + float(db.econ["rest"]["heal"])
	var healed := 0
	last_losses.clear()
	var fought: Array = []  # the cards of the companies in this battle (for the Champion mark)
	for sid in res:
		var s := stack(int(sid))
		if s.is_empty():
			continue
		fought.append(s["card"])
		var l := int(res[sid]["lost"])
		lost += l
		kills_total += int(res[sid]["kills"])
		if roster_log.has(int(sid)):
			roster_log[int(sid)]["kills"] = int(roster_log[int(sid)]["kills"]) + int(res[sid]["kills"])
		s["troops"] = int(res[sid]["troops"])
		last_losses[int(sid)] = l
		# the wounded of every surviving company recover between waves
		if l > 0 and int(s["troops"]) > 0:
			var h := int(round(l * heal_k))
			s["troops"] = int(s["troops"]) + h
			healed += h
		fold(s)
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
	report["outcome"] = outcome
	if outcome == "timeout":
		report["foes_left"] = int(out.get("foes_left", 0))
	# the run ends only when the king falls (or the camp is razed); a king who outlives his army rebuilds it
	if camp <= 0 or king_dead:
		camp = maxi(0, camp)
		state = "over"  # won_run stays true if the campaign was already won (a fall in Endless)
		history.append(report)
		return report
	# only a real victory is paid and conquers: a timeout leaves the territory to be fought again
	if outcome == "victory" and not claimed.has(wave):
		claimed[wave] = true
		wins += 1  # the progression: rewards from here on are paid at the new level
		var wk := 0
		for sid in res:
			wk += int(res[sid]["kills"])
		var inc := income(wk)
		var cash := int(inc["total"])
		gold += cash
		report["gold"] = cash
		var H: Dictionary = db.econ["haul"]
		var hg := int(H["gold"]) + (int(H["gold_boss"]) if W["boss"] != "" else 0)
		haul["gold"] = int(haul["gold"]) + hg
		report["haul"] = {"gold": hg}
		report["deeds"] = _deeds(W, lost, res)
		report["income"] = inc
		report["growth"] = _grow_after_wave()
		if not beaten.has(W["army"]):
			beaten.append(W["army"])
		conquered[wave] = true
		at_stage = wave
		# the Champion mark: every card that fought in the battle that beat an age's climax boss
		if W["boss"] != "" and is_climax(int(W["wave"])):
			for fc in fought:
				CardFinish.mark_champion(fc)
			report["champions"] = fought.size()
		# every win hands out the beaten army's own pack (the only free pack, section 6.9); a boss's is bigger, and the
		# boss that closes an age also offers a Legend
		var SK := skin(int(W["wave"]))
		if W["boss"] != "":
			if not SK.is_empty() and SK.get("boss") != null:
				pending.append(_stamp({"kind": "boss", "skin": int(W["wave"]), "art": str(SK.get("pack", "")), "legend": is_climax(int(W["wave"]))}))
				report["boss_pack"] = str((SK["boss"] as Dictionary)["name"])
			else:
				pending.append(_stamp({"kind": "premium", "legend": is_climax(int(W["wave"]))}))
			report["premium"] = W["army"]
		else:
			pending.append(_stamp({"kind": "army", "skin": int(W["wave"]), "art": str(SK.get("pack", ""))}))
			report["army_pack"] = W["army"]
	history.append(report)
	if not won_run and not is_endless(wave) and current_age() > AGE_END.size():
		won_run = true  # the campaign is won; the run carries on into Endless
		report["victory"] = true
	var CR: Dictionary = RUN["camp_repair"]
	if outcome == "victory" and wave % int(CR["every"]) == 0 and camp < int(RUN["camp_hp"]):
		camp = mini(int(RUN["camp_hp"]), camp + int(CR["hp"]))
		report["repaired"] = int(CR["hp"])
	# march on: by default the first open territory of the age (choose another on the globe); a timeout stays put
	if outcome != "victory":
		pass
	elif won_run or is_endless(wave):
		wave = maxi(wave, int(RUN["waves"])) + 1
	else:
		var op := open_stages()
		wave = int(op[0]) if not op.is_empty() else int(RUN["waves"]) + 1
	state = "plan"
	Battalions.ensure_active(self)  # a new age can bring a box slot: the next box opens
	rerolls = 0
	bought_round = 0
	free_rerolls = int(econ()["reroll_free"])
	_roll_shop()
	next_mult = 1.0
	return report


## Whether stage w's boss is the last of its age (its pack also offers a Legend).
func is_climax(w: int) -> bool:
	if is_endless(w) or not is_boss_wave(w):
		return false
	for x in age_stages(age_of(w)):
		if x > w and is_boss_wave(x):
			return false
	return true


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
