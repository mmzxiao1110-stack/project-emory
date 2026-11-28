@tool
extends CharacterBody2D
## The player character (Claire).
##
## Moves freely in 8 directions but always faces one of 4 (down, up, left, right),
## which picks the matching Aseprite tag: idle_<facing> or walk_<facing>.

## Walking speed in game pixels per second (the screen is 240 x 135).
@export var walk_speed := 50.0

@export_group("Room angle")
## How far the room is turned. Up/down then walk along the room's floor instead of
## straight up the screen. 0 for a room drawn straight on.
@export_range(-45, 45, 0.5, "suffix:°") var room_yaw_degrees := 0.0
## How much the floor is squashed vertically by the camera tilt (1 = not at all).
## Moving toward or away from the back wall covers this much screen distance.
@export_range(0.2, 1.0, 0.01) var depth_scale := 1.0
@export_group("")

## The Aseprite sprite sheet JSON. Its PNG must sit next to it.
@export_file("*.json") var sheet := "res://assets/sprites/claire/spr_claire_child.json":
	set(value):
		sheet = value
		if is_node_ready():
			_load_sheet()

## Which way she faces: "down", "up", "left" or "right".
@export_enum("down", "up", "left", "right") var facing := "down"

@export_group("Footsteps")
## One is picked at random for each step.
@export var footstep_sounds: Array[AudioStream] = []
@export_range(-60, 6, 0.5, "suffix:dB") var footstep_volume_db := -17.0
## Frames of each walk animation where a foot touches the ground.
@export var footstep_frames: Array[int] = [0, 4]
@export_group("")

@onready var sprite: AnimatedSprite2D = $Sprite

var _footsteps: AudioStreamPlayer
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_load_sheet()
	if Engine.is_editor_hint():
		return
	_rng.randomize()
	_footsteps = AudioStreamPlayer.new()
	_footsteps.bus = &"SFX"
	_footsteps.volume_db = footstep_volume_db
	add_child(_footsteps)
	sprite.frame_changed.connect(_on_frame_changed)


func _on_frame_changed() -> void:
	if footstep_sounds.is_empty() or not String(sprite.animation).begins_with("walk_"):
		return
	if sprite.frame in footstep_frames:
		_footsteps.stream = footstep_sounds[_rng.randi() % footstep_sounds.size()]
		_footsteps.pitch_scale = _rng.randf_range(0.9, 1.1)
		_footsteps.play()


func _physics_process(_delta: float) -> void:
	if Engine.is_editor_hint():
		return

	var input := Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")
	velocity = _along_floor(input) * walk_speed
	move_and_slide()

	if input != Vector2.ZERO:
		facing = _facing_for(input)
	_play(("walk_" if input != Vector2.ZERO else "idle_") + facing)


## Turns a direction on the room's floor (right = along the back wall, down = toward
## the viewer) into a direction on screen, using the room's angle and floor squash.
func _along_floor(direction: Vector2) -> Vector2:
	var yaw := deg_to_rad(room_yaw_degrees)
	var along_wall := Vector2(cos(yaw), depth_scale * sin(yaw))
	var toward_viewer := Vector2(-sin(yaw), depth_scale * cos(yaw))
	return direction.x * along_wall + direction.y * toward_viewer


func _facing_for(direction: Vector2) -> String:
	var horizontal := "right" if direction.x > 0.0 else "left"
	var vertical := "down" if direction.y > 0.0 else "up"
	# Walking diagonally keeps the current facing if it's one of the two directions,
	# so she doesn't flicker between sprites.
	if direction.x != 0.0 and direction.y != 0.0 and facing in [horizontal, vertical]:
		return facing
	return horizontal if absf(direction.x) > absf(direction.y) else vertical


func _play(animation_name: String) -> void:
	if sprite.sprite_frames == null:
		return
	if not sprite.sprite_frames.has_animation(animation_name):
		return
	if sprite.animation != animation_name or not sprite.is_playing():
		sprite.play(animation_name)


func _load_sheet() -> void:
	sprite.sprite_frames = AsepriteSheet.load_frames(sheet)
	_play("idle_" + facing)
