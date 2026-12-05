shader_type spatial;
// The live title's low-poly smoke puffs and embers (scripts/ui/title_live.gd): faceted (each face shaded by its own
// normal, from the screen-space derivatives), coloured and faded per instance (COLOR), unlit; `emit` brightens embers
// so the glow picks them up.
render_mode unshaded, cull_back, depth_draw_never, blend_mix;

uniform float emit = 1.0;
uniform vec3 light_dir = vec3(0.3, 0.8, -0.5);  // view space: where the facets are lit from

void fragment() {
	vec3 n = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	float shade = 0.72 + 0.38 * clamp(dot(n, normalize(light_dir)), -1.0, 1.0);
	ALBEDO = COLOR.rgb * shade * emit;
	ALPHA = COLOR.a;
}
