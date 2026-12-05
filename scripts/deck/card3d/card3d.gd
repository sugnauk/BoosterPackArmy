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
## The raised pieces (honours faces): [{kind, box (card units), node, mat, shadow}], lifted off the face (CardFace
## raised_boxes); their lettering and plates come from the second bake (layer_tex).
var raised: Array = []
const RAISED_SHADER := "res://shaders/card3d/card3d_raised.gdshader"
const SHADOW_SHADER := "res://shaders/card3d/card3d_shadow.gdshader"
const SHEET_SHADER := "res://shaders/card3d/card3d_sheet.gdshader"
const FIN_SHADER := "res://shaders/card3d/card3d_fin.gdshader"
## A Layered card's stack (tools/gen_shadowbox.py layout.json), or {}: its art is cut-out sheets at their own heights.
var shadowbox := {}
var sb_dir := ""


## The Layered stack for a card, if it has one: "bold" (Renown and up: the pop-out) or "woven" (Bronze, Valour: the text
## woven between the sheets).
static func shadowbox_of(c: Dictionary) -> String:
	if not bool(c.get("layered", false)) or str(c.get("src", "")) != "recruit":
		return ""
	var style := "bold" if CardFinish.tier(c) in ["renown", "glory", "immortal"] else "woven"
	var d := "res://assets/gen/shadowbox/%s_%s" % [str(c["id"]), style]
	return d if FileAccess.file_exists(d + "/layout.json") else ""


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
	sb_dir = shadowbox_of(card)
	if sb_dir != "":
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(sb_dir + "/layout.json"))
		shadowbox = j if j is Dictionary else {}
	if not shadowbox.is_empty():
		_shadowbox()
	elif tier != "standard" and ap != "" and ResourceLoader.exists(zp) and CardFinish.surface(card) != "altart":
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
	if tier != "standard":
		_raise()
	return self


## The Layered card: a block of card sheets (the side shows the stack), the art's cut-out sheets at their heights, each
## with its paper edge and a shadow on the sheet below, the standing slivers of light. The face under it all keeps only
## what the sheets don't cover.
func _shadowbox() -> void:
	# the block: three more card sheets under the face
	for i in 3:
		var sl := MeshInstance3D.new()
		sl.mesh = slab(W, H, 0.03, RADIUS, 0.006)
		sl.material_override = mat
		sl.position = Vector3(0, 0, -THICK * 0.5 - 0.019 - i * 0.034)
		body.add_child(sl)
	var C: Array = shadowbox["canvas"]
	var cw := float(C[2]) / 100.0
	var ch := float(C[3]) / 100.0
	var cpos := Vector2((float(C[0]) + float(C[2]) * 0.5) / 120.0 - 0.5, 0.5 - (float(C[1]) + float(C[3]) * 0.5) / 168.0) * Vector2(W, H)
	var rc := Data.rarity_color(CardFace.rar_of(card))
	var tc := rc
	if tier == "immortal":
		tc = Color(1.0, 0.76, 0.3)
	var prev := 0.0
	var SH: Array = (shadowbox["sheets"] as Array).duplicate()
	SH.sort_custom(func(a, b): return float(a["z"]) < float(b["z"]))
	for s in SH:
		var z := float(s["z"])
		var tex := UIKit.tex(sb_dir + "/" + str(s["file"]))
		var kind := str(s.get("kind", "scene"))
		for k in 3:
			# the sheet, and two copies behind it for its paper's thickness
			var q := QuadMesh.new()
			q.size = Vector2(cw, ch)
			var mi := MeshInstance3D.new()
			mi.mesh = q
			var m := ShaderMaterial.new()
			m.shader = load(SHEET_SHADER)
			m.set_shader_parameter("tex", tex)
			m.set_shader_parameter("side", float(k) / 2.0)
			m.set_shader_parameter("holo", bool(s.get("holo", false)))
			m.set_shader_parameter("tinted", kind in ["frame", "label", "badge"])
			m.set_shader_parameter("tint", Vector3(tc.r, tc.g, tc.b))
			m.set_shader_parameter("rainbow", tier == "glory")
			mi.material_override = m
			mi.position = Vector3(cpos.x, cpos.y, THICK * 0.5 + z - k * 0.0035)
			body.add_child(mi)
		if z - prev > 0.004 and kind != "frame":
			# its shadow on what lies under it
			var sh := MeshInstance3D.new()
			var sq := QuadMesh.new()
			sq.size = Vector2(cw, ch)
			sh.mesh = sq
			var sm := ShaderMaterial.new()
			sm.shader = load(SHADOW_SHADER)
			sm.set_shader_parameter("letters", true)
			sm.set_shader_parameter("layer_tex", tex)
			sm.set_shader_parameter("rect", Vector4(0, 0, 1, 1))
			sm.set_shader_parameter("half_size", Vector2(cw, ch) * 0.5)
			sm.set_shader_parameter("height", minf(z - prev, 0.06) + 0.01)
			sm.set_shader_parameter("strength", 0.55)
			sm.set_shader_parameter("glow_k", 0.0)
			sm.render_priority = 1
			sh.material_override = sm
			sh.position = Vector3(cpos.x, cpos.y, THICK * 0.5 + prev + 0.0015)
			body.add_child(sh)
			raised.append({"kind": "sheet_shadow", "mats": [sm], "mat": sm, "shadow": sm, "fixed": true})
		prev = z
	# the standing slivers
	for f in shadowbox.get("fins", []):
		var fq := QuadMesh.new()
		var fh := float(f["h"])
		var fl := float(f["len"]) / 100.0
		fq.size = Vector2(fh, fl)
		var fm := MeshInstance3D.new()
		fm.mesh = fq
		var m2 := ShaderMaterial.new()
		m2.shader = load(FIN_SHADER)
		m2.set_shader_parameter("col", Vector3(tc.r, tc.g, tc.b).lerp(Vector3.ONE, 0.5))
		fm.material_override = m2
		fm.rotation = Vector3(0, -PI * 0.5, 0)
		fm.position = Vector3((float(f["x"]) / 120.0 - 0.5) * W, (0.5 - (float(f["y0"]) + float(f["len"]) * 0.5) / 168.0) * H, THICK * 0.5 + fh * 0.5)
		body.add_child(fm)


## Lift the honours face's raised pieces off the card: each a slab at its own depth (finishes.json raised.depth), in the
## tier's metal with the rarity's accent, and a soft shadow on the face that moves with the light.
func _raise() -> void:
	var R: Dictionary = CardFinish.data().get("raised", {})
	if R.is_empty():
		return
	var M: Array = R["metal"].get(tier, R["metal"]["bronze"])
	var rc := Data.rarity_color(CardFace.rar_of(card))
	var floats: Array = R.get("float", [])
	var TZ: Dictionary = shadowbox.get("text", {})
	for b in CardFace.raised_boxes(card):
		var kind := str(b[0])
		var box: Rect2 = b[1]
		var dz: Array = R["depth"][kind]
		var depth := float(dz[0])
		if not shadowbox.is_empty():
			if not TZ.has(kind):
				continue
			depth = float(TZ[kind])
		var thick := float(dz[1])
		var w := box.size.x / 100.0
		var h := box.size.y / 100.0
		if kind in floats:
			_float_letters(kind, box, depth, thick, M, rc)
			continue
		var rad := minf(0.024, h * 0.5 - 0.001) if kind != "stats" else h * 0.5 - 0.001
		var mi := MeshInstance3D.new()
		mi.mesh = slab(w, h, thick, rad, minf(0.004, thick * 0.3))
		var m := ShaderMaterial.new()
		m.shader = load(RAISED_SHADER)
		m.set_shader_parameter("rect", Vector4(box.position.x / 120.0, box.position.y / 168.0, box.size.x / 120.0, box.size.y / 168.0))
		m.set_shader_parameter("emboss", 0.0 if kind == "rules" else 1.0)
		m.set_shader_parameter("glass", kind == "rules")
		for j in 3:
			var c3: Array = M[j]
			m.set_shader_parameter(["metal_lo", "metal_mid", "metal_hi"][j], Vector3(float(c3[0]), float(c3[1]), float(c3[2])) / 255.0)
		m.set_shader_parameter("rar_col", Vector3(rc.r, rc.g, rc.b))
		m.set_shader_parameter("molten", tier == "immortal")
		m.render_priority = 2
		mi.material_override = m
		mi.position = Vector3((box.get_center().x / 120.0 - 0.5) * W, (0.5 - box.get_center().y / 168.0) * H, THICK * 0.5 + depth + thick * 0.5)
		body.add_child(mi)
		# its shadow on the face, thrown by the light from its height
		var sh := MeshInstance3D.new()
		var q := QuadMesh.new()
		q.size = Vector2(w + 0.08, h + 0.08)
		sh.mesh = q
		var sm := ShaderMaterial.new()
		sm.shader = load(SHADOW_SHADER)
		sm.set_shader_parameter("half_size", Vector2(w, h) * 0.5)
		sm.set_shader_parameter("radius", rad)
		sm.set_shader_parameter("height", depth + thick)
		sm.set_shader_parameter("strength", 0.38 if kind == "rules" else 0.6)
		sm.render_priority = 1
		sh.material_override = sm
		sh.position = Vector3(mi.position.x, mi.position.y, THICK * 0.5 + 0.0012)
		body.add_child(sh)
		raised.append({"kind": kind, "box": box, "node": mi, "mat": m, "shadow": sm})



## The name and the POWER number: their letters float in front of the art with no plate. The letters (from the second
## bake) are a front face in embossed metal and LAYERS darker copies behind it (their thickness); their shadow and a
## soft dark glow behind them fall on the face in the letters' own shape.
const LAYERS := 6
func _float_letters(kind: String, box: Rect2, depth: float, thick: float, M: Array, rc: Color) -> void:
	var w := box.size.x / 100.0
	var h := box.size.y / 100.0
	var rect := Vector4(box.position.x / 120.0, box.position.y / 168.0, box.size.x / 120.0, box.size.y / 168.0)
	var pos := Vector2((box.get_center().x / 120.0 - 0.5) * W, (0.5 - box.get_center().y / 168.0) * H)
	var mats: Array = []
	var front: ShaderMaterial = null
	for i in LAYERS + 1:
		var q := QuadMesh.new()
		q.size = Vector2(w, h)
		var mi := MeshInstance3D.new()
		mi.mesh = q
		var m := ShaderMaterial.new()
		m.shader = load(RAISED_SHADER)
		m.set_shader_parameter("rect", rect)
		m.set_shader_parameter("emboss", 1.0)
		m.set_shader_parameter("letters", true)
		m.set_shader_parameter("side", float(i) / LAYERS)  # 0 the front face, 1 the back of the letters
		for j in 3:
			var c3: Array = M[j]
			m.set_shader_parameter(["metal_lo", "metal_mid", "metal_hi"][j], Vector3(float(c3[0]), float(c3[1]), float(c3[2])) / 255.0)
		m.set_shader_parameter("rar_col", Vector3(rc.r, rc.g, rc.b))
		m.render_priority = 2 + LAYERS - i
		mi.material_override = m
		mi.position = Vector3(pos.x, pos.y, THICK * 0.5 + depth + thick * (1.0 - float(i) / LAYERS))
		body.add_child(mi)
		mats.append(m)
		if i == 0:
			front = m
	var sh := MeshInstance3D.new()
	var sq := QuadMesh.new()
	sq.size = Vector2(w + 0.1, h + 0.1)
	sh.mesh = sq
	var sm := ShaderMaterial.new()
	sm.shader = load(SHADOW_SHADER)
	sm.set_shader_parameter("half_size", Vector2(w, h) * 0.5)
	sm.set_shader_parameter("height", depth + thick)
	sm.set_shader_parameter("strength", 0.7)
	sm.set_shader_parameter("letters", true)
	sm.set_shader_parameter("rect", rect)
	sm.render_priority = 1
	sh.material_override = sm
	sh.position = Vector3(pos.x, pos.y, THICK * 0.5 + 0.0012)
	body.add_child(sh)
	mats.append(sm)
	raised.append({"kind": kind, "box": box, "node": sh, "mat": front, "shadow": sm, "mats": mats})


func _key() -> String:
	return "%s|%s|%s|%s|%d|%d|%d" % [DeckCards.key(card), str(card.get("hon", "")), str(card.get("val", false)),
		str(card.get("marks", [])), int(window) + 2 * int(layered), int(face_k * 10.0), DeckCards.power(Data, card, int(stack.get("troops", -1)), float(stack.get("vet", -1.0)))]


## Render the face once (call after the card is in the tree), or take it from the cache. The 2D finish pass (its
## BackBufferCopy and the card_face.gdshader rect) is hidden: the 3D shader redoes the foil; so are the layers the
## shader draws itself (the window's art, the Standard figure and spotlight).
func bake_face() -> void:
	var k := _key()
	if _faces.has(k):
		_use(_faces[k])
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
		elif not shadowbox.is_empty() and ch is TextureRect and (ch as TextureRect).texture and (str((ch as TextureRect).texture.resource_path).contains("/battleart/") or str((ch as TextureRect).texture.resource_path).contains("/honours/")):
			ch.visible = false  # a Layered card: its sheets are the art and the frame
		elif window and ch is TextureRect and (ch as TextureRect).texture and str((ch as TextureRect).texture.resource_path).contains("/battleart/"):
			ch.visible = false  # the art: the shader draws it, sunk behind the frame
		elif window and ch is Control and (ch as Control).clip_contents:
			ch.visible = false  # the hero's break-out: the window gives the depth instead
	# the raised pieces come off the face (their shadow too: the 3D one moves with the light), and so does the lettering
	# on them
	var all_t: Array = v._texts.duplicate()
	if not raised.is_empty():
		for ch in v.get_children():
			if ch.has_meta("raised") or ch.has_meta("raised_shadow"):
				ch.visible = false
		v._texts = all_t.filter(func(e): return _on_raised(e) == "")
		_redraw_texts(v)
	# a portrait (a card with no battle shot yet) is baked on demand: give it a moment
	var waits := 20 if v.portrait else 3
	for i in waits:
		await RenderingServer.frame_post_draw
	if not is_instance_valid(vp):
		return
	var out := {"face": _grab(vp)}
	if not raised.is_empty():
		# the second pass: only the raised pieces and their lettering, on clear
		for ch in v.get_children():
			if ch is CanvasItem:
				(ch as CanvasItem).visible = ch.has_meta("raised") or ch.has_meta("texts")
		v._texts = all_t.filter(func(e): return _on_raised(e) != "")
		_redraw_texts(v)
		for i in 3:
			await RenderingServer.frame_post_draw
		if not is_instance_valid(vp):
			return
		out["layer"] = _grab(vp)
	vp.queue_free()
	if out["face"] == null:
		return
	if _faces.size() > 48:
		_faces.clear()
	_faces[k] = out
	_use(out)


func _grab(vp: SubViewport) -> ImageTexture:
	var img := vp.get_texture().get_image()
	if img == null or img.is_empty():
		return null
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


func _use(out: Dictionary) -> void:
	if not is_instance_valid(mat):
		return
	mat.set_shader_parameter("face_tex", out["face"])
	for r in raised:
		if r.get("fixed", false):
			continue  # (a Layered sheet's shadow reads its own sheet)
		for m in r.get("mats", [r["mat"]]):
			(m as ShaderMaterial).set_shader_parameter("layer_tex", out.get("layer"))


## Which raised piece a text of DeckCardView._texts sits on (its box is in half card units).
func _on_raised(e: Dictionary) -> String:
	var r: Rect2 = e["r"]
	return CardFace.raised_of(card, Rect2(r.position * 2.0, r.size * 2.0))


static func _redraw_texts(v: DeckCardView) -> void:
	for ch in v.get_children():
		if ch is Control:
			(ch as Control).queue_redraw()


func set_light(dir: Vector3) -> void:
	mat.set_shader_parameter("light_dir", dir)
	for r in raised:
		for m in r.get("mats", [r["mat"], r["shadow"]]):
			(m as ShaderMaterial).set_shader_parameter("light_dir", dir)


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
	if _mesh == null:
		_mesh = slab(W, H, THICK, RADIUS, BEVEL)
	return _mesh


## A rounded slab w x h x thick (the card's own, or a raised piece's), its rims chamfered by bevel.
static func slab(sw: float, sh_: float, sthick: float, srad: float, sbev: float) -> ArrayMesh:
	var seg := 8
	var cs := [Vector2(sw, sh_) * 0.5 - Vector2(srad, srad), Vector2(-sw, sh_) * 0.5 + Vector2(srad, -srad),
		Vector2(-sw, -sh_) * 0.5 + Vector2(srad, srad), Vector2(sw, -sh_) * 0.5 + Vector2(-srad, srad)]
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
			r.append(cen[i] + dirs[i] * (srad - inset))
		return r
	var outer: Array = ring.call(0.0)
	var inner: Array = ring.call(sbev)
	var per := 0.0
	var acc := [0.0]
	for i in n:
		per += (outer[(i + 1) % n] - outer[i]).length()
		acc.append(per)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var zf := sthick * 0.5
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
				var u: float = p.x / sw + 0.5
				st.set_uv(Vector2(u if side > 0.0 else 1.0 - u, 0.5 - p.y / sh_))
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
	strip.call(inner, zf, outer, zf - sbev, rim, 1.0, 1.0, 0.0, 0.0)
	strip.call(outer, zf - sbev, outer, -zf + sbev, Color(0, 1, 0), 0.0, 0.0, 0.0, 1.0)
	strip.call(outer, -zf + sbev, inner, -zf, rim, -1.0, -1.0, 1.0, 1.0)
	return st.commit()
