shader_type canvas_item;
// The pixel look's post pass (DeckField "Pixel look"), on the low-resolution 3D world as it is scaled up to the screen
// (whole-number scales, nearest filtering):
// - colours are quantised to a generous 16-bit-era palette (`levels` steps per channel). Ordered 4x4 Bayer dithering,
//   keyed to the world's own pixels, is used only where the image is a soft gradient (sky, fog, light falloff, glow):
//   flat areas and hard detail are simply rounded, so they stay clean;
// - one-pixel outlines: where a pixel meets a much brighter neighbour (a figure, a tent or a plinth against the field),
//   the darker side takes a line of its own colour, darkened, like a 16-bit sprite's outline. (The Compatibility
//   renderer has no depth texture for a depth-based pass, so the edges come from the image itself.)
// levels = 0 and outline = 0 switch them off.

uniform float levels = 48.0;
uniform float dither = 1.0;     // 0 = no dither
uniform float outline = 1.0;    // 0 = no outlines
uniform float edge_lo = 0.16;   // the contrast (luma) where an outline starts ...
uniform float edge_hi = 0.30;   // ... and where it is at full strength
uniform float line_dark = 0.55; // the line's brightness, as a share of its own colour
uniform float lift = 1.0;       // a gamma lift (> 1 opens up the darks: the planning view at dusk and night)

const float BAYER[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);

float luma(vec3 c) {
	return dot(c, vec3(0.299, 0.587, 0.114));
}

void fragment() {
	vec2 sz = vec2(textureSize(TEXTURE, 0));
	ivec2 hi = ivec2(sz) - 1;
	ivec2 px = ivec2(clamp(floor(UV * sz), vec2(0.0), sz - 1.0));
	vec4 c = texelFetch(TEXTURE, px, 0);
	vec3 r = texelFetch(TEXTURE, clamp(px + ivec2(1, 0), ivec2(0), hi), 0).rgb;
	vec3 l = texelFetch(TEXTURE, clamp(px - ivec2(1, 0), ivec2(0), hi), 0).rgb;
	vec3 d = texelFetch(TEXTURE, clamp(px + ivec2(0, 1), ivec2(0), hi), 0).rgb;
	vec3 u = texelFetch(TEXTURE, clamp(px - ivec2(0, 1), ivec2(0), hi), 0).rgb;
	if (lift != 1.0) {
		float k = 1.0 / lift;
		c.rgb = pow(max(c.rgb, vec3(0.0)), vec3(k));
		r = pow(max(r, vec3(0.0)), vec3(k));
		l = pow(max(l, vec3(0.0)), vec3(k));
		d = pow(max(d, vec3(0.0)), vec3(k));
		u = pow(max(u, vec3(0.0)), vec3(k));
	}
	if (outline > 0.5) {
		float y = luma(c.rgb);
		float up = max(max(luma(r), luma(l)), max(luma(d), luma(u))) - y;
		c.rgb *= mix(1.0, line_dark, smoothstep(edge_lo, edge_hi, up));
	}
	if (levels > 1.5) {
		float L = levels - 1.0;
		// how much the neighbourhood changes: none (flat), a little (a gradient: dither it), a lot (an edge or texture)
		float v = max(max(length(r - c.rgb), length(d - c.rgb)), max(length(l - c.rgb), length(u - c.rgb)));
		float g = smoothstep(0.1 / L, 0.5 / L, v) * (1.0 - smoothstep(2.0 / L, 4.0 / L, v));
		float t = mix(0.5, (BAYER[(px.y % 4) * 4 + (px.x % 4)] + 0.5) / 16.0, g * dither);
		c.rgb = clamp(floor(c.rgb * L + t) / L, 0.0, 1.0);
	}
	COLOR = vec4(c.rgb, 1.0);
}
