"""Bakes a cleaned piece into a flat picture card the room lights, as the toons are. Free: a headless Chrome and the page's own code.

    python3 scripts/cottage/bake_card.py ID MESH --fit W,D,H [--species oak] [--views 4|2] [--sizes 48,32,24,16,12,8] [--port 8074]
    python3 scripts/cottage/bake_card.py ID RECIPE --recipe [--sizes 24,16,12,8] [--port 8075]      # a joinery recipe, not a mesh

MESH is a name in cottage/meshes/ (cottage/meshes/MESH.glb). --fit is the kind's size in metres, as the level fits the
mesh. The picturing is gallery/cottage-cards.js `bakeCard`: the game's fixed camera from four corners (or two, front
and back, the others drawn as mirrors), each pixel the colour most of its patch has, which way it faces, and a one-pixel
line. Writes cottage/sprites/ID.png and ID.json; a kind with `"card": "ID"` is then drawn as the card.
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
    name, mesh = args[0], args[1]
    ask = {"url": "cottage/meshes/%s.glb" % mesh, "id": name, "fit": [float(v) for v in opt("--fit", "1,1,1").split(",")],
           "species": opt("--species", None), "views": int(opt("--views", "4"))}
    if "--recipe" in args:   # MESH names a joinery recipe (cottage/joinery.json) to bake instead of a mesh (round four)
        recipe = json.load(open(os.path.join(REPO, "cottage", "joinery.json")))["recipes"][mesh]
        ask.update({"url": None, "recipe": recipe})
        if "--fit" not in args:
            ask["fit"] = [recipe["w"], recipe["d"], recipe["h"]]
    if "--sizes" in args:
        ask["sizes"] = [int(v) for v in opt("--sizes", "").split(",")]
    page = Page("http://localhost:%s/" % opt("--port", "8074"), gpu=True)
    try:
        page.open("#/")
        page.until("document.readyState === 'complete'", 30)
        page.tab.sock.settimeout(600)
        got = json.loads(page.value("import('./cottage-cards.js').then((m) => m.bakeCard(%s)).then((r) => JSON.stringify(r)).catch((e) => JSON.stringify({ error: String(e.stack || e) }))" % json.dumps(ask), wait=True))
        if got.get("error"):
            raise SystemExit("CARD failed: %s" % got["error"])
        out = os.path.join(REPO, "cottage", "sprites")
        with open(os.path.join(out, name + ".png"), "wb") as f:
            f.write(base64.b64decode(got["png"].split(",", 1)[1]))
        meta = got["meta"]
        meta["png_bytes"] = os.path.getsize(os.path.join(out, name + ".png"))
        with open(os.path.join(out, name + ".json"), "w") as f:
            json.dump(meta, f, indent=1)
        print("CARD %s from %s: %d views at %d sizes, a sheet of %d by %d, %d colours (%d before merging), %.2f MB in memory, %.0f KB to fetch" % (
            name, mesh, meta["views"], len(meta["sizes"]), meta["sheet"][0], meta["sheet"][1], meta["colours"], meta["colours_before_merging"], meta["memory_mb"], meta["png_bytes"] / 1e3))
    finally:
        page.close()


if __name__ == "__main__":
    main()
