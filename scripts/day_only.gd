extends Sprite2D
## Shows this sprite (and its collision) only on some days of the chapter. Used for the
## small differences between days: a plant that moved, a clock that isn't where it was.

@export var days: Array[int] = []


func _ready() -> void:
	var here := days.is_empty() or GameState.day in days
	visible = here
	if not here:
		for child in get_children():
			if child is CollisionObject2D:
				child.process_mode = Node.PROCESS_MODE_DISABLED
				(child as CollisionObject2D).collision_layer = 0
