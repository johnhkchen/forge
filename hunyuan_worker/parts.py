"""Mesh helpers for the Hunyuan3D-Part worker: no GPU and no model in here.

Everything that turns a mesh and a set of per-face labels into the answer the
worker sends back lives here, so it can be tried on a laptop with only numpy,
scipy, trimesh and fast-simplification installed.

Face order is the contract. The worker labels the faces of the mesh exactly
as `load_mesh` reads them (trimesh, force="mesh", process=False), and the
client reads its own copy of the GLB the same way, so face i on one side is
face i on the other.
"""

from __future__ import annotations

import hashlib
import io
import zlib

import numpy as np
import trimesh

UNLABELLED = 0xFFFF  # the uint16 written for a face that belongs to no part

# Twenty colours that stay apart from one another on screen (Tableau 20,
# reordered so neighbouring ids differ strongly). Part i gets PALETTE[i % 20].
PALETTE = np.array(
    [
        [31, 119, 180], [255, 127, 14], [44, 160, 44], [214, 39, 40],
        [148, 103, 189], [140, 86, 75], [227, 119, 194], [188, 189, 34],
        [23, 190, 207], [127, 127, 127], [174, 199, 232], [255, 187, 120],
        [152, 223, 138], [255, 152, 150], [197, 176, 213], [196, 156, 148],
        [247, 182, 210], [219, 219, 141], [158, 218, 229], [199, 199, 199],
    ],
    dtype=np.uint8,
)
GREY = np.array([60, 60, 60], dtype=np.uint8)


def decode_mesh_bytes(data: bytes) -> bytes:
    """GLB bytes, given either plain or zlib-compressed (the client compresses)."""
    if data[:4] == b"glTF":
        return data
    try:
        return zlib.decompress(data)
    except zlib.error as e:
        raise ValueError("mesh is neither a GLB nor a zlib-compressed GLB") from e


def load_mesh(glb: bytes) -> trimesh.Trimesh:
    """The geometry of a GLB as one mesh, faces in file order, vertices merged.

    Node transforms are applied (force="mesh"), so coordinates are the GLB's
    world coordinates, Y up. Merging vertices joins UV seams, which P3-SAM
    needs for face adjacency; it never reorders or drops a face.
    """
    loaded = trimesh.load(io.BytesIO(glb), file_type="glb", force="mesh", process=False)
    mesh = trimesh.Trimesh(
        vertices=np.asarray(loaded.vertices, dtype=np.float64),
        faces=np.asarray(loaded.faces, dtype=np.int64),
        process=False,
    )
    mesh.merge_vertices()
    if len(mesh.faces) == 0:
        raise ValueError("the mesh has no faces")
    return mesh


def geometry_glb(mesh: trimesh.Trimesh) -> bytes:
    """Positions and faces only, as a GLB (what the client uploads)."""
    bare = trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces, process=False)
    return bare.export(file_type="glb")


def decimate(mesh: trimesh.Trimesh, max_faces: int) -> trimesh.Trimesh:
    """Quadric decimation down to about max_faces (fast-simplification)."""
    import fast_simplification

    if len(mesh.faces) <= max_faces:
        return mesh
    reduction = 1.0 - max_faces / len(mesh.faces)
    v, f = fast_simplification.simplify(
        mesh.vertices.astype(np.float32), mesh.faces.astype(np.int32), target_reduction=reduction
    )
    small = trimesh.Trimesh(vertices=v.astype(np.float64), faces=f.astype(np.int64), process=False)
    small.merge_vertices()
    return small


def transfer_labels(src: trimesh.Trimesh, src_labels: np.ndarray, dst: trimesh.Trimesh) -> np.ndarray:
    """Carry per-face labels from a decimated mesh back to the full one.

    Each full-mesh face takes the label of the nearest labelled face centre on
    the decimated mesh. Decimated faces are much larger than full ones, so
    their centres are sparse: we also sample points on them, which keeps a
    thin part's label from being swallowed by a big neighbour's centre.
    """
    from scipy.spatial import cKDTree

    labelled = src_labels >= 0
    if not labelled.any():
        return np.full(len(dst.faces), -1, dtype=np.int64)
    sub = trimesh.Trimesh(src.vertices, src.faces[labelled], process=False)
    sub_labels = src_labels[labelled]
    count = max(4 * len(sub.faces), 200_000)
    points, face_idx = trimesh.sample.sample_surface(sub, count, seed=0)
    points = np.concatenate([points, sub.triangles_center])
    owners = np.concatenate([sub_labels[face_idx], sub_labels])
    _, nearest = cKDTree(points).query(dst.triangles_center, k=1)
    return owners[nearest]


def relabel(face_ids: np.ndarray, mesh: trimesh.Trimesh) -> np.ndarray:
    """Model ids (arbitrary ints, -1/-2 for none) to 0..K-1, largest area first."""
    areas = mesh.area_faces
    ids = [i for i in np.unique(face_ids) if i >= 0]
    ids.sort(key=lambda i: -float(areas[face_ids == i].sum()))
    out = np.full(len(face_ids), UNLABELLED, dtype=np.uint16)
    for new, old in enumerate(ids):
        out[face_ids == old] = new
    return out


def _vec(a) -> list:
    return [round(float(x), 6) for x in a]


def oriented_box(verts: np.ndarray, sample: int = 3000) -> dict:
    """A tight oriented box around verts.

    trimesh's search is slow on a big, noisy part (100 s on one conductor), so
    the axes are found on at most `sample` of the hull's points; the box is
    then sized on every vertex along those axes, so it always encloses them.
    """
    hull = trimesh.convex.convex_hull(verts).vertices
    if len(hull) > sample:
        hull = hull[np.random.default_rng(0).choice(len(hull), sample, replace=False)]
    to_origin, _ = trimesh.bounds.oriented_bounds(hull)
    axes = to_origin[:3, :3]  # rows: the box's axes
    local = verts @ axes.T
    lo, hi = local.min(axis=0), local.max(axis=0)
    return {
        "center": _vec(axes.T @ ((lo + hi) / 2)),
        "extents": _vec(hi - lo),
        "rotation": [_vec(row) for row in axes.T],
    }


def part_records(mesh: trimesh.Trimesh, labels: np.ndarray) -> list[dict]:
    """One record per part: face count, share of area, colour and boxes.

    `aabb` is axis-aligned (min, max, centre, size), the box X-Part takes.
    `obb` is the tightest oriented box trimesh finds: centre, extents (full
    side lengths along its own axes) and a 3x3 rotation whose columns are
    those axes in mesh coordinates.
    """
    areas = mesh.area_faces
    total = float(areas.sum()) or 1.0
    records = []
    for pid in sorted(int(i) for i in np.unique(labels) if i != UNLABELLED):
        mask = labels == pid
        verts = mesh.vertices[np.unique(mesh.faces[mask])]
        lo, hi = verts.min(axis=0), verts.max(axis=0)
        rec = {
            "id": pid,
            "name": f"part_{pid:02d}",
            "faces": int(mask.sum()),
            "area": round(float(areas[mask].sum()) / total, 5),
            "color": [int(c) for c in PALETTE[pid % len(PALETTE)]],
            "aabb": {"min": _vec(lo), "max": _vec(hi), "center": _vec((lo + hi) / 2), "size": _vec(hi - lo)},
        }
        try:
            rec["obb"] = oriented_box(verts)
        except Exception:  # a flat or tiny part can defeat the hull
            rec["obb"] = None
        records.append(rec)
    return records


def _material(color) -> trimesh.visual.material.PBRMaterial:
    rgba = [int(c) for c in color] + [255]
    return trimesh.visual.material.PBRMaterial(
        baseColorFactor=rgba, metallicFactor=0.0, roughnessFactor=0.9, doubleSided=True
    )


def _named_scene(meshes: list[tuple[str, trimesh.Trimesh, np.ndarray]]) -> bytes:
    scene = trimesh.Scene()
    for name, m, color in meshes:
        m.visual = trimesh.visual.TextureVisuals(material=_material(color))
        scene.add_geometry(m, node_name=name, geom_name=name)
    return scene.export(file_type="glb")


def coloured_parts_glb(mesh: trimesh.Trimesh, labels: np.ndarray) -> bytes:
    """The mesh cut along its labels: one named node per part, each a flat colour.

    Node part_NN is part NN; faces with no part go in a dark-grey node
    called `unlabelled`.
    """
    meshes = []
    for pid in sorted(int(i) for i in np.unique(labels)):
        idx = np.nonzero(labels == pid)[0]
        sub = mesh.submesh([idx], append=True, repair=False)
        if pid == UNLABELLED:
            meshes.append(("unlabelled", sub, GREY))
        else:
            meshes.append((f"part_{pid:02d}", sub, PALETTE[pid % len(PALETTE)]))
    return _named_scene(meshes)


def parts_glb(named: list[tuple[str, trimesh.Trimesh, np.ndarray]]) -> bytes:
    """Separate meshes (X-Part's parts) as one GLB with one named node each."""
    return _named_scene(named)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
