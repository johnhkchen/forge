"""Pictures of the pottery level from the gallery's cottage page, and its budget reading. Free.

    python3 pottery/shots.py [--port 8071] [--out pottery/shots] [--pieces]

Opens #/cottage/pottery in a headless Chrome, keeps the canvas blown up with square pixels (the whole place, the
cutaway, each spot the level names), a phone-width picture of the page with its labels, and the page's own budget
reading (reading.json). --pieces pictures #/cottage/pottery-pieces instead: every piece once, front to the south.
"""
import base64
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
sys.path.insert(0, os.path.join(REPO, "scripts", "cottage"))
from test_walkabout import Page, PHONE  # noqa: E402
from test_cottage import SET, cottage  # noqa: E402

STILL = " c.state.live = false; c.state.sim = false; c.clock = 100; c.state.pan = [0, 0];"
SHOTS = [   # (name, what to set)
    ("whole-day", "c.set({ focus: 'all', peel: 'roof', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.25;"),
    ("whole-cutaway", "c.set({ focus: 'all', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.3;"),
    ("whole-cutaway-sw", "c.set({ focus: 'all', peel: 'ground', view: 1, sim: false, keepClock: true }); c.state.dusk = 0.3;"),
    ("whole-dusk", "c.set({ focus: 'all', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.85;"),
    ("wing", "c.set({ focus: 'wing-rows', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("wing-sw", "c.set({ focus: 'wing-rows', peel: 'ground', view: 1, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("wing-from-north", "c.set({ focus: 'wing-rows', peel: 'ground', view: 2, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("back-rows","c.set({ focus: 'back-rows', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("front-row", "c.set({ focus: 'front-row', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("figure-garden", "c.set({ focus: 'figure-garden', peel: 'roof', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.3;"),
    ("kiln-dusk", "c.set({ focus: 'kiln-yard', peel: 'roof', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.9;"),
]


def grab(page, out, name):
    data = cottage(page, "c.draw(); return c.canvas.toDataURL('image/png');")
    small = os.path.join(out, name + "-1x.png")
    with open(small, "wb") as f:
        f.write(base64.b64decode(data.split(",", 1)[1]))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", small, "-vf", "scale=iw*2:ih*2:flags=neighbor", os.path.join(out, name + ".png")], check=True)
    os.remove(small)
    print("SHOT %s" % os.path.relpath(os.path.join(out, name + ".png"), REPO))


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    out = opt("--out", os.path.join(HERE, "shots"))
    os.makedirs(out, exist_ok=True)
    page = Page("http://localhost:%s/" % opt("--port", "8071"), gpu=True)
    try:
        if "--pieces" in args:
            page.size(1400, 1000, 1, False)
            page.open("#/cottage/pottery-pieces")
            page.until(SET, 90)
            cottage(page, "c.set({ focus: 'all', peel: 'roof', view: 0 }); c.state.dusk = 0.1;" + STILL)
            time.sleep(0.2)
            grab(page, out, "pieces")
            return
        page.size(*PHONE)
        page.open("#/cottage/pottery")
        said = json.loads(page.until(SET, 90))
        reading = json.loads(page.value("JSON.stringify({ reading: window.forgeCottage, verdict: window.forgeCottage.verdict })"))
        with open(os.path.join(out, "reading.json"), "w") as f:
            json.dump(reading, f, indent=1, default=str)
        r = reading["reading"]
        print("READING %s; %.1f MB, %d draws, %s triangles; %s" % (said.get("error") or "set out", r["memory"]["total"], r["calls"], r["triangles"], reading["verdict"]["line"]))
        page.value("document.querySelector('.cottage-labels').scrollIntoView(), 1")
        time.sleep(0.3)
        page.picture(os.path.join(out, "labels-phone.png"))
        print("SHOT pottery/shots/labels-phone.png")
        page.size(1100, 1000, 1, False)
        page.open("#/cottage/pottery")
        page.until(SET, 90)
        for name, js in SHOTS:
            cottage(page, js + STILL)
            time.sleep(0.2)
            grab(page, out, name)
    finally:
        page.close()


if __name__ == "__main__":
    main()
