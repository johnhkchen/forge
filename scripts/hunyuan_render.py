"""Renders a GLB from a few angles in headless Blender (Workbench, light).

    Blender -b --factory-startup -P scripts/hunyuan_render.py -- IN.glb OUT_PREFIX MODE [EXPLODE]

MODE is "texture" (the TRELLIS mesh as painted) or "colour" (each material's
flat base colour: P3-SAM's parts.glb, X-Part's xpart.glb). EXPLODE (a float,
default 0) pushes every object away from the centre by that share of its
offset, so the parts stand apart. Writes OUT_PREFIX-<view>.png, 560 px.
"""

import math
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1 :]
src, prefix, mode = argv[0], argv[1], argv[2]
explode = float(argv[3]) if len(argv) > 3 else 0.0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]


def bounds(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


lo, hi = bounds(meshes)
centre = (lo + hi) / 2
if explode:
    for o in meshes:
        a, b = bounds([o])
        offset = (a + b) / 2 - centre
        o.location += offset * explode
    lo, hi = bounds(meshes)
    centre = (lo + hi) / 2

for mat in bpy.data.materials:
    if mat.node_tree:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            mat.diffuse_color = tuple(bsdf.inputs["Base Color"].default_value)

scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
shading = scene.display.shading
shading.light = "STUDIO"
shading.color_type = "TEXTURE" if mode == "texture" else "MATERIAL"
shading.show_cavity = True
shading.cavity_type = "WORLD"
shading.show_object_outline = mode != "texture"
shading.object_outline_color = (0.08, 0.08, 0.08)
scene.display.render_aa = "8"
scene.render.resolution_x = scene.render.resolution_y = 560
scene.render.film_transparent = False
world = bpy.data.worlds.new("w")
scene.world = world
world.color = (0.92, 0.92, 0.9)

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
size = max(hi - lo)
cam_data.ortho_scale = size * 1.25
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

# Blender is Z up after import; azimuth 0 looks at the glTF front (+Z in the file, -Y here).
views = {"front": (-30, 22), "back": (150, 22), "side": (75, 15)}
for name, (az, el) in views.items():
    a, e = math.radians(az), math.radians(el)
    direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = centre + direction * size * 3
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    cam_data.clip_end = size * 10
    scene.render.filepath = f"{prefix}-{name}.png"
    bpy.ops.render.render(write_still=True)
print("rendered", prefix)
