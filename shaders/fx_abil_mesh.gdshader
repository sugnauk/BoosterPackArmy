shader_type spatial;
// The ability effects' real 3D pieces (scripts/deck/ability_fx.gd): arrows, spears, shells, rockets, boulders, debris
// chunks, shock rings, beams, cloud blobs. One MultiMesh per mesh; like the sprites (fx_abil.gdshaderinc, same instance
// layout) every piece's whole flight is written once and played back here from `now`. Lit by the sun and casting
// shadows (the emissive rings and beams don't), faded with an ordered dither so nothing needs sorting.
// modes: 0 along its velocity (projectiles; stuck arrows keep their last heading), 1 tumbling (spin rad/s about a
// seeded axis), 2 flat ring growing on the ground (size = diameter), 3 tube from p0 to p0 + basis.x (radius from
// length x size), 4 upright tube of height `length`, 5 a cloud blob (grows, turns slowly)
render_mode cull_disabled, skip_vertex_transform, depth_draw_opaque;

uniform float now = 0.0;
uniform float emissive = 0.0;  // 1: glows (rings, beams) and ignores the light
const float FPS = 24.0;

varying vec4 v_col;

vec3 rot(vec3 v, vec3 ax, float a) {
	return v * cos(a) + cross(ax, v) * sin(a) + ax * dot(ax, v) * (1.0 - cos(a));
}

float bayer4(vec2 p) {
	int x = int(mod(p.x, 4.0));
	int y = int(mod(p.y, 4.0));
	float m[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
	return (m[x + y * 4] + 0.5) / 16.0;
}

void vertex() {
	vec3 p0 = MODEL_MATRIX[3].xyz;
	vec3 v0 = MODEL_MATRIX[0].xyz;
	vec3 c1 = MODEL_MATRIX[1].xyz;
	vec3 c2 = MODEL_MATRIX[2].xyz;
	float life = INSTANCE_CUSTOM.y;
	float age = now - c1.x;
	float k = age / max(life, 0.0001);
	float mode = floor(INSTANCE_CUSTOM.w + 0.001);
	float seed = INSTANCE_CUSTOM.w - mode;
	float beh = floor(INSTANCE_CUSTOM.z / 64.0 + 0.001);
	if (k < 0.0 || k >= 1.0 || life <= 0.0) {
		POSITION = vec4(0.0, 0.0, 2.0, 1.0);
		v_col = vec4(0.0);
	} else {
		float g = INSTANCE_CUSTOM.x;
		float drag = c1.y;
		vec3 p;
		vec3 vel;
		if (mode > 2.5 && mode < 3.5) {
			p = p0;
			vel = v0;
		} else if (drag > 0.0) {
			float e = exp(-drag * age);
			p = p0 + v0 * (1.0 - e) / drag;
			vel = v0 * e;
		} else {
			p = p0 + v0 * age;
			vel = v0;
		}
		if (mode < 2.5 || mode > 3.5) {
			p.y += 0.5 * g * age * age;
			vel.y += g * age;
		}
		float aq = floor(age * FPS) / FPS;
		float kq = aq / max(life, 0.0001);
		float size = mix(c1.z, c2.x, 1.0 - (1.0 - kq) * (1.0 - kq));
		vec4 col = COLOR;
		// fade: solids and stuck pieces hold then go; flashes and rings fade all the way
		if (beh > 3.5 && beh < 4.5) {
			col.a *= (1.0 - kq) * (1.0 - kq);
		} else if (beh > 0.5 && beh < 1.5) {
			col.a *= clamp(kq / 0.08, 0.0, 1.0) * clamp((1.0 - kq) / 0.6, 0.0, 1.0);
		} else {
			col.a *= clamp((1.0 - kq) / 0.2, 0.0, 1.0);
		}
		v_col = col;
		vec3 v = VERTEX;
		vec3 n = NORMAL;
		vec3 w;
		if (mode < 0.5) {
			// the mesh's +X along the velocity
			vec3 f = length(vel) > 1e-5 ? normalize(vel) : vec3(1.0, 0.0, 0.0);
			vec3 upv = abs(f.y) > 0.98 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0);
			vec3 s = normalize(cross(f, upv));
			vec3 u = cross(s, f);
			float L = max(c2.z, size);
			w = p + (f * v.x + u * v.y + s * v.z) * L;
			n = f * n.x + u * n.y + s * n.z;
		} else if (mode < 1.5 || mode > 4.5) {
			vec3 ax = normalize(vec3(sin(seed * 40.0), 0.7, cos(seed * 23.0)));
			float a = (mode > 4.5 ? 0.6 : c2.y) * aq + seed * 6.2832;
			w = p + rot(v, ax, a) * size;
			n = rot(n, ax, a);
		} else if (mode < 2.5) {
			w = p + vec3(v.x * size, v.y * max(0.15, c2.z), v.z * size);
		} else if (mode < 3.5) {
			vec3 f = length(v0) > 1e-5 ? normalize(v0) : vec3(1.0, 0.0, 0.0);
			vec3 upv = abs(f.y) > 0.98 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0);
			vec3 s = normalize(cross(f, upv));
			vec3 u = cross(s, f);
			float r = c2.z * size;
			w = p + f * (v.x + 0.5) * length(v0) + (u * v.y + s * v.z) * r;
			n = f * n.x + u * n.y + s * n.z;
		} else {
			// the tube mesh lies along X: stand it up
			w = p + vec3(v.y * size, (v.x + 0.5) * c2.z, v.z * size);
			n = vec3(n.y, n.x, n.z);
		}
		POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(w, 1.0);
		VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
		NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	}
}

void fragment() {
	if (v_col.a < bayer4(FRAGCOORD.xy)) {
		discard;
	}
	vec3 c = v_col.rgb;
	if (emissive > 0.5) {
		ALBEDO = vec3(0.0);
		EMISSION = c;
	} else {
		ALBEDO = min(c, vec3(1.0));
		EMISSION = max(c - vec3(1.0), vec3(0.0));
	}
	ROUGHNESS = 0.85;
}
