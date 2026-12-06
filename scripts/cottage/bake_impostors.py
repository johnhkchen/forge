"""Bakes a level's impostors (carpentry round five): every still thing pictured from the game's fixed camera at each rest.
Free: a headless Chrome and the page's own shaders (gallery/cottage-impostors.js); nothing paid, no Blender.

    python3 scripts/cottage/bake_impostors.py LEVEL [--port 8076] [--zooms 8,12,16,24,48,64,96] [--views 0,1,2,3]
                                              [--kinds pieces,backdrop] [--count-to 48]

Writes cottage/impostors/LEVEL/:
  manifest.json                      the palettes (at most 255 colours, 256 facings), each view's distance range, and
                                     where every picture goes
  pieces/v<view>-<ppm>/page<n>.png   (A) every still piece on its own, packed on one atlas a view and zoom
  backdrop/v<view>-p<k>-<ppm>/<tx>_<ty>.png
                                     (B) the whole still level, a view, cutaway (k: the cutaways that differ) and zoom,
                                     in 256-pixel tiles; the empty ones are not written
A texel is 4 bytes: R the colour (0 nothing), G the facing, B and A the distance. Rows run bottom to top.

The palettes are made from the zooms up to --count-to (the closer zooms show nothing new: the paint pictures at 64 and 96
are the 32 and 48 ones doubled); anything a closer picture shows that was not counted goes to the nearest, and is counted
in the manifest's `missed`.
"""
import base64
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import Page  # noqa: E402

C = "document.querySelector('.cottage-page').cottage"


def call(page, body):
    """Run an async body with c (the cottage) and m (cottage-impostors.js) in scope; JSON back."""
    got = page.value("(async () => { const c = %s, m = await import('./cottage-impostors.js'); try { return JSON.stringify(await (async () => { %s })()); } catch (e) { return JSON.stringify({ error: String(e.stack || e) }); } })()" % (C, body), wait=True)
    out = json.loads(got)
    if isinstance(out, dict) and out.get("error"):
        raise SystemExit("BAKE failed: %s" % out["error"])
    return out


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    level = args[0]
    zooms = [int(v) for v in opt("--zooms", "8,12,16,24,48,64,96").split(",")]
    views = [int(v) for v in opt("--views", "0,1,2,3").split(",")]
    kinds = opt("--kinds", "pieces,backdrop").split(",")
    count_to = int(opt("--count-to", "48"))
    out = os.path.join(REPO, "cottage", "impostors", level)
    page = Page("http://localhost:%s/" % opt("--port", "8076"), gpu=True)
    began = time.time()
    try:
        page.size(390, 844, 3, True)
        page.open("#/cottage/%s" % level)
        page.until("window.forgeCottage && window.forgeCottage.ready && window.forgeCottage.measured", 120)
        page.tab.sock.settimeout(900)
        call(page, "c.set({ sim: false, keepClock: true }); return 1;")
        info = call(page, "return m.bakeBegin(c);")
        peels = {v: call(page, "return m.peelsAt(c, %d);" % v) for v in views}
        jobs = []
        for v in views:
            for z in zooms:
                if "pieces" in kinds:
                    jobs.append({"kind": "pieces", "view": v, "ppm": z})
                if "backdrop" in kinds:
                    for k, peel_list in enumerate(peels[v]):
                        jobs.append({"kind": "backdrop", "view": v, "ppm": z, "peel": peel_list[0], "k": k})
        t0 = time.time()
        for job in jobs:
            if job["ppm"] <= count_to:
                got = call(page, "return m.bakeCount(%s);" % json.dumps(job))
        print("COUNTED %d jobs in %.1f s: %s colours, %s facings" % (sum(1 for j in jobs if j["ppm"] <= count_to), time.time() - t0, got["colours"], got["normals"]))
        palette = call(page, "return m.bakePalette();")
        print("PALETTE %d colours (of %d), %d facings (of %d); moved to the nearest: %.2f%% of pixels' colours, %.2f%% of their facings" % (
            len(palette["colours"]), palette["counted"]["colours"], len(palette["normals"]), palette["counted"]["normals"],
            100 * palette["moved"]["colour_px"] / max(1, palette["moved"]["of_px"]), 100 * palette["moved"]["normal_px"] / max(1, palette["moved"]["of_px"])))
        if os.path.isdir(out):
            shutil.rmtree(out)
        os.makedirs(out)
        manifest = {"format": "forge-impostors/1", "level": level, "zooms": zooms, "views": views, "hybrid_to": 24,
                    "palette": {"colours": palette["colours"], "normals": palette["normals"]}, "palette_counted": palette["counted"], "palette_moved": palette["moved"],
                    "depth": {}, "peels": {v: peels[v] for v in views}, "pieces": {}, "backdrop": {}, "box": info, "bake": {}}
        t1 = time.time()
        for job in jobs:
            got = call(page, "return m.bakeJob(%s);" % json.dumps(job))
            meta = got["meta"]
            manifest["depth"][job["view"]] = meta["depth"]
            if job["kind"] == "pieces":
                folder = os.path.join(out, "pieces", "v%d-%d" % (job["view"], job["ppm"]))
                manifest["pieces"]["v%d/%d" % (job["view"], job["ppm"])] = meta
            else:
                folder = os.path.join(out, "backdrop", "v%d-p%d-%d" % (job["view"], job["k"], job["ppm"]))
                manifest["backdrop"]["v%d/p%d/%d" % (job["view"], job["k"], job["ppm"])] = meta
            os.makedirs(folder, exist_ok=True)
            for f in got["files"]:
                with open(os.path.join(folder, f["name"]), "wb") as fh:
                    fh.write(base64.b64decode(f["b64"]))
            print("  %-8s v%d %3d px/m%s: %6.2f MB on the card, %7.1f KB to fetch, %4d ms%s" % (job["kind"], job["view"], job["ppm"], (" p%d" % job["k"]) if job["kind"] == "backdrop" else "    ",
                  meta["bytes"] / 1e6, meta["png_bytes"] / 1e3, meta["ms"], ("  (%d px missed the palette)" % meta["missed"]) if meta["missed"] else ""))
        done = call(page, "return m.bakeEnd();")
        manifest["bake"] = {"count_s": round(t1 - t0, 1), "encode_s": round(time.time() - t1, 1), "total_s": round(time.time() - began, 1), "gpu_ms": round(done["ms"]), "renders": done["renders"]}
        with open(os.path.join(out, "manifest.json"), "w") as f:
            json.dump(manifest, f, separators=(",", ":"))
        print("BAKED %s: %d jobs, %d renders, in %.1f s (counting %.1f, picturing and encoding %.1f)" % (level, len(jobs), done["renders"], time.time() - began, t1 - t0, time.time() - t1))
    finally:
        page.close()


if __name__ == "__main__":
    main()
