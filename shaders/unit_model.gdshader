shader_type spatial;
// Low-poly 3D units (tools/gen_units_3d.py -> assets/gen/units3d/*.glb): flat vertex colours, no textures.
// The glb stores its colours linear (as glTF requires); the Compatibility renderer lights in sRGB, so they are
// converted back here (otherwise they come out dark and over-saturated).
render_mode cull_disabled, specular_disabled, diffuse_lambert_wrap;

uniform vec4 tint : source_color = vec4(1.0);
uniform float flash = 0.0;  // the hit flash, 0..1
uniform float light_up = 0.3;  // tip normals toward the sky a little so units catch the sun like the sprites do

varying vec3 vcol;

vec3 to_srgb(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, c * 12.92, lessThan(c, vec3(0.0031308)));
}

void vertex() {
	vcol = COLOR.rgb;
}

void fragment() {
	vec3 c = OUTPUT_IS_SRGB ? to_srgb(vcol) : vcol;
	ALBEDO = mix(c * tint.rgb, vec3(1.0, 0.95, 0.9), flash);
	EMISSION = vec3(1.0, 0.95, 0.9) * flash * 0.25;
	vec3 up = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	NORMAL = normalize(mix(NORMAL, up, light_up));
}
