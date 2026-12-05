class_name CommanderMode
extends Node
## [slice C] The commander mode (issue #45), behind ?slice=C: the army is the actor and the king commands it.
##   - The king stays at his post behind the lines, guarded (GUARD: less damage taken); he strikes only what reaches
##     him. No moving, aiming, attacking or dodging is needed (his own controls are not read in this mode).
##   - You select a battalion (tap it, or 1-3) and give it an order: Move (then tap the ground), Hold, Engage or
##     Reserve (back behind the king). One order every COOLDOWN seconds, shared; the HUD shows the target, the cooldown,
##     each battalion's active order and what it does (SliceHud).
##   - The view is the overhead tactical camera (the field from above, the whole fight in frame).
## On autopilot (the bots, the benchmark) a simple commander answers what the enemy does: it sends a free battalion at
## whatever flanks a box or comes for the king, and brings a box left out of the fight to it. (Engaging a holding box
## breaks its brace and screen, and pulling a shattered box back through the enemy loses it: the benchmark measured both.)
## Built on BattalionCtl (its states and moves) and the existing routes; the existing king controls stay the default.

const COOLDOWN := 4.0
const GUARD := 0.5       # the king's damage taken cut
const KING_REACH := 40.0  # he strikes what comes this close
const ORDERS := ["move", "hold", "engage", "reserve"]
const ORDER_TEXT := {"move": "Move: march to the point, then hold it", "hold": "Hold: stand and brace where it is",
	"engage": "Engage: break up and fight the nearest enemy", "reserve": "Reserve: fall back behind the king"}

var F: Node
var ctl: BattalionCtl
var cd := 0.0
var sel := -1
var arm_move := false     # Move picked: the next tap on the ground is its target
var issued: Array = []    # {t, bid, order, pt, why}
var post := Vector2.ZERO  # the king's post
var auto := false
var _idle := {}           # bid -> seconds standing idle with the enemy on the field
var _cam: Array = []      # the overhead view, eased: [target, dist, pitch]


static func attach(field: Node, c: BattalionCtl) -> CommanderMode:
	var cm := CommanderMode.new()
	cm.F = field
	cm.ctl = c
	cm.post = field.sim.pos[0]
	cm.auto = bool(field.autopilot) and OS.get_environment("SLICE_NOCMD") == ""  # (SLICE_NOCMD: the benchmark's no-orders control)
	field.sim.gen_guard = GUARD
	field.set_meta("commander", cm)
	field.add_child(cm)
	if not c.bats.is_empty():
		cm.sel = int(c.bats[0]["bid"])
	return cm


## The king's input in this mode (DeckField._battle_tick): back to his post, facing the fight, striking only what
## comes within his reach.
func king_input() -> Dictionary:
	var S = F.sim
	var kp: Vector2 = S.pos[0]
	var mv := Vector2.ZERO
	var aim := Vector2.ZERO
	var tap := false
	if OS.get_environment("SLICE_KING") == "follow":
		var inp: Dictionary = F._auto_input()  # (experiment: the autopilot king's walk, without his attacks)
		inp["tap_attack"] = S.nearest(kp, KING_REACH, 1) >= 0
		return inp
	var j: int = S.nearest(kp, KING_REACH, 1)
	if j >= 0:
		aim = (S.pos[j] - kp).normalized()
		tap = true
	elif kp.distance_to(post) > 8.0:
		mv = (post - kp).normalized()
	return {"move": mv, "aim": aim, "attack": false, "tap_attack": tap, "block": false, "dodge": false}


func ready_in() -> float:
	return cd


func can(bid: int, order: String) -> bool:
	var st: Dictionary = ctl.by_bid.get(bid, {})
	return cd <= 0.0 and not st.is_empty() and str(st["state"]) != "lost" and ORDERS.has(order) and F.state == "battle"


## Give battalion bid an order (pt: Move's target, sim px). False when it can't (the cooldown, a lost box).
func order(bid: int, kind: String, pt := Vector2.ZERO, why := "") -> bool:
	if not can(bid, kind):
		return false
	var st: Dictionary = ctl.by_bid[bid]
	st["cmd"] = true  # (a reinforce order no longer re-aims it)
	match kind:
		"move":
			st["route"] = [pt]
			st["end"] = "hold"
			st["state"] = BattalionCtl.ST_MARCH
			ctl._mode(st, "march")
		"hold":
			st["route"] = []
			st["end"] = "hold"
			st["state"] = BattalionCtl.ST_END
			ctl._mode(st, "hold")
		"engage":
			st["end"] = "engage"
			st["state"] = BattalionCtl.ST_END
			ctl._mode(st, "engage")
		"reserve":
			var back: Vector2 = post + Vector2(0.0, 40.0)
			st["route"] = [back]
			st["end"] = "hold"
			st["state"] = BattalionCtl.ST_MARCH
			ctl._mode(st, "march")
	st["order"] = kind
	st["order_pt"] = pt if kind == "move" else (post + Vector2(0.0, 40.0) if kind == "reserve" else ctl.anchor(st))
	cd = COOLDOWN
	issued.append({"t": snappedf(ctl.t, 0.1), "bid": bid, "order": kind, "pt": [snappedf(pt.x, 1.0), snappedf(pt.y, 1.0)], "why": why})
	ctl._log("order", st, {"order": kind})
	ctl.said.emit("%s: %s" % [st["name"], str(ORDER_TEXT[kind]).split(":")[0]], UIKit.GOLD)
	return true


## Once per controller tick: the cooldown, and on autopilot the commander's choice.
func tick(el: float) -> void:
	cd = maxf(0.0, cd - el)
	if not auto:
		return
	for st in ctl.bats:
		var bid := int(st["bid"])
		var idle := str(st["state"]) in [BattalionCtl.ST_END, BattalionCtl.ST_WAIT] and str(st.get("mode", "")) == "hold" and not bool(st["engaged"])
		_idle[bid] = float(_idle.get(bid, 0.0)) + el if idle else 0.0
	if cd > 0.0:
		return
	_decide()


func _free(except := -1) -> Array:
	return ctl.bats.filter(func(s): return int(s["bid"]) != except and str(s["state"]) not in ["lost", BattalionCtl.ST_RESERVE] and not bool(s["engaged"]) and int(s.get("live", s["n0"])) * 3 >= int(s["n0"]))


func _nearest_free(p: Vector2, except := -1) -> Dictionary:
	var best := {}
	var bd := INF
	for st in _free(except):
		var d := ctl.anchor(st).distance_to(p)
		if d < bd:
			bd = d
			best = st
	return best


## The autopilot commander: one order when the cooldown allows, the most urgent first.
func _decide() -> void:
	var S = F.sim
	# 1. the enemy comes for the king: the nearest free battalion meets it
	var j: int = S.nearest(post, 170.0, 1)
	if j >= 0:
		var st := _nearest_free(S.pos[j])
		if not st.is_empty() and order(int(st["bid"]), "move", S.pos[j], "threat to the king"):
			return
	# 2. a battalion is hit on a flank or the rear: a free one goes for the flanker
	for c in ctl.contacts:
		if str(c["arc"]) == "front":
			continue
		var e: Vector3 = ctl.efp[int(c["ci"])]
		var ep := Vector2(e.x, e.y)
		var st := _nearest_free(ep, int(c["bid"]))
		if not st.is_empty() and order(int(st["bid"]), "move", ep, "counter the flank"):
			return
	# 3. a battalion left out of the fight (no enemy coming at it) while the others fight: send it where they are
	var fights: Array = ctl.bats.filter(func(s): return bool(s["engaged"]) and str(s["state"]) != "lost")
	if not fights.is_empty():
		for st in ctl.bats:
			if float(_idle.get(int(st["bid"]), 0.0)) >= 4.0 and S.nearest(ctl.anchor(st), 220.0, 1) < 0:
				var to: Vector2 = ctl.anchor(fights[0])
				if order(int(st["bid"]), "move", to + (ctl.anchor(st) - to).limit_length(60.0), "left out of the fight"):
					_idle[int(st["bid"])] = 0.0
					return


# ------------------------------------------------------------------ the player's side: selection, the camera
func _process(_dt: float) -> void:
	if not is_instance_valid(F) or F.bctl != ctl:
		queue_free()
		return
	if F.quick or F.state != "battle":
		return
	# the overhead tactical camera: the fight from above, everything in frame
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	var S = F.sim
	for i in S.n:
		if S.alive[i] == 1:
			lo = lo.min(S.pos[i])
			hi = hi.max(S.pos[i])
	if lo.x == INF:
		return
	var r := Rect2(lo, hi - lo).grow(60.0)
	var c := r.get_center()
	var goal := BattleCamera.to3d(c)
	var span := maxf(r.size.x, r.size.y * 1.3) / BattleCamera.U
	var cam: BattleCamera = F.cam
	if _cam.is_empty():
		_cam = [cam.target, cam.dist, cam.pitch]  # (eased from where the field's camera was)
	var k := 1.0 - exp(-_dt * 3.0)
	_cam[0] = (_cam[0] as Vector3).lerp(goal, k)
	_cam[1] = lerpf(float(_cam[1]), clampf(span * 1.25, 20.0, 90.0), k)
	_cam[2] = lerpf(float(_cam[2]), deg_to_rad(68.0), k)
	# (set after the field's own camera each frame: this node is the field's child, so it runs after it)
	cam.target = _cam[0]
	cam.dist = float(_cam[1])
	cam.pitch = float(_cam[2])
	cam.yaw = 0.0
	cam.apply()
	if F.has_method("_place_overlay"):
		F._place_overlay()


func _unhandled_input(e: InputEvent) -> void:
	if F.quick or F.state != "battle":
		return
	if e is InputEventKey and e.pressed and not e.echo:
		var key := (e as InputEventKey).physical_keycode
		if key >= KEY_1 and key <= KEY_3:
			var k := int(key - KEY_1)
			if k < ctl.bats.size():
				sel = int(ctl.bats[k]["bid"])
				arm_move = false
				get_viewport().set_input_as_handled()
		elif key in [KEY_Q, KEY_W, KEY_E, KEY_R]:
			use({KEY_Q: "move", KEY_W: "hold", KEY_E: "engage", KEY_R: "reserve"}[key])
			get_viewport().set_input_as_handled()
		return
	var tap: bool = (e is InputEventMouseButton and e.pressed and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT) or (e is InputEventScreenTouch and e.pressed)
	if not tap:
		return
	var p: Vector2 = F.cam.ground_at(e.position)
	var hit := ctl.bat_at(p, 60.0)
	if arm_move and sel >= 0:
		if order(sel, "move", p):
			arm_move = false
		get_viewport().set_input_as_handled()
	elif hit >= 0:
		sel = hit
		get_viewport().set_input_as_handled()


## A button or key: Move arms the next tap; the rest act at once.
func use(kind: String) -> void:
	if sel < 0:
		return
	if kind == "move":
		arm_move = not arm_move and cd <= 0.0
		return
	arm_move = false
	order(sel, kind)
