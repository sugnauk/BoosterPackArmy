shader_type spatial;
// A small ring on the ground under each soldier showing whose side they are on (scripts/deck/unit_render_3d.gd): the
// instance colour is the side's. Pixel-stepped so it sits with the pixel art; drawn over the ground, under the units.
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix, shadows_disabled;

uniform float steps = 14.0;

void fragment() {
	vec2 q = (floor(UV * steps) + 0.5) / steps - 0.5;
	float d = length(q) * 2.0;
	float ring = step(0.62, d) * step(d, 0.98);
	float fill = step(d, 0.62) * 0.22;
	float a = max(ring * 0.9, fill) * COLOR.a;
	if (a <= 0.01) {
		discard;
	}
	ALBEDO = COLOR.rgb * (ring > 0.5 ? 1.0 : 0.8);
	ALPHA = a;
}
