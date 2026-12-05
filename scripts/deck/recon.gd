class_name Recon
extends RefCounted
## Recon (docs/tactical_design_v2.md section 3.1). There is no fog of war: the whole enemy army stands in plain view
## while you plan. Recon is free intel on what they will DO, read off their order of battle: how their line advances,
## which troops ride round which wing, when the boss strikes, and the counter to each threat. At most a handful of
## cards, e.g. "War Chariots x2 ride round your LEFT wing: put spears on that end". The thresholds live in
## tactics.json "recon" (tools/build_tactics.py). threats_of is pure (it takes the companies), so tests can feed it
## any army.


## The cards for the next wave: [{icon, text, tone ("bad" / "warn" / "info")}].
static func threats(run: DeckRun, W: Dictionary) -> Array:
	var EF := run.enemy_formation(W)
	var out := threats_of(run.db, EF["companies"], int(EF["cols"]), float(EF.get("bonus", 1.0)))
	var bc := boss_card(W, int(EF["cols"]))
	if not bc.is_empty():
		out.push_front(bc)
		var cap := int(Battalions.cfg().get("recon", {}).get("max_cards", 5))
		out = out.slice(0, cap)
	return out


## The boss wave's card: where and when the boss strikes (sim.gd: his first strike about 3-4 s in, then every 3-4 s,
## faster once he is badly hurt).
static func boss_card(W: Dictionary, cols: int) -> Dictionary:
	var R: Dictionary = Battalions.cfg().get("recon", {})
	var first := float(R.get("boss_first", 3.0))
	var every: Array = R.get("boss_every", [3.0, 4.2])
	match str(W.get("boss", "")):
		"lane":
			var lanes: Array = W.get("lanes", [cols / 2])
			var bl := int(W.get("boss_lane", lanes[lanes.size() / 2]))
			return _card("danger", "Boss: he charges down the red lane (%s) about %d s in, then every %d-%d s: keep it clear or wall it off with shields." % [
				_side(float(bl) + 0.5, cols, float(R.get("wing", 0.34))).to_lower(), int(first), int(every[0]), int(round(float(every[1])))], "bad")
		"area":
			return _card("danger", "Boss: his barrage shells the red plots from about %d s in, every %d-%d s: march off them early." % [
				int(first) + 1, int(every[0]), int(round(float(every[1])))], "bad")
	return {}


## comps: the enemy companies ({card, n, tile, plan, line}); cols: the board's width (for the wings); bonus: the
## enemy supports' ATK/HP multiplier. (No head count against yours: the two sides' troop numbers are on different
## scales, so that card would cry wolf every wave.)
static func threats_of(db: DataDB, comps: Array, cols: int, bonus: float) -> Array:
	var R: Dictionary = Battalions.cfg().get("recon", {})
	var riders: Array = db.deck_run["battle"]["flankers"]
	var big: Array = R.get("big", [])
	var wing := float(R.get("wing", 0.34))
	var side := {"LEFT": [], "RIGHT": []}
	var bigs: Array = []
	var elites: Array = []
	var shoot_n := 0
	var shoot_c := 0
	var tot := 0
	var front_brawl := 0
	var plans := {"charge": 0, "shoot": 0, "follow": 0, "hold": 0, "ride": 0}
	for c in comps:
		var card: Dictionary = c["card"]
		var cat := DeckCards.cat(db, card)
		var body := DeckCards.body(db, card)
		var n := int(c["n"])
		var pl := str(c["plan"])
		tot += n
		if cat == "ranged":
			shoot_n += n
			shoot_c += 1
		if cat == "elite" and not riders.has(body) and not body in big:
			elites.append(c)
		if cat == "brawler" and str(c.get("line", "")) == "front":
			front_brawl += 1
		if body in big:
			bigs.append(c)
		if pl.begins_with("flank"):
			plans["ride"] += 1
		elif pl == "skirmish" or cat == "ranged":
			plans["shoot"] += 1
		elif pl == "escort":
			plans["follow"] += 1
		elif pl == "guard":
			plans["hold"] += 1
		else:
			plans["charge"] += 1
		if riders.has(body) or pl.begins_with("flank"):
			var fx := (float((c["tile"] as Vector2i).x) + 0.5) / maxf(1.0, float(cols))
			if pl == "flank_l" or (pl != "flank_r" and fx < wing):
				side["LEFT"].append(c)
			elif pl == "flank_r" or fx > 1.0 - wing:
				side["RIGHT"].append(c)
	var out: Array = []
	# how their line will advance (always first: the plan at a glance)
	var bits: Array = []
	if plans["charge"] > 0:
		bits.append("%d charge straight in" % plans["charge"])
	if plans["shoot"] > 0:
		bits.append("%d stand off and shoot" % plans["shoot"])
	if plans["follow"] > 0:
		bits.append("%d follow behind" % plans["follow"])
	if plans["ride"] > 0:
		bits.append("%d ride round a wing" % plans["ride"])
	if plans["hold"] > 0:
		bits.append("%d hold by their commander" % plans["hold"])
	if not bits.is_empty():
		out.append(_card("eye", "Their plan: of %d companies, %s." % [comps.size(), ", ".join(bits)], "info"))
	# riders on a wing
	var cav_min := int(R.get("cav_min", 1))
	var L: Array = side["LEFT"]
	var Rt: Array = side["RIGHT"]
	if L.size() >= cav_min and Rt.size() >= cav_min:
		out.append(_card("charge", "Riders go round both wings (%d left, %d right): spears or shields on both ends of your line." % [L.size(), Rt.size()], "bad"))
	else:
		for sd in ["LEFT", "RIGHT"]:
			var S: Array = side[sd]
			if S.size() >= cav_min:
				out.append(_card("charge", "%s ride round your %s wing: put spears on that end." % [_named(db, S), sd], "bad"))
	# war beasts and machines
	if bigs.size() >= int(R.get("big_min", 1)):
		out.append(_card("danger", "%s: shields and spears in front, don't let them break your line." % _named(db, bigs), "bad"))
	# a shooting army
	if tot > 0 and float(shoot_n) / float(tot) >= float(R.get("ranged_share", 0.4)):
		out.append(_card("attack", "%d of %d companies shoot (%d%% of their men): close fast." % [shoot_c, comps.size(),
			int(round(100.0 * shoot_n / tot))], "warn"))
	# the commander's guard (on foot: a riding guard is a wing threat)
	if elites.size() >= int(R.get("elite_min", 1)):
		out.append(_card("crown", "The commander stands behind %s: send your strongest box at it." % _named(db, elites), "warn"))
	# a brawling front
	if front_brawl >= int(R.get("brawler_min", 3)):
		out.append(_card("sword", "%d brawler companies in their front line: spears in your front row." % front_brawl, "warn"))
	# their supports
	if bonus - 1.0 >= float(R.get("support_bonus", 0.12)):
		out.append(_card("heart", "Their supports give +%d%% ATK and HP: reach their rear." % int(round((bonus - 1.0) * 100.0)), "warn"))
	return out.slice(0, int(R.get("max_cards", 5)))


static func _side(fx_cols: float, cols: int, wing: float) -> String:
	var fx := fx_cols / maxf(1.0, float(cols))
	return "LEFT" if fx < wing else ("RIGHT" if fx > 1.0 - wing else "CENTRE")


## [terrain] The ground between the armies (FieldFeatures), in one sentence: where the woods, hedges, rocks, hills and
## the road lie (your left, the centre, your right) and what each does in battle (battlefields.json "effects").
static func ground(F: FieldFeatures, map: DeckMap) -> Dictionary:
	if F == null or map == null:
		return {}
	var cx := map.col_x((map.c_min + map.c_max) / 2.0)
	var third := (map.col_x(map.c_max) - map.col_x(map.c_min)) * 0.5
	var side := func(x: float) -> String:
		return "the centre" if absf(x - cx) < third else ("your left" if x < cx else "your right")
	var where := func(pts: Array) -> String:
		var S: Array = []
		for p in pts:
			var w: String = side.call(float(p.x))
			if not S.has(w):
				S.append(w)
		return " and ".join(S) if S.size() <= 2 else "every side"
	var E: Dictionary = FieldFeatures.data("")["effects"]
	var pct := func(kind: String, key: String) -> int:
		return int(round(absf(1.0 - float((E.get(kind, {}) as Dictionary).get(key, 1.0))) * 100.0))
	var parts: Array = []
	if not F.woods.is_empty():
		parts.append("woods on %s (%d%% slower, %d%% less damage taken in them)" % [where.call(F.woods), pct.call("wood", "speed"), pct.call("wood", "def")])
	if not F.hedges.is_empty():
		parts.append("hedges on %s (slow to cross, cover behind them)" % where.call(F.hedges.map(func(h): return (h[0] + h[1]) * 0.5)))
	if not F.rocks.is_empty():
		parts.append("rocks on %s (slow going, some cover)" % where.call(F.rocks))
	if not F.hills.is_empty():
		parts.append("a hill on %s (%d%% less damage taken on its top)" % [where.call(F.hills), pct.call("hill", "def")])
	if F.road.size() >= 2:
		parts.append("a road down %s (%d%% quicker)" % [side.call(float(F.road[0].x)), pct.call("road", "speed")])
	# [layouts] the added battlefields' ground
	if not F.houses.is_empty():
		parts.append("a burning village between the lines (its houses slow you and give cover)")
	if not F.trenches.is_empty():
		parts.append("two trench lines across no-man's land (slow to cross, cover in them)")
	if F.water_y >= 0.0:
		parts.append("a river across the field (%d%% slower wading it) and one bridge over it in the centre" % pct.call("water", "speed"))
	if parts.is_empty():
		return {}
	return _card("camp", "The ground: " + "; ".join(parts) + ".", "")


static func _card(icon: String, text: String, tone: String) -> Dictionary:
	return {"icon": icon, "text": text, "tone": tone}


## "War Chariots x2" (the most common name among the companies), or "War Chariots and 1 more".
static func _named(db: DataDB, comps: Array) -> String:
	var cnt := {}
	for c in comps:
		var nm := str(DeckCards.stats(db, c["card"])["name"])
		cnt[nm] = int(cnt.get(nm, 0)) + 1
	var best := ""
	for nm in cnt:
		if best == "" or int(cnt[nm]) > int(cnt[best]):
			best = nm
	var s := best if int(cnt[best]) == 1 else "%s ×%d" % [best, int(cnt[best])]
	var rest := comps.size() - int(cnt[best])
	if rest > 0:
		s += " and %d more" % rest
	return s
