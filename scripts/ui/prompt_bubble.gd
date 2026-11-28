extends Node2D
## The little "!" that bobs above Claire's head when she can interact with something.

var _t := 0.0


func _ready() -> void:
	z_index = 30
	visible = false


func _process(delta: float) -> void:
	_t += delta
	queue_redraw()


func _draw() -> void:
	var y := -1.0 if fmod(_t, 0.8) < 0.4 else 0.0
	var dark := Color("2e1f1a")
	var light := Color("f4e2b0")
	draw_rect(Rect2(-2, y - 7, 5, 9), dark)
	draw_rect(Rect2(-1, y - 6, 3, 7), light)
	draw_rect(Rect2(0, y - 5, 1, 3), dark)
	draw_rect(Rect2(0, y - 1, 1, 1), dark)
