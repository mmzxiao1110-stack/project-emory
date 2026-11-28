extends CanvasLayer
## The school worksheet where the player writes Claire's name (without knowing it's Claire).
## ask_name() shows the paper and returns what was typed.

const FONT := preload("res://assets/fonts/tiny5.woff")
const INK := Color("2e3a5c")
const PAPER := Color("f2efe6")

var _panel: Control
var _field: LineEdit
signal _done(text: String)


func _ready() -> void:
	layer = 6
	_panel = Control.new()
	_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	_panel.draw.connect(_draw_paper)
	add_child(_panel)
	_field = LineEdit.new()
	_field.position = Vector2(92, 25)
	_field.size = Vector2(80, 12)
	_field.max_length = 10
	_field.flat = true
	_field.caret_blink = true
	_field.add_theme_font_override("font", FONT)
	_field.add_theme_font_size_override("font_size", 8)
	_field.add_theme_color_override("font_color", INK)
	_field.add_theme_color_override("caret_color", INK)
	_field.add_theme_constant_override("minimum_character_width", 0)
	var empty := StyleBoxEmpty.new()
	for s in ["normal", "focus", "read_only"]:
		_field.add_theme_stylebox_override(s, empty)
	_field.text_submitted.connect(_on_submit)
	_field.text_changed.connect(func(_t: String) -> void: Audio.play("pencil", -12.0, 0.15))
	_panel.add_child(_field)
	_panel.visible = false


## Set by the automated play-through to type a name without a keyboard.
var auto_name := ""


func ask_name() -> String:
	if auto_name != "":
		print("    [worksheet] name = ", auto_name)
		return auto_name
	_panel.visible = true
	_field.text = ""
	_field.grab_focus()
	Audio.play("paper", -8.0)
	var typed: String = await _done
	_panel.visible = false
	return typed


func _on_submit(text: String) -> void:
	var t := text.strip_edges()
	if t == "":
		return
	Audio.play("ui_select", -10.0, 0.0)
	_done.emit(t.substr(0, 1).to_upper() + t.substr(1))


func _draw_paper() -> void:
	var p := Rect2(52, 10, 136, 112)
	_panel.draw_rect(Rect2(0, 0, 240, 135), Color(0, 0, 0, 0.45))
	_panel.draw_rect(p, PAPER)
	_panel.draw_rect(Rect2(p.position + Vector2(p.size.x, 2), Vector2(2, p.size.y)), Color(0, 0, 0, 0.3))
	for y in range(46, 118, 8):
		_panel.draw_rect(Rect2(p.position.x + 4, y, p.size.x - 8, 1), Color("b9cfe0"))
	_panel.draw_rect(Rect2(p.position.x + 16, p.position.y, 1, p.size.y), Color("e3a3b2"))
	_panel.draw_string(FONT, Vector2(64, 22), "ARITHMETIC  -  GRADE 2", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("6b5a8a"))
	_panel.draw_string(FONT, Vector2(64, 34), "Name:", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("3a3442"))
	_panel.draw_rect(Rect2(90, 36, 84, 1), Color("3a3442"))
	_panel.draw_string(FONT, Vector2(72, 54), "1)   3 + 4 =", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("3a3442"))
	_panel.draw_string(FONT, Vector2(72, 70), "2)   8 - 2 =", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("3a3442"))
	_panel.draw_string(FONT, Vector2(72, 86), "3)   5 + 5 =", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("3a3442"))
	_panel.draw_string(FONT, Vector2(64, 112), "write your name, then press Enter", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("9c8fa8"))
