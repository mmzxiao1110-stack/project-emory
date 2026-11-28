class_name AsepriteSheet
extends RefCounted
## Turns an Aseprite sprite sheet export (PNG + JSON) into SpriteFrames.
##
## Every Aseprite tag becomes an animation with the same name (idle_down, walk_left, ...)
## and every frame keeps the duration set in Aseprite. Re-export from Aseprite and the
## game picks up new frames, tags and timings on the next run, with no extra steps.
##
## Export settings (File > Export Sprite Sheet):
##   Output File: name.png    JSON Data: name.json    Format: Array    Meta: Tags


## Loads `json_path` (and the PNG it points to) and returns ready-to-play SpriteFrames,
## or null if the files can't be read.
## `variant` picks a recoloured copy of the sheet's picture if there is one: "_in" loads
## spr_x_in.png (indoor Monet palette), "_out" spr_x_out.png (outdoor); "" the original.
static func load_frames(json_path: String, variant := "") -> SpriteFrames:
	var data := _read_json(json_path)
	if data.is_empty():
		return null

	var meta: Dictionary = data.get("meta", {})
	var image_path := json_path.get_base_dir().path_join(str(meta.get("image", "")))
	if variant != "":
		var alt := image_path.get_basename() + variant + ".png"
		if ResourceLoader.exists(alt):
			image_path = alt
	var texture := load(image_path) as Texture2D
	if texture == null:
		push_error("AsepriteSheet: can't load the sheet image %s" % image_path)
		return null

	# "Array" exports give a list; "Hash" exports give a dictionary keyed by file name.
	var frames_data: Array = data["frames"] if data["frames"] is Array else data["frames"].values()

	var sprite_frames := SpriteFrames.new()
	sprite_frames.remove_animation(&"default")
	for tag: Dictionary in meta.get("frameTags", []):
		var anim := StringName(tag["name"])
		sprite_frames.add_animation(anim)
		# Speed 1000 means a frame's relative duration is in milliseconds,
		# so Aseprite's per-frame durations carry over exactly.
		sprite_frames.set_animation_speed(anim, 1000.0)
		sprite_frames.set_animation_loop(anim, true)
		for i in _frame_order(int(tag["from"]), int(tag["to"]), str(tag.get("direction", "forward"))):
			var frame: Dictionary = frames_data[i]
			var rect: Dictionary = frame["frame"]
			var atlas := AtlasTexture.new()
			atlas.atlas = texture
			atlas.region = Rect2(rect["x"], rect["y"], rect["w"], rect["h"])
			sprite_frames.add_frame(anim, atlas, float(frame.get("duration", 100)))
	return sprite_frames


static func _read_json(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_error("AsepriteSheet: can't open %s" % path)
		return {}
	var parsed: Variant = JSON.parse_string(file.get_as_text())
	if not parsed is Dictionary or not parsed.has("frames"):
		push_error("AsepriteSheet: %s isn't an Aseprite sprite sheet export" % path)
		return {}
	return parsed


static func _frame_order(from: int, to: int, direction: String) -> Array[int]:
	var order: Array[int] = []
	for i in range(from, to + 1):
		order.append(i)
	match direction:
		"reverse":
			order.reverse()
		"pingpong":
			# 0 1 2 3 -> 0 1 2 3 2 1 (so it loops smoothly back to 0)
			for i in range(to - 1, from, -1):
				order.append(i)
	return order
