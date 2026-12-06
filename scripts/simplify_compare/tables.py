"""The numbers behind evidence/simplify/report.md, framed as stage 1 (how the triangles are cut) x stage 2 (the colour).
Reads manifest.json only; prints Markdown and writes evidence/simplify/results.csv. Plain python3.

    python3 scripts/simplify_compare/tables.py > tables.md
"""
import csv
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run  # noqa: E402

man = json.load(open(os.path.join(run.EVID, "manifest.json")))
rows = man["results"]
GOOD = ["troll-sheet", "mrs-claus-standing", "ship"]       # the voxel skin is sound
BROKEN = ["bunk-bed", "washstand", "boulder"]             # the voxel skin is hollow sleeves (raw mesh not watertight)
ALL = ["mrs-claus-standing", "bunk-bed", "washstand", "boulder", "troll-sheet", "ship"]
S1 = ["auto-quadriflow", "auto-collapse", "solid-quadriflow", "solid-collapse", "solid-meshopt", "solid-meshopt-reg", "solid-meshopt-sloppy",
      "raw-meshopt", "raw-meshopt-permissive", "raw-meshopt-sloppy"]
OLD = ["skin-quadriflow", "skin-collapse", "skin-meshopt", "skin-meshopt-reg", "skin-meshopt-sloppy"]
COLS = ["input", "method", "stage1", "stage2", "stage1_variant", "stage1_actual", "target", "triangles", "reached", "seconds", "bytes",
        "error_mean_pct", "error_p95_pct", "error_back_mean_pct", "error_back_p95_pct", "error_all_mean_pct", "iou", "iou_min", "quads_pct",
        "regular_valence_pct", "valence_rms", "slivers_pct", "mean_min_angle", "degenerate", "nonmanifold", "boundary_edges", "loose", "shape_got", "failed"]
with open(os.path.join(run.EVID, "results.csv"), "w", newline="") as f:
    wr = csv.DictWriter(f, COLS, extrasaction="ignore")
    wr.writeheader()
    wr.writerows(rows)


def fmt(v, nd=2):
    if v is None:
        return "–"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, int):
        return "{:,}".format(v)
    return ("{:,.%df}" % nd).format(v)


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def pick(stage1, stage2, t, inputs, variant=None):
    """The main result per input for a stage1 x stage2 cell (no variants: the clean.py-faithful one)."""
    out = []
    for r in rows:
        if r["stage1"] == stage1 and r["stage2"] == stage2 and r["target"] == t and r["input"] in inputs and r.get("stage1_variant") == variant:
            out.append(r)
    return out


def shape_rows(t, inputs, title, s1list=None):
    print("\n#### %s, %s-triangle target (medians over %s)\n" % (title, "{:,}".format(t), ", ".join(inputs)))
    print("| stage 1 | ran | reached target | triangles | reduce s | error mean / p95 % | back mean / p95 % | IoU (worst view) | quads % | regular valence % | slivers % | non-manifold | loose parts |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for s1 in (s1list or S1):
        variant = None
        stage2 = "picture" if s1.startswith("raw") else "shape"
        rs = pick(s1.rstrip("*"), stage2, t, inputs, variant)
        if not rs:
            continue
        ok = [r for r in rs if not r["failed"] and r.get("error_mean_pct") is not None]
        ran = sum(1 for r in rs if not r["failed"])
        print("| %s | %d/%d | %d/%d | %s | %s | %s / %s | %s / %s | %s (%s) | %s | %s | %s | %s | %s |" % (
            s1, ran, len(rs), sum(1 for r in rs if r["reached"]), len(rs), fmt(med([r["triangles"] for r in ok]), 0),
            fmt(med([r.get("simplify_seconds", r["seconds"]) for r in ok]), 3),
            fmt(med([r["error_mean_pct"] for r in ok]), 3), fmt(med([r["error_p95_pct"] for r in ok]), 2),
            fmt(med([r["error_back_mean_pct"] for r in ok]), 3), fmt(med([r["error_back_p95_pct"] for r in ok]), 2),
            fmt(med([r["iou"] for r in ok]), 3), fmt(min([r["iou_min"] for r in ok], default=None), 3),
            fmt(med([r["quads_pct"] for r in ok]), 0), fmt(med([r.get("regular_valence_pct") for r in ok]), 0), fmt(med([r["slivers_pct"] for r in ok]), 1),
            fmt(med([r["nonmanifold"] for r in ok]), 0), fmt(med([r["loose"] for r in ok]), 0)))


def combo_rows(t, inputs, title, s1list=None):
    print("\n#### %s, %s-triangle target (medians over %s)\n" % (title, "{:,}".format(t), ", ".join(inputs)))
    print("| stage 1 | stage 2 | made | triangles | end-to-end s | of which bake s | GLB KB | error mean / p95 % | IoU (worst view) | slivers % |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for s1 in (s1list or S1):
        variant = None
        for s2 in ("picture", "painted"):
            rs = pick(s1.rstrip("*"), s2, t, inputs, variant)
            if not rs:
                continue
            ok = [r for r in rs if not r["failed"]]
            print("| %s | %s | %d/%d | %s | %s | %s | %s | %s / %s | %s (%s) | %s |" % (
                s1, s2, len(ok), len(rs), fmt(med([r["triangles"] for r in ok]), 0), fmt(med([r["seconds"] for r in ok]), 1),
                fmt(med([(r.get("stages") or {}).get("bake") for r in ok]), 1), fmt(med([r["bytes"] / 1024 if r["bytes"] else None for r in ok]), 0),
                fmt(med([r["error_mean_pct"] for r in ok]), 3), fmt(med([r["error_p95_pct"] for r in ok]), 2),
                fmt(med([r["iou"] for r in ok]), 3), fmt(min([r["iou_min"] for r in ok if r["iou_min"] is not None], default=None), 3),
                fmt(med([r["slivers_pct"] for r in ok]), 1)))


def per_input(t, combos):
    print("\n#### Every input at %s triangles: error mean %% · IoU · triangles reached\n" % "{:,}".format(t))
    print("| input | " + " | ".join("%s / %s" % c for c in combos) + " |")
    print("|---|" + "---|" * len(combos))
    for inp in man["inputs"]:
        cells = []
        for s1, s2 in combos:
            rs = pick(s1, s2, t, [inp["id"]])
            r = rs[0] if rs else None
            if r is None:
                cells.append("–")
            elif r["failed"]:
                cells.append("refused" if "QuadriFlow" in r["failed"] else "failed")
            else:
                note = " (collapse)" if r.get("stage1_actual") == "skin-collapse" else ""
                cells.append("%s · %s · %s%s%s" % (fmt(r["error_mean_pct"], 3), fmt(r["iou"], 3), fmt(r["triangles"]), "" if r["reached"] else " **short**", note))
        print("| %s%s | %s |" % (inp["id"], "" if inp.get("skin_ok", True) else " (broken skin)", " | ".join(cells)))


def stage_table(t):
    print("\n#### clean.py stage times at %s triangles, seconds (median over all 6 inputs; end-to-end = the whole Blender run)\n" % "{:,}".format(t))
    print("| route | end-to-end | skin | reduce | unwrap | bake | export | bake share of the stages | shape it actually got |")
    print("|---|---|---|---|---|---|---|---|---|")
    for mid in ["U-collapse-painted", "U-quadriflow-painted", "U-collapse-hq", "U-quadriflow-hq", "S-quadriflow-painted", "S-collapse-painted", "S-meshopt-painted", "S-meshopt-reg-painted", "S-meshopt-sloppy-painted",
                "C-permissive-painted", "C-sloppy-painted", "S-collapse-hq", "C-permissive-hq", "S-collapse-lite", "C-permissive-lite", "B-clean-quad", "B-clean-smooth", "B-clean-meshopt", "B-clean-meshopt-reg"]:
        rs = [r for r in rows if r["method"] == mid and r["target"] == t and r.get("stages")]
        if not rs:
            continue
        st = {k: med([r["stages"].get(k) for r in rs]) for k in ("skin", "reduce", "unwrap", "bake", "export")}
        share = med([r["stages"]["bake"] / sum(r["stages"].values()) * 100 for r in rs])
        shapes = {}
        for r in rs:
            shapes[r.get("shape_got")] = shapes.get(r.get("shape_got"), 0) + 1
        skins = {}
        for r in rs:
            if r.get("skin_used"):
                skins[r["skin_used"]] = skins.get(r["skin_used"], 0) + 1
        print("| %s%s | %s | %s | %s | %s | %s | %s | %s%% | %s |" % (mid, " (retired: voxel skin)" if mid.startswith("B-clean") else (" (skin: %s)" % ", ".join("%s x%d" % kv for kv in skins.items()) if mid.startswith("U-") else ""), fmt(med([r["seconds"] for r in rs]), 1), *(fmt(st[k], 2) for k in ("skin", "reduce", "unwrap", "bake", "export")),
                                                              fmt(share, 0), ", ".join("%s x%d" % (k, v) for k, v in shapes.items())))


def skins_table():
    print("\n#### The two skins, each against the raw mesh in both directions (% of the diagonal) and by outline\n")
    print("| input | skin | auto keeps the voxel skin? | build s | triangles | raw->skin mean / p95 | skin->raw mean / p95 | IoU (worst view) | pieces |")
    print("|---|---|---|---|---|---|---|---|---|")
    for inp in man["inputs"]:
        k = inp.get("skins")
        if not k:
            continue
        for kind in ("voxel", "solid"):
            v = k[kind]
            keep = ("yes" if k["voxel"]["sound"] else "no (%s pieces, %s%% squashed, %s tiny edges)" % (k["voxel"]["check"]["pieces"], k["voxel"]["check"]["squashed_pct"], fmt(k["voxel"]["check"]["edges_under_1e-4"]))) if kind == "voxel" else ""
            print("| %s | %s | %s | %s | %s | %s / %s | %s / %s | %s (%s) | %s |" % (inp["id"] if kind == "voxel" else "", kind, keep, fmt(v["seconds"], 1), fmt(v["triangles"]),
                  fmt(v["raw_to_skin_mean_pct"], 3), fmt(v["raw_to_skin_p95_pct"], 2), fmt(v["skin_to_raw_mean_pct"], 3), fmt(v["skin_to_raw_p95_pct"], 2),
                  fmt(v["iou"], 3), fmt(v["iou_min"], 3), fmt(v["pieces"])))


print("## Inputs\n")
print("| input | kind | raw triangles | voxel skin triangles | voxel skin sound? | solid skin triangles (pieces, squashed %) |")
print("|---|---|---|---|---|---|")
for inp in man["inputs"]:
    si = inp.get("skin_solid_info") or {}
    print("| %s | %s | %s | %s | %s | %s |" % (inp["id"], inp.get("kind", ""), fmt(inp["triangles"]), fmt(inp.get("skin_triangles")),
                                          "yes" if inp.get("skin_ok", True) else "no: " + inp.get("skin_problem", ""),
                                          ("%s (%s, %s%%)" % (fmt(si.get("triangles")), si.get("pieces"), si.get("squashed_pct"))) if si else "–"))
def leaderboard(t):
    print("\n#### Leaderboard at %s triangles: every live stage 1 x stage 2 with results on all six inputs, by median error (raw->mesh mean)\n" % "{:,}".format(t))
    print("| # | stage 1 | stage 2 | error mean / p95 % | worst input's mean % | IoU (worst view) | triangles | slivers % | quads % | end-to-end s | GLB KB |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    board = []
    for s1 in S1:
        for s2 in ("shape", "picture", "painted", "painted-lite", "painted-hq"):
            rs = [r for r in rows if r["stage1"] == s1 and r["stage2"] == s2 and r["target"] == t and not r.get("retired") and not r.get("stage1_variant")]
            ok = [r for r in rs if not r["failed"] and r.get("error_mean_pct") is not None]
            if len(ok) < 6:
                continue
            board.append((med([r["error_mean_pct"] for r in ok]), s1, s2, ok))
    for i, (e, s1, s2, ok) in enumerate(sorted(board, key=lambda b: b[0])):
        print("| %d | %s | %s | %s / %s | %s | %s (%s) | %s | %s | %s | %s | %s |" % (
            i + 1, s1, s2, fmt(e, 3), fmt(med([r["error_p95_pct"] for r in ok]), 2), fmt(max(r["error_mean_pct"] for r in ok), 3),
            fmt(med([r["iou"] for r in ok]), 3), fmt(min(r["iou_min"] for r in ok), 3), fmt(med([r["triangles"] for r in ok]), 0),
            fmt(med([r["slivers_pct"] for r in ok]), 1), fmt(med([r["quads_pct"] for r in ok]), 0), fmt(med([r["seconds"] for r in ok]), 1),
            fmt(med([r["bytes"] / 1024 if r["bytes"] else None for r in ok]), 0)))


skins_table()
for t in man["targets"]:
    leaderboard(t)
for t in man["targets"]:
    shape_rows(t, ALL, "Stage 1, all six inputs")
for t in man["targets"]:
    combo_rows(t, ALL, "Stage 1 x stage 2, all six inputs")
for t in man["targets"]:
    stage_table(t)
combos = [("solid-quadriflow", "painted"), ("solid-collapse", "painted"), ("solid-meshopt", "painted"), ("solid-meshopt-reg", "painted"),
          ("raw-meshopt-permissive", "picture"), ("raw-meshopt-permissive", "painted"), ("raw-meshopt-sloppy", "painted")]
for t in man["targets"]:
    per_input(t, combos)
print("\n### Retired: the old voxel skin (clean.py before 2026-12-05), for reference\n")
shape_rows(5000, GOOD, "Old voxel skin, stage 1, the three inputs where it was sound", OLD)
shape_rows(5000, BROKEN, "Old voxel skin, stage 1, the three inputs where it broke", OLD)


def stage2_table(t):
    print("\n#### Stage 2 settings at %s triangles: painted (512 px, unwrap 80, margin 2.5) vs painted-lite (512 px, unwrap 89, margin 1.5) vs painted-hq (1,024 px, 2,048 bake, unwrap 89, margin 1.5, 64 AO samples); medians over the inputs each has\n" % "{:,}".format(t))
    print("| stage 1 | stage 2 | made | picture used % | GLB KB | bake s | end-to-end s |")
    print("|---|---|---|---|---|---|---|")
    for s1 in S1:
        for s2 in ("picture", "painted", "painted-lite", "painted-hq"):
            rs = [r for r in rows if r["stage1"] == s1 and r["stage2"] == s2 and r["target"] == t and not r["failed"] and not r.get("retired")]
            if not rs:
                continue
            print("| %s | %s | %d | %s | %s | %s | %s |" % (s1, s2, len(rs), fmt(med([r.get("uv_used_pct") for r in rs]), 0),
                                                       fmt(med([r["bytes"] / 1024 if r["bytes"] else None for r in rs]), 0),
                                                       fmt(med([(r.get("stages") or {}).get("bake") for r in rs]), 1), fmt(med([r["seconds"] for r in rs]), 1)))


stage2_table(5000)
