shader_type spatial;
// The shots' smoke, embers, sparks, dust and splashes (scripts/action/fx_layer.gd "motes"): one MultiMesh of small
// camera-facing quads, each mote's whole life worked out here from its throw, so the CPU writes a mote once and only
// moves the clock (`now`) every frame. Drawn only: nothing in the battle reads them. The instance's rows carry
//   row 0: start x, y (sim px), velocity x, y (sim px/s, slowed by drag: v e^-drag t)
//   row 1: height, upward speed (sim px, px/s), thrown at (the fx clock), life (s)
//   row 2: the ground's height there (world units), size at the start (sim px), gravity (px/s^2; < 0 rises), drag
// its colour, and custom: size at the end, streak (stretched along its own motion: sparks, shrapnel), glow (1 bright,
// 0 shaded by `amb`), fade-in (s). It fades out over its life, rests on the ground when it falls there.
render_mode unshaded, cull_disabled, skip_vertex_transform, depth_draw_never, blend_mix, shadows_disabled;

uniform float now = 0.0;
uniform float sim_u = 11.5;  // sim px per world unit
uniform vec3 amb = vec3(1.0);  // the light on the field (dusk and night dim the smoke and dust, not the embers)

varying vec4 vcol;
varying float vstreak;

vec3 at_t(vec4 r0, vec4 r1, vec4 r2, float t) {
	float dr = max(r2.w, 0.001);
	float e = (1.0 - exp(-dr * t)) / dr;
	vec2 p = r0.xy + r0.zw * e;
	float z = max(0.0, r1.x + r1.y * e - 0.5 * r2.z * t * t);
	return vec3(p.x / sim_u, r2.x + z / sim_u, p.y / sim_u);
}

vec3 to_linear(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

void vertex() {
	vec4 r0 = vec4(MODEL_MATRIX[0][0], MODEL_MATRIX[1][0], MODEL_MATRIX[2][0], MODEL_MATRIX[3][0]);
	vec4 r1 = vec4(MODEL_MATRIX[0][1], MODEL_MATRIX[1][1], MODEL_MATRIX[2][1], MODEL_MATRIX[3][1]);
	vec4 r2 = vec4(MODEL_MATRIX[0][2], MODEL_MATRIX[1][2], MODEL_MATRIX[2][2], MODEL_MATRIX[3][2]);
	float t = now - r1.z;
	float u = clamp(t / max(r1.w, 0.001), 0.0, 1.0);
	float live = (t < -0.001 || t >= r1.w) ? 0.0 : 1.0;
	float sz = mix(r2.y, INSTANCE_CUSTOM.x, u) * live;
	vec3 v = (VIEW_MATRIX * vec4(at_t(r0, r1, r2, t), 1.0)).xyz;
	sz *= smoothstep(1.0, 3.0, -v.z);
	vec2 q = VERTEX.xy * sz;
	if (INSTANCE_CUSTOM.y > 0.0) {
		// a streak: stretched back along where it was a moment ago
		vec3 b = (VIEW_MATRIX * vec4(at_t(r0, r1, r2, max(0.0, t - 0.035)), 1.0)).xyz;
		vec2 d = v.xy - b.xy;
		float L = length(d);
		if (L > 0.0001) {
			vec2 ax = d / L;
			vec2 ay = vec2(-ax.y, ax.x);
			q = ax * (VERTEX.x * (sz + L * sim_u * INSTANCE_CUSTOM.y)) + ay * (VERTEX.y * sz * 0.45);
			v.xy -= d * 0.5 * INSTANCE_CUSTOM.y;
		}
	}
	v.xy += q / sim_u;
	VERTEX = v;
	float a = COLOR.a * (1.0 - u * u);
	if (INSTANCE_CUSTOM.w > 0.0) {
		a *= clamp(t / INSTANCE_CUSTOM.w, 0.0, 1.0);
	}
	vec3 c = COLOR.rgb * mix(amb, vec3(1.0), INSTANCE_CUSTOM.z);
	vcol = vec4(c, a);
	vstreak = INSTANCE_CUSTOM.y;
}

void fragment() {
	// round and soft (smoke, dust, embers); a streak stays a hard sliver
	float r = length(UV - vec2(0.5)) * 2.0;
	float m = vstreak > 0.0 ? 1.0 : clamp((1.0 - r) * 2.5, 0.0, 1.0);
	ALBEDO = OUTPUT_IS_SRGB ? vcol.rgb : to_linear(vcol.rgb);
	ALPHA = vcol.a * m;
}
