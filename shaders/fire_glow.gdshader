shader_type spatial;
// The soft glow round a fire (scripts/deck/fire_fx.gd, the fire mesh's second surface; not on Low): one quad turned to
// the camera, additive, in a few soft bands like the ground's fire pools, breathing with the flames. It stands in for a
// light, so a field of fires costs no lights. INSTANCE_CUSTOM as shaders/fire_lowpoly.gdshader (a burst's glow follows
// its flame and fades as it cools).
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform bool timed = false;
uniform bool burst = false;
uniform float now = 0.0;
uniform float strength = 1.0;  // by the time of day (day 0.35 .. night 1)
uniform vec3 col : source_color = vec3(1.0, 0.5, 0.16);

varying float life;
varying float ph;

void vertex() {
	ph = fract(INSTANCE_CUSTOM.x) * 6.2832;
	life = 1.0;
	float grow = 1.0;
	vec3 off = vec3(0.0);
	if (timed) {
		float b = INSTANCE_CUSTOM.z;
		float d = INSTANCE_CUSTOM.w;
		if (burst) {
			float age = clamp((now - b) / max(d - b, 0.01), 0.0, 1.0);
			grow = mix(0.3, 1.0, smoothstep(0.0, 0.25, age)) * (1.0 - 0.8 * smoothstep(0.55, 1.0, age));
			life = (1.0 - age) * 0.7;
			float e = 1.0 - (1.0 - age) * (1.0 - age);
			off = vec3(INSTANCE_CUSTOM.y * e, floor(INSTANCE_CUSTOM.x) / 8.0 * age, 0.0);
		} else {
			life = smoothstep(b, b + 0.35, now) * (1.0 - smoothstep(d - 0.9, d, now));
		}
		if (now < b || now > d) {
			life = 0.0;
		}
	}
	float h = length(MODEL_MATRIX[1].xyz) * grow;
	vec4 ctr = VIEW_MATRIX * MODEL_MATRIX * vec4(off + vec3(0.0, 0.42, 0.0), 1.0);
	// (pushed back behind the fire: the flames stand in front of their glow and keep their colours)
	ctr.xyz -= normalize(-ctr.xyz) * h * 0.45;
	float r = h * 1.45 * (0.94 + 0.06 * sin(TIME * 9.0 + ph));
	ctr.xy += (UV - 0.5) * 2.0 * r * vec2(1.0, 1.15) * step(0.001, life);
	POSITION = PROJECTION_MATRIX * ctr;
}

void fragment() {
	float d = length((UV - 0.5) * 2.0);
	float f = clamp(1.0 - d, 0.0, 1.0);
	f = f * f;
	f = (floor(f * 5.0) + smoothstep(0.3, 0.7, fract(f * 5.0))) / 5.0;
	float fl = 0.85 + 0.1 * sin(TIME * 11.0 + ph) + 0.05 * sin(TIME * 23.0 + ph * 1.7);
	ALBEDO = col * f * fl * strength * life * 0.55;
}
