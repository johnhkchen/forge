"""Record the live resort at real speed while hands play it, in a headless Chrome at phone size. Free.

    python3 scripts/resort/record.py OUT.mp4 [--port 8094] [--beat pavilion] [--moves "w:2,wd:1,-:0.6,t0.4:2"]
                                     [--js "code"] [--wait 1] [--close] [--log OUT.json]

--moves is what the hands do, one after another, as what:seconds
    w a s d (any together)   keys held
    -                        nothing held
    jump                     the space bar, then nothing held
    t0.4 or t0.5/0.8         a thumb on the stick, pushed forward 40 % (or right 50 %, forward 80 %)
--js runs in the page first (the game is `window.forgeResort.game`). --close also saves OUT-close.mp4: the same
recording cut in close on the visitor, three screen pixels to each picture pixel.

The picture is recorded by the page itself as it is drawn (the game's own canvas, every frame, at real speed), so the
clip is what a player sees. Alongside, every step of the game is written down: where the visitor is, how fast, which
pose and frame of the card is shown, whether it is turned over. From that the tool prints, for each stretch of
walking or running, the ground speed, how many cycles of the legs a second, and how far the visitor goes for each
cycle against how far the feet on the card say (the card's `stride`): if those differ the feet slide.
"""
import base64
import json
import os
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import Page  # noqa: E402

PHONE = (390, 844, 3, True)

START = """(() => {
  const g = window.forgeResort.game, canvas = document.querySelector("canvas.resort-view");
  const rec = { log: [], others: {}, chunks: [], began: performance.now() };
  const stream = canvas.captureStream();
  rec.recorder = new MediaRecorder(stream, { mimeType: "video/webm;codecs=vp8", videoBitsPerSecond: 6000000 });
  rec.recorder.ondataavailable = (e) => { if (e.data.size) rec.chunks.push(e.data); };
  rec.recorder.start();
  const advance = g.advance.bind(g);
  rec.advance = g.advance;
  g.advance = (dt) => {
    advance(dt);
    const you = g.place && g.place.you;
    if (!you) return;
    const c = you.card, m = you.mover, a = c.sheet.meta.anims[c.anim] || {};
    const now = +(performance.now() - rec.began).toFixed(1);
    rec.log.push([now, +m.pos.x.toFixed(3), +m.pos.z.toFixed(3), +m.speed.toFixed(3), c.anim, c.frame(0)[1] - (a.col || 0), +c.rate.toFixed(3), c.side, c.back ? 1 : 0, +c.time.toFixed(4), +m.pos.y.toFixed(3)]);
    // everyone else who is walking: where, and how far through their step
    g.place.cards.cards.forEach((o, i) => {
      const gait = o.sheet.meta.anims[o.anim];
      if (o === c || !o.show || o.flat || !gait || !gait.stride) return;
      (rec.others[i] ||= { who: o.sheet.meta.id, scale: o.scale, rows: [] }).rows.push([now, +o.pos.x.toFixed(3), +o.pos.z.toFixed(3), o.anim, +o.time.toFixed(4), gait.seconds, gait.stride]);
    });
  };
  window.__rec = rec;
  return canvas.width + "x" + canvas.height;
})()"""

STOP = """new Promise((done) => {
  const rec = window.__rec, g = window.forgeResort.game;
  delete g.advance;
  rec.recorder.onstop = () => {
    const reader = new FileReader();
    reader.onload = () => { const you = g.place.you, m = you.card.sheet.meta; done(JSON.stringify({ video: reader.result.split(",")[1], log: rec.log, others: rec.others, anims: m.anims, walk: m.walk, scale: you.card.scale })); };
    reader.readAsDataURL(new Blob(rec.chunks, { type: "video/webm" }));
  };
  rec.recorder.stop();
})"""


def opt(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def play(page, moves):
    """Do what --moves says with keys and a thumb, at real speed."""
    for move in [m for m in moves.split(",") if m]:
        what, seconds = move.rsplit(":", 1)
        keys = []
        if what == "jump":
            page.tab.ask("Input.dispatchKeyEvent", type="rawKeyDown", code="Space", key=" ", windowsVirtualKeyCode=32, nativeVirtualKeyCode=32)
            page.tab.ask("Input.dispatchKeyEvent", type="keyUp", code="Space", key=" ", windowsVirtualKeyCode=32, nativeVirtualKeyCode=32)
        elif what.startswith("t"):
            push = [float(v) for v in what[1:].split("/")]
            x, y = (push if len(push) == 2 else [0.0, push[0]])
            page.touch("touchStart", 90, 640)
            page.touch("touchMove", 90 + 46 * x * 0.5, 640 - 46 * y * 0.5)
            page.touch("touchMove", 90 + 46 * x, 640 - 46 * y)
        elif what != "-":
            keys = list(what)
            for k in keys:
                page.key(k, True)
        time.sleep(float(seconds))
        for k in keys:
            page.key(k, False)
        if what.startswith("t"):
            page.touch("touchEnd")


def stretches(log):
    """The log cut where the pose changes: [(pose, rows)]."""
    out = []
    for row in log:
        if not out or out[-1][0] != row[4]:
            out.append((row[4], []))
        out[-1][1].append(row)
    return out


def measure(got):
    """For each stretch on the move: seconds, ground speed, cycles a second, metres a cycle, and the card's own stride."""
    rows = []
    for pose, part in stretches(got["log"]):
        a = got["anims"].get(pose) or {}
        seconds = (part[-1][0] - part[0][0]) / 1000
        if seconds < 0.25 or len(part) < 4:
            continue
        # settled: leave out the first and last tenth of a second, where the visitor is speeding up or slowing
        mid = [r for r in part if part[0][0] + 100 <= r[0] <= part[-1][0] - 100] or part
        far = sum(((b[1] - a_[1]) ** 2 + (b[2] - a_[2]) ** 2) ** 0.5 for a_, b in zip(mid, mid[1:]))
        span = (mid[-1][0] - mid[0][0]) / 1000 or 1e-9
        cycles = (mid[-1][9] - mid[0][9]) / (a.get("seconds") or 1)
        stride = a.get("stride")
        rows.append({"pose": pose, "seconds": round(seconds, 2), "speed": round(far / span, 2), "cycles_a_second": round(cycles / span, 2),
                     "metres_a_cycle": round(far / cycles, 2) if cycles > 0.2 else None, "stride": round(stride * got["scale"], 2) if stride else None,
                     "shown_a_second": round(len(part) / seconds, 1), "turned_over": sum(1 for p, q in zip(part, part[1:]) if p[7] != q[7] or p[8] != q[8])})
    return rows


def others(got):
    """Everyone else seen walking: who, the pose, how far they went for each cycle of their legs, and their card's stride."""
    rows = []
    for one in got.get("others", {}).values():
        parts = []
        for r in one["rows"]:
            if not parts or parts[-1][-1][3] != r[3] or r[0] - parts[-1][-1][0] > 200:
                parts.append([])
            parts[-1].append(r)
        for part in parts:
            if len(part) < 20:
                continue
            far = sum(((b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2) ** 0.5 for a, b in zip(part, part[1:]))
            cycles = (part[-1][4] - part[0][4]) / part[0][5]
            seconds = (part[-1][0] - part[0][0]) / 1000
            if far < 0.3 or cycles < 0.5:
                continue
            rows.append({"who": one["who"], "pose": part[0][3], "seconds": round(seconds, 2), "speed": round(far / seconds, 2), "cycles_a_second": round(cycles / seconds, 2),
                         "metres_a_cycle": round(far / cycles, 2), "stride": round(part[0][6] * one["scale"], 2)})
    return rows


def take(page, moves):
    """Record the page while the hands do `moves`: what the page wrote down, with the picture as base64 webm under "video"."""
    page.value(START)
    play(page, moves)
    return json.loads(page.value(STOP, wait=True))


def main():
    out = os.path.abspath(sys.argv[1])
    port, beat, moves, js, wait = opt("--port", 8094), opt("--beat", "pavilion"), opt("--moves", "-:0.5,w:2.5,-:0.8"), opt("--js", ""), opt("--wait", 1.0)
    page = Page("http://127.0.0.1:%d/" % port, gpu=True)
    try:
        page.size(*PHONE)
        page.open("#/resort" + ("" if beat == "pavilion" else "/" + beat))
        page.until("window.forgeResort && window.forgeResort.ready", 40)
        if js:
            print("JS", page.value(js, wait=True))
        time.sleep(wait)
        got = take(page, moves)
    finally:
        page.close()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    webm = out.rsplit(".", 1)[0] + ".webm"
    with open(webm, "wb") as f:
        f.write(base64.b64decode(got.pop("video")))
    # shown as on the phone: each picture pixel a whole number of screen pixels, at real speed
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", webm, "-vf", "fps=30,scale=iw*2:ih*2:flags=neighbor", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
    if "--close" in sys.argv:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", webm, "-vf", "fps=30,crop=iw*0.6:ih*0.3:iw*0.2:ih*0.5,scale=iw*3:ih*3:flags=neighbor", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", out.rsplit(".", 1)[0] + "-close.mp4"], check=True)
    os.remove(webm)
    rows = measure(got)
    for r in rows:
        print("STRETCH", json.dumps(r))
    for r in others(got):
        print("OTHER", json.dumps(r))
    log = opt("--log", "")
    if log:
        with open(log, "w") as f:
            json.dump({"moves": moves, "stretches": rows, "others": others(got), "walk": got["walk"], "scale": got["scale"], "log": got["log"]}, f)
    print("RECORDED", out, "%.1f s, %d steps" % ((got["log"][-1][0] - got["log"][0][0]) / 1000 if got["log"] else 0, len(got["log"])))


if __name__ == "__main__":
    main()
