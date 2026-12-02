shader_type spatial;
// Distant backdrop for the 3D battlefield: a silhouette ridge (mountains, or wooded hills with tree spikes) on a big
// upright quad far beyond the valley. Unshaded; the scene's depth fog tints the far layers toward the sky.
// Pixel-quantised so the edge stays crisp pixel art.
render_mode unshaded, cull_disabled, depth_prepass_alpha;

uniform vec4 col : source_color = vec4(0.2, 0.22, 0.28, 1.0);
uniform float seed = 0.0;
uniform float base = 0.35;     // ridge height (fraction of the quad)
uniform float rough = 0.25;
uniform float trees = 0.0;     // 1 = a wooded ridge (tree spikes along the top)
uniform vec2 px = vec2(480.0, 48.0);  // the quad in "pixels", for the pixel look

float ridge(float x) {
	float h = base;
	h += rough * 0.55 * sin(x * 2.1 + seed);
	h += rough * 0.3 * sin(x * 5.3 + seed * 1.7);
	h += rough * 0.15 * sin(x * 13.1 + seed * 0.3);
	if (trees > 0.5) {
		float t = fract(x * 34.0 + seed);
		h += 0.09 * (1.0 - abs(t * 2.0 - 1.0)) * (0.6 + 0.4 * sin(x * 9.0 + seed));
	}
	return h;
}

void fragment() {
	vec2 q = floor(UV * px) / px;
	float x = q.x * 6.2831;
	float h = ridge(x);
	float y = 1.0 - q.y;
	if (y > h) {
		discard;
	}
	// a faint lighter rim along the top edge
	float rim = smoothstep(h - 2.0 / px.y, h, y);
	ALBEDO = mix(col.rgb, col.rgb * 1.35 + vec3(0.04), rim * 0.5);
}
