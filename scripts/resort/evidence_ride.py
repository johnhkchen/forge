"""Pictures of the tram ride from fixed places on the track, and a real-time recording of the whole ride. Free.

    python3 scripts/resort/evidence_ride.py LABEL [--port 8096] [--out evidence/resort/ride] [--no-clip] [--only 3,5]

The gallery must be running on that port. LABEL is a word for the file names (before, after). Writes:

    OUT/LABEL-<n>-x<tram x>.png        the ride stood still with the tram at each place below, the eye as the ride
                                       sets it (and two looks to the other side, -south-), at 390 by 844
    OUT/LABEL-ride.mp4                  the ride as it runs, recorded in real time from the station's end to the tunnel
    OUT/LABEL-budget.json               what a picture of the ride costs (draws, triangles, memory, time)

The tram is held still by putting a stand-in for the ride's own update on the page (nothing in the code is changed).
"""
import base64
import json
import os
import shutil
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import Page  # noqa: E402

PHONE = (390, 844, 3, True)
# where the tram stands for each picture, and which way the eye looks (None: as the ride sets it)
STOPS = [(-20, None), (8, None), (28, None), (52, None), (70, -2.2), (100, None), (128, None), (160, -2.2), (178, None), (205, None), (228, None)]


def opt(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def hold(page, x, yaw):
    page.value("""(() => {
      const g = window.forgeResort.game, p = g.place;
      if (!p.held) { p.held = true; p.update = function () { this.moveTram(this.tram, 0); this.seat(); }; }
      p.tram.x = %s; p.tram.speed = 0; p.update();
      g.rig.set(p.eye); %s g.rig.fresh = true;
    })()""" % (x, "" if yaw is None else "g.rig.yaw = %s;" % yaw))


def main():
    label = sys.argv[1]
    port, out = opt("--port", 8096), os.path.join(REPO, opt("--out", "evidence/resort/ride"))
    only = [int(k) for k in opt("--only", "").split(",") if k]
    os.makedirs(out, exist_ok=True)
    page = Page("http://127.0.0.1:%d/" % port, gpu=True)
    try:
        page.size(*PHONE)
        page.open("#/resort/ride")
        page.until("window.forgeResort && window.forgeResort.ready && window.forgeResort.beat === 'ride'", 60)
        time.sleep(1.0)
        reading = min((json.loads(page.value("window.forgeResort.measure(60).then(JSON.stringify)", wait=True)) for _ in range(3)), key=lambda r: r["measured"]["slow"])
        cost = {"draws": reading["calls"], "triangles": reading["triangles"], "memory_mb": round(reading["memory"]["total"], 1),
                "ms_here": round(reading["measured"]["slow"], 2), "ms_on_a_phone_12x_slower": round(reading["measured"]["slow"] * 12, 1)}
        json.dump(cost, open(os.path.join(out, label + "-budget.json"), "w"), indent=1)
        print("COST", cost)
        for k, (x, yaw) in enumerate(STOPS):
            if only and k + 1 not in only:
                continue
            hold(page, x, yaw)
            time.sleep(0.9)
            path = os.path.join(out, "%s-%02d-x%d%s.png" % (label, k + 1, x, "-south" if yaw is not None else ""))
            page.picture(path)
            print("PICTURE", os.path.relpath(path, REPO))
        if "--no-clip" in sys.argv:
            return
        # the ride as it runs: a fresh start, pictures taken as fast as they come, put together at the times they were taken
        frames = os.path.join(out, "_frames")
        shutil.rmtree(frames, ignore_errors=True)
        os.makedirs(frames)
        page.size(390, 844, 1, True)
        page.open("#/resort/ride")
        page.until("window.forgeResort && window.forgeResort.ready && window.forgeResort.beat === 'ride'", 60)
        began, stamps = time.time(), []
        while time.time() - began < 40:
            data = page.tab.ask("Page.captureScreenshot", format="jpeg", quality=80)["data"]
            stamps.append(time.time() - began)
            with open(os.path.join(frames, "f-%04d.jpg" % len(stamps)), "wb") as f:
                f.write(base64.b64decode(data))
            if page.value("window.forgeResort.beat") != "ride":
                break
        with open(os.path.join(frames, "list.txt"), "w") as f:
            for i, t in enumerate(stamps):
                f.write("file 'f-%04d.jpg'\nduration %.4f\n" % (i + 1, (stamps[i + 1] - t) if i + 1 < len(stamps) else 0.1))
        video = os.path.join(out, label + "-ride.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(frames, "list.txt"), "-vf", "scale=390:844:flags=neighbor,fps=24",
                        "-c:v", "libx264", "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", video], check=True)
        print("CLIP %s: %d frames over %.1f s (%.1f a second)" % (os.path.relpath(video, REPO), len(stamps), stamps[-1], len(stamps) / stamps[-1]))
        shutil.rmtree(frames)
    finally:
        page.close()


if __name__ == "__main__":
    main()
