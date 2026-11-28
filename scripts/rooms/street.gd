extends Room
## The walk between home and school, seen from the side, with parallax layers.
##
## Claire walks along the park side of Elm Street. Behind her is a black iron fence and the
## park (forest, a pond, trails, benches); in front of her is the road, so the traffic passes
## between her and the camera. At the end of the walk the school stands back from the road
## behind the park fence. It is drawn in 3D from many angles (assets/street/school_3d.png),
## and the frame is picked from where it is on screen, so it turns as you walk up to it.
##
## Everything is built from data/street_layouts.json (one layout per day) and the sprites in
## assets/street/. To move, add or remove things on a day's walk, edit the JSON; to redraw
## something, replace its PNG (same name).
##
## Morning: from home (left) to school (right). Afternoon on day 2: back home with Anna.

const ART := "res://assets/street/"
const GROUND_Y := 99           # where Claire's feet are (the sidewalk is 92 to 104)
const FENCE_Y := 92            # bottom of the fence, back edge of the sidewalk
const BACK_BASE := 93          # things standing against the fence (behind Claire)
const CURB_BASE := 105         # things standing at the curb (in front of Claire)
const SCREEN := Vector2(240, 135)
## The park's layers, farthest first: scroll speed, where things stand, draw order, grass.
const PARK_LAYERS := [
	{"key": "far", "scale": 0.3, "base": 71, "z": -86, "tufts": "tufts_far"},
	{"key": "mid", "scale": 0.45, "base": 75, "z": -83, "tufts": "tufts_mid"},
	{"key": "trail", "scale": 0.6, "base": 80, "z": -76, "tufts": "tufts_trail", "strip": "trail"},
	{"key": "near", "scale": 0.8, "base": 86, "z": -72, "tufts": "tufts_near"},
]
const SCHOOL_Z := -80          # between the trees behind it and the trail in front
const HOME_Z := -74            # between the trail behind it and the bushes in front
const HOME_LOT := 130          # how far Claire's front yard (the picket fence) reaches past the start
const LANES := [               # [scroll speed, bottom of the cars, draw order, direction]
	[1.06, 114.0, 12, -1],
	[1.16, 120.0, 20, 1],
]

var layout: Dictionary
var going_home := false
var _clouds: Array[Sprite2D] = []
var _cloud_speed := 4.0
var _car_timer := 1.5
var _rng := RandomNumberGenerator.new()
var _emory: AnimatedSprite2D
var _water: Array[Sprite2D] = []
var _water_timer := 0.0
var _lanes: Array[Parallax2D] = []
## Things drawn in 3D from many angles (the school, Claire's house): dicts of sprite, meta,
## the world x of their front path, and the path's slabs.
var _persp: Array[Dictionary] = []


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
	# day 3's walk is three different stretches of street, one scene each (3a, 3b, 3c)
	var key := str(clampi(GameState.day, 1, 3))
	if key == "3":
		key = "3" + str(GameState.get_flag("d3_street_part", "a"))
	layout = all[key]
	room_size = Vector2i(int(layout["length"]), 135)
	_build()


func _tex(name: String) -> Texture2D:
	# the Monet look uses the copies in the colours of "Woman with a Parasol"
	if Scenes.look == "monet" and ResourceLoader.exists(ART + name + "_out.png"):
		return load(ART + name + "_out.png")
	return load(ART + name + ".png")


func _layer(scale: float, z: int, layer_name := "") -> Parallax2D:
	var p := Parallax2D.new()
	p.scroll_scale = Vector2(scale, 0.0)
	p.z_index = z
	p.ignore_camera_scroll = false
	if layer_name != "":
		p.name = layer_name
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


func _prop(parent: Node, name: String, x: float, base_y: float, z := 0, frames := 1) -> Sprite2D:
	var t := _tex(name)
	var s := Sprite2D.new()
	s.texture = t
	s.hframes = frames
	s.centered = false
	s.offset = Vector2(-floorf(t.get_width() / frames / 2.0), -t.get_height())
	s.position = Vector2(x, base_y)
	s.z_index = z
	parent.add_child(s)
	return s


## Where a layer's x lines up with the sidewalk when Claire is at world x (the screen centre).
func _layer_x(world_x: float, scale: float) -> float:
	return SCREEN.x / 2.0 + (world_x - SCREEN.x / 2.0) * scale


func _build() -> void:
	var length: float = layout["length"]
	var start: float = layout["start"]
	var has_school: bool = layout.get("school_x") != null
	var has_home: bool = layout.get("home", true)
	var school_x: float = float(layout["school_x"]) if has_school else 0.0
	# sky: fixed to the screen
	var sky := Sprite2D.new()
	sky.texture = _tex("sky_afternoon" if going_home else String(layout["sky"]))
	sky.centered = false
	_layer(0.0, -100).add_child(sky)
	# clouds drift slowly (backwards on day 3)
	_cloud_speed = float(layout["clouds_speed"])
	var cloud_layer := _layer(0.08, -95)
	for i in 6:
		var c := Sprite2D.new()
		c.texture = _tex("cloud_%d" % (i % 3 + 1))
		c.centered = false
		c.position = Vector2(i * 95 + _rng.randi_range(0, 40), 4 + (i * 11) % 22)
		cloud_layer.add_child(c)
		_clouds.append(c)
	# the park: the forest at the back, the grass, then each layer of trees and bushes
	var forest := _layer(0.15, -90)
	_strip(forest, "park_forest", 68 - _tex("park_forest").get_height(), -60, length * 0.15 + 300)
	var ground := Sprite2D.new()
	ground.texture = _tex("park_ground")
	ground.centered = false
	ground.position = Vector2(0, 64)
	_layer(0.0, -88).add_child(ground)
	var park: Dictionary = layout["park"]
	for info in PARK_LAYERS:
		var scale: float = info["scale"]
		var base: int = info["base"]
		var layer := _layer(scale, info["z"], "Park_" + str(info["key"]))
		if info.has("strip"):
			_strip(layer, info["strip"], base - 3, -60, length * scale + 300, -2)
		var tufts := _tex(info["tufts"])
		_strip(layer, info["tufts"], base - tufts.get_height() + 1, -60, length * scale + 300, -1)
		for item in park.get(info["key"], []):
			var animated: bool = item.get("anim", false)
			var s := _prop(layer, item["sprite"], float(item["x"]), base + float(item.get("y", 0)), int(item.get("z", 0)), 2 if animated else 1)
			if animated:
				s.frame = _rng.randi_range(0, 1)
				_water.append(s)
	# the school at the end, Claire's house at the start, each with a path to the sidewalk
	if has_school:
		_add_persp("school_3d", school_x, SCHOOL_Z)
	if has_home:
		_add_persp("home_3d", start, HOME_Z)
	# the front yard's picket fence, then the park's iron fence, with the school gate at the end
	var fence_h := _tex("fence").get_height()
	var fence_from := -60.0
	if has_home:
		var lot_end := start + HOME_LOT
		_strip(self, "picket_fence", FENCE_Y - _tex("picket_fence").get_height(), -60, start - 9, -60)
		_strip(self, "picket_fence", FENCE_Y - _tex("picket_fence").get_height(), start + 9, lot_end, -60)
		for x in [start - 10, start + 10]:
			_prop(self, "picket_post", x, FENCE_Y, -59)
		_prop(self, "fence_pillar", lot_end + 2, FENCE_Y, -59)
		fence_from = lot_end + 4
	if has_school:
		_strip(self, "fence", FENCE_Y - fence_h, fence_from, school_x - 15, -60)
		_strip(self, "fence", FENCE_Y - fence_h, school_x + 15, length + 60, -60)
		for x in [school_x - 18, school_x + 18]:
			_prop(self, "fence_pillar", x, FENCE_Y, -59)
		_prop(self, "gate_open", school_x - 10, FENCE_Y, -59)
		var gate_r := _prop(self, "gate_open", school_x + 10, FENCE_Y, -59)
		gate_r.flip_h = true
	else:
		_strip(self, "fence", FENCE_Y - fence_h, fence_from, length + 60, -60)
	# Claire's side: sidewalk, curb and gutter, and everything standing on them
	_strip(self, "sidewalk", FENCE_Y, -60, length + 60, -55)
	_strip(self, "curb", 104, -60, length + 60, -54)
	for g in layout["gutter"]:
		_prop(self, g["sprite"], float(g["x"]), 108, -53)
		_add_spot("Interact_" + str(g["id"]) + "_%d" % int(g["x"]), preload("res://scripts/interactable.gd"), Rect2(float(g["x"]) - 10, 86, 20, 22), {"id": g["id"]})
	for n in layout["near"]:
		var x := float(n["x"])
		var w := 14.0
		var sprite_name := str(n["sprite"])
		if sprite_name != "":
			var at := str(n.get("at", "back"))
			var base := BACK_BASE if at == "back" else (CURB_BASE if at == "curb" else GROUND_Y + 2)
			var z := -40 if at == "back" else (5 if at == "curb" else -52)
			var s := _prop(self, sprite_name, x, base, z)
			w = s.texture.get_width()
			if sprite_name.begins_with("puddle"):
				_add_surface("puddle", Rect2(x - w / 2.0 + 2, GROUND_Y - 3, w - 4, 6))
		_add_spot("Interact_" + str(n["id"]) + "_%d" % int(x), preload("res://scripts/interactable.gd"), Rect2(x - w / 2 - 3, 84, w + 6, 24), {"id": n["id"]})
	# the road, with the traffic in front of Claire, and the near curb at the bottom
	var road := _layer(1.1, 10, "Road")
	_strip(road, "road", 108, -60, length * 1.1 + 300)
	for lane in LANES:
		_lanes.append(_layer(lane[0], lane[2]))
	var near := _layer(1.24, 30)
	_strip(near, "near_curb", 120, -60, length * 1.24 + 300)
	# the park on Claire's side of the road: bushes along the bottom of the screen
	var bx := 40.0
	var bi := 0
	while bx < length * 1.24 + 240:
		_prop(near, "bush_a" if bi % 2 == 0 else "bush_b", bx, 138, 1)
		bi += 1
		bx += 70.0 + float((bi * 37) % 50)
	# birds on the fence (and, on day 3, stuck in the air)
	for x in layout.get("birds", []):
		_add_bird(self, float(x), FENCE_Y - fence_h - 2, true).z_index = -59
	var mid_layer := get_node("Park_mid")
	for b in layout.get("flying_birds", []):
		_add_bird(mid_layer, _layer_x(float(b[0]), 0.45), float(b[1]), false)
	# falling leaves
	if layout.get("leaves", false):
		_add_leaves()
	# spots: where Claire starts and the ends of the walk
	var spots := Node2D.new()
	spots.name = "Spots"
	add_child(spots)
	var home_spawn := Marker2D.new()
	home_spawn.name = "Spawn_home"
	home_spawn.position = Vector2(start, GROUND_Y)
	home_spawn.set_meta("facing", "right")
	spots.add_child(home_spawn)
	if has_school:
		var school_spawn := Marker2D.new()
		school_spawn.name = "Spawn_school"
		school_spawn.position = Vector2(school_x - 16, GROUND_Y)
		school_spawn.set_meta("facing", "left")
		spots.add_child(school_spawn)
		_add_spot("Exit_school", preload("res://scripts/exit_area.gd"), Rect2(school_x - 4, 88, 30, 20), {"id": "school"}, spots)
	else:
		# the walk carries on in the next scene (day 3)
		_add_spot("Exit_next", preload("res://scripts/exit_area.gd"), Rect2(length - 24, 88, 24, 20), {"id": "next"}, spots)
	if has_home:
		_add_spot("Exit_home", preload("res://scripts/exit_area.gd"), Rect2(start - 26, 88, 22, 20), {"id": "home"}, spots)
	# edges Claire can't walk past
	var walls := StaticBody2D.new()
	for x in [start - 40 if has_home else 4.0, school_x + 40 if has_school else length + 6.0]:
		var shape := CollisionShape2D.new()
		var r := RectangleShape2D.new()
		r.size = Vector2(10, 60)
		shape.shape = r
		shape.position = Vector2(x, GROUND_Y)
		walls.add_child(shape)
	add_child(walls)
	# people
	for p in layout.get("people", []):
		if going_home:
			continue
		match str(p["kind"]):
			"dog_walker":
				var npc := add_npc("neighbor", "res://assets/sprites/neighbor/spr_neighbor.json", Vector2(float(p["x"]), GROUND_Y + 1), "left")
				npc.walk_speed = 14.0
				_walk_dog(npc)
			"emory":
				# in the park, on the trail, behind the fence
				_emory = AnimatedSprite2D.new()
				_emory.sprite_frames = AsepriteSheet.load_frames("res://assets/sprites/emory/spr_emory.json", Scenes.sprite_variant())
				_emory.centered = false
				_emory.offset = Vector2(-8, -28)
				_emory.position = Vector2(_layer_x(float(p["x"]), 0.6) + 20, 80)
				_emory.z_index = 1
				get_node("Park_trail").add_child(_emory)
				_emory.play("idle_down")


## Adds something drawn in 3D from many angles (school_3d.png / .json, home_3d...): its
## front path starts at world_x on the sidewalk.
func _add_persp(name: String, world_x: float, z: int) -> void:
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ART + name + ".json"))
	var sprite := Sprite2D.new()
	sprite.name = name
	sprite.texture = _tex(name)
	sprite.hframes = int(meta["cols"])
	sprite.vframes = int(meta["rows"])
	sprite.centered = false
	sprite.offset = -Vector2(meta["anchor"][0], meta["anchor"][1])
	sprite.z_index = z
	add_child(sprite)
	# the concrete path from the sidewalk to the steps, in slabs (redrawn every frame in
	# perspective, so it lines up with the gate and with the building)
	var slabs: Array[Polygon2D] = []
	for i in 6:
		var slab := Polygon2D.new()
		slab.color = Color("bdbbb3") if i % 2 == 0 else Color("b0aea6")
		slab.z_index = -69
		add_child(slab)
		slabs.append(slab)
	_persp.append({"sprite": sprite, "meta": meta, "x": world_x, "path": slabs})
	_update_persp()


## Puts each 3D thing where it should be for the camera, picks the frame drawn from that
## angle and redraws its path. Something twice as far away as the fence moves half as fast.
func _update_persp() -> void:
	var cam_left := -get_viewport().get_canvas_transform().origin.x
	var centre := cam_left + SCREEN.x / 2.0
	for p in _persp:
		var meta: Dictionary = p["meta"]
		var sprite: Sprite2D = p["sprite"]
		var focal: float = meta["focal"]
		var eye: float = meta["eye"]
		var dc: float = meta["fence_distance"]
		var ds: float = meta["distance"]
		var horizon: float = meta["horizon"]
		var sx := (float(p["x"]) - centre) * dc / ds
		var visible_now := sx < 330.0 and sx > -300.0
		sprite.visible = visible_now
		for slab in p["path"]:
			slab.visible = visible_now
		if not visible_now:
			continue
		var i := int(roundf((sx - float(meta["sx_min"])) / float(meta["sx_step"])))
		sprite.frame = clampi(i, 0, int(meta["frames"]) - 1)
		sprite.position = Vector2(roundf(centre + sx), roundf(horizon + focal * eye / ds))
		# camera position in metres, relative to the building's centre line
		var cam_m := (centre - float(p["x"])) * dc / focal
		var hw: float = meta["path_half_width"]
		var z0: float = meta["path_from"]
		var z1: float = meta["path_to"]
		var slabs: Array = p["path"]
		for k in slabs.size():
			var za := lerpf(z0, z1, float(k) / slabs.size())
			var zb := lerpf(z0, z1, float(k + 1) / slabs.size())
			var pts := PackedVector2Array()
			for corner in [[-hw, za], [hw, za], [hw, zb], [-hw, zb]]:
				var z: float = corner[1]
				pts.append(Vector2(roundf(centre + focal * (corner[0] - cam_m) / z), roundf(horizon + focal * eye / z)))
			(slabs[k] as Polygon2D).polygon = pts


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


## A patch of ground with its own footstep sound (the puddle).
func _add_surface(surface: String, rect: Rect2) -> void:
	var a := Area2D.new()
	a.name = "Surface_" + surface
	var shape := CollisionPolygon2D.new()
	shape.name = "Shape"
	shape.polygon = PackedVector2Array([rect.position, Vector2(rect.end.x, rect.position.y), rect.end, Vector2(rect.position.x, rect.end.y)])
	a.add_child(shape)
	a.set_script(preload("res://scripts/surface_area.gd"))
	a.set("surface", surface)
	add_child(a)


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
		b.play("sit" if sitting else "fly")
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
	p.amount = 8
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
		npc.walk_to(Vector2(float(layout["start"]) - 120, GROUND_Y + 1), 14.0)


func _process(delta: float) -> void:
	var cam_left := -get_viewport().get_canvas_transform().origin.x
	# clouds drift, wrapping around
	for c in _clouds:
		c.position.x += _cloud_speed * delta
		if c.position.x > cam_left * 0.08 + 300:
			c.position.x -= 600
		elif c.position.x < cam_left * 0.08 - 300:
			c.position.x += 600
	# the pond ripples and the ducks bob (not on day 3)
	if not layout.get("still_water", false):
		_water_timer -= delta
		if _water_timer <= 0.0:
			_water_timer = 0.6
			for w in _water:
				if _rng.randf() < 0.6:
					w.frame = 1 - w.frame
	# cars come by now and then
	_car_timer -= delta
	if _car_timer <= 0.0:
		_car_timer = _rng.randf_range(3.0, 7.0)
		_spawn_car(cam_left)
	_update_persp()
	# Emory, in the park on day 3, turns to keep watching her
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


func _spawn_car(cam_left: float) -> void:
	var names := ["car_sedan", "car_wagon", "car_pickup"]
	var t := _tex(names[_rng.randi() % names.size()])
	var lane_i := _rng.randi() % LANES.size()
	var lane: Array = LANES[lane_i]
	var layer := _lanes[lane_i]
	var dir: int = lane[3]
	var car := Sprite2D.new()
	car.texture = t
	car.hframes = 2
	car.centered = false
	var x := cam_left * float(lane[0]) + (-100.0 if dir > 0 else SCREEN.x + 20.0)
	car.position = Vector2(x, float(lane[1]) - t.get_height())
	car.flip_h = dir < 0
	layer.add_child(car)
	var sound := AudioStreamPlayer2D.new()
	sound.stream = load("res://assets/audio/ambience/amb_car_pass_0%d.wav" % _rng.randi_range(1, 2))
	sound.bus = &"Ambience"
	sound.volume_db = -8.0 if lane_i == 1 else -10.0
	sound.max_distance = 600
	car.add_child(sound)
	sound.play()
	var speed := _rng.randf_range(70.0, 105.0)
	var travel := 480.0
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
			# turn in at the gate and walk up the path
			lock(true)
			await claire.walk_to(Vector2(float(layout["school_x"]), GROUND_Y), 40.0)
			claire.face("up")
			lock(false)
			Scenes.change_room("classroom", "door")
		"home":
			if not going_home:
				await say("home_turn_back")
				return
			# up the front path, round the side of the house to the garden
			lock(true)
			await claire.walk_to(Vector2(float(layout["start"]), GROUND_Y), 40.0)
			claire.face("up")
			lock(false)
			Scenes.change_room("garden", "gate")
		"next":
			# on to the next stretch of street (day 3)
			var part := str(GameState.get_flag("d3_street_part", "a"))
			GameState.set_flag("d3_street_part", "b" if part == "a" else "c")
			Scenes.change_room("street", "home")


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
