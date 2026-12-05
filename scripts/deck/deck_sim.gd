class_name DeckSim
extends RefCounted
## One wave of tile combat. Every squad (an ally stack on a tile, or an enemy squad walking down a lane) is simulated as a
## pool of identical troops, so a stack can be 5 troops or 500 at the same cost. Fixed step, seeded, deterministic.
## Allies sit on board tiles (x = column, y = row, 0 at the front); enemies walk from negative y toward the camp (y >= rows).
## Distances are orthogonal. Effects come from a small keyword engine shared by both sides.
## LEGACY (#70): this is not the game's battle. Real battles (full 3D or quick) are BattleSim driven by DeckField, and
## every balance figure comes from those (tests/deck_battle.gd, tests/quick_battle.gd). DeckSim stays as a fast rules
## sandbox for unit tests (DeckRun.start_wave / finish_wave with a DeckSim); it is not calibrated against BattleSim
## (its bell counts as a win with the survivors walking into the camp), so never read balance from it.

const DT := 0.1
var db: DataDB
var rng := RandomNumberGenerator.new()
var squads: Array = []  # Dictionaries, see _squad()
var rows := 2
var cols := 3
var t := 0.0
var camp_dmg := 0
var leaks := 0
var done := false
var won := false
var volley_clock := 0.0
var events: Array = []
var area_tiles: Array = []  # boss barrage tiles
var area_t := 0.0
var boss_type := ""
var next_id := 1
var timeout := 120.0
var horn_marks := {}  # caller id -> {sid: true}


func _init(db_: DataDB, seed_: int) -> void:
	db = db_
	rng.seed = seed_


func _squad(team: int, x: float, y: float, st: Dictionary, troops: int) -> Dictionary:
	var fx := {}
	for e in st["fx"]:
		fx[e["k"]] = e
	var s := {"id": next_id, "team": team, "x": x, "y": y, "troops": troops, "start": troops, "mhp": maxf(1.0, float(st["hp"])), "wound": 0.0,
		"dmg": float(st["dmg"]), "iv": float(st["iv"]), "cd": rng.randf() * 0.4, "rng": int(st["rng"]) + int(fx.get("range", {}).get("v", 0)),
		"shield": float(st.get("shield", 0.0)) * troops, "fx": fx, "name": st["name"], "group": st.get("group", ""), "faction": st.get("faction", ""),
		"marked": 0.0, "slow": 0.0, "haste": 0.0, "atk_n": 0, "lost": 0, "kills": 0, "clone": 0, "used": {}, "boss": false,
		"speed": 0.0, "sid": -1, "stat": {"dmg": 0.0, "heal": 0.0, "absorbed": 0.0, "horn": {}}, "engaged": 0.0, "burn": 0.0,
		"sprite": st.get("sprite", ""), "tint": st.get("tint", [1, 1, 1]), "last_loss": -99.0}
	next_id += 1
	squads.append(s)
	return s


## stacks: [{sid, card, troops, tile: Vector2i}] placed on the board.
func add_allies(stacks: Array, c: int, r: int) -> void:
	cols = c
	rows = r
	for st in stacks:
		var stt := DeckCards.stats(db, st["card"])
		var s := _squad(0, float(st["tile"].x), float(st["tile"].y), stt, int(st["troops"]))
		s["sid"] = int(st["sid"])


## The enemy army for this wave: squads spread over the lanes, plus the boss if there is one.
func add_enemies(wave: Dictionary) -> void:
	var RUN: Dictionary = db.deck_run
	var F: Dictionary = db.deck_f[wave["army"]]
	var r: String = wave["rarity"]
	var q: Array = RUN["qual"][r]
	var lanes: Array = wave["lanes"]
	var total := int(wave["troops"])
	var units: Array = F["units"]
	var per := maxi(1, int(ceil(float(total) / maxf(1.0, lanes.size() * 1.5))))
	var made := 0
	var k := 0
	while made < total:
		var ui := k % units.size()
		var A: Dictionary = RUN["arch"][units[ui]["arch"]]
		var card := {"src": "faction", "id": wave["army"], "u": ui, "r": r, "fin": ""}
		if wave.has("skin"):
			card["skin"] = int(wave["skin"])
		var st := DeckCards.stats(db, card)
		st["hp"] = float(st["hp"]) * float(RUN.get("enemy_stat", 1.0)) * float(wave.get("stat", 1.0)) * float(wave.get("worth", 1.0))
		st["dmg"] = float(st["dmg"]) * float(RUN.get("enemy_stat", 1.0)) * float(wave.get("stat", 1.0)) * float(wave.get("worth", 1.0))
		var chunk := mini(per, total - made)
		var n := DeckCards.enemy_soldiers(db, A, chunk)
		var lane: int = lanes[k % lanes.size()]
		var e := _squad(1, float(lane), -4.0 - float(k / lanes.size()) * 1.6 - rng.randf() * 0.5, st, n)
		e["speed"] = float(RUN["enemy_speed"]) * (1.3 if A["role"] == "front" and units[ui]["body"] in ["mounted", "chariot", "raptor", "cat"] else 1.0)
		made += chunk
		k += 1
		if k > 400:
			break
	if wave.get("boss", "") != "":
		var B: Dictionary = RUN["boss_stats"]
		var bst := DeckCards.stats(db, {"src": "commander", "id": wave["army"], "u": 0, "r": "legendary", "fin": ""})
		bst["hp"] = float(B["hp"]) * float(wave.get("boss_mult", 1.0))
		bst["dmg"] = float(B["dmg"])
		var lane2: int = int(wave.get("boss_lane", lanes[lanes.size() / 2]))
		var bs := _squad(1, float(lane2), -6.0, bst, 1)
		bs["boss"] = true
		bs["speed"] = float(RUN["enemy_speed"]) * (2.5 if wave["boss"] == "lane" else 0.6)
		if wave["boss"] == "lane":
			bs["fx"]["charge"] = {"k": "charge", "dmg": 4.0}
			bs["fx"]["sweep"] = {"k": "sweep"}
		boss_type = wave["boss"]
		area_tiles = wave.get("area", [])


# ------------------------------------------------------------------ helpers
func _dist(a: Dictionary, b: Dictionary) -> float:
	var dx := 0.0 if a["fx"].has("mobility") else absf(float(a["x"]) - float(b["x"]))
	return dx + absf(float(a["y"]) - float(b["y"]))


func _alive(s: Dictionary) -> bool:
	return int(s["troops"]) > 0


func _target(a: Dictionary) -> Dictionary:
	var best: Dictionary = {}
	var bd := 1e9
	for b in squads:
		if b["team"] == a["team"] or not _alive(b) or b.get("gone", false):
			continue
		var d := _dist(a, b)
		if d > float(a["rng"]) + 0.01:
			continue
		# nearest, then lowest lane, then lowest id: a stable tie-break
		if d < bd - 0.0001 or (absf(d - bd) < 0.0001 and (float(b["x"]) < float(best["x"]) or (float(b["x"]) == float(best["x"]) and int(b["id"]) < int(best["id"])))):
			bd = d
			best = b
	return best


func _ev(k: String, data: Dictionary) -> void:
	if events.size() < 600:
		data["k"] = k
		events.append(data)


## Allies standing on a tile within r of (x, y).
func allies_near(x: float, y: float, r: float, team: int) -> Array:
	var out: Array = []
	for s in squads:
		if s["team"] == team and _alive(s) and absf(float(s["x"]) - x) + absf(float(s["y"]) - y) <= r + 0.01:
			out.append(s)
	return out


# ------------------------------------------------------------------ wave start
func begin() -> void:
	for s in squads:
		if s["team"] != 0:
			continue
		var fx: Dictionary = s["fx"]
		var x: float = s["x"]
		var y: float = s["y"]
		if fx.has("banner"):
			for o in allies_near(x, y, 1, 0):
				if o != s and float(o["y"]) == y:
					o["shield"] = float(o["shield"]) + float(fx["banner"]["v"]) * int(o["troops"])
		if fx.has("formation"):
			var same := 0
			for o in allies_near(x, y, 1, 0):
				if o != s and o["group"] == s["group"]:
					same += 1
			s["shield"] = float(s["shield"]) + float(fx["formation"]["v"]) * int(s["troops"]) * same
		if fx.has("row_shield"):
			var row := 0
			for o in squads:
				if o["team"] == 0 and o != s and float(o["y"]) == y:
					row += 1
			s["shield"] = float(s["shield"]) + float(fx["row_shield"]["v"]) * int(s["troops"]) * row
		if fx.has("cover"):
			for o in allies_near(x, y + 1, 0, 0):
				o["shield"] = float(o["shield"]) + float(fx["cover"]["v"]) * int(o["troops"])
		if fx.has("clone"):
			s["clone"] = int(round(int(s["troops"]) * float(fx["clone"]["v"])))
			s["troops"] = int(s["troops"]) + int(s["clone"])
		if fx.has("horn"):
			_horn(s)
			s["horn_t"] = float(fx["horn"]["every"])
		if fx.has("heal_adjacent"):
			s["heal_t"] = float(fx["heal_adjacent"]["every"])
	area_t = float(db.deck_run["boss_stats"]["area_every"])


func _horn(s: Dictionary) -> void:
	var h: Dictionary = s["fx"]["horn"]
	var n := 0
	for o in allies_near(float(s["x"]), float(s["y"]), float(h["r"]), 0):
		if o == s:
			continue
		# refresh the duration, never stack the bonus
		o["haste"] = maxf(float(o["haste"]), float(h["dur"]))
		s["stat"]["horn"][o["sid"]] = true
		n += 1
	_ev("horn", {"x": s["x"], "y": s["y"], "r": h["r"], "n": n})


# ------------------------------------------------------------------ the main step
func run_to_end(max_t: float = -1.0) -> void:
	var lim := timeout if max_t < 0.0 else max_t
	while not done and t < lim:
		step()


func step() -> void:
	if done:
		return
	t += DT
	volley_clock += DT
	var volley := false
	if volley_clock >= 3.0:
		volley_clock = 0.0
		volley = true
	for s in squads:
		if not _alive(s) or s.get("gone", false):
			continue
		var fx: Dictionary = s["fx"]
		s["marked"] = maxf(0.0, float(s["marked"]) - DT)
		s["slow"] = maxf(0.0, float(s["slow"]) - DT)
		s["haste"] = maxf(0.0, float(s["haste"]) - DT)
		s["engaged"] = maxf(0.0, float(s["engaged"]) - DT)
		if float(s["burn"]) > 0.0:
			var bt := minf(float(s["burn"]), float(s["burn"]) * DT * 0.5 + 0.5)
			s["burn"] = float(s["burn"]) - bt
			_hurt(s, bt, {})
		if fx.has("regen"):
			var heal := float(fx["regen"]["v"]) * float(s["mhp"]) * int(s["troops"]) * DT
			var hh := minf(float(s["wound"]), heal)
			s["wound"] = float(s["wound"]) - hh
		if fx.has("horn"):
			s["horn_t"] = float(s.get("horn_t", 6.0)) - DT
			if float(s["horn_t"]) <= 0.0:
				s["horn_t"] = float(fx["horn"]["every"])
				_horn(s)
		if fx.has("heal_adjacent"):
			s["heal_t"] = float(s.get("heal_t", 4.0)) - DT
			if float(s["heal_t"]) <= 0.0:
				s["heal_t"] = float(fx["heal_adjacent"]["every"])
				_heal_adjacent(s)
		if fx.has("reassemble") and not s["used"].has("reassemble") and int(s["lost"]) > 0 and t - float(s["last_loss"]) > 5.0:
			s["used"]["reassemble"] = true
			var back := int(round(int(s["lost"]) * float(fx["reassemble"]["v"])))
			if back > 0:
				s["troops"] = int(s["troops"]) + back
				s["lost"] = int(s["lost"]) - back
				_ev("reassemble", {"x": s["x"], "y": s["y"], "n": back})
	# enemies move
	for e in squads:
		if e["team"] != 1 or not _alive(e) or e.get("gone", false):
			continue
		# enemies close in to at most 3 tiles before they stop to shoot, so artillery can't siege from afar
		var tg := _target(e)
		if not tg.is_empty() and _dist(e, tg) <= 3.01:
			continue
		var spd := float(e["speed"]) * (0.5 if float(e["slow"]) > 0.0 else 1.0)
		var ny := float(e["y"]) + spd * DT
		# blocked by the front-most ally in this lane
		for a in squads:
			if a["team"] == 0 and _alive(a) and absf(float(a["x"]) - float(e["x"])) < 0.01 and float(a["y"]) > float(e["y"]) - 0.01:
				ny = minf(ny, float(a["y"]) - 1.0)
		e["y"] = maxf(float(e["y"]), ny)
		if float(e["y"]) >= rows:
			var dmg := maxi(1, int(ceil(int(e["troops"]) / float(db.deck_run["camp_dmg_per"])))) * (2 if e["boss"] else 1)
			camp_dmg += dmg
			leaks += 1
			e["gone"] = true
			_ev("leak", {"x": e["x"], "n": dmg})
	# attacks
	for a in squads:
		if not _alive(a) or a.get("gone", false) or float(a["dmg"]) <= 0.0:
			continue
		var rate := 1.0 + (0.25 if float(a["haste"]) > 0.0 else 0.0) + float(a["fx"].get("haste", {}).get("v", 0.0))
		a["cd"] = float(a["cd"]) - DT * rate
		if float(a["cd"]) > 0.0:
			continue
		if a["fx"].has("volley") and not volley:
			continue
		var tg := _target(a)
		if tg.is_empty():
			continue
		a["cd"] = float(a["iv"])
		_attack(a, tg)
	# boss barrage
	if boss_type == "area" and not area_tiles.is_empty():
		var boss_alive := false
		for s in squads:
			if s["boss"] and _alive(s) and not s.get("gone", false):
				boss_alive = true
		if boss_alive:
			area_t -= DT
			if area_t <= 0.0:
				area_t = float(db.deck_run["boss_stats"]["area_every"])
				for tt in area_tiles:
					for s in allies_near(float(tt[0]), float(tt[1]), 0, 0):
						var lose := maxi(1, int(ceil(int(s["troops"]) * 0.15)))
						_hurt(s, float(s["mhp"]) * lose, {})
				_ev("barrage", {"tiles": area_tiles})
	# end of wave
	var enemies := 0
	var allies := 0
	for s in squads:
		if _alive(s) and not s.get("gone", false):
			if s["team"] == 1:
				enemies += 1
			else:
				allies += 1
	if enemies == 0:
		done = true
		won = true
	elif t >= timeout:
		# whatever is still standing at the bell walks into the camp
		for e in squads:
			if e["team"] == 1 and _alive(e) and not e.get("gone", false):
				camp_dmg += maxi(1, int(ceil(int(e["troops"]) / float(db.deck_run["camp_dmg_per"]))))
				e["gone"] = true
		done = true
		won = true


func _mult(a: Dictionary, b: Dictionary) -> float:
	var fx: Dictionary = a["fx"]
	var m := 1.0
	if fx.has("bonus_vs_mark") and float(b["marked"]) > 0.0:
		m += float(fx["bonus_vs_mark"]["v"]) / maxf(0.1, float(a["dmg"]))
	if fx.has("combined"):
		var kinds := {}
		for o in allies_near(float(a["x"]), float(a["y"]), 1, int(a["team"])):
			if o != a:
				kinds[o["group"]] = true
		m += float(fx["combined"]["v"]) * kinds.size()
	if fx.has("fury"):
		var lostf := 1.0 - float(a["troops"]) / maxf(1.0, float(a["start"]))
		m += float(fx["fury"]["v"]) * lostf
	if fx.has("ramp"):
		m += float(fx["ramp"]["v"]) * _dist(a, b)
	if fx.has("swarm"):
		m += float(fx["swarm"]["v"]) * int(a["troops"]) / 10.0
	if fx.has("flank") and float(b["engaged"]) > 0.0:
		m += float(fx["flank"]["v"])
	if fx.has("breaker") and (b["boss"] or b["fx"].has("wall") or float(b["shield"]) > 0.0):
		m *= float(fx["breaker"]["v"])
	if fx.has("anti_charge") and b["fx"].has("charge"):
		m *= float(fx["anti_charge"]["mult"])
	if fx.has("ambush") and not a["used"].has("ambush"):
		a["used"]["ambush"] = true
		m *= float(fx["ambush"]["v"])
	if fx.has("charge") and not a["used"].has("charge"):
		a["used"]["charge"] = true
		m *= minf(float(fx["charge"]["dmg"]), float(db.deck_run.get("charge_cap", 3.0)))
		_ev("charge", {"x": a["x"], "y": a["y"]})
	if fx.has("volley"):
		m *= 1.25
	# commanders inspire their own army nearby
	for o in allies_near(float(a["x"]), float(a["y"]), 2, int(a["team"])):
		if o != a and o["fx"].has("command") and o["faction"] == a["faction"]:
			m += float(o["fx"]["command"]["v"])
			break
	return m


func _attack(a: Dictionary, b: Dictionary) -> void:
	a["atk_n"] = int(a["atk_n"]) + 1
	b["engaged"] = 1.0
	var base := float(a["dmg"]) * int(a["troops"]) * _mult(a, b)
	_hit(a, b, base)
	var fx: Dictionary = a["fx"]
	if fx.has("chain") and int(a["atk_n"]) % int(fx["chain"].get("every", 3)) == 0:
		var n := 0
		for o in squads:
			if n >= int(fx["chain"].get("n", 2)):
				break
			if o != b and o["team"] == b["team"] and _alive(o) and not o.get("gone", false) and _dist(o, b) <= float(fx["chain"].get("r", 2)) + 0.01:
				_hit(a, o, base * float(fx["chain"].get("frac", 0.5)))
				n += 1
		if n > 0:
			_ev("chain", {"x": b["x"], "y": b["y"]})
	if fx.has("sweep") or fx.has("splash") or fx.has("cleave") or fx.has("pierce"):
		for o in squads:
			if o == b or o["team"] != b["team"] or not _alive(o) or o.get("gone", false):
				continue
			var d := absf(float(o["x"]) - float(b["x"])) + absf(float(o["y"]) - float(b["y"]))
			if fx.has("sweep") and _dist(a, o) <= 1.01:
				_hit(a, o, base * 0.6)
			elif fx.has("splash") and d <= float(fx["splash"]["r"]) + 0.01:
				_hit(a, o, base * 0.5)
			elif fx.has("cleave") and absf(float(o["y"]) - float(b["y"])) < 0.6 and absf(float(o["x"]) - float(b["x"])) < 1.01:
				_hit(a, o, base * 0.5)
			elif fx.has("pierce") and absf(float(o["x"]) - float(b["x"])) < 0.01 and d <= 1.5:
				_hit(a, o, base * 0.5)
	if fx.has("charge") and fx["charge"].get("lane", false) and not a["used"].has("lane_charge"):
		a["used"]["lane_charge"] = true
		for o in squads:
			if o != b and o["team"] == b["team"] and _alive(o) and absf(float(o["x"]) - float(a["x"])) < 0.01:
				_hit(a, o, base * 0.7)
	_ev("attack", {"from": a["id"], "to": b["id"], "team": a["team"]})


func _hit(a: Dictionary, b: Dictionary, amount: float) -> void:
	var fx: Dictionary = a["fx"]
	if fx.has("mark"):
		b["marked"] = float(fx["mark"]["t"])  # refreshes on reapplication
	if fx.has("slow"):
		b["slow"] = 2.0
	if fx.has("burn"):
		b["burn"] = float(b["burn"]) + amount * float(fx["burn"]["v"])
	if fx.has("knockback") and b["team"] == 1 and not b["boss"]:
		b["y"] = maxf(-8.0, float(b["y"]) - float(fx["knockback"]["d"]) * 0.3)
	var killed := _hurt(b, amount, a)
	a["kills"] = int(a["kills"]) + killed
	if a["team"] == 0:
		a["stat"]["dmg"] = float(a["stat"]["dmg"]) + amount
	if b["fx"].has("thorns") and not a.is_empty():
		_hurt(a, amount * float(b["fx"]["thorns"]["v"]), {})
	if fx.has("raise") and killed > 0:
		a["troops"] = int(a["troops"]) + int(round(killed * float(fx["raise"]["v"])))


## Damage a squad: shield first, then troops one at a time. Returns troops killed.
func _hurt(s: Dictionary, amount: float, src: Dictionary) -> int:
	if amount <= 0.0 or not _alive(s):
		return 0
	var sh := float(s["shield"])
	if sh > 0.0:
		var ab := minf(sh, amount)
		s["shield"] = sh - ab
		amount -= ab
		if s["team"] == 0:
			s["stat"]["absorbed"] = float(s["stat"]["absorbed"]) + ab
	s["wound"] = float(s["wound"]) + amount
	var killed := 0
	while float(s["wound"]) >= float(s["mhp"]) and int(s["troops"]) > 0:
		s["wound"] = float(s["wound"]) - float(s["mhp"])
		s["troops"] = int(s["troops"]) - 1
		killed += 1
	if killed > 0:
		s["lost"] = int(s["lost"]) + killed
		s["last_loss"] = t
	if int(s["troops"]) <= 0:
		_on_wiped(s)
	return killed


func _on_wiped(s: Dictionary) -> void:
	if s["fx"].has("hold") and not s["used"].has("hold"):
		s["used"]["hold"] = true
		s["troops"] = 1
		s["lost"] = int(s["lost"]) - 1
		s["wound"] = float(s["mhp"]) - 1.0
		_ev("hold", {"x": s["x"], "y": s["y"]})
		return
	for m in squads:
		if m["team"] == s["team"] and m["fx"].has("last_stand") and _alive(m) and not m["used"].has("last_stand"):
			var r := float(m["fx"]["last_stand"]["r"])
			if absf(float(m["x"]) - float(s["x"])) + absf(float(m["y"]) - float(s["y"])) <= r + 0.01:
				m["used"]["last_stand"] = true
				s["troops"] = 1
				s["lost"] = int(s["lost"]) - 1
				s["wound"] = float(s["mhp"]) - 1.0
				s["shield"] = float(s["shield"]) + float(m["fx"]["last_stand"]["shield"])
				_ev("last_stand", {"x": s["x"], "y": s["y"]})
				return
	_ev("wiped", {"x": s["x"], "y": s["y"], "team": s["team"]})


func _heal_adjacent(s: Dictionary) -> void:
	var best: Dictionary = {}
	var most := 0.0
	for o in allies_near(float(s["x"]), float(s["y"]), 1, int(s["team"])):
		if o != s and float(o["wound"]) > most:
			most = float(o["wound"])
			best = o
	if best.is_empty():
		return
	var amt := minf(most, float(s["fx"]["heal_adjacent"]["v"]) * int(s["troops"]))
	best["wound"] = float(best["wound"]) - amt
	s["stat"]["heal"] = float(s["stat"]["heal"]) + amt
	_ev("heal", {"x": best["x"], "y": best["y"]})


## After the wave: survivors per stack (dead troops are gone for good), with the after-wave effects applied.
func results() -> Dictionary:
	var out := {}
	for s in squads:
		if s["team"] != 0:
			continue
		var fx: Dictionary = s["fx"]
		var n: int = int(s["troops"]) - mini(int(s["clone"]), int(s["troops"]))
		if fx.has("reserve"):
			n += int(round(int(s["lost"]) * float(fx["reserve"]["v"])))
		if fx.has("capture"):
			n += int(round(int(s["kills"]) * float(fx["capture"]["v"])))
		if fx.has("replicate") and n > 0:
			n = int(ceil(n * (1.0 + float(fx["replicate"]["v"]))))
		out[int(s["sid"])] = {"troops": maxi(0, n), "lost": int(s["lost"]), "kills": int(s["kills"]), "stat": s["stat"], "name": s["name"]}
	return out
