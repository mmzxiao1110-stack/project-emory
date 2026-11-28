extends Room
## The back garden. On day 2, Claire and Anna play tag here after school.

const ANNA := "res://assets/sprites/anna/spr_anna.json"

var anna: NPC
var _tagging := false
var _catches := 0
var _cooldown := 0.0
var _anna_target := Vector2.ZERO
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	ambience = "garden"
	outdoors = true
	_rng.randomize()


func setup() -> void:
	if GameState.day == 2 and GameState.phase == "afternoon" and not GameState.get_flag("d2_tag_done"):
		anna = add_npc("anna", ANNA, claire.position + Vector2(-16, 4), "left")


func on_enter(spawn: String) -> void:
	if anna != null and spawn == "gate":
		await say("anna_tag_start")


func interact(id: String) -> void:
	if id == "anna" and _tagging:
		return
	await super.interact(id)


func on_exit(id: String) -> void:
	if id != "back_door_exit":
		return
	if anna != null and not GameState.get_flag("d2_tag_done"):
		await say("not_yet_tag")
		await claire.walk_to(claire.position + Vector2(0, 8), 30.0)
		return
	Audio.play("door_open", -6.0)
	if GameState.day == 2 and GameState.get_flag("d2_tag_done"):
		GameState.phase = "evening"
	Scenes.change_room("downstairs", "back_door")


func do_action(action: String) -> void:
	match action:
		"start_tag":
			_tagging = true
			_catches = 0
			anna.walk_through = false
			anna.set_talkable(false)
			_pick_anna_target()
		"anna_inside":
			if anna != null:
				anna.set_talkable(false)
				anna.walk_through = true
				await anna.walk_to(marker("back_door"), 48.0)
				Audio.play("door_open", -8.0)
				anna.queue_free()
				anna = null


func _pick_anna_target() -> void:
	# somewhere on the lawn away from Claire
	var best := Vector2.ZERO
	var best_d := -1.0
	for i in 8:
		var p := Vector2(_rng.randf_range(40, 210), _rng.randf_range(70, 140))
		var d := p.distance_to(claire.position)
		if d > best_d:
			best_d = d
			best = p
	_anna_target = best
	anna.walk_to(_anna_target, 40.0)


func _physics_process(delta: float) -> void:
	if not _tagging or anna == null:
		return
	_cooldown = maxf(0.0, _cooldown - delta)
	var d := anna.position.distance_to(claire.position)
	if d < 22.0 and _cooldown <= 0.0 and anna.position.distance_to(_anna_target) < 12.0:
		_pick_anna_target()
	if d < 9.0 and _cooldown <= 0.0:
		_catches += 1
		_cooldown = 1.2
		Audio.play("tag", -6.0, 0.05)
		if _catches >= 3:
			_tagging = false
			_finish_tag()
		else:
			_pick_anna_target()


func _finish_tag() -> void:
	anna.walk_to(anna.position, 1.0)
	GameState.set_flag("d2_tag_done")
	anna.set_talkable(true)
	anna.face_toward(claire.position)
	await say("tag_done")
