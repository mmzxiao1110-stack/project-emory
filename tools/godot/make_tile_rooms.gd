extends Node
## Builds the starter files for the tile rooms. Run once (after the pictures are imported):
##
##   godot --headless --path . --import
##   godot --headless --path . tools/godot/make_tile_rooms.tscn            (only writes missing files)
##   godot --headless --path . tools/godot/make_tile_rooms.tscn -- --force (overwrites them)
##
## Writes:
##   assets/tiles/house_tiles.tres     the tileset (house_tiles.png, 16 x 16, walls have collision)
##   scenes/props/<name>.tscn          one scene per piece of furniture
##   scenes/rooms/_room_template.tscn  an empty room to copy
##   scenes/rooms/bedroom.tscn         Claire's bedroom, built from the above
##
## After this, everything is edited by hand in the Godot editor. Don't re-run with --force
## once you've painted rooms yourself, or your changes are replaced.

const T := 16
const TILESET := "res://assets/tiles/house_tiles.tres"
# tiles in house_tiles.png (column, row); see tools/placeholder_art/tiles.py
const FLOOR_A := Vector2i(0, 0)
const FLOOR_B := Vector2i(1, 0)
const WALL_UP := Vector2i(2, 0)
const WALL_LOW := Vector2i(3, 0)
const EDGE := Vector2i(4, 0)
const DOORWAY := Vector2i(5, 0)
const SOLID := [WALL_UP, WALL_LOW, EDGE]

# name: [how deep its footprint is (pixels up from its feet), or 0 for no collision]
const PROPS := {
	"bed": 56, "bed_d4": 56, "wardrobe": 12, "cabinet": 10, "cabinet_d4": 10, "table": 12,
	"chair": 6, "piano": 12, "sofa": 12, "tv": 10, "stove": 12, "fridge": 12, "sink": 12,
	"bookshelf": 10, "plant": 5,
}

var force := false


func _ready() -> void:
	force = "--force" in OS.get_cmdline_user_args()
	var ts := _tileset()
	for name in PROPS:
		_prop(name, PROPS[name])
	_save(_template(ts), "res://scenes/rooms/_room_template.tscn")
	_save(_bedroom(ts), "res://scenes/rooms/bedroom.tscn")
	get_tree().quit()


func _skip(path: String) -> bool:
	if not force and FileAccess.file_exists(path):
		print("  kept ", path, " (already there; --force to replace)")
		return true
	return false


func _save(root: Node, path: String) -> void:
	if _skip(path):
		root.free()
		return
	var scene := PackedScene.new()
	scene.pack(root)
	ResourceSaver.save(scene, path)
	print("  wrote ", path)
	root.free()


func _own(node: Node, owner: Node) -> void:
	if node != owner:
		node.owner = owner
		if node.scene_file_path != "":
			return  # an instanced scene: its insides belong to it
	for c in node.get_children():
		_own(c, owner)


# ------------------------------------------------------------------ the tileset
func _tileset() -> TileSet:
	if ResourceLoader.exists(TILESET) and not force:
		print("  kept ", TILESET)
		return load(TILESET)
	var ts := TileSet.new()
	ts.tile_size = Vector2i(T, T)
	ts.add_physics_layer()
	ts.set_physics_layer_collision_layer(0, 1)
	var src := TileSetAtlasSource.new()
	src.texture = load("res://assets/tiles/house_tiles.png")
	src.texture_region_size = Vector2i(T, T)
	ts.add_source(src, 0)
	var cols := src.texture.get_width() / T
	var rows := src.texture.get_height() / T
	var h := T / 2.0
	for y in rows:
		for x in cols:
			var at := Vector2i(x, y)
			src.create_tile(at)
			if at in SOLID:
				var td := src.get_tile_data(at, 0)
				td.add_collision_polygon(0)
				td.set_collision_polygon_points(0, 0, PackedVector2Array([Vector2(-h, -h), Vector2(h, -h), Vector2(h, h), Vector2(-h, h)]))
	ResourceSaver.save(ts, TILESET)
	print("  wrote ", TILESET)
	return load(TILESET)


# ------------------------------------------------------------------ furniture
func _prop(name: String, foot: int) -> void:
	var path := "res://scenes/props/%s.tscn" % name
	if _skip(path):
		return
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://scenes/props"))
	var tex: Texture2D = load("res://assets/props/%s.png" % name)
	var root := StaticBody2D.new()
	root.name = name.to_pascal_case()
	var spr := Sprite2D.new()
	spr.name = "Sprite"
	spr.texture = tex
	spr.offset = Vector2(0, -tex.get_height() / 2.0)   # the picture stands on the node's position
	root.add_child(spr)
	if foot > 0:
		var shape := CollisionShape2D.new()
		shape.name = "Footprint"
		var r := RectangleShape2D.new()
		r.size = Vector2(tex.get_width() - 2, foot)
		shape.shape = r
		shape.position = Vector2(0, -foot / 2.0)
		root.add_child(shape)
	_own(root, root)
	var scene := PackedScene.new()
	scene.pack(root)
	ResourceSaver.save(scene, path)
	print("  wrote ", path)
	root.free()


# ------------------------------------------------------------------ rooms
## A room `cols` x `rows` tiles: the top row is the room's thick edge, then two rows of back
## wall, then floor; the sides and bottom are edge. `door` is the columns of the gap at the bottom.
func _shell(ts: TileSet, root_name: String, script_path: String, cols: int, rows: int, door: Array) -> Node2D:
	var room := Node2D.new()
	room.name = root_name
	room.y_sort_enabled = true
	room.set_script(load(script_path))
	room.set("room_size", Vector2i(cols * T, rows * T))
	room.set("room_yaw_degrees", 0.0)
	room.set("depth_scale", 1.0)
	var fl := TileMapLayer.new()
	fl.name = "Floor"
	fl.tile_set = ts
	fl.z_index = -2
	room.add_child(fl)
	var walls := TileMapLayer.new()
	walls.name = "Walls"
	walls.tile_set = ts
	walls.z_index = -2
	room.add_child(walls)
	for y in rows:
		for x in cols:
			var c := Vector2i(x, y)
			var edge := x == 0 or x == cols - 1 or y == 0 or y == rows - 1
			if y == rows - 1 and x in door:
				fl.set_cell(c, 0, DOORWAY)
			elif edge:
				walls.set_cell(c, 0, EDGE)
			elif y == 1:
				walls.set_cell(c, 0, WALL_UP)
			elif y == 2:
				walls.set_cell(c, 0, WALL_LOW)
			else:
				fl.set_cell(c, 0, FLOOR_A if (x + y) % 3 else FLOOR_B)
	var on_wall := Node2D.new()      # pictures, windows: always behind everyone
	on_wall.name = "OnWall"
	on_wall.z_index = -1
	room.add_child(on_wall)
	var on_floor := Node2D.new()     # rugs: under everyone
	on_floor.name = "OnFloor"
	on_floor.z_index = -1
	room.add_child(on_floor)
	var things := Node2D.new()       # furniture and people: whoever is lower on screen is in front
	things.name = "Things"
	things.y_sort_enabled = true
	room.add_child(things)
	var spots := Node2D.new()
	spots.name = "Spots"
	room.add_child(spots)
	return room


func _rect(x0: float, y0: float, x1: float, y1: float) -> PackedVector2Array:
	return PackedVector2Array([Vector2(x0, y0), Vector2(x1, y0), Vector2(x1, y1), Vector2(x0, y1)])


func _area(room: Node2D, node_name: String, script_path: String, props: Dictionary, poly: PackedVector2Array, parent: Node = null) -> Area2D:
	var a := Area2D.new()
	a.name = node_name
	a.set_script(load(script_path))
	for k in props:
		a.set(k, props[k])
	var s := CollisionPolygon2D.new()
	s.name = "Shape"
	s.polygon = poly
	a.add_child(s)
	(parent if parent != null else room.get_node("Spots")).add_child(a)
	return a


func _interact(room: Node2D, id: String, poly: PackedVector2Array) -> void:
	_area(room, "Interact_" + id, "res://scripts/interactable.gd", {"id": id}, poly)


func _marker(room: Node2D, node_name: String, at: Vector2, facing := "") -> void:
	var m := Marker2D.new()
	m.name = node_name
	m.position = at
	if facing != "":
		m.set_meta("facing", facing)
	room.get_node("Spots").add_child(m)


func _place(room: Node2D, prop: String, at: Vector2, days: Array = [], node_name := "") -> Node2D:
	var inst: Node2D = (load("res://scenes/props/%s.tscn" % prop) as PackedScene).instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
	var things := room.get_node("Things")
	if days.is_empty():
		inst.name = node_name if node_name != "" else prop
		inst.position = at
		things.add_child(inst)
		return inst
	# only on some days: a holder that hides it (and turns off its collision) on the others
	var holder := Node2D.new()
	holder.name = node_name if node_name != "" else prop
	holder.y_sort_enabled = true
	holder.set_script(load("res://scripts/day_only.gd"))
	var typed: Array[int] = []
	typed.assign(days)
	holder.set("days", typed)
	holder.position = at
	things.add_child(holder)
	inst.name = prop
	holder.add_child(inst)
	return holder


func _picture(parent: Node, node_name: String, file: String, at: Vector2, visible := true) -> Sprite2D:
	var s := Sprite2D.new()
	s.name = node_name
	s.texture = load("res://assets/props/%s.png" % file)
	s.position = at
	s.visible = visible
	parent.add_child(s)
	return s


func _light(parent: Node, node_name: String, at: Vector2, radius: int, colour: Color, energy: float) -> void:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	var tex := GradientTexture2D.new()
	tex.gradient = g
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	tex.width = radius * 2
	tex.height = radius * 2
	var l := PointLight2D.new()
	l.name = node_name
	l.texture = tex
	l.position = at
	l.color = colour
	l.energy = energy
	parent.add_child(l)


func _template(ts: TileSet) -> Node2D:
	var room := _shell(ts, "my_room", "res://scripts/room.gd", 15, 10, [2, 3])
	room.set("room_id", "my_room")
	room.set("default_surface", "wood")
	_area(room, "Exit_door", "res://scripts/exit_area.gd", {"id": "door"}, _rect(32, 148, 64, 160))
	_marker(room, "Spawn_door", Vector2(48, 136), "up")
	_own(room, room)
	return room


func _bedroom(ts: TileSet) -> Node2D:
	var room := _shell(ts, "bedroom", "res://scripts/rooms/bedroom.gd", 15, 10, [2, 3])
	room.set("room_id", "bedroom")
	room.set("default_surface", "wood")
	room.set("ambience", "bedroom")
	var wall := room.get_node("OnWall")
	_picture(wall, "monet", "monet", Vector2(100, 30))
	_picture(wall, "window", "window", Vector2(140, 30))
	# Claire's painting, hung on day 3 (one of three, chosen at school); bedroom.gd shows it
	for subject in ["garden", "mom", "house"]:
		var p := _picture(room, "kid_painting_" + subject, "kid_painting_" + subject, Vector2(176, 32), false)
		p.z_index = -1
	# the rug (gone on day 4: you could trip on it), and the carpet sound on it
	var rug := Node2D.new()
	rug.name = "rug"
	rug.set_script(load("res://scripts/day_only.gd"))
	var d123: Array[int] = [1, 2, 3]
	rug.set("days", d123)
	room.get_node("OnFloor").add_child(rug)
	_picture(rug, "Picture", "rug", Vector2(110, 100))
	_area(room, "Surface_carpet", "res://scripts/surface_area.gd", {"surface": "carpet"}, _rect(78, 83, 142, 117), rug)

	_place(room, "wardrobe", Vector2(36, 60), [], "closet")
	_place(room, "cabinet", Vector2(66, 58), [1, 2, 3])
	_place(room, "cabinet_d4", Vector2(66, 58), [4])
	_place(room, "bed", Vector2(206, 110), [1, 2, 3])
	_place(room, "bed_d4", Vector2(206, 110), [4])
	_place(room, "plant", Vector2(212, 140))

	# lights: the window by day, the cabinet lamp in the evening (Scenes turns them on and off)
	_light(room, "Sunlight", Vector2(140, 70), 56, Color(1.0, 0.92, 0.78), 0.35)
	var lamps := Node2D.new()
	lamps.name = "Lamplight"
	room.add_child(lamps)
	_light(lamps, "Lamp0", Vector2(62, 40), 72, Color(1.0, 0.83, 0.6), 0.9)

	_interact(room, "closet", _rect(24, 60, 50, 72))
	_interact(room, "cabinet", _rect(56, 58, 78, 70))
	_interact(room, "bed", _rect(176, 62, 188, 108))
	_interact(room, "monet", _rect(88, 48, 112, 58))
	_interact(room, "window", _rect(128, 48, 152, 58))
	_interact(room, "wall_spot", _rect(166, 48, 186, 58))
	_area(room, "Exit_door", "res://scripts/exit_area.gd", {"id": "door"}, _rect(32, 148, 64, 160))
	_marker(room, "Spawn_bed", Vector2(182, 92), "down")
	_marker(room, "Spawn_door", Vector2(48, 136), "up")
	_marker(room, "Mark_sleep", Vector2(206, 70))
	_own(room, room)
	return room
