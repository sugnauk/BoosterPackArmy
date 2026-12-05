class_name SliceHud
extends Control
## [slice B, C] The bonds and orders on screen (issues #48, #45): what each battalion has and why, drawn over the field.
##   On the field: a ring under every battalion: green while supported (a line to its source), blue while screened (a
##   line to its screen), a heavy front arc while braced, gold while in a pincer (a line to its partner). A bond that
##   turns off simply disappears with its line.
##   The list (top left): each battalion, its order, and one line per bond that is on, with its reason and effect.
##   C adds the command bar (bottom): the selected battalion, Move / Hold / Engage / Reserve with their keys, the
##   cooldown, and the Move target being picked.
## QuickBattle draws the same rings and lines on its dots (draw_on).

const C_SUP := Color(0.45, 0.95, 0.5)
const C_SCR := Color(0.45, 0.75, 1.0)
const C_BRACE := Color(0.95, 0.95, 0.9)
const C_FLANK := Color(1.0, 0.8, 0.25)

var F: Node
var ctl: BattalionCtl
var layer: CanvasLayer
var list: Label
var bar: HBoxContainer
var sel_lbl: Label
var cd_lbl: Label
var btns := {}
var _t := 0.0


static func attach(field: Node, c: BattalionCtl) -> SliceHud:
	var h := SliceHud.new()
	h.F = field
	h.ctl = c
	h.layer = CanvasLayer.new()
	h.layer.layer = 11
	field.add_child(h.layer)
	h.layer.add_child(h)
	return h


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var k := UIKit.screen_k()
	var pc := PanelContainer.new()
	pc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pc.position = Vector2(10, 110) * k
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.06, 0.08, 0.72)
	sb.set_corner_radius_all(int(6 * k))
	sb.set_content_margin_all(8 * k)
	pc.add_theme_stylebox_override("panel", sb)
	add_child(pc)
	list = UIKit.label("", 13, UIKit.INK)
	list.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pc.add_child(list)
	if ctl.slice.has("cmdr"):
		bar = HBoxContainer.new()
		bar.add_theme_constant_override("separation", int(6 * k))
		add_child(bar)
		sel_lbl = UIKit.label("", 15, UIKit.GOLD)
		sel_lbl.custom_minimum_size = Vector2(170, 0) * k
		bar.add_child(sel_lbl)
		for pair in [["move", "Q Move"], ["hold", "W Hold"], ["engage", "E Engage"], ["reserve", "R Reserve"]]:
			var b := UIKit.button(str(pair[1]), _use.bind(str(pair[0])), 15, Vector2(96, 46) * k)
			b.focus_mode = Control.FOCUS_NONE
			b.tooltip_text = str(CommanderMode.ORDER_TEXT[pair[0]])
			bar.add_child(b)
			btns[pair[0]] = b
		cd_lbl = UIKit.label("", 15, UIKit.INK)
		cd_lbl.custom_minimum_size = Vector2(150, 0) * k
		bar.add_child(cd_lbl)


func _use(kind: String) -> void:
	(ctl.slice["cmdr"] as CommanderMode).use(kind)


func _process(dt: float) -> void:
	if not is_instance_valid(F) or F.bctl != ctl:
		layer.queue_free()
		return
	visible = F.state == "battle"
	if not visible:
		return
	queue_redraw()
	_t -= dt
	if _t > 0.0:
		return
	_t = 0.15
	var bonds: LiveBonds = ctl.slice["bonds"]
	var cm: CommanderMode = ctl.slice.get("cmdr", null)
	var L: Array = ["BATTALIONS" + ("  (1-3 select)" if cm else "")]
	var k := 0
	for st in ctl.bats:
		k += 1
		var bid := int(st["bid"])
		var n := int(st.get("live", st["n0"]))
		var head := "%s%d. %s  %d/%d  %s" % ["> " if cm and cm.sel == bid else "", k, st["name"], n, int(st["n0"]), _order_text(st)]
		L.append(head)
		if str(st["state"]) == "lost":
			continue
		for w in bonds.why(bid):
			L.append("     " + str(w))
	list.text = "\n".join(L)
	if bar:
		var vs := get_viewport_rect().size
		bar.position = Vector2((vs.x - bar.size.x) * 0.5, vs.y - bar.size.y - 14.0)
		var sst: Dictionary = ctl.by_bid.get(cm.sel, {})
		sel_lbl.text = "%s" % (sst["name"] if not sst.is_empty() else "Select a battalion")
		cd_lbl.text = ("Tap the ground: Move target" if cm.arm_move else ("Orders ready" if cm.cd <= 0.0 else "Next order in %.1f s" % cm.cd))
		for o in btns:
			(btns[o] as Button).disabled = not cm.can(cm.sel, o)


func _order_text(st: Dictionary) -> String:
	var s := str(st["state"])
	if s == "lost":
		return "(lost)"
	var o := str(st.get("order", ""))
	var txt: String = {"move": "Move", "hold": "Hold", "reinforce": "Reinforce", "engage": "Engage", "reserve": "Reserve"}.get(o, "")
	var doing: String = {"wait": "waiting", "march": "marching", "contact": "fighting", "end": "fighting" if bool(st["engaged"]) else "holding", "brace": "bracing", "reserve": "in reserve"}.get(s, s)
	return "[%s: %s]" % [txt, doing] if txt != "" else "[%s]" % doing


func _draw() -> void:
	var cam: BattleCamera = F.cam
	draw_on(self, ctl, func(p: Vector2) -> Vector2: return cam.screen_of(p), cam.px_per_sim(cam.ground_at(get_viewport_rect().size * 0.5)))
	var cm: CommanderMode = ctl.slice.get("cmdr", null)
	if cm:
		var st: Dictionary = ctl.by_bid.get(cm.sel, {})
		if not st.is_empty() and str(st["state"]) != "lost":
			var c := cam.screen_of(ctl.anchor(st))
			draw_arc(c, 34.0, 0.0, TAU, 32, UIKit.GOLD, 3.0)
			if st.has("order_pt") and str(st.get("order", "")) in ["move", "reserve"]:
				var tp := cam.screen_of(st["order_pt"])
				draw_dashed_line(c, tp, Color(UIKit.GOLD, 0.8), 2.0, 8.0)
				draw_circle(tp, 6.0, UIKit.GOLD)


## The bonds as rings and lines on canvas item ci; to_screen maps a sim point, k is screen px per sim px.
static func draw_on(ci: CanvasItem, c: BattalionCtl, to_screen: Callable, k: float) -> void:
	if not c.slice.has("bonds"):
		return
	var bonds: LiveBonds = c.slice["bonds"]
	var r := clampf(46.0 * k, 10.0, 60.0)
	for e in bonds.view():
		var p: Vector2 = to_screen.call(e["pos"])
		ci.draw_arc(p, r, 0.0, TAU, 32, Color(0.1, 0.1, 0.12, 0.5), 4.0)
		var rk := 0
		for pair in [["support", C_SUP], ["screen", C_SCR], ["flank", C_FLANK]]:
			if e[pair[0]] == null:
				continue
			var q: Vector2 = to_screen.call(e[pair[0]])
			ci.draw_line(p, q, Color(pair[1], 0.55), 2.0)
			ci.draw_arc(p, r + rk * 5.0, 0.0, TAU, 32, pair[1], 2.5)
			rk += 1
		if bool(e["brace"]):
			var f: Vector2 = e["face"]
			var a := ((to_screen.call((e["pos"] as Vector2) + f * 30.0) as Vector2) - p).angle()
			ci.draw_arc(p, r + 3.0, a - 0.9, a + 0.9, 14, C_BRACE, 5.0)
