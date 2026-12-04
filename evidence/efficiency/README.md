# Efficiency: what the triangles and texels buy

"At this rate, we're accumulating a lot of polygons for pretty few pixels." This folder measures that, per piece and
per zoom, so that every later choice (a TRELLIS piece, a kit piece, a card, a look) can be scored the same way.

    just efficiency <level> [port]        # scripts/cottage/efficiency.py; the gallery must be running on the port

The level is opened at phone size. `gallery/cottage-efficiency.js` draws it off-screen at each of the page's zoom presets
(Board, Plan 16, Room 24, Close 32 or 48, Detail 64, Macro 96, in game pixels a metre) from all four views,
mid-afternoon, with the ground floor cut away and the toons left out. The camera has no perspective, so a piece's pixels
at a zoom don't depend on where the phone's screen is. Each zoom and view is drawn four ways:

- **lit:** as the game draws it;
- **albedo:** lit by flat white with no line, which gives the colours things are made of;
- **ids:** each piece in its own colour;
- **geometry:** each pixel's height, and whether it faces up.

Then each kind's most-seen piece is drawn on its own, against a box standing in its place.

## The metrics

| Metric | What it is | Healthy |
|---|---|---|
| px | pixels one piece covers on screen (the mean over the pieces that show, and over the views) | |
| tri/px | the piece's triangles per covered pixel. A phone GPU shades in 2×2 quads, so a triangle under about 4 pixels wastes most of what it costs | under 0.25 |
| texel/px, bytes/px | texture texels held per covered pixel (every piece of a kind shares one tile), and all the bytes the kind holds (geometry plus tile) per covered pixel | |
| **earned** | the share of the piece's pixels (with its outline) that a **12-triangle box** gets visibly wrong (more than dE 15 in CIE Lab). The box stands in the piece's bounds, with the piece's own seen top and side colours, and is lit and lined the same way. The figure in brackets is the part that is silhouette; the rest is paint and line. **earned (bands)** uses a 36-triangle box in three height bands, each its own colour | low means a box would do at that zoom |
| **earned px/tri** | earned pixels per triangle: what each triangle buys | the higher the better: a box-like plinth earns 0.15 at Plan; a 1,000-triangle jar earns 0.04 |
| colours | distinct colours that survive: each is 3% or more of the piece's pixels, after merging colours less than dE 5 apart | 2–3 strong blocks at Plan |
| contrast 2/3 | the WCAG luminance ratio (1 to 21) between the lightest and the darkest of the top 2 and the top 3 colours | |
| **wood coherence** | for a set of wood kinds, at the closest zoom: each kind's median wood colour (albedo, wood-like hues only) against the set's median, as mean and worst dE2000; the standard deviation of every wood pixel in L\*, a\* and b\*; and the median dE2000 of a wood pixel from the nearest colour of each species ramp in `cottage/wood.json` | spread under about 5 |

**Round two (the carpentry halls) added:**
- **pairs:** two builds of one piece, named by the level's `efficiency.pairs`: a swap's near and far halves, a mesh and
  its card, TRELLIS and a lofted recipe. Each is drawn on its own, and the result is the share of their pixels that
  differ by more than dE 15, with the silhouette part apart. The pairs are pictured in `pairs.png`.
- **cards:** measured like meshes, at 2 triangles and their sheet.
- **drawn:** triangles per pixel counts only what a zoom draws. Of a piece swapped by zoom, one half is drawn.

**Round three (the boat) added:**
- **lines:** ropes drawn as one-pixel line segments, measured at no triangles.
- **crawl:** the camera moved one game pixel, and the share of a piece's pixels that change beyond moving with it.
  Only a screen-held pattern crawls: lattice dithers were held by the screen until this round.
- **`--dusk`** and **`--dither-screen`** runs, into `<level>-dusk/` and `<level>-screen-dither/`.

**Per level and zoom:** the pieces' triangles over their covered pixels and over their earned pixels, the bytes per
pixel, and the authored world's triangles per pixel. The phone budget is the page's own: 200,000 triangles, 70 MB and
40 draws.

**Pictures, per level:**
- `<zoom>-lit.png`: what is drawn.
- `<zoom>-heat.png`: each piece coloured by its triangles per pixel. Green is under 0.25, yellow under 1, orange under 4, and red 4 or more. The authored world is grey.
- `earned.png`: each kind's piece, its box, and in red where the box is wrong, at Plan and Close.

**Recognition:** `--recognise "CMD {png}"` is the hook for a later recognition score, where a vision model names the
crop. Nothing calls a paid API by itself.

## The baselines (2026-12-03)

| | Pottery | Santa's cottage | The carpentry studio (kit wood) |
|---|---|---|---|
| Page budget, phone | 98,142 triangles, 13.5 MB, 7 draws | 79,548 triangles, 13.9 MB, 7 draws | 21,137 triangles, 7.5 MB, 8 draws |
| Pieces | 68 kinds, 82,043 triangles | 43 kinds, 65,106 triangles | 52 kinds, 16,276 triangles |
| **Board** (12, 8 and 12 px/m): tri/px; tri per earned px | **8.0; 13.4** | **11.3; 14.0** | **2.0; 3.1** |
| **Plan** (16): tri/px; tri per earned px; bytes/px | **4.5; 7.7; 367** | **2.8; 3.5; 215** | **1.13; 1.75; 111** |
| Room (24): tri/px | 2.0 | 1.26 | 0.51 |
| Close (32, 48 and 32): tri/px | 1.12 | 0.31 | 0.29 |
| Detail (64): tri/px | 0.28 | 0.18 | 0.075 |
| Macro (96): tri/px | 0.125 | 0.08 | 0.032 |
| Kinds over 0.25 tri/px at Plan | 63 of 68 | 36 of 43 | 42 of 52 |
| Wood: a wood pixel to its (nearest) species ramp, median dE2000 | 10.0 | **11.2** | **1.3 to 2.8** per species |
| Wood: each kind's median colour from the set's, mean (worst) | 4.4 (7.5), 3 kinds | **11.5 (43.1)**, 14 kinds | 3.8 to 11.4 within a species (single planks are one ramp step off by design) |

What it says:

- **Only Detail and closer are healthy.** At Plan the pottery draws 4.5 triangles for every covered pixel, 18 times the
  healthy rate. Every TRELLIS piece is red on the Plan heat map. Only the authored plinths, shelves and greyboxes are green.
- **A typical pot earns 0.02 to 0.05 pixels a triangle at Plan.** Its box gets 60 to 90% of its pixels wrong, so the
  pixels are earned, but at about a thousand triangles for some 20 to 50 pixels. The plinth, a box itself, earns 3% (the
  control).
- **The world is cheap.** The authored batch draws about 0.06 to 0.15 triangles a pixel at Plan. Boxes are efficient.
- **The carpentry studio** (`carpentry/STUDIO.md`, `evidence/efficiency/carpentry/comparisons.md`) is the same
  measurement with the wood built from joinery recipes in one shared material: 4 times fewer triangles a pixel at
  Plan than the pottery, with every wood pixel within about dE 2 of its species ramp.
- **Santa's wood is incoherent.** Its 14 wooden pieces scatter dE 11.5 on average about their common wood colour, and
  the woodpile and parcel cupboard are 40 or more away. Each TRELLIS piece brought its own brown.
