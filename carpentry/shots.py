"""Pictures of the carpentry studio from the gallery's cottage page, and its budget reading. Free.

    python3 carpentry/shots.py [--port 8074] [--out carpentry/shots]

Opens #/cottage/carpentry in a headless Chrome and keeps the canvas blown up with square pixels: the whole place, the
cutaway, each spot, the workshop at dusk, and the look comparison (the workshop and the workbench row in each wood look,
textured, flat and pixel grain, at Plan, Room, Close and Macro). Also a phone-width picture of the page with its cards,
and the page's own budget reading (reading.json).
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
SHOTS = [
    ("whole-day", "c.set({ focus: 'all', peel: 'roof', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("whole-cutaway", "c.set({ focus: 'all', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("whole-cutaway-sw", "c.set({ focus: 'all', peel: 'ground', view: 1, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("whole-dusk", "c.set({ focus: 'all', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.85;"),
    ("bench-and-rack", "c.set({ focus: 'bench-and-rack', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("workshop-floor", "c.set({ focus: 'workshop-floor', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("workshop-floor-nw", "c.set({ focus: 'workshop-floor', peel: 'ground', view: 2, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("arbors", "c.set({ focus: 'arbors', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("arbors-sw", "c.set({ focus: 'arbors', peel: 'ground', view: 1, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("workbenches", "c.set({ focus: 'workbenches', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("turned", "c.set({ focus: 'turned', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("nets", "c.set({ focus: 'nets', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;"),
    ("arbors-dusk", "c.set({ focus: 'arbors', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.85;"),
]
# the looks: the workshop at Close, and the workbench row (TRELLIS, re-mapped, then flat, grain and textured pinned) at each zoom
LOOKS = ["textured", "flat", "grain"]
# round two: the four halls, each at a phone's size (the page, as it is held) and close (the canvas at Close, 48 px a metre)
HALLS = ["joinery-hall", "paint-shop", "mould-loft", "carving-shed"]
# round three: the boat at every zoom, close up (the open stern, the bow, the masthead), at dusk, and turned four ways
BOAT_AT = (29.0, 17.0)
BOAT_ZOOMS = [("plan", 16), ("room", 24), ("close", 48), ("detail", 64), ("macro", 96)]
BOAT_CLOSE = [("stern", (26.6, 1.4, 17.0), 64), ("bow", (32.6, 1.6, 17.0), 64), ("masthead", (30.4, 8.6, 17.0), 64), ("ribs", (27.2, 1.3, 17.0), 96)]
ZOOMS = [("plan", 16), ("room", 24), ("close", 48), ("macro", 96)]


def grab(page, out, name, scale=2):
    data = cottage(page, "c.draw(); return c.canvas.toDataURL('image/png');")
    small = os.path.join(out, name + "-1x.png")
    with open(small, "wb") as f:
        f.write(base64.b64decode(data.split(",", 1)[1]))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", small, "-vf", "scale=iw*%d:ih*%d:flags=neighbor" % (scale, scale), os.path.join(out, name + ".png")], check=True)
    os.remove(small)
    print("SHOT %s" % os.path.relpath(os.path.join(out, name + ".png"), REPO))


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    out = opt("--out", os.path.join(HERE, "shots"))
    os.makedirs(os.path.join(out, "looks"), exist_ok=True)
    page = Page("http://localhost:%s/" % opt("--port", "8074"), gpu=True)
    try:
        page.size(*PHONE)
        page.open("#/cottage/carpentry")
        said = json.loads(page.until(SET, 90))
        reading = json.loads(page.value("JSON.stringify({ reading: window.forgeCottage, verdict: window.forgeCottage.verdict })"))
        with open(os.path.join(out, "reading.json"), "w") as f:
            json.dump(reading, f, indent=1, default=str)
        r = reading["reading"]
        print("READING %s; %.1f MB, %d draws, %s triangles; %s" % (said.get("error") or "set out", r["memory"]["total"], r["calls"], r["triangles"], reading["verdict"]["line"]))
        for hall in HALLS:
            cottage(page, "c.set({ focus: '%s', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;" % hall + STILL)
            time.sleep(0.3)
            page.picture(os.path.join(out, "halls-%s-phone.png" % hall))
            print("SHOT carpentry/shots/halls-%s-phone.png" % hall)
        cottage(page, "c.set({ focus: 'slipway', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;" + STILL)
        time.sleep(0.3)
        page.picture(os.path.join(out, "boat-phone.png"))
        print("SHOT carpentry/shots/boat-phone.png")
        cottage(page, "c.set({ focus: 'all', zoom: null });")
        page.value("document.querySelector('.cottage-labels').scrollIntoView(), 1")
        time.sleep(0.3)
        page.picture(os.path.join(out, "labels-phone.png"))
        print("SHOT carpentry/shots/labels-phone.png")
        page.size(1100, 1000, 1, False)
        page.open("#/cottage/carpentry")
        page.until(SET, 90)
        for name, js in SHOTS:
            cottage(page, js + STILL)
            time.sleep(0.2)
            grab(page, out, name)
        cottage(page, "c.set({ focus: 'all', peel: 'ground', view: 0, sim: false, keepClock: true }); c.state.dusk = 0.2;" + STILL)
        grab(page, out, "halls-whole")
        grab(page, out, "boat-board")   # Board: the whole place, the boat on its slipway to the east
        for zid, ppm in BOAT_ZOOMS:
            cottage(page, "c.set({ focus: 'free', free: [%s, 1.6, %s], peel: 'ground', view: 0, zoom: %d, sim: false, keepClock: true }); c.state.dusk = 0.2;" % (BOAT_AT[0], BOAT_AT[1], ppm) + STILL)
            grab(page, out, "boat-%s" % zid, 4 if ppm <= 16 else 2 if ppm <= 48 else 1)
        for name, (x, y, z), ppm in BOAT_CLOSE:
            cottage(page, "c.set({ focus: 'free', free: [%s, %s, %s], peel: 'ground', view: 0, zoom: %d, sim: false, keepClock: true }); c.state.dusk = 0.2;" % (x, y, z, ppm) + STILL)
            grab(page, out, "boat-close-%s" % name, 1)
        cottage(page, "c.set({ focus: 'free', free: [%s, 1.6, %s], peel: 'ground', view: 0, zoom: 24, sim: false, keepClock: true }); c.state.dusk = 0.86;" % BOAT_AT + STILL)
        grab(page, out, "boat-dusk")
        for view in range(4):
            cottage(page, "c.set({ focus: 'free', free: [%s, 2.6, %s], peel: 'ground', view: %d, zoom: 16, sim: false, keepClock: true }); c.state.dusk = 0.2;" % (BOAT_AT[0], BOAT_AT[1], view) + STILL)
            grab(page, out, "boat-turn-%d" % view, 2)
        turn = [os.path.join(out, "boat-turn-%d.png" % v) for v in range(4)]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + [a for t in turn for a in ("-i", t)] + ["-filter_complex", "[0][1]hstack[top];[2][3]hstack[bottom];[top][bottom]vstack", os.path.join(out, "boat-turn.png")], check=True)
        for t in turn:
            os.remove(t)
        print("SHOT carpentry/shots/boat-turn.png")
        for hall in HALLS:
            cottage(page, "c.set({ focus: '%s', peel: 'ground', view: 0, zoom: 48, sim: false, keepClock: true }); c.state.dusk = 0.2;" % hall + STILL)
            grab(page, out, "halls-%s" % hall)
            # and at Plan (16 px a metre), where the swap and the cards matter, blown up four times
            cottage(page, "c.set({ focus: '%s', peel: 'ground', view: 0, zoom: 16, sim: false, keepClock: true }); c.state.dusk = 0.2;" % hall + STILL)
            grab(page, out, "halls-%s-plan" % hall, 4)
        for look in LOOKS:
            cottage(page, "c.wood.userData.setLook('%s');" % look)
            cottage(page, "c.set({ focus: 'boat', peel: 'ground', view: 0, zoom: 48, sim: false, keepClock: true }); c.state.dusk = 0.2;" + STILL)
            grab(page, os.path.join(out, "looks"), "workshop-%s" % look)
        cottage(page, "c.wood.userData.setLook('grain');")
        for zid, ppm in ZOOMS:
            # the workbench row, each look pinned: TRELLIS, re-mapped to oak, flat, grain, textured
            cottage(page, "c.set({ focus: 'free', free: [7.2, 0.5, 13.3], peel: 'ground', view: 0, zoom: %d, sim: false, keepClock: true }); c.state.dusk = 0.2;" % ppm + STILL)
            grab(page, os.path.join(out, "looks"), "workbenches-%s" % zid, 2 if ppm >= 48 else 4)
    finally:
        page.close()


if __name__ == "__main__":
    main()
