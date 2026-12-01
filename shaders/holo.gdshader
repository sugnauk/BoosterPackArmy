shader_type canvas_item;
render_mode blend_add;
// Holographic foil sheen for leader cards. Additive rainbow band that sweeps across.
uniform float strength : hint_range(0.0, 1.0) = 0.32;

void fragment() {
	float t = TIME * 0.5;
	float band = smoothstep(0.0, 1.0, sin((UV.x * 1.3 + UV.y) * 7.0 - t * 5.0) * 0.5 + 0.5);
	vec3 rainbow = 0.5 + 0.5 * cos(6.28318 * (vec3(0.0, 0.33, 0.67) + UV.x * 0.8 + UV.y * 0.6 + t * 0.4));
	COLOR = vec4(rainbow * (0.35 + 0.65 * band), strength * (0.35 + 0.65 * band));
}
