class_name BattleRules
extends RefCounted
## Deterministic quick card battle. No nodes, no visuals: the battle view replays the event list.
##
## Each round: you draw 3 cards from your surviving fighters and play 1 (2 with a living leader).
## The enemy's intent is shown first. Then every card that wasn't played skirmishes for 1 damage.
## After 3 rounds the side that lost the larger share of its strength routs.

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


static func card_stats(db_: DataDB, card: Dictionary) -> Dictionary:
	var t := db_.type_def(card["t"])
	var hp := int(t.get("hp", 1))
	var atk := int(t.get("atk", 1))
	var sc := int(card.get("sc", 0))
	if sc >= 1: hp += 2
	if sc >= 2: atk += 1
	if sc >= 3: hp += 2
	return {"hp": hp, "atk": atk}


func setup(db_: DataDB, player_armies: Array, enemy_army: Dictionary, seed_value: int, night_bonus: int = 0) -> void:
	db = db_
	rng.seed = seed_value
	sides[PLAYER] = _make_side(player_armies, 0)
	sides[ENEMY] = _make_side([enemy_army], night_bonus)
	start_hp = [_total_hp(PLAYER), _total_hp(ENEMY)]


func _make_side(armies: Array, bonus: int) -> Dictionary:
	var fighters: Array = []
	var armor := {}
	for a in armies:
		armor[int(a.get("id", 0))] = int(a.get("armor", 0))
		for c in a.get("cards", []):
			var st := card_stats(db, c)
			var t := db.type_def(c["t"])
			fighters.append({"uid": c["uid"], "t": c["t"], "n": c.get("n", t.get("name", "")), "holo": c.get("holo", false),
				"army": int(a.get("id", 0)), "hp": st["hp"], "max": st["hp"], "atk": st["atk"] + bonus,
				"ab": t.get("ability", "strike"), "lead": t.get("leader", ""), "alive": true, "kills": 0})
	return {"f": fighters, "block": 0, "rally": 0, "cmd_used": false, "armor": armor}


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
		if f["alive"] and f["holo"]:
			return i
	return -1


func has_leader(s: int) -> bool:
	return leader_index(s) >= 0


func plays_allowed() -> int:
	return 2 if has_leader(PLAYER) else 1


func fighter(s: int, i: int) -> Dictionary:
	return sides[s]["f"][i]


func is_over() -> bool:
	return result != ""


func start_round() -> void:
	round_no += 1
	sides[PLAYER]["block"] = 0
	sides[ENEMY]["block"] = 0
	cancelled = {}
	var pool := alive(PLAYER)
	hand = []
	while hand.size() < HAND_SIZE and not pool.is_empty():
		hand.append(pool.pop_at(rng.randi() % pool.size()))
	intents = []
	var epool := alive(ENEMY)
	var n_int := 2 if has_leader(ENEMY) else 1
	var targets := alive(PLAYER)
	while intents.size() < n_int and not epool.is_empty() and not targets.is_empty():
		var i: int = epool.pop_at(rng.randi() % epool.size())
		intents.append({"i": i, "target": targets[rng.randi() % targets.size()]})


## Use the player's leader command (once per battle). Resolves immediately.
func use_command(target: int) -> Array:
	var ev: Array = []
	var li := leader_index(PLAYER)
	if li < 0 or sides[PLAYER]["cmd_used"] or is_over():
		return ev
	sides[PLAYER]["cmd_used"] = true
	var ab: String = fighter(PLAYER, li)["lead"]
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
		var eab: String = fighter(ENEMY, eli)["lead"]
		ev.append({"e": "command", "side": ENEMY, "i": eli, "ab": eab})
		_command(ENEMY, eab, _random_alive(PLAYER), ev)
	var allowed := plays_allowed()
	for p in plays.slice(0, allowed):
		var i := int(p["i"])
		if not hand.has(i) or played.has(i) or not fighter(PLAYER, i)["alive"]:
			continue
		played[i] = true
		_act(PLAYER, i, int(p.get("target", -1)), ev)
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
		_act(ENEMY, i, int(it["target"]), ev)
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


func _act(s: int, i: int, target: int, ev: Array) -> void:
	var f := fighter(s, i)
	var o := 1 - s
	ev.append({"e": "play", "side": s, "i": i, "ab": f["ab"]})
	if not has_leader(s) and rng.randf() < FIZZLE:
		ev.append({"e": "fizzle", "side": s, "i": i})
		return
	var atk := int(f["atk"]) + int(sides[s]["rally"])
	if target < 0 or target >= sides[o]["f"].size() or not fighter(o, target)["alive"]:
		target = _random_alive(o)
	match f["ab"]:
		"guard":
			sides[s]["block"] += atk * 2
			ev.append({"e": "block", "side": s, "n": atk * 2})
		"volley":
			for k in 2:
				var t := _random_alive(o)
				if t >= 0:
					_damage(o, t, atk, false, s, i, ev)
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
		_damage(o, t, 1, false, s, i, ev)


func _damage(s: int, i: int, amount: int, pierce: bool, by_side: int, by_i: int, ev: Array) -> void:
	var f := fighter(s, i)
	if not f["alive"]:
		return
	var side: Dictionary = sides[s]
	var army := int(f["army"])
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
		f["alive"] = false
		if by_i >= 0:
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
	if not has_leader(s):
		share += LEADERLESS_ROUT_PENALTY
	return share


func _rout_check(ev: Array) -> void:
	result = "rout_enemy" if loss_share(ENEMY) >= loss_share(PLAYER) else "rout_player"
	ev.append({"e": "result", "r": result})


## Retreat: one random surviving card is lost covering the escape.
func retreat() -> Array:
	var ev: Array = []
	if is_over():
		return ev
	var t := _random_alive(PLAYER)
	if t >= 0:
		var f := fighter(PLAYER, t)
		f["alive"] = false
		f["hp"] = 0
		ev.append({"e": "death", "side": PLAYER, "i": t})
	result = "retreat" if not alive(PLAYER).is_empty() else "loss"
	ev.append({"e": "result", "r": result})
	return ev


func player_won() -> bool:
	return result == "win" or result == "rout_enemy"


## Outcome for the save: which player cards died, which survived (for veterancy), armour left.
func outcome() -> Dictionary:
	var dead: Array = []
	var survivors: Array = []
	for f in sides[PLAYER]["f"]:
		if f["alive"]:
			survivors.append({"uid": f["uid"], "army": f["army"], "kills": f["kills"]})
		else:
			dead.append({"uid": f["uid"], "army": f["army"], "n": f["n"], "t": f["t"]})
	var enemy_dead := 0
	for f in sides[ENEMY]["f"]:
		if not f["alive"]:
			enemy_dead += 1
	return {"won": player_won(), "result": result, "dead": dead, "survivors": survivors,
		"armor": sides[PLAYER]["armor"], "enemy_dead": enemy_dead}
