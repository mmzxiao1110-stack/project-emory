# Chapter 2: day 4 (SPOILERS)

## What happens
1. **The tidy room.** Claire wakes in her room. Someone has tidied it the way you would for an
   old person, not a child:
   - The rug is gone; there's a faded patch where it was.
   - The patchwork quilt is replaced by a plain, tight cover, and the bed has a safety rail.
   - The drawers have labels. The top one says **EMORY**.
   - There's a pill box with the days of the week on the cabinet.
   - Her painting from school is gone. The Monet is still there.
2. **Mom looks odd.** Her hair is greying and pinned up instead of the brown bouffant, and she
   wears a cardigan instead of the teal dress and apron. The player isn't told why: she's
   really Anna. She says she tidied Claire's room yesterday. The toast isn't cut into soldiers.
   - Sprite: `assets/sprites/marie/spr_marie_odd`, made by `make("marie_odd", ...)` in
     `tools/placeholder_art/characters.py`.
3. **The house rearranges itself during breakfast.** While the screen is dark for the meal, the
   scene is swapped for `downstairs_moved`. Everything Claire could see from the table is the
   same, so nothing seems to happen:
   - Stays the same: the kitchen, the dining room, the mudroom, the hall, the bathroom and the
     start of the hallway.
   - The door that went to the living room now opens into Daddy's study.
   - The study is now a small room full of taped-up boxes (someone is packing).
   - The hallway that used to stop now goes on into the living room.
   - The living room is where the front hall was. The front door is in it, next to Mom's
     armchair.
   - The piano never moves.
4. **Locked in.** The front door is locked. Mom calls from the kitchen: "There's no school
   today." The back door is locked too.
5. **Waiting for night.** Claire goes upstairs and lies on her bed in her clothes. Night falls,
   and Mom says goodnight at the door.
6. **The key.** Downstairs it's dark and Mom is asleep (snoring) in the armchair by the front
   door. Claire searches the house: coat pockets, drawers, the plant pot. The key is in the
   **piano bench**, because the piano is always in the same place. With the key she unlocks the
   front door and leaves. "Thank you for playing."

## Where it lives
- **Rooms:** `tools/placeholder_art/rooms.py`.
  - The bedroom's day-4 pieces use `days=[4]`.
  - `downstairs()` and `downstairs_moved()` share `_downstairs_shared()` and
    `_downstairs_bathroom()`, which is what keeps the view from the table identical.
- **Story:** `scripts/rooms/bedroom.gd` (`_wait_for_night`) and `scripts/rooms/downstairs.gd`
  (`_setup_day4`, `after_breakfast_moved`, `_front_door_day4`, `_leave_house`).
  `downstairs_moved.gd` just reuses it.
- **Dialogue:** the `.d4` sections and the new sections at the bottom of `dialogue/bedroom.txt`
  and `dialogue/downstairs.txt`.
- **Sounds:** `sfx_door_locked`, `sfx_keys`, `sfx_unlock`, `sfx_snore` (`locked_in()` in
  `tools/placeholder_audio/make_sfx.py`).
- **Flags:**
  - `d4_moved`: the house has rearranged.
  - `d4_locked_in`: Mom has said no school.
  - `d4_key`: Claire has the key.
  - `d4_left_house`: Claire is out of the house.
  - `saw_emory_label`: Claire read the label on the drawer.
