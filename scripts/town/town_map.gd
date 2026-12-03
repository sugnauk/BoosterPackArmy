class_name TownMap
extends Node2D
## The Town drawn in isometric pixel art (TownArt): the ground (land for the era's bounds, a rim of wild land with trees,
## then shore and water) and the roads in one cached _draw; buildings, trees and walkers as sprites in a y-sorted layer
## whose sort keys come from a footprint depth order (so a big building and the small ones beside it overlap right);
## the placement ghost, markers and the era-advance sweep on top. Rules stay in TownRules; this only shows them.

const RIM := 2          # tiles of wild land around the buildable land
const SEA := 7          # tiles of water beyond the rim
const MAX_WALKERS := 70  # residents, heroes, the guard and the conquered folk; off-screen ones skip drawing
const WALK_S := 0.9     # seconds per road tile
const PEOPLE := ["villager", "elder", "trader", "bard", "refugee"]

var p: Dictionary
var ground: Node2D
var objects: Node2D
var top: Node2D
var vis := {}            # building id -> {wrap, spr, type, level, era, x, y, statue, smoke, badge}
var trees: Array = []    # {wrap, cell}
var fading: Array = []   # trees cleared by an era advance, fading out
var old_rim: Array = []  # the old era's wild trees, until the advance's dust sweep reaches them
var shown_era := 0
var land := Rect2i()
var grow_from := Rect2i()  # the land before an era advance, while the new land is revealed
var reveal := 1.0          # 0 -> 1: the new land rising in
var build_grid := false
var selected := -1
var order_rects: Array = []  # [Rect2i] in draw order (buildings + trees), for walker sort keys
var roads := {}            # Vector2i -> true
var comp := {}             # road cell -> component id
var homes_doors: Array = []
var work_doors: Array = []
var guard_doors: Array = []  # road cells by the barracks, where the guard patrols
var hang_doors: Array = []   # road cells by the market, barracks and wonder, where conquered folk gather
var folk_groups: Array = []  # {stage, size, spot, until, members, parade?, route?}
var parade: Array = []       # stages whose folk march in from the edge at the next spawn
var cull := true             # skip drawing walkers off screen
var walkers: Array = []
var pool: Array = []
var ghost: Sprite2D
var ghost_cells: Array = []
var ghost_ok := true
var ghost_label := ""
var raid_marker: Node2D
var _t := 0.0
var _walk_dirty := true


func setup(profile: Dictionary) -> TownMap:
	p = profile
	return self


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	ground = Node2D.new()
	ground.name = "Ground"
	ground.draw.connect(_draw_ground)
	add_child(ground)
	objects = Node2D.new()
	objects.name = "Objects"
	objects.y_sort_enabled = true
	add_child(objects)
	top = Node2D.new()
	top.name = "Top"
	top.draw.connect(_draw_top)
	add_child(top)
	ghost = Sprite2D.new()
	ghost.centered = false
	ghost.visible = false
	top.add_child(ghost)
	rebuild()


static func T(pr: Dictionary) -> Dictionary:
	return TownRules.town(pr)


# ------------------------------------------------------------------ building the picture
## Re-reads the whole town: ground, roads, every building and tree, the depth order and the walkers' road network.
func rebuild() -> void:
	shown_era = TownRules.era_of(p)
	land = TownRules.bounds(p)
	_sync_buildings()
	_plant_trees()
	_resort()
	_scan_roads()
	ground.queue_redraw()
	top.queue_redraw()


## Adds, removes and re-skins building sprites to match the profile (ids are stable).
func _sync_buildings() -> void:
	var seen := {}
	for bld in T(p)["buildings"]:
		if str(bld["type"]) == "road":
			continue
		var id := int(bld["id"])
		seen[id] = true
		var v: Dictionary = vis.get(id, {})
		if v.is_empty():
			v = _make_vis(bld)
			vis[id] = v
		_apply_vis(v, bld, int(bld["era"]) if reveal >= 1.0 else int(v.get("era", bld["era"])))
	for id in vis.keys():
		if not seen.has(id):
			(vis[id]["wrap"] as Node2D).queue_free()
			vis.erase(id)


func _make_vis(bld: Dictionary) -> Dictionary:
	var wrap := Node2D.new()
	objects.add_child(wrap)
	var spr := Sprite2D.new()
	spr.centered = false
	wrap.add_child(spr)
	return {"wrap": wrap, "spr": spr, "id": int(bld["id"]), "type": str(bld["type"]), "era": -1, "level": -1}


## Points a building's sprite at the art for `era`, places it and dresses it (statue, damage smoke, repair badge).
func _apply_vis(v: Dictionary, bld: Dictionary, era: int) -> void:
	var type := str(bld["type"])
	var lv := int(bld["level"])
	var a := TownArt.building(era, type, lv)
	var spr: Sprite2D = v["spr"]
	var f := TownRules.foot(type)
	var c := TownArt.iso(int(bld["x"]) + (f.x - 1) / 2.0, int(bld["y"]) + (f.y - 1) / 2.0)
	v["x"] = int(bld["x"])
	v["y"] = int(bld["y"])
	v["era"] = era
	v["level"] = lv
	v["center"] = c
	var ky := Vector2(0, (v["wrap"] as Node2D).position.y)  # the wrapper sits at its sort key; children are offset back
	if a.is_empty():
		spr.texture = null
	else:
		spr.texture = a["tex"]
		spr.position = (c - a["anchor"]).round() - ky
	var dmg := bool(bld.get("damaged", false))
	spr.self_modulate = Color(0.62, 0.55, 0.52) if dmg else Color.WHITE
	# statue: the hero's figure in stone on the plinth
	if v.has("statue"):
		(v["statue"] as Node).queue_free()
		v.erase("statue")
	if type == "hero_monument" and not a.is_empty() and a["statue"] != null:
		var st := _statue(int(bld.get("hero", -1)))
		if st:
			st.position = a["statue"]
			spr.add_child(st)
			v["statue"] = st
	if dmg and not v.has("smoke"):
		var sm := _smoke()
		v["wrap"].add_child(sm)
		v["smoke"] = sm
		var bd := _badge()
		v["wrap"].add_child(bd)
		v["badge"] = bd
	elif not dmg and v.has("smoke"):
		(v["smoke"] as Node).queue_free()
		(v["badge"] as Node).queue_free()
		v.erase("smoke")
		v.erase("badge")
	if v.has("smoke"):
		var h := float(spr.texture.get_height()) if spr.texture else 40.0
		(v["smoke"] as Node2D).position = c + Vector2(0, -h * 0.55) - ky
		(v["badge"] as Node2D).position = c + Vector2(0, -h * 0.75 - 10) - ky


func hero_of(id: int) -> Dictionary:
	for h in p["bpa"].get("heroes_v2", []):
		if int(h["id"]) == id:
			return h
	return {}


static func hero_name(h: Dictionary) -> String:
	if h.is_empty():
		return ""
	if str(h.get("name", "")) != "":
		return str(h["name"])
	return str(DeckCards.stats(Data, h["card"]).get("name", "Hero"))


## A hero's sprite frame (its walking or standing figure) as an AtlasTexture, or null.
static func hero_frame(card: Dictionary, frame: int = 0) -> AtlasTexture:
	var path := str(DeckCards.stats(Data, card).get("sprite", ""))
	if not ResourceLoader.exists(path):
		return null
	var t: Texture2D = UIKit.tex(path)
	var fs := t.get_height()
	var n := maxi(1, t.get_width() / fs)
	var at := AtlasTexture.new()
	at.atlas = t
	at.region = Rect2((frame % n) * fs, 0, fs, fs)
	return at


func _statue(hero_id: int) -> Sprite2D:
	var h := hero_of(hero_id)
	if h.is_empty():
		return null
	var s := Sprite2D.new()
	var shot: UnitPortrait.Shot = null
	var key := UnitPortrait.key_for(h["card"])
	if key != "":
		shot = UnitPortrait.shot(key)
	var use_shot := func():
		if shot and not shot.failed and shot.still:
			s.texture = shot.still
			s.material = KingPixelView.pixel_material()
			s.scale = Vector2(0.42, 0.42)
			s.offset = Vector2(0, -UnitPortrait.CELL * 0.5 + 6)
	var fr := hero_frame(h["card"])
	if fr:
		s.texture = fr
		s.offset = Vector2(0, -fr.region.size.y / 2.0 + 1)
	if shot and shot.done:
		use_shot.call()
	elif shot:
		shot.baked.connect(func(): if is_instance_valid(s): use_shot.call(), CONNECT_ONE_SHOT)
	# weathered stone, warmed a touch by its rarity
	var rc := Data.rarity_color(str(h["card"].get("r", "common")))
	s.modulate = Color(0.78, 0.76, 0.72).lerp(rc, 0.18)
	return s


func _smoke() -> CPUParticles2D:
	var e := CPUParticles2D.new()
	e.amount = 7
	e.lifetime = 2.6
	e.preprocess = 2.6
	e.texture = UIKit.tex(UIKit.ui_path("smoke"))
	e.direction = Vector2(0.3, -1)
	e.spread = 14.0
	e.gravity = Vector2(4, -6)
	e.initial_velocity_min = 6.0
	e.initial_velocity_max = 14.0
	e.scale_amount_min = 0.12
	e.scale_amount_max = 0.3
	e.emission_shape = CPUParticles2D.EMISSION_SHAPE_SPHERE
	e.emission_sphere_radius = 6.0
	var g := Gradient.new()
	g.set_color(0, Color(0.3, 0.28, 0.27, 0.0))
	g.add_point(0.15, Color(0.25, 0.23, 0.22, 0.8))
	g.set_color(g.get_point_count() - 1, Color(0.4, 0.38, 0.36, 0.0))
	e.color_ramp = g
	return e


func _badge() -> Node2D:
	var n := Node2D.new()
	var bg := Sprite2D.new()
	bg.texture = UIKit.icon("danger")
	bg.modulate = Color(1.0, 0.45, 0.3)
	n.add_child(bg)
	var tw := n.create_tween().set_loops()
	tw.tween_property(bg, "position:y", -4.0, 0.5).set_trans(Tween.TRANS_SINE)
	tw.tween_property(bg, "position:y", 0.0, 0.5).set_trans(Tween.TRANS_SINE)
	return n


## Wild trees on the rim round the land (deterministic per cell); the land itself stays clear for building.
func _plant_trees() -> void:
	for t in trees:
		(t["wrap"] as Node2D).queue_free()
	trees.clear()
	var names := TownArt.era_trees(shown_era)
	var outer := land.grow(RIM)
	for y in range(outer.position.y, outer.end.y):
		for x in range(outer.position.x, outer.end.x):
			var c := Vector2i(x, y)
			if land.has_point(c):
				continue
			var hsh := absi((x * 73856093) ^ (y * 19349663))
			if hsh % 5 > 1:
				continue
			var n := TownArt.nature(str(names[hsh % names.size()]))
			if n.is_empty():
				continue
			var wrap := Node2D.new()
			objects.add_child(wrap)
			var s := Sprite2D.new()
			s.centered = false
			s.texture = n["tex"]
			s.position = (TownArt.iso(x, y) - n["anchor"]).round()
			wrap.add_child(s)
			trees.append({"wrap": wrap, "cell": c})


static func _rect_of(bld: Dictionary) -> Rect2i:
	var f := TownRules.foot(str(bld["type"]))
	return Rect2i(int(bld["x"]), int(bld["y"]), f.x, f.y)


## Whether footprint a must be drawn before b (a lies behind b along an axis where they line up).
static func behind(a: Rect2i, b: Rect2i) -> bool:
	var xab := a.end.x <= b.position.x
	var xba := b.end.x <= a.position.x
	var yab := a.end.y <= b.position.y
	var yba := b.end.y <= a.position.y
	if xab and not yba:
		return true
	if yab and not xba:
		return true
	return false


## Depth order: a topological sort of the footprints by `behind`, seeded by front-corner sums; each object's wrapper
## gets its rank as the y-sort key (the sprite inside is offset back to its real place).
func _resort() -> void:
	var items: Array = []  # [rect, wrap]
	for id in vis:
		var v: Dictionary = vis[id]
		var bld := TownRules.find(p, int(id))
		if bld.is_empty():
			continue
		items.append([_rect_of(bld), v["wrap"]])
	for t in trees:
		items.append([Rect2i(t["cell"], Vector2i.ONE), t["wrap"]])
	items.sort_custom(func(a, b):
		var ra: Rect2i = a[0]
		var rb: Rect2i = b[0]
		var sa := ra.end.x + ra.end.y
		var sb := rb.end.x + rb.end.y
		return sa < sb or (sa == sb and ra.position.x < rb.position.x))
	var n := items.size()
	# depth-first, iteratively: each object after everything behind it
	var state := PackedByteArray()
	state.resize(n)
	var out: Array = []
	for root in n:
		if state[root] != 0:
			continue
		var stack: Array = [[root, 0]]
		state[root] = 1
		while not stack.is_empty():
			var top_: Array = stack[-1]
			var i: int = top_[0]
			var ri: Rect2i = items[i][0]
			var j: int = top_[1]
			while j < n and not (j != i and state[j] == 0 and behind(items[j][0], ri)):
				j += 1
			if j < n:
				top_[1] = j + 1
				state[j] = 1
				stack.append([j, 0])
			else:
				state[i] = 2
				out.append(i)
				stack.pop_back()
	order_rects.clear()
	for k in out.size():
		var it: Array = items[out[k]]
		var wrap: Node2D = it[1]
		var key := float(k * 4)
		var dy := key - wrap.position.y
		wrap.position.y = key
		for ch in wrap.get_children():
			(ch as Node2D).position.y -= dy
		order_rects.append(it[0])
	for w in walkers:
		w["key_cell"] = Vector2i(999999, 0)


## The y-sort key for something standing on `cell`: just after everything behind it.
func key_for_cell(cell: Vector2i) -> float:
	var c := Rect2i(cell, Vector2i.ONE)
	var hi := -1
	for k in order_rects.size():
		if behind(order_rects[k], c):
			hi = k
	return hi * 4.0 + 2.0


# ------------------------------------------------------------------ the ground
func _draw_ground() -> void:
	var outer := land.grow(RIM)
	var sea := outer.grow(SEA)
	var g := grow_from if reveal < 1.0 else land
	var g_outer := g.grow(RIM)
	for s in range(sea.position.x + sea.position.y, sea.end.x + sea.end.y - 1):
		for x in range(sea.position.x, sea.end.x):
			var y := s - x
			if y < sea.position.y or y >= sea.end.y:
				continue
			var c := Vector2i(x, y)
			var at := TownArt.iso(x, y) - Vector2(32, 16)
			var col := Color.WHITE
			var lift := 0.0
			if outer.has_point(c):
				# new land rising from the sea during an era advance
				if reveal < 1.0 and not g_outer.has_point(c):
					var d := maxi(maxi(g_outer.position.x - x, x - g_outer.end.x + 1), maxi(g_outer.position.y - y, y - g_outer.end.y + 1))
					var k := clampf(reveal * (RIM + 3.0) - d, 0.0, 1.0)
					if k <= 0.0:
						_draw_water(c, at, g_outer)
						continue
					lift = (1.0 - k) * 10.0
					col.a = k
				var t := TownArt.ground("grass", x, y)
				if not land.has_point(c):
					col = Color(0.8, 0.86, 0.74, col.a)  # the wilds: a shade darker than the town's land
				if t:
					ground.draw_texture(t, at + Vector2(0, lift), col)
				if roads.has(c) and land.has_point(c):
					var rt := TownArt.road(shown_era, _road_mask(c))
					if rt:
						ground.draw_texture(rt, at + Vector2(0, lift), col)
			else:
				_draw_water(c, at, g_outer if reveal < 1.0 else outer)
	# the selected building: a gold diamond on the ground under it (buildings in front still cover it), its sprite glows
	if vis.has(selected):
		var bld := TownRules.find(p, selected)
		if not bld.is_empty():
			var r := _rect_of(bld)
			var a := TownArt.iso(r.position.x, r.position.y) + Vector2(0, -16)
			var b := TownArt.iso(r.end.x - 1, r.position.y) + Vector2(32, 0)
			var c2 := TownArt.iso(r.end.x - 1, r.end.y - 1) + Vector2(0, 16)
			var d := TownArt.iso(r.position.x, r.end.y - 1) + Vector2(-32, 0)
			ground.draw_colored_polygon(PackedVector2Array([a, b, c2, d]), Color(1, 0.8, 0.35, 0.22))
			ground.draw_polyline(PackedVector2Array([a, b, c2, d, a]), Color(1, 0.82, 0.4, 0.95), 2.0)
	if build_grid:
		var gc := Color(1, 0.9, 0.6, 0.13)
		for y in range(land.position.y, land.end.y):
			for x in range(land.position.x, land.end.x):
				var cc := TownArt.iso(x, y)
				ground.draw_polyline(PackedVector2Array([cc + Vector2(0, -16), cc + Vector2(32, 0), cc + Vector2(0, 16),
					cc + Vector2(-32, 0), cc + Vector2(0, -16)]), gc, 1.0)


func _draw_water(c: Vector2i, at: Vector2, shore_of: Rect2i) -> void:
	var m := 0
	for i in TownRules.DIRS.size():
		if shore_of.has_point(c + TownRules.DIRS[i]):
			m |= 1 << i
	var t := TownArt.shore(m) if m > 0 else null
	if t == null:
		var G: Array = TownArt.manifest().get("ground", {}).get("water", [])
		t = TownArt.tex(str(G[posmod(c.x + c.y * 3, G.size())])) if not G.is_empty() else null
	if t:
		ground.draw_texture(t, at)


func _road_mask(c: Vector2i) -> int:
	var m := 0
	for i in TownRules.DIRS.size():
		if roads.has(c + TownRules.DIRS[i]):
			m |= 1 << i
	return m


# ------------------------------------------------------------------ roads and walkers
## The road network: road cells, their connected components, and the road cells by each home's and workplace's door.
func _scan_roads() -> void:
	roads.clear()
	for bld in T(p)["buildings"]:
		if str(bld["type"]) == "road":
			roads[Vector2i(int(bld["x"]), int(bld["y"]))] = true
	comp.clear()
	var cid := 0
	for c in roads:
		if comp.has(c):
			continue
		var q: Array = [c]
		comp[c] = cid
		while not q.is_empty():
			var cur: Vector2i = q.pop_back()
			for d in TownRules.DIRS:
				var nb: Vector2i = cur + d
				if roads.has(nb) and not comp.has(nb):
					comp[nb] = cid
					q.append(nb)
		cid += 1
	homes_doors.clear()
	guard_doors.clear()
	work_doors.clear()
	hang_doors.clear()
	for bld in T(p)["buildings"]:
		var type := str(bld["type"])
		if type == "road" or bool(bld.get("damaged", false)):
			continue
		var doors := _doors(_rect_of(bld))
		if doors.is_empty():
			continue
		var D := TownRules.type_def(type)
		if type == "homes":
			homes_doors.append({"doors": doors, "pop": int(D["pop"][int(bld["level"]) - 1])})
		else:
			work_doors.append(doors)
			if type == "barracks":
				guard_doors.append_array(doors)
			if type in ["market", "barracks", "wonder"]:
				for dc in doors:
					if not hang_doors.has(dc):
						hang_doors.append(dc)
	_walk_dirty = true


func _doors(r: Rect2i) -> Array:
	var out: Array = []
	for y in range(r.position.y - 1, r.end.y + 1):
		for x in range(r.position.x - 1, r.end.x + 1):
			var c := Vector2i(x, y)
			if r.has_point(c):
				continue
			var edge := (x >= r.position.x and x < r.end.x) or (y >= r.position.y and y < r.end.y)  # no diagonal corners
			if edge and roads.has(c):
				out.append(c)
	return out


func _path(a: Vector2i, b: Vector2i) -> Array:
	if a == b:
		return [a]
	var prev := {a: a}
	var q: Array = [a]
	var head := 0
	while head < q.size():
		var cur: Vector2i = q[head]
		head += 1
		if cur == b:
			break
		for d in TownRules.DIRS:
			var nb: Vector2i = cur + d
			if roads.has(nb) and not prev.has(nb):
				prev[nb] = cur
				q.append(nb)
	if not prev.has(b):
		return []
	var path: Array = [b]
	while path[0] != a:
		path.push_front(prev[path[0]])
	return path


## How many walk: residents from the homes' population (about one in three), up to 8 heroes, the guard patrol, and
## the conquered armies' folk (TownRules.folk_count) in small groups; MAX_WALKERS in all, residents giving way.
func _spawn_walkers() -> void:
	_walk_dirty = false
	for w in walkers:
		(w["wrap"] as Node2D).visible = false
		pool.append(w)
	walkers.clear()
	folk_groups.clear()
	if homes_doors.is_empty() and work_doors.is_empty():
		return
	var heroes: Array = p["bpa"].get("heroes_v2", [])
	var pop := int(TownRules.rates(p)["pop"])
	var rng := RandomNumberGenerator.new()
	rng.seed = 1234 + pop
	var starts: Array = []
	for h in homes_doors:
		starts.append_array(h["doors"])
	if starts.is_empty():
		for wd in work_doors:
			starts.append_array(wd)
	var n_hero := mini(heroes.size(), 8)
	# the era's elite guard patrols the streets round the barracks (the chosen guard's army, as campaign sprites)
	var gtex := _guard_tex()
	var n_guard := mini(6, guard_doors.size() * 2) if gtex else 0
	var folk := _folk_plan(rng, mini(TownRules.folk_count(p), MAX_WALKERS - n_hero - n_guard))
	var n_res := mini(int(ceil(pop / 3.0)), MAX_WALKERS - n_hero - n_guard - folk.size())
	for i in n_res + n_hero + n_guard:
		var guard := i >= n_res + n_hero
		var hero: Dictionary = heroes[i - n_res] if i >= n_res and not guard else {}
		var w: Dictionary = pool.pop_back() if not pool.is_empty() else _new_walker()
		_dress(w, hero, i, gtex if guard else null)
		w["guard"] = guard
		var home: Vector2i = guard_doors[rng.randi() % guard_doors.size()] if guard else starts[rng.randi() % starts.size()]
		_start_walker(w, home, rng)
		walkers.append(w)
	for f in folk:
		var w: Dictionary = pool.pop_back() if not pool.is_empty() else _new_walker()
		_dress_folk(w, f["key"], f["art"])
		var g: Dictionary = f["group"]
		w["group"] = g
		w["slot"] = int(f["slot"])
		_start_walker(w, g["spot"], rng)
		w["lane"] = _ring(int(f["slot"]), int(g["size"]))
		if g.get("parade", false):
			w["path"] = (g["route"] as Array).duplicate()
			w["cell"] = w["path"][0]
			w["t"] = -0.75 * int(f["order"])
			w["wait"] = 0.0
			_place_walker(w, TownArt.iso(w["cell"].x, w["cell"].y))
		g["members"].append(w)
		walkers.append(w)
	parade = []


func _start_walker(w: Dictionary, home: Vector2i, rng: RandomNumberGenerator) -> void:
	w["home"] = home
	w["cell"] = home
	w["path"] = []
	w["i"] = 0
	w["t"] = 0.0
	w["wait"] = rng.randf_range(0.0, 4.0)
	w["lane"] = Vector2(rng.randf_range(-9, 9), rng.randf_range(-3, 3)).round()
	w["key_cell"] = Vector2i(999999, 0)
	w["shown"] = true
	(w["wrap"] as Node2D).visible = true
	_place_walker(w, TownArt.iso(home.x, home.y))


## A folk group's members stand in a small ring round their spot (an iso ellipse), so a group reads as a chat.
static func _ring(slot: int, n: int) -> Vector2:
	if n <= 1:
		return Vector2.ZERO
	var a := TAU * slot / n + 0.6
	return Vector2(cos(a) * 11.0, sin(a) * 5.0).round()


## The folk walkers: [{key, art, group, slot, order}], groups of 2 to 4 of one army (the newest arrivals first, as a
## parade from the town's edge), the rest spread over every conquered army in turn.
func _folk_plan(rng: RandomNumberGenerator, n: int) -> Array:
	var out: Array = []
	if n <= 0:
		return out
	var hang := hang_doors.duplicate()
	if hang.is_empty():
		for wd in work_doors:
			hang.append_array(wd)
	if hang.is_empty():
		hang = roads.keys()
	if hang.is_empty():
		return out
	var by: Dictionary = {}
	var order: Array = []
	for k in TownRules.folk_pool(p):
		var art := TownArt.folk(k)
		if art.is_empty():
			continue
		var s := int(TownRules.folk_unit(k).get("stage", 0))
		if not by.has(s):
			by[s] = []
			order.append(s)
		by[s].append([k, art])
	if order.is_empty():
		return out
	var newcomers: Array = parade.filter(func(s): return by.has(int(s)))
	order = newcomers + order.filter(func(s): return not newcomers.has(s))
	var route0 := _parade_route()
	var marched := 0
	var r := 0
	while out.size() < n:
		var s: int = order[r % order.size()]
		var size := mini(rng.randi_range(2, 4), n - out.size())
		var free_spots: Array = hang.filter(func(c): return not _taken(c))
		var spot: Vector2i = free_spots[rng.randi() % free_spots.size()] if not free_spots.is_empty() else hang[rng.randi() % hang.size()]
		var g := {"stage": s, "size": size, "spot": spot, "until": rng.randf_range(10.0, 25.0), "members": []}
		if r < order.size() and newcomers.has(s) and not route0.is_empty():
			var to: Vector2i = route0[-1]
			var best := 1 << 30
			for c in hang:  # the gathering spot nearest the edge they come in by
				var dd: int = absi(c.x - to.x) + absi(c.y - to.y)
				if comp.get(c, -1) == comp.get(route0[-1], -2) and dd < best and dd > 2:
					best = dd
					g["spot"] = c
			to = g["spot"]
			var tail := _path(route0[-1], to)
			if not tail.is_empty():
				g["parade"] = true
				g["spot"] = to
				g["route"] = route0 + tail.slice(1)
		for j in size:
			var kv: Array = by[s][rng.randi() % (by[s] as Array).size()]
			out.append({"key": kv[0], "art": kv[1], "group": g, "slot": j, "order": marched})
			if g.get("parade", false):
				marched += 1
		folk_groups.append(g)
		r += 1
	return out


## A parade's way in: from the wild rim straight onto the road cell nearest the land's front edge (bottom of the
## screen), so new arrivals march in from outside the town.
func _parade_route() -> Array:
	var edge := Vector2i(-999999, 0)
	for c in roads:
		if c.x + c.y > edge.x + edge.y:
			edge = c
	if edge.x == -999999:
		return []
	var d := Vector2i(1, 0) if land.end.x - 1 - edge.x <= land.end.y - 1 - edge.y else Vector2i(0, 1)
	var steps := (land.end.x - 1 - edge.x if d.x == 1 else land.end.y - 1 - edge.y) + RIM
	var route: Array = []
	for k in range(steps, 0, -1):
		route.append(edge + d * k)
	route.append(edge)
	return route


## Shows these armies (stages) marching in from the town's edge the next time the walkers are set out.
func start_parade(stages: Array) -> void:
	parade = stages.duplicate()
	_walk_dirty = true


func _new_walker() -> Dictionary:
	var wrap := Node2D.new()
	objects.add_child(wrap)
	var s := Sprite2D.new()
	wrap.add_child(s)
	var tag := Label.new()
	tag.visible = false
	tag.add_theme_font_size_override("font_size", 9)
	tag.add_theme_color_override("font_color", UIKit.GOLD)
	tag.add_theme_color_override("font_outline_color", UIKit.SOOT)
	tag.add_theme_constant_override("outline_size", 3)
	tag.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tag.size = Vector2(120, 14)
	tag.position = Vector2(-60, -34)
	s.add_child(tag)
	return {"wrap": wrap, "spr": s, "tag": tag}


## The guard's look: a soldier of the chosen guard's army (the campaign sprite of its gate stage's first unit), or null.
func _guard_tex() -> Texture2D:
	var P := TownRules.power(p)
	if (P["guard"] as Dictionary).is_empty():
		return null
	var gate: Array = TownRules.era_def(int(P["guard"]["era"]))["gate"]
	if gate.is_empty():
		return null
	var W: Dictionary = (Data.campaign.get("waves", {}) as Dictionary).get(str(int(gate[0])), {})
	var U: Array = W.get("units", [])
	if U.is_empty():
		return null
	var path := str(U[0].get("se", U[0].get("sprite", "")))
	return UIKit.tex(path) if ResourceLoader.exists(path) else null


## A resident in a villager's clothes, a guard in their army's, or a hero as their own unit (named, for a tap). Small
## 16 px sprites are drawn at 2x so they read at the town's 1x zoom (the 33 px campaign soldiers already do).
func _dress(w: Dictionary, hero: Dictionary, i: int, guard_tex: Texture2D = null) -> void:
	var s: Sprite2D = w["spr"]
	var tex: Texture2D = guard_tex
	w["hero"] = int(hero.get("id", -1)) if not hero.is_empty() else -1
	w["name"] = hero_name(hero)
	w.erase("folk")
	w.erase("group")
	if not hero.is_empty():
		var path := str(DeckCards.stats(Data, hero["card"]).get("sprite", ""))
		if ResourceLoader.exists(path):
			tex = UIKit.tex(path)
	if tex == null:
		tex = UIKit.tex("res://assets/gen/people/%s.png" % PEOPLE[i % PEOPLE.size()])
	var fs := tex.get_height()
	s.texture = tex
	s.vframes = 1
	s.hframes = maxi(1, tex.get_width() / fs)
	s.frame = 0
	s.offset = Vector2(0, -fs / 2.0 + 1)
	s.scale = Vector2(2, 2) if fs <= 20 else Vector2.ONE
	s.self_modulate = Color.WHITE
	_set_tag(w, fs)


## A conquered army's soldier: its folk sheet (rows SE and NE, columns idle and a four-frame walk), feet on the anchor.
func _dress_folk(w: Dictionary, key: String, art: Dictionary) -> void:
	var s: Sprite2D = w["spr"]
	var fr: Vector2i = art["frame"]
	w["hero"] = -1
	w["guard"] = false
	w["folk"] = key
	w["name"] = TownRules.folk_tag(key)
	w["cols"] = int(art["cols"])
	s.texture = art["tex"]
	s.hframes = int(art["cols"])
	s.vframes = int(art["rows"])
	s.frame = 0
	s.offset = (Vector2(fr) / 2.0 - (art["anchor"] as Vector2)).round()
	s.scale = Vector2(2, 2) if fr.y <= 20 else Vector2.ONE
	s.self_modulate = Color.WHITE
	_set_tag(w, int(art["anchor"].y))


func _set_tag(w: Dictionary, h: int) -> void:
	var s: Sprite2D = w["spr"]
	var tag: Label = w["tag"]
	tag.text = str(w["name"])
	tag.visible = false
	var wide := 120.0 if not w.has("folk") else 300.0
	tag.size = Vector2(wide, 14)
	tag.scale = Vector2.ONE / s.scale
	tag.position = Vector2(-wide / 2.0 / s.scale.x, -h - 14.0 / s.scale.x)


func _place_walker(w: Dictionary, at: Vector2) -> void:
	var wrap: Node2D = w["wrap"]
	var key := wrap.position.y
	var cell: Vector2i = w["cell"]
	if cell != w["key_cell"]:
		w["key_cell"] = cell
		key = key_for_cell(cell)
		wrap.position.y = key
	(w["spr"] as Sprite2D).position = at + w["lane"] - Vector2(0, key)


## The part of the map on screen (map-local), a little grown, for culling walkers that can't be seen.
func _view_rect() -> Rect2:
	var vp := get_viewport()
	if vp == null or not cull:
		return Rect2(-1e6, -1e6, 2e6, 2e6)
	var inv := (vp.get_canvas_transform() * get_global_transform()).affine_inverse()
	return (inv * vp.get_visible_rect()).grow(64.0)


func _step_walkers(dt: float) -> void:
	if _walk_dirty:
		_spawn_walkers()
	var anim := int(_t * 6.0)
	var fanim := int(_t * 8.0)
	var view := _view_rect()
	for g in folk_groups:
		if _t >= float(g["until"]) and not g.get("parade", false):
			_regroup(g)
	for w in walkers:
		var s: Sprite2D = w["spr"]
		var path: Array = w["path"]
		var folk: bool = w.has("folk")
		if path.size() < 2 or int(w["i"]) >= path.size() - 1:
			w["wait"] = float(w["wait"]) - dt
			if folk:
				_folk_idle(w)
			else:
				s.frame = 0
			if float(w["wait"]) <= 0.0:
				_new_trip(w)
			continue
		w["t"] = float(w["t"]) + dt / WALK_S
		while float(w["t"]) >= 1.0 and int(w["i"]) < path.size() - 1:
			w["t"] = float(w["t"]) - 1.0
			w["i"] = int(w["i"]) + 1
		var i := int(w["i"])
		if i >= path.size() - 1:
			w["cell"] = path[-1]
			_place_walker(w, TownArt.iso(path[-1].x, path[-1].y))
			w["wait"] = randf_range(2.0, 7.0)
			if w.get("group", {}).get("parade", false):
				w["group"]["parade"] = false
				w["group"]["until"] = _t + randf_range(15.0, 25.0)
			continue
		var a: Vector2i = path[i]
		var b: Vector2i = path[i + 1]
		var f := float(w["t"])
		w["cell"] = a if f < 0.5 else b
		var pa := TownArt.iso(a.x, a.y)
		var pb := TownArt.iso(b.x, b.y)
		var at := pa.lerp(pb, f).round()
		# off screen: keep walking, skip the drawing (and a parade's queue waits out of sight beyond the rim)
		var shown := view.has_point(at) and (f >= -0.6 or i > 0)
		if shown != bool(w.get("shown", true)):
			w["shown"] = shown
			(w["wrap"] as Node2D).visible = shown
		if not shown:
			continue
		_place_walker(w, at)
		s.flip_h = pb.x < pa.x
		if folk:
			var row := 0 if pb.y > pa.y else 1
			s.frame = mini(row, s.vframes - 1) * s.hframes + (1 + (fanim + i) % 4 if s.hframes >= 5 else 0)
			continue
		var hf := s.hframes
		s.frame = (2 + (anim + i) % 2) if hf >= 8 else ((anim + i) % 2 if hf >= 2 else 0)


## A folk walker standing with its group: the idle frame, turned towards the others.
func _folk_idle(w: Dictionary) -> void:
	var s: Sprite2D = w["spr"]
	if not bool(w.get("shown", true)):
		w["shown"] = true
		(w["wrap"] as Node2D).visible = true
	var g: Dictionary = w.get("group", {})
	var c := Vector2.ZERO
	var n := 0
	for m in g.get("members", []):
		if m != w and (m["cell"] as Vector2i) == (w["cell"] as Vector2i):
			c += (m["spr"] as Sprite2D).position
			n += 1
	if n > 0:
		var d := c / n - s.position
		s.flip_h = d.x < 0
		s.frame = (0 if d.y >= 0 else mini(1, s.vframes - 1)) * s.hframes
	else:
		s.frame = (s.frame / s.hframes) * s.hframes


func _taken(c: Vector2i) -> bool:
	for o in folk_groups:
		if o["spot"] == c:
			return true
	return false


## A group moves on to another gathering spot (the market, the barracks or the wonder) after a while.
func _regroup(g: Dictionary) -> void:
	g["until"] = _t + randf_range(14.0, 28.0)
	var from: Vector2i = g["spot"]
	var options: Array = hang_doors.filter(func(c): return c != from and comp.get(c, -1) == comp.get(from, -2) and not _taken(c))
	if options.is_empty():
		return
	g["spot"] = options[randi() % options.size()]


## Off to work, to the market or the wonder, or home again; along the roads only.
func _new_trip(w: Dictionary) -> void:
	var from: Vector2i = w["cell"]
	var goals: Array = []
	if w.has("folk"):
		# conquered troops keep to their group: to its gathering spot, then a chat there
		var spot: Vector2i = w["group"]["spot"]
		w["i"] = 0
		w["t"] = 0.0
		if from == spot:
			w["path"] = []
			w["wait"] = randf_range(2.0, 5.0)
			return
		w["path"] = _path(from, spot)
		w["wait"] = randf_range(1.0, 3.0)
		return
	if w.get("guard", false):
		# a patrol: up and down the roads within a few tiles of the barracks
		var hm: Vector2i = w["home"]
		for c in roads:
			if comp.get(c, -1) == comp.get(from, -2) and absi(c.x - hm.x) + absi(c.y - hm.y) <= 6 and c != from:
				goals.append(c)
		if goals.is_empty():
			w["wait"] = 5.0
			return
		w["path"] = _path(from, goals[randi() % goals.size()])
		w["i"] = 0
		w["t"] = 0.0
		w["wait"] = randf_range(0.5, 2.0)
		return
	if from != w["home"]:
		goals.append(w["home"])
	for wd in work_doors:
		for c in wd:
			if comp.get(c, -1) == comp.get(from, -2):
				goals.append(c)
	if goals.is_empty():
		w["wait"] = 5.0
		return
	var to: Vector2i = goals[randi() % goals.size()] if randf() < 0.75 or from == w["home"] else w["home"]
	w["path"] = _path(from, to)
	w["i"] = 0
	w["t"] = 0.0
	w["wait"] = randf_range(1.0, 4.0)


## The walker under a world point (heroes first), or {}.
func walker_at(wp: Vector2) -> Dictionary:
	var best := {}
	var bd := 14.0
	for w in walkers:
		if not bool(w.get("shown", true)):
			continue
		var s: Sprite2D = w["spr"]
		var at := s.global_position + Vector2(0, -14) - global_position
		var d := at.distance_to(wp)
		if int(w["hero"]) >= 0:
			d -= 4.0
		if d < bd:
			bd = d
			best = w
	return best


func show_tag(w: Dictionary, secs := 3.5) -> void:
	var tag: Label = w["tag"]
	if str(w["name"]) == "":
		return
	tag.visible = true
	var tw := tag.create_tween()
	tw.tween_interval(secs)
	tw.tween_callback(func(): tag.visible = false)


# ------------------------------------------------------------------ taps
## The building under a world point: its footprint first, then (for tall sprites) any opaque pixel, front to back.
func building_at_point(wp: Vector2) -> Dictionary:
	var cell := TownArt.cell_at(wp)
	var b := TownRules.building_at(p, cell)
	if not b.is_empty() and str(b["type"]) != "road":
		return b
	var best := {}
	var best_key := -1.0
	for id in vis:
		var v: Dictionary = vis[id]
		var spr: Sprite2D = v["spr"]
		if spr.texture == null:
			continue
		var wrap: Node2D = v["wrap"]
		var local := wp - (spr.position + wrap.position)
		if local.x < 0 or local.y < 0 or local.x >= spr.texture.get_width() or local.y >= spr.texture.get_height():
			continue
		var img := TownArt.image(spr.texture)
		if img and img.get_pixel(int(local.x), int(local.y)).a > 0.3 and wrap.position.y > best_key:
			best_key = wrap.position.y
			best = TownRules.find(p, int(id))
	return best


# ------------------------------------------------------------------ the ghost and the selection
## Shows a placement ghost for `type` (level 1, or `bld`'s look when moving it) at cell, tinted by whether it fits.
func set_ghost(type: String, cell: Vector2i, ok: bool, reason := "", look := {}) -> void:
	ghost_cells = TownRules.cells(type, cell.x, cell.y)
	ghost_ok = ok
	ghost_label = reason
	if type == "road":
		ghost.visible = false
	else:
		var a := TownArt.building(int(look.get("era", shown_era)), type, int(look.get("level", 1)))
		ghost.visible = not a.is_empty()
		if not a.is_empty():
			var f := TownRules.foot(type)
			ghost.texture = a["tex"]
			ghost.position = (TownArt.iso(cell.x + (f.x - 1) / 2.0, cell.y + (f.y - 1) / 2.0) - a["anchor"]).round()
			ghost.modulate = Color(0.75, 1.0, 0.75, 0.82) if ok else Color(1.0, 0.55, 0.5, 0.7)
	top.queue_redraw()


func clear_ghost() -> void:
	ghost.visible = false
	ghost_cells = []
	top.queue_redraw()


func select(id: int) -> void:
	if vis.has(selected):
		(vis[selected]["spr"] as Sprite2D).modulate = Color.WHITE
	selected = id
	ground.queue_redraw()


func _draw_top() -> void:
	if not ghost_cells.is_empty():
		var col := Color(0.45, 0.95, 0.45, 0.55) if ghost_ok else Color(1.0, 0.3, 0.25, 0.6)
		for c in ghost_cells:
			var cc := TownArt.iso(c.x, c.y)
			var pts := PackedVector2Array([cc + Vector2(0, -16), cc + Vector2(32, 0), cc + Vector2(0, 16), cc + Vector2(-32, 0)])
			top.draw_colored_polygon(pts, Color(col, col.a * 0.45))
			pts.append(pts[0])
			top.draw_polyline(pts, col, 1.0)


func _process(delta: float) -> void:
	_t += delta
	_step_walkers(delta)
	if vis.has(selected):
		var k := 0.5 + 0.5 * sin(_t * 5.0)
		(vis[selected]["spr"] as Sprite2D).modulate = Color(1.0 + 0.25 * k, 1.0 + 0.2 * k, 1.0 + 0.1 * k)


# ------------------------------------------------------------------ the era advance
## World-space size of the drawn town (land, rim and a little water) for the camera.
func world_rect() -> Rect2:
	var r := land.grow(RIM + 1)
	var top_c := TownArt.iso(r.position.x, r.position.y)
	var right := TownArt.iso(r.end.x, r.position.y)
	var bot := TownArt.iso(r.end.x, r.end.y)
	var left := TownArt.iso(r.position.x, r.end.y)
	return Rect2(Vector2(left.x, top_c.y - 120), Vector2(right.x - left.x, bot.y - top_c.y + 120))


## Starts the renovation: the land is re-read but buildings keep their old era's art until sweep() reaches them.
func begin_advance() -> void:
	grow_from = land
	reveal = 0.0
	land = TownRules.bounds(p)
	shown_era = TownRules.era_of(p)
	# the new wilds' trees rise with their land; old trees standing where the town's land now reaches fade away
	# old wild trees still on the rim are swapped for the new era's as the dust sweep passes them
	fading = trees.filter(func(t): return land.has_point(t["cell"]))
	old_rim = trees.filter(func(t): return not land.has_point(t["cell"]))
	trees = []
	_plant_trees()
	var g_outer := grow_from.grow(RIM)
	for t in trees:
		t["swept"] = not g_outer.has_point(t["cell"])
	_resort()
	_tree_reveal()
	ground.queue_redraw()


## Trees during the reveal: those outside the old land's rim come up (fade in, rise 10 px) as their ring of land does,
## the same ramp _draw_ground uses; the cleared ones fade out.
func _tree_reveal() -> void:
	var g_outer := grow_from.grow(RIM)
	for t in trees:
		var c: Vector2i = t["cell"]
		var k := 1.0 if t.get("swept", true) else 0.0
		if reveal < 1.0 and not g_outer.has_point(c):
			var d := maxi(maxi(g_outer.position.x - c.x, c.x - g_outer.end.x + 1), maxi(g_outer.position.y - c.y, c.y - g_outer.end.y + 1))
			k = clampf(reveal * (RIM + 3.0) - d, 0.0, 1.0)
		var wrap: Node2D = t["wrap"]
		wrap.modulate.a = k
		(wrap.get_child(0) as Sprite2D).offset.y = (1.0 - k) * 10.0
	for t in fading:
		if is_instance_valid(t["wrap"]):
			(t["wrap"] as Node2D).modulate.a = clampf(1.0 - reveal * 2.5, 0.0, 1.0)


## The renovation sweep: buildings left of world x take the new era's art. Returns the ids that changed this call.
func sweep(world_x: float) -> Array:
	var changed: Array = []
	var keep: Array = []
	for t in old_rim:
		if TownArt.iso(t["cell"].x, t["cell"].y).x <= world_x:
			if is_instance_valid(t["wrap"]):
				(t["wrap"] as Node2D).queue_free()
		else:
			keep.append(t)
	old_rim = keep
	var any := false
	for t in trees:
		if not t.get("swept", true) and TownArt.iso(t["cell"].x, t["cell"].y).x <= world_x:
			t["swept"] = true
			any = true
	if any:
		_tree_reveal()
	for id in vis:
		var v: Dictionary = vis[id]
		var c: Vector2 = v.get("center", Vector2.ZERO)
		var bld := TownRules.find(p, int(id))
		if bld.is_empty():
			continue
		if c.x <= world_x and int(v["era"]) != int(bld["era"]):
			_apply_vis(v, bld, int(bld["era"]))
			changed.append(int(id))
	return changed


func set_reveal(k: float) -> void:
	reveal = k
	ground.queue_redraw()
	_tree_reveal()
	if k >= 1.0:
		for t in fading + old_rim:
			if is_instance_valid(t["wrap"]):
				(t["wrap"] as Node2D).queue_free()
		fading = []
		old_rim = []
		rebuild()
