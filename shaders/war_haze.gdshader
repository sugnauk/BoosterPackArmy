shader_type spatial;
// Dust and smoke drifting across the battlefield at knee to head height (DeckField._war_ground): two big quads over the
// field, soft banks of value noise scrolling with the wind, faded at the quad's rim and near the camera so they never
// block the view. Unshaded and alpha-blended; one draw per layer.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform vec3 haze_col : source_color = vec3(0.7, 0.66, 0.6);
uniform float amount = 0.25;
uniform vec2 wind = vec2(0.6, 0.15);   // world units / s
uniform float scale = 0.06;            // bank size
uniform float seed = 0.0;

varying vec3 wpos;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = (wpos.xz - wind * TIME) * scale + seed;
	float n = vnoise(p) * 0.6 + vnoise(p * 2.3 + 5.0) * 0.4;
	float bank = smoothstep(0.45, 0.85, n);
	vec2 e = abs(UV - 0.5) * 2.0;
	float rim = 1.0 - smoothstep(0.6, 1.0, max(e.x, e.y));
	float near = smoothstep(4.0, 14.0, length(wpos - CAMERA_POSITION_WORLD));
	ALBEDO = haze_col;
	ALPHA = clamp(bank * amount * rim * near, 0.0, 0.6);
}
