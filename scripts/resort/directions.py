"""Which way round the visitor's card is shown, looked at three ways. Free: a headless Chrome and the page's own code.

    python3 scripts/resort/directions.py clips OUT_DIR [--port 8098] [--tag after]
        the live game at 390 by 844, real keys: running away from the eye, across both ways, towards it, and round in
        a circle (an octagon of keys, twice). Each is OUT_DIR/<tag>-<move>.mp4 and a log of what card was shown.
    python3 scripts/resort/directions.py sweep OUT_DIR [--port 8098] [--tag after]
        the flicker check: the visitor (running on the spot) is turned slowly all the way round twice, with a small
        quick wobble on top of the turn, the eye held still. Counts how often the picture changes against how many
        direction boundaries the turn really crosses, and how soon a change is ever undone.
    python3 scripts/resort/directions.py strips OUT_DIR [--cards DIR] [--who visitor]
        a contact strip for each pose: a row for every direction round the figure (front, front-right, right,
        back-right, back, back-left, left, front-left), mirrored rows as the game mirrors them (half a cycle on).

For the round that gave the visitor eight directions (resort/NOTES.md).
"""
import base64
import json
import math
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import Page  # noqa: E402
import record  # noqa: E402
import preview_cards as pc  # noqa: E402

PHONE = (390, 844, 3, True)

# what was shown, every step: the angle of the picture (0 the front, + the figure's right, degrees), the angle it
# should be (the figure's facing against the eye), the pose, the frame, how wide the paper is
SHOWN = """(c, eye) => {
  const rel = Math.atan2(Math.sin(c.facing - Math.atan2(eye.x - c.pos.x, eye.z - c.pos.z)), Math.cos(c.facing - Math.atan2(eye.x - c.pos.x, eye.z - c.pos.z)));
  let at;
  if (c.shown) at = c.shown.a;   // the cards that know many directions
  else { const q = (c.sheet.meta.quarter_deg || 35) * Math.PI / 180; at = (c.back ? Math.PI - q : q) * (c.turn < 0 ? -1 : 1); }
  return [+(at * 180 / Math.PI).toFixed(1), +(rel * 180 / Math.PI).toFixed(1), c.anim, c.frame(0)[1], +Math.abs(c.turn).toFixed(2)];
}"""

START = """(() => {
  const g = window.forgeResort.game, canvas = document.querySelector("canvas.resort-view");
  const rec = { log: [], chunks: [], began: performance.now() }, shown = %s;
  if (%s) { const stream = canvas.captureStream(); rec.recorder = new MediaRecorder(stream, { mimeType: "video/webm;codecs=vp8", videoBitsPerSecond: 6000000 });
    rec.recorder.ondataavailable = (e) => { if (e.data.size) rec.chunks.push(e.data); }; rec.recorder.start(); }
  const advance = g.advance.bind(g);
  g.advance = (dt) => {
    if (rec.before) rec.before(dt, g);
    advance(dt);
    const you = g.place && g.place.you;
    if (!you) return;
    const m = you.mover;
    rec.log.push([+(performance.now() - rec.began).toFixed(1), +m.pos.x.toFixed(3), +m.pos.z.toFixed(3), +m.speed.toFixed(3), ...shown(you.card, g.stage.camera.position)]);
  };
  window.__dirs = rec;
  return canvas.width + "x" + canvas.height;
})()"""

STOP = """new Promise((done) => {
  const rec = window.__dirs, g = window.forgeResort.game;
  delete g.advance;
  const out = (video) => done(JSON.stringify({ video, log: rec.log, meta: { views: g.place.you.card.sheet.meta.view_deg || null } }));
  if (!rec.recorder) return out(null);
  rec.recorder.onstop = () => { const r = new FileReader(); r.onload = () => out(r.result.split(",")[1]); r.readAsDataURL(new Blob(rec.chunks, { type: "video/webm" })); };
  rec.recorder.stop();
})"""

# the eye held where it starts (it does not swing round behind), so what is seen is the visitor's own turning
STILL = "(() => { const g = window.forgeResort.game; g.rig.follow = 0; return 'still'; })()"
OCTAGON = ",".join("%s:0.42" % k for k in ["w", "wd", "d", "sd", "s", "sa", "a", "wa"] * 2)
CLIPS = [  # name, moves, eye held still
    ("away", "-:0.4,w:2.2,-:0.6", True),
    ("across-right", "-:0.4,d:2.2,-:0.6", True),
    ("across-left", "-:0.4,a:2.2,-:0.6", True),
    ("towards", "-:0.4,s:1.9,-:0.6", True),
    ("circle", "-:0.4," + OCTAGON + ",-:0.6", True),
    ("circle-eye-follows", "-:0.4,wd:4.0,-:0.6", False),
]


def opt(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def changes(log):
    """Where the shown picture changed: [(ms, from, to)]; and how many were undone within 0.3 s (flicker)."""
    out = [(b[0], a[4], b[4]) for a, b in zip(log, log[1:]) if a[4] != b[4]]
    undone = sum(1 for p, q in zip(out, out[1:]) if q[2] == p[1] and q[0] - p[0] < 300)
    return out, undone


def summary(log):
    """How long each direction was shown while running, and how far the picture was from the true angle."""
    seen, err, n = {}, 0.0, 0
    for a, b in zip(log, log[1:]):
        seen[a[4]] = seen.get(a[4], 0) + (b[0] - a[0]) / 1000
        if a[6] in ("run", "walk"):
            err += abs((a[4] - a[5] + 180) % 360 - 180); n += 1
    ch, undone = changes(log)
    return {"shown_s": {str(k): round(v, 2) for k, v in sorted(seen.items())}, "changes": len(ch), "undone_within_0.3s": undone,
            "mean_off_deg_while_moving": round(err / n, 1) if n else None}


def start(port):
    page = Page("http://127.0.0.1:%d/" % port, gpu=True)
    page.size(*PHONE)
    return page


def ready(page):
    page.open("#/resort")
    page.until("window.forgeResort && window.forgeResort.ready && window.forgeResort.beat === 'pavilion'", 60)
    time.sleep(1.0)


def clips(out, port, tag):
    page = start(port)
    report = {}
    try:
        for name, moves, still in CLIPS:
            ready(page)
            if still:
                page.value(STILL)
            page.value(START % (SHOWN, "true"))
            record.play(page, moves)
            got = json.loads(page.value(STOP, wait=True))
            webm = os.path.join(out, "%s-%s.webm" % (tag, name))
            with open(webm, "wb") as f:
                f.write(base64.b64decode(got["video"]))
            mp4 = webm[:-5] + ".mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", webm, "-vf", "fps=30,scale=iw*2:ih*2:flags=neighbor", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4], check=True)
            os.remove(webm)
            report[name] = summary(got["log"])
            json.dump({"moves": moves, "eye_still": still, "columns": ["ms", "x", "z", "speed", "shown_deg", "true_deg", "pose", "frame", "paper_width"], "log": got["log"]},
                      open(os.path.join(out, "%s-%s.json" % (tag, name)), "w"))
            print("CLIP %-20s %s" % (name, json.dumps(report[name])), flush=True)
    finally:
        page.close()
    json.dump(report, open(os.path.join(out, "%s-clips.json" % tag), "w"), indent=1)


SWEEP = """(() => {
  const rec = window.__dirs, t0 = performance.now() / 1000;
  rec.before = (dt, g) => {
    const you = g.place.you, m = you.mover, t = performance.now() / 1000 - t0;
    m.locked = true; you.card.anim = "run"; you.card.rate = 1;
    // twice round in %d seconds (eye at yaw 0, so facing pi is straight away), with a wobble of 4 degrees, three times a second
    m.facing = Math.PI + (t / %d) * Math.PI * 4 + (4 * Math.PI / 180) * Math.sin(t * Math.PI * 2 * 3);
  };
})()"""


def sweep(out, port, tag, seconds=24):
    page = start(port)
    try:
        ready(page)
        page.value(STILL)
        page.value(START % (SHOWN, "false"))
        page.value(SWEEP % (seconds, seconds))
        time.sleep(seconds + 0.3)
        got = json.loads(page.value(STOP, wait=True))
    finally:
        page.close()
    log = [r for r in got["log"]]
    ch, undone = changes(log)
    shown = sorted({r[4] for r in log})
    # boundaries the true angle really crosses: halfway between neighbouring directions, without the wobble
    bounds = [((a + b) / 2) for a, b in zip(shown, shown[1:] + [shown[0] + 360])]
    gaps = [q[0] - p[0] for p, q in zip(ch, ch[1:])]
    result = {"seconds": seconds, "turns": 2, "wobble_deg": 4, "directions_seen": shown, "boundaries_a_turn": len(bounds), "changes": len(ch),
              "expected_changes": 2 * len(bounds), "undone_within_0.3s": undone, "shortest_ms_between_changes": round(min(gaps)) if gaps else None}
    json.dump({"result": result, "columns": ["ms", "x", "z", "speed", "shown_deg", "true_deg", "pose", "frame", "paper_width"], "log": log},
              open(os.path.join(out, "%s-sweep.json" % tag), "w"))
    print("SWEEP", json.dumps(result))
    return result


def flip(img):
    """A row of frames, left for right."""
    w, h, rgb = img
    return w, h, b"".join(b"".join(rgb[(j * w + i) * 3:(j * w + i) * 3 + 3] for i in range(w - 1, -1, -1)) for j in range(h))


def strips(out, cards, who):
    meta, _ = pc.load(cards, who)
    degs = meta.get("view_deg") or [meta.get("quarter_deg", 35), 180 - meta.get("quarter_deg", 35)]
    # every direction round the figure: (angle, view, mirrored)
    round_ = sorted([(d, v, False) for v, d in enumerate(degs)] + [(-d, v, True) for v, d in enumerate(degs) if d % 180], key=lambda r: (r[0] % 360))
    made = []
    for anim in meta["anims"]:
        a = meta["anims"][anim]
        rows = []
        for deg, view, mirrored in round_:
            n = a["frames"]
            # mirrored: half a cycle on (the game does the same, so the same foot is forward), then read right to left
            only = [((n - 1 - k) + (n >> 1 if a.get("stride") else 0)) % n for k in range(n)] if mirrored else None
            row = pc.strip(cards, who, anim, view, only=only)
            rows.append(flip(row) if mirrored else row)
        path = os.path.join(out, "%s-%s-directions.png" % (who, anim))
        pc.save(pc.stack(rows), path, 2)
        made.append(path)
        print("STRIP", path, "rows:", " ".join("%+d%s" % (d, "m" if m else "") for d, _, m in round_))
    sheet = os.path.join(out, "%s-sheet.png" % who)
    raw = pc.load(cards, who)[1]
    w, h = meta["sheet"]
    pal = pc.colours(meta)
    pc.save((w, h, b"".join(pal[i] for i in raw)), sheet)
    print("SHEET", sheet, "%d by %d" % (w, h))
    return made


def main():
    what, out = sys.argv[1], os.path.abspath(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    if what == "clips":
        clips(out, opt("--port", 8098), opt("--tag", "after"))
    elif what == "sweep":
        sweep(out, opt("--port", 8098), opt("--tag", "after"))
    elif what == "strips":
        strips(out, opt("--cards", os.path.join(REPO, "resort", "cards")), opt("--who", "visitor"))


if __name__ == "__main__":
    main()
