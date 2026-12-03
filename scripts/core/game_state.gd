class_name GameState
extends Node
## The profile: loads, upgrades and saves it. The game's state lives in p["bpa"] (scripts/action/progress.gd, the
## Town in scripts/town/town_rules.gd); the older top-level fields are kept for old saves (Progress.ensure reads them once).
## Every mutating call ends with save(), so each change is one atomic step on disk.

signal changed
signal saved

const VERSION := 1
const WEB_KEY := "booster_pack_army_profile_v1"
var save_path := "user://profile.json"
var db: DataDB
var p: Dictionary = {}
var muted_saves := false  # demo previews never write
var bpa_note := ""  # one-time message for the camp (migration, interrupted run)
var home_away := {}  # what the village earned while the game was closed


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
	save()


func setting(key: String) -> Variant:
	return p["settings"].get(key)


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


# ------------------------------------------------------------------ the old village's silver (pre-deckbuilder saves)
## Caught up once on load so an old save's Silver is complete before Progress.ensure turns it into Gold.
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
