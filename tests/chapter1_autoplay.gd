extends Node
## Plays through Chapter 1 (days 1 to 3) and Chapter 2 (day 4) by itself, as a test.
##
##   godot --path . -- --autoplay                 (add --shots=<folder> to save screenshots)
##
## It walks the street for real (holding the arrow key), and interacts with things the
## way a player would, answering choices automatically. Any error shows in the output; at
## the end it prints how long each street walk took and "AUTOPLAY FINISHED".

var shots_dir := ""
var _shot := 0
var walk_times := []


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shots="):
			shots_dir = arg.trim_prefix("--shots=")
			DirAccess.make_dir_recursive_absolute(shots_dir)
	_run.call_deferred()


func box() -> Node:
	return Scenes.camera.get_parent().get_node("DialogueBox")


func room() -> Node:
	return Scenes.current_room


func claire() -> CharacterBody2D:
	return Scenes.claire


func wait(t: float) -> void:
	await get_tree().create_timer(t).timeout


func idle() -> void:
	# wait until no dialogue, cutscene or fade is running
	for i in 600:
		if not Dialogue.active and not Scenes.busy and not claire().cutscene:
			return
		await wait(0.05)
	push_error("AUTOPLAY: stuck waiting (room %s, day %d, %s)" % [room().room_id, GameState.day, GameState.phase])


func wait_room(id: String) -> void:
	for i in 1200:
		if room() != null and room().room_id == id and not Scenes.busy:
			await idle()
			return
		await wait(0.05)
	push_error("AUTOPLAY: never reached room " + id)


func shot(label: String) -> void:
	if shots_dir == "":
		return
	await RenderingServer.frame_post_draw
	var img := Scenes.camera.get_viewport().get_texture().get_image()
	_shot += 1
	img.save_png("%s/%02d_d%d_%s.png" % [shots_dir, _shot, GameState.day, label])


## Interact as a player would: stand on the spot, then press interact.
func use(id: String, choices: Array = []) -> void:
	await idle()
	box().auto_choices.assign(choices)
	print("  > %s (day %d, %s, %s)" % [id, GameState.day, GameState.phase, room().room_id])
	var area: Area2D = null
	for a in get_tree().get_nodes_in_group("interactable"):
		if a.id == id and room().is_ancestor_of(a):
			area = a
			break
	if area != null:
		var shape := area.get_node_or_null("Shape") as CollisionPolygon2D
		if shape != null:
			var c := Vector2.ZERO
			for p in shape.polygon:
				c += p
			claire().position = area.position + c / shape.polygon.size()
		else:
			claire().position = area.global_position - room().global_position + Vector2(0, 6)
	await room().interact(id)
	await idle()


func exit(id: String) -> void:
	await idle()
	print("  > exit %s" % id)
	await room().on_exit(id)
	await wait(0.2)


func walk(direction: String, room_after: String) -> void:
	await idle()
	var start := Time.get_ticks_msec()
	var x0 := claire().position.x
	Input.action_press("move_" + direction)
	for i in 2400:
		await wait(0.05)
		# day 3's walk is three scenes; keep walking through the changes
		if room() != null and room().room_id == room_after:
			break
		if i == 100:
			await shot("street_walk")
	Input.action_release("move_" + direction)
	var secs := (Time.get_ticks_msec() - start) / 1000.0
	walk_times.append("day %d %s: %.1f s" % [GameState.day, direction, secs])
	print("  walked %s for %.1f s (from x=%d)" % [direction, secs, x0])
	await wait_room(room_after)


func _run() -> void:
	box().auto = true
	Scenes.camera.get_parent().get_node("Worksheet").auto_name = "Jerry"
	await wait(3.0)
	for day in (range(GameState.day, 4) if GameState.day < 4 else []):
		print("==== DAY %d ====" % day)
		await wait_room("bedroom")
		await shot("bedroom_morning")
		await use("closet", [0])
		await use("monet")
		await exit("door")
		await wait_room("downstairs")
		await shot("downstairs_morning")
		if day == 2:
			await use("bookshelf", [0])
		await use("clock")
		await use("family_photo")
		await room().interact("marie")
		await idle()
		await exit("front_door")
		await wait_room("street")
		await shot("street_start")
		await walk("right", "classroom")
		await shot("classroom")
		await use("emory")
		await use("claire_desk", [[0, 1, 0], [], [1]][day - 1])
		if day == 2:
			await wait_room("street")
			await shot("street_home_with_anna")
			await walk("left", "garden")
			await shot("garden_tag")
			for k in 3:
				var anna: Node2D = room().anna
				if anna == null:
					break
				await wait(1.3)
				claire().position = anna.position + Vector2(3, 0)
				await wait(0.2)
			await wait(1.0)
			await idle()
			await exit("back_door_exit")
			await wait_room("downstairs")
			await shot("dinner_with_anna")
			await use("table")
		else:
			await wait_room("downstairs")
			await shot("downstairs_afternoon")
			if day == 1:
				await use("tv", [0])
			else:
				box().auto_choices.assign([0])
				await room().interact("marie")
				await idle()
			await shot("evening")
			await use("table")
		await shot("after_dinner")
		await use("stairs")
		await wait_room("bedroom")
		if day == 3:
			await use("wall_spot", [0])
			await shot("painting_hung")
		await use("bed", [0])
		await wait(12.0)
	await _day4()
	await wait(8.0)
	await shot("end_card")
	print("WALK TIMES: ", walk_times)
	print("AUTOPLAY FINISHED  name=%s  showtell=%s  painting=%s" % [GameState.player_name, GameState.get_flag("chose_showtell", "-"), GameState.get_flag("chose_painting", "-")])
	get_tree().quit()


## Chapter 2: the tidy room, breakfast (the house rearranges), the locked door, waiting for
## night, finding the key and leaving.
func _day4() -> void:
	print("==== DAY 4 ====")
	await wait_room("bedroom")
	await shot("bedroom_tidy")
	await use("closet", [0])
	await use("cabinet")
	await exit("door")
	await wait_room("downstairs")
	await shot("downstairs_before")
	await use("marie", [0])
	await idle()
	if not room().scene_file_path.ends_with("downstairs_moved.tscn"):
		push_error("AUTOPLAY: the house did not rearrange during breakfast")
	await shot("downstairs_after_breakfast")
	await exit("front_door")
	await use("stairs")
	await wait_room("bedroom")
	await use("bed", [0])
	await idle()
	await shot("night_bedroom")
	await exit("door")
	await wait_room("downstairs")
	await shot("night_downstairs")
	await use("marie")
	await use("coats")
	await use("piano_bench")
	if not GameState.get_flag("d4_key"):
		push_error("AUTOPLAY: no key")
	await exit("front_door")
