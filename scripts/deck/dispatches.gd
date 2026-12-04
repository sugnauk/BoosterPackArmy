class_name Dispatches
extends RefCounted
## News from the field: reads the battle (the sim's events and state) into short dispatches a messenger shouts ("Left
## flank is breaking!", "Cavalry on our rear!", "Their captain is down!"). DeckField shows one at a time as a banner
## with a voiced bark; tapping it swings the camera there for a moment. Everything detected is kept in `log` (time,
## kind, text, where), so a wave's debrief can retell the battle from the same reading.
##
## Detection, all from the simulation:
## - a battalion breaking: one of your companies lost a quarter of its men (3 at least) within BREAK_WIN seconds; which
##   flank by where it stands across your army's front;
## - the rear: three or more of your men struck from behind (the sim's "flanked" events) within 3 s; cavalry when the
##   nearest enemy there rides;
## - reserves: on one side of the fight their engaged men outnumber yours 1.7 to 1 (8 at least);
## - archers overrun: three or more of your shooters hurt with an enemy at arm's length;
## - a boss walking on (one not there at the start), a boss slain, an enemy captain (elite) down;
## - fire and friendly fire (sim_physics.gd): three or more of your men set alight, or hurt by your own side's blasts,
##   within 3 s; five or more of theirs set alight.
## Rate limits: one banner at a time, GAP seconds apart (a much more urgent one may cut in after a second), the same
## kind at most every COOL seconds; a dispatch not shown within STALE seconds is dropped.

## kind -> [text, priority (higher first), voice bark]
const KINDS := {
	"boss_in": ["The boss has entered the field!", 6, "bark_alarm"],
	"boss_down": ["Their champion has fallen!", 7, "bark_cheer"],
	"rear_cav": ["Cavalry on our rear!", 5, "bark_alarm"],
	"rear": ["They are on our rear!", 5, "bark_alarm"],
	"break_l": ["Left flank is breaking!", 4, "bark_alarm"],
	"break_r": ["Right flank is breaking!", 4, "bark_alarm"],
	"break_c": ["Our centre is breaking!", 4, "bark_alarm"],
	"archers": ["Our archers are overrun!", 3, "bark_call"],
	"reserves_l": ["Reserves needed on the left!", 3, "bark_call"],
	"reserves_r": ["Reserves needed on the right!", 3, "bark_call"],
	"captain": ["Their captain is down!", 2, "bark_cheer"],
	"ff": ["Friendly fire! We're hitting our own!", 4, "bark_alarm"],
	"fire": ["Our men are burning!", 4, "bark_alarm"],
	"fire_them": ["Their line is ablaze!", 2, "bark_cheer"],
}
const GAP := 3.5
const COOL := 14.0
const STALE := 4.0
const SCAN := 0.5
const BREAK_WIN := 4.0

var sim: BattleSim
var log: Array = []  # every dispatch shown: {t, kind, text, pos, prio}
var heard: Array = []  # every dispatch detected (shown or not), same form
var _queue: Array = []
var _last_t := -99.0
var _last_prio := 0
var _kind_t := {}
var _hist := {}  # company -> [[t, alive], ...] (the last BREAK_WIN seconds)
var _start := {}  # company -> men at the start
var _rear: Array = []  # [t, pos] of your men struck from behind
var _burn: Array = [[], []]  # per side: [t, pos] of men set alight
var _ff: Array = []  # [t, pos] of your men hurt by your own side's blasts
var _bosses := {}
var _scan_t := -1.0
var _first := true


func _init(s: BattleSim) -> void:
	sim = s


## One step's events (before the field clears them).
func feed(events: Array, t: float) -> void:
	for ev in events:
		match str(ev.get("k", "")):
			"flanked":
				if int(ev.get("team", 1)) == 0:
					_rear.append([t, ev["pos"]])
			"ignite":
				var side := clampi(int(ev.get("team", 1)), 0, 1)
				_burn[side] = _recent(_burn[side], t, ev["pos"])
				if (_burn[side] as Array).size() >= (3 if side == 0 else 5):
					post("fire" if side == 0 else "fire_them", ev["pos"], t)
			"ff":
				if int(ev.get("team", 1)) == 0:
					_ff = _recent(_ff, t, ev["pos"])
					if _ff.size() >= 3:
						post("ff", ev["pos"], t)
			"kill":
				if bool(ev.get("boss", false)):
					post("boss_down", ev["pos"], t)
				elif bool(ev.get("elite", false)):
					post("captain", ev["pos"], t)


## The last 3 s of a list of [t, pos], with this one added.
func _recent(L: Array, t: float, p: Vector2) -> Array:
	var out := L.filter(func(e): return t - float(e[0]) < 3.0)
	out.append([t, p])
	return out


## Look over the field (every SCAN seconds of battle time).
func scan(t: float) -> void:
	if t - _scan_t < SCAN:
		return
	_scan_t = t
	var n := sim.n
	# your army's front: its middle and width across
	var x0 := INF
	var x1 := -INF
	var cx := 0.0
	var m := 0
	for i in range(1, n):
		if sim.alive[i] == 1 and sim.team[i] == 0:
			var x := sim.pos[i].x
			x0 = minf(x0, x)
			x1 = maxf(x1, x)
			cx += x
			m += 1
	if m == 0:
		return
	cx /= m
	var half := maxf(40.0, (x1 - x0) * 0.5)
	# bosses: one that walks on mid-fight
	for b in sim.boss_info.keys():
		if not _bosses.has(b) and int(b) < n and sim.alive[int(b)] == 1:
			_bosses[b] = true
			if not _first:
				post("boss_in", sim.pos[int(b)], t)
	# battalions breaking
	for ci in sim.comps.size():
		var C: Dictionary = sim.comps[ci]
		if int(C["team"]) != 0:
			continue
		var alive := 0
		var cc := Vector2.ZERO
		for i in C["ids"]:
			if sim.alive[i] == 1:
				alive += 1
				cc += sim.pos[i]
		if not _start.has(ci):
			_start[ci] = (C["ids"] as Array).size()
		var H: Array = _hist.get(ci, [])
		H.append([t, alive])
		while H.size() > 1 and t - float(H[0][0]) > BREAK_WIN:
			H.pop_front()
		_hist[ci] = H
		var lost := int(H[0][1]) - alive
		if alive > 0 and t - float(H[0][0]) >= BREAK_WIN - SCAN - 0.01 and lost >= maxi(3, int(ceil(float(_start[ci]) * 0.25))):
			var p := cc / alive
			post(_side("break_", p.x, cx, half), p, t)
	# the rear
	while not _rear.is_empty() and t - float(_rear[0][0]) > 3.0:
		_rear.pop_front()
	if _rear.size() >= 3:
		var p: Vector2 = _rear[_rear.size() - 1][1]
		var j := sim.nearest(p, 80.0, 1)
		var cav := j >= 0 and (sim.role[j] == BattleSim.R_CAV or (sim.flags[j] & BattleSim.F_MOUNTED) != 0)
		post("rear_cav" if cav else "rear", p, t)
		_rear.clear()
	# reserves and archers: who is fighting where
	var fl := [0, 0]
	var ff := [0, 0]
	var pl := [Vector2.ZERO, Vector2.ZERO]
	var shot := 0
	var shot_p := Vector2.ZERO
	for i in range(1, n):
		if sim.alive[i] == 0 or (sim.atk[i] <= 0.0 and sim.hurt[i] <= 0.0):
			continue
		var dx := sim.pos[i].x - cx
		if absf(dx) < half * 0.25:
			continue
		var s := 0 if dx < 0.0 else 1
		if sim.team[i] == 1:
			fl[s] += 1
			pl[s] += sim.pos[i]
		else:
			ff[s] += 1
			if sim.role[i] == BattleSim.R_RANGED and sim.hurt[i] > 0.0 and sim.nearest(sim.pos[i], 34.0, 1) >= 0:
				shot += 1
				shot_p = sim.pos[i]
	for s in 2:
		if fl[s] >= 8 and float(fl[s]) > float(ff[s]) * 1.7:
			post("reserves_l" if s == 0 else "reserves_r", pl[s] / fl[s], t)
	if shot >= 3:
		post("archers", shot_p, t)
	_first = false


static func _side(pre: String, x: float, cx: float, half: float) -> String:
	if x < cx - half * 0.3:
		return pre + "l"
	if x > cx + half * 0.3:
		return pre + "r"
	return pre + "c"


## Report something seen (the kind's cooldown permitting).
func post(kind: String, pos: Vector2, t: float) -> void:
	if not KINDS.has(kind) or t - float(_kind_t.get(kind, -999.0)) < COOL:
		return
	_kind_t[kind] = t
	var K: Array = KINDS[kind]
	var D := {"t": t, "kind": kind, "text": K[0], "prio": int(K[1]), "voice": K[2], "pos": pos}
	heard.append(D)
	_queue.append(D)


## The dispatch to show now, or {}: the most urgent waiting one, GAP after the last (a far more urgent one may cut in
## a second after it).
func next(t: float) -> Dictionary:
	var k := 0
	while k < _queue.size():
		if t - float(_queue[k]["t"]) > STALE:
			_queue.remove_at(k)
		else:
			k += 1
	if _queue.is_empty():
		return {}
	var best := 0
	for q in range(1, _queue.size()):
		if int(_queue[q]["prio"]) > int(_queue[best]["prio"]):
			best = q
	var D: Dictionary = _queue[best]
	var gap := t - _last_t
	if gap < GAP and not (gap >= 1.0 and int(D["prio"]) >= _last_prio + 2):
		return {}
	_queue.remove_at(best)
	_last_t = t
	_last_prio = int(D["prio"])
	log.append(D)
	return D
