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
    for sp in ("pine", "oak", "walnut", "weathered", "painted"):
        g = co.get(sp)
        if g:
            res[sp] = "Its wood pixels sit a median dE2000 %s from the %s ramp, across %d kinds in the studio." % (g["target_de"], sp, len(g["kinds"]))
    json.dump({k: v for k, v in res.items() if v}, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print("RESULTS carpentry/results.json", len([v for v in res.values() if v]))


if __name__ == "__main__":
    main()
