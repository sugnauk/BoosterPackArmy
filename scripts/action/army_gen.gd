class_name ArmyGen
extends RefCounted
## Seeded booster-pack armies. A pack is 5-9 cards: one faction card, unit cards, maybe a trait, relic or
## gear card, and the leader card last. Every card rolls its own rarity and (rarely) a finish.
## The army is immutable once opened: build() derives its squads and modifiers from the cards.


## opts: {level, luck, finish_bonus, recruiters, prestige_perks: Dictionary}
static func generate(db: DataDB, seed_: int, tier: String, opts: Dictionary = {}) -> Dictionary:
	var A: Dictionary = db.act
	var T: Dictionary = A["pack_tiers"][tier]
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	var n: int = rng.randi_range(int(T["cards"][0]), int(T["cards"][1]))
	var luck := int(opts.get("luck", 0))
	var fin_mult: float = float(T["finish"]) * (1.0 + float(opts.get("finish_bonus", 0.0)))
	var frar := _roll_rarity(rng, T["odds"], luck, A)
	var fid := _pick_faction(db, rng, frar, opts)
	frar = str(db.factions_a[fid]["rarity"])
	var F: Dictionary = db.factions_a[fid]
	var cards: Array = []
	cards.append({"k": "faction", "f": fid, "r": frar, "fin": _roll_finish(rng, A, fin_mult)})
	var used := {}
	var units: Array = F["units"]
	for i in n - 2:
		var c := {}
		var roll := rng.randf()
		if i >= 2 and roll < 0.14:
			c = _extra(rng, "trait", A["traits"], used)
		elif i >= 2 and roll < 0.24:
			c = _extra(rng, "gear", A["gear"], used)
		elif i >= 2 and roll < 0.33:
			c = _extra(rng, "relic", A["relics"], used)
		if c.is_empty():
			var u: Dictionary = units[0] if i == 0 else _weighted(rng, units)
			var r := _roll_rarity(rng, T["odds"], luck, A)
			var lo: int = int(u["count"][0])
			var hi: int = int(u["count"][1])
			var base := float(rng.randi_range(lo, hi))
			var mult := (1.0 + float(A["rarities"][r]["count"])) * (1.0 + 0.06 * float(opts.get("recruiters", 0)))
			c = {"k": "unit", "cls": u["cls"], "name": u["name"], "n": maxi(1, int(round(base * mult)))}
			c["r"] = r
		else:
			c["r"] = _roll_rarity(rng, T["odds"], luck, A)
		c["fin"] = _roll_finish(rng, A, fin_mult)
		cards.append(c)
	var lids: Array = A["leaders"].keys()
	lids.sort()
	cards.append({"k": "leader", "id": lids[rng.randi() % lids.size()], "r": _roll_rarity(rng, T["odds"], luck + 1, A),
		"fin": _roll_finish(rng, A, fin_mult * 1.5)})
	# pity: the guaranteed Epic upgrades the first unit card
	if opts.get("pity", false):
		for c in cards:
			if c["k"] == "unit":
				if A["rarity_order"].find(c["r"]) < 3:
					c["r"] = "epic"
				break
	var army := {"seed": seed_, "tier": tier, "faction": fid, "cards": cards, "name": F["name"]}
	# a god pack: every card has a finish (rolled on its own stream, so ordinary packs are unchanged)
	var grng := RandomNumberGenerator.new()
	grng.seed = seed_ * 31 + 7
	if grng.randf() < float(A.get("collection", {}).get("god_pack", 0.0)) * (1.0 + float(opts.get("finish_bonus", 0.0))):
		var fo: Array = A["finish_order"]
		for c in cards:
			c["fin"] = fo[grng.randi() % fo.size()]
		army["god"] = true
	army["power"] = power(db, army)
	return army


static func _extra(rng: RandomNumberGenerator, kind: String, table: Dictionary, used: Dictionary) -> Dictionary:
	var ids: Array = table.keys()
	ids.sort()
	var id: String = ids[rng.randi() % ids.size()]
	if used.has(kind + id):
		return {}
	used[kind + id] = true
	return {"k": kind, "id": id}


static func _weighted(rng: RandomNumberGenerator, units: Array) -> Dictionary:
	var tot := 0.0
	for u in units:
		tot += float(u["weight"])
	var x := rng.randf() * tot
	for u in units:
		x -= float(u["weight"])
		if x <= 0.0:
			return u
	return units[-1]


static func rarity_weights(odds: Array, luck: int) -> Array:
	var w: Array = []
	for i in odds.size():
		w.append(float(odds[i]) * pow(1.0 + 0.15 * luck, i))
	return w


static func _roll_rarity(rng: RandomNumberGenerator, odds: Array, luck: int, A: Dictionary) -> String:
	var w := rarity_weights(odds, luck)
	var tot := 0.0
	for x in w:
		tot += x
	var r := rng.randf() * tot
	var order: Array = A["rarity_order"]
	for i in w.size():
		r -= w[i]
		if r <= 0.0 and w[i] > 0.0:
			return order[i]
	return order[0]


static func _roll_finish(rng: RandomNumberGenerator, A: Dictionary, mult: float) -> String:
	var x := rng.randf()
	var order: Array = A["finish_order"].duplicate()
	order.reverse()  # rarest first
	for f in order:
		x -= float(A["finishes"][f]["odds"]) * mult
		if x <= 0.0:
			return f
	return ""


static func faction_allowed(db: DataDB, fid: String, opts: Dictionary) -> bool:
	var F: Dictionary = db.factions_a[fid]
	if int(F.get("unlock_level", 0)) > int(opts.get("level", 1)):
		return false
	if F.get("prestige", false) and not (opts.get("perks", {}) as Dictionary).has(fid):
		return false
	return true


static func _pick_faction(db: DataDB, rng: RandomNumberGenerator, rar: String, opts: Dictionary) -> String:
	var order: Array = db.act["rarity_order"]
	var ri := order.find(rar)
	while ri >= 0:
		var pool: Array = []
		for fid in db.factions_a:
			if db.factions_a[fid]["rarity"] == order[ri] and faction_allowed(db, fid, opts):
				pool.append(fid)
		if not pool.is_empty():
			pool.sort()
			# the current set is weighted up in boosters (older sets still appear)
			var cur := int(db.act.get("collection", {}).get("current_set", 1))
			var sw := float(db.act.get("collection", {}).get("set_weight", 1.0))
			var tot := 0.0
			for fid in pool:
				tot += sw if int(db.factions_a[fid].get("set", 1)) == cur else 1.0
			var x := rng.randf() * tot
			for fid in pool:
				x -= sw if int(db.factions_a[fid].get("set", 1)) == cur else 1.0
				if x <= 0.0:
					return fid
			return pool[-1]
		ri -= 1
	return "militia"


## Visible strength estimate: soldiers x quality. It knowingly ignores synergies and doctrine.
static func power(db: DataDB, army: Dictionary) -> int:
	var p := 0.0
	for c in army["cards"]:
		var q: float = float(db.act["rarities"][c["r"]]["q"])
		if c["k"] == "unit":
			var u: Dictionary = db.units_a[c["cls"]]
			p += float(c["n"]) * sqrt(float(u["hp"]) * float(u["dmg"]) / float(u["cd"])) * q
		elif c["k"] != "faction":
			p += 25.0 * q
	return int(round(p))


static func soldier_count(army: Dictionary) -> int:
	var n := 0
	for c in army["cards"]:
		if c["k"] == "unit":
			n += int(c["n"])
	return n


static func best_rarity(db: DataDB, army: Dictionary) -> String:
	var best := 0
	for c in army["cards"]:
		best = maxi(best, db.arar_index(c["r"]))
	return db.act["rarity_order"][best]


static func card_title(db: DataDB, c: Dictionary) -> String:
	match str(c["k"]):
		"faction":
			return db.factions_a[c["f"]]["name"]
		"unit":
			return "%d %s" % [int(c["n"]), c["name"]]
		"trait":
			return db.act["traits"][c["id"]]["name"]
		"gear":
			return db.act["gear"][c["id"]]["name"]
		"relic":
			return db.act["relics"][c["id"]]["name"]
		"leader":
			return db.act["leaders"][c["id"]]["name"]
	return "?"


static func card_desc(db: DataDB, c: Dictionary, fid: String) -> String:
	match str(c["k"]):
		"faction":
			return db.factions_a[c["f"]]["signature"]
		"unit":
			var u: Dictionary = db.units_a[c["cls"]]
			return u["name"]
		"trait":
			return db.act["traits"][c["id"]]["desc"]
		"gear":
			return db.act["gear"][c["id"]]["desc"]
		"relic":
			return db.act["relics"][c["id"]]["desc"]
		"leader":
			return db.act["leaders"][c["id"]]["desc"]
	return ""


static func _finish_stats(db: DataDB, fin: String) -> Dictionary:
	if fin == "":
		return {}
	return db.act["finishes"][fin]


## Turns the cards into fighting squads plus army-wide modifiers. extra: equipment banner / field buffs.
static func build(db: DataDB, army: Dictionary, extra: Dictionary = {}) -> Dictionary:
	var A: Dictionary = db.act
	var fid: String = army["faction"]
	var F: Dictionary = db.factions_a[fid]
	var doc: Dictionary = F["doctrine"]
	var mods := {"dmg": 0.0, "hp": 0.0, "armor": 0.0, "speed": 0.0, "lifesteal": 0.0, "cmd_cd": 0.0, "ab_cd": 0.0,
		"range": 0.0, "big": 0.0, "gold": 0.0, "hold_dr": 0.0, "regen": 0.0, "rise": 0.0, "atk_speed": 0.0,
		"rally_heal": 0.0, "gen_hp": 0.0, "aura": 0.0}
	var gear: Array = []
	var classes := {}
	var trait_ids: Array = []
	for c in army["cards"]:
		var q: float = float(A["rarities"][c["r"]]["q"]) - 1.0
		var src := {}
		match str(c["k"]):
			"trait":
				src = A["traits"][c["id"]]
				trait_ids.append(c["id"])
			"relic":
				src = A["relics"][c["id"]]
			"leader":
				src = A["leaders"][c["id"]]
			"gear":
				gear.append(c)
			"unit":
				classes[c["cls"]] = true
			"faction":
				var fs := _finish_stats(db, c["fin"])
				mods["dmg"] += float(fs.get("stat", 0.0)) * 0.5
				mods["hp"] += float(fs.get("stat", 0.0)) * 0.5
				mods["gold"] += float(fs.get("gold", 0.0))
		if not src.is_empty():
			var amp := 1.0 + q + float(_finish_stats(db, c["fin"]).get("stat", 0.0))
			for k in mods:
				if src.has(k):
					mods[k] += float(src[k]) * amp
		if c["k"] != "unit" and c["k"] != "faction":
			mods["gold"] += float(_finish_stats(db, c["fin"]).get("gold", 0.0))
	var syn: Array = []
	for s in A["synergies"]:
		var ok := true
		if s.has("needs"):
			for need in s["needs"]:
				if not classes.has(need):
					ok = false
		if s.has("trait_match"):
			ok = s["trait_match"].has(fid) and trait_ids.has(s["trait_match"][fid])
		if ok:
			syn.append(s["id"])
			for k in ["dmg", "hp", "armor", "speed"]:
				mods[k] += float(s.get(k, 0.0))
	for k in extra:
		if mods.has(k):
			mods[k] += float(extra[k])
	var elite := float(doc.get("elite", 1.0))
	var fast := float(doc.get("fast", 1.0))
	var squads: Array = []
	for c in army["cards"]:
		if c["k"] != "unit":
			continue
		var U: Dictionary = db.units_a[c["cls"]]
		var q: float = float(A["rarities"][c["r"]]["q"])
		var fs := _finish_stats(db, c["fin"])
		var st: float = float(fs.get("stat", 0.0))
		var dmg_m: float = q * (1.0 + float(mods["dmg"]) + st + float(fs.get("dmg", 0.0))) * elite
		var hp_m: float = q * (1.0 + float(mods["hp"]) + st + float(fs.get("hp", 0.0))) * elite
		var armor: float = float(U["armor"]) + float(mods["armor"])
		var rng_m := 1.0
		var heal_m := 1.0
		for g in gear:
			var G: Dictionary = A["gear"][g["id"]]
			if (G["cls"] as Array).has(c["cls"]):
				var gq: float = float(A["rarities"][g["r"]]["q"])
				dmg_m *= 1.0 + float(G.get("dmg", 0.0)) * gq
				hp_m *= 1.0 + float(G.get("hp", 0.0)) * gq
				armor += float(G.get("armor", 0.0)) * gq
				rng_m += float(G.get("range", 0.0)) * gq
				heal_m += float(G.get("heal", 0.0)) * gq
		if U["role"] == "ranged":
			rng_m += float(mods["range"])
		squads.append({
			"cls": c["cls"], "name": c["name"], "n": int(c["n"]), "fin": c["fin"], "r": c["r"],
			"hp": float(U["hp"]) * hp_m, "dmg": float(U["dmg"]) * dmg_m, "armor": clampf(armor, 0.0, 0.85),
			"speed": float(U["speed"]) * (1.0 + float(mods["speed"])) * fast, "cd": float(U["cd"]),
			"range": float(U["range"]) * rng_m, "role": U["role"], "proj": U.get("proj", ""), "aoe": float(U.get("aoe", 0.0)),
			"heal": float(U.get("heal", 0.0)) * heal_m * q, "size": int(U.get("size", 16)),
			"regen": float(fs.get("regen", 0.0)), "aura": float(fs.get("aura", 0.0)),
			"mounted": U.get("mounted", false) or U["role"] == "cavalry", "trample": U.get("trample", false),
			"anti_charge": float(U.get("anti_charge", 1.0)),
		})
	return {"squads": squads, "mods": mods, "doctrine": doc, "ability": F["ability"], "faction": fid, "synergies": syn}
