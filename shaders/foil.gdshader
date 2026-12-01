shader_type canvas_item;
render_mode blend_add;
// Foil finish: a cool silver sheen that sweeps across the card (holo is the rainbow version).
uniform float strength : hint_range(0.0, 1.0) = 0.28;

void fragment() {
	float t = TIME * 0.45;
	float band = pow(smoothstep(0.0, 1.0, sin((UV.x * 1.6 - UV.y) * 5.0 - t * 4.0) * 0.5 + 0.5), 3.0);
	vec3 silver = vec3(0.85, 0.9, 1.0);
	COLOR = vec4(silver * band, strength * (0.15 + 0.85 * band));
}
