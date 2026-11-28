# Chapter 1: what changes between days (SPOILERS)

Play through first and try to spot these yourself.

## Day 2: small inconsistencies

Nothing is "wrong", it's just not quite how it was. Most players won't notice.

**At home**
- The clock in the hall hangs a little further to the right.
- Mom's plant has moved from the piano room to the corner of the living room.
- One of the kitchen chairs is turned sideways.
- Looking at things: the family photo "was summer", Daddy "is smiling" in the bedroom photo,
  the Monet's flowers "move if I squint", there are two birds on the fence instead of one.

**The walk to school** (30 seconds instead of 20)
- The mailbox is a little further along.
- The bench near the start isn't there (there's one much later on instead).
- The second tree is closer than it was.
- The first drain is in a different spot.
- One of the houses across the street is a different house.
- The stop sign is further along.

**At school**
- Two classmates have swapped seats.

## Day 3: things a careful player will notice

**At home**
- The hall clock has no hands.
- There's a door in the living room wall that wasn't there. It's locked.
- The bedroom photo is now "Mom and a man". The Monet "used to have more flowers".
  The family photo: "I don't remember the lake." The book spines can't be read.

**The walk to school**
- The clouds drift the wrong way.
- The same yellow house appears four times in a row across the street.
- Three drains in a row.
- The stop sign has no letters on it.
- The birds on the telephone wires don't move.
- Part of the street repeats: walking past a certain point puts you back a stretch.
- Someone is standing across the street, and turns to watch you pass. (Emory.)

**At school**
- Emory sits at the desk right next to yours, and says "That isn't your name."
- The writing on the chalkboard doesn't make sense.
- The classroom clock has no hands.
- One desk is empty.

## Where these live

- Furniture and wall changes: `days` on the props/overlays in `tools/placeholder_art/rooms.py`.
- The street: `data/street_layouts.json` (one layout per day; day 3 has `loop`, `frozen_birds`
  and a negative `clouds_speed`).
- Dialogue changes: sections ending in `.d2` / `.d3` in `dialogue/*.txt`.
- The classroom: `scripts/rooms/classroom.gd` (`setup`).
