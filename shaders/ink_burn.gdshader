shader_type canvas_item;
// The ink-burn wipe (UIKit.ink_burn): soot spreads in from the edges along a blocky noise front with an ember rim.
// t = 0 nothing covered, 1 all soot. Pixel-snapped so the front stays crisp.
uniform float t = 0.0;
uniform float px = 6.0;

float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec2 sz = 1.0 / SCREEN_PIXEL_SIZE;
	vec2 q = floor(FRAGCOORD.xy / px) * px / sz;
	vec2 d = abs(q - 0.5) * 2.0;
	float edge = max(d.x, d.y) * 0.55 + length(d) * 0.35;
	float v = edge + (n(q * 9.0) * 0.6 + n(q * 23.0) * 0.4) * 0.45;
	float th = 1.55 - t * 1.75;
	float a = step(th, v);
	float rim = step(th - 0.06, v) - a;
	COLOR = mix(vec4(1.0, 0.45, 0.12, rim), vec4(COLOR.rgb, 1.0), a);
	COLOR.a = max(a, rim * 0.9);
}
