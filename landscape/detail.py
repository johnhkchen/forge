"""The detail retry: six pieces that came back from TRELLIS reading as blobby or plain, drawn again with carved detail, to
see whether more detail in the raw mesh survives into the dollhouse bake. Sends nothing to TRELLIS.

    python3 landscape/detail.py                 # the prompts into landscape/detail/<name>.txt
    python3 landscape/detail.py --draw [names]  # FREE: Codex pictures into cottage/pictures/<name>.png (+ small/); v1 is kept as <name>-v1-lowdetail
    python3 landscape/detail.py --sheet         # landscape/detail/pictures-v1-v2.jpg: each v1 picture beside its v2

v1 of each is kept: the raw mesh in cottage/raw/<name>-v1/, the bake in cottage/meshes/v1/, the picture as
cottage/pictures/<name>-v1-lowdetail.png. The first style asked for "details suggested by a few painted marks rather than
modelled", which is the plainness the director saw; this one asks for the detail to be carved, with the paint following it.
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
from draw import HEAD, RULES  # noqa: E402

OUT = os.path.join(HERE, "detail")
PICTURES = os.path.join(REPO, "cottage", "pictures")

STYLE = ("A photo of ONE chunky hand-carved and hand-painted wooden toy from a dollhouse play set, richly sculpted: its "
         "surface is carved with real relief you could feel with a finger (grooves, facets, clustered lumps, ridges, "
         "scalloped edges), every edge still rounded and nothing thin. Painted in seven or eight matte colours that follow "
         "the carved forms: darker paint settled deep in every groove and gap, lighter paint on every raised part, so the "
         "carving reads even from far away. Cozy and sincere, like a treasured heirloom toy. ")
LEAF = "All the leaves are one mid leaf-green, in two or three shades of that same green (darker in the gaps, lighter on the tops). "
ROUND = (" It is fully round in three dimensions, as deep as it is wide, NOT a flat cut-out: seen from a three-quarter view "
         "from above, so the top of the crown and its far side show.")

THINGS = {
    "boulder": "One big rounded field boulder, a little wider than it is tall: its grey stone surface chiselled into broad "
               "flat facets with three or four deep cracks, in three shades of grey, with raised cushions of moss in two "
               "greens on its top and one side, and a few small raised spots of pale yellow-green lichen.",
    "rock-cluster": "A small group of three natural grey field rocks, one big and two small, touching as one low piece: each "
                    "rock chiselled into broad flat facets with a few deep cracks, in three shades of grey; raised cushions "
                    "of green moss in the hollows where they meet, and two small round pebbles joined at their feet. Just "
                    "rocks: no windows, no door, no house, no face.",
    "shrub-round": LEAF + "One round garden shrub sitting right on the ground, built from about twenty clustered leafy "
                   "clumps of different sizes packed together, each clump a rounded dome whose edge is carved into "
                   "small scalloped leaf tips, with deep shadowed gaps between the clumps. No trunk showing." + ROUND,
    "tree-broadleaf": LEAF + "One tall, friendly broadleaf tree: a straight, thick trunk of warm brown bark carved with deep "
                      "vertical grooves, flaring into three fat roots at the foot, on a small mound of carved grass tufts; "
                      "a big round crown, taller than it is wide, built from about fifteen clustered leafy clumps with "
                      "deep shadowed gaps between them, each clump's edge carved into scalloped leaf tips." + ROUND,
    "oak": LEAF + "One broad old oak tree, wider than it is tall: a short, very thick, gnarled trunk of warm brown bark "
           "(not red) carved with deep twisting grooves, splitting into two thick short branches, with three fat roots "
           "at the foot; a wide round crown built from about fifteen clustered leafy clumps with deep shadowed gaps "
           "between them, each clump's edge carved into scalloped oak-leaf tips." + ROUND,
    "fern-clump": LEAF + "One clump of ferns growing up and out from a small central mound of dark earth, like a vase: "
                  "eight broad fronds arching up and then outward, overlapping each other in two layers, each frond thick "
                  "and solid with a raised midrib and its edge carved into fat rounded leaflets. NOT flat on the ground: "
                  "the fronds rise in a bowl shape." + ROUND,
}
TRIES = {"boulder": 1, "rock-cluster": 1, "shrub-round": 1, "tree-broadleaf": 1, "oak": 1, "fern-clump": 1}   # (+2 spare in the cap)


def prompt_for(name):
    return HEAD + STYLE + THINGS[name] + RULES


def write():
    os.makedirs(OUT, exist_ok=True)
    for name in THINGS:
        with open(os.path.join(OUT, name + ".txt"), "w") as f:
            f.write(prompt_for(name) + "\n")
    print(f"DETAIL {len(THINGS)} prompts in landscape/detail/, {sum(TRIES.values())} TRELLIS jobs (+2 spare)")


def draw(names):
    def one(name):
        flag = "--skip-" + "git-repo-check"
        out = subprocess.run(["codex", "exec", "--json", flag, "--sandbox", "read-only", "-C", OUT, "-"], input=prompt_for(name), capture_output=True, text=True, timeout=900)
        first = (out.stdout.splitlines() or [""])[0]
        thread = json.loads(first).get("thread_id") if first.startswith("{") else None
        made = sorted(glob.glob(os.path.expanduser(f"~/.codex/generated_images/{thread}/*.png")), key=os.path.getmtime) if thread else []
        if not made:
            print(f"FAILED {name}", flush=True)
            return
        shutil.copy(made[-1], os.path.join(PICTURES, name + ".png"))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", made[-1], "-vf", "scale=512:-1", "-q:v", "3", os.path.join(PICTURES, "small", name + ".jpg")], check=True)
        print(f"DRAWN {name}", flush=True)

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(one, names))


def sheet():
    """Two rows: the v1 pictures above, the v2 below."""
    names = list(THINGS)
    files = [os.path.join(PICTURES, "small", f"{n}-v1-lowdetail.jpg") for n in names] + [os.path.join(PICTURES, "small", f"{n}.jpg") for n in names]
    inputs = [x for f in files for x in ("-i", f)]
    n = len(files)
    layout = "|".join(f"{(k % len(names)) * 256}_{(k // len(names)) * 256}" for k in range(n))
    chain = "".join(f"[{k}:v]scale=256:256[s{k}];" for k in range(n)) + "".join(f"[s{k}]" for k in range(n)) + f"xstack=inputs={n}:layout={layout}:fill=white"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", chain, "-frames:v", "1", os.path.join(OUT, "pictures-v1-v2.jpg")], check=True)
    print("SHEET landscape/detail/pictures-v1-v2.jpg (v1 above, v2 below)")


if __name__ == "__main__":
    args = sys.argv[1:]
    write()
    if "--draw" in args:
        draw([a for a in args if not a.startswith("--")] or list(THINGS))
    if "--sheet" in args:
        sheet()
