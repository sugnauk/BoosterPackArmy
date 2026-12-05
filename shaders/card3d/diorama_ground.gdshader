shader_type spatial;
render_mode specular_disabled;
// The ground of a card's diorama (scripts/deck/card3d/card_diorama.gd): its recipe's two earth colours in soft patches,
// a fine grain near the troop.

uniform vec3 c1 : source_color = vec3(0.5, 0.45, 0.35);
uniform vec3 c2 : source_color = vec3(0.4, 0.35, 0.27);

varying vec3 wp;

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}
float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 w = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), w.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), w.x), w.y);
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float n = vnoise(wp.xz * 0.35) * 0.6 + vnoise(wp.xz * 1.3) * 0.3 + vnoise(wp.xz * 6.0) * 0.1;
	ALBEDO = mix(c2, c1, smoothstep(0.3, 0.7, n)) * (0.92 + 0.16 * vnoise(wp.xz * 14.0));
	ROUGHNESS = 1.0;
}
