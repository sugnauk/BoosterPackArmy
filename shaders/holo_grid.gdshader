shader_type spatial;
// The planning grid as a hologram (scripts/deck/holo_grid.gd): glowing ribbons laid on the ground, drawn with the depth
// test off so the battalions' slots, rows and outlines, their routes and waypoints show through the soldiers and the
// enemy standing on and in front of them. A bright core and a soft halo across each ribbon (UV.y), faint scanlines
// drifting over the field, a slow bright sweep and a little flicker. Cheap (no textures): fine on Low.
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform float scan_k = 1.0;  // 0 turns the scanlines and flicker off (tests' still shots)

varying vec3 wp;

vec3 to_linear(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float x = abs(UV.y * 2.0 - 1.0);  // 0 on the line, 1 at the halo's edge
	float core = 1.0 - smoothstep(0.18, 0.4, x);
	float halo = (1.0 - x) * (1.0 - x);
	float scan = 1.0 - scan_k * 0.28 * (0.5 + 0.5 * sin(wp.z * 22.0 + wp.x * 3.0 - TIME * 5.0));
	float sweep = 1.0 + scan_k * 0.5 * smoothstep(0.92, 1.0, 1.0 - abs(fract(wp.z * 0.06 - TIME * 0.12) * 2.0 - 1.0));
	float flick = 1.0 - scan_k * 0.07 * (0.5 + 0.5 * sin(TIME * 41.0) * sin(TIME * 13.7));
	vec3 c = COLOR.rgb;
	c = mix(c * 0.9, mix(c, vec3(1.0), 0.55), core) * sweep;
	ALBEDO = OUTPUT_IS_SRGB ? c : to_linear(c);
	ALPHA = clamp(COLOR.a * (core * 0.95 + halo * 0.35) * scan * flick, 0.0, 1.0);
}
