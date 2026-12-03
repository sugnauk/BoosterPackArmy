shader_type canvas_item;
render_mode blend_add;
// The "live" card shine: a diagonal light band sweeping across the card every few seconds, pixel sparkles that twinkle,
// and a tilt that moves the band with the pointer (DeckCardView sets tilt while hovered or held). Snapped to the card's
// own pixel grid so it stays crisp.
uniform vec2 tilt = vec2(0.0);
uniform vec2 grid = vec2(120.0, 168.0);
uniform vec4 tint : source_color = vec4(1.0, 0.95, 0.8, 1.0);
uniform float strength = 0.55;

float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

void fragment() {
	vec2 uv = floor(UV * grid) / grid;
	float t = TIME * 0.35;
	float d = uv.x * 0.8 + uv.y * 0.6 - fract(t) * 2.4 + 0.6 + tilt.x * 0.5 + tilt.y * 0.3;
	float band = smoothstep(0.09, 0.0, abs(d)) * 0.9 + smoothstep(0.22, 0.0, abs(d - 0.12)) * 0.25;
	vec2 cell = floor(UV * grid / 3.0);
	float h = hash(cell);
	float tw = step(0.985, h) * pow(max(0.0, sin(TIME * 3.0 + h * 40.0)), 8.0);
	vec3 rainbow = 0.5 + 0.5 * cos(6.2831 * (uv.x + uv.y + tilt.x + vec3(0.0, 0.33, 0.67)));
	vec3 c = mix(tint.rgb, rainbow, 0.45) * band + vec3(1.0) * tw;
	COLOR = vec4(c * strength, 1.0);
}
