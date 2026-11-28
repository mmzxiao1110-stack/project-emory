@tool
extends Node2D
## A small soft shadow under a character's feet, drawn in whole pixels.

@export var size := Vector2i(11, 3)
@export var color := Color(0.12, 0.07, 0.16, 0.38)


func _draw() -> void:
	var half_w := size.x / 2.0
	var half_h := size.y / 2.0
	for y in size.y:
		for x in size.x:
			var dx := (x + 0.5 - half_w) / half_w
			var dy := (y + 0.5 - half_h) / half_h
			if dx * dx + dy * dy <= 1.0:
				draw_rect(Rect2(x - floorf(half_w), y - floorf(half_h), 1, 1), color)
