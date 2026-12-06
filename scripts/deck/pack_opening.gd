class_name PackOpening
extends Control
## Opening a deck booster, as a show: the pack floats in under god-rays and strains if something big is inside; drag
## across its top to tear it (or tap); the cards slide out into a fan, their backs glowing with a hint of their rarity;
## flip them one by one with a celebration that grows with the rarity (Mythic and Secret cards must be held to reveal);
## pick the keepers, which fly to the bench while the rest burn away.
## Every card shows its unit's 3D model as a pixel portrait (UnitPortrait, baked once while the pack is torn): it swings
## its weapon as it is revealed, and Epic and better step into the spotlight for a moment (tap to hurry it). Skip turns
## every card at once; the keepers gather into a summary of what joins the army before the screen closes.
## The rules stay in DeckRun: this only reports which cards were picked (finished). Tests and bots drive it through
## tap(i) and finish(); with Engine meta "headless_test" every animation completes at once.

signal finished(picks: Array)

## the rarity ladder (data/world.json rarity_colors), a touch brighter for glows
const RCOL := {"common": Color(0.71, 0.72, 0.75), "uncommon": Color(0.38, 0.87, 0.42), "rare": Color(0.34, 0.64, 1.00),
	"epic": Color(0.75, 0.41, 1.00), "legendary": Color(1.00, 0.68, 0.19), "mythic": Color(1.00, 0.25, 0.25),
	"secret": Color(1.00, 0.99, 0.80)}
const KIND_COL := {"free": Color(1.0, 0.86, 0.55), "attack": Color(1.0, 0.45, 0.35), "support": Color(0.55, 0.85, 1.0),
	"economy": Color(1.0, 0.85, 0.3), "style": Color(0.9, 0.7, 1.0), "elite": Color(1.0, 0.78, 0.3),
	"mythic": Color(1.0, 0.4, 0.3), "premium": Color(1.0, 0.82, 0.35)}
const HOLD := 0.85
const HINT := "Drag across the top to tear it open  ·  or tap"

var db: DataDB
var pk: Dictionary
var keep_n := 2
var impact: Callable
var bench_target := Vector2.ZERO
var pack_no := 1
var pack_total := 1

var state := "present"  # arrive, present, deal, reveal, done
var views: Array = []
var picks: Array = []
var instant := false
var fast := false
var reduced := false
var vp := Vector2(1280, 720)
var best := 0
var tint := Color.WHITE
var t := 0.0
var sp := 1.0  # animation time multiplier (0.55 when fast)

var bg: ColorRect
var rays: TextureRect
var halo: TextureRect
var cards_layer: Control
var fx_layer: Control
var pack_box: Control
var strip: TextureRect
var body: TextureRect
var seam: ColorRect
var tear_line: ColorRect
var sheen_box: Control  # a band of light sweeping across the sealed foil now and then
var sheen: ColorRect
# the pack art (PackArt: the wrapper, the hero, the title); PW x PH art pixels, the top `strip_n` rows tear off,
# drawn at `pps` screen px per pixel
var PW := 300
var PH := 480
var strip_n := 28
var foil_mat: ShaderMaterial
var pps := 1.0
var pop: Control  # the hero breaking out (3D: it shifts with the tilt more than the wrapper does)
var pop_home := Vector2.ZERO
var title: Label
var tier_col := Color.WHITE  # the pack's tier colour (PackTier)
var title_bar: PanelContainer  # the pack's name on a gold-leaf cloth ribbon (the celebrate skin); title is its text
var sub: Label
var hint: Label
var foot: HBoxContainer
var keep_btn: Button
var flip_btn: Button
var fast_btn: Button
var flash: ColorRect
var ps := 4.0  # pack art scale
var pack_home := Vector2.ZERO
var k := 2.0  # card scale

var dragging := false
var drag_x0 := 0.0
var drag_moved := 0.0
var tear_p := 0.0
var tore_snd := false
var strain_t := 1.5

var home_pos: Array = []
var home_rot: Array = []
var lift: Array = []
var busy: Array = []
var glows: Array = []
var crays: Array = []
var tags: Array = []
var hover_i := -1
var hold_i := -1
var hold_t := 0.0
var ring: TextureRect
var spark_t := 0.0
var shake_amt := 0.0
var skip_btn: Button
var fglows: Array = []      # the rarity glow behind each face-up card (Rare and up)
var show_i := -1            # the card in the spotlight
var show_tw: Tween
var summary: Control
var handout: PackHandout  # how a handed-out pack arrives (state "arrive"), before it can be torn
var from_rect := Rect2()  # where a starting pick flies in from (its tile on the hand)
# juice (motion and light around the pack art, never the art itself)
var ptl := Vector2.ZERO     # the pointer's tilt over the pack, -1..1
var foil_base := 0.55       # the foil's resting strength (it flares at the tear and on a glint)
var tick_n := 0             # tear ticks played so far (one per tenth of the tear)
var winding := false        # a tap's wind-up before the tear
var glint_t := 1.2          # next foil glint on a pack holding a Legendary or better
var hum_i := -1             # the face-down card last hummed at


func open(pk_: Dictionary, ctx: Dictionary) -> PackOpening:
	db = Data
	pk = pk_
	keep_n = int(ctx.get("keep", 2))
	impact = ctx.get("impact", Callable())
	bench_target = ctx.get("bench", Vector2.ZERO)
	pack_no = int(ctx.get("no", 1))
	pack_total = int(ctx.get("total", 1))
	from_rect = ctx.get("from", Rect2())
	instant = Engine.has_meta("headless_test")
	fast = bool(Game.p["settings"].get("pack_fast", false))
	reduced = bool(Game.p["settings"].get("reduced_flashes", false))
	sp = 0.55 if fast else 1.0
	for c in pk["offers"]:
		best = maxi(best, DeckCards.rar_i(c["r"]))
	UnitPortrait.warm(pk["offers"])  # bake the portraits while the pack is presented and torn
	tint = KIND_COL.get(str(pk.get("kind", "free")), KIND_COL["free"])
	if str(pk.get("style", "")) != "":
		var col: Array = db.deck_rec["styles"][pk["style"]]["colors"][0]
		tint = Color8(int(col[0]), int(col[1]), int(col[2])).lightened(0.3)
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	set_meta("picks", picks)
	set_meta("v", self)
	_build()
	resized.connect(_relayout)
	if instant:
		_tear()
	elif str(pk.get("handout", "")) != "":
		_arrive(str(pk["handout"]))
	else:
		_present()
	return self


## A pack the game hands you arrives in its own scene (PackHandout); a tap skips it.
func _arrive(kind: String) -> void:
	state = "arrive"
	handout = PackHandout.new().setup(self, kind)
	add_child(handout)
	move_child(handout, rays.get_index())  # behind the rays, the pack and the words
	handout.arrived.connect(_arrived)
	handout.play()


func _arrived() -> void:
	if state != "arrive":
		return
	state = "present"
	hint.text = HINT
	pack_box.set_meta("in", true)
	if fast:
		get_tree().create_timer(0.45).timeout.connect(func(): if state == "present": _tear())


# ------------------------------------------------------------------ building
func _ignore(c: Control) -> Control:
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c


func _tr(path: String, sc: float) -> TextureRect:
	var r := PackArt.fx_rect(path, sc)
	r.pivot_offset = r.size / 2.0
	return r


func _build() -> void:
	vp = get_viewport_rect().size
	bg = UIKit.dimmer(0.9)
	_ignore(bg)
	add_child(bg)
	var atmo := UIKit.atmosphere(self, 30)
	_ignore(atmo)
	ps = clampf(vp.y * 0.5 / 100.0, 2.4, 5.0)
	rays = _tr("res://assets/gen/fx/pack_rays.png", ps * 0.9)
	rays.modulate = Color(tint.r, tint.g, tint.b, 0.22 + 0.06 * best)
	add_child(rays)
	halo = _tr("res://assets/gen/fx/pack_glow.png", ps * 0.75)
	# the rarity tell: the glow behind a pack with a Rare or better inside takes on that rarity's colour
	var hc := tint if best < 2 else tint.lerp(RCOL[DeckCards.RAR[best]], 0.35 + 0.12 * (best - 2))
	halo.modulate = Color(hc.r, hc.g, hc.b, 0.35)
	add_child(halo)
	cards_layer = _ignore(Control.new())
	cards_layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(cards_layer)
	# the pack: the body, the strip above the tear, the seam (light leaks out of it when something big is inside)
	pack_box = _ignore(Control.new())
	var I := PackArt.info(pk)
	var wrap_tex := PackArt.tex(str(I["back"]))
	var F := PackArt.frame()
	PW = int(F.x)
	PH = int(F.y)
	strip_n = PackArt.strip_rows()
	foil_mat = PackArt.foil(str(I["back"]), 0.55, int(I.get("tier", -1)))
	foil_base = float(foil_mat.get_shader_parameter("strength"))
	pps = ps * 100.0 / float(PH)  # the pack stands as tall on screen whatever its art size
	pack_box.size = Vector2(PW, PH) * pps
	pack_box.pivot_offset = pack_box.size / 2.0
	add_child(pack_box)
	var ab := AtlasTexture.new()
	ab.atlas = wrap_tex
	ab.region = Rect2(0, strip_n, PW, PH - strip_n)
	body = PackArt._tr(ab, Rect2(0, strip_n, PW, PH - strip_n), pps)  # smooth, and free to be smaller than its art
	body.name = "Body"
	body.material = foil_mat
	pack_box.add_child(body)
	# the hero over the wrapper (it leans with the tilt), then the kicker and title over the hero
	if str(I.get("pop", "")) != "":
		pop = PackArt.hero(I, pps)
		pop_home = pop.position
		pack_box.add_child(pop)
	if str(I.get("front", "")) != "":
		pack_box.add_child(PackArt._tr(PackArt.tex(str(I["front"])), PackArt._rect(I["front_rect"]), pps))
	if str(I.get("title", "")) != "":
		PackArt.words(pack_box, I, pps)
	sheen_box = _ignore(Control.new())
	sheen_box.clip_contents = true
	sheen_box.position = Vector2(0, strip_n * pps)
	sheen_box.size = Vector2(PW, PH - strip_n) * pps
	pack_box.add_child(sheen_box)
	sheen = ColorRect.new()
	sheen.color = Color(1, 1, 1, 0.3)
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	sheen.material = add
	sheen.size = Vector2(PW * pps * 0.16, PH * pps * 1.6)
	sheen.pivot_offset = sheen.size / 2.0
	sheen.rotation = 0.5
	sheen.position = Vector2(-PW * pps, -PH * pps * 0.3)
	sheen_box.add_child(_ignore(sheen))
	var at := AtlasTexture.new()
	at.atlas = wrap_tex
	at.region = Rect2(0, 0, PW, strip_n)
	strip = PackArt._tr(at, Rect2(0, 0, PW, strip_n), pps)
	strip.material = foil_mat
	strip.pivot_offset = Vector2(0, strip_n * pps)
	pack_box.add_child(strip)
	seam = ColorRect.new()
	seam.color = Color(RCOL[DeckCards.RAR[best]], 0.0)
	var u := pps * PH / 128.0  # a seam's and a tear's thickness, as on the old 128-row packs
	seam.position = Vector2(2 * u, strip_n * pps - u)
	seam.size = Vector2(PW * pps - 4 * u, u * 2)
	pack_box.add_child(_ignore(seam))
	tear_line = ColorRect.new()
	tear_line.color = Color(1.0, 0.95, 0.75)
	tear_line.position = Vector2(0, strip_n * pps - u * 0.5)
	tear_line.size = Vector2(0, u)
	pack_box.add_child(_ignore(tear_line))
	fx_layer = _ignore(Control.new())
	fx_layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(fx_layer)
	# words
	title_bar = UIKit.cloth(str(pk.get("name", "Booster")).to_upper(), 26)
	title = title_bar.get_child(0)
	title.add_theme_color_override("font_color", Color("ffd23f"))
	# the pack ladder: the banner in the pack's tier colour (PackTier)
	tier_col = PackTier.colour(Data, int(I.get("tier", 0)))
	title_bar.self_modulate = tier_col.lerp(Color.WHITE, 0.25)
	title.add_theme_color_override("font_color", tier_col.lerp(Color.WHITE, 0.7))
	add_child(_ignore(title_bar))
	title_bar.resized.connect(func(): title_bar.position.x = roundf((vp.x - title_bar.size.x) / 2.0))
	var inside := "%d cards · keep %d" % [pk["offers"].size(), keep_n]
	var kind := str(pk.get("kind", "free"))
	var fl := PackTier.floor_of(Data, pk)
	if fl > 0:
		inside += " · %s or better" % DeckCards.RAR[fl].capitalize()
	if pack_total > 1:
		inside = "Pack %d of %d  ·  " % [pack_no, pack_total] + inside
	sub = UIKit.label(inside, 16, UIKit.DIM, HORIZONTAL_ALIGNMENT_CENTER)
	add_child(_ignore(sub))
	hint = UIKit.label(HINT, 18, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER)
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(_ignore(hint))
	foot = HBoxContainer.new()
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	foot.add_theme_constant_override("separation", 12)
	add_child(foot)
	fast_btn = UIKit.button("", _toggle_fast, 15, Vector2(130, 48))
	fast_btn.name = "Fast"
	foot.add_child(fast_btn)
	skip_btn = UIKit.button("Skip", skip, 16, Vector2(110, 48))
	skip_btn.name = "Skip"
	skip_btn.tooltip_text = "Turn every card now (Space)"
	foot.add_child(skip_btn)
	flip_btn = UIKit.button("Reveal all", flip_all, 18, Vector2(160, 52))
	flip_btn.name = "FlipAll"
	flip_btn.visible = false
	foot.add_child(flip_btn)
	keep_btn = UIKit.style(UIKit.button("", finish, 20, Vector2(300, 56)), "primary")
	keep_btn.name = "Done"
	keep_btn.visible = false
	foot.add_child(keep_btn)
	_label_buttons()
	flash = ColorRect.new()
	flash.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	flash.color = Color(1, 1, 1, 0)
	add_child(_ignore(flash))
	ring = _tr("res://assets/gen/fx/pack_ring.png", 1.0)
	ring.visible = false
	fx_layer.add_child(ring)
	_relayout()


func _label_buttons() -> void:
	fast_btn.text = "Fast: on" if fast else "Fast: off"
	var can := mini(keep_n, maxi(1, views.size()) if not views.is_empty() else keep_n)
	if picks.size() >= can:
		keep_btn.text = "Keep %d card%s" % [picks.size(), "" if picks.size() == 1 else "s"]
	else:
		keep_btn.text = "Pick %d more (%d/%d)" % [can - picks.size(), picks.size(), can]


func _relayout() -> void:
	vp = get_viewport_rect().size
	var compact := vp.y < 600.0
	title.add_theme_font_size_override("font_size", 26 if compact else 38)
	title_bar.reset_size()
	title_bar.position = Vector2(roundf((vp.x - title_bar.size.x) / 2.0), 4 if compact else 14)
	sub.position = Vector2(0, title_bar.position.y + title_bar.get_combined_minimum_size().y + (0 if compact else 4))
	sub.size = Vector2(vp.x, 22)
	foot.position = Vector2(0, vp.y - (62 if compact else 78))
	foot.size = Vector2(vp.x, 56)
	hint.position = Vector2(40, foot.position.y - 34)
	hint.size = Vector2(vp.x - 80, 28)
	pack_home = (vp - pack_box.size) / 2.0 + Vector2(0, 6)
	rays.position = vp / 2.0 - rays.size / 2.0
	halo.position = vp / 2.0 - halo.size / 2.0
	if sheen and state == "present":
		# the foil catches the light: a bright band sweeps across it every couple of seconds
		var ph := fmod(t, 2.4) / 0.8
		sheen.visible = ph < 1.0 and not reduced
		sheen.position.x = lerpf(-PW * pps * 0.5, PW * pps * 1.2, minf(ph, 1.0))
	if state == "present" and pack_box.get_meta("in", false):
		pack_box.position = pack_home
	if not views.is_empty():
		_fan()
		for i in views.size():
			if not busy[i]:
				(views[i] as Control).position = home_pos[i]
				(views[i] as Control).rotation = home_rot[i]


# ------------------------------------------------------------------ present and tear
func _present() -> void:
	pack_box.position = pack_home + Vector2(0, vp.y)
	pack_box.scale = Vector2(0.6, 0.6)
	pack_box.rotation = -0.3
	var tw := create_tween().set_parallel()
	tw.tween_property(pack_box, "position", pack_home, 0.5 * sp).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(pack_box, "scale", Vector2.ONE, 0.5 * sp).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(pack_box, "rotation", 0.0, 0.5 * sp).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.chain().tween_callback(func(): pack_box.set_meta("in", true))
	Sound.sfx("pack_rustle", -2.0)
	rays.scale = Vector2(0.2, 0.2)
	create_tween().tween_property(rays, "scale", Vector2.ONE, 0.8 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	if fast:
		get_tree().create_timer(0.45).timeout.connect(func(): if state == "present": _tear())


func _tear() -> void:
	if state != "present":
		return
	state = "deal"
	_prewarm()
	dragging = false
	if not instant:
		sheen_box.visible = false
		Sound.sfx("rip", 0.0, 0.03)
		UIKit.buzz(60)
		_shake(10.0)
		_flash(Color(1, 0.95, 0.8), 0.45)
		tear_line.size.x = PW * pps
		var sg := strip.global_position
		var tw := create_tween().set_parallel()
		tw.tween_property(strip, "position", strip.position + Vector2(vp.x * 0.35, -vp.y * 0.45), 0.6).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.tween_property(strip, "rotation", 2.4, 0.6)
		tw.tween_property(strip, "modulate:a", 0.0, 0.6).set_delay(0.2)
		tw.tween_property(tear_line, "modulate:a", 0.0, 0.3)
		var mouth := sg + Vector2(PW * 0.5 * pps, strip_n * pps)
		if pop:
			# the hero lunges out at you as the pack bursts
			var pt := create_tween()
			pt.tween_property(pop, "scale", Vector2(1.18, 1.18), 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			pt.tween_property(pop, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_QUAD)
		_burst(mouth, [Color(0.95, 0.9, 0.78), tint, RCOL[DeckCards.RAR[best]]], 22, 360.0, "res://assets/gen/fx/pack_scrap.png", 0.9, 3.0)
		_burst(mouth, [Color(1, 0.95, 0.7)], 12, 260.0, "res://assets/gen/fx/pack_spark.png", 0.6, 2.0)
		_tear_juice(mouth)
	_deal()


## The tear's extra light: the foil flares and settles, and a pack with a Rare or better inside throws a ring and
## sparks of that rarity's colour (a chime for Epic and up). The pack's art is left as it is.
func _tear_juice(mouth: Vector2) -> void:
	winding = false
	create_tween().tween_property(pack_box, "scale", Vector2.ONE, 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	foil_mat.set_shader_parameter("strength", 1.5)
	create_tween().tween_method(func(v: float): foil_mat.set_shader_parameter("strength", v), 1.5, foil_base, 0.6)
	if best < 2:
		return
	var col: Color = RCOL[DeckCards.RAR[best]]
	_burst(mouth, [col, col.lightened(0.5), Color.WHITE], _fxn(8 + best * 5), 300.0 + best * 40.0, "res://assets/gen/fx/pack_spark.png", 0.8, 1.2)
	if not ring.visible:
		ring.visible = true
		ring.position = mouth - ring.size / 2.0
		ring.scale = Vector2(0.3, 0.3)
		ring.modulate = Color(col.lightened(0.3), 0.9)
		var tr := create_tween().set_parallel()
		tr.tween_property(ring, "scale", Vector2.ONE * (2.0 + 0.5 * best), 0.5).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tr.tween_property(ring, "modulate:a", 0.0, 0.55)
		tr.chain().tween_callback(func(): if hold_i < 0: ring.visible = false)
	if best >= 3:
		Sound.sfx("cine_shine", -8.0, 0.02, 0.9 + 0.05 * best)


## A particle count for the Gfx preset: full on High, fewer on Medium, a handful on Low.
func _fxn(n: int) -> int:
	return maxi(1, roundi(n * clampf(float(Gfx.k("fx")) * 1.6, 0.4, 1.0)))


## The rarity tell's colour: the best card's for Rare and up, else the warm light of an ordinary pack.
func _tell_col() -> Color:
	return RCOL[DeckCards.RAR[best]] if best >= 2 else Color(1.0, 0.9, 0.6)


func _deal() -> void:
	var offers: Array = pk["offers"]
	var n := offers.size()
	k = clampf(minf((vp.x - 60.0) / (n * 68.0), (_band().y - _band().x - 30.0) / 84.0), 1.0, 3.4)
	_fan()
	_prewarm.call_deferred()  # (the 3D views start building as the cards come out, face down)
	var mouth := pack_home + Vector2(PW * 0.5 * pps, strip_n * pps + 10)
	for i in n:
		var cv := DeckCardView.new().setup(offers[i], k, false)
		cv.mouse_filter = Control.MOUSE_FILTER_IGNORE
		views.append(cv)
		lift.append(0.0)
		busy.append(false)
		tags.append(null)
		crays.append(null)
		var ri := DeckCards.rar_i(offers[i]["r"])
		var gl: Panel = null
		if ri >= 2:
			gl = _back_glow(RCOL[offers[i]["r"]], Vector2(60, 84) * k)
			cards_layer.add_child(gl)
		glows.append(gl)
		fglows.append(null)
		cards_layer.add_child(cv)
		if instant:
			cv.position = home_pos[i]
			cv.rotation = home_rot[i]
			continue
		busy[i] = true
		cv.position = mouth - cv.size / 2.0
		cv.scale = Vector2(0.35, 0.35)
		var d := (0.35 + i * 0.13) * sp
		var tw := create_tween()
		tw.tween_interval(d)
		tw.tween_callback(Sound.sfx.bind("deal", -3.0, 0.02, 1.0 + i * 0.07))
		tw.tween_property(cv, "position", mouth - cv.size / 2.0 - Vector2(0, 70 + 40 * k), 0.14 * sp).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(cv, "scale", Vector2(0.7, 0.7), 0.14 * sp)
		tw.tween_property(cv, "position", home_pos[i], 0.3 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(cv, "scale", Vector2.ONE, 0.3 * sp)
		tw.parallel().tween_property(cv, "rotation", home_rot[i], 0.3 * sp)
		var idx := i
		tw.tween_callback(func(): busy[idx] = false)
		if gl:
			var tg := create_tween()
			tg.tween_interval(d + 0.4 * sp)
			tg.tween_property(gl, "modulate:a", 0.9 if ri >= 3 else 0.6, 0.3)
	if instant:
		_to_reveal()
		return
	var tot := (0.35 + n * 0.13 + 0.5) * sp
	var tp := create_tween()
	tp.tween_interval(tot)
	tp.tween_property(pack_box, "position", pack_home + Vector2(0, vp.y), 0.45 * sp).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	tp.parallel().tween_property(pack_box, "rotation", 0.35, 0.45 * sp)
	tp.parallel().tween_property(halo, "modulate:a", 0.0, 0.45 * sp)
	tp.parallel().tween_property(rays, "modulate:a", 0.1, 0.6 * sp)
	tp.tween_callback(_to_reveal)


func _to_reveal() -> void:
	if state == "reveal" or state == "done":
		return
	state = "reveal"
	_prewarm()
	pack_box.visible = false
	for i in views.size():
		busy[i] = false
		(views[i] as Control).position = home_pos[i]
		(views[i] as Control).rotation = home_rot[i]
		(views[i] as Control).scale = Vector2.ONE
		if glows[i] != null:
			(glows[i] as Panel).modulate.a = 0.9 if DeckCards.rar_i(views[i].card["r"]) >= 3 else 0.6
	flip_btn.visible = true
	keep_btn.visible = true
	hint.text = "Tap a card to flip it" + ("  ·  hold the burning ones to reveal them" if best >= 5 else "")


## The rarity tell on a card back: a frame in the rarity colour with a soft outer glow (Rare and up).
func _back_glow(col: Color, sz: Vector2) -> Panel:
	var p := Panel.new()
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0, 0, 0, 0)
	sb.draw_center = false
	sb.set_border_width_all(int(maxf(2.0, k * 1.5)))
	sb.border_color = col.lightened(0.25)
	sb.shadow_color = Color(col, 0.75)
	sb.shadow_size = int(k * 7.0)
	sb.set_corner_radius_all(int(k * 2.0))
	sb.set_expand_margin_all(k * 1.0)
	p.add_theme_stylebox_override("panel", sb)
	p.size = sz
	p.pivot_offset = sz / 2.0
	p.modulate.a = 0.0
	return p


## The free band for the cards: from under the title lines to above the hint (y from, y to).
func _band() -> Vector2:
	return Vector2(sub.position.y + (30.0 if vp.y < 600.0 else 44.0), hint.position.y - 4.0)


## A slightly arced fan across the middle of the screen.
func _fan() -> void:
	var n: int = pk["offers"].size()
	var cw := 60.0 * k
	var ch := 84.0 * k
	var gap := minf(14.0 * k * 0.5, 18.0)
	var w := n * cw + (n - 1) * gap
	var x0 := (vp.x - w) / 2.0
	var b := _band()
	var top := (b.x + b.y - ch) / 2.0
	home_pos.resize(n)
	home_rot.resize(n)
	var mid := (n - 1) / 2.0
	for i in n:
		var o := i - mid
		home_pos[i] = Vector2(x0 + i * (cw + gap), top + o * o * 4.0 * k / 2.0)
		home_rot[i] = o * 0.035


# ------------------------------------------------------------------ flips
func _card_at(p: Vector2) -> int:
	for i in range(views.size() - 1, -1, -1):
		var cv: Control = views[i]
		if Rect2(cv.position, cv.size).grow(4).has_point(p):
			return i
	return -1


## Tap a card: flip it, or (face up) pick or unpick it. Also the test and bot entry point.
func tap(i: int) -> void:
	if state == "present":
		_tear()
	if state == "deal":
		_to_reveal()
	if i < 0 or i >= views.size() or state != "reveal":
		return
	var cv: DeckCardView = views[i]
	if not cv.face_up:
		_flip(i)
		return
	if picks.has(i):
		picks.erase(i)
		cv.set_picked(false)
		_tag(i, false)
		Sound.sfx("click", -4.0)
	elif picks.size() < keep_n:
		picks.append(i)
		cv.set_picked(true)
		_tag(i, true)
		Sound.sfx("coin", -6.0, 0.03, 1.2)
	_label_buttons()
	if impact.is_valid():
		var chosen: Array = []
		for pi in picks:
			chosen.append((views[int(pi)] as DeckCardView).card)
		hint.text = impact.call(chosen) if not chosen.is_empty() else "Pick up to %d to keep" % keep_n


var quick := false  # Skip: cards turn at once, without the celebrations


func _flip(i: int) -> void:
	var cv: DeckCardView = views[i]
	if cv.face_up:
		return
	var r: String = cv.card["r"]
	var ri := DeckCards.rar_i(r)
	if instant:
		cv.set_face(true)
		_on3d(i)
		_after_flips()
		return
	if quick:
		cv.set_face(true)
		_on3d(i)
		_face_up_fx(i, ri)
		if glows[i] != null:
			(glows[i] as Control).visible = false
		_burst(cv.position + cv.size / 2.0, [RCOL[r], Color.WHITE], 4 + ri * 2, 120.0 + ri * 30.0, "res://assets/gen/fx/pack_spark.png", 0.5, 1.0)
		_after_flips()
		return
	busy[i] = true
	var big := ri >= 3
	var tw := create_tween()
	if ri >= 2 and not fast:
		# the tell: a Rare or better shivers before it turns (harder the rarer)
		var r0: float = home_rot[i]
		var a := 0.03 + 0.012 * ri
		tw.tween_property(cv, "rotation", r0 + a, 0.04)
		tw.tween_property(cv, "rotation", r0 - a, 0.06)
		tw.tween_property(cv, "rotation", r0, 0.04)
	if ri >= 5:
		tw.tween_interval(0.06)  # a beat of silence before the slam
	tw.tween_property(cv, "scale", Vector2(0.0, 1.08), 0.09 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(func():
		cv.set_face(true)
		_on3d(i)
		_face_up_fx(i, ri)
		_foil_flash(cv, ri)
		_celebrate(i, ri))
	if big:
		tw.tween_interval(0.08)  # hit-stop
	tw.tween_property(cv, "scale", Vector2(1.18 if big else (1.1 if ri >= 2 else 1.04), 1.18 if big else (1.1 if ri >= 2 else 1.04)), 0.12 * sp).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(cv, "scale", Vector2.ONE, 0.25 * sp).set_trans(Tween.TRANS_QUAD)
	tw.tween_callback(func():
		busy[i] = false
		_after_flips()
		if ri >= 3 or CardFinish.honoured(cv.card):
			_showcase(i))
	Sound.sfx("flip", -4.0, 0.0, 1.0 + ri * 0.09)


## The card's face catches the light as it lands: a white-hot flash fading to its colours (Rare and up), with a glint
## of sound for Legendary and up.
func _foil_flash(cv: Control, ri: int) -> void:
	if ri < 2 or instant:
		return
	var f := 1.4 + 0.18 * ri * (0.5 if reduced else 1.0)
	cv.modulate = Color(f, f, f)
	create_tween().tween_property(cv, "modulate", Color.WHITE, 0.35 + 0.05 * ri).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	if ri >= 4:
		Sound.sfx("cine_shine", -10.0, 0.03, 1.2)


func _celebrate(i: int, ri: int) -> void:
	var cv: DeckCardView = views[i]
	var c := cv.position + cv.size / 2.0
	var col: Color = RCOL[cv.card["r"]]
	if glows[i] != null:
		create_tween().tween_property(glows[i], "modulate:a", 0.0, 0.4)
	if ri <= 1:
		_burst(c + Vector2(0, cv.size.y * 0.4), [Color(0.8, 0.75, 0.65, 0.8)], 7, 90.0, "res://assets/gen/fx/pack_spark.png", 0.4, 1.0)
		return
	_burst(c, [col, col.lightened(0.4), Color.WHITE], 10 + ri * 6, 160.0 + ri * 50.0, "res://assets/gen/fx/pack_spark.png", 0.7, 2.0)
	if ri == 2:
		Sound.sfx("reveal_rare", -2.0)
		return
	# epic and up: rays behind the card, a banner, a shake, a holo sheen
	var rr := _tr("res://assets/gen/fx/pack_rays.png", k * 0.9)
	rr.modulate = Color(col, 0.0)
	rr.position = c - rr.size / 2.0
	rr.scale = Vector2(0.2, 0.2)
	cards_layer.add_child(rr)
	cards_layer.move_child(rr, 0)
	crays[i] = rr
	var tw := create_tween().set_parallel()
	tw.tween_property(rr, "scale", Vector2.ONE, 0.5).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(rr, "modulate:a", 0.55 if ri < 5 else 0.8, 0.3)
	_banner(cv, str(DeckCards.RAR[ri]).to_upper() + "!", col)
	_sheen(cv)
	_shake(8.0 if ri < 5 else 18.0)
	if ri >= 5:
		Sound.sfx("reveal_mythic")
		UIKit.buzz(140)
		_flash(col.lightened(0.5), 0.85)
		ring.visible = true
		ring.position = c - ring.size / 2.0
		ring.scale = Vector2(0.2, 0.2)
		ring.modulate = Color(col.lightened(0.3), 1.0)
		var tr := create_tween().set_parallel()
		tr.tween_property(ring, "scale", Vector2(9, 9), 0.7).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tr.tween_property(ring, "modulate:a", 0.0, 0.7)
		_burst(c, [Color(1, 0.3, 0.3), Color(1, 0.85, 0.3), Color(0.4, 0.9, 1), Color(0.8, 0.5, 1), Color.WHITE], 46, 520.0, "res://assets/gen/fx/pack_scrap.png", 1.3, 2.4)
	else:
		Sound.sfx("reveal_epic")
		UIKit.buzz(70)
		_flash(col, 0.3)


func _after_flips() -> void:
	for cv in views:
		if not (cv as DeckCardView).face_up:
			return
	flip_btn.visible = false
	skip_btn.visible = false
	if picks.is_empty():
		hint.text = "Pick up to %d to keep" % keep_n


func flip_all() -> void:
	if state == "present":
		_tear()
	if state == "deal":
		_to_reveal()
	var d := 0.0
	for i in views.size():
		if not (views[i] as DeckCardView).face_up:
			if instant:
				_flip(i)
			else:
				get_tree().create_timer(d).timeout.connect(_flip.bind(i))
				d += 0.16 * sp
	flip_btn.visible = false


# ------------------------------------------------------------------ keep
## Keep the picked cards. Keeping fewer than you may asks first (unless switched off); `force` skips the question
## (bots and tests).
func finish(force := false) -> void:
	if state == "done" or has_node("Confirm"):
		return
	var can := mini(keep_n, views.size()) if not views.is_empty() else keep_n
	if not force and picks.size() < can and bool(Game.p["settings"].get("pack_warn", true)):
		_confirm_fewer(can)
		return
	state = "done"
	_end_showcase()
	for k in _pre3d:
		if is_instance_valid(_pre3d[k]):
			(_pre3d[k] as Node).queue_free()
	_pre3d.clear()
	_v3_queue.clear()  # (the cards built stay 3D as they leave; they go with the screen)
	keep_btn.disabled = true
	flip_btn.visible = false
	fast_btn.visible = false
	skip_btn.visible = false
	if instant:
		finished.emit(picks.duplicate())
		return
	for fg in fglows:
		if fg != null:
			(fg as Control).queue_free()
	fglows.fill(null)
	if not picks.is_empty():
		_summary()
		return
	hint.text = ""
	for i in views.size():
		var cv: DeckCardView = views[i]
		busy[i] = true
		if tags[i] != null:
			(tags[i] as Control).queue_free()
			tags[i] = null
		if crays[i] != null:
			create_tween().tween_property(crays[i], "modulate:a", 0.0, 0.3)
		if glows[i] != null:
			(glows[i] as Control).visible = false
		if picks.has(i):
			var dest := bench_target - cv.size * 0.15
			if bench_target == Vector2.ZERO:
				dest = Vector2(vp.x * 0.3, vp.y + 40)
			var up := cv.position + Vector2(0, -40)
			var tw := create_tween()
			tw.tween_interval(picks.find(i) * 0.12)
			tw.tween_property(cv, "position", up, 0.15).set_ease(Tween.EASE_OUT)
			tw.tween_property(cv, "position", dest, 0.4).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
			tw.parallel().tween_property(cv, "scale", Vector2(0.3, 0.3), 0.4)
			tw.parallel().tween_property(cv, "rotation", -0.3, 0.4)
			tw.tween_callback(func(): Sound.sfx("stamp", -2.0))
			tw.tween_property(cv, "modulate:a", 0.0, 0.1)
		else:
			# burn away: darken, embers rise, fade
			var c := cv.position + cv.size / 2.0
			var tw := create_tween().set_parallel()
			tw.tween_property(cv, "modulate", Color(0.6, 0.25, 0.15, 0.0), 0.5)
			tw.tween_property(cv, "scale", Vector2(0.9, 0.9), 0.5)
			_burst(c, [Color(1, 0.55, 0.2), Color(1, 0.8, 0.3), Color(0.5, 0.2, 0.1)], 12, 120.0, "res://assets/gen/fx/pack_spark.png", 0.8, -1.5)
	if not picks.is_empty():
		Sound.sfx("tear", -10.0, 0.05, 1.6)
	create_tween().tween_property(bg, "color:a", 0.0, 0.6)
	create_tween().tween_property(rays, "modulate:a", 0.0, 0.4)
	var tf := create_tween()
	tf.tween_interval(0.75)
	tf.tween_callback(func(): finished.emit(picks.duplicate()))


## "You can keep N": choose more (default), or keep fewer anyway; a box switches the question off for good.
func _confirm_fewer(can: int) -> void:
	var dim := UIKit.dimmer(0.55)
	dim.name = "Confirm"
	add_child(dim)
	var cc := CenterContainer.new()
	cc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dim.add_child(cc)
	var panel := UIKit.framed("main", 18)
	cc.add_child(panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	panel.add_child(v)
	var left := can - picks.size()
	var t := UIKit.label("You can keep %d card%s." % [can, "" if can == 1 else "s"], 24, UIKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	t.add_theme_font_override("font", UIKit.font("title"))
	v.add_child(t)
	var msg := "You've picked none yet." if picks.is_empty() else "You've picked %d: %d more is free." % [picks.size(), left]
	v.add_child(UIKit.label(msg + " Cards you leave are gone.", 16, UIKit.INK, HORIZONTAL_ALIGNMENT_CENTER))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12)
	v.add_child(row)
	var more := UIKit.style(UIKit.button("Choose %d more" % left, func(): dim.queue_free(), 18, Vector2(200, 52)), "primary")
	more.name = "ChooseMore"
	row.add_child(more)
	var anyway := UIKit.button("Take none" if picks.is_empty() else "Keep %d anyway" % picks.size(), func():
		dim.queue_free()
		await get_tree().process_frame
		finish(true), 16, Vector2(200, 52))
	anyway.name = "KeepAnyway"
	row.add_child(anyway)
	var cb := CheckBox.new()
	cb.text = "Don't ask me again"
	cb.add_theme_font_size_override("font_size", 14)
	cb.toggled.connect(func(on: bool):
		Game.p["settings"]["pack_warn"] = not on
		Game.save())
	var cbw := CenterContainer.new()
	cbw.add_child(cb)
	v.add_child(cbw)
	more.grab_focus()
	Sound.sfx("click", -4.0)


func _toggle_fast() -> void:
	fast = not fast
	sp = 0.55 if fast else 1.0
	Game.p["settings"]["pack_fast"] = fast
	Game.save()
	_label_buttons()
	if fast and state == "present":
		_tear()


# ------------------------------------------------------------------ input and motion
func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			_press(e.position)
		else:
			_release(e.position)
		accept_event()
	elif e is InputEventMouseMotion:
		if dragging:
			_drag(e.position)
		hover_i = _card_at(e.position) if state == "reveal" else -1
		if hover_i != hum_i:
			hum_i = hover_i
			if hover_i >= 0 and not (views[hover_i] as DeckCardView).face_up:
				var ri := DeckCards.rar_i(views[hover_i].card["r"])
				Sound.sfx("pack_rustle", -14.0, 0.1, 1.3)
				if ri >= 3:
					Sound.sfx("pack_charge", -16.0 + ri, 0.02, 0.7 + 0.08 * ri)  # a low hum: something big


func _unhandled_key_input(e: InputEvent) -> void:
	if not (e is InputEventKey and e.pressed and not e.echo):
		return
	if e.keycode in [KEY_SPACE, KEY_ENTER]:
		if state == "arrive":
			handout.finish()
		elif state == "present":
			_tear()
		elif state == "deal":
			_to_reveal()
		elif state == "reveal":
			if show_i >= 0:
				if _can_hurry():
					_end_showcase()
			elif _all_up():
				finish()
			else:
				skip()
		elif state == "done" and summary != null:
			_summary_done()
		get_viewport().set_input_as_handled()


func _press(p: Vector2) -> void:
	match state:
		"arrive":
			handout.finish()
		"present":
			if winding:
				return
			dragging = true
			drag_x0 = p.x
			drag_moved = 0.0
			tear_p = 0.0
			tore_snd = false
			tick_n = 0
			# the pack gives under your fingers
			var tw := create_tween()
			tw.tween_property(pack_box, "scale", Vector2(1.03, 0.97), 0.08).set_ease(Tween.EASE_OUT)
		"deal":
			_to_reveal()
		"done":
			if summary != null:
				_summary_done()
		"reveal":
			if show_i >= 0:
				if _can_hurry():
					_end_showcase()
				return
			var i := _card_at(p)
			if i < 0:
				return
			var cv: DeckCardView = views[i]
			if not cv.face_up and DeckCards.rar_i(cv.card["r"]) >= 5 and not fast:
				hold_i = i
				hold_t = 0.0
				Sound.sfx("pack_charge", -2.0)
				ring.visible = true
				return
			tap(i)


func _drag(p: Vector2) -> void:
	drag_moved = maxf(drag_moved, absf(p.x - drag_x0))
	tear_p = clampf(drag_moved / (pack_box.size.x * 0.9), 0.0, 1.0)
	tear_line.size.x = tear_p * pack_box.size.x
	tear_line.position.x = 0.0 if p.x >= drag_x0 else pack_box.size.x * (1.0 - tear_p)
	strip.rotation = -0.18 * tear_p
	foil_mat.set_shader_parameter("strength", foil_base + 0.6 * tear_p)
	var ticks := int(tear_p * 10.0)
	while tick_n < ticks:
		tick_n += 1
		Sound.sfx("tear", -16.0 + tick_n * 0.6, 0.0, 0.85 + tick_n * 0.07)
		UIKit.buzz(6 + tick_n)
		var fx := tear_line.position.x + (tear_line.size.x if p.x >= drag_x0 else 0.0)
		var at := pack_box.position + Vector2(fx, tear_line.position.y)
		var col := _tell_col()
		_burst(at, [col, col.lightened(0.5), Color(1, 0.95, 0.8)], _fxn(3 + mini(best, 5)), 140.0, "res://assets/gen/fx/pack_spark.png", 0.45, 1.6)
	if tear_p > 0.15 and not tore_snd:
		tore_snd = true
		Sound.sfx("tear", -6.0, 0.05, 1.3)
	if tear_p >= 1.0:
		_tear()


## A tap tears the pack after a breath of anticipation: it squeezes, strains (in its rarity's colour) and rips.
func _wind_up() -> void:
	if fast or reduced:
		_tear()
		return
	winding = true
	Sound.sfx("pack_charge", -10.0, 0.02, 1.3 + 0.05 * best)
	var tw := create_tween()
	tw.tween_property(pack_box, "scale", Vector2(1.07, 0.92), 0.12).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(pack_box, "scale", Vector2(0.97, 1.05), 0.07).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(func():
		if state == "present":
			_tear()
		winding = false)


func _release(_p: Vector2) -> void:
	if state == "present" and dragging:
		dragging = false
		if tear_p >= 0.6:
			_tear()
		elif drag_moved < 12.0:
			_wind_up()
		else:
			var tw := create_tween().set_parallel()
			tw.tween_property(tear_line, "size:x", 0.0, 0.2)
			tw.tween_property(strip, "rotation", 0.0, 0.25).set_trans(Tween.TRANS_BACK)
			tw.tween_property(pack_box, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK)
			tear_p = 0.0
	if hold_i >= 0:
		var i := hold_i
		hold_i = -1
		ring.visible = false
		if hold_t < HOLD and i < views.size():
			hint.text = "Keep holding to reveal it!"
			(views[i] as Control).position = home_pos[i]


func _process(delta: float) -> void:
	t += delta
	_build3d_next()
	for i3 in v3s:
		_sync3d(int(i3))
	if show_i >= 0 and _show_until > 0 and Time.get_ticks_msec() >= _show_until:
		_end_showcase()
	rays.rotation += delta * 0.12
	if shake_amt > 0.0:
		shake_amt = maxf(0.0, shake_amt - delta * 60.0)
		position = Vector2(randf_range(-1, 1), randf_range(-1, 1)) * shake_amt
	elif position != Vector2.ZERO:
		position = Vector2.ZERO
	if pop:
		# depth: the hero leans out toward the cursor (or sways on its own on touch) more than the wrapper does
		var c := pack_box.position + pack_box.size / 2.0
		var m := get_local_mouse_position()
		var tl := Vector2(clampf((m.x - c.x) / (vp.x * 0.5), -1.0, 1.0), clampf((m.y - c.y) / (vp.y * 0.5), -1.0, 1.0))
		if DisplayServer.is_touchscreen_available():
			tl = Vector2(sin(t * 0.9), sin(t * 1.3) * 0.6)
		ptl = ptl.lerp(tl, minf(1.0, delta * 8.0))
		var want := pop_home + tl * pack_box.size.y * 0.025 + Vector2(0, sin(t * 2.6) * pack_box.size.y * 0.005)
		pop.position = pop.position.lerp(want, minf(1.0, delta * 8.0))
		foil_mat.set_shader_parameter("tilt", tl)
	if sheen and state == "present":
		# the foil catches the light: a bright band sweeps across it every couple of seconds
		var ph := fmod(t, 2.4) / 0.8
		sheen.visible = ph < 1.0 and not reduced
		sheen.position.x = lerpf(-PW * pps * 0.5, PW * pps * 1.2, minf(ph, 1.0))
	if state == "present" and pack_box.get_meta("in", false):
		pack_box.position = pack_home + Vector2(0, sin(t * 2.2) * 6.0)
		pack_box.rotation = sin(t * 1.4) * 0.025 + ptl.x * 0.05  # it leans toward the pointer, like the cards do
		if dragging and tear_p > 0.0:
			# the rumble builds as the tear runs (in the tell's strength: the rarer, the harder)
			var rb := tear_p * (2.0 + best) * (0.3 if reduced else 1.0)
			pack_box.position += Vector2(randf_range(-1, 1), randf_range(-1, 1)) * rb
			pack_box.rotation += randf_range(-1, 1) * 0.004 * rb
		if best >= 4 and not dragging and not winding:
			# Legendary and up: the foil flares now and then, with a faint chime
			glint_t -= delta
			if glint_t <= 0.0:
				glint_t = randf_range(1.8, 3.0)
				var gt := create_tween()
				gt.tween_method(func(v: float): foil_mat.set_shader_parameter("strength", v), foil_base, 1.4, 0.12)
				gt.tween_method(func(v: float): foil_mat.set_shader_parameter("strength", v), 1.4, foil_base, 0.45)
				sheen.visible = not reduced
				Sound.sfx("abil_chime", -20.0, 0.05, 1.5)
		# the tell: a pack with something big inside strains and leaks light at the seam
		if best >= 3:
			strain_t -= delta
			var strain := clampf(0.25 - absf(strain_t), 0.0, 0.25) / 0.25 if strain_t < 0.25 else 0.0
			pack_box.rotation += randf_range(-1, 1) * 0.012 * (best - 2) * strain
			if strain_t < -0.25:
				strain_t = randf_range(0.9, 1.6)
				Sound.sfx("pack_rustle", -6.0, 0.1)
			seam.color.a = 0.25 + 0.2 * (best - 2) * (0.5 + 0.5 * sin(t * 7.0))
			if best >= 5:
				spark_t -= delta
				if spark_t <= 0.0:
					spark_t = 0.07
					var sp0 := pack_box.position + Vector2(randf_range(4.0, PW - 4.0) * pps, strip_n * pps)
					_burst(sp0, [RCOL[DeckCards.RAR[best]], Color(1, 0.9, 0.5)], 1, 70.0, "res://assets/gen/fx/pack_spark.png", 0.6, -1.0)
		halo.modulate.a = 0.3 + 0.08 * best + 0.06 * sin(t * 3.0)
	# card backs: rarity glow pulses; mythic and secret backs throw sparks
	if state == "reveal" or state == "deal":
		spark_t -= delta
		for i in views.size():
			var cv: DeckCardView = views[i]
			var gl = glows[i]
			if gl != null and not cv.face_up:
				(gl as Panel).position = cv.position
				(gl as Panel).rotation = cv.rotation
				(gl as Panel).scale = cv.scale
				if state == "reveal" and DeckCards.rar_i(cv.card["r"]) >= 3:
					(gl as Panel).modulate.a = 0.7 + 0.3 * sin(t * 4.0 + i)
			if spark_t <= 0.0 and not cv.face_up and DeckCards.rar_i(cv.card["r"]) >= 5:
				var p := cv.position + Vector2(randf() * cv.size.x, randf_range(0.1, 0.4) * cv.size.y)
				_burst(p, [RCOL[cv.card["r"]], Color(1, 0.9, 0.5)], 1, 40.0, "res://assets/gen/fx/pack_spark.png", 0.7, -1.2)
		if spark_t <= 0.0:
			spark_t = 0.09
	if state == "reveal":
		for i in views.size():
			if busy[i] or i == hold_i:
				continue
			var cv: DeckCardView = views[i]
			var want := (-26.0 if picks.has(i) else (-12.0 if i == hover_i and cv.face_up else (-6.0 if i == hover_i else 0.0))) * clampf(k / 2.5, 0.5, 1.4)
			if vp.y < 600.0:
				want *= 0.5
			lift[i] = lerpf(float(lift[i]), want, minf(1.0, delta * 14.0))
			cv.position = home_pos[i] + Vector2(0, lift[i])
			if i == hover_i and not cv.face_up and DeckCards.rar_i(cv.card["r"]) >= 3:
				# something big under your finger: the card trembles (its glow is already pulsing)
				cv.position += Vector2(randf_range(-1, 1), randf_range(-1, 1)) * (DeckCards.rar_i(cv.card["r"]) - 2) * (0.4 if reduced else 1.0)
			var tilt := 0.0
			if i == hover_i and cv.face_up:
				tilt = clampf((get_local_mouse_position().x - (cv.position.x + cv.size.x / 2.0)) / cv.size.x, -0.5, 0.5) * 0.08
			cv.rotation = lerpf(cv.rotation, float(home_rot[i]) + tilt, minf(1.0, delta * 12.0))
			var hl: bool = i == hover_i and cv.face_up and show_i < 0
			if hl != cv.lenti:
				cv.hover_lenticular(hl)  # the card under the pointer gets the lenticular print
			if tags[i] != null:
				(tags[i] as Control).position = cv.position + Vector2(cv.size.x / 2.0 - (tags[i] as Control).size.x / 2.0, -(tags[i] as Control).size.y * 0.3)
			if crays[i] != null:
				(crays[i] as TextureRect).position = cv.position + cv.size / 2.0 - (crays[i] as TextureRect).size / 2.0
		for i in fglows.size():
			var fg = fglows[i]
			if fg != null:
				var cv3: Control = views[i]
				(fg as Control).position = cv3.position + cv3.size / 2.0 - (fg as Control).size / 2.0
				(fg as Control).scale = cv3.scale
				(fg as Control).modulate.a = (0.5 + 0.2 * sin(t * 3.0 + i)) * (1.0 if not picks.has(i) else 1.4)
		if hold_i >= 0:
			hold_t += delta
			var cv2: DeckCardView = views[hold_i]
			var a := hold_t / HOLD
			cv2.position = home_pos[hold_i] + Vector2(randf_range(-1, 1), randf_range(-1, 1)) * (2.0 + a * 9.0)
			ring.visible = true
			ring.scale = Vector2.ONE * lerpf(7.0, 1.2, clampf(a, 0.0, 1.0)) * k / 2.5
			ring.position = cv2.position + cv2.size / 2.0 - ring.size / 2.0
			ring.modulate = Color(RCOL[cv2.card["r"]], clampf(a, 0.2, 1.0))
			if hold_t >= HOLD:
				var i2 := hold_i
				hold_i = -1
				cv2.position = home_pos[i2]
				_flip(i2)


# ------------------------------------------------------------------ effects
func _shake(amt: float) -> void:
	if instant:
		return
	shake_amt = maxf(shake_amt, amt * (0.3 if reduced else 1.0))


func _flash(col: Color, amount: float) -> void:
	if instant:
		return
	if reduced:
		amount *= 0.25
	flash.color = Color(col.r, col.g, col.b, amount)
	create_tween().tween_property(flash, "color:a", 0.0, 0.45)


## Bits flying out of a point: up and out, then falling (gravity > 0) or rising (gravity < 0) as they fade.
func _burst(at: Vector2, cols: Array, n: int, speed: float, tex: String, life: float, gravity: float) -> void:
	if instant:
		return
	var tx: Texture2D = UIKit.tex(tex)
	for j in n:
		var b := TextureRect.new()
		b.texture = tx
		b.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		b.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		b.stretch_mode = TextureRect.STRETCH_SCALE
		b.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var s := randf_range(0.7, 1.4)
		b.size = PackArt.fx_size(tex) * s
		b.pivot_offset = b.size / 2.0
		b.position = at - b.size / 2.0
		b.modulate = cols[j % cols.size()]
		fx_layer.add_child(b)
		var ang := randf_range(-PI, 0.0) if gravity >= 0.0 else randf_range(-PI * 0.85, -PI * 0.15)
		var v := Vector2.from_angle(ang) * randf_range(0.4, 1.0) * speed
		var l := life * randf_range(0.7, 1.2)
		var mid := at + v * l * 0.5
		var end := at + v * l + Vector2(0, gravity * 60.0 * l)
		var tw := create_tween()
		tw.tween_property(b, "position", mid - b.size / 2.0, l * 0.45).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(b, "rotation", randf_range(-6, 6), l)
		tw.tween_property(b, "position", end - b.size / 2.0, l * 0.55).set_ease(Tween.EASE_IN)
		tw.parallel().tween_property(b, "modulate:a", 0.0, l * 0.55)
		tw.tween_callback(b.queue_free)


func _banner(cv: Control, text: String, col: Color) -> void:
	var bx := Control.new()
	bx.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var bt := PackArt.fx_rect("res://assets/gen/fx/pack_banner.png", clampf(k * 0.42, 0.7, 1.4))
	bt.modulate = col
	bx.add_child(bt)
	bx.size = bt.size
	var l := UIKit.label(text, int(clampf(k * 9.0, 14.0, 30.0)), Color(0.1, 0.06, 0.1), HORIZONTAL_ALIGNMENT_CENTER)
	l.add_theme_font_override("font", UIKit.font("title"))
	l.add_theme_constant_override("outline_size", 0)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.size = Vector2(bt.size.x, bt.size.y * 0.8)
	bx.add_child(l)
	bx.pivot_offset = bx.size / 2.0
	bx.position = cv.position + Vector2(cv.size.x / 2.0 - bx.size.x / 2.0, cv.size.y * 0.08)
	bx.scale = Vector2(2.6, 2.6)
	bx.modulate.a = 0.0
	fx_layer.add_child(bx)
	var tw := create_tween()
	tw.tween_property(bx, "scale", Vector2.ONE, 0.18).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.parallel().tween_property(bx, "modulate:a", 1.0, 0.12)
	tw.tween_callback(Sound.sfx.bind("stamp", -4.0))
	tw.tween_interval(1.1)
	tw.tween_property(bx, "position:y", bx.position.y - 20, 0.4)
	tw.parallel().tween_property(bx, "modulate:a", 0.0, 0.4)
	tw.tween_callback(bx.queue_free)


func _sheen(cv: Control) -> void:
	if cv is DeckCardView and CardFinish.honoured((cv as DeckCardView).card):
		return  # a card with honours shows its own finish (CardFace)
	var ov := ColorRect.new()
	ov.position = Vector2(2, 2) * k
	ov.size = Vector2(56, 80) * k
	ov.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ov.material = UIKit.finish_material("holo")
	cv.add_child(ov)
	var tw := create_tween()
	tw.tween_interval(0.6)
	tw.tween_property(ov, "modulate:a", 0.0, 0.8)
	tw.tween_callback(ov.queue_free)


func _tag(i: int, on: bool) -> void:
	if tags[i] != null:
		(tags[i] as Control).queue_free()
		tags[i] = null
	if not on or instant:
		return
	var bx := Control.new()
	bx.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var bt := PackArt.fx_rect("res://assets/gen/fx/pack_banner.png", clampf(k * 0.3, 0.6, 1.0))
	bt.modulate = UIKit.GOLD
	bx.add_child(bt)
	bx.size = bt.size
	var l := UIKit.label("KEEP", int(clampf(k * 6.0, 12.0, 20.0)), Color(0.12, 0.08, 0.04), HORIZONTAL_ALIGNMENT_CENTER)
	l.add_theme_font_override("font", UIKit.font("title"))
	l.add_theme_constant_override("outline_size", 0)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.size = Vector2(bt.size.x, bt.size.y * 0.8)
	bx.add_child(l)
	bx.pivot_offset = bx.size / 2.0
	fx_layer.add_child(bx)
	tags[i] = bx
	bx.scale = Vector2(1.6, 1.6)
	create_tween().tween_property(bx, "scale", Vector2.ONE, 0.15).set_trans(Tween.TRANS_BACK)


# ------------------------------------------------------------------ portraits, the spotlight, skip and the summary
func _all_up() -> bool:
	for cv in views:
		if not (cv as DeckCardView).face_up:
			return false
	return true


## Skip: every card turns at once (no celebrations); you still choose the keepers.
func skip() -> void:
	if state == "arrive":
		handout.finish()
	if state == "present":
		_tear()
	if state == "deal":
		_to_reveal()
	quick = true
	_show_queue.clear()
	_end_showcase()
	for i in views.size():
		if not (views[i] as DeckCardView).face_up:
			_flip(i)
	quick = false
	skip_btn.visible = false
	flip_btn.visible = false
	Sound.sfx("deal", -4.0, 0.0, 1.3)


## A card just turned face up: its unit swings (and keeps swinging from Rare up), and a glow of its rarity rises behind it.
func _face_up_fx(i: int, ri: int) -> void:
	var cv: DeckCardView = views[i]
	if cv.portrait:
		cv.portrait.mode = "attack" if ri >= 2 else "still"
		cv.portrait.rest = 1.6 - ri * 0.1
		cv.portrait.punch()
	if ri >= 2 and fglows[i] == null and not instant:
		var g := TextureRect.new()
		g.texture = UIKit.tex("res://assets/gen/ui/deck/glow.png")
		g.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		g.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		g.stretch_mode = TextureRect.STRETCH_SCALE
		g.size = cv.size * Vector2(1.9, 1.6)
		g.pivot_offset = g.size / 2.0
		g.mouse_filter = Control.MOUSE_FILTER_IGNORE
		g.modulate = Color(RCOL[cv.card["r"]], 0.0)
		var add := CanvasItemMaterial.new()
		add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		g.material = add
		cards_layer.add_child(g)
		cards_layer.move_child(g, 0)
		g.position = cv.position + cv.size / 2.0 - g.size / 2.0
		fglows[i] = g


var _show_queue: Array = []
var _spot: ColorRect
var _spot3d: Card3DView = null   # the spotlit card in 3D (Card3DView), over its flat twin while it is shown
var _pre3d := {}                 # card index -> its 3D view, built ahead (unseen) so its showing never waits on it
var v3s := {}                    # card index -> the card in 3D for the whole selection (built while it is face down)
var _v3_queue: Array = []        # cards whose 3D view is still to be built (one a frame, so no single long stall)
var _v3_on := {}                 # card index -> true once its 3D view has taken the flat card's place
var _show_until := 0             # the showing ends then (ms, real time: a stalled frame can't eat it); 0 not started
var _show_skip := 0              # taps hurry it on from then (ms)
const SHOW_HOLD := 1.9           # seconds a spotlit card stays (from when it is really on screen)
const SHOW_MIN := 1.5            # ...and never less than this, whatever the speed


## Epic and better step into the spotlight: the card grows in the middle of the screen, its unit swinging, then goes
## back to its place (tap to hurry). Several wait their turn.
func _showcase(i: int) -> void:
	if instant or state != "reveal":
		return
	if show_i >= 0:
		_show_queue.append(i)
		return
	show_i = i
	var cv: DeckCardView = views[i]
	busy[i] = true
	if _spot == null:
		_spot = ColorRect.new()
		_spot.color = Color(0.02, 0.012, 0.01, 0.0)
		_spot.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		_spot.mouse_filter = Control.MOUSE_FILTER_IGNORE
		cards_layer.add_child(_spot)
	cards_layer.move_child(_spot, -1)
	cards_layer.move_child(cv, -1)
	if crays[i] != null:
		(crays[i] as Control).visible = false
	var S := _spot_scale(cv)
	var centre := vp / 2.0 - cv.size / 2.0 + Vector2(0, -8)
	var col: Color = RCOL[cv.card["r"]]
	show_tw = create_tween()
	show_tw.set_parallel()
	show_tw.tween_property(cv, "position", centre, 0.24 * sp).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	show_tw.tween_property(cv, "scale", Vector2(S, S), 0.24 * sp).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	show_tw.tween_property(cv, "rotation", 0.0, 0.2 * sp)
	show_tw.tween_property(_spot, "color:a", 0.6, 0.2 * sp)
	_show_until = 0
	_show_skip = 0
	if Card3DView.available() and not _v3_on.has(i):
		# (its own 3D view isn't ready yet) a 3D card built now, kept unseen while the flat one grows into place
		_spot3d = _pre3d.get(i) if is_instance_valid(_pre3d.get(i)) else _make3d(i, S)
		_pre3d.erase(i)
		cards_layer.move_child(_spot3d, -1)
	show_tw.chain().tween_callback(func():
		if show_i != i:
			return
		if _v3_on.has(i):
			_hold(i, SHOW_HOLD * sp)  # (it is in 3D already: it grows where it is)
		elif _spot3d == null:
			cv.set_lenticular(true)  # the flat card's lenticular print
			_hold(i, (1.5 if DeckCardView.lenti_ok() else 1.15) * sp)
		elif _spot3d.is_shown:
			_show3d(i)
		else:
			_spot3d.shown.connect(_on_spot_shown.bind(i), CONNECT_ONE_SHOT)
			# (should it never come, the flat card carries on after a while)
			get_tree().create_timer(4.0, true, false, true).timeout.connect(_spot_fallback.bind(i)))
	Sound.sfx("whoosh", -6.0, 0.0, 0.8)


func _on_spot_shown(i: int) -> void:
	if show_i == i:
		_show3d(i)


func _spot_fallback(i: int) -> void:
	if show_i == i and _show_until == 0:
		if _spot3d:
			_spot3d.queue_free()
			_spot3d = null
		(views[i] as DeckCardView).set_lenticular(true)
		_hold(i, 1.5 * sp)


## The spotlit card in 3D is drawn: it takes the flat one's place, and its time starts.
func _show3d(i: int) -> void:
	var cv: DeckCardView = views[i]
	_spot3d.modulate.a = 1.0
	cv.modulate.a = 0.0
	if cv.portrait:
		cv.portrait.punch()
	var col: Color = RCOL[cv.card["r"]]
	_burst(vp / 2.0, [col, col.lightened(0.5), Color.WHITE], 18, 300.0, "res://assets/gen/fx/pack_spark.png", 0.8, 1.2)
	_hold(i, SHOW_HOLD * sp)


## The showing's clock: it ends after secs of real time (at least SHOW_MIN), and taps hurry it on after a moment.
func _hold(i: int, secs: float) -> void:
	if _spot3d == null:
		var cv: DeckCardView = views[i]
		if cv.portrait:
			cv.portrait.punch()
		var col: Color = RCOL[cv.card["r"]]
		_burst(vp / 2.0, [col, col.lightened(0.5), Color.WHITE], 18, 300.0, "res://assets/gen/fx/pack_spark.png", 0.8, 1.2)
	var now := Time.get_ticks_msec()
	_show_until = now + int(maxf(secs, SHOW_MIN if _spot3d != null else secs) * 1000.0)
	_show_skip = now + 300


## A card's 3D view at its spotlit size, unseen until it is drawn (S: the spotlight's scale).
func _make3d(i: int, S: float) -> Card3DView:
	var cv: DeckCardView = views[i]
	var centre := vp / 2.0 - cv.size / 2.0 + Vector2(0, -8)
	var v := Card3DView.new().setup(cv.card, Rect2(centre + cv.size / 2.0 * (Vector2.ONE - Vector2(S, S)), cv.size * S))
	v.modulate.a = 0.0  # (it still renders: its face bakes and its shaders compile out of sight)
	cards_layer.add_child(v)
	return v


func _spot_scale(cv: DeckCardView) -> float:
	return clampf(minf(vp.y * 0.66 / cv.size.y, vp.x * 0.42 / cv.size.x), 1.0, 1.9)


## Queue every card's 3D view, built one a frame while the pack tears and deals and the cards still lie face down: the
## slow builds (faces, dioramas, the shaders' first compile) happen then, so a card turns straight into its 3D self and
## stays so for the whole selection. (They go with the screen.)
func _prewarm() -> void:
	if instant or not Card3DView.available() or not v3s.is_empty() or not _v3_queue.is_empty():
		return
	for i in views.size():
		_v3_queue.append(i)


## Build the next waiting card's 3D view (unseen, face down still: it bakes and renders out of sight; _sync3d keeps it
## on its flat card, which it replaces when the card turns).
func _build3d_next() -> void:
	if _v3_queue.is_empty():
		return
	var i := int(_v3_queue.pop_front())
	if i >= views.size():
		return
	var cv: DeckCardView = views[i]
	var v := Card3DView.new().setup(cv.card, Rect2(Vector2.ZERO, cv.size), {}, _spot_scale(cv))
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE  # (the pack screen takes the taps)
	v.modulate.a = 0.0
	cards_layer.add_child(v)
	v3s[i] = v
	_sync3d(i)
	if cv.face_up:
		_on3d(i)


## The card has turned: its 3D view takes the flat card's place for the rest of the selection.
func _on3d(i: int) -> void:
	if not v3s.has(i) or not is_instance_valid(v3s[i]) or _v3_on.has(i) or show_i == i:
		return
	var v: Card3DView = v3s[i]
	if not v.is_shown:
		# (not drawn yet, on a slow device: the flat card stays until it is)
		if not v.shown.is_connected(_on3d.bind(i)):
			v.shown.connect(_on3d.bind(i), CONNECT_ONE_SHOT)
		return
	_v3_on[i] = true
	(views[i] as CanvasItem).self_modulate.a = 0.0
	for ch in (views[i] as Node).get_children():
		if ch is CanvasItem:
			(ch as CanvasItem).visible = false
	_sync3d(i)


## Keep a card's 3D view on its flat card: the same centre, scale, turn and fade; the pointer tilts it.
func _sync3d(i: int) -> void:
	var v: Card3DView = v3s[i]
	var cv: DeckCardView = views[i]
	if not is_instance_valid(v):
		return
	var xf := cv.get_transform()
	var centre := xf * (cv.size / 2.0)
	# just over its flat card (which the spotlight lifts to the top)
	var ci := cv.get_index()
	if v.get_index() != ci + 1:
		cards_layer.move_child(v, ci + (1 if v.get_index() > ci else 0))
	v.pivot_offset = Vector2.ZERO
	v.rotation = cv.rotation
	v.scale = cv.scale / v.ss
	v.position = centre - Transform2D(v.rotation, v.scale, 0.0, Vector2.ZERO) * (v.size / 2.0)
	v.modulate.a = cv.modulate.a if _v3_on.has(i) else 0.0
	if _v3_on.has(i):
		# (the flat card rebuilds itself when it turns: keep its pieces hidden under the 3D one)
		for ch in cv.get_children():
			if ch is CanvasItem and (ch as CanvasItem).visible:
				(ch as CanvasItem).visible = false
		if i == hover_i:
			var lp := (get_local_mouse_position() - centre) / (cv.size * cv.scale)
			v.card3d.aim = lp
		elif v.card3d.aim != Vector2.INF:
			v.card3d.aim = Vector2.INF


## A tap may end the showing only once it has been on screen a moment (taps made during a stall don't count).
func _can_hurry() -> bool:
	return _show_until > 0 and Time.get_ticks_msec() >= _show_skip


func _end_showcase() -> void:
	if show_i < 0:
		return
	_show_until = 0
	var i := show_i
	show_i = -1
	if show_tw and show_tw.is_valid():
		show_tw.kill()
	var cv: DeckCardView = views[i]
	if _spot3d:
		_spot3d.queue_free()
		_spot3d = null
	cv.set_lenticular(false)
	cv.modulate.a = 1.0
	if cv.face_up:
		_on3d(i)  # (its 3D view was built while it was spotlit flat: it takes over now)
	if crays[i] != null:
		(crays[i] as Control).visible = true
	var tw := create_tween().set_parallel()
	tw.tween_property(cv, "position", home_pos[i], 0.2 * sp).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(cv, "scale", Vector2.ONE, 0.2 * sp)
	tw.tween_property(cv, "rotation", float(home_rot[i]), 0.2 * sp)
	if _spot:
		tw.tween_property(_spot, "color:a", 0.0, 0.2 * sp)
	tw.chain().tween_callback(func():
		busy[i] = false
		if not _show_queue.is_empty() and state == "reveal":
			_showcase(int(_show_queue.pop_front())))


## The keepers gather in the middle under "JOINS YOUR ARMY" with what they add; the rest burn away. Tap (or wait) to go on.
func _summary() -> void:
	hint.text = ""
	title.text = "JOINS YOUR ARMY"
	var chosen: Array = []
	for pi in picks:
		chosen.append((views[int(pi)] as DeckCardView).card)
	sub.text = impact.call(chosen) if impact.is_valid() else ""
	sub.add_theme_color_override("font_color", UIKit.GREEN)
	var n := picks.size()
	var cw: float = (views[0] as Control).size.x
	var gap := 26.0
	var x0 := (vp.x - (n * cw + (n - 1) * gap)) / 2.0
	var y := (_band().x + _band().y - (views[0] as Control).size.y) / 2.0
	for i in views.size():
		var cv: DeckCardView = views[i]
		busy[i] = true
		if tags[i] != null:
			(tags[i] as Control).queue_free()
			tags[i] = null
		if crays[i] != null:
			create_tween().tween_property(crays[i], "modulate:a", 0.0, 0.3)
		if glows[i] != null:
			(glows[i] as Control).visible = false
		var k2 := picks.find(i)
		if k2 >= 0:
			var tw := create_tween().set_parallel()
			tw.tween_property(cv, "position", Vector2(x0 + k2 * (cw + gap), y), 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT).set_delay(0.08 * k2)
			tw.tween_property(cv, "rotation", 0.0, 0.3)
			tw.tween_property(cv, "scale", Vector2.ONE, 0.3)
			tw.chain().tween_callback(func():
				if cv.portrait:
					cv.portrait.punch()
				Sound.sfx("stamp", -6.0, 0.03, 1.0 + 0.1 * k2)
				_burst(cv.position + cv.size / 2.0, [UIKit.GOLD, Color.WHITE], 10, 180.0, "res://assets/gen/fx/pack_spark.png", 0.6, 1.0))
		else:
			var c := cv.position + cv.size / 2.0
			var tw2 := create_tween().set_parallel()
			tw2.tween_property(cv, "modulate", Color(0.6, 0.25, 0.15, 0.0), 0.5)
			tw2.tween_property(cv, "scale", Vector2(0.9, 0.9), 0.5)
			_burst(c, [Color(1, 0.55, 0.2), Color(1, 0.8, 0.3), Color(0.5, 0.2, 0.1)], 12, 120.0, "res://assets/gen/fx/pack_spark.png", 0.8, -1.5)
	Sound.sfx("cine_shine", -8.0)
	summary = Control.new()
	summary.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(summary)
	keep_btn.visible = false
	var cb := UIKit.style(UIKit.button("Continue", _summary_done, 20, Vector2(240, 54)), "primary")
	cb.name = "Continue"
	foot.add_child(cb)
	hint.text = "Tap anywhere to continue"
	var tm := get_tree().create_timer(3.2 if pack_total <= 1 else 2.2)
	tm.timeout.connect(func(): if summary != null: _summary_done())


## Leave the summary: the keepers fly down to the army tray, then the screen closes.
func _summary_done() -> void:
	if summary == null:
		return
	summary.queue_free()
	summary = null
	hint.text = ""
	for c in foot.get_children():
		(c as Control).visible = false
	for i in views.size():
		if not picks.has(i):
			continue
		var cv: DeckCardView = views[i]
		var dest := bench_target - cv.size * 0.15
		if bench_target == Vector2.ZERO:
			dest = Vector2(vp.x * 0.3, vp.y + 40)
		var tw := create_tween()
		tw.tween_interval(picks.find(i) * 0.08)
		tw.tween_property(cv, "position", dest, 0.35).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		tw.parallel().tween_property(cv, "scale", Vector2(0.3, 0.3), 0.35)
		tw.parallel().tween_property(cv, "rotation", -0.3, 0.35)
		tw.tween_property(cv, "modulate:a", 0.0, 0.1)
	Sound.sfx("tear", -10.0, 0.05, 1.6)
	create_tween().tween_property(bg, "color:a", 0.0, 0.5)
	create_tween().tween_property(rays, "modulate:a", 0.0, 0.4)
	var tf := create_tween()
	tf.tween_interval(0.55)
	tf.tween_callback(func(): finished.emit(picks.duplicate()))
