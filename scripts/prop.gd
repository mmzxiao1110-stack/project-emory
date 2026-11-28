@tool
extends Node2D
## A piece of furniture drawn in the game's angled (three-quarter) view.
##
## Place the node where the furniture's FRONT edge meets the floor. From there it draws
## its front face upward and its top surface above that, and blocks only its footprint
## on the floor. With y-sorting on the room, Claire is drawn behind it when she walks
## behind it and in front of it when she walks in front.
##
## This is placeholder art drawn with code. Real furniture will be Aseprite sprites
## using the same idea: origin at the front-bottom edge, collision on the footprint.

enum Kind { BOX, BED, DRESSER, NIGHTSTAND }

@export var kind := Kind.BOX:
	set(value):
		kind = value
		queue_redraw()
## Width in pixels.
@export var width := 24:
	set(value):
		width = value
		queue_redraw()
## How far it reaches back across the floor (its top surface, as seen from the angle).
@export var depth := 12:
	set(value):
		depth = value
		queue_redraw()
## Height of the visible front face.
@export var height := 16:
	set(value):
		height = value
		queue_redraw()
@export var top_color := Color("8a734f"):
	set(value):
		top_color = value
		queue_redraw()
@export var front_color := Color("5b4a2e"):
	set(value):
		front_color = value
		queue_redraw()


func _ready() -> void:
	if Engine.is_editor_hint():
		return
	# Block the footprint only: the area of floor the furniture stands on.
	var shape := RectangleShape2D.new()
	shape.size = Vector2(width, depth)
	var collision := CollisionShape2D.new()
	collision.shape = shape
	collision.position = Vector2(0, -depth / 2.0)
	var body := StaticBody2D.new()
	body.add_child(collision)
	add_child(body)


func _draw() -> void:
	var left := -width / 2
	var outline := front_color.darkened(0.35)
	match kind:
		Kind.BED:
			_draw_bed(left, outline)
		Kind.DRESSER:
			_draw_box(left, outline)
			for i in 3:
				var y := -height + 3 + i * ((height - 4) / 3)
				draw_rect(Rect2(left + 2, y, width - 4, (height - 4) / 3 - 1), front_color.lightened(0.12))
				draw_rect(Rect2(-1, y + 2, 2, 1), Color("c9b27a"))
		Kind.NIGHTSTAND:
			_draw_box(left, outline)
			draw_rect(Rect2(left + 2, -height + 3, width - 4, 4), front_color.lightened(0.12))
			draw_rect(Rect2(-1, -height + 4, 2, 1), Color("c9b27a"))
		_:
			_draw_box(left, outline)


func _draw_box(left: int, outline: Color) -> void:
	draw_rect(Rect2(left, -height - depth, width, depth), top_color)
	draw_rect(Rect2(left, -height, width, height), front_color)
	draw_rect(Rect2(left, -height - depth, width, depth + height), outline, false)


func _draw_bed(left: int, outline: Color) -> void:
	var frame := front_color
	var blanket := Color("b9a7c4")
	var top := -height - depth
	# Headboard rising above the back of the bed
	draw_rect(Rect2(left, top - 10, width, 12), frame)
	draw_rect(Rect2(left + 2, top - 8, width - 4, 8), frame.lightened(0.1))
	# Mattress top: pillow, then blanket
	draw_rect(Rect2(left, top, width, depth), Color("efe6d6"))
	draw_rect(Rect2(left + 3, top + 2, width - 6, 8), Color("f8f2e6"))
	draw_rect(Rect2(left, top + 12, width, depth - 12), blanket)
	draw_rect(Rect2(left, top + 12, width, 2), blanket.darkened(0.15))
	# Front side: blanket hanging over the edge, then the bed frame
	draw_rect(Rect2(left, -height, width, height - 3), blanket.darkened(0.25))
	draw_rect(Rect2(left, -3, width, 3), frame)
	draw_rect(Rect2(left, top - 10, width, depth + height + 10), outline, false)
