shader_type canvas_item;
// Sprite-strip frames for MultiMesh units. INSTANCE_CUSTOM: x = frame, y = facing (+1/-1), z = hit flash, w = unused.
uniform float frames = 8.0;
varying float flash;
varying vec4 vcol;

void vertex() {
	float u = UV.x;
	if (INSTANCE_CUSTOM.y < 0.0) {
		u = 1.0 - u;
	}
	UV.x = (u + INSTANCE_CUSTOM.x) / frames;
	flash = INSTANCE_CUSTOM.z;
	vcol = COLOR;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV) * vcol;
	c.rgb = mix(c.rgb, vec3(1.0, 0.95, 0.9), flash);
	COLOR = c;
}
