class_name BattleRules
extends RefCounted
## Deterministic quick card battle. No nodes, no visuals: the battle view replays the event list.
##
## Each round: you draw 3 cards from your surviving fighters and play 1 (2 with a living leader or
## acting leader). The enemy's intent is shown first. Then every card that wasn't played skirmishes
## for 1 damage. After 3 rounds the side that lost the larger share of its strength routs.
##
## Context (opts): night, terrain (region id), ambush ("player"/"enemy"), boss (rule id),
## enemy_bonus (danger), night_bonus (night roamers), infirmary (save the first death),
## cowardly (free retreat).

const PLAYER := 0
const ENEMY := 1
const MAX_ROUNDS := 3
const HAND_SIZE := 3
const FIZZLE := 0.2
const LEADERLESS_ROUT_PENALTY := 0.15

var db: DataDB
var rng := RandomNumberGenerator.new()
var sides: Array = [{}, {}]
var round_no := 0
var hand: Array = []          # fighter indices on the player side
var intents: Array = []       # [{i, target}]
var result := ""              # "", win, rout_enemy, rout_player, retreat, loss
var start_hp: Array = [0, 0]
var cancelled: Dictionary = {}
var opts: Dictionary = {}
var terrain := ""
var boss := ""
var reflected_this_round := false
var infirmary_used := false
var saved_uid := -1
var combos_fired: Array = []


static func card_stats(db_: DataDB, card: Dictionary) -> Dictionary:
	var t := db_.type_def(card["t"])
	var hp := int(t.get("hp", 1))
	var atk := int(t.get("atk", 1))
	var sc := int(card.get("sc", 0))
	if sc >= 1: hp += 2
	if sc >= 2: atk += 1
	if sc >= 3: hp += 2
	var fin: Dictionary = db_.world.get("finishes", {}).get(card.get("fin", ""), {})
	atk += int(fin.get("atk", 0))
	hp += int(fin.get("hp", 0))
	return {"hp": hp, "atk": atk}


## opts may be a Dictionary of context, or (legacy) an int night bonus for the enemy.
func setup(db_: DataDB, player_armies: Array, enemy_army: Dictionary, seed_value: int, opts_ = {}) -> void:
	db = db_
	rng.seed = seed_value
	opts = opts_ if opts_ is Dictionary else {"night_bonus": int(opts_)}
	terrain = opts.get("terrain", "")
	boss = opts.get("boss", enemy_army.get("boss", ""))
	sides[PLAYER] = _make_side(player_armies, PLAYER)
	sides[ENEMY] = _make_side([enemy_army], ENEMY)
	start_hp = [_total_hp(PLAYER), _total_hp(ENEMY)]


func _make_side(armies: Array, side: int) -> Dictionary:
	var fighters: Array = []
	var armor := {}
	var motley := 0
	var mcfg: Dictionary = db.world["morale"]
	for a in armies:
		armor[int(a.get("id", 0))] = int(a.get("armor", 0))
		# Pure-blood armies (one faction) hold formation: +1 block a round.
		# Motley crews (3+ factions, rare) fight wild: +1 ATK.
		var comp := PackRules.composition(db, a)
		if comp == "pure":
			motley += 1
		var morale := int(a.get("morale", 60))
		var brave: bool = a.get("trait", "") == "brave"
		var blessed: bool = a.get("blessed", false)
		for c in a.get("cards", []):
			var st := card_stats(db, c)
			var t := db.type_def(c["t"])
			var atk := int(st["atk"])
			if comp == "motley":
				atk += 1
			if blessed:
				atk += 1
			if side == ENEMY:
				atk += int(opts.get("night_bonus", 0)) + int(opts.get("enemy_bonus", 0))
				if terrain == "crown":
					atk += 1
			if opts.get("night", false) and t.get("night", false):
				atk += 1
			if terrain == "marsh" and t.get("kind", "soldier") != "soldier":
				atk -= 1
			if terrain == "steppe" and t.get("mounted", false):
				atk += 1
			var hes := 0.0
			if side == PLAYER and morale < int(mcfg["low"]) and not (brave and morale > 40):
				hes = float(mcfg["hesitate_low"])
			fighters.append({"uid": c["uid"], "t": c["t"], "n": c.get("n", t.get("name", "")), "lead": c.get("lead", false),
				"acting": c.get("acting", false), "army": int(a.get("id", 0)), "hp": st["hp"], "max": st["hp"],
				"atk": maxi(1, atk), "ab": t.get("ability", "strike"), "lab": t.get("leader", ""), "alive": true,
				"kills": 0, "fac": t.get("faction", ""), "hes": hes, "brave": brave and morale > 40, "src": c})
	return {"f": fighters, "block": 0, "rally": 0, "cmd_used": false, "armor": armor, "motley": motley,
		"cowardly": _all_trait(armies, "cowardly")}


static func _all_trait(armies: Array, tr: String) -> bool:
	if armies.is_empty():
		return false
	for a in armies:
		if a.get("trait", "") != tr:
			return false
	return true


func _total_hp(s: int) -> int:
	var n := 0
	for f in sides[s]["f"]:
		if f["alive"]:
			n += int(f["hp"])
	return n


func alive(s: int) -> Array:
	var out: Array = []
	for i in sides[s]["f"].size():
		if sides[s]["f"][i]["alive"]:
			out.append(i)
	return out


func leader_index(s: int) -> int:
	for i in sides[s]["f"].size():
		var f: Dictionary = sides[s]["f"][i]
		if f["alive"] and f["lead"]:
			return i
	return -1


func has_leader(s: int) -> bool:
	return leader_index(s) >= 0


## Led by its leader card or by an acting leader who stepped up.
func is_led(s: int) -> bool:
	if has_leader(s):
		return true
	for f in sides[s]["f"]:
		if f["alive"] and f.get("acting", false):
			return true
	return false


func plays_allowed() -> int:
	return 2 if is_led(PLAYER) else 1


func fighter(s: int, i: int) -> Dictionary:
	return sides[s]["f"][i]


func is_over() -> bool:
	return result != ""


func start_round() -> Array:
	var ev: Array = []
	round_no += 1
	reflected_this_round = false
	combos_fired = []
	sides[PLAYER]["block"] = int(sides[PLAYER]["motley"])
	sides[ENEMY]["block"] = int(sides[ENEMY]["motley"])
	cancelled = {}
	var pool := alive(PLAYER)
	hand = []
	while hand.size() < HAND_SIZE and not pool.is_empty():
		hand.append(pool.pop_at(rng.randi() % pool.size()))
	intents = []
	var epool := alive(ENEMY)
	var n_int := 2 if is_led(ENEMY) else 1
	if boss == "double":
		n_int = maxi(2, n_int)
	var targets := alive(PLAYER)
	while intents.size() < n_int and not epool.is_empty() and not targets.is_empty():
		var i: int = epool.pop_at(rng.randi() % epool.size())
		intents.append({"i": i, "target": targets[rng.randi() % targets.size()]})
	if round_no == 1 and opts.get("ambush", "") == "player":
		for it in intents:
			cancelled[it["i"]] = true
		ev.append({"e": "ambush", "side": PLAYER})
	if round_no == 1 and opts.get("ambush", "") == "enemy":
		ev.append({"e": "ambush", "side": ENEMY})
		_skirmish(ENEMY, {}, ev)
		_check_wipe(ev)
	if round_no > 1 and boss == "regen":
		var w := _most_wounded(ENEMY)
		if w >= 0:
			ev.append({"e": "boss", "rule": "regen"})
			_heal(ENEMY, w, 3, ev)
	return ev


## Use the player's leader command (once per battle). Resolves immediately. Acting leaders have none.
func use_command(target: int) -> Array:
	var ev: Array = []
	var li := leader_index(PLAYER)
	if li < 0 or sides[PLAYER]["cmd_used"] or is_over():
		return ev
	sides[PLAYER]["cmd_used"] = true
	var ab: String = fighter(PLAYER, li)["lab"]
	ev.append({"e": "command", "side": PLAYER, "i": li, "ab": ab})
	_command(PLAYER, ab, target, ev)
	_check_wipe(ev)
	return ev


func _command(s: int, ab: String, target: int, ev: Array) -> void:
	var o := 1 - s
	match ab:
		"shieldwall":
			sides[s]["block"] += 8
			ev.append({"e": "block", "side": s, "n": 8})
		"warcry":
			sides[s]["rally"] += 2
			ev.append({"e": "buff", "side": s, "n": 2})
		"second_wind":
			for i in alive(s):
				_heal(s, i, 3, ev)
		"ambush":
			for i in alive(o):
				_damage(o, i, 3, false, s, -1, ev)
		"bulwark":
			if s == PLAYER:
				for it in intents:
					cancelled[it["i"]] = true
					ev.append({"e": "cancel", "side": ENEMY, "i": it["i"]})
			else:
				sides[s]["block"] += 6
				ev.append({"e": "block", "side": s, "n": 6})
		"hunt":
			var t := target if target >= 0 and fighter(o, target)["alive"] else _random_alive(o)
			if t >= 0:
				_damage(o, t, 9, false, s, -1, ev)


## The combo two played cards make together, if any: {name, bonus}.
func combo_for(i1: int, i2: int) -> Dictionary:
	var a := fighter(PLAYER, i1)
	var b := fighter(PLAYER, i2)
	var combos: Dictionary = db.cards.get("combos", {})
	var abs_ := [String(a["ab"]), String(b["ab"])]
	abs_.sort()
	var key := "%s+%s" % [abs_[0], abs_[1]]
	if combos.has(key):
		return combos[key]
	var rkey := "%s+%s" % [abs_[1], abs_[0]]
	if combos.has(rkey):
		return combos[rkey]
	if a["fac"] == b["fac"] and combos.has("same_faction"):
		var c: Dictionary = combos["same_faction"].duplicate()
		c["name"] = String(c["name"]) % db.faction(a["fac"]).get("name", "")
		return c
	return {}


## Resolve a round. plays: [{i: hand fighter index, target: enemy fighter index}]
func resolve(plays: Array) -> Array:
	var ev: Array = []
	if is_over():
		return ev
	var played := {}
	# Enemy leader commands at the start of round 2.
	if round_no == 2 and has_leader(ENEMY) and not sides[ENEMY]["cmd_used"]:
		sides[ENEMY]["cmd_used"] = true
		var eli := leader_index(ENEMY)
		var eab: String = fighter(ENEMY, eli)["lab"]
		ev.append({"e": "command", "side": ENEMY, "i": eli, "ab": eab})
		_command(ENEMY, eab, _random_alive(PLAYER), ev)
		if _check_wipe(ev):
			return ev
	var allowed := plays_allowed()
	var valid: Array = []
	for p in plays.slice(0, allowed):
		var i := int(p["i"])
		if hand.has(i) and not played.has(i) and fighter(PLAYER, i)["alive"]:
			valid.append(p)
			played[i] = true
	var bonus := 0
	if valid.size() == 2:
		var cb := combo_for(int(valid[0]["i"]), int(valid[1]["i"]))
		if not cb.is_empty():
			bonus = int(cb.get("bonus", 0))
			combos_fired.append(cb["name"])
			ev.append({"e": "combo", "name": cb["name"], "n": bonus})
	for k in valid.size():
		var p: Dictionary = valid[k]
		_act(PLAYER, int(p["i"]), int(p.get("target", -1)), ev, bonus if k == 1 else 0)
		if _check_wipe(ev):
			return ev
	var eplayed := {}
	for it in intents:
		var i := int(it["i"])
		if not fighter(ENEMY, i)["alive"]:
			continue
		eplayed[i] = true
		if cancelled.has(i):
			continue
		_act(ENEMY, i, int(it["target"]), ev, 0)
		if _check_wipe(ev):
			return ev
	_skirmish(PLAYER, played, ev)
	if _check_wipe(ev):
		return ev
	_skirmish(ENEMY, eplayed, ev)
	if _check_wipe(ev):
		return ev
	if round_no >= MAX_ROUNDS:
		_rout_check(ev)
	return ev


func _act(s: int, i: int, target: int, ev: Array, bonus: int) -> void:
	var f := fighter(s, i)
	var o := 1 - s
	ev.append({"e": "play", "side": s, "i": i, "ab": f["ab"]})
	var fizzle := 0.0 if is_led(s) else FIZZLE
	fizzle += float(f.get("hes", 0.0))
	if f.get("brave", false):
		fizzle = 0.0
	if fizzle > 0.0 and rng.randf() < fizzle:
		ev.append({"e": "fizzle", "side": s, "i": i})
		return
	var atk := int(f["atk"]) + int(sides[s]["rally"]) + bonus
	if target < 0 or target >= sides[o]["f"].size() or not fighter(o, target)["alive"]:
		target = _random_alive(o)
	match f["ab"]:
		"guard":
			var mult := 4 if terrain == "kiln" else 2
			sides[s]["block"] += atk * mult
			ev.append({"e": "block", "side": s, "n": atk * mult})
		"volley":
			var vb := 1 if terrain == "tide" else 0
			for k in 2:
				var t := _random_alive(o)
				if t >= 0:
					_damage(o, t, atk + vb, false, s, i, ev)
		"pierce":
			if target >= 0:
				_damage(o, target, atk, true, s, i, ev)
		"heal":
			var w := _most_wounded(s)
			if w >= 0:
				_heal(s, w, atk * 2, ev)
		"stun":
			if target >= 0:
				_damage(o, target, atk, false, s, i, ev)
				if s == PLAYER:
					for it in intents:
						if int(it["i"]) == target and not cancelled.has(target):
							cancelled[target] = true
							ev.append({"e": "cancel", "side": ENEMY, "i": target})
		"cleave":
			for t in alive(o):
				_damage(o, t, atk, false, s, i, ev)
		"rally":
			if target >= 0:
				_damage(o, target, atk, false, s, i, ev)
			sides[s]["rally"] += 1
			ev.append({"e": "buff", "side": s, "n": 1})
		_:
			if target >= 0:
				_damage(o, target, atk, false, s, i, ev)


func _skirmish(s: int, played: Dictionary, ev: Array) -> void:
	var o := 1 - s
	var any := false
	for i in alive(s):
		if played.has(i):
			continue
		var t := _random_alive(o)
		if t < 0:
			return
		if not any:
			ev.append({"e": "skirmish", "side": s})
			any = true
		# Frozen ground: skirmishes land half as often.
		if terrain == "frost" and rng.randf() < 0.5:
			continue
		_damage(o, t, 1, false, s, i, ev)


func _damage(s: int, i: int, amount: int, pierce: bool, by_side: int, by_i: int, ev: Array) -> void:
	var f := fighter(s, i)
	if not f["alive"]:
		return
	var side: Dictionary = sides[s]
	var army := int(f["army"])
	# Warlord rules apply when the player strikes the boss's army.
	if s == ENEMY and by_side == PLAYER and by_i >= 0:
		if boss == "reflect" and not reflected_this_round:
			reflected_this_round = true
			ev.append({"e": "boss", "rule": "reflect"})
			_damage(PLAYER, by_i, amount, true, ENEMY, -1, ev)
			return
		if boss == "thorns":
			ev.append({"e": "boss", "rule": "thorns"})
			_damage(PLAYER, by_i, 1, true, ENEMY, -1, ev)
	if s == PLAYER and int(side["armor"].get(army, 0)) > 0:
		side["armor"][army] = int(side["armor"][army]) - 1
		ev.append({"e": "armor", "side": s, "i": i})
		return
	var blocked := 0
	if not pierce and int(side["block"]) > 0:
		blocked = mini(int(side["block"]), amount)
		side["block"] = int(side["block"]) - blocked
		amount -= blocked
	f["hp"] = maxi(0, int(f["hp"]) - amount)
	ev.append({"e": "dmg", "side": s, "i": i, "n": amount, "blocked": blocked})
	if int(f["hp"]) <= 0:
		if s == PLAYER and opts.get("infirmary", false) and not infirmary_used:
			infirmary_used = true
			saved_uid = int(f["uid"])
			f["hp"] = 1
			ev.append({"e": "saved", "side": s, "i": i})
			return
		f["alive"] = false
		if by_i >= 0 and by_side >= 0:
			fighter(by_side, by_i)["kills"] += 1
		ev.append({"e": "death", "side": s, "i": i})


func _heal(s: int, i: int, amount: int, ev: Array) -> void:
	var f := fighter(s, i)
	var n := mini(amount, int(f["max"]) - int(f["hp"]))
	if n <= 0:
		return
	f["hp"] = int(f["hp"]) + n
	ev.append({"e": "heal", "side": s, "i": i, "n": n})


func _most_wounded(s: int) -> int:
	var best := -1
	var gap := 0
	for i in alive(s):
		var f := fighter(s, i)
		var g := int(f["max"]) - int(f["hp"])
		if g > gap:
			gap = g
			best = i
	return best


func _random_alive(s: int) -> int:
	var a := alive(s)
	return -1 if a.is_empty() else a[rng.randi() % a.size()]


func _check_wipe(ev: Array) -> bool:
	if result != "":
		return true
	if alive(ENEMY).is_empty():
		result = "win"
	elif alive(PLAYER).is_empty():
		result = "loss"
	else:
		return false
	ev.append({"e": "result", "r": result})
	return true


func loss_share(s: int) -> float:
	var base := float(start_hp[s])
	var share := 1.0 - float(_total_hp(s)) / base if base > 0.0 else 1.0
	if not is_led(s):
		share += LEADERLESS_ROUT_PENALTY
	if sides[s].get("cowardly", false):
		share += 0.15
	return share


func _rout_check(ev: Array) -> void:
	result = "rout_enemy" if loss_share(ENEMY) >= loss_share(PLAYER) else "rout_player"
	ev.append({"e": "result", "r": result})


## Retreat: one random surviving card is lost covering the escape (cowardly armies slip away free).
func retreat() -> Array:
	var ev: Array = []
	if is_over():
		return ev
	if not sides[PLAYER].get("cowardly", false) and not opts.get("cowardly", false):
		var t := _random_alive(PLAYER)
		if t >= 0:
			var f := fighter(PLAYER, t)
			f["alive"] = false
			f["hp"] = 0
			ev.append({"e": "death", "side": PLAYER, "i": t})
	else:
		ev.append({"e": "slip"})
	result = "retreat" if not alive(PLAYER).is_empty() else "loss"
	ev.append({"e": "result", "r": result})
	return ev


func player_won() -> bool:
	return result == "win" or result == "rout_enemy"


## A big win (you lost under 35% of your strength) lets you take a prisoner or ransom one.
func capturable() -> Array:
	if not player_won():
		return []
	var share := 1.0 - float(_total_hp(PLAYER)) / maxf(1.0, float(start_hp[PLAYER]))
	if share >= 0.35:
		return []
	var pool: Array = []
	for f in sides[ENEMY]["f"]:
		var c: Dictionary = f["src"].duplicate()
		c["lead"] = false
		c.erase("acting")
		pool.append(c)
	var out: Array = []
	var r := RandomNumberGenerator.new()
	r.seed = rng.seed + 17
	while out.size() < 3 and not pool.is_empty():
		out.append(pool.pop_at(r.randi() % pool.size()))
	return out


## Outcome for the save: which player cards died, which survived (for veterancy), armour left.
func outcome() -> Dictionary:
	var dead: Array = []
	var survivors: Array = []
	for f in sides[PLAYER]["f"]:
		if f["alive"]:
			survivors.append({"uid": f["uid"], "army": f["army"], "kills": f["kills"]})
		else:
			dead.append({"uid": f["uid"], "army": f["army"], "n": f["n"], "t": f["t"], "lead": f["lead"]})
	var enemy_dead := 0
	for f in sides[ENEMY]["f"]:
		if not f["alive"]:
			enemy_dead += 1
	return {"won": player_won(), "result": result, "dead": dead, "survivors": survivors,
		"armor": sides[PLAYER]["armor"], "enemy_dead": enemy_dead, "capturable": capturable(),
		"saved": saved_uid, "combos": combos_fired, "boss": boss}


# ------------------------------------------------------------------ auto-play and preview
## A sensible automatic choice: aim at the enemy about to act, play the strongest cards.
static func greedy_plays(br: BattleRules) -> Array:
	var plays: Array = []
	var target := -1
	for it in br.intents:
		if not br.cancelled.has(int(it["i"])):
			target = int(it["i"])
			break
	var ranked := br.hand.duplicate()
	ranked.sort_custom(func(x, y): return int(br.fighter(0, x)["atk"]) > int(br.fighter(0, y)["atk"]))
	for i in ranked.slice(0, br.plays_allowed()):
		plays.append({"i": i, "target": target})
	return plays


static func autoplay(br: BattleRules) -> void:
	while not br.is_over():
		br.start_round()
		if br.is_over():
			break
		if br.has_leader(PLAYER) and br.round_no == 1:
			br.use_command(-1)
		if not br.is_over():
			br.resolve(greedy_plays(br))


## Simulates the fight a number of times. Returns {win, label, targets: {uid: hits}, deaths}.
static func threat(db_: DataDB, armies: Array, enemy: Dictionary, opts_: Dictionary, sims: int = 24) -> Dictionary:
	var wins := 0
	var deaths := 0.0
	var hits := {}
	for k in sims:
		var br := BattleRules.new()
		br.setup(db_, armies.duplicate(true), enemy.duplicate(true), 1000 + k * 7919, opts_)
		while not br.is_over():
			for ev in br.start_round():
				_count_hit(br, ev, hits)
			if br.is_over():
				break
			if br.has_leader(PLAYER) and br.round_no == 1:
				br.use_command(-1)
			for ev in br.resolve(greedy_plays(br)):
				_count_hit(br, ev, hits)
		if br.player_won():
			wins += 1
		deaths += br.outcome()["dead"].size()
	var w := float(wins) / sims
	var label := "Deadly"
	if w >= 0.8:
		label = "Easy"
	elif w >= 0.45:
		label = "Even"
	return {"win": w, "label": label, "targets": hits, "deaths": deaths / sims}


static func _count_hit(br: BattleRules, ev: Dictionary, hits: Dictionary) -> void:
	if ev.get("e", "") == "dmg" and ev["side"] == PLAYER and int(ev["n"]) > 0:
		var uid := int(br.fighter(PLAYER, ev["i"])["uid"])
		hits[uid] = int(hits.get(uid, 0)) + 1
