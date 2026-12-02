class_name Supply
extends RefCounted
## The village economy (data/economy.json): its stores, the army buildings, the haul an expedition brings home and the
## king's leadership. Pure and static over two dictionaries:
##   E   = the village's economy state (profile["bpa"]["econ"]): materials, food (granary), horses, building levels,
##         workshop perks, leadership;
##   run = the DeckRun.
## The village does not restrict the army: there is no support cap, and no food, tents or horses an expedition can run
## short of. Every army is available and fights at full strength whatever the village has built.


static func fresh(db: DataDB) -> Dictionary:
	var S: Dictionary = db.econ["start"]
	return {"materials": int(S["materials"]), "food": int(S["food"]), "horses": int(S["horses"]), "levels": {}, "workshop": [],
		"lead": {"xp": 0, "level": 0, "points": 0, "ranks": {}, "deeds": {}}}


## The economy state stored on the profile, created (and typed) on demand.
static func acct(db: DataDB, b: Dictionary) -> Dictionary:
	if not b.has("econ") or not (b["econ"] is Dictionary):
		b["econ"] = fresh(db)
	var E: Dictionary = b["econ"]
	var f := fresh(db)
	for k in f:
		if not E.has(k):
			E[k] = f[k]
	for k in ["materials", "food", "horses"]:
		E[k] = int(E[k])
	for k in E["levels"]:
		E["levels"][k] = int(E["levels"][k])
	var L: Dictionary = E["lead"]
	for k in f["lead"]:
		if not L.has(k):
			L[k] = f["lead"][k]
	for k in ["xp", "level", "points"]:
		L[k] = int(L[k])
	for k in L["ranks"]:
		L["ranks"][k] = int(L["ranks"][k])
	return E


static func level(E: Dictionary, id: String) -> int:
	return int(E.get("levels", {}).get(id, 0))


static func rank(E: Dictionary, branch: String) -> int:
	return int(E.get("lead", {}).get("ranks", {}).get(branch, 0))


static func has_perk(E: Dictionary, perk: String) -> bool:
	return (E.get("workshop", []) as Array).has(perk)


## What the village's buildings amount to (shown in the village; none of it limits the army), and the share of a
## wave's losses that recover between waves.
static func caps(db: DataDB, E: Dictionary) -> Dictionary:
	var out := {}
	var BL: Dictionary = db.econ["buildings"]
	for id in BL:
		var Bd: Dictionary = BL[id]
		var lv := level(E, id)
		for k in Bd["base"]:
			out[k] = int(out.get(k, 0)) + int(Bd["base"][k])
		for k in Bd["per"]:
			out[k] = int(out.get(k, 0)) + int(Bd["per"][k]) * lv
	out["heal"] = float(db.econ["heal"]) * (1.0 + 0.1 * rank(E, "recovery"))  # the wounded recover between waves
	return out


# ------------------------------------------------------------------ the army
## The village no longer limits the army: no support cap, no food, tents or horses to run short of. What's left is
## counting the army (for the HUD and the leadership deeds) and naming where the front is.
static func is_mounted(db: DataDB, card: Dictionary) -> bool:
	return DeckCards.body(db, card) in ["mounted", "chariot", "camel"]


## Soldiers in the whole army (benched companies count too), and how many of them ride.
static func counts(db: DataDB, run) -> Dictionary:
	var n := 0
	var m := 0
	for s in run.stacks:
		var t := int(s["troops"])
		n += t
		if is_mounted(db, s["card"]):
			m += t
	return {"soldiers": n, "mounted": m}


## Which campaign leg a wave is in (10 waves each) and its name.
static func leg(db: DataDB, wave: int) -> int:
	return maxi(0, (wave - 1) / int(db.econ["leg_waves"]))


static func leg_name(db: DataDB, wave: int) -> String:
	var L: Array = db.econ["legs"]
	return str(L[leg(db, wave)]["name"]) if leg(db, wave) < L.size() else "the endless frontier"


# ------------------------------------------------------------------ village construction
static func cost(db: DataDB, E: Dictionary, id: String) -> Dictionary:
	var Bd: Dictionary = db.econ["buildings"][id]
	var lv := level(E, id)
	var g: Array = Bd["cost"]["gold"]
	var m: Array = Bd["cost"]["materials"]
	return {"gold": int(g[0]) + int(g[1]) * lv, "materials": int(m[0]) + int(m[1]) * lv}


static func can_build(db: DataDB, b: Dictionary, id: String) -> bool:
	var E := acct(db, b)
	var c := cost(db, E, id)
	return level(E, id) < int(db.econ["buildings"][id]["max"]) and int(b["gold"]) >= int(c["gold"]) and int(E["materials"]) >= int(c["materials"])


## Upgrade a building (gold + materials). The Workshop also takes the chosen perk.
static func build(db: DataDB, b: Dictionary, id: String, perk: String = "") -> bool:
	if not can_build(db, b, id):
		return false
	var E := acct(db, b)
	if id == "workshop" and (perk == "" or has_perk(E, perk) or not db.econ["workshop_perks"].has(perk)):
		return false
	var c := cost(db, E, id)
	b["gold"] = int(b["gold"]) - int(c["gold"])
	E["materials"] = int(E["materials"]) - int(c["materials"])
	E["levels"][id] = level(E, id) + 1
	if id == "workshop":
		E["workshop"].append(perk)
	return true


## Three Workshop perks to choose between at the next level (the ones not taken yet, in a fixed order).
static func workshop_offer(db: DataDB, E: Dictionary) -> Array:
	var out: Array = []
	for k in db.econ["workshop_perks"]:
		if not has_perk(E, k) and out.size() < 3:
			out.append(k)
	return out


## After an expedition the stables breed horses, up to the herd's capacity.
static func breed(db: DataDB, E: Dictionary) -> int:
	var C := caps(db, E)
	var before := int(E["horses"])
	E["horses"] = mini(int(C["herd"]), before + int(C["breed"]))
	return int(E["horses"]) - before


# ------------------------------------------------------------------ leadership (deeds -> XP -> points -> branch ranks)
static func xp_to_next(db: DataDB, E: Dictionary) -> int:
	var L: Dictionary = db.econ["leadership"]
	return int(round(float(L["xp_level"]) * pow(float(L["xp_growth"]), int(E["lead"]["level"]))))


## XP for the deeds of an expedition: {logistics: n, ...} -> levels gained (each level is a point to spend).
static func add_deeds(db: DataDB, E: Dictionary, deeds: Dictionary) -> Dictionary:
	var L: Dictionary = E["lead"]
	var D: Dictionary = db.econ["leadership"]["deeds"]
	var xp := 0
	for k in deeds:
		xp += int(deeds[k]) * int(D.get(k, 0))
		L["deeds"][k] = int(L["deeds"].get(k, 0)) + int(deeds[k])
	L["xp"] = int(L["xp"]) + xp
	var levels := 0
	while int(L["xp"]) >= xp_to_next(db, E):
		L["xp"] = int(L["xp"]) - xp_to_next(db, E)
		L["level"] = int(L["level"]) + 1
		L["points"] = int(L["points"]) + 1
		levels += 1
	return {"xp": xp, "levels": levels}


static func spend_point(db: DataDB, E: Dictionary, branch: String) -> bool:
	var L: Dictionary = E["lead"]
	if int(L["points"]) <= 0 or not db.econ["leadership"]["branches"].has(branch) or rank(E, branch) >= int(db.econ["leadership"]["max_rank"]):
		return false
	L["points"] = int(L["points"]) - 1
	L["ranks"][branch] = rank(E, branch) + 1
	return true

