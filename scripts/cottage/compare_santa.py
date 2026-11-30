"""Santa drawn every way the page can draw him, side by side, at phone size. Free: a headless Chrome on the gallery.

    python3 scripts/cottage/compare_santa.py [--port 8065] [--out evidence/cottage/santa-compare]

Two moments: indoors by lamplight (at the kettle, evening) and outdoors on the snow at dusk (on the path to the barn).
For each, a sheet: across, how he is drawn (as he was; lit by the room with no line; with a line round everything;
with a line round him only); down, the size of a picture pixel (chunky, medium, fine). Each cell is the page's own
picture at a phone's size, cropped round him. Prints the time to draw a picture and the memory for every cell.
"""
import base64
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
sys.path.insert(0, HERE)
from test_walkabout import Page, PHONE  # noqa: E402
from test_cottage import SET, cottage  # noqa: E402

WAYS = [("as-he-was", "flat", "none"), ("lit", "lit", "none"), ("lit-line-all", "lit", "all"), ("lit-line-santa", "lit", "santa")]
SIZES = ["chunky", "medium", "fine"]
MOMENTS = {
    # put him there, stop the clock, and set the evening
    "indoors": "c.set({ sim: true, dusk: 0.06 }); for (let k = 0; k < 30; k++) c.walkers[0].sim.step(1 / 12); c.set({ sim: false, focus: 'santa', keepClock: true }); c.state.dusk = 0.66;",
    "outdoors": "c.set({ sim: true, dusk: 0.1545 }); for (let k = 0; k < 400 && !(c.walkers[0].sim.state().walking && c.walkers[0].sim.state().pos[2] > 13.6 && c.walkers[0].sim.state().pos[0] > 14.5 && c.walkers[0].sim.state().pos[0] < 18.5); k++) c.walkers[0].sim.step(1 / 12); c.set({ sim: false, focus: 'santa', keepClock: true }); c.state.dusk = 0.62;",
}


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    out = os.path.abspath(opt("--out", os.path.join(REPO, "evidence", "cottage", "santa-compare")))
    work = os.path.join(out, "cells")
    os.makedirs(work, exist_ok=True)
    page = Page("http://localhost:%s/" % opt("--port", "8065"), gpu=True)
    numbers = {}
    try:
        page.size(*PHONE)
        page.open("#/cottage/santa")
        page.until(SET, 90)
        for moment, place in MOMENTS.items():
            cottage(page, place)
            rows = []
            for size in SIZES:
                cells = []
                for label, figure, line in WAYS:
                    page.value("document.querySelector('.cottage-page').cottage.useFigure('%s').then(() => 1)" % figure, wait=True)
                    cottage(page, "c.set({ pixels: '%s', line: '%s', keepClock: true }); c.draw();" % (size, line))
                    time.sleep(0.3)
                    page.value("document.querySelector('.cottage-page').cottage.measure(30).then(() => 1)", wait=True)
                    cottage(page, place.split("c.set({ sim: false")[0] + "c.set({ sim: false, focus: 'santa', keepClock: true }); c.state.dusk = %s; c.draw();" % ("0.66" if moment == "indoors" else "0.62"))
                    r = json.loads(page.value("JSON.stringify(document.querySelector('.cottage-page').cottage.reading())"))
                    data = cottage(page, "c.draw(); return c.canvas.toDataURL('image/png');")
                    raw = os.path.join(work, "%s-%s-%s.png" % (moment, size, label))
                    with open(raw, "wb") as f:
                        f.write(base64.b64decode(data.split(",", 1)[1]))
                    numbers["%s/%s/%s" % (moment, size, label)] = {"pixels": r["pixels"], "screen_pixels_to_each": r["zoom"], "pixels_a_metre": r["ppm"], "ms": round(r["measured"]["median"], 2), "slow_ms": round(r["measured"]["slow"], 2),
                                                                   "memory_mb": round(r["memory"]["total"], 1), "sprite_mb": round(r["memory"]["sprites"], 2), "draws": r["calls"]}
                    w, h = r["pixels"]
                    # the middle of the picture, where he stands, shown at the size a phone shows it (860 device pixels across)
                    crop_w, crop_h = int(w * 0.62), int(w * 0.62)
                    cell = os.path.join(work, "%s-%s-%s-cell.png" % (moment, size, label))
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-vf", "crop=%d:%d:%d:%d,scale=520:520:flags=neighbor" % (crop_w, crop_h, (w - crop_w) // 2, max(0, int(h * 0.5 - crop_h * 0.62))), cell], check=True)
                    cells.append(cell)
                row = os.path.join(work, "%s-%s-row.png" % (moment, size))
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + [x for c in cells for x in ("-i", c)] + ["-filter_complex", "hstack=%d" % len(cells), row], check=True)
                rows.append(row)
            sheet = os.path.join(out, moment + ".png")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + [x for r_ in rows for x in ("-i", r_)] + ["-filter_complex", "vstack=%d" % len(rows), sheet], check=True)
            print("COMPARE %s: %s" % (moment, os.path.relpath(sheet, REPO)))
    finally:
        page.close()
    with open(os.path.join(out, "numbers.json"), "w") as f:
        json.dump({"about": "across: as he was; lit by the room; lit, a line round everything; lit, a line round him only. Down: chunky, medium, fine.", "cells": numbers}, f, indent=1)
    print("%-40s %10s %6s %6s %8s %8s %6s" % ("moment/size/way", "drawn at", "x", "px/m", "ms", "MB", "draws"))
    for key, n in numbers.items():
        print("%-40s %4dx%-5d %6s %6d %8.2f %8.1f %6d" % (key, n["pixels"][0], n["pixels"][1], n["screen_pixels_to_each"], n["pixels_a_metre"], n["ms"], n["memory_mb"], n["draws"]))


if __name__ == "__main__":
    main()
