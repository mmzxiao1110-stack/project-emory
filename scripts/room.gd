class_name Room
extends Node2D
## Base for every room. The scene (often generated) provides the art, walls, spots and
## markers; a script extending this one tells the story that happens there.
##
## Spots (under the "Spots" node, made by the generators):
##   Interact_<id>  an Interactable; walking up and pressing interact calls interact(id)
##   Exit_<id>      an ExitArea; walking into it calls on_exit(id)
##   Spawn_<name>   where Claire appears when entering from somewhere
##   Mark_<name>    a named position (where people stand, sit...)

@export var room_id := ""
@export var room_size := Vector2i(240, 135)
@export var room_yaw_degrees := 20.0
@export var depth_scale := 0.643
## Footstep sound when not standing on a marked floor area: carpet, wood, tile, concrete, grass.
@export var default_surface := "carpet"
## Side-on rooms (the street): Claire only walks left and right.
@export var side_scroll := false
## Background sounds: house, bedroom, street, class, garden (see Audio.AMBIENCE).
@export var ambience := "house"
@export var outdoors := false
## Where the floor's (0, 0) corner is in the room's pixels (written by the generator), used to
## work out which part of the floor Claire is standing on.
@export var floor_origin := Vector2.ZERO
## Height parallax: how much tall things lean and slide as the camera moves (0 = none).
@export var depth_strength := 0.0022

var claire: CharacterBody2D
var npcs := {}


## The floor position (x along the back wall, z toward the viewer, in room units) under a
## point of the room's pixels. The inverse of the generator's camera.
func floor_point(p: Vector2) -> Vector2:
	var yaw := deg_to_rad(room_yaw_degrees)
	var sx := p.x - floor_origin.x
	var sy := (p.y - floor_origin.y) / maxf(depth_scale, 0.01)
	return Vector2(sx * cos(yaw) + sy * sin(yaw), -sx * sin(yaw) + sy * cos(yaw))


func dialogue_file() -> String:
	return "res://dialogue/%s.txt" % room_id


func place_claire(c: CharacterBody2D, spawn: String) -> void:
	claire = c
	c.room_yaw_degrees = room_yaw_degrees
	c.depth_scale = depth_scale
	c.side_scroll = side_scroll
	c.default_surface = default_surface
	var marker := get_node_or_null("Spots/Spawn_" + spawn) as Marker2D
	if marker == null:
		for child in get_node("Spots").get_children():
			if child.name.begins_with("Spawn_"):
				marker = child
				break
	if marker != null:
		c.position = marker.position
		c.face(str(marker.get_meta("facing", "down")))
	setup()


## Override: set up people and things for today (called before the fade-in).
func setup() -> void:
	pass


## Override: called once the fade-in is done (start cutscenes here).
func on_enter(_spawn: String) -> void:
	pass


## Called when Claire interacts with Interact_<id>. Plays the best dialogue section by default.
func interact(id: String) -> void:
	await say(id)


## Called when Claire walks into Exit_<id>.
func on_exit(_id: String) -> void:
	pass


## Called by [do ...] in dialogue.
func do_action(_action: String) -> void:
	pass


## Plays the most fitting dialogue section for today (id.d2.evening, id.d2, id.evening, id).
func say(id: String) -> void:
	var section := Dialogue.resolve(dialogue_file(), id)
	if section != "":
		await Dialogue.play(dialogue_file(), section)


func marker(name: String) -> Vector2:
	var m := get_node_or_null("Spots/Mark_" + name) as Node2D
	if m == null:
		m = get_node_or_null("Spots/Spawn_" + name) as Node2D
	return m.position if m != null else Vector2.ZERO


func spot(kind: String, id: String) -> Area2D:
	return get_node_or_null("Spots/%s_%s" % [kind, id]) as Area2D


## Adds a person to the room at a marker (or position), facing a direction.
func add_npc(id: String, sheet: String, at: Variant, facing := "down", talk_id := "") -> NPC:
	var npc := NPC.new()
	npc.name = id.capitalize().replace(" ", "")
	npc.npc_id = id
	npc.sheet = sheet
	npc.talk_id = talk_id if talk_id != "" else id
	npc.room_yaw_degrees = room_yaw_degrees
	npc.depth_scale = depth_scale
	add_child(npc)
	npc.position = marker(at) if at is String else at
	npc.face(facing)
	npcs[id] = npc
	return npc


## Locks or unlocks Claire's movement during cutscenes.
func lock(locked := true) -> void:
	if claire != null:
		claire.cutscene = locked


func wait(seconds: float) -> void:
	await get_tree().create_timer(seconds).timeout
