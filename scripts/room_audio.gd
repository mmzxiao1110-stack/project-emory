extends Node
## A room's soundscape: its music, looping background sounds, and sounds that play
## every so often at random (birds, cars, dogs...).
##
## Everything goes through the Music and Ambience buses, so volumes can be set per
## category later (see default_bus_layout.tres).

@export var music: AudioStream
@export_range(-60, 6, 0.5, "suffix:dB") var music_volume_db := -5.0

## Sounds that play continuously and loop, like wind in the leaves.
@export var loops: Array[AudioStream] = []
@export_range(-60, 6, 0.5, "suffix:dB") var loops_volume_db := -27.0

## Sounds that play now and then.
@export var occasional: Array[AmbientSound] = []

var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	if music != null:
		_start_looping(music, music_volume_db, &"Music")
	for stream in loops:
		_start_looping(stream, loops_volume_db, &"Ambience")
	for sound in occasional:
		_run_occasional(sound)


func _start_looping(stream: AudioStream, volume_db: float, bus: StringName) -> void:
	_make_loop(stream)
	var player := AudioStreamPlayer.new()
	player.stream = stream
	player.volume_db = volume_db
	player.bus = bus
	add_child(player)
	player.play()


func _run_occasional(sound: AmbientSound) -> void:
	if sound.streams.is_empty():
		return
	var player := AudioStreamPlayer.new()
	player.name = sound.name if sound.name != "" else "Occasional"
	player.bus = &"Ambience"
	player.volume_db = sound.volume_db
	add_child(player)
	await get_tree().create_timer(sound.first_delay + _rng.randf_range(0.0, sound.min_interval)).timeout
	while is_inside_tree():
		player.stream = sound.streams[_rng.randi() % sound.streams.size()]
		player.pitch_scale = 1.0 + _rng.randf_range(-sound.pitch_variation, sound.pitch_variation)
		player.play()
		await get_tree().create_timer(player.stream.get_length() + _rng.randf_range(sound.min_interval, sound.max_interval)).timeout


static func _make_loop(stream: AudioStream) -> void:
	if stream is AudioStreamWAV:
		var wav := stream as AudioStreamWAV
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_begin = 0
		wav.loop_end = int(wav.get_length() * wav.mix_rate)
	elif "loop" in stream:
		stream.set("loop", true)  # OGG and MP3
