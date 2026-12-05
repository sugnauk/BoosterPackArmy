class_name CardFinish
extends RefCounted
## Honours: the finishes a card can come out of a pack with (data/deck/finishes.json, tools/gen_honours.py).
## A card keeps them in its dictionary:
##   "hon"   its surface finish: "" (Standard) or one of the finish ids (holo, reverse, cracked, etched, frost, fire,
##           fullart, altart, scarred, rainbow, starfield, gold). One surface per card; cosmetic.
##   "val"   true for a Valour card: +20% ATK and HP and a second ability, the Valour Order. Stacks with a Bronze
##           Honour surface (the card then wears the Valour frame and the surface's foil).
##   "marks" collector marks, one of each: first_muster, royal_seal, numbered (with "num", 1-150), champion.
## The tier a card shows (Standard, Bronze Honour, Valour, Renown, Glory, Immortal) follows from those. Cards with any
## honour wear the art-first face (CardFace); Standard cards keep the classic one (DeckCardView).
## The older "fin" field (the Town's holo and foil) is a different thing and is left alone.

const TIERS := ["standard", "bronze", "valour", "renown", "glory", "immortal"]
const PATH := "res://data/deck/finishes.json"
static var _db: Dictionary = {}


static func data() -> Dictionary:
	if _db.is_empty():
		var f := FileAccess.open(PATH, FileAccess.READ)
		if f:
			_db = JSON.parse_string(f.get_as_text())
	return _db


static func surface(c: Dictionary) -> String:
	var h := str(c.get("hon", ""))
	return h if (data().get("finishes", {}) as Dictionary).has(h) else ""


static func is_valour(c: Dictionary) -> bool:
	return bool(c.get("val", false))


static func honoured(c: Dictionary) -> bool:
	return surface(c) != "" or is_valour(c)


## The tier a card shows: its surface's tier, raised to Valour when it has Valour and a Bronze (or no) surface.
static func tier(c: Dictionary) -> String:
	var s := surface(c)
	var t := "standard" if s == "" else str(data()["finishes"][s]["tier"])
	if is_valour(c) and TIERS.find(t) < TIERS.find("valour"):
		t = "valour"
	return t


static func finish_name(c: Dictionary) -> String:
	var s := surface(c)
	return "" if s == "" else str(data()["finishes"][s]["name"])


## The shader mode of the card's surface (shaders/card_face.gdshader), 0 for none.
static func mode(c: Dictionary) -> int:
	var s := surface(c)
	return 0 if s == "" else int(data()["finishes"][s]["mode"])


## A short label for lists and tooltips: "Valour · Fire", "Gold", "".
static func label(c: Dictionary) -> String:
	var parts: Array = []
	if is_valour(c):
		parts.append("Valour")
	if surface(c) != "":
		parts.append(finish_name(c))
	if has_mark(c, "champion"):
		parts.append("Champion")
	return " · ".join(parts)


static func valour_mult() -> float:
	return float(data().get("valour", {}).get("mult", 1.2))


## Valour's second ability as an effect the battle already knows (a buff aura), for DeckCards.stats().
static func valour_fx() -> Dictionary:
	return (data().get("valour", {}).get("fx", {}) as Dictionary).duplicate(true)


## The lowest rarity (DeckCards.RAR index) a pack may give a tier: Valour and Renown (full art, alt art) Rare, Glory Epic,
## Immortal Legendary.
const TIER_FLOOR := {"standard": 0, "bronze": 0, "valour": 2, "renown": 2, "glory": 3, "immortal": 4}


static func floor_of(t: String) -> int:
	return int(TIER_FLOOR.get(t, 0))


## One of the highest-rarity cards in cards, random among ties.
static func _rarest(cards: Array, rng: RandomNumberGenerator) -> Dictionary:
	var top := -1
	for c in cards:
		top = maxi(top, DeckCards.rar_i(str(c.get("r", "common"))))
	var tied := cards.filter(func(c): return DeckCards.rar_i(str(c.get("r", "common"))) == top)
	return tied[rng.randi() % tied.size()]


static func has_mark(c: Dictionary, m: String) -> bool:
	return (c.get("marks", []) as Array).has(m)


## Roll one pack's honours. Uses its own random stream (seeded by key) so the run's stream, and so every other roll,
## is unchanged. offers: the pack's cards, changed in place. first: the run's first pack (one of its cards gets First Muster).
## Returns the ids it gave out, for logs and tests.
static func roll_pack(offers: Array, key: String, first := false) -> Array:
	var D := data()
	var out: Array = []
	if offers.is_empty() or D.is_empty():
		return out
	var rng := RandomNumberGenerator.new()
	rng.seed = hash("honours:" + key)
	# one surface finish per pack at most, the rarest checked first. It goes to the pack's rarest card (random among ties),
	# and a tier needs a rarity floor (TIER_FLOOR); below it the finish drops to the best tier that card qualifies for,
	# so a lower-rarity card never shows better art than a higher one in the same pack.
	var ids: Array = (D["finishes"] as Dictionary).keys()
	ids.sort_custom(func(a, b): return int(D["finishes"][a]["odds"]) > int(D["finishes"][b]["odds"]))
	var r := rng.randf()
	var acc := 0.0
	for id in ids:
		acc += 1.0 / float(D["finishes"][id]["odds"])
		if r < acc:
			var c: Dictionary = _rarest(offers, rng)
			var fid := str(id)
			var ri := DeckCards.rar_i(str(c.get("r", "common")))
			if ri < floor_of(str(D["finishes"][fid]["tier"])):
				var best := -1
				var pool: Array = []
				for f in D["finishes"]:
					var ti := TIERS.find(str(D["finishes"][f]["tier"]))
					if ri < floor_of(str(D["finishes"][f]["tier"])):
						continue
					if ti > best:
						best = ti
						pool = []
					if ti == best:
						pool.append(str(f))
				pool.sort()
				fid = str(pool[rng.randi() % pool.size()])
			c["hon"] = fid
			out.append(fid)
			break
	# Valour: its own roll, for one of the pack's rarest Rare-or-better cards
	if rng.randf() < 1.0 / float(D["valour"]["odds"]):
		var rares := offers.filter(func(c): return DeckCards.rar_i(str(c["r"])) >= floor_of("valour") and c["src"] != "commander")
		if not rares.is_empty():
			var vc: Dictionary = _rarest(rares, rng)
			vc["val"] = true
			out.append("valour")
	# collector marks, on the rarest cards too
	for m in ["royal_seal", "numbered"]:
		var odds := int(D["marks"][m].get("odds", 0))
		if odds > 0 and rng.randf() < 1.0 / float(odds):
			var mc: Dictionary = _rarest(offers, rng)
			_mark(mc, m)
			if m == "numbered":
				mc["num"] = 1 + rng.randi() % 150
			out.append(m)
	if first:
		_mark(_rarest(offers, rng), "first_muster")
	return out


## The Champion mark (no pack gives it): DeckRun.finish_wave hands it to every card that fought in the battle that beat
## an age's climax boss (the age's last boss stage). It shows on the inspector's kind line and, on a card with honours,
## as a stamp on the art.
static func mark_champion(c: Dictionary) -> void:
	_mark(c, "champion")


static func _mark(c: Dictionary, m: String) -> void:
	var ms: Array = c.get("marks", [])
	if not ms.has(m):
		ms.append(m)
	c["marks"] = ms


## Every honour once, on troops that have battle art (the web previews: ?demo=cards&hon=1, pack, plan and binder with
## &hon=1). Each entry is a card dictionary.
static func showcase(db: DataDB) -> Array:
	var S := [["hoplite", "holo", false, "rare"], ["legionary", "fire", false, "rare"], ["han_halberdier", "frost", false, "uncommon"],
		["immortals", "cracked", false, "epic"], ["myrmidons", "etched", false, "epic"], ["qin_crossbow", "reverse", false, "rare"],
		["companion", "fire", true, "rare"], ["praetorian", "", true, "epic"], ["war_chariot", "fullart", false, "rare"],
		["hoplite", "altart", false, "epic"], ["war_elephant", "scarred", false, "legendary"], ["myrmidons", "rainbow", false, "epic"],
		["qin_crossbow", "starfield", false, "rare"], ["praetorian", "gold", false, "legendary"]]
	var out: Array = []
	for e in S:
		if not db.deck_rec["units"].has(e[0]):
			continue
		var c := DeckCards.make(db, "recruit", str(e[0]), 0, str(e[3]))
		c["hon"] = str(e[1])
		c["val"] = bool(e[2])
		c["split"] = out.size() + 1
		out.append(c)
	if out.size() > 6:
		_mark(out[6], "first_muster")
		_mark(out[13 if out.size() > 13 else 0], "numbered")
		out[13 if out.size() > 13 else 0]["num"] = 7
	return out
