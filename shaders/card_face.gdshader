shader_type canvas_item;
// The finish pass of the art-first honours face (scripts/deck/card_face.gd, CardFinish). It sits on a ColorRect over
// the card's art, frame and rules panel (a BackBufferCopy just before it), reads them back from the screen and
// redraws them with the card's finish. The rules panel (mask R) is left as it is, so the text stays readable.
// Modes (data/deck/finishes.json "mode"): 0 none, 1 Holo, 2 Reverse Holo, 3 Cracked Ice, 4 Etched, 5 Frost, 6 Fire,
// 7 Full Art, 8 Era Alt Art, 9 Battle-Scarred, 10 Rainbow, 11 Starfield, 12 Gold.
// Card units: the card is 120 x 168 units (ug, vg); the mockups (tools/honours/) use the same grid.

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform sampler2D mask_tex : filter_linear;      // R: rules panel, G: frame ring (assets/gen/honours/mask_<tier>.png)
uniform sampler2D fx_tex : filter_linear;        // the finish's baked map (fx_frost / fx_cracked / fx_fire), if any
uniform sampler2D sky_tex : filter_linear;       // the art's sky mask (Starfield)
uniform bool has_sky = false;
uniform int mode = 0;
uniform float seed = 0.0;                        // per card, so cards in a row don't move in lockstep
uniform float cycle = 4.0;                       // seconds per loop of the moving light
uniform vec2 tilt = vec2(0.0);                   // the pointer over the card (-0.5..0.5): nudges the light
uniform float strength = 1.0;

// ---- Fire (mode 6), Fire A "edge flames". Every number here has its twin in tools/gen_honours.py FIRE, which
// card_face.gd passes in; change it there (or live, here) to tweak the look.
uniform float fire_reach = 9.0;        // how far the flames lick in from the sides (card units)
uniform float fire_reach_var = 15.0;   // + this much by the flame noise
uniform float fire_taper = 10.0;       // flames this much shorter at the top than at the bottom
uniform float fire_speed = 1.0;        // flame scroll speed (card heights per loop)
uniform float fire_rim = 8.0;          // width of the charred rim
uniform float fire_crackle = 1.1;      // brightness of the molten crackle in the rim
uniform float fire_shimmer = 0.9;      // heat shimmer near the edges (card units)
uniform float fire_band = 0.6;         // strength of the orange-crimson light band
uniform float fire_sparks = 90.0;      // sparks drifting up
uniform vec3 fire_hot = vec3(1.0, 0.92, 0.6);
uniform vec3 fire_mid = vec3(1.0, 0.55, 0.12);
uniform vec3 fire_cool = vec3(0.75, 0.12, 0.05);

const float GW = 120.0;
const float GH = 168.0;

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 w = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), w.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), w.x), w.y);
}

vec3 rainbow(float h) {
	return 0.5 + 0.5 * cos(TAU * (h + vec3(0.0, 0.33, 0.67)));
}

float band(vec2 uv, float ph, float w) {
	float d = uv.x * 0.8 + uv.y * 0.6 - (ph * 2.4 - 0.4);
	return clamp(1.0 - abs(d) / w, 0.0, 1.0);
}

float lozenge(vec2 uv, float n) {
	float a = abs(fract(uv.x * n + uv.y * n) - 0.5) + abs(fract(uv.x * n - uv.y * n) - 0.5);
	return clamp((0.3 - a) * 8.0, 0.0, 1.0);
}

// twinkling points: one candidate per cell of a grid (density = cells across), each lit now and then
float sparkle(vec2 uv, float density, float t, float sd, float size) {
	vec2 g = vec2(density, density * GH / GW);
	vec2 p = uv * g;
	vec2 id = floor(p);
	vec2 c = vec2(hash(id + sd), hash(id + sd + 7.1)) * 0.8 + 0.1;
	vec2 d = (fract(p) - c) / g * vec2(GW, GH);
	float tw = pow(0.5 + 0.5 * sin(t * 2.5 + hash(id + sd + 3.3) * 40.0), 6.0);
	float r = length(d);
	float star = max(0.0, 1.0 - r / (0.45 * size)) + max(0.0, 1.0 - abs(d.x) * 4.0 / size) * max(0.0, 1.0 - abs(d.y) / (1.6 * size)) * 0.6
		+ max(0.0, 1.0 - abs(d.y) * 4.0 / size) * max(0.0, 1.0 - abs(d.x) / (1.6 * size)) * 0.6;
	return clamp(star, 0.0, 1.0) * tw * step(0.78, hash(id + sd + 9.9));
}

float lum(vec3 c) {
	return dot(c, vec3(0.3, 0.55, 0.15));
}

vec3 scr(vec2 suv) {
	return texture(screen_tex, suv).rgb;
}

// the sparks of Fire: particles in a scrolling grid, thickest at the sides and the bottom, each with a short trail
vec3 sparks(vec2 uv, float ph, float amount) {
	vec3 acc = vec3(0.0);
	for (int l = 0; l < 3; l++) {
		float fl = float(l);
		vec2 g = vec2(9.0 + fl * 4.0, 12.0 + fl * 5.0) * sqrt(amount / 90.0);
		vec2 p = uv * g;
		p.y += ph * (0.45 + 0.25 * fl) * g.y;
		vec2 id = floor(p);
		float side = min(uv.x, 1.0 - uv.x);
		float keep = mix(0.25, 0.85, clamp(1.0 - side * 4.0, 0.0, 1.0));
		if (hash(id + fl * 13.0) > keep) continue;
		vec2 c = vec2(hash(id + 1.7 + fl), hash(id + 4.3 + fl)) * 0.7 + 0.15;
		c.x += sin((id.y + p.y) * 2.0 + hash(id) * 6.0) * 0.08;
		vec2 d = (fract(p) - c) / g * vec2(GW, GH);
		float r = 0.3 + 0.55 * hash(id + 8.8);
		float core = smoothstep(r, r * 0.3, length(d));
		float trail = smoothstep(r * 0.8, 0.0, abs(d.x)) * smoothstep(3.5 * r * 1.3, 0.0, d.y) * step(0.0, d.y);
		float halo = smoothstep(r * 2.6, 0.0, length(d));
		acc += vec3(1.0, 0.88, 0.55) * core + vec3(1.0, 0.47, 0.12) * (trail * 0.47 + halo * 0.18);
	}
	return acc;
}

void fragment() {
	vec2 uv = UV;
	float ug = uv.x * GW;
	float vg = uv.y * GH;
	float ed = min(min(ug, GW - ug), min(vg, GH - vg));
	vec4 mk = texture(mask_tex, uv);
	float panel = mk.r;
	float frame = mk.g;
	float art_m = (1.0 - panel) * (1.0 - frame);
	float t = TIME + seed * cycle;
	float ph = fract(t / cycle) + tilt.x * 0.25 - tilt.y * 0.15;
	vec3 base = scr(SCREEN_UV);
	vec3 col = base;
	float keep_panel = 1.0;           // 1: the rules panel stays as drawn
	float alpha = 1.0;
	vec2 px = SCREEN_PIXEL_SIZE;
	vec2 card_px = 1.0 / max(vec2(abs(dFdx(UV.x)), abs(dFdy(UV.y))), vec2(1e-6));   // the card's size in screen pixels

	if (mode == 1) {
		// Holo: a rainbow sheen over the art, a light band, a lozenge foil pattern and sparkles
		float l = lum(base);
		float k = (0.12 + 0.5 * band(uv, ph, 0.22) + 0.16 * lozenge(uv, 14.0)) * (0.4 + 0.6 * l);
		col = base + (rainbow(uv.x * 0.9 + uv.y * 0.7 + ph) * k * 0.7 + sparkle(uv, 40.0, t, 1.0, 1.0) * 0.6) * art_m;
	} else if (mode == 2) {
		// Reverse Holo: the foil on the frame and the panel, the art stays matte
		float m = max(frame, panel * 0.55);
		float k = (0.18 + 0.6 * band(uv, ph, 0.25) + 0.25 * lozenge(uv, 22.0)) * m;
		col = base + rainbow(uv.x * 1.2 - uv.y * 0.5 + ph) * k * 0.45 + sparkle(uv, 50.0, t, 2.0, 0.9) * m * 0.5;
		keep_panel = 0.0;
	} else if (mode == 3) {
		// Cracked Ice: shards, each a tilted mirror that shifts the art and flashes as the light turns
		vec4 fx = texture(fx_tex, uv);
		float ang = fx.b * TAU;
		vec2 tv = vec2(cos(ang), sin(ang)) * (0.3 + 0.7 * fx.r);
		vec2 L = vec2(cos(ph * TAU), sin(ph * TAU));
		float lit = clamp(dot(tv, L) * 0.9 + 0.25, -0.4, 1.4);
		vec3 sh = scr(SCREEN_UV + tv * 1.3 / GW * card_px.x * px);
		vec3 o = sh * (0.82 + 0.3 * lit) + vec3(0.85, 0.92, 1.0) * max(lit, 0.0) * 0.22;
		float gap = fx.g * 0.012;
		float crack = clamp(1.0 - gap / 0.0035, 0.0, 1.0);
		float fringe = clamp(1.0 - abs(gap - 0.006) / 0.003, 0.0, 1.0);
		o = mix(o, vec3(0.95, 0.98, 1.0), crack * 0.9);
		o += rainbow(fract(gap * 140.0 + ph)) * fringe * 0.25;
		o = o * vec3(0.92, 0.97, 1.05) + 0.03;
		o += sparkle(uv, 30.0, t, 3.0, 1.6) * crack * 1.2;
		col = mix(base, o, art_m);
	} else if (mode == 4) {
		// Etched: banknote line engraving whose width follows the art's darkness, raised, with a turning silver light
		vec2 o = px * 1.6;
		float lc = lum(base);
		float lx = lum(scr(SCREEN_UV + vec2(o.x, 0.0))) - lum(scr(SCREEN_UV - vec2(o.x, 0.0)));
		float ly = lum(scr(SCREEN_UV + vec2(0.0, o.y))) - lum(scr(SCREEN_UV - vec2(0.0, o.y)));
		float s = sin((uv.x * 0.8 + uv.y * 1.0 + lc * 0.06) * GW / 1.6 * TAU / 1.3 * 1.0);
		float dark = clamp(0.85 - lc * 1.1, 0.04, 0.8);
		float lines = clamp((s - (1.0 - 2.0 * dark)) * 3.0, 0.0, 1.0);
		vec3 n = normalize(vec3(-lx * 6.0 - frame * 0.0, -ly * 6.0, 1.0));
		float a = ph * TAU;
		vec3 Ld = normalize(vec3(cos(a) * 0.7, sin(a) * 0.7 - 0.2, 0.6));
		float diff = clamp(dot(n, Ld), 0.0, 1.0);
		float spec = pow(clamp(dot(n, normalize(Ld + vec3(0.0, 0.0, 1.0))), 0.0, 1.0), 30.0);
		vec3 metal = vec3(0.86, 0.82, 0.72);
		vec3 ink = base * 0.85 + lc * metal * 0.15;
		vec3 e = ink * (1.0 - lines * 0.45) * (0.8 + 0.3 * diff) + spec * vec3(1.0, 0.92, 0.7) * 0.9 * (0.3 + lines)
			+ band(uv, ph, 0.18) * 0.08;
		col = e;
	} else if (mode == 5) {
		// Frost: ice crystals grown in from every edge over a cold grade and a frosted rim, a cool light band, glints
		vec4 fx = texture(fx_tex, uv);
		float den = fx.r;
		float glow = fx.g / 1.6;
		float haze = pow(clamp((9.0 + fx.b * 7.0 - ed) / 9.0, 0.0, 1.0), 1.5);
		vec3 cold = base * vec3(0.8, 0.9, 1.06) + vec3(0.02, 0.05, 0.1);
		vec3 ice = vec3(0.9, 0.96, 1.0);
		vec3 o = mix(cold, ice, haze * 0.55);
		float sheen = 0.6 + 0.4 * cos(TAU * (uv.x * 0.7 + uv.y * 0.5 - ph));
		o = o * (1.0 - den * 0.85) + ice * den * sheen * 0.95 + glow * vec3(0.5, 0.7, 0.9) * 0.35;
		o += rainbow(fract(uv.x + uv.y + ph)) * den * band(uv, ph, 0.12) * 0.35;
		o += sparkle(uv, 36.0, t, 6.0, 2.0) * smoothstep(0.3, 0.6, den) * 1.4;
		col = o;
	} else if (mode == 6) {
		// Fire A: flames lick in from the sides (taller low down), a charred rim with molten crackle, heat shimmer,
		// an orange-crimson light band and sparks drifting up
		vec4 fx = texture(fx_tex, uv);
		float n1 = fx.r;
		float near = clamp(1.0 - (ed - 4.0) / 16.0, 0.0, 1.0);
		float dx = sin(vg * 1.7 + ph * TAU * 2.0 + n1 * 6.0) * fire_shimmer * near;
		vec3 art = scr(SCREEN_UV + vec2(dx / GW * card_px.x * px.x, 0.0));
		vec3 warm = art * vec3(1.1, 0.88, 0.72) + vec3(0.05, 0.015, 0.0);
		float fl = vnoise(vec2(uv.x * 30.0, (uv.y + fract(ph * fire_speed)) * 30.0));
		float fl2 = vnoise(vec2(uv.x * 40.0, uv.y * 70.0) + 11.0);
		float side = min(ug, GW - ug);
		float reach = fire_reach + fire_reach_var * fl + 5.0 * fl2 - (1.0 - uv.y) * fire_taper;
		float flame = clamp((reach - side) / 7.0, 0.0, 1.0) * clamp(uv.y * 1.6 - 0.1, 0.0, 1.0);
		flame = max(flame, clamp((reach * 0.9 - (GH - vg)) / 6.0, 0.0, 1.0));
		vec3 fcol = flame > 0.75 ? fire_hot : (flame > 0.4 ? fire_mid : fire_cool);
		vec3 o = warm * (1.0 - flame * 0.35) + fcol * pow(flame, 1.2) * 0.85;
		float gap = fx.g * 0.012;
		float crack = clamp(1.0 - gap / 0.0045, 0.0, 1.0);
		float rim = clamp((fire_rim + n1 * 6.0 - ed) / 6.0, 0.0, 1.0);
		float chr = clamp((3.6 + n1 * 3.0 - ed) / 3.0, 0.0, 1.0);
		o = o * (1.0 - (rim * 0.55 + chr * 0.35)) + vec3(0.08, 0.03, 0.02) * chr * 0.35;
		float hue = 0.5 + 0.5 * cos(TAU * (uv.x * 0.8 + uv.y * 0.6 - ph));
		vec3 molten = vec3(1.0, 0.82, 0.35) * hue + vec3(0.95, 0.25, 0.08) * (1.0 - hue);
		float pulse = 0.65 + 0.35 * cos(TAU * (ph * 2.0 + fx.b));
		o += molten * crack * rim * pulse * fire_crackle;
		float bd = band(uv, ph, 0.14);
		float ci = cos(TAU * (uv.x + uv.y + ph));
		vec3 irid = vec3(1.0, 0.45, 0.1) * (0.5 + 0.5 * ci) + vec3(0.85, 0.1, 0.2) * (0.5 - 0.5 * ci);
		o += irid * bd * (0.18 + 0.5 * rim + 0.4 * flame) * fire_band;
		o += sparks(uv, ph, fire_sparks);
		col = o;
	} else if (mode == 7) {
		// Full Art: the hero breaks out of the frame (card_face.gd); a slow pearl sheen
		col = base + vec3(1.0, 0.98, 0.94) * pow(band(uv, ph, 0.16), 1.5) * 0.22 * (1.0 - panel);
	} else if (mode == 8) {
		// Era Alt Art without a baked plate: the art as black-figure pottery (glaze on terracotta)
		float l = lum(base);
		vec3 terr = vec3(0.80, 0.42, 0.2) * (1.0 - 0.18 * abs(uv.y - 0.4));
		float g = smoothstep(0.42, 0.3, l);
		vec3 o = mix(terr, vec3(0.06, 0.04, 0.03), g);
		col = mix(base, o, art_m);
	} else if (mode == 9) {
		// Battle-Scarred: a torn top-right corner, scorched edges, a metallic blood spatter, scratches
		float tx = (uv.x - 0.55) / 0.45;
		float edge_y = 0.22 * (1.0 - tx) + (vnoise(vec2(uv.x * 40.0, 3.0)) - 0.5) * 0.02;
		float torn = step(0.55, uv.x) * smoothstep(edge_y + 0.004, edge_y - 0.004, uv.y);
		float dist_t = (uv.x > 0.55) ? max(0.0, uv.y - edge_y) : 1.0;
		float scorch = clamp(1.0 - dist_t / 0.05, 0.0, 1.0) * (1.0 - torn);
		float e2 = clamp(1.0 - min(min(uv.x, 1.0 - uv.x) * 1.4, min(uv.y, 1.0 - uv.y)) / 0.06, 0.0, 1.0);
		float burn = clamp(scorch + e2 * 0.6, 0.0, 1.0);
		vec3 o = base * (1.0 - burn * 0.85) + vec3(0.35, 0.12, 0.02) * burn * (1.0 - burn) * 1.2;
		float spm = 0.0;
		vec2 cs[3] = vec2[](vec2(0.22, 0.42), vec2(0.78, 0.5), vec2(0.15, 0.85));
		float rs[3] = float[](6.0, 4.0, 3.0);
		for (int i = 0; i < 3; i++) {
			vec2 d = (uv - cs[i]) * vec2(GW, GH);
			float r = length(d);
			float blob = smoothstep(rs[i] * 0.8, rs[i] * 0.6, r + (vnoise(d * 0.6) - 0.5) * 3.0);
			float drops = step(0.93, vnoise(d * 0.9 + float(i) * 17.0)) * smoothstep(rs[i] * 3.2, rs[i], r);
			spm = max(spm, max(blob, drops));
		}
		spm *= art_m;
		o = o * (1.0 - spm * 0.9) + (vec3(0.42, 0.02, 0.03) + band(uv, ph, 0.2) * vec3(0.6, 0.25, 0.2)) * spm * 0.9;
		float sc = 0.0;
		for (int i = 0; i < 7; i++) {
			float fi = float(i);
			vec2 a = vec2(0.1 + 0.8 * hash(vec2(fi, 1.0)), 0.15 + 0.45 * hash(vec2(fi, 2.0))) * vec2(GW, GH);
			float an = -0.2 - 0.4 * hash(vec2(fi, 3.0));
			vec2 dir = vec2(cos(an), sin(an));
			float len = 8.0 + 12.0 * hash(vec2(fi, 4.0));
			vec2 p = vec2(ug, vg) - a;
			float along = dot(p, dir);
			float off = abs(dot(p, vec2(-dir.y, dir.x)));
			sc = max(sc, step(0.0, along) * step(along, len) * smoothstep(0.35, 0.1, off));
		}
		o = o * (1.0 - sc * 0.5 * art_m) + sc * 0.35 * art_m;
		col = mix(o, vec3(0.09, 0.075, 0.07) * (0.8 + 0.4 * vnoise(uv * 80.0)), torn);
		keep_panel = 1.0 - torn;
	} else if (mode == 10) {
		// Rainbow: the whole card in a shifting rainbow foil, a light band, sparkles
		float l = (base.r + base.g + base.b) / 3.0;
		vec3 rb = 0.3 + 0.8 * rainbow(fract(uv.x * 0.9 + uv.y * 0.65 + l * 0.4 + ph));
		float val = max(base.r, max(base.g, base.b));
		vec3 tinted = rb / max(max(rb.r, max(rb.g, rb.b)), 1e-3) * val;
		col = base * 0.4 + tinted * 0.6 + 0.1 * (1.0 - base) + band(uv, ph, 0.12) * 0.3 + sparkle(uv, 44.0, t, 8.0, 1.0) * 0.8;
	} else if (mode == 11) {
		// Starfield: the sky becomes a nebula full of stars; stars sparkle over the whole art
		float s = has_sky ? texture(sky_tex, uv).r : smoothstep(0.36, 0.18, uv.y) * 0.9;
		s *= art_m;
		float neb = vnoise(uv * vec2(30.0, 40.0)) * 0.6 + vnoise(uv * vec2(9.0, 12.0)) * 0.4;
		vec3 nebc = vec3(0.25 + 0.5 * neb, 0.1 + 0.2 * (1.0 - neb), 0.45 + 0.4 * neb) * (0.35 + 0.65 * (1.0 - uv.y));
		vec3 bg = nebc * 0.75 + sparkle(uv, 90.0, t, 11.0, 0.7) + sparkle(uv, 55.0, t * 0.7, 12.0, 0.5) * 0.6;
		vec3 o = base * (1.0 - s) * mix(vec3(1.0), vec3(0.8, 0.82, 1.0), art_m) + bg * s;
		o += (sparkle(uv, 36.0, t, 5.0, 1.2) * 0.7 + rainbow(uv.x - uv.y + ph) * band(uv, ph, 0.1) * 0.25) * art_m;
		col = o;
	} else if (mode == 12) {
		// Gold: the art gilded (a five-stop gold ramp), a bright sweep and sparkles
		float l = pow(clamp((lum(base) - 0.06) / 0.85, 0.0, 1.0), 0.9);
		float x = l * 4.0;
		vec3 s0 = vec3(30.0, 16.0, 4.0) / 255.0;
		vec3 s1 = vec3(110.0, 66.0, 16.0) / 255.0;
		vec3 s2 = vec3(205.0, 150.0, 52.0) / 255.0;
		vec3 s3 = vec3(255.0, 224.0, 140.0) / 255.0;
		vec3 s4 = vec3(255.0, 250.0, 225.0) / 255.0;
		vec3 g = x < 1.0 ? mix(s0, s1, x) : (x < 2.0 ? mix(s1, s2, x - 1.0) : (x < 3.0 ? mix(s2, s3, x - 2.0) : mix(s3, s4, x - 3.0)));
		vec3 o = mix(base, g, art_m);
		o += pow(band(uv, ph, 0.1), 1.5) * 0.5 * vec3(1.0, 0.9, 0.6) + sparkle(uv, 40.0, t, 9.0, 1.1) * 0.7;
		col = o;
	}
	col = mix(base, col, strength);
	col = mix(col, base, panel * keep_panel);
	// the card's rounded corners (radius 7 units): nothing outside them
	vec2 q = abs(vec2(ug, vg) - vec2(GW, GH) * 0.5) - (vec2(GW, GH) * 0.5 - 7.0);
	float sd = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 7.0;
	alpha *= clamp(0.5 - sd * card_px.x / GW, 0.0, 1.0);
	COLOR = vec4(clamp(col, 0.0, 1.0), alpha);
}
