class_name PackView
extends Control
## The pack reveal. The army is already saved before this plays, so closing mid-reveal never
## loses or duplicates anything: this is purely the show.
## The leader (holo) is always dealt last, and the final card gets its own "is there a leader?" beat.

signal finished

var army: Dictionary
var faction := "marsh"
var tier := "field"
var cond := "fine"
var vp := Vector2(1280, 720)
var stage := 0  # 0 wrapper, 1 cards, 2 done
var wrapper: Control
var hint: Label
var cards: Array = []
var revealed := 0
var holding := false
var press_pos := Vector2.ZERO
var reveal_btn: Button
var form_btn: Button
var flash: ColorRect
var reduced := false
var wobble: Tween
var suspense := false
var new_types: Array = []


func open(army_: Dictionary, faction_: String, tier_: String, cond_: String = "fine") -> void:
	army = army_
	faction = faction_
	tier = tier_
	cond = cond_
	new_types = army.get("new_types", [])
	reduced = bool(Game.p["settings"].get("reduced_flashes", false))
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vp = get_viewport_rect().size
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dm := UIKit.dimmer(0.9)
	dm.mouse_filter = Control.MOUSE_FILTER_IGNORE  # let swipes reach this control
	add_child(dm)
	var title_txt := "%s  ·  %s" % [Data.tier(tier).get("name", "Pack"), Data.faction(faction).get("name", "")]
	if cond != "fine":
		title_txt += "  ·  " + String(Data.world["conditions"][cond]["name"])
	var title := UIKit.label(title_txt, 26, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	title.position = Vector2(0, 14)
	title.size = Vector2(vp.x, 34)
	add_child(title)
	wrapper = _wrapper(4.0)
	wrapper.position = (vp - wrapper.size) / 2.0 + Vector2(0, 10)
	wrapper.pivot_offset = wrapper.size / 2.0
	add_child(wrapper)
	wobble = create_tween().set_loops()
	wobble.tween_property(wrapper, "rotation", 0.03, 0.6).set_trans(Tween.TRANS_SINE)
	wobble.tween_property(wrapper, "rotation", -0.03, 0.6).set_trans(Tween.TRANS_SINE)
	hint = UIKit.label("Swipe across the pack (or tap) to tear it open", 22, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	hint.position = Vector2(0, vp.y - 60)
	hint.size = Vector2(vp.x, 30)
	add_child(hint)
	var od := PackRules.odds(Data, faction, tier, cond)
	var parts: Array = []
	for r in od:
		parts.append("%s %.1f%%" % [String(r).capitalize(), float(od[r]) * 100.0])
	var holo := PackRules.holo_chance(Data, {"tier": tier, "cond": cond})
	var odds_l := UIKit.label("Odds per card: " + "  ".join(parts) + "  ·  Leader (holo) chance %d%%" % int(holo * 100), 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	odds_l.position = Vector2(0, 50)
	odds_l.size = Vector2(vp.x, 22)
	add_child(odds_l)
	var skip := UIKit.button("Skip", _skip, 18, Vector2(110, 48))
	skip.position = Vector2(vp.x - 130, 12)
	add_child(skip)
	flash = ColorRect.new()
	flash.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	flash.color = Color(1, 1, 1, 0)
	flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(flash)


func _wrapper(sc: float) -> Control:
	var box := Control.new()
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var key := faction if Data.faction(faction).size() > 0 else "crown"
	if tier in ["cursed", "warlord", "legend"]:
		key = tier
	var base := UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/wrapper_%s.png" % key), sc)
	box.size = base.size
	box.custom_minimum_size = base.size
	box.add_child(base)
	if cond != "fine":
		box.add_child(UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/cond_%s.png" % cond), sc))
	if Game.set_complete(faction):
		box.add_child(UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/gold_trim.png"), sc))
	box.set_meta("tex", base.texture)
	return box


func _gui_input(e: InputEvent) -> void:
	if stage != 0:
		return
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			press_pos = e.position
			holding = true
		elif holding:
			holding = false
			_tear()
	elif e is InputEventMouseMotion and holding and e.position.distance_to(press_pos) > 80:
		holding = false
		_tear()


func _flash(col: Color, amount: float) -> void:
	if reduced:
		amount *= 0.25
	flash.color = Color(col.r, col.g, col.b, amount)
	create_tween().tween_property(flash, "color:a", 0.0, 0.5)


func _tear() -> void:
	if stage != 0:
		return
	stage = 1
	hint.text = ""
	UIKit.sfx("tear")
	UIKit.buzz(60)
	var base: Texture2D = wrapper.get_meta("tex")
	var pos := wrapper.position
	if wobble:
		wobble.kill()
	wrapper.queue_free()
	for half in 2:
		var at := AtlasTexture.new()
		at.atlas = base
		at.region = Rect2(0, half * 34, 72, 34 if half == 0 else 66)
		var r := UIKit.tex_rect(at, 4.0)
		r.position = pos + Vector2(0, half * 34 * 4)
		r.pivot_offset = r.size / 2.0
		add_child(r)
		var tw := create_tween()
		tw.tween_property(r, "position", r.position + Vector2(-260 if half == 0 else 260, -120 if half == 0 else 160), 0.5).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(r, "rotation", -0.8 if half == 0 else 0.6, 0.5)
		tw.parallel().tween_property(r, "modulate:a", 0.0, 0.5).set_delay(0.15)
		tw.tween_callback(r.queue_free)
	for k in 14:  # wax-paper scraps
		var bit := ColorRect.new()
		bit.color = Color(0.9, 0.85, 0.74) if k % 3 else Data.faction_color(faction)
		bit.size = Vector2(6, 6)
		bit.position = pos + Vector2(144, 136)
		bit.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(bit)
		var dir := Vector2.from_angle(randf() * TAU) * randf_range(120, 320)
		var tw := create_tween()
		tw.tween_property(bit, "position", bit.position + dir, 0.6).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(bit, "modulate:a", 0.0, 0.6)
		tw.tween_callback(bit.queue_free)
	_flash(Color(1, 0.95, 0.8), 0.6)
	_deal()


func _deal() -> void:
	# Leaders are dealt last: the suspense of the final card.
	var list: Array = []
	var lead: Array = []
	for c in army["cards"]:
		if c.get("holo", false):
			lead.append(c)
		else:
			list.append(c)
	list.append_array(lead)
	var n := list.size()
	var per_row := n if n <= 6 else int(ceil(n / 2.0))
	var rows := int(ceil(float(n) / per_row))
	var s := minf(2.8, minf((vp.x - 80.0) / (per_row * 72.0), (vp.y - 150.0) / (rows * 98.0)))
	var cw := 60.0 * s
	var ch := 84.0 * s
	var top := (vp.y - rows * (ch + 14)) / 2.0 + 20
	for i in n:
		var v: CardView = CardView.new().setup(list[i], s)
		v.set_face_up(false)
		v.tapped.connect(_on_card)
		var row := i / per_row
		var in_row := mini(per_row, n - row * per_row)
		var col := i - row * per_row
		var w := in_row * (cw + 12) - 12
		var dest := Vector2((vp.x - w) / 2.0 + col * (cw + 12), top + row * (ch + 14))
		v.position = (vp - v.size) / 2.0
		v.scale = Vector2(0.4, 0.4)
		add_child(v)
		cards.append(v)
		var tw := create_tween()
		tw.tween_interval(0.25 + i * 0.06)
		tw.tween_callback(func(): UIKit.sfx("flip", -10.0))
		tw.tween_property(v, "position", dest, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(v, "scale", Vector2.ONE, 0.3)
	move_child(flash, -1)
	hint.text = "Tap each card to reveal it"
	hint.position.y = vp.y - 44
	reveal_btn = UIKit.button("Reveal all", _reveal_all, 20, Vector2(170, 52))
	reveal_btn.position = Vector2(20, vp.y - 66)
	add_child(reveal_btn)


func _on_card(v: CardView) -> void:
	if v.face_up or stage != 1 or suspense:
		return
	_flip(v, true)


func _face_down() -> int:
	var n := 0
	for c in cards:
		if not c.face_up:
			n += 1
	return n


func _flip(v: CardView, dramatic: bool) -> void:
	if v.face_up or suspense:
		return
	# The last card waits a beat: is there a leader in this pack?
	if _face_down() == 1 and dramatic:
		suspense = true
		hint.text = "Is there a leader…?"
		hint.add_theme_color_override("font_color", UIKit.GOLD)
		var tw0 := create_tween()
		tw0.tween_property(v, "scale", Vector2(1.08, 1.08), 0.5).set_trans(Tween.TRANS_SINE)
		tw0.tween_property(v, "scale", Vector2.ONE, 0.5).set_trans(Tween.TRANS_SINE)
		await get_tree().create_timer(1.1).timeout
		suspense = false
		if not v.card.get("holo", false):
			hint.text = "No leader. They'll have to manage on their own."
			hint.add_theme_color_override("font_color", UIKit.DIM)
	var t: Dictionary = Data.type_def(v.card["t"])
	var rar: String = t["rarity"]
	var tw := create_tween()
	tw.tween_property(v, "scale:x", 0.0, 0.1)
	tw.tween_callback(v.set_face_up.bind(true))
	tw.tween_property(v, "scale:x", 1.0, 0.12)
	UIKit.sfx("flip")
	revealed += 1
	if new_types.has(v.card["t"]):
		new_types.erase(v.card["t"])  # one stamp per new type
		get_tree().create_timer(0.25).timeout.connect(func():
			v.show_new()
			UIKit.sfx("stamp"))
	if v.card.get("gild", false):
		UIKit.sfx("coin")
	if dramatic and rar in ["epic", "legendary"]:
		_flash(Data.rarity_color(rar), 0.55)
		_shake_screen()
		UIKit.sfx("holo", -4.0)
		UIKit.buzz(80)
	if dramatic and v.card.get("holo", false):
		_leader_moment(v)
	if revealed >= cards.size():
		_all_revealed()


func _shake_screen() -> void:
	if reduced:
		return
	var tw := create_tween()
	for k in 4:
		tw.tween_property(self, "position", Vector2(randf_range(-6, 6), randf_range(-6, 6)), 0.04)
	tw.tween_property(self, "position", Vector2.ZERO, 0.04)


func _leader_moment(v: CardView) -> void:
	var banner := UIKit.label("", 28, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	var ld := Data.leader_def(Data.type_def(v.card["t"])["leader"])
	banner.text = "A LEADER: %s\n%s — %s" % [v.card["n"], ld.get("name", ""), ld.get("text", "")]
	banner.position = Vector2(0, vp.y * 0.5 - 60)
	banner.size = Vector2(vp.x, 120)
	banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(banner)
	_flash(UIKit.GOLD, 0.7)
	UIKit.sfx("holo")
	UIKit.sfx("swell", -4.0)
	UIKit.buzz(120)
	hint.text = ""
	var home := v.position
	move_child(v, -1)
	var tw := create_tween()
	tw.tween_property(v, "position", (vp - v.size) / 2.0 - Vector2(0, 120), 0.25)
	tw.parallel().tween_property(v, "scale", Vector2(1.5, 1.5), 0.25)
	tw.tween_interval(1.6)
	tw.tween_property(v, "position", home, 0.25)
	tw.parallel().tween_property(v, "scale", Vector2.ONE, 0.25)
	tw.parallel().tween_property(banner, "modulate:a", 0.0, 0.3)
	tw.tween_callback(banner.queue_free)


func _reveal_all() -> void:
	var delay := 0.0
	for v in cards:
		if not v.face_up:
			get_tree().create_timer(delay).timeout.connect(_flip.bind(v, v == cards[-1] or v.card.get("holo", false)))
			delay += 0.12


func _all_revealed() -> void:
	if form_btn:
		return
	if reveal_btn:
		reveal_btn.visible = false
	var lead := PackRules.leader_of(army)
	var tr: String = Data.world["traits"].get(army.get("trait", ""), {}).get("name", "")
	await get_tree().create_timer(0.6).timeout
	hint.add_theme_color_override("font_color", UIKit.INK)
	hint.text = "%s — %d cards, %s · %s" % [army["name"], army["cards"].size(), "led by " + lead["n"] if not lead.is_empty() else "no leader", tr]
	form_btn = UIKit.button("Form up!", _form_up, 24, Vector2(220, 60))
	form_btn.position = Vector2(vp.x - 240, vp.y - 76)
	add_child(form_btn)


func _form_up() -> void:
	stage = 2
	form_btn.disabled = true
	UIKit.sfx("whoosh")
	var i := 0
	for v in cards:
		var tw := create_tween()
		tw.tween_interval(i * 0.04)
		tw.tween_property(v, "position", Vector2(vp.x / 2.0 - v.size.x / 2.0, vp.y + 40), 0.35).set_ease(Tween.EASE_IN)
		tw.parallel().tween_property(v, "scale", Vector2(0.3, 0.3), 0.35)
		i += 1
	await get_tree().create_timer(0.5 + i * 0.04).timeout
	finished.emit()


func _skip() -> void:
	finished.emit()
