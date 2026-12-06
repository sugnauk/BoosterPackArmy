class_name CardFace
extends RefCounted
## The art-first face that cards with honours wear (CardFinish): the troop's battle shot edge to edge
## (tools/gen_battle_art.py), its tier's frame and emblem (tools/gen_honours.py), the name straight on the art, a short
## rules panel (the ability's one-liner, "ability_short"), the four stats and, on Valour cards, the Valour Order.
## The finish itself is one shader (shaders/card_face.gdshader), one mode per finish, reading back what is drawn under
## it, so it works on any art; Fire's numbers come from data/deck/finishes.json "fire".
## Built into a DeckCardView (its size, signals, picking and tooltip stay), in its 60x84 card units; the art is laid
## out on the 120x168 grid of the mockups, so positions here are halved.
## Layers, bottom to top: art (or a portrait on a backdrop when the troop has no battle shot yet), under_<tier>
## (frame, scrims, rules panel), the hero cut-out (Full Art and up: it breaks out over the frame), the finish pass,
## top_<tier> (brackets, emblem, tier badge, Valour Order box), then the text.

const ROM := ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
const TXT := Color8(240, 232, 214)
const ACC := Color8(255, 214, 120)
## The stat badges' icon colours: attack, health, range, speed.
const STAT_COL := [Color(1.0, 0.62, 0.5), Color(0.62, 1.0, 0.62), Color(0.66, 0.84, 1.0), Color(1.0, 0.9, 0.5)]
const ART := "res://assets/gen/battleart/%s%s.png"
const ARMY_ART := "res://assets/gen/battleart/army/%s%s.png"
const HON := "res://assets/gen/honours/%s.png"
## finishes whose hero breaks out of the frame (the mockups' Renown, Glory and Immortal, bar these)
const NO_BREAKOUT := ["altart", "scarred", "starfield"]
## The Standard face ("Field plate", tools/gen_standard_cards.py): its layers, and its window in mockup units.
const STD := "res://assets/gen/standard/%s.png"
const STD_WIN := Rect2(9.0, 25.0, 102.0, 77.0)
## The power badge, top right, in card units (120x168): tools/gen_standard_cards.py BADGE has the same numbers.
const BADGE := Rect2(85.0, 0.0, 35.0, 22.5)


## The honours face's floating POWER number and label, in card units (finishes.json layout "power", tools/gen_honours.py):
## set down and in from the corner, inside the frame.
static func power_box() -> Rect2:
	var a: Array = (CardFinish.data().get("layout", {}) as Dictionary).get("power", [])
	return Rect2(float(a[0]), float(a[1]), float(a[2]), float(a[3])) if a.size() == 4 else BADGE


## The battle-shot art of a card ("" when it has none yet): recruits by troop id; the army and boss packs' captured
## units and bosses by the model they wear ("<army>/<unit>", Units3D.key_for_card). kind: "", "_cut", "_sky", "_alt", "_z".
static func art_path(c: Dictionary, kind := "") -> String:
	var src := str(c.get("src", ""))
	var p := ""
	if src == "recruit":
		p = ART % [str(c["id"]), kind]
	elif src in ["faction", "commander"]:
		var key := Units3D.key_for_card(Data, c)
		if key == "":
			return ""
		p = ARMY_ART % [key, kind]
	else:
		return ""
	return p if ResourceLoader.exists(p) else ""


## Whether a card wears the Standard Field plate face: a recruit without honours whose posed figure has been made.
static func std_ok(c: Dictionary) -> bool:
	return str(c.get("src", "")) == "recruit" and ResourceLoader.exists(STD % ("fig/" + str(c.get("id", ""))))


## The family (the plate's colour) of a Standard recruit, by its class (tools/honours/card3.py FAMILY).
static func std_family(c: Dictionary) -> String:
	var U: Dictionary = (Data as DataDB).deck_rec["units"].get(c["id"], {})
	var fam := {"Archers": "ranged", "Skirmishers": "ranged", "Light cavalry": "mounted", "Heavy cavalry": "mounted",
		"Artillery": "engine", "Siege units": "engine", "Engineers": "engine", "Support": "command", "Royal guard": "command"}
	return str(fam.get(str(U.get("cls_name", "")), "foot"))


## The Standard face: the window's spotlight and the troop's posed figure (both tagged "std_layer": the 3D card draws
## them itself, with parallax), the plate in the rarity colour over them (the window cut out), the class emblem
## watermark, the power badge, then the text. Cards without a posed figure (enemy and captured troops, commanders) show
## their portrait or sprite in the window.
static func build_standard(v: DeckCardView) -> void:
	var c: Dictionary = v.card
	var db: DataDB = Data
	var u := v.size.x / 120.0
	var fam := std_family(c)
	var wr := Rect2(STD_WIN.position * u, STD_WIN.size * u)
	_tex(v, UIKit.tex(STD % ("spot_" + fam)), wr.position, wr.size, true).set_meta("std_layer", "spot")
	if std_ok(c):
		_tex(v, UIKit.tex(STD % ("fig/" + str(c["id"]))), wr.position, wr.size, true).set_meta("std_layer", "fig")
	else:
		_window_art(v, c, db, wr)
	_tex(v, UIKit.tex(STD % ("plate_" + rar_of(c))), Vector2.ZERO, v.size, true)
	power_badge(v, u)
	var U: Dictionary = db.deck_rec["units"].get(c["id"], {})
	var ep := STD % ("emblem_" + str(U.get("cls_name", "")).to_lower().replace(" ", "_"))
	if ResourceLoader.exists(ep):
		var em := _tex(v, UIKit.tex(ep), Vector2(88.0, 104.0) * u, Vector2(22.0, 22.0) * u, true)
		em.modulate = Color(1, 1, 1, 0.3)
	v.tooltip_text = "%s\n%s" % [DeckCards.title(db, c), str(DeckCards.stats(db, c)["desc"])]
	_std_texts(v, c, db, U)
	var tx := Control.new()
	tx.size = v.size
	tx.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tx.draw.connect(v._draw_texts.bind(tx))
	v.add_child(tx)


static func _std_texts(v: DeckCardView, c: Dictionary, db: DataDB, U: Dictionary) -> void:
	var st := DeckCards.stats(db, c)
	var sq := DeckCards.sim_squad(db, c)
	var nm := DeckCards.title(db, c)
	nm = nm.get_slice(": ", nm.get_slice_count(": ") - 1)
	_t(v, nm, Rect2(8.5, 5.4, 75.0, 12.0), 13.5, TXT, "title")
	v._texts[-1]["emboss"] = true
	var sub := ""
	if not U.is_empty():
		sub = "%s · %s · " % [ROM[clampi(int(U.get("age", 0)), 0, 10)], str(U.get("cls_name", ""))]
	else:
		sub = "%s · " % str(db.deck_rec["cat_names"].get(DeckCards.cat(db, c), ""))
	_t(v, sub + "×%d" % int(c["n"]), Rect2(8.8, 16.6, 75.0, 6.0), 5.4, Color8(236, 228, 212), "bold")
	var ash := str(U.get("ability_short", ""))
	if ash == "":
		ash = str(st["desc"]).get_slice(". ", 0)
	_t(v, str(U.get("ability_name", Tactics.label(db, c))), Rect2(9.0, 104.5, 78.0, 8.0), 8.4, ACC, "title")
	_t(v, ash, Rect2(9.0, 113.0, 102.0, 7.0), 6.4, TXT, "body")
	var sy := 168.0 - 19.5
	var vals := [["ATK", DeckCardView._num(float(st["dmg"]))], ["HP", DeckCardView._num(float(st["hp"]))],
		["RNG", str(int(st["rng"]))], ["SPD", str(int(round(float(sq.get("speed", 62)))))]]
	var cw := 102.0 / 4.0
	for i in vals.size():
		var x0 := 9.0 + i * cw
		_t(v, str(vals[i][0]), Rect2(x0, sy + 2.2, 9.0, 5.8), 4.6, Color8(190, 182, 168), "bold")
		_t(v, str(vals[i][1]), Rect2(x0 + 9.0, sy, cw - 10.0, 9.5), 10.5, TXT, "title")
	var r := str(c["r"])
	_t(v, r.to_upper(), Rect2(9.0, 168.0 - 9.2, 40.0, 4.6), 4.4, db.rarity_color(r).lightened(0.15), "bold")


static func build(v: DeckCardView) -> void:
	var c: Dictionary = v.card
	var db: DataDB = Data
	var D := CardFinish.data()
	var tier := CardFinish.tier(c)
	var fin := CardFinish.surface(c)
	var mode := CardFinish.mode(c)
	var valour := CardFinish.is_valour(c)
	var u := v.size.x / 120.0          # screen pixels per mockup unit
	var L: Dictionary = D.get("layout", {})
	var pan0 := 168.0 - float(L.get("panel_valour", 47) if valour else L.get("panel", 33))
	# ---- the art
	var ap := art_path(c)
	if fin == "altart" and art_path(c, "_alt") != "":
		ap = art_path(c, "_alt")
		mode = 0
	if ap != "":
		_tex(v, UIKit.tex(ap), Vector2.ZERO, v.size, true).set_meta("lenti", art_path(c, "_z") if ap == art_path(c) else "")  # DeckCardView.set_lenticular
	else:
		_backdrop(v, c, db)
	_tex(v, UIKit.tex(HON % ("under_" + tier)), Vector2.ZERO, v.size, true)
	# the hero breaks out over the frame (clipped above the rules panel)
	if ["renown", "glory", "immortal"].has(tier) and not NO_BREAKOUT.has(fin) and art_path(c, "_cut") != "":
		var clip := Control.new()
		clip.clip_contents = true
		clip.size = Vector2(v.size.x, (pan0 - 1.0) * u)
		clip.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(clip)
		var cr := TextureRect.new()
		cr.texture = UIKit.tex(art_path(c, "_cut"))
		cr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		cr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		cr.stretch_mode = TextureRect.STRETCH_SCALE
		cr.size = v.size
		cr.mouse_filter = Control.MOUSE_FILTER_IGNORE
		clip.add_child(cr)
		cr.set_meta("lenti_cut", true)
	# ---- the finish pass
	if mode > 0:
		# the finish reads back what is drawn under it: copy the screen first (the whole viewport: a rect copy is
		# placed wrongly under the UI's content scale in the web renderer)
		var bb := BackBufferCopy.new()
		bb.copy_mode = BackBufferCopy.COPY_MODE_VIEWPORT
		v.add_child(bb)
		var fx := ColorRect.new()
		fx.size = v.size
		fx.mouse_filter = Control.MOUSE_FILTER_IGNORE
		fx.material = material(c, tier, mode)
		v.add_child(fx)
		v._shine = fx.material  # the pointer tilts the light (DeckCardView._tilt)
	_tex(v, UIKit.tex(HON % ("top_" + tier)), Vector2.ZERO, v.size, true)
	# the rarity rim over the tier's frame (the tier's trim shows just inside it)
	_tex(v, UIKit.tex(STD % ("rim_" + rar_of(c))), Vector2.ZERO, v.size, true)
	# the raised pieces in the tier's metal (tools/gen_honours.py raised): the name plate, the POWER badge, the rules
	# glass and the stat medallions, with their shadow and the rarity's accent line. Card3D lifts each off the face.
	_tex(v, UIKit.tex(HON % ("raised_shadow_" + tier)), Vector2.ZERO, v.size, true).set_meta("raised_shadow", true)
	_tex(v, UIKit.tex(HON % ("raised_" + tier)), Vector2.ZERO, v.size, true).set_meta("raised", true)
	if ResourceLoader.exists(HON % ("crest_" + tier)):
		_tex(v, UIKit.tex(HON % ("crest_" + tier)), Vector2.ZERO, v.size, true).set_meta("raised", true)
	var acc := _tex(v, UIKit.tex(HON % "raised_accent"), Vector2.ZERO, v.size, true)
	acc.set_meta("raised", true)
	acc.self_modulate = db.rarity_color(rar_of(c)).lightened(0.1)
	power_badge(v, u, false)
	_marks(v, c, u)
	_texts(v, c, db, D, tier, valour, pan0)
	for e in v._texts:
		# the lettering on the raised pieces is struck in: a light edge above, a dark one below (no halo: the plates
		# carry it)
		var on := raised_of(c, Rect2(e["r"].position * 2.0, e["r"].size * 2.0))
		if on in ["name", "power", "sub"]:
			e["halo"] = true  # the floating letters keep a soft dark glow against the art
			e["emboss"] = true
	v.tooltip_text = "%s\n%s\n%s" % [DeckCards.title(db, c), CardFinish.label(c), str(DeckCards.stats(db, c)["desc"])]
	var tx := Control.new()
	tx.size = v.size
	tx.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tx.set_meta("texts", true)
	tx.draw.connect(v._draw_texts.bind(tx))
	v.add_child(tx)


## The raised pieces of an honours face (tools/gen_honours.py RAISED_BOX, in card units): [[kind, Rect2], ...] - the
## name plate, the POWER badge, the rules glass (taller with a Valour Order) and the four stat medallions.
static func raised_boxes(c: Dictionary) -> Array:
	var B: Dictionary = CardFinish.data().get("raised", {}).get("box", {})
	if B.is_empty():
		return []
	var rr := func(a: Array) -> Rect2: return Rect2(float(a[0]), float(a[1]), float(a[2]), float(a[3]))
	# the finer text pieces first (a text goes with the first box round its centre): they mirror _texts' boxes
	var L: Dictionary = CardFinish.data().get("layout", {})
	var valour := CardFinish.is_valour(c)
	var y := 168.0 - float(L.get("panel_valour", 56) if valour else L.get("panel", 42)) + float(L.get("ability_dy", 1.6))
	var sy := float(L.get("stats_y", 147.9))
	var out := [["sub", Rect2(20.4, 16.6, 64.6, 6.4)], ["abil", Rect2(7.0, y - 0.3, 100.0, 8.0)], ["rule", Rect2(7.0, y + 7.6, 107.0, 11.8)]]
	for i in 4:
		out.append(["statn", Rect2(7.5 + i * 26.25 - 0.5 + 11.0, sy, 14.8, 9.2)])
	out.append(["foot", Rect2(7.0, float(L.get("foot_y", 158.8)) - 0.4, 106.0, 5.4)])
	out += [["name", rr.call(B["name"])], ["power", rr.call(B["power"])],
		["rules", rr.call(B["rules_valour"] if valour else B["rules"])]]
	for s in B["stats"]:
		out.append(["stats", rr.call(s)])
	if B.has("crest"):
		out.append(["crest", rr.call(B["crest"])])
	return out


## Which raised piece a text box (card units) sits on ("" for none): by its centre; the POWER texts by the badge.
static func raised_of(c: Dictionary, box: Rect2) -> String:
	var p := box.get_center()
	if BADGE.has_point(p) or power_box().has_point(p):
		return "power"
	for b in raised_boxes(c):
		if (b[1] as Rect2).grow(0.6).has_point(p):
			return str(b[0])
	return ""


## The rarity a card's frame wears (its art files: plate_, rim_, badge_).
static func rar_of(c: Dictionary) -> String:
	var r := str(c.get("r", "common"))
	return r if DeckCards.RAR.has(r) else "common"


## The POWER badge, top right: the frame in the rarity's tones (tools/gen_standard_cards.py), the number and its label.
static func power_badge(v: DeckCardView, u: float, frame := true) -> void:
	if frame:
		_tex(v, UIKit.tex(STD % ("badge_" + rar_of(v.card))), BADGE.position * u, BADGE.size * u, true)
	var b := BADGE  # _t's boxes are in card units too
	if frame:
		_t(v, str(v.power), Rect2(b.position.x + 2.4, b.position.y + 1.6, b.size.x - 4.8, 14.0), 17.5, Color8(255, 250, 238), "title",
			HORIZONTAL_ALIGNMENT_CENTER)
		_t(v, "POWER", Rect2(b.position.x + 2.4, b.end.y - 8.0, b.size.x - 4.8, 4.6), 4.3, Color(1, 1, 1, 0.72), "bold",
			HORIZONTAL_ALIGNMENT_CENTER)
		return
	# the honours face: the number big and heavy, floating free, with its shadow on the face under it
	b = power_box()
	var sd: Array = (CardFinish.data().get("raised", {}).get("shadow", {}) as Dictionary).get("power", [])
	_t(v, str(v.power), Rect2(b.position.x - 0.5, b.position.y + 0.6, b.size.x + 1.0, 17.0), 23.0, Color8(255, 250, 238), "title",
		HORIZONTAL_ALIGNMENT_CENTER)
	v._texts[-1]["cast"] = sd
	_t(v, "POWER", Rect2(b.position.x + 2.4, b.end.y - 5.4, b.size.x - 4.8, 4.6), 4.4, Color(1, 1, 1, 0.8), "bold",
		HORIZONTAL_ALIGNMENT_CENTER)
	v._texts[-1]["cast"] = sd


## The window of a card without a posed figure: its 3D portrait, else its sprite, clipped to the window.
static func _window_art(v: DeckCardView, c: Dictionary, db: DataDB, wr: Rect2) -> void:
	var clip := Control.new()
	clip.clip_contents = true
	clip.position = wr.position
	clip.size = wr.size
	clip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(clip)
	if UnitPortrait.available() and UnitPortrait.key_for(c) != "":
		var pr := PortraitRect.new().setup(c, wr.size.y * 1.05 / 56.0, "still", -1, true)  # smooth: no pixel art on a card
		pr.size = pr.custom_minimum_size
		pr.position = Vector2((wr.size.x - pr.size.x) / 2.0, wr.size.y - pr.size.y * 0.97).round()
		clip.add_child(pr)
		v.portrait = pr
		return
	var st := DeckCards.stats(db, c)
	var path: String = st["sprite"]
	if not ResourceLoader.exists(path):
		return
	var tex: Texture2D = UIKit.tex(path)
	var fs := float(tex.get_height())
	var a2 := AtlasTexture.new()
	a2.atlas = tex
	a2.region = Rect2(fs * (4 if DeckCards.rar_i(str(c["r"])) >= 2 else 0), 0, fs, fs)
	var side := wr.size.y * 0.96
	var tr := _tex(clip, a2, Vector2((wr.size.x - side) / 2.0, wr.size.y - side), Vector2(side, side), false)
	var tn: Array = st["tint"]
	tr.modulate = Color(float(tn[0]), float(tn[1]), float(tn[2]))


## The finish pass's material for one card.
static func material(c: Dictionary, tier: String, mode: int) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = UIKit.tex_shader("res://shaders/card_face.gdshader")
	m.set_shader_parameter("mode", mode)
	m.set_shader_parameter("mask_tex", UIKit.tex(HON % ("mask_" + tier)))
	m.set_shader_parameter("seed", float(absi(hash(DeckCards.key(c))) % 1000) / 1000.0)
	var fxk := {3: "fx_cracked", 5: "fx_frost", 6: "fx_fire"}
	if fxk.has(mode):
		m.set_shader_parameter("fx_tex", UIKit.tex(HON % fxk[mode]))
	var sky := art_path(c, "_sky")
	m.set_shader_parameter("has_sky", sky != "" and art_path(c) != "")
	if sky != "":
		m.set_shader_parameter("sky_tex", UIKit.tex(sky))
	if mode == 6:
		var F: Dictionary = CardFinish.data().get("fire", {})
		for k in ["reach", "reach_var", "taper", "speed", "rim", "crackle", "shimmer", "band", "sparks"]:
			if F.has(k):
				m.set_shader_parameter("fire_" + k, float(F[k]))
		for k in ["hot", "mid", "cool"]:
			if F.has(k):
				var a: Array = F[k]
				m.set_shader_parameter("fire_" + k, Vector3(float(a[0]), float(a[1]), float(a[2])))
		m.set_shader_parameter("cycle", float(F.get("cycle", 4.0)))
	return m


## No battle shot yet: the troop's 3D portrait on a backdrop in its style's colours, with a floor.
static func _backdrop(v: DeckCardView, c: Dictionary, db: DataDB) -> void:
	var top := Color(0.16, 0.15, 0.2)
	var bot := Color(0.07, 0.06, 0.07)
	var wc: Array = []
	if c["src"] in ["faction", "commander"]:
		wc = db.deck_f[c["id"]]["colors"][1]
	elif c["src"] == "recruit":
		wc = db.deck_rec["styles"][DeckCards.style(db, c)]["colors"][1]
	if not wc.is_empty():
		top = Color8(int(wc[0]), int(wc[1]), int(wc[2])).darkened(0.2)
		bot = top.darkened(0.7)
	var g := Gradient.new()
	g.set_color(0, top)
	g.set_color(1, bot)
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.fill_from = Vector2(0.5, 0.0)
	gt.fill_to = Vector2(0.5, 1.0)
	gt.width = 8
	gt.height = 64
	_tex(v, gt, Vector2.ZERO, v.size, true)
	var fl := ColorRect.new()
	fl.color = Color(0, 0, 0, 0.28)
	fl.position = Vector2(0, v.size.y * 0.56)
	fl.size = Vector2(v.size.x, v.size.y * 0.44)
	fl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(fl)
	if UnitPortrait.available() and UnitPortrait.key_for(c) != "":
		var wh := v.size.y * 0.62
		var pr := PortraitRect.new().setup(c, wh / 56.0, "still", -1, true)
		pr.size = pr.custom_minimum_size
		pr.position = Vector2((v.size.x - pr.size.x) / 2.0, v.size.y * 0.64 - pr.size.y * 0.97).round()
		v.add_child(pr)
		v.portrait = pr
	else:
		var st := DeckCards.stats(db, c)
		var path: String = st["sprite"]
		if ResourceLoader.exists(path):
			var tex: Texture2D = UIKit.tex(path)
			var fs := float(tex.get_height())
			var a2 := AtlasTexture.new()
			a2.atlas = tex
			a2.region = Rect2(fs * (4 if DeckCards.rar_i(str(c["r"])) >= 2 else 0), 0, fs, fs)
			var art := v.size.x * 0.8
			var tr := _tex(v, a2, Vector2((v.size.x - art) / 2.0, v.size.y * 0.62 - art), Vector2(art, art), false)
			var tn: Array = st["tint"]
			tr.modulate = Color(float(tn[0]), float(tn[1]), float(tn[2]))


static func _tex(v: Control, t: Texture2D, pos: Vector2, sz: Vector2, smooth: bool) -> TextureRect:
	var r := TextureRect.new()
	r.texture = t
	r.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS if smooth else CanvasItem.TEXTURE_FILTER_LINEAR
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.position = pos
	r.size = sz
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(r)
	return r


## Queue one line of text, in mockup units (120x168), on the view's text overlay.
static func _t(v: DeckCardView, s: String, box: Rect2, fs: float, col: Color, kind := "body", align := HORIZONTAL_ALIGNMENT_LEFT,
		halo := false) -> void:
	v._texts.append({"t": s, "fs": fs / 2.0, "col": col, "r": Rect2(box.position / 2.0, box.size / 2.0), "al": align, "rot": 0.0,
		"font": UIKit.font(kind), "halo": halo})


static func _texts(v: DeckCardView, c: Dictionary, db: DataDB, D: Dictionary, tier: String, valour: bool, pan0: float) -> void:
	var st := DeckCards.stats(db, c)
	var sq := DeckCards.sim_squad(db, c)
	var U: Dictionary = db.deck_rec["units"].get(c["id"], {}) if c["src"] == "recruit" else {}
	var nm := DeckCards.title(db, c)
	nm = nm.get_slice(": ", nm.get_slice_count(": ") - 1)
	var nx := 20.5 if tier != "standard" else 6.5
	_t(v, nm, Rect2(nx, 3.4, 84.0 - nx, 13.6), 14.5, TXT, "title", HORIZONTAL_ALIGNMENT_LEFT, true)
	var sub := ""
	if not U.is_empty():
		sub = "%s · %s" % [ROM[clampi(int(U["age"]), 0, 10)], str(U.get("cls_name", ""))]
	else:
		sub = str(db.deck_rec["cat_names"].get(DeckCards.cat(db, c), ""))
	_t(v, sub + " · ×%d" % int(c["n"]), Rect2(nx + 0.4, 17.0, 84.0 - nx, 5.6), 5.0, Color8(236, 228, 212), "bold", HORIZONTAL_ALIGNMENT_LEFT, true)
	# the rules panel: the ability's name and its rule in full (two lines if it needs them)
	var y := pan0 + 1.6
	var an := str(U.get("ability_name", Tactics.label(db, c)))
	var ash := str(U.get("ability_short", ""))
	if ash == "":
		ash = str(st["desc"]).get_slice(". ", 0)
	_t(v, an, Rect2(7.5, y, 96.0, 7.6), 8.0, ACC, "title")
	_t(v, ash, Rect2(7.5, y + 7.8, 105.0, 11.4), 6.0, TXT, "body")
	v._texts[-1]["lines"] = 2
	if valour:
		var VO: Dictionary = D.get("valour", {})
		var oy := y + 19.0
		_t(v, str(VO.get("order_name", "")), Rect2(9.2, oy + 0.2, 66.0, 6.4), 6.4, Color8(255, 190, 120), "bold")
		_t(v, str(VO.get("order_text", "")), Rect2(9.2, oy + 6.4, 102.8, 5.8), 5.5, TXT, "body")
	# the four stats the game uses everywhere, as icon badges: the icon struck in a raised medallion, the number beside
	# it (Valour's boosted ones in gold)
	var sy := float((D.get("layout", {}) as Dictionary).get("stats_y", 148.2))
	var vals := [["sword", DeckCardView._num(float(st["dmg"])), valour, "Attack"], ["heart", DeckCardView._num(float(st["hp"])), valour, "Health"],
		["eye", str(int(st["rng"])), false, "Range"], ["charge", str(int(round(float(sq.get("speed", 62))))), false, "Speed"]]
	var cw := (120.0 - 15.0) / 4.0
	var u := v.size.x / 120.0
	for i in vals.size():
		var x0 := 7.5 + i * cw - 0.5
		var ic := _tex(v, UIKit.icon(str(vals[i][0])), Vector2(x0 + 1.6, sy + 1.6) * u, Vector2(6.0, 6.0) * u, true)
		ic.set_meta("raised", true)
		ic.modulate = STAT_COL[i]
		_t(v, str(vals[i][1]), Rect2(x0 + 11.4, sy + 0.3, cw - 12.0, 8.6), 9.0, ACC if vals[i][2] else TXT, "title")
	var fy := float((D.get("layout", {}) as Dictionary).get("foot_y", 158.8))
	var r := str(c["r"])
	_t(v, r.to_upper(), Rect2(7.5, fy, 34.0, 4.6), 4.0, db.rarity_color(r).lightened(0.15), "bold")
	if valour:
		_t(v, "+20% ATK · HP", Rect2(40.0, fy, 40.0, 4.6), 4.0, Color8(255, 200, 90), "bold", HORIZONTAL_ALIGNMENT_CENTER)
	var right := CardFinish.finish_name(c)
	if CardFinish.has_mark(c, "numbered"):
		right = ("%s · " % right if right != "" else "") + "%03d/150" % int(c.get("num", 1))
	_t(v, right.to_upper(), Rect2(72.0, fy, 40.5, 4.6), 4.0, Color8(210, 200, 185), "bold", HORIZONTAL_ALIGNMENT_RIGHT)


## Collector marks: small stamps down the right of the art.
static func _marks(v: DeckCardView, c: Dictionary, u: float) -> void:
	var MK := {"first_muster": ["FIRST MUSTER", Color(0.78, 0.16, 0.16)], "royal_seal": ["ROYAL SEAL", Color(0.55, 0.12, 0.5)],
		"numbered": ["NUMBERED", Color(0.2, 0.42, 0.75)], "champion": ["CHAMPION", Color(0.78, 0.6, 0.15)]}
	var pb := power_box()  # (under the tier tag, which hangs under the POWER number: tools/gen_honours.py)
	var y := pb.position.y + 29.5
	var x := pb.end.x - 6.5 - 30.0
	for m in c.get("marks", []):
		if not MK.has(m):
			continue
		var tag := ColorRect.new()
		tag.color = Color(MK[m][1], 0.85)
		tag.position = Vector2(x, y) * u
		tag.size = Vector2(30.0, 6.2) * u
		tag.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(tag)
		_t(v, str(MK[m][0]), Rect2(x, y, 30.0, 6.2), 4.2, Color(1, 0.96, 0.9), "bold", HORIZONTAL_ALIGNMENT_CENTER)
		y += 7.4
