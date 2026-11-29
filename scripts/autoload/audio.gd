extends Node
## All sound (autoload: Audio).
##
## Sound effects are looked up by name in res://assets/audio/sfx/: play("door_open") plays
## sfx_door_open.wav, or picks one of sfx_door_open_01.wav, _02... at random if there are
## several. To change a sound, replace its file (keep the name). Missing sounds are skipped.
##
## Music keeps playing across rooms and crossfades when it changes.
## Ambience profiles give each kind of place its background sounds.

const SFX_DIR := "res://assets/audio/sfx/"
const AMB_DIR := "res://assets/audio/ambience/"

## The old soundtrack (the "Project 8" track). Not played: the game has no background music,
## only Mom's piano, which is part of the house.
const CHAPTER_MUSIC := "res://assets/audio/music/mus_bedroom.ogg"
const PIANO_MUSIC := "res://assets/audio/music/mus_marie_piano.ogg"

## Background sounds per kind of place: loops (always on) and occasional sounds.
## [file prefix, min seconds between, max seconds between, volume dB]
const AMBIENCE := {
	"house": {"loops": [["amb_clock_tick", -34.0]], "occasional": [["amb_bird_", 6.0, 16.0, -34.0], ["amb_car_pass_", 40.0, 90.0, -30.0]]},
	"bedroom": {"loops": [], "occasional": [["amb_bird_", 4.0, 12.0, -28.0], ["amb_car_pass_", 30.0, 80.0, -28.0], ["amb_dog_bark_", 50.0, 120.0, -32.0]]},
	"street": {"loops": [["amb_leaves_loop", -24.0]], "occasional": [["amb_bird_", 2.0, 7.0, -20.0], ["amb_dog_bark_", 18.0, 45.0, -24.0]]},
	"class": {"loops": [["amb_kids_murmur", -30.0], ["amb_clock_tick", -32.0]], "occasional": [["amb_bird_", 8.0, 20.0, -34.0]]},
	"garden": {"loops": [["amb_leaves_loop", -26.0]], "occasional": [["amb_bird_", 2.0, 6.0, -18.0], ["amb_car_pass_", 25.0, 60.0, -26.0], ["amb_dog_bark_", 30.0, 80.0, -26.0]]},
	"night": {"loops": [["amb_crickets", -30.0]], "occasional": []},
	"": {"loops": [], "occasional": []},
}

var _sounds := {}   # name -> Array[AudioStream]
var _music_a: AudioStreamPlayer
var _music_b: AudioStreamPlayer
var _music_path := ""
var _ambience: Node
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	_index(SFX_DIR, "sfx_")
	_index(AMB_DIR, "")
	_music_a = _player(&"Music")
	_music_b = _player(&"Music")


func _player(bus: StringName) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.bus = bus
	add_child(p)
	return p


func _index(dir: String, strip: String) -> void:
	for file in ResourceLoader.list_directory(dir):
		if not (file.ends_with(".wav") or file.ends_with(".ogg") or file.ends_with(".mp3")):
			continue
		var base := file.get_basename().trim_prefix(strip)
		# names ending in _01, _02... are variations of the same sound
		var parts := base.rsplit("_", true, 1)
		var key := parts[0] if parts.size() == 2 and parts[1].is_valid_int() else base
		if not _sounds.has(key):
			_sounds[key] = []
		_sounds[key].append(load(dir + file))


func has_sound(name: String) -> bool:
	return _sounds.has(name)


## Plays a sound effect once. Returns the player (or null if the sound doesn't exist).
func play(name: String, volume_db := 0.0, pitch_variation := 0.06) -> AudioStreamPlayer:
	if not _sounds.has(name):
		return null
	var list: Array = _sounds[name]
	var p := _player(&"SFX")
	p.stream = list[_rng.randi() % list.size()]
	p.volume_db = volume_db
	p.pitch_scale = 1.0 + _rng.randf_range(-pitch_variation, pitch_variation)
	p.finished.connect(p.queue_free)
	p.play()
	return p


## A footstep for the floor she's on: carpet, wood, tile, concrete, grass or stairs.
func footstep(surface: String) -> void:
	play("step_" + surface, -14.0 if surface != "concrete" else -12.0, 0.1)


# ------------------------------------------------------------------ music
func play_music(path: String, fade := 1.5, volume_db := -8.0) -> void:
	if path == _music_path and _music_a.playing:
		return
	_music_path = path
	var old := _music_a
	_music_a = _music_b
	_music_b = old
	var stream: AudioStream = load(path)
	if "loop" in stream:
		stream.set("loop", true)
	_music_a.stream = stream
	_music_a.volume_db = -60.0
	_music_a.play()
	var t := create_tween().set_parallel()
	t.tween_property(_music_a, "volume_db", volume_db, fade)
	t.tween_property(_music_b, "volume_db", -60.0, fade)
	t.chain().tween_callback(_music_b.stop)


func stop_music(fade := 2.0) -> void:
	_music_path = ""
	var t := create_tween()
	t.tween_property(_music_a, "volume_db", -60.0, fade)
	t.tween_callback(_music_a.stop)
	await t.finished


func music_volume(volume_db: float, fade := 1.0) -> void:
	create_tween().tween_property(_music_a, "volume_db", volume_db, fade)


# ------------------------------------------------------------------ ambience
func set_ambience(profile: String) -> void:
	if _ambience != null:
		_ambience.queue_free()
		_ambience = null
	var config: Dictionary = AMBIENCE.get(profile, AMBIENCE[""])
	_ambience = Node.new()
	_ambience.name = "Ambience_" + profile
	add_child(_ambience)
	for loop in config["loops"]:
		if not _sounds.has(loop[0]):
			continue
		var p := AudioStreamPlayer.new()
		p.bus = &"Ambience"
		var stream: AudioStream = _sounds[loop[0]][0]
		_make_loop(stream)
		p.stream = stream
		p.volume_db = loop[1]
		_ambience.add_child(p)
		p.play()
	for occ in config["occasional"]:
		_occasional(_ambience, occ)


func _occasional(owner_node: Node, occ: Array) -> void:
	var prefix: String = occ[0]
	var streams: Array = []
	for key in _sounds:
		if (key as String).begins_with(prefix.trim_suffix("_")) and (prefix.ends_with("_") or key == prefix):
			streams.append_array(_sounds[key])
	if streams.is_empty():
		return
	var p := AudioStreamPlayer.new()
	p.bus = &"Ambience"
	p.volume_db = occ[3]
	owner_node.add_child(p)
	await get_tree().create_timer(_rng.randf_range(0.5, occ[1])).timeout
	while is_instance_valid(owner_node) and is_instance_valid(p) and p.is_inside_tree():
		p.stream = streams[_rng.randi() % streams.size()]
		p.pitch_scale = _rng.randf_range(0.94, 1.06)
		p.play()
		await get_tree().create_timer(p.stream.get_length() + _rng.randf_range(occ[1], occ[2])).timeout


static func _make_loop(stream: AudioStream) -> void:
	if stream is AudioStreamWAV:
		var wav := stream as AudioStreamWAV
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_begin = 0
		wav.loop_end = int(wav.get_length() * wav.mix_rate)
	elif "loop" in stream:
		stream.set("loop", true)
