shader_type spatial;
// The marker on the ground under each soldier (scripts/deck/unit_render_3d.gd): whose side he is on, and whether he is
// burning. Instance colour = the side's colour. INSTANCE_CUSTOM.x = 1 while he burns (the marker catches fire: flames
// lick round it and it glows orange), .y = the shape: 0 yours (a solid ring with a filled centre), 1 the enemy's (a ring
// broken into six notched teeth, so the sides read apart by shape as well as colour), 2 your general (a double gold ring).
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix, shadows_disabled;

varying float v_burn;
varying float v_shape;
varying float v_seed;

void vertex() {
	v_burn = INSTANCE_CUSTOM.x;
	v_shape = INSTANCE_CUSTOM.y;
	v_seed = fract(MODEL_MATRIX[3].x * 0.731 + MODEL_MATRIX[3].z * 0.419);
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec2 q = UV - 0.5;
	float d = length(q) * 2.0;
	float ang = atan(q.y, q.x);
	float aa = fwidth(d) * 1.2 + 0.01;
	float ring = smoothstep(0.6 - aa, 0.6 + aa, d) * (1.0 - smoothstep(0.86 - aa, 0.86 + aa, d));
	float fill = (1.0 - smoothstep(0.6 - aa, 0.6 + aa, d)) * 0.28;
	if (v_shape > 0.5 && v_shape < 1.5) {
		// the enemy's: six teeth with gaps, the fill fainter
		float teeth = smoothstep(0.15, 0.3, abs(fract(ang / TAU * 6.0) - 0.5) * 2.0);
		ring *= teeth;
		fill *= 0.45;
	} else if (v_shape > 1.5) {
		// the general: a second, inner gold ring
		ring = max(ring, smoothstep(0.42 - aa, 0.42 + aa, d) * (1.0 - smoothstep(0.54 - aa, 0.54 + aa, d)));
	}
	// a dark rim outside the ring so it reads on any ground (red on red earth, blue on water)
	float rim = smoothstep(0.86 - aa, 0.86 + aa, d) * (1.0 - smoothstep(1.0 - aa, 1.0, d));
	vec3 col = mix(COLOR.rgb, vec3(0.04, 0.03, 0.03), step(0.5, rim));
	float a = max(max(ring * 0.95, fill), rim * 0.75);
	if (v_burn > 0.5) {
		// on fire: the whole marker turns to bright fire (white-hot core to orange), flames lick out past the rim and it
		// pulses, so a burning man is obvious even on red earth
		float t = TIME * 2.4 + v_seed * 17.0;
		float n = noise(vec2(ang * 3.0 + v_seed * 9.0, t)) * 0.6 + noise(vec2(ang * 7.0, t * 1.7)) * 0.4;
		float reach = 0.78 + n * 0.22;
		float flame = smoothstep(0.35, 0.55, d) * (1.0 - smoothstep(reach - 0.08, reach, d));
		flame *= 0.6 + 0.4 * noise(vec2(ang * 11.0, t * 3.1));
		float pulse = 0.8 + 0.2 * sin(TIME * 9.0 + v_seed * 6.0);
		vec3 fire = mix(vec3(1.0, 0.35, 0.05), vec3(1.0, 0.95, 0.6), clamp(1.0 - (d - 0.35) * 2.2, 0.0, 1.0));
		col = mix(col, fire * 1.8 * pulse, max(flame, 0.85 * (1.0 - step(0.5, rim))));
		a = max(a, flame);
		a = max(a, (1.0 - smoothstep(0.55, 0.6, d)) * 0.7 * pulse);
	}
	a *= COLOR.a;
	if (a <= 0.01) {
		discard;
	}
	ALBEDO = col;
	ALPHA = clamp(a, 0.0, 1.0);
}
