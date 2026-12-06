"""The campground's shopping list for the paid step: every new kind that needs a TRELLIS.2 job, its Codex picture prompt
(the cottage's own toy style and rules, scripts/cottage/draw.py), how hard it is, and what it would cost. Sends nothing to
TRELLIS or RunPod.

    python3 campground/shopping.py                 # the list and the total, and the prompts into campground/shopping/<name>.txt
    python3 campground/shopping.py --draw [names]  # FREE: draw the pictures with Codex into campground/pictures/ (not TRELLIS)
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts", "cottage"))
from draw import HEAD, RULES, STYLE  # noqa: E402

PROMPTS = os.path.join(HERE, "shopping")
PICTURES = os.path.join(HERE, "pictures")
USD_A_JOB = 0.03          # a warm TRELLIS.2 job on RunPod (scripts/cottage/meshes.py: about 95 s of an RTX 4090)
USD_COLD = 0.09           # the first job of a batch starts the worker cold (about 300 s)
STRIPE = "harbour-blue and cream stripes"

# name: (tries to budget, triangles, texture px, what it is, why it is TRELLIS-friendly or not)
# tries: 1 = low, flat, chunky, one block; 2 = has a part that wants to be thin, designed out; 3 = a fire or a figure
LIST = {
    "campfire": (3, 600, 128, "A low campfire like a toy: a ring of eight fat round grey river stones, and inside it three fat crossed brown logs under one big solid flame shape carved as three fat rounded tongues of orange and yellow, painted flat and OPAQUE, joined to the logs. Low and wide, about as tall as it is half wide.",
                 "flames are the risk: asked for as one carved solid, fat and opaque; the glow is the engine's, not the mesh's"),
    "log-bench": (1, 600, 128, "A low, fat log bench: one thick half-round split log lying flat side up as the seat, resting on two short fat round log stumps, warm brown bark on the sides and pale cream cut ends with painted rings.",
                  "one block, low and long"),
    "field-desk": (2, 1200, 128, "A small sturdy camp writing desk of copper-brown wood: a thick flat top on two SOLID slab ends (no crossed legs, no gaps), with a fat bar joining them low down. On the top, joined to it: an open notebook painted cream with a few grey lines, a fat round ink pot and one short fat pen lying flat.",
                   "folding X-legs would be thin: asked for as solid slab ends"),
    "camp-lantern": (1, 400, 64, "A fat little camp lantern like a toy: a round dark-green base, a squat barrel of OPAQUE painted warm yellow glass held by four thick dark-green bars, a round dark-green cap and one fat round handle loop lying flat against the cap (no gap).",
                     "small and round; the handle laid flat so it does not tear"),
    "camp-trunk": (1, 600, 128, "A squat explorer's trunk of dark walnut-brown wood with thick rounded brass-coloured corners, two fat brass straps across the lid and one round brass lock plate. The lid is closed.",
                   "a box: the easiest kind there is"),
    "specimen-shelf": (2, 800, 128, "A short, chunky wall shelf of copper-brown wood with a flat back board, standing on it and joined to it as one solid piece: a fat closed green book with a small painted bluebird on its cover, a pair of fat black field glasses lying down, and a round woven brown nest holding three fat sky-blue eggs. The back is flat to hang on a wall.",
                       "a wall piece (an open shell: voxels 0); small things fused to the board, as the figurine shelf taught"),
    "glove-peg": (1, 400, 64, "A small wall peg board of copper-brown wood with one fat round peg, and hanging from it flat against the board, joined as one solid piece: a pair of fat, round, red leather boxing gloves with cream cuffs. The back is flat to hang on a wall.",
                  "a wall piece; the laces left out"),
    "bunk-bed": (2, 1500, 128, "A sturdy two-tier wooden bunk bed for a camp, copper-brown wood: four thick square corner posts, two deep mattresses each with a fat cream pillow and a thick blanket in " + STRIPE + ", a SOLID end panel with a ladder painted on it in darker brown (no real rungs, no gaps), and solid side boards on both tiers. Empty.",
                 "a ladder would be thin: painted onto a solid end panel; the gap between the tiers is the risk"),
    "chuck-box": (1, 1200, 128, "A camp kitchen box like a toy: a tall wooden cupboard of copper-brown wood on four stubby legs, its front opened down into a thick flat worktop, showing three fat shelves inside painted with tins and jars as flat shapes. On the worktop, joined to it: a fat round enamel coffee pot in cream with a blue rim, and a fat round tin mug.",
                  "a box with a flap that is thick and joined; the shelves only a hand deep"),
    "lantern-post": (1, 500, 64, "A garden lantern on a short fat post like a toy: a thick round copper-brown wooden post on a wide round foot, a fat crossbar at the top, and hanging close under it, joined to it, a square lantern with OPAQUE painted warm-yellow panes and thick dark-green bars and a little dark-green roof.",
                     "a post: the lantern hung close, no chain"),
    "string-post": (2, 500, 64, "A tall fat wooden post like a toy, copper-brown, on a wide round foot, with a fat crossbar at the top and four fat round warm-yellow bulbs, painted OPAQUE like beads, sitting along the top of the crossbar, joined to it.",
                    "the bulbs are beads on the bar; the string between posts would be drawn by the engine, not made"),
    "nest-box-post": (1, 500, 64, "A small wooden bird nest box like a toy on a short fat post: a fat little house shape in sage green with a cream pitched roof, a round dark entrance hole painted on its front, and a fat little brown wren sitting on the roof, joined to it.",
                      "a post and a box; the bird fused to the roof"),
    "ring-stake": (1, 300, 64, "One short, fat, round wooden stake like a toy, copper-brown, with a rounded top and a thick cream band of painted rope wrapped round it near the top.",
                   "could also be drawn by the engine from simple shapes (authored): then it costs nothing"),
    "washstand": (1, 800, 128, "A small wooden washstand like a toy: a low square copper-brown stand with a solid lower shelf, holding on top a wide round cream enamel basin with a blue rim and, beside it, joined to it, a fat round cream jug with a blue rim. A folded harbour-blue towel lies on the lower shelf.",
                  "low and solid; the jug handle fat and joined"),
    "oak": (2, 500, 64, "One round, friendly summer oak tree like a toy: a short, thick, slightly bent brown trunk and a big round crown of four fat rounded lumps of leafy green, in two shades, with a few painted lighter leaf marks. Wider than it is tall.",
            "the snowy pine's sister for summer; lumps, not leaves, so no thin parts"),
    "boulder": (1, 300, 64, "One low, rounded grey boulder like a toy, with two flat painted patches of pale green moss on top.",
                "could also be authored: then it costs nothing"),
    "way-post": (1, 500, 64, "A wooden way-post like a toy: one thick round copper-brown post on a round foot, with two fat wooden arrow boards joined to it pointing opposite ways, one painted cream and one sage green. No letters, no numbers, no words.",
                 "the arrows are thick boards"),
    "woodpile-summer": (1, 600, 128, "A low, wide stack of firewood: about twelve fat round split logs, copper-brown with pale cream cut ends, piled neatly three rows high between two short thick wooden end posts. No snow.",
                        "the winter woodpile without its snow: a palette swap cannot take snow off"),
    "pup-tent": (2, 800, 128, "A small two-person canvas pup tent like a toy, low and wide: one solid triangular block of stiff cream canvas with a fat ridge, the front flaps tied back to show a SHALLOW dark recess a hand deep, and a fat rolled sleeping bag in " + STRIPE + " lying in the doorway, joined to it. No ropes, no pegs.",
                 "a tent you do not go into, for new arrivals' first night: a solid block; the guy ropes left out"),
}
FIGURES = {
    "roosevelt-camp-sheet": (3, "A character turnaround of the man in the attached picture as a matte polymer-clay toy figure for a cozy game, in camp clothes: a khaki camp shirt with two chest pockets and the sleeves rolled to the elbow, dark-brown braces, dark trousers tucked into the same tall laced boots, his round spectacles and big brown walrus moustache, a kind delighted face. Stocky with human limb ratios. LAYOUT: front, side, back and three-quarter views of one figure, the same relaxed A-pose with arms slightly away from the body, full body, feet on one baseline, soft even studio light, plain light warm-grey background. Rigid separate pieces where the clothes already have lines. No thin parts, no loose straps. Matte surfaces. No text, no labels.",
                             "the sprite sheet (the cottage-figure recipe: clean, rig, bake); 3 tries as for Santa's figure"),
}


def prompt_for(name):
    if name in FIGURES:
        return HEAD + FIGURES[name][1]
    return HEAD + STYLE + LIST[name][3] + RULES


def plan():
    os.makedirs(PROMPTS, exist_ok=True)
    rows, jobs = [], 0
    for name in list(LIST):   # (the Roosevelt sheet is dropped: the director keeps his look for now; its prompt is kept below)
        tries = (FIGURES[name][0] if name in FIGURES else LIST[name][0])
        jobs += tries
        with open(os.path.join(PROMPTS, name + ".txt"), "w") as f:
            f.write(prompt_for(name) + "\n")
        rows.append({"name": name, "tries": tries, "usd": round(tries * USD_A_JOB, 2),
                     "tris": None if name in FIGURES else LIST[name][1], "tex": None if name in FIGURES else LIST[name][2],
                     "why": FIGURES[name][2] if name in FIGURES else LIST[name][4]})
    total = jobs * USD_A_JOB + (USD_COLD - USD_A_JOB)
    with open(os.path.join(HERE, "shopping.json"), "w") as f:
        json.dump({"about": "The campground's paid step: TRELLIS.2 jobs, budgeted with retries. Nothing here has been sent.", "usd_a_job": USD_A_JOB,
                   "jobs": jobs, "usd_total": round(total, 2), "kinds": rows}, f, indent=1)
    for r in rows:
        print(f"SHOP {r['name']:22s} {r['tries']} {'try' if r['tries'] == 1 else 'tries'}  ${r['usd']:.2f}  {r['why']}")
    print(f"SHOP {len(rows)} kinds, {jobs} TRELLIS.2 jobs with retries, about ${total:.2f} (one cold start)")


def draw(names):
    os.makedirs(PICTURES, exist_ok=True)
    roosevelt = os.path.join(os.environ.get("FORGE_MAIN", "/Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude"),
                             "runs", "2026-11-20T14-02-45-roosevelt-wrestler-1890s", "image.png")

    def one(name):
        refs = ["-i", roosevelt] if name in FIGURES else []
        flag = "--skip-" + "git-repo-check"
        out = subprocess.run(["codex", "exec", "--json", flag, "--sandbox", "read-only", "-C", PROMPTS, *refs, "-"],
                             input=prompt_for(name), capture_output=True, text=True, timeout=900)
        first = (out.stdout.splitlines() or [""])[0]
        thread = json.loads(first).get("thread_id") if first.startswith("{") else None
        made = sorted(__import__("glob").glob(os.path.expanduser(f"~/.codex/generated_images/{thread}/*.png")), key=os.path.getmtime) if thread else []
        if not made:
            print(f"FAILED {name}", flush=True)
            return
        target = os.path.join(PICTURES, name + ".jpg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", made[-1], "-vf", "scale=512:-1", "-q:v", "3", target], check=True)
        print(f"DRAWN {name}", flush=True)

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(one, names))


if __name__ == "__main__":
    args = sys.argv[1:]
    plan()
    if "--draw" in args:
        wanted = [a for a in args if not a.startswith("--")] or list(LIST) + list(FIGURES)
        draw(wanted)
