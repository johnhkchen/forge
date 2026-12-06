"""Comparison A, step 1: clean.py's prepared skin (its steps 1-3, copied exactly), written out as an mbin.

    blender -b --factory-startup -P scripts/simplify_compare/skin.py -- RAW.glb OUT.mbin [--voxels 200] [--voxel-only]

Join + weld, voxel remesh (longest side / --voxels), smooth 0.6 x10, shrinkwrap (nearest surface point) onto the
raw mesh, smooth 0.5 x3. Writes OUT.json beside it with the timings and counts.
"""
import json
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl_common import import_glb_joined, mesh_arrays, select_only, tri_count, write_mbin  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
raw_path, out_path = os.path.abspath(args[0]), os.path.abspath(args[1])
VOXELS = int(args[args.index("--voxels") + 1]) if "--voxels" in args else 200

bpy.ops.wm.read_factory_settings(use_empty=True)
t0 = time.perf_counter()
high = import_glb_joined(raw_path, "raw")
raw_tris = tri_count(high)
t_import = time.perf_counter() - t0

t0 = time.perf_counter()
select_only(high)
bpy.ops.object.duplicate()
low = bpy.context.view_layer.objects.active
low.name = "skin"
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=1e-5)
bpy.ops.object.mode_set(mode="OBJECT")
remesh = low.modifiers.new("skin", "REMESH")
remesh.mode = "VOXEL"
remesh.voxel_size = max(low.dimensions) / VOXELS
bpy.ops.object.modifier_apply(modifier=remesh.name)
t_voxel = time.perf_counter() - t0
if "--voxel-only" in args:   # the voxel remesh alone (input to the supplementary QuadriFlow-first route, qfpre)
    write_mbin(out_path, *mesh_arrays(low))
    print("VOXEL %d faces" % len(low.data.polygons))
    sys.exit(0)
t0 = time.perf_counter()
relax = low.modifiers.new("relax", "SMOOTH")
relax.factor, relax.iterations = 0.6, 10
bpy.ops.object.modifier_apply(modifier=relax.name)
wrap = low.modifiers.new("wrap", "SHRINKWRAP")
wrap.target, wrap.wrap_method = high, "NEAREST_SURFACEPOINT"
bpy.ops.object.modifier_apply(modifier=wrap.name)
relax = low.modifiers.new("relax", "SMOOTH")
relax.factor, relax.iterations = 0.5, 3
bpy.ops.object.modifier_apply(modifier=relax.name)
t_smooth = time.perf_counter() - t0

pos, sizes, loops = mesh_arrays(low)
write_mbin(out_path, pos, sizes, loops)
record = {"raw_triangles": raw_tris, "skin_faces": int(len(sizes)), "skin_triangles": tri_count(low),
          "skin_vertices": int(len(pos)), "voxels": VOXELS, "seconds": {"import": round(t_import, 2),
          "voxel_remesh": round(t_voxel, 2), "smooth_wrap_smooth": round(t_smooth, 2)}}
with open(os.path.splitext(out_path)[0] + ".json", "w") as f:
    json.dump(record, f, indent=2)
print("SKIN " + json.dumps(record))
