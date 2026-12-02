shader_type canvas_item;
// REPLACED-style grade over the world: soft bloom on bright lights, cool shadows / warm highlights,
// a season tint, a heavy vignette and fine film grain.
uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform vec3 tint = vec3(1.0);
uniform float vignette = 0.5;
uniform float grain = 0.035;
uniform float bloom = 0.6;
uniform float split = 0.14;
uniform float darkness = 0.0;
// 3/4 camera depth: the top of the screen is farther away, so it fades into an atmospheric haze.
uniform float horizon_haze = 0.32;
uniform vec3 haze_color = vec3(0.62, 0.66, 0.78);
// HD-2D tilt-shift (the 3D battlefield): the top and bottom of the screen soften, like a miniature in focus.
uniform float tilt_shift = 0.0;

void fragment() {
	vec2 uv = SCREEN_UV;
	vec3 c = texture(screen_tex, uv).rgb;
	if (tilt_shift > 0.0) {
		float band = smoothstep(0.42, 0.0, uv.y) * 0.8 + smoothstep(0.72, 1.0, uv.y);
		float r = band * tilt_shift * 2.5;
		if (r > 0.05) {
			vec2 px0 = SCREEN_PIXEL_SIZE * r;
			vec3 acc = c;
			acc += texture(screen_tex, uv + vec2(px0.x, 0.0)).rgb;
			acc += texture(screen_tex, uv - vec2(px0.x, 0.0)).rgb;
			acc += texture(screen_tex, uv + vec2(0.0, px0.y)).rgb;
			acc += texture(screen_tex, uv - vec2(0.0, px0.y)).rgb;
			acc += texture(screen_tex, uv + px0 * 0.7).rgb;
			acc += texture(screen_tex, uv - px0 * 0.7).rgb;
			acc += texture(screen_tex, uv + vec2(px0.x, -px0.y) * 0.7).rgb;
			acc += texture(screen_tex, uv + vec2(-px0.x, px0.y) * 0.7).rgb;
			c = acc / 9.0;
		}
	}
	vec2 px = SCREEN_PIXEL_SIZE * 4.0;
	vec3 b = vec3(0.0);
	b += max(texture(screen_tex, uv + vec2(px.x, 0.0)).rgb - 0.62, 0.0);
	b += max(texture(screen_tex, uv - vec2(px.x, 0.0)).rgb - 0.62, 0.0);
	b += max(texture(screen_tex, uv + vec2(0.0, px.y)).rgb - 0.62, 0.0);
	b += max(texture(screen_tex, uv - vec2(0.0, px.y)).rgb - 0.62, 0.0);
	b += max(texture(screen_tex, uv + px * 2.0).rgb - 0.62, 0.0);
	b += max(texture(screen_tex, uv - px * 2.0).rgb - 0.62, 0.0);
	b += max(texture(screen_tex, uv + vec2(px.x, -px.y) * 2.0).rgb - 0.62, 0.0);
	b += max(texture(screen_tex, uv + vec2(-px.x, px.y) * 2.0).rgb - 0.62, 0.0);
	c += b * bloom * 0.25 * (1.0 + darkness);
	float l = dot(c, vec3(0.299, 0.587, 0.114));
	c = mix(c, c * vec3(0.82, 0.93, 1.18), (1.0 - l) * split * (1.0 + darkness));
	c = mix(c, c * vec3(1.12, 1.0, 0.84), l * split);
	c *= tint;
	float far = smoothstep(0.62, 0.0, uv.y);
	c = mix(c, haze_color * (1.0 - darkness * 0.8), far * horizon_haze);
	vec2 d = uv - 0.5;
	d.x *= SCREEN_PIXEL_SIZE.y / SCREEN_PIXEL_SIZE.x;
	c *= 1.0 - vignette * smoothstep(0.3, 0.95, length(d) * 1.3);
	float n = fract(sin(dot(floor(uv / SCREEN_PIXEL_SIZE / 2.0) + floor(TIME * 24.0), vec2(12.9898, 78.233))) * 43758.5453);
	c += (n - 0.5) * grain;
	COLOR = vec4(c, 1.0);
}
