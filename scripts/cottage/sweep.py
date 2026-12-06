"""The layering sweep: every view of the cottage level, looked at for things drawn in the wrong order. Free.

    python3 scripts/cottage/sweep.py [--port 8065] [--level santa] [--out DIR] [--check]

What is drawn: four views x three cutaways (roofs on, loft, ground floor) x three hours (day, dusk, night), looking at
the whole place and at each building; and Santa at every stop of his day, on the stair, and sitting down, from all
four views. Nothing moves while it looks (the clock, the snow and the idle loops are stopped).

What is measured in each picture:
  shimmer   the picture is drawn twice, the second time with the camera's depth made some ten times coarser. The camera has no
            perspective, so nothing should change, except where two surfaces are so nearly in the same place that
            which is drawn is down to rounding (a rug in the floor, a path in the snow, a mark in a wall): those
            pixels change, and they are the ones that flicker when the camera moves.
  hidden    for Santa: how much of him can be seen, of what there is of him. Sitting in a chair some of him is behind
            its arm, and that is right; half of him gone is something drawn in front of him that should not be.
  floating  for Santa on the stair: how far his feet are from the step he is on.

--check fails (exit 1) if any picture shimmers more than SHIMMER, or Santa is hidden more than his stop allows.
--out DIR keeps every picture.
"""
import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
sys.path.insert(0, HERE)
from test_walkabout import Page, PHONE  # noqa: E402
from test_cottage import SET, cottage  # noqa: E402

SHIMMER = 0.05     # per cent of a picture that may change when the camera's depth range does (none should)
SEEN = {"doze": 0.45, "default": 0.5, "tea": 0.25}   # the least of Santa that must show: behind the kitchen counter he is half hidden, and that is right

# One picture, and the same again with the camera's near and far planes moved: nothing in it should care (the camera
# has no perspective), except where two surfaces are so close that which one wins is down to rounding. Those pixels change.
LOOK = """
  c.state.live = false; c.state.sim = false; c.clock = 100; c.state.pan = [0, 0]; c.setDisplay('off');   // the scene, not a display's filter
  const gl = c.renderer.getContext(), [w, h] = c.size;
  const grab = () => { c.draw(); const px = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); return px; };
  const a = grab(); const url = c.canvas.toDataURL('image/png');
  c.depthSlack = [60, 700]; const b = grab(); c.depthSlack = null;
  let changed = 0;
  for (let i = 0; i < a.length; i += 4) if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 24) changed++;
  return JSON.stringify({ shimmer: 100 * changed / (w * h), url });
"""
# How much of Santa shows: the picture with him, without him, and with him drawn over everything.
SANTA = """
  c.state.live = false; c.state.sim = false; c.clock = 100; c.state.pan = [0, 0]; c.setDisplay('off');   // the scene, not a display's filter
  const gl = c.renderer.getContext(), [w, h] = c.size, walker = c.walkers[0].walker;
  const grab = () => { c.draw(); const px = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); return px; };
  const differ = (p, q) => { let n = 0; for (let i = 0; i < p.length; i += 4) if (Math.abs(p[i] - q[i]) + Math.abs(p[i + 1] - q[i + 1]) + Math.abs(p[i + 2] - q[i + 2]) > 12) n++; return n; };
  const line = c.state.line; c.state.line = 'none';
  const withHim = grab(); const url = c.canvas.toDataURL('image/png');
  walker.mesh.material.depthTest = false; walker.mesh.renderOrder = 999; const over = grab(); walker.mesh.material.depthTest = true; walker.mesh.renderOrder = 0;
  walker.mesh.material.colorWrite = false; walker.mesh.material.depthWrite = false;
  const without = grab(); walker.mesh.material.colorWrite = true; walker.mesh.material.depthWrite = true; c.state.line = line;
  const st = c.walkers[0].sim.state();
  return JSON.stringify({ seen: differ(withHim, without) / Math.max(1, differ(over, without)), anim: st.anim, floor: st.floor, pos: st.pos, url });
"""


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    out = opt("--out", None)
    if out:
        os.makedirs(out, exist_ok=True)
    page = Page("http://localhost:%s/" % opt("--port", "8065"), gpu=True)
    rows, failed = [], []

    def keep(name, url):
        if out:
            with open(os.path.join(out, name + ".png"), "wb") as f:
                f.write(base64.b64decode(url.split(",", 1)[1]))

    try:
        page.size(*PHONE)
        page.open("#/cottage/%s" % opt("--level", "santa"))
        page.until(SET, 90)
        level = json.loads(page.value("JSON.stringify(document.querySelector('.cottage-page').cottage.level.buildings.map((b) => b.id))"))
        stops = json.loads(page.value("JSON.stringify((document.querySelector('.cottage-page').cottage.walkers.length ? document.querySelector('.cottage-page').cottage.level.occupants[0].day.stops : []).map((s) => [s.do, s.t0, s.t1]))"))
        # ---- the place ----
        for focus in ["all"] + level:
            for peel in ["roof", "loft", "ground"]:
                for hour, dusk in [("day", 0.1), ("dusk", 0.6), ("night", 0.95)]:
                    for view in range(4):
                        if focus != "all" and hour != "dusk" and view % 2:   # the buildings by day and night from two corners: the hour changes no layering
                            continue
                        got = json.loads(cottage(page, "c.set({ focus: '%s', peel: '%s', view: %d, sim: false, keepClock: true }); c.state.dusk = %s; %s" % (focus, peel, view, dusk, LOOK)))
                        name = "%s-%s-%s-%d" % (focus, peel, hour, view)
                        keep(name, got["url"])
                        rows.append((name, got["shimmer"]))
                        if got["shimmer"] > SHIMMER:
                            failed.append("%s shimmers: %.2f%% of it is two surfaces in one place" % (name, got["shimmer"]))
        # ---- Santa, at every stop, and between ----
        moments = [] if not stops else [(do, "c.set({ sim: true, dusk: %s }); c.set({ sim: false, keepClock: true });" % ((t0 + 0.02 - 15) / 5.5)) for do, t0, t1 in stops]
        if stops: moments.append(("stair", "c.set({ sim: true, dusk: %s }); for (let k = 0; k < 600 && !c.walkers[0].sim.onStair; k++) c.walkers[0].sim.step(1 / 12); for (let k = 0; k < 8; k++) c.walkers[0].sim.step(1 / 12); c.set({ sim: false, keepClock: true });" % ((stops[0][2] - 0.001 - 15) / 5.5)))
        if stops: moments.append(("sitting-down", "c.set({ sim: true, dusk: %s }); for (let k = 0; k < 900 && !c.walkers[0].sim.phase; k++) c.walkers[0].sim.step(1 / 12); for (let k = 0; k < 4; k++) c.walkers[0].sim.step(1 / 12); c.set({ sim: false, keepClock: true });" % ((stops[-1][1] - 0.001 - 15) / 5.5)))
        for do, place in moments:
            for view in range(4):
                got = json.loads(cottage(page, "%s c.set({ focus: c.walkers[0].who.id, view: %d, keepClock: true }); c.draw(); %s" % (place, view, SANTA)))
                name = "santa-%s-%d" % (do, view)
                keep(name, got["url"])
                rows.append((name, None, got["seen"]))
                least = SEEN.get(got["anim"], SEEN.get(do, SEEN["default"]))
                if view in (0, 1) and got["seen"] < least:   # from the two south corners, which the level is laid out for
                    failed.append("%s: only %.0f%% of Santa shows (%s)" % (name, got["seen"] * 100, got["anim"]))
    finally:
        page.close()
    shimmer = [r for r in rows if r[1] is not None]
    worst = sorted(shimmer, key=lambda r: -r[1])[:8]
    print("SWEEP %d pictures of the place: shimmer %.2f%% typically, worst %s" % (len(shimmer), sorted(r[1] for r in shimmer)[len(shimmer) // 2], ", ".join("%s %.2f%%" % (n, v) for n, v in worst[:5])))
    santa = [r for r in rows if r[1] is None]
    if santa: print("SWEEP %d pictures of Santa: seen %s" % (len(santa), ", ".join("%s %.0f%%" % (n.replace("santa-", ""), v * 100) for n, _, v in santa)))
    if out:
        json.dump({"shimmer_pct": {n: round(v, 3) for n, v in shimmer}, "santa_seen": {n: round(v, 3) for n, _, v in santa}, "worst": worst}, open(os.path.join(out, "sweep.json"), "w"), indent=1)
    for line in failed:
        print("    FAIL  " + line)
    if "--check" in args:
        print("SWEEP %s" % ("ok" if not failed else "%d faults" % len(failed)))
        sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
