shader_type canvas_item;
// The 3D battlefield's image as it is drawn to the screen (DeckField._fit_world_vp): sampled smoothly (the world may
// render below the screen's resolution on a struggling device), with a gamma lift for the planning view at dusk and
// night (lift > 1 opens up the darks and keeps the lights' colour). The only pass over the world image.

uniform float lift = 1.0;

void fragment() {
	vec3 c = texture(TEXTURE, UV).rgb;
	if (lift != 1.0) {
		c = pow(max(c, vec3(0.0)), vec3(1.0 / lift));
	}
	COLOR = vec4(c, 1.0);
}
