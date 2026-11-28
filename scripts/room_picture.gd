extends Sprite2D
## The picture of an angled room: floor, walls and furniture, all in one (made by
## tools/placeholder_art/iso.py), chosen for today if the room looks different on some days.
## It also hands the room's depth map to the occlusion shader, and gives the room's two
## Godot 2D lights their shapes: Sunlight (through the windows, daytime) and Lamplight (evening).
##
## Files in `folder` (and _d2, _d3 when `variants` is 3):
##   background_d1.png    the art. No lighting is in it: redraw it freely (same size).
##   depth_d1.png         how near the camera each pixel is (hides people behind things).
##   light_sun_d1.png     where the window light falls (light only, no art).
##   light_lamps_d1.png   where the lamplight falls in the evening (light only, no art).

@export var folder := ""
@export var variants := 1


func _ready() -> void:
	var d := clampi(GameState.day, 1, variants)
	texture = load("%s/background_d%d.png" % [folder, d])
	for pair in [["Sunlight", "light_sun"], ["Lamplight", "light_lamps"]]:
		var light := get_parent().get_node_or_null(pair[0]) as PointLight2D
		if light != null:
			light.texture = load("%s/%s_d%d.png" % [folder, pair[1], d])
	var floor_y := float(get_parent().get("floor_y")) if get_parent().get("floor_y") != null else 0.0
	Occlusion.set_room(load("%s/depth_d%d.png" % [folder, d]), floor_y)
