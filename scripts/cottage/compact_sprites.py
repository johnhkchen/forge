"""Makes a lit toon's sprite sheet compact (carpentry round five, part C). Free: a headless Chrome and the page's own code.

    python3 scripts/cottage/compact_sprites.py NAME [NAME ...] [--port 8076]

NAME is a sheet in cottage/sprites/ (NAME.png and NAME.json, a lit packed sheet: 4 bytes a pixel, every size on one
picture). Writes cottage/sprites/compact/NAME/<ppm>.png (one picture a size, as wide as its frames: 2 bytes a pixel, the
colour and which of 512 facings) and cottage/sprites/compact/NAME.json (the sheet's meta, with `compact`: each size's
picture, and the 512 facings). gallery/cottage-impostors.js compactFigure does the work; the page draws them with
gallery/cottage-sprites.js's Walker, keeping only the size drawn and the sizes either side of it on the graphics card.
"""
import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import Page  # noqa: E402


def main():
    args = sys.argv[1:]
    port = args[args.index("--port") + 1] if "--port" in args else "8076"
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--port")]
    page = Page("http://localhost:%s/" % port, gpu=True)
    try:
        page.open("#/")
        page.until("document.readyState === 'complete'", 30)
        page.tab.sock.settimeout(300)
        for name in names:
            got = json.loads(page.value("""(async () => { try {
              const m = await import('./cottage-impostors.js');
              const meta = await fetch('cottage/sprites/%s.json').then((r) => r.json());
              const image = await new Promise((done, fail) => { const im = new Image(); im.onload = () => done(im); im.onerror = fail; im.src = 'cottage/sprites/%s.png'; });
              const out = await m.compactFigure(image, meta);
              return JSON.stringify({ meta, ...out });
            } catch (e) { return JSON.stringify({ error: String(e.stack || e) }); } })()""" % (name, name), wait=True))
            if got.get("error"):
                raise SystemExit("COMPACT failed: %s" % got["error"])
            folder = os.path.join(REPO, "cottage", "sprites", "compact", name)
            os.makedirs(folder, exist_ok=True)
            for f in got["files"]:
                with open(os.path.join(folder, "%d.png" % f["ppm"]), "wb") as fh:
                    fh.write(base64.b64decode(f["b64"]))
            meta = dict(got["meta"], compact=got["compact"])
            with open(os.path.join(REPO, "cottage", "sprites", "compact", name + ".json"), "w") as fh:
                json.dump(meta, fh, indent=1)
            c = got["compact"]
            was = meta["sheet"][0] * meta["sheet"][1] * 4
            now = sum(s["bytes"] for s in c["sizes"].values())
            print("COMPACT %s: %.2f MB on the card (every size) against %.2f MB; %s; to fetch %.0f KB against %.0f KB; %d facings to 512 (mean error %.3f)" % (
                name, now / 1e6, was / 1e6, ", ".join("%s: %.2f MB" % (k, v["bytes"] / 1e6) for k, v in sorted(c["sizes"].items(), key=lambda kv: -int(kv[0]))),
                sum(s["png_bytes"] for s in c["sizes"].values()) / 1e3, meta.get("png_bytes", 0) / 1e3, c["facings_before"], c["mean_facing_error"]))
    finally:
        page.close()


if __name__ == "__main__":
    main()
