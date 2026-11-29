extends Room
## Downstairs: breakfast with Mom, show-and-tell (day 2), TV after school (day 1),
## Mom at the piano (day 3), dinner every evening (with Anna on day 2).
##
## The ground floor doesn't quite make sense: the stairs come down into the kitchen, the
## front door is only reachable through the living room and the piano room, the study has
## no door you can open, and the long hallway stops at a wall.
##
## Day 4 (Chapter 2): Mom (who is really Anna, though the player doesn't know it) looks a little
## different. While Claire eats breakfast the house rearranges itself: the screen is dark for
## a moment and this scene is swapped for downstairs_moved, where everything Claire could see
## from the table is exactly the same and everything else has moved. Both doors are locked
## and Mom won't let her go to school. At night, with Mom asleep in the armchair by the front
## door, she searches the house for the key (in the piano bench: the piano never moves).

const MARIE := "res://assets/sprites/marie/spr_marie.json"
const MARIE_PIANO := "res://assets/sprites/marie/spr_marie_piano.json"
const ANNA := "res://assets/sprites/anna/spr_anna.json"
## Mom on day 4: the same, but not quite (greying hair pinned up, a cardigan, no apron).
const MARIE_ODD := "res://assets/sprites/marie/spr_marie_odd.json"

var marie: NPC
var anna: NPC
var _tv_glow: Tween
var _snore: Timer


func _ready() -> void:
	ambience = "house"


## True in the rearranged house (day 4, after breakfast).
func is_moved() -> bool:
	return scene_file_path.ends_with("downstairs_moved.tscn")


func setup() -> void:
	var phase := GameState.phase
	var day := GameState.day
	if day >= 4:
		_setup_day4()
		return
	if phase == "morning":
		marie = add_npc("marie", MARIE, "marie_stove", "down")
	elif phase == "afternoon" and day == 3:
		marie = _marie_at_piano()
		marie.play_anim("play")
		Audio.play_music(Audio.PIANO_MUSIC, 2.0, -6.0)
	elif phase == "afternoon":
		marie = add_npc("marie", MARIE, "marie_stove", "down")
	elif phase == "evening":
		if GameState.get_flag(GameState.day_flag("dinner")):
			if day == 3:
				marie = _marie_at_piano()
				Audio.play_music(Audio.PIANO_MUSIC, 2.0, -6.0)
			else:
				marie = add_npc("marie", MARIE, "marie_stove", "down")
		else:
			marie = add_npc("marie", MARIE, "marie_table", "down")
			marie.sit("down")
			if day == 2:
				anna = add_npc("anna", ANNA, "anna_table", "down")
				anna.sit("down")


func _setup_day4() -> void:
	if GameState.phase == "night":
		# asleep in the armchair, right beside the front door
		marie = add_npc("marie", MARIE_ODD, "marie_sleep", "down")
		marie.sit("down")
		_snore = Timer.new()
		_snore.wait_time = 4.2
		_snore.autostart = true
		_snore.timeout.connect(func() -> void: Audio.play("snore", -18.0))
		add_child(_snore)
	elif is_moved():
		marie = add_npc("marie", MARIE_ODD, "marie_stove", "down")
	else:
		marie = add_npc("marie", MARIE_ODD, "marie_stove", "down")


func on_enter(spawn: String) -> void:
	var day := GameState.day
	if day == 4 and GameState.phase == "night" and not GameState.get_flag("d4_night_down"):
		GameState.set_flag("d4_night_down")
		await say("night_downstairs")
		return
	if spawn == "front_door" and GameState.phase == "afternoon":
		if day == 1 and not GameState.get_flag("d1_home_talk"):
			GameState.set_flag("d1_home_talk")
			await say("home_from_school")
		elif day == 3 and not GameState.get_flag("d3_hear_piano"):
			GameState.set_flag("d3_hear_piano")
			await say("hear_piano")
	elif spawn == "back_door" and GameState.phase == "evening" and day == 2 and not GameState.get_flag("d2_dinner_call"):
		GameState.set_flag("d2_dinner_call")
		await say("dinner_with_anna_call")


func interact(id: String) -> void:
	match id:
		"marie":
			if GameState.phase == "morning" and not GameState.get_flag(GameState.day_flag("breakfast")):
				await say("marie_breakfast")
			else:
				await say("marie")
		"table":
			if GameState.phase == "morning" and not GameState.get_flag(GameState.day_flag("breakfast")):
				await say("table_breakfast")
			elif GameState.phase == "evening" and not GameState.get_flag(GameState.day_flag("dinner")):
				await say("table_dinner")
			else:
				await say("table")
		"stairs":
			await _go_upstairs()
		"tv":
			if GameState.day == 1 and GameState.phase == "afternoon" and not GameState.get_flag("d1_tv"):
				await say("tv_watch")
			else:
				await say("tv")
		"bookshelf", "music_box":
			await _maybe_show_and_tell(id)
		"piano":
			if GameState.phase in ["afternoon", "evening"] and GameState.day == 3 and marie != null and marie.sheet == MARIE_PIANO:
				await say("piano_listen")
			elif GameState.day == 2 and GameState.phase == "morning" and not GameState.get_flag("d2_showtell"):
				await say("piano_book")
			else:
				Audio.play("piano_key", -6.0, 0.0)
				await say("piano")
		"anna":
			await say("anna")
		"piano_bench":
			if GameState.day == 4 and GameState.phase == "night" and not GameState.get_flag("d4_key"):
				await say("piano_bench_key")
			else:
				await say("piano_bench")
		_:
			await super.interact(id)


func _maybe_show_and_tell(id: String) -> void:
	if GameState.day == 2 and GameState.phase == "morning" and not GameState.get_flag("d2_showtell"):
		await say(id + "_showtell")
	else:
		await say(id)


func on_exit(id: String) -> void:
	match id:
		"stairs_up":
			await _go_upstairs()
		"front_door":
			if GameState.day == 4:
				await _front_door_day4()
				return
			if GameState.phase == "morning":
				if not GameState.get_flag(GameState.day_flag("breakfast")):
					await say("leave_no_breakfast")
					await _step_back()
					return
				if GameState.day == 2 and not GameState.get_flag("d2_showtell"):
					await say("leave_no_showtell")
					await _step_back()
					return
				Audio.play("front_door", -4.0)
				Scenes.change_room("street", "home")
			else:
				await say("front_door_later")
				await _step_back()
		"back_door":
			if GameState.day == 4:
				Audio.play("door_locked", -4.0)
				await say("back_door_locked")
				await _step_back()
				return
			Audio.play("door_open", -6.0)
			Scenes.change_room("garden", "back_door")


func _step_back() -> void:
	# a small step back the way she came
	var dir: Vector2 = {"down": Vector2.UP, "up": Vector2.DOWN, "left": Vector2.RIGHT, "right": Vector2.LEFT}[claire.facing]
	await claire.walk_to(claire.position + dir * 6.0, 30.0)


func _go_upstairs() -> void:
	if GameState.day == 4 and (GameState.get_flag("d4_breakfast") or GameState.phase == "night"):
		Audio.play("step_stairs", -10.0 if GameState.phase == "night" else -6.0)
		Scenes.change_room("bedroom", "door")
		return
	if GameState.phase == "morning":
		await say("stairs_morning")
		return
	if GameState.phase == "afternoon":
		await say("stairs_afternoon")
		return
	if GameState.phase == "evening" and not GameState.get_flag(GameState.day_flag("dinner")):
		await say("stairs_before_dinner")
		return
	Audio.play("step_stairs", -6.0)
	Scenes.change_room("bedroom", "door")


func do_action(action: String) -> void:
	match action:
		"breakfast":
			await _sit_and_eat("breakfast")
		"dinner":
			await _sit_and_eat("dinner")
		"watch_tv":
			await _watch_tv()
		"listen_piano":
			await _listen_piano()
		"take_shell":
			_take("shell")
		"take_music_box":
			_take("music_box")
		"take_piano_book":
			_take("piano_book")
		"take_key":
			GameState.set_flag("d4_key")
			Audio.play("keys", -8.0)
		"leave_house":
			await _leave_house()
		"anna_leaves":
			if anna != null:
				# out through the mudroom and the back door, the way she came in
				anna.set_talkable(false)
				for m in ["dining_door", "mudroom_middle", "back_door_in"]:
					await anna.walk_to(marker(m), 46.0)
				Audio.play("door_open", -8.0)
				anna.queue_free()
				anna = null


func _take(item: String) -> void:
	GameState.set_flag("chose_showtell", item)
	GameState.set_flag("d2_showtell")
	Audio.play("pickup", -6.0)


func _sit_and_eat(meal: String) -> void:
	lock(true)
	await claire.walk_to(marker("claire_table") + Vector2(0, 2), 44.0)
	Audio.play("chair_scrape", -8.0)
	await claire.sit("up")
	await wait(0.3)
	if marie != null and marie.position.distance_to(marker("marie_table")) < 4.0:
		marie.sit("down")
	elif marie != null:
		marie.face("down")
	await say(meal + "_talk")
	await Scenes.fade_out(0.6)
	for i in 5:
		Audio.play("cutlery", -10.0, 0.15)
		await wait(0.45)
	GameState.set_flag(GameState.day_flag(meal))
	if GameState.day == 4 and meal == "breakfast" and not is_moved():
		# while the screen is dark the house rearranges itself; the new scene carries on
		GameState.set_flag("d4_moved")
		Scenes.swap_now("downstairs_moved", "table")
		Scenes.current_room.after_breakfast_moved()
		return
	if meal == "dinner":
		GameState.phase = "evening"
		if GameState.day == 3 and marie != null:
			# after dinner Mom goes back to the piano
			marie.queue_free()
			marie = _marie_at_piano()
			Audio.play_music(Audio.PIANO_MUSIC, 2.0, -6.0)
	await wait(0.3)
	await Scenes.fade_in(0.6)
	await say(meal + "_after")
	lock(false)


func _watch_tv() -> void:
	lock(true)
	await claire.walk_to(marker("claire_tv"), 44.0)
	claire.face("up")
	Audio.play("tv_on", -4.0)
	var tv := get_node_or_null("tv") as CanvasItem
	var show := Audio.play("tv_show", -10.0, 0.0)
	_tv_glow = create_tween().set_loops()
	if tv != null:
		_tv_glow.tween_property(tv, "modulate", Color(1.25, 1.3, 1.35), 0.15)
		_tv_glow.tween_property(tv, "modulate", Color(1.05, 1.1, 1.15), 0.2)
	Audio.music_volume(-16.0, 1.0)
	await say("tv_show")
	await wait(2.0)
	await Scenes.fade_out(1.0)
	if show != null:
		show.stop()
	_tv_glow.kill()
	if tv != null:
		tv.modulate = Color.WHITE
	Audio.play("tv_off", -6.0)
	Audio.music_volume(-8.0, 1.0)
	GameState.set_flag("d1_tv")
	GameState.phase = "evening"
	# Mom has set the table
	if marie != null:
		marie.position = marker("marie_table")
		marie.sit("down")
	await wait(0.6)
	await Scenes.fade_in(1.0)
	await say("dinner_call")
	lock(false)


func _listen_piano() -> void:
	lock(true)
	await claire.walk_to(marker("claire_listen"), 40.0)
	claire.face_toward(marie.position)
	await say("piano_listening")
	await wait(3.0)
	await Scenes.fade_out(1.5)
	GameState.set_flag("d3_listened")
	GameState.phase = "evening"
	marie.queue_free()
	marie = add_npc("marie", MARIE, "marie_table", "down")
	Audio.stop_music(2.0)
	await wait(0.6)
	await Scenes.fade_in(1.0)
	await say("dinner_call")
	lock(false)


## Mom sitting at the piano, playing. She sits in front of the keys, so she's drawn over the piano.
func _marie_at_piano() -> NPC:
	var m := add_npc("marie", MARIE_PIANO, "marie_piano", "right")
	m.z_index = 2
	m.play_anim("play")
	return m


# ------------------------------------------------------------------ day 4
## The rest of breakfast, in the rearranged house (it looks exactly the same from the table).
func after_breakfast_moved() -> void:
	lock(true)
	claire.position = marker("claire_table") + Vector2(0, 2)
	await claire.sit("up")
	if marie != null:
		marie.position = marker("marie_table")
		marie.sit("down")
	await wait(0.5)
	await Scenes.fade_in(0.6)
	await say("breakfast_after")
	if marie != null:
		marie.position = marker("marie_stove")
		marie.face("down")
	lock(false)


func _front_door_day4() -> void:
	if GameState.phase == "night":
		if GameState.get_flag("d4_key"):
			await say("front_door_key")
		else:
			Audio.play("door_locked", -10.0)
			await say("front_door_night")
			await _step_back()
		return
	if not GameState.get_flag("d4_breakfast"):
		await say("leave_no_breakfast")
		await _step_back()
		return
	Audio.play("door_locked", -4.0)
	if GameState.get_flag("d4_locked_in"):
		await say("front_door_locked_again")
		await _step_back()
		return
	await _step_back()
	# Mom heard the door; she calls from the kitchen
	lock(true)
	await say("front_door_locked")
	GameState.set_flag("d4_locked_in")
	lock(false)


func _leave_house() -> void:
	lock(true)
	await claire.walk_to(marker("claire_door"), 30.0)
	claire.face("right")
	Audio.play("keys", -10.0)
	await wait(0.6)
	Audio.play("unlock", -8.0)
	await wait(1.0)
	if _snore != null:
		_snore.stop()
	await say("leaving")
	Audio.play("front_door", -10.0)
	await Scenes.fade_out(2.5)
	GameState.set_flag("d4_left_house")
	Audio.set_ambience("night")
	await Scenes.the_end()
