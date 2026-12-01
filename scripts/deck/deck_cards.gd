class_name DeckCards
extends RefCounted
## Cards and stacks for the deckbuilder. A card is a squad: a source (monster / faction unit / commander), a rarity
## variant and a troop count. Cards of the same unit and rarity merge into one stack on a tile.

const RAR := ["common", "uncommon", "rare", "epic", "legendary", "mythic", "secret"]


static func key(c: Dictionary) -> String:
	return "%s|%s|%d|%s|%d" % [c["src"], c["id"], int(c.get("u", 0)), c["r"], int(c.get("split", 0))]


static func rar_i(r: String) -> int:
	return RAR.find(r)


## Make a card. src: "monster" (id = monster id), "faction" (id = faction id, u = unit index) or "commander".
static func make(db: DataDB, src: String, id: String, u: int, r: String, fin: String = "") -> Dictionary:
	var c := {"src": src, "id": id, "u": u, "r": r, "fin": fin}
	c["n"] = troops_per_card(db, c)
	return c


static func troops_per_card(db: DataDB, c: Dictionary) -> int:
	var RUN: Dictionary = db.deck_run
	match str(c["src"]):
		"monster":
			return int(db.deck_m[c["id"]]["n"])
		"commander":
			return 1
	var F: Dictionary = db.deck_f[c["id"]]
	var A: Dictionary = RUN["arch"][F["units"][int(c["u"])]["arch"]]
	var q: Array = RUN["qual"][c["r"]]
	var n := float(A["n"]) * float(q[0])
	if F["mechanic"] == "numbers":
		n *= 2.0
	if str(c.get("fin", "")) != "":
		n *= 1.25
	return maxi(1, int(round(n)))


## Combat stats for one troop of this card, plus its effects.
static func stats(db: DataDB, c: Dictionary) -> Dictionary:
	var RUN: Dictionary = db.deck_run
	match str(c["src"]):
		"monster":
			var M: Dictionary = db.deck_m[c["id"]]
			return {"name": M["name"], "hp": float(M["hp"]), "dmg": float(M["dmg"]), "iv": float(M["iv"]), "rng": int(M["rng"]),
				"shield": float(M.get("shield", 0)), "fx": M["fx"].duplicate(true), "role": M["role"], "sprite": "res://assets/gen/units/%s.png" % M["sprite"],
				"tint": M.get("tint", [1, 1, 1]), "desc": M["desc"], "group": c["id"], "faction": "monster"}
		"commander":
			var F: Dictionary = db.deck_f[c["id"]]
			var q: Array = RUN["qual"][c["r"]]
			var fx: Array = RUN["mechanics"][F["mechanic"]]["fx"].duplicate(true)
			fx.append({"k": "command", "r": 2, "v": 0.25})
			return {"name": F["commander"], "hp": 45.0 * float(q[1]), "dmg": 8.0 * float(q[1]), "iv": 1.0, "rng": 2, "shield": 10.0, "fx": fx,
				"role": "front", "sprite": "res://assets/gen/deck/%s_cmd.png" % c["id"], "tint": [1, 1, 1],
				"desc": "Commander. %s: %s. Allies of the %s within 2 tiles deal +25%% damage." % [F["mech_name"], F["mech_desc"], F["name"]],
				"group": "cmd_" + str(c["id"]), "faction": c["id"]}
	var F2: Dictionary = db.deck_f[c["id"]]
	var U: Dictionary = F2["units"][int(c["u"])]
	var A: Dictionary = RUN["arch"][U["arch"]]
	var q2: Array = RUN["qual"][c["r"]]
	var fx2: Array = (A.get("fx", []) as Array).duplicate(true)
	if rar_i(c["r"]) >= 1:
		fx2.append_array(RUN["mechanics"][F2["mechanic"]]["fx"].duplicate(true))
	var mult := float(q2[1]) * (1.15 if str(c.get("fin", "")) != "" else 1.0)
	return {"name": U["name"], "hp": float(A["hp"]) * mult, "dmg": float(A["dmg"]) * mult, "iv": float(A["iv"]), "rng": int(A["rng"]),
		"shield": float(A.get("shield", 0)) * mult, "fx": fx2, "role": A["role"], "sprite": "res://assets/gen/deck/%s_%d.png" % [c["id"], int(c["u"])],
		"tint": [1, 1, 1], "desc": describe(db, c, fx2), "group": "%s_%d" % [c["id"], int(c["u"])], "faction": c["id"]}


static func title(db: DataDB, c: Dictionary) -> String:
	match str(c["src"]):
		"monster":
			return db.deck_m[c["id"]]["name"]
		"commander":
			return db.deck_f[c["id"]]["commander"]
	var F: Dictionary = db.deck_f[c["id"]]
	return "%s: %s" % [F["variants"][rar_i(c["r"])], F["units"][int(c["u"])]["name"]]


static func describe(db: DataDB, c: Dictionary, fx: Array) -> String:
	if c["src"] == "faction":
		var F: Dictionary = db.deck_f[c["id"]]
		var t: String = F["name"] + "."
		if rar_i(c["r"]) >= 1:
			t += " %s: %s." % [F["mech_name"], F["mech_desc"]]
		else:
			t += " (Uncommon and up add: %s.)" % F["mech_name"]
		return t
	return ""


static func is_front(db: DataDB, c: Dictionary) -> bool:
	return stats(db, c)["role"] == "front"
