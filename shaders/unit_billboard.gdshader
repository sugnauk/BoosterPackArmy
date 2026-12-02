shader_type spatial;
// Pixel sprites standing in the 3D battlefield (scripts/deck/unit_render_3d.gd, trees and props too).
// A cylindrical billboard: it turns only around the vertical axis, so soldiers stay upright as the camera tilts.
// The quad is 1x1 with its feet at the origin; the instance basis carries the sprite's width and height (world units),
// INSTANCE_CUSTOM = (frame, facing +1/-1, hit flash, rotation in the sprite's plane: the topple).
// A rotation of 10 or more means "lying": the quad is laid flat on the ground (bodies), its top pointing away from
// the camera.
// Opaque with a dithered cut-out, so it sorts cleanly, casts sun shadows (facing the light in the shadow pass) and
// fades by screen-door.
render_mode skip_vertex_transform, cull_disabled, specular_disabled, diffuse_lambert_wrap;

uniform sampler2D tex : source_color, filter_linear;
uniform float frames = 8.0;
uniform vec4 tint : source_color = vec4(1.0);
uniform float light_up = 0.55;  // tip the normal up so sprites catch the sun like the ground does
uniform float anim_fps = 0.0;  // > 0: loop the strip on its own (fire), each instance at its own phase
uniform float glow = 0.0;      // self-lit (fire): adds the texture as emission

varying vec4 vcol;
varying float vflash;

void vertex() {
	vec3 org = MODEL_MATRIX[3].xyz;
	float sx = length(MODEL_MATRIX[0].xyz);
	float sy = length(MODEL_MATRIX[1].xyz);
	float rot = INSTANCE_CUSTOM.w;
	float rr = rot >= 9.5 ? 0.0 : rot;
	vec2 lp = VERTEX.xy * vec2(sx, sy);
	float c = cos(rr);
	float s = sin(rr);
	lp = vec2(c * lp.x - s * lp.y, s * lp.x + c * lp.y);
	vec3 right = INV_VIEW_MATRIX[0].xyz;
	right.y = 0.0;
	right = normalize(right + vec3(1e-5, 0.0, 0.0));
	vec3 up = vec3(0.0, 1.0, 0.0);
	vec3 toward = normalize(cross(right, up));
	vec3 wp = org + right * lp.x + up * lp.y;
	if (rot >= 9.5) {
		lp = VERTEX.xy * vec2(sx, sy);
		wp = org + right * lp.x - toward * lp.y * 0.85 + up * 0.03;
	}
	VERTEX = (VIEW_MATRIX * vec4(wp, 1.0)).xyz;
	vec3 n = normalize(cross(right, up) + up * light_up);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float u = UV.x;
	float f = INSTANCE_CUSTOM.y * sign(right.x + 1e-4);
	if (f < 0.0) {
		u = 1.0 - u;
	}
	float fr = INSTANCE_CUSTOM.x;
	if (anim_fps > 0.0) {
		fr = mod(floor(TIME * anim_fps + float(INSTANCE_ID) * 1.7), frames);
	}
	UV.x = (u + fr) / frames;
	vcol = COLOR * tint;
	vflash = INSTANCE_CUSTOM.z;
}

// Pixel-art anti-aliasing: sample a pixel texture with linear filtering but snap the UV to texel centres except within
// one screen pixel of a texel edge. Crisp pixels at any scale, no shimmer or crawl when the camera moves.
vec2 px_aa_uv(vec2 uv, vec2 size) {
	vec2 p = uv * size;
	vec2 w = max(fwidth(p), vec2(1e-4));
	vec2 f = fract(p);
	vec2 snap = clamp((f - 0.5) / w + 0.5, 0.0, 1.0);
	return (floor(p) + snap) / size;
}


float bayer4(vec2 p) {
	int x = int(mod(p.x, 4.0));
	int y = int(mod(p.y, 4.0));
	float m[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
	return (m[y * 4 + x] + 0.5) / 16.0;
}

void fragment() {
	vec4 t = texture(tex, px_aa_uv(UV, vec2(textureSize(tex, 0))));
	float a = t.a * vcol.a;
	if (a < 0.5 * step(0.999, vcol.a) + bayer4(FRAGCOORD.xy) * (1.0 - step(0.999, vcol.a))) {
		discard;
	}
	vec3 col = t.rgb * vcol.rgb;
	ALBEDO = mix(col, vec3(1.0, 0.95, 0.9), vflash);
	EMISSION = vec3(1.0, 0.95, 0.9) * vflash * 0.25 + t.rgb * glow;
}
