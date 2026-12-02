shader_type spatial;
// The fog of war in 3D: drifting layers of mist hanging over the enemy's half of the field until you pay a scout.
// Several horizontal sheets at different heights (and a curtain at the edge) read as a bank with volume.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform vec4 fog_col : source_color = vec4(0.78, 0.8, 0.86, 1.0);
uniform float layer = 0.0;
uniform float density = 0.75;
uniform float edge = 0.12;  // fade over this share of the sheet at its open (south) edge
uniform float curtain = 0.0;  // 1 = the upright curtain at the edge: fades upward instead

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 w = wpos.xz * vec2(0.045, 0.07) + vec2(TIME * (0.012 + layer * 0.004), layer * 0.37);
	if (curtain > 0.5) {
		w = vec2(wpos.x * 0.045 + TIME * 0.01, wpos.y * 0.09 + layer);
	}
	float n = texture(noise_tex, w).r * 0.65 + texture(noise_tex, w * 2.3 - vec2(TIME * 0.02, 0.0)).r * 0.35;
	float a = smoothstep(0.25, 0.85, n) * density;
	if (curtain > 0.5) {
		a *= smoothstep(1.0, 0.0, UV.y) * 0.9 + 0.1;
		a *= 1.0 - UV.y;
	} else {
		a *= smoothstep(1.0, 1.0 - edge, UV.y);
	}
	ALBEDO = fog_col.rgb;
	ALPHA = clamp(a, 0.0, 1.0);
}
