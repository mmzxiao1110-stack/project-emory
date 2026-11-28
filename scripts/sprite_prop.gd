@tool
extends Sprite2D
## A piece of furniture: a sprite whose origin is the bottom-centre of its front face,
## where it meets the floor. It blocks only its footprint (the floor it stands on),
## so with y-sorting Claire is hidden behind it when she walks behind it.

## The floor area it stands on: x = width, y = how far it reaches back from the front edge.
@export var footprint := Vector2(16, 8):
	set(value):
		footprint = value
		queue_redraw()


func _ready() -> void:
	centered = false
	if texture != null:
		offset = Vector2(-floorf(texture.get_width() / 2.0), -texture.get_height())
	if Engine.is_editor_hint():
		return
	var shape := RectangleShape2D.new()
	shape.size = footprint
	var collision := CollisionShape2D.new()
	collision.shape = shape
	collision.position = Vector2(0, -footprint.y / 2.0)
	var body := StaticBody2D.new()
	body.add_child(collision)
	add_child(body)


func _draw() -> void:
	# Show the footprint in the editor so it's easy to line up.
	if Engine.is_editor_hint():
		draw_rect(Rect2(-footprint.x / 2.0 - offset.x, -footprint.y - offset.y, footprint.x, footprint.y), Color(0.3, 0.8, 1.0, 0.35))
