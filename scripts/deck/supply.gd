class_name Supply
extends RefCounted
## The army's economy (data/economy.json): the campaign's legs, the wounded's recovery, the spoils a run brings home
## and the King's leadership, which carries over between runs. Pure and static over two dictionaries:
##   E   = the King's account (profile["bpa"]["econ"]): his leadership (older saves also keep the retired village's
##         stores and buildings there; nothing reads them);
##   run = the DeckRun.
## Nothing restricts the army: there is no support cap, and no food, tents or horses a run can run short of.


static func fresh(_db: DataDB) -> Dictionary:
	return {"lead": {"xp": 0, "level": 0, "points": 0, "ranks": {}, "deeds": {}}}


## The economy state stored on the profile, created (and typed) on demand.
static func acct(db: DataDB, b: Dictionary) -> Dictionary:
	if not b.has("econ") or not (b["econ"] is Dictionary):
		b["econ"] = fresh(db)
	var E: Dictionary = b["econ"]
	var f := fresh(db)
	for k in f:
		if not E.has(k):
			E[k] = f[k]
	var L: Dictionary = E["lead"]
	for k in f["lead"]:
		if not L.has(k):
			L[k] = f["lead"][k]
	for k in ["xp", "level", "points"]:
		L[k] = int(L[k])
	for k in L["ranks"]:
		L["ranks"][k] = int(L["ranks"][k])
	return E


static func rank(E: Dictionary, branch: String) -> int:
	return int(E.get("lead", {}).get("ranks", {}).get(branch, 0))


## The share of a wave's losses that recover between waves.
static func caps(db: DataDB, E: Dictionary) -> Dictionary:
	return {"heal": float(db.econ["heal"]) * (1.0 + 0.1 * rank(E, "recovery"))}


# ------------------------------------------------------------------ the army
## Nothing limits the army: no support cap, no food, tents or horses to run short of. What's left is counting the army
## (for the HUD and the leadership deeds) and naming where the front is.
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

