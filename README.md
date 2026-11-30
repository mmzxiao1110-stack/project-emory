# project-emory

A 2D pixel-art psychological horror game made in **Godot 4.7**.

## Opening the project

1. Clone this repo into a folder **outside OneDrive** (for example `C:\Users\<you>\Games\project-emory`).
   OneDrive syncing and Git in the same folder can corrupt the repository.
2. Open Godot, click **Import**, and select the `project.godot` file in the cloned folder.
3. Press **F5** (or the ▶ button) to play from the start (Chapter 1, then Chapter 2).

## Controls

| Action | Keys |
| --- | --- |
| Walk | Arrow keys or WASD |
| Interact / next line / pick a choice | Z, Enter or Space |
| Move between choices | Up / Down |
| Fullscreen | F11 |

A small **!** appears over Claire's head when she can interact with something.

## Chapter 1

Three days, following the E1 outline: waking up, getting dressed, breakfast with Mom, the walk to
school, the worksheet (where the player writes a name), show-and-tell, painting, TV, tag with Anna,
dinner, Mom at the piano, and falling asleep. Everything in it is **placeholder art, sound and
writing**, made to be replaced piece by piece.

A spoiler list of what changes between the days is in `docs/chapter1_changes_SPOILERS.md`.

## Chapter 2

Day 4. Claire wakes up in her room, but it has been tidied. She goes down to breakfast, and Mom
looks a little odd. While Claire eats, the house rearranges itself out of sight. Mom won't let
her go to school and the doors are locked, so Claire waits for night. Mom falls asleep in the
armchair by the front door. Claire searches the house for the key and leaves.

How it's built, and a spoiler list, are in `docs/chapter2_SPOILERS.md`. Day 3 runs straight on
into day 4; the game shows no chapter cards.

**Ceiling lights:** rooms are lit from the ceiling, but the lamps themselves aren't drawn. From
this camera angle a hanging lamp looks like it's standing on the floor. `ceiling_light()` in
`tools/placeholder_art/iso.py` adds only the light.

## Folders

```
scenes/main.tscn              The game's root: pixel screen, text box, worksheet, fades
scenes/rooms/                 bedroom, downstairs, street, classroom, garden (+ _room_template)
scenes/props/                 Furniture for the tile rooms, one small scene each
assets/tiles/                 The tileset the tile rooms are painted with
assets/props/                 The furniture pictures
scenes/characters/claire.tscn The player
scripts/autoload/             Always-running systems: GameState, Audio, Dialogue, Scenes
scripts/rooms/                The story in each room (what happens, when)
scripts/ui/                   Text box, worksheet, captions, the "!" prompt
dialogue/                     Every line of text, one file per room (plain text)
data/street_layouts.json      What stands where on each day's walk to school
assets/sprites/<character>/   Character sprite sheets (PNG + JSON)
assets/rooms/<room>/          Room art: background, furniture, sunlight
assets/street/                Every piece of the street, one PNG each
assets/ui/                    Pictures shown on screen (Claire's paintings)
assets/audio/                 music/, ambience/, sfx/
tools/                        Scripts that made the placeholder art and sound (not needed to play)
tests/chapter1_autoplay.gd    Plays the whole chapter by itself, as a test
tests/walk_and_shoot.gd       Walks one way and saves screenshots (for checking the street)
```

## Swapping in your own art

**Characters.** Every character uses the same format as Claire: an Aseprite **Export Sprite Sheet**
(Output File `spr_<name>.png`, JSON Data `spr_<name>.json`, Format **Array**, Meta **Tags** checked),
with tags `idle_down/up/left/right` and `walk_down/up/left/right`. Export over the files in
`assets/sprites/<name>/` and the game picks them up next run. Special poses use their own tags:
`spr_claire_sleeping` (`sleep`) and `spr_marie_piano` (`play`).

| Character | Files |
| --- | --- |
| Claire in pyjamas / school dress | `claire/spr_claire_child`, `claire/spr_claire_dress` |
| Mom (Marie) | `marie/spr_marie` |
| Anna | `anna/spr_anna` |
| Teacher, neighbour | `teacher/spr_teacher`, `neighbor/spr_neighbor` |
| Classmates | `kids/spr_kid_<name>` |
| Emory | `emory/spr_emory` |

Children are 17 × 20 per frame, adults 17 × 28. The feet are at the bottom of the frame.
Besides `idle_` and `walk_`, characters have `crouch_up`, `sit_up`, `crouch_down` and `sit_down`
(sitting at a table or desk). Emory is a solid black figure with no idle movement.

**Rooms.** Each angled room is drawn as one picture (`background_d1.png`; `_d2`, `_d3` when
the room changes between days) with a depth map beside it, so walls and furniture hide people
exactly where they stand in front of them (`shaders/occlusion.gdshader`). The pictures have **no
lighting in them**, so you can redraw them freely (keep the size).

**Lighting** is done live by Godot's 2D lights, the way Moonfell's
[Pixel Art Lighter](https://www.moonfell-rpg.com/pixel-lighter) does it: your art + a normal map
+ point lights. Your sprites are never changed.

- **Normal maps** sit next to each sprite as `<name>_n.png` (rooms: `background_d1_n.png`,
  people: `spr_<name>_n.png`). For a new sprite, open Pixel Art Lighter, Albedo > Browse your
  sprite, Normal > Create > Apply, Normal > Export, and save it as `<name>_n.png`. Or run
  `node tools/pixel_lighter/make_normals.js path/to/sprite.png` to do it automatically. A sprite
  without a normal map is still lit, just flat.
- **Faces:** after making a character's normal map, run
  `python tools/pixel_lighter/flat_faces.py path/to/sprite.png`. The Lighter shapes a face like
  a ball, so a lamp from one side darkens half of it (it looks like a glitch). This makes skin
  face the camera so faces are lit evenly; hair and clothes keep their shape. Skin colours are
  listed in `tools/palette/skin.json`; add yours if you draw new characters.
- **Lamps** are `PointLight2D` nodes (`Lamplight/Lamp0`, `Lamp1`... in each room scene) with Pixel
  Art Lighter's Brightness and Height from `tools/pixel_lighter/settings.json`. The evening
  darkness there is the tool's Ambient. Each lamp's reach is a light map
  (`light_lamp0_d1.png`...: light only, no art) so it doesn't shine through walls.
- **Window light** is the `Sunlight` node, shaped by `light_sun_d1.png`, on in the daytime.

After changing `settings.json` or a room, run `python tools/placeholder_art/rooms.py`.

The ground floor (`downstairs()` in `rooms.py`) is a whole house plan: walls are listed with
`wall_x` / `wall_z` (with doorways), doors with `door_leaf`, lamps with `light`. Its docstring
has a map.

**Street.** The walk to school is seen from the side, close up: the camera is zoomed 2x
(`camera_zoom` on the room), so the screen shows 120 × 68 game pixels and every pixel is twice
as big. Claire walks along a cream flagstone path through a garden park. Behind her is a rose
hedge, then the park (pavilions, stone lanterns, fountains, cypresses), then a huge forest. In
front of her are a rose bed and lily ponds, and the cars go past nearest the camera as dark,
out-of-focus shapes. The colours come from the garden reference picture
(`tools/palette/walk.json`).

- **Art:** `assets/street/gw_*.png`, made by `tools/placeholder_art/garden_walk.py`. Replace any
  of them with the same file name.
- **Light (none of it is painted into the art):**
  - Dappled sun: Godot lights with the light texture `gw_dapple.png`, on the Pixel Art Lighter
    normal maps (`gw_*_n.png`).
  - Beams through the canopy: `gw_shafts.png`.
  - A glow on the brightest leaves and flowers: `gw_*_glow.png`.
  - The lanterns and lamp posts are lit and flicker.
  - On day 3 the light, the water and the birds hold still.
- **If you redraw a piece**, remake its normal map:
  `PRESET=object node tools/pixel_lighter/make_normals.js assets/street/gw_pavilion.png`
  (use `PRESET=terrain` for the long strips). Delete its `_glow.png` if you don't want a glow.
- **Where things stand:** the signs, benches, mailboxes and so on come from
  `data/street_layouts.json`. The park is scattered from a seed per day (`_scatter_park` in
  `scripts/rooms/street.gd`).

The school is drawn in 3D from 91 angles (`assets/street/school_3d.png`, a grid of frames,
described by `school_3d.json`); the game picks the frame for where the school is on screen, so
it turns as you walk up to it. It's rendered by `tools/placeholder_art/school3d.py`; to use
your own flat drawing instead, save it as `school_3d.png` and set `"frames": 1, "cols": 1,
"rows": 1` (and the size and `anchor`, the bottom middle of the front wall) in the JSON.
Claire's house at the start of the walk works the same way (`home_3d.png`, rendered by
`tools/placeholder_art/house3d.py`). Trees, bushes and plants everywhere come from
`tools/placeholder_art/pixel_trees.py`. The older street pieces that are still used (signs,
mailbox, picket fence, the house and the school) have `_out.png` copies in the walk's colours
for the Monet look. If you replace one, delete its `_out.png` or remake it with
`python tools/palette/recolour.py walk <file>`. On day 3 the walk is three separate stretches of street
(`3a`, `3b`, `3c` in the JSON).

## Swapping in your own sounds

Sounds are found **by file name**, so replacing a file is all it takes:

- **Music:** there is no background music. The only music is Mom's piano
  (`assets/audio/music/mus_marie_piano.ogg`), because it's part of the house. The old soundtrack
  `mus_bedroom.ogg` is still in the folder but isn't played. OGG loops best; export it from FL Studio.
- **Sound effects:** `assets/audio/sfx/sfx_<name>.wav`. Several versions of one sound are
  `sfx_<name>_01.wav`, `_02`... and one is picked at random each time. Footsteps are
  `sfx_step_carpet`, `_wood`, `_tile`, `_concrete`, `_grass` and `_stairs`.
- **Background sounds:** `assets/audio/ambience/`. Which ones play where is in
  `scripts/autoload/audio.gd` (`AMBIENCE`).

Volume channels (buses) are **Music**, **Ambience** and **SFX** (`default_bus_layout.tres`).

## Writing dialogue

All text is in `dialogue/<room>.txt`. The format:

```
== bed ==                    a section: interacting with "bed" plays it
== bed.d2 ==                 used instead on day 2
== bed.evening ==            used instead in the evening (morning, school, afternoon, evening, night)
It's my bed.                 a line with no speaker (Claire's thoughts)
MOM: Time for bed.           a line with a speaker
[if not d_dressed] ...       only if a condition is true
[set saw_photo]              remember something ([set d_name] for today only)
[choice]                     options, one per line:
> Yes -> another_section
> No
[sfx door_open]   [do sleep]   [show res://assets/ui/painting_mom.png]   [hide]   [wait 1]   [goto x]   [end]
```

`{name}` is the name the player wrote on the worksheet. `[do ...]` runs an action in the room's
script (cutscenes, changing scenes). The full list is at the top of `scripts/autoload/dialogue.gd`.

## Testing

- **Start anywhere:** run Godot with `-- --start=room:spawn:day:phase`, e.g.
  `--start=downstairs:stairs:2:morning` (in the editor: Project → Project Settings → Run →
  Main Run Args).
- **Play everything automatically:** `-- --autoplay` plays days 1 to 4 by itself and prints
  every line; add `--shots=<folder>` to save screenshots along the way. To play only Chapter 2:
  `-- --start=bedroom:bed:4:morning --autoplay`.
- **Walk and take pictures:** `-- --start=street:home:3:morning --walk=right --shots=<folder>`
  holds the arrow key and saves a screenshot every second (`--every=2` for every 2 seconds).

## How the screen works

The game is drawn at twice its pixel size (**480 × 270**) and scaled up by a whole number. That
way the camera can zoom by halves and every art pixel is still a whole number of screen pixels:

- **House rooms:** zoomed 1.5×, so each art pixel is 9 screen pixels in the default
  1440 × 810 window, or 12 in fullscreen at 1920 × 1080.
- **The walk:** zoomed 2×.
- **Changing it:** zoom is `camera_zoom` on each room (`scripts/room.gd`, default 1.5).
  Use halves (1, 1.5, 2...).
- **The dialogue box, worksheet and captions** are drawn at 2× so they look the same.
- **Characters** are always drawn on whole art pixels, even while walking.
Anything placed in the **Overlay** layer of `scenes/main.tscn` is drawn at full screen resolution
on top (reserved for the 3D jumpscares). Each time of day tints the world (`Scenes.PHASE_TINT`).

## The look (colours)

Each place uses only the colours of one picture. It's on by default.

- **The house (bedroom, downstairs, classroom):** the 36 colours of the cosy isometric room
  picture (`tools/palette/house.json`).
  - Warm cream walls with light tops, honey wood floors and a thick wooden floor edge.
  - The house sits on a dark grey background.
  - The materials are set at the top of `tools/placeholder_art/kit.py`.
- **The garden behind the house:** the 16 colours of *Woman with a Parasol*
  (`tools/palette/parasol.json`).
- **The walk to school:** the colours of the garden reference picture (`tools/palette/walk.json`).
- **Switch:** Project Settings > Emory > Look. `monet` (the name is left over from earlier) is
  the palette look; `full` is unlimited colour. Turn on Advanced Settings to see it. Press **F8**
  while playing to flip between them. The walk changes at the next
  scene change.
- **Your sprites never change.** The game loads a recoloured copy next to each picture:
  - characters `spr_claire_in.png`
  - rooms `background_d1_monet.png`
  - older street pieces `mailbox_out.png`

  If no copy exists, it uses your original.
- **Making the copies:** after editing a sprite, run
  `python tools/palette/recolour.py house --keep-skin assets/sprites/claire/spr_claire.png`
  (writes `spr_claire_in.png`; `--keep-skin` keeps faces and hands in your own skin colours). `rooms.py` and `street.py` make their own copies when they run.

## Making your own rooms

The **bedroom** is a tile room: a classic RPG view (straight on, looking down, like OMORI), painted
with tiles in the Godot editor. You can draw all of it yourself. (The other rooms are still the old
angled pictures until you replace them.)

**1. Draw the tiles (Aseprite).** Open `assets/tiles/house_tiles.png`. It's a grid of 16 × 16 tiles:

| column | tile | walk on it? |
|---|---|---|
| 0, 1 | floor boards (two kinds, mixed so it doesn't look repeated) | yes |
| 2 | wall, upper half | no |
| 3 | wall, lower half (with the skirting) | no |
| 4 | the room's thick edge (top, sides, bottom) | no |
| 5 | doorway | yes |
| 6 | kitchen/bathroom tiles | yes |
| 7 | carpet | yes |

Redraw them and save over the PNG (same size, same places). Every room painted with them updates.
To add tiles, make the picture wider or taller in steps of 16 px; the new squares show up in
Godot's tileset (open `assets/tiles/house_tiles.tres`, **TileSet** tab at the bottom). For a new
wall tile, give it a collision square: in the **TileSet** tab pick **Paint** → **Physics Layer 0**
and click the tile.

**2. Make a room.** In Godot's FileSystem panel, right-click `scenes/rooms/_room_template.tscn` →
**Duplicate**, and name it after the room (e.g. `kitchen.tscn`). Open it. Click the root node and,
in the Inspector, set **Room Id** (`kitchen`; its dialogue file is `dialogue/kitchen.txt`),
**Room Size** (the room's size in pixels: tiles × 16) and **Default Surface** (the footstep sound).

**3. Paint it.** Click the **Floor** node, open the **TileMap** tab at the bottom, pick a tile and
paint. Do walls on the **Walls** node (those tiles stop Claire). The usual layout, top to bottom:
one row of edge, two rows of wall (upper, then lower), floor, a bottom row of edge with a gap of
doorway tiles where the door is. Shift-drag draws a line, Ctrl-Shift-drag a rectangle, right-click
erases.

**4. Furniture.** Drag a scene from `scenes/props/` onto the **Things** node and move it. Its
position is where its feet touch the floor (the bottom middle). Anything in **Things**, Claire and
the other people included, is drawn in front of whatever is higher up the screen, so Claire can
walk in front of a table or behind it. To draw your own: redraw `assets/props/<name>.png` (any size).
For new furniture, duplicate a prop scene, give its **Sprite** your picture and set **Offset y** to
minus half the picture's height, then resize the **Footprint** box to the bit of floor it really
blocks (just its feet, so Claire can walk behind it). Pictures and windows go under **OnWall**, rugs
under **OnFloor** (both are always behind everyone).

**Furniture that's only there on some days:** add a **Node2D** under **Things**, attach
`scripts/day_only.gd`, list the days in **Days**, turn on **Y Sort Enabled**, and put the furniture
inside it at position (0, 0). The bedroom's cabinet and bed swap like this on day 4.

**5. Spots** (under **Spots**, the same as every other room):

- **Something to look at or use:** add an **Area2D** named `Interact_<id>`, attach
  `scripts/interactable.gd`, set **Id**, and give it a **CollisionPolygon2D** child named `Shape`
  covering the floor in front of the thing. Pressing interact there plays the `<id>` section of the
  room's dialogue file.
- **A door:** an **Area2D** named `Exit_<id>`, with `scripts/exit_area.gd` and a `Shape` over the doorway.
- **Where Claire appears:** a **Marker2D** named `Spawn_<name>`. Add metadata `facing` = `up`,
  `down`, `left` or `right` (Inspector → **Add Metadata**).
- **Other places** (where someone sits or sleeps): a **Marker2D** named `Mark_<name>`.

**6. Hook up the door.** A room's story script (`scripts/rooms/<room>.gd`, `extends Room`) says
where its doors go, in `on_exit`:

```gdscript
extends Room

func on_exit(id: String) -> void:
	if id == "door":
		Scenes.change_room("downstairs", "kitchen")   # the room, then the Spawn_ to appear at
```

Attach it to the room's root node. The other room needs a matching `Spawn_kitchen` and an exit
that comes back.

**Lights:** a **PointLight2D** named `Sunlight` is on by day, and the ones inside a **Node2D**
named `Lamplight` (`Lamp0`, `Lamp1`...) come on in the evening. The bedroom has one of each.

**Starting over:** `tools/placeholder_art/tiles.py` remakes the placeholder pictures, and
`godot --headless --path . tools/godot/make_tile_rooms.tscn` makes any missing tile files.
Adding `-- --force` remakes the bedroom, template, props and tileset and **replaces your edits**,
so don't use it once you've started painting.

## Drawing for the angled view

The rooms that aren't tile rooms yet (downstairs, classroom, garden) are seen from a three-quarter angle (about 60°, like OMORI or EarthBound), turned 20°:

- **Walls:** full height at the back and on the left of each room, a low edge at the front and
  right (so you can see in). Walls never move. Doorways have a frame, with the door standing
  open against the wall.
- **Floors:** squashed vertically. Boards, tiles and rug patterns look shorter than they are wide.
- **Furniture:** show the **front face** plus a **strip of the top**.
- **Origin at the front-bottom corner:** each piece blocks only the floor it stands on, so Claire
  can walk behind it and be hidden by it. Characters' origin is at their feet.

## Fonts and credits

Text uses **Tiny5** by Stefan Schmidt, under the SIL Open Font License (`assets/fonts/tiny5_OFL.txt`).
