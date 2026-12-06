class_name Battalions
extends RefCounted
## Battalions as boxes (docs/tactical_design_v2.md section 17, the box model). Units form squads (a card), squads form
## battalions (a box: exactly 10 slots in the shape of its formation, a line-up like a football team's: Shield Wall
## 5-5, Wedge 1-2-3-4, Horns 3-4-3, Column 2-2-2-2-2, Square 3-4-3, Skirmish 4-2-4; tactics.json "forms") and battalions
## form the army. You build one box at a time: new cards (packs, the shop) go into the active box; once it holds 10 it
## seals and the next box opens. Sealed boxes stay editable (rearrange, swap, upgrade, a new formation) but stay full.
##
## On the deployment board a box is its formation's plots ("at" is the front-left plot of their bounding block; the
## first grid row is the front rank, the last the rear, any between the middle). Membership is where a card stands: a card on a plot inside a box's block is in that box, so the board stays
## the one container (saves, the tally's adjacency and the field's spawn all read it). Adjacency synergies and row
## combos never reach across boxes (reach). With one box the battle runs as it always has; from two boxes on, each box
## is one block on the field with a route and a trigger (BattalionCtl, BattlePlanner).
##
## Routes are stored in plot units: [x, y] with x the board column and y the board row (0 = your front row; negative
## rows run toward the enemy, about -13 is their front line). DeckField turns them into sim px (route_px).

static var _cfg := {}


## tactics.json (tools/build_tactics.py), read once.
static func cfg() -> Dictionary:
	if _cfg.is_empty():
		var f := FileAccess.open("res://data/deck/tactics.json", FileAccess.READ)
		if f:
			var d: Variant = JSON.parse_string(f.get_as_text())
			if d is Dictionary:
				_cfg = d
	return _cfg


## How many boxes you may field: 3, one more as your troops reach ages III, VI and IX, at most 6.
static func slots(run: DeckRun) -> int:
	var S: Dictionary = cfg().get("slots", {"base": 3, "max": 6, "age_steps": []})
	var n := int(S["base"])
	for a in S.get("age_steps", []):
		if run.troop_age() >= int(a):
			n += 1
	return clampi(n, 1, int(S["max"]))


static func block_size() -> Vector2i:
	return Vector2i(int(cfg()["block"]["cols"]), int(cfg()["block"]["rows"]))


static var _shapes := {}


## Formation f's shape: {size: its bounding block, cells: its slots (front row first, centre out), rows: the row role of
## each grid row (front, middle, rear)}.
static func shape(f: String) -> Dictionary:
	if _shapes.has(f):
		return _shapes[f]
	var F: Dictionary = (cfg().get("forms", {}) as Dictionary).get(f, {})
	var G: Array = F.get("grid", ["XXXXX", "XXXXX"])
	var w := 0
	for row in G:
		w = maxi(w, str(row).length())
	var cells: Array = []
	var rows: Array = []
	for y in G.size():
		rows.append("front" if y == 0 else ("rear" if y == G.size() - 1 else "middle"))
		var xs: Array = []
		for x in str(G[y]).length():
			if str(G[y])[x] == "X":
				xs.append(x)
		xs.sort_custom(func(a, b): return absf(a - (w - 1) * 0.5) < absf(b - (w - 1) * 0.5) or (absf(a - (w - 1) * 0.5) == absf(b - (w - 1) * 0.5) and a < b))
		for x in xs:
			cells.append(Vector2i(x, y))
	var S := {"size": Vector2i(w, G.size()), "cells": cells, "rows": rows}
	_shapes[f] = S
	return S


## Box b's bounding block (its formation's).
static func size_of(b: Dictionary) -> Vector2i:
	return shape(form_of(b))["size"]


## What box b's formation does in battle (tactics.json "forms" fx): {speed, front_dr, side_k, no_flank, flank_k, ...}.
static func form_fx(b: Dictionary) -> Dictionary:
	return (cfg().get("forms", {}) as Dictionary).get(form_of(b), {}).get("fx", {})


static func min_cards() -> int:
	return int(cfg()["block"]["min"])


static func max_cards() -> int:
	return int(cfg()["block"]["max"])


static func row_names() -> Array:
	return cfg()["block"]["row_names"]


## The formations a box may take (tactics.json "forms"): Shield Wall, Wedge, Horns, Column, Square, Skirmish.
static func forms() -> Array:
	return (cfg().get("forms", {}) as Dictionary).get("order", ["line"])


## Box b's formation (an older box's line is a Shield Wall; an unknown one: the default).
static func form_of(b: Dictionary) -> String:
	var F: Dictionary = cfg().get("forms", {})
	var f := str(b.get("form", F.get("default", "shield_wall")))
	f = str((F.get("legacy", {}) as Dictionary).get(f, f))
	return f if F.has(f) else str(F.get("default", "shield_wall"))


## Where a company standing o (sim px) from its box's centre on the grid stands in the box's formation: the grid opened
## out across and in depth, a wedge's wings trailing back. Identity without the data.
static func form_off(b: Dictionary, o: Vector2) -> Vector2:
	var F: Dictionary = (cfg().get("forms", {}) as Dictionary).get(form_of(b), {})
	if F.is_empty():
		return o
	return Vector2(o.x * float(F["sx"]), o.y * float(F["sy"]) + absf(o.x) * float(F["sx"]) * float(F["trail"]))


## The inverse of form_off: the grid offset of a point standing o from the box's centre in its formation.
static func form_inv(b: Dictionary, o: Vector2) -> Vector2:
	var F: Dictionary = (cfg().get("forms", {}) as Dictionary).get(form_of(b), {})
	if F.is_empty():
		return o
	return Vector2(o.x / float(F["sx"]), (o.y - absf(o.x) * float(F["trail"])) / float(F["sy"]))


## Routes, triggers, the planner and Re-order are on (two or more boxes with cards).
static func multi(run: DeckRun) -> bool:
	if Slice.small_boxes():
		return run.battalions.any(func(b): return not members(run, int(b["id"])).is_empty())  # [slice B, C] from one box
	var n := 0
	for b in run.battalions:
		if not members(run, int(b["id"])).is_empty():
			n += 1
	return n >= int(cfg()["block"]["multi"])


## The slots of a box in formation f whose front-left plot is `at`, by row role: {front: [..], middle: [..], rear: [..]}
## (centre out in each row).
static func block_tiles(at: Vector2i, f: String) -> Dictionary:
	var out := {"front": [], "middle": [], "rear": []}
	var S := shape(f)
	for c in S["cells"]:
		(out[S["rows"][(c as Vector2i).y]] as Array).append(at + (c as Vector2i))
	return out


## Every slot of a box in formation f at `at`, front row first (centre out).
static func footprint(at: Vector2i, f: String) -> Array:
	var out: Array = []
	for c in shape(f)["cells"]:
		out.append(at + (c as Vector2i))
	return out


## Box bid's slots on the board (empty when it stands nowhere).
static func cells_of(run: DeckRun, bid: int) -> Array:
	var a := at_of(run, bid)
	return [] if a.x < 0 else footprint(a, form_of(run.battalion(bid)))


## Where box bid stands (its front-left plot), or (-1, -1) when it has none.
static func at_of(run: DeckRun, bid: int) -> Vector2i:
	var b := run.battalion(bid)
	if b.is_empty():
		return Vector2i(-1, -1)
	var a: Variant = b.get("at", null)
	if a is Array and (a as Array).size() == 2:
		return Vector2i(int(a[0]), int(a[1]))
	return Vector2i(-1, -1)


## The box with a slot on plot t (-1: none).
static func at_tile(run: DeckRun, t: Vector2i) -> int:
	for b in run.battalions:
		var a := at_of(run, int(b["id"]))
		if a.x >= 0 and Rect2i(a, size_of(b)).has_point(t) and (shape(form_of(b))["cells"] as Array).has(t - a):
			return int(b["id"])
	return -1


## The plots the planning camera frames: every box's block (the whole board before there is one).
static func plan_tiles(run: DeckRun) -> Array:
	var out: Array = []
	for b in run.battalions:
		out.append_array(cells_of(run, int(b["id"])))
	if out.is_empty():
		return run.board.tiles()
	return out


## Is plot t one the board shows: inside a box (every plot, on a free board).
static func on_board(run: DeckRun, t: Vector2i) -> bool:
	return run.free_board or run.battalions.is_empty() or at_tile(run, t) >= 0


## Why card sid can't go to plot t ("" when it can).
static func why_not(run: DeckRun, sid: int, t: Vector2i) -> String:
	if can_put(run, sid, t):
		return ""
	if at_tile(run, t) < 0:
		return "Cards stand in a box."
	return "A sealed box keeps at least %d cards: swap instead." % min_cards()


## Box bid's cards, front row first, centre out.
static func members(run: DeckRun, bid: int) -> Array:
	var out: Array = []
	for t in cells_of(run, bid):
		var sid := run.board.at(t)
		if sid >= 0 and not run.stack(sid).is_empty():
			out.append(sid)
	return out


## The row (front / middle / rear) card sid stands in, "" outside every box.
static func row_of(run: DeckRun, sid: int) -> String:
	var t := run.board.tile_of(sid)
	var bid := at_tile(run, t)
	if bid < 0:
		return ""
	return str(shape(form_of(run.battalion(bid)))["rows"][t.y - at_of(run, bid).y])


static func is_sealed(run: DeckRun, bid: int) -> bool:
	return bool(run.battalion(bid).get("sealed", false))


## The box being built (the first one not sealed), -1 when every box is sealed.
static func active(run: DeckRun) -> int:
	for b in run.battalions:
		if not bool(b.get("sealed", false)):
			return int(b["id"])
	return -1


## Can box bid's block stand with its corner at `at`: inside the board, off the king's plot, clear of other boxes and
## a plot apart from them.
static func can_place(run: DeckRun, bid: int, at: Vector2i, f := "") -> bool:
	var fm := f if f != "" else form_of(run.battalion(bid))
	var S: Vector2i = shape(fm)["size"]
	if not run.board.inside(at) or not run.board.inside(at + S - Vector2i.ONE):
		return false
	for t in footprint(at, fm):
		if not run.board.inside(t) or t == run.board.king:
			return false
	var g := int(cfg()["block"]["gap"])
	var me := Rect2i(at - Vector2i(g, g), S + Vector2i(g, g) * 2)
	for b in run.battalions:
		var o := int(b["id"])
		var oa := at_of(run, o)
		if o != bid and oa.x >= 0 and me.intersects(Rect2i(oa, size_of(b))):
			return false
	return true


## The free block position nearest plot `near` on one of the box lines (front line first), or (-1, -1).
static func find_spot(run: DeckRun, bid: int, near: Vector2i, f := "") -> Vector2i:
	var best := Vector2i(-1, -1)
	var bd := 1 << 30
	var fm := f if f != "" else form_of(run.battalion(bid))
	var S: Vector2i = shape(fm)["size"]
	var lines: Array = cfg()["block"]["lines"]
	for ly in lines:
		var y := int(ly)
		if y + S.y > run.board.rows:
			continue
		for x in run.board.cols - S.x + 1:
			var a := Vector2i(x, y)
			if not can_place(run, bid, a, fm):
				continue
			var d := absi(a.x - near.x) + absi(y - near.y) * 6
			if d < bd:
				bd = d
				best = a
	return best


## Move box bid's block (its cards move with it). False (nothing moves) when it can't go there.
static func place(run: DeckRun, bid: int, at: Vector2i) -> bool:
	var b := run.battalion(bid)
	if b.is_empty() or not can_place(run, bid, at):
		return false
	var old := at_of(run, bid)
	var cards := {}
	if old.x >= 0:
		for t in cells_of(run, bid):
			var sid := run.board.at(t)
			if sid >= 0:
				cards[t - old] = sid
				run.board.place.erase(t)
	# anyone standing where the block lands (a lone card) goes to the bench; the retinue to a free plot
	for t in footprint(at, form_of(b)):
		var o := run.board.at(t)
		if o >= 0:
			run.board.place.erase(t)
			if o == run.retinue:
				_put_free(run, o)
	for d in cards:
		run.board.place[at + (d as Vector2i)] = int(cards[d])
	b["at"] = [at.x, at.y]
	return true


## The board grew on its left or front side (its plots moved by d): the boxes and their routes move with them.
static func shift(run: DeckRun, d: Vector2i) -> void:
	if d == Vector2i.ZERO:
		return
	for b in run.battalions:
		var a := at_of(run, int(b["id"]))
		if a.x >= 0:
			b["at"] = [a.x + d.x, a.y + d.y]
		var R: Array = []
		for pt in b.get("route", []):
			R.append([float(pt[0]) + d.x, float(pt[1]) + d.y])
		b["route"] = R


static func _put_free(run: DeckRun, sid: int) -> void:
	var ft := _free_plot(run, run.board.king)
	if ft.x >= 0:
		run.board.place[ft] = sid


## The free plot outside every box nearest `near`.
static func _free_plot(run: DeckRun, near: Vector2i) -> Vector2i:
	var best := Vector2i(-1, -1)
	var bd := 1 << 30
	for tv in run.board.tiles():
		var t: Vector2i = tv
		if not run.board.is_free(t) or at_tile(run, t) >= 0:
			continue
		var d := DeckBoard.dist(t, near)
		if d < bd:
			bd = d
			best = t
	return best


# ------------------------------------------------------------------ the rules for moving cards
## May card sid go to plot t (DeckRun.place)? Only into a box (the retinue may stand anywhere off the boxes), and a
## sealed box never drops below min_cards: a card leaves one only by swapping with another.
static func can_put(run: DeckRun, sid: int, t: Vector2i) -> bool:
	if not run.board.inside(t):
		return false
	if run.free_board:
		return true
	var to := at_tile(run, t)
	if to < 0:
		return sid == run.retinue
	var from := at_tile(run, run.board.tile_of(sid))
	if from >= 0 and from != to and run.board.at(t) < 0 and is_sealed(run, from) and members(run, from).size() <= min_cards():
		return false
	return true


## May card sid go back to the bench (DeckRun.bench)? Not out of a sealed box at its minimum.
static func can_bench(run: DeckRun, sid: int) -> bool:
	if run.free_board:
		return true
	var from := at_tile(run, run.board.tile_of(sid))
	return from < 0 or not is_sealed(run, from) or members(run, from).size() > min_cards()


## Where a card wants to stand in a box: fighters in front, spears and shooters in the middle, shooters and supports
## at the rear (each falls back to the other rows).
static func row_pref(run: DeckRun, sid: int) -> Array:
	var c: Dictionary = run.stack(sid)["card"]
	match DeckCards.cat(run.db, c):
		"ranged":
			return ["middle", "rear", "front"]
		"support", "economy":
			return ["rear", "middle", "front"]
		"reach":
			return ["front", "middle", "rear"]
	return ["front", "middle", "rear"]


## The free plot of box bid card sid would take (its preferred row, centre out), or (-1, -1) when the box is full.
static func free_cell(run: DeckRun, bid: int, sid: int) -> Vector2i:
	var a := at_of(run, bid)
	if a.x < 0:
		return Vector2i(-1, -1)
	var T := block_tiles(a, form_of(run.battalion(bid)))
	for rk in row_pref(run, sid):
		for t in T[rk]:
			if run.board.is_free(t):
				return t
	return Vector2i(-1, -1)


## Box bid takes formation f: its slots take the new shape (where it stands if it fits, else the nearest free spot)
## and its cards keep their order, front rank first. False when it has nowhere to stand.
static func set_form(run: DeckRun, bid: int, f: String) -> bool:
	var b := run.battalion(bid)
	var F: Dictionary = cfg().get("forms", {})
	if b.is_empty() or not F.has(f) or (F.get("legacy", {}) as Dictionary).has(f):
		return false
	if form_of(b) == f and b.has("form"):
		return true
	var a := at_of(run, bid)
	if a.x < 0:
		b["form"] = f
		return true
	var sids := members(run, bid)
	var at := a
	if not can_place(run, bid, at, f):
		at = find_spot(run, bid, a, f)
		if at.x < 0:
			return false
	for t in cells_of(run, bid):
		run.board.place.erase(t)
	b["form"] = f
	b["at"] = [at.x, at.y]
	for t in footprint(at, f):
		var o := run.board.at(t)
		if o >= 0:
			run.board.place.erase(t)
			if o == run.retinue:
				_put_free(run, o)
	_lay(run, bid, sids)
	return true


## Put cards sids into box bid's free slots in order (front rank first); those that don't fit go to the bench.
static func _lay(run: DeckRun, bid: int, sids: Array) -> void:
	var cells := cells_of(run, bid)
	var k := 0
	for sid in sids:
		while k < cells.size() and not run.board.is_free(cells[k]):
			k += 1
		if k >= cells.size():
			run.board.bench(int(sid))
			continue
		run.board.place[cells[k]] = int(sid)
		k += 1


## Older saves (v2): 3 x 5 boxes become 10-slot ones in the formation nearest their old one (a line: a Shield Wall).
## Each keeps its first 10 cards (front row first); the rest go to the bench.
static func migrate_v3(run: DeckRun) -> void:
	var olds := {}
	for b in run.battalions:
		var bid := int(b["id"])
		var a := at_of(run, bid)
		var L: Array = []
		if a.x >= 0:
			for y in 3:
				for k in 5:
					var x: int = 2 + (((k + 1) / 2) * (1 if k % 2 == 1 else -1))
					var t := a + Vector2i(x, y)
					var sid := run.board.at(t)
					if sid >= 0 and not run.stack(sid).is_empty():
						L.append(sid)
					run.board.place.erase(t)
		olds[bid] = L
		b["form"] = form_of(b)
	for b in run.battalions:
		var bid := int(b["id"])
		var a := at_of(run, bid)
		if a.x >= 0 and not can_place(run, bid, a):
			var na := find_spot(run, bid, a)
			b["at"] = [na.x, na.y] if na.x >= 0 else null
		var L: Array = olds[bid]
		for sid in L.slice(max_cards()):
			run.board.bench(int(sid))
		if at_of(run, bid).x >= 0:
			_lay(run, bid, L.slice(0, max_cards()))
		else:
			for sid in L:
				run.board.bench(int(sid))
		b["sealed"] = members(run, bid).size() >= min_cards()
	ensure_active(run)


## A new card joins the active box (the first box is made if there is none). False when there is no room: it waits
## on the bench until you seal the box and the next one opens.
static func auto_place(run: DeckRun, sid: int) -> bool:
	if run.stack(sid).is_empty() or run.board.tile_of(sid) != Vector2i(-1, -1):
		return false
	if Slice.small_boxes() and not run.free_board:
		return Slice.auto_place(run, sid)  # [slice B, C] small partial battalions from wave 1, never sealed
	ensure_active(run)
	var bid := active(run)
	if bid < 0:
		return false
	var t := free_cell(run, bid, sid)
	if t.x < 0:
		return false
	run.board.place[t] = sid
	if members(run, bid).size() >= max_cards():
		seal(run, bid)  # full: it seals and the next box opens
	return true


## A run always has a box to build: the first one stands at the front centre. Once every box is sealed, a box slot
## gained since (your troops reached Age III, VI or IX) opens the next box beside the others.
static func ensure_active(run: DeckRun) -> void:
	if run.free_board:
		return
	if run.battalions.is_empty():
		create(run, Vector2i(run.board.cols / 2 - block_size().x / 2, 0))
	elif not Slice.small_boxes() and active(run) < 0 and run.battalions.size() < slots(run):
		create(run, _next_spot_near(run))


## The troop age at which the next box slot opens (0: none left).
static func next_slot_age(run: DeckRun) -> int:
	var S: Dictionary = cfg().get("slots", {})
	if slots(run) >= int(S.get("max", 6)):
		return 0
	for a in S.get("age_steps", []):
		if run.troop_age() < int(a):
			return int(a)
	return 0


## Seal box bid (it holds at least min_cards): it is done, and the next box opens beside it while slots remain.
## Returns the new box's id (0 when sealed with no slot left for another, -1 when it can't be sealed).
static func seal(run: DeckRun, bid: int) -> int:
	var b := run.battalion(bid)
	if b.is_empty() or bool(b.get("sealed", false)) or members(run, bid).size() < min_cards():
		return -1
	b["sealed"] = true
	if active(run) >= 0 or run.battalions.size() >= slots(run):
		return 0
	var nb := create(run, _next_spot_near(run))
	return maxi(0, nb)


## Next box to the right of the last one, then the left, then the second line.
static func _next_spot_near(run: DeckRun) -> Vector2i:
	var S := block_size()
	var c := run.board.cols / 2 - S.x / 2
	var k := run.battalions.size()  # (boxes stand a widest formation apart)
	var step := S.x + int(cfg()["block"]["gap"])
	return Vector2i(c + (((k + 1) / 2) * step * (1 if k % 2 == 1 else -1)), 0)


## A new empty box with its block at the free spot nearest `near` (-1 when there is no slot or no room).
static func create(run: DeckRun, near: Vector2i, nm := "") -> int:
	if run.battalions.size() >= slots(run):
		return -1
	var bid := run.new_battalion(nm if nm != "" else _name(run), true)
	var a := find_spot(run, bid, near)
	if a.x < 0:
		run.remove_battalion(bid)
		return -1
	run.battalion(bid)["at"] = [a.x, a.y]
	run.battalion(bid)["route"] = []
	run.battalion(bid)["end"] = str(cfg()["route"]["default_end"])
	return bid


const NAMES := ["Vanguard", "Main", "Left Wing", "Right Wing", "Rearguard", "Reserve", "Second Line", "Guard"]


static func _name(run: DeckRun) -> String:
	var used := {}
	for b in run.battalions:
		used[str(b["name"])] = true
	for nm in NAMES:
		if not used.has(nm):
			return nm
	return "Battalion %d" % run.next_bid


## Disband box bid: its cards go back to the bench (the last box is never removed: you always have one to build).
static func remove(run: DeckRun, bid: int) -> void:
	for sid in members(run, bid):
		run.board.bench(int(sid))
	run.remove_battalion(bid)


## Card sid leads the king's retinue (or -1: the king leads alone). The retinue marches with the king, not in a box: it
## steps out of its box (when the box can spare it) to the free plot nearest the king.
static func set_retinue(run: DeckRun, sid: int) -> bool:
	if sid < 0:
		run.retinue = -1
		return true
	if at_tile(run, run.board.tile_of(sid)) >= 0 and not can_bench(run, sid):
		return false
	run.retinue = sid
	if at_tile(run, run.board.tile_of(sid)) >= 0 or run.board.tile_of(sid) == Vector2i(-1, -1):
		run.board.bench(sid)
		_put_free(run, sid)
	return true


## Before a battle: every box in place, cards outside every box back on the bench (the field takes boxes only; the
## retinue stays with the king). An army without boxes (an older run, a bot) is organised for you. True when the board
## changed.
static func prepare(run: DeckRun) -> bool:
	if run.free_board:
		return false
	var before := run.board.place.duplicate()
	var boxed := run.battalions.any(func(b): return not members(run, int(b["id"])).is_empty())
	if not boxed and run.deployed().any(func(d): return int(d["sid"]) != run.retinue_sid()):
		organize(run)  # an army standing outside every box: box it
	ensure_active(run)
	var ret := run.retinue_sid()
	for t in run.board.place.keys():
		var sid := int(run.board.place[t])
		if sid != ret and at_tile(run, t) < 0:
			run.board.place.erase(t)
	if multi(run):
		for b in run.battalions:
			if (b["route"] as Array).is_empty() and not bool(b.get("route_set", false)) and not members(run, int(b["id"])).is_empty():
				b["route"] = default_route(run, int(b["id"]))
	return before != run.board.place


## Box the army for you (bots, older saves, the Auto button): the strongest cards first, 10 to a box, each box laid out
## by role (fighters in front, spears and shooters in the middle, shooters and supports at the rear). Boxes with 10 or
## more are sealed; the last one stays open while slots remain. from_bench: take every card, not only those deployed.
## Cards that don't fit stay on the bench. Keeps the retinue.
static func organize(run: DeckRun, from_bench := false) -> void:
	var ret := run.retinue_sid()
	var pool: Array = []
	var dep := run.deployed()
	if dep.is_empty() or from_bench:
		for s in run.stacks:
			if int(s["troops"]) > 0:
				pool.append({"sid": s["sid"], "card": s["card"], "troops": s["troops"]})
	else:
		pool = dep
	pool = pool.filter(func(d): return int(d["sid"]) != ret)
	pool.sort_custom(func(a, b): return int(a["troops"]) * float(DeckCards.stats(run.db, a["card"])["hp"]) > int(b["troops"]) * float(DeckCards.stats(run.db, b["card"])["hp"]))
	var keep := {}
	for b in run.battalions:
		keep[int(b["id"])] = b
	for b in run.battalions.duplicate():
		remove(run, int(b["id"]))
	for s in run.stacks:
		if int(s["sid"]) != ret:
			run.board.bench(int(s["sid"]))
	var cap := max_cards()
	var k := 0
	while k < pool.size():
		var bid := create(run, _next_spot_near(run))
		if bid < 0:
			break
		var chunk: Array = pool.slice(k, k + cap)
		k += cap
		# the box's shape: by role, so its rows fill the way a player would
		for d in chunk:
			var t := free_cell(run, bid, int(d["sid"]))
			if t.x >= 0:
				run.board.place[t] = int(d["sid"])
		if members(run, bid).size() >= min_cards() and (k < pool.size() or run.battalions.size() < slots(run)):
			run.battalion(bid)["sealed"] = true
	if run.battalions.is_empty():
		ensure_active(run)
	elif active(run) < 0 and run.battalions.size() < slots(run):
		create(run, _next_spot_near(run))
	# keep the names, routes and triggers of the boxes that were there before, by position in the list
	var olds: Array = keep.values()
	for i in mini(olds.size(), run.battalions.size()):
		var o: Dictionary = olds[i]
		var b: Dictionary = run.battalions[i]
		for key in ["name", "trigger", "end", "reserve"]:
			if o.has(key):
				b[key] = o[key]
	for b in run.battalions:
		if multi(run):
			b["route"] = default_route(run, int(b["id"]))


## A box's route if you draw none: shooters walk up into range, the rest march straight at the enemy line; a box on
## the second line follows the first (plot units; see the header).
static func default_route(run: DeckRun, bid: int) -> Array:
	var at := at_of(run, bid)
	if at.x < 0:
		return []
	var cx := at.x + (size_of(run.battalion(bid)).x - 1) * 0.5
	var sids := members(run, bid)
	if sids.is_empty():
		return []
	var shoot := 0
	for sid in sids:
		if DeckCards.cat(run.db, run.stack(int(sid))["card"]) == "ranged":
			shoot += 1
	if shoot * 3 > sids.size() * 2:
		return [[cx, -5.0]]
	return [[cx, -13.0]]


## A plot-unit point in sim px on map m.
static func route_px(m: DeckMap, pt: Variant) -> Vector2:
	var x := float(pt[0]) if pt is Array else float(pt.x)
	var y := float(pt[1]) if pt is Array else float(pt.y)
	return Vector2(m.col_x(x), m.row_y(y))


## A sim px point in plot units (the inverse of route_px).
static func plot_of(m: DeckMap, p: Vector2) -> Vector2:
	return Vector2(p.x / m.colw - m.margin - 0.5 + m.c_min, (p.y - m.field_px) / m.rowh - 0.5)


## The centre of box bid's block in sim px (its anchor before the battle).
static func centre_px(run: DeckRun, m: DeckMap, bid: int) -> Vector2:
	var at := at_of(run, bid)
	var S := size_of(run.battalion(bid))
	return route_px(m, [at.x + (S.x - 1) * 0.5, at.y + (S.y - 1) * 0.5])


# ------------------------------------------------------------------ row roles and combos (tactics.json "rows", "combos")
## The cards' classes of box bid by row: {front: [cls, ..], middle: [..], rear: [..]}. A card without a troop class
## counts by its role (shooters as Archers, melee as Light infantry, supports as Support).
static func row_classes(run: DeckRun, bid: int) -> Dictionary:
	var out := {}
	var a := at_of(run, bid)
	if a.x < 0:
		return out
	var T := block_tiles(a, form_of(run.battalion(bid)))
	for rk in T:
		var L: Array = []
		for t in T[rk]:
			var st := run.stack(run.board.at(t))
			if not st.is_empty():
				L.append(card_cls(run, st["card"]))
		out[rk] = L
	return out


## Box bid's cards in row rk.
static func row_sids(run: DeckRun, bid: int, rk: String) -> Array:
	var a := at_of(run, bid)
	var out: Array = []
	if a.x < 0:
		return out
	for t in block_tiles(a, form_of(run.battalion(bid)))[rk]:
		var sid := run.board.at(t)
		if sid >= 0 and not run.stack(sid).is_empty():
			out.append(sid)
	return out


static func card_cls(run: DeckRun, c: Dictionary) -> String:
	var cl := run.card_class(c)
	if cl != "":
		return cl
	match DeckCards.cat(run.db, c):
		"ranged":
			return "AR"
		"support", "economy":
			return "SU"
		"reach":
			return "SP"
	return "LC" if Tactics.move_of(run.db, c) == "flank" else "LI"


static func _has_all(have: Array, need: Array) -> bool:
	var pool := have.duplicate()
	for x in need:
		var k := pool.find(x)
		if k < 0:
			return false
		pool.remove_at(k)
	return true


static func _has_any(have: Array, any: Array) -> bool:
	for x in have:
		if any.has(x):
			return true
	return false


## Does row list `have` meet `need` (one class from the list, or two of the same class when it is listed twice)?
static func _meets(have: Array, need: Array) -> bool:
	if need.size() >= 2 and need[0] == need[1]:
		return _has_all(have, need)
	return _has_any(have, need)


## The row roles and combos live in every box: [{id, name, bid, to: [sid, ..], stat, op, v, desc}].
static func combos(run: DeckRun) -> Array:
	var out: Array = []
	for b in run.battalions:
		var bid := int(b["id"])
		if members(run, bid).is_empty():
			continue
		# row roles: each card in a row that suits its role
		var RW: Dictionary = cfg().get("rows", {})
		for rk in RW:
			var R: Dictionary = RW[rk]
			var to: Array = row_sids(run, bid, rk).filter(func(s): return (R["cats"] as Array).has(DeckCards.cat(run.db, run.stack(int(s))["card"])))
			if not to.is_empty():
				out.append({"id": "row_" + str(rk), "name": str(R["name"]), "bid": bid, "to": to, "stat": str(R["stat"]),
					"op": str(R["op"]), "v": float(R["v"]), "desc": str(R.get("desc", ""))})
		# the formation's own steps (tactics.json "forms" mods: a wedge's tip, a square's fewer blows)
		var FM: Dictionary = (cfg().get("forms", {}) as Dictionary).get(form_of(b), {})
		for M in FM.get("mods", []):
			var to: Array = members(run, bid) if str(M["to"]) == "all" else row_sids(run, bid, str(M["to"]))
			if not to.is_empty():
				out.append({"id": "form_" + form_of(b), "name": str(FM["name"]), "bid": bid, "to": to, "stat": str(M["stat"]),
					"op": str(M["op"]), "v": float(M["v"]), "desc": "%s: %s" % [str(FM["name"]), str(FM.get("good" if float(M["v"]) >= 1.0 else "bad", ""))]})
		var C := row_classes(run, bid)
		for X in cfg().get("combos", []):
			if str(X["kind"]) != "rank":
				continue
			var ok := true
			for rk in X["need"]:
				if not _meets(C.get(rk, []), X["need"][rk]):
					ok = false
			if not ok:
				continue
			var to: Array = members(run, bid) if str(X["to"]) in ["all", "self"] else row_sids(run, bid, str(X["to"]))
			if str(X["to"]) != "all" and (X["need"] as Dictionary).has(str(X["to"])):
				# only the cards that make the combo get it
				var want: Array = X["need"][str(X["to"])]
				to = to.filter(func(s): return want.has(card_cls(run, run.stack(int(s))["card"])))
			if to.is_empty():
				continue
			out.append({"id": str(X["id"]), "name": str(X["name"]), "bid": bid, "to": to, "stat": str(X["stat"]),
				"op": str(X["op"]), "v": float(X["v"]), "desc": str(X.get("desc", ""))})
	return out


## Into the tally (DeckRun.resolve): each row role and combo multiplies or adds to its cards, with a "combo" step.
static func apply_combos(run: DeckRun, out: Dictionary, tally: Array) -> void:
	for X in combos(run):
		for sid in X["to"]:
			if not out.has(int(sid)):
				continue
			var T: Dictionary = out[int(sid)]
			DeckRun._apply(T, str(X["stat"]), str(X["op"]), float(X["v"]))
			var step := {"k": "combo", "name": str(X["name"]), "to": int(sid), "stat": str(X["stat"]), "op": str(X["op"]), "v": float(X["v"])}
			T["log"].append(step)
			tally.append(step)


const FAR := 99  # no synergy reaches this far


## A support's reach in plots, box-scoped: two cards in one box by their distance on its grid; a card never reaches
## into another box. Cards in no box (the retinue) by their plots.
static func reach(run: DeckRun, a_sid: int, a_tile: Vector2i, b_sid: int, b_tile: Vector2i) -> int:
	var ba := at_tile(run, a_tile)
	var bb := at_tile(run, b_tile)
	if ba != bb:
		return FAR
	return maxi(absi(a_tile.x - b_tile.x), absi(a_tile.y - b_tile.y))
