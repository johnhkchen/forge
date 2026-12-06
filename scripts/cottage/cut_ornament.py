"""Cuts an ornament out of a cleaned piece: the part above (or below) a height, kept with its picture. Free; background Blender.

    blender -b --factory-startup -P scripts/cottage/cut_ornament.py -- IN.glb OUT.glb --above 0.47 [--below 1.0]

--above and --below are shares of the piece's height (0 its foot, 1 its top). The carving shed (carpentry/STUDIO.md,
round two) uses it to take a carved chair's back off TRELLIS's chair and set it on a recipe chair, and the scrolled
board off TRELLIS's arbor and set it on recipe posts: TRELLIS only for the ornament. The cut is left open (it sits on
the recipe part). Writes OUT.glb and OUT.json (the record cottage/meshes/manifest.json lists), as clean.py does.
"""
import json
import os
import sys

import bmesh
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
src, out = argv[0], argv[1]
opt = lambda flag, default: float(argv[argv.index(flag) + 1]) if flag in argv else default
ABOVE, BELOW = opt("--above", 0.0), opt("--below", 1.0)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
bpy.context.view_layer.objects.active = obj
for o in bpy.context.scene.objects:
    o.select_set(o == obj)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
zs = [v.co.z for v in obj.data.vertices]
z0, z1 = min(zs), max(zs)
cut0, cut1 = z0 + ABOVE * (z1 - z0), z0 + BELOW * (z1 - z0)

bm = bmesh.new()
bm.from_mesh(obj.data)
for z, keep_above in ((cut0, True), (cut1, False)):
    if (keep_above and ABOVE <= 0) or (not keep_above and BELOW >= 1):
        continue
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=keep_above, clear_outer=not keep_above)
bm.to_mesh(obj.data)
bm.free()
obj.data.update()

co = [v.co.copy() for v in obj.data.vertices]
lo = [min(c[k] for c in co) for k in range(3)]
hi = [max(c[k] for c in co) for k in range(3)]
obj.location = (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_apply=True, export_image_format="AUTO", export_yup=True,
                          export_animations=False, export_skins=False, export_cameras=False, export_lights=False)
tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
src_record = json.load(open(os.path.splitext(src)[0] + ".json")) if os.path.exists(os.path.splitext(src)[0] + ".json") else {}
record = {"cut_from": os.path.basename(src), "above": ABOVE, "below": BELOW, "triangles": tris, "vertices": len(obj.data.vertices),
          "picture": src_record.get("picture"), "colours": src_record.get("colours"), "size": [round(hi[k] - lo[k], 4) for k in range(3)], "bytes": os.path.getsize(out)}
with open(os.path.splitext(out)[0] + ".json", "w") as f:
    json.dump(record, f, indent=2)
print("CUT %s" % json.dumps(record))
