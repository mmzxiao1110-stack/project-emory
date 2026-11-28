extends Sprite2D
## The picture of an angled room: floor, walls and furniture, all in one (made by
## tools/placeholder_art/iso.py), chosen for today if the room looks different on some days.
## The picture has no lighting in it. The room's Godot 2D lights do the lighting, live:
## Sunlight (daytime, through the windows) and Lamplight/Lamp0, Lamp1... (evening), with
## Pixel Art Lighter's brightness and height (tools/pixel_lighter/settings.json).
##
## Files in `folder` (and _d2, _d3 when `variants` is 3):
##   background_d1.png      the art. Redraw it freely (same size).
##   background_d1_4c.png   the same room in four colours (Arts of Win style), for that look.
##   background_d1_n.png    its normal map (which way each pixel faces), for the lights.
##   depth_d1.png           how near the camera each pixel is (hides people behind things).
##   light_sun_d1.png       where the window light falls (light only, no art).
##   light_lamp0_d1.png...  how far each lamp's light reaches (light only, no art).

@export var folder := ""
@export var variants := 1


func _ready() -> void:
	_show()
	Scenes.palette_changed.connect(_show)


func _show() -> void:
	var d := clampi(GameState.day, 1, variants)
	# the four-colour version of the room when that look is on (background_d1_4c.png)
	var four := "%s/background_d%d_4c.png" % [folder, d]
	var art: Texture2D = load(four if Scenes.four_colours and ResourceLoader.exists(four) else "%s/background_d%d.png" % [folder, d])
	var normal_path := "%s/background_d%d_n.png" % [folder, d]
	if ResourceLoader.exists(normal_path):
		var ct := CanvasTexture.new()
		ct.diffuse_texture = art
		ct.normal_texture = load(normal_path)
		texture = ct
	else:
		texture = art
	var sun := get_parent().get_node_or_null("Sunlight") as PointLight2D
	if sun != null:
		sun.texture = load("%s/light_sun_d%d.png" % [folder, d])
	var lamps := get_parent().get_node_or_null("Lamplight")
	if lamps != null:
		for lamp in lamps.get_children():
			var path := "%s/light_%s_d%d.png" % [folder, String(lamp.name).to_lower(), d]
			if ResourceLoader.exists(path):
				(lamp as PointLight2D).texture = load(path)
	Occlusion.set_room(load("%s/depth_d%d.png" % [folder, d]), float(get_parent().get("floor_y")))
