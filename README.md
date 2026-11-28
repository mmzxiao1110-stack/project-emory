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

The game world is drawn at **320 × 180** and scaled up by a whole number (2×, 3×, 4×…) so every
pixel stays a sharp square. If the window doesn't divide evenly, the rest is black bars.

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
