shader_type spatial;
// The battlefield's one fire (scripts/deck/fire_fx.gd): faceted flame shells, a few licking wisps and ember sparks in
// one low-poly mesh, every bit of the motion here (no CPU work per frame, one draw per batch of fires).
// The mesh is a unit fire (base at y = 0, 1 tall, 1 wide); each instance's transform scales it to its site.
// Per vertex: UV.x = the part (0 outer shell, 1 middle, 2 core, 3 wisp, 4 ember), UV.y = the height in the fire (0..1),
// UV2 = (the tongue's seed, the face's seed), COLOR = (a wisp's or an ember's centre x, z, its loop's speed, the face's
// height in its tongue). Every vertex of a face carries the face's seed and height, so the colour bands and the shimmer
// stay flat per facet (the low-poly look).
// INSTANCE_CUSTOM: (phase 0..1, heat 0..1.5, birth, death); a timed fire (an ability's burning ground) grows in at
// `birth` and dies down by `death` on the `now` clock (the sim's), a lasting one has death 0.
// A burst (a short-lived flame: a jet's, an explosion's, a fire pot's) has (rise in eighths + phase, travel, birth,
// death): it blooms in, flies `travel` of its width along its own +x (easing out), rises, cools and burns out.
render_mode unshaded, cull_disabled, shadows_disabled, specular_disabled, ambient_light_disabled;

uniform bool timed = false;
uniform bool burst = false;
uniform float now = 0.0;
uniform float wind = 1.0;
uniform vec3 hot : source_color = vec3(1.0, 0.92, 0.6);     // the core
uniform vec3 mid : source_color = vec3(1.0, 0.56, 0.08);    // the body
uniform vec3 cool : source_color = vec3(0.88, 0.17, 0.02);  // the outer shell
uniform vec3 tip : source_color = vec3(0.5, 0.05, 0.02);    // the tips

varying float part;
varying float fh;      // the face's height in its tongue (0 base .. 1 tip)
varying float fseed;
varying float fade;
varying float ph;
varying float age;     // a burst's age (0 born .. 1 burnt out); 0 for the others

float hash(float x) {
	return fract(sin(x * 91.3458) * 47453.5453);
}

void vertex() {
	part = UV.x;
	fh = COLOR.a;
	fseed = UV2.y;
	float ph0 = burst ? fract(INSTANCE_CUSTOM.x) : INSTANCE_CUSTOM.x;
	ph = ph0 * 6.2832;
	float heat = burst ? 1.0 : INSTANCE_CUSTOM.y;
	float life = 1.0;
	age = 0.0;
	if (timed) {
		float b = INSTANCE_CUSTOM.z;
		float d = INSTANCE_CUSTOM.w;
		if (burst) {
			age = clamp((now - b) / max(d - b, 0.01), 0.0, 1.0);
			// blooms fast, holds, then shrinks as it burns out
			life = mix(0.3, 1.0, smoothstep(0.0, 0.25, age)) * (1.0 - 0.8 * smoothstep(0.55, 1.0, age));
		} else {
			life = smoothstep(b, b + 0.35, now) * (1.0 - smoothstep(d - 0.9, d, now));
		}
		if (now < b || now > d) {
			life = 0.0;
		}
	}
	fade = life;
	// the instance's own scale (width, height), to keep sparks round and wisps their size in a squat or tall fire
	vec3 sc = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	float T = TIME + ph * 3.0;
	vec3 v = VERTEX;
	float y = UV.y;
	float s = UV2.x * 6.2832;
	if (part < 2.5) {
		// a tongue: its height pulses, it licks sideways (more toward the tip) and twists a little
		float pulse = 1.0 + 0.16 * sin(T * 6.3 + s) + 0.09 * sin(T * 13.1 + s * 2.7) + 0.05 * sin(T * 21.0 + s * 1.3);
		pulse *= 0.9 + 0.1 * heat;
		v.y *= mix(1.0, pulse, smoothstep(0.05, 0.6, y));
		float w = y * y;
		float lx = sin(T * 7.1 + s - y * 5.0) * 0.07 + sin(T * 12.7 + s * 1.9 - y * 9.0) * 0.035;
		float lz = cos(T * 6.3 + s * 1.3 - y * 4.0) * 0.07 + cos(T * 11.3 + s * 0.7 - y * 8.0) * 0.03;
		v.x += (lx + 0.05 * wind) * w * 1.6;
		v.z += lz * w * 1.6;
		float tw = sin(T * 3.1 + s) * 0.35 * y;
		v.xz = mat2(vec2(cos(tw), sin(tw)), vec2(-sin(tw), cos(tw))) * v.xz;
	} else {
		// a wisp or an ember: rises from the fire on its own loop, drifting, and shrinks away
		vec2 c0 = COLOR.xy * 2.0 - 1.0;
		float spd = 0.35 + COLOR.z;
		float u = fract(TIME * spd + UV2.x + ph0);
		vec3 local = v - vec3(c0.x, 0.0, c0.y);
		vec3 ctr;
		float size;
		if (part < 3.5) {
			ctr = vec3(c0.x * (1.0 - u * 0.6) + sin(T * 5.0 + s) * 0.08 * u, 0.55 + u * 0.75, c0.y * (1.0 - u * 0.6));
			size = (1.0 - u) * smoothstep(0.0, 0.15, u);
			local.y *= 1.0 + u;  // (stretched as it tears free)
		} else {
			float rise = u * (1.6 + 0.6 * hash(UV2.x * 13.0));
			ctr = vec3(c0.x * (1.0 + u * 1.5) + sin(T * 2.3 + s) * 0.25 * u + 0.25 * wind * u * u,
				0.35 + rise, c0.y * (1.0 + u * 1.5) + cos(T * 1.9 + s) * 0.25 * u);
			size = (1.0 - u * u) * smoothstep(0.0, 0.08, u);
			// a spark stays about the same size in the world, whatever the fire's
			float k = clamp(sc.y, 0.3, 2.5);
			local *= vec3(k / sc.x, k / sc.y, k / sc.z) * 0.9;
			fh = u;
		}
		v = ctr + local * size;
	}
	if (burst) {
		// (it shrinks about its middle, flies along +x easing out and rises)
		float e = 1.0 - (1.0 - age) * (1.0 - age);
		v = (v - vec3(0.0, 0.35, 0.0)) * life + vec3(0.0, 0.35, 0.0);
		v += vec3(INSTANCE_CUSTOM.y * e, floor(INSTANCE_CUSTOM.x) / 8.0 * age, 0.0);
		VERTEX = life > 0.0 ? v : vec3(0.0);
	} else {
		VERTEX = v * life;
	}
}

void fragment() {
	// the face's shimmer: each facet steps between neighbouring bands of the ramp on its own beat
	float sh = sin(TIME * (7.0 + fseed * 9.0) + fseed * 40.0 + ph);
	float t = clamp(fh + 0.13 * sh, 0.0, 1.0);
	if (burst) {
		// a burst is white-hot through when it's born and cools toward the tips' dark red as it ages
		t = clamp(fh * mix(0.4, 1.0, age) + 0.13 * sh + age * 0.5, 0.0, 1.0);
	}
	vec3 c;
	if (part < 0.5) {
		c = t < 0.5 ? mix(mid, cool, t / 0.5) : mix(cool, tip, (t - 0.5) / 0.5 * 0.85);
	} else if (part < 1.5) {
		c = t < 0.45 ? mix(hot, mid, t / 0.45) : mix(mid, cool, (t - 0.45) / 0.55);
	} else if (part < 2.5) {
		c = mix(hot, mid, t * 0.8);
	} else if (part < 3.5) {
		c = mix(mid, cool, 0.4 + 0.4 * fseed);
	} else {
		c = mix(hot, cool, clamp(fh * 1.3, 0.0, 1.0));
	}
	c *= 0.86 + 0.22 * fseed + 0.08 * sh;
	if (burst) {
		c *= 1.0 + 0.7 * (1.0 - age) * (1.0 - age);  // (brighter than white while young: the glow blooms off it)
	}
	ALBEDO = c;
}
