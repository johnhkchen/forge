"""Clean-up for the dollhouse: a raw TRELLIS.2 mesh in, a small game piece out. Runs in a background Blender.

    blender -b --factory-startup -P scripts/cottage/clean.py -- RAW.glb OUT.glb [--tris 1500] [--tex 128] [--bake 1024]
        [--colours 16] [--picture CODEX.png --palette-from-picture [--project]] [--unwrap 80] [--mode 2]
        [--voxels 120] [--long x|y] [--yaw 0] [--height 1.78]

What it does, in order:
  1. joins the raw mesh into one object and welds it
  2. makes a light copy: skinned as one closed surface (TRELLIS gives many loose shells), then decimated to about --tris triangles
  3. unwraps the light copy and bakes the raw mesh's colour onto it BIG (--bake pixels a side), as light given off
     (TRELLIS marks surfaces part metal, which a diffuse bake darkens), lifted a little off black so a ray that found
     nothing can be told from black paint
  4. gathers the baked colours into a palette of --colours (k-means in CIE Lab). These are the piece's colour REGIONS
  5. with --picture and --palette-from-picture: finds the angle the Codex picture was taken from (the one at which
     the mesh's outline best matches the picture's), and gives each region the colour the picture has where that
     region shows: the middle colour of the picture's pixels that land on it. Only when the outlines agree, and only
     for a region where the picture is one colour. TRELLIS's shapes, the picture's colours.
     (--project also lays the picture's own pixels on the faces that look at its camera. It measures closest to the
     picture and looks worst: speckle wherever mesh and picture disagree by a pixel. Off unless asked for.)
  6. brings the bake down to --tex pixels by majority (the colour most of each block has, never an average, which is
     a colour that was not there), cleans the fills (--mode), and grows every edge out into the empty texels
  7. turns it if it lies across its footprint (--long) or needs it (--yaw), centres it and stands it on the floor
  8. writes OUT.glb (the light mesh and its picture), OUT.png and OUT.json (what it measured)

scripts/cottage/lab.py compares these steps on the same pieces, with numbers; evidence/cottage/lab/ has the sheets.
The page fits the piece to its catalogue footprint, so the size written here does not matter; the proportions do.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
opt = lambda flag, default: type(default)(args[args.index(flag) + 1]) if flag in args else default
raw_path, out_path = os.path.abspath(args[0]), os.path.abspath(args[1])
TRIS, TEX, COLOURS, YAW = opt("--tris", 1500), opt("--tex", 128), opt("--colours", 16), opt("--yaw", 0.0)
VOXELS = opt("--voxels", 120)
BAKE = opt("--bake", 0) or min(1024, TEX * 4)   # the colour is baked this big first, then brought down to --tex
BAKE = max(1, round(BAKE / TEX)) * TEX
UNWRAP = opt("--unwrap", 80.0)                    # faces within this many degrees of one direction share a piece of the unwrap
MODE = opt("--mode", 2)                           # passes of the clean-fill filter
PICTURE = opt("--picture", "")                    # the Codex picture the mesh was made from
PALETTE_FROM_PICTURE = "--palette-from-picture" in args   # each colour region takes the colour the picture has there
SHIFT_TO_PICTURE = "--shift-to-picture" in args           # (tried, and no good: every colour moved by the same amount)
PROJECT = "--project" in args                     # lay the picture back onto the faces that look at its camera
PROJECT_MIN = opt("--project-min", 0.88)          # the picture is only trusted when its outline and the mesh's agree at least this well
SPREAD = opt("--spread", 12.0)                    # ...and, region by region, when the picture is one colour there (Lab)
LIFT = 0.03
SHAPE = opt("--shape", "smooth")                  # lumps: skin and collapse (the first way); smooth: the skin smoothed and laid back on the raw first; quad: then re-drawn as an even grid of quads
PAINT = opt("--paint", "texture")                 # texture: a small picture; patches: no picture, the colour regions cut into the mesh and each face one flat colour
PATCH_ANGLE = opt("--patch-angle", 14.0)          # patches: faces of one colour within this many degrees are melted into one
DENSE = opt("--dense", 4.0)                       # patches: the regions are found on a mesh this many times the triangle budget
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
goal = int(TRIS * DENSE) if PAINT == "patches" else TRIS
if VOXELS > 0 and SHAPE in ("smooth", "quad"):
    # The skin comes off a grid of little cubes and keeps their steps, and collapsing a stepped surface leaves lumps:
    # an unwrap of a lumpy thing is a hundred scraps. So the steps are smoothed away, and the smoothed skin is laid
    # back onto the raw surface so it has not shrunk, and smoothed once more, lightly.
    relax = low.modifiers.new("relax", "SMOOTH")
    relax.factor, relax.iterations = 0.6, 10
    bpy.ops.object.modifier_apply(modifier=relax.name)
    wrap = low.modifiers.new("wrap", "SHRINKWRAP")
    wrap.target, wrap.wrap_method = high, "NEAREST_SURFACEPOINT"
    bpy.ops.object.modifier_apply(modifier=wrap.name)
    relax = low.modifiers.new("relax", "SMOOTH")
    relax.factor, relax.iterations = 0.5, 3
    bpy.ops.object.modifier_apply(modifier=relax.name)
quadded = False
if VOXELS > 0 and SHAPE == "quad":
    # ...and re-drawn as an even grid of quads that follows the form (QuadriFlow), at the size wanted: no collapse at all
    try:
        got = bpy.ops.object.quadriflow_remesh(mode="FACES", target_faces=max(200, goal // 2), use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=False, smooth_normals=True, seed=1)
        quadded = "FINISHED" in got and len(low.data.polygons) > 50
    except RuntimeError:
        quadded = False
for _ in range(0 if quadded else 4 if VOXELS <= 0 else 1):
    now = sum(len(p.vertices) - 2 for p in low.data.polygons)
    if now <= goal * 1.05:
        break
    mod = low.modifiers.new("decimate", "DECIMATE")
    mod.ratio = min(1.0, goal / max(1, now))
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)

# every face looking outwards (a thin piece can come out of the skinning inside out, and is then drawn as specks)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")

# a fresh unwrap for the picture. The pieces of the unwrap (islands) are what a small picture is spent on: many
# little ones waste it on their edges, so the faces are gathered by which way they look within --unwrap degrees
# (66 makes hundreds of scraps of a rounded toy; 80 makes a few dozen), every island at the same texels a metre.
for layer in list(low.data.uv_layers):
    low.data.uv_layers.remove(layer)
low.data.uv_layers.new(name="piece")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(UNWRAP), island_margin=2.5 / TEX, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(margin=2.5 / TEX)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.shade_smooth()


def count_islands(mesh):
    """How many separate pieces the unwrap is in."""
    uv = mesh.uv_layers.active.data
    root = {}

    def find(a):
        while root.setdefault(a, a) != a:
            root[a] = root[root[a]]
            a = root[a]
        return a
    for poly in mesh.polygons:
        keys = [(mesh.loops[i].vertex_index, round(uv[i].uv[0], 5), round(uv[i].uv[1], 5)) for i in poly.loop_indices]
        for k in keys[1:]:
            root[find(k)] = find(keys[0])
    return len({find(k) for k in list(root)})


islands = count_islands(low.data)

image = bpy.data.images.new("piece", BAKE, BAKE, alpha=True)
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

# bake the raw mesh's colour (its base colour only: no light, no shadow) onto the light copy, big (--bake), with no
# margin: which texels a face really covers is wanted, and the edges are grown afterwards, here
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
scene.render.bake.max_ray_distance = size * 0.12
scene.render.bake.margin = 0
scene.render.bake.use_clear = True
# The colour is baked as light given off, not as "diffuse colour": TRELLIS marks its surfaces as part metal, and
# a renderer's diffuse pass leaves the metal part out, which bakes a red coat nearly black.
for slot in high.material_slots:
    tree = slot.material.node_tree if slot.material and slot.material.use_nodes else None
    shader = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if tree else None
    out_node = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"), None) if tree else None
    if not shader or not out_node:
        continue
    glow = tree.nodes.new("ShaderNodeEmission")
    # ...lifted a little off black (3%, taken off again below), so a texel whose ray found nothing, which bakes pure
    # black, can be told from a texel of black paint. Those misses were the dark cracks along the seams.
    lift = tree.nodes.new("ShaderNodeMix")
    lift.data_type = "RGBA"
    lift.inputs[0].default_value = LIFT
    lift.inputs[7].default_value = (1, 1, 1, 1)
    if shader.inputs["Base Color"].links:
        tree.links.new(shader.inputs["Base Color"].links[0].from_socket, lift.inputs[6])
    else:
        lift.inputs[6].default_value = shader.inputs["Base Color"].default_value
    tree.links.new(lift.outputs[2], glow.inputs["Color"])
    tree.links.new(glow.outputs["Emission"], out_node.inputs["Surface"])
bpy.ops.object.select_all(action="DESELECT")
high.select_set(True)
low.select_set(True)
bpy.context.view_layer.objects.active = low
bpy.ops.object.bake(type="EMIT")
baked = np.array(image.pixels[:], dtype=np.float32).reshape(BAKE, BAKE, 4)
as_light = np.where(baked[:, :, :3] > 0.04045, ((baked[:, :, :3] + 0.055) / 1.055) ** 2.4, baked[:, :, :3] / 12.92)   # an 8-bit picture holds colours as seen
covered = (baked[:, :, 3] > 0.5) & (as_light.max(-1) > LIFT * 0.5)       # a ray that found nothing is not a colour
as_light = np.clip((as_light - LIFT) / (1 - LIFT), 0, 1)
seen = np.where(as_light > 0.0031308, 1.055 * as_light ** (1 / 2.4) - 0.055, 12.92 * as_light)


def lab(rgb):
    """sRGB (0..1, as seen) to CIE Lab, so that "nearest colour" means nearest to the eye."""
    lin = np.where(rgb > 0.04045, ((rgb + 0.055) / 1.055) ** 2.4, rgb / 12.92)
    xyz = lin @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def unlab(c):
    """CIE Lab back to sRGB as seen."""
    fy = (c[..., 0] + 16) / 116
    f = np.stack([fy + c[..., 1] / 500, fy, fy - c[..., 2] / 200], -1)
    xyz = np.where(f > 0.2069, f ** 3, (f - 16 / 116) / 7.787) * np.array([0.9505, 1.0, 1.089])
    lin = xyz @ np.array([[3.2406, -0.9689, 0.0557], [-1.5372, 1.8758, -0.2040], [-0.4986, 0.0415, 1.0570]])
    lin = np.clip(lin, 0, 1)
    return np.where(lin > 0.0031308, 1.055 * lin ** (1 / 2.4) - 0.055, 12.92 * lin)


def kmeans(points, k, rounds=24, seed=7):
    """k colours for a cloud of Lab points: the centres, starting from points spread through it."""
    rng = np.random.default_rng(seed)
    if len(points) > 40000:
        points = points[rng.choice(len(points), 40000, replace=False)]
    centres = [points[rng.integers(len(points))]]
    for _ in range(k - 1):   # each next start is far from the ones so far, so a small bright thing gets a colour of its own
        far = np.min(((points[:, None, :] - np.array(centres)[None, :, :]) ** 2).sum(-1), axis=1)
        centres.append(points[np.argmax(far * rng.uniform(0.6, 1.0, len(points)))])
    centres = np.array(centres)
    for _ in range(rounds):
        near = np.argmin(((points[:, None, :] - centres[None, :, :]) ** 2).sum(-1), axis=1)
        for i in range(k):
            if (near == i).any():
                centres[i] = points[near == i].mean(0)
    return centres


def nearest(points, centres):
    """Which centre each point is nearest, worked out a part at a time."""
    return np.concatenate([np.argmin(((part[:, None, :] - centres[None, :, :]) ** 2).sum(-1), axis=1) for part in np.array_split(points, max(1, len(points) // 20000))])


def picture_pixels(path, side=384):
    """The source picture, small, and which of its pixels are the thing (not the white it stands on: found by
    flooding in from the edges, so a white beard or snow inside the outline still counts)."""
    im = bpy.data.images.load(path)
    w, h = im.size
    full = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    ys, xs = (np.arange(side) * h // side), (np.arange(side) * w // side)
    small = full[ys][:, xs, :3]
    white = small.min(-1) > 0.93
    corner = np.median(np.stack([small[0, 0], small[0, -1], small[-1, 0], small[-1, -1]]), 0)
    if corner.min() <= 0.93:   # a picture drawn on a plain grey or coloured ground (pale pieces are): the ground is that colour
        white = np.abs(small - corner).max(-1) < 0.06
    ground = np.zeros_like(white)
    ground[0, :], ground[-1, :], ground[:, 0], ground[:, -1] = white[0, :], white[-1, :], white[:, 0], white[:, -1]
    for _ in range(side * 2):
        grown = ground.copy()
        grown[1:, :] |= ground[:-1, :]; grown[:-1, :] |= ground[1:, :]; grown[:, 1:] |= ground[:, :-1]; grown[:, :-1] |= ground[:, 1:]
        grown &= white
        if (grown == ground).all():
            break
        ground = grown
    thing = ~ground
    # one pixel in from the outline: the edge pixels are part background
    inner = thing.copy()
    inner[1:, :] &= thing[:-1, :]; inner[:-1, :] &= thing[1:, :]; inner[:, 1:] &= thing[:, :-1]; inner[:, :-1] &= thing[:, 1:]
    return small, thing, inner


picture = picture_pixels(PICTURE) if PICTURE else None
record_fit = None

if picture and SHIFT_TO_PICTURE:
    # The intended colours are the picture's, and TRELLIS drifts from them as a whole: darker, greyer (a cream stripe
    # comes back olive, a red coat maroon). So its colours are moved as a whole to where the picture's are: the same
    # middle, the same spread, in lightness and in each colour direction. What was two colours stays two colours.
    moved, want = lab(seen[covered]), lab(picture[0][picture[2]])
    for ch in range(3):
        t_lo, t_mid, t_hi = np.percentile(moved[:, ch], [5, 50, 95])
        p_lo, p_mid, p_hi = np.percentile(want[:, ch], [5, 50, 95])
        gain = float(np.clip((p_hi - p_lo) / max(t_hi - t_lo, 1e-3), 0.7, 1.8))
        moved[:, ch] = (moved[:, ch] - t_mid) * gain + p_mid
    seen[covered] = np.clip(unlab(moved), 0, 1)

# ---- the source picture laid back onto the piece, where the piece faces the picture's camera (--project) ----
pairs = None
if picture and (PROJECT or PALETTE_FROM_PICTURE):
    small, thing, inner = picture
    side = small.shape[0]
    cloud = np.array([v.co[:] for v in high.data.vertices], dtype=np.float32)
    if len(cloud) > 30000:
        cloud = cloud[np.random.default_rng(3).choice(len(cloud), 30000, replace=False)]
    ys, xs = np.nonzero(thing)
    box = (xs.min(), xs.max() + 1, ys.min(), ys.max() + 1)
    target = np.zeros((96, 96), bool)
    target[((ys - box[2]) * 96 // (box[3] - box[2])).clip(0, 95), ((xs - box[0]) * 96 // (box[1] - box[0])).clip(0, 95)] = True

    def frame(az, el):
        """The picture camera's right, up and towards-the-camera, looking from `az` degrees round and `el` up."""
        a, e = math.radians(az), math.radians(el)
        towards = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)], dtype=np.float32)   # the front is -y
        right = np.cross(np.array([0, 0, 1], dtype=np.float32), towards); right /= np.linalg.norm(right)
        return right, np.cross(towards, right), towards

    best = None
    for el in range(0, 46, 5):
        for az in range(-70, 71, 5):
            right, up, _ = frame(az, el)
            u, v = cloud @ right, cloud @ up
            shape = np.zeros((96, 96), bool)
            shape[((v.max() - v) * 95 / max(v.max() - v.min(), 1e-6)).astype(int), ((u - u.min()) * 95 / max(u.max() - u.min(), 1e-6)).astype(int)] = True
            for _ in range(2):   # the points are a dust: thicken it into a shape
                grown = shape.copy()
                grown[1:, :] |= shape[:-1, :]; grown[:-1, :] |= shape[1:, :]; grown[:, 1:] |= shape[:, :-1]; grown[:, :-1] |= shape[:, 1:]
                shape = grown
            aspect = ((u.max() - u.min()) / max(v.max() - v.min(), 1e-6)) / ((box[1] - box[0]) / (box[3] - box[2]))
            score = (shape & target).sum() / max((shape | target).sum(), 1) - 0.5 * abs(math.log(aspect))
            if best is None or score > best[0]:
                best = (score, az, el, (u.min(), u.max(), v.min(), v.max()))
    score, az, el, span = best
    record_fit = {"azimuth": az, "elevation": el, "outline_shared": round(float(score), 3)}
    # where each texel of the bake is on the piece, and which way it faces
    where = bpy.data.images.new("where", BAKE, BAKE, alpha=True, float_buffer=True)
    faces = bpy.data.images.new("faces", BAKE, BAKE, alpha=True, float_buffer=True)
    scene.render.bake.use_selected_to_active = False
    bpy.ops.object.select_all(action="DESELECT")
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    tex.image = where
    bpy.ops.object.bake(type="POSITION")
    tex.image = faces
    scene.render.bake.normal_space = "OBJECT"
    bpy.ops.object.bake(type="NORMAL")
    tex.image = image
    pos = np.array(where.pixels[:], dtype=np.float32).reshape(BAKE, BAKE, 4)[:, :, :3]
    nor = np.array(faces.pixels[:], dtype=np.float32).reshape(BAKE, BAKE, 4)[:, :, :3] * 2 - 1
    # the position bake comes back on a scale of its own: set it against the piece's own box
    corners = np.array([v.co[:] for v in low.data.vertices], dtype=np.float32)
    lo_p, hi_p = pos[covered].min(0), pos[covered].max(0)
    pos = corners.min(0) + (pos - lo_p) / np.maximum(hi_p - lo_p, 1e-9) * (corners.max(0) - corners.min(0))
    right, up, towards = frame(az, el)
    px = (pos @ right - span[0]) / (span[1] - span[0]) * (box[1] - box[0]) + box[0]
    py = (span[3] - pos @ up) / (span[3] - span[2]) * (box[3] - box[2]) + box[2]
    xi, yi = np.clip(px.astype(int), 0, side - 1), np.clip(py.astype(int), 0, side - 1)
    facing = nor @ towards
    weight = np.clip((facing - 0.45) / 0.3, 0, 1) * inner[yi, xi] * covered
    # nothing between it and the camera
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(low, bpy.context.evaluated_depsgraph_get())
    ray = Vector(towards.tolist())
    for y, x in zip(*np.nonzero(weight > 0)):
        p = Vector(pos[y, x].tolist())
        if tree.ray_cast(p + ray * (size * 0.01), ray)[0] is not None:
            weight[y, x] = 0
    record_fit["texels_from_picture"] = round(float((weight > 0.5).sum() / max(covered.sum(), 1)), 3)
    record_fit["used"] = bool(score > PROJECT_MIN)
    if score > PROJECT_MIN:
        pairs = (weight, small[yi, xi].copy())   # for each texel the picture can see: how squarely, and the picture's colour there
    if score > PROJECT_MIN and PROJECT:
        seen = seen * (1 - weight[..., None]) + small[yi, xi] * weight[..., None]

# ---- an indexed palette, and every texel snapped to it ----
flat = lab(seen[covered])
centres = kmeans(flat, COLOURS)
index = nearest(flat, centres)
rgb_flat = seen[covered]
paint = np.array([rgb_flat[index == i].mean(0) if (index == i).any() else [0.5, 0.5, 0.5] for i in range(COLOURS)], dtype=np.float32)
repainted = 0
if pairs is not None and PALETTE_FROM_PICTURE:
    # The intended colours are the picture's; TRELLIS drifts from them (a cream stripe comes back olive, a red coat
    # maroon), and not by the same amount everywhere. But TRELLIS's regions are right. So each colour region keeps its
    # shape and takes the colour the picture has where that region shows: the middle colour of all the picture's
    # pixels that land on it, which a little misalignment at its edges does not move. A region the picture never
    # sees (the back, the underside) moves by as much as its nearest seen neighbour in colour did.
    weight_flat, picture_flat = pairs[0][covered], pairs[1][covered]
    before, seen_enough = lab(paint), np.zeros(COLOURS, bool)
    after = before.copy()
    for i in range(COLOURS):
        mine = (index == i) & (weight_flat > 0.6)
        if mine.sum() >= max(40, 0.004 * len(index)):
            there = lab(picture_flat[mine])
            middle = np.median(there, axis=0)
            # only if the picture is one colour there too: where it is a mixture, the region and the picture do not
            # lie on each other (a seat's green and its snow's white, averaged, is neither)
            if np.median(np.sqrt(((there - middle) ** 2).sum(-1))) < SPREAD:
                after[i] = middle
                seen_enough[i] = True
    if seen_enough.any():
        for i in np.nonzero(~seen_enough)[0]:
            like = np.nonzero(seen_enough)[0][np.argmin(((before[seen_enough] - before[i]) ** 2).sum(-1))]
            after[i] = before[i] + (after[like] - before[like])
        paint = np.clip(unlab(after), 0, 1).astype(np.float32)
        repainted = int(seen_enough.sum())
big = np.full((BAKE, BAKE), -1, np.int32)
big[covered] = index

# ---- down to the picture's own size: each texel takes the colour most of its part of the bake has (not their
#      average, which is a colour that was never there) ----
step = BAKE // TEX
blocks = big.reshape(TEX, step, TEX, step).transpose(0, 2, 1, 3).reshape(TEX, TEX, step * step)
counts = np.stack([(blocks == i).sum(-1) for i in range(COLOURS)], -1)
small_index = np.where(counts.sum(-1) > 0, counts.argmax(-1), -1)


def neighbours(grid):
    """The eight texels round each texel (-1 past the edge)."""
    padded = np.pad(grid, 1, constant_values=-1)
    return np.stack([padded[1 + dy:1 + dy + grid.shape[0], 1 + dx:1 + dx + grid.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx], -1)


# ---- clean fills: a texel that most of its neighbours disagree with takes their colour (--mode passes). A stripe's
#      edge stays where it is: along an edge a texel has as many neighbours of its own colour as of the other ----
for _ in range(MODE):
    around = neighbours(small_index)
    tally = np.stack([(around == i).sum(-1) for i in range(COLOURS)], -1)
    most, own_count = tally.argmax(-1), np.take_along_axis(tally, np.clip(small_index, 0, None)[..., None], -1)[..., 0]
    change = (small_index >= 0) & (tally.max(-1) >= 5) & (own_count <= 2)
    small_index = np.where(change, most, small_index)
# ---- and the edges grown outwards into the empty texels, so a seam never reads the black beside it ----
for _ in range(TEX):
    empty = small_index < 0
    if not empty.any():
        break
    around = neighbours(small_index)
    fill = around.max(-1)
    small_index = np.where(empty & (fill >= 0), fill, small_index)
small_index = np.clip(small_index, 0, None)

patches = None
if PAINT == "patches":
    # ---- colour as geometry: no picture at all. Each face of the (dense) mesh is the colour most of it is in the bake;
    #      a face its neighbours all disagree with takes theirs; then faces of one colour that lie nearly flat together
    #      are melted into one, never across a colour's edge. A stripe's edge, a flame's edge, is an edge of the mesh. ----
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(low.data)
    bm.faces.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.active
    face_colour = []
    for f in bm.faces:
        uvs = [l[uv_layer].uv for l in f.loops]
        mid = sum(uvs, Vector((0, 0))) / len(uvs)
        votes = {}
        for q in [mid] + [mid.lerp(u, 0.6) for u in uvs]:
            k = int(big[min(BAKE - 1, max(0, int(q.y * BAKE))), min(BAKE - 1, max(0, int(q.x * BAKE)))])
            if k >= 0:
                votes[k] = votes.get(k, 0) + 1
        face_colour.append(max(votes, key=votes.get) if votes else -1)
    for _ in range(2 + MODE):
        changed = list(face_colour)
        for f in bm.faces:
            around = [face_colour[g.index] for e in f.edges for g in e.link_faces if g is not f and face_colour[g.index] >= 0]
            if not around:
                continue
            most = max(set(around), key=around.count)
            if face_colour[f.index] < 0 or (most != face_colour[f.index] and around.count(face_colour[f.index]) == 0) or (around.count(most) >= len(around) - 0 and len(around) >= 3 and most != face_colour[f.index] and around.count(face_colour[f.index]) <= 0):
                changed[f.index] = most
        face_colour = changed
    low.data.materials.clear()   # (before the faces are numbered: clearing the slots sets every face back to the first)
    for i in range(COLOURS):
        low.data.materials.append(bpy.data.materials.new("region %d" % i))
    for f in bm.faces:
        f.material_index = max(0, face_colour[f.index])
    bm.to_mesh(low.data)
    bm.free()
    dense_tris = sum(len(p.vertices) - 2 for p in low.data.polygons)
    melt = low.modifiers.new("melt", "DECIMATE")
    melt.decimate_type = "DISSOLVE"
    melt.angle_limit = math.radians(PATCH_ANGLE)
    melt.delimit = {"MATERIAL"}
    bpy.ops.object.select_all(action="DESELECT")
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    bpy.ops.object.modifier_apply(modifier=melt.name)
    tri = low.modifiers.new("triangles", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)
    # the colour rides on the mesh's corners (as light, the way a .glb keeps it); the picture and the unwrap go
    colour = low.data.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    as_light_paint = np.where(paint > 0.04045, ((paint + 0.055) / 1.055) ** 2.4, paint / 12.92)
    for poly in low.data.polygons:
        for li in poly.loop_indices:
            colour.data[li].color = (*as_light_paint[poly.material_index].tolist(), 1.0)
    low.data.color_attributes.active_color = colour
    low.data.color_attributes.render_color_index = low.data.color_attributes.find("Col")
    used = len({poly.material_index for poly in low.data.polygons})
    for poly in low.data.polygons:
        poly.material_index = 0
    low.data.materials.clear()
    low.data.materials.append(bpy.data.materials.new("piece"))
    for layer in list(low.data.uv_layers):
        low.data.uv_layers.remove(layer)
    bpy.ops.object.shade_smooth()
    patches = {"dense_triangles": dense_tris, "melt_deg": PATCH_ANGLE}
used = len(np.unique(small_index))
final = bpy.data.images.new("piece picture", TEX, TEX, alpha=False)
if PAINT == "patches":
    TEX = 0
if PAINT != "patches":
    out_pixels = np.ones((TEX, TEX, 4), np.float32)
    out_pixels[:, :, :3] = paint[small_index]
    final.pixels[:] = out_pixels.reshape(-1).tolist()
    final.filepath_raw = os.path.splitext(out_path)[0] + ".png"
    final.file_format = "PNG"
    final.save()
    final.pack()
    tex.image = final
bpy.data.images.remove(image)
image = final
if PAINT == "patches":
    bpy.data.images.remove(final)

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
                          export_animations=False, export_skins=False, export_cameras=False, export_lights=False,
                          **({"export_vertex_color": "ACTIVE", "export_all_vertex_colors": False, "export_active_vertex_color_when_no_material": True} if PAINT == "patches" else {}))
tris = sum(len(p.vertices) - 2 for p in low.data.polygons)
record = {"raw_triangles": raw_tris, "triangles": tris, "vertices": len(low.data.vertices), "picture": [TEX, TEX], "colours": int(used), "shape": "quad" if quadded else "lumps" if (VOXELS <= 0 or SHAPE == "lumps") else "smooth", "paint": PAINT, "patches": patches, "bake": BAKE, "unwrap_deg": UNWRAP, "islands": islands, "mode": MODE, "palette": "picture" if repainted else "shifted" if (PICTURE and SHIFT_TO_PICTURE) else "bake", "regions_repainted": repainted, "projected": record_fit, "yaw": YAW, "squared_deg": squared,
          "size": [round(float(v), 4) for v in (hi - lo)], "bytes": os.path.getsize(out_path)}
with open(os.path.splitext(out_path)[0] + ".json", "w") as f:
    json.dump(record, f, indent=2)
print("CLEAN %s" % json.dumps(record))
