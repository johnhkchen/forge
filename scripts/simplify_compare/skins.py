"""Both skins of one raw mesh, built the way clean.py builds them, timed, and written as mbins for measure.py.

    blender -b --factory-startup -P scripts/simplify_compare/skins.py -- RAW.glb OUTDIR [--voxels 200]

voxel: clean.py --skin voxel/auto: weld, voxel remesh, smooth 0.6 x10, shrinkwrap, smooth 0.5 x3, then (as auto does
       for a sound skin) solid_skin.tidy(). solid_skin.measure() and sound() are recorded: whether auto would keep it.
solid: solid_skin.solid_skin() with clean.py's settings (snapped back onto the raw surface).
Writes OUTDIR/voxel.mbin, OUTDIR/solid.mbin and OUTDIR/skins.json.
"""
import json
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "cottage"))
from bl_common import import_glb_joined, mesh_arrays, select_only, tri_count, write_mbin  # noqa: E402
from solid_skin import measure, solid_skin, sound, tidy  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
raw_path, out_dir = os.path.abspath(args[0]), os.path.abspath(args[1])
VOXELS = int(args[args.index("--voxels") + 1]) if "--voxels" in args else 200
os.makedirs(out_dir, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
high = import_glb_joined(raw_path, "raw")
cube = max(high.dimensions) / VOXELS
diag = float(Vector(high.dimensions).length)
record = {}

t0 = time.perf_counter()
select_only(high)
bpy.ops.object.duplicate()
low = bpy.context.view_layer.objects.active
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=1e-5)
bpy.ops.object.mode_set(mode="OBJECT")
for name, kind, setup in (("skin", "REMESH", lambda m: (setattr(m, "mode", "VOXEL"), setattr(m, "voxel_size", max(low.dimensions) / VOXELS))),
                          ("relax", "SMOOTH", lambda m: (setattr(m, "factor", 0.6), setattr(m, "iterations", 10))),
                          ("wrap", "SHRINKWRAP", lambda m: (setattr(m, "target", high), setattr(m, "wrap_method", "NEAREST_SURFACEPOINT"))),
                          ("relax2", "SMOOTH", lambda m: (setattr(m, "factor", 0.5), setattr(m, "iterations", 3)))):
    mod = low.modifiers.new(name, kind)
    setup(mod)
    select_only(low)
    bpy.ops.object.modifier_apply(modifier=mod.name)
t_build = time.perf_counter() - t0
t0 = time.perf_counter()
check = measure(low, high, cube, diag)
t_check = time.perf_counter() - t0
t0 = time.perf_counter()
tidy(low, cube)
t_tidy = time.perf_counter() - t0
write_mbin(os.path.join(out_dir, "voxel.mbin"), *mesh_arrays(low))
record["voxel"] = {"seconds": round(t_build + t_tidy, 2), "check_seconds": round(t_check, 2), "triangles": tri_count(low), "check": check,
                   "sound": bool(sound(check)), "auto_would_use": "voxel" if sound(check) else "solid"}
bpy.data.objects.remove(low, do_unlink=True)

t0 = time.perf_counter()
skin, info = solid_skin(high, voxels=VOXELS, smooth=6, name="solid")
t_solid = time.perf_counter() - t0
write_mbin(os.path.join(out_dir, "solid.mbin"), *mesh_arrays(skin))
record["solid"] = {"seconds": round(t_solid, 2), "triangles": tri_count(skin), "info": info}
with open(os.path.join(out_dir, "skins.json"), "w") as f:
    json.dump(record, f, indent=1, default=str)
print("SKINS " + json.dumps({k: {"seconds": v["seconds"], "triangles": v["triangles"]} for k, v in record.items()}))
