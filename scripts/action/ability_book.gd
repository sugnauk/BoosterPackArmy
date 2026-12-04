class_name AbilityBook
extends RefCounted
## Signature abilities by unit type (data/deck/abilities.json, made by tools/build_abilities.py): which ability a
## soldier's company casts, the ability's numbers, and a boss's kit and ultimate. Static and cached.

static var _db := {}


static func data() -> Dictionary:
	if _db.is_empty():
		var f := FileAccess.open("res://data/deck/abilities.json", FileAccess.READ)
		if f:
			var d: Variant = JSON.parse_string(f.get_as_text())
			if d is Dictionary:
				_db = d
		if _db.is_empty():
			_db = {"abilities": {}, "units": {}, "groups": {}, "bosses": {}, "boss_age": {}, "ages": {}, "limits": {}}
	return _db


static func spec(id: String) -> Dictionary:
	return (data()["abilities"] as Dictionary).get(id, {})


static func limits() -> Dictionary:
	return data().get("limits", {})


## The ability of a sim squad (DeckCards.sim_squad, tagged with its 3D type by Units3D.tag_squad): by its 3D unit type,
## else its army unit ("<army>_<u>", "basic_<era>_<u>"), else by how it fights. Never empty.
static func for_squad(s: Dictionary) -> String:
	if s.has("abil"):
		return str(s["abil"])
	var D := data()
	var id := str((D["units"] as Dictionary).get(str(s.get("model", "")), ""))
	if id == "":
		id = str((D["groups"] as Dictionary).get(str(s.get("cls", "")), ""))
	if id == "":
		id = fallback(str(s.get("role", "melee")), str(s.get("proj", "")))
	s["abil"] = id
	return id


static func fallback(role: String, proj: String) -> String:
	if role == "cavalry":
		return "lance_charge"
	if role == "support":
		return "holy_light"
	if role == "ranged":
		return {"bullet": "musket_volley", "bomb": "cannon_skip", "bolt": "arcane_bolts", "fire": "fire_arrows"}.get(proj, "arrow_storm")
	return "war_cry"


## The age (1-10, CampaignAges) of a 3D unit type's army (0 when unknown).
static func age_of(model_key: String) -> int:
	return int((data()["ages"] as Dictionary).get(model_key.get_slice("/", 0), 0))


## A boss's kit: {abil: [ids], ult: id, title}. By name, else by its army's age.
static func boss_kit(name: String, model_key := "") -> Dictionary:
	var D := data()
	var B: Dictionary = D["bosses"]
	if B.has(name):
		return B[name]
	for k in B:
		if name.to_lower().contains(str(k).to_lower()):
			return B[k]
	var age := clampi(age_of(model_key), 1, 10) if model_key != "" else 2
	var K: Dictionary = (D["boss_age"] as Dictionary).get(str(age), {})
	if K.is_empty():
		return {"abil": ["arrow_storm", "war_cry"], "ult": "hidden_archers", "title": "ARROW STORM"}
	var out := K.duplicate()
	out["title"] = "%s: %s" % [name.to_upper(), str(K["title"])] if name != "" else str(K["title"])
	return out
