shader_type canvas_item;
// The four-colour look (after Arts of Win): everything on the game screen is turned into
// black #000000, cream #d8c8aa, grey #969396 and orange #ff4908 as it's drawn, so the
// sprites themselves never change. Light things become cream, mid tones grey, dark ones
// black, with a checker where they meet; strong reds and warm accents become orange.
// Applied to the GameView (scenes/main.tscn); switched on and off by main.gd.

uniform vec2 game_size = vec2(240.0, 135.0);

const vec3 BLACK = vec3(0.0);
const vec3 CREAM = vec3(0.847, 0.784, 0.667);
const vec3 GREY = vec3(0.588, 0.576, 0.588);
const vec3 ORANGE = vec3(1.0, 0.286, 0.031);

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float lum = dot(c.rgb, vec3(0.3, 0.59, 0.11));
	float mx = max(max(c.r, c.g), c.b);
	float mn = min(min(c.r, c.g), c.b);
	float sat = mx > 0.0 ? (mx - mn) / mx : 0.0;
	float hue = 0.0;
	float d = max(mx - mn, 0.0001);
	if (mx == c.r) { hue = mod((c.g - c.b) / d, 6.0); }
	else if (mx == c.g) { hue = (c.b - c.r) / d + 2.0; }
	else { hue = (c.r - c.g) / d + 4.0; }
	hue *= 60.0;
	vec2 px = floor(UV * game_size);
	bool chk = mod(px.x + px.y, 2.0) < 1.0;
	vec3 o;
	if ((hue < 24.0 || hue > 330.0) && sat > 0.45 && lum > 0.2) {
		o = ORANGE;
	} else if (lum > 0.66) {
		o = CREAM;
	} else if (lum > 0.6) {
		o = chk ? CREAM : GREY;
	} else if (lum > 0.33) {
		o = GREY;
	} else if (lum > 0.24) {
		o = chk ? GREY : BLACK;
	} else {
		o = BLACK;
	}
	COLOR = vec4(o, c.a);
}
