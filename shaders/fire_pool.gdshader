shader_type spatial;
// The warm light a fire throws on the ground round it (scripts/deck/deck_field.gd: _fire_pools): an additive disc,
// banded into a few steps for the pixel look, flickering with the flames. Unlit, so it costs no light on any tier.
// INSTANCE_CUSTOM.a = the fire's phase.
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform float strength = 1.0;
uniform vec4 col : source_color = vec4(1.0, 0.52, 0.2, 1.0);

varying float phase;

void vertex() {
	phase = INSTANCE_CUSTOM.a * 6.2832;
}

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	float f = clamp(1.0 - r, 0.0, 1.0);
	f = f * f;
	f = floor(f * 4.0 + 0.5) / 4.0;
	float fl = 0.82 + 0.12 * sin(TIME * 11.0 + phase) + 0.06 * sin(TIME * 23.0 + phase * 1.7);
	ALBEDO = col.rgb * f * fl * strength * 0.55;
}
