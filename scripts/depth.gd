class_name Depth
extends RefCounted
## Height parallax for the angled rooms (see shaders/depth.gdshader).
##
## Rooms, furniture, walls and people all get a material from here. The effect is set by
## three global shader values, so moving the camera costs nothing per object.

const SHADER := preload("res://shaders/depth.gdshader")

static var _cache := {}


## A shared material. slope: the slant of the floor line under the node (0 = level);
## see_through: cut a dithered hole when Claire is behind it.
static func material(slope := 0.0, see_through := false) -> ShaderMaterial:
	var key := "%.4f_%s" % [slope, see_through]
	if _cache.has(key):
		return _cache[key]
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("slope", slope)
	m.set_shader_parameter("see_through", see_through)
	_cache[key] = m
	return m


## A material of its own (for a wall that can be lowered on its own).
static func unique_material(slope: float, see_through: bool) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("slope", slope)
	m.set_shader_parameter("see_through", see_through)
	return m


static func set_strength(k: float) -> void:
	RenderingServer.global_shader_parameter_set(&"depth_k", k)


static func set_view_center(p: Vector2) -> void:
	RenderingServer.global_shader_parameter_set(&"view_center", p)


static func set_player_feet(p: Vector2) -> void:
	RenderingServer.global_shader_parameter_set(&"player_feet", p)


## Gives the room's furniture and wall pictures their materials. Sprites the generator marked
## with metadata: "depth_slope" (float) and "see_through" (bool).
static func apply_to_room(room: Node) -> void:
	for child in room.get_children():
		if child is Sprite2D and child.has_meta("depth_slope"):
			child.material = material(float(child.get_meta("depth_slope")), bool(child.get_meta("see_through", false)))
