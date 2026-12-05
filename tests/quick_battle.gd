extends "res://tests/deck_battle.gd"
## Quick battle faithfulness: the careful bot plays the same opening waves twice from the same seed, once on the full 3D
## battlefield and once as quick battles (QuickBattle: the same ticks without the presentation), and every wave must
## end the same: the winner, every company's troops, losses and kills, the battle's length, the king's kills, flanks,
## and the gold after it. Then the greedy bot (its boxes marching on drawn routes) likewise.
##   godot --headless --path . res://tests/quick_battle.tscn
## Env: QB_WAVES (careful, default 3), QB_GREEDY_WAVES (default 2; 0 skips it), QB_SLICE=0 skips the slice check
## (tests/slice_bench.gd run_checks). It also reports the wall-time speedup.


func _ready() -> void:
	get_tree().create_timer(1500.0).timeout.connect(func():
		printerr("FAIL: quick battle check timed out")
		get_tree().quit(1))
	Engine.set_meta("headless_test", true)
	FL = Data.deck_run["battle"]["flankers"]
	OS.set_environment("BOT_QUICK", "")  # each half sets the mode itself
	var waves := int(OS.get_environment("QB_WAVES")) if OS.get_environment("QB_WAVES") != "" else 3
	var greedy := int(OS.get_environment("QB_GREEDY_WAVES")) if OS.get_environment("QB_GREEDY_WAVES") != "" else 2
	await _compare("careful", waves)
	if greedy > 0:
		await _compare("greedy", greedy)
	# [slice] the vertical slice's check (issue #51): live bonds, deployments, the commander, the untouched baseline
	if OS.get_environment("QB_SLICE") != "0":
		await load("res://tests/slice_bench.gd").run_checks(self)
	printerr("quick battle: %d failures" % failures)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://deck_battle_profile%s.json" % OS.get_environment("BOT_TAG")))
	get_tree().quit(1 if failures > 0 else 0)


func _compare(what: String, waves: int) -> void:
	outcomes.clear()
	var t0 := Time.get_ticks_msec()
	await play(what, waves, 0)
	var full_s := (Time.get_ticks_msec() - t0) / 1000.0
	var A := outcomes.duplicate(true)
	outcomes.clear()
	t0 = Time.get_ticks_msec()
	await play(what, waves, 1)
	var quick_s := (Time.get_ticks_msec() - t0) / 1000.0
	var Q := outcomes.duplicate(true)
	check(A.size() == Q.size() and A.size() > 0, "%s: both runs fought the same number of waves (%d full, %d quick)" % [what, A.size(), Q.size()])
	for k in mini(A.size(), Q.size()):
		var a: Dictionary = A[k]
		var q: Dictionary = Q[k]
		var diff: Array = []
		for key in a:
			if str(a[key]) != str(q[key]):
				diff.append("%s: full %s, quick %s" % [key, str(a[key]), str(q[key])])
		check(diff.is_empty(), "%s wave %d: the quick battle ends exactly as the full one (%s, lost %d, %.1f s)%s" % [what, int(a["wave"]),
			"king fell" if a["king_dead"] else "won", int(a["lost"]), float(a["time"]), "" if diff.is_empty() else "\n      " + "\n      ".join(diff)])
	printerr("  %s: %d waves, full %.1fs, quick %.1fs (x%.1f overall, setup and shop included)" % [what, A.size(), full_s, quick_s, full_s / maxf(0.01, quick_s)])
