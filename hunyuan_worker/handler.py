"""Tencent Hunyuan3D-Part on RunPod Serverless: a mesh in, its parts out.

Two models, both baked into the image (no network volume, no download):
  P3-SAM  native 3D part segmentation of any mesh. Loaded on the GPU at boot.
  X-Part  generates each part whole from the mesh and one box per part.
          Loaded on first use (about 9 GB), then kept on the GPU.

Input (job["input"]):
  task         "segment" | "parts"
  mesh         base64 of a GLB, plain or zlib-compressed. Only its geometry is
               used. Faces are numbered as trimesh reads them (force="mesh",
               process=False); see parts.load_mesh.
  seed         int, default 42
  segment:
    postprocess  bool, default true: P3-SAM merges tiny pieces into neighbours
    max_faces    int, default 0 (off): decimate to this many faces for P3-SAM,
                 then carry the labels back to every face of the mesh you sent
    prompt_bs    int, default 16: P3-SAM point prompts per batch; halves
                 itself on running out of GPU memory
  parts:
    boxes        optional list of {"min": [x,y,z], "max": [x,y,z]} in the
                 mesh's coordinates. Without it, P3-SAM runs first and its
                 part boxes are used (postprocess on).
    steps        int, default 50 (diffusion steps)
    octree_resolution  int, default 512 (marching cubes grid)
    part_faces   int, default 60000: decimate each generated part to about
                 this many faces (0 = keep X-Part's full output)
    max_parts    int, default 50 (X-Part's own limit): the largest boxes win
    cond_chunk   int, default 2: parts conditioned at once (memory)

Output is streamed (poll /stream/{job_id}), as the TRELLIS worker does:
  {"kind": "info", "stage": ..., ...}
  {"kind": "chunk", "file": name, "index": i, "total": n, "data": <base64>}
  {"kind": "file", "file": name, "bytes": N, "sha256": ...}
  {"kind": "done", ...summary...}
Files:
  segment: face_parts.u16 (one little-endian uint16 per face; 65535 = no
           part) and parts.glb (the mesh cut into one named, coloured node
           per part).
  parts:   xpart.glb (one named node per generated part, part_NN for box NN),
           plus face_parts.u16 and parts.glb when P3-SAM ran first.
The summary carries each part's boxes; see parts.part_records.
"""

import base64
import gc
import json
import os
import sys
import tempfile
import time
import traceback

os.environ.setdefault("HF_HUB_OFFLINE", "1")
HY = os.environ.get("HY3DPART_DIR", "/app/hy3dpart")
WEIGHTS = os.environ.get("HY3DPART_WEIGHTS", "/models/Hunyuan3D-Part")
# P3-SAM's demo imports `model` from P3-SAM/; X-Part is the `partgen` package.
sys.path[:0] = [f"{HY}/P3-SAM", f"{HY}/P3-SAM/demo", f"{HY}/XPart"]

import numpy as np  # noqa: E402
import runpod  # noqa: E402
import torch  # noqa: E402
import trimesh  # noqa: E402

import parts as P  # noqa: E402
from auto_mask import AutoMask, set_seed  # noqa: E402

CHUNK_BYTES = 512 * 1024  # base64 grows it to ~700 KB, under /stream's 1 MB per item

started = time.time()
AUTOMASK = AutoMask(f"{WEIGHTS}/p3sam/p3sam.safetensors")
AUTOMASK.model.eval()
GPU = torch.cuda.get_device_name(0)
LOAD_SECONDS = round(time.time() - started, 1)
print(f"[hunyuan] P3-SAM ready in {LOAD_SECONDS}s on {GPU}", flush=True)

XPART = None  # loaded on the first "parts" job
XPART_LOAD_SECONDS = None
XPART_PARTS = ("model", "conditioner", "shapevae")


def load_xpart():
    """X-Part as PartFormerPipeline.from_pretrained builds it, from the baked
    weights, minus its own copy of P3-SAM (we pass boxes in ourselves)."""
    global XPART, XPART_LOAD_SECONDS
    if XPART is not None:
        return XPART
    from easydict import EasyDict
    from safetensors.torch import load_file
    from partgen.partformer_pipeline import PartFormerPipeline
    from partgen.utils.misc import instantiate_from_config

    t0 = time.time()
    missing = [n for n in XPART_PARTS if not os.path.exists(f"{WEIGHTS}/{n}/{n}.safetensors")]
    if missing:
        # An image built with BAKE_XPART=0: fetch onto the container disk once.
        import huggingface_hub
        from huggingface_hub import hf_hub_download

        huggingface_hub.constants.HF_HUB_OFFLINE = False
        for n in missing:
            hf_hub_download(
                "tencent/Hunyuan3D-Part", f"{n}/{n}.safetensors",
                revision=os.environ.get("HY3DPART_REVISION", "main"), local_dir=WEIGHTS,
            )
        print(f"[hunyuan] fetched X-Part weights in {time.time() - t0:.0f}s", flush=True)

    def part(name, weights=True):
        with open(f"{WEIGHTS}/{name}/config.json") as f:
            module = instantiate_from_config(EasyDict(json.load(f)))
        if weights:
            module.load_state_dict(load_file(f"{WEIGHTS}/{name}/{name}.safetensors"))
        return module

    pipe = PartFormerPipeline(
        vae=part("shapevae"),
        model=part("model"),
        scheduler=part("scheduler", weights=False),
        conditioner=part("conditioner"),
        bbox_predictor=None,
        verbose=False,
    )
    pipe.to(device="cuda", dtype=torch.float32)
    # The official demo holds everything in float32, but the DiT ships as
    # 3.3B bf16 parameters: 13.3 GB in float32, which with the rest of X-Part
    # leaves a 24 GB card no room to run. Its sampling already runs under bf16
    # autocast, so keeping its weights in bf16 (as shipped) loses nothing and
    # frees 6.6 GB. The VAE and conditioner (which has float32 weights) stay.
    if os.environ.get("XPART_DIT_DTYPE", "bf16") == "bf16":
        pipe.model.to(dtype=torch.bfloat16)
    torch.cuda.empty_cache()
    XPART = pipe
    XPART_LOAD_SECONDS = round(time.time() - t0, 1)
    print(f"[hunyuan] X-Part ready in {XPART_LOAD_SECONDS}s", flush=True)
    return XPART


def stream_file(name: str, data: bytes):
    total = max(1, (len(data) + CHUNK_BYTES - 1) // CHUNK_BYTES)
    for index in range(total):
        chunk = data[index * CHUNK_BYTES : (index + 1) * CHUNK_BYTES]
        yield {"kind": "chunk", "file": name, "index": index, "total": total, "data": base64.b64encode(chunk).decode()}
    yield {"kind": "file", "file": name, "bytes": len(data), "sha256": P.sha256(data)}


def run_p3sam(mesh: trimesh.Trimesh, postprocess: bool, seed: int, prompt_bs: int):
    """P3-SAM's automatic segmentation on `mesh`, with face order kept.

    We pass clean_mesh_flag=False: its cleaning (trimesh process) can drop and
    reorder faces, and we have already merged the vertices it would merge.
    """
    bs = prompt_bs
    while True:
        try:
            set_seed(seed)
            with torch.no_grad():
                _, face_ids, _ = AUTOMASK.predict_aabb(
                    mesh,
                    post_process=postprocess,
                    seed=seed,
                    is_parallel=False,
                    clean_mesh_flag=False,
                    show_info=False,
                    prompt_bs=bs,
                )
            return np.asarray(face_ids), bs
        except torch.OutOfMemoryError:
            torch.cuda.empty_cache()
            if bs <= 1:
                raise
            bs = max(1, bs // 2)
            print(f"[hunyuan] P3-SAM out of memory; prompt_bs -> {bs}", flush=True)


def segment(mesh: trimesh.Trimesh, params: dict, seconds: dict):
    postprocess = bool(params.get("postprocess", True))
    seed = int(params.get("seed", 42))
    max_faces = int(params.get("max_faces", 0) or 0)
    work = mesh
    t0 = time.time()
    if max_faces and len(mesh.faces) > max_faces:
        work = P.decimate(mesh, max_faces)
    seconds["decimate"] = round(time.time() - t0, 1)

    t0 = time.time()
    face_ids, bs = run_p3sam(work, postprocess, seed, int(params.get("prompt_bs", 16)))
    torch.cuda.empty_cache()
    seconds["p3sam"] = round(time.time() - t0, 1)

    t0 = time.time()
    if work is not mesh:
        face_ids = P.transfer_labels(work, face_ids, mesh)
    labels = P.relabel(face_ids, mesh)
    records = P.part_records(mesh, labels)
    seconds["labels_and_boxes"] = round(time.time() - t0, 1)
    info = {
        "faces": int(len(mesh.faces)),
        "faces_segmented": int(len(work.faces)),
        "parts": records,
        "unlabelled_faces": int((labels == P.UNLABELLED).sum()),
        "settings": {"postprocess": postprocess, "seed": seed, "max_faces": max_faces, "prompt_bs": bs},
    }
    return labels, info


def segment_files(mesh, labels):
    t0 = time.time()
    glb = P.coloured_parts_glb(mesh, labels)
    return {"face_parts.u16": labels.astype("<u2").tobytes(), "parts.glb": glb}, round(time.time() - t0, 1)


def _join(outs):
    """Batches of conditioner output (tensors, or dicts/tuples of them) joined on dim 0."""
    first = outs[0]
    if isinstance(first, torch.Tensor):
        return torch.cat(outs, dim=0)
    if isinstance(first, dict):
        return {k: _join([o[k] for o in outs]) for k in first}
    if isinstance(first, (list, tuple)):
        return type(first)(_join([o[i] for o in outs]) for i in range(len(first)))
    return first


def generate_parts(mesh: trimesh.Trimesh, boxes: np.ndarray, colors: list, params: dict, seconds: dict):
    """X-Part: one whole part per box. Returns the named meshes and which
    boxes it kept (a box with no surface inside it is dropped by X-Part)."""
    pipe = load_xpart()
    seed = int(params.get("seed", 42))
    steps = int(params.get("steps", 50))
    resolution = int(params.get("octree_resolution", 512))
    part_faces = int(params.get("part_faces", 60000) or 0)

    with tempfile.NamedTemporaryFile(suffix=".glb", delete=False) as f:
        f.write(P.geometry_glb(mesh))
        path = f.name
    t0 = time.time()
    try:
        obj_surface, aabb, part_surface, mesh_n, center, scale = pipe.check_inputs(
            mesh_path=path, aabb=torch.from_numpy(boxes).float(), seed=seed
        )
    finally:
        os.unlink(path)
    # Which boxes survived: the same test, on the same numbers, that X-Part's
    # sampler (sample_bbox_points_from_trimesh) applies.
    norm = (torch.from_numpy(boxes).float() - torch.from_numpy(center).float()) / scale
    pts = torch.from_numpy(mesh_n.vertices[mesh_n.faces.reshape(-1)])
    inside = torch.all((pts[None] >= norm[:, :1]) & (pts[None] <= norm[:, 1:]), dim=-1).any(dim=1)
    kept = [i for i, ok in enumerate(inside.tolist()) if ok]
    if len(kept) != aabb.shape[1]:
        print(f"[hunyuan] kept {len(kept)} boxes but X-Part has {aabb.shape[1]}; numbering in order", flush=True)
        kept = list(range(aabb.shape[1]))
    seconds["xpart_prepare"] = round(time.time() - t0, 1)

    # Keep each part's mesh as it is exported, in box order; a part that
    # fails to export leaves None rather than shifting the others.
    made = []
    original_export = pipe._export

    def export(*args, **kwargs):
        made.append(None)
        result = original_export(*args, **kwargs)
        made[-1] = result[0] if isinstance(result, list) else result
        return result

    # X-Part encodes every part's conditioning in one batch (about 0.3 GB a
    # part at once in its part encoder), which runs a 24 GB card out of
    # memory past a few parts. Each part is encoded on its own (the
    # conditioner never mixes parts), so encode a few at a time and join.
    chunk = max(1, int(params.get("cond_chunk", 2)))
    original_encode = pipe.encode_cond

    def encode_cond(part_surface_inbbox, object_surface, do_classifier_free_guidance):
        if do_classifier_free_guidance:
            return original_encode(part_surface_inbbox, object_surface, do_classifier_free_guidance)
        n = part_surface_inbbox.shape[0]
        outs = [pipe.conditioner(part_surface_inbbox[i : i + chunk], object_surface[i : i + chunk]) for i in range(0, n, chunk)]
        return _join(outs)

    pipe._export = export
    pipe.encode_cond = encode_cond
    seconds["gpu_gb_before_xpart"] = round(torch.cuda.memory_allocated() / 2**30, 2)
    t0 = time.time()
    try:
        torch.manual_seed(seed)
        pipe(
            obj_surface=obj_surface,
            aabb=aabb,
            part_surface_inbbox=part_surface,
            num_inference_steps=steps,
            octree_resolution=resolution,
            seed=seed,
            enable_pbar=False,
            output_type="trimesh",
        )
    finally:
        pipe._export = original_export
        pipe.encode_cond = original_encode
        torch.cuda.empty_cache()
    seconds["xpart"] = round(time.time() - t0, 1)

    t0 = time.time()
    named, records = [], []
    for slot, box_index in enumerate(kept):
        m = made[slot] if slot < len(made) else None
        rec = {"box": int(box_index), "name": f"part_{box_index:02d}"}
        if m is None or len(m.faces) == 0:
            rec["made"] = False
            records.append(rec)
            continue
        m = trimesh.Trimesh(np.asarray(m.vertices) * scale + center, np.asarray(m.faces), process=False)
        rec["faces_generated"] = int(len(m.faces))
        if part_faces and len(m.faces) > part_faces:
            m = P.decimate(m, part_faces)
        rec.update(made=True, faces=int(len(m.faces)), watertight=bool(m.is_watertight))
        lo, hi = m.bounds
        rec["bounds"] = {"min": P._vec(lo), "max": P._vec(hi)}
        named.append((rec["name"], m, colors[box_index]))
        records.append(rec)
    seconds["xpart_export"] = round(time.time() - t0, 1)
    return named, records


def handler(job):
    """Runs the job; on failure, frees the GPU before reporting.

    A raised exception keeps its frames, and with them every tensor they
    held, alive: the next job on this worker would start with the GPU half
    full. So the error is turned into text, the exception dropped, memory
    collected, and only then is a plain error raised.
    """
    error = None
    try:
        yield from run_job(job)
    except Exception as exc:  # noqa: BLE001  reported to RunPod below
        error = f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-6000:]}"
    if error is not None:
        gc.collect()
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        raise RuntimeError(error)


def run_job(job):
    params = job["input"]
    task = params.get("task", "segment")
    if task not in ("segment", "parts"):
        raise ValueError('input.task must be "segment" or "parts"')
    if "mesh" not in params:
        raise ValueError("input.mesh (base64 GLB, plain or zlib-compressed) is required")
    seconds = {"load_at_boot": LOAD_SECONDS}
    t_job = time.time()

    t0 = time.time()
    mesh = P.load_mesh(P.decode_mesh_bytes(base64.b64decode(params["mesh"])))
    seconds["read_mesh"] = round(time.time() - t0, 1)
    yield {"kind": "info", "stage": "loaded", "task": task, "gpu": GPU, "faces": int(len(mesh.faces))}

    summary = {"kind": "done", "task": task, "gpu": GPU}
    files = {}
    if task == "segment" or not params.get("boxes"):
        yield {"kind": "info", "stage": "segmenting"}
        labels, info = segment(mesh, params, seconds)
        files, seconds["write_glb"] = segment_files(mesh, labels)
        summary["segment"] = info
        boxes = np.array([[r["aabb"]["min"], r["aabb"]["max"]] for r in info["parts"]], dtype=np.float64)
        areas = [r["area"] for r in info["parts"]]
        colors = [np.array(r["color"], dtype=np.uint8) for r in info["parts"]]
    else:
        boxes = np.array([[b["min"], b["max"]] for b in params["boxes"]], dtype=np.float64)
        sizes = boxes[:, 1] - boxes[:, 0]
        areas = list(np.prod(np.maximum(sizes, 1e-9), axis=1))
        colors = [P.PALETTE[i % len(P.PALETTE)] for i in range(len(boxes))]

    if task == "parts":
        max_parts = int(params.get("max_parts", 50))
        if len(boxes) == 0:
            raise ValueError("no boxes: P3-SAM found no parts")
        order = sorted(range(len(boxes)), key=lambda i: -areas[i])[:max_parts]
        chosen = sorted(order)
        yield {"kind": "info", "stage": "generating parts", "boxes": len(chosen), "xpart_loaded": XPART is not None}
        named, records = generate_parts(mesh, boxes[chosen], [colors[i] for i in chosen], params, seconds)
        # Name each part after the box it came from in the caller's numbering.
        for rec in records:
            rec["box"] = int(chosen[rec["box"]])
            rec["name"] = f"part_{rec['box']:02d}"
        named = [(f"part_{chosen[int(n.split('_')[1])]:02d}", m, c) for n, m, c in named]
        t0 = time.time()
        files["xpart.glb"] = P.parts_glb(named)
        seconds["write_xpart_glb"] = round(time.time() - t0, 1)
        summary["xpart"] = {
            "parts": records,
            "made": sum(1 for r in records if r.get("made")),
            "settings": {
                "seed": int(params.get("seed", 42)),
                "steps": int(params.get("steps", 50)),
                "octree_resolution": int(params.get("octree_resolution", 512)),
                "part_faces": int(params.get("part_faces", 60000) or 0),
                "max_parts": max_parts,
                "boxes_from": "input" if params.get("boxes") else "p3sam",
            },
        }
        seconds["xpart_load"] = XPART_LOAD_SECONDS

    for name, data in files.items():
        yield from stream_file(name, data)
    seconds["job"] = round(time.time() - t_job, 1)
    summary["seconds"] = seconds
    summary["files"] = {name: {"bytes": len(d), "sha256": P.sha256(d)} for name, d in files.items()}
    summary["peak_gpu_gb"] = round(torch.cuda.max_memory_allocated() / 2**30, 2)
    torch.cuda.reset_peak_memory_stats()
    yield summary


if __name__ == "__main__":
    runpod.serverless.start({"handler": handler})
