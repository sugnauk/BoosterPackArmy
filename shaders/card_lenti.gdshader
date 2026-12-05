shader_type canvas_item;
// The flat card's lenticular print (DeckCardView.set_lenticular): the art slides in two or three depth layers with the
// tilt (a depth map from tools/gen_battle_art.py --depth, white = far; without one, a simple split: the lower part near,
// the top far), and on cards with honours fine vertical ridges flip the picture between two frames, a warm and a cool
// view from either side, with a glint running along the ridges. One texture read for the depth, two for the art.

uniform sampler2D depth : filter_linear, hint_default_white;
uniform bool has_depth = false;
uniform vec2 tilt = vec2(0.0);       // the view, -0.5..0.5 each way
uniform float par = 0.022;           // the art's slide (UV) at full tilt, near vs far
uniform float lenti = 0.0;           // the ridges: 0 off (Standard), 1 full (honours)
uniform float bands = 46.0;          // ridges across the card

float near_of(vec2 uv) {
	if (has_depth) {
		float d = texture(depth, uv).r;
		// three layers: far (sky), middle, near (the figure)
		return 1.0 - (smoothstep(0.2, 0.45, d) * 0.5 + smoothstep(0.6, 0.85, d) * 0.5);
	}
	return smoothstep(0.35, 0.8, uv.y);
}

vec4 view(sampler2D tex, vec2 uv, vec2 t) {
	vec2 o = -t * par * (near_of(uv) - 0.35);
	return texture(tex, clamp(uv + o, vec2(0.002), vec2(0.998)));
}

void fragment() {
	vec2 uv = UV;
	vec4 a = view(TEXTURE, uv, tilt);
	if (lenti > 0.001) {
		float ph = fract(uv.x * bands);
		// the frame each ridge shows: one side's view or the other's; near the flip angle the ridges split
		float m = clamp((tilt.x + tilt.y * 0.3 - 0.1) * 6.0 + 0.5 + (ph - 0.5) * 0.9, 0.0, 1.0);
		vec4 b = view(TEXTURE, uv, tilt + vec2(0.3, 0.0));
		vec3 warm = a.rgb * vec3(1.08, 0.98, 0.86);
		vec3 cool = b.rgb * vec3(0.84, 0.97, 1.16);
		vec3 col = mix(warm, cool, m);
		// the ridge glint: a thin bright line on each lens, sliding across as the view turns
		float g = 1.0 - abs(fract(ph - tilt.x * 2.2 - tilt.y) * 2.0 - 1.0);
		float glint = pow(g, 14.0) * (0.12 + 0.28 * abs(sin((tilt.x * 3.0 + tilt.y * 2.0 + uv.y * 1.5) * 3.14159)));
		// the lens edges darken a touch, so the ridges read even when still
		float edge = smoothstep(0.0, 0.08, ph) * smoothstep(1.0, 0.92, ph);
		col = col * mix(1.0, 0.9 + 0.1 * edge, lenti) + glint * lenti;
		a.rgb = mix(a.rgb, col, lenti);
	}
	COLOR = a * COLOR;
}
