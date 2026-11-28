class_name FollowCamera
extends Camera2D
## Follows a target (Claire) and stays inside the room.
## Its position is rounded to whole pixels so the pixel art never shimmers.

@export var target: Node2D
## The room to stay inside. Any node with a `room_size` property works.
@export var room: Node2D
## Shifts the view so the target sits slightly below the centre of the screen.
@export var look_offset := Vector2(0, -20)

var _bounds := Rect2i()


func _ready() -> void:
	process_callback = Camera2D.CAMERA2D_PROCESS_PHYSICS
	if room != null and "room_size" in room:
		set_bounds(Rect2i(Vector2i(room.global_position.round()), room.room_size))
	_follow()


func _physics_process(_delta: float) -> void:
	_follow()


## Keeps the camera within `bounds` (the room's rectangle in game pixels).
func set_bounds(bounds: Rect2i) -> void:
	_bounds = bounds
	limit_left = bounds.position.x
	limit_top = bounds.position.y
	limit_right = bounds.end.x
	limit_bottom = bounds.end.y
	_follow()
	reset_smoothing()


func _follow() -> void:
	if target == null:
		return
	var desired := target.global_position + look_offset
	var half := Vector2(get_viewport_rect().size) / 2.0
	if _bounds.has_area():
		# Clamp ourselves (not just via limits) so the rounded position is the one shown.
		desired.x = clampf(desired.x, _bounds.position.x + half.x, maxf(_bounds.position.x + half.x, _bounds.end.x - half.x))
		desired.y = clampf(desired.y, _bounds.position.y + half.y, maxf(_bounds.position.y + half.y, _bounds.end.y - half.y))
	# Round the screen's top-left corner, not its centre: with an odd screen size
	# (135 px tall) a whole-pixel centre would leave everything half a pixel off.
	global_position = (desired - half).round() + half
