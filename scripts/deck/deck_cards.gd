class_name DeckCards
extends RefCounted
## Cards and stacks for the deckbuilder. A card is a squad: a source (monster / faction unit / commander), a rarity
## variant and a troop count. Cards of the same unit and rarity merge into one stack on a tile.

const RAR := ["common", "uncommon", "rare", "epic", "legendary", "mythic", "secret"]


static func key(c: Dictionary) -> String:
	var k := "%s|%s|%d|%s|%d" % [c["src"], c["id"], int(c.get("u", 0)), c["r"], int(c.get("split", 0))]
	# a Valour card fights apart from plain copies (its stats and its Order differ)
	if CardFinish.is_valour(c):
		k += "|v"
	# an Ascended Myth troop stands apart from fresh copies of it
	return k + ("|a%d" % int(c["asc"]) if int(c.get("asc", 0)) > 0 else "")


## The soldier a card is, whatever its rarity, finish or split: copies of one unit share it. Style sets count distinct
## units, and a support's or economy card's effect counts once per unit (DeckRun.resolve(), econ()).
static func unit_key(c: Dictionary) -> String:
	return "%s|%s|%d" % [c["src"], c["id"], int(c.get("u", 0))]


static func rar_i(r: String) -> int:
	return RAR.find(r)


## A recruit id as the v2 roster knows it: an old recruit's id (v0.0.77 and before) becomes the troop that took it
## over (recruits.json "aliases", DeckRun.REC_ALIASES); a retired card keeps its own id.
static func rec_id(db: DataDB, id: String) -> String:
	var U: Dictionary = db.deck_rec["units"]
	if U.has(id):
		return id
	return str((db.deck_rec.get("aliases", {}) as Dictionary).get(id, id))


## Make a card. src: "recruit" (id = a soldier from your pool, data/deck/recruits.json), "monster" (a Warband recruit),
## "faction" (an enemy army's unit: id = faction id, u = unit index 0-4), "basic" (an era's shared enemy: id = era) or
## "commander".
static func make(db: DataDB, src: String, id: String, u: int, r: String, fin: String = "") -> Dictionary:
	if src == "recruit":
		id = rec_id(db, id)
	var c := {"src": src, "id": id, "u": u, "r": r, "fin": fin}
	c["n"] = troops_per_card(db, c)
	return c


## Which of the four card designs (tools/gen_card_frames.py) a card wears: the age it was won in (its "age" stamp, or the
## run's current age): Vintage for ages 1-3, Royal 4-5, Neon 6-8, Crystal 9.
static func design(c: Dictionary, run_age: int = 1) -> String:
	var a := int(c.get("age", run_age))
	if a <= 3:
		return "vintage"
	if a <= 6:
		return "royal"  # the Age of Myth, Medieval Warfare, Exploration and Gunpowder
	if a <= 9:
		return "neon"
	return "crystal"


## A "live" card has a moving picture: every Legendary, Mythic and Secret card, and any card with the live flag (a rare
## cosmetic drop from packs; it changes nothing in battle).
static func is_live(c: Dictionary) -> bool:
	return rar_i(str(c["r"])) >= 4 or bool(c.get("live", false))


## The chance that a pack card comes out live.
const LIVE_CHANCE := 0.04


## A boss from a boss pack leads this many of their army's troops (one company, on one plot).
const SQUADRON := 3
## ...each worth this many of the old squadron's troops (it was six: the boss's company keeps its weight).
const SQUADRON_K := 2.0

## The most soldiers one card (and one plot's stack) musters: single digits. What a card would bring beyond it makes
## its soldiers stronger instead (weight).
const MAX_TROOPS := 9


## The soldiers a card musters, 1 to MAX_TROOPS.
static func troops_per_card(db: DataDB, c: Dictionary) -> int:
	return clampi(int(round(raw_troops(db, c))), 1, MAX_TROOPS)


## A card's soldiers before the cap: the data's count ("n", tools/build_roster.py and build_recruits.py) times its
## rarity, mechanic and finish.
static func raw_troops(db: DataDB, c: Dictionary) -> float:
	var RUN: Dictionary = db.deck_run
	match str(c["src"]):
		"monster":
			return float(db.deck_m[c["id"]]["n"])
		"commander":
			return 1.0 + (SQUADRON if c.has("skin") else 0)  # a beaten boss leads a squadron of their own troops
		"recruit":
			return float(db.deck_rec["units"][c["id"]]["n"]) * (1.25 if str(c.get("fin", "")) != "" else 1.0)
		"basic":
			var Ab: Dictionary = RUN["arch"][RUN["basics"][c["id"]][int(c["u"])]["arch"]]
			return float(Ab["n"]) * float(RUN["qual"][c["r"]][0])
	var F: Dictionary = db.deck_f[c["id"]]
	var A: Dictionary = RUN["arch"][F["units"][int(c["u"])]["arch"]]
	var q: Array = RUN["qual"][c["r"]]
	var n := float(A["n"]) * float(q[0])
	if F["mechanic"] == "numbers":
		n *= 2.0
	if str(c.get("fin", "")) != "":
		n *= 1.25
	return n


## An enemy company of archetype A from `chunk` of its wave's soldiers (DeckRun.soldiers_for): its share of the wave
## by the unit's authored troops (n x k: swarms many, beasts and guns few). Each soldier carries the wave's "worth".
static func enemy_soldiers(_db: DataDB, A: Dictionary, chunk: int) -> int:
	return maxi(1, int(round(chunk * clampf(float(A["n"]) * float(A.get("k", 1.0)) / 8.0, 0.15, 3.0))))


## How many of the data's per-troop stats one soldier of this card carries (its HP, ATK and shield scale by it): the
## data's k (each soldier stands for k of the troops first authored) and, on your own cards (they carry their "n"),
## what the card would muster over its soldier count. A card's power is its old troops' power, in fewer soldiers.
## The enemy's cards (no "n") weigh 1: their soldiers carry their wave's "worth" instead (DeckRun.soldiers_for).
static func weight(db: DataDB, c: Dictionary) -> float:
	if not c.has("n"):
		return 1.0
	var RUN: Dictionary = db.deck_run
	var k := 1.0
	match str(c["src"]):
		"monster":
			k = float(db.deck_m[c["id"]].get("k", 1.0))
		"commander":
			if c.has("skin"):
				k = (1.0 + SQUADRON * SQUADRON_K) / (1.0 + SQUADRON)
		"recruit":
			k = float(db.deck_rec["units"][c["id"]].get("k", 1.0))
		"basic":
			k = float(RUN["arch"][RUN["basics"][c["id"]][int(c["u"])]["arch"]].get("k", 1.0))
		_:
			k = float(RUN["arch"][db.deck_f[c["id"]]["units"][int(c["u"])]["arch"]].get("k", 1.0))
	if str(c["src"]) != "commander":
		k *= raw_troops(db, c) / float(troops_per_card(db, c))
	return k


## The art id of the army a card is shown as (its name, model and card art): a captured Endless card's army
## ("army_art", DeckRun.captured: its skin is the raw Endless stage), else its skin; -1 for none. Display only: the
## card's skin keeps everything it fights with.
static func look_art(c: Dictionary) -> int:
	if c.has("army_art"):
		return int(c["army_art"])
	var sk := int(c.get("skin", -1))
	if str(c.get("src", "")) == "faction" and CampaignAges.endless_art(sk) > 0 \
			and str(CampaignAges.skin_def(sk).get("fid", "")) != str(c.get("id", "")):
		# a card captured in Endless before cards carried their army: its skin is the raw stage (past the campaign, or
		# a Myth army's art id that isn't its army), so it shows the army that led that stage
		return CampaignAges.endless_art(sk)
	return sk


## An army's look over a card (c["skin"] = the army's art id, CampaignAges): its unit's name and sprites, or {} when
## none. Faction unit u (0-4) wears the army's unit u, an era basic wears its sixth type, a commander its boss.
## `look`: by the army the card is shown as (look_art) rather than its skin.
static func skin_of(db: DataDB, c: Dictionary, look := false) -> Dictionary:
	if not c.has("skin"):
		return {}
	var SK: Dictionary = (db.campaign.get("skins", {}) as Dictionary).get(str(look_art(c) if look else int(c["skin"])), {})
	if SK.is_empty():
		return {}
	match str(c["src"]):
		"commander":
			if SK.get("boss") == null and str(SK.get("boss_art", "")) != "":
				# the army's own leader strip (tools/gen_leaders.py) until its army art arrives
				var bn := str(SK.get("boss_name", ""))
				return {"name": bn, "sprite": str(SK["boss_art"])} if bn != "" else {}
			return SK["boss"] if SK.get("boss") != null else {}
		"basic":
			var U6: Array = SK["units"]
			return U6[5] if U6.size() > 5 else {}
		"faction":
			var U: Array = SK["units"]
			var u := int(c.get("u", 0))
			return U[u] if u < U.size() else {}
	return {}


## Combat stats for one troop of this card, plus its effects.
static func stats(db: DataDB, c: Dictionary) -> Dictionary:
	var st := _stats(db, c)
	# fewer, stronger soldiers: each carries its share of the card's troops (weight)
	var w := weight(db, c)
	if w != 1.0:
		for key in ["hp", "dmg", "shield"]:
			st[key] = float(st[key]) * w
	# Valour (CardFinish): +20% ATK and HP, and its Order (a buff aura the battle already knows)
	if CardFinish.is_valour(c):
		var vm := CardFinish.valour_mult()
		st["hp"] = float(st["hp"]) * vm
		st["dmg"] = float(st["dmg"]) * vm
		var vfx := CardFinish.valour_fx()
		if not vfx.is_empty():
			(st["fx"] as Array).append(vfx)
	var S := skin_of(db, c)
	if not S.is_empty():
		st["name"] = str(S["name"])
		st["sprite"] = str(S["sprite"])
		st["tint"] = [1, 1, 1]
		st["group"] = "w%d_%s" % [int(c["skin"]), str(S["name"])]
		var views := {}
		for v in ["se", "ne", "front", "back"]:
			if S.has(v):
				views[v] = str(S[v])
		st["views"] = views
	elif str(c["src"]) == "faction" and c.has("skin"):
		st["name"] = title(db, c)  # a captured unit of an army whose art hasn't arrived: named as its model (display only)
	return st


static func _stats(db: DataDB, c: Dictionary) -> Dictionary:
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
			var desc := "Commander. %s: %s. Allies of the %s within 2 tiles deal +25%% damage." % [F["mech_name"], F["mech_desc"], F["name"]]
			if c.has("skin"):
				# a beaten boss: no command aura; their squadron fights smarter instead
				fx.append({"k": "tactics"})
				desc = "Leads a squadron of %d of their own troops, who fight smarter: they gang up on the wounded, pull back when hurt and keep their distance when they shoot." % SQUADRON
			else:
				fx.append({"k": "command", "r": 2, "v": 0.25})
			return {"name": F["commander"], "hp": 45.0 * float(q[1]), "dmg": 8.0 * float(q[1]), "iv": 1.0, "rng": 2, "shield": 10.0, "fx": fx,
				"role": "front", "sprite": "res://assets/gen/deck/%s_cmd.png" % c["id"], "tint": [1, 1, 1],
				"desc": desc,
				"group": "cmd_" + str(c["id"]), "faction": c["id"]}
		"recruit":
			var U: Dictionary = db.deck_rec["units"][c["id"]]
			var m := pow(float(db.deck_rec["rarity_step"]), maxi(0, rar_i(c["r"]) - rar_i(U["r"]))) * (1.15 if str(c.get("fin", "")) != "" else 1.0)
			# a Myth troop that Ascended (DeckRun.retrain): the stats of a later age, x1.14 per step
			m *= pow(float(db.deck_rec.get("age_k", 1.14)), int(c.get("asc", 0)))
			# until a troop has its own picture it wears the old recruit's it took over, or its class's placeholder
			# (recruits.json "sprite"); its card art and 2D group follow "art" (tools/build_recruits.py)
			var art := str(U.get("art", "")) if str(U.get("art", "")) != "" else str(c["id"])
			return {"name": U["name"], "hp": float(U["hp"]) * m, "dmg": float(U["dmg"]) * m, "iv": float(U["iv"]), "rng": int(U["rng"]),
				"shield": 0.0, "fx": (U["fx"] as Array).duplicate(true), "role": "back" if str(U["cat"]) in ["ranged", "support", "economy"] else "front",
				"sprite": "res://assets/gen/deck/rec_%s.png" % str(U.get("sprite", c["id"])), "tint": [1, 1, 1], "desc": U["desc"], "group": "rec_" + art,
				"faction": "recruit"}
		"basic":
			var BU: Dictionary = RUN["basics"][c["id"]][int(c["u"])]
			var BA: Dictionary = RUN["arch"][BU["arch"]]
			var bq := float(RUN["qual"][c["r"]][1])
			return {"name": BU["name"], "hp": float(BA["hp"]) * bq, "dmg": float(BA["dmg"]) * bq, "iv": float(BA["iv"]), "rng": int(BA["rng"]),
				"shield": float(BA.get("shield", 0)) * bq, "fx": (BA.get("fx", []) as Array).duplicate(true), "role": BA["role"],
				"sprite": "res://assets/gen/deck/basic_%s_%d.png" % [c["id"], int(c["u"])], "tint": c.get("tint", [1, 1, 1]), "desc": "",
				"group": "basic_%s_%d" % [c["id"], int(c["u"])], "faction": "basic"}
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
	var S := skin_of(db, c, true)
	if not S.is_empty():
		return str(S["name"])
	if str(c["src"]) == "faction" and c.has("skin"):
		# a captured unit of an army whose art hasn't arrived: the name of the army's own unit it wears (Units3D), not
		# its source army's (the rules it fights with)
		var mk := Units3D.key_for_card(db, c)
		if mk != "" and str(Units3D.info(mk).get("name", "")) != "":
			return str(Units3D.info(mk)["name"])
	match str(c["src"]):
		"monster":
			return db.deck_m[c["id"]]["name"]
		"commander":
			return db.deck_f[c["id"]]["commander"]
		"recruit":
			return db.deck_rec["units"][c["id"]]["name"]
		"basic":
			return db.deck_run["basics"][c["id"]][int(c["u"])]["name"]
	var F: Dictionary = db.deck_f[c["id"]]
	return "%s: %s" % [F["variants"][rar_i(c["r"])], F["units"][int(c["u"])]["name"]]


static func describe(db: DataDB, c: Dictionary, fx: Array) -> String:
	if c["src"] == "recruit":
		return str(db.deck_rec["units"][c["id"]]["desc"])
	if c["src"] == "faction":
		var F: Dictionary = db.deck_f[c["id"]]
		# the army it was taken from (a captured unit), else its source army
		var LA: Dictionary = (db.campaign.get("skins", {}) as Dictionary).get(str(look_art(c)), {}) if c.has("skin") else {}
		var t: String = str(LA.get("army", F["name"])) + "."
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
		"recruit":
			return str(db.deck_rec["units"][c["id"]]["body"])
		"basic":
			return str(db.deck_run["basics"][c["id"]][int(c["u"])]["body"])
	return str(db.deck_f[c["id"]]["units"][int(c["u"])]["body"])


## The card's category: brawler, reach, ranged, support, economy (player only) or elite (enemy only).
static func cat(db: DataDB, c: Dictionary) -> String:
	match str(c["src"]):
		"recruit", "monster":
			return str(db.deck_rec["units"].get(c["id"], {}).get("cat", "reach"))
		"commander":
			return "elite"
		"basic":
			return str(db.deck_run["basics"][c["id"]][int(c["u"])]["cat"])
	return str(db.deck_f[c["id"]]["units"][int(c["u"])].get("cat", "reach"))


## The card's age set ("age1".."age10"; "retired" for an old card): a troop's age, or for a captured enemy unit its
## army's age (DeckRun.captured sets "set"); enemy cards in a wave have none.
static func style(db: DataDB, c: Dictionary) -> String:
	if str(c["src"]) in ["recruit", "monster"]:
		return str(db.deck_rec["units"].get(c["id"], {}).get("style", ""))
	return str(c.get("set", ""))


## The look dictionary (weapon, helm...) used to pick projectiles.
static func look(db: DataDB, c: Dictionary) -> Dictionary:
	match str(c["src"]):
		"faction":
			return db.deck_f[c["id"]]["units"][int(c["u"])].get("look", {})
		"recruit":
			return db.deck_rec["units"][c["id"]].get("look", {})
		"basic":
			return db.deck_run["basics"][c["id"]][int(c["u"])].get("look", {})
	return {}


## Battle keywords that change damage, folded into a card's Attack before the battle (see DeckRun.resolve()).
## The Binder's age-set bonus for the power badge ({troops page id: %}, BinderRules.collection_bonus): set from the
## profile when a run starts and when the Binder changes; {} for bots and tests.
static var collection := {}


## A card's power: one number to compare cards at a glance (the POWER badge top right on every face, the army tray, the
## inspector). Real strength from the battle's own numbers: per soldier sqrt(attack per second x health) after the
## rarity step, finish, Valour (stats), the troop keywords' attack multipliers, Seasoned ranks (resolve's "vet") and the
## collection bonus, weighed by its role (data/deck/power.json), times the troops, 1-999. raw: the plain
## troops x sqrt(attack per second x health), the rating's input (tools/power_sims.gd). Board effects (buffs, sets) are left out: they depend on where the card stands. troops and vet: a
## stack's (stack_power); by default the card's own.
static func power(db: DataDB, c: Dictionary, troops := -1, vet := -1.0, raw := false) -> int:
	var st := stats(db, c)
	var n := float(troops if troops >= 0 else int(c.get("n", 1)))
	var v := vet if vet > 0.0 else float(c.get("vet", 1.0))
	v *= 1.0 + BinderRules.card_bonus_pct(collection, c) / 100.0  # the Binder's age-set bonus (HP and attack)
	var atk := float(st["dmg"]) * v
	for km in keyword_mult(db, st["fx"]):
		atk *= float(km[1])
	var hp := (float(st["hp"]) + float(st.get("shield", 0.0))) * v
	var dps := atk / maxf(0.2, float(st.get("iv", 1.0)))
	var base := sqrt(maxf(0.0, dps * hp))
	var P := power_data()
	if raw or not P.has("coef"):
		return clampi(int(round(n * base)), 1, 999)
	# the role-aware rating (tools/power_fit.py, calibrated against quick battles): what a soldier of this card is
	# worth in battle from its toughness and damage, its range, speed, block, multi-hit, charge and support, and its
	# own ability; times its troops
	var C: Dictionary = P["coef"]
	var fx := {}
	for e in st["fx"]:
		fx[str(e["k"])] = true
	var U: Dictionary = db.deck_rec["units"].get(str(c.get("id", "")), {}) if str(c.get("src", "")) == "recruit" else {}
	var spd := float(sim_squad(db, c).get("speed", 62.0)) / 60.0
	var multi := 1.0 if (fx.has("splash") or fx.has("cleave") or fx.has("chain")) else 0.0
	var sup := 1.0 if (cat(db, c) == "support" or fx.has("buff")) else 0.0
	var x := float(C["a"]) + float(C["base"]) * log(maxf(base, 0.01)) + float(C["rng"]) * log(maxf(1.0, float(st["rng"]))) \
		+ float(C["spd"]) * spd + float(C["blk"]) * float(U.get("block", 0)) / 100.0 + float(C["multi"]) * multi \
		+ float(C["charge"]) * (1.0 if fx.has("charge") else 0.0) + float(C["sup"]) * sup
	var ab := float((P["abil"] as Dictionary).get(str(c.get("id", "")), 1.0)) if not U.is_empty() else 1.0
	return clampi(int(round(float(P["k"]) * n * exp(x) * ab)), 1, 999)


static var _power := {}


## The POWER rating's numbers (data/deck/power.json, tools/power_fit.py); {} without the file.
static func power_data() -> Dictionary:
	if _power.is_empty():
		var f := FileAccess.open("res://data/deck/power.json", FileAccess.READ)
		var d: Variant = JSON.parse_string(f.get_as_text()) if f else null
		_power = d if d is Dictionary else {"none": true}
	return _power


## A deployed or benched stack's power: its troops and Seasoned ranks.
static func stack_power(db: DataDB, s: Dictionary) -> int:
	return power(db, s["card"], int(s["troops"]), float(s.get("vet", 1.0)))


static func keyword_mult(db: DataDB, fx_list: Array) -> Array:
	var B: Dictionary = db.deck_run["battle"]
	var out: Array = []
	var seen := {}
	for e in fx_list:
		var k := str(e["k"])
		if seen.has(k):
			continue
		seen[k] = true
		if B["dmg_fx"].has(k) and float(B["dmg_fx"][k]) > 0.0:
			out.append([k, 1.0 + float(B["dmg_fx"][k])])
		elif k == "charge":
			out.append([k, 1.0 + minf(float(e.get("dmg", 2.0)), float(db.deck_run["charge_cap"])) * 0.1])
	return out


## One soldier of this card for the real-time battle (BattleSim): stats scaled from the card, its keywords mapped to sim
## features by data/deck/run.json "battle". `per` = how many troops this soldier stands for (big armies stay cheap).
## `res` = this stack's resolved numbers from DeckRun.resolve() ({atk, hp, fx}): when given, the soldier fights with exactly
## that Attack and Health (keyword damage bonuses were already folded in) plus any style-set battle keywords.
## The archetype of a card's unit ("" for recruits and monsters).
static func arch_of(db: DataDB, c: Dictionary) -> String:
	match str(c.get("src", "")):
		"faction":
			var F: Dictionary = db.deck_f.get(c["id"], {})
			return str(F["units"][int(c["u"])].get("arch", "")) if not F.is_empty() else ""
		"basic":
			return str(db.deck_run["basics"][c["id"]][int(c["u"])].get("arch", ""))
	return ""


## The key a card's unit has in data tables made per unit (physics.json "unit_shots"): recruit:<id>, faction:<army>:<n>,
## basic:<era>:<n>.
static func shot_key(c: Dictionary) -> String:
	match str(c.get("src", "")):
		"faction", "basic":
			return "%s:%s:%d" % [str(c["src"]), str(c["id"]), int(c.get("u", 0))]
		"recruit":
			return "recruit:" + str(c["id"])
		"monster":
			return "monster:" + str(c["id"])
	return ""


static func sim_squad(db: DataDB, c: Dictionary, per: float = 1.0, enemy_mult: float = 1.0, res: Dictionary = {}) -> Dictionary:
	var B: Dictionary = db.deck_run["battle"]
	var st := stats(db, c)
	var bd := body(db, c)
	var fx := {}
	for e in st["fx"]:
		fx[str(e["k"])] = e
	for e in res.get("fx", []):
		fx[str(e["k"])] = e
	var resolved := res.has("atk")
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
	var s := {"name": st["name"], "cls": str(st["group"]), "sprite": st["sprite"], "views": st.get("views", {}), "n": 1, "heal": 0.0, "regen": 0.0, "aura": 0.0,
		"mounted": bd == "mounted", "trample": (B["big"] as Array).has(bd), "siege": bd in ["siege", "cannon"], "rise": 0.0}
	# physics & elemental attacks (design v2 §18): by body type, archetype and the unit's own data; the same for both sides
	s["phys"] = SimPhysics.resolve(bd, arch_of(db, c), st.get("phys", {}))
	# what its shots look like (and do): from the data, by its card (physics.json "unit_shots")
	s["shot"] = SimPhysics.shot_of(shot_key(c))
	if ranged:
		proj = "arrow"
		var lk := look(db, c)
		if bd in ["siege", "cannon", "tank"]:
			proj = "bomb"
			aoe = 30.0
		elif str(lk.get("weapon", "")) == "gun" or fx.has("volley"):
			proj = "bullet"
		elif fx.has("chain"):
			proj = "bolt"
			aoe = 22.0
	if fx.has("splash") and ranged:
		aoe = maxf(aoe, 30.0)
	if fx.has("burn") and ranged:
		proj = "fire"
	if resolved:
		hp = float(res["hp"]) * float(B["hp_k"])
		dmg = float(res["atk"]) * float(B["dmg_k"])
	else:
		for km in keyword_mult(db, st["fx"]):
			dmg *= float(km[1])
	for k in B["armor_fx"]:
		if fx.has(k):
			armor += float(B["armor_fx"][k])
	if fx.has("charge"):
		role = "cavalry"
	if fx.has("mobility"):
		speed *= 1.3
	if fx.has("haste"):
		speed *= 1.0 + float(fx["haste"].get("v", 0.3))
		cd *= 1.0 - float(fx["haste"].get("v", 0.3)) * 0.5
	if fx.has("regen"):
		s["regen"] = float(fx["regen"].get("v", 0.03))
	if fx.has("raise"):
		s["rise"] = minf(0.6, float(fx["raise"].get("v", 0.15)) * 2.0)
	if fx.has("rise"):
		s["rise"] = maxf(float(s["rise"]), float(fx["rise"].get("v", 0.2)))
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
	if fx.has("tactics"):
		s["smart"] = true
	# style-set battle keywords (Vikings fury, Dragons burn, Arcane chain, Beasts flank) fight for real in BattleSim;
	# a card's own fury/burn/flank stay folded into its Attack (keyword_mult)
	var kw := {}
	for e in res.get("fx", []):
		match str(e["k"]):
			"fury", "burn", "flank":
				kw[str(e["k"])] = float(e.get("v", 0.0))
			"chain":
				kw["chain_every"] = int(e.get("every", 3))
				kw["chain_n"] = int(e.get("n", 2))
	if not kw.is_empty():
		s["kw"] = kw
	if str(c["src"]) == "commander" and c.has("skin") and enemy_mult == 1.0:
		# a beaten boss leading your troops: the first soldier is the boss as a mini figure, the rest their army's
		# front-line troops (in their own art), a little weaker than the boss
		s["lead_scale"] = 0.7
		var SK: Dictionary = (db.campaign.get("skins", {}) as Dictionary).get(str(int(c["skin"])), {})
		var U: Array = SK.get("units", [])
		if not U.is_empty() and ResourceLoader.exists(str(U[0]["sprite"])):
			var ev := {}
			for v in ["se", "ne", "front", "back"]:
				if U[0].has(v) and ResourceLoader.exists(str(U[0][v])):
					ev[v] = [str(U[0][v]), UIKit.tex(str(U[0][v])).get_height()]
			s["escort"] = {"sprite": str(U[0]["sprite"]), "views": ev, "size": UIKit.tex(str(U[0]["sprite"])).get_height(), "k": 0.55}
	# the three-quarter views (toward and away from the camera), each with its own frame size
	var vw := {}
	for v in (s.get("views", {}) as Dictionary):
		var vp := str(s["views"][v])
		if ResourceLoader.exists(vp):
			vw[v] = [vp, UIKit.tex(vp).get_height()]
	s["views"] = vw
	s["hp"] = hp * per * enemy_mult
	s["dmg"] = dmg * per * enemy_mult
	s["armor"] = clampf(armor, 0.0, 0.65)
	s["speed"] = speed
	s["cd"] = cd
	s["range"] = reach
	s["aoe"] = aoe
	s["proj"] = proj
	s["role"] = role
	# how it fights (scripts/deck/tactics.gd): where its company moves, and whom and how it hits
	s["move"] = Tactics.move_of(db, c)
	s["attack"] = Tactics.attack_of(db, c, fx, ranged, aoe, float(s["heal"]) > 0.0)
	return s
