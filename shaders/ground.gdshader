shader_type canvas_item;
// The ground (scripts/world/ground_layer.gd). idx (also the sprite texture) holds one texel per 16x12 cell: its terrain row. Each pixel
// looks its terrain up at a wobbled position, so patches meet along organic, dithered edges instead of square tiles;
// then samples that terrain's seamless swatch (shifted per chunk to hide repeats), stamps scatter decals, adds a lip
// where patches meet and dithered low-frequency light. Everything stays on the pixel grid.

uniform sampler2D idx : filter_nearest, repeat_disable;
uniform sampler2D swatches : filter_nearest, repeat_disable;
uniform sampler2D decals : filter_nearest, repeat_disable;
uniform vec2 map_px = vec2(256.0, 192.0);
uniform vec2 cells = vec2(16.0, 16.0);
uniform vec2 cell_px = vec2(16.0, 12.0);
uniform vec2 swatch = vec2(64.0, 48.0);
uniform vec2 decal = vec2(12.0, 10.0);
uniform float dens[16];
uniform float dcount[16];
uniform float seed = 0.0;
uniform float wobble = 7.0;
uniform float res = 1.0;  // texels per px: the HD set (2) draws twice the detail; layout stays in px

float h21(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030) + seed * 0.013);
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}

int ter_at(vec2 q) {
	ivec2 c = ivec2(clamp(floor(q / cell_px), vec2(0.0), cells - 1.0));
	return int(texelFetch(idx, c, 0).r * 255.0 + 0.5);
}

float bayer(vec2 p) {
	int x = int(mod(p.x, 4.0));
	int y = int(mod(p.y, 4.0));
	int i = y * 4 + x;
	float m[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
	return m[i] / 16.0;
}

vec4 sw(int t, vec2 p) {
	vec2 s = mod(p, swatch);
	return texelFetch(swatches, ivec2(int(s.x), t * int(swatch.y) + int(s.y)), 0);
}

void fragment() {
	vec2 ph = floor(UV * map_px);  // the texel
	vec2 p = ph / res;             // in px: the terrain layout, wobble, chunks and light work here
	// a wobble field: low and mid frequency, so edges meander and fray
	vec2 w = vec2(vnoise(p * 0.07), vnoise(p * 0.07 + vec2(31.7, 11.3))) - 0.5;
	w += (vec2(vnoise(p * 0.23 + 5.0), vnoise(p * 0.23 + 9.0)) - 0.5) * 0.45;
	vec2 q = p + w * wobble * 2.0;
	int t = ter_at(q);
	// hide the swatch's repeats: each chunk (with wobbly borders) reads it from its own offset
	vec2 ch = floor((p + w * 30.0) / vec2(80.0, 60.0));
	vec2 off = floor(vec2(h21(ch + 0.5), h21(ch + 7.1)) * swatch);
	vec4 c = sw(t, ph + off);
	// a lip where patches meet: a dark rim along the top edge, a light one along the bottom
	if (ter_at(q - vec2(0.0, 2.0 / res)) != t) {
		c.rgb *= 0.8;
	} else if (ter_at(q + vec2(0.0, 1.0)) != t) {
		c.rgb = mix(c.rgb, vec3(1.0, 0.96, 0.85), 0.08);
	}
	// scatter decals, at most one per 20x15 cell, bottom-anchored inside it
	vec2 dc = floor(p / vec2(20.0, 15.0));
	// clustered: thick in some patches, bare in others
	float clump = smoothstep(0.3, 0.8, vnoise(dc * 0.3 + 11.0)) * 1.6;
	if (h21(dc + 3.3) < dens[t] * clump) {
		vec2 o = dc * vec2(20.0, 15.0) + floor(vec2(h21(dc + 1.1) * 8.0, h21(dc + 2.2) * 5.0));
		vec2 l = ph - o * res;
		int dt = ter_at(o + vec2(6.0, 9.0) + w * wobble * 2.0);
		if (dt == t && l.x >= 0.0 && l.y >= 0.0 && l.x < decal.x && l.y < decal.y) {
			int k = int(h21(dc + 4.4) * dcount[t]);
			vec4 d = texelFetch(decals, ivec2(k * int(decal.x) + int(l.x), t * int(decal.y) + int(l.y)), 0);
			c.rgb = mix(c.rgb, d.rgb, d.a);
		}
	}
	// broad light and shade, dithered into a few steps (clouds of shadow over the field)
	float m = vnoise(p * 0.012 + 40.0) * 0.7 + vnoise(p * 0.035) * 0.3;
	float band = floor(m * 4.0 + bayer(ph) - 0.5);
	c.rgb *= 0.9 + 0.045 * band;
	COLOR = vec4(c.rgb, 1.0);
}
