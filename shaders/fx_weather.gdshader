shader_type spatial;
// Battle weather, the dithered layers (rain, snow, sand, leaves, embers, splashes). See fx_weather.gdshaderinc.
render_mode unshaded, cull_disabled, skip_vertex_transform, depth_draw_opaque, fog_disabled, shadows_disabled;
#include "res://shaders/fx_weather.gdshaderinc"
