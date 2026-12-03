shader_type spatial;
// Solid and smoky ability effects (smoke, dust, debris, projectiles, marks on the ground): drawn opaque with an
// ordered-dither fade, so they never need sorting and fade in chunky pixels like the rest of the HD-2D scene.
// See fx_abil.gdshaderinc.
render_mode unshaded, cull_disabled, skip_vertex_transform, depth_draw_opaque;
#include "res://shaders/fx_abil.gdshaderinc"

float bayer4(vec2 p) {
	int x = int(mod(p.x, 4.0));
	int y = int(mod(p.y, 4.0));
	int i = x + y * 4;
	float m[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
	return (m[i] + 0.5) / 16.0;
}

void fragment() {
	vec4 t = texture(atlas, v_uv);
	float a = t.a * v_col.a;
	if (a < bayer4(FRAGCOORD.xy)) {
		discard;
	}
	ALBEDO = floor(t.rgb * v_col.rgb * PAL + 0.5) / PAL;
}
