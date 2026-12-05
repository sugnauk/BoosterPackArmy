class_name Formations
## The enemy's battle formation for a stage (data/deck/formations.json, from tools/build_formations.py): every soldier
## of every company gets its own slot in a real battle line, ranks and files, each role where it historically stood
## (spears in the deep centre, drummers and colours just behind the melee, skirmishers screening ahead, cavalry on the
## wings, guns in a battery, the guard in reserve). Pure functions: DeckRun lays the formation out, DeckField spawns
## each soldier on its slot, and the company (the sim's group) keeps the slot's offset while it marches.
##
## Slots are local: u across the front (+ right, 0 = the centre), v back from the front edge (>= 0).

const ROLES := ["melee", "reach", "elite", "ranged", "music", "support", "cav", "guns", "heavy"]
const MUSIC_WORDS := ["drum", "horn", "bugle", "pipe", "piper", "banner", "standard", "colour", "color", "herald",
	"trumpet", "music", "signal", "flag", "war chant", "chant", "conch", "carnyx", "gong"]
const HEAVY_BODIES := ["tank", "elephant", "mammoth", "giant", "titan", "trex", "stego", "sauropod", "ankylo", "trike",
	"rhino", "bear"]
const GUN_BODIES := ["cannon", "siege", "wagon"]

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		var f := FileAccess.open("res://data/deck/formations.json", FileAccess.READ)
		if f:
			var d: Variant = JSON.parse_string(f.get_as_text())
			if d is Dictionary:
				_data = d
	return _data


## The stage's layout: {id, title, note, P (the template's parameters with the stage's overrides)}.
static func for_stage(stage: int) -> Dictionary:
	var D := data()
	var st: Dictionary = D.get("stages", {})
	var T: Dictionary = D.get("templates", {})
	var e: Dictionary = {}
	if st.has(str(stage)):
		e = st[str(stage)]
	else:
		var rot: Array = D.get("endless", ["line"])
		var lid: String = rot[posmod(stage, rot.size())] if not rot.is_empty() else "line"
		e = {"layout": lid, "title": "", "note": "", "params": {}}
	var lid2 := str(e.get("layout", "line"))
	var P: Dictionary = (T.get(lid2, T.get("line", {})) as Dictionary).duplicate()
	for k in (e.get("params", {}) as Dictionary):
		P[k] = e["params"][k]
	return {"id": lid2, "title": str(e.get("title", "")), "note": str(e.get("note", "")), "P": P}


## Where a company stands in the order of battle.
static func role_of(db: DataDB, c: Dictionary) -> String:
	var body := DeckCards.body(db, c)
	if (db.deck_run["battle"]["flankers"] as Array).has(body):
		return "cav"
	if body in GUN_BODIES:
		return "guns"
	if body in HEAVY_BODIES:
		return "heavy"
	# what the player sees decides: a company in drummers' (or colour-bearers') models stands behind the fighting
	# ranks whatever its card (a stage's levies can wear its drummers' models)
	var nm := str(DeckCards.stats(db, c).get("name", "")).to_lower()
	for w in MUSIC_WORDS:
		if nm.contains(w):
			return "music"
	match DeckCards.cat(db, c):
		"ranged":
			return "ranged"
		"support":
			return "support"
		"elite":
			return "elite"
		"reach":
			return "reach"
	return "melee"


## The sim's own radius for one of this card's soldiers (BattleSim.spawn_deck_enemy): the spacing never goes below
## two of these, or the sim would shove the ranks apart.
static func rad_of(db: DataDB, c: Dictionary) -> float:
	var st := DeckCards.stats(db, c)
	var big := false
	for e in st.get("fx", []):
		if str(e["k"]) == "command":
			big = true
	# (every card's art is taller than 16 px: the sim's 9 px radius, a commander's scaled 1.3)
	var path := str(st.get("sprite", ""))
	var small := path == "" or not ResourceLoader.exists(path)
	return (5.0 if small else 9.0) * (1.3 if big else 1.0)


## How many sim soldiers each company fields (the same split DeckField makes: one soldier stands for `per` troops).
static func counts(companies: Array, cap: float) -> Array:
	var tot := 0
	for c in companies:
		tot += int(c["n"])
	var per := maxf(1.0, ceil(float(tot) / maxf(1.0, cap)))
	var out: Array = []
	for c in companies:
		out.append(maxi(1, int(ceil(int(c["n"]) / per))))
	return out


## Lay the army out. comps: [{card, n}], cnt: soldiers per company, frontage: the width the main body may take (sim
## px), wing: how far past it the wings may reach (|u| never passes frontage / 2 + wing), max_d: the deepest the army
## may stand. Returns {slots: [PackedVector2Array per company], depth, half, roles, rads}.
## The template is laid first; when it will not fit the ground it is closed up (loose order tightened, the line made
## wider or deeper) and tried again, then every soldier is settled on the nearest free spot (no two closer than the
## sim's own spacing), front ranks first, so the result always fits and never overlaps.
static func place(db: DataDB, comps: Array, cnt: Array, P: Dictionary, frontage: float, wing: float, seed_: int, max_d: float = 300.0) -> Dictionary:
	var lim := frontage * 0.5 + wing
	var P2 := P.duplicate()
	var q := 1.0
	var R := {}
	for it in 10:
		P2["q"] = q
		R = _lay(db, comps, cnt, P2, frontage, wing, seed_)
		var w_over := float(R["half"]) > lim
		var d_over := float(R["depth"]) > max_d
		if not w_over and not d_over:
			break
		if d_over:
			q *= 0.5
			P2["lines"] = 2
			P2["bulge"] = float(P2.get("bulge", 0.0)) * 0.7
			if not w_over:
				P2["wide"] = minf(1.0, float(P2.get("wide", 0.9)) + 0.1)
				P2["depth"] = maxi(2, int(P2.get("depth", 3)) - 1)
		if w_over and not d_over:
			P2["depth"] = int(P2.get("depth", 3)) + 1
			P2["wide"] = maxf(0.4, float(P2.get("wide", 0.9)) * 0.9)
	_settle(R, lim)
	return R


## Every soldier onto the nearest free spot inside |u| <= lim, front ranks first (a no-op for a layout that already
## fits), then the front edge back to v = 0.
static func _settle(R: Dictionary, lim: float) -> void:
	var slots: Array = R["slots"]
	var rads: Array = R["rads"]
	var order: Array = []
	for i in slots.size():
		for k in (slots[i] as PackedVector2Array).size():
			order.append(Vector3(slots[i][k].y, i, k))
	order.sort_custom(func(a, b): return a.x < b.x if a.x != b.x else (a.y < b.y if a.y != b.y else a.z < b.z))
	var cell := 20.0
	var grid := {}
	var rmax := 0.0
	for r in rads:
		rmax = maxf(rmax, float(r))
	var reach := int(ceil((rmax * 2.0 + 1.5) / cell))
	for o in order:
		var i := int(o.y)
		var k := int(o.z)
		var r: float = rads[i]
		var want: Vector2 = slots[i][k]
		want.x = clampf(want.x, -lim + r, lim - r)
		var at := want
		var found := false
		for ring in 40:
			var dist := ring * 3.0
			var steps := 1 if ring == 0 else maxi(8, ring * 6)
			var best := Vector2.INF
			var bd := INF
			for a in steps:
				var ang := TAU * a / steps
				var c := want + Vector2(cos(ang), sin(ang)) * dist
				if absf(c.x) > lim - r or c.y < want.y - dist * 0.5:
					continue  # (never out of bounds; prefers to step aside or back over forward)
				if _free(grid, cell, reach, c, r, slots, rads):
					var d2 := c.distance_squared_to(want) + (0.0 if c.y >= want.y else 30.0)
					if d2 < bd:
						bd = d2
						best = c
			if bd < INF:
				at = best
				found = true
				break
		if not found:
			at = want + Vector2(0.0, 130.0)
			var tries := 0
			while tries < 4000 and not _free(grid, cell, reach, at, r, slots, rads):
				at.y += 6.0
				tries += 1
		slots[i][k] = at
		var key := Vector2i(floori(at.x / cell), floori(at.y / cell))
		if not grid.has(key):
			grid[key] = []
		grid[key].append(Vector2i(i, k))
	var vmin := INF
	var vmax := -INF
	var half := 0.0
	for i in slots.size():
		for p in (slots[i] as PackedVector2Array):
			vmin = minf(vmin, p.y - rads[i])
			vmax = maxf(vmax, p.y + rads[i])
			half = maxf(half, absf(p.x) + rads[i])
	if is_inf(vmin):
		vmin = 0.0
		vmax = 0.0
	for i in slots.size():
		var S: PackedVector2Array = slots[i]
		for q in S.size():
			S[q] = Vector2(S[q].x, S[q].y - vmin)
		slots[i] = S
	R["depth"] = vmax - vmin
	R["half"] = half


static func _free(grid: Dictionary, cell: float, reach: int, c: Vector2, r: float, slots: Array, rads: Array) -> bool:
	var cx := floori(c.x / cell)
	var cy := floori(c.y / cell)
	for gx in range(cx - reach, cx + reach + 1):
		for gy in range(cy - reach, cy + reach + 1):
			var L: Variant = grid.get(Vector2i(gx, gy))
			if L == null:
				continue
			for id in L:
				var need: float = r + float(rads[id.x]) + 1.25
				if (slots[id.x][id.y] as Vector2).distance_squared_to(c) < need * need:
					return false
	return true


## A spacing factor loosened by the template but closed up (q -> 0) when the army will not fit the ground.
static func _k(P: Dictionary, x: float) -> float:
	return 1.0 + (x - 1.0) * float(P.get("q", 1.0))


static func _lay(db: DataDB, comps: Array, cnt: Array, P: Dictionary, frontage: float, wing: float, seed_: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	var n := comps.size()
	var roles: Array[String] = []
	var rads: Array[float] = []
	var cn := PackedInt32Array(cnt)
	var by := {}
	for r in ROLES:
		by[r] = []
	for i in n:
		var ro := role_of(db, comps[i]["card"])
		roles.append(ro)
		rads.append(rad_of(db, comps[i]["card"]))
	var sp := _k(P, maxf(1.0, float(P.get("sp", 1.0))))
	var shape := str(P.get("shape", "line"))
	var depth := maxi(1, int(P.get("depth", 3)))
	var wide := clampf(float(P.get("wide", 0.9)), 0.3, 1.0) * frontage
	# where each role goes
	var main: Array = []
	var front: Array = []   # bands ahead of the main body, in order (furthest forward first)
	var wings: Array = []   # beside the main body
	var rear: Array = []    # bands behind it, in order
	var right_end: Array = []
	for i in n:
		match str(roles[i]):
			"melee", "reach":
				main.append(i)
			"elite":
				match str(P.get("elite", "centre")):
					"rear":
						rear.append([i, "elite"])
					"right":
						right_end.append(i)
					"front":
						front.append([i, "elite"])
					_:
						main.append(i)
			"ranged":
				match str(P.get("ranged", "rear")):
					"front":
						front.append([i, "ranged"])
					"screen":
						front.append([i, "screen"])
					"wings":
						wings.append(i)
					_:
						rear.append([i, "ranged"])
			"music":
				if str(P.get("music", "behind")) == "front":
					front.append([i, "music"])
				else:
					rear.push_front([i, "music"])
			"support":
				rear.append([i, "support"])
			"cav":
				match str(P.get("cav", "wings")):
					"rear":
						rear.append([i, "cav"])
					"front":
						front.push_front([i, "cav"])
					"right":
						wings.append(-1 - i)  # (negative: the right wing only)
					"left":
						wings.append(-100000 - i)
					_:
						wings.append(i)
			"guns":
				match str(P.get("guns", "rear")):
					"front", "gaps":
						front.append([i, "guns"])
					_:
						rear.append([i, "guns"])
			"heavy":
				match str(P.get("heavy", "front")):
					"centre":
						main.append(i)
					"wings":
						wings.append(i)
					"rear":
						rear.append([i, "heavy"])
					_:
						front.push_front([i, "heavy"])
	if main.is_empty():
		# no fighters but the drummers (their models on the levies): the fighting drummers form the line, the
		# smallest company still beats the time behind it
		var fight: Array = []
		for e in rear + front:
			if str(e[1]) == "music" and DeckCards.cat(db, comps[int(e[0])]["card"]) in ["brawler", "reach", "elite"]:
				fight.append(int(e[0]))
		if fight.size() > 1:
			fight.sort_custom(func(a, b): return cn[a] > cn[b])
			fight.pop_back()
		for i in fight:
			main.append(i)
			roles[i] = "melee"  # (they fight in the line)
		front = front.filter(func(e): return not main.has(int(e[0])))
		rear = rear.filter(func(e): return not main.has(int(e[0])))
	if main.is_empty():
		# no melee at all (an all-archer or all-cavalry host): the first of whatever there is forms the line
		for L in [front, rear]:
			for e in L:
				if main.is_empty() and str(e[1]) not in ["music", "support"]:
					main.append(int(e[0]))
		front = front.filter(func(e): return not main.has(int(e[0])))
		rear = rear.filter(func(e): return not main.has(int(e[0])))
		if main.is_empty():
			for k in wings.size():
				var wi := int(wings[k])
				if wi >= 0:
					main.append(wi)
					wings.remove_at(k)
					break
	if main.is_empty() and not rear.is_empty():
		main.append(int(rear[0][0]))
		rear.remove_at(0)
	var slots: Array = []
	for i in n:
		slots.append(PackedVector2Array())
	# companies of one kind of troops stand together, side by side
	var names: Array[String] = []
	for i in n:
		names.append(str(DeckCards.stats(db, comps[i]["card"]).get("name", str(i))))
	var loose_main := shape == "loose"
	# ---- bands ahead of the main body (skirmish screen, volley lines, guns, beasts), furthest forward first
	var v := 0.0
	for kb in _kinds(front):
		var kind: String = kb[0]
		var ids: Array = kb[1]
		var s := _s_of(ids, rads)
		var loose := kind in ["screen", "heavy", "guns", "cav"]
		var r0: int = {"ranged": 3, "cav": 2, "elite": 2}.get(kind, 1)
		var sxk := sp * (_k(P, 1.7) if loose else 1.0)
		var bk := _band_of(slots, _by_name(ids, names), cn, rads, r0, wide, sxk, (_k(P, 1.3) if loose else 1.0), 0.5, v + s * 0.5, rng, P, loose, 0, 0.0, false)
		v = bk.x + s * (_k(P, 1.6) if loose else 0.8)
	var front_depth := v
	var main_rad := 0.0
	for i in main:
		main_rad = maxf(main_rad, rads[i])
	var v_main := front_depth + main_rad
	var main_back := v_main
	var half := 0.0
	# the wings and the right end keep their room beside the main body
	# (the ground shared out by numbers: the wings stand about as deep as the line)
	var wide_bands := wide
	var n_main := 0
	for i in main:
		n_main += cn[i]
	var n_side := 0
	for wi in wings:
		var i := int(wi)
		i = (-100000 - i) if i <= -100000 else ((-1 - i) if i < 0 else i)
		n_side += int(cn[i] * (1.4 if roles[i] == "cav" else 1.0))
	for i in right_end:
		n_side += cn[i]
	if n_side > 0:
		var share := float(n_main) / float(n_main + n_side)
		wide = clampf((frontage + wing * 2.0) * share - main_rad * 6.0, wide * 0.55, wide)
	var ordered: Array = main.duplicate()
	var prio := {"elite": 0, "heavy": 1, "reach": 2, "melee": 3}
	ordered.sort_custom(func(a, b): return int(prio.get(roles[a], 9)) < int(prio.get(roles[b], 9)) if roles[a] != roles[b] else names[a] < names[b])
	match shape:
		"checker":
			# hastati (melee) first, principes (reach) second, triarii (the elite) last: maniples a maniple's width
			# apart, each line covering the gaps of the one ahead
			var lines := clampi(int(P.get("lines", 3)), 2, 3)
			var L: Array = []
			for k in lines:
				L.append([])
			var ord2: Array = main.duplicate()
			var cprio := ["melee", "reach", "elite", "heavy"]
			ord2.sort_custom(func(a, b): return cprio.find(roles[a]) < cprio.find(roles[b]) if roles[a] != roles[b] else names[a] < names[b])
			var tot_n := 0
			for i in ord2:
				tot_n += cn[i]
			var acc := 0
			for i in ord2:
				L[mini(lines - 1, acc * lines / maxi(1, tot_n))].append(i)
				acc += cn[i]
			var vv := v_main
			for li in lines:
				if (L[li] as Array).is_empty():
					continue
				var groups: Array = []
				for i in L[li]:
					groups.append([i])
				var bk := _band_of(slots, groups, cn, rads, depth, wide, sp, sp, 0.0, vv, rng, P, false, 0, 1.0, li % 2 == 1)
				half = maxf(half, bk.y)
				vv = bk.x + main_rad * 2.0 * 1.8
			main_back = vv - main_rad * 2.0 * 1.8
		"square", "tercio":
			# the main body in a few big squares (hollow, two ranks a face) or solid pike blocks, a chequer of rows;
			# a square can hold more than one company
			var hollow := shape == "square"
			var owners: Array[int] = []
			for i in ordered:
				for m in cn[i]:
					owners.append(i)
			var tot_n := owners.size()
			var nsq := clampi(int(round(tot_n / (36.0 if hollow else 48.0))), 1, 8)
			var s := main_rad * 2.0 + 1.0
			var size := int(ceil(tot_n / float(nsq)))
			var a := _square_side(size, hollow)
			var wsq := a * s * sp
			var nrows := 1
			while true:
				var per := int(ceil(nsq / float(nrows)))
				if per * wsq + (per - 0.5) * maxf(s * 2.0, wsq * 0.35) <= wide or per <= 1:
					break
				nrows += 1
			nrows = mini(nrows, 2)  # (never more than two rows of squares: the gaps close up instead)
			var per_row := int(ceil(nsq / float(nrows)))
			var gap := clampf((wide - per_row * wsq) / maxf(1.0, per_row - 0.5), s * 2.0, wsq * 0.6)
			var vv := v_main
			var at := 0
			var q := 0
			for row in nrows:
				var m := mini(per_row, nsq - q)
				if m <= 0:
					break
				var x := -(m * wsq + (m - 1) * gap) * 0.5 + ((wsq + gap) * 0.25 if row % 2 == 1 else -(wsq + gap) * 0.25 if nrows > 1 else 0.0)
				for j in m:
					var take := mini(size, tot_n - at)
					var P2 := _square_pts(take, hollow)
					var jit := _jit(P, s * sp, s * sp, false)
					for t in take:
						var g: Vector2 = P2[t]
						slots[owners[at + t]].append(Vector2(x + (g.x + 0.5) * s * sp, vv + g.y * s * sp) + Vector2(rng.randf_range(-jit.x, jit.x), rng.randf_range(-jit.y, jit.y)))
					at += take
					half = maxf(half, maxf(absf(x), absf(x + wsq)))
					x += wsq + gap
					q += 1
				vv += wsq + s * 2.0
			main_back = vv - s * 3.0
		"column":
			# attack columns: each a narrow, deep block, a column's width between them
			var groups := _chunks(_by_name(ordered, names), cn, 40)
			var bk := _band_of(slots, groups, cn, rads, maxi(4, depth), wide, sp, sp, 0.0, v_main, rng, P, false, 6, 0.7, false)
			half = bk.y
			main_back = bk.x
		_:
			# a line of battle, the centre first, then outward right and left; the trench lines run the whole front
			var gapk := 0.35 if not loose_main else 0.9
			var bk := _band_of(slots, _by_name(ordered, names), cn, rads, depth, wide, sp, sp * (_k(P, 1.15) if loose_main else 1.0),
				0.0 if shape == "trench" else gapk, v_main, rng, P, loose_main, 0, 0.0, false, shape == "trench")
			half = bk.y
			main_back = bk.x
	# the right end (the place of honour: the Companions, the hypaspists)
	var xr := half
	for i in right_end:
		var s := rads[i] * 2.0 + 1.0
		var f := maxi(1, int(ceil(cn[i] / float(maxi(2, depth / 2)))))
		f = clampi(f, 1, maxi(1, int((half + wing - xr - s) / (s * sp))))
		_block(slots[i], cn[i], f, xr + s, v_main, s * sp, s * sp, rng, P)
		xr += f * s * sp + s * 2.0
	# ---- the wings: alternately left and right of the main body (or one side), each side one block of ranks
	# from the main body's end outward, as wide as the ground leaves
	var sides := [[], []]  # left, right
	for wk in wings.size():
		var wi := int(wings[wk])
		if wi <= -100000:
			sides[0].append(-100000 - wi)
		elif wi < 0:
			sides[1].append(-1 - wi)
		else:
			var nl := 0
			for i in sides[0]:
				nl += cn[i]
			var nr := 0
			for i in sides[1]:
				nr += cn[i]
			sides[0 if nl <= nr else 1].append(wi)
	var room := frontage * 0.5 + wing
	for sd in 2:
		var ids: Array = sides[sd]
		if ids.is_empty():
			continue
		var s := _s_of(ids, rads)
		var loose := true
		for i in ids:
			loose = loose and roles[i] == "cav"
		var ssp := s * sp * (_k(P, 1.25) if loose else 1.0)
		var edge := xr if sd == 1 else half
		var free_w := room - edge - s * 1.5
		var files := int(free_w / ssp)
		if files < 2:
			for i in ids:
				rear.append([i, roles[i]])  # (no room beside the line: they wait behind it)
			continue
		var tot := 0
		for i in ids:
			tot += cn[i]
		files = mini(files, maxi(2, int(ceil(tot / 2.0))))
		var jit := _jit(P, ssp, ssp, loose)
		var j := 0
		for i in ids:
			for m in cn[i]:
				var c := j % files
				var r := j / files
				var u := edge + s * 1.5 + (c + 0.5) * ssp
				var p := Vector2(u if sd == 1 else -u, v_main + r * ssp) + Vector2(rng.randf_range(-jit.x, jit.x), rng.randf_range(-jit.y, jit.y))
				slots[i].append(p)
				main_back = maxf(main_back, p.y)
				j += 1
	# ---- behind: the drummers and colours first, then support, then the rest, each a line of its own
	var vb := main_back + main_rad + 2.0
	for kb in _kinds(rear):
		var kind: String = kb[0]
		var ids: Array = kb[1]
		var s := _s_of(ids, rads)
		var sxk := sp * _k(P, {"music": 1.6, "guns": 2.2, "cav": 1.25, "heavy": 1.6, "support": 1.3}.get(kind, 1.0) as float)
		var wk_: float = {"music": 0.6, "support": 0.7, "elite": 0.5}.get(kind, 0.95)
		var r0: int = {"ranged": 2, "elite": 3, "cav": 2}.get(kind, 1)
		var bk := _band_of(slots, _by_name(ids, names), cn, rads, r0, wide_bands * wk_, sxk, 1.0, 0.5, vb + s * 0.5, rng, P, false, 0, 0.0, false)
		vb = bk.x + s * 0.8
	# ---- the curve: crescent, wedge, horns (the whole army bends with its line)
	var bulge := float(P.get("bulge", 0.0))
	if absf(bulge) > 0.01:
		var hw := maxf(half, 1.0)
		var sy := main_rad * 2.0 + 1.0
		for i in n:
			var S2: PackedVector2Array = slots[i]
			for q in S2.size():
				var t := clampf(absf(S2[q].x) / hw, 0.0, 1.0)
				var fwd := 0.0
				match shape:
					"wedge":
						fwd = bulge * sy * maxf(0.0, 1.0 - t)
					_:
						fwd = bulge * sy * (1.0 - t * t) if bulge > 0.0 else -bulge * sy * t * t
				S2[q] = Vector2(S2[q].x, S2[q].y - fwd)
			slots[i] = S2
	# ---- the front edge at v = 0
	var vmin := INF
	var vmax := -INF
	for i in n:
		for p in slots[i]:
			vmin = minf(vmin, p.y - rads[i])
			vmax = maxf(vmax, p.y + rads[i])
	if is_inf(vmin):
		vmin = 0.0
		vmax = 0.0
	for i in n:
		var S3: PackedVector2Array = slots[i]
		for q in S3.size():
			S3[q] = Vector2(S3[q].x, S3[q].y - vmin)
		slots[i] = S3
	var half_all := 0.0
	for i in n:
		for p in slots[i]:
			half_all = maxf(half_all, absf(p.x) + rads[i])
	return {"slots": slots, "depth": vmax - vmin, "half": half_all, "roles": roles, "rads": rads}


## cnt soldiers in ranks of `per_rank`, centred across the front, from v0: returns the last rank's v.
static func _band(out: PackedVector2Array, cnt: int, per_rank: int, sx: float, sy: float, v0: float, rng: RandomNumberGenerator, P: Dictionary, loose: bool) -> float:
	var ranks := int(ceil(cnt / float(per_rank)))
	var v := v0
	var k := 0
	var jit := _jit(P, sx, sy, loose)
	for r in ranks:
		var m := mini(per_rank, cnt - k)
		for j in m:
			var u := (j - (m - 1) * 0.5) * sx + (sx * 0.5 if r % 2 == 1 and loose else 0.0)
			out.append(Vector2(u, v) + Vector2(rng.randf_range(-jit.x, jit.x), rng.randf_range(-jit.y, jit.y)))
			k += 1
		v += sy * (1.25 if loose else 1.0)
	return v - sy * (1.25 if loose else 1.0)


## A block `files` wide from x (its left edge) and v0 (its first rank), rank by rank; the last rank centred. Returns
## the last rank's v.
static func _block(out: PackedVector2Array, cnt: int, files: int, x: float, v0: float, sx: float, sy: float, rng: RandomNumberGenerator, P: Dictionary) -> float:
	var ranks := int(ceil(cnt / float(maxi(1, files))))
	var k := 0
	var jit := _jit(P, sx, sy, false)
	for r in ranks:
		var m := mini(files, cnt - k)
		var off := (files - m) * 0.5 * sx
		for j in m:
			out.append(Vector2(x + off + (j + 0.5) * sx, v0 + r * sy) + Vector2(rng.randf_range(-jit.x, jit.x), rng.randf_range(-jit.y, jit.y)))
			k += 1
	return v0 + (ranks - 1) * sy


## Ragged ranks: never more than the room the spacing leaves (no two soldiers closer than the sim allows).
static func _jit(P: Dictionary, sx: float, sy: float, loose: bool) -> Vector2:
	var j := (float(P.get("jitter", 0.0)) + (0.15 if loose else 0.0)) * float(P.get("q", 1.0))
	var sp := _k(P, maxf(1.0, float(P.get("sp", 1.0)))) * (_k(P, 1.7) if loose else 1.0)
	var room := (1.0 - 1.0 / sp) * 0.5
	var a := minf(j, room)
	return Vector2(sx * a, sy * minf(j, 0.2) * (1.0 if sp > 1.05 else 0.0))


static func _square_side(cnt: int, hollow: bool) -> int:
	if not hollow:
		return maxi(1, int(ceil(sqrt(float(cnt)))))
	# two ranks round the four faces, three for a big square
	var a := 3
	while _ring_cap(a) < cnt and a < 40:
		a += 1
	return a


static func _ring_cap(a: int) -> int:
	var t := 0
	for ring in (3 if a >= 10 else 2):
		var side := a - 2 * ring
		if side >= 2:
			t += 4 * side - 4
	return t


## A square's places for cnt soldiers, front face first, in soldier units: hollow (two ranks round the four faces,
## the overflow a rank behind) or a solid block.
static func _square_pts(cnt: int, hollow: bool) -> Array:
	var a := _square_side(cnt, hollow)
	var pts: Array = []
	if not hollow:
		for k in cnt:
			pts.append(Vector2(k % a, k / a))
		return pts
	for ring in (3 if a >= 10 else 2):
		var lo := ring
		var hi := a - 1 - ring
		if hi - lo < 1:
			break
		for i in range(lo, hi + 1):
			pts.append(Vector2(i, lo))
		for j in range(lo + 1, hi + 1):
			pts.append(Vector2(hi, j))
		for i in range(hi - 1, lo - 1, -1):
			pts.append(Vector2(i, hi))
		for j in range(hi - 1, lo, -1):
			pts.append(Vector2(lo, j))
	pts.sort_custom(func(p, q): return p.y < q.y if p.y != q.y else absf(p.x - a * 0.5) < absf(q.x - a * 0.5))
	var ring_n := pts.size()
	for k in range(ring_n, cnt):
		pts.append(Vector2((k - ring_n) % a, a + (k - ring_n) / a))
	return pts.slice(0, cnt)


## [[kind, [company, ...]], ...]: a list of [company, kind] entries gathered by kind, in first-seen order.
static func _kinds(L: Array) -> Array:
	var out: Array = []
	var at := {}
	for e in L:
		var kind := str(e[1])
		if not at.has(kind):
			at[kind] = out.size()
			out.append([kind, []])
		out[at[kind]][1].append(int(e[0]))
	return out


## Companies of the same troops together: [[i, j], [k], ...], in first-seen order.
static func _by_name(ids: Array, names: Array[String]) -> Array:
	var out: Array = []
	var at := {}
	for i in ids:
		var nm := names[i]
		if not at.has(nm):
			at[nm] = out.size()
			out.append([])
		out[at[nm]].append(i)
	return out


static func _s_of(ids: Array, rads: Array[float]) -> float:
	var s := 0.0
	for i in ids:
		s = maxf(s, rads[i] * 2.0 + 1.0)
	return s


## One line of the army: each group (companies of the same troops) a block of ranks and files, the first group in
## the centre, the rest outward right and left; as few ranks as fit `wide` (at least r0). gapk: the gap between
## blocks in soldiers, gap_w: in block widths (maniples), shift: half a block over (the line behind a chequer),
## max_files: a column's width, stretch: open the files out to fill the whole front (trench lines).
## Returns (the last rank's v, the half-width it takes).
static func _band_of(slots: Array, groups: Array, cn: PackedInt32Array, rads: Array[float], r0: int, wide: float, sxk: float, syk: float,
		gapk: float, v0: float, rng: RandomNumberGenerator, P: Dictionary, loose: bool, max_files: int, gap_w: float, shift: bool,
		stretch: bool = false) -> Vector2:
	var G := groups.size()
	if G == 0:
		return Vector2(v0, 0.0)
	var ng: Array[int] = []
	var sg: Array[float] = []
	for g in groups:
		var t := 0
		var s := 0.0
		for i in g:
			t += cn[i]
			s = maxf(s, rads[i] * 2.0 + 1.0)
		ng.append(t)
		sg.append(s)
	var R := maxi(1, r0)
	var files: Array[int] = []
	var gk := gapk
	var gw := gap_w
	var total := 0.0
	for it in 80:
		files.clear()
		total = 0.0
		for k in G:
			var f := maxi(1, int(ceil(ng[k] / float(R))))
			if max_files > 0:
				f = mini(f, max_files)
			files.append(f)
			var w := f * sg[k] * sxk
			total += w + (sg[k] * gk + w * gw if k < G - 1 else 0.0)
		if shift and G > 1:
			total += (total / G) * 0.5
		if total <= wide:
			break
		if R < 60:
			R += 1
		else:
			gk *= 0.8
			gw *= 0.8
	var kx := 1.0
	if stretch and total < wide:
		kx = minf(2.2, wide / maxf(1.0, total))
	# centre-out
	var lefts: Array[float] = []
	var placed_r := 0.0
	var placed_l := 0.0
	for k in G:
		var w := files[k] * sg[k] * sxk * kx
		var gap := (sg[k] * gk + w * gw) * kx
		var x := 0.0
		if k == 0:
			x = -w * 0.5
			placed_r = w * 0.5 + gap
			placed_l = w * 0.5 + gap
		elif placed_r <= placed_l:
			x = placed_r
			placed_r += w + gap
		else:
			placed_l += w
			x = -placed_l
			placed_l += gap
		lefts.append(x)
	# the band centred on the army's axis (centre-out leaves it a group's width lopsided)
	var lo := INF
	var hi := -INF
	for k in G:
		lo = minf(lo, lefts[k])
		hi = maxf(hi, lefts[k] + files[k] * sg[k] * sxk * kx)
	var off := -(lo + hi) * 0.5
	if shift and G > 1:
		off += (files[0] * sg[0] * sxk * kx * (1.0 + gw) + sg[0] * gk) * 0.5
	var back := v0
	var half := 0.0
	for k in G:
		var sx := sg[k] * sxk * kx
		var sy := sg[k] * syk
		var f := files[k]
		var ranks := int(ceil(ng[k] / float(f)))
		var jit := _jit(P, sx, sy, loose)
		var j := 0
		for i in groups[k]:
			for m in cn[i]:
				var r := j / f
				var c := j % f
				var in_rank := mini(f, ng[k] - r * f)
				var u := lefts[k] + off + ((f - in_rank) * 0.5 + c + 0.5) * sx
				if loose and r % 2 == 1:
					u += sx * 0.25 * (1.0 if c % 2 == 0 else -1.0)
				var p := Vector2(u, v0 + r * sy) + Vector2(rng.randf_range(-jit.x, jit.x), rng.randf_range(-jit.y, jit.y))
				slots[i].append(p)
				half = maxf(half, absf(p.x) + sg[k] * 0.5)
				j += 1
		back = maxf(back, v0 + (ranks - 1) * sy)
	return Vector2(back, half)



## Name groups cut into battalions of about `size` soldiers (whole companies).
static func _chunks(groups: Array, cn: PackedInt32Array, size: int) -> Array:
	var out: Array = []
	for g in groups:
		var cur: Array = []
		var t := 0
		for i in g:
			cur.append(i)
			t += cn[i]
			if t >= size:
				out.append(cur)
				cur = []
				t = 0
		if not cur.is_empty():
			if t < size / 2 and not out.is_empty() and out[-1] != null and (out[-1] as Array).size() > 0 and g.has(out[-1][0]):
				out[-1].append_array(cur)
			else:
				out.append(cur)
	return out
