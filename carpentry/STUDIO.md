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
- the ship's wheel, waiting for the boat (a TRELLIS greybox);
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

**The pirate.** There is no sprite sheet of him yet. The page falls back to the stand-in sheet (Roosevelt's walk). His
figure kind, `pirate-standing`, is a navy box figure. His day runs from 3 pm to 8:30 pm:

1. opens the boat doors;
2. picks a board by species;
3. planes it at the bench;
4. turns a spindle;
5. fits a rib to the boat;
6. judges the benches in the yard;
7. looks over the arbors at dusk.

**The budget**, the page's reading at phone size: 21,137 triangles of 200,000, 7.5 MB of 70, 8 draws of 40. "Comfortable
on a mid- to low-range phone."

**The checks:** `just cottage-check 8074` passes with carpentry added to the level checks and the layering sweep (60
pictures of the place, 0.00% shimmer; the pirate seen at every stop from both south corners). `just viewer-check 8074`
and `just variants-check 8074` pass.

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

## The paid step: not run

Seven non-boxy pieces need TRELLIS, for form only. Each is re-mapped to a shared species once made (`carpentry/pieces.py`):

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

`meshes.py plan`: **7 jobs, about 14 minutes of an RTX 4090, about $0.27.** The command for the director, from this
worktree (the full-size pictures are only here):

```
cd /Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude/.claude/worktrees/agent-a10a82bbe600a78eb
python3 scripts/cottage/meshes.py trellis --env /Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude/.env carp-figurehead carp-cabriole-leg carp-chair-carved carp-capstan carp-ships-wheel carp-arbor-scroll carp-barrel
just cottage-clean carp-figurehead carp-cabriole-leg carp-chair-carved carp-capstan carp-ships-wheel carp-arbor-scroll carp-barrel
just carpentry 8074
```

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
5. **Should the pirate be baked** (`just cottage-figure`)? That needs his T-pose sheet and one TRELLIS job, and isn't
   in this round's price.
6. **The stand-ins.** The figurehead, cabriole legs, carved chair, TRELLIS capstan, ship's wheel, scrolled arbor and
   TRELLIS barrel are greyboxes in their own profiles until the paid step runs.
