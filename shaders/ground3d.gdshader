shader_type spatial;
// The 3D battlefield's ground: the faceted low-poly terrain mesh (scripts/deck/terrain3d.gd), flat-shaded in its own
// vertex colours (one colour per facet: the biome's grass, sand, mud, snow or red earth, the trampled ground, the road
// and the crop fields, rock on the steep faces, snow on the heights; no textures). Over the map it lays the live layer
// (planning marks, rings, telegraphs: re-rendered only on frames something there changes) over the battle's blood
// (stain_tex, only when the blood has no sheets of its own) and the king's ground marks (his ring, aim, charge and swing
// arcs and the golden aura, drawn here so the live layer needn't redraw as he moves).
render_mode specular_disabled, cull_disabled;
#include "res://shaders/pixel_light.gdshaderinc"

uniform sampler2D ground_tex : source_color, filter_linear;   // the live layer: plan marks, rings (1x)
uniform sampler2D stain_tex : source_color, filter_linear;    // the blood (1x, premultiplied)
uniform bool stain_on = false;
uniform vec3 live_tint = vec3(1.0);  // the live layer's CanvasModulate, applied to the blood and the king's marks too
uniform float sim_u = 16.0;          // sim px per world unit
// the king's marks (sim px): position, aura radius (0 none), the effects clock, aim, charge (0..1), swing alpha, on
uniform vec2 king_pos = vec2(0.0);
uniform float king_on = 0.0;
uniform float aura_r = 0.0;
uniform float aura_t = 0.0;
uniform vec2 king_aim = vec2(1.0, 0.0);
uniform float king_charge = 0.0;
uniform float king_swing = 0.0;
uniform vec3 terrain_tint = vec3(1.0);  // the region's light on the ground (wet weather darkens it)
uniform vec2 map_size = vec2(50.0, 40.0);       // world units
uniform float light_steps = 0.0;  // banded light (> 0: that many bands); 0 = smooth
// The war-torn surface over the facets (world-space noise, no textures): mottled blotches at three scales in hard
// bands (the old pixel floor's dithered patches, fading with distance), churned mud with wheel ruts and hoof prints
// through the middle of the field, puddles, scorch marks. detail: 0 off (Low), 1 blotches (Medium), 2 all.
uniform int detail = 2;
// Small facets drawn in the shading where the mesh's own are wider (Low, where the triangle budget widens the grid):
// a triangular lattice of this edge (world units; 0 off), each facet a step lighter or darker, fading out where a facet
// is only a few pixels across.
uniform float facet = 0.0;
uniform float mud_amt = 1.0;       // churned mud band (0 none)
uniform float puddle_amt = 0.6;    // standing water in the mud (0 dry ground; with snowy, ice)
uniform float scorch_amt = 0.5;    // burnt patches
uniform vec3 mud_col = vec3(0.24, 0.17, 0.11);   // sRGB
uniform vec3 speck_col = vec3(0.85, 0.82, 0.7);  // light specks (grass tips, pale stones, frost glints), sRGB
uniform float snowy = 0.0;         // 1: mud is grey slush, puddles are ice
uniform int ground_kind = 0;      // 0 grassland, 1 dry (cracked earth, sand drifts), 2 woodland (moss, leaf litter), 3 snow
uniform float front_mid = 20.0;   // no-man's land: its middle along the advance (world z) and half its depth
uniform float front_half = 8.0;
uniform vec2 front_axis = vec2(0.0, 1.0);  // the armies advance along this (the enemy is north) (ruts and prints follow it)
// low ground mist over the far field (the line-up shot's haze): colour (linear) and amount (0 off)
uniform vec3 mist_col = vec3(0.7, 0.68, 0.64);
uniform float mist_amt = 0.0;
uniform float mist_t = 0.0;

// Crisp edges for the live layer's marks at any scale (no shimmer when the camera moves).
vec2 px_aa_uv(vec2 uv, vec2 size) {
	vec2 p = uv * size;
	vec2 w = max(fwidth(p), vec2(1e-4));
	vec2 f = fract(p);
	vec2 snap = clamp((f - 0.5) / w + 0.5, 0.0, 1.0);
	return (floor(p) + snap) / size;
}

// "over" for premultiplied colour: one mark on top of what's there
vec4 over(vec4 dst, vec3 rgb, float a) {
	return vec4(rgb * a + dst.rgb * (1.0 - a), a + dst.a * (1.0 - a));
}

// How much of a line `hw` px either side of its centre covers a point `d` px from that centre.
float cov(float d, float hw) {
	return clamp(hw + 0.35 - abs(d), 0.0, 1.0);
}

// The king's ground marks at sim point q, as FxLayer drew them on the live layer.
vec4 king_marks(vec2 q) {
	vec4 o = vec4(0.0);
	vec2 d = q - king_pos;
	float r = length(d);
	if (r > max(aura_r, 32.0) + 2.0) {
		return o;
	}
	float ang = atan(d.y, d.x);
	if (aura_r > 0.0) {
		o = over(o, vec3(1.0, 0.82, 0.35), 0.07 * clamp(aura_r + 0.5 - r, 0.0, 1.0));
		// the dashed rim, slowly turning: 28 dashes, each over 55% of its slot
		float slot = 6.2831853 / 28.0;
		if (fract((ang - aura_t * 0.35) / slot) < 0.55) {
			o = over(o, vec3(1.0, 0.85, 0.4), 0.75 * cov(r - aura_r, 0.5));
		}
		float pu = fract(aura_t * 0.6);
		o = over(o, vec3(1.0, 0.9, 0.55), 0.35 * (1.0 - pu) * cov(r - aura_r * pu, 0.5));
	}
	o = over(o, vec3(1.0, 0.85, 0.4), 0.8 * cov(r - 9.0, 0.5));
	float along = dot(d, king_aim);
	if (along >= 10.0 && along <= 16.0) {
		o = over(o, vec3(1.0, 0.9, 0.6), 0.7 * cov(d.x * king_aim.y - d.y * king_aim.x, 0.5));
	}
	if (king_charge > 0.0 && mod(ang + 1.5707963, 6.2831853) <= 6.2831853 * king_charge) {
		o = over(o, king_charge < 1.0 ? vec3(1.0, 0.6, 0.2) : vec3(1.0, 1.0, 0.5), cov(r - 14.0, 1.0));
	}
	if (king_swing > 0.0) {
		vec2 d2 = q - (king_pos + vec2(0.0, -8.0));
		float a2 = atan(d2.y, d2.x);
		float da = abs(mod(a2 - atan(king_aim.y, king_aim.x) + 3.1415927, 6.2831853) - 3.1415927);
		if (da <= 0.9) {
			o = over(o, vec3(1.0, 1.0, 0.9), king_swing * cov(length(d2) - 28.0, 1.0));
		}
	}
	return o;
}

varying vec3 wpos;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}

float fbm(vec2 p) {
	return vnoise(p) * 0.55 + vnoise(p * 2.03 + 17.1) * 0.3 + vnoise(p * 4.1 + 3.7) * 0.15;
}

vec3 lin3(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
}

// The war-torn surface at world point p (xz) over facet colour c (linear); wet (0..1) is standing water.
// Voronoi edge distance (cracked earth): small near a cell border.
float crack(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	float d1 = 8.0;
	float d2 = 8.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 g = vec2(float(x), float(y));
			vec2 o = vec2(h21(i + g), h21(i + g + 7.7));
			float d = length(g + o - f);
			if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) { d2 = d; }
		}
	}
	return d2 - d1;
}

vec3 war_ground(vec2 p, vec3 c, float fine, float close, out float wet) {
	wet = 0.0;
	// blotches at two scales, banded hard like the old pixel floor's dithered patches
	float b1 = fbm(p * 0.16);
	float b2 = fbm(p * 0.55 + 7.0);
	float bv = (b1 * 0.65 + b2 * 0.35) * 5.0;
	float bands = floor(bv) / 5.0;
	c *= 0.74 + bands * 0.5;
	if (detail >= 1) {
		// a checker dither on the band edges (the pixel floor's), in world-space cells
		vec2 cell = floor(p * 6.0);
		float edge = fract(bv);
		float chk = mod(cell.x + cell.y, 2.0);
		c *= mix(1.0, (edge > 0.7 && chk > 0.5) ? 1.06 : ((edge < 0.2 && chk > 0.5) ? 0.95 : 1.0), fine);
		// the biome's own surfaces, in patches: cracked earth and sand drifts (dry), moss and leaf litter (woods),
		// gravel everywhere; their fine lines fade with distance, the patch tint stays
		float patch_n = fbm(p * 0.09 + 61.0);
		if (ground_kind == 1) {
			float dry = smoothstep(0.5, 0.58, patch_n);
			c = mix(c, c * vec3(1.08, 1.0, 0.9), dry * 0.5);
			c *= 1.0 - (1.0 - smoothstep(0.02, 0.06, crack(p * 1.4))) * dry * 0.45 * fine;
			float drift = smoothstep(0.35, 0.42, 1.0 - patch_n);
			c *= 1.0 + sin(dot(p, vec2(0.8, 2.6)) + b2 * 6.0) * 0.06 * drift * fine;
		} else if (ground_kind == 2) {
			c = mix(c, c * vec3(0.75, 1.1, 0.7), smoothstep(0.55, 0.62, patch_n) * 0.5);
			c = mix(c, c * vec3(1.2, 0.85, 0.55), smoothstep(0.6, 0.64, fbm(p * 0.6 + 4.0)) * 0.35 * fine);
		} else if (ground_kind == 3) {
			c *= 1.0 + sin(dot(p, vec2(0.5, 1.9)) + b1 * 8.0) * 0.04 * fine;
		}
		float grav = smoothstep(0.66, 0.7, fbm(p * 0.2 + 77.0));
		c = mix(c, c * (0.85 + 0.3 * h21(floor(p * 10.0))), grav * 0.6 * fine);
		// pebbles and specks: only up close (the shoulder view, the cinematics), gone at the planning and battle distance
		if (close > 0.0) {
			vec2 sc = floor(p * 3.0);
			float r = h21(sc);
			vec2 f = fract(p * 3.0) - 0.5 - (vec2(h21(sc + 3.1), h21(sc + 9.7)) - 0.5) * 0.6;
			float d = length(f * vec2(1.0, 1.4));
			if (r > 0.84 && d < 0.13) {
				c *= mix(1.0, 0.55, close);
			} else if (r < 0.08 && d < 0.09) {
				c = mix(c, lin3(speck_col), 0.6 * close);
			}
		}
	}
	if (detail >= 2) {
		vec2 fa = normalize(front_axis);
		vec2 side = vec2(-fa.y, fa.x);
		vec2 q = p - vec2(map_size.x * 0.5, front_mid);
		float along = dot(q, fa);
		float across = dot(q, side);
		// the churned no-man's land: a ragged band across the middle of the field, plus mud holes elsewhere
		float band = (1.0 - smoothstep(front_half * 0.5, front_half * 1.1 + b1 * 6.0, abs(along))) * smoothstep(0.3, 0.55, fbm(p * 0.3 + 31.0) + 0.2);
		float mud = clamp(band * mud_amt + smoothstep(0.68, 0.76, b2) * 0.6 * mud_amt, 0.0, 1.0);
		mud = floor(mud * 4.0 + 0.5) / 4.0;
		vec3 mc = lin3(mix(mud_col, vec3(0.5, 0.52, 0.56), snowy));
		c = mix(c, mc * (0.75 + bands * 0.5), mud * 0.85);
		// wheel ruts: pairs of dark grooves along the advance, wavering
		float w = across + sin(along * 0.21 + b1 * 3.0) * 0.8;
		float lane = abs(fract(w / 7.0) - 0.5) * 7.0;
		float rut = (1.0 - smoothstep(0.08, 0.2, abs(lane - 0.55))) * step(0.5, vnoise(vec2(along * 0.08, floor(w / 7.0) * 3.0)));
		c *= 1.0 - rut * 0.4 * max(mud, 0.3) * (0.4 + 0.6 * fine);
		// hoof and boot prints in the mud: small dark ovals on a jittered grid
		vec2 hq = vec2(along, across) * vec2(1.8, 2.6);
		vec2 hc = floor(hq);
		vec2 hf = fract(hq) - 0.5 - (vec2(h21(hc + 1.3), h21(hc + 5.1)) - 0.5) * 0.5;
		float hp = step(h21(hc + 11.0), 0.45) * (1.0 - smoothstep(0.12, 0.2, length(hf * vec2(1.6, 1.0))));
		c *= 1.0 - hp * 0.3 * mud * fine;
		// puddles: the lowest parts of the mud hold water (dark, glossy) or ice
		float pud = smoothstep(0.6, 0.64, fbm(p * 0.42 + 91.0)) * step(0.4, mud) * puddle_amt;
		if (pud > 0.0) {
			vec3 water = mix(lin3(vec3(0.13, 0.14, 0.17)), lin3(vec3(0.6, 0.68, 0.76)), snowy);
			c = mix(c, water, pud);
			wet = pud;
		}
		// scorch: burnt patches with a charred core and a singed rim
		float s2 = fbm(p * 0.22 + 53.0);
		float burn = step(0.7, s2) * scorch_amt;
		c = mix(c, lin3(vec3(0.07, 0.06, 0.055)), burn * 0.85);
		c = mix(c, c * vec3(0.6, 0.48, 0.4), step(0.65, s2) * (1.0 - step(0.7, s2)) * scorch_amt);
	}
	return c;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// the facets' colours are sRGB (Terrain3D): to linear here, once per vertex rather than per pixel
	vec3 c = COLOR.rgb;
	COLOR.rgb = mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
}

// A facet's shade (about 1) on a triangular lattice of edge `e`, turned off the grid's axes.
float facet_k(vec2 xz, float e) {
	vec2 p = mat2(vec2(0.921, 0.389), vec2(-0.389, 0.921)) * xz / e;
	vec2 s = vec2(p.x - p.y * 0.57735, p.y * 1.1547);
	vec2 i = floor(s);
	float up = step(1.0, fract(s.x) + fract(s.y));
	float h = h21(i * 2.0 + vec2(up, up * 0.5) + 0.37);
	float fade = 1.0 - smoothstep(0.2, 0.45, length(fwidth(p)));  // (a facet under ~3 px: no shimmer)
	return 1.0 + (h - 0.5) * 0.13 * fade;
}

void fragment() {
	vec3 c = COLOR.rgb;
	float wet = 0.0;
	if (facet > 0.0) {
		c *= facet_k(wpos.xz, facet);
	}
	if (detail > 0) {
		// fine detail (dither, prints) fades out with distance so nothing reads as noise from the battle camera
		float fine = 1.0 - smoothstep(9.0, 22.0, length(wpos - CAMERA_POSITION_WORLD));
		float close = 1.0 - smoothstep(3.0, 7.0, length(wpos - CAMERA_POSITION_WORLD));
		c = war_ground(wpos.xz, c, fine, close, wet);
	}
	c *= terrain_tint;
	vec2 muv = wpos.xz / map_size;
	if (muv.x >= 0.0 && muv.x <= 1.0 && muv.y >= 0.0 && muv.y <= 1.0) {
		if (stain_on) {
			// (as the live layer drew it: the premultiplied blood blended again, then tinted)
			vec4 s = texture(stain_tex, muv);
			c = c * (1.0 - s.a) + s.rgb * live_tint * s.a;
		}
		if (king_on > 0.0) {
			vec4 k = king_marks(wpos.xz * sim_u);
			c = c * (1.0 - k.a) + k.rgb * live_tint;
		}
		vec4 o = texture(ground_tex, px_aa_uv(muv, vec2(textureSize(ground_tex, 0))));
		c = c * (1.0 - o.a) + o.rgb;  // the live layer is premultiplied (drawn over a clear background)
	}
	ALBEDO = c;
	ROUGHNESS = 1.0 - wet * 0.8;
	if (mist_amt > 0.0) {
		// low mist lying in drifting banks, thicker with distance (the line-up's haze)
		float dist = length(wpos - CAMERA_POSITION_WORLD);
		float bank = fbm(wpos.xz * 0.07 + vec2(mist_t * 0.05, mist_t * 0.02));
		float m = mist_amt * smoothstep(8.0, 45.0, dist) * (0.45 + bank * 0.9);
		EMISSION = mist_col * clamp(m, 0.0, 0.85);
		ALBEDO = c * (1.0 - clamp(m, 0.0, 0.85));
	}
}

void light() {
	DIFFUSE_LIGHT += pixel_diffuse(NORMAL, LIGHT, LIGHT_COLOR, ATTENUATION, light_steps);
}
