class_name DeckMap
extends RefCounted
## The deckbuilder battlefield, a stand-off: the enemy army drawn up across the top, no-man's-land, your grid of plots
## below it and the king's command post behind. Open ground on both flanks leaves room to ride round a line's end.
## Pure data: the same {w, h, tile, blocked, ground, tree} shape as RegionGen, plus the geometry that maps both armies'
## grids to world positions.

const TILE := 16
const ERA_REGION := {"historical": "greenmarch", "prehistoric": "kiln", "myth": "drowned", "future": "stormsteppe"}

var colw := 48.0
var rowh := 40.0
var field_px := 520.0  # everything above your front rank: the enemy zone plus no-man's-land
var enemy_front := 300.0  # world y of the enemy's front rank edge
var erows := 1            # ranks in the enemy formation
var gap := 260.0
var top_pad := 40.0
var formation := {}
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
	var W := run.next_wave()
	m.formation = run.enemy_formation(W)
	m.erows = int(m.formation["rows"])
	m.gap = float(B.get("gap_px", 260.0))
	m.margin = int(ceil(float(B.get("flank_px", 210.0)) / m.colw))
	m.enemy_front = m.top_pad + m.erows * m.rowh
	m.field_px = m.enemy_front + m.gap
	m.lanes = []
	m.cols = maxi(run.board.cols, int(m.formation["cols"]))
	m.rows = run.board.rows
	m.c_min = 0
	m.c_max = m.cols - 1
	var era: String = db.deck_f[W["army"]]["era"]
	m.region = ERA_REGION.get(era, "greenmarch")
	if era == "prehistoric" and int(W["army"].hash()) % 2 == 0:
		m.region = "frostreach"
	m._generate(db, seed_)
	return m


## A signature of the geometry: when it changes the terrain must be rebuilt.
func key() -> String:
	return "%d|%d|%d|%d|%d|%s" % [c_min, c_max, cols, rows, erows, region]


func col_x(c: float) -> float:
	return (c - c_min + margin + 0.5) * colw


func row_y(r: float) -> float:
	return field_px + (r + 0.5) * rowh


## World position (sim space, not foreshortened) of a board tile's centre.
func post(t: Vector2i) -> Vector2:
	return Vector2(col_x(t.x), row_y(t.y))


func tile_at(p: Vector2) -> Vector2i:
	return Vector2i(int(floor(p.x / colw)) - margin + c_min, int(floor((p.y - field_px) / rowh)))


## World position of a company in the enemy formation: column x, rank y counted back from their front.
func enemy_post(t: Vector2i) -> Vector2:
	return Vector2(col_x(t.x), enemy_front - (t.y + 0.5) * rowh)


## The left and right edges of the open ground (the flanks), in world x.
func flank_x(left: bool) -> float:
	return colw * (margin * 0.45) if left else (w * TILE) - colw * (margin * 0.45)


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
	march_y = field_px + (rows + 0.55) * rowh
	h = int(ceil((march_y + 110.0) / TILE))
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
	var edge_px := colw * 1.1
	for y in h:
		for x in w:
			var i := y * w + x
			var px := (x + 0.5) * TILE
			var py := (y + 0.5) * TILE
			ground[i] = g0 if noise.get_noise_2d(x, y) < 0.15 else g1
			blocked[i] = 0
			tree[i] = 0
			if x == 0 or x == w - 1 or y == 0 or y == h - 1:
				blocked[i] = 1
			elif px < edge_px or px > w * TILE - edge_px:
				# a thin tree line at the very edges: the flanks themselves are open ground
				blocked[i] = 1
				tree[i] = 1 if (x * 31 + y * 17) % 3 != 0 else 0
			elif py > enemy_front and py < field_px and noise.get_noise_2d(x * 2, y * 2) > 0.35:
				ground[i] = gpath  # trampled no-man's-land
			if py > march_y:
				ground[i] = ghome if ghome >= 0 else g1
