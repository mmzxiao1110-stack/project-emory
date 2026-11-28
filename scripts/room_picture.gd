extends Sprite2D
## The picture of an angled room: floor, walls and furniture, all in one (made by
## tools/placeholder_art/iso.py), chosen for today if the room looks different on some days.
## It also hands the room's depth map to the occlusion shader, and fills in the two light
## pictures next to it: Sunlight (through the windows, daytime) and Lamplight (evening).
##
## Files in `folder`: background_d1.png, depth_d1.png, sunlight_d1.png, lamplight_d1.png
## (and _d2, _d3 when `variants` is 3). Redraw them in place to change the room's look.

@export var folder := ""
@export var variants := 1


func _ready() -> void:
	var d := clampi(GameState.day, 1, variants)
	texture = load("%s/background_d%d.png" % [folder, d])
	for pair in [["Sunlight", "sunlight"], ["Lamplight", "lamplight"]]:
		var node := get_parent().get_node_or_null(pair[0]) as Sprite2D
		if node != null:
			node.texture = load("%s/%s_d%d.png" % [folder, pair[1], d])
	var floor_y := float(get_parent().get("floor_y")) if get_parent().get("floor_y") != null else 0.0
	Occlusion.set_room(load("%s/depth_d%d.png" % [folder, d]), floor_y)
