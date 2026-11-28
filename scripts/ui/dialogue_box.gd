extends CanvasLayer
## The text box at the bottom of the pixel screen, driven by Dialogue.
## say() types out a line, ask() shows choices and returns the one picked,
## show_picture() shows an image in a paper frame above the box.
##
## Interact (Z / Enter / Space) shows the whole line, or moves on. Up / down pick a choice.

const FONT := preload("res://assets/fonts/tiny5.woff")
const FONT_SIZE := 8
const BOX := Rect2(6, 92, 228, 38)
const TEXT_COLOR := Color("efe6d6")
const BG := Color("1d1726", 0.94)
const BORDER_LIGHT := Color("cfc2a6")
const BORDER_DARK := Color("3e3350")

@export var type_speed := 42.0

## Used by the automated play-through (tests/chapter1_autoplay.gd): lines skip themselves
## and choices are answered from this list (0 = first option when it runs out).
var auto := false
var auto_choices: Array[int] = []

var _frame: Control
var _text: Label
var _name: Label
var _choices: Label
var _picture: TextureRect
var _typing := false
var _waiting := false
var _options: Array[String] = []
var _selected := 0
var _blink := 0.0

signal _advanced
signal _picked(index: int)


func _ready() -> void:
	layer = 5
	_frame = Control.new()
	_frame.set_anchors_preset(Control.PRESET_FULL_RECT)
	_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frame.draw.connect(_draw_frame)
	add_child(_frame)
	_picture = TextureRect.new()
	_picture.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
	_picture.position = Vector2(70, 6)
	_picture.size = Vector2(100, 82)
	_picture.visible = false
	_frame.add_child(_picture)
	_text = _label(Vector2(BOX.position.x + 6, BOX.position.y + 4), Vector2(BOX.size.x - 14, BOX.size.y - 6))
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_choices = _label(Vector2(BOX.position.x + 6, BOX.position.y + 4), Vector2(BOX.size.x - 14, BOX.size.y - 6))
	_name = _label(Vector2(BOX.position.x + 7, BOX.position.y - 9), Vector2(120, 9))
	_frame.visible = false
	Dialogue.register_box(self)


func _label(pos: Vector2, size: Vector2) -> Label:
	var label := Label.new()
	label.position = pos
	label.size = size
	label.add_theme_font_override("font", FONT)
	label.add_theme_font_size_override("font_size", FONT_SIZE)
	label.add_theme_color_override("font_color", TEXT_COLOR)
	label.add_theme_constant_override("line_spacing", 1)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frame.add_child(label)
	return label


func say(speaker: String, text: String) -> void:
	if auto:
		print("    %s%s" % [(speaker + ": ") if speaker != "" else "", text])
		await get_tree().create_timer(0.05).timeout
		return
	_frame.visible = true
	_choices.visible = false
	_text.visible = true
	_name.text = speaker.substr(0, 1) + speaker.substr(1).to_lower() if speaker != "" else ""
	_text.text = text
	_text.visible_characters = 0
	_typing = true
	_waiting = false
	_frame.queue_redraw()
	var shown := 0.0
	var last_blip := 0
	while _typing and _text.visible_characters < _text.get_total_character_count():
		shown += type_speed * get_process_delta_time()
		_text.visible_characters = int(shown)
		if _text.visible_characters - last_blip >= 3:
			last_blip = _text.visible_characters
			Audio.play("ui_blip", -20.0 if speaker == "" else -16.0, 0.12)
		await get_tree().process_frame
	_text.visible_characters = -1
	_typing = false
	_waiting = true
	await _advanced
	_waiting = false
	Audio.play("ui_next", -18.0, 0.0)


func ask(options: Array[String]) -> int:
	if auto:
		var pick: int = auto_choices.pop_front() if not auto_choices.is_empty() else 0
		print("    [choice %s] -> %s" % [options, options[pick]])
		await get_tree().create_timer(0.05).timeout
		return pick
	_frame.visible = true
	_text.visible = false
	_choices.visible = true
	_options = options
	_selected = 0
	_show_choices()
	var picked: int = await _picked
	_options = []
	return picked


func show_picture(texture: Texture2D) -> void:
	_picture.texture = texture
	_picture.visible = texture != null
	if texture != null:
		_frame.visible = true
		Audio.play("paper", -10.0)
	_frame.queue_redraw()


func close() -> void:
	_name.text = ""
	_text.text = ""
	_frame.visible = _picture.visible
	_frame.queue_redraw()


func _show_choices() -> void:
	var lines := PackedStringArray()
	for i in _options.size():
		lines.append(("> " if i == _selected else "   ") + _options[i])
	_choices.text = "\n".join(lines)
	_frame.queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if not _frame.visible:
		return
	if not _options.is_empty():
		if event.is_action_pressed(&"move_up"):
			_selected = wrapi(_selected - 1, 0, _options.size())
			Audio.play("ui_move", -14.0, 0.0)
			_show_choices()
		elif event.is_action_pressed(&"move_down"):
			_selected = wrapi(_selected + 1, 0, _options.size())
			Audio.play("ui_move", -14.0, 0.0)
			_show_choices()
		elif event.is_action_pressed(&"interact"):
			Audio.play("ui_select", -12.0, 0.0)
			_picked.emit(_selected)
		else:
			return
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed(&"interact"):
		if _typing:
			_typing = false
		elif _waiting:
			_advanced.emit()
		get_viewport().set_input_as_handled()


func _process(delta: float) -> void:
	if _frame.visible and _waiting:
		_blink += delta
		_frame.queue_redraw()


func _draw_frame() -> void:
	if _picture.visible:
		var p := Rect2(_picture.position - Vector2(3, 3), _picture.size + Vector2(6, 6))
		_frame.draw_rect(p, Color("efe6d6"))
		_frame.draw_rect(Rect2(p.position + Vector2(0, p.size.y - 1), Vector2(p.size.x, 1)), Color("b3a68b"))
		_frame.draw_rect(Rect2(p.position + Vector2(p.size.x - 1, 0), Vector2(1, p.size.y)), Color("b3a68b"))
	if not (_text.visible and _text.text != "") and _options.is_empty():
		return
	var b := BOX
	_frame.draw_rect(b, BG)
	_frame.draw_rect(Rect2(b.position, Vector2(b.size.x, 1)), BORDER_LIGHT)
	_frame.draw_rect(Rect2(b.position, Vector2(1, b.size.y)), BORDER_LIGHT)
	_frame.draw_rect(Rect2(b.position + Vector2(0, b.size.y - 1), Vector2(b.size.x, 1)), BORDER_LIGHT)
	_frame.draw_rect(Rect2(b.position + Vector2(b.size.x - 1, 0), Vector2(1, b.size.y)), BORDER_LIGHT)
	_frame.draw_rect(Rect2(b.position + Vector2(1, 1), Vector2(b.size.x - 2, 1)), BORDER_DARK)
	if _name.text != "":
		var w := FONT.get_string_size(_name.text, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x + 8
		var tab := Rect2(b.position.x + 3, b.position.y - 10, ceilf(w), 11)
		_frame.draw_rect(tab, BG)
		_frame.draw_rect(Rect2(tab.position, Vector2(tab.size.x, 1)), BORDER_LIGHT)
		_frame.draw_rect(Rect2(tab.position, Vector2(1, tab.size.y)), BORDER_LIGHT)
		_frame.draw_rect(Rect2(tab.position + Vector2(tab.size.x - 1, 0), Vector2(1, tab.size.y)), BORDER_LIGHT)
	if _waiting and fmod(_blink, 1.0) < 0.6:
		var p := b.position + b.size - Vector2(9, 6)
		for row in 3:
			_frame.draw_rect(Rect2(p + Vector2(row, row), Vector2(5 - row * 2, 1)), TEXT_COLOR)
