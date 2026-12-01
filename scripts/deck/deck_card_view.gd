class_name DeckCardView
extends Control
## A deckbuilder card: rarity frame, the unit's sprite, name, troop count, stats and its effect in a sentence.

signal clicked

var card: Dictionary
var k := 2.0
var picked := false
var face_up := true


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


func set_face(up: bool) -> void:
	face_up = up
	_build()


func set_picked(on: bool) -> void:
	picked = on
	queue_redraw()


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		clicked.emit()
		accept_event()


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


func _lbl(text: String, fs: float, col: Color, pos: Vector2, sz: Vector2, align := HORIZONTAL_ALIGNMENT_CENTER) -> Label:
	var l := UIKit.label(text, maxi(6, int(fs * k)), col, align)
	l.add_theme_constant_override("outline_size", 0)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.position = pos * k
	l.size = sz * k
	l.clip_text = true
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	return l


func _build() -> void:
	UIKit.clear(self)
	if not face_up:
		_rect(UIKit.tex("res://assets/gen/cards/back.png"), Vector2.ZERO, size)
		return
	var db: DataDB = Data
	var r: String = card["r"]
	_rect(UIKit.tex("res://assets/gen/cards/aframe_%s.png" % r), Vector2.ZERO, size)
	var st := DeckCards.stats(db, card)
	var win := ColorRect.new()
	win.color = Color(0.16, 0.14, 0.2)
	if card["src"] != "monster":
		var c: Array = db.deck_f[card["id"]]["colors"][1]
		win.color = Color8(int(c[0]), int(c[1]), int(c[2]))
	win.position = Vector2(5, 5) * k
	win.size = Vector2(50, 43) * k
	win.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(win)
	var path: String = st["sprite"]
	if ResourceLoader.exists(path):
		var tex: Texture2D = UIKit.tex(path)
		var fs := float(tex.get_height())
		var a := AtlasTexture.new()
		a.atlas = tex
		a.region = Rect2(fs * (4 if DeckCards.rar_i(r) >= 2 else 0), 0, fs, fs)
		var art := 36.0 * k
		var tr := _rect(a, Vector2(30 * k - art / 2.0, 6.0 * k), Vector2(art, art))
		var tn: Array = st["tint"]
		tr.modulate = Color(float(tn[0]), float(tn[1]), float(tn[2]))
	var dark := Color(0.12, 0.1, 0.1) if r != "secret" else UIKit.INK
	_lbl(DeckCards.title(db, card), 4.4, dark, Vector2(5, 49.5), Vector2(50, 10))
	var line := "x%d  HP %d  DMG %d" % [int(card["n"]), int(st["hp"]), int(st["dmg"])]
	if int(st["rng"]) > 1:
		line += "  R%d" % int(st["rng"])
	_lbl(line, 3.8, Color(0.45, 0.2, 0.1) if r != "secret" else UIKit.GOLD, Vector2(4, 59), Vector2(52, 6))
	var desc: String = st["desc"]
	if card["src"] == "monster":
		desc = db.deck_m[card["id"]]["desc"]
	_lbl(desc, 3.1, Color(0.2, 0.18, 0.18) if r != "secret" else UIKit.DIM, Vector2(5, 65), Vector2(50, 14), HORIZONTAL_ALIGNMENT_LEFT)
	var gs := 7.0 * k
	_rect(UIKit.tex("res://assets/gen/cards/agem_%s.png" % r), Vector2(53 * k - gs / 2.0, 3 * k), Vector2(gs, gs))
	if str(card.get("fin", "")) != "" or r == "secret":
		var ov := ColorRect.new()
		ov.position = Vector2(2, 2) * k
		ov.size = Vector2(56, 80) * k
		ov.mouse_filter = Control.MOUSE_FILTER_IGNORE
		ov.material = UIKit.finish_material("holo")
		add_child(ov)
	queue_redraw()


func _draw() -> void:
	if picked:
		draw_rect(Rect2(Vector2(-4, -4), size + Vector2(8, 8)), UIKit.GOLD, false, 4.0)
