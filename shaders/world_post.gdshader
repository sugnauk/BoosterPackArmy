shader_type canvas_item;
// The 3D battlefield's image as it is drawn to the screen (DeckField._fit_world_vp): sampled smoothly (the world may
// render below the screen's resolution on a struggling device), with a gamma lift for the planning view at dusk and
// night (lift > 1 opens up the darks and keeps the lights' colour), and the colour drained when the king falls
// (sat < 1: RoundEnd). The only pass over the world image.

uniform float lift = 1.0;
uniform float sat = 1.0;

void fragment() {
	vec3 c = texture(TEXTURE, UV).rgb;
	if (lift != 1.0) {
		c = pow(max(c, vec3(0.0)), vec3(1.0 / lift));
	}
	if (sat < 1.0) {
		float g = dot(c, vec3(0.299, 0.587, 0.114));
		c = mix(vec3(g) * vec3(1.0, 0.97, 0.95), c, sat);
	}
	COLOR = vec4(c, 1.0);
}
