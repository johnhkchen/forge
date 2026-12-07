"""Copies Forge's source files (the paid or unrepeatable ones) into the NUC's store, write-once, and records them.

    python3 scripts/store/sync_sources.py [--dry-run]

What counts as a source (store/README in the next step will grow this list):
    cottage/raw/*/mesh.glb, mesh.json          raw TRELLIS models and their job records
    cottage/pictures/*.png                     the drawn pictures they were made from
    runs/*/image.png, mesh.glb, brief.json, mesh.json   each run's picture, raw model and brief
    shots/**/*.glb, shots/**/motion*.json, plan.json, shotlist.json   motion clips and the plans behind them
    videos/**/*.mp4                            generated video
Only real files are taken: a link is skipped and listed (a link is how the 2026-12-06 cleanup lost three runs).
Nothing on the Mac is changed or deleted.

Each file is stored in forge-sources under its content hash (sha256/ab/<hash><ext>), never overwritten, and checked
against the store's own MD5 (its ETag) after the upload. store/sources.jsonl (tracked in git) records, per file:
the repo path, the key, the sha256, the size and the kind. Running it again only uploads what is new.
"""
import glob
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge_store import REPO, content_key, request, settings  # noqa: E402

PATTERNS = [
    ("trellis-raw", "cottage/raw/*/mesh.glb"), ("trellis-job", "cottage/raw/*/mesh.json"),
    ("picture", "cottage/pictures/*.png"),
    ("picture", "runs/*/image.png"), ("trellis-raw", "runs/*/mesh.glb"), ("brief", "runs/*/brief.json"), ("trellis-job", "runs/*/mesh.json"),
    ("motion", "shots/**/*.glb"), ("motion-plan", "shots/**/motion*.json"), ("motion-plan", "shots/**/plan.json"), ("motion-plan", "shots/**/shotlist.json"),
    ("video", "videos/**/*.mp4"),
]
MANIFEST = os.path.join(REPO, "store", "sources.jsonl")


def files():
    seen, links = {}, []
    for kind, pattern in PATTERNS:
        for p in sorted(glob.glob(os.path.join(REPO, pattern), recursive=True)):
            rel = os.path.relpath(p, REPO)
            if any(part == ".claude" for part in rel.split(os.sep)):
                continue
            if os.path.islink(p) or any(os.path.islink(os.path.join(REPO, *rel.split(os.sep)[:i])) for i in range(1, len(rel.split(os.sep)))):
                links.append(rel)
                continue
            if os.path.isfile(p) and rel not in seen:
                seen[rel] = kind
    return seen, links


def main():
    dry = "--dry-run" in sys.argv
    cfg = settings()
    known = {}
    if os.path.exists(MANIFEST):
        for line in open(MANIFEST):
            r = json.loads(line)
            known[r["path"]] = r
    todo, links = files()
    print(f"{len(todo)} source files found, {len(links)} links skipped", flush=True)
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    added = kept = failed = 0
    size_new = 0
    t0 = time.time()
    with open(MANIFEST, "a") as out:
        for rel, kind in todo.items():
            data = open(os.path.join(REPO, rel), "rb").read()
            key, digest = content_key(data, rel)
            if rel in known and known[rel]["sha256"] == digest:
                kept += 1
                continue
            if dry:
                print(f"would put {rel} ({len(data):,} bytes) -> {key}")
                continue
            status, headers, _ = request(cfg, "HEAD", "forge-sources", key)
            if status != 200:
                status, headers, body = request(cfg, "PUT", "forge-sources", key, data,
                                                extra={"x-amz-meta-sha256": digest, "x-amz-meta-path": rel.encode("ascii", "replace").decode(), "x-amz-meta-kind": kind})
                if status != 200:
                    print(f"FAIL put {rel}: HTTP {status}", flush=True)
                    failed += 1
                    continue
                size_new += len(data)
            etag = (headers.get("ETag") or headers.get("etag") or "").strip('"')
            if etag and "-" not in etag and etag != hashlib.md5(data).hexdigest():
                print(f"FAIL checksum {rel}: store has {etag}", flush=True)
                failed += 1
                continue
            out.write(json.dumps({"path": rel, "key": key, "sha256": digest, "bytes": len(data), "kind": kind,
                                  "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}) + "\n")
            out.flush()
            added += 1
            if added % 50 == 0:
                print(f"... {added} stored, {size_new / 1e6:,.0f} MB new, {time.time() - t0:.0f} s", flush=True)
    print(f"SYNC done: {added} stored (this run, {size_new / 1e6:,.0f} MB new), {kept} already recorded, {failed} failed, {len(links)} links skipped, {time.time() - t0:.0f} s")
    if links:
        print("links skipped (not sources; their targets are copied if they are real files under another path):")
        for l in links[:20]:
            print("  " + l)
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
