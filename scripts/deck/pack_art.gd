class_name PackArt
extends RefCounted
## Booster pack art (tools/gen_packs.py): a rendered battle scene under a foil wrapper, stacked from layers on one
## 300 x 480 frame:
##   back   the scene and the wrapper, drawn through the foil shader (pack_foil.gdshader) with the pack's foil mask
##   pop    the hero, cut out (it can lean with the tilt, and on small tiles it is enlarged from its feet so the pack
##          reads as one big hero)
##   front  the kicker, and on the fixed packs the gold-leaf title
## Army and boss packs share a back (their age's battlefield; the burning skyline) and get their own hero; their title
## and sub line are written here, in the spots the fixed packs' titles take.

const DIR := "res://assets/gen/packs/"
const SHOP := {"recruit": "shop_recruit", "attack": "shop_attack", "support": "shop_support", "economy": "shop_support",
	"elite": "shop_elite", "mythic": "shop_mythic", "legend": "legend", "premium": "legend", "general": "legend", "warlord": "legend"}
const THUMB_POP := 1.32  # how much the hero grows on a small tile
## The opening's effects (tools/gen_pack_fx.py): HD low-poly art drawn a few times bigger than this, the size the game
## lays each one out at (so it stays crisp when the opening scales it up).
const FX := {"pack_rays": Vector2(384, 384), "pack_ring": Vector2(192, 192), "pack_glow": Vector2(128, 128),
	"pack_spark": Vector2(14, 14), "pack_scrap": Vector2(12, 10), "pack_banner": Vector2(256, 56)}

static var _meta: Dictionary = {}
static var _shader: Shader
static var _last_finish: Dictionary = {}  # back -> the finish info() last chose for it (foil's default)


static func meta() -> Dictionary:
	if _meta.is_empty():
		var f := FileAccess.open(DIR + "packs.json", FileAccess.READ)
		if f != null:
			_meta = JSON.parse_string(f.get_as_text())
	return _meta


static func frame() -> Vector2:
	var s: Array = meta().get("size", [300, 480])
	return Vector2(float(s[0]), float(s[1]))


static func strip_rows() -> int:
	return int(meta().get("strip", 28))


## What a pack looks like: {back, pop, pop_rect, front, front_rect, title, sub, kind, tier, finish}. p is a pack (DeckRun.pack or a
## pending entry: kind, style, art, art_id) or a shop entry (kind, style).
static func info(p: Dictionary) -> Dictionary:
	var M := meta()
	var packs: Dictionary = M.get("packs", {})
	var kind := str(p.get("kind", "free"))
	var art_id := str(int(p.get("art_id", 0)))
	var out := {"kind": kind, "back": "", "pop": "", "front": "", "title": "", "sub": "", "tier": PackTier.tier_of(Data, p)}
	if kind == "boss" and (M.get("bosses", {}) as Dictionary).has(art_id):
		var B: Dictionary = M["bosses"][art_id]
		out.merge({"back": "boss", "pop": "boss_" + art_id, "pop_rect": B["pop"], "glow_rect": B["pop_glow"], "title": B["title"],
			"sub": B["sub"]}, true)
	elif kind == "army" and (M.get("armies", {}) as Dictionary).has(art_id):
		var A: Dictionary = M["armies"][art_id]
		out.merge({"back": A["plate"], "pop": "army_" + art_id, "pop_rect": A["pop"], "glow_rect": A["pop_glow"], "title": A["title"],
			"sub": A["sub"]}, true)
	else:
		var id := str(p.get("wrap", ""))  # a pack can name its own wrapper (the starting wildcard wears the Elite's)
		if not packs.has(id):
			id = str(SHOP.get(kind, ""))
		var style := str(p.get("style", ""))
		if id == "" and style.begins_with("age"):
			id = "age_" + style.substr(3)
		if id == "" or not packs.has(id):
			id = str(p.get("art", ""))
		if not packs.has(id):
			id = "legend" if kind in ["boss", "premium"] else "age_1"
		out["back"] = id
		if (packs[id] as Dictionary).has("pop"):
			out["pop"] = id + "_pop"
			out["pop_rect"] = packs[id]["pop"]
			out["glow_rect"] = packs[id].get("pop_glow", packs[id]["pop"])
	var bk: Dictionary = packs.get(out["back"], {})
	if bk.has("front"):
		out["front"] = str(out["back"]) + "_front"
		out["front_rect"] = bk["front"]
	out["finish"] = finish_of(p, int(out["tier"]), str(out["back"]))
	_last_finish[str(out["back"])] = out["finish"]
	return out


static func tex(name: String) -> Texture2D:
	return UIKit.tex(DIR + name + ".png")


static func _rect(a: Array) -> Rect2:
	return Rect2(float(a[0]), float(a[1]), float(a[2]), float(a[3]))


## The foil material for a pack's back (one per pack: the mask differs; phase staggers the sweep between tiles). fin: its
## wrapper finish ("" none; "-" the one info() last chose for this back).
static func foil(back: String, strength := 0.55, tier := -1, fin := "-") -> ShaderMaterial:
	if _shader == null:
		_shader = load("res://shaders/pack_foil.gdshader")
	var m := ShaderMaterial.new()
	m.shader = _shader
	m.set_shader_parameter("mask", tex(back + "_foil"))
	m.set_shader_parameter("nrm", tex("foil_normal"))
	m.set_shader_parameter("strength", 0.8 if back in ["legend", "shop_mythic"] else strength)
	m.set_shader_parameter("phase", float(absi(hash(back)) % 100) / 100.0)
	if tier >= 0:
		# the pack ladder: the wrapper in its tier's colour (PackTier)
		var tc := PackTier.colour(Data, tier)
		m.set_shader_parameter("tier_col", Color(tc.r, tc.g, tc.b, 1.0))
	if fin == "-":
		fin = str(_last_finish.get(back, ""))
	var FN: Dictionary = meta().get("finish", {}).get("finishes", {})
	if fin != "" and FN.has(fin):
		var E: Dictionary = FN[fin]
		m.set_shader_parameter("fin_on", true)
		m.set_shader_parameter("fin", tex("fin_" + fin))
		m.set_shader_parameter("fin_fx", tex("fin_%s_fx" % fin))
		m.set_shader_parameter("fin_stain", Color(str(E.get("stain", "000000"))))
		var sw := Color(str(E.get("sweep", "ffffff")))
		m.set_shader_parameter("fin_sweep", Color(sw.r, sw.g, sw.b, 1.0 if E.has("sweep") else 0.0))
		m.set_shader_parameter("fin_anim", int(E.get("anim", 0)))
		var cells: Array = meta()["finish"].get("glint_cells", [15, 24])
		m.set_shader_parameter("fin_cells", Vector2(float(cells[0]), float(cells[1])))
	return m


## A pack's wrapper finish (tools/pack_art/finishes.py; purely cosmetic): its kind's own, else one of its tier's pool
## picked by the pack's own seed (its kind, style, wrapper and look: a shop booster's look stays with it once bought
## and opened), so the same pack always wears the same one; "" for none. back: its wrapper (info's "back").
static func finish_of(p: Dictionary, tier: int, back: String) -> String:
	var FN: Dictionary = meta().get("finish", {})
	var kind := str(p.get("kind", "free"))
	var K: Dictionary = FN.get("kinds", {})
	if K.has(kind):
		return str(K[kind])
	var pool: Array = FN.get("pools", {}).get(str(tier), [])
	if pool.is_empty():
		return ""
	var key := "%s|%s|%s|%d|%d" % [kind, str(p.get("style", "")), back, int(p.get("art_id", 0)), int(p.get("look", 0))]
	return str(pool[absi(key.hash()) % pool.size()])


static func _tr(t: Texture2D, r: Rect2, s: float) -> TextureRect:
	var tr := TextureRect.new()
	tr.texture = t
	tr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_SCALE
	tr.position = r.position * s
	tr.size = r.size * s
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return tr


## An effect's laid-out size (its path; FX).
static func fx_size(path: String) -> Vector2:
	var k := path.get_file().get_basename()
	return FX[k] if FX.has(k) else UIKit.tex(path).get_size()


## An effect at sc times its laid-out size, drawn smooth.
static func fx_rect(path: String, sc: float) -> TextureRect:
	var r := _tr(UIKit.tex(path), Rect2(Vector2.ZERO, fx_size(path)), sc)
	r.custom_minimum_size = r.size
	return r


## A pack drawn `height` px tall. thumb: a small tile (the hero grows from its feet so it reads at a glance).
static func make(I: Dictionary, height: float, thumb := false) -> Control:
	var F := frame()
	var s := height / F.y
	var root := Control.new()
	root.custom_minimum_size = F * s
	root.size = F * s
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var back := _tr(tex(str(I["back"])), Rect2(Vector2.ZERO, F), s)
	back.name = "Back"
	back.material = foil(str(I["back"]), 0.55, int(I.get("tier", -1)), str(I.get("finish", "")))
	root.add_child(back)
	if str(I.get("pop", "")) != "":
		var h := hero(I, s)
		if thumb:
			h.scale = Vector2.ONE * THUMB_POP
			h.position.y += _rect(I["pop_rect"]).size.y * s * 0.04
		root.add_child(h)
	if str(I.get("front", "")) != "":
		var fr := _tr(tex(str(I["front"])), _rect(I["front_rect"]), s)
		fr.name = "Front"
		root.add_child(fr)
	if str(I.get("title", "")) != "":
		words(root, I, s)
	return root


## The hero layer, frame-sized: its soft glow and shadow (shipped small, stretched back) under the cut-out. Its pivot is
## at the hero's feet, so scaling it grows the hero up out of the pack.
static func hero(I: Dictionary, s: float) -> Control:
	var F := frame()
	var h := Control.new()
	h.name = "Pop"
	h.size = F * s
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pr := _rect(I["pop_rect"])
	h.pivot_offset = Vector2(pr.position.x + pr.size.x * 0.5, pr.end.y) * s
	if I.has("glow_rect") and ResourceLoader.exists(DIR + str(I["pop"]) + "_glow.png"):
		h.add_child(_tr(tex(str(I["pop"]) + "_glow"), _rect(I["glow_rect"]), s))
	h.add_child(_tr(tex(str(I["pop"])), pr, s))
	return h


## An army or boss pack's title and sub line, in the fixed packs' title spots: Handjet gold over a dark outline.
static func words(root: Control, I: Dictionary, s: float) -> void:
	var M := meta()
	var F := frame()
	var tw := float(M.get("title_w", 267.0)) * s
	var px := float(M.get("title_px", 49.0)) * s
	var t := Label.new()
	t.name = "Title"
	t.text = str(I["title"])
	t.clip_text = true  # no minimum width: out of the tree a Label clamps its size to a stale one (the text is fitted below)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	t.add_theme_font_override("font", UIKit.font("title"))
	t.add_theme_constant_override("outline_size", maxi(2, int(px * 0.16)))
	_fit(t, int(px), tw)
	t.add_theme_color_override("font_color", Color("f6d77a") if str(I.get("kind")) != "boss" else Color("ffd8a0"))
	t.add_theme_color_override("font_outline_color", Color("120a04"))
	t.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	t.add_theme_constant_override("shadow_offset_y", maxi(1, int(px * 0.06)))
	t.size = Vector2(F.x * s, px * 1.3)
	t.position = Vector2(0, float(M.get("title_y", 389.0)) * s - t.size.y / 2.0)
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(t)
	var spx := maxf(6.0, 11.5 * s)
	var u := Label.new()
	u.name = "Sub"
	u.text = str(I["sub"])
	u.clip_text = true
	u.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	u.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	u.add_theme_font_override("font", UIKit.font("bold"))
	u.add_theme_constant_override("outline_size", maxi(1, int(spx * 0.22)))
	_fit(u, int(spx), F.x * s * 0.84)
	u.add_theme_color_override("font_color", Color("e6d6b0"))
	u.add_theme_color_override("font_outline_color", Color("05070a"))
	u.size = Vector2(F.x * s, spx * 1.5)
	u.position = Vector2(0, float(M.get("sub_y", 422.5)) * s - u.size.y / 2.0)
	u.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(u)
	# below ~90 px tall the sub line is unreadable: leave the title alone
	u.visible = height_ok(s)


## Shrink a label's font until its text fits in width w. Measured with the font itself: a Label that is not yet in the
## tree reports a stale minimum size.
static func _fit(l: Label, px: int, w: float) -> void:
	var f: Font = l.get_theme_font("font")
	var ol := float(l.get_theme_constant("outline_size"))
	var fs := maxi(5, px)
	while fs > 5 and f.get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + ol > w:
		fs -= 1
	l.add_theme_font_size_override("font_size", fs)


static func height_ok(s: float) -> bool:
	return frame().y * s >= 150.0
