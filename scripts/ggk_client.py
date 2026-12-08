#!/usr/bin/env python3
"""Client for the ggk TRELLIS.2 worker (ggk_worker/) on RunPod Serverless.

    ggk_client.py FRONT.png [BACK.png ...] --out DIR [--pipeline 1024_cascade] [--seed 42]
                  [--multi-mode stochastic|multidiffusion] [--background auto|plain|keep] [--dec-slabs N]

Sends 1 to 8 pictures of one object (the first is the front), waits, and writes
in --out:
    mesh.glb    ggk's mesh: colour per vertex (COLOR_0), no UVs
    job.json    the worker's summary: peak GPU memory, the GPU, each stage's
                seconds, the engine's log tail, and the job's delay, billed
                time and cost estimate
A job the engine fails (out of memory, a crash) writes job.json with
"ok": false and the worker's log tail, and exits 1.

Every job costs GPU time on the RunPod account: about $1.34 an hour on a
4090 (ADA_24), about $2.72 on an A100 80 GB (AMPERE_80), nothing while idle.
--dry-run says what would be sent and stops.

Needs RUNPOD_API_KEY and GGK_ENDPOINT_ID, from the environment or --env FILE
(only those two keys are read). Plain standard library.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

RUNPOD_API = "https://api.runpod.ai/v2"
USD_PER_HOUR = {"4090": 1.34, "A100": 2.72}  # serverless flex prices, Dec 2026 (as scripts/hunyuan_client.py)
POLL_SECONDS = 4
TIMEOUT_MINUTES = 50  # a first job also waits for a cold start (a ~7 GB image pull)
MAX_JOB_BYTES = 10 * 1024 * 1024
FINISHED = ("COMPLETED", "FAILED", "CANCELLED", "TIMED_OUT")


class WorkerFailed(Exception):
    pass


def read_env(path: str | None) -> dict:
    env = {k: os.environ.get(k) for k in ("RUNPOD_API_KEY", "GGK_ENDPOINT_ID")}
    if path:
        with open(path) as f:
            for line in f:
                key, _, value = line.strip().partition("=")
                if key in env and not env[key]:
                    env[key] = value.strip().strip('"').strip("'")
    missing = [k for k, v in env.items() if not v]
    if missing:
        raise WorkerFailed(f"{', '.join(missing)} not set (environment or --env FILE)")
    return env


def request(base: str, key: str, method: str, path: str, body: dict | None = None) -> dict:
    data = json.dumps(body, separators=(",", ":")).encode() if body is not None else (b"" if method == "POST" else None)
    ask = urllib.request.Request(base + path, data=data, method=method,
                                 headers={"authorization": f"Bearer {key}", "content-type": "application/json"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(ask, timeout=120) as response:
                return json.loads(response.read().decode() or "{}")
        except urllib.error.HTTPError as error:
            if error.code >= 500 and attempt < 4:
                time.sleep(3)
                continue
            raise WorkerFailed(f"RunPod {method} {path} answered {error.code}: {error.read().decode()[:500]}") from error
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt < 4:
                time.sleep(3)
                continue
            raise WorkerFailed(f"RunPod could not be reached: {error}") from error
    raise AssertionError("unreachable")


def price_per_hour(gpu_name: str) -> float:
    return USD_PER_HOUR["A100"] if "A100" in (gpu_name or "") else USD_PER_HOUR["4090"]


def run(pictures: list[str], out: str, pipeline: str = "1024_cascade", seed: int = 42, multi_mode: str | None = None,
        background: str | None = None, dec_slabs: int | None = None, env_file: str | None = None, dry_run: bool = False, log=print) -> dict:
    payload = {"images": [base64.b64encode(open(p, "rb").read()).decode() for p in pictures],
               "mesh_pipeline": pipeline, "seed": seed}
    if multi_mode:
        payload["multi_mode"] = multi_mode
    if background:
        payload["background"] = background
    if dec_slabs:
        payload["dec_slabs"] = dec_slabs
    size = len(json.dumps({"input": payload}))
    log(f"ggk: {len(pictures)} picture(s), {pipeline}, seed {seed}, job {size / 1e6:.1f} MB")
    if size > MAX_JOB_BYTES:
        raise WorkerFailed(f"the job is {size / 1e6:.1f} MB, over RunPod's 10 MB: send smaller pictures")
    if dry_run:
        log(f"ggk: dry run, would send {json.dumps({k: v for k, v in payload.items() if k != 'images'})}")
        return {}
    env = read_env(env_file)
    base, key = f"{RUNPOD_API}/{env['GGK_ENDPOINT_ID']}", env["RUNPOD_API_KEY"]
    os.makedirs(out, exist_ok=True)

    started = time.time()
    job = request(base, key, "POST", "/run", {"input": payload}).get("id")
    if not job:
        raise WorkerFailed("RunPod gave no job id")
    log(f"ggk: queued as job {job}")
    items, status = [], "IN_QUEUE"
    while status not in FINISHED:
        if time.time() - started > TIMEOUT_MINUTES * 60:
            request(base, key, "POST", f"/cancel/{job}")
            raise WorkerFailed(f"still {status} after {TIMEOUT_MINUTES} minutes, cancelled")
        time.sleep(POLL_SECONDS)
        poll = request(base, key, "GET", f"/stream/{job}")
        for item in poll.get("stream") or []:
            output = item.get("output") or {}
            if output.get("kind") == "info":
                log(f"ggk: {json.dumps({k: v for k, v in output.items() if k != 'kind'})}")
            items.append(output)
        if poll.get("status") != status:
            log(f"ggk: job {job} {str(poll.get('status')).lower()} ({time.time() - started:.0f}s)")
        status = poll.get("status")

    about = request(base, key, "GET", f"/status/{job}")
    done = next((i for i in items if i.get("kind") == "done"), None)
    failed = next((i for i in items if i.get("kind") == "failed"), None)
    summary = dict(done or failed or {})
    gpu_name = (summary.get("gpu") or {}).get("name", "")
    execution_ms = about.get("executionTime") or 0
    summary["job"] = {
        "job_id": job,
        "status": status,
        "delay_ms": about.get("delayTime"),
        "execution_ms": execution_ms,
        "wall_seconds": round(time.time() - started, 1),
        "usd_estimate": round(execution_ms / 1000 * price_per_hour(gpu_name) / 3600, 4),
        "error": None if status == "COMPLETED" else str(about.get("error") or "")[:3000],
    }
    summary["request"] = {"pictures": [os.path.abspath(p) for p in pictures],
                          "pictures_sha256": [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in pictures],
                          "mesh_pipeline": pipeline, "seed": seed, "multi_mode": multi_mode or "stochastic",
                          "background": background or "auto", "dec_slabs": dec_slabs}
    summary.pop("kind", None)
    summary["ok"] = False

    if done is not None:
        chunks = sorted((i for i in items if i.get("kind") == "chunk"), key=lambda i: i["index"])
        if not chunks or len(chunks) != chunks[0]["total"]:
            raise WorkerFailed(f"got {len(chunks)} of {chunks[0]['total'] if chunks else '?'} chunks")
        data = b"".join(base64.b64decode(c["data"]) for c in chunks)
        if hashlib.sha256(data).hexdigest() != done["sha256"]:
            raise WorkerFailed("sha256 mismatch")
        with open(os.path.join(out, "mesh.glb"), "wb") as f:
            f.write(data)
        summary["ok"] = True
    with open(os.path.join(out, "job.json"), "w") as f:
        json.dump(summary, f, indent=1)
    gpu = summary.get("gpu") or {}
    log(f"ggk: {'done' if summary['ok'] else 'FAILED'} on {gpu_name or '?'}: peak {gpu.get('peak_job_mb', '?')} MB for the job, "
        f"{(summary.get('seconds') or {}).get('run', '?')} s in the engine, {execution_ms / 1000:.0f} s billed "
        f"(~${summary['job']['usd_estimate']}), written to {out}")
    if not summary["ok"]:
        raise WorkerFailed(f"job {job} ended {status}: {summary['job']['error'][:800]}")
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pictures", nargs="+", help="1 to 8 pictures of one object; the first is the front")
    ap.add_argument("--out", required=True, help="folder to write mesh.glb and job.json into")
    ap.add_argument("--pipeline", default="1024_cascade", choices=["512", "1024", "1024_cascade", "1536_cascade"])
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--multi-mode", choices=["stochastic", "multidiffusion"])
    ap.add_argument("--background", choices=["auto", "plain", "keep"])
    ap.add_argument("--dec-slabs", type=int, help="slabs every decoder level starts from (8-16 for a big object; see ggk_worker/handler.py)")
    ap.add_argument("--env", help="a .env file to read RUNPOD_API_KEY and GGK_ENDPOINT_ID from")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if not 1 <= len(args.pictures) <= 8:
        ap.error("1 to 8 pictures")
    try:
        run(args.pictures, args.out, args.pipeline, args.seed, args.multi_mode, args.background, args.dec_slabs, args.env, args.dry_run)
    except WorkerFailed as error:
        print(f"ggk: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
