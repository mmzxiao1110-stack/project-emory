@tool
extends CharacterBody2D
## Claire, the player.
##
## Moves freely in 8 directions but always faces one of 4, which picks the Aseprite tag
## idle_<facing> or walk_<facing>. In angled rooms, up/down walk along the room's floor;
## in side-on rooms (the street) she only walks left and right.

## Walking speed in game pixels per second (the screen is 240 x 135).
@export var walk_speed := 50.0

@export_group("Room angle")
@export_range(-45, 45, 0.5, "suffix:°") var room_yaw_degrees := 0.0
@export_range(0.0, 1.0, 0.01) var depth_scale := 1.0
@export var side_scroll := false
@export_group("")

## The Aseprite sprite sheet JSON (its PNG must sit next to it). Change it to change outfit.
@export_file("*.json") var sheet := "res://assets/sprites/claire/spr_claire_child.json":
	set(value):
		sheet = value
		if is_node_ready():
			_load_sheet()

@export_enum("down", "up", "left", "right") var facing := "down"

## Footsteps play on these frames of the walk animations (where a foot lands).
@export var footstep_frames: Array[int] = [0, 4]

## The floor sound when not on a marked floor area (set by the room).
var default_surface := "carpet"
## True while a cutscene is running: input is ignored.
var cutscene := false
## True while sitting (see sit()); moving gets her up.
var seated := false

const FACING_VECTORS := {"down": Vector2.DOWN, "up": Vector2.UP, "left": Vector2.LEFT, "right": Vector2.RIGHT}

@onready var sprite: AnimatedSprite2D = $Sprite

var _reach: Area2D
var _feet: Area2D
var _prompt: Node2D
var _closed_frame := -10
var _auto_move := Vector2.ZERO
var _auto_target := Vector2.INF
var _auto_speed := 0.0
var _auto_time := 0.0
signal arrived


func _ready() -> void:
	_load_sheet()
	if Engine.is_editor_hint():
		return
	add_to_group("player")
	Scenes.palette_changed.connect(reload_sheet)
	sprite.material = Occlusion.material(sheet)
	sprite.frame_changed.connect(_on_frame_changed)
	_reach = _make_area("Reach", 2, 5.0)
	_feet = _make_area("Feet", 4, 2.0)
	_prompt = preload("res://scripts/ui/prompt_bubble.gd").new()
	_prompt.position = Vector2(0, -sprite_height() - 4)
	add_child(_prompt)
	Dialogue.finished.connect(func() -> void: _closed_frame = Engine.get_physics_frames())


func _make_area(n: String, mask: int, radius: float) -> Area2D:
	var a := Area2D.new()
	a.name = n
	a.collision_layer = 0
	a.collision_mask = mask
	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = radius
	shape.shape = circle
	a.add_child(shape)
	add_child(a)
	return a


func sprite_height() -> float:
	if sprite.sprite_frames == null or not sprite.sprite_frames.has_animation("idle_down"):
		return 20.0
	return float(sprite.sprite_frames.get_frame_texture("idle_down", 0).get_height())


func can_move() -> bool:
	return not (cutscene or Dialogue.active or Scenes.busy)


func _unhandled_input(event: InputEvent) -> void:
	if Engine.is_editor_hint() or not event.is_action_pressed(&"interact"):
		return
	if not can_move() or Engine.get_physics_frames() - _closed_frame < 2:
		return
	var target := nearest_interactable()
	if target != null:
		get_viewport().set_input_as_handled()
		_prompt.visible = false
		target.interact()


func nearest_interactable() -> Area2D:
	var best: Area2D = null
	var best_d := INF
	for area in _reach.get_overlapping_areas():
		if area.has_method("interact") and area.is_visible_in_tree():
			var d := area.global_position.distance_squared_to(_reach.global_position)
			# polygon areas have their origin at the room's origin; compare by shape centre instead
			var shape := area.get_node_or_null("Shape") as CollisionPolygon2D
			if shape != null and shape.polygon.size() > 0:
				var c := Vector2.ZERO
				for p in shape.polygon:
					c += p
				d = (area.global_position + c / shape.polygon.size()).distance_squared_to(_reach.global_position)
			if d < best_d:
				best_d = d
				best = area
	return best


func _physics_process(delta: float) -> void:
	if Engine.is_editor_hint():
		return
	var input := Vector2.ZERO
	if _auto_target != Vector2.INF:
		# scripted walking (cutscenes) goes straight there, ignoring furniture
		_auto_time -= delta
		var to := _auto_target - position
		if to.length() <= _auto_speed * delta + 0.5 or _auto_time <= 0.0:
			position = _auto_target
			_auto_target = Vector2.INF
			velocity = Vector2.ZERO
			_play("idle_" + facing)
			arrived.emit()
			return
		facing = _facing_for_screen(to)
		position += to.normalized() * _auto_speed * delta
		_play("walk_" + facing)
		return
	if can_move():
		input = Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")
		if side_scroll:
			input.y = 0.0
	if seated:
		if input == Vector2.ZERO:
			return
		seated = false
	velocity = _along_floor(input) * walk_speed
	move_and_slide()
	if input != Vector2.ZERO:
		facing = _facing_for(input)
	_play(("walk_" if input != Vector2.ZERO else "idle_") + facing)
	_reach.position = (_along_floor(FACING_VECTORS[facing]) if not side_scroll else FACING_VECTORS[facing]) * 8.0 + Vector2(0, -2)
	_prompt.visible = can_move() and nearest_interactable() != null


## Walks (ignoring input) to a position in the room. Await it: await claire.walk_to(p)
func walk_to(target: Vector2, speed := 40.0) -> void:
	_auto_target = target
	_auto_speed = speed
	_auto_time = position.distance_to(target) / speed + 1.0
	await arrived


func face(direction: String) -> void:
	seated = false
	facing = direction
	_play("idle_" + facing)


## Sits down on the spot (a chair at a table or desk): crouches, then sits, facing "up" (back
## to you) or "down". She stays seated until the player moves.
func sit(direction := "up") -> void:
	facing = direction
	seated = true
	_play("crouch_" + direction)
	await get_tree().create_timer(0.14).timeout
	if seated:
		_play("sit_" + direction)


func face_toward(point: Vector2) -> void:
	face(_facing_for_screen(point - position))


func current_surface() -> String:
	var best := ""
	var best_size := INF
	for area in _feet.get_overlapping_areas():
		if "surface" in area and area.size < best_size:
			best_size = area.size
			best = area.surface
	return best if best != "" else default_surface


func _on_frame_changed() -> void:
	if String(sprite.animation).begins_with("walk_") and sprite.frame in footstep_frames:
		Audio.footstep(current_surface())


func _along_floor(direction: Vector2) -> Vector2:
	if side_scroll:
		return Vector2(direction.x, 0)
	var yaw := deg_to_rad(room_yaw_degrees)
	var along_wall := Vector2(cos(yaw), depth_scale * sin(yaw))
	var toward_viewer := Vector2(-sin(yaw), depth_scale * cos(yaw))
	return direction.x * along_wall + direction.y * toward_viewer


func _facing_for(direction: Vector2) -> String:
	var horizontal := "right" if direction.x > 0.0 else "left"
	var vertical := "down" if direction.y > 0.0 else "up"
	if direction.x != 0.0 and direction.y != 0.0 and facing in [horizontal, vertical]:
		return facing
	return horizontal if absf(direction.x) > absf(direction.y) else vertical


func _facing_for_screen(d: Vector2) -> String:
	if absf(d.x) > absf(d.y) * 1.3:
		return "right" if d.x > 0 else "left"
	return "down" if d.y > 0 else "up"


func _play(animation_name: String) -> void:
	if sprite.sprite_frames == null or not sprite.sprite_frames.has_animation(animation_name):
		return
	if sprite.animation != animation_name or not sprite.is_playing():
		sprite.play(animation_name)


## Reloads the sheet in the colours for the current room (Monet look: indoor or outdoor palette).
func reload_sheet() -> void:
	_load_sheet()


func _load_sheet() -> void:
	var variant := "" if Engine.is_editor_hint() else Scenes.sprite_variant()
	sprite.sprite_frames = AsepriteSheet.load_frames(sheet, variant)
	if not Engine.is_editor_hint():
		sprite.material = Occlusion.material(sheet)   # follows the outfit (its own normal map)
	sprite.offset = Vector2(-8, -sprite_height())
	_play("idle_" + facing)


## Draws the sprite on whole game pixels even while walking between them (the game is drawn at
## 2x, so it could otherwise sit half a pixel off the room).
func _process(_delta: float) -> void:
	if sprite != null:
		sprite.position = position.round() - position
