// Battle weather (scripts/deck/weather_fx.gd): every drop, flake, grain, leaf, ember, splash and fog bank is one
// MultiMesh instance placed and moved here from its index and the clock, so the CPU never touches them. They live in a
// box that follows the camera and wrap around it; fine pixel art inside the low-res world render, dithered (no sorting).
// styles: 0 streak along the fall (rain, sand), 1 round flake / mote, 2 leaf (atlas), 3 glowing ember, 4 fog bank,
// 5 splash ring on the ground, 6 low-poly ember (the battlefield fire's faceted spark, FireFX.spark_mesh: the mesh's own
// vertices, tumbling as it rises, white-hot low down and cooling to dark red as it climbs, flat-shaded per facet)
// Included by fx_weather.gdshader (dithered, no sorting) and fx_weather_soft.gdshader (alpha-blended: fog banks, haze).

uniform sampler2D atlas : source_color, filter_nearest;
uniform int style = 0;
uniform vec3 center = vec3(0.0);   // the camera's target on the ground
uniform vec3 box = vec3(60.0, 18.0, 60.0);
uniform vec3 vel = vec3(-2.0, -22.0, 0.0);
uniform vec3 vel_jitter = vec3(0.1, 0.15, 0.1);  // per-particle speed spread (fraction)
uniform float sway = 0.0;          // side-to-side drift (snow, leaves)
uniform vec2 size = vec2(0.03, 0.5);  // width, length (streaks) / size range (others)
uniform vec4 col : source_color = vec4(0.7, 0.78, 0.9, 0.6);
uniform float alpha = 1.0;         // the whole layer (weather fading in)
uniform float period = 0.6;        // splash cycle (s)
uniform float y0 = 0.0;            // the box's floor
uniform float bank_h = 0.45;       // a fog bank's height for its width (low and wide: mist lying on the ground)
const float FPS = 24.0;

varying vec4 v_col;
varying vec2 v_uv;
varying float v_seed;

vec3 hash3(float n) {
	return fract(sin(vec3(n * 12.9898, n * 78.233 + 1.3, n * 37.719 + 4.7)) * 43758.5453);
}

float bayer4(vec2 p) {
	int x = int(mod(p.x, 4.0));
	int y = int(mod(p.y, 4.0));
	float m[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
	return (m[x + y * 4] + 0.5) / 16.0;
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = fract(sin(dot(i, vec2(127.1, 311.7))) * 43758.5453);
	float b = fract(sin(dot(i + vec2(1, 0), vec2(127.1, 311.7))) * 43758.5453);
	float c = fract(sin(dot(i + vec2(0, 1), vec2(127.1, 311.7))) * 43758.5453);
	float d = fract(sin(dot(i + vec2(1, 1), vec2(127.1, 311.7))) * 43758.5453);
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void vertex() {
	float id = float(INSTANCE_ID);
	vec3 h = hash3(id + 0.5);
	vec3 h2 = hash3(id * 1.7 + 9.1);
	float T = TIME;
	vec3 right = INV_VIEW_MATRIX[0].xyz;
	vec3 up = INV_VIEW_MATRIX[1].xyz;
	vec3 cam = INV_VIEW_MATRIX[3].xyz;
	vec2 q = VERTEX.xy;
	v_uv = UV;
	v_seed = h2.x;
	vec4 c = col;
	vec3 w;
	if (style == 5) {
		// a splash: each instance replays at a new spot every cycle
		float ph = T / period + h.x;
		float cyc = floor(ph);
		float k = fract(ph);
		vec3 hp = hash3(id * 3.1 + cyc * 17.3);
		vec3 p = center + vec3((hp.x - 0.5) * box.x, 0.0, (hp.z - 0.5) * box.z);
		p.y = y0 + 0.04;
		float s = mix(size.x, size.y, floor(k * 8.0) / 8.0);  // grows in steps
		c.a *= k < 0.6 ? 1.0 - floor(k / 0.6 * 6.0) / 6.0 : 0.0;
		w = p + vec3(q.x, 0.0, q.y) * s;
	} else {
		vec3 v = vel * (vec3(1.0) + (h2 - 0.5) * 2.0 * vel_jitter);
		vec3 start = h * box;
		vec3 rel = start + v * T - (center - vec3(0.0, y0, 0.0)) + box * 0.5;
		rel = mod(rel, box) - box * 0.5;
		vec3 p = center + rel;
		p.y = y0 + rel.y + box.y * 0.5;
		if (sway > 0.0) {
			p.x += sin(T * (0.7 + h2.y) + h.x * 6.2832) * sway;
			p.z += cos(T * (0.5 + h2.z) + h.y * 6.2832) * sway * 0.6;
		}
		// fade toward the box's edges so nothing pops
		vec3 e = abs(rel) / (box * 0.5);
		c.a *= clamp((1.0 - max(e.x, e.z)) * 4.0, 0.0, 1.0) * clamp((1.0 - e.y) * 6.0, 0.0, 1.0);
		// and fade out close to the lens: near the camera a grain would blow up into a big block
		float dc = distance(cam, p);
		c.a *= style == 4 ? clamp((dc - 12.0) / 14.0, 0.0, 1.0) : clamp((dc - 7.0) / 9.0, 0.0, 1.0);
		if (style == 4) {
			// a fog bank lies out in the world, never on the lens: only banks at or past what the camera looks at
			// (between the armies and beyond) show, the ones between the lens and the troops thin away...
			float dt = distance(cam, center);
			c.a *= smoothstep(0.6 * dt, 1.05 * dt, dc);
			// ...and none grows past a slice of the screen (a bank filling the view reads as a flat 2D sheet)
			float s4 = mix(size.x, size.y, h2.y);
			float cover = max(s4 * PROJECTION_MATRIX[0][0], s4 * bank_h * PROJECTION_MATRIX[1][1]) / max(dc, 0.1);
			c.a *= 1.0 - smoothstep(0.45, 1.1, cover);
			// (lying on the ground: the bank's lower edge on the box's floor)
			p.y = y0 + rel.y * 0.5 + box.y * 0.25 + s4 * bank_h * 0.35;
		}
		if (style == 0) {
			vec3 dir = normalize(v);
			vec3 side = normalize(cross(dir, normalize(cam - p)));
			w = p + side * q.x * size.x + dir * q.y * size.y;
		} else if (style == 4) {
			float s = mix(size.x, size.y, h2.y);
			w = p + (right * q.x + vec3(0.0, 1.0, 0.0) * q.y * bank_h) * s;
		} else if (style == 6) {
			float k = clamp(rel.y / box.y + 0.5, 0.0, 1.0);  // how high it has risen in the box: its age
			float s = mix(size.x, size.y, h2.y) * (1.0 - 0.55 * k);  // (shrinking as it cools)
			vec3 ax = normalize(h2 - vec3(0.5, 0.49, 0.5));
			float a = T * (2.0 + h.z * 4.0) + h.x * 6.2832;
			vec3 r = VERTEX * vec3(1.0, 1.0 + 0.6 * h.y, 1.0);
			r = r * cos(a) + cross(ax, r) * sin(a) + ax * dot(ax, r) * (1.0 - cos(a));
			// the fire's ramp (shaders/fire_lowpoly.gdshader: core, body, outer shell), each facet a step apart
			float fs = UV.x;
			float t = clamp(k * 1.25 + (fs - 0.5) * 0.35, 0.0, 1.0);
			vec3 cc = t < 0.4 ? mix(vec3(1.0, 0.92, 0.6), vec3(1.0, 0.56, 0.08), t / 0.4) : mix(vec3(1.0, 0.56, 0.08), vec3(0.88, 0.17, 0.02), (t - 0.4) / 0.6);
			c.rgb = cc * col.rgb * (0.85 + 0.3 * fs) * (0.8 + 0.3 * step(0.5, fract(T * 3.0 + h.x * 7.0)));
			w = p + r * s;
		} else {
			float s = mix(size.x, size.y, h2.y);
			float a = 0.0;
			if (style == 2) {
				a = floor((T * (1.5 + h2.z * 3.0) + h.z * 6.2832) * FPS / 6.0) * 0.3927;  // tumbling, in 16 steps
			}
			vec2 r = vec2(q.x * cos(a) - q.y * sin(a), q.x * sin(a) + q.y * cos(a));
			if (style == 3) {
				c.rgb *= 0.7 + 0.6 * step(0.5, fract(T * 3.0 + h.x * 7.0));  // embers flicker
			}
			w = p + (right * r.x + up * r.y) * s;
		}
	}
	c.a *= alpha;
	v_col = c;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(w, 1.0);
}

void fragment() {
	vec4 c = v_col;
	if (style == 1 || style == 3) {
		vec2 d = v_uv - 0.5;
		if (dot(d, d) > 0.25) {
			discard;
		}
	} else if (style == 2) {
		vec4 t = texture(atlas, (vec2(2.0, 2.0) + clamp(v_uv, vec2(0.004), vec2(0.996))) / 8.0);  // the leaf cell
		if (t.a < 0.5) {
			discard;
		}
		c.rgb *= mix(t.rgb, vec3(1.0), 0.15);
	} else if (style == 4) {
		// a soft-edged bank of fog: drifting value noise, in pixel steps
		vec2 uv = floor(v_uv * vec2(96.0, 48.0)) / vec2(96.0, 48.0);
		vec2 d = (uv - 0.5) * vec2(2.0, 2.0);
		float n = vnoise(uv * vec2(6.0, 3.0) + vec2(TIME * 0.05 + v_seed * 10.0, v_seed * 7.0)) * 0.6
			+ vnoise(uv * vec2(13.0, 6.0) - vec2(TIME * 0.08, 0.0)) * 0.4;
		// (soft all round, the bottom too: no hard line where it meets the ground)
		float m = clamp(1.0 - dot(d, d), 0.0, 1.0) * smoothstep(0.25, 0.75, n) * smoothstep(0.0, 0.35, uv.y) * smoothstep(1.0, 0.6, uv.y);
		c.a *= floor(m * 10.0) / 10.0;
	} else if (style == 5) {
		vec2 d = (floor(v_uv * 12.0) + 0.5) / 12.0 - 0.5;
		float r = length(d);
		if (r > 0.5 || r < 0.36) {
			discard;
		}
	}
#ifdef WEATHER_SOFT
	ALPHA = c.a;
#else
	if (c.a < bayer4(FRAGCOORD.xy)) {
		discard;
	}
#endif
	ALBEDO = c.rgb;
}
