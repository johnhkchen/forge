"""Comparison A, Blender reducers on the prepared skin, exactly as clean.py calls them.

    blender -b --factory-startup -P scripts/simplify_compare/reduce.py -- SKIN.mbin OUTDIR quadriflow|decimate T [T ...]
    blender -b --factory-startup -P scripts/simplify_compare/reduce.py -- VOXEL.mbin OUTDIR qfpre RAW.glb T [T ...]

quadriflow: bpy.ops.object.quadriflow_remesh at target/2 faces (clean.py's settings, seed 1). No decimate after it
            (clean.py skips the decimate when QuadriFlow succeeds).
qfpre:      supplementary, because Blender's QuadriFlow refuses most of clean.py's skins (it rejects any edge under
            1e-4, and the shrinkwrap snaps vertices together): QuadriFlow on the voxel remesh alone (before smoothing and
            shrinkwrap), then its result shrinkwrapped onto the raw mesh (nearest surface point), as retopo.py does.
            Time = QuadriFlow + shrinkwrap.
quadriflow-merge: as quadriflow, after merging vertices closer than 1e-4 (QuadriFlow's own refusal threshold), named qfm.
quadriflow120: as quadriflow, on a skin made at --voxels 120 (the dollhouse's setting), named qf120.
decimate:   one collapse Decimate pass, ratio target/now, triangulate on (clean.py's --shape smooth).
Each target starts from a fresh copy of the skin. Writes OUTDIR/<method>-<T>.mbin and .json (time, counts).
The orchestrator runs QuadriFlow one target per process, with a timeout: it can hang.
"""
import json
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl_common import import_glb_joined, mesh_arrays, object_from_arrays, read_mbin, select_only, tri_count, write_mbin  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
skin_path, out_dir, method = os.path.abspath(args[0]), os.path.abspath(args[1]), args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
raw = None
if method == "qfpre":
    raw = import_glb_joined(os.path.abspath(args[3]), "raw")
    args = args[:3] + args[4:]
targets = [int(t) for t in args[3:]]
pos, sizes, loops = read_mbin(skin_path)
os.makedirs(out_dir, exist_ok=True)
for target in targets:
    obj = object_from_arrays("skin", pos, sizes, loops)
    select_only(obj)
    start = tri_count(obj)
    ok, note = True, ""
    t0 = time.perf_counter()
    merged = 0
    if method == "quadriflow-merge":
        # Blender's QuadriFlow refuses any edge under 1e-4: merge the few vertices that close first
        nv = len(obj.data.vertices)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=1e-4)
        bpy.ops.object.mode_set(mode="OBJECT")
        merged = nv - len(obj.data.vertices)
        note = "merged %d vertices closer than 1e-4 first" % merged
    if method in ("quadriflow", "quadriflow120", "qfpre", "quadriflow-merge"):
        try:
            got = bpy.ops.object.quadriflow_remesh(mode="FACES", target_faces=max(200, target // 2), use_mesh_symmetry=False,
                                                   use_preserve_sharp=False, use_preserve_boundary=False, smooth_normals=True, seed=1)
            ok = "FINISHED" in got and len(obj.data.polygons) > 50
            if ok and raw is not None:
                wrap = obj.modifiers.new("wrap", "SHRINKWRAP")
                wrap.target, wrap.wrap_method = raw, "NEAREST_SURFACEPOINT"
                bpy.ops.object.modifier_apply(modifier=wrap.name)
            if not ok:
                note = (note + "; " if note else "") + "quadriflow returned %s with %d faces" % (got, len(obj.data.polygons))
        except RuntimeError as e:
            ok, note = False, "quadriflow error: %s" % e
    else:
        mod = obj.modifiers.new("decimate", "DECIMATE")
        mod.ratio = min(1.0, target / max(1, start))
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    seconds = time.perf_counter() - t0
    name = "%s-%d" % ({"quadriflow": "qf", "quadriflow120": "qf120", "qfpre": "qfpre", "quadriflow-merge": "qfm"}.get(method, "dec"), target)
    p, s, l = mesh_arrays(obj)
    if ok:
        write_mbin(os.path.join(out_dir, name + ".mbin"), p, s, l)
    rec = {"method": name.split("-")[0], "target": target, "ok": ok, "note": note, "seconds": round(seconds, 3),
           "start_triangles": start, "faces": int(len(s)), "triangles": tri_count(obj)}
    with open(os.path.join(out_dir, name + ".json"), "w") as f:
        json.dump(rec, f, indent=2)
    print("REDUCE " + json.dumps(rec))
    bpy.data.objects.remove(obj, do_unlink=True)
