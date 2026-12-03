shader_type canvas_item;
// The 3D general as pixel art (scripts/action/king_pixel_view.gd), in the HD-2D style of the battlefield: his small
// render shown with crisp pixels, the light gathered into a few soft bands (rich colour kept, no tiny palette) and a
// one-pixel outline round the silhouette in a deep shade of the colour it borders, like the hand-made sprites.
render_mode unshaded;

uniform float bands = 4.0;      // light steps
uniform float softness = 0.35;  // 0 = hard steps, 1 = smooth light
uniform float outline_dark = 0.32;

void fragment() {
	vec2 px = TEXTURE_PIXEL_SIZE;
	vec4 c = texture(TEXTURE, UV);
	if (c.a < 0.5) {
		vec4 n = vec4(0.0);
		vec4 t;
		t = texture(TEXTURE, UV + vec2(px.x, 0.0)); n += vec4(t.rgb * t.a, t.a);
		t = texture(TEXTURE, UV - vec2(px.x, 0.0)); n += vec4(t.rgb * t.a, t.a);
		t = texture(TEXTURE, UV + vec2(0.0, px.y)); n += vec4(t.rgb * t.a, t.a);
		t = texture(TEXTURE, UV - vec2(0.0, px.y)); n += vec4(t.rgb * t.a, t.a);
		COLOR = n.a > 0.5 ? vec4(n.rgb / n.a * outline_dark, 1.0) : vec4(0.0);
	} else {
		// value in soft bands, hue and saturation untouched
		float v = max(max(c.r, c.g), max(c.b, 0.02));
		float x = v * bands;
		float f = fract(x);
		float step_ = floor(x) + smoothstep(0.5 - softness * 0.5, 0.5 + softness * 0.5, f);
		float vb = clamp(step_ / bands, 0.6 / bands, 1.0);
		// the darkest details (eyes, mouths, brows) stay as dark as they are, so faces keep their contrast
		vb = v < 0.24 ? v * 0.8 : vb;
		COLOR = vec4(c.rgb / v * vb, 1.0);
	}
}
