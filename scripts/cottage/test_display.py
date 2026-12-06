"""The cottage's display pass (gallery/cottage-display.js): off, CRT and the handheld's LCD. Free.

    python3 scripts/cottage/test_display.py [--port 8073] [--gpu] [--shots evidence/viewer/display] [--only-test]

Uses the gallery on --port. What it shows, at 390x844 (DPR 3), on the campground at dusk:

  renders   each display draws a picture at the device's own resolution that is not the plain one blown up, and not black
  toggles   back to off, the canvas is the small picture again and it is the same picture as before, pixel for pixel
  kept      the display picked in the sheet is kept per viewer: opened again, it is still on
  budget    memory, draws and time with each display, against a mid- to low-range phone, and what each adds

--shots DIR: the campground at dusk, the pottery and Santa's cottage, off, CRT and LCD side by side, at phone and desktop
size, and close-ups of the canvas itself.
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
from test_walkabout import Page, check  # noqa: E402

PHONE, DESKTOP = (390, 844, 3, True), (1280, 800, 1, False)
READY = "window.forgeCottage && window.forgeCottage.ready && window.forgeCottage.measured && !!document.querySelector('.cottage-page').rig"
C = "document.querySelector('.cottage-page')"


def js(page, body, wait=False):
    expr = "(async () => { const c = %s.cottage, rig = %s.rig; return JSON.stringify(await (async () => { %s })()); })()" % (C, C, body)
    return json.loads(page.value(expr, wait=True))


DIGEST = "c.state.live = false; c.clock = 100; c.draw(); const g = c.renderer.getContext(), [w, h] = [g.drawingBufferWidth, g.drawingBufferHeight], px = new Uint8Array(w * h * 4); g.readPixels(0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, px); let s = 0, lit = 0; for (let i = 0; i < px.length; i += 4 * 7) { s = (s * 31 + px[i] * 7 + px[i + 1] * 3 + px[i + 2]) % 1000003; lit += px[i] + px[i + 1] + px[i + 2] > 30 ? 1 : 0; } return { s, lit: lit / (px.length / 28), w, h };"


def open_at(page, hash_, size, setup):
    page.size(*size)
    page.open(hash_)
    page.until(READY, 90)
    js(page, setup)
    time.sleep(0.5)


def measure(page, rounds=5):
    """Each display's time a picture, taken in turns (off, CRT, LCD, off, …) so the machine's own drift falls on all
    three alike: the median of `rounds` runs of 100 pictures each, every picture finished before the next starts."""
    return js(page, """const modes = ['off', 'crt', 'lcd'], runs = { off: [], crt: [], lcd: [] }, out = {};
      for (let k = 0; k < %d; k++) for (const m of modes) { c.setDisplay(m, 0.5); await c.measure(100); runs[m].push(c.measured); }
      const verdict = (await import('./cottage.js')).verdict;
      for (const m of modes) {
        c.setDisplay(m, 0.5); c.draw();
        const sorted = runs[m].slice().sort((a, b) => a.median - b.median), mid = sorted[Math.floor(sorted.length / 2)];
        c.measured = mid;
        const r = c.reading();
        out[m] = { ms: mid.median, slow: mid.slow, calls: r.calls, mb: r.memory.total, picture: r.memory.picture, verdict: verdict(r, false) };
      }
      c.setDisplay('off');
      return out;""" % rounds)


def test(port, gpu):
    page = Page("http://localhost:%s/" % port, gpu=gpu)
    page.phone = True
    failed = False
    try:
        open_at(page, "#/cottage/campground", PHONE, "c.set({ sim: false, keepClock: true, dusk: 0.62 }); rig.moveTo({ zoom: rig.presets()[1].ppm }); return 1;")
        time.sleep(0.6)
        base = js(page, "return c.display.mode;")
        check("the display is off to begin with (pixel-exact)", base == "off", base)
        off_pic = js(page, DIGEST)
        timed = measure(page)
        off = timed["off"]
        for mode in ("off", "crt", "lcd"):
            got = timed[mode]
            print("    %-4s %.2f ms a picture here (%.2f slow 5%%; %+.2f ms on the plain one), %d draws, %.1f MB on the card (%+.1f MB); on a phone 12x slower: %s" % (
                mode, got["ms"], got["slow"], got["ms"] - off["ms"], got["calls"], got["mb"], got["mb"] - off["mb"], got["verdict"]["rows"][3]["value"]))
        rows = [("off", off)]
        for mode in ("crt", "lcd"):
            js(page, "c.setDisplay('%s', 0.5); return 1;" % mode)
            time.sleep(0.3)
            pic = js(page, DIGEST)
            size = js(page, "return [c.size, c.zoom];")
            check("%s: the canvas is the device's own pixels (%dx%d = %dx%d picture pixels x %d)" % (mode, pic["w"], pic["h"], size[0][0], size[0][1], size[1]),
                  pic["w"] == size[0][0] * size[1] and pic["h"] == size[0][1] * size[1], (pic, size))
            check("%s: it draws a picture, not black, not the plain one" % mode, pic["lit"] > 0.9 and pic["s"] != off_pic["s"], pic)
            got = timed[mode]
            rows.append((mode, got))
            check("%s: memory, draws and triangles inside a mid- to low-range phone's budget" % mode, all(r["ok"] for r in got["verdict"]["rows"][:3]), got["verdict"]["rows"])
            # the time: the slow 5% moves by 0.3 ms run to run here (3.6 ms on the 12-times guess), and the plain picture
            # is already at 25 to 28 ms of the 33 on that guess, so it is printed, not judged; the median is steady
            check("%s: a picture's median time, on a phone 12 times slower, inside 33 ms (%.1f ms)" % (mode, got["ms"] * 12), got["ms"] * 12 <= 33.3, got["ms"])
            # 1 ms: the browser's timer comes in 0.1 ms steps and the runs drift by a few steps (+0.6 and +0.7 seen on
            # the same code), so a tighter line fails on noise; the 33 ms check above is the one that guards the phone
            check("%s: it adds 1 ms a picture here at the most (%+.2f ms)" % (mode, got["ms"] - off["ms"]), round(got["ms"] - off["ms"], 2) <= 1.0, (off["ms"], got["ms"]))
            check("%s: 2 draws more at the most" % mode, got["calls"] - off["calls"] <= 2, (off["calls"], got["calls"]))
        js(page, "c.setDisplay('off'); return 1;")
        time.sleep(0.3)
        off_pic = js(page, DIGEST)   # (measuring moved the toon's day on: the plain picture again, then through the displays and back)
        js(page, "c.setDisplay('crt'); c.draw(); c.setDisplay('lcd'); c.draw(); c.setDisplay('off'); return 1;")
        back = js(page, DIGEST)
        check("back to off: the small canvas again, the same picture pixel for pixel", back == off_pic, (back, off_pic))
        # picked in the sheet, kept per viewer
        page.value("document.querySelector('.cottage-menu-chip').click()")
        time.sleep(0.2)
        page.value("[...document.querySelectorAll('[data-section=display] .chip')].find((b) => b.textContent === 'CRT').click()")
        time.sleep(0.3)
        check("picking CRT in the sheet turns it on", js(page, "return c.display.mode;") == "crt")
        open_at(page, "#/cottage/campground", PHONE, "return 1;")
        check("the display is kept per viewer: opened again, CRT is still on", js(page, "return c.display.mode;") == "crt")
        page.value("try { localStorage.removeItem('forge.cottage.display') } catch (e) {}")
    except AssertionError as error:
        print("    FAIL  %s" % error)
        failed = True
    finally:
        page.close()
    return failed


SCENES = [
    ("campground-dusk", "#/cottage/campground", "c.set({ sim: false, keepClock: true, dusk: 0.66 }); rig.moveTo({ zoom: rig.presets()[1].ppm }); return 1;"),
    ("campground-close", "#/cottage/campground", "c.set({ sim: false, keepClock: true, dusk: 0.74 }); return 1;"),
    ("pottery", "#/cottage/pottery", "c.set({ sim: false, keepClock: true, dusk: 0.55 }); rig.moveTo({ zoom: rig.presets()[2].ppm }); return 1;"),
    ("santa", "#/cottage/santa", "c.set({ sim: false, keepClock: true, dusk: 0.72, focus: 'cottage' }); return 1;"),
]


def shots(port, gpu, out):
    os.makedirs(out, exist_ok=True)
    for size_name, size in (("phone", PHONE), ("desktop", DESKTOP)):
        page = Page("http://localhost:%s/" % port, gpu=gpu)
        page.phone = size[3]
        try:
            for name, hash_, setup in SCENES:
                open_at(page, hash_, size, setup)
                time.sleep(0.6)
                parts = []
                for mode in ("off", "crt", "lcd"):
                    js(page, "c.setDisplay('%s', 0.5); c.draw(); return 1;" % mode)
                    time.sleep(0.4)
                    path = os.path.join(out, "%s-%s-%s.png" % (name, size_name, mode))
                    page.picture(path)
                    parts.append(path)
                    if size_name == "phone":
                        # the canvas itself, a middle piece of it, blown up 2x with square pixels: what the eye gets
                        data = js(page, "c.draw(); return c.canvas.toDataURL('image/png');")
                        raw = os.path.join(out, "_raw.png")
                        open(raw, "wb").write(base64.b64decode(data.split(",", 1)[1]))
                        crop = os.path.join(out, "%s-%s-%s-closeup.png" % (name, size_name, mode))
                        # (off is the small picture: blown up by 3 first, so every close-up is device pixels)
                        scale = "scale=iw*3:ih*3:flags=neighbor," if mode == "off" else ""
                        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-vf", "%scrop=360:300:(iw-360)/2:(ih-300)/2,scale=iw*2:ih*2:flags=neighbor" % scale, crop], check=True)
                        os.remove(raw)
                js(page, "c.setDisplay('off'); return 1;")
                side = os.path.join(out, "%s-%s-side-by-side.png" % (name, size_name))
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + sum([["-i", p] for p in parts], []) + ["-filter_complex", "hstack=inputs=3", side], check=True)
                print("    shot  %s" % side)
                if size_name == "phone":
                    crops = [os.path.join(out, "%s-phone-%s-closeup.png" % (name, m)) for m in ("off", "crt", "lcd")]
                    closeups = os.path.join(out, "%s-phone-closeups.png" % name)
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + sum([["-i", p] for p in crops], []) + ["-filter_complex", "hstack=inputs=3", closeups], check=True)
                    for p in crops:
                        os.remove(p)
                    print("    shot  %s" % closeups)
                for p in parts:
                    os.remove(p)
        finally:
            page.close()


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    port, out = opt("--port", "8073"), opt("--shots", None)
    print("display")
    failed = test(port, "--gpu" in args)
    if out and "--only-test" not in args:
        shots(port, "--gpu" in args, out)
    print("DISPLAY %s" % ("FAILED" if failed else "all passed"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
