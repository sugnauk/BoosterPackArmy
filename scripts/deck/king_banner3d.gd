class_name KingBanner3D
extends MeshInstance3D
## The King's banner in battle: his coat of arms (Heraldry: the field, the division in the second colour, the charge in
## its tincture) on a cloth hung from a crossbar on a pole, built as low-poly flat facets like the units and the props.
## No texture: the division and the charge are flat polygons laid on the cloth (vector shapes, never the 16x20 pixel
## shield), lit facet by facet and stirring in the wind (shaders/king_banner.gdshader). Built at the origin, the pole
## at x = 0 on the ground and the cloth flying toward +X, `h` world units tall; DeckField places and turns it each frame.

const CLOTH_W := 0.36  # the cloth's width, as a share of the pole's height
const CLOTH_H := 0.5   # its height (to the tip of its point)
const POINT := 0.2     # how far the point of its foot drops below its sides (a share of its height)

## Vector charges in a [-1, 1] box (y down): each is a list of polygons (flat facets after triangulation).
const CHARGES := {
	"crown": [[[-0.8, 0.55], [0.8, 0.55], [0.92, -0.55], [0.45, -0.05], [0.0, -0.75], [-0.45, -0.05], [-0.92, -0.55]],
		[[-0.85, 0.62], [0.85, 0.62], [0.85, 0.85], [-0.85, 0.85]]],
	"lion": [[[-0.35, -0.85], [0.05, -0.95], [0.3, -0.7], [0.15, -0.45], [0.4, -0.2], [0.75, -0.55], [0.7, -0.2], [0.45, 0.15],
		[0.55, 0.85], [0.3, 0.85], [0.2, 0.35], [-0.15, 0.4], [-0.3, 0.85], [-0.55, 0.85], [-0.45, 0.2], [-0.75, 0.0],
		[-0.9, 0.55], [-0.95, 0.1], [-0.65, -0.2], [-0.35, -0.35], [-0.5, -0.6]]],
	"eagle": [[[0.0, -0.95], [0.18, -0.7], [0.2, -0.35], [0.95, -0.75], [0.8, -0.15], [0.3, 0.15], [0.35, 0.55], [0.15, 0.4],
		[0.0, 0.9], [-0.15, 0.4], [-0.35, 0.55], [-0.3, 0.15], [-0.8, -0.15], [-0.95, -0.75], [-0.2, -0.35], [-0.18, -0.7]]],
	"tower": [[[-0.65, 0.9], [0.65, 0.9], [0.5, -0.45], [0.7, -0.45], [0.7, -0.9], [0.4, -0.9], [0.4, -0.7], [0.15, -0.7],
		[0.15, -0.9], [-0.15, -0.9], [-0.15, -0.7], [-0.4, -0.7], [-0.4, -0.9], [-0.7, -0.9], [-0.7, -0.45], [-0.5, -0.45]]],
	"sword": [[[0.0, -0.98], [0.12, -0.8], [0.12, 0.3], [-0.12, 0.3], [-0.12, -0.8]],
		[[-0.6, 0.3], [0.6, 0.3], [0.6, 0.45], [-0.6, 0.45]],
		[[-0.08, 0.45], [0.08, 0.45], [0.08, 0.75], [-0.08, 0.75]],
		[[0.0, 0.72], [0.17, 0.85], [0.0, 0.98], [-0.17, 0.85]]],
	"star": [],  # built: five points
	"wolf": [[[-0.75, -0.95], [-0.35, -0.5], [0.35, -0.5], [0.75, -0.95], [0.72, -0.2], [0.5, 0.15], [0.25, 0.75], [0.0, 0.92],
		[-0.25, 0.75], [-0.5, 0.15], [-0.72, -0.2]]],
	"dragon": [[[0.85, -0.85], [0.6, -0.4], [0.75, -0.3], [0.35, 0.0], [0.6, 0.55], [0.25, 0.4], [0.1, 0.8], [-0.2, 0.45],
		[-0.65, 0.75], [-0.95, 0.35], [-0.55, 0.4], [-0.35, 0.05], [-0.7, -0.15], [-0.85, -0.6], [-0.3, -0.3], [0.1, -0.35],
		[0.45, -0.6]]],
	"cross": [[[-0.2, -0.95], [0.2, -0.95], [0.2, -0.25], [0.9, -0.25], [0.9, 0.15], [0.2, 0.15], [0.2, 0.95], [-0.2, 0.95],
		[-0.2, 0.15], [-0.9, 0.15], [-0.9, -0.25], [-0.2, -0.25]]],
	"tree": [[[0.0, -0.98], [0.55, -0.35], [0.3, -0.35], [0.8, 0.3], [0.12, 0.3], [0.12, 0.62], [0.4, 0.62], [0.4, 0.82],
		[-0.4, 0.82], [-0.4, 0.62], [-0.12, 0.62], [-0.12, 0.3], [-0.8, 0.3], [-0.3, -0.35], [-0.55, -0.35]]],
	"sun": [],  # built: a disc and eight rays
}

var top := 1.0
var span := 0.5
var mat: ShaderMaterial


## The banner of `arms` (Heraldry's dictionary), `h` world units tall.
func build(db: DataDB, arms: Dictionary, h: float) -> KingBanner3D:
	var field := Heraldry._col(db, int(arms.get("field", 0)))
	var field2 := Heraldry._col(db, int(arms.get("field2", 1)))
	var tinc := Heraldry._tinc(db, int(arms.get("tincture", 0)))
	mesh = make_mesh(field, field2, tinc, str(arms.get("division", "plain")), str(arms.get("charge", "none")), h)
	top = h * 0.9
	span = h * CLOTH_W
	if mat == null:
		mat = ShaderMaterial.new()
		mat.shader = load("res://shaders/king_banner.gdshader")
	mat.set_shader_parameter("top", top)
	mat.set_shader_parameter("span", span)
	mat.set_shader_parameter("phase", randf() * TAU)
	material_override = mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if UIKit.lights_on() else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return self


## The cloth's outline in cloth space (u across from the pole 0..1, v down from the crossbar 0..1).
static func cloth_outline() -> PackedVector2Array:
	return PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1.0 - POINT), Vector2(0.5, 1.0), Vector2(0, 1.0 - POINT)])


## The second colour's polygons of a division, in cloth space (clipped to the cloth by the caller).
static func division_polys(div: String) -> Array:
	const BIG := 2.0
	match div:
		"pale":
			return [PackedVector2Array([Vector2(0.5, -1), Vector2(BIG, -1), Vector2(BIG, BIG), Vector2(0.5, BIG)])]
		"fess":
			return [PackedVector2Array([Vector2(-1, 0.45), Vector2(BIG, 0.45), Vector2(BIG, BIG), Vector2(-1, BIG)])]
		"quarterly":
			return [PackedVector2Array([Vector2(0.5, -1), Vector2(BIG, -1), Vector2(BIG, 0.45), Vector2(0.5, 0.45)]),
				PackedVector2Array([Vector2(-1, 0.45), Vector2(0.5, 0.45), Vector2(0.5, BIG), Vector2(-1, BIG)])]
		"chevron":
			return [PackedVector2Array([Vector2(-1, -0.25), Vector2(0.5, 0.62), Vector2(BIG, -0.25), Vector2(BIG, BIG), Vector2(-1, BIG)])]
		"saltire":
			var w := 0.09
			return [PackedVector2Array([Vector2(-w, 0), Vector2(w, 0), Vector2(1 + w, 1), Vector2(1 - w, 1)]),
				PackedVector2Array([Vector2(1 - w, 0), Vector2(1 + w, 0), Vector2(w, 1), Vector2(-w, 1)])]
		"bend":
			var b := 0.17
			return [PackedVector2Array([Vector2(-b, -0.1), Vector2(b, -0.1), Vector2(1 + b, 1.1), Vector2(1 - b, 1.1)])]
	return []


## A charge's polygons in [-1, 1] (y down).
static func charge_polys(ch: String) -> Array:
	var out: Array = []
	if ch == "star":
		var P := PackedVector2Array()
		for k in 10:
			var a := -PI * 0.5 + k * PI / 5.0
			P.append(Vector2(cos(a), sin(a)) * (0.95 if k % 2 == 0 else 0.4) + Vector2(0, 0.08))
		return [P]
	if ch == "sun":
		var D := PackedVector2Array()
		for k in 12:
			D.append(Vector2.from_angle(k * TAU / 12.0) * 0.45)
		out.append(D)
		for k in 8:
			var a := k * TAU / 8.0 + PI / 8.0
			var d := Vector2.from_angle(a)
			var s := d.orthogonal() * 0.13
			out.append(PackedVector2Array([d * 0.55 + s, d * 0.98, d * 0.55 - s]))
		return out
	for poly in CHARGES.get(ch, []):
		var P := PackedVector2Array()
		for p in poly:
			P.append(Vector2(p[0], p[1]))
		out.append(P)
	return out


static func make_mesh(field: Color, field2: Color, tinc: Color, div: String, ch: String, h: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w := h * CLOTH_W
	var ch_h := h * CLOTH_H
	var y0 := h * 0.9
	var x0 := 0.03 * h
	var cloth := cloth_outline()
	var to3 := func(p: Vector2, z: float) -> Vector3: return Vector3(x0 + p.x * w, y0 - p.y * ch_h, z)
	var lay := 0.0025 * h  # each layer stands a hair in front of the one under it (and its mirror behind)
	# the cloth's hem: a dark rim a little larger than the cloth, so the arms read against any ground
	var rim := field.darkened(0.6)
	var hem := PackedVector2Array()
	var c0 := Vector2(0.5, 0.45)
	for p in cloth:
		hem.append(c0 + (p - c0) * Vector2(1.0 + 0.06 * 0.45 / 0.5, 1.06))
	_fill(st, hem, to3, 0.0, rim, 0.0)
	_fill(st, cloth, to3, lay, field, 0.0)
	for P in division_polys(div):
		for Q in Geometry2D.intersect_polygons(P, cloth):
			_fill(st, Q, to3, lay * 2.0, field2, 0.0)
	# the charge, centred on the cloth's upper body, in its tincture with a dark edge behind it
	var cc := Vector2(0.5, 0.43)
	var cs := Vector2(0.3, 0.3 * w / ch_h)
	var edge := tinc.darkened(0.55)
	var polys := charge_polys(ch)
	for P in polys:
		var E := Geometry2D.offset_polygon(P, 0.09, Geometry2D.JOIN_MITER)
		for Q in E:
			_fill(st, _place(Q, cc, cs), to3, lay * 3.0, edge, 0.0)
	for P in polys:
		_fill(st, _place(P, cc, cs), to3, lay * 4.0, tinc, 0.0)
	# the pole, the crossbar and the finial (rigid: alpha 1, the finial a little metallic)
	var wood := Color(0.36, 0.25, 0.15, 1.0)
	_prism(st, Vector3(0, 0, 0), Vector3(0, h * 1.0, 0), 0.016 * h, 6, wood)
	_prism(st, Vector3(-0.02 * h, y0 + 0.01 * h, 0), Vector3(x0 + w + 0.03 * h, y0 + 0.01 * h, 0), 0.011 * h, 5, wood.darkened(0.15))
	var gold := Color(0.86, 0.68, 0.26, 0.95)
	_prism(st, Vector3(0, h * 1.0, 0), Vector3(0, h * 1.08, 0), 0.028 * h, 4, gold, 0.0)
	st.generate_normals()
	return st.commit()


static func _place(P: PackedVector2Array, c: Vector2, s: Vector2) -> PackedVector2Array:
	var out := PackedVector2Array()
	for p in P:
		out.append(c + p * s)
	return out


## A flat polygon in cloth space, triangulated and cut into small facets (so it can bend in the wind), on both sides:
## at +z facing front and mirrored at -z (the same picture, read the right way round from behind).
static func _fill(st: SurfaceTool, P: PackedVector2Array, to3: Callable, z: float, col: Color, alpha: float) -> void:
	var idx := Geometry2D.triangulate_polygon(P)
	if idx.is_empty():
		return
	var c := Color(col.r, col.g, col.b, alpha)
	for t in range(0, idx.size(), 3):
		_tri(st, P[idx[t]], P[idx[t + 1]], P[idx[t + 2]], to3, z, c, 0)


static func _tri(st: SurfaceTool, a: Vector2, b: Vector2, c: Vector2, to3: Callable, z: float, col: Color, depth: int) -> void:
	# split the longest edge until every facet is small (about a fifth of the cloth across)
	var la := a.distance_squared_to(b)
	var lb := b.distance_squared_to(c)
	var lc := c.distance_squared_to(a)
	var m := maxf(la, maxf(lb, lc))
	if m > 0.045 and depth < 8:
		if m == la:
			var d := (a + b) * 0.5
			_tri(st, a, d, c, to3, z, col, depth + 1)
			_tri(st, d, b, c, to3, z, col, depth + 1)
		elif m == lb:
			var d := (b + c) * 0.5
			_tri(st, a, b, d, to3, z, col, depth + 1)
			_tri(st, a, d, c, to3, z, col, depth + 1)
		else:
			var d := (c + a) * 0.5
			_tri(st, a, b, d, to3, z, col, depth + 1)
			_tri(st, d, b, c, to3, z, col, depth + 1)
		return
	st.set_color(col)
	for p in [a, b, c]:
		st.add_vertex(to3.call(p, z))
	# the back: the mirror image behind the cloth (the layers' order reversed, so the top layer is outermost there too)
	for p in [a, c, b]:
		var v: Vector3 = to3.call(p, -z)
		st.add_vertex(v)


## A rigid prism from a to b (n sides, radius r): the pole, the crossbar, the finial (r2 = the far end's radius).
static func _prism(st: SurfaceTool, a: Vector3, b: Vector3, r: float, n: int, col: Color, r2 := -1.0) -> void:
	var ax := (b - a).normalized()
	var u := ax.cross(Vector3.FORWARD if absf(ax.z) < 0.9 else Vector3.RIGHT).normalized()
	var v := ax.cross(u)
	var rb := r if r2 < 0.0 else r2
	var c := Color(col.r, col.g, col.b, col.a if col.a < 1.0 else 1.0)
	st.set_color(c)
	for k in n:
		var a0 := TAU * k / n
		var a1 := TAU * (k + 1) / n
		var d0 := u * cos(a0) + v * sin(a0)
		var d1 := u * cos(a1) + v * sin(a1)
		for p in [a + d0 * r, b + d0 * rb, b + d1 * rb, a + d0 * r, b + d1 * rb, a + d1 * r]:
			st.add_vertex(p)
	if r2 >= 0.0:
		return
	# (caps are hidden by the ground and the finial)
