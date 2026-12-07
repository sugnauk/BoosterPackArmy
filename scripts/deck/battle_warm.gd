class_name BattleWarm
extends Node3D
## Draws, once and out of sight, everything the battle will draw later, so it is ready before it is needed. The web
## renderer (WebGL 2, the Compatibility renderer) compiles each shader the first time something is drawn with it, and
## keeps no compiled shaders between sessions: on the first wave of a session the blood on the ground, the gear the
## dead drop, the first ability, the boss's banner and the round's end embers each stopped the fight for a moment as
## they first appeared, mostly right at first contact. Wave 4 of the same session was smooth.
##
## While the field is planned (DeckField.rebuild) and again as the fight begins, the field scans its 3D world for every
## mesh, multimesh and particle system (the hidden ones too: ability pools, blood sheets), and adds the things it makes
## later (the gear, the boss's banner, the round's end bursts); each distinct material is drawn for HOLD frames as a
## copy shrunk to nothing just in front of the camera, PER_FRAME new ones a frame. Nothing shows (a copy is far smaller
## than a pixel) and nothing of the battle changes: the copies share the real meshes and materials. A 2D twin does the
## same for the overlay's shaders (the shots' multimeshes, the burning card).

const PER_FRAME := 6
const HOLD := 2
const TINY := 0.0005
## The materials made here for things that are made later (a material made in code takes its shader with it when it
## goes: kept, so the compiled shader stays for the session).
static var _keep: Array = []
static var _keep_by := {}

var _todo: Array = []  # GeometryInstance3D copies waiting to be shown
var _on: Array = []  # [copy, frames left]
var _seen := {}  # what has been queued (material, kind, shadow) -> true
var warmed := 0  # copies drawn (tests, the benchmark)
var canvas: Node2D  # the overlay's twin (WarmCanvas)


## A material made once for the session from a recipe (a BaseMaterial3D's shader lives while one of its materials does).
static func kept(key: String, make: Callable) -> Material:
	if not _keep_by.has(key):
		var m: Material = make.call()
		_keep_by[key] = m
		_keep.append(m)
	return _keep_by[key]


func _ready() -> void:
	process_priority = 1000  # (after the camera has moved this frame)
	top_level = true


## Queue a copy of every drawn thing under root (hidden ones included) whose look has not been warmed yet.
func scan(root: Node) -> void:
	if root == null:
		return
	for n in root.find_children("*", "GeometryInstance3D", true, false):
		if n == self or is_ancestor_of(n):
			continue
		var g := n as GeometryInstance3D
		var shadow := g.cast_shadow
		if g is MultiMeshInstance3D:
			var mm := (g as MultiMeshInstance3D).multimesh
			if mm != null and mm.mesh != null:
				for m in _mats(g, mm.mesh):
					add_multi(mm.mesh, m, mm.transform_format == MultiMesh.TRANSFORM_3D, mm.use_colors, mm.use_custom_data, shadow)
		elif g is MeshInstance3D:
			var mesh := (g as MeshInstance3D).mesh
			if mesh != null:
				for m in _mats(g, mesh):
					add_mesh(mesh, m, shadow)
		elif g is CPUParticles3D:
			var pm := (g as CPUParticles3D).mesh
			if pm != null:
				for m in _mats(g, pm):
					add_multi(pm, m, true, true, true, shadow)  # (how CPUParticles3D draws: a multimesh with colours and data)


static func _mats(g: GeometryInstance3D, mesh: Mesh) -> Array:
	if g.material_override != null:
		return [g.material_override]
	var out := []
	for s in mesh.get_surface_count():
		var m: Material = (g as MeshInstance3D).get_surface_override_material(s) if g is MeshInstance3D else null
		if m == null:
			m = mesh.surface_get_material(s)
		if m != null and not m in out:
			out.append(m)
	if out.is_empty():
		out.append(null)  # (the default material: a shader of its own too)
	return out


## Queue a mesh drawn with this material (null: the mesh's own).
func add_mesh(mesh: Mesh, mat: Material, shadow := GeometryInstance3D.SHADOW_CASTING_SETTING_OFF) -> void:
	var key := "m|%s|%d" % [str(mat.get_rid()) if mat else "-", shadow]
	if _seen.has(key):
		return
	_seen[key] = true
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.cast_shadow = shadow
	_todo.append(mi)


## Queue a one-instance multimesh of this format (a particle system's, a pool's).
func add_multi(mesh: Mesh, mat: Material, t3d: bool, colors: bool, custom: bool, shadow := GeometryInstance3D.SHADOW_CASTING_SETTING_OFF) -> void:
	var key := "mm|%s|%s%s%s|%d" % [str(mat.get_rid()) if mat else "-", t3d, colors, custom, shadow]
	if _seen.has(key):
		return
	_seen[key] = true
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D if t3d else MultiMesh.TRANSFORM_2D
	mm.use_colors = colors
	mm.use_custom_data = custom
	mm.mesh = mesh
	mm.instance_count = 1
	if colors:
		mm.set_instance_color(0, Color(1, 1, 1, 1))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = mat
	mi.cast_shadow = shadow
	_todo.append(mi)


func pending() -> int:
	return _todo.size() + _on.size()


func _process(_d: float) -> void:
	if _todo.is_empty() and _on.is_empty():
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	# just past the near plane, in the middle of the view, shrunk far below a pixel
	global_transform = Transform3D(cam.global_basis.scaled(Vector3.ONE * TINY), cam.global_position - cam.global_basis.z * (cam.near + 0.05))
	var keep: Array = []
	for e in _on:
		e[1] = int(e[1]) - 1
		if int(e[1]) <= 0:
			(e[0] as Node).queue_free()
		else:
			keep.append(e)
	_on = keep
	for q in mini(PER_FRAME, _todo.size()):
		var n: GeometryInstance3D = _todo.pop_front()
		add_child(n)
		_on.append([n, HOLD])
		warmed += 1


## The overlay's twin: draws each 2D look the fight will use (the shots' multimesh format, the canvas shaders of the
## card moments) for a few frames, far smaller than a pixel.
class WarmCanvas extends Node2D:
	var mms: Array = []  # MultiMesh
	var mats: Array = []  # canvas ShaderMaterial
	var _left := 0
	var _items: Array = []

	func go(frames := 3) -> void:
		_left = frames
		for it in _items:
			(it as Node).queue_free()
		_items = []
		for m in mats:
			var p := Polygon2D.new()
			p.polygon = PackedVector2Array([Vector2.ZERO, Vector2(0.01, 0), Vector2(0, 0.01)])
			p.material = m
			add_child(p)
			_items.append(p)
		queue_redraw()

	func _process(_d: float) -> void:
		if _left <= 0:
			return
		_left -= 1
		queue_redraw()
		if _left == 0:
			for it in _items:
				(it as Node).queue_free()
			_items = []

	func _draw() -> void:
		if _left <= 0:
			return
		for mm in mms:
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE * 0.001)
			draw_multimesh(mm, null)
		draw_set_transform(Vector2.ZERO)
