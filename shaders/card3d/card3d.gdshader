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
uniform sampler2D spot_tex : source_color, filter_linear;  // Standard: the spotlight (fills the card)
uniform sampler2D fig_tex : source_color, filter_linear;   // Standard: the posed figure (in win_rect)
uniform vec4 win_rect = vec4(-0.05, 0.083, 1.1, 0.593);  // Standard: where the figure stands, in uv (x, y, w, h)
uniform bool has_layers = false;
uniform sampler2D art_tex : source_color, filter_linear;   // the battle art (the window's picture)
uniform sampler2D depth_tex : filter_linear;             // its depth map: 0 nearest, 1 sky
uniform bool has_depth = false;
uniform float near_d = 0.035;                     // world units the nearest thing sits behind the card's surface
uniform float far_d = 0.42;                      // ... and the sky
uniform float zoom = 1.2;                        // the scene is this much bigger than the face (it runs on past the edge)
// the hero cut out of the battle art (<troop>_cut.png), standing proud of the face: drawn pop units in front of the
// card's surface (it slides the other way from the picture), casting its shadow into the scene
uniform sampler2D cut_tex : source_color, filter_linear;
uniform bool has_cut = false;
uniform float pop = 0.03;
// the Standard card: how far back its spotlight and its figure sit (world units, behind the surface)
uniform float std_spot = 0.3;
uniform float std_fig = 0.07;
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
// the scene behind the face, in the card's uv: sampled zoomed in (zoom), mirrored past its edges, so a steep tilt
// shows more of it instead of a smear
vec2 room(vec2 q) {
	q = 0.5 + (q - 0.5) / zoom;
	return 1.0 - abs(1.0 - mod(q, 2.0));
}
// the signed distance (card units, < 0 inside) to the card's rounded outline
float card_sd(vec2 uv) {
	vec2 q = abs(vec2(uv.x * GW, uv.y * GH) - vec2(GW, GH) * 0.5) - (vec2(GW, GH) * 0.5 - 7.0);
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 7.0;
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
			// no window: the card's face IS the way in. The view ray is marched down into the card until it meets the
			// picture (its depth map); the picture is sampled zoomed (room) so the scene runs on past the card's edge
			// as it tilts. Only the face's own marks (the tier tag, the text left on it) stay on the surface
			vec3 Vt = vec3(dot(V, T), -dot(V, B), max(dot(V, N), 0.15));
			vec2 dir = -Vt.xy / Vt.z / vec2(1.2, 1.68);
			dir *= min(1.0, 0.45 / max(length(dir), 1e-4));   // (a steep tilt reads deep without smearing the picture)
			const int STEPS = 40;
			float stp = far_d / float(STEPS);
			float hd = 0.0;
			float prev_gap = near_d;
			vec2 p = uv;
			for (int i = 0; i < STEPS; i++) {
				float nh = hd + stp;
				vec2 np = uv + dir * nh;
				float gap = mix(near_d, far_d, pow(texture(depth_tex, room(np)).r, 0.8)) - nh;
				if (gap <= 0.0) {
					hd = hd + stp * prev_gap / max(prev_gap - gap, 1e-4);
					p = uv + dir * hd;
					break;
				}
				prev_gap = gap;
				hd = nh;
				p = np;
			}
			vec3 pic = texture(art_tex, room(p)).rgb;
			vec3 Lt = vec3(dot(L, T), -dot(L, B), max(dot(L, N), 0.2));
			pic *= 1.0 - 0.3 * hd / far_d;   // (the far scene a little dimmer)
			if (has_cut) {
				// the hero stands in front: where the picture shows the hero itself, it reads as the hero's shadow
				pic *= 1.0 - 0.55 * texture(cut_tex, room(p + Lt.xy / Lt.z / vec2(1.2, 1.68) * pop)).a;
			}
			// the scene's floor darkens toward the bottom, under the stats (part of the scene: it moves with it)
			pic *= 1.0 - 0.4 * smoothstep(0.7, 1.0, p.y);
			base = pic * (1.0 - f.a) + f.rgb;
			art_m = 1.0 - f.a;
			if (has_cut) {
				// the hero, pop units in front of the surface: it slides the other way (never over the rules glass)
				vec2 cp = uv - dir * min(1.0, 2.5 / max(length(dir), 1e-4)) * pop;
				vec4 cg = texture(cut_tex, room(cp));
				float keep = 1.0 - smoothstep(0.2, 0.6, mk.r);
				float csh = texture(cut_tex, room(cp + Lt.xy / Lt.z / vec2(1.2, 1.68) * pop * 1.5)).a * keep;
				base *= 1.0 - 0.45 * csh * (1.0 - cg.a);
				vec3 Ltt = vec3(dot(L, T), -dot(L, B), 0.0);
				float behind = texture(cut_tex, room(cp + normalize(Ltt.xy + vec2(1e-4)) * vec2(0.01, 0.007))).a;
				vec3 hero = cg.rgb + vec3(1.0, 0.92, 0.75) * clamp(cg.a - behind, 0.0, 1.0) * 0.8;
				base = mix(base, hero, cg.a * keep);
				art_m = max(art_m, cg.a * keep);
			}
			// the card's edge: a soft shadow just inside it, wider where the scene behind sits deeper (no frame)
			base *= 1.0 - 0.5 * smoothstep(-(1.5 + 6.0 * hd / far_d), 0.0, card_sd(uv));
		}
		if (has_layers) {
			// the Standard card: no plate, no window. The spotlight fills the card far back, the posed figure stands
			// nearer (std_fig behind the surface), both sliding with the view (and a slow idle drift), the figure
			// rim-lit from the light's side
			vec3 Vt = vec3(dot(V, T), -dot(V, B), max(dot(V, N), 0.25));
			vec2 sh_ = -Vt.xy / Vt.z / vec2(1.2, 1.68);
			sh_ *= min(1.0, 2.2 / max(length(sh_), 1e-4));   // (no tearing at the steepest tilt)
			vec2 drift = vec2(sin(TIME * 0.8), cos(TIME * 0.55)) * 0.005;
			vec2 su = uv + sh_ * std_spot;
			vec3 pic = texture(spot_tex, room(su)).rgb;
			pic *= 1.0 - 0.45 * smoothstep(0.62, 1.0, su.y);   // the floor of the room darkens toward the front
			vec2 fu = (uv + sh_ * std_fig + drift - win_rect.xy) / win_rect.zw;
			vec4 fg = texture(fig_tex, clamp(fu, 0.0, 1.0)) * inbox(fu, 0.004);
			// its shadow on the back of the room, thrown away from the light
			vec3 Lt = vec3(dot(L, T), -dot(L, B), 0.0);
			vec2 lo = normalize(Lt.xy + vec2(1e-4)) * vec2(0.012, 0.016);
			pic *= 1.0 - 0.4 * texture(fig_tex, clamp(fu + lo * 2.5, 0.0, 1.0)).a * inbox(fu + lo * 2.5, 0.004);
			float behind = texture(fig_tex, clamp(fu + lo, 0.0, 1.0)).a;
			float rimc = clamp(fg.a - behind, 0.0, 1.0) * fg.a;
			pic = mix(pic, fg.rgb, fg.a) + vec3(1.0, 0.9, 0.7) * rimc * 0.9;
			pic *= 1.0 - 0.5 * smoothstep(-6.0, 0.0, card_sd(uv));   // the card's edge: a soft inner shadow, no frame
			base = pic * (1.0 - f.a) + f.rgb;
			art_m = (1.0 - f.a) * (1.0 - fg.a);
		}
		float t = TIME + seed * 4.0;
		// the light's reflection point on the card (0..1 across it), plus a slow drift so a still card still lives
		float ph = 0.5 + h2.x * 1.1 - h2.y * 0.8 + 0.04 * sin(t * 0.7);
		col = base;
		if (foil == 1) {
			float l = lum(base);
			float k = (0.12 + 0.5 * band(uv, ph, 0.22) + 0.16 * lozenge(uv, 14.0)) * (0.4 + 0.6 * l);
			// diffraction: the hue follows the viewing angle along the card
			float hue = uv.x * 0.9 + uv.y * 0.7 + ph + dot(V, T) * 0.8;
			col = base + (rainbow(hue) * k * 0.8 + sparkle(uv, 40.0, t, 1.0, 1.0) * 0.6 * (0.3 + band(uv, ph, 0.35))) * art_m;
			col += rainbow(hue + 0.3) * band(uv, ph, 0.25) * mk.g * 0.35 * float(!has_depth);   // a touch on the frame too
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
