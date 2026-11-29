extends Room
## The walk between home and school, seen from the side, close up (the camera is zoomed 2x,
## so the screen shows 120 x 68 game pixels).
##
## Claire walks along a cream flagstone path through a garden park. Behind her: a rose hedge,
## the park (a pavilion, stone lanterns, a fountain, cypresses) and a huge forest whose
## canopies go off the top of the screen. In front of her: a rose bed and a lily pond, then
## the road, where passing cars are dark, out-of-focus shapes nearest the camera.
## Sun comes through the leaves: dappled light (Godot lights on the Pixel Art Lighter normal
## maps), beams slanting through the canopy, a glow on the brightest leaves and flowers, and
## lit lanterns.
##
## The art is in assets/street/gw_*.png (made by tools/placeholder_art/garden_walk.py). What
## stands where on each day's walk comes from data/street_layouts.json; the park and its
## pavilions, lanterns and fountains are scattered from a seed per day.
##
## Morning: from home (left) to school (right). Afternoon on day 2: back home with Anna.

const ART := "res://assets/street/"
const VIEW := Vector2(120, 68)   # what the camera shows
const GROUND_Y := 45             # where Claire's feet are (the path is 36 to 53)
const BACK_EDGE := 38            # bottom of the hedge, the back edge of the path
const BACK_BASE := 39            # things standing at the back of the path (behind Claire)
const CURB_BASE := 53            # things standing at the front edge of the path (in front of her)
const PARK_BASE := 37            # the lawn behind the hedge
const Y_SHIFT := -56             # the 3D house and school were drawn for the old, far camera
const SCHOOL_Z := -74
const HOME_Z := -74
const HOME_LOT := 130            # how far Claire's front yard (the picket fence) reaches
const LIT := 3                   # light mask: things the sun through the leaves falls on
const CAR_SCALE := 1.6           # how fast the cars' layer moves (nearest the camera)

var layout: Dictionary
var going_home := false
var _clouds: Array[Sprite2D] = []
var _cloud_speed := 4.0
var _car_timer := 1.5
var _rng := RandomNumberGenerator.new()
var _emory: AnimatedSprite2D
var _water: Array[Sprite2D] = []
var _water_timer := 0.0
var _layers: Array[Dictionary] = []      # {node, scale}
var _car_layer: Node2D
var _shafts: Array[Sprite2D] = []
var _glows: Array[Sprite2D] = []
var _lanterns: Array[Dictionary] = []    # {light, glow, phase}
var _dapples: Array[PointLight2D] = []
var _time := 0.0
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
	camera_zoom = 2.0
	ambient = Color(0.74, 0.77, 0.75)
	process_physics_priority = 10     # after the camera has moved
	going_home = GameState.phase == "afternoon"
	var all: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/street_layouts.json"))
	# day 3's walk is three different stretches of street, one scene each (3a, 3b, 3c)
	var key := str(clampi(GameState.day, 1, 3))
	if key == "3":
		key = "3" + str(GameState.get_flag("d3_street_part", "a"))
	layout = all[key]
	room_size = Vector2i(int(layout["length"]), int(VIEW.y))
	_build(key)


func place_claire(c: CharacterBody2D, spawn: String) -> void:
	_set_lit(c)
	super.place_claire(c, spawn)


## Lets the sun through the leaves fall on someone (each drawn part of them).
func _set_lit(n: Node) -> void:
	if n is CanvasItem:
		(n as CanvasItem).light_mask |= LIT
	for child in n.get_children():
		_set_lit(child)


## A picture, with its Pixel Art Lighter normal map if there is one (<name>_n.png), so the
## lights give it relief. The Monet look uses the street's recoloured copies (<name>_out.png).
func _tex(name: String) -> Texture2D:
	var path := ART + name + ".png"
	if Scenes.look == "monet" and ResourceLoader.exists(ART + name + "_out.png"):
		path = ART + name + "_out.png"
	var t: Texture2D = load(path)
	if ResourceLoader.exists(ART + name + "_n.png"):
		var ct := CanvasTexture.new()
		ct.diffuse_texture = t
		ct.normal_texture = load(ART + name + "_n.png")
		ct.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
		return ct
	return t


func _layer(scale: float, z: int, layer_name := "") -> Node2D:
	var n := Node2D.new()
	n.z_index = z
	if layer_name != "":
		n.name = layer_name
	add_child(n)
	_layers.append({"node": n, "scale": scale})
	return n


func _strip(parent: Node, name: String, y: float, from_x: float, to_x: float, z := 0, lit := true) -> Sprite2D:
	var t := _tex(name)
	var s := Sprite2D.new()
	s.texture = t
	s.centered = false
	s.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	s.region_enabled = true
	s.region_rect = Rect2(0, 0, to_x - from_x, t.get_height())
	s.position = Vector2(from_x, y)
	s.z_index = z
	s.light_mask = LIT if lit else 1
	parent.add_child(s)
	_add_glow(s, name)
	return s


func _prop(parent: Node, name: String, x: float, base_y: float, z := 0, frames := 1, lit := true) -> Sprite2D:
	var t := _tex(name)
	var s := Sprite2D.new()
	s.texture = t
	s.hframes = frames
	s.centered = false
	s.offset = Vector2(-floorf(t.get_width() / frames / 2.0), -t.get_height())
	s.position = Vector2(x, base_y)
	s.z_index = z
	s.light_mask = LIT if lit else 1
	parent.add_child(s)
	_add_glow(s, name)
	return s


## The bloom: a soft glow over the brightest leaves and flowers (<name>_glow.png), added on top.
func _add_glow(s: Sprite2D, name: String) -> void:
	if not ResourceLoader.exists(ART + name + "_glow.png"):
		return
	var g := Sprite2D.new()
	g.texture = load(ART + name + "_glow.png")
	g.centered = s.centered
	g.offset = s.offset
	g.hframes = s.hframes
	g.region_enabled = s.region_enabled
	g.region_rect = s.region_rect
	g.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	g.material = _additive()
	g.light_mask = 0
	g.z_index = 1
	g.modulate.a = 0.35
	s.add_child(g)
	_glows.append(g)


func _additive() -> CanvasItemMaterial:
	var m := CanvasItemMaterial.new()
	m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	m.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	return m


## Where a layer's x lines up with the path when Claire is at world x (the screen centre).
func _layer_x(world_x: float, scale: float) -> float:
	return VIEW.x / 2.0 + (world_x - VIEW.x / 2.0) * scale


func _build(key: String) -> void:
	var length: float = layout["length"]
	var start: float = layout["start"]
	var has_school: bool = layout.get("school_x") != null
	var has_home: bool = layout.get("home", true)
	var school_x: float = float(layout["school_x"]) if has_school else 0.0
	var day3 := key.begins_with("3")
	# sky, fixed to the screen, and clouds drifting slowly (backwards on day 3)
	var sky := Sprite2D.new()
	sky.texture = _tex("gw_sky")
	sky.centered = false
	_layer(0.0, -100, "Sky").add_child(sky)
	_cloud_speed = float(layout["clouds_speed"]) * 0.5
	var cloud_layer := _layer(0.05, -95)
	for i in 5:
		var c := Sprite2D.new()
		c.texture = _tex("gw_cloud_%d" % (i % 3 + 1))
		c.centered = false
		c.position = Vector2(i * 70 + _rng.randi_range(0, 30), -2 + (i * 7) % 12)
		cloud_layer.add_child(c)
		_clouds.append(c)
	# the forest: the far wall, then the huge trees close behind the park
	var far := _layer(0.3, -90, "Forest_far")
	_strip(far, "gw_forest_far", 40 - _tex("gw_forest_far").get_height(), -80, length * 0.3 + 200, 0, false)
	var big := _layer(0.55, -86, "Forest_big")
	_strip(big, "gw_forest_big", 41 - _tex("gw_forest_big").get_height(), -80, length * 0.55 + 200)
	# the park behind the hedge: pavilions, lanterns, fountains, cypresses and roses
	var park := _layer(0.75, -78, "Park")
	_scatter_park(park, length, key, day3)
	# the light coming down through the canopy, between the park and the path
	var beams := _layer(0.8, 45, "Light_shafts")
	var shaft := _strip(beams, "gw_shafts", -46, -80, length * 0.8 + 200, 0, false)
	shaft.material = _additive()
	shaft.modulate.a = 0.5
	_shafts.append(shaft)
	var motes := Node2D.new()
	motes.set_script(preload("res://scripts/dust_motes.gd"))
	motes.set("area", Rect2(-40, -10, length * 0.8 + 160, 64))
	motes.set("count", int(length / 8))
	motes.material = _additive()
	beams.add_child(motes)
	# the 3D house at the start and the school at the end
	if has_school:
		_add_persp("school_3d", school_x, SCHOOL_Z)
	if has_home:
		_add_persp("home_3d", start, HOME_Z)
	# the back of the path: Claire's picket fence, then the rose hedge, with the school gate
	var hedge_h := _tex("gw_hedge").get_height()
	var hedge_from := -60.0
	if has_home:
		var lot_end := start + HOME_LOT
		var ph := _tex("picket_fence").get_height()
		_strip(self, "picket_fence", BACK_EDGE - ph, -60, start - 9, -60)
		_strip(self, "picket_fence", BACK_EDGE - ph, start + 9, lot_end, -60)
		for x in [start - 10, start + 10]:
			_prop(self, "picket_post", x, BACK_EDGE, -59)
		hedge_from = lot_end + 2
	if has_school:
		_strip(self, "gw_hedge", BACK_EDGE - hedge_h, hedge_from, school_x - 14, -60)
		_strip(self, "gw_hedge", BACK_EDGE - hedge_h, school_x + 14, length + 60, -60)
		for x in [school_x - 18, school_x + 18]:
			_prop(self, "fence_pillar", x, BACK_EDGE, -59)
		_prop(self, "gate_open", school_x - 10, BACK_EDGE, -59)
		var gate_r := _prop(self, "gate_open", school_x + 10, BACK_EDGE, -59)
		gate_r.flip_h = true
	else:
		_strip(self, "gw_hedge", BACK_EDGE - hedge_h, hedge_from, length + 60, -60)
	# the path, and everything standing on it
	_strip(self, "gw_paving", 36, -60, length + 60, -56)
	for g in layout["gutter"]:
		_prop(self, "gw_drain", float(g["x"]), 52, -53)
		_add_spot("Interact_" + str(g["id"]) + "_%d" % int(g["x"]), preload("res://scripts/interactable.gd"), Rect2(float(g["x"]) - 10, 32, 20, 22), {"id": g["id"]})
	const NEW_ART := {"bench": "gw_bench", "lamp_post": "gw_lamp_post", "puddle": "gw_puddle", "puddle_dark": "gw_puddle_dark"}
	for n in layout["near"]:
		var x := float(n["x"])
		var w := 14.0
		var sprite_name := str(n["sprite"])
		if sprite_name != "":
			var at := str(n.get("at", "back"))
			var base := BACK_BASE if at == "back" else (CURB_BASE if at == "curb" else GROUND_Y + 3)
			var z := -40 if at == "back" else (5 if at == "curb" else -52)
			var s := _prop(self, NEW_ART.get(sprite_name, sprite_name), x, base, z)
			w = s.texture.get_width()
			if sprite_name.begins_with("puddle"):
				_add_surface("puddle", Rect2(x - w / 2.0 + 2, GROUND_Y - 3, w - 4, 6))
			if sprite_name == "lamp_post":
				_add_lantern(self, Vector2(x, base - 29), z, 0.9)
		_add_spot("Interact_" + str(n["id"]) + "_%d" % int(x), preload("res://scripts/interactable.gd"), Rect2(x - w / 2 - 3, 30, w + 6, 24), {"id": n["id"]})
	# in front of the path: the rose bed and the ponds
	var bed := _layer(1.2, 20, "Rose_bed")
	_strip(bed, "gw_front", 50, -80, length * 1.2 + 200)
	var px := 260.0 + float(hash(key) % 120)
	while px < length * 1.2 + 100:
		var pond := _prop(bed, "gw_pond", px, 70, 1)
		if not layout.get("still_water", false):
			_water.append(pond)
		px += 380.0 + float(hash(key + str(px)) % 200)
	# the cars, nearest the camera
	_car_layer = _layer(CAR_SCALE, 40, "Cars")
	# sun through the leaves: dappled light on the path, the park, the hedge and Claire
	var sun := DirectionalLight2D.new()
	sun.color = Color(1.0, 0.95, 0.82)
	sun.energy = 0.1
	sun.height = 0.55
	sun.rotation_degrees = 35.0
	sun.range_item_cull_mask = 2
	add_child(sun)
	var dapple_tex: Texture2D = load(ART + "gw_dapple.png")
	var dx := -64.0
	while dx < length + 128:
		var l := PointLight2D.new()
		l.texture = dapple_tex
		l.color = Color(1.0, 0.94, 0.78)
		l.energy = 0.42
		l.height = 30.0
		l.range_item_cull_mask = 2
		l.position = Vector2(dx + 64, 34)
		l.set_meta("home", l.position)
		add_child(l)
		_dapples.append(l)
		dx += 128.0
	# birds on the hedge (and, on day 3, stuck in the air)
	for x in layout.get("birds", []):
		_add_bird(self, float(x), BACK_EDGE - hedge_h + 2, true).z_index = -58
	for b in layout.get("flying_birds", []):
		_add_bird(park, _layer_x(float(b[0]), 0.75), float(b[1]) * 0.4 - 4, false)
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
		_add_spot("Exit_school", preload("res://scripts/exit_area.gd"), Rect2(school_x - 4, 34, 30, 20), {"id": "school"}, spots)
	else:
		# the walk carries on in the next scene (day 3)
		_add_spot("Exit_next", preload("res://scripts/exit_area.gd"), Rect2(length - 24, 34, 24, 20), {"id": "next"}, spots)
	if has_home:
		_add_spot("Exit_home", preload("res://scripts/exit_area.gd"), Rect2(start - 26, 34, 22, 20), {"id": "home"}, spots)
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
				_set_lit(npc)
				_walk_dog(npc)
			"emory":
				# in the park, behind the hedge, watching her
				_emory = AnimatedSprite2D.new()
				_emory.sprite_frames = AsepriteSheet.load_frames("res://assets/sprites/emory/spr_emory.json", Scenes.sprite_variant())
				_emory.centered = false
				_emory.offset = Vector2(-8, -28)
				_emory.position = Vector2(_layer_x(float(p["x"]), 0.75) + 14, PARK_BASE + 2)
				_emory.z_index = 3
				_emory.light_mask = LIT
				park.add_child(_emory)
				_emory.play("idle_down")
	_update_layers()


## The park behind the hedge, the same every time for a given day.
func _scatter_park(park: Node2D, length: float, key: String, day3: bool) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = hash("park" + key)
	var x := -20.0
	var last := ""
	while x < length * 0.75 + 140:
		var roll := r.randf()
		var kind := "gw_roses"
		if roll < 0.12 and last != "gw_pavilion":
			kind = "gw_pavilion"
		elif roll < 0.3:
			kind = "gw_lantern"
		elif roll < 0.4:
			kind = "gw_lantern_tower"
		elif roll < 0.5 and last != "gw_fountain":
			kind = "gw_fountain"
		elif roll < 0.68:
			kind = "gw_cypress" if r.randf() < 0.6 else "gw_cypress_small"
		elif roll < 0.84:
			kind = "gw_roses_white"
		var frames := 2 if kind == "gw_fountain" else 1
		var s := _prop(park, kind, x, PARK_BASE + r.randi_range(0, 2), r.randi_range(-2, 2), frames)
		if kind == "gw_fountain" and not day3:
			_water.append(s)
		if kind == "gw_lantern":
			_add_lantern(park, Vector2(x, PARK_BASE - 13), 0, 0.6)
		elif kind == "gw_lantern_tower":
			_add_lantern(park, Vector2(x, PARK_BASE - 30), 0, 0.7)
		var w := float(s.texture.get_width()) / frames
		x += w * 0.5 + r.randf_range(14, 46)
		last = kind


## A lit lantern: a soft glow you can see, and a little warm light on what's around it.
func _add_lantern(parent: Node, at: Vector2, z: int, strength: float) -> void:
	var g := Sprite2D.new()
	g.texture = load(ART + "gw_lantern_glow.png")
	g.position = at
	g.material = _additive()
	g.light_mask = 0
	g.z_index = z + 2
	g.modulate.a = 0.8 * strength
	parent.add_child(g)
	var l := PointLight2D.new()
	l.texture = load(ART + "gw_lantern_glow.png")
	l.texture_scale = 1.6
	l.color = Color(1.0, 0.86, 0.6)
	l.energy = 0.9 * strength
	l.height = 8.0
	l.range_item_cull_mask = 2
	l.position = at
	parent.add_child(l)
	_lanterns.append({"light": l, "glow": g, "phase": _rng.randf() * TAU, "energy": l.energy})


## Adds something drawn in 3D from many angles (school_3d.png / .json, home_3d...): its
## front path starts at world_x on the path.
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
	sprite.light_mask = LIT
	add_child(sprite)
	# the stone path from the hedge to the steps, in slabs (redrawn every frame in
	# perspective, so it lines up with the gate and with the building)
	var slabs: Array[Polygon2D] = []
	for i in 6:
		var slab := Polygon2D.new()
		slab.color = Color("ebe7c5") if i % 2 == 0 else Color("d3d8b8")
		slab.z_index = -69
		slab.light_mask = LIT
		add_child(slab)
		slabs.append(slab)
	_persp.append({"sprite": sprite, "meta": meta, "x": world_x, "path": slabs})


## Puts each 3D thing where it should be for the camera, picks the frame drawn from that
## angle and redraws its path. Something twice as far away as the hedge moves half as fast.
func _update_persp(cam_left: float) -> void:
	var centre := cam_left + VIEW.x / 2.0
	for p in _persp:
		var meta: Dictionary = p["meta"]
		var sprite: Sprite2D = p["sprite"]
		var focal: float = meta["focal"]
		var eye: float = meta["eye"]
		var dc: float = meta["fence_distance"]
		var ds: float = meta["distance"]
		var horizon: float = float(meta["horizon"]) + Y_SHIFT
		var sx := (float(p["x"]) - centre) * dc / ds
		var visible_now := sx < 300.0 and sx > -280.0
		sprite.visible = visible_now
		for slab in p["path"]:
			slab.visible = visible_now
		if not visible_now:
			continue
		var i := int(roundf((sx - float(meta["sx_min"])) / float(meta["sx_step"])))
		sprite.frame = clampi(i, 0, int(meta["frames"]) - 1)
		sprite.position = Vector2(roundf(centre + sx), roundf(horizon + focal * eye / ds))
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
	b.light_mask = LIT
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
	p.amount = 6
	p.lifetime = 7.0
	p.preprocess = 7.0
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(80, 4)
	p.position = Vector2(70, -6)
	p.direction = Vector2(-0.4, 1)
	p.spread = 25
	p.gravity = Vector2(-3, 6)
	p.initial_velocity_min = 3
	p.initial_velocity_max = 8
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
	dog.light_mask = LIT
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


func _cam_left() -> float:
	if Scenes.camera == null:
		return 0.0
	return roundf(Scenes.camera.get_screen_center_position().x - VIEW.x / 2.0)


## Moves each layer for the camera: a layer with scale 0.5 moves half as fast as the path.
func _update_layers() -> void:
	var cam_left := _cam_left()
	for l in _layers:
		(l["node"] as Node2D).position.x = roundf(cam_left * (1.0 - float(l["scale"])))
	_update_persp(cam_left)


func _physics_process(_delta: float) -> void:
	_update_layers()


func _process(delta: float) -> void:
	_time += delta
	var cam_left := _cam_left()
	# clouds drift, wrapping around
	for c in _clouds:
		c.position.x += _cloud_speed * delta
		if c.position.x > cam_left * 0.05 + 220:
			c.position.x -= 360
		elif c.position.x < cam_left * 0.05 - 140:
			c.position.x += 360
	var still: bool = layout.get("still_water", false)
	# the fountains shimmer and the ponds ripple (not on day 3)
	if not still:
		_water_timer -= delta
		if _water_timer <= 0.0:
			_water_timer = 0.5
			for w in _water:
				if w.hframes > 1 and _rng.randf() < 0.7:
					w.frame = 1 - w.frame
	# the light breathes: the leaves sway, the beams and the glow swell and fade, the
	# lanterns flicker (on day 3 it all holds still)
	if not still:
		for l in _dapples:
			var home: Vector2 = l.get_meta("home")
			l.position = home + Vector2(sin(_time * 0.7 + home.x * 0.03) * 2.0, cos(_time * 0.5 + home.x * 0.05) * 1.0)
		for s in _shafts:
			s.modulate.a = 0.42 + 0.12 * sin(_time * 0.4)
		for g in _glows:
			g.modulate.a = 0.3 + 0.1 * sin(_time * 0.9 + g.get_instance_id() % 7)
	for lt in _lanterns:
		var f := 0.85 + 0.1 * sin(_time * 7.0 + float(lt["phase"])) + 0.05 * sin(_time * 13.0 + float(lt["phase"]) * 2.0)
		(lt["light"] as PointLight2D).energy = float(lt["energy"]) * (1.0 if still else f)
	# cars come by now and then
	_car_timer -= delta
	if _car_timer <= 0.0:
		_car_timer = _rng.randf_range(3.5, 8.0)
		_spawn_car(cam_left)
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


## A car going past nearest the camera: a dark shape, out of focus.
func _spawn_car(cam_left: float) -> void:
	var names := ["gw_car_sedan", "gw_car_wagon", "gw_car_pickup"]
	var t: Texture2D = load(ART + names[_rng.randi() % names.size()] + ".png")
	var dir := 1 if _rng.randf() < 0.5 else -1
	var car := Sprite2D.new()
	car.texture = t
	car.centered = false
	car.light_mask = 0
	var x := cam_left * CAR_SCALE + (-t.get_width() - 10.0 if dir > 0 else VIEW.x + 10.0)
	car.position = Vector2(x, 73 - t.get_height() + _rng.randi_range(0, 3))
	car.flip_h = dir < 0
	_car_layer.add_child(car)
	var sound := AudioStreamPlayer.new()
	sound.stream = load("res://assets/audio/ambience/amb_car_pass_0%d.wav" % _rng.randi_range(1, 2))
	sound.bus = &"Ambience"
	sound.volume_db = -8.0
	car.add_child(sound)
	sound.play()
	var speed := _rng.randf_range(110.0, 160.0)
	var travel := VIEW.x + t.get_width() * 2 + 40.0
	var tween := create_tween()
	tween.tween_property(car, "position:x", x + dir * travel, travel / speed)
	tween.tween_callback(car.queue_free)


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
		_set_lit(anna)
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
