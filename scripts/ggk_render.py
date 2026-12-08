"""Four views of a GLB (front, right, back, left) in headless Blender, Workbench, flat studio light.

    Blender -b --factory-startup -P scripts/ggk_render.py -- IN.glb OUT_PREFIX [AZ0] [ELEVATION]

Shows each mesh's own colour, whatever carries it: a texture (the official TRELLIS worker's GLB, clean.py's
pieces) or colour per vertex (ggk's GLB, COLOR_0). AZ0 is the front view's azimuth in degrees (default 0: looking
at the glTF front, +Z in the file); the other three follow at 90-degree steps. Writes OUT_PREFIX-front.png,
-right.png, -back.png, -left.png, 512 px, and prints the mesh's vertex and triangle counts.
"""

import math
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1 :]
src, prefix = argv[0], argv[1]
az0 = float(argv[2]) if len(argv) > 2 else 0.0
elevation = float(argv[3]) if len(argv) > 3 else 15.0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]

has_image = any(n.type == "TEX_IMAGE" and n.image for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes)
has_vcol = any(len(o.data.color_attributes) for o in meshes)
for o in meshes:
    if o.data.color_attributes:
        o.data.color_attributes.active_color = o.data.color_attributes[0]

pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
centre = (lo + hi) / 2
size = max(hi - lo)

scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
shading = scene.display.shading
shading.light = "STUDIO"
shading.color_type = "TEXTURE" if has_image else ("VERTEX" if has_vcol else "MATERIAL")
shading.show_cavity = False
shading.show_specular_highlight = False
scene.display.render_aa = "8"
scene.render.resolution_x = scene.render.resolution_y = 512
scene.render.film_transparent = False
scene.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("w")
scene.world = world
world.color = (0.86, 0.86, 0.84)

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = size * 1.4
cam_data.clip_end = size * 10
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

# Blender is Z up after import; azimuth 0 looks at the glTF front (+Z in the file, -Y here).
for i, name in enumerate(["front", "right", "back", "left"]):
    a, e = math.radians(az0 + 90 * i), math.radians(elevation)
    direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = centre + direction * size * 3
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = f"{prefix}-{name}.png"
    bpy.ops.render.render(write_still=True)

verts = sum(len(o.data.vertices) for o in meshes)
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
print(f"RENDERED {prefix} colour={shading.color_type} vertices={verts} triangles={tris}")
