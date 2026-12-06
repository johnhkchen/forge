"""Pictures and numbers for the texture lab: raw TRELLIS against each way of baking it. Background Blender, free.

    blender -b --factory-startup -P scripts/cottage/lab_render.py -- OUT_DIR SIZE_M PICTURE.png AZ EL label=file.glb [label=file.glb ...]

The first file is the raw mesh, the yardstick. Every mesh is pictured the same way, so raw and baked can be set side
by side: Blender's workbench with its neutral studio light, colour straight from the texture (it takes no notice of
TRELLIS's part-metal surfaces, which is what made the earlier comparison dark), on white. Twice each:
  close   512 pixels, from the game's corner (south-east, 30 degrees down)
  game    the same view at the game's own size, 32 pixels a metre, as it is seen in play
and once flat (no light at all) from the angle the source picture was taken (AZ, EL), to measure against the picture.

Prints LAB {json}: for each mesh, the colour difference from raw and from the source picture (CIE Lab, 0 is the same,
about 2 is just noticeable), how much of it is speckle at game size, how crisp its edges are, and its picture's memory.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
out, size_m, picture_path, az, el = os.path.abspath(args[0]), float(args[1]), args[2], float(args[3]), float(args[4])
entries = [a.split("=", 1) for a in args[5:]]
os.makedirs(out, exist_ok=True)


def lab(rgb):
    lin = np.where(rgb > 0.04045, ((rgb + 0.055) / 1.055) ** 2.4, rgb / 12.92)
    xyz = lin @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def read(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im)
    return px


def shoot(obj, name, towards, pixels, flat=False, frame=None):
    """One picture of the object from the direction `towards` (object to camera), filling the frame."""
    scene = bpy.context.scene
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    mid = sum(corners, Vector()) / 8
    towards = Vector(towards).normalized()
    right = Vector((0, 0, 1)).cross(towards).normalized()
    up = towards.cross(right)
    us, vs = [(c - mid).dot(right) for c in corners], [(c - mid).dot(up) for c in corners]
    if frame == "tight":   # the frame is the outline's own box, as the picture is cropped to its own
        every = max(1, len(obj.data.vertices) // 20000)
        verts = [obj.matrix_world @ obj.data.vertices[i].co for i in range(0, len(obj.data.vertices), every)]
        us, vs = [(p - mid).dot(right) for p in verts], [(p - mid).dot(up) for p in verts]
        mid = mid + right * (max(us) + min(us)) / 2 + up * (max(vs) + min(vs)) / 2
        span = max(max(us) - min(us), max(vs) - min(vs))
    else:
        span = max(max(us) - min(us), max(vs) - min(vs)) * 1.12
    cam = bpy.data.objects.get("lab camera")
    if cam is None:
        cam = bpy.data.objects.new("lab camera", bpy.data.cameras.new("lab camera"))
        scene.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = span
    cam.location = mid + towards * 10
    cam.rotation_euler = (-towards).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "FLAT" if flat else "STUDIO"
    scene.display.shading.color_type = "VERTEX" if (obj.data.color_attributes and not obj.data.uv_layers) else "TEXTURE"   # a piece painted on its corners has no picture
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = False
    scene.display.shading.show_specular_highlight = False
    scene.display.render_aa = "OFF" if pixels < 200 else "8"
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = pixels
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)
    return scene.render.filepath, span


game_dir = (1, -1, math.sqrt(2) * math.tan(math.radians(30)))
a, e = math.radians(az), math.radians(el)
picture_dir = (math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))

# the source picture, cropped to the thing and squared, as the flat renders are
src = read(picture_path)
white = src[:, :, :3].min(-1) > 0.93
corner = np.median(np.stack([src[0, 0, :3], src[0, -1, :3], src[-1, 0, :3], src[-1, -1, :3]]), 0)
if corner.min() <= 0.93:   # a picture on a plain grey or coloured ground (as clean.py reads it)
    white = np.abs(src[:, :, :3] - corner).max(-1) < 0.06
ground = np.zeros_like(white)
ground[0, :], ground[-1, :], ground[:, 0], ground[:, -1] = white[0, :], white[-1, :], white[:, 0], white[:, -1]
for _ in range(4000):
    grown = ground.copy()
    grown[1:, :] |= ground[:-1, :]; grown[:-1, :] |= ground[1:, :]; grown[:, 1:] |= ground[:, :-1]; grown[:, :-1] |= ground[:, 1:]
    grown &= white
    if (grown == ground).all():
        break
    ground = grown
ys, xs = np.nonzero(~ground)
x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
side = max(x1 - x0, y1 - y0)
cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
grid = (np.arange(256) + 0.5) / 256 * side
py, px = np.clip((cy - side / 2 + grid).astype(int), 0, src.shape[0] - 1), np.clip((cx - side / 2 + grid).astype(int), 0, src.shape[1] - 1)
want, want_mask = src[py][:, px, :3], (~ground)[py][:, px]

results, raw_close = {}, None
for n, (label, path) in enumerate(entries):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    tex_bytes = 0
    for image in bpy.data.images:
        if image.size[0] and image.type == "IMAGE":
            tex_bytes += image.size[0] * image.size[1] * 4
    if n > 0:   # a game piece's picture is read without smoothing, as the game reads it
        for mat in bpy.data.materials:
            if mat.use_nodes:
                for node in mat.node_tree.nodes:
                    if node.type == "TEX_IMAGE":
                        node.interpolation = "Closest"
    world = bpy.data.worlds.new("white")
    bpy.context.scene.world = world
    close, _ = shoot(obj, label + "-close", game_dir, 512)
    game_px = max(16, int(round(size_m * 1.12 * 32 * 1.3)))
    game, _ = shoot(obj, label + "-game", game_dir, game_px)
    if os.environ.get("LAB_PLAN_PPM"):   # and at the whole-place view's own size too (pottery/compare.py asks for 8 pixels a metre)
        shoot(obj, label + "-plan", game_dir, max(8, int(round(size_m * 1.12 * float(os.environ["LAB_PLAN_PPM"]) * 1.3))))
    flat, _ = shoot(obj, label + "-flat", picture_dir, 256, flat=True, frame="tight")
    c, g, f = read(close), read(game), read(flat)
    if n == 0:
        raw_close = c
    both = (c[:, :, 3] > 0.9) & (raw_close[:, :, 3] > 0.9)
    from_raw = float(np.sqrt(((lab(c[:, :, :3][both]) - lab(raw_close[:, :, :3][both])) ** 2).sum(-1)).mean())
    shared = (f[:, :, 3] > 0.9) & want_mask
    from_picture = float(np.sqrt(((lab(f[:, :, :3][shared]) - lab(want[shared])) ** 2).sum(-1)).mean()) if shared.any() else None
    # speckle at game size: a pixel unlike at least three of its four neighbours
    gl, ga = lab(g[:, :, :3]), g[:, :, 3] > 0.9
    unlike = np.zeros(ga.shape, int)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        other, other_a = np.roll(gl, (dy, dx), (0, 1)), np.roll(ga, (dy, dx), (0, 1))
        unlike += (np.sqrt(((gl - other) ** 2).sum(-1)) > 12) & other_a
    speckle = float(((unlike >= 3) & ga).sum() / max(ga.sum(), 1))
    # crispness, close up: of the pixels that are on an edge at all, how big the step is
    cl, ca = lab(c[:, :, :3]), c[:, :, 3] > 0.9
    step = np.sqrt(((cl[:, 1:] - cl[:, :-1]) ** 2).sum(-1))[ca[:, 1:] & ca[:, :-1]]
    edges = step[step > 6]
    results[label] = {"from_raw": round(from_raw, 2), "from_picture": round(from_picture, 2) if from_picture is not None else None, "speckle_pct": round(speckle * 100, 2),
                      "edge_step": round(float(np.median(edges)), 1) if len(edges) else 0, "edge_share_pct": round(float(len(edges) / max(len(step), 1) * 100), 2),
                      "picture_mb": round(tex_bytes / 1e6, 3), "outline_shared_with_picture": round(float(shared.sum() / max((f[:, :, 3] > 0.9).sum() + want_mask.sum() - shared.sum(), 1)), 3)}
with open(os.path.join(out, "numbers.json"), "w") as fh:
    json.dump(results, fh, indent=1)
print("LAB " + json.dumps(results))
