"""The resort's own people and things for TRELLIS: the Forge crew, the visitor, the tram, and a few pieces of the
pavilion, the station, the district and the viewing gallery. Free here except `--trellis`.

    python3 resort/pieces.py                    # the prompts into resort/prompts/<name>.txt and resort/pieces.json
    python3 resort/pieces.py --draw [names]     # FREE: Codex pictures into cottage/pictures/<name>.png (+ small/<name>.jpg), each put in the store
    python3 resort/pieces.py --sheet            # the contact sheet, resort/sheet.jpg
    python3 resort/pieces.py --plan [names]     # what the TRELLIS jobs would cost; sends nothing
    python3 resort/pieces.py --trellis names    # PAID: one job a picture, never past the resort's grant (see GRANT), each output put in the store
    python3 resort/pieces.py --clean [names]    # free: the props' raw meshes to small painted pieces, resort/meshes/<name>.glb
    python3 resort/pieces.py --figures [names]  # free: the people cleaned, given the pipeline's skeleton and walk, resort/figures/<who>/

Who is who (resort/NOTES.md has the whole plan). In the Forge building each tool is the person whose craft it does:
the picture model is an illustrator, TRELLIS a sculptor, the clean-up a finisher, rigging a puppet maker, the
text-to-motion model a performer, the in-betweening model an in-betweener, sprites a pixel artist, the store an
archivist, the agents a producer, the rented GPUs a line worker bringing the power in. The conductor runs the tram,
the postie brings the briefs, and the visitor is whoever is playing.

The pictures follow the measured rules (pottery/GALLERY.md, the cast's redraws in scripts/cottage/draw.py): a clay
finish, a T-pose sheet, a mid-grey ground, a few big blocks of clearly different value, nothing thin, nothing held,
no lettering.
"""
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts", "cottage"))
import meshes  # noqa: E402
from draw import CAST_CLAY, GREY, HEAD, SHEET, STYLES, draw  # noqa: E402

PROMPTS = os.path.join(HERE, "prompts")
PICTURES = os.path.join(REPO, "cottage", "pictures")
MESHES = os.path.join(HERE, "meshes")
FIGURES = os.path.join(HERE, "figures")
BLENDER = meshes.BLENDER
# John granted 200 TRELLIS jobs for the resort on 2026-12-06, with 173 used before: this checkout's ledger may not
# pass 373 from here, whatever the cap in scripts/cottage/meshes.py says (it also holds 100 for another piece of work).
GRANT_FROM, GRANT = 173, 200

BODY = ("About 4.5 heads tall, stocky, with human limb ratios: the head with its hair or hat is big, a little more than a quarter of the "
        "whole height; the arms are LONG, held straight out, each arm from shoulder to hand as long as a leg, with a clear upper arm, "
        "elbow and forearm; legs apart, not stubby, in trousers (never a skirt, never a robe). Big fat hands, fingers together like "
        "mittens. A simple friendly face: two dot eyes, rosy cheeks, a small nose, a small smile. No glasses, no goggles. ")
SHEET_H = SHEET.replace("mittens", "hands")


def person(what: str) -> str:
    return SHEET_H + what + " " + BODY + CAST_CLAY + GREY


# The people. name: (who they are in the building, how tall in metres, the words)
PEOPLE = {
    "res-visitor": ("the visitor: whoever is playing", 1.55,
        "A cheerful young traveller as a toy figure, arriving somewhere new and keen to look around. A round sun-yellow rain jacket "
        "with a fat cream collar, the brightest block on the figure; a big rounded tomato-red backpack on the back, sculpted as part of "
        "the body, with two fat red straps over the shoulders; plain mid-blue trousers; fat white trainers with a red toe. A smooth "
        "teal bucket hat on short dark-brown hair. A warm light-tan face, lighter than the hat and the hair."),
    "res-conductor": ("the conductor: runs the tram to the district", 1.7,
        "A jolly, round tram conductor as a toy figure, proud of the timetable. A long double-breasted coat in a clear deep teal with "
        "two rows of fat round mustard-yellow buttons and fat mustard cuffs; a flat-topped peaked cap in the same teal with one broad "
        "mustard band; plain cream trousers; fat dark-brown boots. A big pale peach face with a neat rounded ginger moustache."),
    "res-postie": ("the postie: brings each brief to the door", 1.65,
        "A brisk, friendly postwoman as a toy figure. A short sky-blue uniform jacket with a fat cream collar and one broad tomato-red "
        "band round the chest; a fat rounded warm-brown satchel on her hip, sculpted as part of the body, its broad strap across the "
        "chest; plain navy-blue trousers; fat cream boots. A sky-blue cap with a short fat peak on a smooth black bob of hair. A warm "
        "mid-brown face, with the cream collar bright under it."),
    "res-illustrator": ("the illustrator: the picture model, at an easel", 1.62,
        "An illustrator as a toy figure, calm and exact. A long cream painter's smock to the knee with fat rolled cuffs, with five big "
        "round dabs of paint on its front in tomato red, sun yellow and teal, painted flat; plain deep-teal trousers; fat warm-brown "
        "clogs. A big round coral-red beret, worn flat, on a short smooth auburn bob. A pale peach face."),
    "res-sculptor": ("the sculptor: TRELLIS, roughing a form out of clay", 1.8,
        "A sculptor as a toy figure: a broad, strong, gentle man with a bald head and a thick rounded grey moustache. A heavy bib "
        "apron in terracotta orange from chest to knee, with two fat pale clay-grey smears painted on it; under it a mid-blue shirt "
        "with the sleeves rolled above the elbow, so his thick forearms are bare; plain dark chocolate-brown trousers; fat tan boots. "
        "His bald head and face are a big pale peach block, the lightest thing on him."),
    "res-finisher": ("the finisher: the clean-up, closing cracks, trimming and painting", 1.66,
        "A finisher as a toy figure, who makes rough work neat: a quick, careful young woman. Cream-white bib overalls with fat "
        "straps and one fat chest pocket, with four big round dabs of paint on the legs in teal, tomato red and sun yellow, painted "
        "flat; under them a tomato-red T-shirt with short sleeves, her forearms bare; fat sun-yellow boots. Her hair is one big "
        "smooth round puff on top of her head, held by a broad sun-yellow headband. A deep warm-brown face and arms, with the cream "
        "overalls and the yellow band bright against them."),
    "res-puppeteer": ("the puppet maker: rigging, fitting joints", 1.6,
        "A puppet maker as a toy figure: a small, neat, twinkling old man with big rounded white side-whiskers. A moss-green "
        "waistcoat with three fat round brass-yellow buttons over a cream shirt with full sleeves and fat cuffs; plain warm-brown "
        "trousers; fat dark-brown shoes. A flat mustard-yellow cap. A pale peach face."),
    "res-performer": ("the performer: the text-to-motion model, on a little capture stage", 1.72,
        "A stage performer as a toy figure, light on her feet, in a motion-capture suit: one smooth close-fitting suit in deep violet "
        "from neck to ankle, with a big round bright cream-white dot painted at each shoulder, elbow, wrist, hip, knee and ankle and "
        "one on the chest, each dot as big as a plum; fat cream-white soft shoes. Her dark hair is one smooth round bun on top of "
        "her head with a broad cream band. A warm tan face and hands, the lightest block on her after the dots."),
    "res-inbetweener": ("the in-betweener: the in-betweening model, at a light table", 1.58,
        "An animation in-betweener as a toy figure, patient and tidy, from an old cartoon studio. A cream shirt with a broad "
        "mustard-yellow band round each upper arm; a plum-purple waistcoat with a fat cream button; plain warm-grey trousers; fat "
        "dark-brown shoes. A sage-green eyeshade worn as a fat rounded visor band over short curly ginger hair. A pale peach face."),
    "res-pixelartist": ("the pixel artist: sprites, drawing frames onto sheets", 1.6,
        "A pixel artist as a toy figure, young and absorbed. A big loose hooded top in bright violet, its hood down as a fat roll at "
        "the neck, with a chessboard of nine fat squares painted across the chest in cream and teal; plain sand-coloured trousers; "
        "fat white trainers with a teal toe. A bright cyan-teal woolly hat pulled down over the hair, smooth, with a fat turned-up "
        "brim. A light warm-beige face."),
    "res-archivist": ("the archivist: the store and its backup, filing finished pieces", 1.64,
        "An archivist as a toy figure, unhurried and sure of where everything is: an older woman with silver-white hair in one big "
        "smooth round bun on top of her head. A long forest-green cardigan to the hip with fat cream cuffs and two fat round cream "
        "buttons, over a cream blouse; one big brass-yellow key painted flat on the chest, hanging from a broad tomato-red ribbon "
        "round the neck; plain plum-purple trousers; fat tan shoes. A pale peach face."),
    "res-producer": ("the producer: the agents, moving between the stations", 1.68,
        "A studio producer as a toy figure, brisk and kind, always on the way somewhere. A short tomato-red blazer with fat cream "
        "lapels over a cream top; plain deep-teal trousers; fat cream trainers with a red toe. A smooth, short, jet-black bob with a "
        "straight fringe. A broad sun-yellow ribbon round the neck with one fat round sun-yellow badge on the chest, painted flat. "
        "A light warm-beige face."),
    "res-lineworker": ("the line worker: the rented GPUs, the power coming in from outside", 1.78,
        "A power-line worker as a toy figure, sturdy and cheerful. A rounded sun-yellow hard hat; a sleeveless safety vest in bright "
        "orange with two broad cream bands round it, over grey-blue overalls with long sleeves; fat warm-brown work gloves; fat "
        "dark-brown boots with a cream top band. A big pale peach face with a short rounded dark-brown beard round the jaw only."),
}

TOY = ("A photo of ONE chunky hand-painted wooden toy from a play set, carved from a single block: every edge fat and rounded, simple "
       "bold shapes, a clear silhouette. Painted in only five or six flat matte colours with clean edges between them: cream, pale "
       "sage green, warm copper-brown, deep teal, with a little tomato red or sun yellow. Cozy and sincere, like a well-loved "
       "nursery toy. ")
RULES = ("\n\nRules for the whole picture: ONE solid object, alone, whole and centred, with an empty margin on every side, filling "
         "about 75% of the square image, seen from a three-quarter view from above (about 25 degrees down), so its top and its depth "
         "read. Plain, flat, mid-grey background (a neutral 50% grey), the same grey all over. Soft, even, shadowless studio light: "
         "no cast shadows, no dark side, no ground plane, no reflections. Every surface matte, like painted wood. Nothing thin "
         "anywhere: no wires, no cords, no spindly legs; every post and leg is short, fat and rounded. Nothing transparent: glass is "
         "painted opaque. No people, no animals. No text, letters, numbers or logos. No stray small items beside it. Sharp focus.")

# The things. name: (where it goes, triangles, the words)
THINGS = {
    "res-tram": ("the tram that runs from the station to the Forge District", 3500,
        "A small open-sided toy tram car, a people mover for a resort: long and low, a cream body with one broad pale sage-green "
        "band along it and a warm copper-brown skirt hiding the wheels, an open passenger deck with a low solid side wall on each "
        "long side with a wide doorway gap in the middle of it, one fat bench across each end, and a thick, gently arched "
        "copper-brown roof held up by six very fat round cream posts, one at each corner and one each side of the doorway. One big "
        "round sun-yellow lamp painted on each end. No driver, no passengers, no rails, no overhead wires. Seen side-on at a "
        "three-quarter angle so its whole length shows."),
    "res-kiosk": ("the station: the ticket kiosk on the platform", 1500,
        "A small round ticket kiosk for a toy railway platform: a fat drum of cream-painted boards on a copper-brown plinth, with one "
        "wide counter window painted OPAQUE warm yellow under a little striped awning in pale sage green and cream, and a fat conical "
        "copper-brown roof with a round sun-yellow ball on top."),
    "res-clock": ("the station: the platform clock", 900,
        "A fat station clock on a post, like a toy: a very thick, short copper-brown post on a wide heavy round foot, carrying a big "
        "round drum clock in deep teal with a cream face on the front, two thick dark hands and twelve fat dots painted flat, no "
        "numbers. The post is as thick as a leg; the whole thing is squat."),
    "res-sapling": ("the pavilion: the young tree at its middle", 1500,
        "A young tree in a big round planter, like a toy: a wide, low, round planter of cream stone with one broad pale sage-green "
        "band, filled with dark brown earth; from its middle a short, thick, smooth copper-brown trunk as fat as an arm, carrying a "
        "small rounded crown of fresh light green made of five or six fat leaf clumps, one solid mound. One fat wooden stake stands "
        "beside the trunk, tied to it by a broad cream band."),
    "res-van": ("the depot: the van that takes the nightly copy away", 2500,
        "A chunky toy delivery van, short and tall and rounded: a cream body with one broad deep-teal band along each side, a fat "
        "rounded cab with windows painted OPAQUE pale blue-grey, a closed box back with two plain doors, four fat dark wheels half "
        "hidden under the body, two round sun-yellow lamps on the front. No driver. Seen at a three-quarter angle from the front."),
    "res-postbox": ("the gatehouse post office: where a brief is posted", 800,
        "A fat pillar post box like a toy: a thick round column in tomato red on a wide dark base, with a rounded dome cap, one "
        "broad cream band under the cap, and a wide dark posting slot painted flat on the front."),
    "res-noticeboard": ("the gatehouse post office: the message board", 1200,
        "A fat outdoor notice board like a toy: a thick rectangular board of warm cork-brown in a chunky copper-brown frame with a "
        "little pitched roof in deep teal, standing on two very thick short posts joined by a fat bottom rail. Pinned flat on the "
        "board, nine fat square paper notes in cream, sun yellow, tomato red and pale sage green, each with one big round pin, "
        "nothing written on them."),
    "res-transformer": ("the power house: where the power comes in", 1500,
        "A chunky toy electricity transformer box for a power house: a big squat cabinet in deep teal on a thick cream concrete "
        "plinth, with rows of fat rounded cooling ribs along both long sides, three very fat cream insulators like stacked rings "
        "standing on its top, and one big round dial on the front with a cream face and one thick sun-yellow hand, painted flat."),
    "res-cable-drum": ("the staging yard: a big cable drum, to jump on", 700,
        "A big wooden cable drum lying on its side like a giant cotton reel, as a toy: two very thick round copper-brown wooden "
        "end discs with a fat hub, and between them a thick winding of heavy cable painted as broad even bands in deep teal. "
        "Squat, solid and heavy."),
    "res-crates": ("the staging yard: crates, to jump on", 900,
        "A neat stack of three fat wooden shipping crates as one solid toy: two side by side and one on top, of warm copper-brown "
        "planks with thick cream corner blocks, each with one broad pale sage-green band painted round it. Closed lids."),
    "res-paint-cart": ("the illustrator's room: her paints", 1200,
        "An artist's paint trolley like a toy: a squat copper-brown wooden cabinet on four fat wheels with one drawer, and on its "
        "top, joined to it, six fat round open paint pots in two rows, tomato red, sun yellow, deep teal, pale sage green, cream "
        "and violet, the paint painted flat inside each, and one fat cream jar holding three very thick short brushes like fingers."),
    "res-clay-bench": ("the sculptor's room: his clay", 1500,
        "A sculptor's clay bench like a toy: a heavy, low, square workbench of copper-brown wood on four fat square legs with a thick "
        "shelf near the floor. On the top, joined to it: one big rounded mound of pale grey clay like a loaf, one fat wooden mallet "
        "lying flat, and one squat cream water bowl with OPAQUE flat pale-blue water. On the lower shelf: two fat round blocks of "
        "grey clay wrapped with one broad terracotta band each."),
    "res-finish-bench": ("the finisher's room: her paints and tools", 1500,
        "A paint finisher's workbench like a toy: a wide, low bench of cream-painted wood with a thick copper-brown top on four fat "
        "legs, and behind the top a low back board. On the top, joined to it: four squat round paint tins in a row, in tomato red, "
        "sun yellow, deep teal and cream, each with a fat drip of its own colour painted down the side; one very fat round brush "
        "lying flat; and one thick square sanding block in pale sage green."),
    "res-joint-bench": ("the puppet maker's room: his joints", 1500,
        "A puppet maker's workbench like a toy: a low, wide bench of copper-brown wood on four fat legs with one wide drawer. On the "
        "top, joined to it: a row of five fat wooden balls of different sizes in cream, like big beads; three short thick wooden "
        "pegs standing upright like skittles in deep teal; and one fat round spool of thick tomato-red cord."),
    "res-stage-light": ("the performer's stage: a lamp", 800,
        "A fat toy stage lamp on a stand: a very thick, short deep-teal post on a wide heavy round foot, carrying one big round "
        "barrel lamp in copper-brown tilted a little downward, its front a disc painted OPAQUE warm sun yellow inside a thick "
        "cream rim. The post is as thick as a leg; squat and solid. No cable."),
    "res-light-table": ("the in-betweeners' room: a light table", 1200,
        "An animator's light table like a toy: a squat desk of copper-brown wood on two fat slab ends with a thick stretcher bar, its "
        "top sloping gently towards the front like a writing slope, and in the middle of the slope one big round disc painted "
        "OPAQUE glowing cream-white inside a thick deep-teal ring. A fat round stool with a pale sage-green cushion is tucked "
        "against the front, touching it, as one piece."),
    "res-pixel-desk": ("the pixel artist's room: the desk", 1500,
        "A pixel artist's desk like a toy: a wide, low desk of cream-painted wood with a thick copper-brown top on two fat slab "
        "ends. On the top, joined to it: one big, very thick, chunky monitor like a fat box in deep teal on a fat neck, its screen "
        "painted OPAQUE flat dark blue with a chessboard of nine fat squares in sun yellow and cream in the middle; and one fat "
        "rounded drawing slab in pale sage green lying flat in front of it. No cables."),
    "res-card-cabinet": ("the archivist's hall: the cabinet everything is filed in", 2000,
        "A tall, wide archive cabinet like a toy, a card-catalogue chest: deep forest-green painted wood with a thick copper-brown "
        "top and plinth, its whole front a grid of four rows of five small square drawers, each drawer cream with one fat round "
        "brass-yellow knob. One chunky solid block with a flat back. Calm and tidy."),
    "res-handcart": ("the producer's trolley: how work is carried from room to room", 900,
        "A flat platform hand trolley like a toy: a thick, low rectangular deck of copper-brown planks on four fat cream wheels, "
        "with one very thick upright push bar at one end like a fat goal post in deep teal. Empty: nothing on it. Squat and solid."),
    "res-mail-sack": ("the archivist's hall: the copy that is sent away each night", 700,
        "One plump canvas mail sack like a toy, sitting upright and full: a fat rounded sack in warm cream-brown with one broad "
        "deep-teal band painted round its middle, gathered at the top with a thick tomato-red cord into a fat knot. Solid and smooth."),
}


# TRELLIS stood these two side-on: turned back to face the front before the skeleton goes in (degrees, clean.py --yaw).
TURNED = {"res-pixelartist": -90, "res-archivist": -90}


# ---- the trial of the world's second style, "built" (scripts/cottage/draw.py STYLES): angular, open, with modelled
# detail. Each is a new piece beside the old one, under a new name, so the old pictures and meshes stay as they are.
# John decides whether the rest are redrawn this way.
BUILT = STYLES["built"]
BUILT_BODY = BODY.replace("Big fat hands, fingers together like mittens.", "Big square hands, fingers together.").replace("stocky, ", "sturdy, ")
BUILT_THINGS = {
    "res-tram-built": ("the tram, tried in the built style: open-topped, ridden inside", 7000,
        "A small open-topped tram car for a resort, a people mover with NO ROOF at all, like an open tourist wagon: long and low, "
        "seen from above so the whole inside shows. A flat passenger deck of copper-brown planks laid across it, with a clear gap "
        "between planks. Low side walls only knee-high, made of framed cream panels with a pale sage-green band along the top "
        "rail, and a wide doorway gap in the middle of each long side with one broad step below it. Inside, two long slatted "
        "copper-brown benches run along the side walls, facing each other across an open aisle, each with a low slatted back. "
        "At the front end a waist-high square cream dash panel with one big round sun-yellow headlamp on its outer face and a "
        "short square deep-teal control post behind it; at the back end a plain low panel with one small tomato-red lamp. "
        "Under the deck a deep-teal underframe with a row of large bolt heads, and four small dark wheels half hidden behind "
        "a copper-brown skirt board. Square buffer blocks at both ends. No roof, no canopy, no posts above the side walls, no "
        "driver, no passengers, no rails, no overhead wires. Seen at a three-quarter angle from above so its whole length and "
        "the benches inside show."),
    "res-handcart-built": ("the producer's trolley, tried in the built style", 900,
        "A flat platform hand trolley, the kind a workshop moves work on: a low rectangular deck of six copper-brown planks "
        "with clear gaps between them, in a deep-teal steel frame with a bolt head at each corner, on four small cream wheels "
        "in square brackets. At one end an upright push handle: two square deep-teal posts joined by one square cross bar at "
        "the top and a second halfway up. A low cream lip along the two long edges of the deck. Empty: nothing on it."),
    # The first two briefs for the crates and the transformer each FAILED on TRELLIS, twice (the worker ended with no
    # error given, as it did five times on the chart cabinet): an open box with hand slots cut through its walls, and
    # rows of thin fins with gaps between. Kept here, under these names, with their pictures, as what not to ask for.
    "res-crates-built-open": ("the crates, first brief: open-topped, with hand slots (TRELLIS failed on it twice)", 900,
        "A stack of three wooden shipping crates: two side by side and one on top, set slightly askew. Each crate is built "
        "of warm copper-brown planks with clear gaps, framed with cream battens along every edge and one diagonal cream brace "
        "across each side, square corner plates in deep teal with a bolt head in each, and one broad pale sage-green band "
        "painted round the middle. The top crate has NO lid: it is open, and its plank floor and the inside of its walls can "
        "be seen. Rope handles are left out; each crate has a cut-out hand slot in two sides."),
    "res-transformer-built-fins": ("the transformer, first brief: rows of thin fins (TRELLIS failed on it twice)", 1500,
        "An electricity transformer for a small power house: a tall rectangular deep-teal steel tank made of flat riveted "
        "plates, standing on a cream concrete plinth with a chamfered edge. Along both long sides a row of flat, square-edged "
        "cooling fins like the leaves of a radiator, with clear gaps between them. On its flat top three cream insulators, "
        "each a short stack of four square-edged discs on a square base, in a row. On the front a square cream control box "
        "with a hinged door, a square handle, and one round dial with a sun-yellow hand, painted flat; below it a tomato-red "
        "square warning plate with nothing written on it. A copper-brown lifting lug at each top corner."),
    "res-crates-built": ("the staging yard's crates, tried in the built style", 900,
        "A stack of three wooden shipping crates: two side by side and one on top, set slightly askew. Each crate is a "
        "solid closed box built of warm copper-brown planks with a clear groove between planks, framed with cream battens "
        "along every edge and one diagonal cream brace across each side, a square deep-teal corner plate with one bolt "
        "head at every corner, and one broad pale sage-green band painted round the middle. Every crate has its lid on: a "
        "flat plank lid with two cream battens across it. No holes, no slots, no openings anywhere: every side is solid."),
    "res-transformer-built": ("the power house's transformer, tried in the built style", 1500,
        "An electricity transformer for a small power house: a tall rectangular deep-teal steel tank made of flat riveted "
        "plates, standing on a cream concrete plinth with a chamfered edge. On each long side five thick, square-edged "
        "cooling ribs stand proud of the tank like fat steps, each as thick as a brick, with only a shallow groove between "
        "them: solid ribs, not thin fins, no deep gaps. On its flat top three cream insulators in a row, each a short solid "
        "stack of three thick square-edged discs on a square base. On the front a square cream control box with a hinged "
        "door, a square handle, and one round dial with a sun-yellow hand, painted flat; below it a tomato-red square "
        "plate with nothing written on it. A solid copper-brown lifting block at each top corner, with no hole through it."),
}
BUILT_PEOPLE = {
    "res-sculptor-built": ("the sculptor, tried in the built style", 1.8,
        "A sculptor as a carved wooden figure: a broad, strong, gentle man with a bald head and a thick square-cut grey moustache. "
        "A heavy bib apron in terracotta orange from chest to knee, with a square chest pocket, two straps over the shoulders "
        "that cross at the back, and a tie at the waist, and two pale clay-grey smears painted on it; under it a mid-blue shirt "
        "with a collar and the sleeves rolled above the elbow in a thick cuff, so his strong forearms are bare; plain dark "
        "chocolate-brown trousers with a turn-up; tan work boots with thick soles. His bald head and face are a big pale peach "
        "block, the lightest thing on him."),
}
# How a piece is cleaned when the usual way does not suit it. The usual way (a skin a 120th of the piece fine, smoothed)
# was tuned on fat shapes: on the open tram's thin knee-high walls it leaves them wavy and the paint smeared. A finer
# skin, left unsmoothed, with twice the triangles and a 512 px picture keeps them flat and crisp (measured 2026-12-07:
# evidence/resort/style-trial/). Small solid things (the handcart, at 900 triangles) are better the usual way: their
# plank gaps read as paint, and carving them costs triangles and tears.
# A solid angular thing with broad faces (the transformer) keeps its edges crisper with the finer, unsmoothed skin at
# the same triangles and the same picture.
CLEAN_AS = {"res-tram-built": ["--voxels", "220", "--shape", "lumps", "--tex", "512", "--bake", "2048"],
            "res-transformer-built": ["--voxels", "220", "--shape", "lumps"]}
THINGS.update(BUILT_THINGS)
PEOPLE.update(BUILT_PEOPLE)


def prompt_for(name: str) -> str:
    if name in BUILT_PEOPLE:
        return HEAD + SHEET_H.replace("hands level", "square hands level") + PEOPLE[name][2] + " " + BUILT_BODY + BUILT["figure"] + GREY
    if name in BUILT_THINGS:
        return HEAD + BUILT["things"] + THINGS[name][2] + BUILT["rules"]
    return HEAD + (person(PEOPLE[name][2]) if name in PEOPLE else TOY + THINGS[name][2] + RULES)


def sheet_name(name: str) -> str:
    """A person's picture and raw mesh are named <who>-sheet, the way every T-pose sheet in the cottage is."""
    return name + "-sheet" if name in PEOPLE else name


def write() -> None:
    os.makedirs(PROMPTS, exist_ok=True)
    for name in list(PEOPLE) + list(THINGS):
        with open(os.path.join(PROMPTS, sheet_name(name) + ".txt"), "w") as f:
            f.write(prompt_for(name) + "\n")
    doc = {"about": "The resort's people and things made by TRELLIS (resort/pieces.py). The gallery's #/resort reads the made ones from resort/manifest.json.",
           "people": {n: {"who": who, "height_m": tall, "picture": sheet_name(n)} for n, (who, tall, _) in PEOPLE.items()},
           "things": {n: {"where": where, "triangles": tris} for n, (where, tris, _) in THINGS.items()}}
    json.dump(doc, open(os.path.join(HERE, "pieces.json"), "w"), indent=1)
    print(f"WROTE {len(PEOPLE)} people and {len(THINGS)} things: resort/prompts/, resort/pieces.json")


def small(name: str) -> None:
    os.makedirs(os.path.join(PICTURES, "small"), exist_ok=True)
    subprocess.run(["sips", "-Z", "512", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(PICTURES, name + ".png"),
                    "--out", os.path.join(PICTURES, "small", name + ".jpg")], capture_output=True, check=True)


def draw_all(names: list, again: bool = False) -> None:
    todo = [n for n in names if again or not os.path.exists(os.path.join(PICTURES, sheet_name(n) + ".png"))]

    def one(name):
        try:
            draw(sheet_name(name), prompt=prompt_for(name))
            small(sheet_name(name))
            print(f"DRAWN {sheet_name(name)}", flush=True)
        except Exception as error:  # noqa: BLE001  (one failed picture must not stop the rest)
            print(f"FAILED {name} {str(error)[:400]}", flush=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, todo))


def sheet() -> None:
    names = [sheet_name(n) for n in list(PEOPLE) + list(THINGS) if os.path.exists(os.path.join(PICTURES, "small", sheet_name(n) + ".jpg"))]
    if not names:
        return
    cols = 7
    listing = os.path.join(HERE, ".sheet.txt")
    with open(listing, "w") as f:
        f.writelines(f"file '{os.path.join(PICTURES, 'small', n + '.jpg')}'\nduration 1\n" for n in names)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", listing, "-vf",
                    f"scale=256:256,tile={cols}x{math.ceil(len(names) / cols)}", "-frames:v", "1", "-q:v", "4", os.path.join(HERE, "sheet.jpg")], check=True)
    os.remove(listing)
    print(f"SHEET {len(names)} pictures, resort/sheet.jpg")


def used() -> int:
    return len(meshes.ledger()) - GRANT_FROM


def trellis(names: list) -> None:
    env = next((p for p in (os.path.join(REPO, ".env"), os.path.join(meshes.MAIN, ".env")) if os.path.exists(p)), None)
    if not env:
        raise SystemExit("no .env with the RunPod key here or in the main checkout")
    print(f"GRANT {used()} of the resort's {GRANT} jobs used before this", flush=True)
    meshes.trellis([sheet_name(n) for n in names], env, limit=GRANT_FROM + GRANT)
    print(f"GRANT {used()} of the resort's {GRANT} jobs used now", flush=True)


def clean_thing(name: str) -> None:
    """A thing's raw mesh to a small painted piece: clean.py's defaults (the sound skin, collapse, the painted look)."""
    raw = os.path.join(meshes.RAW, name, "mesh.glb")
    if not os.path.exists(raw):
        return
    os.makedirs(MESHES, exist_ok=True)
    out = os.path.join(MESHES, name + ".glb")
    done = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.join(REPO, "scripts", "cottage", "clean.py"), "--", raw, out,
                           *CLEAN_AS.get(name, []),   # (clean.py takes the first of a repeated option, so these come first)
                           "--tris", str(THINGS[name][1]), "--tex", "256", "--bake", "1024", "--look", "painted", "--skin", "auto", "--shape", "smooth",
                           "--unwrap", "89", "--margin", "1.5", "--picture", os.path.join(PICTURES, name + ".png")], capture_output=True, text=True)
    line = next((l for l in done.stdout.splitlines() if l.startswith("CLEAN ")), None)
    print(f"CLEAN {name} " + (line[6:200] if line else "FAILED " + (done.stdout[-300:] + done.stderr[-300:])), flush=True)


def figure(name: str) -> None:
    """A person's T-pose mesh cleaned (painted, 3,000 triangles), then given the pipeline's skeleton and walk."""
    raw = os.path.join(meshes.RAW, sheet_name(name), "mesh.glb")
    if not os.path.exists(raw):
        return
    who = name.removeprefix("res-")
    folder = os.path.join(FIGURES, who)
    os.makedirs(folder, exist_ok=True)
    low = os.path.join(folder, "lowpoly.glb")
    done = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.join(REPO, "scripts", "cottage", "clean.py"), "--", raw, low,
                           "--tris", "3000", "--tex", "256", "--bake", "1024", "--look", "painted", "--painted-light", "0.35", "--skin", "auto", "--shape", "smooth",
                           "--unwrap", "89", "--margin", "1.5", "--height", str(PEOPLE[name][1]), "--yaw", str(TURNED.get(name, 0)),
                           "--picture", os.path.join(PICTURES, sheet_name(name) + ".png")],
                          capture_output=True, text=True)
    line = next((l for l in done.stdout.splitlines() if l.startswith("CLEAN ")), None)
    print(f"CLEAN {name} " + (line[6:200] if line else "FAILED " + (done.stdout[-300:] + done.stderr[-300:])), flush=True)
    if not line:
        return
    done = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(REPO, "scripts", "cottage", "rig_figure.py"), "--",
                           low, os.path.join(folder, who + "-walk.glb")], capture_output=True, text=True)
    line = next((l for l in done.stdout.splitlines() if l.startswith("RIGGED")), None)
    print(f"RIG {name} " + (line[:240] if line else "FAILED " + (done.stdout[-400:] + done.stderr[-400:])), flush=True)


def main() -> None:
    args = sys.argv[1:]
    names = [a for a in args if not a.startswith("--")]
    every = list(PEOPLE) + list(THINGS)
    for n in names:
        if n not in every:
            raise SystemExit(f"{n} is not one of the resort's pieces: " + ", ".join(every))
    write()
    if "--draw" in args:
        draw_all(names or every, again="--again" in args)
        sheet()
    elif "--sheet" in args:
        sheet()
    elif "--plan" in args:
        print(f"GRANT {used()} of the resort's {GRANT} jobs used so far")
        meshes.plan([sheet_name(n) for n in (names or every)])
    elif "--trellis" in args:
        if not names:
            raise SystemExit("--trellis needs the names to send. It is PAID; --plan says what it would cost")
        trellis(names)
    elif "--clean" in args:
        with ThreadPoolExecutor(2) as pool:  # at most two Blenders at once
            list(pool.map(clean_thing, [n for n in (names or list(THINGS)) if n in THINGS]))
    elif "--figures" in args:
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(figure, [n for n in (names or list(PEOPLE)) if n in PEOPLE]))


if __name__ == "__main__":
    main()
