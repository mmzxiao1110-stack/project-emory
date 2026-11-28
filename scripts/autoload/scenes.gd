extends Node
## Moves between rooms with a fade (autoload: Scenes).
##
## Rooms live in res://scenes/rooms/<room_id>.tscn. Claire is moved into the new room and
## put on its spawn point; the camera, lighting and background sounds follow the room.

signal room_changed(room: Node)
## The four-colour look is on (Project Settings > Emory > Four Colours; F8 in game).
signal palette_changed
var four_colours: bool = ProjectSettings.get_setting("emory/four_colours", true)

## How each time of day tints the world (rooms and characters, not the text box).
var PHASE_TINT := {
	"morning": Color(1, 1, 1),
	"school": Color(1, 1, 1),
	"afternoon": Color(1.0, 0.96, 0.9),
	"evening": Color(0.58, 0.5, 0.56),
	"night": Color(0.42, 0.44, 0.62),
}

var current_room: Node2D
var busy := false
var world: Node2D
var camera: Camera2D
var claire: CharacterBody2D
var fade: ColorRect
var tint: CanvasModulate


func _ready() -> void:
	# the evening darkness is Pixel Art Lighter's "Ambient" (tools/pixel_lighter/settings.json)
	var f := FileAccess.open("res://tools/pixel_lighter/settings.json", FileAccess.READ)
	if f != null:
		var s: Variant = JSON.parse_string(f.get_as_text())
		if s is Dictionary and s.has("evening_ambient"):
			var a: Array = s["evening_ambient"]
			PHASE_TINT["evening"] = Color(a[0], a[1], a[2])


func setup(p_world: Node2D, p_camera: Camera2D, p_claire: CharacterBody2D, p_fade: ColorRect, p_tint: CanvasModulate) -> void:
	world = p_world
	camera = p_camera
	claire = p_claire
	fade = p_fade
	tint = p_tint
	GameState.phase_changed.connect(func(_p: String) -> void: apply_tint(0.8))


func change_room(room_id: String, spawn := "", fade_time := 0.45) -> void:
	if busy:
		return
	busy = true
	await fade_out(fade_time)
	_swap(room_id, spawn)
	await get_tree().process_frame
	await fade_in(fade_time)
	busy = false
	if current_room.has_method("on_enter"):
		current_room.on_enter(spawn)


## Changes room while the screen is already black (for scene transitions inside cutscenes).
func swap_now(room_id: String, spawn := "") -> void:
	_swap(room_id, spawn)


func _swap(room_id: String, spawn: String) -> void:
	var scene: PackedScene = load("res://scenes/rooms/%s.tscn" % room_id)
	var room: Node2D = scene.instantiate()
	Occlusion.set_room(null, 0.0)   # the room picture turns it back on for angled rooms
	if claire.get_parent() != world:
		claire.reparent(world, false)
	if current_room != null:
		current_room.queue_free()
	world.add_child(room)
	current_room = room
	claire.reparent(room, false)
	if room.has_method("place_claire"):
		room.place_claire(claire, spawn)
	camera.room = room
	camera.set_bounds(Rect2i(Vector2i.ZERO, room.room_size))
	camera.reset_smoothing()
	apply_tint(0.0)
	Audio.set_ambience("night" if GameState.phase == "night" else room.ambience)
	room_changed.emit(room)


func apply_tint(time := 0.8) -> void:
	if tint == null:
		return
	var c: Color = PHASE_TINT.get(GameState.phase, Color.WHITE)
	if current_room != null and current_room.get("outdoors") and GameState.phase == "afternoon":
		c = Color(1.0, 0.93, 0.84)
	if time <= 0.0:
		tint.color = c
	else:
		create_tween().tween_property(tint, "color", c, time)
	# the light pictures aren't darkened by the tint (a lamp is as bright at night as by day)
	var undo := Color(1.0 / maxf(c.r, 0.05), 1.0 / maxf(c.g, 0.05), 1.0 / maxf(c.b, 0.05))
	if current_room != null and current_room.has_node("Sunlight"):
		var sun := current_room.get_node("Sunlight") as CanvasItem
		sun.visible = GameState.phase in ["morning", "school", "afternoon"]
		sun.modulate = undo
	if current_room != null and current_room.has_node("Lamplight"):
		var lamp := current_room.get_node("Lamplight") as CanvasItem
		lamp.visible = GameState.phase in ["evening", "night"]
		lamp.modulate = undo


func fade_out(time := 0.45) -> void:
	var t := create_tween()
	t.tween_property(fade, "color:a", 1.0, time)
	await t.finished


func fade_in(time := 0.45) -> void:
	var t := create_tween()
	t.tween_property(fade, "color:a", 0.0, time)
	await t.finished


## After Claire falls asleep (screen already black): the next morning, or the end of the chapter.
func next_day() -> void:
	await get_tree().create_timer(1.5).timeout
	if GameState.day >= 3:
		var caption := camera.get_parent().get_node("Caption")
		await caption.show_text("End of Chapter 1", 2.0)
		await get_tree().create_timer(3.0).timeout
		await caption.hide_text(2.0)
		await caption.show_text("Thank you for playing.", 2.0)
		return
	GameState.day += 1
	GameState.phase = "morning"
	Audio.play_music(Audio.CHAPTER_MUSIC, 3.0)
	swap_now("bedroom", "bed")
	await get_tree().create_timer(0.6).timeout
	await fade_in(1.6)
	current_room.on_enter("bed")
