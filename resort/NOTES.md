# The resort: notes

The first slice of the resort: a place you walk around on a phone, that shows what Forge does without a word.
Open the gallery (`just gallery`) and go to `#/resort`.

## The way through

1. **The pavilion.** You arrive on the path. The pavilion is a handsome open frame: posts, beams, a pergola, a
   teal roof over the middle, flags. Eight stands run down its sides: three hold things Forge has made, five wait.
   It fills in as more is made; a young tree with a seat round it is the middle of it all.
2. **The station and the tram.** Behind the pavilion: out through its north doorway, under a gate with a clock and
   the way drawn on it, up the steps onto a platform with two canopies. Walk the carpet to the yellow edge by the tram
   and you hop up onto its roof. The ride goes past places the pipeline has already furnished (the camp, the winter yard, pots as big as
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

## The station

The start of the journey, built to be read on a phone held upright, where the eye sees only a narrow strip straight
ahead. So the important things are on the line you walk: the pavilion's middle post on the north side is gone (two
posts make a doorway instead), the gate frames the tram, a carpet of copper diamonds runs from the doorway to the
tram's door and ends in two yellow arrows at the edge, and the tram stands under open sky between the canopies.

- **The gate** has a clock in its gable and, on its lintel, the way drawn without a word: the pavilion ringed in
  yellow, the tram, a tent, a snowman and a pot, the hill with the tunnel, and the Forge's saw-tooth roof at the end.
- **The platform**: flags laid in courses, a band of bumps and a yellow line at the edge, a stone coping. Two
  canopies with fretted edges, cast-iron brackets and hanging lamps; they slope down towards the track so the eye that
  follows you out on the tram's roof sees over them. A rail along the back.
- **The ticket booth** at the west end: a lit window with a striped awning, a ticket on the counter, a queue rail,
  and a travel picture on its back (the tram under the Forge's hill).
- **Waiting and parcels**: benches and trunks under the west canopy; a handcart with a mail sack and crates, the
  station clock and more parcels under the east one.
- **The line starts here**: buffers at the west end, a detailed track through the station (ballast, sleepers, the
  chairs that hold the rails, loose stones), a signal with its arm raised to the east, telegraph wires going that way.
- **Where you are going**: straight past the tram, on a hill up the line, the Forge itself, small: its saw-tooth roof,
  lit windows and a blank red board. It shows over the tram's roof from the platform, and fills the view once you are
  sitting on the tram.

All of it is built geometry and existing pieces from the library; no new TRELLIS pieces. The clay kiosk is no longer
used here (the built booth replaced it). `Place.railway()`, `lay()`, `valance()`, `disc()` and `picture()` in
`resort-places.js` are shared helpers any place can use.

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
  mirrored for the other sides, and they flip like paper when they turn. The visitor has eight directions (below).
- One place at a time. Each place is one draw for everything solid (built pieces and the small painted meshes
  share one sheet of pictures), one for the people, one for soft shadows, one for glass; inside the Forge, one more
  for the puppet on the stage.
- The picture is drawn at about 400 pixels across and shown in whole screen pixels, as the dollhouse is.
- The older fixed-corner dollhouse (`#/cottage`) is untouched.

Files: `gallery/resort.js` (the page and the game), `resort-engine.js` (the drawing), `resort-places.js` (the
pavilion), `resort-road.js` (the ride and the district), `resort-forge.js` (inside), `resort-bake.js` (the card
baker and the poses), `resort-faces.js` (the drawn faces and the tools in the crew's hands). `resort/pieces.py` lists every person and thing and makes them; `scripts/resort/` has the card baker, the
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

The style trial (7 December, below) used **9 more**: 4 came back with a mesh, 5 ended "FAILED: no error given". The
ledger stands at 216. **157 of the 200 are left.**

Every paid output went into the store on the NUC as it landed (`meshes.py trellis` now refuses to send if the store
cannot be reached, and stops if a `put` fails): each job's `mesh.glb`, `mesh.json`, picture and brief are in
`forge-sources` and listed in `store/sources.jsonl`. `draw.py` keeps each new picture and its brief the same way.

## Faces, tools and poses (round two)

- **Faces are drawn by hand, not taken from TRELLIS.** When a figure is baked, the baker looks at its head straight
  on, finds the skin and the old eyes and mouth, paints the old features over with skin, and draws new ones: round
  eyes with a glint, brows, cheeks, a mouth. The drawing sits on a thin copy of the front of the head that turns
  with it, so the figure's own small picture is never touched. It is the same idea as the tidy-mesh skill's
  `face_swap`: a drawing laid on the front of the head.
- **Three expressions**, picked by what the person is doing (`FACE_OF`): a plain smile at rest and walking; eyes
  down on the work, brows a little together and the tip of the tongue out, while working; eyes shut in a wide smile
  when handing on, waving or jumping.
- **Where the finder needs telling** is one small table, `FACE_FIX`: the producer's fringe (her face is given a
  clean shape under it and her hair is made one colour), the conductor's eyes (they were up under his cap), the
  finisher's (her cheeks were taken for eyes), the pixel artist's chin (the hat hid it). The troll and Santa keep
  their own faces: one has no head to find, the other is all beard.
- **Tools** are made of plain shapes and held in the hand: brush and palette, mallet, wide brush and tin, spanner,
  pencil, a card to file, a parcel, a box of cards, a clipboard.
- **The poses.** The cards are pictured from the figure's right-front, so the far arm (the left) is the one that
  shows clear of the body. The work is done with that arm, held out to the side and below the chin; an arm held
  out level at mouth height reads as a long nose, and the near arm held forward hides the face. In the back view
  it is the other way round, which is why the archivist files with her right hand.
- **The wave** is a raised arm with the forearm swinging from the elbow, six frames. Whoever is waving keeps the
  front of the card to you and does not turn over while you walk round them.
- **Feet do not slide**: a walking card's pace follows how fast the figure really covers the ground.
- **Hand-offs**: when a piece leaves a room its maker holds both hands out, pleased, for a moment and a half.
- In the Forge the crew stand turned towards the corridor, so their faces and hands are what you see.

To try a change without touching the real cards:

    python3 scripts/resort/bake_cards.py sculptor --port 8094 --out /tmp/try --anims sculpt,hand --faces /tmp/heads
    python3 scripts/resort/preview_cards.py sculptor out.png --cards /tmp/try --anim sculpt
    python3 scripts/resort/evidence_round2.py      # the before-and-after pictures in evidence/resort/round2/

## The run, and feet that do not slide (round 2b)

John played it and said the run was wrong: "The limbs move oddly and the animation moves too fast." Three causes.

- The run was the walk stretched: thighs and arms pushed further, so the legs crossed and the arms swung stiff.
- It was played at up to 1.9 times its speed: 4.9 steps a second at 4.3 m/s.
- The evidence showed the front of the card at the baked speed. The game shows the back, at the game's speed.

What it is now:

- The run is built from where each foot should be (`RUN` in `gallery/resort-bake.js`): twelve frames, three on the
  ground and three in the air for each step, the knee leading, elbows bent, each arm against its leg.
- The baker writes down where feet and hands are in every frame of a walk or run (`limbs`), how far one cycle carries
  the figure with no sliding (`stride`), and where in the cycle the left foot leads (`phase`).
- The game plays a walk or run at ground speed divided by the stride. Going from walk to run keeps the same foot
  forward, and so does a card turning over.
- The visitor has two gears: a gentle push on the stick walks at 1.0 m/s, a full push or a key runs at 3.6 m/s
  (it was 4.3). At 3.6 the run is 3.3 steps a second, an easy jog. 4.3 would need 3.8, or a longer leap.
- `scripts/resort/record.py` films the live game at real speed with real keys and thumbs, and says for each stretch
  how fast the visitor went, how many cycles a second the legs made, and how far the feet say a cycle goes.
- `just resort-test` has a `legs` part: limb phase on the baked frames of every sheet, and live, the cycle rate
  against the ground speed for the visitor and for everyone else seen walking.

## The sculptor's forms, whole (round 2b)

John saw the sculptor make "a weirdly incomplete mesh" that the finisher then completed. The stand-ins of the raw
meshes were made by reducing the raw file as it comes. A raw TRELLIS file is a thousand loose pieces (split along
every seam of its picture), each piece shrank on its own, and the form fell to shards with holes.

`scripts/resort/standin.py` now skins the shape as one closed surface first, the same way the clean-up does
(`scripts/cottage/clean.py`, "lumps": the voxel skin when it is sound, else the flood-filled one), then reduces it to
2,400 triangles, and prints how much open edge is left (none on all fourteen) and how far the raw surface stands
from it. So the rooms now read: a flat picture; a whole lumpy grey form that grows on the stand; the same thing
clean, then painted from the foot up. Pictures of every piece in every room: `evidence/resort/round2b/rooms-*.png`.

## The world's second style, on trial: "built"

John, on the tram: "the in house style did it dirty ... the image and trellis stages get told to create a low polygon
image and reaches for rounded, low detail clay. What I'd rather see is something more angular and open topped, with
sufficient detail so that the detailed paint step has things to work with." Clay stays for the site's own pages.

- The first style ("toy": chunky, fat, rounded, detail painted on) is untouched in `scripts/cottage/draw.py`, so old
  pictures can be made again. The new one is beside it: `STYLES["built"]` (things, rules, and a figure's finish).
  Flat parts with crisp chamfered edges, open where the real thing is open, modelled detail at a readable size.
  What it keeps from "toy" is only what TRELLIS cannot do: nothing hair-thin, glass painted opaque, one object, a
  plain grey ground, shadowless light.
- Five trial briefs in `resort/pieces.py` (`BUILT_THINGS`, `BUILT_PEOPLE`), each a new piece under a new name
  (`res-tram-built`, `res-handcart-built`, `res-transformer-built`, `res-crates-built`, `res-sculptor-built`), so the
  toy ones stay as they are.
- The game shows them only when the trial is switched on: `forgeResort.game.style = "built"`, then go to a place
  again. A piece or a card named `<name>-built` then stands in for `<name>` (`Place.load`). Off, nothing changes.
- The open tram: 6.4 m long, no roof. The visitor sits inside on the south bench and looks north across the car,
  the way the ride's eye looks (the past places are on the north side). `OPEN_TRAM` in `gallery/resort-places.js`.
- The sheet: `evidence/resort/style-trial/index.html` (and `sheet.jpg`): pictures, raw meshes and in-game pieces
  side by side, the tram from the ride's eye, what failed, what the clean-up needs, and which measured rules held.

What it found, in short: the pictures and raw meshes are much better. The clean-up's usual settings were tuned on
fat shapes and spoil thin flat walls: the tram needs a finer skin, no smoothing, 7,000 triangles and a 512 px picture
(`CLEAN_AS` in `resort/pieces.py`); small solid pieces are fine as they are. "Paint, not carve" still holds for small
detail. TRELLIS failed five times of nine, never saying why. Nothing else has been redrawn: John decides.

## The visitor seen from behind and side-on (eight directions)

John: "It feels weird seeing them always run diagonally but moving in a skewed direction." Cards were pictured only a
quarter turned, so running straight away showed a three-quarter back, and running across showed it too.

- The visitor is now pictured from five sides: a quarter in front, a quarter behind, dead front, the right side and
  dead back (`VIEWS` in `scripts/resort/bake_cards.py`: degrees round from the front towards the figure's right). The
  quarters and the side are mirrored for the left, so that is eight directions round the figure, 45 degrees apart.
  Same palette, paper edge and drawn faces; from behind there is no face, side-on the hat brim hides most of it.
- The game shows the direction nearest to how the visitor is turned to the eye (`Card.look` in
  `gallery/resort-engine.js`): running away shows the back, across shows the side, towards shows the front. It keeps
  the one shown until the turn is 8 degrees past halfway to the next, and never changes twice within a tenth of a
  second, so it does not flicker at a boundary. A step to the next direction is a cut, like an eight-way sprite; only
  a jump right across to the mirror side (more than 60 degrees at once) turns over like paper.
- Everyone else keeps two sides; their cards behave as before. To give someone more, list them in `VIEWS` and bake.
  Each side is a whole set of frames: the visitor's sheet went from 2.0 to 5.6 MB in memory (the side-on run is also
  wider, so every cell grew from 166 to 200 pixels across).
- The motion is the same: the same frames, limbs, stride and phase as before; the feet keep pace in every direction.

    python3 scripts/resort/directions.py strips OUT       # a row for each of the eight directions, for each pose
    python3 scripts/resort/directions.py clips OUT --tag after --port 8098    # the live game, running every way
    python3 scripts/resort/directions.py sweep OUT --tag after --port 8098    # the flicker check

## The ride's countryside (round three)

The ride used to be flat grass with five coloured rectangles, props stood on each, and 150 trees and rocks thrown
about at random. Now it is farmland, and each of the five places is a small landmark with edges of its own.

- **Where the eye looks.** From the tram the eye looks forward and to the left (north). On a phone held upright
  nothing on the right of the track is ever in the picture unless you turn round, so all five places now stand on
  the left, one after another, some near the line and some set back. The right is quieter: the pond, an orchard,
  hedged fields, for whoever turns round.
- **The track** runs on a low grass bank, half a metre above the land: ballast with a shoulder each side, a
  sleeper every metre, rails with bright tops. A fence runs along each side. Telegraph poles go along the left
  and then up and over the tunnel's hill (the power comes that way to the Forge). There is a signal at each end,
  a small teal bridge where the stream goes under, and a level crossing with white gates where the farm lane
  crosses.
- **The camp** is a ragged clearing of trodden earth in a ring of firs, the fire in a ring of stones, a path in
  from a stile in the lineside fence. The troll is by the fire.
- **The winter yard** is snow behind a low snow-capped stone wall, with drifts, a red plank barn with a snowy roof
  and a loft door, the reindeer's stable, sleigh tracks from the gate. Santa is with the reindeer.
- **The pottery** is a walled brick yard, tiled, with a gateway off the lane (a pot on each pier), a kiln shed with
  a tall chimney that smokes, racks of small pots drying, and the big pots standing in the yard.
- **The joinery** is a sawdust yard behind a picket fence; its gateway is the carved arbour top on two posts. A
  lean-to shed with a copper roof holds the bench and the tool wall; stacks of boards dry with sticks between the
  layers, logs are piled with their cut ends out, the figurehead stands on a block. The deckhand is in the yard.
- **The terrace** is raised on a stone wall with steps up, paved, with a balustrade, a pergola, the hot tub in a
  timber surround and palms in planters. The lizard-man is on it.
- **Between them:** a stream from the far hills under the track into the pond, a hedge behind the places with
  fields beyond (hay, ploughed land, kale, lavender), a lane to a farm, a wood line, and a windmill whose sails
  turn. At the end the track runs into a cutting between rising stone walls to a stone tunnel mouth with a lamp
  each side; the roof of the Forge shows beyond the hill's shoulder, its glass lit.
- **How it is drawn.** Everything new is plain crisp shapes (boxes, slabs, cones cut from a few faces), so it costs
  triangles but no draws and no pictures: the ride is still four draws. The trees between the places are cut from
  a few faces too; the library's painted trees stand only in small groups near the places.

Files: `gallery/resort-overworld.js` (the ride's land and places), `gallery/resort-land.js` (the countryside
helpers: `detailedTrack`, fences, hedges, fields, trees, poles, signals, the level crossing, the tunnel mouth; the
station may use `detailedTrack`, it puts the rails where `Place.track` does). `python3 scripts/resort/evidence_ride.py
LABEL` takes the ride's pictures from fixed places on the track and a real-time recording into `evidence/resort/ride/`.

## To make it again

    python3 resort/pieces.py --draw            # free: the pictures
    python3 resort/pieces.py --plan            # what TRELLIS would cost; sends nothing
    python3 resort/pieces.py --trellis NAME…   # PAID
    python3 resort/pieces.py --figures         # clean and rig the people (Blender, two at a time)
    python3 resort/pieces.py --clean           # clean the things
    just resort-cards                          # bake everyone's cards (the gallery must be running)
    just resort-rough                          # the light stand-ins of the raw meshes (one Blender at a time)
    just resort-manifest                       # what the page may load
    just resort-test                           # the phone test, the pictures and the recording

## Stand-in, for now

- The troll and Santa (old cast) keep the faces TRELLIS gave them.
- The far hills on the ride are still plain; the baked far views of the existing levels are not in yet.
- The poses other than the walk are made by hand from the rest pose (see above), not captured motion.
- The supporting buildings in the district (gatehouse, power house, depot) are plain huts with the made things
  beside them; the proving yard and the site office are not there yet.
- There is no way back out of the Forge building other than the back arrow.
- The pavilion's five empty stands are meant: it grows.
