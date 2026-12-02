"""Opens the cottage page in a headless Chrome at phone size and checks it. No Blender, no model, nothing paid.

    python3 scripts/cottage/test_cottage.py [--port 8065] [--shots DIR] [--gpu] [--hero PATH]

Uses the gallery on --port (default 8065). What it shows:

  sets out   the level loads and draws, with no error
  phone      at 430 px wide the picture fits the screen, nothing scrolls sideways, every control is on the page
  turns      the four fixed views draw different pictures; the three cutaways put roofs and the loft away
  dusk       the lamps come on as the slider goes to evening, none in the afternoon
  still      with the idle loops off nothing is drawn; with them on, at most twelve pictures a second
  sim        Santa is a sprite who makes every stop of his day on both floors, never through a wall, with a bubble
  budget     the page's own readout: memory, draws, triangles and time against a mid- to low-range phone

--shots DIR saves pictures of each view and cutaway; --hero PATH saves the hero picture (ground floor, dusk).
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import Page, check, PHONE, DESKTOP  # noqa: E402

SET = "window.forgeCottage && window.forgeCottage.ready && window.forgeCottage.measured ? JSON.stringify(window.forgeCottage) : null"


def cottage(page, js):
    return page.value("(() => { const c = document.querySelector('.cottage-page').cottage; %s })()" % js)


def reading(page):
    cottage(page, "c.draw();")
    return json.loads(page.value("JSON.stringify(document.querySelector('.cottage-page').cottage.reading())"))


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    port, shots_dir, hero = opt("--port", "8065"), opt("--shots", None), opt("--hero", None)
    page = Page("http://localhost:%s/" % port, gpu="--gpu" in args)
    failed = False
    try:
        page.size(*PHONE)
        page.open("#/cottage/santa")
        said = json.loads(page.until(SET, 90))
        cottage(page, "c.setDisplay('off');")   # the scene as drawn, not through a display's filter
        if "--only-hero" in args:
            raise StopIteration
        check("the level sets out and draws", said["ready"] and not said.get("error"), said.get("error"))
        wide = page.value("document.documentElement.scrollWidth")
        check("nothing scrolls sideways at phone width", wide <= PHONE[0] + 1, wide)
        box = page.box(".cottage-canvas")
        check("the picture fits the phone", box[2] <= PHONE[0] and box[3] <= PHONE[1] and box[2] > 250, box)
        # the screen goes edge to edge now (gallery/cottage-controls.js): small means a whole number of device pixels to
        # each picture pixel, two or more, so the picture is a quarter of the screen's pixels or fewer, and under 440 across
        check("drawn small: under 440 pixels across, a whole number of device pixels (two or more) to each", said["pixels"][0] <= 440 and said["zoom"] >= 2 and said["zoom"] == int(said["zoom"]), (said["pixels"], said["zoom"]))
        for label in ["Turn left", "Turn right", "Time of day"]:
            check("there is a control: %s" % label, page.value("!!document.querySelector('[aria-label=%s]')" % json.dumps(label)))

        def digest():
            # a small fingerprint of the picture: the canvas read back at a few hundred places
            return cottage(page, "c.draw(); const g = c.renderer.getContext(), [w, h] = c.size, px = new Uint8Array(4); let s = 0; for (let k = 0; k < 400; k++) { g.readPixels((k * 37) % w, (k * 91) % h, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); s = (s * 31 + px[0] * 7 + px[1] * 3 + px[2]) % 1000003; } return s;")

        seen = {}
        for view in range(4):
            cottage(page, "c.set({ view: %d, peel: 'ground', focus: 'cottage' });" % view)
            seen[view] = digest()
            if shots_dir:
                time.sleep(0.2)
                page.picture(os.path.join(shots_dir, "view-%d-phone.png" % view))
        check("the four fixed views draw four different pictures", len(set(seen.values())) == 4, seen)
        cottage(page, "c.set({ view: 0 });")
        peels = {}
        for peel in ["roof", "loft", "ground"]:
            cottage(page, "c.set({ peel: '%s', focus: 'cottage' });" % peel)
            peels[peel] = (digest(), reading(page)["triangles"])
            if shots_dir:
                time.sleep(0.2)
                page.picture(os.path.join(shots_dir, "peel-%s-phone.png" % peel))
        check("roofs on, the loft and the ground floor are three different pictures", len({v[0] for v in peels.values()}) == 3, peels)

        cottage(page, "c.set({ peel: 'ground', dusk: 0.05 });")
        day = reading(page)
        cottage(page, "c.set({ dusk: 0.8 });")
        evening = reading(page)
        check("no lamp is lit in the afternoon; they are all lit by evening", day["lamps_lit"] == 0 and evening["lamps_lit"] >= 10, (day["lamps_lit"], evening["lamps_lit"]))

        cottage(page, "c.set({ live: false });")
        time.sleep(0.4)
        before = cottage(page, "return c.frames;")
        time.sleep(1.5)
        after = cottage(page, "return c.frames;")
        check("with the idle loops off, nothing is drawn while nothing changes", after == before, (before, after))
        cottage(page, "c.set({ live: true });")
        time.sleep(0.3)
        before = cottage(page, "return c.frames;")
        time.sleep(2.0)
        rate = (cottage(page, "return c.frames;") - before) / 2.0
        check("with them on, at most twelve pictures a second", 6 <= rate <= 13, rate)

        # Santa goes about his day as a sprite
        sprites = reading(page)["sprites"]
        check("Santa is a sprite: one sheet of facings and colours, 6 MB at most, pictured at the sizes the camera uses", len(sprites) == 1 and sprites[0]["memory_mb"] <= 6 and sprites[0]["sizes"] == [8, 12, 16, 24, 32, 48], sprites)
        cottage(page, "c.set({ focus: 'santa', dusk: 0.0 });")
        walk = json.loads(cottage(page, """
            const sim = c.walkers[0].sim, seen = { floors: new Set(), anims: new Set(), stops: new Set(), blocked: 0, diagonal: 0, far: 0, sizes: new Set() };
            let last = sim.state().pos;
            for (let k = 0; k < 12 * 150; k++) {
              sim.step(1 / 12);
              const st = sim.state();
              seen.floors.add(st.floor); seen.anims.add(st.anim); seen.stops.add(st.stop.label);
              const dx = Math.abs(st.pos[0] - last[0]), dz = Math.abs(st.pos[2] - last[2]);
              if (st.walking && st.facing[0] !== 0 && st.facing[1] !== 0) seen.diagonal++;   // facing two ways at once would be a diagonal
              seen.far = Math.max(seen.far, st.walking ? dx + dz : 0);
              const g = c.grid.floors[st.floor];
              if (st.walking && !sim.onStair && g.blocked[Math.floor(st.pos[2] / c.grid.cell) * c.grid.cols + Math.floor(st.pos[0] / c.grid.cell)]) seen.blocked++;
              last = st.pos;
              if (k % 60 === 0) { c.draw(); seen.sizes.add(c.ppm); }
            }
            return JSON.stringify({ floors: [...seen.floors], anims: [...seen.anims], stops: [...seen.stops].length, blocked: seen.blocked, diagonal: seen.diagonal, far: seen.far, sizes: [...seen.sizes] });"""))
        check("he makes every stop of his day, on both floors", walk["stops"] == 6 and sorted(walk["floors"]) == [0, 1], walk)
        check("he walks, reaches and dozes", all(a in walk["anims"] for a in ["walk", "reach", "doze", "idle"]), walk["anims"])
        check("he never walks through a wall or a piece of furniture, and only north, south, east or west", walk["blocked"] == 0 and walk["diagonal"] == 0, walk)
        check("the camera only uses sizes his sheet was pictured at", all(size in [8, 12, 16, 24, 32, 48] for size in walk["sizes"]), walk["sizes"])
        said = json.loads(page.value("JSON.stringify(document.querySelector('.cottage-page').cottage.says)"))
        check("a bubble says what he is doing and why", said and said[0].get("title") and page.value("!!document.querySelector('.cottage-bubble')"), said)
        page.value("document.querySelector('.cottage-page').cottage.measure().then(() => 1)", wait=True)
        following = reading(page)
        print("    following Santa: %d draws, %s triangles, %.1f MB (%.2f his sprite sheet), %.1f ms a picture here (%.1f in the slow 5%%), %d pixels to the metre" % (
            following["calls"], format(following["triangles"], ","), following["memory"]["total"], following["memory"]["sprites"], following["measured"]["median"], following["measured"]["slow"], following["ppm"]))
        if shots_dir:
            for name, dusk in [("santa-loft", 0.0), ("santa-kettle", 0.06), ("santa-stable", 0.22), ("santa-sleigh", 0.33), ("santa-doze", 0.62)]:
                cottage(page, "c.set({ focus: 'santa', dusk: %s }); for (let k = 0; k < 40; k++) c.walkers[0].sim.step(1 / 12); c.state.dusk = (c.walkers[0].sim.hour - 15) / 5.5; c.draw();" % dusk)
                page.value("document.querySelector('.cottage-pane').scrollIntoView({ block: 'center' })")
                time.sleep(0.5)
                page.picture(os.path.join(shots_dir, "%s-phone.png" % name))

        cottage(page, "c.set({ focus: 'all', peel: 'roof' });")
        page.value("document.querySelector('.cottage-page').cottage.measure().then(() => 1)", wait=True)
        whole = reading(page)
        verdict = json.loads(page.value("import('./cottage.js').then((m) => JSON.stringify(m.verdict(document.querySelector('.cottage-page').cottage.reading(), false)))", wait=True))
        print("    the whole place, roofs on: %d draws, %s triangles, %.1f MB (%.1f shapes, %.1f pictures, %.1f screen), %.1f ms a picture here (%.1f in the slow 5%%), drawn at %dx%d" % (
            whole["calls"], format(whole["triangles"], ","), whole["memory"]["total"], whole["memory"]["geometry"], whole["memory"]["sheet"], whole["memory"]["picture"],
            whole["measured"]["median"], whole["measured"]["slow"], whole["pixels"][0], whole["pixels"][1]))
        print("    pieces: %s" % json.dumps(whole["pieces"])[:300])
        check("memory, draws and triangles are inside a mid- to low-range phone's budget", all(row["ok"] for row in verdict["rows"][:3]), verdict["rows"])
        check("few draws: under ten", whole["calls"] < 10, whole["calls"])
        if shots_dir:
            for focus in ["all", "barn", "annex"]:
                for peel in (["roof", "ground"] if focus == "all" else ["ground"]):
                    cottage(page, "c.set({ focus: '%s', peel: '%s', view: 0, dusk: 0.72 }); c.draw();" % (focus, peel))
                    time.sleep(0.2)
                    page.picture(os.path.join(shots_dir, "%s-%s-phone.png" % (focus, peel)))
            page.size(*DESKTOP)
            time.sleep(0.6)
            cottage(page, "c.set({ focus: 'all', peel: 'ground', view: 0, dusk: 0.72 }); c.draw();")
            time.sleep(0.3)
            page.picture(os.path.join(shots_dir, "all-desktop.png"))
    except StopIteration:
        pass
    try:
        if hero:
            # the hero picture: the canvas itself, blown up with square pixels
            page.size(int(opt("--wide", "1100")), 1400, 1, False)
            time.sleep(0.6)
            cottage(page, "c.set({ focus: '%s', peel: '%s', view: %s, dusk: %s }); c.draw();" % (opt("--focus", "cottage"), opt("--peel", "ground"), opt("--view", "0"), opt("--dusk", "0.72")))
            time.sleep(0.3)
            data = cottage(page, "c.draw(); return c.canvas.toDataURL('image/png');")
            os.makedirs(os.path.dirname(os.path.abspath(hero)), exist_ok=True)
            import base64
            import subprocess
            small = os.path.splitext(hero)[0] + "-1x.png"
            with open(small, "wb") as f:
                f.write(base64.b64decode(data.split(",", 1)[1]))
            # the picture as the page shows it: every drawn pixel a square of screen pixels
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", small, "-vf", "scale=iw*%s:ih*%s:flags=neighbor" % (opt("--times", "3"), opt("--times", "3")), hero], check=True)
            print("    hero: %s" % hero)
    except AssertionError as error:
        failed = True
        print("FAILED: %s" % error)
    finally:
        page.close()
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
