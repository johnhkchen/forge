"""Pictures for Santa's cottage, drawn as TRELLIS.2 input (one solid matte toy each). Free: Codex's image tool.

    python3 scripts/cottage/draw.py --list
    python3 scripts/cottage/draw.py armchair bed          # draw these
    python3 scripts/cottage/draw.py --all [--jobs 4]      # draw every one not drawn yet

Writes evidence/cottage/prompts/<name>.txt (kept in git) and cottage/pictures/<name>.png.
`codex exec --json`, the thread id from the first event, the PNG from ~/.codex/generated_images/<thread id>/,
the way baml_src/2_picture/picture.baml does. Nothing here calls TRELLIS.

Santa is drawn from the director's chosen style sheet (evidence/concepts/santa/offduty.png in the main checkout), made pipeline-ready.
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROMPTS = os.path.join(REPO, "evidence", "cottage", "prompts")
PICTURES = os.path.join(REPO, "cottage", "pictures")
TIMEOUT_S = 480

HEAD = ("Use your built-in image_gen tool to generate exactly one square image, then reply with the single word: "
        "done. Do not run shell commands and do not edit files.\n\nImage: ")

STYLE = ("A photo of ONE chunky hand-painted wooden toy from a dollhouse play set, carved from a single block: every "
         "edge fat and rounded, simple bold shapes, a clear silhouette. Painted in only five or six flat matte "
         "colours with clean edges between them, details suggested by a few painted marks rather than modelled. "
         "Cozy and sincere, like a well-loved nursery toy. ")

RULES = ("\n\nRules for the whole picture: ONE solid object, alone, whole and centred, with an empty margin on every "
         "side, filling about 75% of the square image, seen from a three-quarter view slightly above so its depth "
         "reads. Plain, pure white background. Soft, even, shadowless studio light: no cast shadows, no dark side, no "
         "glow, no reflections, no ground plane. Every surface matte, like painted wood or felt. Nothing thin "
         "anywhere: no wires, no cords, no spindly legs, no fringe, no loose strands; legs and posts are short, fat "
         "and rounded. Nothing transparent: glass is painted opaque. No stray small items beside it. No text, "
         "letters, numbers or logos. Sharp focus, flat saturated colours.")

# ---- the world's second style: "built" (2026-12-07) ----
# STYLE and RULES above are the first style, "toy": chunky, fat and rounded, detail painted and not modelled. It is kept
# word for word, so every older picture can be made again. John on what it did to the resort's tram: the briefs "reach
# for rounded, low detail clay ... rough, improbably smooth and bulky props"; he asked for "something more angular and
# open topped, with sufficient detail so that the detailed paint step has things to work with". Clay stays for the
# site's own pages; the world is built. What stays from "toy" is what TRELLIS cannot do, not a taste: nothing
# hair-thin, glass painted opaque, one object, a plain ground, shadowless light.
BUILT_PALETTE = "cream, pale sage green, warm copper-brown and deep teal, with a little tomato red or sun yellow"
BUILT = ("A photo of ONE finely made scale model from a model-maker's bench, built the way the real thing is built, from "
         "separate flat parts joined together: boards, frames, panels and plates. Crisp straight edges with a small neat "
         "chamfer, flat planes that meet at clear corners. Nothing puffy, nothing inflated, nothing melted together, no "
         "soft pillow shapes. It has real modelled detail at a readable size: framed panels, planks with a clear gap "
         "between them, trim strips, steps, brackets, hinges, handles and a few large bolt heads, each one standing "
         "clearly proud of the surface or cut clearly into it. Where the real thing is open it is open: anything people "
         "sit in, stand in or look into has no lid and no roof in the way, so its floor, its seats and the inside of "
         "its walls are all seen from above. Painted by hand in flat matte colours with clean edges between them: "
         + BUILT_PALETTE + "; neighbouring parts differ clearly in brightness. Sturdy, sincere, made with care. ")
BUILT_RULES = ("\n\nRules for the whole picture: ONE object, alone, whole and centred, with an empty margin on every side, "
               "filling about 75% of the square image, seen from a three-quarter view from above (about 30 degrees down), "
               "so its top, its insides and its depth all read. Plain, flat, mid-grey background (a neutral 50% grey), the "
               "same grey all over. Soft, even, shadowless studio light: no cast shadows, no dark side, no ground plane, no "
               "reflections. Every surface matte, like painted wood and painted sheet metal. Nothing hair-thin: no wires, "
               "no cords, no chains, no mesh, no loose strands; every rail, post, leg and handle is a sturdy square bar, "
               "slim but never thinner than a broom handle would be at this size. Nothing transparent: glass is painted "
               "opaque. No people, no animals. No text, letters, numbers or logos. No stray small items beside it. Sharp focus.")
# and for a person's T-pose sheet, in place of CAST_CLAY (which is defined further down)
BUILT_FIGURE = ("Finish: a hand-carved, hand-painted wooden figure, cut with a knife in clear flat facets: the planes meet at "
                "crisp edges along the jaw, the shoulders, the cuffs, the hems and the boots. Not smooth clay, not inflated, "
                "not puffy. The clothes have real modelled parts that stand proud of the body: a collar, pocket flaps, a "
                "belt with a square buckle, straps, turned-back cuffs, big buttons, thick boot soles, a clear step where "
                "one garment lies over another. Flat matte colours with clean edges. Each part is its own clearly "
                "different VALUE, light, mid or dark, so the figure reads as a few big contrasting blocks from far away; "
                "no two neighbouring parts are close in brightness. Nothing hair-thin, no loose strands, nothing held. ")
STYLES = {
    "toy": {"things": STYLE, "rules": RULES},
    "built": {"things": BUILT, "rules": BUILT_RULES, "figure": BUILT_FIGURE},
}

MOTIF = "pale sage-green and cream stripes (the resort's house pattern)"

# name: what it is. Long, low shapes over exaggerated height.
THINGS = {
    "armchair": f"A big, deep, supportive wingback armchair for a large man: fat rolled arms, a tall padded back, a thick seat cushion, four stubby round wooden feet. Upholstered in {MOTIF}, with a warm copper-brown wooden base. Empty: nobody sitting in it.",
    "footrest": f"A low, fat, square padded footstool (an ottoman) on four stubby round wooden feet, upholstered in {MOTIF} with one copper-brown button in the middle of the top.",
    "fireplace": "A wide, squat cottage fireplace built of big rounded grey river stones, with a thick dark wooden mantel shelf on top and a short stone chimney breast above it. In the arched opening is a painted fire: three fat orange and yellow flame shapes over two fat brown logs, all solid painted wood, opaque. The back of the fireplace is flat.",
    "kitchen": "A short run of cottage kitchen: a chunky cream-painted wooden counter with a thick copper-brown wooden worktop, two fat round drawer knobs, and a small squat black iron stove built into one end with one round hotplate. On the worktop sits one fat round copper kettle, joined to the worktop. The back is flat to stand against a wall.",
    "table": "A small, low, round cottage breakfast table on one fat central pedestal with a wide round foot, copper-brown wood, with a fat cream mug and a round plate of three round biscuits painted on the top, all joined to the table. Two fat round three-legged stools are tucked in tight against it, touching it, as one piece.",
    "boot-bench": "A low wooden hallway bench of copper-brown wood, wide and squat. Standing on its lower shelf: one pair of big, fat, black winter boots with cream fur tops. Folded flat on the bench seat: one big, empty, dark red cloth sack, slumped and soft with a cream drawstring painted on. Everything is joined into one solid piece.",
    "bed": f"A long, wide, sturdy cottage bed for a very big man, low to the ground: a thick copper-brown wooden frame with a fat rounded headboard and a low footboard, a deep mattress, two fat cream pillows, and a thick puffy quilt in {MOTIF} folded back at the top. Empty: nobody in it.",
    "bedside": "A small, squat, square bedside table of copper-brown wood with one drawer and a fat round knob. On top, joined to it: a fat round table lamp with a cream ceramic base and a wide, short, warm yellow-cream lampshade, painted opaque.",
    "dresser": "A wide, low chest of drawers of cream-painted wood with a thick copper-brown top, three wide drawers with fat round knobs, and four stubby feet. On top, joined to it: a folded red woollen hat with a cream band.",
    "floor-lamp": "A short, fat standing lamp: a thick round copper-brown wooden post on a wide heavy round base, with a big wide drum lampshade in warm yellow-cream, painted opaque. The post is as thick as an arm; the whole lamp is squat.",
    "hot-tub": "A round wooden barrel hot tub, wide and low, made of fat vertical copper-brown staves held by two thick dark iron bands. It is full to just below the rim with OPAQUE flat painted pale-blue water with three white painted steam swirls on the surface. One fat wooden step is joined to its side. A thick rim of white snow sits on the ground around its base.",
    "reindeer-standing": "A chunky wooden toy reindeer standing still and calm on four short, thick, sturdy legs, like a rocking-horse animal: a warm brown body, a cream chest and tail, a soft dark-brown nose, two small simple dot eyes, and two short, fat, rounded antlers like thick mittens (no thin points). A sage-green collar with one round copper bell painted on it. Side-on three-quarter view.",
    "reindeer-resting": "A chunky wooden toy reindeer lying down asleep with its legs folded under its body, long and low like a loaf: a warm brown body, a cream chest and tail, a soft dark-brown nose, closed eyes painted as two small curved lines, and two short, fat, rounded antlers like thick mittens (no thin points). A sage-green collar with one round copper bell painted on it.",
    "stable": "A small, low reindeer field shelter like a solid toy barn block: thick copper-brown plank walls, a chunky pitched roof covered in a thick rounded blanket of white snow, and one fat sage-green painted trim board along the front of the roof. The front has a wide doorway that is only a SHALLOW recess, a hand deep, painted flat dark brown inside, with a fat low bed of golden-yellow straw painted along its bottom edge. The shelter is one solid block, not hollow.",
    "pine": "One fat, rounded, snow-laden pine tree like a toy: three stacked chunky cone tiers of deep green, each tier topped with a thick rounded cap of white snow, on a short thick brown trunk with a small round mound of snow at its foot.",
    "path-lamp": "A short, fat garden path lantern: a thick dark-green wooden post on a wide round foot, topped with a big square lantern box with a little pitched roof capped in rounded white snow. The four lantern panes are painted OPAQUE warm yellow, framed by thick dark-green bars. The post is as thick as a leg; the whole thing is squat.",
    "sleigh": "A big, chunky, empty wooden toy sleigh parked for the season, long and low: a deep red painted body with one curled front, a wide padded bench seat in pale sage green, sitting on two thick, fat copper-brown wooden runners joined solidly to the body (no gaps, no thin rails). A thick rounded layer of white snow lies on the seat and the front curl. No reins, no harness, no animals, no presents.",
    "woodpile": "A low, wide stack of firewood: about twelve fat round split logs, copper-brown with pale cream cut ends, piled neatly three rows high between two short thick wooden end posts, with a thick rounded blanket of white snow on top.",
    "snowman": "A small, fat, friendly snowman of two round white snowballs, with two dot eyes and a short curved line smile painted on, a short fat sage-green scarf wrapped close around its neck, and a small copper-brown flat cap. No arms, no carrot nose, no pipe.",
    "gate-arch": "A low, wide garden gateway like a toy: two short, very thick copper-brown wooden posts joined across the top by one fat rounded beam, the beam and post tops capped with thick rounded white snow. Hanging in the middle of the beam, joined to it, a fat round green wreath with one sage-green bow.",
}

# Round two: the wider household (mudroom, sorting room, Mrs. Claus's chart room, the barn) and Santa's collection of Santas.
THINGS.update({
    "suit-peg": "A chunky wall-mounted wooden peg rail of copper-brown wood with two fat round pegs. Hanging from it, flat against the board and joined to it as one solid piece: a big deep-red winter coat with thick cream trim down the front and at the cuffs and a wide black belt with a gold buckle, and beside it a deep-red hat with a cream band and a fat cream bobble. The clothes are thick, padded and solid, like carved wood, with no loose folds. The back is flat to hang on a wall.",
    "pigeonholes": "A wide, low letter-sorting cabinet of copper-brown wood standing on the floor, one chunky solid block: its front is a grid of three rows of five square pigeonholes that are only SHALLOW recesses, a finger deep, each painted flat dark brown inside, and about half of them filled flush with a fat cream block of envelopes with one sage-green band. Below the grid, a closed cupboard base with two cream doors and round knobs. Thick top, thick sides, a solid flat back. Calm and tidy.",
    "parcel-cupboard": "A tall, wide, sturdy storage cupboard of cream-painted wood with a thick copper-brown top and plinth: two big closed doors with fat round knobs below, and one open shelf above holding exactly three chunky wrapped parcels, in sage green, deep red and kraft brown, each tied with a thick painted ribbon and joined to the shelf. Calm and tidy. The back is flat to stand against a wall.",
    "sorting-table": "A long, low, sturdy sorting table of copper-brown wood on four fat square legs with a thick shelf joining them near the floor. On the top, joined to it: two wide shallow sage-green trays each filled with a solid block of cream envelopes, and one fat round ink stamp. On the lower shelf: one plump kraft-brown mail sack, slumped and solid, with a cream drawstring painted on.",
    "chart-table": "A big, sturdy map table of copper-brown wood, wide and low, on two fat slab ends. Its top is one large painted chart: a pale cream sheet with a few soft blue and sage-green land shapes and one bold curving dotted route line in deep red, painted flat. On the chart, joined to the table: one fat round brass-coloured compass like a thick coin and one short thick rolled chart like a log. A fat round wooden stool with a sage-green cushion is tucked against one side, touching the table, as one piece.",
    "daybed": "A low, long daybed for reading and daytime naps: a thick copper-brown wooden frame with a fat rounded rail along the back and at both ends, a deep mattress in mustard yellow, two fat round bolster cushions in deep teal at the ends, and a thick folded blanket in pale sage-green and cream stripes laid over one end. Empty: nobody on it.",
    "chart-cabinet": "A wide, low plan chest of deep-teal painted wood with a thick copper-brown top, four wide shallow drawers each with one fat round brass-coloured knob, on a solid plinth. On top, joined to it: two short, thick rolled charts lying side by side like logs at one end, and at the other end one fat round lamp with a brass-coloured ball base and a wide mustard-yellow shade painted opaque. One chunky solid block.",
    "woodstove": "A small, squat, round-bellied black iron wood stove on four stubby feet, with a fat short stovepipe stub on top, a round door with an OPAQUE painted orange-yellow glow window, and one fat copper kettle sitting on top, joined to it. It stands on a thick square slab of grey stone.",
    "hay-bales": "A low, wide pile of three fat rectangular hay bales, golden-yellow with two thick sage-green bands painted round each: two side by side and one on top, with a thick rounded scatter of loose straw moulded solid around the base.",
    "water-trough": "A long, low wooden water trough for animals: thick copper-brown planks held by two dark iron bands, on two fat cross feet, filled to just below the rim with OPAQUE flat painted pale-blue water. Beside it, joined to the same base, a fat round wooden feed bucket full of golden oats painted flat.",
    "workbench": "A heavy, wide, low carpenter's workbench of copper-brown wood on four fat square legs with a thick shelf near the floor. On the top, joined to it: one chunky dark iron vice at one end, one fat wooden mallet lying flat, and one squat sage-green oil can. On the lower shelf: one fat red toolbox. The back is flat to stand against a wall.",
    "tool-wall": "A thick rectangular wall board of cream-painted wood in a copper-brown frame, like a toy pegboard, with six chunky tools laid flat against it and joined to it in relief, each fat and simplified: a hammer, a saw with a thick blade, a big spanner, a wooden plane, a coil of thick rope, and a fat brush. Each tool sits inside its own painted sage-green outline shape. The back is flat to hang on a wall.",
    "reindeer-eating": "A chunky wooden toy reindeer standing on four short, thick, sturdy legs with its neck stretched down and its head lowered to the ground as if eating, like a rocking-horse animal: a warm brown body, a cream chest and tail, a soft dark-brown nose, two small simple dot eyes, and two short, fat, rounded antlers like thick mittens (no thin points). A sage-green collar with one round copper bell painted on it. Seen side-on at a three-quarter angle.",
    "nesting-santa": "A wooden nesting doll shaped like a rounded skittle, with a folklore Santa painted on it in flat colours: a deep-red coat and pointed hat forming the smooth doll shape, a cream beard and hat band, rosy cheeks, two dot eyes, a painted black belt with a gold buckle. One smooth solid shape with no arms or legs sticking out, on a flat base.",
    "lantern-santa": "A paper-lantern night light shaped like a fat, rounded folklore Santa figure, simplified like a balloon: warm glowing orange-red coat and hat, pale warm-cream beard, hat band and bobble, painted OPAQUE as if lit from inside, with a few thin painted rib lines, standing on a small round copper-brown wooden base. One smooth solid shape; arms are only painted on, close to the body. No cord, no hanging loop.",
    "figurine-shelf": "ONE solid block shaped like a wall shelf unit: a big, thick, chunky copper-brown wooden BACKBOARD, a wide flat slab standing upright, as thick as a brick, with a deep, fat shelf plank sticking out along its bottom edge and two fat triangular brackets under the plank. The backboard is the biggest part of the object: it rises well above the heads of the figurines and is wider than the row of them, a broad plain rectangle of copper-brown wood with rounded corners. Standing in a row on the plank, pressed back against the backboard and joined to it, exactly four small fat folklore Santa figurines, each a simple rounded skittle with a red coat, cream beard and red hat. The back of the backboard is flat.",
    "cookie-plate": "A wide, low round plate, cream with a sage-green rim, holding five fat gingerbread biscuits arranged in a ring and joined to the plate, each biscuit a simple rounded gingerbread Santa shape with thick white icing for the beard and hat trim and red icing for the hat and coat. Seen from fairly high above so the plate reads as a low flat disc.",
})

# Figures. Each is drawn from a picture it is shown (-i); None means from words alone.
SEAMS_HIS = "(cap, collar and beard, cardigan hem, cuffs, slipper tops)"
SEAMS_HERS = "(collar, jacket hem, cuffs, boot tops)"
CLAY = ("Finish: smooth matte modelling clay, soft and rounded like a claymorphism toy, with no fabric texture at all: every surface is "
        "plain and smooth, clothing is sculpted as simple solid shapes with clean seams where one garment meets the next " + SEAMS_HIS + ". "
        "Only six or seven flat matte colours. A simple face: two dot eyes, rosy cheeks, "
        "a small ordinary skin-coloured nose. Stocky, with human limb ratios, about 4.5 heads tall: arms long enough to reach the hips, "
        "legs not stubby. Nothing thin anywhere, no loose strands, nothing held, no glasses, no goggles. ")
SANTA = ("He is the off-duty Santa in the reference picture, simplified: a deep-red cardigan sculpted SMOOTH with no knit pattern, with a "
         "plain cream collar band, hem and cuffs; under it a shirt with three or four broad flat navy and cream bands; plain soft warm-grey "
         "trousers; fat dark house slippers with a cream top band; a smooth deep-red bobble cap with a plain cream band and one fat cream "
         "bobble (no knit ribs, nothing on the cap); a big white beard and moustache sculpted as ONE smooth solid mass; fat cream mittens. ")
MRS = ("She is an original character, Mrs. Claus, the navigator who plots the routes and reads the weather: a sturdy, capable woman of about "
       "sixty with a kind, wry face and silver-white hair in one thick smooth braid wrapped round her head like a crown, sculpted as one solid "
       "mass. She wears a deep-teal quilted flight jacket sculpted smooth, with a fat cream sheepskin collar and plain mustard-yellow cuffs "
       "and hem band; a cream roll-neck jumper; plain warm-brown trousers with no texture; fat cream sheepskin boots with "
       "a brown sole; fat mustard-yellow mittens. No apron, no bonnet, no red and white costume. ")
PLAIN = ("Plain, pure white background. Soft, even, shadowless studio light: no cast shadows, no ground plane, no reflections. No text, "
         "letters, numbers or logos. Sharp focus.")
SHEET = ("Full-body character model sheet: ONE figure standing in a T-pose, arms straight out to the sides with mittens level and well clear "
         "of the body, legs apart with a clear gap between them, facing the camera straight on, eye level, whole body in frame from cap to "
         "soles with an empty margin on every side. Exactly one figure, one view. ")
THREE_QUARTER = ("Seen from a three-quarter view slightly above, whole figure centred with an empty margin on every side, filling about "
                 "75% of the square image. ")
OFFDUTY = os.path.join(os.environ.get("FORGE_MAIN", "/Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude"), "evidence", "concepts", "santa", "offduty.png")
FIGURES = {
    "santa-sheet": (OFFDUTY, SHEET + "A plump, kindly old man as a toy figure. " + SANTA + CLAY + PLAIN),
    # The second go at his T-pose, after the first mesh: TRELLIS painted a deep red nearly maroon and the arms came out
    # short, so the red is asked for light and the arms long; a bigger head and cap, to read when he is 40 pixels tall.
    "santa2-sheet": (OFFDUTY, SHEET + "A plump, kindly old man as a toy figure. " + SANTA.replace("a deep-red cardigan", "a BRIGHT, LIGHT tomato-red cardigan (a clear warm poster red like a ripe tomato or a pillar box, evenly lit; never dark red, never maroon, never burgundy)").replace("a smooth deep-red bobble cap", "a smooth bobble cap in the same bright light tomato red").replace("three or four broad flat navy and cream bands", "exactly three very broad flat bands, mid-blue, cream, mid-blue")
                     + CLAY + "His arms are LONG: held straight out, each arm from shoulder to mitten tip is as long as his leg, so that hanging down the mittens would reach the middle of his thighs; clear upper arm, elbow and forearm, with the cardigan sleeve ending in a cream cuff at the wrist. His head with its beard and cap is big, a little more than a quarter of his whole height, and the white beard is wide and bright against the red. " + PLAIN),
    "santa-dozing": (OFFDUTY, "ONE toy figure of a plump, kindly old man, alone, in a SEATED sleeping pose with NOTHING under him: no chair, no "
                     "armchair, no stool, no cushion, no furniture of any kind anywhere in the picture, only the figure on plain white, as "
                     "if the chair had been removed. His back leans a little, thighs level, lower legs stretched forward and level with his "
                     "seat with the two slippers side by side, both mittens folded together on his round belly, head tipped a little to one "
                     "side, eyes closed as two small curved lines, a gentle smile. " + SANTA + CLAY
                     + "Arms and legs are fat and lie close against the body so the figure is one compact solid shape. " + THREE_QUARTER + PLAIN),
    "santa-in-armchair": ([OFFDUTY, os.path.join(PICTURES, "armchair.png"), os.path.join(PICTURES, "footrest.png")],
                          "ONE solid toy, a single piece: the plump, kindly old man from the first reference picture fast asleep in the big "
                          "sage-green and cream striped wingback armchair from the second reference picture, with his feet up on the matching "
                          "striped footstool from the third, the footstool pushed up touching the front of the armchair so that chair, stool "
                          "and figure are one joined object. He sinks back into the chair, both mittens folded on his round belly, head tipped "
                          "a little to one side against the wing, eyes closed as two small curved lines, a gentle smile, slippers side by side "
                          "on the stool. Keep the armchair and the footstool exactly as drawn in the references: the same stripes, the same "
                          "copper-brown wooden base and stubby feet. " + SANTA + CLAY + THREE_QUARTER + PLAIN),
    "mrs-claus-sheet": (None, SHEET + MRS + CLAY.replace(SEAMS_HIS, SEAMS_HERS) + PLAIN),
    "mrs-claus-standing": (None, "ONE toy figure standing relaxed and upright, feet a little apart, both mittens together in front of her chest "
                           "holding one fat cream mug that is joined to the mittens as part of the same solid shape, head turned very slightly "
                           "as if looking out at the weather, a small content smile. " + MRS
                           + CLAY.replace("nothing held, ", "").replace(SEAMS_HIS, SEAMS_HERS) + THREE_QUARTER + PLAIN),
}

# The pirate, redrawn (2026-12-03). His first picture (runs/2026-11-20T13-52-46-stocky-pirate-deckhand/image.png) broke
# the measured rules (memory: what-translates-rules; pottery/GALLERY.md): a black hat on top (the top colour wins from
# above), navy, black and dark brown merging into one dark block, a face shadowed by hat, patch and a dark beard (the face
# must be the lightest thing), cream stripes lighter than the face, and painted scuffs and grain that never survive.
# Redrawn in Santa's clay finish so the cast is one family, on a mid-grey ground (pale parts are cut away on white).
GREY = ("Plain, flat, even mid-grey background, the same neutral grey everywhere, clearly darker than the figure's palest parts. "
        "Soft, even, shadowless studio light: no cast shadows, no ground plane, no reflections. No text, letters, numbers or logos. Sharp focus.")
PIRATE_BODY = ("A stocky, broad-shouldered, good-natured sailor in his forties as a toy figure, the man in the reference picture simplified "
               "and made friendlier: practical and sure of himself, a deckhand who believes he is a captain. His FACE is a big, clear, warm "
               "pale peach, the lightest and brightest area on the whole figure, lighter than any clothing; a short rounded beard in a "
               "warm mid ginger-brown hugs only the jaw and chin, so the cheeks, nose and forehead stay big and pale; thick ginger-brown "
               "eyebrows, a friendly half smile. Big fat hands in the same pale peach, fingers together like mittens. ")
PIRATE_CLAY = (CLAY.replace(SEAMS_HIS, "(hat brim, collar, coat hem, cuffs, belt, boot tops)").replace("rosy cheeks, ", "rosy cheeks, ")
               + "Each garment is its own clearly different VALUE, light, mid or dark, not just its own colour, so the figure reads as a "
               "few big contrasting blocks from far away; no two neighbouring parts are close in brightness. His arms are LONG: held "
               "straight out, each arm from shoulder to hand is as long as his leg; clear upper arm, elbow and forearm. His head with its "
               "hat is big, a little more than a quarter of his whole height. ")
PIRATE_REF = os.path.join(os.environ.get("FORGE_MAIN", "/Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude"),
                          "runs", "2026-11-20T13-52-46-stocky-pirate-deckhand", "image.png")
FIGURES.update({
    # A: the captain, kept close to the first picture, with every rule applied: a light-topped hat, mid-blue not navy, the
    # patch kept but small, three broad stripes darker than the face.
    "pirate-captain-sheet": (PIRATE_REF, SHEET.replace("mittens", "hands") + PIRATE_BODY
        + "He wears a smooth tricorn hat in a warm mid caramel brown with a fat mustard-yellow edge band all round the brim, so from "
          "above the hat reads warm and light, never black; a bright tomato-red bandana shows as one fat band under the brim. A small "
          "neat black eye patch over his left eye on a fat band, the only black on his head. A short coat in a clear bright mid-blue "
          "(cobalt, never navy, never dark) cut at the hip with fat mustard-yellow cuffs and four fat round mustard-yellow buttons; a "
          "wide chocolate-brown belt with one big square mustard-yellow buckle; knee-length trousers with exactly three very broad "
          "flat horizontal bands, tomato red, warm sand, tomato red, the sand clearly darker than his face; fat dark chocolate-brown "
          "boots with a turned-down caramel top band. " + PIRATE_CLAY + GREY),
    # B: the deckhand at work, no coat or hat: the bright bandana is the top colour, bare forearms are skin blocks (the singlet
    # Roosevelt read best of all at Plan), and a fat tool apron for the yard.
    "pirate-deckhand-sheet": (PIRATE_REF, SHEET.replace("mittens", "hands") + PIRATE_BODY
        + "No hat: a big bright tomato-red bandana covers his whole head, knotted flat at the back with no loose ends, so from above he "
          "reads red. No eye patch: two dot eyes. A short-sleeved sailor's jersey in a clear bright mid-blue (cobalt, never navy) with "
          "one very broad tomato-red band across the chest, sleeves ending above the elbow so his thick forearms are bare pale peach; "
          "a fat mustard-yellow neckerchief knotted flat at the throat; a short, thick carpenter's apron in a warm caramel brown tied "
          "at the waist, with one fat pocket, sculpted as part of the body; plain dark chocolate-brown trousers; fat near-black boots "
          "with a turned-down caramel top band. " + PIRATE_CLAY + GREY),
    # C: the dollhouse version: a hand-painted wooden peg toy, the furniture's own language, carved simply and painted, not
    # sculpted; the captain's costume in paint alone.
    "pirate-wooden-sheet": (PIRATE_REF, SHEET.replace("mittens", "hands")
        + "A stocky sailor who believes he is a captain, as ONE chunky hand-painted wooden toy figure from a dollhouse play set, the "
          "man in the reference picture made into a toy: a big round head, a barrel body, thick rounded arms and legs as simple "
          "turned and carved wooden shapes with fat rounded ends for hands and boots. Every edge fat and rounded. Painted in only six "
          "flat matte colours with clean painted edges: a big warm pale peach face, the lightest thing on him, with two black dot "
          "eyes, rosy cheeks and a small painted smile; a short rounded beard painted ginger-brown around the jaw only; a carved "
          "tricorn hat painted warm caramel with a broad mustard-yellow edge; a clear bright mid-blue coat painted on the body, with "
          "four mustard dots for buttons and a chocolate-brown belt band; trousers painted in three broad bands, tomato red, warm "
          "sand, tomato red; boots painted dark chocolate brown. No eye patch. No fabric, no folds, no texture: smooth painted wood, "
          "matte, like a well-loved nursery toy. His arms are long, as long as his legs. Nothing thin anywhere, nothing held. " + GREY),
})

# The troll and the lizardkin, drawn for the street (round four of the carpentry studio, carpentry/STUDIO.md, 2026-12-03).
# Their run sheets (runs/2026-11-20T06-16-35-cave-troll, runs/2026-11-20T13-52-54-lizardkin-warrior) baked to sprites for
# free, but broke the measured rules (memory: what-translates-rules): six muddy olive-browns within a few shades of each
# other, no face lighter than the body, armour and stitched leather that never survive. Redrawn in the cast's clay finish,
# each face the lightest block, a few big blocks of clearly different value, the top colour chosen (it wins from above),
# on a mid-grey ground. The troll is fussy and gentle, so a neat apron; the lizardkin likes sun, so warm light colours.
RUNS = os.path.join(os.environ.get("FORGE_MAIN", "/Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude"), "runs")
TROLL_REF = os.path.join(RUNS, "2026-11-20T06-16-35-cave-troll", "image.png")
LIZARD_REF = os.path.join(RUNS, "2026-11-20T13-52-54-lizardkin-warrior", "image.png")
CAST_CLAY = ("Finish: smooth matte modelling clay, soft and rounded like a claymorphism toy, with no texture at all: no warts, no rocks, "
             "no scales drawn, no stitching, no fabric weave; every surface plain and smooth, clothing sculpted as simple solid shapes "
             "with clean seams where one part meets the next. Only five or six flat matte colours. Each part is its own clearly "
             "different VALUE, light, mid or dark, so the figure reads as a few big contrasting blocks from far away; no two "
             "neighbouring parts are close in brightness. Nothing thin anywhere, no loose strands, nothing held. ")
FIGURES.update({
    "troll-sheet": (TROLL_REF, SHEET.replace("mittens", "hands")
        + "A huge, heavy, gentle cave troll as a toy figure, the creature in the reference picture made friendly and tidy: slow and "
          "kind, a little fussy, the proprietor of a tea shop. Massive rounded shoulders with a SMALL head sunk low between them, a big "
          "round belly, short thick legs, long thick arms with big rounded hands. His skin is a soft mid sage green, smooth and even, "
          "with no rocks or lumps on it. His FACE is a big, clear, pale cream-green, the lightest and brightest area on the whole "
          "figure, lighter than anything he wears: two small kind dot eyes, a broad flat nose, a gentle closed smile, two tiny rounded "
          "cream tusks. He wears a clean, neat bib apron in a clear deep teal that covers his belly from chest to knee, with one fat "
          "cream pocket and cream ties, and under it plain warm-brown short trousers; bare big feet in the same sage as his skin, with "
          "darker toenails. From above, his head and shoulders read sage and pale, the apron a strong dark teal block. " + CAST_CLAY
          + "He is about 4 heads tall: the head is small for his body on purpose, but still clearly a face. " + GREY),
    "lizardkin-sheet": (LIZARD_REF, SHEET.replace("mittens", "hands")
        + "An upright lizard-folk toy figure, the character in the reference picture made gentle and sunny: proud and literal-minded, "
          "fond of warm sun. A clear bright leaf-green body (a light, warm green, never olive, never dark), a long thick tail that "
          "rests on the ground behind, a short rounded snout. The FACE, throat and belly are one big pale butter-yellow block, the "
          "lightest and brightest area on the whole figure: two round dark eyes, a small closed smile. No armour: a plain short "
          "sleeveless tunic in a warm terracotta orange with one fat mustard-yellow belt, sculpted smooth; bare green arms and legs, "
          "rounded three-toed feet. A fat, low, rounded crest of three soft bumps on the head in mustard yellow. From above the figure "
          "reads green and yellow, the tunic a strong warm block. " + CAST_CLAY + "About 4.5 heads tall, legs not stubby, the tail as "
          "long as the legs and as thick as a leg at the root. " + GREY),
})


# Round three: the resort's own furnishings, one shared catalogue for inn rooms, bungalows and the cottage. Named by the
# needs engine's catalogue ids (gallery/rooms-data.js on the rooms branch). All in the house palette (sage, cream,
# copper-brown), so a colourway is a swap of the sage.
SAGE = "pale sage-green"
THINGS.update({
    "bed-single": f"A sturdy single bed, low and chunky: a copper-brown wooden frame with a fat rounded headboard and a low footboard, a deep mattress, one fat cream pillow, and a thick puffy quilt in {MOTIF} folded back at the top. Empty.",
    "bed-double": f"A sturdy double bed, wide and low and chunky: a copper-brown wooden frame with a fat rounded headboard and a low footboard, a deep mattress, two fat cream pillows side by side, and a thick puffy quilt in {MOTIF} folded back at the top. Empty.",
    "bed-child": f"A small, low child's bed like a toy cot with no bars: a copper-brown wooden frame with a fat rounded headboard, a low footboard and a low rounded side rail, one small cream pillow and a puffy quilt in {MOTIF}. On the pillow, joined to it, one small fat cream toy rabbit lying flat. Empty of people.",
    "bedside-table": "A small, squat, square bedside table of copper-brown wood with one drawer with a fat round cream knob and one open shelf below it, on four stubby feet. Nothing on top: a plain flat top.",
    "lamp-bedside": f"A fat, squat bedside table lamp: a round cream ceramic base like a small pumpkin and a wide, short drum lampshade in {SAGE}, painted opaque, with one thin copper-brown band near its lower edge. No cord.",
    "lamp-desk": f"A chunky desk lamp like a toy: a heavy round copper-brown base, one short, very thick bent arm as fat as a thumb, and a big rounded dome shade in {SAGE} pointing down, painted opaque. No cord, no springs.",
    "lamp-wall": f"A chunky wall lamp: a thick round copper-brown backplate, one short fat arm, and a wide cone lampshade in {SAGE} with a cream inside, painted opaque. The backplate is flat to hang on a wall. No cord.",
    "desk": "A sturdy writing desk, wide and chunky: a thick copper-brown wooden top on two fat slab ends, with one wide shallow drawer under the top with two round cream knobs, and a thick stretcher bar near the floor joining the ends, with one narrow band of pale sage-green painted along the front edge of the top. Every part is the same copper-brown wood: no other colours, no green ends, no yellow, no blue, no painted flowers. Nothing on it.",
    "chair-desk": f"A sturdy wooden desk chair like a toy: four short thick copper-brown legs, a fat round seat cushion in {SAGE}, and a low solid curved backrest of copper-brown wood with one heart-shaped hole replaced by a painted cream heart. No arms.",
    "luggage-rack": f"A low, wide luggage rack like a chunky folding stool: two fat copper-brown X-shaped ends joined by thick rails, with three wide flat straps across the top in {SAGE}. On it, joined to it, one fat rounded suitcase in cream with two copper-brown straps and a fat handle.",
    "bench": f"A long, low end-of-bed bench: a thick padded seat upholstered in {MOTIF} on a copper-brown wooden base with four stubby feet and a solid shelf underneath. Nothing on it.",
    "wardrobe": f"A tall, wide, sturdy wardrobe of cream-painted wood with a thick copper-brown top and plinth: two big doors each with a fat round knob and one painted panel in {SAGE}, and one wide drawer along the bottom. The back is flat.",
    "coat-hooks": f"A chunky wall-mounted coat rail: a thick copper-brown wooden board with three fat round pegs. Hanging from one peg, flat against the board and joined to it, one thick padded coat in {SAGE} with a cream collar, solid like carved wood. The back is flat to hang on a wall.",
    "mirror": "A tall standing mirror like a toy: a thick copper-brown wooden frame with a rounded top on a wide heavy foot, and the glass painted OPAQUE flat pale blue-grey with two short white diagonal shine marks. The back is flat. No reflections.",
    "folding-screen": f"A folding privacy screen of three thick, tall panels standing in a gentle zigzag, each panel a chunky copper-brown wooden frame filled with a solid board painted in {MOTIF}. Thick, heavy and solid; the panels are joined edge to edge.",
    "framed-print": "A thick rectangular picture frame of copper-brown wood holding a flat painted print: a cream ground with broad pale sage-green stripes, and in the middle one small copper kettle and one sprig of mint, painted flat and simple. A fat, chunky frame. The back is flat to hang on a wall.",
    "plant": "A potted fern like a toy: a fat round terracotta-brown pot on a small saucer, and a dense, rounded dome of deep green fronds made of about ten fat, thick leaf shapes like tongues, all joined into one solid mound. No thin stems, no loose fronds.",
    "flowers": "A fat round cream jar with a sage-green band, holding a tight, rounded bunch of five chunky flowers, three warm yellow and two cream, with fat round heads packed close together into one solid posy on a short thick green neck. No thin stems.",
    "fan": f"A chunky standing fan like a toy: a wide heavy round copper-brown base, a short thick post as fat as an arm, and a big round head in {SAGE} whose front is a solid disc with three fat cream blade shapes painted flat on it inside a thick rim. No wire cage, no cord.",
    "blanket": f"One thick woollen blanket folded into a fat, neat rectangle like a cushion, in {MOTIF}, with a plain copper-brown blanket-stitch edge painted on. Soft rounded corners. Alone.",
    "tea-tray": f"A tea tray: a thick oval copper-brown wooden tray with two fat handle bumps, and on it, joined to it, one fat round copper kettle with a short thick spout, one fat cream teapot-shaped cup, and one small round tin in {SAGE}. Low and compact.",
    "clock": f"A fat little alarm clock like a toy: a round body in {SAGE} on two stubby feet, with a cream face painted flat with two thick dark hands and four dots, and two fat round bells on top joined by a thick bar.",
    "patio-chair": f"A chunky garden armchair: a thick slatted copper-brown wooden frame with fat arms and a slightly reclined back, on four short thick legs, with one fat seat cushion and one back cushion in {SAGE}. Solid and heavy.",
    "patio-table": "A low, round garden table: a thick copper-brown slatted wooden top on one fat central pedestal with a wide round foot. On it, joined to it, one fat cream cup on a saucer.",
    "patio-lounger": f"A long, low sun lounger: a chunky copper-brown wooden frame on four short thick legs, with a raised sloping backrest, and one long thick mattress cushion in {MOTIF} running its whole length, with a fat rolled towel in cream at the head end joined to it.",
    "bistro-set": f"A small bistro set as one piece: a round cream-topped cafe table on one fat copper-brown pedestal with a wide foot, and two small chunky chairs with round seats in {SAGE} and low solid backs, tucked in tight against the table on opposite sides, touching it.",
    "planter-tall": "A tall privacy planter: a long, deep rectangular box of thick copper-brown planks on a plinth, filled along its whole length with a tall, dense, flat-topped hedge clipped into one solid rounded block of deep green, about twice as tall as the box. No thin twigs.",
    "lantern": f"A fat, squat patio lantern that stands on the ground: a square lantern box with a thick frame in {SAGE}, four panes painted OPAQUE warm yellow, a little pitched roof in copper-brown with a fat round knob on top, on a thick base. No handle, no chain.",
    "towel-rack": f"A chunky standing towel rack: two fat copper-brown wooden ends on wide feet joined by two thick rails. Over the top rail hang two thick folded towels side by side, one cream and one in {SAGE}, solid and padded, joined to the rail.",
    "sofa": f"A small two-seat sofa, low and deep and chunky: fat rolled arms, a padded back, two thick seat cushions, upholstered in {MOTIF}, on a copper-brown wooden base with four stubby round feet. One fat square cushion in plain cream sits in one corner, joined to it. Empty.",
    "resort-dresser": f"A sturdy chest of drawers, wide and waist-high and chunky: cream-painted wood with a thick copper-brown top and plinth, three wide drawers each with two fat round copper-brown knobs, and the middle drawer front painted in {SAGE}. Nothing on top: a plain flat top. The back is flat.",
    "resort-floor-lamp": f"A chunky standing floor lamp like a toy: a wide heavy round copper-brown base, one straight post as thick as an arm, and a big wide drum lampshade in {SAGE}, painted opaque, with one cream band near its lower edge. No cord, nothing thin.",
    "resort-daybed": f"A daybed, long and low and chunky: a copper-brown wooden frame with a low solid back along one long side and a fat rounded arm at each end, one long thick mattress cushion in {MOTIF}, and two fat round bolster cushions in plain cream, one at each end, joined to it. Empty.",
    "night-light": "A fat little plug-in night light like a toy: a small round cream base and a dome painted OPAQUE soft warm yellow with one small crescent moon shape in pale cream on its front. Compact and rounded.",
})


def prompt_for(name: str) -> str:
    if name in FIGURES:
        return HEAD + FIGURES[name][1]
    return HEAD + STYLE + THINGS[name] + RULES


def draw(name: str, attach: list[str] | None = None, prompt: str | None = None, target: str | None = None) -> str:
    """Ask Codex for one picture. `attach` are pictures it is shown (-i); `prompt` replaces the toy prompt."""
    os.makedirs(PROMPTS, exist_ok=True)
    os.makedirs(PICTURES, exist_ok=True)
    text = prompt or prompt_for(name)
    if attach is None and name in FIGURES and FIGURES[name][0]:
        shown = FIGURES[name][0]
        attach = shown if isinstance(shown, list) else [shown]
    with open(os.path.join(PROMPTS, name + ".txt"), "w") as f:
        f.write(text + "\n")
    shown = [x for path in (attach or []) for x in ("-i", path)]
    out = subprocess.run(["codex", "exec", "--json", "--skip-git-repo-check", "--sandbox", "read-only", "-C", PROMPTS, *shown, "-"],
                         input=text, capture_output=True, text=True, timeout=TIMEOUT_S)
    first = (out.stdout.splitlines() or [""])[0]
    thread = json.loads(first).get("thread_id") if first.startswith("{") else None
    if not thread:
        raise RuntimeError(f"{name}: codex gave no thread id: {out.stdout[:300]} {out.stderr[-300:]}")
    made = sorted(glob.glob(os.path.expanduser(f"~/.codex/generated_images/{thread}/*.png")), key=os.path.getmtime)
    if not made:
        raise RuntimeError(f"{name}: codex drew nothing (thread {thread}): {out.stdout[-400:]}")
    target = target or os.path.join(PICTURES, name + ".png")
    shutil.copyfile(made[-1], target)
    keep_drawn(target, os.path.join(PROMPTS, name + ".txt"))
    return target


def keep_drawn(picture: str, words: str | None = None) -> None:
    """A picture (and the words it was drawn from) into the NUC's store as soon as it exists (scripts/store/keep.py).
    A picture is free to draw again, but never the same twice, so it is kept; if the store cannot be reached the
    picture is still on this Mac, and it says so."""
    sys.path.insert(0, os.path.join(REPO, "scripts", "store"))
    import keep as store
    files = [(picture, "picture")] + ([(words, "brief")] if words and os.path.isfile(words) else [])
    try:
        store.keep([f for f in files if os.path.relpath(f[0], REPO)[:2] != ".."], quiet=True)
    except (store.StoreError, SystemExit) as error:
        print(f"NOT KEPT {os.path.relpath(picture, REPO)}: {error} (it is on this Mac only; scripts/store/sync_sources.py stores it later)", flush=True)


def main() -> None:
    args = sys.argv[1:]
    if "--list" in args:
        print("\n".join(list(THINGS) + list(FIGURES)))
        return
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 4
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--jobs")]
    if "--all" in args:
        names = [n for n in list(THINGS) + list(FIGURES) if not os.path.exists(os.path.join(PICTURES, n + ".png"))]

    def one(name):
        try:
            print(f"DRAWN {name} {draw(name)}", flush=True)
        except Exception as error:  # noqa: BLE001  (one failed picture must not stop the rest)
            print(f"FAILED {name} {str(error)[:400]}", flush=True)

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(one, names))


if __name__ == "__main__":
    main()
