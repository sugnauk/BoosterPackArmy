class_name CardMoments
extends Node2D
## The card moments of a battle, only when it matters (FxLayer.death_mark, the field's card_sink): a boss's card flips
## out of him and shatters into foil shards that rain down; one of your Rare-or-better (or honour-finish) cards wiped
## out flips out small and burns away from its edges in red; an elite enemy your side kills has its card torn in half.
## Each is the real card (a DeckCardView rendered once into a small viewport), about 1.3 s, at most a few at once, on
## the overlay over the battle. Drawn only.

const FLIP := 0.3
const LIFE := 1.35
const MAX_ON := 3
var max_on := MAX_ON  # (Gfx Low: 2)
const BURN_SHADER := """
shader_type canvas_item;
uniform float burn = 0.0;
void fragment() {
	vec4 c = texture(TEXTURE, UV);
	vec2 d = min(UV, 1.0 - UV);
	float edge = min(d.x, d.y * 1.4) * 2.2;
	float n = fract(sin(dot(floor(UV * vec2(18.0, 26.0)), vec2(12.9898, 78.233))) * 43758.5453);
	float v = edge + n * 0.22;
	float th = burn * 1.35;
	if (v < th) { discard; }
	float rim = smoothstep(th + 0.14, th, v);
	c.rgb = mix(c.rgb, vec3(1.0, 0.22, 0.08), rim);
	c.rgb += vec3(0.7, 0.12, 0.0) * rim * rim;
	COLOR = c * COLOR;
}
"""

var proj: Callable  # sim point -> overlay point
var proj_k: Callable  # sim point -> size there
var on := []  # {kind, p, t, vp, root, parts: [{node, v, w, c0}]}
var shown := 0  # moments this battle (tests)
static var _burn_sh: Shader
## The cards rendered ahead (prepare): building a card view loads its textures and fonts and renders it, a few hundred
## ms the first time, which in the middle of a fight is a visible hitch at the very moment it plays (a boss falling,
## the first elite torn). The field names the battle's likely cards as it begins and they are rendered one a frame
## during the opening tour; a moment then shows the same picture from here. Kept for the battle (a few small textures).
var _made := {}  # card key -> SubViewport (its card rendered once)
var _todo: Array = []  # [card] to render, one a frame
var made_n := 0  # (tests, the benchmark)


## A card moment at sim point p: "shatter" (a boss), "burn" (your rare card wiped out), "tear" (an elite you killed);
## n the troop count on the card when the card itself has none (an enemy company's card).
func play(kind: String, card: Dictionary, p: Vector2, n := 1) -> void:
	if card.is_empty() or on.size() >= max_on:
		return
	card = _with_n(card, n)
	var key := str(card)
	var shared: bool = _made.has(key) and is_instance_valid(_made[key])
	var vp: SubViewport = _made[key] if shared else _render(card)
	var tex := vp.get_texture()
	var root := Node2D.new()
	add_child(root)
	var M := {"kind": kind, "p": p, "t": 0.0, "vp": vp, "root": root, "parts": [], "shared": shared}
	var W := 120.0
	var H := 168.0
	root.scale = Vector2.ONE * _small(kind)
	for poly in cut(kind, W, H):
		var pr := _part(M, tex, poly, Vector2(W, H))
		if kind == "burn":
			var mat := ShaderMaterial.new()
			mat.shader = burn_shader()
			(pr["node"] as Polygon2D).material = mat
			pr["mat"] = mat
	on.append(M)
	shown += 1
	_place(M)


## The burning card's shader (one for the session: BattleWarm draws it ahead).
static func burn_shader() -> Shader:
	if _burn_sh == null:
		_burn_sh = Shader.new()
		_burn_sh.code = BURN_SHADER
	return _burn_sh


## A card as a moment shows it: with its troop count (n) when it has none of its own.
static func _with_n(card: Dictionary, n: int) -> Dictionary:
	if card.has("n"):
		return card
	var c := card.duplicate()
	c["n"] = n
	return c


## The card's picture: a DeckCardView rendered once into a small viewport (it keeps the picture).
func _render(card: Dictionary) -> SubViewport:
	var vp := SubViewport.new()
	vp.transparent_bg = true
	vp.size = Vector2i(120, 168)
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	# (loaded here, not named: the card view leans on the game's autoloads, which a bare script run lacks)
	var cv: Control = load("res://scripts/deck/deck_card_view.gd").new()
	vp.add_child(cv)
	cv.call("setup", card, 2.0, true)
	cv.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(vp)
	return vp


## Render this card ahead (one a frame, in order), so its moment, if it comes, costs nothing to show.
func prepare(card: Dictionary, n := 1) -> void:
	if card.is_empty():
		return
	card = _with_n(card, n)
	var key := str(card)
	if _made.has(key):
		return
	_made[key] = null
	_todo.append(card)


## How a W x H card comes apart: "shatter" a jittered grid, each cell two triangles (the shards); "tear" two halves
## along a ragged line down the middle; "burn" whole (it burns in its shader).
static func cut(kind: String, W: float, H: float) -> Array:
	var out := []
	match kind:
		"shatter":
			var cols := 3
			var rows := 4
			var pts := []
			for r in rows + 1:
				var row := []
				for c in cols + 1:
					var x := W * c / cols
					var y := H * r / rows
					if c > 0 and c < cols:
						x += randf_range(-12, 12)
					if r > 0 and r < rows:
						y += randf_range(-12, 12)
					row.append(Vector2(x, y))
				pts.append(row)
			for r in rows:
				for c in cols:
					var a: Vector2 = pts[r][c]
					var b: Vector2 = pts[r][c + 1]
					var d: Vector2 = pts[r + 1][c + 1]
					var e: Vector2 = pts[r + 1][c]
					for tri in ([[a, b, d], [a, d, e]] if (r + c) % 2 == 0 else [[a, b, e], [b, d, e]]):
						out.append(PackedVector2Array(tri))
		"tear":
			var L := PackedVector2Array([Vector2(0, 0)])
			var R := PackedVector2Array([Vector2(W, 0), Vector2(W, H)])
			var line := PackedVector2Array()
			for k in 9:
				line.append(Vector2(W * 0.5 + randf_range(-9, 9), H * k / 8.0))
			L.append_array(line)
			L.append(Vector2(0, H))
			for k in range(line.size() - 1, -1, -1):
				R.append(line[k])
			out.append(L)
			out.append(R)
		_:
			out.append(PackedVector2Array([Vector2(0, 0), Vector2(W, 0), Vector2(W, H), Vector2(0, H)]))
	return out


func _part(M: Dictionary, tex: Texture2D, poly: PackedVector2Array, size: Vector2) -> Dictionary:
	var c := Vector2.ZERO
	for q in poly:
		c += q
	c /= float(poly.size())
	var local := PackedVector2Array()
	for q in poly:
		local.append(q - c)
	var pg := Polygon2D.new()
	pg.texture = tex
	pg.polygon = local
	pg.uv = poly
	pg.position = c - size * 0.5
	(M["root"] as Node2D).add_child(pg)
	var out := (c - size * 0.5).normalized() if (c - size * 0.5).length() > 1.0 else Vector2.from_angle(randf() * TAU)
	var pr := {"node": pg, "c0": c - size * 0.5, "v": out * randf_range(140.0, 260.0) + Vector2(0, -randf_range(60.0, 160.0)),
		"w": randf_range(-6.0, 6.0)}
	if str(M["kind"]) == "tear":
		var left := c.x < size.x * 0.5
		pr["v"] = Vector2(-70.0 if left else 70.0, -40.0)
		pr["w"] = -1.6 if left else 1.6
	(M["parts"] as Array).append(pr)
	return pr


func _place(M: Dictionary) -> void:
	if not proj.is_valid():
		return
	var p: Vector2 = M["p"]
	var K := clampf(float(proj_k.call(p)) if proj_k.is_valid() else 1.0, 0.8, 1.3)
	var t := float(M["t"])
	var u := clampf(t / FLIP, 0.0, 1.0)
	var root := M["root"] as Node2D
	# it flips out of the body: rising, turning face-on; kept whole on screen, below the HUD's top bar
	var sm := _small(str(M["kind"])) * K
	var at: Vector2 = proj.call(p) + Vector2(0, -12.0 - 26.0 * (1.0 - (1.0 - u) * (1.0 - u))) * K
	var inv := get_global_transform_with_canvas().affine_inverse()
	var vr := get_viewport_rect()
	var tl: Vector2 = inv * vr.position
	var br: Vector2 = inv * vr.end
	var half := Vector2(60.0, 84.0) * sm + Vector2(6, 6)
	tl.y += (br.y - tl.y) * 0.14
	if br.x - tl.x > half.x * 2.0 and br.y - tl.y > half.y * 2.0:
		at = at.clamp(tl + half, br - half)
	root.position = at
	root.scale = Vector2(sm * maxf(0.08, absf(sin(u * PI * 0.5 + (1.0 - u) * PI * 1.5))), sm)
	root.rotation = (1.0 - u) * 0.6


## Overlay px per card px: a boss's card the biggest, your burning card small.
static func _small(kind: String) -> float:
	return 0.15 if kind == "burn" else (0.22 if kind == "shatter" else 0.18)


func _process(delta: float) -> void:
	if not _todo.is_empty():
		var _p0 := Prof.t()
		var c: Dictionary = _todo.pop_front()
		_made[str(c)] = _render(c)
		made_n += 1
		Prof.add("cards.prepare", _p0)
	if on.is_empty():
		return
	var keep := []
	for M in on:
		M["t"] = float(M["t"]) + delta
		var t := float(M["t"])
		_place(M)
		var e := t - FLIP - 0.12  # (a beat, face-on, before it goes)
		var fade := clampf((LIFE - t) / 0.35, 0.0, 1.0)
		for pr in M["parts"]:
			var pg := pr["node"] as Polygon2D
			if e > 0.0:
				match str(M["kind"]):
					"shatter", "tear":
						var v: Vector2 = pr["v"]
						pg.position = (pr["c0"] as Vector2) + v * e + Vector2(0, 420.0 * e * e)
						pg.rotation = float(pr["w"]) * e
						if str(M["kind"]) == "shatter":
							# foil: each shard catching the light as it turns
							var h := fposmod(t * 1.6 + pg.position.x * 0.004, 1.0)
							pg.color = Color.from_hsv(h, 0.35, 1.25)
					_:
						(pr["mat"] as ShaderMaterial).set_shader_parameter("burn", clampf(e / (LIFE - FLIP - 0.2), 0.0, 1.0))
			pg.modulate.a = fade
		if t < LIFE:
			keep.append(M)
		else:
			(M["root"] as Node2D).queue_free()
			if not M.get("shared", false):
				(M["vp"] as SubViewport).queue_free()
	on = keep
