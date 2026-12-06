class_name BinderRules
extends RefCounted
## The Binder's rules (no nodes): every collectible card has a slot on one page of data/deck/binder.json
## (tools/build_binder.py). The collection carries over between runs and lives in profile["bpa"]["binder_v2"]
## ({slots: {slot id: {n, best, fin, hon, val, rs, fs, vo}}, layout}). Every card also has its variants (variants()):
## each rarity it can come in, each honour finish and Valour; rs/fs/vo record the ones held (cosmetic: nothing counts
## them toward a bonus). Every function takes the profile or its "bpa" dictionary.

const PATH := "res://data/deck/binder.json"
const RAR := ["common", "uncommon", "rare", "epic", "legendary", "mythic", "secret"]
const ROM := ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
## Renamed army ids: old id -> new id. migrate() rewrites them wherever a profile keeps an army id (journal.factions,
## binder_v2 slot ids), so progress made under the old name is kept.
const FID_ALIASES := {"nazi_german_army": "german_wehrmacht"}

static var _data := {}
static var _slot_page := {}


static func data() -> Dictionary:
	if _data.is_empty():
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(PATH))
		_data = j if j is Dictionary else {}
		_slot_page.clear()
		for P in _data.get("pages", []):
			for s in P["slots"]:
				_slot_page[str(s)] = str(P["id"])
	return _data


static func _b(p: Dictionary) -> Dictionary:
	return p["bpa"] if p.has("bpa") and p["bpa"] is Dictionary else p


# ------------------------------------------------------------------ save migration
## Fills the binder's defaults and brings an older save's collection up to date (Progress.ensure, every load):
## renamed army ids, then the era roster's slot layout. Idempotent.
static func migrate(p: Dictionary) -> void:
	var b := _b(p)
	if not b.has("journal") or not (b["journal"] is Dictionary):
		b["journal"] = {}
	for k in ["stages", "factions"]:
		if not b["journal"].has(k):
			b["journal"][k] = {}
	if not b.has("binder_v2") or not (b["binder_v2"] is Dictionary):
		b["binder_v2"] = {"slots": {}}
	if not (b["binder_v2"].get("slots", null) is Dictionary):
		b["binder_v2"]["slots"] = {}
	_alias_fids(b)
	_binder_v3(b)


## Rewrites renamed army ids (FID_ALIASES) in the keys of journal.factions and binder_v2 slots. Idempotent.
static func _alias_fids(b: Dictionary) -> void:
	var J: Dictionary = b["journal"]
	if J.get("factions", {}) is Dictionary:
		J["factions"] = _alias_keys(J["factions"], true)
	var B: Dictionary = b["binder_v2"]
	B["slots"] = _alias_keys(B["slots"], false)


## The era roster's binder (v0.0.85): old recruit slots move to the troop that took them over (binder.json
## rec_aliases; retired cards keep their slot on the Retired page) and captured units' slots drop their stage
## ("faction:<army>:<u>", one page per army). Idempotent (binder_v2.layout).
static func _binder_v3(b: Dictionary) -> void:
	var B: Dictionary = b["binder_v2"]
	if int(B.get("layout", 0)) >= 3:
		return
	var AL: Dictionary = data().get("rec_aliases", {})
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
	B["layout"] = 3


static func _slot_v3(k: String, AL: Dictionary) -> String:
	if k.begins_with("recruit:"):
		var id := k.substr(8)
		if AL.has(id) and page_of(k) == "":
			return "recruit:" + str(AL[id])
	elif k.begins_with("faction:") and k.contains("@"):
		return k.get_slice("@", 0)
	return k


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


## s with every renamed id replaced, as a whole id or as a part of a slot id ("faction:<id>:..", "commander:<id>@..").
static func _alias_str(s: String) -> String:
	for old in FID_ALIASES:
		if s == old:
			return FID_ALIASES[old]
		for sep in [":", "@"]:
			s = s.replace(":" + old + sep, ":" + FID_ALIASES[old] + sep)
			if s.begins_with(old + sep):
				s = FID_ALIASES[old] + s.substr(old.length())
	return s


# ------------------------------------------------------------------ slots and pages
## A card's binder slot: "recruit:<id>", "monster:<id>", "commander:<army>@<art id>", "faction:<army>:<unit>";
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
				st = int(data()["boss_fid_stage"].get(id, 0))
			if st <= 0:
				return ""
			return "commander:%s@%d" % [id, st]  # each boss has its own slot
	return ""


static func pages() -> Array:
	return data()["pages"]


static func page_of(slot: String) -> String:
	data()
	return str(_slot_page.get(slot, ""))


static func page_def(page_id: String) -> Dictionary:
	for P in pages():
		if str(P["id"]) == page_id:
			return P
	return {}


## {have, total, complete}.
static func page_progress(p: Dictionary, page_id: String) -> Dictionary:
	var P := page_def(page_id)
	var B: Dictionary = _b(p)["binder_v2"]
	var have := 0
	for s in P.get("slots", []):
		if B["slots"].has(str(s)):
			have += 1
	var total: int = (P.get("slots", []) as Array).size()
	return {"have": have, "total": total, "complete": total > 0 and have == total}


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


## Puts a card in the binder (every slot it fills: slot_ids). Returns {slot, new, page, slots} for its first slot, with
## new true if any slot was new; "slots" lists the new ones and "completed" the pages it completed.
static func add(p: Dictionary, card: Dictionary) -> Dictionary:
	var ids := slot_ids(card)
	if ids.is_empty():
		return {"slot": slot_id(card), "new": false, "page": "", "slots": [], "completed": []}
	var B: Dictionary = _b(p)["binder_v2"]
	var fresh_slots: Array = []
	var completed: Array = []
	for s in ids:
		var is_new: bool = not B["slots"].has(s)
		var e: Dictionary = B["slots"].get(s, {"n": 0, "best": ""})
		e["n"] = int(e["n"]) + 1
		if RAR.find(str(card.get("r", ""))) > RAR.find(str(e["best"])):
			e["best"] = str(card.get("r", ""))
		if str(card.get("fin", "")) != "":
			e["fin"] = str(card["fin"])
		# the variants held (the Binder's rarity and honour sets; cosmetic): rs rarities, fs finishes, vo Valour
		_remember(e, "rs", str(card.get("r", "")))
		_remember(e, "fs", CardFinish.surface(card))
		if CardFinish.is_valour(card):
			e["vo"] = true
		# honours (CardFinish): the pocket shows the highest-tier copy you hold
		if CardFinish.honoured(card) and CardFinish.TIERS.find(CardFinish.tier(card)) >= CardFinish.TIERS.find(CardFinish.tier(e)):
			e["hon"] = CardFinish.surface(card)
			e["val"] = CardFinish.is_valour(card)
		B["slots"][s] = e
		if is_new:
			fresh_slots.append(s)
			if page_progress(p, page_of(s))["complete"]:
				completed.append(page_of(s))
	return {"slot": ids[0], "new": not fresh_slots.is_empty(), "page": page_of(ids[0]), "slots": fresh_slots, "completed": completed}


## What a finished run leaves behind (Progress.finish_deck_run): its conquered stages in the journal and every company
## it fielded in the binder (DeckRun.roster_log). Returns {binder_new [slots], pages [completed page ids]}.
static func record_run(p: Dictionary, run: DeckRun) -> Dictionary:
	var b := _b(p)
	migrate(b)
	var J: Dictionary = b["journal"]
	for w in run.conquered:
		J["stages"][str(int(w))] = int(J["stages"].get(str(int(w)), 0)) + 1
	var fresh_slots: Array = []
	var done: Array = []
	for sid in run.roster_log:
		var r := add(p, run.roster_log[sid]["card"])
		fresh_slots.append_array(r["slots"])
		done.append_array(r["completed"])
	return {"binder_new": fresh_slots, "pages": done}


## Cards collected over the whole binder: (have, total).
static func total(p: Dictionary) -> Vector2i:
	var have := 0
	var all := 0
	for P in pages():
		var pr := page_progress(p, str(P["id"]))
		have += int(pr["have"])
		all += int(pr["total"])
	return Vector2i(have, all)


# ------------------------------------------------------------------ the collection bonus
## Collecting makes the army stronger: each age's set (a "troops" page) gives that age's troops a permanent bonus to
## HP and attack in every run: +1% for every quarter of the set collected, +5% for the whole set.
const SET_STEP_PCT := 1
const SET_FULL_PCT := 5


## The bonus (in %) an age's set gives its troops, from its progress {have, total}.
static func set_bonus_pct(pr: Dictionary) -> int:
	var total := int(pr.get("total", 0))
	if total <= 0:
		return 0
	if int(pr.get("have", 0)) >= total:
		return SET_FULL_PCT
	return SET_STEP_PCT * int(floor(4.0 * int(pr.get("have", 0)) / total))


## Every age's bonus: {troops page id: %}, only the ages that give one (a fresh save: {}).
static func collection_bonus(p: Dictionary) -> Dictionary:
	var out := {}
	if not (_b(p).get("binder_v2", null) is Dictionary):
		return out
	for P in pages():
		if str(P.get("kind", "")) != "troops":
			continue
		var pct := set_bonus_pct(page_progress(p, str(P["id"])))
		if pct > 0:
			out[str(P["id"])] = pct
	return out


## The age set (troops page id) a card belongs to, "" if none (captured units, commanders).
static func age_page(card: Dictionary) -> String:
	for s in slot_ids(card):
		var pid := page_of(str(s))
		if str(page_def(pid).get("kind", "")) == "troops":
			return pid
	return ""


## The bonus (in %) a collection (collection_bonus) gives this card.
static func card_bonus_pct(bonus: Dictionary, card: Dictionary) -> int:
	if bonus.is_empty():
		return 0
	return int(bonus.get(age_page(card), 0))


## An age set's short name: "Age I" from "Age I: Ancient Legends".
static func age_name(page_id: String) -> String:
	return str(page_def(page_id).get("name", page_id)).get_slice(":", 0).strip_edges()


# ------------------------------------------------------------------ variants (cosmetic)
## The second collection: every way a card can come out of a pack. A troop of the recruit pool comes in its own rarity
## and every one above it (a booster rolls the rarity, the troop's own is its floor: DeckRun._offer); a captured unit in
## any rarity (its army's pack rolls the pack's odds, the boss's pack Rare and up); a boss only as Legendary. Then every
## honour finish whose band its rarities reach (CardFinish.band_of: a boss's too), and Valour for a Rare-or-better card
## that isn't a boss (CardFinish.roll_pack). Retired cards no longer drop: their variants are the ones you hold.
## Each variant: {k: "r" (rarity) | "f" (finish) | "v" (Valour), id, name, hint (where it drops); a finish adds tier}.
static func variants(db: DataDB, p: Dictionary, slot: String) -> Array:
	var e: Dictionary = _entry(p, slot)
	var src := slot.get_slice(":", 0)
	var out: Array = []
	if page_of(slot) == "retired" or src == "monster":
		var gone := "Retired: no longer drops."
		var rs: Array = held(e, "r")
		if rs.is_empty():
			rs = [str(db.deck_rec["units"].get(slot.get_slice(":", 1), {}).get("r", "common"))]
		for r in RAR:
			if rs.has(r):
				out.append({"k": "r", "id": r, "name": str(r).capitalize(), "hint": gone})
		for f in _fin_order():
			if held(e, "f").has(f):
				out.append(_fin_variant(f, gone))
		if not held(e, "v").is_empty():
			out.append({"k": "v", "id": "valour", "name": "Valour", "hint": gone})
		return out
	var lo := 0
	var hi := RAR.size() - 1
	var where := ""
	var army := str(page_def(page_of(slot)).get("name", ""))
	match src:
		"recruit":
			var U: Dictionary = db.deck_rec["units"].get(slot.get_slice(":", 1), {})
			lo = maxi(0, RAR.find(str(U.get("r", "common"))))
			where = "Age %s boosters" % ROM[clampi(int(U.get("age", 0)), 0, 10)]
		"faction":
			where = "The %s pack, when you beat them" % army
		"commander":
			lo = RAR.find("legendary")
			hi = lo
			where = "The %s boss pack, when you beat their leader" % army
	# a copy held outside the usual range (an older save, a preview) still counts as a variant
	for r in held(e, "r"):
		if RAR.find(r) >= 0:
			lo = mini(lo, RAR.find(r))
			hi = maxi(hi, RAR.find(r))
	for i in range(lo, hi + 1):
		var h := where
		if src == "recruit" and i >= 2:
			h += " · surest in a %s" % str(PackTier.TIERS[mini(i, PackTier.TIERS.size() - 1)]["name"])
		elif src == "faction" and i >= 2:
			h += " (or their boss pack)"
		out.append({"k": "r", "id": RAR[i], "name": str(RAR[i]).capitalize(), "hint": h + "."})
	var band := CardFinish.band_of(RAR[hi])
	var D := CardFinish.data()
	var bands: Array = D.get("bands", [])
	for f in _fin_order():
		var fb := bands.find(str(D["finishes"][f]["band"]))
		if band >= 0 and fb >= 0 and fb <= band:
			out.append(_fin_variant(f, "A finish on a %s or better card, from any pack (%s)." % [str(bands[fb]).capitalize(),
				str(D["tiers"][str(D["finishes"][f]["tier"])]["name"])]))
	if (hi >= 2 and src != "commander") or not held(e, "v").is_empty():
		out.append({"k": "v", "id": "valour", "name": "Valour",
			"hint": "1 pack in %d: on its rarest Rare or better card." % int(D.get("valour", {}).get("odds", 15))})
	return out


## Whether a binder pocket (its entry; {} when empty) holds a variant.
static func holds(e: Dictionary, v: Dictionary) -> bool:
	return held(e, str(v["k"])).has(str(v["id"]))


## The variants of one kind ("r", "f" or "v") a pocket holds; older saves only kept the best copy (best, hon, val).
static func held(e: Dictionary, k: String) -> Array:
	var out: Array = []
	match k:
		"r":
			out = (e.get("rs", []) as Array).duplicate()
			if str(e.get("best", "")) != "" and not out.has(str(e["best"])):
				out.append(str(e["best"]))
		"f":
			out = (e.get("fs", []) as Array).duplicate()
			var h := CardFinish.surface(e)
			if h != "" and not out.has(h):
				out.append(h)
		"v":
			if bool(e.get("vo", false)) or CardFinish.is_valour(e):
				out = ["valour"]
	return out


## A card's variants held and possible: (have, total).
static func variant_count(db: DataDB, p: Dictionary, slot: String) -> Vector2i:
	var e := _entry(p, slot)
	var V := variants(db, p, slot)
	var have := 0
	for v in V:
		if holds(e, v):
			have += 1
	return Vector2i(have, V.size())


## A page's variants held and possible: (have, total).
static func page_variants(db: DataDB, p: Dictionary, page_id: String) -> Vector2i:
	var out := Vector2i.ZERO
	for s in page_def(page_id).get("slots", []):
		out += variant_count(db, p, str(s))
	return out


## Every variant in the binder: (have, total).
static func total_variants(db: DataDB, p: Dictionary) -> Vector2i:
	var out := Vector2i.ZERO
	for P in pages():
		out += page_variants(db, p, str(P["id"]))
	return out


## A slot's pocket in the profile ({} when empty).
static func entry(p: Dictionary, slot: String) -> Dictionary:
	return _entry(p, slot)


static func _entry(p: Dictionary, slot: String) -> Dictionary:
	var B: Variant = _b(p).get("binder_v2", {})
	if not (B is Dictionary) or not ((B as Dictionary).get("slots", null) is Dictionary):
		return {}
	var e: Variant = B["slots"].get(slot, {})
	return e if e is Dictionary else {}


static func _remember(e: Dictionary, k: String, id: String) -> void:
	if id == "":
		return
	var L: Array = e.get(k, [])
	if not L.has(id):
		L.append(id)
	e[k] = L


## The honour finishes in the order the binder shows them: by tier, then by id.
static func _fin_order() -> Array:
	var D := CardFinish.data()
	var ids: Array = (D.get("finishes", {}) as Dictionary).keys()
	ids.sort_custom(func(a, b):
		var ra: int = CardFinish.TIERS.find(str(D["finishes"][a]["tier"]))
		var rb: int = CardFinish.TIERS.find(str(D["finishes"][b]["tier"]))
		return ra < rb if ra != rb else str(a) < str(b))
	return ids


static func _fin_variant(f: String, hint: String) -> Dictionary:
	var F: Dictionary = CardFinish.data()["finishes"][f]
	return {"k": "f", "id": f, "name": str(F["name"]), "tier": str(F["tier"]), "hint": hint}
