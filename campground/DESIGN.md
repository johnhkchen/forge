# The campground: the starting zone, as a dollhouse

The director asked: *"Starting from the area around Roosevelt's grass, how might we upgrade what's in the starting zone
using dollhouse tricks?"*

This is the answer, from Theodore's grass outward. A playable level of it is in the cottage page
(`#/cottage/campground`), and five concept frames are in `campground/concepts/`.

## In one paragraph

The starting zone is where a new toon lands. So it should teach the game in the first five minutes, and it should feel
like the first page of a picture book. Roosevelt is the first client. He asked for open grass "to stride, to box, to
breathe", so his camp goes round the edge and **the middle stays empty**. The player learns the four modes on him:
lay the grass (Landscape), pitch and cut open his tent (Build), furnish it (Furnish), then drag the evening slider
and watch him walk his day to the campfire (Live). The whole thing is one toy board on the maker's desk. What isn't
built yet is bare wood with pencil marks.

## The big ideas

1. **The first client wants emptiness.** Most room games reward you for adding things. Roosevelt scores the open
   middle of the grass by how much is *not* on it. It is a gentle first lesson: the guest is the puzzle, and the
   answer can be restraint. It is also true to him.
2. **Outdoor rooms are felt tiles.** The grass is a model-railway baseboard. A "room" outdoors is a tile laid on it
   (mown lawn, flagstones, sand, duckboards) with seats or screens on three sides. The fourth side is left open to the
   camera, the way a dollhouse leaves off its front.
3. **The camp is the first cutaway.** A canvas wall tent is the simplest room there is: four walls, a door flap, a
   roof. It cuts away exactly like Santa's cottage. A log bunkhouse next to it waits for the next arrival.
4. **The evening is the reward.** The dusk slider runs Roosevelt's afternoon into night: he strides, boxes, writes,
   washes, makes tea, watches birds, then lights the fire. Lanterns come on one by one, the fire flickers, fireflies
   come out over the grass.
5. **The neighbours are the next jobs.** The beer garden, the settlement, the gachapon, Casa de la Rosa and the
   ninja's stage stand round the edge as hazed blocks with lit windows. Each is a later level and a later client.

## What the starting zone is for: the player's first minutes

| Minute | What happens | Mode it teaches |
|---|---|---|
| 0 | The gachapon drops a capsule. You pop out on the landing ring, a new toon. A way-post (arrows, no words) points west. | (arrival) |
| 1 | You walk onto Theodore's grass. Roosevelt bounds over: "Bully! You're the designer?" His brief is three lines on a card. | Live, briefly |
| 2 | The maker's hand offers a stack of felt tiles. You lay a mown square for boxing and a flagstone square for the fire. | Landscape |
| 3 | You pitch his wall tent. The roof lifts off and the near walls drop to ankle height, so you can see in. | Build |
| 4 | You furnish it: a cot, the trunk, a field desk, the lantern, the shelf with his bird book. Each piece comes in three colourways. | Furnish |
| 5 | You drag the evening slider. He walks his day. Each stop shows a little bubble with what he thinks and why. At the fire he says "Bully!" Stars. | Live |

After that the zone opens up. The bunkhouse is the next job (whoever the gachapon brings next). The beer garden, the
settlement and the rest are the jobs after that.

## Place by place, from the grass outward

All sizes are true scale, from `world.json` and `sets/grass/set.json`. A point (x, z) in the grass set is
(x + 22, z + 13) in the level.

### Theodore's grass (44 by 26 metres)

- **The open middle.** A 15 by 15 metre lawn, ringed by a gravel **stride loop** with a lantern post at each corner.
  Nothing stands inside it except the boxing circle. This is the zone Roosevelt scores by emptiness.
- **The boxing circle.** A mown felt tile, 6 by 6 metres, in light and dark stripes, with a fat stake at each corner.
  It sits where the old pale circle was in the grass set. (A real ring has ropes. Ropes are thin, and thin parts break
  TRELLIS, so the stakes mark the corners and the mown stripes do the rest.)
- **The fire ring.** A flagstone tile with a campfire in the middle. A log bench on the north side, a hay bale on
  the east and west. The south side is left open: that is the camera's side, and it is where the player sits.
- **Roosevelt's wall tent.** A Build room: canvas walls, a canvas roof, the flap tied open facing the fire. Inside: a
  cot with a striped blanket, an explorer's trunk, a folding field desk with a lantern, a naturalist's shelf, a peg
  with his boxing gloves, a round rug.
- **The bunkhouse.** A small log cabin: two bunk beds (four bunks), a wood stove with a chimney that smokes, a table
  and stools, hooks, a luggage rack. It is empty, waiting for the next arrival.
- **The camp kitchen.** An outdoor room: a chuck box (a cupboard whose front folds down into a worktop), a table with
  the kettle, a lantern on a post.
- **The wash-up.** An outdoor room made of two folding screens on a duckboard tile, with a washstand and a towel rack.
- **The naturalist's corner.** A nest box on a post under the north oak, one step off the loop.
- **The five trees, the rocks and the bench** from the grass set, in the same places.

### The neighbours

| Place | Where | In the prototype | Its upgrade later |
|---|---|---|---|
| The beer garden | Just over the north edge | Its south edge: a sand tile, two bistro sets, three posts of bulbs | Its own outdoor room for the pirate: string lights at dusk is his portrait spot. A client who wants "a ship's deck feel" |
| The boxing house | North | A far block with lit windows | A cutaway level of its own: the ring room, the bar, the storeroom where the ninja develops prints (a dark room lit red) |
| The settlement | North-east | Two far blocks | Two homes joined by a porch: two rooms and a shared outdoor room. Two clients at once, roommates with different needs (the troll is fussy, the lizardkin likes sun) |
| The spawn spot | East | The gachapon as a small far block | The start of the game. The BUY HOUSE pedestal is the Build button made physical |
| Casa de la Rosa | South-east | A far block | Already a house someone chose. A showroom of "what a finished client looks like" |
| The ninja's stage | Far east | A far block | Photo mode: his pinhole camera is the screenshot tool |
| The halfpipe | North-east, past the settlement | Left out | A ramp is a change of height, which the layout rules keep scripted. It stays a set piece, not a room |

## Roosevelt, the first client

Always warm, always respectful, never political. He is a cheerful outdoorsman who loves open ground, boxing, letters,
and birds.

**His brief** (as the cottage page shows it): open ground with the middle left empty; somewhere to box outdoors; a
canvas tent of his own with the flap facing the fire; a desk for letters and his bird book; a campfire with seats for
friends, and a story to tell at it.

**His needs** use the needs engine's own list, weighted for him: Their own thing (purpose) and Feels like the place
(character) count three times. One new need is proposed, **Room** (open ground), also three times. The weakest need
still weighs most, so a cluttered middle sinks the stay however nice the tent is.

**His delights** (what lifts four stars to five):
- the whole middle of the grass left open;
- the tent flap facing the fire;
- a wren in the nest box;
- seats round the fire for three.

**His day** (15:00 to 20:30, the dusk slider's range), each stop with a bubble and its reason:

| Time | Where | He thinks |
|---|---|---|
| 3:00 | The east side of the loop | "Room to stride!": a loop all the way round, nothing in the middle |
| 3:30 | The boxing circle | "Bully! A ring with room round it" |
| 4:12 | The field desk in his tent | "Letters by lantern light" |
| 5:12 | The wash-up | "A cold splash" (0.7: no towel within reach would make it 0.5) |
| 5:36 | The camp kitchen | "Tea, camp style" |
| 6:06 | The nest box | "A wren in the nest box" |
| 6:54 until night | The fire | "Bully!": seats on three sides, the south open to the dark grass |

The prototype plays this day. His sprite is the stand-in sheet, which was baked from his own walk
(`cottage/sprites/stand-in.json` comes from the Roosevelt run), so he is already himself, in his wrestling singlet.
A camp-clothes sheet is on the shopping list.

## The dollhouse tricks, and where each one goes

| Trick | What it is, in plain words | Where it goes | Status |
|---|---|---|---|
| Cutaways | The near walls drop to ankle height and the roof lifts off, by view | The tent and the bunkhouse | Works now |
| Felt ground tiles | The ground is a baseboard; an outdoor room is a tile laid on it | Boxing circle (mown), fire ring (flagstone), wash-up (duckboards), beer garden (sand) | Works now (new in the builder) |
| Open fourth side | Every outdoor room leaves its camera side open | The fire ring's south side | Works now (a layout rule) |
| The dusk slider | Afternoon to night in one drag; lamps come on one at a time; fires always flicker | The whole camp | Works now |
| Banded, baked light | Lamplight in a few steps, not smooth; pools on the grass | Lantern posts, the fire, the tent lantern | Works now |
| Fireflies | The snow particles, swapped for blinking warm dots on a summer night | Over the grass after dusk | Works now (new) |
| Campfire smoke | The chimney-smoke dots, from a fire | The fire ring | Works now (new; shows with roofs on, like chimney smoke) |
| Lit pixel sprites | The toon is a pre-rendered sheet, relit by the room's lamps | Roosevelt | Works now (his stand-in sheet) |
| Palette-swap colourways | One mesh, three colour sets | The cot and lounger in harbour blue, the rug in berry, the bistro sets in berry | Works now |
| Hazed neighbours | Far blocks with lit windows | The boxing house, settlement, gachapon, Casa, the stage | Works now |
| Canvas and log finishes | A tent's canvas walls and roof, a cabin's logs (the weatherboard lines read as log courses) | The tent and the bunkhouse | Works now (new finishes) |
| The maker's hand | The cursor is the craftsperson's gloved hand that picks up and sets down pieces | Every mode | Concept frame 03; not built |
| Bare board for "TODO" | Unbuilt ground is pale basswood with a pencil grid and masking tape | The board's unused corner, and the "TODO: more world" note | Concept frame 01; not built |
| Cross-sections of the board | The board's edge shows plywood and cork layers | The edge of the level | Concept frames; not built |
| Neighbours lift off on the camera side | A far block between the camera and the grass should drop away like a near wall | Casa de la Rosa hides the south-east corner from view 0 | Found by the prototype; not built |

## The catalogue: what to reuse, what to make

**Reused as they are** (no paid work): single bed (as the camp cot), chair, rug, woodstove, breakfast table and
stools, coat hooks, luggage rack, hay bales, kettle tray, folding screen, towel rack, sun lounger, potted fern, bistro
set, patio lantern.

**Not reusable for summer:** the snowy pine, the path lamp, the woodpile, the garden gateway and the field shelter all
have snow painted on. A palette swap cannot take snow off. The woodpile is worth a summer copy; the others are
replaced by new kinds.

**New kinds** (greyboxes in the prototype, the right size and colour until their meshes exist). TRELLIS likes things
that are low, flat, chunky, matte and one solid block. Each is rated for that:

| Kind | Size (m) | TRELLIS-friendly? | The risk, and how the prompt avoids it |
|---|---|---|---|
| Campfire | 1.0 × 1.0 × 0.55 | Hard | Flames: asked for as one carved solid, fat and opaque. The glow is the engine's |
| Log bench | 1.75 × 0.5 × 0.45 | Easy | One block |
| Field desk | 1.0 × 0.5 × 0.75 | Medium | Folding X-legs would be thin: solid slab ends instead |
| Camp lantern | 0.25 × 0.25 × 0.35 | Easy | The handle laid flat |
| Explorer's trunk | 0.875 × 0.5 × 0.5 | Easy | A box |
| Naturalist's shelf | 1.0 × 0.25 × 0.45 | Medium | A wall piece; small things fused to the board (the figurine shelf's lesson) |
| Peg with boxing gloves | 0.5 × 0.15 × 0.5 | Easy | No laces |
| Bunk bed | 1.0 × 2.0 × 1.6 | Medium | The ladder painted on a solid end; the gap between tiers |
| Chuck box | 1.25 × 0.5 × 1.0 | Easy | The flap thick and joined |
| Lantern post | 0.5 × 0.5 × 1.9 | Easy | The lantern hung close, no chain |
| Post with bulbs | 0.3 × 0.3 × 2.4 | Medium | Bulbs as beads on the crossbar; the string would be drawn by the engine |
| Nest box on a post | 0.6 × 0.6 × 1.7 | Easy | The wren fused to the roof |
| Corner stake | 0.3 × 0.3 × 1.0 | Easy | Or draw it from simple shapes and pay nothing |
| Washstand | 0.75 × 0.5 × 0.95 | Easy | The jug handle fat and joined |
| Round oak | 2.4 × 2.4 × 3.6 | Medium | Lumps of leaves, not leaves |
| Boulder | 0.9 × 0.7 × 0.45 | Easy | Or draw it and pay nothing |
| Way-post | 0.8 × 0.3 × 1.6 | Easy | Thick arrow boards, no words |
| Summer woodpile | 1.6 × 0.6 × 0.95 | Easy | The winter one without snow |
| Pup tent (a tent you don't go into) | about 1.5 × 2.0 × 1.0 | Medium | A solid block; no ropes or pegs |
| Roosevelt in camp clothes (sprite sheet) | a figure | Hard | The Santa route: a turnaround sheet, then clean, rig and bake |

## The budget against the phone

The page's own readout, from the prototype as it stands (a phone-sized headless Chrome on this Mac):

| | Campground now | Santa's cottage | The phone's limit |
|---|---|---|---|
| Memory on the graphics card | 7.6 MB (1.0 shapes, 1.3 pictures, 1.1 Roosevelt's sheet, 4.1 the screen) | 13.9 MB | 70 MB |
| Draws a picture | 7 | 7 | 40 |
| Triangles a picture | 25,780 | 79,548 | 200,000 |
| Time to draw a picture, here | 0.5 ms (1.3 in the slow 5%) | 0.7 ms | 33 ms on a phone 12 times slower |

The page says: "Comfortable on a mid- to low-range phone", with the tightest margin 5.7 times (draws).

**After the paid step**, a fair guess: the 34 greybox pieces become meshes of about 600 to 1,500 triangles, which
adds about 30,000 triangles and about 1.5 MB of pictures. A camp-clothes sheet for Roosevelt would be about 3.3 MB
(as Santa's). A visitor at the fire (Lincoln) is another sheet and one more draw. That is about **14 MB, 8 or 9
draws and 60,000 triangles**: still far inside the phone's limits.

**The whole starting zone in one level** (grass, boxing house, beer garden, settlement, spawn, Casa) would be about
84 by 66 metres. Most of the memory is the screen, which does not grow. A guess is 25 to 30 MB and 150,000 triangles,
which is near the triangle limit. Better: one level per place, each with its neighbours as hazed blocks, as the
campground does now. That also matches the finding that rooms which contain a level look better than one big open
space.

## The prototype

`cottage/levels/campground.json`, made by `campground/make_level.py`. Open it at
`http://macbook-pro-m5.emerald-wage.ts.net:8070/#/cottage/campground` (the gallery served from this worktree).

**What is in it:** Theodore's grass at true scale; the tent and the bunkhouse as cutaway rooms; four felt tiles; the
stride loop and four more paths; a rail fence on the west; 15 furnishings, 40 landscape pieces, 15 lights;
Roosevelt walking his day as a lit sprite; seven hazed neighbours; fireflies and campfire smoke. Every piece is a
catalogue kind. (At first 18 were greybox stand-ins kept in the level file; since the paid step every one is a
TRELLIS mesh: see "The paid step, done".)

**What it proves:**
- The cottage engine already holds an outdoor level. The camp needed only small additions, no new renderer.
- A tent is just a room with canvas walls and a canvas roof. Cutaways, lamps and the walking grid work unchanged.
- Felt tiles make outdoor rooms read as rooms from the fixed camera.
- A toon's day can cross outdoor rooms and an indoor room, and the paths steer him (off-path grass costs more).
- At true scale the grass and its whole camp cost less than Santa's cottage.

**What it also showed:**
- At the "whole place" view the grass is small on a phone (about 8 pixels a metre). Following Roosevelt, or looking at
  the tent, is at 32. The game should open on him, not on the whole board.
- Casa de la Rosa sits between the camera and the south-east corner in one view. Neighbours on the camera side should
  drop away like near walls.
- The summer lawn goes grey-blue at night. It reads as night, but the felt colour could hold a little more green.

**The checks** (`just cottage-check 8070`, which now includes the campground):
- `test_level.mjs campground`: every check passes.
- The layering and shimmer sweep, campground: 84 pictures of the place, 0.00% shimmer at worst. 36 pictures of
  Roosevelt at every stop from four views: seen 56% to 100% (lowest: at the camp kitchen from the south-west, where the
  lantern post stands in front of him). Sweep ok.
- Santa's cottage and the showroom still pass everything, after the engine changes.

**Small engine changes** (all additive; Santa's level and the showroom draw as before):
- `gallery/cottage-build.js`: canvas and log wall finishes; groundsheet and camp-board floors; felt patio tiles
  (mown, sand, flagstone, felt) at their own height; a roof can carry its own paint (canvas) and thickness.
- `gallery/cottage.js`: a level can bring its own stand-in kinds and its own lede; fireflies on a summer site that
  asks for them; smoke from a campfire; the walker's name on the "day" and "line" buttons and the sprite readout.
- `scripts/cottage/test_level.mjs` reads a level's own kinds. `scripts/cottage/sweep.py` follows the level's own
  walker, not Santa by name. The justfile's `cottage-check` covers the campground; `just campground` remakes and
  pictures it.

## The shopping list for the paid step

Nothing has been sent. Each kind's full Codex prompt is in `campground/shopping/<name>.txt`, in the cottage's own toy
style and rules (`scripts/cottage/draw.py`). The Codex pictures themselves were drawn for free and are in
`campground/pictures/`, so the director can judge the inputs before paying for any mesh.

| Kind | Tries budgeted | Cost |
|---|---|---|
| Campfire | 3 | $0.09 |
| Log bench | 1 | $0.03 |
| Field desk | 2 | $0.06 |
| Camp lantern | 1 | $0.03 |
| Explorer's trunk | 1 | $0.03 |
| Naturalist's shelf | 2 | $0.06 |
| Peg with boxing gloves | 1 | $0.03 |
| Bunk bed | 2 | $0.06 |
| Chuck box | 1 | $0.03 |
| Lantern post | 1 | $0.03 |
| Post with bulbs | 2 | $0.06 |
| Nest box on a post | 1 | $0.03 |
| Corner stake | 1 | $0.03 |
| Washstand | 1 | $0.03 |
| Round oak | 2 | $0.06 |
| Boulder | 1 | $0.03 |
| Way-post | 1 | $0.03 |
| Summer woodpile | 1 | $0.03 |
| Pup tent | 2 | $0.06 |
| ~~Roosevelt in camp clothes (sheet)~~ | dropped: the director keeps his look for now | ~~$0.09~~ |
| **19 kinds** | **27 jobs** | **about $0.87** (with one cold start); the 19 first tries alone about $0.62 |

The corner stake and the boulder could be drawn from simple shapes for nothing, which saves $0.06. The job cap in
`scripts/cottage/meshes.py` is now 109 (82 used + 27).

## Canon (OK'd by the director; the coordinator writes it into `canon/CANON.md` on main)

- **Roosevelt's camp.** Roosevelt pitched a canvas wall tent at the west edge of his grass, with a ring of stones for
  a fire, "so the middle can stay open". He strides the loop at dawn, boxes in the mown square, writes long letters at
  a folding desk and keeps a bird book. Evenings, he lights the fire and tells stories to whoever comes.
- **The bunkhouse.** The first job of the Square Deal Construction Company (now under "Not yet seen"): a small log
  bunkhouse by the camp, for whoever the gachapon brings next. New arrivals spend their first night there.
- **Lincoln at the fire.** Lincoln walks over from the boxing house most evenings and listens more than he talks,
  until he tells one long story of his own. (Warm, never political.)
- **The maker's hand.** Toons sometimes see a big, kind, gloved hand set something down where nothing was. They call it
  the developer's hand and don't ask too many questions. (This keeps "nobody is quite sure how the world gets made".)
- **Unbuilt ground.** Past the edge of what's built, the floor is pale bare board with pencil lines and the odd strip
  of tape. "TODO: more world" is written there in pencil.
- **Summer nights on the grass have fireflies.**

## The director's decisions (2026-11-30)

- **Scale:** keep true scale. The game opens on Roosevelt, not on the whole board (the level already starts by
  following him).
- **The player** is a new toon who arrives from the gachapon. The first minute in the table above stands.
- **The bunkhouse** is there from the start, in Epoch 0, for now.
- **Roosevelt's look:** keep the look for now. He stays in his wrestling singlet, so "Roosevelt in camp clothes" is
  dropped from the shopping list. His sprite stays the sheet baked from his own walk.
- **The proposed canon is OK'd.** The coordinator is writing it into `canon/CANON.md` on main.
- **The spend is approved:** the shopping list less the Roosevelt sheet, 19 kinds and 27 jobs at most, with a hard cap
  of $1.25. The job cap in `scripts/cottage/meshes.py` is raised from 88 to 109 (82 used + 27).

## The paid step, done (2026-11-30)

**What ran.** The director ran the 19 first tries (jobs 83 to 101 of 109). All 19 came back. They took 1,524 seconds
end to end, which is at most about $0.47 at $0.00031 a second; GPU time alone is less. No retries were sent, so 8 of
the approved jobs are unused.

**Every raw mesh was good.** TRELLIS gave a fair copy of every picture. Where a piece first came out wrong, the fault
was in the clean-up, not in TRELLIS:

- **The trunk, the washstand and the bunk bed** came out as cages or dust. Their raw meshes are thin shells with small
  holes, and the usual fine skin (the longest side over 120 little cubes) followed the holes. A coarser skin (48
  cubes) closes them, and all three now read well: the trunk's straps and corners, the basin and jug, the ladder on
  the bunk's end. `cottage/pipeline.json` says `voxels: 48` for them.
- **The pup tent** went the other way. Its canvas is a single thin sheet, which any skin loses. It is cleaned as an
  open shell (`voxels: 0`), which keeps it right but leaves it at 4,735 triangles. It is still the cheapest way to have
  it.
- **The two posts** (the lantern post and the post with bulbs) and **the way-post** came out squat. The pictures were
  squat, and the page fits a mesh by its two biggest measures. Each has a `drawn` size now. The post with bulbs is
  1.3 m tall, not 2.4 m.

The whole set, front to the south, is at `#/cottage/campground-pieces` (`campground/shots/pieces-view-*.png`). The
texture lab's sheets for the four that broke are in `evidence/cottage/lab/`.

| Kind | Verdict | Triangles |
|---|---|---|
| Campfire | Good. The flame is one cone; the engine's glow does the rest | 1,505 |
| Log bench | Good | 484 |
| Field desk | Good: book, ink pot, solid ends | 891 |
| Camp lantern | Good | 348 |
| Explorer's trunk | Good after the coarser skin | 580 |
| Naturalist's shelf | Good: book, field glasses, nest | 799 |
| Peg with boxing gloves | Good | 404 |
| Bunk bed | Good after the coarser skin: the ladder survived | 1,528 |
| Chuck box | Good. A little redder than its picture | 1,160 |
| Lantern post | Good, with a drawn size | 468 |
| Post with bulbs | Good, with a drawn size; shorter than planned | 542 |
| Nest box on a post | Good | 500 |
| Corner stake | Good | 384 |
| Washstand | Good after the coarser skin | 782 |
| Round oak | Good. Drawn 3 m across | 542 |
| Boulder | Good | 372 |
| Way-post | Fair. The arrow boards are blobby, but read as a sign | 550 |
| Summer woodpile | Good | 598 |
| Pup tent | Good, but heavy (open shell) | 4,735 |

**No retry is needed.** If the director wants the way-post's arrows crisper, one retry would be:

```
python3 scripts/cottage/meshes.py trellis --env <main checkout>/.env way-post   # after moving cottage/raw/way-post aside
```

**Where the kinds went:**
- **The shared resort catalogue** (`scripts/catalogue/build.mjs` → `catalogue/resort.json`) takes the eleven any
  outdoor place or cabin could use: campfire, log bench, camp lantern, explorer's trunk, bunk bed, washstand, lantern
  post, post with bulbs, round oak, boulder and summer woodpile. They use the engine's own groups and the 0.125 m grid.
  They come in the three colourways where it makes sense (the wood swaps); a fire, a lantern, a tree and a boulder keep
  their own colours.
- **The cottage levels' story pieces** (`cottage/catalogue.json`) take the eight that belong to Roosevelt's camp:
  field desk, naturalist's shelf, peg with gloves, chuck box, nest box, corner stake, way-post and pup tent.
- The level now keeps only one stand-in of its own, the figure under Roosevelt's sprite. `GREYBOX` in
  `campground/make_level.py` is where a kind goes back to a greybox if a mesh is ever pulled.

**Before and after** (the page's own readout):

| | With greyboxes | With the meshes | Phone limit |
|---|---|---|---|
| Memory | 7.6 MB | 9.4 MB (2.0 shapes, 2.1 pictures, 1.1 Roosevelt, 4.1 screen) | 70 MB |
| Draws | 7 | 7 | 40 |
| Triangles | 25,780 | 50,914 | 200,000 |
| Pieces | 17 meshes, 34 greyboxes | 53 meshes, 0 greyboxes | |

The page still says "Comfortable on a mid- to low-range phone". The draw times measured in the headless Chrome on this
Mac moved about with the machine's load (Santa's cottage went from 0.7 to 1.3 ms between two runs), so they are not
compared here.

## Still open

1. **What season is the one world in?** The campground is summer; Santa's cottage is winter "at the toon resort".
   If it is one world, is the resort somewhere else in it, at another time, or do we pick one season?
2. **One level per place, or the whole zone as one?** The budget says one per place.
3. **A new need, "Room" (open ground)**, for the needs engine: worth adding for him, or fold it into "Their own thing"?

## Files

- `campground/DESIGN.md`: this.
- `campground/concepts/`: five concept frames (`.jpg`) with their prompts beside them (`.prompt`).
- `campground/make_level.py` → `cottage/levels/campground.json`: the prototype level.
- `campground/shots.py` → `campground/shots/`: pictures of the prototype and the page's budget reading.
- `campground/shopping.py` → `campground/shopping.json`, `campground/shopping/*.txt`, `campground/pictures/*.jpg`:
  the paid step's list, prompts and free pictures.
