shader_type spatial;
render_mode unshaded, cull_back;
// A 3D trading card (scripts/deck/card3d/card3d.gd). One mesh: the front (COLOR.r), the edge (COLOR.g; UV.x = distance
// round the outline 0..1, UV.y = front 0 to back 1), its bevelled rims (COLOR.g and .b) and the back (COLOR.b). The front is the card's existing face (CardFace /
// DeckCardView) baked once into face_tex without its finish pass; the foil is redone here, lit by the real light and
// view angle instead of a timer: the 2D finish's phase "ph" becomes where the light's reflection falls on the card.
// foil: 0 none (gloss only), 1 Holo (card_face.gdshader mode 1), 2 Gold (mode 12), 3 the Standard plate's soft sheen.

uniform sampler2D face_tex : source_color, filter_linear_mipmap;
uniform sampler2D back_tex : source_color, filter_linear_mipmap;
uniform sampler2D mask_tex : filter_linear_mipmap;      // R: rules panel, G: frame ring (assets/gen/honours/mask_<tier>.png)
uniform bool has_mask = false;
uniform int foil = 0;
uniform float seed = 0.0;
uniform vec3 light_dir = vec3(-0.4, 0.6, 0.7);   // world space, toward the light
uniform int edge = 0;          // 0 layered card stock, 1 brushed bronze, 2 engraved gilt, 3 polished gold, 4 molten gold
// the card's rarity (data/world.json rarity_colors, the pack ladder's colours): the thick edge is card stock dyed in it;
// an honour's metal shows as bands at the front and back of the edge and on the bevelled rims
uniform vec3 rar_col : source_color = vec3(0.59, 0.6, 0.64);
uniform sampler2D spot_tex : source_color, filter_linear;  // Standard: the window's spotlight (window-sized)
uniform sampler2D fig_tex : source_color, filter_linear;   // Standard: the posed figure (window-sized)
uniform vec4 win_rect = vec4(0.075, 0.149, 0.85, 0.458);  // Standard: the window in uv (x, y, w, h)
uniform bool has_layers = false;
uniform sampler2D art_tex : source_color, filter_linear;   // the battle art (the window's picture)
uniform sampler2D depth_tex : filter_linear;             // its depth map: 0 nearest, 1 sky
uniform bool has_depth = false;
// the live diorama (scripts/deck/card3d/card_diorama.gd): the scene rendered through the window from the viewer's eye, the
// card face's size (in place of the art and its depth march); cut_tex is then its hero alone
uniform sampler2D dio_tex : source_color, filter_linear;
uniform bool has_dio = false;
uniform float near_d = 0.035;                     // world units the nearest thing sits behind the card's surface
uniform float far_d = 0.38;                      // ... and the sky
uniform float bevel = 1.0;
// the hero cut out of the battle art (<troop>_cut.png), standing proud of the window: drawn pop units in front of the
// card's surface (it slides against the frame the other way from the picture), casting its shadow into the scene
uniform sampler2D cut_tex : source_color, filter_linear;
uniform bool has_cut = false;
uniform float pop = 0.03;
// the Standard window: how far back its back wall, its spotlight and its figure sit (world units; the figure < 0 is
// in front of the plate)
uniform float std_wall = 0.08;
uniform float std_spot = 0.17;
uniform float std_fig = -0.03;
uniform float rim = 4.0;                         // card units of surface round the opening
uniform float slope = 10.0;                      // card units the wall takes to reach the picture's depth
uniform float open_b = 999.0;                    // the opening's bottom edge (card units from the top; 999: the panel's)
uniform float dio_d = 0.26;                      // the diorama: how deep its window sits behind the face (world units)
uniform vec3 glow_col : source_color = vec3(1.0, 0.78, 0.3);

const float GW = 120.0;
const float GH = 168.0;

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}
vec3 rainbow(float h) { return 0.5 + 0.5 * cos(TAU * (h + vec3(0.0, 0.33, 0.67))); }
float band(vec2 uv, float ph, float w) {
	float d = uv.x * 0.8 + uv.y * 0.6 - (ph * 2.4 - 0.4);
	return clamp(1.0 - abs(d) / w, 0.0, 1.0);
}
float lozenge(vec2 uv, float n) {
	float a = abs(fract(uv.x * n + uv.y * n) - 0.5) + abs(fract(uv.x * n - uv.y * n) - 0.5);
	return clamp((0.3 - a) * 8.0, 0.0, 1.0);
}
float sparkle(vec2 uv, float density, float t, float sd, float size) {
	vec2 g = vec2(density, density * GH / GW);
	vec2 p = uv * g;
	vec2 id = floor(p);
	vec2 c = vec2(hash(id + sd), hash(id + sd + 7.1)) * 0.8 + 0.1;
	vec2 d = (fract(p) - c) / g * vec2(GW, GH);
	float tw = pow(0.5 + 0.5 * sin(t * 2.5 + hash(id + sd + 3.3) * 40.0), 6.0);
	float star = max(0.0, 1.0 - length(d) / (0.45 * size)) + max(0.0, 1.0 - abs(d.x) * 4.0 / size) * max(0.0, 1.0 - abs(d.y) / (1.6 * size)) * 0.6
		+ max(0.0, 1.0 - abs(d.y) * 4.0 / size) * max(0.0, 1.0 - abs(d.x) / (1.6 * size)) * 0.6;
	return clamp(star, 0.0, 1.0) * tw * step(0.78, hash(id + sd + 9.9));
}
// the card's surface round the window: the rules panel (mask R) and a thin rim inside the card's edge (rim units, wider
// than the tier frame's ring so the picture fills more of the card), softened by lod (a wider ramp)
float solid(vec2 uv, float lod) {
	float pnl = textureLod(mask_tex, clamp(uv, 0.0, 1.0), lod).r;
	vec2 q = abs(vec2(uv.x * GW, uv.y * GH) - vec2(GW, GH) * 0.5) - (vec2(GW, GH) * 0.5 - rim - 4.0);
	float sd = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 4.0;
	float w = 0.4 + lod * 1.6;
	return max(max(pnl, smoothstep(-w, 0.0, sd)), smoothstep(open_b - w, open_b, uv.y * GH));
}
float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 w = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), w.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), w.x), w.y);
}
// 0 outside the unit square, 1 inside, with a soft edge of width s
float inbox(vec2 q, float s) {
	vec2 d = min(q, 1.0 - q);
	return smoothstep(0.0, s, min(d.x, d.y));
}
float lum(vec3 c) { return dot(c, vec3(0.3, 0.55, 0.15)); }
vec3 gold_ramp(float l) {
	float x = l * 4.0;
	vec3 s0 = vec3(30.0, 16.0, 4.0) / 255.0;
	vec3 s1 = vec3(110.0, 66.0, 16.0) / 255.0;
	vec3 s2 = vec3(205.0, 150.0, 52.0) / 255.0;
	vec3 s3 = vec3(255.0, 224.0, 140.0) / 255.0;
	vec3 s4 = vec3(255.0, 250.0, 225.0) / 255.0;
	return x < 1.0 ? mix(s0, s1, x) : (x < 2.0 ? mix(s1, s2, x - 1.0) : (x < 3.0 ? mix(s2, s3, x - 2.0) : mix(s3, s4, x - 3.0)));
}

void fragment() {
	vec3 L = normalize((VIEW_MATRIX * vec4(normalize(light_dir), 0.0)).xyz);
	vec3 V = VIEW;
	vec3 N = normalize(NORMAL);
	vec3 H = normalize(L + V);
	// the card's own axes in view space: where the reflection sits on the card drives the foil
	vec3 T = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(1.0, 0.0, 0.0, 0.0)).xyz);
	vec3 B = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	vec2 h2 = vec2(dot(H, T), dot(H, B));
	float diff = clamp(dot(N, L), 0.0, 1.0);
	float spec = pow(clamp(dot(N, H), 0.0, 1.0), 80.0);
	vec3 col;
	if (COLOR.r > 0.5) {
		vec2 uv = UV;
		vec4 f = texture(face_tex, uv);
		vec3 base = mix(vec3(0.08, 0.07, 0.07), f.rgb, f.a);
		vec4 mk = has_mask ? texture(mask_tex, uv) : vec4(0.0);
		float art_m = (1.0 - mk.r) * (1.0 - mk.g);
		if (has_depth) {
			// the window: march the view ray down into the card until it meets the picture (its depth map) or the
			// wall under the frame; the face (premultiplied: frame, panel, text) stays on the surface
			vec3 Vt = vec3(dot(V, T), -dot(V, B), max(dot(V, N), 0.15));
			vec2 dir = -Vt.xy / Vt.z / vec2(1.2, 1.68);
			dir *= has_dio ? 1.0 : min(1.0, 0.4 / max(length(dir), 1e-4));   // (a steep tilt reads deep without smearing the picture)
			const int STEPS = 40;
			float stp = far_d / float(STEPS);
			float hd = 0.0;
			float prev_gap = near_d;
			vec2 p = uv;
			float wall = 0.0;
			for (int i = 0; i < (has_dio ? 0 : STEPS); i++) {
				float nh = hd + stp;
				vec2 np = uv + dir * nh;
				// the picture's depth, and the wall: a slope from the surface down to the picture over `slope` units
				float sd = has_dio ? dio_d : mix(near_d, far_d, pow(texture(depth_tex, np).r, 0.8));
				float wd = (1.0 - solid(np, slope / 1.6)) * far_d * 1.6;
				float gap = min(sd, wd) - nh;
				if (gap <= 0.0) {
					float k = prev_gap / max(prev_gap - gap, 1e-4);
					hd = hd + stp * k;
					p = uv + dir * hd;
					wall = smoothstep(0.0, 0.1, sd - wd);
					break;
				}
				prev_gap = gap;
				hd = nh;
				p = np;
			}
			vec3 pic = has_dio ? texture(dio_tex, clamp(p, 0.0, 1.0)).rgb : texture(art_tex, clamp(p, 0.0, 1.0)).rgb;
			if (has_dio) {
				// the scene's grade: deeper mids and more contrast and colour (no washed-out haze)
				pic = pow(clamp(pic, 0.0, 1.0), vec3(1.22));
				pic = clamp((pic - 0.42) * 1.2 + 0.42, 0.0, 1.0);
				pic = clamp(mix(vec3(lum(pic)), pic, 1.18), 0.0, 1.0);
			}
			// the frame's shadow on the picture (toward the light) and a soft occlusion round the opening
			vec3 Lt = vec3(dot(L, T), -dot(L, B), max(dot(L, N), 0.2));
			float sh = solid(p + Lt.xy / Lt.z / vec2(1.2, 1.68) * hd, 1.5);
			float ao = solid(p, 4.0);
			pic *= (1.0 - (has_dio ? 0.0 : 0.7) * smoothstep(0.2, 0.8, sh)) * (1.0 - (has_dio ? 0.0 : 0.6) * smoothstep(0.05, 0.6, ao)) * (1.0 - (has_dio ? 0.0 : 0.35) * hd / far_d);
			if (has_cut && !has_dio) {
				// the hero stands in front: where the picture shows the hero itself, it reads as the hero's shadow
				pic *= 1.0 - 0.55 * texture(cut_tex, clamp(p + Lt.xy / Lt.z / vec2(1.2, 1.68) * pop, 0.0, 1.0)).a;
			}
			// the wall: the frame's own colour, darker the deeper it goes
			// (a dark lacquered slope, lit by its own normal: the slope's gradient)
			vec2 ow = vec2(3.0 / GW, 3.0 / GH);
			float wx = solid(p + vec2(ow.x, 0.0), slope / 1.6) - solid(p - vec2(ow.x, 0.0), slope / 1.6);
			float wy = solid(p + vec2(0.0, ow.y), slope / 1.6) - solid(p - vec2(0.0, ow.y), slope / 1.6);
			vec3 wn = normalize(N * 0.6 - T * wx * 2.0 + B * wy * 2.0);
			vec3 wc = vec3(0.24, 0.22, 0.2) * (0.35 + 0.9 * clamp(dot(wn, L), 0.0, 1.0)) + vec3(1.0, 0.95, 0.85) * pow(clamp(dot(wn, H), 0.0, 1.0), 30.0) * 0.25;
			pic = mix(pic, mix(pic * 0.5, wc, 0.6), wall * 0.85);   // (the picture's light still reaches the slope)
			if (has_dio) {
				// the diorama's box: thick, light card stock lit by its own slope (no dark ring round the opening)
				vec3 dp = texture(dio_tex, clamp(p, 0.0, 1.0)).rgb;
				vec3 wl = vec3(0.8, 0.75, 0.66) * (0.8 + 0.4 * clamp(dot(wn, L), 0.0, 1.0)) + vec3(1.0, 0.96, 0.88) * pow(clamp(dot(wn, H), 0.0, 1.0), 24.0) * 0.3;
				wl = max(wl, dp);   // (never darker than the scene beside it)
				pic = mix(dp, wl, smoothstep(0.0, 0.6, wall));
			}
			base = pic * (1.0 - f.a) + f.rgb;
			art_m = (1.0 - f.a) * (1.0 - wall);
			// the bevel: the frame slopes down into the opening (the blurred face alpha is its height)
			float e = solid(uv, 3.5);
			vec2 o = vec2(4.0 / 240.0, 4.0 / 336.0);
			float gx = solid(uv + vec2(o.x, 0.0), 3.5) - solid(uv - vec2(o.x, 0.0), 3.5);
			float gy = solid(uv + vec2(0.0, o.y), 3.5) - solid(uv - vec2(0.0, o.y), 3.5);
			float bz = solid(uv, 0.0) * smoothstep(1.0, 0.75, e);
			vec3 bn = normalize(N - T * gx * 7.0 * bevel + B * gy * 7.0 * bevel);
			float lb = clamp(dot(bn, L), 0.0, 1.0) - clamp(dot(N, L), 0.0, 1.0);
			base += bz * (base * (has_dio ? max(lb, 0.0) : lb) * 1.6 + vec3(1.0, 0.95, 0.85) * pow(clamp(dot(bn, H), 0.0, 1.0), 40.0) * 0.6);
			if (has_cut) {
				// the hero, pop units in front of the surface: it slides the other way, over the frame (never over the
				// rules panel, so the text stays clear), its shadow falling on the frame behind it
				vec2 cp = has_dio ? uv : uv - dir * min(1.0, 2.5 / max(length(dir), 1e-4)) * pop;
				vec4 cg = texture(cut_tex, clamp(cp, 0.0, 1.0)) * inbox(cp, 0.002);
				float keep = 1.0 - smoothstep(0.2, 0.6, mk.r);
				float csh = texture(cut_tex, clamp(cp + Lt.xy / Lt.z / vec2(1.2, 1.68) * pop * 1.5, 0.0, 1.0)).a * keep;
				if (has_dio) {
					// the live hero: inside the opening the scene already has it (behind whatever stands in front of it);
					// over the frame it breaks out, its shadow on the frame
					float fr = solid(uv, 0.5);
					cg *= fr;
					csh *= fr;
				}
				base *= 1.0 - 0.45 * csh * (1.0 - cg.a);
				vec3 Ltt = vec3(dot(L, T), -dot(L, B), 0.0);
				float behind = texture(cut_tex, clamp(cp + normalize(Ltt.xy + vec2(1e-4)) * vec2(0.01, 0.007), 0.0, 1.0)).a;
				vec3 hero = cg.rgb + vec3(1.0, 0.92, 0.75) * clamp(cg.a - behind, 0.0, 1.0) * 0.8;
				base = mix(base, hero, cg.a * keep);
				art_m = max(art_m, cg.a * keep);
			}
			if (has_dio) {
				// a glint on the window's glass and on the frame's metal as the card turns
				float gl = 1.0 - solid(uv, 0.5);
				base += vec3(1.0, 0.98, 0.95) * (gl * pow(clamp(dot(N, H), 0.0, 1.0), 400.0) * 0.7 + gl * band(uv, 0.5 + h2.x * 1.1 - h2.y * 0.8, 0.05) * 0.06);
				base += mk.g * vec3(1.0, 0.95, 0.85) * pow(clamp(dot(N, H), 0.0, 1.0), 50.0) * 0.35;
			}
		}
		if (has_layers) {
			// the Standard window: the spotlight far back, the figure nearer, both sliding with the view (and a slow
			// idle drift), the figure rim-lit from the light's side; the plate (the baked face) stays on the surface
			vec3 Vt = vec3(dot(V, T), -dot(V, B), max(dot(V, N), 0.25));
			vec2 sh_ = -Vt.xy / Vt.z / vec2(1.2, 1.68);
			sh_ *= min(1.0, 2.2 / max(length(sh_), 1e-4));   // (no tearing at the steepest tilt)
			vec2 drift = vec2(sin(TIME * 0.8), cos(TIME * 0.55)) * 0.005;
			vec2 wuv = (uv - win_rect.xy) / win_rect.zw;
			// the back wall: where the view ray meets the window's floor; outside the opening there it hits the walls
			vec2 bu = (uv + sh_ * std_wall - win_rect.xy) / win_rect.zw;
			float open_ = inbox(bu, 0.03);
			// the spotlight far back (sampled zoomed in a little, so its edge never comes into view)
			vec2 su = (uv + sh_ * std_spot - win_rect.xy) / win_rect.zw;
			vec3 pic = texture(spot_tex, clamp((su - 0.5) / 1.3 + 0.5, 0.0, 1.0)).rgb;
			// the walls: the plate's dark stock, lit by which side faces the light, darker deeper in
			vec3 Lt = vec3(dot(L, T), -dot(L, B), 0.0);
			vec2 side = (bu - clamp(bu, 0.0, 1.0));
			float lit_w = clamp(0.5 - dot(normalize(side + vec2(1e-5)), normalize(Lt.xy + vec2(1e-4))) * 0.5, 0.0, 1.0);
			vec3 wc = vec3(0.09, 0.09, 0.11) * (0.5 + 1.2 * lit_w);
			pic = mix(pic * (0.55 + 0.45 * inbox(wuv, 0.12)), wc, 1.0 - open_);
			// the figure, proud of the plate: in front of the surface (std_fig < 0) it slides the other way and may
			// step over the window's lip, never onto the text (the window and a lip's width round it)
			vec2 fu = (uv + sh_ * std_fig + drift - win_rect.xy) / win_rect.zw;
			vec4 fg = texture(fig_tex, clamp(fu, 0.0, 1.0)) * inbox(fu, 0.004);
			float room = inbox((wuv - 0.5) / vec2(1.08, 1.06) + 0.5, 0.01);
			fg.a *= room;
			// its shadow on the floor and the plate behind it, thrown away from the light
			vec2 lo = normalize(Lt.xy + vec2(1e-4)) * vec2(0.012, 0.016);
			float fsh = texture(fig_tex, clamp(fu + lo * 2.5, 0.0, 1.0)).a * inbox(fu + lo * 2.5, 0.004) * room;
			pic *= 1.0 - 0.5 * fsh;
			base = pic * (1.0 - f.a) + f.rgb * (1.0 - 0.45 * fsh * f.a);
			float behind = texture(fig_tex, clamp(fu + lo, 0.0, 1.0)).a;
			float rimc = clamp(fg.a - behind, 0.0, 1.0) * fg.a;
			base = mix(base, fg.rgb, fg.a) + vec3(1.0, 0.9, 0.7) * rimc * 0.9;
			art_m = f.a * (1.0 - fg.a);   // the sheen runs on the plate
		}
		float t = TIME + seed * 4.0;
		// the light's reflection point on the card (0..1 across it), plus a slow drift so a still card still lives
		float ph = 0.5 + h2.x * 1.1 - h2.y * 0.8 + 0.04 * sin(t * 0.7);
		col = base;
		if (foil == 1) {
			float l = lum(base);
			float k = (0.12 + 0.5 * band(uv, ph, 0.22) + 0.16 * lozenge(uv, 14.0)) * (0.4 + 0.6 * l) * (has_dio ? 0.4 : 1.0);
			// diffraction: the hue follows the viewing angle along the card
			float hue = uv.x * 0.9 + uv.y * 0.7 + ph + dot(V, T) * 0.8;
			col = base + (rainbow(hue) * k * 0.8 + sparkle(uv, 40.0, t, 1.0, 1.0) * 0.6 * (0.3 + band(uv, ph, 0.35))) * art_m;
			col += rainbow(hue + 0.3) * band(uv, ph, 0.25) * mk.g * 0.35;   // a touch on the frame too
		} else if (foil == 2) {
			float l = pow(clamp((lum(base) - 0.06) / 0.85, 0.0, 1.0), 0.9);
			col = mix(base, gold_ramp(l) * (0.75 + 0.5 * band(uv, ph, 0.4)), art_m);
			col += pow(band(uv, ph, 0.1), 1.5) * 0.5 * vec3(1.0, 0.9, 0.6) + sparkle(uv, 40.0, t, 9.0, 1.1) * 0.7 * (0.3 + band(uv, ph, 0.4));
		}
		if (foil == 3) {
			// the Standard plate: a soft sweep and sheen as the card turns (plainer than any honour)
			col = base + (vec3(1.0, 0.97, 0.9) * band(uv, ph, 0.3) * 0.12 + rainbow(uv.y + ph) * band(uv, ph, 0.2) * 0.03) * art_m;
		}
		// the laminate: a soft gloss where the light reflects
		col += vec3(1.0, 0.97, 0.9) * spec * 0.35;
		if (edge == 4) {
			// Immortal: a glow creeping round the inside of the border
			vec2 q = abs(vec2(uv.x * GW, uv.y * GH) - vec2(GW, GH) * 0.5) - (vec2(GW, GH) * 0.5 - 7.0);
			float sd = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 7.0;
			float ang = atan(uv.y - 0.5, uv.x - 0.5) / TAU;
			float pulse = 0.55 + 0.45 * sin(TAU * (ang * 3.0 - TIME * 0.5));
			col += glow_col * smoothstep(-3.0, 0.0, sd) * pulse * 0.9;
		}
	} else if (COLOR.g > 0.5) {
		// the edge (and, COLOR.b, the bevelled rims): a material per tier, lit by its own normal
		float s_ = UV.x;
		float t_ = UV.y;
		float rimb = COLOR.b;
		float sp = pow(clamp(dot(N, H), 0.0, 1.0), 40.0);
		// the rarity: dyed card stock, plies across the thickness, a satin sheen
		float ply = 0.86 + 0.14 * step(0.5, fract(t_ * 7.0)) + 0.05 * (hash(vec2(floor(s_ * 600.0), floor(t_ * 7.0))) - 0.5);
		vec3 dyed = rar_col * ply * (0.4 + 0.8 * diff) + mix(rar_col, vec3(1.0), 0.6) * sp * 0.45;
		if (edge == 0) {
			// dark layered card stock: plies across the thickness, a pewter rim
			float ply = 0.8 + 0.2 * step(0.5, fract(t_ * 7.0)) + 0.06 * (hash(vec2(floor(s_ * 600.0), floor(t_ * 7.0))) - 0.5);
			col = vec3(0.21, 0.21, 0.23) * ply * (0.35 + 0.8 * diff) + vec3(0.9, 0.92, 1.0) * sp * 0.35;
			// a Standard card: the whole edge in its rarity, the rims a light tone of it
			col = mix(dyed, mix(rar_col, vec3(1.0), 0.3) * (0.45 + 0.7 * diff) + sp * 0.7, rimb);
		} else if (edge == 1) {
			// brushed bronze: fine streaks along the edge, a streaked highlight
			float br = 0.85 + 0.3 * hash(vec2(floor(t_ * 90.0), floor(s_ * 6.0)));
			col = vec3(0.62, 0.37, 0.19) * br * (0.35 + 0.8 * diff) + vec3(1.0, 0.78, 0.55) * sp * br * 0.9;
			col += rimb * (vec3(1.0, 0.8, 0.55) * sp * 0.8 + vec3(0.12, 0.07, 0.03));
		} else {
			float g = clamp(0.25 + 0.6 * diff + 0.4 * pow(clamp(dot(N, H), 0.0, 1.0), 12.0), 0.0, 1.0);
			col = gold_ramp(g) + vec3(1.0, 0.95, 0.8) * spec * 1.5;
			if (edge == 2) {
				// gilt with an engraved rope running round the edge between two ruled lines
				float rope = smoothstep(0.3, 0.45, abs(fract(s_ * 220.0 + t_ * 1.6) - 0.5)) * step(0.2, t_) * step(t_, 0.8);
				float rules = smoothstep(0.03, 0.0, abs(t_ - 0.16)) + smoothstep(0.03, 0.0, abs(t_ - 0.84));
				col *= 1.0 - 0.55 * max(rope, rules) * (1.0 - rimb);
			} else if (edge == 3) {
				// polished gold: a mirror-hard highlight and a light running round the edge
				col += vec3(1.0, 0.97, 0.85) * pow(clamp(dot(N, H), 0.0, 1.0), 120.0) * 2.0;
				float run = fract(s_ * 2.0 - TIME * 0.3);
				col += vec3(1.0, 0.95, 0.8) * exp(-pow((run - 0.5) * 14.0, 2.0)) * 0.9;
			} else {
				// molten gold: ember cracks glowing through, flowing slowly, and a pulse running round
				float nz = vnoise(vec2(s_ * 300.0, t_ * 4.0 + TIME * 0.7)) * 0.65 + vnoise(vec2(s_ * 900.0, t_ * 9.0 - TIME * 1.1)) * 0.35;
				float crack = smoothstep(0.52, 0.7, nz);
				col = col * (1.0 - 0.45 * crack) + glow_col * crack * (1.4 + 0.6 * sin(TIME * 3.0 + s_ * 40.0));
				float run = fract(s_ * 4.0 - TIME * 0.35);
				col += glow_col * pow(1.0 - abs(run - 0.5) * 2.0, 6.0) * 1.2;
			}
			col += rimb * vec3(1.0, 0.95, 0.8) * pow(clamp(dot(N, H), 0.0, 1.0), 60.0) * 1.2;
		}
		if (edge > 0) {
			// an honour: the rarity's dyed core between two bands of the tier's metal (front and back)
			float core = smoothstep(0.08, 0.12, t_) * smoothstep(0.92, 0.88, t_) * (1.0 - rimb);
			vec3 metal = col;
			col = mix(metal, dyed, core);
			if (edge == 3) {
				float run = fract(s_ * 2.0 - TIME * 0.3);
				col += vec3(1.0, 0.95, 0.8) * exp(-pow((run - 0.5) * 14.0, 2.0)) * 0.45 * core;
			} else if (edge == 4) {
				float run = fract(s_ * 4.0 - TIME * 0.35);
				col += glow_col * pow(1.0 - abs(run - 0.5) * 2.0, 6.0) * 0.6 * core;
			}
		}
	} else {
		vec4 b = texture(back_tex, UV);
		col = mix(vec3(0.1, 0.09, 0.09), b.rgb, b.a) * (0.55 + 0.45 * diff) + spec * 0.25;
	}
	ALBEDO = clamp(col, 0.0, 1.5);
}
