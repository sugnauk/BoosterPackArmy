class_name TownArt
extends RefCounted
## The Town's sprites (assets/gen/town, manifest town_art.json from design/models3d/town): buildings per era, type and
## level with their anchors, road and shore autotiles, ground tiles and nature. Art for an era that isn't generated yet
## falls back to the nearest earlier era that has it (and a missing level to the nearest lower one), so the town always
## draws. Grid to screen: tile (x, y) has its centre at (32 (x - y), 16 (x + y)); tiles are 64 x 32.

const ROOT := "res://assets/gen/town/"
const MANIFEST := "res://assets/gen/town/town_art.json"
const TW := 64
const TH := 32

static var _m := {}
static var _tex := {}
static var _img := {}
static var _entry := {}


static func manifest() -> Dictionary:
	if _m.is_empty():
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST)) if FileAccess.file_exists(MANIFEST) else null
		_m = j if j is Dictionary else {"buildings": {}, "roads": {}, "ground": {}}
	return _m


## Forget cached lookups (the art agent may add eras while the game runs in the editor).
static func reload() -> void:
	_m = {}
	_entry.clear()


static func tex(rel: String) -> Texture2D:
	if rel == "":
		return null
	if not _tex.has(rel):
		var path := rel if rel.begins_with("res://") else ROOT + rel
		_tex[rel] = load(path) if ResourceLoader.exists(path) else null
	return _tex[rel]


## The image of a texture (for pixel-exact taps on tall sprites), cached.
static func image(t: Texture2D) -> Image:
	if t == null:
		return null
	var k := t.resource_path
	if not _img.has(k):
		_img[k] = t.get_image()
	return _img[k]


## Tile centre on screen (world pixels) of grid cell (x, y); fractional cells work too.
static func iso(x: float, y: float) -> Vector2:
	return Vector2(32.0 * (x - y), 16.0 * (x + y))


## The grid cell under a world point.
static func cell_at(w: Vector2) -> Vector2i:
	var gx := (w.x / 32.0 + w.y / 16.0) / 2.0
	var gy := (w.y / 16.0 - w.x / 32.0) / 2.0
	return Vector2i(roundi(gx), roundi(gy))


static func era_ids() -> Array:
	var E: Array = manifest().get("eras", [])
	if E.is_empty():
		for e in TownRules.eras():
			E.append(str(e["id"]))
	return E


## The building sprite: {tex, anchor (Vector2: the footprint centre's pixel), statue (Vector2 or null), foot, era_shown}.
## {} if no era has art for it.
static func building(era: int, type: String, level: int) -> Dictionary:
	var key := "%d|%s|%d" % [era, type, level]
	if _entry.has(key):
		return _entry[key]
	var out := {}
	var ids := era_ids()
	var B: Dictionary = manifest().get("buildings", {})
	for e in range(clampi(era, 0, ids.size() - 1), -1, -1):
		var per: Array = B.get(str(ids[e]), {}).get(type, [])
		for lv in range(mini(level, per.size()), 0, -1):
			var en: Variant = per[lv - 1]
			if not (en is Dictionary):
				continue
			var t := tex(str(en["file"]))
			if t == null:
				continue
			out = {"tex": t, "anchor": Vector2(float(en["anchor"][0]), float(en["anchor"][1])), "foot": en.get("footprint", [1, 1]),
				"statue": Vector2(float(en["statue"][0]), float(en["statue"][1])) if en.has("statue") else null, "era_shown": e}
			break
		if not out.is_empty():
			break
	_entry[key] = out
	return out


static func road(era: int, mask: int) -> Texture2D:
	var ids := era_ids()
	var R: Dictionary = manifest().get("roads", {})
	for e in range(clampi(era, 0, ids.size() - 1), -1, -1):
		var eid := str(ids[e])
		var tiles: Array = R.get(eid, {}).get("tiles", [])
		var t: Texture2D = tex(str(tiles[mask])) if mask < tiles.size() else tex("%s/road_%d.png" % [eid, mask])
		if t:
			return t
	return null


static func ground(kind: String, x: int, y: int) -> Texture2D:
	var G: Array = manifest().get("ground", {}).get(kind, [])
	if G.is_empty():
		G = manifest().get("ground", {}).get("grass", [])
	if G.is_empty():
		return null
	return tex(str(G[posmod(x * 7 + y * 13, G.size())]))


static func shore(mask: int) -> Texture2D:
	var S: Array = manifest().get("ground", {}).get("shore", [])
	if mask <= 0 or mask >= S.size() or S[mask] == null:
		return null
	return tex(str(S[mask]))


## A nature sprite: {tex, anchor}. `name` is a common one (common/nature/<name>.png, manifest "nature") or an era's own
## as "<era_id>/<name>" (manifest "era_nature"), which falls back to a common tree when its art is missing.
static func nature(name: String) -> Dictionary:
	var key := "nature|" + name
	if _entry.has(key):
		return _entry[key]
	var out := {}
	var en: Variant = null
	if name.contains("/"):
		en = manifest().get("era_nature", {}).get(name.get_slice("/", 0), {}).get(name.get_slice("/", 1))
	else:
		en = manifest().get("nature", {}).get(name)
	if en is Dictionary:
		var t := tex(str(en["file"]))
		if t:
			out = {"tex": t, "anchor": Vector2(float(en["anchor"][0]), float(en["anchor"][1]))}
	if out.is_empty() and not name.contains("/"):
		var t2 := tex("common/nature/%s.png" % name)
		if t2:
			# 1x1 sprites are 68 wide (a pixel of outline each side); the tile's centre sits 18 px above the bottom
			out = {"tex": t2, "anchor": Vector2(t2.get_width() / 2.0, t2.get_height() - 18.0)}
	if out.is_empty() and name.contains("/"):
		out = nature("tree_round")
	_entry[key] = out
	return out


## Which trees grow in an era's wilds (by its look).
static func era_trees(era: int) -> Array:
	var id := str(TownRules.era_def(era)["id"])
	# the era's own trees from the art (manifest "era_nature"), when it has them
	var own: Dictionary = manifest().get("era_nature", {}).get(id, {})
	if not own.is_empty():
		var names: Array = own.keys()
		names.sort()
		return names.map(func(n): return "%s/%s" % [id, n])
	match id:
		"egypt":
			return ["tree_palm", "tree_dry", "shrubs", "rocks"]
		"rome", "troy":
			return ["tree_cypress", "tree_round", "trees_round", "shrubs", "rocks"]
		"japan", "qin":
			return ["tree_blossom", "tree_pine", "trees_pine", "shrubs", "rocks"]
		"future", "coldwar", "artdeco":
			return ["tree_round", "trees_round", "shrubs", "flowers"]
	return ["tree_pine", "trees_pine", "tree_round", "trees_round", "shrubs", "rocks", "flowers"]


## A conquered army's folk walker (TownRules.folk_data): {tex, frame (cell size), anchor (feet pixel in a cell),
## cols, rows}, or {} when its sheet isn't there. Rows: 0 SE, 1 NE (SW and NW mirror them); columns idle, walk1..4.
## `folk_override` maps a key to a ready texture (tests and previews without the art).
static var folk_override := {}


static func folk(key: String) -> Dictionary:
	var F := TownRules.folk_data()
	var U := TownRules.folk_unit(key)
	var t: Texture2D = folk_override.get(key, null)
	if t == null and not U.is_empty():
		var f := str(U.get("file", ""))
		for c in [f, "folk/" + f.get_file() if f != "" else "", "folk/%s.png" % key]:
			if c != "":
				t = tex(c)
				if t:
					break
	if t == null:
		return {}
	# equal cells: the sheet's size over the listed columns and rows wins over a stale "frame" (the anchor scales with it)
	var cols: int = maxi(1, (F.get("cols", [0, 1, 2, 3, 4]) as Array).size())
	var rows: int = maxi(1, (F.get("rows", [0, 1]) as Array).size())
	var frame := Vector2i(t.get_width() / cols, t.get_height() / rows)
	var fr: Array = F.get("frame", [frame.x, frame.y])
	var an: Array = F.get("anchor", [fr[0] / 2.0, float(fr[1]) - 1.0])
	var anchor := Vector2(float(an[0]) * frame.x / maxf(1.0, float(fr[0])), float(an[1]) * frame.y / maxf(1.0, float(fr[1])))
	return {"tex": t, "frame": frame, "anchor": anchor.round(), "cols": cols, "rows": rows}
