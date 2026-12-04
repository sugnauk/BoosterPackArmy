class_name Debrief
extends RefCounted
## The post-battle debrief (docs/tactical_design_v2.md section 12): why you won or lost, in plain sentences, with a
## small map of where it happened and one or two tips. Built from the battle's tactical log (BattalionCtl.debrief_data:
## its events, per-box stats and 2 s snapshots) and the wave's report (each card's damage); the rules and tips live in
## tactics.json "debrief" (tools/build_tactics.py). Pure: build() is a function of its input (the tests feed it logs).


## {verdict, lines: [{t, kind, text, score, pos, bid}], tips: [text], boxes: [{bid, name, dealt, lost, n0, contact_t}]}.
## D: BattalionCtl.debrief_data(); stacks: the wave report's {sid: {stat: {dmg}}}; won: the wave's outcome.
static func build(D: Dictionary, stacks: Dictionary, won: bool) -> Dictionary:
	var C: Dictionary = Battalions.cfg().get("debrief", {})
	var ls := float(C.get("loss_score", 50))
	var boxes: Array = []
	var by := {}
	var total := 0.0
	for b in D.get("boxes", []):
		var S: Dictionary = (D.get("stats", {}) as Dictionary).get(int(b["bid"]), {})
		var dealt := 0.0
		for sid in b["sids"]:
			dealt += float(((stacks.get(int(sid), {}) as Dictionary).get("stat", {}) as Dictionary).get("dmg", 0.0))
		var row := {"bid": int(b["bid"]), "name": str(b["name"]), "dealt": dealt, "lost": int(S.get("lost", 0)),
			"n0": int(S.get("n0", 0)), "contact_t": float(S.get("contact_t", 0.0)), "idle_t": float(S.get("idle_t", 0.0)),
			"flanked": int(S.get("flanked", 0)), "trigger": str(b.get("trigger", "now")), "ever": bool(b.get("ever", true)),
			"cover_t": float(S.get("cover_t", 0.0)), "slow_t": float(S.get("slow_t", 0.0))}
		boxes.append(row)
		by[int(b["bid"])] = row
		total += dealt
	var T := maxf(1.0, float(D.get("time", 1.0)))
	var lines: Array = []
	var cd := float(C.get("event_cd", 10.0))
	var last := {}  # [kind, bid] -> t: a rule fires once per box per event_cd
	var add := func(kind: String, bid: int, t: float, text: String, score: float, pos: Vector2) -> void:
		var key := "%s|%d" % [kind, bid]
		if last.has(key) and t - float(last[key]) < cd:
			return
		last[key] = t
		lines.append({"t": t, "kind": kind, "text": text, "score": score, "pos": pos, "bid": bid})
	# the log's own events
	for e in D.get("events", []):
		var bid := int(e.get("bid", -1))
		var R: Dictionary = by.get(bid, {})
		var nm := str(e.get("name", R.get("name", "")))
		var t := float(e.get("t", 0.0))
		var p: Vector2 = e.get("pos", Vector2(-1, -1))
		match str(e["kind"]):
			"flanked":
				var arc := str(e.get("arc", "left"))
				var where := "rear" if arc == "rear" else "%s flank" % arc
				add.call("flanked", bid, t, "The enemy struck %s on its %s at %s." % [nm, where, clock(t)],
					100.0 + ls * float(R.get("lost", 0)) * 0.5, p)
			"lost":
				add.call("lost_bat", bid, t, "%s was wiped out at %s." % [nm, clock(t)], ls * float(R.get("n0", 0)), p)
			"contact":
				if t <= float(D.get("first_contact", INF)) + 0.05:
					add.call("contact", bid, t, "%s met their line first, at %s." % [nm, clock(t)], 40.0, p)
	# isolated: in contact with no friendly box near, for isolated_t (from the snapshots)
	var iso_r := float(C.get("isolated_r", 90.0))
	var iso_t := float(C.get("isolated_t", 3.0))
	var alone := {}
	var snaps: Array = D.get("snaps", [])
	for k in snaps.size():
		var sn: Array = snaps[k]
		var L: Array = sn[1]
		for a in L:
			if a.size() < 5 or not bool(a[4]) or int(a[3]) <= 0:
				alone.erase(int(a[0]))
				continue
			var pa := Vector2(float(a[1]), float(a[2]))
			var near := false
			for b in L:
				if int(b[0]) != int(a[0]) and int(b[3]) > 0 and pa.distance_to(Vector2(float(b[1]), float(b[2]))) < iso_r + 60.0:
					near = true
			if near:
				alone.erase(int(a[0]))
				continue
			var t0 := float(alone.get(int(a[0]), float(sn[0])))
			alone[int(a[0])] = t0
			if float(sn[0]) - t0 >= iso_t:
				var R2: Dictionary = by.get(int(a[0]), {})
				add.call("isolated", int(a[0]), t0, "%s fought on its own, cut off from support, from %s." % [str(R2.get("name", "")), clock(t0)],
					60.0 + ls * float(R2.get("lost", 0)) * 0.3, pa)
	# boxes that barely fought, or waited for a horn that never sounded
	var U: Dictionary = C.get("underperformed", {"dmg_share": 0.4, "idle": 0.5})
	for R in boxes:
		if not bool(R["ever"]) and str(R["trigger"]) == "signal":
			add.call("late", int(R["bid"]), T, "%s waited for a horn that never sounded." % str(R["name"]), 80.0, Vector2(-1, -1))
		elif boxes.size() > 1 and total > 0.0 and float(R["dealt"]) < total / boxes.size() * float(U["dmg_share"]) \
				and float(R["idle_t"]) > T * float(U["idle"]):
			add.call("underperformed", int(R["bid"]), T, "%s barely fought: idle for %d s of %d." % [str(R["name"]), int(R["idle_t"]), int(T)], 70.0, Vector2(-1, -1))
		if float(R["cover_t"]) >= 4.0:
			add.call("cover", int(R["bid"]), T, "%s fought from cover (woods, hedges, rocks or a hilltop) for %d s, and took less damage there." % [str(R["name"]), int(R["cover_t"])],
				30.0, Vector2(-1, -1))
		if float(R["slow_t"]) >= 4.0:
			add.call("slowed", int(R["bid"]), T, "%s lost %d s crossing rough ground (woods, hedges or rocks)." % [str(R["name"]), int(R["slow_t"])],
				35.0, Vector2(-1, -1))
	if bool(D.get("king_hurt", false)):
		add.call("king_hurt", -1, T, "Your king took heavy blows in the fight.", 90.0, Vector2(-1, -1))
	# the best box: who did the work
	var best: Dictionary = {}
	for R in boxes:
		if best.is_empty() or float(R["dealt"]) > float(best["dealt"]):
			best = R
	if not best.is_empty() and total > 0.0 and boxes.size() > 1:
		add.call("best", int(best["bid"]), T, "%s did the most work: %d%% of your damage." % [str(best["name"]), int(round(100.0 * float(best["dealt"]) / total))],
			float(best["dealt"]) * 0.05, Vector2(-1, -1))
	lines.sort_custom(func(a, b): return float(a["score"]) > float(b["score"]))
	var top := int(C.get("top", 3))
	var shown := lines.slice(0, top)
	shown.sort_custom(func(a, b): return float(a["t"]) < float(b["t"]))
	# the verdict: the biggest thing that happened
	var verdict := "Won." if won else "Lost."
	if not lines.is_empty():
		verdict = ("Won: " if won else "Lost: ") + _lower_first(str(lines[0]["text"]))
	# tips: at most two, from the worst events (good news gets none)
	var tips: Array = []
	var TP: Dictionary = C.get("tips", {})
	for L2 in lines:
		var k := str(L2["kind"])
		if TP.has(k) and not tips.has(TP[k]):
			tips.append(TP[k])
		if tips.size() >= 2:
			break
	return {"verdict": verdict, "lines": shown, "all": lines, "tips": tips, "boxes": boxes}


## m:ss
static func clock(t: float) -> String:
	return "%d:%02d" % [int(t) / 60, int(t) % 60]


static func _lower_first(s: String) -> String:
	if s.begins_with("The ") or s.begins_with("Your "):
		return s.substr(0, 1).to_lower() + s.substr(1)
	return s
