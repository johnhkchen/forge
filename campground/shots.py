"""Pictures of the campground level and its reading, from the gallery's cottage page. Free.

    python3 campground/shots.py [--port 8070] [--out campground/shots]

Opens #/cottage/campground in a headless Chrome (the same Page the cottage checks use), and keeps the canvas itself, blown up
with square pixels: the whole grass at dusk, the tent and the bunkhouse cut away, Roosevelt followed at three moments of his
day, and the reading the page gives against a mid- to low-range phone (reading.json).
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

SHOTS = [   # name, what to set, how many times bigger
    ("whole-dusk", "c.set({ focus: 'all', peel: 'roof', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.66;", 2),
    ("whole-night", "c.set({ focus: 'all', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.95;", 2),
    ("whole-afternoon", "c.set({ focus: 'all', peel: 'ground', view: 1, sim: false, keepClock: true }); c.state.dusk = 0.1;", 2),
    ("tent-cutaway", "c.set({ focus: 'camp', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.75;", 3),
    ("bunkhouse-cutaway", "c.set({ focus: 'bunkhouse', peel: 'ground', view: 1, sim: false, keepClock: true }); c.state.dusk = 0.8;", 3),
    ("bunkhouse-roof", "c.set({ focus: 'bunkhouse', peel: 'roof', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.8;", 3),
]
MOMENTS = [("roosevelt-boxing", 15.8), ("roosevelt-desk", 16.95), ("roosevelt-fire", 19.6)]


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    out = opt("--out", os.path.join(HERE, "shots"))
    os.makedirs(out, exist_ok=True)
    page = Page("http://localhost:%s/" % opt("--port", "8070"), gpu=True)

    def keep(name, times):
        data = cottage(page, "c.draw(); return c.canvas.toDataURL('image/png');")
        small = os.path.join(out, name + "-1x.png")
        with open(small, "wb") as f:
            f.write(base64.b64decode(data.split(",", 1)[1]))
        big = os.path.join(out, name + ".png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", small, "-vf", "scale=iw*%d:ih*%d:flags=neighbor" % (times, times), big], check=True)
        os.remove(small)
        print("SHOT %s" % os.path.relpath(big, REPO))

    try:
        if "--pieces" in args:   # the new pieces set out (#/cottage/campground-pieces), from the two south corners
            page.size(1400, 1100, 1, False)
            page.open("#/cottage/campground-pieces")
            page.until(SET, 90)
            for view in (0, 1):
                cottage(page, "c.set({ focus: 'all', peel: 'roof', view: %d }); c.state.dusk = 0.1; c.state.live = false; c.clock = 100;" % view)
                time.sleep(0.3)
                keep("pieces-view-%d" % view, 2)
            return
        page.size(*PHONE)
        page.open("#/cottage/campground")
        said = json.loads(page.until(SET, 90))
        reading = json.loads(page.value("JSON.stringify({ reading: window.forgeCottage, verdict: window.forgeCottage.verdict })"))
        with open(os.path.join(out, "reading.json"), "w") as f:
            json.dump(reading, f, indent=1, default=str)
        r = reading["reading"]
        print("READING %s; %.1f MB, %d draws, %s triangles; %s" % (r.get("error") or "set out", r["memory"]["total"], r["calls"], r["triangles"], reading["verdict"]["line"]))
        page.size(1100, 1400, 1, False)
        time.sleep(0.6)
        for name, js, times in SHOTS:
            cottage(page, js + " c.state.live = false; c.clock = 100; c.state.pan = [0, 0];")
            time.sleep(0.2)
            keep(name, times)
        for name, hour in MOMENTS:
            cottage(page, "c.set({ focus: 'roosevelt', peel: 'ground', view: 0, sim: true, dusk: %s }); c.set({ sim: false, keepClock: true });" % ((hour - 15) / 5.5))
            time.sleep(0.2)
            keep(name, 3)
    finally:
        page.close()


if __name__ == "__main__":
    main()
