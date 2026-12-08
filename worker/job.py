"""One job, start to finish: pictures in, a GLB out, and plain words when it cannot be done.

handler.py loads the pipeline once and hands every job to run() here. What a job may ask for, what comes back on
the stream and what a failure says are written at the top of handler.py.

When a step runs out of GPU memory the job does not just die. In order:
  - every step that takes memory straight from the card starts with PyTorch's spare memory handed back (lean.py);
  - the first thinning (to 16.7 million triangles) is skipped if it does not fit: the remesh does not need it;
  - the remesh is done again on a grid half as fine if the full grid does not fit, for that step alone;
  - if the job asked for on_out_of_memory "smaller", the whole piece is made again at the 512 setting;
  - otherwise the job fails with a line that says which step ran out and what to ask for instead.
Whatever was done differently is said in the done item's `notes`, in plain sentences. Nothing is downgraded
quietly.
"""
from __future__ import annotations

import base64
import hashlib
import io
import os
import threading
import time

VERSION = os.environ.get("WORKER_VERSION", "dev")
DEV = os.environ.get("TRELLIS_DEV") == "1"
PIPELINE_TYPES = ("512", "1024", "1024_cascade", "1536_cascade")
VIEWS = ("front", "back", "left", "right")
MODES = ("multidiffusion", "stochastic", "sided")
CHUNK_BYTES = 512 * 1024  # base64 grows it to ~700 KB, under /stream's 1 MB per item
MOST_PICTURES = 4
FRONT_FIRST_STEPS = 0     # how many opening steps look at the front picture alone, when the job does not say
NVDIFFRAST_MOST_FACES = 16777216

DOING = {
    "read_pictures": "reading the pictures",
    "remove_background": "removing a picture's background",
    "sample_structure": "working out the rough shape",
    "sample_shape": "working out the fine shape",
    "sample_texture": "working out the colours",
    "decode": "turning the result into a mesh",
    "fill_holes": "filling the mesh's small holes",
    "simplify": "thinning the mesh",
    "remesh": "rebuilding the mesh's surface",
    "unwrap": "unwrapping the mesh for its paint",
    "bake": "baking the paint",
    "write": "writing the file",
}


def made_by() -> str:
    """Which worker made a mesh: the image's commit, and the names of any modules a test job replaced."""
    import sys

    replaced = [name for name in ("job", "lean", "multiview") if "trellis-dev" in (getattr(sys.modules.get(name), "__file__", None) or "")]
    return VERSION + (f" + test source for {', '.join(replaced)}" if replaced else "")


class Failure(Exception):
    """A job that cannot be done, in plain words. Its text is the line a client looks for in the job's error:

        TRELLIS worker: <what went wrong> [stage=<stage> kind=<kind>]

    kind: out_of_memory, bad_input, no_object (the background remover found nothing), internal."""

    def __init__(self, what: str, stage: str, kind: str, advice: str = ""):
        self.what, self.advice, self.stage, self.kind = what, advice, stage, kind
        self.words = f"{what} {advice}".strip()
        super().__init__(f"TRELLIS worker: {self.words} [stage={stage} kind={kind}]")


class State:
    """What a job knows about itself as it goes: the step it is on, what it had to do differently, how big the
    mesh was at each step, and the most memory in use on the card during each step."""

    def __init__(self):
        self.stage = "read_pictures"
        self.notes: list[str] = []
        self.sizes: dict = {}
        self.peaks: dict = {}
        self.multi: dict = {}
        self.seconds: dict = {}


class Watch(threading.Thread):
    """Looks at the card five times a second and keeps the most memory seen in use during each step. This counts
    everything on the card, PyTorch's and CuMesh's alike, which PyTorch's own counters do not."""

    def __init__(self, state: State):
        super().__init__(daemon=True)
        self.state, self.halt, self.card_gb = state, threading.Event(), 0.0

    def run(self):
        import torch

        while not self.halt.is_set():
            try:
                free_bytes, total_bytes = torch.cuda.mem_get_info()
            except Exception:
                return
            self.card_gb = total_bytes / 2**30
            used = (total_bytes - free_bytes) / 2**30
            stage = self.state.stage
            if used > self.state.peaks.get(stage, 0.0):
                self.state.peaks[stage] = used
            self.halt.wait(0.2)

    def report(self) -> dict:
        peaks = self.state.peaks
        worst = max(peaks, key=peaks.get) if peaks else None
        return {
            "card_gb": round(self.card_gb, 1),
            "peak_gb": round(peaks[worst], 1) if worst else 0.0,
            "peak_stage": worst,
            "by_stage_gb": {stage: round(gb, 1) for stage, gb in peaks.items()},
        }


def settings(params: dict) -> dict:
    """What the job asks for, checked, with a plain reason when it asks for something that cannot be."""
    def bad(words: str) -> Failure:
        return Failure(words, "read_pictures", "bad_input")

    pictures = params.get("images")
    if isinstance(pictures, str):
        pictures = [pictures]
    if not pictures:
        if not params.get("image"):
            raise bad("the job has no picture: input.image (a base64 PNG or JPEG) is required")
        pictures = [params["image"]]
    if not isinstance(pictures, list) or not all(isinstance(p, str) and p for p in pictures):
        raise bad("input.images must be a list of base64 pictures")
    if len(pictures) > MOST_PICTURES:
        raise bad(f"the job has {len(pictures)} pictures; the most is {MOST_PICTURES} (front, back, left, right)")

    views = params.get("view_names") or list(VIEWS[:len(pictures)])
    if not isinstance(views, list) or len(views) != len(pictures):
        raise bad(f"input.view_names must name each picture's side, in order: {len(pictures)} pictures, {len(views) if isinstance(views, list) else 0} names")
    if any(v not in VIEWS for v in views) or len(set(views)) != len(views):
        raise bad(f"input.view_names must be different sides out of {list(VIEWS)}; got {views}")
    if views[0] != "front":
        raise bad(f"the first picture must be the front; input.view_names starts with {views[0]!r}")

    mode = params.get("multi_mode") or "multidiffusion"
    if mode not in MODES:
        raise bad(f"input.multi_mode must be one of {list(MODES)}; got {mode!r}")
    if mode == "sided" and len(pictures) > 1 and views != ["front", "back"]:
        raise bad(f"multi_mode \"sided\" needs exactly a front and a back picture; got {views}")

    pipeline_type = str(params.get("pipeline_type") or "1024_cascade")
    if pipeline_type not in PIPELINE_TYPES:
        raise bad(f"input.pipeline_type must be one of {list(PIPELINE_TYPES)}; got {pipeline_type!r}")
    on_out_of_memory = params.get("on_out_of_memory") or "fail"
    if on_out_of_memory not in ("fail", "smaller"):
        raise bad(f"input.on_out_of_memory must be \"fail\" or \"smaller\"; got {on_out_of_memory!r}")

    def whole(name: str, default: int, least: int) -> int:
        try:
            value = int(params.get(name, default))
        except (TypeError, ValueError):
            raise bad(f"input.{name} must be a whole number; got {params.get(name)!r}") from None
        if value < least:
            raise bad(f"input.{name} must be at least {least}; got {value}")
        return value

    front_weight = params.get("front_weight")
    if front_weight is not None:
        try:
            front_weight = float(front_weight)
        except (TypeError, ValueError):
            raise bad(f"input.front_weight must be a number between 0 and 1; got {params.get('front_weight')!r}") from None
        if not 0.0 < front_weight < 1.0:
            raise bad(f"input.front_weight must be between 0 and 1; got {front_weight}")
    return {
        "pictures": pictures,
        "views": views,
        "multi_mode": mode,
        "front_first_steps": whole("front_first_steps", FRONT_FIRST_STEPS, 0),
        "front_weight": front_weight,
        "pipeline_type": pipeline_type,
        "on_out_of_memory": on_out_of_memory,
        "seed": whole("seed", 42, -2**63),
        "decimation_target": whole("decimation_target", 300000, 1000),
        "texture_size": whole("texture_size", 2048, 64),
        "front_differs": bool(params.get("image")) and params["image"] != pictures[0],
    }


def out_of_memory(error: BaseException) -> bool:
    """PyTorch says OutOfMemoryError; CuMesh says "[CuMesh] CUDA error ... out of memory"; nvdiffrast says
    cudaMalloc; ordinary memory says bad_alloc or MemoryError."""
    text = f"{type(error).__name__}: {error}".lower()
    return isinstance(error, MemoryError) or any(sign in text for sign in ("outofmemory", "out of memory", "bad_alloc", "cudamalloc"))


def failure(error: BaseException, state: State, card_gb: float = 0.0) -> Failure:
    """Any error as a Failure: which step, what kind, in words a person can act on."""
    if isinstance(error, Failure):
        return error
    stage = state.stage
    doing = DOING.get(stage, stage)
    if out_of_memory(error):
        card = f"{card_gb:.0f} GB" if card_gb else "its"
        used = state.peaks.get(stage)
        most = f"; the most in use during that step was {used:.1f} GB" if used else ""
        return Failure(
            f"ran out of GPU memory while {doing} (the card has {card}{most}).", stage, "out_of_memory",
            advice="This piece is too big for the card at this setting: send it with on_out_of_memory \"smaller\", or ask for pipeline_type \"512\".",
        )
    text = str(error).strip()
    first = text.splitlines()[0][:300] if text else "no message"
    return Failure(f"failed while {doing}: {type(error).__name__}: {first}", stage, "internal")


def read_pictures(encoded: list[str], state: State) -> list:
    from PIL import Image

    state.stage = "read_pictures"
    pictures = []
    for number, text in enumerate(encoded, 1):
        try:
            picture = Image.open(io.BytesIO(base64.b64decode(text)))
            picture.load()
        except Exception as error:
            raise Failure(f"picture {number} of {len(encoded)} could not be read as an image (it must be a base64 PNG or JPEG): {type(error).__name__}", "read_pictures", "bad_input") from error
        pictures.append(picture)
    return pictures


def prepare(pipe, pictures: list, state: State) -> list:
    """Each picture with its background gone and cropped to the object, as the pipeline does for one picture."""
    state.stage = "remove_background"
    prepared = []
    for number, picture in enumerate(pictures, 1):
        try:
            prepared.append(pipe.preprocess_image(picture))
        except ValueError as error:
            if "zero-size" not in str(error):
                raise
            raise Failure(
                f"the background remover found no object in picture {number} of {len(pictures)}: nothing in it stands out from its background.",
                "remove_background", "no_object", advice="Draw it again on a plain ground that contrasts with the object.",
            ) from error
    return prepared


def watch_stages(pipe, state: State) -> None:
    """The pipeline's own stage methods, each saying which step it is as it starts, and decode_latent replaced by
    the one that clears the card before the hole-fill. Set on the pipeline object, over the class's methods, so
    setting them again for the next job does not stack."""
    import lean

    def named(method: str, stage: str) -> None:
        original = getattr(type(pipe), method)

        def call(*args, **kwargs):
            state.stage = stage
            return original(pipe, *args, **kwargs)

        setattr(pipe, method, call)

    named("sample_sparse_structure", "sample_structure")
    named("sample_shape_slat", "sample_shape")
    named("sample_shape_slat_cascade", "sample_shape")
    named("sample_tex_slat", "sample_texture")
    pipe.decode_latent = lambda shape_slat, tex_slat, resolution: lean.decode_latent(pipe, shape_slat, tex_slat, resolution, state)


def mesh_from(pipe, images: list, wanted: dict, pipeline_type: str, state: State):
    """Sampling and decoding. One picture goes through the pipeline's own run(), untouched but for the decode
    (so a seed gives what it always gave); several go through multiview.sample, the same stages with every flow
    model answering for all the pictures."""
    import torch

    import multiview

    state.stage = "sample_structure"
    watch_stages(pipe, state)
    if len(images) == 1:
        return pipe.run(images[0], seed=wanted["seed"], pipeline_type=pipeline_type, preprocess_image=False)[0]
    shape_slat, tex_slat, resolution = multiview.sample(
        pipe, images, wanted["views"], wanted["seed"], pipeline_type, wanted["multi_mode"],
        front_first=wanted["front_first_steps"], front_weight=wanted["front_weight"], record=state.multi,
    )
    torch.cuda.empty_cache()
    return pipe.decode_latent(shape_slat, tex_slat, resolution)[0]


def make(pipe, images: list, wanted: dict, pipeline_type: str, out_path: str, state: State, extra: dict):
    """One try at one setting: pictures to a GLB file at out_path. Yields progress notes for the stream."""
    import lean

    started = time.time()
    mesh = mesh_from(pipe, images, wanted, pipeline_type, state)
    yield {"stage": "meshing", "mesh": dict(state.sizes)}

    # nvdiffrast's limit, as in TRELLIS.2's example.py. CuMesh's simplify does nothing to a mesh already under the
    # limit, so a small mesh skips the trip through it.
    if mesh.faces.shape[0] > NVDIFFRAST_MOST_FACES:
        lean.free()
        try:
            with lean.careful(state):
                mesh.simplify(NVDIFFRAST_MOST_FACES)
        except Exception as error:
            if not out_of_memory(error):
                raise
            state.notes.append(
                f"The first thinning of the mesh (from {int(mesh.faces.shape[0]):,} triangles to {NVDIFFRAST_MOST_FACES:,}) did not fit in the card's memory and was skipped. The remesh works from the full mesh instead."
            )
    state.sizes["faces_before_remesh"] = int(mesh.faces.shape[0])
    lean.free()
    sampled = time.time()

    glb = None
    for coarser in (1, 2):
        try:
            glb = lean.to_glb(mesh, wanted["decimation_target"], wanted["texture_size"], state, coarser=coarser,
                              lean_remesh=extra.get("remesh") != "upstream")
            break
        except Exception as error:
            # the remesh itself already falls back to the half grid (lean.careful); this is for the thinning
            # after it, which a full-grid remesh can leave with too much to do
            if coarser == 2 or not out_of_memory(error) or state.stage != "simplify":
                raise
        lean.free()
        state.notes.append(
            "Ran out of the card's memory while thinning the mesh after a remesh on the full grid, so the remesh was done again on a grid half as fine. The surface is a little less sharp; the paint is still baked from the full grid."
        )
    if extra.get("compare_exports"):
        yield {"stage": "comparing", "compare": compare_exports(mesh, glb, wanted, state)}
    state.stage = "write"
    glb.export(out_path, extension_webp=True)
    del mesh, glb
    lean.free()
    state.seconds = {"generate": round(sampled - started, 1), "export": round(time.time() - sampled, 1)}


def compare_exports(mesh, glb, wanted: dict, state: State) -> dict:
    """A test, for the staging endpoint only: the same mesh through o_voxel's to_glb exactly as shipped, set
    beside the careful one just made. Says whether the two meshes and their paint are the same."""
    import numpy as np
    import o_voxel

    import lean

    stage = state.stage
    lean.free()
    try:
        plain = o_voxel.postprocess.to_glb(
            vertices=mesh.vertices, faces=mesh.faces, attr_volume=mesh.attrs.cuda(), coords=mesh.coords.cuda(),
            attr_layout=mesh.layout, voxel_size=mesh.voxel_size, aabb=[[-0.5, -0.5, -0.5], [0.5, 0.5, 0.5]],
            decimation_target=wanted["decimation_target"], texture_size=wanted["texture_size"],
            remesh=True, remesh_band=1, remesh_project=0,
        )
    except Exception as error:
        state.stage = stage
        lean.free()
        return {"shipped_export": "failed", "out_of_memory": out_of_memory(error), "error": f"{type(error).__name__}: {str(error).strip()[:400]}"}
    state.stage = stage
    report = {"shipped_export": "ok", "vertices": [int(len(glb.vertices)), int(len(plain.vertices))], "faces": [int(len(glb.faces)), int(len(plain.faces))]}
    same_shape = glb.vertices.shape == plain.vertices.shape and glb.faces.shape == plain.faces.shape
    report["same_counts"] = bool(same_shape)
    if same_shape:
        report["vertices_identical"] = bool(np.array_equal(glb.vertices, plain.vertices))
        report["faces_identical"] = bool(np.array_equal(glb.faces, plain.faces))
        report["vertices_most_apart"] = float(np.abs(np.asarray(glb.vertices) - np.asarray(plain.vertices)).max())
        report["uv_identical"] = bool(np.array_equal(glb.visual.uv, plain.visual.uv))
        ours = np.asarray(glb.visual.material.baseColorTexture).astype(np.int16)
        theirs = np.asarray(plain.visual.material.baseColorTexture).astype(np.int16)
        report["paint_identical"] = bool(ours.shape == theirs.shape and np.array_equal(ours, theirs))
        if ours.shape == theirs.shape:
            report["paint_most_apart"] = int(np.abs(ours - theirs).max())
            report["paint_pixels_differing"] = int((np.abs(ours - theirs).max(axis=-1) > 0).sum())
    del plain
    lean.free()
    return report


def run(pipe, job_id: str, params: dict, boot_seconds: float, output_dir: str):
    """The whole job, as the items the stream carries: info notes, then the GLB in chunks, then done."""
    import torch

    import lean

    state = State()
    watch = Watch(state)
    watch.start()
    gpu = torch.cuda.get_device_name(0)
    volume_path = f"{output_dir}/{job_id}.glb"
    extra = {key: params[key] for key in ("remesh", "compare_exports") if DEV and key in params}

    def info(stage: str, **more) -> dict:
        return {"kind": "info", "stage": stage, "gpu": gpu, **more}

    try:
        try:
            wanted = settings(params)
            count = len(wanted["pictures"])
            many = count > 1
            yield info("generating", worker=made_by(), pictures=count, views=wanted["views"],
                       multi_mode=wanted["multi_mode"] if many else None, pipeline_type=wanted["pipeline_type"])
            if wanted["front_differs"]:
                state.notes.append("input.image and the first of input.images are different pictures; the first of input.images was used as the front.")
            images = prepare(pipe, read_pictures(wanted["pictures"], state), state)
            tries = [wanted["pipeline_type"]]
            if wanted["on_out_of_memory"] == "smaller" and wanted["pipeline_type"] != "512":
                tries.append("512")
            for number, pipeline_type in enumerate(tries):
                state.sizes.clear()
                try:
                    for note in make(pipe, images, wanted, pipeline_type, volume_path, state, extra):
                        yield info(**note)
                    break
                except Exception as error:
                    problem = failure(error, state, watch.card_gb)
                    if problem.kind != "out_of_memory" or number == len(tries) - 1:
                        raise problem from error
                    del error
                lean.put_away(pipe)
                state.notes.append(
                    f"At the {pipeline_type} setting the job {problem.what} The job asked for the smaller setting in that case, "
                    "so the whole piece was made again at the 512 setting: the same shape with less fine detail."
                )
                yield info("smaller", why=problem.what, pipeline_type="512")
        except Failure:
            raise
        except Exception as error:
            raise failure(error, state, watch.card_gb) from error

        with open(volume_path, "rb") as f:
            data = f.read()
        total = (len(data) + CHUNK_BYTES - 1) // CHUNK_BYTES
        for index in range(total):
            chunk = data[index * CHUNK_BYTES:(index + 1) * CHUNK_BYTES]
            yield {"kind": "chunk", "index": index, "total": total, "data": base64.b64encode(chunk).decode()}
        yield {
            "kind": "done",
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "volume_path": volume_path,
            "seconds": {**state.seconds, "load_at_boot": float(boot_seconds)},
            "worker": made_by(),
            "pictures": count,
            "views": wanted["views"],
            "multi_mode": wanted["multi_mode"] if many else None,
            "front_first_steps": wanted["front_first_steps"] if many else None,
            "looked_at": state.multi.get("looked_at") if many else None,
            "pipeline_type": pipeline_type,
            "asked_pipeline_type": wanted["pipeline_type"],
            "route": "upstream remesh" if extra.get("remesh") == "upstream" else "lean",
            "notes": state.notes,
            "memory": watch.report(),
            "mesh": state.sizes,
        }
    except BaseException:
        lean.put_away(pipe)   # a failed step can leave its model on the card; the next job must not inherit it
        raise
    finally:
        watch.halt.set()
        lean.free()
