class_name PackRules
extends RefCounted
## Pure, seeded pack generation. A sealed pack is {uid, f (faction), tier, seed};
## opening it with the same seed always yields the same army.

const FIRST := ["Brenna", "Oskar", "Mira", "Tamsin", "Ulf", "Sanna", "Idris", "Kaya", "Bram", "Yara", "Halvar", "Noor",
	"Edda", "Tomas", "Rin", "Saga", "Orrin", "Lio", "Asha", "Gunnar", "Pell", "Wren", "Temur", "Zhen", "Ines", "Rook",
	"Hild", "Arvo", "Suri", "Dag", "Mabel", "Kestrel", "Jun", "Ola", "Tove", "Ember", "Cato", "Nell", "Batu", "Ilse"]
const EPITHET := {
	"marsh": ["of the Reeds", "Fordborn", "the Damp", "of the Mill", "Lantern-eye", "Rainwalker"],
	"frost": ["Ice-beard", "of the Longhall", "Ravenkin", "Frostbitten", "the Pale", "Pinewall"],
	"steppe": ["Dust-rider", "of the Kites", "Far-sight", "the Swift", "Amberhand", "Windborn"],
	"kiln": ["Kilnfired", "of the Jade Court", "Glazehand", "the Unbroken", "Ashborn", "Claymarked"],
	"tide": ["Saltborn", "of the Reef", "Pearl-eye", "Wavebreaker", "the Drowned", "Netmender"],
}
const BEAST_NAMES := ["Old Gnash", "Mossback", "Glimmer", "Thornhide", "Bellows", "Rumble", "Sootwing", "Grizzle",
	"Lantern", "Cinder", "Hollow", "Stormhoof", "Brine", "Old Shell", "Gloom", "Ashwing", "Ironclaw", "Mudmouth"]


## Effective rarity odds for a pack after removing rarities with no eligible cards. Returns {rarity: probability}.
static func odds(db: DataDB, faction: String, tier: String, cond: String = "fine") -> Dictionary:
	var w: Dictionary = db.tier(tier).get("weights", {})
	var mult := float(db.world["conditions"].get(cond, {}).get("rare_mult", 1.0))
	var total := 0.0
	var out := {}
	var eff := {}
	for r in DataDB.RARITIES:
		if db.types_for(faction, r).is_empty():
			continue
		var wt := float(w.get(r, 0.0))
		if DataDB.RARITIES.find(r) >= 2:
			wt *= mult
		eff[r] = wt
		total += wt
	for r in eff:
		out[r] = float(eff[r]) / total if total > 0.0 else 0.0
	return out


static func holo_chance(db: DataDB, pack: Dictionary) -> float:
	var base := float(db.tier(pack["tier"]).get("holo", 0.0))
	return clampf(base + float(db.world["conditions"].get(pack.get("cond", "fine"), {}).get("holo_add", 0.0)), 0.0, 1.0)


static func roll_trait(rng: RandomNumberGenerator, db: DataDB) -> String:
	var keys: Array = db.world["traits"].keys()
	keys.sort()
	return keys[rng.randi() % keys.size()]


static func card_name(rng: RandomNumberGenerator, db: DataDB, tid: String) -> String:
	var t: Dictionary = db.type_def(tid)
	if t.get("kind", "soldier") != "soldier":
		return BEAST_NAMES[rng.randi() % BEAST_NAMES.size()]
	var eps: Array = EPITHET.get(t["faction"], ["the Wanderer"])
	return "%s %s" % [FIRST[rng.randi() % FIRST.size()], eps[rng.randi() % eps.size()]]


static func make_card(rng: RandomNumberGenerator, db: DataDB, tid: String, uid: int, holo: bool) -> Dictionary:
	return {"uid": uid, "t": tid, "n": card_name(rng, db, tid), "holo": holo, "sc": 0, "b": 0, "k": 0}


static func army_name(rng: RandomNumberGenerator, db: DataDB, faction: String) -> String:
	var words: Array = db.faction(faction).get("army_words", ["Company"])
	var w: String = words[rng.randi() % words.size()]
	return "The " + w


## Open a sealed pack. Card uids start at uid_start and count up. Returns an army dictionary.
## Optional pack keys: cond (wrapper condition), legend (forced legend type id).
static func open_pack(db: DataDB, pack: Dictionary, uid_start: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(pack["seed"])
	var faction: String = pack["f"]
	var cond: String = pack.get("cond", "fine")
	var tier_def: Dictionary = db.tier(pack["tier"])
	var size_range: Array = tier_def.get("size", [6, 7])
	var count := rng.randi_range(int(size_range[0]), int(size_range[1]))
	count = maxi(3, count + int(db.world["conditions"].get(cond, {}).get("size", 0)))
	var od := odds(db, faction, pack["tier"], cond)
	var tids: Array = []
	for i in count:
		var roll := rng.randf()
		var acc := 0.0
		var chosen := "common"
		for r in od:
			acc += float(od[r])
			chosen = r
			if roll < acc:
				break
		var pool := db.types_for(faction, chosen)
		tids.append(pool[rng.randi() % pool.size()])
	# Cursed packs guarantee at least one card of the guaranteed rarity (or better).
	var guarantee: String = tier_def.get("guarantee", "")
	if guarantee != "":
		var gi := DataDB.RARITIES.find(guarantee)
		var has := false
		for tid in tids:
			if DataDB.RARITIES.find(db.type_def(tid)["rarity"]) >= gi:
				has = true
		if not has:
			var pool: Array = []
			for r in DataDB.RARITIES.slice(gi):
				pool.append_array(db.types_for(faction, r))
			if pool.is_empty():
				pool = db.types_for("crown", guarantee)
			tids[tids.size() - 1] = pool[rng.randi() % pool.size()]
	var forced: String = pack.get("legend", "")
	if forced != "" and db.types.has(forced):
		tids[0] = forced
	var holo_index := -1
	if forced != "":
		holo_index = 0
	elif rng.randf() < holo_chance(db, pack):
		# The rarest card in the pack is the one most likely to be the holo leader.
		var best := 0
		for i in tids.size():
			if DataDB.RARITIES.find(db.type_def(tids[i])["rarity"]) > DataDB.RARITIES.find(db.type_def(tids[best])["rarity"]):
				best = i
		holo_index = best if rng.randf() < 0.5 else rng.randi() % tids.size()
	var gild := float(db.world.get("gild_chance", 0.0))
	var cards: Array = []
	var used := {}
	for i in tids.size():
		var c := make_card(rng, db, tids[i], uid_start + i, i == holo_index)
		for attempt in 6:  # no two cards in one army share a name
			if not used.has(c["n"]):
				break
			c["n"] = card_name(rng, db, tids[i])
		used[c["n"]] = true
		if rng.randf() < gild:
			c["gild"] = true
		cards.append(c)
	var army_faction := faction
	if faction == "crown":
		army_faction = db.type_def(tids[0])["faction"]
	var trait_id := roll_trait(rng, db)
	var cursed := bool(tier_def.get("cursed", false))
	if cursed:
		trait_id = "cowardly"  # a deserter-in-waiting rides with every cursed army
	var mcfg: Dictionary = db.world["morale"]
	var army := {
		"id": uid_start + 1000000,
		"name": army_name(rng, db, army_faction),
		"faction": army_faction,
		"cards": cards,
		"job": "idle",
		"rations": 0,
		"armor": 0,
		"from": pack["tier"],
		"trait": trait_id,
		"morale": int(mcfg["start_led"]) if holo_index >= 0 else int(mcfg["start_unled"]),
		"banner": -1,
	}
	if cursed:
		army["cursed"] = true
		army["morale"] = 20
	return army


static func starter_army(db: DataDB, uid_start: int, seed_value: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var cards: Array = []
	var list: Array = db.world["starter_army"]
	for i in list.size():
		cards.append(make_card(rng, db, list[i], uid_start + i, false))
	return {"id": uid_start + 1000000, "name": "The Lantern Muster", "faction": "marsh", "cards": cards,
		"job": "idle", "rations": 0, "armor": 0, "from": "starter", "trait": "hardy",
		"morale": int(db.world["morale"]["start_unled"]), "banner": -1}


static func leader_of(army: Dictionary) -> Dictionary:
	for c in army.get("cards", []):
		if c.get("holo", false):
			return c
	return {}


## The holo leader, or an acting leader who stepped up after the leader fell.
static func acting_leader_of(army: Dictionary) -> Dictionary:
	for c in army.get("cards", []):
		if c.get("acting", false):
			return c
	return {}


## When a leader falls, the most battle-hardened survivor (2+ battles) steps up as acting leader.
static func succession(army: Dictionary) -> Dictionary:
	if not leader_of(army).is_empty() or not acting_leader_of(army).is_empty():
		return {}
	var best: Dictionary = {}
	for c in army.get("cards", []):
		if int(c.get("b", 0)) >= 2 and (best.is_empty() or int(c["b"]) > int(best["b"])):
			best = c
	if not best.is_empty():
		best["acting"] = true
	return best


## pure: every card from one faction; motley: 3+ factions.
static func composition(db: DataDB, army: Dictionary) -> String:
	var fs := {}
	for c in army.get("cards", []):
		fs[db.type_def(c["t"]).get("faction", "")] = true
	if fs.size() == 1 and army.get("cards", []).size() >= 3:
		return "pure"
	if fs.size() >= 3:
		return "motley"
	return ""


static func army_power(db: DataDB, army: Dictionary) -> int:
	var p := 0
	for c in army.get("cards", []):
		var t := db.type_def(c["t"])
		p += int(t.get("hp", 0)) + int(t.get("atk", 0)) * 2 + int(c.get("sc", 0)) * 2
	return p
