"""The mould loft: TRELLIS for the shape, a recipe for the build. Free: the gallery's own Chrome, no Blender.

    python3 carpentry/loft.py [--port 8074]        # -> carpentry/lofted.json (the numbers and the recipes); then carpentry/joinery.py

For each piece (the barrel, the capstan, the cabriole leg), gallery/cottage-loft.js reads the cleaned TRELLIS mesh back
as slices by height. This turns the slices into a joinery recipe automatically, with no hand tuning per piece:

  rings     one turned ring a slice (its median radius, its middle, so a leg's bends are kept), and the rings a
            straight line would give anyway dropped (within 6% of the radius and 1 cm of the middle)
  bars      a slice whose outermost points stand far past its middle (98th percentile over 1.6 times the median, by
            8 cm or more) has bars: two boards crossing at the angle the furthest points lie, as long as they reach
  bands     a slice much darker than the piece (under 75% of its median brightness, the hoops TRELLIS painted) is an
            iron ring, a hair proud of the wood
"""
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))

SLICES = {"carp-barrel": 24}   # finer slices where the paint has bands to find (round three: 24, was 12)
PIECES = {   # mesh -> the recipe's name, its species, facets round
    "carp-barrel": ("loft-barrel", "oak", 10),
    "carp-capstan": ("loft-capstan", "oak", 10),
    "carp-cabriole-leg": ("loft-cabriole-leg", "walnut", 6),
}


def recipe(mesh, prof, name, species, sides):
    W, D, H = prof["fit"]
    sl = [s for s in prof["slices"] if s["n"] > 20]
    lum = statistics.median(s["lum"] for s in sl)
    spoke = [s for s in sl if s["r98"] > 1.6 * s["r50"] and s["r98"] - s["r50"] > 0.08]
    off = lambda v: 0.0 if abs(v) < 0.01 else round(v, 4)
    rings = [[sl[0]["r50"], 0.0, sl[0]["cx"], sl[0]["cz"]]] + [[s["r50"], s["t"], s["cx"], s["cz"]] for s in sl] + [[sl[-1]["r50"], 1.0, sl[-1]["cx"], sl[-1]["cz"]]]
    rmax = max(r[0] for r in rings)
    changed = True
    while changed and len(rings) > 2:   # drop the rings a straight line between their neighbours would give
        changed = False
        for i in range(1, len(rings) - 1):
            a, b, c = rings[i - 1], rings[i], rings[i + 1]
            k = (b[1] - a[1]) / max(1e-6, c[1] - a[1])
            lerp = [a[j] + (c[j] - a[j]) * k for j in range(4)]
            if abs(b[0] - lerp[0]) < 0.06 * rmax and abs(b[2] - lerp[2]) < 0.01 and abs(b[3] - lerp[3]) < 0.01:
                del rings[i]
                changed = True
                break
    profile = [[round(r[0], 4), round(r[1], 4), off(r[2]), off(r[3])] for r in rings]
    parts = [{"part": "turned", "c": [0, round(H / 2, 4), 0], "length": round(H, 4), "profile": profile, "sides": sides}]
    if spoke:   # bars: two boards crossing at the height of the spoked slices
        y0, y1 = min(s["y0"] for s in spoke), max(s["y1"] for s in spoke)
        reach, angle = max(s["r98"] for s in spoke), statistics.median(s["bars_deg"] for s in spoke)
        thick = round(min(0.1, max(0.04, y1 - y0)), 3)
        for turn in (angle, angle + 90):
            parts.append({"part": "board", "c": [0, round((y0 + y1) / 2, 4), 0], "s": [round(2 * reach, 3), thick, thick], "r": [0, round(-turn, 1), 0], "grain": "x"})
    # dark bands, found by colour along the slices (round three): a slice darker than the slices round it (under 85% of
    # their median, two either side) is a band; neighbouring band slices are one band. Round two compared each slice with
    # the whole piece's median and found 2 of the barrel's 4 hoops
    dark = []
    for i, s in enumerate(sl):
        around = [t["lum"] for t in sl[max(0, i - 2):i] + sl[i + 1:i + 3]]
        if s not in spoke and around and s["lum"] < 0.85 * statistics.median(around) and s["lum"] < lum:
            dark.append(i)
    groups = []
    for i in dark:
        if groups and i == groups[-1][-1] + 1:
            groups[-1].append(i)
        else:
            groups.append([i])
    bands = [{"y0": sl[g[0]]["y0"], "y1": sl[g[-1]]["y1"], "r50": max(sl[k]["r50"] for k in g), "cx": sl[g[0]]["cx"], "cz": sl[g[0]]["cz"]} for g in groups]
    for s in bands:   # dark bands: iron rings
        parts.append({"part": "turned", "c": [round(s["cx"], 4), round((s["y0"] + s["y1"]) / 2, 4), round(s["cz"], 4)], "length": round(max(0.03, s["y1"] - s["y0"]) * 0.6, 4),
                      "profile": [[round(s["r50"] * 1.04, 4), 0], [round(s["r50"] * 1.04, 4), 1]], "sides": sides, "caps": False, "species": "iron"})
    return {"name": "Lofted from TRELLIS's %s" % mesh.replace("carp-", "").replace("-", " "), "species": species, "w": round(W, 3), "d": round(D, 3), "h": round(H, 3),
            "lofted_from": mesh, "rings": len(profile), "bars": bool(spoke), "bands": len(bands), "parts": parts}


def hull(name, out_path, port):
    """The boat's lines from a TRELLIS hull (round three's optional paid job): its stations' half-breadths, scaled to the
    boat's length, written where carpentry/boat.py reads them (or to another file, to test the path on another mesh)."""
    from test_walkabout import Page  # noqa: E402
    import boat  # noqa: E402
    meta = json.load(open(os.path.join(REPO, "cottage", "meshes", name + ".json")))
    sx, sy, sz = meta["size"]
    page = Page("http://localhost:%s/" % port, gpu=True)
    try:
        page.open("#/")
        page.until("document.readyState === 'complete'", 30)
        page.tab.sock.settimeout(300)
        got = json.loads(page.value("import('./cottage-loft.js').then((m) => m.sectionsOf(%s)).then((r) => JSON.stringify(r))" % json.dumps(
            {"url": "cottage/meshes/%s.glb" % name, "fit": [sx, sy, sz], "stations": 17}), wait=True))
    finally:
        page.close()
    k = (boat.L_BOW - boat.L_STERN) / got["length"]
    st = [s for s in got["stations"] if s["n"]]
    stations = [[round(boat.L_STERN + (s["at"] + got["length"] / 2) * k, 3), round(s["half_breadth"] * k, 3)] for s in st]
    # the widest is the boat's beam: every station in proportion
    widest = max(b for _, b in stations)
    stations = [[x, round(b * (boat.BEAM / 2) / widest, 3)] for x, b in stations]
    json.dump({"from": name, "about": "stations [x, half-breadth] measured off %s's mesh (carpentry/loft.py --hull), scaled to the boat" % name, "stations": stations, "raw": got},
              open(out_path, "w"), indent=1)
    print("HULL %s: %d stations, widest at x=%s, written to %s" % (name, len(stations), max(stations, key=lambda s: s[1])[0], os.path.relpath(out_path, REPO)))


def main():
    args = sys.argv[1:]
    port = args[args.index("--port") + 1] if "--port" in args else "8074"
    if "--hull" in args:   # python3 carpentry/loft.py --hull carp-hull [--out carpentry/boat-lines.json]
        name = args[args.index("--hull") + 1]
        out = args[args.index("--out") + 1] if "--out" in args else os.path.join(HERE, "boat-lines.json")
        sys.path.insert(0, HERE)
        hull(name, out, port)
        return
    from test_walkabout import Page  # noqa: E402
    kinds = json.load(open(os.path.join(REPO, "cottage", "levels", "carpentry.json")))["kinds"]
    page = Page("http://localhost:%s/" % port, gpu=True)
    out = {"about": __doc__.split("\n\n")[1].strip(), "pieces": {}}
    try:
        page.open("#/")
        page.until("document.readyState === 'complete'", 30)
        page.tab.sock.settimeout(300)
        for mesh, (name, species, sides) in PIECES.items():
            k = kinds[mesh]
            prof = json.loads(page.value("import('./cottage-loft.js').then((m) => m.profileOf(%s)).then((r) => JSON.stringify(r))" % json.dumps(
                {"url": "cottage/meshes/%s.glb" % mesh, "fit": [k["w"], k["d"], k["h"]], "slices": SLICES.get(mesh, 12)}), wait=True))
            r = recipe(mesh, prof, name, species, sides)
            out["pieces"][name] = {"profile": prof, "recipe": r}
            print("LOFT %s from %s: %d rings, %s, %d dark bands" % (name, mesh, r["rings"], "bars" if r["bars"] else "no bars", r["bands"]))
    finally:
        page.close()
    with open(os.path.join(HERE, "lofted.json"), "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
