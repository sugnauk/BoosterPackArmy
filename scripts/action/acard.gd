class_name ACard
extends Control
## One booster card: rarity frame, art window, title, rarity gem and finish overlay. Can show its back.

var card: Dictionary
var fid := ""
var k := 2.0
var face_up := true
var _nodes: Array = []


func setup(card_: Dictionary, faction: String, scale_: float = 2.0, up: bool = true) -> ACard:
	card = card_
	fid = faction
	k = scale_ * (1.2 if card.get("k", "") == "leader" else 1.0)
	face_up = up
	custom_minimum_size = Vector2(60, 84) * k
	size = custom_minimum_size
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	pivot_offset = size / 2.0
	_build()
	return self


func flip(up: bool) -> void:
	face_up = up
	_build()


func _rect(t: Texture2D, pos: Vector2, sz: Vector2) -> TextureRect:
	var r := TextureRect.new()
	r.texture = t
	r.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.position = pos
	r.size = sz
	r.custom_minimum_size = Vector2.ZERO
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(r)
	return r


func _build() -> void:
	UIKit.clear(self)
	if not face_up:
		_rect(UIKit.tex("res://assets/gen/cards/back.png"), Vector2.ZERO, size)
		return
	var db: DataDB = Data
	var rar: String = card.get("r", "common")
	_rect(UIKit.tex("res://assets/gen/cards/aframe_%s.png" % rar), Vector2.ZERO, size)
	var F: Dictionary = db.factions_a.get(fid, {})
	var win := ColorRect.new()
	var dk: Array = F.get("dark", [40, 30, 40])
	win.color = Color8(int(dk[0]), int(dk[1]), int(dk[2]))
	win.position = Vector2(5, 5) * k
	win.size = Vector2(50, 43) * k
	win.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(win)
	var kind: String = card.get("k", "unit")
	if kind == "unit" or kind == "faction":
		var cls: String = card.get("cls", "")
		if kind == "faction":
			cls = F["units"][0]["cls"]
		var path := "res://assets/gen/army/%s_%s.png" % [fid, cls]
		var tex: Texture2D = UIKit.tex(path)
		var fs := tex.get_height()
		var a := AtlasTexture.new()
		a.atlas = tex
		a.region = Rect2((fs * 4 if Data.arar_index(rar) >= 2 else 0) if kind == "unit" else fs * 4, 0, fs, fs)  # rare+ cards strike a pose
		var art := 40.0 * k
		_rect(a, Vector2(30 * k - art / 2.0, 6 * k), Vector2(art, art))
		if kind == "faction":
			var c: Array = F["color"]
			var band := ColorRect.new()
			band.color = Color8(int(c[0]), int(c[1]), int(c[2]), 200)
			band.position = Vector2(5, 42) * k
			band.size = Vector2(50, 6) * k
			add_child(band)
	else:
		var ic := {"trait": "star", "relic": "ability", "gear": "armor", "leader": "crown"}.get(kind, "star") as String
		var s := 26.0 * k
		_rect(UIKit.icon(ic), Vector2(30 * k - s / 2.0, 12 * k), Vector2(s, s))
	var ttl := ArmyGen.card_title(db, card)
	var title := UIKit.label(ttl, int((6.5 if ttl.length() <= 13 else 5.2) * k), Color(0.12, 0.1, 0.1) if rar != "secret" else UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	title.add_theme_constant_override("outline_size", 0)
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	title.position = Vector2(6, 50) * k
	title.size = Vector2(48, 14) * k
	title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(title)
	var sub := kind.capitalize()
	if kind == "unit":
		sub = db.units_a[card["cls"]]["name"]
	if kind == "faction":
		sub = str(F.get("rarity", "")).capitalize() + " faction"
	var sl := UIKit.label(sub, int(5 * k), Color(0.3, 0.25, 0.25) if rar != "secret" else UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	sl.add_theme_constant_override("outline_size", 0)
	sl.position = Vector2(6, 66) * k
	sl.size = Vector2(48, 10) * k
	add_child(sl)
	var gs := 9.0 * k * 0.8
	_rect(UIKit.tex("res://assets/gen/cards/agem_%s.png" % rar), Vector2(50 * k - gs / 2.0, 75 * k - gs / 2.0), Vector2(gs, gs))
	var fin: String = card.get("fin", "")
	if fin != "":
		var ov := ColorRect.new()
		ov.position = Vector2(2, 2) * k
		ov.size = Vector2(56, 80) * k
		ov.mouse_filter = Control.MOUSE_FILTER_IGNORE
		match fin:
			"holo", "prismatic", "celestial":
				ov.material = UIKit.finish_material("holo")
				if fin == "prismatic":
					ov.material.set_shader_parameter("strength", 0.5)
			"golden":
				ov.material = UIKit.finish_material("foil")
				ov.modulate = Color(1.2, 0.95, 0.4)
			"corrupted":
				ov.color = Color(0.35, 0.05, 0.4, 0.35)
			"ancient":
				ov.color = Color(0.55, 0.42, 0.2, 0.3)
		add_child(ov)
		var fl := UIKit.label(db.act["finishes"][fin]["name"].to_upper(), int(5 * k), Color(1, 0.95, 0.7), HORIZONTAL_ALIGNMENT_CENTER)
		fl.position = Vector2(4, 1) * k
		fl.size = Vector2(52, 8) * k
		add_child(fl)
