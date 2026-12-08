"""Send one job to a TRELLIS.2 endpoint and keep everything it said. PAID: one RunPod job a call.

    python3 scripts/worker/try_endpoint.py ENDPOINT_ID OUT_DIR --picture FRONT.png [--picture BACK.png ...]
        [--views front back] [--mode sided|weighed|multidiffusion|stochastic] [--front-first N] [--front-weight W]
        [--pipeline 1024_cascade] [--seed 42] [--tris 300000] [--texture 2048] [--smaller]
        [--dev job lean multiview] [--plain-modules] [--compare] [--upstream-remesh] [--extra KEY=JSON] [--wait-minutes 45]
    python3 scripts/worker/try_endpoint.py ENDPOINT_ID OUT_DIR --resend /runpod-volume/trellis2/outputs/JOB_ID.glb

For trying a worker image on the test endpoint (scripts/trellis-staging.sh) before the live endpoint gets it, and
for asking the live one a question by hand. The key is read from RUNPOD_API_KEY in the environment and is never
printed. Nothing else is needed: plain Python.

OUT_DIR gets mesh.glb (when the job gave one) and job.json: what was asked (the pictures by path and sha256, not
their bytes), every info item, the done item, RunPod's own times, the cost at $/second, and the error when it
failed. Exit 0 when a mesh came back and its sha256 matched, 1 when the job failed (job.json says why), 2 for a
wrong call.

--resend asks for a mesh an earlier job kept on the volume: nothing is made, the same bytes come back in a few
seconds. It is still one RunPod job.

--dev sends the named modules' source from worker/ with the job (test endpoint only: it has TRELLIS_DEV=1).
--plain-modules tells a test worker to go back to the modules in its image. --compare asks the worker to also run
the export exactly as shipped by o_voxel and say whether the two results are the same (test endpoint only).
"""
import argparse
import base64
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
WORKER = os.path.join(os.path.dirname(os.path.dirname(HERE)), "worker")
USD_PER_SECOND = 0.00031   # a 24 GB card on RunPod serverless, as scripts/cottage/meshes.py counts it
FINISHED = ("COMPLETED", "FAILED", "CANCELLED", "TIMED_OUT")


def call(method: str, url: str, key: str, body: dict | None = None, timeout: int = 90) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    last = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as reply:
                return json.loads(reply.read().decode() or "{}")
        except urllib.error.HTTPError as error:
            text = error.read().decode(errors="replace")[:400]
            if error.code < 500 and error.code != 429:
                raise RuntimeError(f"RunPod answered {error.code}: {text}") from None
            last = f"RunPod answered {error.code}: {text}"
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            last = f"could not reach RunPod: {error}"
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(last)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("endpoint")
    parser.add_argument("out")
    parser.add_argument("--picture", action="append", default=[])
    parser.add_argument("--resend", metavar="VOLUME_PATH", help="ask for a kept GLB again (the volume_path of an earlier job's done item); nothing is made, no picture is sent")
    parser.add_argument("--views", nargs="+")
    parser.add_argument("--mode")
    parser.add_argument("--front-first", type=int)
    parser.add_argument("--front-weight", type=float)
    parser.add_argument("--pipeline", default="1024_cascade")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--tris", type=int, default=300000)
    parser.add_argument("--texture", type=int, default=2048)
    parser.add_argument("--smaller", action="store_true")
    parser.add_argument("--dev", nargs="*")
    parser.add_argument("--plain-modules", action="store_true")
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--upstream-remesh", action="store_true")
    parser.add_argument("--old-worker", action="store_true", help="send only what the old worker knew (image, seed, pipeline_type, decimation_target, texture_size)")
    parser.add_argument("--extra", action="append", default=[], metavar="KEY=JSON", help="another input field, for trials (a test endpoint reads sharpness, weigh_steps, probe)")
    parser.add_argument("--wait-minutes", type=float, default=45)
    args = parser.parse_args()
    key = os.environ.get("RUNPOD_API_KEY")
    if not key:
        print("RUNPOD_API_KEY is not set in the environment", file=sys.stderr)
        return 2
    if bool(args.picture) == bool(args.resend):
        print("give --picture (one or more) to make a mesh, or --resend VOLUME_PATH to have a kept one sent again", file=sys.stderr)
        return 2

    pictures = []
    for path in args.picture:
        with open(path, "rb") as f:
            raw = f.read()
        pictures.append({"path": os.path.abspath(path), "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "base64": base64.b64encode(raw).decode()})
    if args.resend:
        job_input = {"resend": args.resend}
        if args.plain_modules:
            job_input["dev_modules"] = {}
        if args.dev:
            job_input["dev_modules"] = {name: open(os.path.join(WORKER, f"{name}.py")).read() for name in args.dev}
    else:
        job_input = {"image": pictures[0]["base64"], "seed": args.seed, "pipeline_type": args.pipeline, "decimation_target": args.tris, "texture_size": args.texture}
    if not args.old_worker and not args.resend:
        if len(pictures) > 1:
            job_input["images"] = [p["base64"] for p in pictures]
        for name, value in (("view_names", args.views), ("multi_mode", args.mode), ("front_first_steps", args.front_first), ("front_weight", args.front_weight)):
            if value is not None:
                job_input[name] = value
        if args.smaller:
            job_input["on_out_of_memory"] = "smaller"
        if args.plain_modules:
            job_input["dev_modules"] = {}
        if args.dev:
            job_input["dev_modules"] = {name: open(os.path.join(WORKER, f"{name}.py")).read() for name in args.dev}
        if args.compare:
            job_input["compare_exports"] = True
        if args.upstream_remesh:
            job_input["remesh"] = "upstream"
        for pair in args.extra:
            field, _, value = pair.partition("=")
            job_input[field] = json.loads(value)

    os.makedirs(args.out, exist_ok=True)
    base = f"https://api.runpod.ai/v2/{args.endpoint}"
    asked = {k: v for k, v in job_input.items() if k not in ("image", "images", "dev_modules")}
    asked["pictures"] = [{k: v for k, v in p.items() if k != "base64"} for p in pictures]
    if "dev_modules" in job_input:
        asked["dev_modules"] = {name: hashlib.sha256(source.encode()).hexdigest()[:12] for name, source in job_input["dev_modules"].items()}
    record = {"endpoint": args.endpoint, "asked": asked, "sent_at": time.strftime("%Y-%m-%dT%H:%M:%S")}

    def save() -> None:
        with open(os.path.join(args.out, "job.json"), "w") as f:
            json.dump(record, f, indent=2)
            f.write("\n")

    started = time.time()
    job = call("POST", f"{base}/run", key, {"input": job_input})["id"]
    record["job_id"] = job
    save()
    print(f"queued {job}", flush=True)

    items, status, first_progress = [], "IN_QUEUE", None
    while status not in FINISHED:
        if time.time() - started > args.wait_minutes * 60:
            call("POST", f"{base}/cancel/{job}", key)
            record.update(status="CANCELLED", error=f"still {status} after {args.wait_minutes:g} minutes; cancelled so it stops costing")
            save()
            print(f"FAILED {record['error']}")
            return 1
        time.sleep(3)
        poll = call("GET", f"{base}/stream/{job}", key)
        for wrapped in poll.get("stream") or []:
            item = wrapped.get("output") or {}
            items.append(item)
            if item.get("kind") == "info":
                print("  " + json.dumps({k: v for k, v in item.items() if k != "kind"})[:300], flush=True)
        if poll.get("status") and poll["status"] != status:
            status = poll["status"]
            if status == "IN_PROGRESS" and first_progress is None:
                first_progress = time.time() - started
            print(f"{status.lower()} after {time.time() - started:.0f} s", flush=True)

    account = call("GET", f"{base}/status/{job}", key)
    ran = (account.get("executionTime") or 0) / 1000.0
    record.update(
        status=status,
        waited_seconds=round((account.get("delayTime") or 0) / 1000.0, 1),
        ran_seconds=round(ran, 1),
        usd_estimate=round(ran * USD_PER_SECOND, 4),
        wall_seconds=round(time.time() - started, 1),
        info=[i for i in items if i.get("kind") == "info"],
    )
    done = next((i for i in items if i.get("kind") == "done"), None)
    if status != "COMPLETED" or done is None:
        error = account.get("error")
        record["error"] = error if error else f"the job ended {status} with no reason given"
        save()
        text = error if isinstance(error, str) else json.dumps(error)
        line = next((l for l in str(text).replace("\\n", "\n").splitlines() if "TRELLIS worker:" in l), None)
        print(f"FAILED {status} after {ran:.0f} s run: {(line or str(text))[-700:]}")
        return 1

    chunks = sorted((i for i in items if i.get("kind") == "chunk"), key=lambda i: i["index"])
    data = b"".join(base64.b64decode(c["data"]) for c in chunks)
    record["done"] = done
    if len(chunks) != (chunks[0]["total"] if chunks else 0) or hashlib.sha256(data).hexdigest() != done["sha256"]:
        record["error"] = f"the mesh did not arrive whole: {len(chunks)} chunks, {len(data)} bytes, sha256 does not match the worker's"
        save()
        print(f"FAILED {record['error']}")
        return 1
    with open(os.path.join(args.out, "mesh.glb"), "wb") as f:
        f.write(data)
    save()
    memory = done.get("memory") or {}
    if done.get("resent"):
        print(f"OK {len(data) / 1e6:.1f} MB sent again, ran {ran:.0f} s (waited {record['waited_seconds']:.0f} s), about ${record['usd_estimate']:.3f}; sha256 {done['sha256']}")
        return 0
    print(f"OK {len(data) / 1e6:.1f} MB, ran {ran:.0f} s (waited {record['waited_seconds']:.0f} s), about ${record['usd_estimate']:.3f}; "
          f"setting {done.get('pipeline_type', args.pipeline)}, pictures {done.get('pictures', 1)}, "
          f"most memory {memory.get('peak_gb', '?')} GB of {memory.get('card_gb', '?')} during {memory.get('peak_stage', '?')}")
    for note in done.get("notes") or []:
        print(f"  note: {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
