shader_type canvas_item;
// The wave-end cinematic's grade over the whole screen: drain the colour, tint it and close a vignette in.
uniform sampler2D screen_tex : hint_screen_texture, filter_nearest;
uniform float desat = 0.0;
uniform vec4 tint : source_color = vec4(1.0);
uniform float vig = 0.0;
uniform vec4 vig_col : source_color = vec4(0.18, 0.0, 0.0, 1.0);
uniform float dark = 0.0;

void fragment() {
	vec3 c = texture(screen_tex, SCREEN_UV).rgb;
	float l = dot(c, vec3(0.299, 0.587, 0.114));
	c = mix(c, vec3(l), desat) * tint.rgb;
	vec2 d = (UV - 0.5) * vec2(1.0, 0.78);
	float v = smoothstep(0.22, 0.72, length(d)) * vig;
	c = mix(c, vig_col.rgb, v);
	c *= 1.0 - dark;
	COLOR = vec4(c, 1.0);
}
