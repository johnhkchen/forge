#!/usr/bin/env python3
"""The ggk worker test (evidence/ggk/): runs the cases on the ggk endpoint, cleans every mesh with Forge's clean.py,
renders four views of each, and lays out the strips and the comparison sheet.

    uv run --with pillow scripts/ggk_evidence.py jobs [CASE ...]     PAID: one RunPod job per case, one at a time
    uv run --with pillow scripts/ggk_evidence.py clean                clean.py at its defaults on every raw mesh
    uv run --with pillow scripts/ggk_evidence.py render               four views of every raw and clean mesh
    uv run --with pillow scripts/ggk_evidence.py strips               strips/*.jpg and sheet.jpg

Pictures and the official TRELLIS worker's meshes are read where they are, in text-to-glb (never copied). Everything
written goes under evidence/ggk/: runs/CASE/ (ggk's mesh.glb and job.json), clean/ (clean.py's outputs), views/
(the renders), strips/ and sheet.jpg. Raw meshes and renders stay out of git.

Local work is headless Blender only, one process at a time, under nice, each stopped after 15 minutes. The live
Blender is never touched. Blender runs with Python's bytecode cache off, so nothing lands in __pycache__.
"""

import json
import os
import signal
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "evidence", "ggk")
T2G = "/Users/johnchen/swe/ai/experiments/3d/text-to-glb"
PARTS = "/Users/johnchen/swe/ai/experiments/3d/text-to-glb-parts/outputs/parts"
SWEEP = T2G + "/outputs/2026-12-07T16-43-37-first-sweep/cells"
ENV = "/Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude/.env"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
CLEAN = os.path.join(HERE, "cottage", "clean.py")
RENDER = os.path.join(HERE, "ggk_render.py")
NO_CACHE = "import sys; sys.dont_write_bytecode = True"

CONDUCTOR = SWEEP + "/tram-conductor.papercraft.shapes.codex/image.png"
CONDUCTOR_BACK = T2G + "/trial/out/multiview/back-512.png"  # Klein's image edit, from the Mac trial
KIOSK = PARTS + "/kiosk-closed-l5/framed.png"
KIOSK_BACK = T2G + "/outputs/ggk-worker-test/kiosk-back/image.png"  # Codex's edit, drawn for this test
TRAM = SWEEP + "/open-tram.angular-painted-wood.shapes.codex/image.png"
KIOSK_L4 = PARTS + "/kiosk-framed-l4/framed.png"
LOWPOLY_KIOSK = SWEEP + "/ticket-kiosk.lowpoly-flat.shapes.codex/image.png"

# case -> pictures, the official worker's mesh of the same front picture (and what it is), the front view's azimuth:
# 0 for the conductor (a straight front picture), the picture's own camera for the three-quarter ones (-45 for the
# kiosks, -135 for the tram: read off the official meshes),
# so "back" shows the two walls the picture hides
CASES = {
    "conductor-one": {"pictures": [CONDUCTOR], "official": SWEEP + "/tram-conductor.papercraft.shapes.codex/mesh.glb",
                      "official_is": "full (1024_cascade)", "az0": 0},
    "conductor-two": {"pictures": [CONDUCTOR, CONDUCTOR_BACK], "official": None, "az0": 0},
    "kiosk-one": {"pictures": [KIOSK], "official": PARTS + "/kiosk-closed-l5/trellis-draft/mesh.glb",
                  "official_is": "draft (512): its full-quality job ran out of memory", "az0": -45},
    "kiosk-two": {"pictures": [KIOSK, KIOSK_BACK], "official": None, "az0": -45},
    "tram-one": {"pictures": [TRAM], "official": SWEEP + "/open-tram.angular-painted-wood.shapes.codex/mesh.glb",
                 "official_is": "full (1024_cascade)", "az0": -135},
    "kiosk-l4-one": {"pictures": [KIOSK_L4], "official": PARTS + "/kiosk-framed-l4/trellis-draft/mesh.glb",
                     "official_is": "draft (512): its full-quality job ran out of memory", "az0": -45},
    "lowpoly-kiosk-one": {"pictures": [LOWPOLY_KIOSK], "official": None,
                          "official_is": "none: both full-quality jobs ran out of memory", "az0": -45},
}


def blender(script, *args, timeout=900):
    """One headless Blender, niced, in its own process group, killed whole after `timeout` seconds."""
    command = ["nice", "-n", "10", BLENDER, "-b", "--factory-startup", "--python-expr", NO_CACHE, "-P", script, "--"] + list(args)
    proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        return 124, "timed out"
    return proc.returncode, out


def raws():
    """(name, path) of every raw mesh: ggk's per case, and the official worker's per case that has one."""
    found = []
    for case, spec in CASES.items():
        ggk = os.path.join(OUT, "runs", case, "mesh.glb")
        if os.path.exists(ggk):
            found.append((case + "--ggk", ggk, spec["az0"]))
        if spec.get("official") and os.path.exists(spec["official"]) and case.endswith("-one"):
            found.append((case.rsplit("-", 1)[0] + "--official", spec["official"], spec["az0"]))
    return found


def jobs(names):
    sys.path.insert(0, HERE)
    import ggk_client

    for case in names or list(CASES):
        out = os.path.join(OUT, "runs", case)
        record = os.path.join(out, "job.json")
        if os.path.exists(record):
            print("have", case, "ok" if json.load(open(record)).get("ok") else "FAILED")
            continue
        try:
            ggk_client.run(CASES[case]["pictures"], out, "1024_cascade", 42, env_file=ENV)
        except ggk_client.WorkerFailed as error:
            print(f"{case}: {error}")


def clean():
    os.makedirs(os.path.join(OUT, "clean"), exist_ok=True)
    for name, path, _ in raws():
        target = os.path.join(OUT, "clean", name + ".glb")
        if os.path.exists(target):
            continue
        code, out = blender(CLEAN, path, target)
        last = [l for l in out.splitlines() if l.startswith("CLEAN ")]
        print(name, "cleaned" if code == 0 and last else f"FAILED ({code}): {out[-600:]}")
        with open(os.path.join(OUT, "clean", name + ".log"), "w") as f:
            f.write(out[-20000:])


def render():
    os.makedirs(os.path.join(OUT, "views"), exist_ok=True)
    todo = [(n, p, a) for n, p, a in raws()]
    todo += [(n + "--clean", os.path.join(OUT, "clean", n + ".glb"), a) for n, _, a in raws()]
    counts = {}
    for name, path, az0 in todo:
        if not os.path.exists(path):
            continue
        prefix = os.path.join(OUT, "views", name)
        if not os.path.exists(prefix + "-left.png"):
            code, out = blender(RENDER, path, prefix, str(az0), "15" if az0 == 0 else "25")
            line = next((l for l in out.splitlines() if l.startswith("RENDERED")), "")
            print(name, line or f"FAILED ({code}): {out[-400:]}")
            if line:
                counts[name] = {kv.split("=")[0]: kv.split("=")[1] for kv in line.split()[2:]}
    if counts:
        path = os.path.join(OUT, "views", "counts.json")
        old = json.load(open(path)) if os.path.exists(path) else {}
        old.update(counts)
        json.dump(old, open(path, "w"), indent=1)


def strips():
    from PIL import Image, ImageDraw, ImageFont

    views = os.path.join(OUT, "views")
    os.makedirs(os.path.join(OUT, "strips"), exist_ok=True)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
    except OSError:
        font = ImageFont.load_default()
    names = sorted({f.rsplit("-", 1)[0] for f in os.listdir(views) if f.endswith(".png")})
    for name in names:
        ims = [Image.open(os.path.join(views, f"{name}-{v}.png")).convert("RGB") for v in ("front", "right", "back", "left")]
        strip = Image.new("RGB", (len(ims) * 360, 360), (219, 219, 214))
        for i, im in enumerate(ims):
            strip.paste(im.resize((360, 360), Image.LANCZOS), (i * 360, 0))
        strip.save(os.path.join(OUT, "strips", name + ".jpg"), quality=86)
    for case, spec in CASES.items():
        for i, p in enumerate(spec["pictures"]):
            Image.open(p).convert("RGB").resize((360, 360), Image.LANCZOS).save(
                os.path.join(OUT, "strips", f"{case}-picture-{i + 1}.jpg"), quality=86)

    # the sheet: per piece, the picture(s), then official / ggk one picture / ggk front+back, raw and cleaned
    rows = []
    for piece, label in [("conductor", "papercraft conductor"), ("kiosk", "closed kiosk (l5)"), ("tram", "open tram"),
                         ("kiosk-l4", "framed kiosk (l4)"), ("lowpoly-kiosk", "low-poly ticket kiosk")]:
        for variant, what in [("official", "official TRELLIS"), ("one--ggk", "ggk, front only"), ("two--ggk", "ggk, front + back")]:
            name = f"{piece}--official" if variant == "official" else f"{piece}-{variant}"
            for suffix, kind in [("", "raw"), ("--clean", "clean.py")]:
                path = os.path.join(OUT, "strips", name + suffix + ".jpg")
                if os.path.exists(path):
                    rows.append((f"{label}: {what}, {kind}", path))
    if rows:
        label_w, h = 420, 270
        sheet = Image.new("RGB", (label_w + 4 * 270, h * len(rows)), (250, 250, 248))
        draw = ImageDraw.Draw(sheet)
        for r, (label, path) in enumerate(rows):
            im = Image.open(path).resize((4 * 270, 270), Image.LANCZOS)
            sheet.paste(im, (label_w, r * h))
            draw.text((14, r * h + h // 2 - 12), label, fill=(30, 30, 30), font=font)
            draw.line([(0, r * h), (sheet.width, r * h)], fill=(200, 200, 200))
        sheet.save(os.path.join(OUT, "sheet.jpg"), quality=84)
        print("sheet:", len(rows), "rows")


if __name__ == "__main__":
    step = sys.argv[1]
    {"jobs": lambda: jobs(sys.argv[2:]), "clean": clean, "render": render, "strips": strips}[step]()
