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

void fragment() {
	vec4 base = texture(TEXTURE, UV) * COLOR;
	float m = texture(mask, UV).r;
	if (tier_col.a > 0.0) {
		float l = dot(base.rgb, vec3(0.3, 0.59, 0.11));
		// a duotone in the tier colour: dark ink to the colour to a bright highlight of it
		vec3 duo = l < 0.5 ? mix(tier_col.rgb * 0.12, tier_col.rgb, l * 2.0) : mix(tier_col.rgb, mix(tier_col.rgb, vec3(1.0), 0.75), (l - 0.5) * 2.0);
		base.rgb = mix(base.rgb, duo, tier_col.a * mix(0.62, 0.95, m));
	}
	float t = fract(TIME * 0.16 + phase + tilt.x * 0.35);
	float u = UV.x * 1.2 - UV.y;
	float c = t * 2.6 - 1.0;
	float band = exp(-pow((u - c) / 0.16, 2.0));
	float hue = u * 2.0 + t;
	vec3 rainbow = 0.5 + 0.5 * cos(6.2832 * (hue + vec3(0.0, 0.33, 0.66)));
	rainbow = mix(rainbow, mix(tier_col.rgb, vec3(1.0), 0.35), tier_col.a * 0.8);
	vec3 n = texture(nrm, UV).rgb * 2.0 - 1.0;
	float a = t * 6.2832 + tilt.y * 1.5;
	float glint = pow(clamp(n.x * cos(a) + n.y * sin(a), 0.0, 1.0), 2.0);
	vec3 add = (band * (0.6 * rainbow + 0.4) * strength + glint * 0.25) * m;
	COLOR = vec4(base.rgb + add * base.a, base.a);
}
