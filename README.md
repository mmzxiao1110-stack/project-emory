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
scenes/rooms/                 Rooms (test_room.tscn is a placeholder bedroom)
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

## Drawing for the angled view

The game is seen from a three-quarter angle (roughly 60°, like OMORI or EarthBound), not straight down:

- **Walls:** the back wall is drawn tall and face-on (about 72 px in the test room). Side walls are thin strips.
- **Floors:** squashed vertically. Floor boards and tiles look shorter than they are wide.
- **Furniture:** show the **front face** plus a **thin strip of the top**. A dresser is mostly front; a bed is mostly top.
- **Origin at the front-bottom edge:** place each piece where its front edge meets the floor. Its collision
  covers only the floor it stands on, so Claire can walk behind it and be hidden by it.
- **Characters:** origin at the feet, which is how the game decides who is drawn in front.
