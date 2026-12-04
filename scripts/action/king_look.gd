class_name KingLook
extends RefCounted
## The king's look. `k` holds his choices: the 3D kit's categories (King3D: build, outfit, face, hair, beard, moustache,
## headgear, weapon, shield and the extras), colours, arms, name, origin and voice. Where 3D is off (?units=sprite,
## ?lowfx) he is a layered pixel paper doll (assets/gen/king, made by tools/gen_king_parts.py): each 3D choice maps to
## its nearest pixel part, tinted and stacked into one 10-frame strip at runtime, cached under a "king://" key that
## UIKit.tex() resolves.

const CATS := ["build", "cape", "armour", "face", "hair", "beard", "head", "weapon", "shield"]
## Names a random general with a beard doesn't take.
const FEMININE := ["Berenike", "Dagny", "Freya", "Hild", "Isolde", "Livia", "Nerys", "Petra", "Rowena", "Tamsin", "Vesna",
	"Xenia", "Zenobia"]
static var _man: Dictionary = {}
static var _imgs := {}


static func manifest() -> Dictionary:
	if _man.is_empty():
		var f := FileAccess.open("res://assets/gen/king/parts.json", FileAccess.READ)
		_man = JSON.parse_string(f.get_as_text())
	return _man


static func options(cat: String) -> Array:
	return (manifest()["parts"][cat] as Dictionary).keys()


## A fresh, seeded random king (looks, name, arms, origin, voice). `full` also rolls his blood and drops the lean
## towards crowns and beards (the King creator's "Randomise all").
static func random(db: DataDB, seed_: int, full := false) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	var K: Dictionary = db.act["king"]
	var k := {"created": false}
	for c in CATS:
		var o := options(c)
		k[c] = o[rng.randi() % o.size()]
	if not full and rng.randf() < 0.6:
		k["head"] = "crown"
	k["skin"] = rng.randi() % K["skins"].size()
	k["hair_col"] = rng.randi() % K["hair_colors"].size()
	k["primary"] = rng.randi() % K["colors"].size()
	k["secondary"] = rng.randi() % K["colors"].size()
	k["metal"] = ["gold", "silver", "iron", "bronze"][rng.randi() % 4]
	k["name"] = K["names"][rng.randi() % K["names"].size()]
	k["epithet"] = K["epithets"][rng.randi() % K["epithets"].size()]
	var H: Dictionary = K["heraldry"]
	k["arms"] = {"division": H["divisions"][rng.randi() % H["divisions"].size()], "field": rng.randi() % K["colors"].size(),
		"field2": rng.randi() % K["colors"].size(), "charge": H["charges"][1 + rng.randi() % (H["charges"].size() - 1)],
		"tincture": rng.randi() % H["tinctures"].size()}
	k["origin"] = (K["origins"] as Dictionary).keys()[rng.randi() % K["origins"].size()]
	k["voice"] = rng.randi() % K["voices"].size()
	k["pitch"] = snappedf(rng.randf_range(0.85, 1.15), 0.05)
	k["blood"] = rng.randi() % K["blood_colors"].size() if full else 2  # gold: your army's blood (King creator, Colours)
	if King3D.available():
		var L := King3D.random_look(rng, full)
		for key_ in L:
			k[key_] = L[key_]
		k["v3d"] = 1
		if (k["beard"] != "none" or k["moustache"] != "none") and FEMININE.has(k["name"]):
			# a bearded general takes a name that suits a beard
			var NM: Array = (K["names"] as Array).filter(func(n): return not FEMININE.has(n))
			if not NM.is_empty():
				k["name"] = NM[rng.randi() % NM.size()]
		if k["secondary"] == k["primary"]:
			k["secondary"] = (int(k["primary"]) + 3 + rng.randi() % 6) % K["colors"].size()
		if k["arms"]["field2"] == k["arms"]["field"]:
			k["arms"]["field2"] = (int(k["arms"]["field"]) + 4) % K["colors"].size()
	return k


## Make sure the profile has a king (an uncreated random one shows the creator on first launch).
static func ensure(db: DataDB, b: Dictionary) -> Dictionary:
	if not b.has("king") or not (b["king"] is Dictionary):
		b["king"] = random(db, int(Time.get_unix_time_from_system()) % 100000)
	var k: Dictionary = b["king"]
	King3D.migrate(k)  # a king from before the 3D kit: his pixel choices map to 3D ones
	var base := random(db, 1)
	for key in base:
		if not k.has(key):
			k[key] = base[key]
	return k


## The two blood colours of a battle: yours (chosen in the King creator) and the foe's (red, or blue when yours is
## too close to red to tell apart).
static func blood_colors(db: DataDB, b: Dictionary) -> Dictionary:
	var K: Dictionary = db.act["king"]
	var pal: Array = K.get("blood_colors", [[235, 190, 40]])
	var k: Dictionary = b.get("king", {}) if b.get("king") is Dictionary else {}
	var c: Array = pal[int(k.get("blood", 2)) % pal.size()]
	var mine := Color8(int(c[0]), int(c[1]), int(c[2]))
	return {"mine": mine, "foe": Color(0.25, 0.4, 0.95) if too_red(mine) else Color(0.72, 0.08, 0.1)}


## The house colours your troops' models wear (Units3D.house_colors): the King's primary and secondary colours, his
## metal and his arms' charge tincture, each channel with the shades the models bake (dark and light).
static func house_colors(db: DataDB, k: Dictionary) -> Dictionary:
	var pri := tint_of(db, k, "primary")
	var sec := tint_of(db, k, "secondary")
	var met := tint_of(db, k, "metal")
	var T: Array = (db.act["king"]["heraldry"] as Dictionary).get("tinctures", [])
	var arms: Dictionary = k.get("arms", {}) if k.get("arms") is Dictionary else {}
	var ch := met
	if not T.is_empty() and arms.has("tincture"):
		var c: Array = T[int(arms["tincture"]) % T.size()]
		ch = Color8(int(c[0]), int(c[1]), int(c[2]))
	return {"pri": pri, "pri_dark": pri.darkened(0.35), "pri_light": pri.lightened(0.25), "sec": sec,
		"sec_dark": sec.darkened(0.35), "metal": met, "metal_dark": met.darkened(0.35), "charge": ch}


static func too_red(c: Color) -> bool:
	var red := Color(0.7, 0.09, 0.12)
	var d := Vector3(c.r - red.r, c.g - red.g, c.b - red.b).length() * 255.0
	return ((c.h < 0.1 or c.h > 0.9) and c.s > 0.35) or d < 110.0


static func full_name(k: Dictionary) -> String:
	return "%s %s" % [k.get("name", "King"), k.get("epithet", "")]


static func tint_of(db: DataDB, k: Dictionary, t: String) -> Color:
	var K: Dictionary = db.act["king"]
	var c: Array
	match t:
		"skin":
			c = K["skins"][int(k["skin"]) % K["skins"].size()]
		"hair":
			c = K["hair_colors"][int(k["hair_col"]) % K["hair_colors"].size()]
		"primary":
			c = K["colors"][int(k["primary"]) % K["colors"].size()]
		"secondary":
			c = K["colors"][int(k["secondary"]) % K["colors"].size()]
		"metal":
			c = K["metals"].get(k["metal"], [235, 195, 90])
		_:
			return Color.WHITE
	return Color8(int(c[0]), int(c[1]), int(c[2]))


static func _img(file: String) -> Image:
	if not _imgs.has(file):
		var tex: Texture2D = load("res://assets/gen/king/%s.png" % file)
		var im := tex.get_image()
		if im.is_compressed():
			im.decompress()
		im.convert(Image.FORMAT_RGBA8)
		_imgs[file] = im
	return _imgs[file]


static func key(k: Dictionary) -> String:
	var parts: Array = []
	for c in CATS + ["moustache"]:
		parts.append(str(k.get(c, "")))
	for t in ["skin", "hair_col", "primary", "secondary", "metal"]:
		parts.append(str(k.get(t, "")))
	return "king://" + "|".join(parts)


## The composed 240x24 strip for this look, cached under its king:// key.
static func texture(db: DataDB, k: Dictionary) -> Texture2D:
	var kk := key(k)
	if UIKit._tex_cache.has(kk):
		return UIKit._tex_cache[kk]
	var img := compose(db, k)
	var tex := ImageTexture.create_from_image(img)
	UIKit._tex_cache[kk] = tex
	UIKit._tex_cache["lit:" + kk] = tex
	return tex


## Register the look and return its key (a "path" BattleSim and UnitRender accept).
static func sprite_key(db: DataDB, k: Dictionary) -> String:
	texture(db, k)
	return key(k)


static func compose(db: DataDB, k: Dictionary) -> Image:
	var man := manifest()
	var layers: Array = []
	for c in CATS:
		var opts: Dictionary = man["parts"][c]
		var opt := str(k.get(c, ""))
		if not opts.has(opt):
			opt = King3D.px(c, opt)
		if c == "beard" and opt == "none" and str(k.get("moustache", "none")) != "none":
			opt = "moustache"
		if not opts.has(opt):
			opt = opts.keys()[0]
		layers.append_array(opts[opt])
	layers.sort_custom(func(a, b): return int(a["z"]) < int(b["z"]))
	var w := 24 * int(man["frames"])
	var out := Image.create(w, 24, false, Image.FORMAT_RGBA8)
	for L in layers:
		var src := _img(str(L["file"]))
		var tn := str(L["tint"])
		if tn == "none":
			out.blend_rect(src, Rect2i(0, 0, w, 24), Vector2i.ZERO)
			continue
		var col := tint_of(db, k, tn)
		var t := src.duplicate() as Image
		for y in 24:
			for x in w:
				var p := t.get_pixel(x, y)
				if p.a > 0.0:
					t.set_pixel(x, y, Color(p.r * col.r, p.g * col.g, p.b * col.b, p.a))
		out.blend_rect(t, Rect2i(0, 0, w, 24), Vector2i.ZERO)
	# a dark pixel outline, like the rest of the art
	var ol := out.duplicate() as Image
	var ink := Color8(20, 15, 25)
	for y in 24:
		for x in w:
			if out.get_pixel(x, y).a > 0.0:
				continue
			for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var xx: int = x + d.x
				var yy: int = y + d.y
				if xx >= 0 and yy >= 0 and xx < w and yy < 24 and xx / 24 == x / 24 and out.get_pixel(xx, yy).a > 0.0:
					ol.set_pixel(x, y, ink)
					break
	return ol
