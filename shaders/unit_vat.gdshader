shader_type spatial;
// The low-poly 3D army units in battle (scripts/deck/units3d.gd, scripts/deck/unit_render_3d.gd): one MultiMesh per
// unit type, every instance skinned here on the GPU. Each vertex follows one bone (UV.x = bone + 0.5); `bones` holds
// every bone's skinning matrix (3 texels: the rows of a 3x4) at every frame of every clip (one row per frame).
// INSTANCE_CUSTOM = (row A + blend, row B, hit flash, fade end): the pose is row A blended toward row B, which is the next
// frame of the same clip (smooth playback at any speed) or, for a moment after a clip changes, the new clip (a
// crossfade). Colours are the palette's (sRGB) times the instance colour; alpha below 1 fades by screen-door, like the
// sprites. A fade end above 0 (a body that will be cleared away, in the corpse clock `fade_now`) fades the instance out
// over the last FADE_T seconds before it, so the static corpse buffers need no per-frame writes. The Compatibility renderer lights in sRGB, so the palette goes in as is there. Light comes in a few soft
// bands (shaders/pixel_light.gdshaderinc), like the ground and props, so units read crisp at the pixel look's scale.
render_mode cull_disabled, specular_disabled;
#include "res://shaders/pixel_light.gdshaderinc"

uniform highp sampler2D bones : filter_nearest;
uniform float light_up = 0.4;  // tip normals toward the sky a little so units catch the sun like the sprites do
uniform float self_lit = 0.07;  // a touch of their own colour, so they still read at dusk and night like the rim-lit sprites
uniform float light_steps = 3.0;  // banded light (the pixel look); 0 = smooth
uniform float light_gain = 0.72;  // keeps the banded light about as bright as the wrapped light it replaced
uniform float fade_now = 0.0;  // the corpse clock (UnitRender.now()), for INSTANCE_CUSTOM.w
const float FADE_T = 1.5;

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

void vertex() {
	int b = int(UV.x);
	float ra = floor(INSTANCE_CUSTOM.x);
	float w = INSTANCE_CUSTOM.x - ra;
	mat4 m = bone_at(b, int(ra));
	if (w > 0.001) {
		m = m * (1.0 - w) + bone_at(b, int(INSTANCE_CUSTOM.y)) * w;
	}
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	vec3 n = mat3(m) * NORMAL;
	NORMAL = n / max(length(n), 1e-5);
	vcol = COLOR;
	if (INSTANCE_CUSTOM.w > 0.0) {
		vcol.a *= clamp((INSTANCE_CUSTOM.w - fade_now) / FADE_T, 0.0, 1.0);
	}
	vflash = INSTANCE_CUSTOM.z;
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
