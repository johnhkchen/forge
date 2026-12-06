"""Render raw TRELLIS GLBs as-is (their own PBR materials), one 3/4 picture each. Background Blender, free.
Usage: blender -b --factory-startup -P scripts/cottage/render_raw.py -- <raw_dir> <out_dir> [names...]

<raw_dir>/<name>/mesh.glb -> <out_dir>/<name>.png (640 px, EEVEE, white ground, from the south-west 28 degrees up) and
<name>.txt (its triangle count). pottery/compare.py uses it for the "raw" column of a comparison sheet."""
import bpy, sys, math, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
raw_dir, out_dir, names = argv[0], argv[1], argv[2:]
os.makedirs(out_dir, exist_ok=True)
if not names:
    names = sorted(n for n in os.listdir(raw_dir) if os.path.exists(os.path.join(raw_dir, n, "mesh.glb")))

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = scene.render.resolution_y = 640
scene.render.film_transparent = True
scene.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("w"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.9

def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)

for name in names:
    clear()
    bpy.ops.import_scene.gltf(filepath=os.path.join(raw_dir, name, "mesh.glb"))
    meshes = [o for o in scene.objects if o.type == "MESH"]
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre, size = (lo + hi) / 2, (hi - lo).length
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"; cam.data.ortho_scale = size * 0.95
    az, el = math.radians(-35), math.radians(28)
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.location = centre + d * size * 3
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_end = size * 10
    scene.collection.objects.link(cam); scene.camera = cam
    scene.render.filepath = os.path.join(out_dir, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    with open(os.path.join(out_dir, f"{name}.txt"), "w") as f:
        f.write(f"{tris}\n")
    print(f"RAW {name} tris={tris}", flush=True)
