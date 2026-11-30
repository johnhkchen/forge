"""Bakes a rigged, walking toon into a pixel sprite sheet for the cottage. Free: a headless Chrome and the page's own code.

    python3 scripts/cottage/bake_sprites.py ID GLB_URL [--height 1.78] [--head 1.2] [--limbs 1.12] [--sample 4] [--no-face] [--stride 0.65] [--sizes 64,48,32] [--port 8065]
    python3 scripts/cottage/bake_sprites.py ID GLB_URL --flat [--colours 16] [--lift 0.7] [--head 1.1]     # the first kind of sheet

The sheet is the figure's paint with no light on it, and beside it (ID-normals.png) which way every pixel faces, so the
page lights him as it lights a chair (gallery/cottage-sprites.js `bakeLit`).

GLB_URL is where the gallery on --port serves the rigged .glb (runs/<run>/profiles/lowpoly-walk.glb, or
cottage/figures/<id>/<id>-walk.glb). The picturing is gallery/cottage-sprites.js `bake()`: the game's own fixed camera,
two angles (the other two are mirrors), walk, idle, reach, sit and doze, at every size the camera uses, cut to a few
colours with a one-pixel line. Writes cottage/sprites/<ID>.png and <ID>.json (frames, sizes, memory).
"""
import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import Page  # noqa: E402


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    name, url = args[0], args[1]
    page = Page("http://localhost:%s/" % opt("--port", "8065"), gpu=True)
    try:
        page.open("#/")
        page.until("document.readyState === 'complete'", 30)
        ask = {"url": url, "id": name, "colours": int(opt("--colours", "16"))}
        if "--head" in args:
            ask["head"] = float(opt("--head", "1"))
        if "--lift" in args:
            ask["lift"] = float(opt("--lift", "1"))
        if "--height" in args:
            ask["height"] = float(opt("--height", "1.78"))
        flat = "--flat" in args   # the first kind of sheet: lit once in the bake, a flat line (kept to set beside the new kind)
        if "--sizes" in args:
            ask["sizes"] = [int(x) for x in opt("--sizes", "").split(",")]
        if not flat:
            ask.pop("colours", None); ask.pop("lift", None)
            ask["head"] = float(opt("--head", "1.2")); ask["limbs"] = float(opt("--limbs", "1.12")); ask["sample"] = int(opt("--sample", "4")); ask["face"] = "--no-face" not in args
        page.tab.sock.settimeout(600)
        got = json.loads(page.value("import('./cottage-sprites.js').then((m) => m.%s(%s)).then((r) => JSON.stringify(r)).catch((e) => JSON.stringify({ error: String(e.stack || e) }))" % ("bake" if flat else "bakeLit", json.dumps(ask)), wait=True))
        if got.get("error"):
            raise SystemExit("BAKE failed: %s" % got["error"])
        out = os.path.join(REPO, "cottage", "sprites")
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, name + ".png"), "wb") as f:
            f.write(base64.b64decode(got["png"].split(",", 1)[1]))
        if got.get("normals"):
            with open(os.path.join(out, name + "-normals.png"), "wb") as f:
                f.write(base64.b64decode(got["normals"].split(",", 1)[1]))
        meta = got["meta"]
        if got.get("normals"):
            meta["normals_bytes"] = os.path.getsize(os.path.join(out, name + "-normals.png"))
        meta["png_bytes"] = os.path.getsize(os.path.join(out, name + ".png"))
        if "--stride" in args:  # how far one turn of the walk carries him (the rig's own gait), so his feet keep pace with the ground
            meta["walk"]["stride_m"] = float(opt("--stride", "0.8"))
        with open(os.path.join(out, name + ".json"), "w") as f:
            json.dump(meta, f, indent=1)
        print("BAKE %s: %d frames (%s) at %d sizes, a sheet of %d by %d, %d colours, %.2f MB in memory, %.0f KB to fetch" % (
            name, meta["frames"], ", ".join("%s %d" % (k, v["frames"]) for k, v in meta["anims"].items()), len(meta["sizes"]), meta["sheet"][0], meta["sheet"][1],
            meta["colours"], meta["memory_mb"], meta["png_bytes"] / 1e3))
    finally:
        page.close()


if __name__ == "__main__":
    main()
