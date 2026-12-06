shader_type spatial;
render_mode unshaded, cull_back, blend_mix, depth_draw_never;
// The soft shadow a raised piece (card3d_raised.gdshader) throws onto the card's face: a rounded box the piece's size,
// pushed away from the light by its height and softened with it. A quad lying on the face (Card3D._raise).

uniform vec2 half_size = vec2(0.3, 0.1);       // the piece's half size (world units)
uniform float radius = 0.02;
uniform float height = 0.05;              // how far the piece stands off the face
uniform float strength = 0.6;
uniform vec3 light_dir = vec3(-0.4, 0.6, 0.7);
// floating letters: the shadow and a soft dark glow in the letters' own shape (their bake, layer_tex; rect the piece
// in the card's uv)
uniform bool letters = false;
uniform sampler2D layer_tex : filter_linear_mipmap;
uniform vec4 rect = vec4(0.0, 0.0, 1.0, 1.0);
uniform float reach = 0.03;               // floating letters: how far at most their cast copy falls from them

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
	ALBEDO = vec3(0.0);
	if (letters) {
		vec2 cuv = rect.xy + rect.zw * (0.5 + vec2(lp.x, -lp.y) / (half_size * 2.0));
		vec2 lo = off * min(1.0, reach / max(length(off), 1e-4));
		vec2 ouv = vec2(lo.x, -lo.y) / vec2(1.2, 1.68);
		// only this piece's own letters (the bake holds the others too): the cast copy from inside its box, the glow
		// within a margin of it
		vec2 sp = cuv - ouv;
		float own = step(rect.x, sp.x) * step(sp.x, rect.x + rect.z) * step(rect.y, sp.y) * step(sp.y, rect.y + rect.w);
		vec2 g = abs(lp) - half_size;
		float near = step(max(g.x, g.y), 0.05);
		float s = strength > 0.0 ? textureLod(layer_tex, sp, 2.0).a * own : 0.0;
		float glow = textureLod(layer_tex, cuv, 3.5).a * near;
		ALPHA = clamp(max(s * strength, glow * 0.68), 0.0, 0.88);
	} else {
		float d = box(lp - off, half_size, radius);
		ALPHA = (1.0 - smoothstep(-soft, soft, d)) * strength;
	}
}
