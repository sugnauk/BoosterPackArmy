shader_type spatial;
render_mode unshaded, cull_back, depth_draw_opaque;
// One cut-out sheet of a Layered card (tools/gen_shadowbox.py; Card3D._shadowbox): a quad holding the sheet's image
// (the art inside its cut, a thick black edge round it), cut at its alpha. side > 0 draws one of the copies behind it
// that make its paper thickness (dark). holo: a rainbow sheen that runs across it with the tilt. tint: the frame rings
// and the label take the rarity's colour (rainbow: Glory's frame is all holo).

uniform sampler2D tex : source_color, filter_linear_mipmap;
uniform float side = 0.0;
uniform bool holo = false;
uniform float holo_k = 0.35;
uniform bool tinted = false;
uniform vec3 tint : source_color = vec3(1.0);
uniform bool rainbow = false;
uniform vec3 light_dir = vec3(-0.4, 0.6, 0.7);

vec3 rb(float h) { return 0.5 + 0.5 * cos(TAU * (h + vec3(0.0, 0.33, 0.67))); }
float lum(vec3 c) { return dot(c, vec3(0.3, 0.55, 0.15)); }

void fragment() {
	vec4 c = texture(tex, UV);
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	if (side > 0.0) {
		// the paper's cut edge: near-black, a touch lighter toward the face
		ALBEDO = vec3(0.05, 0.05, 0.06) + c.rgb * 0.12 * (1.0 - side);
	} else {
		vec3 L = normalize((VIEW_MATRIX * vec4(normalize(light_dir), 0.0)).xyz);
		vec3 V = VIEW;
		vec3 N = normalize(NORMAL);
		vec3 H = normalize(L + V);
		vec3 T = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(1.0, 0.0, 0.0, 0.0)).xyz);
		vec3 B = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
		vec3 col = c.rgb;
		if (tinted) {
			float l = lum(c.rgb);
			col = l > 0.3 ? tint * (0.45 + 0.75 * l) : c.rgb;
			if (rainbow && l > 0.3) {
				col = mix(col, rb(UV.x * 1.5 + UV.y + dot(V, T) * 1.2), 0.55);
			}
		}
		float ph = 0.5 + dot(H, T) * 1.1 - dot(H, B) * 0.8;
		float d = UV.x * 0.8 + UV.y * 0.6 - (ph * 2.4 - 0.4);
		float band = clamp(1.0 - abs(d) / 0.22, 0.0, 1.0);
		if (holo) {
			float hue = UV.x * 0.9 + UV.y * 0.7 + ph + dot(V, T) * 0.9;
			col += rb(hue) * (0.1 + 0.6 * band) * holo_k * (0.4 + 0.6 * lum(col));
		}
		col += vec3(1.0, 0.97, 0.9) * band * 0.08;
		ALBEDO = clamp(col, 0.0, 1.4);
	}
}
