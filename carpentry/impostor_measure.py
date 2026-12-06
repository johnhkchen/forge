"""Round five: dollhouse impostors, measured on the street. Free: a headless Chrome on the gallery (gpu), nothing paid.

    python3 carpentry/impostor_measure.py [--port 8076] [--rounds 5] [--level street]

For the baseline (the meshes), C (the meshes with compact toon sheets), A (every still piece a picture), B (the whole
still level one picture) and the hybrid (B out to Room, meshes from Close in), at every zoom preset and all four views:
  - triangles, draws and graphics-card memory, as the page counts them (cottage.js memory())
  - how different it looks from the meshes: the share of pixels that differ visibly (CIE Lab, dE 15, the efficiency
    harness's measure) and the share that differ at all. A and B are compared in their own page with the impostors
    switched off (the same toons, the same light); C against the baseline page, over the toons' pixels
  - frame time, fairly: the meshes and the impostors in turns in one page, `--rounds` rounds of 40 pictures each,
    the median of the rounds' medians; the load average before and after
  - mid-glide (a half turn, a zoom between presets), a one-pixel pan (shimmer), dusk, the roof cutaway
  - bytes fetched (the browser's own record), and the bake's time and sizes (cottage/impostors/<level>/manifest.json)
Writes evidence/efficiency/impostors/results.json and carpentry/shots/impostor-*.png.
"""
import base64
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
sys.path.insert(0, os.path.join(REPO, "scripts", "cottage"))
from test_walkabout import Page  # noqa: E402

PRESETS = [("board", 8), ("plan", 16), ("room", 24), ("close", 48), ("detail", 64), ("macro", 96)]
SHOTS = os.path.join(REPO, "carpentry", "shots")
OUT = os.path.join(REPO, "evidence", "efficiency", "impostors")
READY = "window.forgeCottage && window.forgeCottage.ready && window.forgeCottage.measured && !!document.querySelector('.cottage-page').rig"


def run(page, body):
    got = page.value("""(async () => { const c = document.querySelector('.cottage-page').cottage, M = await import('./cottage-impostor-measure.js');
      try { return JSON.stringify(await (async () => { %s })()); } catch (e) { return JSON.stringify({ error: String(e.stack || e) }); } })()""" % body, wait=True)
    out = json.loads(got)
    if isinstance(out, dict) and out.get("error"):
        raise SystemExit("MEASURE failed: %s" % out["error"])
    return out


def save(url, name):
    os.makedirs(SHOTS, exist_ok=True)
    path = os.path.join(SHOTS, name)
    with open(path, "wb") as f:
        f.write(base64.b64decode(url.split(",", 1)[1]))
    print("    shot %s" % os.path.relpath(path, REPO))


def load():
    return [round(x, 2) for x in os.getloadavg()]


def open_page(page, level, mode):
    page.open("#/cottage/%s%s" % (level, "~" + mode if mode else ""))
    page.until(READY, 120)
    page.tab.sock.settimeout(900)
    run(page, "c.set({ sim: false, live: false, keepClock: true }); return 1;")


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    port, level, rounds = opt("--port", "8076"), opt("--level", "street"), int(opt("--rounds", "5"))
    os.makedirs(OUT, exist_ok=True)
    manifest = json.load(open(os.path.join(REPO, "cottage", "impostors", level, "manifest.json")))
    results = {"level": level, "when": time.strftime("%Y-%m-%d %H:%M"), "presets": PRESETS, "load_start": load(), "variants": {}, "bake": manifest["bake"],
               "palette": {"colours": len(manifest["palette"]["colours"]), "facings": len(manifest["palette"]["normals"]), "counted": manifest.get("palette_counted"), "moved": manifest.get("palette_moved")}}
    page = Page("http://localhost:%s/" % port, gpu=True)
    page.size(390, 844, 3, True)
    try:
        # ---- the baseline: costs at each preset, the toons' pixels to set C against, what it fetched ----
        print("baseline")
        open_page(page, level, None)
        base = {"costs": {}, "fetched_open": run(page, "return M.fetched();")}
        toons = {}
        for name, z in PRESETS:
            base["costs"][name] = run(page, "M.place(c, { zoom: %d }); await M.ready(c); return M.costs(c);" % z)
        for name, z, dusk in [("plan", 16, 0.3), ("close", 48, 0.3), ("close", 48, 0.9), ("macro", 96, 0.3)]:
            toons[(name, dusk)] = run(page, "M.place(c, { zoom: %d, dusk: %s, focus: 'troll' }); await M.ready(c); const g = M.grab(c); return { b64: M.pixels64(g), w: g.w, h: g.h, mask: Array.from(M.toonMask(c)).join('') };" % (z, dusk))
        base["fetched_all"] = run(page, "return M.fetched();")
        results["variants"]["baseline"] = base

        # ---- C: the meshes, compact toon sheets ----
        print("compact")
        open_page(page, level, "compact")
        comp = {"costs": {}, "fetched_open": run(page, "return M.fetched();"), "toons": {}}
        for name, z in PRESETS:
            comp["costs"][name] = run(page, "M.place(c, { zoom: %d }); await M.ready(c); return M.costs(c);" % z)
        for (name, dusk), t in toons.items():
            got = run(page, """M.place(c, { zoom: %d, dusk: %s, focus: 'troll' }); await M.ready(c); const b = M.grab(c), a = M.fromPixels64(%s, %d, %d);
              const mask = Uint8Array.from(%s, (ch) => ch === '1' ? 1 : 0);
              return { toons: M.differ(a, b, { mask }), whole: M.differ(a, b), picture: %s ? M.sideBySide(a, b, { k: 3 }) : null };""" % (
                dict(PRESETS)[name], dusk, json.dumps(t["b64"]), t["w"], t["h"], json.dumps(t["mask"]), "true" if (name, dusk) == ("close", 0.3) else "false"))
            if got.get("picture"):
                save(got.pop("picture"), "impostor-figures-compact.png")
            comp["toons"]["%s@%s" % (name, dusk)] = got
            print("  toons %s dusk %s: %.2f%% of their pixels differ visibly (%.2f%% at all)" % (name, dusk, 100 * got["toons"]["visible"], 100 * got["toons"]["any"]))
        comp["fetched_all"] = run(page, "return M.fetched();")
        results["variants"]["compact"] = comp

        # ---- A, B and the hybrid: each against its own meshes ----
        for mode in ["pieces", "backdrop", "hybrid"]:
            print(mode)
            open_page(page, level, mode)
            v = {"fetched_open": run(page, "return M.fetched();"), "costs": {}, "diff": {}, "time": {}, "shimmer": {}, "load": {}}
            for name, z in PRESETS:
                v["costs"][name] = run(page, "M.place(c, { zoom: %d }); await M.ready(c); return M.costs(c);" % z)
                for view in range(4):
                    shot = view == 0 and name in ("board", "plan", "room", "close") and mode != "hybrid"
                    got = run(page, "return M.compare(c, { zoom: %d, view: %d }, { picture: %s, k: 2 });" % (z, view, "true" if shot else "false"))
                    if got.get("picture"):
                        save(got.pop("picture"), "impostor-%s-%s.png" % (mode, name))
                    got.pop("picture", None)
                    v["diff"]["%s/v%d" % (name, view)] = got
                d = [v["diff"]["%s/v%d" % (name, k)]["diff"]["visible"] for k in range(4)]
                print("  %-6s draws %s, triangles %s, %.1f MB; differs visibly %s" % (name, v["costs"][name]["calls"], v["costs"][name]["triangles"], v["costs"][name]["memory"]["total"], ", ".join("%.2f%%" % (100 * x) for x in d)))
            for label, extra, shot in [("dusk", "dusk: 0.9", "impostor-%s-dusk.png" % mode), ("roof", "peel: 'roof'", None), ("toon-close", "focus: 'troll'", None)]:
                zz = 48 if label == "toon-close" else 16
                got = run(page, "return M.compare(c, { zoom: %d, view: 0, %s }, { picture: %s, k: 2 });" % (zz, extra, "true" if shot and mode == "backdrop" else "false"))
                if got.get("picture"):
                    save(got.pop("picture"), shot)
                got.pop("picture", None)
                v["diff"][label] = got
                print("  %-10s differs visibly %.2f%% (at all %.2f%%), active %s" % (label, 100 * got["diff"]["visible"], 100 * got["diff"]["any"], got["active"]))
            mid = run(page, "return M.midGlide(c, { zoom: 16, view: 0 });")
            if mode == "backdrop":
                save(mid.pop("picture"), "impostor-midglide.png")
            mid.pop("picture", None)
            v["midglide"] = mid
            for name, z in [("plan", 16), ("close", 48)]:
                on = run(page, "return M.shimmer(c, { zoom: %d, view: 0 });" % z)
                off = run(page, "c.impostors.off = true; const r = await M.shimmer(c, { zoom: %d, view: 0 }); c.impostors.off = false; return r;" % z)
                v["shimmer"][name] = {"impostors": on, "meshes": off}
            for name, z in PRESETS:
                v["load"][name] = [load()]
                v["time"][name] = run(page, "return M.timeBoth(c, { zoom: %d, view: 0 }, { rounds: %d });" % (z, rounds))
                v["load"][name].append(load())
                print("  time %-6s meshes %.2f ms, impostors %.2f ms (load %s)" % (name, v["time"][name]["meshes_ms"], v["time"][name]["impostors_ms"], v["load"][name]))
            v["fetched_all"] = run(page, "return M.fetched();")
            results["variants"][mode] = v

        # ---- per piece (A): what each piece's triangles cost against its pictures ----
        open_page(page, level, None)
        results["spans"] = run(page, "return c.spans.map((s, i) => ({ i, id: s.id, batch: s.batch, triangles: s.batch === 'card' ? 2 : (s.i1 - s.i0) / 3, segments: s.batch === 'lines' ? (s.v1 - s.v0) / 2 : 0 }));")
    finally:
        page.close()
    results["load_end"] = load()
    with open(os.path.join(OUT, "results.json"), "w") as f:
        json.dump(results, f, indent=1)
    print("wrote %s" % os.path.relpath(os.path.join(OUT, "results.json"), REPO))


if __name__ == "__main__":
    main()
