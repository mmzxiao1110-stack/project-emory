shader_type canvas_item;
// Height parallax for the angled rooms. Everything that stands up from the floor (walls,
// furniture, people) uses this. A point h units above the floor is pushed sideways by
//     (its x - the middle of the screen) * depth_k * h
// so tall things lean away from the middle of the screen and slide faster than the floor
// as the camera moves, like a real camera looking down into the room. It all runs on the
// graphics card: the only per-frame work is setting the global values below.
//
// Global values (Project Settings > Shader Globals), set from the game:
//   view_center   the middle of the screen, in room pixels (follow_camera.gd)
//   depth_k       how strong the effect is (the room's depth_strength; 0 on the street)
//   player_feet   where Claire stands (player.gd), for the see-through hole

global uniform vec2 view_center;
global uniform float depth_k;
global uniform vec2 player_feet;

// The node's origin sits on the floor. slope is the slant of the floor line through the
// origin (0 for furniture and people; walls seen at an angle have a slanted bottom edge).
uniform float slope = 0.0;
uniform float cos_pitch = 0.766;
// Walls and tall furniture: a dithered hole lets you see Claire when she is behind them.
uniform bool see_through = false;
// Walls cut down to this height (the wall lowers when Claire is in the room behind it).
uniform float cut_height = 1000.0;
uniform vec4 cut_color : source_color = vec4(0.169, 0.133, 0.208, 1.0);

varying vec2 world_pos;
varying float base_y;
varying float height;

void vertex() {
	float h = (slope * VERTEX.x - VERTEX.y) / cos_pitch;
	vec2 w = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	world_pos = w;
	base_y = (MODEL_MATRIX * vec4(VERTEX.x, slope * VERTEX.x, 0.0, 1.0)).y;
	height = h;
	VERTEX.x += (w.x - view_center.x) * depth_k * h;
}

float bayer4(vec2 p) {
	int x = int(mod(p.x, 4.0));
	int y = int(mod(p.y, 4.0));
	int i = x + y * 4;
	int m[16] = int[16](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
	return (float(m[i]) + 0.5) / 16.0;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV) * COLOR;
	if (height > cut_height) {
		discard;
	}
	if (height > cut_height - 1.6 && c.a > 0.0) {
		c.rgb = cut_color.rgb;
	}
	if (see_through && player_feet.y < base_y - 1.5 && height > 1.0) {
		vec2 d = (world_pos - player_feet - vec2(0.0, -11.0)) * vec2(1.0, 0.95);
		float fade = 1.0 - smoothstep(11.0, 19.0, length(d));
		if (bayer4(FRAGCOORD.xy) < fade * 0.82) {
			discard;
		}
	}
	COLOR = c;
}
