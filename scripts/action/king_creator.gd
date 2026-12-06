class_name KingCreator
extends Control
## The King creator: looks (a live preview of the general as he fights: his 3D figure from the modular kit (King3D),
## rendered smooth in low-poly (KingPixelView, smooth), turning on its own, dragged round by hand, at rest, marching or striking; the
## pixel paper doll where 3D is off), name and heraldry, origin and class, and voice. Every look category has its own
## "?" for a random pick; "Randomise all" rolls every choice afresh (looks, era, colours, blood, arms, name, origin, voice). Shown on first launch and from the King tab. Edits Game.p["bpa"]["king"] in place; emits `done` when closed.

signal done

var db: DataDB
var b: Dictionary
var k: Dictionary
var tab := "looks"
var preview: TextureRect
var view3d: KingPixelView
var dragging := false
var narrow := false
var tight := false  # a short or cramped screen (phones, small browser windows): smaller preview, labels and buttons
var arms_rect: TextureRect
var name_lbl: Label
var body_box: VBoxContainer
var tabs_box: HBoxContainer
var frame := 0
var frame_t := 0.0
var first := false
const TABS := [["looks", "Body"], ["hair", "Face & Hair"], ["gear", "Gear"], ["extras", "Extras"], ["colours", "Colours"],
	["heraldry", "Heraldry"], ["origin", "Origin & Class"], ["voice", "Voice"]]
const ANIM := [0, 1, 0, 1, 2, 3, 2, 3, 4, 5, 0, 8]


func _ready() -> void:
	db = Data
	b = Game.p["bpa"]
	k = KingLook.ensure(db, b)
	first = not bool(k.get("created", false))
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var bg := ColorRect.new()
	bg.color = Color(0.04, 0.03, 0.03)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	add_child(UIKit.backdrop())
	var vp := get_viewport_rect().size
	narrow = vp.x < 760.0 or vp.x < vp.y
	tight = vp.y < 620.0 or vp.x < 1000.0
	var root := BoxContainer.new()
	root.vertical = narrow  # phones held upright: the king on top, the editor below
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var m := 8 if tight else 14
	root.offset_left = m
	root.offset_right = -m
	root.offset_top = m
	root.offset_bottom = -m
	root.add_theme_constant_override("separation", m)
	add_child(root)
	# left: the king
	var left := UIKit.framed("main", 8 if tight else 14)
	left.custom_minimum_size = Vector2(0, 0) if narrow or tight else Vector2(minf(460.0, vp.x * 0.38), 0)
	root.add_child(left)
	# the left column scrolls if it still can't fit, so nothing is ever cut off
	var lsc := ScrollContainer.new()
	lsc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	left.add_child(lsc)
	var lv := VBoxContainer.new()
	lv.alignment = BoxContainer.ALIGNMENT_CENTER
	lv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	lv.size_flags_vertical = Control.SIZE_EXPAND_FILL
	lv.add_theme_constant_override("separation", 4 if tight else 8)
	lsc.add_child(lv)
	lv.add_child(UIKit.heading("YOUR KING" if not first else "CROWN YOUR KING", 17 if tight else 22))
	var stage := HBoxContainer.new()
	stage.alignment = BoxContainer.ALIGNMENT_CENTER
	stage.add_theme_constant_override("separation", 10)
	lv.add_child(stage)
	arms_rect = TextureRect.new()
	arms_rect.custom_minimum_size = Vector2(40, 50) if tight else Vector2(64, 80)
	arms_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	arms_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	arms_rect.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	arms_rect.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	stage.add_child(arms_rect)
	var pf := PanelContainer.new()
	pf.add_theme_stylebox_override("panel", UIKit.sbt("inset_dark", 3, Vector4(6, 6, 6, 6)))
	stage.add_child(pf)
	if King3D.enabled():
		# his low-poly 3D figure, smooth: drag to turn him, he turns slowly by himself otherwise
		view3d = KingPixelView.new(Vector2i(300, 360) if not narrow else Vector2i(240, 280), 1.75)
		view3d.spin = 0.5
		# the preview shrinks to whatever height is left after the heading, name, clip and action rows
		var room := vp.y - (2 * m + 16 + 26 + 26 + 30 + 40 + 24 + 12) if tight else 9999.0
		var ph := float(view3d.size.y)
		preview = KingPixelView.rect(view3d, clampf(room / ph, 0.45, 1.0), true)  # the low-poly model, smooth
		preview.mouse_filter = Control.MOUSE_FILTER_STOP
		preview.gui_input.connect(_preview_input)
		preview.tooltip_text = "Drag to turn him"
	else:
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
	if view3d:
		var cb := HBoxContainer.new()
		cb.alignment = BoxContainer.ALIGNMENT_CENTER
		cb.add_theme_constant_override("separation", 4)
		lv.add_child(cb)
		for c in [["At rest", Units3D.IDLE], ["March", Units3D.WALK], ["Strike", Units3D.ATTACK]]:
			var bt := UIKit.style(UIKit.button(c[0], _set_clip.bind(c[1]), 13 if tight else 14, Vector2(64, 28) if tight else Vector2(78, 34)), "tab_on" if c[1] == Units3D.IDLE else "tab")
			bt.set_meta("clip", c[1])
			cb.add_child(bt)
		cb.set_meta("clips", true)
		view3d.set_meta("clip_box", cb)
	var lb := HBoxContainer.new()
	lb.alignment = BoxContainer.ALIGNMENT_CENTER
	lb.add_theme_constant_override("separation", 8)
	lv.add_child(lb)
	var bh := 38.0 if tight else 46.0
	lb.add_child(UIKit.style(UIKit.button("Randomise all", _randomise, 15 if tight else 16, Vector2(130 if tight else 150, bh)), "good"))
	lb.add_child(UIKit.style(UIKit.button("Done", _finish, 18 if tight else 20, Vector2(100 if tight else 130, bh)), "primary"))
	# right: the editor
	var right := UIKit.framed("main", 8 if tight else 12)
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if narrow:
		right.size_flags_vertical = Control.SIZE_EXPAND_FILL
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
		var bt := UIKit.style(UIKit.button(t[1], _set_tab.bind(t[0]), 14 if tight else 15, Vector2(0, 32 if tight else 38)), "tab")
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
	_fit_left.call_deferred(lsc, lv)


## Shrink the preview until the left column fits its height (heading, name and buttons always on screen).
func _fit_left(lsc: ScrollContainer, lv: VBoxContainer) -> void:
	for i in 3:
		await get_tree().process_frame
		var over := lv.get_combined_minimum_size().y - lsc.size.y
		if over <= 0.5 or preview == null:
			return
		var ms := preview.custom_minimum_size
		var nh := maxf(120.0, ms.y - over - 2.0)
		preview.custom_minimum_size = Vector2(ms.x * nh / ms.y, nh)


func _process(delta: float) -> void:
	if view3d:
		return
	frame_t += delta
	if frame_t >= 0.22:
		frame_t = 0.0
		frame = (frame + 1) % ANIM.size()
		_show_frame()


func _show_frame() -> void:
	if view3d:
		view3d.show_look(db, k)
		return
	var tex := KingLook.texture(db, k)
	var a := AtlasTexture.new()
	a.atlas = tex
	a.region = Rect2(int(ANIM[frame]) * 24, 0, 24, 24)
	preview.texture = a


func _refresh_preview() -> void:
	_show_frame()
	arms_rect.texture = Heraldry.texture(db, k["arms"])
	name_lbl.text = KingLook.full_name(k)


func _preview_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		dragging = (e as InputEventMouseButton).pressed
		view3d.spin = 0.0 if dragging else 0.5
	elif e is InputEventMouseMotion and dragging:
		view3d.turn((e as InputEventMouseMotion).relative.x * 0.02)
	elif e is InputEventScreenDrag:
		view3d.spin = 0.0
		view3d.turn((e as InputEventScreenDrag).relative.x * 0.02)


func _set_clip(c: int) -> void:
	view3d.set_clip(c)
	for bt in (view3d.get_meta("clip_box") as Node).get_children():
		UIKit.style(bt, "tab_on" if int(bt.get_meta("clip")) == c else "tab")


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
## A 3D look category (King3D) gets a "?" that picks one of its options at random.
func _cycler(label: String, key: String, opts: Array, names: Array = [], rnd := false) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 4 if narrow else 6)
	body_box.add_child(row)
	var l := UIKit.label(label, 15, UIKit.DIM)
	l.custom_minimum_size = Vector2(84 if narrow or tight else 120, 0)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	row.add_child(l)
	var val := UIKit.label("", 15 if tight else 16, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	val.custom_minimum_size = Vector2(90 if narrow or tight else 170, 0)
	val.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	val.clip_text = true
	val.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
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
	if rnd:
		var pick := func() -> void:
			var cand := opts.filter(func(o): return o != k[key])
			if cand.is_empty():
				return
			if key != "build" and key in King3D.EXTRA_P and randf() < 0.25 and k[key] != "none":
				k[key] = "none"
			else:
				k[key] = cand[randi() % cand.size()]
			show.call()
			_changed()
		var rb := UIKit.button("?", pick, 18, Vector2(40, 40))
		rb.tooltip_text = "A random %s" % label.to_lower()
		row.add_child(rb)
	show.call()


## A 3D look category's cycler (its options and names from the kit), or the pixel one where 3D is off.
func _look(label: String, cat: String) -> void:
	if King3D.available() and cat in King3D.CATS + ["build"]:
		_cycler(label, cat, King3D.ids(cat), King3D.names(cat), true)
	elif cat in KingLook.CATS:
		_cycler(label, cat, KingLook.options(cat))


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
		var sb := UIKit.box(Color8(int(c[0]), int(c[1]), int(c[2])), UIKit.GOLD if int(k[key]) == i else UIKit.SOOT, 3, 0, 0)
		for st in ["normal", "hover", "pressed"]:
			bt.add_theme_stylebox_override(st, sb)
		var idx := i
		bt.pressed.connect(func(): k[key] = idx; _changed(); _set_tab(tab))
		flow.add_child(bt)


# ------------------------------------------------------------------ pages
func _page_looks() -> void:
	body_box.add_child(UIKit.heading("Body", 18))
	_look("Build", "build")
	_swatches("Skin", "skin", db.act["king"]["skins"])
	_look("Outfit", "armour")
	_look("Cape", "cape")


func _page_hair() -> void:
	body_box.add_child(UIKit.heading("Face & Hair", 18))
	_look("Face", "face")
	_look("Hair", "hair")
	_look("Beard", "beard")
	_look("Moustache", "moustache")
	_swatches("Hair colour", "hair_col", db.act["king"]["hair_colors"])


func _page_gear() -> void:
	body_box.add_child(UIKit.heading("Gear", 18))
	_look("Headgear", "head")
	_look("Weapon", "weapon")
	_look("Shield", "shield")
	if King3D.available() and bool(King3D.option("weapon", str(k["weapon"])).get("two", false)):
		body_box.add_child(UIKit.label("Two hands on the %s: no room for a shield." % King3D.option("weapon", str(k["weapon"]))["name"].to_lower(), 13, UIKit.DIM))
	var note := UIKit.label("Looks only: your gear's stats come from the General gear you equip.", 13, UIKit.DIM)
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body_box.add_child(note)


func _page_extras() -> void:
	body_box.add_child(UIKit.heading("Extras", 18))
	for c in [["Shoulders", "shoulders"], ["Neck", "neck"], ["Belt", "belt"], ["Hands", "hands"], ["Feet", "feet"],
			["Back", "back"], ["Companion", "pet"], ["Trinket", "trinket"]]:
		_look(c[0], c[1])
	if not King3D.available():
		body_box.add_child(UIKit.label("Extras show on the 3D general.", 13, UIKit.DIM))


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
	le.custom_minimum_size = Vector2(150 if tight else 200, 40)
	le.size_flags_horizontal = Control.SIZE_EXPAND_FILL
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
		l.custom_minimum_size = Vector2(84 if narrow or tight else 120, 0)
		row.add_child(l)
		var val := UIKit.label(str(arms[key]).capitalize(), 16, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
		val.custom_minimum_size = Vector2(90 if narrow or tight else 170, 0)
		val.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		val.clip_text = true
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
			var sb := UIKit.box(Color8(int(c[0]), int(c[1]), int(c[2])), UIKit.GOLD if int(arms[key]) == i else UIKit.SOOT, 3, 0, 0)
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
	var r := KingLook.random(db, randi(), true)
	for key in r:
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
