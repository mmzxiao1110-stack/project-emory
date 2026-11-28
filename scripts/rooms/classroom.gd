extends Room
## The classroom: the worksheet (day 1, where the player writes a name), show-and-tell
## (day 2) and painting (day 3). Emory sits at one of the desks. Nobody else notices him.

const KIDS := ["tommy", "susan", "robert", "linda", "james", "carol"]
const TEACHER := "res://assets/sprites/teacher/spr_teacher.json"
const EMORY := "res://assets/sprites/emory/spr_emory.json"
const ANNA := "res://assets/sprites/anna/spr_anna.json"
const CLAIRE_SEAT := "seat_1_1"

var teacher: NPC
var emory: NPC
var _drone: AudioStreamPlayer2D


func _ready() -> void:
	ambience = "class"


func setup() -> void:
	var day := GameState.day
	teacher = add_npc("teacher", TEACHER, "teacher", "down")
	var emory_seat := "seat_2_3" if day < 3 else "seat_1_2"   # day 3: right next to her
	# who sits where; day 2: two children have quietly swapped seats
	var order: Array = []
	for i in 10:
		order.append(KIDS[i % KIDS.size()])
	if day == 2:
		var tmp: String = order[2]
		order[2] = order[3]
		order[3] = tmp
	var k := 0
	for row in 3:
		for col in 4:
			var seat := "seat_%d_%d" % [row, col]
			if seat == CLAIRE_SEAT or seat == emory_seat:
				continue
			if seat == "seat_0_0":
				add_npc("anna", ANNA, seat, "up", "anna").sit("up")
				continue
			var kid: String = order[k]
			k += 1
			if day == 3 and seat == "seat_2_0":
				continue  # day 3: this seat is simply empty
			add_npc("kid_%d_%d" % [row, col], "res://assets/sprites/kids/spr_kid_%s.json" % kid, seat, "up", "kid").sit("up")
	emory = add_npc("emory", EMORY, emory_seat, "up", "emory")
	emory.sit("up")
	emory.watch_claire = true
	_drone = AudioStreamPlayer2D.new()
	_drone.stream = load("res://assets/audio/sfx/sfx_emory_drone.wav")
	if _drone.stream != null:
		Audio._make_loop(_drone.stream)
		_drone.bus = &"SFX"
		_drone.volume_db = -8.0
		_drone.max_distance = 110.0
		_drone.attenuation = 2.0
		emory.add_child(_drone)
		_drone.play()


func on_enter(_spawn: String) -> void:
	var key := GameState.day_flag("class_intro")
	if not GameState.get_flag(key):
		GameState.set_flag(key)
		Audio.play("school_bell", -10.0, 0.0)
		await say("teacher_intro")


func interact(id: String) -> void:
	match id:
		"claire_desk":
			if not GameState.get_flag(GameState.day_flag("lesson")):
				await say("desk_lesson")
			else:
				await say("claire_desk")
		"emory":
			Audio.play("emory_sting", -10.0, 0.0)
			await say("emory")
		_:
			await super.interact(id)


func on_exit(id: String) -> void:
	if id != "door":
		return
	if not GameState.get_flag(GameState.day_flag("lesson")):
		await say("door_before_class")
		await claire.walk_to(claire.position + Vector2(0, -8), 30.0)
		return
	await _go_home()


func _go_home() -> void:
	GameState.phase = "afternoon"
	if GameState.day == 2:
		Scenes.change_room("street", "school")
	else:
		Scenes.change_room("downstairs", "front_door")


func do_action(action: String) -> void:
	match action:
		"sit":
			lock(true)
			await claire.walk_to(marker(CLAIRE_SEAT), 40.0)
			Audio.play("chair_scrape", -8.0)
			await claire.sit("up")
			await wait(0.5)
			lock(false)
		"worksheet":
			lock(true)
			var sheet := Scenes.camera.get_parent().get_node("Worksheet")
			var typed: String = await sheet.ask_name()
			GameState.player_name = typed
			GameState.set_flag("named")
			lock(false)
		"stand_front":
			lock(true)
			await claire.walk_to(marker("front"), 40.0)
			claire.face("down")
			lock(false)
		"back_to_seat":
			lock(true)
			await claire.walk_to(marker(CLAIRE_SEAT), 40.0)
			await claire.sit("up")
			lock(false)
		"paint":
			lock(true)
			for i in 6:
				Audio.play("brush", -8.0, 0.2)
				await wait(0.35)
			lock(false)
		"bell":
			Audio.play("school_bell", -6.0, 0.0)
			GameState.set_flag(GameState.day_flag("lesson"))
			await wait(1.2)
		"go_home":
			await _go_home()
