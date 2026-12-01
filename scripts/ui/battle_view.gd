class_name BattleView
extends Control
## Quick card battle overlay. Replays BattleRules events with simple, readable animation.

signal finished(outcome: Dictionary)

var br: BattleRules
var title := ""
var vp := Vector2(1280, 720)
var minis: Array = [[], []]
var hand_views: Array = []
var selected: Array = []
var target := -1
var busy := false
var round_label: Label
var info_label: Label
var intent_label: Label
var fight_btn: Button
var cmd_btn: Button
var retreat_btn: Button
var hand_box: Control
var log_label: Label


func open(rules: BattleRules, title_: String) -> void:
	br = rules
	title = title_
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vp = get_viewport_rect().size
	add_child(UIKit.dimmer(0.82))
	var t := UIKit.label(title, 26, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	t.position = Vector2(0, 8)
	t.size = Vector2(vp.x, 34)
	add_child(t)
	round_label = UIKit.label("", 20, UIKit.DIM)
	round_label.position = Vector2(20, 12)
	add_child(round_label)
	for s in 2:
		for i in br.sides[s]["f"].size():
			var m: MiniCard = MiniCard.new().setup(br.fighter(s, i), s, i)
			m.tapped.connect(_on_mini)
			add_child(m)
			minis[s].append(m)
	_layout_row(minis[1], 60.0)
	_layout_row(minis[0], 300.0)
	intent_label = UIKit.label("", 19, Color(1, 0.6, 0.55), HORIZONTAL_ALIGNMENT_CENTER)
	intent_label.position = Vector2(0, 262)
	intent_label.size = Vector2(vp.x, 26)
	add_child(intent_label)
	log_label = UIKit.label("", 22, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	log_label.position = Vector2(0, 470)
	log_label.size = Vector2(vp.x, 28)
	add_child(log_label)
	hand_box = Control.new()
	hand_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hand_box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(hand_box)
	info_label = UIKit.label("", 17, UIKit.DIM)
	info_label.position = Vector2(20, 520)
	info_label.size = Vector2(250, 180)
	info_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(info_label)
	var col := VBoxContainer.new()
	col.position = Vector2(vp.x - 230, 505)
	col.custom_minimum_size = Vector2(210, 0)
	col.add_theme_constant_override("separation", 10)
	add_child(col)
	fight_btn = UIKit.button("FIGHT!", _on_fight, 26, Vector2(210, 70))
	cmd_btn = UIKit.button("Command", _on_command, 18, Vector2(210, 54))
	retreat_btn = UIKit.button("Retreat (lose 1)", _on_retreat, 18, Vector2(210, 48))
	col.add_child(fight_btn)
	col.add_child(cmd_btn)
	col.add_child(retreat_btn)
	_next_round()


func _layout_row(list: Array, y: float) -> void:
	var per_row := clampi(list.size(), 1, int((vp.x - 40) / (MiniCard.SIZE.x + 8)))
	if list.size() > 12:
		per_row = int(ceil(list.size() / 2.0))
	for i in list.size():
		var row := i / per_row
		var in_row := mini(per_row, list.size() - row * per_row)
		var col := i - row * per_row
		var w := in_row * (MiniCard.SIZE.x + 8) - 8
		list[i].position = Vector2((vp.x - w) / 2.0 + col * (MiniCard.SIZE.x + 8), y + row * (MiniCard.SIZE.y + 8))


func _next_round() -> void:
	br.start_round()
	selected = []
	round_label.text = "Round %d / %d" % [br.round_no, BattleRules.MAX_ROUNDS]
	_refresh_minis()
	UIKit.clear(hand_box)
	hand_views = []
	var s := 2.3
	var w := br.hand.size() * (60 * s + 14) - 14
	for k in br.hand.size():
		var fi: int = br.hand[k]
		var f := br.fighter(0, fi)
		var card := _card_for(f)
		var v: CardView = CardView.new().setup(card, s)
		v.set_stats(int(f["hp"]), int(f["max"]), int(f["atk"]) + int(br.sides[0]["rally"]))
		v.position = Vector2((vp.x - w) / 2.0 + k * (60 * s + 14), 508)
		v.set_meta("fi", fi)
		v.tapped.connect(_on_hand)
		hand_box.add_child(v)
		hand_views.append(v)
		v.modulate.a = 0.0
		v.position.y += 40
		var tw := create_tween()
		tw.tween_interval(k * 0.08)
		tw.tween_property(v, "modulate:a", 1.0, 0.15)
		tw.parallel().tween_property(v, "position:y", 508.0, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	# Intents
	var lines: Array = []
	for it in br.intents:
		var ef := br.fighter(1, it["i"])
		var pf := br.fighter(0, it["target"])
		var ab := String(ef["ab"])
		minis[1][it["i"]].set_mark(ab.to_upper())
		minis[1][it["i"]].set_outline(UIKit.RED, 3)
		var what := {"guard": "raise shields", "heal": "heal an ally", "volley": "loose a volley", "cleave": "hit your whole line"}
		if what.has(ab):
			lines.append("%s will %s" % [Data.type_def(ef["t"])["name"], what[ab]])
		else:
			minis[0][it["target"]].set_outline(UIKit.RED, 3)
			lines.append("%s will %s %s" % [Data.type_def(ef["t"])["name"], ab.to_upper(), pf["n"]])
	intent_label.text = "  |  ".join(lines)
	if target < 0 or not br.fighter(1, target)["alive"]:
		target = int(br.intents[0]["i"]) if not br.intents.is_empty() else (br.alive(1)[0] if not br.alive(1).is_empty() else -1)
	_show_target()
	_update_info()


func _card_for(f: Dictionary) -> Dictionary:
	return {"t": f["t"], "n": f["n"], "holo": f["holo"], "sc": 0}


func _refresh_minis() -> void:
	for s in 2:
		for m in minis[s]:
			var f := br.fighter(s, m.index)
			if not f["alive"]:
				if not m.dead:
					m.kill()
				m.set_mark("")
				continue
			m.set_hp(int(f["hp"]), int(f["max"]))
			m.set_atk(int(f["atk"]) + int(br.sides[s]["rally"]))
			m.set_mark("")
			m.reset_outline()
			m.set_frame(0)


func _show_target() -> void:
	for m in minis[1]:
		if m.dead:
			continue
		var is_intent := false
		for it in br.intents:
			if int(it["i"]) == m.index:
				is_intent = true
		if m.index == target:
			m.set_outline(UIKit.GOLD, 4)
		elif is_intent:
			m.set_outline(UIKit.RED, 3)
		else:
			m.reset_outline()


func _update_info() -> void:
	var lead := br.has_leader(0)
	var txt := "Play %d card%s, then FIGHT.\nTap an enemy to aim." % [br.plays_allowed(), "s" if br.plays_allowed() > 1 else ""]
	if not lead:
		txt += "\nNo leader: cards may hesitate."
	if br.sides[0]["block"] > 0:
		txt += "\nBlock: %d" % br.sides[0]["block"]
	info_label.text = txt
	var li := br.leader_index(0)
	if li >= 0 and not br.sides[0]["cmd_used"]:
		var ld := Data.leader_def(br.fighter(0, li)["lead"])
		cmd_btn.text = "Leader: " + String(ld.get("name", "Command"))
		cmd_btn.tooltip_text = ld.get("text", "")
		cmd_btn.disabled = busy
	else:
		cmd_btn.text = "No leader" if li < 0 else "Command used"
		cmd_btn.disabled = true
	fight_btn.disabled = busy or selected.is_empty()
	fight_btn.text = "FIGHT!" if not selected.is_empty() else "Pick a card"
	retreat_btn.disabled = busy


func _on_hand(v: CardView) -> void:
	if busy:
		return
	var fi: int = v.get_meta("fi")
	if selected.has(fi):
		selected.erase(fi)
		v.set_selected(false)
		create_tween().tween_property(v, "position:y", 508.0, 0.1)
	else:
		if selected.size() >= br.plays_allowed():
			var old: int = selected.pop_front()
			for hv in hand_views:
				if hv.get_meta("fi") == old:
					hv.set_selected(false)
					create_tween().tween_property(hv, "position:y", 508.0, 0.1)
		selected.append(fi)
		v.set_selected(true)
		create_tween().tween_property(v, "position:y", 488.0, 0.1)
	_update_info()


func _on_mini(m: MiniCard) -> void:
	if busy or m.side != 1 or m.dead:
		return
	target = m.index
	_show_target()


func _on_command() -> void:
	if busy:
		return
	busy = true
	_update_info()
	await _play(br.use_command(target))
	busy = false
	if br.is_over():
		_finish()
	else:
		_refresh_minis()
		_show_target()
		for it in br.intents:
			if br.cancelled.has(int(it["i"])):
				minis[1][it["i"]].set_mark("CANCELLED", UIKit.BLUE)
		_update_info()


func _on_fight() -> void:
	if busy or selected.is_empty():
		return
	busy = true
	_update_info()
	var plays: Array = []
	for fi in selected:
		plays.append({"i": fi, "target": target})
	for hv in hand_views:
		if not selected.has(hv.get_meta("fi")):
			create_tween().tween_property(hv, "modulate:a", 0.25, 0.15)
	await _play(br.resolve(plays))
	busy = false
	if br.is_over():
		_finish()
	else:
		_next_round()


func _on_retreat() -> void:
	if busy:
		return
	busy = true
	await _play(br.retreat())
	_finish()


func _mini(side: int, i: int) -> MiniCard:
	return minis[side][i]


func _float(at: Control, text: String, col: Color) -> void:
	var l := UIKit.label(text, 26, col, HORIZONTAL_ALIGNMENT_CENTER)
	l.position = at.position + Vector2(0, 20)
	l.size = Vector2(at.size.x, 30)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	var tw := create_tween()
	tw.tween_property(l, "position:y", l.position.y - 40, 0.6)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.6).set_delay(0.25)
	tw.tween_callback(l.queue_free)


func _bounce(m: MiniCard, up: bool) -> void:
	var y := m.position.y
	var tw := create_tween()
	m.set_frame(4)
	tw.tween_property(m, "position:y", y + (-12.0 if up else 12.0), 0.08)
	tw.tween_callback(m.set_frame.bind(5))
	tw.tween_property(m, "position:y", y, 0.12)
	tw.tween_callback(m.set_frame.bind(0))


func _shake(m: MiniCard) -> void:
	var x := m.position.x
	var tw := create_tween()
	m.set_frame(6)
	for k in 3:
		tw.tween_property(m, "position:x", x + 5, 0.03)
		tw.tween_property(m, "position:x", x - 5, 0.03)
	tw.tween_property(m, "position:x", x, 0.03)
	tw.tween_callback(func(): if not m.dead: m.set_frame(0))


func _play(events: Array) -> void:
	for ev in events:
		var dt := 0.3
		match ev["e"]:
			"play":
				var f := br.fighter(ev["side"], ev["i"])
				var who := "Your" if ev["side"] == 0 else "Enemy"
				log_label.text = "%s %s: %s" % [who, f["n"] if ev["side"] == 0 else Data.type_def(f["t"])["name"], String(ev["ab"]).to_upper()]
				log_label.add_theme_color_override("font_color", UIKit.INK if ev["side"] == 0 else Color(1, 0.6, 0.55))
				_bounce(_mini(ev["side"], ev["i"]), ev["side"] == 0)
				for hv in hand_views:
					if ev["side"] == 0 and hv.get_meta("fi") == ev["i"]:
						var tw := create_tween()
						tw.tween_property(hv, "scale", Vector2(1.12, 1.12), 0.1)
						tw.tween_property(hv, "scale", Vector2.ONE, 0.15)
				dt = 0.4
			"command":
				var ld := Data.leader_def(ev["ab"])
				log_label.text = "%s leader: %s!" % ["Your" if ev["side"] == 0 else "Enemy", ld.get("name", "")]
				log_label.add_theme_color_override("font_color", UIKit.GOLD)
				_bounce(_mini(ev["side"], ev["i"]), ev["side"] == 0)
				dt = 0.6
			"dmg":
				var m := _mini(ev["side"], ev["i"])
				var f := br.fighter(ev["side"], ev["i"])
				m.set_hp(int(f["hp"]) if f["alive"] else 0, int(f["max"]))
				if int(ev["n"]) > 0:
					_float(m, "-%d" % ev["n"], UIKit.RED)
					_shake(m)
				if int(ev["blocked"]) > 0:
					_float(m, "blocked %d" % ev["blocked"], UIKit.BLUE)
				dt = 0.09 if ev["n"] <= 1 else 0.22
			"death":
				var m := _mini(ev["side"], ev["i"])
				m.kill()
				var f := br.fighter(ev["side"], ev["i"])
				if ev["side"] == 0:
					log_label.text = "%s has fallen." % f["n"]
					log_label.add_theme_color_override("font_color", UIKit.RED)
				dt = 0.35
			"heal":
				var m := _mini(ev["side"], ev["i"])
				var f := br.fighter(ev["side"], ev["i"])
				m.set_hp(int(f["hp"]), int(f["max"]))
				_float(m, "+%d" % ev["n"], UIKit.GREEN)
			"block":
				log_label.text = "%s raise shields: block %d" % ["You" if ev["side"] == 0 else "They", ev["n"]]
				log_label.add_theme_color_override("font_color", UIKit.BLUE)
			"fizzle":
				_float(_mini(ev["side"], ev["i"]), "hesitates!", UIKit.DIM)
				log_label.text = "No leader to follow... it hesitates."
				log_label.add_theme_color_override("font_color", UIKit.DIM)
				dt = 0.45
			"cancel":
				_mini(ev["side"], ev["i"]).set_mark("STUNNED", UIKit.BLUE)
			"buff":
				log_label.text = "%s +%d ATK" % ["Your army:" if ev["side"] == 0 else "Enemy:", ev["n"]]
				log_label.add_theme_color_override("font_color", UIKit.GOLD)
			"armor":
				_float(_mini(ev["side"], ev["i"]), "armour!", UIKit.BLUE)
			"skirmish":
				log_label.text = "The lines clash!" if ev["side"] == 0 else "They push back!"
				log_label.add_theme_color_override("font_color", UIKit.INK)
				dt = 0.25
			"result":
				dt = 0.1
		await get_tree().create_timer(dt).timeout


func _finish() -> void:
	var out := br.outcome()
	var panel := PanelContainer.new()
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	panel.add_child(v)
	var head := {"win": "VICTORY", "rout_enemy": "THE ENEMY ROUTS", "rout_player": "YOUR LINE BREAKS", "retreat": "RETREAT", "loss": "DESTROYED"}
	var good := br.player_won()
	v.add_child(UIKit.label(head.get(br.result, br.result), 34, UIKit.GOLD if good else UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER))
	if out["dead"].is_empty():
		v.add_child(UIKit.label("No one fell.", 20, UIKit.GREEN, HORIZONTAL_ALIGNMENT_CENTER))
	else:
		v.add_child(UIKit.label("Fallen, never to return:", 20, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
		var names: Array = []
		for d in out["dead"]:
			names.append(d["n"])
		var l := UIKit.label(", ".join(names), 20, UIKit.RED, HORIZONTAL_ALIGNMENT_CENTER)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size = Vector2(520, 0)
		v.add_child(l)
	if not out["survivors"].is_empty():
		v.add_child(UIKit.label("%d survivors gain experience." % out["survivors"].size(), 18, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.button("Continue", func(): finished.emit(out), 24, Vector2(260, 64)))
	add_child(panel)
	panel.reset_size()
	panel.position = (vp - panel.size) / 2.0
	panel.scale = Vector2(0.8, 0.8)
	panel.pivot_offset = panel.size / 2.0
	create_tween().tween_property(panel, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
