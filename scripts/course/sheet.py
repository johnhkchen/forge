"""One contact sheet per hole: the picture, TRELLIS's mesh from the golf camera and from above, the two maps, the numbers.

    uv run --with pillow python scripts/course/sheet.py rice-toy [more names]
    uv run --with pillow python scripts/course/sheet.py --pictures

Reads evidence/course-trellis/full/<name>/ (image.png, golf.png, top.png,
putt.png, walk.png, scan.json, play.json, mesh.json) and writes
evidence/course-trellis/<name>.jpg, web-sized, and <name>.json (the numbers).
"""

from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "evidence", "course-trellis")
CELL = 720
PAD = 14
# RunPod Serverless, flex worker, what the project's endpoint runs on (a 24 GB card): US dollars a second.
USD_PER_SECOND = {"default": 0.00031, "4090": 0.00031, "A5000": 0.00019, "L4": 0.00019, "A6000": 0.00034, "A40": 0.00034, "L40": 0.00053, "5090": 0.00044}


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def cost(mesh):
    gpu = mesh.get("gpu") or ""
    rate = next((v for k, v in USD_PER_SECOND.items() if k in gpu), USD_PER_SECOND["default"])
    return rate, rate * float(mesh.get("wall_seconds") or 0)


def sheet(name):
    folder = os.path.join(OUT, "full", name)
    load = lambda f: json.load(open(os.path.join(folder, f)))
    scan, play, mesh = load("scan.json"), load("play.json"), load("mesh.json")
    rate, usd = cost(mesh)
    panels = [("the picture Codex drew (TRELLIS input)", "image.png"), ("TRELLIS mesh: golf camera, behind the ball", "golf.png"),
              ("TRELLIS mesh: straight down", "top.png"), ("putt map", "putt.png"), ("walk map and goals", "walk.png")]
    w, h = 3 * CELL + 4 * PAD, 2 * (CELL + 34) + 3 * PAD + 44 + 225
    im = Image.new("RGB", (w, h), (250, 248, 243))
    d = ImageDraw.Draw(im)
    d.text((PAD, 10), f"{name}: one picture in, one TRELLIS.2 mesh out, nothing modelled by hand", fill="black", font=font(28))
    for i, (title, file) in enumerate(panels):
        x, y = PAD + (i % 3) * (CELL + PAD), 50 + (i // 3) * (CELL + 34 + PAD)
        d.text((x, y), title, fill=(40, 40, 40), font=font(22))
        path = os.path.join(folder, file)
        if os.path.exists(path):
            shot = Image.open(path).convert("RGB")
            im.paste(shot.resize((CELL, round(CELL * shot.height / shot.width)), Image.LANCZOS), (x, y + 30))
    g, p, wk, s = play.get("green", {}), play["putt"], play["walk"], mesh.get("settings", {})
    lines = [
        f"TRELLIS.2: {s.get('pipeline_type')}, {s.get('decimation_target')} tris asked, texture {s.get('texture_size')}, seed {s.get('seed')}",
        f"job: {mesh.get('wall_seconds')} s wall on {mesh.get('gpu')}; about ${usd:.3f} at ${rate}/s",
        f"mesh: {scan['triangles']:,} triangles, {scan['bytes'] / 1e6:.1f} MB, {scan['pieces']} piece(s),",
        f"   {scan['triangles_outside_biggest_piece']:,} tris floating, {scan['open_edges']:,} open edges, leaned {scan['leaned_degrees']} deg",
        f"scale: longest side called {play['scale']['hole_m']} m; grid cell {play['scale']['cell_cm']} cm",
        "",
        f"tee to cup {play['tee_to_cup_m']} m, climbing {play['climb_m']} m; levels at {play['levels_m']} m",
        f"cup: {('found as ' + play['cup']['by']) if play['cup']['found'] else 'NOT found'}, radius {play['cup']['radius_m']} m,",
        f"   {play['cup']['depth_in_mesh_m'] * 100:.1f} cm deep in the mesh",
        f"green: {g.get('area_m2')} m2, tilt {g.get('tilt_degrees')} deg, bumps {g.get('bumps_rms_mm')} mm rms,",
        f"   {int(100 * (g.get('share_under_3_degrees') or 0))}% of it under 3 deg",
        "water: " + ("; ".join(f"{q['area_m2']} m2 at {q['height_m']} m, {q['bumps_rms_mm']} mm rms" for q in play["pools"][:4]) or "none found"),
        "",
        f"putt: ground joins tee to cup (no wall, no water): {'yes' if p['ground_joins_tee_to_cup'] else 'NO'}",
        f"   a round: " + (f"holed in {p['strokes_to_hole_out']} stroke(s)" if p['strokes_to_hole_out'] else f"NOT holed; stuck after {p['strokes_played']}"),
        f"   {p['putts_tried']} first putts: {p['holed']} holed, {p['water']} water, {p['out']} off the edge, {p['at rest']} at rest",
        f"   closest {p['closest_m']} m",
        f"walk: a toon walks {wk['walked_from_tee_m2']} m2 ({int(100 * wk['share_of_top_walked'])}% of the top),",
        f"   with jumps {wk['with_jumps_m2']} m2 ({int(100 * wk['share_of_top_with_jumps'])}%), dead spots {wk['dead_spots_m2']} m2",
        f"   walking gets within {wk['walking_gets_within_m_of_cup']} m of the cup; the green is {wk['jumps_to_the_green'] if wk['jumps_to_the_green'] is not None else 'out of reach,'} jump(s) away",
    ] + [f"   ! {n}" for n in play.get("notes", [])]
    x, y = PAD + 2 * (CELL + PAD), 50 + CELL + 34 + PAD + 4
    for i, line in enumerate(lines):
        d.text((x, y + i * 27), line[:74], fill="black", font=font(19))
    im.save(os.path.join(OUT, f"{name}.jpg"), quality=84)
    json.dump({"scan": scan, "play": play, "mesh": mesh, "usd": round(usd, 4)}, open(os.path.join(OUT, f"{name}.json"), "w"), indent=1)
    print("SHEET", os.path.join(OUT, f"{name}.jpg"))


def pictures():
    """Every picture drawn, meshed or not, on one page: evidence/course-trellis/pictures.jpg."""
    names = sorted(n for n in os.listdir(os.path.join(OUT, "full")) if os.path.exists(os.path.join(OUT, "full", n, "image.png")))
    cols, cell = 5, 440
    rows = -(-len(names) // cols)
    im = Image.new("RGB", (cols * (cell + PAD) + PAD, rows * (cell + 36 + PAD) + PAD), (250, 248, 243))
    d = ImageDraw.Draw(im)
    for i, name in enumerate(names):
        x, y = PAD + (i % cols) * (cell + PAD), PAD + (i // cols) * (cell + 36 + PAD)
        meshed = os.path.exists(os.path.join(OUT, "full", name, "mesh.glb"))
        d.text((x, y), name + ("  (meshed)" if meshed else "  (drawn only)"), fill="black", font=font(22))
        im.paste(Image.open(os.path.join(OUT, "full", name, "image.png")).convert("RGB").resize((cell, cell), Image.LANCZOS), (x, y + 32))
    im.save(os.path.join(OUT, "pictures.jpg"), quality=84)
    print("SHEET", os.path.join(OUT, "pictures.jpg"))


if __name__ == "__main__":
    for name in sys.argv[1:]:
        pictures() if name == "--pictures" else sheet(name)
