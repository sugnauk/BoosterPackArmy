shader_type sky;
// The sky of a card's diorama (scripts/deck/card3d/card_diorama.gd): its battle recipe's gradient (horizon, a middle
// band, the top) and a glow round the sun.

uniform vec3 top : source_color = vec3(0.3, 0.45, 0.75);
uniform vec3 mid : source_color = vec3(0.6, 0.65, 0.8);
uniform vec3 horizon : source_color = vec3(0.85, 0.85, 0.85);
uniform float mid_at = 0.2;
uniform vec3 sun_dir = vec3(0.4, 0.6, 0.6);
uniform vec3 sun_col : source_color = vec3(1.0, 0.95, 0.85);

void sky() {
	float y = EYEDIR.y;
	vec3 c;
	if (y < 0.0) {
		c = horizon * 0.85;
	} else if (y < mid_at) {
		c = mix(horizon, mid, y / mid_at);
	} else {
		c = mix(mid, top, smoothstep(mid_at, 0.7, y));
	}
	float s = max(dot(EYEDIR, normalize(sun_dir)), 0.0);
	c += sun_col * (pow(s, 600.0) * 4.0 + pow(s, 12.0) * 0.35);
	COLOR = c;
}
