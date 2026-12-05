class_name FieldFeatures
extends RefCounted
## The battlefield's own ground (docs/tactical_design_v2.md section 17.6): woods, hills, hedges, crop fields and a road
## placed round the two armies, so the field reads as open country rather than a board, and the ground matters:
##   woods: slow (ground_k) and cover (ground_def); hedges: slow and cover; a hill's top: cover; the road: quicker.
## How many of each a scenario gets, their effects and the prop zones (where the village helper's ruins and farms may
## stand, outside the fighting lanes) live in battlefields.json (tools/build_battlefields.py "features", "effects",
## "zones"). Pure data and seeded: place() is the same for the same map; DeckField dresses it (props, painted marks),
## Terrain3D raises the hills, and the sim reads the two per-tile arrays (BattleSim.ground_k / ground_def).
## Positions are sim px (the map's own space; one world unit is WorldScale.U px, one sim tile 16 px).

var woods: Array = []   # [Vector3(x, y, radius)]
var hills: Array = []   # [Vector4(x, y, radius, height in world units)]
var hedges: Array = []  # [[Vector2 a, Vector2 b]]
var fields: Array = []  # [{"rect": Rect2, "rot": float}]
var rocks: Array = []   # [Vector3(x, y, radius)]: outcrops (cover, slow) where hedges and woods don't fit
var road: Array = []    # [Vector2] a track down a flank, from your camp to their rear
var zones: Array = []   # [{"kind", "rect": Rect2}] prop zones (sim px), outside the lanes
var keep_out: Array = []  # [Rect2] the armies' own ground: nothing is placed there
# the added layouts' own ground (battlefields.json scenarios; DeckField._dress_layout dresses them)
var houses: Array = []    # [Vector3(x, y, radius)] burning_village: its houses in no-man's land (cover, slow: as rocks)
var trenches: Array = []  # [[Vector2 a, Vector2 b]] trench_line: the trench lines across the field (as hedges)
var water_y := -1.0       # bridge_hold: the river's line across no-man's land (sim px y; -1 for none): wading is slow
var water_hw := 0.0       # its half width (sim px)
var bridge := Rect2()     # the bridge over it (sim px): road


## The scenario's data: {features: {wood, hill, hedge, field, road, rocks}, effects, zones}.
static func data(scenario: String) -> Dictionary:
	Terrain3D.battlefield(1)  # (loads the file)
	var S: Dictionary = (Terrain3D._bf.get("scenarios", {}) as Dictionary).get(scenario, {})
	return {"features": S.get("features", {}), "effects": Terrain3D._bf.get("effects", {}), "zones": S.get("zones", {})}


## Place the features for this map. biome thins or swaps them (a desert has rocks, not hedges, and no crop fields).
static func place(map: DeckMap, scenario: String, biome: String, seed_: int) -> FieldFeatures:
	var F := FieldFeatures.new()
	var D := data(scenario)
	var N: Dictionary = D["features"]
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	var mp := map.size_px()
	var x0 := map.flank_x(true)
	var x1 := map.flank_x(false)
	var bx0 := map.col_x(map.c_min) - map.colw
	var bx1 := map.col_x(map.c_max) + map.colw
	# the armies' own ground: your boxes' rows (and the camp), their formation; the main lane between them stays open
	F.keep_out = [Rect2(Vector2(bx0, map.field_px - map.rowh), Vector2(bx1 - bx0, map.march_y - map.field_px + map.rowh * 2.0)),
		Rect2(Vector2(bx0 - map.colw, map.top_pad - 20.0), Vector2(bx1 - bx0 + map.colw * 2.0, map.enemy_front - map.top_pad + 40.0))]
	var lane := Rect2(Vector2(lerpf(bx0, bx1, 0.3), map.enemy_front), Vector2((bx1 - bx0) * 0.4, map.field_px - map.enemy_front))
	# prop zones (u across the map, v from its top to your camp line), clipped off the lanes
	for kind in D["zones"]:
		for z in D["zones"][kind]:
			var r := Rect2(Vector2(float(z[0]) * mp.x, float(z[1]) * map.march_y), Vector2((float(z[2]) - float(z[0])) * mp.x, (float(z[3]) - float(z[1])) * map.march_y))
			r = _off_lanes(r, bx0, bx1)
			if r.size.x > 24.0 and r.size.y > 24.0:
				F.zones.append({"kind": str(kind), "rect": r})
	var dry := biome in ["desert", "badlands", "mars", "wasteland", "alien"]
	var cold := biome in ["frost"]
	var area := Rect2(Vector2(x0 + 10.0, map.top_pad - 10.0), Vector2(x1 - x0 - 20.0, map.march_y - map.top_pad + 10.0))
	var taken: Array = []  # [Vector3(x, y, r)] so features keep apart
	_layout(F, map, scenario, rng, bx0, bx1, taken)
	var free := func(p: Vector2, r: float) -> bool:
		for k in F.keep_out:
			if (k as Rect2).grow(r * 0.6).has_point(p):
				return false
		for z in F.zones:
			if (z["rect"] as Rect2).grow(r * 0.5).has_point(p):
				return false
		for t in taken:
			if p.distance_to(Vector2(t.x, t.y)) < r + float(t.z) + 12.0:
				return false
		return true
	var pick := func(r: float, open_lane: bool) -> Vector2:
		for tries in 40:
			var p := area.position + Vector2(rng.randf() * area.size.x, rng.randf() * area.size.y)
			if open_lane and lane.grow(r).has_point(p):
				continue
			if free.call(p, r):
				return p
		return Vector2(-1, -1)
	# hills first (the broadest), then woods, hedges, fields, rocks
	for k in int(N.get("hill", 0)):
		var r := rng.randf_range(70.0, 110.0)
		var p: Vector2 = pick.call(r * 0.6, false)
		if p.x >= 0.0:
			F.hills.append(Vector4(p.x, p.y, r, rng.randf_range(0.8, 1.3)))
			taken.append(Vector3(p.x, p.y, r * 0.6))
	var nw := int(N.get("wood", 0))
	if dry:
		nw = int(nw * 0.5)
	for k in nw:
		var r := rng.randf_range(38.0, 64.0)
		var p: Vector2 = pick.call(r, true)
		if p.x >= 0.0:
			F.woods.append(Vector3(p.x, p.y, r))
			taken.append(Vector3(p.x, p.y, r))
	var nh := 0 if dry or cold else int(N.get("hedge", 0))
	for k in nh:
		var ln := rng.randf_range(90.0, 160.0)
		var p: Vector2 = pick.call(ln * 0.5, true)
		if p.x >= 0.0:
			var dir := Vector2.RIGHT.rotated(rng.randf_range(-0.45, 0.45) + (PI * 0.5 if rng.randf() < 0.3 else 0.0))
			F.hedges.append([p - dir * ln * 0.5, p + dir * ln * 0.5])
			taken.append(Vector3(p.x, p.y, ln * 0.5))
	var nf := 0 if dry or cold else int(N.get("field", 0))
	for k in nf:
		var sz := Vector2(rng.randf_range(80.0, 140.0), rng.randf_range(50.0, 90.0))
		var p: Vector2 = pick.call(sz.length() * 0.5, true)
		if p.x >= 0.0:
			F.fields.append({"rect": Rect2(p - sz * 0.5, sz), "rot": rng.randf_range(-0.35, 0.35)})
			taken.append(Vector3(p.x, p.y, sz.length() * 0.5))
	var nr := int(N.get("rocks", 0)) + (int(N.get("hedge", 0)) if dry or cold else 0)
	for k in nr:
		var r := rng.randf_range(22.0, 36.0)
		var p: Vector2 = pick.call(r, true)
		if p.x >= 0.0:
			F.rocks.append(Vector3(p.x, p.y, r))
			taken.append(Vector3(p.x, p.y, r))
	# the road: down one flank, from behind your camp to their rear, a few gentle bends
	if int(N.get("road", 0)) > 0:
		var left := rng.randf() < 0.5
		var rx := lerpf(x0, bx0, 0.45) if left else lerpf(bx1, x1, 0.55)
		var y := map.march_y + 80.0
		while y > -40.0:
			F.road.append(Vector2(rx + rng.randf_range(-18.0, 18.0), y))
			y -= rng.randf_range(70.0, 110.0)
		F.road.append(Vector2(rx, -60.0))
	return F


## The added layouts' ground, laid before the scattered features (which keep clear of it):
## - burning_village: five to seven houses across no-man's land, the middle of the main lane left open;
## - bridge_hold: the river across no-man's land and one bridge over it at the main lane;
## - forest_ambush: woods packed down both flanks from their rear to your camp (and a track down the middle);
## - trench_line: two trench lines across no-man's land, zigzagging.
static func _layout(F: FieldFeatures, map: DeckMap, scenario: String, rng: RandomNumberGenerator, bx0: float, bx1: float,
		taken: Array) -> void:
	var cx := (bx0 + bx1) * 0.5
	var z0 := map.enemy_front + 40.0
	var z1 := map.field_px - 50.0
	match scenario:
		"burning_village":
			var n := rng.randi_range(5, 7)
			for i in n:
				var u := (float(i) + 0.5) / float(n)
				var x := lerpf(bx0 - map.colw * 0.4, bx1 + map.colw * 0.4, u) + rng.randf_range(-16.0, 16.0)
				if absf(x - cx) < map.colw * 0.45:
					x = cx + signf(x - cx + 0.01) * map.colw * 0.45  # the village street: the main lane stays open
				var y := lerpf(z0, z1, rng.randf_range(0.2, 0.8))
				var r := rng.randf_range(26.0, 32.0)
				F.houses.append(Vector3(x, y, r))
				taken.append(Vector3(x, y, r))
		"bridge_hold":
			F.water_y = (map.enemy_front + map.field_px) * 0.5 + 4.0
			F.water_hw = 1.5 * WorldScale.U
			F.bridge = Rect2(Vector2(cx - 1.1 * WorldScale.U, F.water_y - 3.6 * WorldScale.U), Vector2(2.2 * WorldScale.U, 7.2 * WorldScale.U))
		"forest_ambush":
			for sd in [-1.0, 1.0]:
				var x := (bx0 - map.colw * 0.35) if sd < 0.0 else (bx1 + map.colw * 0.35)
				var y := map.top_pad - 30.0
				while y < map.march_y + 40.0:
					var r := rng.randf_range(44.0, 62.0)
					var p := Vector2(x + sd * rng.randf_range(0.0, 30.0), y)
					F.woods.append(Vector3(p.x, p.y, r))
					taken.append(Vector3(p.x, p.y, r))
					y += r * 1.3
			var y2 := map.march_y + 80.0
			while y2 > -40.0:
				F.road.append(Vector2(cx + rng.randf_range(-10.0, 10.0), y2))
				y2 -= rng.randf_range(70.0, 110.0)
		"trench_line":
			for t in 2:
				var y := lerpf(z0, z1, 0.3 + 0.4 * t)
				var x := bx0 - map.colw * 1.2
				var up := rng.randf() < 0.5
				while x < bx1 + map.colw * 1.2:
					var nx := x + rng.randf_range(46.0, 70.0)
					var ny := y + (9.0 if up else -9.0)
					F.trenches.append([Vector2(x, y), Vector2(nx, ny)])
					x = nx
					y = ny
					up = not up
				taken.append(Vector3(cx, lerpf(z0, z1, 0.3 + 0.4 * t), 20.0))


## A zone with any part over the fighting lanes (the board's columns) trimmed to the open flank it mostly lies on.
static func _off_lanes(r: Rect2, bx0: float, bx1: float) -> Rect2:
	if r.end.x <= bx0 or r.position.x >= bx1:
		return r
	if r.get_center().x < (bx0 + bx1) * 0.5:
		return Rect2(r.position, Vector2(maxf(0.0, bx0 - r.position.x), r.size.y))
	return Rect2(Vector2(bx1, r.position.y), Vector2(maxf(0.0, r.end.x - bx1), r.size.y))


## Extra height (world units) at world (x, z) from the hills (Terrain3D.shape adds it).
func hill_h(x: float, z: float) -> float:
	var h := 0.0
	for hl in hills:
		var d: float = Vector2(x * WorldScale.U - hl.x, z * WorldScale.U - hl.y).length() / hl.z
		if d < 1.0:
			h += hl.w * (0.5 + 0.5 * cos(d * PI))
	return h


## The sim's per-tile arrays (map.w x map.h): speed and damage-taken factors. Empty arrays when nothing changes.
func ground_arrays(map: DeckMap) -> Array:
	var E: Dictionary = data("")["effects"]
	var n := map.w * map.h
	var sk := PackedFloat32Array()
	var dk := PackedFloat32Array()
	if woods.is_empty() and hills.is_empty() and hedges.is_empty() and rocks.is_empty() and road.is_empty() \
			and houses.is_empty() and trenches.is_empty() and water_y < 0.0:
		return [sk, dk]
	sk.resize(n)
	dk.resize(n)
	sk.fill(1.0)
	dk.fill(1.0)
	var eff := func(kind: String, key: String) -> float:
		return float((E.get(kind, {}) as Dictionary).get(key, 1.0))
	for y in map.h:
		for x in map.w:
			var p := Vector2(x * 16.0 + 8.0, y * 16.0 + 8.0)
			var i := y * map.w + x
			for w in woods:
				if p.distance_to(Vector2(w.x, w.y)) < w.z:
					sk[i] = minf(sk[i], eff.call("wood", "speed"))
					dk[i] = minf(dk[i], eff.call("wood", "def"))
			for r in rocks:
				if p.distance_to(Vector2(r.x, r.y)) < r.z:
					sk[i] = minf(sk[i], eff.call("rocks", "speed"))
					dk[i] = minf(dk[i], eff.call("rocks", "def"))
			for hd in hedges:
				if Geometry2D.get_closest_point_to_segment(p, hd[0], hd[1]).distance_to(p) < 10.0:
					sk[i] = minf(sk[i], eff.call("hedge", "speed"))
					dk[i] = minf(dk[i], eff.call("hedge", "def"))
			for hl in hills:
				if p.distance_to(Vector2(hl.x, hl.y)) < hl.z * 0.55:
					dk[i] = minf(dk[i], eff.call("hill", "def"))
			for h in houses:  # a burning village's houses: cover and rough going, as an outcrop
				if p.distance_to(Vector2(h.x, h.y)) < h.z:
					sk[i] = minf(sk[i], eff.call("rocks", "speed"))
					dk[i] = minf(dk[i], eff.call("rocks", "def"))
			for td in trenches:  # a trench: slow to cross, cover in it, as a hedge
				if Geometry2D.get_closest_point_to_segment(p, td[0], td[1]).distance_to(p) < 10.0:
					sk[i] = minf(sk[i], eff.call("hedge", "speed"))
					dk[i] = minf(dk[i], eff.call("hedge", "def"))
			if water_y >= 0.0 and absf(p.y - water_y) < water_hw:
				if bridge.has_point(p):
					sk[i] = eff.call("road", "speed")  # the bridge: quick, the one dry way over
				else:
					sk[i] = minf(sk[i], eff.call("water", "speed"))  # wading the river
	for k in range(road.size() - 1):
		var a: Vector2 = road[k]
		var b: Vector2 = road[k + 1]
		var r := Rect2(a, Vector2.ZERO).expand(b).grow(16.0)
		for y in range(maxi(0, int(r.position.y / 16.0)), mini(map.h, int(r.end.y / 16.0) + 1)):
			for x in range(maxi(0, int(r.position.x / 16.0)), mini(map.w, int(r.end.x / 16.0) + 1)):
				var p := Vector2(x * 16.0 + 8.0, y * 16.0 + 8.0)
				if Geometry2D.get_closest_point_to_segment(p, a, b).distance_to(p) < 10.0:
					var i := y * map.w + x
					if sk[i] >= 1.0:
						sk[i] = eff.call("road", "speed")
	return [sk, dk]


## The prop zones of one kind ("" = all) as sim px rects.
func zones_of(kind := "") -> Array:
	var out: Array = []
	for z in zones:
		if kind == "" or str(z["kind"]) == kind:
			out.append(z["rect"])
	return out
