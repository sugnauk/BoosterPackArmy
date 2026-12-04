shader_type spatial;
// The low-poly 3D army units in battle (scripts/deck/units3d.gd, scripts/deck/unit_render_3d.gd): one MultiMesh per
// unit type, every instance skinned here on the GPU. Each vertex follows one bone (UV.x = bone + 0.5); `bones` holds
// every bone's skinning matrix (3 texels: the rows of a 3x4) at every frame of every clip (one row per frame).
// INSTANCE_CUSTOM comes in two forms (the Compatibility renderer passes it as half floats: small numbers only):
// - a fixed pose, z < 1: (row A + blend, row B, hit flash, fade end). The pose is row A blended toward row B. A fade end
//   above 0 (a body that will be cleared away: 1 + its time on the wrapped clock `vat_now`) fades the instance out over
//   the last FADE_T seconds, so the static corpse buffers need no per-frame writes. Bodies, the falling, crowds.
// - a playing clip, z >= 1: (clip + 4 * the row it crossfades from, start time, speed * 16 + flash * 0.9, change time),
//   times on the wrapped clock. The shader plays the clip (looping or held at its end) and crossfades from the old pose
//   for XFADE seconds after the change, so a soldier's instance is written only when his clip, speed or place changes.
// Colours are the palette's (sRGB) times the instance colour; alpha below 1 fades by screen-door, like the sprites.
// Close behind the General (occ_r > 0) a soldier standing between the lens (occ_eye) and him (occ_king) fades to a
// ghost, so he is never hidden by his own men.
// The Compatibility renderer lights in sRGB, so the palette goes in as is there. Light comes in a few soft bands
// (shaders/pixel_light.gdshaderinc), like the ground and props.
render_mode cull_disabled, specular_disabled;
#include "res://shaders/pixel_light.gdshaderinc"

uniform highp sampler2D bones : filter_nearest;
uniform float light_up = 0.4;  // tip normals toward the sky a little so units catch the sun like the sprites do
uniform float self_lit = 0.07;  // a touch of their own colour, so they still read at dusk and night like the rim-lit sprites
uniform float light_steps = 0.0;  // banded light (> 0: that many bands); 0 = smooth
uniform float light_gain = 0.72;  // keeps the banded light about as bright as the wrapped light it replaced
uniform float vat_now = 0.0;  // the renderer's clock (UnitRender.now()) wrapped to WRAP seconds
uniform vec3 clip_s = vec3(0.0, 48.0, 68.0);  // each clip's first row (Idle, Walk, Attack), frames and whether it loops
uniform vec3 clip_n = vec3(48.0, 20.0, 23.0);
uniform vec3 clip_loop = vec3(1.0, 1.0, 0.0);
uniform vec3 occ_eye = vec3(0.0);
uniform vec3 occ_king = vec3(0.0);
uniform float occ_r = 0.0;  // how near the line of sight a soldier fades (world units); 0 = off
const float FADE_T = 1.5;
const float WRAP = 32.0;
const float FPS = 24.0;
const float XFADE = 0.14;

varying vec4 vcol;
varying float vflash;

mat4 bone_at(int b, int r) {
	vec4 r0 = texelFetch(bones, ivec2(b * 3, r), 0);
	vec4 r1 = texelFetch(bones, ivec2(b * 3 + 1, r), 0);
	vec4 r2 = texelFetch(bones, ivec2(b * 3 + 2, r), 0);
	return mat4(vec4(r0.x, r1.x, r2.x, 0.0), vec4(r0.y, r1.y, r2.y, 0.0), vec4(r0.z, r1.z, r2.z, 0.0), vec4(r0.w, r1.w, r2.w, 1.0));
}

vec3 to_linear(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

// seconds since time t on the wrapped clock (t at most WRAP / 2 ago)
float since(float t) {
	return mod(vat_now - t + 2.0 * WRAP, WRAP);
}

void vertex() {
	int b = int(UV.x);
	vec4 cu = INSTANCE_CUSTOM;
	mat4 m;
	vcol = COLOR;
	if (cu.z < 1.0) {
		float ra = floor(cu.x);
		float w = cu.x - ra;
		m = bone_at(b, int(ra));
		if (w > 0.001) {
			m = m * (1.0 - w) + bone_at(b, int(cu.y)) * w;
		}
		vflash = cu.z;
		if (cu.w > 0.0) {
			float left = mod(cu.w - 1.0 - vat_now + 2.5 * WRAP, WRAP) - 0.5 * WRAP;
			vcol.a *= clamp(left / FADE_T, 0.0, 1.0);
		}
	} else {
		float q = floor(cu.z);
		vflash = clamp((cu.z - q) / 0.9, 0.0, 1.0);
		int code = int(cu.x + 0.5);
		int clip = code % 4;
		float s0 = clip_s[clip];
		float n = clip_n[clip];
		float f = since(cu.y) * (q / 16.0) * FPS;
		float a;
		float nb;
		if (clip_loop[clip] > 0.5) {
			f = mod(f, n);
			a = floor(f);
			nb = a + 1.0 < n ? a + 1.0 : 0.0;
		} else {
			f = clamp(f, 0.0, n - 1.0);
			a = floor(f);
			nb = min(a + 1.0, n - 1.0);
		}
		float w = f - a;
		m = bone_at(b, int(s0 + a)) * (1.0 - w) + bone_at(b, int(s0 + nb)) * w;
		float xf = since(cu.w) / XFADE;
		if (xf < 1.0) {
			m = bone_at(b, code / 4) * (1.0 - xf) + m * xf;
		}
	}
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	if (occ_r > 0.0) {
		vec3 o = (MODEL_MATRIX * vec4(0.0, 0.5, 0.0, 1.0)).xyz;
		vec3 sg = occ_king - occ_eye;
		float L = length(sg);
		float t = clamp(dot(o - occ_eye, sg) / max(L * L, 1e-4), 0.0, 1.0);
		// (not him, nor the men just beside him: only those nearer the lens)
		float near_k = 1.0 - smoothstep(L - 0.9, L - 0.45, t * L);
		float d = length(o - (occ_eye + sg * t));
		vcol.a *= 1.0 - 0.8 * near_k * (1.0 - smoothstep(occ_r * 0.6, occ_r, d));
	}
	vec3 nn = mat3(m) * NORMAL;
	NORMAL = nn / max(length(nn), 1e-5);
}

float bayer4(vec2 p) {
	int x = int(mod(p.x, 4.0));
	int y = int(mod(p.y, 4.0));
	float mm[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
	return (mm[y * 4 + x] + 0.5) / 16.0;
}

void fragment() {
	if (vcol.a < 0.999 && vcol.a < bayer4(FRAGCOORD.xy)) {
		discard;
	}
	vec3 c = OUTPUT_IS_SRGB ? vcol.rgb : to_linear(vcol.rgb);
	ALBEDO = mix(c, vec3(1.0, 0.95, 0.9), vflash);
	EMISSION = vec3(1.0, 0.95, 0.9) * vflash * 0.25 + c * self_lit;
	vec3 up = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	NORMAL = normalize(mix(NORMAL, up, light_up));
}

void light() {
	DIFFUSE_LIGHT += pixel_diffuse(NORMAL, LIGHT, LIGHT_COLOR, ATTENUATION, light_steps) * light_gain;
}
