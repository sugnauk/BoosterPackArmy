class_name BattleView
extends Control
## Quick card battle overlay. Replays BattleRules events with simple, readable animation.
## Opens on a preview (threat rating, likely targets, terrain/night/ambush/warlord rules), then
## plays rounds by hand or automatically, at 1x or 2x speed.

signal finished(outcome: Dictionary)

var br: BattleRules
var title := ""
var info: Dictionary = {}
var vp := Vector2(1280, 720)
var minis: Array = [[], []]
var hand_views: Array = []
var selected: Array = []
var target := -1
var busy := false
var auto := false
var speed := 1.0
var round_label: Label
var info_label: Label
var intent_label: Label
var fight_btn: Button
var cmd_btn: Button
var retreat_btn: Button
var speed_btn: Button
var auto_btn: Button
var hand_box: Control
var log_label: Label
var preview: Control
var threat: Dictionary = {}


func open(rules: BattleRules, title_: String, info_: Dictionary = {}) -> void:
	br = rules
	title = title_
	info = info_
	speed = float(Game.p["settings"].get("speed", 1))
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vp = get_viewport_rect().size
	var dim := UIKit.dimmer(0.84)
	if br.opts.get("night", false):
		dim.color = Color(0.02, 0.03, 0.09, 0.88)
	add_child(dim)
	var t := UIKit.label(title, 26, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	t.position = Vector2(0, 8)
	t.size = Vector2(vp.x, 34)
	add_child(t)
	round_label = UIKit.label("", 20, UIKit.DIM)
	round_label.position = Vector2(20, 12)
	add_child(round_label)
	speed_btn = UIKit.button("", _toggle_speed, 16, Vector2(90, 44))
	speed_btn.position = Vector2(vp.x - 210, 6)
	add_child(speed_btn)
	auto_btn = UIKit.button("", _toggle_auto, 16, Vector2(100, 44))
	auto_btn.position = Vector2(vp.x - 112, 6)
	add_child(auto_btn)
	_update_toggles()
	for s in 2:
		for i in br.sides[s]["f"].size():
			var m: MiniCard = MiniCard.new().setup(br.fighter(s, i), s, i)
			m.tapped.connect(_on_mini)
			add_child(m)
			minis[s].append(m)
	_layout_row(minis[1], 60.0)
	_layout_row(minis[0], 300.0)
	intent_label = UIKit.label("", 18, Color(1, 0.6, 0.55), HORIZONTAL_ALIGNMENT_CENTER)
	intent_label.position = Vector2(0, 262)
	intent_label.size = Vector2(vp.x, 26)
	add_child(intent_label)
	log_label = UIKit.label("", 22, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	log_label.position = Vector2(0, 220)
	log_label.size = Vector2(vp.x, 28)
	add_child(log_label)
	hand_box = Control.new()
	hand_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hand_box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(hand_box)
	info_label = UIKit.label("", 15, UIKit.DIM)
	info_label.position = Vector2(20, 505)
	info_label.size = Vector2(260, 200)
	info_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(info_label)
	var col := VBoxContainer.new()
	col.position = Vector2(vp.x - 230, 505)
	col.custom_minimum_size = Vector2(210, 0)
	col.add_theme_constant_override("separation", 10)
	add_child(col)
	fight_btn = UIKit.button("FIGHT!", _on_fight, 26, Vector2(210, 70))
	fight_btn.clip_text = true
	cmd_btn = UIKit.button("Command", _on_command, 18, Vector2(210, 54))
	retreat_btn = UIKit.button(_retreat_text(), _on_retreat, 18, Vector2(210, 48))
	col.add_child(fight_btn)
	col.add_child(cmd_btn)
	col.add_child(retreat_btn)
	_show_preview()


func _retreat_text() -> String:
	return "Retreat (free)" if br.sides[0].get("cowardly", false) else "Retreat (lose 1)"


func _modifiers() -> Array:
	var out: Array = []
	var terr: String = br.terrain
	if terr != "" and Data.world["terrain"].has(terr):
		out.append("%s: %s" % [Data.world["terrain"][terr]["name"], Data.world["terrain"][terr]["text"]])
	if br.opts.get("night", false):
		out.append("Night: night creatures +1 ATK.")
	match br.opts.get("ambush", ""):
		"player": out.append("Ambush! You struck from behind: their first round is lost.")
		"enemy": out.append("Ambushed! You were caught holding still.")
	if br.boss != "":
		var b: Dictionary = Data.cards["bosses"].get(br.boss, {})
		out.append("Warlord — %s: %s" % [b.get("name", ""), b.get("text", "")])
	if int(br.opts.get("enemy_bonus", 0)) > 0:
		out.append("Danger %d: enemies +%d ATK." % [br.opts["enemy_bonus"], br.opts["enemy_bonus"]])
	if br.opts.get("infirmary", false):
		out.append("Infirmary: your first death will be saved.")
	return out


func _show_preview() -> void:
	busy = true
	_update_info()
	if not info.is_empty():
		threat = BattleRules.threat(Data, info["armies"], info["enemy"], info["opts"], 16)
	else:
		threat = {"label": "Even", "win": 0.5, "targets": {}, "deaths": 0.0}
	# Mark the cards the enemy will most likely hit.
	var hits: Array = []
	for uid in threat["targets"]:
		hits.append([int(threat["targets"][uid]), int(uid)])
	hits.sort_custom(func(a, b): return a[0] > b[0])
	var top := {}
	for h in hits.slice(0, 3):
		top[h[1]] = true
	for m in minis[0]:
		if top.has(int(br.fighter(0, m.index)["uid"])):
			m.set_mark("TARGET", Color(1, 0.6, 0.3))
	preview = PanelContainer.new()
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	preview.add_child(v)
	var col := {"Easy": UIKit.GREEN, "Even": UIKit.GOLD, "Deadly": UIKit.RED}
	v.add_child(UIKit.label("Threat: %s" % threat["label"], 30, col.get(threat["label"], UIKit.INK), HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.label("Wins in about %d%% of fights · expect to lose ~%.1f cards" % [int(threat["win"] * 100), threat["deaths"]], 16, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))
	for line in _modifiers():
		var l := UIKit.label("• " + line, 15, UIKit.DIM)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size = Vector2(560, 0)
		v.add_child(l)
	v.add_child(UIKit.label("Cards marked TARGET are the ones most likely to be hit.", 14, Color(1, 0.6, 0.3), HORIZONTAL_ALIGNMENT_CENTER))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 10)
	row.add_child(UIKit.button("Fight", _begin.bind(false), 22, Vector2(150, 56)))
	row.add_child(UIKit.button("Auto-resolve", _begin.bind(true), 20, Vector2(170, 56)))
	row.add_child(UIKit.button(_retreat_text(), _preview_retreat, 18, Vector2(190, 56)))
	v.add_child(row)
	add_child(preview)
	preview.reset_size()
	preview.position = Vector2((vp.x - preview.size.x) / 2.0, 395)
	if bool(Game.p["settings"].get("auto", false)) and threat["label"] == "Easy":
		get_tree().create_timer(0.8).timeout.connect(func():
			if is_instance_valid(preview):
				_begin(true))


func _begin(auto_: bool) -> void:
	if not is_instance_valid(preview):
		return
	preview.queue_free()
	auto = auto_
	_update_toggles()
	for m in minis[0]:
		m.set_mark("")
	busy = false
	_next_round()


func _preview_retreat() -> void:
	if is_instance_valid(preview):
		preview.queue_free()
	busy = false
	br.start_round()
	_on_retreat()


func _toggle_speed() -> void:
	speed = 2.0 if speed < 1.5 else 1.0
	Game.p["settings"]["speed"] = int(speed)
	_update_toggles()


func _toggle_auto() -> void:
	auto = not auto
	_update_toggles()
	if auto and not busy and not br.is_over() and not is_instance_valid(preview):
		_auto_round()


func _update_toggles() -> void:
	speed_btn.text = "Speed %d×" % int(speed)
	auto_btn.text = "Auto: %s" % ("on" if auto else "off")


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
	var pre := br.start_round()
	selected = []
	round_label.text = "Round %d / %d" % [br.round_no, BattleRules.MAX_ROUNDS]
	_refresh_minis()
	if not pre.is_empty():
		busy = true
		await _play(pre)
		busy = false
		if br.is_over():
			_finish()
			return
	UIKit.clear(hand_box)
	hand_views = []
	var s := 2.1
	var views: Array = []
	var w := -14.0
	for k in br.hand.size():
		var fi: int = br.hand[k]
		var f := br.fighter(0, fi)
		var card: Dictionary = f["src"] if f.has("src") else {"t": f["t"], "n": f["n"], "lead": f["lead"], "sc": 0}
		var v: CardView = CardView.new().setup(card, s)
		v.set_stats(int(f["hp"]), int(f["max"]), int(f["atk"]) + int(br.sides[0]["rally"]))
		v.set_meta("fi", fi)
		v.tapped.connect(_on_hand)
		views.append(v)
		w += v.size.x + 14.0
	var x := (vp.x - w) / 2.0
	for k in views.size():
		var v: CardView = views[k]
		var y := vp.y - 12.0 - v.size.y
		v.set_meta("y", y)
		v.position = Vector2(x, y + 40)
		x += v.size.x + 14.0
		hand_box.add_child(v)
		hand_views.append(v)
		v.modulate.a = 0.0
		var tw := create_tween()
		tw.tween_interval(k * 0.08 / speed)
		tw.tween_property(v, "modulate:a", 1.0, 0.15 / speed)
		tw.parallel().tween_property(v, "position:y", y, 0.2 / speed).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var lines: Array = []
	for it in br.intents:
		var ef := br.fighter(1, it["i"])
		var pf := br.fighter(0, it["target"])
		var ab := String(ef["ab"])
		if br.cancelled.has(int(it["i"])):
			minis[1][it["i"]].set_mark("CAUGHT", UIKit.BLUE)
			continue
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
		target = -1
		for it in br.intents:
			if not br.cancelled.has(int(it["i"])):
				target = int(it["i"])
				break
		if target < 0 and not br.alive(1).is_empty():
			target = br.alive(1)[0]
	_show_target()
	_update_info()
	if auto:
		_auto_round()


func _auto_round() -> void:
	await get_tree().create_timer(0.35 / speed).timeout
	if not auto or busy or br.is_over() or not is_inside_tree():
		return
	selected = []
	for p in BattleRules.greedy_plays(br):
		selected.append(int(p["i"]))
		target = int(p["target"]) if int(p["target"]) >= 0 else target
	if br.has_leader(0) and not br.sides[0]["cmd_used"] and br.round_no == 1:
		await _on_command()
	if not br.is_over():
		_on_fight()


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
			if int(it["i"]) == m.index and not br.cancelled.has(m.index):
				is_intent = true
		if m.index == target:
			m.set_outline(UIKit.GOLD, 4)
		elif is_intent:
			m.set_outline(UIKit.RED, 3)
		else:
			m.reset_outline()


func _update_info() -> void:
	var txt := "Play %d card%s, then FIGHT.\nTap an enemy to aim." % [br.plays_allowed(), "s" if br.plays_allowed() > 1 else ""]
	if not br.is_led(0):
		txt += "\nNo leader: cards may hesitate."
	elif not br.has_leader(0):
		txt += "\nAn acting leader holds the line (no command)."
	if br.sides[0]["block"] > 0:
		txt += "\nBlock: %d" % br.sides[0]["block"]
	for m in _modifiers():
		txt += "\n" + String(m).get_slice(":", 0)
	info_label.text = txt
	var li := br.leader_index(0)
	if li >= 0 and not br.sides[0]["cmd_used"]:
		var ld := Data.leader_def(br.fighter(0, li)["lab"])
		cmd_btn.text = "Leader: " + String(ld.get("name", "Command"))
		cmd_btn.tooltip_text = ld.get("text", "")
		cmd_btn.disabled = busy
	else:
		cmd_btn.text = "No leader" if li < 0 else "Command used"
		cmd_btn.disabled = true
	fight_btn.disabled = busy or selected.is_empty()
	fight_btn.text = "FIGHT!" if not selected.is_empty() else "Pick a card"
	if selected.size() == 2:
		var cb := br.combo_for(selected[0], selected[1])
		if not cb.is_empty():
			fight_btn.text = "COMBO!"
			intent_label.text = "Combo ready: %s (+%d)" % [cb["name"], int(cb.get("bonus", 0))]
	retreat_btn.disabled = busy


func _on_hand(v: CardView) -> void:
	if busy:
		return
	var fi: int = v.get_meta("fi")
	UIKit.sfx("flip", -10.0)
	if selected.has(fi):
		selected.erase(fi)
		v.set_selected(false)
		create_tween().tween_property(v, "position:y", float(v.get_meta("y")), 0.1)
	else:
		if selected.size() >= br.plays_allowed():
			var old: int = selected.pop_front()
			for hv in hand_views:
				if hv.get_meta("fi") == old:
					hv.set_selected(false)
					create_tween().tween_property(hv, "position:y", float(hv.get_meta("y")), 0.1)
		selected.append(fi)
		v.set_selected(true)
		create_tween().tween_property(v, "position:y", float(v.get_meta("y")) - 20.0, 0.1)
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
	tw.tween_property(m, "position:y", y + (-12.0 if up else 12.0), 0.08 / speed)
	tw.tween_callback(m.set_frame.bind(5))
	tw.tween_property(m, "position:y", y, 0.12 / speed)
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


func _say(text: String, col: Color) -> void:
	log_label.text = text
	log_label.add_theme_color_override("font_color", col)


func _play(events: Array) -> void:
	for ev in events:
		var dt := 0.3
		match ev["e"]:
			"play":
				var f := br.fighter(ev["side"], ev["i"])
				var who := "Your" if ev["side"] == 0 else "Enemy"
				_say("%s %s: %s" % [who, f["n"] if ev["side"] == 0 else Data.type_def(f["t"])["name"], String(ev["ab"]).to_upper()], UIKit.INK if ev["side"] == 0 else Color(1, 0.6, 0.55))
				_bounce(_mini(ev["side"], ev["i"]), ev["side"] == 0)
				UIKit.sfx("whoosh", -10.0)
				for hv in hand_views:
					if ev["side"] == 0 and hv.get_meta("fi") == ev["i"]:
						var tw := create_tween()
						tw.tween_property(hv, "scale", Vector2(1.12, 1.12), 0.1)
						tw.tween_property(hv, "scale", Vector2.ONE, 0.15)
				dt = 0.4
			"command":
				var ld := Data.leader_def(ev["ab"])
				_say("%s leader: %s!" % ["Your" if ev["side"] == 0 else "Enemy", ld.get("name", "")], UIKit.GOLD)
				_bounce(_mini(ev["side"], ev["i"]), ev["side"] == 0)
				UIKit.sfx("horn", -8.0)
				dt = 0.6
			"combo":
				_say("COMBO — %s! +%d" % [ev["name"], ev["n"]], UIKit.GOLD)
				UIKit.sfx("stamp")
				UIKit.buzz(40)
				dt = 0.6
			"ambush":
				_say("Ambush! Your army struck from behind." if ev["side"] == 0 else "Ambushed! The enemy hits first.", UIKit.GOLD if ev["side"] == 0 else UIKit.RED)
				UIKit.sfx("drum")
				dt = 0.7
			"boss":
				var b: Dictionary = Data.cards["bosses"].get(ev["rule"], {})
				_say("Warlord's %s!" % b.get("name", ""), Color(0.9, 0.4, 0.9))
				dt = 0.35
			"saved":
				_float(_mini(ev["side"], ev["i"]), "saved!", UIKit.GREEN)
				_say("The infirmary's surgeon pulls %s back from the brink!" % br.fighter(ev["side"], ev["i"])["n"], UIKit.GREEN)
				UIKit.sfx("chime")
				dt = 0.7
			"slip":
				_say("Cowards to a soldier: they slip away without a scratch.", UIKit.DIM)
			"dmg":
				var m := _mini(ev["side"], ev["i"])
				var f := br.fighter(ev["side"], ev["i"])
				m.set_hp(int(f["hp"]) if f["alive"] else 0, int(f["max"]))
				if int(ev["n"]) > 0:
					_float(m, "-%d" % ev["n"], UIKit.RED)
					_shake(m)
					UIKit.sfx("hit", -6.0 if ev["n"] > 1 else -14.0)
				if int(ev["blocked"]) > 0:
					_float(m, "blocked %d" % ev["blocked"], UIKit.BLUE)
				dt = 0.09 if ev["n"] <= 1 else 0.22
			"death":
				var m := _mini(ev["side"], ev["i"])
				m.kill()
				var f := br.fighter(ev["side"], ev["i"])
				UIKit.sfx("death", -4.0 if ev["side"] == 0 else -10.0)
				if ev["side"] == 0:
					_say("%s has fallen." % f["n"], UIKit.RED)
					UIKit.buzz(70)
				dt = 0.35
			"heal":
				var m := _mini(ev["side"], ev["i"])
				var f := br.fighter(ev["side"], ev["i"])
				m.set_hp(int(f["hp"]), int(f["max"]))
				_float(m, "+%d" % ev["n"], UIKit.GREEN)
			"block":
				_say("%s raise shields: block %d" % ["You" if ev["side"] == 0 else "They", ev["n"]], UIKit.BLUE)
			"fizzle":
				_float(_mini(ev["side"], ev["i"]), "hesitates!", UIKit.DIM)
				_say("No one to follow... it hesitates.", UIKit.DIM)
				dt = 0.45
			"cancel":
				_mini(ev["side"], ev["i"]).set_mark("STUNNED", UIKit.BLUE)
			"buff":
				_say("%s +%d ATK" % ["Your army:" if ev["side"] == 0 else "Enemy:", ev["n"]], UIKit.GOLD)
			"armor":
				_float(_mini(ev["side"], ev["i"]), "armour!", UIKit.BLUE)
			"skirmish":
				_say("The lines clash!" if ev["side"] == 0 else "They push back!", UIKit.INK)
				dt = 0.25
			"result":
				dt = 0.1
		await get_tree().create_timer(dt / speed).timeout


func _finish() -> void:
	var out := br.outcome()
	var panel := PanelContainer.new()
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	panel.add_child(v)
	var head := {"win": "VICTORY", "rout_enemy": "THE ENEMY ROUTS", "rout_player": "YOUR LINE BREAKS", "retreat": "RETREAT", "loss": "DESTROYED"}
	var good := br.player_won()
	UIKit.sfx("victory" if good else "defeat")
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
	if not out.get("combos", []).is_empty():
		v.add_child(UIKit.label("Combos: " + ", ".join(out["combos"]), 16, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	if not out.get("capturable", []).is_empty():
		v.add_child(UIKit.label("A crushing win: survivors offer to surrender.", 16, UIKit.GREEN, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(UIKit.button("Continue", func(): finished.emit(out), 24, Vector2(260, 64)))
	add_child(panel)
	panel.reset_size()
	panel.position = (vp - panel.size) / 2.0
	panel.scale = Vector2(0.8, 0.8)
	panel.pivot_offset = panel.size / 2.0
	create_tween().tween_property(panel, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
