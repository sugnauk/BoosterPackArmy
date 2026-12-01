class_name BoosterView
extends Control
## Tear open each booster, flip its cards one by one (Mythic and Secret cards must be held to reveal),
## then compare the armies side by side and pick one. The rest are discarded for Salvage.

signal chosen(idx: int)

var armies: Array = []
var pack_i := 0
var card_i := 0
var stage := "pack"
var fast := false
var stack: Control
var row: HBoxContainer
var info: Label
var title: Label
var hint: Label
var wrapper: TextureRect
var holding := false
var hold_t := 0.0
var hold_need := 0.0
var glow: ColorRect
var next_btn: Button
var fast_btn: Button
var reroll_cb: Callable


func open(armies_: Array, reroll: Callable) -> void:
	armies = armies_
	reroll_cb = reroll
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_show_pack()


func _bg() -> void:
	UIKit.clear(self)
	var bg := ColorRect.new()
	bg.color = Color(0.06, 0.05, 0.08, 1.0)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	add_child(UIKit.backdrop())
	glow = ColorRect.new()
	glow.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	glow.color = Color(1, 1, 1, 0)
	glow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(glow)


func _show_pack() -> void:
	_bg()
	stage = "pack"
	card_i = 0
	var a: Dictionary = armies[pack_i]
	var T: Dictionary = Data.act["pack_tiers"][a["tier"]]
	title = UIKit.label("Booster %d of %d: %s" % [pack_i + 1, armies.size(), T["name"]], 30, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	title.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	title.position = Vector2(-400, 24)
	title.size = Vector2(800, 40)
	add_child(title)
	wrapper = UIKit.tex_rect(UIKit.tex("res://assets/gen/packs/booster_%s.png" % a["tier"]), 3.6)
	wrapper.set_anchors_preset(Control.PRESET_CENTER)
	wrapper.position = -wrapper.size / 2.0 + Vector2(0, 20)
	wrapper.pivot_offset = wrapper.size / 2.0
	add_child(wrapper)
	var tw := wrapper.create_tween().set_loops()
	tw.tween_property(wrapper, "rotation", 0.04, 0.6)
	tw.tween_property(wrapper, "rotation", -0.04, 0.6)
	hint = UIKit.label("Tap the booster to tear it open", 20, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	hint.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	hint.position = Vector2(-300, -60)
	hint.size = Vector2(600, 30)
	add_child(hint)
	var odds := UIKit.label("%d-%d cards. Every card rolls its own rarity and may roll a finish." % [int(T["cards"][0]), int(T["cards"][1])], 15, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	odds.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	odds.position = Vector2(-400, -30)
	odds.size = Vector2(800, 24)
	add_child(odds)
	fast_btn = UIKit.button("Fast: open all" if not fast else "Fast mode on", _go_fast, 16, Vector2(170, 48))
	fast_btn.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	fast_btn.position = Vector2(-190, 16)
	add_child(fast_btn)
	if fast:
		_tear.call_deferred()


func _go_fast() -> void:
	fast = true
	fast_btn.text = "Fast mode on"
	if stage == "pack":
		_tear()
	elif stage == "cards":
		while card_i < armies[pack_i]["cards"].size():
			_reveal_next(true)


func _gui_input(e: InputEvent) -> void:
	var press: bool = e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT  # touch arrives as emulated mouse
	if not press:
		return
	if e.pressed:
		if stage == "pack":
			_tear()
		elif stage == "cards":
			if _needs_hold():
				holding = true
				hold_t = 0.0
			else:
				_reveal_next(false)
	else:
		if holding and hold_t < hold_need:
			hint.text = "Keep holding to reveal..."
		holding = false
	accept_event()


func _tear() -> void:
	if stage != "pack":
		return
	stage = "tearing"
	Sound.sfx("tear")
	UIKit.buzz(30)
	var tw := create_tween()
	tw.tween_property(wrapper, "scale", Vector2(1.15, 0.9), 0.12)
	tw.tween_property(wrapper, "modulate:a", 0.0, 0.25)
	tw.tween_callback(_lay_out_cards)


func _lay_out_cards() -> void:
	if stage != "tearing" or not is_instance_valid(wrapper):
		return
	wrapper.visible = false
	stage = "cards"
	stack = Control.new()
	stack.set_anchors_preset(Control.PRESET_CENTER)
	stack.position = Vector2(-60, -230)
	stack.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(stack)
	_refresh_stack()
	row = HBoxContainer.new()
	row.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 6)
	row.position = Vector2(-640, -300)
	row.size = Vector2(1280, 230)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(row)
	hint.text = "Tap to flip the next card"
	if fast:
		_go_fast()


func _refresh_stack() -> void:
	UIKit.clear(stack)
	var left: int = armies[pack_i]["cards"].size() - card_i
	for k in mini(left, 4):
		var c := ACard.new().setup({}, "", 2.0, false)
		c.position = Vector2(k * 3, -k * 3)
		stack.add_child(c)


func _needs_hold() -> bool:
	if fast:
		return false
	var cards: Array = armies[pack_i]["cards"]
	if card_i >= cards.size():
		return false
	var r: String = cards[card_i]["r"]
	if r == "mythic" or r == "secret":
		hold_need = 1.2 if r == "mythic" else 1.8
		hint.text = "Something powerful... HOLD to reveal"
		return true
	return false


func _process(delta: float) -> void:
	if holding:
		hold_t += delta
		var col := Data.arar_color(armies[pack_i]["cards"][card_i]["r"])
		glow.color = Color(col, minf(0.45, hold_t / hold_need * 0.45))
		if stack:
			stack.position = Vector2(-60, -230) + Vector2(randf_range(-1, 1), randf_range(-1, 1)) * hold_t * 4.0
		if hold_t >= hold_need:
			holding = false
			_reveal_next(false)
	elif glow and glow.color.a > 0.0:
		glow.color.a = maxf(0.0, glow.color.a - delta * 0.8)


func _reveal_next(quick: bool) -> void:
	var a: Dictionary = armies[pack_i]
	var cards: Array = a["cards"]
	if card_i >= cards.size():
		return
	var c: Dictionary = cards[card_i]
	card_i += 1
	var ri: int = Data.arar_index(c["r"])
	var scale := clampf(((get_viewport_rect().size.x - 40.0) / cards.size() - 8.0) / 60.0 / 1.04, 0.9, 2.0)
	var view := ACard.new().setup(c, a["faction"], scale, true)
	row.add_child(view)
	if not quick:
		view.scale = Vector2(0.2, 1.0)
		var tw := view.create_tween()
		tw.tween_property(view, "scale", Vector2(1.0, 1.0), 0.18)
		# rarity sound ladder: each rarity flips a little higher
		Sound.sfx("flip", -4.0, 0.0, 1.0 + ri * 0.09)
		if ri >= 6 and not Game.setting("reduced_flashes"):
			# a Secret card: the world slows down for a moment
			Engine.time_scale = 0.3
			get_tree().create_timer(1.4, true, false, true).timeout.connect(func(): Engine.time_scale = 1.0)
			glow.color = Color(1, 1, 1, 0.8)
		if ri >= 3:
			Sound.sfx("holo" if ri >= 5 else "chime", -2.0)
			glow.color = Color(Data.arar_color(c["r"]), 0.35 if not Game.setting("reduced_flashes") else 0.12)
			UIKit.buzz(60)
		if c["fin"] != "":
			Sound.sfx("holo", -6.0)
	_refresh_stack()
	stack.position = Vector2(-60, -230)
	if card_i >= cards.size():
		_pack_done()


func _pack_done() -> void:
	stage = "done"
	stack.visible = false
	var a: Dictionary = armies[pack_i]
	var F: Dictionary = Data.factions_a[a["faction"]]
	info = UIKit.label("%s   (%s)\n%s\n%d soldiers   Estimated power %d" % [a["name"], str(F["rarity"]).capitalize(), F["play"], ArmyGen.soldier_count(a), int(a["power"])],
		20, Data.arar_color(F["rarity"]), HORIZONTAL_ALIGNMENT_CENTER)
	if a.get("god", false):
		info.text = "GOD PACK! Every card is finished.\n" + info.text
		Sound.sfx("swell")
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	info.position = Vector2(-450, 70)
	info.size = Vector2(900, 120)
	add_child(info)
	hint.text = ""
	var last := pack_i >= armies.size() - 1
	next_btn = UIKit.style(UIKit.button("Compare armies" if last else "Next booster", _next, 22, Vector2(260, 60)), "primary")
	next_btn.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	next_btn.position = Vector2(-130, -96)
	add_child(next_btn)
	var share := UIKit.button("Save image", func(): UIKit.share_screenshot(get_viewport(), "booster_pull"), 15, Vector2(150, 44))
	share.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	share.position = Vector2(-170, -60)
	add_child(share)
	if fast and not last:
		_next.call_deferred()


func _next() -> void:
	if pack_i < armies.size() - 1:
		pack_i += 1
		_show_pack()
	else:
		show_compare()


func show_compare() -> void:
	_bg()
	stage = "compare"
	var t := UIKit.label("Choose your army. The others are broken down for Salvage.", 26, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	t.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	t.position = Vector2(-500, 12)
	t.size = Vector2(1000, 36)
	add_child(t)
	var scroll := ScrollContainer.new()
	scroll.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	scroll.offset_top = 56
	scroll.offset_left = 12
	scroll.offset_right = -12
	scroll.offset_bottom = -8
	scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	add_child(scroll)
	var cols := HBoxContainer.new()
	cols.alignment = BoxContainer.ALIGNMENT_CENTER
	cols.add_theme_constant_override("separation", 10)
	cols.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(cols)
	var w := clampf((get_viewport_rect().size.x - 60.0) / armies.size() - 10.0, 280.0, 420.0)
	for i in armies.size():
		cols.add_child(_column(i, w))


func _column(i: int, w: float) -> Control:
	var db: DataDB = Data
	var a: Dictionary = armies[i]
	var F: Dictionary = db.factions_a[a["faction"]]
	var p := PanelContainer.new()
	p.custom_minimum_size = Vector2(w, 0)
	var cs := UIKit.box(Color(0.1, 0.08, 0.13, 0.96), db.arar_color(F["rarity"]), 3, 0, 12)
	cs.shadow_color = Color(0, 0, 0, 0.5)
	cs.shadow_offset = Vector2(4, 4)
	cs.shadow_size = 1
	p.add_theme_stylebox_override("panel", cs)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 4)
	p.add_child(v)
	var strip := HFlowContainer.new()
	strip.add_theme_constant_override("h_separation", 2)
	strip.add_theme_constant_override("v_separation", 2)
	strip.custom_minimum_size = Vector2(0, 84 * 0.62 * 1.2 + 4)
	for c in a["cards"]:
		strip.add_child(ACard.new().setup(c, a["faction"], 0.62, true))
	v.add_child(strip)
	v.add_child(UIKit.label(a["name"], 21, db.arar_color(F["rarity"])))
	v.add_child(UIKit.style(UIKit.button("Lead this army", func(): chosen.emit(i), 22, Vector2(0, 54)), "primary"))
	v.add_child(UIKit.label("%s faction   Power %d   %d soldiers" % [str(F["rarity"]).capitalize(), int(a["power"]), ArmyGen.soldier_count(a)], 14, UIKit.DIM))
	var hc := HomeRules.hero_cards(db, a)
	var hnames: Array = []
	for c in hc:
		if c["k"] != "leader":
			hnames.append(HomeRules.hero_label(db, c, a["faction"]))
	var hl := UIKit.label("Hero cards to bring home: %d%s" % [hc.size(), (" (" + ", ".join(hnames) + ", leader)") if not hnames.is_empty() else " (the leader)"],
		15, UIKit.GOLD)
	hl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(hl)
	var how := UIKit.label("How to play: " + F["play"], 15, UIKit.INK)
	how.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(how)
	var sig := UIKit.label("Signature: " + F["signature"], 14, Color(0.75, 0.9, 1.0))
	sig.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(sig)
	var AB: Dictionary = db.act["abilities"][F["ability"]]
	var abl := UIKit.label("Army ability (R): %s. %s" % [AB["name"], AB["desc"]], 14, Color(0.85, 0.75, 1.0))
	abl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(abl)
	var weak := UIKit.label("Weakness: " + F["weakness"], 14, Color(1, 0.6, 0.5))
	weak.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(weak)
	var lines: Array = []
	for c in a["cards"]:
		if c["k"] == "faction":
			continue
		var fin: String = (" [%s]" % db.act["finishes"][c["fin"]]["name"]) if c["fin"] != "" else ""
		var what := ArmyGen.card_title(db, c)
		if c["k"] != "unit":
			what = "%s: %s" % [str(c["k"]).capitalize(), ArmyGen.card_desc(db, c, a["faction"])]
		lines.append("- %s (%s)%s" % [what, c["r"], fin])
	var ll := UIKit.label("\n".join(lines), 13, UIKit.INK)
	ll.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(ll)
	if reroll_cb.is_valid():
		var cost: int = int(db.act["progression"]["salvage_shop"]["reroll"]["cost"])
		var rb := UIKit.button("Reroll this booster (%d salvage)" % cost, func(): _reroll(i), 15, Vector2(0, 44))
		rb.disabled = int(Game.p["bpa"]["salvage"]) < cost
		v.add_child(rb)
	return p


func _reroll(i: int) -> void:
	var a: Dictionary = reroll_cb.call(armies[i])
	if a.is_empty():
		return
	armies[i] = a
	Sound.sfx("tear")
	show_compare()
