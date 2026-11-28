shader_type canvas_item;
// Hides the parts of a person that are behind something in the room (a wall, the piano,
// the table...). The room picture comes with a depth map: for every pixel, how near the
// camera the wall or furniture drawn there is. A person counts as standing upright on the
// floor at their feet, so each of their pixels has a depth too; where the room is nearer,
// that pixel isn't drawn. Nothing moves or changes; it's only about what's in front.

global uniform sampler2D room_depth : filter_nearest;
global uniform float room_depth_on;
global uniform vec2 room_depth_size;
global uniform float room_floor_y;

// cos/sin of the camera's 40 degree tilt
// the person's normal map (Pixel Art Lighter's Create Normal), so lamps light them properly
uniform sampler2D normal_sheet : filter_nearest;
uniform bool has_normal = false;

const float COT = 1.19175;
const float TAN = 0.83910;

varying vec2 world_pos;
varying float feet_y;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	feet_y = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).y;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV) * COLOR;
	if (room_depth_on > 0.5) {
		vec2 uv = (floor(world_pos) + 0.5) / room_depth_size;
		if (uv.x > 0.0 && uv.y > 0.0 && uv.x < 1.0 && uv.y < 1.0) {
			vec4 d = texture(room_depth, uv);
			float room = (d.r * 255.0 * 256.0 + d.g * 255.0) / 16.0 - 1000.0;
			float fy = feet_y - room_floor_y;
			float me = fy * COT + (fy - world_pos.y + room_floor_y) * TAN;
			if (room > me + 1.5) {
				discard;
			}
		}
	}
	if (has_normal) {
		NORMAL_MAP = texture(normal_sheet, UV).rgb;
	}
	COLOR = c;
}
