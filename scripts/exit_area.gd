extends Area2D
## A doorway or edge: walking into it calls the room's on_exit(id).

@export var id := ""


func _ready() -> void:
	collision_layer = 0
	collision_mask = 1
	monitoring = true
	body_entered.connect(_on_body_entered)


func _on_body_entered(body: Node) -> void:
	if not body.is_in_group("player") or Scenes.busy or Dialogue.active or body.cutscene:
		return
	var n := get_parent()
	while n != null and not n.has_method("on_exit"):
		n = n.get_parent()
	if n != null:
		n.on_exit(id)
