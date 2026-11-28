extends Area2D
## Something Claire can look at or use. Walk up to it, face it and press interact:
## the room's interact(id) is called (which plays the dialogue section with that id).

@export var id := ""


func _ready() -> void:
	collision_layer = 2
	collision_mask = 0
	monitoring = false
	monitorable = true
	add_to_group("interactable")


func interact() -> void:
	var room := _room()
	if room != null:
		await room.interact(id)


func _room() -> Node:
	var n := get_parent()
	while n != null and not n.has_method("interact"):
		n = n.get_parent()
	return n
