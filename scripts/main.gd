extends Control
## The root of the game.
##
## The world is drawn into a 320 x 180 SubViewport and scaled up by a whole number
## (2x, 3x, 4x...) so every game pixel stays a crisp square, centred with black bars
## if the window doesn't divide evenly.
##
## Anything in the Overlay layer is drawn at the screen's full resolution on top of
## the pixel game. That's where the 3D jumpscares and full-size illustrations will go.

const GAME_SIZE := Vector2i(320, 180)

@onready var game_view: SubViewportContainer = $GameView


func _ready() -> void:
	get_viewport().size_changed.connect(_fit_game_view)
	_fit_game_view()


func _unhandled_input(event: InputEvent) -> void:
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
