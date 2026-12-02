shader_type spatial;
// Distant backdrop for the 3D battlefield (DeckField._build_backdrop): a mountain range (or a wooded ridge) on a big
// upright quad far beyond the valley. Ridged noise gives sharp peaks; every face is lit or shaded by where the sun
// sits (gullies run down from the peaks), the high ground carries snow, the rock shows strata, and mist pools at the
// foot. Unshaded: the scene's depth fog and `haze` tint the far layers toward the sky (aerial perspective).
// Pixel-quantised and dithered so it stays pixel art.
render_mode unshaded, cull_disabled, depth_prepass_alpha;

uniform vec4 col : source_color = vec4(0.2, 0.22, 0.28, 1.0);
uniform vec4 haze : source_color = vec4(0.62, 0.72, 0.86, 1.0);  // the sky near the horizon
uniform vec4 snow_col : source_color = vec4(0.93, 0.95, 1.0, 1.0);
uniform float seed = 0.0;
uniform float base = 0.35;      // mean ridge height (fraction of the quad)
uniform float rough = 0.25;     // how far peaks rise and dip from it
uniform float trees = 0.0;      // 1 = a wooded ridge (a tree-spike skyline, no snow)
uniform float snow = 0.0;       // 0..1: how far down the snow reaches
uniform float aerial = 0.0;     // 0..1: blend toward the haze (distance)
uniform float mist = 0.4;       // height of the mist at the foot (fraction)
uniform float sun_x = 1.0;      // the sun's side along the quad (+1 right, -1 left)
uniform float peak_w = 48.0;    // pixels per noise period (wider = broader mountains)
uniform vec2 px = vec2(480.0, 48.0);  // the quad in "pixels", for the pixel look

float h11(float x) {
	return fract(sin(x * 127.1 + seed * 31.7) * 43758.5453);
}

float n1(float x) {
	float i = floor(x);
	float f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(h11(i), h11(i + 1.0), f);
}

float h21(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233)) + seed) * 43758.5453);
}

float ridge(float x) {
	float h = 0.0;
	float a = 0.5;
	float f = 1.0;
	for (int i = 0; i < 5; i++) {
		float n = 1.0 - abs(n1(x * f + float(i) * 7.31) * 2.0 - 1.0);
		h += a * n * n;
		a *= 0.5;
		f *= 2.13;
	}
	float r = base + rough * (h - 0.42) * 1.9;
	if (trees > 0.5) {
		// a skyline of conifers: a triangular spike per tree, each its own height
		float ti = floor(x * 6.0);
		float t = fract(x * 6.0);
		float th = 0.05 + 0.07 * h11(ti * 3.1 + 0.7);
		r = base + rough * (h - 0.42) * 0.8 + th * (1.0 - abs(t * 2.0 - 1.0));
	}
	return r;
}

float bayer4(vec2 p) {
	int x = int(mod(p.x, 4.0));
	int y = int(mod(p.y, 4.0));
	float m[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
	return (m[y * 4 + x] + 0.5) / 16.0;
}

void fragment() {
	vec2 pp = floor(UV * px);
	vec2 q = pp / px;
	float x = pp.x / peak_w;
	float h = ridge(x);
	float y = 1.0 - q.y;
	if (y > h) {
		discard;
	}
	float d = h - y;  // depth below the skyline
	float dith = bayer4(pp);
	vec3 c = col.rgb;
	if (trees > 0.5) {
		// a wooded ridge: dark crowns with lit tips toward the sun, a little texture
		// each tree lit on the sun's side; the forest darkens downward, with a few lighter crowns in the mass
		float t = fract(x * 6.0);
		float side = (t - 0.5) * sun_x;
		float lit = step(0.0, side) * step(d, 0.09);
		float crown = step(0.86, h21(floor(pp / vec2(3.0, 2.0)))) * step(0.06, d);
		c *= 0.8 + 0.32 * lit + 0.14 * crown - clamp(d * 0.6, 0.0, 0.2);
	} else {
		// faces: the slope of the skyline, sampled along gullies that wander as they run down from the peaks
		float wx = x + d * (2.2 + 1.5 * (n1(x * 4.0 + pp.y * 0.05) - 0.5));
		float e = 0.04;
		float s = (ridge(wx + e) - ridge(wx - e)) / (2.0 * e);
		float face = clamp(-s * sun_x * 8.0 + 0.1, -1.0, 1.0);  // > 0 faces the sun
		float lit = step((dith - 0.5) * 0.25, face);              // a thin dither across the terminator
		c *= mix(0.68, 1.22, lit);
		// rock strata: thin bands that follow the slope
		float band = fract(pp.y / 6.0 + n1(x * 1.5) * 1.6 + d * 2.0);
		c *= band < 0.16 ? 0.88 : 1.0;
		// snow on the heights: thicker on the shaded side's ledges, broken by noise
		float line = 1.0 - snow * 0.75;
		float top = base + rough * 0.55;
		float sn = y - top * line + (n1(x * 6.0 + pp.y * 0.11) - 0.5) * 0.08 + (lit > 0.5 ? 0.0 : -0.02);
		if (snow > 0.0 && sn > 0.0) {
			vec3 sc = snow_col.rgb * mix(vec3(0.72, 0.78, 0.92), vec3(1.0), lit);
			c = mix(c, sc, step(dith, clamp(sn * 60.0, 0.0, 1.0)));
		}
		// a bright rim on the sunlit edge of the skyline
		float rim = step(d, 1.5 / px.y) * step(0.0, face);
		c = mix(c, c * 1.3 + vec3(0.05), rim * 0.7);
	}
	// mist pooling at the foot, and the haze of distance
	float m = clamp((mist - y) / max(0.01, mist), 0.0, 1.0);
	m = clamp(m * m * 0.8 + aerial, 0.0, 1.0);
	m = floor(m * 6.0 + dith) / 6.0;  // a few dithered steps
	c = mix(c, haze.rgb, m);
	ALBEDO = c;
}
