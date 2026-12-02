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


## The body type a card's soldiers use (speed and size class in battle).
static func body(db: DataDB, c: Dictionary) -> String:
	match str(c["src"]):
		"monster":
			return "monster"
		"commander":
			return "soldier"
	return str(db.deck_f[c["id"]]["units"][int(c["u"])]["body"])


## One soldier of this card for the real-time battle (BattleSim): stats scaled from the card, its keywords mapped to sim
## features by data/deck/run.json "battle". `per` = how many troops this soldier stands for (big armies stay cheap).
static func sim_squad(db: DataDB, c: Dictionary, per: float = 1.0, enemy_mult: float = 1.0) -> Dictionary:
	var B: Dictionary = db.deck_run["battle"]
	var st := stats(db, c)
	var bd := body(db, c)
	var fx := {}
	for e in st["fx"]:
		fx[str(e["k"])] = e
	var rng_t := int(st["rng"]) + int(fx.get("range", {}).get("v", 0) if fx.has("range") else 0)
	var reach_tbl: Array = B["reach"]
	var reach := float(reach_tbl[clampi(rng_t, 0, reach_tbl.size() - 1)])
	var ranged := rng_t >= 3
	var hp := float(st["hp"]) * float(B["hp_k"])
	var dmg := float(st["dmg"]) * float(B["dmg_k"])
	var armor := 0.05
	var shield := float(st["shield"])
	if shield > 0.0:
		armor += shield / (float(st["hp"]) + shield) * 0.7
	var speed := float(B["speed"].get(bd, 62))
	var cd := float(st["iv"])
	var role := "ranged" if ranged else "melee"
	var proj := ""
	var aoe := 0.0
	var s := {"name": st["name"], "cls": str(st["group"]), "sprite": st["sprite"], "n": 1, "heal": 0.0, "regen": 0.0, "aura": 0.0,
		"mounted": bd == "mounted", "trample": (B["big"] as Array).has(bd), "siege": bd in ["siege", "cannon"], "rise": 0.0}
	if ranged:
		proj = "arrow"
		var look: Dictionary = {}
		if c["src"] == "faction":
			look = db.deck_f[c["id"]]["units"][int(c["u"])].get("look", {})
		if bd in ["siege", "cannon", "tank"]:
			proj = "bomb"
			aoe = 30.0
		elif str(look.get("weapon", "")) == "gun" or fx.has("volley"):
			proj = "bullet"
		elif fx.has("chain"):
			proj = "bolt"
			aoe = 22.0
	if fx.has("splash") and ranged:
		aoe = maxf(aoe, 30.0)
	if fx.has("burn") and ranged:
		proj = "fire"
	for k in B["dmg_fx"]:
		if fx.has(k):
			dmg *= 1.0 + float(B["dmg_fx"][k])
	for k in B["armor_fx"]:
		if fx.has(k):
			armor += float(B["armor_fx"][k])
	if fx.has("charge"):
		role = "cavalry"
		dmg *= 1.0 + minf(float(fx["charge"].get("dmg", 2.0)), float(db.deck_run["charge_cap"])) * 0.1
	if fx.has("mobility"):
		speed *= 1.3
	if fx.has("haste"):
		speed *= 1.0 + float(fx["haste"].get("v", 0.3))
		cd *= 1.0 - float(fx["haste"].get("v", 0.3)) * 0.5
	if fx.has("regen"):
		s["regen"] = float(fx["regen"].get("v", 0.03))
	if fx.has("raise"):
		s["rise"] = minf(0.6, float(fx["raise"].get("v", 0.15)) * 2.0)
	if fx.has("reassemble"):
		s["rise"] = maxf(float(s["rise"]), float(fx["reassemble"].get("v", 0.3)))
	if fx.has("last_stand"):
		hp *= 1.2
	if fx.has("banner") or fx.has("horn"):
		s["aura"] = 1.5
	if fx.has("heal_adjacent"):
		role = "support"
		s["heal"] = maxf(6.0, dmg * 1.5)
		reach = maxf(reach, 40.0)
	if fx.has("command"):
		s["aura"] = 2.5
		s["scale"] = 1.3
		s["tint"] = Color(1.15, 1.05, 0.8)
	if fx.has("wall"):
		s["shield_front"] = true
	var tn: Array = st["tint"]
	if not s.has("tint"):
		s["tint"] = Color(float(tn[0]), float(tn[1]), float(tn[2]))
	# splash hits a whole packed plot: smaller blasts, and each hit counts for less
	if aoe > 0.0:
		aoe = minf(aoe, 20.0)
		dmg *= 0.45
	var tex: Texture2D = UIKit.tex(st["sprite"]) if ResourceLoader.exists(st["sprite"]) else null
	s["size"] = tex.get_height() if tex else 16
	s["hp"] = hp * per * enemy_mult
	s["dmg"] = dmg * per * enemy_mult
	s["armor"] = clampf(armor, 0.0, 0.65)
	s["speed"] = speed
	s["cd"] = cd
	s["range"] = reach
	s["aoe"] = aoe
	s["proj"] = proj
	s["role"] = role
	return s
