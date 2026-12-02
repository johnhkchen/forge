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
}

# The rows of plinths (the gallery's "rooms"). Order is the order of the numbers on the labels.
ROWS = {
    "ladder": "The relief ladder: one vase, carved four ways and painted",
    "jar": "One jar, eight ways: glaze, accident and pattern scale",
    "form": "Thin, hollow, clear and written",
    "still": "The fused still life",
    "figures": "The figure garden: toon rules, tested in clay",
}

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

# ---------- the studio's own two pieces (the cottage's toy style, not tests) ----------
STUDIO = {
    "studio-wheel": {"title": "Potter's wheel", "w": 1.0, "d": 0.75, "h": 0.75, "proxy": "#a9764a",
                     "prompt": TOY_STYLE + "A potter's kick wheel: a chunky wooden bench frame with a low seat at one end, a round wheel head on top at the other with one fat lump of grey clay on it, and a fat round wooden flywheel low down between the legs; the legs short and fat." + TOY_RULES},
    "studio-kiln": {"title": "Bottle kiln", "w": 1.75, "d": 1.75, "h": 2.5, "proxy": "#b5674a",
                    "prompt": TOY_STYLE + "A small outdoor bottle kiln: a squat round brick kiln shaped like a fat bottle, wide at the bottom and narrowing to a short round chimney, built of warm red-orange bricks painted as simple courses, with a dark iron arched door at the front showing a glowing orange fire painted on it, opaque. One small stack of fat firewood logs touches its side." + TOY_RULES},
}


def prompt_for(name):
    return HEAD + (E[name]["prompt"] + FRAME if name in E else STUDIO[name]["prompt"])


def numbered():
    """The exhibits in label order: by row, as listed."""
    return [n for row in ROWS for n in E if E[n]["row"] == row]


def plan():
    os.makedirs(PROMPTS, exist_ok=True)
    names = numbered() + list(STUDIO)
    for name in names:
        with open(os.path.join(PROMPTS, name + ".txt"), "w") as f:
            f.write(prompt_for(name) + "\n")
    for k, name in enumerate(numbered(), 1):
        e = E[name]
        print(f"EXHIBIT {k:2d} {name:24s} {e['variable']}")
    jobs = len(names)
    total = jobs * USD_A_JOB + (USD_COLD - USD_A_JOB)
    out = {"about": "The pottery gallery's exhibits (pottery/exhibits.py). Nothing here has been sent to TRELLIS.", "rows": ROWS,
           "exhibits": {name: {"n": k, **{key: v for key, v in E[name].items() if key not in ("prompt", "ref")},
                               "shape": SHAPES[E[name]["shape"]], "ref": os.path.relpath(E[name]["ref"], REPO) if E[name]["ref"] and E[name]["ref"].startswith(REPO) else (os.path.basename(os.path.dirname(E[name]["ref"])) + "/card.jpg" if E[name]["ref"] else None)}
                         for k, name in enumerate(numbered(), 1)},
           "studio": {name: {k: v for k, v in s.items() if k != "prompt"} for name, s in STUDIO.items()},
           "jobs": jobs, "usd_guess": round(total, 2)}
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


def sheet():
    """Every picture with its number, title and variable, laid out by row: an HTML page pictured by a headless Chrome."""
    cells, rows_html = 0, []
    for row, title in ROWS.items():
        items = []
        for k, name in enumerate(numbered(), 1):
            if E[name]["row"] != row:
                continue
            small = os.path.join(PICTURES, "small", name + ".jpg")
            img = f'<img src="file://{small}">' if os.path.exists(small) else '<div class="none">not drawn</div>'
            items.append(f'<figure>{img}<figcaption><b>{k}. {E[name]["title"]}</b><br>{E[name]["variable"]}</figcaption></figure>')
            cells += 1
        rows_html.append(f"<h2>{title}</h2><div class=row>{''.join(items)}</div>")
    studio = "".join(f'<figure><img src="file://{os.path.join(PICTURES, "small", n + ".jpg")}"><figcaption><b>{s["title"]}</b><br>studio piece</figcaption></figure>'
                     for n, s in STUDIO.items() if os.path.exists(os.path.join(PICTURES, "small", n + ".jpg")))
    rows_html.append(f"<h2>The studio's own</h2><div class=row>{studio}</div>")
    page = ("<!doctype html><meta charset=utf-8><style>body{margin:16px;font:13px/1.25 -apple-system,Helvetica,sans-serif;background:#f6f2ea;color:#3a332c;width:1608px}"
            "h1{font-size:22px;margin:0 0 4px}h2{font-size:15px;margin:14px 0 6px}.row{display:flex;flex-wrap:wrap;gap:8px}"
            "figure{margin:0;width:192px;background:#fff;border-radius:8px;padding:6px;box-shadow:0 1px 2px #0002}img,.none{width:192px;height:192px;object-fit:contain;display:block}"
            ".none{background:#eee;color:#999;text-align:center;line-height:192px}figcaption{margin-top:4px;min-height:44px}</style>"
            "<h1>The pottery gallery: the Codex pictures (TRELLIS inputs, drawn free)</h1>" + "".join(rows_html))
    tmp = tempfile.mkdtemp(prefix="pottery-sheet-")
    html, png = os.path.join(tmp, "sheet.html"), os.path.join(tmp, "sheet.png")
    with open(html, "w") as f:
        f.write(page)
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--allow-file-access-from-files", f"--screenshot={png}", "--window-size=1640,2330", "file://" + html],
                   capture_output=True, timeout=120)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", os.path.join(HERE, "sheet.jpg")], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"SHEET pottery/sheet.jpg {cells} exhibits")


if __name__ == "__main__":
    args = sys.argv[1:]
    plan()
    if "--draw" in args:
        draw([a for a in args if not a.startswith("--")] or numbered() + list(STUDIO))
    if "--sheet" in args:
        sheet()
