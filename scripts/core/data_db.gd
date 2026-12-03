class_name DataDB
extends Node
## Loads every tuning number from data/*.json. All prices, odds and stats live there.

var world: Dictionary = {}  # rarity colours (and an old save's village economy)
## The battle engine's data: the king, gear, commands, monsters, regions, stances (data/action.json) and unit classes.
var act: Dictionary = {}
var units_a: Dictionary = {}
## Deckbuilder data (data/deck/): the 100 armies, the Monster pack and run tuning.
var deck_f: Dictionary = {}
var deck_m: Dictionary = {}
var deck_run: Dictionary = {}
var campaign: Dictionary = {}  # the 100-stage campaign: boss waves, and each stage's skin (tools/build_campaign.py)
var deck_rec: Dictionary = {}
var econ: Dictionary = {}


func _init() -> void:
	world = _load_json("res://data/world.json")
	act = _load_json("res://data/action.json")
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


func rarity_color(r: String) -> Color:
	var c: Array = world["rarity_colors"].get(r, [200, 200, 200])
	return Color8(int(c[0]), int(c[1]), int(c[2]))
