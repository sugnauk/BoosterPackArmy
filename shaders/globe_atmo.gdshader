shader_type spatial;
// The glow of air round the conquest globe: a shell that brightens toward its rim.
render_mode unshaded, blend_add, cull_back, depth_draw_never;

uniform vec4 glow : source_color = vec4(0.35, 0.6, 1.0, 1.0);

void fragment() {
	float f = 1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	ALBEDO = glow.rgb * smoothstep(0.5, 1.0, f) * 0.8;
}
