shader_type spatial;
render_mode unshaded, cull_back, blend_mix, depth_draw_always;
// A raised piece of an honours card in 3D (scripts/deck/card3d/card3d.gd _raise): the name plate, the POWER badge, the
// rules glass, a stat medallion. A slab (Card3D.slab: COLOR.r its front, COLOR.g its edge and rims) standing in front of
// the card's face. Its front shows its part of the second bake (layer_tex: the plates and their lettering, the card at
// full size; rect picks the piece out of it). The lettering is embossed: its brightness is a height, lit by the scene's
// light, with a specular sweep that runs across the raised letters as the card turns. The edge is the tier's metal
// with a line of the rarity's colour round its middle.

uniform sampler2D layer_tex : source_color, filter_linear_mipmap;
uniform vec4 rect = vec4(0.0, 0.0, 1.0, 1.0);   // the piece in the card's uv (x, y, w, h)
uniform float emboss = 1.0;                      // 0: flat (the rules text stays crisp)
uniform bool glass = false;                      // the rules glass: see-through
uniform vec3 metal_lo : source_color = vec3(0.36, 0.19, 0.09);
uniform vec3 metal_mid : source_color = vec3(0.72, 0.44, 0.23);
uniform vec3 metal_hi : source_color = vec3(1.0, 0.8, 0.59);
uniform vec3 rar_col : source_color = vec3(0.6);
uniform bool molten = false;
uniform vec3 light_dir = vec3(-0.4, 0.6, 0.7);
// floating letters (the name, the POWER number): a quad, not a slab. side 0 is their front face in embossed metal,
// above 0 one of the layers behind it that make the letters' thickness (darker toward the back)
uniform bool letters = false;
uniform float side = 0.0;
uniform bool own_col = false;   // keep the texts' own colours (not the tier's metal)
uniform bool solid = false;     // a picture (the crest): all of it, not only the bright strokes
uniform vec4 hole = vec4(-1.0, -1.0, 0.0, 0.0);   // a part left out (the name's quad: the class line under it)

float lum(vec3 c) { return dot(c, vec3(0.3, 0.55, 0.15)); }

void fragment() {
	vec3 L = normalize((VIEW_MATRIX * vec4(normalize(light_dir), 0.0)).xyz);
	vec3 V = VIEW;
	vec3 N = normalize(NORMAL);
	vec3 H = normalize(L + V);
	vec3 T = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(1.0, 0.0, 0.0, 0.0)).xyz);
	vec3 B = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	float diff = clamp(dot(N, L), 0.0, 1.0);
	vec2 h2 = vec2(dot(H, T), dot(H, B));
	if (letters) {
		vec2 cuv = rect.xy + UV * rect.zw;
		vec4 l = texture(layer_tex, cuv);
		// the letters only (the bake's dark text shadow left out): their bright strokes
		vec3 c0 = l.rgb / max(l.a, 0.001);
		float a = solid ? l.a : l.a * (own_col ? smoothstep(0.14, 0.32, lum(c0)) : smoothstep(0.28, 0.5, lum(c0)));
		if (cuv.x > hole.x && cuv.y > hole.y && cuv.x < hole.x + hole.z && cuv.y < hole.y + hole.w) {
			a = 0.0;
		}
		if (a < 0.02) {
			discard;
		}
		// a soft height from the letters' shape (blurred): its slope is the bevel, rounding every stroke's edges
		vec2 px = 2.2 / vec2(textureSize(layer_tex, 0));
		float gx = textureLod(layer_tex, cuv + vec2(px.x, 0.0), 1.6).a - textureLod(layer_tex, cuv - vec2(px.x, 0.0), 1.6).a;
		float gy = textureLod(layer_tex, cuv + vec2(0.0, px.y), 1.6).a - textureLod(layer_tex, cuv - vec2(0.0, px.y), 1.6).a;
		if (side > 0.0) {
			// the extrusion's walls: the metal, lit by which way the wall faces (out of the stroke), deeper toward the back
			vec3 wn = normalize(-(T * gx - B * gy) + N * 0.15);
			float lit = clamp(dot(wn, L), 0.0, 1.0);
			vec3 m = mix(metal_lo * 0.7, metal_mid * 1.15, 0.2 + 0.8 * lit) * (0.55 + 0.45 * (1.0 - side));
			m += metal_hi * pow(clamp(dot(wn, H), 0.0, 1.0), 12.0) * 0.5 * (1.0 - side);
			if (own_col || solid) {
				m = c0 * (0.3 + 0.35 * lit) * (0.6 + 0.4 * (1.0 - side));
			}
			ALBEDO = m;
			ALPHA = a;
		} else if (own_col || solid) {
			// its own colours, lightly bevelled: a little brighter toward the light, a glint as the card turns
			vec3 n = normalize(N - T * gx * 2.0 + B * gy * 2.0);
			float ln = clamp(dot(n, L), 0.0, 1.0);
			vec3 col = c0 * (0.86 + 0.24 * ln) + vec3(1.0, 0.97, 0.9) * pow(clamp(dot(n, H), 0.0, 1.0), 30.0) * (solid ? 0.45 : 0.2);
			ALBEDO = clamp(col, 0.0, 1.3);
			ALPHA = a;
		} else {
			// the face: polished metal with a wide chamfer (bright toward the light, deep away from it) and a sweep
			vec3 n = normalize(N - T * gx * 3.4 + B * gy * 3.4);
			float ln = clamp(dot(n, L), 0.0, 1.0);
			float flat_ = 1.0 - clamp(length(vec2(gx, gy)) * 3.0, 0.0, 1.0);
			vec3 col = mix(metal_mid * 0.75, mix(metal_hi, vec3(1.0, 0.98, 0.94), 0.35), 0.35 + 0.65 * ln);
			col = mix(col, mix(metal_hi, vec3(1.0, 0.98, 0.94), 0.5) * (0.9 + 0.2 * ln), flat_ * 0.55);
			float ph = 0.5 + h2.x * 1.1 - h2.y * 0.8;
			float d = cuv.x * 0.8 + cuv.y * 0.6 - (ph * 2.4 - 0.4);
			float sweep = clamp(1.0 - abs(d) / 0.16, 0.0, 1.0);
			col += vec3(1.0, 0.96, 0.85) * (pow(clamp(dot(n, H), 0.0, 1.0), 30.0) * 0.9 + sweep * 0.55);
			ALBEDO = clamp(col, 0.0, 1.5);
			ALPHA = a;
		}
	} else if (COLOR.r > 0.5) {
		vec2 cuv = rect.xy + UV * rect.zw;
		vec4 l = texture(layer_tex, cuv);
		vec3 col = l.rgb / max(l.a, 0.001);   // (the bake is premultiplied)
		float a = l.a;
		if (emboss > 0.0) {
			// the letters' brightness as a height: its slope tilts the normal (raised, rounded strokes)
			vec2 px = 1.2 / vec2(textureSize(layer_tex, 0));
			float hx = lum(textureLod(layer_tex, cuv + vec2(px.x, 0.0), 0.6).rgb) - lum(textureLod(layer_tex, cuv - vec2(px.x, 0.0), 0.6).rgb);
			float hy = lum(textureLod(layer_tex, cuv + vec2(0.0, px.y), 0.6).rgb) - lum(textureLod(layer_tex, cuv - vec2(0.0, px.y), 0.6).rgb);
			vec3 n = normalize(N - T * hx * 2.2 * emboss + B * hy * 2.2 * emboss);
			float ln = clamp(dot(n, L), 0.0, 1.0);
			float letter = smoothstep(0.35, 0.7, lum(l.rgb));
			col *= 0.82 + 0.38 * ln;
			// the sweep: where the light's reflection crosses the card, the raised letters flash
			float ph = 0.5 + h2.x * 1.1 - h2.y * 0.8;
			float d = cuv.x * 0.8 + cuv.y * 0.6 - (ph * 2.4 - 0.4);
			float sweep = clamp(1.0 - abs(d) / 0.16, 0.0, 1.0);
			col += vec3(1.0, 0.96, 0.85) * (pow(clamp(dot(n, H), 0.0, 1.0), 24.0) * 0.55 + sweep * 0.45) * letter;
			// and the plate's own gloss
			col += vec3(1.0, 0.97, 0.9) * pow(clamp(dot(N, H), 0.0, 1.0), 60.0) * 0.25;
		} else {
			col += vec3(1.0, 0.97, 0.92) * pow(clamp(dot(N, H), 0.0, 1.0), 70.0) * 0.3 * (1.0 - smoothstep(0.4, 0.8, lum(l.rgb)));
		}
		ALBEDO = clamp(col, 0.0, 1.4);
		ALPHA = a;
	} else if (COLOR.g > 0.5) {
		// the edge: the tier's metal, lit by its own normal, a line of the rarity round its middle
		float t_ = UV.y;
		float s_ = UV.x;
		float g = clamp(0.2 + 0.7 * diff + 0.35 * pow(clamp(dot(N, H), 0.0, 1.0), 10.0), 0.0, 1.0);
		vec3 m = g < 0.5 ? mix(metal_lo, metal_mid, g * 2.0) : mix(metal_mid, metal_hi, (g - 0.5) * 2.0);
		m += vec3(1.0, 0.96, 0.85) * pow(clamp(dot(N, H), 0.0, 1.0), 50.0) * 0.8;
		float line = smoothstep(0.32, 0.4, t_) * smoothstep(0.68, 0.6, t_) * (1.0 - COLOR.b);
		m = mix(m, rar_col * (0.55 + 0.7 * diff), line * (glass ? 0.4 : 0.85));
		if (molten) {
			float run = fract(s_ * 3.0 - TIME * 0.35);
			m += vec3(1.0, 0.6, 0.2) * pow(1.0 - abs(run - 0.5) * 2.0, 8.0) * 0.8;
		}
		ALBEDO = m;
		ALPHA = glass ? 0.75 : 1.0;
	} else {
		discard;
	}
}
