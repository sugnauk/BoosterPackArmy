shader_type canvas_item;
// Drifting ground fog in screen space, anchored to the world so it parallaxes with the camera.
uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform vec2 cam = vec2(0.0);
uniform float zoom = 3.0;
uniform float density = 0.25;
uniform vec4 fog_color : source_color = vec4(0.72, 0.78, 0.9, 1.0);

void fragment() {
	vec2 world = cam + (SCREEN_UV - 0.5) / (SCREEN_PIXEL_SIZE * zoom);
	// Stretch the noise sideways so fog lies in horizontal banks, like ground mist seen at a low angle.
	vec2 w = world * vec2(1.0, 1.7);
	float n1 = texture(noise_tex, w / 420.0 + vec2(TIME * 0.008, 0.0)).r;
	float n2 = texture(noise_tex, w / 190.0 - vec2(TIME * 0.006, 0.0)).r;
	float f = smoothstep(0.38, 0.92, n1 * 0.62 + n2 * 0.38);
	float far = 0.65 + 0.7 * (1.0 - SCREEN_UV.y);  // denser toward the horizon
	COLOR = vec4(fog_color.rgb, f * density * far);
}
