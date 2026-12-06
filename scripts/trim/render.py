"""The trim page's pictures: the original and the trimmed model, shaded and as wire, from one camera. Background Blender.

    blender -b --factory-startup -P scripts/trim/render.py -- ORIGINAL.glb TRIMMED.glb ORIGINAL_DIR TRIMMED_DIR

The original's two pictures are drawn once per upload (ORIGINAL_DIR/original-*.png) and kept. Metal is turned off
in both, so neither is drawn dark against a plain sky: the trimmed model carries colour only, and a fair
comparison is colour against colour. A wire of more than 1.5 million triangles is not drawn (it is solid ink).
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

original, trimmed, original_dir, trimmed_dir = sys.argv[sys.argv.index("--") + 1:]
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = 720, 540
scene.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("sky")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.93, 0.91, 0.87, 1)


def load(path):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in scene.objects if o.type == "MESH"]
    for m in meshes:
        for mat in m.data.materials:
            shader = mat and mat.use_nodes and next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if shader:
                for link in list(shader.inputs["Metallic"].links):
                    mat.node_tree.links.remove(link)
                shader.inputs["Metallic"].default_value = 0.0
    corners = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
    lo = Vector([min(p[i] for p in corners) for i in range(3)])
    hi = Vector([max(p[i] for p in corners) for i in range(3)])
    tris = sum(len(p.vertices) - 2 for m in meshes for p in m.data.polygons)
    return meshes, lo, hi, tris


def points(meshes, most=200_000):
    """The model's own points (up to `most`, evenly picked), so a cross-shaped thing is framed by itself, not its box."""
    out = []
    for m in meshes:
        co = np.empty(len(m.data.vertices) * 3, np.float32)
        m.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)[:: max(1, len(m.data.vertices) * len(meshes) // most)]
        mw = np.array(m.matrix_world)
        out.append(co @ mw[:3, :3].T + mw[:3, 3])
    return np.concatenate(out) if out else np.zeros((1, 3))


def frame(lo, hi, pts):
    """One camera for both: three-quarters from the front, a little above, the whole thing in view."""
    for o in [o for o in scene.objects if o.type in ("CAMERA", "LIGHT")]:
        bpy.data.objects.remove(o, do_unlink=True)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    az, el = math.radians(-35), math.radians(22)
    look = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    mid, size = (lo + hi) / 2, max(hi - lo)
    cam.data.type = "ORTHO"
    cam.location = mid + look * size * 3
    cam.rotation_euler = (-look).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_end = size * 10
    # fit: the model's points as the camera sees them
    bpy.context.view_layer.update()
    inv = np.array(cam.matrix_world.inverted())
    seen = pts @ inv[:3, :3].T + inv[:3, 3]
    (x0, y0), (x1, y1) = seen[:, :2].min(0), seen[:, :2].max(0)
    aspect = scene.render.resolution_x / scene.render.resolution_y
    cam.data.ortho_scale = max(x1 - x0, (y1 - y0) * aspect) * 1.08
    cam.location = cam.matrix_world @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    scene.collection.objects.link(sun)
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(-30))


def wire(meshes, size):
    ink = bpy.data.materials.new("ink")
    ink.use_nodes = True
    ink.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.08, 0.08, 0.1, 1)
    paper = bpy.data.materials.new("paper")
    paper.use_nodes = True
    paper.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.95, 0.95, 0.95, 1)
    for m in meshes:
        m.data.materials.clear()
        m.data.materials.append(paper)
        m.data.materials.append(ink)
        mod = m.modifiers.new("wire", "WIREFRAME")
        mod.thickness, mod.use_replace, mod.material_offset = size * 0.0012, False, 1
        mod.use_even_offset = False   # even offset throws long spikes off thin, sharp triangles


def shoot(path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# the original fixes the camera; the trimmed model is drawn from the same one (it is re-centred on the floor by the
# clean-up, so it is framed by its own box, which is the original's box moved)
meshes, lo, hi, tris = load(original)
done = os.path.exists(os.path.join(original_dir, "original-shaded.png"))
if not done:
    frame(lo, hi, points(meshes))
    shoot(os.path.join(original_dir, "original-shaded.png"))
    if tris <= 1_500_000:
        meshes, lo, hi, tris = load(original)
        frame(lo, hi, points(meshes))
        wire(meshes, max(hi - lo))
        shoot(os.path.join(original_dir, "original-wire.png"))
meshes, lo, hi, _ = load(trimmed)
frame(lo, hi, points(meshes))
shoot(os.path.join(trimmed_dir, "trimmed-shaded.png"))
meshes, lo, hi, _ = load(trimmed)
frame(lo, hi, points(meshes))
wire(meshes, max(hi - lo))
shoot(os.path.join(trimmed_dir, "trimmed-wire.png"))
print("DRAWN")
