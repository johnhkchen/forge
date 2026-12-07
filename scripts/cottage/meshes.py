"""The cottage's meshes: pictures to TRELLIS.2 (PAID), raw meshes to small game pieces (free), and the list the page reads.

    python3 scripts/cottage/meshes.py plan [names]                    # what sending would cost; sends nothing
    python3 scripts/cottage/meshes.py trellis [--env /path/.env] [--limit N] names  # PAID: one TRELLIS.2 job a picture, never more than the cap
                                                                      # (--env: this checkout's .env, else the main checkout's;
                                                                      #  --limit: stop once the ledger holds N jobs, for a grant smaller than the cap)
    python3 scripts/cottage/meshes.py clean [names] [--profile visit] # free: cottage/raw/<name>/mesh.glb -> cottage/meshes/<name>.glb (visit: meshes/visit/)
    python3 scripts/cottage/meshes.py stand-ins                       # free: a few meshes from runs/ cleaned the same way, to stand in
    python3 scripts/cottage/meshes.py list                            # rewrite cottage/meshes/manifest.json from what is there
    python3 scripts/cottage/meshes.py lineup                          # free: cottage/levels/lineup.json, every piece in rows, to check its turn

A picture is cottage/pictures/<name>.png (scripts/cottage/draw.py). The paid step is the project's own BAML
(`baml run mesh_one_picture`, baml_src/3_mesh/one_picture.baml). The keys are read from the .env file into that
command's environment only; they are never printed or copied. Every job ever queued from here is in
cottage/raw/jobs.json, whether or not it gave a mesh, and the cap counts them all.

Every paid output is put into the NUC's store as soon as it exists (scripts/store/keep.py): the raw mesh, its job
record, the picture it was made from and the words that picture was drawn from, each under its content hash in
forge-sources and listed in store/sources.jsonl. Nothing is sent if the store cannot be reached, and sending stops
if a job's files could not be stored.

Clean-up is scripts/cottage/clean.py in a background Blender, two at a time at most. How small each piece is made
(triangles, picture size, colours, and the turn that brings its front round to the south) is in cottage/pipeline.json.
"""
from __future__ import annotations

import glob
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "scripts", "store"))
import keep as store  # noqa: E402  (every paid output into the NUC's store the moment it exists)
COTTAGE = os.path.join(REPO, "cottage")
RAW, MESHES, PICTURES = os.path.join(COTTAGE, "raw"), os.path.join(COTTAGE, "meshes"), os.path.join(COTTAGE, "pictures")
LEDGER = os.path.join(RAW, "jobs.json")
PIPELINE = os.path.join(COTTAGE, "pipeline.json")
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
MAIN = os.environ.get("FORGE_MAIN", "/Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude")
CAP = 473  # jobs, counting every send: 200 more granted by John on 2026-12-06 for the resort hero experience (Forge District); 100 more granted by John on 2026-12-06 for the new cast (173 used before them); the waterfall hill diorama the user asked to put through TRELLIS (waterfall-hill, 1; 2026-12-05; 172 used before it), the troll and the lizardkin redrawn for the street (troll-sheet, lizardkin-sheet, 2; round four; 170 used before them), the carpentry boat's optional hull shape reference (carp-hull, round three; not run when the cap was raised), the pirate redrawn as the deckhand (pirate-deckhand-sheet, 1), the carpentry studio's 7 non-boxy pieces (carpentry/pieces.py; 162 used before them), the 48 of the first rounds, the 40 for the furnishings, the campground's 19 (of 27 approved), the Landscape kit's 17 (14 kinds with retries), the detail retry's 8 (6 kinds, 2 spare), and the pottery's 26 (24 exhibits and the wheel and kiln, first tries only: in a lab a failure is a result), and the pottery's second wing: 13 first tries and the 2 retries, and 3 retries on a grey ground (the pale-faced Toby jug, the glass, the plate) (a job is about 3 cents)
USD_PER_S = 0.00031      # an RTX 4090 on RunPod serverless, a second: the same assumption as scripts/casting/casting.py
WARM_S, COLD_S = 95, 300  # what a job took on 2026-11-29 (evidence/course-trellis/jobs.json): warm, and from a cold start

# Meshes from earlier runs that stand in until the real ones are made: cottage mesh name -> a run's raw mesh.
STAND_INS = {
    "woodstove": "2026-11-20T03-22-22-iron-kettle",
    "cookie-plate": "2026-11-20T05-41-37-sliced-baguette-loaf",
    "nesting-santa": "2026-11-26T23-35-06-tin-toy-robot",
}


def pipeline() -> dict:
    return json.load(open(PIPELINE)) if os.path.exists(PIPELINE) else {"default": {"tris": 1500, "tex": 64, "colours": 12, "yaw": 0}, "pieces": {}}


def settings(name: str, profile: str = "plan") -> dict:
    """How a piece is made: the defaults, then its profile (plan: the dollhouse view; visit: seen close), then its own."""
    p = pipeline()
    own = p["pieces"].get(name, {})
    return {**p["default"], **p.get("profiles", {}).get(profile, {}), **{k: v for k, v in own.items() if k != "profiles"}, **own.get("profiles", {}).get(profile, {})}


def env_from(path: str) -> dict:
    env = dict(os.environ)
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                env[key.strip().removeprefix("export ").strip()] = value.strip().strip("'\"")
    return env


def ledger() -> list:
    return json.load(open(LEDGER)) if os.path.exists(LEDGER) else []


def plan(names: list[str]) -> None:
    todo = [n for n in names if not os.path.exists(os.path.join(RAW, n, "mesh.glb"))]
    missing = [n for n in todo if not os.path.exists(os.path.join(PICTURES, n + ".png"))]
    used = len(ledger())
    seconds = COLD_S + WARM_S * max(0, len(todo) - 1) if todo else 0
    print(f"PLAN {len(todo)} TRELLIS.2 jobs ({len(names) - len(todo)} already made), {used} of the cap of {CAP} used so far")
    print(f"PLAN about {seconds / 60:.0f} minutes of an RTX 4090, about ${seconds * USD_PER_S:.2f} at ${USD_PER_S} a second (one cold start, the rest warm)")
    if missing:
        print(f"PLAN no picture yet for: {', '.join(missing)}")
    print("PLAN nothing was sent")


def sources_of(name: str) -> list:
    """What a job leaves that could not be had again for free: (file, kind), for the store."""
    folder = os.path.join(RAW, name)
    files = [(os.path.join(folder, "mesh.glb"), "trellis-raw"), (os.path.join(folder, "mesh.json"), "trellis-job"), (os.path.join(PICTURES, name + ".png"), "picture")]
    # the words the picture was drawn from: every studio keeps them as <somewhere>/prompts/<name>.txt
    files += [(p, "brief") for p in sorted(glob.glob(os.path.join(REPO, "*", "prompts", name + ".txt")) + glob.glob(os.path.join(REPO, "evidence", "*", "prompts", name + ".txt")))]
    return [(p, kind) for p, kind in files if os.path.isfile(p) and not os.path.islink(p)]


def trellis(names: list[str], env_path: str, limit: int = CAP) -> None:
    env = env_from(env_path)
    jobs = ledger()
    os.makedirs(RAW, exist_ok=True)
    limit = min(limit, CAP)
    if not store.ready():
        raise SystemExit("the store on the NUC cannot be reached (python3 scripts/store/forge_store.py check): nothing was sent, because a paid mesh would have nowhere safe to go")
    for name in names:
        folder = os.path.join(RAW, name)
        if os.path.exists(os.path.join(folder, "mesh.glb")):
            print(f"MESH {name} already made", flush=True)
            continue
        if len(jobs) >= limit:
            raise SystemExit(f"the cap is {limit} TRELLIS jobs and {len(jobs)} are used: not sending {name}")
        entry = {"name": name, "queued": time.strftime("%Y-%m-%dT%H:%M:%S"), "ok": False}
        jobs.append(entry)
        json.dump(jobs, open(LEDGER, "w"), indent=2)  # counted before it is sent
        started = time.time()
        done = subprocess.run(["baml", "run", "mesh_one_picture", "--", "--picture", os.path.join(PICTURES, name + ".png"), "--out", folder],
                              cwd=REPO, env=env, capture_output=True, text=True)
        entry["wall_seconds"] = round(time.time() - started)
        entry["ok"] = done.returncode == 0 and os.path.exists(os.path.join(folder, "mesh.glb"))
        if entry["ok"]:
            record = json.load(open(os.path.join(folder, "mesh.json")))
            entry.update({k: record.get(k) for k in ("job_id", "gpu", "bytes", "seconds", "settings")})
        else:
            entry["error"] = (done.stderr or done.stdout)[-600:]
        json.dump(jobs, open(LEDGER, "w"), indent=2)
        print(f"MESH {name} ok={entry['ok']} wall={entry['wall_seconds']}s jobs={len(jobs)}/{limit}", flush=True)
        if entry["ok"]:
            try:
                entry["stored"] = [r["key"] for r in store.keep(sources_of(name))]
            except store.StoreError as error:
                entry["stored"] = False
                json.dump(jobs, open(LEDGER, "w"), indent=2)
                raise SystemExit(f"{name} was made but could NOT be put in the store ({error}): stopping here, nothing more is sent. "
                                 f"Its files are in {folder}; `python3 scripts/store/sync_sources.py` stores them once the store is back")
            json.dump(jobs, open(LEDGER, "w"), indent=2)


def clean_one(name: str, raw: str, stand_in: str | None = None, profile: str = "plan") -> dict | None:
    s = settings(name, profile)
    folder = MESHES if profile == "plan" else os.path.join(MESHES, profile)
    os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, name + ".glb")
    picture = os.path.join(PICTURES, name + ".png")
    look = ["--bake", str(s.get("bake", 0)), "--unwrap", str(s.get("unwrap", 89)), "--margin", str(s.get("margin", 1.5)), "--mode", str(s.get("mode", 2)), "--shape", s.get("shape", "smooth"), "--paint", s.get("paint", "texture"),
            "--project-min", str(s.get("project_min", 0.88))]
    if os.path.exists(picture) and s.get("match_picture", True):
        look += ["--picture", picture, "--palette-from-picture"] + (["--project"] if s.get("project") else [])
    # which way its long side should lie: from its footprint in the resort's shared catalogue, or the cottage's own
    shared = os.path.join(REPO, "catalogue", "resort.json")
    kinds = {**(json.load(open(shared))["kinds"] if os.path.exists(shared) else {}), **json.load(open(os.path.join(COTTAGE, "catalogue.json")))["kinds"]}
    kind = next((k for k in kinds.values() if k.get("mesh") == name), None)
    lie = ["--long", "x" if kind["w"] >= kind["d"] else "y"] if kind and kind.get("w") and not s.get("as_it_came") else []
    done = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.join(REPO, "scripts", "cottage", "clean.py"), "--", raw, out,
                           "--tris", str(s["tris"]), "--tex", str(s["tex"]), "--colours", str(s["colours"]), "--yaw", str(float(s["yaw"])), "--voxels", str(s.get("voxels", 120))] + lie + look,
                          capture_output=True, text=True)
    line = next((l for l in done.stdout.splitlines() if l.startswith("CLEAN ")), None)
    if not line:
        print(f"CLEAN {name} FAILED {done.stdout[-400:]} {done.stderr[-400:]}", flush=True)
        return None
    record = json.loads(line[6:])
    if stand_in:
        record["stand_in"] = stand_in
        json.dump(record, open(os.path.join(folder, name + ".json"), "w"), indent=2)
    print(f"CLEAN {name} {record['raw_triangles']} -> {record['triangles']} triangles, {record['picture'][0]} px, {record['colours']} colours, {record['bytes']} bytes", flush=True)
    return record


def clean(names: list[str], profile: str = "plan") -> None:
    os.makedirs(MESHES, exist_ok=True)
    work = [(n, os.path.join(RAW, n, "mesh.glb"), None, profile) for n in names if os.path.exists(os.path.join(RAW, n, "mesh.glb"))]
    with ThreadPoolExecutor(2) as pool:  # at most two Blenders at once
        list(pool.map(lambda w: clean_one(*w), work))
    write_manifest()


def stand_ins() -> None:
    os.makedirs(MESHES, exist_ok=True)
    work = []
    for name, run in STAND_INS.items():
        raw = os.path.join(MAIN, "runs", run, "mesh.glb")
        if os.path.exists(raw) and not os.path.exists(os.path.join(RAW, name, "mesh.glb")):
            work.append((name, raw, run))
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda w: clean_one(*w), work))
    write_manifest()


def write_manifest() -> None:
    meshes = {}
    for file in sorted(os.listdir(MESHES)):
        if not file.endswith(".glb"):
            continue
        name = file[:-4]
        record = json.load(open(os.path.join(MESHES, name + ".json"))) if os.path.exists(os.path.join(MESHES, name + ".json")) else {}
        meshes[name] = {"file": file, **{k: record.get(k) for k in ("triangles", "vertices", "picture", "colours", "bytes", "raw_triangles", "stand_in") if record.get(k) is not None}}
    json.dump({"about": "The small meshes the page may load (scripts/cottage/meshes.py). A kind with no mesh here is drawn as a greybox.", "meshes": meshes},
              open(os.path.join(MESHES, "manifest.json"), "w"), indent=2)
    print(f"LIST {len(meshes)} meshes, {sum(m.get('triangles', 0) for m in meshes.values())} triangles, {sum(m.get('bytes', 0) for m in meshes.values()) / 1e6:.2f} MB to fetch")


def lineup(only: list[str] | None = None) -> None:
    """A level with one of every piece that has a mesh, in rows, all at turn 0: open #/cottage/lineup and see which way each faces."""
    kinds = json.load(open(os.path.join(COTTAGE, "catalogue.json")))["kinds"]
    manifest = json.load(open(os.path.join(MESHES, "manifest.json")))["meshes"]
    have = sorted(k for k, v in kinds.items() if v.get("mesh") in manifest and (not only or k in only))
    cols, gap = (6, 3.2) if len(have) > 16 else (4, 3.4)
    rows = -(-len(have) // cols)
    # every piece blown up to about two metres, so a figurine can be read as well as a sleigh
    items = [{"kind": k, "x": 2.5 + (n % cols) * gap, "y": 2.5 + (n // cols) * gap, "rot": 0, "scale": round(2.2 / max(kinds[k]["w"], kinds[k]["d"], kinds[k].get("h", 1)), 2)}
             for n, k in enumerate(have)]
    level = {"format": "forge-level/1", "id": "lineup", "name": "Every piece, front to the south", "grid": 0.125, "catalogue": "../catalogue.json",
             "site": {"w": 2 + cols * gap, "d": 2 + rows * gap}, "time": {"hour": 15, "dusk": 0.1}, "floors": [{"index": 0, "z": 0, "name": "Ground"}],
             "buildings": [], "rooms": [], "build": {"wall": {"thick": 0.125, "cut": 0.3}, "stairs": []}, "layout": {"items": []},
             "landscape": {"terrain": {"cell": 2, "step": 0.25, "heights": [[0] * (int((2 + cols * gap) // 2) + 1) for _ in range(int((2 + rows * gap) // 2) + 1)]},
                           "paths": [], "patios": [], "fences": [], "items": items, "backdrop": {"resort": []}},
             "lights": {"fittings": []}, "occupants": []}
    json.dump(level, open(os.path.join(COTTAGE, "levels", "lineup.json"), "w"), indent=1)
    print(f"LINEUP {len(have)} pieces: " + ", ".join(have))


def main() -> None:
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    step, rest = args[0], args[1:]
    if "--env" in rest and rest.index("--env") + 1 >= len(rest):
        raise SystemExit("--env needs a file after it (or leave it out: this checkout's .env is used, else the main checkout's)")
    env_path = rest[rest.index("--env") + 1] if "--env" in rest else next((p for p in (os.path.join(REPO, ".env"), os.path.join(MAIN, ".env")) if os.path.exists(p)), None)
    names = [a for i, a in enumerate(rest) if not a.startswith("--") and (i == 0 or rest[i - 1] not in ("--env", "--limit"))]
    every = sorted(f[:-4] for f in os.listdir(PICTURES) if f.endswith(".png") and "sheet" not in f and "-v1-" not in f) if os.path.isdir(PICTURES) else []
    if step == "plan":
        plan(names or every)
    elif step == "trellis":
        if not env_path or not names:
            raise SystemExit("trellis needs the names to send and a .env with the keys (none found here or in the main checkout; or pass --env FILE). It is PAID; `plan` says what it would cost")
        trellis(names, env_path, int(rest[rest.index("--limit") + 1]) if "--limit" in rest else CAP)
    elif step == "clean":
        profile = rest[rest.index("--profile") + 1] if "--profile" in rest else "plan"
        names = [n for n in names if n != profile]
        clean(names or sorted(n for n in os.listdir(RAW) if not n.endswith("-sheet") and not n.startswith(".")), profile)  # a T-pose sheet is a figure: scripts/cottage/rig_figure.py
    elif step == "stand-ins":
        stand_ins()
    elif step == "list":
        write_manifest()
    elif step == "lineup":
        lineup(names)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
