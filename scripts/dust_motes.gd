extends Node2D
## Specks of dust drifting slowly through a shaft of light, one pixel each.

## Where the specks drift (in room pixels).
@export var area := Rect2(100, 40, 44, 66)
@export var count := 14
@export var color := Color(1.0, 0.96, 0.84)

var _specks: Array[Dictionary] = []
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.seed = 7
	for i in count:
		_specks.append({
			"pos": Vector2(_rng.randf_range(area.position.x, area.end.x), _rng.randf_range(area.position.y, area.end.y)),
			"vel": Vector2(_rng.randf_range(-1.5, 1.5), _rng.randf_range(1.0, 3.0)),
			"phase": _rng.randf() * TAU,
		})


func _process(delta: float) -> void:
	for s in _specks:
		s.phase += delta * 1.3
		s.pos += (s.vel + Vector2(sin(s.phase) * 2.0, 0)) * delta
		if s.pos.y > area.end.y:
			s.pos = Vector2(_rng.randf_range(area.position.x, area.end.x), area.position.y)
		s.pos.x = wrapf(s.pos.x, area.position.x, area.end.x)
	queue_redraw()


func _draw() -> void:
	for s in _specks:
		var alpha := 0.35 + 0.35 * sin(s.phase * 1.7)
		draw_rect(Rect2(s.pos.floor(), Vector2.ONE), Color(color, maxf(alpha, 0.0)))
