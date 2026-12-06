"""The texture lab: one piece baked several ways from its raw TRELLIS mesh, pictured beside the raw and measured. Free.

    python3 scripts/cottage/lab.py armchair fireplace ...      # each: evidence/cottage/lab/<name>.jpg and <name>.json
    python3 scripts/cottage/lab.py --table                     # the numbers of every piece done so far

The ways (scripts/cottage/clean.py does the work). The colour recipe is the one the first round chose (a big bake,
each colour region given the Codex picture's colour there); this round is about the shape under it:
  current      what is in the game now
  D lumps      the skin collapsed as it comes: the first round's winner, 256 pixels
  H smooth     the skin smoothed and laid back on the raw before it is collapsed
  I quad       ...and re-drawn as an even grid of quads (QuadriFlow) instead of collapsed
  J patches    H, with no picture: the colour regions cut into the mesh, each face one flat colour
  K quadpatch  I, with no picture, the same way
  L finepatch  K, with the regions found on a mesh twice as fine
  M quadplan   I at 128 pixels: the Plan size
(The first round's ways, A to G, are in evidence/cottage/lab-round1/ and in the README's table.)

A sheet is two rows: close up, and at the game's own size (32 pixels a metre) blown up. Left to right: the Codex
picture, raw TRELLIS, current, A to G. Two Blenders at a time.
"""
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COTTAGE = os.path.join(REPO, "cottage")
OUT = os.path.join(REPO, "evidence", "cottage", "lab")
WORK = os.environ.get("LAB_WORK") or os.path.join(COTTAGE, "raw", ".lab")
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
BASE = ["--bake", "1024", "--unwrap", "80", "--mode", "2", "--palette-from-picture"]
WAYS = [
    ("D-lumps", BASE + ["--tex", "256", "--shape", "lumps"]),
    ("H-smooth", BASE + ["--tex", "256", "--shape", "smooth"]),
    ("I-quad", BASE + ["--tex", "256", "--shape", "quad"]),
    ("J-patches", BASE + ["--shape", "smooth", "--paint", "patches"]),
    ("K-quadpatch", BASE + ["--shape", "quad", "--paint", "patches"]),
    ("L-finepatch", BASE + ["--shape", "quad", "--paint", "patches", "--dense", "8"]),
    ("M-quadplan", BASE + ["--tex", "128", "--shape", "quad"]),
]


def piece(name: str, current_dir: str) -> None:
    kinds = json.load(open(os.path.join(COTTAGE, "catalogue.json")))["kinds"]
    pipeline = json.load(open(os.path.join(COTTAGE, "pipeline.json")))
    s = {**pipeline["default"], **pipeline["pieces"].get(name, {})}
    kind = next((k for k in kinds.values() if k.get("mesh") == name), {})
    size_m = max(kind.get("w", 1), kind.get("d", 1), kind.get("h", 1))
    raw, picture = os.path.join(COTTAGE, "raw", name, "mesh.glb"), os.path.join(COTTAGE, "pictures", name + ".png")
    work = os.path.join(WORK, name)
    os.makedirs(work, exist_ok=True)
    made = [("raw", raw), ("current", os.path.join(current_dir, name + ".glb"))]
    fit = (25, 10)
    for label, flags in WAYS:
        out = os.path.join(work, label + ".glb")
        done = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.join(REPO, "scripts", "cottage", "clean.py"), "--", raw, out,
                               "--tris", str(s["tris"]), "--colours", "16", "--voxels", str(s.get("voxels", 120)), "--picture", picture, "--project-min", str(s.get("project_min", 0.88))] + flags, capture_output=True, text=True)
        line = next((l for l in done.stdout.splitlines() if l.startswith("CLEAN ")), None)
        if not line:
            print(f"LAB {name} {label} FAILED {done.stdout[-300:]}", flush=True)
            continue
        record = json.loads(line[6:])
        if record.get("projected"):
            fit = (record["projected"]["azimuth"], record["projected"]["elevation"])
        made.append((label, out))
    done = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.join(REPO, "scripts", "cottage", "lab_render.py"), "--", work, str(size_m), picture, str(fit[0]), str(fit[1])]
                          + [f"{label}={path}" for label, path in made], capture_output=True, text=True)
    line = next((l for l in done.stdout.splitlines() if l.startswith("LAB ")), None)
    if not line:
        print(f"LAB {name} pictures FAILED {done.stdout[-500:]} {done.stderr[-300:]}", flush=True)
        return
    numbers = json.loads(line[4:])
    for label, path in made[2:]:
        meta = json.load(open(os.path.splitext(path)[0] + ".json"))
        numbers[label].update({"islands": meta.get("islands"), "colours": meta.get("colours"), "projected": meta.get("projected"), "glb_kb": round(meta["bytes"] / 1e3),
                               "triangles": meta.get("triangles"), "vertices": meta.get("vertices")})
    os.makedirs(OUT, exist_ok=True)
    json.dump({"piece": name, "picture_camera": {"azimuth": fit[0], "elevation": fit[1]}, "ways": numbers}, open(os.path.join(OUT, name + ".json"), "w"), indent=1)
    # the sheet: picture, raw, current, then each way; close up above, game size below
    labels = [label for label, _ in made]
    inputs, filters = ["-i", picture], ["[0]scale=384:384,pad=384:384:color=white[p0]", "color=white:s=384x384[p1]"]
    for k, label in enumerate(labels):
        inputs += ["-i", os.path.join(work, label + "-close.png"), "-i", os.path.join(work, label + "-game.png")]
        filters.append(f"color=white:s=384x384[bg{k}a];[{1 + k * 2}]scale=384:384[c{k}];[bg{k}a][c{k}]overlay=shortest=1[a{k}]")
        filters.append(f"color=white:s=384x384[bg{k}b];[{2 + k * 2}]scale=384:384:flags=neighbor[g{k}];[bg{k}b][g{k}]overlay=shortest=1[b{k}]")
    top = "[p0]" + "".join(f"[a{k}]" for k in range(len(labels))) + f"hstack={len(labels) + 1}[top]"
    bottom = "[p1]" + "".join(f"[b{k}]" for k in range(len(labels))) + f"hstack={len(labels) + 1}[bottom]"
    filters += [top, bottom, "[top][bottom]vstack"]
    sheet = os.path.join(OUT, name + ".jpg")
    drawn = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filters), "-frames:v", "1", "-q:v", "3", sheet], capture_output=True, text=True)
    print(f"LAB {name}: {os.path.relpath(sheet, REPO) if drawn.returncode == 0 else drawn.stderr[-300:]}", flush=True)


def table() -> None:
    rows = []
    for file in sorted(os.listdir(OUT)):
        if file.endswith(".json"):
            rows.append(json.load(open(os.path.join(OUT, file))))
    ways = ["raw", "current"] + [label for label, _ in WAYS]
    for key, title in [("from_raw", "colour difference from raw TRELLIS (Lab)"), ("from_picture", "colour difference from the Codex picture (Lab)"), ("speckle_pct", "speckle at game size (%)"),
                       ("edge_step", "edge step, close up (Lab)"), ("picture_mb", "picture in memory (MB)"), ("islands", "pieces of the unwrap"), ("triangles", "triangles"), ("glb_kb", "file to fetch (KB)")]:
        print(f"\n{title}\n" + "piece".ljust(22) + "".join(w[:9].rjust(10) for w in ways))
        for row in rows:
            print(row["piece"].ljust(22) + "".join(str(row["ways"].get(w, {}).get(key, "")).rjust(10) for w in ways))
        mean = [[row["ways"][w][key] for row in rows if isinstance(row["ways"].get(w, {}).get(key), (int, float))] for w in ways]
        print("mean".ljust(22) + "".join((f"{sum(m) / len(m):.2f}" if m else "").rjust(10) for m in mean))


def main() -> None:
    args = sys.argv[1:]
    if "--table" in args:
        table()
        return
    current = args[args.index("--current") + 1] if "--current" in args else os.path.join(COTTAGE, "meshes")
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--current")]
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda n: piece(n, current), names))


if __name__ == "__main__":
    main()
