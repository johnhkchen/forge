"""Clean-up for the dollhouse: a raw TRELLIS.2 mesh in, a small game piece out. Runs in a background Blender.

    blender -b --factory-startup -P scripts/cottage/clean.py -- RAW.glb OUT.glb [--tris 1500] [--tex 64] [--colours 12] [--yaw 0] [--height 1.78]

What it does, in order:
  1. joins the raw mesh into one object and welds it
  2. makes a light copy: skinned as one closed surface (TRELLIS gives many loose shells), then decimated to about --tris triangles
  3. unwraps the light copy onto a small square picture (--tex pixels a side) and bakes the raw mesh's colour onto it
  4. cuts the picture down to an indexed palette of --colours colours (k-means on the baked pixels; no dithering)
  5. turns it by --yaw degrees about the upright so its front faces the game's south, centres it and stands it on the floor
  6. writes OUT.glb (the light mesh and its picture) and OUT.json (what it measured)

The page fits the piece to its catalogue footprint, so the size written here does not matter; the proportions do.
"""
import json
import math
import os
import sys

import bpy
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
opt = lambda flag, default: type(default)(args[args.index(flag) + 1]) if flag in args else default
raw_path, out_path = os.path.abspath(args[0]), os.path.abspath(args[1])
TRIS, TEX, COLOURS, YAW = opt("--tris", 1500), opt("--tex", 64), opt("--colours", 12), opt("--yaw", 0.0)
VOXELS = opt("--voxels", 120)
LONG = opt("--long", "")       # "x" or "y": which way the piece's long side should lie, from its catalogue footprint ("" leaves it as it came)
HEIGHT = opt("--height", 0.0)   # a figure: sized to stand this tall, in metres (0: left at the size it came)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=raw_path)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
high = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
high.name = "raw"
raw_tris = sum(len(p.vertices) - 2 for p in high.data.polygons)

# the light copy
bpy.ops.object.duplicate()
low = bpy.context.view_layer.objects.active
low.name = "piece"
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=1e-5)
bpy.ops.object.mode_set(mode="OBJECT")
# TRELLIS meshes come as many loose shells, which will not collapse far: skin the shape as one closed surface first
# (--voxels says how fine the skin is: the piece's longest side over that many. A piece with thin slats or deep
# cubbies needs it finer, or the skin comes out in tatters.)
if VOXELS > 0:
    remesh = low.modifiers.new("skin", "REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = max(low.dimensions) / VOXELS
    bpy.ops.object.modifier_apply(modifier=remesh.name)
else:
    # --voxels 0: no skin. For an open shell (a relief panel with no back), which has no inside to skin: its loose
    # shells are welded where they touch instead, and it is collapsed in a few passes
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=max(low.dimensions) / 600)
    bpy.ops.object.mode_set(mode="OBJECT")
for _ in range(4 if VOXELS <= 0 else 1):
    now = sum(len(p.vertices) - 2 for p in low.data.polygons)
    if now <= TRIS * 1.05:
        break
    mod = low.modifiers.new("decimate", "DECIMATE")
    mod.ratio = min(1.0, TRIS / max(1, now))
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)

# every face looking outwards (a thin piece can come out of the skinning inside out, and is then drawn as specks)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")

# a fresh unwrap for the small picture
for layer in list(low.data.uv_layers):
    low.data.uv_layers.remove(layer)
low.data.uv_layers.new(name="piece")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.03, area_weight=0.0)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.shade_smooth()

image = bpy.data.images.new("piece", TEX, TEX, alpha=False)
material = bpy.data.materials.new("piece")
material.use_nodes = True
nodes = material.node_tree.nodes
tex = nodes.new("ShaderNodeTexImage")
tex.image = image
tex.interpolation = "Closest"
bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
material.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 1.0
bsdf.inputs["Metallic"].default_value = 0.0
low.data.materials.clear()
low.data.materials.append(material)
nodes.active = tex

# bake the raw mesh's colour (its base colour only: no light, no shadow) onto the light copy
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 4
scene.render.bake.use_selected_to_active = True
scene.render.bake.use_pass_direct = False
scene.render.bake.use_pass_indirect = False
scene.render.bake.use_pass_color = True
size = max(high.dimensions)
scene.render.bake.cage_extrusion = size * 0.03
scene.render.bake.max_ray_distance = size * 0.08
scene.render.bake.margin = 3
# The colour is baked as light given off, not as "diffuse colour": TRELLIS marks its surfaces as part metal, and
# a renderer's diffuse pass leaves the metal part out, which bakes a red coat nearly black.
for slot in high.material_slots:
    tree = slot.material.node_tree if slot.material and slot.material.use_nodes else None
    shader = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if tree else None
    out_node = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"), None) if tree else None
    if not shader or not out_node:
        continue
    glow = tree.nodes.new("ShaderNodeEmission")
    if shader.inputs["Base Color"].links:
        tree.links.new(shader.inputs["Base Color"].links[0].from_socket, glow.inputs["Color"])
    else:
        glow.inputs["Color"].default_value = shader.inputs["Base Color"].default_value
    tree.links.new(glow.outputs["Emission"], out_node.inputs["Surface"])
bpy.ops.object.select_all(action="DESELECT")
high.select_set(True)
low.select_set(True)
bpy.context.view_layer.objects.active = low
bpy.ops.object.bake(type="EMIT")

# an indexed palette: k-means over the baked pixels, each pixel snapped to its nearest colour
pixels = np.array(image.pixels[:], dtype=np.float32).reshape(-1, 4)
rgb = np.clip(pixels[:, :3], 0, 1) ** (1 / 2.2)   # work in the colours as seen
rng = np.random.default_rng(7)
centres = rgb[rng.choice(len(rgb), COLOURS, replace=False)].copy()
for _ in range(24):
    nearest = np.argmin(((rgb[:, None, :] - centres[None, :, :]) ** 2).sum(-1), axis=1)
    for k in range(COLOURS):
        if (nearest == k).any():
            centres[k] = rgb[nearest == k].mean(0)
        else:
            centres[k] = rgb[rng.integers(len(rgb))]
nearest = np.argmin(((rgb[:, None, :] - centres[None, :, :]) ** 2).sum(-1), axis=1)
used = len(np.unique(nearest))
pixels[:, :3] = centres[nearest] ** 2.2
pixels[:, 3] = 1.0
image.pixels[:] = pixels.reshape(-1).tolist()
image.filepath_raw = os.path.splitext(out_path)[0] + ".png"
image.file_format = "PNG"
image.save()
image.pack()

# front to the south, middle on the origin, standing on the floor
bpy.data.objects.remove(high, do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
low.select_set(True)
bpy.context.view_layer.objects.active = low
# TRELLIS nearly always stands a thing square, front to the front. When it does not, the piece lies across its
# catalogue footprint (--long x or y says which way its long side should lie): then it is given a quarter turn.
# --yaw, a half or quarter turn by eye, brings a front round to the south where that is still needed.
squared = 0.0
if LONG:
    flat = np.array([v.co[:2] for v in low.data.vertices])
    size = (flat[:, 0].max() - flat[:, 0].min(), flat[:, 1].max() - flat[:, 1].min())
    if (size[0] >= size[1]) != (LONG == "x") and abs(size[0] - size[1]) > 0.25 * max(size):
        squared = 90.0
low.rotation_mode = "XYZ"   # a .glb comes in turned by a quaternion, and a turn written any other way is ignored
low.rotation_euler[2] = math.radians(squared + YAW)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
co = np.array([v.co[:] for v in low.data.vertices])
lo, hi = co.min(0), co.max(0)
low.location = (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
if HEIGHT:
    k = HEIGHT / float(hi[2] - lo[2])
    low.scale = (k, k, k)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    lo, hi = lo * k, hi * k

bpy.ops.export_scene.gltf(filepath=out_path, export_format="GLB", use_selection=True, export_apply=True, export_image_format="AUTO", export_yup=True,
                          export_animations=False, export_skins=False, export_cameras=False, export_lights=False)
tris = sum(len(p.vertices) - 2 for p in low.data.polygons)
record = {"raw_triangles": raw_tris, "triangles": tris, "vertices": len(low.data.vertices), "picture": [TEX, TEX], "colours": int(used), "yaw": YAW, "squared_deg": squared,
          "size": [round(float(v), 4) for v in (hi - lo)], "bytes": os.path.getsize(out_path)}
with open(os.path.splitext(out_path)[0] + ".json", "w") as f:
    json.dump(record, f, indent=2)
print("CLEAN %s" % json.dumps(record))
