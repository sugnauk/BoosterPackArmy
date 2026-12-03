shader_type spatial;
// The glow of air round the conquest globe: a shell that brightens toward its rim, stepped for a pixel look.
render_mode unshaded, blend_add, cull_back, depth_draw_never;

uniform vec4 glow : source_color = vec4(0.35, 0.6, 1.0, 1.0);

void fragment() {
	float f = 1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float g = f > 0.85 ? 0.75 : (f > 0.7 ? 0.4 : (f > 0.55 ? 0.15 : 0.0));
	ALBEDO = glow.rgb * g;
}
