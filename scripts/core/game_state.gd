class_name GameState
extends Node
## The profile: village, armies, packs, memorial, collection and the running expedition.
## Every mutating call ends with save(), so each change is one atomic step on disk.

signal changed
signal saved

const VERSION := 1
const WEB_KEY := "booster_pack_army_profile_v1"
var save_path := "user://profile.json"
var db: DataDB
var p: Dictionary = {}
var muted_saves := false  # demo previews never write
var bpa_note := ""
var home_away := {}  # what the village earned while the game was closed  # one-time message for the camp (migration, interrupted run)


var _tick := 0.0


func _ready() -> void:
	if db == null:
		db = get_node("/root/Data")
	load_or_new()


## Silver keeps flowing while the game is open (and is caught up from the timestamp on the next load).
func _process(delta: float) -> void:
	_tick += delta
	if _tick >= 5.0 and not p.is_empty():
		_tick = 0.0
		accrue(now())


func load_or_new() -> void:
	var text := ""
	if OS.has_feature("web"):
		var v: Variant = JavaScriptBridge.eval("localStorage.getItem('%s') || ''" % WEB_KEY, true)
		text = str(v) if v != null else ""
	if text == "" and FileAccess.file_exists(save_path):
		var f := FileAccess.open(save_path, FileAccess.READ)
		if f:
			text = f.get_as_text()
	if text != "":
		var parsed: Variant = JSON.parse_string(text)
		if parsed is Dictionary and int(parsed.get("v", 0)) == VERSION:
			p = parsed
			_ensure_defaults()
			_fix_types()
			p["village"]["away"] = int(accrue(now()))
			bpa_note = Progress.ensure(p, db)
			home_away = HomeRules.accrue(db, p["bpa"], Time.get_unix_time_from_system())
			if bpa_note != "":
				save()
			return
	new_profile()


## Older saves gain every field added since, with safe defaults.
func _ensure_defaults() -> void:
	if not p.has("tutorial") and int(p.get("stats", {}).get("expeditions", 0)) > 0:
		p["tutorial"] = 99  # veterans of older versions skip the tutorial
	var defaults := {
		"season": 0, "hunts": {}, "unlocks": {}, "deserters": [], "daily": {}, "hardcore": false,
		"tutorial": 0, "first_seen": {}, "renown": 0, "silver": 0.0,
	}
	for k in defaults:
		if not p.has(k):
			p[k] = defaults[k]
	var v: Dictionary = p["village"]
	var vd := {"buildings": [], "pending_builds": 0, "elders": [], "statues": [], "visitor": {}, "report": [], "respects": false,
		"last_tick": now(), "supplies": {}, "extra_storage": 0, "away": 0}
	for k in vd:
		if not v.has(k):
			v[k] = vd[k]
	var sd := {"reduced_flashes": false, "low_fx": false, "music": true, "sfx": true, "haptics": true, "speed": 1, "auto": false, "ui_scale": 1.0}
	if not p.has("settings"):
		p["settings"] = {}
	for k in sd:
		if not p["settings"].has(k):
			p["settings"][k] = sd[k]
	for hid in db.world["hunts"]:
		if not p["hunts"].has(hid):
			p["hunts"][hid] = 0
	# An expedition saved by an older version gains the newer fields.
	if p.get("expedition") is Dictionary:
		var e: Dictionary = p["expedition"]
		var rng := RandomNumberGenerator.new()
		rng.seed = int(e.get("seed", 1))
		var ed := {"season": season(), "nights": 0, "warlords": 0, "moonlit": 0, "rumours": [], "camps": [], "lone": [],
			"deserters": [], "caravan": [], "infirmary": false, "watchtower": false, "tavern": false, "daily": "",
			"holo_fallen": false, "orders": {}, "found": 0, "fallen": 0}
		for k in ed:
			if not e.has(k):
				e[k] = ed[k]
		if not e.has("goal"):
			e["goal"] = _roll_goal(rng)
		if e["caravan"].is_empty():
			for k in 3:
				e["caravan"].append({"uid": 800000 + k, "f": ["marsh", "frost", "steppe"][k], "tier": "ruin", "seed": rng.randi(), "cond": "fine"})


## JSON turns every number into a float; put the ints back where the code compares them.
func _fix_types() -> void:
	p["uid_next"] = int(p["uid_next"])
	p["packs_opened"] = int(p["packs_opened"])
	p["season"] = int(p["season"])
	p["tutorial"] = int(p["tutorial"])
	p["renown"] = int(p["renown"])
	p["village"]["pending_builds"] = int(p["village"]["pending_builds"])
	p["village"]["extra_storage"] = int(p["village"]["extra_storage"])
	p["silver"] = float(p["silver"])
	for hid in p["hunts"]:
		p["hunts"][hid] = int(p["hunts"][hid])
	for a in _all_armies():
		_fix_army(a)
	for pk in p["village"]["storehouse"]:
		pk["uid"] = int(pk["uid"])
		pk["age"] = int(pk.get("age", 0))


func _fix_army(a: Dictionary) -> void:
	a["id"] = int(a["id"])
	a["rations"] = int(a.get("rations", 0))
	a["armor"] = int(a.get("armor", 0))
	a["morale"] = int(a.get("morale", 60))
	a["banner"] = int(a.get("banner", -1))
	if not a.has("trait"):
		a["trait"] = "hardy"
	# Older saves: jobs become activities.
	var jobmap := {"farm": "gathering", "forge": "mining", "scout": "hunting"}
	if jobmap.has(a.get("job", "idle")):
		a["job"] = jobmap[a["job"]]
	if not db.world["activities"].has(a.get("job", "idle")):
		a["job"] = "idle"
	for c in a["cards"]:
		# Older saves: the holo card was the leader; now leaders are marked "lead" and holo is a finish.
		if c.has("holo"):
			if c["holo"]:
				c["lead"] = true
				c["fin"] = "holo"
			c.erase("holo")
		if not c.has("fin"):
			c["fin"] = ""
		c["uid"] = int(c["uid"])
		c["sc"] = int(c.get("sc", 0))
		c["b"] = int(c.get("b", 0))
		c["k"] = int(c.get("k", 0))


func _all_armies() -> Array:
	var out: Array = p["village"]["armies"].duplicate()
	if p.get("expedition") is Dictionary:
		out.append_array(p["expedition"]["armies"])
	return out


func new_profile(hardcore: bool = false) -> void:
	var keep_settings: Dictionary = p.get("settings", {}).duplicate() if p.has("settings") else {}
	p = {
		"v": VERSION,
		"uid_next": 1,
		"packs_opened": 0,
		"village": {"armies": [], "storehouse": [], "abandoned": 0},
		"memorial": [],
		"collection": {},
		"expedition": null,
		"stats": {"expeditions": 0, "lost": 0, "best_day": 0, "packs_found": 0},
		"settings": keep_settings,
	}
	_ensure_defaults()
	p["hardcore"] = hardcore
	Progress.ensure(p, db)
	var army := PackRules.starter_army(db, take_uids(10), randi())
	p["village"]["armies"].append(army)
	for c in army["cards"]:
		_record(c)
	save()


func save() -> void:
	if muted_saves:
		return
	if OS.has_feature("web"):
		# In the browser the profile lives in localStorage: one synchronous, atomic write.
		# (Godot's IndexedDB-backed user:// syncs lazily and can miss a write when the tab closes.)
		JavaScriptBridge.eval("localStorage.setItem('%s', %s)" % [WEB_KEY, JSON.stringify(JSON.stringify(p))], true)
		changed.emit()
		saved.emit()
		return
	var tmp := save_path + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		push_error("cannot write save")
		return
	f.store_string(JSON.stringify(p))
	f.close()
	var dir := DirAccess.open(save_path.get_base_dir())
	if dir:
		if FileAccess.file_exists(save_path):
			dir.remove(save_path.get_file())
		dir.rename(tmp.get_file(), save_path.get_file())
	changed.emit()
	saved.emit()


func take_uids(n: int) -> int:
	var start := int(p["uid_next"])
	p["uid_next"] = start + n
	return start


func setting(key: String) -> Variant:
	return p["settings"].get(key)


## Records a pull in the collection book. Returns true the first time a card type is ever seen.
func _record(card: Dictionary) -> bool:
	var col: Dictionary = p["collection"]
	var is_new := not col.has(card["t"])
	var e: Dictionary = col.get(card["t"], {"c": 0, "h": 0, "g": 0, "f": 0})
	e["c"] = int(e["c"]) + 1
	if card.get("fin", "") == "holo":
		e["h"] = int(e.get("h", 0)) + 1
	if card.get("fin", "") == "foil":
		e["f"] = int(e.get("f", 0)) + 1
	if card.get("gild", false):
		e["g"] = int(e.get("g", 0)) + 1
	col[card["t"]] = e
	if is_new:
		p["first_seen"][card["t"]] = int(p["stats"]["expeditions"])
	return is_new


func _register_opened(army: Dictionary) -> void:
	var before := village_tier()
	p["packs_opened"] = int(p["packs_opened"]) + 1
	var new_types: Array = []
	for c in army["cards"]:
		if _record(c):
			new_types.append(c["t"])
	army["new_types"] = new_types  # transient: drives the NEW! stamp, cleared on next save cycle
	if village_tier() > before:
		p["village"]["pending_builds"] = int(p["village"]["pending_builds"]) + 1
	_check_sets()


## Completing a faction's page in the book raises its landmark and gilds its wrappers.
func _check_sets() -> void:
	for fac in db.world["faction_order"]:
		if fac == "crown" or p["unlocks"].has("set_" + fac):
			continue
		var all := true
		for tid in db.types:
			if db.type_def(tid)["faction"] == fac and not p["collection"].has(tid):
				all = false
				break
		if all:
			p["unlocks"]["set_" + fac] = true
			p["village"]["report"].append("The %s page of your book is complete! Its landmark rises in the village." % db.faction(fac)["name"])


func set_complete(fac: String) -> bool:
	return p["unlocks"].has("set_" + fac)


# ------------------------------------------------------------------ village
func village_tier() -> int:
	var tiers: Array = db.world["village_tiers"]
	var t := 0
	for i in tiers.size():
		if int(p["packs_opened"]) >= int(tiers[i]["packs"]):
			t = i
	return t


func has_building(id: String) -> bool:
	return p["village"]["buildings"].has(id)


func building_cost() -> int:
	var ec: Dictionary = db.world["economy"]
	return int(ec["building_cost"]) + int(ec["building_step"]) * p["village"]["buildings"].size()


## Raises a building: needs a free plot (earned by village growth or renown) and the Silver to pay for it.
func choose_building(id: String) -> bool:
	if int(p["village"]["pending_builds"]) <= 0 or has_building(id) or float(p["silver"]) < building_cost():
		return false
	p["silver"] = float(p["silver"]) - building_cost()
	p["village"]["buildings"].append(id)
	p["village"]["pending_builds"] = int(p["village"]["pending_builds"]) - 1
	save()
	return true


func storage_cost() -> int:
	return int(db.world["economy"]["storage_cost"]) * (1 + int(p["village"]["extra_storage"]))


func buy_storage() -> bool:
	if float(p["silver"]) < storage_cost():
		return false
	p["silver"] = float(p["silver"]) - storage_cost()
	p["village"]["extra_storage"] = int(p["village"]["extra_storage"]) + 1
	save()
	return true


# ------------------------------------------------------------------ silver: activities in real time
static func now() -> float:
	return Time.get_unix_time_from_system()


## Silver per hour an army at home earns from its activity.
func activity_rate(a: Dictionary) -> float:
	var act: Dictionary = db.world["activities"].get(a.get("job", "idle"), {})
	var ec: Dictionary = db.world["economy"]
	var r := float(ec["silver_per_hour"]) * float(act.get("rate", 0.0)) * float(a["cards"].size()) / float(ec["cards_norm"])
	if act.get("aff", []).has(a.get("faction", "")):
		r *= float(ec["affinity"])
	return r


func silver_per_hour() -> float:
	var r := 0.0
	for a in p["village"]["armies"]:
		r += activity_rate(a)
	return r


## Pays out everything earned since the last tick (also while the game was closed, capped). Returns the amount.
func accrue(t: float) -> float:
	var v: Dictionary = p["village"]
	var last := float(v.get("last_tick", t))
	var dt := clampf(t - last, 0.0, float(db.world["economy"]["offline_cap_hours"]) * 3600.0)
	v["last_tick"] = t
	var earned := silver_per_hour() * dt / 3600.0
	p["silver"] = float(p["silver"]) + earned
	return earned


func buy_supply(id: String) -> bool:
	var sup: Dictionary = db.world["supplies"].get(id, {})
	if sup.is_empty() or float(p["silver"]) < float(sup["cost"]):
		return false
	p["silver"] = float(p["silver"]) - float(sup["cost"])
	p["village"]["supplies"][id] = int(p["village"]["supplies"].get(id, 0)) + 1
	save()
	return true


func storage_capacity() -> int:
	var cap := int(db.world["village_tiers"][village_tier()]["storage"])
	for a in p["village"]["armies"]:
		if a.get("job", "idle") == "guard":
			cap += 2
	for el in p["village"]["elders"]:
		if el.get("kind", "") == "monster":
			cap += 1
	return cap + int(p["village"].get("extra_storage", 0))


func find_village_army(id: int) -> Dictionary:
	for a in p["village"]["armies"]:
		if int(a["id"]) == id:
			return a
	return {}


func find_any_army(id: int) -> Dictionary:
	for a in _all_armies():
		if int(a["id"]) == id:
			return a
	return {}


func set_job(army_id: int, job: String) -> void:
	var a := find_village_army(army_id)
	if not a.is_empty():
		a["job"] = job
		save()


func rename_army(army_id: int, name: String) -> void:
	var a := find_any_army(army_id)
	name = name.strip_edges().left(28)
	if not a.is_empty() and name != "":
		a["name"] = name
		save()


func set_banner(army_id: int, idx: int) -> void:
	var a := find_any_army(army_id)
	if not a.is_empty():
		a["banner"] = idx
		save()


## Retires a veteran (3+ battles) as a village elder with a permanent bonus.
func retire_card(army_id: int, uid: int) -> bool:
	var a := find_village_army(army_id)
	if a.is_empty() or a["cards"].size() <= 1:
		return false
	var cards: Array = a["cards"]
	for i in cards.size():
		if int(cards[i]["uid"]) == uid and int(cards[i].get("b", 0)) >= 3:
			var c: Dictionary = cards[i]
			cards.remove_at(i)
			p["village"]["elders"].append({"n": c["n"], "t": c["t"], "kind": db.type_def(c["t"])["kind"], "army": a["name"]})
			PackRules.succession(a)
			save()
			return true
	return false


func pay_respects() -> void:
	p["village"]["respects"] = true
	save()


## Opens a stored pack at the village: the new army settles in a dwelling at once.
func open_stored_pack(pack_uid: int) -> Dictionary:
	var store: Array = p["village"]["storehouse"]
	for i in store.size():
		if int(store[i]["uid"]) == pack_uid:
			var pack: Dictionary = store[i]
			store.remove_at(i)
			var army := PackRules.open_pack(db, pack, take_uids(20))
			p["village"]["armies"].append(army)
			_register_opened(army)
			save()
			return army
	return {}


func add_to_storehouse(pack: Dictionary) -> bool:
	if p["village"]["storehouse"].size() >= storage_capacity():
		return false
	pack["age"] = int(pack.get("age", 0))
	p["village"]["storehouse"].append(pack)
	save()
	return true


## Visitors arrive between expeditions. Resolve the pending one with the player's choice.
func resolve_visitor(accept: bool, store_uid: int = -1) -> String:
	var vis: Dictionary = p["village"]["visitor"]
	if vis.is_empty():
		return ""
	var msg := ""
	match vis.get("kind", ""):
		"trader":
			if accept:
				var store: Array = p["village"]["storehouse"]
				for i in store.size():
					if int(store[i]["uid"]) == store_uid:
						var offer: Dictionary = vis["offer"].duplicate()
						offer["uid"] = take_uids(1)
						offer["age"] = 0
						store[i] = offer
						msg = "You traded for a %s from the %s." % [db.tier(offer["tier"])["name"], db.faction(offer["f"])["name"]]
		"bard":
			var a := find_village_army(int(vis.get("army", -1)))
			if not a.is_empty():
				a["song"] = vis.get("song", "")
				a["renowned"] = true
				msg = "\"%s\" is sung by the fire. %s will march with +15 morale." % [a["song"], a["name"]]
		"refugees":
			if accept:
				var army := PackRules.open_pack(db, vis["pack"], take_uids(20))
				for c in army["cards"]:
					c["lead"] = false
				army["morale"] = 40
				army["name"] = "The Refugee Band"
				p["village"]["armies"].append(army)
				for c in army["cards"]:
					_record(c)
				msg = "The refugees settle in. They have no leader, but they're yours."
	p["village"]["visitor"] = {}
	save()
	return msg


# ------------------------------------------------------------------ expedition
func expd() -> Dictionary:
	return p["expedition"] if p.get("expedition") is Dictionary else {}


func in_expedition() -> bool:
	return not expd().is_empty()


func season() -> String:
	var order: Array = db.world["season_order"]
	return order[int(p["season"]) % order.size()]


static func daily_seed() -> int:
	var d := Time.get_date_dict_from_system()
	return int(d["year"]) * 10000 + int(d["month"]) * 100 + int(d["day"])


static func daily_key() -> String:
	var d := Time.get_date_dict_from_system()
	return "%04d-%02d-%02d" % [d["year"], d["month"], d["day"]]


func _roll_goal(rng: RandomNumberGenerator) -> Dictionary:
	var g: Dictionary = db.world["goals"][rng.randi() % db.world["goals"].size()].duplicate(true)
	match g["kind"]:
		"leader_home":
			var facs := ["marsh", "frost", "steppe", "kiln", "tide"]
			g["fac"] = facs[rng.randi() % facs.size()]
			g["text"] = String(g["text"]) % db.faction(g["fac"])["name"]
		"nights", "packs":
			g["n"] = rng.randi_range(int(g["n"][0]), int(g["n"][1]))
			g["text"] = String(g["text"]) % g["n"]
	g["done"] = false
	return g


## Moves the chosen armies and packs out of the village and loads the supplies bought with Silver.
func start_expedition(army_ids: Array, pack_uids: Array, world_seed: int, daily: bool = false) -> void:
	var cfg: Dictionary = db.world["expedition"]
	accrue(now())
	var sup: Dictionary = p["village"]["supplies"]
	var crates := int(sup.get("rations", 0))
	var forge := int(sup.get("armor", 0))
	var scout := int(sup.get("scout_map", 0))
	var kits := int(sup.get("camp_kit", 0))
	p["village"]["supplies"] = {}
	var staying: Array = []
	var going: Array = []
	for a in p["village"]["armies"]:
		if army_ids.has(int(a["id"])) and going.size() < int(cfg["max_armies"]):
			going.append(a)
		else:
			staying.append(a)
	var elder_rations := 0
	for el in p["village"]["elders"]:
		match el.get("kind", ""):
			"soldier": elder_rations += 1
			"legend": scout += 1
	var mcfg: Dictionary = db.world["morale"]
	for i in going.size():
		var a: Dictionary = going[i]
		a["rations"] = int(cfg["start_rations"]) + crates * 5 + elder_rations + (4 if has_building("granary") else 0)
		a["armor"] = 0
		a["pos"] = [0, 0]
		a["follow"] = i > 0
		var mor := int(a.get("morale", 60))
		mor = maxi(mor, int(mcfg["start_led"]) if not PackRules.leader_of(a).is_empty() else int(mcfg["start_unled"]))
		if has_building("lantern_shrine"):
			mor += 10
		if a.get("renowned", false):
			mor += 15
		if p["village"]["respects"]:
			mor += int(mcfg["respects"]) * (2 if a.get("trait", "") == "pious" else 1)
		a["morale"] = clampi(mor, 0, 100)
	for k in forge:
		if going.is_empty():
			break
		going[k % going.size()]["armor"] = int(going[k % going.size()]["armor"]) + 1
	var satchel: Array = []
	var store: Array = p["village"]["storehouse"]
	for uid in pack_uids:
		for i in store.size():
			if int(store[i]["uid"]) == int(uid) and satchel.size() < int(cfg["satchel"]):
				satchel.append(store[i])
				store.remove_at(i)
				break
	p["village"]["armies"] = staying
	p["village"]["respects"] = false
	var rng := RandomNumberGenerator.new()
	rng.seed = world_seed
	var deserter_band: Array = []
	if p["deserters"].size() >= 2:
		deserter_band = p["deserters"].slice(0, 8)
		p["deserters"] = p["deserters"].slice(8)
	var caravan: Array = []
	for k in 3:
		var facs := ["marsh", "frost", "steppe", "kiln", "tide"]
		caravan.append({"uid": take_uids(1), "f": facs[rng.randi() % facs.size()], "tier": ["field", "ruin", "camp"][rng.randi() % 3], "seed": rng.randi(), "cond": "fine"})
	p["expedition"] = {"seed": world_seed, "time": 20.0, "armies": going, "satchel": satchel, "taken": {},
		"defeated": {}, "fog": "", "scout": scout * 2, "rivals": {}, "sel": int(going[0]["id"]) if not going.is_empty() else -1,
		"found": 0, "fallen": 0, "season": season(), "goal": _roll_goal(rng), "nights": 0, "warlords": 0, "moonlit": 0,
		"rumours": [], "camps": [], "lone": [], "deserters": deserter_band, "caravan": caravan,
		"infirmary": has_building("infirmary"), "watchtower": has_building("watchtower"), "tavern": has_building("tavern"),
		"daily": daily_key() if daily else "", "holo_fallen": false, "orders": {}, "camp_kits": kits}
	p["stats"]["expeditions"] = int(p["stats"]["expeditions"]) + 1
	save()


func field_armies() -> Array:
	return expd().get("armies", [])


func find_field_army(id: int) -> Dictionary:
	for a in field_armies():
		if int(a["id"]) == id:
			return a
	return {}


func expedition_day() -> int:
	return int(float(expd().get("time", 0.0)) / float(db.exp_cfg("day_length"))) + 1


func weather_for_day(day: int) -> String:
	var e := expd()
	var s: Dictionary = db.world["seasons"].get(e.get("season", season()), db.world["seasons"]["spring"])
	var rng := RandomNumberGenerator.new()
	rng.seed = int(e.get("seed", 0)) + day * 101
	var weights: Dictionary = s["weather"]
	var total := 0.0
	for k in weights:
		total += float(weights[k])
	var roll := rng.randf() * total
	for k in weights:
		roll -= float(weights[k])
		if roll <= 0.0:
			return k
	return "clear"


func add_morale(a: Dictionary, n: int) -> void:
	a["morale"] = clampi(int(a.get("morale", 60)) + n, 0, 100)


## A pack found in the world goes to the satchel. Returns false if the satchel is full.
func add_to_satchel(pack: Dictionary, site_id: String) -> bool:
	var e := expd()
	if e["satchel"].size() >= int(db.exp_cfg("satchel")):
		return false
	e["satchel"].append(pack)
	if site_id != "":
		e["taken"][site_id] = true
	e["found"] = int(e.get("found", 0)) + 1
	if pack.get("tier", "") == "night":
		e["moonlit"] = int(e.get("moonlit", 0)) + 1
	p["stats"]["packs_found"] = int(p["stats"]["packs_found"]) + 1
	save()
	return true


func mark_taken(site_id: String) -> void:
	expd()["taken"][site_id] = true
	save()


## Opens a satchel pack in the field. The army joins next to `pos`. Needs a free field slot.
func open_satchel_pack(pack_uid: int, pos: Vector2) -> Dictionary:
	var e := expd()
	if field_armies().size() >= int(db.exp_cfg("max_armies")):
		return {}
	var sat: Array = e["satchel"]
	for i in sat.size():
		if int(sat[i]["uid"]) == pack_uid:
			var pack: Dictionary = sat[i]
			sat.remove_at(i)
			var army := PackRules.open_pack(db, pack, take_uids(20))
			army["rations"] = 0 if army.get("cursed", false) else int(db.exp_cfg("start_rations"))
			army["pos"] = [pos.x, pos.y]
			e["armies"].append(army)
			_register_opened(army)
			save()
			return army
	return {}


## Swap one satchel pack for one of the caravan's sealed packs (you see wrappers, not contents).
func caravan_trade(sat_uid: int, offer_uid: int) -> bool:
	var e := expd()
	var sat: Array = e["satchel"]
	var car: Array = e["caravan"]
	for i in sat.size():
		if int(sat[i]["uid"]) != sat_uid:
			continue
		for j in car.size():
			if int(car[j]["uid"]) == offer_uid:
				var mine: Dictionary = sat[i]
				sat[i] = car[j]
				car[j] = mine
				save()
				return true
	return false


## A lone leader found in the ruins can lead one leaderless army, once.
func appoint_lone_leader(army_id: int) -> bool:
	var e := expd()
	var a := find_field_army(army_id)
	if a.is_empty() or e["lone"].is_empty() or not PackRules.leader_of(a).is_empty():
		return false
	var c: Dictionary = e["lone"].pop_front()
	c["uid"] = take_uids(1)
	c["lead"] = true
	c["fin"] = c.get("fin", "")
	for x in a["cards"]:
		x.erase("acting")
	a["cards"].push_front(c)
	add_morale(a, 25)
	_record(c)
	save()
	return true


## Walks an army home: it settles in the village and is safe forever.
## Returns "ended" when that was the last field army.
func return_home(army_id: int) -> String:
	var e := expd()
	var arms: Array = e["armies"]
	for i in arms.size():
		if int(arms[i]["id"]) == army_id:
			var a: Dictionary = arms[i]
			arms.remove_at(i)
			a.erase("pos")
			a.erase("follow")
			a["job"] = a.get("job", "gathering")  # back to their old activity
			a["armor"] = 0
			var g: Dictionary = e.get("goal", {})
			if g.get("kind", "") == "leader_home" and not PackRules.leader_of(a).is_empty() and a["faction"] == g.get("fac", ""):
				g["done"] = true
			p["village"]["armies"].append(a)
			break
	if arms.is_empty():
		_end_expedition(false)
		return "ended"
	save()
	return "ok"


func _memorial(card: Dictionary, army_name: String, cause: String) -> void:
	var e := expd()
	p["memorial"].push_front({"n": card.get("n", "?"), "t": card.get("t", ""), "army": army_name, "cause": cause,
		"day": expedition_day(), "exp": int(p["stats"]["expeditions"]), "lead": card.get("lead", false)})
	if not e.is_empty():
		e["fallen"] = int(e.get("fallen", 0)) + 1
		if card.get("lead", false):
			e["holo_fallen"] = true


func _remove_card(uid: int, cause: String) -> void:
	for a in field_armies():
		var cards: Array = a["cards"]
		for i in cards.size():
			if int(cards[i]["uid"]) == uid:
				_memorial(cards[i], a["name"], cause)
				var was_leader: bool = cards[i].get("lead", false) or cards[i].get("acting", false)
				cards.remove_at(i)
				add_morale(a, int(db.world["morale"]["death"]))
				if was_leader:
					PackRules.succession(a)
				return


## Removes armies with no cards left. Returns true if every field army is gone (the expedition is lost).
func _sweep_dead_armies() -> bool:
	var e := expd()
	var keep: Array = []
	for a in e["armies"]:
		if a["cards"].is_empty():
			p["village"]["abandoned"] = int(p["village"]["abandoned"]) + 1
		else:
			keep.append(a)
	e["armies"] = keep
	if keep.is_empty():
		_end_expedition(true)
		return true
	return false


func _scar_thresholds() -> Array:
	return [1, 2, 4] if has_building("training") else [1, 3, 6]


## Applies a battle outcome. Returns "lost" if this wiped out the expedition.
func apply_battle(outcome: Dictionary, cause: String) -> String:
	for d in outcome["dead"]:
		_remove_card(int(d["uid"]), cause)
	if int(outcome.get("saved", -1)) >= 0:
		expd()["infirmary"] = false  # the infirmary's one save is spent
	var surv := {}
	for s in outcome["survivors"]:
		surv[int(s["uid"])] = int(s["kills"])
	var th := _scar_thresholds()
	var fought := {}
	for d in outcome["dead"]:
		fought[int(d.get("army", -1))] = true
	for s in outcome["survivors"]:
		fought[int(s.get("army", -1))] = true
	for a in field_armies():
		if outcome["armor"].has(int(a["id"])):
			a["armor"] = int(outcome["armor"][int(a["id"])])
		elif outcome["armor"].has(str(a["id"])):
			a["armor"] = int(outcome["armor"][str(a["id"])])
		for c in a["cards"]:
			if surv.has(int(c["uid"])):
				c["b"] = int(c["b"]) + 1
				c["k"] = int(c["k"]) + surv[int(c["uid"])]
				if th.has(int(c["b"])) and int(c["sc"]) < 3:
					c["sc"] = int(c["sc"]) + 1
		if fought.has(int(a["id"])):
			a.erase("blessed")  # a shrine's blessing lasts one battle
			if outcome["won"]:
				add_morale(a, int(db.world["morale"]["victory"]))
		PackRules.succession(a)
	if outcome["won"]:
		var gain := int(outcome.get("enemy_dead", 0)) * 2
		var arms := field_armies()
		if not arms.is_empty():
			for a in arms:
				a["rations"] = int(a["rations"]) + gain / arms.size()
		if outcome.get("boss", "") != "":
			expd()["warlords"] = int(expd().get("warlords", 0)) + 1
	if _sweep_dead_armies():
		return "lost"
	save()
	return "ok"


## Takes a prisoner from a big win into one of your armies (one of the two exceptions to fixed armies).
func capture(army_id: int, card: Dictionary) -> bool:
	var a := find_field_army(army_id)
	if a.is_empty() or a["cards"].size() >= 14:
		return false
	var c := card.duplicate()
	c["uid"] = take_uids(1)
	c["lead"] = false
	c["b"] = 0
	c["sc"] = 0
	c["k"] = 0
	c["captured"] = true
	a["cards"].append(c)
	_record(c)
	save()
	return true


func ransom(army_id: int) -> void:
	var a := find_field_army(army_id)
	if not a.is_empty():
		a["rations"] = int(a["rations"]) + int(db.exp_cfg("ransom_rations"))
		save()


## A starving army loses one card. Returns "lost" if that ended the expedition.
func starve(army_id: int, rng: RandomNumberGenerator) -> String:
	var a := find_field_army(army_id)
	if a.is_empty() or a["cards"].is_empty():
		return "ok"
	var cards: Array = a["cards"]
	var pick := rng.randi() % cards.size()
	# The leader is the last to starve.
	if cards[pick].get("lead", false) and cards.size() > 1:
		pick = (pick + 1) % cards.size()
	_memorial(cards[pick], a["name"], "starved")
	cards.remove_at(pick)
	add_morale(a, int(db.world["morale"]["death"]))
	PackRules.succession(a)
	if _sweep_dead_armies():
		return "lost"
	save()
	return "ok"


## A card dies outside battle (a bridge gives way, a cursed omen). Returns "lost" if it ended the expedition.
func lose_card(army_id: int, cause: String, rng: RandomNumberGenerator) -> String:
	var a := find_field_army(army_id)
	if a.is_empty() or a["cards"].is_empty():
		return "ok"
	var cards: Array = a["cards"]
	var pick := rng.randi() % cards.size()
	if cards[pick].get("lead", false) and cards.size() > 1:
		pick = (pick + 1) % cards.size()
	_remove_card(int(cards[pick]["uid"]), cause)
	if _sweep_dead_armies():
		return "lost"
	save()
	return "ok"


## At dawn, armies whose morale has collapsed lose a deserter (who may return later as an enemy).
func dawn_desertion(rng: RandomNumberGenerator) -> Array:
	var msgs: Array = []
	var below := int(db.world["morale"]["desert_below"])
	for a in field_armies():
		if int(a.get("morale", 60)) >= below or a["cards"].size() <= 1:
			continue
		var pool: Array = []
		for c in a["cards"]:
			if not c.get("lead", false):
				pool.append(c)
		if pool.is_empty():
			continue
		var c: Dictionary = pool[rng.randi() % pool.size()]
		a["cards"].erase(c)
		c.erase("acting")
		c["from_army"] = a["name"]
		p["deserters"].append(c)
		msgs.append("%s deserted %s in the night." % [c["n"], a["name"]])
		PackRules.succession(a)
	if not msgs.is_empty():
		save()
	return msgs


func goal_done() -> bool:
	var e := expd()
	var g: Dictionary = e.get("goal", {})
	match g.get("kind", ""):
		"nights":
			return int(e.get("nights", 0)) >= int(g["n"])
		"packs":
			return int(e.get("found", 0)) >= int(g["n"])
		"warlord":
			return int(e.get("warlords", 0)) > 0
		"moonlit":
			return int(e.get("moonlit", 0)) > 0
	return g.get("done", false)


func advance_hunt(hunt_id: String) -> int:
	p["hunts"][hunt_id] = mini(3, int(p["hunts"].get(hunt_id, 0)) + 1)
	save()
	return int(p["hunts"][hunt_id])


func _end_expedition(lost: bool) -> void:
	var e := expd()
	var day := expedition_day()
	var rng := RandomNumberGenerator.new()
	rng.seed = int(e.get("seed", 0)) + 99
	var report: Array = []
	var goal_ok := not lost and goal_done()
	p["stats"]["best_day"] = maxi(int(p["stats"]["best_day"]), day)
	p["last_expedition"] = {"lost": lost, "day": day, "found": int(e.get("found", 0)), "fallen": int(e.get("fallen", 0)),
		"satchel_lost": e["satchel"].size() if lost else 0, "goal": e.get("goal", {}).get("text", ""), "goal_ok": goal_ok,
		"daily": e.get("daily", ""), "hardcore": lost and p.get("hardcore", false)}
	# Pack aging: sealed packs left in the storehouse ripen into a better tier.
	for pk in p["village"]["storehouse"]:
		pk["age"] = int(pk.get("age", 0)) + 1
		if int(pk["age"]) >= int(db.world["aging_expeditions"]):
			var up: String = db.world["tier_upgrade"].get(pk["tier"], "")
			if up != "":
				report.append("A sealed %s ripened into a %s." % [db.tier(pk["tier"])["name"], db.tier(up)["name"]])
				pk["tier"] = up
			pk["age"] = 0
	if not lost:
		# Unopened packs carried home go to the storehouse (if there is room).
		for pack in e["satchel"]:
			if p["village"]["storehouse"].size() < storage_capacity():
				pack["age"] = 0
				p["village"]["storehouse"].append(pack)
		if goal_ok:
			p["renown"] = int(p["renown"]) + 1
			var reward := {"uid": take_uids(1), "f": ["marsh", "frost", "steppe", "kiln", "tide"][rng.randi() % 5], "tier": "ruin", "seed": rng.randi(), "age": 0}
			if p["village"]["storehouse"].size() < storage_capacity():
				p["village"]["storehouse"].append(reward)
				report.append("Goal complete! A Ruin Pack was delivered to the storehouse.")
			if int(p["renown"]) % 3 == 0:
				p["village"]["pending_builds"] = int(p["village"]["pending_builds"]) + 1
				report.append("Your renown grows: you may raise a new building.")
	else:
		p["stats"]["lost"] = int(p["stats"]["lost"]) + 1
	# Statues for great losses.
	if int(e.get("fallen", 0)) >= 5 or e.get("holo_fallen", false):
		var hero: Dictionary = {}
		for m in p["memorial"]:
			if int(m.get("exp", -1)) == int(p["stats"]["expeditions"]):
				if hero.is_empty() or (m.get("lead", false) and not hero.get("lead", false)):
					hero = m
		if not hero.is_empty():
			p["village"]["statues"].append(hero)
			report.append("A statue of %s now stands in the village." % hero["n"])
	# Raids while the armies were away: never deadly, but packs can be stolen.
	if not p["village"]["storehouse"].is_empty() and rng.randf() < float(db.world["raid_chance"]):
		var guarded := false
		for a in p["village"]["armies"]:
			if a.get("job", "") == "guard":
				guarded = true
		if guarded:
			report.append("Raiders came for the storehouse. Your guards drove them off.")
		else:
			var store: Array = p["village"]["storehouse"]
			var stolen: Dictionary = store.pop_at(rng.randi() % store.size())
			report.append("Raiders stole a %s from the storehouse. Set an army to Guard." % db.tier(stolen["tier"])["name"])
	# A visitor may be waiting by the fire.
	if rng.randf() < float(db.world["visitor_chance"]):
		var kinds := ["trader", "bard", "refugees"]
		var kind: String = kinds[rng.randi() % kinds.size()]
		var vis := {"kind": kind}
		match kind:
			"trader":
				vis["offer"] = {"f": ["marsh", "frost", "steppe", "kiln", "tide"][rng.randi() % 5], "tier": ["ruin", "camp", "night"][rng.randi() % 3], "seed": rng.randi()}
			"bard":
				var best: Dictionary = {}
				var bk := -1
				for a in p["village"]["armies"]:
					var k := 0
					for c in a["cards"]:
						k += int(c.get("k", 0))
					if k > bk:
						bk = k
						best = a
				if not best.is_empty():
					vis["army"] = int(best["id"])
					vis["song"] = "The Ballad of %s" % String(best["name"]).trim_prefix("The ")
				else:
					vis = {}
			"refugees":
				vis["pack"] = {"f": ["marsh", "frost", "steppe", "kiln", "tide"][rng.randi() % 5], "tier": "field", "seed": rng.randi()}
		if not vis.is_empty():
			p["village"]["visitor"] = vis
	# Daily world: keep the local best for today.
	var dk: String = e.get("daily", "")
	if dk != "":
		var best: Dictionary = p["daily"].get(dk, {"packs": 0, "days": 0})
		best["packs"] = maxi(int(best["packs"]), int(e.get("found", 0)))
		best["days"] = maxi(int(best["days"]), day)
		p["daily"][dk] = best
	p["village"]["report"].append_array(report)
	p["season"] = int(p["season"]) + 1
	p["expedition"] = null
	if lost and p.get("hardcore", false):
		p["village"]["armies"] = []
	# Never leave the player with nothing: wanderers gather at an empty fire.
	if p["village"]["armies"].is_empty() and not (lost and p.get("hardcore", false)):
		var army := PackRules.starter_army(db, take_uids(10), randi())
		army["name"] = "The Wanderers"
		p["village"]["armies"].append(army)
	save()
