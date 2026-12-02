class_name Supply
extends RefCounted
## The army's economy (data/economy.json). The village decides how many soldiers you can support; the settlement camp
## decides how long they stay effective away from home. Pure and static over two dictionaries:
##   E   = the village's economy state (profile["bpa"]["econ"]): materials, food (granary), horses, building levels,
##         workshop perks, leadership;
##   run = the DeckRun (its stacks, the settlement's field reserve, waystations, shelters, fatigue...).
## Food is consumed; support, camp space, route reach and the herd are capacities. Exceeding a capacity is never
## blocked: the army fights underpowered (see penalties()) and doesn't heal.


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


## Every capacity and modifier the village provides.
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
	var lg := rank(E, "logistics")
	out["delivery"] = int(out["delivery"]) + (2 if has_perk(E, "wagons") else 0) + (1 if lg >= 3 else 0) + (1 if lg >= 5 else 0)
	out["camp"] = int(out["camp"]) + 100 * rank(E, "fieldcraft")
	out["food_mult"] = 1.0 - 0.1 * lg
	out["command_bonus"] = 0.1 * rank(E, "tactics")
	out["heal"] = float(db.econ["heal"]) * (1.0 + 0.1 * rank(E, "recovery"))
	out["fatigue_max"] = int(db.econ["penalty"]["fatigue_max"]) - (1 if rank(E, "fieldcraft") >= 5 else 0)
	out["reserve_bonus"] = 5 if has_perk(E, "rations") else 0
	out["forage_bonus"] = (2 if has_perk(E, "foraging") else 0) + rank(E, "fieldcraft")
	out["fodder"] = has_perk(E, "fodder")
	out["drill"] = has_perk(E, "drill")
	out["morale_half"] = rank(E, "recovery") >= 3
	return out


# ------------------------------------------------------------------ the army
static func is_mounted(db: DataDB, card: Dictionary) -> bool:
	return DeckCards.body(db, card) in ["mounted", "chariot", "camel"]


## Soldiers in the whole army (benched companies eat too), and how many of them ride.
static func counts(db: DataDB, run) -> Dictionary:
	var n := 0
	var m := 0
	for s in run.stacks:
		var t := int(s["troops"])
		n += t
		if is_mounted(db, s["card"]):
			m += t
	return {"soldiers": n, "mounted": m}


static func need_for(db: DataDB, E: Dictionary, soldiers: int, mounted: int) -> int:
	var C := caps(db, E)
	var eaters := float(soldiers) + (0.0 if bool(C["fodder"]) else float(mounted))  # horses double a rider's ration
	if soldiers <= 0:
		return 0
	return maxi(1, int(ceil(eaters * float(C["food_mult"]) / float(db.econ["crate_feeds"]) - 0.0001)))


static func horse_need(db: DataDB, mounted: int) -> int:
	return int(ceil(mounted / float(db.econ["horse_per"])))


## Which campaign leg a wave is in (10 waves each) and how far the settlement is from home.
static func leg(db: DataDB, wave: int) -> int:
	return maxi(0, (wave - 1) / int(db.econ["leg_waves"]))


static func leg_name(db: DataDB, wave: int) -> String:
	var L: Array = db.econ["legs"]
	return str(L[mini(leg(db, wave), L.size() - 1)]["name"]) if leg(db, wave) < L.size() else "the endless frontier"


static func distance(db: DataDB, wave: int) -> int:
	var L: Array = db.econ["legs"]
	var i := leg(db, wave)
	return int(L[mini(i, L.size() - 1)]["dist"]) + maxi(0, i - (L.size() - 1))


static func reach(db: DataDB, E: Dictionary, run) -> int:
	return int(caps(db, E)["reach"]) + int(run.waystations)


static func efficiency(r: int, dist: int) -> float:
	return clampf(float(r) / float(maxi(1, dist)), 0.0, 1.0)


## Crates the supply route can move to the settlement this wave (before the granary runs dry).
static func route(db: DataDB, E: Dictionary, run, mounted: int) -> Dictionary:
	var C := caps(db, E)
	var CV: Dictionary = db.econ["convoy"]
	var free_horses := maxi(0, int(E["horses"]) - horse_need(db, mounted))
	var convoy := int(CV["porters"]) + free_horses * int(CV["per_horse"])
	var dist := distance(db, int(run.wave))
	var r := reach(db, E, run)
	var eff := efficiency(r, dist)
	return {"delivery": int(C["delivery"]), "convoy": convoy, "dist": dist, "reach": r, "eff": eff,
		"moves": int(floor(mini(int(C["delivery"]), convoy) * eff + 0.0001))}


static func reserve_cap(db: DataDB, E: Dictionary, need: int) -> int:
	return maxi(3, need * int(db.econ["reserve_waves"])) + int(caps(db, E)["reserve_bonus"])


## One wave of food: farms fill the granary, the route moves crates to the settlement, the army eats. Mutates E["food"]
## and run.reserve. Returns {produced, delivered, eaten, need, short (0..1)}.
static func wave_food(db: DataDB, E: Dictionary, run) -> Dictionary:
	var C := caps(db, E)
	var K := counts(db, run)
	var need := need_for(db, E, int(K["soldiers"]), int(K["mounted"]))
	var before := int(E["food"])
	E["food"] = mini(int(C["storage"]), int(E["food"]) + int(C["produce"]))
	var produced := int(E["food"]) - before
	var R := route(db, E, run, int(K["mounted"]))
	var moved := mini(int(R["moves"]), int(E["food"]))
	E["food"] = int(E["food"]) - moved
	run.reserve = int(run.reserve) + moved
	var eaten := mini(need, int(run.reserve))
	run.reserve = int(run.reserve) - eaten
	run.reserve = mini(int(run.reserve), reserve_cap(db, E, need))
	var short := 0.0 if need <= 0 else float(need - eaten) / float(need)
	return {"produced": produced, "delivered": moved, "eaten": eaten, "need": need, "short": short}


## The army eats one wave from the reserve without a delivery (resting). Returns the shortfall 0..1.
static func eat_extra(db: DataDB, E: Dictionary, run) -> float:
	var K := counts(db, run)
	var need := need_for(db, E, int(K["soldiers"]), int(K["mounted"]))
	var eaten := mini(need, int(run.reserve))
	run.reserve = int(run.reserve) - eaten
	return 0.0 if need <= 0 else float(need - eaten) / float(need)


## The supply forecast: what the army needs, what the village produces and delivers, and how many waves the field
## reserve and granary last. `extra`/`extra_mounted` preview cards before you keep them.
static func forecast(db: DataDB, E: Dictionary, run, extra: int = 0, extra_mounted: int = 0) -> Dictionary:
	var C := caps(db, E)
	var K := counts(db, run)
	var soldiers := int(K["soldiers"]) + extra
	var mounted := int(K["mounted"]) + extra_mounted
	var need := need_for(db, E, soldiers, mounted)
	var R := route(db, E, run, mounted)
	# simulate waves until the army goes hungry
	var g := int(E["food"])
	var r := int(run.reserve)
	var lasts := 0
	var short_next := 0.0
	for w in 20:
		g = mini(int(C["storage"]), g + int(C["produce"]))
		var d := mini(int(R["moves"]), g)
		g -= d
		r += d
		if r < need:
			if w == 0:
				short_next = float(need - r) / float(maxi(1, need))
			break
		r -= need
		lasts += 1
	var support := int(C["support"])
	var camp := int(C["camp"]) + int(run.shelters)
	var hn := horse_need(db, mounted)
	var bottleneck := ""
	if need > 0 and int(R["moves"]) < need:
		if R["eff"] < 1.0 and mini(int(R["delivery"]), int(R["convoy"])) >= need:
			bottleneck = "route"
		elif int(R["convoy"]) < int(R["delivery"]):
			bottleneck = "convoy"
		else:
			bottleneck = "depot"
	elif need > int(C["produce"]) and lasts < 20:
		bottleneck = "farms"
	return {"soldiers": soldiers, "mounted": mounted, "need": need, "produce": int(C["produce"]), "delivery": int(R["delivery"]),
		"convoy": int(R["convoy"]), "moves": int(R["moves"]), "eff": float(R["eff"]), "dist": int(R["dist"]), "reach": int(R["reach"]),
		"granary": int(E["food"]), "storage": int(C["storage"]), "reserve": int(run.reserve), "lasts": lasts, "short_next": short_next,
		"support": support, "camp": camp, "unsheltered": maxi(0, soldiers - camp), "over_support": maxi(0, soldiers - support),
		"horses": int(E["horses"]), "horse_need": hn, "leg": leg_name(db, int(run.wave)), "bottleneck": bottleneck}


## Which companies sleep under canvas: board order (front row first, left to right, then the bench), skipping companies
## you marked "no shelter", until the camp is full. Returns {sid: true} for the sheltered.
static func sheltered(db: DataDB, E: Dictionary, run) -> Dictionary:
	var cap := int(caps(db, E)["camp"]) + int(run.shelters)
	var order: Array = []
	for d in run.deployed():
		order.append(d)
	order.sort_custom(func(a, b): return a["tile"].y < b["tile"].y or (a["tile"].y == b["tile"].y and a["tile"].x < b["tile"].x))
	var sids: Array = []
	for d in order:
		sids.append(int(d["sid"]))
	for s in run.stacks:
		if not sids.has(int(s["sid"])):
			sids.append(int(s["sid"]))
	var out := {}
	var used := 0
	for sid in sids:
		var s: Dictionary = run.stack(sid)
		if not bool(s.get("shelter", true)):
			continue
		if used + int(s["troops"]) <= cap:
			out[sid] = true
			used += int(s["troops"])
	return out


## The over-expansion penalties, as tally steps: [{label, to (sid or -1 for all), stat, v}].
static func penalties(db: DataDB, E: Dictionary, run, short: float) -> Array:
	var P: Dictionary = db.econ["penalty"]
	var C := caps(db, E)
	var K := counts(db, run)
	var out: Array = []
	if short > 0.0:
		var m := 1.0 - float(P["hunger"]) * short
		out.append({"label": "Hunger", "to": -1, "stat": "atk", "v": m})
		out.append({"label": "Hunger", "to": -1, "stat": "hp", "v": m})
	if float(run.morale) > 0.0:
		var mm := 1.0 - float(run.morale)
		out.append({"label": "Low morale", "to": -1, "stat": "atk", "v": mm})
	var support := float(C["support"]) * (1.0 + float(C["command_bonus"]))
	if int(K["soldiers"]) > int(support):
		out.append({"label": "Overstretched command", "to": -1, "stat": "atk", "v": maxf(float(P["command_floor"]), support / float(K["soldiers"]))})
	if int(E["horses"]) < horse_need(db, int(K["mounted"])):
		for s in run.stacks:
			if is_mounted(db, s["card"]):
				out.append({"label": "Too few horses", "to": int(s["sid"]), "stat": "atk", "v": float(P["dismounted"])})
	for s in run.stacks:
		var f := int(s.get("fatigue", 0))
		if f > 0:
			var fm := 1.0 - float(P["fatigue"]) * f
			out.append({"label": "Fatigue %d" % f, "to": int(s["sid"]), "stat": "atk", "v": fm})
			out.append({"label": "Fatigue %d" % f, "to": int(s["sid"]), "stat": "hp", "v": fm})
		if bool(s.get("green", false)) and not bool(C["drill"]):
			out.append({"label": "Green recruits", "to": int(s["sid"]), "stat": "atk", "v": float(P["green"])})
	if bool(run.fortified):
		out.append({"label": "Fortified", "to": -1, "stat": "hp", "v": float(P["fortify_hp"])})
	return out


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

