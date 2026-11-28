extends CanvasLayer
## Big centred text on black, for the end of the chapter.

const FONT := preload("res://assets/fonts/tiny5.woff")

var _panel: Control
var _text := ""
var _alpha := 0.0


func _ready() -> void:
	layer = 8
	_panel = Control.new()
	_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	_panel.draw.connect(_draw_caption)
	add_child(_panel)


func show_text(text: String, fade := 1.5) -> void:
	_text = text
	var t := create_tween()
	t.tween_method(func(a: float) -> void: _alpha = a; _panel.queue_redraw(), 0.0, 1.0, fade)
	await t.finished


func hide_text(fade := 1.5) -> void:
	var t := create_tween()
	t.tween_method(func(a: float) -> void: _alpha = a; _panel.queue_redraw(), 1.0, 0.0, fade)
	await t.finished


func _draw_caption() -> void:
	if _alpha <= 0.0:
		return
	var lines := _text.split("\n")
	var y := 67.0 - lines.size() * 5.0
	for line in lines:
		var w := FONT.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
		_panel.draw_string(FONT, Vector2(roundf(120 - w / 2.0), roundf(y)), line, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.94, 0.9, 0.84, _alpha))
		y += 11
