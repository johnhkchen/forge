# The pottery: a gallery of tries

A potter's gallery and studio in the toons' world, which is also our lab for finding out which shapes and surfaces
come through the pipeline well. Pottery suits this. Wobble, glaze accidents and "trying stuff out" are what the craft
is about, so every experiment, even a failed one, is a fair exhibit.

You can walk round it at `http://macbook-pro-m5.emerald-wage.ts.net:8071/#/cottage/pottery` (the gallery served from
this worktree). The labels are on the page under the picture.

## The question it answers

The pipeline: a Codex picture, then TRELLIS (a raw mesh of about 290,000 painted triangles), then the clean-up and
bake (600 to 1,200 triangles, a 128-pixel picture for Plan or 256 for Visit), then the dollhouse renderer (a fixed
camera 30 degrees down, four views, banded light, a dusk slider, one shared outline, palette-swap colourways, and
about 8 pixels a metre for the whole place or 32 when it follows a toon).

We want to know three things:

1. **What survives each stage.** The director's hunches, to test rather than assume:
   - at Plan size only the outline and two or three blocks of colour survive;
   - at Visit, carving about a tenth of the piece's size survives, and so does paint that follows the shape;
   - fine flecks and speckle turn to mush;
   - the camera looks down, so the tops carry the story;
   - thin parts (handles, spouts, fine rims) fail in TRELLIS or in the clean-up;
   - glass fails, and so does lettering.
2. **What is cheap here but dear by hand:** sculpted form with paint that matches it, a whole still life fused into
   one mesh (one draw), lots of variety, a consistent style from one material word, happy accidents, and relighting,
   four views and seasons for free.
3. **Do the toon-design rules read?** Figurines are rigid, so before anything is rigged they test whether the costume
   rules read at all: a rigid decorated core, plain bending parts between costume seams, chunky ends (mittens, not
   fingers), legs hidden by a coat or skirt, one swinging accessory, and a big rigid head with a stamped face.

## How a piece is designed

- **One piece, one question.** Each piece changes ONE thing from its neighbour, and its label says which.
- **A series shares its words.** The vase, the jar and the jug each have one shape sentence, used word for word in
  every prompt of the series (`pottery/exhibits.py`). Only the variable's sentence changes.
- **A control in every row.** The plain jar is the control for the glaze row, the medium-relief vase for paint against
  carving, the thick handle for the thin one, and the camp-clothes Roosevelt for the singlet.
- **The usual rules, except the one under test.** Every picture is matte, solid and wordless, as the cottage's rules
  ask, except where the piece tests exactly that rule. The glossy jar may shine, the thin jug may have a thin handle,
  the glass bottle may be clear, and the crock may say TEA.
- **No tuning before the first look.** Every piece is cleaned with the pipeline's defaults (1,200 triangles, 128 and
  256 pixels), so a result is the pipeline's, not ours. Fixes (a coarser skin, the open-shell or "lumps" clean-up) come
  after, and each fix is noted as its own result.

## The exhibits

Five plinth rows, numbered as on the labels. The sizes are as they stand in the world. In the hypotheses, "Plan" means
the whole-place view and "Visit" means close.

### The relief ladder: one vase, carved four ways and painted

The back row of the gallery. The same baluster vase with the same five leaves, all glazed one sage-green, so for the
first three only the shape carries the pattern. Each is 0.9 m tall, on a 0.45 m plinth.

| # | Piece | The variable | We expect | Result |
|---|---|---|---|---|
| 1 | Deep relief | relief depth: deep (a tenth of the width) | Survives at Visit and keeps its bumps in the outline at Plan; the leaves read even in one colour | Lost in the clean-up. TRELLIS kept the five leaves well in the raw mesh, but at 1,450 triangles they are soft bumps the bake barely shades, and at 32 and 8 px/m the vase is a plain green pot. (With the usual skin the even grid of quads failed on the deep cuts: 9,037 triangles in 15,695 texture scraps; the coarser skin fixed that.) |
| 2 | Medium relief | relief depth: medium (a twentieth) | Survives at Visit as soft lumps that the outline and the banded light pick out; gone at Plan | Lost. Faint in the raw, gone in both bakes at every size; the clean-up also nicked the lip. |
| 3 | Shallow incising | relief depth: scratched outlines only | Lost in the clean-up, unless TRELLIS paints the line's shadow into the colour | Lost, as expected: faint scratches in the raw, nothing in either bake. The picture itself barely had them. |
| 4 | Painted, not carved | the same leaves as flat paint | Paint beats carving at Plan; at Visit the painted leaves look flat beside the deep ones | Survives everywhere: the brown leaves are blotchy but clear close up, a dark band at 32 px/m, and still two brown pixels at 8 px/m. Paint beats carving at every size. |
| 5 | Carved and painted | paint that follows the carving | The best of both: TRELLIS sculpts and paints together, so the paint lands on the leaf. The thing that is cheap here and dear by hand | The best of the row, but the paint does the work: the carving is smoothed away as on the plain vases, and the dark green leaves with pale veins read close and at 32 px/m. At 8 px/m a dark green band. |

### One jar, eight ways: glaze, accident and pattern scale

The middle row. The same lidded ginger jar in pale celadon each time, 0.6 m tall.

| # | Piece | The variable | We expect | Result |
|---|---|---|---|---|
| 6 | The plain jar | none: the control | Comes through whole; the knob may melt into the lid | Comes through whole: the round body, the lid line and the knob (now a small bump) read at 32 px/m. At 8 px/m a celadon blob, as any jar would be. |
| 7 | Wonky on purpose | symmetry: leaning, thumb dents, a crooked lid | The wobble survives (it is outline) and reads as charm; the clean-up's even grid does not straighten it | The wobble survives close: the thumb dents, the lean and the crooked lid are all in both bakes, and read as handmade. At 32 px/m only the lid's tilt shows; at 8 px/m it is the plain jar. |
| 8 | Glossy glaze | glossy against matte | The shine is painted into the colour as white blobs that stay put while the light moves: wrong in three views and at dusk | The shine does no harm, and does not show either. TRELLIS kept only faint highlights and the clean-up's palette dropped them, so the glossy jar comes out matte, like the plain one. |
| 9 | Drips | thick dark glaze run down over the pale | Fat drips survive at Visit as tongues of colour; at Plan a dark top on a pale foot | As expected: the six dark tongues survive close and at 32 px/m, the cleanest pattern in the row; at 8 px/m a dark top over a pale foot. |
| 10 | Crackle | a fine dark crackle network | Grey mush at 256 pixels, a flat darker celadon at 128 | Gone, and already in TRELLIS: the raw mesh is nearly plain; the bakes keep a faint grey smudge close up and nothing at play sizes. |
| 11 | Speckle | fine iron flecks | The average colour survives, the flecks do not; the clean-up's palette may drop them on purpose | Gone: the raw keeps faint specks, the clean-up's palette drops them entirely. Both bakes are the plain jar. |
| 12 | Big blocks | pattern scale: big blocks | Survives everywhere: the dark lower half, pale lid and three dots are the blocks Plan keeps | Survives, as expected: the dark lower half and the dots read close and at 32 px/m (the dots as one or two pixels each); at 8 px/m the dots go and the two halves stay. |
| 13 | Fine sgraffito | the same two colours as fine lines | An even brown-green blur at both sizes; only the scale changed from 12 | The retry came back, and the hypothesis holds: TRELLIS kept a faint all-over pattern, and both bakes are a plain grey-green jar. Only the average of the two colours survives. (Round one's failure was a delivery glitch, as thought.) |

### Thin, hollow, clear and written

The front row, lower, so the camera sees over it. The bowl stands on a low, wide plinth so you look down into it.

| # | Piece | The variable | We expect | Result |
|---|---|---|---|---|
| 14 | Thick handle | a handle a fifth of the jug's height | A real loop with a hole through it | TRELLIS kept the loop and its hole; the default clean-up (the even grid of quads) closed it into a lump. With the "lumps" clean-up the loop and its hole stay at both sizes: a dark pixel or two of hole at 32 px/m, a one-pixel bump at 8. |
| 15 | Thin handle | a handle a twentieth of the height | Fails: the skin closes the hole into a fin, or loses the handle | Better than expected. TRELLIS kept the thin loop too, and the quad grid erased it, but with the "lumps" clean-up it survives close up. At 32 px/m it is a one-pixel line; at 8 px/m one pixel. Thin parts are lost in the clean-up, not in TRELLIS. |
| 16 | Open bowl, painted inside | an inside, seen only from above | The inside is the bowl's face from this camera. TRELLIS keeps the hollow; a coarse skin may fill it | The hollow survives, and from this camera the inside is the face of the bowl: the blue reads as a band at 32 px/m and is still a blue stripe at 8. But TRELLIS broke the fish into scraps, so it is "blue inside", not "a fish". |
| 17 | Glass | see-through | Fails: made solid with what was seen through it painted on, or full of holes. Checks the rule that paints glass opaque | Not made, twice: both TRELLIS jobs ended FAILED on the GPU, the only piece of 41 to fail twice. On a white ground, a clear bottle is nearly nothing to the worker's background cut-out, so this is now a firm result: don't ask TRELLIS for glass. A third try on a grey ground (drawn, free) would tell whether the ground or the glass is to blame. |
| 18 | Lettering | a word (TEA) in big letters | Fails at Plan (two or three pixels a letter); wobbly marks at Visit. Big letters are the kindest case | Fails, as expected, and already in TRELLIS: the big crisp TEA came out of it as scrambled blue glyphs. The bakes keep blue marks close up, dark dashes at 32 px/m, one blue pixel at 8. Even the kindest lettering does not survive. |

### The fused still life

| # | Piece | The variable | We expect | Result |
|---|---|---|---|---|
| 19 | Tea for two, in one piece | a teapot, two cups and saucers and a sugar bowl fused onto one tray | Cheap here: one mesh and one draw, and the tray holds it together. The spout and the cup handles are at risk | The hardest piece to clean, and worth it. TRELLIS made the set well (the tray's rim came out thin and broken). At 1,200 triangles every clean-up crushed it into a cage. With "lumps" at about 2,000 it reads as teapot, two cups and sugar bowl, close and at 32 px/m, in one mesh and one draw. The tray itself is lost and the paint is patchy. A still life needs a still life's budget, about 300 triangles a thing. |

### The figure garden: toon rules, tested in clay

Outside, along the walk, at toon size (about 1.6 m on a low plinth), because that is the size a toon is drawn. They
are folk figurines in the spirit of Staffordshire figures, a Toby jug and haniwa. Roosevelt's, the captain's and the
ninja's were drawn with each toon's own portrait shown to Codex. Santa's was drawn with the director's chosen style
sheet.

| # | Piece | The variable | We expect | Result |
|---|---|---|---|---|
| 20 | Roosevelt in camp clothes | costume seams: collar, cuffs, braces, belt, boot tops | Reads as him at Plan from colour blocks alone. At Visit the seams make each limb a separate piece: the joints a rig would need | The seams survive where we expected: the braces, belt, cuffs and boot tops read close and at 32 px/m as lines that split him into pieces. But at 8 px/m he is brown mush, because khaki, brown and brown are too close. His spectacles are gone from both bakes (the raw still had them at 32 px/m). 2,000 triangles changes nothing that shows. |
| 21 | Roosevelt in his singlet | no seams: bare arms and legs | Reads as well at Plan, but bare limbs are one smooth tube, with nowhere to bend that hides the join | The surprise of the garden: he reads better than the camp-clothes one at every size, and best at 8 px/m (skin, a navy singlet and a green base as three clean blocks). Seams help a rig, but colour contrast decides whether a figure reads. The bare arms came through whole. 2,000 triangles changes nothing that shows. |
| 22 | Santa | all six rules at once | The reference: the clearest figure at every size | The clearest figure, as expected: the red coat, white trim, black belt and bobble read close, at 32 px/m and even at 8 px/m (the belt is still a dark row of pixels). Every rule at once, in strong contrasting colours. 2,000 triangles makes the bobble a little crisper. |
| 23 | The captain, as a Toby jug | a big rigid head with a stamped face | The face is most of the piece, so it survives where a figure's face would not: eye patch and beard read at Plan | The jug reads (tricorn rim, a fat handle that kept its hole), but the face does not: the eye patch shows close up, and at 32 px/m the face is lost among the dark navy and black, and at 8 px/m it is gone. A big head is not enough. The face needs to be the lightest thing on the piece. |
| 24 | The ninja, as haniwa | a face cut as holes, not painted | The eye slot is a real hole, so it is a shadow in every light and view; but the clean-up may close it where paint would have stayed | TRELLIS made the eye slot a shallow recess, not a hole. At 1,200 triangles it is a ragged dent; at a character's 2,000 it is a dark gash at 32 px/m and the one black pixel of a face at 8. The only figure where the budget decides: a face made of shape needs triangles, a face made of paint does not. |

### The scale shelf (no extra jobs)

High on the gallery's west wall (the north wall until the second wing came) are two shelves with small copies of five pieces (deep relief, painted, big blocks,
drips, thick handle) at the size a real pot is, 0.2 to 0.3 m. The studio's drying shelf has two more. They use the
same meshes, scaled down, so they show for free what a real pot's size does to each finding. At 8 pixels a metre, a
real pot is two pixels.

### The studio's own two pieces (not tests)

A potter's kick wheel and a bottle kiln, in the cottage's own toy style. They need meshes for the place to feel real,
not to answer a question.

## The pictures

All 26 are drawn (free) and are on one labelled contact sheet: **`pottery/sheet.jpg`**. The prompts are in
`pottery/prompts/<name>.txt`. The 512-pixel copies are in `cottage/pictures/small/`, as the cottage's are; the full-size
PNGs stay on this Mac.

What Codex did with them, before TRELLIS has seen any:

- **The input already decides some results.** The shallow-incised vase is nearly blank in its picture, so TRELLIS
  cannot be blamed if it is blank in the mesh. The deep and medium vases differ less than their words do: the deep
  one's leaves are bigger and stand up more, but the depth of the cut is close.
- **The vases came out squatter than asked** (about as tall as they are wide, not twice), but all five alike, so the
  series still holds.
- **The glossy jar has its highlights painted in,** as expected: white streaks on the shoulder and the lid.
- **The glass bottle is properly see-through,** with the water line and the far side showing.
- **TEA is crisp and big**: the kindest case for lettering.
- **The sgraffito jar was drawn twice.** The first came out nearly all brown and a different shape, so it no longer
  paired with "big blocks". The second is the same jar, half pale and half dark, in fine lines. (Free; the first is
  not kept.)
- **A happy accident already:** the camp-clothes Roosevelt came with a painted band of flowers round his base,
  unasked.
- **The singlet Roosevelt's arms are thinner** than the camp one's, as bare arms are. That is part of what the pair
  tests.

## The place

`cottage/levels/pottery.json`, made by `pottery/make_level.py` from `pottery/exhibits.json`. 24 by 19 metres:

- **The gallery** (12 by 7.5 m): limewashed walls, pale boards and high north windows for an even light. Three rows of
  plinths run tall at the back and low at the front, for the camera. The scale shelf is on the west wall. A **window
  seat** (the resort's daybed, in harbour blue) sits in the low south-west window, with a lamp, looking at the figure
  garden.
- **The studio** (6 by 7.5 m), through a door in the east wall: the **wheel** in the middle of a concrete floor, the
  wedging bench with the kettle always on, a drying shelf, a sink (the washstand) and a clay bin (the explorer's
  trunk).
- **Outside:** a brick walk from the gate to the front door; **the figure garden** on two mown lawns either side of
  it, with lanterns and a bench; and **the kiln yard** to the east, a flagstone yard with the **bottle kiln** (its door
  glows at dusk), the woodpile, a stump to sit on while it fires, and a lantern. A picket fence runs along the front,
  a hedge down the west side, and there are an apple tree, two birches and a fir.
- **Roosevelt visits.** He comes in at the gate, finds himself twice in the figure garden ("Bully! That's me,
  twice": he likes the singlet one better), walks the back rows, has tea, sits in the window, has a go at the wheel,
  and watches the kiln fire at dusk. His sprite is the stand-in sheet, his own walk.
- **"Look at" spots:** Vases and jars, The front row, The figure garden, The kiln yard.
- **Every piece is a catalogue kind or a greybox in its own shape.** Until a mesh exists, each exhibit is drawn as
  tapered tiers in its profile and colour, so a vase reads as a vase and a figure as a figure. Plinths are drawn by the
  page. Everything else is the shared catalogue.
- **The pieces set out to judge:** `#/cottage/pottery-pieces` has every piece once, front to the south, at its own
  size (`pottery/shots/pieces.png`).

**The budget** (the page's own reading at phone size):

| | With greyboxes | With the 24 meshes | Phone limit |
|---|---|---|---|
| Memory | 7.7 MB | 10.6 MB (2.1 shapes, 3.2 pictures, 1.1 Roosevelt, 4.1 screen) | 70 MB |
| Draws | 7 | 7 | 40 |
| Triangles | 27,361 | 60,836 | 200,000 |
| Pieces | 0 meshes | 54 meshes (with the shelf copies), 3 greyboxes (sgraffito, glass, the figure under Roosevelt) | |

The page still says "Comfortable on a mid- to low-range phone".

**Pictures:** `pottery/shots/`: the whole place by day, in cutaway and at dusk, from the south-west, each spot close, the
kiln at dusk, and the labels on a phone.

### Small engine changes (additive; the other levels draw as before)

- `gallery/cottage-build.js`: plinths drawn by the page (`authored: "plinth"`); a greybox in a piece's own profile
  (`vessel`: tiers of half-width and height); limewash and clay-brick walls; terracotta tile and concrete floors.
- `gallery/cottage.js`: a level's own **spots** to look at, offered beside the buildings; a level's **labels**, drawn
  as museum cards under the picture (number, what it tests, what we expect, the result or "not made yet").
- `gallery/cottage.css`: the label cards, two or three across, one across on a phone.
- `scripts/cottage/lab_render.py`: with `LAB_PLAN_PPM` set, it also pictures each mesh at the whole-place size.

### The checks

`just cottage-check 8071` passes with the pottery included, before the meshes and again with all 24 in: every level
check, the catalogue, the cottage page on a phone, and the layering sweep for all five levels. The pottery's sweep
took 60 pictures of the place, with 0.01% shimmer at worst. Roosevelt shows at every stop from both south corners. (The first run found him hidden behind the
studio's gable at the kiln from the south-west, so the kiln yard was turned round and he now stands south of the kiln.)

## The paid step, done (2026-12-01)

**What ran.** The director ran the 26 first tries (jobs 122 to 147 of the merged ledger; 147 of the cap of 149 are now
used). Each job took 49 to 338 seconds end to end, 2,479 seconds in all, so at most about $0.77.
**24 came back. 2 did not:**

- **The sgraffito jar:** TRELLIS made the mesh, but one of its 22 pieces was lost on the way back ("got 21 of 22
  chunks"). That is a delivery glitch, not a verdict on fine lines.
- **The glass bottle:** the TRELLIS job itself ended FAILED on the GPU, with no error given. It is the only one of 26
  that failed, so one try cannot tell a glass problem from a flaky worker.

A retry of both is 2 jobs, about $0.06, which fits the cap exactly (147 + 2 = 149). From this worktree:

```
python3 scripts/cottage/meshes.py trellis --env /Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude/.env pot-jar-sgraffito pot-bottle-glass
```

**The clean-up.** Every piece was cleaned with the defaults first. Each fix is its own row in `cottage/pipeline.json`,
with its reason:

| Piece | The defaults gave | The fix | Now |
|---|---|---|---|
| Deep-relief vase, Santa, Toby jug, wheel | The even grid of quads failed; the fallback left 120 to 15,695 texture scraps (the vase 9,037 triangles) | The coarser skin (`voxels: 48`) | 1,150 to 1,450 triangles, a proper grid (the wheel still on the fallback, 119 scraps, but fine) |
| Both jugs | The quad grid closed the thick handle's hole and erased the thin handle | `shape: "lumps"` | Both loops kept, holes and all |
| Tea set | A cage at 1,200 triangles in every clean-up tried (coarse skin, open shell, lumps, quads) | Lumps on the usual skin, a 3,000 goal | About 2,000 triangles; reads as a tea set; the thin tray is lost |
| Santa at a character's budget | The colour bake came back empty with the coarse skin | The usual skin for that bake | 1,999 triangles |

**What was made:** a Plan bake (128 px) and a Visit bake (256 px) of all 24, and the five figurines also at a
character's budget (2,000 triangles, 256 px: the `character` profile in `cottage/pipeline.json`, in
`cottage/meshes/character/`). The level uses the Plan bakes; the figure garden keeps the pots' budget so all five are
judged alike.

**The sheets:** `pottery/compare/<name>.jpg` for each piece (`just pottery-compare`), and all 24 on one page:
**`pottery/compare/overview.jpg`**.

## What translates

From the 24 sheets. Each rule names the exhibits that show it.

1. **Paint, don't carve.** Relief in one colour is lost in the clean-up at every depth: even carving a tenth of the
   piece deep, which TRELLIS kept, is gone at 1,200 triangles. Painted pattern survives at every size, down to two
   pixels at 8 px/m. Carving with paint on it reads because of the paint. (1–5)
2. **At the whole-place size, design two or three colour blocks with strong contrast.** At 8 px/m a piece is 4 to 12
   pixels wide. Big blocks, a dark top over a pale foot, a red coat with a black belt: these survive. Three browns
   don't. (6, 9, 12, 20–22)
3. **Contrast beats seams for figures.** Costume seams survive at 32 px/m and split a figure into the pieces a rig
   wants, but whether the figure *reads* is down to colour. The singlet Roosevelt (skin, navy, green) reads better than
   the seamed camp one (khaki, brown, brown). Give each costume part its own value, not just its own ridge. (20–22)
4. **A face must be the lightest thing on the piece.** The Toby jug's big head didn't save its face from the dark
   navy around it. Santa's pale face and beard read at every size. Spectacles, an eye patch and painted features are
   gone below 32 px/m. (20, 22, 23)
5. **Fine marks go: speckle, crackle, sgraffito-scale lines, highlights and lettering.** TRELLIS drops some of them
   (crackle, the letters, which it scrambles itself), and the clean-up's palette drops the rest (speckle, gloss). Put
   what matters in shapes and blocks. Treat gloss as harmless but invisible. (8, 10, 11, 18)
6. **Thin parts are lost in the clean-up, not in TRELLIS.** TRELLIS kept both jug handles. The even grid of quads
   closed one and erased the other, and the "lumps" clean-up keeps both. For any piece with a hole or a loop, try
   lumps before redrawing it fatter. (14, 15, the Toby jug's handle)
7. **Tops and insides carry the story; they are the face from this camera.** The bowl's painted inside is the one
   thing on it that reads at 8 px/m. Draw the picture at the game's angle and paint the top. (16, 9)
8. **Wobble reads close, not far.** A deliberately wonky pot survives the clean-up with its dents and lean, and looks
   handmade at Visit. At play sizes it is the plain jar. Charm is a close-up reward. (7)
9. **A still life needs a still life's budget: about 300 triangles a thing.** Six things in one mesh crumple into a
   cage at 1,200 triangles. At about 2,000 they read, still in one draw. Thin bases (the tray) are lost either way.
   (19)
10. **A face made of shape needs triangles; a face made of paint doesn't.** 1,200 against 2,000 triangles made no
    visible difference to four figurines. For the haniwa, whose eyes are a cut slot, it is the difference between a
    dent and a face. (20–24, character budget)
11. **When the quad grid fails, the coarser skin is the first fix.** 5 of 26 needed it, the same lesson as the
    campground's. (1, 22, 23, the wheel)

### What round two did to the rules

Tested in the second wing (25–38) and on the retries.

| Rule | Verdict | The evidence |
|---|---|---|
| 1. Paint, don't carve | **Confirmed** on a new shape | The gourd's spiral reads close, at 32 px/m and as stripes at 8 (31). The plate's painted bird is the one thing TRELLIS kept (38) |
| 2. Two or three strongly different blocks | **Confirmed, and sharpened** | Red, cream and black are three rows of pixels at 8 px/m (28); three browns are one brown (29). New: **from 30° above, the top colour takes most of the picture**; the two-block urn reads almost all black at 8 (27). Put the colour you want seen on top. Big palm-sized scales read as pattern at 32 (30) |
| 3. Contrast beats seams | **Confirmed** | The camp Roosevelt redrawn pale-over-dark reads at 8 px/m where the khaki one is mush (25 against 20) |
| 4. The face the lightest thing | **Untested**: the job failed | The near-white-faced Toby jug failed on the GPU (26), probably at the white-ground cut-out (rule 12). A grey-ground retry is drawn |
| 5. Fine marks go | **Confirmed** | The sgraffito jar came back on the retry: TRELLIS kept a faint pattern, and both bakes are plain (13) |
| 6. Thin parts are lost in the clean-up | **Confirmed directly** | One mug mesh cleaned two ways: lumps keeps the handle, quads erases it (32 against 33). The teapot keeps its handle and a spout nub with lumps (34) |
| 7. Tops and insides are the face | **Confirmed** | The open jar's blue inside is the one blue pixel at 8 px/m (37). The teapot reads at 8 only by its pale lid (34) |
| 9. About 300 triangles a thing | **Revised** | Three chunky things read at 900 (35). Six thin-walled things shredded at 1,800 and at 3,600 with lumps, and came through at 1,800 with the coarse skin (36). Budget and skin go together: **hollow, thin-walled things need the coarse skin, whatever the budget** |
| 11. The coarse skin first | **Confirmed, and wider** | It also rescued the six-piece still life (36) |

**New rules from round two:**

12. **Don't draw pale parts on white.** The TRELLIS worker cuts the picture out of its background first. A clear
    bottle (failed twice), a near-white face (failed) and a cream plate (cut away; only the bird stayed) were all pale
    on a pure-white ground. Draw anything pale or clear on a plain grey ground; the clean-up now reads either. (17, 26,
    38; the grey retry will confirm or break it)
13. **Glass: don't ask.** Twice failed outright. Paint glass opaque, as the cottage's rules always said. (17)
14. **Open mouths get nicked.** The clean-up chews the rim of most open vessels (the urns, the medium vase, the quads mug,
    the jugs): a notch or a ragged lip. It reads as handmade close up and is invisible at play sizes. A fat rolled lip
    suffers least. (2, 27–29, 33)

## Before and after, in one line each

Hypotheses that held: Plan keeps only outline and 2–3 blocks; speckle turns to mush; lettering fails; glass broke the
job (once). Hypotheses that didn't: deep relief does **not** survive at Visit (paint does); thin handles are **not**
lost in TRELLIS (the clean-up lost them, and lumps keeps them); a big stamped face does **not** survive on its own
(contrast does); seams do **not** make a figure read (contrast does).

## The second wing (round two)

The director asked for another wing for more pottery. It is round two of the lab: each piece tests a rule from round
one ("What translates"), or something round one left open. Nothing has been sent to TRELLIS yet. The pictures are
drawn, and the pieces stand on their plinths as greyboxes in their own shapes.

### The place

- **Where:** north of the gallery, the whole gallery's width (12 by 7 m), through **two doorways** in what was the
  gallery's north wall. The site grows 7 m to the north, and everything that was there moves south with it.
- **It reads as an addition:** terracotta tiles where the gallery has pale boards, its own lower roof (eaves 2.8 m
  against the hall's 3.0), high north windows and windows east and west, and three pendants.
- **The dividing wall belongs to the wing.** From the south, the camera's side, it is a near wall, so the cutaway drops
  it and you look from the gallery straight into the wing. With roofs on, both are covered.
- **Inside:**
  - the back row (north) holds the tall pieces;
  - the two redrawn figurines stand in the back corners;
  - the middle row holds the mugs and the teapot, then the open jar and the plate on low plinths to be looked into;
  - the front row, by the doorways, holds the two retries and the still lifes (the six-piece one on a long plinth);
  - a second scale shelf on the north wall holds small copies of five of the new pieces.
- **The lizardkin's desk** stands against the east wall, where he writes the cards. He stands at it as a green stand-in
  until his figure is made.
- **Outside the wing:** the lizardkin's sunning rock on the warm grass to the east (he likes the heat), a birch, a fern
  and a shrub, and the hedge carried on north.
- **Roosevelt's day** has a new stop, 4:48 to 5:18. He "meets the lizardkin in the second wing": "Every card written by
  hand." The rest of his day is as before, a little shorter.
- **"Look at":** a "The second wing" chip, and the wing's own building chip.
- **Round one's changes:**
  - The sgraffito jar and the glass bottle (the two that didn't come back) move to the wing's front row, as the
    retries. Their rows in the gallery close up.
  - The gallery's scale shelf moves from the north wall (now the wing's) to the west wall.

### One small engine change

`gallery/cottage-build.js`: a piece standing on a wall shelf can say `hangsOn: "N"` (or another side), and then it
goes when that wall is cut away, as the shelf does. Without it, small pots stood in mid-air in the views that cut
their wall. That also happened to round one's shelves in the two north views.

### The exhibits (round two)

The pictures: **`pottery/sheet-2.jpg`** (prompts in `pottery/prompts/`). Two were drawn twice:

- The Toby jug: the first came out with a white collar lighter than the face, which is not the test.
- (In round one, the sgraffito jar was drawn twice.)

#### The fixes, proven

| # | Piece | The rule it tests | We expect | Result |
|---|---|---|---|---|
| 25 | Roosevelt in camp clothes, in contrast | 3: each costume part its own value (the same seams) | Reads at 8 px/m where #20 was brown mush: a pale shirt, dark trousers and braces, black boots make three clean blocks | Rule 3 confirmed: with a pale shirt, dark navy braces and trousers and black boots, he reads at 8 px/m as a light top over a dark bottom, where the khaki-and-brown original (#20) is mush. The seams read at 32 px/m as before. The spectacles are lost again, as rule 4 predicts for small dark features. |
| 26 | The captain's Toby jug, with a light face | 4: the face the palest thing on the piece | The face reads at 32 px/m and is a pale patch at 8, where #23's was lost in the navy | Not made: the TRELLIS job failed on the GPU ("ended FAILED"). The first Toby jug, with a normal face, came through; this one's near-white face is the change. With the glass and the plate, it points at the picture's pale parts being cut away with the white background. A retry on a grey ground would tell. |

#### Colour blocks at the whole-place size, and paint on new shapes

| # | Piece | The rule it tests | We expect | Result |
|---|---|---|---|---|
| 27 | Two blocks | 2: two colours, strongly apart | Black over white reads at 8 px/m: the best a pot can do there | Survives, with a twist: from 30 degrees up the top is most of what you see, and the black top and dark open mouth take nearly the whole picture at 8 px/m, the white foot only a row of grey pixels. The bake also greyed the white. The clean-up nicked the rim. |
| 28 | Three blocks | 2: three colours, strongly apart | Three bands at 8 px/m, a row or two of pixels each: three is the most that size holds | The best of the row: red, cream and black read as three clean bands at 32 px/m and are still three rows of pixels at 8. Rule 2 confirmed: three strongly different colours is what the whole-place size holds. |
| 29 | Three close colours | 2's other half: three bands close in value | The control: one brown at 8 px/m, as #20 was | As expected: the three browns are one brown at 8 px/m, and barely two at 32. Contrast, not the number of colours, is what reads. |
| 30 | The lizardkin's scales | 2 as a pattern: palm-sized scales in two greens | A pattern at 32 px/m, a green blur at 8; smaller scales would be speckle | Reads as a pattern at 32 px/m (dark scales on light), and as a green jar with a dark band at 8. The light green came out yellower. (The even grid of quads failed; the fallback is fine at 1,198 triangles.) |
| 31 | A painted gourd | 1 on a new shape: a narrow, double-curved form | The spiral survives as the vase's paint did; the waist survives as outline | Survives: the blue spiral reads close and as broken bands at 32 px/m; at 8 px/m a blue-and-white striped column. Rule 1 holds on a new shape. The waist survives as outline. |

#### Lumps against quads, and a teapot

| # | Piece | The rule it tests | We expect | Result |
|---|---|---|---|---|
| 32 | Thin handle, cleaned as lumps | 6: one mesh cleaned two ways (this one: lumps) | The handle survives close up, a one-pixel line at 32 px/m | Rule 6 confirmed: from the same raw mesh as #33, the lumps clean-up keeps the thin handle as a small loop close up, and a column of dark pixels at 32 px/m. At 8 px/m both mugs are the same blue block. |
| 33 | The same mug, cleaned as quads | 6: the same raw mesh, cleaned the default way | The handle is gone. No job of its own | Rule 6 confirmed: the same raw mesh cleaned the default way has no handle at all, and the rim is nicked. Side by side with #32, the clean-up is the only difference. |
| 34 | A teapot with a real spout | 6 on spout and handle together | Cleaned as lumps, both survive close up; the spout a two-pixel nub at 32 px/m | Cleaned as lumps, the handle keeps its loop and the spout is a short nub close up; at 32 px/m the handle reads and the spout is a pixel or two. At 8 px/m only the pale lid on the blue reads, which is rule 7 again: the top carries it. |

#### Still lifes at 300 triangles a thing

| # | Piece | The rule it tests | We expect | Result |
|---|---|---|---|---|
| 35 | Three things, 900 triangles | 9 at its budget: 3 things | Reads as a jug, a bowl and a cup, close and at 32 px/m | Rule 9 confirmed: at 900 triangles the jug, the bowl, the cup and the board all read, close and at 32 px/m, in one mesh. At 8 px/m a mustard top over pale and green. |
| 36 | Six things, 1,800 triangles | 9 at its budget: 6 things | Reads as the tea set did at 2,000: each pot its own lump, the thin board lost | Rule 9 revised. At its 1,800 budget the tea set's recipe (lumps) shredded it, and so did 3,600. The cups and bowl are hollow and thin-walled, and the coarse skin (voxels 48) that closes them keeps all six at 1,800, as a row of lumps in the right colours; at 8 px/m a striped bar. TRELLIS left out the board. The budget is not the whole rule: thin walls need the coarse skin. |

#### Insides and tops

| # | Piece | The rule it tests | We expect | Result |
|---|---|---|---|---|
| 37 | The jar, lid off | 7: an open mouth seen from above, the lid beside it | The blue inside reads as a hole at 32 px/m; the lid as a second lump | Rule 7 confirmed: the open mouth's blue inside reads close, as a dark blue patch at 32 px/m, and is still the one blue pixel at 8 px/m. The lid beside it reads as a second lump. |
| 38 | A painted plate, lying flat | 7 on the flattest shape: all top | The bird reads from above at 32 px/m, as the bowl's blue did; the thin rim comes out as a slab | The surprise of round two: TRELLIS kept the painted bird as a flat cut-out and left out the whole cream plate. The plate is pale and thin on a white ground, and the worker cuts each picture out of its background before TRELLIS sees it. The bird itself reads at every size (rule 7 holds for what is left). Pale parts on a white ground are at risk: draw them on grey. |

**The retries:** #13, the sgraffito jar (lost in delivery), and #17, the glass bottle (the job failed on the GPU),
with their round-one labels.

**The clean-up for round two** applies round one's rules from the start, in `cottage/pipeline.json`:

- the mugs: lumps for #32 and quads for #33, from one raw mesh (copy `cottage/raw/pot-mug-thin` to
  `cottage/raw/pot-mug-thin-quads` after the run);
- the teapot: lumps;
- the still lifes: lumps on the usual skin at 900 and 1,800 triangles.

Everything else uses the defaults first, as round one did.

### The paid step, done (2026-12-01)

**What ran.** The director ran the 15 jobs: the 13 first tries and the 2 retries (jobs 148 to 162 of the cap of 162).
They took 1,863 seconds end to end, so at most about $0.58. **13 came back. 2 did not**, and both were GPU failures
("ended FAILED: no error given"), not delivery glitches:

- **#26, the Toby jug with a light face.** The first Toby jug, with an ordinary face, came through.
- **#17, the glass bottle, for the second time.** It is the only piece of 41 that has failed twice.

**Why, probably: the white ground.** The TRELLIS worker cuts each picture out of its background with BiRefNet before
it makes a mesh (`worker/handler.py`). A clear bottle on white is almost nothing to cut out. A near-white face on white
is a hole in the cut-out. The cream plate (#38) came back with the plate gone and only its painted bird left. All
three are pale on a pure-white ground. Other white parts (Santa's beard, the white half of the two-block urn) came through
because they are shaded and surrounded by colour.

**A test of that, 3 jobs (not run).** The three were drawn again on a plain mid-grey ground (free;
`pottery/exhibits.py`, `GREY`). The white-ground pictures and the bird-only plate's raw mesh are kept in
`cottage/raw/.compare/white-ground/`. `scripts/cottage/clean.py` and `lab_render.py` now read the ground as the
picture's corner colour, so a grey ground isn't taken for part of the pot; pictures on white behave exactly as before.

- **Price:** about $0.15 (`meshes.py plan`).
- **The cap:** 162 to **165**.

The command, from this worktree:

```
cd /Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude/.claude/worktrees/agent-a7c7cd425924c8b12
python3 scripts/cottage/meshes.py trellis --env /Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude/.env fig-toby-pirate-v2 pot-bottle-glass pot-plate-painted
```

**The clean-up.** Round one's rules were applied from the start: lumps for the mugs and the teapot, the still lifes at
their budgets, and the defaults for everything else. One recipe had to change: the six-piece still life shredded with
lumps at 1,800 triangles, and again at 3,600. The coarse skin (`voxels: 48`) keeps it at 1,800 (see rule 9 below).
#33 is #32's raw mesh copied to `cottage/raw/pot-mug-thin-quads` and cleaned the default way.

**The sheets:** `pottery/compare/<name>.jpg` for each piece, and round two on one page:
**`pottery/compare/overview-2.jpg`**.

### The budget, with round two's meshes

The page's own reading at phone size:

| | Round one's meshes | With round two's | Phone limit |
|---|---|---|---|
| Memory | 11.2 MB | 13.5 MB (3.9 shapes, 4.3 pictures, 1.1 Roosevelt, 4.1 screen) | 70 MB |
| Draws | 7 | 7 | 40 |
| Triangles | 75,575 | 98,142 | 200,000 |
| Pieces | | 80 meshes, 3 greyboxes (the Toby jug, the glass, the figure under Roosevelt) | |

The page says "Fits a mid- to low-range phone, without much to spare". The tightest margin is triangles, at 2.0 times
(the guess was 96,000). The ten small copies on the two scale shelves are about 11,000 of it. Dropping them would
bring it to about 87,000: 2.3 times, still short of the 3 times the page calls comfortable. The director's call on the
shelves is still open, so they stay.

## Canon

**Decided 2026-12-01: the lizardkin is the potter.** Written into `canon/CANON.md` as "The lizardkin's pottery", with the gallery called Seconds. It stands a short walk from the settlement (decided the same day); it isn't in the world view yet, which needs a world set for it. The options below were the proposal before that decision.

### Proposed canon (before the decision)

**Who runs it.** Three ways, the first recommended:

1. **The troll's pottery, "Seconds".** The troll throws the stall's teacups. He wants every pot done properly, round
   and even like the kettle, and his kiln keeps giving him something else: a lean, a drip, a sparrow nobody asked
   for. He stopped throwing them out. Every try goes on a plinth with a card saying what he meant to do and what the
   kiln did instead. (A "second" is a potter's word for a piece with a flaw.) **The lizardkin keeps the kiln fire**,
   because he likes the heat. It is a short walk from the settlement. It fits the troll as the canon has him (fussy,
   kind, likes things done properly) and turns "every failure is an exhibit" into his story.
2. **A new pop** from the gachapon who believes they are a famous potter, and whose pots disagree.
3. **The maker's hand's test shelf:** the developer's own tries, set out where toons can see them. This is the most
   honest frame for a lab, but it is less of a toon's place.

**The figurines** (if 1): gifts for the neighbours.
- He made Roosevelt twice, because he couldn't decide which was the real one. Roosevelt likes the singlet one better
  (this matches the director's call to keep his look).
- The captain's Toby jug is the one the pirate keeps asking to borrow for the boxing-house bar.
- The ninja's haniwa: he hasn't said whether he likes it, but he has photographed it three times.
- Santa is "the world's great toymaker" from the stories (Santa himself is still under "Not yet seen").

All of them are warm. Roosevelt is shown with the same respect as everywhere else.

**What toons come for** ("What toons make places for"): to see themselves in clay, and to have a go at the wheel. It
would make no sense for a person to visit a gallery whose every piece is a deliberate experiment. For toons it is a
fine afternoon.

## Still open

1. **The grey-ground retry:** 3 jobs, about $0.15, the cap to 165 (the command is under the second wing's "The paid
   step, done"). It tests rule 12, and gives rule 4 its test.
2. **Where it stands in the one world:** a short walk from the settlement (canon), but it is not in the world view yet,
   and the level has no hazed neighbours until it is placed.
3. **The scale shelves' ten small copies:** keep them (the triangle margin falls to about 2 times with round two's
   meshes), or drop them for headroom?
4. **The haniwa in the garden at 2,000 triangles?** It is the one figure where the budget shows. The level uses the
   1,200 bakes so all five are judged alike.
5. **After the lab:** should the good pieces join the shared resort catalogue, as a "Pottery" group of jars, vases and
   a tea set for any level's shelves and tables? The painted vase, the drips, the big-blocks jar, the bowl, the jugs and
   the tea set would be the ones.

## Files

- `pottery/GALLERY.md`: this.
- `pottery/exhibits.py` → `pottery/exhibits.json`, `pottery/prompts/*.txt`, `cottage/pictures/small/<name>.jpg`,
  `pottery/sheet.jpg`: the exhibits, their prompts, pictures and contact sheet.
- `pottery/make_level.py` → `cottage/levels/pottery.json` and `cottage/levels/pottery-pieces.json`.
- `pottery/shots.py` → `pottery/shots/`: pictures of the level and its budget reading.
- `pottery/compare.py` → `pottery/compare/`: the comparison sheets (uses `scripts/cottage/render_raw.py` and
  `scripts/cottage/lab_render.py`).
- `just pottery`, `just pottery-draw`, `just pottery-compare`; `just cottage-check` includes the pottery.
