# project-emory

A 2D pixel-art psychological horror game made in **Godot 4.7**.

## Opening the project

1. Clone this repo into a folder **outside OneDrive** (for example `C:\Users\<you>\Games\project-emory`).
   OneDrive syncing and Git in the same folder can corrupt the repository.
2. Open Godot, click **Import**, and select the `project.godot` file in the cloned folder.
3. Press **F5** (or the ▶ button) to run.

## Controls

| Action | Keys |
| --- | --- |
| Walk | Arrow keys or WASD |
| Fullscreen | F11 |

## How the screen works

The game world is drawn at **240 × 135** and scaled up by a whole number so every pixel stays a
sharp square: 6× in the default 1440 × 810 window, 8× in fullscreen on a 1920 × 1080 monitor.
If the window doesn't divide evenly, the rest is black bars.

Rooms can be bigger than the screen. The camera follows Claire and stops at the room's edges.

Anything placed in the **Overlay** layer of `scenes/main.tscn` is drawn at the screen's full
resolution, on top of the pixel game. That's reserved for the 3D jumpscares and large illustrations.

## Folders

```
assets/sprites/<character>/   Aseprite files and their sprite sheet exports
scenes/main.tscn              The game's root: pixel screen + full-resolution overlay
scenes/characters/            Characters (claire.tscn is the player)
scenes/rooms/                 Rooms (test_room_angled.tscn is the placeholder bedroom)
assets/rooms/<room>/          Room art: background, furniture sprites, light layers
assets/audio/                 music/, ambience/ and sfx/ sounds
tools/placeholder_art/        Scripts that generated the placeholder art (not needed to play)
tools/placeholder_audio/      Script that synthesised the placeholder sounds (not needed to play)
scripts/                      GDScript code
```

## Updating a character's sprites

Edit the `.aseprite` file, then in Aseprite use **File → Export Sprite Sheet**:

- **Output File:** `spr_<name>.png` (with the `.png`)
- **JSON Data:** checked, `spr_<name>.json` (with the `.json`)
- **Format:** Array, **Meta:** Tags checked

Save both next to the `.aseprite` file. The game reads the tags and frame timings from the JSON,
so new frames and timing changes show up the next time you run it.

Tag names must follow `action_direction` in lowercase, for example:
`idle_down`, `idle_up`, `idle_left`, `idle_right`, `walk_down`, `walk_up`, `walk_left`, `walk_right`.

## How a room is put together

`scenes/rooms/test_room_angled.tscn` shows the pattern for every room:

- **Background:** one picture with the walls, floor, window and anything flat, including shadows
  that never move (under furniture, in corners).
- **Furniture:** separate sprites, so Claire can walk behind them. Each one's position is the
  front corner of the floor it stands on, and its **Footprint** collision shape covers that floor.
- **Light:** an extra picture drawn on top of everything with **Add** blending, like the sunlight
  patch. Anything that walks into it, including Claire, gets lit.
- **Walls:** collision shapes under the **Walls** node, slanted to match the room's angle, with a
  gap at the doorway.

## The room angle

The bedroom is turned about 20°, so the walls run diagonally and walking follows the room's
floor: up heads toward the back wall at an angle. The angle comes from two settings on Claire,
under **Room angle**: `room_yaw_degrees` (20) and `depth_scale` (0.643). At 0 and 1 she walks
straight, for rooms drawn straight on.

The earlier straight-on version of the room is kept in `scenes/main_straight.tscn`. Open it and
press **F6** (Run Current Scene) to compare.

## Sound

Each room has a sound setup scene; the bedroom's is `scenes/rooms/bedroom_audio.tscn`:

- **Music:** `assets/audio/music/mus_bedroom.ogg`, looping.
- **Loops:** sounds that play all the time, like the leaves outside.
- **Occasional sounds:** birds, a car passing, a dog. Each picks a random file and waits a
  random time between plays. Select the node and adjust the volumes and wait times in the Inspector.
- **Footsteps:** set on Claire under **Footsteps**. A sound plays on the walk frames listed in
  `footstep_frames`.

Everything goes through three volume channels (buses): **Music**, **Ambience** and **SFX**, set in
`default_bus_layout.tres`, ready for a volume menu later.

The ambience and footstep sounds are synthesised placeholders made by
`tools/placeholder_audio/make_ambience.py`. To use real recordings, replace a file with one of
the same name, or drag new files into the lists in the Inspector. Music works best as `.ogg`
(export it from FL Studio, or convert an MP3 to OGG); sound effects as `.wav`.

## Drawing for the angled view

The game is seen from a three-quarter angle (roughly 60°, like OMORI or EarthBound), not straight down:

- **Walls:** the back wall is drawn tall and face-on (40 px in the test bedroom). The tops of the other walls are dark strips framing the room.
- **Floors:** squashed vertically. Boards, tiles and rug patterns look shorter than they are wide.
- **Furniture:** show the **front face** plus a **thin strip of the top**. A dresser is mostly front; a bed is mostly top.
- **Origin at the front-bottom edge:** place each piece where its front edge meets the floor. Its collision
  covers only the floor it stands on, so Claire can walk behind it and be hidden by it.
- **Characters:** origin at the feet, which is how the game decides who is drawn in front.
