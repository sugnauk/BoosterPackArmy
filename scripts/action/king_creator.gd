class_name KingCreator
extends Control
## The King creator: looks (a live paper-doll preview of the in-battle sprite), name and heraldry, origin and class, and
## voice. Shown on first launch and from the King tab. Edits Game.p["bpa"]["king"] in place; emits `done` when closed.

signal done

var db: DataDB
var b: Dictionary
var k: Dictionary
var tab := "looks"
var preview: TextureRect
var arms_rect: TextureRect
var name_lbl: Label
var body_box: VBoxContainer
var tabs_box: HBoxContainer
var frame := 0
var frame_t := 0.0
var first := false
const TABS := [["looks", "Body"], ["hair", "Face & Hair"], ["gear", "Gear"], ["colours", "Colours"], ["heraldry", "Heraldry"],
	["origin", "Origin & Class"], ["voice", "Voice"]]
const ANIM := [0, 1, 0, 1, 2, 3, 2, 3, 4, 5, 0, 8]


func _ready() -> void:
	db = Data
	b = Game.p["bpa"]
	k = KingLook.ensure(db, b)
	first = not bool(k.get("created", false))
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var bg := ColorRect.new()
	bg.color = Color(0.05, 0.04, 0.07)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	add_child(UIKit.backdrop())
	var root := HBoxContainer.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.offset_left = 14
	root.offset_right = -14
	root.offset_top = 12
	root.offset_bottom = -12
	root.add_theme_constant_override("separation", 14)
	add_child(root)
	# left: the king
	var left := UIKit.framed("main", 14)
	left.custom_minimum_size = Vector2(minf(380.0, get_viewport_rect().size.x * 0.36), 0)
	root.add_child(left)
	var lv := VBoxContainer.new()
	lv.alignment = BoxContainer.ALIGNMENT_CENTER
	lv.add_theme_constant_override("separation", 8)
	left.add_child(lv)
	lv.add_child(UIKit.heading("YOUR KING" if not first else "CROWN YOUR KING", 22))
	var stage := HBoxContainer.new()
	stage.alignment = BoxContainer.ALIGNMENT_CENTER
	stage.add_theme_constant_override("separation", 10)
	lv.add_child(stage)
	arms_rect = TextureRect.new()
	arms_rect.custom_minimum_size = Vector2(64, 80)
	arms_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	arms_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	arms_rect.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	arms_rect.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	stage.add_child(arms_rect)
	var pf := PanelContainer.new()
	pf.add_theme_stylebox_override("panel", UIKit.sbt("inset_dark", 3, Vector4(6, 6, 6, 6)))
	stage.add_child(pf)
	preview = TextureRect.new()
	preview.custom_minimum_size = Vector2(168, 168)
	preview.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	preview.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	preview.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	pf.add_child(preview)
	name_lbl = UIKit.label("", 22, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	name_lbl.add_theme_font_override("font", UIKit.font("title"))
	name_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lv.add_child(name_lbl)
	var lb := HBoxContainer.new()
	lb.alignment = BoxContainer.ALIGNMENT_CENTER
	lb.add_theme_constant_override("separation", 8)
	lv.add_child(lb)
	lb.add_child(UIKit.button("Randomise", _randomise, 16, Vector2(130, 46)))
	lb.add_child(UIKit.style(UIKit.button("Done", _finish, 20, Vector2(130, 46)), "primary"))
	# right: the editor
	var right := UIKit.framed("main", 12)
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	root.add_child(right)
	var rv := VBoxContainer.new()
	rv.add_theme_constant_override("separation", 8)
	right.add_child(rv)
	var flow := HFlowContainer.new()
	flow.add_theme_constant_override("h_separation", 3)
	flow.add_theme_constant_override("v_separation", 3)
	rv.add_child(flow)
	tabs_box = HBoxContainer.new()
	for t in TABS:
		var bt := UIKit.style(UIKit.button(t[1], _set_tab.bind(t[0]), 15, Vector2(0, 38)), "tab")
		bt.set_meta("id", t[0])
		flow.add_child(bt)
	var page := PanelContainer.new()
	page.add_theme_stylebox_override("panel", UIKit.sbt("inset_dark", 3, Vector4(12, 10, 8, 10)))
	page.size_flags_vertical = Control.SIZE_EXPAND_FILL
	rv.add_child(page)
	var sc := ScrollContainer.new()
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	page.add_child(sc)
	body_box = VBoxContainer.new()
	body_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body_box.add_theme_constant_override("separation", 8)
	sc.add_child(body_box)
	tabs_box.set_meta("flow", flow)
	_set_tab("looks")
	_refresh_preview()


func _process(delta: float) -> void:
	frame_t += delta
	if frame_t >= 0.22:
		frame_t = 0.0
		frame = (frame + 1) % ANIM.size()
		_show_frame()


func _show_frame() -> void:
	var tex := KingLook.texture(db, k)
	var a := AtlasTexture.new()
	a.atlas = tex
	a.region = Rect2(int(ANIM[frame]) * 24, 0, 24, 24)
	preview.texture = a


func _refresh_preview() -> void:
	_show_frame()
	arms_rect.texture = Heraldry.texture(db, k["arms"])
	name_lbl.text = KingLook.full_name(k)


func _set_tab(t: String) -> void:
	tab = t
	var flow: HFlowContainer = tabs_box.get_meta("flow")
	for bt in flow.get_children():
		UIKit.style(bt, "tab_on" if bt.get_meta("id") == t else "tab")
	UIKit.clear(body_box)
	call("_page_" + t)


func _changed() -> void:
	_refresh_preview()
	Game.save()


# ------------------------------------------------------------------ widgets
## "< value >" for one choice from a list.
func _cycler(label: String, key: String, opts: Array, names: Array = []) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	body_box.add_child(row)
	var l := UIKit.label(label, 15, UIKit.DIM)
	l.custom_minimum_size = Vector2(120, 0)
	row.add_child(l)
	var val := UIKit.label("", 16, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	val.custom_minimum_size = Vector2(170, 0)
	var show := func() -> void:
		var i := opts.find(k[key])
		val.text = str(names[i] if i >= 0 and i < names.size() else str(k[key]).capitalize())
	var step := func(d: int) -> void:
		var i := opts.find(k[key])
		k[key] = opts[posmod(i + d, opts.size())]
		show.call()
		_changed()
	row.add_child(UIKit.button("<", step.bind(-1), 18, Vector2(44, 40)))
	row.add_child(val)
	row.add_child(UIKit.button(">", step.bind(1), 18, Vector2(44, 40)))
	show.call()


## A row of colour swatches for a palette index.
func _swatches(label: String, key: String, palette: Array) -> void:
	body_box.add_child(UIKit.label(label, 15, UIKit.DIM))
	var flow := HFlowContainer.new()
	flow.add_theme_constant_override("h_separation", 4)
	flow.add_theme_constant_override("v_separation", 4)
	body_box.add_child(flow)
	for i in palette.size():
		var c: Array = palette[i]
		var bt := Button.new()
		bt.custom_minimum_size = Vector2(34, 34)
		var sb := UIKit.box(Color8(int(c[0]), int(c[1]), int(c[2])), UIKit.GOLD if int(k[key]) == i else Color(0.05, 0.03, 0.08), 3, 0, 0)
		for st in ["normal", "hover", "pressed"]:
			bt.add_theme_stylebox_override(st, sb)
		var idx := i
		bt.pressed.connect(func(): k[key] = idx; _changed(); _set_tab(tab))
		flow.add_child(bt)


# ------------------------------------------------------------------ pages
func _page_looks() -> void:
	body_box.add_child(UIKit.heading("Body", 18))
	_cycler("Build", "build", KingLook.options("build"))
	_swatches("Skin", "skin", db.act["king"]["skins"])
	_cycler("Cape", "cape", KingLook.options("cape"))
	_cycler("Armour", "armour", KingLook.options("armour"))


func _page_hair() -> void:
	body_box.add_child(UIKit.heading("Face & Hair", 18))
	_cycler("Face", "face", KingLook.options("face"))
	_cycler("Hair", "hair", KingLook.options("hair"))
	_cycler("Beard", "beard", KingLook.options("beard"))
	_swatches("Hair colour", "hair_col", db.act["king"]["hair_colors"])


func _page_gear() -> void:
	body_box.add_child(UIKit.heading("Gear", 18))
	_cycler("Headgear", "head", KingLook.options("head"))
	_cycler("Weapon", "weapon", KingLook.options("weapon"))
	_cycler("Shield", "shield", KingLook.options("shield"))
	body_box.add_child(UIKit.label("Looks only: your gear's stats come from the General gear you equip.", 13, UIKit.DIM))


func _page_colours() -> void:
	body_box.add_child(UIKit.heading("Colours", 18))
	_swatches("Primary (armour, plume)", "primary", db.act["king"]["colors"])
	_swatches("Secondary (cape, shield, hood)", "secondary", db.act["king"]["colors"])
	var metals: Array = (db.act["king"]["metals"] as Dictionary).keys()
	_cycler("Metal", "metal", metals)
	_swatches("Your army's blood", "blood", db.act["king"]["blood_colors"])
	var bc := KingLook.blood_colors(db, {"king": k})
	var nm: String = db.act["king"]["blood_names"][int(k.get("blood", 2)) % db.act["king"]["blood_names"].size()]
	var hint := UIKit.label("%s blood. Enemies will bleed %s." % [nm, "blue" if KingLook.too_red(bc["mine"]) else "red"], 14, UIKit.DIM)
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body_box.add_child(hint)


func _page_heraldry() -> void:
	body_box.add_child(UIKit.heading("Name", 18))
	var nrow := HBoxContainer.new()
	nrow.add_theme_constant_override("separation", 6)
	body_box.add_child(nrow)
	var le := LineEdit.new()
	le.text = str(k["name"])
	le.max_length = 18
	le.custom_minimum_size = Vector2(200, 40)
	le.add_theme_font_size_override("font_size", 18)
	le.text_changed.connect(func(t: String): k["name"] = t.strip_edges() if t.strip_edges() != "" else "Nameless"; _refresh_preview())
	le.text_submitted.connect(func(_t): _changed())
	nrow.add_child(le)
	var rnd := func() -> void:
		var N: Array = db.act["king"]["names"]
		k["name"] = N[randi() % N.size()]
		_changed()
		_set_tab(tab)
	nrow.add_child(UIKit.button("Random", rnd, 15, Vector2(100, 40)))
	_cycler("Epithet", "epithet", db.act["king"]["epithets"])
	body_box.add_child(UIKit.heading("Coat of arms", 18))
	var H: Dictionary = db.act["king"]["heraldry"]
	var arms: Dictionary = k["arms"]
	var acyc := func(label: String, key: String, opts: Array) -> void:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 6)
		body_box.add_child(row)
		var l := UIKit.label(label, 15, UIKit.DIM)
		l.custom_minimum_size = Vector2(120, 0)
		row.add_child(l)
		var val := UIKit.label(str(arms[key]).capitalize(), 16, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
		val.custom_minimum_size = Vector2(170, 0)
		var step := func(d: int) -> void:
			arms[key] = opts[posmod(opts.find(arms[key]) + d, opts.size())]
			val.text = str(arms[key]).capitalize()
			_changed()
		row.add_child(UIKit.button("<", step.bind(-1), 18, Vector2(44, 40)))
		row.add_child(val)
		row.add_child(UIKit.button(">", step.bind(1), 18, Vector2(44, 40)))
	acyc.call("Division", "division", H["divisions"])
	acyc.call("Charge", "charge", H["charges"])
	var sw := func(label: String, key: String, palette: Array) -> void:
		body_box.add_child(UIKit.label(label, 15, UIKit.DIM))
		var flow := HFlowContainer.new()
		flow.add_theme_constant_override("h_separation", 4)
		body_box.add_child(flow)
		for i in palette.size():
			var c: Array = palette[i]
			var bt := Button.new()
			bt.custom_minimum_size = Vector2(30, 30)
			var sb := UIKit.box(Color8(int(c[0]), int(c[1]), int(c[2])), UIKit.GOLD if int(arms[key]) == i else Color(0.05, 0.03, 0.08), 3, 0, 0)
			for st in ["normal", "hover", "pressed"]:
				bt.add_theme_stylebox_override(st, sb)
			var idx := i
			bt.pressed.connect(func(): arms[key] = idx; _changed(); _set_tab(tab))
			flow.add_child(bt)
	sw.call("Field", "field", db.act["king"]["colors"])
	sw.call("Second field", "field2", db.act["king"]["colors"])
	sw.call("Charge tincture", "tincture", H["tinctures"])


func _page_origin() -> void:
	body_box.add_child(UIKit.heading("Origin", 18))
	body_box.add_child(UIKit.label("A small edge at the start of every run. The army is still what wins.", 13, UIKit.DIM))
	var O: Dictionary = db.act["king"]["origins"]
	for oid in O:
		var sel: bool = k["origin"] == oid
		var bt := UIKit.button("Chosen" if sel else "Choose", func(): k["origin"] = oid; _changed(); _set_tab(tab), 14, Vector2(100, 40))
		if sel:
			UIKit.style(bt, "primary")
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 8)
		var l := UIKit.label("%s: %s" % [O[oid]["name"], O[oid]["desc"]], 15, UIKit.GOLD if sel else UIKit.INK)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(l)
		row.add_child(bt)
		body_box.add_child(row)
	body_box.add_child(UIKit.heading("Class", 18))
	var cur: String = b.get("gen_class", "warlord")
	for cid in db.act["classes"]:
		var C: Dictionary = db.act["classes"][cid]
		var ok := int(b["level"]) >= int(C["level"])
		var cb := UIKit.button("Chosen" if cid == cur else ("Choose" if ok else "Level %d" % int(C["level"])), func(): b["gen_class"] = cid; _changed(); _set_tab(tab), 14, Vector2(100, 40))
		cb.disabled = not ok or cid == cur
		var row2 := HBoxContainer.new()
		var l2 := UIKit.label("%s: %s" % [C["name"], C["desc"]], 15, UIKit.GOLD if cid == cur else UIKit.INK)
		l2.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l2.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row2.add_child(l2)
		row2.add_child(cb)
		body_box.add_child(row2)


func _page_voice() -> void:
	body_box.add_child(UIKit.heading("Voice", 18))
	var V: Array = db.act["king"]["voices"]
	var names: Array = []
	var ids: Array = []
	for i in V.size():
		names.append(V[i]["name"])
		ids.append(i)
	_cycler("Battle cry", "voice", ids, names)
	_cycler("Pitch", "pitch", [0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1, 1.15, 1.2], ["Deepest", "Deeper", "Deep", "Low", "Natural", "Raised", "High", "Higher", "Highest"])
	var hear := func() -> void:
		Sound.sfx("cry_%d" % int(k["voice"]), 0.0, 0.0, float(k["pitch"]))
	body_box.add_child(UIKit.style(UIKit.button("Hear the battle cry", hear, 16, Vector2(220, 44)), "good"))


func _randomise() -> void:
	var created := bool(k.get("created", false))
	var r := KingLook.random(db, randi())
	for key in r:
		if key != "blood":
			k[key] = r[key]
	k["created"] = created
	_changed()
	_set_tab(tab)


func _finish() -> void:
	k["created"] = true
	Game.save()
	Sound.sfx("horn", -4.0)
	done.emit()
	queue_free()
