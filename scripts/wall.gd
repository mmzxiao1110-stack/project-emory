extends Node2D
## One straight stretch of wall in an angled room (made by tools/placeholder_art/iso.py).
##
## The wall picture is drawn as narrow upright strips, each sorted by where the wall meets the
## floor under it. That's all it does: it lets people walk in front of and behind a long,
## slanted wall and be drawn correctly. Nothing moves.

## The wall picture (its PNG can be redrawn; keep the size).
@export var texture: Texture2D
## Where the wall meets the floor: two points, in this node's coordinates.
@export var base_from := Vector2.ZERO
@export var base_to := Vector2(1, 0)
## Width of the strips in pixels.
@export var strip := 6


func _ready() -> void:
	y_sort_enabled = true
	if texture == null:
		return
	var dx := base_to.x - base_from.x
	var slope := (base_to.y - base_from.y) / dx if absf(dx) > 0.001 else 0.0
	var w := texture.get_width()
	var h := texture.get_height()
	var x := 0
	while x < w:
		var x1 := mini(x + strip, w)
		var cx := (x + x1) / 2.0
		var by := base_from.y + slope * (cx - base_from.x)
		var p := Polygon2D.new()
		p.texture = texture
		p.position = Vector2(cx, by)
		p.polygon = PackedVector2Array([Vector2(x - cx, -by), Vector2(x1 - cx, -by), Vector2(x1 - cx, h - by), Vector2(x - cx, h - by)])
		p.uv = PackedVector2Array([Vector2(x, 0), Vector2(x1, 0), Vector2(x1, h), Vector2(x, h)])
		add_child(p)
		x = x1
