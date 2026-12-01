"""The Landscape-mode kit: trees, shrubs, beds, rocks and garden pieces for the shared resort catalogue, with the TRELLIS
inputs drawn in the cottage's own toy style (scripts/cottage/draw.py). Sends nothing to TRELLIS or RunPod.

    python3 landscape/kit.py                  # the list, its tries and price; the prompts into landscape/prompts/<name>.txt
    python3 landscape/kit.py --draw [names]   # FREE: Codex pictures into cottage/pictures/<name>.png (+ small/<name>.jpg)
    python3 landscape/kit.py --sheet          # the contact sheet, landscape/kit-sheet.jpg

Every leafy piece is painted in ONE clear mid green, so a season is a palette swap of that one family ("leaf" in
catalogue/resort.json): spring, summer, autumn and winter from one mesh. See landscape/KIT.md.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts", "cottage"))
from draw import HEAD, RULES, STYLE  # noqa: E402

PROMPTS = os.path.join(HERE, "prompts")
PICTURES = os.path.join(REPO, "cottage", "pictures")
USD_A_JOB, USD_COLD = 0.03, 0.09
LEAF = ("All the leaves are ONE clear mid leaf-green, the same green everywhere (a few painted lighter leaf marks are fine), "
        "so the leafy part reads as one colour. ")
# (the first pictures of the trees came out as flat cut-outs seen square on: TRELLIS would make a thick biscuit of them)
ROUND = (" It is fully round in three dimensions, as deep as it is wide, NOT a flat cut-out: seen from a three-quarter view "
         "from above, so the top of the crown and its far side show.")

# name: (tries, footprint w, d, h in metres, what it is, why it is TRELLIS-friendly or not)
KIT = {
    "tree-broadleaf": (1, 3.0, 3.0, 4.5, LEAF + "One tall, friendly broadleaf tree like a toy, a lollipop shape: a straight, thick, round brown trunk and one big round crown made of five fat rounded lumps of leaves clumped tight together, taller than it is wide. A small round mound of earth at the foot of the trunk." + ROUND,
                       "lumps, not leaves; the trunk as thick as an arm"),
    "tree-fir": (1, 2.25, 2.25, 4.5, LEAF + "One tall, fat conifer tree like a toy: four stacked chunky cone tiers of leaves, each tier with a rounded scalloped edge, on a short thick brown trunk. No snow." + ROUND,
                 "the snowy pine's summer sister; a season swap frosts it"),
    "tree-apple": (1, 2.5, 2.5, 3.0, LEAF + "One small, round apple tree like a toy: a short, thick, slightly crooked brown trunk and a wide round crown of four fat leafy lumps, with about eight fat round red apples set into the crown, half sunk in it." + ROUND,
                   "the apples are beads sunk in the crown, not hanging"),
    "tree-birch": (2, 1.75, 1.75, 4.0, LEAF + "One slender birch tree like a toy, but chunky: a fat, straight, white trunk with a few short black painted bands, and a tall narrow crown of four fat rounded leafy lumps stacked up the top half. No thin branches." + ROUND,
                   "the risk is a thin trunk: asked for fat, with the crown clumped close"),
    "tree-palm": (2, 2.5, 2.5, 4.0, LEAF + "One toy palm tree for a seaside resort: a fat, gently curved trunk made of stacked brown rings like a stack of fat doughnuts, and at the top a fat rosette of six thick, broad, rounded leaves like big paddles, drooping, joined at the centre, with three fat brown coconuts tucked under them.",
                  "fronds are thin by nature: asked for as fat paddles"),
    "shrub-round": (1, 1.0, 1.0, 0.875, LEAF + "One round garden shrub like a toy: a fat, slightly squashed ball of clumped leafy lumps sitting right on the ground, no trunk showing." + ROUND,
                    "a ball"),
    "shrub-flowering": (1, 1.25, 1.25, 1.0, LEAF + "One round flowering bush like a toy, a hydrangea: a fat mound of leafy lumps with six big round fat flower heads in soft pink set into it, the flower heads like pompoms made of a solid bumpy surface.",
                        "the flowers are solid pompoms in the mound"),
    "flower-bed": (1, 1.5, 0.75, 0.5, LEAF + "One raised garden flower bed like a toy: a long low box of thick copper-brown planks filled with dark brown earth, and growing from it a dense, low, solid band of leafy lumps dotted all over with fat round flowers in yellow, white and pink.",
                   "a box; the flowers fused into one band"),
    "grass-tuft": (1, 0.75, 0.75, 0.75, LEAF + "One clump of tall ornamental grass like a toy: about twelve fat, blunt, rounded blades growing up and out from one base like a fountain, each blade as thick as a finger, joined at the bottom into one solid tuft.",
                   "blades are the risk: asked for blunt and fat, joined at the base"),
    "fern-clump": (1, 0.875, 0.875, 0.5, LEAF + "One low clump of ferns like a toy: six fat, broad, rounded fern fronds spreading out flat from the middle like a star, each frond a solid wavy leaf shape with a ridge down the middle, joined at the centre." + ROUND,
                   "the existing fern is potted; this one sits on the ground"),
    "rock-cluster": (1, 1.25, 1.0, 0.5, "A small group of three plain natural rounded grey field rocks like a toy, one big and two small, touching each other as one low piece, with two flat painted patches of pale moss. Just rocks: no windows, no door, no house, no face.",
                     "three lumps touching; the boulder covers single rocks at any size"),
    "bird-bath": (1, 0.625, 0.625, 0.875, "One stone bird bath like a toy: a fat round pale-grey pedestal on a wide round foot, holding a wide shallow round bowl of OPAQUE painted light-blue water, with one fat little brown sparrow sitting on the rim, joined to it.",
                  "a pedestal and a bowl; the water painted flat"),
    "rose-arch": (2, 1.75, 0.625, 2.25, LEAF + "One garden arch like a toy: two thick, square, cream-painted wooden posts joined over the top by a fat, rounded arch, the whole arch thickly covered by a solid mound of leafy lumps with about ten fat round pink roses set into it. Seen from the front so the opening shows.",
                  "the lattice a real arch has is left out: posts and a covered arch, as the garden gateway was"),
    "tree-stump": (1, 0.75, 0.75, 0.5, "One fat old tree stump like a toy, good for sitting on: short and wide, brown bark sides, a flat pale cream top with painted growth rings, and two fat roots spreading at the foot. One small fat mushroom with a red cap at its side, joined to it.",
                   "a cylinder"),
}


def prompt_for(name):
    return HEAD + STYLE + KIT[name][4] + RULES


def plan():
    os.makedirs(PROMPTS, exist_ok=True)
    jobs = 0
    for name, (tries, w, d, h, what, why) in KIT.items():
        jobs += tries
        with open(os.path.join(PROMPTS, name + ".txt"), "w") as f:
            f.write(prompt_for(name) + "\n")
        print(f"KIT {name:16s} {tries} {'try' if tries == 1 else 'tries'}  {w} x {d} x {h} m  {why}")
    total = jobs * USD_A_JOB + (USD_COLD - USD_A_JOB)
    with open(os.path.join(HERE, "kit.json"), "w") as f:
        json.dump({"about": "The Landscape kit's paid step: TRELLIS.2 jobs, budgeted with retries. Nothing here has been sent.", "jobs": jobs, "usd_total": round(total, 2),
                   "kinds": {n: {"tries": v[0], "w": v[1], "d": v[2], "h": v[3], "why": v[5]} for n, v in KIT.items()}}, f, indent=1)
    print(f"KIT {len(KIT)} TRELLIS kinds, {jobs} jobs with retries, about ${total:.2f} (one cold start)")


def draw(names):
    os.makedirs(os.path.join(PICTURES, "small"), exist_ok=True)

    def one(name):
        flag = "--skip-" + "git-repo-check"
        out = subprocess.run(["codex", "exec", "--json", flag, "--sandbox", "read-only", "-C", PROMPTS, "-"], input=prompt_for(name), capture_output=True, text=True, timeout=900)
        first = (out.stdout.splitlines() or [""])[0]
        thread = json.loads(first).get("thread_id") if first.startswith("{") else None
        made = sorted(glob.glob(os.path.expanduser(f"~/.codex/generated_images/{thread}/*.png")), key=os.path.getmtime) if thread else []
        if not made:
            print(f"FAILED {name}", flush=True)
            return
        shutil.copy(made[-1], os.path.join(PICTURES, name + ".png"))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", made[-1], "-vf", "scale=512:-1", "-q:v", "3", os.path.join(PICTURES, "small", name + ".jpg")], check=True)
        print(f"DRAWN {name}", flush=True)

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(one, names))


def sheet():
    files = [os.path.join(PICTURES, "small", n + ".jpg") for n in KIT if os.path.exists(os.path.join(PICTURES, "small", n + ".jpg"))]
    inputs = [x for f in files for x in ("-i", f)]
    n = len(files)
    cols = 5
    rows = -(-n // cols)
    layout = "|".join(f"{(k % cols) * 256}_{(k // cols) * 256}" for k in range(n))
    chain = "".join(f"[{k}:v]scale=256:256[s{k}];" for k in range(n)) + "".join(f"[s{k}]" for k in range(n)) + f"xstack=inputs={n}:layout={layout}:fill=white"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", chain, "-frames:v", "1", os.path.join(HERE, "kit-sheet.jpg")], check=True)
    print(f"SHEET landscape/kit-sheet.jpg {n} pictures, {cols} x {rows}")


if __name__ == "__main__":
    args = sys.argv[1:]
    plan()
    if "--draw" in args:
        draw([a for a in args if not a.startswith("--")] or list(KIT))
    if "--sheet" in args:
        sheet()
