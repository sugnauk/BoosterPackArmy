class_name DeckField
extends Node2D
## The deckbuilder's battlefield on the survival engine: a stand-off. Between waves your formation stands on its plots
## facing the enemy line across no-man's-land (all of it in plain view: no fog of war). When the wave starts the grid
## fades away and both armies go all out: companies advance, archers skirmish, fast units on the ends of a line ride
## round the flank and hit from the side or rear (sim.gd line mode). You play the KING and command your retinue. The
## wave is won when the enemy army is destroyed; the run is lost if the king falls or your whole army is wiped out.

signal finished(out: Dictionary)
signal menu_requested

const FLAT := 1.0  # the ground is drawn top-down, into a texture laid on the 3D ground (see _ready)
const U := WorldScale.U  # sim px per 3D world unit (one source: WorldScale)
const WATER_SPEED := 0.6  # [ground] wading (battlefields.json effects.water)
var db: DataDB
var run: DeckRun
var B: Dictionary
var map: DeckMap
var map_key := ""
var map_key_fit := ""
var _army_key := ""  # which plots hold companies, for refitting the planning camera when the army changes
var sim: BattleSim
var gen: GeneralCtl
var render: UnitRender3D
var fx: FxLayer
var ter: Terrain3D            # the faceted low-poly ground (heights, biome)
var biome := "meadow"         # the look of this stage's field (Terrain3D.BIOMES)
var era := "ancient"          # the dressing: ancient, gunpowder, modern, future (Terrain3D.era_for)
var bera := ""                # [era props] the era whose prop set dresses this field (BattleEra.of; "" = plain)
var searchlights: Array = []  # [era props] night searchlight beams (Node3D pivots), shown at dusk and night
var battlefield := {}         # the stage's scenario (Terrain3D.battlefield): ridge, ford, pass, fortress, beach...
var feat: FieldFeatures       # [open field] woods, hills, hedges, crop fields, a road, prop zones (field_features.gd)
var feat_ground: Array = []   # [open field] the sim's per-tile [speed, damage-taken] factors for this map
var board3d: Node3D           # the placement board's plots, as 3D tiles (sinks away when the fight starts)
var _pend := {}               # props waiting to be built: kind -> [[Transform3D, custom]]
var plan_layer: Node2D
var plots_layer: Node2D
var _drag := false
var _touches := {}
var _pinch0 := 0.0
var top_layer: Node2D
var cam: BattleCamera
var canvas_mod: CanvasModulate
var atmos: Atmosphere
var light: OmniLight3D
var draw_hook: Callable  # the planning overlay (DeckScreen): func(layer: Node2D) -> void
var state := "plan"  # plan, intro, battle, done
var squads := {}  # sim squad index -> {sid, count, troops, per, name}
var first_kill_t := -1.0  # battle time of the first death (how long the armies took to close)
var groups: Array = []  # enemy spawn plan, sorted by time: {t, lane, card, n}
var enemy_per := 1.0
var enemy_bonus := 1.0  # the enemy supports' tally: x ATK and HP for the whole wave
var resolved := {}      # DeckRun.resolve() for this battle
var enemy_soldiers := 0
var spawned := 0
var t := 0.0
var leaked := 0.0
var boss := -1
var boss_due := -1.0
var boss_spawned := false
var siege_t := 0.0
var boss_name := ""
var wave_info: Dictionary = {}
var intro_t := 0.0
const INTRO_T := 3.2  # (the opening tour sets its own length: _build_tour)
var _intro_skip := false  # the player pressed something during the opening move: it plays out faster
var _intro_from: Array = []  # the planning camera when the wave starts: [target, dist, pitch, yaw]
## The opening tour (any input hurries it, never cuts it): a wide shot of the enemy army, the boss (if there is one)
## made terrible (a low push-in, the roar, the shake, a red edge, his card), quick cuts past each enemy troop type with
## its name, a pan along their front, then down behind the king; the horn, and both lines charge (BattleSim.rush_t)
## until they meet (a hit-stop and dust). Each shot: [seconds, start pose (null: from where the last one ended), end
## pose, cut in, name shown, what it starts, what it looks at]; a pose: [target, dist, pitch, yaw, fov]. What a shot
## looks at ("host", "comp", "front", "boss", "home", "drama") is aimed afresh from where the men stand as the
## shot begins (_tour_aim), so every shot frames its subject.
var _tour: Array = []
var _tour_len := 0.0
## The opening move's length in the battle's own time (the ticks it runs: the quick battle runs exactly as many). The
## tour plays slower than that, calm and unhurried (_tour_len, real seconds), so the ticks are spread over it: the
## battle's outcome doesn't depend on how long the camera lingers.
var _tour_sim := 0.0
var _tour_i := -1
var _tour_lbl: Label
var _boss_intro: Array = []  # the boss's entrance, held for his shot: [army, army id, sprite, name]
var _dread := 0.0  # the boss shot's red edge (fades)
var _charge_watch := false  # the lines are charging: the first blow is the clash
const RUSH_T := 3.0


func _build_tour() -> void:
	_tour.clear()
	_tour_i = -1
	var HB := _host_box()
	var lo: Vector2 = HB[0]
	var hi: Vector2 = HB[1]
	var cen: Vector2 = HB[2]
	var nf: int = HB[3]
	var kp0 := king_pos()
	_head = Vector2(0, -1)
	zoom_mul = zoom_goal
	var home := [_g3(kp0, 0.75), BATTLE_DIST, BATTLE_PITCH, 0.0, 36.0]
	if zoom_goal < 0.5:
		home = _shoulder_pose(kp0, _head)
	# (the battle's own time for the opening move: as it always was, whatever the camera does; see _tour_sim)
	_tour_sim = 2.0
	if nf == 0:
		_tour.append([3.0, null, home, false, "", "", ["home"]])
	else:
		var c3 := _g3(cen, 0.7)
		_tour_sim = 1.5 + 1.5 + 1.6
		# the enemy host, wide and high, drifting slowly
		# the enemy host: low, almost at their eye line, the camera pushing slowly in on the crowd
		_tour.append([3.2, [c3, 27.0 * CAM_K, 0.13, -0.05, 38.0], [c3, 21.0 * CAM_K, 0.1, 0.04, 33.0], true, "", "", ["host"]])
		# the enemy holds the high ground: from just behind your lines, looking up the slope at them
		var D := _drama_pose()
		if not D.is_empty():
			_tour_sim += 1.3
			_tour.append([2.4, D, [D[0], float(D[1]) * 0.96, D[2], D[3], float(D[4]) - 1.5], true, "", "", ["drama", archetype()]])
		# the boss: low, close, pushing in slowly
		if boss >= 0 and sim.alive[boss] == 1:
			_tour_sim += 1.9
			var b3 := _g3(sim.pos[boss], 1.0) + Vector3(0, 1.0, 0)
			_tour.append([3.4, [b3, 8.5, 0.08, 0.34, 34.0], [b3, 6.6, 0.05, 0.26, 31.0], true, "", "boss", ["boss"]])
		# each troop type, a held shot with its name (up to three; the battle's time still counts four)
		var seen := {}
		var side := 1.0
		for ci in sim.comps.size():
			var C: Dictionary = sim.comps[ci]
			if int(C["team"]) != 1 or not comp_meta.has(ci) or seen.size() >= 4:
				continue
			var nm := DeckCards.title(db, comp_meta[ci]["card"])
			if nm == "" or seen.has(nm):
				continue
			var cc := Vector2.ZERO
			var k := 0
			for i in C["ids"]:
				if sim.alive[i] == 1:
					cc += sim.pos[i]
					k += 1
			if k == 0:
				continue
			seen[nm] = true
			_tour_sim += 0.62
			if seen.size() > 3:
				continue
			var t3 := _g3(cc / k, 0.8) + Vector3(0, 0.4, 0)
			_tour.append([1.7, [t3, 10.0, 0.22, 0.26 * side, 34.0], [t3, 9.2, 0.21, 0.2 * side, 34.0], true, nm, "", ["comp", ci]])
			side = -side
		# along their front, left to right (a slow dolly)
		var fy := hi.y
		_tour.append([3.0, [_g3(Vector2(lo.x, fy), 0.7), 13.0, 0.2, -0.24, 36.0], [_g3(Vector2(hi.x, fy), 0.7), 13.0, 0.2, 0.22, 36.0], true, "", "", ["front"]])
		_tour.append([2.8, null, home, false, "", "", ["home"]])
	_tour_len = 0.0
	_tour_lift = 0.0
	for S in _tour:
		_tour_len += float(S[0])
	intro_t = _tour_sim


## The enemy host as it stands: [lo, hi, centre, men] (lo and hi the corners of its box; the centre ZERO for none).
func _host_box() -> Array:
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	var cen := Vector2.ZERO
	var nf := 0
	for i in range(1, sim.n):
		if sim.team[i] == 1 and sim.alive[i] == 1 and sim.pos[i].is_finite():
			var p := sim.pos[i]
			lo = Vector2(minf(lo.x, p.x), minf(lo.y, p.y))
			hi = Vector2(maxf(hi.x, p.x), maxf(hi.y, p.y))
			cen += p
			nf += 1
	return [lo, hi, cen / nf if nf > 0 else Vector2.ZERO, nf]


## The enemy host's front rank as it stands (the men within FRONT_BAND of its foremost): [its left end, its right end,
## its middle]; empty for no host. (The enemy faces +y.)
const FRONT_BAND := 36.0


func _host_front() -> Array:
	var fy := -INF
	for i in range(1, sim.n):
		if sim.team[i] == 1 and sim.alive[i] == 1 and sim.pos[i].is_finite() and i != boss:
			fy = maxf(fy, sim.pos[i].y)
	if fy == -INF:
		return []
	var l := Vector2(INF, 0)
	var r := Vector2(-INF, 0)
	var m := Vector2.ZERO
	var n := 0
	for i in range(1, sim.n):
		if sim.team[i] == 1 and sim.alive[i] == 1 and sim.pos[i].is_finite() and i != boss and sim.pos[i].y > fy - FRONT_BAND:
			var p := sim.pos[i]
			if p.x < l.x:
				l = p
			if p.x > r.x:
				r = p
			m += p
			n += 1
	m /= n
	return [Vector2(l.x, m.y), Vector2(r.x, m.y), m]


## Shot k begins: its poses aimed at where its subject stands now (the men as they are, not as they were when the tour
## was planned), keeping the shot's distance, angle and lens. Presentation only: nothing here touches the sim.
func _tour_aim(k: int) -> void:
	var S: Array = _tour[k]
	if S.size() < 7 or sim == null:
		return
	var what: Array = S[6]
	var kind := str(what[0])
	var a := Vector3.INF
	var b := Vector3.INF
	match kind:
		"host":
			var HB := _host_box()
			if int(HB[3]) > 0:
				a = _g3(HB[2], 0.7)
				b = a
		"front":
			var FR := _host_front()
			if not FR.is_empty():
				a = _g3(FR[0], 0.7)
				b = _g3(FR[1], 0.7)
		"drama":
			# up the slope or into the pass at their host (the ford, the walls and the ridge's profile stay as posed)
			var FR := _host_front()
			if not FR.is_empty() and str(what[1]) in ["storm_hill", "pass"]:
				var m: Vector2 = FR[2]
				var t0: Vector3 = (S[1] as Array)[0]
				a = Vector3(m.x / U, t0.y, m.y / U)
				b = a
		"comp":
			var ci := int(what[1])
			if ci < sim.comps.size():
				var cc := Vector2.ZERO
				var n := 0
				for i in sim.comps[ci]["ids"]:
					if sim.alive[i] == 1 and sim.pos[i].is_finite():
						cc += sim.pos[i]
						n += 1
				if n > 0:
					a = _g3(cc / n, 0.8) + Vector3(0, 0.4, 0)
					b = a
		"boss":
			if boss >= 0 and boss < sim.n and sim.alive[boss] == 1:
				a = _g3(sim.pos[boss], 1.0) + Vector3(0, 1.0, 0)
				b = a
		"home":
			var kp := king_pos()
			var H: Array = _shoulder_pose(kp, _head) if zoom_goal < 0.5 else [_g3(kp, 0.75), BATTLE_DIST, BATTLE_PITCH, 0.0, 36.0]
			S[2] = H
			return
	if a.is_finite() and S[1] != null:
		var A: Array = (S[1] as Array).duplicate()
		A[0] = a
		S[1] = A
	if b.is_finite():
		var B2: Array = (S[2] as Array).duplicate()
		B2[0] = b
		S[2] = B2
	if tour_dodge and S[1] != null:
		_tour_dodge(S)


## [tour sightlines] Whether the tour steers its lenses clear of the tall props (off: the poses as planned, for the
## before/after count in tests/tour_sightlines.gd).
var tour_dodge := true
## How much of the middle of the frame (TOUR_FRAME of the half-height and half-width each way) a prop standing between
## the lens and its subject may hide before the shot counts as blocked.
const TOUR_COVER_MAX := 0.04
const TOUR_FRAME := Vector2(0.85, 0.7)
const TOUR_CROWD_MAX := 0.2  # how much of the boss his own men may hide in his shot (a few heads in front: the host)
const TOUR_SPECK := 0.015  # (one prop hiding less than this of it doesn't count)
const TOUR_YAW_MAX := 0.48  # (inside the rig's yaw limit, 28 degrees: the field's far side stays out of shot)
const TOUR_TRIES := 16  # the most moves the dodge weighs for one shot (it runs as the shot cuts in)
const TOUR_PITCH_MAX := 0.62  # (higher, or closer than the steps go, and a shot of the men becomes a shot of the ground)


## [tour sightlines] A shot's poses moved clear of what would stand in its way: when a tall prop (a ruin, a wall, a
## tent, a tree: CamProbe) holds the lens inside it, cuts the line to the subject or hides much of the frame, the shot
## is turned round its subject, raised, or brought in, the least change that clears it (the start, the middle and the
## end of its glide alike: both poses move together, so the shot's own move is kept). Presentation only: the props
## stay where they stand and the sim is never touched.
func _tour_dodge(S: Array) -> void:
	var A: Array = S[1]
	var B: Array = S[2]
	var near := _tour_near(A, B)
	var M := _pose_mix(A, B, 0.5)
	# a close shot: the men around its subject as well. The boss's own shot keeps them out of his way like the props (he
	# strides out ahead of his host); the others only mustn't turn clear of a tent to film the backs of a crowd.
	var men := _tour_men(A, B) if maxf(float(A[1]), float(B[1])) < 16.0 else []
	var crowd: Array = men if str(S[5]) == "boss" else []
	var best_s := _tour_view_cost(A, near, crowd) + _tour_view_cost(M, near, crowd) + _tour_view_cost(B, near, crowd)
	if best_s <= 0.0:
		return
	best_s -= 0.05  # (only a real gain moves it)
	var men0 := 0.0
	if not men.is_empty() and crowd.is_empty():
		men0 = float(_tour_cover(A, men, 0.0)[0]) + float(_tour_cover(M, men, 0.0)[0]) + float(_tour_cover(B, men, 0.0)[0])
	var best: Array = []
	var tries := 0
	for c in _dodge_steps():
		var A2 := _pose_moved(A, c)
		var B2 := _pose_moved(B, c)
		if A2.is_empty() or B2.is_empty():
			continue
		tries += 1
		if tries > TOUR_TRIES:
			break  # (the moves still to come are the biggest: a frame's budget, not a lens worth having)
		var sc := _tour_view_cost(A2, near, crowd)
		if sc + float(c[3]) * 0.05 >= best_s:
			continue  # (already no better: the other two poses can only add to it)
		sc += _tour_view_cost(B2, near, crowd)
		if sc + float(c[3]) * 0.05 >= best_s:
			continue
		var M2 := _pose_mix(A2, B2, 0.5)
		sc += _tour_view_cost(M2, near, crowd)
		if sc + float(c[3]) * 0.05 >= best_s and sc > 0.0:
			continue
		if not men.is_empty() and crowd.is_empty() and float(_tour_cover(A2, men, 0.0)[0]) + float(_tour_cover(M2, men, 0.0)[0]) \
				+ float(_tour_cover(B2, men, 0.0)[0]) > men0 + TOUR_COVER_MAX * 1.5:
			continue  # (more of the men in the way than before)
		if sc <= 0.0:
			best = [A2, B2]
			break
		sc += float(c[3]) * 0.05
		if sc < best_s:
			best_s = sc
			best = [A2, B2]
	if not best.is_empty():
		S[1] = best[0]
		S[2] = best[1]


## The moves the dodge tries, least first: [yaw turn, pitch raise, distance factor, how big a change it is].
static var _steps: Array = []


static func _dodge_steps() -> Array:
	if not _steps.is_empty():
		return _steps
	for dy in [0.0, 0.15, -0.15, 0.3, -0.3, 0.5, -0.5, 0.7, -0.7]:
		for dp in [0.0, 0.12, 0.24, 0.38, 0.52]:
			for dk in [1.0, 0.8, 0.64]:
				if dy == 0.0 and dp == 0.0 and dk == 1.0:
					continue
				_steps.append([dy, dp, dk, absf(dy) * 1.0 + dp * 1.3 + (1.0 - dk) * 1.4])
	_steps.sort_custom(func(a, b): return float(a[3]) < float(b[3]))
	return _steps


## A pose turned, raised and brought in by step c; empty when that leaves the rig's limits.
func _pose_moved(P: Array, c: Array) -> Array:
	var Q := P.duplicate()
	Q[3] = float(P[3]) + float(c[0])
	Q[2] = float(P[2]) + float(c[1])
	Q[1] = float(P[1]) * float(c[2])
	if absf(float(Q[3])) > TOUR_YAW_MAX and absf(float(Q[3])) > absf(float(P[3])):
		return []
	if float(Q[2]) > maxf(TOUR_PITCH_MAX, float(P[2])):
		return []
	return Q


static func _pose_mix(A: Array, B: Array, u: float) -> Array:
	return [(A[0] as Vector3).lerp(B[0], u), lerpf(A[1], B[1], u), lerpf(A[2], B[2], u), lerpf(A[3], B[3], u), lerpf(A[4], B[4], u)]


## The tall props near enough a shot's subjects to come between them and its lens.
func _tour_near(A: Array, B: Array) -> Array:
	var a: Vector3 = A[0]
	var b: Vector3 = B[0]
	var c := (a + b) * 0.5
	var rad := maxf(float(A[1]), float(B[1])) + a.distance_to(b) * 0.5 + 1.0
	return cam_probe.near(c.x, c.z, rad)


## The lens of pose P: [target, dist, pitch, yaw, fov] -> its eye.
static func _pose_eye(P: Array) -> Vector3:
	return (P[0] as Vector3) + Basis.from_euler(Vector3(-float(P[2]), float(P[3]), 0.0)) * Vector3(0, 0, float(P[1]))


## [tour sightlines] How pose P sees its subject past the tall props `near` (CamProbe.near; all of them if null):
## [the lens stands inside a prop or under the ground, the line from it to the subject is cut (when `line` is asked
## for; else false), the share of the middle of the frame that props in front of the subject hide, [the prop that hides
## most, its share]]. A prop counts when it stands between the lens and the subject: one as far off as the subject is
## the scene around it.
func tour_view(P: Array, near = null, line := true) -> Array:
	if near == null:
		near = _tour_near(P, P)
	var dist := float(P[1])
	var eye := _pose_eye(P)
	var inside := cam_probe.blocked(eye, hill_h, 0.25)
	var cut := line and cam_probe.reach(_probe_pivot(P[0]), eye, hill_h, 0.25, _tour_skip(dist)) < 0.999
	var C := _tour_cover(P, near, TOUR_SPECK)
	return [inside, cut, C[0], C[1]]


## [tour sightlines] How much of the middle of pose P's frame the boxes `boxes` (CamProbe.near's form) hide, of those
## standing between its lens and its subject, each hiding at least `speck`: [share, [the box that hides most, its
## share]].
func _tour_cover(P: Array, boxes: Array, speck: float) -> Array:
	var dist := float(P[1])
	var b := Basis.from_euler(Vector3(-float(P[2]), float(P[3]), 0.0))
	var eye := (P[0] as Vector3) + b * Vector3(0, 0, dist)
	var worst := ["", 0.0]
	var th := tan(deg_to_rad(float(P[4])) * 0.5)
	var ta := th * _tour_aspect()
	var bt := b.transposed()
	var cover := 0.0
	for o in boxes:
		var c0 := Vector3(float(o[0]), float(o[7]), float(o[1]))
		var R := float(o[3]) + float(o[4])
		# (first its centre alone: most props are nowhere near the frame)
		var cc := bt * (c0 - eye)
		var dc := -cc.z
		if dc - R > dist * 0.85 or dc + R < 0.2 or absf(cc.x) - R > maxf(dc + R, 0.2) * ta * TOUR_FRAME.x:
			continue
		var ax: Vector2 = o[2]
		var u := Vector3(ax.x, 0.0, ax.y) * float(o[3])
		var v := Vector3(-ax.y, 0.0, ax.x) * float(o[4])
		var lo := Vector2(INF, INF)
		var hi := Vector2(-INF, -INF)
		var dmin := INF
		var dmax := -INF
		for k in 8:
			var w := c0 + (u if (k & 1) != 0 else -u) + (v if (k & 4) != 0 else -v)
			if (k & 2) != 0:
				w.y = float(o[5])
			var cs := bt * (w - eye)
			var d := -cs.z
			dmin = minf(dmin, d)
			dmax = maxf(dmax, d)
			var dd := maxf(d, 0.2)  # (a corner beside or behind the lens: as if just in front of it, filling that side)
			var sp := Vector2(cs.x / (dd * ta), cs.y / (dd * th))
			lo = Vector2(minf(lo.x, sp.x), minf(lo.y, sp.y))
			hi = Vector2(maxf(hi.x, sp.x), maxf(hi.y, sp.y))
		if dmax < 0.2 or dmin > dist * 0.85:
			continue  # behind the lens, or as far off as the subject (the scene, not in front of it)
		var ox := minf(hi.x, TOUR_FRAME.x) - maxf(lo.x, -TOUR_FRAME.x)
		var oy := minf(hi.y, TOUR_FRAME.y) - maxf(lo.y, -TOUR_FRAME.y)
		if ox > 0.0 and oy > 0.0:
			var sh := ox * oy / (4.0 * TOUR_FRAME.x * TOUR_FRAME.y)
			if sh < speck:
				continue  # (a stake or a torn banner far off: a speck, part of the scene)
			cover += sh
			if sh > float(worst[1]):
				worst = [str(o[6]), sh]
	return [minf(1.0, cover), worst]


## [tour sightlines] The men standing near a close shot's subjects, as boxes (CamProbe.near's form; the boss, a shot's
## subject, left out): the dodge mustn't turn a lens clear of a tent only to film the backs of a crowd.
func _tour_men(A: Array, B: Array) -> Array:
	var a: Vector3 = A[0]
	var b: Vector3 = B[0]
	var c := Vector2(a.x + b.x, a.z + b.z) * 0.5
	var rad := maxf(float(A[1]), float(B[1])) + Vector2(a.x - b.x, a.z - b.z).length() * 0.5 + 1.0
	var out: Array = []
	for i in range(1, sim.n):
		if sim.alive[i] != 1 or i == boss or not sim.pos[i].is_finite():
			continue
		var p := sim.pos[i] / U
		if p.distance_squared_to(c) < rad * rad:
			var g := hill_h(p.x, p.y)
			out.append([p.x, p.y, Vector2(1, 0), 0.3, 0.3, g + 1.7, "men", g])
	return out


## A pose's score for the dodge: 0 when it sees clearly, more the worse it is (the line to the subject, the dearest
## test, only for a lens that stands clear and sees past what is in front of it). `crowd`: men who mustn't hide more
## than TOUR_CROWD_MAX of it either (_tour_men).
func _tour_view_cost(P: Array, near: Array, crowd: Array = []) -> float:
	var V := tour_view(P, near, false)
	var sc := (2.0 if bool(V[0]) else 0.0) + maxf(0.0, float(V[2]) - TOUR_COVER_MAX) * 4.0
	if not crowd.is_empty():
		sc += maxf(0.0, float(_tour_cover(P, crowd, 0.0)[0]) - TOUR_CROWD_MAX) * 4.0
	if sc <= 0.0 and cam_probe.reach(_probe_pivot(P[0]), _pose_eye(P), hill_h, 0.25, _tour_skip(float(P[1]))) < 0.999:
		sc += 3.0
	return sc + (0.5 if float(V[2]) > TOUR_COVER_MAX else 0.0)


## [tour sightlines] How far out from a shot's subject its line to the lens is tested: what stands right at the subject
## (the walls a shot of the gate looks at, the tents their host stands among) is part of the picture.
static func _tour_skip(dist: float) -> float:
	return clampf(dist * 0.15, 1.2, 6.0)  # (as tour_view's frame test: a prop as far off as the subject is its scene)


## The screen's width over its height (the lens's field of view is its height's).
func _tour_aspect() -> float:
	var vs := get_viewport().get_visible_rect().size if is_inside_tree() else Vector2(844, 390)
	return clampf(vs.x / maxf(1.0, vs.y), 1.0, 2.4)


## A sim point as a camera target: on the ground there (times `k` of its height, as the battle camera frames it).
func _g3(p: Vector2, k: float) -> Vector3:
	return BattleCamera.to3d(p, hill_h(p.x / U, p.y / U) * k)


## The tour's camera `el` seconds in.
func _tour_cam(el: float, dt: float) -> void:
	var t0 := 0.0
	for k in _tour.size():
		var S: Array = _tour[k]
		var d: float = S[0]
		if el > t0 + d and k < _tour.size() - 1:
			t0 += d
			continue
		if k != _tour_i:
			_tour_i = k
			_tour_aim(k)
			_shot(k)
		var u := clampf((el - t0) / d, 0.0, 1.0)
		var A: Array = S[1] if S[1] != null else _tour_from(k)
		var Bp: Array = S[2]
		# a cut drifts on from where it cuts in (a gentle sine ease out); the rest glide between poses (eased both ends,
		# softly: no lunge in the middle)
		var e := sin(u * PI * 0.5) if bool(S[3]) else u * u * (3.0 - 2.0 * u)
		cam.target = (A[0] as Vector3).lerp(Bp[0], e)
		cam.dist = lerpf(float(A[1]), float(Bp[1]), e)
		cam.pitch = lerpf(float(A[2]), float(Bp[2]), e)
		cam.yaw = lerpf(float(A[3]), float(Bp[3]), e)
		cam.fov = lerpf(float(A[4]), float(Bp[4]), e)
		if str(S[5]) == "boss" and boss >= 0 and boss < sim.n and sim.alive[boss] == 1:
			# the boss walks on through the tour: his shot follows him (it was posed where he stood when it was planned)
			cam.target = _g3(king_pos_of(boss), 1.0) + Vector3(0, 1.0, 0)
		break
	cam.shake = shake
	cam.arm = 1.0
	_tour_clear(dt)
	shake = maxf(0.0, shake - dt * 6.0)
	_dread = maxf(0.0, _dread - dt * 0.4)
	vignette.modulate = Color(1.0, 0.85, 0.85, _dread * 0.9)


var _tour_lift := 0.0  # how far the tour's lens is raised to see over what stands between it and its subject


## The tour's lens never sits inside or behind a wall, a tree or a hill: a ray from what the shot looks at out to the
## lens (CamProbe); while it is blocked the lens rises (steeper, over the top), easing back down once the way is
## clear, and what still blocks it at the steepest pulls the lens in short of it (the spring arm).
func _tour_clear(dt: float) -> void:
	if cam.ortho or cam_probe.size() == 0:
		return
	var piv := _probe_pivot(cam.target)
	var need := 0.0
	while need < 1.0:
		var b := Basis.from_euler(Vector3(-minf(1.35, cam.pitch + need), cam.yaw, 0.0))
		if cam_probe.reach(piv, cam.target + b * Vector3(0, 0, cam.dist), hill_h, 0.3, _tour_skip(cam.dist)) >= 0.999:
			break
		need += 0.1
	_tour_lift = need if need > _tour_lift else lerpf(_tour_lift, need, 1.0 - exp(-dt * 1.5))
	cam.pitch = minf(1.35, cam.pitch + _tour_lift)
	var b2 := Basis.from_euler(Vector3(-cam.pitch, cam.yaw, 0.0))
	var f := cam_probe.reach(piv, cam.target + b2 * Vector3(0, 0, cam.dist), hill_h, 0.3, _tour_skip(cam.dist))
	if f < 0.999:
		cam.arm = maxf(0.12, f)
		cam.arm_pivot = cam.target


## Where the tour's lens line starts for the probe: the shot's target, but never in the ground. (A shot of the host
## looks at a point a little low, `_g3`'s fraction of the ground's height: on raised ground that is under the turf, and
## a line from under the turf is blocked from its first step, so the lens rose to the top and pulled in to the men's
## feet. The camera still looks at the target; only the probe starts above the ground.)
func _probe_pivot(t: Vector3) -> Vector3:
	return Vector3(t.x, maxf(t.y, hill_h(t.x, t.z) + 0.45), t.z)


## Whether the lens (as the rig stands) sees its target with nothing in between (tests).
func cam_clear() -> bool:
	var b := Basis.from_euler(Vector3(-cam.pitch, cam.yaw, 0.0))
	var eye := cam.target + b * Vector3(0, 0, cam.dist)
	if cam.arm < 0.999:
		eye = cam.arm_pivot + (eye - cam.arm_pivot) * cam.arm
	return cam_probe.reach(_probe_pivot(cam.target), eye, hill_h, 0.25) >= 0.999


## Where shot k starts when it has no pose of its own: where the one before ended (the planning camera for the first).
func _tour_from(k: int) -> Array:
	if k == 0:
		var P: Array = _intro_from if not _intro_from.is_empty() else [cam.target, cam.dist, cam.pitch, cam.yaw]
		return [P[0], P[1], P[2], P[3], 36.0]
	return _tour[k - 1][2]


## A shot begins: its name card, and the boss's entrance on his.
func _shot(k: int) -> void:
	var S: Array = _tour[k]
	if str(S[4]) != "":
		_tour_name(str(S[4]))
	if str(S[5]) == "boss":
		Sound.sfx("boss_roar", 2.0)
		Sound.music("music_boss", 0.8)
		shake = 6.0
		_dread = 1.0
		UIKit.buzz(60)
		if not _boss_intro.is_empty():
			_toast("%s takes the field!" % str(_boss_intro[3]), Color(1, 0.5, 0.4))
			_boss_card(_boss_intro[0], str(_boss_intro[1]), str(_boss_intro[2]), str(_boss_intro[3]))
			_boss_intro = []
	elif k > 0 and bool(S[3]):
		Sound.sfx("whoosh", -14.0, 0.15)


## A troop type's name, big in the lower third, for its cut.
func _tour_name(text: String) -> void:
	if _tour_lbl == null:
		_tour_lbl = UIKit.label("", 30, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
		_tour_lbl.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
		_tour_lbl.grow_horizontal = Control.GROW_DIRECTION_BOTH
		_tour_lbl.custom_minimum_size = Vector2(600, 0)
		_tour_lbl.position.y -= 170.0
		_tour_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		hud_root.add_child(_tour_lbl)
	_tour_lbl.text = text.to_upper()
	_tour_lbl.modulate.a = 0.0
	var tw := _tour_lbl.create_tween()
	tw.tween_property(_tour_lbl, "modulate:a", 1.0, 0.25)
	tw.tween_interval(0.9)
	tw.tween_property(_tour_lbl, "modulate:a", 0.0, 0.45)


## The clash: the first blow after the charge. A hit-stop, a jolt, the ground scuffed where the lines meet.
func _clash(p: Vector2) -> void:
	_charge_watch = false
	sim.rush_t = minf(sim.rush_t, 0.3)
	hitstop = 0.14
	slowmo = maxf(slowmo, 0.8)
	shake = maxf(shake, 7.0)
	UIKit.buzz(50)
	Sound.sfx("hit", 0.0)
	Sound.sfx("hit", -1.0, 0.08, 0.9)
	Sound.sfx("clang", -9.0, 0.08)
	Sound.sfx("shield_crack", -3.0)
	Sound.sfx("cine_slam", -6.0)
	# the ground where the lines meet, scuffed and churned (scuffs on the ground, nothing thrown into the air)
	if fx:
		for k in 9:
			fx.puff(p + Vector2(randf_range(-6.0, 6.0) * U, randf_range(-1.5, 1.5) * U), randf_range(1.0, 1.8), dust_col)

var hitstop := 0.0
const HITSTOP_K := 0.2  # how fast the fight runs in a hit-stop
var shake := 0.0
var slowmo := 0.0  # seconds of slow motion left (a boss or a captain falling, the charge landing)
const SLOWMO_K := 0.35  # how fast the fight runs in it
var _heavy_cd := 0.0  # heavy blows' hit-stops: at most one every so often
var _knock_cd := 0.0  # knockdowns' hit-stops, likewise
var _drum_lv := 0.0  # the war drums' level (the duels on the field, eased)
var end_t := -1.0
var autopilot := false
var fixed_dt := 0.0  # tests: step by a fixed time each frame
var quick := false  # [quick battle] the fight without its 3D presentation (QuickBattle: ?quick, BOT_QUICK=1, Settings)
var paused := false
var touch_mode := false
var view_rect := Rect2(0, 0, 800, 600)  # screen area the planning camera fits the field into
var king_dead := false
var army_lost := false
var last_out := {}  # the last battle's results (kept after the field rebuilds)
var enemy_comp_info: Array = []  # for the planning preview: {card, n, post, plan}
var torches: Array = []
var ridges: Array = []  # [ShaderMaterial, base colour, the quad's +x axis] per backdrop layer, lit by _light_3d
# the 3D battlefield: a faceted low-poly ground mesh (Terrain3D) with the live layer (ground_vp: stains, planning marks,
# rings) laid over it; low-poly props (Props3D), the plots as 3D tiles and the units stand in world3d; upright 2D
# drawings (banners, numbers, projectiles) go on the overlay
var world_vp: SubViewport     # the 3D world, rendered small (see _fit_world_vp)
var world_layer: CanvasLayer
var world_rect: TextureRect
var pixel := 1.0              # screen pixels per rendered 3D pixel (above 1 only under dynamic resolution)
var map_tex: Texture2D        # the ground's colours, one texel per map tile (the tactical map's backdrop)
var _marks: Array = []        # ground marks waiting to be painted into the facets: [kind, world point, scale]
var hamlet := {}              # [hamlet] the farmstead beside the field (_plan_hamlet), {} for none
var _burning: Array = []  # sim points of the fires put down this build (their smoke: _particles)
var _house_fires: Array = []  # [Transform3D, phase]: the flames standing up through a burning building (FireFX)
var ground_vp: SubViewport    # the live ground layer: stains + planning marks + rings, every frame
var ground: Node2D
var world3d: Node3D
var ground_mesh: MeshInstance3D
var props3d: Node3D
var sun: DirectionalLight3D
var fill: DirectionalLight3D  # dusk and night: a cool moonlight fill from behind the camera and a rim from beyond
var rim: DirectionalLight3D
var env: WorldEnvironment
var overlay: CanvasLayer
var over: Node2D
var ov_k := 1.0
var play_rect := Rect2()      # the flat valley floor, in world units
var _orbit_drag := false
var plan_dist := 30.0
var _plan_goal: Array = []   # [target, dist, pitch] the planning camera glides to
var _plan_snap := true       # the first framing of a map is immediate
var preview3d: Node3D
var fire_lights: Array = []
var comp_meta := {}  # sim company index -> {card, per} (the enemy's battalions, for their plates)
var top_down := true  # [battalions hook] the planning view: mostly overhead (PLAN_PITCH; design v2 section 17.5) or the angled 3D look
## The planning map's tilt: about 80% of straight down (72 degrees), so the soldiers read as 3D while a battalion's
## 5 x 3 grid still shows whole with its back rows full (the grid itself is a hologram through them: HoloGrid).
const PLAN_PITCH := 72.0
var holo: HoloGrid  # the planning grid as a hologram in the 3D field (holo_grid.gd)
var bctl: BattalionCtl  # [battalions hook] your battalions' routes, triggers and the commander's commands (battalion_ctl.gd)
var _slow_t := 0.0  # seconds of slow frames in a row (the performance guard)
var battle_dist := 24.0
var zoom_mul := 0.0  # the zoom drawn now, eased toward zoom_goal (0 his shoulder, 1 the commander's view)
var _act_pt := Vector3.ZERO
var _act_t := 0.0
var _vel_t := Vector3.ZERO
var _vel_d := 0.0
var free_off := Vector3.ZERO   # the player's pan away from the fight (drifts back after a while)
var free_t := 0.0
var _beat := {}
var disp: Dispatches  # the messengers: news from the field (scripts/deck/dispatches.gd)
var disp_btn: Button  # the dispatch on show (tap: the camera looks there for a moment)
var _disp_left := 0.0
var recentre_btn: Button   # the player's wheel/pinch zoom in battle, on top of the automatic framing
## The fight's camera pulls back a little with the world's scale (WorldScale.U): more of the field in view, the
## soldiers about as tall on screen as before
const CAM_K := 1.1
const BATTLE_DIST := 24.0 * CAM_K
const BATTLE_PITCH := 0.5  # radians (about 29 degrees): low and close in the fight, still readable
# HUD
var hud: CanvasLayer
var hud_root: Control
var king_bar: ProgressBar
var king_lbl: Label
var ret_lbl: Label
var wave_lbl: Label
var foes_chip: PanelContainer
var tug: BattleTug  # the tug of war: your strength against theirs
var flank_chip: PanelContainer
var camp_chip: PanelContainer
var boss_box: VBoxContainer
var boss_lbl: Label
var boss_bar: ProgressBar
var toast_box: VBoxContainer
var banner: PanelContainer
var vignette: TextureRect
# deaths and kills (v0.0.14): blood colours, stains, grief pulse, company tracking, the king's kill streak
var blood_mine := Color(0.92, 0.75, 0.16)
var blood_foe := Color(0.72, 0.08, 0.1)
# v0.0.69 more blood: the setting's strength (1 Full, 0.45 Reduced, 0 Off) and each unit's blood kind (cache)
const OIL_TYPES := ["b85_drone", "b85_mech", "b85_tank", "b85_hovertank", "b85_truck", "b67_tracked", "b67_wheeled",
	"b67_plane", "b49_cannon", "b32_cannon", "b32_war_wagon"]
var gore := 1.0
var _bkind := {}
var cards_fx: CardMoments  # the card moments (FxLayer.death_mark)
var boss_card := {}  # this wave's boss as a card (its shattering)
var _mote_light := Color(1, 1, 1)  # the shots' smoke and dust by time of day (FxLayer.set_mote_light)
var dust_col := Color(0.66, 0.6, 0.5)  # the dust a falling body kicks up (by region)
var gear: GearLayer  # the gear the dead drop: each man's own, cut from his model (FxLayer.death_mark)
var stains: StainLayer
var blood3d: BloodDecals  # the blood as thin sheets on the ground (blood_decals.gd), fed by stains
var grief := 0.0
var sq_alive := {}
var streak := 0
var streak_t := 0.0
var king_plate: Control
var btn := {}
var stick: Joystick
var _key_prev := {}
var _mv_s := Vector2.ZERO  # the king's eased walk (the player's stick or keys, smoothed tick to tick)
const MOVE_ACCEL := 7.0  # stick lengths a second: from a standstill to full pace in about a seventh of a second
const MOVE_DECEL := 10.0
const MOVE_TURN := 14.0  # radians a second the walk swings toward a new direction (a right angle in ~0.11 s)
var _flow_t := 0.0
var _hud_t := 0.0
var _rng := RandomNumberGenerator.new()


func setup(run_: DeckRun) -> DeckField:
	run = run_
	db = Data
	B = db.deck_run["battle"]
	return self


func _ready() -> void:
	touch_mode = DisplayServer.is_touchscreen_available()
	quick = quick or QuickBattle.wanted()
	# the live ground layer (stains, planning marks and rings), top-down, laid over the faceted 3D ground's own colours
	# by its shader
	ground_vp = SubViewport.new()
	ground_vp.disable_3d = true
	ground_vp.transparent_bg = true  # the live layer over the terrain mesh's colours (the ground shader lays one over the other)
	ground_vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	ground_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(ground_vp)
	ground = Node2D.new()
	ground_vp.add_child(ground)
	canvas_mod = CanvasModulate.new()
	ground.add_child(canvas_mod)
	plots_layer = Node2D.new()
	plots_layer.z_index = 1
	plots_layer.draw.connect(_draw_plots)
	ground.add_child(plots_layer)
	plan_layer = Node2D.new()
	plan_layer.z_index = 3
	plan_layer.draw.connect(_draw_plan)
	ground.add_child(plan_layer)
	# the 3D world
	# the 3D world renders into its own viewport at the screen's resolution (lower on a struggling device: the
	# performance guard's dynamic resolution), drawn full screen with smooth filtering (_fit_world_vp)
	world_vp = SubViewport.new()
	world_vp.own_world_3d = true
	world_vp.transparent_bg = false
	world_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(world_vp)
	world_layer = CanvasLayer.new()
	world_layer.layer = -1
	add_child(world_layer)
	world_rect = TextureRect.new()
	world_rect.texture = world_vp.get_texture()
	world_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	world_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	world_rect.stretch_mode = TextureRect.STRETCH_SCALE
	world_rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	world_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	world_layer.add_child(world_rect)
	world3d = Node3D.new()
	world_vp.add_child(world3d)
	ground_mesh = MeshInstance3D.new()
	var gm := ShaderMaterial.new()
	gm.shader = load("res://shaders/ground3d.gdshader")
	gm.set_shader_parameter("ground_tex", ground_vp.get_texture())
	gm.set_shader_parameter("sim_u", U)
	ground_mesh.material_override = gm
	world3d.add_child(ground_mesh)
	props3d = Node3D.new()
	world3d.add_child(props3d)
	board3d = Node3D.new()
	board3d.name = "Board3D"
	world3d.add_child(board3d)
	sun = DirectionalLight3D.new()
	sun.shadow_enabled = UIKit.lights_on() and bool(Gfx.k("shadows")) and not Engine.has_meta("deck_3d_light")
	sun.directional_shadow_max_distance = 90.0
	if Units3D.enabled():
		# the 3D units: one orthogonal shadow pass over the battle's reach
		sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		sun.directional_shadow_max_distance = 60.0
	sun.shadow_blur = 1.5
	# only the props cast the sun's shadow (units have their contact blobs): a 2048 map is enough for them
	RenderingServer.directional_shadow_atlas_set_size(2048, true)
	world3d.add_child(sun)
	fill = DirectionalLight3D.new()
	fill.shadow_enabled = false
	world3d.add_child(fill)
	rim = DirectionalLight3D.new()
	rim.shadow_enabled = false
	world3d.add_child(rim)
	env = WorldEnvironment.new()
	env.environment = Environment.new()
	world3d.add_child(env)
	cam = BattleCamera.new()
	world3d.add_child(cam)
	cam.current = true
	# the planner's holographic grid (described by BattlePlanner each frame it draws; hidden otherwise)
	holo = HoloGrid.new()
	holo.cam = cam
	holo.u = U
	world3d.add_child(holo)
	render_scale = float(Gfx.k("render"))  # the graphics preset's (Low 0.67, Medium 0.85, High 1)
	_fit_world_vp()
	get_viewport().size_changed.connect(_fit_world_vp)
	# upright drawings over the 3D scene, scaled to the world's size on screen
	overlay = CanvasLayer.new()
	overlay.layer = 5
	add_child(overlay)
	over = Node2D.new()
	overlay.add_child(over)
	top_layer = Node2D.new()
	top_layer.draw.connect(_draw_top)
	over.add_child(top_layer)
	if not Engine.has_meta("headless_test"):
		atmos = Atmosphere.new()
		add_child(atmos)
		atmos.build(self)
		if atmos.post_mat:
			atmos.post_mat.set_shader_parameter("horizon_haze", 0.0)
			# no tilt-shift blur: the pixel look keeps every unit crisp, the front squads at the screen's bottom too
			atmos.post_mat.set_shader_parameter("tilt_shift", 0.0)
		# no 2D foreground band of pixel stakes: the camp's own low-poly stakes stand in the world (_dress_field)
		atmos.fg_on = false
	_build_hud()
	rebuild()


func _army_key_now() -> String:
	var k: Array = run.board.place.keys()
	k.sort()
	return str(k)


## [open field] Where the company on plot `tile` stands (sim px): its plot, or from two boxes its place in its box's
## formation (Battalions.form_off round the box's centre: a skirmish line opens out, the horns reach forward).
func stand_post(tile: Vector2i) -> Vector2:
	var p := map.post(tile)
	if run == null or not Battalions.multi(run):
		return p
	var bid := Battalions.at_tile(run, tile)
	return p if bid < 0 else form_pt(bid, p)


## The centre of box bid's grid (sim px).
func box_center(bid: int) -> Vector2:
	var at := Battalions.at_of(run, bid)
	return (map.post(at) + map.post(at + Battalions.size_of(run.battalion(bid)) - Vector2i.ONE)) * 0.5


## A point p of box bid's grid (sim px) moved to its place in the box's formation (from two boxes; else p).
func form_pt(bid: int, p: Vector2) -> Vector2:
	if not Battalions.multi(run):
		return p
	var c := box_center(bid)
	return c + Battalions.form_off(run.battalion(bid), p - c)


## The plot under ground point g: a plot of a box is found where its company stands in the box's formation.
func ground_tile(g: Vector2) -> Vector2i:
	if run and Battalions.multi(run):
		for b in run.battalions:
			var bid := int(b["id"])
			var at := Battalions.at_of(run, bid)
			if at.x < 0:
				continue
			var c := box_center(bid)
			var t := map.tile_at(c + Battalions.form_inv(b, g - c))
			if Battalions.at_tile(run, t) == bid:
				return t
	return map.tile_at(g)


## The outline of box bid's formation (sim px, clockwise from the front-left), its grid grown by `pad`.
func form_corners(bid: int, pad := 0.0) -> PackedVector2Array:
	var S := Battalions.size_of(run.battalion(bid))
	var c := box_center(bid)
	var h := Vector2(S.x * map.colw, S.y * map.rowh) * 0.5 + Vector2(pad, pad)
	var out := PackedVector2Array()
	# the front edge in three points (a wedge bends there), then the rear edge back
	for o in [Vector2(-h.x, -h.y), Vector2(0, -h.y), Vector2(h.x, -h.y), Vector2(h.x, h.y), Vector2(0, h.y), Vector2(-h.x, h.y)]:
		out.append(form_pt(bid, c + o))
	return out


## A board tile's rectangle on screen-world (foreshortened) coordinates, shrunk by `inset` pixels.
func trect(tile: Vector2i, inset: float = 2.0) -> Rect2:
	var c := map.post(tile)
	var hw := map.colw * 0.5 - inset
	var hh := map.rowh * 0.5 - inset
	return Rect2(Vector2(c.x - hw, (c.y - hh) * FLAT), Vector2(hw * 2.0, hh * 2.0 * FLAT))


func ground_mouse() -> Vector2:
	return cam.ground_at(get_global_mouse_position())


func mouse_tile() -> Vector2i:
	return ground_tile(ground_mouse())


## A sim point on the top-down ground canvas (sim px = canvas px).
func g(p: Vector2) -> Vector2:
	return Vector2(p.x, p.y * FLAT)


## A sim point on the overlay (screen, divided by the overlay's scale so world-sized drawings keep their size).
func gs(p: Vector2) -> Vector2:
	return cam.screen_of(p) / ov_k


## How big the world is at sim point p, relative to the overlay's base scale (the camera's target): the per-depth
## size of anything drawn on the overlay there.
func depth_k(p: Vector2) -> float:
	return clampf(cam.px_per_sim(p) / maxf(0.01, ov_k), 0.35, 1.6)


## The ground's height at world (x, z): the terrain mesh's own triangle there (almost flat on the valley floor, hills
## and ridges beyond it), so props and units placed with it sit exactly on the ground.
func hill_h(x: float, z: float) -> float:
	return ter.height_at(x, z) if ter else 0.0


## [solids] The ground as the fight and the layout read it: the terrain's own analytic height (Terrain3D.shape), the
## same on every graphics preset. (hill_h is the drawn mesh's, whose facets are finer or coarser by preset: for drawing.)
func lay_h(x: float, z: float) -> float:
	return ter.shape(x, z) if ter else 0.0


## [solids] In the river's water, by the analytic ground (Terrain3D.is_water reads the drawn mesh).
func lay_wet(x: float, z: float) -> bool:
	return ter != null and not ter.river.is_empty() and absf(z - ter.river_z(x)) < float(ter.river["w"]) * 0.8 \
		and ter.shape(x, z) < Terrain3D.WATER_Y


## A sprite standing in the 3D world (a cylindrical billboard), feet at sim point p.
func _billboard(parent: Node3D, tex: Texture2D, p: Vector2, sc := 1.0, tint := Color.WHITE, frames := 1) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = UnitRender3D.quad()
	var mat := UnitRender3D.billboard_material(tex, frames)
	mi.material_override = mat
	var w := float(tex.get_width()) / frames / WorldScale.ART * sc
	var h := float(tex.get_height()) / WorldScale.ART * sc
	var x := p.x / U
	var z := p.y / U
	mi.transform = Transform3D(Basis(Vector3(w, 0, 0), Vector3(0, h, 0), Vector3(0, 0, 1)), Vector3(x, hill_h(x, z), z))
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if UIKit.lights_on() else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if tint != Color.WHITE:
		mat.set_shader_parameter("tint", tint)
	parent.add_child(mi)
	return mi


# ------------------------------------------------------------------ building
## Rebuild the map (if the board or lanes changed) and the army standing on its plots. Call after any planning change.
func rebuild() -> void:
	_banner_h = 0.0  # (the king's arms may have changed: built afresh)
	map = DeckMap.build(db, run, run.seed * 31 + run.wave)
	wave_info = run.next_wave()
	var mk := "%s|%d" % [map.key(), _stage()]  # the biome, the era and the enemy's colours follow the stage
	if mk != map_key:
		map_key = mk
		_build_terrain()
	_build_sim()
	_env()
	if state == "plan" and cam_state != "plan":
		cam_mode("plan")  # back from a battle: a clean camera, framed afresh below
	if state == "plan" and map_key_fit != map_key:
		map_key_fit = map_key
		_plan_snap = true
		fit_plan_camera()
	elif state == "plan" and _army_key != _army_key_now():
		fit_plan_camera()  # the army changed shape: glide to frame it
	_army_key = _army_key_now()
	if state == "plan":
		plots_layer.modulate.a = 1.0
		plan_layer.modulate.a = 1.0
		_build_board3d()
	plots_layer.queue_redraw()
	plan_layer.queue_redraw()
	_prepare_cards(false)
	_warm_up()


var warm: BattleWarm  # draws ahead what the battle will draw (its shaders compiled before the fight needs them)


## Everything the fight will draw, drawn once ahead (BattleWarm): while planning and again as the fight begins (the
## shaders the web compiles on first use: the blood, the gear, the abilities, the boss's banner, the round's end).
func _warm_up() -> void:
	if quick or world3d == null or Engine.has_meta("headless_test") or DisplayServer.get_name() == "headless":
		return
	if not is_instance_valid(warm):
		warm = BattleWarm.new()
		world3d.add_child(warm)
		warm.canvas = BattleWarm.WarmCanvas.new()
		over.add_child(warm.canvas)
	warm.scan(world3d)
	var box := BoxMesh.new()
	# made later: the gear the dead drop (a multimesh a piece) and a boss's banner (its own meshes)
	if is_instance_valid(gear) and gear._mat:
		warm.add_multi(box, gear._mat, true, false, false)
		warm.add_mesh(box, gear._mat)
	warm.add_mesh(box, BattleWarm.kept("plain", func() -> Material: return StandardMaterial3D.new()))
	warm.add_mesh(box, BattleWarm.kept("plain_both_sides", func() -> Material:
		var m := StandardMaterial3D.new()
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		return m))
	# the round's end: dust and embers
	var puff := lp_puff(0.1)
	for unshaded in [true, false]:
		warm.add_multi(puff, RoundEnd.burst_mat(unshaded), true, true, true)
	# the overlay: the shots' multimesh format, the burning card
	var C := warm.canvas as BattleWarm.WarmCanvas
	C.mms.clear()
	C.mats.clear()
	if fx and not fx._mm.is_empty():
		var src: MultiMesh = fx._mm[0]
		var mm := MultiMesh.new()
		mm.transform_format = src.transform_format
		mm.use_colors = src.use_colors
		mm.use_custom_data = src.use_custom_data
		mm.mesh = src.mesh
		mm.instance_count = 1
		C.mms.append(mm)
	var bm := ShaderMaterial.new()
	bm.shader = CardMoments.burn_shader()
	C.mats.append(bm)
	C.go()


## The card moments this battle is likely to play, rendered ahead (CardMoments.prepare, one a frame): while planning,
## the boss's card and those of the enemy companies with elites in them; as the fight begins, your Rare-or-better and
## honour-finish cards (they burn if wiped out). Building a card view mid-fight is a hitch of a few hundred ms the first
## time (its textures, fonts and shaders), just as a boss falls or the first elite is cut down.
func _prepare_cards(ours: bool) -> void:
	if cards_fx == null or quick or sim == null:
		return
	if not ours:
		if boss_spawned and not boss_card.is_empty():
			cards_fx.prepare(boss_card)
		for i in sim.n:
			if sim.team[i] == 1 and (sim.flags[i] & BattleSim.F_ELITE):
				var ci := int(sim.unit_comp.get(i, -1))
				if comp_meta.has(ci):
					cards_fx.prepare(comp_meta[ci]["card"], int(comp_meta[ci].get("n", 1)))
		return
	for sq in squads:
		var c: Dictionary = squads[sq]["card"]
		if DeckCards.rar_i(str(c.get("r", "common"))) >= DeckCards.rar_i("rare") or CardFinish.honoured(c):
			cards_fx.prepare(c)


func _build_terrain() -> void:
	UnitRender3D.lod_bias = float(Gfx.k("lod"))  # (a static: a new battlefield starts at the preset's detail)
	_tick_budget_us = int(float(TICK_BUDGET_MS[Gfx.level()]) * 1000.0)
	Terrain3D.max_tris = 60000 if Gfx.level() == Gfx.LOW else 0
	for c in props3d.get_children():
		c.queue_free()
	torches.clear()
	_pend.clear()
	solids.clear()
	_burning.clear()
	_house_fires.clear()
	cam_probe.clear()
	var R: Dictionary = db.act["regions"][map.region]
	var mp := map.size_px()
	biome = Terrain3D.biome_for(_stage(), map.region)
	era = Terrain3D.era_for(_stage())
	bera = BattleEra.of(_stage())  # [era props]
	Sound.era = Sound.era_of(bera)  # the war cries, signals and guns of the era
	searchlights.clear()
	fire_pools = null
	battlefield = run.field(_stage())
	_held_ridge = archetype() == "hold_ridge"
	if battlefield.has("biome"):
		biome = str(battlefield["biome"])
	dust_col = {"frost": Color(0.86, 0.9, 0.95), "steppe": Color(0.72, 0.66, 0.48), "savanna": Color(0.74, 0.66, 0.46),
		"badlands": Color(0.62, 0.46, 0.38), "desert": Color(0.82, 0.76, 0.6), "mars": Color(0.7, 0.45, 0.32),
		"coast": Color(0.8, 0.75, 0.6), "mud": Color(0.45, 0.4, 0.32)}.get(biome, Color(0.6, 0.56, 0.46))
	if fx:
		fx.dust_col = dust_col
	# the valley floor: from behind the enemy's banners to behind your camp, flank to flank
	var x0 := (map.flank_x(true) - map.colw * 0.5) / U
	var x1 := (map.flank_x(false) + map.colw * 0.5) / U
	play_rect = Rect2(Vector2(x0, 0.0), Vector2(x1 - x0, (map.march_y + 50.0) / U))
	# the faceted ground: the map's tiles pick the colour (grass, its alternate, the trampled no-man's land, the camp)
	var T := RegionGen.TERRAINS
	var gi := [T.find(R["ground"][0]), T.find(R["ground"][1]), T.find(R["ground"][2]), T.find("home")]
	ground_vp.size = Vector2i(int(mp.x), int(mp.y))  # the live layer stays at 1x: it redraws every frame
	var cls := func(_x: float, _z: float) -> int: return 0
	ter = Terrain3D.new()
	# the facets' colours follow the map's tiles: the biome's grass, its alternate, the trampled no-man's land, the camp
	var cg := PackedByteArray()
	cg.resize(map.w * map.h)
	for k in map.w * map.h:
		cg[k] = maxi(0, gi.find(int(map.ground[k])))
	ter.cls_grid = cg
	ter.cls_w = map.w
	ter.cls_h = map.h
	ter.tile_u = DeckMap.TILE / U
	ter.era = era
	ter.scenario = str(battlefield.get("scenario", "open_plain"))
	ter.rise = float(battlefield.get("rise", 0.0))
	ter.ez = Vector2(map.top_pad, map.enemy_front) / U
	var b0 := Vector2(map.col_x(map.c_min) - map.colw, map.field_px - map.rowh) / U
	var b1 := Vector2(map.col_x(map.c_max) + map.colw, map.row_y(map.rows) + map.rowh) / U
	ter.flat = Rect2(b0, b1 - b0)
	# [open field] the battlefield's own ground round the armies (data: battlefields.json "features")
	feat = FieldFeatures.place(map, ter.scenario, biome, map.w * 977 + map.h * 13 + _stage())
	ter.features = feat
	feat_ground = feat.ground_arrays(map)
	# [hamlet] the farmstead beside the field: planned now, so its yard and tracks are part of the ground
	hamlet = _plan_hamlet()
	ter.paths = hamlet.get("paths", [])
	for t in feat.trenches:  # [layouts] the trenches' trodden mud floors
		ter.paths.append([(t[0] as Vector2) / U, (t[1] as Vector2) / U, 0.55])
	ter.yards = hamlet.get("yards", [])
	var tlvl := int(Gfx.k("ground")) if Gfx.K[Gfx.level()].has("ground") else 2
	if Engine.has_meta("ground_detail"):
		tlvl = int(Engine.get_meta("ground_detail"))
	Terrain3D.base_cell = 0.4 if tlvl <= 0 else 0.33  # [ground] small facets (Low: within its triangle budget)
	ground_mesh.mesh = ter.build(mp / U, play_rect, biome, map.w * 131 + map.h * 7 + _stage(), cls)
	ground_mesh.position = Vector3.ZERO
	map_tex = ImageTexture.create_from_image(ter.map_image())
	# the blood lies on the ground, not in it: sheets over the same triangles (shown where blood has landed)
	if blood3d == null:
		blood3d = BloodDecals.new()
		blood3d.name = "BloodDecals"
		world3d.add_child(blood3d)
	blood3d.build(ter, mp / U, U)
	# the river and ponds
	var wm := ter.water_mesh()
	if wm:
		var wmi := MeshInstance3D.new()
		wmi.mesh = wm
		wmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var wmat := ShaderMaterial.new()
		wmat.shader = load("res://shaders/water3d.gdshader")
		var wc := {"frost": [Color(0.5, 0.64, 0.74), Color(0.7, 0.82, 0.88)], "marsh": [Color(0.24, 0.34, 0.3), Color(0.36, 0.48, 0.4)],
			"jungle": [Color(0.22, 0.38, 0.34), Color(0.34, 0.52, 0.44)], "alien": [Color(0.24, 0.3, 0.5), Color(0.38, 0.5, 0.7)],
			"mud": [Color(0.3, 0.3, 0.24), Color(0.42, 0.42, 0.33)]}.get(biome, [Color(0.22, 0.38, 0.5), Color(0.36, 0.56, 0.64)]) as Array
		var wk := 0.6 if tod_now() == "day" else 0.42  # (the dark battle theme: dark water, darker still at dusk and night)
		wmat.set_shader_parameter("deep", (wc[0] as Color) * wk)
		wmat.set_shader_parameter("shallow", (wc[1] as Color) * wk)
		wmat.set_shader_parameter("glint", (wc[1] as Color) * wk * 1.35)
		wmi.material_override = wmat
		props3d.add_child(wmi)  # (cleared with the props on the next map)
	var gmat: ShaderMaterial = ground_mesh.material_override
	gmat.set_shader_parameter("map_size", mp / U)
	_war_ground(gmat)
	_build_backdrop(mp / U)
	var B: Dictionary = Terrain3D.BIOMES[biome]
	var rng := RandomNumberGenerator.new()
	rng.seed = map.w * 131 + map.h
	# woods: the thin tree line along the map's edges, and more on the hills behind the enemy and past the flanks
	var trees: Dictionary = B["trees"]
	var tree_pos: Array = []
	for y in map.h:
		for x in map.w:
			if map.tree[y * map.w + x] == 1 and rng.randf() < clampf(float(B["tree_k"]), 0.3, 1.0):
				tree_pos.append(Vector2(x * 16 + 8 + rng.randf_range(-5, 5), y * 16 + 8 + rng.randf_range(-5, 5)))
	var n_far := int(180 * float(B["tree_k"]))
	for k in n_far:
		var side := k % 3
		var p2 := Vector2.ZERO
		if side == 0:
			p2 = Vector2(rng.randf_range(-30.0, 30.0) * U + rng.randf() * mp.x, rng.randf_range(-26.0 * U, maxf(8.0, map.top_pad - 40.0)))
		elif side == 1:
			p2 = Vector2(rng.randf_range(-30.0 * U, maxf(8.0, x0 * U - 30.0)), rng.randf_range(-20.0 * U, mp.y + 4.0 * U))
		else:
			p2 = Vector2(rng.randf_range(minf(mp.x - 8.0, x1 * U + 30.0), mp.x + 30.0 * U), rng.randf_range(-20.0 * U, mp.y + 4.0 * U))
		tree_pos.append(p2)
	for p in tree_pos:
		# nothing tall behind your camp: the fight's camera stands there, and trees would black out the screen's bottom
		if p.y > map.march_y + 40.0 and p.x / U > x0 - 8.0 and p.x / U < x1 + 8.0:
			continue
		if not trees.is_empty():
			_put(_pick(trees, rng), p, rng.randf_range(0.8, 1.25), Color.WHITE, rng)
	# the king's command post and tents behind your line; the enemy's tents and banners along their rear
	var gate := map.gate()
	var mine_c := Color(0.25, 0.38, 0.74)
	_put("command_tent", gate + Vector2(0.0, 58.0), 1.0, mine_c, rng, rng.randf_range(-0.15, 0.15))
	for k in 3:
		var tp := gate + Vector2((k - 1) * 70.0 + (0.0 if k != 1 else 40.0), 40.0 + (k % 2) * 14.0)
		_put("tent_camp" if k != 1 else "tent_round", tp, 1.0, mine_c, rng, rng.randf_range(-0.3, 0.3))
	var Fe: Dictionary = db.deck_f[wave_info["army"]]
	var fc: Array = Fe["colors"][0]
	var foe_c := Color8(int(fc[0]), int(fc[1]), int(fc[2])).lightened(0.15)
	var nb := maxi(2, map.cols / 5)
	var walled: bool = str(battlefield.get("fort", "")) in ["stone", "palisade", "energy", "earthwork"]
	for k in nb:
		var bp := Vector2(map.col_x(map.c_min + (map.cols - 1) * (k + 0.5) / nb), maxf(16.0, map.top_pad - 22.0))
		if walled:
			continue  # the fortress wall stands there (its banners fly from it)
		_put("tent" if k % 2 == 0 else "tent_round", bp + Vector2(0, -16.0), 1.0, foe_c, rng, PI + rng.randf_range(-0.3, 0.3))
		_put("banner", bp + Vector2(26.0, 6.0), 1.0, foe_c, rng, rng.randf_range(-0.3, 0.3))
	# torches along your camp
	for k in 4:
		var tp := Vector2(map.col_x(map.c_min) + (map.col_x(map.c_max) - map.col_x(map.c_min)) * k / 3.0, map.march_y + 6)
		var lt := OmniLight3D.new()
		lt.light_color = Color(1.0, 0.7, 0.4)
		lt.light_energy = 0.0
		lt.omni_range = 7.0
		lt.position = BattleCamera.to3d(tp, 1.2)
		props3d.add_child(lt)
		torches.append(lt)
	_dress_banks(rng)
	_dress_scenario(rng)
	_dress_landmarks(rng)
	_dress_layout(rng)  # [layouts]
	_dress_hamlet()  # [hamlet]
	_dress_ruins(rng.seed)  # [ruins]
	_dress_field()
	_flush_props()
	# the ground marks (craters, scorch, mud, puddles) painted into the facets under them
	var pm := ter.paint(_marks)
	if pm:
		ground_mesh.mesh = pm
	_marks.clear()


var _held_ridge := false  # [maps] (set with the battlefield: the enemy's ground lies below the water line, dry)


## Queue a prop at sim point p (on the ground): scale, tint (recoloured faces), yaw (random when NAN).
func _put(kind: String, p: Vector2, sc := 1.0, tint := Color.WHITE, rng: RandomNumberGenerator = null, yaw := NAN, sc3 := Vector3.ZERO) -> void:
	# the dark battle theme: no flower beds, bleached bones and skulls or blades stuck upright (their pale or bright
	# steel faces read as specks at the planner's zoom), and flowering bushes go plain
	if kind.begins_with("flowers") or kind in ["bones", "skull", "sword_stuck", "spear_stuck"]:
		return
	if kind == "bush_flower":
		kind = "bush"
	if kind in ["fire_big", "campfire"]:
		_burning.append(p)  # (the low-poly smoke rises from every fire: _particles)
	kind = BattleEra.kind(kind, bera)  # [era props] the era's own tent, banner, fire, wagon, stakes... when it has one
	var x := p.x / U
	var z := p.y / U
	var r := rng if rng else _rng
	if kind in Terrain3D.MARKS:
		_marks.append([kind, Vector2(x, z), sc])  # painted into the ground's facets (no flat decal on the bumpy floor)
		return
	if hamlet.has("clear") and p.distance_to(hamlet["clear"][0]) < float(hamlet["clear"][1]) \
			and str(Props3D.info(kind).get("group", "")) in ["tree", "bush", "rock"] and not kind.begins_with("crop_") and kind != "log_fallen":
		return  # [hamlet] no trees, bushes or boulders in the farmstead
	var a := yaw if not is_nan(yaw) else r.randf() * TAU
	var s3 := sc3 if sc3 != Vector3.ZERO else Vector3(sc, sc, sc)
	var gy := hill_h(x, z)
	if lay_h(x, z) < -0.12 and not kind.begins_with("plot") and not kind.begins_with("decal") and kind not in ["reeds", "rock_s", "rock_m", "boat", "landing_craft"] \
			and not (_held_ridge and not lay_wet(x, z)):
		return  # nothing stands in the river or a pond (reeds and stones may; below a held ridge the dry low ground is land)
	# (sunk a little to sit in the ground; the thin gear lying flat only a hair: props/gear.py)
	var sink := 0.0 if kind.begins_with("plot") else (0.004 if kind.contains("_down") else 0.03 * s3.y)
	var tr := Transform3D(Basis(Vector3.UP, a).scaled(s3), Vector3(x, gy - sink, z))
	if not _pend.has(kind):
		_pend[kind] = []
	_pend[kind].append([tr, Color(tint.r, tint.g, tint.b, r.randf())])
	if SOLID_KINDS.has(kind.get_slice("@", 0)):  # [solids] the fight walks round it (BattleSim.add_solids)
		var sz: Array = Props3D.info(kind).get("size", [1.0, 1.0, 1.0])
		solids.append([p, Vector2(float(sz[0]) * s3.x, float(sz[2]) * s3.z) * (0.5 * U * SOLID_K), a])


## [solids] The props a man can't stand in or walk through (by kind, any era's variant): buildings whole or ruined,
## walls, towers, tents, a well, siege engines. Low or scattered things (fences, stakes, sandbags, carts, crates,
## wire, trees, rocks) stay open ground, as before.
const SOLID_KINDS := ["bld_farm", "bld_farm_dmg", "bld_hall", "bld_house", "bld_house_dmg", "ruin_house", "ruin_farm",
	"ruin_hall", "ruin_corner", "ruin_wall", "fortwall", "tower", "wall_tower", "wall_stone", "palisade", "gabions",
	"energy_wall", "pylon", "bunker", "tent", "tent_camp", "tent_round", "command_tent", "well", "siege"]
const SOLID_K := 0.85  # of a prop's bounding box (its eaves, rubble and guy ropes stand a little wider than its body)
var solids: Array = []  # [solids] this battlefield's footprints: [centre (sim px), half extents, yaw]


## [layouts] The added battlefields' own dressing (battlefields.json scenarios; their ground rules are FieldFeatures'):
## - burning_village: its houses across no-man's land (the era's, most damaged and burning, a few gutted), fences,
##   haystacks and wrecked carts between them;
## - bridge_hold: the bridge over the river (stone, or timber in the early and wooded lands), reeds along the banks;
## - forest_ambush: the woods packed tight down both flanks, fallen trunks and stumps;
## - trench_line: sandbags along the trenches' lips, wire and traps before them, a shattered treeline behind the enemy;
## - castle_siege: your siege camp (engines, ladders, tents) and the burning gatehouse (the wall is the stage's fort).
func _dress_layout(rng: RandomNumberGenerator) -> void:
	var sc := str(battlefield.get("scenario", ""))
	var cx := map.col_x((map.c_min + map.c_max) / 2.0)
	match sc:
		"burning_village":
			var kinds: Array = []
			for k in ["bld_house_dmg", "bld_farm_dmg", "bld_house_dmg", "bld_house"]:
				if bera != "" and Props3D.has(k + "@" + bera):
					kinds.append(k + "@" + bera)
			if kinds.is_empty():
				kinds = ["ruin_house", "ruin_farm"]
			for h in feat.houses:
				var p := Vector2(h.x, h.y)
				var kind: String = kinds[rng.randi() % kinds.size()] if rng.randf() > 0.2 else BattleEra.kind("ruin_house", bera)
				_put(kind, p, rng.randf_range(0.95, 1.1), Color.WHITE, rng, float(rng.randi() % 4) * PI * 0.5 + rng.randf_range(-0.15, 0.15))
				_put("scorch", p, h.z / U * 0.7, Color.WHITE, rng)
				if rng.randf() < 0.75:
					_put("fire_big", p + Vector2(rng.randf_range(-8, 8), rng.randf_range(-8, 8)), rng.randf_range(0.9, 1.15), Color.WHITE, rng)
				for k in 3:
					var q: Vector2 = p + Vector2.RIGHT.rotated(rng.randf() * TAU) * (float(h.z) + rng.randf_range(4.0, 16.0))
					_put(["fence", "haystack", "cart_wreck", "barrel_pile", "woodpile", "fence"][rng.randi() % 6], q, 1.0, Color.WHITE, rng)
		"bridge_hold":
			if feat.water_y >= 0.0:
				var kind := "bridge_timber" if bera in ["campfire", "troy"] or biome in ["jungle", "forest", "pine", "marsh"] else "bridge_stone"
				var x := cx / U
				var z := feat.water_y / U
				var yb := (hill_h(x, z - 3.6) + hill_h(x, z + 3.6)) * 0.5  # (the banks' height: the deck runs level over the water)
				if not _pend.has(kind):
					_pend[kind] = []
				_pend[kind].append([Transform3D(Basis(), Vector3(x, yb - 0.05, z)), Color(1, 1, 1, rng.randf())])
				for k in 24:
					var rx := cx + rng.randf_range(-1.0, 1.0) * (play_rect.size.x * U * 0.5)
					if absf(rx - cx) < 2.0 * U:
						continue
					_put("reeds", Vector2(rx, feat.water_y + (-1.0 if k % 2 else 1.0) * feat.water_hw * rng.randf_range(0.8, 1.2)), rng.randf_range(0.8, 1.2), Color.WHITE, rng)
		"forest_ambush":
			var trees: Dictionary = Terrain3D.BIOMES[biome]["trees"]
			if not trees.is_empty():
				for w in feat.woods:
					for k in 7:
						var p: Vector2 = Vector2(w.x, w.y) + Vector2.RIGHT.rotated(rng.randf() * TAU) * sqrt(rng.randf()) * float(w.z)
						_put(_pick(trees, rng), p, rng.randf_range(0.9, 1.3), Color.WHITE, rng)
					_put("log_fallen" if rng.randf() < 0.5 else "stump", Vector2(w.x, w.y) + Vector2(rng.randf_range(-w.z, w.z) * 0.6, rng.randf_range(-w.z, w.z) * 0.6), 1.0, Color.WHITE, rng)
		"trench_line":
			for t in feat.trenches:
				var a: Vector2 = t[0]
				var b: Vector2 = t[1]
				var d := (b - a)
				var yaw := -atan2(d.y, d.x)
				var n := maxi(1, int(d.length() / (1.6 * U)))
				for i in n:
					var p := a.lerp(b, (float(i) + 0.5) / float(n))
					_put("sandbags", p + Vector2(0, -0.95 * U), 1.0, Color.WHITE, rng, yaw + rng.randf_range(-0.08, 0.08))
					if i % 2 == 0:
						_put("barbed_wire", p + Vector2(0, -2.6 * U), 1.0, Color.WHITE, rng, yaw + rng.randf_range(-0.2, 0.2))
					if i % 3 == 1 and era == "modern":
						_put("tank_trap", p + Vector2(rng.randf_range(-10, 10), -3.8 * U), 1.0, Color.WHITE, rng)
			var nml := Rect2(Vector2(play_rect.position.x * U, map.enemy_front + 20.0), Vector2(play_rect.size.x * U, map.field_px - map.enemy_front - 60.0))
			for k in 18:
				_put("crater", nml.position + Vector2(rng.randf() * nml.size.x, rng.randf() * nml.size.y), rng.randf_range(0.6, 1.0), Color.WHITE, rng)
			for k in 16:  # the shattered treeline behind the enemy
				_put("burnt_tree" if k % 3 else "dead_a", Vector2(play_rect.position.x * U + rng.randf() * play_rect.size.x * U, maxf(4.0, map.top_pad - rng.randf_range(40.0, 110.0))),
					rng.randf_range(0.8, 1.2), Color.WHITE, rng)
		"castle_siege":
			var zw := maxf(10.0, map.top_pad - 20.0)
			var gate := 2.4 * U
			for sd in [-1.0, 1.0]:  # the gatehouse burns
				_put("fire_big", Vector2(cx + sd * gate * 0.6, zw + 6.0), rng.randf_range(1.0, 1.2), Color.WHITE, rng)
				_put("scorch", Vector2(cx + sd * gate * 0.5, zw + 14.0), 1.0, Color.WHITE, rng)
			var bx0 := map.col_x(map.c_min) - map.colw * 0.6
			var bx1 := map.col_x(map.c_max) + map.colw * 0.6
			for k in 8:  # ladders and rubble at the wall's foot
				var x := lerpf(bx0, bx1, rng.randf())
				if absf(x - cx) < gate:
					continue
				_put("ladder", Vector2(x, zw + rng.randf_range(16.0, 40.0)), 1.0, Color.WHITE, rng, rng.randf_range(-0.4, 0.4))
				_put(["rock_m", "rock_flat", "ruin_wall"][rng.randi() % 3], Vector2(x + rng.randf_range(-20, 20), zw + rng.randf_range(10.0, 30.0)), rng.randf_range(0.6, 0.9), Color.WHITE, rng)
			var mine_c := Color(0.25, 0.38, 0.74)
			for sd in [-1.0, 1.0]:  # the siege camp: engines on your flanks, facing the wall
				var x := (bx0 - map.colw * 0.6) if sd < 0.0 else (bx1 + map.colw * 0.6)
				for k in 2:
					var p := Vector2(x + sd * k * 1.8 * U, map.field_px - map.rowh * (0.5 + k))
					if bera != "" and Props3D.has("siege@" + bera):
						_put("siege@" + bera, p, 1.0, mine_c, rng, PI + rng.randf_range(-0.15, 0.15))
					_put("tent", p + Vector2(sd * 2.4 * U, 1.6 * U), 1.0, mine_c, rng, rng.randf_range(-0.3, 0.3))


## [maps] The scene's landmark buildings (battlefields.json "landmarks", recipes in its "landmarks" table: the walled
## farm, a stone wall along their line, a keep's towers, siege lines, war camps, grass fires...), from the props we have,
## in the era's own style where there is one. Off the fighting lanes, except a low wall or stakes along their front.
func _dress_landmarks(rng: RandomNumberGenerator) -> void:
	var L: Array = battlefield.get("landmarks", [])
	if L.is_empty():
		return
	var R := Terrain3D.landmarks()
	var cx := map.col_x((map.c_min + map.c_max) / 2.0)
	var lane_hw := map.colw * map.cols * 0.5
	var mid_z := (map.enemy_front + map.field_px) * 0.5
	var at := {"rear": Vector2(cx, map.top_pad - 26.0), "front": Vector2(cx, map.enemy_front + 26.0),
		"mid": Vector2(cx, mid_z), "flank_l": Vector2(cx - lane_hw - 3.0 * U, mid_z), "flank_r": Vector2(cx + lane_hw + 3.0 * U, mid_z),
		"home": Vector2(cx, map.march_y + 70.0)}
	for lm in L:
		for P in R.get(str(lm), []):
			var kind := Terrain3D.landmark_prop(str(P[0]), bera)
			if kind == "":
				continue
			var where := str(P[1])
			var n := int(P[2])
			var a: Vector2 = at.get(where, at["rear"])
			for k in n:
				var p := a
				match where:
					"front", "rear", "home":
						var spread := (lane_hw * 2.2) if where == "front" else lane_hw * 1.6
						p.x += lerpf(-spread, spread, (k + 0.5) / float(n)) + rng.randf_range(-6.0, 6.0)
						p.y += rng.randf_range(-6.0, 6.0)
					"mid":
						var sd := -1.0 if k % 2 == 0 else 1.0  # off the lanes, either side
						p.x += sd * (lane_hw + rng.randf_range(0.5, 2.5) * U)
						p.y += rng.randf_range(-3.0, 3.0) * U
					_:
						p += Vector2(rng.randf_range(-2.2, 2.2), rng.randf_range(-2.6, 2.6)) * U
				_put(kind, p, 1.0, Color.WHITE, rng, rng.randf_range(-0.2, 0.2) if kind.begins_with("wall") or kind == "stakes" else NAN)


## The scenario's set dressing: the fortification behind the enemy's line (stone curtain walls and towers, a palisade,
## gabions, trenches, bunkers, force fences: the gate stays open over the main lane), boats in the surf on a beach,
## rock walls down a pass, gutted buildings round a ruined city, outcrops on a mesa's faces.
func _dress_scenario(rng: RandomNumberGenerator) -> void:
	var sc := str(battlefield.get("scenario", "open_plain"))
	var fort := str(battlefield.get("fort", ""))
	var B: Dictionary = Terrain3D.BIOMES[biome]
	var rt := Color.html(str(B["stone"]))
	var px0 := play_rect.position.x * U
	var px1 := play_rect.end.x * U
	var cx := map.col_x((map.c_min + map.c_max) / 2.0)
	var Fe: Dictionary = db.deck_f[wave_info["army"]]
	var fc: Array = Fe["colors"][0]
	var foe_c := Color8(int(fc[0]), int(fc[1]), int(fc[2])).lightened(0.15)
	var zw := maxf(10.0, map.top_pad - 20.0)  # the wall line, just behind the enemy's rear rank
	var gate := 2.4 * U  # half the gate's width
	if fort != "":
		var seg: float = {"stone": 3.0, "palisade": 2.95, "earthwork": 2.85, "trench": 1.95, "bunker": 1.95, "energy": 3.25}[fort] * U
		var kind: String = {"stone": "wall_stone", "palisade": "palisade", "earthwork": "gabions", "trench": "sandbags",
			"bunker": "sandbags", "energy": "energy_wall"}[fort]
		var wall_c := rt.lerp(Color(0.86, 0.82, 0.74), 0.35) if fort == "stone" else foe_c
		if fort in ["trench", "bunker"]:
			wall_c = Color.WHITE
		# [era props] the era's own fortification set (Troy's Cyclopean blocks ... the future's energy fences)
		var etower := ""
		if bera != "" and Props3D.has("fortwall@" + bera):
			kind = "fortwall@" + bera
			seg = 3.05 * U
			wall_c = foe_c  # (only the shields and flags on it are recoloured)
			etower = "tower@" + bera
		# [/era props]
		var x := px0 - 10.0 * U
		var n := 0
		while x < px1 + 10.0 * U:
			var mid := x + seg * 0.5
			if absf(mid - cx) > gate:
				_put(kind, Vector2(mid, zw + (rng.randf_range(-2.0, 2.0) if fort in ["trench", "bunker"] else 0.0)), 1.0, wall_c, rng,
					rng.randf_range(-0.03, 0.03) if fort != "trench" else rng.randf_range(-0.12, 0.12))
				n += 1
				if (fort == "stone" or etower != "") and n % 4 == 0:
					_put(etower if etower != "" else "wall_tower", Vector2(mid, zw - 6.0), 1.0, wall_c, rng, 0.0)
					_era_searchlight(Vector2(mid, zw - 6.0), n)
				if fort == "bunker" and n % 5 == 2:
					_put("bunker", Vector2(mid, zw - 14.0), 1.0, Color.WHITE, rng, 0.0)
			x += seg
		# the gate: towers (or posts) either side, the army's banners over it
		for sd in [-1.0, 1.0]:
			var gp := Vector2(cx + sd * (gate + 0.6 * U), zw - 4.0)
			if etower != "":
				_put(etower, gp, 1.05, wall_c, rng, 0.0)
				_era_searchlight(gp, int(sd + 2.0))
			else:
				match fort:
					"stone":
						_put("wall_tower", gp, 1.05, wall_c, rng, 0.0)
					"energy":
						_put("pylon", gp, 1.0, Color.WHITE, rng, 0.0)
					"trench", "bunker":
						_put("sandbags", gp + Vector2(0, 8.0), 1.0, Color.WHITE, rng, sd * 0.5)
					_:
						_put("torch_post", gp, 1.0, Color.WHITE, rng, 0.0)
			_put("banner", gp + Vector2(sd * 10.0, 10.0), 1.1, foe_c, rng, 0.0)
		if fort in ["trench", "bunker"]:
			# wire and traps on the flanks of no-man's land (the lanes stay clear)
			for k in 14:
				var side := -1.0 if k % 2 == 0 else 1.0
				var wx := cx + side * rng.randf_range(map.colw * (map.cols * 0.5 + 0.5), (px1 - px0) * 0.5)
				var wz := rng.randf_range(map.enemy_front + 20.0, map.field_px - 50.0)
				_put("barbed_wire" if k % 3 != 0 else "tank_trap", Vector2(wx, wz), 1.0, Color.WHITE, rng, rng.randf_range(-0.3, 0.3))
				_put("mud", Vector2(wx + rng.randf_range(-20, 20), wz + rng.randf_range(-10, 10)), 1.0, Color.WHITE, rng)
	match sc:
		"beach_landing":
			# boats run up on the left flank's surf, a few more in the shallows behind your camp
			var hull := "landing_craft" if era in ["modern", "future"] else "boat"
			for k in 6:
				var bz := lerpf(map.enemy_front + 60.0, map.march_y + 40.0, k / 5.0) + rng.randf_range(-12, 12)
				_put(hull, Vector2(px0 + rng.randf_range(0.6, 1.6) * U, bz), 1.0, Color.WHITE, rng, PI * 0.5 + rng.randf_range(-0.3, 0.3))
			for k in 8:
				var tp := Vector2(rng.randf_range(px0 + 3.0 * U, px1 - U), rng.randf_range(map.enemy_front + 90.0, map.field_px - 30.0))
				if absf(tp.x - cx) < map.colw * map.cols * 0.5:
					continue
				_put("tank_trap" if era == "modern" else "stakes", tp, 1.0, Color.WHITE, rng)
			for k in 30:
				_put("rock_s" if k % 3 else "puddle", Vector2(rng.randf_range(px0, px1), rng.randf_range(map.field_px - 80.0, map.march_y + 60.0)), 1.0, rt, rng)
		"mountain_pass":
			var cl: Array = B["cliffs"]
			for k in 26:
				var side := -1.0 if k % 2 == 0 else 1.0
				var ex := (px0 - rng.randf_range(0.5, 3.0) * U) if side < 0.0 else (px1 + rng.randf_range(0.5, 3.0) * U)
				_put(cl[rng.randi() % cl.size()], Vector2(ex, rng.randf_range(-20.0, map.march_y + 60.0)), rng.randf_range(1.0, 1.7), rt.darkened(rng.randf() * 0.2), rng)
		"plateau":
			var z0 := (map.enemy_front / U + 1.2 + float(battlefield.get("rise", 3.0)) * 0.8) * U
			for k in 14:
				var ox := rng.randf_range(px0, px1)
				if absf(ox - cx) < 5.0 * U:
					continue
				_put("cliff_a" if k % 2 else "rock_l", Vector2(ox, z0 + rng.randf_range(-6, 6)), rng.randf_range(0.9, 1.3), rt.darkened(rng.randf() * 0.2), rng)
		"ruined_city":
			var tints := [Color(0.66, 0.63, 0.58), Color(0.7, 0.45, 0.36), Color(0.58, 0.6, 0.64)]
			for k in 30:
				var rp := Vector2.ZERO
				if k % 3 == 0:
					rp = Vector2(rng.randf_range(px0 - 6.0 * U, px1 + 6.0 * U), rng.randf_range(-40.0, zw))
				else:
					var side := -1.0 if k % 2 == 0 else 1.0
					var off := rng.randf_range(map.colw * (map.cols * 0.5 + 1.0), (px1 - px0) * 0.5 + 6.0 * U)
					rp = Vector2(cx + side * off, rng.randf_range(0.0, map.march_y))
				_put("ruin_corner" if rng.randf() < 0.4 else "ruin_wall", rp, rng.randf_range(0.9, 1.2), tints[rng.randi() % 3], rng,
					rng.randf_range(-0.4, 0.4) + (PI * 0.5 if rng.randf() < 0.3 else 0.0))
			for k in 50:
				_put(["rock_s", "rock_m", "scrap", "rock_s"][k % 4], Vector2(rng.randf_range(px0, px1), rng.randf_range(0.0, map.march_y)), 1.0, tints[k % 3], rng)
			for k in 8:
				_put("burnt_tree", Vector2(rng.randf_range(px0 - 4.0 * U, px1 + 4.0 * U), rng.randf_range(-30.0, map.march_y)), 1.0, Color.WHITE, rng)


## [ruins] Battle-damaged buildings in the era's style (design/models3d/props/ruins.py): farms on the plains, a burning
## hamlet by a ford, gutted halls by a fortress or a dead city (data/deck/battlefields.json "ruins", scaled by the biome;
## a pass or a beach gets a pair of houses). Two to four of them, a size up, stand hard by the ends of the lines, where
## the planning and fight cameras see them: level with the enemy's front (the fight's backdrop), beside your own line (the
## planner's flanks), then beside no-man's land, on alternate flanks; never on your board or on their formation, clear of
## the woods, hedges, outcrops, fields and road, and of each other.
## A burning one has the era's fire in it. Fewer on the Medium and Low graphics presets (Low: Auto on a phone).
## Its own random stream, so the rest of the dressing stays as it was.
func _dress_ruins(seed_: int) -> void:
	if bera == "":
		return
	var R := Terrain3D.ruins(str(battlefield.get("scenario", "open_plain")), biome)
	if R.is_empty():
		R = {"house": 2.0, "farm": 0.0, "hall": 0.0, "burning": 0.3}
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_ ^ 0x52a1
	# what stands: the scenario's mix, two to four in all (2 on Low, 3 on Medium)
	var kinds: Array = []
	for kind in ["hall", "house", "farm"]:
		if Props3D.has(BattleEra.kind("ruin_" + kind, bera)):
			for i in int(roundf(float(R.get(kind, 0.0)))):
				kinds.append(kind)
	if kinds.is_empty():
		if not Props3D.has(BattleEra.kind("ruin_house", bera)):
			return
		kinds = ["house"]
	var n := clampi(kinds.size(), 2, 4)
	# the open ground off each flank: from the valley's edge to the board's (and the enemy formation's) side
	var px0 := play_rect.position.x * U
	var px1 := play_rect.end.x * U
	var bx0 := map.col_x(map.c_min) - map.colw * 0.6
	var bx1 := map.col_x(map.c_max) + map.colw * 0.6
	# the bands along the field, nearest the fight first: beside no-man's land, beside their line, beside yours
	var bands := [Vector2(map.enemy_front - map.rowh * 0.5, map.enemy_front + 90.0), Vector2(map.field_px, map.row_y(map.rows - 1)),
		Vector2(map.enemy_front + 90.0, map.field_px - 30.0)]
	var placed: Array = (hamlet.get("taken", []) as Array).duplicate()  # [sim point, radius] (the hamlet's houses too)
	var side := -1.0 if rng.randf() < 0.5 else 1.0
	if not hamlet.is_empty():
		side = -float(hamlet["side"])  # the ruins start on the other flank
		n = mini(n, 3)
	for i in n:
		var kind: String = kinds[(i * 2 + rng.randi()) % kinds.size()] if i > 0 else kinds[rng.randi() % kinds.size()]
		var k := BattleEra.kind("ruin_" + kind, bera)
		var sz: Array = Props3D.info(k).get("size", [3.0, 2.0, 3.0])
		var foot := maxf(float(sz[0]), float(sz[2])) * U  # the footprint's long side (sim px)
		var room := (bx0 - px0) - 8.0  # the flank's width
		var sc := clampf(room * 0.85 / foot, 1.0, rng.randf_range(1.45, 1.75))
		var rad := 0.5 * foot * sc * 0.85  # (the rubble's edge may overlap a little)
		var band: Vector2 = bands[i % bands.size()] if i < 2 else bands[(i + 1) % bands.size()]
		var done := false
		for attempt in 24:
			var sd := side if attempt < 12 else -side
			# hugging the lines' ends (the cameras frame the lines), a little further out when that spot is taken
			var out := rad * 0.75 + rng.randf_range(0.0, 0.25 + attempt * 0.04) * maxf(0.0, room - rad * 1.8)
			var x := bx0 - out if sd < 0.0 else bx1 + out
			var b: Vector2 = band if attempt < 16 else bands[attempt % bands.size()]
			var p := Vector2(x, rng.randf_range(b.x, maxf(b.x, b.y)))
			if not _ruin_free(p, rad, placed):
				continue
			placed.append([p, rad])
			# square to the field (a little askew), so a gable or a broken wall faces the armies
			var yaw := float(rng.randi() % 4) * PI * 0.5 + rng.randf_range(-0.25, 0.25)
			_put(k, p, sc, Color.WHITE, rng, yaw)
			_put("scorch", p + Vector2(rng.randf_range(-8, 8), rng.randf_range(-8, 8)), rad / U * 0.6, Color.WHITE, rng)
			if rng.randf() < float(R.get("burning", 0.0)):
				# still burning: the era's fire in the shell, its flames standing up out of it (FireFX: no extra light)
				var f := Vector2(rng.randf_range(-0.3, 0.3), rng.randf_range(-0.3, 0.3)) * rad
				_put("fire_big", p + f, rng.randf_range(0.9, 1.15), Color.WHITE, rng)
				_house_fire(p + f * 0.5, k, sc, rng.randf())
				if kind != "farm" and rng.randf() < 0.5:
					_put("campfire", p - f * 1.4, rng.randf_range(0.8, 1.0), Color.WHITE, rng)
			done = true
			break
		if done:
			side = -side  # the next one on the other flank


## [hamlet] The farmstead beside the field: 3 to 6 of the Town's buildings in the era's style (props/village.py: whole,
## a few lightly damaged or burning where the scenario's ruins burn), round a trampled yard with a well, haystacks, a
## woodpile, a cart and barrels, fenced crop rows and a field wall out on the flank, and tracks to your camp and the
## enemy's rear. It stands on the open flank just off the front of your line, so the planner's frame and the fight
## camera catch it, never on the board, the enemy's formation or a lane. Planned before the ground is built (its yard
## and tracks are the ground's own colours), dressed with the rest of the props. {} when the era has no buildings.
func _plan_hamlet() -> Dictionary:
	if bera == "" or not Props3D.has("bld_house@" + bera):
		return {}
	var rng := RandomNumberGenerator.new()
	rng.seed = map.w * 7151 + map.h * 37 + _stage()
	var bx0 := map.col_x(map.c_min) - map.colw * 0.6
	var bx1 := map.col_x(map.c_max) + map.colw * 0.6
	var px0 := play_rect.position.x * U
	var px1 := play_rect.end.x * U
	var sd := -1.0 if rng.randf() < 0.5 else 1.0
	if (bx0 - px0) < 9.0 * U and (px1 - bx1) > (bx0 - px0):
		sd = 1.0
	elif (px1 - bx1) < 9.0 * U and (bx0 - px0) > (px1 - bx1):
		sd = -1.0
	var edge := bx0 if sd < 0.0 else bx1
	var o := Vector2(edge + sd * 3.5 * U, map.field_px - map.rowh * 0.4)  # the yard's middle (sim px)
	# slots in world units: (outward from the field, toward the enemy)
	var at := func(u: float, f: float) -> Vector2: return o + Vector2(sd * u, -f) * U
	var R := Terrain3D.ruins(str(battlefield.get("scenario", "open_plain")), biome)
	var burn := float(R.get("burning", 0.25)) if not R.is_empty() else 0.25
	var n := 6
	var slots := [[1.2, 0.2, "farm"], [-1.0, 3.7, "house"], [3.6, 3.6, "house"], [-0.8, -3.7, "house"], [3.9, -3.4, "hall"],
		[1.4, 7.2, "house"]]
	var items: Array = []  # [kind, sim point, yaw, scale]
	var taken: Array = []  # [sim point, radius]
	var fires: Array = []
	for i in mini(n, slots.size()):
		var s: Array = slots[i]
		var kind := "bld_%s@%s" % [s[2], bera]
		var r := rng.randf()
		if s[2] != "hall" and r < burn * 0.45:
			kind = "bld_%s_dmg@%s" % [s[2], bera]
			if rng.randf() < 0.6:
				fires.append(at.call(float(s[0]) + rng.randf_range(-0.5, 0.5), float(s[1]) + rng.randf_range(-0.5, 0.5)))
		elif s[2] == "house" and r > 1.0 - burn * 0.25:
			kind = BattleEra.kind("ruin_house", bera)  # one burnt out
		if not Props3D.has(kind):
			continue
		var sz: Array = Props3D.info(kind).get("size", [3.0, 2.0, 3.0])
		var p: Vector2 = at.call(float(s[0]), float(s[1]))
		var rad := 0.5 * maxf(float(sz[0]), float(sz[2])) * U * 1.05
		if not _ruin_free(p, rad * 0.8, taken, false):
			continue
		taken.append([p, rad])
		items.append([kind, p, float(rng.randi() % 4) * PI * 0.5 + rng.randf_range(-0.12, 0.12), rng.randf_range(1.05, 1.15)])
	if items.is_empty():
		return {}
	# the yard's life: a well, haystacks, a woodpile, a cart, barrels
	for e in [["well", 1.0, 2.0], ["haystack", 3.0, -0.9], ["haystack", 3.4, 0.9], ["woodpile", -0.4, 1.6],
			["cart", 0.6, -1.9], ["barrel_pile", -0.2, -1.2], ["haystack", 5.2, 1.8]]:
		var p: Vector2 = at.call(float(e[1]) + rng.randf_range(-0.3, 0.3), float(e[2]) + rng.randf_range(-0.3, 0.3))
		if _ruin_free(p, 0.6 * U, taken, false):
			items.append([e[0], p, rng.randf() * TAU, rng.randf_range(0.9, 1.1)])
	# out on the flank: crop rows (ripe and green), fenced on the inside, a dry-stone wall along the outside
	var crops := "crop_green" if biome in ["jungle", "marsh", "forest"] else "crop_rows"
	if biome not in ["frost", "mars", "alien", "wasteland"]:
		for j in 3:
			var f := (j - 1) * 2.6
			items.append([crops if j != 1 else "crop_rows", at.call(7.2, f), PI * 0.5, 1.0])
		for j in 3:
			var f := (j - 1) * 2.7
			items.append(["fence", at.call(5.6, f), PI * 0.5 + rng.randf_range(-0.04, 0.04), 1.0])
			items.append(["wall_field", at.call(8.9, f), PI * 0.5 + rng.randf_range(-0.04, 0.04), 1.0])
	# the tracks: to your camp's flank and up the side of the field to the enemy's rear
	var mid := o / U
	var paths := [[mid, Vector2(edge + sd * 1.0 * U, map.march_y + 30.0) / U, 0.38],
		[mid, Vector2(edge + sd * 2.0 * U, map.enemy_front) / U, 0.38],
		[Vector2(edge + sd * 2.0 * U, map.enemy_front) / U, Vector2(edge + sd * 2.6 * U, map.top_pad - 30.0) / U, 0.38]]
	return {"side": sd, "o": o, "items": items, "taken": taken, "fires": fires, "paths": paths,
		"yards": [[at.call(1.2, 0.6) / U, 3.8]], "clear": [o, 7.5 * U]}


## [hamlet] Stand the planned farmstead (_plan_hamlet) on the ground; the burning houses get the era's fire.
func _dress_hamlet() -> void:
	if hamlet.is_empty():
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = map.w * 313 + map.h
	for it in hamlet["items"]:
		_put(str(it[0]), it[1], float(it[3]), Color.WHITE, rng, float(it[2]))
	for f in hamlet["fires"]:
		_put("fire_big", f, rng.randf_range(0.85, 1.05), Color.WHITE, rng)
		# the house it burns in (the nearest damaged one): its flames up through the roof
		var best: Array = []
		for it in hamlet["items"]:
			if str(it[0]).contains("_dmg") and (best.is_empty() or (it[1] as Vector2).distance_to(f) < (best[1] as Vector2).distance_to(f)):
				best = it
		if not best.is_empty():
			_house_fire(f, str(best[0]), float(best[3]), rng.randf())


## A building on fire (a burning ruin or a hamlet's house): tall flames standing up through its roof or its broken
## walls, from a little above the ground (the walls hide the foot) to above the roofline. Drawn with the rest of the
## fires (FireFX), no light of its own; nothing changes in the fight.
func _house_fire(p: Vector2, kind: String, sc: float, phase: float) -> void:
	var I := Props3D.info(kind)
	if I.is_empty():
		return
	var sz: Array = I.get("size", [3.0, 2.0, 3.0])
	var hh := float(I.get("height", 2.0)) * sc
	var x := p.x / U
	var z := p.y / U
	var foot := minf(float(sz[0]), float(sz[2])) * sc
	var h := clampf(hh * 1.15, 1.6, 3.6)
	_house_fires.append([FireFX.site_xform(Vector3(x, hill_h(x, z) + hh * 0.3, z), clampf(foot * 0.16, 0.35, 0.8), h), phase])


## Whether a ruin of radius rad (sim px) may stand at p: on dry ground, off the board and the lanes, clear of the
## field's woods, outcrops, hedges, crop fields and road, and of the ruins already placed.
func _ruin_free(p: Vector2, rad: float, placed: Array, dry := true) -> bool:
	if dry and lay_h(p.x / U, p.y / U) < -0.05:
		return false  # (dry: the ground is built; the hamlet is planned before it and leaves the water to _put)
	for q in placed:
		if p.distance_to(q[0]) < rad + float(q[1]) + 6.0:
			return false
	if feat == null:
		return true
	# off your board (and its camp), and off the enemy's formation itself
	if (feat.keep_out[0] as Rect2).grow(rad * 0.5).has_point(p):
		return false
	var ef := Rect2(Vector2(map.col_x(map.c_min) - map.colw * 0.5, map.top_pad), Vector2(map.col_x(map.c_max) - map.col_x(map.c_min) + map.colw, map.enemy_front - map.top_pad))
	if ef.grow(rad * 0.2).has_point(p):
		return false
	for w in feat.woods + feat.rocks:
		if p.distance_to(Vector2(w.x, w.y)) < rad + float(w.z) * 0.8:
			return false
	for hd in feat.hedges:
		if Geometry2D.get_closest_point_to_segment(p, hd[0], hd[1]).distance_to(p) < rad + 6.0:
			return false
	for f in feat.fields:
		if (f["rect"] as Rect2).grow(rad * 0.7).has_point(p):
			return false
	for k in range(feat.road.size() - 1):
		if Geometry2D.get_closest_point_to_segment(p, feat.road[k], feat.road[k + 1]).distance_to(p) < rad + 12.0:
			return false
	return true


## The river's banks and the ponds' rims: reeds, stones, a few bushes (and snow-capped rocks on ice maps).
func _dress_banks(rng: RandomNumberGenerator) -> void:
	var B: Dictionary = Terrain3D.BIOMES[biome]
	var gt := Color.html(str(B["grass"]))
	var rt := Color.html(str(B["stone"]))
	var pts: Array = []
	if not ter.river.is_empty():
		var w: float = ter.river["w"]
		for i in 90:
			var x := rng.randf_range(-24.0, map.size_px().x / U + 24.0)
			var side := -1.0 if rng.randf() < 0.5 else 1.0
			pts.append(Vector2(x, ter.river_z(x) + side * (w * rng.randf_range(0.75, 1.25))))
	for pd in ter.ponds:
		for i in 10:
			var a := rng.randf() * TAU
			pts.append(Vector2(pd.x, pd.y) + Vector2(cos(a), sin(a)) * pd.z * rng.randf_range(0.8, 1.2))
	for q in pts:
		var r := rng.randf()
		var kind := "reeds" if r < 0.55 and biome not in ["frost", "mars", "alien"] else ("rock_s" if r < 0.8 else "rock_m")
		if r > 0.92:
			kind = "boulder_snow" if biome == "frost" else "bush"
		_put(kind, q * U, rng.randf_range(0.8, 1.3), (gt.darkened(0.1) if kind == "reeds" or kind == "bush" else rt.darkened(rng.randf() * 0.2)), rng)


## A weighted pick from {kind: weight}.
static func _pick(w: Dictionary, rng: RandomNumberGenerator) -> String:
	var tot := 0.0
	for k in w:
		tot += float(w[k])
	var x := rng.randf() * tot
	for k in w:
		x -= float(w[k])
		if x <= 0.0:
			return k
	return w.keys()[0]


## The tall props (trees, walls, towers, ruins, tents) as things the close camera must not pass through (CamProbe):
## a footprint (a row of them along a wall) and a top, from the prop's size and its placement.
func _probe_props(items: Array, sz: Array, kind := "") -> void:
	for it in items:
		var tr: Transform3D = it[0]
		var sc := tr.basis.get_scale()
		var w := float(sz[0]) * sc.x
		var h := float(sz[1]) * sc.y
		var dd := float(sz[2]) * sc.z
		if h < 1.4 or maxf(w, dd) < 0.4:
			continue  # low, or a pole: nothing a lens need avoid
		var ax := (tr.basis.x if w >= dd else tr.basis.z).normalized()
		var ax2 := Vector2(ax.x, ax.z)
		if ax2.length_squared() > 0.0001:
			cam_probe.add_box(tr.origin.x, tr.origin.z, ax2.normalized(), maxf(w, dd) * 0.5, minf(w, dd) * 0.5, tr.origin.y + h, kind, tr.origin.y)
		if minf(w, dd) < 0.4:
			continue  # thin: the lens may pass beside it (the tour's framing still sees it: add_box)
		var lo := minf(w, dd)
		var n := maxi(1, int(round(maxf(w, dd) / lo)))
		var span := maxf(w, dd) - lo
		for k in n:
			var o := ax * (span * ((float(k) / (n - 1)) - 0.5) if n > 1 else 0.0)
			cam_probe.add(tr.origin.x + o.x, tr.origin.z + o.z, lo * 0.42, tr.origin.y + h)


## The lighter presets draw fewer of the scattered props (grass, trees, bushes, rocks, reeds, debris: kinds placed a
## dozen times or more): a share `keep` of them on the field, and of that only `far` out past it, where they are scenery
## only. The battlefield itself is laid out in full on every preset (the fight walks round its buildings, and the seeded
## placement must not depend on how much is drawn); never a building or solid prop (SOLID_KINDS): those always stand.
## Kept by a fixed pattern, so the same field looks the same every time.
static func _thin_props(items: Array, near: Rect2, keep: float, far: float) -> Array:
	var out: Array = []
	var acc := 0.0
	var acc_far := 0.0
	for it in items:
		var o: Vector3 = (it[0] as Transform3D).origin
		if near.has_point(Vector2(o.x, o.z)):
			acc += keep
			if acc >= 1.0:
				acc -= 1.0
				out.append(it)
			continue
		acc_far += keep * far
		if acc_far >= 1.0:
			acc_far -= 1.0
			out.append(it)
	return out


## [solids] The share of a scattered kind the preset draws (_thin_props): Low about half, Medium three quarters (grass
## by the ground's detail level), High all.
const SCATTER_KEEP := [0.5, 0.75, 1.0]
const GRASS_KEEP := [0.34, 0.6, 1.0]


func _scatter_keep(kind: String) -> float:
	if str(Props3D.info(kind).get("group", "")) == "grass":
		var glvl := int(Gfx.k("ground")) if Gfx.K[Gfx.level()].has("ground") else 2
		if Engine.has_meta("ground_detail"):
			glvl = int(Engine.get_meta("ground_detail"))
		return GRASS_KEEP[clampi(glvl, 0, 2)]
	return SCATTER_KEEP[Gfx.level()]


## Build every queued prop: one MultiMesh per kind (shadows from the solid ones when lights are on).
func _flush_props() -> void:
	if not Props3D.available():
		_pend.clear()
		return
	var lights := UIKit.lights_on()
	var keep := float(Gfx.k("props"))
	var near := play_rect.grow(6.0)
	for kind in _pend:
		var I := Props3D.info(kind)
		var sz: Array = I.get("size", [1, 1, 1])
		var share := _scatter_keep(kind)
		if (keep < 1.0 or share < 1.0) and (_pend[kind] as Array).size() >= 12 and not SOLID_KINDS.has(kind.get_slice("@", 0)):
			_pend[kind] = _thin_props(_pend[kind], near, share, keep)
		_probe_props(_pend[kind], sz, kind)
		# shadows only from the bigger props (trees, tents, outcrops): small debris isn't worth a shadow pass
		var big := maxf(float(sz[0]), maxf(float(sz[1]), float(sz[2]))) > 0.9
		var mi := Props3D.multimesh(kind, _pend[kind], lights and big and bool(I.get("shadow", true)))
		if mi:
			props3d.add_child(mi)
	_pend.clear()
	var hf := FireFX.batch(_house_fires)  # the burning buildings' flames (the props' own fires came with them)
	if hf:
		props3d.add_child(hf)
	_house_fires.clear()
	_prop_lamps()  # [era props]


func _gen_stats() -> Dictionary:
	var b: Dictionary = Game.p["bpa"]
	var loadout := Progress.loadout(b)
	var gs := GeneralCtl.gear_stats(db, loadout, db.act["general"])
	gs["hp"] = float(gs["hp"]) * float(B.get("king_hp", 1.0))
	if str(KingLook.ensure(db, b).get("origin", "")) == "oldblood":
		gs["hp"] = float(gs["hp"]) * 1.1
	gs["speed"] = float(gs["speed"]) * float(B.get("king", {}).get("speed", 1.0))
	return gs


## Your troops' models wear the King's colours (KingLook.house_colors): set before any battle model loads; the model
## cache is cleared only when the colours change (the next models load in them).
func _house_colors() -> void:
	var g = get_tree().root.get_node_or_null("Game") if is_inside_tree() else null
	if g == null or not (g.p.get("bpa", {}) is Dictionary):
		return
	var HC := KingLook.house_colors(db, KingLook.ensure(db, g.p["bpa"]))
	if HC != Units3D.house_colors:
		Units3D.house_colors = HC
		Units3D.clear_cache()


func _build_sim() -> void:
	if render:
		render.queue_free()
	if fx:
		fx.release_upright()  # (first: the overlay's draw commands still name its shots' MultiMeshes)
		fx.queue_free()
	var b: Dictionary = Game.p["bpa"]
	_house_colors()
	if sim:
		_retire_sim(sim)  # (released next frame: the effects queued free above still draw it this frame)
	sim = BattleSim.new(db, map.to_sim_map(), run.seed * 1000 + run.wave)
	sim.add_solids(solids)  # [solids]
	sim.line_freeze = true  # [line-ups] while planning, your placed boxes stand still (only the king and his retinue walk)
	if feat_ground.size() == 2:
		sim.ground_k = feat_ground[0]  # [open field] woods, hedges and the road
		sim.ground_def = feat_ground[1]  # cover and the high ground
	_ground_relief()
	bctl = null
	sim.dmg_scale = BATTLE_DMG
	sim.march_y = map.march_y
	var dep := run.deployed()
	var total := 0
	for d in dep:
		total += int(d["troops"])
	var per := maxf(1.0, ceil(float(total) / float(B["cap_ally"])))
	var ret := run.retinue_sid()
	var build := {"squads": [], "doctrine": {}, "mods": {}, "faction": "militia", "ability": "levy"}
	squads.clear()
	# every effect is tallied before the battle: the soldiers spawn with exactly these Attack and Health numbers
	resolved = run.resolve()
	var RS: Dictionary = resolved["stacks"]
	for d in dep:
		var troops := int(d["troops"])
		var R: Dictionary = RS.get(int(d["sid"]), {})
		var fielded := int(R.get("troops", troops))
		var count := clampi(int(ceil(fielded / per)), 1, DeckCards.MAX_TROOPS)  # single digits a plot (a set's extra troops: stronger soldiers)
		var s := DeckCards.sim_squad(db, d["card"], float(fielded) / count, 1.0, R)
		Units3D.tag_squad(db, d["card"], s)
		s["n"] = count
		var si: int = build["squads"].size()
		build["squads"].append(s)
		squads[si] = {"sid": int(d["sid"]), "count": count, "troops": troops, "per": float(fielded) / count, "name": DeckCards.title(db, d["card"]),
			"tile": d["tile"], "card": d["card"]}
	# the general starts the round on his own plot of the grid (behind the gate when he has none)
	run.board.place_king()
	var kpos := sim.free_pt(map.post(run.board.king) if run.board.inside(run.board.king) else map.gate() + Vector2(0, -6))
	sim.setup_army(build, kpos, _gen_stats())
	sim.gen_block_dr = float(db.act["general"]["block_dr"])
	sim.gen_parry = float(db.act["general"]["parry_window"])
	sim.sheet[0] = sim.sheet_index(_king_sprite(), 24)
	# posted squads: a tidy block on their plot; the retinue forms up around the king
	var by_squad := {}
	for i in range(1, sim.n):
		var si := sim.squad[i]
		if not by_squad.has(si):
			by_squad[si] = []
		by_squad[si].append(i)
	var ret_ids: Array = []
	for si in by_squad:
		var ids: Array = by_squad[si]
		var S: Dictionary = squads[si]
		if int(S["sid"]) == ret and ret >= 0:
			ret_ids.append_array(ids)
			continue
		sim.posted[si] = true
		var c := stand_post(S["tile"])  # [open field] its place in its box's formation
		var cols := clampi(int(ceil(sqrt(ids.size() * 1.6))), 1, 7)
		var rws := int(ceil(ids.size() / float(cols)))
		var sx := 6.0
		var sy := 5.0
		var spots: Array = []
		for k in ids.size():
			spots.append(c + Vector2((k % cols - (cols - 1) / 2.0) * sx, (k / cols - (rws - 1) / 2.0) * sy))
		spots = sim.fit_group(spots)  # [solids] clear of any building, the block's shape kept
		for k in ids.size():
			sim.anchor[ids[k]] = spots[k]
			sim.pos[ids[k]] = spots[k]
	# the retinue's formation is laid out around the king only
	var grp := {"front": [], "back": [], "flank": [], "mid": []}
	for key in sim.groups:
		for i in sim.groups[key]:
			if ret_ids.has(i):
				grp[key].append(i)
	sim.groups = grp
	sim._layout(grp)
	sim.fdir = Vector2.UP
	var steppe := str(KingLook.ensure(db, b).get("origin", "")) == "steppe"
	for i in ret_ids:
		sim.pos[i] = sim._unstick(sim.pos[0] + sim.slot[i].rotated(sim.fdir.angle()))
		sim.anchor[i] = sim.pos[i]
		if steppe:
			sim.speed[i] *= 1.1
	gen = GeneralCtl.new()
	gen.setup(sim, db, Progress.loadout(b), str(b.get("gen_class", "warlord")))
	gen.tune(B.get("king", {}))
	gen.auto_attack = bool(Game.p["settings"].get("auto_attack", touch_mode))
	render = UnitRender3D.new()
	UnitRender3D.lod_bias = maxf(UnitRender3D.lod_bias, float(Gfx.k("lod")))  # the lighter levels sooner below High
	if not UIKit.lights_on() or not bool(Gfx.k("shadows")):
		render.unit_shadows = false
	world3d.add_child(render)
	render.setup(sim)
	fx = FxLayer.new()
	fx.sim = sim
	fx.flat = FLAT
	fx.upright = over
	# (the overlay draws the upright things: shots in the air, numbers)
	over.draw.connect(fx._draw_upright.bind(over))
	fx.proj = gs
	fx.proj_k = depth_k
	ground.add_child(fx)
	fx.z_index = 4
	if stains:
		stains.queue_free()
	stains = StainLayer.new()
	stains.flat = FLAT
	stains.z_index = 2
	ground.add_child(stains)
	stains.res = 2.0 if Gfx.level() > Gfx.LOW else 1.5  # (finer than the sim's px: smooth blood up close)
	stains.set_area(map.size_px())  # the ground keeps the battle's blood (painted once into its own texture)
	fx.stains = stains
	# the ground shader lays the blood and the king's marks on itself: the live layer redraws only when its own marks
	# change (_ground_live)
	stains.external = true
	fx.king_external = true
	# (the blood goes straight onto the ground, the stains: nothing flies)
	fx.ground_h = func(p: Vector2) -> float: return Terrain3D.ground_y(p.x / U, p.y / U)
	fx.mote_mesh(world3d, U)  # the shots' smoke, embers and flashes, flown on the GPU
	# the gear the dead drop, lying until the wave ends (FxLayer.death_mark)
	if is_instance_valid(gear):
		gear.queue_free()
	gear = GearLayer.new()
	gear.sim = sim
	gear.U = U
	world3d.add_child(gear)
	fx.gear = gear
	# the card moments (a boss's card shattering, your rare card burning, an elite's torn): on the overlay
	if is_instance_valid(cards_fx):
		cards_fx.queue_free()
	cards_fx = CardMoments.new()
	cards_fx.proj = gs
	cards_fx.proj_k = depth_k
	cards_fx.max_on = 2 if fx.low else CardMoments.MAX_ON
	over.add_child(cards_fx)
	fx.card_sink = _card_moment
	fx.dust_col = dust_col
	fx.set_mote_light(_mote_light)
	var gsm := ground_mesh.material_override as ShaderMaterial
	gsm.set_shader_parameter("stain_tex", stains.texture())
	# the blood is drawn on top of the ground by its own sheets (BloodDecals), not into it
	gsm.set_shader_parameter("stain_on", blood3d == null)
	if blood3d:
		blood3d.reset(stains.texture())
		stains.on_mark = blood3d.mark
	gore = {"full": 1.0, "reduced": 0.45, "off": 0.0}[blood_level()]
	_bkind.clear()
	# [abilities hook] the enemy abilities' 3D effects (scripts/deck/ability_fx.gd), fed by the sim's casts and impacts
	if has_meta("abil_fx") and is_instance_valid(get_meta("abil_fx")):
		(get_meta("abil_fx") as Node).queue_free()
	set_meta("abil_fx", AbilityFx.new().setup(self, sim))
	world3d.add_child(get_meta("abil_fx"))
	# [/abilities hook]
	var BC := KingLook.blood_colors(db, b)
	blood_mine = BC["mine"]
	blood_foe = BC["foe"]
	sq_alive.clear()
	for i in range(1, sim.n):
		if sim.team[i] == 0 and sim.squad[i] >= 0:
			sq_alive[sim.squad[i]] = int(sq_alive.get(sim.squad[i], 0)) + 1
	streak = 0
	grief = 0.0
	if UIKit.lights_on() and light == null:
		light = OmniLight3D.new()
		light.light_color = Color(1.0, 0.85, 0.6)
		light.light_energy = 0.0
		light.omni_range = 9.0
		world3d.add_child(light)
	enemy_soldiers = 0
	spawned = 0
	leaked = 0.0
	boss = -1
	boss_spawned = false
	king_dead = false
	army_lost = false
	_preview_enemy()


func _king_sprite() -> String:
	return KingLook.sprite_key(db, KingLook.ensure(db, Game.p["bpa"]))


## [conditions] The battle's time of day: the stage's own (battlefields.json "tod": bosses fight at dusk or night),
## else (Endless, old data) night for a boss and day otherwise.
func tod_now() -> String:
	var t := str(battlefield.get("tod", ""))
	if t in ["day", "dusk", "night"]:
		return t
	return "night" if run and run.is_boss_wave(run.wave) else "day"


## [conditions] The stage's war condition (battlefields.json "cond"): "", storm, fog, sunset, fires or ash.
func cond_now() -> String:
	return str(battlefield.get("cond", ""))


## [conditions] The battle's time and weather in words, for the wave banner: "at dusk in the rain", "in the dawn fog".
func conditions_text() -> String:
	var w := ""
	if has_meta("weather_fx") and is_instance_valid(get_meta("weather_fx")):
		w = str((get_meta("weather_fx") as WeatherFx).kind)
	var t := {"day": "", "dusk": "at dusk", "night": "at night"}.get(tod_now(), "") as String
	if cond_now() == "sunset":
		t = "at a blood-red sunset"
	elif cond_now() == "fires" and tod_now() == "night":
		t = "at night, by the light of the fires"
	var wt := {"rain": "in the rain", "storm": "in a thunderstorm", "snow": "in the snow", "blizzard": "in a blizzard",
		"fog": "in the dawn fog" if cond_now() == "fog" else "in the fog", "sand": "in a sandstorm", "ash": "under falling ash"}.get(w, "") as String
	return (t + " " + wt).strip_edges()


func _env() -> void:
	var R: Dictionary = db.act["regions"][map.region]
	var tn: Array = R["tint"]
	var tod := tod_now()
	var dark := {"day": 1.0, "dusk": 0.82, "night": 0.62}[tod] as float
	if not UIKit.lights_on():
		dark = lerpf(1.0, dark, 0.5)
	var base := Color(float(tn[0]), float(tn[1]), float(tn[2]))
	canvas_mod.color = base.lerp(Color.WHITE, 0.35)  # the region's tint on the painted ground; light does the rest
	var gt := canvas_mod.color
	if tod != "day" and biome in ["desert", "badlands", "savanna", "steppe", "mars", "wasteland"]:
		# pale sand under a dusk or moonlit sky reads as snow: keep it warm and a shade darker
		gt *= Color(0.86, 0.74, 0.6) if tod == "dusk" else Color(0.72, 0.6, 0.48)
	(ground_mesh.material_override as ShaderMaterial).set_shader_parameter("terrain_tint", gt)
	set_meta("tod", tod)
	_light_3d(tod, dark, base)
	_prop_lamps()  # [era props]
	if world_rect and world_rect.material and state == "plan":
		(world_rect.material as ShaderMaterial).set_shader_parameter("lift", plan_lift())
	if atmos:
		# the battle's weather is 3D (WeatherFx below); the old 2D screen-space snow and rain stay off here (their fixed
		# white pixels read as bright specks over the field)
		atmos.set_weather("clear")
		atmos.set_region(str(db.act["run"]["styles"].get(map.region, "marsh")))
	if light:
		light.light_energy = 0.4 if tod == "day" else 1.6
	# [weather hook] this battle's 3D weather (scripts/deck/weather_fx.gd): eases the light, sky and fog set above
	WeatherFx.attach(self)
	# [/weather hook]


## Sun, sky, fog and firelight for the time of day (day, dusk, night) and the region's tint.
func _light_3d(tod: String, dark: float, tint: Color) -> void:
	var E: Environment = env.environment
	var sky_c := {"day": Color(0.62, 0.72, 0.86), "dusk": Color(0.78, 0.52, 0.42), "night": Color(0.12, 0.14, 0.26)}[tod] as Color
	sky_c = sky_c.lerp(tint, 0.15)
	# a painted sky: dithered gradient, the sun's glow, pixel clouds (the horizon shows in the establishing shot)
	var top_c := {"day": Color(0.3, 0.45, 0.74), "dusk": Color(0.3, 0.26, 0.45), "night": Color(0.04, 0.05, 0.12)}[tod] as Color
	if _mood().has("sky"):  # the stage's mood (battlefields.json): a sky reddened by the fires' smoke
		var am := float(_mood().get("amount", 0.3))
		sky_c = sky_c.lerp(_mood_col("sky"), am)
		top_c = top_c.lerp(_mood_col("sky").darkened(0.55), am * 0.7)
	var sky_mat := ShaderMaterial.new()
	sky_mat.shader = load("res://shaders/battle_sky.gdshader")
	sky_mat.set_shader_parameter("top", top_c.lerp(tint, 0.1))
	sky_mat.set_shader_parameter("horizon", sky_c.lightened(0.08))
	sky_mat.set_shader_parameter("sun_col", {"day": Color(1.0, 0.95, 0.8), "dusk": Color(1.0, 0.62, 0.38), "night": Color(0.7, 0.75, 0.95)}[tod])
	sky_mat.set_shader_parameter("cloud_col", {"day": Color(0.97, 0.97, 1.0), "dusk": Color(1.0, 0.78, 0.66), "night": Color(0.3, 0.32, 0.45)}[tod])
	sky_mat.set_shader_parameter("clouds", 0.75 if dark < 0.9 else 0.5)
	sky_mat.set_shader_parameter("seed", float(map.w * 3 + map.h))
	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_32
	E.sky = sky
	E.background_mode = Environment.BG_SKY
	E.background_color = sky_c
	E.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	E.ambient_light_color = sky_c.lerp(Color(0.5, 0.5, 0.55), 0.4)
	E.ambient_light_energy = {"day": 0.45, "dusk": 0.5, "night": 0.6}[tod]
	if tod == "night":
		E.ambient_light_color = Color(0.36, 0.42, 0.62)  # moonlight: dark, but colours still read
	E.fog_enabled = true
	E.fog_mode = Environment.FOG_MODE_DEPTH
	E.fog_light_color = sky_c
	E.fog_density = 1.0
	E.fog_depth_begin = 45.0
	E.fog_depth_end = 300.0
	E.fog_depth_curve = 1.3
	E.fog_sky_affect = 0.0
	E.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	E.tonemap_exposure = 0.9
	if UIKit.lights_on() and bool(Gfx.k("glow")) and not Engine.has_meta("deck_3d_light"):
		E.glow_enabled = true
		E.glow_intensity = 0.6
		E.glow_bloom = 0.05
		# [era props] at dusk and night the fires, lamps and neon bloom a little more (it still reads as pixels: the
		# glow is computed at the 3D viewport's low resolution, before the pixel-look upscale)
		E.glow_hdr_threshold = {"day": 1.0, "dusk": 0.9, "night": 0.8}[tod]
		E.glow_intensity = {"day": 0.6, "dusk": 0.75, "night": 0.85}[tod]
		E.glow_bloom = {"day": 0.05, "dusk": 0.07, "night": 0.09}[tod]
	sun.rotation = Vector3(deg_to_rad({"day": -55.0, "dusk": -22.0, "night": -40.0}[tod]), deg_to_rad(-35.0), 0.0)
	sun.light_color = {"day": Color(1.0, 0.95, 0.85), "dusk": Color(1.0, 0.68, 0.45), "night": Color(0.55, 0.62, 0.95)}[tod]
	sun.light_energy = {"day": 0.72, "dusk": 0.6, "night": 0.42}[tod] * lerpf(1.0, dark, 0.3)
	_mote_light = {"day": Color(1, 1, 1), "dusk": Color(0.85, 0.7, 0.6), "night": Color(0.45, 0.5, 0.7)}[tod]
	if fx:
		fx.set_mote_light(_mote_light)
	# dusk and night: the moon fills the faces turned to the camera (it looks north), a cold rim edges the silhouettes
	fill.rotation = Vector3(deg_to_rad(-35.0), 0.0, 0.0)          # from behind the camera (south), shining north
	fill.light_color = Color(0.62, 0.7, 1.0)
	fill.light_energy = {"day": 0.0, "dusk": 0.18, "night": 0.34}[tod]
	fill.visible = tod != "day"
	rim.rotation = Vector3(deg_to_rad(-20.0), PI, 0.0)            # from beyond the enemy, shining south
	rim.light_color = Color(0.7, 0.8, 1.0)
	rim.light_energy = {"day": 0.0, "dusk": 0.22, "night": 0.4}[tod]
	rim.visible = tod != "day"
	# the backdrop: lit from the sun's side, hazed toward the horizon, darker at dusk and night
	var to_sun := sun.transform.basis.z
	var shade: float = {"day": 1.0, "dusk": 0.78, "night": 0.42}[tod]
	for rg in ridges:
		var m: ShaderMaterial = rg[0]
		m.set_shader_parameter("haze", sky_c.lightened(0.05))
		m.set_shader_parameter("col", (rg[1] as Color).lerp(tint, 0.1) * Color(shade, shade, shade))
		m.set_shader_parameter("snow_col", Color(0.93, 0.95, 1.0) * (sun.light_color * 0.5 + Color(0.5, 0.5, 0.5)) * Color(shade, shade, shade))
		m.set_shader_parameter("sun_x", 1.0 if to_sun.dot(rg[2]) >= 0.0 else -1.0)
	for k in torches.size():
		var lt: OmniLight3D = torches[k]
		lt.light_energy = {"day": 0.0, "dusk": 0.8, "night": 1.6}[tod]
		# unlit torches cost as much as lit ones; a phone lights two (each light is a pass per mesh it reaches)
		lt.visible = tod != "day" and UIKit.lights_on() and (k < 2 or Gfx.level() == Gfx.HIGH)


## Frame the whole field, from the enemy's banners to the camp, inside `view_rect` (screen space).
## all = true frames the whole field; otherwise your grid plus the enemy's front ranks, so the board gets the space.
func fit_plan_camera(all := false) -> void:
	var top := maxf(0.0, map.top_pad - 30.0)
	var bottom := map.march_y + 70.0
	var x0 := map.flank_x(true) - map.colw
	var x1 := map.flank_x(false) + map.colw
	if not all:
		# close on your placing area: every plot you can place on fills the view, however few companies you have; as
		# the board grows the frame grows with it
		var R := Rect2()
		var first := true
		var tiles: Array = Battalions.plan_tiles(run)  # [battalions hook] the boxes
		for tl in tiles:
			var tr := trect(tl, 0.0)
			R = tr if first else R.merge(tr)
			first = false
		# and where the soldiers actually stand (companies form up ahead of their plots)
		if sim:
			for i in range(1, sim.n):
				if sim.team[i] == 0 and sim.alive[i] == 1:
					R = R.expand(g(sim.pos[i]))
		# room above for the standing sprites and their plates, a little at the sides and below
		# (and a little more at the sides and above: the hamlet and the ruins by the ends of the lines show)
		R = R.grow_individual(map.colw * 1.6, map.rowh * 1.6, map.colw * 1.6, map.rowh * 0.3)
		# never closer than about three plots by two
		var mn := Vector2(map.colw * 3.0, map.rowh * 2.0)
		if R.size.x < mn.x:
			R = R.grow_individual((mn.x - R.size.x) * 0.5, 0.0, (mn.x - R.size.x) * 0.5, 0.0)
		if R.size.y < mn.y:
			R = R.grow_individual(0.0, (mn.y - R.size.y) * 0.5, 0.0, (mn.y - R.size.y) * 0.5)
		x0 = R.position.x
		x1 = R.end.x
		top = R.position.y
		bottom = R.end.y
	# solve the framing, then glide there (opening a panel or selecting shouldn't jolt the view)
	var was := [cam.target, cam.dist, cam.pitch, cam.yaw]
	cam.yaw = 0.0
	cam.ortho = false  # [battalions hook] the planning map: mostly overhead, in perspective (PLAN_PITCH)
	cam.pitch = deg_to_rad(PLAN_PITCH) if top_down and state == "plan" else deg_to_rad(52.0)
	cam.fit(Rect2(Vector2(x0, top), Vector2(x1 - x0, bottom - top)), view_rect)
	plan_dist = cam.dist
	cam.fov = 36.0
	_plan_goal = [cam.target, cam.dist, cam.pitch]
	# the move there is one eased hand-off of what's on screen (BattleCamera.hand_off): a fresh framing (a new map, a
	# new round) settles in from a little further out; a change of framing glides from where the view was
	if not Engine.has_meta("headless_test"):
		var goal := [cam.target, cam.dist, cam.pitch]
		if _plan_snap:
			cam.end_blend()
			cam.dist = float(goal[1]) * 1.2
			cam.apply()
			cam.hand_off(1.1)
			cam.dist = goal[1]
			cam.apply()
		elif (was[0] as Vector3).distance_to(goal[0]) > 0.05 or absf(float(was[1]) - float(goal[1])) > 0.05 \
				or absf(float(was[2]) - float(goal[2])) > 0.005 or absf(float(was[3])) > 0.005:
			cam.hand_off(0.9)
			cam.apply()
	_plan_snap = false


# ------------------------------------------------------------------ the wave
func start_battle() -> void:
	paused = false  # (a pause left over from planning's overlays must never hold the fight still)
	_fin_done = false
	crumb("start_battle")
	_crumb_n = 3
	_watch_ms = 0
	state = "intro"
	intro_t = INTRO_T
	_intro_skip = false
	_boss_intro = []
	clear_ghost()
	cam.ortho = false  # [battalions hook] the opening tour swings down from the top-down view
	cam_mode("tour")
	_intro_from = [cam.target, cam.dist, cam.pitch, cam.yaw]
	t = 0.0
	first_kill_t = -1.0
	sim.march = false
	squads_start_snapshot()
	crumb("start_battle: deploy")
	_deploy_lines()
	crumb("start_battle: tour")
	_build_tour()  # (sets the opening move's length: the quick battle plays it too, unseen)
	if quick:
		QuickBattle.begin(self)
		return
	crumb("start_battle: fit view")
	_fit_world_vp()
	_prepare_cards(true)
	_warm_up()
	crumb("start_battle: fade, banner, sound")
	if preview3d:
		preview3d.queue_free()
		preview3d = null
	# the grid fades away: just the field and the two armies
	var tw := create_tween().set_parallel(true)
	tw.tween_property(plots_layer, "modulate:a", 0.0, 0.4)
	tw.tween_property(plan_layer, "modulate:a", 0.0, 0.4)
	if world_rect.material:
		tw.tween_property(world_rect.material, "shader_parameter/lift", 1.0, 1.6)
	tw.tween_property(board3d, "position:y", -0.3, 0.9).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.chain().tween_callback(func(): board3d.visible = false)
	var Fe: Dictionary = db.deck_f[wave_info["army"]]
	var ri := DeckCards.rar_i(wave_info["rarity"])
	var army_nm := str(wave_info.get("army_name", ""))
	if army_nm != "":
		var where := str(battlefield.get("title", ""))
		var cw := conditions_text()  # [conditions] "The Burning Village of Fuentes, at dusk in the rain"
		if where != "" and cw != "":
			where += ", " + cw
		var order := formation_title()
		var sub := ("%s. " % where if where != "" else "") + ("%s. " % order if order != "" else "")
		if str(battlefield.get("ref", "")) != "":
			sub = "%s. %s" % [str(battlefield["ref"]), sub]  # [maps] the battle the field recalls
		_banner("WAVE %d: %s" % [run.wave, army_nm.to_upper()], sub + "%s: %s" % [Fe["mech_name"], Fe["mech_desc"]], str(wave_info.get("subtitle", "")))
	else:
		_banner("WAVE %d: %s" % [run.wave, str(Fe["variants"][ri]).to_upper()], "%s. %s: %s" % [Fe["name"], Fe["mech_name"], Fe["mech_desc"]])
	hud.visible = true
	_refresh_hud()
	Sound.sfx(Sound.of_era("signal"), -5.0, 0.0)  # the era's call to battle: horns, drum and fife, whistles (under the cries)
	var era: String = db.deck_f[wave_info["army"]]["era"]
	Sound.music({"historical": "music_battle_hist", "prehistoric": "music_battle_pre", "myth": "music_battle_myth", "future": "music_battle_future"}.get(era, "music_battle_hist"))
	var K := KingLook.ensure(db, Game.p["bpa"])
	get_tree().create_timer(1.6).timeout.connect(func(): Sound.sfx("cry_%d" % int(K.get("voice", 0)), 0.0, 0.0, float(K.get("pitch", 1.0))))


var _start_alive := {}


func squads_start_snapshot() -> void:
	_start_alive.clear()
	for si in squads:
		_start_alive[si] = int(squads[si]["count"])


func _spawn_boss() -> void:
	var W := wave_info
	var F: Dictionary = db.deck_f[W["army"]]
	var BS: Dictionary = db.deck_run["boss_stats"]
	var card := {"src": "commander", "id": W["army"], "u": 0, "r": "legendary", "fin": ""}
	boss_card = card
	if W.has("skin"):
		card["skin"] = int(W["skin"])
	var s := DeckCards.sim_squad(db, card, 1.0)
	var BA := str(run.skin(_stage()).get("boss_art", ""))
	if not card.has("skin") and BA != "" and ResourceLoader.exists(BA):
		s["sprite"] = BA  # the stage's own leader (its card and sprite) until the stage's art arrives
		s["size"] = UIKit.tex(BA).get_height()
	Units3D.tag_squad(db, card, s, _stage())
	if s.has("model"):
		UnitPortrait.shot(str(s["model"]), true)  # his entrance card's portrait, baked ahead
	s["hp"] = float(B["boss_hp"]) * float(W.get("boss_mult", 1.0))
	s["dmg"] = float(B["boss_dmg"])
	s["speed"] = float(B["boss_speed"])
	# leaders are drawn at 40-56 px: scale them to stand about 64-80 px tall on the field
	s["scale"] = clampf(64.0 / maxf(16.0, float(s.get("size", 24))), 1.1, 2.2)
	s["role"] = "melee"
	s["tint"] = Color(1.2, 1.05, 0.9)
	var lane: int = int(W.get("boss_lane", W["lanes"][W["lanes"].size() / 2]))
	var pats: Array = ["lane_charge"] if W["boss"] == "lane" else ["barrage"]
	var SB := DeckCards.skin_of(db, card)
	boss_name = str(SB["name"]) if not SB.is_empty() else run.boss_name(int(W.get("wave", run.wave)))
	boss_spawned = true
	if cards_fx != null and not quick:
		cards_fx.prepare(boss_card)  # his shattering card, rendered ahead (he may come after the cards were readied)
	boss = sim.spawn_deck_boss(s, Vector2(map.col_x(lane), 30.0), pats, boss_name)
	if state == "intro":
		# he makes his entrance in the opening tour (_shot)
		_boss_intro = [F, str(W["army"]), str(s["sprite"]), boss_name]
		if W["boss"] == "area":
			var areas0: Array = []
			for a in W.get("area", []):
				areas0.append(map.post(Vector2i(int(a[0]), int(a[1]))))
			sim.boss_info[boss]["areas"] = areas0
			sim.boss_info[boss]["pt"] = 4.0
		enemy_soldiers += 1
		spawned += 1
		return
	cam_beat(sim.pos[boss], 4.6, 0.8, 0.66, 0.4)  # the boss entrance: lean in, low (slowly: a held look at him)
	if W["boss"] == "area":
		var areas: Array = []
		for a in W.get("area", []):
			areas.append(map.post(Vector2i(int(a[0]), int(a[1]))))
		sim.boss_info[boss]["areas"] = areas
		sim.boss_info[boss]["pt"] = 4.0
	enemy_soldiers += 1
	spawned += 1
	_toast("%s takes the field!" % boss_name, Color(1, 0.5, 0.4))
	_boss_card(F, str(W["army"]), str(s["sprite"]), boss_name)
	Sound.sfx("boss_roar", 0.0)
	Sound.music("music_boss", 0.8)
	shake = maxf(shake, 6.0)


## The campaign stage being fought (its enemies wear that stage's 3D models).
func _stage() -> int:
	return int(wave_info.get("wave", run.wave)) if not wave_info.is_empty() else run.wave


## Web breadcrumbs (web/shell.template.html shows the last one on the next load if the game froze there): the steps
## of the battle's start and its first frames, then "ok".
var _crumb_n := 0
var frames_run := 0  # frames the field has run (unpaused): the web watchdog's heartbeat (main.gd)


static var last_crumb := ""
var _watch_v := 0.0    # the fight's clock (the opening move's countdown, then the battle's time) when last seen moving
var _watch_ms := 0


## The fight's watchdog (main.gd, every half second of real time, even while the tree is paused): a fight must never sit
## still. A pause no overlay explains is lifted; an opening move whose clock has not moved for 4 s (real time) plays its
## remaining ticks at once (the same ticks: the outcome is unchanged) and hands over to the battle. Returns what it did.
func watchdog(overlay_up: bool) -> String:
	if state != "intro" and state != "battle":
		_watch_ms = 0
		return ""
	var now := Time.get_ticks_msec()
	var did := ""
	if paused and not overlay_up:
		paused = false
		did = "unpaused the field"
	var v := t - intro_t
	if v != _watch_v or overlay_up or hitstop > 0.0 or _watch_ms == 0:
		_watch_v = v
		_watch_ms = now
	elif now - _watch_ms > (3000 if state == "battle" else 4000):
		_watch_ms = now
		if state == "intro":
			var step := 1.0 / sim_hz
			var n := 0
			while intro_t > 0.0 and n < 2000:
				n += 1
				sim.save_prev()
				sim.step(step)
				sim.events.clear()
				intro_t -= step
			_intro_end()
			did = "the opening move was stuck: played its last %d ticks and began the battle" % n
		else:
			did = "the battle clock was stuck at %.2f (%s): restarted it" % [t, clock_diag()]
			_clock_reset()
	if not is_finite(hitstop) or hitstop > 2.0:
		hitstop = 0.0  # (a hit-stop lasts a blink; one that doesn't run down would hold the fight)
		did = "a hit-stop that never ended"
	if state == "battle" and not quick and not overlay_up and did == "":
		did = _still_watch()
	if did != "":
		push_warning("DeckField watchdog: " + did)
		crumb("watchdog: " + did)
		last_watch = did
	return did


## What drives the battle clock, for a report when it stands still (the watchdog says it on screen).
func clock_diag() -> String:
	return "acc %s slow %s slowmo %s end %s hitstop %s real %s tour %s/%s hz %s fixed %s paused %s frames %d" % [
		str(_acc), str(_last_slow), str(slowmo), str(end_t), str(hitstop), str(_last_real), str(_tour_sim),
		str(_tour_len), str(sim_hz), str(fixed_dt), str(paused), frames_run]


## The battle clock stood still: everything that holds or feeds it back to sane values (a wave really over keeps its
## finish; any other end countdown is dropped).
func _clock_reset() -> void:
	_acc = 0.0
	slowmo = 0.0
	hitstop = 0.0
	paused = false
	if not is_finite(sim_hz) or sim_hz <= 0.0:
		sim_hz = 20.0
	if not is_finite(fixed_dt) or fixed_dt < 0.0:
		fixed_dt = 0.0
	var over := king_dead or (sim != null and sim.monsters_alive() == 0)
	if not over or not is_finite(end_t):
		end_t = -1.0 if not over else 0.5


var last_watch := ""  # the watchdog's last finding (main.gd's web heartbeat carries it)
var _still_pos := PackedVector2Array()
var _still_hp := 0.0
var _still_t := -1.0
const STILL_S := 6.0   # battle seconds with not one soldier moving or hurt: the army is stuck, not fighting


## The battle's clock runs but nobody moves: every company (both sides) within a few pixels of where it stood STILL_S
## battle seconds ago (men may shuffle on the spot), and no blow landed. A line held frozen, boxes left holding, men walking on the spot
## against blocked ground: whatever holds them, the fight is released (lines and boxes go in, everyone hunts, men on
## blocked ground step off it) and what was found is said on screen, so a screenshot names the cause.
func _still_watch() -> String:
	if sim == null or sim.n < 2:
		return ""
	var hp := 0.0
	for i in sim.n:
		if sim.alive[i] == 1:
			hp += sim.hp[i]
	# where each company stands (the centre of its living men: a crowd jostling on the spot averages out)
	var cen := PackedVector2Array()
	for C in sim.comps:
		var c := Vector2.ZERO
		var k := 0
		for i in C["ids"]:
			if sim.alive[i] == 1 and sim.pos[i].is_finite():
				c += sim.pos[i]
				k += 1
		cen.append(c / k if k > 0 else Vector2.INF)
	if _still_t < 0.0 or _still_pos.size() != cen.size() or t < _still_t or not is_equal_approx(hp, _still_hp):
		_still_pos = cen
		_still_hp = hp
		_still_t = t
		return ""
	var far := 0.0
	for k in cen.size():
		if cen[k].is_finite() and _still_pos[k].is_finite():
			far = maxf(far, cen[k].distance_to(_still_pos[k]))
	if far > 8.0:
		_still_pos = cen
		_still_t = t
		return ""
	if t - _still_t < STILL_S:
		return ""
	_still_t = -1.0
	# what held them
	var why: Array = []
	if sim.line_freeze:
		why.append("lines frozen")
	var held := 0
	if bctl:
		for st in bctl.bats:
			if str(st["state"]) in [BattalionCtl.ST_WAIT, BattalionCtl.ST_RESERVE] or str(st.get("mode", "")) == "hold":
				held += 1
		if held > 0:
			why.append("%d of %d boxes holding (%s)" % [held, bctl.bats.size(), ", ".join(bctl.bats.map(func(st): return "%s %s" % [st["state"], (st["trigger"] as Dictionary).get("kind", "?")]))])
	var guard := 0
	for C in sim.comps:
		if str(C["plan"]) == "guard":
			guard += 1
	if guard > 0:
		why.append("%d of %d companies on guard" % [guard, sim.comps.size()])
	var stuck := 0
	var bad := 0
	for i in sim.n:
		if sim.alive[i] == 1:
			if not sim.pos[i].is_finite():
				bad += 1
			elif sim._tile_blocked(sim.pos[i]):
				stuck += 1
				sim.pos[i] = sim._unstick(sim.pos[i])
				sim.pos_prev[i] = sim.pos[i]
	if stuck > 0:
		why.append("%d men on blocked ground" % stuck)
	if bad > 0:
		why.append("%d men at no place" % bad)
	if why.is_empty():
		why.append("no hold found")
	# release the fight
	sim.line_freeze = false
	sim.line_hunt = true
	if bctl:
		for st in bctl.bats:
			if str(st["state"]) in [BattalionCtl.ST_WAIT, BattalionCtl.ST_RESERVE, BattalionCtl.ST_END] and str(st["state"]) != "lost":
				st["state"] = BattalionCtl.ST_END
				bctl._mode(st, "pursue")
	for C in sim.comps:
		if str(C["plan"]) == "guard":
			C["plan"] = "charge"
	var msg := "the army stood still for %.0f s: %s" % [STILL_S, "; ".join(why)]
	_toast("Your army stood still (%s). It goes in now." % "; ".join(why), UIKit.GOLD)
	return msg


static var crumbs: Array = []  # the last few crumbs, newest last (the end watch shows them)


static func crumb(s: String) -> void:
	last_crumb = s
	crumbs.append("%d %s" % [Time.get_ticks_msec(), s])
	if crumbs.size() > 12:
		crumbs.pop_front()
	if OS.has_feature("web"):
		JavaScriptBridge.eval("try{localStorage.setItem('bpa_crumb',%s)}catch(e){}" % JSON.stringify(UIKit.version() + " " + s), true)


## The wave's finish (end_t) must be over within this much real time; past it the field finishes the wave itself.
const END_LIMIT_MS := 2500
var _end_ms0 := 0
var _over_ms := 0  # when the wave was decided (the plain end finishes it a second later at most)
var _ticks_last := 0  # how many ticks the last battle frame ran (the end watch's report)
var mark := ""  # where the field's frame got to last (the end watch's report): a frame that stops part-way says where


func _process(delta: float) -> void:
	if paused:
		mark = "paused"
		return
	mark = "frame"
	frames_run += 1
	# the plain wave end, at the very top of the frame (nothing below can hold it): the moment the wave is decided
	# (no foe left, or the king down) and its last ticks have had a second of real time, the battle is finished
	if state == "battle" and not quick and fixed_dt <= 0.0 and sim != null and (king_dead or sim.monsters_alive() == 0):
		if _over_ms == 0:
			_over_ms = Time.get_ticks_msec()
		elif Time.get_ticks_msec() - _over_ms > 1000:
			crumb("end: decided %d ms ago, finishing (end_t %s, acc %s, slow %s)" % [
				Time.get_ticks_msec() - _over_ms, str(end_t), str(_acc), str(_last_slow)])
			mark = "finish (top of frame)"
			_finish()
			return
	else:
		_over_ms = 0
	if _crumb_n > 0 and not quick:
		crumb("battle frame %d (%s, dt %.3f, intro %.2f)" % [4 - _crumb_n, state, delta, intro_t])
		_crumb_n -= 1
		_process_field(delta)
		_ground_live()
		crumb("ok" if _crumb_n == 0 else "battle frame %d done" % (3 - _crumb_n))
		return
	if quick and (state == "intro" or state == "battle"):
		QuickBattle.frame(self)  # [quick battle] the same ticks, no 3D: as many as fit in the frame
		return
	_process_field(delta)
	_ground_live()


## The ground's live layer (planning marks, rings, telegraphs, impacts) re-renders every frame while planning, and in
## the fight only on frames those marks are there (and the one after, to clear them); the blood and the king's marks
## are the ground shader's own (fed here).
var _live_prev := true


func _ground_live() -> void:
	if ground_mesh == null or sim == null:
		return
	var gsm := ground_mesh.material_override as ShaderMaterial
	if blood3d:
		blood3d.tint(canvas_mod.color)
	if state != "battle":
		ground_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		_live_prev = true
	else:
		var live := fx != null and fx.has_flat()
		ground_vp.render_target_update_mode = SubViewport.UPDATE_ONCE if (live or _live_prev) else SubViewport.UPDATE_DISABLED
		_live_prev = live
	if fx == null or not fx.king_external:
		gsm.set_shader_parameter("king_on", 0.0)
		return
	var on := sim.n > 0 and sim.alive[0] == 1
	gsm.set_shader_parameter("king_on", 1.0 if on else 0.0)
	if not on:
		return
	gsm.set_shader_parameter("king_pos", king_pos())
	gsm.set_shader_parameter("aura_r", fx.aura_r)
	gsm.set_shader_parameter("aura_t", fx._ft)
	gsm.set_shader_parameter("king_aim", fx.gen_aim.normalized() if fx.gen_aim.length_squared() > 0.0001 else Vector2.RIGHT)
	gsm.set_shader_parameter("king_charge", fx.charge_ratio)
	gsm.set_shader_parameter("king_swing", minf(1.0, fx.swing_t * 5.0) if fx.swing_t > 0.0 else 0.0)
	gsm.set_shader_parameter("live_tint", Vector3(canvas_mod.color.r, canvas_mod.color.g, canvas_mod.color.b))


## The sim runs at a fixed rate: sim_hz ticks a second (20 by default). Every frame adds its time to an accumulator and
## the field runs the whole ticks that fit (at most MAX_TICKS a frame: below 4 FPS the game slows rather than
## spiralling). Everything that decides the battle (the king's input and abilities, the sim, its events, the end of the
## wave, the opening move's length) runs in the ticks, so a seed plays out the same at any frame rate. The units are
## drawn between the last two ticks (UnitRender.ipos, by _alpha); the camera, the HUD and the effects run every frame.
static var sim_hz := 20.0
const MAX_TICKS := 5
## A frame's ticks also stop once they have taken this long (ms; a slow phone on a big wave): the fight then runs a
## little slower than real time instead of every frame growing longer catching up (the spiral that reads as lag).
## The ticks themselves are the same, so the outcome is too. Lighter presets keep a tighter budget.
const TICK_BUDGET_MS := {Gfx.LOW: 12.0, Gfx.MEDIUM: 20.0, Gfx.HIGH: 33.0}
var _tick_us0 := 0
var _tick_budget_us := 33000
var _acc := 0.0
var _last_real := 0.0  # (the last frame's time and slow-down: the watchdog's report)
var _last_slow := 1.0
var _alpha := 1.0


## Unit i where it is drawn this frame (between the last two ticks).
func king_pos_of(i: int) -> Vector2:
	return render.core.ipos(i) if render != null else sim.pos[i]


## The king where he is drawn this frame (between the last two ticks).
func king_pos() -> Vector2:
	if sim == null or sim.n == 0:
		return Vector2.ZERO
	return render.core.ipos(0) if render != null else sim.pos[0]


## Whether another tick fits in the accumulated time (and takes it).
func _tick_due(n: int) -> bool:
	if not is_finite(sim_hz) or sim_hz <= 0.0:
		sim_hz = 20.0
	if not is_finite(_acc) or _acc < 0.0:
		_acc = 0.0  # (a NaN or infinite backlog would never come due: the clock would stop for good)
	var step := 1.0 / sim_hz
	if n == 0:
		_tick_us0 = Time.get_ticks_usec()
	elif n >= MAX_TICKS or (fixed_dt <= 0.0 and Time.get_ticks_usec() - _tick_us0 > _tick_budget_us):
		_acc = minf(_acc, step)  # a long hitch, or the frame's tick budget spent: no backlog carried on
		return false
	if _acc >= step - 1e-6:
		_acc -= step
		return true
	return false


## How far this frame is past the last tick, for the renderer.
func _interp() -> void:
	var step := 1.0 / sim_hz
	_alpha = clampf(_acc / step, 0.0, 1.0)
	if render:
		render.core.alpha = _alpha
		render.core.step_dt = step
	if fx:
		fx.shot_lag = (1.0 - _alpha) * step  # (the shots in flight drawn at the same moment as the men)


## The opening move is over: the horn, and both lines charge (the quick battle calls it too: QuickBattle.frame).
func _intro_end() -> void:
	state = "battle"
	_vel_t = Vector3.ZERO
	_vel_d = 0.0
	cam_mode("battle")
	sim.line_freeze = false
	# the horn, and both lines charge
	sim.rush_t = RUSH_T
	_charge_watch = true
	disp = Dispatches.new(sim)
	Sound.sfx(Sound.of_era("warcry"), 0.0, 0.02)  # the whole host's war cry over the era's signal
	if _tour_lbl:
		_tour_lbl.modulate.a = 0.0
	vignette.modulate = Color(1, 1, 1, 0)
	_toast("CHARGE! Your companies attack. Lead your retinue (1-4). If the king falls, all is lost." if run.retinue_sid() >= 0 else "CHARGE! Your companies attack. If the king falls, all is lost.", UIKit.GOLD)


func _process_field(delta: float) -> void:
	if fixed_dt > 0.0:
		delta = fixed_dt
	if not is_finite(delta) or delta < 0.0:
		delta = 0.0  # (a frame time that isn't a number feeds nothing)
	var step := 1.0 / sim_hz
	var real := minf(delta, 0.25)
	_last_real = real
	var dt := minf(delta, 1.0 / 20.0)  # the per-frame visuals (camera smoothing, atmosphere), as before
	if render:
		render.plan_still = state == "plan"  # placed men stand still, facing the enemy (no turning on the spot)
	if state == "plan":
		_acc += real
		var n := 0
		while _tick_due(n):
			n += 1
			sim.save_prev()
			sim.step(step)
			sim.events.clear()
		_interp()
		plan_pan(delta)
		_follow_cam(dt, false)
		plan_layer.queue_redraw()
		top_layer.queue_redraw()
		_atmos(dt)
		return
	if state == "intro":
		var hurry := 3.0 if _intro_skip else 1.0  # any input hurries the tour along (never a cut)
		# the battle's ticks spread over the slower tour (as many as ever: the outcome is the same)
		var slow_k := _tour_sim / maxf(0.001, _tour_len)
		if not is_finite(slow_k) or slow_k <= 0.0:
			slow_k = 1.0
		_acc += real * slow_k
		var n := 0
		while intro_t > 0.0 and _tick_due(n):
			n += 1
			sim.save_prev()
			sim.step(step)
			sim.events.clear()
			intro_t -= step * hurry
		_interp()
		# (the hand-over first: nothing the camera or the overlay does can hold the fight back)
		if intro_t <= 0.0:
			_intro_end()
			return
		# the camera moves every frame, at the time the units are drawn at (between the last two ticks)
		_tour_cam(clampf((_tour_sim - (intro_t + (1.0 - _alpha) * step * hurry)) / maxf(0.001, slow_k), 0.0, _tour_len), dt * hurry)
		cam.apply()
		_place_overlay()
		_atmos(dt)
		top_layer.queue_redraw()
		return
	if state != "battle":
		return
	# the wave is over: its slow-motion finish lasts about a second of real time. If it is still running after
	# END_LIMIT_MS of wall-clock time (a clock that stopped feeding the ticks, for whatever reason), finish it here,
	# outside the ticks, so the end can never hang on them
	if end_t >= 0.0 and fixed_dt <= 0.0:
		if _end_ms0 == 0:
			_end_ms0 = Time.get_ticks_msec()
		elif Time.get_ticks_msec() - _end_ms0 > END_LIMIT_MS:
			var why := "the wave's finish ran past %d ms of real time (%s, t %s, ticks last frame %d): finished it" % [
				END_LIMIT_MS, clock_diag(), str(t), _ticks_last]
			push_warning("DeckField: " + why)
			crumb(why)
			last_watch = why
			mark = "finish (wall clock)"
			_finish()
			return
	else:
		_end_ms0 = 0
	# a hit-stop all but stops the fight for a moment: it runs at HITSTOP_K (the ticks wait; nothing is skipped). Not a
	# dead stop: a freeze of a few frames, as often as the blows land in a big clash, read as the game stuttering
	if not is_finite(hitstop):
		hitstop = 0.0
	var hs := 1.0
	if hitstop > 0.0:
		mark = "hitstop"
		hitstop -= delta
		hs = HITSTOP_K
	else:
		mark = "ticks"
	# the wave's last ticks (once it is decided) run at full speed: no slow motion at the end
	var slow := 1.0
	if end_t >= 0.0:
		slowmo = 0.0
	elif slowmo > 0.0:
		slowmo -= real
		slow = lerpf(1.0, SLOWMO_K, clampf(slowmo / 0.35, 0.0, 1.0))
	if not is_finite(slow) or slow <= 0.0:
		slow = 1.0
	_last_slow = slow
	_heavy_cd -= real
	_knock_cd -= real
	_acc += real * slow * hs
	var n := 0
	while _tick_due(n):
		n += 1
		if _battle_tick(step):
			break
	_ticks_last = n
	if state != "battle":
		return
	mark = "after ticks"
	_interp()
	var _p0 := Prof.t()
	_death_fx()  # (from what the renderer drew: bodies landing, gear flung)
	Prof.add("field.fx_spawn", _p0)
	_p0 = Prof.t()
	render.gen_frame = gen.frame
	fx.gen_aim = gen.aim
	fx.charge_ratio = gen.charge_ratio()
	fx.swing_t = gen.swing_t
	_follow_cam(dt * slow, true)
	_atmos(dt * slow)
	Prof.add("field.camera_atmos", _p0)
	top_layer.queue_redraw()
	_perf_guard(delta)
	_p0 = Prof.t()
	_hud_t -= dt
	if _hud_t <= 0.0:
		_hud_t = HUD_DT
		_refresh_hud()
	else:
		_hud_bars()
	Prof.add("hud.refresh", _p0)
	mark = "frame done"


## One tick of the fight (step seconds of battle time). Returns true when the frame's ticks should stop: the wave
## ended, or a blow began a hit-stop.
func _battle_tick(step: float) -> bool:
	if end_t >= 0.0:
		end_t -= step / 0.3  # (the count of ticks played after the wave is decided: unchanged, so the outcome is too)
		if end_t < 0.0:
			_finish()
			return true
	t += step
	var _p0 := Prof.t()
	streak_t -= step
	grief = maxf(0.0, grief - step * 1.1)
	fx.aura_r = sim.aura_r if not king_dead else 0.0
	var inp: Dictionary = (get_meta("commander") as CommanderMode).king_input() if has_meta("commander") else (_auto_input() if autopilot else _gather_input())
	gen.update(step, inp)
	for ev in gen.events:
		match ev:
			"swing", "charged":
				Sound.sfx("whoosh", -10.0)
			"swing_hit":
				Sound.sfx("hit", -4.0)
				hitstop = 0.035
			"charged_hit":
				Sound.sfx("hit", -2.0)
				hitstop = 0.07
				shake = maxf(shake, 4.0)
			"dodge":
				Sound.sfx("whoosh", -8.0, 0.2)
	Prof.add("field.general", _p0)
	_p0 = Prof.t()
	sim.save_prev()
	sim.step(step)
	if bctl:
		bctl.tick(step)  # [battalions hook]
	_flow_t -= step
	if _flow_t <= 0.0:
		_flow_t = 0.5
		sim.update_flow(sim.pos[0], 24)
	sim.leaks.clear()
	Prof.add("sim.step", _p0)
	_p0 = Prof.t()
	_events()
	Prof.add("field.fx_spawn", _p0)
	# the end of the wave: last army standing
	if sim.general_dead and not king_dead:
		king_dead = true
		end_t = 1.2
	elif not army_lost and t > 1.0 and allies_alive() == 0:
		# the army is gone, but the run is lost only when the king falls: he fights on alone
		army_lost = true
		_toast("YOUR ARMY IS DESTROYED. The king fights on alone!", UIKit.RED)
		Sound.sfx("toll", -2.0)
		shake = maxf(shake, 4.0)
	elif end_t < 0.0 and sim.monsters_alive() == 0:
		end_t = 0.9
	elif not sim.line_hunt and t > float(B.get("hunt_t", 45.0)):
		sim.line_hunt = true
		_toast("ALL-OUT ATTACK! Every company hunts the enemy.", UIKit.GOLD)
		Sound.sfx("horn", -2.0)
	elif end_t < 0.0 and t > float(B.get("line_timeout", 240.0)):
		# time is up with the enemy still standing: a draw, never a conquest (results() reports it as "timeout")
		end_t = 0.5
	return hitstop > 0.0


func allies_alive() -> int:
	var c := 0
	for i in range(1, sim.n):
		if sim.team[i] == 0 and (sim.alive[i] == 1 or (sim.flags[i] & (BattleSim.F_REASM | BattleSim.F_RISE)) and not (sim.flags[i] & BattleSim.F_GONE)):
			c += 1
	return c


func camp_damage() -> int:
	return 0  # stand-off battles don't touch the camp


var _fin_done := false  # this battle has been finished (an instance flag: start_battle clears it)


## The battle is over: the results first, then the state, then `finished` (once per battle: one results snapshot,
## one signal, one report; DeckScreen plays the round's end and opens the report).
func _finish() -> void:
	mark = "finish"
	if _fin_done or state == "done":
		return
	crumb("end: field finish")
	var out := results()
	_fin_done = true
	last_out = out
	crumb("end: results ready")
	end_t = -1.0
	state = "done"
	if quick:
		QuickBattle.end(self)
	_end_quiet()
	finished.emit(out)


func _end_quiet() -> void:
	Sound.drums(-1.0)
	Sound.bed(-1.0)
	hud.visible = false


## The world image's colour (1 = as rendered, 0 = grey): the round's end drains it when the king falls.
func set_saturation(v: float) -> void:
	var post: ShaderMaterial = world_rect.material as ShaderMaterial if world_rect else null
	if post:
		post.set_shader_parameter("sat", clampf(v, 0.0, 1.0))


## How the battle ended: "defeat" (the king fell), "victory" (no enemy left standing) or "timeout" (line_timeout ran
## out with the enemy still on the field: a draw that conquers nothing).
func outcome() -> String:
	if king_dead:
		return "defeat"
	return "victory" if sim.monsters_alive() == 0 else "timeout"


## Per-stack outcome in the shape DeckRun.finish_wave expects (the same as the tile resolver's).
func results() -> Dictionary:
	var alive_n := {}
	for i in range(1, sim.n):
		if sim.team[i] != 0:
			continue
		var si := sim.squad[i]
		if si < 0:
			continue
		if sim.alive[i] == 1 or (sim.flags[i] & (BattleSim.F_REASM | BattleSim.F_RISE)):
			alive_n[si] = int(alive_n.get(si, 0)) + 1
	var out := {}
	for si in squads:
		var S: Dictionary = squads[si]
		var per := float(S["per"])
		var start := int(S["troops"])
		var n := mini(start, int(round(int(alive_n.get(si, 0)) * per)))
		var lost := start - n
		var kills := int(round(int(sim.squad_kills.get(si, 0)) * enemy_per))
		var fxd := {}
		for e in DeckCards.stats(db, S["card"])["fx"]:
			fxd[str(e["k"])] = e
		if fxd.has("reserve"):
			n += int(round(lost * float(fxd["reserve"].get("v", 0.2))))
		if fxd.has("capture"):
			n += int(round(kills * float(fxd["capture"].get("v", 0.1))))
		if fxd.has("replicate") and n > 0:
			n = int(ceil(n * (1.0 + float(fxd["replicate"].get("v", 0.1)))))
		out[int(S["sid"])] = {"troops": maxi(0, n), "lost": lost, "kills": kills,
			"stat": {"dmg": float(sim.squad_dealt.get(si, 0.0)), "heal": float(sim.squad_heal.get(si, 0.0)), "absorbed": 0.0, "horn": {}},
			"name": S["name"]}
	return {"stacks": out, "camp_dmg": camp_damage(), "king_dead": king_dead, "army_lost": army_lost, "king_kills": sim.gen_kills, "time": t,
		"outcome": outcome(), "foes_left": sim.monsters_alive(),
		"flank_hits": sim.flank_hits[0], "flanked": sim.flank_hits[1], "first_kill": first_kill_t,
		"dispatches": disp.heard.map(func(D): return {"t": D["t"], "kind": D["kind"], "text": D["text"]}) if disp != null else [],
		"debrief": bctl.debrief_data() if bctl and not bctl.bats.is_empty() else {},  # [debrief] section 12
		"slice": Slice.results(self) if Slice.mode() != "" else {}}


# ------------------------------------------------------------------ events and feel
func _events() -> void:
	if quick:
		QuickBattle.events(self)  # [quick battle] only what the outcome reads; no effects
		return
	if disp != null and state == "battle":
		disp.feed(sim.events, sim.t)
	var sounds := 0
	var falls := 0
	var kills := 0
	for ev in sim.events:
		match str(ev["k"]):
			"hit":
				if _charge_watch and not ev.get("gen", false):
					_clash(ev["pos"])
				if ev.get("gen", false):
					fx.number(ev["pos"], str(ev["n"]), UIKit.base("RED"))
					shake = maxf(shake, clampf(float(ev["n"]) / 6.0, 1.5, 6.0))
					UIKit.buzz(25)
					var KP := KingLook.ensure(db, Game.p["bpa"])
					Sound.sfx("king_hurt", -4.0, 0.03, float(KP.get("pitch", 1.0)))
				elif (int(ev["n"]) >= 25 or ev.get("charge", false)) and _heavy_cd <= 0.0 and _on_screen(ev["pos"]):
					_heavy_cd = 0.45
					hitstop = maxf(hitstop, 0.05)
					shake = maxf(shake, 2.5)
					Sound.sfx("grunt", -6.0, 0.1)
					Sound.sfx("shield_crack" if randf() < 0.3 else ("clang" if randf() < 0.17 else "hit"), -5.0, 0.08, 0.92)
					if int(ev["n"]) >= 12:
						fx.number(ev["pos"], str(ev["n"]), Color(1, 0.95, 0.7))
				elif sounds < 3 and randf() < 0.35:
					var hf := _far(ev["pos"])
					# blows on men, shields and armour; blade on blade only now and then
					var nm := "clang" if randf() < 0.17 else ("hit" if randf() < 0.75 else "shield")
					Sound.sfx(nm, (-12.0 if sounds > 0 else -9.0) - 10.0 * hf, 0.1, 1.0 - 0.08 * hf)
					sounds += 1
				elif int(ev["n"]) >= 12:
					fx.number(ev["pos"], str(ev["n"]), Color(1, 0.95, 0.7))
				_gore_hit(ev)
			"bleed":
				_gore_spurt(int(ev.get("i", -1)), int(ev["team"]), ev["pos"], ev["from"], 9 if ev.get("boss", false) else 6, 60.0)
				if ev.get("boss", false):
					_gore_jet(int(ev.get("i", -1)), int(ev["team"]), ev["pos"], ev["from"], 0.25)
			"crit":
				var ci := int(ev.get("i", -1))
				_gore_jet(ci, sim.team[ci] if ci >= 0 and ci < sim.n else 1, ev["pos"], ev.get("from", ev["pos"]), 0.4)
			"boom":
				fx.boom(ev["pos"], float(ev["r"]), int(ev["kind"]))
				var near := _on_screen(ev["pos"])
				shake = maxf(shake, (2.0 + float(ev["r"]) * 0.08) if near else 1.0)
				if near:
					Sound.sfx("abil_boom_s", -8.0, 0.1)
					fx.puff(ev["pos"], 1.6)
				else:
					Sound.sfx("cannon_far", -9.0, 0.12)  # a gun far down the line
			# physics & elemental attacks (sim_physics.gd)
			"knock":
				if _on_screen(ev["pos"]):
					fx.puff(ev["pos"], 0.8)
					if _knock_cd <= 0.0 and float(ev["v"]) > 120.0:
						_knock_cd = 0.35
						hitstop = maxf(hitstop, 0.05)
						Sound.sfx("grunt", -8.0, 0.15)
			"plough":
				fx.puff(ev["pos"], 1.0)
				if _on_screen(ev["pos"]):
					Sound.sfx("abil_thud", -8.0, 0.1)
					shake = maxf(shake, 3.0)
			"skip":
				fx.puff(ev["pos"], 1.3)
				if _on_screen(ev["pos"]):
					Sound.sfx("abil_impact", -9.0, 0.1)
					hitstop = maxf(hitstop, 0.04)
			"ignite":
				if _on_screen(ev["pos"]):
					Sound.sfx("abil_fire", -12.0, 0.15)
			"patch":
				if _on_screen(ev["pos"]) and int(ev["kind"]) == SimPhysics.Q_FIRE:
					Sound.sfx("abil_flame", -10.0, 0.1)
			"scorch":
				if stains:
					stains.add(ev["pos"], float(ev["r"]) * 1.4, Color(0.07, 0.05, 0.04, 0.75))
			# (what a shot's hit throws up is the FxLayer's: it sees every shot land, "fx" in physics.json shots)
			"imp":
				# only its sound: a thud of a ball or a shaft striking, close by
				if int(ev["kind"]) <= 2 and _on_screen(ev["pos"]):
					Sound.sfx("impact_thunk", -14.0 - 8.0 * _far(ev["pos"]), 0.15)
			"flanked":
				cam_beat(ev["pos"], 1.4, 0.35, 1.18)  # a flank lands: lean toward it and pull back to show it
				fx.number(ev["pos"], "FLANKED!", UIKit.base("GOLD") if int(ev["team"]) == 1 else UIKit.base("RED"))
				Sound.sfx("horn", -12.0, 0.1, 1.3)
			"death":
				_on_death(ev, falls < 4)
				falls += 1
			"kill":
				_on_kill(ev, kills < 4)
				kills += 1
			"parry":
				fx.number(ev["pos"], "PARRY", Color(0.7, 0.9, 1.0))
				Sound.sfx("chime", -6.0)
				hitstop = 0.08
			"block":
				Sound.sfx("shield", -6.0)
				if randf() < 0.17:
					Sound.sfx("clang", -10.0, 0.1)
			"shielded":
				Sound.sfx("shield_crack", -10.0)
			"sfx":
				_shot_sfx(str(ev.get("name", "")), ev["pos"])
			"reassemble", "rise":
				fx.marker(ev["pos"], 10.0, Color(0.5, 1.0, 0.8))
			"stagger":
				_toast("%s is staggered! Strike now." % ev["name"], Color(1, 0.9, 0.4))
				Sound.sfx("drum", 0.0)
			"boss_cast":
				if str(ev["name"]) == "lane_charge":
					_toast("%s lowers the charge: get out of the red lane!" % boss_name, Color(1, 0.5, 0.4))
					Sound.sfx("horn", -2.0)
				elif str(ev["name"]) == "barrage":
					_toast("Barrage incoming on the red marks!", Color(1, 0.5, 0.4))
			"braced":
				fx.number(ev["pos"], "BRACED", Color(0.7, 0.9, 1.0))
	sim.events.clear()


## One of yours falls: knocked back and toppling, a splash of your army's blood, a thud; the
## troop count blinks and the edge of the screen reddens with how many fall at once. A company wiped out tolls.
func _on_death(ev: Dictionary, loud: bool) -> void:
	var p: Vector2 = ev["pos"]
	var from: Vector2 = ev.get("from", p)
	var i := int(ev.get("i", -1))
	if i >= 0 and render:
		render.set_fall(i, from)
	_gore_spurt(i, 0, p, from, 26, 80.0)
	_pool_under(p, from, _blood_cols(i, 0)[0], 8.0)
	var sq0 := int(ev.get("sq", -1))
	fx.death_mark(p, "fallen", 1.0, false, {"i": i, "from": from, "sq": sq0,
		"wiped": sq_alive.has(sq0) and int(sq_alive[sq0]) <= 1})
	if loud:
		Sound.sfx("hit", -10.0, 0.06, 0.85)
		if randf() < 0.6:
			Sound.sfx("death", -8.0 - 8.0 * _far(p), 0.08)  # his cry
	grief = minf(1.0, grief + 0.1)
	_pop(camp_chip, Color(1.0, 0.4, 0.35))
	var sq := int(ev.get("sq", -1))
	if sq_alive.has(sq):
		sq_alive[sq] = int(sq_alive[sq]) - 1
		if int(sq_alive[sq]) == 0 and squads.has(sq):
			_toast("Your %s company has fallen." % squads[sq]["name"], Color(0.9, 0.75, 0.75))
			Sound.sfx("toll", -3.0)
			fx.marker(p, 18.0, Color(0.9, 0.8, 0.8))
		if squads.has(sq) and int(squads[sq]["sid"]) == run.retinue_sid() and king_plate:
			king_plate.modulate = Color(1.0, 0.55, 0.5)
			create_tween().tween_property(king_plate, "modulate", Color.WHITE, 0.4)


## A death's card moment, only for those that matter: a boss's card shatters, one of your Rare-or-better (or
## honour-finish) cards wiped out burns, an elite your side kills has its card torn in half.
func _card_moment(p: Vector2, who: String, info: Dictionary) -> void:
	if cards_fx == null:
		return
	match who:
		"boss":
			cards_fx.play("shatter", boss_card, p)
		"kill":
			if info.get("elite", false) and info.get("ours", false):
				var ci := int(sim.unit_comp.get(int(info.get("i", -1)), -1))
				if comp_meta.has(ci):
					cards_fx.play("tear", comp_meta[ci]["card"], p, int(comp_meta[ci].get("n", 1)))
		"fallen":
			var sq := int(info.get("sq", -1))
			if info.get("wiped", false) and squads.has(sq):
				var c: Dictionary = squads[sq]["card"]
				if DeckCards.rar_i(str(c.get("r", "common"))) >= DeckCards.rar_i("rare") or CardFinish.honoured(c):
					cards_fx.play("burn", c, p)


## The death animations' beats (UnitRender): gear flies off at the blow; when a body hits the ground, a scuff of dust,
## a little spatter and a thud (heavier for yours).
func _death_fx() -> void:
	if render == null:
		return
	for L in render.landed:
		var p: Vector2 = L["p"]
		var s := clampf(float(L["s"]), 0.6, 2.5)
		var mine: bool = L["mine"]
		fx.puff(p, s, dust_col)
		var li := int(L.get("i", -1))
		_gore_spurt(li, 0 if mine else 1, p, p - (L["dir"] as Vector2) * 4.0, 8, 40.0)
		# the body's own pool, right under where it lies
		if stains and gore > 0.0:
			stains.pool(p, (5.0 + 3.0 * s) * gore_r(), _pool_col(_blood_cols(li, 0 if mine else 1)[0]))
		if mine:
			Sound.sfx("fall", -8.0, 0.08, 0.82)
			shake = maxf(shake, 0.8)
		else:
			Sound.sfx("fall", -13.0, 0.1, 1.08)
	render.landed.clear()
	# (the gear knocked off is each man's own, in 3D: GearLayer, from FxLayer.death_mark)
	render.flung.clear()


## Blood spreading under a body, where it came to rest (knocked back from the blow).
func _pool_under(p: Vector2, from: Vector2, col: Color, r: float) -> void:
	if stains == null or gore <= 0.0:
		return
	var d := (p - from).normalized() if (p - from).length_squared() > 0.01 else Vector2.ZERO
	stains.pool(p + d * 9.0, r * randf_range(0.9, 1.4) * gore_r(), _pool_col(col))


## The stage's colour mood (battlefields.json "mood": sky, amount, fire, smoke, fires), {} for most stages.
func _mood() -> Dictionary:
	return battlefield.get("mood", {}) if battlefield.get("mood") is Dictionary else {}


func _mood_col(key: String) -> Color:
	var a: Array = _mood().get(key, [1, 1, 1])
	return Color(float(a[0]), float(a[1]), float(a[2]))


func _pool_col(col: Color) -> Color:
	return Color(col.r * 0.75, col.g * 0.55, col.b * 0.6).darkened(0.25)


# ------------------------------------------------------------------ blood (gore level, per-unit colour, the beats)
## The player's Blood setting (StainLayer.blood_level: Camp > Settings).
static func blood_level() -> String:
	return StainLayer.blood_level()


## Pool sizes by the setting (Reduced keeps them small, as they were before v0.0.69).
## Damage in the deck battles, both sides, against the sim's own numbers: the lines hold and kills land one by one
## instead of melting. (Much of a battle is the march and the flanking, so the fighting lasts about 30% longer at half
## damage: the deck_battle bots' fights ran 1.37x and 1.27x as long, every wave still won; 0.7 gave only 1.03-1.16x.)
const BATTLE_DMG := 0.5


func gore_r() -> float:
	return 0.75 if gore >= 1.0 else 0.55


## What a unit bleeds: "blood" (its side's colour), "oil" (machines, vehicles, drones), "dust" (the bony undead),
## "ecto" (spirits) or "ichor" (the alien hive). From its model (Units3D type, role and army), its class name and
## its flags; cached per model and class.
func _blood_kind(i: int) -> String:
	if i < 0 or i >= sim.n:
		return "blood"
	if sim.flags[i] & BattleSim.F_SPECTRAL:
		return "ecto"
	var mi: int = sim.model[i]
	var key := "%d|%s" % [mi, sim.cls_name[i]]
	if _bkind.has(key):
		return _bkind[key]
	var kind := "blood"
	var cls := str(sim.cls_name[i]).to_lower()
	for w in ["bone", "skelet", "wight", "grave", "husk", "mumm", "lich", "zombie"]:
		if cls.contains(w):
			kind = "dust"
	if kind == "blood" and mi >= 0 and mi < sim.models.size():
		var mk := str(sim.models[mi])
		var M: Dictionary = (Units3D.index().get("units", {}) as Dictionary).get(mk, {})
		var ty := str(M.get("type", ""))
		var role := str(M.get("role", "")).to_lower()
		if mk.begins_with("extraterrestrial_hive/") and not ty in OIL_TYPES and not role.contains("robot"):
			kind = "ichor"
		elif ty in OIL_TYPES or role.contains("robot") or role.contains("drone") or role.contains("self-replicating") \
				or mk.begins_with("galactic_machine_empire/") or mk.begins_with("nanite_collective/"):
			kind = "oil"
	_bkind[key] = kind
	return kind


## Three colours for a unit's spatter: its main colour, a darker one and a highlight (oil sparks, dust motes).
func _blood_cols(i: int, team: int) -> Array:
	match _blood_kind(i):
		"oil":
			return [Color(0.13, 0.11, 0.09), Color(0.24, 0.2, 0.14), Color(1.0, 0.78, 0.3)]
		"dust":
			return [Color(0.8, 0.76, 0.64), Color(0.62, 0.58, 0.48), Color(0.92, 0.9, 0.82)]
		"ecto":
			return [Color(0.45, 0.95, 0.8), Color(0.25, 0.7, 0.6), Color(0.85, 1.0, 0.95)]
		"ichor":
			return [Color(0.46, 0.74, 0.12), Color(0.3, 0.5, 0.06), Color(0.75, 0.92, 0.3)]
	var bc := blood_mine if team == 0 else blood_foe
	return [bc, bc.darkened(0.3), bc.lightened(0.12)]


## A spatter away from the blow, laid on the ground at once: about 6 in 10 of n droplets' specks on Full (and a finer
## mist around them, FxLayer.splash), half that on Reduced. The specks are small, so many of them keep the fight readable.
func _gore_spurt(i: int, team: int, p: Vector2, from: Vector2, n: int, power: float) -> void:
	if gore <= 0.0:
		return
	var k := int(ceil(n * (0.6 if gore >= 1.0 else 0.3)))
	fx.splash(p, from, _blood_cols(i, team), k, power * (0.85 if gore >= 1.0 else 0.75))


## An arterial burst: a long streak on the ground away from the wound, where a jet would have come down (Full only;
## Reduced gets a spurt).
func _gore_jet(i: int, team: int, p: Vector2, from: Vector2, dur: float) -> void:
	if gore <= 0.0:
		return
	if gore < 1.0:
		_gore_spurt(i, team, p, from, 8, 60.0)
		return
	var d := (p - from).normalized() if (p - from).length_squared() > 0.01 else Vector2.UP.rotated(randf_range(-1.0, 1.0))
	fx.jet(p + d * 2.0, d.rotated(randf_range(-0.35, 0.35)), _blood_cols(i, team), dur, 40.0, 110.0)


## The blood of a hit event: heavy blows (25+), charges and blows on a boss spurt and burst; the rest spatter.
func _gore_hit(ev: Dictionary) -> void:
	if not ev.has("i") or ev.get("gen", false) and int(ev["n"]) < 6:
		return
	var i := int(ev["i"])
	var tm := int(ev.get("team", 1))
	var from: Vector2 = ev.get("from", ev["pos"])
	var heavy := int(ev["n"]) >= 25 or bool(ev.get("charge", false))
	_gore_spurt(i, tm, ev["pos"], from, 14 if heavy else 7, 85.0 if heavy else 60.0)
	if heavy or bool(ev.get("boss", false)):
		_gore_jet(i, tm, ev["pos"], from, 0.5 if heavy else 0.3)


## An enemy drops: flung away from the blow with a white flash, a splash of their blood, a crunchy ting; the foes
## counter pops. The king's kills chain
## into a streak; elites and bosses burst bigger.
func _on_kill(ev: Dictionary, loud: bool) -> void:
	if first_kill_t < 0.0 and state == "battle":
		first_kill_t = t
	var p: Vector2 = ev["pos"]
	var from: Vector2 = ev.get("from", p)
	var i := int(ev.get("i", -1))
	if i >= 0 and render:
		render.set_fall(i, from)
	var tint: Color = ev.get("tint", Color.WHITE)
	var elite: bool = ev.get("elite", false)
	var is_boss: bool = ev.get("boss", false)
	_gore_spurt(i, 1, p, from, 70 if is_boss else (52 if elite else 30), 105.0)
	if elite or is_boss or randf() < 0.3:
		_gore_jet(i, 1, p, from, 0.9 if is_boss else 0.45)
	_pool_under(p, from, _blood_cols(i, 1)[0], 18.0 if is_boss else (11.0 if elite else 8.0))
	var src := int(ev.get("src", -1))
	var ours := src == 0
	if src > 0 and src < sim.n and sim.squad[src] >= 0 and squads.has(sim.squad[src]):
		ours = int(squads[sim.squad[src]]["sid"]) == run.retinue_sid()
	fx.death_mark(p, "boss" if is_boss else "kill", 1.0 + (0.4 if elite else 0.0) + (0.8 if is_boss else 0.0), ours,
		{"i": i, "src": src, "from": from, "elite": elite, "ours": src >= 0 and src < sim.n and sim.team[src] == 0,
			"col": tint if tint != Color.WHITE else Color(0.7, 0.15, 0.12)})
	var pitch := 1.0
	if src == 0:
		streak = streak + 1 if streak_t > 0.0 else 1
		streak_t = 2.0
		pitch = 1.0 + 0.04 * mini(streak, 12)
		fx.number(p, "+1", UIKit.base("GOLD"))
		hitstop = maxf(hitstop, 0.03)
		shake = maxf(shake, 1.5)
		if streak >= 3:
			fx.number(sim.pos[0] + Vector2(0, -10), "x%d" % streak, Color(1.0, 0.85, 0.3))
			Sound.sfx("streak", -6.0, 0.0, 1.0 + 0.06 * mini(streak, 12))
	if loud or src == 0:
		Sound.sfx("kill", -4.0 if src == 0 else -9.0, 0.05, pitch)
		if randf() < 0.35:
			Sound.sfx("death", -13.0 - 8.0 * _far(p), 0.1, 1.06)  # theirs, a little further off
	_pop(foes_chip, UIKit.base("GOLD"))
	if elite and not is_boss:
		fx.coins(p, 5)
		fx.number(p, "ELITE DOWN", UIKit.base("GOLD"))
		hitstop = maxf(hitstop, 0.12)
		slowmo = maxf(slowmo, 0.6 if _on_screen(p) else 0.0)
		shake = maxf(shake, 5.0)
	if is_boss:
		_toast("%s is slain!" % boss_name, UIKit.base("GOLD"))
		Sound.sfx("victory", -4.0)
		hitstop = maxf(hitstop, 0.16)
		slowmo = maxf(slowmo, 1.4)
		shake = maxf(shake, 8.0)
		fx.coins(p, 14)


## A quick scale pop and colour flash on a HUD chip (at most every 0.08 s, so a massacre doesn't jitter).
func _pop(chip: Control, col: Color) -> void:
	if chip == null or not chip.is_visible_in_tree():
		return
	var now := Time.get_ticks_msec()
	if now - int(chip.get_meta("pop_t", 0)) < 80:
		return
	chip.set_meta("pop_t", now)
	chip.pivot_offset = chip.size / 2.0
	chip.scale = Vector2(1.18, 1.18)
	chip.modulate = col.lightened(0.3)
	var tw := create_tween().set_parallel()
	tw.tween_property(chip, "scale", Vector2.ONE, 0.18).set_trans(Tween.TRANS_QUAD)
	tw.tween_property(chip, "modulate", Color.WHITE, 0.25)


func _follow_cam(dt: float, battle: bool) -> void:
	if battle:
		_battle_cam(dt)
	if battle:
		# Z / C (or a middle-drag) turn the view around the fight; it stays where you leave it
		var turn := 0.0
		if Input.is_physical_key_pressed(KEY_Z):
			turn += 1.0
		if Input.is_physical_key_pressed(KEY_C):
			turn -= 1.0
		if zoom_mul < 0.5 and not king_dead:
			if turn != 0.0:
				_orbit.x = wrapf(_orbit.x + turn * 1.1 * dt, -PI, PI)  # close in: an orbit round him (it eases back)
				_orbit_t = 0.0
		else:
			cam.yaw += turn * 1.1 * dt
	else:
		cam.arm = 1.0
	if not battle and not _orbit_drag:
		cam.yaw = lerp_angle(cam.yaw, 0.0, minf(1.0, dt * 0.6))
	if not battle and state != "intro":
		cam.yaw_limit = maxf(deg_to_rad(28.0), absf(cam.yaw))
		cam.fov = 36.0  # (a change of lens is eased by the hand-off: cam_mode)
		if render:
			render.occ_on = false
	if not battle and state == "plan" and not _plan_goal.is_empty() and not _drag and not _orbit_drag:
		var gk := 1.0 - exp(-dt * 7.0)
		cam.target = cam.target.lerp(_plan_goal[0], gk)
		cam.dist = lerpf(cam.dist, float(_plan_goal[1]), gk)
		cam.pitch = lerpf(cam.pitch, float(_plan_goal[2]), gk)
		if cam.target.distance_to(_plan_goal[0]) < 0.01 and absf(cam.dist - float(_plan_goal[1])) < 0.01:
			_plan_goal = []
	if shake > 0.0:
		shake = maxf(0.0, shake - dt * 24.0)
	cam.shake = shake
	cam.apply()
	_place_overlay()
	if light and sim.alive[0] == 1:
		light.position = BattleCamera.to3d(king_pos(), 14.0)


## Battalions to label: in battle the sim's companies (both sides) plus the retinue; while planning, your squads.
## Each {key, team, ids, per, mhp (the battalion's full HP), cat, sid}.
func _battalions() -> Array:
	var out: Array = []
	var by_sq := {}
	for i in range(1, sim.n):
		if sim.team[i] == 0 and sim.squad[i] >= 0:
			if not by_sq.has(sim.squad[i]):
				by_sq[sim.squad[i]] = []
			by_sq[sim.squad[i]].append(i)
	for si in by_sq:
		var S: Dictionary = squads.get(si, {})
		if S.is_empty():
			continue
		var ids: Array = by_sq[si]
		var mhp := 0.0
		for i in ids:
			mhp += sim.mhp[i]
		out.append({"key": "s%d" % si, "team": 0, "ids": ids, "per": float(S["per"]), "mhp": mhp,
			"cat": DeckCards.cat(db, S["card"]), "sid": int(S["sid"])})
	if state != "plan":
		for k in sim.comps.size():
			var C: Dictionary = sim.comps[k]
			if int(C["team"]) != 1:
				continue
			var ids2: Array = C["ids"]
			if ids2.is_empty():
				continue
			var mhp2 := 0.0
			for i in ids2:
				mhp2 += sim.mhp[i]
			var info: Dictionary = comp_meta.get(k, {})
			out.append({"key": "e%d" % k, "team": 1, "ids": ids2, "per": float(info.get("per", 1.0)), "mhp": mhp2,
				"cat": DeckCards.cat(db, info["card"]) if info.has("card") else ""})
	return out


## A company badge, centred on (0, 0) (its bottom edge on y = 0), drawn in screen pixels at u pixels per badge unit
## (its text at its real size, so it stays crisp at any zoom): [category icon | troops] on the company's colour; a gold
## rim for the retinue or the selected one. `name` (the hovered or selected company) adds a name tab above it.
const BADGE_FS := 8.0  # the badge's text size, in badge units


## The badge's width in badge units.
func _badge_w(f: Font, txt: String) -> float:
	return f.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, int(BADGE_FS)).x + 14.0


func _badge(f: Font, txt: String, cat: String, mine: bool, is_ret: bool, name := "", sel := false, u := 1.0) -> void:
	var col := cat_col(cat)
	var fs := maxi(6, int(roundf(BADGE_FS * u)))
	var tw := f.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var ic := 8.0 * u
	var pad := 2.0 * u
	var r := Rect2(Vector2(-(tw + ic + pad * 3.0) / 2.0, -11.0 * u), Vector2(tw + ic + pad * 3.0, 11.0 * u)).abs()
	r = Rect2(r.position.round(), r.size.round())
	var rim := UIKit.base("GOLD") if is_ret or sel else (col.lightened(0.25) if mine else Color(1.0, 0.35, 0.3))
	if sel:
		# the selected company: a pointer down to its men
		top_layer.draw_colored_polygon(PackedVector2Array([Vector2(-4, 0) * u, Vector2(4, 0) * u, Vector2(0, 5) * u]), PLOT_INK)
		top_layer.draw_colored_polygon(PackedVector2Array([Vector2(-2.5, 0) * u, Vector2(2.5, 0) * u, Vector2(0, 3.5) * u]), rim)
	top_layer.draw_rect(r.grow(1.0), Color(PLOT_INK, 0.85))
	top_layer.draw_rect(r, Color(col.darkened(0.62), 0.95) if mine else Color(0.22, 0.04, 0.05, 0.95))
	top_layer.draw_rect(Rect2(r.position, Vector2(r.size.x, maxf(1.0, roundf(u)))), Color(rim, 0.9))
	top_layer.draw_rect(r, rim, false, 1.0)
	if cat != "":
		var ip := "res://assets/gen/ui/cat_%s.png" % cat
		if ResourceLoader.exists(ip):
			top_layer.draw_texture_rect(UIKit.tex(ip), Rect2((r.position + Vector2(pad, (r.size.y - ic) / 2.0)).round(), Vector2(ic, ic).round()), false)
	var asc := f.get_ascent(fs)
	var by := r.position.y + (r.size.y + asc - f.get_descent(fs) * 0.2) / 2.0
	top_layer.draw_string(f, Vector2(r.position.x + ic + pad * 2.0, roundf(by)), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs,
		UIKit.base("GOLD") if is_ret else Color(1, 1, 1))
	if name != "":
		# the name tab: Barlow at its real size on a slate plate with a parchment rule
		var nf := UIKit.font("body", "base")
		var nfs := maxi(9, int(roundf(9.0 * u)))
		var nw := nf.get_string_size(name, HORIZONTAL_ALIGNMENT_LEFT, -1, nfs).x + 10.0 * u
		var nh := roundf(nfs * 1.35)
		var nr := Rect2(Vector2(roundf(-nw / 2.0), r.position.y - nh - roundf(2.0 * u)), Vector2(roundf(nw), nh))
		top_layer.draw_rect(nr.grow(1.0), Color(PLOT_INK, 0.85))
		top_layer.draw_rect(nr, Color(0.11, 0.12, 0.15, 0.96))
		top_layer.draw_rect(Rect2(nr.position + Vector2(0, nr.size.y - maxf(1.0, roundf(u))), Vector2(nr.size.x, maxf(1.0, roundf(u)))), rim)
		top_layer.draw_string(nf, Vector2(nr.position.x + 5.0 * u, roundf(nr.position.y + (nh + nf.get_ascent(nfs) - nf.get_descent(nfs)) / 2.0)),
			name, HORIZONTAL_ALIGNMENT_LEFT, -1, nfs, Color(0.96, 0.92, 0.84))


## Dress the battlefield with low-poly props in the biome's and the era's look (a war-torn stage under moody light):
## - hills and flanks: grass, flowers, reeds, bushes, rocks, boulders and outcrops;
## - no-man's land: the mess of old battles (by era: blades, arrows, shields, helmets and bones; shot and wrecked guns;
##   wire, sandbags, tank traps and shell crates; wrecked drones and scrap), craters and scorch, a few fires;
## - the enemy's rear: torn banners in their colours, bonfires, supplies; your camp: crates, barrels, a cart, braziers;
## - your plots stay clear (short grass only), so the board reads.
## Fire lights flicker; smoke rises and ash drifts over the field (not on Low effects); every fire throws its embers.
func _dress_field() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = map.w * 7919 + map.h * 31 + run.wave
	var B: Dictionary = Terrain3D.BIOMES[biome]
	var gt := Terrain3D.col(B, "grass")
	var rt := Terrain3D.col(B, "stone")
	var mp := map.size_px()
	var bx0 := map.col_x(map.c_min) - map.colw * 0.6
	var bx1 := map.col_x(map.c_max) + map.colw * 0.6
	var by0 := map.field_px - 6.0
	var by1 := map.row_y(map.rows) + 10.0
	var px0 := play_rect.position.x * U
	var px1 := play_rect.end.x * U
	var nml := Rect2(Vector2(px0 + 10.0, map.enemy_front + 24.0), Vector2(px1 - px0 - 20.0, map.field_px - map.enemy_front - 40.0))
	var on_board := func(p: Vector2) -> bool: return p.x > bx0 and p.x < bx1 and p.y > by0 and p.y < by1
	var rnd_in := func(r: Rect2) -> Vector2: return r.position + Vector2(rng.randf() * r.size.x, rng.randf() * r.size.y)
	var whole := Rect2(Vector2(-400, -500), mp + Vector2(800, 900))
	var in_play := func(p: Vector2) -> bool: return p.x > px0 and p.x < px1 and p.y > 0 and p.y < play_rect.end.y * U
	# -- grass everywhere off the board (thicker on the flanks and hills), short tufts on the board
	var n_grass := int(900 * (0.45 if biome in ["frost", "mars", "desert"] else 1.0))
	for k in n_grass:
		var p: Vector2 = rnd_in.call(whole)
		var kind: String = ["grass_a", "grass_b", "grass_a", "grass_c"][rng.randi() % 4]
		if on_board.call(p):
			if rng.randf() < 0.75:
				continue
			kind = "grass_c"
		_put(kind, p, rng.randf_range(0.8, 1.3), gt.darkened(0.12 + rng.randf() * 0.2), rng)
	for k in (60 if not B["flora"].is_empty() else 0):
		var pf: Vector2 = rnd_in.call(whole)
		if not on_board.call(pf) and not nml.has_point(pf):
			_put(B["flora"][rng.randi() % B["flora"].size()], pf, rng.randf_range(0.9, 1.3), gt, rng)
	if B.get("reeds", false):
		for k in 70:
			var p2: Vector2 = rnd_in.call(whole)
			if not on_board.call(p2) and not nml.has_point(p2):
				_put("reeds", p2, rng.randf_range(0.8, 1.2), gt.darkened(0.1), rng)
	var bushes: Dictionary = B["bush"]
	if not bushes.is_empty():
		for k in 90:
			var pb: Vector2 = rnd_in.call(whole)
			if on_board.call(pb) or nml.has_point(pb) or (in_play.call(pb) and rng.randf() < 0.7):
				continue
			_put(_pick(bushes, rng), pb, rng.randf_range(0.8, 1.4), Color.WHITE, rng)
	# -- rocks: small ones scattered, big ones and boulders on the flanks and hills; outcrops on the hills
	var snowy := biome == "frost"
	for k in 260:
		var p3: Vector2 = rnd_in.call(whole)
		if on_board.call(p3):
			continue
		var kind3: String = ["rock_s", "rock_s", "rock_m"][rng.randi() % 3] if in_play.call(p3) else ["rock_m", "rock_l", "boulder", "rock_l", "rock_flat"][rng.randi() % 5]
		if snowy and kind3 == "boulder":
			kind3 = "boulder_snow"
		_put(kind3, p3, rng.randf_range(0.8, 1.3), rt.darkened(rng.randf() * 0.25), rng)
	var cliffs: Array = B["cliffs"]
	for k in 18:
		var pc := Vector2.ZERO
		match k % 3:
			0:
				pc = Vector2(rng.randf_range(-20.0 * U, mp.x + 20.0 * U), rng.randf_range(-22.0 * U, -9.0 * U))
			1:
				pc = Vector2(px0 - rng.randf_range(9.0, 24.0) * U, rng.randf_range(-10.0 * U, mp.y))
			_:
				pc = Vector2(px1 + rng.randf_range(9.0, 24.0) * U, rng.randf_range(-10.0 * U, mp.y))
		_put(cliffs[rng.randi() % cliffs.size()], pc, rng.randf_range(0.9, 1.6), rt.darkened(rng.randf() * 0.2), rng)
	# -- no-man's land: the mess of old battles, in the era's own debris
	var mess: Array = {"ancient": ["sword_stuck", "spear_stuck", "arrows", "arrows", "helmet", "bones"],
		"gunpowder": ["sword_stuck", "spear_stuck", "cannonballs", "helmet", "bones", "arrows"],
		"modern": ["helmet", "helmet", "spear_stuck", "drum", "skull", "shell_crate", "bones"],
		"future": ["scrap", "scrap", "helmet", "spear_stuck", "skull", "drone_wreck", "scifi_crate"]}[era]
	var lying: Array = {"ancient": ["skeleton", "shield_down", "sword_down", "spear_down"],
		"gunpowder": ["skeleton", "shield_down", "sword_down", "cannon_wreck"],
		"modern": ["skeleton", "sandbags", "barbed_wire", "tank_trap"], "future": ["skeleton", "barrier", "drone_wreck"]}[era]
	var fort: String = {"ancient": "stakes", "gunpowder": "stakes", "modern": "barbed_wire", "future": "barrier"}[era]
	var nm_area := nml.size.x * nml.size.y / 10000.0
	var foe_c := Color8(int(db.deck_f[wave_info["army"]]["colors"][0][0]), int(db.deck_f[wave_info["army"]]["colors"][0][1]), int(db.deck_f[wave_info["army"]]["colors"][0][2]))
	for k in int(nm_area * 2.2):
		var p4: Vector2 = rnd_in.call(nml)
		var r4 := rng.randf()
		if r4 < 0.62:
			_put(mess[rng.randi() % mess.size()], p4, rng.randf_range(0.9, 1.2), foe_c, rng)
		elif r4 < 0.92:
			_put(lying[rng.randi() % lying.size()], p4, 1.0, foe_c, rng)
		else:
			_put(fort, p4, 1.0, foe_c, rng, rng.randf_range(-0.4, 0.4))
	# -- the enemy's rear: torn banners in their colours, supplies; your camp: crates, barrels, a cart
	var ban_c := foe_c.lightened(0.15)
	var rear := Rect2(Vector2(px0, maxf(4.0, map.top_pad - 70.0)), Vector2(px1 - px0, 60.0))
	for k in 14:
		_put("banner_torn" if k % 3 else "banner_pennant", rnd_in.call(rear), rng.randf_range(0.9, 1.2), ban_c.darkened(rng.randf() * 0.3), rng)
	var sup: Array = {"ancient": ["barrel", "crate", "tent_ruin", "sack_pile", "barrel_pile"],
		"gunpowder": ["barrel", "barrel_pile", "crate", "tent_ruin", "cannonballs"],
		"modern": ["shell_crate", "drum", "crate_stack", "sandbags", "tent_ruin"],
		"future": ["scifi_crate", "scifi_crate", "barrier", "pylon", "drone_wreck"]}[era]
	for k in 10:
		_put(sup[rng.randi() % sup.size()], rnd_in.call(rear), 1.0, ban_c, rng)
	var camp := Rect2(Vector2(map.col_x(map.c_min), map.march_y + 20.0), Vector2(map.col_x(map.c_max) - map.col_x(map.c_min), 50.0))
	var mine_sup: Array = {"ancient": ["barrel", "crate", "crate_stack", "sack", "sack_pile"],
		"gunpowder": ["barrel", "barrel_pile", "crate", "crate_stack", "sack_pile"],
		"modern": ["crate", "crate_stack", "shell_crate", "drum", "sandbags"],
		"future": ["scifi_crate", "scifi_crate", "crate", "barrier"]}[era]
	for k in 12:
		_put(mine_sup[rng.randi() % mine_sup.size()], rnd_in.call(camp), 1.0, Color.WHITE, rng)
	_put("cart" if era != "future" else "drone_wreck", camp.position + Vector2(-30, 20), 1.0, Color.WHITE, rng)
	_put("cart_wreck" if era in ["ancient", "gunpowder"] else lying[1], rnd_in.call(nml), 1.0, foe_c, rng)
	if era in ["ancient", "gunpowder"]:
		_put("fence", camp.position + Vector2(-50, 50), 1.0, Color.WHITE, rng, rng.randf_range(-0.2, 0.2))
		_put("palisade", camp.end + Vector2(40, 0), 1.0, Color.WHITE, rng, rng.randf_range(-0.2, 0.2))
	# -- fire: bonfires at the enemy's rear and yours, braziers along your line, a few wrecks burning in no-man's land
	var fires_big: Array = []
	var fires: Array = []
	for k in 3:
		fires_big.append(rnd_in.call(rear))
	for k in 3 + int(_mood().get("fires", 0)):
		fires.append(rnd_in.call(nml))
	fires_big.append(camp.get_center() + Vector2(rng.randf_range(-60, 60), 10))
	for f in fires_big:
		_put("fire_big", f, rng.randf_range(0.85, 1.1), Color.WHITE, rng)
	for f in fires:
		_put("campfire", f, rng.randf_range(0.9, 1.2), Color.WHITE, rng)
	_era_camps(rng, rear, camp, nml, foe_c, fires)  # [era props]
	_dress_camp_line(rng.seed)
	_dress_features(rng, B)  # [open field]
	_dress_detail(rng.seed)
	for lt in torches:
		var tp := Vector2((lt as OmniLight3D).position.x, (lt as OmniLight3D).position.z) * U
		_put("brazier" if era != "future" else "pylon", tp, 1.0, Color.WHITE, rng)
	fire_lights.clear()
	if UIKit.lights_on():
		for f in fires_big + fires:
			if fire_lights.size() >= (6 if not Engine.has_meta("deck_3d_light") and Gfx.level() == Gfx.HIGH else 3):
				break
			var fl := OmniLight3D.new()
			fl.light_color = _mood_col("fire") if _mood().has("fire") else Color(1.0, 0.6, 0.3)
			fl.omni_range = 8.0
			fl.position = BattleCamera.to3d(f, 18.0)
			fl.position.y += hill_h(fl.position.x, fl.position.z)
			props3d.add_child(fl)
			fire_lights.append(fl)
		var fp: Array = []
		for f in _burning:  # every fire on the field: the bonfires, the wrecks, burning ruins and the hamlet's houses
			if fp.size() < (16 if Gfx.level() == Gfx.HIGH else 9):
				fp.append([f])
		_particles(fp, nml)
	_fire_pools(fires_big, fires)  # [era props] the warm light each fire throws on the ground (unlit: every tier)
	# -- the ground remembers: craters, scorch under the fires, mud tracks (painted into the ground's facets: _put)
	for k in int(nm_area * (0.5 if era == "ancient" else 0.9)) + 2:
		_put("crater", rnd_in.call(nml), rng.randf_range(0.8, 1.4) * (1.25 if era == "modern" else 1.0) * 0.6, Color.WHITE, rng)
	for f in fires_big + fires:
		_put("scorch", f, rng.randf_range(0.9, 1.3) * 0.7, Color.WHITE, rng)
	var mud_r := Rect2(Vector2(px0, map.field_px - 40.0), Vector2(px1 - px0, map.march_y - map.field_px + 80.0))
	for k in (4 if biome != "mud" else 14):
		var pm2: Vector2 = rnd_in.call(mud_r)
		if not on_board.call(pm2):
			_put("mud", pm2, 0.8, Color.WHITE, rng)
	if str(B.get("decal", "")) == "scorch":
		for k in 8:
			_put("scorch", rnd_in.call(Rect2(Vector2.ZERO, mp)), rng.randf_range(1.0, 1.6), Color.WHITE, rng)


## The field's close detail, where the cameras look (the play area and a band round it): dense grass tufts and
## flowers, bushes, rocks in three sizes, fallen logs and stumps on the flanks, clumps of trees off the edges, crop rows
## in the crop fields behind fences and dry-stone walls, more of the old battles' broken weapons in no-man's land, and
## fuller camps (tents, banners, stores) behind both armies. All batched (one MultiMesh per kind); Low effects keep about
## a third. Its own random stream, so the rest of the dressing stays put.
func _dress_detail(seed_: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_ ^ 0x7d31
	var B: Dictionary = Terrain3D.BIOMES[biome]
	var gt := Terrain3D.col(B, "grass")
	var rt := Terrain3D.col(B, "stone")
	var bx0 := map.col_x(map.c_min) - map.colw * 0.6
	var bx1 := map.col_x(map.c_max) + map.colw * 0.6
	var px0 := play_rect.position.x * U
	var px1 := play_rect.end.x * U
	var near := Rect2(Vector2(px0 - 6.0 * U, -4.0 * U), Vector2(px1 - px0 + 12.0 * U, map.march_y + 4.0 * U + 60.0))
	var nml := Rect2(Vector2(bx0, map.enemy_front + 24.0), Vector2(bx1 - bx0, map.field_px - map.enemy_front - 40.0))
	var board := Rect2(Vector2(bx0, map.field_px - 6.0), Vector2(bx1 - bx0, map.row_y(map.rows) + 16.0 - map.field_px))
	var flank := func(p: Vector2) -> bool: return p.x < bx0 or p.x > bx1
	var rnd_in := func(r: Rect2) -> Vector2: return r.position + Vector2(rng.randf() * r.size.x, rng.randf() * r.size.y)
	var sparse := biome in ["frost", "mars", "desert", "wasteland", "alien"]
	# grass: fewer, larger, darker clumps off the board and the lanes (many small bright tufts read as specks from the
	# planner's height; the dark battle theme keeps the ground muted). No flowers.
	# [ground] much more of it on Medium and High (swaying, prop3d.gdshader); trampled flat and muddy in no-man's land,
	# dry and straw-coloured on dry ground, frosted on snow
	# (laid out in full on every preset; Low and Medium draw a share of it: _scatter_keep)
	var gk := 3.0
	var gcol := gt
	if biome in ["desert", "badlands", "savanna", "steppe", "mars", "wasteland"]:
		gcol = gt.lerp(Color(0.72, 0.6, 0.36), 0.55)
	elif biome == "frost":
		gcol = gt.lerp(Color(0.84, 0.9, 0.96), 0.5)
	for k in int((520 if not sparse else 220) * gk):
		var p: Vector2 = rnd_in.call(near)
		if board.has_point(p):
			continue
		var s := rng.randf_range(1.2, 1.75)
		if nml.has_point(p):
			if rng.randf() < 0.5:
				continue
			_put(["grass_a", "grass_b", "grass_c"][rng.randi() % 3], p, s, gcol.lerp(Color(0.3, 0.24, 0.16), 0.5), rng, NAN, Vector3(s * 1.2, s * 0.4, s * 1.2))
			continue
		_put(["grass_a", "grass_b", "grass_c"][rng.randi() % 3], p, s, gcol.darkened(0.12 + rng.randf() * 0.22), rng)
	var bushes: Dictionary = B["bush"]
	if not bushes.is_empty():
		for k in 110:
			var p: Vector2 = rnd_in.call(near)
			if flank.call(p):
				_put(_pick(bushes, rng), p, rng.randf_range(0.7, 1.3), Color.WHITE, rng)
	# rocks of several sizes on the flanks, dark (no pale pebbles scattered over the middle)
	for k in 120:
		var p: Vector2 = rnd_in.call(near)
		if not flank.call(p):
			continue
		var kind: String = ["rock_m", "rock_m", "rock_l", "rock_flat", "boulder"][rng.randi() % 5]
		if kind == "boulder" and biome == "frost":
			kind = "boulder_snow"
		_put(kind, p, rng.randf_range(0.8, 1.4), rt.darkened(0.15 + rng.randf() * 0.25), rng)
	# fallen logs and stumps on the flanks (wooded ground), burnt stumps on dead ground
	if float(B["tree_k"]) > 0.3 and biome not in ["mars", "alien"]:
		for k in 34:
			var p: Vector2 = rnd_in.call(near)
			if flank.call(p):
				_put("log_fallen" if k % 2 == 0 else "stump", p, rng.randf_range(0.8, 1.15), Color.WHITE, rng)
	# clumps of trees off the field's edges (past the flanks and behind the enemy)
	var trees: Dictionary = B["trees"]
	if not trees.is_empty():
		for c in 14:
			var cx: float = (px0 - rng.randf_range(1.0, 9.0) * U) if c % 3 == 0 else ((px1 + rng.randf_range(1.0, 9.0) * U) if c % 3 == 1 else rng.randf_range(px0, px1))
			var cz: float = rng.randf_range(-6.0 * U, map.field_px) if c % 3 != 2 else rng.randf_range(-12.0 * U, maxf(0.0, map.top_pad - 50.0))
			for t in rng.randi_range(4, 7):
				var p := Vector2(cx, cz) + Vector2.RIGHT.rotated(rng.randf() * TAU) * sqrt(rng.randf()) * 2.6 * U
				_put(_pick(trees, rng), p, rng.randf_range(0.8, 1.25), Color.WHITE, rng)
	# the crop fields: rows of crops inside, a fence or a dry-stone wall round them
	if feat and biome not in ["frost", "mars", "alien", "wasteland"]:
		var crop := "crop_green" if biome in ["jungle", "marsh", "forest"] else "crop_rows"
		var edge := "wall_field" if biome in ["steppe", "desert", "savanna", "badlands", "pine"] else "fence"
		for f in feat.fields:
			var R: Rect2 = f["rect"]
			var rot := float(f["rot"])
			var c := R.get_center()
			var hs := R.size * 0.5
			var x := -hs.x + 1.6 * U
			while x < hs.x - 1.2 * U:
				var y := -hs.y + 1.3 * U
				while y < hs.y - 1.0 * U:
					_put(crop, c + Vector2(x, y).rotated(rot), 1.0, Color.WHITE, rng, -rot)
					y += 2.6 * U
				x += 3.1 * U
			var seg := (3.0 if edge == "wall_field" else 2.25) * U
			for sd in [-1.0, 1.0]:
				var t := -hs.x + seg * 0.5
				while t < hs.x:
					_put(edge, c + Vector2(t, sd * (hs.y + 4.0)).rotated(rot), 1.0, Color.WHITE, rng, -rot + rng.randf_range(-0.03, 0.03))
					t += seg
	# more of the old battles' wreckage in no-man's land: broken blades and spears, shields, helmets, bones
	var mess: Array = {"ancient": ["arrows", "helmet", "shield_down", "sword_down", "spear_down"],
		"gunpowder": ["cannonballs", "helmet", "shield_down", "sword_down"],
		"modern": ["helmet", "helmet", "shell_crate", "sandbags"],
		"future": ["scrap", "scrap", "helmet", "drone_wreck", "scifi_crate"]}[era]
	var foe: Array = db.deck_f[wave_info["army"]]["colors"][0]
	var foe_c := Color8(int(foe[0]), int(foe[1]), int(foe[2]))
	for k in int(nml.get_area() / 10000.0 * 1.6):
		_put(mess[rng.randi() % mess.size()], rnd_in.call(nml), rng.randf_range(0.9, 1.2), foe_c.darkened(0.35), rng)  # (old, dirty)
	_war_debris(rng, nml, Rect2(Vector2(bx0, map.enemy_front - 60.0), Vector2(bx1 - bx0, map.field_px - map.enemy_front + 80.0)), foe_c, rnd_in)
	# fuller camps: the enemy's tents, banners and stores along their rear; yours behind your line
	var rear := Rect2(Vector2(bx0, maxf(4.0, map.top_pad - 76.0)), Vector2(bx1 - bx0, 40.0))
	var sup: Array = {"ancient": ["barrel", "crate", "sack_pile", "barrel_pile", "cart"],
		"gunpowder": ["barrel", "barrel_pile", "crate", "cannonballs", "cart"],
		"modern": ["shell_crate", "drum", "crate_stack", "sandbags"], "future": ["scifi_crate", "barrier", "pylon"]}[era]
	for k in 6:
		var p: Vector2 = rnd_in.call(rear)
		_put("tent_round" if k % 2 else "tent", p, rng.randf_range(0.9, 1.05), foe_c.lightened(0.15), rng, PI + rng.randf_range(-0.3, 0.3))
		_put("banner", p + Vector2(rng.randf_range(-24, 24), 14.0), 1.0, foe_c.lightened(0.15), rng, rng.randf_range(-0.3, 0.3))
		_put(sup[rng.randi() % sup.size()], p + Vector2(rng.randf_range(-30, 30), rng.randf_range(10, 24)), 1.0, foe_c, rng)
	var mine_c := Color(0.25, 0.38, 0.74)
	var camp := Rect2(Vector2(bx0 + 20.0, map.march_y + 30.0), Vector2(bx1 - bx0 - 40.0, 46.0))
	for k in 5:
		var p: Vector2 = rnd_in.call(camp)
		if absf(p.x - map.gate().x) < 60.0:
			continue  # (the command tent's ground)
		_put("tent_camp" if k % 2 else "tent", p, rng.randf_range(0.9, 1.0), mine_c, rng, rng.randf_range(-0.3, 0.3))
		_put("banner_pennant", p + Vector2(18.0, 10.0), 1.0, mine_c, rng, rng.randf_range(-0.3, 0.3))
		_put(sup[rng.randi() % sup.size()], p + Vector2(rng.randf_range(-26, 26), rng.randf_range(-12, 12)), 1.0, Color.WHITE, rng)


## Your camp's own line of defences, low-poly, standing in the world (they replace the old 2D band of pixel stakes along
## the screen's bottom edge): a palisade (or sandbags, or barriers, by era) along the camp's rear with the gate open
## behind the command tent, and rows of sharpened stakes down both sides of the camp. Clear of the
## board and the march lanes. Its own random stream, so the rest of the dressing stays put.
func _dress_camp_line(seed_: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_ ^ 0x5a7e
	var wall: String = {"ancient": "palisade", "gunpowder": "palisade", "modern": "sandbags", "future": "barrier"}[era]
	var spikes: String = {"ancient": "stakes", "gunpowder": "stakes", "modern": "barbed_wire", "future": "barrier"}[era]
	var seg: float = float({"palisade": 2.95, "sandbags": 1.95, "barrier": 2.0}.get(wall, 2.5)) * U
	var gx := map.gate().x
	var bx0 := map.col_x(map.c_min) - map.colw * 0.9
	var bx1 := map.col_x(map.c_max) + map.colw * 0.9
	var zr := map.march_y + 96.0  # behind the tents
	var x := bx0
	while x < bx1:
		var mid := x + seg * 0.5
		if absf(mid - gx) > 1.6 * U:
			_put(wall, Vector2(mid, zr + rng.randf_range(-3.0, 3.0)), 1.0, Color.WHITE, rng, rng.randf_range(-0.04, 0.04))
		x += seg
	# the stakes down both sides of the camp, angled out
	for sd in [-1.0, 1.0]:
		var ex: float = bx0 - 0.6 * U if sd < 0.0 else bx1 + 0.6 * U
		var z := map.march_y - 10.0
		while z < zr:
			_put(spikes, Vector2(ex + rng.randf_range(-4.0, 4.0), z), rng.randf_range(0.95, 1.1), Color.WHITE, rng,
				PI * 0.5 + sd * rng.randf_range(0.1, 0.3))
			z += 2.4 * U


## [open field] The battlefield's own ground (FieldFeatures): clumps of trees, hedgerows, outcrops (batched props, one
## MultiMesh per kind). The crop fields and the road are the ground's own facet colours, the hills its relief (Terrain3D).
func _dress_features(rng: RandomNumberGenerator, B: Dictionary) -> void:
	if feat == null:
		return
	var trees: Dictionary = B["trees"]
	var bushes: Dictionary = B["bush"]
	var rt := Terrain3D.col(B, "stone")
	var tk := clampf(float(B["tree_k"]), 0.5, 1.5)
	for w in feat.woods:
		var n := int(PI * w.z * w.z / 260.0 * tk)
		for k in n:
			var p: Vector2 = Vector2(w.x, w.y) + Vector2.RIGHT.rotated(rng.randf() * TAU) * sqrt(rng.randf()) * w.z
			if not trees.is_empty():
				_put(_pick(trees, rng), p, rng.randf_range(0.75, 1.2), Color.WHITE, rng)
		if not bushes.is_empty():
			for k in int(n * 0.5):
				var pb: Vector2 = Vector2(w.x, w.y) + Vector2.RIGHT.rotated(rng.randf() * TAU) * w.z * rng.randf_range(0.8, 1.1)
				_put(_pick(bushes, rng), pb, rng.randf_range(0.8, 1.2), Color.WHITE, rng)
	for hd in feat.hedges:
		var a: Vector2 = hd[0]
		var b: Vector2 = hd[1]
		var steps := int(a.distance_to(b) / 9.0)
		for k in steps + 1:
			var p2 := a.lerp(b, float(k) / maxf(1.0, steps)) + Vector2(rng.randf_range(-2, 2), rng.randf_range(-2, 2))
			if not bushes.is_empty():
				_put(_pick(bushes, rng), p2, rng.randf_range(0.9, 1.25), Color.WHITE, rng)
			else:
				_put("rock_m", p2, rng.randf_range(0.8, 1.1), rt, rng)
	for r in feat.rocks:
		for k in rng.randi_range(4, 7):
			var p3: Vector2 = Vector2(r.x, r.y) + Vector2.RIGHT.rotated(rng.randf() * TAU) * sqrt(rng.randf()) * r.z
			_put(["rock_l", "boulder", "rock_m", "rock_l"][rng.randi() % 4], p3, rng.randf_range(0.9, 1.5), rt.darkened(rng.randf() * 0.2), rng)
	# (the crop fields and the road are the ground's own colours: Terrain3D.ground_col)


## [open field] The prop zones of one kind ("village", "farm"; "" = all) for this map, as sim px rects (DeckMap space;
## divide by WorldScale.U for world units). They lie outside the fighting lanes, and no wood or hedge is placed there.
## battlefields.json "zones" per scenario (tools/build_battlefields.py).
func prop_zones(kind := "") -> Array:
	return feat.zones_of(kind) if feat else []


## Smoke rising from the fires and ash drifting across the field. Low-poly like the rest of the field: the smoke is
## faceted puffs (a 20-face ball, flat-shaded, lit by the scene), not pixel sprites; dark and sparse (the dark battle
## theme). Each is one particle system for every fire (the engine draws a system as one MultiMesh). The fires' own
## ember sparks fly in their shader (FireFX), with no particle system.
func _particles(fires: Array, nml: Rect2) -> void:
	var smoke_mat := StandardMaterial3D.new()
	smoke_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	smoke_mat.vertex_color_use_as_albedo = true
	smoke_mat.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX  # (flat normals: the facets show)
	smoke_mat.roughness = 1.0
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.15, 1.0])
	var sc := Color(0.2, 0.19, 0.18)
	if _mood().has("smoke"):  # the stage's mood: smoke lit from below by the fires
		sc = _mood_col("smoke").darkened(0.35)
	fade.colors = PackedColorArray([Color(sc, 0.0), Color(sc, 0.5), Color(sc.lerp(Color(0.32, 0.31, 0.31), 0.6), 0.0)])
	# one smoke system for all the fires (emitting from points at each)
	var smoke_pts := PackedVector3Array()
	for f in fires:
		var pos := BattleCamera.to3d(f[0])
		pos.y = hill_h(pos.x, pos.z) + 0.9
		smoke_pts.append(pos)
	if not fires.is_empty():
		var sm := CPUParticles3D.new()
		var puff := lp_puff(0.55)
		puff.surface_set_material(0, smoke_mat)
		sm.mesh = puff
		sm.amount = (11 if Gfx.level() == Gfx.HIGH else 6) * fires.size()
		sm.lifetime = 6.0
		sm.preprocess = 6.0
		sm.emission_shape = CPUParticles3D.EMISSION_SHAPE_POINTS
		sm.emission_points = smoke_pts
		sm.direction = Vector3(0.25, 1, 0)
		sm.spread = 12.0
		sm.gravity = Vector3(0.15, 0.35, 0)
		sm.initial_velocity_min = 0.5
		sm.initial_velocity_max = 0.9
		sm.particle_flag_rotate_y = true  # (each puff turned its own way, slowly tumbling)
		sm.angle_min = -180.0
		sm.angle_max = 180.0
		sm.angular_velocity_min = -20.0
		sm.angular_velocity_max = 20.0
		sm.scale_amount_min = 0.6
		sm.scale_amount_max = 1.0
		var grow := Curve.new()
		grow.max_value = 3.0
		grow.add_point(Vector2(0, 0.5))
		grow.add_point(Vector2(1, 2.6))
		sm.scale_amount_curve = grow
		sm.color_ramp = fade
		sm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		props3d.add_child(sm)
	# ash drifting over the field: a few dark flakes, clearly ash (no pale motes: the dark battle theme)
	var ash := CPUParticles3D.new()
	var q3 := lp_puff(0.08, 0)  # (tiny dark facets, tumbling)
	var ash_mat := StandardMaterial3D.new()
	ash_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ash_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ash_mat.vertex_color_use_as_albedo = true
	q3.surface_set_material(0, ash_mat)
	ash.mesh = q3
	ash.particle_flag_rotate_y = true
	ash.angle_max = 360.0
	ash.angular_velocity_min = -90.0
	ash.angular_velocity_max = 90.0
	ash.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ash.amount = 36
	ash.lifetime = 10.0
	ash.preprocess = 10.0
	ash.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	var ext := Vector3(play_rect.size.x / 2.0, 3.0, play_rect.size.y / 2.0)
	ash.emission_box_extents = ext
	ash.position = Vector3(play_rect.get_center().x, 3.5, play_rect.get_center().y)
	ash.direction = Vector3(1, -0.1, 0.2)
	ash.spread = 25.0
	ash.gravity = Vector3(0.12, -0.05, 0)
	ash.initial_velocity_min = 0.1
	ash.initial_velocity_max = 0.35
	var ag := Gradient.new()
	ag.set_color(0, Color(0.2, 0.18, 0.17, 0.0))
	ag.add_point(0.2, Color(0.2, 0.18, 0.17, 0.55))
	ag.set_color(ag.get_point_count() - 1, Color(0.2, 0.18, 0.17, 0.0))
	ash.color_ramp = ag
	props3d.add_child(ash)


## A low-poly puff for smoke, dust and embers: an icosahedron (20 faces; `detail` 0 gives an octahedron, 8 faces) of
## radius r, its corners nudged so it reads as a lump, not a gem, with flat normals so each facet takes its own light.
## White vertex colour (the particles' colour ramp tints it). A new mesh each call (the caller sets its material).
static func lp_puff(r: float, detail := 1) -> ArrayMesh:
	var v: Array = []
	var f: Array = []
	if detail <= 0:
		v = [Vector3(1, 0, 0), Vector3(-1, 0, 0), Vector3(0, 1, 0), Vector3(0, -1, 0), Vector3(0, 0, 1), Vector3(0, 0, -1)]
		f = [[0, 2, 4], [4, 2, 1], [1, 2, 5], [5, 2, 0], [4, 3, 0], [1, 3, 4], [5, 3, 1], [0, 3, 5]]
	else:
		var t := (1.0 + sqrt(5.0)) / 2.0
		v = [Vector3(-1, t, 0), Vector3(1, t, 0), Vector3(-1, -t, 0), Vector3(1, -t, 0), Vector3(0, -1, t), Vector3(0, 1, t),
			Vector3(0, -1, -t), Vector3(0, 1, -t), Vector3(t, 0, -1), Vector3(t, 0, 1), Vector3(-t, 0, -1), Vector3(-t, 0, 1)]
		f = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
			[3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
	var rng := RandomNumberGenerator.new()
	rng.seed = 4242 + detail
	for i in v.size():
		v[i] = (v[i] as Vector3).normalized() * r * rng.randf_range(0.82, 1.12) * Vector3(1.0, 0.85, 1.0)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for tri in f:
		var a: Vector3 = v[tri[0]]
		var b: Vector3 = v[tri[1]]
		var c: Vector3 = v[tri[2]]
		var n := (b - a).cross(c - a).normalized()  # (a, b, c counter-clockwise seen from outside once n points out)
		if n.dot(a + b + c) < 0.0:
			n = -n
			var s := b
			b = c
			c = s
		for p in [a, c, b]:  # (Godot's front faces wind clockwise)
			st.set_normal(n)
			st.set_color(Color.WHITE)
			st.add_vertex(p)
	return st.commit()


# ------------------------------------------------------------------ [era props] the era's camp, fires and night lights
# The 13 eras dress the field (scripts/deck/battle_era.gd, design/models3d/props/eras.py): _put swaps each plain
# kind for its era variant; this section adds the camp's racks, stores, wagons and cookfires, the wrecks and obstacles
# in no-man's land, the warm pools of light round the fires and the searchlights' beams; _prop_lamps lights the
# lamp_* faces (windows, lanterns, searchlights) at dusk and night.
var fire_pools: MultiMeshInstance3D


func _era_camps(rng: RandomNumberGenerator, rear: Rect2, camp: Rect2, nml: Rect2, foe_c: Color, fires: Array) -> void:
	if bera == "":
		return
	var walled: bool = str(battlefield.get("fort", "")) != ""
	var cx := map.col_x((map.c_min + map.c_max) / 2.0)
	var half := map.colw * (map.cols * 0.5 + 0.8)
	# the enemy's camp behind their lines: the lineage's grandest tent in the middle, racks, stores, a wagon, cookfires
	var r := rear if not walled else Rect2(rear.position, Vector2(rear.size.x, rear.size.y * 0.45))
	if not walled:
		_put("command_tent", Vector2(cx + rng.randf_range(-20.0, 20.0), r.position.y + 6.0), 1.0, foe_c, rng, rng.randf_range(-0.2, 0.2))
	for k in 6:
		var p := r.position + Vector2(rng.randf() * r.size.x, rng.randf() * r.size.y)
		_put(["weapon_rack@" + bera, "stores@" + bera, "weapon_rack@" + bera, "stores@" + bera, "cart", "tent_round"][k], p, 1.0, foe_c, rng,
			rng.randf_range(-0.4, 0.4))
	for k in 2:
		var cf := r.position + Vector2(r.size.x * (0.3 + 0.4 * k) + rng.randf_range(-30, 30), r.size.y * 0.6)
		_put("campfire", cf, 1.0, Color.WHITE, rng)
		fires.append(cf)
	# no-man's land, off the lanes: the era's broken war machines and field obstacles
	var side_x := func(sd: float) -> float: return cx + sd * rng.randf_range(half, maxf(half + 10.0, nml.size.x * 0.5))
	for k in 2:
		var sd := -1.0 if k % 2 == 0 else 1.0
		_put("siege@" + bera, Vector2(side_x.call(sd), rng.randf_range(nml.position.y + 20.0, nml.end.y - 20.0)), 1.0, foe_c, rng)
	for k in 8:
		var sd := -1.0 if k % 2 == 0 else 1.0
		_put("stakes", Vector2(side_x.call(sd), rng.randf_range(nml.position.y, nml.end.y)), 1.0, foe_c, rng, rng.randf_range(-0.3, 0.3))
	# our camp: a rack and the stores beside the tents (in our colour)
	var mine_c := Color(0.25, 0.38, 0.74)
	_put("weapon_rack@" + bera, camp.position + Vector2(camp.size.x * 0.2, 34.0), 1.0, mine_c, rng, rng.randf_range(-0.2, 0.2))
	_put("stores@" + bera, camp.position + Vector2(camp.size.x * 0.8, 30.0), 1.0, mine_c, rng)


## The ground glow under every fire: one MultiMesh of additive discs (unlit, so it costs no light; it flickers with
## the flames and shows at dusk and night).
func _fire_pools(big: Array, small: Array) -> void:
	var pts: Array = []
	for f in big:
		pts.append([f, 3.2])
	for f in small:
		pts.append([f, 2.0])
	if pts.is_empty():
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var pm := PlaneMesh.new()
	pm.size = Vector2(2.0, 2.0)
	mm.mesh = pm
	mm.instance_count = pts.size()
	for i in pts.size():
		var p: Vector2 = pts[i][0] / U
		var sz: float = pts[i][1]
		mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3(sz, 1.0, sz)), Vector3(p.x, hill_h(p.x, p.y) + 0.05, p.y)))
		mm.set_instance_custom_data(i, Color(0, 0, 0, randf()))
	fire_pools = MultiMeshInstance3D.new()
	fire_pools.multimesh = mm
	fire_pools.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/fire_pool.gdshader")
	fire_pools.material_override = mat
	props3d.add_child(fire_pools)


## A searchlight's beam sweeping no-man's land from a tower top (the industrial wars onward; at most four).
func _era_searchlight(p: Vector2, n: int) -> void:
	if bera not in ["industrial", "artdeco", "coldwar", "future"] or searchlights.size() >= 4 or not UIKit.lights_on():
		return
	var pv := Node3D.new()
	var x := p.x / U
	var z := p.y / U
	pv.position = Vector3(x, hill_h(x, z) + 3.9, z)
	pv.rotation = Vector3(0.32, 0.0, 0.0)
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.12
	cm.bottom_radius = 2.4
	cm.height = 22.0
	cm.radial_segments = 10
	cm.rings = 1
	cm.cap_top = false
	cm.cap_bottom = false
	mi.mesh = cm
	mi.rotation = Vector3(-PI * 0.5, 0.0, 0.0)
	mi.position = Vector3(0.0, 0.0, cm.height * 0.5)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/searchlight.gdshader")
	mat.set_shader_parameter("col", Color(0.55, 0.95, 1.0) if bera == "future" else Color(1.0, 0.96, 0.82))
	mat.set_shader_parameter("len", cm.height)
	mi.material_override = mat
	pv.add_child(mi)
	props3d.add_child(pv)
	var tw := pv.create_tween().set_loops()
	var a := 0.5 + 0.15 * float(n % 3)
	pv.rotation.y = -a if n % 2 else a
	tw.tween_property(pv, "rotation:y", a if n % 2 else -a, 4.5 + float(n % 3)).set_trans(Tween.TRANS_SINE)
	tw.tween_property(pv, "rotation:y", -a if n % 2 else a, 4.5 + float(n % 3)).set_trans(Tween.TRANS_SINE)
	searchlights.append(pv)


## Night lights: lamp_* faces (windows, lanterns, searchlight lenses) glow at dusk and night; the fire pools and the
## searchlight beams show with them.
func _prop_lamps() -> void:
	var tod := str(get_meta("tod", "day"))
	var k: float = {"day": 0.0, "dusk": 0.65, "night": 1.0}.get(tod, 0.0)
	for c in props3d.get_children():
		if c is MultiMeshInstance3D and c.material_override is ShaderMaterial and c != fire_pools:
			(c.material_override as ShaderMaterial).set_shader_parameter("lamps", k)
	if is_instance_valid(fire_pools):
		(fire_pools.material_override as ShaderMaterial).set_shader_parameter("strength", {"day": 0.12, "dusk": 0.6, "night": 1.0}.get(tod, 0.0))
	# the fires (scripts/deck/fire_fx.gd): their glow by the time of day, their colour by the stage's mood
	FireFX.set_glow({"day": 0.3, "dusk": 0.7, "night": 1.0}.get(tod, 0.3))
	FireFX.set_tint(_mood_col("fire"), 0.5 if _mood().has("fire") else 0.0)
	for sl in searchlights:
		(sl as Node3D).visible = tod != "day" and UIKit.lights_on() and not Engine.has_meta("deck_3d_light") and Gfx.level() == Gfx.HIGH
# ------------------------------------------------------------------ [/era props]

## The far distance: layers of ridges behind the enemy's hills and along both flanks (fewer on Low effects).
func _build_backdrop(sz: Vector2) -> void:
	var sh: Shader = load("res://shaders/ridge.gdshader")
	ridges.clear()
	var layers := [
		# [distance past the map edge, height, base, roughness, wooded, colour, snow, aerial, mist, peak width]
		[30.0, 12.0, 0.5, 0.25, 1.0, Color(0.13, 0.17, 0.13), 0.0, 0.0, 0.3, 60.0],
		[70.0, 40.0, 0.5, 0.4, 0.0, Color(0.25, 0.26, 0.32), 0.35, 0.08, 0.35, 90.0],
		[125.0, 84.0, 0.52, 0.46, 0.0, Color(0.34, 0.36, 0.48), 0.8, 0.22, 0.35, 150.0],
	]
	if not UIKit.lights_on():
		layers = layers.slice(0, 2)
	var cx := sz.x / 2.0
	for k in layers.size():
		var L: Array = layers[k]
		var d: float = L[0]
		var h: float = L[1]
		var w: float = sz.x + d * 3.0
		# behind the enemy (north) and along both flanks (west, east)
		for side in 3:
			var mi := MeshInstance3D.new()
			var qm := QuadMesh.new()
			var span: float = w if side == 0 else sz.y + d * 2.0
			qm.size = Vector2(span, h)
			mi.mesh = qm
			var mat := ShaderMaterial.new()
			mat.shader = sh
			mat.set_shader_parameter("col", L[5])
			mat.set_shader_parameter("seed", float(k * 3 + side) * 1.7 + float(map.w))
			mat.set_shader_parameter("base", L[2])
			mat.set_shader_parameter("rough", L[3])
			mat.set_shader_parameter("trees", L[4])
			mat.set_shader_parameter("snow", L[6])
			mat.set_shader_parameter("aerial", L[7])
			mat.set_shader_parameter("mist", L[8])
			mat.set_shader_parameter("peak_w", L[9])
			var dens: float = 6.0 if k == 0 else 3.0  # pixels per world unit: crisp up close, coarser far off
			mat.set_shader_parameter("px", Vector2(span * dens, h * dens))
			mi.material_override = mat
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var y := h / 2.0 + 1.0 - (h * 0.12 if k > 0 else 0.0)
			match side:
				0:
					mi.position = Vector3(cx, y, -d)
				1:
					mi.position = Vector3(-d, y, sz.y / 2.0)
					mi.rotation.y = PI / 2.0
				2:
					mi.position = Vector3(sz.x + d, y, sz.y / 2.0)
					mi.rotation.y = -PI / 2.0
			props3d.add_child(mi)
			ridges.append([mat, L[5], mi.transform.basis.x])


## A weak device keeps the 3D look but drops the costly parts. When frames run slow (the smoothed frame time over
## 1/45 s for SLOW_S): first sun shadows, glow and the extra lights; then dynamic resolution, the 3D rendered at
## RES_STEPS of the screen (scaled up smoothly), a step at a time and never below the preset's render_floor. With time
## to spare for a while (under 1/57 s for FAST_S) the resolution steps back up; shadows stay off for the session.
## A one-off hitch (a frame over HITCH_K times the smoothed time: a first-use load or shader compile, the tab coming
## back) is not "slow": it counts as no more than HITCH_K times the smoothed time.
const RES_STEPS := [1.0, 0.85, 0.75, 0.67, 0.6, 0.5]
var render_scale := 1.0
const SLOW_S := 2.0
const FAST_S := 3.0
const HITCH_K := 2.5
var _fast_t := 0.0
var _ft := 0.0  # the smoothed frame time


func _perf_guard(delta: float) -> void:
	if fixed_dt > 0.0:
		return
	if not is_finite(delta) or delta <= 0.0:
		return
	# (a hitch counts as a few ordinary frames' time at most, both in the average and in the seconds counted slow)
	delta = minf(delta, (_ft if _ft > 0.0 else 1.0 / 60.0) * HITCH_K) if _ft > 0.0 else minf(delta, 1.0 / 30.0)
	_ft = delta if _ft <= 0.0 else lerpf(_ft, delta, 0.06)
	if _ft > 1.0 / 45.0:
		_slow_t += delta
		_fast_t = 0.0
	elif _ft < 1.0 / 57.0:
		_fast_t += delta
		_slow_t = 0.0
	else:
		_slow_t = maxf(0.0, _slow_t - delta)
	if _slow_t > SLOW_S:
		_slow_t = 0.0
		_ft = 0.0
		if sun.shadow_enabled:
			_light_drop()
		elif render_scale > float(Gfx.k("render_floor")) + 0.001:
			render_scale = _res_step(1)
			UnitRender3D.lod_bias = maxf(UnitRender3D.lod_bias, 1.5 if render_scale > 0.7 else 2.0)
			_fit_world_vp()
	elif _fast_t > FAST_S and render_scale < float(Gfx.k("render")) - 0.001:
		_fast_t = 0.0
		render_scale = _res_step(-1)
		_fit_world_vp()


## The next render scale down (d 1) or up (d -1) from here, within the graphics preset's range.
func _res_step(d: int) -> float:
	var at := 0
	for q in RES_STEPS.size():
		if RES_STEPS[q] >= render_scale - 0.001:
			at = q
	var r: float = RES_STEPS[clampi(at + d, 0, RES_STEPS.size() - 1)]
	return clampf(r, float(Gfx.k("render_floor")), float(Gfx.k("render")))


## The first step down: no sun shadows or glow, lighter levels of detail sooner, fewer lights.
func _light_drop() -> void:
	sun.shadow_enabled = false
	env.environment.glow_enabled = false
	Engine.set_meta("deck_3d_light", true)
	if render:
		render.unit_shadows = false
	UnitRender3D.lod_bias = maxf(UnitRender3D.lod_bias, 1.5)
	_cap_lights(3)


## At most n of the fires' lights lit (the nearest the middle of the field first: they are in shot most) and the
## searchlight beams off (emissive stays). Phones start here (lights cost a pass per lit mesh in this renderer).
func _cap_lights(n: int) -> void:
	# [era props]
	for k in range(n, fire_lights.size()):
		(fire_lights[k] as OmniLight3D).visible = false
	for sl in searchlights:
		(sl as Node3D).visible = false
	# [/era props]
	for k in range(2, torches.size()):
		(torches[k] as OmniLight3D).visible = false


## A phone: the effects' phone limits (also on a desktop bench at a phone-shaped window: tests/perf_bench.gd sets
## the "phone_limits" meta, so its phone-size runs measure what a phone draws).
static func is_phone() -> bool:
	return Gfx.phone()


## Size the 3D viewport: the screen's own resolution times render_scale (dynamic resolution), drawn over the whole
## screen with smooth filtering. The camera maps between those pixels and the UI's (logical) coordinates.
func _fit_world_vp() -> void:
	var L := get_viewport().get_visible_rect().size
	var phys := Vector2(get_viewport().size)
	if phys.x <= 0.0 or L.x <= 0.0:
		return
	var S := Vector2i(maxi(16, int(round(phys.x * render_scale))), maxi(16, int(round(phys.y * render_scale))))
	world_vp.size = S
	pixel = phys.x / float(S.x)
	cam.view_scale = L / Vector2(S)
	cam.base_offset = Vector2.ZERO
	cam.snap_h = 0.0
	cam.snap_rect = null
	world_rect.set_anchors_preset(Control.PRESET_TOP_LEFT)
	world_rect.position = Vector2.ZERO
	world_rect.size = L
	cam.view_offset = Vector2.ZERO
	world_rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	var post := world_rect.material as ShaderMaterial
	if post == null:
		post = ShaderMaterial.new()
		post.shader = load("res://shaders/world_post.gdshader")
		world_rect.material = post
	post.set_shader_parameter("lift", plan_lift() if state == "plan" else 1.0)
	if state == "plan":
		post.set_shader_parameter("sat", 1.0)
	cam.apply()


## Planning is for reading the board: dusk and night are lifted (a gamma lift as the world image is drawn, so the darks
## open up and the lights keep their colour); the fight keeps the full mood (start_battle eases it back to 1).
func plan_lift() -> float:
	return {"day": 1.0, "dusk": 1.12, "night": 1.28}.get(str(get_meta("tod", "day")), 1.0)


# ------------------------------------------------------------------ the camera's modes
## The one place the camera changes mode. Each mode drives the rig its own way (plan: the planning framing and the
## player's pan, zoom and turn; tour: the wave's opening tour; battle: the third-person rig over his shoulder, zoomed
## out to the commander's view; the round's end (RoundEnd) drives the rig itself while the field is "done"),
## and every change between them is one eased hand-off of what's on screen into the new mode's rig (position, rotation
## and lens together: BattleCamera.hand_off), so nothing snaps and no two moves fight. Back to planning, the camera is
## cleaned of everything the battle left (beats, peeks, pans, orbit, look-ahead, shake, spring arm) and framed afresh.
var cam_state := "plan"
## (the tour already ends on the battle's own first pose, behind him: that hand-off needs no blend, and a held
## snapshot there could let him walk out of the frame)
const CAM_HANDOFF := {"plan": 1.0, "tour": 0.7, "battle": 0.0}


func cam_mode(m: String) -> void:
	if m == cam_state or cam == null:
		return
	cam_state = m
	match m:
		"plan":
			_cam_clean()
			map_key_fit = ""  # (rebuild frames the army afresh)
			_plan_snap = true
		"battle":
			_yaw_base = cam.yaw  # (the tour ends behind him: the third-person rig takes over from there)
			_yaw_vel = 0.0
			_orbit = Vector2.ZERO
			_arm = 1.0
			_kp_last = king_pos()
			_kv_s = Vector2.ZERO
			_mv_s = Vector2.ZERO
	cam.hand_off(float(CAM_HANDOFF.get(m, 0.8)))


## Everything a battle leaves on the camera, cleared.
func _cam_clean() -> void:
	_beat = {}
	_peek = {}
	free_off = Vector3.ZERO
	free_t = 0.0
	_orbit = Vector2.ZERO
	_orbit_on = false
	_orbit_t = 99.0
	_look = Vector3.ZERO
	_head = Vector2(0, -1)
	_vel_t = Vector3.ZERO
	_vel_d = 0.0
	_yaw_vel = 0.0
	_arm = 1.0
	_act_t = 0.0
	zoom_mul = zoom_goal
	shake = 0.0
	hitstop = 0.0
	slowmo = 0.0
	_dread = 0.0
	_drag = false
	_orbit_drag = false
	_touches.clear()
	_pinch0 = 0.0
	cam.shake = 0.0
	cam.arm = 1.0
	cam.yaw = 0.0
	cam.yaw_limit = deg_to_rad(28.0)
	cam.fov = 36.0
	if vignette:
		vignette.modulate.a = 0.0


## The fight's camera. By default low behind the General, over his shoulder among his men (about 5 m back and 2 m up),
## looking where he faces or walks (smoothed): you are in the fight. Wheel or pinch zooms out smoothly to the
## commander's view (high, framing between him and where the fighting is, with beats: the boss, a flank landing, the
## last few, the end) and further, and back in; F or a double tap returns to his shoulder. The player can pan around
## him in the wide view (it drifts back). Whatever the beat, pan or zoom, while the king lives he stays inside KEEP_BOX
## on screen (_keep_king); a dispatch's peek (peek_at) may look away for a moment. Troops between the lens and him fade
## (unit_vat.gdshader's occlusion).
const ZOOM_MIN := 0.0  # over his shoulder
const ZOOM_MAX := 1.8  # 1 = the commander's view; above it, wider still
const ZOOM_DEFAULT := 0.85  # where a fight opens and a double tap returns: well out, near the commander's view (pinch in for his shoulder)
## The part of the screen the king never leaves in the fight (fractions of its width and height: the middle 70% across
## and 65% down, clear of the HUD at the top).
const KEEP_BOX := Rect2(0.15, 0.22, 0.7, 0.65)
## The shoulder view, in world units (a man is about one unit tall, so 1 m is about 0.55): behind, up, ahead of him
## (where it looks), to the side (over his right shoulder: he stands a little left of centre, in the lower third), its
## field of view (vertical; a classic third-person lens, about 80 degrees across a 16:9 screen).
const SHOULDER := {"back": 2.9, "up": 1.15, "ahead": 2.2, "side": 0.5, "fov": 48.0}
static var zoom_goal := ZOOM_DEFAULT  # the player's zoom (kept from wave to wave)
var _look := Vector3.ZERO  # the lead ahead of the king (world units, smoothed)
var _head := Vector2(0, -1)  # where he faces or walks (sim space, smoothed)
var _kp_last := Vector2.ZERO  # the king's drawn position last frame, and his eased drawn speed (sim units/s)
var _kv_s := Vector2.ZERO
var _peek := {}  # a dispatch's look: {pos (Vector3), t, dur}
## The classic third-person rig (close in): the yaw trailing his heading on a spring, the player's orbit (drag) that
## eases back behind him, and the spring arm that pulls the lens in past trees, walls and hills (CamProbe).
var cam_probe := CamProbe.new()
var _yaw_base := 0.0  # the yaw behind him (sprung toward his heading)
var _yaw_vel := 0.0
var _orbit := Vector2.ZERO  # the player's orbit around him: yaw, pitch (radians)
var _orbit_t := 99.0  # seconds since the last orbit drag
var _orbit_on := false  # a drag is orbiting (a middle-drag, or one finger off the stick close in)
var _arm := 1.0  # the spring arm: how much of the way out the lens is (pulls in fast, eases back out)


## The shoulder pose for a king at kp (sim) heading `h`: [target, dist, pitch, yaw, fov].
func _shoulder_pose(kp: Vector2, h: Vector2) -> Array:
	var k3 := _g3(kp, 1.0)
	var d := h.normalized() if h.length_squared() > 0.0001 else Vector2(0, -1)
	var tgt := k3 + Vector3(d.x, 0.0, d.y) * float(SHOULDER["ahead"]) + Vector3(-d.y, 0.0, d.x) * float(SHOULDER["side"]) \
		+ Vector3(0, 0.55, 0)
	tgt.y = maxf(tgt.y, hill_h(tgt.x, tgt.z) + 0.4)
	var back := float(SHOULDER["back"]) + float(SHOULDER["ahead"])
	var up := float(SHOULDER["up"]) + k3.y - tgt.y + 0.55
	return [tgt, sqrt(back * back + up * up), atan2(up, back), atan2(-d.x, -d.y), float(SHOULDER["fov"])]


func _battle_cam(dt: float) -> void:
	_act_t -= dt
	if _act_t <= 0.0:
		_act_t = 0.3
		_act_pt = _action_point()
	zoom_mul = lerpf(zoom_mul, zoom_goal, 1.0 - exp(-dt * 5.0))
	var e := smoothstep(0.0, 1.0, minf(zoom_mul, 1.0))  # 0 his shoulder, 1 the commander's view
	var kp2 := king_pos()
	var kp := BattleCamera.to3d(kp2)
	# where he heads: his walk when he moves, else where he faces (his drawn speed between the last two ticks)
	var kv := Vector3.ZERO
	# his speed from the drawn (interpolated) position, frame to frame, eased: a tick-stepped speed jolts the view
	# 20 times a second (a jump, a dodge or a new round resets it)
	if dt > 0.0:
		var fv := (kp2 - _kp_last) / dt
		_kp_last = kp2
		if fv.length() > 900.0:
			fv = Vector2.ZERO
			_kv_s = Vector2.ZERO
		_kv_s = _kv_s.lerp(fv, 1.0 - exp(-dt * 9.0))
	if not king_dead and sim.pos_prev.size() > 0:
		var v := _kv_s / U
		if v.length() < 12.0:
			kv = Vector3(v.x, 0.0, v.y)
		# standing, the view keeps the way he last walked: his aim follows the mouse pointer, which is a point on the
		# ground this very view picks, so turning with it chased the pointer round and round (issue #40: wheeled in to his
		# shoulder, the view swung to face the side and the fight went out of sight). A touch screen or the autopilot aims
		# at the nearest foe (no loop): the view still turns with that.
		var hd := Vector2(v.x, v.y) if v.length() > 0.6 else (sim.gen_face if touch_mode or autopilot else Vector2.ZERO)
		if hd.length_squared() > 0.0001:
			var a := lerp_angle(_head.angle(), hd.angle(), 1.0 - exp(-dt * 2.2))
			_head = Vector2.from_angle(a)
	_look = _look.lerp((kv * 0.45).limit_length(3.0), 1.0 - exp(-dt * 2.5))
	# the commander's view
	var want := kp + _look
	if not king_dead:
		want += (kp.lerp(_act_pt, 0.42) - kp).limit_length(7.0)
	want.y = hill_h(want.x, want.z) * 0.75
	var n_alive := 0
	var foes := 0
	var duels := 0
	for i in range(1, sim.n):
		if sim.alive[i] == 1:
			n_alive += 1
			if sim.team[i] == 1:
				foes += 1
			if sim.atk[i] > 0.0:
				duels += 1
	_drum_lv = lerpf(_drum_lv, clampf(duels / 90.0, 0.0, 1.0), 1.0 - exp(-dt * 1.2))
	Sound.drums(_drum_lv if end_t < 0.0 else -1.0)
	Sound.bed(_drum_lv if end_t < 0.0 else -1.0)  # the murmur of the fight, with the men fighting
	var base := lerpf(17.0, 27.0, clampf(n_alive / 160.0, 0.0, 1.0)) * CAM_K
	if foes > 0 and foes <= 5:
		base *= 0.78  # the last few: push in
	var dmul := maxf(1.0, zoom_mul)
	var pitch_goal := BATTLE_PITCH
	if not _beat.is_empty():
		_beat["t"] = float(_beat["t"]) + dt
		var u := clampf(float(_beat["t"]) / float(_beat["dur"]), 0.0, 1.0)
		var env := sin(u * PI) if u < 1.0 else 0.0
		env = minf(1.0, env * 1.6) * e  # (beats belong to the wide view)
		want = want.lerp(_beat["pos"], float(_beat["w"]) * env)
		dmul *= lerpf(1.0, float(_beat["dist"]), env)
		pitch_goal = lerpf(BATTLE_PITCH, float(_beat.get("pitch", BATTLE_PITCH)), env)
		if u >= 1.0:
			_beat = {}
	free_t += dt
	if free_t > 6.0:
		free_off = free_off.lerp(Vector3.ZERO, 1.0 - exp(-dt * 1.5))
	want += free_off * e
	if recentre_btn:
		recentre_btn.visible = free_off.length() > 1.0 and e > 0.5
	# his shoulder, blended with the commander's view by the zoom
	var S := _shoulder_pose(kp2, _head) if not king_dead else [want, base, BATTLE_PITCH, 0.0, 36.0]
	var peek := 0.0
	if not _peek.is_empty():
		_peek["t"] = float(_peek["t"]) + dt
		var pu := clampf(float(_peek["t"]) / float(_peek["dur"]), 0.0, 1.0)
		peek = minf(1.0, sin(pu * PI) * 2.0)
		want = want.lerp(_peek["pos"], peek * 0.85)
		e = maxf(e, peek)
		if pu >= 1.0:
			_peek = {}
	battle_dist = lerpf(float(S[1]), base * dmul, e)
	var goal_t: Vector3 = (S[0] as Vector3).lerp(want, e)
	var r := _damp3(cam.target, goal_t, _vel_t, lerpf(0.22, 0.35, e), dt)
	cam.target = r[0]
	_vel_t = r[1]
	var rd := _damp(cam.dist, battle_dist, _vel_d, lerpf(0.3, 0.6, e), dt)
	cam.dist = rd[0]
	_vel_d = rd[1]
	_shoulder_yaw(float(S[3]), dt)
	cam.pitch = lerpf(cam.pitch, lerpf(float(S[2]) + _orbit.y * (1.0 - e), pitch_goal, e), 1.0 - exp(-dt * 4.0))
	# yaw: behind him close in (sprung, plus the player's orbit); the player's own turn (Z / C) in the wide view
	cam.yaw_limit = lerpf(PI, deg_to_rad(28.0), e)
	if e < 0.999:
		cam.yaw = wrapf(lerp_angle(cam.yaw, _yaw_base + _orbit.x, 1.0 - e), -PI, PI)
	cam.fov = lerpf(float(S[4]), 36.0, e)
	# the spring arm: close in, the lens never passes into a hill, a tree, a wall or a ruin between it and him
	_spring_arm(kp2, dt, e)
	# the levels of detail: close in, more soldiers are near the lens, so the full mesh is kept for the nearest
	UnitRender3D.lod_px = PackedFloat32Array([lerpf(110.0, 64.0, e), lerpf(48.0, 32.0, e), lerpf(24.0, 16.0, e)])
	if render:
		render.occ_on = not king_dead and e < 0.6 and bool(Gfx.k("occ"))
		render.occ_king = _g3(kp2, 1.0) + Vector3(0, 0.6, 0)
	if not king_dead and peek < 0.05:
		_keep_king()
	_dispatch_tick(dt)


## The yaw behind him, trailing his heading on a critically damped spring with a lazy follow: heading away from the
## lens it swings in behind him; sideways it drifts round slowly; walking toward the lens it barely moves (so turning
## back to the fight never spins the world), and it never turns faster than a steady pan (no snap on a sharp turn).
## The player's orbit (a drag) rides on top and eases back behind him a moment after the drag ends.
func _shoulder_yaw(goal: float, dt: float) -> void:
	if king_dead:
		return
	var diff := wrapf(goal - _yaw_base, -PI, PI)
	var w := lerpf(0.2, 1.0, smoothstep(-0.3, 0.75, cos(diff)))
	var r := _damp(0.0, diff, _yaw_vel, 0.45 / w, dt)
	var mx := 2.4  # radians a second at most
	_yaw_base = wrapf(_yaw_base + clampf(float(r[0]), -mx * dt, mx * dt), -PI, PI)
	_yaw_vel = clampf(float(r[1]), -mx, mx)
	_orbit_t += dt
	if not _orbit_on and _orbit_t > 0.8:
		_orbit = _orbit.lerp(Vector2.ZERO, 1.0 - exp(-dt * 2.2))


## The player turns the close view around him (a middle-drag, or a finger off the stick): yaw and a little pitch.
func _orbit_by(rel: Vector2) -> void:
	_orbit.x = wrapf(_orbit.x - rel.x * 0.007, -PI, PI)
	_orbit.y = clampf(_orbit.y + rel.y * 0.003, -0.25, 0.45)
	_orbit_t = 0.0


## The spring arm (close in): from his head out to where the lens wants to be, the first hill, tree, wall or ruin in the
## way pulls the lens in to just short of it (at once), and it eases back out once the way is clear; the wide view
## stands high above it all. BattleCamera.apply moves the eye; the rig itself (target, dist, pitch, yaw) is untouched.
func _spring_arm(kp2: Vector2, dt: float, e: float) -> void:
	if king_dead or e >= 0.95:
		cam.arm = 1.0
		_arm = 1.0
		return
	var head := _g3(kp2, 1.0) + Vector3(0, 0.95, 0)
	var b := Basis.from_euler(Vector3(-cam.pitch, cam.yaw, 0.0))
	var eye := cam.target + b * Vector3(0, 0, cam.dist)
	var f := maxf(0.3, cam_probe.reach(head, eye, hill_h, 0.35))
	_arm = f if f < _arm else lerpf(_arm, f, 1.0 - exp(-dt * 1.8))
	cam.arm = lerpf(_arm, 1.0, smoothstep(0.5, 0.95, e))
	cam.arm_pivot = head


## The messengers: scan the field, show the next dispatch (a banner and a voiced bark), let it fade.
func _dispatch_tick(dt: float) -> void:
	if disp == null or disp_btn == null or state != "battle" or end_t >= 0.0:
		return
	disp.scan(sim.t)
	if _disp_left > 0.0:
		_disp_left -= dt
		disp_btn.modulate.a = clampf(_disp_left / 0.4, 0.0, 1.0)
		if _disp_left <= 0.0:
			disp_btn.visible = false
	var D := disp.next(sim.t)
	if D.is_empty():
		return
	var good := str(D["voice"]) == "bark_cheer"
	disp_btn.text = ("  %s  " % D["text"]).to_upper() if int(D["prio"]) >= 6 else "  %s  " % D["text"]
	disp_btn.modulate = Color(1.0, 0.9, 0.55) if good else Color(1.0, 0.62, 0.55)
	disp_btn.set_meta("pos", D["pos"])
	disp_btn.visible = true
	disp_btn.pivot_offset = disp_btn.size * 0.5
	disp_btn.scale = Vector2(1.15, 1.15)
	disp_btn.create_tween().tween_property(disp_btn, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK)
	_disp_left = 3.2
	Sound.sfx(str(D["voice"]), 0.0, 0.08)


## Tap a dispatch: the camera swings there for a moment, then back to the General.
func _dispatch_tap() -> void:
	if disp_btn and disp_btn.has_meta("pos"):
		peek_at(disp_btn.get_meta("pos"))
	_disp_left = minf(_disp_left, 0.4)


## Whether a sim point is in view (so its blow is worth stopping the fight for).
## How far a sim point is from the middle of the view: 0 under the camera, 1 a screen's width or more away (sounds
## fall off and darken with it).
func _far(p: Vector2) -> float:
	if cam == null:
		return 0.0
	return clampf(p.distance_to(Vector2(cam.target.x, cam.target.z) * U) / maxf(1.0, cam.dist * U * 1.1), 0.0, 1.0)


## A shot loosed or fired (Sim._fire): a bow close by, a volley's hiss further off; the era's guns, near or far.
func _shot_sfx(nm: String, p: Vector2) -> void:
	var f := _far(p)
	if nm == "arrow":
		Sound.sfx("bow" if f < 0.5 else "arrow", -10.0 - 9.0 * f, 0.08)
	elif nm == "shot":
		var gun: String = {"future": "shot_energy", "modern": "shot_rifle"}.get(Sound.era, "shot_musket")
		if f < 0.55 or gun == "shot_energy":
			Sound.sfx(gun, -9.0 - 9.0 * f, 0.08, 1.0 - 0.1 * f)
		else:
			Sound.sfx("shot_far", -9.0 - 6.0 * f, 0.1, 1.15 if gun == "shot_rifle" else 1.0)
	else:
		Sound.sfx("stamp", -14.0)


func _on_screen(p: Vector2) -> bool:
	var L := get_viewport().get_visible_rect().size
	return Rect2(Vector2.ZERO, L).grow(-20.0).has_point(cam.screen_of(p))


func _exit_tree() -> void:
	Sound.drums(-1.0)
	Sound.bed(-1.0)


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and sim:
		_retire_sim(sim)


## A sim the field is done with: its physics holds it back (sim.phys.sim), a reference cycle that would keep both,
## every packed array and RNG in them, alive for good (#67). Broken here so they are freed with their last holder.
static func _release_sim(s: BattleSim) -> void:
	if s and s.phys and s.phys.sim == s:
		s.phys.sim = null


## Release a retired sim once nothing can read it any more: at the start of the next frame. By then the nodes that drew
## it (queued free with it) are gone, and so are this frame's deferred redraws (a CanvasItem's _draw runs as a deferred
## call, after anything deferred before it: a release deferred in the same frame came too early for the shots' heights).
static func _retire_sim(s: BattleSim) -> void:
	var tree := Engine.get_main_loop() as SceneTree
	if tree == null:
		_release_sim(s)
		return
	tree.process_frame.connect(func() -> void: DeckField._release_sim(s), CONNECT_ONE_SHOT)


## A dispatch's look: the camera swings to pos for a moment, then back to the General.
func peek_at(pos: Vector2, dur := 2.4) -> void:
	_peek = {"pos": _g3(pos, 0.75), "t": 0.0, "dur": dur}


## The hard guarantee: where the king would be drawn with this frame's camera; if outside KEEP_BOX, the camera's
## target slides (on the ground) just far enough to bring him back to its edge.
func _keep_king() -> void:
	var L := get_viewport().get_visible_rect().size
	if L.x <= 0.0:
		return
	var box := Rect2(KEEP_BOX.position * L, KEEP_BOX.size * L).grow(-12.0)  # (inset: a shake must not nudge him out)
	var kp := king_pos()
	for it in 3:
		cam.apply()
		var sp := cam.screen_of(kp)
		var cl := Vector2(clampf(sp.x, box.position.x, box.end.x), clampf(sp.y, box.position.y, box.end.y))
		if cl.distance_squared_to(sp) < 0.25:
			return
		var d := (cam.ground_at(sp) - cam.ground_at(cl)) / U
		cam.target += Vector3(d.x, 0.0, d.y)
		free_off += Vector3(d.x, 0.0, d.y)  # (a pan that would push him out goes no further)
		_vel_t = Vector3.ZERO


## Zoom in battle by a factor (wheel notch 1.1, pinch ratio): f > 1 goes out from his shoulder toward the commander's
## view and wider (four notches from one to the other), f < 1 comes back in; eased, remembered for the next waves.
func _battle_zoom(f: float) -> void:
	zoom_goal = clampf(zoom_goal + log(maxf(0.01, f)) * 2.6, ZOOM_MIN, ZOOM_MAX)


## The opening tour's low angle when the enemy stands above you (a ridge, a mesa, dunes, a glacis): [target, dist,
## pitch, yaw, fov] for an eye just behind your board, a man's height up, looking up the slope at their line; or [] on
## level ground.
##
## [maps] Each battlefield archetype (battlefields.json "archetype") has its own establishing shot:
##   storm_hill    low behind your lines, looking up the slope at their line against the sky;
##   hold_ridge    from the crest behind your line, looking down the slope at them forming up below;
##   river         low on your bank, across the water at the ford and their line beyond;
##   castle        low behind your lines, up past their army at the walls and towers behind it;
##   pass          a long lens down the gap between the cliffs at them;
##   plain, ruins  none (the wide shots of the tour show them).
func _drama_pose() -> Array:
	if ter == null:
		return []
	var arch := archetype()
	var e := Vector2(map.col_x((map.c_min + map.c_max) / 2.0), map.enemy_front - map.rowh)
	var cz := map.row_y(map.rows) / U + 1.0  # just behind your rear rank: your army fills the foreground
	var ty := hill_h(e.x / U, e.y / U) * 0.85 + 0.7
	var cy := hill_h(e.x / U, cz) + 1.1
	var yaw := 0.16
	var fov := 26.0
	match arch:
		"storm_hill":
			if float(battlefield.get("rise", 0.0)) < 1.0:
				return []
		"hold_ridge":
			# side on, in profile: your line along the brow on one hand, the slope falling away to their host below
			# on the other, the camera a little above the slope's middle
			var fz := map.field_px / U - 1.0
			var mz := (e.y / U + fz) * 0.5
			var ht := hill_h(e.x / U, fz)
			var hb := hill_h(e.x / U, e.y / U)
			return [Vector3(e.x / U, (ht + hb) * 0.5 + 0.6, mz), maxf(15.0, (fz - e.y / U) * 1.25), 0.2, 1.2, 36.0]
		"river":
			if ter.river.is_empty():
				return []
			var rz := ter.river_z(e.x / U)
			e = Vector2(e.x, (rz - 1.5) * U)  # the ford, their line just beyond it
			ty = 0.1
			cz = map.field_px / U + 1.5  # on your own bank
			cy = hill_h(e.x / U, cz) + 2.6  # high enough to see the water between the banks
			yaw = 0.34
			fov = 30.0
		"castle":
			e = Vector2(e.x, (map.top_pad - map.rowh * 2.0))  # the walls behind their line
			ty = hill_h(e.x / U, e.y / U) + 1.2
			cy = hill_h(e.x / U, cz) + 4.0  # over your own ranks, so their host doesn't hide the walls
			yaw = 0.12
			fov = 30.0
		"pass":
			cy = hill_h(e.x / U, cz) + 1.6
			yaw = 0.0
			fov = 22.0
		_:
			return []
	var dz := cz - e.y / U
	var dy := cy - ty
	return [Vector3(e.x / U, ty, e.y / U), sqrt(dz * dz + dy * dy), atan2(dy, dz), yaw, fov]


## [maps] The map's features for the opening tour to frame: [{pos (world), kind, pose ([target, dist, pitch, yaw,
## fov], as _drama_pose)}]: their crest, your crest (hold_ridge), the ford, the gate, the pass; [] on a plain or ruins.
func map_features() -> Array:
	var D := _drama_pose()
	if D.is_empty():
		return []
	var kind: String = {"storm_hill": "their_crest", "hold_ridge": "your_crest", "river": "ford", "castle": "gate",
		"pass": "pass"}.get(archetype(), archetype())
	return [{"pos": D[0], "kind": kind, "pose": D}]


## [maps] The battlefield's archetype (battlefields.json "archetype"; else by its scenario): storm_hill, hold_ridge,
## river, castle, pass, plain or ruins.
func archetype() -> String:
	var a := str(battlefield.get("archetype", ""))
	if a != "":
		return a
	return Terrain3D.archetype_of(str(battlefield.get("scenario", "open_plain")), float(battlefield.get("rise", 0.0)))


## [ground] The terrain's relief and water for the battle (BattleSim.ground_h / ground_w): slopes slow the climb and
## speed the run down, a blow or a shot from above carries farther and harder, the water slows and stops a charge.
func _ground_relief() -> void:
	if ter == null or sim == null or sim.mw <= 0:
		return
	var gh := PackedFloat32Array()
	gh.resize(sim.mw * sim.mh)
	var gw := PackedByteArray()
	gw.resize(sim.mw * sim.mh)
	var wet := false
	var gk := sim.ground_k
	for y in sim.mh:
		for x in sim.mw:
			var k := y * sim.mw + x
			var wx := (x + 0.5) * sim.tile / U
			var wz := (y + 0.5) * sim.tile / U
			gh[k] = lay_h(wx, wz)
			if lay_wet(wx, wz):
				gw[k] = 1
				wet = true
				if not gk.is_empty():
					gk[k] = minf(gk[k], WATER_SPEED)
	sim.ground_h = gh
	if wet:
		sim.ground_w = gw
		sim.ground_k = gk



static func _ease5(x: float) -> float:
	return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


## Where the fighting is: the middle of every unit swinging or being hit right now (the king if nothing is).
func _action_point() -> Vector3:
	var c := Vector2.ZERO
	var n := 0
	for i in range(1, sim.n):
		if sim.alive[i] == 1 and (sim.atk[i] > 0.0 or sim.hurt[i] > 0.0):
			c += sim.pos[i]
			n += 1
	if n < 3:
		return BattleCamera.to3d(sim.pos[0])
	return BattleCamera.to3d(c / n)


## A short camera beat: lean toward pos (weight w), zoom by dist, over dur seconds (rising then falling).
func cam_beat(pos: Vector2, dur: float, w: float, dist: float, pitch := -1.0) -> void:
	if not _beat.is_empty() and float(_beat.get("prio", 0.0)) >= w:
		return
	_beat = {"pos": BattleCamera.to3d(pos), "t": 0.0, "dur": dur, "w": w, "dist": dist, "prio": w,
		"pitch": pitch if pitch > 0.0 else BATTLE_PITCH}


func recentre() -> void:
	free_off = Vector3.ZERO
	_orbit = Vector2.ZERO
	free_t = 0.0
	zoom_goal = ZOOM_DEFAULT


## Smooth damping (critically damped spring): eases in and out, never overshoots, frame-rate independent.
static func _damp(cur: float, goal: float, vel: float, smooth: float, dt: float) -> Array:
	var omega := 2.0 / maxf(0.0001, smooth)
	var x := omega * dt
	var e := 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
	var change := cur - goal
	var temp := (vel + omega * change) * dt
	return [goal + (change + temp) * e, (vel - omega * temp) * e]


static func _damp3(cur: Vector3, goal: Vector3, vel: Vector3, smooth: float, dt: float) -> Array:
	var omega := 2.0 / maxf(0.0001, smooth)
	var x := omega * dt
	var e := 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
	var change := cur - goal
	var temp := (vel + omega * change) * dt
	return [goal + (change + temp) * e, (vel - omega * temp) * e]


## The overlay draws in world-sized pixels: scale it by how big a sim px is on screen around the camera's target.
func _place_overlay() -> void:
	ov_k = cam.px_per_sim(Vector2(cam.target.x, cam.target.z) * U)
	over.scale = Vector2(ov_k, ov_k)
	if fx:  # (the shots shrink toward true size close in: at the wide battle view 1, at the shoulder about half)
		var ovn := ov_k * 540.0 / maxf(1.0, get_viewport().get_visible_rect().size.y)
		fx.shot_k = clampf(3.0 / maxf(0.01, ovn), 0.5, 1.0)
	# squad banners are labels: keep them readable but small, whatever the zoom
	top_layer.set_meta("bk", clampf(1.8 / ov_k, 0.38, 1.0))
	top_layer.queue_redraw()


func _atmos(dt: float) -> void:
	if atmos:
		var tod: String = get_meta("tod", "day")
		atmos.update(Vector2(cam.target.x, cam.target.z) * U, 60.0 / maxf(4.0, cam.dist), {"day": 0.0, "dusk": 0.3, "night": 0.65}.get(tod, 0.0) * (0.4 if state == "plan" else 1.0), Color(1, 1, 1), dt)
	for k in torches.size():
		var base_e := {"day": 0.0, "dusk": 0.8, "night": 1.6}.get(str(get_meta("tod", "day")), 0.0) as float
		(torches[k] as OmniLight3D).light_energy = base_e * (0.85 + 0.15 * sin(Time.get_ticks_msec() / 160.0 + k * 1.7))
	var tod_k := {"day": 0.5, "dusk": 1.1, "night": 1.8}.get(str(get_meta("tod", "day")), 0.5) as float
	for k in fire_lights.size():
		var ms := Time.get_ticks_msec() / 1000.0
		(fire_lights[k] as OmniLight3D).light_energy = tod_k * (0.8 + 0.12 * sin(ms * 11.0 + k * 2.3) + 0.08 * sin(ms * 23.0 + k))


# ------------------------------------------------------------------ drawing: plots, banners, guides
## Company colours by category (plots, badges): one hue each, readable on any ground.
const CAT_COL := {
	"brawler": Color(0.93, 0.32, 0.27), "reach": Color(1.0, 0.6, 0.2), "ranged": Color(0.46, 0.86, 0.3),
	"support": Color(0.36, 0.7, 1.0), "economy": Color(0.98, 0.86, 0.3), "elite": Color(0.76, 0.46, 0.96),
}
const PLOT_INK := Color(0.04, 0.03, 0.06)        # the dark under-stroke round every plot
const PLOT_LIT := Color(1.0, 0.96, 0.84)          # the bright corners of a free plot
## Badge sizes in screen pixels per badge unit (x UIKit.screen_k on a phone): [floor, ceiling], plain and lit.
const BADGE_U := [0.95, 1.35]
const BADGE_U_LIT := [1.45, 1.8]
var focus_sid := -1  # the selected company (set by the planning screen): its name and plate stand out
var hover_sid := -1  # the company under the pointer


static func cat_col(cat: String) -> Color:
	return CAT_COL.get(cat, Color(0.8, 0.8, 0.8))


## A plot's rectangle snapped to whole ground texels (the live ground layer has one texel per sim px).
func prect(tile: Vector2i, inset: float) -> Rect2:
	var r := trect(tile, inset)
	return Rect2(r.position.round(), r.size.round())


## A one-texel frame (filled strips: crisp at one texel per px, unlike outlined rects).
func plot_frame(layer: CanvasItem, r: Rect2, col: Color, w := 1.0) -> void:
	layer.draw_rect(Rect2(r.position, Vector2(r.size.x, w)), col)
	layer.draw_rect(Rect2(Vector2(r.position.x, r.end.y - w), Vector2(r.size.x, w)), col)
	layer.draw_rect(Rect2(Vector2(r.position.x, r.position.y + w), Vector2(w, r.size.y - w * 2.0)), col)
	layer.draw_rect(Rect2(Vector2(r.end.x - w, r.position.y + w), Vector2(w, r.size.y - w * 2.0)), col)


## Corner brackets (an empty socket's mark, and the selection's).
func plot_corners(layer: CanvasItem, r: Rect2, col: Color, arm := 4.0, w := 1.0) -> void:
	for cx in [0, 1]:
		for cy in [0, 1]:
			var x := r.position.x if cx == 0 else r.end.x - w
			var y := r.position.y if cy == 0 else r.end.y - w
			var hx := r.position.x if cx == 0 else r.end.x - arm
			var vy := r.position.y if cy == 0 else r.end.y - arm
			layer.draw_rect(Rect2(Vector2(hx, y), Vector2(arm, w)), col)
			layer.draw_rect(Rect2(Vector2(x, vy), Vector2(w, arm)), col)


## The board's plots as 3D tiles, rebuilt when the board or the army changes. Free plots are low stone sockets with
## bright corner brackets and a faint cross; occupied plots are bevelled plinths in the company's category colour (the
## retinue's gold-trimmed); the king's plot is a royal plinth with a gold frame and a crown on its near half. Their top
## faces carry the live ground layer, so the hover and selection frames and the routes read on them too. One MultiMesh
## per kind; the whole board sinks into the ground when the fight starts.
func _build_board3d() -> void:
	if board3d == null or map == null:
		return
	for c in board3d.get_children():
		board3d.remove_child(c)  # out of the tree now, so the new tiles keep their names (plot_royal...)
		c.queue_free()
	board3d.position = Vector3.ZERO
	board3d.visible = true
	if not Props3D.available():
		return
	var items := {"plot_socket": [], "plot_plinth": [], "plot_plinth_ret": [], "plot_royal": []}
	var ret := run.retinue_sid()
	var sx := (map.colw - 1.5) / U
	var sz := (map.rowh - 1.5) / U
	# a free socket's floor: a light neutral stone, a little of the region's ground in it (readable on any field)
	var sock_c := Color(0.74, 0.72, 0.66).lerp(Color.html(str(Terrain3D.BIOMES[biome]["g"][0])), 0.3)
	var multi := Battalions.multi(run)
	for tile in run.board.tiles():
		var t: Vector2i = tile
		var c := map.post(t) / U
		var sid := run.board.at(t)
		if sid < 0 and t != run.board.king and not Battalions.on_board(run, t):
			continue  # [battalions hook] only the boxes' plots
		if multi and t != run.board.king and Battalions.at_tile(run, t) >= 0:
			continue  # [open field] from two boxes they stand in formation on open ground (the planner's grid edits them)
		var kind := "plot_socket"
		var tint := sock_c
		if t == run.board.king:
			kind = "plot_royal"
		elif sid >= 0:
			var st := run.stack(sid)
			tint = cat_col(DeckCards.cat(db, st["card"])) if not st.is_empty() else Color(0.7, 0.7, 0.7)
			kind = "plot_plinth_ret" if sid == ret else "plot_plinth"
		var tr := Transform3D(Basis().scaled(Vector3(sx, 1.0, sz)), Vector3(c.x, hill_h(c.x, c.y), c.y))
		items[kind].append([tr, Color(tint.r, tint.g, tint.b, 0.0492)])  # this phase keeps the board's colours true
	for kind in items:
		var mi := Props3D.multimesh(kind, items[kind], false)
		if mi == null:
			continue
		var mat := mi.material_override as ShaderMaterial
		mat.set_shader_parameter("overlay", true)
		mat.set_shader_parameter("overlay_tex", ground_vp.get_texture())
		mat.set_shader_parameter("map_size", map.size_px() / U)
		board3d.add_child(mi)


## The board's plots, flat on the ground (the fallback when the 3D props are missing). Every plot gets a dark under-stroke so
## the grid reads on any ground. Free plots are empty sockets: sunken, bright corner brackets and a faint "+".
## Occupied plots are raised plates in the company's category colour (bevelled, a dark seam between neighbours);
## the general's plot is a royal plate with a gold frame and a crown.
func _draw_plots() -> void:
	if map == null or Props3D.available():
		return  # the plots stand on the field as 3D tiles (_build_board3d); this flat board is the fallback
	var L := plots_layer
	for tile in run.board.tiles():
		var t: Vector2i = tile
		var r := prect(t, 1.0)
		var sid := run.board.at(t)
		if sid < 0 and t != run.board.king and not Battalions.on_board(run, t):
			continue  # [battalions hook] only the boxes' plots
		L.draw_rect(r.grow(1.0), Color(PLOT_INK, 0.55))  # the under-stroke (and the seam between neighbours)
		if t == run.board.king:
			var gold := Color(1.0, 0.84, 0.3)
			L.draw_rect(r, Color(0.16, 0.1, 0.3, 0.85))
			plot_frame(L, r, gold)
			plot_frame(L, r.grow(-1.0), Color(0.55, 0.38, 0.1))
			# a pixel crown in the plot's lower half (the general stands on its upper half)
			var c := Vector2(round(r.get_center().x), r.end.y - 6.0)
			L.draw_rect(Rect2(c + Vector2(-4, 1), Vector2(9, 2)), gold)
			for dx in [-4, 0, 4]:
				L.draw_rect(Rect2(c + Vector2(dx, -2), Vector2(1, 3)), gold)
			L.draw_rect(Rect2(c + Vector2(-2, -1), Vector2(1, 2)), gold)
			L.draw_rect(Rect2(c + Vector2(2, -1), Vector2(1, 2)), gold)
			continue
		if sid >= 0:
			var s := run.stack(sid)
			var col := cat_col(DeckCards.cat(db, s["card"])) if not s.is_empty() else Color(0.7, 0.7, 0.7)
			L.draw_rect(r, Color(col.darkened(0.35), 0.82))
			# the bevel: lit top and left, shaded bottom and right, a bright rim in the company's colour
			L.draw_rect(Rect2(r.position, Vector2(r.size.x, 1)), Color(col.lightened(0.55), 0.95))
			L.draw_rect(Rect2(r.position + Vector2(0, 1), Vector2(1, r.size.y - 1)), Color(col.lightened(0.35), 0.9))
			L.draw_rect(Rect2(Vector2(r.position.x + 1, r.end.y - 2), Vector2(r.size.x - 1, 2)), Color(col.darkened(0.7), 0.9))
			L.draw_rect(Rect2(Vector2(r.end.x - 1, r.position.y + 1), Vector2(1, r.size.y - 3)), Color(col.darkened(0.6), 0.9))
			plot_frame(L, r.grow(-1.0), Color(col, 0.55))
			if sid == run.retinue_sid():
				plot_frame(L, r, UIKit.base("GOLD"))
			continue
		# a free plot: a sunken socket
		L.draw_rect(r, Color(0.02, 0.02, 0.05, 0.22))
		L.draw_rect(Rect2(r.position, Vector2(r.size.x, 1)), Color(0, 0, 0, 0.35))
		L.draw_rect(Rect2(r.position + Vector2(0, 1), Vector2(1, r.size.y - 1)), Color(0, 0, 0, 0.3))
		L.draw_rect(Rect2(Vector2(r.position.x + 1, r.end.y - 1), Vector2(r.size.x - 1, 1)), Color(1, 1, 1, 0.16))
		var ri := r.grow(-1.0)
		plot_corners(L, Rect2(ri.position + Vector2(1, 1), ri.size), Color(PLOT_INK, 0.8), 4.0)  # the corners' shadow
		plot_corners(L, ri, Color(PLOT_LIT, 0.92), 4.0)
		var cc := r.get_center().floor()
		L.draw_rect(Rect2(cc + Vector2(-2, 0), Vector2(5, 1)), Color(PLOT_LIT, 0.35))
		L.draw_rect(Rect2(cc + Vector2(0, -2), Vector2(1, 5)), Color(PLOT_LIT, 0.35))


func _draw_plan() -> void:
	if map == null:
		return
	if state == "plan":
		# your companies show no route of their own: their battalions' routes (BattlePlanner) set where they go
		_draw_enemy_preview()
		if wave_info.get("boss", "") == "lane" and wave_info.has("boss_lane"):
			var bx: int = wave_info["boss_lane"]
			var x := map.col_x(bx)
			plan_layer.draw_rect(Rect2(Vector2(x - map.colw * 1.0, map.top_pad * FLAT), Vector2(map.colw * 2.0, (map.march_y - map.top_pad) * FLAT)), Color(1, 0.15, 0.1, 0.18))
		if wave_info.get("boss", "") == "area":
			for a in wave_info.get("area", []):
				plan_layer.draw_rect(trect(Vector2i(int(a[0]), int(a[1])), 3.0), Color(1, 0.2, 0.15, 0.35))
		if draw_hook.is_valid():
			draw_hook.call(plan_layer)


var _banner3d: KingBanner3D  # the king's banner (his coat of arms, low-poly), standing behind him in world3d
var _banner_h := 0.0  # the height it was built at (rebuilt when his model's height changes; dropped on rebuild)


## The king's banner at his side, turned to the camera so his arms read, hidden while he is down.
func _place_banner() -> void:
	if world3d == null or sim == null or sim.n == 0:
		return
	if sim.alive[0] != 1:
		if _banner3d:
			_banner3d.visible = false
		return
	var hk := 1.0  # his drawn height in world units (the general's model and scale)
	if render and sim.model[0] >= 0 and sim.model[0] < render.mdl_h.size() and render.mdl_h[sim.model[0]] > 0.0:
		hk = render.mdl_h[sim.model[0]] * sim.scl[0]
	var h := hk * 1.35  # (the model's height counts his raised weapon: this stands well over his head)
	if _banner3d == null:
		_banner3d = KingBanner3D.new()
		world3d.add_child(_banner3d)
	if absf(_banner_h - h) > 0.1 * h:  # (not for every small change of his scale: built once per field and size)
		_banner_h = h
		_banner3d.build(db, KingLook.ensure(db, Game.p["bpa"])["arms"], h)
	_banner3d.visible = true
	var kp := king_pos()
	var yaw: float = render.core.yaw[0] if render and render.core.yaw.size() > 0 else PI
	var fwd := Vector3(sin(yaw), 0.0, cos(yaw))
	var side := fwd.cross(Vector3.UP)
	var at := Vector3(kp.x / U, 0.0, kp.y / U) + fwd * 0.05 * hk + side * 0.32 * hk  # (at his side, never between him and the camera)
	at.y = Terrain3D.ground_y(at.x, at.z)
	var to_cam := cam.global_position - at if cam and cam.is_inside_tree() else Vector3(0, 0, 1)
	_banner3d.transform = Transform3D(Basis(Vector3.UP, atan2(to_cam.x, to_cam.z)), at)


func _draw_top() -> void:
	var _p0 := Prof.t()
	_draw_top_i()
	Prof.add("hud.draw_top", _p0)


func _draw_top_i() -> void:
	if sim == null:
		return
	var f := UIKit.font("bold", "base")
	# while planning, a badge over each of your companies: its category colour and icon and its troops, sized to fit its
	# plot so a crowded board stays readable; the hovered and the selected company add their name and draw on top. Not
	# in the fight: there the badges hid the action (the strength bar at the top tells the story)
	var groups3: Array = _battalions() if state == "plan" else []
	var ret := run.retinue_sid()
	var items: Array = []  # [order, centre, troops, cat, is_ret, sid]
	for G3 in groups3:
		var cen := Vector2.ZERO
		var alive_n := 0
		for i in G3["ids"]:
			if sim.alive[i] == 1:
				cen += sim.pos[i]
				alive_n += 1
		if alive_n == 0:
			continue
		cen /= float(alive_n)
		var sid := int(G3.get("sid", -1))
		var lit := sid >= 0 and (sid == focus_sid or sid == hover_sid)
		items.append([cen.y + (100000.0 if lit else 0.0), cen, int(round(alive_n * float(G3["per"]))), str(G3.get("cat", "")), sid == ret, sid])
	items.sort_custom(func(a, b): return a[0] < b[0])  # back to front; the hovered and selected last
	# the badges are drawn in screen pixels (the layer's scale undone), their text at its real size: crisp at any zoom.
	# Their size follows the zoom between a floor and a ceiling (never huge up close, never unreadable far out), and a
	# plain badge never grows wider than its plot, so a packed board stays a tidy grid that doesn't overlap.
	var sk := UIKit.screen_k()  # (a phone's virtual pixels are smaller: keep the same size on the glass)
	var inv := Vector2.ONE / maxf(0.001, ov_k)
	for it in items:
		var cen: Vector2 = it[1]
		var sid: int = it[5]
		var lit: bool = sid == focus_sid or sid == hover_sid
		var dk := depth_k(cen)
		var txt := str(it[2])
		var u := clampf(ov_k * dk * 0.7, BADGE_U[0], BADGE_U[1]) * sk
		var nm := ""
		if lit:
			var S := run.stack(sid)
			nm = DeckCards.title(db, S["card"]) if not S.is_empty() else ""
			u = clampf(ov_k * dk * 0.9, BADGE_U_LIT[0], BADGE_U_LIT[1]) * sk  # the hovered or selected one: a size up
		else:
			var plot_px := absf(gs(cen + Vector2(map.colw * 0.5, 0)).x - gs(cen - Vector2(map.colw * 0.5, 0)).x) * ov_k
			u = minf(u, plot_px * 0.92 / _badge_w(f, txt))
		var at := gs(cen) - Vector2(0, 18.0 * clampf(dk * ov_k, 0.6, 2.4)) / maxf(0.001, ov_k)
		top_layer.draw_set_transform(at, 0.0, inv)
		_badge(f, txt, it[3], true, it[4], nm, sid == focus_sid, u)
		top_layer.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# the king's banner: his coat of arms on a pole behind him, low-poly in the 3D world (KingBanner3D)
	_place_banner()
	# (while planning the enemy carries no plates: the planner outlines each company and names the one under the pointer)
	# boss lane telegraph during the battle
	if state != "plan" and boss >= 0 and sim.alive[boss] == 1 and wave_info.get("boss", "") == "lane":
		var bx := sim.pos[boss].x
		var y0 := sim.pos[boss].y
		_safe_poly(top_layer, PackedVector2Array([gs(Vector2(bx - 14, y0)), gs(Vector2(bx + 14, y0)), gs(Vector2(bx + 14, map.march_y)), gs(Vector2(bx - 14, map.march_y))]), Color(1, 0.1, 0.05, 0.08))


## Fill a polygon only when it is a real one. Points projected through the 3D camera (gs) fold over when one end lies
## past the horizon or behind the camera (the boss lane when the camera swings, e.g. after the king falls), and a fold,
## a zero-length arrow or repeated points make the renderer log "triangulation failed" every frame.
static func _safe_poly(ci: CanvasItem, pts: PackedVector2Array, col: Color) -> void:
	if pts.size() >= 3 and not Geometry2D.triangulate_polygon(pts).is_empty():
		ci.draw_colored_polygon(pts, col)


# ------------------------------------------------------------------ input (the king)
func _gather_input() -> Dictionary:
	var mv := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		mv.x -= 1
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		mv.x += 1
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
		mv.y -= 1
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
		mv.y += 1
	if mv != Vector2.ZERO:
		mv = mv.normalized()
	if stick and stick.vector != Vector2.ZERO:
		mv = stick.vector
	mv = mv.rotated(-cam.yaw)  # "up" walks away from the camera, however the view is turned
	var aim := Vector2.ZERO
	var attack: bool = btn.has("attack") and btn["attack"].held
	var block: bool = btn.has("block") and btn["block"].held
	if touch_mode:
		var j := sim.nearest(sim.pos[0], float(db.act["general"]["autoaim"]), 1)
		if j >= 0:
			aim = (sim.pos[j] - sim.pos[0]).normalized()
	else:
		aim = ground_mouse() - sim.pos[0]
		if not _over_hud():
			attack = attack or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
			block = block or Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT)
	var dodge := _edge("space", Input.is_physical_key_pressed(KEY_SPACE)) or bool(_key_prev.get("dodge_btn", false))
	_key_prev["dodge_btn"] = false
	# his feet: he picks up speed and leans round a turn over a few ticks instead of jumping to full pace in a new
	# direction (a dodge still goes exactly where the stick points)
	if dodge or king_dead:
		_mv_s = mv
	else:
		var k := (MOVE_ACCEL if mv.length() >= _mv_s.length() else MOVE_DECEL) / sim_hz
		var da := wrapf(mv.angle() - _mv_s.angle(), -PI, PI) if mv != Vector2.ZERO and _mv_s.length() > 0.05 else 0.0
		if absf(da) > 0.05 and absf(da) < 2.4:
			# a turn: the walk swings round toward the stick (quick, never a snap) while the pace eases to the stick's
			var sw := clampf(da, -MOVE_TURN / sim_hz, MOVE_TURN / sim_hz)
			_mv_s = Vector2.from_angle(_mv_s.angle() + sw) * move_toward(_mv_s.length(), mv.length(), k)
		else:
			_mv_s = _mv_s.move_toward(mv, k)  # (starting, stopping, or an about-face: through a stop)
	mv = _mv_s
	# Q / E: the king's relics
	if _edge("q", Input.is_physical_key_pressed(KEY_Q)):
		gen.use_ability("relic1", _aim_point())
	if _edge("e", Input.is_physical_key_pressed(KEY_E)):
		gen.use_ability("relic2", _aim_point())
	var keys := [KEY_1, KEY_2, KEY_3, KEY_4]
	var cmds := ["rally", "charge", "hold", "retreat"]
	for k in 4:
		if _edge("c%d" % k, Input.is_physical_key_pressed(keys[k])):
			command(cmds[k])
	return {"move": mv, "aim": aim, "attack": attack, "block": block, "dodge": dodge}


## The scripted king for tests and bots: holds near the middle of the line, fights what comes close, falls back when hurt.
func _auto_input() -> Dictionary:
	var kp := sim.pos[0]
	# the autopilot king rides just behind his army's centre
	var home := Vector2(map.col_x((map.c_min + map.c_max) / 2.0), map.row_y(run.board.rows) + 8.0)
	var cen := Vector2.ZERO
	var nc := 0
	for i in range(1, sim.n):
		if sim.team[i] == 0 and sim.alive[i] == 1:
			cen += sim.pos[i]
			nc += 1
	if nc > 0:
		home = cen / nc + Vector2(0, 50.0)
	var mv := Vector2.ZERO
	var aim := Vector2.ZERO
	var tap := false
	if sim.hp[0] < sim.mhp[0] * 0.35:
		mv = (map.gate() - kp).limit_length(1.0)
	else:
		var j := sim.nearest(kp, 120.0, 1)
		if j >= 0 and sim.pos[j].distance_to(home) < 170.0:
			var d := sim.pos[j] - kp
			aim = d.normalized()
			if d.length() > 22.0:
				mv = d.normalized()
			tap = true
		elif kp.distance_to(home) > 10.0:
			mv = (home - kp).normalized()
	return {"move": mv, "aim": aim, "attack": false, "tap_attack": tap, "block": false, "dodge": false}


func _edge(key: String, down: bool) -> bool:
	var was: bool = _key_prev.get(key, false)
	_key_prev[key] = down
	return down and not was


func _over_hud() -> bool:
	var c := get_viewport().gui_get_hovered_control()
	return c != null and c.mouse_filter == Control.MOUSE_FILTER_STOP


func _aim_point() -> Vector2:
	if not touch_mode:
		return ground_mouse()
	var j := sim.nearest(sim.pos[0], 260.0, 1)
	return sim.pos[j] if j >= 0 else sim.pos[0] + gen.aim * 150.0


## Rally, Charge, Hold, Retreat: they only move the retinue. The other squads keep their plots.
func command(c: String) -> void:
	if state != "battle":
		return
	if run.retinue_sid() < 0:
		_toast("You lead alone: pick a retinue squad while planning.", UIKit.DIM)
		return
	var p := _aim_point()
	if sim.command(c, p):
		var KC := KingLook.ensure(db, Game.p["bpa"])
		if c == "charge" or c == "rally":
			Sound.sfx("cry_%d" % int(KC.get("voice", 0)), 1.0, 0.0, float(KC.get("pitch", 1.0)))
		if c == "charge":
			Sound.sfx(Sound.of_era("warcry"), -5.0, 0.03, 1.04)  # the retinue takes up the cry
			Sound.sfx("charge", -6.0)
		else:
			Sound.sfx("drum", -6.0)
		if c == "charge":
			fx.marker(p, 30.0, Color(1, 0.6, 0.2))
		UIKit.buzz(20)


func _unhandled_input(e: InputEvent) -> void:
	if state == "intro" and e.is_pressed() and not e.is_echo() and (e is InputEventKey or e is InputEventMouseButton or e is InputEventScreenTouch or e is InputEventJoypadButton):
		_intro_skip = true
	if e is InputEventScreenTouch and not touch_mode:
		touch_mode = true
		if stick:
			stick.visible = state == "battle"
	if state == "plan":
		_plan_cam_input(e)
		return
	if state != "battle":
		return
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_ESCAPE:
		menu_requested.emit()
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_F:
		recentre()
	# close in, a middle-drag (or one finger off the stick and the buttons) orbits round him; wide, it pans the view
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_MIDDLE:
		_drag = e.pressed
		_orbit_on = e.pressed and zoom_mul < 0.5 and not king_dead
	elif e is InputEventMouseMotion and _drag:
		if _orbit_on:
			_orbit_by(e.relative)
		else:
			_free_pan(e.position - e.relative, e.position)
	elif e is InputEventScreenTouch:
		if e.pressed:
			_touches[e.index] = e.position
		else:
			_touches.erase(e.index)
		_pinch0 = 0.0
		_orbit_on = _touches.size() == 1 and zoom_mul < 0.5 and not king_dead and _orbit_finger_ok(e.index, e.position)
	elif e is InputEventScreenDrag and _touches.has(e.index):
		var prev: Vector2 = _touches[e.index]
		_touches[e.index] = e.position
		if _touches.size() == 1 and _orbit_on:
			_orbit_by(e.relative)
		if _touches.size() == 2:
			var ps: Array = _touches.values()
			var d: float = (ps[0] as Vector2).distance_to(ps[1])
			if _pinch0 > 0.0:
				_battle_zoom(_pinch0 / maxf(1.0, d))
			_pinch0 = d
			_free_pan(prev, e.position, 0.5)
	if e is InputEventScreenTouch and e.pressed and e.double_tap:
		recentre()
	if e is InputEventMagnifyGesture:
		_battle_zoom(1.0 / maxf(0.01, e.factor))
	if e is InputEventMouseButton and e.pressed:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP:
			_battle_zoom(1.0 / 1.1)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_battle_zoom(1.1)


## Planning view: wheel zooms toward the cursor, middle-drag pans, right-drag (or Q/E) turns the view around the field;
## two fingers pan, pinch and twist. WASD/arrows pan (in plan_pan).
func _plan_cam_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		if e.pressed and e.button_index == MOUSE_BUTTON_WHEEL_UP:
			_zoom_at(1.12, e.position)
		elif e.pressed and e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_zoom_at(1.0 / 1.12, e.position)
		elif e.button_index == MOUSE_BUTTON_MIDDLE:
			_drag = e.pressed
		elif e.button_index == MOUSE_BUTTON_RIGHT:
			_orbit_drag = e.pressed
	elif e is InputEventMouseMotion and _drag:
		_pan_screen(e.position - e.relative, e.position)
	elif e is InputEventMouseMotion and _orbit_drag:
		cam.end_blend()
		cam.yaw -= e.relative.x * 0.006
		cam.apply()
	elif e is InputEventMagnifyGesture:
		_zoom_at(e.factor, e.position)
	elif e is InputEventPanGesture:
		_pan_screen(e.position, e.position - e.delta * 8.0)
	elif e is InputEventScreenTouch:
		if e.pressed:
			_touches[e.index] = e.position
		else:
			_touches.erase(e.index)
		_pinch0 = 0.0
		_orbit_drag = _touches.size() >= 2
	elif e is InputEventScreenDrag and _touches.has(e.index):
		var prev: Vector2 = _touches[e.index]
		_touches[e.index] = e.position
		if _touches.size() == 2:
			var ps: Array = _touches.values()
			var a: Vector2 = ps[0]
			var b2: Vector2 = ps[1]
			var d: float = a.distance_to(b2)
			var ang := (b2 - a).angle()
			if _pinch0 > 0.0:
				_zoom_at(d / _pinch0, (a + b2) / 2.0)
				if not cam.ortho:
					cam.yaw -= wrapf(ang - float(get_meta("twist", ang)), -PI, PI)
			_pinch0 = d
			set_meta("twist", ang)
			_pan_screen(prev, e.position, 0.5)
			get_viewport().set_input_as_handled()


## Whether a finger may orbit the close view: not the stick's, and not one that came down on a button.
func _orbit_finger_ok(idx: int, at: Vector2) -> bool:
	if stick and (stick.finger == idx or (stick.is_visible_in_tree() and stick.get_global_rect().has_point(at))):
		return false
	for k in btn:
		var c := btn[k] as Control
		if c and c.is_visible_in_tree() and c.get_global_rect().grow(8.0).has_point(at):
			return false
	return true


## In battle: drag the view away from the fight (it drifts back after a few seconds; Recentre or F snaps back).
func _free_pan(a: Vector2, b: Vector2, factor := 1.0) -> void:
	var d := (cam.ground_at(a) - cam.ground_at(b)) * factor / U
	free_off += Vector3(d.x, 0.0, d.y)
	free_off = free_off.limit_length(10.0 * maxf(0.3, zoom_mul))  # a look around him (_keep_king holds him in the frame)
	free_t = 0.0


## Drag the ground under the cursor from screen point a to b (factor < 1 for two-finger drags, each finger half).
func _pan_screen(a: Vector2, b: Vector2, factor := 1.0) -> void:
	_plan_goal = []
	cam.end_blend()  # (the player has the camera)
	var ga := cam.ground_at(a)
	var gb := cam.ground_at(b)
	var d := (ga - gb) * factor / U
	cam.target += Vector3(d.x, 0.0, d.y)
	_clamp_target()
	cam.apply()


## Zoom toward a screen point: the ground under it stays put.
func _zoom_at(f: float, screen_p: Vector2) -> void:
	_plan_goal = []
	cam.end_blend()
	var before := cam.ground_at(screen_p)
	cam.dist = clampf(cam.dist / f, 6.0, 140.0)
	cam.apply()
	var after := cam.ground_at(screen_p)
	var d := (before - after) / U
	cam.target += Vector3(d.x, 0.0, d.y)
	_clamp_target()
	cam.apply()


func _clamp_target() -> void:
	var mp := map.size_px() / U
	cam.target.x = clampf(cam.target.x, 0.0, mp.x)
	cam.target.z = clampf(cam.target.z, 0.0, mp.y)


func plan_pan(dt: float) -> void:
	var mv := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		mv.x -= 1
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		mv.x += 1
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
		mv.y -= 1
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
		mv.y += 1
	var turn := 0.0
	if Input.is_physical_key_pressed(KEY_Q):
		turn += 1.0
	if Input.is_physical_key_pressed(KEY_E):
		turn -= 1.0
	_orbit_drag = _orbit_drag or turn != 0.0
	if turn != 0.0:
		cam.yaw += turn * 1.2 * dt
	elif not Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) and _touches.size() < 2:
		_orbit_drag = false
	if mv != Vector2.ZERO or turn != 0.0:
		cam.end_blend()
	if mv != Vector2.ZERO:
		var m := mv.rotated(-cam.yaw) * 26.0 * dt * cam.dist / 30.0
		cam.target += Vector3(m.x, 0.0, m.y)
		_clamp_target()


# ------------------------------------------------------------------ the battle HUD
func _build_hud() -> void:
	hud = CanvasLayer.new()
	hud.layer = 12
	hud.visible = false
	add_child(hud)
	hud_root = Control.new()
	hud_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	UIKit.region(hud_root, "battle")  # the battle HUD: Slate & Parchment
	hud.add_child(hud_root)
	# a red edge when the king is badly hurt
	vignette = TextureRect.new()
	var gt := GradientTexture2D.new()
	var gr := Gradient.new()
	gr.set_color(0, Color(0.8, 0.0, 0.0, 0.0))
	gr.set_color(1, Color(0.7, 0.0, 0.0, 0.75))
	gr.add_point(0.55, Color(0.8, 0.0, 0.0, 0.0))
	gt.gradient = gr
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5)
	gt.fill_to = Vector2(1.0, 0.5)
	vignette.texture = gt
	vignette.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vignette.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	vignette.stretch_mode = TextureRect.STRETCH_SCALE
	vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vignette.modulate.a = 0.0
	hud_root.add_child(UIKit.vignette(0.35))  # a light dark edge behind the HUD
	hud_root.add_child(vignette)
	# top left: the king
	var kp := PanelContainer.new()
	kp.add_theme_stylebox_override("panel", UIKit.sbt("panel_main", 5, Vector4(10, 6, 10, 6)))
	king_plate = kp
	kp.position = Vector2(8, 8)
	kp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(kp)
	var kv := VBoxContainer.new()
	kv.add_theme_constant_override("separation", 2)
	kv.mouse_filter = Control.MOUSE_FILTER_IGNORE
	kp.add_child(kv)
	var kh := HBoxContainer.new()
	kh.mouse_filter = Control.MOUSE_FILTER_IGNORE
	kv.add_child(kh)
	var crown := UIKit.tex_rect(UIKit.icon("crown"), 1.5)
	crown.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	kh.add_child(crown)
	king_lbl = UIKit.title_label(KingLook.full_name(KingLook.ensure(db, Game.p["bpa"])).to_upper(), 22, UIKit.INK)
	kh.add_child(king_lbl)
	king_bar = UIKit.bar("red", 10)
	king_bar.custom_minimum_size.x = 220
	kv.add_child(king_bar)
	ret_lbl = UIKit.label("", 12, UIKit.DIM)
	kv.add_child(ret_lbl)
	# top centre: the wave
	var tc := VBoxContainer.new()
	tc.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	tc.position = Vector2(-230, 6)
	tc.custom_minimum_size = Vector2(460, 0)
	tc.add_theme_constant_override("separation", 2)
	tc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(tc)
	var wp := PanelContainer.new()
	wp.add_theme_stylebox_override("panel", UIKit.sbt("chip_dark", 3, Vector4(12, 0, 12, 2)))
	wp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	wp.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	tc.add_child(wp)
	var wh := HBoxContainer.new()
	wh.add_theme_constant_override("separation", 8)
	wh.mouse_filter = Control.MOUSE_FILTER_IGNORE
	wp.add_child(wh)
	wave_lbl = UIKit.label("", 26, UIKit.INK)
	wave_lbl.add_theme_font_override("font", UIKit.font("num"))
	wh.add_child(wave_lbl)
	# the troop counters live on the ends of the tug of war now (kept, hidden, for their pop animations' callers)
	camp_chip = UIKit.chip("crown", "", 15, Color(0.6, 1.0, 0.6))
	camp_chip.visible = false
	wh.add_child(camp_chip)
	foes_chip = UIKit.chip("skull", "", 15, Color(1.0, 0.65, 0.6))
	foes_chip.visible = false
	wh.add_child(foes_chip)
	flank_chip = UIKit.chip("charge", "", 13, UIKit.GOLD)
	flank_chip.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	wh.add_child(flank_chip)
	# the tug of war: one wide bar the two armies push across
	tug = BattleTug.new()
	tug.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	tug.custom_minimum_size = Vector2(520, 42)
	tc.add_child(tug)
	boss_box = VBoxContainer.new()
	boss_box.visible = false
	boss_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tc.add_child(boss_box)
	boss_lbl = UIKit.label("", 18, UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER)
	boss_lbl.add_theme_font_override("font", UIKit.font("title"))
	boss_box.add_child(boss_lbl)
	boss_bar = UIKit.bar("violet", 10)
	boss_bar.custom_minimum_size.x = 440
	boss_box.add_child(boss_bar)
	toast_box = VBoxContainer.new()
	toast_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tc.add_child(toast_box)
	disp_btn = UIKit.button("", _dispatch_tap, 17, Vector2(0, 38))
	disp_btn.name = "Dispatch"
	disp_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	disp_btn.visible = false
	tc.add_child(disp_btn)
	# top right: pause
	var pb := UIKit.style(UIKit.button("II", func(): menu_requested.emit(), 18, Vector2(44, 40)), "seal")
	recentre_btn = UIKit.button("Recentre (F)", recentre, 14, Vector2(124, 40))
	recentre_btn.name = "Recentre"
	recentre_btn.visible = false
	pb.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	pb.position = Vector2(-60, 10)
	hud_root.add_child(pb)
	recentre_btn.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	recentre_btn.position = Vector2(-200, 10)
	hud_root.add_child(recentre_btn)
	# the intro banner
	var bc := CenterContainer.new()
	bc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(bc)
	banner = PanelContainer.new()
	banner.visible = false
	banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	banner.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	bc.add_child(banner)
	# bottom: stick, combat and retinue buttons
	var bl := Control.new()
	bl.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	bl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(bl)
	stick = Joystick.new()
	bl.add_child(stick)
	stick.position = Vector2(16, -stick.size.y - 8)
	stick.visible = touch_mode
	var br := Control.new()
	br.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	br.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(br)
	var add_btn := func(id: String, icon_name: String, lbl: String, key: String, r: float, at: Vector2) -> TouchButton:
		var tb := TouchButton.new().setup(icon_name, lbl, key, r)
		tb.position = at - Vector2(r, r)
		br.add_child(tb)
		btn[id] = tb
		return tb
	add_btn.call("attack", "attack", "", "LMB", 52.0, Vector2(-78, -82))
	add_btn.call("block", "block", "Block", "RMB", 34.0, Vector2(-182, -46))
	add_btn.call("dodge", "dodge", "Dodge", "Spc", 34.0, Vector2(-70, -186))
	btn["dodge"].pressed.connect(func(): _key_prev["dodge_btn"] = true)
	# the retinue's commands sit right under the king's plate
	var cl := Control.new()
	cl.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
	cl.position = Vector2(8, 104)
	cl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(cl)
	var cmds := ["rally", "charge", "hold", "retreat"]
	for k in cmds.size():
		var c: String = cmds[k]
		var r := 24.0
		var tb := TouchButton.new().setup(c, db.act["commands"][c]["name"], str(k + 1), r)
		tb.position = Vector2(28 + k * 58, 26) - Vector2(r, r)
		cl.add_child(tb)
		btn[c] = tb
		btn[c].pressed.connect(command.bind(c))
	# the labels' drop shadows drawn by twins (ShadowTwin): the same look, a few draw calls a label instead of two a letter
	ShadowTwin.watch(hud_root)


## The battle HUD, HUD_DT apart (5 Hz): every count and the tug of war from one pass over the soldiers (troops per
## soldier looked up by squad from a packed table), each label and chip set only when its text changes. The king's and
## the boss's bars follow every frame (_hud_bars).
const HUD_DT := 0.2
var _sq_per := PackedFloat32Array()  # sim squad -> troops per soldier (-1: no company of yours)
var _hud_txt := {}  # label key -> the text it shows


func _hud_text(key: String, node: Control, text: String) -> void:
	if _hud_txt.get(key, null) == text:
		return
	_hud_txt[key] = text
	if node is Label:
		(node as Label).text = text
	else:
		UIKit.chip_set(node as PanelContainer, text)


func _hud_bars() -> void:
	if sim == null:
		return
	var kh := maxf(0.0, sim.hp[0])
	if king_bar.max_value != sim.mhp[0]:
		king_bar.max_value = sim.mhp[0]
	if king_bar.value != kh:
		king_bar.value = kh
	if boss >= 0 and boss_box.visible and boss_bar.value != sim.hp[boss]:
		boss_bar.value = sim.hp[boss]


func _refresh_hud() -> void:
	if sim == null:
		return
	UIKit.use("battle")
	_hud_bars()
	var ret := run.retinue_sid()
	var si_r := -1
	if ret >= 0:
		for si in squads:
			if int(squads[si]["sid"]) == ret:
				si_r = si
	# troops per soldier by squad (companies of yours only)
	var nsq := 0
	for si in squads:
		nsq = maxi(nsq, int(si) + 1)
	if _sq_per.size() != nsq:
		_sq_per.resize(nsq)
	_sq_per.fill(-1.0)
	for si in squads:
		_sq_per[int(si)] = float(squads[si]["per"])
	# one pass: your troops, the retinue, the foes left, and each side's standing health
	var ours_f := 0.0
	var ret_n := 0
	var left := 0
	var so := 0.0
	var st := 0.0
	var n := sim.n
	if n > 0 and sim.alive[0] == 1 and sim.team[0] == 1:
		left += 1
	for i in range(1, n):
		var tm := sim.team[i]
		var sq := sim.squad[i]
		if sim.alive[i] == 0:
			continue
		if tm == 0:
			var per := _sq_per[sq] if sq >= 0 and sq < nsq else -1.0
			if per >= 0.0:
				ours_f += per
			so += maxf(0.0, sim.hp[i]) * (per if per >= 0.0 else 1.0)
			if sq == si_r and si_r >= 0:
				ret_n += 1
		else:
			st += maxf(0.0, sim.hp[i]) * enemy_per
			if tm == 1:
				left += 1
	var rt := "No retinue: you lead alone"
	if ret >= 0:
		rt = "Retinue: %s  (%d)" % [squads[si_r]["name"] if si_r >= 0 else "?", int(round(ret_n * float(squads[si_r]["per"]))) if si_r >= 0 else 0]
	_hud_text("ret", ret_lbl, rt)
	for c in ["rally", "charge", "hold", "retreat"]:
		btn[c].visible = ret >= 0
	_hud_text("wave", wave_lbl, "WAVE %d" % run.wave)
	var foes := int(round(left * enemy_per))
	var ours := int(round(ours_f))
	_hud_text("foes", foes_chip, str(foes))
	_hud_text("camp", camp_chip, str(ours))
	tug.ours = so
	tug.theirs = st
	tug.ours_n = ours
	tug.theirs_n = foes
	var fh := int(sim.flank_hits[0])
	_hud_text("flank", flank_chip, "Flank %d" % fh)
	flank_chip.visible = fh > 0
	var bv := boss >= 0 and sim.alive[boss] == 1
	if boss_box.visible != bv:
		boss_box.visible = bv
	if bv:
		_hud_text("boss", boss_lbl, boss_name)
		boss_bar.max_value = sim.mhp[boss]
		boss_bar.value = sim.hp[boss]
	var hpf := sim.hp[0] / maxf(1.0, sim.mhp[0])
	var gm := 0.25 if bool(Game.p["settings"].get("reduced_flashes", false)) else 0.6
	var va := maxf(clampf((0.45 - hpf) / 0.3, 0.0, 1.0), grief * gm)
	if vignette.modulate.a != va:
		vignette.modulate.a = va
	if stick:
		stick.visible = touch_mode
	for id in ["attack", "block", "dodge"]:
		btn[id].visible = touch_mode


func _toast(text: String, col: Color = UIKit.INK) -> void:
	for c in toast_box.get_children():
		if c.has_meta("text") and str(c.get_meta("text")) == text:
			return  # already showing
	UIKit.use("battle")
	var l := PanelContainer.new()
	l.set_meta("text", text)
	l.add_theme_stylebox_override("panel", UIKit.sbt("chip_dark", 3, Vector4(12, 4, 12, 6)))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var tl := UIKit.label(text, 15, col, HORIZONTAL_ALIGNMENT_CENTER)
	tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tl.custom_minimum_size = Vector2(minf(440.0, UIKit.font("body").get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x + 6), 0)
	l.add_child(tl)
	toast_box.add_child(l)
	while toast_box.get_child_count() > 3:
		var c := toast_box.get_child(0)
		toast_box.remove_child(c)
		c.queue_free()
	var tw := l.create_tween()
	tw.tween_interval(2.5)
	tw.tween_property(l, "modulate:a", 0.0, 0.5)
	tw.tween_callback(l.queue_free)


## The boss's entrance: a portrait card with the leader large slides in from the right, then slides away.
## The leader is his low-poly model's smooth still (UnitPortrait, as on the cards); his sprite only without a model.
func _boss_card(F: Dictionary, fid: String, sprite := "", who := "") -> void:
	if banner == null:
		return
	var path := sprite if sprite != "" else "res://assets/gen/deck/%s_cmd.png" % fid
	var key := Units3D.key_for_card(db, boss_card, _stage()) if not boss_card.is_empty() else ""
	var art := TextureRect.new()
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	art.custom_minimum_size = Vector2(176, 176)
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if not UnitPortrait.show_still(art, key):
		if not ResourceLoader.exists(path):
			art.free()
			return
		var tex: Texture2D = UIKit.tex(path)
		var h := tex.get_height()
		var at := AtlasTexture.new()
		at.atlas = tex
		at.region = Rect2(0, 0, h, h)
		art.free()
		art = UIKit.tex_rect(at, clampf(176.0 / h, 2.0, 5.0))
	UIKit.use("battle")
	var card := UIKit.framed("main", 12)
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_child(row)
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(art)
	var v := VBoxContainer.new()
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(v)
	v.add_child(UIKit.label("BOSS", 16, UIKit.RED))
	var nm := UIKit.label((who if who != "" else str(F["commander"])).to_upper(), 30, UIKit.INK)
	nm.add_theme_font_override("font", UIKit.font("title"))
	v.add_child(nm)
	v.add_child(UIKit.label(str(wave_info.get("army_name", F["name"])), 15, UIKit.INK))
	if str(wave_info.get("subtitle", "")) != "":
		v.add_child(UIKit.label(str(wave_info["subtitle"]), 12, UIKit.DIM))
	v.add_child(UIKit.label("%s: %s" % [F["mech_name"], F["mech_desc"]], 13, UIKit.DIM))
	banner.get_parent().add_child(card)
	var vs := get_viewport_rect().size
	await get_tree().process_frame
	var w := card.size.x
	card.position = Vector2(vs.x + 10, vs.y * 0.28)
	var tw := card.create_tween()
	tw.tween_property(card, "position:x", vs.x - w - 16, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_interval(2.0)
	tw.tween_property(card, "position:x", vs.x + 10, 0.3)
	tw.tween_callback(card.queue_free)


func _banner(title: String, sub: String, era := "") -> void:
	UIKit.use("battle")
	UIKit.clear(banner)
	var v := VBoxContainer.new()
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_theme_constant_override("separation", 4)
	banner.add_child(v)
	var rb := UIKit.banner(title, 28)
	v.add_child(rb)
	if era != "":
		v.add_child(UIKit.label(era, 13, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))  # the army's era and years
	var sl := UIKit.label(sub, 15, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	sl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	sl.custom_minimum_size = Vector2(560, 0)
	v.add_child(sl)
	banner.visible = true
	banner.modulate.a = 0.0
	var tw := banner.create_tween()
	tw.tween_property(banner, "modulate:a", 1.0, 0.3)
	tw.tween_interval(2.2)
	tw.tween_property(banner, "modulate:a", 0.0, 0.5)
	tw.tween_callback(func(): banner.visible = false)
	UIKit.slam_in(rb, 0.0, "drum")


# ------------------------------------------------------------------ the stand-off: both lines, plans, routes, fog
## How a company moves: its card's movement pattern (scripts/deck/tactics.gd: charge, flank, skirmish, escort, guard).
## Flankers only ride round from the outer quarter of the line (flank_l / flank_r); elsewhere they charge.
func plan_of(card: Dictionary, tile_x: int, cols: int) -> String:
	var mv := Tactics.move_of(db, card)
	if mv == "flank":
		var q := maxi(1, int(ceil(cols * 0.25)))
		if tile_x < q:
			return "flank_l"
		if tile_x >= cols - q:
			return "flank_r"
		return "charge"
	return mv


## A flank ride: out to the open ground past the end of the lines, forward past the enemy's rear rank, then in.
func route(tm: int, plan: String, from: Vector2) -> Array:
	if not plan.begins_with("flank"):
		return []
	var left := plan == "flank_l"
	var fx_ := map.flank_x(left)
	var back := (map.top_pad - 8.0) if tm == 0 else (map.march_y + 12.0)
	var inner := map.col_x(map.c_min + 1) if left else map.col_x(map.c_max - 1)
	return [Vector2(fx_, from.y + (-24.0 if tm == 0 else 24.0)), Vector2(fx_, back), Vector2(inner, back)]


## The enemy formation as it will stand (for the planning preview and for deployment).
func _preview_enemy() -> void:
	enemy_comp_info.clear()
	var F: Dictionary = map.formation
	# each soldier on his own slot of the order of battle (Formations): local u/v -> the field, the front edge just
	# behind the enemy's front line
	var cx := map.col_x((map.c_min + map.c_max) / 2.0)
	var fy := map.enemy_front - 2.0
	for c in F.get("companies", []):
		var sl: Array = []
		var post := map.enemy_post(c["tile"])
		if c.has("slots") and not (c["slots"] as PackedVector2Array).is_empty():
			var cen := Vector2.ZERO
			for q in (c["slots"] as PackedVector2Array):
				var p := Vector2(cx + q.x, fy - q.y)
				sl.append(p)
				cen += p
			post = cen / sl.size()
		enemy_comp_info.append({"card": c["card"], "n": int(c["n"]), "post": post, "plan": str(c["plan"]), "slots": sl,
			"role": str(c.get("role", ""))})
	_build_preview_3d()


## The enemy's order of battle by name ("Cannae: the Crescent"), for the banner and the intel.
func formation_title() -> String:
	return str((map.formation.get("layout", {}) as Dictionary).get("title", "")) if map else ""


var _ghost: Node3D
var _ghost_at := Vector2i(-999, -999)
var _ghost_card := {}


## While dragging a squad card: a see-through company of its 3D model (its sprite when it has none) standing on the
## plot it would go to. Cheap to call every drag frame: it only rebuilds when the card or the plot changes.
func set_ghost(card: Dictionary, tile: Vector2i) -> void:
	if _ghost and tile == _ghost_at and card == _ghost_card:
		return
	clear_ghost()
	_ghost_at = tile
	_ghost_card = card
	_ghost = Node3D.new()
	world3d.add_child(_ghost)
	var post: Vector2 = stand_post(tile)
	var st := DeckCards.stats(db, card)
	var tn: Array = st.get("tint", [1.0, 1.0, 1.0])
	var tc := Color(float(tn[0]), float(tn[1]), float(tn[2]), 0.55)
	var key := Units3D.key_for_card(db, card, _stage()) if Units3D.enabled() else ""
	var offs: Array = []
	for k in 6:
		offs.append(Vector2((k % 3 - 1) * 9.0, (k / 3) * 8.0 - 4.0))
	if key != "":
		var crowd := ModelCrowd.new()
		crowd.shadows = false
		_ghost.add_child(crowd)
		for o in offs:
			var wp: Vector2 = (post + o) / U
			crowd.add(key, Vector3(wp.x, hill_h(wp.x, wp.y), wp.y), PI, 1.0, Units3D.IDLE, tc)
		for c in crowd.get_children():
			if c is GeometryInstance3D:
				(c as GeometryInstance3D).transparency = 0.45
		return
	var path := str(st.get("sprite", ""))
	if path == "" or not ResourceLoader.exists(path):
		return
	var tex: Texture2D = UIKit.tex(path)
	var frames := maxi(1, int(round(float(tex.get_width()) / tex.get_height())))
	for o in offs:
		var mi := _billboard(_ghost, tex, post + o, 1.0, tc, frames)
		mi.transparency = 0.45


func clear_ghost() -> void:
	if _ghost:
		_ghost.queue_free()
	_ghost = null
	_ghost_at = Vector2i(-999, -999)
	_ghost_card = {}


## While planning, the enemy's companies stand in 3D where they will fight (every soldier on his slot when the
## company has a 3D model), in plain view: there is no fog of war. They go when the wave starts.
func _build_preview_3d() -> void:
	if preview3d:
		preview3d.queue_free()
	preview3d = Node3D.new()
	world3d.add_child(preview3d)
	if state != "plan":
		return
	# companies with a 3D model stand as that model (at rest, facing your line), the rest as their sprites
	var crowd: ModelCrowd = null
	if Units3D.enabled():
		crowd = ModelCrowd.new()
		preview3d.add_child(crowd)
	for ci in enemy_comp_info:
		var st := DeckCards.stats(db, ci["card"])
		var path: String = st["sprite"]
		var tn: Array = st["tint"]
		var tc := Color(float(tn[0]), float(tn[1]), float(tn[2]))
		var post: Vector2 = ci["post"]
		var n := mini(9, maxi(1, int(ci["n"]) / 3))
		var key := Units3D.key_for_card(db, ci["card"], _stage()) if crowd else ""
		var sl: Array = ci.get("slots", [])
		if key != "" and not sl.is_empty():
			# the real order of battle: every soldier on his slot
			for q in sl:
				var wq: Vector2 = q / U
				crowd.add(key, Vector3(wq.x, hill_h(wq.x, wq.y), wq.y), 0.0, 1.0, Units3D.IDLE, tc)
			continue
		if key != "":
			for k in n:
				var off := Vector2((k % 3 - 1) * 9.0, (k / 3) * 7.0 - 7.0)
				var wp := (post + off) / U
				crowd.add(key, Vector3(wp.x, hill_h(wp.x, wp.y), wp.y), 0.0, 1.0, Units3D.IDLE, tc)
			continue
		if not ResourceLoader.exists(path):
			continue
		var tex: Texture2D = UIKit.tex(path)
		var frames := maxi(1, int(round(float(tex.get_width()) / tex.get_height())))
		if not sl.is_empty():
			for q in sl:
				_billboard(preview3d, tex, q, 1.0, tc, frames)
			continue
		for k in n:
			var off := Vector2((k % 3 - 1) * 9.0, (k / 3) * 7.0 - 7.0)
			_billboard(preview3d, tex, post + off, 1.0, tc, frames)

## Both armies take the field as companies: yours from your plots, theirs from their formation.
func _deploy_lines() -> void:
	sim.line_mode = true
	sim.line_hunt = false
	sim.line_freeze = true
	sim.facing = B.get("facing", sim.facing)
	sim.comps.clear()
	sim.unit_comp.clear()
	comp_meta.clear()
	sim.flank_hits = [0, 0]
	# your companies (the retinue stays with the king)
	var by_squad := {}
	for i in range(1, sim.n):
		if sim.team[i] == 0 and sim.squad[i] >= 0 and sim.posted.has(sim.squad[i]):
			if not by_squad.has(sim.squad[i]):
				by_squad[sim.squad[i]] = []
			by_squad[sim.squad[i]].append(i)
	# [battalions hook] your army marches as battalions on their drawn routes (scripts/deck/battalion_ctl.gd)
	bctl = BattalionCtl.new().deploy(self, by_squad)
	bctl.said.connect(func(tx: String, col: Color): _toast(tx, col))
	BattleCommands.attach(self, bctl)
	if has_meta("commander"):
		remove_meta("commander")
	Slice.on_deploy(self, bctl)  # [slice] B and C: live bonds, orders, the commander (nothing without the flag)
	# [/battalions hook]
	# the enemy line
	var stat := float(db.deck_run.get("enemy_stat", 1.0)) * float(B.get("enemy_k", 1.0)) * float(wave_info.get("stat", 1.0))
	stat *= float(wave_info.get("worth", 1.0))  # many soldiers, each its share of the wave's strength
	var F: Dictionary = map.formation
	enemy_bonus = float(F.get("bonus", 1.0))
	stat *= enemy_bonus
	var troop_sum := 0
	for c in F.get("companies", []):
		troop_sum += int(c["n"])
	enemy_per = maxf(1.0, ceil(float(troop_sum) / float(B["cap_enemy"])))
	groups.clear()
	for ci in enemy_comp_info:
		var cnt := maxi(1, int(ceil(int(ci["n"]) / enemy_per)))
		var per := float(int(ci["n"])) / cnt
		var sq := DeckCards.sim_squad(db, ci["card"], per, stat)
		Units3D.tag_squad(db, ci["card"], sq, _stage())
		sq["speed"] = float(sq["speed"]) * float(db.deck_run["enemy_speed"]) * 1.25
		var post: Vector2 = ci["post"]
		var cols := clampi(int(ceil(sqrt(cnt * 1.6))), 1, 7)
		var rws := int(ceil(cnt / float(cols)))
		var ids: Array = []
		var sl: Array = ci.get("slots", [])
		for k in cnt:
			var off := Vector2((k % cols - (cols - 1) / 2.0) * 6.0, (k / cols - (rws - 1) / 2.0) * 5.0)
			var at: Vector2 = sl[k] if k < sl.size() else post + off  # his slot in the order of battle
			var i := sim.spawn_deck_enemy(sq, at)
			sim.face[i] = 1.0
			sim.set_meta("per_%d" % i, per)
			ids.append(i)
			spawned += 1
		enemy_soldiers += cnt
		var cidx := sim.add_company(1, ids, str(ci["plan"]), route(1, str(ci["plan"]), post), post)
		comp_meta[cidx] = {"card": ci["card"], "per": per, "n": cnt}
	_mob_lineup()
	_tower_archers(stat)
	sim.settle_men()  # [solids] no man stands in a building: each company shifted clear as one, or man by man
	_arm_bombard()
	boss_due = -1.0
	if str(wave_info.get("boss", "")) != "":
		_spawn_boss()


## [line-ups] Before the charge both armies stand as crowds, not drill squares: each company's men packed shoulder to
## shoulder round its centre (MOB_K of their formation spacing, unevenly, overlapping a little), the biggest at the back.
## Only their posts change: the companies keep their formation offsets, so when the charge sounds (_intro_end lifts
## line_freeze) every man walks out to his slot as his company sets off, and the crowd spreads into the battle line.
## Deterministic (its own stream from the run's seed): the quick battle lines up the same.
const MOB_K := Vector2(0.58, 0.5)
## [mobs] The enemy's host is rougher still (the title scenes' crowds): MOB_FOE of the drill spacing, men knotted in a
## few clumps per company (MOB_CLUMP of the way to the nearest knot), a ragged front, neighbours' men bleeding into each
## other's crowd (MOB_MIX of them swap places across the seam), and the crowd follows the ground: packed to the brow of
## the hill they hold, squeezed toward the ford, the gate or the mouth of the pass.
const MOB_FOE := Vector2(0.5, 0.42)
const MOB_CLUMP := 0.4
const MOB_MIX := 0.16


func _mob_lineup() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = (run.seed if run else 1) * 977 + _stage() * 31 + 5
	# the lie of the land (from the stage's data and the map alone, never the 3D terrain: the quick battle lines up
	# the same): the lanes' middle, how hard the host is squeezed toward it, how deep it is packed to the brow
	var arch := archetype()
	var mid_x := map.col_x((map.c_min + map.c_max) / 2.0)
	var squeeze: float = {"river": 0.8, "castle": 0.86, "pass": 0.78}.get(arch, 1.0)
	var brow: float = {"storm_hill": 0.8}.get(arch, 1.0)
	var ph := rng.randf() * TAU
	var ph2 := rng.randf() * TAU
	var foe_spots: Array = []  # [man, spot, company] of the enemy's host, for the seams
	for ci in sim.comps.size():
		var C: Dictionary = sim.comps[ci]
		var ids: Array = []
		var c := Vector2.ZERO
		for i in C["ids"]:
			if i > 0 and sim.alive[i] == 1:
				ids.append(i)
				c += sim.pos[i]
		if ids.size() < 2:
			continue
		c /= ids.size()
		var foe := int(C["team"]) == 1
		var fwd := 1.0 if foe else -1.0  # the way the company faces (sim y)
		var K := MOB_FOE * Vector2(1.0, brow) if foe else MOB_K
		var knots: Array = []
		var kph := rng.randf() * TAU
		var kph2 := rng.randf() * TAU
		if foe:
			for k in 2 + rng.randi() % 3:
				var o: Vector2 = sim.pos[ids[rng.randi() % ids.size()]] - c
				knots.append(Vector2(o.x * K.x, o.y * K.y))
		var spots: Array = []
		for i in ids:
			var o: Vector2 = sim.pos[i] - c
			var m := Vector2(o.x * K.x, o.y * K.y)
			if foe:
				var best: Vector2 = knots[0]
				for q in knots:
					if (q - m).length_squared() < (best - m).length_squared():
						best = q
				m = m.lerp(best, MOB_CLUMP)
				# no box's corners: the crowd's edge bulges and dents (a lumpy outline, round its middle)
				var th := atan2(m.y, m.x)
				m *= 1.0 + 0.28 * sin(3.0 * th + kph) + 0.16 * sin(5.0 * th + kph2)
				m += Vector2(rng.randf_range(-4.5, 4.5), rng.randf_range(-5.0, 5.0))
			else:
				m += Vector2(rng.randf_range(-2.5, 2.5), rng.randf_range(-2.0, 2.0))
			var sp := c + m + Vector2(0.0, fwd * 3.0)
			if foe:
				sp.x = mid_x + (sp.x - mid_x) * squeeze
				sp.y += fwd * (sin(sp.x * 0.045 + ph) * 7.0 + sin(sp.x * 0.13 + ph2) * 3.0)  # a ragged front
			spots.append(sp)
		# the biggest men at the back of the crowd
		spots.sort_custom(func(a: Vector2, b: Vector2): return a.y * fwd < b.y * fwd)
		ids.sort_custom(func(a: int, b: int): return sim.scl[a] > sim.scl[b] or (sim.scl[a] == sim.scl[b] and a < b))
		for k in ids.size():
			if foe:
				foe_spots.append([ids[k], spots[k], ci])
			else:
				_mob_set(ids[k], spots[k])
	# the seams: a man here and there stands among the next company's men (sizes alike, so the big stay at the back)
	for e in foe_spots:
		if rng.randf() >= MOB_MIX:
			continue
		var best := -1
		var bd := 16.0 * 16.0
		for k in foe_spots.size():
			var f: Array = foe_spots[k]
			if int(f[2]) == int(e[2]) or absf(sim.scl[int(f[0])] - sim.scl[int(e[0])]) > 0.25:
				continue
			var d2: float = (f[1] as Vector2).distance_squared_to(e[1])
			if d2 < bd:
				bd = d2
				best = k
		if best >= 0:
			var t: Vector2 = foe_spots[best][1]
			foe_spots[best][1] = e[1]
			e[1] = t
	for e in foe_spots:
		_mob_set(int(e[0]), e[1])
	_mob_flags(foe_spots)


## [maps] Before the castle: archers up on the gate's towers (two on each), shooting down from the height (sim.perch:
## farther and harder, BattleSim.reach_at / drop_k) and holding their post. The gate towers stand where _dress_scenario
## puts them; from the stage's data and the map alone, so the quick battle mans them the same. The bowmen are the
## host's own (its first company of shooters), none where it has none.
const TOWER_H := 3.2


func _tower_archers(stat: float) -> void:
	sim.perch.clear()
	var fort := str(battlefield.get("fort", ""))
	if archetype() != "castle" or fort in ["", "trench", "bunker", "energy"]:
		return
	var sq := {}
	var card: Variant = null
	for ci in enemy_comp_info:
		var s := DeckCards.sim_squad(db, ci["card"], 1.0, stat)
		if float(s.get("range", 0.0)) >= 80.0:  # (a shooter)
			sq = s
			card = ci["card"]
			break
	if sq.is_empty():
		return
	Units3D.tag_squad(db, card, sq, _stage())
	var cx := map.col_x((map.c_min + map.c_max) / 2.0)
	var zw := maxf(10.0, map.top_pad - 20.0)
	var gate := 2.4 * U
	var ids: Array = []
	for sd in [-1.0, 1.0]:
		var gp := Vector2(cx + sd * (gate + 0.6 * U), zw - 4.0)
		for k in 2:
			var at := gp + Vector2(sd * (k - 0.5) * 6.0, 0.0)
			var i := sim.spawn_deck_enemy(sq, at)
			sim.pos[i] = at  # (up on the tower itself, its footprint below him: BattleSim._perched)
			sim.anchor[i] = at
			sim.face[i] = 1.0
			sim.set_meta("per_%d" % i, 1.0)
			sim.perch[i] = [sim.pos[i], TOWER_H]
			ids.append(i)
			spawned += 1
	enemy_soldiers += ids.size()
	var cidx := sim.add_company(1, ids, "guard", [], (sim.pos[ids[0]] + sim.pos[ids[ids.size() - 1]]) * 0.5)
	comp_meta[cidx] = {"card": card, "per": 1.0, "n": ids.size()}


func _mob_set(i: int, at: Vector2) -> void:
	var p := at  # (off blocked ground company by company afterwards: BattleSim.settle_men)
	sim.pos[i] = p
	if i < sim.pos_prev.size():
		sim.pos_prev[i] = p
	sim.anchor[i] = p


## [mobs] Banners poking up out of the enemy's crowd: a standard at the back of each company's mob, pennants among the
## ranks (props in the army's colours; left planted where the host formed up once it charges). Not in the quick battle.
func _mob_flags(foe_spots: Array) -> void:
	if quick or props3d == null or foe_spots.is_empty() or not Props3D.available():
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = (run.seed if run else 1) * 613 + _stage() * 17 + 9
	var fc: Array = db.deck_f[wave_info["army"]]["colors"][0]
	var foe_c := Color8(int(fc[0]), int(fc[1]), int(fc[2])).lightened(0.15)
	var by_c := {}
	for e in foe_spots:
		if not by_c.has(e[2]):
			by_c[e[2]] = []
		by_c[e[2]].append(e[1])
	for ci in by_c:
		var P: Array = by_c[ci]
		P.sort_custom(func(a: Vector2, b: Vector2): return a.y < b.y)  # (the rear first: small y)
		var back: Vector2 = P[mini(P.size() - 1, P.size() / 5)]
		_put("banner", back + Vector2(rng.randf_range(-3.0, 3.0), -4.0), rng.randf_range(0.72, 0.86), foe_c, rng, rng.randf_range(-0.35, 0.35))
		if P.size() >= 6:
			var m: Vector2 = P[P.size() / 2]
			_put("banner_pennant", m + Vector2(rng.randf_range(-6.0, 6.0), 0.0), rng.randf_range(0.7, 0.82), foe_c.darkened(rng.randf() * 0.2), rng,
				rng.randf_range(-0.4, 0.4))
	for kind in _pend:
		var mi := Props3D.multimesh(kind, _pend[kind], false)
		if mi:
			props3d.add_child(mi)
	_pend.clear()


## [bombard] From mid-game the enemy brings guns (run.json "bombard", section 17.11): fire pots, later cannon shells,
## at the densest crowd of your men. Each of your soldiers knows one troop's health (for how many a shell kills).
func _arm_bombard() -> void:
	sim.bombard = {}
	sim.troop_hp = {}
	var BB: Dictionary = db.deck_run.get("bombard", {})
	var w := int(wave_info.get("wave", run.wave if run else 0))
	if BB.is_empty() or w < int(BB["from"]):
		return
	for i in range(1, sim.n):
		if sim.team[i] == 0 and sim.alive[i] == 1 and squads.has(sim.squad[i]):
			# one authored troop's health: a soldier carries per x its card's weight of them (resolve "w")
			var sw := float(resolved.get("stacks", {}).get(int(squads[sim.squad[i]]["sid"]), {}).get("w", 1.0))
			sim.troop_hp[i] = sim.mhp[i] / maxf(1.0, float(squads[sim.squad[i]].get("per", 1.0)) * sw)
	var tot := 0.0
	var cnt := 0
	for i in range(1, sim.n):
		if sim.team[i] == 1 and sim.alive[i] == 1:
			tot += sim.dmg[i] / maxf(1.0, float(sim.get_meta("per_%d" % i, 1.0))) / maxf(0.01, float(wave_info.get("worth", 1.0)))
			cnt += 1
	if cnt == 0:
		return
	sim.bombard = {"every": maxf(float(BB["every_min"]), float(BB["every"]) - float(BB["every_step"]) * (w - int(BB["from"]))),
		"volley": 1 + (w - int(BB["from"])) / maxi(1, int(BB.get("volley_step", 99))),
		"r": float(BB["r"]), "d": float(BB["dmg_k"]) * tot / cnt, "catch": float(BB["catch"]),
		"kind": BattleSim.PK["bomb"] if w >= int(BB["bomb_from"]) else BattleSim.PK["fire"], "t": float(BB["start_t"])}


func _arrow(pts: Array, col: Color, dashed := false, w := 2.0) -> void:
	if pts.size() < 2:
		return
	for k in pts.size() - 1:
		var a: Vector2 = g(pts[k])
		var b2: Vector2 = g(pts[k + 1])
		if dashed:
			var L := a.distance_to(b2)
			var n := int(L / 8.0)
			for j in n:
				if j % 2 == 0:
					plan_layer.draw_line(a.lerp(b2, j / float(maxi(1, n))), a.lerp(b2, (j + 1) / float(maxi(1, n))), col, w)
		else:
			plan_layer.draw_line(a, b2, col, w)
	var e: Vector2 = g(pts[-1])
	var d: Vector2 = (e - g(pts[-2])).normalized()
	var hk := w / 2.0 + 1.0
	_safe_poly(plan_layer, PackedVector2Array([e + d * (4.0 + hk), e - d * (2.0 + hk) + d.orthogonal() * (3.0 + hk), e - d * (2.0 + hk) - d.orthogonal() * (3.0 + hk)]), col)


## The enemy companies standing in their formation, and their flank routes.
func _draw_enemy_preview() -> void:
	# the soldiers stand in 3D and carry plates (_build_preview_3d, _draw_top); here a dark patch marks their ground
	for ci in enemy_comp_info:
		var post: Vector2 = ci["post"]
		plan_layer.draw_circle(g(post), 14.0, Color(0.3, 0.05, 0.05, 0.25))
		if str(ci["plan"]).begins_with("flank"):
			var pts: Array = [post]
			pts.append_array(route(1, str(ci["plan"]), post))
			_arrow(pts, Color(1.0, 0.35, 0.3, 0.8), true)


## [ground] The war-torn surface over the faceted ground (shaders/ground3d.gdshader war_ground): the biome's mud,
## puddles, scorch and specks, the graphics preset's detail (Low none, Medium blotches and specks, High everything),
## and the low mist over the far field (thicker at dawn, dusk and night and in fog).
func _war_ground(gmat: ShaderMaterial) -> void:
	# biome: [mud sRGB, mud amount, puddles, scorch, speck sRGB, snowy]
	var P := {
		"desert": [Color(0.5, 0.33, 0.2), 0.55, 0.0, 0.5, Color(0.95, 0.85, 0.62), 0.0],
		"badlands": [Color(0.38, 0.18, 0.12), 0.6, 0.0, 0.6, Color(0.9, 0.62, 0.42), 0.0],
		"mars": [Color(0.36, 0.14, 0.1), 0.6, 0.0, 0.5, Color(0.88, 0.55, 0.4), 0.0],
		"savanna": [Color(0.42, 0.3, 0.18), 0.6, 0.1, 0.5, Color(0.92, 0.84, 0.55), 0.0],
		"steppe": [Color(0.32, 0.25, 0.16), 0.8, 0.35, 0.45, Color(0.88, 0.85, 0.6), 0.0],
		"frost": [Color(0.42, 0.42, 0.44), 0.7, 0.8, 0.35, Color(0.95, 0.97, 1.0), 1.0],
		"pine": [Color(0.24, 0.19, 0.13), 0.9, 0.6, 0.45, Color(0.8, 0.86, 0.66), 0.0],
		"mud": [Color(0.22, 0.18, 0.12), 1.0, 0.9, 0.7, Color(0.7, 0.68, 0.55), 0.0],
		"wasteland": [Color(0.2, 0.18, 0.15), 0.9, 0.5, 0.9, Color(0.7, 0.66, 0.58), 0.0],
		"alien": [Color(0.22, 0.2, 0.3), 0.7, 0.5, 0.5, Color(0.75, 0.9, 1.0), 0.0],
	}
	var v: Array = P.get(biome, [Color(0.25, 0.18, 0.11), 0.9, 0.6, 0.45, Color(0.88, 0.9, 0.62), 0.0])
	var lvl := int(Gfx.k("ground")) if Gfx.K[Gfx.level()].has("ground") else 2
	if Engine.has_meta("ground_detail"):  # (capture tools: tests/lowpoly_shots.gd SHOT_GROUND)
		lvl = int(Engine.get_meta("ground_detail"))
	gmat.set_shader_parameter("detail", lvl)
	# [ground] where the triangle budget widened the grid (Low), facets half its cell drawn in the shading
	gmat.set_shader_parameter("facet", Terrain3D.cell * 0.5 if Terrain3D.cell > Terrain3D.base_cell * 1.2 else 0.0)
	gmat.set_shader_parameter("front_mid", (map.enemy_front + map.field_px) * 0.5 / U)  # no-man's land's middle (world z)
	gmat.set_shader_parameter("front_half", (map.field_px - map.enemy_front) * 0.5 / U)
	gmat.set_shader_parameter("mud_col", Vector3(v[0].r, v[0].g, v[0].b))
	gmat.set_shader_parameter("mud_amt", float(v[1]))
	gmat.set_shader_parameter("puddle_amt", float(v[2]))
	gmat.set_shader_parameter("scorch_amt", float(v[3]) * (1.3 if era in ["modern", "future"] else 1.0))
	gmat.set_shader_parameter("speck_col", Vector3(v[4].r, v[4].g, v[4].b))
	gmat.set_shader_parameter("snowy", float(v[5]))
	var tod := tod_now()
	var mist := {"day": 0.25, "dusk": 0.4, "night": 0.35}.get(tod, 0.3) as float
	if str(battlefield.get("cond", "")) in ["fog", "dawn_fog"]:
		mist += 0.25
	var mc: Color = {"day": Color(0.62, 0.6, 0.56), "dusk": Color(0.55, 0.32, 0.2), "night": Color(0.12, 0.15, 0.24)}.get(tod, Color(0.6, 0.58, 0.54))
	if v[5] > 0.5 and tod == "day":
		mc = Color(0.7, 0.74, 0.8)
	gmat.set_shader_parameter("mist_col", Vector3(mc.r, mc.g, mc.b) * 0.5)
	gmat.set_shader_parameter("mist_amt", mist if lvl > 0 else 0.0)
	gmat.set_shader_parameter("ground_kind", {"desert": 1, "badlands": 1, "mars": 1, "savanna": 1, "wasteland": 1, "forest": 2,
		"pine": 2, "jungle": 2, "marsh": 2, "frost": 3}.get(biome, 0))
	_war_air(lvl, gmat.get_shader_parameter("map_size"), tod, mc)


## [ground] The war's litter over the whole fight, thickest in no-man's land where the lines meet: broken spears and
## blades, shields face down, arrows stuck in the ground, fallen and torn banners, helmets, rocks, stumps, scorch and
## shell holes (the era's own pieces). Instanced like the rest of the dressing (_put: one MultiMesh per piece); the
## graphics preset draws a share of it (_scatter_keep: Low about half, Medium three quarters, High all); it is laid out in
## full on every preset, so what follows it in the seeded layout (the camps' tents) stands in the same place everywhere.
func _war_debris(rng: RandomNumberGenerator, nml: Rect2, field: Rect2, foe_c: Color, rnd_in: Callable) -> void:
	if Engine.has_meta("ground_detail") and int(Engine.get_meta("ground_detail")) == 0:
		return  # (the ground benchmark's bare floor)
	var k := 1.0
	var lit: Array = {"ancient": ["spear_down", "spear_down", "shield_down", "arrows", "arrows", "arrows", "sword_down", "helmet",
			"banner_torn", "rock_s", "stump"],
		"gunpowder": ["spear_down", "shield_down", "sword_down", "helmet", "banner_torn", "cannonballs", "arrows", "rock_s", "stump",
			"crater"],
		"modern": ["helmet_modern", "helmet", "sandbags", "scrap", "banner_torn", "crater", "crater", "rock_s", "stump", "log_fallen"],
		"future": ["scrap", "scrap", "helmet", "crater", "drone_wreck", "rock_s", "banner_torn"]}[era]
	var dirty := foe_c.darkened(0.4)
	# thick in no-man's land, banded toward its middle (where the lines meet), sparse over the rest of the field
	for i in int(nml.get_area() / 10000.0 * 6.0 * k):
		var p: Vector2 = rnd_in.call(nml)
		p.y = lerpf(p.y, nml.get_center().y, rng.randf() * 0.5)
		_put(lit[rng.randi() % lit.size()], p, rng.randf_range(0.8, 1.25), dirty.lerp(Color(0.5, 0.46, 0.4), rng.randf() * 0.5), rng)
	for i in int(field.get_area() / 10000.0 * 1.2 * k):
		_put(lit[rng.randi() % lit.size()], rnd_in.call(field), rng.randf_range(0.8, 1.2), dirty, rng)
	# scorch and shell holes where the fire fell (more from the gun ages on)
	var holes := 4 if era == "ancient" else 10
	for i in int(holes * k):
		_put("scorch" if rng.randf() < 0.6 or era == "ancient" else "crater", rnd_in.call(nml), rng.randf_range(0.9, 1.6), Color.WHITE, rng)


## [ground] Atmosphere for the line-up: dust and smoke banks drifting across at knee and head height
## (shaders/war_haze.gdshader, two quads), and a backlight from behind the enemy's line (warm by day and at dusk, cold
## at night, no shadows) that rims both armies against the haze. Medium and High only.
func _war_air(lvl: int, mp: Vector2, tod: String, mist_c: Color) -> void:
	if lvl <= 0:
		return
	var hz: Shader = load("res://shaders/war_haze.gdshader")
	var dusty := biome in ["desert", "badlands", "mars", "savanna", "steppe", "wasteland"]
	for i in 2:
		var q := PlaneMesh.new()
		q.size = mp * 1.3
		var mi := MeshInstance3D.new()
		mi.mesh = q
		mi.position = Vector3(mp.x * 0.5, 0.45 + i * 0.9, mp.y * 0.5)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var m := ShaderMaterial.new()
		m.shader = hz
		var c := mist_c.lerp(Color(0.62, 0.5, 0.38), 0.5 if dusty else 0.0)
		m.set_shader_parameter("haze_col", c.lightened(0.15) if tod == "day" else c)
		m.set_shader_parameter("amount", (0.32 if i == 0 else 0.18) * (1.0 if lvl >= 2 else 0.6))
		m.set_shader_parameter("wind", Vector2(0.7, 0.2) * (1.0 + i * 0.6))
		m.set_shader_parameter("scale", 0.07 if i == 0 else 0.045)
		m.set_shader_parameter("seed", 13.0 * i)
		mi.material_override = m
		props3d.add_child(mi)  # (cleared with the props on the next map)
	var bl := DirectionalLight3D.new()
	bl.shadow_enabled = false
	bl.light_color = {"day": Color(1.0, 0.85, 0.62), "dusk": Color(1.0, 0.55, 0.3), "night": Color(0.45, 0.6, 1.0)}.get(tod, Color(1.0, 0.85, 0.62))
	bl.light_energy = {"day": 0.45, "dusk": 0.7, "night": 0.5}.get(tod, 0.45)
	props3d.add_child(bl)
	bl.basis = Basis.looking_at(Vector3(0.15, -0.35, 1.0).normalized(), Vector3.UP)  # from behind the enemy (north)
