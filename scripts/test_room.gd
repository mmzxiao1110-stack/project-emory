extends Node2D
## A room: its art, the walls Claire can't walk through, and its size for the camera.
##
## The test bedroom's art comes from tools/placeholder_art/test_bedroom.py and lives in
## assets/rooms/test_bedroom/. Furniture is separate (SpriteProp nodes) so it can be
## y-sorted with Claire; the sunlight is an additive layer drawn over everything.

## Room size in game pixels; the camera stays inside it (and centres a smaller room).
@export var room_size := Vector2i(240, 135)

## Areas Claire can't walk into, in room pixels. Her collision is the small box at her feet.
@export var walls: Array[Rect2] = []


func _ready() -> void:
	if walls.is_empty():
		return  # this room draws its walls as collision polygons in the scene instead
	var body := StaticBody2D.new()
	body.name = "WallRects"
	add_child(body)
	for rect in walls:
		var shape := RectangleShape2D.new()
		shape.size = rect.size
		var collision := CollisionShape2D.new()
		collision.shape = shape
		collision.position = rect.get_center()
		body.add_child(collision)
