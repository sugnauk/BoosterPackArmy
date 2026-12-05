class_name PortraitRect
extends TextureRect
## A unit's portrait in the UI: its 3D model as pixel art (UnitPortrait, baked once and cached), or its sprite while
## the model has none (or in tests). Modes: "still" (at rest), "attack" (the Attack clip as a flip-book, a breath at
## rest between swings: the inspector and the booster reveal). punch() plays one swing (feedback when it's picked).

var card: Dictionary = {}
var shot: UnitPortrait.Shot = null
var mode := "still"
var px := 2.0
var fps := 16.0
var rest := 1.1        # seconds at rest between swings ("attack" mode)
var _t := 0.0
var _swing := -1.0     # >= 0 while a swing plays
var _is_model := false
var smooth := false    # the trading cards: the model's smooth HD still (UnitPortrait), no pixel shader


## px: screen pixels per portrait pixel (whole numbers stay crisp).
func setup(card_: Dictionary, px_ := 2.0, mode_ := "still", stage := -1, smooth_ := false) -> PortraitRect:
	card = card_
	px = px_
	mode = mode_
	smooth = smooth_
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS if smooth else CanvasItem.TEXTURE_FILTER_NEAREST
	expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(UnitPortrait.CELL, UnitPortrait.CELL) * px
	_t = randf() * rest
	_fallback()
	var key := UnitPortrait.key_for(card, stage)
	if key != "":
		shot = UnitPortrait.shot(key, smooth)
		if shot.done:
			_apply()
		else:
			shot.baked.connect(_apply, CONNECT_ONE_SHOT)
	set_process(false)
	return self


## The unit's sprite (its first frame, or the "ready" pose for Rare and up), shown until or unless the model is baked.
func _fallback() -> void:
	material = null
	_is_model = false
	var st := DeckCards.stats(Data, card)
	var path := str(st.get("sprite", ""))
	if not ResourceLoader.exists(path):
		texture = null
		return
	var tex: Texture2D = UIKit.tex(path)
	var fs := float(tex.get_height())
	var a := AtlasTexture.new()
	a.atlas = tex
	var fr := 4 if DeckCards.rar_i(str(card.get("r", "common"))) >= 2 and tex.get_width() >= fs * 5 else 0
	a.region = Rect2(fs * fr, 0, fs, fs)
	texture = a
	var tn: Array = st.get("tint", [1, 1, 1])
	self_modulate = Color(float(tn[0]), float(tn[1]), float(tn[2]))


func _apply() -> void:
	if shot == null or shot.failed or shot.still == null:
		return
	_is_model = true
	self_modulate = Color.WHITE
	texture = shot.still
	material = null if smooth else KingPixelView.pixel_material()
	set_process(mode == "attack" and not shot.attack.is_empty())


## One swing now (when the unit is picked, placed or revealed).
func punch() -> void:
	if not _is_model or shot.attack.is_empty():
		return
	_swing = 0.0
	set_process(true)


func _process(delta: float) -> void:
	if shot == null or shot.attack.is_empty() or not is_visible_in_tree():
		return
	if _swing >= 0.0:
		_swing += delta
		var f := int(_swing * fps)
		if f >= shot.attack.size():
			_swing = -1.0
			texture = shot.still
			set_process(mode == "attack")
			_t = 0.0
			return
		texture = shot.attack[f]
		return
	if mode != "attack":
		return
	_t += delta
	if _t >= rest:
		_swing = 0.0
