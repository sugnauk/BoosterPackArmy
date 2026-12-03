shader_type spatial;
// The 3D battlefield's ground: the faceted low-poly terrain mesh (scripts/deck/terrain3d.gd) wearing the painted pixel
// terrain. Over the map: the painted terrain (16x16 swatch cells and decals, rendered once) under the live layer
// (stains, planning marks, rings); past the map the region's own swatch, tiled, rises into the hills. The mesh's vertex
// colours shade it: rgb multiplies (bare rock on the steep faces), alpha is snow on the heights. Lighting is banded
// (shaders/pixel_light.gdshaderinc), so the facets read as hand-shaded pixel art.
render_mode specular_disabled, cull_disabled;
#include "res://shaders/pixel_light.gdshaderinc"

uniform sampler2D terrain_tex : source_color, filter_linear;  // the painted terrain (static, HD)
uniform sampler2D ground_tex : source_color, filter_linear;   // the live layer over it: stains, plan marks, rings (1x)
uniform vec3 terrain_tint = vec3(1.0);
uniform sampler2D swatches : source_color, filter_nearest;
uniform vec2 map_size = vec2(50.0, 40.0);       // world units
uniform float swatch_row = 0.0;
uniform vec2 swatch_px = vec2(64.0, 48.0);
uniform float swatch_res = 16.0;  // swatch texels per world unit (32 for the HD set)
uniform vec3 hill_tint : source_color = vec3(0.9, 0.94, 0.86);
uniform float hill = 3.4;
uniform vec3 snow_col : source_color = vec3(0.93, 0.95, 0.98);
uniform float light_steps = 3.0;

// Pixel-art anti-aliasing: crisp texels at any scale, no shimmer or crawl when the camera moves.
vec2 px_aa_uv(vec2 uv, vec2 size) {
	vec2 p = uv * size;
	vec2 w = max(fwidth(p), vec2(1e-4));
	vec2 f = fract(p);
	vec2 snap = clamp((f - 0.5) / w + 0.5, 0.0, 1.0);
	return (floor(p) + snap) / size;
}

varying vec3 wpos;
varying vec4 shade;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	shade = COLOR;
}

void fragment() {
	vec2 muv = wpos.xz / map_size;
	vec2 sp = mod(floor(wpos.xz * swatch_res), swatch_px);
	vec3 c = texelFetch(swatches, ivec2(int(sp.x), int(swatch_row * swatch_px.y + sp.y)), 0).rgb;
	if (muv.x >= 0.0 && muv.x <= 1.0 && muv.y >= 0.0 && muv.y <= 1.0) {
		c = texture(terrain_tex, px_aa_uv(muv, vec2(textureSize(terrain_tex, 0)))).rgb;
	}
	c *= terrain_tint;
	c = mix(c, c * hill_tint, clamp(wpos.y / max(0.01, hill), 0.0, 1.0));
	c *= shade.rgb;
	// snow on the heights: dithered in by the swatch's own texels so the snow line stays pixelly
	float n = fract(sin(dot(floor(wpos.xz * swatch_res), vec2(12.9898, 78.233))) * 43758.5453);
	c = mix(c, snow_col, step(n, shade.a));
	if (muv.x >= 0.0 && muv.x <= 1.0 && muv.y >= 0.0 && muv.y <= 1.0) {
		vec4 o = texture(ground_tex, px_aa_uv(muv, vec2(textureSize(ground_tex, 0))));
		c = c * (1.0 - o.a) + o.rgb;  // the live layer is premultiplied (drawn over a clear background)
	}
	ALBEDO = c;
	ROUGHNESS = 1.0;
}

void light() {
	DIFFUSE_LIGHT += pixel_diffuse(NORMAL, LIGHT, LIGHT_COLOR, ATTENUATION, light_steps);
}
