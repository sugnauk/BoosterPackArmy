class_name ModelCrowd
extends Node3D
## A handful of 3D army units outside the battle sim (the enemy companies while planning, demos): one
## MultiMeshInstance3D per model, each instance looping its own clip (Idle, Walk, or Attack with a breath between
## swings), drawn with the battle's shader (shaders/unit_vat.gdshader) so they look exactly like the fighting units.

var items: Array = []  # {key, p: Vector3, yaw, s, clip, t, rate, col}
var _mmi := {}  # key -> MultiMeshInstance3D (the full model, casts no shadow)
var _shadow := {}  # key -> its shadow-only twin: the model's lightest level of detail, same instances
var shadows := true
## Stand each unit on the land (its p.y is then a lift above the ground: UnitRender3D.ground_y, the map's hills). Off
## for crowds in a world of their own (the King creator's preview) or placed with their height already worked out.
var follow_ground := false


## Add one unit; false when the model is missing (draw its sprite instead). lod > 0 draws a lighter level of detail
## (Units3D.LODS: 1 about half the triangles, 2 a quarter), for crowds seen from afar (the live title's back ranks).
func add(key: String, p: Vector3, yaw: float, s: float, clip := Units3D.IDLE, col := Color.WHITE, t0 := -1.0, rate := 1.0, lod := 0) -> bool:
	var M := Units3D.model(key)
	if M.is_empty():
		return false
	var lods: Array = M.get("lods", [M["mesh"]])
	lod = clampi(lod, 0, lods.size() - 1)
	var mk := key if lod == 0 else "%s#%d" % [key, lod]
	if not _mmi.has(mk):
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = UnitRender3D._make_mm(lods[lod])
		mi.material_override = M["material"]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		_mmi[mk] = mi
		if shadows and UIKit.lights_on():
			var sh := MultiMeshInstance3D.new()
			sh.multimesh = UnitRender3D._make_mm(lods[lods.size() - 1])
			sh.material_override = M["material"]
			sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			add_child(sh)
			_shadow[mk] = sh
	var t := t0 if t0 >= 0.0 else fposmod(items.size() * 0.37, 2.0)
	items.append({"key": mk, "p": p, "yaw": yaw, "s": s * float(M["k"]), "clip": clip, "t": t, "rate": rate, "col": col})
	return true


func clear() -> void:
	items.clear()
	for k in _mmi:
		(_mmi[k] as Node).queue_free()
	_mmi.clear()
	for k in _shadow:
		(_shadow[k] as Node).queue_free()
	_shadow.clear()


func _process(delta: float) -> void:
	var per := {}
	for it in items:
		it["t"] = float(it["t"]) + delta * float(it["rate"])
		if not per.has(it["key"]):
			per[it["key"]] = []
		per[it["key"]].append(it)
	var S := UnitRender3D.STRIDE
	for key in _mmi:
		var mi: MultiMeshInstance3D = _mmi[key]
		var L: Array = per.get(key, [])
		if mi.multimesh.instance_count < L.size():
			mi.multimesh.instance_count = L.size() + 8
		mi.multimesh.visible_instance_count = L.size()
		var b := PackedFloat32Array()
		b.resize(mi.multimesh.instance_count * S)
		for q in L.size():
			var it: Dictionary = L[q]
			var o := q * S
			var s: float = it["s"]
			var bs := Basis(Vector3.UP, float(it["yaw"])).scaled(Vector3(s, s, s))
			var p: Vector3 = it["p"]
			if follow_ground:
				p.y += UnitRender3D.ground_y(p.x, p.z)
			var clip: int = it["clip"]
			var t: float = it["t"]
			if clip == Units3D.ATTACK:
				# swing, then a breath at rest before the next (an item's "rest", else half a second)
				t = fposmod(t, Units3D.clip_len(Units3D.ATTACK) + float(it.get("rest", 0.5)))
			var r := Units3D.rows(clip, t)
			var c: Color = it["col"]
			var vals := [bs.x.x, bs.y.x, bs.z.x, p.x, bs.x.y, bs.y.y, bs.z.y, p.y, bs.x.z, bs.y.z, bs.z.z, p.z, c.r, c.g, c.b, c.a, r.x, r.y, 0.0, 0.0]
			for k in S:
				b[o + k] = vals[k]
		if mi.multimesh.instance_count > 0:
			mi.multimesh.buffer = b
		var sh: MultiMeshInstance3D = _shadow.get(key)
		if sh != null:
			if sh.multimesh.instance_count != mi.multimesh.instance_count:
				sh.multimesh.instance_count = mi.multimesh.instance_count
			sh.multimesh.visible_instance_count = L.size()
			if sh.multimesh.instance_count > 0:
				sh.multimesh.buffer = b
