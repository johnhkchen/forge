"""Efficiency: how many pixels each piece's triangles and texels buy, at every zoom and view. Free.

    python3 scripts/cottage/efficiency.py <level> [--port 8074] [--views 0,1,2,3] [--zooms board,plan,...]
                                         [--wood kind,kind,...] [--look grain] [--no-earned] [--out evidence/efficiency]
                                         [--recognise "CMD {png}"]

The gallery must be running on the port. The level is opened at phone size; gallery/cottage-efficiency.js draws it at
each of the page's zoom presets (Board, Plan 16, Room 24, Close 32/48, Detail 64, Macro 96: game pixels a metre), from
each view, mid-afternoon, ground floor cut away, toons left out. Per piece kind, per zoom (summed or averaged over views):

  px            pixels covered on screen by one piece of the kind (the mean over its pieces that show)
  tri_px        triangles per covered pixel. Healthy is under 0.25 (four or more pixels a triangle): a phone's GPU shades in
                2x2 quads, so a triangle under about 4 pixels wastes most of what it costs
  texel_px      texture texels held per covered pixel (all pieces of the kind share one tile), and bytes_px: the geometry of
                every piece of the kind and its tile, per covered pixel
  pairs         for two builds of one piece the level names (`efficiency.pairs`: a swap's near and far, a mesh and its
                card, TRELLIS and a recipe), each drawn on its own, and the share of their pixels that differ by more than
                dE 15 (the best of nine one-pixel offsets, as the two stand at different places). pairs.png shows them
  segments      a rope's line segments (gallery/cottage-wood.js `woodLines`: one screen pixel wide at every zoom, no triangles)
  crawl         for the kinds a level names (`efficiency.crawl`): the camera moved one game pixel, and the share of the piece's
                pixels that change beyond moving with it (a screen-anchored dither crawls; a piece that holds still does not)
  --board PPM   Board at this size, not the level's own fit (to compare line-ups with a level)
  --dusk T      measure at another hour (0 mid-afternoon, 1 night), into evidence/efficiency/<level>-dusk/
  drawn         tri/px counts only what is drawn at that zoom: of a piece swapped by zoom (an item's `lod`), one half
  earned        the share of the piece's pixels (with its outline) that differ by more than dE 15 (CIE Lab) from a 12-triangle
                box standing in the same place, painted with the piece's own top and side colours. earned_bands: against
                a box in three bands by height, each its own colour (36 triangles). Low means the triangles do not earn
                their pixels at that zoom: a box would do. earned_shape: the part of it that is silhouette (one covers, the
                other does not); the rest is paint and line inside both. px_per_tri_earned: earned pixels per triangle
  colours       distinct colours that survive (each 3% or more of the piece's pixels, after merging colours under dE 5)
  contrast      the luminance contrast (WCAG ratio, 1 to 21) between the lightest and darkest of the top 2 and the top 3 colours
  coherence     for a set of wood kinds (--wood, or the level's kinds marked `wood` or naming a `species`): how tightly their wood pixels
                cluster in CIE Lab, measured on the colours they are made of (lit by a flat white light). spread: the mean
                dE2000 of each kind's median colour from the set's median; ramp: the median dE2000 of every wood pixel to
                the nearest colour of the target species ramp (cottage/wood.json)

and per level and zoom: triangles and bytes per covered pixel and per earned pixel, beside a mid- to low-range phone's budget,
and sprite_mb: what every kind would hold as a lit sprite sheet (four views, this zoom only, as the toons are baked).

--look textured|flat|grain sets the wood's look for the whole level first (gallery/cottage-wood.js; pieces that pin a look
keep it) and writes to evidence/efficiency/<level>-<look>/.

Out: evidence/efficiency/<level>/efficiency.json (everything), table.md (the numbers), and pictures: <zoom>-lit.png and
<zoom>-heat.png (each piece coloured by its triangles per pixel: green under 0.25, yellow under 1, orange under 4, red 4
or more; the authored world in grey), earned.png (each kind's piece beside its box at Plan and Close).

--recognise is the hook for a later recognition score (a vision model naming the crop): it is given each kind's crop
and its answer is kept. Nothing calls a paid API by itself.
"""
import base64
import colorsys
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
sys.path.insert(0, HERE)
from test_walkabout import Page, PHONE  # noqa: E402
from test_cottage import SET  # noqa: E402

PHONE_BUDGET = {"triangles": 200000, "memory_mb": 70, "calls": 40}
HEALTHY_TRI_PX = 0.25

# The baselines' wood: the kinds that are made of wood, for the coherence score (a level may say its own with `species`)
WOOD = {
    "santa": ["dresser", "bench", "table-round", "chart-table", "sorting-table", "pigeonholes", "parcel-cupboard", "chart-cabinet",
              "workbench", "tool-wall", "woodpile", "figurine-shelf", "bedside-set", "bed-long", "daybed", "water-trough", "sleigh-stand", "shelf-board"],
    "pottery": ["woodpile", "workbench", "bench", "table-round", "chart-table", "dresser", "pot-wheel", "shelf-board", "boot-bench", "daybed"],
}


# ---------- colour ----------
def lab(r, g, b):
    def lin(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    R, G, B = lin(r), lin(g), lin(b)
    x, y, z = (0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.95047, 0.2126 * R + 0.7152 * G + 0.0722 * B, (0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def de2000(p, q):
    L1, a1, b1 = p
    L2, a2, b2 = q
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
    Cm = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7)))
    a1p, a2p = a1 * (1 + G), a2 * (1 + G)
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360
    h2p = math.degrees(math.atan2(b2, a2p)) % 360
    dL, dC = L2 - L1, C2p - C1p
    dh = 0 if C1p * C2p == 0 else (h2p - h1p if abs(h2p - h1p) <= 180 else (h2p - h1p - 360 if h2p > h1p else h2p - h1p + 360))
    dH = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2))
    Lm, Cmp = (L1 + L2) / 2, (C1p + C2p) / 2
    hm = h1p + h2p if C1p * C2p == 0 else ((h1p + h2p) / 2 if abs(h1p - h2p) <= 180 else ((h1p + h2p + 360) / 2 if h1p + h2p < 360 else (h1p + h2p - 360) / 2))
    T = 1 - 0.17 * math.cos(math.radians(hm - 30)) + 0.24 * math.cos(math.radians(2 * hm)) + 0.32 * math.cos(math.radians(3 * hm + 6)) - 0.20 * math.cos(math.radians(4 * hm - 63))
    SL = 1 + 0.015 * (Lm - 50) ** 2 / math.sqrt(20 + (Lm - 50) ** 2)
    SC, SH = 1 + 0.045 * Cmp, 1 + 0.015 * Cmp * T
    RT = -2 * math.sqrt(Cmp ** 7 / (Cmp ** 7 + 25 ** 7)) * math.sin(math.radians(60 * math.exp(-(((hm - 275) / 25) ** 2))))
    return math.sqrt((dL / SL) ** 2 + (dC / SC) ** 2 + (dH / SH) ** 2 + RT * (dC / SC) * (dH / SH))


def luminance(r, g, b):
    def lin(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(cols):
    ys = [luminance(*c[:3]) for c in cols]
    return (max(ys) + 0.05) / (min(ys) + 0.05) if ys else 1.0


def merged(colours, within=5.0):
    """Colours (r, g, b, n), most first, with any under dE `within` of a bigger one folded into it."""
    out = []
    for r, g, b, n in colours:
        L = lab(r, g, b)
        for o in out:
            if math.dist(o[4], L) < within:
                o[3] += n
                break
        else:
            out.append([r, g, b, n, L])
    return sorted(out, key=lambda o: -o[3])


def wood_like(L, greys=True):
    """Pixels that could be wood (browns and tans; with `greys`, the greys of weathered wood; paint is excluded): CIE Lab
    hue 15-105 degrees, or nearly grey."""
    l, a, b = L
    c, h = math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360
    return 8 <= l <= 92 and ((4 <= c <= 70 and 15 <= h <= 105) or (greys and c < 6))


def median_lab(samples):
    """samples: [(L, n)] -> the weighted per-channel median."""
    total = sum(n for _, n in samples)
    out = []
    for k in range(3):
        acc, half = 0, total / 2
        for L, n in sorted(samples, key=lambda s: s[0][k]):
            acc += n
            if acc >= half:
                out.append(L[k])
                break
    return tuple(out)


# ---------- the page ----------
def measure(level, port, views, zooms, earned, look=None, pairs=None, dusk=None, crawl=None):
    page = Page("http://localhost:%s/" % port, gpu=True)
    try:
        page.size(*PHONE)
        page.open("#/cottage/%s" % level)
        said = json.loads(page.until(SET, 120))
        presets = said.get("presets") or []
        if zooms:
            presets = [p for p in presets if p["id"] in zooms]
        if "--board" in sys.argv:   # Board at a given size (round four: the street's 8 px a metre, on a line-up that would fit another)
            board = int(sys.argv[sys.argv.index("--board") + 1])
            presets = [dict(p, ppm=board) if p["id"] == "board" else p for p in presets]
        options = {"views": views, "presets": presets, "earned": earned, "look": look, "pairs": pairs or [], "crawl": crawl or [], "ditherScreen": "--dither-screen" in sys.argv}
        if dusk is not None:
            options["dusk"] = dusk
        page.value("window.__efficiency = null; import('/cottage-efficiency.js').then((m) => m.measureLevel(document.querySelector('.cottage-page').cottage, %s))"
                   ".then((r) => { window.__efficiency = JSON.stringify(r); }, (e) => { window.__efficiency = JSON.stringify({ error: String(e.stack || e) }); }); 1" % json.dumps(options))
        got = json.loads(page.until("window.__efficiency", 3600))
        if got.get("error"):
            raise SystemExit("the page threw: " + got["error"])
        got["reading"] = {k: said.get(k) for k in ("memory", "calls", "triangles", "pixels", "zoom", "batches", "pieces", "sheet")}
        return got
    finally:
        page.close()


# ---------- the numbers ----------
def analyse(raw, wood, ramps):
    spans = raw["spans"]
    kinds = {}
    for k, s in enumerate(spans):
        kinds.setdefault(s["id"], []).append(k)
    world_tri = raw["world"]["triangles"]
    zooms = []
    for z in raw["zooms"]:
        nviews = len(z["views"])
        rows = {}
        for kind, members in kinds.items():
            first = spans[members[0]]
            tri = first["triangles"]
            geo_bytes = sum(spans[k]["geometry_bytes"] for k in members)
            texels = first["texels"]
            tile_bytes = (first["tile"][0] + 2) * (first["tile"][1] + 2) * 4 if texels else 0
            px_views, seen_views, earned, earned_b, shape, lit, alb, sprite = [], [], [], [], [], {}, {}, 0
            for v in z["views"]:
                pxs = [v["piece_px"][k] for k in members]
                shown = [p for p in pxs if p > 0]
                px_views.append(sum(pxs))
                seen_views.append(sum(shown) / len(shown) if shown else 0)
                e = v["earned"].get(kind)
                if e:
                    earned.append(e["earned"])
                    earned_b.append(e["earned_bands"])
                    shape.append(e["shape"])
                    sprite += e["crop"][0] * e["crop"][1] * 4   # a lit sprite of it, this view, at this zoom (RGBA: facing and palette, as the toons')
                for src, dst in ((v["lit"].get(kind), lit), (v["albedo"].get(kind), alb)):
                    for r, g, b, n in (src or {}).get("colours", []):
                        dst[(r, g, b)] = dst.get((r, g, b), 0) + n
            total_px = sum(px_views) / nviews        # every piece of the kind, a view on average
            mean_px = sum(seen_views) / nviews       # one piece that shows, a view on average
            pal = merged([(r, g, b, n) for (r, g, b), n in sorted(lit.items(), key=lambda x: -x[1])])
            tot = sum(p[3] for p in pal) or 1
            surviving = [p for p in pal if p[3] / tot >= 0.03]
            rows[kind] = {
                "count": len(members), "triangles": tri, "px": round(mean_px, 1), "px_all": round(total_px, 1),
                "tri_px": round(tri / mean_px, 3) if mean_px else None,
                "texel_px": round(texels / total_px, 2) if total_px and texels else 0,
                "bytes_px": round((geo_bytes + tile_bytes) / total_px, 1) if total_px else None,
                "earned": round(sum(earned) / len(earned), 3) if earned else None,
                "earned_bands": round(sum(earned_b) / len(earned_b), 3) if earned_b else None,
                "earned_shape": round(sum(shape) / len(shape), 3) if shape else None,
                "px_per_tri_earned": round(mean_px * (sum(earned) / len(earned)) / tri, 3) if earned and tri else None,
                "colours": len(surviving),
                "contrast_top2": round(contrast(pal[:2]), 2) if len(pal) >= 2 else 1.0,
                "contrast_top3": round(contrast(pal[:3]), 2) if len(pal) >= 3 else (round(contrast(pal[:2]), 2) if len(pal) >= 2 else 1.0),
                "top": ["#%02x%02x%02x" % tuple(p[:3]) for p in pal[:3]],
                "albedo": alb,
                "sprite_bytes": sprite * 4 // max(1, nviews),   # four views
                "segments": first.get("segments", 0),
                "crawl": round(sum(v["crawl"][kind]["share"] for v in z["views"] if kind in (v.get("crawl") or {})) / max(1, sum(1 for v in z["views"] if kind in (v.get("crawl") or {}))), 3) if any(kind in (v.get("crawl") or {}) for v in z["views"]) else None,
                "mesh": first["mesh"], "authored": first["authored"], "texels": texels, "geometry_bytes": geo_bytes, "tile_bytes": tile_bytes,
            }
        piece_tri = sum(spans[k]["triangles"] for k in range(len(spans)))
        # a piece swapped by zoom (gallery/cottage.js, an item's `lod`): only one half is drawn at a zoom; the other is
        # held and put away by the vertex shader, but never rasterised
        lod_from = raw.get("lod_from", 24)
        hidden = lambda s: (s.get("group") == 60 and z["ppm"] < lod_from) or (s.get("group") == 61 and z["ppm"] >= lod_from)
        drawn_tri = sum(s["triangles"] for s in spans if not hidden(s))
        pairs = {}
        for v in z["views"]:
            for key, got in (v.get("pairs") or {}).items():
                pairs.setdefault(key, []).append(got)
        pairs = {k: {"differ": round(sum(g["share"] for g in gs) / len(gs), 3), "shape": round(sum(g.get("shape", 0) for g in gs) / len(gs), 3), "a_px": round(sum(g["a_px"] for g in gs) / len(gs), 1), "b_px": round(sum(g["b_px"] for g in gs) / len(gs), 1)}
                 for k, gs in pairs.items()}
        piece_px = sum(r["px_all"] for r in rows.values())
        earned_px = sum(r["px_all"] * (r["earned"] if r["earned"] is not None else 1) for r in rows.values())
        all_bytes = sum(r["geometry_bytes"] + r["tile_bytes"] for r in rows.values())
        world_px = sum(v["world_px"] for v in z["views"]) / nviews
        zooms.append({
            "id": z["id"], "label": z["label"], "ppm": z["ppm"], "kinds": rows, "pairs": pairs,
            "level": {
                "piece_triangles": piece_tri, "piece_triangles_drawn": drawn_tri, "piece_px": round(piece_px), "earned_px": round(earned_px),
                "tri_per_px": round(drawn_tri / piece_px, 3) if piece_px else None,
                "tri_per_earned_px": round(drawn_tri / earned_px, 3) if earned_px else None,
                "bytes_per_px": round(all_bytes / piece_px, 1) if piece_px else None,
                "bytes_per_earned_px": round(all_bytes / earned_px, 1) if earned_px else None,
                "world_triangles": world_tri, "world_px": round(world_px),
                "sprite_mb": round(sum(r["sprite_bytes"] for r in rows.values()) / 1e6, 2),   # every kind as a lit sprite, four views, this zoom only
                "world_tri_per_px": round(world_tri / world_px, 3) if world_px else None,
                "unhealthy_kinds": sorted([k for k, r in rows.items() if r["tri_px"] and r["tri_px"] > HEALTHY_TRI_PX]),
            },
        })
    out = {"look": raw.get("look"), "level": raw["level"], "name": raw["name"], "views": raw["views"], "seconds": raw.get("seconds"), "zooms": zooms,
           "budget": {"page": raw.get("reading"), "phone": PHONE_BUDGET}}
    out["coherence"] = coherence(zooms, wood, ramps)
    for z in zooms:
        for r in z["kinds"].values():
            r.pop("albedo", None)
    return out


def coherence(zooms, groups, ramps):
    """How tightly each group of wood kinds (one species, or "all") clusters, at the closest zoom measured."""
    if not groups:
        return None
    z = max(zooms, key=lambda z: z["ppm"])
    got = {name: cohere(z, kinds, name, ramps) for name, kinds in groups.items()}
    return {"zoom": z["id"], "groups": {k: v for k, v in got.items() if v}}


def cohere(z, wood, species, ramps):
    greys = species in ("weathered", "all")
    paint = species.startswith("painted")
    per = {}
    pooled = []
    kept_share = {}
    for kind in wood:
        r = z["kinds"].get(kind)
        if not r:
            continue
        samples, total = [], 0
        for (rr, g, b), n in r["albedo"].items():
            total += n
            L = lab(rr, g, b)
            if paint or wood_like(L, greys):   # paint is all the piece is
                samples.append((L, n))
        if not samples:
            continue
        kept_share[kind] = round(sum(n for _, n in samples) / total, 2)
        per[kind] = median_lab(samples)
        pooled += samples
    if not per:
        return None
    centre = median_lab([(L, 1) for L in per.values()])
    spread = {k: round(de2000(L, centre), 1) for k, L in per.items()}
    pairs = [de2000(per[a], per[b]) for i, a in enumerate(per) for b in list(per)[i + 1:]]
    total = sum(n for _, n in pooled)
    sd = [math.sqrt(sum(n * (L[k] - sum(m * M[k] for M, m in pooled) / total) ** 2 for L, n in pooled) / total) for k in range(3)]
    ramp_fit = {}
    for name, ramp in ramps.items():
        labs = [lab(*[int(c[i:i + 2], 16) for i in (1, 3, 5)]) for c in ramp]
        ds = sorted((min(de2000(L, R) for R in labs), n) for L, n in pooled)
        acc, med = 0, None
        for d, n in ds:
            acc += n
            if acc >= total / 2:
                med = d
                break
        ramp_fit[name] = round(med, 1)
    return {
        "kinds": list(per), "wood_share": kept_share,
        "median": ["%.1f" % v for v in centre], "spread_mean_de": round(sum(spread.values()) / len(spread), 1), "spread_max_de": max(spread.values()),
        "pairwise_max_de": round(max(pairs), 1) if pairs else 0, "per_kind_de": spread,
        "pixel_sd_lab": [round(v, 1) for v in sd],
        "ramp_median_de": ramp_fit, "target": species, "target_de": ramp_fit.get(species),
        "best_species": min(ramp_fit, key=ramp_fit.get) if ramp_fit else None,
    }


# ---------- writing it down ----------
def table(out):
    lines = ["# Efficiency: %s" % out["name"], "",
             "Measured by `scripts/cottage/efficiency.py` (definitions in its docstring and `evidence/efficiency/README.md`), views %s, "
             "mid-afternoon, ground floor cut away, toons left out. %s s." % (",".join(map(str, out["views"])), round(out["seconds"] or 0)), ""]
    page = out["budget"]["page"] or {}
    mem = (page.get("memory") or {}).get("total")
    lines += ["**Budget (the page's own reading, phone size):** %s triangles drawn of %s, %s MB of %s, %s draws of %s." % (
        "{:,}".format(page.get("triangles") or 0), "{:,}".format(PHONE_BUDGET["triangles"]), "%.1f" % mem if mem else "?", PHONE_BUDGET["memory_mb"], page.get("calls"), PHONE_BUDGET["calls"]), ""]
    lines += ["## The level, zoom by zoom", "",
              "| Zoom | ppm | piece triangles | piece px | tri/px | earned px | tri/earned px | bytes/px | bytes/earned px | world tri/px | kinds over 0.25 tri/px |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for z in out["zooms"]:
        L = z["level"]
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %d of %d |" % (
            z["label"], z["ppm"], "{:,}".format(L["piece_triangles"]), "{:,}".format(L["piece_px"]), L["tri_per_px"], "{:,}".format(L["earned_px"]),
            L["tri_per_earned_px"], L["bytes_per_px"], L["bytes_per_earned_px"], L["world_tri_per_px"], len(L["unhealthy_kinds"]), len(z["kinds"])))
    for z in out["zooms"]:
        lines += ["", "## %s (%s px/m): per kind" % (z["label"], z["ppm"]), "",
                  "| Kind | n | tris | px (one) | tri/px | texel/px | bytes/px | earned (shape) | earned (bands) | earned px/tri | colours | contrast 2/3 | top colours |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for kind, r in sorted(z["kinds"].items(), key=lambda kv: -(kv[1]["tri_px"] or 0)):
            pct = lambda v: "-" if v is None else "%d%%" % round(v * 100)
            lines.append("| %s%s | %d | %s | %s | %s | %s | %s | %s (%s) | %s | %s | %d | %s / %s | %s |" % (
                kind, "" if r["mesh"] else " (%s)" % (r["authored"] or "authored"), r["count"], "{:,}".format(r["triangles"]), r["px"], r["tri_px"], r["texel_px"], r["bytes_px"],
                pct(r["earned"]), pct(r["earned_shape"]), pct(r["earned_bands"]), r["px_per_tri_earned"], r["colours"], r["contrast_top2"], r["contrast_top3"], " ".join(r["top"])))
    if any(z.get("pairs") for z in out["zooms"]):
        keys = list(next(z["pairs"] for z in out["zooms"] if z.get("pairs")))
        lines += ["", "## Pairs: two builds of one piece, the share of pixels that differ visibly (dE 15); in brackets, the part that is silhouette (one covers, the other does not)", "",
                  "| First | Second | " + " | ".join("%s (%s)" % (z["label"], z["ppm"]) for z in out["zooms"]) + " |", "|---|---|" + "---|" * len(out["zooms"])]
        for k in keys:
            a, b = k.split("|")
            lines.append("| %s | %s | %s |" % (a, b, " | ".join("%d%% (%d%%)" % (round(z["pairs"][k]["differ"] * 100), round(z["pairs"][k]["shape"] * 100)) if k in z.get("pairs", {}) else "-" for z in out["zooms"])))
    co = out.get("coherence")
    for name, c in (co or {}).get("groups", {}).items():
        lines += ["", "## Wood coherence: %s (at %s)" % (name, co["zoom"]), "",
                  "Kinds: %s." % ", ".join(c["kinds"]), "",
                  "- spread: each kind's median wood colour from the set's median, mean **dE2000 %s**, worst %s; worst pair %s" % (c["spread_mean_de"], c["spread_max_de"], c["pairwise_max_de"]),
                  "- every wood pixel's spread (L*, a*, b* standard deviation): %s" % ", ".join(map(str, c["pixel_sd_lab"])),
                  "- the median distance of a wood pixel to the nearest colour of each species ramp (dE2000): %s; best fit %s" % (
                      ", ".join("%s %s" % kv for kv in c["ramp_median_de"].items()), c["best_species"]),
                  "- per kind: %s" % ", ".join("%s %s" % kv for kv in c["per_kind_de"].items())]
    return "\n".join(lines) + "\n"


def save_png(path, url):
    with open(path, "wb") as f:
        f.write(base64.b64decode(url.split(",", 1)[1]))


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        print(__doc__)
        sys.exit(2)
    level = args[0]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    port = opt("--port", "8074")
    views = [int(v) for v in opt("--views", "0,1,2,3").split(",")]
    zooms = opt("--zooms", None)
    zooms = zooms.split(",") if zooms else None
    out_dir = os.path.join(opt("--out", os.path.join(REPO, "evidence", "efficiency")), level)
    os.makedirs(out_dir, exist_ok=True)
    level_doc = json.load(open(os.path.join(REPO, "cottage", "levels", level + ".json")))
    wood = opt("--wood", None)
    if wood:
        groups = {"all": wood.split(",")}
    else:
        # the level's wood kinds, grouped by the species each is (its own, the one it is pinned to, or its recipe's)
        groups, recipes = {}, level_doc.get("joinery") or {}
        for k, v in (level_doc.get("kinds") or {}).items():
            if not (v.get("wood") or v.get("species")):
                continue
            if v.get("mesh") and not os.path.exists(os.path.join(REPO, "cottage", "meshes", v["mesh"] + ".glb")):
                continue   # a greybox until its mesh is made: its colour is a stand-in, not wood
            sp = v.get("pin_species") or v.get("species") or (recipes.get(v["joinery"], {}).get("species") if isinstance(v.get("joinery"), str) else None) or "all"
            groups.setdefault(sp, []).append(k)   # (a paint is its own group: painted:cream is not the navy)
        if groups:
            groups["all"] = [k for ks in list(groups.values()) for k in ks]
        else:
            groups = {"all": WOOD.get(level, [])}
    wood_doc = json.load(open(os.path.join(REPO, "cottage", "wood.json"))) if os.path.exists(os.path.join(REPO, "cottage", "wood.json")) else {"species": {}}
    ramps = {k: v["ramp"] for k, v in wood_doc.get("species", {}).items() if not v.get("material")}
    ramps.update({"%s:%s" % (k, paint): r for k, v in wood_doc.get("species", {}).items() for paint, r in (v.get("paints") or {}).items()})

    look = opt("--look", None)
    if look:
        out_dir = out_dir + "-" + look
        os.makedirs(out_dir, exist_ok=True)
    if "--dither-screen" in args:   # the lattice cards' old dither (held by the screen), to measure its crawl
        out_dir = out_dir + "-screen-dither"
        os.makedirs(out_dir, exist_ok=True)
    dusk = opt("--dusk", None)
    if dusk is not None:   # the same, at another hour (0 mid-afternoon to 1 night): the lamps on, the cards lit by them
        out_dir = out_dir + "-dusk"
        os.makedirs(out_dir, exist_ok=True)
        dusk = float(dusk)
    raw = measure(level, port, views, zooms, "--no-earned" not in args, look, (level_doc.get("efficiency") or {}).get("pairs"), dusk, (level_doc.get("efficiency") or {}).get("crawl"))
    for zid, pics in raw.pop("pictures", {}).items():
        save_png(os.path.join(out_dir, "%s-lit.png" % zid), pics["lit"])
        save_png(os.path.join(out_dir, "%s-heat.png" % zid), pics["heat"])
    sheet = raw.pop("sheet", None)
    pairs_sheet = raw.pop("pairs_sheet", None)
    if pairs_sheet:
        save_png(os.path.join(out_dir, "pairs.png"), pairs_sheet)
    if sheet:
        save_png(os.path.join(out_dir, "earned.png"), sheet)
    out = analyse(raw, groups, ramps)
    hook = opt("--recognise", None)
    if hook:   # later: a vision model names each crop; nothing here calls one by itself
        out["recognition"] = {"hook": hook, "answers": {}}
        if sheet:
            out["recognition"]["answers"]["earned.png"] = subprocess.run(hook.format(png=os.path.join(out_dir, "earned.png")), shell=True, capture_output=True, text=True).stdout.strip()
    json.dump(out, open(os.path.join(out_dir, "efficiency.json"), "w"), indent=1)
    open(os.path.join(out_dir, "table.md"), "w").write(table(out))
    print("EFFICIENCY %s%s in %ds" % (level, " (look: %s)" % look if look else "", out["seconds"] or 0))
    for z in out["zooms"]:
        L = z["level"]
        print("  %-7s %3s px/m  pieces %7s tris over %8s px: %6s tri/px, %6s tri/earned px, %7s bytes/px; %d of %d kinds over %.2f" % (
            z["label"], z["ppm"], "{:,}".format(L["piece_triangles"]), "{:,}".format(L["piece_px"]), L["tri_per_px"], L["tri_per_earned_px"], L["bytes_per_px"],
            len(L["unhealthy_kinds"]), len(z["kinds"]), HEALTHY_TRI_PX))
    for name, c in (out.get("coherence") or {}).get("groups", {}).items():
        print("  wood coherence, %-9s %2d kinds: spread dE %4s (worst %4s), pixel sd %s, to its ramp %s, best fit %s" % (
            name, len(c["kinds"]), c["spread_mean_de"], c["spread_max_de"], c["pixel_sd_lab"], c["target_de"], c["best_species"]))
    print("  -> %s" % os.path.relpath(out_dir, REPO))


if __name__ == "__main__":
    main()
