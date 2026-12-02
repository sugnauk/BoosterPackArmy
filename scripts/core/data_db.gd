class_name DataDB
extends Node
## Loads every tuning number from data/*.json. All prices, odds and stats live there.

var cards: Dictionary = {}
var world: Dictionary = {}
var types: Dictionary = {}
var unit_sizes: Dictionary = {}
## Round 4 (action roguelite) data.
var act: Dictionary = {}
var factions_a: Dictionary = {}
var units_a: Dictionary = {}
## Deckbuilder data (data/deck/): the 100 armies, the Monster pack and run tuning.
var deck_f: Dictionary = {}
var deck_m: Dictionary = {}
var deck_run: Dictionary = {}
var campaign: Dictionary = {}  # the 100-stage campaign: boss waves, and each stage's skin (tools/build_campaign.py)
var deck_rec: Dictionary = {}
var econ: Dictionary = {}

const RARITIES: Array[String] = ["common", "uncommon", "rare", "epic", "legendary"]
const FACTIONS: Array[String] = ["marsh", "frost", "steppe", "kiln"]


func _init() -> void:
	cards = _load_json("res://data/cards.json")
	world = _load_json("res://data/world.json")
	types = cards.get("types", {})
	var manifest: Dictionary = _load_json("res://assets/gen/manifest.json")
	unit_sizes = manifest.get("unit_sizes", {})
	act = _load_json("res://data/action.json")
	factions_a = _load_json("res://data/armies/factions.json")
	units_a = _load_json("res://data/armies/units.json")
	deck_f = _load_json("res://data/deck/factions.json")
	deck_m = _load_json("res://data/deck/monsters.json")
	deck_run = _load_json("res://data/deck/run.json")
	campaign = _load_json("res://data/deck/campaign.json")
	deck_rec = _load_json("res://data/deck/recruits.json")
	econ = _load_json("res://data/economy.json")


func arar_color(r: String) -> Color:
	var c: Array = act["rarities"].get(r, act["rarities"]["common"])["color"]
	return Color8(int(c[0]), int(c[1]), int(c[2]))


func arar_index(r: String) -> int:
	return (act["rarity_order"] as Array).find(r)


static func _load_json(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("missing data file " + path)
		return {}
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	return parsed if parsed is Dictionary else {}


func type_def(tid: String) -> Dictionary:
	return types.get(tid, {})


func faction(fid: String) -> Dictionary:
	return world["factions"].get(fid, {})


func faction_color(fid: String) -> Color:
	var c: Array = faction(fid).get("color", [200, 200, 200])
	return Color8(int(c[0]), int(c[1]), int(c[2]))


func rarity_color(r: String) -> Color:
	var c: Array = world["rarity_colors"].get(r, [200, 200, 200])
	return Color8(int(c[0]), int(c[1]), int(c[2]))


func tier(tid: String) -> Dictionary:
	return world["pack_tiers"].get(tid, {})


func exp_cfg(key: String) -> Variant:
	return world["expedition"][key]


func types_for(fid: String, rarity: String) -> Array:
	var out: Array = []
	for tid in types:
		var t: Dictionary = types[tid]
		if t["rarity"] == rarity and (fid == "crown" or t["faction"] == fid):
			out.append(tid)
	out.sort()
	return out


func ability_text(ab: String) -> String:
	return cards["abilities"].get(ab, "")


func leader_def(ab: String) -> Dictionary:
	return cards["leader_abilities"].get(ab, {})


func unit_size(tid: String) -> int:
	return int(unit_sizes.get(tid, 16))
