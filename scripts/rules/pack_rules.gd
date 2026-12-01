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
}
const BEAST_NAMES := ["Old Gnash", "Mossback", "Glimmer", "Thornhide", "Bellows", "Rumble", "Sootwing", "Grizzle",
	"Lantern", "Cinder", "Hollow", "Stormhoof"]


## Effective rarity odds for a pack after removing rarities with no eligible cards. Returns {rarity: probability}.
static func odds(db: DataDB, faction: String, tier: String) -> Dictionary:
	var w: Dictionary = db.tier(tier).get("weights", {})
	var total := 0.0
	var out := {}
	for r in DataDB.RARITIES:
		if db.types_for(faction, r).is_empty():
			continue
		total += float(w.get(r, 0.0))
	for r in DataDB.RARITIES:
		if db.types_for(faction, r).is_empty():
			continue
		out[r] = float(w.get(r, 0.0)) / total if total > 0.0 else 0.0
	return out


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
static func open_pack(db: DataDB, pack: Dictionary, uid_start: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(pack["seed"])
	var faction: String = pack["f"]
	var tier_def: Dictionary = db.tier(pack["tier"])
	var size_range: Array = tier_def.get("size", [6, 7])
	var count := rng.randi_range(int(size_range[0]), int(size_range[1]))
	var od := odds(db, faction, pack["tier"])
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
	var holo_index := -1
	if rng.randf() < float(tier_def.get("holo", 0.0)):
		# The rarest card in the pack is the one most likely to be the holo leader.
		var best := 0
		for i in tids.size():
			if DataDB.RARITIES.find(db.type_def(tids[i])["rarity"]) > DataDB.RARITIES.find(db.type_def(tids[best])["rarity"]):
				best = i
		holo_index = best if rng.randf() < 0.5 else rng.randi() % tids.size()
	var cards: Array = []
	var used := {}
	for i in tids.size():
		var c := make_card(rng, db, tids[i], uid_start + i, i == holo_index)
		for attempt in 6:  # no two cards in one army share a name
			if not used.has(c["n"]):
				break
			c["n"] = card_name(rng, db, tids[i])
		used[c["n"]] = true
		cards.append(c)
	var army_faction := faction
	if faction == "crown":
		army_faction = db.type_def(tids[0])["faction"]
	return {
		"id": uid_start + 1000000,
		"name": army_name(rng, db, army_faction),
		"faction": army_faction,
		"cards": cards,
		"job": "idle",
		"rations": 0,
		"armor": 0,
		"from": pack["tier"],
	}


static func starter_army(db: DataDB, uid_start: int, seed_value: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var cards: Array = []
	var list: Array = db.world["starter_army"]
	for i in list.size():
		cards.append(make_card(rng, db, list[i], uid_start + i, false))
	return {"id": uid_start + 1000000, "name": "The Lantern Muster", "faction": "marsh", "cards": cards,
		"job": "idle", "rations": 0, "armor": 0, "from": "starter"}


static func leader_of(army: Dictionary) -> Dictionary:
	for c in army.get("cards", []):
		if c.get("holo", false):
			return c
	return {}


static func army_power(db: DataDB, army: Dictionary) -> int:
	var p := 0
	for c in army.get("cards", []):
		var t := db.type_def(c["t"])
		p += int(t.get("hp", 0)) + int(t.get("atk", 0)) * 2 + int(c.get("sc", 0)) * 2
	return p
