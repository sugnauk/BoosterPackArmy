class_name HomeRules
extends RefCounted
## The village at home: heroes (rare and special cards you brought home), residents (the survivors),
## live jobs that earn while you play and while you're away, buildings and growth tiers.
## Stored in profile["bpa"]["village"]. Pure static functions, testable headless.

const BIG := ["legendary", "mythic", "secret"]


static func fresh() -> Dictionary:
	return {"residents": [], "lost": [], "buildings": {"lumber": true}, "last_tick": -1.0, "bank": {"gold": 0.0, "salvage": 0.0, "xp": 0.0},
		"uid": 1, "arrivals": [], "migrated_old": false, "away": {}}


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


static func hero_label(db: DataDB, c: Dictionary, fid: String) -> String:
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
static func rates(db: DataDB, b: Dictionary) -> Dictionary:
	var out := {"gold": 0.0, "salvage": 0.0, "xp": 0.0}
	var J: Dictionary = db.act["home"]["jobs"]
	for r in b["village"]["residents"]:
		var job: Dictionary = J.get(r["job"], J["woodcutting"])
		var m := worker_mult(db, r)
		for k in out:
			out[k] += float(job.get(k, 0.0)) * m
	return out


## Brings the village up to `now` (offline time capped). Whole units move from the bank into the profile.
static func accrue(db: DataDB, b: Dictionary, now: float) -> Dictionary:
	var V: Dictionary = b["village"]
	var last := float(V["last_tick"])
	var hours := clampf((now - last) / 3600.0, 0.0, float(db.act["home"]["offline_cap_h"]))
	V["last_tick"] = now
	var got := {"gold": 0, "salvage": 0, "xp": 0}
	if hours <= 0.0:
		return got
	var rt := rates(db, b)
	var bank: Dictionary = V["bank"]
	for k in rt:
		bank[k] = float(bank.get(k, 0.0)) + float(rt[k]) * hours
		var whole := int(floor(float(bank[k])))
		if whole > 0:
			bank[k] = float(bank[k]) - whole
			got[k] = whole
	b["gold"] = int(b["gold"]) + int(got["gold"])
	b["salvage"] = int(b["salvage"]) + int(got["salvage"])
	if int(got["xp"]) > 0:
		Progress.add_xp(b, db, int(got["xp"]))
	return got
