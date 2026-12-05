extends Node
## The POWER calibration's battles (tools/power_fit.py reads what this writes): every recruit card fights a strong
## reference wave as a quick battle, beside a fixed reference company (the king can't fall: the fight runs until the
## companies are spent), and its worth is the damage it deals plus what it
## adds to the reference company's damage (a support's auras count that way). Same seed and wave for every card.
##   godot --headless --path . res://tools/power_sims.tscn
## Env: PW_OUT (the CSV, default build/power_sims.csv), PW_WAVE (default 10), PW_ONLY (comma ids), PW_REF (hoplite).

const REF := "hoplite"
var wave := 10
var ref_id := REF


func frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func _ready() -> void:
	Engine.set_meta("headless_test", true)
	OS.set_environment("BOT_QUICK", "1")
	wave = int(OS.get_environment("PW_WAVE")) if OS.get_environment("PW_WAVE") != "" else 10
	ref_id = OS.get_environment("PW_REF") if OS.get_environment("PW_REF") != "" else REF
	var out := OS.get_environment("PW_OUT") if OS.get_environment("PW_OUT") != "" else "res://build/power_sims.csv"
	var ids: Array = Data.deck_rec["units"].keys()
	if OS.get_environment("PW_ONLY") != "":
		ids = OS.get_environment("PW_ONLY").split(",", false)
	var base := await avg("")
	printerr("baseline: ref dmg %.0f, time %.0f s" % [base["ref_dmg"], base["time"]])
	var f := FileAccess.open(out, FileAccess.WRITE)
	f.store_line("id,r,age,cls,cat,n,hp,dmg,iv,rng,speed,shield,fx,power_old,own_dmg,ref_dmg,ref_base,kills,lost,time,outcome")
	var t0 := Time.get_ticks_msec()
	for i in ids.size():
		var id := str(ids[i])
		var U: Dictionary = Data.deck_rec["units"][id]
		var c := DeckCards.make(Data, "recruit", id, 0, str(U["r"]))
		var st := DeckCards.stats(Data, c)
		var sq := DeckCards.sim_squad(Data, c)
		var R := await avg(id)
		var fx := "|".join((st["fx"] as Array).map(func(e): return str(e["k"])))
		f.store_line("%s,%s,%d,%s,%s,%d,%.3f,%.3f,%.3f,%.2f,%.2f,%.3f,%s,%d,%.1f,%.1f,%.1f,%d,%d,%.1f,%s" % [id, str(U["r"]), int(U["age"]),
			str(U["cls"]), DeckCards.cat(Data, c), int(c["n"]), float(st["hp"]), float(st["dmg"]), float(st.get("iv", 1.0)), float(st["rng"]),
			float(sq.get("speed", 62)), float(st.get("shield", 0.0)), fx, DeckCards.power(Data, c, -1, -1.0, true), R["own_dmg"], R["ref_dmg"], base["ref_dmg"],
			int(R["kills"]), int(R["lost"]), R["time"], R["outcome"]])
		f.flush()
		printerr("%3d/%d %-22s %-9s own %7.0f ref %7.0f (%.0fs)" % [i + 1, ids.size(), id, str(U["r"]), R["own_dmg"], R["ref_dmg"], (Time.get_ticks_msec() - t0) / 1000.0])
	f.close()
	get_tree().quit(0)


## The battle on each seed (PW_SEEDS, default 2024,7), averaged.
func avg(id: String) -> Dictionary:
	var seeds := (OS.get_environment("PW_SEEDS") if OS.get_environment("PW_SEEDS") != "" else "2024,7").split(",", false)
	var out := {}
	for sd in seeds:
		var R := await duel(id, int(sd))
		for k in R:
			if R[k] is String:
				out[k] = R[k]
			else:
				out[k] = float(out.get(k, 0.0)) + float(R[k]) / seeds.size()
	return out


## One battle: the reference company (and the card, unless id is ""), the reference wave, quick, on autopilot.
func duel(id: String, seed_ := 2024) -> Dictionary:
	Game.save_path = "user://power_sims_profile.json"
	Game.new_profile()
	var king := KingLook.random(Data, 1)
	king["origin"] = "coastal"
	king["created"] = true
	Game.p["bpa"]["king"] = king
	var ds := DeckScreen.new(seed_)
	add_child(ds)
	await frames(3)
	ds.field.autopilot = true
	ds.field.quick = true
	ds.field.fixed_dt = 0.05
	var r := ds.run
	r.manual = false
	if not r.start_hand.is_empty():
		r.pick_start([0, 1, 2])
	ds._close_overlay()
	r.close_pack()
	r.pack = {}
	for s in r.stacks.duplicate():
		r.board.bench(int(s["sid"]))
	r.stacks.clear()
	r.pending.clear()
	r.retinue = -1
	r.wave = wave
	r.wins = wave - 1
	r.at_stage = wave - 1
	for k in range(1, wave):
		r.conquered[k] = true
	var ref := DeckCards.make(Data, "recruit", ref_id, 0, "common")
	var rsid := r.add_card(ref)
	var sid := -1
	if id != "":
		var U: Dictionary = Data.deck_rec["units"][id]
		var cc := DeckCards.make(Data, "recruit", id, 0, str(U["r"]))
		cc["split"] = 1  # (its own company even when it is the reference's kind)
		sid = r.add_card(cc)
	Battalions.organize(r, true)
	ds._changed()
	ds._start_wave()
	ds._tally_done()
	# the king can't fall here: the battle runs until the companies are spent, so a card's toughness counts too
	await frames(1)
	ds.field.sim.hp[0] = 1e7
	ds.field.sim.mhp[0] = 1e7
	var guard := 0
	var sim = ds.field.sim
	while ds.overlay == null and guard < 40000:
		guard += 1
		await get_tree().process_frame
		# the companies spent: the king falls (he only held the field so they could fight on), and the wave ends
		if sim.alive[0] == 1:
			var left := 0
			for i in range(1, sim.n):
				if sim.team[i] == 0 and sim.alive[i] == 1:
					left += 1
			if left == 0:
				sim._kill(0, -1, true)
	var rep: Dictionary = r.history[-1] if not r.history.is_empty() else {}
	var S: Dictionary = rep.get("stacks", {})
	var dm := func(k: int) -> float:
		return float(S[k]["stat"]["dmg"]) if S.has(k) else 0.0
	var L: Dictionary = ds.field.last_out
	var kills := 0
	var lost := 0
	if sid >= 0 and L.get("stacks", {}).has(sid):
		kills = int(L["stacks"][sid]["kills"])
		lost = int(L["stacks"][sid]["lost"])
	var res := {"own_dmg": dm.call(sid), "ref_dmg": dm.call(rsid), "kills": kills, "lost": lost, "time": float(L.get("time", 0.0)),
		"outcome": "king" if L.get("king_dead", false) else ("army" if L.get("army_lost", false) else str(L.get("outcome", "won")))}
	ds.queue_free()
	await frames(2)
	return res
