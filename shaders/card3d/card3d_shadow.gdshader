shader_type spatial;
render_mode unshaded, cull_back, blend_mix, depth_draw_never;
// The soft shadow a raised piece (card3d_raised.gdshader) throws onto the card's face: a rounded box the piece's size,
// pushed away from the light by its height and softened with it. A quad lying on the face (Card3D._raise).

uniform vec2 half_size = vec2(0.3, 0.1);       // the piece's half size (world units)
uniform float radius = 0.02;
uniform float height = 0.05;              // how far the piece stands off the face
uniform float strength = 0.6;
uniform vec3 light_dir = vec3(-0.4, 0.6, 0.7);

varying vec2 lp;

void vertex() {
	lp = VERTEX.xy;
}

float box(vec2 p, vec2 b, float r) {
	vec2 q = abs(p) - b + r;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

void fragment() {
	// the light in the card's own space: the shadow slides opposite its slant
	vec3 Ll = normalize((inverse(MODEL_MATRIX) * vec4(normalize(light_dir), 0.0)).xyz);
	vec2 off = -Ll.xy / max(Ll.z, 0.35) * height;
	float soft = 0.006 + height * 0.35;
	float d = box(lp - off, half_size, radius);
	ALBEDO = vec3(0.0);
	ALPHA = (1.0 - smoothstep(-soft, soft, d)) * strength;
}
