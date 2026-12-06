class_name DeckCardView
extends Control
## A deckbuilder trading card in one of four designs, copied from the user's reference sheets (design/cards/ref_*.png)
## and picked by the age the card was won in (DeckCards.design): Vintage, Royal, Neon or Crystal. Every design shows the
## same things: the card art (the unit's 3D model as a pixel portrait, UnitPortrait; else painted art from
## tools/gen_portraits.py or the unit sprite), the name, the same four stats
## (attack, health, range, speed: a segmented bar and the number) and the troop count. The frames are pixel art
## (tools/gen_card_frames.py) and data/deck/card_layout.json says where everything sits on each design. "Live" cards
## (Legendary and better, or the rare live drop) play a moving picture with a sweeping shine; the card text is the tooltip.
## Cards with honours (a finish or Valour, CardFinish) wear the art-first face instead (CardFace).

signal clicked

## The run's current age, for cards without an "age" stamp (DeckScreen keeps it up to date).
static var run_age := 1
## Shows every card in this design ("" = by age), for previews.
static var force_design := ""
static var _layout: Dictionary = {}

const LIVE_FPS := 8.0
const LIVE_FRAMES := 12
const STAT_NAMES := {"atk": "ATK", "hp": "HP", "rng": "RNG", "spd": "SPD"}

var card: Dictionary
var k := 2.0
var picked := false
var face_up := true
var design := "neon"
var pips := {}            # stat -> 0..5 filled segments, drawn by _draw_bars
var _texts: Array = []    # queued card text, drawn by _draw_texts
var _live_art: AtlasTexture = null
var _live_t := 0.0
var _shine: ShaderMaterial = null
var _art: TextureRect = null
var _art_pos := Vector2.ZERO
## The 3D unit's portrait in the art window (null when the card shows its sprite or painted art).
var portrait: PortraitRect = null
## The lenticular print (set_lenticular): on for the one card in focus (the inspector's zoom, the pack's spotlight) and,
## with hover_lenti, while the pointer is over the card. Off on the Low preset.
var hover_lenti := false
## The power on the badge (DeckCards.power), for this card or, after set_stack, for a stack's troops and Seasoned ranks.
var power := 0
var pw_troops := -1
var pw_vet := -1.0
var lenti := false
var _lfocus := false
var _lmat: ShaderMaterial = null
var _lart: TextureRect = null      # the honours art (its shader slides the layers and draws the ridges)
var _lcut: TextureRect = null      # the hero's breakout, moved with the near layer
var _lspot: TextureRect = null     # Standard: the spotlight (far) and the figure (near), moved as layers
var _lfig: TextureRect = null
var _lhome := {}
var _ltilt := Vector2.ZERO         # the view now, eased toward its target
var _lpt := Vector2.ZERO           # the pointer's tilt (-0.5..0.5)
var _lpt_age := 99.0               # seconds since the pointer last moved
var _lt := 0.0
var _lgrav := Vector2.ZERO         # the phone's resting tilt (the gyroscope's slow average)
const LENTI_SHADER := "res://shaders/card_lenti.gdshader"


func setup(card_: Dictionary, scale_: float = 2.0, up: bool = true) -> DeckCardView:
	card = card_
	k = scale_
	face_up = up
	custom_minimum_size = Vector2(60, 84) * k
	size = custom_minimum_size
	pivot_offset = size / 2.0
	mouse_filter = Control.MOUSE_FILTER_STOP
	_build()
	return self


## Show a stack's power (its troops and Seasoned ranks) rather than the bare card's. Call before setup.
func set_stack(s: Dictionary) -> DeckCardView:
	pw_troops = int(s.get("troops", -1))
	pw_vet = float(s.get("vet", 1.0))
	return self


func set_face(up: bool) -> void:
	face_up = up
	_build()


func set_picked(on: bool) -> void:
	picked = on
	queue_redraw()


static func layout() -> Dictionary:
	if _layout.is_empty():
		var f := FileAccess.open("res://data/deck/card_layout.json", FileAccess.READ)
		if f:
			_layout = JSON.parse_string(f.get_as_text())
	return _layout


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		clicked.emit()
		accept_event()
	elif e is InputEventMouseMotion:
		_tilt(((e as InputEventMouseMotion).position / size) - Vector2(0.5, 0.5))
	elif e is InputEventScreenDrag:
		_tilt(((e as InputEventScreenDrag).position / size) - Vector2(0.5, 0.5))


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		_tilt(Vector2.ZERO)
		if hover_lenti:
			_lenti_set(_lfocus)
	elif what == NOTIFICATION_MOUSE_ENTER and hover_lenti:
		_lenti_set(true)


## Whether the flat card's lenticular print can run: a real renderer and the Medium preset or better.
static func lenti_ok() -> bool:
	if Engine.has_meta("headless_test") or DisplayServer.get_name() == "headless":
		return false
	return Gfx.level() > Gfx.LOW


## The lenticular print on this card: the art in two or three depth layers sliding with the tilt (the pointer over the
## card or anywhere on screen while it is in focus, a drag on a phone, else the gyroscope, else a slow sway) and, on
## cards with honours, fine ridges that flip the picture between two views (shaders/card_lenti.gdshader). Standard cards
## only slide their spotlight and figure. Only the card in focus runs it; grids keep the plain card.
func set_lenticular(on: bool) -> void:
	_lfocus = on
	_lenti_set(on)


## The pointer is over the card (for parents that track the hover themselves): the print runs while it is.
func hover_lenticular(on: bool) -> void:
	_lenti_set(on or _lfocus)


func _lenti_set(on: bool) -> void:
	on = on and face_up and lenti_ok()
	if on == lenti:
		return
	lenti = on
	if not on:
		_lenti_apply(Vector2.ZERO)
		if _lart:
			_lart.material = null
		_lmat = null
		set_process(_live_art != null)
		return
	_lart = null
	_lcut = null
	_lspot = null
	_lfig = null
	_lhome = {}
	for ch in get_children():
		if ch is TextureRect and ch.has_meta("lenti"):
			_lart = ch
		elif ch is TextureRect and str(ch.get_meta("std_layer", "")) == "spot":
			_lspot = ch
		elif ch is TextureRect and str(ch.get_meta("std_layer", "")) == "fig":
			_lfig = ch
		elif ch is Control:
			for g in ch.get_children():
				if g is TextureRect and g.has_meta("lenti_cut"):
					_lcut = g
	for r in [_lcut, _lspot, _lfig]:
		if r:
			_lhome[r] = [r.position, r.size]
	if _lspot:
		# a touch bigger, so its edges stay under the plate as it slides
		_lspot.size = _lhome[_lspot][1] * 1.06
		_lspot.position = _lhome[_lspot][0] - _lhome[_lspot][1] * 0.03
	if _lart:
		_lmat = ShaderMaterial.new()
		_lmat.shader = load(LENTI_SHADER)
		var zp := str(_lart.get_meta("lenti"))
		if zp != "" and ResourceLoader.exists(zp):
			_lmat.set_shader_parameter("depth", UIKit.tex(zp))
			_lmat.set_shader_parameter("has_depth", true)
		_lmat.set_shader_parameter("lenti", 1.0)
		_lart.material = _lmat
	_lpt_age = 99.0
	set_process(true)


func _lenti_apply(t: Vector2) -> void:
	_ltilt = t
	if _lmat:
		_lmat.set_shader_parameter("tilt", t)
	if _lcut and _lhome.has(_lcut):
		_lcut.position = _lhome[_lcut][0] - t * 0.022 * 0.65 * size
	if _lfig and _lhome.has(_lfig):
		_lfig.position = _lhome[_lfig][0] - t * 2.4 * k
	if _lspot and _lhome.has(_lspot):
		if t == Vector2.ZERO and not lenti:
			_lspot.position = _lhome[_lspot][0]
			_lspot.size = _lhome[_lspot][1]
		else:
			_lspot.position = _lhome[_lspot][0] - _lhome[_lspot][1] * 0.03 + t * 1.2 * k


func _lenti_step(delta: float) -> void:
	_lt += delta
	_lpt_age += delta
	# the pointer, over the card or (while the card is in focus) anywhere near it
	var lp := get_local_mouse_position() / size - Vector2(0.5, 0.5)
	var lp2 := Vector2(clampf(lp.x * 0.6, -0.5, 0.5), clampf(lp.y * 0.6, -0.5, 0.5)) if not Rect2(Vector2.ZERO, size).has_point(get_local_mouse_position()) \
		else Vector2(clampf(lp.x, -0.5, 0.5), clampf(lp.y, -0.5, 0.5))
	if lp2.distance_to(_lpt) > 0.004:
		if _lt > 0.1:
			_lpt_age = 0.0
		_lpt = lp2
	var want := _lpt
	if _lpt_age > 1.5:
		# no pointer: the phone's tilt (gravity against its slow average), else a slow sway
		var g := Input.get_gravity()
		if g.length() > 1.0:
			var g2 := Vector2(g.x, g.y) / 9.8
			_lgrav = _lgrav.lerp(g2, minf(1.0, delta * 0.4)) if _lgrav != Vector2.ZERO else g2
			want = ((g2 - _lgrav) * 1.6).clamp(Vector2(-0.5, -0.5), Vector2(0.5, 0.5))
		else:
			want = Vector2(sin(_lt * 1.1) * 0.32, sin(_lt * 0.7 + 1.0) * 0.14)
	_lenti_apply(_ltilt.lerp(want, minf(1.0, delta * 8.0)))


## Live cards: the shine follows the pointer and the art shifts against the frame (a little parallax).
func _tilt(t: Vector2) -> void:
	if _shine:
		_shine.set_shader_parameter("tilt", t)
	if _art and _live_art:
		_art.position = _art_pos - t * 2.0 * k


func _rect(t: Texture2D, pos: Vector2, sz: Vector2) -> TextureRect:
	var r := TextureRect.new()
	r.texture = t
	r.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.position = pos
	r.size = sz
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(r)
	return r


## Card text is queued here and drawn by one overlay above everything else (exact boxes, shrink-to-fit, rotation),
## rather than by Labels, whose theme minimum sizes push small text out of place.
func _lbl(text: String, fs: float, col: Color, pos: Vector2, sz: Vector2, align := HORIZONTAL_ALIGNMENT_CENTER, rot := 0.0) -> void:
	_texts.append({"t": text, "fs": fs, "col": col, "r": Rect2(pos, sz), "al": align, "rot": rot})


func _font() -> Font:
	var f := get_theme_font("font", "Label")
	return f if f else ThemeDB.fallback_font


## Draw the queued card text on the overlay: each line shrinks to fit its box (down to 5 px), then is trimmed.
func _draw_texts(cv: Control) -> void:
	for e in _texts:
		_draw_one(cv, e)


func _draw_one(cv: Control, e: Dictionary) -> void:
	if true:
		var f: Font = e.get("font", _font())
		var r: Rect2 = e["r"]
		var box := Rect2(r.position * k, r.size * k)
		var fs := maxi(5, int(float(e["fs"]) * k))
		var t: String = e["t"]
		if int(e.get("lines", 1)) == 2 and f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > box.size.x:
			# two lines: break at the space that best balances them, each half the box
			var words := t.split(" ")
			var best := 1
			var bw := INF
			for j in range(1, words.size()):
				var a := f.get_string_size(" ".join(words.slice(0, j)), HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
				var b := f.get_string_size(" ".join(words.slice(j)), HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
				if maxf(a, b) < bw:
					bw = maxf(a, b)
					best = j
			if words.size() > 1:
				var hh := r.size.y / 2.0
				var e1 := e.duplicate()
				e1["t"] = " ".join(words.slice(0, best))
				e1["r"] = Rect2(r.position, Vector2(r.size.x, hh))
				e1["lines"] = 1
				var e2 := e1.duplicate()
				e2["t"] = " ".join(words.slice(best))
				e2["r"] = Rect2(r.position + Vector2(0, hh), Vector2(r.size.x, hh))
				_draw_one(cv, e1)
				_draw_one(cv, e2)
				return
		while fs > 5 and f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > box.size.x:
			fs -= 1
		while t.length() > 1 and f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > box.size.x:
			t = t.substr(0, t.length() - 2) + "."
		var w := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var x := box.position.x if int(e["al"]) == HORIZONTAL_ALIGNMENT_LEFT else box.position.x + (box.size.x - w) / 2.0
		var base := box.position.y + box.size.y / 2.0 + (f.get_ascent(fs) - f.get_descent(fs)) / 2.0
		var rot := deg_to_rad(float(e["rot"]))
		if rot != 0.0:
			cv.draw_set_transform(box.get_center(), rot)
			x -= box.get_center().x
			base -= box.get_center().y
		var col: Color = e["col"]
		var sh := Color(0, 0, 0, 0.55) if col.get_luminance() > 0.5 else Color(1, 1, 1, 0.0)
		var cast: Array = e.get("cast", [])
		if cast.size() == 4:
			# a floating piece's shadow on the face (finishes.json raised.shadow: offset x, y, blur, strength in card units;
			# this canvas is in half card units): soft copies offset down and right
			var co := Vector2(float(cast[0]), float(cast[1])) * 0.5
			var bl := float(cast[2]) * 0.5
			for o in [Vector2.ZERO, Vector2(-bl, 0), Vector2(bl, 0), Vector2(0, -bl), Vector2(0, bl)]:
				cv.draw_string(f, Vector2(x, base) + co + o, t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0, 0, 0, float(cast[3]) * 0.34))
		if bool(e.get("halo", false)):
			# text straight on the art (the honours face): a soft dark halo all round instead of a panel
			for o in [Vector2(-1, 0), Vector2(1, 0), Vector2(0, -1), Vector2(0, 1), Vector2(-1, -1), Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1)]:
				cv.draw_string(f, Vector2(roundf(x), roundf(base)) + o, t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0, 0, 0, 0.42))
		if bool(e.get("emboss", false)):
			# struck into the plate (the Standard face's name): a light edge above, a dark one below
			cv.draw_string(f, Vector2(roundf(x), roundf(base)) - Vector2(0, 1), t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(1, 1, 1, 0.35))
			sh = Color(0, 0, 0, 0.75)
		cv.draw_string(f, Vector2(roundf(x) + 1, roundf(base) + 1), t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, sh)
		cv.draw_string(f, Vector2(roundf(x), roundf(base)), t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)
		cv.draw_set_transform(Vector2.ZERO, 0.0)


static func _r(a: Array) -> Rect2:
	return Rect2(float(a[0]), float(a[1]), float(a[2]), float(a[3]))


## The card art (tools/gen_portraits.py), or "" when it has none yet. live: the 12-frame strip of a live card.
static func art_path(db: DataDB, c: Dictionary, live := false) -> String:
	var g := str(DeckCards.stats(db, c)["group"]).to_lower()
	var key := ""
	for ch in g:
		key += ch if (ch >= "a" and ch <= "z") or (ch >= "0" and ch <= "9") else "_"
	var p := "res://assets/gen/cardart/%s%s.png" % [key, "_live" if live else ""]
	return p if ResourceLoader.exists(p) else ""


## How full each stat bar is (0..5 segments): attack and health on a log scale, range and speed on a line.
static func stat_pips(st: Dictionary, sq: Dictionary) -> Dictionary:
	var atk := float(st["dmg"]) / maxf(0.3, float(st["iv"]))
	var lg := func(v: float, lo: float, hi: float) -> float:
		return clampf(1.0 + log(maxf(v, lo) / lo) / log(hi / lo) * 4.0, 1.0, 5.0)
	return {"atk": lg.call(atk, 2.0, 40.0), "hp": lg.call(float(st["hp"]) + float(st.get("shield", 0.0)), 12.0, 300.0),
		"rng": clampf(float(st["rng"]), 1.0, 5.0), "spd": clampf(1.0 + (float(sq.get("speed", 62)) - 40.0) / 72.0 * 4.0, 1.0, 5.0)}


static func _animate() -> bool:
	return UIKit.lights_on()


func _build() -> void:
	UIKit.clear(self)
	pips = {}
	_texts = []
	tooltip_text = ""
	_live_art = null
	_shine = null
	_art = null
	lenti = false
	_lmat = null
	_lart = null
	_lcut = null
	_lspot = null
	_lfig = null
	design = force_design if force_design != "" else DeckCards.design(card, run_age)
	power = DeckCards.power(Data, card, pw_troops, pw_vet)
	set_process(false)
	if not face_up:
		# the back: HD low-poly art (tools/gen_card_backs.py), drawn smooth
		_rect(UIKit.tex("res://assets/gen/cards2/%s_back.png" % design), Vector2.ZERO, size).texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		queue_redraw()
		return
	# a card with honours (CardFinish) wears the art-first face instead
	if CardFinish.honoured(card):
		CardFace.build(self)
		queue_redraw()
		return
	# every other card wears the Field plate face in its rarity colour (a Standard recruit with its posed figure, the
	# rest with their portrait in the window)
	if true:
		CardFace.build_standard(self)
		queue_redraw()
		return
	var L: Dictionary = layout().get(design, {})
	var db: DataDB = Data
	var r: String = card["r"]
	var ri := DeckCards.rar_i(r)
	var st := DeckCards.stats(db, card)
	var sq := DeckCards.sim_squad(db, card)
	var live := DeckCards.is_live(card)
	# the art window: a backdrop in the army's colour, then the art (or the sprite while a card has no art yet)
	var win := _r(L.get("win", [4, 4, 52, 45]))
	var bg := ColorRect.new()
	bg.color = Color(0.12, 0.1, 0.1)
	var wc: Array = []
	if card["src"] in ["faction", "commander"]:
		wc = db.deck_f[card["id"]]["colors"][1]
	elif card["src"] == "recruit":
		wc = db.deck_rec["styles"][DeckCards.style(db, card)]["colors"][1]
	if not wc.is_empty():
		bg.color = Color8(int(wc[0]), int(wc[1]), int(wc[2])).darkened(0.35)
	bg.position = (win.position - Vector2(1, 1)) * k
	bg.size = (win.size + Vector2(2, 6)) * k
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	var lp := art_path(db, card, true) if live else ""
	var ap := art_path(db, card)
	portrait = null
	if UnitPortrait.available() and UnitPortrait.key_for(card) != "":
		# the unit's 3D model as pixel art (UnitPortrait), standing on the window's floor; whole-pixel scale when it fits
		var clip := Control.new()
		clip.clip_contents = true
		clip.position = win.position * k
		clip.size = win.size * k
		clip.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(clip)
		var floor_ := ColorRect.new()
		floor_.color = Color(0, 0, 0, 0.25)
		floor_.position = Vector2(0, clip.size.y * 0.66)
		floor_.size = Vector2(clip.size.x, clip.size.y * 0.34 + 2.0)
		floor_.mouse_filter = Control.MOUSE_FILTER_IGNORE
		clip.add_child(floor_)
		var wh := clip.size.y
		var ppx := floorf(wh / 56.0) if wh >= 64.0 else wh / 56.0
		portrait = PortraitRect.new().setup(card, ppx, "still")
		portrait.size = portrait.custom_minimum_size
		portrait.position = Vector2((clip.size.x - portrait.size.x) / 2.0, clip.size.y - portrait.size.y * 0.97).round()
		clip.add_child(portrait)
	elif lp != "" or ap != "":
		var t: Texture2D = UIKit.tex(lp if lp != "" else ap)
		var fw := float(t.get_width()) / (LIVE_FRAMES if lp != "" else 1)
		var fh := float(t.get_height())
		var a := AtlasTexture.new()
		a.atlas = t
		# cover the window: crop the art to the window's shape
		var want := win.size.x / win.size.y
		var cw := minf(fw, fh * want)
		var ch := cw / want
		a.region = Rect2((fw - cw) / 2.0, 0, cw, ch)
		_art_pos = win.position * k
		_art = _rect(a, _art_pos, win.size * k)
		if lp != "":
			_live_art = a
	else:
		var path: String = st["sprite"]
		if ResourceLoader.exists(path):
			var tex: Texture2D = UIKit.tex(path)
			var fs := float(tex.get_height())
			var a2 := AtlasTexture.new()
			a2.atlas = tex
			a2.region = Rect2(fs * (4 if ri >= 2 else 0), 0, fs, fs)
			var art := minf(win.size.x, win.size.y) * 0.85 * k
			var tr := _rect(a2, Vector2((win.position.x + win.size.x / 2.0) * k - art / 2.0, (win.position.y + 1.0) * k), Vector2(art, art))
			var tn: Array = st["tint"]
			tr.modulate = Color(float(tn[0]), float(tn[1]), float(tn[2]))
	_rect(UIKit.tex("res://assets/gen/cards2/%s_%s.png" % [design, r]), Vector2.ZERO, size)
	var bars := Control.new()
	bars.size = size
	bars.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bars.draw.connect(_draw_bars.bind(bars))
	add_child(bars)
	var bc: Array = (L.get("bar_col", []) as Array)[ri] if L.has("bar_col") else [220, 220, 230]
	var rcol := Color8(int(bc[0]), int(bc[1]), int(bc[2]))
	var light := Color(0.96, 0.95, 0.9)
	var ink := Color(0.16, 0.1, 0.08)
	var on_paper := design == "vintage"
	# the name
	var N: Dictionary = L.get("name", {})
	if not N.is_empty():
		var nc: Array = N.get("col", [1, 1, 1])
		var al := HORIZONTAL_ALIGNMENT_LEFT if str(N.get("align", "center")) == "left" else HORIZONTAL_ALIGNMENT_CENTER
		var nr := _r(N["r"])
		var ntext := DeckCards.title(db, card).get_slice(": ", DeckCards.title(db, card).get_slice_count(": ") - 1).to_upper()
		_lbl(ntext, float(N["fs"]), Color(float(nc[0]), float(nc[1]), float(nc[2])), nr.position, nr.size, al, float(N.get("rot", 0)))
	# the same four stats on every design: bars (drawn in _draw), numbers, and on Vintage the column labels
	pips = stat_pips(st, sq)
	var nums := {"atk": _num(float(st["dmg"])), "hp": _num(float(st["hp"])), "rng": str(int(st["rng"])),
		"spd": str(int(round(float(sq.get("speed", 62)))))}
	for e in L.get("stats", []):
		var kk := str(e["k"])
		var nr2 := _r(e["num"])
		_lbl(nums[kk], 3.8, ink if on_paper else light, nr2.position, nr2.size)
		if e.has("label"):
			var lr := _r(e["label"])
			_lbl(STAT_NAMES[kk], 2.6, light, lr.position, lr.size, HORIZONTAL_ALIGNMENT_LEFT)
	# the troop count
	var T: Variant = L.get("troops")
	if T is Dictionary:
		var tr2 := _r(T["r"])
		_lbl("x%d" % int(card["n"]), float(T["fs"]), rcol.lightened(0.25) if not on_paper else Color(1, 0.9, 0.6), tr2.position, tr2.size)
	# how it fights (scripts/deck/tactics.gd), where the design has room
	var TA: Variant = L.get("tactic")
	if TA is Dictionary:
		var ta := _r(TA["r"])
		_lbl(Tactics.label(db, card).to_upper(), float(TA["fs"]), Color(0.7, 0.72, 0.8), ta.position, ta.size)
	var desc: String = st["desc"]
	if card["src"] == "monster":
		desc = db.deck_m[card["id"]]["desc"]
	tooltip_text = "%s\n%s\n%s" % [DeckCards.title(db, card), Tactics.label(db, card), desc]
	# the category icon in its badge
	var ct := DeckCards.cat(db, card)
	var ip := "res://assets/gen/ui/cat_%s.png" % ct
	var C: Array = L.get("cat", [])
	if ResourceLoader.exists(ip) and C.size() == 3:
		var is_ := float(C[2]) * k
		_rect(UIKit.tex(ip), Vector2(float(C[0]), float(C[1])) * k + Vector2(0, 0), Vector2(is_, is_))
	# the recruit's style, as a small tag on the art
	var stl := DeckCards.style(db, card)
	if stl != "":
		var sc: Array = db.deck_rec["styles"][stl]["colors"][0]
		var tag := ColorRect.new()
		tag.color = Color8(int(sc[0]), int(sc[1]), int(sc[2]), 215)
		var ty := win.position.y + (4.0 if design == "neon" else 1.2)
		tag.position = Vector2(win.position.x + 1.2, ty) * k
		tag.size = Vector2(20, 3.6) * k
		tag.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(tag)
		_lbl(str(db.deck_rec["styles"][stl]["name"]).to_upper(), 2.6, Color(1, 0.97, 0.9), Vector2(win.position.x + 1.2, ty), Vector2(20, 3.6))
	# finishes: the old holo sheen; live cards: the moving shine, a LIVE tag and the moving picture
	if str(card.get("fin", "")) != "":
		var ov := ColorRect.new()
		ov.position = Vector2(2, 2) * k
		ov.size = Vector2(56, 80) * k
		ov.mouse_filter = Control.MOUSE_FILTER_IGNORE
		ov.material = UIKit.finish_material("holo")
		add_child(ov)
	if live:
		var sh := ColorRect.new()
		sh.position = Vector2.ZERO
		sh.size = size
		sh.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_shine = ShaderMaterial.new()
		_shine.shader = preload("res://shaders/card_live.gdshader")
		_shine.set_shader_parameter("tint", rcol.lightened(0.4))
		_shine.set_shader_parameter("strength", 0.45 if ri >= 4 else 0.35)
		sh.material = _shine
		add_child(sh)
		var lp2 := Vector2(win.position.x + 1.2, win.position.y + (8.8 if design == "neon" else 6.0) - (4.4 if stl == "" else 0.0))
		var lt := ColorRect.new()
		lt.color = Color(0.85, 0.1, 0.2)
		lt.position = lp2 * k
		lt.size = Vector2(9.5, 3.6) * k
		lt.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(lt)
		_lbl("LIVE", 2.8, Color(1, 1, 1), lp2, Vector2(9.5, 3.6))
		set_process(_live_art != null and _animate())
	var tx := Control.new()
	tx.size = size
	tx.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tx.draw.connect(_draw_texts.bind(tx))
	add_child(tx)
	queue_redraw()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	if lenti:
		_lenti_step(delta)
	if _live_art == null:
		return
	_live_t += delta
	var f := int(_live_t * LIVE_FPS) % LIVE_FRAMES
	var fw := float(_live_art.atlas.get_width()) / LIVE_FRAMES
	var reg := _live_art.region
	var x0 := fmod(reg.position.x, fw)
	if int(reg.position.x / fw) != f:
		_live_art.region = Rect2(f * fw + x0, reg.position.y, reg.size.x, reg.size.y)


static func _num(v: float) -> String:
	return str(int(round(v))) if absf(v - round(v)) < 0.05 or v >= 20.0 else "%.1f" % v


func _draw() -> void:
	if picked:
		draw_rect(Rect2(Vector2(-4, -4), size + Vector2(8, 8)), UIKit.base("GOLD"), false, 4.0)


## The stat bars, filled in the rarity colour (on a child drawn above the frame).
func _draw_bars(cv: Control) -> void:
	if not pips.is_empty():
		var L: Dictionary = layout().get(design, {})
		var bc: Array = (L.get("bar_col", []) as Array)[DeckCards.rar_i(str(card["r"]))] if L.has("bar_col") else [220, 220, 230]
		var col := Color8(int(bc[0]), int(bc[1]), int(bc[2]))
		for e in L.get("stats", []):
			var b: Array = e["bar"]
			var x0 := float(b[0])
			var y := float(b[1])
			var x1 := float(b[2])
			var h := float(b[3])
			var segs := int(b[4])
			var sl := float(b[5])
			var sw := (x1 - x0) / segs
			var fill := float(pips.get(str(e["k"]), 0.0)) / 5.0 * segs
			for s_ in segs:
				var f := clampf(fill - s_, 0.0, 1.0)
				if f <= 0.0:
					continue
				var a := x0 + s_ * sw
				var w := (sw - 0.25) * f
				var pts := PackedVector2Array([Vector2(a + sl, y), Vector2(a + sl + w - sl * 0.0, y), Vector2(a + w - sl * 0.0, y + h), Vector2(a, y + h)])
				if f >= 1.0:
					pts = PackedVector2Array([Vector2(a + sl, y), Vector2(a + sw - 0.25, y), Vector2(a + sw - 0.25 - sl, y + h), Vector2(a, y + h)])
				for j in pts.size():
					pts[j] = (pts[j] * k).floor()
				cv.draw_colored_polygon(pts, col.darkened(0.25 * (segs - 1 - s_) / maxf(1.0, segs - 1)))
				cv.draw_line(pts[0], pts[1], col.lightened(0.5), maxf(1.0, floorf(k * 0.5)))
