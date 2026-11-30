"""A TRELLIS mesh of a golf hole, measured and pictured in a background Blender.

    Blender -b --factory-startup -P scripts/course/scan.py -- <folder> scan
    Blender -b --factory-startup -P scripts/course/scan.py -- <folder> golf

<folder> holds mesh.glb. `scan` writes:
    scan.json   triangles, bytes, loose pieces, open edges, how far it leaned
    field.npz   a heightfield ray-cast straight down (height, colour, hit) on a square grid
    top.png     straight down, flat colour
`golf` needs play.json (playmap.py: where the tee and the cup are) and writes:
    golf.png    from behind the ball, looking down the hole

Never talks to a live Blender; it is its own process.
"""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

GRID = 640
PX = 1100


def load(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(folder, "mesh.glb"), merge_vertices=True)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def arrays(obj):
    me = obj.data
    me.calc_loop_triangles()
    nv, nt = len(me.vertices), len(me.loop_triangles)
    co = np.empty(nv * 3, np.float64)
    me.vertices.foreach_get("co", co)
    tri = np.empty(nt * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", tri)
    loops = np.empty(nt * 3, np.int32)
    me.loop_triangles.foreach_get("loops", loops)
    uv = np.empty(len(me.loops) * 2, np.float64)
    me.uv_layers.active.data.foreach_get("uv", uv)
    return co.reshape(-1, 3), tri.reshape(-1, 3), loops.reshape(-1, 3), uv.reshape(-1, 2)


def level(obj):
    """Turn the mesh so its biggest flat direction is straight up. Returns how many degrees it leaned."""
    co, tri, _, _ = arrays(obj)
    a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1) / 2
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    near_up = n[:, 2] > 0.94
    up = (n[near_up] * area[near_up, None]).sum(axis=0)
    up = Vector(up / np.linalg.norm(up))
    lean = math.degrees(up.angle(Vector((0, 0, 1))))
    if 0.2 < lean < 25:
        obj.matrix_world = up.rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4() @ obj.matrix_world
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return lean, float(area[near_up].sum() / area.sum())


def topology(tri, nv):
    """Loose pieces (union-find over triangles' corners) and edges with one face or more than two."""
    parent = np.arange(nv)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for _ in range(40):  # pointer-jumping passes; enough for a mesh this size
        lo = np.minimum.reduce([parent[tri[:, 0]], parent[tri[:, 1]], parent[tri[:, 2]]])
        before = parent.copy()
        for k in range(3):
            np.minimum.at(parent, parent[tri[:, k]], lo)
            np.minimum.at(parent, tri[:, k], lo)
        parent = parent[parent]
        if np.array_equal(before, parent):
            break
    roots = parent[tri[:, 0]]
    pieces, counts = np.unique(roots, return_counts=True)
    edges = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    _, uses = np.unique(edges, axis=0, return_counts=True)
    counts = np.sort(counts)[::-1]
    return {
        "pieces": int(len(pieces)),
        "triangles_outside_biggest_piece": int(counts[1:].sum()),
        "biggest_loose_pieces": [int(c) for c in counts[1:6]],
        "open_edges": int((uses == 1).sum()),
        "edges_with_three_faces_or_more": int((uses > 2).sum()),
    }


def texture(obj):
    for mat in obj.data.materials:
        if not mat or not mat.node_tree:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED" and node.inputs["Base Color"].links:
                src = node.inputs["Base Color"].links[0].from_node
                while src.type != "TEX_IMAGE" and src.inputs and src.inputs[0].links:
                    src = src.inputs[0].links[0].from_node
                if src.type == "TEX_IMAGE" and src.image:
                    img = src.image
                    px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
                    img.pixels.foreach_get(px)
                    return px.reshape(img.size[1], img.size[0], 4), list(img.size)
    return None, None


def heightfield(obj, folder):
    co, tri, loops, uv = arrays(obj)
    tex, tex_size = texture(obj)
    lo, hi = co.min(axis=0), co.max(axis=0)
    centre = (lo + hi) / 2
    span = float(max(hi[0] - lo[0], hi[1] - lo[1])) * 1.04
    tree = BVHTree.FromPolygons([tuple(v) for v in co], [tuple(int(i) for i in t) for t in tri])
    xs = centre[0] - span / 2 + (np.arange(GRID) + 0.5) * span / GRID
    ys = centre[1] + span / 2 - (np.arange(GRID) + 0.5) * span / GRID  # row 0 is the far (+y) edge
    height = np.full((GRID, GRID), np.nan, np.float32)
    face = np.full((GRID, GRID), -1, np.int32)
    down = Vector((0, 0, -1))
    top = float(hi[2]) + 1
    for r in range(GRID):
        y = float(ys[r])
        for c in range(GRID):
            hit = tree.ray_cast(Vector((float(xs[c]), y, top)), down)
            if hit[0] is not None:
                height[r, c] = hit[0].z
                face[r, c] = hit[2]
    hitmask = face >= 0
    rgb = np.zeros((GRID, GRID, 3), np.float32)
    if tex is not None:
        f = face[hitmask]
        gx, gy = np.meshgrid(xs, ys)
        p = np.stack([gx[hitmask], gy[hitmask]], axis=1)
        a, b, c = co[tri[f, 0]][:, :2], co[tri[f, 1]][:, :2], co[tri[f, 2]][:, :2]
        v0, v1, v2 = b - a, c - a, p - a
        den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
        den = np.where(np.abs(den) < 1e-14, 1e-14, den)
        w1 = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den
        w2 = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
        w0 = 1 - w1 - w2
        t = uv[loops[f, 0]] * w0[:, None] + uv[loops[f, 1]] * w1[:, None] + uv[loops[f, 2]] * w2[:, None]
        h, w = tex.shape[:2]
        px = np.clip((t[:, 0] % 1.0) * w, 0, w - 1).astype(int)
        py = np.clip((t[:, 1] % 1.0) * h, 0, h - 1).astype(int)
        rgb[hitmask] = tex[py, px, :3]
    np.savez_compressed(
        os.path.join(folder, "field.npz"),
        height=height, rgb=rgb, hit=hitmask, span=span, centre=centre, low=lo, high=hi,
    )
    return span, centre, lo, hi, tex_size


def workbench(path, px=PX, flat=False):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "FLAT" if flat else "STUDIO"  # flat: the texture's own colours, for the view from above
    shading.color_type = "TEXTURE"
    shading.show_shadows = False
    shading.show_cavity = True
    shading.cavity_type = "WORLD"
    shading.show_specular_highlight = False
    scene.display.render_aa = "8"
    scene.render.resolution_x = scene.render.resolution_y = px
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new("w") if not scene.world else scene.world
    scene.view_settings.view_transform = "Standard"
    scene.render.filepath = path
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def camera(loc, look, ortho=None, lens=24):
    cam = bpy.data.cameras.new("cam")
    ob = bpy.data.objects.new("cam", cam)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    direction = Vector(look) - Vector(loc)
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.type = "ORTHO"
        cam.ortho_scale = ortho
    else:
        cam.lens = lens
    cam.clip_start, cam.clip_end = 0.001, 100
    bpy.context.scene.camera = ob
    return ob


def main():
    folder, what = sys.argv[sys.argv.index("--") + 1:][:2]
    obj = load(folder)
    lean, flat_share = level(obj)
    if what == "scan":
        co, tri, _, _ = arrays(obj)
        span, centre, lo, hi, tex_size = heightfield(obj, folder)
        report = {
            "triangles": int(len(tri)),
            "vertices": int(len(co)),
            "bytes": os.path.getsize(os.path.join(folder, "mesh.glb")),
            "texture": tex_size,
            "size": [float(v) for v in (hi - lo)],
            "leaned_degrees": round(lean, 2),
            "share_of_area_facing_up": round(flat_share, 3),
            **topology(tri, len(co)),
        }
        with open(os.path.join(folder, "scan.json"), "w") as f:
            json.dump(report, f, indent=2)
        cam = camera((centre[0], centre[1], hi[2] + 2), (centre[0], centre[1], 0), ortho=span)
        cam.rotation_euler = (0, 0, 0)
        workbench(os.path.join(folder, "top.png"), flat=True)
        print("SCAN", json.dumps(report))
    else:
        with open(os.path.join(folder, "play.json")) as f:
            play = json.load(f)
        tee, cup = Vector(play["tee_world"]), Vector(play["cup_world"])
        along = (cup - tee)
        along.z = 0
        length = along.length
        along.normalize()
        eye = tee - along * (0.32 * length) + Vector((0, 0, 0.34 * length))
        camera(eye, tee.lerp(cup, 0.5), lens=24)
        workbench(os.path.join(folder, "golf.png"))
        print("GOLF", os.path.join(folder, "golf.png"))


main()
