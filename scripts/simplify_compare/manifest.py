"""Writes evidence/simplify/manifest.json and the GLBs it points to (evidence/simplify/models/<input>/), for the
side-by-side 3D comparison page. Plain python3; calls node for the GLB conversions. Safe to run at any time: it
lists whatever results exist so far (a missing measure is null), so run.py calls it after every step.

    python3 scripts/simplify_compare/manifest.py

Every model is in the raw mesh's own frame (clean.py's results are moved back from the floor), so one camera
fits all panels. No Draco, no meshopt compression: plain glTF binaries any GLTFLoader opens.
"""
import array
import json
import os
import shutil
import struct
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run  # noqa: E402  (INPUTS, TARGETS, paths)

HERE = run.HERE
MODELS = os.path.join(run.EVID, "models")
METHODS = [
    ("A-quadriflow", "A", "qf", "QuadriFlow on the skin", "Blender's QuadriFlow at target/2 quads on clean.py's prepared skin (voxel remesh 200, smooth, shrinkwrap), as clean.py --shape quad does"),
    ("A-quadriflow-first", "A", "qfpre", "QuadriFlow first, then shrinkwrap (supplementary)", "QuadriFlow on the voxel remesh before clean.py's smoothing and shrinkwrap, then shrinkwrapped onto the raw mesh (as retopo.py orders it); added because QuadriFlow refuses most shrinkwrapped skins"),
    ("A-quadriflow-v120", "A", "qf120", "QuadriFlow on a voxels-120 skin", "as A-quadriflow but on a skin made at --voxels 120 (the dollhouse's setting) instead of 200; a coarser skin, so it is not the same input as the other A methods"),
    ("A-decimate", "A", "dec", "Decimate on the skin", "Blender's collapse Decimate, one pass to the target, on the same skin, as clean.py --shape smooth does"),
    ("A-simplify", "A", "mo", "meshopt simplify on the skin", "meshoptimizer 1.3.0 simplify (no flags, no error cap) on the same skin"),
    ("A-regularize", "A", "moreg", "meshopt simplify +Regularize on the skin", "meshoptimizer simplify with the Regularize flag (more even triangles) on the same skin"),
    ("A-sloppy", "A", "sloppy", "meshopt simplifySloppy on the skin", "meshoptimizer simplifySloppy (grid clustering, ignores topology) on the same skin, re-asked until near the target"),
    ("B-clean-quad", "B", "clean-quad", "clean.py quad (pipeline)", "the full pipeline: clean.py --shape quad --look painted --tex 512 --voxels 200; new unwrap, baked 512 px picture. Quads are QuadriFlow's (the GLB stores them as triangle pairs)"),
    ("B-clean-smooth", "B", "clean-smooth", "clean.py smooth (pipeline)", "the full pipeline: clean.py --shape smooth --look painted --tex 512 --voxels 200; Decimate, new unwrap, baked 512 px picture"),
    ("B-clean-meshopt", "B", "clean-meshopt", "clean.py with meshopt (pipeline)", "the full pipeline with its reduce step swapped: clean.py --shape smooth --reducer meshopt (meshoptimizer simplify on the same skin), same unwrap and painted 512 px bake"),
    ("B-clean-meshopt-reg", "B", "clean-meshopt-reg", "clean.py with meshopt +Regularize (pipeline)", "as B-clean-meshopt with simplify's Regularize flag (more even triangles): clean.py --reducer meshopt-regularize"),
    ("C-permissive-painted", "B", "cpaint-perm", "meshopt +Permissive on the raw file, painted rebake", "B-permissive's mesh, unwrapped afresh and given clean.py's painted 512 px bake from the raw mesh (clean.py --low)"),
    ("C-sloppy-painted", "B", "cpaint-sloppy", "meshopt sloppy on the raw file, painted rebake", "B-sloppy's mesh, unwrapped afresh and given clean.py's painted 512 px bake from the raw mesh (clean.py --low)"),
    ("S-quadriflow", "S", "qf", "QuadriFlow on the solid skin", "Blender's QuadriFlow at target/2 quads on solid_skin.py's skin (flood-filled, no shrinkwrap)"),
    ("S-collapse", "S", "dec", "Decimate on the solid skin", "one collapse Decimate pass on the solid skin"),
    ("S-meshopt", "S", "mo", "meshopt simplify on the solid skin", "meshoptimizer simplify (no flags) on the solid skin"),
    ("S-meshopt-reg", "S", "moreg", "meshopt simplify +Regularize on the solid skin", "meshoptimizer simplify with Regularize on the solid skin"),
    ("S-meshopt-sloppy", "S", "sloppy", "meshopt simplifySloppy on the solid skin", "meshoptimizer simplifySloppy on the solid skin, re-asked until near the target"),
    ("S-quadriflow-painted", "S", "qf-painted", "QuadriFlow on the solid skin, painted (clean.py)", "clean.py end to end: --skin solid --shape quad --look painted --tex 512 --voxels 200"),
    ("S-collapse-painted", "S", "dec-painted", "Decimate on the solid skin, painted (clean.py)", "clean.py end to end: --skin solid --shape smooth --look painted --tex 512 --voxels 200"),
    ("S-meshopt-painted", "S", "mo-painted", "meshopt on the solid skin, painted (clean.py)", "clean.py end to end: --skin solid --shape smooth --reducer meshopt --look painted --tex 512 --voxels 200"),
    ("S-meshopt-reg-painted", "S", "moreg-painted", "meshopt +Regularize on the solid skin, painted (clean.py)", "clean.py end to end: --skin solid --reducer meshopt-regularize --look painted --tex 512 --voxels 200"),
    ("S-meshopt-sloppy-painted", "S", "sloppy-painted", "meshopt sloppy on the solid skin, painted", "S-meshopt-sloppy's mesh through clean.py's painted 512 px bake (clean.py --low)"),
    ("S-quadriflow-hq", "H", "S/qf-hq", "QuadriFlow on the solid skin, painted HQ", "S-quadriflow's mesh, clean.py --low with --tex 1024 --bake 2048 --unwrap 89 --margin 1.5 --ao-samples 64"),
    ("S-collapse-hq", "H", "S/dec-hq", "Decimate on the solid skin, painted HQ", "S-collapse's mesh, clean.py --low, painted HQ (1024 px)"),
    ("S-meshopt-hq", "H", "S/mo-hq", "meshopt on the solid skin, painted HQ", "S-meshopt's mesh, clean.py --low, painted HQ (1024 px)"),
    ("S-meshopt-reg-hq", "H", "S/moreg-hq", "meshopt +Regularize on the solid skin, painted HQ", "S-meshopt-reg's mesh, clean.py --low, painted HQ (1024 px)"),
    ("S-meshopt-sloppy-hq", "H", "S/sloppy-hq", "meshopt sloppy on the solid skin, painted HQ", "S-meshopt-sloppy's mesh, clean.py --low, painted HQ (1024 px)"),
    ("C-permissive-hq", "H", "B/cpaint-perm-hq", "meshopt +Permissive on the raw file, painted HQ", "B-permissive's mesh, clean.py --low, painted HQ (1024 px)"),
    ("C-sloppy-hq", "H", "B/cpaint-sloppy-hq", "meshopt sloppy on the raw file, painted HQ", "B-sloppy's mesh, clean.py --low, painted HQ (1024 px)"),
    ("S-collapse-lite", "H", "S/dec-lite", "Decimate on the solid skin, painted, unwrap 89 / margin 1.5", "S-collapse's mesh, clean.py --low, the standard 512 px painted bake with only --unwrap 89 --margin 1.5 changed"),
    ("S-quadriflow-lite", "H", "S/qf-lite", "QuadriFlow on the solid skin, painted, unwrap 89 / margin 1.5", "S-quadriflow's mesh, clean.py --low, 512 px painted with --unwrap 89 --margin 1.5"),
    ("S-meshopt-lite", "H", "S/mo-lite", "meshopt on the solid skin, painted, unwrap 89 / margin 1.5", "S-meshopt's mesh, clean.py --low, 512 px painted with --unwrap 89 --margin 1.5"),
    ("S-meshopt-reg-lite", "H", "S/moreg-lite", "meshopt +Regularize on the solid skin, painted, unwrap 89 / margin 1.5", "S-meshopt-reg's mesh, clean.py --low, 512 px painted with --unwrap 89 --margin 1.5"),
    ("S-meshopt-sloppy-lite", "H", "S/sloppy-lite", "meshopt sloppy on the solid skin, painted, unwrap 89 / margin 1.5", "S-meshopt-sloppy's mesh, clean.py --low, 512 px painted with --unwrap 89 --margin 1.5"),
    ("C-sloppy-lite", "H", "B/cpaint-sloppy-lite", "meshopt sloppy on the raw file, painted, unwrap 89 / margin 1.5", "B-sloppy's mesh, clean.py --low, 512 px painted with --unwrap 89 --margin 1.5"),
    ("C-permissive-lite", "H", "B/cpaint-perm-lite", "meshopt +Permissive on the raw file, painted, unwrap 89 / margin 1.5", "B-permissive's mesh, clean.py --low, the standard 512 px painted bake with only --unwrap 89 --margin 1.5 changed"),
    ("U-quadriflow-painted", "U", "qf-painted", "auto skin + QuadriFlow, painted (clean.py)", "clean.py --skin auto --shape quad --look painted --tex 512: the voxel skin (tidied) when it is sound, else the solid skin"),
    ("U-quadriflow-hq", "U", "qf-hq", "auto skin + QuadriFlow, painted HQ (clean.py)", "clean.py --skin auto --shape quad, painted HQ (1,024 px)"),
    ("U-collapse-painted", "U", "dec-painted", "auto skin + collapse, painted (clean.py)", "clean.py --skin auto --shape smooth --look painted --tex 512"),
    ("U-collapse-hq", "U", "dec-hq", "auto skin + collapse, painted HQ (clean.py)", "clean.py --skin auto --shape smooth, painted HQ (1,024 px)"),
    ("B-simplify", "B", "mo", "meshopt simplify on the raw GLB", "meshoptimizer simplify straight on the welded raw mesh, its own UVs and picture kept (shrunk to 512 px PNG); stops where the UV seams lock it"),
    ("B-permissive", "B", "moperm", "meshopt simplify +Permissive on the raw GLB", "as B-simplify with the Permissive flag: may collapse across UV seams, so it reaches the target"),
    ("B-sloppy", "B", "sloppy", "meshopt simplifySloppy on the raw GLB", "meshoptimizer simplifySloppy on the raw mesh with its UVs and picture; ignores seams and topology"),
]
STAGE = {"A-quadriflow": ("skin-quadriflow", "shape"), "A-quadriflow-first": ("skin-quadriflow", "shape"), "A-quadriflow-v120": ("skin-quadriflow", "shape"),
         "A-decimate": ("skin-collapse", "shape"), "A-simplify": ("skin-meshopt", "shape"), "A-regularize": ("skin-meshopt-reg", "shape"),
         "A-sloppy": ("skin-meshopt-sloppy", "shape"), "B-clean-quad": ("skin-quadriflow", "painted"), "B-clean-smooth": ("skin-collapse", "painted"),
         "B-clean-meshopt": ("skin-meshopt", "painted"), "B-clean-meshopt-reg": ("skin-meshopt-reg", "painted"),
         "C-permissive-painted": ("raw-meshopt-permissive", "painted"), "C-sloppy-painted": ("raw-meshopt-sloppy", "painted"),
         "S-quadriflow": ("solid-quadriflow", "shape"), "S-collapse": ("solid-collapse", "shape"), "S-meshopt": ("solid-meshopt", "shape"),
         "S-meshopt-reg": ("solid-meshopt-reg", "shape"), "S-meshopt-sloppy": ("solid-meshopt-sloppy", "shape"),
         "S-quadriflow-painted": ("solid-quadriflow", "painted"), "S-collapse-painted": ("solid-collapse", "painted"),
         "S-meshopt-painted": ("solid-meshopt", "painted"), "S-meshopt-reg-painted": ("solid-meshopt-reg", "painted"),
         "S-meshopt-sloppy-painted": ("solid-meshopt-sloppy", "painted"),
         "S-quadriflow-hq": ("solid-quadriflow", "painted-hq"), "S-collapse-hq": ("solid-collapse", "painted-hq"), "S-meshopt-hq": ("solid-meshopt", "painted-hq"),
         "S-meshopt-reg-hq": ("solid-meshopt-reg", "painted-hq"), "S-meshopt-sloppy-hq": ("solid-meshopt-sloppy", "painted-hq"),
         "C-permissive-hq": ("raw-meshopt-permissive", "painted-hq"), "C-sloppy-hq": ("raw-meshopt-sloppy", "painted-hq"),
         "S-collapse-lite": ("solid-collapse", "painted-lite"), "S-quadriflow-lite": ("solid-quadriflow", "painted-lite"),
         "S-meshopt-lite": ("solid-meshopt", "painted-lite"), "S-meshopt-reg-lite": ("solid-meshopt-reg", "painted-lite"),
         "S-meshopt-sloppy-lite": ("solid-meshopt-sloppy", "painted-lite"), "C-sloppy-lite": ("raw-meshopt-sloppy", "painted-lite"), "C-permissive-lite": ("raw-meshopt-permissive", "painted-lite"),
         "U-quadriflow-painted": ("auto-quadriflow", "painted"), "U-quadriflow-hq": ("auto-quadriflow", "painted-hq"),
         "U-collapse-painted": ("auto-collapse", "painted"), "U-collapse-hq": ("auto-collapse", "painted-hq"),
         "B-simplify": ("raw-meshopt", "picture"), "B-permissive": ("raw-meshopt-permissive", "picture"), "B-sloppy": ("raw-meshopt-sloppy", "picture")}
# measured by the coordinator's skin probe (back-to-back faces within 0.35 voxel) and by edgediag (edges under 1e-4)
SKIN_PROBLEM = {
    "bunk-bed": "raw mesh not watertight: the voxel skin is 1,225 pieces of paper-thin hollow sleeves (48% back-to-back faces); the shrinkwrap then folds both walls together (22k+ edges under 1e-4)",
    "washstand": "raw mesh not watertight: the voxel skin is 9,268 pieces of hollow sleeves (65% back-to-back faces); the shrinkwrap folds the walls together (78k+ edges under 1e-4)",
    "boulder": "raw mesh not watertight: the voxel skin is 8,744 pieces of hollow sleeves (72% back-to-back faces); the shrinkwrap folds the walls together (61k+ edges under 1e-4)",
}
LABELS = {"mrs-claus-standing": "Mrs Claus, standing (TRELLIS)", "bunk-bed": "Bunk bed (TRELLIS)", "washstand": "Washstand (TRELLIS)",
          "boulder": "Boulder (TRELLIS)", "troll-sheet": "Troll (TRELLIS)", "ship": "Spaceship (uploaded point cloud, surface by points.py)"}


def jload(p):
    try:
        with open(p) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def mbin_bbox(path):
    with open(path, "rb") as f:
        data = f.read()
    hlen = struct.unpack("<I", data[4:8])[0]
    head = json.loads(data[8:8 + hlen])
    off = 8 + hlen
    off += (-off) % 4
    a = array.array("f")
    a.frombytes(data[off:off + head["nv"] * 12])
    xs, ys, zs = a[0::3], a[1::3], a[2::3]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def glb_bbox_zup(path):
    with open(path, "rb") as f:
        b = f.read(20)
        n = struct.unpack("<I", b[12:16])[0]
        j = json.loads(f.read(n))
    lo, hi = [1e30] * 3, [-1e30] * 3
    for m in j["meshes"]:
        for p in m["primitives"]:
            acc = j["accessors"][p["attributes"]["POSITION"]]
            lo = [min(a, c) for a, c in zip(lo, acc["min"])]
            hi = [max(a, c) for a, c in zip(hi, acc["max"])]
    # glTF Y-up (x, y, z) -> Blender Z-up (x, -z, y)
    return (lo[0], -hi[2], lo[1]), (hi[0], -lo[2], hi[1])


def node(*args):
    subprocess.run(["node", os.path.join(HERE, "models.mjs"), *map(str, args)], check=True, cwd=HERE, capture_output=True)


def fresh(dst, src):
    return os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src)


def link(dst, src):
    if os.path.islink(dst) or os.path.exists(dst):
        if os.path.realpath(dst) == os.path.realpath(src):
            return
        os.remove(dst)
    os.symlink(os.path.relpath(src, os.path.dirname(dst)), dst)


def r(x, n=4):
    return None if x is None else round(x, n)


def main():
    targets = run.TARGETS
    man = {"targets": targets, "inputs": [], "methods": [{"id": i, "part": p, "label": l, "about": a} for i, p, _, l, a in METHODS], "results": []}
    for name, (raw, kind) in run.INPUTS.items():
        w = run.work_dir(name)
        md = os.path.join(MODELS, name)
        os.makedirs(md, exist_ok=True)
        link(os.path.join(md, "original.glb"), raw)
        entry = {"id": name, "label": LABELS.get(name, name), "kind": kind, "original": "models/%s/original.glb" % name, "skin": None,
                 "triangles": None, "bytes": os.path.getsize(raw)}
        if name == "ship":
            link(os.path.join(md, "points.glb"), run.SHIP_POINTS)
            entry["source_points"] = "models/ship/points.glb"
        skin = os.path.join(w, "skin.mbin")
        if os.path.exists(skin):
            dst = os.path.join(md, "skin.glb")
            if not fresh(dst, skin):
                node("mbin2glb", skin, dst)
            entry["skin"] = "models/%s/skin.glb" % name
        sk = jload(os.path.join(w, "skin.json")) or {}
        entry["triangles"] = sk.get("raw_triangles")
        entry["skin_triangles"] = sk.get("skin_triangles")
        s120 = os.path.join(w, "skin120.mbin")
        if os.path.exists(s120):
            dst = os.path.join(md, "skin120.glb")
            if not fresh(dst, s120):
                node("mbin2glb", s120, dst)
            entry["skin120"] = "models/%s/skin120.glb" % name
        sglb = os.path.join(md, "skin_solid.glb")
        if os.path.exists(sglb):
            entry["skin_solid"] = "models/%s/skin_solid.glb" % name
            sj = jload(os.path.join(md, "skin_solid.json")) or {}
            entry["skin_solid_triangles"] = sj.get("triangles")
            entry["skin_solid_info"] = sj
        kj = jload(os.path.join(w, "K", "skins.json"))
        km = jload(os.path.join(run.METRICS, name + "-skins.json")) or {}
        if kj:
            entry["skins"] = {}
            for kind in ("voxel", "solid"):
                mm = km.get("K/" + kind) or {}
                entry["skins"][kind] = {"seconds": kj[kind]["seconds"], "triangles": kj[kind]["triangles"],
                                        "raw_to_skin_mean_pct": mm.get("raw_to_mesh_mean"), "raw_to_skin_p95_pct": mm.get("raw_to_mesh_p95"),
                                        "skin_to_raw_mean_pct": mm.get("mesh_to_raw_mean"), "skin_to_raw_p95_pct": mm.get("mesh_to_raw_p95"),
                                        "iou": mm.get("iou_mean"), "iou_min": mm.get("iou_min"),
                                        "pieces": (mm.get("topology") or {}).get("loose_parts"), "nonmanifold": (mm.get("topology") or {}).get("nonmanifold_edges")}
            entry["skins"]["voxel"]["sound"] = kj["voxel"]["sound"]
            entry["skins"]["voxel"]["check"] = kj["voxel"]["check"]
        entry["skin_ok"] = name not in SKIN_PROBLEM
        if name in SKIN_PROBLEM:
            entry["skin_problem"] = SKIN_PROBLEM[name]
        man["inputs"].append(entry)
        metrics = jload(os.path.join(run.METRICS, name + ".json")) or {}
        metrics.update(jload(os.path.join(run.METRICS, name + "-solid.json")) or {})
        metrics.update(jload(os.path.join(run.METRICS, name + "-auto.json")) or {})
        if entry["triangles"] is None and "raw" in metrics:
            entry["triangles"] = metrics["raw"]["triangles"]
        for mid, part, key, _, _ in METHODS:
            for t in targets:
                res = {"input": name, "method": mid, "target": t, "glb": None, "triangles": None, "reached": None, "seconds": None, "bytes": None,
                       "error_mean_pct": None, "error_p95_pct": None, "error_back_mean_pct": None, "error_back_p95_pct": None, "iou": None, "iou_min": None,
                       "quads_pct": None, "slivers_pct": None, "nonmanifold": None, "loose": None, "failed": None}
                res["stage1"], res["stage2"] = STAGE[mid]
                if part == "A" or mid.startswith("B-clean"):
                    res["retired"] = True   # on the old voxel skin, which clean.py no longer uses (2026-12-05)
                if mid in ("A-quadriflow-first", "A-quadriflow-v120"):
                    res["stage1_variant"] = "voxel remesh first, then shrinkwrap" if mid.endswith("first") else "skin at --voxels 120"
                if key.startswith("clean") or key.startswith("cpaint") or key.endswith("painted"):
                    res["shape_got"], res["stages"] = None, None
                dst = os.path.join(md, "%s-%d.glb" % (mid, t))
                if part == "U":
                    src = os.path.join(w, "U", "%s-%d.glb" % (key, t))
                    wall = jload(src[:-4] + ".wall.json")
                    if wall is None:
                        continue
                    rec = jload(src[:-4] + ".json")
                    res["seconds"] = wall["wall_seconds"]
                    if not wall["ok"] or rec is None:
                        res["failed"] = "clean.py --skin auto failed (see %s.log)" % src[:-4]
                    else:
                        res["triangles"], res["bytes"], res["stages"] = rec["triangles"], rec["bytes"], rec.get("stages")
                        res["shape_got"], res["skin_used"], res["skin_check"] = rec.get("shape"), rec.get("skin"), rec.get("skin_check")
                        mm = metrics.get("U/%s-%d" % (key, t))
                        stamp = dst + ".shift"
                        want = "fit" if mm and mm.get("shift_abs") else "box"
                        have = open(stamp).read() if os.path.exists(stamp) else ""
                        if not fresh(dst, src) or have != want:
                            if want == "fit":
                                node("shift", src, dst, *mm["shift_abs"])
                            else:
                                ref = os.path.join(w, "S", "dec-%d.mbin" % t)
                                (slo, shi), (clo, chi) = mbin_bbox(ref), glb_bbox_zup(src)
                                node("shift", src, dst, (slo[0] + shi[0] - clo[0] - chi[0]) / 2, (slo[1] + shi[1] - clo[1] - chi[1]) / 2, slo[2] - clo[2])
                            with open(stamp, "w") as f:
                                f.write(want)
                elif part == "H":
                    sub, base = key.split("/")
                    stem = base.rsplit("-", 1)[0]          # e.g. "dec" from "dec-hq", "cpaint-perm" from "cpaint-perm-hq"
                    src = os.path.join(w, sub, "%s-%d.glb" % (base, t))
                    wall = jload(src[:-4] + ".wall.json")
                    if wall is None:
                        continue
                    rec = jload(src[:-4] + ".json")
                    res["seconds"] = wall["wall_seconds"]
                    if not wall["ok"] or rec is None:
                        res["failed"] = "clean.py --low failed (see %s.log)" % src[:-4]
                    else:
                        res["triangles"], res["bytes"], res["stages"] = rec["triangles"], rec["bytes"], rec.get("stages")
                        res["picture_px"] = rec.get("picture", [None])[0]
                        if sub == "S":
                            ref = os.path.join(w, "S", "%s-%d.mbin" % (stem, t))
                            mkey = "S/%s-%d" % (stem, t)
                        else:
                            src_mesh = {"cpaint-perm": "moperm", "cpaint-sloppy": "sloppy"}[stem]
                            ref = os.path.join(w, "B", "%s-%d.glb" % (src_mesh, t))
                            mkey = "B/%s-%d" % (src_mesh, t)
                        if not fresh(dst, src):
                            (slo, shi), (clo, chi) = (glb_bbox_zup(ref) if ref.endswith(".glb") else mbin_bbox(ref)), glb_bbox_zup(src)
                            node("shift", src, dst, (slo[0] + shi[0] - clo[0] - chi[0]) / 2, (slo[1] + shi[1] - clo[1] - chi[1]) / 2, slo[2] - clo[2])
                        res["measured_as"] = mkey   # the same mesh as that stage-1 result (given to clean.py --low): its shape measures
                        metrics.setdefault("H/%s-%d" % (base, t), metrics.get(mkey))
                elif part == "S" and not key.endswith("painted"):
                    rec = jload(os.path.join(w, "S", "%s-%d.json" % (key, t)))
                    src = os.path.join(w, "S", "%s-%d.mbin" % (key, t))
                    if rec is None:
                        continue
                    res["seconds"] = rec.get("seconds")
                    if not rec.get("ok") or not os.path.exists(src):
                        res["failed"] = rec.get("note") or "no result"
                    else:
                        if not fresh(dst, src):
                            node("mbin2glb", src, dst)
                        res["triangles"] = rec["triangles"]
                elif part == "S":
                    base = key[:-len("-painted")]
                    wall = jload(os.path.join(w, "S", "%s-painted-%d.wall.json" % (base, t)))
                    src = os.path.join(w, "S", "%s-painted-%d.glb" % (base, t))
                    ref = os.path.join(w, "S", "%s-%d.mbin" % (base, t))
                    if wall is None:
                        sr = jload(os.path.join(w, "S", "%s-%d.json" % (base, t)))
                        if sr is not None and not sr.get("ok"):
                            res["failed"] = "no shape to paint: " + (sr.get("note") or "reducer failed")
                        else:
                            continue
                    else:
                        res["seconds"] = wall["wall_seconds"]
                        rec = jload(os.path.join(w, "S", "%s-painted-%d.json" % (base, t)))
                        if not wall["ok"] or rec is None:
                            res["failed"] = "clean.py --low failed (see work/%s/S/%s-painted-%d.log)" % (name, base, t)
                        else:
                            res["triangles"], res["bytes"], res["stages"] = rec["triangles"], rec["bytes"], rec.get("stages")
                            res["shape_got"], res["skin_used"] = rec.get("shape"), rec.get("skin")
                            mm = metrics.get("S/%s-painted-%d" % (base, t))
                            stamp = dst + ".shift"
                            want = "fit" if mm and mm.get("shift_abs") else "box"
                            have = open(stamp).read() if os.path.exists(stamp) else ""
                            if not fresh(dst, src) or have != want:
                                if want == "fit":
                                    node("shift", src, dst, *mm["shift_abs"])
                                else:
                                    (slo, shi), (clo, chi) = mbin_bbox(ref), glb_bbox_zup(src)
                                    node("shift", src, dst, (slo[0] + shi[0] - clo[0] - chi[0]) / 2, (slo[1] + shi[1] - clo[1] - chi[1]) / 2, slo[2] - clo[2])
                                with open(stamp, "w") as f:
                                    f.write(want)
                elif part == "A":
                    rec = jload(os.path.join(w, "A", "%s-%d.json" % (key, t)))
                    src = os.path.join(w, "A", "%s-%d.mbin" % (key, t))
                    if rec is None:
                        continue
                    res["seconds"] = rec.get("seconds")
                    if not rec.get("ok") or not os.path.exists(src):
                        res["failed"] = rec.get("note") or "no result"
                        if key in ("qf", "qf120") and "CANCELLED" in res["failed"]:
                            res["failed"] = ("QuadriFlow cancelled: Blender refuses a mesh with any edge under 1e-4, and clean.py's shrinkwrap "
                                             "snaps skin vertices together (zero-length edges). clean.py --shape quad then silently falls "
                                             "back to collapse Decimate (see B-clean-quad's shape_got).")
                    else:
                        if not fresh(dst, src):
                            node("mbin2glb", src, dst)
                        res["triangles"] = rec["triangles"]
                elif key.startswith("clean") or key.startswith("cpaint"):
                    wall = jload(os.path.join(w, "B", "%s-%d.wall.json" % (key, t)))
                    src = os.path.join(w, "B", "%s-%d.glb" % (key, t))
                    if wall is None:
                        continue
                    res["seconds"] = wall["wall_seconds"]
                    rec = jload(os.path.join(w, "B", "%s-%d.json" % (key, t)))
                    if not wall["ok"] or rec is None:
                        res["failed"] = "clean.py failed (see work/%s/B/%s-%d.log)" % (name, key, t)
                    else:
                        res["triangles"], res["bytes"] = rec["triangles"], rec["bytes"]
                        res["shape_got"] = rec.get("shape")
                        res["stages"] = rec.get("stages")
                        if key == "clean-quad" and rec.get("shape") != "quad":
                            res["stage1_actual"] = "skin-collapse"
                            res["note"] = ("QuadriFlow cancelled on this skin; clean.py silently fell back to collapse Decimate, so this is "
                                           "a collapse result, not quads")
                        ref = run.clean_ref(w, key, t)
                        mm = metrics.get("B/%s-%d" % (key, t))
                        stamp = dst + ".shift"
                        want = "fit" if mm and mm.get("shift_abs") else "box"
                        have = open(stamp).read() if os.path.exists(stamp) else ""
                        if not fresh(dst, src) or have != want:
                            if want == "fit":
                                node("shift", src, dst, *mm["shift_abs"])
                            elif os.path.exists(ref):
                                (slo, shi), (clo, chi) = (glb_bbox_zup(ref) if ref.endswith(".glb") else mbin_bbox(ref)), glb_bbox_zup(src)
                                node("shift", src, dst, (slo[0] + shi[0] - clo[0] - chi[0]) / 2, (slo[1] + shi[1] - clo[1] - chi[1]) / 2, slo[2] - clo[2])
                            else:
                                shutil.copyfile(src, dst)
                            with open(stamp, "w") as f:
                                f.write(want)
                else:
                    rec = jload(os.path.join(w, "B", "%s-%d.json" % (key, t)))
                    src = os.path.join(w, "B", "%s-%d.glb" % (key, t))
                    if rec is None:
                        continue
                    s = rec["seconds"]
                    shrink = (jload(os.path.join(w, "shrink.json")) or {}).get("seconds", 0)
                    res["seconds"] = round(s["read_glb"] + s["weld"] + s["simplify"] + s["normals_and_write"] + shrink, 3)
                    res["simplify_seconds"] = s["simplify"]
                    if not rec.get("ok"):
                        res["failed"] = "no triangles left"
                    else:
                        if not fresh(dst, src):
                            shutil.copyfile(src, dst)
                        res["triangles"], res["bytes"] = rec["triangles"], rec["bytes"]
                if res["failed"]:
                    if os.path.exists(dst):
                        os.remove(dst)
                else:
                    res["glb"] = "models/%s/%s-%d.glb" % (name, mid, t)
                    if res["bytes"] is None:
                        res["bytes"] = os.path.getsize(dst)
                    res["reached"] = res["triangles"] <= t * 1.05 and res["triangles"] >= t * 0.9
                m = metrics.get("H/%s-%d" % (key.split("/")[1], t)) if part == "H" else metrics.get("%s/%s-%d" % (part, key, t))
                if m and not res["failed"]:
                    top = m["topology"]
                    res.update({"error_mean_pct": r(m["raw_to_mesh_mean"]), "error_p95_pct": r(m["raw_to_mesh_p95"]),
                                "error_back_mean_pct": r(m["mesh_to_raw_mean"]), "error_back_p95_pct": r(m["mesh_to_raw_p95"]),
                                "iou": r(m["iou_mean"]), "iou_min": r(m["iou_min"]), "quads_pct": r(top["quad_share"] * 100, 2),
                                "slivers_pct": r(top["sliver_share"] * 100, 2), "nonmanifold": top["nonmanifold_edges"], "loose": top["loose_parts"],
                                "regular_valence_pct": r(top["regular_valence_share"] * 100, 1), "valence_rms": top["valence_rms_dev"],
                                "degenerate": top["degenerate_faces"], "boundary_edges": top["boundary_edges"], "mean_min_angle": top["mean_min_angle"],
                                "error_all_mean_pct": r(m["raw_all_to_mesh_mean"])})
                    if part == "H":   # shape measures are the stage-1 mesh's; the delivered GLB, like every GLB, stores triangles
                        res["quads_pct"] = 0.0
                    if key == "clean-quad":   # the same mesh as A-quadriflow; the GLB only stores its quads as triangle pairs
                        qa = metrics.get("A/qf-%d" % t)
                        if qa:
                            res["quads_pct"] = r(qa["topology"]["quad_share"] * 100, 2)
                man["results"].append(res)
    need = [x for x in man["results"] if x.get("glb") and x["stage2"].startswith("painted")]
    cache_p = os.path.join(run.WORK, "uvcover.json")
    cache = jload(cache_p) or {}
    todo = [os.path.join(run.EVID, x["glb"]) for x in need if x["glb"] not in cache or cache[x["glb"]][0] != os.path.getsize(os.path.join(run.EVID, x["glb"]))]
    for i in range(0, len(todo), 40):
        out = subprocess.run(["node", os.path.join(HERE, "uvcover.mjs"), *todo[i:i + 40]], capture_output=True, text=True, cwd=HERE).stdout
        for line in out.splitlines():
            d = json.loads(line)
            rel = os.path.relpath(d["path"], run.EVID)
            cache[rel] = [os.path.getsize(d["path"]), d["uv_used_pct"]]
    with open(cache_p, "w") as f:
        json.dump(cache, f)
    for x in need:
        x["uv_used_pct"] = cache.get(x["glb"], [None, None])[1]
    man["notes"] = ("error_mean_pct / error_p95_pct: distance from the raw mesh's visible surface to the result, % of the raw bounding-box "
                    "diagonal; error_back_*: from the result to the raw surface. iou: mean silhouette IoU over 10 views. quads_pct, slivers_pct "
                    "(faces with a corner under 10 degrees), nonmanifold (edges with 3+ faces), loose (connected parts) are measured after "
                    "welding by position. seconds: A = the reducer call alone; B clean.py = the whole clean.py run; B meshopt = read + weld + "
                    "simplify + write + shrinking the picture (simplify_seconds = the simplify call alone). stages (B clean.py routes): "
                    "clean.py's own timings: skin (import + weld + voxel remesh + smooth/shrinkwrap/smooth), reduce, unwrap, bake (all bakes and texture work), export. All models in the raw mesh's frame.")
    out = os.path.join(run.EVID, "manifest.json")
    with open(out + ".tmp", "w") as f:
        json.dump(man, f, indent=1)
    os.replace(out + ".tmp", out)
    done = sum(1 for x in man["results"] if x["glb"])
    print("MANIFEST %s: %d inputs, %d results (%d with a GLB, %d measured)" % (out, len(man["inputs"]), len(man["results"]), done,
                                                                              sum(1 for x in man["results"] if x["iou"] is not None)))


if __name__ == "__main__":
    main()
