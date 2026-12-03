shader_type spatial;
// The conquest globe's Earth (and its cloud shell): the equirectangular map sampled from the object-space position (so
// markers placed by latitude and longitude line up exactly), lit in a few hard bands for a pixel-art look.
render_mode unshaded, cull_back;

uniform sampler2D map_tex : source_color, filter_nearest, repeat_enable;
uniform vec3 light_dir = vec3(-0.55, 0.45, 0.7);   // view space
uniform float spin = 0.0;                           // clouds drift east
uniform bool clouds = false;
uniform vec4 night_tint : source_color = vec4(0.16, 0.2, 0.42, 1.0);

varying vec3 opos;

void vertex() {
	opos = VERTEX;
}

void fragment() {
	vec3 p = normalize(opos);
	float lon = atan(p.x, p.z);
	float lat = asin(clamp(p.y, -1.0, 1.0));
	vec2 uv = vec2(lon / (2.0 * PI) + 0.5 + spin * TIME, 0.5 - lat / PI);
	vec4 c = texture(map_tex, uv);
	float l = dot(normalize(NORMAL), normalize(light_dir));
	float band = l > 0.55 ? 1.0 : (l > 0.2 ? 0.86 : (l > -0.05 ? 0.66 : 0.4));
	vec3 col = c.rgb * band;
	if (band < 0.5) {
		col = mix(col, col * night_tint.rgb * 2.2, 0.6);
	}
	ALBEDO = col;
	if (clouds) {
		ALPHA = c.a * (band < 0.5 ? 0.35 : 0.85);
	}
}
