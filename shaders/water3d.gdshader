shader_type spatial;
// The river and ponds (scripts/deck/terrain3d.gd water_mesh): a flat low-poly sheet in the region's water colour,
// banded light (shaders/pixel_light.gdshaderinc), slow light streaks that move in whole world texels and a brighter
// rim where it meets the banks, so it reads as painted 16-bit water rather than a glossy surface.
render_mode cull_disabled, specular_disabled;
#include "res://shaders/pixel_light.gdshaderinc"

uniform vec3 deep : source_color = vec3(0.2, 0.36, 0.46);
uniform vec3 shallow : source_color = vec3(0.36, 0.56, 0.62);
uniform vec3 glint : source_color = vec3(0.78, 0.88, 0.9);
uniform float light_steps = 0.0;  // banded light (> 0: that many bands); 0 = smooth

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = floor(wpos.xz * 8.0) / 8.0;  // texel-sized steps (8 per world unit)
	float n = sin(p.x * 1.7 + p.y * 0.6 + TIME * 0.6) * sin(p.y * 2.3 - TIME * 0.4 + p.x * 0.3);
	vec3 c = mix(deep, shallow, step(0.35, n));
	c = mix(c, glint, step(0.86, n));
	ALBEDO = c;
	ROUGHNESS = 1.0;
}

void light() {
	DIFFUSE_LIGHT += pixel_diffuse(NORMAL, LIGHT, LIGHT_COLOR, ATTENUATION, light_steps);
}
