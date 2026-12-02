"""A quick, free test: does a small normal map, baked from the raw TRELLIS mesh onto the game mesh, bring the carved
detail back under banded light? Blender only (the dollhouse renderer has no normal maps yet).

    blender -b --factory-startup -P landscape/normal_test.py -- <name> [<name>...]

For each: the game mesh (cottage/meshes/<name>.glb) and its raw (cottage/raw/<name>/mesh.glb) are lined up by their
bounding boxes (and the quarter turn that fits best), the raw's normals are baked into the game mesh's own unwrap at 64
and 128 pixels, and the game mesh is pictured three ways under one sun through a four-band ramp (the dollhouse's banded
light): its colours alone, with the 64 px normal map, with the 128 px one. Drawn small (as at 32 pixels a metre) and
blown up with square pixels. Writes landscape/detail/normal-<name>.png and prints the sizes.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "landscape", "detail")
names = sys.argv[sys.argv.index("--") + 1:]


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in new:
        o.select_set(True)
    bpy.context.view_layer.objects.active = new[0]
    if len(new) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def box(o):
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def fit(high, low):
    """Turn and scale the raw onto the game mesh: the quarter turn whose surface lies closest."""
    llo, lhi = box(low)
    best = None
    base = high.matrix_world.copy()
    for quarter in range(4):
        high.matrix_world = Matrix.Rotation(quarter * math.pi / 2, 4, "Z") @ base
        bpy.context.view_layer.update()
        hlo, hhi = box(high)
        k = (lhi - llo).z / max(1e-6, (hhi - hlo).z)
        centre_h, centre_l = (hlo + hhi) / 2, (llo + lhi) / 2
        m = Matrix.Translation(Vector((centre_l.x, centre_l.y, llo.z))) @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector((centre_h.x, centre_h.y, hlo.z)))
        high.matrix_world = m @ Matrix.Rotation(quarter * math.pi / 2, 4, "Z") @ base
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        tree = BVHTree.FromObject(high, dg)
        verts = [low.matrix_world @ v.co for v in low.data.vertices[:: max(1, len(low.data.vertices) // 300)]]
        far = sum((tree.find_nearest(p)[3] or 0) for p in verts) / len(verts)
        if best is None or far < best[0]:
            best = (far, high.matrix_world.copy(), quarter)
    high.matrix_world = best[1]
    bpy.context.view_layer.update()
    return best


def ramp_material(colour_image, normal_image):
    mat = bpy.data.materials.new("banded")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    diffuse = nt.nodes.new("ShaderNodeBsdfDiffuse")
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = colour_image; tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], diffuse.inputs["Color"])
    if normal_image:
        nm = nt.nodes.new("ShaderNodeTexImage"); nm.image = normal_image; nm.image.colorspace_settings.name = "Non-Color"; nm.interpolation = "Closest"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(nm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], diffuse.inputs["Normal"])
    # the dollhouse's banded light: the lit colour through a ramp of four hard steps
    to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diffuse.outputs["BSDF"], to_rgb.inputs["Shader"])
    sep = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(to_rgb.outputs["Color"], sep.inputs["Color"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.45, 0.45, 0.45, 1)
    els[1].position, els[1].color = 0.12, (0.7, 0.7, 0.7, 1)
    e = els.new(0.3); e.color = (0.9, 0.9, 0.9, 1)
    e = els.new(0.5); e.color = (1.08, 1.08, 1.08, 1)
    nt.links.new(sep.outputs["Val"], ramp.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = "MULTIPLY"; mix.inputs["Fac"].default_value = 1
    nt.links.new(tex.outputs["Color"], mix.inputs[1]); nt.links.new(ramp.outputs["Color"], mix.inputs[2])
    emit = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


for name in names:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    low = load(os.path.join(REPO, "cottage", "meshes", name + ".glb"))
    colour = next((n.image for s in low.material_slots for n in s.material.node_tree.nodes if n.type == "TEX_IMAGE"), None)
    high = load(os.path.join(REPO, "cottage", "raw", name, "mesh.glb"))
    far, _, quarter = fit(high, low)
    size = (box(low)[1] - box(low)[0]).length
    print(f"NORMAL {name}: raw lined up at a {quarter * 90} degree turn, mean gap {far / size * 100:.1f}% of its size", flush=True)
    scene.render.engine = "CYCLES"; scene.cycles.samples = 1; scene.cycles.device = "CPU"
    maps = {}
    for px in (64, 128):
        img = bpy.data.images.new(f"{name}-normal-{px}", px, px)
        img.colorspace_settings.name = "Non-Color"
        mat = low.material_slots[0].material
        node = mat.node_tree.nodes.new("ShaderNodeTexImage"); node.image = img
        mat.node_tree.nodes.active = node
        bpy.ops.object.select_all(action="DESELECT")
        high.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
        bpy.ops.object.bake(type="NORMAL", use_selected_to_active=True, cage_extrusion=size * 0.03, max_ray_distance=size * 0.08, margin=2)
        mat.node_tree.nodes.remove(node)
        img.filepath_raw = os.path.join(OUT, ".work", f"{name}-normal-{px}.png"); img.file_format = "PNG"
        os.makedirs(os.path.dirname(img.filepath_raw), exist_ok=True)
        img.save()
        maps[px] = img
        print(f"NORMAL {name}: {px} px map, {px * px * 4 / 1024:.0f} KB on the graphics card uncompressed ({px * px * 4 / 1024 / 4:.0f} KB as a compressed texture)", flush=True)
    high.hide_render = True
    # three pictures of the game mesh, as small as the game draws it at 32 pixels a metre
    scene.render.engine = "BLENDER_EEVEE"
    lo_b, hi_b = box(low)
    tall = (hi_b - lo_b).z
    # as big as the game draws it at 32 pixels a metre: the oak is 3 m across, the boulder as the garden uses it (1.4 m)
    scene.render.resolution_x = scene.render.resolution_y = {"oak": 140, "boulder": 64}.get(name, 96)
    scene.render.filter_size = 0.01   # (no soft edges: the game draws hard pixels)
    scene.render.film_transparent = True
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3
    sun.rotation_euler = (math.radians(55), 0, math.radians(-40)); scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.type = "ORTHO"; cam.data.ortho_scale = size * 1.05
    centre = (lo_b + hi_b) / 2
    d = Vector((math.sin(math.radians(45)) * math.cos(math.radians(30)), -math.cos(math.radians(45)) * math.cos(math.radians(30)), math.sin(math.radians(30))))
    cam.location = centre + d * size * 3; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam.data.clip_end = size * 10
    scene.collection.objects.link(cam); scene.camera = cam
    shots = []
    for tag, nmap in (("colour", None), ("normal64", maps[64]), ("normal128", maps[128])):
        low.material_slots[0].material = ramp_material(colour, nmap)
        path = os.path.join(OUT, ".work", f"{name}-{tag}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        shots.append(path)
    print("NORMAL shots " + " ".join(shots), flush=True)
