"""Measures every reduced mesh of one input against its raw TRELLIS.2 mesh. Runs in Blender (BVHTree, Workbench).

    blender -b --factory-startup -P scripts/simplify_compare/measure.py -- RAW.glb CANDS.json OUT.json

CANDS.json: [{"id": "A/qf-5000", "path": ".../qf-5000.mbin", "shift_from": null | ".../qf-5000.mbin"}, ...]
  .mbin keeps its polygons (QuadriFlow's quads); .glb is imported as Blender's glTF importer gives it.
  shift_from: clean.py moves its result (middle on the origin, standing on the floor). Its reduced mesh before the
  move is (nearly) comparison A's mesh made the same way (same skin, same reducer), so the result is moved back by
  that mesh's box, then a translation-only nearest-point fit takes up what is left (fit_check_pct says how much).

Per candidate (all distances as % of the raw mesh's bounding-box diagonal):
  shape     50k points sampled by area on each surface; distance to the other surface (BVHTree.find_nearest).
            raw->mesh uses only raw points that can be seen from outside (a ray from the point escapes in at
            least one of 26 directions): TRELLIS leaves inner shells and layers that no reducer should be charged
            for. raw_all->mesh (every raw point) is kept too. mesh->raw uses every point of the reduced mesh.
  outline   silhouette IoU against the raw mesh, 10 orthographic views: 8 around at 15 degrees up, straight down,
            and 60 degrees up from behind-left. 320 px, no anti-aliasing.
  topology  after welding by position: triangles, faces, quad share, valence (share of inner vertices with the
            ideal 4 for quad meshes / 6 for triangle meshes, and RMS distance from it), slivers (faces with a
            corner under 10 degrees), degenerate faces, boundary and non-manifold edges, loose parts.
  bytes     .glb: the file. .mbin: the mesh written by Blender's glTF exporter (positions + normals, no UVs) so
            every A result is sized by the same writer.
"""
import json
import math
import os
import sys
import tempfile
import time

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl_common import import_glb_joined, mesh_arrays, object_from_arrays, read_mbin, select_only  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
raw_path, cands_path, out_path = [os.path.abspath(a) for a in args[:3]]
N = 50000
RES = 320
VIEWS = [(az, 15) for az in range(0, 360, 45)] + [(0, 90), (225, 60)]
tmp = tempfile.mkdtemp(prefix="measure-")   # silhouettes and sized GLBs; removed at the end

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def tris_of(obj):
    me = obj.data
    me.calc_loop_triangles()
    lt = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", lt)
    pos = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", pos)
    return pos.reshape(-1, 3).astype(np.float64), lt.reshape(-1, 3)


def sample(pos, tris, n, seed):
    rng = np.random.default_rng(seed)
    a, b, c = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
    cr = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(cr, axis=1)
    pick = rng.choice(len(tris), n, p=area / area.sum())
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)[:, None]
    pts = (1 - s) * a[pick] + s * (1 - r2[:, None]) * b[pick] + s * r2[:, None] * c[pick]
    nrm = cr[pick] / np.maximum(np.linalg.norm(cr[pick], axis=1), 1e-20)[:, None]
    return pts, nrm


def bvh_of(pos, tris):
    return BVHTree.FromPolygons(pos.tolist(), tris.tolist(), all_triangles=True)


def nearest(tree, pts):
    out = np.empty(len(pts))
    loc = np.empty((len(pts), 3))
    for i, p in enumerate(pts):
        hit = tree.find_nearest(Vector(p))
        out[i] = hit[3]
        loc[i] = hit[0]
    return out, loc


# ---------------- the raw mesh: reference samples, visibility, silhouettes ----------------
raw = import_glb_joined(raw_path, "raw")
raw_pos, raw_tris = tris_of(raw)
lo, hi = raw_pos.min(0), raw_pos.max(0)
diag = float(np.linalg.norm(hi - lo))
centre = (lo + hi) / 2
raw_tree = bvh_of(raw_pos, raw_tris)
raw_pts, raw_nrm = sample(raw_pos, raw_tris, N, 1)
dirs = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float)
dirs /= np.linalg.norm(dirs, axis=1)[:, None]
t0 = time.perf_counter()
eps = diag * 2e-4
visible = np.zeros(N, bool)
for i, (p, n) in enumerate(zip(raw_pts, raw_nrm)):
    order = np.argsort(-np.abs(dirs @ n))   # try the directions most along the face first
    for d in np.concatenate([[n, -n], dirs[order]]):
        if raw_tree.ray_cast(Vector(p + d * eps), Vector(d))[0] is None:
            visible[i] = True
            break
vis_seconds = time.perf_counter() - t0
print("RAW visible share %.3f (%.1fs)" % (visible.mean(), vis_seconds))

# Workbench silhouettes
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "FLAT"
scene.display.shading.color_type = "SINGLE"
scene.display.render_aa = "OFF"
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = RES
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
cam.data.type = "ORTHO"
cam.data.ortho_scale = diag * 1.02
cam.data.clip_start, cam.data.clip_end = diag * 0.01, diag * 10
scene.camera = cam


def silhouettes(obj):
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = o is not obj
    masks = []
    for az, el in VIEWS:
        a, e = math.radians(az), math.radians(el)
        towards = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        cam.location = Vector(centre.tolist()) + towards * diag * 3
        up = "Y" if el < 89 else "Y"
        cam.rotation_euler = (-towards).to_track_quat("-Z", up).to_euler()
        if el >= 89:
            cam.rotation_euler = (0, 0, 0)
        path = os.path.join(tmp, "s.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(path)
        px = np.array(im.pixels[:], np.float32).reshape(RES, RES, 4)[:, :, 3] > 0.5
        bpy.data.images.remove(im)
        masks.append(px)
    return np.stack(masks)


raw_sil = silhouettes(raw)


# ---------------- topology ----------------
def topology(pos, sizes, loops, tol):
    key = np.round(pos / tol).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    L = inv[loops.astype(np.int64)]
    P = np.zeros((inv.max() + 1, 3))
    P[inv] = pos
    sizes = sizes.astype(np.int64)
    starts = np.concatenate([[0], np.cumsum(sizes)[:-1]])
    face_of = np.repeat(np.arange(len(sizes)), sizes)
    pos_in = np.arange(len(L)) - starts[face_of]
    nxt = starts[face_of] + (pos_in + 1) % sizes[face_of]
    prv = starts[face_of] + (pos_in - 1) % sizes[face_of]
    a, b = L, L[nxt]
    degenerate_loop = a == b
    deg_face = np.zeros(len(sizes), bool)
    np.logical_or.at(deg_face, face_of, degenerate_loop)
    e = np.sort(np.stack([a, b], 1)[~degenerate_loop], 1)
    ue, cnt = np.unique(e, axis=0, return_counts=True)
    boundary = ue[cnt == 1]
    nonmanifold = int((cnt > 2).sum())
    used = np.unique(L)
    val = np.bincount(ue.reshape(-1), minlength=len(P))
    on_border = np.zeros(len(P), bool)
    on_border[boundary.reshape(-1)] = True
    inner = np.zeros(len(P), bool)
    inner[used] = True
    inner &= ~on_border
    quad_share = float((sizes == 4).mean())
    ideal = 4 if quad_share > 0.5 else 6
    v_in = val[inner]
    # corner angles
    u1 = P[L[prv]] - P[L]
    u2 = P[L[nxt]] - P[L]
    cosang = (u1 * u2).sum(1) / np.maximum(np.linalg.norm(u1, axis=1) * np.linalg.norm(u2, axis=1), 1e-30)
    ang = np.degrees(np.arccos(np.clip(cosang, -1, 1)))
    min_ang = np.minimum.reduceat(ang, starts)
    ok = ~deg_face
    # loose parts: label propagation with pointer jumping over the edges
    lab = np.arange(len(P))
    while True:
        m = np.minimum(lab[ue[:, 0]], lab[ue[:, 1]])
        new = lab.copy()
        np.minimum.at(new, ue[:, 0], m)
        np.minimum.at(new, ue[:, 1], m)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    parts = len(np.unique(lab[used]))
    return {"faces": int(len(sizes)), "triangles": int((sizes - 2).sum()), "vertices": int(len(used)),
            "quad_share": round(quad_share, 4), "ideal_valence": ideal,
            "regular_valence_share": round(float((v_in == ideal).mean()) if len(v_in) else 0.0, 4),
            "valence_rms_dev": round(float(np.sqrt(((v_in - ideal) ** 2).mean())) if len(v_in) else 0.0, 3),
            "sliver_share": round(float((min_ang[ok] < 10).mean()), 4), "mean_min_angle": round(float(min_ang[ok].mean()), 2),
            "degenerate_faces": int(deg_face.sum()), "boundary_edges": int(len(boundary)), "nonmanifold_edges": nonmanifold,
            "loose_parts": int(parts)}


def pct(x):
    return round(float(x) / diag * 100, 4)


# ---------------- each candidate ----------------
cands = json.load(open(cands_path))
results = {"raw": {"path": raw_path, "diag": diag, "triangles": int(len(raw_tris)), "visible_share": round(float(visible.mean()), 4),
                   "topology": topology(*mesh_arrays(raw), diag * 1e-6)}}
raw.hide_render = True
for cand in cands:
    t0 = time.perf_counter()
    path = cand["path"]
    if path.endswith(".mbin"):
        p, s, l = read_mbin(path)
        obj = object_from_arrays("cand", p, s, l)
    else:
        obj = import_glb_joined(path, "cand")
    shift = np.zeros(3)
    icp = None
    if cand.get("shift_from"):
        if cand["shift_from"].endswith(".glb"):
            ref = import_glb_joined(cand["shift_from"], "ref")
            sp = np.array([v.co[:] for v in ref.data.vertices])
            bpy.data.objects.remove(ref, do_unlink=True)
        else:
            sp, _, _ = read_mbin(cand["shift_from"])
        slo, shi = sp.min(0), sp.max(0)
        cp = np.array([v.co[:] for v in obj.data.vertices])
        clo, chi = cp.min(0), cp.max(0)
        shift = np.array([(slo[0] + shi[0]) / 2 - (clo[0] + chi[0]) / 2, (slo[1] + shi[1]) / 2 - (clo[1] + chi[1]) / 2, slo[2] - clo[2]])
        obj.location = Vector(shift.tolist())
        select_only(obj)
        bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    if cand.get("shift_from"):
        # the reference mesh's box puts it within a hair (exactly, when the reducer is deterministic: QuadriFlow);
        # a translation-only nearest-point fit then takes up what is left (Decimate's collapse order differs
        # between a mesh built in place and one rebuilt from a file, so its box differs a little)
        moved = np.zeros(3)
        for _ in range(4):
            cpos, ctris = tris_of(obj)
            pts, _ = sample(cpos, ctris, 6000, 5)
            _, loc = nearest(raw_tree, pts)
            step = np.median(loc - pts, axis=0)
            obj.location = Vector(step.tolist())
            select_only(obj)
            bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
            moved += step
            if np.linalg.norm(step) < diag * 1e-5:
                break
        icp = [round(float(v) / diag * 100, 4) for v in moved]   # what the fit moved it beyond the box, % diag
        shift = shift + moved
    cpos, ctris = tris_of(obj)
    ctree = bvh_of(cpos, ctris)
    cpts, _ = sample(cpos, ctris, N, 2)
    d_cr, loc = nearest(raw_tree, cpts)
    d_rc, _ = nearest(ctree, raw_pts)
    sil = silhouettes(obj)
    inter = (sil & raw_sil).sum((1, 2))
    union = np.maximum((sil | raw_sil).sum((1, 2)), 1)
    iou = inter / union
    rec = {"id": cand["id"], "path": path,
           "raw_to_mesh_mean": pct(d_rc[visible].mean()), "raw_to_mesh_p95": pct(np.percentile(d_rc[visible], 95)),
           "raw_all_to_mesh_mean": pct(d_rc.mean()), "raw_all_to_mesh_p95": pct(np.percentile(d_rc, 95)),
           "mesh_to_raw_mean": pct(d_cr.mean()), "mesh_to_raw_p95": pct(np.percentile(d_cr, 95)),
           "iou_mean": round(float(iou.mean()), 4), "iou_min": round(float(iou.min()), 4),
           "iou_views": [round(float(v), 4) for v in iou],
           "shift_pct": [round(float(v) / diag * 100, 4) for v in shift], "shift_abs": [float(v) for v in shift], "fit_check_pct": icp}
    rec["topology"] = topology(*mesh_arrays(obj), diag * 1e-6)
    if path.endswith(".glb"):
        rec["bytes"] = os.path.getsize(path)
    else:
        select_only(obj)
        bpy.ops.object.shade_smooth()
        gl = os.path.join(tmp, "a.glb")
        bpy.ops.export_scene.gltf(filepath=gl, export_format="GLB", use_selection=True, export_texcoords=False,
                                  export_materials="NONE", export_normals=True, export_animations=False)
        rec["bytes"] = os.path.getsize(gl)
    rec["measure_seconds"] = round(time.perf_counter() - t0, 2)
    results[cand["id"]] = rec
    print("MEASURE " + json.dumps({k: rec[k] for k in ("id", "raw_to_mesh_mean", "raw_to_mesh_p95", "mesh_to_raw_mean", "mesh_to_raw_p95", "iou_mean", "bytes")}
                                  | {"tris": rec["topology"]["triangles"], "fit": icp}))
    me = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(me)
    for m in list(bpy.data.materials) + list(bpy.data.images):
        if m.users == 0:
            (bpy.data.materials if isinstance(m, bpy.types.Material) else bpy.data.images).remove(m)
    with open(out_path, "w") as f:
        json.dump(results, f, indent=1)
import shutil  # noqa: E402
shutil.rmtree(tmp, ignore_errors=True)
print("DONE %s" % out_path)
