#!/usr/bin/env python3
"""Client for the Hunyuan3D-Part worker (hunyuan_worker/) on RunPod Serverless.

    hunyuan_client.py segment MESH.glb --out DIR      P3-SAM: which part is each face
    hunyuan_client.py parts   MESH.glb --out DIR      X-Part: each part made whole

Every call costs GPU time on the RunPod account (a 24 GB RTX 4090 in the US,
about $1.34 an hour while it runs, nothing while idle). --dry-run prints what
would be sent and stops.

Needs RUNPOD_API_KEY and HUNYUAN_ENDPOINT_ID, from the environment or from
--env FILE (a .env; only those two keys are read). Needs numpy and trimesh:
    uv run --with trimesh --with numpy scripts/hunyuan_client.py segment ...

What it sends: the mesh's geometry only (positions and faces, no textures),
zlib-compressed. RunPod takes at most 10 MB per job, which fits a raw TRELLIS
mesh (~290k faces is ~5 MB). Faces keep the order trimesh reads them in
(force="mesh", process=False), which for a one-primitive GLB such as
TRELLIS's is the order of its index buffer. So face_parts[i] is the part of
face i of YOUR file.

What it writes in --out:
  segment:  segment.json   the worker's summary: parts with face counts,
                           share of area, colour, axis-aligned box (aabb) and
                           oriented box (obb), plus timings and cost
            face_parts.npy one int per face of your mesh: its part id, -1 = none
            parts.glb      your mesh cut into one coloured node per part
                           (part_00 is the largest by area)
            boxes.json     the parts' boxes, ready for `parts --boxes`
  parts:    xpart.glb      X-Part's parts, one node each, part_NN for box NN
            parts/part_NN.glb  the same parts one file each
            xpart.json     the summary
            (+ the segment files, when P3-SAM chose the boxes)

Coordinates are the GLB's own (Y up). Blender's importer turns them Z up:
(x, y, z) in the file is (x, -z, y) in Blender.

Plain urllib for the HTTP; usable as a module too: segment(path, out, ...)
and parts(path, out, ...) return the summary dict.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
import zlib

RUNPOD_API = "https://api.runpod.ai/v2"
USD_PER_SECOND = 1.34 / 3600  # ADA_24 (RTX 4090) serverless flex price, Dec 2026
POLL_SECONDS = 3
TIMEOUT_MINUTES = 45  # a first job also waits for a cold start (image pull + model load)
MAX_JOB_BYTES = 10 * 1024 * 1024
FINISHED = ("COMPLETED", "FAILED", "CANCELLED", "TIMED_OUT")
UNLABELLED = 0xFFFF


class WorkerFailed(Exception):
    pass


def read_env(path: str | None) -> dict:
    env = {k: os.environ.get(k) for k in ("RUNPOD_API_KEY", "HUNYUAN_ENDPOINT_ID")}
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


def mesh_payload(path: str) -> tuple[str, int]:
    """The GLB's geometry, faces in trimesh's order, as zlib + base64."""
    import numpy as np
    import trimesh

    loaded = trimesh.load(path, force="mesh", process=False)
    bare = trimesh.Trimesh(np.asarray(loaded.vertices), np.asarray(loaded.faces), process=False)
    bare.merge_vertices()  # joins UV seams; never reorders faces
    data = zlib.compress(bare.export(file_type="glb"), 6)
    return base64.b64encode(data).decode(), len(bare.faces)


class Endpoint:
    def __init__(self, endpoint_id: str, api_key: str, log=print):
        self.base, self.key, self.log = f"{RUNPOD_API}/{endpoint_id}", api_key, log

    def request(self, method: str, path: str, body: dict | None = None) -> dict:
        data = json.dumps(body, separators=(",", ":")).encode() if body is not None else (b"" if method == "POST" else None)
        ask = urllib.request.Request(
            self.base + path, data=data, method=method,
            headers={"authorization": f"Bearer {self.key}", "content-type": "application/json"},
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(ask, timeout=120) as response:
                    return json.loads(response.read().decode() or "{}")
            except urllib.error.HTTPError as error:
                if error.code >= 500 and attempt < 3:
                    time.sleep(3)
                    continue
                raise WorkerFailed(f"RunPod {method} {path} answered {error.code}: {error.read().decode()[:500]}") from error
            except urllib.error.URLError as error:
                if attempt < 3:
                    time.sleep(3)
                    continue
                raise WorkerFailed(f"RunPod could not be reached: {error.reason}") from error
        raise AssertionError("unreachable")

    def call(self, payload: dict) -> tuple[dict, dict[str, bytes], dict]:
        """Runs one job to the end: (summary, files by name, cost record)."""
        started = time.time()
        job = self.request("POST", "/run", {"input": payload}).get("id")
        if not job:
            raise WorkerFailed("RunPod gave no job id")
        self.log(f"hunyuan: queued {payload['task']} as job {job}")
        items, status = [], "IN_QUEUE"
        while status not in FINISHED:
            if time.time() - started > TIMEOUT_MINUTES * 60:
                self.request("POST", f"/cancel/{job}")
                raise WorkerFailed(f"still {status} after {TIMEOUT_MINUTES} minutes, cancelled")
            time.sleep(POLL_SECONDS)
            poll = self.request("GET", f"/stream/{job}")
            for item in poll.get("stream") or []:
                output = item.get("output") or {}
                if output.get("kind") == "info":
                    self.log(f"hunyuan: {json.dumps({k: v for k, v in output.items() if k != 'kind'})}")
                items.append(output)
            if poll.get("status") != status:
                self.log(f"hunyuan: job {job} {str(poll.get('status')).lower()} ({time.time() - started:.0f}s)")
            status = poll.get("status")
            if status in FINISHED and status != "COMPLETED":
                why = poll.get("error") or self.request("GET", f"/status/{job}").get("error") or "no error given"
                raise WorkerFailed(f"job {job} ended {status}: {str(why)[:3000]}")
        done = next((i for i in items if i.get("kind") == "done"), None)
        if done is None:
            raise WorkerFailed("the stream ended without a done item")
        files = join_files(items)
        about = self.request("GET", f"/status/{job}")
        execution_ms = about.get("executionTime") or 0
        record = {
            "job_id": job,
            "task": payload["task"],
            "delay_ms": about.get("delayTime"),
            "execution_ms": execution_ms,
            "wall_seconds": round(time.time() - started, 1),
            "usd_estimate": round(execution_ms / 1000 * USD_PER_SECOND, 4),
        }
        return done, files, record


def join_files(items: list) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for meta in (i for i in items if i.get("kind") == "file"):
        name = meta["file"]
        chunks = sorted((i for i in items if i.get("kind") == "chunk" and i.get("file") == name), key=lambda i: i["index"])
        if not chunks or len(chunks) != chunks[0]["total"]:
            raise WorkerFailed(f"{name}: got {len(chunks)} of {chunks[0]['total'] if chunks else '?'} chunks")
        data = b"".join(base64.b64decode(c["data"]) for c in chunks)
        if hashlib.sha256(data).hexdigest() != meta["sha256"]:
            raise WorkerFailed(f"{name}: sha256 mismatch")
        files[name] = data
    return files


def write_segment(out: str, summary: dict, files: dict[str, bytes]) -> None:
    import numpy as np

    labels = np.frombuffer(files["face_parts.u16"], dtype="<u2").astype(np.int32)
    labels[labels == UNLABELLED] = -1
    np.save(os.path.join(out, "face_parts.npy"), labels)
    with open(os.path.join(out, "parts.glb"), "wb") as f:
        f.write(files["parts.glb"])
    boxes = [{"part": p["id"], "min": p["aabb"]["min"], "max": p["aabb"]["max"]} for p in summary["segment"]["parts"]]
    with open(os.path.join(out, "boxes.json"), "w") as f:
        json.dump(boxes, f, indent=1)


def split_parts(glb: bytes, folder: str) -> list[str]:
    import trimesh

    os.makedirs(folder, exist_ok=True)
    scene = trimesh.load(io.BytesIO(glb), file_type="glb")
    written = []
    for node in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[node]
        mesh = scene.geometry[geom].copy()
        mesh.apply_transform(transform)
        path = os.path.join(folder, f"{node}.glb")
        mesh.export(path)
        written.append(path)
    return written


def _run(task: str, path: str, out: str, options: dict, env_file: str | None, dry_run: bool, log=print) -> dict:
    mesh_b64, faces = mesh_payload(path)
    payload = {"task": task, "mesh": mesh_b64, **{k: v for k, v in options.items() if v is not None}}
    size = len(json.dumps({"input": payload}))
    log(f"hunyuan: {os.path.basename(path)}: {faces} faces, job {size / 1e6:.1f} MB")
    if size > MAX_JOB_BYTES:
        raise WorkerFailed(f"the job is {size / 1e6:.1f} MB, over RunPod's 10 MB: decimate the mesh first (labels then index the decimated faces)")
    if dry_run:
        log(f"hunyuan: dry run, would send {json.dumps({k: v for k, v in payload.items() if k != 'mesh'})}")
        return {}
    env = read_env(env_file)
    endpoint = Endpoint(env["HUNYUAN_ENDPOINT_ID"], env["RUNPOD_API_KEY"], log)
    summary, files, record = endpoint.call(payload)
    summary["job"] = record
    summary["source"] = {"path": os.path.abspath(path), "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest(), "faces": faces}
    os.makedirs(out, exist_ok=True)
    if "face_parts.u16" in files:
        write_segment(out, summary, files)
    if task == "segment":
        with open(os.path.join(out, "segment.json"), "w") as f:
            json.dump(summary, f, indent=1)
    else:
        with open(os.path.join(out, "xpart.glb"), "wb") as f:
            f.write(files["xpart.glb"])
        summary["xpart"]["files"] = split_parts(files["xpart.glb"], os.path.join(out, "parts"))
        with open(os.path.join(out, "xpart.json"), "w") as f:
            json.dump(summary, f, indent=1)
    log(f"hunyuan: done in {record['wall_seconds']}s wall, {record['execution_ms'] / 1000:.0f}s billed (~${record['usd_estimate']}), written to {out}")
    return summary


def segment(path: str, out: str, postprocess: bool = True, seed: int = 42, max_faces: int | None = None,
            env_file: str | None = None, dry_run: bool = False, log=print) -> dict:
    return _run("segment", path, out, {"postprocess": postprocess, "seed": seed, "max_faces": max_faces}, env_file, dry_run, log)


def parts(path: str, out: str, boxes: list | None = None, seed: int = 42, steps: int | None = None,
          octree_resolution: int | None = None, part_faces: int | None = None, max_parts: int | None = None,
          max_faces: int | None = None, env_file: str | None = None, dry_run: bool = False, log=print) -> dict:
    options = {"boxes": boxes, "seed": seed, "steps": steps, "octree_resolution": octree_resolution,
               "part_faces": part_faces, "max_parts": max_parts, "max_faces": max_faces}
    return _run("parts", path, out, options, env_file, dry_run, log)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="task", required=True)
    for name in ("segment", "parts"):
        p = sub.add_parser(name)
        p.add_argument("mesh", help="a GLB (TRELLIS output or any mesh)")
        p.add_argument("--out", required=True, help="folder to write into")
        p.add_argument("--seed", type=int, default=42)
        p.add_argument("--max-faces", type=int, help="P3-SAM works on a copy decimated to this many faces; labels come back for every face")
        p.add_argument("--env", help="a .env file to read RUNPOD_API_KEY and HUNYUAN_ENDPOINT_ID from")
        p.add_argument("--dry-run", action="store_true", help="say what would be sent, send nothing")
        if name == "segment":
            p.add_argument("--no-postprocess", action="store_true", help="keep P3-SAM's small pieces unmerged")
        else:
            p.add_argument("--boxes", help="boxes.json from `segment` (or any [{min, max}, ...]); default: P3-SAM picks them")
            p.add_argument("--steps", type=int, help="diffusion steps (default 50)")
            p.add_argument("--octree-resolution", type=int, help="marching cubes grid (default 512)")
            p.add_argument("--part-faces", type=int, help="decimate each part to about this many faces (default 60000, 0 = keep all)")
            p.add_argument("--max-parts", type=int, help="keep only the largest N boxes (default 50, X-Part's limit)")
    args = ap.parse_args(argv)
    try:
        if args.task == "segment":
            segment(args.mesh, args.out, postprocess=not args.no_postprocess, seed=args.seed, max_faces=args.max_faces,
                    env_file=args.env, dry_run=args.dry_run)
        else:
            boxes = None
            if args.boxes:
                with open(args.boxes) as f:
                    boxes = [{"min": b["min"], "max": b["max"]} for b in json.load(f)]
            parts(args.mesh, args.out, boxes=boxes, seed=args.seed, steps=args.steps, octree_resolution=args.octree_resolution,
                  part_faces=args.part_faces, max_parts=args.max_parts, max_faces=args.max_faces,
                  env_file=args.env, dry_run=args.dry_run)
    except WorkerFailed as error:
        print(f"hunyuan: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
