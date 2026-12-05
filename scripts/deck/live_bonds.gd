class_name LiveBonds
extends RefCounted
## [slice B, C] Live positional bonds between your battalions (issue #48), at the battalion controller's rate (10 Hz):
## one pass over the boxes (a handful) and the contacts the controller already found, never soldier against soldier.
##   support:  a box with a living Support card lifts every other box within SUP_ON of it (+12% ATK). It turns off past
##             SUP_OFF (hysteresis) or when the support card's men are all dead, and back on when they come in range.
##   screen:   a box of shooters (and supports) with a melee box in front of it, between it and the nearest enemy,
##             within SCR_ON: it takes 25% less damage. Off past SCR_OFF or once the screen falls.
##   brace:    a box that has stood still for BRACE_T (holding, or halted at the line) braces: 25% less from its front.
##             Moving for MOVE_T breaks it.
##   flank:    two boxes in contact with the same enemy company from directions FLANK_DOT apart: +20% ATK for both,
##             on after FLANK_ON, off FLANK_OFF after the pincer opens.
## The bonds are not the planning tally's: the cards' own synergies (adjacency, rows, sets) stay as they are, inside
## each box, and travel with it. These are only between boxes, and only while their positions hold.
## Each bond writes its soldiers' BattleSim.pos_fx: [ATK x, damage cut, frontal cut, front]. view() and why() feed the
## indicators (SliceHud), secs the benchmark.

const SUP_ON := 150.0
const SUP_OFF := 185.0
const SUP_ATK := 1.12
const SCR_ON := 150.0
const SCR_OFF := 185.0
const SCR_DR := 0.25
const SCR_DOT := 0.45
const BRACE_T := 1.5
const MOVE_T := 0.5
const STILL_V := 8.0    # sim px a second: slower than this is standing still
const BRACE_DR := 0.25
const FLANK_ATK := 1.2
const FLANK_DOT := 0.3  # cos of the angle between the two approaches (about 73 degrees)
const FLANK_ON := 0.3
const FLANK_OFF := 1.5

var ctl: BattalionCtl
var sim: BattleSim
var S := {}      # bid -> the box's bond state (see setup)
var secs := {"support": 0.0, "screen": 0.0, "brace": 0.0, "flank": 0.0}  # box-seconds each bond was on
var flips := 0   # how often a bond turned on or off
var changes: Array = []  # {t, bid, bond, on}


func setup(c: BattalionCtl) -> LiveBonds:
	ctl = c
	sim = c.sim
	for st in ctl.bats:
		var bid := int(st["bid"])
		var sup_ids: Array = []
		var cats := {}
		var sids: Array = st["sids"]
		var cis: Array = st["cis"]
		for k in cis.size():
			var cat := DeckCards.cat(ctl.run.db, ctl.run.stack(int(sids[k]))["card"])
			var ids: Array = sim.comps[int(cis[k])]["ids"]
			for i in ids:
				cats[i] = cat
			if cat == "support":
				sup_ids.append_array(ids)
		S[bid] = {"cats": cats, "sup_ids": sup_ids, "support": -1, "screen": -1, "brace": false, "flank": -1,
			"still": 0.0, "moving": 0.0, "fl_on": {}, "fl_off": 0.0, "last": ctl.anchor(st), "fx": [1.0, 0.0, 0.0, Vector2.UP],
			"dist": {}}
	return self


func _live(ids: Array) -> int:
	var n := 0
	for i in ids:
		if sim.alive[i] == 1:
			n += 1
	return n


## The box's make-up now: {n, melee, ranged} living soldiers.
func _mix(st: Dictionary) -> Dictionary:
	var cats: Dictionary = S[int(st["bid"])]["cats"]
	var n := 0
	var r := 0
	for i in st["ids"]:
		if sim.alive[i] == 1:
			n += 1
			if str(cats.get(i, "")) in ["ranged", "support", "economy"]:
				r += 1
	return {"n": n, "ranged": r, "melee": n - r}


func _bond(bid: int, bond: String, v: Variant) -> void:
	var B: Dictionary = S[bid]
	if B[bond] == v:
		return
	var was_on := _is_on(B[bond])
	var now := _is_on(v)
	B[bond] = v
	if was_on != now:
		flips += 1
		changes.append({"t": snappedf(ctl.t, 0.1), "bid": bid, "bond": bond, "on": now})


static func _is_on(v: Variant) -> bool:
	return bool(v) if v is bool else int(v) >= 0


func tick(el: float) -> void:
	var live := {}
	var mix := {}
	var pos := {}
	for st in ctl.bats:
		var bid := int(st["bid"])
		var s := str(st["state"])
		if s == "lost" or s == BattalionCtl.ST_RESERVE:
			continue
		var m := _mix(st)
		if int(m["n"]) == 0:
			continue
		live[bid] = st
		mix[bid] = m
		pos[bid] = ctl.anchor(st)
	for bid in S:
		if not live.has(bid):
			for bond in ["support", "screen", "flank"]:
				_bond(bid, bond, -1)
			_bond(bid, "brace", false)
			_apply(bid, null)
	# support: the nearest living source in range (hysteresis: a bond keeps until SUP_OFF)
	for bid in live:
		var B: Dictionary = S[bid]
		var cur := int(B["support"])
		var keep := cur >= 0 and live.has(cur) and _live(S[cur]["sup_ids"]) > 0 and (pos[bid] as Vector2).distance_to(pos[cur]) <= SUP_OFF
		if keep:
			continue
		var best := -1
		var bd := SUP_ON
		for o in live:
			if o == bid or _live(S[o]["sup_ids"]) == 0:
				continue
			var d := (pos[bid] as Vector2).distance_to(pos[o])
			if d <= bd:
				bd = d
				best = o
		_bond(bid, "support", best)
	# screen: shooters with a melee box between them and the nearest enemy
	for bid in live:
		var m: Dictionary = mix[bid]
		if int(m["ranged"]) * 2 < int(m["n"]):
			_bond(bid, "screen", -1)
			continue
		var a: Vector2 = pos[bid]
		var j := sim.nearest(a, 900.0, 1)
		if j < 0:
			_bond(bid, "screen", -1)
			continue
		var to_e := (sim.pos[j] - a).normalized()
		var de := a.distance_to(sim.pos[j])
		var cur := int(S[bid]["screen"])
		var best := -1
		var bd := INF
		for o in live:
			if o == bid or int(mix[o]["melee"]) * 2 < int(mix[o]["n"]):
				continue
			var v: Vector2 = (pos[o] as Vector2) - a
			var d := v.length()
			var lim := SCR_OFF if o == cur else SCR_ON
			if d <= lim and d < de and v.normalized().dot(to_e) >= SCR_DOT and d < bd:
				bd = d
				best = o
		_bond(bid, "screen", best)
	# brace: standing still for BRACE_T; moving for MOVE_T breaks it
	for bid in live:
		var B: Dictionary = S[bid]
		var st: Dictionary = live[bid]
		var a: Vector2 = pos[bid]
		var v := a.distance_to(B["last"]) / maxf(0.001, el)
		B["last"] = a
		var marching := str(st["state"]) == BattalionCtl.ST_MARCH
		if v < STILL_V and not marching:
			B["still"] = float(B["still"]) + el
			B["moving"] = 0.0
		else:
			B["moving"] = float(B["moving"]) + el
			B["still"] = 0.0
		if not bool(B["brace"]) and float(B["still"]) >= BRACE_T:
			_bond(bid, "brace", true)
			B["face"] = ctl.facing(st)
		elif bool(B["brace"]) and float(B["moving"]) >= MOVE_T:
			_bond(bid, "brace", false)
	# flank: pairs of boxes on the same enemy company from different sides
	var on_comp := {}
	for c in ctl.contacts:
		var bid := int(c["bid"])
		if not live.has(bid):
			continue
		var ci := int(c["ci"])
		if not on_comp.has(ci):
			on_comp[ci] = []
		if not (on_comp[ci] as Array).has(bid):
			(on_comp[ci] as Array).append(bid)
	var pinch := {}
	for ci in on_comp:
		var L: Array = on_comp[ci]
		if L.size() < 2:
			continue
		var e: Vector3 = ctl.efp[ci]
		var ec := Vector2(e.x, e.y)
		for x in L.size():
			for y in range(x + 1, L.size()):
				var da := ((pos[L[x]] as Vector2) - ec).normalized()
				var db := ((pos[L[y]] as Vector2) - ec).normalized()
				if da.dot(db) <= FLANK_DOT:
					pinch[L[x]] = L[y]
					pinch[L[y]] = L[x]
	for bid in live:
		var B: Dictionary = S[bid]
		if pinch.has(bid):
			B["fl_off"] = 0.0
			B["fl_t"] = float(B.get("fl_t", 0.0)) + el
			if float(B["fl_t"]) >= FLANK_ON:
				_bond(bid, "flank", int(pinch[bid]))
		else:
			B["fl_t"] = 0.0
			if int(B["flank"]) >= 0:
				B["fl_off"] = float(B["fl_off"]) + el
				if float(B["fl_off"]) >= FLANK_OFF:
					_bond(bid, "flank", -1)
	for bid in live:
		_apply(bid, live[bid])
		var B: Dictionary = S[bid]
		secs["support"] += el if int(B["support"]) >= 0 else 0.0
		secs["screen"] += el if int(B["screen"]) >= 0 else 0.0
		secs["brace"] += el if bool(B["brace"]) else 0.0
		secs["flank"] += el if int(B["flank"]) >= 0 else 0.0


## Write box bid's bonds into its soldiers' pos_fx (only when they changed).
func _apply(bid: int, st: Variant) -> void:
	var B: Dictionary = S[bid]
	var atk := (SUP_ATK if int(B["support"]) >= 0 else 1.0) * (FLANK_ATK if int(B["flank"]) >= 0 else 1.0)
	var dr := SCR_DR if int(B["screen"]) >= 0 else 0.0
	var fdr := BRACE_DR if bool(B["brace"]) else 0.0
	var face: Vector2 = B.get("face", Vector2.UP)
	var fx := [atk, dr, fdr, face]
	if fx == B["fx"]:
		return
	B["fx"] = fx
	var ids: Array = ctl.by_bid[bid]["ids"]
	var neutral := atk == 1.0 and dr == 0.0 and fdr == 0.0
	for i in ids:
		if neutral:
			sim.pos_fx.erase(i)
		elif sim.alive[i] == 1:
			sim.pos_fx[i] = fx


## Is bond `bond` on for box bid?
func on(bid: int, bond: String) -> bool:
	if not S.has(bid):
		return false
	return _is_on(S[bid][bond])


## Why box bid has what it has: one line per bond that is on (the inspector, the HUD's list).
func why(bid: int) -> Array:
	var out: Array = []
	if not S.has(bid):
		return out
	var B: Dictionary = S[bid]
	var a := ctl.anchor(ctl.by_bid[bid])
	if int(B["support"]) >= 0:
		var o: Dictionary = ctl.by_bid[int(B["support"])]
		out.append("Supported by %s: +%d%% ATK (%d px apart, lost past %d)" % [o["name"], roundi((SUP_ATK - 1.0) * 100.0), roundi(a.distance_to(ctl.anchor(o))), roundi(SUP_OFF)])
	if int(B["screen"]) >= 0:
		var o: Dictionary = ctl.by_bid[int(B["screen"])]
		out.append("Screened by %s: -%d%% damage taken" % [o["name"], roundi(SCR_DR * 100.0)])
	if bool(B["brace"]):
		out.append("Braced (standing): -%d%% from the front" % roundi(BRACE_DR * 100.0))
	if int(B["flank"]) >= 0:
		out.append("Pincer with %s: +%d%% ATK" % [ctl.by_bid[int(B["flank"])]["name"], roundi((FLANK_ATK - 1.0) * 100.0)])
	return out


## For the indicators: one entry per living box {bid, pos, support (source pos or null), screen, brace, flank, face}.
func view() -> Array:
	var out: Array = []
	for st in ctl.bats:
		var bid := int(st["bid"])
		if str(st["state"]) == "lost" or not S.has(bid):
			continue
		var B: Dictionary = S[bid]
		var e := {"bid": bid, "name": str(st["name"]), "pos": ctl.anchor(st), "brace": bool(B["brace"]), "face": B.get("face", Vector2.UP)}
		for bond in ["support", "screen", "flank"]:
			var o := int(B[bond])
			e[bond] = ctl.anchor(ctl.by_bid[o]) if o >= 0 and ctl.by_bid.has(o) else null
		out.append(e)
	return out
