"""PAID: send drawn holes to TRELLIS.2, one job each, and never more than the cap.

    python3 scripts/course/mesh.py --env /path/to/.env rice-plinth rice-tile

Each name is a folder under evidence/course-trellis/full/ with image.png in it
(draw.py). The work is the project's own BAML (`baml run mesh_one_picture`,
baml_src/3_mesh/one_picture.baml: submit, stream the chunks, check the sha256).
The keys are read from the .env file into this command's environment only;
they are never printed or copied.

The cap counts every job ever queued from here (jobs.json), whether or not it
gave a mesh, and stops at CAP.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "evidence", "course-trellis")
LEDGER = os.path.join(OUT, "jobs.json")
CAP = 6


def env_from(path: str) -> dict:
    env = dict(os.environ)
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                env[key.strip().removeprefix("export ").strip()] = value.strip().strip("'\"")
    return env


def main() -> None:
    args = sys.argv[1:]
    env = env_from(args[args.index("--env") + 1])
    names = [a for i, a in enumerate(args) if a != "--env" and (i == 0 or args[i - 1] != "--env")]
    jobs = json.load(open(LEDGER)) if os.path.exists(LEDGER) else []
    for name in names:
        if len(jobs) >= CAP:
            raise SystemExit(f"the cap is {CAP} TRELLIS jobs and {len(jobs)} are used: not sending {name}")
        folder = os.path.join(OUT, "full", name)
        if os.path.exists(os.path.join(folder, "mesh.glb")):
            print(f"MESH {name} already made")
            continue
        entry = {"name": name, "queued": time.strftime("%Y-%m-%dT%H:%M:%S"), "ok": False}
        jobs.append(entry)
        json.dump(jobs, open(LEDGER, "w"), indent=2)  # counted before it is sent
        started = time.time()
        done = subprocess.run(
            ["baml", "run", "mesh_one_picture", "--", "--picture", os.path.join(folder, "image.png"), "--out", folder],
            cwd=REPO, env=env, capture_output=True, text=True,
        )
        entry["wall_seconds"] = round(time.time() - started)
        entry["ok"] = done.returncode == 0 and os.path.exists(os.path.join(folder, "mesh.glb"))
        if entry["ok"]:
            record = json.load(open(os.path.join(folder, "mesh.json")))
            entry.update({k: record.get(k) for k in ("job_id", "gpu", "bytes", "seconds", "settings")})
        else:
            entry["error"] = (done.stderr or done.stdout)[-600:]
        json.dump(jobs, open(LEDGER, "w"), indent=2)
        print(f"MESH {name} ok={entry['ok']} wall={entry['wall_seconds']}s jobs={len(jobs)}/{CAP}", flush=True)


if __name__ == "__main__":
    main()
