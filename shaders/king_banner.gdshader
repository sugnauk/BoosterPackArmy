shader_type spatial;
// The King's banner (scripts/deck/king_banner3d.gd): low-poly flat facets in vertex colours, no texture. The cloth
// (vertex colour alpha < 0.5) hangs from the crossbar at y = top and stirs in the wind, more toward its foot and its
// free edge; the pole, crossbar and finial (alpha 1) stay rigid. Faces are lit flat (one normal per facet).
render_mode cull_disabled, specular_disabled;

uniform float top = 1.0;      // the crossbar's height (the cloth hangs from it)
uniform float span = 0.5;     // the cloth's width
uniform float wind = 1.0;
uniform float phase = 0.0;

vec3 to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
}

void vertex() {
	if (COLOR.a < 0.5) {
		float t = TIME * 2.6 + phase;
		float hang = clamp((top - VERTEX.y) / max(0.01, span * 1.6), 0.0, 1.0);  // 0 at the crossbar, 1 at the foot
		float free_k = 0.35 + 0.65 * clamp(VERTEX.x / max(0.01, span), 0.0, 1.0);
		float a = wind * span * (0.1 * hang + 0.03);
		VERTEX.z += a * free_k * (sin(t - VERTEX.x * 5.0 / span - VERTEX.y * 2.0) + 0.35 * sin(t * 1.7 + VERTEX.y * 4.0));
		VERTEX.x += a * 0.25 * hang * sin(t * 0.8 + VERTEX.y * 3.0);
	}
}

void fragment() {
	ALBEDO = to_linear(COLOR.rgb);
	vec3 n = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));  // flat: one normal per facet
	NORMAL = dot(n, VERTEX) > 0.0 ? -n : n;  // (toward the camera, whichever way the screen's axes run)
	ROUGHNESS = COLOR.a < 0.5 ? 0.95 : 0.55;
	METALLIC = COLOR.a > 0.9 && COLOR.a < 0.99 ? 0.6 : 0.0;
}
