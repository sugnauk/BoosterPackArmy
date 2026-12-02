class_name HomeRules
extends RefCounted
## The village at home: heroes (rare and special cards you brought home), residents (the survivors),
## live jobs that earn while you play and while you're away, buildings and growth tiers.
## Stored in profile["bpa"]["village"]. Pure static functions, testable headless.

const BIG := ["legendary", "mythic", "secret"]


static func fresh() -> Dictionary:
	return {"residents": [], "lost": [], "buildings": {"lumber": true}, "last_tick": -1.0, "bank": {"gold": 0.0, "salvage": 0.0, "xp": 0.0},
		"uid": 1, "arrivals": [], "migrated_old": false, "away": {}, "raid": {}, "next_raid": 0.0, "managers": {}, "decor": [],
		"festival_until": 0.0, "visitor": {}, "next_visitor": 0.0, "burned": {}, "forge_t": 0.0, "fallen_residents": 0, "raids_won": 0}


static func v(b: Dictionary) -> Dictionary:
	return b["village"]


## Fills defaults, and once converts the old village's armies into residents (their special cards become heroes).
static func ensure(p: Dictionary, db: DataDB, now: float) -> void:
	var b: Dictionary = p["bpa"]
	if not b.has("village") or not (b["village"] is Dictionary):
		b["village"] = fresh()
	var V: Dictionary = b["village"]
	var f := fresh()
	for k in f:
		if not V.has(k):
			V[k] = f[k]
	V["uid"] = int(V["uid"])
	for r in V["residents"]:
		r["id"] = int(r["id"])
	if float(V["last_tick"]) < 0.0:
		V["last_tick"] = now
	if not V["migrated_old"]:
		V["migrated_old"] = true
		var old: Array = []
		var village_old: Variant = p.get("village", null)
		if village_old is Dictionary:
			old.append_array(village_old.get("armies", []))
		var ex: Variant = p.get("expedition", null)
		if ex is Dictionary:
			old.append_array(ex.get("armies", []))
		for a in old:
			_migrate_army(db, b, a)


static func _migrate_army(db: DataDB, b: Dictionary, a: Dictionary) -> void:
	var H: Dictionary = db.act["home"]
	var fid: String = H["old_factions"].get(a.get("faction", "marsh"), "militia")
	for c in a.get("cards", []):
		var T: Dictionary = db.types.get(c.get("t", ""), {})
		if T.is_empty() or T.get("kind", "") != "soldier":
			continue
		var w: String = T.get("look", {}).get("weapon", "spear")
		var cls := "archer" if w in ["bow", "sling"] else ("pikemen" if w == "spear" else "infantry")
		var fin: String = str(c.get("fin", ""))
		var hero: bool = fin != "" or c.get("lead", false) or str(T.get("rarity", "")) == "legendary"
		var card := {"k": "unit", "cls": cls, "name": T.get("name", "Soldier"), "n": 1, "r": T.get("rarity", "common"), "fin": "holo" if fin != "" else ""}
		add_resident(db, b, fid, cls, card["r"], card["fin"], card if hero else {}, -1, str(c.get("name", "")))


# ------------------------------------------------------------------ heroes and residents
static func is_hero_card(db: DataDB, c: Dictionary) -> bool:
	return c["k"] == "leader" or str(c.get("fin", "")) != "" or (db.act["home"]["hero_rarities"] as Array).has(c["r"])


static func hero_cards(db: DataDB, army: Dictionary) -> Array:
	var out: Array = []
	for c in army["cards"]:
		if is_hero_card(db, c):
			out.append(c)
	return out


## Index of each unit card's squad in ArmyGen.build (unit cards in order), -1 for other cards.
static func squad_of_cards(army: Dictionary) -> Array:
	var out: Array = []
	var k := 0
	for c in army["cards"]:
		if c["k"] == "unit":
			out.append(k)
			k += 1
		else:
			out.append(-1)
	return out


static func faction_name(db: DataDB, f: String) -> String:
	if db.deck_f.has(f):
		return db.deck_f[f]["name"]
	if db.factions_a.has(f):
		return db.factions_a[f]["name"]
	return "Monster Host" if f == "monster" else f.capitalize()


static func faction_color(db: DataDB, f: String) -> Color:
	var c: Array = [140, 140, 150]
	if db.deck_f.has(f):
		c = db.deck_f[f]["colors"][0]
	elif db.factions_a.has(f):
		c = db.factions_a[f]["color"]
	return Color8(int(c[0]), int(c[1]), int(c[2]))


static func unit_name(db: DataDB, cls: String) -> String:
	return db.units_a[cls]["name"] if db.units_a.has(cls) else cls.capitalize()


static func hero_label(db: DataDB, c: Dictionary, fid: String) -> String:
	if c.has("src"):
		return "%s %s" % [str(c["r"]).capitalize(), DeckCards.title(db, c)]
	var fin := ""
	if str(c.get("fin", "")) != "":
		fin = db.act["finishes"][c["fin"]]["name"] + " "
	var what := ArmyGen.card_title(db, c)
	if c["k"] == "unit":
		what = str(c["name"])
	return "%s%s %s" % [fin, str(c["r"]).capitalize(), what]


static func make_name(db: DataDB, seed_: int) -> String:
	var H: Dictionary = db.act["home"]
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	var names: Array = H["names"]
	var ep: Array = H["epithets"]
	return "%s %s" % [names[rng.randi() % names.size()], ep[rng.randi() % ep.size()]]


static func hero_key(fid: String, c: Dictionary) -> String:
	return "%s|%s|%s|%s" % [fid, c.get("k", ""), c.get("cls", c.get("id", "")), c.get("r", "")]


static func add_resident(db: DataDB, b: Dictionary, fid: String, cls: String, rar: String, fin: String, hero_card: Dictionary, run: int, name: String = "") -> Dictionary:
	var V: Dictionary = b["village"]
	# a duplicate hero ranks up the one you have (stars) instead of moving in twice
	if not hero_card.is_empty():
		var key := hero_key(fid, hero_card)
		for r0 in V["residents"]:
			if r0.get("hero", false) and hero_key(r0["f"], r0.get("card", {})) == key:
				r0["stars"] = mini(int(db.act["collection"]["max_stars"]), int(r0.get("stars", 1)) + 1)
				if str(r0.get("fin", "")) == "" and fin != "":
					r0["fin"] = fin
				r0["dup"] = true
				return r0
	var id := int(V["uid"])
	V["uid"] = id + 1
	var job: String = db.act["home"]["default_job"].get(cls, "woodcutting")
	if not V["buildings"].has(db.act["home"]["jobs"][job]["building"]):
		job = "woodcutting"
	var r := {"id": id, "name": name if name != "" else make_name(db, id * 7919 + run), "f": fid, "cls": cls, "r": rar, "fin": fin,
		"job": job, "run": run, "hero": not hero_card.is_empty(), "stars": 1}
	if not hero_card.is_empty():
		r["card"] = hero_card
	V["residents"].append(r)
	return r


## Called when an expedition ends. survivors: alive soldiers per squad (from the field). On a death nothing comes
## home and every hero card is recorded as lost.
## Champions: heroes from the village who march with the next army. They leave the village for the run;
## if they survive an extraction they come home, otherwise they're lost.
static func take_champions(db: DataDB, b: Dictionary) -> Array:
	var V: Dictionary = b["village"]
	var out: Array = []
	var sel: Array = b.get("champ_sel", [])
	for rid in sel:
		for r in V["residents"]:
			if int(r["id"]) == int(rid) and r.get("hero", false) and out.size() < int(db.act["collection"]["max_champions"]):
				out.append(r)
	for r in out:
		V["residents"].erase(r)
	b["champ_sel"] = []
	return out


static func settle(db: DataDB, b: Dictionary, army: Dictionary, survivors: Array, extracted: bool, region: String, run: int,
		champions: Array = [], champ_alive: Array = [], insured: bool = false) -> Dictionary:
	var V: Dictionary = b["village"]
	var fid: String = army["faction"]
	if army.has("drafted"):
		var back := 0
		var groups: Array = army["drafted"]
		for gi in groups.size():
			var alive_n := int(survivors[gi]) if extracted and gi < survivors.size() else 0
			for k in groups[gi].size():
				if k < alive_n:
					V["residents"].append(groups[gi][k])
					back += 1
				else:
					V["fallen_residents"] = int(V.get("fallen_residents", 0)) + 1
		V["arrivals"] = []
		return {"heroes_home": [], "heroes_lost": [], "residents": 0, "champs_home": [], "champs_lost": [], "drafted_home": back}
	var sq := squad_of_cards(army)
	var home: Array = []
	var lost: Array = []
	var residents := 0
	var arrivals: Array = []
	var per: int = int(db.act["home"]["resident_per"])
	for ci in army["cards"].size():
		var c: Dictionary = army["cards"][ci]
		var s: int = sq[ci]
		var alive := 0
		if s >= 0:
			alive = int(survivors[s]) if s < survivors.size() else 0
		var came_home := extracted and (alive > 0 if c["k"] == "unit" else true)
		var cls: String = c.get("cls", "")
		if cls == "":
			cls = db.factions_a[fid]["units"][0]["cls"]
		if is_hero_card(db, c):
			if came_home:
				var r := add_resident(db, b, fid, cls, c["r"], c.get("fin", ""), c, run)
				home.append(c)
				arrivals.append(int(r["id"]))
			else:
				var reason := "Lost in %s" % db.act["regions"][region]["name"] if not extracted else "Fell in %s" % db.act["regions"][region]["name"]
				lost.append(c)
				V["lost"].append({"card": c, "f": fid, "why": reason, "run": run})
		if c["k"] == "unit" and extracted and alive > 0:
			var n := maxi(1, alive / per) - (1 if is_hero_card(db, c) else 0)
			for k in maxi(0, n):
				var r2 := add_resident(db, b, fid, c["cls"], c["r"], "", {}, run)
				arrivals.append(int(r2["id"]))
				residents += 1
	# a Warding Charm brings the best hero card home even though the general fell
	if insured and not extracted and not lost.is_empty():
		var best: Dictionary = lost[0]
		for c in lost:
			if db.arar_index(c["r"]) > db.arar_index(best["r"]):
				best = c
		lost.erase(best)
		for k in range(V["lost"].size() - 1, -1, -1):
			if V["lost"][k]["card"] == best:
				V["lost"].remove_at(k)
				break
		var cls2: String = best.get("cls", db.factions_a[fid]["units"][0]["cls"])
		var r3 := add_resident(db, b, fid, cls2, best["r"], best.get("fin", ""), best, run)
		home.append(best)
		arrivals.append(int(r3["id"]))
	var champs_home: Array = []
	var champs_lost: Array = []
	for ch in champions:
		if extracted and champ_alive.has(int(ch["id"])):
			ch["runs_out"] = int(ch.get("runs_out", 0)) + 1
			V["residents"].append(ch)
			arrivals.append(int(ch["id"]))
			champs_home.append(ch)
		else:
			champs_lost.append(ch)
			V["lost"].append({"card": ch.get("card", {"k": "unit", "cls": ch["cls"], "name": ch["name"], "n": 1, "r": ch["r"], "fin": ch["fin"]}),
				"f": ch["f"], "why": "Champion %s fell in %s" % [ch["name"], db.act["regions"][region]["name"]], "run": run})
	V["arrivals"] = arrivals
	return {"heroes_home": home, "heroes_lost": lost, "residents": residents, "champs_home": champs_home, "champs_lost": champs_lost}


static func heroes(b: Dictionary) -> Array:
	return b["village"]["residents"].filter(func(r): return r.get("hero", false))


# ------------------------------------------------------------------ growth
static func population(db: DataDB, b: Dictionary) -> int:
	var w: int = int(db.act["home"]["hero_weight"])
	var n := 0
	for r in b["village"]["residents"]:
		n += w if r.get("hero", false) else 1
	return n


static func tier(db: DataDB, b: Dictionary) -> int:
	var pop := population(db, b)
	var t := 0
	var tiers: Array = db.act["home"]["tiers"]
	for i in tiers.size():
		if pop >= int(tiers[i]["pop"]):
			t = i
	return t


static func next_tier_pop(db: DataDB, b: Dictionary) -> int:
	var tiers: Array = db.act["home"]["tiers"]
	var t := tier(db, b)
	return int(tiers[t + 1]["pop"]) if t + 1 < tiers.size() else -1


static func can_build(db: DataDB, b: Dictionary, id: String) -> bool:
	var B: Dictionary = db.act["home"]["buildings"][id]
	return not b["village"]["buildings"].has(id) and tier(db, b) >= int(B["tier"]) and int(b["gold"]) >= int(B["cost"])


static func build(db: DataDB, b: Dictionary, id: String) -> bool:
	if not can_build(db, b, id):
		return false
	b["gold"] = int(b["gold"]) - int(db.act["home"]["buildings"][id]["cost"])
	b["village"]["buildings"][id] = true
	return true


static func set_job(db: DataDB, b: Dictionary, rid: int, job: String) -> bool:
	if not db.act["home"]["jobs"].has(job):
		return false
	if not b["village"]["buildings"].has(db.act["home"]["jobs"][job]["building"]):
		return false
	for r in b["village"]["residents"]:
		if int(r["id"]) == rid:
			r["job"] = job
			return true
	return false


# ------------------------------------------------------------------ live jobs
static func worker_mult(db: DataDB, r: Dictionary) -> float:
	var H: Dictionary = db.act["home"]
	var m := 1.0 + 0.15 * db.arar_index(r["r"])
	if r.get("hero", false):
		m *= float(H["hero_mult"].get(r["r"], 1.5))
		m *= 1.0 + float(db.act["collection"]["star_work"]) * (int(r.get("stars", 1)) - 1)
	if str(r.get("fin", "")) != "":
		m *= float(H["finish_mult"])
	return m


## Per-hour earnings of the whole village: {gold, salvage, xp}.
static func rates(db: DataDB, b: Dictionary, now: float = -1.0) -> Dictionary:
	var out := {"gold": 0.0, "salvage": 0.0, "xp": 0.0, "materials": 0.0, "food": 0.0}
	var H: Dictionary = db.act["home"]
	var J: Dictionary = H["jobs"]
	var EJ: Dictionary = db.econ.get("jobs", {})
	var V: Dictionary = b["village"]
	if now < 0.0:
		now = float(V.get("last_tick", 0.0))
	var fest := 1.0 + (float(H["festival"]["work"]) if festival_active(b, now) else 0.0)
	var bmult := {}
	for bld in H["buildings"]:
		bmult[bld] = 0.0 if burned(b, bld, now) else fest * (1.0 + manager_bonus(db, b, bld))
	for r in V["residents"]:
		var job: Dictionary = J.get(r["job"], J["woodcutting"])
		var bm: float = bmult.get(job["building"], 1.0)
		if bm <= 0.0:
			continue
		var m := worker_mult(db, r) * bm
		for k in out:
			out[k] += float(job.get(k, 0.0)) * m
		var ej: Dictionary = EJ.get(str(r["job"]), {})
		for k in ej:
			out[k] += float(ej[k]) * m
	for bld in V.get("managers", {}):
		var mg := manager_of(b, bld)
		if mg.is_empty() or db.arar_index(mg["r"]) < 4 or burned(b, bld, now):
			continue
		var sp: Dictionary = H["managers"]["special"].get(bld, {})
		for k in out:
			out[k] += float(sp.get(k, 0.0))
	return out


# ------------------------------------------------------------------ managers (heroes running buildings)
static func manager_of(b: Dictionary, bld: String) -> Dictionary:
	var rid: int = int(b["village"].get("managers", {}).get(bld, -1))
	for r in b["village"]["residents"]:
		if int(r["id"]) == rid:
			return r
	return {}


static func manager_bonus(db: DataDB, b: Dictionary, bld: String) -> float:
	var m := manager_of(b, bld)
	if m.is_empty():
		return 0.0
	var M: Dictionary = db.act["home"]["managers"]
	return float(M.get(m["r"], M["other"]))


static func set_manager(db: DataDB, b: Dictionary, bld: String, rid: int) -> bool:
	var V: Dictionary = b["village"]
	if not V["buildings"].has(bld):
		return false
	var ok := false
	for r in V["residents"]:
		if int(r["id"]) == rid and r.get("hero", false):
			ok = true
	if not ok:
		return false
	for k in V["managers"].keys():
		if int(V["managers"][k]) == rid:
			V["managers"].erase(k)
	V["managers"][bld] = rid
	return true


# ------------------------------------------------------------------ raids
static func burned(b: Dictionary, bld: String, now: float) -> bool:
	return float(b["village"].get("burned", {}).get(bld, 0.0)) > now


static func defense(db: DataDB, b: Dictionary) -> float:
	var d := 0.0
	for r in b["village"]["residents"]:
		d += worker_mult(db, r) * (3.0 if r["job"] == "guard" else 0.5)
	return d


static func raid_strength(db: DataDB, b: Dictionary) -> float:
	var s := 6.0 + tier(db, b) * 6.0 + population(db, b) * 0.25
	var wm := manager_of(b, "watchtower")
	if not wm.is_empty() and db.arar_index(wm["r"]) >= 4:
		s *= 1.0 - float(db.act["home"]["managers"]["special"]["watchtower"]["raid"])
	return s


## Schedules raids and visitors against the real clock. Returns event names that happened ("raid", "visitor", "raid_lost"...).
static func tick_events(db: DataDB, b: Dictionary, now: float) -> Array:
	var V: Dictionary = b["village"]
	var H: Dictionary = db.act["home"]
	var R: Dictionary = H["raids"]
	var out: Array = []
	var rng := RandomNumberGenerator.new()
	rng.seed = int(now / 60.0)
	if float(V["next_raid"]) <= 0.0:
		V["next_raid"] = now + rng.randf_range(float(R["every_h"][0]), float(R["every_h"][1])) * 3600.0
	if V["raid"].is_empty() and now >= float(V["next_raid"]) and V["residents"].size() >= 3:
		V["raid"] = {"at": now, "deadline": now + float(R["grace_h"]) * 3600.0, "strength": raid_strength(db, b)}
		out.append("raid")
	if not V["raid"].is_empty() and now > float(V["raid"]["deadline"]):
		# nobody defended in time: the guards fight it out on their own
		var won := defense(db, b) >= float(V["raid"]["strength"])
		raid_result(db, b, won, now)
		out.append("raid_won" if won else "raid_lost")
	var VI: Dictionary = H["visitors"]
	if float(V["next_visitor"]) <= 0.0:
		V["next_visitor"] = now + rng.randf_range(float(VI["every_h"][0]), float(VI["every_h"][1])) * 3600.0
	if not V["visitor"].is_empty() and now > float(V["visitor"]["until"]):
		V["visitor"] = {}
	if V["visitor"].is_empty() and now >= float(V["next_visitor"]):
		V["next_visitor"] = now + rng.randf_range(float(VI["every_h"][0]), float(VI["every_h"][1])) * 3600.0
		var kinds: Array = VI["kinds"].keys()
		kinds.sort()
		var kind: String = kinds[rng.randi() % kinds.size()]
		var vis := {"kind": kind, "until": now + float(VI["stay_h"]) * 3600.0}
		match kind:
			"trader":
				var it := Progress.roll_item(db, rng, "ruins", 1)
				vis["item"] = it
				vis["price"] = int(Progress.PRICES[it["r"]] / 2)
			"collector":
				var hs := heroes(b)
				if hs.is_empty():
					kind = "bard"
					vis["kind"] = "bard"
				else:
					vis["rid"] = int(hs[rng.randi() % hs.size()]["id"])
		V["visitor"] = vis
		out.append("visitor")
	return out


static func raid_result(db: DataDB, b: Dictionary, won: bool, now: float) -> Dictionary:
	var V: Dictionary = b["village"]
	var R: Dictionary = db.act["home"]["raids"]
	var rng := RandomNumberGenerator.new()
	rng.seed = int(now)
	var out := {"won": won}
	if won:
		var g := rng.randi_range(int(R["reward"]["gold"][0]), int(R["reward"]["gold"][1]))
		var s := rng.randi_range(int(R["reward"]["salvage"][0]), int(R["reward"]["salvage"][1]))
		b["gold"] = int(b["gold"]) + g
		b["salvage"] = int(b["salvage"]) + s
		V["raids_won"] = int(V.get("raids_won", 0)) + 1
		out["gold"] = g
		out["salvage"] = s
	else:
		var blds: Array = []
		for k in V["buildings"]:
			if k != "lumber":
				blds.append(k)
		if blds.is_empty():
			blds.append("lumber")
		var hit: String = blds[rng.randi() % blds.size()]
		V["burned"][hit] = now + float(R["burn_h"]) * 3600.0
		out["burned"] = hit
	V["raid"] = {}
	V["next_raid"] = now + rng.randf_range(float(R["every_h"][0]), float(R["every_h"][1])) * 3600.0
	return out


# ------------------------------------------------------------------ decorations, festivals, visitors, the militia
static func buy_decor(db: DataDB, b: Dictionary, id: String, at: Vector2) -> bool:
	var D: Dictionary = db.act["home"]["decor"].get(id, {})
	if D.is_empty() or not Progress.spend(b, "gold", int(D["cost"])):
		return false
	b["village"]["decor"].append({"id": id, "x": at.x, "y": at.y})
	return true


static func remove_decor(db: DataDB, b: Dictionary, idx: int) -> void:
	var d: Array = b["village"]["decor"]
	if idx >= 0 and idx < d.size():
		b["gold"] = int(b["gold"]) + int(db.act["home"]["decor"][d[idx]["id"]]["cost"]) / 2
		d.remove_at(idx)


static func festival_active(b: Dictionary, now: float) -> bool:
	return float(b["village"].get("festival_until", 0.0)) > now


static func start_festival(db: DataDB, b: Dictionary, now: float) -> bool:
	var F: Dictionary = db.act["home"]["festival"]
	if festival_active(b, now) or not Progress.spend(b, "gold", int(F["cost"])):
		return false
	b["village"]["festival_until"] = now + float(F["hours"]) * 3600.0
	b["fest_luck"] = int(F["luck"])
	return true


static func visitor_accept(db: DataDB, b: Dictionary) -> String:
	var V: Dictionary = b["village"]
	var vis: Dictionary = V["visitor"]
	if vis.is_empty():
		return ""
	match str(vis["kind"]):
		"trader":
			if not Progress.spend(b, "gold", int(vis["price"])):
				return ""
			Progress.new_item(b, vis["item"]["id"], vis["item"]["r"], int(b["runs"]))
			V["visitor"] = {}
			return "Bought %s." % Progress.item_name(db, vis["item"])
		"bard":
			var hidden: Array = []
			for s in db.act["synergies"]:
				if not b["journal"]["synergies"].has(s["id"]):
					hidden.append(s)
			Progress.add_xp(b, db, 40)
			V["visitor"] = {}
			if hidden.is_empty():
				return "The bard sings of your deeds. +40 XP."
			var s: Dictionary = hidden[0]
			b["journal"]["synergies"][s["id"]] = 0
			return "The bard sings of %s: %s. +40 XP." % [s["name"], s["desc"]]
		"collector":
			var rid := int(vis.get("rid", -1))
			for r in V["residents"]:
				if int(r["id"]) == rid:
					V["residents"].erase(r)
					b["sealed"].append({"seed": randi(), "found": int(b["runs"]), "tier": "sealed_aged"})
					V["visitor"] = {}
					return "%s leaves with the collector. An Aged sealed booster is in your vault." % r["name"]
	return ""


## The militia: when you can't (or won't) pay for boosters, up to 20 ordinary residents march as an army. They can die.
static func draft_army(db: DataDB, b: Dictionary) -> Dictionary:
	var V: Dictionary = b["village"]
	var picks: Array = []
	for r in V["residents"]:
		if not r.get("hero", false) and picks.size() < int(db.act["home"]["draft"]["max"]):
			picks.append(r)
	if picks.size() < 3:
		return {}
	var groups := {}
	for r in picks:
		var key: String = r["cls"]
		if not groups.has(key):
			groups[key] = []
		groups[key].append(r)
	var cards: Array = [{"k": "faction", "f": "militia", "r": "common", "fin": ""}]
	var order: Array = []
	for key in groups:
		cards.append({"k": "unit", "cls": key, "name": db.units_a[key]["name"], "n": groups[key].size(), "r": "common", "fin": ""})
		order.append(groups[key])
	for r in picks:
		V["residents"].erase(r)
	var army := {"seed": randi(), "tier": "recruit", "faction": "militia", "cards": cards, "name": "Village Militia", "drafted": order, "power": 0}
	army["power"] = ArmyGen.power(db, army)
	return army


static func season(db: DataDB, now: float) -> String:
	var m := int(Time.get_datetime_dict_from_unix_time(int(now))["month"])
	for s in db.act["home"]["seasons"]:
		if (db.act["home"]["seasons"][s]["months"] as Array).has(m):
			return s
	return "spring"


## Brings the village up to `now` (offline time capped). Whole units move from the bank into the profile.
static func accrue(db: DataDB, b: Dictionary, now: float) -> Dictionary:
	var V: Dictionary = b["village"]
	var last := float(V["last_tick"])
	var hours := clampf((now - last) / 3600.0, 0.0, float(db.act["home"]["offline_cap_h"]))
	V["last_tick"] = now
	var got := {"gold": 0, "salvage": 0, "xp": 0, "materials": 0, "food": 0}
	if hours <= 0.0:
		return got
	var rt := rates(db, b)
	var bank: Dictionary = V["bank"]
	# a hero managing the forge (Legendary or better) turns out a piece of gear every 12 hours
	var fm := manager_of(b, "forge")
	if not fm.is_empty() and db.arar_index(fm["r"]) >= 4 and V["buildings"].has("forge"):
		V["forge_t"] = float(V.get("forge_t", 0.0)) + hours
		var every := float(db.act["home"]["managers"]["special"]["forge"]["every_h"])
		while float(V["forge_t"]) >= every and b["stash"].size() < int(db.act["progression"]["stash_size"]):
			V["forge_t"] = float(V["forge_t"]) - every
			var rng := RandomNumberGenerator.new()
			rng.seed = int(now) + b["stash"].size()
			var it := Progress.roll_item(db, rng, "ruins", 1)
			Progress.new_item(b, it["id"], it["r"], int(b["runs"]))
			got["forged"] = int(got.get("forged", 0)) + 1
	for k in rt:
		bank[k] = float(bank.get(k, 0.0)) + float(rt[k]) * hours
		var whole := int(floor(float(bank[k])))
		if whole > 0:
			bank[k] = float(bank[k]) - whole
			got[k] = whole
	b["gold"] = int(b["gold"]) + int(got["gold"])
	b["salvage"] = int(b["salvage"]) + int(got["salvage"])
	var E := Supply.acct(db, b)
	E["materials"] = int(E["materials"]) + int(got["materials"])
	E["food"] = mini(int(Supply.caps(db, E)["storage"]), int(E["food"]) + int(got["food"]))
	if int(got["xp"]) > 0:
		Progress.add_xp(b, db, int(got["xp"]))
	return got
