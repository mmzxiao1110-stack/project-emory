# Chapter 1: what changes between days (SPOILERS)

Play through first and try to spot these yourself.

## Day 2: small inconsistencies

Nothing is "wrong", it's just not quite how it was. Most players won't notice.

**At home**
- The clock in the hall hangs a little further to the right.
- Mom's plant has moved from the piano room to the corner of the living room.
- Looking at things: the study door ("I can't remember what's in there"), the end of the hall
  ("Why would a hallway just stop?").
- One of the kitchen chairs is turned sideways.
- Looking at things: the family photo "was summer", Daddy "is smiling" in the bedroom photo,
  the Monet's flowers "move if I squint", there are two birds on the fence instead of one.

**The walk to school** (30 seconds instead of 20)
- The mailbox is a little further along.
- The bench near the start isn't there (there's one much later on instead).
- The first drain is in a different spot.
- The stop sign is further along.
- There's one more bird on the fence near the start.
- There are three ducks on the pond instead of two.
- One of the big trees in the park is a pine now.

**At school**
- Two classmates have swapped seats.

## Day 3: things a careful player will notice

**At home**
- The hall clock has no hands.
- There's a door in the living room wall that wasn't there. It's locked.
- The study door: "There's a door here. I don't know where it goes." The hallway: "Did it
  always just stop?" The hall mirror is "too high to see myself properly". The photo in the
  front hall is "Mom and a man".
- The bedroom photo is now "Mom and a man". The Monet "used to have more flowers".
  The family photo: "I don't remember the lake." The book spines can't be read.

**The walk to school** (three different stretches of street, one after another, about 40 seconds)
- First stretch: the clouds drift the wrong way, three drains in a row, the stop sign has no
  letters, the puddle doesn't reflect the sky, birds stuck in mid-air.
- Second stretch, along the pond: the same tree four times in a row, evenly spaced; the pond is
  perfectly still and the ducks don't move; birds frozen on the fence and in the air; someone is
  standing in the park behind the fence and turns to watch you pass (Emory).
- Third stretch: an ELM ST sign again, though you passed Elm Street already; more frozen birds.

**At school**
- Emory sits at the desk right next to yours, and says "That isn't your name."
- The writing on the chalkboard doesn't make sense.
- The classroom clock has no hands.
- One desk is empty.

## Where these live

- Furniture and wall changes: `days` on the props/overlays in `tools/placeholder_art/rooms.py`.
- The house itself never changes, but it doesn't make sense either: the stairs come down into the
  kitchen, the front door is only reachable through the living room and piano room, the hall
  has a locked door to Daddy's study that doesn't lead anywhere, and the hall just stops.
- The street: `data/street_layouts.json` (one layout per day; day 3 has three, `3a`, `3b`, `3c`,
  with `frozen_birds`, `flying_birds`, `still_water` and a negative `clouds_speed`), made by
  `layouts()` in `tools/placeholder_art/street.py`.
- Dialogue changes: sections ending in `.d2` / `.d3` in `dialogue/*.txt`.
- The classroom: `scripts/rooms/classroom.gd` (`setup`).
