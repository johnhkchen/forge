"""Bakes the resort's people into sheets of flat cards. Free: a headless Chrome and the page's own code.

    python3 scripts/resort/bake_cards.py [who ...] [--port 8094] [--ppm 128] [--out DIR] [--anims a,b] [--views 35,145] [--faces DIR]

--out bakes somewhere else (to try a change without touching what the resort shows), --anims pictures only those
poses, --views pictures from those sides (see VIEWS), and --faces saves each head seen straight on, as it was and
with each drawn expression, to look at.

For each person (resort/pieces.py's people, and the cottage's four walkers), the rigged, walking figure
(resort/figures/<who>/<who>-walk.glb, or cottage/figures/<who>/<who>-walk.glb) is pictured by
gallery/resort-bake.js `bakeCards`: from the front and from behind, a quarter turned (or from the sides VIEWS lists),
the walk and the poses that person's job needs. Writes resort/cards/<who>.png (one byte a pixel: the number of a colour) and <who>.json (the
palette, the frames, the cell). The gallery must be running on --port, from this checkout.
"""
import base64
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import Page  # noqa: E402

CARDS = os.path.join(REPO, "resort", "cards")

# who: (the figure's .glb as the gallery serves it, how tall in metres, the poses pictured)
JOBS = {
    "visitor": ["walk", "idle", "run", "jump", "sit"],
    "conductor": ["walk", "idle", "wave"],
    "postie": ["walk", "idle", "carry", "hand"],
    "illustrator": ["walk", "idle", "paint", "hand"],
    "sculptor": ["walk", "idle", "sculpt", "hand"],
    "finisher": ["walk", "idle", "finish", "hand"],
    "puppeteer": ["walk", "idle", "fit", "hand"],
    "performer": ["walk", "idle"],
    "inbetweener": ["walk", "idle", "draw", "hand"],
    "pixelartist": ["walk", "idle", "draw", "hand"],
    "archivist": ["walk", "idle", "file", "carry"],
    "producer": ["walk", "idle", "carry", "hand", "point"],
    "lineworker": ["walk", "idle", "fit", "wave"],
}
JOBS["sculptor-built"] = JOBS["sculptor"]   # the sculptor made again in the style on trial
# the sides a person is pictured from, in degrees round from their front towards their right (0 the front, 90 the
# right side, 180 the back). Each side but the dead front and back is shown mirrored for the left too, and the game
# shows whichever is nearest to how the person is turned to the eye. Not listed: [35, 145], the front and the back a
# quarter turned (four directions, the card turning over like paper between them). Every side costs a whole set of
# frames, so only the visitor, who is seen from every way round and close up, has eight directions. Keep the first
# two a front quarter and a back quarter: a card laid flat (resort-engine.js `flat.view`) means those by 0 and 1.
VIEWS = {
    "visitor": [45, 135, 0, 90, 180],
}
# the cottage's walkers, who come through the building as work in progress and walk out
PAST = {"santa": 1.78, "troll": 2.3, "lizardkin": 1.9, "pirate-deckhand": 1.78}


def people():
    import importlib.util
    spec = importlib.util.spec_from_file_location("resort_pieces", os.path.join(REPO, "resort", "pieces.py"))
    pieces = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pieces)
    out = {}
    for name, (_, tall, _) in pieces.PEOPLE.items():
        who = name.removeprefix("res-")
        glb = os.path.join(REPO, "resort", "figures", who, who + "-walk.glb")
        if os.path.exists(glb):
            out[who] = ("resort/figures/%s/%s-walk.glb" % (who, who), tall, JOBS.get(who, ["walk", "idle"]))
    for who, tall in PAST.items():
        if os.path.exists(os.path.join(REPO, "cottage", "figures", who, who + "-walk.glb")):
            out[who] = ("cottage/figures/%s/%s-walk.glb" % (who, who), tall, ["walk", "idle"])
    return out


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--port", "--ppm", "--faces", "--out", "--anims", "--views"))]
    every = people()
    cards = opt("--out", CARDS)   # --out: somewhere else, to try a change without touching what the resort shows
    os.makedirs(cards, exist_ok=True)
    page = Page("http://localhost:%s/" % opt("--port", "8094"), gpu=True)
    try:
        page.open("#/casting")
        page.until("document.readyState === 'complete'", 30)
        page.tab.sock.settimeout(600)
        for who in names or list(every):
            if who not in every:
                print("BAKE %s: no rigged figure yet" % who)
                continue
            url, tall, anims = every[who]
            anims = opt("--anims", ",".join(anims)).split(",")
            views = [int(v) for v in opt("--views", ",".join(str(v) for v in VIEWS.get(who, [35, 145]))).split(",")]
            ask = {"url": url, "id": who, "height": tall, "ppm": int(opt("--ppm", "128")), "anims": anims, "views": views}
            got = json.loads(page.value("import('./resort-bake.js').then((m) => m.bakeCards(%s)).then((r) => JSON.stringify(r)).catch((e) => JSON.stringify({ error: String(e.stack || e) }))" % json.dumps(ask), wait=True))
            if got.get("error"):
                print("BAKE %s FAILED: %s" % (who, got["error"][:400]))
                continue
            raw = os.path.join(cards, who + ".rgba.png")
            with open(raw, "wb") as f:
                f.write(base64.b64decode(got["png"].split(",", 1)[1]))
            # one byte a pixel on disk too: a grey PNG is a third of the size to fetch
            out = os.path.join(cards, who + ".png")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-pix_fmt", "gray", out], check=True)
            os.remove(raw)
            meta = got["meta"]
            # the head straight on, as it was and with each drawn expression: to look at
            if "--faces" in args and got.get("faces"):
                os.makedirs(opt("--faces", ""), exist_ok=True)
                for kind, data in got["faces"].items():
                    with open(os.path.join(opt("--faces", ""), "%s-%s.png" % (who, kind)), "wb") as f:
                        f.write(base64.b64decode(data.split(",", 1)[1]))
                print("FACE %s: %s" % (who, json.dumps(got.get("found"))))
            meta["png_bytes"] = os.path.getsize(out)
            # how fast the walk goes over the ground at this size, so a card can step at the pace it moves (no sliding feet)
            record = os.path.join(REPO, url.replace(".glb", ".json"))
            if os.path.exists(record):
                gait = json.load(open(record)).get("gait") or {}
                if gait.get("speed_m_s"):
                    meta["walk"]["speed"] = round(gait["speed_m_s"] * meta["walk"].get("scale", 1), 3)
                    # a pose that is the pipeline's walk (the walk itself, or carrying on it) covers exactly that much ground a
                    # cycle: the walk was made with its planted foot going back at that speed. What the baker read off the
                    # ankles is kept beside it (an ankle travels a little less than the ball of the foot does).
                    for pose in meta["anims"].values():
                        if pose.get("limbs") and pose["seconds"] == meta["walk"]["seconds"]:
                            pose["stride_read"], pose["stride"] = pose["stride"], round(meta["walk"]["speed"] * meta["walk"]["seconds"], 3)
            with open(os.path.join(cards, who + ".json"), "w") as f:
                json.dump(meta, f, indent=1)
            print("BAKE %s: %d sides (%s), %d frames a side (%s), cell %d by %d, sheet %d by %d, %d colours, %.2f MB in memory, %.0f KB to fetch" % (
                who, len(meta["view_deg"]), ",".join(str(v) for v in meta["view_deg"]), meta["frames"], ", ".join("%s %d" % (k, v["frames"]) for k, v in meta["anims"].items()), meta["cell"][0], meta["cell"][1],
                meta["sheet"][0], meta["sheet"][1], len(meta["palette"]), meta["memory_mb"], meta["png_bytes"] / 1e3), flush=True)
    finally:
        page.close()


if __name__ == "__main__":
    main()
