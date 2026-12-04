shader_type spatial;
// The low-poly battlefield props (scripts/deck/props3d.gd): flat-shaded faces in palette colours (the vertex colour).
// Vertex colour alpha: 1 = a fixed colour; 0 = recoloured per instance (the grey is the shade); ~0.5 = emissive (flames
// flicker); ~0.8 = a night light (windows, lanterns, searchlight lenses: dark glass by day, glowing at dusk and night).
// Cloth: the recoloured faces of flags flap in the wind (cloth), those of tents breathe (billow). INSTANCE_CUSTOM = (tint r, g, b, phase): the tint for recoloured faces, the phase for sway and flicker.
// Lighting is banded (shaders/pixel_light.gdshaderinc) for the pixel look. Foliage and grass sway in the wind (more toward the top). The placement board samples the live ground layer (the
// planning marks: hover and selection frames, routes) on its top faces, so they read on the plots too.
render_mode specular_disabled;
#include "res://shaders/pixel_light.gdshaderinc"

uniform float sway = 0.0;       // 0 = rigid, 1 = grass
uniform float height = 1.0;     // the prop's height (the sway grows toward it)
uniform float wind = 1.0;
uniform float cloth = 0.0;      // flags: the tinted faces flap (flying +X from a pole at x = 0)
uniform float billow = 0.0;     // tents: the tinted faces breathe in and out
uniform float lamps = 0.0;      // 0 = day (lamp faces are dark glass) .. 1 = night (they glow)
uniform float light_steps = 0.0;  // banded light (> 0: that many bands); 0 = smooth
uniform bool overlay = false;
uniform sampler2D overlay_tex : source_color, filter_linear;
uniform vec2 map_size = vec2(50.0, 40.0);

varying vec3 tint;
varying float kind;
varying float phase;
varying vec3 wpos;
varying vec3 wnrm;

vec3 to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
}

void vertex() {
	tint = INSTANCE_CUSTOM.rgb;
	phase = INSTANCE_CUSTOM.a * 6.2832;
	kind = COLOR.a;
	vec3 o = MODEL_MATRIX[3].xyz;
	if (sway > 0.0) {
		float h = clamp(VERTEX.y / height, 0.0, 1.0);
		float s = sway * h * h * wind;
		float t = TIME * 1.6 + phase + o.x * 0.21 + o.z * 0.17;
		VERTEX.x += s * (sin(t) * 0.06 + sin(t * 2.3) * 0.02) * height;
		VERTEX.z += s * cos(t * 0.8) * 0.03 * height;
	}
	if (kind < 0.25 && (cloth > 0.0 || billow > 0.0)) {
		float t = TIME * 3.4 + phase + o.x * 0.3 + o.z * 0.2;
		float fly = clamp(VERTEX.x - 0.08, 0.0, 1.6);
		VERTEX.z += cloth * wind * fly * (sin(t - VERTEX.x * 3.2) * 0.11 + sin(t * 1.7 + VERTEX.y * 2.1) * 0.035);
		VERTEX.y -= cloth * wind * fly * fly * 0.03 * (1.0 + sin(t * 0.7));
		VERTEX += NORMAL * billow * wind * 0.035 * sin(t * 0.8 + VERTEX.y * 3.0 + VERTEX.x * 1.3) * smoothstep(0.2, 1.0, VERTEX.y);
	}
	if (kind > 0.25 && kind < 0.75) {
		// a flame: licks sideways, the tips more than the base
		float t = TIME * 9.0 + phase + VERTEX.y * 7.0;
		VERTEX.x += sin(t) * 0.04 * VERTEX.y;
		VERTEX.z += cos(t * 1.3) * 0.04 * VERTEX.y;
		VERTEX.y *= 1.0 + 0.08 * sin(TIME * 13.0 + phase);
	}
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

vec2 px_aa_uv(vec2 uv, vec2 size) {
	vec2 p = uv * size;
	vec2 w = max(fwidth(p), vec2(1e-4));
	vec2 f = fract(p);
	vec2 snap = clamp((f - 0.5) / w + 0.5, 0.0, 1.0);
	return (floor(p) + snap) / size;
}

void fragment() {
	vec3 c = to_linear(COLOR.rgb);
	float var_k = 0.92 + 0.16 * fract(phase * 1.618);  // a little variety between instances
	if (kind < 0.25) {
		c *= to_linear(tint);
	} else if (kind > 0.75 && kind < 0.9) {
		c *= mix(vec3(0.16, 0.18, 0.22), vec3(1.0), lamps);  // dark glass by day
	} else {
		c *= var_k;
	}
	if (overlay && wnrm.y > 0.6) {
		vec2 muv = wpos.xz / map_size;
		if (muv.x >= 0.0 && muv.x <= 1.0 && muv.y >= 0.0 && muv.y <= 1.0) {
			vec4 ov = texture(overlay_tex, px_aa_uv(muv, vec2(textureSize(overlay_tex, 0))));
			c = c * (1.0 - ov.a) + ov.rgb;  // the live layer is premultiplied
		}
	}
	ALBEDO = c;
	ROUGHNESS = 1.0;
	if (kind > 0.25 && kind < 0.75) {
		EMISSION = c * (1.6 + 0.4 * sin(TIME * 11.0 + phase));
	}
	if (kind > 0.75 && kind < 0.9) {
		EMISSION = c * lamps * (2.2 + 0.15 * sin(TIME * 3.0 + phase));
	}
}

void light() {
	DIFFUSE_LIGHT += pixel_diffuse(NORMAL, LIGHT, LIGHT_COLOR, ATTENUATION, light_steps);
}
