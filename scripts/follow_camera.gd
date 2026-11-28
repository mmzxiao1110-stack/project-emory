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
	_follow()
	reset_smoothing()


func _follow() -> void:
	if target == null:
		return
	var desired := target.global_position + look_offset
	var half := Vector2(get_viewport_rect().size) / 2.0
	if _bounds.has_area():
		# Clamp ourselves (not just via limits) so the rounded position is the one shown.
		# A room smaller than the screen stays centred.
		var centre := Vector2(_bounds.get_center())
		desired.x = centre.x if _bounds.size.x <= half.x * 2.0 else clampf(desired.x, _bounds.position.x + half.x, _bounds.end.x - half.x)
		desired.y = centre.y if _bounds.size.y <= half.y * 2.0 else clampf(desired.y, _bounds.position.y + half.y, _bounds.end.y - half.y)
	# Round the screen's top-left corner, not its centre: with an odd screen size
	# (135 px tall) a whole-pixel centre would leave everything half a pixel off.
	global_position = (desired - half).round() + half
	Depth.set_view_center(global_position)
