"""Comparison sheets for the pottery's exhibits: what survives each stage of the pipeline. Free; background Blender, two at a time.

    python3 pottery/compare.py [names] [--from CHECKOUT]   # every exhibit with a raw mesh, or the ones named

For each piece, one sheet, pottery/compare/<name>.jpg, and its numbers, pottery/compare/<name>.json. Four columns:

  picture   the Codex picture (the TRELLIS input)
  raw       TRELLIS's raw mesh, some 290,000 triangles (cottage/raw/<name>/mesh.glb)
  Visit     the clean-up at 256 pixels (cottage/meshes/visit/<name>.glb: `meshes.py clean <name> --profile visit`)
  Plan      the clean-up at 128 pixels (cottage/meshes/<name>.glb: `meshes.py clean <name>`)

and three rows, each from the game's corner (south-east, 30 degrees down):

  close     512 pixels across, so the stage itself is judged (the raw in its own materials, scripts/cottage/render_raw.py)
  32 px/m   the size it is drawn when the camera follows a toon or looks at one building (each pixel blown up)
  8 px/m    the size of the whole-place view (each pixel blown up)

The pictures and numbers are scripts/cottage/lab_render.py's (colour difference from the raw and from the picture in
CIE Lab, speckle at game size). --from reads the raw meshes, pictures and bakes from another checkout (the one the
paid step ran in), and writes the sheets here.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = os.path.join(HERE, "compare")
WORK = os.path.join(REPO, "cottage", "raw", ".compare")   # (out of git, with the raw meshes)


def size_of(name):
    """The piece's biggest measure in metres, as the world has it: the exhibit's own, or a catalogue kind's with that mesh."""
    ex = json.load(open(os.path.join(HERE, "exhibits.json")))
    if name in ex["exhibits"]:
        e = ex["exhibits"][name]
        return max(e["w"], e["d"], e["h"])
    if name in ex["studio"]:
        s = ex["studio"][name]
        return max(s["w"], s["d"], s["h"])
    for path in ("catalogue/resort.json", "cottage/catalogue.json"):
        for kind in json.load(open(os.path.join(REPO, path)))["kinds"].values():
            if kind.get("mesh") == name and kind.get("w"):
                return max(kind["w"], kind["d"], kind.get("h", 1))
    return 1.0


def label_of(name):
    ex = json.load(open(os.path.join(HERE, "exhibits.json")))
    e = ex["exhibits"].get(name)
    return (f"{e['n']}. {e['title']}", f"Tests: {e['variable']}", f"We expect: {e['hypothesis']}") if e else (name, "", "")


def piece(name, root):
    raw = os.path.join(root, "cottage", "raw", name, "mesh.glb")
    picture = os.path.join(root, "cottage", "pictures", name + ".png")
    visit, plan = os.path.join(root, "cottage", "meshes", "visit", name + ".glb"), os.path.join(root, "cottage", "meshes", name + ".glb")
    character = os.path.join(root, "cottage", "meshes", "character", name + ".glb")   # (a figurine, baked at a character's budget too)
    if not os.path.exists(raw):
        print(f"COMPARE {name}: no raw mesh at {raw}", flush=True)
        return
    work = os.path.join(WORK, name)
    os.makedirs(work, exist_ok=True)
    # the raw in its own materials, close up
    subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.join(REPO, "scripts", "cottage", "render_raw.py"), "--", os.path.dirname(os.path.dirname(raw)), work, name],
                   capture_output=True, text=True)
    # raw, Visit and Plan through one camera, at three sizes, with the lab's numbers
    made = [("raw", raw)] + [(label, path) for label, path in (("visit", visit), ("plan", plan), ("character", character)) if os.path.exists(path)]
    done = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.join(REPO, "scripts", "cottage", "lab_render.py"), "--", work, str(size_of(name)), picture, "25", "30"]
                          + [f"{label}={path}" for label, path in made], capture_output=True, text=True, env={**os.environ, "LAB_PLAN_PPM": "8"})
    line = next((l for l in done.stdout.splitlines() if l.startswith("LAB ")), None)
    if not line:
        print(f"COMPARE {name}: the pictures failed {done.stdout[-400:]} {done.stderr[-300:]}", flush=True)
        return
    numbers = json.loads(line[4:])
    for label, path in made[1:]:
        meta = os.path.splitext(path)[0] + ".json"
        if os.path.exists(meta):
            m = json.load(open(meta))
            numbers[label].update({k: m.get(k) for k in ("triangles", "colours", "bytes")})
    tri_file = os.path.join(work, name + ".txt")
    if os.path.exists(tri_file):
        numbers["raw"]["triangles"] = int(open(tri_file).read().strip() or 0)
    os.makedirs(OUT, exist_ok=True)
    json.dump({"piece": name, "size_m": size_of(name), "ways": numbers}, open(os.path.join(OUT, name + ".json"), "w"), indent=1)
    sheet(name, picture, work, [label for label, _ in made], numbers)


def sheet(name, picture, work, made, numbers):
    """The four columns and three rows as an HTML page, pictured by a headless Chrome (pixels kept square)."""
    def img(path, pixel=False):
        return f'<img src="file://{path}"{" class=px" if pixel else ""}>' if path and os.path.exists(path) else '<div class=none>not made</div>'

    def note(label):
        n = numbers.get(label, {})
        bits = [f"{n['triangles']:,} triangles" if n.get("triangles") else None, f"{n['from_picture']} from the picture" if n.get("from_picture") is not None else None,
                f"{n['speckle_pct']}% speckle at 32 px/m" if n.get("speckle_pct") is not None else None]
        return " · ".join(b for b in bits if b)

    blank = "<div class=none></div>"
    cols = [("The Codex picture", img(picture), blank, blank, "the TRELLIS input"),
            ("Raw TRELLIS", img(os.path.join(work, name + ".png")), img(os.path.join(work, "raw-game.png"), True), img(os.path.join(work, "raw-plan.png"), True), note("raw"))]
    for label, title in (("visit", "Visit bake (256 px)"), ("plan", "Plan bake (128 px)")) + ((("character", "Character budget (2,000, 256 px)"),) if "character" in made else ()):
        cols.append((title, img(os.path.join(work, label + "-close.png")) if label in made else img(None), img(os.path.join(work, label + "-game.png"), True) if label in made else img(None),
                     img(os.path.join(work, label + "-plan.png"), True) if label in made else img(None), note(label) if label in made else "not baked yet"))
    title, tests, expect = label_of(name)
    rows = "".join(f"<th>{c[0]}<small>{c[4]}</small></th>" for c in cols)
    body = "".join(f"<tr><td class=row>{r}</td>" + "".join(f"<td>{c[k]}</td>" for c in cols) + "</tr>" for k, r in ((1, "close"), (2, "32 px/m<small>following a toon</small>"), (3, "8 px/m<small>the whole place</small>")))
    page = (f"<!doctype html><meta charset=utf-8><style>body{{margin:14px;font:13px/1.3 -apple-system,Helvetica,sans-serif;background:#f6f2ea;color:#3a332c;width:{100 + 300 * len(cols)}px}}"
            "h1{font-size:20px;margin:0}p{margin:3px 0}table{border-collapse:separate;border-spacing:6px;margin-top:8px}th{font-size:13px;text-align:left;vertical-align:bottom}"
            "small{display:block;font-weight:normal;color:#7a6f63;font-size:11px}td{background:#fff;border-radius:6px;padding:4px;vertical-align:middle}"
            "td.row{background:none;font-weight:600;width:90px}img,.none{width:280px;height:280px;object-fit:contain;display:block}img.px{image-rendering:pixelated}"
            ".none{color:#aaa;text-align:center;line-height:280px}</style>"
            f"<h1>{title}</h1><p>{tests}</p><p>{expect}</p><table><tr><th></th>{rows}</tr>{body}</table>")
    tmp = tempfile.mkdtemp(prefix="pottery-compare-")
    html, png = os.path.join(tmp, "sheet.html"), os.path.join(tmp, "sheet.png")
    open(html, "w").write(page)
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--allow-file-access-from-files", f"--screenshot={png}", "--window-size=%d,1120" % (130 + 300 * len(cols)), "file://" + html],
                   capture_output=True, timeout=120)
    out = os.path.join(OUT, name + ".jpg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", out], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"COMPARE {name}: {os.path.relpath(out, REPO)}", flush=True)


def overview(round2=False):
    """Every exhibit on one page: the picture, the raw, the Visit bake close, and the Plan bake at 8 and 32 pixels a metre."""
    ex = json.load(open(os.path.join(HERE, "exhibits.json")))
    results = json.load(open(os.path.join(HERE, "results.json"))) if os.path.exists(os.path.join(HERE, "results.json")) else {}
    pic = lambda path, px=False: f'<img src="file://{path}"{" class=px" if px else ""}>' if os.path.exists(path) else "<div class=none>none</div>"
    cards = []
    picked = {n: e for n, e in ex["exhibits"].items() if (e["row"] in ex["round2_rows"] or n in ex["retries"]) == round2}   # round one, or round two and the retries
    for name, e in picked.items():
        work = os.path.join(WORK, name)
        tiles = [pic(os.path.join(REPO, "cottage", "pictures", "small", e.get("raw", name) + ".jpg")), pic(os.path.join(work, name + ".png")), pic(os.path.join(work, "visit-close.png")),
                 pic(os.path.join(work, "plan-game.png"), True), pic(os.path.join(work, "plan-plan.png"), True)]
        head = (results.get(name) or "").split(".")[0]
        cards.append(f"<div class=card><b>{e['n']}. {e['title']}</b><div class=tiles>{''.join(tiles)}</div><small>{head}</small></div>")
    page = ("<!doctype html><meta charset=utf-8><style>body{margin:14px;font:12px/1.25 -apple-system,Helvetica,sans-serif;background:#f6f2ea;color:#3a332c;width:1880px}"
            "h1{font-size:20px;margin:0 0 4px}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.card{background:#fff;border-radius:8px;padding:6px}"
            ".tiles{display:flex;gap:3px;margin:4px 0}img,.none{width:116px;height:116px;object-fit:contain;display:block;background:#fafafa}img.px{image-rendering:pixelated}"
            ".none{color:#bbb;text-align:center;line-height:116px}small{color:#6a5f53}</style>" +
            ("<h1>Seconds, the second wing: round two through the pipeline</h1>" if round2 else "<h1>The pottery: every exhibit through the pipeline</h1>") + "<p>Each card: the Codex picture · raw TRELLIS · the Visit bake (256 px) close · the Plan bake (128 px) at 32 px/m · and at 8 px/m (the whole place).</p>"
            f"<div class=grid>{''.join(cards)}</div>")
    tmp = tempfile.mkdtemp(prefix="pottery-overview-")
    html, png = os.path.join(tmp, "o.html"), os.path.join(tmp, "o.png")
    open(html, "w").write(page)
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--allow-file-access-from-files", f"--screenshot={png}", "--window-size=1910,%d" % (1250 if round2 else 1560), "file://" + html], capture_output=True, timeout=120)
    os.makedirs(OUT, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", os.path.join(OUT, "overview-2.jpg" if round2 else "overview.jpg")], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print("COMPARE overview:", "pottery/compare/overview-2.jpg" if round2 else "pottery/compare/overview.jpg")


def main():
    args = sys.argv[1:]
    if "--overview" in args:
        overview(round2="--round2" in args)
        return
    root = os.path.abspath(args[args.index("--from") + 1]) if "--from" in args else REPO
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--from")]
    if not names:
        ex = json.load(open(os.path.join(HERE, "exhibits.json")))
        names = [n for n in list(ex["exhibits"]) + list(ex["studio"]) if os.path.exists(os.path.join(root, "cottage", "raw", n, "mesh.glb"))]
    with ThreadPoolExecutor(2) as pool:   # at most two Blenders at once
        list(pool.map(lambda n: piece(n, root), names))


if __name__ == "__main__":
    main()
