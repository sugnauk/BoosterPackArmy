class_name BattleSim
extends RefCounted
## Data-oriented real-time battle: every soldier and monster lives in packed arrays, neighbours come from a
## counting-sort spatial grid, and AI thinks on a staggered schedule. Pure logic, no nodes, so it runs headless.
## Army doctrines plug in here and change behaviour, not just numbers.

enum { R_MELEE, R_RANGED, R_CAV, R_SUPPORT, R_GENERAL, M_SWARM, M_FLANKER, M_ARMORED, M_FLYER, M_RANGED, M_BRUTE, M_CHARGER, M_CASTER, M_SHIELD, M_BURROW, M_STATIC }
enum Mode { FOLLOW, HOLD, CHARGE, RETREAT, RALLY, FEIGN }
const F_GENERAL := 1
const F_ELITE := 2
const F_BOSS := 4
const F_SPECTRAL := 8
const F_FLY := 16
const F_MOUNTED := 32
const F_TRAMPLE := 64
const F_SLAM := 128
const F_REASM := 512
const F_RISE := 1024
const F_RISEN := 2048
const F_ROUT := 4096
const F_GONE := 8192
const F_SUMMONED := 16384
const F_SHIELD := 32768
const F_MERC := 65536
const F_RIVAL := 131072
const F_SIEGE := 262144
const MROLES := {"swarm": M_SWARM, "flanker": M_FLANKER, "armored": M_ARMORED, "flyer": M_FLYER, "ranged": M_RANGED,
	"brute": M_BRUTE, "charger": M_CHARGER, "caster": M_CASTER, "shield": M_SHIELD, "burrower": M_BURROW, "static": M_STATIC}
const PK := {"arrow": 0, "bullet": 1, "bolt": 2, "spit": 3, "fire": 4, "axe": 5, "pilum": 6, "bomb": 7}
const GS := 32.0

var db: DataDB
var rng := RandomNumberGenerator.new()
var t := 0.0
var frame := 0
# map
var mw := 0
var mh := 0
var tile := 16
var blocked := PackedByteArray()
# [solids] the buildings and solid props on a deck battlefield (DeckField.solids: houses, halls, ruins, walls, towers,
# tents, a well, siege engines): add_solids stamps their footprints into `blocked`, so no man stands in or walks through
# one. `solid` marks those tiles (empty: no footprints, e.g. the action mode's maps).
var solid := PackedByteArray()
const SOLID_FIT := 24.0     # how far a box or crowd may be shifted whole to clear a footprint (sim px); then man by man
var _detour := {}           # [solids] man -> the side (+1 / -1) he is skirting an obstacle by
# [terrain hook] per map tile (mw x mh), set by DeckField from the battlefield's terrain; empty = factor 1 everywhere
var ground_k := PackedFloat32Array()    # speed: woods, fords and mud slow (flyers ignore it)
var ground_def := PackedFloat32Array()  # damage taken: high ground and cover below 1
# [ground] the battlefield's relief, per map tile (DeckField from Terrain3D; empty = a flat, dry field):
var ground_h := PackedFloat32Array()    # the ground's height (world units: a soldier is about 1.2)
var ground_w := PackedByteArray()       # 1 = in the water (a ford, a river's shallows): no charging there
const H_UNIT := 11.5        # sim px per world unit (WorldScale.U), for the slope's grade
const UPHILL_K := 1.0       # speed lost per unit of grade climbed (never below SLOPE_MIN)
const SLOPE_MIN := 0.6
const DOWNHILL_K := 0.4     # speed gained per unit of grade run down (at most +SLOPE_MAX)
const SLOPE_MAX := 0.12
const DROP_K := 0.12        # a blow's weight per world unit the striker stands above his foe (a charge's full, other blows half)
const DROP_MAX := 0.45
const RANGE_UP_K := 0.07    # a shooter's range per world unit above his target
const RANGE_UP_MAX := 0.3
var world_size := Vector2(2400, 2400)
var flow := PackedVector2Array()
var flow_stamp := PackedInt32Array()
var flow_id := 0
var _dist := PackedInt32Array()

# units
var n := 0
var pos := PackedVector2Array()
var vel := PackedVector2Array()
var slot := PackedVector2Array()
var anchor := PackedVector2Array()
var sep := PackedVector2Array()
var hp := PackedFloat32Array()
var mhp := PackedFloat32Array()
var dmg := PackedFloat32Array()
var armor := PackedFloat32Array()
var speed := PackedFloat32Array()
var cdmax := PackedFloat32Array()
var reach := PackedFloat32Array()
var cd := PackedFloat32Array()
var stun := PackedFloat32Array()
var hurt := PackedFloat32Array()
var atk := PackedFloat32Array()
var face := PackedFloat32Array()
var timer := PackedFloat32Array()
var dead_t := PackedFloat32Array()
var aoe := PackedFloat32Array()
var heal := PackedFloat32Array()
var scl := PackedFloat32Array()
var rad := PackedFloat32Array()
var prime := PackedFloat32Array()
var regen := PackedFloat32Array()
var aura := PackedFloat32Array()
var lsteal := PackedFloat32Array()
var team := PackedByteArray()
var alive := PackedByteArray()
## Render interpolation (the field steps the sim at a fixed rate and draws between steps): where every unit stood and
## whether it was alive before the last step (save_prev).
var pos_prev := PackedVector2Array()
## Every blow's damage, both sides, after armour (the deck battles slow the killing down: DeckField.BATTLE_DMG).
var dmg_scale := 1.0
## The charge at the start of a battle: while it lasts both lines run (companies and men faster, fading out over its
## last second); the field cuts it short where the lines meet.
var rush_t := 0.0
const RUSH_K := 0.7
var alive_prev := PackedByteArray()
var mstate := PackedByteArray()
var role := PackedInt32Array()
## How each soldier fights (scripts/deck/tactics.gd): its movement pattern (Tactics.MV_*) and attack pattern (Tactics.A_*)
var mpat := PackedByteArray()
var apat := PackedByteArray()
var flags := PackedInt32Array()
var target := PackedInt32Array()
var sheet := PackedInt32Array()
var squad := PackedInt32Array()
var mtype := PackedInt32Array()
var proj := PackedInt32Array()
var tint := PackedColorArray()
var cls_name: Array[String] = []
var free_list: Array[int] = []
var sheets: Array[String] = []
var sheet_size: Array[int] = []
var sheet_world: Array[float] = []  # how big a frame stands in the world (sim px); HD sprites pack 2 pixels per sim px
var sheet_views := {}  # side sheet -> [three-quarter toward, three-quarter away, front, back] (-1 when missing)
## The 3D model each unit wears (an index into `models`, "faction/unit" keys of data/deck/units3d.json), -1 for its sprite.
var model := PackedInt32Array()
var models: Array[String] = []
## Squads with fight IQ (a beaten boss leads them): they gang up on the wounded, pull back when hurt, shooters keep
## their distance. squad index -> true
var smart_sq := {}
## The first soldier made for each squad (a squad's leader, when it has an escort). squad index -> unit
var squad_lead := {}
## Smart soldiers pulled back to catch their breath. unit -> true
var falling_back := {}
var mtypes: Array[String] = []
var boss_info := {}
var blast := {}
var dash_hits := {}

# grid
var gw := 0
var gh := 0
var cstart := PackedInt32Array()
var ccount := PackedInt32Array()
var citems := PackedInt32Array()
var ccell := PackedInt32Array()

# projectiles
var ppos := PackedVector2Array()
var pvel := PackedVector2Array()
var plife := PackedFloat32Array()
var pdmg := PackedFloat32Array()
var paoe := PackedFloat32Array()
var pteam := PackedByteArray()
var pkind := PackedByteArray()
var palive := PackedByteArray()
var psrc := PackedInt32Array()
var pfree: Array[int] = []

var telegraphs: Array = []
var events: Array = []
var pending: Array = []  # [time_left, kind, idx]
var corpses: Array[int] = []

# army
var army_build := {}
var doc := {}
var mods := {}
var mode: int = Mode.FOLLOW
var mode_t := 0.0
var charge_pt := Vector2.ZERO
var fdir := Vector2.RIGHT
var gen_dir := Vector2.ZERO
var cmd_cd := {"rally": 0.0, "charge": 0.0, "hold": 0.0, "retreat": 0.0, "ability": 0.0}
var buffs := {}
var volley_clock := 0.0
var volley_now := false
var reserve := 0
var spectral := 0
var fallen := 0
var start_soldiers := 0
var field_dmg := 0.0  # run-long bonuses bought in the field (merchant)
var stats := {"kills": 0, "elites": 0, "bosses": 0, "dealt": 0.0, "lost": 0, "raised": 0, "reassembled": 0, "parries": 0}
var kills_by := {}
# general
var gen_iframes := 0.0
var gen_block := false
var gen_block_t := 0.0
var gen_face := Vector2.RIGHT
var gen_block_dr := 0.8
var gen_parry := 0.22
var general_dead := false
var difficulty := 1.0
# morale, banner aura, squads, stances, weather
var morale := PackedFloat32Array()
var aura_in := PackedByteArray()
var weather_speed := 1.0
var aura_r := 90.0
var aura_dmg := 0.25
var aura_heal := 0.0
var aura_def := 0.0  # damage taken cut for your soldiers inside the aura (the deck king's)
var squad_order := {}  # squad index -> {pos, t}
var stance := "line"
var groups := {}
var weather := "clear"
var night := false
var mon_dmg_mult := 1.0
var mon_speed_mult := 1.0
var barricade_tiles := {}  # unit -> tile index
var rival_goal := Vector2.ZERO
var rival_has_goal := false
# deckbuilder battles: squads pinned to board posts, enemies marching on the camp, per-squad stats
var posted := {}  # squad index -> true: holds its post (anchor) and ignores the general's commands
var no_rout := false  # [battalions hook] design v2: nothing panics or routs (scripts/deck/battalion_ctl.gd sets it)
var march := false  # enemies march toward the camp line instead of hunting the general
var march_y := 0.0  # the camp line (world y); an enemy that crosses it leaks
# ---- line battles (the deckbuilder's stand-off): both armies fight as companies that march, flank and charge
var line_mode := false
var line_hunt := false      # after a while every company hunts the nearest enemy anywhere
var line_freeze := false    # both lines stand still (the wave's intro)
var perch := {}             # [maps] archers on the castle's towers: unit -> [spot, height (world units)]
var comps: Array = []       # {team, ids, plan, wps, anchor, offs, speed, lock}
var unit_comp := {}         # unit -> company index
var facing := {"side": 1.4, "rear": 1.8, "front_dot": 0.35, "rear_morale": 0.06}
var flank_hits := [0, 0]    # side and rear hits landed, by the attacking team
var _flank_ev_t := 0.0
var leaks: Array[int] = []  # enemies that reached the camp this step (cleared by the caller)
var squad_dealt := {}
var squad_kills := {}
var squad_heal := {}
var unit_rise := {}  # unit -> chance to rise once
## Style-set battle keywords on your soldiers (DeckCards.sim_squad "kw"): unit -> {fury, burn, chain_every, chain_n, flank}
##   fury: +v damage x the share of its squad that has fallen; burn: a hit sets the foe alight for v of it over 3 s;
##   chain: every Nth attack also arcs to n foes near the target for half; flank: side and rear hits x(1 + v) more.
var set_kw := {}
var kw_hits := {}    # unit -> attacks made (chain)
var burning := {}    # unit -> [damage per second, seconds left, source]
var squad_made := {}  # squad index -> soldiers made
var squad_fell := {}  # squad index -> soldiers fallen
var _burn_tick := false
var unit_reasm := {}  # unit -> seconds to reassemble
var gen_kills := 0
# signature abilities (see the section at the end): which teams' companies cast them (the enemy's for now; the data is
# keyed by unit type, so the player's own units can join later), the showcase override, and the casts in flight
var fx_sink: Callable          # the 3D ability effects (AbilityFx) hear casts and impacts here
var abil_on := true
var abil_teams: Array = [1]
var abil_demo := {}          # showcase: {every: s, only: id, ult: s}
var abil_of := {}            # unit -> its ability id (deck soldiers)
var abil_q: Array = []       # scheduled impacts: [time left, pos, r, amount, cap, king cap, src, stun, knock, knock dir, foe, single]
var abil_live: Array = []    # casts in flight: [time left, big]
var abil_gap := 0.0
var abil_guard := {}         # unit -> [time left, damage cut]
var bombard := {}            # [bombard] the enemy's guns: {every, r, d (per troop), catch, kind, t (to the next)}
var troop_hp := {}           # [bombard] your soldier -> one troop's health (its health / the troops it stands for)
var form_fx := {}            # [formations] unit -> [front_dr, side_k, no_flank, flank_k, ranged_k, melee_k] (its box's)
var brace := {}              # [hold] Hold the Line: unit -> [time left, frontal cut, front dir, front_dot, charge_k, stun]
var pos_fx := {}             # [slice] live positional bonds (LiveBonds): unit -> [atk x, damage cut, frontal cut, front dir]
var gen_guard := 0.0         # [slice] the commander mode's guarded king: his damage taken is cut by this
var abil_stats := {"casts": 0, "ults": 0, "hits": 0, "dmg": 0.0, "by": {}}
var _abil_budget = null      # (abil_cast with ov.budget) the cast's damage pool, shared by its hits: {left}
var phys: SimPhysics  # physics & elemental attacks (scripts/action/sim_physics.gd, design v2 §18)
var abil_rng := RandomNumberGenerator.new()  # its own stream: switching abilities off leaves the battle's rolls as they were


func _init(db_: DataDB, map: Dictionary, seed_: int = 1) -> void:
	db = db_
	rng.seed = seed_
	abil_rng.seed = seed_ * 7 + 3
	phys = SimPhysics.new(self, seed_)
	abil_on = not Engine.has_meta("no_abil")
	if Engine.has_meta("abil_demo"):
		abil_demo = (Engine.get_meta("abil_demo") as Dictionary).duplicate()  # main.gd's showcase (?demo=fight&abil=...)
	mw = int(map.get("w", 150))
	mh = int(map.get("h", 150))
	tile = int(map.get("tile", 16))
	blocked = map.get("blocked", PackedByteArray())
	if blocked.size() != mw * mh:
		blocked = PackedByteArray()
		blocked.resize(mw * mh)
	world_size = Vector2(mw * tile, mh * tile)
	gw = int(ceil(world_size.x / GS)) + 1
	gh = int(ceil(world_size.y / GS)) + 1
	cstart.resize(gw * gh + 1)
	ccount.resize(gw * gh)
	flow.resize(mw * mh)
	flow_stamp.resize(mw * mh)
	_dist.resize(mw * mh)
	mtypes.assign(db.act["monsters"].keys())


# ------------------------------------------------------------------ setup
func sheet_index(path: String, size: int, world := -1.0) -> int:
	var k := sheets.find(path)
	if k < 0:
		sheets.append(path)
		sheet_size.append(size)
		sheet_world.append(world if world > 0.0 else float(size))
		k = sheets.size() - 1
	return k


## The models index of a "faction/unit" key ("" -> -1).
func model_index(key: String) -> int:
	if key == "":
		return -1
	var k := models.find(key)
	if k < 0:
		models.append(key)
		k = models.size() - 1
	return k


func _new_unit() -> int:
	var i := n
	n += 1
	for a in [pos, vel, slot, anchor, sep]:
		a.append(Vector2.ZERO)
	for a in [hp, mhp, dmg, armor, speed, cdmax, reach, cd, stun, hurt, atk, timer, dead_t, aoe, heal, prime, regen, aura, lsteal]:
		a.append(0.0)
	face.append(1.0)
	scl.append(1.0)
	rad.append(5.0)
	for a in [team, alive, mstate, mpat, apat]:
		a.append(0)
	for a in [role, flags, mtype, proj]:
		a.append(0)
	target.append(-1)
	sheet.append(0)
	model.append(-1)
	squad.append(-1)
	tint.append(Color.WHITE)
	morale.append(1.0)
	aura_in.append(0)
	cls_name.append("")
	ccell.append(0)
	citems.append(0)
	phys.grow()
	return i


func _reset_unit(i: int) -> void:
	vel[i] = Vector2.ZERO
	sep[i] = Vector2.ZERO
	cd[i] = rng.randf() * 0.5
	stun[i] = 0.0
	hurt[i] = 0.0
	atk[i] = 0.0
	timer[i] = 0.0
	dead_t[i] = 0.0
	prime[i] = 0.0
	regen[i] = 0.0
	aura[i] = 0.0
	lsteal[i] = 0.0
	set_kw.erase(i)
	kw_hits.erase(i)
	burning.erase(i)
	phys.reset(i)
	aoe[i] = 0.0
	heal[i] = 0.0
	mstate[i] = 0
	mpat[i] = 0
	apat[i] = 0
	target[i] = -1
	flags[i] = 0
	scl[i] = 1.0
	tint[i] = Color.WHITE
	morale[i] = 1.0
	model[i] = -1
	alive[i] = 1


## The general (index 0) plus every soldier of the army, in formation around `at`.
func setup_army(build: Dictionary, at: Vector2, gen: Dictionary) -> void:
	army_build = build
	doc = build.get("doctrine", {})
	mods = build.get("mods", {})
	var g := _new_unit()
	_reset_unit(g)
	pos[g] = at
	mhp[g] = float(gen.get("hp", 220))
	hp[g] = mhp[g]
	armor[g] = float(gen.get("armor", 0.15))
	speed[g] = float(gen.get("speed", 118))
	role[g] = R_GENERAL
	flags[g] = F_GENERAL
	rad[g] = 7.0
	sheet[g] = sheet_index("res://assets/gen/army/general.png", 24)
	cls_name[g] = "general"
	var fid: String = build.get("faction", "militia")
	groups = {"front": [], "back": [], "flank": [], "mid": []}
	var squads: Array = build.get("squads", [])
	for si in squads.size():
		for k in int(squads[si]["n"]):
			_make_soldier(squads[si], si, fid)
			start_soldiers += 1
	stance = "skirmish" if doc.get("formation", "") == "skirmish" else "line"
	_layout(groups)
	for i in range(1, n):
		pos[i] = at + slot[i] + Vector2(rng.randf_range(-3, 3), rng.randf_range(-3, 3))
		pos[i] = _unstick(pos[i])
		anchor[i] = pos[i]
	reserve = int(round(start_soldiers * float(doc.get("reserve", 0.0))))


## Register a unit's three-quarter views (s["views"] = {se: [path, size], ne: [path, size]}) beside its side sheet.
func _views(k: int, s: Dictionary) -> void:
	var V: Dictionary = s.get("views", {})
	if V.is_empty() or sheet_views.has(k):
		return
	var out: Array = []
	for v in ["se", "ne", "front", "back"]:
		out.append(sheet_index(str(V[v][0]), int(V[v][1])) if V.has(v) else -1)
	sheet_views[k] = out


## One soldier of squad `s` (index si). Used at setup and for mercenaries joining mid-run.
func _make_soldier(s: Dictionary, si: int, fid: String) -> int:
	var path: String = s.get("sprite", "res://assets/gen/army/%s_%s.png" % [fid, s["cls"]])
	var sh := sheet_index(path, int(s["size"]))
	_views(sh, s)
	var i := _new_unit()
	_reset_unit(i)
	squad[i] = si
	sheet[i] = sh
	model[i] = model_index(str(s.get("model", "")))
	cls_name[i] = s["cls"]
	mhp[i] = float(s["hp"])
	hp[i] = mhp[i]
	dmg[i] = float(s["dmg"])
	armor[i] = float(s["armor"])
	speed[i] = float(s["speed"]) * rng.randf_range(0.95, 1.05)
	cdmax[i] = float(s["cd"])
	reach[i] = float(s["range"])
	aoe[i] = float(s["aoe"])
	heal[i] = float(s["heal"])
	regen[i] = float(s["regen"])
	aura[i] = float(s["aura"])
	lsteal[i] = float(mods.get("lifesteal", 0.0))
	proj[i] = int(PK.get(s["proj"], -1)) if s["proj"] != "" else -1
	phys.assign(i, s)
	rad[i] = 5.0 if int(s["size"]) <= 16 else 10.0
	team[i] = 0
	match str(s["role"]):
		"ranged":
			role[i] = R_RANGED
		"cavalry":
			role[i] = R_CAV
		"support":
			role[i] = R_SUPPORT
		_:
			role[i] = R_MELEE
	mpat[i] = Tactics.move_id(str(s.get("move", "charge")))
	apat[i] = Tactics.attack_id(str(s.get("attack", "strike")))
	if s["mounted"]:
		flags[i] |= F_MOUNTED
	if s["trample"]:
		flags[i] |= F_TRAMPLE
	if s.get("siege", false):
		flags[i] |= F_SIEGE
	if s.get("merc", false):
		flags[i] |= F_MERC
		tint[i] = Color(0.85, 0.85, 1.0)
	if s.has("tint"):
		tint[i] = s["tint"]
	if s.has("scale"):
		scl[i] = float(s["scale"])
	if s.get("smart", false):
		smart_sq[si] = true
	if s.has("escort"):
		if not squad_lead.has(si):
			squad_lead[si] = i  # the leader: the boss as a mini figure
			scl[i] = float(s.get("lead_scale", 1.0))
		else:
			# the squadron: their army's troops, in their own art, a little weaker than the boss
			var E: Dictionary = s["escort"]
			sheet[i] = sheet_index(str(E["sprite"]), int(E["size"]))
			_views(sheet[i], E)
			model[i] = model_index(str(E.get("model", "")))
			scl[i] = 1.0
			mhp[i] *= float(E.get("k", 0.55))
			hp[i] = mhp[i]
			dmg[i] *= float(E.get("k", 0.55))
			rad[i] = 5.0 if int(E["size"]) <= 16 else 10.0
	if float(s.get("rise", 0.0)) > 0.0:
		unit_rise[i] = float(s["rise"])
	if float(s.get("reasm", 0.0)) > 0.0:
		unit_reasm[i] = float(s["reasm"])
	if s.get("shield_front", false):
		flags[i] |= F_SHIELD
	if float(doc.get("radiant", 0.0)) > 0.0 and (s["cls"] == "mage" or s["cls"] == "healer"):
		aura[i] += float(doc["radiant"]) * 0.3
	var grp := "front"
	if s.has("kw"):
		set_kw[i] = s["kw"]
	squad_made[si] = int(squad_made.get(si, 0)) + 1
	if role[i] == R_RANGED and not (flags[i] & F_MOUNTED):
		grp = "back"
	elif role[i] == R_CAV or (flags[i] & F_MOUNTED):
		grp = "flank"
	elif role[i] == R_SUPPORT or s["cls"] == "mage":
		grp = "mid"
	if groups.has(grp):
		groups[grp].append(i)
	return i


func set_stance(st: String) -> void:
	stance = st
	_layout(groups)
	_ev("stance", {"name": st})


func stance_val(key: String) -> float:
	return float(db.act["stances"].get(stance, {}).get(key, 0.0))


func _layout(groups: Dictionary) -> void:
	var spacing := {"tight": 9.0, "line": 11.0, "loose": 14.0, "skirmish": 18.0}.get(doc.get("formation", "line"), 11.0) as float
	spacing *= maxf(0.5, float(db.act["stances"].get(stance, {}).get("spacing", 1.0)))
	var place := func(ids: Array, x0: float, dirx: float, cols: int, yoff: float) -> void:
		for k in ids.size():
			var row := k / cols
			var col := k % cols
			var y := (col - (mini(cols, ids.size() - row * cols) - 1) / 2.0) * spacing + yoff
			slot[ids[k]] = Vector2(x0 + dirx * row * spacing, y)
	var front: Array = groups["front"]
	var cols := clampi(int(ceil(sqrt(front.size() * 2.5))), 3, 12)
	place.call(front, 16.0, 1.0, cols, 0.0)
	var back: Array = groups["back"]
	place.call(back, -18.0, -1.0, clampi(int(ceil(sqrt(back.size() * 2.5))), 3, 12), 0.0)
	var mid: Array = groups["mid"]
	place.call(mid, -6.0, -1.0, 4, 0.0)
	var flank: Array = groups["flank"]
	var left: Array = []
	var right: Array = []
	for k in flank.size():
		(left if k % 2 == 0 else right).append(flank[k])
	var w := cols * spacing * 0.5 + 18.0
	place.call(left, 4.0, -1.0, 3, -w)
	place.call(right, 4.0, -1.0, 3, w)


func spawn_monster(mid: String, at: Vector2, opts: Dictionary = {}) -> int:
	var M: Dictionary = db.act["monsters"][mid]
	var i: int = free_list.pop_back() if not free_list.is_empty() else _new_unit()
	_reset_unit(i)
	team[i] = 1
	pos[i] = _unstick(at)
	mtype[i] = mtypes.find(mid)
	cls_name[i] = mid
	var hpm := float(opts.get("hp", 1.0)) * difficulty
	var dmm := float(opts.get("dmg", 1.0)) * mon_dmg_mult
	mhp[i] = float(M["hp"]) * hpm
	dmg[i] = float(M["dmg"]) * dmm
	armor[i] = float(M["armor"])
	speed[i] = float(M["speed"]) * rng.randf_range(0.92, 1.08) * mon_speed_mult * float(opts.get("speed", 1.0))
	cdmax[i] = float(M["cd"])
	reach[i] = float(M["range"])
	aoe[i] = float(M.get("aoe", 0.0))
	role[i] = MROLES.get(M["role"], M_SWARM)
	proj[i] = int(PK.get(M.get("proj", ""), -1))
	phys.set_look(i, "mon:" + mid)  # (its spit or fireball; and none left over from whoever had this slot)
	var size: int = int(M["size"])
	scl[i] = float(M.get("scale", 1.0))
	sheet[i] = sheet_index("res://assets/gen/units/%s.png" % M.get("sprite", mid), size)
	if M.has("tint"):
		var tc: Array = M["tint"]
		tint[i] = Color(float(tc[0]), float(tc[1]), float(tc[2]))
	if M.get("shield", 0.0) > 0.0:
		flags[i] |= F_SHIELD
	if mid == "rival":
		flags[i] |= F_RIVAL
		mhp[i] = float(opts.get("rival_hp", M["hp"])) * hpm
	if M.get("fly", false):
		flags[i] |= F_FLY
	if M.get("slam", false):
		flags[i] |= F_SLAM
	if opts.get("summoned", false):
		flags[i] |= F_SUMMONED
	if opts.get("elite", false):
		var E: Dictionary = db.act["elite"]
		flags[i] |= F_ELITE
		mhp[i] *= float(E["hp"])
		dmg[i] *= float(E["dmg"])
		scl[i] *= float(E["scale"])
		var aff: String = opts.get("affix", "")
		if aff != "":
			var A: Dictionary = db.act["elite_affixes"][aff]
			armor[i] = minf(0.8, armor[i] + float(A.get("armor", 0.0)))
			speed[i] *= 1.0 + float(A.get("speed", 0.0))
			lsteal[i] = float(A.get("lifesteal", 0.0))
			cdmax[i] /= 1.0 + float(A.get("atk_speed", 0.0))
			mhp[i] *= 1.0 + float(A.get("hp", 0.0))
			scl[i] *= 1.0 + float(A.get("scale", 0.0))
			if A.has("death_blast"):
				blast[i] = float(A["death_blast"])
		tint[i] = Color(1.25, 0.9, 0.55)
	var bid: String = opts.get("boss", "")
	if bid != "":
		var B: Dictionary = db.act["bosses"][bid]
		flags[i] |= F_BOSS
		mhp[i] = float(B["hp"]) * hpm
		dmg[i] = float(B["dmg"]) * dmm
		scl[i] = float(B["scale"])
		cdmax[i] = 1.6
		reach[i] = 30.0
		boss_info[i] = {"id": bid, "patterns": B["patterns"], "pt": 2.5, "name": B["name"]}
		tint[i] = Color(1.15, 1.05, 1.0)
	hp[i] = mhp[i]
	rad[i] = size * 0.35 * scl[i]
	if role[i] == M_STATIC:
		var ti := int(pos[i].y / tile) * mw + int(pos[i].x / tile)
		if ti >= 0 and ti < blocked.size():
			barricade_tiles[i] = ti
			blocked[ti] = 1
	if role[i] == M_BURROW:
		stun[i] = 0.6  # erupting
	return i


## A deckbuilder enemy: an army soldier on the enemy team, with stats from the card mapping (DeckCards.sim_squad).
func spawn_deck_enemy(s: Dictionary, at: Vector2) -> int:
	var i: int = free_list.pop_back() if not free_list.is_empty() else _new_unit()
	_reset_unit(i)
	team[i] = 1
	squad[i] = -1
	pos[i] = _unstick(at)
	mtype[i] = -1
	cls_name[i] = str(s.get("name", "enemy"))
	sheet[i] = sheet_index(str(s["sprite"]), int(s["size"]))
	_views(sheet[i], s)
	model[i] = model_index(str(s.get("model", "")))
	mhp[i] = float(s["hp"]) * difficulty
	hp[i] = mhp[i]
	dmg[i] = float(s["dmg"]) * mon_dmg_mult
	armor[i] = float(s["armor"])
	speed[i] = float(s["speed"]) * rng.randf_range(0.92, 1.08) * mon_speed_mult
	cdmax[i] = float(s["cd"])
	reach[i] = float(s["range"])
	aoe[i] = float(s["aoe"])
	proj[i] = int(PK.get(s["proj"], -1)) if str(s["proj"]) != "" else -1
	phys.assign(i, s)
	match str(s["role"]):
		"ranged":
			role[i] = M_RANGED
		"cavalry":
			role[i] = M_FLANKER
		_:
			role[i] = M_SWARM
	mpat[i] = Tactics.move_id(str(s.get("move", "charge")))
	apat[i] = Tactics.attack_id(str(s.get("attack", "strike")))
	if s.get("shield_front", false):
		flags[i] |= F_SHIELD
	if s.has("tint"):
		tint[i] = s["tint"]
	scl[i] = float(s.get("scale", 1.0))
	rad[i] = (5.0 if int(s["size"]) <= 16 else 9.0) * scl[i]
	abil_of[i] = AbilityBook.for_squad(s)
	return i


## A deckbuilder boss: a big commander on the enemy team with "lane_charge" or "barrage" patterns.
func spawn_deck_boss(s: Dictionary, at: Vector2, patterns: Array, boss_name: String) -> int:
	var i := spawn_deck_enemy(s, at)
	flags[i] |= F_BOSS
	cdmax[i] = 1.6
	reach[i] = maxf(reach[i], 30.0)
	boss_info[i] = {"id": "", "patterns": patterns, "pt": 3.0, "name": boss_name}
	_abil_boss_setup(i, boss_name, str(s.get("model", "")))
	return i


# ------------------------------------------------------------------ helpers
## [terrain hook] A per-tile factor at p (1 when the array is empty).
## [ground] The ground's height at p (world units; 0 on a flat field).
## [maps] Unit i's height: the ground's, plus a tower's while he stands at his post on it (perch: unit -> [spot, h]).
func hi(i: int) -> float:
	var h := h_at(pos[i])
	if perch.has(i) and pos[i].distance_squared_to(perch[i][0]) < 36.0:
		h += float(perch[i][1])
	return h


func h_at(p: Vector2) -> float:
	if ground_h.is_empty():
		return 0.0
	return ground_h[clampi(int(p.y / tile), 0, mh - 1) * mw + clampi(int(p.x / tile), 0, mw - 1)]


## [ground] Whether p is in the water (a ford or a river's shallows).
func in_water(p: Vector2) -> bool:
	if ground_w.is_empty():
		return false
	return ground_w[clampi(int(p.y / tile), 0, mh - 1) * mw + clampi(int(p.x / tile), 0, mw - 1)] == 1


## [ground] The slope's effect on a move along v from p: slower uphill, a little quicker down.
func slope_k(p: Vector2, v: Vector2) -> float:
	if ground_h.is_empty() or v.length_squared() < 1.0:
		return 1.0
	var grade := (h_at(p + v.normalized() * tile) - h_at(p)) / (float(tile) / H_UNIT)
	if grade > 0.0:
		return maxf(SLOPE_MIN, 1.0 - UPHILL_K * grade)
	return minf(1.0 + SLOPE_MAX, 1.0 - DOWNHILL_K * grade)


## [ground] A blow's factor from the height: a striker above his foe hits harder (a charge downhill most of all); none
## from the water.
func drop_k(i: int, tg: int, charge: bool) -> float:
	if (ground_h.is_empty() and perch.is_empty()) or in_water(pos[i]):
		return 1.0
	var up := hi(i) - hi(tg)
	if up <= 0.0:
		return 1.0
	return 1.0 + minf(DROP_MAX, DROP_K * up) * (1.0 if charge else 0.5)


## [ground] A shooter's reach at a target: farther from above.
func reach_at(i: int, tg: int) -> float:
	if (ground_h.is_empty() and perch.is_empty()) or tg < 0:
		return reach[i]
	return reach[i] * (1.0 + clampf(RANGE_UP_K * (hi(i) - hi(tg)), 0.0, RANGE_UP_MAX))


func ground_at(a: PackedFloat32Array, p: Vector2) -> float:
	if a.is_empty():
		return 1.0
	return a[clampi(int(p.y / tile), 0, mh - 1) * mw + clampi(int(p.x / tile), 0, mw - 1)]


func _tile_blocked(p: Vector2) -> bool:
	var x := int(p.x / tile)
	var y := int(p.y / tile)
	if x < 0 or y < 0 or x >= mw or y >= mh:
		return true
	return blocked[y * mw + x] == 1


func _unstick(p: Vector2) -> Vector2:
	return free_pt(p)


## [solids] The nearest open ground to p (p itself when it is open): the closest point, a hair inside, of the nearest
## tile that isn't blocked (a building's footprint, a wall, the map's edge), searched ring by ring out to `reach` tiles.
func free_pt(p: Vector2, reach := 24) -> Vector2:
	if not _tile_blocked(p):
		return p
	var cx := int(floor(p.x / tile))
	var cy := int(floor(p.y / tile))
	var best := p
	var bd := INF
	for r in range(1, reach + 1):
		var lo := float((r - 1) * tile)
		if bd <= lo * lo:
			break  # (every tile of this ring is farther than the best found)
		for k in 8 * r:
			# the ring's tiles in order: top row, right column, bottom row, left column
			var x := 0
			var y := 0
			if k < 2 * r:
				x = cx - r + k
				y = cy - r
			elif k < 4 * r:
				x = cx + r
				y = cy - r + (k - 2 * r)
			elif k < 6 * r:
				x = cx + r - (k - 4 * r)
				y = cy + r
			else:
				x = cx - r
				y = cy + r - (k - 6 * r)
			if x < 0 or y < 0 or x >= mw or y >= mh or blocked[y * mw + x] == 1:
				continue
			var q := Vector2(clampf(p.x, x * tile + 2.5, (x + 1) * tile - 2.5), clampf(p.y, y * tile + 2.5, (y + 1) * tile - 2.5))
			var d := p.distance_squared_to(q)
			if d < bd:
				bd = d
				best = q
	return best


## [solids] Stamp the footprints of the field's buildings and solid props into the blocked tiles: each is
## [centre (sim px), half extents (along its own x and z), yaw] (DeckField.solids). A tile is blocked when any of nine
## points spread over it lies in a footprint, so a thin wall still closes the tiles it crosses.
func add_solids(rects: Array) -> void:
	if solid.size() != mw * mh:
		solid = PackedByteArray()
		solid.resize(mw * mh)
	for R in rects:
		var c: Vector2 = R[0]
		var he: Vector2 = R[1]
		var a: float = R[2]
		var ax := Vector2(cos(a), -sin(a))  # (the prop's own x and z axes on the ground: Basis(UP, yaw))
		var az := Vector2(sin(a), cos(a))
		var ext := Vector2(absf(ax.x) * he.x + absf(az.x) * he.y, absf(ax.y) * he.x + absf(az.y) * he.y)
		var x0 := maxi(0, int(floor((c.x - ext.x) / tile)))
		var x1 := mini(mw - 1, int(floor((c.x + ext.x) / tile)))
		var y0 := maxi(0, int(floor((c.y - ext.y) / tile)))
		var y1 := mini(mh - 1, int(floor((c.y + ext.y) / tile)))
		for y in range(y0, y1 + 1):
			for x in range(x0, x1 + 1):
				var ti := y * mw + x
				if solid[ti] == 1:
					continue
				for sp in 9:
					var d := Vector2((x + (sp % 3 + 0.5) / 3.0) * tile, (y + (sp / 3 + 0.5) / 3.0) * tile) - c
					if absf(d.dot(ax)) <= he.x and absf(d.dot(az)) <= he.y:
						solid[ti] = 1
						blocked[ti] = 1
						break


## [solids] Whether man i stands on a footprint's tile (the castle's tower archers stand on top: not in it).
func in_solid(i: int) -> bool:
	if solid.is_empty() or _perched(i):
		return false
	var x := int(pos[i].x / tile)
	var y := int(pos[i].y / tile)
	return x >= 0 and y >= 0 and x < mw and y < mh and solid[y * mw + x] == 1


## Whether man i is up on his tower (sim.perch) rather than on the ground.
func _perched(i: int) -> bool:
	return perch.has(i) and pos[i].distance_squared_to(perch[i][0]) < 36.0


## [solids] Spots for a box or a crowd, off blocked ground and keeping its shape: unchanged when all are open; else the
## whole group shifted by the least that clears every spot (up to SOLID_FIT); else each blocked spot moved to the open
## ground nearest it, spread so that no two stack.
func fit_group(pts: Array) -> Array:
	var bad := false
	for p in pts:
		if _tile_blocked(p):
			bad = true
			break
	if not bad:
		return pts
	for r in range(1, int(SOLID_FIT / 4.0) + 1):
		for k in 16:
			var o := Vector2.RIGHT.rotated(k * TAU / 16.0) * (r * 4.0)
			var clear := true
			for p in pts:
				if _tile_blocked(p + o):
					clear = false
					break
			if clear:
				return pts.map(func(p: Vector2) -> Vector2: return p + o)
	var out: Array = []
	var moved: Array = []
	for p in pts:
		if not _tile_blocked(p):
			out.append(p)
			continue
		var q := free_pt(p)
		for m in 24:
			var near := false
			for o in moved:
				if q.distance_squared_to(o) < 16.0:
					near = true
					break
			if not near:
				break
			var t := free_pt(p) + Vector2.RIGHT.rotated(m * 2.4) * (4.0 + m * 0.8)
			if not _tile_blocked(t):
				q = t
		moved.append(q)
		out.append(q)
	return out


## [solids] Every man off blocked ground before the fight: each company fitted as one (fit_group), anyone else (the
## king, his retinue, a boss) to the open ground nearest him. The tower archers stay up on their towers.
func settle_men() -> void:
	var done := {}
	for C in comps:
		var ids: Array = []
		var pts: Array = []
		for i in C["ids"]:
			done[i] = true
			if alive[i] == 1 and not (flags[i] & F_FLY) and not _perched(i):
				ids.append(i)
				pts.append(pos[i])
		var f := fit_group(pts)
		for k in ids.size():
			_place(ids[k], f[k])
	for i in n:
		if alive[i] == 1 and not done.has(i) and not (flags[i] & F_FLY) and not _perched(i) and _tile_blocked(pos[i]):
			_place(i, free_pt(pos[i]))


func _place(i: int, p: Vector2) -> void:
	if p == pos[i]:
		return
	pos[i] = p
	anchor[i] = p
	if i < pos_prev.size():
		pos_prev[i] = p


## [solids] The safety net, every tick of a line battle: a man who ends up on blocked ground anyway (thrown, pushed,
## teleported) steps out at its nearest edge instead of being stuck inside.
func _push_out() -> void:
	for i in n:
		if alive[i] == 1 and not (flags[i] & F_FLY) and _tile_blocked(pos[i]) and not _perched(i):
			pos[i] = free_pt(pos[i])


func soldiers_alive() -> int:
	var c := 0
	for i in range(1, n):
		if alive[i] == 1 and team[i] == 0 and not (flags[i] & F_SPECTRAL):
			c += 1
	return c


func monsters_alive() -> int:
	var c := 0
	for i in n:
		if alive[i] == 1 and team[i] == 1:
			c += 1
	return c


func _buff(name: String) -> float:
	var b: Array = buffs.get(name, [0.0, 0.0])
	return float(b[1]) if float(b[0]) > 0.0 else 0.0


func add_buff(name: String, time: float, val: float) -> void:
	buffs[name] = [time, val]


func _ev(kind: String, data: Dictionary) -> void:
	if fx_sink.is_valid() and (kind == "abil" or kind == "boom"):
		data["k"] = kind
		fx_sink.call(data)
	if events.size() < 400:
		data["k"] = kind
		events.append(data)


# ------------------------------------------------------------------ grid
func _build_grid() -> void:
	ccount.fill(0)
	for i in n:
		if alive[i] == 1:
			var c := clampi(int(pos[i].x / GS), 0, gw - 1) + clampi(int(pos[i].y / GS), 0, gh - 1) * gw
			ccell[i] = c
			ccount[c] += 1
	cstart[0] = 0
	var nc := gw * gh
	for c in nc:
		cstart[c + 1] = cstart[c] + ccount[c]
		ccount[c] = cstart[c]
	for i in n:
		if alive[i] == 1:
			var c := ccell[i]
			citems[ccount[c]] = i
			ccount[c] += 1


## Nearest living unit of `want` team within r of p. prefer_ranged: allies with ranged/support roles first.
func nearest(p: Vector2, r: float, want: int, prefer_ranged := false) -> int:
	var x0 := clampi(int((p.x - r) / GS), 0, gw - 1)
	var x1 := clampi(int((p.x + r) / GS), 0, gw - 1)
	var y0 := clampi(int((p.y - r) / GS), 0, gh - 1)
	var y1 := clampi(int((p.y + r) / GS), 0, gh - 1)
	var best := -1
	var bd := r * r
	var bestp := -1
	var bdp := r * r
	for cy in range(y0, y1 + 1):
		for cx in range(x0, x1 + 1):
			var c := cy * gw + cx
			for k in range(cstart[c], cstart[c + 1]):
				var j := citems[k]
				if team[j] != want or alive[j] == 0:
					continue
				var d := pos[j].distance_squared_to(p)
				if d < bd:
					bd = d
					best = j
				if prefer_ranged and d < bdp and (role[j] == R_RANGED or role[j] == R_SUPPORT):
					bdp = d
					bestp = j
	return bestp if bestp >= 0 else best


func units_in(p: Vector2, r: float, want: int) -> PackedInt32Array:
	var out := PackedInt32Array()
	var x0 := clampi(int((p.x - r) / GS), 0, gw - 1)
	var x1 := clampi(int((p.x + r) / GS), 0, gw - 1)
	var y0 := clampi(int((p.y - r) / GS), 0, gh - 1)
	var y1 := clampi(int((p.y + r) / GS), 0, gh - 1)
	var r2 := r * r
	for cy in range(y0, y1 + 1):
		for cx in range(x0, x1 + 1):
			var c := cy * gw + cx
			for k in range(cstart[c], cstart[c + 1]):
				var j := citems[k]
				if (want < 0 or team[j] == want) and alive[j] == 1 and pos[j].distance_squared_to(p) <= r2 + rad[j] * rad[j]:
					out.append(j)
	return out


func _separation(i: int) -> Vector2:
	var p := pos[i]
	var c := ccell[i]
	var cx := c % gw
	var cy := c / gw
	var push := Vector2.ZERO
	var checked := 0
	for oy in range(-1, 2):
		for ox in range(-1, 2):
			var x := cx + ox
			var y := cy + oy
			if x < 0 or y < 0 or x >= gw or y >= gh:
				continue
			var cc := y * gw + x
			for k in range(cstart[cc], cstart[cc + 1]):
				var j := citems[k]
				if j == i:
					continue
				var d := p - pos[j]
				var want := rad[i] + rad[j] + 1.0
				var l2 := d.length_squared()
				if l2 < want * want:
					checked += 1
					if l2 < 0.01:
						d = Vector2(rng.randf_range(-1, 1), rng.randf_range(-1, 1))
						l2 = 1.0
					var l := sqrt(l2)
					push += d / l * (want - l) * (2.0 if team[j] != team[i] else 1.0)
					if checked > 7:
						return push
	return push


# ------------------------------------------------------------------ flow field toward the general
func update_flow(center: Vector2, radius_tiles: int = 32) -> void:
	flow_id += 1
	var cx := clampi(int(center.x / tile), 0, mw - 1)
	var cy := clampi(int(center.y / tile), 0, mh - 1)
	var x0 := maxi(0, cx - radius_tiles)
	var x1 := mini(mw - 1, cx + radius_tiles)
	var y0 := maxi(0, cy - radius_tiles)
	var y1 := mini(mh - 1, cy + radius_tiles)
	var q := PackedInt32Array()
	var start := cy * mw + cx
	q.append(start)
	_dist[start] = 0
	flow_stamp[start] = flow_id
	flow[start] = Vector2.ZERO
	var head := 0
	var dirs := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
	while head < q.size():
		var cur := q[head]
		head += 1
		var x := cur % mw
		var y := cur / mw
		for d in dirs:
			var nx: int = x + d.x
			var ny: int = y + d.y
			if nx < x0 or ny < y0 or nx > x1 or ny > y1:
				continue
			var ni := ny * mw + nx
			if flow_stamp[ni] == flow_id or blocked[ni] == 1:
				continue
			flow_stamp[ni] = flow_id
			_dist[ni] = _dist[cur] + 1
			flow[ni] = Vector2(-d.x, -d.y)
			q.append(ni)


func _flow_at(p: Vector2) -> Vector2:
	var x := int(p.x / tile)
	var y := int(p.y / tile)
	if x < 0 or y < 0 or x >= mw or y >= mh:
		return Vector2.ZERO
	var i := y * mw + x
	return flow[i] if flow_stamp[i] == flow_id else Vector2.ZERO


## Direction toward goal, routing around obstacles with the flow field when the straight way is blocked.
func _steer(i: int, goal: Vector2) -> Vector2:
	var d := goal - pos[i]
	if d.length_squared() < 1.0:
		return Vector2.ZERO
	var dir := d.normalized()
	if flags[i] & F_FLY:
		return dir
	if line_mode:
		return _skirt(i, goal, dir)
	if _tile_blocked(pos[i] + dir * 10.0):
		var f := _flow_at(pos[i])
		if f != Vector2.ZERO:
			return f
		var a := dir.rotated(0.9)
		if not _tile_blocked(pos[i] + a * 10.0):
			return a
		return dir.rotated(-0.9)
	return dir


const SKIRT := [0.45, 0.9, 1.35, 1.8, 2.3]


## [solids] Steering in a line battle round buildings, walls and the field's edge: a goal inside a footprint becomes the
## open ground nearest it; when the way ahead is blocked the man turns along the obstacle, keeping to the side he chose
## (the more open one) until the straight way is clear again, so he walks round a house instead of pressing into it.
func _skirt(i: int, goal: Vector2, dir: Vector2) -> Vector2:
	if _tile_blocked(goal):
		var g := free_pt(goal)
		var d := g - pos[i]
		if d.length_squared() < 1.0:
			return Vector2.ZERO
		dir = d.normalized()
	if not _tile_blocked(pos[i] + dir * 10.0):
		if _detour.has(i):
			_detour.erase(i)
		return dir
	var side: int = _detour.get(i, 0)
	if side == 0:
		var order := [1, -1] if (i & 1) == 0 else [-1, 1]
		for a in SKIRT:
			for s in order:
				var v := dir.rotated(a * s)
				if not _tile_blocked(pos[i] + v * 10.0) and not _tile_blocked(pos[i] + v * 5.0):
					_detour[i] = s
					return v
		return dir
	for s in [side, -side]:
		for a in SKIRT:
			var v := dir.rotated(a * s)
			if not _tile_blocked(pos[i] + v * 10.0) and not _tile_blocked(pos[i] + v * 5.0):
				_detour[i] = s
				return v
	return dir


func _move(i: int, v: Vector2, dt: float) -> void:
	if line_freeze and i != 0 and (team[i] == 1 or posted.has(squad[i])) and not (flags[i] & F_BOSS):
		# [line-ups] the lines stand where they formed up until the charge: no steering back to a slot and no
		# shoving between the packed men (the separation), so a crowd stands still instead of shuffling on the spot
		# (the renderer gives them their idle sway). The king and his retinue walk on, and a boss strides out in
		# front of his host for his entrance (the tour's boss shot follows him).
		vel[i] = Vector2.ZERO
		return
	if rush_t > 0.0:
		v *= 1.0 + RUSH_K * minf(1.0, rush_t)
	v += sep[i] * 7.0
	if not (flags[i] & F_FLY):
		v *= slope_k(pos[i], v)  # [ground] uphill slow, downhill quick
	vel[i] = v
	var p := pos[i]
	var np := p + v * dt
	if not (flags[i] & F_FLY) and _tile_blocked(np):
		var nx := Vector2(np.x, p.y)
		var ny := Vector2(p.x, np.y)
		if not _tile_blocked(nx):
			np = nx
		elif not _tile_blocked(ny):
			np = ny
		else:
			np = p
	np.x = clampf(np.x, 4.0, world_size.x - 4.0)
	np.y = clampf(np.y, 4.0, world_size.y - 4.0)
	pos[i] = np
	if absf(v.x) > 4.0:
		face[i] = signf(v.x)


func move_general(v: Vector2, dt: float) -> void:
	var s := sep[0]
	sep[0] = Vector2.ZERO
	_move(0, v, dt)
	sep[0] = s
	if v.length() > 5.0:
		gen_dir = v.normalized()


# ------------------------------------------------------------------ main step
func save_prev() -> void:
	# (a copy: packed arrays are shared by assignment)
	pos_prev = pos.duplicate()
	alive_prev = alive.duplicate()


func step(dt: float) -> void:
	t += dt
	if rush_t > 0.0:
		rush_t = maxf(0.0, rush_t - dt)
	frame += 1
	_build_grid()
	if line_mode:
		_line_tick(dt)
	for k in cmd_cd:
		cmd_cd[k] = maxf(0.0, float(cmd_cd[k]) - dt)
	for b in buffs:
		buffs[b][0] = float(buffs[b][0]) - dt
	gen_iframes = maxf(0.0, gen_iframes - dt)
	if gen_block:
		gen_block_t += dt
	for si in squad_order.keys():
		squad_order[si]["t"] = float(squad_order[si]["t"]) - dt
		if float(squad_order[si]["t"]) <= 0.0:
			squad_order.erase(si)
	if mode_t > 0.0:
		mode_t -= dt
		if mode_t <= 0.0:
			if mode == Mode.FEIGN:
				add_buff("volley2", 3.5, 1.0)
			if mode != Mode.HOLD:
				mode = Mode.FOLLOW
	volley_clock += dt
	volley_now = false
	if volley_clock >= 3.0:
		volley_clock = 0.0
		volley_now = true
	var turn := 1.5 if doc.get("turn_slow", false) else 5.0
	var want_dir := gen_dir if gen_dir != Vector2.ZERO else fdir
	if mode == Mode.CHARGE:
		want_dir = (charge_pt - pos[0]).normalized()
	if mode != Mode.HOLD:
		fdir = fdir.slerp(want_dir, minf(1.0, dt * turn)).normalized()
	var dead_allies := 0
	spectral = 0
	for i in n:
		if alive[i] == 0:
			if team[i] == 0 and not (flags[i] & (F_GENERAL | F_SPECTRAL)):
				dead_allies += 1
			# a settled body has nothing left to do (its clock stops at DEAD_SETTLED; the risen and reassembling wait on)
			if dead_t[i] < DEAD_SETTLED or (flags[i] & (F_REASM | F_RISE)):
				_dead_tick(i, dt)
			continue
		if hurt[i] > 0.0:
			hurt[i] -= dt
		if atk[i] > 0.0:
			atk[i] -= dt
		if flags[i] & F_GENERAL:
			continue
		if (frame + i) % 4 == 0:
			var _s0 := Prof.t()
			sep[i] = _separation(i)
			Prof.add("sim.separation", _s0)
		if team[i] == 0:
			if flags[i] & F_SPECTRAL:
				spectral += 1
			_ally(i, dt)
		else:
			_monster(i, dt)
	fallen = dead_allies
	_projectiles(dt)
	if not bombard.is_empty() and line_mode and not line_freeze:
		_bombard(dt)
	phys.tick(dt)
	if line_mode:
		_push_out()  # [solids]
	_telegraphs(dt)
	_pending(dt)
	_abil_tick(dt)  # (with the enemy abilities off it only lands the casts in flight: the king's own)
	if frame % 15 == 0:
		_aura_tick(0.25)


# ------------------------------------------------------------------ allies
func _slot_pos(i: int) -> Vector2:
	return pos[0] + slot[i].rotated(fdir.angle())


func _ally(i: int, dt: float) -> void:
	if stun[i] > 0.0:
		stun[i] -= dt
		vel[i] = Vector2.ZERO
		return
	if flags[i] & F_SPECTRAL:
		timer[i] -= dt
		if timer[i] <= 0.0:
			_kill(i, -1, true)
			return
	var rate := 1.0 + float(mods.get("atk_speed", 0.0)) + _buff("atk_speed") + (1.0 if _buff("volley2") > 0.0 and role[i] == R_RANGED else 0.0)
	cd[i] -= dt * rate
	if prime[i] > 0.0 and not (flags[i] & F_MOUNTED) and role[i] != R_CAV and apat[i] != Tactics.A_LANCE:
		prime[i] -= dt  # pila cooldown
	var spd := speed[i] * (1.0 + _buff("speed")) * (1.0 + stance_val("speed")) * weather_speed * phys.speed_k(i)
	if not (flags[i] & F_FLY):
		spd *= ground_at(ground_k, pos[i])  # [terrain hook]
	if _buff("testudo") > 0.0:
		spd *= 0.65
	var md: int = Mode.HOLD if posted.has(squad[i]) else mode
	var sl := _slot_pos(i)
	var home := anchor[i] if md == Mode.HOLD else sl
	var order: Dictionary = squad_order.get(squad[i], {})
	if not order.is_empty() and md != Mode.RALLY and md != Mode.RETREAT:
		home = order["pos"] + slot[i] * 0.45
	# banner aura and morale: close to the general soldiers fight harder and hold their nerve
	var dg := pos[i].distance_to(pos[0])
	var MO: Dictionary = db.act["morale"]
	aura_in[i] = 1 if dg < aura_r and alive[0] == 1 else 0
	if aura_in[i] == 1:
		morale[i] = minf(1.0, morale[i] + 0.3 * dt)
		if aura_heal > 0.0:
			hp[i] = minf(mhp[i], hp[i] + mhp[i] * aura_heal * dt)
	elif dg > float(MO["far"]) and order.is_empty() and not posted.has(squad[i]):
		morale[i] = maxf(0.0, morale[i] - 0.03 * dt)
	else:
		morale[i] = minf(1.0, morale[i] + 0.01 * dt)
	if morale[i] < float(MO["rout"]) and not (flags[i] & F_SPECTRAL) and not no_rout:
		flags[i] |= F_ROUT
	# routing militia (and anyone whose nerve breaks)
	var rout := float(doc.get("rout", 0.0))
	if rout > 0.0 and hp[i] < mhp[i] * rout:
		flags[i] |= F_ROUT
	if (flags[i] & F_ROUT) and morale[i] >= float(MO["recover"]) and (rout <= 0.0 or hp[i] > mhp[i] * 0.6):
		flags[i] &= ~F_ROUT
	if flags[i] & F_ROUT:
		hp[i] = minf(mhp[i], hp[i] + mhp[i] * 0.02 * dt)
		var away := pos[0] - fdir * 40.0
		_move(i, _steer(i, away) * spd * 1.1, dt)
		return
	# fight IQ: a badly hurt soldier steps back to its place behind the line to catch its breath, then rejoins
	if smart_sq.has(squad[i]) and md != Mode.CHARGE:
		if hp[i] < mhp[i] * 0.3 and role[i] != R_SUPPORT:
			falling_back[i] = true
		elif falling_back.has(i) and hp[i] > mhp[i] * 0.65:
			falling_back.erase(i)
		if falling_back.has(i):
			var back := home - fdir * 24.0
			hp[i] = minf(mhp[i], hp[i] + mhp[i] * 0.04 * dt)
			_arrive(i, back, spd * 1.1, dt)
			var tb := target[i]
			if role[i] == R_RANGED and tb >= 0 and alive[tb] == 1 and pos[tb].distance_to(pos[i]) <= reach_at(i, tb) and cd[i] <= 0.0:
				_fire(i, tb)
			return
	if (frame + i) % 6 == 0:
		_think_ally(i, home, md)
	var tg := target[i]
	if tg >= 0 and (alive[tg] == 0 or team[tg] == team[i]) and role[i] != R_SUPPORT:
		tg = -1
		target[i] = -1
	var mounted_archer := role[i] == R_RANGED and (flags[i] & F_MOUNTED) != 0
	if md == Mode.RETREAT or md == Mode.RALLY or md == Mode.FEIGN:
		var goal := home
		if md == Mode.FEIGN:
			goal = pos[0] + (pos[0] - charge_pt).normalized() * 60.0 + slot[i] * 0.6
		_move(i, _steer(i, goal) * spd * 1.35, dt)
		if mounted_archer and tg >= 0 and pos[tg].distance_to(pos[i]) <= reach_at(i, tg) and cd[i] <= 0.0:
			_fire(i, tg)
		return
	if role[i] == R_SUPPORT:
		if tg >= 0 and alive[tg] == 1 and pos[tg].distance_to(pos[i]) <= reach[i]:
			vel[i] = Vector2.ZERO
			_move(i, Vector2.ZERO, dt)
			if cd[i] <= 0.0:
				var healed := minf(mhp[tg] - hp[tg], heal[i])
				hp[tg] = minf(mhp[tg], hp[tg] + heal[i])
				squad_heal[squad[i]] = float(squad_heal.get(squad[i], 0.0)) + maxf(0.0, healed)
				cd[i] = cdmax[i]
				atk[i] = 0.3
				_ev("heal", {"pos": pos[tg]})
		else:
			_arrive(i, home, spd, dt)
		return
	if tg < 0:
		if md == Mode.CHARGE and role[i] != R_RANGED:
			_arrive(i, charge_pt + slot[i] * 0.5, spd * 1.25, dt)
		else:
			_arrive(i, home, spd, dt)
		if role[i] == R_CAV and vel[i].length() > spd * 0.6:
			prime[i] += dt * phys.charge_k()
		return
	var d := pos[tg] - pos[i]
	var dist := d.length()
	var r := (reach_at(i, tg) if role[i] == R_RANGED else reach[i]) + rad[tg]  # [ground] shooters reach farther from above
	if role[i] == R_RANGED:
		# Roman pila / any thrown opener handled in melee; ranged logic here
		if dist <= r:
			var kite: bool = doc.get("kite", false) or db.act["stances"].get(stance, {}).get("kite", false) or smart_sq.has(squad[i])
			if mounted_archer and doc.get("move_shoot", false) and md != Mode.HOLD:
				var tang := Vector2(-d.y, d.x).normalized() * (1.0 if (i % 2) == 0 else -1.0)
				var radial := -d.normalized() if dist < r * 0.7 else d.normalized() * 0.3
				_move(i, (tang * 0.8 + radial).normalized() * spd * 0.85, dt)
			elif kite and dist < r * 0.5 and md != Mode.HOLD:
				_move(i, _steer(i, pos[i] - d) * spd, dt)
			else:
				_move(i, Vector2.ZERO, dt)
				if absf(d.x) > 1.0:
					face[i] = signf(d.x)
			var can_fire := cd[i] <= 0.0
			if doc.get("volley", false) and cls_name[i] == "gunner":
				can_fire = can_fire and volley_now
			if can_fire:
				_fire(i, tg)
		else:
			# out of range: shooters in a line battle walk up into range (guards keep to their post)
			if md == Mode.HOLD and not (line_mode and posted.has(squad[i]) and not _guarding(i)):
				_arrive(i, home, spd, dt)
			else:
				_move(i, _steer(i, pos[tg]) * spd, dt)
		return
	# melee / cavalry
	if doc.get("pila", false) and prime[i] <= 0.0 and dist < 85.0 and dist > 25.0:
		_spawn_proj(pos[i], pos[tg], dmg[i] * 2.2, 0, PK["pilum"], 0.0, i, 260.0)
		prime[i] = 10.0
	if dist <= r:
		_move(i, Vector2.ZERO, dt)
		if absf(d.x) > 1.0:
			face[i] = signf(d.x)
		if cd[i] <= 0.0:
			_melee(i, tg)
	else:
		var leash := md == Mode.HOLD and pos[i].distance_to(anchor[i]) > 40.0
		if line_mode and posted.has(squad[i]):
			# line battles: everyone chases their foe, except a guard, which won't be drawn far from its post
			leash = _guarding(i) and pos[tg].distance_to(anchor[i]) > _line_r(i) + 30.0
			if leash:
				target[i] = -1
		if leash:
			_arrive(i, anchor[i], spd, dt)
		else:
			_move(i, _steer(i, pos[tg]) * spd * (1.25 if md == Mode.CHARGE else 1.0), dt)
			if role[i] == R_CAV or (flags[i] & F_MOUNTED) or apat[i] == Tactics.A_LANCE:
				prime[i] += dt * phys.charge_k()
	if (flags[i] & F_TRAMPLE) and vel[i].length() > 15.0 and (frame + i) % 20 == 0 and not phys.on:
		_trample(i)


func _arrive(i: int, goal: Vector2, spd: float, dt: float) -> void:
	var d := pos[i].distance_to(goal)
	if d < 3.0:
		_move(i, Vector2.ZERO, dt)
		return
	# soldiers jog to catch up when they fall behind their place in the formation
	var k := clampf(d / 24.0, 0.25, 1.0)
	if d > 40.0:
		k = minf(2.0, 1.0 + (d - 40.0) / 80.0)
	_move(i, _steer(i, goal) * spd * k, dt)


func _think_ally(i: int, home: Vector2, md: int = -1) -> void:
	if md < 0:
		md = mode
	if role[i] == R_SUPPORT:
		var best := -1
		var br := 0.95
		for j in units_in(pos[i], reach[i] + 20.0, 0):
			var ratio := hp[j] / mhp[j]
			if ratio < br:
				br = ratio
				best = j
		target[i] = best
		return
	var engage := 150.0 * float(doc.get("aggro", 1.0))
	if role[i] == R_RANGED:
		engage = reach[i] + 20.0
	if md == Mode.HOLD:
		engage = reach[i] + 10.0 if role[i] == R_RANGED else (110.0 if posted.has(squad[i]) else 55.0)
		if line_mode and posted.has(squad[i]):
			engage = _line_r(i)
	var center := _look_from(i)
	if md == Mode.CHARGE:
		center = charge_pt
		engage = 170.0
	elif squad_order.has(squad[i]):
		center = squad_order[squad[i]]["pos"]
		engage = maxf(engage, 150.0)
	var tg := target[i]
	if tg >= 0 and alive[tg] == 1 and team[tg] == 1 and pos[tg].distance_to(home) < engage + 80.0:
		if pos[tg].distance_to(pos[i]) < reach[i] + rad[tg] + 6.0:
			return  # keep fighting what we're hitting
	var j := _pick(i, center, engage)
	if j >= 0 and pos[j].distance_to(home) > engage + 90.0 and md != Mode.CHARGE:
		j = -1
	target[i] = j


## Fight IQ: the enemy worth hitting, not just the nearest one. The wounded (finish them), the ones already fighting a
## squadmate (gang up) and shooters and healers (silence them) score better; distance still counts.
func _smart_target(i: int, center: Vector2, r: float) -> int:
	var best := -1
	var bs := INF
	for j in units_in(center, r, 1):
		var sc := pos[j].distance_to(pos[i]) + 70.0 * hp[j] / maxf(1.0, mhp[j])
		var tj := target[j]
		if tj >= 0 and tj != i and squad[tj] == squad[i] and team[tj] == 0:
			sc -= 25.0
		if role[j] in [R_RANGED, R_SUPPORT, M_RANGED, M_CASTER]:
			sc -= 15.0
		if (flags[j] & F_BOSS) != 0:
			sc += 30.0  # don't throw the squadron at a boss while its army still stands
		if sc < bs:
			bs = sc
			best = j
	return best


## Ranged soldiers spread their fire: a random pick among nearby enemies, biased toward the closer of two.
func _spread_target(center: Vector2, r: float, foe: int = 1) -> int:
	var c := units_in(center, r, foe)
	if c.is_empty():
		return -1
	var a := c[rng.randi() % c.size()]
	var b := c[rng.randi() % c.size()]
	return a if pos[a].distance_squared_to(center) < pos[b].distance_squared_to(center) else b


func _dmg_mult(i: int, tg: int) -> float:
	var m := 1.0 + _buff("dmg") + field_dmg
	if cls_name[i] == "berserker":
		m += float(doc.get("berserk_stack", 0.0)) * mini(fallen, 10)
	var flank := float(doc.get("flank_bonus", 0.0))
	if flank > 0.0 and target[tg] != i:
		m += flank
	if (flags[tg] & (F_ELITE | F_BOSS)) != 0:
		m += float(mods.get("big", 0.0))
	if cls_name[i] == "pikemen" and (role[tg] == M_FLANKER or role[tg] == M_CHARGER):
		m *= 2.0
	if _buff("rush") > 0.0:
		m += 1.0
	if not pos_fx.is_empty() and pos_fx.has(i):
		m *= float(pos_fx[i][0])  # [slice] supported, coordinated flank (LiveBonds)
	if set_kw.has(i) and squad[i] >= 0:
		m += float(set_kw[i].get("fury", 0.0)) * float(squad_fell.get(squad[i], 0)) / maxf(1.0, float(squad_made.get(squad[i], 1)))
	if team[i] == 0:
		if aura_in[i] == 1:
			m += aura_dmg
		m += stance_val("dmg") + _buff("riposte")
		if _buff("horns") > 0.0 and target[tg] != i:
			m += _buff("horns")
		if mode == Mode.CHARGE and (role[tg] == M_RANGED or role[tg] == M_CASTER):
			m *= 1.6  # charging the archer line is the answer to it
	return m


func _melee(i: int, tg: int) -> void:
	cd[i] = cdmax[i]
	atk[i] = 0.3
	var amount := dmg[i] * _dmg_mult(i, tg)
	var charged := rush_t > 0.0
	if prime[i] >= Tactics.LANCE_RUN and (role[i] == R_CAV or (flags[i] & F_MOUNTED) or apat[i] == Tactics.A_LANCE):
		if not in_water(pos[i]):  # [ground] no charge through the water
			amount *= float(doc.get("lance", Tactics.LANCE_K))
			charged = true
			_ev("lance", {"pos": pos[tg]})
		prime[i] = 0.0
	amount *= drop_k(i, tg, charged)  # [ground] striking down the slope
	damage(tg, amount, i, false)
	phys.blow(i, tg)
	if apat[i] == Tactics.A_CLEAVE:
		_cleave(i, tg, amount)
	if set_kw.has(i):
		_chain(i, tg, amount)
	var fear := maxf(float(doc.get("fear", 0.0)), _buff("fear"))
	if fear > 0.0 and (role[i] == R_CAV or (flags[i] & F_MOUNTED)) and alive[tg] == 1 and not (flags[tg] & F_BOSS) and rng.randf() < fear:
		stun[tg] = maxf(stun[tg], 1.2)
		_knock(tg, (pos[tg] - pos[i]).normalized() * 18.0)
		_ev("fear", {"pos": pos[tg]})


func _fire(i: int, tg: int) -> void:
	cd[i] = cdmax[i] * rng.randf_range(0.9, 1.1)
	atk[i] = 0.3
	var d := pos[i].distance_to(pos[tg])
	var amount := dmg[i] * _dmg_mult(i, tg)
	var ramp := float(doc.get("range_ramp", 0.0))
	if ramp > 0.0:
		amount *= 1.0 + ramp * clampf(d / maxf(1.0, reach[i]), 0.0, 1.0)
	var spd := 300.0 if proj[i] != PK["bullet"] else 520.0
	var lead := vel[tg] * (d / spd) * 0.6
	var miss := Vector2(rng.randf_range(-4, 4), rng.randf_range(-4, 4))
	_spawn_proj(pos[i], pos[tg] + lead + miss, amount, team[i], maxi(0, proj[i]), aoe[i], i, spd)
	if set_kw.has(i):
		_chain(i, tg, amount)
	if proj[i] == PK["bullet"]:
		_ev("sfx", {"name": "shot", "pos": pos[i]})
	elif rng.randf() < 0.25:
		_ev("sfx", {"name": "arrow", "pos": pos[i]})


func _trample(i: int) -> void:
	for j in units_in(pos[i] + vel[i].normalized() * 10.0, 20.0, 1 - team[i]):
		if flags[j] & F_BOSS:
			continue
		damage(j, dmg[i] * 0.5, i, false)
		stun[j] = maxf(stun[j], 0.4)
		_knock(j, (pos[j] - pos[i]).normalized() * 12.0)


func _knock(j: int, v: Vector2) -> void:
	var np := pos[j] + v
	if (flags[j] & F_FLY) or not _tile_blocked(np):
		pos[j] = np


# ------------------------------------------------------------------ monsters
func _monster(i: int, dt: float) -> void:
	if stun[i] > 0.0:
		stun[i] -= dt
		vel[i] = Vector2.ZERO
		return
	cd[i] -= dt
	if role[i] == M_STATIC:
		vel[i] = Vector2.ZERO
		return
	if (flags[i] & F_RIVAL) and rival_has_goal and nearest(pos[i], 150.0, 0) < 0:
		if pos[i].distance_to(rival_goal) < 24.0:
			rival_has_goal = false
			_ev("rival_claim", {"pos": rival_goal})
		else:
			_move(i, _steer(i, rival_goal) * speed[i], dt)
			return
	if flags[i] & F_BOSS:
		_boss_tick(i, dt)
	if mstate[i] == 2:  # dashing charger
		timer[i] -= dt
		_move(i, Vector2(face[i], 0).rotated(0) if vel[i] == Vector2.ZERO else vel[i].normalized() * speed[i] * 4.0, dt)
		var hits: Dictionary = dash_hits.get(i, {})
		for j in units_in(pos[i], rad[i] + 8.0, 0):
			if not hits.has(j):
				hits[j] = true
				damage(j, dmg[i] * 1.4, i, false)
				if not (flags[j] & F_GENERAL):
					_knock(j, vel[i].normalized() * 14.0)
		dash_hits[i] = hits
		if timer[i] <= 0.0:
			mstate[i] = 0
			cd[i] = cdmax[i] * 2.0
		return
	if mstate[i] == 1:  # telegraphing a charge
		timer[i] -= dt
		vel[i] = Vector2.ZERO
		if timer[i] <= 0.0:
			mstate[i] = 2
			timer[i] = float(boss_info.get(i, {}).get("dash", 0.55))
			vel[i] = prime_dir(i) * speed[i] * 4.0
			dash_hits[i] = {}
		return
	if (frame + i) % 8 == 0:
		_think_monster(i)
	var tg := target[i]
	if tg >= 0 and _guarding(i) and pos[tg].distance_to(anchor[i]) > _line_r(i) + 30.0:
		tg = -1  # a guard won't be drawn far from its post
		target[i] = -1
	if line_mode and not (flags[i] & F_BOSS) and (tg < 0 or alive[tg] == 0):
		# no enemy close enough: keep station in the company as it marches
		var goal := anchor[i]
		if pos[i].distance_to(goal) > 3.0:
			_move(i, _steer(i, goal) * speed[i], dt)
		else:
			_move(i, Vector2.ZERO, dt)
		return
	if march:
		if pos[i].y >= march_y - 6.0 and (flags[i] & F_BOSS):
			# a boss doesn't slip through: it stops at the palisade and batters it until it's killed
			pos[i].y = march_y - 6.0
			boss_info[i]["siege"] = true
			if tg < 0 or alive[tg] == 0:
				vel[i] = Vector2.ZERO
				return
		elif pos[i].y >= march_y:
			leaks.append(i)
			alive[i] = 0
			flags[i] |= F_GONE
			dead_t[i] = 99.0
			if not free_list.has(i):
				free_list.append(i)
			boss_info.erase(i)
			return
		if tg < 0 or alive[tg] == 0:
			var goal := Vector2(pos[i].x, march_y + 30.0)
			_move(i, _steer(i, goal) * speed[i] * (1.0 if not (flags[i] & F_BOSS) else 0.6), dt)
			return
	if tg < 0 or alive[tg] == 0:
		tg = 0 if alive[0] == 1 else -1
	if tg < 0:
		_move(i, Vector2.ZERO, dt)
		return
	var d := pos[tg] - pos[i]
	var dist := d.length()
	var r := (reach_at(i, tg) if role[i] == M_RANGED or role[i] == M_CASTER else reach[i]) + rad[tg] + rad[i] * 0.5
	var spd := speed[i] * phys.speed_k(i) * (1.0 if flags[i] & F_FLY else ground_at(ground_k, pos[i]))  # [terrain hook]
	if role[i] == M_RANGED or role[i] == M_CASTER:
		if dist <= r:
			# shooters stand their ground when you close in (they used to back off, so they were hard to catch)
			_move(i, Vector2.ZERO, dt)
			if cd[i] <= 0.0:
				cd[i] = cdmax[i] * rng.randf_range(0.85, 1.15)
				atk[i] = 0.35
				var kind := PK["fire"] if role[i] == M_CASTER else PK["spit"]
				_spawn_proj(pos[i], pos[tg] + vel[tg] * 0.3, dmg[i], 1, kind, aoe[i], i, 170.0)
			if absf(d.x) > 1:
				face[i] = signf(d.x)
		else:
			_move(i, _steer(i, pos[tg]) * spd, dt)
		return
	if role[i] == M_CHARGER and dist > 60.0 and dist < 230.0 and cd[i] <= 0.0 and not (flags[i] & F_BOSS):
		mstate[i] = 1
		timer[i] = 0.75
		prime[i] = d.angle()
		telegraphs.append({"kind": "line", "pos": pos[i], "to": pos[i] + d.normalized() * 230.0, "t": 0.0, "tmax": 0.75, "dmg": 0.0, "team": 0, "r": 12.0, "src": i})
		return
	if dist <= r:
		_move(i, Vector2.ZERO, dt)
		if absf(d.x) > 1:
			face[i] = signf(d.x)
		if cd[i] <= 0.0:
			cd[i] = cdmax[i]
			atk[i] = 0.35
			if (flags[i] & F_SLAM) and rng.randf() < 0.45:
				cd[i] = cdmax[i] * 1.6
				telegraphs.append({"kind": "circle", "pos": pos[tg], "t": 0.0, "tmax": 0.7, "dmg": dmg[i] * 1.6, "team": 0, "r": 30.0 * scl[i], "src": i})
			else:
				var amount := dmg[i]
				var charged := rush_t > 0.0
				if apat[i] == Tactics.A_LANCE and prime[i] >= Tactics.LANCE_RUN and not (flags[i] & F_BOSS):
					if not in_water(pos[i]):  # [ground] no charge through the water
						amount *= Tactics.LANCE_K
						charged = true
						_ev("lance", {"pos": pos[tg]})
					prime[i] = 0.0
				amount *= drop_k(i, tg, charged)  # [ground] striking down the slope
				damage(tg, amount, i, false)
				phys.blow(i, tg)
				if apat[i] == Tactics.A_CLEAVE:
					_cleave(i, tg, amount)
	else:
		_move(i, _steer(i, pos[tg]) * spd, dt)
		if apat[i] == Tactics.A_LANCE and not (flags[i] & F_BOSS):
			prime[i] += dt * phys.charge_k()


func prime_dir(i: int) -> Vector2:
	return Vector2.RIGHT.rotated(prime[i])


func _think_monster(i: int) -> void:
	if line_mode:
		target[i] = _pick(i, _look_from(i), _line_r(i))
		return
	var prefer := role[i] == M_FLANKER or role[i] == M_FLYER
	var r := (200.0 if prefer else 110.0) * (0.7 if weather == "fog" else 1.0)
	if march:
		if role[i] == M_RANGED:
			r = reach[i] + 30.0
		var jm := nearest(pos[i], r, 0, prefer)
		if jm == 0 and general_dead:
			jm = -1
		target[i] = jm
		return
	if pos[i].distance_squared_to(pos[0]) > 500.0 * 500.0:
		target[i] = 0
		return
	var j := nearest(pos[i], r, 0, prefer)
	if j < 0:
		j = 0 if alive[0] == 1 else -1
	target[i] = j


# ------------------------------------------------------------------ bosses
func _boss_tick(i: int, dt: float) -> void:
	var B: Dictionary = boss_info[i]
	B["vuln"] = maxf(0.0, float(B.get("vuln", 0.0)) - dt)
	B["pt"] = float(B["pt"]) - dt * (1.35 if int(B.get("phase", 1)) >= 3 else 1.0)
	if float(B["pt"]) > 0.0:
		return
	B["pt"] = rng.randf_range(3.0, 4.2) * (0.75 if hp[i] < mhp[i] * 0.4 else 1.0)
	var pats: Array = B["patterns"]
	var pat: String = pats[rng.randi() % pats.size()]
	var tg := target[i] if target[i] >= 0 and alive[target[i]] == 1 else 0
	var tp := pos[tg]
	var D := dmg[i]
	_ev("boss_cast", {"name": pat, "pos": pos[i], "hint": db.act["boss_hints"].get(pat, "")})
	match pat:
		"slam_wave":
			for k in 3:
				telegraphs.append({"kind": "ring", "pos": pos[i], "t": -k * 0.35, "tmax": 0.9, "dmg": D, "team": 0, "r": 55.0 + k * 40.0, "src": i})
		"summon_wolves", "summon_crabs":
			var mid := "dire_wolf" if pat == "summon_wolves" else "iron_crab"
			for k in 4:
				spawn_monster(mid, pos[i] + Vector2.RIGHT.rotated(k * TAU / 4.0) * 40.0, {"summoned": true})
		"leap", "dive":
			telegraphs.append({"kind": "leap", "pos": tp, "t": 0.0, "tmax": 1.0, "dmg": D * 1.3, "team": 0, "r": 46.0, "src": i})
		"stampede":
			mstate[i] = 1
			timer[i] = 0.8
			prime[i] = (tp - pos[i]).angle()
			telegraphs.append({"kind": "line", "pos": pos[i], "to": pos[i] + (tp - pos[i]).normalized() * 300.0, "t": 0.0, "tmax": 0.8, "dmg": 0.0, "team": 0, "r": 20.0, "src": i})
		"lightning", "fire_rain":
			var cnt := 6 if pat == "lightning" else 10
			for k in cnt:
				var off := Vector2(rng.randf_range(-100, 100), rng.randf_range(-100, 100))
				telegraphs.append({"kind": "circle", "pos": tp + off, "t": -rng.randf() * 0.6, "tmax": 1.0, "dmg": D * 0.8, "team": 0, "r": 28.0, "src": i})
		"fireball":
			_spawn_proj(pos[i], tp, D * 1.2, 1, PK["fire"], 44.0, i, 200.0)
		"tail_sweep":
			telegraphs.append({"kind": "circle", "pos": pos[i], "t": 0.0, "tmax": 0.9, "dmg": D * 1.2, "team": 0, "r": 85.0, "src": i})
		"spit_fan":
			var base := (tp - pos[i]).angle()
			for k in 7:
				var a := base + (k - 3) * 0.2
				_spawn_proj(pos[i], pos[i] + Vector2.RIGHT.rotated(a) * 220.0, D * 0.6, 1, PK["spit"], 20.0, i, 190.0)
		"lane_charge":
			# telegraph straight down its lane toward the camp, then thunder through it
			mstate[i] = 1
			timer[i] = 1.1
			# it ploughs through the formation but pulls up short of the palisade
			var stop_y := march_y - 40.0
			B["dash"] = clampf((stop_y - pos[i].y) / maxf(1.0, speed[i] * 4.0), 0.3, 2.2)
			var to := Vector2(pos[i].x, stop_y)
			prime[i] = (to - pos[i]).angle()
			telegraphs.append({"kind": "line", "pos": pos[i], "to": to, "t": 0.0, "tmax": 1.1, "dmg": 0.0, "team": 0, "r": 22.0, "src": i})
		"barrage":
			# shells on 2x2 patches of the enemy line, aimed at random soldiers
			var picks: Array = (B.get("areas", []) as Array).duplicate()
			for k in (0 if not picks.is_empty() else 4):
				var j := rng.randi_range(1, maxi(1, n - 1))
				for tries in 12:
					if alive[j] == 1 and team[j] == 0:
						break
					j = rng.randi_range(1, maxi(1, n - 1))
				picks.append(pos[j] if alive[j] == 1 and team[j] == 0 else tp)
			for c in picks:
				for k in 4:
					var off := Vector2((k % 2) * 30.0 - 15.0, (k / 2) * 30.0 - 15.0)
					telegraphs.append({"kind": "circle", "pos": (c as Vector2) + off, "t": -rng.randf() * 0.5, "tmax": 1.3, "dmg": D * 0.9, "team": 0, "r": 22.0, "src": i})
		"rock_throw":
			for k in 3:
				var j := nearest(tp + Vector2(rng.randf_range(-90, 90), rng.randf_range(-90, 90)), 120.0, 0)
				var at := pos[j] if j >= 0 else tp
				_spawn_proj(pos[i], at, D, 1, PK["bomb"], 36.0, i, 180.0)


# ------------------------------------------------------------------ damage, death, revival
func damage(i: int, amount: float, src: int, ranged: bool) -> void:
	if alive[i] == 0 or amount <= 0.0:
		return
	if flags[i] & F_GENERAL:
		if gen_iframes > 0.0:
			return
		if gen_block and src >= 0:
			var to_src := (pos[src] - pos[i]).normalized()
			if gen_face.dot(to_src) > 0.1:
				if gen_block_t <= gen_parry and not ranged:
					stun[src] = maxf(stun[src], 1.3 if not (flags[src] & F_BOSS) else 0.5)
					stats["parries"] += 1
					# riposte: nearby soldiers get a free, harder strike
					add_buff("riposte", 2.0, 0.5)
					for j in units_in(pos[0], 70.0, 0):
						cd[j] = 0.0
					_ev("parry", {"pos": pos[i]})
					return
				amount *= 1.0 - gen_block_dr
				_ev("block", {"pos": pos[i]})
	if _guarding(i) and pos[i].distance_to(anchor[i]) < Tactics.GUARD_POST:
		amount *= 1.0 - Tactics.GUARD_DR  # braced on its post
	if not abil_guard.is_empty() and abil_guard.has(i):
		amount *= 1.0 - float(abil_guard[i][1])  # a shield wall, war cry or energy shield (abilities)
	if not brace.is_empty() and src >= 0 and brace.has(i):
		var Bc: Array = brace[i]
		if (Bc[2] as Vector2).dot((pos[src] - pos[i]).normalized()) >= float(Bc[3]):
			amount *= 1.0 - float(Bc[1])  # [hold] braced: blows from the front are cut
			if mstate[src] == 2:
				amount *= float(Bc[4])  # [hold] a charge breaks on the braced front: no breaking in
				stun[src] = maxf(stun[src], float(Bc[5]))
				mstate[src] = 0
				_ev("braced", {"pos": pos[i]})
	if not pos_fx.is_empty() and pos_fx.has(i):
		var P: Array = pos_fx[i]  # [slice] screened, braced (LiveBonds)
		amount *= 1.0 - float(P[1])
		if float(P[2]) > 0.0 and src >= 0 and (P[3] as Vector2).dot((pos[src] - pos[i]).normalized()) >= 0.35:
			amount *= 1.0 - float(P[2])
	if gen_guard > 0.0 and (flags[i] & F_GENERAL):
		amount *= 1.0 - gen_guard  # [slice] the commander's king is guarded
	amount *= ground_at(ground_def, pos[i])  # [terrain hook] high ground, cover
	if team[i] == 0 and not (flags[i] & F_GENERAL):
		if aura_in[i] == 1 and aura_def > 0.0:
			amount *= 1.0 - aura_def
		if mode == Mode.HOLD:
			amount *= 1.0 - clampf(float(doc.get("hold_dr", 0.0)) + float(mods.get("hold_dr", 0.0)), 0.0, 0.85)
		if _buff("testudo") > 0.0:
			amount *= 0.2
		amount *= 1.0 - stance_val("armor")
		if src >= 0:
			if mstate[src] == 2 and mode == Mode.HOLD:
				amount *= 0.3  # braced: the charge breaks on the line
				stun[src] = maxf(stun[src], 1.5)
				mstate[src] = 0
				_ev("braced", {"pos": pos[i]})
			elif role[src] == M_SWARM and _buff("rallied") > 0.0:
				amount *= 0.55
		morale[i] = maxf(0.0, morale[i] - amount / maxf(1.0, mhp[i]) * 0.4)
		var front := float(doc.get("front_arc", 0.0))
		if front > 0.0 and src >= 0 and fdir.dot((pos[src] - pos[i]).normalized()) > 0.2:
			amount *= 1.0 - front
		var parry := float(doc.get("parry", 0.0))
		if parry > 0.0 and not ranged and src >= 0 and rng.randf() < parry:
			atk[i] = 0.3
			damage(src, dmg[i], i, false)
			_ev("parry", {"pos": pos[i]})
			return
	if (flags[i] & F_SHIELD) and src >= 0:
		var tt := target[i]
		var fd := (pos[tt] - pos[i]).normalized() if tt >= 0 and alive[tt] == 1 else Vector2(face[i], 0)
		if fd.dot((pos[src] - pos[i]).normalized()) > 0.25:
			amount *= 1.0 - float(db.act["monsters"]["shield_crab"]["shield"])
			if rng.randf() < 0.1:
				_ev("shielded", {"pos": pos[i]})
	if not form_fx.is_empty() and form_fx.has(i):
		amount *= float(form_fx[i][4]) if ranged else float(form_fx[i][5])  # [formations] loose order: shots, a melee
	if line_mode and src >= 0 and src != i and not (flags[i] & F_GENERAL):
		var fm := _facing_mult(i, src)
		if fm > 1.0 and set_kw.has(src):
			fm *= 1.0 + float(set_kw[src].get("flank", 0.0))
		amount *= fm
	if flags[i] & F_BOSS:
		var B: Dictionary = boss_info.get(i, {})
		if float(B.get("vuln", 0.0)) > 0.0:
			amount *= 1.5
	var ar := armor[i]
	if ar >= 0.4:
		amount = maxf(amount * (1.0 - ar) - 2.0, amount * 0.15)
	else:
		amount *= 1.0 - ar
	if team[i] == 0 and float(doc.get("brittle", 0.0)) > 0.0 and amount > mhp[i] * float(doc["brittle"]):
		stun[i] = 0.6
	amount *= dmg_scale
	hp[i] -= amount
	hurt[i] = 0.14
	if src >= 0 and not _burn_tick and set_kw.has(src) and float(set_kw[src].get("burn", 0.0)) > 0.0 and not (flags[i] & F_GENERAL):
		var bd := amount * float(set_kw[src]["burn"]) / 3.0
		if not burning.has(i) or float(burning[i][0]) < bd:
			burning[i] = [bd, 3.0, src]
		else:
			burning[i][1] = 3.0
	if src >= 0 and team[src] == 0:
		stats["dealt"] += amount
		if src > 0 and squad[src] >= 0:
			squad_dealt[squad[src]] = float(squad_dealt.get(squad[src], 0.0)) + amount
		var ls := lsteal[src] + (0.2 if _buff("berserk") > 0.0 else 0.0)
		if ls > 0.0 and alive[src] == 1:
			hp[src] = minf(mhp[src], hp[src] + amount * ls)
	elif src >= 0 and lsteal[src] > 0.0 and alive[src] == 1:
		hp[src] = minf(mhp[src], hp[src] + amount * lsteal[src])
	# what the battlefield draws of the blow (pure feedback: the rules ignore these, and they must not touch the
	# battle's random stream, so the light spatter's pick is a hash of the hit). A charge's blow and every blow on a
	# boss always show; heavy ones (25+) spray an arterial burst.
	var charging := src >= 0 and src < n and mstate[src] == 2
	var from := pos[src] if src >= 0 and src < n else pos[i] - Vector2(face[i], 0.0)
	if (flags[i] & F_GENERAL) or (src == 0) or amount >= 25.0 or charging:
		_ev("hit", {"pos": pos[i], "n": int(round(amount)), "gen": (flags[i] & F_GENERAL) != 0, "i": i, "team": team[i],
			"from": from, "charge": charging, "boss": (flags[i] & F_BOSS) != 0})
	elif (flags[i] & F_BOSS) or (int(amount * 31.0) + i * 7 + n) % 10 < 5:
		_ev("bleed", {"pos": pos[i], "team": team[i], "from": from, "i": i, "boss": (flags[i] & F_BOSS) != 0})
	if (flags[i] & F_BOSS) and hp[i] > 0.0:
		_boss_hurt(i, amount)
	if hp[i] <= 0.0:
		_kill(i, src, false)


func _boss_hurt(i: int, amount: float) -> void:
	var B: Dictionary = boss_info[i]
	B["stagger"] = float(B.get("stagger", 0.0)) + amount / mhp[i] * 7.0
	if float(B["stagger"]) >= 1.0:
		B["stagger"] = 0.0
		B["vuln"] = 3.0
		stun[i] = 3.0
		_ev("stagger", {"pos": pos[i], "name": B["name"]})
	if str(B.get("id", "")) == "" or not db.act["bosses"].has(B["id"]):
		return
	var ph := int(B.get("phase", 1))
	var ratio := hp[i] / mhp[i]
	if (ph == 1 and ratio < 0.66) or (ph == 2 and ratio < 0.33):
		B["phase"] = ph + 1
		if ph + 1 == 2:
			for k in 4:
				spawn_monster(db.act["bosses"][B["id"]].get("adds", "dire_wolf"), pos[i] + Vector2.RIGHT.rotated(k * TAU / 4.0) * 50.0, {"summoned": true, "hp": 0.4})
		else:
			dmg[i] *= 1.3
		var bid: String = B["id"]
		_ev("boss_phase", {"phase": ph + 1, "name": B["name"], "counter": db.act["bosses"][bid].get("counter", "")})


func _kill(i: int, src: int, silent: bool) -> void:
	alive[i] = 0
	dead_t[i] = 0.0
	hp[i] = 0.0
	vel[i] = Vector2.ZERO
	if flags[i] & F_GENERAL:
		general_dead = true
		_ev("general_dead", {"pos": pos[i]})
		return
	burning.erase(i)
	if team[i] == 0:
		if squad[i] >= 0:
			squad_fell[squad[i]] = int(squad_fell.get(squad[i], 0)) + 1
		if flags[i] & F_SPECTRAL:
			flags[i] |= F_GONE
			return
		_ev("death", {"pos": pos[i], "team": 0, "i": i, "sq": squad[i], "from": pos[src] if src >= 0 and src < n else pos[i] - Vector2(face[i], 0.0)})
		for j in units_in(pos[i], 60.0, 0):
			morale[j] = maxf(0.0, morale[j] - 0.08)
		if unit_reasm.has(i):
			flags[i] |= F_REASM
		elif unit_rise.has(i) and not (flags[i] & F_RISEN) and rng.randf() < float(unit_rise[i]):
			flags[i] |= F_RISE
		elif float(doc.get("reassemble", 0.0)) > 0.0:
			flags[i] |= F_REASM
		elif not (flags[i] & F_RISEN) and rng.randf() < float(doc.get("rise_once", 0.0)) + float(mods.get("rise", 0.0)):
			flags[i] |= F_RISE
		elif reserve > 0:
			reserve -= 1
			pending.append([4.0, "reserve", i])
		else:
			stats["lost"] += 1
		return
	# monster
	if barricade_tiles.has(i):
		blocked[int(barricade_tiles[i])] = 0
		barricade_tiles.erase(i)
		flags[i] |= F_GONE
		_ev("barricade", {"pos": pos[i]})
		return
	if silent:
		flags[i] |= F_GONE
		return
	stats["kills"] += 1
	var mid := cls_name[i]
	kills_by[mid] = int(kills_by.get(mid, 0)) + 1
	var elite := (flags[i] & F_ELITE) != 0
	var boss := (flags[i] & F_BOSS) != 0
	if elite:
		stats["elites"] += 1
	if boss:
		stats["bosses"] += 1
	var M: Dictionary = db.act["monsters"].get(mid, {})
	var g := float(M.get("gold", 2)) * (float(db.act["elite"]["gold"]) if elite else 1.0) * (20.0 if boss else 1.0)
	if flags[i] & F_SUMMONED:
		g *= 0.3
	g *= 1.0 + float(doc.get("plunder", 0.0))
	if src >= 0 and src < n and team[src] == 0:
		if src == 0:
			gen_kills += 1
		elif squad[src] >= 0:
			squad_kills[squad[src]] = int(squad_kills.get(squad[src], 0)) + 1
	_ev("kill", {"pos": pos[i], "mid": mid, "elite": elite, "boss": boss, "gold": g, "id": boss_info.get(i, {}).get("id", ""), "src": src,
		"i": i, "tint": tint[i], "from": pos[src] if src >= 0 and src < n else pos[i] - Vector2(face[i], 0.0),
		"rival": (flags[i] & F_RIVAL) != 0})
	if blast.has(i):
		telegraphs.append({"kind": "circle", "pos": pos[i], "t": 0.0, "tmax": 0.6, "dmg": float(blast[i]), "team": 0, "r": 40.0, "src": -1})
		blast.erase(i)
	boss_info.erase(i)
	var conv := float(doc.get("convert", 0.0))
	if not boss and conv > 0.0 and spectral < int(doc.get("convert_cap", 30)) and rng.randf() < conv and nearest(pos[i], 120.0, 0) >= 0:
		pending.append([0.8, "convert", i])
	else:
		corpses.append(i)
		if corpses.size() > 40:
			corpses.pop_front()


## How long after death a body's clock runs (every rule and the renderer are done with it by then).
const DEAD_SETTLED := 8.0


func _dead_tick(i: int, dt: float) -> void:
	dead_t[i] += dt
	var f := flags[i]
	if f & F_REASM:
		if dead_t[i] >= float(unit_reasm.get(i, doc.get("reassemble", 9.0))) and nearest(pos[i], 26.0, 1) < 0:
			_revive(i, 0.6)
			flags[i] &= ~F_REASM
			stats["reassembled"] += 1
			_ev("reassemble", {"pos": pos[i]})
	elif f & F_RISE:
		if dead_t[i] >= 3.0:
			_revive(i, 0.5)
			flags[i] = (flags[i] & ~F_RISE) | F_RISEN
			stats["raised"] += 1
			_ev("rise", {"pos": pos[i]})
	elif team[i] == 1 and not (f & F_GONE) and dead_t[i] > 3.0 and not _pending_has(i):
		flags[i] |= F_GONE
		corpses.erase(i)
		free_list.append(i)


func _pending_has(i: int) -> bool:
	for p in pending:
		if int(p[2]) == i:
			return true
	return false


func _revive(i: int, frac: float) -> void:
	alive[i] = 1
	hp[i] = mhp[i] * frac
	dead_t[i] = 0.0
	stun[i] = 0.0
	target[i] = -1


func _convert(i: int, life: float) -> void:
	_revive(i, 0.7)
	team[i] = 0
	flags[i] = F_SPECTRAL | (flags[i] & F_FLY)
	timer[i] = life
	role[i] = R_RANGED if (role[i] == M_RANGED or role[i] == M_CASTER) else R_MELEE
	slot[i] = Vector2(rng.randf_range(-40, 40), rng.randf_range(-40, 40))
	tint[i] = Color(0.55, 1.2, 1.0, 0.8)
	lsteal[i] = 0.0
	corpses.erase(i)
	free_list.erase(i)
	stats["raised"] += 1
	_ev("rise", {"pos": pos[i]})


func _pending(dt: float) -> void:
	var k := 0
	while k < pending.size():
		var p: Array = pending[k]
		p[0] = float(p[0]) - dt
		if float(p[0]) <= 0.0:
			pending.remove_at(k)
			var i := int(p[2])
			match str(p[1]):
				"reserve":
					pos[i] = _unstick(pos[0] - fdir * 30.0 + Vector2(rng.randf_range(-15, 15), rng.randf_range(-15, 15)))
					_revive(i, 1.0)
					_ev("reserve", {"pos": pos[i]})
				"convert":
					if alive[i] == 0 and team[i] == 1:
						_convert(i, float(doc.get("convert_life", 25.0)))
		else:
			k += 1


func _aura_tick(dt: float) -> void:
	_burns(dt)
	var near_gen := float(mods.get("aura", 0.0))
	var mend := float(mods.get("army_regen", 0.0))
	for i in range(1, n):
		if alive[i] == 0 or team[i] != 0:
			continue
		var r := regen[i] + (float(mods.get("regen", 0.0)) if target[i] < 0 else 0.0)
		if r > 0.0:
			hp[i] = minf(mhp[i], hp[i] + mhp[i] * r * dt)
		if (near_gen > 0.0 or mend > 0.0) and pos[i].distance_squared_to(pos[0]) < 110.0 * 110.0:
			hp[i] = minf(mhp[i], hp[i] + (near_gen + mhp[i] * mend) * dt)
		if aura[i] > 0.0:
			for j in units_in(pos[i], 60.0, 0):
				hp[j] = minf(mhp[j], hp[j] + aura[i] * dt * 2.0)
			var rad_dmg := float(doc.get("radiant", 0.0))
			if rad_dmg > 0.0:
				for j in units_in(pos[i], 50.0, 1):
					damage(j, rad_dmg * dt, i, true)


## Dragons' fire: the burning take their damage over time (it doesn't set anyone else alight).
func _burns(dt: float) -> void:
	if burning.is_empty():
		return
	_burn_tick = true
	for j in burning.keys():
		var B: Array = burning[j]
		if alive[j] == 0 or float(B[1]) <= 0.0:
			burning.erase(j)
			continue
		B[1] = float(B[1]) - dt
		var src := int(B[2])
		damage(j, float(B[0]) * dt, src if src < n and alive[src] == 1 else -1, true)
	_burn_tick = false


## Arcane chain: every Nth attack also arcs to a few foes beside the target, for half the blow.
func _chain(i: int, tg: int, amount: float) -> void:
	var every := int(set_kw[i].get("chain_every", 0))
	if every <= 0:
		return
	kw_hits[i] = int(kw_hits.get(i, 0)) + 1
	if int(kw_hits[i]) % every != 0:
		return
	var left := int(set_kw[i].get("chain_n", 2))
	for j in units_in(pos[tg], 48.0, 1 - team[i]):
		if left <= 0:
			break
		if j == tg or alive[j] == 0:
			continue
		damage(j, amount * 0.5, i, true)
		left -= 1


# ------------------------------------------------------------------ projectiles and telegraphs
func _spawn_proj(from: Vector2, to: Vector2, amount: float, tm: int, kind: int, area: float, src: int, spd: float) -> void:
	var k: int
	if not pfree.is_empty():
		k = pfree.pop_back()
	else:
		k = ppos.size()
		ppos.append(Vector2.ZERO)
		pvel.append(Vector2.ZERO)
		plife.append(0.0)
		pdmg.append(0.0)
		paoe.append(0.0)
		pteam.append(0)
		pkind.append(0)
		palive.append(0)
		psrc.append(-1)
	var d := to - from
	ppos[k] = from
	pvel[k] = d.normalized() * spd
	plife[k] = maxf(0.05, d.length() / spd)
	pdmg[k] = amount
	paoe[k] = area
	pteam[k] = tm
	pkind[k] = kind
	palive[k] = 1
	psrc[k] = src
	phys.shot(k, src, from, to)


func spawn_projectile(from: Vector2, to: Vector2, amount: float, tm: int, kind: String, area: float, spd: float = 300.0) -> void:
	_spawn_proj(from, to, amount, tm, int(PK.get(kind, 0)), area, 0 if tm == 0 else -1, spd)


func _projectiles(dt: float) -> void:
	for k in ppos.size():
		if palive[k] == 0:
			continue
		if k < phys.pmode.size() and phys.pmode[k] >= SimPhysics.M_ROLL:
			phys.roll(k, dt)
			continue
		ppos[k] += pvel[k] * dt
		plife[k] -= dt
		if plife[k] > 0.0:
			continue
		palive[k] = 0
		pfree.append(k)
		var hit_team := 1 - pteam[k]
		var src := psrc[k]
		if src >= 0 and (alive[src] == 0 or team[src] != pteam[k]):
			src = -1
		if phys.land(k, src):
			continue
		if paoe[k] > 0.0:
			_ev("boom", {"pos": ppos[k], "r": paoe[k], "kind": pkind[k]})
			for j in units_in(ppos[k], paoe[k], hit_team):
				if flags[j] & F_FLY and pkind[k] == PK["bomb"]:
					continue
				damage(j, pdmg[k], src, true)
		else:
			var j := nearest(ppos[k], 12.0, hit_team) if pdmg[k] > 0.0 else -1
			if j >= 0:
				damage(j, pdmg[k], src, true)


func _telegraphs(dt: float) -> void:
	var k := 0
	while k < telegraphs.size():
		var tg: Dictionary = telegraphs[k]
		tg["t"] = float(tg["t"]) + dt
		if float(tg["t"]) < float(tg["tmax"]):
			k += 1
			continue
		telegraphs.remove_at(k)
		var src := int(tg["src"])
		if src >= 0 and alive[src] == 0:
			continue
		var p: Vector2 = tg["pos"]
		match str(tg["kind"]):
			"leap":
				if src >= 0:
					pos[src] = _unstick(p)
				_hit_area(p, float(tg["r"]), int(tg["team"]), float(tg["dmg"]), src)
			"line", "a_circle", "a_line", "a_cone":
				pass  # telegraph only: the charge or the ability (abil_q) does the hitting
			"burrow":
				var bm := 0.25 if mode == Mode.HOLD else 1.0
				_hit_area(p, float(tg["r"]), 0, float(tg["dmg"]) * bm, -1)
				var bi := spawn_monster(str(tg["mid"]), p, {"hp": float(tg.get("hp", 1.0))})
				if mode == Mode.HOLD:
					stun[bi] = 2.0
					_ev("braced", {"pos": p})
			"ring":
				_hit_area(p, float(tg["r"]), int(tg["team"]), float(tg["dmg"]), src, float(tg["r"]) - 30.0)
			"shell":
				_shell(p, float(tg["r"]), float(tg["dmg"]))
			_:
				_hit_area(p, float(tg["r"]), int(tg["team"]), float(tg["dmg"]), src)


func _hit_area(p: Vector2, r: float, tm: int, amount: float, src: int, inner: float = -1.0) -> void:
	_ev("boom", {"pos": p, "r": r, "kind": 8})
	if amount <= 0.0:
		return
	for j in units_in(p, r, tm):
		if inner > 0.0 and pos[j].distance_to(p) < inner:
			continue
		damage(j, amount, src, true)


## [bombard] The enemy's battery (section 17.11): a shell lobbed at the densest crowd of your men (sampled), landing
## where the projectile does; its blast (_shell) is timed to the landing, marked on the ground meanwhile.
func _bombard(dt: float) -> void:
	bombard["t"] = float(bombard["t"]) - dt
	if float(bombard["t"]) > 0.0:
		return
	bombard["t"] = float(bombard["every"]) * rng.randf_range(0.85, 1.15)
	for v in int(bombard.get("volley", 1)):
		_shell_at(float(bombard["r"]))


func _shell_at(r: float) -> void:
	var best := -1
	var bs := 0.0
	var gun := -1
	var gy := INF
	for k in 24:
		var i := rng.randi_range(1, maxi(1, n - 1))
		if i >= n or alive[i] == 0:
			continue
		if team[i] == 1:
			if pos[i].y < gy:
				gy = pos[i].y
				gun = i
			continue
		if flags[i] & F_GENERAL:
			continue
		var sc := 0.0
		for j in units_in(pos[i], r, 0):
			sc += mhp[j] / maxf(1.0, float(troop_hp.get(j, mhp[j])))  # troops there
		if sc > bs:
			bs = sc
			best = i
	if best < 0 or gun < 0:
		return
	var to := pos[best]
	var q: int = pfree[-1] if not pfree.is_empty() else ppos.size()  # (the slot _spawn_proj takes)
	_spawn_proj(pos[gun], to, 0.0, 1, int(bombard["kind"]), 0.0, -1, 240.0)  # (it only flies: _shell does the harm)
	var land := ppos[q] + pvel[q] * plife[q]
	var fl := plife[q]
	telegraphs.append({"kind": "shell", "pos": land, "t": 0.0, "tmax": maxf(0.3, fl), "dmg": float(bombard["d"]), "team": 0, "r": r, "src": -1})
	_ev("sfx", {"name": "shot", "pos": pos[gun]})


## [bombard] A shell bursts at p: each of your soldiers in r loses up to `catch` of his troops, (d / one troop's
## health)^2 of them (all where a troop has less health than d: cheap troops die, tough ones stand), by the distance;
## ground and formation (Skirmish) count.
func _shell(p: Vector2, r: float, d: float) -> void:
	_ev("boom", {"pos": p, "r": r, "kind": 7})
	var c := float(bombard.get("catch", 0.6))
	for j in units_in(p, r, 0):
		if flags[j] & F_GENERAL:
			continue
		var th := maxf(1.0, float(troop_hp.get(j, mhp[j])))
		var fall := clampf(1.0 - pos[j].distance_to(p) / maxf(1.0, r), 0.3, 1.0)
		damage(j, mhp[j] * c * fall * minf(1.0, pow(d / th, 2.0)), -1, true)


# ------------------------------------------------------------------ general attacks (called by the controller)
func gen_melee(origin: Vector2, dir: Vector2, rch: float, arc_deg: float, amount: float, knock: float, crit: float, crit_mult: float) -> int:
	var hits := 0
	var cosa := cos(deg_to_rad(arc_deg) * 0.5)
	for j in units_in(origin, rch + 14.0, 1):
		var d := pos[j] - origin
		var l := d.length()
		if l > rch + rad[j]:
			continue
		if l > 4.0 and dir.dot(d / l) < cosa:
			continue
		var c := rng.randf() < crit
		var a := amount * (crit_mult if c else 1.0) * (1.0 + float(mods.get("big", 0.0)) * 0.0)
		damage(j, a, 0, false)
		if c:
			_ev("crit", {"pos": pos[j], "i": j, "from": origin})
		if knock > 0.0 and not (flags[j] & F_BOSS):
			_knock(j, d.normalized() * knock)
		hits += 1
	return hits


# ------------------------------------------------------------------ commands and army abilities
func cmd_mult() -> float:
	return maxf(0.3, 1.0 - float(mods.get("cmd_cd", 0.0)))


func command(name: String, point: Vector2 = Vector2.ZERO) -> bool:
	if float(cmd_cd.get(name, 0.0)) > 0.0:
		return false
	var C: Dictionary = db.act["commands"].get(name, {"cd": 1})
	cmd_cd[name] = float(C["cd"]) * cmd_mult()
	match name:
		"rally":
			mode = Mode.RALLY
			mode_t = 1.6
			add_buff("speed", 2.0, 0.15)
			add_buff("rallied", 4.0, 1.0)
			squad_order.clear()
			var rh := float(mods.get("rally_heal", 0.0))
			for i in range(1, n):
				if alive[i] == 1 and team[i] == 0:
					target[i] = -1
					if rh > 0.0:
						hp[i] = minf(mhp[i], hp[i] + mhp[i] * rh)
		"charge":
			charge_pt = point
			if doc.get("move_shoot", false):
				mode = Mode.FEIGN
				mode_t = 1.6
			else:
				mode = Mode.CHARGE
				mode_t = 6.0
				add_buff("dmg", 4.0, 0.2)
				for i in range(1, n):
					if alive[i] == 1 and (role[i] == R_CAV or (flags[i] & F_MOUNTED)):
						prime[i] = 2.0
		"hold":
			if mode == Mode.HOLD:
				mode = Mode.FOLLOW
			else:
				mode = Mode.HOLD
				mode_t = 0.0
				for i in range(1, n):
					if not posted.has(squad[i]):
						anchor[i] = pos[i]
		"retreat":
			mode = Mode.RETREAT
			mode_t = 2.6
			add_buff("speed", 2.6, 0.35)
			for i in range(1, n):
				target[i] = -1
	_ev("command", {"name": name})
	return true


func ability_cd_max() -> float:
	var ab: String = army_build.get("ability", "levy")
	return float(db.act["abilities"][ab]["cd"]) * maxf(0.3, 1.0 - float(mods.get("ab_cd", 0.0)))


func use_ability(point: Vector2) -> bool:
	if float(cmd_cd["ability"]) > 0.0:
		return false
	cmd_cd["ability"] = ability_cd_max()
	var ab: String = army_build.get("ability", "levy")
	_ev("ability", {"name": ab, "pos": point})
	match ab:
		"levy":
			for i in _allies():
				hp[i] = minf(mhp[i], hp[i] + mhp[i] * 0.25)
			add_buff("dmg", 8.0, 0.3)
		"berserk":
			add_buff("atk_speed", 8.0, 0.6)
			add_buff("berserk", 8.0, 1.0)
		"grand_volley":
			for i in _allies():
				if role[i] == R_RANGED:
					var j := nearest(pos[i], reach[i] * 1.3, 1)
					if j >= 0:
						dmg[i] *= 2.0
						_fire(i, j)
						dmg[i] *= 0.5
		"phalanx_push":
			for i in _allies():
				var dir := (point - pos[i]).normalized()
				for j in units_in(pos[i] + dir * 14.0, 22.0, 1):
					if not (flags[j] & F_BOSS):
						_knock(j, dir * 40.0)
						stun[j] = maxf(stun[j], 0.8)
					damage(j, dmg[i] * 1.5, i, false)
			fdir = (point - pos[0]).normalized()
		"arrow_storm":
			for k in 36:
				var at := point + Vector2(rng.randf_range(-80, 80), rng.randf_range(-80, 80))
				var from := pos[0] + Vector2(rng.randf_range(-30, 30), rng.randf_range(-30, 30))
				_spawn_proj(from, at, 18.0 * float(army_build["squads"][0]["dmg"]) / 7.0, 0, PK["arrow"], 16.0, -1, rng.randf_range(180, 320))
		"khukuri_rush":
			add_buff("rush", 5.0, 1.0)
			for i in _allies():
				var j := nearest(pos[i], 160.0, 1)
				if j >= 0:
					pos[i] = _unstick(pos[i].lerp(pos[j], 0.8))
					target[i] = j
		"immortal_wave":
			var c := 0
			for i in range(1, n):
				if c >= 6 or reserve <= 0:
					break
				if alive[i] == 0 and team[i] == 0 and not (flags[i] & (F_SPECTRAL | F_REASM | F_RISE)) and not _pending_has(i):
					reserve -= 1
					stats["lost"] = maxi(0, int(stats["lost"]) - 1)
					pos[i] = _unstick(pos[0] + Vector2(rng.randf_range(-20, 20), rng.randf_range(-20, 20)))
					_revive(i, 1.0)
					c += 1
		"encircle":
			add_buff("volley2", 8.0, 1.0)
			charge_pt = point
			mode = Mode.CHARGE
			mode_t = 8.0
		"iaijutsu":
			for i in _allies():
				if cls_name[i] == "infantry":
					var j := nearest(pos[i], 90.0, 1)
					if j >= 0:
						pos[i] = _unstick(pos[j] - (pos[j] - pos[i]).normalized() * 8.0)
						damage(j, dmg[i] * 4.0, i, false)
						atk[i] = 0.3
		"lance_charge", "stampede":
			charge_pt = point
			mode = Mode.CHARGE
			mode_t = 5.0
			for i in _allies():
				if role[i] == R_CAV or (flags[i] & (F_MOUNTED | F_TRAMPLE)):
					prime[i] = 3.0
					target[i] = nearest(point, 120.0, 1)
			add_buff("speed", 3.0, 0.5)
		"testudo_advance":
			add_buff("testudo", 8.0, 1.0)
			for i in _allies():
				prime[i] = 0.0  # pila ready
		"grave_call":
			for i in range(1, n):
				if alive[i] == 0 and team[i] == 0 and not (flags[i] & (F_SPECTRAL | F_GENERAL)):
					_revive(i, 0.5)
					flags[i] |= F_RISEN
					stats["raised"] += 1
		"kiln_rebirth":
			for i in range(1, n):
				if alive[i] == 0 and (flags[i] & F_REASM):
					flags[i] &= ~F_REASM
					_revive(i, 0.8)
					stats["reassembled"] += 1
		"smite":
			var hit := 0
			for j in units_in(point, 160.0, 1):
				if hit >= 8:
					break
				damage(j, 70.0, -1, true)
				_ev("boom", {"pos": pos[j], "r": 14.0, "kind": 9})
				hit += 1
			for i in _allies():
				hp[i] = minf(mhp[i], hp[i] + mhp[i] * 0.2)
		"broadside":
			for k in 24:
				var at := point + Vector2(rng.randf_range(-90, 90), rng.randf_range(-70, 70))
				_spawn_proj(pos[0] + Vector2(rng.randf_range(-20, 20), rng.randf_range(-20, 20)), at, 26.0, 0, PK["bomb"], 22.0, -1, rng.randf_range(220, 320))
		"steel_tide":
			add_buff("fear", 5.0, 0.6)
			charge_pt = point
			mode = Mode.CHARGE
			mode_t = 5.0
			for i in _allies():
				if role[i] == R_CAV or (flags[i] & F_MOUNTED):
					prime[i] = 3.0
		"horns":
			add_buff("horns", 8.0, 0.5)
			charge_pt = point
			mode = Mode.CHARGE
			mode_t = 6.0
		"march_of_dead":
			var c := 0
			for i in corpses.duplicate():
				if c >= 12:
					break
				if alive[i] == 0 and team[i] == 1:
					_convert(i, float(doc.get("convert_life", 25.0)))
					c += 1
	return true


## Send one squad to a point (it fights there until recalled by Rally, or for 15 seconds).
func order_squad(si: int, p: Vector2) -> void:
	squad_order[si] = {"pos": p, "t": 15.0}
	_ev("order", {"pos": p, "squad": si})


func set_weather(w: String, is_night: bool) -> void:
	weather = w
	night = is_night
	var WX: Dictionary = db.act["run"]["weather_fx"].get(w, {})
	weather_speed = float(WX.get("speed", 1.0))
	mon_dmg_mult = float(db.act["run"]["night"]["mon_dmg"]) if is_night else 1.0
	var rm := float(WX.get("ranged", 1.0))
	for i in range(1, n):
		if team[i] == 0 and role[i] == R_RANGED:
			var base := float(army_build["squads"][squad[i]]["range"]) if squad[i] >= 0 and squad[i] < army_build["squads"].size() else reach[i]
			reach[i] = base * rm


func _allies() -> Array[int]:
	var out: Array[int] = []
	for i in range(1, n):
		if alive[i] == 1 and team[i] == 0:
			out.append(i)
	return out


# ------------------------------------------------------------------ line battles (stand-off)
## A company: its soldiers keep station on a moving anchor. plan = its movement pattern (scripts/deck/tactics.gd):
## charge, flank_l, flank_r, skirmish, escort or guard; every soldier in it takes that pattern.
## `wps` are waypoints the anchor marches through first (a flank ride); after them it seeks the nearest enemy.
func add_company(tm: int, ids: Array, plan: String, wps: Array, anchor_: Vector2) -> int:
	var offs := {}
	var sp := 9999.0
	var mv := Tactics.move_id(plan)
	for i in ids:
		mpat[i] = mv
		offs[i] = pos[i] - anchor_
		sp = minf(sp, speed[i])
		anchor[i] = pos[i]
		unit_comp[i] = comps.size()
	comps.append({"team": tm, "ids": ids, "plan": plan, "wps": wps.duplicate(), "anchor": anchor_, "offs": offs,
		"speed": maxf(20.0, sp * 0.95), "lock": plan.begins_with("flank") and not wps.is_empty()})
	_abil_company_setup(comps[-1])
	return comps.size() - 1


## How close an enemy must be before this soldier breaks ranks, by its movement pattern: chargers take on anything on
## the field, shooters anything near their range, escorts what reaches them, guards only what comes near their post.
func _line_r(i: int) -> float:
	if line_hunt:
		return 900.0  # the hunt: everyone, guards included, goes for the nearest foe anywhere
	var ci: int = unit_comp.get(i, -1)
	if ci >= 0 and bool(comps[ci]["lock"]):
		return Tactics.FLANK_RIDE_R
	match int(mpat[i]):
		Tactics.MV_GUARD:
			return reach[i] + (10.0 if _shoots(i) else Tactics.GUARD_PAD)
		Tactics.MV_SKIRMISH:
			return reach[i] + Tactics.SKIRMISH_PAD
		Tactics.MV_ESCORT:
			return maxf(Tactics.ESCORT_R, reach[i] + 20.0)
	return Tactics.CHARGE_R


func _shoots(i: int) -> bool:
	return role[i] == R_RANGED if team[i] == 0 else (role[i] == M_RANGED or role[i] == M_CASTER)


## Is this soldier holding a post on purpose right now (a guard, before the hunt)?
func _guarding(i: int) -> bool:
	return line_mode and not line_hunt and mpat[i] == Tactics.MV_GUARD and not (flags[i] & F_BOSS)


## Where a soldier looks for its next foe from: a guard from its post, everyone else from where they stand.
func _look_from(i: int) -> Vector2:
	return anchor[i] if _guarding(i) else pos[i]


## Pick a foe by attack pattern: volleys spread, snipers pick the wounded and the shooters, barrages the thickest knot,
## everyone else the nearest. Smart squads (a beaten boss's) use their fight IQ.
func _pick(i: int, center: Vector2, r: float) -> int:
	var foe := 1 - team[i]
	if team[i] == 0 and smart_sq.has(squad[i]):
		return _smart_target(i, center, r)
	match int(apat[i]):
		Tactics.A_VOLLEY:
			return _spread_target(center, r, foe)
		Tactics.A_SNIPE:
			return _snipe_target(i, center, r, foe)
		Tactics.A_BARRAGE:
			return _cluster_target(center, r, foe)
	if team[i] == 0 and role[i] == R_RANGED:
		return _spread_target(center, r, foe)
	return nearest(center, r, foe)


## Snipe: the most hurt enemy, with shooters and healers ahead of the rest; distance counts a little.
func _snipe_target(i: int, center: Vector2, r: float, foe: int) -> int:
	var best := -1
	var bs := INF
	for j in units_in(center, r, foe):
		var sc := 100.0 * hp[j] / maxf(1.0, mhp[j]) + pos[j].distance_to(pos[i]) * 0.2
		if role[j] in [R_RANGED, R_SUPPORT, M_RANGED, M_CASTER]:
			sc -= 40.0
		if sc < bs:
			bs = sc
			best = j
	return best


## Barrage: of a few enemies in range, the one with the most of its friends packed around it.
func _cluster_target(center: Vector2, r: float, foe: int) -> int:
	var c := units_in(center, r, foe)
	if c.is_empty():
		return -1
	var best := -1
	var bn := -1
	for k in mini(6, c.size()):
		var j := c[rng.randi() % c.size()]
		var m := units_in(pos[j], 24.0, foe).size()
		if m > bn:
			bn = m
			best = j
	return best


## Cleave: the blow also catches up to two more enemies beside the target, for half damage.
func _cleave(i: int, tg: int, amount: float) -> void:
	var k := 0
	for j in units_in(pos[tg], Tactics.CLEAVE_R + rad[tg], team[tg]):
		if j == tg or (flags[j] & F_GENERAL):
			continue
		damage(j, amount * Tactics.CLEAVE_K, i, false)
		k += 1
		if k >= 2:
			break


func _line_tick(dt: float) -> void:
	for ci in comps.size():
		var C: Dictionary = comps[ci]
		var ids: Array = C["ids"]
		var live: Array = []
		for i in ids:
			if alive[i] == 1:
				live.append(i)
		if live.is_empty():
			continue
		var engaged := false
		var cen := Vector2.ZERO
		for i in live:
			cen += pos[i]
			var tg := target[i]
			if tg >= 0 and alive[tg] == 1 and pos[i].distance_to(pos[tg]) < reach[i] + 30.0:
				engaged = true
		cen /= live.size()
		var tm := int(C["team"])
		var foe := 1 - tm
		var a: Vector2 = C["anchor"]
		var plan := str(C["plan"])
		if line_freeze:
			continue
		if plan == "guard" and not line_hunt:
			continue  # a guard's post stays where it was planted
		if engaged and not bool(C["lock"]):
			a = a.lerp(cen, minf(1.0, dt * 2.0))
		else:
			var wps: Array = C["wps"]
			var goal := a
			var go := true
			if not wps.is_empty():
				goal = wps[0]
				if a.distance_to(goal) < 10.0:
					wps.pop_front()
					if wps.is_empty():
						C["lock"] = false
			else:
				var j := nearest(a, 2000.0, foe)
				if j < 0:
					go = false
				else:
					goal = pos[j]
					if plan == "skirmish":
						var rr := 9999.0
						for i in live:
							rr = minf(rr, reach[i])
						if a.distance_to(goal) < rr * 0.85:
							go = false
					elif plan == "escort":
						var best := -1
						var bd := 1e9
						for k in comps.size():
							var D: Dictionary = comps[k]
							if int(D["team"]) == tm and str(D["plan"]) == "charge" and k != ci:
								var dd := (D["anchor"] as Vector2).distance_squared_to(a)
								if dd < bd:
									bd = dd
									best = k
						if best >= 0:
							goal = (comps[best]["anchor"] as Vector2) + Vector2(0, 40.0 if tm == 0 else -40.0)
			if go:
				a = a.move_toward(goal, float(C["speed"]) * dt * (1.0 + RUSH_K * minf(1.0, rush_t)) * ground_at(ground_k, a) * slope_k(a, goal - a))  # [terrain hook] [ground]
		C["anchor"] = a
		for i in live:
			anchor[i] = a + (C["offs"][i] as Vector2)


## Hits from the side and rear hurt more: compare the attacker's direction with where the defender is facing (its
## target, or its army's front when it has none).
func _facing_mult(i: int, src: int) -> float:
	var tg := target[i]
	var fr: Vector2
	if tg >= 0 and alive[tg] == 1 and tg != src:
		fr = (pos[tg] - pos[i]).normalized()
	elif tg == src:
		# the foe it faces: a blow from the front ([formations] a shield wall's cut)
		return 1.0 - float(form_fx[i][0]) if not form_fx.is_empty() and form_fx.has(i) else 1.0
	else:
		fr = Vector2(0, -1) if team[i] == 0 else Vector2(0, 1)
	var dv := (pos[src] - pos[i]).normalized()
	var d := fr.dot(dv)
	var fd := float(facing["front_dot"])
	if not form_fx.is_empty() and (form_fx.has(i) or form_fx.has(src)):
		return _form_facing(i, src, d, fd)  # [formations]
	if d >= fd:
		return 1.0
	flank_hits[team[src]] += 1
	if d < -fd:
		morale[i] = maxf(0.0, morale[i] - float(facing["rear_morale"]))
		if t - _flank_ev_t > 0.7:
			_flank_ev_t = t
			_ev("flanked", {"pos": pos[i], "team": team[i]})
		return float(facing["rear"])
	return float(facing["side"])


## [formations] _facing_mult when a box's formation is in it (section 17.9): a shield wall's front, a wedge's or a
## column's weak sides, a square with no flanks, the horns striking flanks harder.
func _form_facing(i: int, src: int, d: float, fd: float) -> float:
	var me: Array = form_fx.get(i, [])
	var m := 1.0
	if d >= fd:
		return 1.0 - (float(me[0]) if not me.is_empty() else 0.0)
	flank_hits[team[src]] += 1
	if d < -fd:
		morale[i] = maxf(0.0, morale[i] - float(facing["rear_morale"]))
		if t - _flank_ev_t > 0.7:
			_flank_ev_t = t
			_ev("flanked", {"pos": pos[i], "team": team[i]})
		m = float(facing["rear"])
	else:
		m = float(facing["side"])
	if not me.is_empty():
		m = 1.0 if float(me[2]) > 0.0 else m * float(me[1])
	if form_fx.has(src):
		m *= float(form_fx[src][3])
	return m


# ------------------------------------------------------------------ signature abilities
## Every enemy company casts its unit type's ability (data/deck/abilities.json via AbilityBook) on a cooldown; a boss
## casts two of its era and, once, a named ultimate. Mostly for show: each hit is capped at a share of the target's
## health (less for the king), an area hits at most a dozen, and only a few casts fly at once. A cast is one "abil"
## event with its impact points and their delays, so the battlefield's effects (scripts/deck/ability_fx.gd) land
## exactly when the hits do.
const ABIL_MAX_HITS := 12


func _abil_company_setup(C: Dictionary) -> void:
	var ids: Array = C["ids"]
	if ids.is_empty():
		return
	C["abil"] = str(abil_of.get(int(ids[0]), ""))
	var f: Array = AbilityBook.limits().get("first", [2.0, 6.0])
	C["acd"] = abil_rng.randf_range(float(f[0]), float(f[1]))


func _abil_boss_setup(i: int, boss_name: String, model_key: String) -> void:
	var K := AbilityBook.boss_kit(boss_name, model_key)
	var B: Dictionary = boss_info[i]
	B["abil"] = (K.get("abil", []) as Array).duplicate()
	B["ult"] = str(K.get("ult", ""))
	B["title"] = str(K.get("title", ""))
	B["acd"] = abil_rng.randf_range(3.0, 5.0)
	B["born"] = t
	B["ult_done"] = false


func _abil_tick(dt: float) -> void:
	abil_gap = maxf(0.0, abil_gap - dt)
	var k := 0
	while k < abil_live.size():
		abil_live[k][0] = float(abil_live[k][0]) - dt
		if float(abil_live[k][0]) <= 0.0:
			abil_live.remove_at(k)
		else:
			k += 1
	if not brace.is_empty():
		for j in brace.keys():
			brace[j][0] = float(brace[j][0]) - dt
			if float(brace[j][0]) <= 0.0 or alive[j] == 0:
				brace.erase(j)
	if not abil_guard.is_empty():
		for j in abil_guard.keys():
			abil_guard[j][0] = float(abil_guard[j][0]) - dt
			if float(abil_guard[j][0]) <= 0.0 or alive[j] == 0:
				abil_guard.erase(j)
	_abil_queue(dt)
	if line_freeze or not abil_on:
		return
	var L := AbilityBook.limits()
	for C in comps:
		if not abil_teams.has(int(C["team"])) or str(C.get("abil", "")) == "":
			continue
		C["acd"] = float(C["acd"]) - dt
		if float(C["acd"]) > 0.0:
			continue
		var only := str(abil_demo.get("only", ""))
		var id := only if only != "" and not bool(AbilityBook.spec(only).get("ult", false)) else str(C["abil"])  # (an ultimate is the boss's)
		var S := AbilityBook.spec(id)
		if abil_gap > 0.0 or abil_live.size() >= int(L.get("casts", 8)) or (bool(S.get("big", false)) and _abil_big() >= int(L.get("big", 2))):
			C["acd"] = 0.3
			continue
		var c := _abil_caster(C["ids"], float(S.get("range", 170.0)), str(S.get("kind", "")) == "aura")
		if c.is_empty():
			C["acd"] = 0.5
			continue
		var cd_r: Array = S.get("cd", [9.0, 13.0])
		C["acd"] = abil_rng.randf_range(float(cd_r[0]), float(cd_r[1])) if abil_demo.is_empty() else float(abil_demo.get("every", 3.0))
		abil_cast(int(c[0]), id, c[1], C["ids"])
	for i in boss_info.keys():
		if alive[i] == 1 and abil_teams.has(int(team[i])) and (boss_info[i] as Dictionary).has("abil"):
			_abil_boss(i, dt)


func _abil_big() -> int:
	var c := 0
	for e in abil_live:
		if e[1]:
			c += 1
	return c


## Who in the company casts, and where: a soldier with a foe within the ability's range (the foe's thickest knot).
## Auras need only a foe close by. [] when nobody can.
func _abil_caster(ids: Array, rng_: float, aura_: bool) -> Array:
	var foe := -1
	for i in ids:
		if alive[i] == 0 or stun[i] > 0.0:
			continue
		if foe < 0:
			foe = 1 - team[i]
		var tg := target[i]
		if tg < 0 or alive[tg] == 0 or team[tg] != foe:
			continue
		var d := pos[i].distance_to(pos[tg])
		if aura_:
			if d < reach[i] + 60.0:
				return [i, pos[i]]
			continue
		if d <= rng_:
			var cl := _abil_cluster(pos[tg], foe)
			return [i, pos[cl] if cl >= 0 else pos[tg]]
	return []


## The thickest knot of foes near p (its own random stream).
func _abil_cluster(p: Vector2, foe: int) -> int:
	var c := units_in(p, 50.0, foe)
	if c.is_empty():
		return -1
	var best := -1
	var bn := -1
	for k in mini(5, c.size()):
		var j := c[abil_rng.randi() % c.size()]
		var m := units_in(pos[j], 24.0, foe).size()
		if m > bn:
			bn = m
			best = j
	return best


func _abil_boss(i: int, dt: float) -> void:
	var B: Dictionary = boss_info[i]
	var L := AbilityBook.limits()
	var foe := 1 - team[i]
	var ult_t := float(abil_demo.get("ult", L.get("ult_t", 22.0)))
	var only := str(abil_demo.get("only", ""))
	if only != "" and bool(AbilityBook.spec(only).get("ult", false)):
		if str(B["ult"]) != only:
			B["ult"] = only  # the showcase picks the ultimate
			B["title"] = "%s: %s" % [str(B["title"]).get_slice(":", 0), str(AbilityBook.spec(only).get("name", only)).to_upper()]
	if not bool(B["ult_done"]) and str(B["ult"]) != "" and (hp[i] < mhp[i] * float(L.get("ult_hp", 0.6)) or t - float(B["born"]) > ult_t):
		var j := nearest(pos[i], 400.0, foe)
		if j < 0:
			j = 0 if alive[0] == 1 else -1
		if j >= 0:
			B["ult_done"] = true
			var cl := _abil_cluster(pos[j], foe)
			abil_cast(i, str(B["ult"]), pos[cl] if cl >= 0 else pos[j], [], true, str(B["title"]))
			B["acd"] = maxf(float(B["acd"]), 6.0)
			return
	B["acd"] = float(B["acd"]) - dt
	if float(B["acd"]) > 0.0 or abil_gap > 0.0 or (B["abil"] as Array).is_empty():
		return
	var id: String = B["abil"][abil_rng.randi() % (B["abil"] as Array).size()]
	var S := AbilityBook.spec(id)
	var j2 := nearest(pos[i], float(S.get("range", 170.0)), foe)
	if j2 < 0:
		B["acd"] = 0.5
		return
	var cd_r: Array = L.get("boss_cd", [7.0, 10.0])
	B["acd"] = abil_rng.randf_range(float(cd_r[0]), float(cd_r[1]))
	var cl2 := _abil_cluster(pos[j2], foe)
	abil_cast(i, id, pos[cl2] if cl2 >= 0 else pos[j2], [])


## Cast ability `id` from unit i at point tp (`crew`: its company, whose soldiers the effects fire from). Schedules the
## hits and sends the "abil" event. Returns false when the ability is unknown. `ov` overrides the spec for the king's
## own abilities (the Town's, flat): {amt (damage per hit), cap (of the target's max HP), gcap, n, from, budget (the
## whole cast's damage, at most: its hits share it)}.
func abil_cast(i: int, id: String, tp: Vector2, crew: Array = [], ult := false, title := "", ov: Dictionary = {}) -> bool:
	var S := AbilityBook.spec(id)
	if S.is_empty():
		return false
	var R := abil_rng
	var from: Vector2 = ov.get("from", pos[i])
	var d := tp - from
	var dir := d.normalized() if d.length() > 1.0 else Vector2(0, 1 if team[i] == 1 else -1)
	var side := dir.orthogonal()
	var kind := str(S["kind"])
	var foe := 1 - team[i]
	var amt := float(ov.get("amt", dmg[i] * float(S.get("dmg", 0.5))))
	var cap := float(ov.get("cap", S.get("cap", 0.1)))
	var gcap := float(ov.get("gcap", S.get("gen_cap", AbilityBook.limits().get("gen_cap", 0.05))))
	var n_ := int(ov.get("n", S.get("n", 1)))
	phys.ability_cast(id, S, from, dir, tp, i)
	_abil_budget = {"left": float(ov["budget"])} if ov.has("budget") else null
	var r_ := float(S.get("r", 0.0))
	var aoe_ := float(S.get("aoe", 0.0))
	var t0 := float(S.get("tele_t", 0.0))
	var tt := float(S.get("t", 0.0))
	var stn := float(S.get("stun", 0.0))
	var kn := float(S.get("knock", 0.0)) - float(S.get("pull", 0.0))
	var lanes := maxi(1, int(S.get("lanes", 1)))
	var pts: Array = []      # [delay, point, radius] for the effects
	var lane_off: Array = []
	for l in lanes:
		lane_off.append((l - (lanes - 1) / 2.0) * 28.0)
	match kind:
		"volley", "strike", "shell":
			var single := aoe_ <= 0.0
			var st := float(S.get("stagger", 0.0))
			var dts := float(S.get("dt", 0.0))
			for k in n_:
				var p := tp
				if r_ > 0.0:
					p += Vector2.from_angle(R.randf() * TAU) * r_ * sqrt(R.randf())
				var dl := t0 + tt + (st * R.randf() if st > 0.0 else dts * k)
				pts.append([dl, p, aoe_ if not single else 5.0])
				_abil_q(dl, p, aoe_ if not single else 6.0, amt, cap, gcap, i, stn, kn, Vector2.ZERO, foe, single)
		"skip":
			var step := float(S.get("step", 30.0))
			var dts := float(S.get("dt", 0.2))
			for l in lanes:
				var start: Vector2 = tp - dir * step + side * float(lane_off[l])
				for k in n_:
					var p := start + dir * step * k
					var dl := t0 + tt + dts * k + l * 0.15
					pts.append([dl, p, aoe_])
					_abil_q(dl, p, aoe_, amt, cap, gcap, i, stn, kn, dir, foe, false)
		"walk":
			var step := float(S.get("step", 22.0))
			var dts := float(S.get("dt", 0.3))
			for l in lanes:
				for k in n_:
					var p: Vector2 = tp + dir * step * (k - (n_ - 1) / 2.0) + side * float(lane_off[l]) * 1.6 + Vector2(R.randf_range(-5, 5), R.randf_range(-5, 5))
					var dl := t0 + tt + dts * k + l * 0.2
					pts.append([dl, p, aoe_])
					_abil_q(dl, p, aoe_, amt, cap, gcap, i, stn, kn, Vector2.ZERO, foe, false)
		"sweep":
			var dur := float(S.get("dur", 1.0))
			var w := float(S.get("w", 8.0))
			for k in n_:
				var u := float(k) / maxf(1.0, n_ - 1.0)
				var p := tp + side * r_ * (u * 2.0 - 1.0) + dir * R.randf_range(-6, 6)
				var dl := t0 + dur * u
				pts.append([dl, p, w])
				_abil_q(dl, p, w, amt, cap, gcap, i, stn, kn, Vector2.ZERO, foe, false)
		"line":
			var w := float(S.get("w", 8.0))
			var ln := float(S.get("len", 0.0))
			if ln <= 0.0:
				pts.append([t0 + tt, tp, w])
				_abil_q(t0 + tt, tp, w, amt, cap, gcap, i, stn, kn, dir, foe, true)
			else:
				for k in n_:
					var p := from + dir * ln * (k + 1.0) / n_
					pts.append([t0 + tt, p, w])
					_abil_q(t0 + tt, p, w, amt, cap, gcap, i, stn, kn, dir, foe, false)
		"cone":
			var ln := float(S.get("len", 60.0))
			var ang := float(S.get("ang", 0.5))
			var dur := float(S.get("dur", 0.5))
			for k in n_:
				var u := (k + 1.0) / n_
				var a := R.randf_range(-ang, ang) * 0.5
				var dist := ln * (0.3 + 0.7 * u)
				var p := from + dir.rotated(a) * dist
				var hr := maxf(10.0, dist * ang * 0.35)
				var dl := t0 + dur * u
				pts.append([dl, p, hr])
				_abil_q(dl, p, hr, amt, cap, gcap, i, stn, kn, dir, foe, false)
			var burn := float(S.get("burn", 0.0))
			if burn > 0.0:
				_abil_burn(pts, burn, amt, cap, gcap, i, foe)
		"charge":
			var ln := minf(float(S.get("len", 90.0)), d.length() + 30.0)
			var w := float(S.get("w", 12.0))
			var dur := float(S.get("dur", 0.6))
			for l in lanes:
				var start: Vector2 = from + side * float(lane_off[l])
				for k in n_:
					var u := (k + 1.0) / n_
					var p := start + dir * ln * u
					var dl := t0 + dur * u
					pts.append([dl, p, w])
					_abil_q(dl, p, w, amt, cap, gcap, i, stn, kn, dir, foe, false)
			if bool(S.get("move", false)) and not (flags[i] & F_BOSS):
				_abil_q(t0 + dur, from + dir * maxf(0.0, minf(ln, d.length() - 8.0)), 0.0, 0.0, 0.0, 0.0, i, 0.0, 0.0, Vector2.ZERO, -1, false)
		"leap":
			pts.append([t0 + tt, tp, aoe_])
			_abil_q(t0 + tt, tp, aoe_, amt, cap, gcap, i, stn, kn, Vector2.ZERO, foe, false)
			if not (flags[i] & F_BOSS):
				_abil_q(t0 + tt, tp - dir * 8.0, 0.0, 0.0, 0.0, 0.0, i, 0.0, 0.0, Vector2.ZERO, -1, false)
		"flyover":
			var ln := float(S.get("len", 200.0))
			var dur := float(S.get("dur", 1.0))
			for l in lanes:
				for k in n_:
					var u := float(k) / maxf(1.0, n_ - 1.0)
					var p: Vector2 = tp + dir * ln * (u - 0.5) + side * float(lane_off[l]) * 1.4
					var dl := t0 + tt + dur * u + l * 0.35
					pts.append([dl, p, aoe_])
					_abil_q(dl, p, aoe_, amt, cap, gcap, i, stn, kn, Vector2.ZERO, foe, false)
			var burn2 := float(S.get("burn", 0.0))
			if burn2 > 0.0:
				_abil_burn(pts, burn2, amt, cap, gcap, i, foe)
		"cloud":
			var dur := float(S.get("dur", 4.0))
			for k in n_:
				var dl := tt + dur * k / maxf(1.0, n_)
				_abil_q(dl, tp, aoe_, amt, cap, gcap, i, stn, kn, Vector2.ZERO, foe, false)
			pts.append([tt, tp, aoe_])
		"pulse":
			var c := tp if bool(S.get("at_target", false)) else from
			pts.append([t0 + 0.15, c, r_])
			_abil_q(t0 + 0.15, c, r_, amt, cap, gcap, i, stn, kn, Vector2.ZERO, foe, false)
		"aura":
			var heal_ := float(S.get("heal", 0.0))
			var guard_ := float(S.get("guard", 0.0))
			var dur := float(S.get("dur", 4.0))
			var cnt := 0
			for j in units_in(from, r_, team[i]):
				if cnt >= 16:
					break
				cnt += 1
				if heal_ > 0.0:
					hp[j] = minf(mhp[j], hp[j] + mhp[j] * heal_)
				if guard_ > 0.0:
					abil_guard[j] = [dur, guard_]
			pts.append([0.0, from, r_])
	# a telegraph on the ground where the blow will land (drawn by FxLayer; telegraph only)
	var tele := str(S.get("tele", ""))
	if tele != "" and not pts.is_empty():
		var first := 999.0
		for p in pts:
			first = minf(first, float(p[0]))
		var tm := maxf(0.3, first)
		match tele:
			"circle":
				var rr := maxf(aoe_, r_) + maxf(aoe_, 8.0) * 0.5
				telegraphs.append({"kind": "a_circle", "pos": tp, "t": 0.0, "tmax": tm, "dmg": 0.0, "team": foe, "r": maxf(rr, 16.0), "src": -1, "ult": ult})
			"line":
				var a: Vector2 = pts[0][1]
				var b: Vector2 = pts[-1][1]
				if kind == "charge" or kind == "line":
					a = from
				telegraphs.append({"kind": "a_line", "pos": a, "to": b, "t": 0.0, "tmax": tm, "dmg": 0.0, "team": foe, "r": maxf(10.0, float(S.get("w", aoe_))), "src": -1})
			"cone":
				telegraphs.append({"kind": "a_cone", "pos": from, "to": from + dir * float(S.get("len", 60.0)), "ang": float(S.get("ang", 0.5)), "t": 0.0, "tmax": tm, "dmg": 0.0, "team": foe, "r": 0.0, "src": -1})
	var last := 0.0
	for p in pts:
		last = maxf(last, float(p[0]))
	_abil_budget = null
	abil_live.append([last + 0.4, bool(S.get("big", false))])
	abil_gap = float(AbilityBook.limits().get("gap", 0.3))
	atk[i] = 0.5
	cd[i] = maxf(cd[i], 0.4)
	var srcs := PackedVector2Array()
	for j in crew:
		if alive[j] == 1 and srcs.size() < 10:
			srcs.append(pos[j])
	if srcs.is_empty():
		srcs.append(from)
	abil_stats["casts"] = int(abil_stats["casts"]) + 1
	abil_stats["by"][id] = int(abil_stats["by"].get(id, 0)) + 1
	if ult:
		abil_stats["ults"] = int(abil_stats["ults"]) + 1
	_ev("abil", {"id": id, "src": i, "from": from, "to": tp, "dir": dir, "pts": pts, "srcs": srcs, "team": team[i],
		"ult": ult, "title": title, "lanes": lanes, "boss": (flags[i] & F_BOSS) != 0})
	return true


func _abil_q(dl: float, p: Vector2, r: float, amount: float, cap: float, gcap: float, src: int, stn: float, kn: float, kdir: Vector2, foe: int, single: bool) -> void:
	abil_q.append([dl, p, r, amount, cap, gcap, src, stn, kn, kdir, foe, single, _abil_budget])


## Burning ground where the blow landed: a few light ticks over `burn` seconds.
func _abil_burn(pts: Array, burn: float, amt: float, cap: float, gcap: float, src: int, foe: int) -> void:
	var ticks := int(ceil(burn))
	for k in range(0, pts.size(), 2):
		var P: Array = pts[k]
		for q in ticks:
			_abil_q(float(P[0]) + 0.8 + q, P[1], maxf(10.0, float(P[2]) * 0.8), amt * 0.2, cap * 0.4, gcap * 0.4, src, 0.0, 0.0, Vector2.ZERO, foe, false)


func _abil_queue(dt: float) -> void:
	var k := 0
	while k < abil_q.size():
		var e: Array = abil_q[k]
		e[0] = float(e[0]) - dt
		if float(e[0]) > 0.0:
			k += 1
			continue
		abil_q.remove_at(k)
		_abil_hit(e)


func _abil_hit(e: Array) -> void:
	var p: Vector2 = e[1]
	var src := int(e[6])
	var foe := int(e[10])
	if foe < 0:
		# a dash or leap ends: the caster lands here
		if src >= 0 and src < n and alive[src] == 1:
			pos[src] = _unstick(p)
		return
	var amount := float(e[3])
	if amount <= 0.0 and float(e[7]) <= 0.0:
		return
	if src >= 0 and (src >= n or alive[src] == 0 or team[src] == foe):
		src = -1
	var list: PackedInt32Array
	if bool(e[11]):
		var j1 := nearest(p, float(e[2]) + 2.0, foe)
		if j1 >= 0:
			list.append(j1)
	else:
		list = units_in(p, float(e[2]), foe)
	var cnt := 0
	for j in list:
		if cnt >= ABIL_MAX_HITS:
			break
		cnt += 1
		var a := minf(amount, float(e[4]) * mhp[j])
		var is_gen := (flags[j] & F_GENERAL) != 0
		if is_gen:
			a = minf(a, float(e[5]) * mhp[j])
		if e[12] != null:
			a = minf(a, minf(hp[j], float(e[12]["left"])))  # the cast's shared pool (an overkill doesn't spend it)
			e[12]["left"] = float(e[12]["left"]) - a
		if a > 0.0:
			abil_stats["hits"] = int(abil_stats["hits"]) + 1
			abil_stats["dmg"] = float(abil_stats["dmg"]) + a
			damage(j, a, src, true)
		if alive[j] == 0 or is_gen or (flags[j] & F_BOSS):
			continue
		if float(e[7]) > 0.0:
			stun[j] = maxf(stun[j], float(e[7]))
		var kn := float(e[8])
		if kn != 0.0:
			var kd: Vector2 = e[9]
			if kd == Vector2.ZERO:
				kd = (pos[j] - p).normalized() if pos[j].distance_squared_to(p) > 0.01 else Vector2.from_angle(float(j))
			_knock(j, kd * kn)
