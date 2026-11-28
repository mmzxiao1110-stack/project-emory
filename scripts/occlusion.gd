class_name Occlusion
extends RefCounted
## People are hidden behind walls and furniture using the room's depth map
## (shaders/occlusion.gdshader). Claire, the other people and their shadows use this material.

const SHADER := preload("res://shaders/occlusion.gdshader")

static var _material: ShaderMaterial


static func material() -> ShaderMaterial:
	if _material == null:
		_material = ShaderMaterial.new()
		_material.shader = SHADER
	return _material


## Called by the room picture: depth is the room's depth map, floor_y the screen height of
## the floor's far corner (where depth 0 is).
static func set_room(depth: Texture2D, floor_y: float) -> void:
	if depth == null:
		RenderingServer.global_shader_parameter_set(&"room_depth_on", 0.0)
		return
	RenderingServer.global_shader_parameter_set(&"room_depth", depth)
	RenderingServer.global_shader_parameter_set(&"room_depth_size", Vector2(depth.get_size()))
	RenderingServer.global_shader_parameter_set(&"room_floor_y", floor_y)
	RenderingServer.global_shader_parameter_set(&"room_depth_on", 1.0)
