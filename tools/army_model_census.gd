extends SceneTree
## Every captured card the game's own pack code hands out over waves 1-240 (army and boss packs, several seeds per
## wave), checked against its army: the card's title, its model (Units3D.key_for_card) and the army it was taken from
## must agree. Prints the mismatches and a count; writes them as JSON to the path in CENSUS_OUT (optional).
## Run: godot --headless --path . --script tools/army_model_census.gd

const SEEDS := 12
const LAST := 240


func _alnum(s: String) -> String:
	var out := ""
	for ch in s.to_lower():
		if (ch >= "a" and ch <= "z") or (ch >= "0" and ch <= "9"):
			out += ch
	return out


## The army a wave's pack comes from (art id): the stage's army, or in Endless the cut army leading the wave.
func _army_art(run: DeckRun, w: int) -> int:
	if not run.is_endless(w):
		return CampaignAges.skin_of(w)
	var es := CampaignAges.endless_skins()
	return int(es[(w - int(run.RUN["waves"]) - 1) % es.size()])


func _init() -> void:
	var db := DataDB.new()
	var seen := {}
	var bad := {}
	var cards := 0
	var bad_cards := 0
	for w in range(1, LAST + 1):
		for s in SEEDS:
			var run := DeckRun.new(db, 1000 + s * 7919 + w)
			run.wave = w
			run.state = "plan"
			run.pending.clear()
			var SK := run.skin(w)
			var kind := "army"
			if run.is_boss_wave(w):
				if SK.is_empty() or SK.get("boss") == null:
					continue  # a premium booster: no captured cards
				kind = "boss"
			run.pending.append({"kind": kind, "skin": w, "lvl": 1, "tier": "", "age": run.troop_age(w)})
			var P := run.open_pack({"at": 0})
			var art := _army_art(run, w)
			var fac := Units3D.faction_for_skin(art)
			for c in P.get("offers", []):
				if not str(c["src"]) in ["faction", "commander"]:
					continue
				cards += 1
				var title := DeckCards.title(db, c)
				var key := Units3D.key_for_card(db, c)
				var mname := str(Units3D.info(key).get("name", ""))
				var why := ""
				if key == "":
					why = "no model (old fallback)"
				elif key.get_slice("/", 0) != fac:
					why = "model of another army"
				elif _alnum(mname) == _alnum(title):
					why = ""
				elif _alnum(title).ends_with(_alnum(mname)):
					why = "right unit, source army's rank in the name"
				else:
					why = "name is another army's unit"
				var id := "%d|%s|%d" % [w, c["src"], int(c.get("u", 0))]
				if why != "":
					bad_cards += 1
					bad[id] = {"wave": w, "army": str(CampaignAges.skin_def(art).get("army", "")), "art": art, "title": title,
						"model": key, "model_name": mname, "why": why, "card": c}
				seen[id] = true
	var ids := bad.keys()
	ids.sort_custom(func(a, b): return int(bad[a]["wave"]) < int(bad[b]["wave"]) or (int(bad[a]["wave"]) == int(bad[b]["wave"]) and a < b))
	var why_n := {}
	for id in ids:
		var B: Dictionary = bad[id]
		why_n[B["why"]] = int(why_n.get(B["why"], 0)) + 1
		print("w%d %s  \"%s\"  ->  %s (%s): %s" % [B["wave"], B["army"], B["title"], B["model"], B["model_name"], B["why"]])
	print("CENSUS cards=%d mismatched_cards=%d distinct_units=%d mismatched_units=%d %s" % [cards, bad_cards, seen.size(), ids.size(), JSON.stringify(why_n)])
	var out := OS.get_environment("CENSUS_OUT")
	if out != "":
		var L: Array = []
		for id in ids:
			L.append(bad[id])
		var f := FileAccess.open(out, FileAccess.WRITE)
		f.store_string(JSON.stringify(L, " "))
	quit()
