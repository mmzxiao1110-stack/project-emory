extends Area2D
## Marks the floor underneath as carpet, wood, tile, concrete or grass, for footstep sounds.
## Where areas overlap, the smallest one wins (a rug on a wooden floor).

@export var surface := "wood"
var size := 0.0


func _ready() -> void:
	collision_layer = 4
	collision_mask = 0
	monitoring = false
	monitorable = true
	var shape := get_node_or_null("Shape") as CollisionPolygon2D
	if shape != null:
		var poly := shape.polygon
		for i in poly.size():
			size += poly[i].cross(poly[(i + 1) % poly.size()]) * 0.5
		size = absf(size)
