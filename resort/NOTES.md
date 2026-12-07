# The resort: notes

The first slice of the resort: a place you walk around on a phone, that shows what Forge does without a word.
Open the gallery (`just gallery`) and go to `#/resort`.

## The way through

1. **The pavilion.** You arrive on the path. The pavilion is a handsome open frame: posts, beams, a pergola, a
   teal roof over the middle, flags. Eight stands run down its sides: three hold things Forge has made, five wait.
   It fills in as more is made; a young tree with a seat round it is the middle of it all.
2. **The station and the tram.** Behind the pavilion. Walk to the yellow edge by the tram and you hop up onto its
   roof. The ride goes past places the pipeline has already furnished (the camp, the winter yard, pots as big as
   houses, the joinery, the terrace) and into a tunnel. The Forge District is got ready while you ride.
3. **The Forge District.** The tram comes out of the hill; you step off, and the board that says Forge is straight
   ahead. Run up the road; there are crates to jump and climb.
4. **The Forge building.** A studio with a saw-tooth roof and lit windows with people at work behind them. The door
   is open: walk in.
5. **Inside.** A corridor along glass-fronted rooms. To the west, things: picture, sculpt, finish and paint, out to
   the yard on a handcart. To the east, characters: the same start, then joints, motion, the drawings between, the
   coloured frames, and the card comes off the sheet and walks out. The hall between holds what both use.

The play button (top right) walks the whole way for you; touch anything and it is yours again. Left alone at the
pavilion for nine seconds, the walk starts by itself.

`#/resort/tour`, `/ride`, `/district` and `/forge` start at that part (they are in the sidebar on the right).

## Who does what, inside

Each tool is the person whose craft it does:

| In Forge | In the building |
| --- | --- |
| the picture model (Codex) | an illustrator at an easel, painting from a note pinned beside her |
| TRELLIS | a sculptor, building a lumpy form on a stand from the picture pinned on his wall |
| the clean-up (`clean.py`) | a finisher: the form comes out trimmed, then is painted from the foot up |
| the rigging (`rig_figure.py`) | a puppet maker, fitting joints one at a time |
| the motion model | a performer on a little stage; the puppet copies her steps |
| the in-betweens | an in-betweener at a light table; the frames between the key drawings appear one by one |
| the sprites and cards | a pixel artist colouring the frames on a sheet; the card comes off and walks out |
| the store and its backup | an archivist filing at her cabinet; a sack leaves by the hatch now and then |
| the agents | a producer, going from room to room |
| the rented GPUs | the studio's power: wires over the hill to the power house, and along the wall inside |

What moves between rooms is the thing to watch: a note and a picture along the overhead line, a rough form on a
cart, a puppet on a hook, a sheaf of drawings.

Everything on the two lines is a real past output: its picture, its raw TRELLIS mesh (as a light stand-in), its
cleaned mesh, its skeleton and walk, its baked cards. Things: a painted vase, a ship's figurehead, a snowman, a
sleigh, a kiln, a teapot, a reindeer, the resort's postbox. Characters: the conductor, a troll, the postie, Santa,
the line worker, a lizard-man.

## How it is drawn

- A real 3D world with a free eye; people are flat cards baked from the rigged, walking figure, two views each,
  mirrored for the other sides, and they flip like paper when they turn.
- One place at a time. Each place is one draw for everything solid (built pieces and the small painted meshes
  share one sheet of pictures), one for the people, one for soft shadows, one for glass; inside the Forge, one more
  for the puppet on the stage.
- The picture is drawn at about 400 pixels across and shown in whole screen pixels, as the dollhouse is.
- The older fixed-corner dollhouse (`#/cottage`) is untouched.

Files: `gallery/resort.js` (the page and the game), `resort-engine.js` (the drawing), `resort-places.js` (the
pavilion), `resort-road.js` (the ride and the district), `resort-forge.js` (inside), `resort-bake.js` (the card
baker). `resort/pieces.py` lists every person and thing and makes them; `scripts/resort/` has the card baker, the
rough stand-ins, the manifest, a look tool and the test.

## Paid work: the TRELLIS plan and what was used

The grant was 200 jobs (the ledger stood at 173; the limit for this work is 373).

The plan, written before anything was sent: one job each for 13 people and 20 things (33), the rest in reserve for
retries.

- People (13): the visitor, the conductor, the postie, the illustrator, the sculptor, the finisher, the puppet
  maker, the performer, the in-betweener, the pixel artist, the archivist, the producer, the line worker.
- Things (20): the tram, the station kiosk and clock, the pavilion's sapling, the van, the postbox, the notice
  board, the transformer, a cable drum, crates, a paint cart, the clay bench, the finishing bench, the joint bench,
  a stage light, the light table, the pixel desk, the card cabinet, a handcart, a mail sack.

Used: **34 jobs** (33 first tries and one retry: the transformer failed once). The ledger stands at 207.
**166 of the 200 are left.** No other paid service was used: the pictures are Codex drawings, the walks are the
in-house walk, the other poses are made by the card baker.

Every paid output went into the store on the NUC as it landed (`meshes.py trellis` now refuses to send if the store
cannot be reached, and stops if a `put` fails): each job's `mesh.glb`, `mesh.json`, picture and brief are in
`forge-sources` and listed in `store/sources.jsonl`. `draw.py` keeps each new picture and its brief the same way.

## To make it again

    python3 resort/pieces.py --draw            # free: the pictures
    python3 resort/pieces.py --plan            # what TRELLIS would cost; sends nothing
    python3 resort/pieces.py --trellis NAME…   # PAID
    python3 resort/pieces.py --figures         # clean and rig the people (Blender, two at a time)
    python3 resort/pieces.py --clean           # clean the things
    just resort-cards                          # bake everyone's cards (the gallery must be running)
    just resort-rough                          # the light stand-ins of the raw meshes
    just resort-manifest                       # what the page may load
    just resort-test                           # the phone test, the pictures and the recording

## Stand-in, for now

- The producer's and a few others' card faces are rough where hair overhangs the face.
- The far scenery on the ride is plain hills; the baked far views of the existing levels are not in yet.
- The poses other than the walk (painting, sculpting, fitting, filing) are simple made poses, not captured motion.
- The supporting buildings in the district (gatehouse, power house, depot) are plain huts with the made things
  beside them; the proving yard and the site office are not there yet.
- There is no way back out of the Forge building other than the back arrow.
- The pavilion's five empty stands are meant: it grows.
