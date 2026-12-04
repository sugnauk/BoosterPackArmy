shader_type spatial;
// The battle's blood ON the ground (scripts/deck/blood_decals.gd): copies of the terrain's triangles floated a hair
// above it, showing StainLayer's texture (premultiplied, painted once, never cleared) with a darker rim where a stain
// meets the ground and a wet sheen on the pools (an alpha-domed normal catching the sun). Blended over the ground after
// it, so the low camera sees the blood on top of the painted dirt, road paint and short grass. On Low (fancy off): one
// texture read, no rim or sheen.
render_mode blend_mix, depth_draw_never, cull_disabled, specular_disabled;
#include "res://shaders/pixel_light.gdshaderinc"

uniform sampler2D stain_tex : source_color, filter_linear;
uniform vec2 map_size = vec2(50.0, 40.0);  // world units
uniform float lift = 0.035;
uniform vec3 live_tint = vec3(1.0);
uniform bool fancy = true;

varying vec3 wpos;
varying float wet;

// Pixel-art anti-aliasing (as the ground's): crisp texels at any scale.
vec2 px_aa_uv(vec2 uv, vec2 size) {
	vec2 p = uv * size;
	vec2 w = max(fwidth(p), vec2(1e-4));
	vec2 f = fract(p);
	vec2 snap = clamp((f - 0.5) / w + 0.5, 0.0, 1.0);
	return (floor(p) + snap) / size;
}

void vertex() {
	wpos = VERTEX;  // (the sheets sit at the origin: model space is the world)
	VERTEX.y += lift;
	// a touch toward the lens too, so the low tufts of short grass and the ground's own facets never cover it
	VERTEX += normalize(CAMERA_POSITION_WORLD - VERTEX) * 0.04;
}

void fragment() {
	vec2 muv = wpos.xz / map_size;
	vec2 sz = vec2(textureSize(stain_tex, 0));
	vec4 s = texture(stain_tex, px_aa_uv(muv, sz));
	if (s.a < 0.03 || muv.x < 0.0 || muv.y < 0.0 || muv.x > 1.0 || muv.y > 1.0) {
		discard;
	}
	vec3 col = s.rgb / max(s.a, 0.001);
	wet = 0.0;
	if (fancy) {
		vec2 o = 1.25 / sz;
		float ax0 = texture(stain_tex, muv - vec2(o.x, 0.0)).a;
		float ax1 = texture(stain_tex, muv + vec2(o.x, 0.0)).a;
		float az0 = texture(stain_tex, muv - vec2(0.0, o.y)).a;
		float az1 = texture(stain_tex, muv + vec2(0.0, o.y)).a;
		// the rim: where the neighbours run dry, the blood is darker (it soaks in at the edge and stands off the dirt)
		float rim = clamp(s.a - min(min(ax0, ax1), min(az0, az1)), 0.0, 1.0);
		col *= 1.0 - 0.5 * rim;
		// the wet: pools (solid) shine, specks and the rim less; a domed normal from the alpha catches the light
		wet = smoothstep(0.85, 1.0, s.a) * (1.0 - rim);
		vec3 n = normalize(vec3((ax0 - ax1) * 1.6, 1.0, (az0 - az1) * 1.6));
		NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	}
	ALBEDO = col * 0.88 * live_tint;  // (a shade deeper than it was painted: it reads against the dirt)
	ALPHA = s.a;
	ROUGHNESS = 1.0;
}

void light() {
	DIFFUSE_LIGHT += pixel_diffuse(NORMAL, LIGHT, LIGHT_COLOR, ATTENUATION, 0.0);
	if (wet > 0.0) {
		vec3 h = normalize(LIGHT + VIEW);
		SPECULAR_LIGHT += pow(max(dot(NORMAL, h), 0.0), 60.0) * wet * 0.3 * LIGHT_COLOR * ATTENUATION;
	}
}
