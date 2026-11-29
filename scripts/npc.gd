class_name NPC
extends CharacterBody2D
## Another person in a room: Marie, Anna, the teacher, classmates, Emory.
## Uses an Aseprite sheet with the same tags as Claire's (idle_/walk_ + down/up/left/right),
## or any other tags (play_anim("play") for Marie at the piano).

var npc_id := ""
## The Aseprite JSON for this person; swap it to swap their look.
var sheet := ""
## The dialogue section played when Claire talks to them (default: their id).
var talk_id := ""
var room_yaw_degrees := 0.0
var depth_scale := 1.0
var facing := "down"
var walk_speed := 42.0
## Turn to look at Claire when she's close (Emory does this).
var watch_claire := false
var talkable := true
## True while sitting (see sit()).
var seated := false

var sprite: AnimatedSprite2D
var _target := Vector2.INF
var _walk_time := 0.0
## Scripted walks go straight through furniture (true) or bump into it (false, for games like tag).
var walk_through := true
var _follow: Node2D
var _follow_distance := 18.0
var _talk_area: Area2D
signal arrived


func _ready() -> void:
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	collision_layer = 8
	collision_mask = 1
	sprite = AnimatedSprite2D.new()
	sprite.centered = false
	sprite.sprite_frames = AsepriteSheet.load_frames(sheet, Scenes.sprite_variant())
	sprite.material = Occlusion.material(sheet)
	Scenes.palette_changed.connect(func() -> void:
		if is_instance_valid(sprite):
			var anim := sprite.animation
			sprite.sprite_frames = AsepriteSheet.load_frames(sheet, Scenes.sprite_variant())
			sprite.play(anim))
	add_child(sprite)
	var h := 20.0
	if sprite.sprite_frames != null:
		var anims := sprite.sprite_frames.get_animation_names()
		if anims.size() > 0:
			h = sprite.sprite_frames.get_frame_texture(anims[0], 0).get_height()
	sprite.offset = Vector2(-8, -h)
	var feet := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(8, 4)
	feet.shape = rect
	feet.position = Vector2(0, -2)
	add_child(feet)
	# area Claire can interact with
	_talk_area = Area2D.new()
	_talk_area.set_script(preload("res://scripts/interactable.gd"))
	_talk_area.id = talk_id
	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = 7.0
	shape.shape = circle
	shape.position = Vector2(0, -3)
	_talk_area.add_child(shape)
	add_child(_talk_area)
	set_talkable(talkable)
	face(facing)


func set_talkable(on: bool) -> void:
	talkable = on
	if _talk_area != null:
		_talk_area.collision_layer = 2 if on else 0


func face(direction: String) -> void:
	if seated:
		return
	facing = direction
	play_anim("idle_" + direction)


func face_toward(point: Vector2) -> void:
	var d := point - position
	if absf(d.x) > absf(d.y) * 1.3:
		face("right" if d.x > 0 else "left")
	else:
		face("down" if d.y > 0 else "up")


## Sits down on the spot (on a chair at a table or desk): crouches, then sits, facing "up"
## (back to you) or "down". Stays seated until they walk or face somewhere.
func sit(direction := "up") -> void:
	facing = direction
	seated = true
	play_anim("crouch_" + direction)
	await get_tree().create_timer(0.14).timeout
	if seated:
		play_anim("sit_" + direction)


func play_anim(anim: String) -> void:
	if sprite == null or sprite.sprite_frames == null or not sprite.sprite_frames.has_animation(anim):
		return
	if sprite.animation != anim or not sprite.is_playing():
		sprite.play(anim)


func walk_to(target: Vector2, speed := -1.0) -> void:
	seated = false
	_target = target
	if speed > 0:
		walk_speed = speed
	_walk_time = position.distance_to(target) / maxf(walk_speed, 1.0) + 1.5
	await arrived


func follow(node: Node2D, distance := 18.0) -> void:
	_follow = node
	_follow_distance = distance


func stop_following() -> void:
	_follow = null
	face(facing)


func _physics_process(delta: float) -> void:
	if _target != Vector2.INF:
		_walk_time -= delta
		var to := _target - position
		if to.length() <= walk_speed * delta + 0.5 or _walk_time <= 0.0:
			if walk_through or to.length() <= walk_speed * delta + 0.5:
				position = _target
			_target = Vector2.INF
			velocity = Vector2.ZERO
			face(facing)
			arrived.emit()
			return
		velocity = to.normalized() * walk_speed
		_update_facing(to)
		if walk_through:
			position += velocity * delta
		else:
			move_and_slide()
		play_anim("walk_" + facing)
		return
	if _follow != null:
		var to := _follow.position - position
		if to.length() > _follow_distance:
			velocity = to.normalized() * minf(walk_speed * 1.3, (to.length() - _follow_distance) * 4.0 + 20.0)
			_update_facing(to)
			move_and_slide()
			play_anim("walk_" + facing)
		else:
			velocity = Vector2.ZERO
			play_anim("idle_" + facing)
		return
	if watch_claire and Scenes.claire != null and Scenes.claire.get_parent() == get_parent():
		if position.distance_to(Scenes.claire.position) < 70:
			var want := Scenes.claire.position - position
			var dir := ("right" if want.x > 0 else "left") if absf(want.x) > absf(want.y) else ("down" if want.y > 0 else "up")
			if dir != facing:
				face(dir)


func _update_facing(to: Vector2) -> void:
	if absf(to.x) > absf(to.y) * 1.3:
		facing = "right" if to.x > 0 else "left"
	else:
		facing = "down" if to.y > 0 else "up"


## Draws the sprite on whole game pixels even while walking between them (the game is drawn at
## 2x, so it could otherwise sit half a pixel off the room).
func _process(_delta: float) -> void:
	if sprite != null:
		sprite.position = position.round() - position
