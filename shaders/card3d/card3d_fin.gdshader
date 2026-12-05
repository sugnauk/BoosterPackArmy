shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never;
// A standing sliver of a Layered card (Card3D._shadowbox): a thin strip of light rising straight out of the art, seen
// edge-on from the front and as a streak when the card tilts. UV.x runs from the card's face (0) to its tip (1).

uniform vec3 col : source_color = vec3(1.0, 0.85, 0.55);

void fragment() {
	float up = 1.0 - UV.x;
	float across = 1.0 - abs(UV.y - 0.5) * 2.0;
	float hue = UV.y * 2.0 + TIME * 0.1;
	vec3 c = mix(col, 0.5 + 0.5 * cos(6.2832 * (hue + vec3(0.0, 0.33, 0.67))), 0.35);
	ALBEDO = c * up * (0.35 + 0.65 * smoothstep(0.0, 0.3, across)) * 0.55;
}
