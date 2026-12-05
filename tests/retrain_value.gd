extends SceneTree
## Retraining vs fresh boosters (#72), measured: for each age II-X, what a gold piece buys as POWER (DeckCards.power,
## the rating on every card) through retraining a company that has fallen an age behind, against the shop's boosters
## at the same progression (the best two cards a booster lets you keep). Evidence only: nothing is enforced.
##   godot --headless --path . --script tests/retrain_value.gd
## The retrained company is a card of the previous age recruited at the progression the age was left at (scaled like
## a booster's), retrained by DeckRun.retrain itself into its first option.
## Env: RV_TRIALS (boosters opened per shop slot and age, default 12), RV_VET (the retrained company's seasoning,
## default 1.0; a veteran keeps it through a retrain, a fresh card starts at 1.0).

var db: DataDB


func _init() -> void:
	db = DataDB.new()
	var trials := int(OS.get_environment("RV_TRIALS")) if OS.get_environment("RV_TRIALS") != "" else 12
	var vet := float(OS.get_environment("RV_VET")) if OS.get_environment("RV_VET") != "" else 1.0
	var REC: Dictionary = db.deck_rec
	print("age | retrain: companies  power(med)  cost(med)  power gain(med)  gain/gold | booster: price(med)  best-2 power(med)  power/gold | retrain/booster")
	for a in range(2, 11):
		var r := DeckRun.new(db, 700 + a)
		r.manual = true
		for b in range(1, a):
			for w in r.age_stages(b):
				r.conquered[w] = true
				r.wins += 1
		r.wave = int(r.age_stages(a)[0])
		r.at_stage = r.wave - 1
		r._roll_shop()
		# retraining: every recruit troop of the previous age, as a full card of its own rarity
		var costs: Array = []
		var gains: Array = []
		var befores: Array = []
		for id in REC["units"]:
			var U: Dictionary = REC["units"][id]
			if bool(U.get("retired", false)) or bool(U.get("ascend", false)) or int(U.get("age", 0)) != a - 1:
				continue
			# a company recruited late in the previous age (scaled at that progression, as boosters scale their cards)
			var c := r.scale_card(DeckCards.make(db, "recruit", str(id), 0, str(U["r"])), maxi(1, r.wins))
			c["age"] = a - 1
			var sid := r.add_card(c)
			var s := r.stack(sid)
			if vet != 1.0:
				s["vet"] = float(s.get("vet", 1.0)) * vet
			var before := DeckCards.stack_power(db, s)
			var ro: Array = r.retrain_options(sid)
			var best := -1
			var bc := 0
			if not ro.is_empty():
				r.gold = 9999
				bc = int(ro[0]["cost"])
				if r.retrain(sid, str(ro[0]["id"])):
					best = DeckCards.stack_power(db, r.stack(sid))
			if best >= 0:
				costs.append(bc)
				gains.append(best - before)
				befores.append(before)
		# boosters: each slot of this round's shop, opened `trials` times; the two most powerful offers kept
		var prices: Array = []
		var pows: Array = []
		for i in r.shop.size():
			var e: Dictionary = r.shop[i]
			if str(e["kind"]) == "legend":
				continue
			for t in trials:
				r.gold = 9999
				r.pending.clear()
				var price := int(e["price"])
				r.buy(i)
				for s2 in r.shop:
					s2["price"] = int(s2["price"]) - int(r.REC["shop"].get("rise", 0))  # no rise: every trial at the round's price
				r.bought_round = 0
				var p := r.open_pack()
				var pw: Array = []
				for oc in p.get("offers", []):
					pw.append(DeckCards.power(db, oc))
				pw.sort()
				pw.reverse()
				var keep_n := int(p.get("keep_n", 2))
				var tot := 0
				for k in mini(keep_n, pw.size()):
					tot += int(pw[k])
				r.pack = {}
				prices.append(price)
				pows.append(tot)
		var rc := _med(costs)
		var rg := _med(gains)
		var bp := _med(prices)
		var bw := _med(pows)
		var rpg := rg / maxf(1.0, rc)
		var bpg := bw / maxf(1.0, bp)
		print("%3s | %9d  %10.0f  %9.0f  %15.0f  %9.2f | %19.0f  %17.0f  %10.2f | %5.2fx" % [_roman(a), costs.size(), _med(befores), rc, rg, rpg, bp, bw, bpg, rpg / maxf(0.001, bpg)])
	quit(0)


func _med(a: Array) -> float:
	if a.is_empty():
		return 0.0
	var b := a.duplicate()
	b.sort()
	return float(b[b.size() / 2])


func _roman(a: int) -> String:
	return ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"][a]
