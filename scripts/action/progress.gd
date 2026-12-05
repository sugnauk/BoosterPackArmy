class_name Progress
extends RefCounted
## The account, stored in profile["bpa"]: Gold, Salvage, XP and the king's level, his stash and loadout (gear), the
## journal, records and the Hall of Fame, and the end of a deck run (finish_deck_run). Older saves keep their other
## fields (renown, perks, upgrades, sealed boosters...): nothing reads them now. All functions are static and pure over the
## dictionary.

const SLOTS := ["weapon", "armor", "banner", "relic1", "relic2"]
const DROP_ODDS := {"shop": [40, 32, 18, 8, 2, 0, 0]}
const PRICES := {"common": 60, "uncommon": 120, "rare": 260, "epic": 520, "legendary": 1100, "mythic": 2400, "secret": 5000}


static func fresh() -> Dictionary:
	var b := {"gold": 0, "salvage": 0, "renown": 0, "xp": 0, "level": 1, "runs": 0, "prestige": 0, "perks": {}, "upgrades": {},
		"stash": [], "loadout": {}, "uid_next": 1, "sealed": [], "run": null, "shop": {}, "region": "greenmarch",
		"journal": {"factions": {}, "units": {}, "finishes": {}, "rarities": {}, "equipment": {}, "monsters": {}, "bosses": {},
			"synergies": {}, "legacy": {}},
		"records": {"extractions": 0, "deaths": 0, "best_time": 0, "most_kills": 0, "bosses": 0, "boosters": 0, "legacy": {}},
		"hall": [], "migrated": false, "tutorial": 0, "pity": 0, "champ_sel": [], "charms": 0, "use_charm": false,
		"daily": {"day": "", "streak": 0}, "binder_claimed": {}, "heat_sel": [], "gen_class": "warlord", "econ": {}}
	_starter_gear(b)
	return b


static func _starter_gear(b: Dictionary) -> void:
	var w := new_item(b, "arming_sword", "common", 0)
	var a := new_item(b, "gambeson", "common", 0)
	b["loadout"] = {"weapon": w, "armor": a}


## Called on every load: fills missing fields, converts an old (village-era) profile once, drops what the retired
## hubs kept (RETIRED), moves an old save's journal onto the current campaign timeline (CampaignAges.remap_profile),
## brings the Binder up to date (BinderRules.migrate) and treats an expedition saved by an older version (interrupted)
## as lost. What carries over between runs: the Binder, the King, the records and the settings.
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
	Supply.acct(db, b)  # the army's economy: materials, the granary, the herd, building levels, leadership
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
			note = "Welcome back. The old collection book is in the Journal."
			if silver > 0:
				note += " Its %d Silver became %d Gold." % [silver, silver]
	for k in RETIRED:
		b.erase(k)
	CampaignAges.remap_profile(b)  # a save from before the Age of Myth: its stages onto the ten-age timeline (once)
	BinderRules.migrate(b)
	if b["run"] is Dictionary:
		b["run"] = null
		b["records"]["deaths"] = int(b["records"]["deaths"]) + 1
		b["runs"] = int(b["runs"]) + 1
		note = "Your last expedition was interrupted and its army is lost. Expeditions are retired: every battle is now fought in the Army Deckbuilder."
	return note


## What the retired hubs kept in the save: the Town (its buildings, Treasury coin, raids, the hero offer), its hero
## collection, and the village hub before it. Dropped on load; their cards were already in the Binder.
const RETIRED := ["town", "heroes_v2", "village"]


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


static func slot_unlocked(db: DataDB, b: Dictionary, slot: String) -> bool:
	return int(db.act["slots"].get(slot, 1)) <= int(b["level"])


static func spend(b: Dictionary, cur: String, cost: int) -> bool:
	if int(b[cur]) < cost:
		return false
	b[cur] = int(b[cur]) - cost
	return true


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


static func roll_item(db: DataDB, rng: RandomNumberGenerator, source: String) -> Dictionary:
	var ids: Array = db.act["equipment"].keys()
	ids.sort()
	var id: String = ids[rng.randi() % ids.size()]
	var w: Array = DROP_ODDS[source]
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
			var it := roll_item(db, rng, "shop")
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


# ------------------------------------------------------------------ the end of a deck run
## A run's victories by the stages actually won (#54): campaign stages, Endless stages (past the campaign's last) and
## bosses. Optional territories left unconquered don't skew the Endless count, and Endless stages are looked up by
## wave_def (made on demand), never by indexing the plan.
static func deck_run_tally(run: DeckRun) -> Dictionary:
	var camp := 0
	var endless := 0
	var bosses := 0
	for w in run.claimed:
		if run.is_endless(int(w)):
			endless += 1
		else:
			camp += 1
		if str(run.wave_def(int(w)).get("boss", "")) != "":
			bosses += 1
	return {"waves": camp + endless, "campaign": camp, "endless": endless, "bosses": bosses}


## Banks the run's spoils (gold for the King's Armoury), adds the leadership deeds, records the conquered stages and
## puts every company fielded in the Binder (BinderRules.record_run), and records the run in the Hall of Fame.
static func finish_deck_run(db: DataDB, b: Dictionary, run: DeckRun) -> Dictionary:
	var P: Dictionary = db.deck_run["village_pay"]
	var T := deck_run_tally(run)
	var waves := int(T["waves"])
	var bosses := int(T["bosses"])
	# the spoils: all of it is banked, whether the run ends in victory or defeat
	var E := Supply.acct(db, b)
	var gold := int(run.haul["gold"]) + (int(P["win"]) if run.won_run else 0)
	b["gold"] = int(b["gold"]) + gold
	var lead: Dictionary = Supply.add_deeds(db, E, run.deeds)
	var cards: Array = []
	for d in run.deployed():
		cards.append(d["card"])
	for fid in run.beaten:
		b["journal"]["factions"][fid] = int(b["journal"]["factions"].get(fid, 0)) + 1
	var score := waves * 100 + bosses * 250 + run.kills_total + (500 if run.won_run else 0)
	var rec := BinderRules.record_run(b, run)
	var hall: Array = b["hall"]
	var entry := {"deck": true, "won": run.won_run, "waves": waves, "campaign": int(T["campaign"]), "endless": int(T["endless"]), "bosses": bosses, "kills": run.kills_total, "lost": run.lost_total, "score": score,
		"seed": run.seed, "cards": cards.slice(0, 12), "extracted": run.won_run, "time": 0, "region": ""}
	hall.append(entry)
	hall.sort_custom(func(x, y): return int(x["score"]) > int(y["score"]))
	if hall.size() > 12:
		hall.resize(12)
	b["runs"] = int(b["runs"]) + 1
	if not run.last_field.is_empty():
		b["last_field"] = run.last_field.duplicate()  # the next run doesn't open on the field this one ended on
	b["records"]["extractions" if run.won_run else "deaths"] = int(b["records"]["extractions" if run.won_run else "deaths"]) + 1
	add_xp(b, db, waves * 40 + bosses * 120)
	return {"gold": gold, "lead_xp": int(lead["xp"]), "lead_levels": int(lead["levels"]), "score": score, "tally": T,
		"binder_new": rec["binder_new"], "pages": rec["pages"]}
