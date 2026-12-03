// The pixel look's light (DeckField "Pixel look"): diffuse light in a few soft-edged bands, like hand-shaded 16-bit
// sprites. Wrapped (the shadow side keeps some light), then stepped; each step eases in over a short ramp so the bands
// read as painted shading rather than hard posterised stripes. steps = 0 gives plain smooth wrapped light.
// Use from a spatial shader's light(): DIFFUSE_LIGHT += pixel_diffuse(NORMAL, LIGHT, LIGHT_COLOR, ATTENUATION, light_steps);
vec3 pixel_diffuse(vec3 n, vec3 l, vec3 light_col, float att, float steps) {
	float nl = clamp((dot(n, l) + 0.35) / 1.35, 0.0, 1.0) * att;
	if (steps > 0.5) {
		float f = nl * steps;
		nl = (floor(f) + smoothstep(0.38, 0.62, fract(f))) / steps;
	}
	return nl * light_col / PI;
}
