class_name Home
extends Node2D
## The home screen: a live village that grows with everyone you've brought home. Residents live in their
## faction's quarter, walk to work by day (woodcutting, fishing, mining, smithing, trading, drilling, guarding),
## gather at the fire at dusk and turn in at night. Heroes (the rare and special cards you extracted with) get
## landmarks and statues. The camp menu sits in a side panel that can be tucked away.

signal deploy(run: Dictionary)
signal raid_start
signal start_run(seed: int)

const FLAT := 0.75
const MAX_ACTORS := 240
const SPEED := 20.0
var db: DataDB
var b: Dictionary
var V: Dictionary
var world: Node2D
var entities: Node2D
var cam: Camera2D
var canvas_mod: CanvasModulate
var fire: Sprite2D
var ui: CanvasLayer
var camp: Camp
var panel_btn: Button
var info: Label
var rate_lbl: Label
var tier_lbl: Label
var hud_chips := {}
var toast_box: VBoxContainer
var panel_w := 600.0
var tier := 0
var outer_r := 120.0
var houses := {}       # resident id -> ground position of their home
var work := {}         # building id -> ground position
var square: Array = [] # gathering spots around the fire
var actors: Array = [] # {spr, rid, home, work_at, to, mode, t, hero, guard}
var wanderers: Array = []
var window_lights: Array = []
var anim_t := 0.0
var tick_t := 0.0
var save_t := 0.0
var hour_override := -1.0
var _drag := false
var _drag_from := Vector2.ZERO
var _pinch := {}
var _pinch_d := 0.0
var placing := ""          # decoration being placed (tap the ground)
var edit_decor := false    # tap a decoration to remove it
var memorial_at := Vector2(-80, 46)
var visitor_at := Vector2.ZERO
var decor_pos: Array = []
var raid_btn: Button
var atmos: Atmosphere
var season := "spring"
var festival_on := false
var popup: PanelContainer


func _ready() -> void:
	db = Data
	b = Game.p["bpa"]
	V = b["village"]
	if OS.has_feature("web"):
		var q := str(JavaScriptBridge.eval("location.search", true))
		var k := q.find("hour=")
		if k >= 0:
			hour_override = float(q.substr(k + 5, 2).to_int())
	canvas_mod = CanvasModulate.new()
	add_child(canvas_mod)
	world = Node2D.new()
	add_child(world)
	_build()
	_build_ui()
	Sound.music("music_village")
	var away: Dictionary = Game.home_away
	if int(away.get("gold", 0)) + int(away.get("salvage", 0)) >= 10:
		toast("While you were away the village earned %d gold and %d salvage." % [int(away["gold"]), int(away["salvage"])], UIKit.GREEN)
		Game.home_away = {}
	_arrivals()
	if not bool(KingLook.ensure(db, b).get("created", false)) and not Engine.has_meta("headless_test"):
		open_king_creator.call_deferred()


## The King creator, full screen over the village; the menu refreshes when it closes.
func open_king_creator() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 30
	add_child(layer)
	var kc := KingCreator.new()
	layer.add_child(kc)
	kc.done.connect(func(): layer.queue_free(); camp._refresh())


func g(p: Vector2) -> Vector2:
	return Vector2(p.x, p.y * FLAT)


# ------------------------------------------------------------------ building the village
func _ring_slots(count: int) -> Array:
	var out: Array = []
	var ring := 0
	while out.size() < count:
		var r := 120.0 + ring * 56.0
		var n := int(TAU * r / 62.0)
		for k in n:
			var a := float(k) / n * TAU + ring * 0.37
			if absf(wrapf(a - PI / 2.0, -PI, PI)) < 0.28:
				continue  # keep the road to the gate clear
			out.append(Vector2(cos(a) * r, sin(a) * r * 0.78))
			if out.size() >= count:
				break
		ring += 1
	return out


func _build() -> void:
	UIKit.clear(world)
	actors.clear()
	wanderers.clear()
	window_lights.clear()
	houses.clear()
	work.clear()
	tier = HomeRules.tier(db, b)
	var H: Dictionary = db.act["home"]
	var res: Array = V["residents"]
	# who lives where: heroes of Mythic/Secret get their own landmark; everyone else shares faction houses (4 to a house)
	var by_f := {}
	var grand: Array = []
	var statues: Array = []
	for r in res:
		if r.get("hero", false) and (r["r"] == "mythic" or r["r"] == "secret"):
			grand.append(r)
			continue
		if r.get("hero", false) and r["r"] == "legendary":
			statues.append(r)
		if not by_f.has(r["f"]):
			by_f[r["f"]] = []
		by_f[r["f"]].append(r)
	var facs: Array = by_f.keys()
	facs.sort_custom(func(x, y): return by_f[x].size() > by_f[y].size())
	var house_count := grand.size()
	for f in facs:
		house_count += int(ceil(by_f[f].size() / 4.0))
	var slots := _ring_slots(maxi(house_count, 6))
	outer_r = 120.0
	for s in slots:
		outer_r = maxf(outer_r, s.length())
	_ground(outer_r + 220.0)
	entities = Node2D.new()
	entities.y_sort_enabled = true
	world.add_child(entities)
	# the fire and the square
	fire = _spr("res://assets/gen/props/bigfire.png", Vector2.ZERO, 2)
	_light(fire, Color(1.0, 0.62, 0.32), 3.4, 1.0)
	for k in 12:
		var a := float(k) / 12.0 * TAU
		square.append(Vector2(cos(a) * 34.0, sin(a) * 26.0))
	# the king holds court by the fire, under his banner
	var K := KingLook.ensure(db, b)
	var ks := Sprite2D.new()
	if King3D.enabled():
		# his 3D figure as a little pixel sprite (KingPixelView), idling by the fire
		var kv := KingPixelView.new(Vector2i(64, 80), 2.5)  # rendered at 2x and drawn at half size: finer pixels
		kv.yaw = 0.35
		ks.add_child(kv)
		kv.show_look(db, K)
		ks.texture = kv.get_texture()
		ks.material = KingPixelView.pixel_material()
		ks.scale = Vector2(0.5, 0.5)
		ks.offset = Vector2(0, -30)
	else:
		ks.texture = KingLook.texture(db, K)
		ks.hframes = 10
		ks.offset = Vector2(0, -12)
	ks.position = g(Vector2(0, 30))
	ks.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	entities.add_child(ks)
	var pole := Sprite2D.new()
	pole.texture = Heraldry.texture(db, K["arms"])
	pole.offset = Vector2(0, -26)
	pole.position = g(Vector2(14, 28))
	pole.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	entities.add_child(pole)
	# hero statues around the square, boss trophies beside them
	for k in statues.size():
		var a := PI * 1.15 + k * 0.42
		var sp := Vector2(cos(a) * 62.0, sin(a) * 46.0)
		_spr("res://assets/gen/home/plinth.png", sp)
		var st := _spr("res://assets/gen/buildings/statue.png", sp + Vector2(0, -4))
		st.modulate = db.arar_color("legendary").lightened(0.3)
	var bk := 0
	for bid in b["journal"]["bosses"]:
		var a2 := PI * 1.85 - bk * 0.4
		var tp := Vector2(cos(a2) * 66.0, sin(a2) * 48.0)
		var tro := _spr("res://assets/gen/buildings/statue.png", tp)
		tro.scale *= 1.5
		tro.modulate = Color(0.75, 0.55, 0.85)
		bk += 1
	# houses
	var si := 0
	for r in grand:
		var p: Vector2 = slots[si]
		si += 1
		var hh := _spr("res://assets/gen/home/hero_home.png", p)
		hh.modulate = Color(1, 1, 1).lerp(db.arar_color(r["r"]), 0.35)
		_window(hh, 1.2)
		houses[int(r["id"])] = p
	var style_path := func(f: String) -> String:
		var st: String = H["styles"].get(f, "marsh")
		match tier:
			0:
				return "res://assets/gen/buildings/bedroll.png"
			1:
				return "res://assets/gen/buildings/tent_%s.png" % st
			2:
				return "res://assets/gen/buildings/hut_%s.png" % st
		return "res://assets/gen/buildings/house_%s.png" % st
	for f in facs:
		var members: Array = by_f[f]
		var fc := HomeRules.faction_color(db, f)
		for k in members.size():
			if k % 4 == 0:
				var hp: Vector2 = slots[si]
				si += 1
				var hs := _spr(style_path.call(f), hp)
				hs.modulate = Color.WHITE.lerp(fc, 0.18)
				if tier >= 2:
					_window(hs, 0.8)
				if k == 0:
					_banner(hp + Vector2(16, 4), fc)
			houses[int(members[k]["id"])] = slots[si - 1]
	# job buildings outside the houses
	var angles := {"lumber": 200.0, "dock": 150.0, "watchtower": 265.0, "training": 25.0, "quarry": 330.0, "forge": 105.0, "market": 60.0}
	for id in H["buildings"]:
		var a3 := deg_to_rad(float(angles.get(id, 0.0)))
		var rr := outer_r + 80.0
		if id == "market" or id == "forge":
			rr = 86.0 if outer_r < 200.0 else outer_r * 0.45
		var bp := Vector2(cos(a3) * rr, sin(a3) * rr * 0.78)
		work[id] = bp
		if not V["buildings"].has(id):
			continue
		var B: Dictionary = H["buildings"][id]
		var bs := _spr("res://assets/gen/%s.png" % B["sprite"], bp)
		if id == "forge":
			_light(bs, Color(1.0, 0.5, 0.2), 1.2, 0.9, Vector2(0, -6))
		elif id != "dock" and id != "quarry" and id != "lumber":
			_window(bs, 0.6)
		if id == "market":
			_spr("res://assets/gen/props/caravan.png", bp + Vector2(34, 10))
	_army_quarter()
	# walls, lamps and banners grow with the tier
	if tier >= 2:
		for k in 8:
			var a4 := float(k) / 8.0 * TAU + 0.2
			var lp := _spr("res://assets/gen/home/lamp.png", Vector2(cos(a4) * 92.0, sin(a4) * 70.0))
			_light(lp, Color(1.0, 0.8, 0.5), 0.9, 0.7, Vector2(0, -20))
	if tier >= 3:
		var wr := outer_r + 150.0
		var piece := "res://assets/gen/home/wall.png" if tier >= 5 else "res://assets/gen/buildings/palisade.png"
		var n := int(TAU * wr / 15.0)
		for k in n:
			var a5 := float(k) / n * TAU
			if absf(wrapf(a5 - PI / 2.0, -PI, PI)) < 0.16:
				continue
			_spr(piece, Vector2(cos(a5) * wr, sin(a5) * wr * 0.78))
	var fk := 0
	for fid in b["journal"]["factions"]:
		if fk >= 40:
			break
		_banner(Vector2(-60 + (fk % 20) * 14, outer_r * 0.78 + 120.0 + (fk / 20) * 16), HomeRules.faction_color(db, fid))
		fk += 1
	# people
	var list: Array = res.duplicate()
	list.sort_custom(func(x, y): return x.get("hero", false) and not y.get("hero", false))
	for r in list.slice(0, MAX_ACTORS):
		_add_actor(r)
	_build_extras()
	for k in mini(3 + tier * 3, 18):
		var vs := _spr("res://assets/gen/people/villager.png", Vector2(randf_range(-80, 80), randf_range(-60, 60)), 2)
		vs.offset = Vector2(0, -8)
		if k % 3 == 2:
			vs.scale *= 0.7  # children
		vs.set_meta("to", _wander_target())
		wanderers.append(vs)
	cam_fit()


## The memorial, decorations, burned buildings, festival bunting and visitors.
func _build_extras() -> void:
	var now := Time.get_unix_time_from_system()
	# memorial: a stone for every hero lost (the first 24 shown)
	_spr("res://assets/gen/buildings/memorial.png", memorial_at)
	var lost: Array = V["lost"]
	for k in mini(lost.size(), 24):
		var a := float(k) * 0.55
		var gp := memorial_at + Vector2(cos(a) * (16.0 + k), sin(a) * (10.0 + k * 0.6) + 8.0)
		var st := _spr("res://assets/gen/props/rock.png", gp)
		st.scale *= 0.5
		st.modulate = Color(0.7, 0.7, 0.75)
	# decorations you placed
	decor_pos.clear()
	for d in V["decor"]:
		var D: Dictionary = db.act["home"]["decor"].get(d["id"], {})
		if D.is_empty():
			continue
		var p := Vector2(float(d["x"]), float(d["y"]))
		decor_pos.append(p)
		if D.get("flag", false):
			_banner(p, UIKit.BANNERS[decor_pos.size() % UIKit.BANNERS.size()])
		else:
			var ds := _spr("res://assets/gen/%s.png" % D["sprite"], p)
			if D.get("light", false):
				_window(ds, 0.8)
	# burned buildings smoulder
	for bld in V["burned"]:
		if HomeRules.burned(b, bld, now) and work.has(bld):
			var smoke := _spr("res://assets/gen/fx/light_shaft.png", work[bld])
			smoke.modulate = Color(0.3, 0.3, 0.3, 0.5)
	# festival bunting around the square
	festival_on = HomeRules.festival_active(b, now)
	if festival_on:
		for k in 16:
			var a1 := float(k) / 16.0 * TAU
			var fp := Vector2(cos(a1) * 70.0, sin(a1) * 52.0)
			var flag := Polygon2D.new()
			flag.polygon = PackedVector2Array([Vector2(-3, -22), Vector2(3, -22), Vector2(0, -16)])
			flag.color = UIKit.BANNERS[k % UIKit.BANNERS.size()]
			flag.position = g(fp)
			entities.add_child(flag)
		var conf := CPUParticles2D.new()
		conf.amount = 40
		conf.lifetime = 3.0
		conf.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
		conf.emission_rect_extents = Vector2(80, 10)
		conf.gravity = Vector2(0, 20)
		conf.initial_velocity_min = 5.0
		conf.initial_velocity_max = 20.0
		conf.color_ramp = Gradient.new()
		conf.color_ramp.set_color(0, Color(1, 0.8, 0.3))
		conf.color_ramp.set_color(1, Color(0.6, 0.8, 1.0, 0.0))
		conf.position = Vector2(0, -60)
		world.add_child(conf)
	# a visitor waits by the gate
	var vis: Dictionary = V["visitor"]
	if not vis.is_empty():
		visitor_at = Vector2(26, outer_r * 0.78 + 40.0)
		var who := {"trader": "trader", "bard": "bard", "collector": "elder"}.get(vis["kind"], "trader") as String
		var vsp := _spr("res://assets/gen/people/%s.png" % who, visitor_at, 2)
		vsp.offset = Vector2(0, -8)
		vsp.modulate = Color(1.1, 1.05, 0.9)


func _ground(radius: float) -> void:
	var R := int(radius / 16.0) + 12
	var dock := Vector2(cos(deg_to_rad(150.0)), sin(deg_to_rad(150.0)) * 0.78) * (outer_r + 80.0)
	var quarry := Vector2(cos(deg_to_rad(330.0)), sin(deg_to_rad(330.0)) * 0.78) * (outer_r + 80.0)
	var gl := GroundLayer.new(-R - 10, -R, 2 * R + 21, 2 * R + 1)
	for y in range(-R, R + 1):
		for x in range(-R - 10, R + 11):
			var p := Vector2(x * 16 + 8, y * 16 + 8)
			var d := Vector2(p.x, p.y / 0.78).length()
			var row := 10
			if d < 40.0 or (absf(p.x) < 14.0 and p.y > 0.0):
				row = 11
			elif (p - dock - Vector2(-40, 20)).length() < 46.0:
				row = 1
			elif (p - quarry).length() < 40.0:
				row = 3
			elif d > radius:
				row = 0
			gl.set_cell(x, y, row)
	var gs := gl.build(R)
	world.add_child(gs)
	world.move_child(gs, 0)


func _spr(path: String, ground: Vector2, hframes := 1) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = UIKit.lit_tex(path) if hframes == 1 else UIKit.tex(path)
	s.hframes = hframes
	var t: Texture2D = UIKit.tex(path)
	s.offset = Vector2(0, -t.get_height() / 2.0)
	s.position = g(ground)
	var sh := Sprite2D.new()
	sh.texture = UIKit.tex("res://assets/gen/fx/shadow.png")
	var k := t.get_width() / float(hframes) * 0.85 / 24.0
	sh.scale = Vector2(k, k * FLAT)
	sh.position = Vector2(0, -1)
	sh.show_behind_parent = true
	s.add_child(sh)
	(entities if entities else world).add_child(s)
	return s


func _light(parent: Node2D, col: Color, sc: float, en: float, off := Vector2(0, -8)) -> PointLight2D:
	if not UIKit.lights_on():
		return null
	var l := PointLight2D.new()
	l.texture = UIKit.light_texture()
	l.texture_scale = sc
	l.color = col
	l.energy = en
	l.position = off
	l.scale = Vector2(1, FLAT)
	l.set_meta("base", en)
	parent.add_child(l)
	return l


func _window(parent: Node2D, en: float) -> void:
	var l := _light(parent, Color(1.0, 0.75, 0.4), 0.8, en, Vector2(0, -10))
	if l:
		window_lights.append(l)


func _banner(at: Vector2, col: Color) -> void:
	var flag := Polygon2D.new()
	flag.polygon = PackedVector2Array([Vector2(0, -26), Vector2(8, -23), Vector2(0, -20)])
	flag.color = col
	flag.position = g(at)
	var pole := Line2D.new()
	pole.points = PackedVector2Array([Vector2(0, 0), Vector2(0, -26)])
	pole.width = 1.0
	pole.default_color = Color(0.35, 0.25, 0.15)
	flag.add_child(pole)
	entities.add_child(flag)


# ------------------------------------------------------------------ people
func _add_actor(r: Dictionary) -> void:
	var path: String = r.get("sprite", "res://assets/gen/army/%s_%s.png" % [r["f"], r["cls"]])
	if not ResourceLoader.exists(path):
		path = "res://assets/gen/army/militia_infantry.png"
	var tex: Texture2D = UIKit.tex(path)
	var size := tex.get_height()
	var home: Vector2 = houses.get(int(r["id"]), Vector2.ZERO)
	var job: Dictionary = db.act["home"]["jobs"].get(r["job"], db.act["home"]["jobs"]["woodcutting"])
	var wp: Vector2 = work.get(job["building"], Vector2.ZERO) + Vector2(randf_range(-46, 46), randf_range(-10, 30))
	var s := _spr(path, home, int(round(float(tex.get_width()) / size)))
	s.offset = Vector2(0, -size / 2.0)
	if r.get("hero", false):
		var ring := Sprite2D.new()
		ring.texture = UIKit.tex("res://assets/gen/fx/shadow.png")
		ring.scale = Vector2(0.75, 0.75 * FLAT)
		ring.modulate = db.arar_color(r["r"]) if str(r.get("fin", "")) == "" else Color(0.6, 1.0, 1.0)
		var m := CanvasItemMaterial.new()
		m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		ring.material = m
		ring.show_behind_parent = true
		s.add_child(ring)
	var a := {"spr": s, "rid": int(r["id"]), "home": home, "work_at": wp, "to": wp, "mode": "walk", "t": randf_range(0, 20),
		"hero": r.get("hero", false), "guard": r["job"] == "guard", "pos": wp + Vector2(randf_range(-30, 30), randf_range(-20, 20))}
	s.position = g(a["pos"])
	actors.append(a)


func _arrivals() -> void:
	var arr: Array = V["arrivals"]
	if arr.is_empty():
		return
	var gate := Vector2(0, (outer_r + 200.0))
	var heroes_in: Array = []
	for a in actors:
		if arr.has(a["rid"]):
			a["pos"] = gate + Vector2(randf_range(-20, 20), randf_range(0, 60))
			a["to"] = square[randi() % square.size()]
			a["mode"] = "arrive"
			if a["hero"]:
				for r in V["residents"]:
					if int(r["id"]) == a["rid"]:
						heroes_in.append(r)
	toast("%d survivors come home to the village." % arr.size(), UIKit.GOLD)
	for r in heroes_in.slice(0, 4):
		toast("Hero %s (%s) moves in." % [r["name"], HomeRules.hero_label(db, r.get("card", {"k": "unit", "name": r["cls"], "r": r["r"], "fin": r["fin"]}), r["f"])], db.arar_color(r["r"]))
	V["arrivals"] = []
	Game.save()


func _wander_target() -> Vector2:
	if houses.is_empty() or randf() < 0.4:
		return square[randi() % square.size()] * 1.6
	var hs: Array = houses.values()
	return hs[randi() % hs.size()] + Vector2(randf_range(-12, 12), 10)


func _hour() -> float:
	if hour_override >= 0.0:
		return hour_override
	var d := Time.get_datetime_dict_from_system()
	return float(d["hour"]) + float(d["minute"]) / 60.0


func _process(delta: float) -> void:
	anim_t += delta
	if fire:
		fire.frame = int(anim_t * 4.0) % 2
	var h := _hour()
	var phase := "work" if h >= 7.0 and h < 18.0 else ("fire" if h >= 18.0 and h < 22.5 else "sleep")
	if festival_on and phase != "sleep":
		phase = "fire"  # everyone dances around the fire during a festival
	for a in actors:
		_actor(a, delta, phase)
	for w in wanderers:
		var to: Vector2 = w.get_meta("to")
		var cur := Vector2(w.position.x, w.position.y / FLAT)
		var d := to - cur
		if d.length() < 2.0:
			w.set_meta("to", _wander_target())
		else:
			cur += d.normalized() * 14.0 * delta
			w.position = g(cur)
			w.flip_h = d.x < 0
			w.frame = int(anim_t * 6.0) % 2
		w.visible = phase != "sleep"
	# light: real clock day and night
	var night := 0.0
	if h < 6.0 or h >= 21.0:
		night = 1.0
	elif h < 8.0:
		night = 1.0 - (h - 6.0) / 2.0
	elif h >= 18.0:
		night = (h - 18.0) / 3.0
	# the fire crackles only once the village gathers round it in the evening
	Sound.ambient("loop_fire" if night > 0.3 else "")
	var lit := UIKit.lights_on()
	var day := Color(1, 1, 1) if not lit else Color(0.92, 0.9, 0.88)
	var deep := Color(0.26, 0.26, 0.45) if lit else Color(0.62, 0.62, 0.8)
	var st: Array = db.act["home"]["seasons"][season]["tint"]
	canvas_mod.color = day.lerp(deep, night) * Color(float(st[0]), float(st[1]), float(st[2]))
	if atmos:
		atmos.update(cam.get_screen_center_position(), cam.zoom.x, night * 0.8, Color(1, 1, 1), delta)
	for wl in window_lights:
		wl.energy = float(wl.get_meta("base")) * (0.15 + night * 1.0)
	# live earnings
	tick_t += delta
	if tick_t >= 4.0:
		tick_t = 0.0
		var got := HomeRules.accrue(db, b, Time.get_unix_time_from_system())
		if int(got["gold"]) + int(got["salvage"]) + int(got["xp"]) > 0:
			save_t += 1.0
			if camp:
				camp.refresh_header()
			_pop_income(got)
		for ev in HomeRules.tick_events(db, b, Time.get_unix_time_from_system()):
			match ev:
				"raid":
					toast("Monsters are raiding the village! Defend it, or the guards will try alone.", UIKit.RED)
					Sound.sfx("horn")
				"raid_won":
					toast("The guards drove off the raiders on their own.", UIKit.GREEN)
				"raid_lost":
					toast("The raiders got through and set a building on fire.", UIKit.RED)
					_build()
				"visitor":
					toast("A visitor has arrived at the gate. See the Village tab.", UIKit.GOLD)
					_build()
			save_t = 5.0
		if save_t >= 5.0:
			save_t = 0.0
			Game.save()
		_refresh_info()


func _actor(a: Dictionary, dt: float, phase: String) -> void:
	var s: Sprite2D = a["spr"]
	a["t"] = float(a["t"]) - dt
	var want: Vector2 = a["to"]
	if a["mode"] != "arrive" and float(a["t"]) <= 0.0:
		a["t"] = randf_range(12.0, 30.0)
		match phase:
			"work":
				if randf() < 0.75 or a["guard"]:
					want = a["work_at"] + Vector2(randf_range(-10, 10), randf_range(-6, 6))
				else:
					want = square[randi() % square.size()] * 1.8
			"fire":
				want = square[randi() % square.size()] * randf_range(1.0, 1.6)
			_:
				want = a["work_at"] if a["guard"] else a["home"] + Vector2(0, 8)
		a["to"] = want
		a["mode"] = "walk"
	var cur: Vector2 = a["pos"]
	var d := want - cur
	var hf := s.hframes
	if d.length() > 2.0:
		var spd := SPEED * (1.4 if a["mode"] == "arrive" else 1.0)
		cur += d.normalized() * minf(d.length(), spd * dt)
		a["pos"] = cur
		s.position = g(cur)
		s.flip_h = d.x < 0
		s.frame = (2 + int(anim_t * 7.0 + a["rid"]) % 2) if hf >= 8 else 0
		s.visible = true
	else:
		if a["mode"] == "arrive":
			a["mode"] = "walk"
			a["t"] = 2.0
		var at_work: bool = phase == "work" and cur.distance_to(a["work_at"]) < 16.0
		if hf >= 8:
			s.frame = (4 + int(anim_t * 2.5 + a["rid"]) % 2) if at_work else int(anim_t * 2.0 + a["rid"] * 0.3) % 2
		s.visible = not (phase == "sleep" and not a["guard"] and cur.distance_to(a["home"]) < 14.0)


func _pop_income(got: Dictionary) -> void:
	var workers := actors.filter(func(a): return (a["spr"] as Sprite2D).visible)
	if workers.is_empty():
		return
	var a: Dictionary = workers[randi() % workers.size()]
	var txt := ""
	if int(got["gold"]) > 0:
		txt = "+%d gold" % int(got["gold"])
	elif int(got["salvage"]) > 0:
		txt = "+%d salvage" % int(got["salvage"])
	else:
		txt = "+%d xp" % int(got["xp"])
	var l := Label.new()
	l.text = txt
	l.add_theme_font_size_override("font_size", 16)
	l.add_theme_color_override("font_color", UIKit.GOLD)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0))
	l.add_theme_constant_override("outline_size", 4)
	l.scale = Vector2(0.4, 0.4)
	l.position = (a["spr"] as Sprite2D).position + Vector2(-12, -30)
	l.z_index = 20
	world.add_child(l)
	var tw := l.create_tween()
	tw.tween_property(l, "position:y", l.position.y - 14.0, 1.4)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 1.4)
	tw.tween_callback(l.queue_free)


# ------------------------------------------------------------------ camera and input
func cam_fit() -> void:
	if cam == null:
		cam = Camera2D.new()
		world.add_child(cam)
		cam.position_smoothing_enabled = true
	var vs := get_viewport_rect().size
	var span := (outer_r + 170.0) * 2.0
	var z := clampf((vs.x - (panel_w if camp and camp.visible else 0.0)) / span, 0.9, 3.0)
	z = maxf(z, 1.4)
	cam.zoom = Vector2(z, z)
	var shift := (panel_w / 2.0 / z) if camp and camp.visible else 0.0
	cam.position = Vector2(shift, -10)


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP and e.pressed:
			cam.zoom = (cam.zoom * 1.1).clamp(Vector2(0.8, 0.8), Vector2(4, 4))
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN and e.pressed:
			cam.zoom = (cam.zoom / 1.1).clamp(Vector2(0.8, 0.8), Vector2(4, 4))
		elif e.button_index == MOUSE_BUTTON_LEFT:
			_drag = e.pressed
			if e.pressed:
				_drag_from = e.position
			elif e.position.distance_to(_drag_from) < 8.0:
				_tap(e.position)
	elif e is InputEventMouseMotion and _drag and _pinch.size() < 2:
		cam.position -= e.relative / cam.zoom
	elif e is InputEventScreenTouch:
		if e.pressed:
			_pinch[e.index] = e.position
		else:
			_pinch.erase(e.index)
		_pinch_d = 0.0
	elif e is InputEventScreenDrag and _pinch.has(e.index):
		_pinch[e.index] = e.position
		if _pinch.size() == 2:
			var ps: Array = _pinch.values()
			var d: float = (ps[0] as Vector2).distance_to(ps[1])
			if _pinch_d > 0.0:
				cam.zoom = (cam.zoom * (d / _pinch_d)).clamp(Vector2(0.8, 0.8), Vector2(4, 4))
			_pinch_d = d
	elif e is InputEventMagnifyGesture:
		cam.zoom = (cam.zoom * e.factor).clamp(Vector2(0.8, 0.8), Vector2(4, 4))


# ------------------------------------------------------------------ UI
func _build_ui() -> void:
	ui = CanvasLayer.new()
	ui.layer = 5
	add_child(ui)
	var vs := get_viewport_rect().size
	panel_w = clampf(vs.x * 0.56, 420.0, 680.0)
	camp = Camp.new()
	camp.embedded = true
	camp.anchor_left = 1.0
	camp.anchor_right = 1.0
	camp.anchor_bottom = 1.0
	camp.offset_left = -panel_w
	ui.add_child(camp)
	camp.deploy.connect(func(r): deploy.emit(r))
	camp.changed.connect(func(): _build(); _arrivals(); _refresh_info())
	camp.place_decor.connect(begin_place)
	camp.edit_decor.connect(begin_edit)
	camp.raid_start.connect(func(): raid_start.emit())
	camp.start_run.connect(func(sd: int): start_run.emit(sd))
	camp.edit_king.connect(open_king_creator)
	var head := VBoxContainer.new()
	head.position = Vector2(12, 10)
	head.add_theme_constant_override("separation", 8)
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(head)
	# the village plate: tier name, people, heroes, season, and what the village earns per hour
	var plate := UIKit.framed("dark", 12)
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	plate.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	head.add_child(plate)
	var pv := VBoxContainer.new()
	pv.add_theme_constant_override("separation", 4)
	pv.mouse_filter = Control.MOUSE_FILTER_IGNORE
	plate.add_child(pv)
	tier_lbl = UIKit.label("", 34, UIKit.GOLD)
	tier_lbl.add_theme_font_override("font", UIKit.font("title"))
	pv.add_child(tier_lbl)
	var r1 := HBoxContainer.new()
	r1.add_theme_constant_override("separation", 4)
	pv.add_child(r1)
	var r2 := HBoxContainer.new()
	r2.add_theme_constant_override("separation", 4)
	pv.add_child(r2)
	for k in [["people", "home", r1], ["heroes", "crown", r1], ["season", "sun", r1], ["gold", "gold", r2], ["salvage", "salvage", r2], ["xp", "star", r2]]:
		var c := UIKit.chip(k[1], "", 15)
		(k[2] as HBoxContainer).add_child(c)
		hud_chips[k[0]] = c
	info = UIKit.label("", 1, UIKit.GOLD)
	info.visible = false
	pv.add_child(info)
	rate_lbl = UIKit.label("", 1, UIKit.INK)
	rate_lbl.visible = false
	pv.add_child(rate_lbl)
	toast_box = VBoxContainer.new()
	toast_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	head.add_child(toast_box)
	raid_btn = UIKit.button("RAID! Defend the village", func(): raid_start.emit(), 20, Vector2(320, 56))
	UIKit.style(raid_btn, "danger")
	head.add_child(raid_btn)
	panel_btn = UIKit.button("Hide menu", _toggle_panel, 17, Vector2(130, 48))
	UIKit.style(panel_btn, "normal")
	panel_btn.anchor_top = 1.0
	panel_btn.anchor_bottom = 1.0
	panel_btn.offset_left = 14
	panel_btn.offset_top = -62
	panel_btn.offset_right = 144
	panel_btn.offset_bottom = -14
	ui.add_child(panel_btn)
	_refresh_info()
	cam_fit()
	season = HomeRules.season(db, Time.get_unix_time_from_system())
	if not Engine.has_meta("headless_test"):
		atmos = Atmosphere.new()
		add_child(atmos)
		atmos.build(self)
		var opts: Array = db.act["home"]["seasons"][season]["weather"]
		var day_n := int(Time.get_unix_time_from_system() / 86400.0)
		atmos.set_weather(opts[day_n % opts.size()])
		atmos.set_region("none")


func _toggle_panel() -> void:
	camp.visible = not camp.visible
	panel_btn.text = "Hide menu" if camp.visible else "Menu"
	cam_fit()


func _refresh_info() -> void:
	var H: Dictionary = db.act["home"]
	var t := HomeRules.tier(db, b)
	info.text = "%s  %d people  %d heroes  (%s)" % [H["tiers"][t]["name"], V["residents"].size(), HomeRules.heroes(b).size(), season]
	if raid_btn:
		raid_btn.visible = not V["raid"].is_empty()
	var rt := HomeRules.rates(db, b)
	rate_lbl.text = "+%.0f gold/h  +%.1f salvage/h  +%.0f XP/h   Gold %d" % [float(rt["gold"]), float(rt["salvage"]), float(rt["xp"]), int(b["gold"])]
	tier_lbl.text = str(H["tiers"][t]["name"]).to_upper()
	UIKit.chip_set(hud_chips["people"], "%d people" % V["residents"].size())
	UIKit.chip_set(hud_chips["heroes"], "%d heroes" % HomeRules.heroes(b).size())
	UIKit.chip_set(hud_chips["season"], season.capitalize())
	UIKit.chip_set(hud_chips["gold"], "+%.0f/h" % float(rt["gold"]))
	UIKit.chip_set(hud_chips["salvage"], "+%.1f/h" % float(rt["salvage"]))
	UIKit.chip_set(hud_chips["xp"], "+%.0f XP/h" % float(rt["xp"]))


func toast(text: String, col: Color = UIKit.INK) -> void:
	var l := PanelContainer.new()
	l.add_theme_stylebox_override("panel", UIKit.sbt("chip_dark", 3, Vector4(12, 5, 12, 7)))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	var tl := UIKit.label(text, 15, col)
	tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tl.custom_minimum_size = Vector2(minf(460.0, get_viewport_rect().size.x - panel_w - 60.0), 0)
	l.add_child(tl)
	toast_box.add_child(l)
	while toast_box.get_child_count() > 5:
		var c := toast_box.get_child(0)
		toast_box.remove_child(c)
		c.queue_free()
	var tw := l.create_tween()
	tw.tween_interval(7.0)
	tw.tween_property(l, "modulate:a", 0.0, 1.0)
	tw.tween_callback(l.queue_free)


# ------------------------------------------------------------------ taps: residents, the memorial, visitors, placing decorations
func _ground_at(screen: Vector2) -> Vector2:
	var wp: Vector2 = get_viewport().get_canvas_transform().affine_inverse() * screen
	return Vector2(wp.x, wp.y / FLAT)


func _tap(screen: Vector2) -> void:
	var gp := _ground_at(screen)
	if placing != "":
		if HomeRules.buy_decor(db, b, placing, gp):
			Sound.sfx("stamp")
			toast("Placed. Tap again to place another, or press Done.", UIKit.GREEN)
			Game.save()
			_build()
			if camp:
				camp.refresh_header()
		else:
			toast("Not enough gold.", UIKit.RED)
			placing = ""
		return
	if edit_decor:
		for k in decor_pos.size():
			if (decor_pos[k] as Vector2).distance_to(gp) < 14.0:
				HomeRules.remove_decor(db, b, k)
				Game.save()
				_build()
				toast("Removed (half the gold back).", UIKit.DIM)
				return
	if gp.distance_to(memorial_at) < 22.0:
		_show_popup("The Memorial", "%d heroes lost on expeditions and %d villagers fallen in the militia. Their cards are in the Heroes tab." % [
			V["lost"].size(), int(V.get("fallen_residents", 0))])
		if camp:
			camp.visible = true
			camp._set_tab("heroes")
		return
	if not V["visitor"].is_empty() and gp.distance_to(visitor_at) < 16.0:
		var VK: Dictionary = db.act["home"]["visitors"]["kinds"][V["visitor"]["kind"]]
		_show_popup(VK["name"], VK["desc"] + ". See the Village tab.")
		return
	var best: Dictionary = {}
	var bd := 14.0
	for a in actors:
		var d := (a["pos"] as Vector2).distance_to(gp)
		if d < bd and (a["spr"] as Sprite2D).visible:
			bd = d
			best = a
	if best.is_empty():
		return
	for r in V["residents"]:
		if int(r["id"]) == int(best["rid"]):
			_show_popup(str(r["name"]), resident_story(db, r))
			return


static func resident_story(db: DataDB, r: Dictionary) -> String:
	var F: Dictionary = {"name": HomeRules.faction_name(db, r["f"])}
	var U: Dictionary = {"name": str(r.get("unit", HomeRules.unit_name(db, r["cls"])))}
	var job: Dictionary = db.act["home"]["jobs"].get(r["job"], {"name": "Resting"})
	var t := "%s%s of the %s (%s). Now: %s." % ["Hero, " if r.get("hero", false) else "", U["name"].trim_suffix("s"), F["name"], str(r["r"]).capitalize(), job["name"]]
	if r.get("hero", false):
		t += " %d star%s." % [int(r.get("stars", 1)), "" if int(r.get("stars", 1)) == 1 else "s"]
	if int(r.get("run", -1)) >= 0:
		t += " Came home from expedition %d." % (int(r["run"]) + 1)
	else:
		t += " One of the old village's people."
	if int(r.get("runs_out", 0)) > 0:
		t += " Marched as a champion %d time%s." % [int(r["runs_out"]), "" if int(r["runs_out"]) == 1 else "s"]
	return t


func _show_popup(title: String, text: String) -> void:
	if popup:
		popup.queue_free()
	popup = PanelContainer.new()
	var v := VBoxContainer.new()
	v.custom_minimum_size = Vector2(320, 0)
	popup.add_child(v)
	v.add_child(UIKit.label(title, 20, UIKit.GOLD))
	var l := UIKit.label(text, 15, UIKit.INK)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(l)
	v.add_child(UIKit.button("Close", func(): popup.queue_free(); popup = null, 15, Vector2(100, 40)))
	popup.position = Vector2(14, 120)
	ui.add_child(popup)


func begin_place(id: String) -> void:
	placing = id
	edit_decor = false
	if camp.visible:
		_toggle_panel()
	toast("Tap the ground to place the %s." % db.act["home"]["decor"][id]["name"].to_lower(), UIKit.GOLD)
	_done_btn(true)


func begin_edit() -> void:
	edit_decor = true
	placing = ""
	if camp.visible:
		_toggle_panel()
	toast("Tap a decoration to remove it.", UIKit.GOLD)
	_done_btn(true)


var _done: Button


func _done_btn(on: bool) -> void:
	if _done:
		_done.queue_free()
		_done = null
	if on:
		_done = UIKit.style(UIKit.button("Done", func(): placing = ""; edit_decor = false; _done_btn(false), 18, Vector2(120, 48)), "primary")
		_done.anchor_top = 1.0
		_done.anchor_bottom = 1.0
		_done.offset_left = 160
		_done.offset_top = -62
		_done.offset_right = 280
		_done.offset_bottom = -14
		ui.add_child(_done)


## The army's infrastructure, growing with every upgrade (data/economy.json, Supply): more cultivated land, a bigger
## granary, a busier muster ground, rows of tents, stables and horses, a workshop, waystations along the road and a
## larger departure caravan.
func _army_quarter() -> void:
	var E := Supply.acct(db, b)
	var o := outer_r
	var farms := 2 + 2 * Supply.level(E, "farms")
	for k in farms:
		_spr("res://assets/gen/home/farm.png", Vector2(-o - 70.0 - (k % 3) * 40.0, o * 0.15 + (k / 3) * 26.0))
	var gr := _spr("res://assets/gen/buildings/b_granary.png", Vector2(o + 60.0, o * 0.25))
	gr.scale = Vector2.ONE * (1.0 + 0.08 * Supply.level(E, "granary"))
	var mu := _spr("res://assets/gen/home/muster.png", Vector2(-o - 150.0, -o * 0.9))
	for k in Supply.level(E, "barracks") * 2:
		_banner(mu.position / Vector2(1.0, FLAT) + Vector2(-20.0 + k * 6.0, -18.0), HomeRules.faction_color(db, "monster"))
	var tents := 1 + 2 * Supply.level(E, "tentwright")
	for k in tents:
		_spr("res://assets/gen/buildings/tent_steppe.png", Vector2(o + 40.0 + (k % 4) * 22.0, -o * 0.45 - (k / 4) * 20.0))
	_spr("res://assets/gen/home/stables.png", Vector2(o + 110.0, o * 0.95))
	for k in mini(8, int(E["horses"]) / 10):
		_spr("res://assets/gen/home/horse.png", Vector2(o + 80.0 + (k % 4) * 18.0, o * 0.95 + 18.0 + (k / 4) * 12.0))
	if Supply.level(E, "workshop") > 0:
		var ws := _spr("res://assets/gen/home/workshop.png", Vector2(o + 150.0, o * 0.35))
		_light(ws, Color(1.0, 0.6, 0.3), 0.8, 0.7, Vector2(0, -10))
	var road_y := (o + 150.0) + 30.0
	for k in Supply.level(E, "roads") + 1:
		_spr("res://assets/gen/home/waystation.png", Vector2(26.0, road_y + k * 38.0))
	for k in 1 + Supply.level(E, "granary") / 2:
		_spr("res://assets/gen/home/wagon.png", Vector2(-34.0 - k * 34.0, road_y - 6.0))
