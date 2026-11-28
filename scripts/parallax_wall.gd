extends Node2D
## One straight stretch of wall in an angled room (made by tools/placeholder_art/iso.py).
##
## The wall picture is cut into narrow upright strips. Each strip is sorted by where the
## wall meets the floor under it, so people walk in front of or behind the wall correctly,
## and each leans with the height parallax (shaders/depth.gdshader).
##
## When Claire is in a room behind this wall (the rooms in `behind`), the wall slides down
## to a low ledge so you can see in, and comes back up when she leaves.

## The wall picture (its PNG can be redrawn; keep the size).
@export var texture: Texture2D
## Where the wall's visible face meets the floor: two points, in this node's coordinates.
@export var base_from := Vector2.ZERO
@export var base_to := Vector2(1, 0)
## Rooms behind the wall, as floor rectangles (x, z, width, depth) in room units.
@export var behind: Array[Rect2] = []
## The height the wall drops to when Claire is behind it.
@export var lowered_height := 9.0
@export var see_through := true
## Width of the strips in pixels (smaller sorts more precisely, larger draws faster).
@export var strip := 6

var _material: ShaderMaterial
var _cut := 1000.0
var _lowered := false
var _tween: Tween


func _ready() -> void:
	y_sort_enabled = true
	if texture == null:
		return
	var dx := base_to.x - base_from.x
	var slope := (base_to.y - base_from.y) / dx if absf(dx) > 0.001 else 0.0
	_material = Depth.unique_material(slope, see_through)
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
		p.material = _material
		add_child(p)
		x = x1
	set_physics_process(not behind.is_empty())


func _physics_process(_delta: float) -> void:
	var claire := Scenes.claire
	var room := get_parent()
	if claire == null or claire.get_parent() != room or not room.has_method("floor_point"):
		return
	var f: Vector2 = room.floor_point(claire.position)
	var inside := false
	for r in behind:
		if r.grow(1.0).has_point(f):
			inside = true
			break
	if inside != _lowered:
		_lowered = inside
		lower(inside)


## Lowers the wall to a ledge (true) or raises it again (false).
func lower(down: bool, time := 0.35) -> void:
	if _tween != null:
		_tween.kill()
	var target := lowered_height if down else 200.0
	_tween = create_tween()
	_tween.tween_method(_set_cut, _cut if _cut < 200.0 else 120.0, target, time).set_trans(Tween.TRANS_QUAD)
	if not down:
		_tween.tween_callback(_set_cut.bind(1000.0))


func _set_cut(v: float) -> void:
	_cut = v
	_material.set_shader_parameter("cut_height", v)
