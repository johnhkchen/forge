"""TRELLIS.2 on RunPod Serverless: one picture of an object in, or up to four from different sides, and one
textured GLB out.

Input (job["input"]):
    image             base64 PNG/JPEG of one object: the front (backgrounds are removed here). Always send it.
    images            optional: 2 to 4 base64 pictures of the SAME object from different sides, the front first
    view_names        optional: the side each picture shows, in order: "front" | "back" | "left" | "right"
                      (default: in that order)
    multi_mode        optional: how several pictures are combined: "sided" | "weighed" | "multidiffusion" |
                      "stochastic" (see multiview.py). Left out, the worker picks: "sided" for exactly a front
                      and a back picture, "weighed" for anything else.
    shape_from        optional: how much of the shape the front picture decides alone, with several pictures:
                      "all" (nothing: every picture shapes the piece; the usual) | "front_rough" (the rough
                      shape, which parts of space are filled, exactly as a one-picture job works it out, so
                      another picture cannot add a part; the fine surface and the colours listen to every
                      picture) | "front" (the whole shape, the same as a one-picture job for the seed; only the
                      colours listen to every picture)
    front_first_steps optional: with several pictures, how many opening steps of each stage look at the front alone
    on_out_of_memory  optional: "fail" (default) | "smaller": make the piece again at the 512 setting, in the same
                      job, if the setting asked for does not fit in the card's memory, and say so
    seed              int, default 42
    pipeline_type     "512" | "1024" | "1024_cascade" | "1536_cascade", default "1024_cascade"
    decimation_target int, default 300000 triangles
    texture_size      int, default 2048
  or, in place of all of that:
    resend            the volume_path from an earlier job's done item: that kept GLB is sent again and nothing is
                      made (a few seconds, no model). For a download that arrived damaged.

Output: a GLB is 10-30 MB, over RunPod's inline result limit, so the handler
is a generator and streams it. Poll /stream/{job_id} and you get, in order:
    {"kind": "info", "stage": "...", ...}           progress notes (several)
    {"kind": "chunk", "index": i, "total": n, "data": "<base64>"}
    {"kind": "done", "bytes": N, "sha256": "...", "volume_path": "...", "seconds": {...}, ...}
Join the chunks' data in index order, base64-decode, and check sha256.
A copy also stays on the network volume at volume_path.
The done item also says what was really done: pictures (how many were used), multi_mode, pipeline_type (the
setting used: "512" if the job fell back to it), notes (plain sentences for anything done differently from what
was asked), memory (the most in use on the card, and during which step) and mesh (its size at each step).

A job that cannot be done fails with a line a client can read and act on:
    TRELLIS worker: <what went wrong, in plain words> [stage=<stage> kind=<kind>]
kind:  out_of_memory | bad_input | no_object (the background remover found nothing in a picture) |
       not_kept (the file asked for with resend is not on the volume) | internal
stage: read_pictures, remove_background, sample_structure, sample_shape, sample_texture, decode, fill_holes,
       simplify, remesh, unwrap, bake, write, resend

Weights live on the network volume (mounted at /runpod-volume):
  - TRELLIS.2-4B and TRELLIS-image-large checkpoints are used from
    /runpod-volume/models/<org>/<repo>/ckpts/ when present (the layout the
    earlier ComfyUI setup left there), and otherwise fetched once into the
    Hugging Face cache at /runpod-volume/hf_cache.
  - DINOv3 (gated: needs HF_TOKEN with access granted) and BiRefNet are
    fetched once into the same cache.
Background removal uses ZhengPeng7/BiRefNet (MIT) instead of the pipeline's
default briaai/RMBG-2.0, which is licensed for non-commercial use only.

The job itself is in job.py (the steps, and what happens when one runs out of memory), lean.py (the mesh end,
made to fit a 24 GB card) and multiview.py (several pictures into the samplers).
"""

import importlib
import json
import os
import sys
import time

os.environ.setdefault("OPENCV_IO_ENABLE_OPENEXR", "1")
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
os.environ.setdefault("ATTN_BACKEND", "flash_attn")
os.environ.setdefault("HF_HOME", "/runpod-volume/hf_cache")

VOLUME = os.environ.get("VOLUME_DIR", "/runpod-volume")
MODELS_DIR = f"{VOLUME}/models"
WORK_DIR = f"{VOLUME}/trellis2"
OUTPUT_DIR = f"{WORK_DIR}/outputs"
TRELLIS_REPO = "microsoft/TRELLIS.2-4B"
REMBG_MODEL = "ZhengPeng7/BiRefNet"
# On a test endpoint only (TRELLIS_DEV=1 in its settings): a job may carry new source for job.py, lean.py and
# multiview.py in input.dev_modules, to try a change without building an image. Never set on the live endpoint.
DEV = os.environ.get("TRELLIS_DEV") == "1"
DEV_DIR = "/tmp/trellis-dev"
OWN_MODULES = ("multiview", "lean", "job")

os.makedirs(OUTPUT_DIR, exist_ok=True)
# FlexGEMM tunes its kernels on first use; keeping the result on the volume
# saves that work on every cold start (the official Space does the same).
os.environ.setdefault("FLEX_GEMM_AUTOTUNE_CACHE_PATH", f"{WORK_DIR}/flex_gemm_autotune.json")

import runpod  # noqa: E402
import torch  # noqa: E402
from huggingface_hub import hf_hub_download  # noqa: E402
from trellis2.pipelines import Trellis2ImageTo3DPipeline  # noqa: E402


def model_path(name: str) -> str:
    """Where to load one checkpoint from: the volume's plain folder if both
    files are there, otherwise a hub path that TRELLIS fetches into HF_HOME.

    `name` is as written in pipeline.json: either "ckpts/x" (inside
    TRELLIS.2-4B) or "org/repo/ckpts/x" (another repo).
    """
    hub = name if name.count("/") >= 3 else f"{TRELLIS_REPO}/{name}"
    local = f"{MODELS_DIR}/{hub}"
    if os.path.exists(f"{local}.json") and os.path.exists(f"{local}.safetensors"):
        return local
    return hub


def write_config() -> str:
    """pipeline.json from the hub, rewritten to load each checkpoint from the
    volume when it can, and to use BiRefNet for background removal."""
    with open(hf_hub_download(TRELLIS_REPO, "pipeline.json")) as f:
        config = json.load(f)
    args = config["args"]
    args["models"] = {k: model_path(v) for k, v in args["models"].items()}
    args["rembg_model"]["args"]["model_name"] = REMBG_MODEL
    os.makedirs(WORK_DIR, exist_ok=True)
    with open(f"{WORK_DIR}/pipeline.json", "w") as f:
        json.dump(config, f, indent=2)
    print("[trellis2] checkpoints:", json.dumps(args["models"], indent=2), flush=True)
    return WORK_DIR


started = time.time()
# from_pretrained tries f"{dir}/{name}" first; our names are absolute paths
# or hub ids, so that fails cleanly and it falls back to loading the name.
PIPELINE = Trellis2ImageTo3DPipeline.from_pretrained(write_config())
PIPELINE.cuda()
LOAD_SECONDS = round(time.time() - started, 1)
print(f"[trellis2] pipeline ready in {LOAD_SECONDS}s on {torch.cuda.get_device_name(0)}", flush=True)


def use_dev_modules(sources: dict) -> None:
    """Replace the worker's own modules with the source a test job carries."""
    unknown = sorted(set(sources) - set(OWN_MODULES))
    if unknown:
        raise ValueError(f"input.dev_modules may only replace {list(OWN_MODULES)}; got {unknown}")
    os.makedirs(DEV_DIR, exist_ok=True)
    for name in OWN_MODULES:
        if os.path.exists(f"{DEV_DIR}/{name}.py"):
            os.remove(f"{DEV_DIR}/{name}.py")
    for name, source in sources.items():
        with open(f"{DEV_DIR}/{name}.py", "w") as f:
            f.write(source)
    if DEV_DIR not in sys.path:
        sys.path.insert(0, DEV_DIR)
    importlib.invalidate_caches()
    for name in OWN_MODULES:
        sys.modules.pop(name, None)


def handler(job):
    params = job["input"]
    if DEV and params.get("dev_modules") is not None:
        use_dev_modules(params["dev_modules"])   # {} puts the image's own modules back
    yield from importlib.import_module("job").run(PIPELINE, job["id"], params, LOAD_SECONDS, OUTPUT_DIR)


if __name__ == "__main__":
    runpod.serverless.start({"handler": handler})
