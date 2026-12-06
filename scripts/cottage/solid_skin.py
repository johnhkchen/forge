"""A closed skin that works on a leaky raw mesh. Background Blender, numpy only, free.

    blender -b --factory-startup -P scripts/cottage/solid_skin.py -- RAW.glb OUT.glb [--voxels 200] [--close 3] [--smooth 6] [--remesh 1.4]

or, inside Blender (clean.py's skin step uses it this way):

    from solid_skin import solid_skin
    skin, info = solid_skin(raw_object, voxels=200)

Why: clean.py makes its skin with Blender's voxel remesh, which needs to know inside from outside. A TRELLIS piece of
furniture is often a leaky bundle of sheets (the bunk bed, the washstand, the boulder), and then the remesh wraps every
sheet in a paper-thin hollow sleeve, and sheets inside the piece become sleeves of their own floating in it. Pulling
that back onto the raw surface squashes each sleeve flat (tens of thousands of zero-length edges; QuadriFlow refuses it).

How this does it instead, on a grid of cubes (the piece's longest side over --voxels):
  1. every cube the raw surface passes through is marked (points sampled over every triangle, closer than a cube apart)
  2. the marks are thickened by --close cubes, which bridges the gaps between sheets that make the piece leaky (3: at 2
     the bunk bed and the washstand kept small pits where the flood got into a leg)
  3. the outside is flooded in from the edges of the grid; whatever the flood cannot reach is solid. Sheets inside the
     piece and hollows are filled, so nothing floats inside
  4. the solid is thinned back by the same --close cubes (thickening then thinning closes gaps and keeps thin parts)
  5. the solid's outer faces become a mesh, which Blender's voxel remesh (on a mesh that is now truly closed) turns into
     an even skin, smoothed --smooth times to take off the cube steps
  6. it sits about a cube proud of the surface, so each point is snapped onto the raw surface, but never more than 40%
     of the way through the skin there: pulling all the way back is what squashed thin parts flat in the old skin.
     Snapped, it lies 0.005-0.01% of the diagonal from the raw surface (0.3-0.6% before); --no-snap leaves it proud.
Writes OUT.glb (the skin, no material) and OUT.json (what it measured).
"""
import json
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def grow(grid, times):
    """Every cube next to a marked one (its six faces) marked too, `times` over."""
    g = grid.copy()
    for _ in range(times):
        n = g.copy()
        n[1:] |= g[:-1]; n[:-1] |= g[1:]
        n[:, 1:] |= g[:, :-1]; n[:, :-1] |= g[:, 1:]
        n[:, :, 1:] |= g[:, :, :-1]; n[:, :, :-1] |= g[:, :, 1:]
        g = n
    return g


def tidy(obj, cube):
    """Points almost on top of each other (edges under 1e-4) merged, and faces left with no area dissolved: QuadriFlow
    refuses a mesh with any such edge, and smoothing and snapping leave a few."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=max(2e-4, cube * 0.02))
    bpy.ops.mesh.dissolve_degenerate(threshold=max(2e-4, cube * 0.02))
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")


def sound(check):
    """Whether a skin is one closed thing rather than hollow sleeves: few pieces, few faces lying back to back, few
    near-zero edges. (Sound voxel skins measured 1-3 pieces, 11-26% back to back, 0-22 tiny edges; broken ones 1,225-
    9,268 pieces, 22-39% and 27,000-85,000.)"""
    return check["pieces"] <= 10 and check["squashed_pct"] < 30 and check["edges_under_1e-4"] < 1000


def snap(skin, raw, cube, reach=2.5, share=0.4):
    """Each point of the skin moved onto the raw surface (its nearest point, if within `reach` cubes), but never more
    than `share` of the way through the skin there: the solid sits about a cube proud of the surface, and pulling it
    all the way back is what squashed a thin part's two sides together in the old skin."""
    n = len(skin.data.vertices)
    co = np.empty(n * 3); skin.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    nor = np.empty(n * 3); skin.data.vertices.foreach_get("normal", nor); nor = nor.reshape(-1, 3)
    raw_tree = BVHTree.FromObject(raw, bpy.context.evaluated_depsgraph_get())
    own = BVHTree.FromObject(skin, bpy.context.evaluated_depsgraph_get())
    from mathutils import Vector
    moved = np.zeros(n)
    out = co.copy()
    for i in range(n):
        v, nv = Vector(co[i]), Vector(nor[i])
        hit = raw_tree.find_nearest(v, reach * cube)
        if hit[0] is None:
            continue
        step = hit[0] - v
        d = step.length
        if d < 1e-9:
            continue
        # how thick the skin is here: from this point, straight in, to the skin's other side
        wall = own.ray_cast(v - nv * cube * 1e-3, -nv, 20 * cube)[3]
        limit = share * wall if wall is not None else d
        if d > limit:
            step *= limit / d
        out[i] = co[i] + np.array(step)
        moved[i] = step.length
    skin.data.vertices.foreach_set("co", out.ravel())
    skin.data.update()
    return {"snapped_mean_cubes": round(float(moved.mean() / cube), 3), "snapped_capped_pct": None}


def solid_skin(raw, voxels=200, close=3, smooth=6, remesh=1.4, name="skin", snap_back=True):
    """The solid skin of `raw` (a mesh object, its transforms applied), as a new object in the scene, and what it took."""
    clock = {}
    t0 = time.perf_counter()
    raw.data.calc_loop_triangles()
    co = np.empty(len(raw.data.vertices) * 3, np.float64)
    raw.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    tri = np.empty(len(raw.data.loop_triangles) * 3, np.int64)
    raw.data.loop_triangles.foreach_get("vertices", tri)
    tri = tri.reshape(-1, 3)

    # ---- 1. the cubes the surface passes through ----
    lo, hi = co.min(0), co.max(0)
    cube = float((hi - lo).max()) / voxels
    pad = close + 3
    origin = lo - pad * cube
    shape = tuple(int(x) for x in np.ceil((hi - lo) / cube) + 2 * pad + 1)
    surface = np.zeros(shape, bool)
    a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
    longest = np.maximum.reduce([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)])
    steps = np.clip(np.ceil(longest / (cube * 0.5)).astype(np.int64), 1, 64)   # points closer than half a cube along every edge
    for k in np.unique(steps):   # triangles grouped by how finely they need sampling
        sel = steps == k
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij")
        keep = (i + j) <= k
        u, v = (i[keep] / k).astype(np.float64), (j[keep] / k).astype(np.float64)
        pts = a[sel][:, None, :] + u[None, :, None] * (b[sel] - a[sel])[:, None, :] + v[None, :, None] * (c[sel] - a[sel])[:, None, :]
        idx = np.floor((pts.reshape(-1, 3) - origin) / cube).astype(np.int64)
        surface[idx[:, 0], idx[:, 1], idx[:, 2]] = True
    clock["mark"] = time.perf_counter() - t0

    # ---- 2-4. thicken, flood the outside, thin back ----
    t0 = time.perf_counter()
    wall = grow(surface, close)
    outside = np.zeros(shape, bool)
    outside[0, :, :] = outside[-1, :, :] = outside[:, 0, :] = outside[:, -1, :] = outside[:, :, 0] = outside[:, :, -1] = True
    outside &= ~wall
    open_cells = ~wall
    rounds = 0
    while True:
        before = int(outside.sum())
        for _ in range(8):   # eight steps between checks: counting is the slow part
            n = outside.copy()
            n[1:] |= outside[:-1]; n[:-1] |= outside[1:]
            n[:, 1:] |= outside[:, :-1]; n[:, :-1] |= outside[:, 1:]
            n[:, :, 1:] |= outside[:, :, :-1]; n[:, :, :-1] |= outside[:, :, 1:]
            outside = n & open_cells
        rounds += 8
        if int(outside.sum()) == before:
            break
    solid = ~outside
    solid &= ~grow(~solid, close)   # thinned back by as much as it was thickened
    solid[:pad - 1] = False; solid[-pad + 1:] = False   # (nothing at the very edge of the grid)
    clock["fill"] = time.perf_counter() - t0

    # ---- 5. the solid's outer faces as a mesh, remeshed even and smoothed ----
    t0 = time.perf_counter()
    quads = []   # every outer face of the solid, as four grid corners
    padded = np.pad(solid, 1)
    for axis in range(3):
        e1, e2 = [ax for ax in range(3) if ax != axis]
        for side in (-1, 1):
            nb = np.roll(padded, -side, axis=axis)[1:-1, 1:-1, 1:-1]
            base = np.argwhere(solid & ~nb)
            if not len(base):
                continue
            if side > 0:
                base[:, axis] += 1
            d1, d2 = np.eye(3, dtype=np.int64)[e1], np.eye(3, dtype=np.int64)[e2]
            q = np.stack([base, base + d1, base + d1 + d2, base + d2], 1)
            quads.append(q if side > 0 else q[:, ::-1])
    quads = np.concatenate(quads)
    corners, faces = np.unique(quads.reshape(-1, 3), axis=0, return_inverse=True)
    faces = faces.reshape(-1, 4)
    verts = origin + corners * cube
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.update()
    skin = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(skin)
    bpy.ops.object.select_all(action="DESELECT")
    skin.select_set(True)
    bpy.context.view_layer.objects.active = skin
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    blocks = len(mesh.polygons)
    even = skin.modifiers.new("even", "REMESH")
    even.mode, even.voxel_size = "VOXEL", cube * remesh
    bpy.ops.object.modifier_apply(modifier=even.name)
    if smooth:
        soft = skin.modifiers.new("smooth", "LAPLACIANSMOOTH")
        soft.iterations, soft.lambda_factor, soft.use_volume_preserve = smooth, 0.8, True
        bpy.ops.object.modifier_apply(modifier=soft.name)
    snapped = None
    if snap_back:
        snapped = snap(skin, raw, cube)
        soft = skin.modifiers.new("settle", "LAPLACIANSMOOTH")   # one light pass, so the snapped points sit evenly
        soft.iterations, soft.lambda_factor, soft.use_volume_preserve = 1, 0.5, True
        bpy.ops.object.modifier_apply(modifier=soft.name)
    tidy(skin, cube)
    clock["mesh"] = time.perf_counter() - t0
    info = {"snap": snapped, "voxels": voxels, "close": close, "smooth": smooth, "remesh": remesh, "cube": round(cube, 6), "grid": list(shape), "flood_rounds": rounds,
            "block_faces": blocks, "faces": len(skin.data.polygons), "triangles": sum(len(p.vertices) - 2 for p in skin.data.polygons),
            "seconds": {k: round(v, 2) for k, v in clock.items()}, "_cube": cube, "_diag": float(np.linalg.norm(hi - lo))}
    return skin, info


def measure(skin, raw, cube, diag):
    """Pieces, bad and tiny edges, faces lying back to back, and how far the skin lies from the raw surface."""
    bm = bmesh.new()
    bm.from_mesh(skin.data)
    bm.faces.ensure_lookup_table()
    seen, pieces = set(), 0
    for f in bm.faces:
        if f.index in seen:
            continue
        pieces += 1
        stack = [f]
        while stack:
            g = stack.pop()
            if g.index in seen:
                continue
            seen.add(g.index)
            stack.extend(h for e in g.edges for h in e.link_faces if h.index not in seen)
    tiny = sum(1 for e in bm.edges if e.calc_length() < 1e-4)
    nonmanifold = sum(1 for e in bm.edges if not e.is_manifold)
    tree = BVHTree.FromBMesh(bm)
    rng = np.random.default_rng(1)
    sample = [bm.faces[i] for i in rng.choice(len(bm.faces), min(4000, len(bm.faces)), replace=False)]
    squashed = sum(1 for f in sample if tree.ray_cast(f.calc_center_median() - f.normal * cube * 0.01, -f.normal, cube * 0.35)[0] is not None)
    bm.free()
    raw_tree = BVHTree.FromObject(raw, bpy.context.evaluated_depsgraph_get())
    pts = np.array([v.co[:] for v in skin.data.vertices])
    pick = pts[rng.choice(len(pts), min(20000, len(pts)), replace=False)]
    dist = np.array([raw_tree.find_nearest(p)[3] for p in pick])
    return {"pieces": pieces, "non_manifold_edges": nonmanifold, "edges_under_1e-4": tiny, "squashed_pct": round(100 * squashed / max(1, len(sample)), 1),
            "from_raw_mean_pct": round(100 * float(dist.mean()) / diag, 3), "from_raw_p95_pct": round(100 * float(np.percentile(dist, 95)) / diag, 3)}


if __name__ == "__main__" and "--" in sys.argv:
    args = sys.argv[sys.argv.index("--") + 1:]
    raw_path, out_path = os.path.abspath(args[0]), os.path.abspath(args[1])
    opt = lambda flag, default: type(default)(args[args.index(flag) + 1]) if flag in args else default
    t0 = time.perf_counter()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=raw_path)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in bpy.context.scene.objects:
        o.select_set(o in meshes)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    raw = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for other in [o for o in bpy.context.scene.objects if o is not raw]:
        bpy.data.objects.remove(other, do_unlink=True)
    load = time.perf_counter() - t0
    skin, info = solid_skin(raw, opt("--voxels", 200), opt("--close", 3), opt("--smooth", 6), opt("--remesh", 1.4), snap_back="--no-snap" not in args)
    info["seconds"] = {"import": round(load, 2), **info["seconds"]}
    info.update(measure(skin, raw, info.pop("_cube"), info.pop("_diag")))
    bpy.data.objects.remove(raw, do_unlink=True)
    clay = bpy.data.materials.new("clay")   # plain grey, so a viewer shows its shape (no material reads as glaring white)
    clay.use_nodes = True
    shader = next(nd for nd in clay.node_tree.nodes if nd.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (0.55, 0.52, 0.48, 1)
    shader.inputs["Roughness"].default_value = 0.9
    skin.data.materials.append(clay)
    bpy.ops.export_scene.gltf(filepath=out_path, export_format="GLB", use_selection=False, export_apply=True,
                              export_animations=False, export_cameras=False, export_lights=False)
    with open(os.path.splitext(out_path)[0] + ".json", "w") as f:
        json.dump(info, f, indent=1)
    print("SOLID " + json.dumps(info))
