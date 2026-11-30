"""Draw a look-lab round's pictures with Codex (the ChatGPT login; no paid API), a few at a time.

    python3 scripts/looks/draw.py looks/round-1 [name ...] [--at-once 5] [--again]

Reads <round>/jobs.json: {"<name>": {"attach": ["path", ...]}}. Each job's words are in <round>/img/<name>.prompt,
kept beside the picture they made. `attach` are pictures Codex is shown (-i), relative to the repo or absolute;
"$RUNS/..." is the runs folder ($FORGE_RUNS, or runs/). A job whose attached picture is not there yet (one drawn
from another job's picture) is left for the next time this is run.

Writes <round>/full/<name>.png (Codex's own file, full size, kept out of git) and <round>/img/<name>.jpg (1600 px,
quality 85, what the page shows and git keeps). A picture that is already there is left alone unless --again.
"""
import argparse
import concurrent.futures
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASK = ("Use your built-in image_gen tool to generate exactly one image, then reply with the single word: done. "
       "Do not run shell commands and do not edit files.\n\nImage: ")


def web_copy(source, target, size=1600):
    subprocess.run(["sips", "-Z", str(size), "-s", "format", "jpeg", "-s", "formatOptions", "85", source, "--out", target],
                   capture_output=True, timeout=60, check=True)


def attached(job, runs):
    return [p if os.path.isabs(p) else os.path.join(ROOT, p) for p in (a.replace("$RUNS", runs) for a in job.get("attach") or [])]


def draw(round_dir, name, job, runs):
    words = open(os.path.join(round_dir, "img", name + ".prompt")).read().strip()
    shown = [arg for path in attached(job, runs) for arg in ("-i", path)]
    with tempfile.TemporaryDirectory() as empty:
        try:
            out = subprocess.run(["codex", "exec", "--json", "--skip-git-repo-check", "--sandbox", "read-only", "-C", empty] + shown + ["-"],
                                 input=(ASK + words).encode(), capture_output=True, timeout=600)
        except subprocess.TimeoutExpired:
            return name, "no answer within 600 s"
    first = (out.stdout.decode(errors="replace").splitlines() or [""])[0]
    try:
        thread = json.loads(first)["thread_id"]
    except (ValueError, KeyError):
        return name, "codex gave no thread id: %s %s" % (first[:200], out.stderr.decode(errors="replace")[-300:])
    drawn = sorted(glob.glob(os.path.expanduser("~/.codex/generated_images/%s/*.png" % thread)), key=os.path.getmtime)
    if not drawn:
        return name, "codex drew nothing (thread %s)" % thread
    full = os.path.join(round_dir, "full", name + ".png")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    shutil.copyfile(drawn[-1], full)
    web_copy(full, os.path.join(round_dir, "img", name + ".jpg"))
    return name, None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("round")
    parser.add_argument("names", nargs="*")
    parser.add_argument("--at-once", type=int, default=5)
    parser.add_argument("--again", action="store_true")
    args = parser.parse_args()
    round_dir = os.path.abspath(args.round)
    runs = os.environ.get("FORGE_RUNS") or os.path.join(ROOT, "runs")
    jobs = json.load(open(os.path.join(round_dir, "jobs.json")))
    wanted = {}
    for name, job in jobs.items():
        if args.names and name not in args.names:
            continue
        if not args.again and os.path.exists(os.path.join(round_dir, "img", name + ".jpg")):
            continue
        missing = [p for p in attached(job, runs) if not os.path.exists(p)]
        if missing:
            print("%-28s waits for %s" % (name, missing[0]), flush=True)
            continue
        wanted[name] = job
    failed = 0
    with concurrent.futures.ThreadPoolExecutor(args.at_once) as pool:
        for name, problem in pool.map(lambda item: draw(round_dir, item[0], item[1], runs), wanted.items()):
            print("%-28s %s" % (name, problem or "drawn"), flush=True)
            failed += bool(problem)
    sys.exit(1 if failed else 0)
