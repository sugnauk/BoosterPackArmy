class_name StyleBoard
extends CanvasLayer
## The war-epic style board (web preview ?demo=style): the palette, the type scale, buttons in every state, tabs and
## war standards, panels, chips, bars, banners, a tooltip and the cards, on one 1280x720 screen. It only uses UIKit, so
## it shows exactly what every screen gets.

const SW := [["Obsidian", UIKit.PANEL], ["Iron", Color(0.115, 0.1, 0.11)], ["Bronze", UIKit.EDGE], ["Ember gold", UIKit.GOLD],
	["Ember", UIKit.EMBER], ["Blood", UIKit.RED], ["Steel", UIKit.BLUE], ["Moss", UIKit.GREEN], ["Bone", UIKit.BONE],
	["Ink", UIKit.INK], ["Ash", UIKit.DIM]]


func _ready() -> void:
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(root)
	UIKit.key_art_backdrop(root, 0.72)
	var m := MarginContainer.new()
	m.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for k in ["left", "right", "top", "bottom"]:
		m.add_theme_constant_override("margin_" + k, 14)
	root.add_child(m)
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 12)
	m.add_child(cols)
	var a := VBoxContainer.new()
	a.add_theme_constant_override("separation", 6)
	a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	cols.add_child(a)
	var b := VBoxContainer.new()
	b.add_theme_constant_override("separation", 8)
	b.custom_minimum_size.x = 420
	cols.add_child(b)
	# ---- the banner title and the type scale
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", 14)
	a.add_child(head)
	var rb := UIKit.ribbon("WAR BANNER", 24)
	head.add_child(rb)
	head.add_child(UIKit.banner("BLACK STANDARD", 24))
	var ty := UIKit.framed("main", 12)
	a.add_child(ty)
	var tv := VBoxContainer.new()
	tv.add_theme_constant_override("separation", 0)
	ty.add_child(tv)
	var t1 := UIKit.title_label("WAVE 9: KINGDOM OF KUSH", 50, UIKit.GOLD)
	tv.add_child(t1)
	var tr := HBoxContainer.new()
	tr.add_theme_constant_override("separation", 18)
	tv.add_child(tr)
	tr.add_child(UIKit.title_label("Display 40", 40, UIKit.BONE))
	tr.add_child(UIKit.title_label("Display 28", 28, UIKit.RED))
	tr.add_child(UIKit.title_label("Display 22", 22, UIKit.BLUE))
	tv.add_child(UIKit.divider())
	var br := HBoxContainer.new()
	br.add_theme_constant_override("separation", 14)
	tv.add_child(br)
	br.add_child(UIKit.label("Body 20 bone", 20, UIKit.INK))
	var bl := UIKit.label("Bold 18 gold", 18, UIKit.GOLD)
	bl.add_theme_font_override("font", UIKit.font("bold"))
	br.add_child(bl)
	br.add_child(UIKit.label("Body 15 ash: secondary", 15, UIKit.DIM))
	br.add_child(UIKit.label("+12 gains", 15, UIKit.GREEN))
	# ---- palette
	var pal := HBoxContainer.new()
	pal.add_theme_constant_override("separation", 4)
	a.add_child(pal)
	for sw in SW:
		var c: Color = sw[1]
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 1)
		pal.add_child(v)
		var p := Panel.new()
		p.custom_minimum_size = Vector2(56, 30)
		p.add_theme_stylebox_override("panel", UIKit.box(Color(c, 1.0), Color(0.03, 0.02, 0.02), 2, 0, 0))
		v.add_child(p)
		v.add_child(UIKit.label(str(sw[0]), 11, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	# ---- buttons in every state
	var bp := UIKit.framed("dark", 10)
	a.add_child(bp)
	var grid := GridContainer.new()
	grid.columns = 5
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 6)
	bp.add_child(grid)
	for s in ["", "Normal", "Hover", "Pressed", "Disabled"]:
		grid.add_child(UIKit.label(s, 13, UIKit.DIM))
	for kind in ["normal", "primary", "danger", "good", "seal"]:
		grid.add_child(UIKit.label(kind.capitalize(), 14, UIKit.INK))
		for st in ["normal", "hover", "pressed", "disabled"]:
			var btn := UIKit.style(UIKit.button(kind.capitalize() if st != "disabled" else "Locked", func(): pass, 15, Vector2(116, 34)), kind)
			if st != "normal":
				btn.add_theme_stylebox_override("normal", btn.get_theme_stylebox(st))
				if st == "disabled":
					btn.disabled = true
			grid.add_child(btn)
	# ---- the big call to action, tabs, standards
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	a.add_child(row)
	var cta := UIKit.style(UIKit.button("START WAVE", func(): pass, 34, Vector2(250, 78)), "cta")
	row.add_child(cta)
	var tabs := VBoxContainer.new()
	tabs.add_theme_constant_override("separation", 6)
	row.add_child(tabs)
	var th := HBoxContainer.new()
	th.add_theme_constant_override("separation", 2)
	tabs.add_child(th)
	for i in 4:
		th.add_child(UIKit.style(UIKit.button(["Army", "Styles", "Camp", "Board"][i], func(): pass, 15, Vector2(84, 34)), "tab_on" if i == 0 else "tab"))
	var sh := HBoxContainer.new()
	sh.add_theme_constant_override("separation", 4)
	tabs.add_child(sh)
	for i in 4:
		sh.add_child(UIKit.style(UIKit.button(["King", "Heroes", "Armoury", "Records"][i], func(): pass, 15, Vector2(84, 44)), "std_on" if i == 1 else "std"))
	# ---- right column: panels, chips, bars, tooltip, cards
	var pr := HBoxContainer.new()
	pr.add_theme_constant_override("separation", 6)
	b.add_child(pr)
	for k in ["main", "dark", "parch"]:
		var p := UIKit.framed(k, 12)
		p.custom_minimum_size = Vector2(134, 84)
		var l := UIKit.label("panel_" + k, 15, UIKit.INK_DARK if k == "parch" else UIKit.INK)
		if k == "parch":
			l.add_theme_constant_override("outline_size", 0)
		p.add_child(l)
		pr.add_child(p)
	var ch := HBoxContainer.new()
	ch.add_theme_constant_override("separation", 6)
	b.add_child(ch)
	ch.add_child(UIKit.chip("gold", "$27", 18, UIKit.GOLD))
	ch.add_child(UIKit.chip("crown", "Army 44", 18))
	ch.add_child(UIKit.chip("", "+$7 next wave", 16, UIKit.GREEN, "gold"))
	var bars := VBoxContainer.new()
	bars.add_theme_constant_override("separation", 4)
	b.add_child(bars)
	var i := 0
	for c in ["gold", "red", "blue", "green"]:
		var pb := UIKit.bar(c, 16)
		pb.value = 80 - i * 17
		bars.add_child(pb)
		i += 1
	var tip := UIKit.framed("main", 10)
	b.add_child(tip)
	var tl := RichTextLabel.new()
	tl.bbcode_enabled = true
	tl.fit_content = true
	tl.scroll_active = false
	tl.custom_minimum_size = Vector2(380, 0)
	tl.add_theme_font_size_override("normal_font_size", 15)
	tl.text = "[color=#f5b852]Tooltip: Persian Immortals[/color]\nEpic Brawler · 12 troops\n[color=#e0573f]ATK 9[/color]  [color=#8fbce8]HP 22[/color]  Drag to move it."
	tip.add_child(tl)
	var cards := HBoxContainer.new()
	cards.add_theme_constant_override("separation", 10)
	b.add_child(cards)
	var rids: Array = Data.deck_rec["units"].keys()
	var fids: Array = Data.deck_f.keys()
	var c1 := DeckCards.make(Data, "faction", str(fids[40]), 4, "epic")
	var c2 := DeckCards.make(Data, "recruit", str(rids[3]), 0, "rare")
	var uc := UnitCard.new().setup({"sid": 1, "card": c1, "troops": 12}, 0.92, 4, true, false)
	cards.add_child(uc)
	var uc2 := UnitCard.new().setup({"sid": 2, "card": c2, "troops": 6}, 0.92, 2, false, true)
	uc2.set_picked(true)
	cards.add_child(uc2)
	var cv := DeckCardView.new().setup(c1, 1.25, true)
	var holder := Control.new()
	holder.custom_minimum_size = cv.size if cv.size != Vector2.ZERO else Vector2(150, 140)
	holder.add_child(cv)
	cards.add_child(holder)
	UIKit.slam_in(rb, 0.3)
	UIKit.embers(root, 18, Rect2(0, 0, 1280, 120))
