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
MODES = ("multidiffusion", "stochastic", "sided", "weighed")
CHUNK_BYTES = 512 * 1024  # base64 grows it to ~700 KB, under /stream's 1 MB per item
MOST_PICTURES = 4
FRONT_FIRST_STEPS = 0     # how many opening steps look at the front picture alone, when the job does not say
SHAPES_FROM = ("all", "front_rough", "front")
SHAPE_FROM = "all"        # with several pictures, how much of the shape the front decides alone, when the job does not say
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

    kind: out_of_memory, bad_input, no_object (the background remover found nothing), not_kept (a file asked
    for again is not on the volume), internal."""

    def __init__(self, what: str, stage: str, kind: str, advice: str = ""):
        self.what, self.advice, self.stage, self.kind = what, advice, stage, kind
        self.words = f"{what} {advice}".strip()
        super().__init__(f"TRELLIS worker: {self.words} [stage={stage} kind={kind}]")


class State:
    """What a job knows about itself as it goes: the step it is on (and when each step began), what it had to do
    differently, how big the mesh was at each step, and the most memory in use on the card during each step."""

    def __init__(self):
        self._stage = "read_pictures"
        self.changes: list = [(time.time(), "read_pictures")]
        self.notes: list[str] = []
        self.sizes: dict = {}
        self.peaks: dict = {}
        self.multi: dict = {}
        self.seconds: dict = {}

    @property
    def stage(self) -> str:
        return self._stage

    @stage.setter
    def stage(self, name: str) -> None:
        if name != self._stage:
            self._stage = name
            self.changes.append((time.time(), name))


def seconds_by_stage(changes: list, ended: float) -> dict:
    """How long each step took, from the steps' starting times (a step done twice is added up)."""
    spent: dict = {}
    for (began, stage), (until, _) in zip(changes, changes[1:] + [(ended, "")]):
        spent[stage] = spent.get(stage, 0.0) + max(0.0, until - began)
    return {stage: round(seconds, 1) for stage, seconds in spent.items()}


def peaks_by_stage(samples: list, changes: list) -> dict:
    """The most memory in use during each step, from readings (when, GB) and the steps' starting times."""
    peaks: dict = {}
    at = 0
    for moment, used in sorted(samples):
        while at + 1 < len(changes) and changes[at + 1][0] <= moment:
            at += 1
        stage = changes[at][1]
        if used > peaks.get(stage, 0.0):
            peaks[stage] = used
    return peaks


class Watch(threading.Thread):
    """Keeps the most memory seen in use on the card during each step. This counts everything on the card,
    PyTorch's and CuMesh's alike, which PyTorch's own counters do not.

    The readings come from nvidia-smi running beside the job, ten a second, each with its own time: CuMesh's
    steps hold Python while they run, so a reading taken from inside the job would miss the very moments that
    matter. If nvidia-smi is not there, the job reads the card itself between steps (a lower bound)."""

    def __init__(self, state: State):
        super().__init__(daemon=True)
        self.state, self.halt, self.card_gb = state, threading.Event(), 0.0
        self.samples: list = []
        self.process = None
        self.source = "none"

    def run(self):
        if not self.read_nvidia_smi():
            self.read_from_here()

    def read_nvidia_smi(self) -> bool:
        import subprocess

        try:
            self.process = subprocess.Popen(
                ["nvidia-smi", "--query-gpu=timestamp,memory.used,memory.total", "--format=csv,noheader,nounits", "-lms", "100"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            )
        except OSError:
            return False
        for line in self.process.stdout:
            try:
                stamp, used, total = [part.strip() for part in line.split(",")]
                moment = time.mktime(time.strptime(stamp[:19], "%Y/%m/%d %H:%M:%S")) + float("0" + stamp[19:])
                self.samples.append((moment, float(used) / 1024))
                self.card_gb = float(total) / 1024
                self.source = "nvidia-smi"
            except ValueError:
                continue
            if self.halt.is_set():
                break
        return bool(self.samples)

    def read_from_here(self):
        self.source = "between steps"
        while not self.halt.is_set():
            try:
                import torch

                free_bytes, total_bytes = torch.cuda.mem_get_info()
            except Exception:
                return
            self.card_gb = total_bytes / 2**30
            self.samples.append((time.time(), (total_bytes - free_bytes) / 2**30))
            self.halt.wait(0.2)

    def stop(self):
        self.halt.set()
        if self.process is not None:
            try:
                self.process.terminate()
                self.process.wait(timeout=2)
            except Exception:
                pass

    def peaks(self) -> dict:
        """Brings state.peaks up to date and returns it."""
        self.state.peaks = peaks_by_stage(list(self.samples), list(self.state.changes))
        return self.state.peaks

    def report(self) -> dict:
        peaks = self.peaks()
        worst = max(peaks, key=peaks.get) if peaks else None
        return {
            "card_gb": round(self.card_gb, 1),
            "peak_gb": round(peaks[worst], 1) if worst else 0.0,
            "peak_stage": worst,
            "by_stage_gb": {stage: round(gb, 1) for stage, gb in peaks.items()},
            "read_by": self.source,
        }


def usual_mode(views: list[str]) -> str:
    """How several pictures are combined when the job does not say. A front and a back picture taken straight
    on: each voxel listens to the picture that can see it. Any other set: each voxel listens most to the picture
    with the most to say about it, which needs no idea of where each camera stood. (Trials of 2026-12-08, in
    evidence/overnight-2026-12-07: on the conductor "sided" kept the front closest to its picture and gave the
    back the most of the back picture, twice; "weighed" came second; plain averaging and taking turns came
    last. "weighed" is what made the framed kiosk right from a front and two quarter turns.)"""
    return "sided" if views == ["front", "back"] else "weighed"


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

    mode = params.get("multi_mode") or usual_mode(views)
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

    shape_from = params.get("shape_from") or SHAPE_FROM
    if shape_from not in SHAPES_FROM:
        raise bad(f"input.shape_from must be one of {list(SHAPES_FROM)}; got {shape_from!r}")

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
        "shape_from": shape_from,
        "pipeline_type": pipeline_type,
        "on_out_of_memory": on_out_of_memory,
        "seed": whole("seed", 42, -2**63),
        "decimation_target": whole("decimation_target", 300000, 1000),
        "texture_size": whole("texture_size", 2048, 64),
        "front_differs": bool(params.get("image")) and params["image"] != pictures[0],
        # for trials on the test endpoint only: settings of the several-pictures modes that are not part of the contract
        "trial": {name: params[key] for key, name in (("sharpness", "sharpness"), ("paint_sharpness", "paint_sharpness"), ("weigh_steps", "weigh_steps"), ("measure", "probe"), ("even", "even")) if DEV and key in params},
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
        front_first=wanted["front_first_steps"], front_weight=wanted["front_weight"], shape_from=wanted["shape_from"],
        record=state.multi, **wanted["trial"],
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
    # The kept file appears whole or not at all: it is written beside its place and moved in. A job that dies
    # while writing leaves nothing that a later "resend" could take for a finished mesh.
    writing = os.path.join(os.path.dirname(out_path), ".writing")
    os.makedirs(writing, exist_ok=True)
    part = os.path.join(writing, os.path.basename(out_path))
    glb.export(part, extension_webp=True)
    os.replace(part, out_path)
    del mesh, glb
    lean.free()
    state.seconds = {"generate": round(sampled - started, 1), "export": round(time.time() - sampled, 1)}


def compare_exports(mesh, glb, wanted: dict, state: State) -> dict:
    """A test, for the staging endpoint only: is the careful export the shipped one? Three answers.

      remesh               cumesh's remesh and the sliced copy in lean.py, given the same mesh: the same triangles?
      ours_and_shipped     the export just made, beside o_voxel's to_glb exactly as shipped, on the same mesh
      shipped_and_shipped  o_voxel's to_glb as shipped, run twice: how far it is from itself (its thinning is
                           not the same twice), which is the yardstick for the line above
    """
    import numpy as np
    import o_voxel
    import torch

    import lean

    stage = state.stage
    report: dict = {}

    def shipped():
        lean.free()
        return o_voxel.postprocess.to_glb(
            vertices=mesh.vertices, faces=mesh.faces, attr_volume=mesh.attrs.cuda(), coords=mesh.coords.cuda(),
            attr_layout=mesh.layout, voxel_size=mesh.voxel_size, aabb=[[-0.5, -0.5, -0.5], [0.5, 0.5, 0.5]],
            decimation_target=wanted["decimation_target"], texture_size=wanted["texture_size"],
            remesh=True, remesh_band=1, remesh_project=0,
        )

    def beside(ours, theirs) -> dict:
        out = {"vertices": [int(len(ours.vertices)), int(len(theirs.vertices))], "faces": [int(len(ours.faces)), int(len(theirs.faces))]}
        same = ours.vertices.shape == theirs.vertices.shape and ours.faces.shape == theirs.faces.shape
        out["identical"] = bool(same and np.array_equal(ours.vertices, theirs.vertices) and np.array_equal(ours.faces, theirs.faces))
        a = np.asarray(ours.visual.material.baseColorTexture).astype(np.int16)
        b = np.asarray(theirs.visual.material.baseColorTexture).astype(np.int16)
        out["paint_mean"] = [[round(float(v), 2) for v in a.reshape(-1, a.shape[-1]).mean(axis=0)], [round(float(v), 2) for v in b.reshape(-1, b.shape[-1]).mean(axis=0)]]
        out["size"] = [[round(float(v), 5) for v in np.ptp(np.asarray(ours.vertices), axis=0)], [round(float(v), 5) for v in np.ptp(np.asarray(theirs.vertices), axis=0)]]
        return out

    def triangles(vertices, faces):
        """Every triangle as its nine numbers, sorted, so two meshes can be compared whatever order they list things in."""
        return torch.unique(vertices[faces.long()].reshape(-1, 9), dim=0)

    try:
        import cumesh

        lean.free()
        resolution = int(round(1.0 / float(mesh.voxel_size)))
        handle = cumesh.CuMesh()
        handle.init(mesh.vertices.cuda(), mesh.faces.cuda())
        handle.fill_holes(max_hole_perimeter=3e-2)
        vertices, faces = handle.read()
        handle.clear_cache()
        tree = cumesh.cuBVH(vertices, faces)
        centre = torch.zeros(3, device=vertices.device)
        how = dict(center=centre, scale=(resolution + 3) / resolution * 1.0, resolution=resolution, band=1, project_back=0, bvh=tree)
        made = {}
        for name, function in (("shipped", cumesh.remeshing.remesh_narrow_band_dc), ("shipped again", cumesh.remeshing.remesh_narrow_band_dc), ("sliced", lean.remesh_narrow_band_dc)):
            lean.free()
            v, f = function(vertices, faces, **how)
            made[name] = (v.cpu(), f.cpu())
            del v, f
        lean.free()
        sv, sf = (t.cuda() for t in made["shipped"])
        remesh = {"grid": resolution, "vertices": {k: int(v.shape[0]) for k, (v, f) in made.items()}, "faces": {k: int(f.shape[0]) for k, (v, f) in made.items()}}
        reference = triangles(sv, sf)
        for name in ("shipped again", "sliced"):
            v, f = (t.cuda() for t in made[name])
            remesh[f"{name}: same lists in the same order"] = bool(v.shape == sv.shape and f.shape == sf.shape and torch.equal(v, sv) and torch.equal(f, sf))
            other = triangles(v, f)
            remesh[f"{name}: same triangles"] = bool(other.shape == reference.shape and torch.equal(other, reference))
            if other.shape == reference.shape:
                remesh[f"{name}: most apart"] = float((other - reference).abs().max())
            del v, f, other
        del sv, sf, reference, made, tree, vertices, faces, handle
        report["remesh"] = remesh
    except Exception as error:
        report["remesh"] = {"failed": f"{type(error).__name__}: {str(error).strip()[:300]}", "out_of_memory": out_of_memory(error)}

    try:
        first = shipped()
        report["ours_and_shipped"] = beside(glb, first)
        second = shipped()
        report["shipped_and_shipped"] = beside(first, second)
        del first, second
    except Exception as error:
        report["shipped_export"] = {"failed": f"{type(error).__name__}: {str(error).strip()[:300]}", "out_of_memory": out_of_memory(error)}
    state.stage = stage
    lean.free()
    return report


def chunks(data: bytes):
    """A file as the stream's chunk items, each small enough for one /stream item."""
    total = (len(data) + CHUNK_BYTES - 1) // CHUNK_BYTES
    for index in range(total):
        chunk = data[index * CHUNK_BYTES:(index + 1) * CHUNK_BYTES]
        yield {"kind": "chunk", "index": index, "total": total, "data": base64.b64encode(chunk).decode()}


def send_again(kept: object, boot_seconds: float, output_dir: str):
    """A file an earlier job kept on the volume, sent again: nothing is made, no model runs. For a client whose
    download arrived damaged (a chunk missing, a sha256 that does not match), so it need not pay for the piece
    twice. Only a GLB inside this worker's own folder of kept files can be asked for."""
    def bad(words: str) -> Failure:
        return Failure(words, "resend", "bad_input", advice="Send the volume_path from an earlier job's done item, as it was given.")

    if not isinstance(kept, str) or not kept.endswith(".glb"):
        raise bad(f"input.resend must be the volume_path of a kept GLB; got {kept!r}.")
    folder, path = os.path.realpath(output_dir), os.path.realpath(kept)
    if os.path.dirname(path) != folder:
        raise bad(f"input.resend must be a file in {output_dir}; got {kept!r}.")
    if not os.path.isfile(path):
        raise Failure(f"there is no kept file at {kept}: it was never written, or it has been cleared from the volume.", "resend", "not_kept",
                      advice="Make the piece again.")
    yield {"kind": "info", "stage": "resending", "worker": made_by(), "volume_path": kept}
    with open(path, "rb") as f:
        data = f.read()
    yield from chunks(data)
    yield {
        "kind": "done",
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "volume_path": kept,
        "seconds": {"load_at_boot": float(boot_seconds)},
        "worker": made_by(),
        "resent": True,
        "notes": ["This is the file an earlier job kept, sent again. Nothing was made in this job."],
    }


def run(pipe, job_id: str, params: dict, boot_seconds: float, output_dir: str):
    """The whole job, as the items the stream carries: info notes, then the GLB in chunks, then done."""
    if params.get("resend") is not None:
        yield from send_again(params["resend"], boot_seconds, output_dir)
        return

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
                    watch.peaks()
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
            watch.peaks()
            raise failure(error, state, watch.card_gb) from error

        with open(volume_path, "rb") as f:
            data = f.read()
        yield from chunks(data)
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
            "shape_from": wanted["shape_from"] if many else None,
            "looked_at": state.multi.get("looked_at") if many else None,
            **({"probe": state.multi["probe"]} if state.multi.get("probe") else {}),
            "pipeline_type": pipeline_type,
            "asked_pipeline_type": wanted["pipeline_type"],
            "route": "upstream remesh" if extra.get("remesh") == "upstream" else "lean",
            "notes": state.notes,
            "memory": watch.report(),
            "seconds_by_step": seconds_by_stage(state.changes, time.time()),
            "mesh": state.sizes,
        }
    except BaseException:
        lean.put_away(pipe)   # a failed step can leave its model on the card; the next job must not inherit it
        raise
    finally:
        watch.stop()
        lean.free()
