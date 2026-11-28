extends Room
## The walk between home and school, seen from the side, with parallax layers.
##
## Everything is built from data/street_layouts.json (one layout per day) and the sprites in
## assets/street/. To move, add or remove things on a day's walk, edit the JSON; to redraw
## something, replace its PNG (same name).
##
## Morning: from home (left) to school (right). Afternoon on day 2: back home with Anna.

const ART := "res://assets/street/"
const GROUND_Y := 118          # where feet touch the sidewalk
const PROP_BASE_Y := 112       # where things on the sidewalk stand (its back edge)

var layout: Dictionary
var going_home := false
var _clouds: Array[Sprite2D] = []
var _cloud_speed := 4.0
var _looped := false
var _car_timer := 1.5
var _rng := RandomNumberGenerator.new()
var _emory: AnimatedSprite2D
var _far_layer: Parallax2D


func _ready() -> void:
	_rng.randomize()
	side_scroll = true
	default_surface = "concrete"
	ambience = "street"
	outdoors = true
	room_yaw_degrees = 0.0
	depth_scale = 0.0
	going_home = GameState.phase == "afternoon"
	var all: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/street_layouts.json"))
	layout = all[str(clampi(GameState.day, 1, 3))]
	room_size = Vector2i(int(layout["length"]), 135)
	_build()


func _tex(name: String) -> Texture2D:
	return load(ART + name + ".png")


func _layer(scale: float, z: int) -> Parallax2D:
	var p := Parallax2D.new()
	p.scroll_scale = Vector2(scale, 0.0)
	p.z_index = z
	p.ignore_camera_scroll = false
	add_child(p)
	return p


func _strip(parent: Node, name: String, y: int, from_x: float, to_x: float, z := 0) -> Sprite2D:
	var t := _tex(name)
	var s := Sprite2D.new()
	s.texture = t
	s.centered = false
	s.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	s.region_enabled = true
	s.region_rect = Rect2(0, 0, to_x - from_x, t.get_height())
	s.position = Vector2(from_x, y)
	s.z_index = z
	parent.add_child(s)
	return s


func _prop(parent: Node, name: String, x: float, base_y: float, z := 0) -> Sprite2D:
	var t := _tex(name)
	var s := Sprite2D.new()
	s.texture = t
	s.centered = false
	s.offset = Vector2(-floorf(t.get_width() / 2.0), -t.get_height())
	s.position = Vector2(x, base_y)
	s.z_index = z
	parent.add_child(s)
	return s


func _build() -> void:
	var length: float = layout["length"]
	var sky_name: String = "sky_afternoon" if going_home else String(layout["sky"])
	# sky: fixed to the screen
	var sky_layer := _layer(0.0, -100)
	var sky := Sprite2D.new()
	sky.texture = _tex(sky_name)
	sky.centered = false
	sky_layer.add_child(sky)
	# clouds drift slowly (backwards on day 3)
	_cloud_speed = float(layout["clouds_speed"])
	var cloud_layer := _layer(0.08, -95)
	for i in 6:
		var c := Sprite2D.new()
		c.texture = _tex("cloud_%d" % (i % 3 + 1))
		c.centered = false
		c.position = Vector2(i * 95 + _rng.randi_range(0, 40), 6 + (i * 13) % 26)
		cloud_layer.add_child(c)
		_clouds.append(c)
	# distant trees
	var trees := _layer(0.3, -90)
	_strip(trees, "far_trees", 34, -40, length * 0.3 + 300)
	# across the street: houses, telephone poles, wires and birds
	_far_layer = _layer(0.65, -80)
	for h in layout["far"]:
		var t := _tex(h["sprite"])
		var s := Sprite2D.new()
		s.texture = t
		s.centered = false
		s.position = Vector2(float(h["x"]), 80 - t.get_height())
		_far_layer.add_child(s)
	_strip(_far_layer, "far_sidewalk", 78, -40, length * 0.65 + 300)
	var poles: Array = layout["poles"]
	for i in poles.size():
		_prop(_far_layer, "utility_pole", float(poles[i]), 80, 2)
		if i + 1 < poles.size():
			for wire in 2:
				var line := Line2D.new()
				line.width = 1
				line.default_color = Color("3a3442")
				line.z_index = 2
				var a := Vector2(float(poles[i]) - 5 + wire * 8, 23)
				var b := Vector2(float(poles[i + 1]) - 5 + wire * 8, 23)
				for k in 9:
					var t := k / 8.0
					line.add_point(a.lerp(b, t) + Vector2(0, roundf(sin(t * PI) * 4)))
				_far_layer.add_child(line)
			if i % 2 == 0:
				for b in _rng.randi_range(1, 3):
					_add_bird(_far_layer, float(poles[i]) + 20 + b * 9, 19 + roundf(sin(((20 + b * 9) / 110.0) * PI) * 4), true)
	# the road and its traffic
	var road := _layer(0.85, -70)
	road.name = "Road"
	_strip(road, "road", 84, -60, length * 0.85 + 300)
	# Claire's side: curb, gutter, sidewalk and everything standing on it
	_strip(self, "curb", 104, -60, length + 60, -6)
	_strip(self, "sidewalk", 110, -60, length + 60, -6)
	for g in layout["gutter"]:
		var s := _prop(self, g["sprite"], float(g["x"]), 107, -5)
		_add_spot("Interact_" + str(g["id"]) + "_%d" % int(g["x"]), preload("res://scripts/interactable.gd"), Rect2(float(g["x"]) - 10, 100, 20, 24), {"id": g["id"]})
	var home := _prop(self, "home", float(layout["start"]) - 58, PROP_BASE_Y)
	home.z_index = -3
	var school := _prop(self, "school", float(layout["school_x"]) + 40, PROP_BASE_Y)
	school.z_index = -3
	for n in layout["near"]:
		var s := _prop(self, n["sprite"], float(n["x"]), PROP_BASE_Y)
		s.z_index = -2
		var w: float = s.texture.get_width()
		_add_spot("Interact_" + str(n["id"]) + "_%d" % int(n["x"]), preload("res://scripts/interactable.gd"), Rect2(float(n["x"]) - w / 2 - 3, 100, w + 6, 24), {"id": n["id"]})
	# in front: the lawn, fence and hedges
	var fore := _layer(1.12, 40)
	for f in layout["fore"]:
		_strip(fore, f["sprite"], 124, float(f["from"]) * 1.12, float(f["to"]) * 1.12)
	# falling leaves
	if layout.get("leaves", false):
		_add_leaves()
	# spots: where Claire starts and the ends of the walk
	var spots := Node2D.new()
	spots.name = "Spots"
	add_child(spots)
	var home_spawn := Marker2D.new()
	home_spawn.name = "Spawn_home"
	home_spawn.position = Vector2(float(layout["start"]), GROUND_Y)
	home_spawn.set_meta("facing", "right")
	spots.add_child(home_spawn)
	var school_spawn := Marker2D.new()
	school_spawn.name = "Spawn_school"
	school_spawn.position = Vector2(float(layout["school_x"]) - 16, GROUND_Y)
	school_spawn.set_meta("facing", "left")
	spots.add_child(school_spawn)
	_add_spot("Exit_school", preload("res://scripts/exit_area.gd"), Rect2(float(layout["school_x"]), 96, 30, 30), {"id": "school"}, spots)
	_add_spot("Exit_home", preload("res://scripts/exit_area.gd"), Rect2(float(layout["start"]) - 60, 96, 30, 30), {"id": "home"}, spots)
	if layout.get("loop") != null and not going_home:
		_add_spot("Exit_loop", preload("res://scripts/exit_area.gd"), Rect2(float(layout["loop"]["at"]), 96, 6, 30), {"id": "loop"}, spots)
	# edges Claire can't walk past
	var walls := StaticBody2D.new()
	for x in [float(layout["start"]) - 70, float(layout["school_x"]) + 40]:
		var shape := CollisionShape2D.new()
		var r := RectangleShape2D.new()
		r.size = Vector2(10, 60)
		shape.shape = r
		shape.position = Vector2(x, 110)
		walls.add_child(shape)
	add_child(walls)
	# people
	for p in layout.get("people", []):
		if going_home:
			continue
		match str(p["kind"]):
			"dog_walker":
				var npc := add_npc("neighbor", "res://assets/sprites/neighbor/spr_neighbor.json", Vector2(float(p["x"]), GROUND_Y + 2), "left")
				npc.walk_speed = 14.0
				_walk_dog(npc)
			"emory":
				_emory = AnimatedSprite2D.new()
				_emory.sprite_frames = AsepriteSheet.load_frames("res://assets/sprites/emory/spr_emory.json")
				_emory.centered = false
				_emory.offset = Vector2(-8, -28)
				_emory.position = Vector2(float(p["x"]) * 0.65, 80)
				_emory.z_index = 3
				_far_layer.add_child(_emory)
				_emory.play("idle_down")


func _add_spot(node_name: String, script: Script, rect: Rect2, props: Dictionary, parent: Node = null) -> Area2D:
	var a := Area2D.new()
	a.name = node_name
	a.set_script(script)
	for k in props:
		a.set(k, props[k])
	var shape := CollisionShape2D.new()
	var r := RectangleShape2D.new()
	r.size = rect.size
	shape.shape = r
	shape.position = rect.get_center()
	a.add_child(shape)
	if parent == null:
		parent = get_node_or_null("Spots")
		if parent == null:
			parent = self
	parent.add_child(a)
	return a


func _add_bird(parent: Node, x: float, y: float, sitting: bool) -> AnimatedSprite2D:
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	var t := _tex("bird")
	for anim in ["sit", "fly"]:
		frames.add_animation(anim)
		frames.set_animation_speed(anim, 6.0 if anim == "fly" else 2.0)
		for k in ([0, 0, 0, 1, 0, 0, 1, 1] if anim == "sit" else [2, 3]):
			var at := AtlasTexture.new()
			at.atlas = t
			at.region = Rect2(k * 8, 0, 8, 6)
			frames.add_frame(anim, at)
	var b := AnimatedSprite2D.new()
	b.sprite_frames = frames
	b.position = Vector2(x, y)
	b.z_index = 3
	b.flip_h = _rng.randf() < 0.5
	parent.add_child(b)
	if layout.get("frozen_birds", false):
		b.play("fly" if not sitting else "sit")
		b.pause()
	else:
		b.play("sit" if sitting else "fly")
		b.frame = _rng.randi_range(0, 7)
	return b


func _add_leaves() -> void:
	var layer := _layer(0.0, 50)
	var p := CPUParticles2D.new()
	p.texture = _tex("leaves")
	var mat := CanvasItemMaterial.new()
	mat.particles_animation = true
	mat.particles_anim_h_frames = 4
	mat.particles_anim_v_frames = 1
	p.material = mat
	p.amount = 14
	p.lifetime = 9.0
	p.preprocess = 9.0
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(160, 4)
	p.position = Vector2(150, -6)
	p.direction = Vector2(-0.4, 1)
	p.spread = 25
	p.gravity = Vector2(-4, 9)
	p.initial_velocity_min = 4
	p.initial_velocity_max = 12
	p.angular_velocity_min = -90
	p.angular_velocity_max = 90
	p.anim_offset_max = 1.0
	layer.add_child(p)


func _walk_dog(npc: NPC) -> void:
	var dog := AnimatedSprite2D.new()
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	frames.add_animation(&"walk")
	frames.set_animation_speed(&"walk", 5.0)
	var t := _tex("dog")
	for k in 2:
		var at := AtlasTexture.new()
		at.atlas = t
		at.region = Rect2(k * 14, 0, 14, 9)
		frames.add_frame(&"walk", at)
	dog.sprite_frames = frames
	dog.flip_h = true
	dog.centered = false
	dog.offset = Vector2(-7, -9)
	dog.position = Vector2(-16, 0)
	npc.add_child(dog)
	dog.play(&"walk")
	var leash := Line2D.new()
	leash.width = 1
	leash.default_color = Color("8f3f3a")
	leash.add_point(Vector2(-4, -14))
	leash.add_point(Vector2(-12, -6))
	npc.add_child(leash)
	await get_tree().create_timer(0.5).timeout
	if is_instance_valid(npc):
		npc.walk_to(Vector2(float(layout["start"]) - 120, GROUND_Y + 2), 14.0)


func _process(delta: float) -> void:
	# clouds drift, wrapping around
	for c in _clouds:
		c.position.x += _cloud_speed * delta
		var cam_x: float = Scenes.camera.global_position.x * 0.08 if Scenes.camera else 0.0
		if c.position.x > cam_x + 300:
			c.position.x -= 600
		elif c.position.x < cam_x - 300:
			c.position.x += 600
	# cars come by now and then
	_car_timer -= delta
	if _car_timer <= 0.0:
		_car_timer = _rng.randf_range(3.5, 8.0)
		_spawn_car()
	# Emory, across the street on day 3, turns to keep watching her
	if _emory != null and Scenes.claire != null:
		var emory_screen := _emory.get_global_transform_with_canvas().origin.x
		var claire_screen := Scenes.claire.get_global_transform_with_canvas().origin.x
		var want := "idle_down"
		if claire_screen < emory_screen - 30:
			want = "idle_left"
		elif claire_screen > emory_screen + 30:
			want = "idle_right"
		if _emory.animation != want:
			_emory.play(want)


func _spawn_car() -> void:
	var road := get_node("Road") as Parallax2D
	var names := ["car_sedan", "car_wagon", "car_pickup"]
	var t := _tex(names[_rng.randi() % names.size()])
	var car := Sprite2D.new()
	car.texture = t
	car.hframes = 2
	car.centered = false
	var dir := 1 if _rng.randf() < 0.5 else -1
	var lane_y := 82.0 if dir > 0 else 92.0
	var cam_left := Scenes.camera.global_position.x - 120.0
	var x := cam_left * 0.85 + (-70.0 if dir > 0 else 330.0)
	car.position = Vector2(x, lane_y - 4)
	car.flip_h = dir < 0
	road.add_child(car)
	var sound := AudioStreamPlayer2D.new()
	sound.stream = load("res://assets/audio/ambience/amb_car_pass_0%d.wav" % _rng.randi_range(1, 2))
	sound.bus = &"Ambience"
	sound.volume_db = -10.0
	sound.max_distance = 600
	car.add_child(sound)
	sound.play()
	var speed := _rng.randf_range(70.0, 105.0)
	var travel := 420.0
	var tween := create_tween()
	tween.tween_property(car, "position:x", x + dir * travel, travel / speed)
	tween.tween_callback(car.queue_free)
	var wheel := create_tween().set_loops(int(travel / speed / 0.12))
	wheel.tween_callback(func() -> void: if is_instance_valid(car): car.frame = 1 - car.frame).set_delay(0.12)


# ------------------------------------------------------------------ story
func on_exit(id: String) -> void:
	match id:
		"school":
			if going_home:
				return
			GameState.phase = "school"
			Scenes.change_room("classroom", "door")
		"home":
			if not going_home:
				await say("home_turn_back")
				return
			Scenes.change_room("garden", "gate")
		"loop":
			if _looped:
				return
			_looped = true
			await Scenes.fade_out(0.12)
			claire.position.x = float(layout["loop"]["back_to"])
			Scenes.camera.reset_smoothing()
			await get_tree().process_frame
			await Scenes.fade_in(0.25)


func setup() -> void:
	if going_home and GameState.day == 2:
		var anna := add_npc("anna", "res://assets/sprites/anna/spr_anna.json", claire.position + Vector2(18, 0), "left")
		anna.follow(claire, 18.0)


func on_enter(_spawn: String) -> void:
	if going_home and GameState.day == 2 and not GameState.get_flag("d2_walk_home_talk"):
		GameState.set_flag("d2_walk_home_talk")
		await say("walk_home_anna")
	elif not going_home and not GameState.get_flag(GameState.day_flag("street_intro")):
		GameState.set_flag(GameState.day_flag("street_intro"))
		await say("start")


func interact(id: String) -> void:
	await say(id)
