class_name TownRules
extends RefCounted
## The Town: the incremental city-builder hub (rules only, no nodes). Data: data/town/town.json (tools/build_town.py).
## State lives in profile["bpa"]: "town" (era, coin, buildings, items, raids, the pending hero offer), "heroes_v2" (the
## hero collection) and "binder_v2" (collected card slots and claimed pages). The battle record it reads is
## bpa.journal ("stages": every campaign stage conquered in a run; "factions" for saves from before stages were kept).
## Every function takes the profile or its "bpa" dictionary.
##
## The grid is centred on (0, 0): an era with an N-tile side spans -N/2 .. N/2 - 1 on both axes, so the land grows
## evenly around the town and nothing ever has to move. A building's (x, y) is its minimum tile; it covers
## foot[0] x foot[1] tiles from there.

const PATH := "res://data/town/town.json"
## Road neighbour bits: N (x, y-1) = 1, E (x+1, y) = 2, S (x, y+1) = 4, W (x-1, y) = 8.
const DIRS := [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]
const RAR := ["common", "uncommon", "rare", "epic", "legendary", "mythic", "secret"]
## Renamed army ids: old id -> new id. ensure() rewrites them wherever a profile keeps an army id (journal.factions,
## binder_v2 slot ids, the heroes' cards, town.folk_seen), so progress made under the old name is kept.
const FID_ALIASES := {"nazi_german_army": "german_wehrmacht"}

static var _data := {}
static var _slot_page := {}


static func data() -> Dictionary:
	if _data.is_empty():
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(PATH))
		_data = j if j is Dictionary else {}
		_slot_page.clear()
		for P in _data.get("binder", {}).get("pages", []):
			for s in P["slots"]:
				_slot_page[str(s)] = str(P["id"])
	return _data


static func _b(p: Dictionary) -> Dictionary:
	return p["bpa"] if p.has("bpa") and p["bpa"] is Dictionary else p


static func town(p: Dictionary) -> Dictionary:
	return _b(p)["town"]


static func eras() -> Array:
	return data()["eras"]


static func era_def(i: int) -> Dictionary:
	var E: Array = eras()
	return E[clampi(i, 0, E.size() - 1)]


static func type_def(t: String) -> Dictionary:
	return data()["types"].get(t, {})


static func econ() -> Dictionary:
	return data()["economy"]


static func era_of(p: Dictionary) -> int:
	return int(town(p)["era"])


static func levels_of(t: String) -> int:
	return int(type_def(t).get("levels", 3))


## The sprite of a building (assets/gen/town/<era_id>/<type>_<level>.png); roads use road_mask().
static func sprite(bld: Dictionary, mask: int = 0) -> String:
	var A: Dictionary = data()["art"]
	var eid := str(era_def(int(bld["era"]))["id"])
	if str(bld["type"]) == "road":
		return str(A["road"]).replace("{era}", eid).replace("{mask}", str(mask))
	return str(A["building"]).replace("{era}", eid).replace("{type}", str(bld["type"])).replace("{level}", str(int(bld["level"])))


# ------------------------------------------------------------------ state and save migration
static func fresh(now: float, era: int = 0) -> Dictionary:
	var T := {"v": 1, "era": era, "coin": int(econ()["start_coin"]), "bank": 0.0, "last_tick": now, "uid": 1, "buildings": [],
		"items": [], "guard": "", "equipped": [], "raid": {}, "next_raid": 0.0, "raids_won": 0, "raids_lost": 0, "last_raid": {},
		"hero_offer": {}, "migrated": "", "residents": 0, "earned": {"runs": 0, "idle": 0, "raids": 0, "binder": 0},
		"king_hp_flat": 0.0}
	_starter(T)
	return T


## A starter campfire (the era's wonder) with a few homes and a path.
static func _starter(T: Dictionary) -> void:
	_put(T, "wonder", -1, -1)
	for x in [-3, -1, 1]:
		_put(T, "homes", x, -3)
	for x in range(-2, 3):
		_put(T, "road", x, 2)


static func _put(T: Dictionary, type: String, x: int, y: int, extra: Dictionary = {}) -> Dictionary:
	var id := int(T["uid"])
	T["uid"] = id + 1
	var bld := {"id": id, "type": type, "level": 1, "era": int(T["era"]), "x": x, "y": y, "spent": 0, "damaged": false}
	bld.merge(extra, true)
	(T["buildings"] as Array).append(bld)
	return bld


## Fills defaults on every load. A profile without a town gets one: the old village becomes a coin credit (and its
## deck-card heroes join the hero collection), and the town starts in the highest era whose gate boss the journal shows
## beaten, that era's milestone counted as paid.
static func ensure(p: Dictionary, now: float) -> void:
	var b := _b(p)
	CampaignAges.remap_profile(b)  # a save from before the Age of Myth: its stages onto the ten-age timeline (once)
	if not b.has("journal") or not (b["journal"] is Dictionary):
		b["journal"] = {}
	for k in ["stages", "factions"]:
		if not b["journal"].has(k):
			b["journal"][k] = {}
	if not b.has("heroes_v2") or not (b["heroes_v2"] is Array):
		b["heroes_v2"] = []
	if not b.has("binder_v2") or not (b["binder_v2"] is Dictionary):
		b["binder_v2"] = {"slots": {}, "claimed": {}}
	for k in ["slots", "claimed"]:
		if not b["binder_v2"].has(k):
			b["binder_v2"][k] = {}
	_alias_fids(b)
	_binder_v3(b)
	if not b.has("town") or not (b["town"] is Dictionary):
		b["town"] = _migrate(b, now, _old_village(p))
	var T: Dictionary = b["town"]
	var f := fresh(now)
	for k in f:
		if not T.has(k):
			T[k] = f[k]
	for k in ["era", "coin", "uid", "raids_won", "raids_lost", "residents"]:
		T[k] = int(T[k])
	T["king_hp_flat"] = float(T["king_hp_flat"])
	if not T.has("camp_refund"):
		T["camp_refund"] = _camp_refund(b, T)
	for bld in T["buildings"]:
		for k in ["id", "level", "era", "x", "y", "spent"]:
			bld[k] = int(bld.get(k, 0))
	for h in b["heroes_v2"]:
		h["id"] = int(h["id"])


## The old Camp's retired shop (one time, on the first load after it closed): every owned level of the six gold
## upgrades and every Warding Charm is refunded as Treasury coin (REFUND_RATE coin per gold paid, capped), and
## General's Vitality (+20 king health a level) carries on as the town's flat king health (king_hp_flat). Returns
## what was done; the save's old fields are left as they are.
const OLD_UPGRADES := {"luck": [150, 350, 700, 1200, 2000], "extra_choice": [400], "finish_hunter": [200, 450, 900],
	"recruiters": [200, 500, 1000], "insurance": [250, 600], "salvager": [150, 400]}
const OLD_CHARM_GOLD := 160
const VITALITY_HP := 20.0
const VITALITY_MAX := 4
const REFUND_RATE := 0.5
const REFUND_CAP := 1500


static func _camp_refund(b: Dictionary, T: Dictionary) -> Dictionary:
	var U: Dictionary = b.get("upgrades", {}) if b.get("upgrades", {}) is Dictionary else {}
	var gold := 0
	for id in OLD_UPGRADES:
		var costs: Array = OLD_UPGRADES[id]
		for k in clampi(int(U.get(id, 0)), 0, costs.size()):
			gold += int(costs[k])
	gold += maxi(0, int(b.get("charms", 0))) * OLD_CHARM_GOLD
	var coin := mini(REFUND_CAP, int(round(gold * REFUND_RATE)))
	T["coin"] = int(T["coin"]) + coin
	var vit := clampi(int(U.get("vitality", 0)), 0, VITALITY_MAX)
	T["king_hp_flat"] = float(T["king_hp_flat"]) + VITALITY_HP * vit
	return {"gold": gold, "coin": coin, "vitality": vit}


## The old soldier cards of the first village (profile["village"] and an expedition's armies, before profile["bpa"]):
## card type -> [class, rarity]. Only these became residents of the village hub.
const OLD_SOLDIERS := {"reed_shield": ["pikemen", "common"], "rain_bow": ["archer", "common"], "mill_sling": ["archer", "uncommon"],
	"bell_guard": ["infantry", "rare"], "raven_raider": ["infantry", "common"], "pine_axe": ["infantry", "common"],
	"hide_guard": ["pikemen", "uncommon"], "drummer": ["infantry", "rare"], "dust_scout": ["infantry", "common"],
	"horse_archer": ["archer", "common"], "camel_guard": ["pikemen", "uncommon"], "kite_pennant": ["infantry", "rare"],
	"kiln_watch": ["pikemen", "common"], "glaze_sling": ["archer", "common"], "banner_guard": ["infantry", "uncommon"],
	"jade_priest": ["infantry", "rare"], "net_caster": ["archer", "common"], "harpooner": ["pikemen", "common"],
	"reef_warden": ["pikemen", "uncommon"], "tide_singer": ["infantry", "rare"]}
const OLD_FACTIONS := {"marsh": "militia", "frost": "vikings", "steppe": "mongols", "kiln": "spartans", "tide": "english"}


## The village a pre-Town save had: profile["bpa"]["village"] (the village hub), or, for a save older than that, the
## first village's armies as its residents (soldier cards; a finished card or the leader is a hero, and a hero's
## duplicate only ranks it up, as the hub counted them). null when there is neither.
static func _old_village(p: Dictionary) -> Variant:
	var b := _b(p)
	if b.get("village", null) is Dictionary:
		return b["village"]
	var armies: Array = []
	if p.get("village", null) is Dictionary:
		armies.append_array((p["village"] as Dictionary).get("armies", []))
	if p.get("expedition", null) is Dictionary:
		armies.append_array((p["expedition"] as Dictionary).get("armies", []))
	var res: Array = []
	var seen := {}
	for a in armies:
		var fid: String = OLD_FACTIONS.get(str(a.get("faction", "marsh")), "militia")
		for c in a.get("cards", []):
			if not OLD_SOLDIERS.has(str(c.get("t", ""))):
				continue
			var S: Array = OLD_SOLDIERS[str(c["t"])]
			var hero: bool = str(c.get("fin", "")) != "" or bool(c.get("lead", false))
			if hero:
				var key := "%s|%s|%s" % [fid, S[0], S[1]]
				if seen.has(key):
					continue
				seen[key] = true
			res.append({"f": fid, "cls": S[0], "r": S[1], "hero": hero})
	return {"residents": res, "buildings": {"lumber": true}} if not res.is_empty() else null


## Rewrites renamed army ids (FID_ALIASES) in the profile: dictionary keys of journal.factions and binder_v2 slots,
## the heroes' card ids and the town's folk_seen entries. Idempotent.
static func _alias_fids(b: Dictionary) -> void:
	var J: Dictionary = b["journal"]
	if J.get("factions", {}) is Dictionary:
		J["factions"] = _alias_keys(J["factions"], true)
	var B: Dictionary = b["binder_v2"]
	if B["slots"] is Dictionary:
		B["slots"] = _alias_keys(B["slots"], false)
	for h in b["heroes_v2"]:
		if h is Dictionary and h.get("card", null) is Dictionary and FID_ALIASES.has(str(h["card"].get("id", ""))):
			h["card"]["id"] = FID_ALIASES[str(h["card"]["id"])]
	var T: Variant = b.get("town", null)
	if T is Dictionary and T.get("folk_seen", null) is Array:
		var seen: Array = T["folk_seen"]
		for i in seen.size():
			if seen[i] is String:
				seen[i] = _alias_str(seen[i])


## The era roster's binder (v0.0.85): old recruit slots move to the troop that took them over (recruits.json aliases;
## retired cards keep their slot on the Retired page), captured units' slots drop their stage ("faction:<army>:<u>",
## one page per army) and a page claimed under the old layout (town.json binder.legacy_pages) marks every new page
## its cards already complete as claimed, so no reward is paid twice. The heroes' recruit cards take their new ids too.
## Idempotent (binder_v2.layout).
static func _binder_v3(b: Dictionary) -> void:
	var B: Dictionary = b["binder_v2"]
	if int(B.get("layout", 0)) >= 3:
		return
	var BD: Dictionary = data().get("binder", {})
	var AL: Dictionary = BD.get("rec_aliases", {})
	var out := {}
	for k in B["slots"]:
		var nk := _slot_v3(str(k), AL)
		var e: Dictionary = (B["slots"][k] as Dictionary).duplicate() if B["slots"][k] is Dictionary else {"n": 1, "best": ""}
		if out.has(nk):
			var o: Dictionary = out[nk]
			o["n"] = int(o.get("n", 0)) + int(e.get("n", 0))
			if RAR.find(str(e.get("best", ""))) > RAR.find(str(o.get("best", ""))):
				o["best"] = str(e["best"])
			if str(e.get("fin", "")) != "" and str(o.get("fin", "")) == "":
				o["fin"] = e["fin"]
		else:
			out[nk] = e
	B["slots"] = out
	var legacy: Array = BD.get("legacy_pages", [])
	var had_old := false
	for k in B["claimed"].keys():
		if legacy.has(str(k)) and page_def(str(k)).is_empty():
			had_old = true
			B["claimed"].erase(k)
	if had_old:
		for P in pages():
			var have := 0
			for sl in P["slots"]:
				if out.has(str(sl)):
					have += 1
			if have > 0 and have == (P["slots"] as Array).size():
				B["claimed"][str(P["id"])] = true
	for h in b["heroes_v2"]:
		if h is Dictionary and h.get("card", null) is Dictionary and str(h["card"].get("src", "")) == "recruit":
			var id := str(h["card"].get("id", ""))
			if AL.has(id) and not _rec_known(id):
				h["card"]["id"] = str(AL[id])
	B["layout"] = 3


static func _slot_v3(k: String, AL: Dictionary) -> String:
	if k.begins_with("recruit:"):
		var id := k.substr(8)
		if AL.has(id) and not _rec_known(id):
			return "recruit:" + str(AL[id])
	elif k.begins_with("faction:") and k.contains("@"):
		return k.get_slice("@", 0)
	return k


## Whether the binder still has a slot for recruit id (a troop of the roster, or a retired card).
static func _rec_known(id: String) -> bool:
	return page_of("recruit:" + id) != ""


## A copy of d with renamed ids in its keys; counts add up when both the old and the new key exist (sum), else the
## entry under the new key wins.
static func _alias_keys(d: Dictionary, sum: bool) -> Dictionary:
	var hit := false
	for k in d:
		if _alias_str(str(k)) != str(k):
			hit = true
			break
	if not hit:
		return d
	var out := {}
	for k in d:
		var nk := _alias_str(str(k))
		if out.has(nk) and sum:
			out[nk] = int(out[nk]) + int(d[k])
		elif not out.has(nk) or nk == str(k):
			out[nk] = d[k]
	return out


## s with every renamed id replaced, as a whole id or as a part of a slot id or folk key ("faction:<id>:..",
## "<id>__<unit>", "<id>/<unit>").
static func _alias_str(s: String) -> String:
	for old in FID_ALIASES:
		if s == old:
			return FID_ALIASES[old]
		for sep in [":", "__", "/", "@"]:
			s = s.replace(":" + old + sep, ":" + FID_ALIASES[old] + sep)
			if s.begins_with(old + sep):
				s = FID_ALIASES[old] + s.substr(old.length())
	return s


static func _migrate(b: Dictionary, now: float, V: Variant) -> Dictionary:
	var era := 0
	for e in range(1, eras().size()):
		if boss_beaten(b, e):
			era = e
	var T := fresh(now, era)
	if V is Dictionary and (not (V["residents"] as Array).is_empty() or (V.get("buildings", {}) as Dictionary).size() > 1):
		var M: Dictionary = econ()["migration"]
		var res: Array = V.get("residents", [])
		var heroes: Array = res.filter(func(r): return bool(r.get("hero", false)))
		var credit := res.size() * int(M["per_resident"]) + heroes.size() * int(M["per_hero"]) \
			+ maxi(0, (V.get("buildings", {}) as Dictionary).size() - 1) * int(M["per_building"])
		credit = mini(credit, int(M["cap"]))
		T["coin"] = int(T["coin"]) + credit
		T["residents"] = res.size()
		T["migrated"] = "village"
		T["credit"] = credit
		# the village's heroes won from deck runs move into the hero collection (rarest first)
		var deck_heroes: Array = heroes.filter(func(r): return r.get("card", {}) is Dictionary and (r.get("card", {}) as Dictionary).has("src"))
		deck_heroes.sort_custom(func(x, y): return RAR.find(str(x["card"]["r"])) > RAR.find(str(y["card"]["r"])))
		for r in deck_heroes.slice(0, 12):
			_add_hero(b, T, r["card"], 0, -1, str(r.get("name", "")))
	elif era > 0:
		T["migrated"] = "journal"
	return T


# ------------------------------------------------------------------ the grid
static func grid_size(p: Dictionary) -> int:
	return int(era_def(era_of(p))["grid"])


static func bounds(p: Dictionary) -> Rect2i:
	var n := grid_size(p)
	return Rect2i(-n / 2, -n / 2, n, n)


static func foot(type: String) -> Vector2i:
	var f: Array = type_def(type).get("foot", [1, 1])
	return Vector2i(int(f[0]), int(f[1]))


static func cells(type: String, x: int, y: int) -> Array:
	var out: Array = []
	var f := foot(type)
	for dy in f.y:
		for dx in f.x:
			out.append(Vector2i(x + dx, y + dy))
	return out


## Tile -> building id for every covered tile.
static func occupancy(p: Dictionary) -> Dictionary:
	var out := {}
	for bld in town(p)["buildings"]:
		for c in cells(str(bld["type"]), int(bld["x"]), int(bld["y"])):
			out[c] = int(bld["id"])
	return out


static func find(p: Dictionary, id: int) -> Dictionary:
	for bld in town(p)["buildings"]:
		if int(bld["id"]) == id:
			return bld
	return {}


static func building_at(p: Dictionary, cell: Vector2i) -> Dictionary:
	var occ := occupancy(p)
	return find(p, int(occ[cell])) if occ.has(cell) else {}


static func count_type(p: Dictionary, type: String) -> int:
	var n := 0
	for bld in town(p)["buildings"]:
		if str(bld["type"]) == type:
			n += 1
	return n


static func unlocked(p: Dictionary, type: String) -> bool:
	var D := type_def(type)
	return not D.is_empty() and int(D["unlock"]) <= era_of(p)


## Whether the footprint is on the land and free (ignoring building `ignore_id`, for moves).
static func fits(p: Dictionary, type: String, x: int, y: int, ignore_id: int = -1) -> bool:
	var r := bounds(p)
	var occ := occupancy(p)
	for c in cells(type, x, y):
		if not r.has_point(c):
			return false
		if occ.has(c) and int(occ[c]) != ignore_id:
			return false
	return true


## Coin for a new building of this type now (era multiplier x count growth).
static func new_cost(p: Dictionary, type: String) -> int:
	var D := type_def(type)
	var c := float(D["cost"][0]) * cost_mult(era_of(p))
	if not D.get("flat", false):
		c *= pow(float(econ()["count_growth"]), count_type(p, type))
	return int(round(c))


static func upgrade_cost(p: Dictionary, bld: Dictionary) -> int:
	var lv := int(bld["level"])
	if lv >= levels_of(str(bld["type"])):
		return -1
	return int(round(float(type_def(str(bld["type"]))["cost"][lv]) * cost_mult(era_of(p))))


static func _item_index(p: Dictionary, type: String, hero: int) -> int:
	var items: Array = town(p)["items"]
	for i in items.size():
		if str(items[i]["type"]) == type and int(items[i].get("hero", -1)) == hero:
			return i
	return -1


## Why a building can't go here: "" when it can. Reasons: unknown, locked, max, space, coin, item.
## opts: {"hero": id} places that hero's monument (an item from accept_hero).
static func place_check(p: Dictionary, type: String, x: int, y: int, opts: Dictionary = {}) -> String:
	var D := type_def(type)
	if D.is_empty():
		return "unknown"
	if not unlocked(p, type):
		return "locked"
	if int(D["max"]) > 0 and count_type(p, type) >= int(D["max"]):
		return "max"
	if D.get("item", false) and _item_index(p, type, int(opts.get("hero", -1))) < 0:
		return "item"
	if not fits(p, type, x, y):
		return "space"
	if not D.get("item", false) and int(town(p)["coin"]) < new_cost(p, type):
		return "coin"
	return ""


static func can_place(p: Dictionary, type: String, x: int, y: int, opts: Dictionary = {}) -> bool:
	return place_check(p, type, x, y, opts) == ""


## Builds and pays. Returns the new building, {} when it can't.
static func place(p: Dictionary, type: String, x: int, y: int, opts: Dictionary = {}) -> Dictionary:
	if not can_place(p, type, x, y, opts):
		return {}
	var T := town(p)
	var extra := {}
	var cost := 0
	if type_def(type).get("item", false):
		var hero := int(opts.get("hero", -1))
		(T["items"] as Array).remove_at(_item_index(p, type, hero))
		extra["hero"] = hero
	else:
		cost = new_cost(p, type)
		T["coin"] = int(T["coin"]) - cost
	extra["spent"] = cost
	return _put(T, type, x, y, extra)


static func move(p: Dictionary, id: int, x: int, y: int) -> bool:
	var bld := find(p, id)
	if bld.is_empty() or not fits(p, str(bld["type"]), x, y, id):
		return false
	bld["x"] = x
	bld["y"] = y
	return true


static func upgrade(p: Dictionary, id: int) -> bool:
	var bld := find(p, id)
	if bld.is_empty():
		return false
	var c := upgrade_cost(p, bld)
	var T := town(p)
	if c < 0 or int(T["coin"]) < c or bool(bld.get("damaged", false)):
		return false
	T["coin"] = int(T["coin"]) - c
	bld["level"] = int(bld["level"]) + 1
	bld["spent"] = int(bld.get("spent", 0)) + c
	return true


## Sells (or, for a hero monument, packs it back up as an item). Returns the refund, -1 when it can't be sold.
## The wonder is the heart of the town and stays.
static func sell(p: Dictionary, id: int) -> int:
	var bld := find(p, id)
	if bld.is_empty() or type_def(str(bld["type"])).get("fixed", false):
		return -1
	var T := town(p)
	var refund := 0
	if type_def(str(bld["type"])).get("item", false):
		(T["items"] as Array).append({"type": str(bld["type"]), "hero": int(bld.get("hero", -1))})
	else:
		refund = int(floor(int(bld.get("spent", 0)) * float(econ()["sell_refund"])))
		T["coin"] = int(T["coin"]) + refund
	(T["buildings"] as Array).erase(bld)
	return refund


static func is_road(p: Dictionary, cell: Vector2i) -> bool:
	var bld := building_at(p, cell)
	return not bld.is_empty() and str(bld["type"]) == "road"


## The autotile of the road at (x, y): N=1, E=2, S=4, W=8 for each neighbouring road tile.
static func road_mask(p: Dictionary, x: int, y: int) -> int:
	var occ := occupancy(p)
	var roads := {}
	for bld in town(p)["buildings"]:
		if str(bld["type"]) == "road":
			roads[int(bld["id"])] = true
	var m := 0
	for i in DIRS.size():
		var c: Vector2i = Vector2i(x, y) + DIRS[i]
		if occ.has(c) and roads.has(int(occ[c])):
			m |= 1 << i
	return m


# ------------------------------------------------------------------ coin
static func cost_mult(era: int) -> float:
	return pow(float(econ()["era_mult"]), era)


static func income_mult(era: int) -> float:
	return pow(float(econ()["income_mult"]), era)


## The town's economy now: {coin_h, pop, jobs, staff, appeal, run_bonus, king_hp}. Damaged buildings do nothing.
## Workplaces need staff: below full staffing they earn between `unstaffed` and full in proportion.
static func rates(p: Dictionary) -> Dictionary:
	var T := town(p)
	var pop := 0
	var jobs := 0
	for bld in T["buildings"]:
		if bld.get("damaged", false):
			continue
		var D := type_def(str(bld["type"]))
		var li := int(bld["level"]) - 1
		pop += int(D["pop"][li])
		jobs += int(D["jobs"][li])
	var staff := 1.0 if jobs == 0 else minf(1.0, float(pop) / jobs)
	var un := float(econ()["unstaffed"])
	var coin := 0.0
	var appeal := 0.0
	var bonus := 0.0
	var khp := 0.0
	for bld in T["buildings"]:
		if bld.get("damaged", false):
			continue
		var D := type_def(str(bld["type"]))
		var li := int(bld["level"]) - 1
		var c := float(D["coin_h"][li])
		if int(D["jobs"][li]) > 0:
			c *= un + (1.0 - un) * staff
		coin += c
		appeal += float(D.get("appeal", [0, 0, 0])[li])
		bonus += float(D.get("run_bonus", [0, 0, 0])[li])
		khp += float(D.get("king_hp", [0, 0, 0])[li])
	appeal = minf(appeal, float(econ()["appeal_cap"]))
	coin *= income_mult(int(T["era"])) * (1.0 + appeal)
	return {"coin_h": coin, "pop": pop, "jobs": jobs, "staff": staff, "appeal": appeal,
		"run_bonus": minf(bonus, float(econ()["run_bonus_cap"])), "king_hp": khp}


## Brings idle income up to `now` (time away capped at offline_cap_h). Returns {coin, hours}.
static func accrue(p: Dictionary, now: float) -> Dictionary:
	var T := town(p)
	var last := float(T["last_tick"])
	var hours := clampf((now - last) / 3600.0, 0.0, float(econ()["offline_cap_h"]))
	T["last_tick"] = now
	if hours <= 0.0:
		return {"coin": 0, "hours": 0.0}
	var bank := float(T["bank"]) + float(rates(p)["coin_h"]) * hours
	var whole := int(floor(bank))
	T["bank"] = bank - whole
	T["coin"] = int(T["coin"]) + whole
	T["earned"]["idle"] = int(T["earned"].get("idle", 0)) + whole
	return {"coin": whole, "hours": hours}


## Treasury coin for a run's score (Progress.finish_deck_run), with the town's market and wonder bonus.
static func coin_from_run(p: Dictionary, score: int) -> int:
	return int(round(maxi(0, score) * float(econ()["coin_per_score"]) * (1.0 + float(rates(p)["run_bonus"]))))


static func add_coin(p: Dictionary, n: int) -> void:
	town(p)["coin"] = int(town(p)["coin"]) + n


# ------------------------------------------------------------------ eras
static func _age(stage: int) -> int:
	var AE: Array = data()["legacy"]["age_end"]
	for a in AE.size():
		if stage <= int(AE[a]):
			return a + 1
	return AE.size() + 1


## Whether era e's gate boss has been beaten in a run: any of its gate stages in journal.stages; for older saves, an
## army in journal.factions that proves it (one fought only later in the campaign than the gate's age, or the gate
## stage's own army when it fights nowhere else).
static func boss_beaten(p: Dictionary, e: int) -> bool:
	var b := _b(p)
	var E := era_def(e)
	var gate: Array = E["gate"]
	if gate.is_empty():
		return true
	var J: Dictionary = b.get("journal", {})
	var st: Dictionary = J.get("stages", {})
	for s in gate:
		if st.has(str(int(s))):
			return true
	var L: Dictionary = data()["legacy"]["fids"]
	for fid in J.get("factions", {}):
		if not L.has(fid):
			continue
		var m := int(L[fid]["min"])
		for s in gate:
			if _age(m) > _age(int(s)) or (m == int(s) and bool(L[fid]["single"])):
				return true
	return false


## Why the next era can't start: "" when it can; "max" (the last era), "boss" or "coin".
static func advance_check(p: Dictionary) -> String:
	var e := era_of(p) + 1
	if e >= eras().size():
		return "max"
	if not boss_beaten(p, e):
		return "boss"
	if int(town(p)["coin"]) < int(era_def(e)["milestone"]):
		return "coin"
	return ""


static func can_advance(p: Dictionary) -> bool:
	return advance_check(p) == ""


## Pays the milestone and moves to the next era: the land grows and every building is renovated into the new era's
## style (type and level kept).
static func advance(p: Dictionary) -> bool:
	if not can_advance(p):
		return false
	var T := town(p)
	var e := int(T["era"]) + 1
	T["coin"] = int(T["coin"]) - int(era_def(e)["milestone"])
	T["era"] = e
	for bld in T["buildings"]:
		bld["era"] = e
	return true


# ------------------------------------------------------------------ king power (weak by design)
## For battle: {era, guards (every unlocked era's guard), guard (the chosen one: {} without a barracks), barracks,
## abilities (unlocked), equipped (ability defs), slots, king {hp, dmg, hp_flat}}. Guard stats are flat: they never scale with stage.
static func power(p: Dictionary) -> Dictionary:
	var T := town(p)
	var era := int(T["era"])
	var guards: Array = []
	var abil: Array = []
	var hp := 0.0
	var dmg := 0.0
	for e in range(1, era + 1):
		var E := era_def(e)
		if E.get("guard") is Dictionary:
			var g: Dictionary = (E["guard"] as Dictionary).duplicate(true)
			g["era"] = e
			g["id"] = str(E["id"])
			guards.append(g)
		if E.get("ability") is Dictionary:
			var a: Dictionary = (E["ability"] as Dictionary).duplicate(true)
			a["era"] = e
			abil.append(a)
		hp += float(E["king"]["hp"])
		dmg += float(E["king"]["dmg"])
	var K: Dictionary = econ()["king"]
	var r := rates(p)
	hp = minf(float(K["hp_cap"]), hp + float(r["king_hp"]))
	dmg = minf(float(K["dmg_cap"]), dmg)
	var has_barracks := false
	for bld in T["buildings"]:
		if str(bld["type"]) == "barracks" and not bld.get("damaged", false):
			has_barracks = true
	var guard := {}
	if has_barracks and not guards.is_empty():
		guard = guards[-1]
		for g in guards:
			if str(g["id"]) == str(T["guard"]):
				guard = g
	var slots := ability_slots(p)
	var equipped: Array = []
	for id in T["equipped"]:
		for a in abil:
			if str(a["id"]) == str(id) and equipped.size() < slots:
				equipped.append(a)
	if equipped.is_empty() and not abil.is_empty():
		equipped.append(abil[-1])
	return {"era": era, "guards": guards, "guard": guard, "barracks": has_barracks, "abilities": abil, "equipped": equipped,
		"slots": slots, "king": {"hp": hp, "dmg": dmg, "hp_flat": float(T.get("king_hp_flat", 0.0))}}


static func ability_slots(p: Dictionary) -> int:
	var era := era_of(p)
	if era < 1:
		return 0
	return 2 if era >= int(econ()["second_slot_era"]) else 1


## Choose the guard to bring (an unlocked era's id).
static func set_guard(p: Dictionary, era_id: String) -> bool:
	for e in range(1, era_of(p) + 1):
		if str(era_def(e)["id"]) == era_id and era_def(e).get("guard") is Dictionary:
			town(p)["guard"] = era_id
			return true
	return false


## Equip 1-2 unlocked abilities (by id).
static func equip(p: Dictionary, ids: Array) -> bool:
	if ids.size() > ability_slots(p):
		return false
	var have := {}
	for e in range(1, era_of(p) + 1):
		if era_def(e).get("ability") is Dictionary:
			have[str(era_def(e)["ability"]["id"])] = true
	for id in ids:
		if not have.has(str(id)):
			return false
	town(p)["equipped"] = ids.duplicate()
	return true


# ------------------------------------------------------------------ defence raids
static func _rng(seed_: int) -> RandomNumberGenerator:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	return rng


static func _schedule(T: Dictionary, now: float) -> void:
	var R: Dictionary = data()["raids"]
	var iv: Array = R["interval_h"]
	T["next_raid"] = now + _rng(int(now) * 31 + int(T["uid"])).randf_range(float(iv[0]), float(iv[1])) * 3600.0


## Runs the raid clock. Returns the raid waiting to be fought ({} when none): {at, deadline, era, stage, troops}, plus
## skin (an art id) when one of the armies cut from the campaign raids instead of the era's own (every raids.cut_every
## raid, an army whose era has come: raids.cut).
## The first call (from era min_era on) schedules one; when it comes due a raid appears; a raid left unfought past its
## grace period is fought by the barracks garrison alone (a win only with a barracks), stored in town.last_raid.
static func next_raid(p: Dictionary, now: float) -> Dictionary:
	var T := town(p)
	var R: Dictionary = data()["raids"]
	var era := int(T["era"])
	if era < int(R["min_era"]):
		return {}
	if float(T["next_raid"]) <= 0.0:
		_schedule(T, now)
	if (T["raid"] as Dictionary).is_empty() and now >= float(T["next_raid"]):
		var tr: Array = R["troops"]
		T["raid"] = {"at": now, "deadline": now + float(R["grace_h"]) * 3600.0, "era": era,
			"stage": int(era_def(era)["gate"][0]), "troops": int(tr[0]) + int(tr[1]) * era}
		var art := cut_raider(p, now)
		if art > 0:
			T["raid"]["skin"] = art
	if not (T["raid"] as Dictionary).is_empty() and now > float(T["raid"]["deadline"]):
		var won: bool = power(p)["barracks"] or not bool(R["auto_win_needs_barracks"])
		var res := raid_result(p, won, now)
		res["auto"] = true
		T["last_raid"] = res
		return {}
	return T["raid"]


## The art id of a cut army (CampaignAges.endless_skins) to lead the next raid, 0 for the era's own army: every
## raids.cut_every-th raid, one whose era (raids.cut) the town has reached.
static func cut_raider(p: Dictionary, now: float) -> int:
	var T := town(p)
	var R: Dictionary = data()["raids"]
	var every := int(R.get("cut_every", 0))
	var n := int(T["raids_won"]) + int(T["raids_lost"]) + 1
	if every <= 0 or n % every != 0:
		return 0
	var C: Dictionary = R.get("cut", {})
	var pool: Array = []
	for k in C:
		if int(C[k]) <= int(T["era"]):
			pool.append(int(k))
	if pool.is_empty():
		return 0
	pool.sort()
	return int(pool[_rng(int(now) * 7 + int(T["uid"])).randi() % pool.size()])


## Settles the current raid. A win pays coin; a loss damages one building (it earns nothing until repaired).
## Returns {won, coin} or {won, damaged (id), fee}.
static func raid_result(p: Dictionary, won: bool, now: float) -> Dictionary:
	var T := town(p)
	var R: Dictionary = data()["raids"]
	var era := int(T["era"])
	var out := {"won": won}
	if won:
		var rw: Array = R["reward"]
		var c := int(round(float(rw[0]) * float(rw[1]) * cost_mult(era)))
		T["coin"] = int(T["coin"]) + c
		T["raids_won"] = int(T["raids_won"]) + 1
		T["earned"]["raids"] = int(T["earned"].get("raids", 0)) + c
		out["coin"] = c
	else:
		T["raids_lost"] = int(T["raids_lost"]) + 1
		var pool: Array = []
		for bld in T["buildings"]:
			if not bld.get("damaged", false) and not str(bld["type"]) in ["road", "hero_monument", "decor"]:
				pool.append(bld)
		if not pool.is_empty():
			var hit: Dictionary = pool[_rng(int(now) + 7).randi() % pool.size()]
			hit["damaged"] = true
			out["damaged"] = int(hit["id"])
			out["fee"] = repair_cost(p, hit)
	T["raid"] = {}
	_schedule(T, now)
	return out


static func repair_cost(p: Dictionary, bld: Dictionary) -> int:
	var D := type_def(str(bld["type"]))
	var c := float(D["cost"][int(bld["level"]) - 1])
	if c <= 0.0:
		c = float(D["cost"][maxi(0, int(bld["level"]) - 2)]) if int(bld["level"]) > 1 else 50.0
	return maxi(1, int(round(c * cost_mult(era_of(p)) * float(data()["raids"]["repair"]))))


static func repair(p: Dictionary, id: int) -> bool:
	var bld := find(p, id)
	if bld.is_empty() or not bld.get("damaged", false):
		return false
	var c := repair_cost(p, bld)
	var T := town(p)
	if int(T["coin"]) < c:
		return false
	T["coin"] = int(T["coin"]) - c
	bld["damaged"] = false
	return true


# ------------------------------------------------------------------ the run report, heroes and the binder
## What a finished run means for the town: {waves, bosses, score, won, stages [conquered], cards [{card, kills}]}
## (cards: every company fielded, halves of a split stack merged, most kills first).
static func run_report(run: DeckRun, score: int) -> Dictionary:
	var waves := run.claimed.size()
	var bosses := 0
	for w in run.claimed:
		if str(run.wave_def(int(w))["boss"]) != "":
			bosses += 1
	var merged := {}
	var order: Array = []
	for sid in run.roster_log:
		var L: Dictionary = run.roster_log[sid]
		var c: Dictionary = L["card"]
		var k := "%s|%s|%d|%s|%d" % [c.get("src", ""), c.get("id", ""), int(c.get("u", 0)), c.get("r", ""), int(c.get("skin", 0))]
		if not merged.has(k):
			merged[k] = {"card": c, "kills": 0}
			order.append(k)
		merged[k]["kills"] = int(merged[k]["kills"]) + int(L["kills"])
	var cards: Array = []
	for k in order:
		cards.append(merged[k])
	cards.sort_custom(func(x, y): return int(x["kills"]) > int(y["kills"]))
	var stages: Array = run.conquered.keys()
	stages.sort()
	return {"waves": waves, "bosses": bosses, "score": score, "won": run.won_run, "stages": stages, "cards": cards}


static func is_decent(report: Dictionary) -> bool:
	var H: Dictionary = data()["heroes"]
	return int(report.get("waves", 0)) >= int(H["min_waves"]) or int(report.get("bosses", 0)) >= int(H["min_bosses"])


## The hero offer of a run: its top-killing card ({card, kills}), only after a decent run; {} otherwise.
static func hero_candidate(report: Dictionary) -> Dictionary:
	if not is_decent(report):
		return {}
	var best := {}
	for e in report.get("cards", []):
		if int(e["kills"]) > 0 and (best.is_empty() or int(e["kills"]) > int(best["kills"])):
			best = e
	return {"card": best["card"], "kills": int(best["kills"])} if not best.is_empty() else {}


static func _add_hero(b: Dictionary, T: Dictionary, card: Dictionary, kills: int, run: int, name: String = "") -> Dictionary:
	var H: Array = b["heroes_v2"]
	var sid := slot_id(card)
	for h in H:
		if slot_id(h["card"]) == sid and sid != "":
			h["honours"] = int(h.get("honours", 1)) + 1
			h["kills"] = maxi(int(h["kills"]), kills)
			if RAR.find(str(card.get("r", ""))) > RAR.find(str(h["card"].get("r", ""))):
				h["card"] = card.duplicate(true)
			return h
	var id := 1
	for h in H:
		id = maxi(id, int(h["id"]) + 1)
	var hero := {"id": id, "card": card.duplicate(true), "kills": kills, "run": run, "name": name, "honours": 1}
	H.append(hero)
	(T["items"] as Array).append({"type": "hero_monument", "hero": id})
	return hero


## Accept a hero card (default: the pending offer). It joins the hero collection (a second copy of the same card adds
## an honour instead), a monument for it goes into the build menu, and it fills its binder slot.
static func accept_hero(p: Dictionary, card: Dictionary = {}) -> Dictionary:
	var b := _b(p)
	var T := town(p)
	var offer: Dictionary = T.get("hero_offer", {})
	var kills := 0
	if card.is_empty():
		if offer.is_empty():
			return {}
		card = offer["card"]
		kills = int(offer.get("kills", 0))
	elif not offer.is_empty() and slot_id(offer["card"]) == slot_id(card):
		kills = int(offer.get("kills", 0))
	var hero := _add_hero(b, T, card, kills, int(b.get("runs", 0)))
	T["hero_offer"] = {}
	binder_add(p, card)
	return hero


static func decline_hero(p: Dictionary) -> void:
	town(p)["hero_offer"] = {}


## A card's binder slot: "recruit:<id>", "monster:<id>", "commander:<army>@<stage>", "faction:<army>:<unit>";
## "" for cards the binder doesn't collect.
static func slot_id(card: Dictionary) -> String:
	var src := str(card.get("src", ""))
	var id := str(card.get("id", ""))
	match src:
		"recruit", "monster":
			return "%s:%s" % [src, id]
		"faction":
			# a captured unit fills its army's page whatever stage it was taken at
			return "faction:%s:%d" % [id, int(card.get("u", 0))]
		"commander":
			var st := int(card.get("skin", card.get("stage", 0)))
			if st <= 0:
				st = int(data()["binder"]["boss_fid_stage"].get(id, 0))
			if st <= 0:
				return ""
			return "commander:%s@%d" % [id, st]  # each boss has its own slot
	return ""


static func pages() -> Array:
	return data()["binder"]["pages"]


static func page_of(slot: String) -> String:
	data()
	return str(_slot_page.get(slot, ""))


static func page_def(page_id: String) -> Dictionary:
	for P in pages():
		if str(P["id"]) == page_id:
			return P
	return {}


## {have, total, complete, claimed, reward}.
static func page_progress(p: Dictionary, page_id: String) -> Dictionary:
	var P := page_def(page_id)
	var B: Dictionary = _b(p)["binder_v2"]
	var have := 0
	for s in P.get("slots", []):
		if B["slots"].has(str(s)):
			have += 1
	var total: int = (P.get("slots", []) as Array).size()
	return {"have": have, "total": total, "complete": total > 0 and have == total, "claimed": B["claimed"].has(page_id),
		"reward": int(P.get("reward", {}).get("coin", 0))}


## Pays a completed page's reward once. Returns the coin (0 when not complete or already paid).
static func claim_page(p: Dictionary, page_id: String) -> int:
	var pr := page_progress(p, page_id)
	if not pr["complete"] or pr["claimed"]:
		return 0
	_b(p)["binder_v2"]["claimed"][page_id] = true
	add_coin(p, int(pr["reward"]))
	town(p)["earned"]["binder"] = int(town(p)["earned"].get("binder", 0)) + int(pr["reward"])
	return int(pr["reward"])


## Every binder slot a card fills: its slot_id, and for a Warband soldier (src "monster") that the recruit pool also
## lists, its "recruit:<id>" slot on the Recruits page too (so both pages can be completed).
static func slot_ids(card: Dictionary) -> Array:
	var out: Array = []
	var s := slot_id(card)
	if s != "" and page_of(s) != "":
		out.append(s)
	if str(card.get("src", "")) == "monster":
		var rs := "recruit:%s" % str(card.get("id", ""))
		if page_of(rs) != "":
			out.append(rs)
	return out


## Puts a card in the binder (every slot it fills: slot_ids). Returns {slot, new, page, coin} for its first slot, with
## new true if any slot was new and coin summed over the pages it completed; "slots" lists the new ones.
static func binder_add(p: Dictionary, card: Dictionary) -> Dictionary:
	var ids := slot_ids(card)
	if ids.is_empty():
		return {"slot": slot_id(card), "new": false, "page": "", "coin": 0, "slots": []}
	var B: Dictionary = _b(p)["binder_v2"]
	var fresh_slots: Array = []
	var coin := 0
	for s in ids:
		var is_new: bool = not B["slots"].has(s)
		var e: Dictionary = B["slots"].get(s, {"n": 0, "best": ""})
		e["n"] = int(e["n"]) + 1
		if RAR.find(str(card.get("r", ""))) > RAR.find(str(e["best"])):
			e["best"] = str(card.get("r", ""))
		if str(card.get("fin", "")) != "":
			e["fin"] = str(card["fin"])
		# honours (CardFinish): the pocket shows the highest-tier copy you hold
		if CardFinish.honoured(card) and CardFinish.TIERS.find(CardFinish.tier(card)) >= CardFinish.TIERS.find(CardFinish.tier(e)):
			e["hon"] = CardFinish.surface(card)
			e["val"] = CardFinish.is_valour(card)
		B["slots"][s] = e
		if is_new:
			fresh_slots.append(s)
			coin += claim_page(p, page_of(s))
	return {"slot": ids[0], "new": not fresh_slots.is_empty(), "page": page_of(ids[0]), "coin": coin, "slots": fresh_slots}


## Everything a finished run gives the town (called by Progress.finish_deck_run): records the conquered stages in the
## journal, pays coin for the score, puts every fielded card in the binder and offers a hero after a decent run.
## Returns {coin, binder_new [slots], pages_coin, hero_offer}.
static func on_run_end(p: Dictionary, report: Dictionary, now: float) -> Dictionary:
	var b := _b(p)
	ensure(p, now)
	var T := town(p)
	var J: Dictionary = b["journal"]
	for w in report.get("stages", []):
		J["stages"][str(int(w))] = int(J["stages"].get(str(int(w)), 0)) + 1
	var coin := coin_from_run(p, int(report.get("score", 0)))
	add_coin(p, coin)
	T["earned"]["runs"] = int(T["earned"].get("runs", 0)) + coin
	var fresh_slots: Array = []
	var pages_coin := 0
	for e in report.get("cards", []):
		var r := binder_add(p, e["card"])
		fresh_slots.append_array(r["slots"])
		pages_coin += int(r["coin"])
	var offer := hero_candidate(report)
	if not offer.is_empty():
		offer["run"] = int(b.get("runs", 0))
		T["hero_offer"] = offer
	return {"coin": coin, "binder_new": fresh_slots, "pages_coin": pages_coin, "hero_offer": offer}


# ------------------------------------------------------------------ conquered folk
## The armies you beat come to live in the town: tiny walkers of their units (assets/gen/town/folk.json, from the art
## pipeline; missing or partial data just means fewer of them). A stage's army joins when that stage is in
## journal.stages, and a whole era's armies join once its gate boss is beaten (boss_beaten): every stage after the
## previous era's last gate stage up to this era's last one. Older saves count each army in journal.factions.
const FOLK_PATH := "res://assets/gen/town/folk.json"
const FOLK_CAP := 30

static var _folk: Variant = null
static var _fid_stages := {}


static func folk_data() -> Dictionary:
	if _folk == null:
		var j: Variant = null
		if FileAccess.file_exists(FOLK_PATH):
			j = JSON.parse_string(FileAccess.get_file_as_string(FOLK_PATH))
		_folk = j if j is Dictionary else {}
	return _folk


## Replaces the folk data (tests and previews); {} means none, null re-reads the file.
static func set_folk_data(d: Variant) -> void:
	_folk = d


static func folk_unit(key: String) -> Dictionary:
	return (folk_data().get("units", {}) as Dictionary).get(key, {})


## The stages an era's conquest brings in: (the previous era's last gate stage, this era's last gate stage].
static func era_stages(e: int) -> Array:
	var gate: Array = era_def(e)["gate"]
	if e <= 0 or gate.is_empty():
		return []
	var lo := 0
	for i in range(e - 1, 0, -1):
		var g: Array = era_def(i)["gate"]
		if not g.is_empty():
			lo = int(g.max())
			break
	return range(lo + 1, int(gate.max()) + 1)


static func _stages_of_fid(fid: String) -> Array:
	if _fid_stages.is_empty():
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://data/deck/campaign.json")) \
			if FileAccess.file_exists("res://data/deck/campaign.json") else null
		var W: Dictionary = j.get("waves", {}) if j is Dictionary else {}
		for s in W:
			var f := str((W[s] as Dictionary).get("fid", ""))
			if not _fid_stages.has(f):
				_fid_stages[f] = []
			_fid_stages[f].append(int(s))
		_fid_stages[""] = []
	return _fid_stages.get(fid, [])


## Every conquered stage, ascending: the journal's stages, older saves' factions, and whole eras with a beaten gate boss.
## (The folk data keys on art ids: folk_pool maps each stage to its army's.)
static func folk_stages(p: Dictionary) -> Array:
	var J: Dictionary = _b(p).get("journal", {})
	var seen := {}
	for s in J.get("stages", {}):
		seen[int(s)] = true
	for fid in J.get("factions", {}):
		for s in _stages_of_fid(str(fid)):
			seen[int(s)] = true
	for e in range(1, eras().size()):
		if boss_beaten(p, e):
			for s in era_stages(e):
				seen[int(s)] = true
	var out := seen.keys()
	out.sort()
	return out


## The folk unit keys unlocked by conquest, in stage order (only units the folk data has).
static func folk_pool(p: Dictionary) -> Array:
	var F := folk_data()
	var S: Dictionary = F.get("stages", {})
	var U: Dictionary = F.get("units", {})
	var by_stage := {}
	for k in U:
		var st := str(int(U[k].get("stage", 0)))
		if not by_stage.has(st):
			by_stage[st] = []
		by_stage[st].append(str(k))
	var out: Array = []
	var FA: Dictionary = data().get("folk_alias", {})
	for s in folk_stages(p):
		var art := CampaignAges.skin_of(int(s))  # the folk data is keyed by art id
		if not S.has(str(art)) and not by_stage.has(str(art)) and FA.has(str(art)):
			art = int(FA[str(art)])  # an army without folk of its own yet (the Age of Myth: Camelot's)
		var keys: Array = S.get(str(art), by_stage.get(str(art), []))
		for k in keys:
			if U.has(str(k)) and not out.has(str(k)):
				out.append(str(k))
	return out


## The armies (art ids: CampaignAges) among the unlocked folk.
static func folk_armies(p: Dictionary) -> Array:
	var out: Array = []
	for k in folk_pool(p):
		var s := int(folk_unit(k).get("stage", 0))
		if not out.has(s):
			out.append(s)
	return out


## How many conquered-army walkers the town shows, besides its own residents: two per army plus one per ten people,
## at least four once any army has come, at most FOLK_CAP.
static func folk_count(p: Dictionary) -> int:
	var armies := folk_armies(p).size()
	if armies == 0:
		return 0
	return clampi(2 * armies + int(rates(p)["pop"]) / 10, 4, FOLK_CAP)


## Armies (stages) that have come since the town last showed its arrivals (town.folk_seen).
static func folk_new(p: Dictionary) -> Array:
	var seen: Array = town(p).get("folk_seen", [])
	var out: Array = []
	for s in folk_armies(p):
		if not seen.has(s) and not seen.has(float(s)):
			out.append(s)
	return out


static func folk_mark_seen(p: Dictionary) -> void:
	town(p)["folk_seen"] = folk_armies(p)


## A folk walker's tap tag: "Kushite Archer · from the Kingdom of Kush (wave 9)".
static func folk_tag(key: String) -> String:
	var U := folk_unit(key)
	if U.is_empty():
		return ""
	var army := str(U.get("army", ""))
	if army != "" and not army.to_lower().begins_with("the "):
		army = "the " + army
	var s := "%s · from %s" % [str(U.get("name", key)), army] if army != "" else str(U.get("name", key))
	var st := CampaignAges.stage_of_skin(int(U.get("stage", 0)))  # the folk record the army's art id
	if st > 0:
		s += " (wave %d)" % st
	return s
