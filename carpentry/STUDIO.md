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

## Round three: the boat

The user's brief: "try the next round. Let's pick a suitable project that relies on performant rendering to look
right." The project: **the pirate's boat, built in full on the slipway.**
- **What it is:** a small sloop, 8 m on deck, half-built on purpose. The bow end is planked, painted his navy,
  oxblood and cream, decked, and the mast stepped; the stern end is open framing.
- **Why it suits the brief:** it has hundreds of parts, thin rigging, long curves, and it is seen at every zoom from
  Board to Macro. It only looks right if it is drawn efficiently.

**Where it stands.** A slipway east of the yard; the site grew to 36 by 26 m. Around the boat: staging along both
sides, a cradle with shores, a steam box, a lumber stack, sawhorses, crates and rope, two lamps, and three rigging test
stands. The workshop's greybox boat-on-stocks is gone; sawhorses with rib stock stand in its place.

**The pirate's day** ends at the boat. After the yard come three stops there:
- **steaming a plank in the steam box** (5:24 pm);
- **hanging a strake from beside the staging** (6:30 pm);
- **sitting by the boat at dusk** (7:24 pm), in place of the arbors.

Every walk arrives within its stop, at his own 1.08 m/s. The longest, from the yard round the nets to the steam box
(29 m), takes 82% of its stop.

**How it is built.** All of it is free: `carpentry/boat.py` writes the recipes, and no TRELLIS job was run. The
techniques, part by part, and why each:

| Part | Technique | Why |
|---|---|---|
| Hull | A **lines plan in code** (a half-breadth and a depth at each of 17 stations, and a section shape between keel and sheer). Each strake is a `strip`, a skin through its two edges at every station, so it is bent planking that needs no bending. The keel and stem are one `sweep`; the transom is a strip. | A long curve as few, large quads. The painted forward half draws only from the paint ramps and the raw aft half from oak, so the colour is coherent by construction. |
| Frames | Each rib is a `sweep` along its section, from sheer to keel to sheer. Inwales and deck beams are added for the open half. | The ribs are the picture of a boat being built; they show through the open end. |
| Deck | `strip` planks between the sheer lines, a hatch, a toerail. | |
| Mast, boom, bowsprit | `turned`, with a **far version that keeps the outline** (candidate 2): 5 sides, and only the rings that make its outline. | Round two's posts popped. |
| Shrouds and ratlines | **One lattice card a side**, 2 triangles. The card takes any four corners (chainplates up to the masthead) and a second spacing for the ratlines. The ratlines are never under a pixel, and they dither where they would be, **the dither now held by the piece, not the screen**. | A web of 2 shrouds and 6 ratlines for 2 triangles. |
| Stays, halyards, topping lift | **Lines** (gl.LINES, a new `line` part in its own batch): one screen pixel at every zoom, no triangles. | Thin things are never lost and never thick. |
| Figurehead, ship's wheel | Mesh near; **a card baked only at the far sizes** (16, 12, 10, 8 and 6 px/m) far (candidate 1). | A few kilobytes of picture where she is a dozen pixels. |
| Capstan, barrels | **Lofted from TRELLIS** (round two's mould loft). The barrel is now lofted at 24 slices, its **hoops found by colour**, all 4 of them (candidate 4). Near: the lofted recipe; far: 5 sides, its outline. | TRELLIS as a shape reference only. |
| Cradle, staging, steam box, lumber | Boards, a few turned and swept parts. | |

The rigging was also built three ways on test stands (thin boxes; a card and a line; all lines), and cards were
measured at dusk (candidate 5).

**The engine (additive):**
- `strip`, `sweep` and `line` parts in `gallery/cottage-wood.js`, with the ropes as one more draw;
- lattice cards with given corners and two spacings;
- the dither held by the piece;
- a far kind seeded like its near one (`seed_as`), so a swap keeps its board tones.

**The harness:**
- **crawl:** the camera moved one game pixel, and the share of a piece's pixels that change beyond moving with it;
- **`--dusk`** and **`--dither-screen`** runs;
- line segments counted.

### The numbers

From `evidence/efficiency/carpentry/comparisons.md` ("Round three"), averaged over the four views.

**Part by part** (Plan, 16 px/m):

| Part | triangles | px | tri/px | a box gets wrong |
|---|---|---|---|---|
| Hull | 506 | 1,133 | **0.45** | 98% |
| Frames | 744 | 568 | 1.31 | 97% |
| Deck | 240 | 566 | 0.42 | 69% |
| Mast, boom, bowsprit (far) | 82 | 299 | 0.27 | 96% |
| Shrouds and ratlines (cards) | **4** | 240 | **0.017** | 98% |
| Stays and halyards (lines) | **0** (6 segments) | 417 | 0 | 98% |
| Figurehead (far card) | 2 | 123 | 0.016 | 76% |
| Ship's wheel (far card) | 2 | 80 | 0.025 | 78% |
| Capstan (far) | 72 | 108 | 0.67 | 84% |
| Barrel (far), each of 2 | 68 | 104 | 0.65 | 84% |
| Cradle and shores | 108 | 270 | 0.40 | 48% |
| Staging | 168 | 1,053 | 0.16 | 94% |
| Steam box | 136 | 524 | 0.26 | 67% |
| Lumber stack | 216 | 474 | 0.46 | 47% |

The near parts, at Room: mast 144 triangles (0.17 tri/px), figurehead mesh 806 (2.98), wheel mesh 898 (5.0),
capstan 200 (0.81), barrel 196 (0.70).

**The whole project** (33 pieces: the boat, its fittings, staging, steam box, lumber, lamps and test stands):

| Zoom | triangles drawn | px | tri/px |
|---|---|---|---|
| Board (8) | 4,362 | 2,004 | 2.18 |
| **Plan (16)** | **4,362** | 7,569 | **0.58** |
| Room (24) | 6,508 | 16,692 | 0.39 |
| Close (48) | 6,508 | 65,260 | 0.10 |
| Macro (96) | 6,508 | 259,448 | 0.025 |

**Against the targets:**
- **Under about 15k triangles drawn at Plan:** 4,362. ✓
- **The boat's tri/px at Plan clearly under the TRELLIS pieces':** 0.58, against 1.5 to 8.5 for the TRELLIS pieces at
  Plan. ✓ (The near meshes come in only from Room.)
- **The page:** 50,609 triangles of 200,000, 12.4 MB of 70, 12 draws of 40. "Comfortable on a mid- to low-range
  phone." ✓ One level; no split needed.

| The level | page triangles | memory | draws | Plan tri/px | triangles drawn at Plan |
|---|---|---|---|---|---|
| Round two (the halls) | 44,615 | 11.8 MB | 11 | 1.62 | 30,916 |
| Round three (and the boat) | 50,609 | 12.4 MB | 12 | 1.28 | 33,326 |

**The rigging, three ways.** Rope pixels kept, against all-lines as 100% (the test stands' own masts and bases are
taken out):

| | Board (8) | Plan (16) | triangles for the ropes |
|---|---|---|---|
| Thin boxes | 38% | 65% | about 108 |
| Card web and a line | 73% | 88% | 2 and 1 segment |
| All lines | 100% | 100% | 0 (9 segments) |

None crawls: the camera moves in whole pixels, so geometry moves with it. Thin boxes lose most of the rope where it is
under a pixel. Lines keep all of it, and the card keeps nearly all for 2 triangles.

**Crawl:** the old screen-held dither against the new piece-held one, at Board and Plan:
- the boat's shroud web: 100% → 0%;
- the rope net: 70–83% → 0%;
- the arbor's lattice: 39–55% → 0%.

Before this round, every lattice card in the level crawled when the camera panned at Board and Plan.

**The swaps** (candidate 2): near against far, the share of pixels that differ, with the silhouette part in brackets.

| Piece | Plan | Room |
|---|---|---|
| Mast (5 sides) | 32% (12%) | 30% (12%) |
| Capstan (5 sides) | 27% (7%) | 27% (7%) |
| Barrel (5 sides) | 54% (20%) | 55% (18%) |
| Round two's barrel as a post, for comparison | 64% (34%) | 56% (30%) |
| Figurehead, far card | 25% (8%) | 29% (11%) |
| Ship's wheel, far card | 41% (16%) | 44% (14%) |

**Cards baked at the far sizes only** (candidate 1): 0.04 MB (figurehead) and 0.03 MB (wheel), against 0.21 and 0.15
MB for every size: 5 times less.

**Cards at dusk** (candidate 5): a card against its mesh, the share of pixels that differ, by day and at dusk.

| | Plan: day, dusk | Room: day, dusk |
|---|---|---|
| Paint shop wheel | 34%, 12% | 37%, 13% |
| Paint shop figurehead | 18%, 35% | 9%, 33% |
| Boat figurehead, far card | 25%, 14% | 29%, 17% |
| Boat wheel, far card | 41%, 33% | 44%, 35% |

The figurehead's card drifts from its mesh under lamplight: a pale piece's baked facing matters more when a lamp
picks it out. The paint shop's cards stand inside a room with walls, and the cutaway behaves.

**Shimmer:** the layering sweep (`just cottage-check`) takes the place at every view, cutaway and hour, with the boat
and its lines. 84 pictures of the place, **0.00% shimmer typically, 0.01% at worst**. The pirate is seen at every stop from both south corners, 85–100%.

**Coherence:** the boat's raw wood sits in the oak group (29 kinds), a median dE2000 1.8 from the oak ramp; the deck,
mast and staging in pine (1.6). Its painted strakes draw only from the paint rows (navy, oxblood, cream), by
construction.

**Pictures,** all in `carpentry/shots/`:
- `boat-board.png`, `boat-plan.png`, `boat-room.png`, `boat-close.png`, `boat-detail.png`, `boat-macro.png`: every zoom.
- `boat-phone.png`: the page on a phone.
- `boat-close-stern.png`, `boat-close-ribs.png`, `boat-close-bow.png`, `boat-close-masthead.png`: close up.
- `boat-dusk.png` and `boat-turn.png`: the four views.

### What failed

1. **Far frames.** Every other rib moved 67% of the open framing's see-through outline. Every rib at three points a
   side still moved 37–43%, to save 256 triangles. The frames are not swapped; they are drawn whole at every zoom (the
   run is kept in `evidence/efficiency/carpentry-frames-far/`). **See-through structure doesn't take a light version.**
2. **A card at a non-quarter turn.** The wheel stood at 300°, 30° off the nearest baked corner, and its card's
   silhouette was 37% off the mesh's. At a quarter turn it is 16%. Cards need quarter turns, or more corners baked.
3. **Far versions seeded apart.** The capstan's far boards took different tones from its near ones: a 67% colour pop.
   Now a far kind seeds as its near one (27%).
4. **The far barrel still pops** (54%, 20% silhouette), over the 15% rule. Its four hoop rings at 5 sides change more
   than the drum does. It is better than round two's post (64%, 34%) but not good enough; the next try is 8 sides or a
   card.
5. **Board is heavy for the whole level.** The site grew to 36 m, so Board is 8 px/m, and the whole level draws 4.9
   triangles a pixel there. The boat itself is 2.2. Board needs its own far versions, or a level card.
6. **The first day order made two walks longer than their stops:** the lathe to the steam box was 36 m, and the
   slipway back to the arbors 31 m, round the nets. The day was reordered (the yard before the boat) and now ends at the
   boat. The yard is still a long walk from the slipway; a path past the nets would shorten it.
7. **The hull picture** for the optional job came out blunt: a round, bathtub-like bow, finer than nothing but coarser
   than the code's lines. Its lofted stations would likely make the hull fuller.

### The paid step: optional, not run

The boat is built without it. One TRELLIS job would give a hull shape reference, for `loft.py --hull` to read stations
from. That path is tested on the sleigh's mesh: 17 stations, in proportion. The Codex picture is drawn
(`carpentry/prompts/carp-hull.txt`, `cottage/pictures/small/carp-hull.jpg`, on a grey ground), and the cap is raised by
1, to 171. `meshes.py plan`: **1 job, about 5 minutes of an RTX 4090, about $0.09** (a cold start; the brief's $0.04
assumed a warm worker).

```
cd /Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude/.claude/worktrees/agent-a10a82bbe600a78eb
python3 scripts/cottage/meshes.py trellis --env /Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude/.env carp-hull
just cottage-clean carp-hull
python3 carpentry/loft.py --hull carp-hull        # writes carpentry/boat-lines.json; carpentry/boat.py then lofts from it
python3 carpentry/joinery.py && just carpentry 8074
```

To go back to the code's lines, delete `carpentry/boat-lines.json`.

### What it means for dense places

The Niantic, the campground and a market can all be built this way.

1. **Thin things are lines:** stays, guy ropes, string lights, bunting cords, washing lines. No triangles, present at
   every zoom, never crawling. A market's awning cords and the campground's tent guys are free.
2. **Webs and lattices are pixel cards with the dither held by the piece:** ratlines, nets, fences, trellis and stall
   lattices. Two triangles each, and they don't crawl.
3. **Shells are strips and sweeps through a lines plan in code:** hulls, tents, awnings, barrels, a bandstand roof.
   TRELLIS only as a shape reference (the loft), and the colour from the shared ramps. The Niantic's hull is this
   boat's `boat.py` at three times the size, beached.
4. **Fittings swap by zoom:**
   - a carved or figure piece is a mesh near, a card baked at the far sizes far, at a quarter turn;
   - a turned piece is the lathe near and fewer facets far (6–8 sides for small ones);
   - each far version is seeded as its near one.
5. **Don't swap see-through structure** (frames, scaffolds, staging). It is cheap per pixel anyway: the staging is
   0.16 tri/px at Plan.
6. **Budget:** the whole boat project is about 4,400 triangles at Plan and 6,500 up close. Ten such set pieces (a
   market of stalls, the Niantic and its cove) fit a phone's 200,000 several times over. The draws stay few, because
   every recipe piece is in the one wood batch and the ropes are one more.

### Next-round candidates

1. **Board's own far versions:** a whole-building card, or the halls as one card at Board, where the level is 4.9
   tri/px.
2. **Small turnings far at 6–8 sides,** or a card: the barrel's 54% pop.
3. **Sails and flags:** canvas strips with a wind curve, the same `strip` part. Then the boat afloat.
4. **The Niantic's hull:** this lines plan at three times the size, beached in the cove, its saloon inside: the place
   with an inside and an outside.
5. **Ropes at Macro:** a line is always 1 pixel, and at 96 px/m a rope is 2–3. Draw it as a thin sweep from Detail in
   (a swap).
6. **Run the hull job** and set the lofted lines beside the code's, measured.

## Round four: the street

The user's brief: "let's do a boardwalk street, plus the troll's tea shop."

**The page:** `http://localhost:8075/#/cottage/street`. **The level:** `cottage/levels/street.json`. **Made by:** `just street
8075`. Two line-ups sit beside it in the sidebar's Pieces group: `street-walks-pieces` (the boardwalks) and `street-pieces`
(the false fronts, the cups and pots).

### What was built

**The street.** It runs 40 m east to west.
- Boardwalks on both sides, half a metre up on stumps, with a fascia board along the street edge.
- A muddy street between them, with two wheel ruts.
- Steps down at the tea shop's door, and a plank crossing over the mud to the far side.
- The north side faces the camera's south corners. From west to east: the general store, the tea shop, a small gap with
  the troll's woodpile, the hardware store and the boot shop. Each is a false front with a striped awning on posts.
- Hitching rails and a water trough at the street's edge, a bench or two, barrels and crates, four street lamps.
- The south side is the pirate's work. The walk is laid most of the way, but its last ten metres are only joists, with the
  decking stacked beside them. Behind it, the next shop front is framed and not yet boarded. Its sign leans against the
  sill: SQUARE DEAL CO.

**The troll's tea shop** is a real room, so the cutaway takes its front wall and its false front away and the inside shows.
Everything in it is in rows. He is fussy.
- A counter at a troll's height, 1.05 m, with sage-painted boards and a walnut top. On it: the bread (a round loaf cut,
  three slices, a knife, on its board), a basket of loaves, six tea caddies in a row, and a tray of twelve cups.
- Teapot shelves behind him: twelve pots on three tiers, sorted by glaze.
- A cup rack: sixteen cups on hooks in two rows, and a shelf of saucers.
- An iron stove with its pipe, and on it the copper kettle. The stove's fire is a light, so the room glows at dusk.
- A troll-sized table (a metre high) and bench, with his cup and two guests' and a pot.
- Three small tables for small guests, a stool each side, and cups and pots set out on each.
- A long window seat under the sunny south window, with a mustard cushion and two pillows. It is the lizardkin's.
- Outside, the sunny end of the porch: the lizardkin's bench, and a menu board that says TEA and BREAD.
- Two pendant lamps.

**The cast.**
- **The pirate** walks a day on the street with his own deckhand sprite. He carries planks from the stack, lays decking on
  the south walk, frames the next shop front, mends a hitching rail, takes tea at the troll's counter and sits out on the
  boardwalk at dusk.
- **The troll and the lizardkin** are block stand-ins built from the recipe parts. Their sprites are a paid step (below).

**How it is built.** Every piece is a recipe in the one wood batch, or a picture on one quad. No TRELLIS job was run.
- **Signs and painted fronts** are a new `picture` part (`carpentry/paint.py`). A picture is not one image scaled. It is drawn
  again at each size the camera rests at (8, 12, 16, 24, 32 and 48 px/m; 64 and 96 are 32 and 48 doubled). Each is drawn
  at 0.707 of a texel a metre across and 0.866 up for each pixel a metre, because that is how a wall square to the site is
  seen from the camera's corner. So one texel is one screen pixel, and the lettering stays whole.
  - The lettering is a 5 by 7 font where the sign is 9 texels tall, 3 by 5 where it is 6, and a row of marks where it is
    smaller. That is what a pixel artist draws for a sign too far off to read.
  - All ten pictures are one sheet: 1024 by 443, 1.8 MB on the graphics card, 16 KB to fetch.
- **Decks planked in paint.** A board can say `seams`. Its top is one long board, with the seams drawn across it by the
  shader (see question 2).
- **Cards for clusters.** The cups and pots are swapped by zoom. From 32 px/m in they are recipes. Further out they are cards
  baked from the recipe itself (`bake_card.py --recipe`, new), at 24, 16, 12 and 8 px/m.
- **Reused:** the barrel, crate, bench, sawhorse, plank and lumber stack recipes from rounds one and three; the catalogue's
  trees, shrub, fern and woodpile; the pirate's sprite.
- **New materials** in `cottage/wood.json` (not wood, so they stay out of the coherence score): copper, china in four
  glazes, bread, water, cloth, and the stand-ins' colours.

### Question 1: does a plank recipe's cost grow with plank count or with size?

Both predictions hold. From `evidence/efficiency/street-walks-pieces/`. Every deck stands on the same stumps; only the deck
changes.

| Deck | 5 m | 10 m | 20 m | 40 m |
|---|---|---|---|---|
| A board a plank: triangles | 516 | 996 | 1,908 | 3,756 |
| tri/px at Board (8) | 1.01 | 1.03 | 1.00 | 1.02 |
| tri/px at Plan (16) | 0.255 | 0.255 | 0.250 | 0.249 |
| tri/px at Room (24) | 0.113 | 0.113 | 0.111 | 0.111 |
| One board planked in paint: triangles | 132 | 204 | 324 | 564 |
| tri/px at Board (8) | 0.26 | 0.21 | 0.17 | 0.15 |
| tri/px at Plan (16) | 0.065 | 0.052 | 0.042 | 0.037 |
| tri/px at Room (24) | 0.029 | 0.023 | 0.019 | 0.017 |

- **Real plank widths grow 1:1 with pixels.** A board a plank costs the same per pixel at every length: about 1 triangle a
  pixel at Board, 0.25 at Plan, 0.11 at Room. Twice the length is twice the planks.
- **One deck board gets cheaper per pixel the longer it runs.** The deck itself is 12 triangles at any length. What grows
  is the stumps (a pair every 2 m), so a 40 m walk is 0.15 tri/px at Board and 0.037 at Plan.
- Wider planks (0.3 m) halve the cost of separate boards, and it still grows with length.
- **Is one board with painted plank lines enough?** Yes, at every zoom. The deck is flat, so separate boards add no shape.
  They only add gaps, and at 8 to 16 px/m those gaps are the moire in question 2. Even at Close (48) the real gaps show
  unevenly (spacing cv 0.71), where the painted seams are even (0.05). Separate boards are worth it only where the ends of
  the planks show: a broken edge, an unfinished stretch. The street does that with real joists.

### Question 2: shimmer and moire on long parallel plank runs

From `carpentry/street_measure.py` (`evidence/efficiency/street-planks/`). The middle of a 20 m walk, every row read.
- **shown:** of the seams that are really there (one every 0.15 m), the share that show as a dark run.
- **cv:** how uneven the gaps between them are (0 is as even as a ruler).
- **flicker:** while the zoom glides from 16 to 24 in half pixels, how far `shown` jumps from step to step.

| Deck | Board 8: shown, cv | Plan 16: shown, cv | Room 24: shown, cv | Close 48: shown, cv | glide: mean jump, largest |
|---|---|---|---|---|---|
| A board a plank, real 12 mm gaps | 0.04 | 0.10 | 0.49, 0.71 | 0.87, 0.71 | 0.12, 0.48 |
| One board, every seam painted true | 0.14 | 0.31, 0.43 | 0.36, 1.04 | 0.89, 0.34 | 0.12, 0.56 |
| One board, seams by the round-four rule | 0.27, 0.07 | 0.54, 0.07 | 0.56, 0.14 | 1.05, 0.05 | **0.010, 0.04** |

- **Panning one pixel:** no deck crawls at any zoom (0.000). The camera moves in whole pixels, so anything held by the piece
  moves with it.
- **The moire is real, and it is in the stills and the glides.** Real gaps at Plan show as one in ten, at random. At Room
  they show one in two, unevenly (cv 0.71). While the zoom glides, the share that shows jumps by up to 0.48 from one half
  pixel to the next: the deck shimmers. Painting each seam at its true width does the same.
- **The fix (the rule).** A seam is drawn as a 2:1 line, two pixels a row, never closer than 6 pixels along a row. Where
  they would be closer, only every second, third or fourth is drawn, and the planks between share one tone. A deck at Plan
  shows every second seam, evenly (cv 0.07). The glide barely moves (0.01). From Close in, every seam shows.
- Pictures: `carpentry/shots/street-planks-before-after.png` (real boards left, the rule right; Plan above, Room below) and
  `evidence/efficiency/street-planks/moire.png` (all four decks at all six sizes).

### Question 3: false fronts as cards

The general store and the hardware store, each front built two ways (`street-pieces`).

| | triangles | Plan px | Plan tri/px | memory |
|---|---|---|---|---|
| General store front, boards (weatherboards, trim, cornice, door, windows; the sign a picture) | 614 | 4,649 | 0.132 | about 0.07 MB of geometry |
| The same, one painted card | **2** | 4,414 | 0.000 | about 0.4 MB of picture, all six sizes |
| The whole shop, boards front | 734 | 11,109 | 0.066 | |
| The whole shop, card front | 122 | 10,295 | 0.012 | |

**What it saves.** About 600 triangles a front: a whole shop drops from 734 to 122. The street's three side shops are cards:
1,800 triangles saved.

**Where it breaks.** The share of pixels that differ from the boards front, silhouette part in brackets (Plan, Room, Close):

| View | Store front | Hardware front | Whole store |
|---|---|---|---|
| 0, south-east | 39%, 39%, 37% (3-4%) | 39-40% (2-6%) | 26-28% (2%) |
| 1, south-west | 36-38% (3-4%) | 41-42% (4-5%) | 26-28% (1-2%) |
| 2, north-west | 72-74% (4-6%) | 95-98% (5-7%) | 9-12% (2-3%) |
| 3, north-east | 73-74% (5-6%) | 96-97% (4-6%) | 9-11% (2-3%) |

- **The corners don't break it.** The silhouette never moves more than 7%, from any corner. The camera stands at 45
  degrees, so a front square to the site is never seen edge on.
- **From the south, about 40% of its pixels differ, and it is the relief.** The boards front has a cornice that stands out
  20 cm with a walnut cap, laps that catch the light, a sill, a door frame. The card paints them flat. You see it most at
  Close and Macro, where the cornice's depth and its shadow are many pixels (`evidence/efficiency/street-pieces/pairs.png`).
- **From the north, a lone card is its plain back** (72-98% differ). On a shop it hardly matters: the body hides the back
  of the front, and only 9-12% differ.
- **It costs memory, not triangles.** A painted front is about 0.4 MB on the graphics card at all six sizes. Its boards are
  about a sixth of that. The whole sheet of ten pictures is 1.8 MB.
- **Verdict:** cards for the fronts across the street and down it. Boards for a front the camera comes close to, like the
  tea shop's.

### Question 4: many small repeated things

| One piece | triangles | Plan (16): px, tri/px | Room (24) | Close (48) | Macro (96) |
|---|---|---|---|---|---|
| A teacup on its saucer | 60 | 1, 48 | 3, 20 | 10, 6.2 | 46, 1.3 |
| A teapot | 148 | 7, 21 | 15, 9.7 | 62, 2.4 | 249, 0.59 |
| Tray of 12 cups, the recipe | 732 | 25, 29 | 54, 13.6 | 220, 3.3 | 872, 0.84 |
| Tray of 12, 4 sides and no saucers | 492 | 25, 20 | 53, 9.3 | 215, 2.3 | 865, 0.57 |
| Tray of 12, a block a cup (far recipe) | 156 | 25, 6.1 | 54, 2.9 | 217, 0.72 | 873, 0.18 |
| **Tray of 12, a card baked from the recipe** | **2** | 23, 0.09 | 49, 0.04 | 234, 0.01 | |

- **A cup costs 60 triangles for one pixel at Plan.** It is the worst piece in the round, and there are about 60 of them.
  A cup is only worth its triangles from about Macro in.
- **A cluster card wins by far at Board, Plan and Room.** Two triangles against 732, with the same pixels. Fewer facets do
  little (492 is still 20 a pixel), and a block a cup is still 6 a pixel at Plan.
- **The swap.** In the street every cluster (the teapot shelves, the cup rack, the tray, the four table sets) is its recipe
  from 32 px/m in and its card further out. At Board, Plan and Room the street draws 11,096 triangles, not 15,794.
- **What the card costs:** a draw each (seven, so 15 draws at Board to Room against 8 from Close in), and 0.01 to 0.2 MB of
  picture each.
- **The pair measure can't judge things this small.** Card against recipe differs 46-75% of pixels, but a cup is one to three
  pixels, so a single pixel of placement is most of it. By eye they are the same (`evidence/efficiency/street/pairs.png`).

### Question 5: the whole street against the phone's budget

| | Board (8) | Plan (16) | Room (24) | Close (48) | Macro (96) |
|---|---|---|---|---|---|
| Triangles drawn (pieces) | 11,096 | 11,096 | 11,096 | 15,794 | 15,794 |
| Piece pixels | 18,246 | 72,951 | 164,092 | 658,170 | 2,631,159 |
| tri/px | 0.61 | **0.152** | 0.068 | 0.024 | 0.006 |

The ground, walls and roofs are 6,320 more.

**The page on a phone:** 22,532 triangles of 200,000, 12.3 MB of 70, 8 draws of 40 (15 at Board to Room, with the cards).
It takes 1.2 ms a frame at the median and 3.3 ms at worst, here. It reads "Comfortable on a mid- to low-range phone."

Against round three: the boat project was 4,362 triangles at Plan and 0.58 tri/px. The whole street, with sixty cups, is
11,096 and 0.15. It is under the healthy 0.25 from Plan in, and the boat was not.

**Part by part, at Plan** (the full table is in `evidence/efficiency/carpentry/comparisons.md`, round four):

| Piece | triangles | Plan: px, tri/px |
|---|---|---|
| South boardwalk, 39 m, with its open stretch | 840 | 13,592, 0.062 |
| North boardwalk, 39 m | 684 | 7,478, 0.091 |
| Each shop, card front | 122 | 9,216 to 11,818, 0.01 |
| Each awning | 168 to 192 | 1,165 to 1,370, 0.14 |
| Tea shop's false front, boards | 196 | 1,924, 0.10 |
| Counter | 312 | 639, 0.49 |
| Framed shop front | 266 | 2,099, 0.13 |
| Troll stand-in | 238 | 496, 0.48 |
| Teapot shelves, cup rack (as cards) | 2 each | 464 and 426, 0.00 |
| Catalogue trees (TRELLIS meshes) | 592 to 699 | 922 to 2,325, 0.27 to 0.76 |
| Woodpile, fern, shrub (TRELLIS meshes) | 499 to 598 | 24 to 125, 4.5 to 25 |

The worst pieces per pixel are the small TRELLIS meshes from the catalogue (the fern is 25 triangles a pixel at Plan) and
the small recipes on the counter: the kettle (11), the bread (8.4) and the caddies (6). They are a few dozen pixels each.

**The checks:**
- `node scripts/cottage/test_level.mjs street` passes.
- The layering sweep: 60 pictures of the street, 0.00% shimmer typically, 0.01% at worst. The pirate is seen at every stop
  from both south corners: 54 to 100%. He is least seen framing the shop front, which is right: he is behind its studs.
- `just cottage-check`, `viewer-check` and `variants-check` pass with the street and its two line-ups added.

### Pictures

All in `carpentry/shots/`:
- `street-board.png`, `street-board-cutaway.png`, `street-plan.png`, `street-plan-cutaway.png`, `street-room.png`,
  `street-room-cutaway.png`: the street at Board, Plan and Room, roofs on and cut away.
- `street-tea-inside.png` (Close), `street-tea-counter.png`, `street-tea-tables.png` (Detail), `street-bread.png`,
  `street-kettle.png` (Macro): the tea shop inside.
- `street-porch.png`, `street-fronts.png`, `street-south-lot.png`.
- `street-dusk.png` and `street-dusk-roof.png`: the lamps, the windows and the stove's glow.
- `street-turn.png`: the four views.
- `street-phone.png`, `street-phone-street.png`: the page on a phone. `street-reading.json`: its budget reading.
- `street-planks-before-after.png`: the moire fix.

### The figures

**The free try.** The troll's and the lizardkin's runs already have rigged, walking low-poly profiles. They baked to sprites
for free with `bake_sprites.py`. Both fail the what-translates rules:
- each sheet is six muddy olive-browns within a few shades of each other (the troll `#2e2920` to `#433c24`);
- neither face is lighter than the body: the troll is a dark lump with no face, the lizardkin a dark armoured warrior;
- the armour, rocks and stitching never survive.

They are kept as evidence in `evidence/street/sprites-from-runs/`, pictured beside the pirate in
`evidence/street/figures-from-runs-close.png` and `-plan.png`. The block stand-ins read better than they do.

**The pictures are drawn (free)** with `scripts/cottage/draw.py`, on a mid-grey ground, in the cast's clay finish:
- `troll-sheet`: a soft sage troll with a small head sunk between huge shoulders. His face is a pale cream-green, the
  lightest thing on him. He wears a deep teal bib apron with a cream pocket and brown shorts.
- `lizardkin-sheet`: a bright leaf-green lizardkin with a butter-yellow face, throat and belly, a terracotta tunic, a
  mustard belt and crest. No armour.

The prompts are in `evidence/cottage/prompts/`. The pictures are `cottage/pictures/troll-sheet.png` and
`lizardkin-sheet.png` (kept out of git as the others are), with small copies in `cottage/pictures/small/`.

**The paid step: not run.** `meshes.py plan troll-sheet lizardkin-sheet`: 2 jobs, about 7 minutes of an RTX 4090, about
$0.12. The cap is 171 with 170 used, so it must go up by 1, to 172. That is the user's call; this round did not change it.

```
cd /Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude/.claude/worktrees/agent-a55c8a16444c70783
# first raise CAP in scripts/cottage/meshes.py from 171 to 172
python3 scripts/cottage/meshes.py plan troll-sheet lizardkin-sheet
python3 scripts/cottage/meshes.py trellis --env /Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude/.env troll-sheet lizardkin-sheet
just cottage-figure troll 2.5 1 8075
just cottage-figure lizardkin 1.9 1 8075
python3 carpentry/make_street.py
```

`make_street.py` has the hook. Once `cottage/sprites/troll.json` exists, the troll walks his own day: he pours tea at the
counter, wipes the tables in order, minds the kettle, and sits at his own table at dusk. The lizardkin suns on the porch
bench, carries the bread to the tables, and takes the window seat for the last of the sun. Their stand-ins leave the
level. (Tested with a borrowed sheet.)

### What failed

1. **The tea shop's false front and porch roof were pulled inside the room.** A piece that hangs on a wall is flushed
   against its inside face (`flushTo`). They now say `on` (stay where put) and `hangsOn: "S"` (go with the wall).
2. **The roofs poked through the fronts.** The tea shop's roof overhang stood in front of its false front. The shops' roof
   boards ran 15 cm past their painted fronts and drew a diagonal line across each sign. Both were shortened.
3. **Two surfaces in one place.** A shop's back wall ended flush with the outside of its side walls. That was 0.05% shimmer
   from the north-east, the sweep's limit. The back wall now stops between them.
4. **Cards baked from recipes,** three tries: first all one colour (the bake swapped the recipe's colours for a plain
   material), then stretched and moved (the bake fitted the cluster to its declared box, about its middle, not its origin).
   Now a recipe is baked at its own size about its own origin. Then a flat card had its near half cut off by the floor or
   the counter it stood on. A low card is now drawn half its depth nearer the camera (`card_ahead`).
5. **The hardware store hid the stove** from the south-east, the camera's default. The shops east of the tea shop moved 1.5
   to 2 m east, leaving a small yard with the troll's woodpile.
6. **The figures from the runs** (above).
7. **Small lettering.** At 8 and 12 px/m most signs are a row of marks. GENERAL STORE needs 52 texels across, so it reads
   from Plan in. SQUARE DEAL CO reads only from 32.
8. **The troll stand-in's face doesn't read from above.** From 30 degrees up, the top of his head block is what shows. The
   top colour wins, as round two found.
9. **The swap's halves are both in the batch.** The page's own triangle count (22,532) counts both, because the shader hides
   one. The efficiency count (11,096 at Plan) is what is drawn.

### What it means for dense places

1. **Long flat runs (decks, floors, walks, piers) are one board with painted seams.** Their cost stops growing with length.
   Separate planks only where their ends show.
2. **Regular lines need a rule, not more pixels.** Never closer than 6 pixels along a row; drop to every second or fourth,
   held by the piece. That stopped the shimmer on the glide (0.12 to 0.01).
3. **Lettering is a picture drawn at each rest size, never a texture scaled.** At the camera's 0.707 and 0.866 a texel is a
   pixel.
4. **Flat faces far off are painted cards.** About 600 triangles saved a front, at the price of the relief up close and a
   few hundred kilobytes of picture.
5. **Clusters of small things are cards far off and recipes near.** A cup is a pixel at Plan. Twelve of them on a card are
   two triangles.

### Next-round candidates

1. **Draw the card swaps in one batch.** Each card is its own draw. A level's far cards could share one sheet and one draw,
   as the meshes do.
2. **Paint relief into the card fronts:** a cornice shadow line and lap lines that catch the light. That should take the
   south-view difference from about 40% under 20%.
3. **Shrink the paint sheet:** bake the large fronts only at the sizes they are drawn at.
4. **The catalogue's small meshes** (fern, shrub, woodpile) cost 4 to 25 triangles a pixel at Plan. Give them far cards.
5. **Run the two figure jobs**, then a day for the troll and the lizardkin that crosses the street.
6. **The lizardkin's sun house and the troll's stone den** (canon) on the street's back lots.

## Round five: dollhouse impostors

The user's brief: "let's experiment with something: dollhouse angle imposters. Might we cut things down by rendering
sprites that are pre-baked?"

**The page:** `http://localhost:8076/#/cottage/street`. The sidebar's new **Drawn as** group flips between the ways:
- **Meshes** (`#/cottage/street`): the baseline, as before.
- **Meshes, small toon sheets** (`~compact`): C on its own.
- **Pieces as pictures** (`~pieces`): A.
- **One picture** (`~backdrop`): B.
- **Picture far, meshes near** (`~hybrid`): B out to Room, the meshes from Close in.

Every impostor way also draws the toons from the compact sheets (C).

**Made by:** `just street-impostors 8076`. It is free: about five minutes of headless Chrome, no Blender, nothing paid.
The numbers are in `evidence/efficiency/impostors/` (`results.json`, `tables.md`) and in
`evidence/efficiency/carpentry/comparisons.md` ("Round five").

### The camera decides what an impostor may do

`gallery/cottage-controls.js` moves the camera in short tweens between rests:
- a turn takes 320 ms, with a 4% overshoot;
- a zoom takes 220 ms;
- a glide to a new focus takes 340 ms;
- a two-finger pinch or twist moves it freely for as long as the fingers stay down.

At rest it is always one of the four corners and a whole number of pixels a metre. In between, `cam.angle` and `cam.ppm`
take any value, and `cam.moving` is set.

A picture is only right at rest. So every impostor here stands down mid-glide and the meshes are drawn instead. That means
the meshes stay loaded. The landing is not a pop: at rest the impostors differ from the meshes on well under half a
percent of the pixels, and the eye can't find it.

### How it works (`gallery/cottage-impostors.js`)

**The bake uses the page's own shaders.** A `GBUF` switch tells every shader to say what a pixel is made of, not how it is
lit. That covers the ground and walls, the meshes, the wood and its painted signs, the ropes and the cards. Four passes
give, for each pixel:
- its paint, and the lamp it glows with;
- which way it faces (24 bits);
- how far away it is (24 bits);
- how many ground shadows lie on it.

The pictures sit on the camera's own pixel grid. At rest one picture pixel is exactly one screen pixel. When an impostor
way is on, the camera puts the screen's edge, not its middle, on a whole pixel. That is the same as before whenever the
picture is an even number of pixels across.

**A texel is 4 bytes:**
- a colour from one palette for the level (987 of 1,023 places used). A palette entry carries its paint, its glow lamp,
  glass, rope, haze, shadow count, and a baked outline;
- a facing from a palette of 1,024. The most used are kept exactly, which covers every flat face. The rest come from an
  even spread over the sphere;
- the distance in 12 bits, across each tile's or piece's own depth range.

**At runtime the picture is lit again every frame,** by the same light code as everything else: the hour, the sun bands,
every lamp, glass by day and by night, the haze and the ground shadows. The distance goes back into the depth buffer, so:
- a toon walks behind the counter and the posts;
- the outline pass finds edges as before;
- the shadows land right.

**A. Pieces as pictures.** Every still piece is baked on its own: the wood recipes, the catalogue meshes, the ropes and
the card clusters. They are packed onto one atlas for each view and zoom, and drawn as one batch of quads. The ground,
walls and roofs stay meshes, so the cutaway still works live.

**B. One picture.** The whole still level is one picture for each view, zoom and cutaway. It is cut into 256-pixel tiles.
Only the tiles under the screen are on the graphics card, in one shared cache (3 by 3 tiles on a phone, 2.4 MB). It is
one draw, and the same size at every zoom.
- The street has two cutaways that differ: roofs on, and roofs off (the loft and the ground floor are the same picture).
  Both are baked.
- The outline is baked in, from the full depth. The line pass uses it wherever a pixel and its four neighbours are all
  backdrop. Where a toon meets the backdrop, the line pass finds the edge live as before.

**C. The toons' sheets.** Each sheet becomes one picture per size, only as wide as its frames. Each texel is 2 bytes: the
colour (with its line bit) and one of 512 facings, found by k-means over the sheet's own facings. Only the size being
drawn and the sizes either side of it are on the card. The page loads the next size as the zoom moves.

### The numbers

From `evidence/efficiency/impostors/tables.md`. View 0, a 390 by 844 phone at DPR 3 (the picture is 390 by 436). The
difference is the worst of the four views.
- **Differs visibly:** the share of pixels more than dE 15 apart in CIE Lab, the efficiency harness's measure.
- **At all:** the share of pixels with any change.
- **If the meshes went:** the memory with the still meshes, sheets, paint and cards dropped. In this build they are kept
  for the glides, so this is a what-if.

| Zoom | Way | draws | triangles | memory MB | if the meshes went | differs visibly (at all) |
|---|---|---|---|---|---|---|
| Board 8 | meshes | 17 | 22,150 | 21.0 | | |
| | C | 17 | 22,150 | 8.5 | | |
| | A | 9 | 6,866 | 9.4 | 4.9 | 0.03% (0.1%) |
| | B, hybrid | **7** | **340** | 10.8 | 6.0 | 0.03% (1.5%) |
| Plan 16 | meshes | 17 | 22,150 | 21.0 | | |
| | C | 17 | 22,150 | 9.2 | | |
| | A | 9 | 6,868 | 11.7 | 7.2 | 0.37% (0.5%) |
| | B, hybrid | **7** | **346** | 11.6 | 6.7 | 0.06% (1.8%) |
| Room 24 | meshes | 17 | 22,150 | 21.0 | | |
| | A | 9 | 6,868 | 14.6 | 10.0 | 0.06% (0.6%) |
| | B, hybrid | **7** | **346** | 12.4 | 7.6 | 0.06% (2.2%) |
| Close 48 | meshes | 10 | 22,136 | 21.0 | | |
| | C, hybrid | 10 | 22,136 | 11.4, 13.8 | | 0 |
| | A | 10 | 6,868 | **28.7** | 24.2 | 0.06% (0.3%) |
| | B | **7** | **340** | 13.8 | 9.0 | 0.05% (3.5%) |
| Detail 64 | A | 10 | 6,868 | **38.4** | 33.9 | 0.03% (0.5%) |
| | B | 7 | 340 | 14.3 | 9.5 | 0.01% (4.1%) |
| Macro 96 | A | 12 | 6,868 | **68.4** | 63.9 | 0.29% (0.5%) |
| | B | 7 | 346 | 13.8 | 9.0 | 0.25% (4.6%) |

**Frame time.** Each way was measured against its own meshes in the same page, in turns: five rounds of 40 pictures,
the median of the round medians. The load average was 5 to 7 on 10 cores, because other work was running. Read the
times as a guide, not a measurement: each pair shared the same load, so the ratio holds better than the milliseconds.

| | Board | Plan | Room | Close | Detail | Macro |
|---|---|---|---|---|---|---|
| meshes | 1.0-1.1 | 1.2 | 1.3 | 1.4-1.5 | 1.3-1.4 | 1.4-1.5 |
| A | 0.7 | 0.7 | 0.8 | 0.8 | 0.8 | 0.8 |
| B | 0.6 | 0.7 | 0.7 | 0.7 | 0.7 | 0.7 |

**C, the toons.** The three sheets were 12.8 MB on the card at every zoom. Compact, they are:
- 0.2 MB at Board;
- 0.9 MB at Plan;
- 1.8 MB at Room;
- 3.2 MB from Close in.

The troll's sheet drops from 6.28 MB to 2.05 MB for every size, and to 0.03-1.07 MB for one size. To fetch, the three
sheets drop from 2.1 MB to 1.0 MB, and only the sizes used are fetched.

The price is the facings. Of the toons' own pixels, 3-4% differ visibly in daylight and 2% at night, where the 512
facings move a pixel across a light band (`carpentry/shots/impostor-figures-compact.png`: the troll's shoulders).

**The bake.** All of it took 304 s: 84 jobs, 25,380 renders, 4 views, 7 zooms (8, 12, 16, 24, 48, 64, 96) and 2 cutaways.
Counting the colours took 43 s; picturing and writing took 260 s. On disk, A is 13.8 MB and B is 48.3 MB. Out to Room
(8 to 24 px/m), A is 1.9 MB and B is 5.2 MB; git keeps those. The closer zooms are ignored by git and made again by the
`just` recipe.

| Zoom | A's atlas: MB on the card for one view, KB to fetch | B, every tile of one view: MB if all were held, KB to fetch |
|---|---|---|
| 8 | 0.9, 42 | 2.9, 61 |
| 16 | 2.5, 107 | 7.1, 159 |
| 24 | 4.5, 242 | 13.0, 314 |
| 48 | **17.3**, 615 | 42.9, 965 |
| 96 | **56.9**, 1,476 | 152.9, 2,874 |

B never holds them all. It holds 2.4 MB of tiles, whatever the zoom.

**Bytes fetched.** Each way opened, then visited every zoom and view (counts include fetches served from the browser's
cache):
- the meshes way: 2.3 MB, nearly all of it the three full toon sheets;
- B: 1.4 MB at open, 4.9 MB after everything, 2.6 MB of it tiles;
- A: 1.9 MB at open and 24.8 MB after everything, 19 MB of it atlases.

**Mid-glide.** Mid-turn (half a corner) and mid-zoom (Plan × 1.25), every impostor way stands down. The picture is the
meshes', at 10 to 17 draws. `carpentry/shots/impostor-midglide.png` shows a rest beside a mid-turn.

**Shimmer on a one-pixel pan.**
- The meshes change 0.004% of the picture at Plan and 0.02% at Close.
- A and B change 0.000%. A picture moves exactly one pixel, and its light does not depend on where the screen is.

**Dusk and the cutaway.** B at night (dusk 0.9) differs visibly on 0.11% of the pixels; with the roofs on, 0.05%. The
lamps, the lit window and the stove's glow are all relit live (`impostor-backdrop-dusk.png`). The differences sit at the
edges of the lamp pools, where an indoor lamp's room box meets a pixel's rebuilt position.

### What each piece buys (A, one view)

Triangles saved per kilobyte of picture, at the first zoom the piece is drawn:

| Piece | triangles | Plan KB | Close KB | triangles per KB |
|---|---|---|---|---|
| fern-clump (TRELLIS) | 596 | 1.5 | 9.6 | 1,026 |
| shrub-round (TRELLIS) | 499 | 1.7 | 10.7 | 783 |
| kettle | 152 | 0.4 | 1.6 | 701 |
| woodpile (TRELLIS) | 598 | 3.0 | 20.0 | 585 |
| bread, loaves, caddies, barrels | 144-176 | 0.6-1.2 | 3-7 | 360-450 |
| the three trees (TRELLIS) | 592-699 | 8-16 | 61-128 | 137-243 |
| counter | 312 | 12.3 | 98 | 25 |
| awnings, false fronts | 168-266 | 27-49 | 227-416 | 4-9 |
| boardwalks | 684-840 | 466 | **4,100** | 1.5-1.8 |
| shop shells (card fronts) | 122 | 70-88 | 600-750 | 1.4-1.7 |

The prediction holds piece by piece. The small, busy pieces buy hundreds of triangles a kilobyte. The long flat ones buy
one or two. A boardwalk's picture at Close is 4 MB for one view, for 840 triangles.

### The verdict

1. **C becomes the engine's way for every toon.** The sheets were the biggest thing on the card, 12.8 of 21 MB. Compact
   and loaded by size, they are 0.2 to 3.2 MB. The page drops from 21 MB to 8.5-11.4 MB with nothing else changed. The
   price is 3-4% of a toon's pixels moving one light band. Next: give the facing more bits, or bake the toons' facings
   to the three light bands they are lit in.
2. **B becomes the engine's way for the still level, out to Room, as the hybrid.** At Board, Plan and Room it is 7 draws
   instead of 17. It is the same to the eye (0.03-0.06% visibly), about half the frame time, no shimmer, and 2.4 MB of
   tiles. It keeps the meshes for the glides and for Close in, where the meshes are already 10 draws. It needs 5 MB of
   pictures in git.
3. **B everywhere works too,** at 7 draws and 13.8-14.3 MB from Close to Macro. It costs 48 MB of pictures for one
   street, and a five-minute bake after every edit to the level. Use it for a level that is finished.
4. **A is not the engine's way.** Its memory grows with the zoom: 17 MB of atlas at Close, 57 MB at Macro, for one view.
   It is right only for small, busy pieces (a TRELLIS fern, shrub or woodpile, a kettle, a tray of cups) in a level that
   has no backdrop. B covers those anyway.

**The prediction, checked.**
- Triangles do have the most room, but trading them away was not what paid. Draws paid: 17 to 7.
- Memory was the risk, and the tile cache answers it for B: the backdrop costs a screenful, not a level.
- Memory sinks A, because A holds whole pieces, hidden parts and all.
- The compact format paid most on the toons, which were not impostors at all.

### What breaks, and what does not

- **Mid-glide:** the meshes are drawn. A picture can't turn.
- **The cutaway:** B is baked once for each cutaway that differs (two on the street). A uses the live cutaway.
- **The light:** dusk, the lamps, glass and the stove's glow are all relit live. Only the edges of a few lamp pools move,
  by a pixel.
- **What needs a new bake:** a different wood look (textured, flat or grain), a season, or moving a piece. Pieces that
  move with the idle loops stay meshes; the street has none.
- **Pinch and twist:** the meshes are drawn until the fingers lift.
- **A tile not fetched yet:** the meshes are drawn until it arrives. You can't see the swap.

### What failed

1. **The browser's picture decoder changed the data.** A texel's alpha holds distance, and Chrome premultiplied it, which
   changed the colour and facing bytes. The page now reads its own PNGs: about 40 lines, using `DecompressionStream`.
2. **The far ground's haze needed hundreds of colours.** Its haze runs smoothly, and each step was a colour. The colour
   index grew to 10 bits (1,023 places), and the street needs 987 of them.
3. **8-bit facings flipped flat roofs into the next light band.** Facings are now read back at 24 bits, as an octahedron,
   and the palette's facings are kept as floats.
4. **Outlines flickered on two roofs.** Their depth steps from pixel to pixel sit right at the line pass's 0.3 m
   threshold. 12 bits of depth moved some rows across it. The outline is now baked from the full depth.
5. **The bake drew the page's own impostors into itself,** when it ran on an impostor page. They are hidden for the bake.
6. **A's atlas** (above). An early run also kept the last two zooms' atlases and reached 95 MB at Macro. Now only the
   current zoom's atlas is kept.
7. **256 facings were too few for the toons:** 4-5.6% of their pixels moved a band. 512 facings take it to 3.3-4.3%.
8. **Facings can't be exact at all.** The street holds 256,539 distinct facings up to Close: TRELLIS's smooth trees. 0.74%
   of the pixels take a near facing, which shows as a few flecks on the broadleaf tree.

### Pictures

All in `carpentry/shots/`:
- `impostor-backdrop-board.png`, `-plan.png`, `-room.png`, `-close.png`: the meshes, B, and where they differ (magenta:
  visibly; pink: a step of the same colour).
- `impostor-pieces-board.png`, `-plan.png`, `-room.png`, `-close.png`: the same for A.
- `impostor-backdrop-dusk.png`: B at night.
- `impostor-midglide.png`: a rest, and the meshes mid-turn.
- `impostor-figures-compact.png`: the toons from their full sheets and from compact ones, at Close.

### Next-round candidates

1. **Make the hybrid the default way to draw a finished level,** and make C the default for every toon.
2. **Give the toons' facings their light bands.** The toons are lit in three sun bands. A facing palette chosen per band
   edge, rather than by k-means, should remove most of C's 3-4%.
3. **Drop the meshes from Board to Room** where B is drawn. Glide on the backdrop itself: scale it whole pixels for a
   zoom, and cut to the next corner halfway through a turn. Memory would fall to 6-8 MB.
4. **Bake on the device.** The bake is the page's own shaders. A phone could make its own backdrop tiles at rest, and keep
   them, with nothing fetched.

## Proposed canon (for the director's OK; `canon/CANON.md` is not edited)

- **The Square Deal boathouse.** The pirate's carpentry studio is the Square Deal Construction Company's workshop: the
  place where its jobs are cut and fitted. It is a barn-red boathouse.
- **Where it stands.** On the shore path between Theodore's grass and the cove where the Niantic will lie. Every board
  for the bunkhouse came through its doors, and it is on the way to the ship he wants.
- **Its name.** He calls it "the yard", as in a shipyard. Roosevelt calls it "the Company's shop". The sign over the
  doors says nothing (no lettering): it is a painted anchor.
- **The boat on stocks** is his: half-planked, never quite finished. He works on it whenever a Company job leaves him an
  afternoon. (Round three: she is on the slipway now, the bow painted, the stern open framing. Proposed: her name is
  painted on no board, as nothing here is lettered, but he calls her the *Square Deal*.)
- **The lumber rack is sorted by species** because he salvages everything. Pine, oak and walnut are bought, the grey is
  from old hulls and crates, and the navy boards are offcuts of his own paint.
- **The sample yard** is where Square Deal clients choose how a thing is built ("one bench, five ways"). It is the
  natural home of a building mechanic.

**Round four: the street** (all proposals; the canon is the user's call):
- **The street is the settlement grown up.** The troll and the lizardkin's stall became a shop on a new street of false
  fronts on boardwalks. In world terms it stands where the settlement is, north-east of the campground. Its name is a
  proposal too: just "the boardwalk".
- **The tea shop.** Its sign says TEA ROOM, and a painted teapot stands on its false front. The troll keeps it. The kettle of
  tea is on his stove and the bread is on his counter, both as canon has them. He is fussy, so the cups are in rows and
  the teapots are sorted by glaze. The menu board says TEA and BREAD, nothing else.
- **The lizardkin's places** are the sunny end of the porch (the shop faces south) and the long window seat inside. Canon
  calls the lizardkin "he", and so does this round.
- **The pirate is the street's carpenter.** He laid the boardwalks and is framing the next shop front, for the Square Deal
  Company: its sign, SQUARE DEAL CO, leans against the frame. He takes his tea at the troll's.
- **Lettering.** Round one proposed that nothing in the yard is lettered. The street's signs are plain words, as the brief
  asked: TEA ROOM, GENERAL STORE, HARDWARE, BOOTS. Who keeps the store, the hardware and the boot shop is left open.
- **Their homes** (the troll's stone den, the lizardkin's sun house) are not built. The back lots have room for them.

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
