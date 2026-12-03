shader_type canvas_item;
// A light sweep across the cinematic's big banner text: a slanted band that brightens the bright fill, not the outline.
uniform float sweep = -9999.0;  // the band's position, in the label's local pixels
uniform float width = 26.0;
uniform float glow = 0.0;       // a flat brightening of the whole fill (the gold flash as it lands)
varying vec2 lp;

void vertex() {
	lp = VERTEX;
}

void fragment() {
	vec4 c = COLOR;
	float lum = dot(c.rgb, vec3(0.299, 0.587, 0.114));
	float fill = smoothstep(0.25, 0.55, lum);
	float band = 1.0 - smoothstep(0.0, width, abs(lp.x + lp.y * 0.6 - sweep));
	c.rgb = mix(c.rgb, vec3(1.0, 0.99, 0.92), clamp(band * 0.9 + glow, 0.0, 1.0) * fill);
	COLOR = c;
}
