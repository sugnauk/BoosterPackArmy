class_name Terrain3D
extends RefCounted
## The battlefield's low-poly ground: a faceted triangle mesh, flat-shaded, one colour per facet (its vertex colours, no
## textures): the biome's grass, sand, mud, snow or red earth blended smoothly over the map's tiles, soft drifts of the
## alternate colour, the trampled ground, the road and the crop fields, rock on the steep faces, snow on the heights, the
## ground marks (craters, scorch, mud, puddles: paint()) and a little variety per facet so the triangles read. Almost
## flat on the valley floor where the armies fight (a few centimetres of relief, so the
## facets catch the light without units sinking in) and rising into real hills and ridges beyond it. The grid is fine
## (1 world unit = one 16 px map tile) over the map and coarsens out to the horizon.
## height_at() interpolates the mesh's own triangles, so everything placed on the ground sits exactly on it.
## The biome is picked per campaign stage (the army's homeland: deserts for Egypt and Babylon, jungle for the Aztecs and
## Vietnam, the mud of the Western Front, alien worlds in the far future); see BIOMES and biome_for().

const EXT := 70.0      # the land runs this far past the map, into the hills
const HILL := 3.4      # the hills' height just past the valley floor
const RAMP := 7.0      # how far the floor takes to rise into them
const FLOOR_BUMP := 0.05  # relief on the valley floor (world units)

## Biomes. g = ground colours [grass, alt, trampled path, camp]; hill, rock and peak colours (peak "" = no snow line);
## grass (the tint of grass tufts and reeds), stone (rocks); trees / bush: prop kinds with weights; flora: flowers;
## reeds; tree_k: how wooded the hills are; cliffs: outcrop kinds; decal: extra ground marks.
const BIOMES := {
	"meadow": {"g": ["6b9a45", "5f8d3e", "8d7b52", "77a04b"], "hill": "5a8a3c", "rock": "8f8c82", "peak": "",
		"grass": "86b852", "stone": "a39f94", "trees": {"oak_a": 3, "oak_b": 3, "birch_a": 1, "birch_b": 1, "pine_a": 1},
		"bush": {"bush": 3, "bush_flower": 2}, "flora": ["flowers_a", "flowers_b"], "tree_k": 1.0, "cliffs": ["cliff_a", "rock_l"]},
	"forest": {"g": ["4f7f3a", "466f33", "7a6646", "5f8a40"], "hill": "3e6a30", "rock": "7e7c74", "peak": "",
		"grass": "6aa046", "stone": "8e8b82", "trees": {"oak_a": 3, "oak_b": 2, "pine_a": 2, "pine_b": 2, "oak_autumn": 1},
		"bush": {"bush": 3, "fern": 2}, "flora": ["flowers_b"], "tree_k": 1.5, "cliffs": ["cliff_a", "boulder"]},
	"pine": {"g": ["5c7f48", "52744a", "7d6c52", "67884d"], "hill": "4d6a44", "rock": "868a8c", "peak": "e9eef2",
		"grass": "7aa055", "stone": "959a9c", "trees": {"pine_a": 4, "pine_b": 4, "birch_a": 1, "pine_snow_a": 1},
		"bush": {"bush": 2, "fern": 1}, "flora": ["flowers_b"], "tree_k": 1.4, "cliffs": ["cliff_a", "cliff_b"]},
	"frost": {"g": ["e6edf2", "d3dee7", "a8a69d", "dbe5ec"], "hill": "e4ebf1", "rock": "8a95a6", "peak": "f6f9fb",
		"grass": "b8c8a0", "stone": "a7b2c2", "trees": {"pine_snow_a": 4, "pine_snow_b": 4, "dead_snow": 2},
		"bush": {"bush_snow": 3}, "flora": [], "tree_k": 1.1, "cliffs": ["cliff_b", "boulder_snow"], "snowfall": true},
	"steppe": {"g": ["a9a15a", "9b9451", "8e7a54", "a3a05c"], "hill": "958f52", "rock": "9c9078", "peak": "",
		"grass": "c9bb64", "stone": "b0a488", "trees": {"oak_autumn": 1, "dead_b": 1, "birch_a": 1},
		"bush": {"bush_dry": 3, "bush": 1}, "flora": ["flowers_a"], "tree_k": 0.35, "cliffs": ["rock_l", "boulder"]},
	"savanna": {"g": ["b9a659", "aa984e", "9b7f52", "b2a05a"], "hill": "a28f4c", "rock": "a08668", "peak": "",
		"grass": "d2bf5e", "stone": "b49a7c", "trees": {"acacia": 4, "dead_b": 1}, "bush": {"bush_dry": 3, "bush": 1},
		"flora": [], "tree_k": 0.45, "cliffs": ["rock_l", "boulder"]},
	"desert": {"g": ["d8c08a", "cdb37b", "b99b69", "d2ba84"], "hill": "caa870", "rock": "b89268", "peak": "",
		"grass": "b9b064", "stone": "c9a77c", "trees": {"palm_a": 3, "palm_b": 3, "dead_b": 1}, "bush": {"bush_dry": 3},
		"flora": [], "tree_k": 0.4, "cliffs": ["cliff_a", "rock_flat"]},
	"badlands": {"g": ["a8653d", "95563a", "8a6b4b", "a06a46"], "hill": "9c5838", "rock": "a35c3c", "peak": "",
		"grass": "a89a58", "stone": "b8704c", "trees": {"dead_a": 2, "dead_b": 2, "cactus_a": 2, "cactus_b": 1},
		"bush": {"bush_dry": 3}, "flora": [], "tree_k": 0.35, "cliffs": ["spire", "cliff_b"]},
	"coast": {"g": ["7fa65e", "d9c68f", "bba374", "86aa64"], "hill": "6f9a54", "rock": "8f9294", "peak": "",
		"grass": "86b062", "stone": "a4a6a2", "trees": {"palm_a": 2, "palm_b": 2, "willow": 1, "cypress": 1},
		"bush": {"bush": 2, "fern": 1}, "flora": ["flowers_a"], "reeds": true, "tree_k": 0.8, "cliffs": ["cliff_a", "rock_l"],
		"decal": "puddle"},
	"marsh": {"g": ["5f8a52", "567d4c", "7a6a4c", "679256"], "hill": "557f48", "rock": "7f8784", "peak": "",
		"grass": "7aa65a", "stone": "8e9692", "trees": {"willow": 3, "oak_a": 1, "dead_a": 1}, "bush": {"bush": 2, "fern": 2},
		"flora": ["flowers_b"], "reeds": true, "tree_k": 1.0, "cliffs": ["rock_l"], "decal": "puddle"},
	"jungle": {"g": ["4f8a3a", "437a32", "7a6040", "568f3f"], "hill": "3c7330", "rock": "6f7a66", "peak": "",
		"grass": "62a844", "stone": "7c8a70", "trees": {"jungle_a": 4, "jungle_b": 3, "palm_a": 1}, "bush": {"fern": 3, "bush_flower": 1},
		"flora": ["flowers_a", "flowers_b"], "reeds": true, "tree_k": 1.9, "cliffs": ["cliff_a", "boulder"], "decal": "puddle"},
	"mud": {"g": ["6b6a46", "6a5a42", "5a4a34", "6f6c48"], "hill": "5f6a45", "rock": "77736a", "peak": "",
		"grass": "8a8c52", "stone": "8a8478", "trees": {"burnt_tree": 3, "dead_a": 2, "stump": 3}, "bush": {"bush_dry": 2},
		"flora": [], "tree_k": 0.5, "cliffs": ["rock_l"], "decal": "mud"},
	"wasteland": {"g": ["6e6a63", "625e58", "4f4a44", "6a665f"], "hill": "5d5953", "rock": "6f6a66", "peak": "",
		"grass": "7d7a5a", "stone": "807a74", "trees": {"burnt_tree": 2, "crystal_tree": 1, "stump": 1}, "bush": {"bush_dry": 1},
		"flora": [], "tree_k": 0.4, "cliffs": ["cliff_b", "spire"], "decal": "scorch"},
	"alien": {"g": ["456b74", "3e5f6a", "5a4a6e", "4b7279"], "hill": "3f5b6e", "rock": "6a5a86", "peak": "",
		"grass": "56b6a0", "stone": "7a6a9a", "trees": {"alien_tree": 3, "crystal_tree": 2, "crystal": 2}, "bush": {"fern": 1},
		"flora": [], "tree_k": 0.9, "cliffs": ["spire", "cliff_b"]},
	"mars": {"g": ["b0663b", "a35c36", "8a5034", "aa6440"], "hill": "9e5532", "rock": "a8603c", "peak": "",
		"grass": "b08a5a", "stone": "b8704a", "trees": {"crystal": 1, "crystal_tree": 1}, "bush": {},
		"flora": [], "tree_k": 0.25, "cliffs": ["spire", "cliff_b"]},
}

## The campaign's armies by biome, by art id (CampaignAges: an army's first-timeline stage; the rest follow their map
## region: REGION_BIOME). A stage's battlefield can name its own (battlefields.json "biome": the Age of Myth's arenas).
const STAGE_BIOME := {
	3: "coast", 4: "steppe", 5: "coast", 6: "desert", 7: "steppe", 8: "desert", 9: "savanna", 11: "desert",
	12: "desert", 15: "steppe", 16: "jungle", 17: "desert", 18: "desert", 19: "forest", 22: "desert", 23: "desert",
	24: "desert", 25: "steppe", 26: "desert", 27: "forest", 28: "pine", 29: "forest", 30: "forest", 34: "frost",
	35: "pine", 36: "pine", 38: "forest", 39: "desert", 40: "desert", 41: "desert", 42: "forest", 43: "steppe",
	44: "steppe", 46: "forest", 47: "steppe", 49: "jungle", 50: "jungle", 51: "desert", 52: "coast", 54: "pine",
	56: "coast", 57: "coast", 59: "forest", 61: "frost", 62: "coast", 63: "coast", 66: "savanna", 67: "forest",
	68: "forest", 69: "mud", 70: "mud", 71: "steppe", 72: "forest", 73: "mud", 76: "frost", 77: "frost", 78: "coast",
	80: "steppe", 81: "frost", 82: "pine", 83: "frost", 84: "jungle", 85: "jungle", 86: "jungle", 87: "jungle",
	88: "jungle", 89: "desert", 90: "desert", 91: "wasteland", 92: "wasteland", 93: "alien", 94: "mars", 95: "mars",
	96: "wasteland", 97: "alien", 98: "alien", 99: "alien", 100: "wasteland",
}
const REGION_BIOME := {"greenmarch": "meadow", "frostreach": "frost", "stormsteppe": "steppe", "kiln": "badlands",
	"drowned": "marsh"}


static func biome_for(stage: int, region: String) -> String:
	var art := CampaignAges.skin_of(stage)
	var own := str(battlefield(stage).get("biome", "")) if art > 100 and stage <= 100 else ""
	if own != "":
		return own
	if STAGE_BIOME.has(art) and stage <= 100:
		return STAGE_BIOME[art]
	if stage > 100:
		return ["meadow", "forest", "desert", "frost", "jungle", "steppe", "mud", "alien"][stage % 8]
	return REGION_BIOME.get(region, "meadow")


## The dressing era by campaign stage (by its army's art id): ancient blades and shields (and the Age of Myth), then
## cannon, then the world wars, then the future.
static func era_for(stage: int) -> String:
	if stage > 100:
		return "ancient"
	var art := CampaignAges.skin_of(stage)
	if art == CampaignAges.VOID_MARINES or (art >= 91 and art <= 100):
		return "future"
	if art > 100:
		return "ancient"
	if art >= 69 and art <= 90:
		return "modern"
	if art >= 51 and art <= 68:
		return "gunpowder"
	return "ancient"


static var _bf: Dictionary = {}


## The stage's battlefield scenario: {scenario, title, rise, fort, biome?} (endless stages rotate through the list).
static func battlefield(stage: int) -> Dictionary:
	if _bf.is_empty():
		var f := FileAccess.open("res://data/deck/battlefields.json", FileAccess.READ)
		if f:
			var d: Variant = JSON.parse_string(f.get_as_text())
			if d is Dictionary:
				_bf = d
	var st: Dictionary = _bf.get("stages", {})
	if st.has(str(stage)):
		return st[str(stage)]
	var rot: Array = _bf.get("endless", [])
	if stage > 100 and not rot.is_empty():
		var sc: String = rot[stage % rot.size()]
		var S: Dictionary = _bf["scenarios"][sc]
		return {"scenario": sc, "title": "", "rise": float(S["rise"]), "fort": ""}
	return {"scenario": "open_plain", "title": "", "rise": 0.0, "fort": ""}


## [maps] The landmark recipes (battlefields.json "landmarks"): recipe -> [[prop, where, count]].
static func landmarks() -> Dictionary:
	battlefield(1)  # (loads the file)
	return _bf.get("landmarks", {})


## [maps] The prop to build a landmark from: the era's own model (prop@era), else the plain one, else the first era's
## that has it; "" when none exists.
static func landmark_prop(kind: String, era_: String) -> String:
	if era_ != "" and Props3D.has(kind + "@" + era_):
		return kind + "@" + era_
	if Props3D.has(kind):
		return kind
	var keys: Array = (Props3D.index().get("props", {}) as Dictionary).keys()
	keys.sort()
	for k in keys:
		if str(k).begins_with(kind + "@"):
			return str(k)
	return ""


## The ruined buildings a scenario stands round its field, scaled by the biome (battlefields.json "ruins" and
## "biome_ruins", from tools/build_battlefields.py): {house, farm, hall (how many), burning (the share on fire),
## where (the dressing zone they stand in)}; {} for none.
static func ruins(scenario: String, biome_id: String) -> Dictionary:
	battlefield(1)  # (loads the file)
	var R: Dictionary = (_bf.get("ruins", {}) as Dictionary).get(scenario, {})
	if R.is_empty():
		return {}
	var out := R.duplicate()
	var f: Dictionary = (_bf.get("biome_ruins", {}) as Dictionary).get(biome_id, {})
	for k in ["house", "farm", "hall"]:
		out[k] = float(R.get(k, 0)) * float(f.get(k, 1.0))
	return out


## "The enemy on a hill": a scenario that stands them this high, or a stage raised this far, reads as one to the player
## (tools/build_battlefields.py HIGH_RISE). No two battles in a row are.
const HIGH_RISE := 2.5
## What a stage's field can turn into when it would repeat the last one (deterministic, by stage). No beach: it needs
## the coast and the sea behind you.
const SWAP_TO := ["open_plain", "valley", "river_crossing", "mountain_pass", "fortress", "ruined_city", "high_ground",
	"ridge", "plateau", "burning_village", "bridge_hold", "forest_ambush"]


## [maps] A scenario's archetype (tools/build_battlefields.py ARCHETYPE): how the two armies stand on the ground.
static func archetype_of(scenario: String, rise: float) -> String:
	match scenario:
		"hold_ridge":
			return "hold_ridge"
		"high_ground", "ridge", "plateau", "beach_landing":
			return "storm_hill"
		"river_crossing", "bridge_hold":
			return "river"
		"fortress", "castle_siege":
			return "castle"
		"mountain_pass", "valley", "forest_ambush":
			return "pass"
		"ruined_city", "burning_village", "trench_line":
			return "ruins"
	return "storm_hill" if rise >= HIGH_RISE else "plain"


## Whether battlefield e (or a {scenario, rise}) puts the enemy up high.
static func is_high(e: Dictionary) -> bool:
	battlefield(1)  # (loads the file)
	var S: Dictionary = (_bf.get("scenarios", {}) as Dictionary).get(str(e.get("scenario", "")), {})
	return float(S.get("rise", 0.0)) >= HIGH_RISE or float(e.get("rise", 0.0)) >= HIGH_RISE


## Whether e may follow prev (the last field fought, {scenario, rise}; {} for none): not the same scenario, and not the
## enemy up high twice running.
static func follows(prev: Dictionary, e: Dictionary) -> bool:
	if prev.is_empty():
		return true
	return str(prev.get("scenario", "")) != str(e.get("scenario", "")) and not (is_high(prev) and is_high(e))


## Stage's battlefield, fought right after prev ({scenario, rise} of the last battle; {} for none): its own when that
## follows prev, else the same stage (title, fort, biome, mood) on another scenario, picked by stage. The guard for what
## battlefields.json's order can't cover: a new run after a fall, territories taken out of order, Endless.
static func battlefield_after(stage: int, prev: Dictionary) -> Dictionary:
	var B := battlefield(stage)
	if follows(prev, B):
		return B
	var S: Dictionary = _bf.get("scenarios", {})
	var n := SWAP_TO.size()
	for k in n:
		var sc: String = SWAP_TO[(stage * 7 + k) % n]
		if not S.has(sc) or sc == str(B.get("scenario", "")) or (sc == "ruined_city" and stage <= 100 and era_for(stage) == "ancient"):
			continue
		var e := B.duplicate(true)
		e["scenario"] = sc
		e["rise"] = float(S[sc]["rise"])
		if not follows(prev, e):
			continue
		if e.get("terrain") is Array and not is_high(e):
			(e["terrain"] as Array).erase("high_ground")
		e["was"] = str(B.get("scenario", ""))
		return e
	return B


static func col(B: Dictionary, key: String) -> Color:
	return Color.html(str(B[key]))



## The battlefield's current ground (the last one built), for ground_y().
static var active: Terrain3D
## The play area's own gentle hills: everything standing on the ground follows it (units, their rings and shadows,
## effects add ground_y()). False keeps the valley floor level.
static var units_follow_ground := true
const PLAY_HILL := 0.6   # the play area's rolling hills (off the board and the main lane)
const WATER_Y := -0.22   # the river's and ponds' surface

var era := "ancient"     # set before build(): craters for the modern eras
var river := {}          # {"z0": centre line z at x = 0, "amp", "freq", "w"} or empty
var ponds: Array = []    # [Vector3(x, z, radius)]
var craters: Array = []  # [Vector3(x, z, radius)]
var lane := Vector2.ZERO # the main battle lane (x from, x to): kept level
# the battlefield's scenario (data/deck/battlefields.json; set before build()): how the ground stages the fight
var scenario := "open_plain"
var rise := 0.0           # the enemy's ground above yours (world units; below 0: you hold the height, hold_ridge)
var ez := Vector2(2.5, 10.0)  # the enemy formation's z range (rear, front edge)
var sea := false          # a beach: the sea along your rear and the left flank
var features: FieldFeatures = null  # [open field] the battlefield's own hills (FieldFeatures.hill_h), or none
var xs := PackedFloat32Array()
var zs := PackedFloat32Array()
var hs := PackedFloat32Array()  # heights at the grid points, row-major (z rows of x)
var play := Rect2()
var flat := Rect2()  # kept dead level (the placement board: its tiles sit flush)
var size := Vector2.ZERO
var biome := "meadow"
var noise := FastNoiseLite.new()
var ridge := FastNoiseLite.new()
var seed_ := 1

# -- the facets' colours (low-poly: one flat colour per triangle, no textures)
## The ground marks painted into the facets (DeckField._put routes these props here instead of laying flat decals on
## the bumpy floor): craters, scorch, mud, puddles and snow patches tint the faces under them.
const MARKS := ["crater", "mud", "puddle", "scorch", "snow_patch"]
var cls_grid := PackedByteArray()  # the map's tiles (set before build()): 0 grass, 1 its alternate, 2 trampled, 3 camp
var cls_w := 0
var cls_h := 0
var tile_u := 16.0 / WorldScale.U  # a map tile in world units
var pal: Array = []  # [grass, alt, trampled, camp, hill, rock, peak (or null), wet, crop] (from the biome)
var cnoise := FastNoiseLite.new()  # soft colour drifts across the ground
var _V := PackedVector3Array()
var _N := PackedVector3Array()
var _C := PackedColorArray()
var paths: Array = []  # [[Vector2 a, Vector2 b, half width]] tracks (world units; set before build(): the hamlet's)
var yards: Array = []  # [[Vector2 centre, radius]] trampled ground round a farmstead (world units; set before build())
var _road: Array = []  # [[Vector2 a, Vector2 b, half width]] the road's and the tracks' segments (world units)
var _crops: Array = []  # [[centre, half size, angle]] crop fields (world units)


## The ground's height at (x, z) for anything placed in the world: units, rings, shadows, effects (world units, the
## current battlefield's; 0 before one is built). Cheap enough to call per instance per frame.
static func ground_y(x: float, z: float) -> float:
	return active.height_at(x, z) if active else 0.0


func river_z(x: float) -> float:
	return float(river["z0"]) + sin(x * float(river["freq"]) + 0.7) * float(river["amp"]) + sin(x * 0.31) * 0.6


## The analytic height (before the mesh is sampled from it): a level valley floor (gentle rolling hills on it once units
## follow the ground, never under the board or in the main lane), rising past the play area into hills (terraced
## plateaus, dunes or drifts by biome) and ridged mountains on the far edges; a river valley behind the enemy, ponds and
## craters cut into the land.
func shape(x: float, z: float) -> float:
	var dx := maxf(play.position.x - x, x - play.end.x)
	var dz := maxf(play.position.y - z, z - play.end.y)
	var out_d := Vector2(maxf(dx, 0.0), maxf(dz, 0.0)).length()
	var k := smoothstep(0.0, RAMP, out_d)
	var wave := 0.65 + 0.35 * sin(x * 0.37 + 1.3) * cos(z * 0.29 - 0.7) + 0.15 * sin(x * 1.1 + z * 0.8)
	var far_k := smoothstep(RAMP * 0.6, RAMP * 5.0, out_d)
	var r := 1.0 - absf(ridge.get_noise_2d(x, z))  # ridged noise: crests and valleys
	var hill := k * HILL * wave
	match biome:
		"desert", "savanna":
			# dunes: long crests across the wind
			hill += k * 0.7 * absf(sin(x * 0.42 + z * 0.18 + noise.get_noise_2d(x, z) * 2.0))
		"frost", "pine":
			hill += k * 0.5 * maxf(0.0, noise.get_noise_2d(x * 0.8 + 40.0, z * 0.8))  # drifts
	if biome in ["steppe", "savanna", "desert", "badlands", "mars", "wasteland"]:
		# terraced plateaus: flat steps and short steep risers (the risers show bare rock)
		var st := 0.75
		var q := hill / st
		var f := q - floorf(q)
		hill = (floorf(q) + smoothstep(0.62, 0.92, f)) * st
	if scenario == "ridge" and dz > 0.0 and z < play.position.y:
		hill *= 0.35  # past the crest the land falls away: the enemy stands against the sky
	var h := hill + far_k * (r * r * 7.0 + 1.0)
	if dx > 0.0:
		# a pass: sheer rock walls right off both flanks; a valley: steep wooded sides
		if scenario == "mountain_pass":
			h += smoothstep(0.0, 2.4, dx) * (6.0 + 2.5 * absf(ridge.get_noise_2d(x * 3.0, z * 3.0)))
		elif scenario == "valley":
			h += smoothstep(0.0, 5.0, dx) * 3.2
		elif scenario == "forest_ambush":
			h += smoothstep(0.0, 6.0, dx) * 1.8  # wooded banks either side of the track
	var bump := lerpf(FLOOR_BUMP, 0.45, k)
	var pt := Vector2(x, z)
	if flat.has_point(pt):
		bump = 0.0
	h += noise.get_noise_2d(x * 3.0, z * 3.0) * bump
	# the play area's own rolling hills (only once units follow the ground), level under the board and in the lane
	if units_follow_ground and k < 1.0:
		var fd := maxf(maxf(flat.position.x - x, x - flat.end.x), maxf(flat.position.y - z, z - flat.end.y))
		var lane_d := maxf(lane.x - x, x - lane.y)
		var m := smoothstep(0.0, 4.0, fd) * smoothstep(0.0, 4.0, lane_d)
		h += (1.0 - k) * m * PLAY_HILL * (0.5 + 0.5 * noise.get_noise_2d(x * 0.35 + 11.0, z * 0.35 - 7.0))
	if features:
		h += features.hill_h(x, z)  # [open field] hills that matter: their tops are high ground
	h += scenario_h(x, z)
	if features and not features.trenches.is_empty():
		# trench_line: the trenches cut into the ground, a low parapet of spoil along their lip
		var pu := pt * WorldScale.U
		var td := 1e9
		for t in features.trenches:
			td = minf(td, Geometry2D.get_closest_point_to_segment(pu, t[0], t[1]).distance_to(pu) / WorldScale.U)
		if td < 1.6:
			h += -0.55 * (1.0 - smoothstep(0.35, 0.7, td)) + 0.16 * maxf(0.0, 1.0 - absf(td - 1.0) / 0.5)
	# the river: its valley cuts through the hills behind the enemy, its bed sits under the water
	if not river.is_empty():
		var dzr := absf(z - river_z(x))
		var w: float = river["w"]
		var valley := 1.0 - smoothstep(w, w + float(river.get("bank", 5.0)), dzr)
		h = lerpf(h, minf(h, 0.15 + absf(noise.get_noise_2d(x, z)) * 0.3), valley)
		var bed := -0.55
		if river.get("ford", false) and x > play.position.x and x < play.end.x:
			bed = -0.42  # the ford: knee-deep, your army wades it
		h = lerpf(h, bed, 1.0 - smoothstep(w * 0.35, w, dzr))
	if features and features.bridge.size.x > 0.0:
		# [layouts] the bridge: the ground the troops walk on rises to its deck (the bridge prop covers it), ramping off
		# its ends on the banks
		var bp := pt * WorldScale.U
		var br: Rect2 = features.bridge
		if bp.x > br.position.x and bp.x < br.end.x:
			var e := minf(bp.y - br.position.y, br.end.y - bp.y) / WorldScale.U
			if e > 0.0:
				h = lerpf(h, maxf(h, 0.5), smoothstep(0.0, 1.5, e))
	for p in ponds:
		var d: float = Vector2(p.x, p.y).distance_to(pt)
		h = lerpf(h, minf(h, 0.1), 1.0 - smoothstep(p.z, p.z + 3.0, d))
		h = lerpf(h, -0.5, 1.0 - smoothstep(p.z * 0.5, p.z, d))
	for c in craters:
		var d: float = Vector2(c.x, c.y).distance_to(pt) / c.z
		if d < 1.6:
			h += -0.55 * (1.0 - smoothstep(0.0, 1.0, d)) + 0.18 * maxf(0.0, 1.0 - absf(d - 1.05) / 0.55)
	if sea:
		# the beach: the land runs down under the sea behind your camp and off the left flank
		var s_k := maxf(smoothstep(play.end.y + 3.8, play.end.y + 6.0, z), smoothstep(play.position.x + 3.0, play.position.x - 3.0, x))
		h = lerpf(h, minf(h, -1.1), s_k)
	return h


## The scenario's own lift of the ground (world units) along the field: the enemy's rise and the slope down from it to
## your side. Level from the board's front edge on (the board never tilts), no steeper than a soldier can walk in the
## lanes (a plateau's steep sides keep a ramp in the middle).
func scenario_h(x: float, z: float) -> float:
	if rise == 0.0:
		return 0.0
	var front := flat.position.y - 0.6  # the slope ends before the board
	match scenario:
		"hold_ridge":
			# you hold the crest: the ground falls away in front of your board down to where they form up, and on
			# below them (rise is negative: how far below you they stand)
			var drop := rise * (1.0 - smoothstep(ez.y + 0.4, front, z))
			if z < ez.x - 0.5:
				drop += rise * 0.35 * (1.0 - smoothstep(ez.x - 9.0, ez.x - 0.5, z))
			return drop
		"high_ground", "ridge":
			var p := rise * (1.0 - smoothstep(ez.y + 0.6, front, z))
			if scenario == "ridge" and z < ez.x - 0.5:
				p *= lerpf(0.45, 1.0, smoothstep(ez.x - 9.0, ez.x - 0.5, z))  # the far side of the crest
			return p
		"plateau":
			var lane_c := (lane.x + lane.y) * 0.5
			var ramp := 1.0 - smoothstep(2.0, 5.0, absf(x - lane_c))
			var w := lerpf(rise * 1.6, minf(front - ez.y - 2.0, rise * 4.0), ramp)
			var z0 := ez.y + 1.2
			# the mesa's top a little uneven, its faces steep (a long ramp up the middle)
			return rise * (1.0 - smoothstep(z0, z0 + w, z)) + (0.12 * noise.get_noise_2d(x * 0.7, z * 0.7) if z < z0 else 0.0)
		"fortress", "castle_siege":
			return rise * (1.0 - smoothstep(ez.y + 0.3, minf(front, ez.y + 7.0), z))
		"beach_landing":
			return rise * (1.0 - smoothstep(ez.y + 0.8, minf(front, ez.y + 6.0), z)) * (0.85 + 0.15 * noise.get_noise_2d(x * 0.5, 3.0))
		"mountain_pass":
			return rise * (1.0 - smoothstep(ez.y, front, z))
		"river_crossing", "ruined_city", "bridge_hold", "trench_line":
			var mid := (ez.y + front) * 0.5
			return rise * (1.0 - smoothstep(ez.y + 0.3, mid - 3.5, z))
	return 0.0


## [ground] Whether (x, z) is in the river's water (a ford, the shallows; a bridge's deck stands above it).
func is_water(x: float, z: float) -> bool:
	if river.is_empty():
		return false
	return absf(z - river_z(x)) < float(river["w"]) * 0.8 and height_at(x, z) < WATER_Y


## Pick the seeded features for this map: a river valley behind the enemy (watered biomes), ponds on the flanks,
## shell craters past the field in the modern eras.
func _features(rng: RandomNumberGenerator) -> void:
	river = {}
	ponds = []
	craters = []
	lane = Vector2(play.get_center().x - play.size.x * 0.18, play.get_center().x + play.size.x * 0.18)
	var wet: bool = biome in ["meadow", "forest", "pine", "marsh", "jungle", "coast", "steppe", "savanna", "frost"]
	sea = scenario == "beach_landing"
	if scenario == "river_crossing":
		# the ford across no-man's land, between the enemy's line and your board
		var front := flat.position.y - 0.6
		river = {"z0": (ez.y + front) * 0.5 + 0.4, "amp": rng.randf_range(0.3, 0.6), "freq": rng.randf_range(0.08, 0.12),
			"w": 1.7, "bank": 2.2, "ford": true}
	elif scenario == "bridge_hold" and features and features.water_y >= 0.0:
		# the river across no-man's land: too deep to ford in the middle (the bridge is the dry way; wading is slow)
		river = {"z0": features.water_y / WorldScale.U, "amp": 0.1, "freq": 0.1, "w": 1.6, "bank": 2.4}
	elif sea or rise < 0.0:
		pass  # (below a held ridge the land runs on down: no river at the old water line)
	elif (wet and rise < 1.5) or (rng.randf() < 0.25 and rise < 1.5 and biome not in ["desert", "mars", "alien", "wasteland", "badlands"]):
		river = {"z0": play.position.y - rng.randf_range(7.0, 10.0), "amp": rng.randf_range(1.2, 2.4),
			"freq": rng.randf_range(0.08, 0.14), "w": rng.randf_range(1.4, 2.0)}
	var n_ponds := 0 if sea else int({"marsh": 4, "jungle": 3, "coast": 2, "meadow": 2, "forest": 2}.get(biome, 0))
	for i in n_ponds:
		var x := (play.position.x - rng.randf_range(4.0, 9.0)) if i % 2 == 0 else (play.end.x + rng.randf_range(4.0, 9.0))
		ponds.append(Vector3(x, rng.randf_range(play.position.y + 4.0, play.end.y - 2.0), rng.randf_range(1.4, 2.4)))
	if era in ["modern", "gunpowder"] or biome in ["mud", "wasteland"]:
		for i in rng.randi_range(5, 9):
			var x := play.position.x - rng.randf_range(3.0, 12.0) if rng.randf() < 0.5 else play.end.x + rng.randf_range(3.0, 12.0)
			craters.append(Vector3(x, rng.randf_range(play.position.y - 6.0, play.end.y + 4.0), rng.randf_range(1.0, 1.8)))


## The water: a low-poly ribbon down the river and an octagon on each pond (flat, at WATER_Y), or null.
func water_mesh() -> ArrayMesh:
	if river.is_empty() and ponds.is_empty() and not sea:
		return null
	var V := PackedVector3Array()
	var tris: Array = []
	if not river.is_empty():
		var w: float = float(river["w"]) * 0.8
		var x := -EXT
		while x < size.x + EXT:
			var z0 := river_z(x)
			var z1 := river_z(x + 1.0)
			var a := Vector3(x, WATER_Y, z0 - w)
			var b := Vector3(x, WATER_Y, z0 + w)
			var c := Vector3(x + 1.0, WATER_Y, z1 - w)
			var d := Vector3(x + 1.0, WATER_Y, z1 + w)
			tris.append([a, c, b])
			tris.append([b, c, d])
			x += 1.0
	if sea:
		# one sheet under the whole map at the waterline: the land stands above it wherever it isn't sea
		var a := Vector3(-EXT, WATER_Y, -EXT)
		var b := Vector3(size.x + EXT, WATER_Y, -EXT)
		var c := Vector3(-EXT, WATER_Y, size.y + EXT)
		var d := Vector3(size.x + EXT, WATER_Y, size.y + EXT)
		tris.append([a, b, c])
		tris.append([b, d, c])
	for p in ponds:
		var c := Vector3(p.x, WATER_Y, p.y)
		var r: float = p.z * 0.82
		for i in 8:
			var a0 := TAU * i / 8.0 + 0.3
			var a1 := TAU * (i + 1) / 8.0 + 0.3
			tris.append([c, c + Vector3(cos(a0) * r, 0, sin(a0) * r), c + Vector3(cos(a1) * r, 0, sin(a1) * r)])
	for tr in tris:
		# Godot's front faces wind clockwise seen from above
		var a: Vector3 = tr[0]
		var b: Vector3 = tr[1]
		var c: Vector3 = tr[2]
		if (b - a).cross(c - a).y > 0.0:
			V.append(a)
			V.append(c)
			V.append(b)
		else:
			V.append(a)
			V.append(b)
			V.append(c)
	var N := PackedVector3Array()
	N.resize(V.size())
	N.fill(Vector3.UP)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = V
	arr[Mesh.ARRAY_NORMAL] = N
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


## The ground's triangle budget (0 = none): DeckField sets it from the graphics preset (Low: 60k). A grid over it is
## drawn with wider cells, the same shape at less detail.
static var max_tris := 0
## The grid's cell over the map in world units: DeckField sets base_cell by the graphics preset's "ground" (Low 0.4,
## Medium and High 0.33: small facets that read as broken ground, not big plates); `cell` is what was built (wider when
## the budget asked for it).
static var base_cell := 1.0
static var cell := 1.0


## Grid lines: one per `cell` world units over [a, b], then coarser steps out to EXT beyond.
static func _axis(a: float, b: float) -> PackedFloat32Array:
	var out: Array = []
	var n := maxi(1, int(ceil((b - a) / cell)))
	for i in n + 1:
		out.append(a + (b - a) * i / n)
	var step := 0.8 * cell
	var p := a
	while p > a - EXT:
		p -= step
		out.push_front(p)
		step *= 1.1 if p > a - 16.0 else 1.25
	step = 0.8 * cell
	p = b
	while p < b + EXT:
		p += step
		out.append(p)
		step *= 1.1 if p < b + 16.0 else 1.25
	return PackedFloat32Array(out)


## Build the mesh. map_size: the map in world units; play_: the flat valley floor; cls: unused (kept for callers).
func build(map_size: Vector2, play_: Rect2, biome_: String, seed_in: int, cls: Callable) -> ArrayMesh:
	size = map_size
	play = play_
	biome = biome_ if BIOMES.has(biome_) else "meadow"
	seed_ = seed_in
	noise.seed = seed_in
	noise.frequency = 0.09
	ridge.seed = seed_in + 7
	ridge.frequency = 0.022
	ridge.fractal_octaves = 3
	var frng := RandomNumberGenerator.new()
	frng.seed = seed_in * 7 + 3
	_features(frng)
	active = self
	cell = base_cell
	xs = _axis(0.0, map_size.x)
	zs = _axis(0.0, map_size.y)
	var gtris := (xs.size() - 1) * (zs.size() - 1) * 2
	var tries := 0
	while max_tris > 0 and gtris > max_tris and tries < 6:
		tries += 1
		cell *= sqrt(float(gtris) / float(max_tris)) * 1.03
		xs = _axis(0.0, map_size.x)
		zs = _axis(0.0, map_size.y)
		gtris = (xs.size() - 1) * (zs.size() - 1) * 2
	var nx := xs.size()
	var nz := zs.size()
	hs.resize(nx * nz)
	for j in nz:
		for i in nx:
			hs[j * nx + i] = shape(xs[i], zs[j])
	_palette()
	var ntri := (nx - 1) * (nz - 1) * 2
	_V.resize(ntri * 3)
	_N.resize(ntri * 3)
	_C.resize(ntri * 3)
	var t := 0
	var h := 0
	for j in nz - 1:
		for i in nx - 1:
			var p00 := Vector3(xs[i], hs[j * nx + i], zs[j])
			var p10 := Vector3(xs[i + 1], hs[j * nx + i + 1], zs[j])
			var p01 := Vector3(xs[i], hs[(j + 1) * nx + i], zs[j + 1])
			var p11 := Vector3(xs[i + 1], hs[(j + 1) * nx + i + 1], zs[j + 1])
			var tris: Array
			if (i + j) % 2 == 0:
				tris = [[p00, p11, p10], [p00, p01, p11]]
			else:
				tris = [[p00, p01, p10], [p10, p01, p11]]
			for tr in tris:
				var a: Vector3 = tr[0]
				var b: Vector3 = tr[2]  # (Godot's front faces wind clockwise)
				var c: Vector3 = tr[1]
				var n := (b - a).cross(c - a).normalized()
				if n.y < 0.0:
					n = -n
				h = (h * 1103515245 + 12345 + i * 7 + j * 131) & 0x7FFFFFFF
				var colr := _face_col((a + b + c) / 3.0, n, i, j, h)
				_V[t] = a
				_V[t + 1] = b
				_V[t + 2] = c
				_N[t] = n
				_N[t + 1] = n
				_N[t + 2] = n
				_C[t] = colr
				_C[t + 1] = colr
				_C[t + 2] = colr
				t += 3
	return _mesh()


## The mesh from the facet arrays (one surface: vertex colours and flat normals).
func _mesh() -> ArrayMesh:
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = _V
	arr[Mesh.ARRAY_NORMAL] = _N
	arr[Mesh.ARRAY_COLOR] = _C
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


func _palette() -> void:
	var B: Dictionary = BIOMES[biome]
	var g: Array = B["g"]
	pal = [Color.html(g[0]), Color.html(g[1]), Color.html(g[2]), Color.html(g[3]), col(B, "hill"), col(B, "rock"),
		Color.html(str(B["peak"])) if str(B["peak"]) != "" else null, Color.html(g[2]).darkened(0.45),
		Color.html(g[1]).lerp(Color(0.86, 0.74, 0.36), 0.55)]
	cnoise.seed = seed_ + 31
	cnoise.frequency = 0.07
	cnoise.fractal_octaves = 2
	_road.clear()
	_crops.clear()
	if features:
		for k in range(features.road.size() - 1):
			_road.append([features.road[k] / WorldScale.U, features.road[k + 1] / WorldScale.U, 0.55])
		for f in features.fields:
			var R: Rect2 = f["rect"]
			_crops.append([R.get_center() / WorldScale.U, R.size * 0.5 / WorldScale.U, float(f["rot"])])
	_road.append_array(paths)


func _tile_col(i: int, j: int) -> Color:
	return pal[cls_grid[clampi(j, 0, cls_h - 1) * cls_w + clampi(i, 0, cls_w - 1)]]


## The ground's own colour at (x, z), before relief and facet shading: the map's tiles blended smoothly (no square
## cells), soft drifts toward the alternate colour, the crop fields and the road.
func ground_col(x: float, z: float) -> Color:
	var dr := cnoise.get_noise_2d(x, z)
	var c: Color = (pal[0] as Color).lerp(pal[1], clampf(0.5 + dr * 1.4, 0.0, 1.0))
	# broad patches a shade lighter (sun-bleached, dry) or darker (damp), so a one-colour ground still reads as land
	var lt := cnoise.get_noise_2d(x * 0.55 + 71.0, z * 0.55 - 13.0)
	c = c.lightened(clampf(lt * 0.7, 0.0, 0.22)).darkened(clampf(-lt * 0.5, 0.0, 0.14))
	if cls_w > 0 and x > -tile_u and z > -tile_u and x < size.x + tile_u and z < size.y + tile_u:
		var fx := x / tile_u - 0.5
		var fz := z / tile_u - 0.5
		var i0 := int(floor(fx))
		var j0 := int(floor(fz))
		var u := fx - i0
		var v := fz - j0
		var tc := _tile_col(i0, j0).lerp(_tile_col(i0 + 1, j0), u).lerp(_tile_col(i0, j0 + 1).lerp(_tile_col(i0 + 1, j0 + 1), u), v)
		c = tc.lerp(c, 0.4)  # (the map's own patches, softened by the same drifts as the land round it)
	var p := Vector2(x, z)
	for cr in _crops:
		var d: Vector2 = (p - (cr[0] as Vector2)).rotated(-float(cr[2]))
		var hsz: Vector2 = cr[1]
		if absf(d.x) < hsz.x and absf(d.y) < hsz.y:
			c = (pal[8] as Color).darkened(0.0 if int(floor((d.y + hsz.y) / 0.9)) % 2 == 0 else 0.14)  # furrows
	for y in yards:
		var dy := p.distance_to(y[0]) / float(y[1])
		if dy < 1.0:
			c = c.lerp(pal[2], 0.75 if dy < 0.7 else 0.4)
	for sg in _road:
		var dd := Geometry2D.get_closest_point_to_segment(p, sg[0], sg[1]).distance_to(p)
		var hw: float = sg[2]
		if dd < hw + 0.4:
			c = c.lerp((pal[2] as Color).lightened(0.05), 1.0 if dd < hw else 0.5)
			break
	return c


## One facet's colour: the ground's, then the hills' colour with height, bare rock on the steep faces, snow on the
## heights (a ragged line, facet by facet), the wet beds of the river and ponds, and the facet's own light: a touch
## lighter or darker by its tilt and at random, so the triangles read even on the nearly level valley floor.
func _face_col(cen: Vector3, n: Vector3, i: int, j: int, h: int) -> Color:
	var c := ground_col(cen.x, cen.z)
	c = c.lerp(pal[4], clampf(cen.y / HILL, 0.0, 1.0) * 0.7)
	# hollows a little darker, crests a little lighter
	var curv := cen.y - (_hgrid(i - 1, j) + _hgrid(i + 2, j) + _hgrid(i, j - 1) + _hgrid(i, j + 2)) * 0.25
	var k := 1.0 + clampf(curv * 0.5, -0.1, 0.08)
	var steep := 1.0 - n.y
	if steep > 0.14:
		c = c.lerp(pal[5], clampf((steep - 0.14) * 3.5, 0.0, 0.85))
	var r := float(h % 1000) / 1000.0
	if pal[6] != null and cen.y > 4.3 + cnoise.get_noise_2d(cen.x * 3.0, cen.z * 3.0) * 1.2 + r * 0.4:
		c = c.lerp(pal[6], 0.92)
	if cen.y < -0.1:
		c = c.lerp(pal[7], 0.65)  # the river bed and pond floors: wet and dark
	var soft := sqrt(minf(1.0, cell))  # (finer facets: subtler steps between neighbours)
	k += ((r - 0.5) * 0.1 + clampf((n.x * 0.6 - n.z * 0.4) * 1.6, -0.08, 0.08)) * soft
	return Color(c.r * k, c.g * k, c.b * k)


## Paint the ground marks into the facets under them and rebuild the mesh: [[kind (MARKS), centre (world units), scale]].
## Craters and scorch darken the ground (a crater's rim a shade lighter), mud and puddles wet it, snow patches whiten it;
## the edge is ragged facet by facet. Returns the new mesh (null when nothing was painted).
func paint(marks: Array) -> ArrayMesh:
	if marks.is_empty() or _C.is_empty():
		return null
	var nx := xs.size()
	var wet: Color = (pal[7] as Color).lerp(Color(0.32, 0.36, 0.4), 0.35)
	for mk in marks:
		var kind := str(mk[0])
		var c0: Vector2 = mk[1]
		var r: float = {"crater": 1.05, "scorch": 0.95, "mud": 1.3, "puddle": 1.2, "snow_patch": 1.1}.get(kind, 1.0) * float(mk[2])
		var i0 := _cell(xs, c0.x - r)
		var i1 := _cell(xs, c0.x + r)
		var j0 := _cell(zs, c0.y - r)
		var j1 := _cell(zs, c0.y + r)
		for j in range(j0, j1 + 1):
			for i in range(i0, i1 + 1):
				for s in 2:
					var f := ((j * (nx - 1) + i) * 2 + s) * 3
					var cen := (_V[f] + _V[f + 1] + _V[f + 2]) / 3.0
					var d := Vector2(cen.x, cen.z).distance_to(c0) / r
					var rag := float((i * 73 + j * 151 + s * 37) % 100) / 100.0 * 0.25
					if d > 1.0 - rag * 0.5:
						continue
					var cc: Color = _C[f]
					match kind:
						"crater":
							cc = cc.darkened(0.42) if d < 0.62 else cc.lightened(0.1)
						"scorch":
							cc = cc.lerp(Color(0.13, 0.11, 0.1), 0.75 - d * 0.35)
						"mud":
							cc = cc.lerp((pal[7] as Color), 0.7)
						"puddle":
							cc = cc.lerp(wet, 0.85) if d < 0.7 else cc.lerp(pal[7], 0.5)
						"snow_patch":
							cc = cc.lerp(Color(0.92, 0.94, 0.97), 0.85)
					_C[f] = cc
					_C[f + 1] = cc
					_C[f + 2] = cc
	return _mesh()


## The map's ground as a small image (one pixel per map tile, the facets' own colours): the tactical map's backdrop.
func map_image() -> Image:
	var img := Image.create(maxi(1, cls_w), maxi(1, cls_h), false, Image.FORMAT_RGB8)
	for j in cls_h:
		for i in cls_w:
			var x := (i + 0.5) * tile_u
			var z := (j + 0.5) * tile_u
			var c := ground_col(x, z).lerp(pal[4], clampf(height_at(x, z) / HILL, 0.0, 1.0) * 0.7)
			img.set_pixel(i, j, c)
	return img


func _hgrid(i: int, j: int) -> float:
	var nx := xs.size()
	return hs[clampi(j, 0, zs.size() - 1) * nx + clampi(i, 0, nx - 1)]


static func _cell(a: PackedFloat32Array, v: float) -> int:
	return clampi(a.bsearch(v) - 1, 0, a.size() - 2)


## The ground's height at (x, z): the mesh's own triangle there (so props and units sit exactly on it).
func height_at(x: float, z: float) -> float:
	if xs.size() < 2:
		return 0.0
	var i := _cell(xs, x)
	var j := _cell(zs, z)
	var nx := xs.size()
	var u := clampf((x - xs[i]) / (xs[i + 1] - xs[i]), 0.0, 1.0)
	var v := clampf((z - zs[j]) / (zs[j + 1] - zs[j]), 0.0, 1.0)
	var h00 := hs[j * nx + i]
	var h10 := hs[j * nx + i + 1]
	var h01 := hs[(j + 1) * nx + i]
	var h11 := hs[(j + 1) * nx + i + 1]
	if (i + j) % 2 == 0:
		# diagonal 00-11: triangles (00, 11, 10) where u >= v, (00, 01, 11) where u < v
		if u >= v:
			return h00 + (h10 - h00) * u + (h11 - h10) * v
		return h00 + (h01 - h00) * v + (h11 - h01) * u
	# diagonal 10-01: triangles (00, 01, 10) where u + v <= 1, (10, 01, 11) otherwise
	if u + v <= 1.0:
		return h00 + (h10 - h00) * u + (h01 - h00) * v
	return h11 + (h01 - h11) * (1.0 - u) + (h10 - h11) * (1.0 - v)
