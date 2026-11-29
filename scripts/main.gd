extends Control
## The root of the game.
##
## The game is 240 x 135 game pixels, drawn at twice that (480 x 270, RESOLUTION) and scaled up
## by a whole number, so the camera can zoom by halves (1.5x) and every art pixel still comes out
## as a whole number of screen pixels (9 in a 1440 x 810 window, 12 in 1920 x 1080). Black bars
## fill the rest if the window doesn't divide evenly. The dialogue box, worksheet, captions and
## fade are drawn at 2x so they look the same as before.
## The Overlay layer is drawn at full screen resolution (for 3D jumpscares, big pictures).
##
## For testing you can start anywhere: run with  -- --start=room:spawn:day:phase
## e.g.  godot --path . -- --start=downstairs:stairs:2:morning
## Add --walk=right --shots=<folder> to walk and save screenshots (tests/walk_and_shoot.gd).

const GAME_SIZE := Vector2i(240, 135)
const RESOLUTION := 2

@onready var game_view: SubViewportContainer = $GameView
@onready var viewport: SubViewport = $GameView/GameViewport


func _ready() -> void:
	get_viewport().size_changed.connect(_fit_game_view)
	_fit_game_view()
	for layer in ["DialogueBox", "Worksheet", "FadeLayer", "Caption"]:
		(viewport.get_node(layer) as CanvasLayer).scale = Vector2.ONE * RESOLUTION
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
	Scenes.swap_now(room, spawn)
	await get_tree().create_timer(0.6).timeout
	await Scenes.fade_in(1.6)
	if Scenes.current_room.has_method("on_enter"):
		Scenes.current_room.on_enter(spawn)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F8:
		# F8: flip between the Monet look and the original colours
		Scenes.look = "full" if Scenes.look == "monet" else "monet"
		Scenes.palette_changed.emit()
		Scenes.apply_tint(0.0)
	if event.is_action_pressed(&"toggle_fullscreen"):
		var fullscreen := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
		DisplayServer.window_set_mode(
			DisplayServer.WINDOW_MODE_WINDOWED if fullscreen else DisplayServer.WINDOW_MODE_FULLSCREEN
		)


func _fit_game_view() -> void:
	var window := get_viewport_rect().size
	var factor := maxi(1, mini(int(window.x) / GAME_SIZE.x, int(window.y) / GAME_SIZE.y))
	var shrink := maxi(1, factor / RESOLUTION)
	game_view.stretch_shrink = shrink
	game_view.size = GAME_SIZE * RESOLUTION * shrink
	game_view.position = ((window - game_view.size) / 2.0).floor()
