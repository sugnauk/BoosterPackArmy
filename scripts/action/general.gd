class_name GeneralCtl
extends RefCounted
## The player's general: movement, dodge with i-frames, a 3-hit directional combo, a charged sweep,
## block/parry, and up to two equipment abilities. Drives BattleSim's unit 0.

var sim: BattleSim
var G: Dictionary
var gear := {}  # slot -> {def, mult}
var dmg_mult := 1.0
var atk_speed := 1.0
var reach_mult := 1.0
var arc_mult := 1.0
var crit := 0.1
var move_mult := 1.0
var combo := 0
var swing_t := 0.0
var combo_t := 0.0
var hold_t := 0.0
var charging := false
var dodge_t := 0.0
var dodge_cd := 0.0
var dodge_dir := Vector2.RIGHT
var aim := Vector2.RIGHT
var ab_cd := {"relic1": 0.0, "relic2": 0.0}
var frame := -1
var events: Array = []
var cls := {}
var auto_attack := false


func setup(sim_: BattleSim, db: DataDB, loadout: Dictionary, class_id: String = "warlord") -> void:
	sim = sim_
	G = db.act["general"]
	crit = float(G["crit"])
	cls = db.act["classes"].get(class_id, db.act["classes"]["warlord"])
	var MO: Dictionary = db.act["morale"]
	sim.aura_r = float(MO["aura_r"]) * float(cls.get("aura_r", 1.0))
	sim.aura_dmg = float(MO["aura_dmg"]) * float(cls.get("aura_dmg", 1.0))
	sim.aura_heal = float(cls.get("aura_heal", 0.0))
	sim.mods["cmd_cd"] = float(sim.mods.get("cmd_cd", 0.0)) + float(cls.get("cmd_cd", 0.0))
	for slot in loadout:
		var it: Dictionary = loadout[slot]
		if it.is_empty():
			continue
		var E: Dictionary = db.act["equipment"][it["id"]]
		var m: float = float(db.act["equip_rarity"][it["r"]])
		gear[slot] = {"def": E, "mult": m, "id": it["id"]}
		match str(E["slot"]):
			"weapon":
				dmg_mult = float(E["dmg"]) * m
				atk_speed = float(E["speed"])
				reach_mult = float(E["reach"])
				arc_mult = float(E["arc"])
				crit += float(E.get("crit", 0.0))
			"armor":
				move_mult = float(E["move"])


## Retune the general for a mode (the deck battlefield's "chess king"): multipliers on damage, the charged blow,
## swing time, reach and arc, and the dodge's speed, length and cooldown; `crit` replaces the crit chance.
func tune(K: Dictionary) -> void:
	if K.is_empty():
		return
	G = G.duplicate()
	dmg_mult *= float(K.get("dmg", 1.0))
	reach_mult *= float(K.get("reach", 1.0))
	arc_mult *= float(K.get("arc", 1.0))
	atk_speed /= float(K.get("swing", 1.0))
	if K.has("crit"):
		crit = float(K["crit"])
	G["charged_dmg"] = float(G["charged_dmg"]) * float(K.get("charged", 1.0)) / float(K.get("dmg", 1.0))
	G["dodge_speed"] = float(G["dodge_speed"]) * float(K.get("dodge_speed", 1.0))
	G["dodge_time"] = float(G["dodge_time"]) * float(K.get("dodge_time", 1.0))
	G["dodge_cd"] = float(K.get("dodge_cd", G["dodge_cd"]))
	# the commander's aura: soldiers close to him hit harder and take less
	if K.has("aura_r"):
		sim.aura_r = float(K["aura_r"]) * float(cls.get("aura_r", 1.0))
	if K.has("aura_dmg"):
		sim.aura_dmg = float(K["aura_dmg"]) * float(cls.get("aura_dmg", 1.0))
	if K.has("aura_def"):
		sim.aura_def = float(K["aura_def"])


## Health/armour bonuses from gear, applied before the sim's general is created.
static func gear_stats(db: DataDB, loadout: Dictionary, base: Dictionary) -> Dictionary:
	var out := base.duplicate()
	for slot in loadout:
		var it: Dictionary = loadout[slot]
		if it.is_empty():
			continue
		var E: Dictionary = db.act["equipment"][it["id"]]
		var m: float = float(db.act["equip_rarity"][it["r"]])
		if E["slot"] == "armor":
			out["hp"] = float(out["hp"]) + float(E["hp"]) * m
			out["armor"] = float(out["armor"]) + float(E["armor"]) * m
	return out


## Army-wide modifiers from the banner.
static func banner_mods(db: DataDB, loadout: Dictionary) -> Dictionary:
	var it: Dictionary = loadout.get("banner", {})
	if it.is_empty():
		return {}
	var E: Dictionary = db.act["equipment"][it["id"]]
	var m: float = float(db.act["equip_rarity"][it["r"]])
	var out := {}
	if E.has("army_dmg"):
		out["dmg"] = float(E["army_dmg"]) * m
	if E.has("army_speed"):
		out["speed"] = float(E["army_speed"]) * m
	if E.has("army_armor"):
		out["armor"] = float(E["army_armor"]) * m
	if E.has("army_regen"):
		out["army_regen"] = float(E["army_regen"]) * m
	return out


## inp: move (Vector2 0..1), aim (Vector2 dir), attack (held), block (held), dodge (just pressed)
func update(dt: float, inp: Dictionary) -> void:
	events.clear()
	if sim.general_dead:
		return
	dodge_cd = maxf(0.0, dodge_cd - dt)
	for k in ab_cd:
		ab_cd[k] = maxf(0.0, float(ab_cd[k]) - dt)
	swing_t = maxf(0.0, swing_t - dt)
	combo_t = maxf(0.0, combo_t - dt)
	if combo_t <= 0.0:
		combo = 0
	var mv: Vector2 = inp.get("move", Vector2.ZERO)
	var a: Vector2 = inp.get("aim", Vector2.ZERO)
	if a.length() > 0.1:
		aim = a.normalized()
	elif mv.length() > 0.1:
		aim = mv.normalized()
	sim.gen_face = aim
	sim.face[0] = signf(aim.x) if absf(aim.x) > 0.05 else sim.face[0]
	frame = -1
	# dodge
	if dodge_t > 0.0:
		dodge_t -= dt
		sim.move_general(dodge_dir * float(G["dodge_speed"]), dt)
		frame = 9
		return
	if inp.get("dodge", false) and dodge_cd <= 0.0:
		dodge_dir = mv.normalized() if mv.length() > 0.1 else aim
		dodge_t = float(G["dodge_time"])
		dodge_cd = float(G["dodge_cd"])
		sim.gen_iframes = float(G["iframes"])
		charging = false
		hold_t = 0.0
		events.append("dodge")
		return
	# block
	var blocking: bool = inp.get("block", false)
	if blocking and not sim.gen_block:
		sim.gen_block_t = 0.0
	sim.gen_block = blocking
	var spd := float(sim.speed[0]) * move_mult
	if blocking:
		spd *= 0.45
		frame = 8
	# attack: tap = combo swing, hold = charged sweep on release
	var atk_held: bool = inp.get("attack", false)
	if atk_held and not blocking:
		hold_t += dt
		if hold_t > 0.18:
			charging = true
			spd *= 0.55
	else:
		if charging and hold_t >= float(G["charge_time"]):
			_charged()
		elif hold_t > 0.0 and swing_t <= 0.0:
			_swing()
		charging = false
		hold_t = 0.0
	if (inp.get("tap_attack", false) or (auto_attack and not atk_held)) and swing_t <= 0.0 and not blocking:
		if not auto_attack or sim.nearest(sim.pos[0] + aim * 14.0, float(G["reach"]) * reach_mult + 6.0, 1) >= 0:
			_swing()
	if swing_t > 0.0:
		spd *= 0.7
	sim.move_general(mv * spd, dt)
	if swing_t > 0.0 and frame < 0:
		frame = 4 if swing_t > float(G["swing_time"]) * 0.5 / atk_speed else 5


func _swing() -> void:
	var dmgs: Array = G["combo"]
	var base: float = float(dmgs[combo % dmgs.size()]) * dmg_mult * float(cls.get("dmg", 1.0))
	var last := combo % dmgs.size() == dmgs.size() - 1
	var hits := sim.gen_melee(sim.pos[0], aim, float(G["reach"]) * reach_mult, float(G["arc"]) * arc_mult * (1.2 if last else 1.0),
		base, 10.0 if last else 3.0, crit, float(G["crit_mult"]))
	swing_t = float(G["swing_time"]) / atk_speed
	combo = combo + 1
	combo_t = float(G["combo_window"]) + swing_t
	sim.atk[0] = swing_t
	events.append("swing_hit" if hits > 0 else "swing")


func _charged() -> void:
	match str(cls.get("charged", "")):
		"volley":
			for k in 7:
				var dir := aim.rotated((k - 3) * 0.12)
				sim.spawn_projectile(sim.pos[0], sim.pos[0] + dir * 200.0, 18.0 * dmg_mult, 0, "arrow", 0.0, 340.0)
			swing_t = float(G["swing_time"]) * 1.4
			sim.atk[0] = swing_t
			events.append("charged")
			return
		"heal":
			for j in sim.units_in(sim.pos[0], 110.0, 0):
				sim.hp[j] = minf(sim.mhp[j], sim.hp[j] + sim.mhp[j] * 0.25)
			sim._ev("boom", {"pos": sim.pos[0], "r": 110.0, "kind": 9})
			swing_t = float(G["swing_time"]) * 1.4
			sim.atk[0] = swing_t
			events.append("charged")
			return
	var hits := sim.gen_melee(sim.pos[0], aim, float(G["charged_reach"]) * reach_mult, 200.0,
		float(G["charged_dmg"]) * dmg_mult, 22.0, crit + 0.1, float(G["crit_mult"]))
	swing_t = float(G["swing_time"]) * 1.4
	sim.atk[0] = swing_t
	combo = 0
	events.append("charged_hit" if hits > 0 else "charged")


func charge_ratio() -> float:
	return clampf(hold_t / float(G["charge_time"]), 0.0, 1.0) if charging else 0.0


func ability_ready(slot: String) -> bool:
	return gear.has(slot) and float(ab_cd[slot]) <= 0.0


func ability_ratio(slot: String) -> float:
	if not gear.has(slot):
		return 1.0
	return float(ab_cd[slot]) / float(gear[slot]["def"]["cd"])


func use_ability(slot: String, point: Vector2) -> bool:
	if not ability_ready(slot):
		return false
	var g: Dictionary = gear[slot]
	var E: Dictionary = g["def"]
	var m: float = g["mult"]
	ab_cd[slot] = float(E["cd"])
	var p0 := sim.pos[0]
	match str(E["ability"]):
		"war_horn":
			sim.add_buff("atk_speed", 6.0, 0.4 * m)
		"firebomb":
			var to := p0 + (point - p0).limit_length(170.0)
			sim.spawn_projectile(p0, to, 60.0 * m, 0, "bomb", 42.0, 240.0)
		"blink":
			var to := p0 + aim * 110.0
			sim.pos[0] = sim._unstick(to) if not sim._tile_blocked(to) else p0 + aim * 50.0
			sim.gen_iframes = 0.35
		"totem":
			sim.hp[0] = minf(sim.mhp[0], sim.hp[0] + sim.mhp[0] * 0.3 * m)
			for j in sim.units_in(p0, 110.0, 0):
				sim.hp[j] = minf(sim.mhp[j], sim.hp[j] + sim.mhp[j] * 0.3 * m)
		"axes":
			for k in 5:
				var dir := aim.rotated((k - 2) * 0.16)
				sim.spawn_projectile(p0, p0 + dir * 150.0, 22.0 * m, 0, "axe", 0.0, 320.0)
		"stun":
			for j in sim.units_in(p0, 75.0, 1):
				sim.stun[j] = maxf(sim.stun[j], 2.0 if not (sim.flags[j] & BattleSim.F_BOSS) else 0.6)
				sim.damage(j, 15.0 * m, 0, true)
			sim._ev("boom", {"pos": p0, "r": 75.0, "kind": 9})
	events.append("ability")
	return true
