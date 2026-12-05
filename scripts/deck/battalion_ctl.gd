class_name BattalionCtl
extends RefCounted
## Your boxes in the fight (docs/tactical_design_v2.md section 17.2-17.3), from two boxes on. A box is its squads'
## sim companies (BattleSim.add_company, one per card as always), held in the box's shape: each company keeps its
## offset from the box's anchor, and while the box marches they all move at the box's pace. This controller only moves
## anchors: every tick_hz (10 Hz) it checks each box's trigger, walks it along its drawn route, halts it at contact and
## marches it on once clear, and at the end of the route lets every squad fight its own way again (engage / pursue),
## or holds or returns. Per-box state only: no soldier paths on his own, so it costs a few dozen vector ops a tick.
##
## Also the commander's commands (section 11.3): Re-order, Call Reserves, Hold the Line, Rally, and the horn that
## releases every battalion set to move On signal. And the battle's tactical log (events for the debrief, section 12).

signal said(text: String, col: Color)  # a line for the HUD (trigger fired, command used)

var F: Node            # the DeckField
var sim: BattleSim
var run: DeckRun
var T: Dictionary      # tactics.json
var bats: Array = []   # one state per battalion (see deploy)
var by_bid := {}
var t := 0.0
var _acc := 0.0
var _quiet := 0.0  # seconds with no battalion in contact
var horn := false      # the horn has sounded (On signal battalions go)
var charges := {}      # command id -> charges left
var gap := 0.0         # seconds until the next command
var gap_k := 1.0       # the Marshal's shorter gap (x0.75)
var events: Array = [] # the tactical log: {t, kind, bid, ...}
var snaps: Array = []  # every snap_s: [t, [[bid, x, y, alive], ..], king x, y]
var _snap_t := 0.0
var stats := {}        # bid -> {dealt, taken, lost, contact_t, idle_t, moved}

const ST_WAIT := "wait"
const ST_MARCH := "march"
const ST_CONTACT := "contact"
const ST_END := "end"
const ST_RESERVE := "reserve"
const ST_BRACE := "brace"
const ARCS := ["front", "left", "right", "rear"]

# [contact] box-level contact (docs/tactical_design_v2.md sections 2.5 and 5; tactics.json "contact"), at tick_hz:
# each box and each enemy company is a footprint (a circle round its living men); footprints that touch are in contact,
# on an arc of the box (front, left, right, rear, against the way it faces). A marching box halts at the line, an enemy
# company riding a route halts where it meets a box (no pass-through), and contact off the front is a flank.
var efp: Array = []      # this tick's enemy footprints: [Vector3(x, y, r)] by company index (r < 0: none)
var contacts: Array = []  # this tick's contacts: [{bid, ci, arc, pos}]
var slice := {}  # [slice B, C] the live bonds and the commander (Slice.on_deploy): {bonds: LiveBonds, cmdr: CommanderMode}


## Field your battalions: by_squad maps each posted sim squad to its soldier ids. Squads in no battalion (a test or an
## older path) fight as before, one company each.
## every_box: field even a lone box as a block (the tests); otherwise one box fights the way the army always has.
func deploy(field: Node, by_squad: Dictionary, every_box := false) -> BattalionCtl:
	F = field
	sim = field.sim
	run = field.run
	T = Battalions.cfg()
	var sq_of := {}
	for si in by_squad:
		sq_of[int(F.squads[si]["sid"])] = si
	var used := {}
	var R: Dictionary = T["route"]
	# one box fights as the army always has (each squad its own company); from two boxes each box is one block
	var boxes: Array = run.battalions if every_box or Battalions.multi(run) else []
	for b in boxes:
		var bid := int(b["id"])
		var ids: Array = []
		var sids: Array = []
		for sid in run.battalion_sids(bid):
			if sq_of.has(int(sid)):
				var si: int = sq_of[int(sid)]
				ids.append_array(by_squad[si])
				sids.append(int(sid))
				used[si] = true
		if ids.is_empty():
			continue
		var reserve := bool(b.get("reserve", false))
		var a := _centroid(ids)
		var sh := Vector2.ZERO
		if reserve:
			# reserves wait out of the fight, behind the camp line
			sh = Vector2(0.0, F.map.march_y + float(T["commander"]["reserve"]["behind"]) - a.y)
			for i in ids:
				sim.pos[i] += sh
				sim.pos_prev[i] = sim.pos[i]
				sim.anchor[i] = sim.pos[i]
			a += sh
		# a company per card, as always, each at its post; the box remembers where each stands in it
		var cis: Array = []
		var off := {}
		var cplan := {}
		var cspeed := {}
		var bsp := INF
		var lead := -1
		var ld := INF
		for sid in sids:
			var si: int = sq_of[int(sid)]
			# its place in the box's formation (line, column, wedge: DeckField.stand_post), where its soldiers stand
			var post: Vector2 = F.stand_post(F.squads[si]["tile"]) if F.has_method("stand_post") else F.map.post(F.squads[si]["tile"])
			post += sh
			var ci := sim.add_company(0, by_squad[si], "guard", [], post)
			cis.append(ci)
			off[ci] = post - a
			cplan[ci] = F.plan_of(F.squads[si]["card"], int(F.squads[si]["tile"].x), F.map.cols)
			cspeed[ci] = float(sim.comps[ci]["speed"])
			bsp = minf(bsp, cspeed[ci])
			if (off[ci] as Vector2).length() < ld:
				ld = (off[ci] as Vector2).length()
				lead = ci
		var route: Array = []
		for pt in b.get("route", []):
			route.append(Battalions.route_px(F.map, pt))
		var ranged_only := true
		for sid in sids:
			if DeckCards.cat(run.db, run.stack(sid)["card"]) != "ranged":
				ranged_only = false
		# [formations] what its formation does (section 17.9): its march speed, and how its men take and give blows
		var FX := Battalions.form_fx(b)
		var spk := float(FX.get("speed", 1.0))
		if spk != 1.0:
			bsp *= spk
			for ci in cspeed:
				cspeed[ci] = float(cspeed[ci]) * spk
		if FX.size() > (1 if FX.has("speed") else 0):
			var fv := [float(FX.get("front_dr", 0.0)), float(FX.get("side_k", 1.0)), 1.0 if bool(FX.get("no_flank", false)) else 0.0,
				float(FX.get("flank_k", 1.0)), float(FX.get("ranged_k", 1.0)), float(FX.get("melee_k", 1.0))]
			for i in ids:
				sim.form_fx[i] = fv
		var st := {"bid": bid, "name": str(b["name"]), "ci": lead, "cis": cis, "off": off, "cplan": cplan, "cspeed": cspeed,
			"speed": bsp, "ids": ids, "sids": sids, "route": route,
			"trigger": (b.get("trigger", {"kind": "now", "v": 0}) as Dictionary).duplicate(), "end": str(b.get("end", R["default_end"])),
			"state": ST_RESERVE if reserve else ST_WAIT, "start": a, "hp": _hp(ids), "n0": ids.size(), "engaged": false,
			"ever": false, "quiet": 0.0, "ranged_only": ranged_only, "reserve": reserve, "fired_t": -1.0, "contact_t": -1.0,
			"prev": "", "brace_t": 0.0, "last_anchor": a}
		bats.append(st)
		by_bid[bid] = st
		stats[bid] = {"dealt": 0.0, "taken": 0.0, "lost": 0, "contact_t": 0.0, "idle_t": 0.0, "moved": 0.0, "n0": ids.size(),
			"flanked": 0, "name": str(b["name"])}
		_mode(st, "hold")
	for si in by_squad:
		if used.has(si):
			continue
		var S: Dictionary = F.squads[si]
		var post: Vector2 = F.map.post(S["tile"])
		var plan: String = F.plan_of(S["card"], int(S["tile"].x), F.map.cols)
		sim.add_company(0, by_squad[si], plan, F.route(0, plan, post), post)
	if bool(T["commander"].get("no_rout", true)):
		sim.no_rout = true
		sim.facing["rear_morale"] = 0.0
	var A: Dictionary = T["commander"]["aura"]
	sim.aura_r = maxf(sim.aura_r, float(A["r"]))
	sim.aura_dmg = maxf(sim.aura_dmg, float(A["dmg"]))
	for c in T["commander"]["commands"]:
		charges[str(c["id"])] = int(c["charges"])
	if F.run and F.run.legends.has("sun_tzu"):
		charges["reorder"] = int(charges.get("reorder", 0)) + 1  # Sun Tzu on the War Council: one more Re-order
	gap = 0.0
	var tree := Engine.get_main_loop() as SceneTree
	var game: Node = tree.root.get_node_or_null("Game") if tree else null
	if game and str((game.get("p") as Dictionary).get("bpa", {}).get("gen_class", "")) == "marshal":
		gap_k = 0.75
	return self


func _centroid(ids: Array) -> Vector2:
	var c := Vector2.ZERO
	var n := 0
	for i in ids:
		if sim.alive[i] == 1:
			c += sim.pos[i]
			n += 1
	return c / maxf(1.0, n)


func _hp(ids: Array) -> float:
	var h := 0.0
	for i in ids:
		if sim.alive[i] == 1:
			h += sim.hp[i]
	return h


## The box's lead company (the one nearest its centre): its waypoints tell how far along the route the box is.
func company(st: Dictionary) -> Dictionary:
	return sim.comps[int(st["ci"])]


## Where the box stands: its anchor (the lead company's, less its offset).
func anchor(st: Dictionary) -> Vector2:
	return (company(st)["anchor"] as Vector2) - (st["off"][int(st["ci"])] as Vector2)


## Send every company of the box along box waypoints pts (each at its own offset), at the box's pace.
func _walk(st: Dictionary, pts: Array, lock := true) -> void:
	for ci in st["cis"]:
		var C: Dictionary = sim.comps[int(ci)]
		var o: Vector2 = st["off"][ci]
		C["plan"] = "march"
		C["wps"] = pts.map(func(p): return (p as Vector2) + o)
		C["lock"] = lock
		C["speed"] = float(st["speed"])


## The box's waypoints still ahead (from the lead company's progress).
func _left(st: Dictionary) -> Array:
	var n := (company(st)["wps"] as Array).size()
	var R: Array = st["route"]
	return R.slice(maxi(0, R.size() - n)) if n > 0 else []


## Set how the battalion's company moves: hold (its anchor stays, it fights what comes near), march (along the
## remaining route, fighting only what blocks the way), engage / skirmish / pursue (seek the nearest foe; shooters keep
## their distance).
func _mode(st: Dictionary, m: String) -> void:
	var mv := Tactics.MV_CHARGE
	match m:
		"hold":
			for ci in st["cis"]:
				var C: Dictionary = sim.comps[int(ci)]
				C["plan"] = "guard"
				C["wps"] = []
				C["lock"] = false
				C["speed"] = float(st["cspeed"][ci])
			mv = Tactics.MV_GUARD
		"march":
			_walk(st, (st["route"] as Array).duplicate())
		"contact":
			# halted at the line: the men fight what is at hand (an escort's reach), not everything in sight
			for ci in st["cis"]:
				sim.comps[int(ci)]["lock"] = false
			mv = Tactics.MV_ESCORT
		"engage", "pursue":
			# the box breaks up into its squads, each fighting its own way (shooters keep their distance, cavalry ride in)
			for ci in st["cis"]:
				var C: Dictionary = sim.comps[int(ci)]
				var pl := str(st["cplan"][ci])
				if pl.begins_with("flank") or pl == "march" or (m == "pursue" and pl == "guard"):
					pl = "charge"
				C["plan"] = pl
				C["wps"] = []
				C["lock"] = false
				C["speed"] = float(st["cspeed"][ci])
				var mvc := Tactics.move_id(pl)
				for i in C["ids"]:
					sim.mpat[i] = mvc
			st["mode"] = m
			return
		"return":
			_walk(st, [st["start"]])
	for i in st["ids"]:
		sim.mpat[i] = mv
	st["mode"] = m


## One frame's worth of battle time (called once per sim tick); does its work at tick_hz.
func tick(step: float) -> void:
	t += step
	gap = maxf(0.0, gap - step)
	_acc += step
	var dt := 1.0 / float(T["route"]["tick_hz"])
	if _acc < dt:
		return
	var el := _acc
	_acc = 0.0
	var _p0 := Prof.t()
	if not horn and bool(F.get("autopilot")) and t >= float(T["route"]["horn_auto_t"]):
		sound_horn()  # the bots' king sounds the horn once the lines are moving
	elif not horn and t >= float(T["route"].get("horn_late_t", 25.0)):
		sound_horn()  # a horn the player never sounds sounds by itself: no box waits on it for ever
	_contact_pass()
	for st in bats:
		_tick_bat(st, el)
	_unstall(el)
	if not slice.is_empty():
		Slice.tick(self, el)  # [slice] the live bonds, the reinforce orders, the commander
	_snap_t -= el
	if _snap_t <= 0.0:
		_snap_t = float(T["debrief"]["snap_s"])
		_snapshot()
	Prof.add("bat.tick", _p0)


func _tick_bat(st: Dictionary, el: float) -> void:
	var R: Dictionary = T["route"]
	var ids: Array = st["ids"]
	var live := 0
	var engaged := false
	var hp := 0.0
	for i in ids:
		if sim.alive[i] == 0:
			continue
		live += 1
		hp += sim.hp[i]
		var tg := sim.target[i]
		if not engaged and tg >= 0 and sim.alive[tg] == 1 and sim.team[tg] != 0 and sim.pos[i].distance_to(sim.pos[tg]) < sim.reach[i] + 30.0:
			engaged = true
	if not (st.get("arcs", {}) as Dictionary).is_empty():
		engaged = true  # [contact] its footprint touches an enemy's
	var S: Dictionary = stats[st["bid"]]
	S["lost"] = int(st["n0"]) - live
	if live == 0:
		if str(st["state"]) != "lost":
			st["state"] = "lost"
			_log("lost", st, {})
		return
	var hurt := float(st["hp"]) - hp
	if hurt > 0.0:
		S["taken"] = float(S["taken"]) + hurt
	var attacked := hurt > float(st["hp"]) * float(R["attacked_hp"]) or live < int(st.get("live", live))
	st["hp"] = hp
	st["live"] = live
	var C := company(st)
	var a: Vector2 = anchor(st)
	S["moved"] = float(S["moved"]) + a.distance_to(st["last_anchor"])
	st["last_anchor"] = a
	if engaged:
		S["contact_t"] = float(S["contact_t"]) + el
		if not bool(st["ever"]):
			st["ever"] = true
			st["contact_t"] = t
			_log("contact", st, {"pos": a})
	elif str(st["state"]) in [ST_WAIT, ST_END] and str(st.get("mode", "")) == "hold":
		S["idle_t"] = float(S["idle_t"]) + el
	st["engaged"] = engaged
	if not sim.ground_def.is_empty():
		if engaged and sim.ground_at(sim.ground_def, a) < 0.999:
			S["cover_t"] = float(S.get("cover_t", 0.0)) + el  # [terrain] fighting from woods, hedges, rocks, a hilltop
		if str(st["state"]) == ST_MARCH and sim.ground_at(sim.ground_k, a) < 0.999:
			S["slow_t"] = float(S.get("slow_t", 0.0)) + el  # [terrain] marching through rough ground
	match str(st["state"]):
		ST_WAIT:
			if _triggered(st, attacked):
				_go(st)
		ST_MARCH:
			if engaged:
				st["state"] = ST_CONTACT
				st["quiet"] = 0.0
				_mode(st, "contact")
			elif (C["wps"] as Array).is_empty():
				_arrive(st)
		ST_CONTACT:
			if engaged:
				st["quiet"] = 0.0
			else:
				st["quiet"] = float(st["quiet"]) + el
				if float(st["quiet"]) >= float(R["resume_t"]):
					if (C["wps"] as Array).is_empty():
						_arrive(st)
					else:
						st["state"] = ST_MARCH
						_walk(st, _left(st))
						st["mode"] = "march"
						for i in st["ids"]:
							sim.mpat[i] = Tactics.MV_CHARGE
		ST_END:
			if str(st.get("mode", "")) == "engage" and not engaged:
				# Engage: go for what is near; with nothing near, stand
				if sim.nearest(a, float(R["engage_r"]), 1) < 0:
					_mode(st, "hold")
			elif str(st.get("mode", "")) == "hold" and str(st["end"]) == "engage":
				if sim.nearest(a, float(R["engage_r"]), 1) >= 0:
					_mode(st, "engage")
			elif str(st.get("mode", "")) == "return" and a.distance_to(st["start"]) < float(R["arrive_r"]):
				_mode(st, "hold")
		ST_BRACE:
			st["brace_t"] = float(st["brace_t"]) - el
			if float(st["brace_t"]) <= 0.0:
				st["state"] = str(st["prev"])
				if str(st["state"]) == ST_MARCH:
					_mode(st, "march")
					_walk(st, st.get("wps_left", st["route"]))
				elif str(st["state"]) == ST_END:
					_mode(st, str(st.get("prev_mode", "hold")))
				else:
					_mode(st, "hold")


## A footprint: the circle round the living men of ids (centre, radius), padded, never wider than max_r. r < 0: none.
## One pass: the centre of their bounds, the radius half the bounds' longer side (a block's edge, about).
func _footprint(ids: Array) -> Vector3:
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for i in ids:
		if sim.alive[i] == 1:
			var q: Vector2 = sim.pos[i]
			lo = lo.min(q)
			hi = hi.max(q)
	if lo.x == INF:
		return Vector3(0, 0, -1)
	var c := (lo + hi) * 0.5
	var K: Dictionary = T["contact"]
	return Vector3(c.x, c.y, minf(maxf(hi.x - lo.x, hi.y - lo.y) * 0.5, float(K["max_r"])) + float(K["pad"]))


## The way box st faces: up the field at the start, then the way it last marched (it keeps that front when it halts,
## so a blow from the side is a flank).
func facing(st: Dictionary) -> Vector2:
	var C := company(st)
	if str(st["state"]) == ST_MARCH and not (C["wps"] as Array).is_empty():
		var a := anchor(st)
		var w: Vector2 = (C["wps"] as Array)[0] - (st["off"][int(st["ci"])] as Vector2)
		if w.distance_to(a) > 2.0:
			st["face"] = (w - a).normalized()
	return st.get("face", Vector2.UP)


## The arc of a box facing f that a foe at direction d (from the box) is on: front, left, right or rear.
static func arc_of(f: Vector2, d: Vector2, side_dot: float) -> String:
	var k := f.dot(d.normalized())
	if k >= side_dot:
		return "front"
	if k <= -side_dot:
		return "rear"
	return "left" if f.cross(d) < 0.0 else "right"


## [contact] Footprints, contacts, the halt at the line and flank detection (once per controller tick).
func _contact_pass() -> void:
	var K: Dictionary = T["contact"]
	efp.resize(sim.comps.size())
	for ci in sim.comps.size():
		var C: Dictionary = sim.comps[ci]
		efp[ci] = _footprint(C["ids"]) if int(C["team"]) == 1 else Vector3(0, 0, -1)
	contacts.clear()
	var touch := float(K["touch"])
	var sd := float(K["side_dot"])
	for st in bats:
		var arcs := {}
		if str(st["state"]) in ["lost", ST_RESERVE]:
			st["arcs"] = arcs
			continue
		var fp := _footprint(st["ids"])
		st["fp"] = fp
		if fp.z < 0.0:
			st["arcs"] = arcs
			continue
		var c := Vector2(fp.x, fp.y)
		var f := facing(st)
		for ci in efp.size():
			var e: Vector3 = efp[ci]
			if e.z < 0.0:
				continue
			var ec := Vector2(e.x, e.y)
			if c.distance_to(ec) - fp.z - e.z > touch:
				continue
			var arc := arc_of(f, ec - c, sd)
			arcs[arc] = true
			contacts.append({"bid": int(st["bid"]), "ci": ci, "arc": arc, "pos": c.lerp(ec, fp.z / maxf(1.0, fp.z + e.z))})
			# no pass-through: an enemy company riding a route stops where it meets a box, and fights it
			if bool(K["no_pass"]):
				var EC: Dictionary = sim.comps[ci]
				if not (EC["wps"] as Array).is_empty():
					EC["wps"] = []
					EC["lock"] = false
		# a new arc off the front: flanked (logged once per arc while the contact lasts)
		var was: Dictionary = st.get("arcs", {})
		for arc in arcs:
			if arc != "front" and not was.has(arc):
				stats[st["bid"]]["flanked"] = int(stats[st["bid"]]["flanked"]) + 1
				_log("flanked", st, {"arc": arc, "pos": c})
				if t - float(st.get("flank_said", -99.0)) >= float(T["debrief"]["event_cd"]):
					st["flank_said"] = t  # (one call-out per box every event_cd seconds: a melee would flood the screen)
					said.emit("%s is hit on the %s!" % [str(st["name"]), "rear" if arc == "rear" else "%s flank" % arc], UIKit.RED)
		st["arcs"] = arcs


## Everything the debrief needs (Debrief.build): the boxes, their stats, the log, the snapshots, the battle's length.
func debrief_data() -> Dictionary:
	var B: Array = []
	var first := INF
	for st in bats:
		B.append({"bid": int(st["bid"]), "name": str(st["name"]), "sids": (st["sids"] as Array).duplicate(),
			"trigger": str(st["trigger"]["kind"]), "ever": bool(st["ever"])})
		if bool(st["ever"]):
			first = minf(first, float(st["contact_t"]))
	return {"boxes": B, "stats": stats.duplicate(true), "events": events.duplicate(true), "snaps": snaps.duplicate(true),
		"time": t, "first_contact": first, "king_hurt": sim.alive[0] == 0 or sim.hp[0] < sim.mhp[0] * 0.5}


## Box bid's arcs in contact now (front, left, right, rear); 3 or more: encircled.
func arcs_of(bid: int) -> Array:
	var st: Dictionary = by_bid.get(bid, {})
	return (st.get("arcs", {}) as Dictionary).keys()


## No stalemates: when no battalion has been in contact for stall_t, those standing at an Engage end go looking for
## the enemy (pursue); after hunt_t every battalion still standing (Hold ends, unfired triggers) does too.
func _unstall(el: float) -> void:
	var R: Dictionary = T["route"]
	if bats.any(func(s): return bool(s["engaged"])):
		_quiet = 0.0
	else:
		_quiet += el
	var hunt := t >= float(R["hunt_t"])
	if _quiet < float(R["stall_t"]) and not hunt:
		return
	for st in bats:
		var s := str(st["state"])
		if s == ST_END and str(st.get("mode", "")) == "hold" and (hunt or str(st["end"]) == "engage"):
			_mode(st, "pursue")
		elif hunt and s == ST_WAIT:
			_go(st)


func _triggered(st: Dictionary, attacked: bool) -> bool:
	var tr: Dictionary = st["trigger"]
	match str(tr["kind"]):
		"now":
			return true
		"after":
			return t >= float(tr["v"])
		"attacked":
			return attacked or bool(st["engaged"])
		"engages":
			var o: Dictionary = by_bid.get(int(tr["v"]), {})
			return o.is_empty() or bool(o["ever"]) or str(o["state"]) == "lost"
		"signal":
			return horn
	return true


## The trigger fired: march off along the route (or, with none, take up the end behaviour where it stands).
func _go(st: Dictionary) -> void:
	st["fired_t"] = t
	var tr: Dictionary = st["trigger"]
	if str(tr["kind"]) != "now":
		_log("trigger", st, {"kind": str(tr["kind"])})
		said.emit("%s moves%s" % [st["name"], {"after": " (timer)", "attacked": ": attacked", "engages": ": the hammer falls", "signal": " on your signal"}.get(str(tr["kind"]), "")], UIKit.GOLD)
	if (st["route"] as Array).is_empty():
		st["state"] = ST_END
		_mode(st, "hold")
		return
	st["state"] = ST_MARCH
	_mode(st, "march")


## The end of the route: hold there, engage what is near, pursue anything, or return to the start.
func _arrive(st: Dictionary) -> void:
	st["state"] = ST_END
	match str(st["end"]):
		"engage":
			_mode(st, "engage")
		"pursue":
			_mode(st, "pursue")
		"return":
			_mode(st, "return")
		_:
			_mode(st, "hold")
	_log("arrive", st, {"end": str(st["end"])})


# ------------------------------------------------------------------ commands (section 11.3, 17.3)
func cmd_def(id: String) -> Dictionary:
	for c in T["commander"]["commands"]:
		if str(c["id"]) == id:
			return c
	return {}


## Can command id be used now (charges left, the shared gap over, and something to use it on)?
func can(id: String) -> bool:
	if int(charges.get(id, 0)) <= 0 or gap > 0.0 or not sim or sim.general_dead:
		return false
	match id:
		"reorder":
			return bats.any(func(s): return str(s["state"]) != "lost" and not bool(s["reserve"]))
		"reserves":
			return bats.any(func(s): return str(s["state"]) == ST_RESERVE)
	return true


func _spend(id: String) -> void:
	charges[id] = int(charges.get(id, 0)) - 1
	gap = float(T["commander"]["gap"]) * gap_k
	_log("command", {}, {"cmd": id})


## Re-order: battalion bid marches on a new route (sim px points, up to max_waypoints), then its end behaviour.
func reorder(bid: int, pts: Array, end := "") -> bool:
	var st: Dictionary = by_bid.get(bid, {})
	if st.is_empty() or str(st["state"]) in ["lost", ST_RESERVE] or not can("reorder") or pts.is_empty():
		return false
	_spend("reorder")
	st["route"] = pts.slice(0, int(run.bat_cfg()["max_waypoints"]))
	if end != "":
		st["end"] = end
	st["state"] = ST_MARCH
	_mode(st, "march")
	said.emit("%s: new orders" % st["name"], UIKit.GOLD)
	return true


## Call Reserves: every reserve battalion marches in on the route (sim px points; empty: straight up to the king).
func call_reserves(pts: Array) -> bool:
	if not can("reserves"):
		return false
	_spend("reserves")
	var n := 0
	for st in bats:
		if str(st["state"]) != ST_RESERVE:
			continue
		var r: Array = pts.duplicate() if not pts.is_empty() else [sim.pos[0] + Vector2(0, -40)]
		st["route"] = r.slice(0, int(run.bat_cfg()["max_waypoints"]))
		st["end"] = "engage"
		st["state"] = ST_MARCH
		st["start"] = r[-1]
		_mode(st, "march")
		_log("reserve", st, {})
		n += 1
	said.emit("Reserves called: %d battalion%s march in" % [n, "" if n == 1 else "s"], UIKit.GOLD)
	return true


## Hold the Line (section 11.3): battalions within `plots` plots of the king stop and brace for t seconds: blows from
## their front are cut by dr, and a charge into that front breaks on it (no breaking in). They do not move meanwhile.
func hold_line() -> bool:
	if not can("hold"):
		return false
	var D := cmd_def("hold")
	var r := float(D["plots"]) * maxf(F.map.colw, F.map.rowh) + 30.0
	_spend("hold")
	var n := 0
	for st in bats:
		if str(st["state"]) in ["lost", ST_RESERVE]:
			continue
		if anchor(st).distance_to(sim.pos[0]) > r:
			continue
		if str(st["state"]) != ST_BRACE:
			st["prev"] = st["state"]
			st["prev_mode"] = str(st.get("mode", "hold"))
			st["wps_left"] = _left(st)
		st["state"] = ST_BRACE
		st["brace_t"] = float(D["t"])
		_mode(st, "hold")
		var fr := facing(st)
		for i in st["ids"]:
			if sim.alive[i] == 1:
				sim.brace[i] = [float(D["t"]), float(D["dr"]), fr, float(D.get("front_dot", 0.35)), float(D.get("charge_k", 0.3)), float(D.get("stun", 1.5))]
		_log("hold", st, {"pos": anchor(st)})
		n += 1
	said.emit("Hold the line! %d battalion%s brace" % [n, "" if n == 1 else "s"], UIKit.GOLD)
	return true


## Rally to the Standard (section 11.3): battalions in the king's aura close their ranks (the living take the front
## slots, the gaps close) and the stunned stand up. It doesn't heal, and a box in contact on 3 arcs or more (Encircled)
## can't hear it.
func rally() -> bool:
	if not can("rally"):
		return false
	_spend("rally")
	var enc := int(cmd_def("rally").get("encircled", 3))
	var n := 0
	var cut := 0
	for st in bats:
		if str(st["state"]) in ["lost", ST_RESERVE]:
			continue
		if anchor(st).distance_to(sim.pos[0]) > sim.aura_r + 40.0:
			continue
		if (st.get("arcs", {}) as Dictionary).size() >= enc:
			cut += 1  # encircled: no room to re-form
			continue
		close_ranks(st)
		_log("rally", st, {"pos": anchor(st)})
		n += 1
	said.emit("Rally to the standard! %d battalion%s close ranks%s" % [n, "" if n == 1 else "s",
		(" (%d encircled)" % cut) if cut > 0 else ""], UIKit.GOLD)
	return true


## The living soldiers take the slots nearest the front, in the same rows, so the block narrows instead of gapping.
func close_ranks(st: Dictionary) -> void:
	for ci in st["cis"]:
		_close(sim.comps[int(ci)])


func _close(C: Dictionary) -> void:
	var live: Array = (C["ids"] as Array).filter(func(i): return sim.alive[i] == 1)
	if live.is_empty():
		return
	var offs: Dictionary = C["offs"]
	var slots: Array = []
	for i in C["ids"]:
		slots.append(offs[i])
	# the front-most slots (smallest y: toward the enemy), centre first
	slots.sort_custom(func(p, q): return p.y < q.y - 0.5 or (absf(p.y - q.y) <= 0.5 and absf(p.x) < absf(q.x)))
	live.sort_custom(func(i, j): return (offs[i] as Vector2).y < (offs[j] as Vector2).y)
	for k in live.size():
		var i: int = live[k]
		offs[i] = slots[k]
		sim.stun[i] = 0.0


## The horn: every battalion set to move On signal goes.
func sound_horn() -> bool:
	if horn or not bats.any(func(s): return str(s["state"]) == ST_WAIT and str(s["trigger"]["kind"]) == "signal"):
		return false
	horn = true
	_log("horn", {}, {})
	said.emit("The horn sounds!", UIKit.GOLD)
	return true


## For the HUD and the tactical map: one entry per battalion {bid, name, pos, n, n0, state, route, trigger}.
func view() -> Array:
	var out: Array = []
	for st in bats:
		var C := company(st)
		var bo: Vector2 = st["off"][int(st["ci"])]
		var n := 0
		for i in st["ids"]:
			if sim.alive[i] == 1:
				n += 1
		out.append({"bid": st["bid"], "name": st["name"], "pos": anchor(st), "n": n, "n0": st["n0"], "state": st["state"],
			"route": (C["wps"] as Array).map(func(p): return (p as Vector2) - bo) if str(st["state"]) == ST_MARCH else [], "trigger": st["trigger"], "reserve": st["reserve"],
			"engaged": st["engaged"]})
	return out


func bat_at(p: Vector2, r := 40.0) -> int:
	var best := -1
	var bd := r * r
	for st in bats:
		if str(st["state"]) == "lost":
			continue
		var d := anchor(st).distance_squared_to(p)
		if d < bd:
			bd = d
			best = int(st["bid"])
	return best


# ------------------------------------------------------------------ the tactical log (section 12)
func _log(kind: String, st: Dictionary, data: Dictionary) -> void:
	var e := {"t": snappedf(t, 0.1), "kind": kind, "bid": int(st.get("bid", -1)), "name": str(st.get("name", ""))}
	e.merge(data)
	events.append(e)


func _snapshot() -> void:
	var L: Array = []
	for st in bats:
		var a: Vector2 = anchor(st)
		L.append([int(st["bid"]), snappedf(a.x, 1.0), snappedf(a.y, 1.0), int(st.get("live", st["n0"])), bool(st.get("engaged", false))])
	snaps.append([snappedf(t, 0.1), L, snappedf(sim.pos[0].x, 1.0), snappedf(sim.pos[0].y, 1.0)])
