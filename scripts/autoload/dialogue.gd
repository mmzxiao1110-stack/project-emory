extends Node
## Plays dialogue from plain text files (autoload: Dialogue).
##
## Each room has a file, res://dialogue/<room>.txt, split into sections:
##
##   == bed ==                          a section; interacting with "bed" plays it
##   == bed.d2 ==                       ...used instead on day 2
##   == bed.evening ==                  ...used instead in the evening
##   == bed.d3.evening ==               ...most specific wins
##
## Inside a section:
##   It's my bed.                       a line with no speaker (Claire's thoughts)
##   MOM: Breakfast is ready!           a line spoken by someone (name shown in a tab)
##   [if not d_dressed] Not yet.        only if the condition is true (see GameState.check)
##   [set saw_photo]                    set a flag; [set rel_anna = 2]; [set d_dressed] for today only
##   [add decay 1]                      add to a number flag
##   [sfx door_open]                    play a sound effect
##   [do get_dressed]                   ask the room to do something (a cutscene, a change of scene)
##   [show res://path/picture.png]      show a picture; [hide] to remove it
##   [wait 0.5]                         pause
##   [goto other_section]               jump; [end] stops
##   [choice]                           options follow, one per line:
##   > Yes -> section_if_yes
##   > No
##
## {name} becomes the name the player typed. Lines starting with # are notes.

signal started
signal finished

var active := false
var _depth := 0
var _box: Node
var _cache: Dictionary = {}


func register_box(box: Node) -> void:
	_box = box


## True if the file has this section.
func has_section(file_path: String, section: String) -> bool:
	return _load(file_path).has(section)


## Picks the most specific section that exists for today: id.d2.evening, id.d2, id.evening, id.
func resolve(file_path: String, id: String) -> String:
	var sections := _load(file_path)
	var d := "d%d" % GameState.day
	for candidate in ["%s.%s.%s" % [id, d, GameState.phase], "%s.%s" % [id, d], "%s.%s" % [id, GameState.phase], id]:
		if sections.has(candidate):
			return candidate
	return ""


## Plays a section. A section can start another one (a cutscene that has its own lines,
## started with [do ...]); the inner one plays and then the outer one carries on.
func play(file_path: String, section: String) -> void:
	if _box == null or section == "":
		return
	var sections := _load(file_path)
	if not sections.has(section):
		push_warning("Dialogue: no section '%s' in %s" % [section, file_path])
		return
	_depth += 1
	active = true
	if _depth == 1:
		started.emit()
	var lines: Array = sections[section]
	var i := 0
	while i < lines.size():
		var line: String = lines[i]
		i += 1
		if line.begins_with("[if "):
			var close := line.find("]")
			if close < 0 or not GameState.check(line.substr(4, close - 4)):
				continue
			line = line.substr(close + 1).strip_edges()
			if line == "":
				continue
		if line.begins_with("[") and line.ends_with("]") and line != "[choice]" and line != "[end]" and line != "[hide]":
			var body := line.substr(1, line.length() - 2).strip_edges()
			var cmd := body.get_slice(" ", 0)
			var arg := body.substr(cmd.length()).strip_edges()
			match cmd:
				"set":
					var eq := arg.find("=")
					var flag := arg.substr(0, eq).strip_edges() if eq > 0 else arg
					if flag.begins_with("d_"):
						flag = GameState.day_flag(flag.substr(2))
					GameState.set_flag(flag, _value(arg.substr(eq + 1).strip_edges()) if eq > 0 else true)
				"add":
					var parts := arg.split(" ", false)
					GameState.add(parts[0], float(parts[1]) if parts.size() > 1 else 1.0)
				"sfx":
					Audio.play(arg)
				"do":
					_box.close()
					var room: Node = Scenes.current_room
					if room != null and room.has_method("do_action"):
						await room.do_action(arg)
				"show":
					_box.show_picture(load(arg))
				"wait":
					_box.close()
					await get_tree().create_timer(float(arg)).timeout
				"goto":
					if sections.has(arg):
						lines = sections[arg]
						i = 0
			continue
		if line == "[hide]":
			_box.show_picture(null)
		elif line == "[end]":
			break
		elif line == "[choice]":
			var options: Array[String] = []
			var targets: Array[String] = []
			while i < lines.size() and (lines[i] as String).begins_with(">"):
				var option: String = (lines[i] as String).substr(1).strip_edges()
				var arrow := option.find("->")
				targets.append(option.substr(arrow + 2).strip_edges() if arrow >= 0 else "")
				options.append(_fill(option.substr(0, arrow).strip_edges() if arrow >= 0 else option))
				i += 1
			var picked: int = await _box.ask(options)
			if targets[picked] != "" and sections.has(targets[picked]):
				lines = sections[targets[picked]]
				i = 0
		else:
			var speaker := ""
			var colon := line.find(": ")
			if colon > 0:
				var who := line.substr(0, colon)
				if who == who.to_upper() and not who.contains(" ") and who.length() <= 12:
					speaker = who
					line = line.substr(colon + 2)
			await _box.say(_fill(speaker), _fill(line))
	_depth -= 1
	if _depth > 0:
		return
	_box.close()
	_box.show_picture(null)
	active = false
	finished.emit()


func _fill(text: String) -> String:
	return text.replace("{name}", GameState.player_name if GameState.player_name != "" else "...")


func _value(text: String) -> Variant:
	if text == "true":
		return true
	if text == "false":
		return false
	if text.is_valid_float():
		return float(text)
	return text.trim_prefix("\"").trim_suffix("\"")


func _load(file_path: String) -> Dictionary:
	if _cache.has(file_path):
		return _cache[file_path]
	var sections := {}
	var file := FileAccess.open(file_path, FileAccess.READ)
	if file == null:
		_cache[file_path] = sections
		return sections
	var current := ""
	for raw in file.get_as_text().split("\n"):
		var line := raw.strip_edges()
		if line == "" or line.begins_with("#"):
			continue
		if line.begins_with("==") and line.ends_with("=="):
			current = line.trim_prefix("==").trim_suffix("==").strip_edges()
			sections[current] = []
		elif current != "":
			sections[current].append(line)
	_cache[file_path] = sections
	return sections
