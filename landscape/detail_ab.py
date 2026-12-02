"""The detail retry's A/B: v1 against v2 of each of the six pieces, from the Codex picture to the dollhouse bake. Free.

    python3 landscape/detail_ab.py level              # cottage/levels/detail-ab-<name>.json: v1, v2 and v2-rich of one piece, in a row
    python3 landscape/detail_ab.py shots [--port 8070] # landscape/detail/ab-<name>.jpg, one sheet a kind

A sheet, top to bottom:
  1. the Codex pictures, v1 | v2
  2. the raw TRELLIS meshes (landscape/render_raw.py), v1 | v2
  3. the bakes in the dollhouse renderer at Plan zoom (8 pixels a metre, as the whole level on a phone), blown up 6x
     with square pixels: v1 | v2 | v2-rich
  4-6. the same at Visit zoom (32 pixels a metre, as when following a toon), 2x: afternoon, dusk (the banded lamp
     light), and winter (the season swap)
v1 and v2 are baked by the same recipe (cottage/pipeline.json; 64 px, 300-700 triangles). v2-rich is v2 with three
times the triangles and a 256 px picture: if it is no better than v2, the bake is not what limits the detail.
Plan is in the afternoon light. In each bake row, left to right (up the slope): v1, v2, v2-rich.
"""
import base64
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(HERE, "detail")
NAMES = ["boulder", "rock-cluster", "shrub-round", "tree-broadleaf", "oak", "fern-clump"]
WAYS = ["v1", "v2", "v2rich"]
GAP, ROW = 4.0, 5.0


def mesh_of(name, way):
    return {"v1": f"{name}-v1", "v2": name, "v2rich": f"{name}-v2rich"}[way]


def level():
    for name in NAMES:
        one(name)


def one(name):
    kinds = json.load(open(os.path.join(REPO, "catalogue", "resort.json")))["kinds"]
    own, items = {}, []
    for c, way in enumerate(WAYS):
        kind = name if way == "v2" else f"{name}-{way}"
        if way != "v2":
            own[kind] = {**kinds[name], "mesh": mesh_of(name, way), "name": f"{kinds[name]['name']} ({way})"}
        items.append({"kind": kind, "x": 2.5 + c * GAP, "y": 2.5, "rot": 0})
    w, d = 2 + len(WAYS) * GAP, 6
    lvl = {
        "format": "forge-level/1", "id": f"detail-ab-{name}", "name": f"The detail retry: {kinds[name]['name'].lower()}, v1, v2 and v2 baked richer", "grid": 0.125, "catalogue": "../catalogue.json",
        "lede": "Left to right (going up the slope): as first made (v1), drawn again with carved detail and baked the same way (v2), and v2 baked with three times the triangles and a 256-pixel picture.",
        "site": {"w": w, "d": d, "season": "summer", "top": 4}, "seasons": ["spring", "summer", "autumn", "winter"], "time": {"hour": 18, "dusk": 0.55},
        "kinds": own, "floors": [{"index": 0, "z": 0, "name": "Ground"}], "buildings": [], "rooms": [], "build": {"wall": {"thick": 0.125, "cut": 0.3}, "stairs": []},
        "layout": {"items": []},
        "landscape": {"terrain": {"cell": 2, "step": 0.25, "heights": [[0] * (int(w // 2) + 1) for _ in range(int(d // 2) + 1)]}, "paths": [], "patios": [], "fences": [],
                      "items": items, "backdrop": {"resort": []}},
        "lights": {"fittings": []}, "occupants": [],
    }
    with open(os.path.join(REPO, "cottage", "levels", f"detail-ab-{name}.json"), "w") as f:
        json.dump(lvl, f, indent=1)
        f.write("\n")
    print(f"LEVEL written cottage/levels/detail-ab-{name}.json")


# The rows of bakes: zoom, pixels a metre, and the hour (the dusk slider) or the season
SHOTS = [("plan", 8, "afternoon"), ("visit", 32, "afternoon"), ("visit", 32, "dusk"), ("visit", 32, "winter")]
DUSK = {"afternoon": 0.15, "dusk": 0.55, "winter": 0.3}


# Frame one row at a given number of picture pixels to the metre: the region is grown or shrunk round the row until the
# page's own framing lands on that size, then the canvas is read back.
FRAME = """
  c.state.live = false; c.clock = 100; c.state.pan = [0, 0]; c.state.dusk = %(dusk)s;
  const cx = %(cx)s, cz = %(cz)s, target = %(ppm)s; let s = 12;
  for (let k = 0; k < 5; k++) { const h = s; c.region = () => ({ x0: cx - h, z0: cz - h, x1: cx + h, z1: cz + h, top: 0 }); c.draw(); s = s * c.ppm / target; }
  c.draw();
  return JSON.stringify({ ppm: c.ppm, size: c.size, url: c.canvas.toDataURL('image/png') });
"""


def shots(port):
    sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
    sys.path.insert(0, os.path.join(REPO, "scripts", "cottage"))
    from test_walkabout import Page  # noqa: E402
    from test_cottage import SET, cottage  # noqa: E402
    tmp = os.path.join(OUT, ".work")
    os.makedirs(tmp, exist_ok=True)
    page = Page("http://localhost:%s/" % port, gpu=True)
    got = {}
    try:
        page.size(1000, 800, 1, False)
        for season in ["summer", "winter"]:
            for name in NAMES:
                page.open(f"#/cottage/detail-ab-{name}" + ("" if season == "summer" else "@winter"))
                time.sleep(0.5)
                page.until(SET, 90)
                for zoom, ppm, hour in SHOTS:
                    if (season == "winter") != (hour == "winter"):
                        continue
                    cx, cz = 2.5 + GAP, 2.5
                    res = json.loads(cottage(page, FRAME % {"dusk": DUSK[hour], "cx": cx, "cz": cz, "ppm": ppm}))
                    path = os.path.join(tmp, f"{name}-{zoom}-{hour}.png")
                    with open(path, "wb") as f:
                        f.write(base64.b64decode(res["url"].split(",", 1)[1]))
                    got[(name, zoom, hour)] = (path, res["ppm"], res["size"])
    finally:
        page.close()
    raw = os.path.join(OUT, "raw")
    label = lambda text: "null"   # (this ffmpeg has no drawtext: the rows are named in the docstring above)
    for name in NAMES:
        parts = []
        # 1 and 2: pictures and raw renders, two squares of 450
        pics = [os.path.join(REPO, "cottage", "pictures", "small", f"{name}-v1-lowdetail.jpg"), os.path.join(REPO, "cottage", "pictures", "small", f"{name}.jpg")]
        raws = [os.path.join(raw, f"{name}-v1.png"), os.path.join(raw, f"{name}.png")]
        for row, (a, b, la, lb) in enumerate([(pics[0], pics[1], "v1 picture", "v2 picture"), (raws[0], raws[1], "v1 raw TRELLIS", "v2 raw TRELLIS")]):
            out = os.path.join(tmp, f"{name}-row{row}.png")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-i", b, "-filter_complex",
                            # (the raw renders have a clear background: laid on white)
                            f"color=white:s=450x450[w0];color=white:s=450x450[w1];[0:v]scale=450:450[a0];[1:v]scale=450:450[b0];[w0][a0]overlay=shortest=1[a];[w1][b0]overlay=shortest=1[b];[a][b]hstack,pad=1350:450:225:0:white",
                            out], check=True)
            parts.append(out)
        # 3 and 4: the bakes; the row of three is in the middle of the canvas
        for zoom, ppm, season in SHOTS:
            times = 6 if zoom == "plan" else 2
            path, ppm, (w, h) = got[(name, zoom, season)]
            cw, ch = 1350 // times, 450 // times
            out = os.path.join(tmp, f"{name}-{zoom}-{season}-crop.png")
            text = f"{zoom.capitalize()}: {ppm} px a metre{' (x' + str(times) + ')' if times > 1 else ''}, {season}  -  v1 | v2 | v2 rich"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf",
                            f"crop={min(cw, w)}:{min(ch, h)}:{max(0, (w - cw) // 2)}:{max(0, (h - ch) // 2)},scale=1350:450:flags=neighbor,{label(text)}", out], check=True)
            parts.append(out)
        sheet = os.path.join(OUT, f"ab-{name}.jpg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *[x for p in parts for x in ("-i", p)], "-filter_complex", f"vstack=inputs={len(parts)}", "-q:v", "3", sheet], check=True)
        print(f"SHEET landscape/detail/ab-{name}.jpg")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] == "level":
        level()
    if args and args[0] == "shots":
        shots(args[args.index("--port") + 1] if "--port" in args else "8070")
