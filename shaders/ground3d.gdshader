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

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// the facets' colours are sRGB (Terrain3D): to linear here, once per vertex rather than per pixel
	vec3 c = COLOR.rgb;
	COLOR.rgb = mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
}

void fragment() {
	vec3 c = COLOR.rgb * terrain_tint;
	vec2 muv = wpos.xz / map_size;
	if (muv.x >= 0.0 && muv.x <= 1.0 && muv.y >= 0.0 && muv.y <= 1.0) {
		if (stain_on) {
			// (as the live layer drew it: the premultiplied blood blended again, then tinted)
			vec4 s = texture(stain_tex, px_aa_uv(muv, vec2(textureSize(stain_tex, 0))));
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
	ROUGHNESS = 1.0;
}

void light() {
	DIFFUSE_LIGHT += pixel_diffuse(NORMAL, LIGHT, LIGHT_COLOR, ATTENUATION, light_steps);
}
