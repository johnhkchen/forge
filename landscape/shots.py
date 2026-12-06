"""Pictures of the Landscape kit's garden in each season, from the gallery's cottage page. Free.

    python3 landscape/shots.py [--port 8070] [--out landscape/shots]

Opens #/cottage/landscape-kit and its other seasons (#/cottage/landscape-kit@autumn ...) in a headless Chrome, keeps the
canvas blown up with square pixels, and the page's budget reading for the summer garden (reading.json).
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

SHOTS = [   # (season, name, what to set)
    ("summer", "summer", "c.set({ focus: 'all', peel: 'roof', view: 0 }); c.state.dusk = 0.3;"),
    ("summer", "summer-night", "c.set({ focus: 'all', peel: 'ground', view: 0 }); c.state.dusk = 0.9;"),
    ("summer", "summer-from-sw", "c.set({ focus: 'all', peel: 'ground', view: 1 }); c.state.dusk = 0.15;"),
    ("spring", "spring", "c.set({ focus: 'all', peel: 'roof', view: 0 }); c.state.dusk = 0.2;"),
    ("autumn", "autumn", "c.set({ focus: 'all', peel: 'roof', view: 0 }); c.state.dusk = 0.45;"),
    ("winter", "winter", "c.set({ focus: 'all', peel: 'roof', view: 0 }); c.state.dusk = 0.55;"),
]


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    out = opt("--out", os.path.join(HERE, "shots"))
    os.makedirs(out, exist_ok=True)
    page = Page("http://localhost:%s/" % opt("--port", "8070"), gpu=True)
    try:
        if "--pieces" in args:   # the kit's meshes set out, in every season, from the south-east
            page.size(1400, 1000, 1, False)
            for season in ["summer", "spring", "autumn", "winter"]:
                page.open("#/cottage/landscape-pieces" + ("" if season == "summer" else "@" + season))
                time.sleep(0.5)
                page.until(SET, 90)
                cottage(page, "c.set({ focus: 'all', peel: 'roof', view: 0 }); c.state.dusk = 0.1; c.state.live = false; c.clock = 100; c.state.pan = [0, 0];")
                time.sleep(0.2)
                data = cottage(page, "c.draw(); return c.canvas.toDataURL('image/png');")
                small = os.path.join(out, "pieces-%s-1x.png" % season)
                with open(small, "wb") as f:
                    f.write(base64.b64decode(data.split(",", 1)[1]))
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", small, "-vf", "scale=iw*2:ih*2:flags=neighbor", os.path.join(out, "pieces-%s.png" % season)], check=True)
                os.remove(small)
                print("SHOT landscape/shots/pieces-%s.png" % season)
            return
        page.size(*PHONE)
        page.open("#/cottage/landscape-kit")
        page.until(SET, 90)
        reading = json.loads(page.value("JSON.stringify({ reading: window.forgeCottage, verdict: window.forgeCottage.verdict })"))
        with open(os.path.join(out, "reading.json"), "w") as f:
            json.dump(reading, f, indent=1, default=str)
        r = reading["reading"]
        print("READING %s; %.1f MB, %d draws, %s triangles; %s" % (r.get("error") or "set out", r["memory"]["total"], r["calls"], r["triangles"], reading["verdict"]["line"]))
        page.size(1100, 1000, 1, False)
        current = None
        for season, name, js in SHOTS:
            if season != current:
                page.open("#/cottage/landscape-kit" + ("" if season == "summer" else "@" + season))
                time.sleep(0.5)
                page.until(SET, 90)
                current = season
            cottage(page, js + " c.state.live = false; c.clock = 100; c.state.pan = [0, 0];")
            time.sleep(0.2)
            data = cottage(page, "c.draw(); return c.canvas.toDataURL('image/png');")
            small = os.path.join(out, name + "-1x.png")
            with open(small, "wb") as f:
                f.write(base64.b64decode(data.split(",", 1)[1]))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", small, "-vf", "scale=iw*2:ih*2:flags=neighbor", os.path.join(out, name + ".png")], check=True)
            os.remove(small)
            print("SHOT landscape/shots/%s.png" % name)
    finally:
        page.close()


if __name__ == "__main__":
    main()
