"""Thin a baked clip: a bone's track that never changes is kept as one key instead of one a frame.

    python3 scripts/motion/thin_glb.py <file.glb> [...]

A clip baked with a key every frame for every bone carries a scale track and most translation tracks that hold
the same number for the whole clip: on the screen tests, about half the file. Each of those becomes a single key
holding that number, which plays the same (a track holds its value outside its keys, in three.js and in
scripts/impostor/impostor.py alike). Tracks that move are left exactly as they are, and so is everything else in
the file; parts of the buffer nothing points to any more are dropped. A file with nothing to thin is not written.
Prints one line a file: its size before and after.
"""

import json
import os
import struct
import sys

WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
FLOAT = 5126
STILL = 1e-6  # a track whose every key is this close to its first holds still


def read(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, _, _ = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise ValueError("%s is not a .glb" % path)
    at, doc, blob = 12, None, b""
    while at < len(data):
        size, kind = struct.unpack_from("<I4s", data, at)
        chunk = data[at + 8:at + 8 + size]
        if kind == b"JSON":
            doc = json.loads(chunk)
        elif kind == b"BIN\x00":
            blob = chunk
        at += 8 + size
    return doc, blob


def floats(doc, blob, index):
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    n = acc["count"] * WIDE[acc["type"]]
    stride = view.get("byteStride")
    if acc["componentType"] != FLOAT or (stride and stride != 4 * WIDE[acc["type"]]):
        return None
    return struct.unpack_from("<%df" % n, blob, start)


def thin(doc, blob):
    """Mark the still tracks and give each a one-key sampler; returns how many were thinned."""
    added = []  # (accessor dict, bytes) for the new one-key accessors
    done = 0
    for clip in doc.get("animations") or []:
        users = {}
        for ch in clip["channels"]:
            users[ch["sampler"]] = users.get(ch["sampler"], 0) + 1
        still = []
        for ch in clip["channels"]:
            sampler = clip["samplers"][ch["sampler"]]
            out = doc["accessors"][sampler["output"]]
            if users[ch["sampler"]] != 1 or sampler.get("interpolation", "LINEAR") == "CUBICSPLINE" or out["count"] < 3:
                continue
            values = floats(doc, blob, sampler["output"])
            times = floats(doc, blob, sampler["input"])
            if values is None or times is None:
                continue
            k = WIDE[out["type"]]
            first = values[:k]
            if all(abs(v - first[i % k]) <= STILL for i, v in enumerate(values)):
                still.append((sampler, first, times[0], out["type"]))
        movers = len(clip["channels"]) - len(still)
        if not movers and still:  # keep one track whole, so the clip keeps its length
            still.pop()
        for sampler, first, t0, kind in still:
            sampler["input"] = len(doc["accessors"]) + len(added)
            added.append(({"componentType": FLOAT, "count": 1, "type": "SCALAR", "min": [t0], "max": [t0]}, struct.pack("<f", t0)))
            sampler["output"] = len(doc["accessors"]) + len(added)
            added.append(({"componentType": FLOAT, "count": 1, "type": kind}, struct.pack("<%df" % len(first), *first)))
            done += 1
    return added, done


def repack(doc, blob, added):
    """A new buffer holding only the views something still points to, then the new one-key accessors."""
    used = set()

    def look(x):
        if isinstance(x, dict):
            for key, value in x.items():
                if key == "bufferView" and isinstance(value, int):
                    used.add(value)
                else:
                    look(value)
        elif isinstance(x, list):
            for value in x:
                look(value)

    accessors_in_use = set()

    def mark(x):
        if isinstance(x, dict):
            for key, value in x.items():
                if key in ("indices", "input", "output", "inverseBindMatrices") and isinstance(value, int):
                    accessors_in_use.add(value)
                elif key == "attributes" or key == "targets":
                    for v in (value.values() if isinstance(value, dict) else [t for target in value for t in target.values()]):
                        accessors_in_use.add(v)
                else:
                    mark(value)
        elif isinstance(x, list):
            for value in x:
                mark(value)

    old_count = len(doc["accessors"])
    doc["accessors"] += [a for a, _ in added]
    for key in ("meshes", "skins", "animations"):
        mark(doc.get(key) or [])
    # accessors nothing reads become empty shells pointing nowhere, so every index stays where it was
    for i, acc in enumerate(doc["accessors"][:old_count]):
        if i not in accessors_in_use and "bufferView" in acc and not acc.get("sparse"):
            acc.pop("bufferView")
            acc.pop("byteOffset", None)
    for key in ("accessors", "images", "extensions", "meshes"):
        look(doc.get(key) or [])
    out, moved = bytearray(), {}
    for i, view in enumerate(doc["bufferViews"]):
        if i not in used:
            continue
        while len(out) % 4:
            out.append(0)
        start = view.get("byteOffset", 0)
        moved[i] = len(out)
        out += blob[start:start + view["byteLength"]]
    views = []
    renumber = {}
    for i, view in enumerate(doc["bufferViews"]):
        if i in used:
            renumber[i] = len(views)
            views.append(dict(view, byteOffset=moved[i]))
    for acc, data in added:
        while len(out) % 4:
            out.append(0)
        renumber_index = len(views)
        views.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(data)})
        out += data
        acc["bufferView"] = renumber_index
    added_views = {id(a) for a, _ in added}

    def point(x):
        if isinstance(x, dict):
            for key, value in list(x.items()):
                if key == "bufferView" and isinstance(value, int) and id(x) not in added_views:
                    x[key] = renumber[value]
                else:
                    point(value)
        elif isinstance(x, list):
            for value in x:
                point(value)

    for key in ("accessors", "images", "extensions", "meshes"):
        point(doc.get(key) or [])
    doc["bufferViews"] = views
    while len(out) % 4:
        out.append(0)
    doc["buffers"] = [dict(doc["buffers"][0], byteLength=len(out))]
    return bytes(out)


def write(path, doc, blob):
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    total = 12 + 8 + len(text) + 8 + len(blob)
    with open(path + ".thin", "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(text), b"JSON") + text)
        f.write(struct.pack("<I4s", len(blob), b"BIN\x00") + blob)
    os.replace(path + ".thin", path)


def main(paths):
    for path in paths:
        before = os.path.getsize(path)
        doc, blob = read(path)
        if len(doc.get("buffers") or []) != 1:
            print("thin: %s skipped (not one buffer)" % path)
            continue
        added, done = thin(doc, blob)
        if not done:
            print("thin: %s %d KB, nothing to thin" % (path, before // 1024))
            continue
        blob = repack(doc, blob, added)
        write(path, doc, blob)
        print("thin: %s %d KB -> %d KB (%d still tracks made one key)" % (path, before // 1024, os.path.getsize(path) // 1024, done))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
