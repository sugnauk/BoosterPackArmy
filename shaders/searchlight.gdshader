shader_type spatial;
// A searchlight's beam (scripts/deck/deck_field.gd: _era_searchlight): an open cone, additive, brightest at the lamp
// and fading along its length and toward its edges (the dust it lights).
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, shadows_disabled;

uniform vec4 col : source_color = vec4(1.0, 0.96, 0.82, 1.0);
uniform float len = 20.0;
uniform float power = 0.32;

varying float along;

void vertex() {
	along = clamp(VERTEX.y / len + 0.5, 0.0, 1.0);  // 1 at the lamp (the narrow top), 0 at the far end
}

void fragment() {
	float edge = abs(dot(NORMAL, VIEW));
	float a = pow(along, 1.6) * edge * edge;
	a = floor(a * 5.0 + 0.5) / 5.0;
	ALBEDO = col.rgb * a * power;
}
