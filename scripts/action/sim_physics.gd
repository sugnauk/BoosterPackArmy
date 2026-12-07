class_name SimPhysics
extends RefCounted
## Physics & elemental attacks (design v2 §18), owned by the BattleSim (sim.phys) and kept apart from its movement and
## formation code: the sim calls in at a few hooks (a unit made or reset, a shot fired or landing, each step).
## - Ballistic shots: lobs, siege and cannon fly an arc (height drawn, not simulated against anything), scattered more
##   the farther they go, and hit whoever stands where they land, of either side (friendly fire).
## - Impacts: a siege boulder rolls on and a cannonball ploughs on along its line, losing energy per man; blasts and big
##   chargers (trample) knock men down: flung along an impulse (cut by their mass), lying, then getting up, fighting
##   none of the while.
## - Fire: men catch fire (damage over time, a short panic, spreading at a low chance), the ground burns in patches that
##   hurt anyone inside and leave a scorch; rain and snow shorten it. Frost slows, poison clouds sicken, smoke spoils aim.
## - Projectiles look like their weapons and behave like them ("shots" in the data, each unit's from "unit_shots"):
##   arrows and javelins arc and stick where they land a while, stones skip on, grenades roll and then burst, rockets
##   weave, fire pots shatter into burning ground; what a hit throws up (sparks, dust, scorch) is an "imp" event.
## Who gets what comes from data/deck/physics.json (tools/build_physics.py), by body type, then archetype, then the
## unit's own "phys" field; the same for both sides. Everything is pooled packed arrays with fixed caps (the knocked
## down, the patches): nothing per soldier runs while he is standing, unburnt and unslowed.

const PATH := "res://data/deck/physics.json"
const SHOT := {"": 0, "lob": 1, "siege": 2, "cannon": 3}
const M_STRAIGHT := 0
const M_LOB := 1
const M_SIEGE := 2
const M_CANNON := 3
const M_ROLL := 4
const M_PLOUGH := 5
const M_BOUNCE := 6  # a sling stone skipping on (may hit one more man)
const M_FUSE := 7  # a grenade rolling, about to burst
const IMP := {"spark": 1, "dust": 2, "scorch": 3, "splash": 4, "flash": 5}
const Q_FIRE := 1
const Q_FROST := 2
const Q_POISON := 3
const Q_SMOKE := 4

static var _data := {}

var sim: BattleSim
var D: Dictionary
var on := true  # (tests: off reproduces the battles from before)
# per unit
var spec := PackedInt32Array()  # index into specs (-1: no effects)
var specs: Array = []
var _spec_ix := {}
var mass := PackedFloat32Array()
var kv := PackedVector2Array()  # the knocked-down man's slide (sim px / s)
var kz := PackedFloat32Array()  # his height in the air (sim px)
var kvz := PackedFloat32Array()
var down := PackedFloat32Array()  # seconds left flung, lying and getting up (0 standing)
var down0 := PackedFloat32Array()  # ... of how many
var slow := PackedFloat32Array()  # seconds left slowed
var tcd := PackedFloat32Array()  # a charger's trample spent: seconds until it can bowl men over again
var grace := PackedFloat32Array()  # a man just up again: seconds before he can be knocked down again
var knocked := PackedInt32Array()  # who is down now (at most knock.cap)
var panic := {}  # unit -> [seconds left, away from]
# per shot (the sim's projectile slots)
var pmode := PackedByteArray()
var ph := PackedFloat32Array()  # apex height
var pt := PackedFloat32Array()  # whole flight time
var pe := PackedFloat32Array()  # energy left (rolling, ploughing)
var pspec := PackedInt32Array()
var phit: Array = []  # per slot: the men a rolling or ploughing shot already went through
var plook := PackedInt32Array()  # what it looks like (index into shots)
# what shots look like and do (physics.json "shots"); each unit's (by its squad's "shot")
var shots: Array = []
var _shot_ix := {}
var _pk_name := PackedStringArray()  # BattleSim.PK names by number
var kind_shot := PackedInt32Array()  # by the sim's projectile kind (BattleSim.PK): for shooters with no look of their own
var look := PackedInt32Array()  # per unit
# stuck arrows and javelins: a ring (at most shots_fx.stuck, scaled by the graphics preset)
var stk_pos := PackedVector2Array()
var stk_ang := PackedFloat32Array()
var stk_look := PackedInt32Array()
var stk_end := PackedFloat32Array()  # when it goes (the clock)
var stk_t0 := PackedFloat32Array()  # when it struck (the clock: its quiver is drawn from this)
var stk_next := 0
var clock := 0.0
var _bounce: Array = []  # [slot, look]: stones to skip on, started after this step's landings
# ground patches (a fixed pool)
var qpos := PackedVector2Array()
var qr := PackedFloat32Array()
var qt := PackedFloat32Array()
var qt0 := PackedFloat32Array()
var qkind := PackedByteArray()
var qn := 0
var _acc := 0.0
var _spread_acc := 0.0
var rng := RandomNumberGenerator.new()  # its own stream: the battle's own rolls stay as they were
var stats := {"knocked": 0, "ploughed": 0, "ignited": 0, "patches": 0, "ff": 0.0, "blind": 0, "stepped": 0,
	"hit": 0.0, "ig_shot": 0, "ig_blast": 0, "ig_pot": 0, "ig_blow": 0, "ig_ability": 0, "ig_ground": 0, "ig_spread": 0}


static func data() -> Dictionary:
	if _data.is_empty():
		var f := FileAccess.open(PATH, FileAccess.READ)
		if f:
			_data = JSON.parse_string(f.get_as_text())
	return _data


## A unit's effects: its body type's, then its archetype's, then its own; with its mass. {} when it has none.
static func resolve(body: String, arch: String, own: Dictionary) -> Dictionary:
	var P := data()
	if P.is_empty():
		return {}
	var out := {}
	out.merge((P["bodies"] as Dictionary).get(body, {}), true)
	out.merge((P["arch"] as Dictionary).get(arch, {}), true)
	out.merge(own, true)
	var M: Dictionary = P["mass"]
	out["mass"] = float(own.get("mass", M.get(body, M["default"])))
	return out


## An ability's effects (fire, frost, poison, smoke) by its id.
static func ability(id: String) -> Dictionary:
	var P := data()
	return (P.get("abilities", {}) as Dictionary).get(id, {}) if not P.is_empty() else {}


func _init(s: BattleSim, seed_: int = 1) -> void:
	sim = s
	rng.seed = seed_ * 13 + 5
	D = data()
	on = not D.is_empty()
	# (one cap on every device: the battle must not depend on the graphics preset; the presets only draw less)
	var cap := int(D["fire"]["patch_cap"]) if on else 0
	qpos.resize(cap)
	qr.resize(cap)
	qt.resize(cap)
	qt0.resize(cap)
	qkind.resize(cap)
	if on:
		_load_shots()


func _load_shots() -> void:
	var S: Dictionary = D.get("shots", {})
	for nm in S:
		_shot_ix[nm] = shots.size()
		shots.append(S[nm])
	var KS: Dictionary = D.get("kind_shots", {})
	kind_shot.resize(BattleSim.PK.size())
	_pk_name.resize(BattleSim.PK.size())
	for kn in BattleSim.PK:
		kind_shot[int(BattleSim.PK[kn])] = int(_shot_ix.get(str(KS.get(kn, "")), -1))
		_pk_name[int(BattleSim.PK[kn])] = kn
	var n := Gfx.cap(int(D["shots_fx"]["stuck"]), 16)  # (a ring of what is drawn: by the graphics preset)
	stk_pos.resize(n)
	stk_ang.resize(n)
	stk_look.resize(n)
	stk_end.resize(n)
	stk_end.fill(-1.0)
	stk_t0.resize(n)


## A unit's shot look by its card (DeckCards.sim_squad): "" when it has none of its own (it then shoots its kind's).
## A unit's look by its key in physics.json "unit_shots" (a monster: "mon:<id>"), for units spawned without a squad.
func set_look(i: int, key: String) -> void:
	if on and i < look.size():
		look[i] = int(_shot_ix.get(str((D.get("unit_shots", {}) as Dictionary).get(key, "")), -1))


static func shot_of(key: String) -> String:
	var P := data()
	return str((P.get("unit_shots", {}) as Dictionary).get(key, "")) if not P.is_empty() else ""


func k(sec: String, key: String) -> float:
	return float(D[sec][key])


# ------------------------------------------------------------------ units
func grow() -> void:
	spec.append(-1)
	mass.append(1.0)
	kv.append(Vector2.ZERO)
	kz.append(0.0)
	kvz.append(0.0)
	down.append(0.0)
	down0.append(0.0)
	slow.append(0.0)
	look.append(-1)
	tcd.append(0.0)
	grace.append(0.0)


func reset(i: int) -> void:
	spec[i] = -1
	mass[i] = 1.0
	down[i] = 0.0
	kz[i] = 0.0
	slow[i] = 0.0
	look[i] = -1
	tcd[i] = 0.0
	grace[i] = 0.0
	panic.erase(i)


## A unit made from a squad (DeckCards.sim_squad's "phys"): its effects and mass; the slower pace.
func assign(i: int, s: Dictionary) -> void:
	if not on:
		return
	look[i] = int(_shot_ix.get(str(s.get("shot", "")), -1))
	var P: Dictionary = s.get("phys", {})
	mass[i] = float(P.get("mass", 1.0))
	if (sim.flags[i] & BattleSim.F_BOSS) != 0:
		mass[i] = maxf(mass[i], 8.0)
	sim.speed[i] *= k("pace", "move")
	var sig := JSON.stringify(P)
	if P.size() <= 1:
		spec[i] = -1
		return
	if not _spec_ix.has(sig):
		_spec_ix[sig] = specs.size()
		specs.append(P)
	spec[i] = int(_spec_ix[sig])


func fx_of(i: int, key: String) -> float:
	if i < 0 or i >= spec.size() or spec[i] < 0:
		return 0.0
	return float((specs[spec[i]] as Dictionary).get(key, 0.0))


## Movement and attack speed (frost).
func speed_k(i: int) -> float:
	return k("frost", "slow_k") if slow[i] > 0.0 else 1.0


## The charge build-up runs slower (the slower pace, §18.9).
func charge_k() -> float:
	return k("pace", "charge") if on else 1.0


func is_down(i: int) -> bool:
	return down[i] > 0.0


## Knock man j down: an impulse (sim px / s) cut by his mass. Too light a push only staggers him.
func knock(j: int, impulse: Vector2) -> void:
	if not on or sim.alive[j] == 0 or (sim.flags[j] & (BattleSim.F_GENERAL | BattleSim.F_FLY)) != 0:
		return
	if (sim.flags[j] & BattleSim.F_BOSS) != 0:
		sim.stun[j] = maxf(sim.stun[j], 0.15)
		return
	var v := impulse / maxf(0.5, mass[j])
	if v.length() < k("knock", "min_kb"):
		sim.stun[j] = maxf(sim.stun[j], 0.25)
		return
	if down[j] <= 0.0 and grace[j] > 0.0:
		return  # just up again: he braces himself
	if down[j] <= 0.0 and knocked.size() >= int(D["knock"]["cap"]):
		sim.stun[j] = maxf(sim.stun[j], 0.4)
		return
	v = v.limit_length(k("knock", "max_fly") * k("knock", "friction"))
	kv[j] = v
	kvz[j] = minf(140.0, v.length() * 0.45)
	kz[j] = 0.0
	var t := k("knock", "down_t") + k("knock", "getup_t") + kvz[j] / 300.0 * 2.0
	if down[j] <= 0.0:
		knocked.append(j)
	down[j] = t
	down0[j] = t
	sim.stun[j] = maxf(sim.stun[j], t)
	sim.vel[j] = Vector2.ZERO
	stats["knocked"] += 1
	sim._ev("knock", {"pos": sim.pos[j], "i": j, "team": sim.team[j], "v": v.length()})


## How a knocked-down man is drawn: [tilt (0 upright .. PI/2 flat), lift (sim px), the direction he falls (angle)].
func pose(i: int) -> Vector3:
	if i >= down.size() or down[i] <= 0.0:
		return Vector3.ZERO
	var el := down0[i] - down[i]
	var up := k("knock", "getup_t")
	var tilt := PI * 0.5 * minf(1.0, el / 0.25)
	if down[i] < up:
		tilt *= down[i] / up  # getting up
	return Vector3(tilt, kz[i], kv[i].angle() if kv[i].length_squared() > 1.0 else 0.0)


## Set man j alight (src: who did it; why: how, for the stats: shot, blast, pot, blow, ability, ground, spread).
func ignite(j: int, src: int, from: Vector2, why := "shot") -> void:
	if not on or sim.alive[j] == 0 or (sim.flags[j] & BattleSim.F_GENERAL) != 0:
		return
	var boss := (sim.flags[j] & BattleSim.F_BOSS) != 0
	var dps := sim.mhp[j] * k("fire", "burn_dps") * (0.12 if boss else 1.0)
	var t := k("fire", "burn_t") * _wet()
	if not sim.burning.has(j):
		stats["ignited"] += 1
		stats["ig_" + why] += 1
		sim._ev("ignite", {"pos": sim.pos[j], "i": j, "team": sim.team[j]})
		if not boss and mass[j] < 3.0:
			panic[j] = [k("fire", "panic_t"), from]
	sim.burning[j] = [dps, t, src, 1]  # (the 1: on fire, drawn in flames; a burn keyword's sear is 3 long)


func _wet() -> float:
	return float((D["fire"]["wet_k"] as Dictionary).get(sim.weather, 1.0))


## A patch of burning (or frozen, poisoned, smoky) ground. Merges into one nearby of its kind; when the pool is full the
## one with least time left gives way.
func add_patch(p: Vector2, r: float, kind: int, t: float = -1.0) -> void:
	if not on or qpos.is_empty():
		return
	if t < 0.0:
		t = k("fire", "patch_t") * (_wet() if kind == Q_FIRE else 1.0)
	var mg := k("fire", "patch_merge")
	for q in qn:
		if qkind[q] == kind and qpos[q].distance_to(p) < mg:
			qr[q] = minf(qr[q] + r * 0.25, r * 1.6)
			qt[q] = maxf(qt[q], t)
			qt0[q] = maxf(qt0[q], qt[q])
			return
	var at := qn
	if qn >= qpos.size():
		at = 0
		for q in qn:
			if qt[q] < qt[at]:
				at = q
	else:
		qn += 1
	qpos[at] = p
	qr[at] = r
	qt[at] = t
	qt0[at] = t
	qkind[at] = kind
	stats["patches"] += 1
	sim._ev("patch", {"pos": p, "r": r, "kind": kind})


## Whether p stands in a patch of `kind` (pathing: a man wants out of fire).
func patch_at(p: Vector2, kind: int) -> int:
	for q in qn:
		if qkind[q] == kind and qpos[q].distance_squared_to(p) < qr[q] * qr[q]:
			return q
	return -1


## Whether the line from a to b passes through a smoke cloud (it blocks sight: shots through it mostly go astray).
func _through_smoke(a: Vector2, b: Vector2) -> bool:
	for q in qn:
		if qkind[q] != Q_SMOKE:
			continue
		var c := qpos[q]
		var ab := b - a
		var u := clampf((c - a).dot(ab) / maxf(1.0, ab.length_squared()), 0.0, 1.0)
		if (a + ab * u).distance_squared_to(c) < qr[q] * qr[q]:
			return true
	return false


# ------------------------------------------------------------------ shots
func _grow_shots() -> void:
	while pmode.size() < sim.ppos.size():
		pmode.append(0)
		ph.append(0.0)
		pt.append(0.0)
		pe.append(0.0)
		pspec.append(-1)
		plook.append(-1)
		phit.append(PackedInt32Array())


## A shot just fired from slot k (by src, at `to`): its flight. Lobbed and siege shots scatter with range and arc.
func shot(k_: int, src: int, from: Vector2, to: Vector2) -> void:
	_grow_shots()
	pmode[k_] = M_STRAIGHT
	pspec[k_] = spec[src] if src >= 0 and src < spec.size() else -1
	ph[k_] = 0.0
	pt[k_] = 0.0
	plook[k_] = -1
	if not on:
		return
	# the shooter's own look for its own attack; a boss's patterns by the boss ("boss:<id>:<kind>"); anything else
	# (an ability's javelin from a musketeer, a monster's fan of spit) by its kind
	var lk := -1
	if src >= 0 and src < look.size():
		var bid := str((sim.boss_info.get(src, {}) as Dictionary).get("id", ""))
		if bid != "" and sim.proj[src] != sim.pkind[k_]:
			lk = int(_shot_ix.get(str((D.get("unit_shots", {}) as Dictionary).get("boss:%s:%s" % [bid, _pk_name[sim.pkind[k_]]], "")), -1))
		elif sim.proj[src] < 0 or sim.proj[src] == sim.pkind[k_]:
			lk = look[src]
		elif look[src] >= 0 and sim.team[src] != 0 and (sim.pkind[k_] == BattleSim.PK["spit"] or sim.pkind[k_] == BattleSim.PK["fire"]):
			lk = look[src]  # (an army's shooter on the monster AI fires a generic "spit"/"fire": it throws its own weapon)
	if lk < 0 and sim.pkind[k_] < kind_shot.size():
		lk = kind_shot[sim.pkind[k_]]
	plook[k_] = lk
	var L: Dictionary = shots[lk] if lk >= 0 else {}
	var sh: int = int(SHOT.get(str((specs[pspec[k_]] as Dictionary).get("shot", "")), 0)) if pspec[k_] >= 0 else 0
	if sh == M_STRAIGHT and str(L.get("mode", "")) == "lob":
		sh = M_LOB  # (a grenade, a mortar bomb, a fire pot: lobbed whoever throws it)
	if str(L.get("mode", "")) == "direct":
		sh = M_STRAIGHT  # (a beam, a rail slug, a rocket: flat, even from a siege engine; it still bursts, below)
	if sh == M_STRAIGHT and L.has("wobble"):
		sim.pvel[k_] = sim.pvel[k_].rotated(rng.randfn(0.0, float(L["wobble"]) * 0.06))  # a rocket's wander
	var spd := sim.pvel[k_].length()
	if sh == M_STRAIGHT and _through_smoke(from, to) and rng.randf() < k("smoke", "miss"):
		sim.pvel[k_] = sim.pvel[k_].rotated(rng.randf_range(0.25, 0.6) * (1.0 if rng.randf() < 0.5 else -1.0))
		stats["blind"] += 1  # (can't see the mark through the smoke: it goes astray)
	if sh == M_STRAIGHT:
		if sim.pkind[k_] != BattleSim.PK["bullet"]:
			var pk := k("pace", "arrow")
			sim.pvel[k_] *= pk
			sim.plife[k_] /= pk
		# arrows, javelins and stones fly an arc (drawn: they still land where they were aimed)
		if L.has("arc"):
			pt[k_] = sim.plife[k_]
			ph[k_] = (to - from).length() * float(L["arc"])
		return
	var B: Dictionary = D["ballistic"]
	var d := to - from
	var dl := d.length()
	var dir := d / maxf(1.0, dl)
	var sg := maxf(float(B["min_scatter"]), float(B["scatter_k"]) * dl)
	var land := to + dir * rng.randfn(0.0, sg * float(B["long_k"])) + dir.orthogonal() * rng.randfn(0.0, sg)
	var d2 := land - from
	spd *= k("pace", "shot")
	sim.pvel[k_] = d2.normalized() * spd
	sim.plife[k_] = maxf(0.1, d2.length() / spd)
	pt[k_] = sim.plife[k_]
	pmode[k_] = sh
	ph[k_] = d2.length() * float(B["apex_cannon" if sh == M_CANNON else "apex_k"])
	if sim.paoe[k_] <= 0.0:
		sim.paoe[k_] = 18.0
	phit[k_] = PackedInt32Array()


## A shot's height above the ground now (sim px), for drawing.
func height(k_: int) -> float:
	return height_at(k_, sim.plife[k_]) if k_ < sim.plife.size() else 0.0


## Shot k's height with `life` seconds of flight left (the drawing's in-between frames).
func height_at(k_: int, life: float) -> float:
	if k_ >= pmode.size() or pmode[k_] >= M_ROLL or pt[k_] <= 0.0:
		return 0.0
	var u := clampf(1.0 - life / pt[k_], 0.0, 1.0)
	return 4.0 * ph[k_] * u * (1.0 - u)


## A shot of slot k lands: true when this module dealt with it (the sim's own straight-shot hit is skipped).
## Bursts hit everyone in reach, either side, and knock them down; a boulder rolls on, a ball ploughs on.
func land(k_: int, src: int) -> bool:
	if k_ >= pmode.size() or pmode[k_] == M_STRAIGHT:
		_straight_fx(k_, src)
		if not on or k_ >= plook.size() or plook[k_] < 0:
			return false
		var SL: Dictionary = shots[plook[k_]]
		_impact(SL, sim.ppos[k_])
		if SL.has("stick"):
			stick(sim.ppos[k_], sim.pvel[k_].angle(), plook[k_], float(SL["stick"]))
		if SL.has("shatter"):
			_shatter(sim.ppos[k_], src)
		if SL.has("bounce"):
			_bounce.append([k_, sim.ppos[k_], sim.pvel[k_], sim.pdmg[k_] * k("shots_fx", "bounce_k")])
		var PS: Dictionary = specs[pspec[k_]] if pspec[k_] >= 0 else {}
		var bl := maxf(float(SL.get("blast", 0.0)), float(PS.get("blast", 0.0)))
		if bl > 0.0:
			# a rocket, a missile or a siege engine's beam bursts where it lands: like a shell, either side, men knocked down
			_burst(k_, src, bl, PS)
			return true
		return false
	var SL2: Dictionary = shots[plook[k_]] if k_ < plook.size() and plook[k_] >= 0 else {}
	if SL2.has("fuse"):
		# a grenade: it rolls on a moment, then bursts (in roll())
		pmode[k_] = M_FUSE
		_roll_start(k_, k("shots_fx", "fuse_roll"), k("shots_fx", "fuse_roll") * float(SL2["fuse"]))
		return true
	var P: Dictionary = specs[pspec[k_]] if pspec[k_] >= 0 else {}
	_burst(k_, src, maxf(float(P.get("blast", 0.0)), float(SL2.get("blast", 0.0))), P)
	_impact(SL2, sim.ppos[k_])
	if SL2.has("shatter"):
		_shatter(sim.ppos[k_], src)
	var p := sim.ppos[k_]
	match int(pmode[k_]):
		M_SIEGE:
			pmode[k_] = M_ROLL
			_roll_start(k_, k("roll", "speed"), k("roll", "len"))
			return true
		M_CANNON:
			pmode[k_] = M_PLOUGH
			_roll_start(k_, k("plough", "speed"), k("plough", "len"))
			sim._ev("skip", {"pos": p})
			return true
	pmode[k_] = M_STRAIGHT
	return true


## A burst where shot k lands: everyone in reach, either side, hurt (less at the edge) and knocked down by `blast`.
func _burst(k_: int, src: int, blast: float, P: Dictionary) -> void:
	var p := sim.ppos[k_]
	var r := maxf(sim.paoe[k_], 16.0)
	var tm := int(sim.pteam[k_])
	sim._ev("boom", {"pos": p, "r": r, "kind": sim.pkind[k_]})
	for j in sim.units_in(p, r, -1):
		var dd := sim.pos[j].distance_to(p)
		var fall := clampf(1.0 - dd / maxf(1.0, r), 0.25, 1.0)
		_hit(j, sim.pdmg[k_] * fall, src, tm)
		if blast > 0.0:
			var away := sim.pos[j] - p
			if away.length_squared() < 0.25:
				away = Vector2.from_angle(rng.randf() * TAU)  # (right under it: flung any way)
			knock(j, away.normalized() * k("knock", "blast_kb") * blast * fall)
	_elements(P, p, r, src, "blast")


## A fire pot or a fireball breaks where it lands: burning ground, and the men there may catch.
func _shatter(p: Vector2, src: int) -> void:
	add_patch(p, k("fire", "patch_r") * 0.8, Q_FIRE)
	for j in sim.units_in(p, 14.0, -1):
		if rng.randf() < 0.5:
			ignite(j, src, p, "pot")


## What a landing throws up (sparks off armour, dust, scorch, a splash, a flash): an "imp" event, only now and then
## (imp_p) where many shots land, every time for the heavy ones.
func _impact(SL: Dictionary, p: Vector2) -> void:
	if SL.has("imp") and rng.randf() < float(SL.get("imp_p", 0.2)):
		sim._ev("imp", {"pos": p, "kind": int(IMP.get(str(SL["imp"]), 2))})


## An arrow or a javelin stuck where it fell (in the ground or a shield), for `t` seconds: drawn only (a fixed ring;
## the oldest gives way).
func stick(p: Vector2, ang: float, lk: int, t: float) -> void:
	if stk_pos.is_empty():
		return
	var at := stk_next
	stk_next = (stk_next + 1) % stk_pos.size()
	stk_pos[at] = p + Vector2.from_angle(ang) * rng.randf_range(-2.0, 3.0)
	stk_ang[at] = ang + rng.randf_range(-0.25, 0.25)
	stk_look[at] = lk
	stk_end[at] = clock + t * rng.randf_range(0.8, 1.2)
	stk_t0[at] = clock


func _roll_start(k_: int, spd: float, ln: float) -> void:
	var dir := sim.pvel[k_].normalized()
	sim.pvel[k_] = dir * spd
	sim.plife[k_] = ln / spd
	pe[k_] = 1.0
	phit[k_] = PackedInt32Array()
	sim.palive[k_] = 1
	sim.pfree.erase(k_)


## A rolling boulder or ploughing ball moves on: every man in its path takes what energy it has left, and is flung.
func roll(k_: int, dt: float) -> void:
	if pmode[k_] == M_BOUNCE or pmode[k_] == M_FUSE:
		_skip(k_, dt)
		return
	var plough := pmode[k_] == M_PLOUGH
	var sec := "plough" if plough else "roll"
	sim.ppos[k_] += sim.pvel[k_] * dt
	sim.plife[k_] -= dt
	var src := sim.psrc[k_]
	if src >= 0 and (src >= sim.n or sim.alive[src] == 0):
		src = -1
	var H: PackedInt32Array = phit[k_]
	for j in sim.units_in(sim.ppos[k_], k(sec, "r"), -1):
		if H.has(j):
			continue
		H.append(j)
		_hit(j, sim.pdmg[k_] * pe[k_] * (0.8 if plough else 0.6), src, int(sim.pteam[k_]))
		var side := sim.pvel[k_].normalized()
		var off := (sim.pos[j] - sim.ppos[k_]).normalized()
		knock(j, (side * 0.7 + off * 0.5).normalized() * k("knock", "blast_kb") * pe[k_] * (0.8 if plough else 0.6))
		pe[k_] -= k(sec, "loss") * clampf(mass[j], 0.5, 4.0)
		if plough:
			stats["ploughed"] += 1
		sim._ev("plough", {"pos": sim.pos[j], "i": j})
		if pe[k_] <= float(D["plough"]["min"]):
			break
	phit[k_] = H
	if plough and int(sim.plife[k_] * 4.0) != int((sim.plife[k_] + dt) * 4.0):
		pe[k_] -= k("plough", "skip_loss") * 0.5
		sim._ev("skip", {"pos": sim.ppos[k_]})
	if sim.plife[k_] <= 0.0 or pe[k_] <= float(D["plough"]["min"]) or sim._tile_blocked(sim.ppos[k_]):
		sim.palive[k_] = 0
		pmode[k_] = M_STRAIGHT
		sim.pfree.append(k_)


## A skipping stone (hits the first foe in its way, then stops) or a grenade rolling to its burst.
func _skip(k_: int, dt: float) -> void:
	sim.ppos[k_] += sim.pvel[k_] * dt
	sim.pvel[k_] *= exp(-3.0 * dt)
	sim.plife[k_] -= dt
	var src := sim.psrc[k_]
	if src >= 0 and (src >= sim.n or sim.alive[src] == 0):
		src = -1
	var done := sim.plife[k_] <= 0.0 or sim._tile_blocked(sim.ppos[k_])
	if pmode[k_] == M_BOUNCE and not done:
		var j := sim.nearest(sim.ppos[k_], 6.0, 1 - int(sim.pteam[k_]))
		if j >= 0:
			sim.damage(j, sim.pdmg[k_], src, true)
			done = true
	if not done:
		return
	if pmode[k_] == M_FUSE:
		var SL: Dictionary = shots[plook[k_]] if plook[k_] >= 0 else {}
		_burst(k_, src, float(SL.get("blast", 0.5)), specs[pspec[k_]] if pspec[k_] >= 0 else {})
		_impact(SL, sim.ppos[k_])
	sim.palive[k_] = 0
	pmode[k_] = M_STRAIGHT
	sim.pfree.append(k_)


func _hit(j: int, amount: float, src: int, tm: int) -> void:
	if sim.team[j] == tm:
		amount *= float(D["friendly_fire"]["k"])
		stats["ff"] = float(stats["ff"]) + amount
		if amount > 0.0:
			sim._ev("ff", {"pos": sim.pos[j], "i": j, "team": tm})
	if amount > 0.0:
		stats["hit"] = float(stats["hit"]) + amount
		sim.damage(j, amount, src, true)


## A straight shot's elements (a fire arrow, a mage's bolt): ignite whom it hits, maybe the ground.
func _straight_fx(k_: int, src: int) -> void:
	if not on or k_ >= pspec.size() or pspec[k_] < 0:
		return
	var P: Dictionary = specs[pspec[k_]]
	if P.has("ignite") or P.has("patch") or P.has("slow"):
		_elements(P, sim.ppos[k_], 12.0, src)


## Fire, frost, poison and smoke where a shot or a blow lands (chances from the shooter's or the ability's data).
func _elements(P: Dictionary, p: Vector2, r: float, src: int, why := "shot") -> void:
	if P.is_empty():
		return
	var ig := float(P.get("ignite", 0.0))
	var sl := float(P.get("slow", 0.0))
	if ig > 0.0 or sl > 0.0:
		for j in sim.units_in(p, maxf(12.0, r), -1):
			if ig > 0.0 and rng.randf() < ig:
				ignite(j, src, p, why)
			if sl > 0.0 and rng.randf() < sl:
				slow[j] = k("frost", "slow_t")
	if float(P.get("patch", 0.0)) > 0.0 and rng.randf() < float(P["patch"]):
		add_patch(p, k("fire", "patch_r"), Q_FIRE)
	if float(P.get("cloud", 0.0)) > 0.0:
		add_patch(p, k("poison", "cloud_r"), Q_POISON, k("poison", "cloud_t"))
	if float(P.get("smoke", 0.0)) > 0.0:
		add_patch(p, k("smoke", "r"), Q_SMOKE, k("smoke", "t"))


## A melee blow landed by src on j: its elements (a dragon's bite, a fire brand).
func blow(src: int, j: int) -> void:
	if src < 0 or src >= spec.size() or spec[src] < 0:
		return
	var P: Dictionary = specs[spec[src]]
	var ig := float(P.get("ignite", 0.0))
	if ig > 0.0 and rng.randf() < ig * 0.5:
		ignite(j, src, sim.pos[src], "blow")
	var sl := float(P.get("slow", 0.0))
	if sl > 0.0 and rng.randf() < sl:
		slow[j] = k("frost", "slow_t")


## An ability cast (fire breath, greek fire, fire arrows, gas, smoke): its elements from physics.json "abilities",
## along a cone or breath, or where it is aimed.
func ability_cast(id: String, S: Dictionary, from: Vector2, dir: Vector2, tp: Vector2, src: int) -> void:
	var P := ability(id)
	if P.is_empty() or not on:
		return
	if str(S.get("kind", "")) == "cone":
		var ln := float(S.get("len", 60.0))
		for u in [0.45, 0.9]:
			_elements(P, from + dir * ln * u, maxf(14.0, ln * 0.3), src, "ability")
	else:
		_elements(P, tp, float(S.get("r", 30.0)), src, "ability")


# ------------------------------------------------------------------ each step
func tick(dt: float) -> void:
	if not on:
		return
	clock += dt
	# sling stones landed this step skip on (their slot is still free: nothing fires between the landings and now)
	for B in _bounce:
		var k_ := int(B[0])
		if sim.palive[k_] == 1 or not sim.pfree.has(k_):
			continue
		sim.pfree.erase(k_)
		sim.palive[k_] = 1
		sim.ppos[k_] = B[1]
		sim.pvel[k_] = (B[2] as Vector2).normalized() * 110.0
		sim.plife[k_] = k("shots_fx", "bounce_len") / 110.0
		sim.pdmg[k_] = float(B[3])
		pmode[k_] = M_BOUNCE
		ph[k_] = 0.0
	_bounce.clear()
	# the knocked down: slide, fly, lie, get up
	var fr := exp(-k("knock", "friction") * dt)
	var q := 0
	while q < knocked.size():
		var i := knocked[q]
		if sim.alive[i] == 0 or down[i] <= 0.0:
			grace[i] = k("knock", "grace_t")
			down[i] = 0.0
			kz[i] = 0.0
			knocked.remove_at(q)
			continue
		down[i] -= dt
		if kv[i].length_squared() > 1.0:
			var np := sim.pos[i] + kv[i] * dt
			if not sim._tile_blocked(np):
				sim.pos[i] = np
			kv[i] *= fr
		if kz[i] > 0.0 or kvz[i] > 0.0:
			kvz[i] -= 600.0 * dt
			kz[i] = maxf(0.0, kz[i] + kvz[i] * dt)
			if kz[i] <= 0.0:
				kvz[i] = 0.0
		q += 1
	# the panicking: run from the fire
	if not panic.is_empty():
		for i in panic.keys():
			var P: Array = panic[i]
			P[0] = float(P[0]) - dt
			if sim.alive[i] == 0 or float(P[0]) <= 0.0:
				panic.erase(i)
				continue
			var away: Vector2 = (sim.pos[i] - (P[1] as Vector2)).normalized()
			var np: Vector2 = sim.pos[i] + away * sim.speed[i] * 0.9 * dt
			if not sim._tile_blocked(np):
				sim.pos[i] = np
			sim.stun[i] = maxf(sim.stun[i], dt * 1.5)
	# frost wears off
	_acc += dt
	if _acc >= 0.25:
		var st := _acc
		_acc = 0.0
		for i in range(1, sim.n):
			if slow[i] > 0.0:
				slow[i] -= st
			if tcd[i] > 0.0:
				tcd[i] -= st
			if grace[i] > 0.0:
				grace[i] -= st
		_patches(st)
		_trample_all()
	_spread_acc += dt
	if _spread_acc >= 1.0:
		_spread_acc = 0.0
		_spread()


func _patches(dt: float) -> void:
	var q := 0
	while q < qn:
		qt[q] -= dt
		if qt[q] <= 0.0:
			if qkind[q] == Q_FIRE:
				sim._ev("scorch", {"pos": qpos[q], "r": qr[q]})
			qn -= 1
			qpos[q] = qpos[qn]
			qr[q] = qr[qn]
			qt[q] = qt[qn]
			qt0[q] = qt0[qn]
			qkind[q] = qkind[qn]
			continue
		match int(qkind[q]):
			Q_FIRE:
				for j in sim.units_in(qpos[q], qr[q], -1):
					if (sim.flags[j] & BattleSim.F_FLY) != 0:
						continue
					sim.damage(j, sim.mhp[j] * k("fire", "patch_dps") * dt * ((0.12 if (sim.flags[j] & BattleSim.F_BOSS) != 0 else 1.0)), -1, true)
					if rng.randf() < k("fire", "ground_p") * dt:
						ignite(j, -1, qpos[q], "ground")
					# and men walk out of it (not the big beasts, nor the knocked down): a short dash away from its heart
					if mass[j] < 3.0 and down[j] <= 0.0 and not panic.has(j) and (sim.flags[j] & BattleSim.F_GENERAL) == 0:
						panic[j] = [k("fire", "step_t"), qpos[q]]
						stats["stepped"] += 1
			Q_POISON:
				for j in sim.units_in(qpos[q], qr[q], -1):
					sim.damage(j, sim.mhp[j] * k("poison", "dps") * dt * ((0.12 if (sim.flags[j] & BattleSim.F_BOSS) != 0 else 1.0)), -1, true)
			Q_FROST:
				for j in sim.units_in(qpos[q], qr[q], -1):
					slow[j] = maxf(slow[j], 0.5)
		q += 1


## Fire jumps from the burning to men beside them (at a low chance a second): only from men truly ablaze (not a burn
## keyword's sear), and to one man at most each time, so in a packed crowd it smoulders on instead of sweeping it.
func _spread() -> void:
	if sim.burning.is_empty():
		return
	var r := k("fire", "spread_r")
	var pr := k("fire", "spread_p")
	for i in sim.burning.keys():
		if sim.alive[i] == 0 or (sim.burning[i] as Array).size() < 4:
			continue
		for j in sim.units_in(sim.pos[i], r, -1):
			if j != i and not sim.burning.has(j) and rng.randf() < pr:
				ignite(j, -1, sim.pos[i], "spread")
				break


## Big chargers bowl men aside (both sides): a charging beast or rider moving fast pushes away lighter men in its path.
func _trample_all() -> void:
	var kmax := int(D["knock"]["trample_max"])
	for i in range(1, sim.n):
		if spec[i] < 0 or sim.alive[i] == 0 or down[i] > 0.0 or tcd[i] > 0.0:
			continue
		var tr := float((specs[spec[i]] as Dictionary).get("trample", 0.0))
		if tr <= 0.0 or sim.vel[i].length() < sim.speed[i] * 0.8:
			continue
		var dir := sim.vel[i].normalized()
		var hit := 0
		for j in sim.units_in(sim.pos[i] + dir * 12.0, 14.0 + 4.0 * tr, 1 - sim.team[i]):
			if mass[j] >= mass[i] * 0.5 or (sim.flags[j] & BattleSim.F_BOSS) != 0 or down[j] > 0.0 or grace[j] > 0.0:
				continue
			var side := (sim.pos[j] - sim.pos[i]).normalized()
			if side.dot(dir) < 0.2:
				continue
			var aside := dir.orthogonal() * signf(dir.orthogonal().dot(side) + 0.001)
			sim.damage(j, sim.dmg[i] * k("knock", "trample_dmg"), i, false)
			knock(j, (aside * 0.8 + dir * 0.6).normalized() * k("knock", "trample_kb") * tr * mass[j])
			hit += 1
			if hit >= kmax:
				break
		if hit > 0:
			tcd[i] = k("knock", "trample_cd")  # its charge is spent: it bowls men over again only after a fresh run
