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

## The paid step

Nothing has been sent. The pictures are in `cottage/pictures/<name>.png`, with 512-pixel copies in
`cottage/pictures/small/` and the contact sheet in `landscape/kit-sheet.jpg`. The prompts are in `landscape/prompts/`.

**First tries, 14 jobs:** `meshes.py plan` prices them at about **$0.48**. The job cap in `scripts/cottage/meshes.py` is
raised from 109 to 118. With 101 used, that leaves 17: the 14 first tries and 3 retries, for the birch, the palm and
the rose arch.

```
python3 scripts/cottage/meshes.py trellis --env <main checkout>/.env tree-broadleaf tree-fir tree-apple tree-birch tree-palm shrub-round shrub-flowering flower-bed grass-tuft fern-clump rock-cluster bird-bath rose-arch tree-stump
```

**After the jobs:**
1. Clean the meshes: `python3 scripts/cottage/meshes.py clean <the same names>`.
2. Judge each one against its picture, as with the campground. Thin shells may need `voxels: 48` in
   `cottage/pipeline.json`.
3. Empty `PENDING` in `scripts/catalogue/build.mjs` and rebuild the catalogue.

Until then, each of the 14 is drawn as a greybox in its crown's shape (round, cone, column, palm, mound or arch) and in
the season's leaf colour.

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

**Budget, with greyboxes:** 5.2 MB, 6 draws and about 14,000 triangles. After the meshes, a fair guess is about
7 MB and 30,000 triangles: still far inside the phone's limits.
