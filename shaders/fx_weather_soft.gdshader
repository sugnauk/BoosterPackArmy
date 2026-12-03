shader_type spatial;
// Battle weather, the soft layers (fog banks, haze): alpha-blended. See fx_weather.gdshaderinc.
render_mode unshaded, cull_disabled, skip_vertex_transform, depth_draw_never, fog_disabled, shadows_disabled, blend_mix;
#define WEATHER_SOFT
#include "res://shaders/fx_weather.gdshaderinc"
