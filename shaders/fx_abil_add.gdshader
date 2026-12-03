shader_type spatial;
// Glowing ability effects (fire, sparks, flashes, beams, tracers): added onto the scene, so they need no sorting and
// brighten the bloom. Colours posterised to 16 levels and fades stepped in eighths (16-bit). See fx_abil.gdshaderinc.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, skip_vertex_transform, fog_disabled;
#include "res://shaders/fx_abil.gdshaderinc"

void fragment() {
	vec4 t = texture(atlas, v_uv);
	ALBEDO = floor(t.rgb * v_col.rgb * PAL + 0.5) / PAL;
	ALPHA = ceil(t.a * v_col.a * 8.0 - 0.25) / 8.0;
}
