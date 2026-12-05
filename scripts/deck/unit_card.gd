class_name UnitCard
extends Control
## A company on the planning screen's army tray: its 3D model as a pixel portrait in a frame of its rarity's colour,
## the troop count, its category and style, its name, its Attack and Health per soldier and what it sells for.
## (The big trading card of a booster is DeckCardView; this is the compact, readable one for planning.)
## Hover lifts it, selecting rings it in gold; tap selects it, and pressing then moving starts a drag (DeckScreen takes
## the drag over from there: drag_started).

signal tapped
signal drag_started
signal hovered(on: bool)

const ART := "res://assets/gen/ui/deck/%s.png"
const SC := 2.0  # the frame art's scale (tools/gen_deck_ui.py SCALE)

var card: Dictionary
var sid := -1
var troops := 0
var sell := 0
var vet := 1.0
## The stack's power (DeckCards.stack_power), on the badge top right: the same number as its card's face.
var power := 0
var deployed := false
var leading := false
var picked := false
var u := 1.0  # size class: 1 = desktop tray, smaller on phones
var body: Control
var portrait: PortraitRect
var _over: Control
var _ring: Panel
var _lift := 0.0
var _hover := false
var _press := Vector2(-1, -1)
var _t := 0.0


static func frame_box(name: String, margin := 6.0, pad := 0.0) -> StyleBoxTexture:
	var s := StyleBoxTexture.new()
	s.texture = UIKit.tex(ART % name)
	s.texture_margin_left = margin * SC
	s.texture_margin_top = margin * SC
	s.texture_margin_right = margin * SC
	s.texture_margin_bottom = margin * SC
	s.set_content_margin_all(pad)
	return s


static func size_for(u_: float) -> Vector2:
	return Vector2(round(104.0 * u_), round(146.0 * u_))


## stack: a DeckRun stack ({sid, card, troops}).
func setup(stack: Dictionary, u_ := 1.0, sell_ := 0, deployed_ := false, leading_ := false) -> UnitCard:
	card = stack["card"]
	sid = int(stack["sid"])
	troops = int(stack["troops"])
	vet = float(stack.get("vet", 1.0))
	power = DeckCards.stack_power(Data, stack)
	sell = sell_
	deployed = deployed_
	leading = leading_
	u = u_
	custom_minimum_size = size_for(u)
	size = custom_minimum_size
	mouse_filter = Control.MOUSE_FILTER_STOP
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_build()
	return self


func set_picked(on: bool) -> void:
	picked = on
	if _ring:
		_ring.visible = on or _hover
		_ring.add_theme_stylebox_override("panel", frame_box("card_sel" if on else "card_hover"))


func _build() -> void:
	var sz := custom_minimum_size
	body = Control.new()
	body.size = sz
	body.pivot_offset = sz / 2.0
	body.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(body)
	var fr := Panel.new()
	fr.add_theme_stylebox_override("panel", frame_box("card_" + str(card["r"])))
	fr.size = sz
	fr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	body.add_child(fr)
	# the portrait's well: a backdrop in the army's (or style's) colour, then the model
	var pw := Rect2(Vector2(6, 6), Vector2(sz.x - 12, sz.y - 12 - 44.0 * u))
	var bg := ColorRect.new()
	bg.color = _back_col()
	bg.position = pw.position
	bg.size = pw.size
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	body.add_child(bg)
	var floor_ := ColorRect.new()
	floor_.color = Color(0, 0, 0, 0.22)
	floor_.position = pw.position + Vector2(0, pw.size.y * 0.62)
	floor_.size = Vector2(pw.size.x, pw.size.y * 0.38)
	floor_.mouse_filter = Control.MOUSE_FILTER_IGNORE
	body.add_child(floor_)
	var clip := Control.new()
	clip.clip_contents = true
	clip.position = pw.position
	clip.size = pw.size
	clip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	body.add_child(clip)
	var px := 1.0 if u < 1.15 else 2.0
	portrait = PortraitRect.new().setup(card, px)
	portrait.size = portrait.custom_minimum_size
	# feet near the well's floor, centred
	portrait.position = Vector2((pw.size.x - portrait.size.x) / 2.0, pw.size.y - portrait.size.y * 0.94)
	if UnitPortrait.key_for(card) == "" or not UnitPortrait.available():
		portrait.size = Vector2(pw.size.y, pw.size.y) * 0.86
		portrait.position = Vector2((pw.size.x - portrait.size.x) / 2.0, pw.size.y - portrait.size.y)
	clip.add_child(portrait)
	_over = Control.new()
	_over.size = sz
	_over.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_over.draw.connect(_draw_over)
	body.add_child(_over)
	_ring = Panel.new()
	_ring.size = sz + Vector2(6, 6)
	_ring.position = Vector2(-3, -3)
	_ring.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ring.visible = false
	body.add_child(_ring)
	set_picked(picked)
	tooltip_text = ""


func _back_col() -> Color:
	var db: DataDB = Data
	var wc: Array = []
	if str(card["src"]) in ["faction", "commander"]:
		wc = db.deck_f[card["id"]]["colors"][1]
	elif DeckCards.style(db, card) != "":
		wc = db.deck_rec["styles"][DeckCards.style(db, card)]["colors"][1]
	var c := Color(0.17, 0.15, 0.15)
	if not wc.is_empty():
		c = Color8(int(wc[0]), int(wc[1]), int(wc[2])).lerp(Color(0.13, 0.11, 0.11), 0.35)
	return c


func _draw_over() -> void:
	var db: DataDB = Data
	var f := UIKit.font("bold", "base")
	var ft := UIKit.font("title")
	var sz := custom_minimum_size
	var st := DeckCards.stats(db, card)
	var ink := UIKit.base("INK")
	var dark := Color(0.03, 0.025, 0.025)
	# troop count (top left, a gold badge)
	var tt := "x%d" % troops
	var fs := int(round(14.0 * u))
	var tw := f.get_string_size(tt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var br := Rect2(Vector2(4, 4), Vector2(tw + 10, fs + 6))
	draw_style_box_on(frame_box("badge", 3.0), br)
	_text(f, Vector2(br.position.x + 5, br.position.y + fs + 1), tt, fs, Color(0.16, 0.09, 0.04), false)
	# the power (top right, a badge in the rarity's colour), then the category and style emblem under it
	var ptx := str(power)
	var pfs := int(round(15.0 * u))
	var pw := maxf(ft.get_string_size(ptx, HORIZONTAL_ALIGNMENT_LEFT, -1, pfs).x + 10.0, 26.0 * u)
	var pr0 := Rect2(Vector2(sz.x - 4 - pw, 4), Vector2(pw, pfs + 6))
	var rc := db.rarity_color(str(card["r"]))
	_over.draw_rect(pr0.grow(1.0), Color(0.04, 0.04, 0.06))
	_over.draw_rect(pr0, rc.lerp(Color.WHITE, 0.3))
	_over.draw_rect(pr0.grow(-1.6 * u), Color(0.07, 0.07, 0.09))
	_text(ft, Vector2(pr0.position.x + (pw - ft.get_string_size(ptx, HORIZONTAL_ALIGNMENT_LEFT, -1, pfs).x) / 2.0, pr0.position.y + pfs + 1), ptx, pfs,
		Color(1, 0.98, 0.93), false)
	var cat := DeckCards.cat(db, card)
	var ip := "res://assets/gen/ui/cat_%s.png" % cat
	var y := pr0.end.y + 3.0
	if ResourceLoader.exists(ip):
		var ic: Texture2D = UIKit.tex(ip)
		var isz := Vector2(ic.get_width(), ic.get_height()) * (1.0 if u < 1.15 else 2.0)
		if isz.x > 22.0 * u:
			isz *= (22.0 * u) / isz.x
		_over.draw_texture_rect(ic, Rect2(Vector2(sz.x - 6 - isz.x, y), isz), false)
		y += isz.y + 2
	var stl := DeckCards.style(db, card)
	if stl != "" and ResourceLoader.exists(ART % ("style_" + stl)):
		var et: Texture2D = UIKit.tex(ART % ("style_" + stl))
		var es := Vector2(et.get_width(), et.get_height()) * (0.5 if u < 1.15 else 1.0)
		_over.draw_texture_rect(et, Rect2(Vector2(sz.x - 7 - es.x - (22.0 * u - es.x) / 2.0, y), es), false)
	# the deployed / leading tags on the portrait's floor
	var py := sz.y - 6 - 44.0 * u
	if leading:
		_tag(f, "LEADS", Vector2(6, py - 15.0 * u), UIKit.base("GOLD"))
	elif deployed:
		_tag(f, "ON FIELD", Vector2(6, py - 15.0 * u), Color(0.55, 0.9, 0.6))
	# the name plate
	var nr := Rect2(Vector2(5, py + 1), Vector2(sz.x - 10, 19.0 * u))
	draw_style_box_on(frame_box("plate", 3.0), nr)
	var name := DeckCards.title(db, card)
	name = name.get_slice(": ", name.get_slice_count(": ") - 1)
	var nfs := int(round(17.0 * u))
	while nfs > 10 and ft.get_string_size(name, HORIZONTAL_ALIGNMENT_LEFT, -1, nfs).x > nr.size.x - 6:
		nfs -= 1
	while name.length() > 3 and ft.get_string_size(name, HORIZONTAL_ALIGNMENT_LEFT, -1, nfs).x > nr.size.x - 6:
		name = name.substr(0, name.length() - 2) + "."
	var nw := ft.get_string_size(name, HORIZONTAL_ALIGNMENT_LEFT, -1, nfs).x
	_text(ft, Vector2(nr.position.x + (nr.size.x - nw) / 2.0, nr.position.y + nr.size.y / 2.0 + nfs * 0.36), name, nfs,
		db.rarity_color(str(card["r"])).lerp(ink, 0.55), true)
	# Attack, Health and the sell price
	var sy := nr.end.y + 2
	var sfs := int(round(13.0 * u))
	var isc := 1.0 if u < 1.15 else 1.0
	var x := 7.0
	for pr in [["sword", DeckCardView._num(float(st["dmg"])), Color(1, 0.72, 0.6)], ["heart", DeckCardView._num(float(st["hp"])), Color(0.6, 0.9, 1.0)]]:
		var ic2: Texture2D = UIKit.icon(str(pr[0]))
		var s2 := Vector2(ic2.get_width(), ic2.get_height()) * isc
		_over.draw_texture_rect(ic2, Rect2(Vector2(x, sy + 1), s2), false)
		x += s2.x + 2
		_text(f, Vector2(x, sy + sfs + 1), str(pr[1]), sfs, pr[2], true)
		x += f.get_string_size(str(pr[1]), HORIZONTAL_ALIGNMENT_LEFT, -1, sfs).x + 7
	if sell > 0:
		var stx := "$%d" % sell
		var sw := f.get_string_size(stx, HORIZONTAL_ALIGNMENT_LEFT, -1, sfs).x
		_text(f, Vector2(sz.x - 7 - sw, sy + sfs + 1), stx, sfs, UIKit.base("GOLD"), true)


func draw_style_box_on(sb: StyleBox, r: Rect2) -> void:
	_over.draw_style_box(sb, r)


func _tag(f: Font, t: String, p: Vector2, col: Color) -> void:
	var fs := int(round(10.0 * u))
	var w := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	_over.draw_rect(Rect2(p, Vector2(w + 8, fs + 4)), Color(0.03, 0.025, 0.025, 0.85))
	_over.draw_rect(Rect2(p, Vector2(2, fs + 4)), col)
	_text(f, p + Vector2(5, fs + 1), t, fs, col, false)


func _text(f: Font, p: Vector2, t: String, fs: int, col: Color, outline: bool) -> void:
	p = p.round()
	if outline:
		_over.draw_string_outline(f, p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, maxi(2, fs / 5), Color(0.03, 0.025, 0.025))
	_over.draw_string(f, p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)


## A quick squash-and-stretch (selected, placed, split).
func pop() -> void:
	if body == null:
		return
	var tw := body.create_tween()
	body.scale = Vector2(1.12, 0.9)
	tw.tween_property(body, "scale", Vector2.ONE, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	portrait.punch()


## The drag ended elsewhere (DeckScreen handled the release).
func end_press() -> void:
	_press = Vector2(-1, -1)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			_press = e.position
			accept_event()
		elif _press.x >= 0.0:
			_press = Vector2(-1, -1)
			tapped.emit()
			accept_event()
	elif e is InputEventMouseMotion and _press.x >= 0.0:
		if (e.position - _press).length() > 9.0:
			_press = Vector2(-1, -1)
			drag_started.emit()
			accept_event()


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_ENTER:
		_hover = true
		set_process(true)
		if _ring:
			_ring.visible = true
		hovered.emit(true)
	elif what == NOTIFICATION_MOUSE_EXIT:
		_hover = false
		set_process(true)
		set_picked(picked)
		hovered.emit(false)


func _process(delta: float) -> void:
	var want := -8.0 * u if (_hover or picked) else 0.0
	_lift = lerpf(_lift, want, minf(1.0, delta * 16.0))
	body.position.y = round(_lift)
	if absf(_lift - want) < 0.3 and not picked:
		body.position.y = want
		set_process(false)


func _ready() -> void:
	set_process(picked)
