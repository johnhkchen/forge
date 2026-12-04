"""Round four's plank questions, measured on the boardwalk line-up (cottage/levels/street-walks-pieces.json). Free.

    python3 carpentry/street_measure.py [--port 8075]        # -> evidence/efficiency/street-planks/planks.json, planks.md, pictures

Question 2, moire: a long run of parallel plank seams at 8 to 16 pixels a metre is the classic aliasing case. For each
deck (a board a plank with real 12 mm gaps; one board with every seam painted at its true 12 mm; one board planked in
paint with the round-four rule; one plain board) at each zoom the camera rests at, and at the in-between sizes a zoom
glides through (16 to 24 in half pixels), the deck's middle (3 m of it, 1.2 m across) is drawn and every row of it read:

  shown       of the seams that are there (one every 0.15 m), the share that show as a dark run on the row
  spacing_cv  how uneven the gaps between the seams that show are, along the row (0: as even as a ruler; a moire
              beats, so its gaps go 2, 2, 5, 2, 7)
  flicker     across the glide's steps, how far `shown` jumps from one half-pixel step to the next (mean of the jumps):
              what the eye sees as shimmer while the zoom moves
  crawl       the camera moved one game pixel: the share of the deck's pixels that change beyond moving with it

A dark run is a pixel under 65% of its row's median brightness (a seam or a gap; the shade under the deck shows
through a gap). Also writes a picture of each deck at each rest zoom, blown up, side by side (moire.png).
"""
import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
sys.path.insert(0, os.path.join(REPO, "scripts", "cottage"))
from test_walkabout import Page, PHONE  # noqa: E402
from test_cottage import SET  # noqa: E402

OUT = os.path.join(REPO, "evidence", "efficiency", "street-planks")
DECKS = ["bw-boards-20", "bw-naive-20", "bw-seams-20", "bw-flat-20"]
REST = [8, 12, 16, 24, 32, 48]
GLIDE = [16 + 0.5 * k for k in range(17)]

JS = r"""
(async () => {
  const c = document.querySelector('.cottage-page').cottage, gl = c.renderer.getContext();
  const ask = %s;
  c.state.live = false; c.state.sim = false; c.clock = 100; c.state.dusk = 0.2; c.setDisplay('off'); c.cam = {};
  const pos = c.wood.geometry.attributes.position.array, out = { rest: {}, glide: {}, pictures: {} };
  const boxOf = (id) => { const s = c.spans.find((x) => x.id === id); let mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
    for (let v = s.v0; v < s.v1; v++) for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], pos[v * 3 + k]); mx[k] = Math.max(mx[k], pos[v * 3 + k]); } return [mn, mx]; };
  const size = (w, h) => { c.size = [w, h]; c.renderer.setSize(w, h, false); };
  const shoot = (id, ppm, dx = 0) => {
    const [mn, mx] = boxOf(id), mid = [(mn[0] + mx[0]) / 2, 0.5, (mn[2] + mx[2]) / 2];
    // the middle 3 m of the run, its walk's middle 1.2 m across: no ends, no edges, no fascia
    const quad = [[mid[0] - 1.5, 0.5, mid[2] - 0.6], [mid[0] + 1.5, 0.5, mid[2] - 0.6], [mid[0] + 1.5, 0.5, mid[2] + 0.6], [mid[0] - 1.5, 0.5, mid[2] + 0.6]];
    const W = Math.ceil(9 * ppm) + 8, H = Math.ceil(5 * ppm) + 8;
    size(W, H);
    const { right } = c.viewAt(0);
    Object.assign(c.state, { focus: 'free', free: [mid[0] + right.x * dx / ppm, 0.5, mid[2] + right.z * dx / ppm], zoom: ppm, view: 0, pan: [0, 0], peel: 'ground' });
    c.draw();
    const px = new Uint8Array(W * H * 4); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px);
    const scr = quad.map((p) => { const v = new c.camera.position.constructor(...p).project(c.camera); return [(v.x * 0.5 + 0.5) * W, (v.y * 0.5 + 0.5) * H]; });
    const inside = (x, y) => { let s = 0; for (let i = 0; i < 4; i++) { const [ax, ay] = scr[i], [bx, by] = scr[(i + 1) %% 4]; const cr = (bx - ax) * (y - ay) - (by - ay) * (x - ax); if (cr > 0) s++; else if (cr < 0) s--; } return Math.abs(s) === 4; };
    return { px, W, H, inside, scr };
  };
  const rows = (g, ppm) => {
    let seams = 0, expected = 0, gaps = [];
    for (let y = 0; y < g.H; y++) {
      const lum = [], xs = [];
      for (let x = 0; x < g.W; x++) { if (!g.inside(x + 0.5, y + 0.5)) continue; const i = (y * g.W + x) * 4; lum.push(0.2126 * g.px[i] + 0.7152 * g.px[i + 1] + 0.0722 * g.px[i + 2]); xs.push(x); }
      if (lum.length < 12) continue;
      const med = [...lum].sort((a, b) => a - b)[lum.length >> 1];
      let starts = [], inRun = false;
      lum.forEach((l, k) => { const dark = l < 0.65 * med; if (dark && !inRun) starts.push(xs[k]); inRun = dark; });
      seams += starts.length;
      expected += lum.length / (1.41421356 * ppm) / 0.15;
      for (let k = 1; k < starts.length; k++) gaps.push(starts[k] - starts[k - 1]);
    }
    const mean = gaps.reduce((a, b) => a + b, 0) / Math.max(1, gaps.length);
    const sd = Math.sqrt(gaps.reduce((a, b) => a + (b - mean) ** 2, 0) / Math.max(1, gaps.length));
    return { shown: +(seams / Math.max(1, expected)).toFixed(3), spacing_px: +mean.toFixed(2), spacing_cv: +(gaps.length ? sd / mean : 0).toFixed(3) };
  };
  for (const id of ask.decks) {
    out.rest[id] = {}; out.glide[id] = {}; out.pictures[id] = {};
    for (const ppm of ask.rest) {
      const a = shoot(id, ppm), r = rows(a, ppm);
      // crawl: the camera a game pixel to the right; what was at x is at x - 1
      const b = shoot(id, ppm, 1); let mask = 0, moved = 0;
      for (let y = 0; y < a.H; y++) for (let x = 1; x < a.W - 1; x++) { if (!a.inside(x + 0.5, y + 0.5)) continue; mask++; const i = (y * a.W + x) * 4, j = (y * a.W + x - 1) * 4;
        if (Math.abs(a.px[i] - b.px[j]) + Math.abs(a.px[i + 1] - b.px[j + 1]) + Math.abs(a.px[i + 2] - b.px[j + 2]) > 24) moved++; }
      r.crawl = +(moved / Math.max(1, mask)).toFixed(4);
      out.rest[id][ppm] = r;
      // a picture: the crop, flipped right way up
      // a picture: the measured patch (the deck's middle, 3 m by 1.2 m of it), flipped right way up, outside it greyed
      const xs = a.scr.map((p) => p[0]), ys = a.scr.map((p) => p[1]);
      const x0 = Math.max(0, Math.floor(Math.min(...xs))), x1 = Math.min(a.W, Math.ceil(Math.max(...xs))), y0 = Math.max(0, Math.floor(Math.min(...ys))), y1 = Math.min(a.H, Math.ceil(Math.max(...ys)));
      const pw = x1 - x0, ph = y1 - y0;
      const cv = document.createElement('canvas'); cv.width = pw; cv.height = ph; const cx = cv.getContext('2d'), im = cx.createImageData(pw, ph);
      for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const i = (y * a.W + x) * 4, o = ((y1 - 1 - y) * pw + (x - x0)) * 4, on = a.inside(x + 0.5, y + 0.5);
        for (let k = 0; k < 3; k++) im.data[o + k] = on ? a.px[i + k] : 90; im.data[o + 3] = 255; }
      cx.putImageData(im, 0, 0); out.pictures[id][ppm] = cv.toDataURL('image/png');
    }
    for (const ppm of ask.glide) out.glide[id][ppm] = rows(shoot(id, ppm), ppm);
    await new Promise((r) => setTimeout(r, 0));
  }
  window.__planks = JSON.stringify(out);
})().catch((e) => { window.__planks = JSON.stringify({ error: String(e.stack || e) }); }); 1
"""


def main():
    args = sys.argv[1:]
    port = args[args.index("--port") + 1] if "--port" in args else "8075"
    os.makedirs(OUT, exist_ok=True)
    page = Page("http://localhost:%s/" % port, gpu=True)
    try:
        page.size(*PHONE)
        page.open("#/cottage/street-walks-pieces")
        page.until(SET, 120)
        page.value("window.__planks = null; " + JS % json.dumps({"decks": DECKS, "rest": REST, "glide": GLIDE}))
        got = json.loads(page.until("window.__planks", 900))
    finally:
        page.close()
    if got.get("error"):
        raise SystemExit("the page threw: " + got["error"])
    pics = got.pop("pictures")
    # the pictures: each deck a row, each rest zoom a column, blown up to the same size
    import subprocess
    tmp = []
    for d in DECKS:
        for ppm in REST:
            path = os.path.join(OUT, "%s-%d.png" % (d, ppm))
            open(path, "wb").write(base64.b64decode(pics[d][str(ppm)].split(",", 1)[1]))
            tmp.append(path)
    rows = []
    for d in DECKS:
        ins = []
        for ppm in REST:
            ins += ["-i", os.path.join(OUT, "%s-%d.png" % (d, ppm))]
        # each blown up a whole number of times to about 96 high, then padded to one size
        hs = {ppm: int.from_bytes(open(os.path.join(OUT, "%s-%d.png" % (d, ppm)), "rb").read()[20:24], "big") for ppm in REST}
        scaled = ";".join("[%d]scale=iw*%d:ih*%d:flags=neighbor,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:color=0x5a5a5a[s%d]" % (k, max(1, round(96 / hs[p])), max(1, round(96 / hs[p])), 330, 150, k) for k, p in enumerate(REST))
        row = os.path.join(OUT, "row-%s.png" % d)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + ins + ["-filter_complex", scaled + ";" + "".join("[s%d]" % k for k in range(len(REST))) + "hstack=inputs=%d" % len(REST), row], check=True)
        rows.append(row)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + [a for r in rows for a in ("-i", r)] + ["-filter_complex", "".join("[%d]" % k for k in range(len(rows))) + "vstack=inputs=%d" % len(rows), os.path.join(OUT, "moire.png")], check=True)
    for p in rows:
        os.remove(p)
    # flicker: the mean jump of `shown` between neighbouring glide steps
    for d in DECKS:
        g = [got["glide"][d][k] for k in sorted(got["glide"][d], key=float)]
        jumps = [abs(b["shown"] - a["shown"]) for a, b in zip(g, g[1:])]
        got.setdefault("flicker", {})[d] = {"mean_jump": round(sum(jumps) / len(jumps), 3), "max_jump": round(max(jumps), 3),
                                            "shown_range": [min(x["shown"] for x in g), max(x["shown"] for x in g)], "cv_mean": round(sum(x["spacing_cv"] for x in g) / len(g), 3)}
    json.dump(got, open(os.path.join(OUT, "planks.json"), "w"), indent=1)
    lines = ["# The boardwalk's planks: moire and shimmer (round four)", "", "From `carpentry/street_measure.py`. Seams are one every 0.15 m. `shown`: the share of them that show on a row; `cv`: how uneven the gaps between them are; `crawl`: the camera moved one game pixel.", "",
             "| Deck | " + " | ".join("%d px/m: shown, cv, crawl" % p for p in REST) + " |", "|---|" + "---|" * len(REST)]
    for d in DECKS:
        lines.append("| %s | %s |" % (d, " | ".join("%.2f, %.2f, %.3f" % (got["rest"][d][str(p)]["shown"], got["rest"][d][str(p)]["spacing_cv"], got["rest"][d][str(p)]["crawl"]) for p in REST)))
    lines += ["", "The zoom gliding from 16 to 24 px/m in half pixels: how far `shown` jumps from step to step (the shimmer while it moves), and the mean cv.", "",
              "| Deck | mean jump | largest jump | shown, least to most | mean cv |", "|---|---|---|---|---|"]
    for d in DECKS:
        f = got["flicker"][d]
        lines.append("| %s | %.3f | %.3f | %.2f to %.2f | %.2f |" % (d, f["mean_jump"], f["max_jump"], f["shown_range"][0], f["shown_range"][1], f["cv_mean"]))
    open(os.path.join(OUT, "planks.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("  -> %s" % os.path.relpath(OUT, REPO))


if __name__ == "__main__":
    main()
