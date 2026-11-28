@tool
extends Node2D
## A placeholder bedroom so there's somewhere to walk.
## Everything here is drawn with code and will be replaced by real tiles and art.

const ROOM_SIZE := Vector2(320, 180)
const WALL_HEIGHT := 56.0

const WALL := Color("8c8174")
const WALL_SHADOW := Color("6f665c")
const BASEBOARD := Color("4a3b30")
const FLOOR := Color("6b5442")
const FLOOR_LINE := Color("5a4636")
const RUG := Color("7c5a6b")
const RUG_EDGE := Color("644857")
const BED_FRAME := Color("3f3028")
const BLANKET := Color("b9a7c4")
const BLANKET_SHADOW := Color("9a89a8")
const PILLOW := Color("efe6d6")
const FRAME := Color("5b4a2e")

## Things Claire can't walk through, besides the walls (in room pixels).
const FURNITURE: Array[Rect2] = [
	Rect2(24, 48, 40, 48),  # bed
	Rect2(258, 44, 36, 20),  # dresser
]


func _ready() -> void:
	if Engine.is_editor_hint():
		return
	var body := StaticBody2D.new()
	body.name = "Collision"
	add_child(body)
	for rect in _solid_rects():
		var shape := RectangleShape2D.new()
		shape.size = rect.size
		var collision := CollisionShape2D.new()
		collision.shape = shape
		collision.position = rect.get_center()
		body.add_child(collision)


func _solid_rects() -> Array[Rect2]:
	var rects: Array[Rect2] = [
		Rect2(0, -16, ROOM_SIZE.x, WALL_HEIGHT + 16 - 4),  # back wall (feet can reach the baseboard)
		Rect2(-16, 0, 16, ROOM_SIZE.y),  # left edge
		Rect2(ROOM_SIZE.x, 0, 16, ROOM_SIZE.y),  # right edge
		Rect2(0, ROOM_SIZE.y, ROOM_SIZE.x, 16),  # bottom edge
	]
	rects.append_array(FURNITURE)
	return rects


func _draw() -> void:
	# Floor boards
	draw_rect(Rect2(Vector2.ZERO, ROOM_SIZE), FLOOR)
	for y in range(int(WALL_HEIGHT) + 8, int(ROOM_SIZE.y), 8):
		draw_line(Vector2(0, y), Vector2(ROOM_SIZE.x, y), FLOOR_LINE)
		var offset := 24 if (y / 8) % 2 == 0 else 0
		for x in range(offset, int(ROOM_SIZE.x), 48):
			draw_line(Vector2(x, y - 8), Vector2(x, y), FLOOR_LINE)

	# Back wall and baseboard
	draw_rect(Rect2(0, 0, ROOM_SIZE.x, WALL_HEIGHT), WALL)
	draw_rect(Rect2(0, WALL_HEIGHT - 4, ROOM_SIZE.x, 4), BASEBOARD)
	draw_rect(Rect2(0, 0, ROOM_SIZE.x, 3), WALL_SHADOW)

	# Window
	draw_rect(Rect2(140, 10, 40, 28), FRAME)
	draw_rect(Rect2(142, 12, 36, 24), Color("a9c3d4"))
	draw_line(Vector2(160, 12), Vector2(160, 36), FRAME)
	draw_line(Vector2(142, 24), Vector2(178, 24), FRAME)

	# The Monet print, a tiny impression of water lilies
	draw_rect(Rect2(88, 14, 26, 18), FRAME)
	draw_rect(Rect2(90, 16, 22, 14), Color("6f9a8f"))
	for p: Vector2 in [Vector2(93, 19), Vector2(101, 23), Vector2(107, 18), Vector2(96, 26), Vector2(105, 27)]:
		draw_rect(Rect2(p, Vector2(3, 2)), Color("c9d9a0"))
		draw_rect(Rect2(p + Vector2(1, 0), Vector2(1, 1)), Color("e8b4c0"))

	# Rug
	draw_rect(Rect2(118, 104, 84, 44), RUG_EDGE)
	draw_rect(Rect2(120, 106, 80, 40), RUG)

	# Bed
	draw_rect(Rect2(24, 44, 40, 52), BED_FRAME)
	draw_rect(Rect2(26, 48, 36, 10), PILLOW)
	draw_rect(Rect2(26, 60, 36, 34), BLANKET)
	draw_rect(Rect2(26, 60, 36, 3), BLANKET_SHADOW)

	# Dresser
	draw_rect(Rect2(258, 30, 36, 34), FRAME)
	for i in 3:
		draw_rect(Rect2(260, 33 + i * 10, 32, 8), Color("6d5a39"))
		draw_rect(Rect2(275, 36 + i * 10, 2, 2), Color("c9b27a"))
