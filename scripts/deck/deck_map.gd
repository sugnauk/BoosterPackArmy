class_name DeckMap
extends RefCounted
## The deckbuilder battlefield: a long field in front of your camp. Enemy lanes are dirt roads running down the map, your
## board is a block of fenced plots just before the palisade, and forest closes the flanks. Pure data: the same
## {w, h, tile, blocked, ground, tree} shape as RegionGen, plus the geometry that maps board tiles to world positions.

const TILE := 16
const ERA_REGION := {"historical": "greenmarch", "prehistoric": "kiln", "myth": "drowned", "future": "stormsteppe"}

var colw := 48.0
var rowh := 40.0
var field_px := 520.0  # the enemy's approach, above the board
var margin := 5
var c_min := 0
var c_max := 2
var cols := 3
var rows := 2
var lanes: Array = []
var w := 0  # in sim tiles
var h := 0
var blocked := PackedByteArray()
var ground := PackedByteArray()
var tree := PackedByteArray()
var region := "greenmarch"
var march_y := 0.0


static func build(db: DataDB, run: DeckRun, seed_: int = 1) -> DeckMap:
	var m := DeckMap.new()
	var B: Dictionary = db.deck_run["battle"]
	m.colw = float(B["lane_w"])
	m.rowh = float(B["row_h"])
	m.field_px = float(B["field_px"])
	m.margin = int(B["margin_cols"])
	var W := run.next_wave()
	m.lanes = W["lanes"]
	m.cols = run.board.cols
	m.rows = run.board.rows
	m.c_min = 0
	m.c_max = m.cols - 1
	for l in m.lanes:
		m.c_min = mini(m.c_min, int(l))
		m.c_max = maxi(m.c_max, int(l))
	var era: String = db.deck_f[W["army"]]["era"]
	m.region = ERA_REGION.get(era, "greenmarch")
	if era == "prehistoric" and int(W["army"].hash()) % 2 == 0:
		m.region = "frostreach"
	m._generate(db, seed_)
	return m


## A signature of the geometry: when it changes the terrain must be rebuilt.
func key() -> String:
	return "%d|%d|%d|%d|%s|%s" % [c_min, c_max, cols, rows, str(lanes), region]


func col_x(c: float) -> float:
	return (c - c_min + margin + 0.5) * colw


func row_y(r: float) -> float:
	return field_px + (r + 0.5) * rowh


## World position (sim space, not foreshortened) of a board tile's centre.
func post(t: Vector2i) -> Vector2:
	return Vector2(col_x(t.x), row_y(t.y))


func tile_at(p: Vector2) -> Vector2i:
	return Vector2i(int(floor(p.x / colw)) - margin + c_min, int(floor((p.y - field_px) / rowh)))


## Where enemies of a lane appear, at the far end of the field.
func spawn_pos(lane: int, k: int) -> Vector2:
	return Vector2(col_x(lane) + ((k * 7) % 5 - 2) * 6.0, 26.0 + (k % 3) * 8.0)


func gate() -> Vector2:
	return Vector2(col_x((c_min + c_max) / 2.0), march_y + rowh * 1.1)


func size_px() -> Vector2:
	return Vector2(w * TILE, h * TILE)


func to_sim_map() -> Dictionary:
	return {"w": w, "h": h, "tile": TILE, "blocked": blocked}


func _generate(db: DataDB, seed_: int) -> void:
	var span := c_max - c_min + 1 + margin * 2
	w = int(ceil(span * colw / TILE))
	h = int(ceil((field_px + (rows + 0.6) * rowh + 110.0) / TILE))
	march_y = field_px + (rows + 0.55) * rowh
	var R: Dictionary = db.act["regions"][region]
	var T := RegionGen.TERRAINS
	var g0 := T.find(R["ground"][0])
	var g1 := T.find(R["ground"][1])
	var gpath := T.find(R["ground"][2])
	var ghome := T.find("home")
	var n := w * h
	blocked.resize(n)
	ground.resize(n)
	tree.resize(n)
	var noise := FastNoiseLite.new()
	noise.seed = seed_
	noise.frequency = 0.08
	var lane_px: Array = []
	for l in lanes:
		lane_px.append(col_x(int(l)))
	var x_lo := col_x(c_min) - colw * 1.5
	var x_hi := col_x(c_max) + colw * 1.5
	for y in h:
		for x in w:
			var i := y * w + x
			var px := (x + 0.5) * TILE
			var py := (y + 0.5) * TILE
			ground[i] = g0 if noise.get_noise_2d(x, y) < 0.15 else g1
			blocked[i] = 0
			tree[i] = 0
			var edge := x == 0 or x == w - 1 or y == 0 or y == h - 1
			var outside := px < x_lo or px > x_hi
			if edge:
				blocked[i] = 1
			elif outside and py < march_y + rowh * 0.4:
				# the flanks: forest, thinning near the battle line
				var d := minf(absf(px - x_lo), absf(px - x_hi))
				if d > colw * 1.2 or noise.get_noise_2d(x * 3, y * 3) > 0.1:
					blocked[i] = 1
					tree[i] = 1 if (x * 31 + y * 17) % 3 != 0 else 0
			for lp in lane_px:
				if absf(px - float(lp)) < maxf(colw * 0.6, 12.0) and py < field_px + rowh:
					ground[i] = gpath
			if py > march_y:
				ground[i] = ghome if ghome >= 0 else g1
