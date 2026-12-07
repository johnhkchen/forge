"""Tries the resort the way a visitor on a phone would, in a headless Chrome at phone size. No Blender, no model. Free.

    python3 scripts/resort/test_resort.py [--port 8094] [--out evidence/resort] [--no-run]

It starts a gallery of its own on a free port (or uses the one on --port) and opens `#/resort`. What it shows:

  fits     each of the four places (the pavilion, the ride, the Forge District, inside the Forge building) is inside
           the phone budget that the dollhouse uses (gallery/cottage.js `verdict`): memory on the graphics card,
           draws a picture, triangles a picture, and the time to draw one
  beats    a picture of each of the five beats: the pavilion, on the tram, the run towards the board that says
           Forge, the building's front, and the rooms inside
  hands    W runs the visitor, the space bar jumps, a thumb low on the left pushes a stick that runs them, and a drag
           elsewhere turns the eye
  quiet    nothing is written on the page: no captions, no numbers
  run      the walk done for you goes the whole way by itself: pavilion, tram, district, in at the door, and along
           the rooms; every place is reached in order. Saved as a recording (run.mp4) and as stills

Writes OUT/budget.json, OUT/beat-*.png, OUT/run.mp4 and OUT/run/*.jpg. The numbers are for the report, never the page.
"""
import base64
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import Page, free_port, check  # noqa: E402

PHONE = (390, 844, 3, True)       # a mid-range phone, held upright
PLACES = ["pavilion", "ride", "district", "forge"]
STATE = "JSON.stringify(window.forgeResort.state())"


def opt(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def state(page):
    return json.loads(page.value(STATE))


def ready(page, beat=None, seconds=60):
    page.until("window.forgeResort && window.forgeResort.ready" + (" && window.forgeResort.beat === %s" % json.dumps(beat) if beat else ""), seconds)


def jpeg(page, path):
    with open(path, "wb") as f:
        f.write(base64.b64decode(page.tab.ask("Page.captureScreenshot", format="jpeg", quality=72)["data"]))


def fits(page, out):
    """Each place, measured against the phone budget."""
    print("fits")
    budget = {}
    for beat in PLACES:
        page.open("#/resort/" + beat)
        ready(page, beat)
        time.sleep({"ride": 7, "district": 9}.get(beat, 2.5))   # into the thick of it
        # the time to draw is measured three times and the calmest kept: this Mac is doing other things too
        reading = min((json.loads(page.value("window.forgeResort.measure(60).then(JSON.stringify)", wait=True)) for _ in range(3)), key=lambda r: r["measured"]["slow"])
        says = json.loads(page.value("import('./cottage.js').then((m) => JSON.stringify(m.verdict(%s, false)))" % json.dumps(reading), wait=True))
        budget[beat] = {"draws": reading["calls"], "triangles": reading["triangles"], "memory_mb": round(reading["memory"]["total"], 1),
                        "ms_here": round(reading["measured"]["slow"], 2), "ms_on_a_phone_12x_slower": round(reading["measured"]["slow"] * 12, 1),
                        "people": reading["cards"], "fits": says["ok"], "says": says["line"]}
        print("    %-9s %2d draws, %6d triangles, %4.1f MB, %5.2f ms here (%.1f ms on a phone twelve times slower)" % (
            beat, reading["calls"], reading["triangles"], reading["memory"]["total"], reading["measured"]["slow"], reading["measured"]["slow"] * 12))
        check("%s is inside the phone budget" % beat, says["ok"], says["rows"])
    json.dump({"budget": {"memory_mb": 70, "draws": 40, "triangles": 200000, "frame_ms": 33.3}, "phone": "390 by 844, three pixels to a point", "places": budget},
              open(os.path.join(out, "budget.json"), "w"), indent=1)
    return budget


def beats(page, out):
    """A picture of each of the five beats."""
    print("beats")
    game = "window.forgeResort.game"
    page.open("#/resort")
    ready(page, "pavilion")
    time.sleep(1.2)
    page.picture(os.path.join(out, "beat-1-pavilion.png"))
    page.value("(() => { const m = %s.place.you.mover; m.pos.set(1.5, 0.45, -15.2); m.facing = Math.PI; })()" % game)
    time.sleep(1.0)
    page.picture(os.path.join(out, "beat-2a-station.png"))
    page.open("#/resort/ride")
    ready(page, "ride")
    time.sleep(8.5)
    page.picture(os.path.join(out, "beat-2b-tram.png"))
    page.open("#/resort/district")
    ready(page, "district")
    page.until("window.forgeResort.state().state === 'free'", 30)
    page.value("(() => { const g = %s, m = g.place.you.mover; m.pos.set(-4, 0, 6); m.facing = Math.PI / 2; m.vel.set(4.3, 6.2, 0); m.onGround = false; g.rig.yaw = -Math.PI / 2; g.rig.fresh = true; })()" % game)
    time.sleep(0.38)
    page.picture(os.path.join(out, "beat-3-run-and-jump.png"))
    page.value("(() => { const g = %s, m = g.place.you.mover; m.pos.set(25.5, 0, 6); m.vel.set(0, 0, 0); m.facing = Math.PI / 2; g.rig.yaw = -Math.PI / 2; g.rig.pitch = 0.12; g.rig.fresh = true; })()" % game)
    time.sleep(0.8)
    page.picture(os.path.join(out, "beat-4-forge-building.png"))
    page.open("#/resort/forge")
    ready(page, "forge")
    for k, x in enumerate([-10.1, 0, 10.1, 18.9, 23.3, 27.7, 32.1]):
        page.value("(() => { const g = %s; g.place.you.mover.pos.x = %s; g.rig.fresh = true; })()" % (game, x))
        time.sleep(1.4)
        page.picture(os.path.join(out, "beat-5-inside-%d.png" % (k + 1)))
    check("five beats pictured", len([f for f in os.listdir(out) if f.startswith("beat-")]) >= 11)


def hands(page):
    """Keys, the thumb stick, a drag: what a visitor's hands do."""
    print("hands")
    page.open("#/resort")
    ready(page, "pavilion")
    time.sleep(0.6)
    before = state(page)
    page.key("w", True)
    time.sleep(1.2)
    page.key("w", False)
    after = state(page)
    check("W runs the visitor towards the pavilion", after["at"][2] < before["at"][2] - 3, (before["at"], after["at"]))
    page.tab.ask("Input.dispatchKeyEvent", type="rawKeyDown", code="Space", key=" ", windowsVirtualKeyCode=32, nativeVirtualKeyCode=32)
    page.tab.ask("Input.dispatchKeyEvent", type="keyUp", code="Space", key=" ", windowsVirtualKeyCode=32, nativeVirtualKeyCode=32)
    time.sleep(0.25)
    air = state(page)
    check("the space bar jumps", air["jumps"] >= 1 and air["at"][1] > 0.2, air)
    time.sleep(0.9)
    # a thumb low on the left: the stick comes up under it, pushed forward it runs the visitor
    here = state(page)
    page.touch("touchStart", 90, 640)
    page.touch("touchMove", 90, 600)
    page.touch("touchMove", 90, 580)
    time.sleep(1.0)
    shown = page.value("document.querySelector('.resort-stick').classList.contains('on')")
    page.touch("touchEnd")
    there = state(page)
    check("a thumb on the stick runs the visitor", shown and there["at"][2] < here["at"][2] - 2, (shown, here["at"], there["at"]))
    # a drag high up turns the eye
    page.touch("touchStart", 200, 200)
    for x in (230, 260, 290):
        page.touch("touchMove", x, 200)
    page.touch("touchEnd")
    time.sleep(0.2)
    check("a drag turns the eye", abs(state(page)["eye"][0] - there["eye"][0]) > 0.3, (there["eye"], state(page)["eye"]))
    # the jump button, under the right thumb
    box = page.box(".resort-jump")
    jumps = state(page)["jumps"]
    page.touch("touchStart", box[0] + box[2] / 2, box[1] + box[3] / 2)
    page.touch("touchEnd")
    time.sleep(0.3)
    check("the jump button jumps", state(page)["jumps"] > jumps, state(page))
    words = page.value("document.querySelector('.resort-page').innerText.trim()")
    check("nothing is written on the page", words == "", words)
    # nor anywhere else on the screen: the gallery's own header and its Variants tab are put away on these pages
    words = page.value("document.body.innerText.trim()")
    check("nothing is written anywhere on the screen", words == "", words[:80])


def run(page, out):
    """The walk done for you, the whole way; recorded."""
    print("run")
    frames = os.path.join(out, "run")
    shutil.rmtree(frames, ignore_errors=True)
    os.makedirs(frames)
    page.size(390, 844, 1, True)   # the recording at one pixel to a point: the picture is drawn at this size anyway
    page.open("#/resort/tour")
    ready(page, "pavilion")
    began, seen, n, inside, rate = time.time(), [], 0, None, 6.0
    while time.time() - began < 240:
        due = began + n / rate
        if time.time() < due:
            time.sleep(due - time.time())
        jpeg(page, os.path.join(frames, "frame-%04d.jpg" % n))
        n += 1
        if n % 3 == 0:
            now = state(page)
            if now["error"]:
                raise AssertionError("the page complained: %s" % now["error"])
            if now["beat"] and (not seen or seen[-1][0] != now["beat"]):
                seen.append((now["beat"], round(time.time() - began, 1)))
                print("    %5.1f s  %s" % (seen[-1][1], now["beat"]))
            if now["beat"] == "forge" and inside is None:
                inside = time.time()
            if inside and time.time() - inside > 70:
                break
    order = [b for b, _ in seen]
    check("the walk goes pavilion, ride, district, forge by itself", order == PLACES, seen)
    last = state(page)
    check("inside, the visitor is walked along the rooms", last["beat"] == "forge" and abs(last["at"][0]) > 3, last)
    video = os.path.join(out, "run.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(rate), "-i", os.path.join(frames, "frame-%04d.jpg"), "-vf", "scale=390:844:flags=neighbor,fps=24",
                    "-c:v", "libx264", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", video], check=True)
    # keep a still every two seconds; the rest are in the recording
    for k in range(n):
        if k % int(rate * 2):
            os.remove(os.path.join(frames, "frame-%04d.jpg" % k))
    print("    %d frames over %d s: %s (%.1f MB), stills in %s" % (n, time.time() - began, os.path.relpath(video, REPO), os.path.getsize(video) / 1e6, os.path.relpath(frames, REPO)))
    page.size(*PHONE)
    return seen


def main():
    port, out = opt("--port", 0), os.path.join(REPO, opt("--out", "evidence/resort"))
    os.makedirs(out, exist_ok=True)
    server = None
    if not port:
        port = free_port()
        server = subprocess.Popen([sys.executable, os.path.join(REPO, "scripts", "gallery.py"), "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:%s/" % port
    page = None
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(base + "resort/manifest.json")
                break
            except OSError:
                time.sleep(0.25)
        page = Page(base, gpu=True)
        page.size(*PHONE)
        budget = fits(page, out)
        beats(page, out)
        hands(page)
        seen = [] if "--no-run" in sys.argv else run(page, out)
        print("RESORT ok: %s" % ", ".join("%s %d draws %.0f MB" % (b, v["draws"], v["memory_mb"]) for b, v in budget.items()) + ("; the whole way in %.0f s" % seen[-1][1] if seen else ""))
    finally:
        if page:
            page.close()
        if server:
            server.terminate()


if __name__ == "__main__":
    main()
