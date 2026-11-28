class_name AmbientSound
extends Resource
## A sound that plays now and then in a room, like a bird, a passing car or a dog.
## Each time, one of `streams` is picked at random and played after a random wait.

@export var name := ""
@export var streams: Array[AudioStream] = []
## Seconds to wait between plays (picked at random in this range).
@export var min_interval := 5.0
@export var max_interval := 15.0
## Extra wait before the first play, so everything doesn't start at once.
@export var first_delay := 2.0
@export_range(-60, 6, 0.5, "suffix:dB") var volume_db := -24.0
## Random pitch change each time (0.08 = up to 8% higher or lower), for variety.
@export_range(0.0, 0.5, 0.01) var pitch_variation := 0.06
