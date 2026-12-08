"""The mesh end of the worker, made to fit a 24 GB card.

What went wrong before (ledger/trellis-memory.json in text-to-glb; 8 of 43 jobs, all hollow or open things like
huts): the job ran out of GPU memory after sampling, while turning the latents into a mesh.

  1. Six died in the first hole-fill, at CuMesh's very first allocation. CuMesh takes its memory straight from
     the card, not through PyTorch. The two decoders had just run, and PyTorch was still holding the many
     gigabytes they had used and given back, so the card looked full.
     Fix: hand PyTorch's spare memory back to the card (and park the paint voxels in ordinary memory) before
     every step that CuMesh does. Nothing about the result changes.

  2. One died in the remesh (cumesh.remeshing.remesh_narrow_band_dc) with 21 GB held by PyTorch. That function
     keeps every intermediate table alive to the end, and builds one of 144 bytes a voxel that it uses once (a
     hut has 40 to 90 million voxels in the band: 6 to 12 GB for that table alone).
     Fix: `remesh_narrow_band_dc` below: the same steps and the same arithmetic in the same order, in slices,
     each table dropped when it has been used. A mesh comes out vertex for vertex the same.

  3. One died thinning the mesh to nvdiffrast's 16.7 million triangle limit: CuMesh again, same cause as 1.

`careful()` puts these in place around o_voxel's own to_glb, which is otherwise left to run as it is. If the
remesh still does not fit it is done again on a grid half as fine (for that step only; the paint is still
baked from the full grid), and the job's notes say so.
"""
from __future__ import annotations

import contextlib
import gc

import torch

ROWS = 4_000_000  # how many rows a slice: about 0.5 GB of working memory at the widest step


def free() -> None:
    """Hand what PyTorch holds but is not using back to the card, where CuMesh and nvdiffrast can take it."""
    gc.collect()
    torch.cuda.empty_cache()


def put_away(pipe) -> None:
    """After a step has failed: every model back in ordinary memory and the card cleared. The pipeline keeps its
    models off the card and brings each one on for its own stage; a stage that fails part-way leaves its model
    there, where it would crowd the next try or the next job."""
    if getattr(pipe, "low_vram", False):
        for model in [*pipe.models.values(), getattr(pipe, "image_cond_model", None), getattr(pipe, "rembg_model", None)]:
            try:
                model.cpu()
            except Exception:
                pass
    free()


@torch.no_grad()
def decode_latent(pipe, shape_slat, tex_slat, resolution: int, state) -> list:
    """Trellis2ImageTo3DPipeline.decode_latent with the card cleared before the hole-fill: the same decoders, the
    same hole-fill, the same MeshWithVoxel. The paint voxels (coords, attrs) come back in ordinary memory; the
    bake puts them on the card when it needs them."""
    from trellis2.representations import MeshWithVoxel

    state.stage = "decode"
    meshes, subs = pipe.decode_shape_slat(shape_slat, resolution)
    tex_voxels = pipe.decode_tex_slat(tex_slat, subs)
    del subs
    parked = [(m, v.coords[:, 1:].cpu(), v.feats.cpu(), torch.Size([*v.shape, *v.spatial_shape])) for m, v in zip(meshes, tex_voxels)]
    del meshes, tex_voxels
    state.sizes["decoded_vertices"] = int(parked[0][0].vertices.shape[0])
    state.sizes["decoded_faces"] = int(parked[0][0].faces.shape[0])
    state.sizes["paint_voxels"] = int(parked[0][1].shape[0])
    free()
    state.stage = "fill_holes"   # named after the card is cleared, so the decoders' memory is not counted as the hole-fill's
    out_mesh = []
    for m, coords, attrs, voxel_shape in parked:
        m.fill_holes()
        out_mesh.append(
            MeshWithVoxel(
                m.vertices, m.faces,
                origin=[-0.5, -0.5, -0.5],
                voxel_size=1 / resolution,
                coords=coords,
                attrs=attrs,
                voxel_shape=voxel_shape,
                layout=pipe.pbr_attr_layout,
            )
        )
    return out_mesh


def remesh_narrow_band_dc(vertices, faces, center, scale, resolution, band=1, project_back=0, verbose=False, bvh=None, rows=ROWS, sizes=None):
    """cumesh.remeshing.remesh_narrow_band_dc, step for step and number for number, in slices of `rows` and
    with each table freed once used. See that function for what the steps are; the comments here say only where
    this one differs in how it holds memory."""
    from cumesh import _C
    from cumesh.bvh import cuBVH
    from cumesh.remeshing import _init_hashmap

    assert vertices.ndim == 2 and vertices.shape[1] == 3 and vertices.dtype == torch.float32
    assert faces.ndim == 2 and faces.shape[1] == 3 and faces.dtype == torch.int32
    assert center.ndim == 1 and center.shape[0] == 3
    device = vertices.device

    edge_neighbor_voxel_offset = torch.tensor([
        [[0, 0, 0], [0, 0, 1], [0, 1, 1], [0, 1, 0]],     # x-axis edge neighbors
        [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]],     # y-axis edge neighbors
        [[0, 0, 0], [0, 1, 0], [1, 1, 0], [1, 0, 0]],     # z-axis edge neighbors
    ], dtype=torch.int32, device=device)                  # (3, 4, 3)
    quad_split_1_n = torch.tensor([0, 1, 2, 0, 2, 3], dtype=torch.long, device=device)
    quad_split_1_p = torch.tensor([0, 2, 1, 0, 3, 2], dtype=torch.long, device=device)
    quad_split_2_n = torch.tensor([0, 1, 3, 3, 1, 2], dtype=torch.long, device=device)
    quad_split_2_p = torch.tensor([0, 3, 1, 3, 2, 1], dtype=torch.long, device=device)
    OFFSETS = torch.tensor([
        [0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0],
        [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]
    ], dtype=torch.int32, device=device)

    if bvh is None:
        bvh = cuBVH(vertices, faces)
    eps = band * scale / resolution

    base_resolution = resolution
    while base_resolution > 32:
        assert base_resolution % 2 == 0, "Failed to find a base resolution that is a multiple of 2"
        base_resolution //= 2

    def near_surface(cells, cells_resolution):
        cell_size = scale / cells_resolution
        pts = ((cells.float() + 0.5) / cells_resolution - 0.5) * scale + center
        distances = bvh.unsigned_distance(pts)[0]
        distances -= eps
        distances = torch.abs(distances)
        return cells[distances < 0.87 * cell_size]

    coords = torch.stack(torch.meshgrid(
        torch.arange(base_resolution, device=device),
        torch.arange(base_resolution, device=device),
        torch.arange(base_resolution, device=device),
        indexing='ij'
    ), dim=-1).int().reshape(-1, 3)
    coords = near_surface(coords, base_resolution)
    while base_resolution < resolution:
        # each kept voxel becomes its 8 children, and the children near the surface are kept: a slice of
        # parents at a time, so the eight-fold table never exists whole
        base_resolution *= 2
        kept = []
        for start in range(0, coords.shape[0], rows // 8):
            children = (coords[start:start + rows // 8] * 2).unsqueeze(1) + OFFSETS.unsqueeze(0)
            kept.append(near_surface(children.reshape(-1, 3), base_resolution))
        coords = torch.cat(kept) if kept else coords[:0]
        del kept

    Nvox = coords.shape[0]
    hashmap_vox = _init_hashmap(resolution, 2 * Nvox, device)
    _C.hashmap_insert_3d_idx_as_val_cuda(*hashmap_vox, torch.cat([torch.zeros_like(coords[:, :1]), coords], dim=1), resolution, resolution, resolution)

    coords = coords.contiguous()
    grid_verts = _C.get_sparse_voxel_grid_active_vertices(*hashmap_vox, coords, resolution, resolution, resolution)
    Nvert = grid_verts.shape[0]

    def vertex_distances():
        out = torch.empty((Nvert,), dtype=torch.float32, device=device)
        for start in range(0, Nvert, rows):
            pts_vert = (grid_verts[start:start + rows].float() / resolution - 0.5) * scale + center
            distances = bvh.unsigned_distance(pts_vert)[0]
            distances -= eps
            out[start:start + rows] = distances
        return out

    distances_vert = vertex_distances()

    hashmap_vert = _init_hashmap(resolution + 1, 2 * Nvert, device)
    _C.hashmap_insert_3d_idx_as_val_cuda(*hashmap_vert, torch.cat([torch.zeros_like(grid_verts[:, :1]), grid_verts], dim=1), resolution + 1, resolution + 1, resolution + 1)
    del grid_verts
    dual_verts, intersected = _C.simple_dual_contour(
        *hashmap_vert, coords, distances_vert, resolution + 1, resolution + 1, resolution + 1
    )
    del hashmap_vert, distances_vert

    # The four voxels round each crossed edge. The original adds the offsets to every voxel's three edges
    # (Nvox x 3 x 4 x 3 numbers) and then keeps the crossed ones; this takes the crossed ones first, in the
    # same order (by voxel, then by axis), and adds the offsets to those alone.
    crossed = intersected != 0
    voxel_of, axis_of = crossed.nonzero(as_tuple=True)
    intersected = intersected[crossed]
    del crossed
    M = voxel_of.shape[0]

    def quads_round_crossed_edges():
        quads, dirs = [], []
        for start in range(0, M, rows):
            connected_voxel = coords[voxel_of[start:start + rows]].unsqueeze(1) + edge_neighbor_voxel_offset[axis_of[start:start + rows]]
            m = connected_voxel.shape[0]
            connected_voxel_hash_key = torch.cat([
                torch.zeros((m * 4, 1), dtype=torch.int, device=device),
                connected_voxel.reshape(-1, 3)
            ], dim=1)
            connected_voxel_indices = _C.hashmap_lookup_3d_cuda(*hashmap_vox, connected_voxel_hash_key, resolution, resolution, resolution).reshape(m, 4).int()
            connected_voxel_valid = (connected_voxel_indices != 0xffffffff).all(dim=1)
            quads.append(connected_voxel_indices[connected_voxel_valid].int())
            dirs.append(intersected[start:start + rows][connected_voxel_valid].int())
        if not quads:
            return torch.zeros((0, 4), dtype=torch.int32, device=device), torch.zeros((0,), dtype=torch.int32, device=device)
        return torch.cat(quads), torch.cat(dirs)

    quad_indices, intersected_dir = quads_round_crossed_edges()
    del voxel_of, axis_of, intersected, hashmap_vox, coords
    L = quad_indices.shape[0]

    unique_verts = torch.unique(quad_indices.reshape(-1))
    dual_verts = dual_verts[unique_verts]
    vert_map = torch.zeros((Nvox,), dtype=torch.int32, device=device)
    vert_map[unique_verts] = torch.arange(unique_verts.shape[0], dtype=torch.int32, device=device)
    quad_indices = vert_map[quad_indices]
    del vert_map, unique_verts

    mesh_vertices = (dual_verts / resolution - 0.5) * scale + center
    del dual_verts

    def triangles_of_quads():
        triangles = torch.empty((L, 6), dtype=torch.int32, device=device)
        for start in range(0, L, rows):
            quad = quad_indices[start:start + rows]
            positive = (intersected_dir[start:start + rows] == 1).unsqueeze(1)
            # if split 1
            atempt_triangles_0 = torch.where(positive, quad[:, quad_split_1_p], quad[:, quad_split_1_n])
            normals0 = torch.cross(mesh_vertices[atempt_triangles_0[:, 1]] - mesh_vertices[atempt_triangles_0[:, 0]], mesh_vertices[atempt_triangles_0[:, 2]] - mesh_vertices[atempt_triangles_0[:, 0]], dim=1)
            normals1 = torch.cross(mesh_vertices[atempt_triangles_0[:, 2]] - mesh_vertices[atempt_triangles_0[:, 1]], mesh_vertices[atempt_triangles_0[:, 3]] - mesh_vertices[atempt_triangles_0[:, 1]], dim=1)
            align0 = (normals0 * normals1).sum(dim=1).abs()
            # if split 2
            atempt_triangles_1 = torch.where(positive, quad[:, quad_split_2_p], quad[:, quad_split_2_n])
            normals0 = torch.cross(mesh_vertices[atempt_triangles_1[:, 1]] - mesh_vertices[atempt_triangles_1[:, 0]], mesh_vertices[atempt_triangles_1[:, 2]] - mesh_vertices[atempt_triangles_1[:, 0]], dim=1)
            normals1 = torch.cross(mesh_vertices[atempt_triangles_1[:, 2]] - mesh_vertices[atempt_triangles_1[:, 1]], mesh_vertices[atempt_triangles_1[:, 3]] - mesh_vertices[atempt_triangles_1[:, 1]], dim=1)
            align1 = (normals0 * normals1).sum(dim=1).abs()
            # select split
            triangles[start:start + rows] = torch.where((align0 > align1).unsqueeze(1), atempt_triangles_0, atempt_triangles_1)
        return triangles.reshape(-1, 3)

    mesh_triangles = triangles_of_quads()
    del quad_indices, intersected_dir

    if project_back > 0:
        _, face_id, uvw = bvh.unsigned_distance(mesh_vertices, return_uvw=True)
        orig_tri_verts = vertices[faces[face_id.long()]]  # (N_new, 3, 3)
        projected_verts = (orig_tri_verts * uvw.unsqueeze(-1)).sum(dim=1)
        mesh_vertices -= project_back * (mesh_vertices - projected_verts)

    if sizes is not None:
        sizes.update(remesh_grid=int(resolution), remesh_voxels=int(Nvox), remesh_crossed_edges=int(M),
                     remesh_vertices=int(mesh_vertices.shape[0]), remesh_faces=int(mesh_triangles.shape[0]))
    return mesh_vertices, mesh_triangles.int()


@contextlib.contextmanager
def careful(state, coarser: int = 1, lean_remesh: bool = True):
    """Around o_voxel.postprocess.to_glb (and TRELLIS.2's Mesh.simplify): CuMesh's steps each start with the
    card cleared and say which step they are, and the remesh is the sliced one above. `coarser=2` does the
    remesh on a grid half as fine from the start. Everything is put back on the way out."""
    import cumesh
    from cumesh.bvh import cuBVH

    from job import out_of_memory

    original_remesh = cumesh.remeshing.remesh_narrow_band_dc
    original = {name: getattr(cumesh.CuMesh, name) for name in ("fill_holes", "simplify", "uv_unwrap")}
    original_bvh = cuBVH.__init__

    def remesh(vertices, faces, center, scale, resolution, band=1, project_back=0, verbose=False, bvh=None):
        free()
        state.stage = "remesh"
        make = remesh_narrow_band_dc if lean_remesh else original_remesh
        plain_scale = scale * resolution / (resolution + 3 * band)   # to_glb passes (resolution + 3 band) / resolution * scale
        grids = [resolution // coarser] if coarser > 1 else [resolution, resolution // 2]
        for grid in grids:
            extra = {"sizes": state.sizes} if lean_remesh else {}
            grid_scale = scale if grid == resolution else (grid + 3 * band) / grid * plain_scale
            try:
                out = make(vertices, faces, center=center, scale=grid_scale, resolution=grid,
                           band=band, project_back=project_back, verbose=verbose, bvh=bvh, **extra)
            except Exception as error:
                if not out_of_memory(error) or grid == grids[-1]:
                    raise
                out = None
            if out is not None:
                if grid != resolution:
                    state.notes.append(f"The remesh did not fit in the card's memory on the full grid ({resolution}), so it was done on a grid half as fine ({grid}). The surface is a little less sharp; the paint is still baked from the full grid.")
                free()
                return out
            free()

    def fill_holes(self, *args, **kwargs):
        free()
        state.stage = "fill_holes"
        out = original["fill_holes"](self, *args, **kwargs)
        self.clear_cache()   # its edge and boundary tables: nothing after reads them, and the remesh wants the room
        return out

    def simplify(self, *args, **kwargs):
        free()
        state.stage = "simplify"
        return original["simplify"](self, *args, **kwargs)

    def uv_unwrap(self, *args, **kwargs):
        state.sizes["faces"], state.sizes["vertices"] = int(self.num_faces), int(self.num_vertices)
        free()
        state.stage = "unwrap"
        out = original["uv_unwrap"](self, *args, **kwargs)
        state.stage = "bake"
        return out

    def bvh_init(self, *args, **kwargs):
        free()
        state.stage = "remesh"   # the remesh's first need: a tree over the mesh to measure distances to
        return original_bvh(self, *args, **kwargs)

    cumesh.remeshing.remesh_narrow_band_dc = remesh
    cumesh.CuMesh.fill_holes = fill_holes
    cumesh.CuMesh.simplify = simplify
    cumesh.CuMesh.uv_unwrap = uv_unwrap
    cuBVH.__init__ = bvh_init
    try:
        yield
    finally:
        cumesh.remeshing.remesh_narrow_band_dc = original_remesh
        for name, function in original.items():
            setattr(cumesh.CuMesh, name, function)
        cuBVH.__init__ = original_bvh


def to_glb(mesh, decimation_target: int, texture_size: int, state, coarser: int = 1, lean_remesh: bool = True):
    """The handler's export, as it has always called it, inside careful(). The paint voxels go onto the card
    here (to_glb reads their device for everything else it makes)."""
    import o_voxel

    with careful(state, coarser, lean_remesh):
        return o_voxel.postprocess.to_glb(
            vertices=mesh.vertices,
            faces=mesh.faces,
            attr_volume=mesh.attrs.cuda(),
            coords=mesh.coords.cuda(),
            attr_layout=mesh.layout,
            voxel_size=mesh.voxel_size,
            aabb=[[-0.5, -0.5, -0.5], [0.5, 0.5, 0.5]],
            decimation_target=decimation_target,
            texture_size=texture_size,
            remesh=True,
            remesh_band=1,
            remesh_project=0,
        )
