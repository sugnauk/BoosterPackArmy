shader_type canvas_item;
// A booster pack's foil (tools/gen_packs.py): the wrapper art with a rainbow band sweeping across it and glints off the
// crinkle, shown only where the pack's foil mask says the foil is (border, seals, coin, title; the sky on the Legend and
// Mythic). `tilt` (-1..1) moves the band and the glints with the pack; on its own the band drifts with time.
uniform sampler2D mask : filter_linear_mipmap;
uniform sampler2D nrm : filter_linear_mipmap;
uniform float strength : hint_range(0.0, 1.5) = 0.55;
uniform vec2 tilt = vec2(0.0);
uniform float phase = 0.0;
// the pack ladder's tier colour (scripts/deck/pack_tier.gd): the whole wrapper is recoloured in it, the foil fully and
// the scene under it strongly, so a pack's tier reads at thumbnail size. a = 0: the art as drawn.
uniform vec4 tier_col : source_color = vec4(1.0, 1.0, 1.0, 0.0);
// a wrapper finish (tools/pack_art/finishes.py; PackArt.finish_of picks it), off unless fin_on. fin: its paint, laid
// over the recoloured wrapper in its own colours. fin_fx: r cut (the wrapper gone), g its foil, b what it animates,
// a how much of fin_stain the wrapper under it takes. fin_sweep: the band's tint on the finish (a = 0: the tier's).
// fin_anim: 0 still, 1 glitter (star glints, each timed by its cell of fin_cells), 2 charge (a pulse runs out along b).
uniform bool fin_on = false;
uniform sampler2D fin : filter_linear_mipmap;
uniform sampler2D fin_fx : filter_linear_mipmap;
uniform vec3 fin_stain : source_color = vec3(0.0);
uniform vec4 fin_sweep : source_color = vec4(1.0, 1.0, 1.0, 0.0);
uniform int fin_anim = 0;
uniform vec2 fin_cells = vec2(15.0, 24.0);

void fragment() {
	vec4 base = texture(TEXTURE, UV) * COLOR;
	float m = texture(mask, UV).r;
	vec4 fx = vec4(0.0);
	if (fin_on) {
		fx = texture(fin_fx, UV);
		base.a *= 1.0 - fx.r;
	}
	if (tier_col.a > 0.0) {
		float l = dot(base.rgb, vec3(0.3, 0.59, 0.11));
		// a duotone in the tier colour: dark ink to the colour to a bright highlight of it
		vec3 duo = l < 0.5 ? mix(tier_col.rgb * 0.12, tier_col.rgb, l * 2.0) : mix(tier_col.rgb, mix(tier_col.rgb, vec3(1.0), 0.75), (l - 0.5) * 2.0);
		base.rgb = mix(base.rgb, duo, tier_col.a * mix(0.62, 0.95, m));
	}
	float fa = 0.0;
	if (fin_on) {
		vec4 f = texture(fin, UV);
		fa = f.a;
		base.rgb *= mix(vec3(1.0), fin_stain, fx.a);
		base.rgb = mix(base.rgb, f.rgb, fa);
		m = max(m * (1.0 - fa), fx.g);
	}
	float t = fract(TIME * 0.16 + phase + tilt.x * 0.35);
	float u = UV.x * 1.2 - UV.y;
	float c = t * 2.6 - 1.0;
	float band = exp(-pow((u - c) / 0.16, 2.0));
	float hue = u * 2.0 + t;
	vec3 rainbow = 0.5 + 0.5 * cos(6.2832 * (hue + vec3(0.0, 0.33, 0.66)));
	rainbow = mix(rainbow, mix(tier_col.rgb, vec3(1.0), 0.35), tier_col.a * 0.8);
	rainbow = mix(rainbow, fin_sweep.rgb, fin_sweep.a * fa);
	vec3 n = texture(nrm, UV).rgb * 2.0 - 1.0;
	float a = t * 6.2832 + tilt.y * 1.5;
	float glint = pow(clamp(n.x * cos(a) + n.y * sin(a), 0.0, 1.0), 2.0);
	vec3 add = (band * (0.6 * rainbow + 0.4) * strength + glint * 0.25) * m;
	if (fin_on && fin_anim == 1) {
		vec2 cell = floor(UV * fin_cells);
		float h = fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.5453);
		float tw = pow(max(sin(6.2832 * (h * 7.0 + TIME * 0.9 + tilt.x * 0.8)), 0.0), 10.0);
		add += fx.b * tw * vec3(1.3, 1.27, 1.2);
	} else if (fin_on && fin_anim == 2) {
		float run = fract(TIME * 0.55 + tilt.x * 0.3) * 1.25 - 0.1;
		float pulse = exp(-pow((fx.b - run) / 0.05, 2.0)) * step(0.01, fx.b) * 2.0;
		float flick = 0.25 + 0.25 * sin(TIME * 23.0) * sin(TIME * 7.0);
		add += pulse * vec3(0.7, 0.95, 1.0) + fx.g * flick * vec3(0.2, 0.5, 1.0);
	}
	COLOR = vec4(base.rgb + add * base.a, base.a);
}
