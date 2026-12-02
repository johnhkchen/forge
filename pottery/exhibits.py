"""The pottery gallery's exhibits: 24 pieces, each made to test ONE thing about the pipeline, and two studio pieces.
The Codex pictures are free; nothing here sends a TRELLIS or RunPod job.

    python3 pottery/exhibits.py                 # the list; the prompts into pottery/prompts/<name>.txt; pottery/exhibits.json
    python3 pottery/exhibits.py --draw [names]  # FREE: Codex pictures into cottage/pictures/<name>.png (+ small/<name>.jpg)
    python3 pottery/exhibits.py --sheet         # the contact sheet, pottery/sheet.jpg (each picture with its number and variable)

This file is the one source for each piece: its plinth row, the variable on its label, the hypothesis, its size in the
world, its greybox shape until it has a mesh, and the prompt. pottery/make_level.py reads exhibits.json to set the
gallery out; pottery/GALLERY.md explains it. The pictures follow the cottage's conventions (scripts/cottage/draw.py):
one object, white ground, three-quarter view from above, soft shadowless light. A series (the vase, the jar, the jug)
shares one shape sentence word for word, so only the variable changes from piece to piece.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts", "cottage"))
from draw import HEAD, RULES as TOY_RULES, STYLE as TOY_STYLE  # noqa: E402

PROMPTS = os.path.join(HERE, "prompts")
PICTURES = os.path.join(REPO, "cottage", "pictures")
MAIN = os.environ.get("FORGE_MAIN", "/Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude")
USD_A_JOB, USD_COLD = 0.03, 0.09

# ---------- the words every pottery picture shares ----------
POT = ("A photo of ONE handmade studio-pottery piece for a cozy toy world: chunky, sturdy and thick-walled, with a clear, "
       "simple silhouette. ")
FIG = ("A photo of ONE glazed earthenware figurine in the spirit of 19th-century English Staffordshire folk figures: chunky "
       "and simply modelled, bold flat glaze colours, standing on a thick round base that is part of it. A big head, about a "
       "quarter of its height, with a simple stamped face: two dot eyes, painted brows, a small painted mouth. Short, sturdy "
       "proportions, arms held a little away from the body, the hands rounded like mittens. ")
FRAME = ("\n\nRules for the whole picture: ONE object, alone, whole and centred, with an empty margin on every side, filling "
         "about 75% of the square image, seen from a three-quarter view from above (about 30 degrees down), so its top and its "
         "depth read. Plain, pure white background. Soft, even, shadowless studio light: no cast shadows, no dark side, no "
         "ground plane. No stray small items beside it. Sharp focus.")
# what every picture also says, unless that is the very thing a piece tests
MATTE = " Every surface is matte: no shine, no highlights, no reflections."
SOLID = " Nothing thin anywhere: handles, knobs, rims and feet are fat and rounded."
OPAQUE = " Nothing transparent."
NOTEXT = " No text, letters, numbers or logos."

# ---------- the three shapes a series shares, word for word ----------
VASE = ("A tall, round-bellied baluster vase, about twice as tall as it is wide: a wide round foot, a full rounded belly, a "
        "short neck and a fat rolled lip. A band of five big, simple leaves goes round the widest part of the belly. ")
JAR = ("A round lidded ginger jar, about as tall as it is wide: a full round shoulder, a short straight neck, and a domed lid "
       "with a fat round knob. ")
JUG = ("A round-bellied pouring jug, about as tall as it is wide, with a pinched pouring lip, glazed one even mustard-yellow "
       "all over. ")

# ---------- greybox shapes until a mesh exists: tiers of (half-width as a share of the footprint, top as a share of the height) ----------
SHAPES = {
    "vase": [[0.55, 0.08], [0.85, 0.25], [1.0, 0.55], [0.75, 0.75], [0.42, 0.9], [0.6, 1.0]],
    "jar": [[0.7, 0.08], [1.0, 0.55], [0.85, 0.72], [0.5, 0.8], [0.78, 0.92], [0.25, 1.0]],
    "jug": [[0.62, 0.1], [0.92, 0.6], [0.66, 0.85], [0.8, 1.0]],
    "bowl": [[0.45, 0.2], [0.85, 0.6], [1.0, 1.0]],
    "bottle": [[0.8, 0.1], [1.0, 0.55], [0.45, 0.8], [0.3, 1.0]],
    "crock": [[0.9, 0.85], [0.7, 0.93], [0.28, 1.0]],
    "tray": [[1.0, 0.1], [0.38, 0.62], [0.24, 0.8], [0.12, 0.9]],
    "figure": [[0.9, 0.1], [0.5, 0.5], [0.72, 0.72], [0.4, 0.76], [0.58, 1.0]],
    "toby": [[0.85, 0.08], [1.0, 0.55], [0.8, 0.82], [1.0, 0.9], [0.6, 1.0]],
    "haniwa": [[1.0, 0.14], [0.62, 0.68], [0.45, 0.75], [0.58, 1.0]],
    # round two
    "urn": [[0.6, 0.1], [1.0, 0.55], [0.75, 0.85], [0.7, 1.0]],
    "gourd": [[0.7, 0.1], [1.0, 0.4], [0.5, 0.6], [0.72, 0.8], [0.3, 1.0]],
    "mug": [[0.9, 1.0]],
    "teapot": [[0.7, 0.1], [1.0, 0.6], [0.6, 0.8], [0.25, 1.0]],
    "plate": [[0.55, 0.35], [1.0, 1.0]],
    "still2": [[1.0, 0.12], [0.6, 0.7], [0.35, 1.0]],
    "open": [[0.7, 0.08], [1.0, 0.55], [0.85, 0.72], [0.55, 0.85]],
}

# The rows of plinths (the gallery's "rooms"). Order is the order of the numbers on the labels.
ROWS = {
    "ladder": "The relief ladder: one vase, carved four ways and painted",
    "jar": "One jar, eight ways: glaze, accident and pattern scale",
    "form": "Thin, hollow, clear and written",
    "still": "The fused still life",
    "figures": "The figure garden: toon rules, tested in clay",
    # the second wing: round two, each piece testing a rule from round one (pottery/GALLERY.md, "The second wing")
    "fixes": "Second wing: the fixes, proven",
    "blocks": "Second wing: colour blocks at the whole-place size, and paint on new shapes",
    "thin": "Second wing: lumps against quads, and a teapot",
    "still2": "Second wing: still lifes at 300 triangles a thing",
    "inside": "Second wing: insides and tops",
}
RETRIES = ["pot-jar-sgraffito", "pot-bottle-glass"]
ROUND2 = ["fixes", "blocks", "thin", "still2", "inside"]   # round one's two that did not come back: their plinths move to the second wing

# name: row, title, variable, hypothesis, (w, d, h) in metres in the world, greybox shape, greybox colour, prompt, a picture shown to Codex
E = {}


def exhibit(name, row, title, variable, hypothesis, size, shape, proxy, prompt, ref=None, control=None):
    E[name] = {"row": row, "title": title, "variable": variable, "hypothesis": hypothesis, "w": size[0], "d": size[1], "h": size[2],
               "shape": shape, "proxy": proxy, "prompt": prompt, "ref": ref, "control": control, "tries": 1}


SAGE = "The whole vase, leaves and all, is glazed ONE soft sage-green, "
exhibit("pot-vase-deep", "ladder", "Deep relief", "relief depth: deep (a tenth of the vase's width)",
        "Survives at Visit and keeps its silhouette bumps at Plan: the leaves read even in one colour.", (0.5, 0.5, 0.9), "vase", "#9fb99a",
        POT + VASE + "The leaves are carved in DEEP bold relief: each leaf stands proud of the surface by about a tenth of the vase's width, with deep cuts round it, like a carved stone frieze. " + SAGE + "so the pattern is made by shape alone." + MATTE + SOLID + OPAQUE + NOTEXT)
exhibit("pot-vase-medium", "ladder", "Medium relief", "relief depth: medium (a twentieth of the width)",
        "Survives at Visit as soft lumps the outline and the banded light pick out; gone at Plan.", (0.5, 0.5, 0.9), "vase", "#9fb99a",
        POT + VASE + "The leaves are carved in MEDIUM relief: each leaf stands proud of the surface by about a twentieth of the vase's width, with soft rounded edges. " + SAGE + "so the pattern is made by shape alone." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-vase-deep")
exhibit("pot-vase-shallow", "ladder", "Shallow incising", "relief depth: shallow (scratched outlines only)",
        "Lost in the clean-up (the skin smooths it away) unless TRELLIS paints the shadow of the line into the colour.", (0.5, 0.5, 0.9), "vase", "#9fb99a",
        POT + VASE + "The leaves are only INCISED: thin, shallow engraved outlines, no deeper than a scratch, the surface otherwise smooth. " + SAGE + "so the pattern is made by shape alone." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-vase-deep")
exhibit("pot-vase-painted", "ladder", "Painted, not carved", "painted against carved: the same leaves as flat paint",
        "Paint beats carving at Plan (colour survives where small shape does not); at Visit the painted leaves look flat beside the deep ones.", (0.5, 0.5, 0.9), "vase", "#9fb99a",
        POT + VASE + "The leaves are PAINTED flat in dark brown on the soft sage-green glaze; the surface is perfectly smooth, with no carving at all." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-vase-medium")
exhibit("pot-vase-carved-painted", "ladder", "Carved and painted", "paint that follows the carving",
        "The best of both: at Visit the paint lands on the carved leaf because TRELLIS paints and sculpts together; at Plan it reads as the painted one does. The thing that is cheap here and dear by hand.", (0.5, 0.5, 0.9), "vase", "#9fb99a",
        POT + VASE + "The leaves are carved in MEDIUM relief, each standing proud of the surface by about a twentieth of the vase's width, and each raised leaf is painted dark green with cream veins, the paint following the carved shape exactly, on a soft sage-green vase." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-vase-medium")

CELADON = "glazed one pale celadon blue-green"
exhibit("pot-jar-plain", "jar", "The plain jar (the control)", "none: the jar every other jar is compared with",
        "Comes through whole: a round lidded jar is the easiest thing there is. Its knob may melt into the lid.", (0.55, 0.55, 0.6), "jar", "#b9d3c6",
        POT + JAR + "Thrown evenly and symmetrical, " + CELADON + " all over, with nothing else on it." + MATTE + SOLID + OPAQUE + NOTEXT)
exhibit("pot-jar-wonky", "jar", "Wonky on purpose", "symmetry: deliberately idiosyncratic",
        "The wobble survives (it is silhouette) and reads as charm, not error; the clean-up's even grid of squares does not straighten it.", (0.55, 0.55, 0.6), "jar", "#b9d3c6",
        POT + JAR + "But deliberately wonky and idiosyncratic: it leans to one side, its belly is pushed in by two deep thumb dents, its lid sits a little crooked and its lip is wavy. " + CELADON.capitalize() + " all over, with nothing else on it." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-jar-plain")
exhibit("pot-jar-glossy", "jar", "Glossy glaze", "glossy against matte",
        "The shine is painted into the colour as white blobs that stay put while the renderer's light moves: wrong in three of the four views and at dusk. Matte is right.", (0.55, 0.55, 0.6), "jar", "#b9d3c6",
        POT + JAR + "Thrown evenly and symmetrical, " + CELADON + " all over in a high-GLOSS glaze, shiny as glass, with bright white highlights and soft reflections on it." + SOLID + OPAQUE + NOTEXT, control="pot-jar-plain")
exhibit("pot-jar-drips", "jar", "Drips", "a glaze drip: thick dark glaze run down over the pale",
        "Fat drips survive at Visit as colour tongues (and a little relief); at Plan the dark top against the pale foot is what is left.", (0.55, 0.55, 0.6), "jar", "#b9d3c6",
        POT + JAR + "Thrown evenly and symmetrical, " + CELADON + ", with a thick dark-brown glaze poured over the lid and shoulder that has run down in six fat, rounded drips, stopping halfway down." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-jar-plain")
exhibit("pot-jar-crackle", "jar", "Crackle", "a fine dark crackle network",
        "Turns to grey mush at 256 pixels and to a flat darker celadon at 128: fine lines are below what a small texture can hold.", (0.55, 0.55, 0.6), "jar", "#b9d3c6",
        POT + JAR + "Thrown evenly and symmetrical, " + CELADON + " all over, with a fine network of thin dark crackle lines all through the glaze." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-jar-plain")
exhibit("pot-jar-speckle", "jar", "Speckle", "fine flecks: iron speckle",
        "Speckle turns to mush: the average colour survives, the flecks do not, and the clean-up's palette may drop them on purpose.", (0.55, 0.55, 0.6), "jar", "#b9d3c6",
        POT + JAR + "Thrown evenly and symmetrical, " + CELADON + " all over, dense with small dark-brown iron specks, like speckled stoneware." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-jar-plain")
exhibit("pot-jar-blocks", "jar", "Big blocks", "pattern scale: big blocks of colour",
        "Survives everywhere: the dark lower half, the pale lid and the three dots are the two or three blocks Plan keeps.", (0.55, 0.55, 0.6), "jar", "#b9d3c6",
        POT + JAR + "Thrown evenly and symmetrical, " + CELADON + ", decorated in big bold blocks of dark brown: the whole lower half dark brown, and three big round dark-brown dots on the pale shoulder." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-jar-sgraffito")
exhibit("pot-jar-sgraffito", "jar", "Fine sgraffito", "pattern scale: the same two colours as fine scratched lines",
        "Goes to an even brown-green blur at both sizes. The same two colours as the big blocks, so only the scale changed.", (0.55, 0.55, 0.6), "jar", "#b9d3c6",
        # (the first picture came out nearly all brown and a taller shape: asked again for the same jar, half pale and half dark)
        POT + JAR + "Thrown evenly and symmetrical, " + CELADON + ", decorated all over with a FINE sgraffito drawing in dark brown: hundreds of thin lines, tiny leaves and fine cross-hatching, "
        "about as much pale celadon showing as dark brown, so from a distance it is an even mix of the two. The same squat jar shape, lid and knob as a plain ginger jar." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-jar-blocks")

exhibit("pot-jug-thick", "form", "Thick handle", "handle thickness: fat (a fifth of the jug's height)",
        "Survives TRELLIS and the clean-up as a real loop with a hole through it.", (0.6, 0.45, 0.55), "jug", "#d9a441",
        POT + JUG + "On its side is ONE fat loop handle, as thick as a thumb (about a fifth of the jug's height), joined broadly to the jug at both ends, with a clear hole through it." + MATTE + OPAQUE + NOTEXT)
exhibit("pot-jug-thin", "form", "Thin handle", "handle thickness: thin (a twentieth of the height)",
        "Fails: TRELLIS gives it but the clean-up's skin either closes the hole into a fin or loses the handle.", (0.6, 0.45, 0.55), "jug", "#d9a441",
        POT + JUG + "On its side is ONE thin, delicate loop handle, as thin as a pencil (about a twentieth of the jug's height), joined to the jug at two small points, with a clear hole through it." + MATTE + OPAQUE + NOTEXT, control="pot-jug-thick")
exhibit("pot-bowl-open", "form", "Open bowl, painted inside", "an interior: the picture only seen from above",
        "The camera looks down at 30 degrees, so the inside of the bowl is its face. TRELLIS keeps the hollow; the coarse skin may fill it.", (0.8, 0.8, 0.3), "bowl", "#efe6cf",
        POT + "A wide, open serving bowl, about three times as wide as it is tall, on a short foot ring, with a fat rolled rim. The OUTSIDE is plain cream. The INSIDE is painted with one big, bold cobalt-blue fish curling round the bowl and filling it, so the picture is seen from above." + MATTE + SOLID + OPAQUE + NOTEXT)
exhibit("pot-bottle-glass", "form", "Glass", "transparency",
        "Fails: TRELLIS makes the glass solid and paints in what it saw through it, or leaves holes. The rules paint glass opaque; this checks that rule.", (0.45, 0.45, 0.6), "bottle", "#cfe3d2",
        POT.replace("studio-pottery piece", "glass bottle vase").replace(" and thick-walled", "") + "A round bottle vase of clear, see-through pale-green glass, with a fat round body and a short neck, half full of clear water: the water line and the far side of the bottle show through the glass. Glossy, with a few bright highlights." + SOLID + NOTEXT)
exhibit("pot-crock-lettered", "form", "Lettering", "letters: a word on the front",
        "Fails at Plan (2 or 3 pixels a letter) and comes out as wobbly marks at Visit. Big letters are the kindest case.", (0.5, 0.5, 0.6), "crock", "#ece2c6",
        POT + "A fat, straight-sided storage crock in cream stoneware with a domed lid and a fat knob, with the word TEA lettered on its front in big, bold, dark-blue capital letters that fill the middle band of the crock." + MATTE + SOLID + OPAQUE)

exhibit("pot-tea-tray", "still", "Tea for two, in one piece", "several things fused into one mesh",
        "Cheap here: one mesh, one draw, the tray holds them together. The spout and cup handles are the parts at risk.", (1.0, 1.0, 0.45), "tray", "#a9c39a",
        POT + "A tea set standing on a round wooden tray, all fused into one piece: a fat round teapot with a short thick spout, a fat loop handle and a lid with a round knob; two round cups with fat handles on saucers; and a small round sugar bowl with a lid. The pots are glazed sage-green and cream; the tray is warm brown wood. Every piece stands on the tray and touches its neighbours." + MATTE + SOLID + OPAQUE + NOTEXT)

ROOSEVELT_REF = os.path.join(MAIN, "runs", "2026-11-20T14-02-45-roosevelt-wrestler-1890s", "card.jpg")
FACE_ROOSEVELT = ("It is a fond, respectful portrait of the cheerful outdoorsman in the reference picture: a sturdy man with short "
                  "brown hair, round spectacles and a big brown moustache, smiling. ")
exhibit("fig-roosevelt-camp", "figures", "Roosevelt in camp clothes", "costume seams: collar, cuffs, braces, belt and boot tops",
        "Reads as him at Plan from colour blocks alone; at Visit the seams make each limb a separate piece, the joints a rig would need.", (0.7, 0.55, 1.6), "figure", "#c8b48a",
        FIG + FACE_ROOSEVELT + "He wears camp clothes: a khaki camp shirt with a turned-down collar and buttoned cuffs, dark braces over the shoulders, a wide brown belt, brown trousers, and tall brown boots with turned-down boot tops. Every seam (collar, cuffs, braces, belt, boot tops) is a bold raised ridge in a contrasting colour." + MATTE + SOLID + OPAQUE + NOTEXT,
        ref=ROOSEVELT_REF)
exhibit("fig-roosevelt-singlet", "figures", "Roosevelt in his singlet", "no seams: bare arms and legs",
        "Bare limbs are one smooth tube from shoulder to wrist: they read at Plan as well as the camp clothes, but give a rig nowhere to bend that hides the join.", (0.7, 0.55, 1.6), "figure", "#2f3a6b",
        FIG + FACE_ROOSEVELT + "He wears his old wrestling outfit: a dark navy wrestling singlet that leaves his arms and shoulders bare, and plain dark wrestling boots. No collar, cuffs, braces or belt: smooth bare skin from shoulder to wrist and from the singlet to the boots." + MATTE + SOLID + OPAQUE + NOTEXT,
        ref=ROOSEVELT_REF, control="fig-roosevelt-camp")
exhibit("fig-santa", "figures", "Santa (every rule at once)", "all six toon rules together",
        "The reference: a rigid decorated coat, belt and cuffs as seams, mittens, legs hidden by the long coat, a bobble that could swing, a big head. Should be the clearest figure at every size.", (0.75, 0.6, 1.6), "figure", "#b5483f",
        FIG + "An original folk Santa Claus, as in the reference picture: a long red coat with white trim reaching to his knees and hiding his legs, a wide black belt with a gold buckle, white cuffs, red mittens, black boots with turned-down tops, a full white beard sculpted as one solid shape, and a red hat whose white bobble hangs down to one side." + MATTE + SOLID + OPAQUE + NOTEXT,
        ref=os.path.join(REPO, "evidence", "concepts", "santa", "offduty.jpg"))
exhibit("fig-toby-pirate", "figures", "The captain, as a Toby jug", "a big rigid head with a stamped face",
        "The face is most of the piece, so it survives where a figure's face would not: eye patch and beard read at Plan.", (0.8, 0.7, 1.0), "toby", "#334a6b",
        "A photo of ONE glazed earthenware Toby jug, chunky and simply modelled with bold flat glaze colours. " + "A seated, stout sailor-captain whose whole body is the jug, as a fond portrait of the man in the reference picture: a black tricorn hat with gold trim forming the jug's rim, a big head that is most of the jug, a simple stamped face with one black eye patch, a dark beard and a smile, a navy coat with big brass buttons, hands resting on his knees, and a fat loop handle at his back." + MATTE + SOLID + OPAQUE + NOTEXT,
        ref=os.path.join(MAIN, "runs", "2026-11-20T13-52-46-stocky-pirate-deckhand", "card.jpg"))
exhibit("fig-haniwa-ninja", "figures", "The ninja, as haniwa", "a face cut as holes, not painted",
        "The eye slot is a real hole, so it is a shadow in every light and every view; but the clean-up may close it, where paint would have stayed.", (0.6, 0.6, 1.4), "haniwa", "#c27a52",
        "A photo of ONE ancient-Japanese-style haniwa figure in unglazed, matte, orange-brown terracotta, all one colour with no paint at all, as a fond portrait of the hooded figure in the reference picture: a hollow cylinder body that widens to a flared round base (no legs), two short stubby arms, and a round hooded head whose face is ONE wide cut-out slot for the eyes, a dark hole right through, like his mask." + MATTE + SOLID + OPAQUE + NOTEXT,
        ref=os.path.join(MAIN, "runs", "2026-11-20T13-52-48-shadow-ninja", "card.jpg"))

# ---------- round two: the second wing. Each piece tests a rule from round one (the rule's number in GALLERY.md) ----------
exhibit("fig-roosevelt-camp-v2", "fixes", "Roosevelt in camp clothes, in contrast", "rule 3: each costume part its own value (the same seams)",
        "Reads at 8 px/m where the first one was brown mush: a pale shirt, dark trousers and braces, black boots make three clean blocks. The seams still split him into pieces at 32 px/m.", (0.7, 0.55, 1.6), "figure", "#e8dcc0",
        FIG + FACE_ROOSEVELT + "He wears camp clothes: a PALE CREAM camp shirt with a turned-down collar and buttoned cuffs, DARK NAVY braces over the shoulders, a dark navy belt, DARK NAVY trousers, and BLACK boots with turned-down cream boot tops. Every seam (collar, cuffs, braces, belt, boot tops) is a bold raised ridge, and each part of the costume is a strongly different colour from the part next to it: light shirt, dark trousers." + MATTE + SOLID + OPAQUE + NOTEXT,
        ref=ROOSEVELT_REF, control="fig-roosevelt-camp")
exhibit("fig-toby-pirate-v2", "fixes", "The captain's Toby jug, with a light face", "rule 4: the face the palest thing on the piece",
        "The face reads at 32 px/m and is a pale patch at 8, where the first jug's face was lost in the navy.", (0.8, 0.7, 1.0), "toby", "#e9d2b8",
        "A photo of ONE glazed earthenware Toby jug, chunky and simply modelled with bold flat glaze colours. A seated, stout sailor-captain whose whole body is the jug, as a fond portrait of the man in the reference picture: a black tricorn hat with gold trim forming the jug's rim, a big head that is most of the jug, and a simple stamped face with one black eye patch. The FACE is glazed a very pale ivory, almost white, the palest and biggest light area on the whole jug, lighter than anything else on it; his dark beard is trimmed very short, just a thin dark line along the jaw, so the big pale cheeks, nose and forehead fill the front of the jug. No white collar. A mid-blue coat with big brass buttons, hands resting on his knees, and a fat loop handle at his back." + MATTE + SOLID + OPAQUE + NOTEXT,
        ref=os.path.join(MAIN, "runs", "2026-11-20T13-52-46-stocky-pirate-deckhand", "card.jpg"), control="fig-toby-pirate")

URN = "A big round-bellied storage urn, about as tall as it is wide, with a wide short neck and a rolled lip, no handles. "
exhibit("pot-urn-two", "blocks", "Two blocks", "rule 2: two colours, strongly apart",
        "Reads at 8 px/m as two blocks, black over white: the best a pot can do at the whole-place size.", (0.6, 0.6, 0.75), "urn", "#d9d4c8",
        POT + URN + "Glazed in just TWO colours in two big blocks: the top half glossless black, the bottom half chalk white, meeting in one clean line round the belly." + MATTE + SOLID + OPAQUE + NOTEXT)
exhibit("pot-urn-three", "blocks", "Three blocks", "rule 2: three colours, strongly apart",
        "Reads at 8 px/m as three bands, one pixel row or two each: three is the most the whole-place size holds.", (0.6, 0.6, 0.75), "urn", "#c45a3c",
        POT + URN + "Glazed in THREE colours in three big horizontal bands: a brick-red neck and shoulder, a cream belly, and a black foot, each band a third of the urn." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-urn-two")
exhibit("pot-urn-low", "blocks", "Three close colours", "rule 2's other half: three bands close in value",
        "The control: the same three bands in three browns go to one brown at 8 px/m, as the first camp Roosevelt did.", (0.6, 0.6, 0.75), "urn", "#8a6a4a",
        POT + URN + "Glazed in three colours in three big horizontal bands, all CLOSE in value: a mid tan neck and shoulder, a mid brown belly, and a slightly darker brown foot, each band a third of the urn." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-urn-three")
exhibit("pot-jar-scales", "blocks", "The lizardkin's scales", "rule 2 as a pattern: big repeated scales in two greens",
        "Scales the size of a palm (about eight round the jar) read at 32 px/m as a pattern and at 8 px/m as a dark-and-light green blur; smaller scales would be speckle.", (0.55, 0.55, 0.8), "jar", "#4f8a4a",
        POT + "A tall rounded jar with a short neck and a domed lid with a fat knob, glazed in the lizardkin's own style: big overlapping scales, each scale as big as a palm (about eight scales round the jar), alternating DARK green and LIGHT green so neighbouring scales differ strongly, with a pale cream lid." + MATTE + SOLID + OPAQUE + NOTEXT)
exhibit("pot-gourd-painted", "blocks", "A painted gourd", "rule 1 on a new shape: paint on a narrow, double-curved form",
        "The painted spiral survives as it did on the vase, at every size; the gourd's waist survives as outline.", (0.5, 0.5, 0.75), "gourd", "#e9e4d8",
        POT + "A gourd-shaped bottle: a big round bottom bulb, a narrow waist, a smaller round upper bulb and a short neck. White, painted with ONE big bold dark-blue spiral band winding from the foot to the neck, as wide as a thumb." + MATTE + SOLID + OPAQUE + NOTEXT)

MUG = "A straight-sided drinking mug, a little taller than it is wide, glazed one even cobalt blue, with ONE thin, delicate loop handle (about a twentieth of the mug's height thick), joined at two small points, with a clear hole through it."
exhibit("pot-mug-thin", "thin", "Thin handle, cleaned as lumps", "rule 6: the clean-up, one mesh cleaned two ways (this one: lumps)",
        "The handle survives close up, a one-pixel line at 32 px/m, as the thin jug's did.", (0.45, 0.35, 0.45), "mug", "#2f5fa8",
        POT.replace("chunky, sturdy and thick-walled", "sturdy") + MUG + MATTE + OPAQUE + NOTEXT)
exhibit("pot-mug-thin-quads", "thin", "The same mug, cleaned as quads", "rule 6: the same mesh as the one beside it, cleaned the default way",
        "The handle is gone: the even grid of quads erases it. No new job: it is the lumps mug's raw mesh, cleaned again.", (0.45, 0.35, 0.45), "mug", "#2f5fa8",
        "", control="pot-mug-thin")
E["pot-mug-thin-quads"].update({"tries": 0, "raw": "pot-mug-thin"})
exhibit("pot-teapot", "thin", "A teapot with a real spout", "rule 6 on spout and handle together",
        "Cleaned as lumps, the curved spout and the handle both survive close up; at 32 px/m the spout is a two-pixel nub.", (0.7, 0.5, 0.5), "teapot", "#2f5fa8",
        POT.replace("chunky, sturdy and thick-walled", "sturdy") + "A round teapot glazed cobalt blue with a cream lid: a normal slender curved spout, a thin loop handle on the other side, and a lid with a small round knob." + MATTE + OPAQUE + NOTEXT)

exhibit("pot-still-three", "still2", "Three things, 900 triangles", "rule 9 at its budget: 3 things at 300 triangles each",
        "Reads as a jug, a bowl and a cup, close and at 32 px/m.", (0.9, 0.7, 0.55), "still2", "#c9a46a",
        POT + "Three pots standing together on a small round wooden board, all touching, fused into one piece: a tall jug with a fat handle, a round bowl, and a cup with a fat handle. Glazed mustard, cream and sage." + MATTE + SOLID + OPAQUE + NOTEXT)
exhibit("pot-still-six", "still2", "Six things, 1,800 triangles", "rule 9 at its budget: 6 things at 300 triangles each",
        "Reads like the tea set did at 2,000: each of the six pots its own lump, the thin board lost.", (1.5, 0.8, 0.6), "still2", "#a9c39a",
        POT + "Six pots standing in a row on a long low wooden board, all touching, fused into one piece: a round teapot with a short spout, a tall jug, two cups with fat handles, a round bowl and a small vase. Glazed sage-green, cream and mustard." + MATTE + SOLID + OPAQUE + NOTEXT)

exhibit("pot-jar-open", "inside", "The jar, lid off", "rule 7: an open mouth seen from above (the lid beside it)",
        "The dark inside reads from above as a hole at 32 px/m, which the closed jar never shows; the lid beside it reads as a second lump.", (0.7, 0.55, 0.6), "open", "#b9d3c6",
        POT + JAR + "Glazed pale celadon outside and a deep cobalt blue INSIDE. The lid is OFF: the jar stands open so the blue inside of its mouth shows, and the domed lid lies on its side on the ground next to the jar, touching its foot." + MATTE + SOLID + OPAQUE + NOTEXT, control="pot-jar-plain")
exhibit("pot-plate-painted", "inside", "A painted plate, lying flat", "rule 7 on the flattest shape there is: all top",
        "The painted bird reads from above at 32 px/m as well as the bowl's blue did; the thin rim comes out as a slab.", (0.9, 0.9, 0.12), "plate", "#efe6cf",
        POT + "A big round dinner plate lying flat, with a wide rim, cream, painted in the middle with ONE big bold red-and-blue bird with its wings open, filling the plate." + MATTE + OPAQUE + NOTEXT)

# ---------- the studio's own two pieces (the cottage's toy style, not tests) ----------
STUDIO = {
    "studio-wheel": {"title": "Potter's wheel", "w": 1.0, "d": 0.75, "h": 0.75, "proxy": "#a9764a",
                     "prompt": TOY_STYLE + "A potter's kick wheel: a chunky wooden bench frame with a low seat at one end, a round wheel head on top at the other with one fat lump of grey clay on it, and a fat round wooden flywheel low down between the legs; the legs short and fat." + TOY_RULES},
    "studio-kiln": {"title": "Bottle kiln", "w": 1.75, "d": 1.75, "h": 2.5, "proxy": "#b5674a",
                    "prompt": TOY_STYLE + "A small outdoor bottle kiln: a squat round brick kiln shaped like a fat bottle, wide at the bottom and narrowing to a short round chimney, built of warm red-orange bricks painted as simple courses, with a dark iron arched door at the front showing a glowing orange fire painted on it, opaque. One small stack of fat firewood logs touches its side." + TOY_RULES},
}


# Pale or clear pieces drawn on a plain grey ground. The TRELLIS worker cuts each picture out of its background before
# it makes the mesh; on white it cut away the cream plate, and the clear bottle and the near-white-faced Toby jug failed
# outright (round two). The clean-up reads the ground as the picture's corner colour, so grey is fine for it too.
GREY = {"fig-toby-pirate-v2", "pot-bottle-glass", "pot-plate-painted"}


def prompt_for(name):
    frame = FRAME.replace("Plain, pure white background.", "Plain, flat, even mid-grey background, the same neutral grey everywhere, clearly darker than the object's palest parts.") if name in GREY else FRAME
    return HEAD + (E[name]["prompt"] + frame if name in E else STUDIO[name]["prompt"])


def numbered():
    """The exhibits in label order: by row, as listed."""
    return [n for row in ROWS for n in E if E[n]["row"] == row]


def plan():
    os.makedirs(PROMPTS, exist_ok=True)
    names = [n for n in numbered() if E[n]["tries"]] + list(STUDIO)   # (a piece cleaned again from another's mesh has no picture or job of its own)
    for name in names:
        with open(os.path.join(PROMPTS, name + ".txt"), "w") as f:
            f.write(prompt_for(name) + "\n")
    for k, name in enumerate(numbered(), 1):
        e = E[name]
        print(f"EXHIBIT {k:2d} {name:24s} {e['variable']}")
    jobs = len(names)
    total = jobs * USD_A_JOB + (USD_COLD - USD_A_JOB)
    second = [n for n in numbered() if E[n]["row"] in ROUND2 and E[n]["tries"]]
    print(f"ROUND2 {len(second)} new first tries and {len(RETRIES)} retries: " + " ".join(second + RETRIES))
    out = {"about": "The pottery gallery's exhibits (pottery/exhibits.py). Nothing here has been sent to TRELLIS.", "rows": ROWS,
           "exhibits": {name: {"n": k, **{key: v for key, v in E[name].items() if key not in ("prompt", "ref")},
                               "shape": SHAPES[E[name]["shape"]], "ref": os.path.relpath(E[name]["ref"], REPO) if E[name]["ref"] and E[name]["ref"].startswith(REPO) else (os.path.basename(os.path.dirname(E[name]["ref"])) + "/card.jpg" if E[name]["ref"] else None)}
                         for k, name in enumerate(numbered(), 1)},
           "studio": {name: {k: v for k, v in s.items() if k != "prompt"} for name, s in STUDIO.items()},
           "jobs": jobs, "usd_guess": round(total, 2), "round2_rows": ROUND2, "retries": RETRIES}
    with open(os.path.join(HERE, "exhibits.json"), "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(f"EXHIBITS {len(E)} pieces and {len(STUDIO)} studio pieces: {jobs} first tries, about ${total:.2f} (one cold start)")


def draw(names):
    os.makedirs(os.path.join(PICTURES, "small"), exist_ok=True)

    def one(name):
        ref = E.get(name, {}).get("ref")
        shown = ["-i", ref] if ref and os.path.exists(ref) else []
        flag = "--skip-" + "git-repo-check"
        try:
            out = subprocess.run(["codex", "exec", "--json", flag, "--sandbox", "read-only", "-C", PROMPTS, *shown, "-"], input=prompt_for(name),
                                 capture_output=True, text=True, timeout=900)
        except subprocess.TimeoutExpired:
            print(f"FAILED {name} timed out", flush=True)
            return
        first = (out.stdout.splitlines() or [""])[0]
        thread = json.loads(first).get("thread_id") if first.startswith("{") else None
        made = sorted(glob.glob(os.path.expanduser(f"~/.codex/generated_images/{thread}/*.png")), key=os.path.getmtime) if thread else []
        if not made:
            print(f"FAILED {name} {out.stdout[-300:]} {out.stderr[-300:]}", flush=True)
            return
        shutil.copy(made[-1], os.path.join(PICTURES, name + ".png"))
        subprocess.run(["sips", "-Z", "512", "-s", "format", "jpeg", "-s", "formatOptions", "80", made[-1], "--out", os.path.join(PICTURES, "small", name + ".jpg")],
                       capture_output=True, check=True)
        print(f"DRAWN {name}{' (shown ' + os.path.basename(ref) + ')' if shown else ''}", flush=True)

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(one, names))


CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def sheet(round2=False):
    """Every picture with its number, title and variable, laid out by row: an HTML page pictured by a headless Chrome.
    round2: only the second wing's rows and the two retries, into pottery/sheet-2.jpg."""
    cells, rows_html = 0, []
    rows = {**{r: t for r, t in ROWS.items() if r in ROUND2}, "retries": "Second wing: the two retries from round one"} if round2 else {r: t for r, t in ROWS.items() if r not in ROUND2}
    for row, title in rows.items():
        items = []
        for k, name in enumerate(numbered(), 1):
            if (E[name]["row"] != row) if row != "retries" else (name not in RETRIES):
                continue
            small = os.path.join(PICTURES, "small", E[name].get("raw", name) + ".jpg")
            img = f'<img src="file://{small}">' if os.path.exists(small) else '<div class="none">not drawn</div>'
            items.append(f'<figure>{img}<figcaption><b>{k}. {E[name]["title"]}</b><br>{E[name]["variable"]}</figcaption></figure>')
            cells += 1
        rows_html.append(f"<h2>{title}</h2><div class=row>{''.join(items)}</div>")
    studio = "".join(f'<figure><img src="file://{os.path.join(PICTURES, "small", n + ".jpg")}"><figcaption><b>{s["title"]}</b><br>studio piece</figcaption></figure>'
                     for n, s in STUDIO.items() if os.path.exists(os.path.join(PICTURES, "small", n + ".jpg")))
    if not round2:
        rows_html.append(f"<h2>The studio's own</h2><div class=row>{studio}</div>")
    page = ("<!doctype html><meta charset=utf-8><style>body{margin:16px;font:13px/1.25 -apple-system,Helvetica,sans-serif;background:#f6f2ea;color:#3a332c;width:1608px}"
            "h1{font-size:22px;margin:0 0 4px}h2{font-size:15px;margin:14px 0 6px}.row{display:flex;flex-wrap:wrap;gap:8px}"
            "figure{margin:0;width:192px;background:#fff;border-radius:8px;padding:6px;box-shadow:0 1px 2px #0002}img,.none{width:192px;height:192px;object-fit:contain;display:block}"
            ".none{background:#eee;color:#999;text-align:center;line-height:192px}figcaption{margin-top:4px;min-height:44px}</style>" +
            ("<h1>Seconds, the second wing: round two's Codex pictures (TRELLIS inputs, drawn free)</h1>" if round2 else "<h1>The pottery gallery: the Codex pictures (TRELLIS inputs, drawn free)</h1>") + "".join(rows_html))
    tmp = tempfile.mkdtemp(prefix="pottery-sheet-")
    html, png = os.path.join(tmp, "sheet.html"), os.path.join(tmp, "sheet.png")
    with open(html, "w") as f:
        f.write(page)
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--allow-file-access-from-files", f"--screenshot={png}", "--window-size=1640,%d" % (1960 if round2 else 2330), "file://" + html],
                   capture_output=True, timeout=120)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", os.path.join(HERE, "sheet-2.jpg" if round2 else "sheet.jpg")], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"SHEET pottery/{'sheet-2.jpg' if round2 else 'sheet.jpg'} {cells} exhibits")


if __name__ == "__main__":
    args = sys.argv[1:]
    plan()
    if "--draw" in args:
        draw([a for a in args if not a.startswith("--")] or [n for n in numbered() + list(STUDIO) if (E.get(n, {}).get("tries", 1)) and not os.path.exists(os.path.join(PICTURES, n + ".png"))])
    if "--sheet" in args:
        sheet(round2="--round2" in args)
