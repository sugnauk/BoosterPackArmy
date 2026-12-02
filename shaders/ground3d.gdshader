shader_type spatial;
// The 3D battlefield's ground: the top-down ground canvas (terrain, stains, plots, planning marks, rings) drawn as the
// texture of a subdivided plane. The plane runs well past the map; out there it is painted with the region's own
// terrain swatch (tools/gen_ground.py) and rises into hills (the same height function as DeckField.hill_h), so the
// field sits in a valley. The play area stays flat (height 0).
render_mode diffuse_lambert_wrap, specular_disabled;

uniform sampler2D ground_tex : source_color, filter_nearest;
uniform sampler2D swatches : source_color, filter_nearest;
uniform vec2 map_size = vec2(50.0, 40.0);       // world units
uniform vec4 play = vec4(0.0, 0.0, 10.0, 10.0);  // flat area in world units: x0, z0, x1, z1
uniform float hill = 3.0;
uniform float ramp = 7.0;
uniform float swatch_row = 0.0;
uniform vec2 swatch_px = vec2(64.0, 48.0);
uniform float swatch_rows = 14.0;
uniform vec3 hill_tint = vec3(0.9, 0.94, 0.86);

varying float vh;
varying vec3 wpos;

float hill_h(vec2 p) {
	vec2 d = max(vec2(play.x - p.x, play.y - p.y), vec2(p.x - play.z, p.y - play.w));
	float out_d = length(max(d, vec2(0.0)));
	float k = smoothstep(0.0, ramp, out_d);
	float wave = 0.65 + 0.35 * sin(p.x * 0.37 + 1.3) * cos(p.y * 0.29 - 0.7) + 0.15 * sin(p.x * 1.1 + p.y * 0.8);
	float far_k = smoothstep(ramp, ramp * 5.0, out_d);
	return k * hill * wave + far_k * hill * 0.35 * (0.6 + 0.4 * sin(p.x * 0.11) * cos(p.y * 0.13));
}

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h = hill_h(w.xz);
	VERTEX.y += h;
	vh = h;
	wpos = w;
	float e = 0.5;
	float hx = hill_h(w.xz + vec2(e, 0.0)) - hill_h(w.xz - vec2(e, 0.0));
	float hz = hill_h(w.xz + vec2(0.0, e)) - hill_h(w.xz - vec2(0.0, e));
	NORMAL = normalize(vec3(-hx / (2.0 * e), 1.0, -hz / (2.0 * e)));
}

void fragment() {
	vec2 muv = wpos.xz / map_size;
	vec3 c;
	// outside the map: the region's terrain swatch, tiled (16 px per world unit, like the canvas)
	vec2 sp = mod(floor(wpos.xz * 16.0), swatch_px);
	vec3 outside = texelFetch(swatches, ivec2(int(sp.x), int(swatch_row * swatch_px.y + sp.y)), 0).rgb;
	if (muv.x >= 0.0 && muv.x <= 1.0 && muv.y >= 0.0 && muv.y <= 1.0) {
		c = texture(ground_tex, muv).rgb;
	} else {
		c = outside;
	}
	c = mix(c, c * hill_tint, clamp(vh / max(0.01, hill), 0.0, 1.0));
	ALBEDO = c;
}
