class_name LevelTest
extends RefCounted
## Level test: practise any wave of the campaign (or a few of Endless) straight away, from the title (the "Level test"
## button: LevelPicker) or the web shortcut ?test=N (&build=1: build the army yourself).
## A test run is a run started as if it had won its way there: every stage before it conquered, N-1 wins (so its packs
## and shop are that wave's), about half N boosters of that wave's tier and the cash a run would have, and either an
## army built and boxed for you ("Auto army", the bots' rule: the two strongest of each booster, the biggest front-line
## company with the King, Battalions.organize) or the same boosters left for you to open and place.
## It never touches the save: main.gd mutes saving and puts the profile back as it was when the test ends (no Binder,
## collection, records or unlock writes survive). The HUD says TEST throughout; after the wave: retry it, the next
## wave, or back to the picker.

## Endless waves offered beside the campaign's hundred.
const ENDLESS := [101, 105, 110, 125]
## The auto army's size: this share of the wave's enemy troops (about what the bots bring to a wave they win).
const ARMY_K := 0.6
const ARCH_NAMES := {"storm_hill": "Storm the hill", "hold_ridge": "Hold the ridge", "river": "River crossing",
	"castle": "Before the castle", "pass": "The pass", "plain": "Open plain", "ruins": "Ruined town"}


## The picker's rows, grouped by age: [{name, stages: [{w, title, army, boss, arch, ref}]}] (Endless last).
static func catalogue(db: DataDB) -> Array:
	var C: Dictionary = db.campaign
	var W: Dictionary = C.get("waves", {})
	var BS: Dictionary = C.get("bosses", {})
	var out: Array = []
	for A in C.get("ages", []):
		var g := {"name": str(A["name"]), "stages": []}
		for w in range(int(A["first"]), int(A["last"]) + 1):
			g["stages"].append(_row(w, W, BS))
		out.append(g)
	var e := {"name": "Endless", "stages": []}
	for w in ENDLESS:
		e["stages"].append(_row(w, W, BS))
	out.append(e)
	return out


static func _row(w: int, W: Dictionary, BS: Dictionary) -> Dictionary:
	var bf := Terrain3D.battlefield(w)
	var arch := str(bf.get("archetype", ""))
	if arch == "":
		arch = Terrain3D.archetype_of(str(bf.get("scenario", "open_plain")), float(bf.get("rise", 0.0)))
	var sk: Dictionary = W.get(str(w), {})
	var boss: Variant = BS.get(str(w), sk.get("boss"))
	return {"w": w, "title": str(bf.get("title", "Wave %d" % w)), "army": str(sk.get("army", "Endless host" if w > 100 else "")),
		"boss": str(boss) if boss != null else ("Endless boss" if w > 100 and w % 5 == 0 else ""), "arch": arch,
		"arch_name": str(ARCH_NAMES.get(arch, arch.capitalize())), "ref": str(bf.get("ref", ""))}


## Put a fresh run (its DeckScreen just readied) at wave w: the progression of a run that won its way there, its
## boosters and cash; auto: open them the bots' way and draw the army up in boxes.
static func prepare(ds: DeckScreen, w: int, auto: bool) -> void:
	var r := ds.run
	ds.test_wave = w
	if not r.start_hand.is_empty() and auto:
		r.pick_start(_start_pick(r))
	ds._close_overlay()
	r.close_pack()
	r.wave = w
	r.wins = w - 1
	r.at_stage = w - 1
	for k in range(1, w):
		r.conquered[k] = true
	for k in maxi(1, w / 2):
		r.pending.append({"kind": "free", "tier": r.tier_for_wave(w)})
	r.gold += w * 6
	if auto:
		r.manual = false  # (new cards join the boxes on their own)
		# a run that won its way here would have kept a booster or two from every wave and bought more: boosters of the
		# wave's tier until the army is about the size a run brings to it (ARMY_K of the enemy's troops)
		var opened := 0
		while not r.pending.is_empty() or (r.troops_total() < int(int(r.wave_def(w)["troops"]) * ARMY_K) and opened < w * 3 + 4):
			if r.pending.is_empty():
				r.pending.append({"kind": "free", "tier": r.tier_for_wave(w)})
			opened += 1
			var p := r.open_pack()
			if p.is_empty():
				break
			var sc: Array = []
			for i in p["offers"].size():
				sc.append([value(ds.db, p["offers"][i]), i])
			sc.sort_custom(func(a, b): return a[0] > b[0])
			r.keep(sc[0][1])
			if sc.size() > 1:
				r.keep(sc[1][1])
			r.close_pack()
		while r.gold >= r.expand_cost() and r.board.cols < 40:  # (room on the board for them all)
			r.expand("right" if r.expansions % 2 == 0 else "left")
		var best := -1
		var bn := 0
		for s in r.stacks:
			if DeckCards.is_front(ds.db, s["card"]) and int(s["troops"]) > bn:
				bn = int(s["troops"])
				best = int(s["sid"])
		Battalions.set_retinue(r, best)
		Battalions.organize(r, true)
	ds._changed()
	ds._fit_camera()
	hud(ds)


## How much a card is worth to the auto army: fighting power (damage x health x numbers^1.5, rarer a little better);
## supports a little, economy cards hardly (a test wants a fight).
static func value(db: DataDB, c: Dictionary) -> float:
	var cat := DeckCards.cat(db, c)
	if cat == "economy":
		return 1.0
	if cat == "support":
		return 2.0 + DeckCards.rar_i(c["r"])
	var st := DeckCards.stats(db, c)
	return float(st["dmg"]) * float(st["hp"]) * pow(float(c["n"]), 1.5) * (1.0 + 0.25 * DeckCards.rar_i(c["r"]))


## The starting hand for the auto army: fighters and numbers first.
static func _start_pick(r: DeckRun) -> Array:
	var out: Array = []
	for want in ["attack", "recruit", "wild", "age", "support"]:
		for i in r.start_hand.size():
			var h: Dictionary = r.start_hand[i]
			if ("wild" if bool(h.get("wild", false)) else str(h["kind"])) == want and not out.has(i):
				out.append(i)
	return out.slice(0, r.start_pick_n())


## The TEST badge over everything (planning and battle): which wave, and that nothing is saved.
static func hud(ds: DeckScreen) -> void:
	var old := ds.get_node_or_null("TestHud")
	if old:
		old.free()
	var cl := CanvasLayer.new()
	cl.name = "TestHud"
	cl.layer = 95
	ds.add_child(cl)
	var pc := PanelContainer.new()
	pc.name = "Badge"
	pc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pc.add_theme_stylebox_override("panel", UIKit.box(Color(0.55, 0.08, 0.06, 0.92), Color(1.0, 0.8, 0.4), 2, 6, 6))
	pc.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	pc.grow_horizontal = Control.GROW_DIRECTION_BOTH
	pc.offset_top = 52
	cl.add_child(pc)
	var l := UIKit.label("TEST  ·  WAVE %d  ·  not saved" % ds.test_wave, 16, Color(1.0, 0.92, 0.75), HORIZONTAL_ALIGNMENT_CENTER)
	l.name = "Text"
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pc.add_child(l)
	# under the planning screen's top bar; in battle, below the army bars and the boss's name
	var tm := Timer.new()
	tm.wait_time = 0.25
	tm.autostart = true
	cl.add_child(tm)
	tm.timeout.connect(func():
		if is_instance_valid(ds.field):
			pc.offset_top = 52.0 if ds.field.state == "plan" else 146.0)
