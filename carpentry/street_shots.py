"""Pictures of the boardwalk street (round four) from the gallery's cottage page, and its budget reading. Free.

    python3 carpentry/street_shots.py [--port 8075] [--out carpentry/shots] [--only NAME,NAME]

Opens #/cottage/street in a headless Chrome with square pixels: the street at Board, Plan and Room; the tea shop
inside, close; the porch; the street at dusk; the four views turned; the page on a phone; and the page's own budget
reading (street-reading.json). Every picture is carpentry/shots/street-<name>.png.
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


def at(x, y, z, ppm, view=0, dusk=0.2, peel="ground"):
    return "c.set({ focus: 'free', free: [%s, %s, %s], peel: '%s', view: %d, zoom: %d, sim: false, keepClock: true }); c.state.dusk = %s;" % (x, y, z, peel, view, ppm, dusk) + STILL


SHOTS = [   # name, js, blow-up
    ("board", "c.set({ focus: 'all', peel: 'roof', view: 0, zoom: 8, sim: false, keepClock: true }); c.state.dusk = 0.2;" + STILL, 4),
    ("board-cutaway", "c.set({ focus: 'all', peel: 'ground', view: 0, zoom: 8, sim: false, keepClock: true }); c.state.dusk = 0.2;" + STILL, 4),
    ("plan", at(20, 1.5, 14, 16, peel="roof"), 3),
    ("plan-cutaway", at(20, 1.5, 14, 16), 3),
    ("room", at(14, 1.5, 12, 24, peel="roof"), 2),
    ("room-cutaway", at(14, 1.5, 12, 24), 2),
    ("tea-inside", at(13.3, 1.2, 6.8, 48), 1),
    ("tea-counter", at(12.0, 1.4, 5.0, 64), 1),
    ("tea-tables", at(15.5, 1.0, 7.5, 64), 1),
    ("bread", at(10.9, 1.5, 5.0, 96), 1),
    ("kettle", at(15.0, 1.4, 4.2, 96), 1),
    ("porch", at(15.0, 1.4, 11.2, 48, peel="roof"), 1),
    ("fronts", at(16, 3.0, 10.5, 24, peel="roof"), 2),
    ("south-lot", at(20, 1.2, 22, 24, peel="roof"), 2),
    ("dusk", at(16, 1.5, 12, 24, dusk=0.9), 2),
    ("dusk-roof", at(16, 2.0, 12, 16, dusk=0.9, peel="roof"), 3),
]


def grab(page, out, name, scale=2):
    data = cottage(page, "c.draw(); return c.canvas.toDataURL('image/png');")
    small = os.path.join(out, name + "-1x.png")
    with open(small, "wb") as f:
        f.write(base64.b64decode(data.split(",", 1)[1]))
    target = os.path.join(out, "street-%s.png" % name)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", small, "-vf", "scale=iw*%d:ih*%d:flags=neighbor" % (scale, scale), target], check=True)
    os.remove(small)
    print("SHOT %s" % os.path.relpath(target, REPO))


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    out = opt("--out", os.path.join(HERE, "shots"))
    only = set(opt("--only", "").split(",")) - {""}
    level = opt("--level", "street")
    os.makedirs(out, exist_ok=True)
    page = Page("http://localhost:%s/" % opt("--port", "8075"), gpu=True)
    try:
        if not only or "phone" in only:
            page.size(*PHONE)
            page.open("#/cottage/%s" % level)
            said = json.loads(page.until(SET, 90))
            reading = json.loads(page.value("JSON.stringify({ reading: window.forgeCottage, verdict: window.forgeCottage.verdict })"))
            with open(os.path.join(out, "street-reading.json"), "w") as f:
                json.dump(reading, f, indent=1, default=str)
            r = reading["reading"]
            print("READING %s; %.1f MB, %d draws, %s triangles, %s ms; %s" % (said.get("error") or "set out", r["memory"]["total"], r["calls"], r["triangles"], r.get("measured"), reading["verdict"]["line"]))
            for name, focus in (("phone", "tea-inside"), ("phone-street", "street")):
                cottage(page, "c.set({ focus: '%s', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;" % focus + STILL)
                time.sleep(0.3)
                page.picture(os.path.join(out, "street-%s.png" % name))
                print("SHOT carpentry/shots/street-%s.png" % name)
        page.size(1100, 1000, 1, False)
        page.open("#/cottage/%s" % level)
        page.until(SET, 90)
        for name, js, scale in SHOTS:
            if only and name not in only:
                continue
            cottage(page, js)
            time.sleep(0.2)
            grab(page, out, name, scale)
        if not only or "turn" in only:
            for view in range(4):
                cottage(page, at(16, 2.0, 12.5, 12, view=view, peel="ground"))
                grab(page, out, "turn-%d" % view, 2)
            turn = [os.path.join(out, "street-turn-%d.png" % v) for v in range(4)]
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + [a for t in turn for a in ("-i", t)] + ["-filter_complex", "[0][1]hstack[top];[2][3]hstack[bottom];[top][bottom]vstack", os.path.join(out, "street-turn.png")], check=True)
            for t in turn:
                os.remove(t)
            print("SHOT carpentry/shots/street-turn.png")
    finally:
        page.close()


if __name__ == "__main__":
    main()
