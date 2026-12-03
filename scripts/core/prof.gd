class_name Prof
## Timing hooks for the combat benchmark (tests/perf_bench.gd). Off by default: t() and add() then cost a static call
## and a branch, nothing is recorded. The benchmark turns `on`, and each frame take()s the microseconds spent per key.

static var acc := {}
static var on := false


static func t() -> int:
	return Time.get_ticks_usec() if on else 0


static func add(key: String, t0: int) -> void:
	if on:
		acc[key] = int(acc.get(key, 0)) + Time.get_ticks_usec() - t0


## A count or size for this frame (keys ending in "count" or ".n" are reported as numbers, not milliseconds).
static func put(key: String, v: int) -> void:
	if on:
		acc[key] = v


static func take() -> Dictionary:
	var a := acc
	acc = {}
	return a
