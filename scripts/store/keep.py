"""Puts a paid or unrepeatable file into the NUC's store the moment it exists, and records it.

    python3 scripts/store/keep.py KIND FILE [FILE ...]      # kind: trellis-raw, trellis-job, picture, brief, ...
    python3 scripts/store/keep.py --ready                    # can the store be written to right now? (sends one small HEAD)

    from keep import keep, ready
    keep([("cottage/raw/armchair/mesh.glb", "trellis-raw"), ("cottage/raw/armchair/mesh.json", "trellis-job")])

The same rules as scripts/store/sync_sources.py, one file at a time: real files only (a link is refused: a link is
how the 2026-12-06 cleanup lost three runs), stored in forge-sources under the content hash, never overwritten,
checked against the store's own MD5 (its ETag), and one line a file appended to store/sources.jsonl (kept with
the code): the repo path, the key, the sha256, the size and the kind. A file already recorded with the same
content is left alone. Nothing on the Mac is changed or deleted.

scripts/cottage/meshes.py calls this after every TRELLIS job (the raw mesh, its job record, the picture it was made
from and the words the picture was drawn from), and scripts/cottage/draw.py after every picture, so a paid output
is never only in a folder that is left out of the repo.
"""
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge_store import REPO, content_key, request, settings  # noqa: E402

MANIFEST = os.path.join(REPO, "store", "sources.jsonl")


class StoreError(RuntimeError):
    pass


def recorded() -> dict:
    known = {}
    if os.path.exists(MANIFEST):
        for line in open(MANIFEST):
            if line.strip():
                r = json.loads(line)
                known[(r["path"], r["sha256"])] = r
    return known


def is_link(rel: str) -> bool:
    parts = rel.split(os.sep)
    return any(os.path.islink(os.path.join(REPO, *parts[:i])) for i in range(1, len(parts) + 1))


def ready() -> bool:
    """Can forge-sources be reached with the read-and-write key? Nothing is written."""
    try:
        status, _, _ = request(settings(), "HEAD", "forge-sources", "_health/status.json")
    except (SystemExit, OSError):
        return False
    return status in (200, 404)   # 404: reached and allowed, the health note is just not there


def keep(files: list, quiet: bool = False) -> list:
    """files: (path, kind) pairs; a path is absolute or from the repo's top. Returns the records, new or already there.
    Raises StoreError if a file is a link, is outside this checkout, or the store refuses it."""
    cfg, known, out = settings(), recorded(), []
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    for path, kind in files:
        full = path if os.path.isabs(path) else os.path.join(REPO, path)
        rel = os.path.relpath(full, REPO)
        if rel.startswith(".."):
            raise StoreError(f"{path} is outside this checkout: only this checkout's own files are stored from here")
        if is_link(rel):
            raise StoreError(f"{rel} is a link, not a file: links are never stored")
        if not os.path.isfile(full):
            raise StoreError(f"{rel} is not there")
        data = open(full, "rb").read()
        key, digest = content_key(data, rel)
        if (rel, digest) in known:
            out.append(known[(rel, digest)])
            continue
        try:
            status, headers, _ = request(cfg, "HEAD", "forge-sources", key)
            if status != 200:
                status, headers, _ = request(cfg, "PUT", "forge-sources", key, data,
                                             extra={"x-amz-meta-sha256": digest, "x-amz-meta-path": rel.encode("ascii", "replace").decode(), "x-amz-meta-kind": kind})
                if status != 200:
                    raise StoreError(f"the store refused {rel}: HTTP {status}")
        except OSError as error:
            raise StoreError(f"the store could not be reached for {rel}: {error}") from error
        etag = (headers.get("ETag") or headers.get("etag") or "").strip('"')
        if etag and "-" not in etag and etag != hashlib.md5(data).hexdigest():
            raise StoreError(f"{rel}: the store's checksum {etag} is not the file's")
        record = {"path": rel, "key": key, "sha256": digest, "bytes": len(data), "kind": kind, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        with open(MANIFEST, "a") as f:
            f.write(json.dumps(record) + "\n")
        known[(rel, digest)] = record
        out.append(record)
        if not quiet:
            print(f"KEPT {rel} ({len(data):,} bytes, {kind}) -> forge-sources/{key}", flush=True)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--ready"]:
        ok = ready()
        print("READY the store can be written to" if ok else "NOT READY the store cannot be reached with the read-and-write key")
        sys.exit(0 if ok else 1)
    if len(a) < 2:
        raise SystemExit(__doc__)
    try:
        keep([(p, a[0]) for p in a[1:]])
    except StoreError as error:
        raise SystemExit(f"NOT KEPT {error}")
