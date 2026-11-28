class_name Occlusion
extends RefCounted
## People are hidden behind walls and furniture using the room's depth map
## (shaders/occlusion.gdshader). Claire, the other people and their shadows use this material.

const SHADER := preload("res://shaders/occlusion.gdshader")

static var _materials := {}


## The material for a person drawn from `sheet` (an Aseprite JSON). If the sheet has a normal
## map next to it (spr_<name>_n.png, from Pixel Art Lighter), the lamps light them with it.
static func material(sheet := "") -> ShaderMaterial:
	if _materials.has(sheet):
		return _materials[sheet]
	var m := ShaderMaterial.new()
	m.shader = SHADER
	var normal_path := sheet.get_basename() + "_n.png"
	if sheet != "" and ResourceLoader.exists(normal_path):
		m.set_shader_parameter("normal_sheet", load(normal_path))
		m.set_shader_parameter("has_normal", true)
	_materials[sheet] = m
	return m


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
