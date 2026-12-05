shader_type spatial;
// The battle's flying blood (scripts/action/fx_layer.gd): one MultiMesh of small camera-facing droplets (round, soft
// edged, drawn out into a streak along their flight on screen), every bit's
// flight worked out here from where and when it was thrown, so the CPU writes a bit once, when it is thrown, and only
// moves the clock (`now`) every frame. The instance transform is not a transform: its three rows carry the throw
//   row 0: start x, y (sim px), velocity x, y (sim px/s; air drag slows it, 1 - e^-2t)
//   row 1: height, upward speed (sim px, px/s; gravity 300 px/s^2), thrown at (the fx clock), lands after (s)
//   row 2: the ground's height there (world units), size (sim px), -, -
// and the colour is the blood's. Before it's thrown, and once it lands (a stain, painted by the CPU), it isn't drawn.
// Lit like the ground under it (normal straight up), so it darkens at dusk and night like the stains.
render_mode blend_mix, depth_draw_never, cull_disabled, skip_vertex_transform, specular_disabled, shadows_disabled;

uniform float now = 0.0;
uniform float sim_u = 11.5;  // sim px per world unit

varying vec4 vcol;

vec3 to_linear(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

void vertex() {
	// (the MultiMesh node sits at the origin: MODEL_MATRIX is the instance's rows, transposed)
	vec4 r0 = vec4(MODEL_MATRIX[0][0], MODEL_MATRIX[1][0], MODEL_MATRIX[2][0], MODEL_MATRIX[3][0]);
	vec4 r1 = vec4(MODEL_MATRIX[0][1], MODEL_MATRIX[1][1], MODEL_MATRIX[2][1], MODEL_MATRIX[3][1]);
	vec4 r2 = vec4(MODEL_MATRIX[0][2], MODEL_MATRIX[1][2], MODEL_MATRIX[2][2], MODEL_MATRIX[3][2]);
	float t = now - r1.z;
	float sz = (t < -0.001 || t >= r1.w) ? 0.0 : r2.y;
	t = clamp(t, 0.0, max(r1.w, 0.0));
	vec2 p = r0.xy + r0.zw * (1.0 - exp(-2.0 * t)) * 0.5;
	float z = max(0.0, r1.x + r1.y * t - 150.0 * t * t);
	vec3 w = vec3(p.x / sim_u, r2.x + z / sim_u, p.y / sim_u);
	vec3 v = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
	// a bit flying right at the lens (the camera low behind the General) would fill the view as a flat square: shrink
	// it away near the camera
	sz *= smoothstep(1.5, 4.0, -v.z);
	// where it is a moment on: the droplet is drawn out along its way across the screen (a streak while it flies fast)
	float t2 = min(t + 0.035, max(r1.w, 0.0));
	vec2 p2 = r0.xy + r0.zw * (1.0 - exp(-2.0 * t2)) * 0.5;
	float z2 = max(0.0, r1.x + r1.y * t2 - 150.0 * t2 * t2);
	vec3 v2 = (VIEW_MATRIX * vec4(p2.x / sim_u, r2.x + z2 / sim_u, p2.y / sim_u, 1.0)).xyz;
	vec2 dv = v2.xy - v.xy;
	float dl = length(dv);
	vec2 ax = dl > 1e-5 ? dv / dl : vec2(1.0, 0.0);
	float wsz = sz / sim_u;
	float st = 1.0 + min(dl / max(wsz, 1e-4) * 0.5, 2.2);
	v.xy += (ax * VERTEX.x * st + vec2(-ax.y, ax.x) * VERTEX.y) * wsz;
	VERTEX = v;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);  // lit like the ground it falls on
	vcol = COLOR;
}

void fragment() {
	// a dark, wet droplet: round with a soft antialiased edge (a teardrop once stretched), a shade deeper at its heart
	vec2 q = UV - 0.5;
	float r = length(q);
	float aa = max(fwidth(r) * 1.2, 0.04);
	float a = 1.0 - smoothstep(0.5 - aa, 0.5, r);
	if (a < 0.01) {
		discard;
	}
	vec3 c = vcol.rgb * vec3(0.66, 0.52, 0.55) * (1.0 - 0.25 * (1.0 - r * 2.0));
	ALBEDO = OUTPUT_IS_SRGB ? c : to_linear(c);
	ALPHA = a * vcol.a;
	ROUGHNESS = 0.45;
}
