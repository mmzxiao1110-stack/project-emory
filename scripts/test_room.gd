@tool
extends Node2D
## A placeholder bedroom, drawn in the game's angled (three-quarter) view.
##
## The back wall is drawn tall because we see it face-on, and the floor boards are
## squashed vertically because we see the floor at an angle. Furniture lives in
## separate Prop nodes so Claire can walk behind and in front of it (y-sorting).
## Everything here will be replaced by real tiles and art.

## Room size in game pixels. It can be larger than the 240 x 135 screen;
## the camera follows Claire and stops at the room's edges.
@export var room_size := Vector2i(320, 176):
	set(value):
		room_size = value
		queue_redraw()
## How tall the back wall looks.
@export var wall_height := 72:
	set(value):
		wall_height = value
		queue_redraw()

const WALL := Color("8c8174")
const WALL_DARK := Color("6f665c")
const BASEBOARD := Color("4a3b30")
const FLOOR := Color("6b5442")
const FLOOR_LINE := Color("5a4636")
const FRAME := Color("5b4a2e")


func _ready() -> void:
	if Engine.is_editor_hint():
		return
	var body := StaticBody2D.new()
	body.name = "Walls"
	add_child(body)
	for rect in _wall_rects():
		var shape := RectangleShape2D.new()
		shape.size = rect.size
		var collision := CollisionShape2D.new()
		collision.shape = shape
		collision.position = rect.get_center()
		body.add_child(collision)


func _wall_rects() -> Array[Rect2]:
	var w := float(room_size.x)
	var h := float(room_size.y)
	return [
		Rect2(0, -16, w, wall_height + 16 - 2),  # back wall: feet can reach the baseboard
		Rect2(-16, 0, 16 + 6, h),  # left wall
		Rect2(w - 6, 0, 16 + 6, h),  # right wall
		Rect2(0, h - 4, w, 20),  # front edge
	]


func _draw() -> void:
	var w := room_size.x
	var h := room_size.y

	# Floor: boards run across, rows squashed to 6 px to show the angle
	draw_rect(Rect2(0, 0, w, h), FLOOR)
	var row := 0
	for y in range(wall_height + 6, h, 6):
		draw_line(Vector2(0, y), Vector2(w, y), FLOOR_LINE)
		var offset := 20 if row % 2 == 0 else 0
		for x in range(offset, w, 40):
			draw_line(Vector2(x, y - 6), Vector2(x, y), FLOOR_LINE)
		row += 1

	# Back wall, seen face-on
	draw_rect(Rect2(0, 0, w, wall_height), WALL)
	draw_rect(Rect2(0, 0, w, 4), WALL_DARK)
	draw_rect(Rect2(0, wall_height - 5, w, 5), BASEBOARD)

	# Side walls, seen edge-on as thin strips
	draw_rect(Rect2(0, 0, 6, h), WALL_DARK)
	draw_rect(Rect2(w - 6, 0, 6, h), WALL_DARK)

	# Window
	draw_rect(Rect2(150, 14, 44, 36), FRAME)
	draw_rect(Rect2(152, 16, 40, 32), Color("a9c3d4"))
	draw_line(Vector2(172, 16), Vector2(172, 48), FRAME)
	draw_line(Vector2(152, 32), Vector2(192, 32), FRAME)
	draw_rect(Rect2(148, 50, 48, 3), FRAME.darkened(0.2))  # sill

	# The Monet print, a tiny impression of water lilies
	draw_rect(Rect2(92, 20, 30, 22), FRAME)
	draw_rect(Rect2(94, 22, 26, 18), Color("6f9a8f"))
	for p: Vector2 in [Vector2(97, 25), Vector2(106, 30), Vector2(113, 24), Vector2(100, 34), Vector2(111, 35)]:
		draw_rect(Rect2(p, Vector2(3, 2)), Color("c9d9a0"))
		draw_rect(Rect2(p + Vector2(1, 0), Vector2(1, 1)), Color("e8b4c0"))

	# Rug, foreshortened (wider than it is tall)
	draw_rect(Rect2(118, 112, 96, 40), Color("644857"))
	draw_rect(Rect2(120, 114, 92, 36), Color("7c5a6b"))
