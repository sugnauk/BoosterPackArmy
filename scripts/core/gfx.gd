class_name Gfx
## The graphics preset, in one place: Low, Medium or High (Settings > Graphics; Auto is Low on a phone, High elsewhere).
## Every renderer and effect reads it here (the battlefield's render scale, shadows, glow and lights, the units' level
## of detail, the effects' caps, weather and ability particles) instead of checking for a phone itself. Only what is
## drawn changes: the battle itself (unit counts, the sim) plays the same on every preset.
##   Engine meta "gfx_level" (0-2) overrides it (the benchmark's PB_GFX); "phone_limits" makes a desktop act as a phone
##   (the benchmark at a phone-shaped window).

const LOW := 0
const MEDIUM := 1
const HIGH := 2
const NAMES := ["low", "medium", "high"]

## Per preset: the 3D view's starting render scale and the lowest the performance guard may take it; sun shadows,
## glow and dynamic lights; the units' LOD bias; the effects' caps (x the desktop numbers); weather and ability
## particles; the shoulder view's see-through troops; the share of scenery props drawn past the battlefield.
const K := {
	LOW: {"render": 0.67, "render_floor": 0.67, "shadows": false, "glow": false, "lights": false, "lod": 3.0, "fx": 0.25,
		"weather": 0.3, "ability": 0.45, "occ": false, "props": 0.5, "ground": 0},
	MEDIUM: {"render": 0.85, "render_floor": 0.75, "shadows": false, "glow": true, "lights": true, "lod": 1.5, "fx": 0.5,
		"weather": 0.6, "ability": 0.7, "occ": true, "props": 1.0, "ground": 1},
	HIGH: {"render": 1.0, "render_floor": 0.85, "shadows": true, "glow": true, "lights": true, "lod": 1.0, "fx": 1.0,
		"weather": 1.0, "ability": 1.0, "occ": true, "props": 1.0, "ground": 2},
}


## A phone (or a tablet's browser): the one check for it.
static func phone() -> bool:
	return OS.has_feature("mobile") or OS.has_feature("web_android") or OS.has_feature("web_ios") \
		or Engine.has_meta("phone_limits")


## The preset in force: the setting ("auto", "low", "medium", "high"; the old Low effects switch means low), ?lowfx
## in a web page's address, or the benchmark's override.
static func level() -> int:
	if Engine.has_meta("gfx_level"):
		return clampi(int(Engine.get_meta("gfx_level")), LOW, HIGH)
	var g = (Engine.get_main_loop() as SceneTree).root.get_node_or_null("Game") if Engine.get_main_loop() is SceneTree else null
	var S: Dictionary = g.p.get("settings", {}) if g else {}
	var want := str(S.get("graphics", "auto"))
	if want == "auto" and bool(S.get("low_fx", false)):
		want = "low"
	if OS.has_feature("web"):
		var q: Variant = JavaScriptBridge.eval("location.search", true)
		if q != null and str(q).contains("lowfx"):
			want = "low"
	if want in NAMES:
		return NAMES.find(want)
	return LOW if phone() else HIGH


static func k(key: String) -> Variant:
	return K[level()][key]


## The effects' caps on this preset: n (the desktop number) scaled, at least `lo`.
static func cap(n: int, lo: int = 1) -> int:
	return maxi(lo, int(round(n * float(k("fx")))))
