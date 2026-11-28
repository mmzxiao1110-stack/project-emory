extends Control
## The root of the game.
##
## The world is drawn into a 240 x 135 SubViewport and scaled up by a whole number so every
## game pixel stays a crisp square, with black bars if the window doesn't divide evenly.
## The Overlay layer is drawn at full screen resolution (for 3D jumpscares, big pictures).
##
## For testing you can start anywhere: run with  -- --start=room:spawn:day:phase
## e.g.  godot --path . -- --start=downstairs:stairs:2:morning
## Add --walk=right --shots=<folder> to walk and save screenshots (tests/walk_and_shoot.gd).

const GAME_SIZE := Vector2i(240, 135)

@onready var game_view: SubViewportContainer = $GameView
@onready var viewport: SubViewport = $GameView/GameViewport


func _ready() -> void:
	get_viewport().size_changed.connect(_fit_game_view)
	apply_palette()
	_fit_game_view()
	Scenes.setup(viewport.get_node("World"), viewport.get_node("Camera"), viewport.get_node("World/Claire"),
		viewport.get_node("FadeLayer/Fade"), viewport.get_node("Tint"))
	var room := "bedroom"
	var spawn := "bed"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--start="):
			var parts := arg.trim_prefix("--start=").split(":")
			room = parts[0]
			spawn = parts[1] if parts.size() > 1 else ""
			GameState.day = int(parts[2]) if parts.size() > 2 else 1
			GameState.phase = parts[3] if parts.size() > 3 else "morning"
			if GameState.player_name == "":
				GameState.player_name = "Tester"
	if "--autoplay" in OS.get_cmdline_user_args():
		add_child(load("res://tests/chapter1_autoplay.gd").new())
	elif Array(OS.get_cmdline_user_args()).any(func(a: String) -> bool: return a.begins_with("--walk=")):
		add_child(load("res://tests/walk_and_shoot.gd").new())
	Audio.play_music(Audio.CHAPTER_MUSIC, 3.0)
	Scenes.swap_now(room, spawn)
	await get_tree().create_timer(0.6).timeout
	await Scenes.fade_in(1.6)
	if Scenes.current_room.has_method("on_enter"):
		Scenes.current_room.on_enter(spawn)


## The four-colour look (Arts of Win palette): on/off from Project Settings > Emory > Four
## Colours, and F8 flips it while playing to compare.
func apply_palette() -> void:
	var on: bool = Scenes.four_colours
	if on:
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/four_colours.gdshader")
		m.set_shader_parameter("game_size", Vector2(GAME_SIZE))
		game_view.material = m
	else:
		game_view.material = null


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F8:
		Scenes.four_colours = not Scenes.four_colours
		apply_palette()
		Scenes.palette_changed.emit()
	if event.is_action_pressed(&"toggle_fullscreen"):
		var fullscreen := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
		DisplayServer.window_set_mode(
			DisplayServer.WINDOW_MODE_WINDOWED if fullscreen else DisplayServer.WINDOW_MODE_FULLSCREEN
		)


func _fit_game_view() -> void:
	var window := get_viewport_rect().size
	var factor := maxi(1, mini(int(window.x) / GAME_SIZE.x, int(window.y) / GAME_SIZE.y))
	game_view.stretch_shrink = factor
	game_view.size = GAME_SIZE * factor
	game_view.position = ((window - game_view.size) / 2.0).floor()
