"""Round five's tables, from evidence/efficiency/impostors/results.json and cottage/impostors/<level>/manifest.json.

    python3 carpentry/impostor_report.py [--level street]

Prints markdown (and writes evidence/efficiency/impostors/tables.md).
"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def main():
    level = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "street"
    R = json.load(open(os.path.join(REPO, "evidence", "efficiency", "impostors", "results.json")))
    M = json.load(open(os.path.join(REPO, "cottage", "impostors", level, "manifest.json")))
    V = R["variants"]
    presets = [p[0] for p in R["presets"]]
    ppm = dict((p[0], p[1]) for p in R["presets"])
    out = []
    w = out.append

    w("## The numbers at each zoom (view 0; difference: the worst of the four views)\n")
    w("| Zoom | Way | draws | triangles | memory MB (impostors, toons) | memory MB if the meshes went | differs visibly (at all) | frame ms: meshes, impostors |")
    w("|---|---|---|---|---|---|---|---|")
    for p in presets:
        for name in ["baseline", "compact", "pieces", "backdrop", "hybrid"]:
            v = V[name]
            c = v["costs"][p]
            m = c["memory"]
            toons = sum(s["mb"] for s in c["sprites"])
            drop = "-"
            if name in ("pieces", "backdrop", "hybrid") and c["active"]:
                gone = sum(c["meshes"][k] for k in ("still", "wood", "ropes", "sheet", "wood_pictures", "cards"))
                if name != "pieces":
                    gone += c["meshes"]["world"] + c["meshes"]["shadows"]
                drop = "%.1f" % (m["total"] - gone)
            diff = "-"
            if name in ("pieces", "backdrop", "hybrid"):
                ds = [v["diff"]["%s/v%d" % (p, k)]["diff"] for k in range(4)]
                worst = max(ds, key=lambda d: d["visible"])
                diff = "%.2f%% (%.1f%%)" % (100 * worst["visible"], 100 * max(d["any"] for d in ds))
            t = v.get("time", {}).get(p)
            times = "%.1f, %.1f" % (t["meshes_ms"], t["impostors_ms"]) if t else "-"
            w("| %s (%d) | %s | %d | %s | %.1f (%.1f, %.1f) | %s | %s | %s |" % (p.title(), ppm[p], name, c["calls"], format(c["triangles"], ","), m["total"], m.get("impostors", 0), toons, drop, diff, times))

    w("\n## What the bake made (a view; B: one cutaway)\n")
    w("| Zoom | A atlas: MB on the card, KB to fetch, share of texels used | B, all tiles: MB if all were held, KB to fetch | B tiles |")
    w("|---|---|---|---|")
    for z in M["zooms"]:
        a = [M["pieces"]["v%d/%d" % (v, z)] for v in M["views"]]
        b = [M["backdrop"]["v%d/p1/%d" % (v, z)] for v in M["views"]]
        w("| %d | %.2f, %.0f, %.0f%% | %.2f, %.0f | %d |" % (z, sum(x["bytes"] for x in a) / len(a) / 1e6, sum(x["png_bytes"] for x in a) / len(a) / 1e3, 100 * sum(x["used_texels"] for x in a) / sum(x["texels"] for x in a),
                                               sum(x["bytes"] for x in b) / len(b) / 1e6, sum(x["png_bytes"] for x in b) / len(b) / 1e3, sum(len(x["tiles"]) for x in b) / len(b)))
    tot = lambda kind, zs: sum(x["png_bytes"] for k, x in M[kind].items() if int(k.split("/")[-1]) in zs) / 1e6
    w("\nOn disk: A %.1f MB, B %.1f MB in all; out to Room (8-24) A %.1f MB, B %.1f MB. Bake: %s s (counting %s s, picturing and encoding %s s), %d renders. Palette %d colours, %d facings (of %s facings counted; %.2f%% of pixels moved to a near facing)." % (
        tot("pieces", M["zooms"]), tot("backdrop", M["zooms"]), tot("pieces", [8, 12, 16, 24]), tot("backdrop", [8, 12, 16, 24]),
        R["bake"]["total_s"], R["bake"]["count_s"], R["bake"]["encode_s"], R["bake"]["renders"], R["palette"]["colours"], R["palette"]["facings"], format(R["palette"]["counted"]["normals"], ","), 100 * R["palette"]["moved"]["normal_px"] / R["palette"]["moved"]["of_px"]))

    w("\n## Bytes fetched (KB, over the wire)\n")
    w("| Way | at open | after every zoom and view | of it: impostors, toon sheets, meshes |")
    w("|---|---|---|---|")
    for name in ["baseline", "compact", "pieces", "backdrop", "hybrid"]:
        f0, f1 = V[name]["fetched_open"], V[name]["fetched_all"]
        w("| %s | %.0f | %.0f | %.0f, %.0f, %.0f |" % (name, f0["total"], f1["total"], f1["impostors"], f1["sprites"], f1["meshes"]))

    w("\n## Elsewhere (Plan, view 0)\n")
    w("| Way | dusk (0.9) | roofs on | the troll at Close | mid-turn: draws, impostors on? | mid-zoom | one-pixel pan, Plan: meshes, impostors | Close |")
    w("|---|---|---|---|---|---|---|---|")
    for name in ["pieces", "backdrop", "hybrid"]:
        v = V[name]
        g = lambda k: "%.2f%% (%.1f%%)" % (100 * v["diff"][k]["diff"]["visible"], 100 * v["diff"][k]["diff"]["any"])
        mg = v["midglide"]
        sh = lambda z: "%.3f%%, %.3f%%" % (100 * v["shimmer"][z]["meshes"]["any"], 100 * v["shimmer"][z]["impostors"]["any"])
        w("| %s | %s | %s | %s | %d, %s | %d, %s | %s | %s |" % (name, g("dusk"), g("roof"), g("toon-close"), mg["turn"]["calls"], mg["turn"]["active"], mg["zoom"]["calls"], mg["zoom"]["active"], sh("plan"), sh("close")))

    w("\n## C: the toons' sheets\n")
    w("| Toon | sheet now MB | compact, every size MB | compact, by size MB | KB to fetch: now, compact |")
    w("|---|---|---|---|---|")
    for name in ["troll", "pirate-deckhand", "lizardkin"]:
        cm = json.load(open(os.path.join(REPO, "cottage", "sprites", "compact", name + ".json")))
        sz = cm["compact"]["sizes"]
        w("| %s | %.2f | %.2f | %s | %.0f, %.0f |" % (name, cm["sheet"][0] * cm["sheet"][1] * 4 / 1e6, sum(s["bytes"] for s in sz.values()) / 1e6,
                                                ", ".join("%s: %.2f" % (k, sz[k]["bytes"] / 1e6) for k in sorted(sz, key=int, reverse=True)), cm["png_bytes"] / 1e3, sum(s["png_bytes"] for s in sz.values()) / 1e3))
    w("\nThe three toons' sheets on the card, at each zoom: " + ", ".join("%s %.2f MB (baseline %.2f)" % (p, sum(s["mb"] for s in V["compact"]["costs"][p]["sprites"]), sum(s["mb"] for s in V["baseline"]["costs"][p]["sprites"])) for p in presets) + ".")
    w("\nHow different the compact toons look (share of the toons' own pixels): " + ", ".join("%s %.1f%% visibly (%.0f%% at all)" % (k, 100 * x["toons"]["visible"], 100 * x["toons"]["any"]) for k, x in V["compact"]["toons"].items()) + ".")

    # per piece: A's pictures against the piece's triangles
    spans = {s["i"]: s for s in R["spans"]}
    texels = defaultdict(lambda: defaultdict(int))
    for k, job in M["pieces"].items():
        z = int(k.split("/")[1])
        for r in job["rects"]:
            texels[r[8]][z] += r[2] * r[3]
    w("\n## A, piece by piece: its triangles against its picture (one view: KB on the card)\n")
    w("| Piece | triangles | Plan (16) KB | Room (24) KB | Close (48) KB | triangles per KB (the first zoom it is drawn at) |")
    w("|---|---|---|---|---|---|")
    rows = []
    for i, t in texels.items():
        s = spans.get(i)
        if not s:
            continue
        kb = {z: t[z] * 4 / 4 / 1e3 for z in t}   # (four views baked: one view's share)
        first = min(z for z in kb if kb[z] > 0)
        rows.append((s["triangles"] / kb[first], s, kb, first))
    rows.sort(key=lambda r: -r[0])
    seen = set()
    for ratio, s, kb, first in rows:
        if s["id"] in seen:
            continue
        seen.add(s["id"])
        w("| %s | %s | %.1f | %.1f | %.1f | %.1f%s |" % (s["id"], format(int(s["triangles"]), ","), kb.get(16, 0), kb.get(24, 0), kb.get(48, 0), ratio, "" if first <= 8 else " (from %d)" % first))
    text = "\n".join(out)
    with open(os.path.join(REPO, "evidence", "efficiency", "impostors", "tables.md"), "w") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
