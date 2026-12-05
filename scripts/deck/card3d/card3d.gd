class_name Card3D
extends Node3D
## A trading card as a real 3D object (the pack reveal's spotlight and the card inspector: Card3DView; tests/card3d_demo.tscn).
## The slab is a thick rounded-corner card with bevelled rims, an edge and a back (one mesh, shared by every card). The front
## is the card's own face (DeckCardView: CardFace for cards with honours, the Field plate for Standard recruits) rendered
## ONCE through a SubViewport at 240x336 with its 2D finish pass switched off, and cached; shaders/card3d/card3d.gdshader
## redoes the foil, lit by the scene's light and the camera instead of a timer.
## Edges: card stock dyed in the card's rarity (the pack ladder's colours), the whole edge on a Standard card; an honour
## keeps its tier's metal as bands at the front and back and on the rims: brushed bronze (Bronze Honour, Valour), gilt
## with an engraved rope (Renown), polished gold with a running light (Glory), molten ember-lit gold (Immortal). The face
## has no rarity frame in 3D: the flat card's plate_/badge_<rarity> give way to the neutral plate_window and badge_window,
## and an honour's rim_<rarity> goes (its tier's own frame shows).
## Depth: cards with battle art and its depth map (<troop>_z.png, tools/gen_battle_art.py --depth) are a window: the art
## is left out of the baked face and drawn sunk behind the frame by parallax occlusion mapping, with sloped walls, an
## inner shadow and a bevel round the opening. Standard cards: the posed figure and its spotlight are drawn as two layers
## behind the plate, sliding with the view (and a slow idle drift), the figure rim-lit.

const W := 1.2           # world units (the card's 120x168 grid / 100)
const H := 1.68
const THICK := 0.095
const BEVEL := 0.018     # the rim's chamfer, front and back
const RADIUS := 0.07     # the face's corner radius (7 units)
const SHADER := "res://shaders/card3d/card3d.gdshader"
const EDGE := {"standard": 0, "bronze": 1, "valour": 1, "renown": 2, "glory": 3, "immortal": 4}

static var _mesh: ArrayMesh = null
static var _faces := {}   # face key -> ImageTexture (baked faces are kept: a card shown again needs no new bake)

var card: Dictionary
var stack := {}  # the stack the card stands for (its face shows the stack's power), else {}
var tier := "standard"
var mat: ShaderMaterial
var body: MeshInstance3D
var window := false
var layered := false
## The face bake's DeckCardView scale: 60x84 * 4 = 240x336 px (bigger for a big zoom).
var face_k := 4.0
## The pointer over the card (-0.5..0.5 each way, Vector2.INF for none): the card turns toward it, else sways slowly.
var aim := Vector2.INF
var _t := 0.0


func setup(card_: Dictionary) -> Card3D:
	card = card_
	tier = CardFinish.tier(card)
	body = MeshInstance3D.new()
	body.mesh = slab_mesh()
	mat = ShaderMaterial.new()
	mat.shader = load(SHADER)
	mat.set_shader_parameter("back_tex", UIKit.tex("res://assets/gen/cards2/neon_back.png"))
	if tier != "standard":
		# (with mipmaps: the window's soft shadow and bevel read it blurred)
		var mi := UIKit.tex("res://assets/gen/honours/mask_%s.png" % tier).get_image()
		mi.decompress()
		mi.generate_mipmaps()
		mat.set_shader_parameter("mask_tex", ImageTexture.create_from_image(mi))
		mat.set_shader_parameter("has_mask", true)
	# the foil's numbers come from the card's own 2D finish material (seed per card), its kind from the tier
	var mode := CardFinish.mode(card)
	if mode > 0:
		var m2 := CardFace.material(card, tier, mode)
		mat.set_shader_parameter("seed", m2.get_shader_parameter("seed"))
	mat.set_shader_parameter("foil", 2 if mode == 12 else (1 if tier != "standard" else 3))
	mat.set_shader_parameter("edge", EDGE.get(tier, 0))
	var rc := Data.rarity_color(CardFace.rar_of(card))
	mat.set_shader_parameter("rar_col", Vector3(rc.r, rc.g, rc.b))  # the rarity on the edge, not round the face
	body.material_override = mat
	add_child(body)
	var ap := CardFace.art_path(card)
	var zp := ap.replace(".png", "_z.png")
	if tier != "standard" and ap != "" and ResourceLoader.exists(zp) and CardFinish.surface(card) != "altart":
		window = true
		mat.set_shader_parameter("art_tex", UIKit.tex(ap))
		mat.set_shader_parameter("depth_tex", UIKit.tex(zp))
		mat.set_shader_parameter("has_depth", true)
		# the hero stands proud of the window (the 2D card's break-out, in depth)
		var cp := CardFace.art_path(card, "_cut")
		if cp != "" and not CardFace.NO_BREAKOUT.has(CardFinish.surface(card)):
			mat.set_shader_parameter("cut_tex", UIKit.tex(cp))
			mat.set_shader_parameter("has_cut", true)
	elif tier == "standard" and CardFace.std_ok(card):
		layered = true
		var wr := CardFace.STD_WIN
		mat.set_shader_parameter("spot_tex", UIKit.tex(CardFace.STD % ("spot_" + CardFace.std_family(card))))
		mat.set_shader_parameter("fig_tex", UIKit.tex(CardFace.STD % ("fig/" + str(card["id"]))))
		mat.set_shader_parameter("win_rect", Vector4(wr.position.x / 120.0, wr.position.y / 168.0, wr.size.x / 120.0, wr.size.y / 168.0))
		mat.set_shader_parameter("has_layers", true)
	return self


func _key() -> String:
	return "%s|%s|%s|%s|%d|%d|%d" % [DeckCards.key(card), str(card.get("hon", "")), str(card.get("val", false)),
		str(card.get("marks", [])), int(window) + 2 * int(layered), int(face_k * 10.0), DeckCards.power(Data, card, int(stack.get("troops", -1)), float(stack.get("vet", -1.0)))]


## Render the face once (call after the card is in the tree), or take it from the cache. The 2D finish pass (its
## BackBufferCopy and the card_face.gdshader rect) is hidden: the 3D shader redoes the foil; so are the layers the
## shader draws itself (the window's art, the Standard figure and spotlight).
func bake_face() -> void:
	var k := _key()
	if _faces.has(k):
		mat.set_shader_parameter("face_tex", _faces[k])
		return
	var vp := SubViewport.new()
	vp.size = Vector2i(int(60 * face_k), int(84 * face_k))
	vp.transparent_bg = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(vp)
	var v := DeckCardView.new().set_stack(stack).setup(card, face_k)
	vp.add_child(v)
	for ch in v.get_children():
		if ch is BackBufferCopy:
			ch.visible = false
		elif ch is ColorRect and ch.material is ShaderMaterial and str((ch.material as ShaderMaterial).shader.resource_path).contains("card_face"):
			ch.visible = false
		elif ch.has_meta("std_layer"):
			ch.visible = false
		elif ch is TextureRect and (ch as TextureRect).texture and str((ch as TextureRect).texture.resource_path).contains("/standard/"):
			# the flat card's rarity frame: in 3D the rarity is on the edge, so the face keeps the window design. The
			# Standard plate and the power badge take their neutral versions; an honour's rarity rim goes (its tier's
			# own frame shows instead)
			var tp := str((ch as TextureRect).texture.resource_path)
			if tp.contains("/standard/plate_"):
				(ch as TextureRect).texture = UIKit.tex(CardFace.STD % "plate_window")
			elif tp.contains("/standard/badge_"):
				(ch as TextureRect).texture = UIKit.tex(CardFace.STD % "badge_window")
			elif tp.contains("/standard/rim_"):
				ch.visible = false
		elif window and ch is TextureRect and (ch as TextureRect).texture and str((ch as TextureRect).texture.resource_path).contains("/battleart/"):
			ch.visible = false  # the art: the shader draws it, sunk behind the frame
		elif window and ch is Control and (ch as Control).clip_contents:
			ch.visible = false  # the hero's break-out: the window gives the depth instead
	# a portrait (a card with no battle shot yet) is baked on demand: give it a moment
	var waits := 20 if v.portrait else 3
	for i in waits:
		await RenderingServer.frame_post_draw
	if not is_instance_valid(vp):
		return
	var img := vp.get_texture().get_image()
	vp.queue_free()
	if img == null or img.is_empty():
		return
	img.generate_mipmaps()
	var tex := ImageTexture.create_from_image(img)
	if _faces.size() > 48:
		_faces.clear()
	_faces[k] = tex
	if is_instance_valid(mat):
		mat.set_shader_parameter("face_tex", tex)


func set_light(dir: Vector3) -> void:
	mat.set_shader_parameter("light_dir", dir)


func _process(delta: float) -> void:
	_t += delta
	var goal: Vector3
	if aim == Vector2.INF:
		goal = Vector3(sin(_t * 0.9) * 0.13, sin(_t * 0.6) * 0.34, 0.0)
	else:
		goal = Vector3(clampf(aim.y * 0.85, -0.6, 0.6), clampf(aim.x * 1.1, -0.75, 0.75), 0.0)
	rotation = rotation.lerp(goal, clampf(delta * 6.0, 0.0, 1.0))


## The slab: a rounded rectangle extruded by THICK, its rims chamfered by BEVEL. COLOR marks the part (r front, g edge,
## g+b the bevelled rim, b back); on the edge and rim UV.x runs 0..1 round the outline and UV.y 0 (front) to 1 (back).
static func slab_mesh() -> ArrayMesh:
	if _mesh:
		return _mesh
	var seg := 8
	var cs := [Vector2(W, H) * 0.5 - Vector2(RADIUS, RADIUS), Vector2(-W, H) * 0.5 + Vector2(RADIUS, -RADIUS),
		Vector2(-W, -H) * 0.5 + Vector2(RADIUS, RADIUS), Vector2(W, -H) * 0.5 + Vector2(-RADIUS, RADIUS)]
	var dirs: Array = []
	var cen: Array = []
	for c in 4:
		for i in seg + 1:
			var a := PI * 0.5 * (c + float(i) / seg)
			dirs.append(Vector2(cos(a), sin(a)))
			cen.append(cs[c])
	var n := dirs.size()
	var ring := func(inset: float) -> Array:
		var r: Array = []
		for i in n:
			r.append(cen[i] + dirs[i] * (RADIUS - inset))
		return r
	var outer: Array = ring.call(0.0)
	var inner: Array = ring.call(BEVEL)
	var per := 0.0
	var acc := [0.0]
	for i in n:
		per += (outer[(i + 1) % n] - outer[i]).length()
		acc.append(per)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var zf := THICK * 0.5
	# the faces
	for side in [1.0, -1.0]:
		var col := Color(1, 0, 0) if side > 0.0 else Color(0, 0, 1)
		for i in n:
			var p0: Vector2 = inner[i]
			var p1: Vector2 = inner[(i + 1) % n]
			var tri := [Vector2.ZERO, p1, p0] if side > 0.0 else [Vector2.ZERO, p0, p1]  # (Godot: clockwise faces front)
			for p in tri:
				st.set_color(col)
				st.set_normal(Vector3(0, 0, side))
				# the back is the front's mirror: its art reads the right way round from behind
				var u: float = p.x / W + 0.5
				st.set_uv(Vector2(u if side > 0.0 else 1.0 - u, 0.5 - p.y / H))
				st.add_vertex(Vector3(p.x, p.y, zf * side))
	# the bevelled rims and the edge: strips from a ring at one height to a ring at a lower one
	var strip := func(ra: Array, za: float, rb: Array, zb: float, col: Color, nz_a: float, nz_b: float, va: float, vb: float) -> void:
		for i in n:
			var j := (i + 1) % n
			var u0: float = acc[i] / per
			var u1: float = acc[i + 1] / per
			var A0 := [ra[i], za, dirs[i], nz_a, u0, va]
			var A1 := [ra[j], za, dirs[j], nz_a, u1, va]
			var B0 := [rb[i], zb, dirs[i], nz_b, u0, vb]
			var B1 := [rb[j], zb, dirs[j], nz_b, u1, vb]
			for e in [A0, B1, B0, A0, A1, B1]:
				var d2: Vector2 = e[2]
				st.set_color(col)
				st.set_normal(Vector3(d2.x, d2.y, float(e[3])).normalized())
				st.set_uv(Vector2(e[4], e[5]))
				st.add_vertex(Vector3(e[0].x, e[0].y, e[1]))
	var rim := Color(0, 1, 1)
	strip.call(inner, zf, outer, zf - BEVEL, rim, 1.0, 1.0, 0.0, 0.0)
	strip.call(outer, zf - BEVEL, outer, -zf + BEVEL, Color(0, 1, 0), 0.0, 0.0, 0.0, 1.0)
	strip.call(outer, -zf + BEVEL, inner, -zf, rim, -1.0, -1.0, 1.0, 1.0)
	_mesh = st.commit()
	return _mesh
