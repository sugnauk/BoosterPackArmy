// The ability effects' particles (scripts/deck/ability_fx.gd): every particle is one MultiMesh instance whose whole
// life is written once, when it is emitted, and played back here from the clock `now`. The CPU never touches it again.
// Instance data (the transform's columns are not a transform):
//   origin   start position p0 (world units)
//   basis.x  start velocity v0 (beam mode: the vector from p0 to the far end)
//   basis.y  (birth time, drag, size at birth)
//   basis.z  (size at death, spin in rad/s, length: stretch / flat aspect / beam width / column height)
//   custom   (gravity on y, life, cell + 64 x behaviour, mode + seed fraction): all fine at half precision, which
//            the compatibility renderer may use for custom data and colours (the birth time needs full floats)
//   color    tint (HDR for the additive layer)
// modes: 0 billboard, 1 stretched along its velocity, 2 flat on the ground, 3 beam p0 -> p0 + basis.x, 4 upright column
// behaviours: 0 solid, 1 smoke, 2 fire, 3 spark, 4 flash, 5 ground mark, 6 pulse, 7 hold then fade
// 16-bit look: hard-edged fine pixel art (nearest filtering) with rich ramps; size, colour, fade and spin step frame by
// frame at FPS like hand-drawn animation (motion stays smooth; the low-res world viewport snaps it to its pixels); fire
// runs a many-step ramp; spin turns in 16 steps.
uniform sampler2D atlas : source_color, filter_nearest;
uniform float now = 0.0;
const float FPS = 24.0;
const float PAL = 16.0;  // colour levels per channel (fragment posterise)
varying vec4 v_col;
varying vec2 v_uv;

vec3 fire_ramp(float k) {
	vec3 a = vec3(2.2, 2.0, 1.6);
	vec3 b = vec3(1.9, 1.15, 0.35);
	vec3 c = vec3(1.2, 0.35, 0.08);
	vec3 d = vec3(0.25, 0.08, 0.04);
	k = floor(k * 12.0) / 12.0;  // twelve steps: a rich but still pixel-art ramp
	if (k < 0.15) return mix(a, b, k / 0.15);
	if (k < 0.5) return mix(b, c, (k - 0.15) / 0.35);
	return mix(c, d, (k - 0.5) / 0.5);
}

void vertex() {
	vec3 p0 = MODEL_MATRIX[3].xyz;
	vec3 v0 = MODEL_MATRIX[0].xyz;
	vec3 c1 = MODEL_MATRIX[1].xyz;
	vec3 c2 = MODEL_MATRIX[2].xyz;
	float life = INSTANCE_CUSTOM.y;
	float age = now - c1.x;
	float k = age / max(life, 0.0001);
	float cellb = INSTANCE_CUSTOM.z;
	float beh = floor(cellb / 64.0 + 0.001);
	float cell = cellb - beh * 64.0;
	float mode = floor(INSTANCE_CUSTOM.w + 0.001);
	float seed = INSTANCE_CUSTOM.w - mode;
	if (k < 0.0 || k >= 1.0 || life <= 0.0) {
		POSITION = vec4(0.0, 0.0, 2.0, 1.0);  // outside the clip volume: not drawn
		v_col = vec4(0.0);
		v_uv = vec2(0.0);
	} else {
		float drag = c1.y;
		float g = INSTANCE_CUSTOM.x;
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
		// size and colour over life, by behaviour, stepped frame by frame
		float agem = age;
		age = floor(age * FPS) / FPS;
		k = age / max(life, 0.0001);
		float ke = 1.0 - (1.0 - k) * (1.0 - k);
		float size = mix(c1.z, c2.x, ke);
		vec4 col = COLOR;
		if (beh < 0.5) {
			col.a *= clamp((1.0 - k) / 0.2, 0.0, 1.0);
		} else if (beh < 1.5) {
			col.a *= clamp(k / 0.08, 0.0, 1.0) * clamp((1.0 - k) / 0.6, 0.0, 1.0);
			col.rgb *= mix(1.0, 0.75, k);
		} else if (beh < 2.5) {
			col.rgb *= fire_ramp(k);
			col.a *= clamp((1.0 - k) / 0.5, 0.0, 1.0);
			size = mix(c1.z, c2.x, sqrt(k));
		} else if (beh < 3.5) {
			col.a *= 1.0 - k;
			size = mix(c1.z, c2.x, k);
		} else if (beh < 4.5) {
			col.a *= (1.0 - k) * (1.0 - k);
			size = mix(c1.z, c2.x, sqrt(k));
		} else if (beh < 5.5) {
			col.a *= clamp(k / 0.05, 0.0, 1.0) * clamp((1.0 - k) / 0.3, 0.0, 1.0);
		} else if (beh < 6.5) {
			col.a *= (0.6 + 0.4 * sin(age * 12.0 + seed * 6.28)) * clamp((1.0 - k) / 0.2, 0.0, 1.0) * clamp(k / 0.1, 0.0, 1.0);
		} else {
			col.a *= clamp((1.0 - k) / 0.25, 0.0, 1.0);
		}
		v_col = col;
		age = agem;
		float aq = floor(age * FPS) / FPS;
		vec2 q = VERTEX.xy;  // the quad: -0.5..0.5
		vec2 uvq = UV;
		vec3 right = INV_VIEW_MATRIX[0].xyz;
		vec3 up = INV_VIEW_MATRIX[1].xyz;
		vec3 to_cam = normalize(INV_VIEW_MATRIX[3].xyz - p);
		vec3 w;
		if (mode < 0.5) {
			float a = c2.y * aq + seed * 6.2832;
			a = floor(a / 0.3927 + 0.5) * 0.3927;
			vec2 r = vec2(q.x * cos(a) - q.y * sin(a), q.x * sin(a) + q.y * cos(a));
			w = p + (right * r.x + up * r.y) * size;
		} else if (mode < 1.5) {
			vec3 dir = length(vel) > 1e-5 ? normalize(vel) : vec3(1.0, 0.0, 0.0);
			vec3 side = cross(dir, to_cam);
			side = length(side) > 1e-5 ? normalize(side) : up;
			w = p + dir * q.x * max(c2.z, size) + side * q.y * size;
		} else if (mode < 2.5) {
			float a = c2.y * age + seed * 6.2832;
			float asp = c2.z > 0.0 ? c2.z : 1.0;
			vec2 r = vec2(q.x * cos(a) - q.y * asp * sin(a), q.x * sin(a) + q.y * asp * cos(a));
			w = p + vec3(r.x, 0.0, r.y) * size + vec3(0.0, 0.03 + seed * 0.02, 0.0);
		} else if (mode < 3.5) {
			vec3 ax = v0;
			vec3 dir = length(ax) > 1e-5 ? normalize(ax) : vec3(1.0, 0.0, 0.0);
			vec3 side = cross(dir, to_cam);
			side = length(side) > 1e-5 ? normalize(side) : up;
			w = p + ax * (q.x + 0.5) + side * q.y * c2.z * size;
		} else {
			vec3 yax = vec3(0.0, 1.0, 0.0);
			vec3 side = cross(yax, to_cam);
			side = length(side) > 1e-5 ? normalize(side) : right;
			w = p + side * q.x * size + yax * (0.5 - q.y) * c2.z;
		}
		POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(w, 1.0);
		float cx = mod(cell, 8.0);
		float cy = floor(cell / 8.0);
		v_uv = (vec2(cx, cy) + clamp(uvq, vec2(0.004), vec2(0.996))) / 8.0;
	}
}
