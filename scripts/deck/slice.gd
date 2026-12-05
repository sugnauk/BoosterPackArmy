class_name Slice
extends RefCounted
## The vertical slice (issue #51): three ways to fight the same cards, behind a flag. Nothing changes without it.
##   A  the current game (the baseline): boxes of ten, the king fights as he always has.
##   B  small battalions from wave 1 (#44) with live positional bonds (#48): new cards go into 2-3 partial boxes (2-5
##      cards each, nothing seals), every box gets a default route and an order (move, hold or reinforce), and the boxes
##      screen, brace, support and flank together while they fight (LiveBonds), with indicators on the field.
##   C  B plus the commander (#45): an overhead view, the king stays at his post (guarded), and you give your
##      battalions orders in the fight (move, hold, engage, reserve) with a cooldown (CommanderMode).
## The flag: ?slice=A|B|C in the web URL, SLICE=A|B|C in the environment, or Slice.forced (tests, the benchmark).
## ?enc=front|flank|ranged (SLICE_ENC) starts a run straight on one of the slice's three encounters with the slice's ten
## cards (for playtests); &deploy=good|bad picks the prepared deployment (default: good). tests/slice_bench.tscn plays
## them all headless as quick battles and writes docs/slice_benchmark.md's numbers.

const MODES := ["A", "B", "C"]
static var forced := ""      # tests and the benchmark: "A", "B", "C", or "-" (off), over the env and the URL
static var forced_enc := ""
static var _web := "?"       # the URL's query, read once


static func _query() -> String:
	if _web == "?":
		_web = ""
		if OS.has_feature("web"):
			var q: Variant = JavaScriptBridge.eval("location.search", true)
			_web = str(q) if q != null else ""
	return _web


static func _param(key: String, env: String) -> String:
	var e := OS.get_environment(env)
	if e != "":
		return e
	var m := RegEx.create_from_string("[?&]%s=([A-Za-z]+)" % key).search(_query())
	return m.get_string(1) if m != null else ""


## The slice mode: "" (off: the game as it is), "A", "B" or "C".
static func mode() -> String:
	if forced != "":
		return "" if forced == "-" else forced
	var m := _param("slice", "SLICE").to_upper()
	return m if MODES.has(m) else ""


## Small battalions and live bonds (B and C).
static func small_boxes() -> bool:
	var m := mode()
	return m == "B" or m == "C"


## The commander mode (C).
static func commander() -> bool:
	return mode() == "C"


## The prepared deployment a slice encounter starts with: "good" (default) or "bad" (&deploy=bad).
static func deployment() -> String:
	return "bad" if _param("deploy", "SLICE_DEPLOY").to_lower() == "bad" else "good"


## The encounter to start a run on ("" for a normal run).
static func encounter() -> String:
	var e := forced_enc if forced_enc != "" else _param("enc", "SLICE_ENC").to_lower()
	return e if ENCOUNTERS.has(e) else ""


# ------------------------------------------------------------------ the slice's content (existing cards and stages)
## Ten existing Age I cards, three of them rare (mechanically distinct sidegrades: the chariots ride round, the
## Immortals stand back up). The same cards in every mode and encounter.
const DECK := [
	["shield_bearers", "uncommon"], ["spear_band", "common"], ["club_band", "common"], ["khopesh_warriors", "common"],
	["slingers", "common"], ["composite_bowmen", "uncommon"], ["immortals", "rare"], ["temple_drummers", "uncommon"],
	["war_chariot", "rare"], ["chariot_archers", "rare"]]
const TROOPS := 9  # every card at full strength
const VET := 2.2   # and seasoned (a mid-run army): DeckRun.fold's "vet"

## Three existing campaign stages: the army, its order of battle and its battlefield are the stage's own. mult scales the
## enemy's numbers (DeckRun.next_mult) so the baseline's good deployment is a close fight.
const ENCOUNTERS := {
	"front": {"stage": 10, "mult": 1.35, "name": "Front assault",
		"desc": "Neo-Babylonian spears and axes charge straight at your line."},
	"flank": {"stage": 17, "mult": 0.42, "name": "Flank threat",
		"desc": "Gallic horsemen ride round both ends while their warbands hold the centre."},
	"ranged": {"stage": 12, "mult": 1.05, "name": "Ranged and support",
		"desc": "The Greek coalition's archers and slingers shoot from behind a thin line of spears."},
}

## Deployments: for each encounter a good and a bad one. "one": the single box of the current game (A): its formation,
## its front-left plot and its cards in slot order (front row first, centre out). "boxes": the small battalions (B, C):
## name, formation, front-left plot, cards, route (plot units; [] holds), order (move, hold, reinforce: When <partner>
## engages, then to it) and end.
const LAYOUTS := {
	"front": {
		"good": {
			"one": {"form": "shield_wall", "at": [7, 0], "cards": ["shield_bearers", "spear_band", "club_band", "khopesh_warriors",
				"war_chariot", "composite_bowmen", "slingers", "immortals", "temple_drummers", "chariot_archers"]},
			"boxes": [
				{"name": "Shield Line", "form": "shield_wall", "at": [7, 0], "cards": ["shield_bearers", "spear_band", "club_band", "khopesh_warriors"], "order": "hold"},
				{"name": "Archers", "form": "skirmish", "at": [7, 4], "cards": ["composite_bowmen", "slingers", "immortals", "temple_drummers"], "order": "hold"},
				{"name": "Chariots", "form": "wedge", "at": [1, 0], "cards": ["war_chariot", "chariot_archers"], "order": "reinforce", "partner": 0}]},
		"bad": {
			"one": {"form": "shield_wall", "at": [7, 0], "cards": ["composite_bowmen", "slingers", "temple_drummers", "immortals",
				"chariot_archers", "war_chariot", "club_band", "shield_bearers", "spear_band", "khopesh_warriors"]},
			"boxes": [
				{"name": "Archers", "form": "column", "at": [17, 0], "cards": ["composite_bowmen", "slingers", "temple_drummers"], "order": "move", "route": [[18.0, -13.0]]},
				{"name": "Shield Line", "form": "column", "at": [0, 0], "cards": ["shield_bearers", "spear_band", "club_band", "khopesh_warriors"], "order": "move", "route": [[1.0, -13.0]]},
				{"name": "Chariots", "form": "column", "at": [9, 4], "cards": ["war_chariot", "chariot_archers", "immortals"], "order": "hold"}]},
	},
	"flank": {
		"good": {
			"one": {"form": "square", "at": [7, 0], "cards": ["shield_bearers", "spear_band", "club_band", "immortals", "khopesh_warriors",
				"composite_bowmen", "war_chariot", "slingers", "temple_drummers", "chariot_archers"]},
			"boxes": [
				{"name": "Left Square", "form": "square", "at": [1, 0], "cards": ["spear_band", "club_band", "composite_bowmen"], "order": "hold"},
				{"name": "Centre", "form": "shield_wall", "at": [7, 2], "cards": ["shield_bearers", "immortals", "slingers", "temple_drummers"], "order": "hold"},
				{"name": "Right Square", "form": "square", "at": [13, 0], "cards": ["khopesh_warriors", "war_chariot", "chariot_archers"], "order": "hold"}]},
		"bad": {
			"one": {"form": "wedge", "at": [7, 0], "cards": ["composite_bowmen", "slingers", "temple_drummers", "chariot_archers", "immortals",
				"shield_bearers", "spear_band", "club_band", "khopesh_warriors", "war_chariot"]},
			"boxes": [
				{"name": "Left Wing", "form": "skirmish", "at": [0, 0], "cards": ["composite_bowmen", "slingers", "temple_drummers"], "order": "hold"},
				{"name": "Main", "form": "wedge", "at": [7, 0], "cards": ["shield_bearers", "spear_band", "club_band", "khopesh_warriors"], "order": "move", "route": [[9.0, -13.0]]},
				{"name": "Right Wing", "form": "column", "at": [18, 0], "cards": ["immortals", "war_chariot", "chariot_archers"], "order": "move", "route": [[19.0, -13.0]]}]},
	},
	"ranged": {
		"good": {
			"one": {"form": "skirmish", "at": [7, 0], "cards": ["war_chariot", "shield_bearers", "club_band", "khopesh_warriors", "spear_band",
				"chariot_archers", "immortals", "composite_bowmen", "slingers", "temple_drummers"]},
			"boxes": [
				{"name": "Assault", "form": "skirmish", "at": [7, 0], "cards": ["shield_bearers", "club_band", "khopesh_warriors", "spear_band"], "order": "move", "route": [[9.0, -13.0]]},
				{"name": "Support", "form": "skirmish", "at": [7, 4], "cards": ["composite_bowmen", "slingers", "immortals", "temple_drummers"], "order": "reinforce", "partner": 0},
				{"name": "Riders", "form": "wedge", "at": [14, 0], "cards": ["war_chariot", "chariot_archers"], "order": "move", "route": [[19.0, -6.0], [14.0, -16.0]]}]},
		"bad": {
			"one": {"form": "shield_wall", "at": [7, 0], "cards": ["composite_bowmen", "slingers", "immortals", "temple_drummers", "chariot_archers",
				"shield_bearers", "spear_band", "club_band", "khopesh_warriors", "war_chariot"]},
			"boxes": [
				{"name": "Shield Line", "form": "shield_wall", "at": [7, 0], "cards": ["shield_bearers", "spear_band", "club_band", "khopesh_warriors"], "order": "hold"},
				{"name": "Archers", "form": "shield_wall", "at": [1, 4], "cards": ["composite_bowmen", "slingers", "temple_drummers"], "order": "hold"},
				{"name": "Riders", "form": "column", "at": [17, 4], "cards": ["war_chariot", "chariot_archers", "immortals"], "order": "hold"}]},
	},
}


## A run set up on encounter `enc` with the slice's cards in deployment `dep` (good or bad) for mode m (the current
## slice mode when ""): the stage, the enemy, the roster, the boxes, their routes and orders. Seeded by the run.
static func setup_run(run: DeckRun, enc: String, dep := "good", m := "") -> void:
	if m == "":
		m = mode()
	var E: Dictionary = ENCOUNTERS[enc]
	var st := int(E["stage"])
	run.start_hand = []
	run.pending = []
	run.pack = {}
	run.wave = st
	run.at_stage = st - 1
	run.wins = st - 1
	for k in range(1, st):
		run.conquered[k] = true
	run.next_mult = float(E["mult"]) * (float(OS.get_environment("SLICE_EK")) if OS.get_environment("SLICE_EK") != "" else 1.0)  # (tuning)
	run.last_field = {}
	run.stacks = []
	run.next_sid = 1
	run.board = DeckBoard.new(int(run.RUN["board"]["cols"]), int(run.RUN["board"]["rows"]))
	run.board.place_king()
	run.battalions = []
	run.next_bid = 1
	run.retinue = -1
	var was_manual := run.manual
	run.manual = true  # (the cards are laid out below, not auto-placed)
	var by_id := {}
	for d in DECK:
		var c := DeckCards.make(run.db, "recruit", str(d[0]), 0, str(d[1]))
		c["n"] = TROOPS
		c["vet"] = float(OS.get_environment("SLICE_VET")) if OS.get_environment("SLICE_VET") != "" else VET
		c["age"] = 1
		by_id[str(d[0])] = run.add_card(c)
	run.manual = was_manual
	var L: Dictionary = LAYOUTS[enc][dep]
	if m == "A" or m == "":
		var O: Dictionary = L["one"]
		var bid := run.new_battalion("Main", true)
		var b := run.battalion(bid)
		b["form"] = str(O["form"])
		b["at"] = [int(O["at"][0]), int(O["at"][1])]
		b["sealed"] = true
		var cells := Battalions.cells_of(run, bid)
		var k := 0
		for cid in O["cards"]:
			run.board.place[cells[k]] = int(by_id[cid])
			k += 1
		return
	var bids: Array = []
	for bx in L["boxes"]:
		var bid := run.new_battalion(str(bx["name"]), true)
		var b := run.battalion(bid)
		b["form"] = str(bx["form"])
		b["at"] = [int(bx["at"][0]), int(bx["at"][1])]
		b["sealed"] = false
		bids.append(bid)
		var cells := Battalions.cells_of(run, bid)
		var k := 0
		for cid in bx["cards"]:
			var t: Vector2i = Battalions.free_cell(run, bid, int(by_id[cid]))
			run.board.place[t if t.x >= 0 else cells[k]] = int(by_id[cid])
			k += 1
	for i in bids.size():
		var bx: Dictionary = L["boxes"][i]
		set_order(run, int(bids[i]), str(bx["order"]), bx.get("route", []), int(bids[int(bx.get("partner", 0))]))


## A battalion's order as the slice gives it (B, C), on the existing routes and triggers:
##   move:      march its route (the default route when none is drawn) and engage at its end;
##   hold:      no route: it stands, braces, and fights what comes to it;
##   reinforce: it waits until `partner` engages, then marches to that fight (re-aimed as it goes) and engages.
static func set_order(run: DeckRun, bid: int, order: String, route: Array = [], partner := -1) -> void:
	var b := run.battalion(bid)
	if b.is_empty():
		return
	b["order"] = order
	match order:
		"hold":
			b["route"] = []
			b["route_set"] = true
			run.set_trigger(bid, "now")
			run.set_end(bid, "hold")
		"reinforce":
			var p := partner if partner >= 0 and partner != bid else -1
			if p < 0:
				for o in run.battalions:
					if int(o["id"]) != bid and not Battalions.members(run, int(o["id"])).is_empty():
						p = int(o["id"])
						break
			b["partner"] = p
			var pa := Battalions.at_of(run, p)
			var R: Array = route if not route.is_empty() else ([[pa.x + 2.0, float(pa.y) - 4.0]] if pa.x >= 0 else Battalions.default_route(run, bid))
			run.set_route(bid, R)
			if p >= 0:
				run.set_trigger(bid, "engages", p)
			run.set_end(bid, "engage")
		_:
			run.set_route(bid, route if not route.is_empty() else Battalions.default_route(run, bid))
			run.set_trigger(bid, "now")
			run.set_end(bid, "engage")


# ------------------------------------------------------------------ B: small battalions from wave 1 (#44)
const SMALL_BOXES := 3   # how many small battalions a run keeps from wave 1
const SMALL_MAX := 5     # cards in one: a partial box, never sealed
const SMALL_NAMES := ["Vanguard", "Left Wing", "Right Wing"]


## [B, C] A new card joins the smallest of the run's small battalions (made as needed, up to SMALL_BOXES, the first in
## the centre and the wings either side), into its preferred row. Each gets a default order: the first holds, the
## others reinforce it. False when every box is full: it waits on the bench.
static func auto_place(run: DeckRun, sid: int) -> bool:
	if run.stack(sid).is_empty() or run.board.tile_of(sid) != Vector2i(-1, -1):
		return false
	var best := -1
	var bn := 1 << 30
	for b in run.battalions:
		var n := Battalions.members(run, int(b["id"])).size()
		if n < SMALL_MAX and n < bn:
			bn = n
			best = int(b["id"])
	if (best < 0 or bn > 0) and run.battalions.size() < mini(SMALL_BOXES, Battalions.slots(run)):
		var k := run.battalions.size()
		var S := Battalions.block_size()
		var c := run.board.cols / 2 - S.x / 2
		var step := S.x + int(Battalions.cfg()["block"]["gap"])
		var nb := Battalions.create(run, Vector2i(c + (((k + 1) / 2) * step * (1 if k % 2 == 1 else -1)), 0), str(SMALL_NAMES[k % SMALL_NAMES.size()]))
		if nb >= 0:
			best = nb
			set_order(run, nb, "hold" if k == 0 else "reinforce", [], int(run.battalions[0]["id"]))
	for b in run.battalions:
		if not b.has("order"):  # (the box a run opens with)
			var first := int(run.battalions[0]["id"])
			set_order(run, int(b["id"]), "hold" if int(b["id"]) == first else "reinforce", [], first)
	if best < 0:
		return false
	var t := Battalions.free_cell(run, best, sid)
	if t.x < 0:
		return false
	run.board.place[t] = sid
	return true


# ------------------------------------------------------------------ the fight
## The field's battalions were deployed (DeckField._deploy_lines): B and C add the live bonds and the reinforce
## orders; C the commander. The HUD shows them (SliceHud).
static func on_deploy(F: Node, ctl: BattalionCtl) -> void:
	if not small_boxes() or ctl == null or ctl.bats.is_empty():
		return
	var bonds := LiveBonds.new().setup(ctl)
	ctl.slice["bonds"] = bonds
	for st in ctl.bats:
		var b: Dictionary = F.run.battalion(int(st["bid"]))
		st["order"] = str(b.get("order", "move"))
		st["partner"] = int(b.get("partner", -1))
	if commander():
		var cm := CommanderMode.attach(F, ctl)
		ctl.slice["cmdr"] = cm
	if not F.quick:
		SliceHud.attach(F, ctl)


## Once per controller tick (BattalionCtl.tick, tick_hz): the bonds, the reinforce orders and the commander.
static func tick(ctl: BattalionCtl, el: float) -> void:
	for st in ctl.bats:
		if str(st.get("order", "")) == "reinforce" and str(st["state"]) == BattalionCtl.ST_MARCH and not bool(st.get("cmd", false)):
			# reinforce: march to where the partner fights, re-aimed every second as the fight moves
			st["re_t"] = float(st.get("re_t", 0.0)) - el
			if float(st["re_t"]) <= 0.0:
				st["re_t"] = 1.0
				var P: Dictionary = ctl.by_bid.get(int(st.get("partner", -1)), {})
				if not P.is_empty() and str(P["state"]) != "lost" and bool(P["ever"]):
					var pa := ctl.anchor(P)
					var a := ctl.anchor(st)
					var side := signf(a.x - pa.x) if absf(a.x - pa.x) > 1.0 else 1.0
					var goal := pa + Vector2(side * 70.0, -40.0)
					st["route"] = [goal]
					ctl._walk(st, [goal])
	if ctl.slice.has("bonds"):
		(ctl.slice["bonds"] as LiveBonds).tick(el)
	if ctl.slice.has("cmdr"):
		(ctl.slice["cmdr"] as CommanderMode).tick(el)


## What the slice adds to the battle's results (DeckField.results): who did the damage, the orders, the bonds.
static func results(F: Node) -> Dictionary:
	var S = F.sim
	if S == null:
		return {}
	var army := 0.0
	for si in S.squad_dealt:
		army += float(S.squad_dealt[si])
	var foes := 0
	for i in S.n:
		if S.team[i] == 1 and S.alive[i] == 1 and not (S.flags[i] & BattleSim.F_GONE):
			foes += 1
	var out := {"mode": mode(), "king_dealt": maxf(0.0, float(S.stats["dealt"]) - army), "army_dealt": army, "foes_left": foes,
		"foes0": int(F.enemy_soldiers), "mine0": int(S.start_soldiers),
		"king_hp": float(S.hp[0]) / maxf(1.0, float(S.mhp[0])), "commands": 0, "first_cmd": -1.0, "bonds": {}}
	var ctl: BattalionCtl = F.bctl
	if ctl != null:
		if ctl.slice.has("bonds"):
			out["bonds"] = (ctl.slice["bonds"] as LiveBonds).secs.duplicate()
		if ctl.slice.has("cmdr"):
			var cm: CommanderMode = ctl.slice["cmdr"]
			out["commands"] = cm.issued.size()
			out["first_cmd"] = float(cm.issued[0]["t"]) if not cm.issued.is_empty() else -1.0
			out["orders"] = cm.issued.duplicate(true)
		out["commands"] = int(out["commands"]) + ctl.events.filter(func(e): return str(e["kind"]) == "command").size()
	return out
