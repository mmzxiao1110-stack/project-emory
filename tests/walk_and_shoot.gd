extends Node
## Test helper: holds an arrow key and saves a screenshot every so often.
##
##   godot --path . -- --start=street:home:1:morning --walk=right --shots=<folder> [--every=1.0]
##
## Dialogue advances by itself. Quits when the room changes or after 60 seconds.

var direction := "right"
var shots_dir := ""
var every := 1.0


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--walk="):
			direction = arg.trim_prefix("--walk=")
		elif arg.begins_with("--shots="):
			shots_dir = arg.trim_prefix("--shots=")
			DirAccess.make_dir_recursive_absolute(shots_dir)
		elif arg.begins_with("--every="):
			every = float(arg.trim_prefix("--every="))
	_run.call_deferred()


func _run() -> void:
	var box := Scenes.camera.get_parent().get_node("DialogueBox")
	box.auto = true
	await get_tree().create_timer(2.5).timeout
	var room := Scenes.current_room
	while Dialogue.active:
		await get_tree().create_timer(0.1).timeout
	Input.action_press("move_" + direction)
	var n := 0
	var t := 0.0
	while t < 60.0 and Scenes.current_room == room and not Scenes.busy:
		await RenderingServer.frame_post_draw
		if shots_dir != "":
			# the whole window (with the four-colour filter), shrunk back to game pixels
			var img := get_tree().root.get_texture().get_image()
			var view := get_tree().root.get_node("Main/GameView") as Control
			if view != null:
				img = img.get_region(Rect2i(Vector2i(view.position), Vector2i(view.size)))
				img.resize(240, 135, Image.INTERPOLATE_NEAREST)
			img.save_png("%s/walk_%03d.png" % [shots_dir, n])
			n += 1
		await get_tree().create_timer(every).timeout
		t += every
	Input.action_release("move_" + direction)
	print("WALK DONE after %.1f s, x=%d" % [t, Scenes.claire.position.x])
	get_tree().quit()
