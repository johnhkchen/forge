# The Landscape kit

The director asked for "some trees, landscaping, etc. that can be reused". This is a kit for the shared resort
catalogue that any outdoor level can use: the campground, garden bungalows, the inn's grounds, Santa's yard, and Casa
de la Rosa's plaza.

You can see it at `#/cottage/landscape-kit`. It is one small garden that uses every piece, with a switch for the four
seasons.

## The idea in three lines

- **One mesh, four seasons.** Every leafy piece is painted in one clear mid green. A season is a palette swap of that
  one green: fresh yellow-green in spring, the green as it is in summer, orange in autumn, and frost-white in winter.
  The ground follows too: a green lawn, a golden lawn, or snow.
- **What tiles is drawn, not made.** Hedges, walls, fences, paths, beds and the pond are drawn by the page from simple
  shapes. They tile perfectly, a corner is just two runs meeting, and they cost nothing.
- **What has a silhouette is a TRELLIS mesh.** Trees, shrubs and garden pieces are chunky toys, like the rest of the
  catalogue.

The seasons also help with an open question: Santa's winter cottage and the summer campground can be one world at two
times of year, drawn from the same pieces.

## The kit

### Meshes (TRELLIS, 14 new)

Sizes are width × depth × height in metres, on the 0.125 m grid. At 8 pixels a metre, the smallest piece (the bird
bath) is about 5 pixels across and a tall tree is 36.

| Kind | Size | Seasons | Tries | The risk, and how the prompt avoids it |
|---|---|---|---|---|
| Tall broadleaf tree | 3 × 3 × 4.5 | yes | 1 | Lumps of leaves, not leaves; a thick trunk |
| Fir tree | 2.25 × 2.25 × 4.5 | yes | 1 | The snowy pine's summer sister; winter frosts it |
| Apple tree | 2.5 × 2.5 × 3 | yes | 1 | The apples are beads sunk in the crown |
| Birch tree | 1.75 × 1.75 × 4 | yes | 2 | A thin trunk: asked for fat, the crown clumped close |
| Palm tree | 2.5 × 2.5 × 4 | yes | 2 | Fronds are thin by nature: asked for as fat paddles |
| Round shrub | 1 × 1 × 0.875 | yes | 1 | A ball |
| Flowering shrub | 1.25 × 1.25 × 1 | yes | 1 | The flowers are solid pompoms in the mound |
| Raised flower bed | 1.5 × 0.75 × 0.5 | yes | 1 | A box; the flowers fused into one band |
| Tall grass | 0.75 × 0.75 × 0.75 | yes | 1 | Fat, blunt blades joined at the base |
| Ferns | 0.875 × 0.875 × 0.5 | yes | 1 | A flat star of solid fronds |
| Three rocks | 1.25 × 1 × 0.5 | no | 1 | Three lumps touching |
| Bird bath | 0.625 × 0.625 × 0.875 | no | 1 | The water is painted flat |
| Rose arch | 1.75 × 0.625 × 2.25 | yes | 2 | No lattice: posts and a covered arch, as the garden gateway was |
| Tree stump seat | 0.75 × 0.75 × 0.5 | no (the wood swaps) | 1 | A cylinder |

The first pictures of the trees came out as flat cut-outs seen square on. TRELLIS would have made a thick biscuit of
those, so the trees, the round shrub and the ferns were drawn again, asked to be "fully round, seen from above at three
quarters". The first "three rocks" picture came out as a fairy house, so it was drawn again as plain rocks.

### Meshes already made, now part of the kit

- **Round oak:** now changes with the seasons. Its existing mesh swaps cleanly; see the autumn and winter shots.
- **Boulder:** any size, using `scale` (0.5 for a stone, 1.6 for a sitting rock).
- **Summer woodpile, lantern post, post with bulbs:** from the campground.
- **The snowy pine:** cottage catalogue; for winter-only levels.
- **The hedge planter and the potted fern:** resort.

### Drawn by the page (free)

These are in `catalogue/resort.json` under `landscape`, priced by the metre or the square metre. The page draws them in
`gallery/cottage-build.js`.

| What | How it is laid | Notes |
|---|---|---|
| Clipped hedge | A run (`fences`, `kind: "hedge"`) | The season's leaf colour; an uneven clipped top |
| Picket fence | A run, with gates | White pickets of two heights, rails set behind them |
| Rail fence | A run, with gates | The one the cottage already had |
| Dry-stone wall | A run, with gates | Stones of mixed lengths in courses, with a cope on top |
| Paths | `paths`, by `surface` | Stone slabs, gravel, brick, flagstones, or stepping stones |
| Mown lawn | A tile (`patios`) | The season's ground in light and dark stripes |
| Planted bed | A tile, `surface: "bed"` | Soil, low leafy mounds, and flowers in spring and summer |
| Pond | A tile, `surface: "pond"` | A rim of stones, water, lily pads; frozen in winter |
| Sand, flagstones, felt, decking | Tiles | As the campground has them |

A run is drawn post to post along a line of points. So a corner, an L or a U shape is one run with three or four
points, and every run tiles.

## How the seasons work

- **The catalogue:** `catalogue/resort.json` has `seasons` (spring, summer, autumn, winter, each with a leaf colour) and
  a `leaf` colour family in `swap`. A kind marked `seasons` comes in those four instead of the house colourways, and
  swaps only its leaf colour.
- **A level:** it says its season in `site.season`, and every leafy piece is drawn in it. A level that lists `seasons`
  gets a switch on the page and can be opened in any of them: `#/cottage/landscape-kit@autumn`.
- **The ground and the weather:** both follow the season.
  - The lawn is green in spring and summer, gold in autumn, and snow in winter.
  - Leaves fall in autumn and snow falls in winter, from the same particles the cottage's snow used.
  - Fireflies come out on summer nights.
- **Shapes that don't change:** a palette swap cannot strip a tree bare, so a winter tree is a frosted one. That suits
  a toy world.

## The paid step, done (2026-11-30)

**What ran.** The director ran the 14 first tries (jobs 102 to 115 of 118). All 14 came back. They took 1,035 seconds
end to end, which is at most about $0.32. No retries were sent, so 3 of the cap's jobs are unused.

**Every raw mesh was good.** As with the campground, the misses were in the clean-up, not in TRELLIS:

- **The palm and the tall grass** came out as dust. Like the campground's trunk, their raw shells have small holes, and
  the coarser skin (`voxels: 48` in `cottage/pipeline.json`) mends them.
- **The apple tree** lost its apples. The usual "quad" clean-up re-draws the surface as an even grid, and the small red
  beads were smoothed into the green. The texture lab (`evidence/cottage/lab/tree-apple.jpg`) showed that the "lumps"
  way keeps them. With `shape: "lumps"` at 128 pixels, the apples are back.

| Kind | Verdict | Triangles |
|---|---|---|
| Tall broadleaf tree | Good. Its grassy foot takes the season too (snow in winter) | 638 |
| Fir tree | Good | 699 |
| Apple tree | Good after the lumps clean-up: red apples in every season | 800 |
| Birch tree | Good: white banded trunk, clumped crown | 592 |
| Palm tree | Good after the coarser skin | 858 |
| Round shrub | Good | 460 |
| Flowering shrub | Good: the pink pompoms keep their colour in every season | 594 |
| Raised flower bed | Good. The flowers stay in winter (on frosted leaves) | 799 |
| Tall grass | Good after the coarser skin | 593 |
| Ferns | Good | 590 |
| Three rocks | Good. The moss stays green in winter, as moss does | 378 |
| Bird bath | Good, sparrow and all | 422 |
| Rose arch | Good: posts, a covered arch, roses | 1,144 |
| Tree stump seat | Good, mushroom and all | 399 |

**No retry is needed.**

**The seasons work on the real meshes.** The green survived the bake. Every leafy piece swaps cleanly in all four
seasons: fresh green in spring, orange and rust in autumn, frost-white in winter. The apples, roses, pink flowers,
birch bark and trunks keep their own colours. See `landscape/shots/pieces-<season>.png` (the kit set out at
`#/cottage/landscape-pieces`, also with `@spring`, `@autumn` and `@winter`) and the garden's own
`landscape/shots/<season>.png`.

**The catalogue.** `PENDING` in `scripts/catalogue/build.mjs` is empty, so all 14 are ordinary resort kinds with meshes.

**Before and after** (the garden, from the page's own readout):

| | With greyboxes | With the meshes | Phone limit |
|---|---|---|---|
| Memory | 5.2 MB | 6.3 MB | 70 MB |
| Draws | 6 | 6 | 40 |
| Triangles | 14,252 | 30,180 | 200,000 |

The page still says "Comfortable on a mid- to low-range phone".

## The garden (the showcase)

The garden is made by `landscape/make_level.py` and is 20 × 16 metres. It has:

- a potting shed;
- a hedge with a corner round the back;
- a stone wall with a side gate on the east;
- a picket fence with a gate and a rose arch at the front;
- rails on the west;
- a brick walk;
- stepping stones to a pond with a bird bath, ferns, tall grass and rocks;
- a mown lawn kept open, with one big boulder;
- a birch grove, a broadleaf, the oak and two firs along the back;
- an orchard of two apple trees with flagstones and three flower beds;
- a planted border;
- two stump seats;
- a beach corner with a palm and a lounger on sand.

Pictures of it in each season are in `landscape/shots/`.

**Budget:** 6.3 MB, 6 draws and 30,180 triangles with the meshes (5.2 MB and 14,252 with greyboxes).

## The detail retry (2026-12-01)

The director saw the raw meshes and found some "a bit too low detail". Six pieces that read as blobby or plain were
drawn again with carved detail and sent to TRELLIS again (jobs 116 to 121): the boulder, three rocks, the round shrub,
the broadleaf tree, the oak and the ferns.

The first pictures were plain on purpose: the toy style asked for "details suggested by a few painted marks rather than
modelled". The new style (`landscape/detail.py`) asks for the detail to be carved, with darker paint in the grooves and
lighter paint on the raised parts.

**The A/B sheets** are `landscape/detail/ab-<name>.jpg`, one for each piece. Each sheet has these rows:
1. the Codex pictures;
2. the raw TRELLIS meshes;
3. the game bakes at Plan zoom (8 pixels a metre, blown up 6 times);
4. the game bakes at Visit zoom (32 pixels a metre) in the afternoon;
5. the same at dusk;
6. the same in winter.

The bake rows show three versions side by side:
- **v1:** the old mesh, as it was baked before.
- **v2:** the new mesh, baked by the same recipe: 300 to 700 triangles and a 64-pixel picture.
- **v2-rich:** the new mesh with three times the triangles and a 256-pixel picture.

The levels are `#/cottage/detail-ab-<name>`. v1 is kept as `cottage/meshes/<name>-v1` and v2-rich as
`<name>-v2rich`, so they can be compared again.

**The verdict, piece by piece.** v2 is better for all six, so v2 is in the levels now under the pieces' own names.

| Piece | v2 against v1 | What survived the bake |
|---|---|---|
| Oak | Much better | A round crown, not a flat cut-out. A brown, rooted trunk instead of a red block. Shading between the clumps |
| Broadleaf tree | Much better | The bark trunk, the roots and the grassy foot. The crown reads as clumps |
| Ferns | Much better | Upright fronds on an earth mound. The flat v1 star nearly vanished at Plan zoom |
| Three rocks | Better | Faceted grey rocks with green moss in the hollows, instead of plain grey lumps |
| Boulder | Better | Grey with moss, instead of a pale pebble. It is small, so at Plan zoom either is a few pixels |
| Round shrub | A little better | It reads as leafy where v1 was a smooth sculpture, but it is busier, not clearly finer |

**Is the bake the limit?** Mostly not, at the game's own zoom:
- **At Plan zoom (8 pixels a metre),** v2 and v2-rich can't be told apart.
- **At Visit zoom (32 pixels a metre),** v2-rich is a touch crisper on the oak and the broadleaf, and the same on the
  rest. Three times the triangles and four times the picture buy very little.
- **What does carry through** is what the new picture changed in the shape and the paint: the silhouette, the part
  structure (trunk, roots, base, separate clumps), and the shading painted into the picture.
- **What doesn't carry through** is the fine carving: leaf scallops, the cracks in the stone, lichen dots.

So the gain comes from the input, not the bake.

**How the six were cleaned.**
- All six were baked with their own colours (`match_picture: false` in `cottage/pipeline.json`). Matching to the
  picture turned the boulder's moss khaki.
- The oak and the boulder needed the coarser skin (`voxels: 48`), and the shrub the open-shell clean (`voxels: 0`); the
  usual skin turned them to dust.

**The seasons still work.** The winter rows show every v2 frosted, with the trunks and earth kept brown.

**A normal map, tried in Blender only** (`landscape/normal_test.py`, `landscape/detail/normal-test.png`).
- **What was done:** the raw mesh's carved surface was baked as a normal map onto the game mesh of the v2 oak and
  boulder, at 64 and 128 pixels. The game mesh was then lit through a four-band light at its game size.
- **The bake itself:** the maps do hold the carving (leaf clumps, cracks).
- **What it changed:** under the banded light, 10% of the oak's pixels and 4% of the boulder's. That is visible only
  side by side, because the picture already has the grooves painted dark.
- **The cost:** 16 KB a piece at 64 pixels, or 64 KB at 128 pixels (4 or 16 KB compressed). There is also a renderer to
  extend: the dollhouse page has no normal maps yet.
- **The verdict:** not worth adding now. Painted depth already does most of what a normal map would. One caveat: the raw
  and game meshes lined up only to within about 10% of their size, so a cleaner alignment might show a little more.
