# The pirate's carpentry studio

A red boathouse workshop and its yard. It is a dollhouse level, and also our lab for building wooden things cheaply
and in one style.

- **The page:** `http://localhost:8074/#/cottage/carpentry`, served from this worktree. The variants sidebar lists it
  by itself.
- **The level:** `cottage/levels/carpentry.json`.
- **Made by:** `just carpentry 8074`, which runs `carpentry/joinery.py`, `pieces.py`, `make_level.py`, the efficiency
  runs, `compare.py` and `shots.py`.

## Why

The director, in his words:

> "At this rate, we're accumulating a lot of polygons for pretty few pixels."

> "... tons of builds that are extremely simple polygon-wise but we see tons of inefficiencies when we start asking
> trellis to make us a plank, or broad incoherence in style, with wood grain/color/texture being virtually impossible
> to keep straight."

So the work came in three steps:

1. **Measure efficiency first** (`evidence/efficiency/README.md`).
2. **Separate form from material** for anything made of wood.
3. **Build the studio** with the same pieces made several ways side by side, each with a card.

## The wood system

**One library.** `cottage/wood.json` holds:
- **Species:** pine, oak, walnut and ship-weathered grey.
- **The pirate's paints:** navy, oxblood and cream.
- **Three materials that aren't wood:** iron, hemp rope and sailcloth.

Each entry is a ramp of five colours, from darkest to lightest, with how its grain runs. Every wooden thing in the
world draws its colour from these ramps, whatever made it.

**Simple builds are data, never TRELLIS.** `cottage/joinery.json` (written by `carpentry/joinery.py`) holds 29
recipes. A recipe is a list of parts in the piece's own metres, with a species and a finish. There are four kinds of
part:

| Part | What it is | Triangles |
|---|---|---|
| `board` | A plank, post, beam or panel. Its grain runs along its longest side, and it can be turned. | 12 |
| `turned` | A lathe profile: spindles, legs, a barrel's staves, a capstan's drum. | 6–10 sides a ring |
| `bent` | A board bent along an arc: an arbor's arch, a boat's rib. | |
| `lattice` | A trellis, an arbor's sides or a rope net, made three ways: thin boxes, a pixel card or a decal. | |

A level copies in the recipes it uses, and a kind names one (`"joinery": "workbench"`). The pirate building things
from parts can become a game mechanic: the recipe is already the build order.

**One batch, one draw.** `gallery/cottage-wood.js` builds every joinery piece in a level into a single wood batch,
with its own shader. The Board view of the studio holds 52 kinds and 71 pieces in 8 draws in all.

**Coherence is enforced at three points:**

1. **A board's tone is the ramp's.** One of the middle three steps, picked by a seed from the piece and the part. An
   end-grain face is one step darker.
2. **The grain is drawn by the shader.**
   - It runs along each board's long axis, one game pixel wide and at least 4 pixels apart.
   - It is broken into dashes, with now and then a knot, and seeded per board.
   - It only appears where it can show: from Room zoom (24 px/m) in. At Plan and Board, a board is a flat colour block.
   - It costs no texture memory, and every board in the world matches.
3. **TRELLIS's own wood colours are thrown away.** A mesh whose kind names a `species` has the wood-coloured pixels of
   its picture moved onto that species' ramp, by brightness rank. TRELLIS's light and dark survive; its colour doesn't.
   Paint and metal (pixels that aren't wood-coloured) are left alone.

**The Look chip.** It shows only on a level with joinery. It switches the wood between textured, flat blocks and pixel
grain, without a rebuild: it is one number the shader reads. A piece can pin its own look, as the five workbenches do.

### How coherent

| | a wood pixel to its species' ramp (median dE2000) |
|---|---|
| The studio's oak (14 kinds, kit and re-mapped TRELLIS) | **2.3** |
| Pine (6) | **1.6** |
| Walnut (5) | **1.3** |
| Ship-weathered (9) | **2.8** |
| Santa's cottage, all its wood (14 TRELLIS kinds), to the nearest ramp | 11.2 |
| The pottery's wood (3 kinds) | 10.0 |

Santa's 14 wooden pieces scatter dE 11.5 around their own median colour, and the woodpile and parcel cupboard are 40
or more away. Each TRELLIS piece brought its own brown. In the studio, the re-mapped TRELLIS workbench sits dE 1.2
from the oak group's median colour.

## What the pieces cost: the comparisons

From `evidence/efficiency/carpentry/comparisons.md`, at Plan (16 px/m) and Room (24), averaged over the four views:

- **earned:** the share of the piece's pixels a 12-triangle box would get wrong;
- **px/tri:** earned pixels per triangle (higher is better).

### One workbench, five ways

| | triangles | Plan: tri/px, earned, px/tri | Room: tri/px, px/tri |
|---|---|---|---|
| TRELLIS, as made (the catalogue's) | 1,298 | 5.0, 73%, 0.15 | 2.24, 0.31 |
| TRELLIS, re-mapped to oak | 1,298 | 5.0, 70%, 0.14 | 2.23, 0.30 |
| Kit, flat blocks | 192 | **0.64**, 67%, **1.04** | 0.28, 2.33 |
| Kit, pixel grain | 192 | 0.67, 70%, 1.04 | 0.30, 2.21 |
| Kit, textured | 192 | 0.59, 74%, 1.27 | 0.26, 2.70 |

**The kit bench earns about 7 times as many pixels per triangle as TRELLIS's,** with the same share of earned pixels.
It also takes no picture.

### Lattice three ways

| | triangles | Plan: tri/px, earned, px/tri | Room: tri/px, px/tri |
|---|---|---|---|
| Arbor, TRELLIS rose arch (re-mapped) | 1,144 | 2.96, 90%, 0.31 | 1.33, 0.68 |
| Arbor, (a) thin boxes | 652 | 1.29, 91%, 0.70 | 0.55, 1.52 |
| Arbor, (b) pixel card | 272 | 0.60, 88%, 1.48 | 0.26, 3.33 |
| Arbor, (c) decal | 276 | **0.42**, 85%, **2.04** | 0.19, 4.37 |
| Rope net, (a) thin boxes | 312 | 1.12, 88%, 0.78 | 0.49, 1.80 |
| Rope net, (b) pixel card | **26** | **0.07**, 90%, **13.2** | 0.04, 23.5 |
| Rope net, (c) decal | 28 | 0.05, 56%, 12.5 | 0.02, 32.1 |
| Trellis panel, (b) pixel card | 50 | 0.18, 70%, 4.0 | 0.11, 8.0 |

- **(b) The pixel card wins wherever you look through the lattice.** It is 2 triangles a panel. The shader cuts the
  gaps, never draws a slat thinner than a game pixel, and dithers to the right coverage where the gaps would be under
  4 pixels, so nothing shimmers. A net drawn this way earns 17 times the pixels per triangle of a net of boxes.
- **(c) The decal earns the most pixels** but can't be seen through. On the net, only 56% of its pixels differ from a
  box, which is right for a lattice against a wall or a hedge, and wrong for a free-standing net.
- **(a) Boxes earn least.** Every slat is under a pixel thick at Plan.
- **View angles.** The fixed camera stands at the four 45° corners, so a card square to the site is never seen edge-on:
  always at 45°, and foreshortened by 0.71 at worst. A horizontal card (a pergola's top) is seen at 30° and squashed to
  half. Only a panel turned 45° on the site would go edge-on, and only from two of the four corners. We don't build any.

### Turned, bent and hybrid

| | triangles | Plan: tri/px, px/tri |
|---|---|---|
| Barrel, lathe (10 staves, 4 hoops) | 176 | 1.47, 0.40 |
| Capstan, lathe (drum and 4 bars) | 200 | 1.10, 0.85 |
| Spindle, lathe | 68 (was 140) | 4.9 (was 10.0) |
| Table on turned legs | 252 (was 492) | 1.58 (was 3.2) |
| Boat on stocks (keel, 7 bent ribs, 4 strakes) | 500 | 0.74, 0.90 |
| Bench, kit | 60 | 0.57, 0.96 |
| Log bench, TRELLIS | 484 | 5.3, 0.11 |

**The metric already changed a recipe.** The first lathe parts (8 sides, 9 rings) cost 10 triangles a pixel at Plan
for a spindle. Small turned parts now use 6 sides and 5 or 6 rings, with no end caps where an end can't be seen. That
halved the turned table.

Turned parts are still the least efficient kit parts at Plan. The next step is a level of detail: a box at Plan, the
lathe profile from Room in.

### The looks

The whole level in each look (`--look`), triangles per earned pixel:

| Look | Held for it | Plan | Room | Close | Macro |
|---|---|---|---|---|---|
| 1. Textured (today's way) | a 64-texel tile per species, 0.15 MB | 1.73 | 0.78 | 0.45 | 0.053 |
| 2. Flat colour blocks | nothing | 1.75 | 0.79 | 0.45 | 0.053 |
| 3. Pixel grain | nothing | 1.75 | 0.79 | 0.45 | 0.053 |
| 4. Lit sprites (estimated) | one sheet per zoom: 1.1 MB at Plan, 2.1 at Room, 3.4 at Close, 25 at Macro, for every kind and four views | 2 triangles a piece | | | |

- The looks cost the same triangles. They differ in what the pixels show:
  - **Textured** "earns" the most pixels, but as noise: it swims at Plan, a texel a pixel or less.
  - **Flat** is the cleanest at Plan.
  - **Grain** is flat at Plan and reads as wood from Room in, at no memory cost.
- **Recommendation: pixel grain as the default** (it is). Flat is what grain becomes at Plan anyway.
- **Sprites** would take the triangles to almost nothing, but the memory grows with the square of the zoom, and they
  need a sheet for each zoom we rest at. They are worth it only for pieces seen at one or two zooms. We counted them
  but didn't build them.

**Pictures:**
- `carpentry/shots/looks/workshop-{textured,flat,grain}.png`: the workshop at Close in each look.
- `carpentry/shots/looks/workbenches-{plan,room,close,macro}.png`: the five workbenches at each zoom, with the three
  looks pinned side by side.
- `evidence/efficiency/carpentry/earned.png`: each piece beside its box, with the pixels the box gets wrong in red.

## The place

**Site:** 22 by 19 m. A barn-red boathouse with doors wide enough for a boat, and a sample yard south of it.

**Inside the workshop:**
- the workbench, with the tool wall over it;
- a lumber rack sorted by species (pine, oak, walnut, salvage and his navy-painted boards on top);
- a treadle lathe with a walnut spindle on it;
- sawhorses with a plank across;
- a ship model on a shelf, barrels, a rope coil, salvage crates;
- the ship's wheel (TRELLIS) waiting for the boat, and her figurehead (TRELLIS) at the bow, to be fitted;
- in the middle, **the half-built boat on stocks.** It has a keel, seven bent ribs, four strakes and a transom in his
  navy. He wants a ship.

**The yard:**
- rows from tall at the back to low at the front:
  - lattice three ways: arbors and a trellis panel;
  - one workbench, five ways;
  - turned, bent and carved;
  - the species planks;
- rope nets three ways along the east fence;
- the salvage stack to the north-east;
- benches by the gate.

**The cards.** Every comparison piece has a card under the picture, with its number, what it tests, what we expect, and
its measured result (`carpentry/results.json`, from `compare.py`).

**The pirate** is the deckhand sprite (`cottage/sprites/pirate-deckhand`, baked from the deckhand redraw by
`just cottage-figure pirate-deckhand`). If that sheet is missing, the page falls back to the stand-in.

He walks at his own sheet's pace, 1.08 m/s. A level's occupant may now say `pace_m_s` (an additive hook in
`cottage.js`); the Sim's 1.7 m/s, which the toons share, would have made his feet slide.

His day runs from 3 pm to 8:30 pm, and every walk still arrives early: walking takes 7 to 45% of a stop. The longest
walks are 8.4 s, to the yard (24 s stop), and 8.2 s, to the rack (18 s stop).

1. opens the boat doors;
2. picks a board by species;
3. planes it at the bench;
4. turns a spindle;
5. fits a rib to the boat;
6. judges the benches in the yard;
7. looks over the arbors at dusk.

**The budget**, the page's reading at phone size:
- with the seven TRELLIS meshes and the deckhand: 26,567 triangles of 200,000, 10.4 MB of 70, 8 draws of 40;
- with greyboxes and the stand-in, before: 21,137 triangles and 7.5 MB.

Both read "Comfortable on a mid- to low-range phone."

**The checks:** `just cottage-check 8074` passes with carpentry added to the level checks and the layering sweep (60
pictures of the place, 0.00% shimmer; the pirate seen at every stop from both south corners), and again with the
meshes and the deckhand: 79 to 100% of him seen from the south corners. `just viewer-check 8074` and
`just variants-check 8074` pass.

### Engine changes (additive)

- **`gallery/cottage-wood.js` (new):** the wood library, batch, shader, looks, joinery builder and TRELLIS re-map.
- **`gallery/cottage-efficiency.js` (new):** the measurement module.
- **`gallery/cottage.js`:**
  - records each piece's span in its batch;
  - builds a kind with `joinery` into the wood batch;
  - re-maps a mesh whose kind or item names a `species`;
  - counts the wood in memory and the reading;
  - shows the Look chips when there is wood.

  Levels without wood draw exactly as before.

## The paid step: run (7 of 7 came back)

Seven non-boxy pieces needed TRELLIS, for form only. Each is re-mapped to a shared species once made (`carpentry/pieces.py`):

| Piece | Why TRELLIS | Species | Clean-up (`cottage/pipeline.json`) |
|---|---|---|---|
| Figurehead | a carved figure; its face is the lightest thing on it (rule 3) | cream paint | 900 triangles |
| Cabriole leg | an S-curve a lathe can't turn; one job, four legs under every kit table top | walnut | 200, a 64-pixel picture |
| Chair with a carved back | a pierced splat (rule 1 says carving smooths away: the test) | walnut | 600, the coarse skin |
| Capstan | the control for the lathe capstan | oak | 400 |
| Ship's wheel | thin spokes on purpose (rule 4) | oak | 900, lumps |
| Arbor with a scrolled top | the curved, carved top a bent board can't do | weathered | 900 |
| Barrel | the control for the lathe barrel | oak | 400 |

**The pictures are drawn (free).** They are on a mid-grey ground, form-first (one plain wood colour with darker
hollows, since the colour is re-mapped), chunky and matte. The contact sheet is `carpentry/sheet.jpg`.

**The budgets** are set from the measurements: about a triangle a pixel at Room zoom, not 1,200 for every piece.

**The cap** in `scripts/cottage/meshes.py` was 165, with 162 used. It is now 169: raised by 4, so all 7 fit.

`meshes.py plan` said **7 jobs, about 14 minutes of an RTX 4090, about $0.27.** The director ran them, and all 7
came back: the ledger is at 169. These were the commands:

```
cd /Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude/.claude/worktrees/agent-a10a82bbe600a78eb
python3 scripts/cottage/meshes.py trellis --env /Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude/.env carp-figurehead carp-cabriole-leg carp-chair-carved carp-capstan carp-ships-wheel carp-arbor-scroll carp-barrel
just cottage-clean carp-figurehead carp-cabriole-leg carp-chair-carved carp-capstan carp-ships-wheel carp-arbor-scroll carp-barrel
just carpentry 8074
```

### What each piece showed

The figures below are from `evidence/efficiency/carpentry/comparisons.md`, averaged over the four views.
- **Earned:** the share of the piece's pixels a 12-triangle box gets wrong.
- **px/tri:** earned pixels per triangle at Room zoom.

The greybox numbers are kept in `evidence/efficiency/carpentry-greybox/`.

**The clean-up first.** Two pieces failed with the defaults and one was broken by them. The fixes are in `cottage/pipeline.json`, with their reasons:

| Piece | The first clean-up gave | The fix | Now |
|---|---|---|---|
| Figurehead | The even grid of quads failed: 3,301 texture scraps, 2,146 triangles (900 asked) | The coarser skin, `voxels: 48` (rule 5) | 806 triangles, 16 scraps |
| Capstan | The same failure: 4,475 scraps, 3,019 triangles (400 asked) | The coarser skin | 428 triangles, 22 scraps |
| Cabriole leg | Quads at 200 triangles lost the slender S-curve: a knee block under the top and a ball foot on the floor, nothing between (`carpentry/shots/hybrid-table-legs-quads-failed.png`) | `shape: "lumps"`, 300 triangles (rule 4) | A whole leg, knee to ball foot (`hybrid-table-legs-lumps.png`) |

**Sizes.** A mesh is drawn in its own proportions now, as the pottery's are. The ball foot, the barrel's bulge and the
chair's seat would otherwise shrink the piece to fit a planned footprint: the leg had come out 0.45 m tall instead of
0.68. The scrolled arbor came with its arch running front to back, so it is turned 90° in the yard.

| Piece | Triangles | Plan: tri/px, earned | Room px/tri | Against | What it showed |
|---|---|---|---|---|---|
| **Barrel** (the control) | 310 | 1.82, 70% | 0.85 | Lathe barrel: 176 triangles; 1.47, 61%; 0.98 | Reads as the same barrel. The lathe does it for 57% of the triangles, with no picture, and earns a little more per triangle. **TRELLIS adds nothing here.** |
| **Capstan** | 428 | 3.12, 79% | 0.55 | Lathe capstan: 200 triangles; 1.10, 96%; 1.90 | **Worse than the lathe.** From above, its fat stubby bars read as a stump with lumps, while the recipe's long thin bars make the star that says "capstan". The recipe earns 3.5× the pixels per triangle. |
| **Chair with a carved back** | 576 | 4.03, 56% | 0.31 | Kit chair: 120 triangles; 2.01, 78%; 0.90 | Reads as a heavy carved walnut chair at Room and closer. The pierced holes (rule 1's test) are a pixel or two at Close and gone at Plan. **Rule 1 holds:** the carving costs 5× the triangles and shows as a darker splat. |
| **Figurehead** | 806 | 5.92, 77% | 0.28 | A greybox | A pale cream figure with folded arms, and the lightest thing in the workshop. On her own she reads; at the bow, from the south-east, you see her side and back and not her face. She sits dE 2.1 from the cream ramp. |
| **Ship's wheel** (thin spokes) | 898 | 8.45, 68% | 0.17 | A greybox | **The spokes survive** with lumps: one-pixel lines at Room, clear spokes and handles at Close and Macro (`carpentry/shots/ships-wheel-room-close-macro.png`). Rule 4 confirmed again. But it is the costliest piece per pixel in the level: a thin thing has few pixels. |
| **Arbor with a scrolled top** | 900 | 1.47, 69% | 1.01 | Kit arbor, pixel card: 272 triangles; 0.60, 90%; 3.39 | Reads as an arbor with carved scrolls at Room. Its side panels are solid, as drawn. The kit card arbor earns 3.4× the pixels per triangle and lets you see through it. |
| **Cabriole legs** (one mesh, four under the kit top) | 4 × 300 + 84 | 6.62 tri/px for the table | 2.91 tri/px at Room | Table on turned legs, kit: 252 triangles; 1.57 | **The hybrid works as an assembly**: one small job gives a curved-leg table, and the legs read at Room and closer. But it costs 5× the turned table's triangles. A leg is about 18 px at Plan. |

**Coherence holds with the TRELLIS pieces in.** A wood pixel sits a median dE2000 of:
- 2.3 from oak (17 kinds, including the TRELLIS barrel, capstan and wheel);
- 3.1 from walnut (7, with the carved chair and the legs; it was 1.3 with kit walnut only);
- 2.8 from weathered (10, with the scrolled arbor);
- 2.1 from cream paint (the figurehead).

The re-map keeps each piece in its family.

**The level, old against new** (Plan 16 px/m):

| | piece triangles | tri/px | tri per earned px | Room tri/px | bytes/px | page |
|---|---|---|---|---|---|---|
| Greyboxes and the stand-in | 16,276 | 1.13 | 1.75 | 0.51 | 111 | 21,137 triangles, 7.5 MB |
| The seven meshes and the deckhand | 21,704 | 1.56 | 2.16 | 0.70 | 157 | 26,567 triangles, 10.4 MB |
| (the pottery, for scale) | 82,043 | 4.49 | 7.71 | 1.99 | 367 | 98,142 triangles, 13.5 MB |

**What it says:**
- **TRELLIS is worth its triangles where a recipe can't make the form:** the figurehead, the cabriole curve, the scrolls,
  and thin spokes that read.
- **It is a loss where a lathe or a board can:** the barrel and the capstan. It is no better or worse than the board
  chair at Plan, where the carving doesn't show.
- **Every TRELLIS piece here costs 1.5 to 8.5 triangles a pixel at Plan;** the kit pieces cost 0.2 to 2.
- **For the world:** use TRELLIS for ornaments and characters, under a budget set by the pixels they get (as these
  were); use recipes for everything else; re-map every wooden mesh to a species.

**Pictures:**
- `carpentry/shots/before-after/{turned,arbors,boat,workbenches}.png`: greyboxes on the left, meshes on the right, the
  deckhand in both;
- `carpentry/shots/before/`: the full "before" set;
- `carpentry/shots/hybrid-table-legs-quads-failed.png` and `hybrid-table-legs-lumps.png`;
- `carpentry/shots/ships-wheel-room-close-macro.png`.

## Round two: the halls

The user asked to "add a few halls to the carpentry zone, and designate some next-round experiments". Four halls now
stand along the boathouse's north wall, in one red wing under one roof, as the pottery's second wing stands. The
boathouse and the yard moved 6.1 m south to make room, and the site grew to 24 by 26 m.

Each hall is one experiment, with its pieces built the competing ways side by side and a card for each, carrying its
measured result. They read as part of the Square Deal yard:
- **The joinery hall:** plank walls.
- **The paint shop:** a concrete floor and pale walls, for judging paint.
- **The mould loft:** a pale board floor, as a shipyard's loft has for drawing lines out full size.
- **The carving shed.**

Doors run from the boathouse into the first two halls, from hall to hall, and out to the salvage yard from the last two.

All of it was free. The new meshes are lighter clean-ups and cuts of the seven meshes we already had, in background
Blender, one at a time. No new TRELLIS job is needed.

The numbers come from `evidence/efficiency/carpentry/comparisons.md` ("Round two"). The harness learned three things
for this round:
- **Cards:** it measures a card like a mesh.
- **The swap:** it counts only the triangles actually drawn at each zoom.
- **Pairs:** it sets **pairs** side by side: two builds of one piece, each drawn on its own, and the share of their
  pixels that differ visibly (dE 15), with the silhouette part apart. The pairs are pictured in
  `evidence/efficiency/carpentry/pairs.png`.

The pictures: `carpentry/shots/halls-<hall>-phone.png` (the page on a phone), `halls-<hall>.png` (close, 48 px/m),
`halls-<hall>-plan.png` (Plan, blown up 4×) and `halls-whole.png`.

### 1. The joinery hall: swap by zoom

**The question.** Does a piece that is cheap when zoomed out (Board and Plan) and full from Room in save triangles?
Does the swap show (a pop)?

**What was built.**
- **The engine:** an item may say `lod: "near"` or `"far"`. Two spare cutaway groups hold the halves, and the shader
  shows one of them by the zoom (`site.lod_from`, 24 px/m), so nothing is rebuilt.
- **The back row:** four pieces, always full.
- **The front row:** the same four, each a near and a far at one spot.
  - **Turned table:** `far()` in `carpentry/joinery.py` makes turnings into posts: 108 triangles, against 252.
  - **Barrel:** the same, a post: 60, against 176.
  - **Figurehead:** TRELLIS cleaned light, 200, against 806.
  - **Ship's wheel:** cleaned light with lumps, 240, against 898.

**The numbers** (Plan):

| | always full: tri/px | swapped: tri/px | the pop: near against far at Room (silhouette part) |
|---|---|---|---|
| Turned table | 1.58 | 0.59 | 45% (17%) |
| Barrel | 1.42 | 0.29 | 56% (30%) |
| Figurehead | 5.86 | 1.54 | 21% (6%) |
| Ship's wheel | 8.48 | 2.49 | 30% (6%) |

**The level:** 30,916 of its 33,048 triangles are drawn at Plan, and all of them from Room in.

**What failed first.** The quad clean-up has a floor. Asked for 100 to 220 triangles, the barrel and capstan came back
at their full sizes (310 and 428), and the figurehead, chair and arbor at about 390. "Lumps", which collapses to any
goal, hit every target. The reasons are in `cottage/pipeline.json`.

**The verdict.**
- **TRELLIS pieces swap well:** 3.4 to 3.8 times fewer triangles at Plan, and the silhouette moves only 6%. Most of
  the pop is the 64-pixel picture against the 128-pixel one.
- **Turnings swapped for posts pop visibly.** The barrel as a post earns 9% against its box, so it *is* a box: a 56%
  pop, 30% of it silhouette.

**What it means.**
- Every TRELLIS piece gets a far clean-up, with lumps at about a quarter of its triangles.
- A recipe's far version must keep its silhouette: fewer facets and rings, not a post. The far version should be the
  lathe at 6 sides and 3 rings, which is the next try.

### 2. The paint shop: flat cards from 3D pieces

**The question.** Does a TRELLIS piece baked into a flat card, lit by the room as the toons are, stand in for its mesh?
At which zooms? And at what memory cost?

**What was built.**
- **The bake:** `gallery/cottage-cards.js` with `scripts/cottage/bake_card.py`. The cleaned mesh, its wood first moved
  onto its species, is pictured from the game's fixed camera at every size the toons are pictured at (48, 32, 24, 16,
  12 and 8 px/m), from the four corners. For each pixel it keeps the colour most of its patch has and which way it
  faces. It is the toon sprites' own packed sheet, so the toon's Walker draws it: one quad, lit by the hour and the
  lamps.
- **The pieces:** the ship's wheel (thin spokes, the worst piece per pixel) and the figurehead (a figure, with a face).
  The wheel is also baked with two views, front and back, the other corners drawn as mirrors.
- **Two fixes, both found by the measurement:**
  - The toons' extra 12% of "own light" (so a toon is never lost in a dark corner) is now a uniform. It stays 0.12 for
    toons and is 0 for cards; it had made the cards brighter than the meshes beside them.
  - A card leaves out its baked one-pixel line and takes the page's line pass, as a mesh does. The baked line had put a
    ring of pixels outside the shape, and the card covered 37% more pixels than the mesh.

**The numbers** (Plan):

| | triangles | px | differs from the mesh: Plan, Room, Close (silhouette at Plan) | bytes a pixel |
|---|---|---|---|---|
| Ship's wheel, mesh | 898 | 106 | | 1,034 |
| Ship's wheel, card, 4 views | **2** | 106 | 34%, 37%, 24% (9%) | 1,489 |
| Ship's wheel, card, 2 views | **2** | 82 | 36%, 37%, 26% (9%) | 970 |
| Figurehead, mesh | 806 | 140 | | 650 |
| Figurehead, card, 4 views | **2** | 144 | **18%, 9%, 10%** (6%) | 1,514 |

The sheets are 0.15 MB (wheel), 0.08 MB (wheel, 2 views) and 0.21 MB (figurehead).

**The verdict.** A card is the cheapest thing we have measured: 2 triangles for the same pixels.
- **The figurehead's card is nearly the mesh** (9–18% of pixels differ, silhouette within 6%).
- **The wheel's differs more** (24–37%). Its spokes are where the bake's majority vote and the mesh's own rasterising
  disagree.
- **Memory is the cost:** the sheet holds every size, so 1.4 to 2.3 times the mesh's bytes per pixel. Two views halve
  it. Baking only the sizes a card is drawn at (Board and Plan, 12 and 16) would make it a few kilobytes.
- **Not tested:** cards can't be cut away by walls (they ignore the cutaway, as toons do), and a turned piece takes the
  nearest of its four corners.

**What it means.**
- **Cards are the far version for TRELLIS pieces:** halls 1 and 2 together. Mesh from Room in, card at Board and Plan,
  baked only at 12 and 16. That is about 2 triangles a piece where it is a hundred pixels.
- Keep the mesh up close, where its relighting, its outline and four exact views matter. The wheel's spokes are the
  case to watch.

### 3. The mould loft: TRELLIS for the shape, a recipe for the build

**The question.** Can a TRELLIS piece's shape be turned into a recipe automatically, so that TRELLIS becomes a shape
reference and never ships?

**What was built.**
- **Reading the shape:** `gallery/cottage-loft.js` reads the cleaned mesh back as 12 slices by height. For each slice
  it finds the middle, the median and outer radii, which way the outermost points lie, and the brightness of the
  picture.
- **Making the recipe:** `carpentry/loft.py` turns the slices into a recipe with no tuning per piece:
  - **rings:** one turned ring a slice, dropping the ones a straight line would give;
  - **off-centre rings:** a ring may stand off the axis, so a leg's bends are kept (the `turned` part takes `[r, t, dx, dz]`);
  - **bars:** two crossing boards where the outer radius stands far past the median;
  - **bands:** an iron ring wherever TRELLIS painted a dark band.
- **What it found:** in the barrel, 5 rings and 2 of its 4 hoops; in the capstan, 9 rings and its bars; in the
  cabriole leg, 10 off-centre rings.

**The numbers**, against TRELLIS's own mesh: the share of pixels that differ, with the silhouette part in brackets.

| | triangles | Plan tri/px | differs from TRELLIS at Room | silhouette |
|---|---|---|---|---|
| Barrel: TRELLIS | 310 | 1.77 | | |
| Barrel: lofted | **136** | **0.86** | 63% | **12%** |
| Barrel: hand recipe | 176 | 1.42 | 58% | 20% |
| Capstan: TRELLIS | 428 | 3.19 | | |
| Capstan: lofted | 200 | 1.56 | **40%** | **14%** |
| Capstan: hand recipe | 200 | 1.08 | 66% | 46% |
| Cabriole leg: TRELLIS | 300 | 15.8 | | |
| Cabriole leg: lofted | 116 | 6.19 | **44%** | **20%** |
| Leg: hand-turned | 56 | 7.0 | 72% | 64% |

**The verdict: it works.**
- The lofted recipe is TRELLIS's shape: silhouette within 12–20%, against 20–64% for the hand recipe.
- It costs 39–47% of TRELLIS's triangles, with no picture, and it draws in the shared wood, so it is coherent by
  construction.
- The colour difference that remains (40–63%) is the point: TRELLIS's paint against the shared species.
- The capstan is the telling case. The lofted one has TRELLIS's squat drum and stubby bars; the hand recipe has long
  thin bars of its own design.
- **Limits:**
  - The hoop detection found 2 of 4.
  - A lathe loft is for things that are round in plan; a figurehead or a carved back is not.
  - The leg is still 6 tri/px at Plan, because a leg is 19 pixels. It is what the far swap is for.

**What it means.** For round things (barrels, capstans, posts, legs, finials, spindles, bowls), one TRELLIS job
becomes a shape reference, `loft.py` writes the recipe, and only the recipe ships. Next: a bent-board loft
(slices along a curve) for a hull's sections and an arbor's arch.

### 4. The carving shed: recipe furniture, a TRELLIS ornament (my pick)

**The question.** Is TRELLIS worth its triangles if it is used only for the carved part?

**What was built.** `scripts/cottage/cut_ornament.py`, a background Blender script, cuts a cleaned mesh at a height and
keeps the part above, with its picture:
- **The carved chair:** its back cut off (288 triangles) and set on a recipe seat and legs (84).
- **The scrolled arbor:** its top board cut off (262) and set, twice, on recipe posts with pixel-card lattice (76).

Each stands beside the recipe-only and TRELLIS-only versions.

**The numbers** (Plan):

| | triangles | px | tri/px |
|---|---|---|---|
| Chair: recipe | 120 | 56 | 2.15 |
| Chair: TRELLIS carved | 576 | 128 | 4.50 |
| Chair: hybrid (recipe seat, TRELLIS back) | 372 | 67 | 5.57 |
| Arbor: recipe, pixel cards | 272 | 526 | 0.52 |
| Arbor: TRELLIS scrolled | 900 | 660 | 1.36 |
| Arbor: hybrid (recipe posts and cards, two TRELLIS tops) | 600 | 796 | **0.75** |

**The verdict.**
- **For the arbor, yes:** the scrolls at half TRELLIS's triangles per pixel, and a lattice you can see through.
- **For the chair, no:** the back is 33 pixels at Plan and costs 288 triangles (8.8 tri/px; a box gets only 47% of it
  wrong). The hybrid is worse than either whole chair.

**What it means.** An ornament is worth TRELLIS triangles only when it has the pixels. Roughly, it needs 150 pixels or
more at Plan: an arbor's top, a figurehead, a sign board; not a chair back. A smaller ornament should be painted onto
a recipe part, or baked into a card (hall 2).

### The level, before and after

| | piece triangles | drawn at Plan | Plan tri/px | Room tri/px | the page: triangles, memory, draws |
|---|---|---|---|---|---|
| Round one (boathouse and yard) | 21,704 | 21,704 | 1.56 | 0.70 | 26,567, 10.4 MB, 8 |
| Round two (and the four halls) | 33,048 | 30,916 | 1.62 | 0.77 | **44,615, 11.8 MB, 11** |

That is well inside the phone's budget (200,000 triangles, 70 MB, 40 draws), so the halls stay in one level. The halls
add 4 rooms, 36 pieces, 4 lamps, 3 card draws and 1.4 MB.

### How we build pieces from now on

1. **Round in plan** (barrels, capstans, legs, posts): draw the picture, run one TRELLIS job as a shape reference,
   loft the recipe, ship the recipe.
2. **Boxy:** a recipe, as before.
3. **Carved or a figure:** TRELLIS. Then a far version for Board and Plan:
   - a card baked at 12 and 16 px/m, or
   - a lumps clean-up at a quarter of the triangles.
4. **An ornament** on a recipe piece only when it has about 150 pixels at Plan. Otherwise paint it on.
5. **Every far version keeps its silhouette.** The pop measure says more than 15% silhouette change shows.

### Next-round candidates

1. **Cards as the far version, baked only at the sizes drawn** (12 and 16). This joins halls 1 and 2: memory per card
   of a few kilobytes, and 2 triangles at Plan for every TRELLIS piece.
2. **Far recipes that keep the silhouette:** the lathe at 6 sides and 3 rings in place of a post. Measure the pop
   against today's 56%.
3. **A bent-board loft:** a hull's sections and an arbor's arch read from a TRELLIS mesh as ribs and planks. This is
   the boat on stocks against a TRELLIS hull. It needs one paid job: the Codex picture of "a half-built rowing-boat
   hull" (grey ground), at about $0.04, run as `python3 scripts/cottage/meshes.py trellis --env <.env> carp-hull`
   after `pieces.py` adds it, with the cap raised by 1. Not drawn this round.
4. **Hoops and bands by colour along the loft,** so all four of the barrel's are found. Also a "paint follows the slice"
   pass for other painted bands: a capstan's whelps, a post's stripes.
5. **A card's relighting at dusk and its cutaway.** Cards ignore the cutaway today, as toons do. Measure a card in a
   room with walls.
6. **The figurehead at the bow facing the camera,** and the pirate's sprite used with `pace_m_s` in other levels.

## Proposed canon (for the director's OK; `canon/CANON.md` is not edited)

- **The Square Deal boathouse.** The pirate's carpentry studio is the Square Deal Construction Company's workshop: the
  place where its jobs are cut and fitted. It is a barn-red boathouse.
- **Where it stands.** On the shore path between Theodore's grass and the cove where the Niantic will lie. Every board
  for the bunkhouse came through its doors, and it is on the way to the ship he wants.
- **Its name.** He calls it "the yard", as in a shipyard. Roosevelt calls it "the Company's shop". The sign over the
  doors says nothing (no lettering): it is a painted anchor.
- **The boat on stocks** is his: half-planked, never quite finished. He works on it whenever a Company job leaves him an
  afternoon.
- **The lumber rack is sorted by species** because he salvages everything. Pine, oak and walnut are bought, the grey is
  from old hulls and crates, and the navy boards are offcuts of his own paint.
- **The sample yard** is where Square Deal clients choose how a thing is built ("one bench, five ways"). It is the
  natural home of a building mechanic.

## Open questions

1. **Is pixel grain the default look?** The numbers can't choose between flat and grain at Plan. From Room in, grain
   reads as wood and flat as paint. A director's eye is needed on `carpentry/shots/looks/`.
2. **A level of detail for turned parts.** Should they swap to a box at Plan? This is the same question as a TRELLIS
   piece's Plan bake. The harness says yes for anything under about 50 pixels.
3. **Should the re-map be extended to the shared catalogue's wooden TRELLIS pieces** (workbench, benches, tables,
   shelves) across every level? It is one `species` field each, and it would fix Santa's wood coherence for free.
4. **Sprites for props.** They are worth building for pieces seen at one zoom only (the yard's far set dressing). Not
   for anything the camera comes close to.
5. **A pace for every toon?** `pace_m_s` lets a toon walk at their own sheet's speed. Santa and the stand-in still use
   the shared 1.7 m/s.
6. **Should the capstan and barrel meshes be dropped from the world catalogue?** They lose to their recipes, and the
   recipes should be the ones used. They stay in the yard as the control.
7. **The figurehead faces sideways at the bow** from the south views. Should she be turned to face the camera, or is
   the bow's direction right?
