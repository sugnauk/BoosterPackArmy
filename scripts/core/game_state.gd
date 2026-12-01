class_name GameState
extends Node
## The profile: village, armies, packs, memorial, collection and the running expedition.
## Every mutating call ends with save(), so each change is one atomic step on disk.

signal changed

const VERSION := 1
const WEB_KEY := "booster_pack_army_profile_v1"
var save_path := "user://profile.json"
var db: DataDB
var p: Dictionary = {}


func _ready() -> void:
	if db == null:
		db = get_node("/root/Data")
	load_or_new()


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
			_fix_types()
			return
	new_profile()


## JSON turns every number into a float; put the ints back where the code compares them.
func _fix_types() -> void:
	p["uid_next"] = int(p["uid_next"])
	p["packs_opened"] = int(p["packs_opened"])
	for a in _all_armies():
		_fix_army(a)


func _fix_army(a: Dictionary) -> void:
	a["id"] = int(a["id"])
	a["rations"] = int(a.get("rations", 0))
	a["armor"] = int(a.get("armor", 0))
	for c in a["cards"]:
		c["uid"] = int(c["uid"])
		c["sc"] = int(c.get("sc", 0))
		c["b"] = int(c.get("b", 0))
		c["k"] = int(c.get("k", 0))


func _all_armies() -> Array:
	var out: Array = p["village"]["armies"].duplicate()
	if p.get("expedition") is Dictionary:
		out.append_array(p["expedition"]["armies"])
	return out


func new_profile() -> void:
	p = {
		"v": VERSION,
		"uid_next": 1,
		"packs_opened": 0,
		"village": {"armies": [], "storehouse": [], "abandoned": 0},
		"memorial": [],
		"collection": {},
		"expedition": null,
		"stats": {"expeditions": 0, "lost": 0, "best_day": 0, "packs_found": 0},
		"settings": {"reduced_flashes": false},
	}
	var army := PackRules.starter_army(db, take_uids(10), randi())
	p["village"]["armies"].append(army)
	for c in army["cards"]:
		_record(c)
	save()


func save() -> void:
	if OS.has_feature("web"):
		# In the browser the profile lives in localStorage: one synchronous, atomic write.
		# (Godot's IndexedDB-backed user:// syncs lazily and can miss a write when the tab closes.)
		JavaScriptBridge.eval("localStorage.setItem('%s', %s)" % [WEB_KEY, JSON.stringify(JSON.stringify(p))], true)
		changed.emit()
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


func take_uids(n: int) -> int:
	var start := int(p["uid_next"])
	p["uid_next"] = start + n
	return start


func _record(card: Dictionary) -> void:
	var col: Dictionary = p["collection"]
	var e: Dictionary = col.get(card["t"], {"c": 0, "h": 0})
	e["c"] = int(e["c"]) + 1
	if card.get("holo", false):
		e["h"] = int(e["h"]) + 1
	col[card["t"]] = e


# ------------------------------------------------------------------ village
func village_tier() -> int:
	var tiers: Array = db.world["village_tiers"]
	var t := 0
	for i in tiers.size():
		if int(p["packs_opened"]) >= int(tiers[i]["packs"]):
			t = i
	return t


func storage_capacity() -> int:
	var cap := int(db.world["village_tiers"][village_tier()]["storage"])
	for a in p["village"]["armies"]:
		if a.get("job", "idle") == "guard":
			cap += 2
	return cap


func find_village_army(id: int) -> Dictionary:
	for a in p["village"]["armies"]:
		if int(a["id"]) == id:
			return a
	return {}


func set_job(army_id: int, job: String) -> void:
	var a := find_village_army(army_id)
	if not a.is_empty():
		a["job"] = job
		save()


func _register_opened(army: Dictionary) -> void:
	p["packs_opened"] = int(p["packs_opened"]) + 1
	for c in army["cards"]:
		_record(c)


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
	p["village"]["storehouse"].append(pack)
	save()
	return true


# ------------------------------------------------------------------ expedition
func expd() -> Dictionary:
	return p["expedition"] if p.get("expedition") is Dictionary else {}


func in_expedition() -> bool:
	return not expd().is_empty()


## Moves the chosen armies and packs out of the village and applies village job output.
func start_expedition(army_ids: Array, pack_uids: Array, world_seed: int) -> void:
	var cfg: Dictionary = db.world["expedition"]
	var farm := 0
	var forge := 0
	var scout := 0
	var staying: Array = []
	var going: Array = []
	for a in p["village"]["armies"]:
		if army_ids.has(int(a["id"])) and going.size() < int(cfg["max_armies"]):
			going.append(a)
		else:
			staying.append(a)
			match a.get("job", "idle"):
				"farm": farm += 1
				"forge": forge += 1
				"scout": scout += 1
	for i in going.size():
		var a: Dictionary = going[i]
		a["rations"] = int(cfg["start_rations"]) + farm * 4
		a["armor"] = 0
		a["pos"] = [0, 0]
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
	p["expedition"] = {"seed": world_seed, "time": 20.0, "armies": going, "satchel": satchel, "taken": {},
		"defeated": {}, "fog": "", "scout": scout * 2, "rivals": {}, "sel": int(going[0]["id"]) if not going.is_empty() else -1,
		"found": 0, "fallen": 0}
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


## A pack found in the world goes to the satchel. Returns false if the satchel is full.
func add_to_satchel(pack: Dictionary, site_id: String) -> bool:
	var e := expd()
	if e["satchel"].size() >= int(db.exp_cfg("satchel")):
		return false
	e["satchel"].append(pack)
	if site_id != "":
		e["taken"][site_id] = true
	e["found"] = int(e.get("found", 0)) + 1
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
			army["rations"] = int(db.exp_cfg("start_rations"))
			army["pos"] = [pos.x, pos.y]
			e["armies"].append(army)
			_register_opened(army)
			save()
			return army
	return {}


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
			a["job"] = "idle"
			a["armor"] = 0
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
		"day": expedition_day(), "exp": int(p["stats"]["expeditions"]), "holo": card.get("holo", false)})
	if not e.is_empty():
		e["fallen"] = int(e.get("fallen", 0)) + 1


func _remove_card(uid: int, cause: String) -> void:
	for a in field_armies():
		var cards: Array = a["cards"]
		for i in cards.size():
			if int(cards[i]["uid"]) == uid:
				_memorial(cards[i], a["name"], cause)
				cards.remove_at(i)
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


## Applies a battle outcome. Returns "lost" if this wiped out the expedition.
func apply_battle(outcome: Dictionary, cause: String) -> String:
	for d in outcome["dead"]:
		_remove_card(int(d["uid"]), cause)
	var surv := {}
	for s in outcome["survivors"]:
		surv[int(s["uid"])] = int(s["kills"])
	for a in field_armies():
		if outcome["armor"].has(int(a["id"])):
			a["armor"] = int(outcome["armor"][int(a["id"])])
		elif outcome["armor"].has(str(a["id"])):
			a["armor"] = int(outcome["armor"][str(a["id"])])
		for c in a["cards"]:
			if surv.has(int(c["uid"])):
				c["b"] = int(c["b"]) + 1
				c["k"] = int(c["k"]) + surv[int(c["uid"])]
				# Scars at 1, 3 and 6 battles survived.
				var b := int(c["b"])
				if (b == 1 or b == 3 or b == 6) and int(c["sc"]) < 3:
					c["sc"] = int(c["sc"]) + 1
	if outcome["won"]:
		var gain := int(outcome.get("enemy_dead", 0)) * 2
		var arms := field_armies()
		if not arms.is_empty():
			for a in arms:
				a["rations"] = int(a["rations"]) + gain / arms.size()
	if _sweep_dead_armies():
		return "lost"
	save()
	return "ok"


## A starving army loses one card. Returns "lost" if that ended the expedition.
func starve(army_id: int, rng: RandomNumberGenerator) -> String:
	var a := find_field_army(army_id)
	if a.is_empty() or a["cards"].is_empty():
		return "ok"
	var cards: Array = a["cards"]
	var pick := rng.randi() % cards.size()
	# The leader is the last to starve.
	if cards[pick].get("holo", false) and cards.size() > 1:
		pick = (pick + 1) % cards.size()
	_memorial(cards[pick], a["name"], "starved")
	cards.remove_at(pick)
	if _sweep_dead_armies():
		return "lost"
	save()
	return "ok"


func _end_expedition(lost: bool) -> void:
	var e := expd()
	var day := expedition_day()
	p["stats"]["best_day"] = maxi(int(p["stats"]["best_day"]), day)
	p["last_expedition"] = {"lost": lost, "day": day, "found": int(e.get("found", 0)), "fallen": int(e.get("fallen", 0)),
		"satchel_lost": e["satchel"].size() if lost else 0}
	if not lost:
		# Unopened packs carried home go to the storehouse (if there is room).
		for pack in e["satchel"]:
			if p["village"]["storehouse"].size() < storage_capacity():
				p["village"]["storehouse"].append(pack)
	else:
		p["stats"]["lost"] = int(p["stats"]["lost"]) + 1
	p["expedition"] = null
	# Never leave the player with nothing: wanderers gather at an empty fire.
	if p["village"]["armies"].is_empty():
		var army := PackRules.starter_army(db, take_uids(10), randi())
		army["name"] = "The Wanderers"
		p["village"]["armies"].append(army)
	save()
