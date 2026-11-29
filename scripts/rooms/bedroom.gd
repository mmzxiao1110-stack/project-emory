extends Room
## Claire's bedroom: waking up, getting dressed, going to bed, and (day 3) hanging her painting.
## Day 4 (Chapter 2): the room has been tidied the way you would for an old person. Her painting
## is gone. After Mom won't let her leave, she lies down and waits for night.

const PYJAMAS := "res://assets/sprites/claire/spr_claire_child.json"
const DRESS := "res://assets/sprites/claire/spr_claire_dress.json"

var _sleeping: AnimatedSprite2D


func _ready() -> void:
	ambience = "bedroom"


func setup() -> void:
	var dressed: bool = GameState.get_flag(GameState.day_flag("dressed"))
	var bedtime: bool = GameState.get_flag(GameState.day_flag("bedtime"))
	claire.sheet = DRESS if (dressed and not bedtime) else PYJAMAS
	var choice := str(GameState.get_flag("chose_painting", ""))
	if choice != "" and GameState.get_flag("painting_hung") and GameState.day < 4:
		var n := get_node_or_null("kid_painting_" + choice) as CanvasItem
		if n != null:
			n.visible = true
	_sleeping = AnimatedSprite2D.new()
	_sleeping.sprite_frames = AsepriteSheet.load_frames("res://assets/sprites/claire/spr_claire_sleeping.json", Scenes.sprite_variant())
	_sleeping.centered = false
	_sleeping.offset = Vector2(-8, -12)
	_sleeping.position = marker("sleep")
	_sleeping.z_index = 5
	_sleeping.visible = false
	add_child(_sleeping)
	_sleeping.play("sleep")
	if GameState.phase == "morning" and not dressed:
		_show_sleeping(true)


func _show_sleeping(on: bool) -> void:
	_sleeping.visible = on
	claire.visible = not on
	lock(on)


func on_enter(spawn: String) -> void:
	if spawn == "bed" and GameState.phase == "morning" and not GameState.get_flag(GameState.day_flag("woke")):
		GameState.set_flag(GameState.day_flag("woke"))
		await wait(1.6)
		await say("wake")
		Audio.play("bed_rustle", -6.0)
		await wait(0.4)
		_show_sleeping(false)
		claire.face("down")
		await say("wake_up")


func interact(id: String) -> void:
	match id:
		"closet":
			if GameState.phase == "morning" and not GameState.get_flag(GameState.day_flag("dressed")):
				await say("closet_dress")
			else:
				await say("closet")
		"bed":
			if GameState.day == 4 and GameState.phase == "morning" and GameState.get_flag("d4_locked_in"):
				await say("bed_wait")
			elif GameState.phase == "evening":
				await say("bed_evening")
			else:
				await say("bed")
		"wall_spot":
			if GameState.day == 3 and GameState.phase == "evening" and str(GameState.get_flag("chose_painting", "")) != "" and not GameState.get_flag("painting_hung"):
				await say("hang_painting")
			else:
				await say("wall_spot")
		_:
			await super.interact(id)


func on_exit(id: String) -> void:
	if id != "door":
		return
	if GameState.phase == "morning" and not GameState.get_flag(GameState.day_flag("dressed")):
		await say("door_pyjamas")
		await claire.walk_to(claire.position + Vector2(4, -6), 30.0)
		return
	if GameState.phase == "evening" and GameState.day == 3 and str(GameState.get_flag("chose_painting", "")) != "" and not GameState.get_flag("painting_hung"):
		await say("door_painting")
		await claire.walk_to(claire.position + Vector2(4, -6), 30.0)
		return
	if GameState.phase == "evening":
		await say("door_bedtime")
		await claire.walk_to(claire.position + Vector2(4, -6), 30.0)
		return
	if GameState.phase == "night":
		# creeping out while Mom sleeps: no door sound
		Scenes.change_room(Scenes.downstairs_room(), "stairs")
		return
	Audio.play("door_open", -6.0)
	Scenes.change_room(Scenes.downstairs_room(), "stairs")


func do_action(action: String) -> void:
	match action:
		"get_dressed":
			lock(true)
			Audio.play("closet_open", -4.0)
			await Scenes.fade_out(0.4)
			Audio.play("dress_rustle", -4.0)
			await wait(1.2)
			GameState.set_flag(GameState.day_flag("dressed"))
			claire.sheet = DRESS
			Audio.play("closet_close", -6.0)
			await wait(0.3)
			await Scenes.fade_in(0.4)
			lock(false)
		"hang_painting":
			lock(true)
			Audio.play("paper", -4.0)
			await wait(0.3)
			Audio.play("tape", -4.0)
			GameState.set_flag("painting_hung")
			var n := get_node_or_null("kid_painting_" + str(GameState.get_flag("chose_painting", ""))) as CanvasItem
			if n != null:
				n.visible = true
			await wait(0.4)
			lock(false)
		"sleep":
			await _go_to_sleep()
		"wait_for_night":
			await _wait_for_night()


func _go_to_sleep() -> void:
	lock(true)
	await Scenes.fade_out(0.6)
	GameState.set_flag(GameState.day_flag("bedtime"))
	claire.sheet = PYJAMAS
	Audio.play("dress_rustle", -8.0)
	await wait(0.8)
	Audio.play("bed_rustle", -6.0)
	GameState.phase = "night"
	Scenes.apply_tint(0.0)
	Audio.set_ambience("night")
	_show_sleeping(true)
	await Scenes.fade_in(1.2)
	await wait(2.5)
	# the music fades as she falls asleep (on day 3 it's Mom's piano from downstairs)
	await Audio.stop_music(6.0)
	await wait(1.0)
	await Scenes.fade_out(2.0)
	# the rest happens outside this room, which is about to be replaced
	Scenes.next_day()


## Day 4: she lies down in her clothes and pretends to sleep until Mom goes to bed.
func _wait_for_night() -> void:
	lock(true)
	await claire.walk_to(marker("bed"), 40.0)
	await Scenes.fade_out(0.8)
	Audio.play("bed_rustle", -6.0)
	_show_sleeping(true)
	GameState.phase = "evening"
	Scenes.apply_tint(0.0)
	await wait(0.6)
	await Scenes.fade_in(1.0)
	await wait(1.5)
	await Scenes.fade_out(2.0)
	GameState.phase = "night"
	Scenes.apply_tint(0.0)
	Audio.set_ambience("night")
	await wait(1.0)
	await Scenes.fade_in(2.0)
	Audio.play("door_open", -14.0)
	await say("mom_goodnight")
	await wait(2.5)
	Audio.play("bed_rustle", -6.0)
	_show_sleeping(false)
	claire.face("down")
	await say("night_awake")
	lock(false)
