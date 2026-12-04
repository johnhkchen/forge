"""The carpentry studio's comparisons, from the efficiency measurements. Free; reads only.

    just efficiency carpentry 8074                       # the page's default look (pixel grain), and the pinned rows
    just efficiency carpentry 8074 --look flat           # (and textured, grain): the whole level in one look
    python3 carpentry/compare.py                         # -> evidence/efficiency/carpentry/comparisons.md, and results.json for the cards

Tables: the workbench five ways, the lattices (arbors, nets, trellis panel), turned against TRELLIS, the benches, and
the looks (the whole level in each, with the sprite estimate), each at Plan, Room, Close and Macro.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
EV = os.path.join(REPO, "evidence", "efficiency")
ZOOMS = ["plan", "room", "close", "macro"]


def load(name):
    path = os.path.join(EV, name, "efficiency.json")
    return json.load(open(path)) if os.path.exists(path) else None


def zoom(doc, zid):
    return next((z for z in doc["zooms"] if z["id"] == zid), None)


def pct(v):
    return "-" if v is None else "%d%%" % round(v * 100)


def kinds_table(doc, title, rows, note=""):
    out = ["", "## " + title, ""] + ([note, ""] if note else [])
    out += ["| Piece | triangles | " + " | ".join("%s (%s px/m): px, tri/px, earned, earned px/tri, colours" % (z.capitalize(), zoom(doc, z)["ppm"]) for z in ZOOMS if zoom(doc, z)) + " |",
            "|---|---|" + "---|" * len([z for z in ZOOMS if zoom(doc, z)])]
    for label, kind in rows:
        cells = []
        tri = None
        for zid in ZOOMS:
            z = zoom(doc, zid)
            if not z:
                continue
            r = z["kinds"].get(kind)
            if not r:
                cells.append("-")
                continue
            tri = r["triangles"]
            cells.append("%s; %s; %s; %s; %d" % (r["px"], r["tri_px"], pct(r["earned"]), r["px_per_tri_earned"], r["colours"]))
        out.append("| %s | %s | %s |" % (label, "{:,}".format(tri) if tri else "-", " | ".join(cells)))
    return out


HALL_ZOOMS = ["board", "plan", "room", "close"]
BOAT_ZOOMS = ["board", "plan", "room", "close", "detail", "macro"]
BOAT_PARTS = [("Hull (strakes, keel and stem, transom)", "boat-hull", None), ("Frames (ribs, inwales, beams)", "boat-frames", None), ("Deck (planks, hatch, toerail)", "boat-deck", None),
              ("Mast, boom, bowsprit: near", "boat-mast", "near"), ("Mast, boom, bowsprit: far (5 sides, its outline)", "boat-mast-far", "far"),
              ("Shrouds and ratlines (a card a side)", "boat-shrouds", None), ("Stays and halyards (lines)", "boat-stays", None),
              ("Figurehead: mesh, near", "boat-figurehead", "near"), ("Figurehead: card baked at far sizes, far", "boat-figurehead-far", "far"),
              ("Ship's wheel: mesh, near", "boat-wheel", "near"), ("Ship's wheel: card, far", "boat-wheel-far", "far"),
              ("Capstan: lofted, near", "boat-capstan", "near"), ("Capstan: far (5 sides)", "boat-capstan-far", "far"),
              ("Barrel (lofted, 4 hoops by colour): near", "boat-barrel", "near"), ("Barrel: far (5 sides)", "boat-barrel-far", "far"),
              ("Cradle and shores", "boat-cradle", None), ("Staging", "boat-staging", None), ("Steam box", "steam-box", None), ("Lumber stack", "lumber-stack", None),
              ("Rigging test: thin boxes", "rig-test-boxes", None), ("Rigging test: card (and its mast)", "rig-test-cards", None), ("Rigging test: card's stay (lines)", "rig-test-cards:lines", None),
              ("Rigging test: mast of the lines one", "rig-test-lines", None), ("Rigging test: lines", "rig-test-lines:lines", None)]


def the_boat(doc):
    """Round three: the boat, part by part, and the project as a whole."""
    out = ["", "# Round three: the boat", "",
           "Each cell: pixels one piece covers; triangles per pixel (a line has none: its segments are in the triangles column); the share a 12-triangle box gets wrong. "
           "A near part is drawn from Room in, a far part at Board and Plan. Mean of the four views.", "",
           "| Part | triangles | " + " | ".join("%s (%s)" % (z.capitalize(), zoom(doc, z)["ppm"]) for z in BOAT_ZOOMS) + " |", "|---|---|" + "---|" * len(BOAT_ZOOMS)]
    for label, kind, lod in BOAT_PARTS:
        r0 = next((zz["kinds"][kind] for zz in doc["zooms"] if kind in zz["kinds"]), None)
        if not r0:
            continue
        cost = "{:,}".format(r0["triangles"]) if r0["triangles"] or not r0.get("segments") else "%d line segments" % r0["segments"]
        cells = []
        for zid in BOAT_ZOOMS:
            r = zoom(doc, zid)["kinds"].get(kind)
            cells.append("-" if not r or not r["px"] else "%s px; %s; %s" % (round(r["px"]), r["tri_px"], pct(r["earned"])))
        out.append("| %s | %s | %s |" % (label, cost, " | ".join(cells)))
    out += ["", "| Swap (near against far) | " + " | ".join(z.capitalize() for z in HALL_ZOOMS) + " |", "|---|" + "---|" * len(HALL_ZOOMS)]
    for label, a, b in (("Mast", "boat-mast", "boat-mast-far"), ("Figurehead: mesh against far card", "boat-figurehead", "boat-figurehead-far"),
                        ("Ship's wheel: mesh against far card", "boat-wheel", "boat-wheel-far"), ("Capstan", "boat-capstan", "boat-capstan-far"), ("Barrel", "boat-barrel", "boat-barrel-far")):
        out.append("| %s | %s |" % (label, " | ".join(pair(doc, z, a, b) for z in HALL_ZOOMS)))
    crawl = ["boat-shrouds", "boat-stays", "rig-test-boxes", "rig-test-cards", "kit-net-card", "kit-arbor-card"]
    screen = load("carpentry-screen-dither")
    out += ["", "**Crawl**: the camera moved one game pixel; the share of a piece's pixels that change beyond moving with it.", "",
            "| Piece | " + " | ".join("%s: dither held by the piece (now) / by the screen (before)" % z.capitalize() for z in ("board", "plan")) + " |", "|---|---|---|"]
    for kind in crawl:
        cells = []
        for zid in ("board", "plan"):
            now = (zoom(doc, zid)["kinds"].get(kind) or {}).get("crawl")
            was = ((zoom(screen, zid) or {}).get("kinds", {}).get(kind) or {}).get("crawl") if screen else None
            cells.append("%s / %s" % (pct(now), pct(was)))
        out.append("| %s | %s |" % (kind, " | ".join(cells)))
    dusk = load("carpentry-dusk")
    if dusk:
        out += ["", "**Cards at dusk** (lamps lit, 0.85 of the way to night): a card against its mesh, the share of pixels that differ, day / dusk.", "",
                "| Pair | Plan | Room | Close |", "|---|---|---|---|"]
        for label, a, b in (("Paint shop: wheel, four views", "hall-ships-wheel", "card-ships-wheel"), ("Paint shop: figurehead", "hall-figurehead", "card-figurehead"),
                            ("Boat: figurehead, far card", "boat-figurehead", "boat-figurehead-far"), ("Boat: wheel, far card", "boat-wheel", "boat-wheel-far")):
            out.append("| %s | %s |" % (label, " | ".join("%s / %s" % (pair(doc, z, a, b).split(" ")[0], pair(dusk, z, a, b).split(" ")[0]) for z in ("plan", "room", "close"))))
    # the project as a whole: every piece on the slipway, what is drawn at each zoom
    lvl = json.load(open(os.path.join(REPO, "cottage", "levels", "carpentry.json")))
    slip = [it for it in lvl["landscape"]["items"] if it["x"] >= 24.0 and it["kind"] != "tree-birch"]
    counts = {}
    for it in slip:
        counts[it["kind"]] = counts.get(it["kind"], 0) + 1
    lods = {it["kind"]: it.get("lod") for it in slip}
    out += ["", "**The project** (the boat, its fittings, staging, steam box, lumber, lamps and the rig tests: %d pieces):" % len(slip), "",
            "| Zoom | triangles drawn | pixels | tri/px | of the level's drawn triangles |", "|---|---|---|---|---|"]
    for z in doc["zooms"]:
        tri = px = 0
        for k, n in counts.items():
            r = z["kinds"].get(k)
            hidden = (lods[k] == "near" and z["ppm"] < 24) or (lods[k] == "far" and z["ppm"] >= 24)
            if r and not hidden:
                tri += r["triangles"] * n
                px += r["px"] * n
        lv = z["level"]
        out.append("| %s (%s) | %s | %s | %s | %s of %s |" % (z["label"], z["ppm"], "{:,}".format(tri), "{:,}".format(round(px)), round(tri / px, 3) if px else "-", "{:,}".format(tri), "{:,}".format(lv.get("piece_triangles_drawn", lv["piece_triangles"]))))
    old = load("carpentry-round2")
    if old:
        out += ["", "| The level | page triangles | memory | draws | Plan tri/px | triangles drawn at Plan |", "|---|---|---|---|---|---|"]
        for label, d in (("round two (the halls)", old), ("round three (and the boat)", doc)):
            page, pz = (d.get("budget") or {}).get("page") or {}, zoom(d, "plan")["level"]
            out.append("| %s | %s | %.1f MB | %s | %s | %s |" % (label, "{:,}".format(page.get("triangles") or 0), (page.get("memory") or {}).get("total", 0), page.get("calls"), pz["tri_per_px"],
                                                                "{:,}".format(pz.get("piece_triangles_drawn", pz["piece_triangles"]))))
    return out


def the_street():
    """Round four: the boardwalk street and the troll's tea shop (carpentry/street.py, make_street.py, street_measure.py)."""
    walks, pieces, street = load("street-walks-pieces"), load("street-pieces"), load("street")
    if not (walks and pieces and street):
        return []
    out = ["", "# Round four: the street", "",
           "From `evidence/efficiency/street-walks-pieces/`, `street-pieces/`, `street-views/v0..3/`, `street-planks/` and `street/` (`just street 8075`). "
           "Board is 8 px/m throughout (`--board 8`), as the street rests at on a phone. Cells: pixels one piece covers, triangles per pixel.", "",
           "## 1. Plank scaling: the boardwalk at four lengths, four ways", "",
           "Every deck stands on the same stumps (every 2 m) and bearers; only the deck changes. `boards`: a board a plank (0.15 m, 12 mm gaps); `seams`: one deck board planked in paint; "
           "`naive`: one board, every seam painted at its true 12 mm; `flat`: one plain board.", "",
           "| Deck | length | triangles | Board (8): px, tri/px | Plan (16): px, tri/px | Room (24): px, tri/px |", "|---|---|---|---|---|---|"]
    for way in ("boards", "seams", "naive", "flat"):
        for L in (5, 10, 20, 40):
            k = "bw-%s-%d" % (way, L)
            out.append("| %s | %d m | %s | %s |" % (way, L, "{:,}".format(zoom(walks, "board")["kinds"][k]["triangles"]),
                                                  " | ".join("%s, %s" % ("{:,}".format(zoom(walks, z)["kinds"][k]["px"]), zoom(walks, z)["kinds"][k]["tri_px"]) for z in ("board", "plan", "room"))))
    k = "bw-boards-wide-20"
    out.append("| boards, planks 0.3 m | 20 m | %s | %s |" % ("{:,}".format(zoom(walks, "board")["kinds"][k]["triangles"]), " | ".join("%s, %s" % ("{:,}".format(zoom(walks, z)["kinds"][k]["px"]), zoom(walks, z)["kinds"][k]["tri_px"]) for z in ("board", "plan", "room"))))
    planks = os.path.join(EV, "street-planks", "planks.md")
    if os.path.exists(planks):
        out += ["", "## 2. Moire and shimmer on long plank runs", ""] + open(planks).read().split("\n", 2)[2].strip().split("\n")
    out += ["", "## 3. False fronts: boards against one painted card, by view", "",
            "The share of pixels that differ (dE 15), the silhouette part in brackets, from each corner. 0 and 1 are the south corners (the front seen); 2 and 3 the north (its back).", "",
            "| Pair | " + " | ".join("view %d: Plan, Room, Close" % v for v in range(4)) + " |", "|---|---|---|---|---|"]
    views = [load(os.path.join("street-views", "v%d" % v, "street-pieces")) for v in range(4)]
    for a, b in (("front-store-boards", "front-store-card"), ("front-hardware-boards", "front-hardware-card"), ("shop-store-boards", "shop-store-card"),
                 ("cups-tray", "cups-tray-far"), ("cups-tray", "cups-tray-plain"), ("cups-tray", "cups-tray-card")):
        key = "%s|%s" % (a, b)
        out.append("| %s against %s | %s |" % (a, b, " | ".join(", ".join("%s (%s)" % (pct(zoom(v, z)["pairs"][key]["differ"]), pct(zoom(v, z)["pairs"][key]["shape"])) for z in ("plan", "room", "close")) if v else "-" for v in views)))
    out += ["", "## 3 and 4. The pieces, one each", "", "| Piece | triangles | " + " | ".join("%s (%d): px, tri/px" % (z["label"], z["ppm"]) for z in pieces["zooms"]) + " |", "|---|---|" + "---|" * len(pieces["zooms"])]
    for k in ("front-store-boards", "front-store-card", "front-hardware-boards", "front-hardware-card", "shop-store-boards", "shop-store-card", "teacup", "teapot",
              "cups-tray", "cups-tray-plain", "cups-tray-far", "cups-tray-card", "cup-rack", "teapot-shelves"):
        r = pieces["zooms"][0]["kinds"][k]
        out.append("| %s | %s | %s |" % (k, "{:,}".format(r["triangles"]), " | ".join("%s, %s" % ("{:,}".format(z["kinds"][k]["px"]), z["kinds"][k]["tri_px"]) for z in pieces["zooms"])))
    out += ["", "## 5. The whole street", "", "| Zoom | triangles drawn | piece px | tri/px | world triangles |", "|---|---|---|---|---|"]
    for z in street["zooms"]:
        L = z["level"]
        out.append("| %s (%d) | %s | %s | %s | %s |" % (z["label"], z["ppm"], "{:,}".format(L["piece_triangles_drawn"]), "{:,}".format(L["piece_px"]), L["tri_per_px"], "{:,}".format(L["world_triangles"])))
    b = street.get("budget", {}).get("page") or {}
    if b:
        out += ["", "The page on a phone: %s triangles, %.1f MB, %d draws (budget 200,000, 70 MB, 40)." % ("{:,}".format(b["triangles"]), b["memory"]["total"], b["calls"])]
    out += ["", "### Part by part (Plan and Room; a swapped cluster's near half is drawn from 32 px/m)", "",
            "| Piece | count | triangles each | Board: px, tri/px | Plan: px, tri/px | Room: px, tri/px | Close: px, tri/px |", "|---|---|---|---|---|---|---|"]
    ks = zoom(street, "plan")["kinds"]
    for k in sorted(ks, key=lambda k: -ks[k]["triangles"] * ks[k]["count"]):
        out.append("| %s | %d | %s | %s |" % (k, ks[k]["count"], "{:,}".format(ks[k]["triangles"]),
                                              " | ".join("%s, %s" % ("{:,}".format(zoom(street, z)["kinds"][k]["px"]), zoom(street, z)["kinds"][k]["tri_px"] if zoom(street, z)["kinds"][k]["tri_px"] is not None else "-") for z in ("board", "plan", "room", "close"))))
    return out


def cell(doc, zid, kind):
    r = zoom(doc, zid)["kinds"].get(kind) if zoom(doc, zid) else None
    if not r or not r["px"]:
        return "-"
    return "%s px; %s; %s; %s B" % (round(r["px"]), r["tri_px"], pct(r["earned"]), round(r["bytes_px"]))


def pair(doc, zid, a, b):
    z = zoom(doc, zid)
    got = (z or {}).get("pairs", {}).get("%s|%s" % (a, b))
    return "-" if not got else "%s (%s)" % (pct(got["differ"]), pct(got["shape"]))


def halls(doc):
    """Round two: one table per hall, and its pairs."""
    out = ["", "# Round two: the halls", "",
           "Each cell: pixels one piece covers; triangles per pixel; the share a 12-triangle box gets wrong; bytes held per pixel. "
           "Pairs: the share of the two builds' pixels that differ visibly (dE 15), the silhouette part in brackets. Mean of the four views."]
    head = lambda: ["| Piece | triangles | " + " | ".join("%s (%s)" % (z.capitalize(), zoom(doc, z)["ppm"]) for z in HALL_ZOOMS) + " |", "|---|---|" + "---|" * len(HALL_ZOOMS)]
    tri = lambda kind: "{:,}".format(next((zz["kinds"][kind]["triangles"] for zz in doc["zooms"] if kind in zz["kinds"]), 0))
    def table(title, rows, pairs, note=""):
        lines = ["", "## " + title, ""] + ([note, ""] if note else []) + head()
        lines += ["| %s | %s | %s |" % (label, tri(kind), " | ".join(cell(doc, z, kind) for z in HALL_ZOOMS)) for label, kind in rows]
        if pairs:
            lines += ["", "| Pair | " + " | ".join(z.capitalize() for z in HALL_ZOOMS) + " |", "|---|" + "---|" * len(HALL_ZOOMS)]
            lines += ["| %s | %s |" % (label, " | ".join(pair(doc, z, a, b) for z in HALL_ZOOMS)) for label, a, b in pairs]
        return lines
    out += table("The joinery hall: swap by zoom", [
        ("Turned table, always full", "kit-turned-table"), ("Turned table, far half (posts)", "lod-turned-table-far"), ("Turned table, near half", "lod-turned-table"),
        ("Barrel, always full", "kit-barrel"), ("Barrel, far half (a post)", "lod-barrel-far"), ("Barrel, near half", "lod-barrel"),
        ("Figurehead, always full", "carp-figurehead"), ("Figurehead, far half (TRELLIS at 200)", "lod-figurehead-far"), ("Figurehead, near half", "lod-figurehead"),
        ("Ship's wheel, always full", "carp-ships-wheel"), ("Ship's wheel, far half (TRELLIS at 240, lumps)", "lod-ships-wheel-far"), ("Ship's wheel, near half", "lod-ships-wheel")],
        [("Turned table: near against far (the pop)", "lod-turned-table", "lod-turned-table-far"), ("Barrel: near against far", "lod-barrel", "lod-barrel-far"),
         ("Figurehead: near against far", "lod-figurehead", "lod-figurehead-far"), ("Ship's wheel: near against far", "lod-ships-wheel", "lod-ships-wheel-far")],
        "The far half is drawn at Board and Plan, the near half from Room in (the swap at 24 px a metre). The pop is the near-against-far difference at the zoom the swap happens.")
    out += table("The paint shop: flat cards from 3D pieces", [
        ("Ship's wheel, mesh", "hall-ships-wheel"), ("Ship's wheel, card, four views", "card-ships-wheel"), ("Ship's wheel, card, two views and mirrors", "card-ships-wheel-2"),
        ("Figurehead, mesh", "hall-figurehead"), ("Figurehead, card, four views", "card-figurehead")],
        [("Ship's wheel: mesh against card", "hall-ships-wheel", "card-ships-wheel"), ("Ship's wheel: mesh against the two-view card", "hall-ships-wheel", "card-ships-wheel-2"),
         ("Figurehead: mesh against card", "hall-figurehead", "card-figurehead")],
        "A card is one quad (2 triangles) and its sheet: every size the toons use (48, 32, 24, 16, 12, 8 px a metre), each corner; lit by the room from its baked facing, as the toons are.")
    out += table("The mould loft: TRELLIS for the shape, a recipe for the build", [
        ("Barrel, TRELLIS", "carp-barrel"), ("Barrel, lofted from it", "loft-barrel"), ("Barrel, hand recipe", "kit-barrel"),
        ("Capstan, TRELLIS", "carp-capstan"), ("Capstan, lofted from it", "loft-capstan"), ("Capstan, hand recipe", "kit-capstan"),
        ("Cabriole leg, TRELLIS", "carp-cabriole-leg"), ("Cabriole leg, lofted from it", "loft-cabriole-leg"), ("Turned leg, hand recipe", "kit-turned-leg")],
        [("Barrel: TRELLIS against lofted", "carp-barrel", "loft-barrel"), ("Barrel: TRELLIS against hand", "carp-barrel", "kit-barrel"),
         ("Capstan: TRELLIS against lofted", "carp-capstan", "loft-capstan"), ("Capstan: TRELLIS against hand", "carp-capstan", "kit-capstan"),
         ("Leg: TRELLIS against lofted", "carp-cabriole-leg", "loft-cabriole-leg"), ("Leg: TRELLIS against the hand-turned leg", "carp-cabriole-leg", "kit-turned-leg")],
        "The lofted recipe is made by carpentry/loft.py from the cleaned TRELLIS mesh with no hand tuning: rings by height, bars where the shape stands out, iron where it is painted dark.")
    out += table("The carving shed: recipe furniture, a TRELLIS ornament", [
        ("Chair, recipe", "kit-chair"), ("Chair, TRELLIS carved", "carp-chair-carved"), ("Chair, recipe seat (the hybrid)", "kit-chair-seat"), ("Chair, TRELLIS back cut off (the hybrid)", "carp-chair-back"),
        ("Arbor, recipe with pixel cards", "kit-arbor-card"), ("Arbor, TRELLIS scrolled", "carp-arbor-scroll"), ("Arbor, recipe posts (the hybrid)", "kit-arbor-posts"), ("Arbor, TRELLIS top cut off, one of two (the hybrid)", "carp-arbor-top")],
        [], "A hybrid is two kinds: its recipe part and its TRELLIS ornament (the arbor has two tops).")
    old = load("carpentry-round1")
    if old:
        out += ["", "## The level, round one against round two (the halls added)", "", "| | piece triangles | drawn at Plan | Plan tri/px | Room tri/px | page triangles | memory | draws |", "|---|---|---|---|---|---|---|---|"]
        for label, d in (("round one (boathouse and yard)", old), ("round two (and the four halls)", doc)):
            pz, rz, page = zoom(d, "plan")["level"], zoom(d, "room")["level"], (d.get("budget") or {}).get("page") or {}
            out.append("| %s | %s | %s | %s | %s | %s | %.1f MB | %s |" % (label, "{:,}".format(pz["piece_triangles"]), "{:,}".format(pz.get("piece_triangles_drawn", pz["piece_triangles"])), pz["tri_per_px"], rz["tri_per_px"],
                                                                     "{:,}".format(page.get("triangles") or 0), (page.get("memory") or {}).get("total", 0), page.get("calls")))
    return out


def main():
    base = load("carpentry")
    if not base:
        raise SystemExit("run `just efficiency carpentry` first")
    lines = ["# The carpentry studio, measured", "",
             "From `evidence/efficiency/carpentry*/efficiency.json` (`just efficiency carpentry`, the definitions in `evidence/efficiency/README.md`), "
             "written by `carpentry/compare.py`. Each cell is: pixels one piece covers, triangles per pixel (healthy under 0.25), the share of its "
             "pixels a 12-triangle box gets wrong (earned), earned pixels per triangle, and the colours that survive. Mean of the four views."]
    lines += kinds_table(base, "One workbench, five ways", [
        ("TRELLIS, as made", "workbench"), ("TRELLIS, re-mapped to oak", "trellis-workbench-oak"),
        ("Kit, flat blocks", "kit-workbench-flat"), ("Kit, pixel grain", "kit-workbench-grain"), ("Kit, textured", "kit-workbench-textured")],
        "The kit bench is 16 boards and two iron parts in the shared wood; the TRELLIS one is the catalogue's mesh with a 128-pixel picture.")
    lines += kinds_table(base, "Lattice three ways", [
        ("Arbor, TRELLIS rose arch (re-mapped)", "trellis-rose-arch-weathered"), ("Arbor, thin boxes", "kit-arbor-boxes"), ("Arbor, pixel card", "kit-arbor-card"),
        ("Arbor, decal", "kit-arbor-decal"), ("Trellis panel, pixel card", "kit-trellis-card"),
        ("Rope net, thin boxes", "kit-net-boxes"), ("Rope net, pixel card", "kit-net-card"), ("Rope net, decal", "kit-net-decal")],
        "Posts and arches are boards in every arbor; only the side lattices change. The card is one quad a panel, its gaps cut by the shader.")
    lines += kinds_table(base, "Turned and hybrid", [
        ("Barrel, lathe", "kit-barrel"), ("Capstan, lathe", "kit-capstan"), ("Spindle, lathe", "kit-spindle"), ("Table on turned legs", "kit-turned-table"),
        ("Table top for the TRELLIS legs, kit", "kit-table-top"), ("Chair, kit", "kit-chair"), ("Boat on stocks, kit", "kit-boat-on-stocks"),
        ("Lumber rack, kit", "kit-lumber-rack"), ("Tool wall, kit", "kit-tool-wall"), ("Lathe, kit", "kit-lathe")])
    lines += kinds_table(base, "TRELLIS for form, against the kit", [
        ("Capstan, lathe", "kit-capstan"), ("Capstan, TRELLIS (re-mapped to oak)", "carp-capstan"),
        ("Barrel, lathe", "kit-barrel"), ("Barrel, TRELLIS (re-mapped to oak): the control", "carp-barrel"),
        ("Chair, kit", "kit-chair"), ("Chair with a carved back, TRELLIS (walnut)", "carp-chair-carved"),
        ("Arbor, pixel card (kit)", "kit-arbor-card"), ("Arbor with a scrolled top, TRELLIS (weathered)", "carp-arbor-scroll"),
        ("Ship's wheel, TRELLIS (oak): thin spokes", "carp-ships-wheel"), ("Figurehead, TRELLIS (cream paint)", "carp-figurehead"),
        ("Cabriole leg, TRELLIS (walnut), one of four", "carp-cabriole-leg"), ("Table top for the legs, kit", "kit-table-top"), ("Table on turned legs, kit", "kit-turned-table")],
        "Each TRELLIS piece is form only: its own wood colours re-mapped by brightness onto the species named. The hybrid table is the kit top plus four instances of one TRELLIS leg.")
    lines += the_boat(base)
    lines += halls(base)
    old = load("carpentry-greybox")
    if old:
        lines += ["", "## Old against new: the seven TRELLIS pieces, greybox then mesh", "",
                  "Greyboxes (tiers in the piece's profile, the proxy colour) from `evidence/efficiency/carpentry-greybox/`; meshes now. Plan and Room.", "",
                  "| Piece | greybox triangles | mesh triangles | Plan px: greybox, mesh | Plan tri/px: greybox, mesh | Plan earned: greybox, mesh | Room earned px/tri: greybox, mesh | colours at Room: greybox, mesh |",
                  "|---|---|---|---|---|---|---|---|"]
        for kind in ("carp-figurehead", "carp-cabriole-leg", "carp-chair-carved", "carp-capstan", "carp-ships-wheel", "carp-arbor-scroll", "carp-barrel"):
            a, b = zoom(old, "plan")["kinds"].get(kind), zoom(base, "plan")["kinds"].get(kind)
            ar, br = zoom(old, "room")["kinds"].get(kind), zoom(base, "room")["kinds"].get(kind)
            if not (a and b and ar and br):
                continue
            lines.append("| %s | %s | %s | %s, %s | %s, %s | %s, %s | %s, %s | %d, %d |" % (kind, a["triangles"], "{:,}".format(b["triangles"]), a["px"], b["px"], a["tri_px"], b["tri_px"],
                                                                         pct(a["earned"]), pct(b["earned"]), ar["px_per_tri_earned"], br["px_per_tri_earned"], ar["colours"], br["colours"]))
        lines += ["", "| Level | piece triangles | Plan tri/px | Plan tri per earned px | Room tri/px | bytes/px at Plan | page memory |", "|---|---|---|---|---|---|---|"]
        for label, d in (("with greyboxes", old), ("with the meshes", base)):
            pz, rz = zoom(d, "plan")["level"], zoom(d, "room")["level"]
            mem = ((d.get("budget") or {}).get("page") or {}).get("memory", {}).get("total")
            lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (label, "{:,}".format(pz["piece_triangles"]), pz["tri_per_px"], pz["tri_per_earned_px"], rz["tri_per_px"], pz["bytes_per_px"],
                                                                 "%.1f MB" % mem if mem else "?"))
    lines += kinds_table(base, "Benches", [("Log bench, TRELLIS as made", "log-bench"), ("Log bench, TRELLIS re-mapped to oak", "trellis-log-bench-oak"), ("Bench, kit", "kit-bench")])

    # the looks, the whole level each way
    looks = [(l, load("carpentry-" + l)) for l in ("textured", "flat", "grain")]
    looks = [(l, d) for l, d in looks if d]
    if looks:
        lines += ["", "## The looks: the whole level in each", "",
                  "The level drawn with every wooden piece in one look (pieces that pin a look keep it: the five workbenches). Same triangles each way; "
                  "what changes is what the pixels show and what is held. *Sprites* are estimated: every kind baked to a lit sheet (facing and palette, "
                  "as the toons are), four views, at that zoom only, 2 triangles a piece.", "",
                  "| Look | held for the wood's look | " + " | ".join("%s: tri per earned px, oak to its ramp" % z.capitalize() for z in ZOOMS) + " |",
                  "|---|---|" + "---|" * len(ZOOMS)]
        for l, d in looks:
            co = (d.get("coherence") or {}).get("groups", {}).get("oak", {})
            held = {"textured": "a 64-texel grain tile per species: 0.15 MB", "flat": "nothing", "grain": "nothing (a few uniforms)"}[l]
            lines.append("| %s | %s | %s |" % (l, held, " | ".join("%s; dE %s" % (zoom(d, z)["level"]["tri_per_earned_px"], co.get("target_de")) for z in ZOOMS if zoom(d, z))))
        lines.append("| sprites (estimated) | %s | %s |" % ("one sheet per zoom", " | ".join("%s MB for every kind, 2 triangles a piece" % zoom(base, z)["level"]["sprite_mb"] for z in ZOOMS if zoom(base, z))))

    # coherence by species
    co = (base.get("coherence") or {}).get("groups", {})
    if co:
        lines += ["", "## Coherence by species (at %s)" % base["coherence"]["zoom"], "",
                  "| Species | kinds | a wood pixel to its species' ramp, median dE2000 | each kind's median from the group's, mean (worst) |", "|---|---|---|---|"]
        for name, c in co.items():
            lines.append("| %s | %d | %s | %s (%s) |" % (name, len(c["kinds"]), c["target_de"] if c["target_de"] is not None else "(best fit %s: %s)" % (c["best_species"], c["ramp_median_de"].get(c["best_species"])),
                                                       c["spread_mean_de"], c["spread_max_de"]))
        for other in ("santa", "pottery"):
            d = load(other)
            g = ((d or {}).get("coherence") or {}).get("groups", {}).get("all")
            if g:
                lines.append("| %s (baseline, all wood) | %d | best fit %s: %s | %s (%s) |" % (other, len(g["kinds"]), g["best_species"], g["ramp_median_de"].get(g["best_species"]), g["spread_mean_de"], g["spread_max_de"]))

    # level rollup beside the baselines
    lines += ["", "## The level beside the baselines", "", "| Level | piece triangles | " + " | ".join("%s tri/px" % z.capitalize() for z in ["board"] + ZOOMS) + " |", "|---|---|" + "---|" * 5]
    for name in ("carpentry", "santa", "pottery"):
        d = load(name)
        if d:
            lines.append("| %s | %s | %s |" % (name, "{:,}".format(d["zooms"][0]["level"]["piece_triangles"]), " | ".join(str(zoom(d, z)["level"]["tri_per_px"]) if zoom(d, z) else "-" for z in ["board"] + ZOOMS)))
    lines += the_street()
    out = os.path.join(EV, "carpentry", "comparisons.md")
    open(out, "w").write("\n".join(lines) + "\n")
    print("COMPARE", os.path.relpath(out, REPO))

    def hybrid():
        """The kit top and its four TRELLIS legs, together."""
        out = []
        for zid in ("plan", "room"):
            t, l = zoom(base, zid)["kinds"].get("kit-table-top"), zoom(base, zid)["kinds"].get("carp-cabriole-leg")
            if not t or not l:
                return said("kit-table-top", " (the top only)")
            tri, px = t["triangles"] + 4 * l["triangles"], t["px"] + 4 * l["px"]
            out.append((tri, px))
        return "%s triangles (84 for the top, 4 legs of %s). At Plan %d px, %s tri/px; at Room %d px, %s tri/px." % (
            "{:,}".format(out[0][0]), "{:,}".format((out[0][0] - 84) // 4), round(out[0][1]), round(out[0][0] / out[0][1], 2), round(out[1][1]), round(out[1][0] / out[1][1], 2))

    # the cards' results: one line each, from Plan and Room
    def said(kind, extra=""):
        p, r = zoom(base, "plan")["kinds"].get(kind), zoom(base, "room")["kinds"].get(kind)
        if not p or not r:
            return None
        return "%s triangles. At Plan %s px, %s tri/px, a box gets %s wrong; at Room %s px, %s tri/px.%s" % (
            "{:,}".format(p["triangles"]), round(p["px"]), p["tri_px"], pct(p["earned"]), round(r["px"]), r["tri_px"], extra)
    res = {
        "rose-arch": said("trellis-rose-arch-weathered"), "arbor-boxes": said("kit-arbor-boxes"), "arbor-card": said("kit-arbor-card"), "arbor-decal": said("kit-arbor-decal"),
        "trellis-card": said("kit-trellis-card"), "trellis": said("workbench"), "remapped": said("trellis-workbench-oak"), "flat": said("kit-workbench-flat"),
        "grain": said("kit-workbench-grain"), "textured": said("kit-workbench-textured"), "barrel": said("kit-barrel"), "capstan": said("kit-capstan"),
        "table-turned": said("kit-turned-table"), "table-hybrid": hybrid(), "chair": said("kit-chair"),
        "net-boxes": said("kit-net-boxes"), "net-card": said("kit-net-card"), "net-decal": said("kit-net-decal"),
        "boat": said("kit-boat-on-stocks"), "rack": said("kit-lumber-rack"),
        "bench-remapped": said("trellis-log-bench-oak"), "bench-kit": said("kit-bench"), "bench-trellis": said("log-bench"),
    }
    for cid, kind in (("capstan-trellis", "carp-capstan"), ("barrel-trellis", "carp-barrel"), ("chair-carved", "carp-chair-carved"), ("figurehead", "carp-figurehead"),
                      ("arbor-trellis", "carp-arbor-scroll"), ("ships-wheel", "carp-ships-wheel")):
        if os.path.exists(os.path.join(REPO, "cottage", "meshes", kind + ".glb")):
            res[cid] = said(kind)
    def k(zid, kind, key):
        r = zoom(base, zid)["kinds"].get(kind)
        return r.get(key) if r else None

    def pr(zid, a, b):
        got = zoom(base, zid).get("pairs", {}).get("%s|%s" % (a, b))
        return pct(got["differ"]) if got else "-"
    for name, full, near, far in (("turned-table", "kit-turned-table", "lod-turned-table", "lod-turned-table-far"), ("barrel", "kit-barrel", "lod-barrel", "lod-barrel-far"),
                                  ("figurehead", "carp-figurehead", "lod-figurehead", "lod-figurehead-far"), ("ships-wheel", "carp-ships-wheel", "lod-ships-wheel", "lod-ships-wheel-far")):
        if k("plan", far, "tri_px"):
            res["lod-" + name] = "At Plan %s tri/px swapped, %s always full. The swap at Room changes %s of its pixels visibly (%s at Plan)." % (
                k("plan", far, "tri_px"), k("plan", full, "tri_px"), pr("room", near, far), pr("plan", near, far))
    for cid, mesh, card_ in (("card-ships-wheel", "hall-ships-wheel", "card-ships-wheel"), ("card-figurehead", "hall-figurehead", "card-figurehead"), ("card-ships-wheel-2", "hall-ships-wheel", "card-ships-wheel-2")):
        if k("plan", card_, "px"):
            res[cid] = "2 triangles against %s. Differs from the mesh in %s of its pixels at Plan, %s at Room, %s at Close; holds %s bytes a pixel at Plan (the mesh %s)." % (
                k("plan", mesh, "triangles"), pr("plan", mesh, card_), pr("room", mesh, card_), pr("close", mesh, card_), round(k("plan", card_, "bytes_px") or 0), round(k("plan", mesh, "bytes_px") or 0))
    for cid, trellis, hand in (("loft-barrel", "carp-barrel", "kit-barrel"), ("loft-capstan", "carp-capstan", "kit-capstan"), ("loft-cabriole-leg", "carp-cabriole-leg", "kit-turned-leg")):
        if k("plan", cid, "px"):
            res[cid] = "%s triangles (TRELLIS %s, hand %s). Against TRELLIS it differs in %s of pixels at Room (the hand recipe %s); at Plan %s tri/px (TRELLIS %s)." % (
                k("plan", cid, "triangles"), k("plan", trellis, "triangles"), k("plan", hand, "triangles"), pr("room", trellis, cid), pr("room", trellis, hand), k("plan", cid, "tri_px"), k("plan", trellis, "tri_px"))
    for cid, parts, whole in (("chair-hybrid", [("kit-chair-seat", 1), ("carp-chair-back", 1)], "carp-chair-carved"), ("arbor-hybrid", [("kit-arbor-posts", 1), ("carp-arbor-top", 2)], "carp-arbor-scroll")):
        if all(k("plan", p, "px") for p, _ in parts):
            tris = sum(k("plan", p, "triangles") * n for p, n in parts)
            out_ = []
            for zid in ("plan", "room"):
                px = sum(k(zid, p, "px") * n for p, n in parts)
                out_.append("%s px, %s tri/px" % (round(px), round(tris / px, 2)))
            res[cid] = "%s triangles (TRELLIS whole %s). At Plan %s; at Room %s (TRELLIS whole: %s and %s tri/px)." % (tris, k("plan", whole, "triangles"), out_[0], out_[1], k("plan", whole, "tri_px"), k("room", whole, "tri_px"))
    for cid, kind in (("boat-hull", "boat-hull"), ("boat-frames", "boat-frames"), ("boat-deck", "boat-deck"), ("boat-shrouds", "boat-shrouds")):
        if k("plan", kind, "px"):
            res[cid] = "%s triangles. At Plan %s px, %s tri/px; at Close %s px. A box gets %s of it wrong at Plan." % (
                k("plan", kind, "triangles"), round(k("plan", kind, "px")), k("plan", kind, "tri_px"), round(k("close", kind, "px")), pct(k("plan", kind, "earned")))
    if k("plan", "boat-stays", "px"):
        res["boat-stays"] = "No triangles: %s line segments, %s px at Board, %s at Plan, %s at Macro; never crawling (crawl %s)." % (
            k("plan", "boat-stays", "segments"), round(k("board", "boat-stays", "px")), round(k("plan", "boat-stays", "px")), round(k("macro", "boat-stays", "px")), pct(k("plan", "boat-stays", "crawl")))
    for cid, near, far in (("boat-mast", "boat-mast", "boat-mast-far"), ("boat-figurehead", "boat-figurehead", "boat-figurehead-far"), ("boat-wheel", "boat-wheel", "boat-wheel-far"), ("boat-capstan", "boat-capstan", "boat-capstan-far")):
        if k("plan", far, "px"):
            res[cid] = "Far: %s triangles, %s tri/px at Plan; near: %s triangles, %s tri/px at Room. The swap changes %s of its pixels at Room (%s at Plan)." % (
                k("plan", far, "triangles"), k("plan", far, "tri_px"), k("room", near, "triangles"), k("room", near, "tri_px"), pr("room", near, far), pr("plan", near, far))
    for cid, kind in (("rig-test-boxes", "rig-test-boxes"), ("rig-test-cards", "rig-test-cards"), ("rig-test-lines", "rig-test-lines:lines")):
        if k("plan", kind, "px"):
            res[cid] = "At Board %s px, at Plan %s px (with its mast and base where it has triangles); crawl at Board %s." % (round(k("board", kind, "px")), round(k("plan", kind, "px")), pct(k("board", kind, "crawl")))
    for sp in ("pine", "oak", "walnut", "weathered", "painted"):
        g = co.get(sp)
        if g:
            res[sp] = "Its wood pixels sit a median dE2000 %s from the %s ramp, across %d kinds in the studio." % (g["target_de"], sp, len(g["kinds"]))
    json.dump({k: v for k, v in res.items() if v}, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print("RESULTS carpentry/results.json", len([v for v in res.values() if v]))


if __name__ == "__main__":
    main()
