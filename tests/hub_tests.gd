extends SceneTree
## Headless tests for what carries over between runs (no Town any more): the Binder's pages and slots
## (scripts/deck/binder_rules.gd, data/deck/binder.json), a finished run's record (Progress.finish_deck_run), and old
## saves: the retired Town, its coin, raids and heroes are dropped while the binder, the King, the records, the settings
## and the campaign progress are kept (Progress.ensure, BinderRules.migrate, CampaignAges.remap_profile).
## Run: godot --headless --path . --script tests/hub_tests.gd

var fails := 0
var checks := 0
var db: DataDB


func ok(cond: bool, msg: String) -> void:
	checks += 1
	if not cond:
		fails += 1
		print("FAIL: ", msg)


func _init() -> void:
	db = DataDB.new()
	test_pages()
	test_binder()
	test_finish_run()
	test_old_town_save()
	test_old_binder()
	test_old_timeline()
	test_town_gone()
	test_title_scenes()
	print("hub tests: %d checks, %d failures" % [checks, fails])
	quit(1 if fails > 0 else 0)


## A brand-new profile (bpa only), as a load leaves it.
func profile() -> Dictionary:
	var p := {"bpa": Progress.fresh()}
	Progress.ensure(p, db)
	return p


func test_pages() -> void:
	var P := BinderRules.pages()
	var kinds := {}
	for pg in P:
		kinds[str(pg.get("kind", ""))] = int(kinds.get(str(pg.get("kind", "")), 0)) + 1
	var armies := {}
	for st in db.campaign["waves"]:
		armies[str(db.campaign["waves"][st]["fid"])] = true
	ok(str(P[0]["id"]) == "age1" and int(kinds.get("troops", 0)) == 10 and int(kinds.get("army", 0)) == armies.size() and str(P[-1]["id"]) == "retired",
		"pages: the troops of each age, one per army, then the Retired (%s)" % str(kinds))
	var all_slots := {}
	var dup := false
	for pg in P:
		for s in pg["slots"]:
			dup = dup or all_slots.has(s)
			all_slots[s] = true
	ok(not dup, "every slot is on one page")
	var nrec := 0
	for id in db.deck_rec["units"]:
		nrec += 1
		if not all_slots.has("recruit:" + str(id)):
			nrec = -999
	ok(nrec == db.deck_rec["units"].size(), "every troop and retired card has a slot")
	var nboss: int = db.campaign["bosses"].size()
	ok(all_slots.size() == db.deck_rec["units"].size() + db.deck_m.size() + nboss + armies.size() * 5, "every boss and each army's five units have slots")
	var troy := BinderRules.page_def("army_troy")
	ok(JSON.stringify(troy["slots"]) == JSON.stringify(["commander:troy@3", "faction:troy:0", "faction:troy:1", "faction:troy:2", "faction:troy:3", "faction:troy:4"]),
		"the Trojan page holds Hector and his army")
	ok(not BinderRules.pages().any(func(pg): return (pg as Dictionary).has("reward")), "pages pay no coin (the Treasury is gone)")


func test_binder() -> void:
	var cmd := DeckCards.make(db, "commander", "troy", 0, "legendary")
	cmd["skin"] = 3
	ok(BinderRules.slot_id(cmd) == "commander:troy@3" and BinderRules.slot_id(DeckCards.make(db, "recruit", "hoplite", 0, "rare")) == "recruit:hoplite", "cards map to slots")
	ok(BinderRules.slot_id({"src": "basic", "id": "x", "u": 0, "r": "common"}) == "", "era basics aren't collected")
	var p := profile()
	var r := BinderRules.add(p, cmd)
	ok(r["new"] and str(r["page"]) == "army_troy" and (r["completed"] as Array).is_empty(), "a new slot fills")
	ok(not BinderRules.add(p, cmd)["new"], "a duplicate isn't new")
	var pr := BinderRules.page_progress(p, "army_troy")
	ok(int(pr["have"]) == 1 and int(pr["total"]) == 6 and not pr["complete"], "page progress: 1 of 6")
	var done: Array = []
	for u in 5:
		var c := DeckCards.make(db, "faction", "troy", u, "rare")
		c["skin"] = 2 + u  # captured at any stage, the unit fills its army's slot
		done.append_array(BinderRules.add(p, c)["completed"])
	ok(BinderRules.page_progress(p, "army_troy")["complete"] and done == ["army_troy"], "the last card completes the page, once")
	var mon := DeckCards.make(db, "monster", "ash_hexer", 0, "rare")
	var mr := BinderRules.add(p, mon)
	ok(BinderRules.slot_ids(mon) == ["monster:ash_hexer"] and (mr["slots"] as Array).size() == 1 and str(mr["page"]) == "retired", "a Warband card fills its Retired slot")
	var rare := DeckCards.make(db, "recruit", "hoplite", 0, "epic")
	BinderRules.add(p, DeckCards.make(db, "recruit", "hoplite", 0, "common"))
	BinderRules.add(p, rare)
	ok(str(p["bpa"]["binder_v2"]["slots"]["recruit:hoplite"]["best"]) == "epic" and int(p["bpa"]["binder_v2"]["slots"]["recruit:hoplite"]["n"]) == 2,
		"a pocket keeps its best rarity and counts copies")
	var T := BinderRules.total(p)
	ok(T.x == 8 and T.y == 501, "the whole binder's count (%d / %d)" % [T.x, T.y])
	test_variants(p)


## The Binder's variants (cosmetic): every rarity a card can come in, every honour finish and Valour, and which are held.
func test_variants(p: Dictionary) -> void:
	var V := BinderRules.variants(db, p, "recruit:hoplite")
	var wc := BinderRules.variants(db, p, "recruit:war_chariot").filter(func(v): return v["k"] == "r").map(func(v): return v["id"])
	ok(wc == ["rare", "epic", "legendary", "mythic", "secret"] and V.filter(func(v): return v["k"] == "r").size() == 7,
		"a troop comes in its own rarity and every one above %s" % [wc])
	ok(V.filter(func(v): return v["k"] == "f").size() == CardFinish.data()["finishes"].size() and V.filter(func(v): return v["k"] == "v").size() == 1,
		"and in every honour finish and Valour")
	ok(V.all(func(v): return str(v["hint"]) != ""), "every variant says where it drops")
	var C := BinderRules.variants(db, p, "commander:troy@3")
	ok(C.filter(func(v): return v["k"] == "r").map(func(v): return v["id"]) == ["legendary"] and not C.any(func(v): return v["k"] == "v"),
		"a boss comes only as Legendary, never with Valour")
	var e := BinderRules.entry(p, "recruit:hoplite")
	ok(BinderRules.holds(e, {"k": "r", "id": "common"}) and BinderRules.holds(e, {"k": "r", "id": "epic"}) and not BinderRules.holds(e, {"k": "r", "id": "rare"}),
		"a pocket remembers every rarity held, not just the best")
	var h := DeckCards.make(db, "recruit", "hoplite", 0, "legendary")
	h["hon"] = "fire"
	h["val"] = true
	var before := BinderRules.variant_count(db, p, "recruit:hoplite")
	BinderRules.add(p, h)
	var after := BinderRules.variant_count(db, p, "recruit:hoplite")
	ok(after.x == before.x + 3 and after.y == before.y and BinderRules.holds(BinderRules.entry(p, "recruit:hoplite"), {"k": "f", "id": "fire"}),
		"a Legendary Fire Valour copy adds three variants (%s -> %s)" % [before, after])
	ok(BinderRules.held({"n": 1, "best": "rare", "hon": "holo"}, "r") == ["rare"] and BinderRules.held({"n": 1, "best": "rare", "hon": "holo"}, "f") == ["holo"],
		"an older save's pocket holds its best copy's variants")
	ok(BinderRules.variants(db, p, "monster:ash_hexer").map(func(v): return v["id"]) == ["rare"], "a retired card's variants are the ones held")
	var TV := BinderRules.total_variants(db, p)
	ok(TV.y > 501 * 10 and TV.x >= 8, "the whole binder's variants (%d / %d)" % [TV.x, TV.y])
	ok(BinderRules.collection_bonus(p) == BinderRules.collection_bonus(p.duplicate(true)), "variants change no bonus")


func test_finish_run() -> void:
	var p := profile()
	var b: Dictionary = p["bpa"]
	var run := DeckRun.new(db, 11)
	for rid in ["spear_band", "club_band", "slingers"]:  # (a run starts with no troops: a first muster)
		run.add_card(DeckCards.make(db, "recruit", rid, 0, str(db.deck_rec["units"][rid]["r"])))
	ok(run.roster_log.size() == run.stacks.size() and run.stacks.size() == 3, "the run logs every company it fields")
	var sid0 := int(run.stacks[0]["sid"])
	var res := {}
	for s in run.stacks:
		res[int(s["sid"])] = {"troops": int(s["troops"]), "lost": 0, "kills": 30 if int(s["sid"]) == sid0 else 5}
	for w in [1, 2, 3]:
		run.wave = w
		run.state = "combat"
		run.finish_wave({"stacks": res, "camp_dmg": 0, "king_dead": false})
	run.conquered[3] = true
	var gold := int(b["gold"])
	var out := Progress.finish_deck_run(db, b, run)
	ok(int(b["gold"]) == gold + int(out["gold"]) and int(out["gold"]) > 0, "the spoils are banked as gold for the Armoury")
	ok(not out.has("town") and not out.has("materials") and not b.has("town"), "no Treasury coin, no materials, no town")
	ok(b["journal"]["stages"].has("3"), "conquered stages go in the journal")
	ok(not (out["binder_new"] as Array).is_empty() and b["binder_v2"]["slots"].has(BinderRules.slot_id(run.stacks[0]["card"])), "the run's cards fill binder slots")
	ok(not b.has("heroes_v2"), "no hero offer")
	ok(int(b["runs"]) == 1 and b["hall"].size() == 1, "the run is in the records")


## A save from the Town's days: its town (buildings, Treasury coin, a raid at the gates, a hero offer), its hero
## collection and an old village are dropped; the binder, the King, the records, the settings and the journal stay.
func test_old_town_save() -> void:
	var b := Progress.fresh()
	b["timeline"] = CampaignAges.TIMELINE
	b["town"] = {"v": 1, "era": 4, "coin": 9000, "buildings": [{"id": 1, "type": "barracks", "level": 2}],
		"raid": {"at": 1.0, "deadline": 2.0, "era": 4, "stage": 14, "troops": 54}, "hero_offer": {"card": {"src": "recruit", "id": "hoplite"}},
		"guard": "egypt", "equipped": ["sandstorm"], "king_hp_flat": 60.0, "camp_refund": {"coin": 100, "vitality": 3, "gold": 200}}
	b["heroes_v2"] = [{"id": 1, "card": {"src": "faction", "id": "troy", "u": 1, "r": "epic", "skin": 3}, "kills": 9}]
	b["village"] = {"residents": [], "buildings": {"lumber": true}}
	b["binder_v2"] = {"slots": {"faction:troy:1": {"n": 1, "best": "epic"}, "commander:troy@3": {"n": 2, "best": "legendary"}},
		"claimed": {"army_troy": true}, "layout": 3}
	b["journal"]["stages"] = {"3": 1, "14": 2}
	b["records"]["extractions"] = 4
	b["hall"] = [{"deck": true, "won": false, "waves": 12, "score": 1500}]
	var king := KingLook.random(db, 7)
	king["created"] = true
	b["king"] = king
	b["gold"] = 321
	var p := {"bpa": b, "settings": {"music": false, "ui_scale": 1.2}}
	var note := Progress.ensure(p, db)
	ok(not b.has("town") and not b.has("heroes_v2") and not b.has("village"), "the Town, its heroes and the old village are dropped")
	ok(b["binder_v2"]["slots"].size() == 2 and int(b["binder_v2"]["slots"]["commander:troy@3"]["n"]) == 2, "the binder is kept")
	ok(b["journal"]["stages"] == {"3": 1, "14": 2} and int(b["records"]["extractions"]) == 4 and b["hall"].size() == 1, "the journal and records are kept")
	ok(b["king"] == king and int(b["gold"]) == 321, "the King and his Armoury gold are kept")
	ok(p["settings"]["music"] == false, "the settings are kept")
	ok(note == "", "no note about refunds or coin")
	var before := JSON.stringify(b)
	Progress.ensure(p, db)
	ok(JSON.stringify(b) == before, "loading again changes nothing")


## An old (v0.0.84) binder: era pages, stage-tagged units, old recruit ids.
func test_old_binder() -> void:
	var po := {"bpa": Progress.fresh()}
	po["bpa"]["timeline"] = CampaignAges.TIMELINE
	po["bpa"]["binder_v2"] = {"slots": {"recruit:militia_archer": {"n": 2, "best": "rare"}, "recruit:assyrian_archers": {"n": 1, "best": "common"},
		"recruit:tax_collector": {"n": 1, "best": "common"}, "commander:troy@3": {"n": 1, "best": "legendary"}}, "claimed": {"era_troy": true}}
	var B: Dictionary = po["bpa"]["binder_v2"]
	for u in 5:
		B["slots"]["faction:troy:%d@3" % u] = {"n": 1, "best": "epic"}
	Progress.ensure(po, db)
	var S: Dictionary = B["slots"]
	ok(S.has("recruit:assyrian_archers") and int(S["recruit:assyrian_archers"]["n"]) == 3 and str(S["recruit:assyrian_archers"]["best"]) == "rare" and not S.has("recruit:militia_archer"),
		"old recruit slots move to the troop that took them over")
	ok(S.has("recruit:tax_collector") and BinderRules.page_of("recruit:tax_collector") == "retired", "a cut card keeps its slot on the Retired page")
	ok(S.has("faction:troy:0") and not S.has("faction:troy:0@3") and BinderRules.page_progress(po, "army_troy")["complete"], "captured units lose their stage tag")
	var before := JSON.stringify(B)
	Progress.ensure(po, db)
	ok(JSON.stringify(B) == before, "the binder migration runs once")
	# a renamed army: its binder slots and journal entries move to the new id
	var pr := {"bpa": {"journal": {"stages": {}, "factions": {"nazi_german_army": 2, "german_wehrmacht": 1}},
		"binder_v2": {"slots": {"faction:nazi_german_army:3@72": {"n": 1, "best": "rare"}, "commander:nazi_german_army@72": {"n": 2, "best": "epic"}}}}}
	Progress.ensure(pr, db)
	var b: Dictionary = pr["bpa"]
	ok(b["journal"]["factions"] == {"german_wehrmacht": 3} and b["binder_v2"]["slots"].has("faction:german_wehrmacht:3")
		and b["binder_v2"]["slots"].has("commander:german_wehrmacht@72"), "a renamed army keeps its journal and binder entries")


## A save from before the Age of Myth (no bpa.timeline): its conquered stages move onto the new timeline (a cut stage won
## stays won as an Endless territory); a raid that was waiting at the gates goes with the Town. Once only.
func test_old_timeline() -> void:
	var b := Progress.fresh()
	b["journal"]["stages"] = {"3": 1, "9": 2, "15": 1, "40": 1, "72": 3}
	b["binder_v2"] = {"slots": {"commander:troy@3": {"n": 1, "best": "rare"}}}
	b["town"] = {"raid": {"at": 1.0, "deadline": 2.0, "era": 2, "stage": 15, "troops": 40}}
	var p := {"bpa": b}
	Progress.ensure(p, db)
	var J: Dictionary = b["journal"]
	ok(int(b["timeline"]) == CampaignAges.TIMELINE and J["stages"] == {"3": 1, "14": 1, "46": 1, "74": 3}
		and J.get("endless", {}) == {"9": 2}, "an old save's stages land on the new timeline %s %s" % [J["stages"], J.get("endless", {})])
	ok(b["binder_v2"]["slots"].has("commander:troy@3") and not b.has("town"), "binder slots key on art ids and need nothing; the raid is gone")
	Progress.ensure(p, db)
	ok(J["stages"] == {"3": 1, "14": 1, "46": 1, "74": 3}, "the remap runs once")


## The Town's code, data and art are gone; the building sources stay for the battlefield ruins.
func test_town_gone() -> void:
	for path in ["res://scripts/town/town_rules.gd", "res://scripts/town/town_view.gd", "res://data/town/town.json", "res://assets/gen/town/folk.json"]:
		ok(not FileAccess.file_exists(path), "%s is gone" % path)
	ok(FileAccess.file_exists("res://data/deck/binder.json") and ResourceLoader.exists("res://scripts/deck/binder.gd"), "the Binder lives in scripts/deck")
	ok(not db.econ.has("buildings") and not db.econ["haul"].has("materials"), "no village buildings or materials in the economy")


## The title backdrop's scenes (UIKit.title_scene, tools/gen_title_art.py): every scene is in the build, each
## 15-minute slot picks one, a slot never repeats the one before it, and over a day every scene comes up.
func test_title_scenes() -> void:
	for id in UIKit.TITLE_SCENES:
		ok(ResourceLoader.exists("res://assets/gen/ui/title/%s.webp" % id), "title scene %s in the build" % id)
	var seen := {}
	var prev := UIKit.title_scene(999)
	for slot in range(1000, 1096):
		var p := UIKit.title_scene(slot)
		ok(p != "" and p != prev, "slot %d picks a new scene (%s after %s)" % [slot, p, prev])
		seen[p] = true
		prev = p
	ok(seen.size() == UIKit.TITLE_SCENES.size(), "a day shows every scene (%d of %d)" % [seen.size(), UIKit.TITLE_SCENES.size()])
	ok(UIKit.title_scene(UIKit.title_slot()) != "", "now has a scene")
	# the 8-bit scenes (Settings > Title background: Pixel art) on the same shuffle
	for id in UIKit.PIXEL_SCENES:
		ok(ResourceLoader.exists("res://assets/gen/ui/key_art.png" if id == "key_art" else "res://assets/gen/ui/pixel/%s.png" % id), "pixel scene %s in the build" % id)
	var pseen := {}
	for slot in range(1000, 1060):
		pseen[UIKit.pixel_scene(slot)] = true
	ok(pseen.size() == UIKit.PIXEL_SCENES.size(), "the pixel scenes all come up (%d of %d)" % [pseen.size(), UIKit.PIXEL_SCENES.size()])
	ok(UIKit.title_backdrop(1000).ends_with(".webp"), "the low-poly scenes by default")
	# framing: the faces stay in shot on a wide phone (sky cropped instead), the host's middle on an upright one
	var r := CoverArt.region(Vector2(1280, 720), Vector2(844, 390), UIKit.TITLE_FOCUS)
	ok(r.end.y >= 719.0 and r.size.x >= 1279.0, "a wide phone keeps the whole width and the front rank (%s)" % r)
	r = CoverArt.region(Vector2(1280, 720), Vector2(390, 844), UIKit.TITLE_FOCUS)
	ok(absf(r.get_center().x - 640.0) < 1.0 and r.size.y >= 719.0, "an upright phone keeps the host's middle (%s)" % r)
	# the live title: every age's scene has data, and the battle has every model it uses; never in a headless run
	var D := TitleLive.data()
	for id in UIKit.TITLE_SCENES:
		var units: Array = D.get(id, {}).get("units", [])
		var missing := units.filter(func(u): return not Units3D.has(str(u[0])))
		ok(units.size() > 60 and missing.is_empty(), "live title %s: %d troops, all with models (%s)" % [id, units.size(), missing.slice(0, 2)])
	ok(not TitleLive.wanted("bronze"), "no live title in a headless run")
	# after giving up, the live title waits out a back-off (none after the first, a day after the second) and the old
	# for-good "title_still" switch no longer holds it back
	var now := Time.get_unix_time_from_system()
	ok(not TitleLive.waiting({"title_still": true}), "the old title_still switch is not for good")
	ok(not TitleLive.waiting({"title_slow": [1, now]}), "one give-up: the next visit tries again")
	ok(TitleLive.waiting({"title_slow": [2, now - 3600]}) and not TitleLive.waiting({"title_slow": [2, now - 25 * 3600]}),
		"two give-ups: a day's wait")
	ok(TitleLive.waiting({"title_slow": [5, now - 3 * 86400]}) and not TitleLive.waiting({"title_slow": [5, now - 8 * 86400]}),
		"more: a week's wait")
	# the loop starts on the still's own shot (tools/gen_title_art.py --stills films it there): over the front rank
	for id in UIKit.TITLE_SCENES:
		var s: Array = TitleLive.first_shot(D[id])
		var pos: Vector3 = s[0]
		ok(pos.z > 2.5 and pos.z < 4.5 and pos.y > 1.2 and (s[1] as Vector3).z < 0.0, "the still's shot for %s (%s)" % [id, s])
