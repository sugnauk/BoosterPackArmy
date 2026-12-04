shader_type spatial;
// The battle's flying blood (scripts/action/fx_layer.gd): one MultiMesh of small camera-facing squares, every bit's
// flight worked out here from where and when it was thrown, so the CPU writes a bit once, when it is thrown, and only
// moves the clock (`now`) every frame. The instance transform is not a transform: its three rows carry the throw
//   row 0: start x, y (sim px), velocity x, y (sim px/s; air drag slows it, 1 - e^-2t)
//   row 1: height, upward speed (sim px, px/s; gravity 300 px/s^2), thrown at (the fx clock), lands after (s)
//   row 2: the ground's height there (world units), size (sim px), -, -
// and the colour is the blood's. Before it's thrown, and once it lands (a stain, painted by the CPU), it isn't drawn.
// Lit like the ground under it (normal straight up), so it darkens at dusk and night like the stains.
render_mode cull_disabled, skip_vertex_transform, specular_disabled, shadows_disabled;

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
	v.xy += VERTEX.xy * (sz / sim_u);
	VERTEX = v;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);  // lit like the ground it falls on
	vcol = COLOR;
}

void fragment() {
	ALBEDO = OUTPUT_IS_SRGB ? vcol.rgb : to_linear(vcol.rgb);
	ROUGHNESS = 1.0;
}
