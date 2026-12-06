shader_type spatial;
// The conquest globe's low-poly Earth and clouds (scripts/deck/globe_view.gd): flat facets in their vertex colour (the
// relief map's land and sea), lit by a sun that rides with the camera (view space), with a cool night side.
render_mode unshaded, cull_back;

uniform vec3 light_dir = vec3(-0.55, 0.45, 0.7);   // view space (the globe's DirectionalLight3D shines the same way)
uniform vec4 night_tint : source_color = vec4(0.16, 0.2, 0.42, 1.0);
uniform bool cloud = false;                          // the cloud puffs: white, a touch brighter
// a face of the world dissolving between two levels of detail draws the pixels whose dither falls in [lo, hi)
uniform float lo = 0.0;
uniform float hi = 2.0;

vec3 to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
}

void fragment() {
	if (lo > 0.0 || hi < 1.5) {
		float h = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
		if (h < lo || h >= hi) {
			discard;
		}
	}
	vec3 c = to_linear(cloud ? vec3(0.96, 0.97, 1.0) : COLOR.rgb);
	float l = dot(normalize(NORMAL), normalize(light_dir));
	float k = 0.36 + 0.74 * clamp(l, 0.0, 1.0);
	vec3 col = c * k;
	col = mix(col, c * night_tint.rgb * 0.9, smoothstep(0.0, -0.45, l) * 0.7);
	if (cloud) {
		col += vec3(0.06);
	}
	ALBEDO = col;
}
