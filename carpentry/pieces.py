"""The carpentry studio's non-boxy pieces for TRELLIS: form only, their wood re-mapped to a shared species. Free here:
the Codex pictures are free and nothing sends a TRELLIS or RunPod job.

    python3 carpentry/pieces.py                # the prompts into carpentry/prompts/<name>.txt and carpentry/pieces.json
    python3 carpentry/pieces.py --draw [names] # FREE: Codex pictures into cottage/pictures/<name>.png (+ small/<name>.jpg)
    python3 carpentry/pieces.py --sheet        # the contact sheet, carpentry/sheet.jpg

Everything boxy in the studio is a joinery recipe (carpentry/joinery.py). TRELLIS is asked only for what a recipe can't
do well: carving, cabriole curves, a figure. The prompts follow the measured rules (pottery/GALLERY.md):
- form first: one plain wood colour with darker paint in the hollows, because the colour is thrown away and re-mapped to
  the species by brightness, so only light and dark matter;
- chunky, with nothing thin, except the ship's wheel, whose spokes are the test;
- a mid-grey ground for every piece: pale wood and cream paint on white are cut away by the worker's background removal;
- matte, no glass, no lettering.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts", "cottage"))
from draw import HEAD, draw  # noqa: E402

PROMPTS = os.path.join(HERE, "prompts")
PICTURES = os.path.join(REPO, "cottage", "pictures")

FORM = ("A photo of ONE chunky hand-carved wooden object for a cozy toy world, carved from a single block of plain mid-brown wood: "
        "every edge fat and rounded, bold simple forms, a clear silhouette. The wood is ONE even matte mid-brown all over, with the "
        "carved hollows and grooves painted darker brown so the form reads; no grain pattern, no other colours. ")
RULES = ("\n\nRules for the whole picture: ONE solid object, alone, whole and centred, with an empty margin on every side, filling "
         "about 75% of the square image, seen from a three-quarter view from above (about 30 degrees down), so its top and its depth "
         "read. Plain, flat, mid-grey background (a neutral 50% grey), the same grey all over. Soft, even, shadowless studio light: "
         "no cast shadows, no dark side, no ground plane, no reflections. Every surface matte. Nothing transparent. No text, letters, "
         "numbers or logos. No stray small items beside it. Sharp focus.")
SOLID = " Nothing thin anywhere: every part is fat and rounded, at least a fifth as thick as it is long."

# name: title, why TRELLIS, size in the world (w, d, h), the species it is re-mapped to, greybox profile, proxy colour, what it is
PIECES = {
    "carp-figurehead": {
        "title": "Figurehead", "species": "painted:cream", "w": 0.7, "d": 0.6, "h": 1.4, "proxy": "#d4c8a4",
        "shape": [[0.7, 0.18], [0.55, 0.55], [0.4, 0.72], [0.32, 0.88], [0.24, 1.0]],
        "why": "a carved figure: TRELLIS for form only, re-mapped to his cream paint with the face kept lightest (rule 3)",
        "what": "A ship's figurehead: a sturdy woman carved from the waist up, arms folded across her chest, her hair in one big smooth "
                "swept-back mass, a calm face looking ahead, rising from a fat scroll at the bottom where it would meet the bow. "
                "Her face and hands are a lighter cream paint than everything else, the lightest thing on the piece." + SOLID,
    },
    "carp-cabriole-leg": {
        "title": "Cabriole leg (one, used four times)", "species": "walnut", "w": 0.22, "d": 0.22, "h": 0.71, "proxy": "#62402c",
        "shape": [[0.7, 0.1], [1.0, 0.22], [0.55, 0.55], [0.85, 0.92], [1.0, 1.0]],
        "why": "an S-curved leg a lathe can't turn: one small TRELLIS job, then every table in the world can have it",
        "what": "One single cabriole table leg standing upright on its own: a fat rounded knee at the top that bows outward, a long "
                "smooth S-curve down to a slim ankle, and a big round ball-and-claw foot at the bottom, with a square block at the top "
                "where it would join the table. Thick and chunky, like a toy's leg." ,
    },
    "carp-chair-carved": {
        "title": "Chair with a carved back", "species": "walnut", "w": 0.66, "d": 0.66, "h": 1.05, "proxy": "#62402c",
        "shape": [[1.0, 0.45], [0.95, 0.5], [0.9, 1.0]],
        "why": "a carved splat: carving smooths away in the clean-up (rule 1), so this tests whether the pierced shape survives",
        "what": "A sturdy dining chair with a tall back whose middle panel is carved as one big pierced shape, a fat vase-shaped splat "
                "with two large round holes through it, framed by two thick back posts and a fat curved top rail like a cupid's bow. A "
                "thick square seat and four fat straight legs." + SOLID,
    },
    "carp-capstan": {
        "title": "Capstan (TRELLIS)", "species": "oak", "w": 1.0, "d": 1.0, "h": 1.0, "proxy": "#7b5331",
        "shape": [[1.0, 0.08], [0.45, 0.2], [0.4, 0.7], [1.0, 0.85], [0.6, 1.0]],
        "why": "the control for the lathe: the same capstan the recipe turns, to see what TRELLIS adds",
        "what": "A ship's capstan: a fat waisted wooden drum standing upright on a round base, with a wide round cap on top, and four "
                "short, fat, stubby bars sticking straight out from the cap like the spokes of a star. Carved grooves (whelps) run "
                "down the drum." + SOLID,
    },
    "carp-ships-wheel": {
        "title": "Ship's wheel on its stand (tests thin spokes)", "species": "oak", "w": 0.9, "d": 0.4, "h": 1.15, "proxy": "#7b5331",
        "shape": [[0.4, 0.4], [1.0, 0.45], [1.0, 1.0]],
        "why": "thin parts on purpose: the spokes test the lumps clean-up (rule 4), the one thin piece in the set",
        "what": "A ship's steering wheel standing upright on a fat wooden pedestal: a thick round rim with eight turned spokes that run "
                "from a fat round hub out past the rim as round handles. The spokes are thinner than the rim but still chunky.",
    },
    "carp-arbor-scroll": {
        "title": "Arbor with a scrolled top (TRELLIS)", "species": "weathered", "w": 2.0, "d": 0.9, "h": 2.6, "proxy": "#87827a",
        "shape": [[1.0, 0.04], [0.92, 0.78], [1.0, 0.9], [0.5, 1.0]],
        "why": "a curved top with scrollwork: the non-boxy part of an arbor, against the bent-board arch of the kit",
        "what": "A garden arbor gateway of weathered silver-grey wood: two fat square posts each side, and over them a broad arched top "
                "board carved with two big rolled scrolls at its ends, like a ship's carved name board without any words. Between "
                "each pair of posts, a solid side panel painted darker with a simple big diamond pattern instead of open lattice." + SOLID,
    },
    "carp-hull": {
        "title": "Sailing-boat hull, as a shape reference (round three, optional)", "species": "oak", "w": 8.2, "d": 2.6, "h": 1.7, "proxy": "#7b5331",
        "shape": [[0.3, 0.3], [1.0, 1.0]],
        "why": "round three's optional paid job: a hull's lines for carpentry/boat.py to loft its strakes from (loft.py --hull); the boat is built without it",
        "what": "A solid carved wooden model of a small sailing boat's hull, about three times as long as it is wide, carved from one block and decked "
                "over smooth: a fine, sharp bow that rises a little, full rounded bilges amidships, a broad flat transom at the stern, a gently curving "
                "sheer line, and a deep keel along the bottom. No mast, no rigging, no railings, no fittings: only the hull's shape, seen from the side "
                "and a little above so its whole length and the curve of its bilge read." + SOLID,
    },
    "carp-barrel": {
        "title": "Barrel (TRELLIS)", "species": "oak", "w": 0.78, "d": 0.78, "h": 0.9, "proxy": "#7b5331",
        "shape": [[0.82, 0.05], [1.0, 0.5], [0.82, 1.0]],
        "why": "the control: what the lathe recipe already does for 180 triangles, to price the difference",
        "what": "A fat wooden barrel standing upright: bulging staves, a flat round lid, and four thick dark iron hoops painted darker "
                "than the wood." + SOLID,
    },
}


def prompt_for(name):
    return HEAD + FORM + PIECES[name]["what"] + RULES


def write():
    os.makedirs(PROMPTS, exist_ok=True)
    for name in PIECES:
        with open(os.path.join(PROMPTS, name + ".txt"), "w") as f:
            f.write(prompt_for(name) + "\n")
    doc = {"about": "The carpentry studio's non-boxy pieces for TRELLIS (carpentry/pieces.py). Greyboxes until the meshes exist.",
           "pieces": {k: {kk: v for kk, v in p.items() if kk != "what"} | {"prompt": "carpentry/prompts/%s.txt" % k} for k, p in PIECES.items()}}
    with open(os.path.join(HERE, "pieces.json"), "w") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    print("PIECES", len(PIECES), "prompts in carpentry/prompts/, carpentry/pieces.json")


def small(name):
    """The 512-pixel JPEG git keeps (as scripts/cottage/sheet.py makes them)."""
    src = os.path.join(PICTURES, name + ".png")
    out = os.path.join(PICTURES, "small", name + ".jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["sips", "-Z", "512", "-s", "format", "jpeg", "-s", "formatOptions", "82", src, "--out", out], capture_output=True)


def main():
    args = sys.argv[1:]
    write()
    if "--draw" in args:
        from concurrent.futures import ThreadPoolExecutor
        names = [a for a in args if not a.startswith("--")] or [n for n in PIECES if not os.path.exists(os.path.join(PICTURES, n + ".png"))]

        def one(name):
            try:
                target = draw(name, prompt=prompt_for(name))
                small(name)
                print("DRAWN", name, target, flush=True)
            except Exception as error:  # noqa: BLE001
                print("FAILED", name, str(error)[:300], flush=True)

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(one, names))
    if "--sheet" in args:
        sheet()


def sheet():
    """All the pictures on one labelled sheet, carpentry/sheet.jpg, drawn by the gallery's own Chrome (no PIL here)."""
    import base64
    sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
    from test_walkabout import Page  # noqa: E402
    cells = []
    for name, p in PIECES.items():
        path = os.path.join(PICTURES, "small", name + ".jpg")
        if os.path.exists(path):
            cells.append([p["title"], "data:image/jpeg;base64," + base64.b64encode(open(path, "rb").read()).decode()])
    page = Page("about:blank#", gpu=False)
    try:
        js = """(async (cells) => { const S = 300, cols = 4, rows = Math.ceil(cells.length / cols); const c = document.createElement('canvas'); c.width = cols * S; c.height = rows * (S + 30);
          const x = c.getContext('2d'); x.fillStyle = '#f4f1ea'; x.fillRect(0, 0, c.width, c.height); x.fillStyle = '#222'; x.font = '15px sans-serif';
          for (let i = 0; i < cells.length; i++) { const im = new Image(); im.src = cells[i][1]; await im.decode(); const cx = (i % cols) * S, cy = Math.floor(i / cols) * (S + 30);
            x.drawImage(im, cx + 6, cy + 6, S - 12, S - 12); x.fillText((i + 1) + '. ' + cells[i][0].slice(0, 36), cx + 8, cy + S + 18); }
          return c.toDataURL("image/jpeg", 0.85); })(CELLS)""".replace("CELLS", json.dumps(cells))
        url = page.value(js, wait=True)
        with open(os.path.join(HERE, "sheet.jpg"), "wb") as f:
            f.write(base64.b64decode(url.split(",", 1)[1]))
        print("SHEET carpentry/sheet.jpg", len(cells), "pictures")
    finally:
        page.close()


if __name__ == "__main__":
    main()
