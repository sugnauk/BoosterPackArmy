class_name Progress
extends RefCounted
## Account progression for the action roguelite, stored in profile["bpa"]: Gold, Salvage, Renown, XP and level,
## the general's stash and loadout (found loot is only usable from the next expedition), upgrades, the journal,
## records, the Hall of Fame and prestige. All functions are static and pure over the dictionary.

const SLOTS := ["weapon", "armor", "banner", "relic1", "relic2"]
const DROP_ODDS := {
	"chest": [50, 30, 14, 5, 1, 0, 0], "ruins": [15, 35, 30, 14, 5, 1, 0], "boss": [0, 0, 15, 40, 33, 10, 2],
	"shop": [40, 32, 18, 8, 2, 0, 0]}
const PRICES := {"common": 60, "uncommon": 120, "rare": 260, "epic": 520, "legendary": 1100, "mythic": 2400, "secret": 5000}


static func fresh() -> Dictionary:
	var b := {"gold": 0, "salvage": 0, "renown": 0, "xp": 0, "level": 1, "runs": 0, "prestige": 0, "perks": {}, "upgrades": {},
		"stash": [], "loadout": {}, "uid_next": 1, "sealed": [], "run": null, "shop": {}, "region": "greenmarch",
		"journal": {"factions": {}, "units": {}, "finishes": {}, "rarities": {}, "equipment": {}, "monsters": {}, "bosses": {},
			"synergies": {}, "legacy": {}},
		"records": {"extractions": 0, "deaths": 0, "best_time": 0, "most_kills": 0, "bosses": 0, "boosters": 0, "legacy": {}},
		"hall": [], "migrated": false, "tutorial": 0}
	_starter_gear(b)
	return b


static func _starter_gear(b: Dictionary) -> void:
	var w := new_item(b, "arming_sword", "common", 0)
	var a := new_item(b, "gambeson", "common", 0)
	b["loadout"] = {"weapon": w, "armor": a}


## Called on every load: fills missing fields, converts an old (village-era) profile once, and treats an
## expedition that was interrupted (tab closed) as lost.
static func ensure(p: Dictionary, db: DataDB) -> String:
	var note := ""
	if not p.has("bpa") or not (p["bpa"] is Dictionary):
		p["bpa"] = fresh()
	var b: Dictionary = p["bpa"]
	var f := fresh()
	for k in f:
		if not b.has(k):
			b[k] = f[k]
	for k in f["journal"]:
		if not b["journal"].has(k):
			b["journal"][k] = {}
	for k in ["gold", "salvage", "renown", "xp", "level", "runs", "prestige", "uid_next", "tutorial"]:
		b[k] = int(b[k])
	for it in b["stash"]:
		it["uid"] = int(it["uid"])
		it["avail"] = int(it["avail"])
	for s in b["loadout"]:
		b["loadout"][s] = int(b["loadout"][s])
	if not b["migrated"]:
		b["migrated"] = true
		var silver := int(float(p.get("silver", 0.0)))
		var col: Dictionary = p.get("collection", {})
		if silver > 0 or not col.is_empty():
			b["gold"] = int(b["gold"]) + silver
			var leg := {}
			for tid in col:
				leg[tid] = int(col[tid].get("c", 0))
			b["journal"]["legacy"] = leg
			b["records"]["legacy"] = p.get("stats", {}).duplicate()
			note = "Welcome home. Your old armies have settled in the village (their special cards are heroes now), and the old collection book is in the Journal."
			if silver > 0:
				note += " Its %d Silver became %d Gold." % [silver, silver]
	HomeRules.ensure(p, db, Time.get_unix_time_from_system())
	if b["run"] is Dictionary:
		var r: Dictionary = b["run"]
		HomeRules.settle(db, b, r["army"], [], false, r.get("region", "greenmarch"), int(b["runs"]))
		b["village"]["arrivals"] = []
		b["run"] = null
		b["records"]["deaths"] = int(b["records"]["deaths"]) + 1
		b["runs"] = int(b["runs"]) + 1
		note = "Your last expedition was interrupted and its army is lost."
	return note


# ------------------------------------------------------------------ levels and unlocks
static func level_for(db: DataDB, xp: int) -> int:
	var table: Array = db.act["progression"]["xp_per_level"]
	var lv := 1
	for i in table.size():
		if xp >= int(table[i]):
			lv = i + 1
	return lv


static func xp_bounds(db: DataDB, lv: int) -> Vector2i:
	var table: Array = db.act["progression"]["xp_per_level"]
	var lo: int = int(table[mini(lv - 1, table.size() - 1)])
	var hi: int = int(table[mini(lv, table.size() - 1)]) if lv < table.size() else lo + 4000
	return Vector2i(lo, hi)


static func add_xp(b: Dictionary, db: DataDB, n: int) -> int:
	var before := int(b["level"])
	b["xp"] = int(b["xp"]) + n
	b["level"] = level_for(db, int(b["xp"]))
	return int(b["level"]) - before


static func upg(b: Dictionary, id: String) -> int:
	return int(b["upgrades"].get(id, 0))


static func perk(b: Dictionary, id: String) -> int:
	return int(b["perks"].get(id, 0))


static func gen_opts(b: Dictionary) -> Dictionary:
	return {"level": int(b["level"]), "luck": upg(b, "luck") + perk(b, "fortune"),
		"finish_bonus": 0.15 * upg(b, "finish_hunter") + 0.2 * perk(b, "gilded"),
		"recruiters": upg(b, "recruiters"), "perks": b["perks"]}


static func tier_unlocked(db: DataDB, b: Dictionary, tier: String) -> bool:
	var T: Dictionary = db.act["pack_tiers"][tier]
	if int(T.get("prestige", 0)) > int(b["prestige"]):
		return false
	return int(T["level"]) <= int(b["level"])


static func region_unlocked(db: DataDB, b: Dictionary, rid: String) -> bool:
	return int(db.act["regions"][rid]["level"]) <= int(b["level"])


static func slot_unlocked(db: DataDB, b: Dictionary, slot: String) -> bool:
	return int(db.act["slots"].get(slot, 1)) <= int(b["level"])


static func can_afford(b: Dictionary, cur: String, cost: int) -> bool:
	return int(b[cur]) >= cost


static func spend(b: Dictionary, cur: String, cost: int) -> bool:
	if int(b[cur]) < cost:
		return false
	b[cur] = int(b[cur]) - cost
	return true


# ------------------------------------------------------------------ boosters
static func booster_count(b: Dictionary) -> int:
	return 2 + upg(b, "extra_choice")


## Pays for a set of boosters and returns their seeds (plus any sealed field boosters chosen).
static func buy_boosters(db: DataDB, b: Dictionary, tier: String, seed_: int, sealed_idx: Array = []) -> Array:
	var T: Dictionary = db.act["pack_tiers"][tier]
	if not tier_unlocked(db, b, tier) or not spend(b, T["cur"], int(T["cost"])):
		return []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	var out: Array = []
	for k in booster_count(b):
		out.append({"seed": rng.randi(), "tier": tier})
	var keep: Array = []
	for i in b["sealed"].size():
		if sealed_idx.has(i):
			out.append({"seed": int(b["sealed"][i]["seed"]), "tier": "sealed"})
		else:
			keep.append(b["sealed"][i])
	b["sealed"] = keep
	b["records"]["boosters"] = int(b["records"]["boosters"]) + out.size()
	return out


static func open_all(db: DataDB, b: Dictionary, packs: Array) -> Array:
	var out: Array = []
	for pk in packs:
		var a := ArmyGen.generate(db, int(pk["seed"]), pk["tier"], gen_opts(b))
		record_army(b, a)
		out.append(a)
	return out


static func reroll(db: DataDB, b: Dictionary, army: Dictionary) -> Dictionary:
	var cost: int = int(db.act["progression"]["salvage_shop"]["reroll"]["cost"])
	if not spend(b, "salvage", cost):
		return {}
	var a := ArmyGen.generate(db, int(army["seed"]) * 31 + 7, army["tier"], gen_opts(b))
	record_army(b, a)
	return a


static func salvage_value(db: DataDB, b: Dictionary, army: Dictionary) -> int:
	var s := 0
	for c in army["cards"]:
		s += int(db.act["rarities"][c["r"]]["salvage"])
		if c["fin"] != "":
			s += 3
	return int(round(s * (1.0 + 0.25 * upg(b, "salvager"))))


static func record_army(b: Dictionary, army: Dictionary) -> void:
	var J: Dictionary = b["journal"]
	J["factions"][army["faction"]] = int(J["factions"].get(army["faction"], 0)) + 1
	for c in army["cards"]:
		J["rarities"][c["r"]] = int(J["rarities"].get(c["r"], 0)) + 1
		if c["fin"] != "":
			J["finishes"][c["fin"]] = int(J["finishes"].get(c["fin"], 0)) + 1
		if c["k"] == "unit":
			var key: String = army["faction"] + ":" + c["cls"]
			J["units"][key] = int(J["units"].get(key, 0)) + 1


## Picks one army; the others are discarded for Salvage. Starts the run (the army is consumed either way).
static func choose(db: DataDB, b: Dictionary, armies: Array, idx: int, region: String, seed_: int) -> int:
	var gain := 0
	for i in armies.size():
		if i != idx:
			gain += salvage_value(db, b, armies[i])
	b["salvage"] = int(b["salvage"]) + gain
	var built := ArmyGen.build(db, armies[idx])
	for s in built["synergies"]:
		b["journal"]["synergies"][s] = int(b["journal"]["synergies"].get(s, 0)) + 1
	b["run"] = {"army": armies[idx], "region": region, "seed": seed_, "n": int(b["runs"])}
	b["region"] = region
	return gain


# ------------------------------------------------------------------ equipment
static func new_item(b: Dictionary, id: String, r: String, avail: int) -> int:
	var uid := int(b["uid_next"])
	b["uid_next"] = uid + 1
	b["stash"].append({"uid": uid, "id": id, "r": r, "avail": avail})
	return uid


static func find_item(b: Dictionary, uid: int) -> Dictionary:
	for it in b["stash"]:
		if int(it["uid"]) == uid:
			return it
	return {}


static func usable(b: Dictionary, it: Dictionary) -> bool:
	return int(it["avail"]) <= int(b["runs"])


static func item_slot_ok(db: DataDB, it: Dictionary, slot: String) -> bool:
	var s: String = db.act["equipment"][it["id"]]["slot"]
	return s == slot or (s == "relic" and slot.begins_with("relic"))


static func equip(db: DataDB, b: Dictionary, slot: String, uid: int) -> String:
	var it := find_item(b, uid)
	if it.is_empty():
		return "No such item."
	if not item_slot_ok(db, it, slot):
		return "That doesn't go in that slot."
	if not slot_unlocked(db, b, slot):
		return "That slot unlocks at level %d." % int(db.act["slots"][slot])
	if not usable(b, it):
		return "Found this expedition: usable from the next one."
	for s in b["loadout"].keys():
		if int(b["loadout"][s]) == uid:
			b["loadout"].erase(s)
	b["loadout"][slot] = uid
	return ""


static func unequip(b: Dictionary, slot: String) -> void:
	b["loadout"].erase(slot)


static func loadout(b: Dictionary) -> Dictionary:
	var out := {}
	for s in b["loadout"]:
		var it := find_item(b, int(b["loadout"][s]))
		if not it.is_empty():
			out[s] = it
	return out


## Before deploying: anything not allowed yet comes off. Returns what was removed.
static func deploy_check(db: DataDB, b: Dictionary) -> Array:
	var removed: Array = []
	for s in b["loadout"].keys():
		var it := find_item(b, int(b["loadout"][s]))
		if it.is_empty() or not usable(b, it) or not slot_unlocked(db, b, s) or not item_slot_ok(db, it, s):
			removed.append(s)
			b["loadout"].erase(s)
	return removed


static func item_name(db: DataDB, it: Dictionary) -> String:
	return "%s %s" % [str(it["r"]).capitalize(), db.act["equipment"][it["id"]]["name"]]


static func dismantle(db: DataDB, b: Dictionary, uid: int) -> int:
	var it := find_item(b, uid)
	if it.is_empty():
		return 0
	for s in b["loadout"].keys():
		if int(b["loadout"][s]) == uid:
			b["loadout"].erase(s)
	b["stash"].erase(it)
	var gain := int(db.act["rarities"][it["r"]]["salvage"]) * 2
	b["salvage"] = int(b["salvage"]) + gain
	return gain


static func forge_cost(db: DataDB, it: Dictionary) -> int:
	var costs: Array = db.act["progression"]["salvage_shop"]["forge"]["cost"]
	var i := db.arar_index(it["r"])
	return int(costs[i]) if i < costs.size() else -1


static func forge(db: DataDB, b: Dictionary, uid: int) -> bool:
	var it := find_item(b, uid)
	if it.is_empty():
		return false
	var c := forge_cost(db, it)
	if c < 0 or not spend(b, "salvage", c):
		return false
	it["r"] = db.act["rarity_order"][db.arar_index(it["r"]) + 1]
	return true


static func roll_item(db: DataDB, rng: RandomNumberGenerator, source: String, luck: int = 0) -> Dictionary:
	var ids: Array = db.act["equipment"].keys()
	ids.sort()
	var id: String = ids[rng.randi() % ids.size()]
	var w := ArmyGen.rarity_weights(DROP_ODDS[source], luck)
	var tot := 0.0
	for x in w:
		tot += x
	var r := rng.randf() * tot
	var rar := "common"
	for i in w.size():
		r -= w[i]
		if r <= 0.0 and w[i] > 0.0:
			rar = db.act["rarity_order"][i]
			break
	return {"id": id, "r": rar}


static func shop_stock(db: DataDB, b: Dictionary) -> Array:
	var key := "%d:%d" % [int(b["runs"]), int(b["prestige"])]
	if b["shop"].get("key", "") != key:
		var rng := RandomNumberGenerator.new()
		rng.seed = hash(key) + 17
		var stock: Array = []
		for k in 4:
			var it := roll_item(db, rng, "shop", upg(b, "luck"))
			it["price"] = int(PRICES[it["r"]])
			stock.append(it)
		b["shop"] = {"key": key, "stock": stock}
	return b["shop"]["stock"]


static func buy_item(db: DataDB, b: Dictionary, idx: int) -> bool:
	var stock := shop_stock(db, b)
	if idx < 0 or idx >= stock.size() or b["stash"].size() >= int(db.act["progression"]["stash_size"]):
		return false
	var it: Dictionary = stock[idx]
	if not spend(b, "gold", int(it["price"])):
		return false
	new_item(b, it["id"], it["r"], int(b["runs"]))
	b["journal"]["equipment"][it["id"]] = int(b["journal"]["equipment"].get(it["id"], 0)) + 1
	stock.remove_at(idx)
	return true


static func upgrade_cost(db: DataDB, b: Dictionary, id: String) -> int:
	var U: Dictionary = db.act["progression"]["upgrades"][id]
	var lv := upg(b, id)
	return int(U["cost"][lv]) if lv < U["cost"].size() else -1


static func buy_upgrade(db: DataDB, b: Dictionary, id: String) -> bool:
	var c := upgrade_cost(db, b, id)
	if c < 0 or not spend(b, "gold", c):
		return false
	b["upgrades"][id] = upg(b, id) + 1
	return true


# ------------------------------------------------------------------ the end of an expedition
## result: {extracted, time, stats{kills, elites, bosses, lost, raised}, boss_ids, kills_by, loot{gold, salvage, items[], sealed[], renown}, army, region, started, survivors}
static func finish_run(db: DataDB, b: Dictionary, result: Dictionary) -> Dictionary:
	var extracted: bool = result["extracted"]
	var loot: Dictionary = result["loot"]
	var keep := 1.0 if extracted else float(db.act["progression"]["death_keep"]) + 0.1 * upg(b, "insurance")
	var gold := int(round(float(loot.get("gold", 0)) * keep))
	var salv := int(round(float(loot.get("salvage", 0)) * keep))
	b["gold"] = int(b["gold"]) + gold
	b["salvage"] = int(b["salvage"]) + salv
	var items: Array = []
	var sealed: Array = []
	var renown := 0
	var run_idx := int(b["runs"])
	if extracted:
		for it in loot.get("items", []):
			if b["stash"].size() < int(db.act["progression"]["stash_size"]):
				new_item(b, it["id"], it["r"], run_idx + 1)
				items.append(it)
			else:
				b["salvage"] = int(b["salvage"]) + int(db.act["rarities"][it["r"]]["salvage"]) * 2
			b["journal"]["equipment"][it["id"]] = int(b["journal"]["equipment"].get(it["id"], 0)) + 1
		for s in loot.get("sealed", []):
			b["sealed"].append({"seed": int(s), "found": run_idx})
			sealed.append(s)
		renown = int(loot.get("renown", 0))
		b["renown"] = int(b["renown"]) + renown
		if result.get("contract_done", false):
			var C: Dictionary = result.get("contract", {})
			b["gold"] = int(b["gold"]) + int(C.get("reward", 0))
			gold += int(C.get("reward", 0))
			b["sealed"].append({"seed": randi(), "found": run_idx})
			sealed.append(0)
	var st: Dictionary = result["stats"]
	var J: Dictionary = b["journal"]
	for mid in result.get("kills_by", {}):
		J["monsters"][mid] = int(J["monsters"].get(mid, 0)) + int(result["kills_by"][mid])
	for bid in result.get("boss_ids", []):
		J["bosses"][bid] = int(J["bosses"].get(bid, 0)) + 1
	var X: Dictionary = db.act["progression"]["xp"]
	var minutes := float(result["time"]) / 60.0
	var xp := int(minutes * float(X["minute"]) + int(st["kills"]) * float(X["kill"]) + int(st["elites"]) * float(X["elite"])
		+ result.get("boss_ids", []).size() * float(X["boss"]) + (float(X["extract"]) if extracted else 0.0)
		+ (int(result.get("zone", 1)) - 1) * 100)
	var lv := add_xp(b, db, xp)
	var R: Dictionary = b["records"]
	R["extractions" if extracted else "deaths"] = int(R["extractions" if extracted else "deaths"]) + 1
	R["best_time"] = maxi(int(R["best_time"]), int(result["time"]))
	R["most_kills"] = maxi(int(R["most_kills"]), int(st["kills"]))
	R["bosses"] = int(R["bosses"]) + result.get("boss_ids", []).size()
	var score: int = (int(result.get("zone", 1)) - 1) * 300 + int(st["kills"]) + int(st["elites"]) * 10 + result.get("boss_ids", []).size() * 150 + int(result["time"]) / 6 + (200 if extracted else 0)
	var entry := {"army": result["army"], "region": result["region"], "time": int(result["time"]), "kills": int(st["kills"]),
		"extracted": extracted, "score": score, "run": run_idx + 1, "survivors": int(result.get("survivors", 0)),
		"started": int(result.get("started", 0)), "bosses": result.get("boss_ids", []).size(), "zone": int(result.get("zone", 1)),
		"journal": (result.get("journal", []) as Array).slice(-8)}
	var hall: Array = b["hall"]
	hall.append(entry)
	hall.sort_custom(func(x, y): return int(x["score"]) > int(y["score"]))
	if hall.size() > 12:
		hall.resize(12)
	var home := HomeRules.settle(db, b, result["army"], result.get("squad_alive", []), extracted, result["region"], run_idx)
	b["runs"] = run_idx + 1
	b["run"] = null
	return {"gold": gold, "salvage": salv, "items": items, "sealed": sealed, "renown": renown, "xp": xp, "levels": lv,
		"score": score, "hall": hall.has(entry), "heroes_home": home["heroes_home"], "heroes_lost": home["heroes_lost"],
		"residents": home["residents"]}


# ------------------------------------------------------------------ prestige
static func prestige_ready(db: DataDB, b: Dictionary) -> bool:
	var P: Dictionary = db.act["progression"]["prestige"]
	return int(b["level"]) >= int(P["level"]) and (not P["need_boss"] or b["journal"]["bosses"].size() > 0)


static func prestige_gain(db: DataDB, b: Dictionary) -> int:
	var P: Dictionary = db.act["progression"]["prestige"]
	var bosses := 0
	for k in b["journal"]["bosses"]:
		bosses += int(b["journal"]["bosses"][k])
	return int(b["level"]) * int(P["renown_per_level"]) + mini(bosses, 10) * int(P["renown_per_boss"])


## Resets gold, salvage, upgrades, stash, level and sealed packs; keeps renown, perks, journal, records and the Hall.
static func do_prestige(db: DataDB, b: Dictionary) -> int:
	if not prestige_ready(db, b):
		return 0
	var gain := prestige_gain(db, b)
	b["renown"] = int(b["renown"]) + gain
	b["prestige"] = int(b["prestige"]) + 1
	b["gold"] = 300 if perk(b, "head_start") > 0 else 0
	b["salvage"] = 0
	b["upgrades"] = {}
	b["stash"] = []
	b["sealed"] = []
	b["xp"] = 0
	b["level"] = 1
	b["shop"] = {}
	_starter_gear(b)
	return gain


static func perk_cost(db: DataDB, b: Dictionary, id: String) -> int:
	var P: Dictionary = db.act["progression"]["prestige"]["perks"][id]
	var lv := perk(b, id)
	return int(P["cost"][lv]) if lv < P["cost"].size() else -1


static func buy_perk(db: DataDB, b: Dictionary, id: String) -> bool:
	var c := perk_cost(db, b, id)
	if c < 0 or not spend(b, "renown", c):
		return false
	b["perks"][id] = perk(b, id) + 1
	return true
