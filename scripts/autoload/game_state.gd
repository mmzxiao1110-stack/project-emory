extends Node
## What the game remembers (autoload: GameState): the day, the time of day, the name the
## player typed, and flags for everything the player has done.
##
## Flags follow the codebook: did_..., chose_..., rel_... (numbers), mem_..., sec_...
## Dialogue files read and change them with [if ...], [set ...] and [add ...].

signal flag_changed(flag: String, value: Variant)
signal phase_changed(phase: String)

## 1, 2 or 3 in Chapter 1; 4 in Chapter 2.
var day := 1
## "morning", "school", "afternoon", "evening" or "night".
var phase := "morning":
	set(value):
		phase = value
		phase_changed.emit(value)
## The name typed on the worksheet. Dialogue uses it as {name}.
var player_name := ""
var flags: Dictionary = {}


func get_flag(flag: String, default: Variant = false) -> Variant:
	return flags.get(flag, default)


func set_flag(flag: String, value: Variant = true) -> void:
	if flags.get(flag) == value:
		return
	flags[flag] = value
	flag_changed.emit(flag, value)


func add(flag: String, amount: float = 1) -> void:
	set_flag(flag, float(flags.get(flag, 0)) + amount)


## A flag that is only true on the current day, e.g. day_flag("dressed") -> "d2_dressed".
func day_flag(name: String) -> String:
	return "d%d_%s" % [day, name]


## Conditions used in dialogue: "saw_photo", "not saw_photo", "decay >= 2", "day == 3",
## "phase == evening", "d_dressed" (a flag for today only).
func check(condition: String) -> bool:
	var c := condition.strip_edges()
	if c.begins_with("not "):
		return not check(c.substr(4))
	for op in [">=", "<=", "!=", "==", ">", "<"]:
		var at := c.find(op)
		if at > 0:
			var left_name := c.substr(0, at).strip_edges()
			var right_text := c.substr(at + op.length()).strip_edges()
			var left: Variant = _value_of(left_name)
			if not right_text.is_valid_float():
				var equal := str(left) == right_text
				return equal if op == "==" else (not equal if op == "!=" else false)
			var l := float(left)
			var r := float(right_text)
			match op:
				">=": return l >= r
				"<=": return l <= r
				"!=": return l != r
				"==": return l == r
				">": return l > r
				"<": return l < r
	return bool(_value_of(c))


func _value_of(name: String) -> Variant:
	match name:
		"day": return day
		"phase": return phase
		"name": return player_name
	if name.begins_with("d_"):
		return get_flag(day_flag(name.substr(2)), false)
	return get_flag(name, false)
