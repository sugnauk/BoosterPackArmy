shader_type sky;
// The 3D battlefield's sky (DeckField._light_3d): a dithered gradient from the zenith to a pale horizon, a soft glow
// around the sun and banks of pixel clouds lit from the sun's side. Static (no TIME), so it costs nothing to keep.

uniform vec4 top : source_color = vec4(0.32, 0.46, 0.72, 1.0);
uniform vec4 horizon : source_color = vec4(0.72, 0.8, 0.9, 1.0);
uniform vec4 sun_col : source_color = vec4(1.0, 0.92, 0.75, 1.0);
uniform vec4 cloud_col : source_color = vec4(0.95, 0.95, 0.98, 1.0);
uniform float clouds = 0.5;   // cover 0..1
uniform float seed = 0.0;
uniform float steps = 96.0;   // pixel size of the sky (rows across the dome)

float h21(vec2 p) {
	p = fract(p * vec2(0.1031, 0.103) + seed * 0.017);
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}

float vn(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}

float bayer4(vec2 p) {
	int x = int(mod(p.x, 4.0));
	int y = int(mod(p.y, 4.0));
	float m[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
	return (m[y * 4 + x] + 0.5) / 16.0;
}

void sky() {
	vec3 d = normalize(floor(EYEDIR * steps) / steps + 0.5 / steps);
	vec2 cell = floor(vec2(atan(d.x, -d.z), d.y) * steps);
	float dith = bayer4(cell);
	float up = clamp(d.y, 0.0, 1.0);
	// the gradient, stepped into a few dithered bands
	float g = pow(up, 0.55);
	g = floor(g * 10.0 + dith) / 10.0;
	vec3 c = mix(horizon.rgb, top.rgb, g);
	// the sun's glow
	float sd = max(0.0, dot(d, LIGHT0_DIRECTION));
	float glow = pow(sd, 18.0) * 0.6 + pow(sd, 4.0) * 0.18;
	glow = floor(glow * 8.0 + dith) / 8.0;
	c = mix(c, sun_col.rgb, clamp(glow, 0.0, 1.0));
	// clouds: a layer projected onto a plane overhead, thick toward the horizon
	if (!AT_CUBEMAP_PASS && d.y > 0.01) {
		vec2 cp = d.xz / (d.y + 0.08) * 1.6;
		float n = vn(cp * 1.3) * 0.6 + vn(cp * 3.1 + 7.0) * 0.28 + vn(cp * 7.7) * 0.12;
		float cov = n - (1.0 - clouds) * 0.75 - 0.18;
		if (cov > (dith - 0.5) * 0.06) {
			float lit = clamp(0.55 + (vn(cp * 3.1 + 7.0 + LIGHT0_DIRECTION.xz * 0.35) - n) * 3.0 + sd * 0.4, 0.0, 1.0);
			lit = floor(lit * 3.0 + dith) / 3.0;
			vec3 cc = mix(cloud_col.rgb * mix(horizon.rgb, vec3(0.6, 0.62, 0.75), 0.5), cloud_col.rgb, lit);
			c = mix(c, cc, smoothstep(0.0, 0.06, cov) * smoothstep(0.01, 0.12, d.y) * 0.92);
		}
	}
	COLOR = c;
}
